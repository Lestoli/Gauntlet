using System;
using System.Collections.Generic;
using System.Linq;

namespace Gauntlet.Sim;

// Which party mitigation goes on which hit, for the whole rest of a fight (the tanks' own is TankPlan's). The hits
// are known from the start, so the party spreads its cooldowns over them the way a group with a sheet does, instead
// of everyone pressing everything for the first one that hurts: each goes where it takes the most off the whole
// fight's danger. Works on numbers alone, off the game's own thread.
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
                // (two that each go on one or two of them are on different people)
                if (hits[i].Everyone || hits[k].Everyone) worth += (hits[i].Everyone && hits[k].Everyone ? 1.0 : 0.35) * Math.Max(0, Taken(k) - (hits[i].In - hits[k].In) * input.HealPerSecond / input.Health);
            return worth;
        }

        // How bad each hit is: it starts to matter once it takes half of somebody, a great deal more close to all of
        // them, and most of all where it kills. Whatever takes the most off the whole fight's sum is pressed.
        double Bad(int i, bool cliff)
        {
            var w = Weight(i);
            var over = Math.Max(0, w - 0.85);
            var bad = Math.Pow(Math.Max(0, w - 0.45), 2) + 6 * over + 25 * over * over;
            if (cliff && w > 0.95) bad += 3;
            return hits[i].Everyone ? bad : bad * 0.6;
        }
        double Around(float at, float seconds, bool cliff)
        {
            var sum = 0.0;
            for (var i = 0; i < hits.Count; i++)
                if (hits[i].In >= at && hits[i].In <= at + seconds + 7f) sum += Bad(i, cliff);
            return sum;
        }
        // Late enough to hold through whatever follows, early enough to be up.
        var moments = hits.Select(h => h.In).ToList();
        // What each press was worth when last looked at; one that nothing has changed near is not worked out again.
        var known = new Dictionary<(int, int, bool), double>();
        void Changed(float at)
        {
            foreach (var key in known.Keys.Where(k => MathF.Abs(moments[k.Item2] - at) < 45f).ToList()) known.Remove(key);
        }
        (Button B, float At, double Gain)? Best(bool cliff)
        {
            (Button B, float At, double Gain)? best = null;
            for (var bi = 0; bi < input.Buttons.Count; bi++)
                for (var mi = 0; mi < moments.Count; mi++)
                {
                    var (b, when) = (input.Buttons[bi], moments[mi]);
                    var at = MathF.Max(0f, when - (b.Seconds > 12f ? 3f : 2f));
                    if (when - at < 0.6f || b.Ready > at + 0.01f) continue;
                    if (uses.Any(u => u.B.Seat == b.Seat && u.B.Name == b.Name && MathF.Abs(u.At - at) < b.Recast + 0.5f)) continue;
                    if (uses.Any(u => u.B.Kind == b.Kind && u.At <= when && when <= u.At + u.B.Seconds)) continue;
                    if (!known.TryGetValue((bi, mi, cliff), out var gain))
                    {
                        var before = Around(at, b.Seconds, cliff);
                        if (before > 0.0005)
                        {
                            uses.Add((b, at));
                            gain = before - Around(at, b.Seconds, cliff);
                            uses.RemoveAt(uses.Count - 1);
                        }
                        known[(bi, mi, cliff)] = gain;
                    }
                    if (gain > 0.0005 && (best == null || gain > best.Value.Gain)) best = (b, at, gain);
                }
            return best;
        }
        for (var n = 0; n < 200 && Best(false) is { } take; n++) { uses.Add((take.B, take.At)); Changed(take.At); }
        // Then each is taken out and put wherever it, or another, does more, until nothing moves.
        for (var round = 0; round < 2; round++)
        {
            var moved = false;
            for (var k = fixedUses; k < uses.Count; k++)
            {
                var had = uses[k];
                var total = Enumerable.Range(0, hits.Count).Sum(i => Bad(i, true));
                uses.RemoveAt(k);
                Changed(had.At);
                var kept = uses.Count;
                for (var n = 0; n < 3 && Best(true) is { } next; n++) { uses.Add((next.B, next.At)); Changed(next.At); }
                if (Enumerable.Range(0, hits.Count).Sum(i => Bad(i, true)) < total - 0.001) { moved = true; continue; }
                foreach (var tried in uses.Skip(kept)) Changed(tried.At);
                uses.RemoveRange(kept, uses.Count - kept);
                uses.Insert(k, had);
                Changed(had.At);
            }
            if (!moved) break;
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
