"""AAC Cruiserweight M2 (Savage): Sugar Riot."""
from lib import *

FIGHT = Fight("m6s", "M6S - Sugar Riot", 1259, 0x479F, "Sugar Riot", 681.0, square=True, auto=42932, start=(0, 0), hp=135.0)
FIGHT.bane = {42643: [4452], 42644: [4451]}      # the same tint twice
FIGHT.purge = {42643: [4451], 42644: [4452]}      # and one takes the place of the other


def riot(p, t):
    """A hit on whoever is nearest and one on whoever is farthest: the tanks, one each."""
    ice = p.coin()
    p.cast(t - 2.1, 42641 if ice else 42642, 5.0)
    near, far = (42643, 42644) if ice else (42644, 42643)
    p.F.info(42643, "Cool Bomb", 850, circle(4, Centre="target")); p.F.info(42644, "Warm Bomb", 850, circle(4, Centre="target"))
    # The tank who was warmed takes the cold one next, and the other way about.
    p.swap = not getattr(p, "swap", False)
    cold, warm = ("T1", "T2") if p.swap else ("T2", "T1"); n, f = (cold, warm) if ice else (warm, cold)
    for s, aid in ((n, near), (f, far)):
        h = p.helper(t - 0.4, t, 0, 0)
        p.E(t, "act", a=h, id=aid, x=0, z=0, f=0.0, on=s, hits=[s], gives=[[s, 4452 if aid == 42643 else 4451, 100.0, 0]])
    p.go(t, {n: (0, -1.5), f: (0, -19)}); p.camp(t, [(HEALS + DPS, (0, 9))])


def mousse(p, t):
    """Eight dollops, apart; then the two that stick burst, each shared by half the party."""
    p.cast(t - 0.6, 42645, 5.0)
    p.spread(t, 42646, ALL, 4.0, name="Sticky Mousse", base=150); p.clock(t, 9.0)
    marked = [p.one(G1), p.one(G2)]
    p.status(t + 0.2, marked, 4453, 5.8)
    for m, g, x in zip(marked, (G1, G2), (-6, 6)):
        p.stack(t + 6.0, 42647, m, g, 4.0, name="Burst", base=720); p.camp(t + 6.0, [(g, (x, 0))])


def wingmark(p, t0, t, t2, parties):
    """Everyone is thrown the way they face; the pictures say which corner to land in, and they gather there."""
    p.say_cast(t0, 42614, 4.0); p.status(t0 + 0.3, ALL, 4450, t - 1.0 - t0)
    p.say_cast(t0 + 6.1, 42635 if parties else 42637, 3.0)
    f = p.one(INTER)
    p.cast(t - 4.1, p.one([42621, 42622, 42623, 42624, 42625, 42626]), 12.0)
    x, z = at(f + 180, 24.0)
    k = p.enemy(t - 14.0, f"SUC{int(t)}", 0x47A5, "Candied Succubus", x, z, f, until=t + 1.0); p.tether(t - 13.0, k, BOSS, 319, 9.0)
    p.aoe(t, 42629, circle(30), 0, 0, s=1.0, by=k, name="Dark Mist", base=330)
    for i, d in enumerate((-90, 90)):
        x, z = at(f + d, 19.0)
        b = p.enemy(t - 14.0, f"PB{int(t)}{i}", 0x47A0, "Paint Bomb", x, z, f, until=t + 1.0); p.tether(t - 13.0, b, BOSS, 319, 9.0)
        p.aoe(t, 42617, circle(15), 0, 0, s=1.0, by=b, name="Burst", base=330)
    # Thirty-four yalms: from the far corner into the safe one.
    w = t - 3.2
    a = at(f + 180, 17.5)
    p.go(w, {s: (a[0] + at(45 * i, 0.4)[0], a[1] + at(45 * i, 0.4)[1]) for i, s in enumerate(ALL)}, w + 0.3, exact=True)
    p.push(w, 42636, 34.0, facing=f, name="Wingmark")
    # Where they gather is clear of the pictures already: along the way they flew (a) and across it (b).
    def q(a, b): x, z = at(f, a); u, v = at(f + 90, b); return (x + u, z + v)
    if parties:
        for g, b in zip((G1, G2), (-8.5, 8.5)): p.stack(t2, 42639, g[1], g, 6.0, name="Color Clash"); p.camp(t, [(g, q(15, b))], t2 + 0.1)
    else:
        for g, c in zip(PAIRS, ((8.5, 0), (22, 0), (15, -8.5), (15, 8.5))): p.stack(t2, 42640, g[0], g, 6.0, name="Color Clash"); p.camp(t, [(g, q(*c))], t2 + 0.1)


