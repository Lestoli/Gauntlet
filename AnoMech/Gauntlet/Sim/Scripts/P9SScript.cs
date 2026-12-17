using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech.Core.Game;
using AnoMech.Core.SimObjects;
using Gauntlet.Engine;
using Gauntlet.Model;

namespace Gauntlet.Sim.Scripts;

// P9S (Kokytos): the parts of the fight that depend on what happened a moment ago, which a list of
// timed mechanics cannot say. The mechanic list still carries the cast bars and the plain hits.
//
// Sources: action ids, sizes and step timings from the public BossMod module; clock times from the
// public cactbot timeline; rules from written guides. Marked APPROXIMATE where none of them gives
// the number and it was chosen to fit what they do say.
public sealed class P9SScript : FightScriptBase
{
    public P9SScript(ScriptContext context) : base(context)
    {
        magicVuln = StatusNamed("Magic Vulnerability Up", 2941);
        lightningDown = FirstOf("Lightning Resistance Down II", "Lightning Resistance Down");
        darkDown = FirstOf("Dark Resistance Down II", "Dark Resistance Down");
        sustained = StatusNamed("Sustained Damage");
        concussion = StatusNamed("Concussion");
    }

    private static uint FirstOf(params string[] names) => names.Select(n => StatusNamed(n)).FirstOrDefault(id => id != 0);

    private readonly uint magicVuln, lightningDown, darkDown, sustained, concussion;
    private float Radius => Ctx.Fight.ArenaRadius;

    // Proteans by party number (1 N, 2 E, 3 W, 4 S, 5 SW, 6 SE, 7 NW, 8 NE); pairs on the
    // intercardinals with each support stepped clockwise onto a damage dealer's.
    private static readonly Dictionary<string, float> Pair = new()
        { ["T1"] = 45, ["T2"] = 135, ["H2"] = 225, ["H1"] = 315, ["D1"] = 225, ["D2"] = 135, ["D3"] = 315, ["D4"] = 45 };
    private static readonly Dictionary<string, float> CardinalWall = new()
        { ["T1"] = 0, ["D4"] = 0, ["T2"] = 90, ["D2"] = 90, ["H2"] = 180, ["D1"] = 180, ["H1"] = 270, ["D3"] = 270 };

    protected override void Reset()
    {
        foreach (var orb in orbs) if (orb is { IsActive: true }) orb.Despawn();
        DismissEcho();
        foreach (var rock in rocks) if (rock.Npc is { IsActive: true }) rock.Npc.Despawn();
        orbs = [];
        rocks.Clear();
        marked = null;
        DropWalls();
    }

    protected override void Schedule()
    {
        // Walls go up over the eleven seconds from each of these Ravening casts starting, and come
        // down with the raidwide that follows the mechanic they are for.
        // The arena as the duty leaves it before a pull. Loaded outside the duty its pieces sit in
        // their built-in state, where the Rockbreaker walls are not drawn but still block the way
        // (south and south-east); the duty itself sends these as the fight resets.
        At(0.1f, () =>
        {
            foreach (var (state, index) in new[] { (0x00080004u, (byte)1), (0x00040004u, (byte)0), (0x00040004u, (byte)2), (0x00040004u, (byte)3) })
                try { World.Map.AddEffect(state, index); } catch (Exception) { }
        });
        // The arena's edge lights up as the first Gluttony's Augur lands (map effect 1, from a real pull).
        At(12.1f, () => { try { World.Map.AddEffect(0x00020001u, 1); } catch (Exception) { } });
        Walls(110.2f, 176.3f);
        Walls(204.2f, 272.7f);
        Walls(370.2f, 426.7f);
        Rockbreaker(cast: 146.4f, n: 1, first: 155.8f, second: 161.7f, combination: true);
        Rockbreaker(cast: 402.9f, n: 2, first: 412.5f, second: 418.5f, combination: false);
        Concussion(134.0f);
        Concussion(187.1f);
        Levinstrike();
        Beast();
        Chimeric();
    }

    // ------------------------------------------------------------------ Ascendant Fist's damage over time

    // PROVISIONAL numbers (15 seconds, 6% a tick): the real length and strength come from a recording of the fight.
    private const float ConcussionSeconds = 15f, ConcussionTick = 6f;

    private void Concussion(float hit)
    {
        string? struck = null;
        At(hit - 0.05f, () => struck = Ctx.Aggro() ?? "T1");
        At(hit + 0.3f, () =>
        {
            if (struck == null || Seat(struck) is not { Alive: true } tank) return;
            if (concussion != 0) H.ApplyStatus(tank, concussion, 0, ConcussionSeconds, "Ascendant Fist");
            // The game ticks every three seconds; an unseen hit takes the health.
            for (var t = 3f; t <= ConcussionSeconds + 0.01f; t += 3f)
                After(t, () =>
                {
                    if (Seat(struck) is { Alive: true } now && (concussion == 0 || H.HasStatus(now, concussion)))
                        H.Strike(7, now.Position, 0f, false, [(now, ConcussionTick)], "Concussion");
                });
        });
    }

    // ------------------------------------------------------------------ walls (Uplift)

