using System;
using System.Collections.Generic;
using System.Linq;

namespace Gauntlet.Sim;

// Which mitigation goes on which tank buster, for the whole rest of a fight. A fight's busters are known from
// the start, so the tanks and healers plan as a group would: what is needed for each, what will be back for the
// next, who lends whom their short one, and where an invulnerability is worth more than everything else. Every
// choice for each hit is tried in order of time, keeping the best few hundred plans so far (a beam search).
// Works on numbers alone, away from the game's own thread.
public static class TankPlan
{
    // In: seconds from now. Points: before defence.
    public readonly record struct Hit(float In, int Seat, double Points, bool? Magic);

    // Owner: who presses it (a seat). Slot: buttons that share a recast have the same one (a tank's own short
    // mitigation and the one it gives the other tank). Extra: a further cut that only lasts the first 4 seconds.
    public sealed record Button(int Owner, string Name, string Slot, uint Id, float Recast, float Seconds, float Magic, float Physical, float Extra, double Shield, bool PerHit);

    // At: seconds from when the plan was asked for.
    public sealed class Press { public float At; public int Seat, Target; public Button Button = null!; public bool Done; }

    public sealed class Input
    {
        public List<Hit> Hits = [];
        public List<float> Raids = [];
        public readonly List<Button>[] Own = [[], []];
        public readonly Button?[] Gift = new Button?[2];
        public readonly Button?[] Invulnerable = new Button?[2];
        public readonly Button?[] Reprisal = new Button?[2];
        public List<Button> Healers = [];
        public readonly double[] Health = [1, 1];
        public double HealPerSecond;
        // Seconds from now until it is back, and until it runs out if it is up.
        public Dictionary<(int Owner, string Slot), (float Ready, float End)> State = [];
    }

    public sealed record Result(List<Press> Presses, List<string> Notes, float Lowest);

    private sealed class Node
    {
        public double Cost;
        public float[] Ready = [], End = [];
        public readonly float[] Health = [1f, 1f], At = [-99f, -99f];
        public Node? Before;
        public List<Press>? Pressed;
        // What it was, for the log: put into words only for the plan that is taken.
        public List<Hit> Hits = [];
        public List<Button> Used = [];
        public string How = "";
        public float Low = 1f;

        public Node Next(double cost) => new() { Cost = cost, Ready = (float[])Ready.Clone(), End = (float[])End.Clone(), Before = this };
    }

    private const int Width = 300;
    private const float Together = 4.5f;         // hits this close are taken on the same cooldowns
    private const float Raidwide = 0.8f;         // what the party still has up just after a raidwide, at the least

