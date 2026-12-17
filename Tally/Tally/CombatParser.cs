using ECommons.GameFunctions;
using System;
using System.Collections.Generic;
using System.Linq;
using Dalamud.Game.ClientState.Objects.Enums;
using Dalamud.Game.ClientState.Objects.SubKinds;
using Dalamud.Game.ClientState.Objects.Types;
using ECommons.DalamudServices;
using ECommons.EzHookManager;
using ECommons.Hooks;
using ECommons.Hooks.ActionEffectTypes;

namespace Tally;

/// <summary>
/// Reads the game's combat data directly (the same data the battle log is made from):
///
/// - Action effects: every hit and heal from a skill, with its amount and crit / direct-hit flags.
/// - DoT and HoT ticks: these arrive separately, as ActorControl category 23 on the target,
///   with the status id, damage-or-heal type, amount and (usually) who applied it. When the
///   source isn't included, the tick is traced back through the target's statuses: the player
///   who applied that status gets it. If several could have, it's split between them.
///
/// Pets and companions are counted for their owner.
/// </summary>
public sealed unsafe class CombatParser : IDisposable
{
    // Same ActorControl handler Herald hooks (pattern from Splatoon); update here if a patch breaks it.
    private const string ActorControlSig = "E8 ?? ?? ?? ?? 0F B7 0B 83 E9 64";
    private const uint CategoryHotDot = 23;
    private const uint TickDamage = 3;
    private const uint TickHeal = 4;

    private const byte FlagCrit = 0x20;
    private const byte FlagDirectHit = 0x40;

    private delegate void ActorControlDelegate(uint entityId, uint category, uint p1, uint p2, uint p3, uint p4, uint p5, uint p6, uint p7, uint p8, ulong targetId, byte replaying);

    private readonly Configuration config;
    private readonly Encounters encounters;
    private readonly EzHook<ActorControlDelegate>? actorControlHook;

    public string? TickHookError { get; }

    public CombatParser(Configuration config, Encounters encounters)
    {
        this.config = config;
        this.encounters = encounters;
        ActionEffect.ActionEffectEvent += OnActionEffect;
        try
        {
            actorControlHook = new EzHook<ActorControlDelegate>(ActorControlSig, ActorControlDetour);
        }
        catch(Exception ex)
        {
            TickHookError = ex.Message;
            Svc.Log.Error(ex, "Tally: ActorControl hook failed; DoT/HoT ticks won't be counted");
        }
    }

    public void Dispose() => ActionEffect.ActionEffectEvent -= OnActionEffect;

    // ------------------------------------------------------------------ who counts

    /// <summary>The player an event belongs to (pets → owner), or null if we don't count it.</summary>
    private IPlayerCharacter? Owner(IGameObject? source, out bool pet)
    {
        pet = false;
        if(source == null) return null;
        var pc = source as IPlayerCharacter;
        if(pc == null)
        {
            if(!config.CountPets) return null;
            var ownerId = source.OwnerId;
            if(ownerId is 0 or 0xE0000000) return null;
            pc = Svc.Objects.SearchById(ownerId) as IPlayerCharacter;
            pet = pc != null;
        }
        return pc != null && Counted(pc) ? pc : null;
    }

    // Gauntlet's inn-room simulator fills the party with bots that aren't in the game's own party
    // list; while it is running, every player-shaped character there is part of the pull.
    private Dalamud.Plugin.Ipc.ICallGateSubscriber<bool>? gauntletInSim;
    private DateTime gauntletChecked;
    private bool inGauntletSim;

    private bool InGauntletSim()
    {
        if((DateTime.Now - gauntletChecked).TotalSeconds < 1) return inGauntletSim;
        gauntletChecked = DateTime.Now;
        try
        {
            gauntletInSim ??= Svc.PluginInterface.GetIpcSubscriber<bool>("Gauntlet.InSim");
            inGauntletSim = gauntletInSim.InvokeFunc();
        }
        catch(Exception) { inGauntletSim = false; }   // Gauntlet not installed or not loaded
        return inGauntletSim;
    }

    private bool Counted(IPlayerCharacter pc)
    {
        if(!config.PartyOnly) return true;
        if(InGauntletSim()) return true;
        if(pc.EntityId == Svc.Objects.LocalPlayer?.EntityId) return true;
        return pc.StatusFlags.HasFlag(StatusFlags.PartyMember) || pc.StatusFlags.HasFlag(StatusFlags.AllianceMember);
    }

    // ------------------------------------------------------------------ hits and heals

    private void OnActionEffect(ActionEffectSet set)
    {
        try
        {
            var owner = Owner(set.Source, out var pet);
            if(owner == null)
            {
                // Not one of ours hitting: maybe an enemy hitting one of us.
                if(set.Source != null && set.Source is not IPlayerCharacter && Owner(set.Source, out _) == null && set.TargetEffects != null)
                    OnEnemyAction(set);
                return;
            }
            var actionId = set.Header.ActionID;
            if(set.TargetEffects == null) { if(!pet) encounters.Uptime.ActionUsed(owner, actionId); return; }

            foreach(var target in set.TargetEffects)
            {
                for(var i = 0; i < 8; i++)
                {
                    var e = target[i];
                    switch(e.type)
                    {
                        case ActionEffectType.Damage:
                        case ActionEffectType.BlockedDamage:
                        case ActionEffectType.ParriedDamage:
                            if(e.Damage > 0)
                                encounters.AddHit(owner, actionId, pet, e.Damage,
                                    (e.param0 & FlagCrit) != 0, (e.param0 & FlagDirectHit) != 0);
                            break;
                        case ActionEffectType.Heal:
                            if(e.Damage > 0)
                                encounters.AddHeal(owner, actionId, pet, e.Damage, (e.param1 & FlagCrit) != 0);
                            break;
                    }
                }
            }
        }
        catch(Exception ex)
        {
            Svc.Log.Error(ex, "Tally: action effect");
        }
        finally
        {
            // After the hits, so the pull exists when the first GCD of a pull lands.
            try
            {
                if(Owner(set.Source, out var isPet) is { } pc && !isPet && set.TargetEffects != null)
                    encounters.Uptime.ActionUsed(pc, set.Header.ActionID);
            }
            catch(Exception ex) { Svc.Log.Error(ex, "Tally: uptime"); }
        }
    }

