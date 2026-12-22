using System;
using AnoMech.Core.SimObjects;

namespace Gauntlet.Sim;

// What a job's gear makes of it at level 100: its health, how much of a physical and of a magic hit its defence
// takes off, and what a point of its cure potency heals. Health is what each job had in a recorded clear of
// Dancing Mad (food and the full party's bonus included; jobs that weren't in it by the same formula and gear).
// Defence is the sum of the i790 armour the job wears, over the game's own formula: 15 x defence / 2780, in
// percent. Cures are from the same clear: 82 health per potency from a healer, 63 from anyone else.
public static class JobStats
{
    public const double Mastery = 0.8;                  // Tank Mastery: a tank takes 20% less of everything
    public const double Luck = 0.05, HealLuck = 0.03;   // how far a hit and a heal vary either way
    public const double HealCritRate = 0.30, HealCrit = 1.6;

    public static bool IsTank(byte job) => job is 1 or 3 or 19 or 21 or 32 or 37;
    public static bool IsHealer(byte job) => job is 6 or 24 or 28 or 33 or 40;
    private static bool IsCaster(byte job) => job is 7 or 25 or 26 or 27 or 35 or 36 or 42;

    public static uint MaxHealth(byte job) => job switch
    {
        21 or 3 => 325_333,
        1 or 19 or 32 or 37 => 325_133,
        22 or 39 or 4 => 227_580,
        20 or 2 => 226_628,
        41 => 226_668,
        34 => 226_588,
        30 or 29 => 226_548,
        5 or 23 or 31 or 38 => 226_488,
        _ => 205_237,
    };

    // The share of a hit that gets through defence and the tanks' trait. magic: true or false for a hit of that
    // kind; null for one of neither, which goes by the usual armour of the role.
    public static double Through(byte job, bool? magic)
    {
        if (IsTank(job)) return (1 - 0.40) * Mastery;
        var defence = magic switch
        {
            true => IsCaster(job) || IsHealer(job) ? 0.28 : 0.22,
            false => IsCaster(job) || IsHealer(job) ? 0.16 : job is 4 or 22 or 39 ? 0.28 : 0.22,
            null => 0.22,
        };
        return 1 - defence;
    }

    // A hit written as a share of the health of whoever it is for (a tank's, or a damage dealer's), as the number
    // the game would have: what does that to one of them in their gear and nothing else.
    public static double Base(double percent, bool onTank)
        => percent / 100.0 * (onTank ? 325_133 / ((1 - 0.40) * Mastery) : 226_600 / (1 - 0.22));

    public static byte JobOf(SimCharacter member) => (member as ISimPartyMember)?.ClassJob ?? 0;
}
