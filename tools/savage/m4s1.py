"""AAC Light-heavyweight M4 (Savage), first half: Wicked Thunder on the square floor."""
from lib import *

FIGHT = Fight("m4s1", "M4S Part 1 - Wicked Thunder", 1232, 0x43AA, "Wicked Thunder", 388.0, square=True, auto=39147, start=(0, 0))
HALF = cone(60, 180)


def square(half, **k): return line(half, half * 2, **k)


def star(p, t, spread, spots):
    """Everyone apart or in pairs; spots: eight apart, the first four far enough apart for pairs."""
    if spread:
        p.spread(t, 38353, ALL, 6.0, name="Eight Star"); p.go(t, dict(zip(RING, spots[0])))
    else:
        for pr in PAIRS: p.stack(t, 38352, pr[0], pr, 6.0, name="Four Star")
        p.camp(t, [(pr, q) for pr, q in zip(PAIRS, spots[1])])


def sidewise(p, t, spread):
    """Half the room, and the stars in the other half."""
    right = p.coin()
    p.cast(t, 38380 if right else 38381, 7.0, f=180.0)
    s = -1 if right else 1                      # facing south, its right hand is west
    p.aoe(t, 38380 if right else 38381, HALF, 0, 0, 90 * s, by=BOSS, name="Sidewise Spark", base=330)
    x = -s
    star(p, t + 0.4, spread, ([(3 * x, -17), (3 * x, -6), (3 * x, 6), (3 * x, 17), (13 * x, -12), (13 * x, 0), (13 * x, 12), (19 * x, -19)], [(4 * x, -15), (14 * x, -6), (4 * x, 6), (14 * x, 15)]))


def currents(p, t, north, pos):
    """On the strip that is left: be hit by the beam that isn't your charge, then the currents go off."""
    neg = [s for s in ALL if s not in pos]
    p.cast(t, 38358 if north else 38359, 6.0)
    z = -1 if north else 1                      # which way the positron beam goes
    for g, aid, way in ((neg, 38360, z), (pos, 38361, -z)):
        p.aoe(t, aid, rect(40, 10), SX(p), 0, 0 if way < 0 else 180, s=6.0, name="Electron Stream", base=150, hits=g, dd=False)
        p.camp(t, [(g, (SX(p), 7.0 * way))])
    w = t + 5.1
    who = p.mix(ALL)
    p.status(t - 5.0, who[:2], 4005, 10.0); p.status(t - 5.0, who[2:4], 4004, 10.0); p.status(t - 5.0, who[4:], 4006, 10.0)
    for s in who[:2]:
        h = p.helper(w - 0.4, w, 0, 0, on=s); p.F.info(38364, "Roundhouse Current", 240, donut(10, 25, Centre="target"))
        p.E(w, "act", a=h, id=38364, x=0, z=0, f=0.0, on=s)
    p.spread(w, 38363, who[2:4], 2.0, name="Spinning Current", base=170)
    # Everyone inside both rings, those with a circle a step away from the rest.
    x = SX(p)
    p.camp(w, [(who[4:], (x, 0)), (who[:2], (x, 1.2))]); p.go(w, {who[2]: (x - 3.6, 3.5), who[3]: (x + 3.6, 3.5)})


def SX(p): return p.strip


