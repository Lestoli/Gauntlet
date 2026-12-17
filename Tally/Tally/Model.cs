using System;
using System.Collections.Generic;
using System.Linq;

namespace Tally;

/// <summary>Totals for one skill (or one DoT/HoT) of one combatant.</summary>
public sealed class SkillStats
{
    public uint Key;           // action id, or DotKey(statusId) for ticks
    public string Name = "";
    public uint Icon;
    public bool IsTick;        // DoT/HoT tick
    public bool IsPet;

    public long Damage;
    public int Hits;
    public int Crits;
    public int DirectHits;
    public long MaxHit;

    public long Healing;
    public int Heals;
    public int HealCrits;
}

/// <summary>A status on a player at the moment they were hit.</summary>
public sealed record StatusSnap(string Name, uint Icon, bool Buff, byte Stacks);

/// <summary>One hit a player took.</summary>
public sealed class TakenHit
{
    public double PullTime;
    public long Amount;
    public string Source = "";
    public bool Blocked;
    public bool Parried;
    public bool Crit;
    public bool IsTick;
    public List<StatusSnap> Statuses = new();
}

/// <summary>Everything a player took from one enemy attack (or DoT).</summary>
public sealed class TakenStats
{
    public uint Key;
    public string Name = "";
    public uint Icon;
    public long Damage;
    public int Hits;
    public long MaxHit;
    public readonly List<TakenHit> Log = new();
}

/// <summary>One button press: when in the pull, what, and whether it was a GCD (cast bars at their start).</summary>
public sealed class ActionUse
{
    public double At;
    public uint Action;
    public bool Gcd;
    public bool Cast;
}

/// <summary>One player (pets are folded into their owner).</summary>
public sealed class Combatant
{
    public uint EntityId;
    public string Name = "";
    public uint JobId;
    public readonly Dictionary<uint, SkillStats> Skills = new();
    public readonly Dictionary<uint, TakenStats> Taken = new();
    /// <summary>Every action used this pull, in order (for the analysis page).</summary>
    public readonly List<ActionUse> Uses = new();
    public long DamageTaken => Taken.Values.Sum(t => t.Damage);

    public long Damage => Skills.Values.Sum(s => s.Damage);
    public long Healing => Skills.Values.Sum(s => s.Healing);
    public int Hits => Skills.Values.Sum(s => s.Hits);
    public int Crits => Skills.Values.Sum(s => s.Crits);
    public int DirectHits => Skills.Values.Sum(s => s.DirectHits);
    public long MaxHit => Skills.Values.Count == 0 ? 0 : Skills.Values.Max(s => s.MaxHit);

    // --- GCD uptime (see Uptime.cs) ---
    /// <summary>Seconds a hostile was targetable and this player was alive.</summary>
    public double Eligible;
    /// <summary>Of those, seconds the GCD wasn't rolling.</summary>
    public double Idle;
    public int Clips;
    public double ClipTime;
    public int Gcds;
    /// <summary>Their estimated 2.5s-GCD speed (e.g. 2.40).</summary>
    public double GcdEstimate;
    /// <summary>Every clip and longer idle gap, in order.</summary>
    public readonly List<GcdGap> Gaps = new();

    public double UptimePct => Eligible <= 0 ? 100 : Math.Clamp(100.0 * (1 - Idle / Eligible), 0, 100);
}

/// <summary>
/// The GCD stopped rolling between two GCDs: a clip (short, usually from weaving too much or
/// late) or a longer idle gap (moving, dead time, forgot a button).
/// </summary>
public sealed class GcdGap
{
    /// <summary>Seconds into the pull when the GCD was ready but not pressed.</summary>
    public double At;
    public double Lost;
    public bool IsClip;
    public uint FromAction;
    public uint ToAction;
    /// <summary>oGCDs used between the two GCDs.</summary>
    public List<uint> Weaves = new();
}

/// <summary>One pull: combat start to combat end.</summary>
public sealed class Pull
{
    public int Number;
    public DateTime Start;
    public DateTime LastEvent;
    public DateTime? End;
    public uint Territory;
    public string ZoneName = "";
    public readonly Dictionary<uint, Combatant> Combatants = new();

    public bool Live => End == null;
    public double Seconds => Math.Max(1, ((End ?? DateTime.Now) - Start).TotalSeconds);
    public long TotalDamage => Combatants.Values.Sum(c => c.Damage);
    public long TotalHealing => Combatants.Values.Sum(c => c.Healing);
    public long TotalTaken => Combatants.Values.Sum(c => c.DamageTaken);
}
