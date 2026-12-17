using System;
using System.Collections.Generic;
using Dalamud.Game.ClientState.Conditions;
using Dalamud.Game.ClientState.Objects.SubKinds;
using ECommons.DalamudServices;
using LuminaAction = Lumina.Excel.Sheets.Action;
using LuminaStatus = Lumina.Excel.Sheets.Status;
using TerritoryType = Lumina.Excel.Sheets.TerritoryType;

namespace Tally;

/// <summary>
/// Splits combat into pulls and adds events to the current one. A pull starts at the first damage
/// dealt (or taken by an enemy from a DoT) and ends once you're out of combat and nothing has
/// happened for a few seconds. Its length runs from the first to the last event, like ACT.
/// </summary>
public sealed class Encounters
{
    public const uint TickFlag = 0x80000000;  // key = TickFlag | statusId
    public const uint PetFlag = 0x40000000;   // key = PetFlag | actionId
    public const uint UnattributedTick = TickFlag;

    private readonly Configuration config;
    private int counter;

    /// <summary>Oldest first.</summary>
    public List<Pull> Pulls { get; } = new();
    public Pull? Current => Pulls.Count > 0 && Pulls[^1].Live ? Pulls[^1] : null;

    public Encounters(Configuration config)
    {
        this.config = config;
        Uptime = new Uptime(this);
    }

    public Uptime Uptime { get; }

    /// <summary>The current pull's entry for this player (created if needed), or null outside a pull.</summary>
    public Combatant? CombatantFor(IPlayerCharacter pc)
    {
        var pull = Current;
        if(pull == null) return null;
        if(!pull.Combatants.TryGetValue(pc.EntityId, out var c))
        {
            c = new Combatant { EntityId = pc.EntityId, Name = pc.Name.ToString(), JobId = pc.ClassJob.RowId };
            pull.Combatants[pc.EntityId] = c;
        }
        return c;
    }

    public void Update(double dt)
    {
        var cur = Current;
        if(cur == null) return;
        Uptime.Frame(cur, dt);
        var inCombat = Svc.Condition[ConditionFlag.InCombat];
        if(!inCombat && (DateTime.Now - cur.LastEvent).TotalSeconds > config.EndGraceSeconds)
        {
            cur.End = cur.LastEvent > cur.Start ? cur.LastEvent : cur.Start.AddSeconds(1);
            if(cur.TotalDamage < config.MinPullDamage) Pulls.Remove(cur);
        }
    }

    public void Clear() => Pulls.Clear();

    private Pull? PullFor(bool canStart)
    {
        var cur = Current;
        if(cur != null) return cur;
        if(!canStart) return null;

        var territory = Svc.ClientState.TerritoryType;
        var pull = new Pull
        {
            Number = ++counter,
            Start = DateTime.Now,
            LastEvent = DateTime.Now,
            Territory = territory,
            ZoneName = Svc.Data.GetExcelSheet<TerritoryType>().GetRowOrDefault(territory)?.PlaceName.ValueNullable?.Name.ToString() ?? "",
        };
        Pulls.Add(pull);
        while(Pulls.Count > Math.Max(1, config.PullsKept)) Pulls.RemoveAt(0);
        return pull;
    }

    private SkillStats Skill(Pull pull, IPlayerCharacter owner, uint key, Func<(string Name, uint Icon)> describe, bool tick, bool pet)
    {
        if(!pull.Combatants.TryGetValue(owner.EntityId, out var c))
        {
            c = new Combatant { EntityId = owner.EntityId };
            pull.Combatants[owner.EntityId] = c;
        }
        c.Name = owner.Name.ToString();
        c.JobId = owner.ClassJob.RowId;

        if(!c.Skills.TryGetValue(key, out var s))
        {
            var (name, icon) = describe();
            s = new SkillStats { Key = key, Name = name, Icon = icon, IsTick = tick, IsPet = pet };
            c.Skills[key] = s;
        }
        pull.LastEvent = DateTime.Now;
        return s;
    }

    // ------------------------------------------------------------------ recording

    public void AddHit(IPlayerCharacter owner, uint actionId, bool pet, long amount, bool crit, bool dh)
    {
        var pull = PullFor(canStart: true);
        if(pull == null) return;
        var key = pet ? PetFlag | actionId : actionId;
        var s = Skill(pull, owner, key, () => ActionInfo(actionId, pet), false, pet);
        s.Damage += amount;
        s.Hits++;
        if(crit) s.Crits++;
        if(dh) s.DirectHits++;
        if(amount > s.MaxHit) s.MaxHit = amount;
    }

