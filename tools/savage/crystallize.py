"""Crystallize Time, from the fourth phase of Futures Rewritten (Ultimate), on its own.

The heads and the pools are rules (HEADS, ReplayScript.HeadInfo): a head goes off on whoever it touches and leaves a pool
where that was. Wyrmclaw comes off in the blast, Wyrmfang in a pool; either kills as it runs out. Times are the duty's."""
from lib import *

CLAW, FANG, AERO, ERUPT, WATER, STACK, ICE, RETURN, QUIETUS, STUN = 3263, 3264, 2463, 2460, 2461, 2454, 2462, 4208, 4174, 4163
BUGS = [dict(Status=CLAW, Dies="holder", Why="Wyrmclaw ran out: no dragon head was touched"), dict(Status=FANG, Dies="holder", Why="Wyrmfang ran out: no pool was stepped in")]
HEADS = dict(Action=40241, Gone=40244, Wipe=40242, Takes=CLAW, Cures=FANG, Pool=0x1EBD41, PoolEvent=0x800375BF)
O = 4.0       # the duty's own clock starts here
FIGHT = Fight("crystallize", "Crystallize Time (FRU)", 1238, 17835, "Oracle of Darkness", O + 75.0, auto=0, hp=60.0, start=(0, 0), floors={40: 1, 41: 1},
              wears=(0x100041F53, [0x0, 0x10001]), bugs=BUGS, heads=HEADS)
SOUTH = lambda side, deg, r: at(180 - side * deg, r)      # so far round from the south, to the east (1) or the west (-1)