def thunder(p, t, base=55):
    """Small strikes under everyone."""
    for s in ALL: p.drop(t - 3.1, f"TT{int(t)}{s}", s); p.aoe(t, 42653, circle(3), s=3.0, name="Taste of Thunder", mark=f"TT{int(t)}{s}", base=base)


def pull(p):
    r = p.r
    p.raid(11.3, 42684, 5.0, 360, "Mousse Mural")
    p.mark(16, "Color Riot"); riot(p, 24.5)
    parties = p.coin()
    p.mark(31, "Wingmark"); wingmark(p, 35.1, 61.7, 62.7, parties)
    mousse(p, 70.6); riot(p, 83.9)

    p.mark(88, "Desert")
    p.move(89.1, BOSS, 0, -14)
    p.say_cast(91.3, 42600, 1.0)
    p.say_cast(107.5, 42602, 1.0)
    burn, heat = p.role()
    heat1, heat2 = p.mix(DPS)[:2], None
    lone = p.mix([s for s in ALL])
    d1, d2 = lone[:1], lone[1:2]
    p.status(108.0, d1, 4454, 33.0); p.status(108.0, d2, 4454, 64.0); p.status(108.0, [lone[2]], 4448, 33.0)
    def cacti(times, aid, n, cast):
        for t in times:
            for _ in range(n):
                p.aoe(t, aid, circle(10), r.uniform(-19, 19), r.uniform(-12, 19), s=cast, name="Spray Pain", base=230)
    path = None
    for _ in range(200):
        hz = []
        for i, t in enumerate((121.7, 126.0, 130.3, 134.6)):
            for _ in range(5): hz.append((t, circle(10), r.uniform(-19, 19), r.uniform(-14, 19), 0))
        path = route(p, hz, (0.0, 4.0), 112.0)
        if path: break
    for t, sh, x, z, _ in hz: p.aoe(t, 42657, sh, x, z, s=7.0, name="Spray Pain", base=230)
    follow(p, path or [])
    p.stack(141.1, 39469, lone[2], [s for s in ALL if s not in d1], 6.0, name="Crowd Brulee", base=1100)
    p.aoe(141.1, 42658, circle(15, Centre="target"), base=200, name="Brulee", hits=d1, dd=False); p.ev[-1]["on"] = d1[0]
    p.go(141.1, {d1[0]: (0, 19)}); p.camp(141.1, [([s for s in ALL if s not in d1], (0, -9))])
    p.move(142.4, BOSS, 0, 0)
    mousse(p, 149.7)
    p.say_cast(157.3, 42604, 1.0)
    p.aoe(172.3, 42658, circle(15, Centre="target"), base=200, name="Brulee", hits=d2, dd=False); p.ev[-1]["on"] = d2[0]
    p.go(172.3, {d2[0]: (-17, 17)}); p.camp(172.3, [([s for s in ALL if s not in d2], (9, -9))])
    for x, z in ((-14, -14), (16, 4), (-2, 2)): p.aoe(173.1, 39468, circle(10), x, z, s=8.5, name="Spray Pain", base=200)
    p.say_cast(176.7, 42677, 3.0)
    # The sand swallows whatever stands in it; everyone drops a bomb into it and gets out.
    which = r.randrange(5); sx, sz = [(0, 0), (0, -20), (0, 20), (20, 0), (-20, 0)][which]
    p.map(178.0, 0x1F + which, 0x00020001)
    p.cast(189.0, 42627, 8.0)
    ring = [(sx + at(45 * i, 11.0)[0], sz + at(45 * i, 11.0)[1]) for i in range(8)]
    if which: ring = [turn(q, deg(sx, sz)) for q in ((-16, -14), (-9.5, -9), (-3.2, -14), (3.2, -7), (9.5, -9), (16, -14), (-10, -16), (10, -16))]
    if which: ring = [turn(q, deg(sx, sz)) for q in ((-18, -17), (-11, -17), (-4, -17), (4, -17), (11, -17), (18, -17), (-7, -10), (7, -10))]
    p.spread(190.0, 42678, ALL, 6.0, name="Pudding Graf", s=5.0); p.go(190.0, dict(zip(ALL, ring)))
    for i, (x, z) in enumerate(ring): p.enemy(190.6, f"HB{i}", 0x47A1, "Heaven Bomb", x, z, until=195.0)
    p.map(196.0, 0x1F + which, 0x00080004)
    p.raid(199.0, 42684, 5.0, 360, "Mousse Mural"); riot(p, 209.1)

    p.mark(215, "Adds")
    p.say_cast(217.2, 42661, 3.0)
    def add(t, d, key, base, name, x, z, hp):
        k = p.enemy(t, key, base, name, x, z, 180, until=d, hp=hp, add=True); return k
    def wave(t, d, kinds, n):
        for i, (nm, base, hp) in enumerate(kinds):
            x, z = at(360 / len(kinds) * i + 40, 12.0)
            k = add(t, d, f"{nm[:3]}{n}{i}", base, nm, x, z, hp)
            if nm == "Gimme Cat":
                for m, w in enumerate((t + 12.0, t + 24.0)):
                    if w > d - 1: continue
                    s = p.one(DPS); p.drop(w - 4.0, f"CAT{n}{m}", s); p.aoe(w, 42673, circle(6), s=3.0, name="I Crave Violence", mark=f"CAT{n}{m}", base=230)
            if nm == "Feather Ray":
                s = RANGED[i % 2]; p.tether(t + 1.0, k, s, 17, 10.0)
                p.spread(t + 9.0, 42671, [s], 8.0, name="Water III", base=160); p.go(t + 9.0, {s: (-18 if s == "D3" else 18, 16)})
            if nm == "Jabberwock":
                s = p.one(HEALS + RANGED); p.icon(t + 1.0, s, 23); p.move(t + 2.0, k, *at(200, 6.0), 0, speed=1.2)
    Y, M, C, F_, J = ("Yan", 0x47A8, 5.0), ("Mu", 0x47A7, 2.2), ("Gimme Cat", 0x47AB, 4.0), ("Feather Ray", 0x47AA, 2.5), ("Jabberwock", 0x47A9, 5.0)
    p.say_cast(224.3, 42662, 4.0); wave(227.4, 262.0, [Y, M, M, C], 1)
    p.say_cast(253.4, 42663, 4.0); wave(256.5, 290.0, [F_, F_, M, M], 2)
    p.say_cast(275.5, 42664, 4.0); wave(278.6, 312.0, [Y, C, J], 3)
    p.raid(305.5, 42666, 7.0, 380, "Ready Ore Not")
    p.say_cast(314.6, 42665, 4.0); wave(317.7, 384.0, [Y, F_, F_, M, M, C, J], 4)
    p.raid(388.7, 42666, 7.0, 380, "Ready Ore Not")
    p.cast(397.8, 39485, 6.0)
    # Arrows cross the room, one lane left between them.
    f = p.one(CARD); gap = r.randrange(6)
    lanes = [-17.5 + 7 * i for i in range(6)]
    for i, x in enumerate(lanes):
        if i == gap: continue
        a, b = turn((x, 20), f), turn((x, -20), f)
        k = p.enemy(391.0, f"SS{i}", 0x47A2, "Sweet Shot", *a, f, until=403.0)
        p.charge(401.9, 42630, *a, *b, 7.0, name="Rush", s=1.0, base=300); p.move(402.0, k, *b, f)
    p.camp(401.7, [(ALL, turn((lanes[gap], 0), f))])
    riot(p, 412.9); p.raid(418.9, 42684, 5.0, 360, "Mousse Mural")

    p.mark(424, "River and storm")
    p.move(426.1, BOSS, 0, -14)
    p.say_cast(428.3, 42595, 1.0); p.map(434.0, 4, 0x00800040); p.map(441.1, 4, 0x00200010)
    fire = p.coin()
    p.cast(448.4, 42631 if fire else 42633, 6.0)
    f = p.one(CARD); half = [-17.5, -10.5, -3.5]
    if p.coin(): half = [-x for x in half]
    for i, x in enumerate(half):
        a, b = turn((x, 20), f), turn((x, -20), f)
        k = p.enemy(442.0, f"SR{i}", 0x47A2, "Sweet Shot", *a, f, until=453.5)
        p.charge(452.5, 42630, *a, *b, 7.0, name="Rush", s=1.0, base=300); p.move(452.6, k, *b, f)
    sg = -1 if half[0] > 0 else 1
    if fire:
        for g, z in ((G1, -8), (G2, 8)): p.stack(452.7, 42632, g[1], g, 6.0, name="Taste of Fire"); p.camp(452.7, [(g, turn((10 * sg, z), f))])
    else:
        p.spread(452.7, 42634, ALL, 6.0, name="Taste of Thunder")
        p.go(452.7, {s: turn(((5.5 if i % 2 else 17) * sg, -18 + 5.1 * i), f) for i, s in enumerate(ALL)})
    p.say_cast(454.5, 42648, 1.0); thunder(p, 466.6)
    for n in range(14):
        t = 473.0 + 2.6 * n
        for _ in range(3): p.aoe(t, 42650, circle(4), r.uniform(-19, 19), r.uniform(-19, 19), s=3.0, name="Lightning Bolt", base=180)
    order = p.mix(SUP) + p.mix(DPS)
    prs = [[order[i], order[4 + i]] for i in range(4)]
    for n, t in enumerate((479.0, 489.6, 500.2, 510.8)):
        p.spread(t, 42654, prs[n], 8.0, name="Lightning Storm", icon=602, base=200)
        p.go(t, {prs[n][0]: (-17, 14), prs[n][1]: (17, 14)}); p.camp(t, [([s for s in ALL if s not in prs[n]], (0, -6))])
        p.raid(t + 0.7, 42655, 0, 150, "Levin Drop")
    p.cast(514.9, 42605, 4.0)
    on = p.one(HEALS); p.icon(510.5, on, 305)
    for n in range(5): p.stack(515.9 + 1.1 * n, 42681, on, ALL, 6.0, name="Pudding Party", base=620)
    p.camp(515.8, [(ALL, (0, 0))], 520.7)

    p.mark(526, "Lava")
    p.say_cast(529.9, 42649, 1.0); p.map(536.0, 4, 0x02000100); p.map(543.1, 5, 0x00020001)
    # Three islands; bridges join them. A pair or three to an island, dropping cream as they go round it.
    isles = [at(54, 13.0), at(174, 13.0), at(294, 13.0)]
    teams = [["T1", "D1"], ["T2", "D2", "H2", "D4"], ["H1", "D3"]]
    p.raid(537.0, 42660, 0, 120, "Lava")
    p.cast(546.0, 42679, 5.0)
    for i, g in enumerate(teams): p.icon(541.0, g[0], 316)
    for n, t in enumerate((551.0, 553.0, 555.0, 557.1)):
        for i, (g, (x, z)) in enumerate(zip(teams, isles)):
            q = at(deg(x, z) + (-27 + 18 * n), 15.0)
            p.stack(t, 42680, g[0], g, 5.0, name="Mousse Drip", base=260); p.camp(t, [(g, q)], t + 0.1, exact=True)
            p.drop(t, f"MD{n}{i}", g[0]); p.zone(t + 1.6, f"cream{n}{i}", "circle", 0, 0, 4.2, d=8.0, kills=False, hurts=40, why="stood in the cream", mark=f"MD{n}{i}")
            p.E(t + 0.6, "obj", a=f"0.0:CR{n}{i}", id=0x1EBD92, x=p.X(0), z=p.Z(0), at=f"mark:MD{n}{i}"); p.E(t + 9.5, "unobj", a=f"0.0:CR{n}{i}")
    p.cast(556.0, 42682, 4.0)
    p.F.info(42683, "Moussacre", 190, cone(60, 45), AimFirst=True)
    four = ["T1", "T2", "H1"]
    for s in four: p.E(556.95, "act", a=p.helper(556.5, 556.95, 0, 0), id=42683, x=0, z=0, f=0.0, on=s, hits=next(g for g in teams if s in g))
    thunder(p, 563.1)
    def soak(t, seats, isle):
        x, z = isles[isle]
        for j, (g, d) in enumerate(zip((seats[:4], seats[4:]), (-22, 22))):
            for k, pr in enumerate((g[:2], g[2:])):
                q = at(deg(x, z) + d, 8.5 + 8.0 * k); p.tower(t, 42659, *q, 3.0, pr, name="Explosion", base=130); p.camp(t, [(pr, q)])
    soak(564.9, ["T1", "D1", "T2", "D2", "H1", "D3", "H2", "D4"], 1)
    p.say_cast(569.1, 42614, 4.0); p.status(569.4, ALL, 4450, 13.0)
    # Thrown over the lava, from one island to the one across.
    x, z = isles[1]; f = 354.0
    p.go(582.2, {s: (at(174, 16.0)[0] + 0.2 * i, at(174, 16.0)[1]) for i, s in enumerate(ALL)}, 582.7, exact=True)
    p.push(582.4, 42636, 30.0, facing=f, name="Wingmark")
    thunder(p, 589.3)
    for i, (g, q) in enumerate(zip((["T1", "D1"], ["T2", "D2"], ["H1", "D3"], ["H2", "D4"]), ((-12, -8), (-2, -8), (-12, -16.5), (-2, -16.5)))):
        p.tower(591.3, 42659, *q, 3.0, g, name="Explosion", base=130); p.camp(591.3, [(g, q)])
    p.map(594.0, 4, 0x00080004); p.map(594.0, 5, 0x00080004)
    p.raid(596.3, 42684, 5.0, 360, "Mousse Mural")
    p.mark(600, "Repeats")
    mousse(p, 607.3); riot(p, 620.6); p.move(625.8, BOSS, 0, 0)
    wingmark(p, 631.0, 657.3, 658.7, not parties)
    p.mark(668, "Artistic Anarchy (enrage)")
    p.cast(674.6, 42685, 8.0)
    p.F.info(42686, "Enrage", 9999, circle(100, Centre="caster"), Percent=9999.0, TankPercent=9999.0)
    p.E(680.0, "act", a=BOSS, id=42686, x=0, z=0, f=0.0)