    public static Result Solve(Input input)
    {
        var slots = new Dictionary<(int, string), int>();
        int Index(Button b) { if (!slots.TryGetValue((b.Owner, b.Slot), out var i)) slots[(b.Owner, b.Slot)] = i = slots.Count; return i; }
        foreach (var b in input.Own.SelectMany(o => o).Concat(input.Healers).Concat(input.Gift.Concat(input.Invulnerable).Concat(input.Reprisal).OfType<Button>())) Index(b);

        var clusters = new List<List<Hit>>();
        for (var seat = 0; seat < 2; seat++)
        {
            List<Hit>? last = null;
            foreach (var hit in input.Hits.Where(h => h.Seat == seat).OrderBy(h => h.In))
                if (last != null && hit.In - last[^1].In <= Together) last.Add(hit);
                else clusters.Add(last = [hit]);
        }
        clusters = clusters.OrderBy(c => c[0].In).ThenBy(c => c[0].Seat).ToList();

        var first = new Node { Ready = Enumerable.Repeat(-1e6f, slots.Count).ToArray(), End = Enumerable.Repeat(-1e6f, slots.Count).ToArray() };
        foreach (var (key, state) in input.State)
            if (slots.TryGetValue(key, out var i)) (first.Ready[i], first.End[i]) = (state.Ready, state.End);
        List<Node> nodes = [first];
        foreach (var cluster in clusters)
        {
            var t = cluster[0].In;
            var seat = cluster[0].Seat;
            var other = 1 - seat;
            var otherBusy = input.Hits.Any(h => h.Seat == other && MathF.Abs(h.In - t) < 9f);
            var raided = input.Raids.Any(r => t - r is >= 0f and < 12f);
            var hurt = input.Raids.Any(r => t - r is >= 0f and < 6f);
            var next = new List<Node>();
            foreach (var node in nodes)
            {
                bool Back(Button b, float by) => node.Ready[Index(b)] <= MathF.Max(0f, t - by) + 0.01f;
                var own = input.Own[seat].Where(b => Back(b, 1.5f)).ToList();
                var running = input.Own[seat].Where(b => node.End[Index(b)] > t + 0.2f).Select(b => (Button: b with { Extra = 1f, Shield = 0 }, Left: node.End[Index(b)] - t)).ToList();
                var start = (float)Math.Min(1.0, node.Health[seat] + (t - node.At[seat]) * input.HealPerSecond * 1.3 / input.Health[seat]) - (hurt ? 0.12f : 0f);
                var help = new List<Button>();
                if (!otherBusy && input.Gift[other] is { } gift && Back(gift, 1.5f)) help.Add(gift);
                help.AddRange(input.Healers.Where(b => Back(b, 2f)));
                if (!raided)
                    for (var k = 0; k < 2; k++)
                        if (input.Reprisal[k] is { } reprisal && Back(reprisal, 2f)) { help.Add(reprisal); break; }

                for (var set = 0; set < 1 << own.Count; set++)
                {
                    var chosen = own.Where((_, i) => (set >> i & 1) != 0).ToList();
                    var before = -1;
                    foreach (var enough in new[] { 0.12f, 0.35f })
                    {
                        var up = running.Concat(chosen.Select(b => (Button: b, Left: b.Seconds - 1.2f))).ToList();
                        var (low, left) = Take(input, cluster, up, start, raided);
                        var lent = new List<Button>();
                        foreach (var b in help)
                        {
                            if (low >= enough) break;
                            up.Add((b, b.Seconds - 1.2f));
                            lent.Add(b);
                            (low, left) = Take(input, cluster, up, start, raided);
                        }
                        if (lent.Count == before) continue;
                        before = lent.Count;
                        var short_ = Math.Max(0, 0.12 - low) * 60 + (low <= 0.03f ? 20 : 0) + Math.Max(0, 0.35 - low) * 2;
                        var made = node.Next(node.Cost + short_ + chosen.Sum(b => b.Recast) / 90 * 0.02 + lent.Count * 0.01);
                        made.Pressed = [];
                        // The long ones first, the short one last: its best part is over in four seconds.
                        var early = 0;
                        foreach (var b in chosen.OrderBy(b => b.Slot == "Short" ? 0 : 1).ThenBy(b => b.Seconds)) Add(b, b.Slot == "Short" ? 0.9f : 1.6f + 0.7f * early++);
                        foreach (var b in lent) Add(b, b == input.Gift[other] ? 0.8f : 1.8f + 0.7f * lent.Count(x => x.Owner == b.Owner && lent.IndexOf(x) < lent.IndexOf(b)));
                        void Add(Button b, float ahead)
                        {
                            var at = MathF.Max(0f, t - ahead);
                            made.Ready[Index(b)] = at + b.Recast;
                            made.End[Index(b)] = at + b.Seconds;
                            made.Pressed!.Add(new Press { At = at, Seat = b.Owner, Target = seat, Button = b });
                        }
                        (made.Health[0], made.Health[1], made.At[0], made.At[1]) = (node.Health[0], node.Health[1], node.At[0], node.At[1]);
                        made.Health[seat] = MathF.Max(0.05f, left);
                        made.At[seat] = cluster[^1].In;
                        made.Low = low;
                        made.Hits = cluster;
                        made.Used = [.. chosen, .. lent];
                        next.Add(made);
                    }
                }
                if (input.Invulnerable[seat] is { } never)
                {
                    var still = node.End[Index(never)] > cluster[^1].In + 0.2f;
                    if (still || Back(never, 1.5f))
                    {
                        var made = node.Next(node.Cost + (still ? 0 : 0.5));
                        var at = MathF.Max(0f, t - 1.4f);
                        if (!still)
                        {
                            made.Ready[Index(never)] = at + never.Recast;
                            made.End[Index(never)] = at + never.Seconds;
                            made.Pressed = [new Press { At = at, Seat = seat, Target = seat, Button = never }];
                        }
                        (made.Health[0], made.Health[1], made.At[0], made.At[1]) = (node.Health[0], node.Health[1], node.At[0], node.At[1]);
                        // Holmgang and Living Dead leave their tank at one point of health.
                        if (never.Name is "Holmgang" or "Living Dead") { made.Health[seat] = 0.05f; made.At[seat] = cluster[^1].In; }
                        made.Hits = cluster;
                        made.How = (still ? "still under " : "") + never.Name;
                        next.Add(made);
                    }
                }
            }
            var seen = new HashSet<long>();
            nodes = [];
            foreach (var node in next.OrderBy(n => n.Cost))
            {
                // Two ways to the same cooldowns and health: the cheaper is enough.
                var key = 17L;
                foreach (var r in node.Ready) key = unchecked(key * 1_000_003 + (long)MathF.Max(t, r));
                for (var k = 0; k < 2; k++) key = unchecked(key * 1_000_003 + (long)(node.Health[k] * 50));
                if (!seen.Add(key)) continue;
                nodes.Add(node);
                if (nodes.Count >= Width) break;
            }
        }
        var presses = new List<Press>();
        var notes = new List<string>();
        var lowest = 1f;
        for (var node = nodes[0]; node?.Before != null; node = node.Before)
        {
            if (node.Pressed != null) presses.AddRange(node.Pressed);
            var on = node.Hits[0].Seat;
            notes.Add($"{node.Hits[0].In:0.0}s T{on + 1} x{node.Hits.Count}: " + (node.How.Length > 0 ? node.How
                : $"{string.Join(" + ", node.Used.Select(b => b.Owner == on ? b.Name : $"{b.Name} ({HealTest.Seats[b.Owner]})"))} -> {node.Low:P0}"));
            lowest = MathF.Min(lowest, node.Low);
        }
        notes.Reverse();
        return new Result(presses.OrderBy(p => p.At).ToList(), notes, lowest);
    }

    // The least health the tank is left on through these hits, and what it has after the last, as shares.
    private static (float Low, float Left) Take(Input input, List<Hit> hits, List<(Button Button, float Left)> up, float start, bool raided)
    {
        var max = input.Health[hits[0].Seat];
        double health = start * max, low = max, shield = up.Where(u => !u.Button.PerHit).Sum(u => u.Button.Shield);
        var from = hits[0].In;
        var last = from;
        foreach (var hit in hits)
        {
            health = Math.Min(max, health + (hit.In - last) * input.HealPerSecond);
            last = hit.In;
            var since = hit.In - from;
            var damage = hit.Points * (1 + JobStats.Luck) * JobStats.Through(19, hit.Magic) * (raided ? Raidwide : 1);
            foreach (var (b, left) in up)
            {
                if (since <= left) damage *= hit.Magic == false ? b.Physical : b.Magic;
                if (since <= 3.1f) damage *= b.Extra;
                if (b.PerHit) damage -= b.Shield;
            }
            damage = Math.Max(0, damage);
            var taken = Math.Min(shield, damage);
            shield -= taken;
            health -= damage - taken;
            low = Math.Min(low, health);
        }
        return ((float)(low / max), (float)(health / max));
    }
}
