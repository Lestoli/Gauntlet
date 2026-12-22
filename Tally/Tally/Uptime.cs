using System;
using System.Collections.Generic;
using System.Linq;
using Dalamud.Game.ClientState.Objects.SubKinds;
using Dalamud.Game.ClientState.Objects.Types;
using ECommons.DalamudServices;
using ECommons.GameFunctions;
using FFXIVClientStructs.FFXIV.Client.Game;
using LuminaAction = Lumina.Excel.Sheets.Action;

namespace Tally;

/// <summary>
/// GCD uptime and clipping for every player, worked out from what the game shows about them.
///
/// - A GCD starts when its cast bar starts (casted GCDs) or when it lands (instant GCDs).
///   GCD skills are the ones in cooldown group 58 (the game's recast group 57).
/// - How long each GCD should take: for you, the game's own GCD timer. For others, the skill's
///   base recast × their speed, learned from their own timing: the speed most of their recent GCDs
///   came out at (relative to base recast). Clipped ones are longer than that, and ones hurried by a
///   buff or a proc (Starry Muse, Rainbow Bright) shorter, so neither end of them says how fast they are.
/// - Every frame where the GCD should already have been rolling again but wasn't counts as idle,
///   but only while a hostile enemy is targetable and the player is alive (downtime doesn't count),
///   and only from each player's first GCD of the pull.
/// - A gap of up to 2.5s that ends with a GCD counts as a clip; longer gaps are just idle time.
/// </summary>
public sealed unsafe class Uptime
{
    private const byte GcdCooldownGroup = 58;
    private const double MaxClipGap = 2.5;

    private sealed class State
    {
        public DateTime? LastStart;
        public double Expected;           // seconds the current GCD should take
        public double Base;               // its base recast
        public double GapSoFar;           // eligible idle time since the GCD became ready
        public uint CastingAction;
        public DateTime CastStart;
        public double CastBaseRecast;
        public uint LastGcd;
        public DateTime? GapStarted;
        public readonly List<uint> Weaves = new();
    }

    private readonly Encounters encounters;
    private readonly Dictionary<uint, State> states = new();
    private readonly Dictionary<uint, List<double>> speedRatios = new(); // per player, kept across pulls
    private readonly Dictionary<uint, (byte Group, byte Extra, double Recast)> actionCache = new();
    private int forPull = -1;

    public Uptime(Encounters encounters) => this.encounters = encounters;

    private (bool IsGcd, double BaseRecast) Gcd(uint actionId)
    {
        if(!actionCache.TryGetValue(actionId, out var a))
        {
            var row = Svc.Data.GetExcelSheet<LuminaAction>().GetRowOrDefault(actionId);
            a = row == null ? ((byte)0, (byte)0, 0.0) : (row.Value.CooldownGroup, row.Value.AdditionalCooldownGroup, row.Value.Recast100ms / 10.0);
            actionCache[actionId] = a;
        }
        var isGcd = a.Group == GcdCooldownGroup || a.Extra == GcdCooldownGroup;
        // One with a cooldown of its own besides (Drill, Gnashing Fang, Soul Slice) has that as its
        // recast; the global cooldown it puts up is the ordinary one.
        var ownCooldown = isGcd && a.Group != GcdCooldownGroup;
        return (isGcd, a.Recast > 0 && !ownCooldown ? a.Recast : 2.5);
    }

    private State StateFor(uint entityId)
    {
        var pull = encounters.Current;
        if(pull == null) return new State();
        if(forPull != pull.Number)
        {
            forPull = pull.Number;
            states.Clear();
        }
        if(!states.TryGetValue(entityId, out var s))
        {
            s = new State();
            states[entityId] = s;
        }
        return s;
    }

    /// <summary>The player's speed multiplier (1.0 = base recast), from where most of their recent GCDs lie.</summary>
    public double SpeedFactor(uint entityId)
    {
        const double window = 0.04;
        if(!speedRatios.TryGetValue(entityId, out var r) || r.Count < 5) return 1.0;
        double best = 1.0;
        var most = 0;
        foreach(var low in r.OrderBy(x => x))
        {
            var near = r.Where(x => x >= low && x <= low + window).ToList();
            if(near.Count <= most) continue;
            most = near.Count;
            best = near.Average();
        }
        return best;
    }

    // ------------------------------------------------------------------ events

    /// <summary>A player's cast bar started (polled each frame).</summary>
    public void CastStarted(IPlayerCharacter pc, uint actionId)
    {
        var (isGcd, baseRecast) = Gcd(actionId);
        Record(pc, actionId, isGcd, true);
        if(!isGcd) return;
        var s = StateFor(pc.EntityId);
        s.CastingAction = actionId;
        s.CastStart = DateTime.Now;
        s.CastBaseRecast = baseRecast;
        GcdStarted(pc, s, baseRecast, DateTime.Now, actionId);
    }