    private float? wallDir;
    private float? risingDir;

    private void Walls(float start, float down)
    {
        At(start, () =>
        {
            var dir = H.Random(2) == 0 ? 0f : 45f;
            risingDir = dir;
            // 4 deep and 16 wide, in from the edge.
            var slab = Rect("Uplift", 4f, 8f, 160f);
            for (var i = 0; i < 4; i++)
            {
                var bearing = dir + 90f * i;
                Telegraph(slab, Pt(bearing, Radius), Shapes.GroundRotation(bearing + 180f), 11f, 33118);
                Warn(slab, Pt(bearing, Radius), Shapes.GroundRotation(bearing + 180f), start + 11f);
            }
            Log($"walls rising on the {(dir == 0f ? "cardinals" : "intercardinals")}");
        });
        At(start + 11f, () =>
        {
            if (risingDir is not { } dir) return;
            var slab = Rect("Uplift", 4f, 8f, 160f);
            for (var i = 0; i < 4; i++)
                Blast(slab, 33118, Pt(dir + 90f * i, Radius), Shapes.GroundRotation(dir + 90f * i + 180f));
            wallDir = dir;
            risingDir = null;
            // The arena's own walls: map effect 2 for the cardinals, 3 for the intercardinals.
            try { World.Map.AddEffect(0x00020001u, (byte)(dir == 0f ? 2 : 3)); } catch (Exception) { }
        });
        At(down, DropWalls);
    }

    private void DropWalls()
    {
        if (wallDir is { } dir)
            try { World.Map.AddEffect(0x00080004u, (byte)(dir == 0f ? 2 : 3)); } catch (Exception) { }
        wallDir = null;
        risingDir = null;
    }

    // The walls stand from 17.5 out and nobody walks through them: while they are up, every spot a
    // bot is sent to is kept inside that, which also keeps every straight walk between two spots inside.
    private const float WallFace = 17.5f;

    protected override Vector3 Reachable(Vector3 spot)
    {
        if (wallDir == null) return spot;
        var out_ = Flat(spot, Middle);
        return out_ <= WallFace - 0.7f ? spot : Middle + (spot - Middle) * ((WallFace - 0.7f) / out_);
    }

    private bool Walled(float bearing) => wallDir is { } w && Enumerable.Range(0, 4).Any(i => Apart(bearing, w + 90f * i) <= 22.5f);

    // ------------------------------------------------------------------ Archaic Rockbreaker

    // APPROXIMATE: guides give twelve cracks out of the middle, four short (ending under the boss)
    // and eight long, lit in a fixed pattern of two short + six long and then the rest, in one of
    // two mirrored layouts at any orientation. The exact angles and lengths are not published;
    // these fit the safe spots the guides describe (out: by a short crack at the edge, two spots
    // opposite each other; in: under the boss away from the short cracks).
    private const float ShortEnd = 7f, LongEnd = 15f, CrackBlast = 8f;
    private List<Vector3> firstSet = [], secondSet = [];

    private void Rockbreaker(float cast, int n, float first, float second, bool combination)
    {
        // Just outside the middle circle, each pair on the line to its wall.
        At(cast - 4.5f, () =>
        {
            foreach (var seat in Seats)
                Go(seat, Pt(wallDir == 0f ? CardinalWall[seat] : Pair[seat], 7f));
        });
        At(cast + 1.6f, () =>
        {
            Shockwave();
            LayCracks(first, second);
        });
        if (combination)
        {
            At(cast + 3.4f, () => PlanCombination(n, first));
            return;
        }
        // Without the combination: clear of the first cracks, then clear of the second near the
        // pair spot, then into the Dualspell that is already half cast.
        At(cast + 1.9f, () =>
        {
            foreach (var seat in Seats)
                if (Seat(seat) is { } who && Best(p => Clear(p, firstSet), p => Flat(p, who.Position)) is { } spot) Go(seat, spot);
        });
        At(first + 0.1f, () =>
        {
            foreach (var seat in Seats)
                if (Best(p => Clear(p, secondSet), p => Flat(p, Pt(Pair[seat], 9.5f))) is { } spot) Go(seat, spot);
        });
        At(second + 0.1f, () =>
        {
            var inside = R.Picked.ContainsKey("Dualspell 5 ice ring");
            foreach (var seat in Seats) Go(seat, Pt(Pair[seat], inside ? 6.5f : 12.5f));
        });
    }

    // Everyone is thrown 21 from the middle: into a wall if they lined up with one, out of the
    // arena if not.
    private void Shockwave()
    {
        var all = Alive();
        H.Strike(33120, Middle, 0f, false, all.Select(a => (a, 10f)).ToList(), "Shockwave");
        foreach (var actor in all)
        {
            var out_ = Flat(actor.Position, Middle);
            if (Walled(BearingOf(actor.Position)))
            {
                var room = MathF.Max(0f, MathF.Min(21f, WallFace - 0.5f - out_));
                if (room > 0.1f) H.Knockback(actor, Middle, room);
                continue;
            }
            H.Knockback(actor, Middle, 21f);
            if (out_ + 21f <= Radius) continue;
            var slot = actor.Slot;
            After(0.9f, () => { if (Seat(slot) is { Alive: true } gone) H.Kill(gone, "knocked out of the arena"); });
        }
    }

