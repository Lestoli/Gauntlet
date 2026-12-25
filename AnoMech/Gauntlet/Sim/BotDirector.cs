using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech.Core.Game.Ai;
using AnoMech.Core.SimObjects;
using Gauntlet.Engine;
using Gauntlet.Model;

namespace Gauntlet.Sim;

// The strat picker entry the simulator needs to seat bots at all.
public sealed class GauntletAi : IScenarioAi
{
    public string Name => "Bots follow the fight's plan";
}

// Moves the bot seats of a Gauntlet run. Two layers: the fight's written plan says where each seat
// belongs at each moment (the strat, as described by whoever wrote the fight), and on top of it
// a bot standing in a telegraphed attack that isn't a soak steps to the nearest clear ground and
// comes back afterwards. Seats held by people are never moved, only counted when spots are dealt.
public sealed class BotDirector(SimWorld world, FightDef fight, MechanicRunner runner, Func<SimEnemy?> boss, Func<string?> aggro, Action<int> takeAggro,
    Func<IEnumerable<(Vector3 Position, Vector3 Target, string Slot)>> chasers)
{
    private static readonly string[] Slots = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];
    private const float DodgeLookAhead = 3.5f;
    private const float DodgeMargin = 1.2f;
    private const float OrbBerth = 3.5f;

    private readonly Vector3?[] planned = new Vector3?[8];
    private readonly float[] speed = [6f, 6f, 6f, 6f, 6f, 6f, 6f, 6f];
    private readonly bool[] dodging = new bool[8];
    private readonly int[] following = [-1, -1, -1, -1, -1, -1, -1, -1];
    // A tank swap under way: the new tank walks into the old one's spot in front of the boss first
    // and only then provokes, so the boss never has to turn.
    private int swapTaker = -1;
    private float swapLeft;
    private Vector3? swapHome;
    private float lastElapsed;
    private readonly HashSet<BotStepDef> done = [];
    private float sinceDecision;
    private bool thrown;
    private readonly bool[] inAir = new bool[8];
    private readonly Vector3[] stoodAt = new Vector3[8];
    private int phase = -1;

    private Vector3 Center => fight.Center.ToVector3();

    public void Tick(float deltaSeconds)
    {
        // A new phase, or the same phase's timeline starting over.
        if (phase != runner.Phase || runner.Elapsed < lastElapsed)
        {
            phase = runner.Phase;
            done.Clear();
        }
        lastElapsed = runner.Elapsed;
        foreach (var step in fight.BotPlan)
            if (step.Phase == phase && step.Time <= runner.Elapsed && done.Add(step))
                Apply(step);

        if (swapTaker >= 0)
        {
            swapLeft -= deltaSeconds;
            var taker = world.Party.Get(swapTaker);
            var holder = Array.IndexOf(Slots, aggro() ?? "");
            var there = holder >= 0 && taker != null && Vector3.Distance(taker.Position, world.Party.Get(holder).Position) < 1.2f;
            if (taker == null || !taker.IsAlive() || Slots[swapTaker] == aggro()) swapTaker = -1;
            else if (there || swapLeft <= 0f)
            {
                var seat = swapTaker;
                swapTaker = -1;
                takeAggro(seat);
            }
        }

        // Back on their feet after being thrown: straight on with what comes next.
        var up = Enumerable.Range(0, 8).Any(s => world.Party.Get(s) is SimPartyNpc { IsForcedMoving: true });
        if (thrown && !up) sinceDecision = 1f;
        thrown = up;
        sinceDecision += deltaSeconds;
        if (sinceDecision < 0.2f) return;
        sinceDecision = 0f;
        for (var seat = 0; seat < 8; seat++)
        {
            if (world.Party.Get(seat) is not SimPartyNpc bot || !bot.IsAlive()) continue;
            // Thrown from where it was told to stand: that no longer holds, or it would walk back there as it lands.
            if (bot.IsForcedMoving)
            {
                if (!inAir[seat] && planned[seat] is { } stood && Vector3.Distance(stood, stoodAt[seat]) < 2f && bot.MoveDestination is { } landing) planned[seat] = ToFight(landing);
                inAir[seat] = true;
                continue;
            }
            inAir[seat] = false;
            stoodAt[seat] = ToFight(bot.Position);
            if (following[seat] >= 0 && world.Party.Get(following[seat]) is { } leader && leader.IsAlive())
                planned[seat] = ToFight(leader.Position);
            var home = planned[seat] ?? ToFight(bot.Position);
            var target = home;
            if (fight.BotsDodge && Threatened(home, Slots[seat]))
            {
                target = NearestClear(home, Slots[seat]) ?? home;
                dodging[seat] = true;
            }
            else if (!dodging[seat] && planned[seat] == null) continue;
            else dodging[seat] = false;
            // Never walk through something on the way: round its side instead.
            if (fight.BotsDodge) target = Around(ToFight(bot.Position), target, Slots[seat]);
            var local = target - Center;
            if (Vector3.DistanceSquared(bot.MoveDestination ?? bot.Position, local) > 0.01f)
                bot.MoveTo(local, MathF.Max(speed[seat], dodging[seat] ? AiManager.RunSpeed : 0f));
        }
    }

    private Vector3 ToFight(Vector3 local) => local + Center;

    // A fight script's own order for one seat: it stands until the plan or the script says otherwise.
    public void Order(string slot, Vector3 fightSpot, float moveSpeed = 6f)
    {
        var seat = Array.IndexOf(Slots, slot);
        if (seat < 0) return;
        planned[seat] = fightSpot;
        speed[seat] = moveSpeed <= 0f ? 6f : moveSpeed;
        following[seat] = -1;
    }

    // The boss turned to a new tank: a bot taking over stands where the old one tanked.
    public void TakeOver(int fromSeat, int toSeat)
    {
        if (fromSeat is < 0 or > 7 || toSeat is < 0 or > 7) return;
        // They trade places: the new tank to the tanking spot, the old one to where the new one stood.
        var home = swapHome;
        swapHome = null;
        (planned[toSeat], planned[fromSeat]) = (planned[fromSeat] ?? planned[toSeat], home ?? planned[toSeat] ?? planned[fromSeat]);
        following[toSeat] = -1;
        following[fromSeat] = -1;
    }

    private void Apply(BotStepDef step)
    {
        if (step.IfMechanic.Length > 0 && !runner.Picked.ContainsKey(step.IfMechanic)) return;
        var picked = step.TargetOf.Length > 0 && runner.Picked.TryGetValue(step.TargetOf, out var p) ? p : null;
        var notPicked = step.NotTargetOf.Length > 0 && runner.Picked.TryGetValue(step.NotTargetOf, out var n) ? n : null;
        var seats = new List<int>();
        for (var seat = 0; seat < 8; seat++)
        {
            // The dead are given their orders too, so that someone raised goes where the party now is.
            if (world.Party.Get(seat) is not { } member) continue;
            var slot = Slots[seat];
            // Before the boss has picked anyone, the first tank is the one who will have it.
            var holder = aggro() ?? "T1";
            var role = slot == holder ? "MT" : slot is "T1" or "T2" && holder is "T1" or "T2" ? "OT" : "";
            if (step.Seats.Count > 0 && !step.Seats.Contains(slot, StringComparer.OrdinalIgnoreCase)
                && !(role.Length > 0 && step.Seats.Contains(role, StringComparer.OrdinalIgnoreCase))) continue;
            if (step.TargetOf.Length > 0 && picked?.Contains(slot) != true) continue;
            if (notPicked?.Contains(slot) == true) continue;
            if (step.Status != 0 && !member.HasStatus((ushort)step.Status)) continue;
            if (step.NoStatus != 0 && member.HasStatus((ushort)step.NoStatus)) continue;
            seats.Add(seat);
        }
        int Rank(int seat)
        {
            var index = step.Priority.FindIndex(s => s.Equals(Slots[seat], StringComparison.OrdinalIgnoreCase));
            return index < 0 ? 100 + seat : index;
        }
        seats = seats.OrderBy(Rank).ToList();
        if (step.PickIndex >= 0) seats = step.PickIndex < seats.Count ? [seats[step.PickIndex]] : [];
        if (step.TakeAggro)
        {
            var taker = seats.FirstOrDefault(s => world.Party.Get(s) is SimPartyNpc npc && npc.IsAlive() && Slots[s] != aggro(), -1);
            if (taker < 0) return;
            var holder = Array.IndexOf(Slots, aggro() ?? "");
            if (holder < 0 || world.Party.Get(holder) is not { } mt || !mt.IsAlive()) { takeAggro(taker); return; }
            swapTaker = taker;
            swapLeft = 2.5f;
            swapHome = planned[taker] ?? ToFight(world.Party.Get(taker).Position);
            planned[taker] = ToFight(mt.Position);
            speed[taker] = AiManager.RunSpeed;
            following[taker] = -1;
            return;
        }

        for (var i = 0; i < seats.Count; i++)
        {
            Vector3? spot;
            following[seats[i]] = -1;
            var leaderName = step.FollowSeat.Length > 0 ? step.FollowSeat
                : step.FollowTargetOf.Length > 0 && runner.Picked.TryGetValue(step.FollowTargetOf, out var marked) && marked.Count > 0 ? marked[0] : "";
            if (step.FollowSeat.Length > 0 || step.FollowTargetOf.Length > 0)
            {
                var leader = Array.FindIndex(Slots, s => s.Equals(leaderName, StringComparison.OrdinalIgnoreCase));
                spot = leader >= 0 && world.Party.Get(leader) is { } l ? ToFight(l.Position) : null;
                if (spot != null && leader != seats[i]) following[seats[i]] = leader;
            }
            else if (step.ToMechanic.Length > 0)
            {
                spot = runner.Pending.FirstOrDefault(h => h.Mechanic.Name == step.ToMechanic) is { } there ? there.Origin() : null;
            }
            else if (step.ToMarker.Length > 0)
            {
                var from = world.Party.Get(seats[i]) is { } self ? ToFight(self.Position) : Center;
                spot = !runner.Markers.TryGetValue(step.ToMarker, out var marks) || marks.Count == 0 ? null
                    : step.MarkerByOrder ? marks[Math.Min(i, marks.Count - 1)]
                    : marks.OrderBy(m => Vector3.DistanceSquared(m, from)).First();
            }
            else if (step.BossDistance > 0f)
            {
                var around = boss() is { IsActive: true } b ? ToFight(b.Position) : Center;
                spot = around + Shapes.Direction(Shapes.GroundRotation(step.Bearing)) * step.BossDistance;
            }
            else spot = step.Spots.Count == 0 ? null : step.Spots[Math.Min(i, step.Spots.Count - 1)].ToVector3();
            if (spot == null) continue;
            planned[seats[i]] = spot;
            speed[seats[i]] = step.Speed <= 0f ? 6f : step.Speed;
        }
    }

    // In the way of something about to land that standing there doesn't help with. A bot's own
    // spread marker follows it, so that one can't be dodged; everyone else's can.
    private bool Threatened(Vector3 point, string slot)
    {
        // An orb goes off on whoever it touches, so nobody but its own player stands on it or
        // anywhere along the line it has left to travel.
        foreach (var (at, to, owner) in chasers())
        {
            if (owner == slot) continue;
            var line = to - at;
            var length = line.Length();
            var along = length < 0.01f ? 0f : Math.Clamp(Vector3.Dot(point - at, line) / (length * length), 0f, 1f);
            if (Vector3.DistanceSquared(point, at + line * along) <= OrbBerth * OrbBerth) return true;
        }
        foreach (var hit in runner.Pending)
        {
            if (hit.At - runner.Elapsed > DodgeLookAhead) continue;
            var m = hit.Mechanic;
            // Something shared is stood in, not run from; something arena-wide can't be run from.
            if (m.MinPlayersInAttack > 0 || m.MaxPlayersInAttack > 0 || m.SplitDamage || m.AoeSize >= 40f) continue;
            var placed = hit.Placed?.Invoke() == true;
            if (hit.SourceSlot == slot && m.MechanicType == 1 && m.TargetAlteration == 0 && m.RealtimePosition && !placed) continue;
            // A line or cone aimed at the bot itself follows it too; it is everyone else's it has to stay out of.
            if (hit.SourceSlot == slot && m.FacePlayerNames.Count > 0 && m.FaceRealtimePosition) continue;
            // What will be left where someone else is standing isn't anywhere yet.
            if (m.StaysWhereItLands && !placed && hit.SourceSlot != slot && m.ConsequencesOnRepeatsOnly && hit.At - runner.Elapsed > 1.5f) continue;
            // Nothing to fear from what does no harm: no damage, and no consequence but taking a status off.
            if (m.Consequences.All(c => c.StatusConsequenceCleanse && !c.Kill && !c.Knockback) && !m.Kill && !m.Trap && m.DamagePercent <= 0f) continue;
            // A bot's own bait (a puddle dropped where it stood) only needs clearing by a step;
            // the wide berth is for other people's.
            // A line or cone aimed at someone else moves with them: the plan spaces everyone for it, and a
            // wide berth round each of seven of them leaves nowhere to stand.
            var aimed = m.FacePlayerNames.Count > 0 && m.FaceRealtimePosition;
            if (Inside(m, hit.Origin(), hit.Rotation(), point, hit.SourceSlot == slot && !m.Trap ? 0.2f : aimed ? 0.3f : DodgeMargin)) return true;
        }
        return false;
    }

    // The shape grown by a margin, so a bot doesn't stop with its toes on the edge.
    private static bool Inside(MechanicDef m, Vector3 origin, float rotation, Vector3 point, float margin)
    {
        if (Shapes.Contains(m, origin, rotation, point)) return true;
        for (var k = 0; k < 4; k++)
        {
            var nudge = Shapes.Direction(k * MathF.PI / 2f) * margin;
            if (Shapes.Contains(m, origin, rotation, point + nudge)) return true;
        }
        return false;
    }

    // The first point along the straight walk that is in the way of something, if any. Where the
    // bot stands now doesn't count: it is leaving.
    private Vector3? Blocked(Vector3 from, Vector3 to, string slot)
    {
        var length = Vector3.Distance(from, to);
        for (var d = 1f; d < length; d += 0.75f)
        {
            var point = Vector3.Lerp(from, to, d / length);
            if (Threatened(point, slot)) return point;
        }
        return null;
    }

    private Vector3 Around(Vector3 from, Vector3 to, string slot)
    {
        if (Vector3.DistanceSquared(from, to) < 4f || Blocked(from, to, slot) is not { } block) return to;
        // Waypoints on rings round where the walk first meets trouble; the one that makes the
        // shortest trip, can be reached in a straight line, and has a clear line on to the goal
        // if there is such a one. With none, stay rather than walk in.
        Vector3? best = null;
        var bestCost = float.MaxValue;
        foreach (var radius in new[] { 8f, 10.5f, 13.5f, 17f })
            for (var k = 0; k < 16; k++)
            {
                var corner = block + Shapes.Direction(k * MathF.PI / 8f) * radius;
                var fromCenter = corner - Center;
                if (fromCenter.X * fromCenter.X + fromCenter.Z * fromCenter.Z > (fight.ArenaRadius - 1f) * (fight.ArenaRadius - 1f)) continue;
                if (Threatened(corner, slot) || Blocked(from, corner, slot) != null) continue;
                var cost = Vector3.Distance(from, corner) + Vector3.Distance(corner, to) + (Blocked(corner, to, slot) != null ? 12f : 0f);
                if (cost < bestCost) { bestCost = cost; best = corner; }
            }
        return best ?? (Threatened(from, slot) ? to : from);
    }

    private Vector3? NearestClear(Vector3 home, string slot)
    {
        for (var radius = 2f; radius <= 24f; radius += 2f)
        {
            Vector3? best = null;
            var bestDistance = float.MaxValue;
            for (var k = 0; k < 16; k++)
            {
                var candidate = home + Shapes.Direction(k * MathF.PI / 8f) * radius;
                var fromCenter = candidate - Center;
                if (fromCenter.X * fromCenter.X + fromCenter.Z * fromCenter.Z > (fight.ArenaRadius - 1f) * (fight.ArenaRadius - 1f)) continue;
                if (Threatened(candidate, slot)) continue;
                // Prefer staying near the boss side the plan put the bot on.
                var distance = Vector3.DistanceSquared(candidate, home);
                if (distance < bestDistance) { best = candidate; bestDistance = distance; }
            }
            if (best != null) return best;
        }
        return null;
    }
}