def pull(p):
    r = p.r
    p.raid(15.6, 38383, 5.0, 360, "Wrath of Zeus")
    p.mark(29, "Bewitching Flight")
    p.move(30.9, BOSS, 0, -14)
    p.show(33.0, 37545)
    p.say_cast(38.2, p.one([36335, 38513]), 6.0, f=180.0)
    vs = p.one([[-17.5, -7.5, 2.5, 12.5], [-12.5, -2.5, 7.5, 17.5]])
    for x in vs: p.aoe(39.2, 38377, rect(40, 5), x, -20, 180, s=7.0, name="Bewitching Flight")
    hs = p.one([[-17.5, -7.5, 2.5, 12.5], [-12.5, -2.5, 7.5, 17.5]])
    for i, z in enumerate(hs):
        g = p.enemy(37.5, f"GUN{i}", 0x43AC, "Gun Battery", -20 if i % 2 else 20, z, 90 if i % 2 else 270, until=47.0)
        p.aoe(45.8, 38379, rect(40, 5), 0, 0, 90 if i % 2 else 270, s=2.0, by=g, name="Electray")
    p.move(41.3, BOSS, 0, 0)

    centre = p.coin()
    forked, free = p.role()
    p.say_cast(49.6, 38373, 5.0)
    for x in ([0] if centre else [-16, 16]): p.aoe(50.6, 38378, rect(40, 16), x, -20, 180, s=6.0, name="Electrifying Witch Hunt")
    p.spread(50.6, 38374, forked, 6.0, name="Electrifying Witch Hunt", base=150)
    p.go(50.6, dict(zip(forked, [(-14, -14), (14, -14), (-14, 14), (14, 14)] if centre else [(0, -19), (0, -7.5), (0, 7.5), (0, 19)])))
    p.camp(50.6, [(free[:2], (-14, 0) if centre else (6, 0.5)), (free[2:], (14, 0) if centre else (-6, -0.5))])
    p.status(50.9, forked, 587, 7.5)
    near = p.coin()
    p.E(51.0, "status", who=BOSS, id=2970, d=7.0, par=0x2F6 if near else 0x2F7)
    p.say_cast(57.6, 38366, 5.0)
    p.F.ranged["38367"] = dict(From="boss", Order=["near"] * 4, With=[], Shuffle=False)
    # Near: those without lightning close in. Far: they go out, and the others come in.
    ri, ro = 7.0, 18.0
    p.go(58.5, {s: at(CARD[i], ri if near else ro) for i, s in enumerate(free)}, exact=True)
    p.go(58.5, {s: at(INTER[i], ro if near else ri + 0.0) for i, s in enumerate(forked)}, exact=True)
    for s in free:
        h = p.helper(58.0, 58.5, 0, 0)
        p.F.info(38367, "Witch Hunt", 170, circle(6, Centre="target"))
        p.E(58.5, "act", a=h, id=38367, x=0, z=0, f=0.0, on=s, hits=[s])
    p.F.ranged.pop("38367")
    p.spread(58.5, 38375, forked, 5.0, name="Forked Lightning", base=150)

    p.mark(62, "Widening / Narrowing Witch Hunt")
    out, near = p.coin(), p.coin()
    p.cast(74.7, 38368 if out else 38369, 14.0)
    baits = p.mix(PAIRS)
    for n in range(4):
        t = 75.7 + 3.4 * n
        p.show(t - 1.0, 38370 if out else 38371)
        p.aoe(t, 19729 if out else 19730, circle(10) if out else donut(10, 60), s=1.0, name="Lightning Vortex" if out else "Thundering")
        two = baits[n]; rest = [s for s in ALL if s not in two]
        if out: rb, rr = (11.6, 18.0) if near else (19.0, 12.0)
        else: rb, rr = (3.8, 9.3) if near else (9.3, 2.2)
        p.F.info(38372, "Witch Hunt", 170, circle(6, Centre="target"))
        for s in two:
            h = p.helper(t - 0.5, t + 0.1, 0, 0)
            p.E(t + 0.1, "act", a=h, id=38372, x=0, z=0, f=0.0, on=s, hits=[s])
        p.go(t, {two[0]: (-rb, 0), two[1]: (rb, 0)}, t + 0.2)
        p.camp(t, [(rest[:3], (0, -rr)), (rest[3:], (0, rr))], t + 0.2)
        out, near = not out, not near
    p.raid(98.4, 38383, 5.0, 360, "Wrath of Zeus")

    p.mark(105, "Electrope Edge 1")
    p.say_cast(109.7, 38341, 3.0); p.say_cast(116.8, 38342, 3.0)
    f = p.one(CARD)
    big = turn((-5, -5), f)
    mines = [turn(q, f) for q in ((-5, -15), (-15, 15), (5, 15))]
    for i, (x, z) in enumerate([big] + mines): p.enemy(111.0, f"MINE{i}", 0x43AD, "Electromine", x, z, until=135.5)
    for t in (117.9, 119.4, 120.9): p.aoe(t, 38343, line(60, 5), 0, 0, 45 if int(t * 10) % 2 else 135, name="Witchgleam")
    p.camp(117.8, [(ALL, (0, 12))], 121.2)
    p.say_cast(127.0, 38344, 3.0)
    # One mine takes three quarters of the room, three more take a tile each.
    x, z = turn((-5, -20), f)
    p.aoe(134.4, 38346, rect(30, 30), x, z, f + 180, s=7.0, name="Spark II")
    for q in ((-15, 10), (5, 10)):
        x, z = turn(q, f); p.aoe(134.4, 38345, rect(10, 10), x, z, f + 180, s=7.0, name="Spark")
    spread = p.coin()
    ok = [turn(q, f) for q in [(11, -19), (19, -14), (11, -8.5), (19, -3), (11, 2.5), (19, 8), (12, 14), (19, 19)]]
    # The half it cleaves is one that leaves the strip alone.
    side = turn((1, 0), f)
    face = 180.0
    aid, a = (38380, f - 90)
    p.move(126.0, BOSS, 0, 0, f)
    p.cast(134.4, 38381, 7.0, f=f)
    p.aoe(134.4, 38381, HALF, 0, 0, (f - 90) % 360, by=BOSS, name="Sidewise Spark", base=330)
    star(p, 134.8, spread, (ok, [ok[0], ok[3], ok[4], ok[7]]))

    p.buster(142.6, 38384, 5.0, 900, "Wicked Jolt", voke=True, icon=471, shape=rect(60, 5))
    p.buster(145.7, 38385, 0, 900, "Wicked Jolt", on="OT", icon=None, shape=rect(60, 5))

    p.mark(153, "Electrope Edge 2 (cages)")
    p.say_cast(157.0, 38341, 3.0)
    first, second = p.role()
    first, second = p.mix(first), p.mix(second)
    p.status(158.0, first, 3999, 22.0); p.status(158.0, second, 3999, 42.0)
    p.cast(163.0, 38789, 3.0)
    twice, thrice = [first[0], first[2], second[0], second[2]], [first[1], first[3], second[1], second[3]]
    hits = {s: (2 if s in twice else 3) for s in ALL}
    sets = [first + second[:0], second, first, second]
    for n, t in enumerate((164.2, 165.7, 167.2, 168.7)):
        p.aimed(t, 38790, rect(60, 5), (ALL if n < 1 else [s for s in ALL if (n + ALL.index(s)) % 2])[:8], name="Witchgleam", base=60)
        p.clock(t, 13.0)
    p.say_cast(172.1, 38350, 3.0)
    spread = p.coin()
    for t, four, rest in ((179.9, first, second), (199.8, second, first)):
        for i, s in enumerate(four):
            aid, half = (38347, 12) if s in twice else (38348, 20)
            p.F.info(aid, "Spark", 200, square(half))
            h = p.helper(t - 0.4, t, 0, 0, on=s)
            p.E(t, "act", a=h, id=aid, x=0, z=0, f=0.0, on=s, hits=[s])
            p.go(t, {s: ((-19.3, -19.3), (19.3, -19.3), (19.3, 19.3), (-19.3, 19.3))[i]})
        # The two small ones are in opposite corners: the rest stand between them and the middle.
        p.camp(t, [(rest[:2], (-4, -4)), (rest[2:], (4, 4))])
    sidewise(p, 189.2, spread)
    p.icon(201.5, p.one(HEALS), 316)
    p.cast(206.4, 37570, 4.0)
    on = p.one(HEALS)
    for n in range(6): p.stack(207.4 + n, 38382, on, ALL, 5.0, name="Wicked Bolt", base=560)
    p.camp(207.2, [(ALL, (0, 8))], 212.6)

    p.mark(218, "Ion Cluster")
    p.move(221.6, BOSS, 0, -15)
    p.say_cast(226.5, 38356, 3.0)
    right = p.coin()
    p.strip = 15.0 if right else -15.0
    p.show(230.0, 38354 if right else 38355, f=180)
    cx = -5 if right else 5
    p.F.info(36151, "Stampeding Thunder", 120, rect(40, 30))
    for n in range(6): p.aoe(232.4 + 1.1 * n, 36151, rect(40, 30), cx, -20, 180, name="Stampeding Thunder", base=330)
    p.aoe(239.0, 36399, rect(40, 30), cx, -20, 180, s=7.3, name="Stampeding Thunder", base=330)
    p.zone(239.6, "floor", "rect", cx, 0, 15.0, 21.0, d=43.0, why="fell where the floor was")
    p.map(239.0, 0, 0x00200010)
    p.map(282.0, 0, 0x00400004)
    p.camp(232.2, [(ALL, (p.strip, 0))], 239.5)
    p.move(241.9, BOSS, p.strip, 0)
    pos = p.mix(SUP)[:2] + p.mix(DPS)[:2]
    p.status(243.0, pos, 4000, 34.0, 3); p.status(243.0, [s for s in ALL if s not in pos], 4001, 34.0, 3)
    n0 = p.coin()
    currents(p, 249.2, n0, pos); currents(p, 262.3, not n0, pos); currents(p, 275.3, p.coin(), pos)
    p.buster(288.7, 38384, 5.0, 900, "Wicked Jolt", voke=True, icon=471, shape=rect(60, 5))
    p.buster(291.8, 38385, 0, 900, "Wicked Jolt", on="OT", icon=None, shape=rect(60, 5))
    p.move(302.9, BOSS, 0, 0)

    p.mark(305, "Electrope Transplant")
    p.say_cast(313.7, 39123, 4.0)
    marked, front = p.role()
    for t0, (hit, cover) in ((323.9, (marked, front)), (349.9, (front, marked))):
        a = r.randrange(0, 45, 5)
        for n in range(6 + 1):
            t = t0 + 3.0 * n
            f = a + (22.5 if n % 2 else 0)
            for i in range(8): p.aoe(t, 37118 if n == 0 else 39117, cone(30, 30), 0, 0, f + 45 * i, s=3.0 if n == 0 else 0, name="Fulminous Field", base=250)
            # Everyone keeps to their own gap, a step to one side and back as the cones turn.
            gap = a + (0 if n % 2 else 22.5)
            mine = {s: gap + 90 * i for i, s in enumerate(hit)}; mine.update({s: gap + 45 + 90 * i for i, s in enumerate(cover)})
            if n == 3:
                p.spread(t, 39118, hit, 6.0, name="Conduction Point", base=120, gives=[(VULN, 5.0)])
                p.go(t, {s: at(g, 17.0 if s in hit else 9.0) for s, g in mine.items()}, t + 0.2, exact=True)
            elif n == 4:
                for i, s in enumerate(hit): p.stack(t, 39119, s, [s, cover[i]], shape=rect(40, 10), name="Forked Fissures", base=210)
                p.go(t, {**{s: at(gap + 90 * i, 15.0) for i, s in enumerate(hit)}, **{s: at(gap + 90 * i, 8.5) for i, s in enumerate(cover)}}, t + 0.2, exact=True)
            else: p.go(t, {s: at(g, 13.0) for s, g in mine.items()}, t + 0.2, exact=True)
    p.mark(372, "Transition")
    p.raid(375.2, 20033, 0, 260, "Soulshock"); p.raid(378.5, 20034, 0, 200, "Impact"); p.raid(381.2, 20034, 0, 200, "Impact"); p.raid(383.9, 39120, 0, 280, "Cannonbolt")