    private void LayCracks(float first, float second)
    {
        var turn = 90f * H.Random(4);
        var mirror = H.Random(2) == 0 ? 1f : -1f;
        Vector3 End(float bearing, bool isShort) => Pt(turn + mirror * bearing, isShort ? ShortEnd : LongEnd);
        firstSet = [End(30, true), End(210, true), End(90, false), End(120, false), End(150, false), End(270, false), End(300, false), End(330, false)];
        secondSet = [End(60, true), End(240, true), End(0, false), End(180, false)];
        Light(firstSet, first);
        var later = secondSet;
        At(second - 8f, () => Light(later, second));
        Log($"cracks: turn {turn:0}, mirror {mirror:0}");
    }

    // A light runs out along each crack (drawn as a thin line, standing in for the real floor
    // effect) and bursts at its end, with a telegraph only at the last moment.
    private void Light(List<Vector3> ends, float burst)
    {
        var blast = Circle("Archaic Rockbreaker", CrackBlast, 120f);
        foreach (var end in ends)
            Telegraph(Rect("crack", Flat(end, Middle), 0.35f, 0f), Middle, Shapes.Toward(Middle, end), MathF.Max(0.5f, burst - Now));
        At(burst - 3.4f, () => { foreach (var end in ends) Warn(blast, end, 0f, burst); });
        At(burst - 1.5f, () => { foreach (var end in ends) Telegraph(blast, end, 0f, 1.5f, 33121); });
        At(burst, () => { foreach (var end in ends) Blast(blast, 33121, end, 0f); });
    }

    private static bool Clear(Vector3 point, List<Vector3> ends) => ends.All(e => Flat(point, e) > CrackBlast + 0.9f);

    // The cheapest spot in the arena that passes the test.
    private Vector3? Best(Func<Vector3, bool> ok, Func<Vector3, float> cost)
    {
        Vector3? best = null;
        var bestCost = float.MaxValue;
        for (var bearing = 0f; bearing < 360f; bearing += 5f)
            for (var radius = 1f; radius <= Radius - 1f; radius += 1f)
            {
                var point = Pt(bearing, radius);
                if (!ok(point)) continue;
                var c = cost(point);
                if (c < bestCost) { bestCost = c; best = point; }
            }
        return best;
    }

    // In or out with the first cracks, the safe side of the kick, then the other of in and out
    // with the second cracks: read off which of the four casts it is and where the boss faces.
    private void PlanCombination(int n, float first)
    {
        var key = R.Picked.Keys.FirstOrDefault(k => k.StartsWith($"Combination {n} ", StringComparison.Ordinal) && k.EndsWith(" cast", StringComparison.Ordinal));
        if (key == null || Boss is not { } boss) return;
        var front = key.Contains(" front ");
        var outFirst = key.Contains("out-in");
        // From here to the last hit the boss is in one long sequence: it does not turn or swing.
        Ctx.HoldBoss(13.4f);
        var at = BossAt;
        var forward = Shapes.Direction(boss.Rotation);
        bool Kicked(Vector3 p) => Vector3.Dot(p - at, forward) * (front ? 1f : -1f) > -1.5f;
        // "Out" is a 12 circle on the boss, "in" a ring from 8 to 20.
        bool Ring(Vector3 p, bool goOut) => goOut ? Flat(p, at) > 12.9f : Flat(p, at) < 7.1f;
        foreach (var seat in Seats)
        {
            if (Seat(seat) is not { } who) continue;
            var a = Best(p => Ring(p, outFirst) && Clear(p, firstSet), p => (Kicked(p) ? 25f : 0f) + 0.2f * Flat(p, who.Position));
            if (a is not { } stand) continue;
            Go(seat, stand);
            var c = Best(p => Ring(p, !outFirst) && Clear(p, secondSet) && !Kicked(p), p => Flat(p, stand));
            if (c is { } next) At(first + 0.65f, () => Go(seat, next, 6.5f));
        }
    }

    // ------------------------------------------------------------------ Levinstrike / Scrambled Succession

    private SimEnemy?[] orbs = [];
    private float[] orbBearing = [];
    private List<string> fireOrder = [], iceOrder = [];
    private static readonly float[] FireAt = [238.4f, 244.1f, 249.7f, 255.4f];
    private static readonly int[] IceAction = [33155, 33168, 33169, 33170];
    private const float OrbOut = 15f, TowerOut = 16f;