    // ------------------------------------------------------------------ damage taken

    private void OnEnemyAction(ActionEffectSet set)
    {
        var actionId = set.Header.ActionID;
        var source = set.Source?.Name.ToString() ?? "";
        foreach(var target in set.TargetEffects)
        {
            if(Svc.Objects.SearchById(target.TargetID) is not IPlayerCharacter victim || !Counted(victim)) continue;
            for(var i = 0; i < 8; i++)
            {
                var e = target[i];
                if(e.type is not (ActionEffectType.Damage or ActionEffectType.BlockedDamage or ActionEffectType.ParriedDamage)) continue;
                if(e.Damage == 0) continue;
                encounters.AddTaken(victim, actionId, () => Encounters.EnemyActionInfo(actionId), source, e.Damage,
                    (e.param0 & FlagCrit) != 0, e.type == ActionEffectType.BlockedDamage, e.type == ActionEffectType.ParriedDamage, false);
            }
        }
    }

    // ------------------------------------------------------------------ cast bars (GCD starts)

    private readonly Dictionary<uint, uint> castingNow = new();

    /// <summary>Each frame: notice when a counted player starts a cast bar (that's when a casted GCD begins).</summary>
    public void PollCasts()
    {
        foreach(var obj in Svc.Objects)
        {
            if(obj is not IPlayerCharacter pc || !Counted(pc)) continue;
            var id = pc.EntityId;
            var casting = pc.IsCasting ? pc.CastInfo.ActionId : 0u;
            castingNow.TryGetValue(id, out var was);
            if(casting != 0 && casting != was) encounters.Uptime.CastStarted(pc, casting);
            castingNow[id] = casting;
        }
    }

    // ------------------------------------------------------------------ DoT / HoT ticks

    private void ActorControlDetour(uint entityId, uint category, uint p1, uint p2, uint p3, uint p4, uint p5, uint p6, uint p7, uint p8, ulong targetId, byte replaying)
    {
        actorControlHook!.Original(entityId, category, p1, p2, p3, p4, p5, p6, p7, p8, targetId, replaying);
        if(category != CategoryHotDot) return;
        try
        {
            // entityId = who the tick lands on; p1 = status id (0 for some ground effects),
            // p2 = 3 damage / 4 heal, p3 = amount, p4 = who applied it (if known).
            var heal = p2 == TickHeal;
            if(!heal && p2 != TickDamage) return;
            if(p3 == 0) return;
            OnTick(entityId, p1, heal, p3, p4);
        }
        catch(Exception ex)
        {
            Svc.Log.Error(ex, "Tally: tick");
        }
    }

    private void OnTick(uint targetEntity, uint statusId, bool heal, long amount, uint sourceEntity)
    {
        // An enemy DoT ticking on one of us = damage taken.
        if(!heal && Svc.Objects.SearchById(targetEntity) is IPlayerCharacter victim && Counted(victim))
        {
            var src = sourceEntity is 0 or 0xE0000000 ? null : Svc.Objects.SearchById(sourceEntity);
            if(src == null || Owner(src, out _) == null)
            {
                encounters.AddTaken(victim, Encounters.TickFlag | statusId, () => Encounters.EnemyTickInfo(statusId),
                    src?.Name.ToString() ?? "", amount, false, false, false, true);
                return;
            }
        }

        // 1) The packet names the source.
        if(sourceEntity is not (0 or 0xE0000000))
        {
            var owner = Owner(Svc.Objects.SearchById(sourceEntity), out _);
            if(owner != null) encounters.AddTick(owner, statusId, amount, heal);
            return;
        }

        // 2) Trace it through the target's statuses.
        if(Svc.Objects.SearchById(targetEntity) is not IBattleChara target) return;
        var candidates = new List<(IPlayerCharacter Owner, uint StatusId)>();
        foreach(var s in target.StatusList)
        {
            if(s.StatusId == 0) continue;
            if(statusId != 0 && s.StatusId != statusId) continue;
            var owner = Owner(Svc.Objects.SearchById(s.SourceId), out _);
            if(owner == null) continue;
            // Known status: one entry per applier of it. Unknown (ground effects): one entry per player.
            var dup = statusId != 0
                ? candidates.Any(c => c.Owner.EntityId == owner.EntityId && c.StatusId == s.StatusId)
                : candidates.Any(c => c.Owner.EntityId == owner.EntityId);
            if(!dup) candidates.Add((owner, s.StatusId));
        }
        if(candidates.Count == 0) return;

        // 3) One applier gets it all; several split it evenly.
        var share = amount / candidates.Count;
        var rest = amount - share * candidates.Count;
        for(var i = 0; i < candidates.Count; i++)
        {
            var part = share + (i == 0 ? rest : 0);
            // Unknown status shared by several players goes under "DoT/HoT (unattributed)".
            var id = statusId != 0 ? candidates[i].StatusId : 0u;
            encounters.AddTick(candidates[i].Owner, id, part, heal);
        }
    }
}
