using System;
using System.Collections.Generic;
using System.Linq;
using AnoMech.Core.Game;
using AnoMech.Core.SimObjects;

namespace Gauntlet.Sim;

// Who the boss is on: whoever has done the most to it. Everybody's own total of damage dealt and healing done, ten times
// over for what is done under a tank's stance. Kept by whoever runs the fight, for all eight.
public static class Threat
{
    public const double Stanced = 10.0;
    private static readonly Dictionary<uint, ushort> On = new() { [28] = 79, [48] = 91, [3629] = 743, [16142] = 1833 };
    private static readonly Dictionary<uint, ushort> Off = new() { [32065] = 79, [32066] = 91, [32067] = 743, [32068] = 1833 };
    private const uint Shirk = 7537;

    private static readonly double[] points = new double[8];
    // Kept from one pull to the next, as in the game.
    private static readonly bool[] stance = new bool[8];
    private static SimWorld? begun;
    // (a guest never begins a fight of its own, but its stance is still its own to see)
    private static SimWorld? world => begun ?? AnoMech.Plugin.Game?.World;

    public static double Of(int seat) => seat is >= 0 and < 8 ? points[seat] : 0;
    public static bool InStance(int seat) => seat is >= 0 and < 8 && stance[seat];
    private static double Most => points.Max();

    public static ushort StanceOf(byte job) => job switch { 1 or 19 => 79, 3 or 21 => 91, 32 => 743, 37 => 1833, _ => 0 };

    private static int SeatOf(SimCharacter? who)
    {
        if (who != null && world != null)
            for (var i = 0; i < 8; i++)
                if (ReferenceEquals(world.Party.Get(i), who)) return i;
        return -1;
    }

    // A pull begins: nobody has done anything yet. Whoever had their stance on still has.
    public static void Begin(SimWorld of)
    {
        begun = of;
        Array.Clear(points);
        for (var seat = 0; seat < 8; seat++)
        {
            var member = of.Party.Get(seat);
            var status = StanceOf((member as ISimPartyMember)?.ClassJob ?? 0);
            // Bots see to their own (Hold); a player who came in with it on has it on.
            if (member is null or SimPartyNpc || status == 0) { stance[seat] = false; continue; }
            if (ReferenceEquals(member, of.Party.Player) && AnoMech.Plugin.ObjectTable?.LocalPlayer?.StatusList is { } mine)
                try { stance[seat] |= mine.Any(s => s.StatusId == status); } catch (Exception) { }
            if (stance[seat] && !member.HasStatus(status)) member.AddStatus(status, 0f);
        }
    }

    // A new boss has seen none of what was done to the last one.
    public static void NewBoss() => Array.Clear(points);

    public static void Add(SimCharacter? who, double amount) => Add(SeatOf(who), amount);
    public static void Add(int seat, double amount)
    {
        if (seat is < 0 or > 7 || !(amount > 0)) return;
        points[seat] += stance[seat] ? amount * Stanced : amount;
    }

    public static void Mine(double amount) => Add(world?.Party.Player, amount);

    public static void Fell(int seat) => points[seat] = 0;

    // Provoke: straight to the top, and a little over it.
    public static void ToTop(int seat) => points[seat] = Math.Max(points[seat], Most * 1.1 + 1);

    // A bot tank's stance: on while the boss is its to hold.
    public static void Hold(int seat, bool on)
    {
        if (stance[seat] == on || world?.Party.Get(seat) is not SimPartyNpc bot || StanceOf(bot.ClassJob) is not (not 0 and var status)) return;
        stance[seat] = on;
        if (on) bot.AddStatus(status, 0f); else bot.RemoveStatus(status);
    }

    // Handed to the other tank: a quarter of it.
    public static void Hand(int from, int to)
    {
        if (from < 0 || to < 0 || from == to) return;
        var part = points[from] * 0.25;
        points[from] -= part;
        points[to] += part;
    }

    // A button a player pressed: a stance on or off, or Shirk. show: the status is this client's to put up (the player's own is).
    public static void Pressed(SimCharacter? who, uint actionId, ulong target, bool show = true)
    {
        var seat = SeatOf(who);
        if (seat < 0 || who == null) return;
        if (On.TryGetValue(actionId, out var status))
        {
            // The same button takes it off again, should the client not have turned it into its Release.
            stance[seat] = !stance[seat];
            Show(who, status, stance[seat], show);
        }
        else if (Off.TryGetValue(actionId, out var gone))
        {
            stance[seat] = false;
            Show(who, gone, false, show);
        }
        else if (actionId == Shirk && world != null)
            for (var i = 0; i < 8; i++)
                if (world.Party.Get(i) is { } to && (ulong)to.GameObjectId == target && to.IsAlive()) Hand(seat, i);
    }

    private static void Show(SimCharacter who, ushort status, bool on, bool show)
    {
        if (!show) return;
        if (!on) who.RemoveStatus(status);
        else if (!who.HasStatus(status)) who.AddStatus(status, 0f);
    }

    // Who it turns to now: the living one with the most, or -1 while nobody has done a thing.
    public static int Top()
    {
        var best = -1;
        for (var i = 0; i < 8; i++)
            if (points[i] > 0 && world?.Party.Get(i) is { } member && member.IsAlive() && (best < 0 || points[i] > points[best])) best = i;
        return best;
    }

    // The player's own share of the most anyone has, for the enemy list (0 to 100).
    public static byte Share(SimCharacter? who) => SeatOf(who) is var seat and >= 0 && Most > 0 ? (byte)Math.Clamp(points[seat] / Most * 100.0, 1, 100) : (byte)100;
}