    private void Levinstrike()
    {
        // Four orbs, one in front of each wall, numbered 1 3 5 7 round the arena one way or the other.
        At(221.4f, () =>
        {
            var dir = wallDir ?? 45f * H.Random(2);
            var start = H.Random(4);
            var step = H.Random(2) == 0 ? 1 : -1;
            orbBearing = Enumerable.Range(0, 4).Select(k => dir + 90f * ((start + step * k + 8) % 4)).ToArray();
            orbs = orbBearing.Select(b => World.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: 0x3ED9, Level: 90, Targetable: false,
                EnemyList: EnemyListMode.Never, Placement: new Placement(Pt(b, OrbOut) - Middle, Shapes.GroundRotation(b + 180f))))).ToArray();
        });
        // Four players at random get 2 4 6 8; the other four take the ice, marked one at a time.
        At(223.5f, () =>
        {
            for (var k = 0; k < orbs.Length; k++) orbs[k]?.AttachLockonVfx((uint)(79 + 2 * k));
            var order = Shuffled(Alive().Select(a => a.Slot));
            fireOrder = order.Take(4).ToList();
            iceOrder = order.Skip(4).Take(4).ToList();
            for (var k = 0; k < fireOrder.Count; k++)
                if (Seat(fireOrder[k]) is { } who) H.Lockon(who, (uint)(80 + 2 * k));
            MarkIce(0);
            SummonEcho();
            Log($"limit cut: fire {string.Join(" ", fireOrder)}, ice {string.Join(" ", iceOrder)}, orbs {string.Join(" ", orbBearing.Select(b => b.ToString("0")))}");
            PlanLevinRound(0);
        });
        At(233.6f, () =>
        {
            Boss?.SetTargetable(false);
            Ctx.HoldBoss(26f);
        });
        for (var round = 0; round < 4; round++)
        {
            var k = round;
            var fire = FireAt[k];
            var shock = fire - 2.3f;
            At(shock - 1.6f, () => Kick(k));
            At(shock - 1.2f, () => { if (k < orbBearing.Length) Warn(Circle("Shock", 6f, 160f), Pt(orbBearing[k] + 180f, TowerOut), 0f, shock); });
            At(shock, () => Shock(k));
            At(shock + 0.2f, () => { if (k < orbBearing.Length && Soaker(k) is { } s) Go(s, Pt(orbBearing[k] + 180f, TowerOut)); });
            At(fire, () => Firemeld(k));
            At(fire - 0.3f, () => PlaceEcho(k, iceOrder));
            At(fire + 0.2f, () => Icemeld(k, iceOrder, true));
            At(fire + 1.0f, () => Tower(k));
            if (k < 3) At(fire + 1.1f, () => PlanLevinRound(k + 1));
        }
        At(256.5f, () => DashBoss(Middle, Shapes.GroundRotation(0f), 0.5f));
        At(258.5f, DismissEcho);
        At(258.1f, () =>
        {
            Boss?.SetTargetable(true);
            Ctx.HoldBoss(0f);
        });
    }

    private string? Soaker(int round) => fireOrder.Count == 4 ? fireOrder[(round + 2) % 4] : null;

    private void MarkIce(int index, List<string>? order = null)
    {
        order ??= iceOrder;
        if (index < order.Count && Seat(order[index]) is { Alive: true } next) H.Lockon(next, 330);
    }

    private void PlaceBoss(Vector3 fightSpot, float rotation) => Boss?.SetPosition(new Placement(fightSpot - Middle, rotation));

    // Crosses to the spot in a moment instead of blinking there, ending on the given facing.
    private void DashBoss(Vector3 fightSpot, float rotation, float seconds = 0.35f)
    {
        if (Boss is not { } boss) return;
        var distance = Flat(BossAt, fightSpot);
        if (distance < 0.5f) { boss.SetPosition(new Placement(fightSpot - Middle, rotation)); return; }
        boss.MoveTo(fightSpot - Middle, MathF.Max(20f, distance / seconds), rotation);
    }

    // The boss appears behind the orb and kicks it across the arena into the far wall.
    private void Kick(int k)
    {
        if (k >= orbBearing.Length) return;
        var bearing = orbBearing[k];
        var facing = Shapes.GroundRotation(bearing + 180f);
        DashBoss(Pt(bearing, Radius - 1f), facing);
        After(0.45f, () => H.Strike(33150, Pt(bearing, Radius - 1f), facing, true, [], "Kick"));
        var orb = k < orbs.Length ? orbs[k] : null;
        // One push the length of the arena, as a knockback moves an actor: the client slides it across.
        // It leaves when the foot reaches it, most of a second into the kick, and flies the length
        // of the arena: walked there at speed, as the boss's own dashes are.
        After(1.2f, () =>
        {
            Log($"orb {k}: kicked, present {orb != null}, active {orb?.IsActive}");
            orb?.MoveTo(Pt(bearing + 180f, TowerOut) - Middle, 90f);
        });
    }

    // Where it hits the wall it bursts, and leaves a tower.
    private void Shock(int k)
    {
        if (k >= orbBearing.Length) return;
        var spot = Pt(orbBearing[k] + 180f, TowerOut);
        var orb = k < orbs.Length ? orbs[k] : null;
        // The burst is the orb's own action, where it ended up; it is gone a moment after.
        if (orb is { IsActive: true }) H.NextSource = orb;
        Blast(Circle("Shock", 6f, 160f), 33151, spot, 0f);
        // It stays for its burst to play out before it goes.
        After(1.6f, () =>
        {
            Log($"orb {k}: burst, removing (present {orb != null}, active {orb?.IsActive})");
            try { orb?.Despawn(); } catch (Exception e) { Log($"orb {k}: could not be removed: {e.Message}"); }
            if (k < orbs.Length) orbs[k] = null;
        });
        Telegraph(Circle("Shock tower", 3f, 0f), spot, 0f, 3.3f, 33153);
    }

    // The boss lands on the next numbered player.
    private void Firemeld(int k)
    {
        if (k >= fireOrder.Count || Seat(fireOrder[k]) is not { Alive: true } target) return;
        var facing = Shapes.Toward(BossAt, target.Position);
        DashBoss(target.Position, facing, 0.25f);
        foreach (var caught in Blast(Circle("Firemeld", 6f, 60f), 33152, target.Position, facing, fromBoss: true))
            Mark(caught, magicVuln, 6f, "Firemeld");
    }

    // Kokytos's Echo, the copy of the boss that delivers each ice: brought in ahead of time (a new
    // actor takes a couple of seconds to draw) and kept out of sight until it is needed.
    private SimEnemy? echo;
    private Vector3 EchoRest => Pt(0f, 70f);

    private void SummonEcho()
    {
        if (echo is { IsActive: true }) return;
        echo = World.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: 0x3ED8, Level: 90, Targetable: false, EnemyList: EnemyListMode.Never,
            Placement: new Placement(EchoRest - Middle, 0f)));
    }

    private void DismissEcho()
    {
        if (echo is { IsActive: true }) echo.Despawn();
        echo = null;
    }

    // It appears on the marked player half a second before it strikes.
    private void PlaceEcho(int k, List<string> order)
    {
        if (echo is not { IsActive: true } || k >= order.Count || Seat(order[k]) is not { Alive: true } target) return;
        echo.SetPosition(new Placement(target.Position - Middle, Shapes.Toward(target.Position, Middle)));
    }

    private void Icemeld(int k, List<string> order, bool markNext)
    {
        if (k < order.Count && Seat(order[k]) is { Alive: true } target)
        {
            if (echo is { IsActive: true }) H.NextSource = echo;
            foreach (var caught in Blast(Circle("Icemeld", 20f, 45f), IceAction[Math.Min(k, 3)], target.Position, 0f))
                Mark(caught, magicVuln, 6f, "Icemeld");
            After(1.6f, () => { if (echo is { IsActive: true }) echo.SetPosition(new Placement(EchoRest - Middle, 0f)); });
        }
        if (markNext) MarkIce(k + 1, order);
    }

    private void Tower(int k)
    {
        if (k >= orbBearing.Length) return;
        var spot = Pt(orbBearing[k] + 180f, TowerOut);
        if (!Alive().Any(a => Flat(a.Position, spot) <= 3f))
        {
            Blast(Circle("Shock (tower left empty)", 60f, 95f), 33154, spot, 0f);
            return;
        }
        foreach (var caught in Blast(Circle("Shock tower", 3f, 20f), 33153, spot, 0f))
            Mark(caught, magicVuln, 6f, "Shock tower");
    }

    // Round by round, measured from where this round's tower will be: the ice player at the far
    // wall, the fire player off to one side, the soaker waiting beside the tower spot, everyone
    // else together on the other side, each clear of the other three.
    private void PlanLevinRound(int k)
    {
        if (k >= orbBearing.Length) return;
        var tower = orbBearing[k] + 180f;
        var fire = k < fireOrder.Count ? fireOrder[k] : null;
        var ice = k < iceOrder.Count ? iceOrder[k] : null;
        var soaker = Soaker(k);
        foreach (var seat in Seats)
        {
            if (seat == ice) Go(seat, Pt(tower + 180f, Radius - 1f));
            else if (seat == fire) Go(seat, Pt(tower + 60f, 12f));
            else if (seat == soaker) Go(seat, Pt(tower - 28f, 15f));
            else Go(seat, Pt(tower - 75f, 10f));
        }
    }

    // ------------------------------------------------------------------ the beast: Charybdis, comets, Ecliptic Meteor

    private sealed class Rock
    {
        public SimEnemy? Npc;
        public Vector3 At;
        public float Bearing;
        public bool Cracked, Bursting, Gone;
    }

    private readonly List<Rock> rocks = [];
    private Rock? marked;
    // APPROXIMATE distances: guides place the tornadoes at the edge on one set of four directions
    // and the comets on the other, with the rocks just outside the boss's ring.
    private const float TornadoOut = 15f, RockOut = 14f, RockSize = 2.4f;

    private void Beast()
    {
        const float charybdis = 302.6f;
        var tornado = 0f;
        At(charybdis - 2.5f, () => { foreach (var seat in Seats) Go(seat, Pt(Array.IndexOf(Seats, seat) * 45f, 1.5f)); });
        At(charybdis, () =>
        {
            tornado = H.Random(2) == 0 ? 0f : 45f;
            var zone = Circle("Charybdis", 6f, 50f);
            for (var i = 0; i < 4; i++)
            {
                var spot = Pt(tornado + 90f * i, TornadoOut);
                Telegraph(zone, spot, 0f, 4f, 33137);
                Warn(zone, spot, 0f, charybdis + 4f);
                At(charybdis + 4f, () =>
                {
                    Blast(zone, 33137, spot, 0f);
                    H.SpawnObject(0x1EB881, spot, 50f);
                });
                // It stays: anyone standing in it keeps losing health, once a second.
                var tick = Circle("Charybdis", 6f, 25f);
                for (var s = 1; s <= 50; s++)
                {
                    var due = charybdis + 4f + s;
                    At(due - 3.4f, () => Warn(tick, spot, 0f, due));
                    At(due, () =>
                    {
                        var inside = Alive().Where(a => Flat(a.Position, spot) <= 6f).Select(a => (a, 25f)).ToList();
                        if (inside.Count > 0) H.Strike(7, spot, 0f, false, inside, "Charybdis");
                    });
                }
            }
        });

        // Comets fall on the four directions the tornadoes left free: the closer to one, the worse.
        At(304.7f, () =>
        {
            for (var i = 0; i < 4; i++) Telegraph(Circle("Comet", 10f, 0f), Pt(tornado + 45f + 90f * i, RockOut), 0f, 6.1f);
        });
        At(310.8f, () =>
        {
            var spots = Enumerable.Range(0, 4).Select(i => tornado + 45f + 90f * i).ToList();
            // APPROXIMATE falloff: about half a health bar in the middle, nearly all of it under one.
            var hurt = Alive().Select(a => (a, spots.Sum(b => MathF.Max(6f, 75f - 4.4f * Flat(a.Position, Pt(b, RockOut)))))).ToList();
            H.Strike(33139, Middle, 0f, false, hurt, "Comet");
            var cracked = Shuffled(Enumerable.Range(0, 4)).Take(2).ToList();
            rocks.Clear();
            for (var i = 0; i < 4; i++)
            {
                var isCracked = cracked.Contains(i);
                // The cracked ones are the ones glowing: animation state 1 in the second slot.
                var npc = World.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: 0x3EDA, Level: 90, Targetable: false, EnemyList: EnemyListMode.Never,
                    Placement: new Placement(Pt(spots[i], RockOut) - Middle, Shapes.GroundRotation(spots[i] + 180f)), AnimationState: (byte)(isCracked ? 0x10 : 0)));
                if (isCracked) npc?.SetAnimationState(1, 1);
                rocks.Add(new Rock { Npc = npc, At = Pt(spots[i], RockOut), Bearing = ((spots[i] % 360f) + 360f) % 360f, Cracked = isCracked });
            }
            H.Announce("Cracked comets: " + string.Join(" and ", rocks.Where(r => r.Cracked).OrderBy(r => r.Bearing).Select(r => Compass(r.Bearing))));
            Log("comets at " + string.Join(" ", rocks.Select(r => $"{r.Bearing:0}{(r.Cracked ? "*" : "")}")));
        });

        // Two rounds of cones on the four nearest and a four-player stack on the furthest. Supports
        // take the first stack on the first cracked comet (from north, clockwise) while the damage
        // dealers bait the cones at the tornadoes from under the boss; then they trade.
        At(311.6f, () => PlanBait(0, tornado));
        At(322.8f, AimThunderbolt);
        At(323.8f, Thunderbolt);
        At(325.7f, () => Bile());
        At(325.9f, () => PlanBait(1, tornado));
        At(328.9f, AimThunderbolt);
        At(329.9f, Thunderbolt);
        At(331.7f, () => Bile());
        At(331.9f, () => { foreach (var seat in Seats) Go(seat, Pt(Array.IndexOf(Seats, seat) * 45f, 1.5f)); });

        // Ecliptic Meteor: one comet still standing is marked as the cast starts; the meteor lands
        // on it and kills everyone who has no other comet between them and it.
        At(334.3f, () =>
        {
            var left = rocks.Where(r => !r.Gone && !r.Bursting).ToList();
            marked = left.Count == 0 ? null : left[H.Random(left.Count)];
            marked?.Npc?.AttachLockonVfx(435);
            if (marked == null) return;
            // What the game plays on the marked comet as the cast starts.
            if (marked.Npc is { IsActive: true } target) H.NextSource = target;
            H.Strike(33142, marked.At, 0f, false, [], "Ecliptic Meteor");
            var cover = left.Where(r => r != marked).OrderBy(r => r.Cracked).FirstOrDefault();
            if (cover == null) return;
            var behind = cover.At + Vector3.Normalize(cover.At - marked.At) * 3.6f;
            foreach (var seat in Seats) Go(seat, behind);
        });
        At(343.2f, () =>
        {
            var from = marked;
            var cover = rocks.Where(r => r != from && !r.Gone && !r.Bursting).ToList();
            if (from != null)
            {
                if (from.Npc is { IsActive: true } struck) H.NextSource = struck;
                H.Strike(33160, from.At, 0f, false, Alive().Select(a => (a, 0f)).ToList(), "Ecliptic Meteor");
            }
            foreach (var actor in Alive())
                if (from == null || !cover.Any(r => Shadowed(actor.Position, from.At, r.At)))
                    H.Kill(actor, "Ecliptic Meteor");
        });
        // What is left of the comets goes up six seconds later.
        At(343.4f, () =>
        {
            foreach (var rock in rocks.Where(r => !r.Gone && !r.Bursting)) Burst(rock, Now);
            foreach (var seat in Seats) Go(seat, Pt(Array.IndexOf(Seats, seat) * 45f, 1.5f));
        });
    }

    private static string Compass(float bearing) => new[] { "N", "NE", "E", "SE", "S", "SW", "W", "NW" }[(int)MathF.Round(bearing / 45f) % 8];

    // Behind the rock as seen from the meteor: further away than it, and within its width of the line through both.
    private static bool Shadowed(Vector3 point, Vector3 meteor, Vector3 rock)
    {
        var toRock = new Vector2(rock.X - meteor.X, rock.Z - meteor.Z);
        var toPoint = new Vector2(point.X - meteor.X, point.Z - meteor.Z);
        var length = toRock.Length();
        if (length < 0.01f) return false;
        var along = Vector2.Dot(toPoint, toRock / length);
        if (along <= length) return false;
        var across = MathF.Abs(toPoint.X * toRock.Y - toPoint.Y * toRock.X) / length;
        return across <= RockSize * along / length;
    }

    private void PlanBait(int round, float tornado)
    {
        var cracked = rocks.Where(r => r.Cracked && !r.Gone && !r.Bursting).OrderBy(r => r.Bearing).ToList();
        if (cracked.Count == 0) return;
        var rock = cracked[0];
        var stackers = round == 0 ? Supports : Dps;
        var baiters = round == 0 ? Dps : Supports;
        // On the boss's side of the rock: further out than anyone baiting, and close enough to catch it.
        foreach (var seat in stackers) Go(seat, Pt(rock.Bearing, RockOut - 2.6f));
        for (var i = 0; i < 4; i++) Go(baiters[i], Pt(tornado + 90f * i, 4f));
    }

    // Cones from the boss at the four nearest; a second one inside ten seconds is fatal.
    private readonly List<float> boltAims = [];
    private Vector3 boltFrom;

    // Where the four nearest stand as the cast ends is where the cones go a second later.
    private void AimThunderbolt()
    {
        boltFrom = BossAt;
        boltAims.Clear();
        foreach (var target in Alive().OrderBy(a => Flat(a.Position, boltFrom)).Take(4).ToList())
        {
            var rotation = Shapes.Toward(boltFrom, target.Position);
            boltAims.Add(rotation);
            H.Aim(boltFrom, rotation);
        }
    }

    private void Thunderbolt()
    {
        var from = boltFrom;
        var cone = Cone("Thunderbolt", 40f, 22.5f, 70f);
        foreach (var rotation in boltAims.ToList())
        {
            foreach (var caught in Blast(cone, 33146, from, rotation))
                Mark(caught, lightningDown, 10f, "Thunderbolt");
            foreach (var rock in rocks.Where(r => !r.Gone && !r.Bursting).ToList())
            {
                var off = MathF.Abs(MathF.IEEERemainder(Shapes.Toward(from, rock.At) - rotation, 2f * MathF.PI)) / Shapes.Deg;
                var wide = MathF.Atan2(RockSize, MathF.Max(1f, Flat(from, rock.At))) / Shapes.Deg;
                if (off <= 22.5f + wide) Struck(rock);
            }
        }
    }

    // A four-player stack on whoever is furthest from the boss; a second one inside ten seconds is fatal.
    private void Bile()
    {
        var from = BossAt;
        var target = Alive().Where(a => darkDown == 0 || !H.HasStatus(a, darkDown)).OrderByDescending(a => Flat(a.Position, from)).FirstOrDefault();
        if (target == null) return;
        foreach (var caught in Blast(Circle("Beastly Bile", 6f, 260f, split: true), 33144, target.Position, 0f))
            Mark(caught, darkDown, 10f, "Beastly Bile");
        foreach (var rock in rocks.Where(r => !r.Gone && !r.Bursting && Flat(r.At, target.Position) <= 6f + RockSize).ToList())
            Struck(rock);
    }

    // APPROXIMATE: guides say these attacks damage the comets and that a cracked one hit bursts a
    // few moments later; an intact one is taken to crack on its first hit.
    private void Struck(Rock rock)
    {
        if (!rock.Cracked)
        {
            rock.Cracked = true;
            rock.Npc?.SetAnimationState(1, 1);
            return;
        }
        Burst(rock, Now + 0.8f);
    }

    private void Burst(Rock rock, float start)
    {
        rock.Bursting = true;
        var blast = Circle("Burst", 10f, 150f);
        At(start, () => Telegraph(blast, rock.At, 0f, 6f, 33140));
        At(start + 2.6f, () => Warn(blast, rock.At, 0f, start + 6f));
        At(start + 6f, () =>
        {
            Blast(blast, 33140, rock.At, 0f);
            rock.Gone = true;
            if (rock.Npc is { IsActive: true } npc) npc.Despawn();
        });
    }

    // ------------------------------------------------------------------ Chimeric Succession

    private static readonly float[] ChimericIce = [449.5f, 452.5f, 455.8f, 458.6f];

    private void Chimeric()
    {
        var numbered = new List<string>();
        var west = 290f;
        var east = 70f;
        // The four furthest from the boss get the numbers: the damage dealers stand out for them.
        At(434.0f, () =>
        {
            Go("D1", Pt(290f, 17f)); Go("D2", Pt(70f, 17f)); Go("D3", Pt(250f, 17f)); Go("D4", Pt(110f, 17f));
            foreach (var seat in Supports) Go(seat, Pt(180f, 8f));
        });
        At(438.6f, () =>
        {
            var from = BossAt;
            numbered = Shuffled(Alive().OrderByDescending(a => Flat(a.Position, from)).Take(4).Select(a => a.Slot));
            for (var k = 0; k < numbered.Count; k++)
                if (Seat(numbered[k]) is { } who) H.Lockon(who, (uint)(79 + k));
            Log($"chimeric numbers: {string.Join(" ", numbered)}");
            SummonEcho();
            // 1 and 3 take theirs at the west wall, 2 and 4 at the east, each waiting out of reach
            // of the one before; the rest wait south for the boss to land on them.
            for (var k = 0; k < numbered.Count; k++)
                Go(numbered[k], k switch { 0 => Pt(west, Radius - 1f), 1 => Pt(east, Radius - 1f), 2 => Pt(200f, 12f), _ => Pt(160f, 12f) });
            foreach (var seat in Seats.Where(s => !numbered.Contains(s))) Go(seat, Pt(180f, 16f));
        });
        for (var round = 0; round < 4; round++)
        {
            var k = round;
            At(ChimericIce[k] - 0.5f, () => PlaceEcho(k, numbered));
            At(ChimericIce[k], () =>
            {
                Icemeld(k, numbered, false);
                if (k >= numbered.Count) return;
                // Done: step in beside the others, clear of the next one and of the stack.
                if (k < 2) Go(numbered[k], Pt(k == 0 ? 205f : 155f, 11f));
                if (k + 2 < numbered.Count) Go(numbered[k + 2], Pt(k == 0 ? west : east, Radius - 1f));
            });
        }

        // The boss lands on the furthest player without a number (a shared hit), then kicks the half
        // of the room in front of it or behind it. It faces whoever it is on when the kick starts.
        var landing = Vector3.Zero;
        var outward = Vector3.UnitZ;
        var front = true;
        At(454.5f, () =>
        {
            front = R.Picked.ContainsKey("Firestrikes front");
            var from = BossAt;
            var target = Alive().Where(a => !numbered.Contains(a.Slot)).OrderByDescending(a => Flat(a.Position, from)).FirstOrDefault()
                ?? Alive().OrderByDescending(a => Flat(a.Position, from)).FirstOrDefault();
            if (target == null) return;
            landing = target.Position;
            var rotation = Shapes.Toward(from, landing);
            outward = Shapes.Direction(rotation);
            DashBoss(landing, rotation, 0.3f);
            Ctx.HoldBoss(2.1f);
            Blast(Circle("Pyremeld", 6f, 260f, split: true), front ? 34707 : 34708, landing, rotation, fromBoss: true);
            // It keeps the way it jumped and kicks ahead of or behind itself: behind it for the
            // front kick, on its far side for the rear one.
            var side = new Vector3(outward.Z, 0f, -outward.X);
            Vector3 Beyond()
            {
                foreach (var spot in new[] { landing + outward * 3f, landing + outward * 1.5f + side * 5f, landing + outward * 1.5f - side * 5f })
                    if (Flat(spot, Middle) <= Radius - 1.5f) return spot;
                return Inside(landing + outward * 3f);
            }
            foreach (var seat in Seats.Where(s => !numbered.Contains(s)))
                Go(seat, front ? Inside(landing - outward * 8f) : Beyond());
            Ctx.HoldBoss(5.5f);
        });
        At(456.7f, () =>
        {
            if (Boss is not { } boss) return;
            var at = BossAt;
            // The way it landed: it does not turn to anyone for this.
            var facing = Shapes.Toward(Vector3.Zero, outward);
            Ctx.HoldBoss(3.3f);
            var rotation = front ? facing : facing + MathF.PI;
            var kick = Cone("Swinging Kick", 40f, 90f, 160f);
            H.BossCast((uint)(front ? 34709 : 34710), 3f);
            Telegraph(kick, at, rotation, 3f, front ? 34709 : 34710);
            Warn(kick, at, rotation, 459.7f);
            At(459.7f, () =>
            {
                foreach (var caught in Blast(kick, front ? 34709 : 34710, at, rotation))
                    if (sustained != 0) H.ApplyStatus(caught, sustained, 0, 15f, "Swinging Kick");
            });
        });
        At(461.8f, () => DashBoss(Middle, Shapes.GroundRotation(0f), 0.5f));
        At(462.5f, DismissEcho);
    }

    // Pulled back inside the arena if it fell outside.
    private Vector3 Inside(Vector3 point)
    {
        var out_ = Flat(point, Middle);
        return out_ <= Radius - 1f ? point : Middle + (point - Middle) * ((Radius - 1f) / out_);
    }
}