    public void AddHeal(IPlayerCharacter owner, uint actionId, bool pet, long amount, bool crit)
    {
        var pull = PullFor(canStart: false); // heals alone don't start a pull
        if(pull == null) return;
        var key = pet ? PetFlag | actionId : actionId;
        var s = Skill(pull, owner, key, () => ActionInfo(actionId, pet), false, pet);
        s.Healing += amount;
        s.Heals++;
        if(crit) s.HealCrits++;
    }

    public void AddTick(IPlayerCharacter owner, uint statusId, long amount, bool heal)
    {
        var pull = PullFor(canStart: !heal);
        if(pull == null) return;
        var key = TickFlag | statusId;
        var s = Skill(pull, owner, key, () => StatusInfo(statusId, heal), true, false);
        if(heal)
        {
            s.Healing += amount;
            s.Heals++;
        }
        else
        {
            s.Damage += amount;
            s.Hits++;
            if(amount > s.MaxHit) s.MaxHit = amount;
        }
    }

    private const int MaxLoggedHitsPerAttack = 300;

    /// <summary>A counted player took damage from an enemy attack or DoT.</summary>
    public void AddTaken(IPlayerCharacter victim, uint key, Func<(string Name, uint Icon)> describe, string source,
        long amount, bool crit, bool blocked, bool parried, bool tick)
    {
        var pull = PullFor(canStart: true);
        if(pull == null) return;
        var c = CombatantFor(victim)!;
        if(!c.Taken.TryGetValue(key, out var t))
        {
            var (name, icon) = describe();
            t = new TakenStats { Key = key, Name = name, Icon = icon };
            c.Taken[key] = t;
        }
        t.Damage += amount;
        t.Hits++;
        if(amount > t.MaxHit) t.MaxHit = amount;
        if(t.Log.Count < MaxLoggedHitsPerAttack)
        {
            t.Log.Add(new TakenHit
            {
                PullTime = (DateTime.Now - pull.Start).TotalSeconds,
                Amount = amount,
                Source = source,
                Crit = crit,
                Blocked = blocked,
                Parried = parried,
                IsTick = tick,
                Statuses = Snapshot(victim),
            });
        }
        pull.LastEvent = DateTime.Now;
    }

    /// <summary>Every status on the player right now: mitigations, shields, vulnerabilities...</summary>
    private static List<StatusSnap> Snapshot(IPlayerCharacter pc)
    {
        var list = new List<StatusSnap>();
        var sheet = Svc.Data.GetExcelSheet<LuminaStatus>();
        foreach(var s in pc.StatusList)
        {
            if(s.StatusId == 0) continue;
            var row = sheet.GetRowOrDefault(s.StatusId);
            var name = row?.Name.ToString() ?? "";
            if(name.Length == 0) continue;
            var buff = row?.StatusCategory != 2; // 2 = detrimental
            list.Add(new StatusSnap(name, row?.Icon ?? 0u, buff, (byte)s.Param));
        }
        return list;
    }

    public static (string, uint) EnemyActionInfo(uint actionId) => ActionInfo(actionId, false);
    public static (string, uint) EnemyTickInfo(uint statusId)
    {
        var (name, icon) = StatusInfo(statusId, false);
        return (name, icon);
    }

    private static (string, uint) ActionInfo(uint actionId, bool pet)
    {
        var row = Svc.Data.GetExcelSheet<LuminaAction>().GetRowOrDefault(actionId);
        var name = actionId is 7 or 8 ? "Auto-attack" : row?.Name.ToString() is { Length: > 0 } n ? n : $"Action {actionId}";
        return (pet ? $"{name} (pet)" : name, row?.Icon ?? 0u);
    }

    private static (string, uint) StatusInfo(uint statusId, bool heal)
    {
        if(statusId == 0) return (heal ? "Ground / other HoT" : "Ground / other DoT", 0);
        var row = Svc.Data.GetExcelSheet<LuminaStatus>().GetRowOrDefault(statusId);
        var name = row?.Name.ToString() is { Length: > 0 } n ? n : $"Status {statusId}";
        return ($"{name} ({(heal ? "HoT" : "DoT")})", row?.Icon ?? 0u);
    }
}