def pull(p):
    T = lambda s: O + s; F = p.F
    # Two with Wyrmclaw and Aero, two with Wyrmclaw and Blizzard; Wyrmfang with one each of the rest. Of a pair, whoever
    # comes first in T1 T2 H1 H2 D1 D2 D3 D4 takes the west.
    deck = p.mix(ALL); airs, ices = (sorted(x, key=ALL.index) for x in (deck[:2], deck[2:4])); erupt, cold, dark, wet = deck[4:]
    s = p.one([1, -1]); w, v = p.one([1, -1]), p.one([1, -1])     # the side of the slow northern glass; where the waves come from: east or west, south or north
    air, ice = {-1: airs[0], 1: airs[1]}, {-1: ices[0], 1: ices[1]}; blues = [erupt, cold, dark, wet]
    def go(t, where, until=None): p.go(T(t), where, T(until or t + 0.3), exact=True)
    def near(seats, x, z, k=1.0): return {q: (x + a * k, z + b * k) for q, (a, b) in zip(seats, ((0, 0), (0.7, 0), (0, 0.7), (-0.7, 0), (0, -0.7), (0.6, 0.6), (-0.6, -0.6), (0.6, -0.6)))}
    p.E(0.02, "weather", id=105, d=0.0); p.E(T(0.9), "weather", id=106, d=0.0); p.map(T(0.9), 40, 0x00200010)
    p.mark(T(1), "Crystallize Time"); p.raid(T(11), 40298, 10.0, 340, "Crystallize Time")
    frost = p.enemy(0.1, "UF", 17833, "Usurper of Frost", 0, 5, 180, radius=3.5, wears=[[2273, 547]], parts=0xFC, model=4); p.say_cast(T(11), 40240, 10.0, by=frost)
    # ---- who has what
    for q in ALL:
        red = q in airs + ices; p.status(T(11.8), q, CLAW if red else FANG, 17.0 if q in ices else 40.0); p.status(T(11.8), q, RETURN, 33.0)
    p.status(T(11.8), ALL, 2459, 37.0)      # no icon of its own: the clock over each of them
    for q in airs: p.status(T(11.8), q, AERO, 14.1)
    for q in ices + [cold]: p.status(T(11.8), q, ICE, 14.1)
    p.status(T(11.8), erupt, ERUPT, 14.1); p.status(T(11.8), wet, WATER, 12.1); p.status(T(11.8), dark, STACK, 17.0)
    quiet = p.r.sample(ALL, 3)
    for q in quiet: p.status(T(11.8), q, QUIETUS, 31.1)
    # ---- the hourglasses: north and south hurried, one slanted pair held back
    glass = {}
    for i in range(6): x, z = at(60 * i, 11.0); glass[i] = p.enemy(T(12.0), f"CG{i}", 17837, "Sorrow's Hourglass", x, z, (60 * i + 180) % 360, until=T(62.7), radius=1.0); p.map(T(11.8), 34 + i, 0x00020001); p.map(T(16.9), 34 + i, 0x00200010)
    pairs = [(0, 3), (5, 2) if s > 0 else (1, 4), (1, 4) if s > 0 else (5, 2)]
    p.cast(T(20.7), 40293, 5.5)
    for n, tie, aid in ((0, 134, 40294), (2, 133, 40295)):
        F.info(aid, "", 0, dict(Kind="none"))
        for i in pairs[n]: p.tether(T(15.1), glass[i], BOSS, tie, 5.6); p.E(T(20.8), "act", a=p.helper(T(20.4), T(20.9), *at(60 * i, 11.0)), id=aid, x=0, z=0, f=0.0)
    for n, (low, off) in enumerate(((19.9, 23.0), (21.9, 28.5), (23.8, 33.45))):
        for i in pairs[n]: p.map(T(low), 34 + i, 0x00800040); p.map(T(off - 1.5), 34 + i, 0x02000100); p.aoe(T(off), 40299, circle(12), *at(60 * i, 11.0), s=1.5, base=420, name="Maelstrom", by=glass[i])
    p.target(T(15.1), False); p.E(T(23.8), "line", a=BOSS, id=4576); p.E(T(14.1), "line", a=frost, id=4581)
    # ---- the heads
    for side, k in ((1, "DE"), (-1, "DW")): d = p.enemy(T(15.3), k, 17836, "Drachen-Wanderer", 2 * side, -13, 90 * side, radius=1.0, scale=8); p.head(T(20.2), d, side, 40.5)
    for i in (40241, 40242, 40244): F.info(i, {40241: "Longing of the Lost", 40242: "Joyless Dragonsong"}.get(i, ""), 0, circle({40241: 12, 40242: 40}[i], Centre="caster") if i != 40244 else dict(Kind="none"))
    # ---- south, clear of the north and south glasses; the eruption alone by the slow northern one
    dest, far = SOUTH(s, 140, 19), -s
    base = SOUTH(far, 47, 18); south = {air[far]: SOUTH(far, 42, 19), air[s]: SOUTH(s, 42, 19), ice[1]: (13.3, 1.9), ice[-1]: (-13.3, 1.9), erupt: dest}; south.update(near([wet, dark, cold], *base))
    go(22.6, south, 23.1); p.stack(T(23.9), 40271, wet, [wet, dark, cold, air[far]], 6.0, name="Dark Water III")
    # Behind the one with Aero, on the line to the stack: thrown right across.
    push = SOUTH(far, 28, 19); dx, dz = dest[0] - push[0], dest[1] - push[1]; n = math.hypot(dx, dz); u = (dx / n, dz / n)
    throw = {q: (push[0] + u[0] * a, push[1] + u[1] * a) for q, a in ((wet, 1.6), (dark, 2.2), (cold, 2.8))}
    go(25.5, {air[far]: push, air[s]: SOUTH(s, 28, 19), **throw}, 26.1); go(25.5, {ice[1]: (13.3, 1.9), ice[-1]: (-13.3, 1.9), erupt: dest}, 26.35)
    F.info(40280, "Dark Aero III", 60, circle(15, Centre="target")); F.knocks["40280"] = dict(Distance=30.0, From="main", Delay=0.8, All=False)
    for q in airs: p.E(T(25.9), "act", a=p.helper(T(25.6), T(26.0), 0, 0, on=q), id=40280, x=0, z=0, f=0.0, on=q, hits=[q] + ([wet, dark, cold] if q == air[far] else []))
    p.spread(T(25.9), 40274, [erupt], 6.0, base=190, name="Dark Eruption"); F.info(40279, "Dark Blizzard III", 230, donut(3, 12, Centre="target"))
    for q in ices + [cold]: p.E(T(25.9), "act", a=p.helper(T(25.6), T(26.0), 0, 0, on=q), id=40279, x=0, z=0, f=0.0, on=q)
    p.mark(T(20), "Dragon heads")
    # ---- one stack by the slow glass, while the second pair goes off; the other Blizzard goes west or east of it
    together = [dark, wet, cold, erupt, ice[s]]; p.stack(T(28.8), 40277, dark, together, 6.0, name="Unholy Darkness")
    go(28.4, near(together[:4], *(c * 0.96 for c in dest)), 28.9); go(28.25, {ice[s]: (s * 13.6, -7.2)}, 28.52); go(28.75, {ice[s]: (s * 12.9, -8.9)}, 28.9)
    go(28.2, {ice[far]: SOUTH(far, 80, 19), air[s]: SOUTH(s, 20, 19)}, 28.6)
    catch = {side: at(side * 147.0, 12.6) for side in (1, -1)}; go(30.1, {air[1]: catch[1], air[-1]: catch[-1], ice[far]: (far * 12.0, -3.0)}, 30.8)
    # ---- between the last two glasses, then through the first wave of light
    others = [q for q in ALL if q not in airs]; go(32.2, {**near(others, far * 3.4, -5.7, 0.4), **near([air[s], air[far]], s * 3.4, 5.7, 0.4)}, 33.5)
    boss_at = lambda t, x, z, f: p.move(t, frost, x, z, f)
    p.E(T(25.8), "line", a=frost, id=7747); p.move(T(25.75), frost, 0, 0, 180)
    for t, (x, z), jump in ((29.3, (w, 0), 28.7), (35.7, (0, v), 35.1)):
        f = deg(-x, -z); p.move(T(jump), frost, x * 20, z * 20, f); p.vfx(T(t - 0.1), 2269, x * 20, z * 20); p.say_cast(T(t + 3.0), 40251, 3.0, by=frost, f=f)
        p.aoe(T(t + 3.0), 40252, rect(10, 40), x * 20, z * 20, f, s=3.0, base=420, name="Tidal Light")
        for k in (1, 2, 3): p.aoe(T(t + 3.1 + 2 * k), 40253, rect(10, 40), x * (20 - 10 * k), z * (20 - 10 * k), f, s=2.0, base=420, name="Tidal Light")
    p.mark(T(29), "Tidal Light")
    rows = {q: (-5.6 if q in others else 5.6) + 0.5 * (i % 4 - 1.5) for i, q in enumerate(ALL)}
    go(34.25, {q: (-w * 0.6, z) for q, z in rows.items()}, 34.5)
    # ---- the pools: eruption and blizzard the western pair, darkness and water the eastern
    pool = {erupt: ("W0", -12.6, 0.3), dark: ("E0", 12.6, 0.3), cold: ("W1", *catch[-1]), wet: ("E1", *catch[1])}
    for q in ALL:
        if q not in pool: go(36.1, {q: (w * 1.0, rows[q])}, 38.2); go(40.5, {q: (w * 5.0, -v * 1.2 + (0.4 if q in ices else 0) * -v)}, 41.0); continue
        key, x, z = pool[q]; outer = abs(x) > 10; first = x * w > 0; inward = (x - math.copysign(0.5, x), z) if outer else (x, z - 0.6)
        if not first: go(36.1, {q: (w * 1.0, 0.3 if outer else 6.0)}, 36.6)
        by = 37.3 if first else 39.1 if outer else 38.0
        p.go(T(by), {q: inward}, T(by + 0.35), exact="pool:" + key)
        if not outer: go(38.6, {q: (x * 0.9, 7.8)}, 38.9)
        go(40.6, {q: (w * 3.5 if first else -w * 3.5 if outer else w * 1.0, -v * 1.2)}, 41.0)
    go(42.6, {q: (w * (7.6 - 0.4 * (i % 4)), v * (1.0 + 0.6 * (i // 4))) for i, q in enumerate(ALL)}, 42.95)
    # ---- in the corner both waves came from, a tank in front for each wing: this is where they will be put back
    corner = dict(T1=(12.5, 8.5), H1=(11.2, 7.3), D1=(11.2, 8.7), D3=(11.2, 9.9), T2=(8.5, 12.5), H2=(7.3, 11.2), D2=(8.6, 11.2), D4=(9.8, 11.2))
    corner = {q: (w * x, v * z) for q, (x, z) in corner.items()}; go(44.6, corner, 44.95)
    F.info(40281, "Quietus", 95, circle(100, Centre="caster"))
    for i, q in enumerate(quiet): p.E(T(42.9), "act", a=p.helper(T(42.6), T(43.0), 0, 0, on=q), id=40281, x=0, z=0, f=0.0, hits=list(ALL))
    p.save(T(44.8), ALL, 7.0); p.mark(T(43), "Return")
    p.move(T(42.9), BOSS, 0, 0); p.E(T(43.0), "line", a=BOSS, id=4564)
    p.cast(T(48.1), 40288, 3.0); p.spread(T(48.5), 40289, [p.one(ALL)], 5.0, base=230, name="Spirit Taker", by=BOSS, lands=True)
    apart = dict(T1=(14.5, 9), D1=(16.5, 2.5), H1=(8.5, 8), D3=(10, 1.5), T2=(9, 14.5), D2=(2.5, 16.5), H2=(2, 9.5), D4=(3, 3))
    go(48.2, {q: (w * x, v * z) for q, (x, z) in apart.items()}, 48.7)
    p.status(T(51.8), ALL, STUN, 9.0); p.rewind(T(52.8))
    # ---- the wings: two gusts, the front four of each struck, the first of them hardest
    F.info(40332, "Hallowed Wings", 90, rect(40, 50)); F.knocks["40332"] = dict(Distance=20.0, From="facing", Delay=0.6, All=False)
    F.info(40178, "Hallowed Wings", 560, SINGLE); F.info(40177, "Hallowed Wings", 130, SINGLE); F.ranged["40178"] = dict(From="caster", Order=["near"] * 4, With=[40177], Shuffle=False); F.ranged["40177"] = dict(From="caster", Order=["near"] * 4, With=[40178], Shuffle=False)
    p.move(T(46.9), frost, 0, 0, 180); p.say_cast(T(52.4), 40229, 4.7, by=frost); p.say_cast(T(56.9), 40230, 0.6, by=frost)
    for t, (x, z), front in ((54.3, (w, 0), ("T1", "D1", "D3", "H1")), (58.9, (0, v), ("T2", "D2", "D4", "H2"))):
        f = deg(-x, -z); p.move(T(t - 0.7), frost, x * 20, z * 20, f); p.cast(T(t), 40332, 0.6, by=frost, f=f); p.E(T(t), "act", a=frost, id=40332, x=0, z=0, f=f, hits=list(ALL))
        a = p.helper(T(t - 0.4), T(t + 0.1), x * 200, z * 200)
        for i, q in enumerate(front): p.E(T(t), "act", one=True, long=6.0, a=a, id=40177 if i else 40178, x=0, z=0, f=0.0, on=q, hits=[q])
    p.mark(T(51), "Hallowed Wings")
    # ---- time runs again; both of them, a stack on each tank
    p.E(T(62.5), "weather", id=105, d=0.0); p.map(T(62.5), 40, 0x00400001)
    for i in range(6): p.map(T(62.5), 34 + i, 0x00080004)
    p.move(T(63.0), frost, -4, 0, 0); p.move(T(63.0), BOSS, 4, 0, 0); p.target(T(64), True)
    p.say_cast(T(68), 40247, 4.0, by=frost); p.say_cast(T(68), 40302, 4.0); lp = (["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"])
    for k in range(4):
        for tank, seats, aid, x in (("T1", lp[0], 40248, -7), ("T2", lp[1], 40303, 7)): p.stack(T(69 + 1.05 * k), aid, tank, seats, 4.0, base=230, name="Akh Morn")
    p.camp(T(68.6), [(lp[0], (-7, -5)), (lp[1], (7, -5))], T(72.6)); p.mark(T(63), "Akh Morn")
