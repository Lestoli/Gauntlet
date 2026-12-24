using System;
using System.Collections.Generic;
using System.Linq;

namespace Gauntlet.Sim;

// Which party mitigation goes on which hit, for the whole rest of a fight (the tanks' own is TankPlan's). The hits
// are known from the start, so the party spreads its cooldowns over them the way a group with a sheet does, instead
// of everyone pressing everything for the first one that hurts: first enough on each for everyone to live, the worst
// ones first, then what is left over on whichever hits hardest. Works on numbers alone, off the game's own thread.
public static class PartyPlan
{
    // Points: before defence, on whoever takes the most of it. Everyone: it is on the whole party.
    public readonly record struct Hit(float In, double Points, bool? Magic, bool Everyone);

    // Kind: buttons that don't add to one another (two tanks' Reprisals) have the same one.
    public sealed record Button(int Seat, string Name, string Kind, uint Id, float Recast, float Seconds, float Magic, float Physical, double Shield, float Ready);

    public sealed class Input
    {
        public List<Hit> Hits = [];
        public List<Button> Buttons = [];
        // Already meant for a buster by the tanks' plan: they cover the party too, and aren't back until later.
        public List<(int Seat, string Name, float At)> Taken = [];
        public double Health = 203_000;
        // A barrier healer's spell goes on everyone before each of these.
        public double Barrier;
        public double HealPerSecond = 25_000;
    }

    public sealed record Result(List<TankPlan.Press> Presses, List<string> Notes);

    public static Result Solve(Input input)
    {
        var hits = input.Hits.OrderBy(h => h.In).ToList();
        var uses = new List<(Button B, float At)>();
        foreach (var (seat, name, at) in input.Taken)
            if (input.Buttons.FirstOrDefault(b => b.Seat == seat && b.Name == name) is { } b) uses.Add((b, at));
        var fixedUses = uses.Count;

        bool Covers((Button B, float At) u, Hit h) => h.In >= u.At + 0.3f && h.In <= u.At + u.B.Seconds - 0.7f;
        double Taken(int i)
        {
            var h = hits[i];
            var share = h.Points * (1 + JobStats.Luck) * JobStats.Through(25, h.Magic);
            var shield = h.Everyone ? input.Barrier : 0;
            foreach (var kind in uses.Where(u => Covers(u, h)).GroupBy(u => u.B.Kind))
            {
                var b = kind.First().B;
                share *= h.Magic == false ? b.Physical : b.Magic;
                // A barrier is there for the first of the hits it covers.
                if (b.Shield > 0 && !hits.Take(i).Any(x => kind.Any(u => Covers(u, x)))) shield += b.Shield;
            }
            return Math.Max(0, share - shield) / input.Health;
        }
        // What it leaves somebody on, with what came just before still being healed.
        double Weight(int i)
        {
            var worth = Taken(i);
            for (var k = i - 1; k >= 0 && hits[i].In - hits[k].In < 7f; k--)
                worth += Math.Max(0, Taken(k) - (hits[i].In - hits[k].In) * input.HealPerSecond / input.Health);
            return worth;
        }

        foreach (var enough in new[] { 0.86, 0.68, 0.5 })
            foreach (var i in Enumerable.Range(0, hits.Count).OrderByDescending(Weight).ToList())
            {
                // (one that isn't on everyone is only seen to where it would kill)
                if (enough < 0.7 && !hits[i].Everyone) continue;
                for (var tries = 0; tries < 10 && Weight(i) > enough; tries++)
                {
                    var h = hits[i];
                    var before = Weight(i);
                    (Button B, float At, double Gain)? best = null;
                    foreach (var b in input.Buttons)
                    {
                        if (uses.Any(u => u.B.Kind == b.Kind && Covers(u, h))) continue;
                        // Late enough to hold through whatever follows, early enough to be up.
                        var at = MathF.Max(0f, h.In - (b.Seconds > 12f ? 3f : 2f));
                        if (h.In - at < 0.6f || b.Ready > at + 0.01f) continue;
                        if (uses.Any(u => u.B.Seat == b.Seat && u.B.Name == b.Name && MathF.Abs(u.At - at) < b.Recast + 0.5f)) continue;
                        uses.Add((b, at));
                        // Worth more the more it takes off here, and the sooner it is back.
                        var gain = (before - Weight(i)) / Math.Pow(b.Recast, 0.35);
                        uses.RemoveAt(uses.Count - 1);
                        if (gain > 0.001 && (best == null || gain > best.Value.Gain)) best = (b, at, gain);
                    }
                    if (best is not { } take) break;
                    uses.Add((take.B, take.At));
                }
            }

        var presses = new List<TankPlan.Press>();
        foreach (var seat in uses.Skip(fixedUses).GroupBy(u => u.B.Seat))
        {
            var last = -9f;
            foreach (var (b, at) in seat.OrderBy(u => u.At))
            {
                var when = MathF.Max(at, last + 0.7f);
                presses.Add(new TankPlan.Press { At = last = when, Seat = b.Seat, Target = b.Seat, Button = new TankPlan.Button(b.Seat, b.Name, b.Name, b.Id, b.Recast, b.Seconds, b.Magic, b.Physical, 1f, b.Shield, false) });
            }
        }
        var notes = hits.Select((h, i) => $"{h.In:0.0}s {string.Join(" + ", uses.Where(u => Covers(u, h)).Select(u => $"{u.B.Name} ({HealTest.Seats[u.B.Seat]})"))} -> {1 - Weight(i):P0}").ToList();
        return new Result(presses, notes);
    }
}