    /// <summary>A player's action landed.</summary>
    public void ActionUsed(IPlayerCharacter pc, uint actionId)
    {
        var (isGcd, baseRecast) = Gcd(actionId);
        var s = StateFor(pc.EntityId);
        // The end of a cast already logged when its bar started isn't a second press.
        if(!(s.CastingAction == actionId && (DateTime.Now - s.CastStart).TotalSeconds < 10) && !(lastCast.TryGetValue(pc.EntityId, out var cast) && cast.Action == actionId && (DateTime.Now - cast.At).TotalSeconds < 10))
            Record(pc, actionId, isGcd, false);
        else lastCast.Remove(pc.EntityId);
        if(!isGcd)
        {
            // oGCD: remember it, so a clip can show what was woven
            if(s.Weaves.Count < 6 && actionId is not (7 or 8)) s.Weaves.Add(actionId);
            return;
        }

        // A casted GCD already started when its cast bar did.
        if(s.CastingAction == actionId && (DateTime.Now - s.CastStart).TotalSeconds < 10)
        {
            s.CastingAction = 0;
            return;
        }
        GcdStarted(pc, s, baseRecast, DateTime.Now, actionId);
    }

    private readonly Dictionary<uint, (uint Action, DateTime At)> lastCast = new();

    private void Record(IPlayerCharacter pc, uint actionId, bool isGcd, bool cast)
    {
        if(actionId is 0 or 7 or 8 || encounters.Current is not { } pull || encounters.CombatantFor(pc) is not { } c) return;
        if(cast) lastCast[pc.EntityId] = (actionId, DateTime.Now);
        if(c.Uses.Count < 5000) c.Uses.Add(new ActionUse { At = Math.Max(0, (DateTime.Now - pull.Start).TotalSeconds), Action = actionId, Gcd = isGcd, Cast = cast });
    }

    private uint currentAction;

    private void GcdStarted(IPlayerCharacter pc, State s, double baseRecast, DateTime now, uint actionId)
    {
        currentAction = actionId;
        var c = encounters.CombatantFor(pc);
        if(c == null) return;

        // Learn speed from the previous GCD's real length.
        if(s.LastStart is DateTime last && s.Expected > 0)
        {
            var interval = (now - last).TotalSeconds;
            var ratio = interval / Math.Max(0.5, s.Base);
            if(ratio is > 0.5 and < 1.1)
            {
                if(!speedRatios.TryGetValue(pc.EntityId, out var list)) speedRatios[pc.EntityId] = list = new List<double>();
                list.Add(ratio);
                if(list.Count > 60) list.RemoveAt(0);
            }

            if(s.GapSoFar > 0.05 && s.GapSoFar <= MaxClipGap)
            {
                c.Clips++;
                c.ClipTime += s.GapSoFar;
            }
            // Log it: when, between which GCDs, what was woven.
            if(s.GapSoFar > 0.05 && encounters.Current is { } pull)
            {
                var at = ((s.GapStarted ?? now) - pull.Start).TotalSeconds;
                c.Gaps.Add(new GcdGap
                {
                    At = Math.Max(0, at), Lost = s.GapSoFar, IsClip = s.GapSoFar <= MaxClipGap,
                    FromAction = s.LastGcd, ToAction = actionId,
                    Weaves = s.Weaves.ToList(),
                });
            }
        }
        s.Weaves.Clear();
        s.LastGcd = actionId;
        s.GapStarted = null;

        c.Gcds++;
        s.LastStart = now;
        s.GapSoFar = 0;
        s.Expected = ExpectedRecast(pc, baseRecast);
        s.Base = baseRecast;
        c.GcdEstimate = 2.5 * SpeedFactor(pc.EntityId);
    }

    private double ExpectedRecast(IPlayerCharacter pc, double baseRecast)
    {
        // You: read the game's GCD timer directly.
        if(pc.EntityId == Svc.Objects.LocalPlayer?.EntityId)
        {
            var am = ActionManager.Instance();
            var detail = am == null ? null : am->GetRecastGroupDetail(57);
            if(detail != null && detail->IsActive && detail->Total > 0.5f) return detail->Total;
        }
        return baseRecast * SpeedFactor(pc.EntityId);
    }

    // ------------------------------------------------------------------ per frame

    /// <summary>Adds this frame's time to each player's eligible/idle totals.</summary>
    public void Frame(Pull pull, double dt)
    {
        if(dt <= 0 || dt > 1) return;
        var enemyTargetable = Svc.Objects.Any(o => o is IBattleNpc b && b.IsTargetable && b.IsHostile() && b.CurrentHp > 0 && b.OwnerId is 0 or 0xE0000000);
        if(!enemyTargetable) return;

        var now = DateTime.Now;
        foreach(var c in pull.Combatants.Values)
        {
            if(Svc.Objects.SearchById(c.EntityId) is not IPlayerCharacter pc || pc.IsDead || pc.CurrentHp == 0) continue;

            // Nothing counts until their first GCD of the pull: the time it takes to get to the
            // boss (or the boss to become hittable) isn't lost uptime.
            var s = StateFor(c.EntityId);
            if(s.LastStart is not DateTime last) continue;
            c.Eligible += dt;
            var ready = last.AddSeconds(s.Expected);
            if(now > ready)
            {
                c.Idle += dt;
                if(s.GapSoFar == 0) s.GapStarted = now;
                s.GapSoFar += dt;
            }
        }
    }
}
