"""AAC Heavyweight M2 (Savage): Red Hot and Deep Blue."""
from lib import *

FIGHT = Fight("m10s", "M10S - Red Hot and Deep Blue", 1323, 0x4B57, "Red Hot", 598.0, square=True, auto=48639, start=(-4, -5), hp=92.0, floors={1: 1},
              homes={"T1": (-7, -8), "T2": (7, -8), "D1": (-6, -1), "D2": (6, -1), "H1": (-6, 5), "H2": (6, 5), "D3": (-3, 8), "D4": (3, 8)})
RED, BLUE = BOSS, "0.0:BLUE"
W, E_ = G1, G2            # the fire side and the water side


def dare(p, t, two=True):
    p.raid(t, 46520, 5.0, 300, "Divers' Dare")
    if two: p.raid(t + 0.1, 46521, 5.0, 60, "Divers' Dare", by=BLUE)


def puddle(p, t, key, kind, x, z, s, l=0.0, f=0.0, d=9.0, mark=None, obj=None):
    """Fire left burning on the floor."""
    p.zone(t + 1.2, key, kind, x, z, s, l, f, d=d, kills=False, hurts=45, why="stood in the fire", mark=mark)
    if obj:
        p.E(t + 0.4, "obj", a=f"0.0:O{key}", id=obj, x=p.X(x), z=p.Z(z), at=f"mark:{mark}" if mark else None, rot=int((180 - f) % 360 / 360 * 65535) or None)
        p.E(t + 1.2 + d, "unobj", a=f"0.0:O{key}")


def inferno(p, t, seats, spots, cast=True):
    if cast: p.say_cast(t - 0.8, 46528, 4.3)
    p.spread(t, 46529, seats, 5.0, name="Alley-oop Inferno", s=5.0, base=170); p.go(t, dict(zip(seats, spots)))
    for i, s in enumerate(seats): k = f"IN{int(t)}{i}"; p.drop(t, k, s); puddle(p, t, k.lower(), "circle", 0, 0, 5.0, d=6.0, mark=k, obj=0x1EBF31)


def dip(p, t, seats, x, z, dirs, r_=8.0):
    """A cone at each of them; again where they were, or to either side of it."""
    rev = p.coin()
    p.move(t - 6.0, BLUE, x, z); p.say_cast(t - 0.1, 46560 if rev else 46557, 5.0, by=BLUE)
    p.aimed(t, 46561 if rev else 46558, cone(60, 30), seats, x, z, name="Alley-oop", base=170, keep=f"dip{int(t)}")
    def spot(d, r): u, v = at(d, r); return (x + u, z + v)
    p.go(t, {s: spot(d, r_) for s, d in zip(seats, dirs)}, t + 0.3, exact=True)
    for i, d in enumerate(dirs):
        if rev:
            for o in (-22.5, 22.5): p.aoe(t + 2.6, 46562, cone(60, 15), x, z, d + o, name="Reverse Alley-oop", base=200)
        else: p.aoe(t + 2.6, 46559, cone(60, 15), x, z, name="Alley-oop Double-dip", base=200, like=f"dip{int(t)}{i}")
    p.go(t + 2.6, {s: spot(d + (0 if rev else 22.5), r_) for s, d in zip(seats, dirs)}, t + 2.8, exact=True)


def cutback(p, t):
    """Fire everywhere but a sliver behind him."""
    p.say_cast(t - 0.9, 46537, 4.3); d = p.r.randrange(0, 360, 15)
    p.move(t - 7.0, RED, 0, 0)
    p.aoe(t, 46538, cone(60, 330), 0, 0, d + 180, name="Cutback Blaze", base=300); p.camp(t, [(ALL, at(d, 9.0))], t + 0.8)


def impact(p, t):
    """Blue goes for whoever is farthest away: a tank."""
    p.cast(t - 0.2, 46519, 4.9, by=BLUE)
    p.F.info(44486, "Deep Impact", 780, circle(6, Centre="target"))
    p.F.ranged["44486"] = dict(From="boss", Order=["far"], With=[], Shuffle=False)
    p.E(t, "act", a=BLUE, id=44486, x=0, z=0, f=0.0, on="T2", hits=["T2"])


def swell(p, t, one, two, lane=True, teams=((W, -1), (E_, 1))):
    """A wave pushes everyone along as blue comes down the lane; then all apart, or a light party together each side."""
    f = p.one(CARD); together = p.coin()
    p.say_cast(t - 9.0, 46541, 4.0, by=BLUE); p.target(t - 9.0, False, BLUE)
    p.say_cast(t - 18.1, 46539, 3.0, by=BLUE)
    p.E(t - 9.0, "status", who=BLUE, id=2056, d=12.0, par=0x3ED if together else 0x3EE)
    x, z = at(f + 180, 25.0)
    p.push(t, 46540, 10.0, s=7.0, facing=f, name="Sick Swell")
    p.aoe(t, 46542, rect(50, 15), x, z, f, s=7.0, name="Sickest Take-off", base=300)
    p.target(t + 2.1, True, BLUE); p.move(t + 0.2, BLUE, *at(f, 10.0), f + 180)
    w = t + 2.5
    aid = (46544, 46543) if one else (46552, 46551)
    if together:
        for g, s in teams: p.stack(w, aid[0], g[1], g, 6.0, name="Awesome Slab"); p.go(t, {m: q(f, 14 * s, 5 + 0.4 * i) for i, m in enumerate(g)}, t + 0.3); p.camp(w, [(g, q(f, 14 * s, -5))])
    else:
        ks = [(11, 14), (17, 9), (11, 3), (17, -2)]
        p.spread(w, aid[1], [m for g, _ in teams for m in g], 5.0, name="Awesome Splash")
        for g, s in teams: p.go(t, {m: q(f, a * s, b) for m, (a, b) in zip(g, ks)}, t + 0.3); p.go(w, {m: q(f, a * s, b - 10) for m, (a, b) in zip(g, ks)})


def q(f, across, back):
    """Across the lane and back along it, for a push towards f."""
    x, z = at(f + 90, across); u, v = at(f + 180, back)
    return (x + u, z + v)


def insane(p, t, n, second=False):
    """Red at one side, blue at the other: four cones, one shared cone, or a dive on the tank, one light party each."""
    red = (46566 if n == 0 else 46568, 46567 if n == 0 else 46569) if second else (47255 if n == 0 else 47257, 47256 if n == 0 else 47258)
    zs = (p.one([-13, 0, 13]), p.one([-13, 0, 13]))
    for who, g, sx, z, c, fire in ((RED, W, -1, zs[0], red[0], True), (BLUE, E_, 1, zs[1], red[1], False)):
        p.say_cast(t - 3.0, c, 5.9 if n == 0 else 3.9, by=who)
        x = 12.0 * sx; p.move(t - 1.6, who, x, z)
        k = p.one(["spread", "stack", "tank"]); w = t + 1.1
        slot = 0x0E + {-13: 0, 0: 3, 13: 6}[z] + (0 if fire else 2); p.map(w + 0.4, slot, 0x00080004)
        p.map(t - 5.5, slot, {("spread", 0): 0x00020001, ("stack", 0): 0x00200010, ("tank", 0): 0x00800040, ("spread", 1): 0x02000100, ("stack", 1): 0x08000400, ("tank", 1): 0x20001000}[(k, int(fire))])
        face = 90 * sx
        def spot(d, r): u, v = at(face + d, r); return (max(-19.3, min(19.3, x + u)), max(-19.3, min(19.3, z + v)))
        if k == "spread":
            p.show(t, 46575 if fire else 46576, by=who)
            ds = (-67.5, -22.5, 22.5, 67.5)
            p.aimed(w, 46577 if fire else 46578, cone(60, 43), g, x, z, name="Snap", base=170); p.go(w, {s: spot(d, 6.0) for s, d in zip(g, ds)}, exact=True)
        elif k == "stack":
            p.show(t, 46579 if fire else 46580, by=who)
            p.stack(w, 46581 if fire else 46582, g[1], g, shape=cone(60, 45), name="Re-entry", base=720, by=p.helper(w - 0.4, w, x, z)); p.camp(w, [(g, spot(0, 6.0))])
        else:
            p.show(t, 46583 if fire else 46584, by=who); tank = g[0]
            p.spread(w, 46585 if fire else 46586, [tank], 6.0, name="Vertical", base=900)
            p.go(w, {tank: spot(0, 7.0)}); away = -1 if z > 0 else 1
            p.camp(w, [(g[1:], (x + 3 * sx, max(-18, min(18, z + 9.5 * away))))])
    return sum(zs)


def pull(p):
    r = p.r
    p.enemy(0.05, "BLUE", 0x4B58, "Deep Blue", 4, -5, 180, hp=88.0, pair=True)
    away = [(337.0, 391.5)]
    t = 2.0
    while t < 590:
        if not any(a < t < b for a, b in away) and not any(a - 0.3 < t < b for a, b in ((90, 118), (161, 178), (190, 222), (270, 304), (434, 448), (478, 520))):
            p.F.info(48640, "", 150, SINGLE, Auto=True); p.E(t, "act", a=BLUE, id=48640, x=0, z=0, f=0.0, on="T2", hits=["T2"])
        t += 3.1
    p.tanks_shared(14.6, 46518, 5.0, 1900, "Hot Impact")
    p.mark(18, "Flame Floater")
    p.move(20.7, RED, -16, -16, 180); p.cast(28.2, 46522, 7.0)
    four = p.mix(DPS); ring = [(-16, -16), (-16, 16), (16, 16), (16, -16), (-16, -16)]
    if p.coin(): ring = [(z, x) for x, z in ring]
    p.status(21.5, four[0], 3004, 9.0); p.status(21.5, four[1], 3005, 12.0); p.status(21.5, four[2], 3006, 15.5); p.status(21.5, four[3], 3451, 18.5)
    for n, t in enumerate((30.3, 33.5, 36.8, 39.9)):
        (x, z), (u, v) = ring[n], ring[n + 1]
        p.aimed(t, 46523 + n, rect(60, 8), [four[n]], x, z, name="Flame Floater", base=180); p.go(t, {four[n]: (u, v)}, exact=True); p.move(t, RED, u, v)
        puddle(p, t, f"ff{n}", "rect", (x + u) / 2, (z + v) / 2, 4.0, 20.0, 0 if x == u else 90, d=11.0, obj=0x1EBF30)
        p.camp(t, [([s for s in ALL if s != four[n]], (0, 2))])
    inferno(p, 53.1, ALL, [(-10, -10), (0, -10), (10, -10), (-10, 0), (10, 0), (-10, 10), (0, 10), (10, 10)])
    cutback(p, 62.8)
    p.say_cast(67.7, 46530, 4.3); on = p.one(HEALS); p.icon(63.0, on, 666); a = r.randrange(0, 360, 45)
    for n, t in enumerate((68.4, 70.8, 73.2)):
        x, z = at(a, -9 + 9 * n); p.stack(t, 46531, on, ALL, 6.0, name="Pyrotation", base=900); p.camp(t, [(ALL, (x, z))], t + 0.2)
        if n == 2: p.camp(t + 2.2, [(ALL, at(a + 90, 9.0))], t + 5.5)      # off the last of them at once
        puddle(p, t, f"py{n}", "circle", x, z, 6.0, d=5.0, obj=0x1EBF32)
    dare(p, 82.5, False)

    p.mark(86, "Sick Swell"); p.move(86.6, RED, -4, -5); swell(p, 115.0, True, None)
    dip(p, 125.9, ALL, 0, 0, [CLOCK[s] for s in ALL])
    impact(p, 136.5); p.go(136.4, {"T2": (17, -15)}); p.camp(136.4, [([s for s in ALL if s != "T2"], (0, 6))])
    p.raid(143.5, 46521, 5.0, 340, "Divers' Dare", by=BLUE)
    p.mark(157, "Xtreme Spectacular")
    p.move(149.6, BLUE, 4, -5); p.say_cast(160.9, 46553, 4.0); p.say_cast(160.9, 46554, 4.0, by=BLUE)
    p.target(161.7, False); p.target(161.7, False, BLUE)
    f = p.one([0, 90]); lane = p.one([-1, 1])
    p.aoe(168.7, 46500, rect(50, 30), *turn((5 * -lane, -25), f), f + 180, s=7.4, name="Xtreme Spectacular", base=300); p.camp(168.6, [(ALL, turn((15 * lane, 0), f))])
    for n in range(6): p.raid(169.9 + 0.6 * n, 46556, 0, 80, "Xtreme Spectacular")
    p.raid(173.8, 47050, 0, 260, "Xtreme Spectacular"); p.target(177.4, True); p.target(177.4, True, BLUE)
    p.show(178.8, 46458); p.show(178.8, 46459, by=BLUE)
    p.mark(187, "Insane Air")
    for n, t in enumerate((196.5, 203.8, 211.1, 218.4)): insane(p, t, n)
    p.move(222.0, RED, -4, -5); p.move(222.0, BLUE, 4, -5); dare(p, 229.1); p.show(237.7, 46458); p.show(237.7, 46459, by=BLUE)

    p.mark(240, "Firesnaking and Watersnaking")
    p.raid(244.8, 45953, 5.0, 300, "Firesnaking"); p.status(245.1, W, 4974, 75.0); p.status(245.1, E_, 4975, 75.0)
    west = [(-7, -16), (-17, -8), (-7, 0), (-17, 9)]
    inferno(p, 257.4, W, west); dip(p, 258.0, E_, 6, 0, [22.5, 67.5, 112.5, 157.5], 9.0)
    p.F.info(46464, "Hot Impact", 950, circle(6, Centre="target")); p.icon(263.8, "T1", 259); p.cast(268.8, 46464, 5.0, on="T1"); p.E(268.8, "act", a=RED, id=46464, x=0, z=0, f=0.0, on="T1", hits=["T1"])
    p.go(268.7, {"T1": (-15, -13)}); p.camp(268.7, [([s for s in ALL if s != "T1"], (2, 6))])
    p.say_cast(262.6, 46539, 3.0, by=BLUE); f = p.one([0, 180]); p.cast(275.4, 47249, 5.3, by=BLUE)
    x, z = at(f, 20.0); p.aoe(276.8, 46547, cone(60, 120), x, z, f + 180, s=6.8, name="Deep Varial", base=300)
    side = -1 if f == 0 else 1
    p.camp(276.6, [(W, (-17, 14 * side)), (E_, (17, 14 * side))])
    # The corners beside where he came in from are clear of it.
    inferno(p, 280.1, W, [(-17, -5), (-7, -5), (-17, 6), (-7, 6)])
    slab = p.coin()
    if slab: p.stack(280.0, 46552, "H2", E_, 6.0, name="Awesome Slab"); p.camp(280.0, [(E_, (13, 0))])
    else: p.spread(280.0, 46551, E_, 5.0, name="Awesome Splash"); p.go(280.0, dict(zip(E_, [(17, -5), (7, -5), (17, 6), (7, 6)])))
    p.say_cast(288.5, 46532, 5.0); order = p.mix(W)
    for n, t in enumerate((290.0, 292.0, 294.1, 296.2)):
        s = order[n]; p.show(t - 1.0, 47389); spot = [(-17, -17), (17, -17), (17, 17), (-17, 17)][n]
        p.spread(t, 47390 + n, [s], 6.0, name="Hot Aerial", base=190); p.go(t, {s: spot}); p.move(t, RED, *spot)
        puddle(p, t, f"ha{n}", "circle", *spot, 6.0, d=4.5 if n < 2 else 3.0, obj=0x1EBF32)
        p.camp(t, [([o for o in ALL if o != s], (0, 0))])
    swell(p, 301.3, True, None)
    cutback(p, 308.6); impact(p, 316.0); p.go(315.9, {"T2": (16, -16)}); p.camp(315.9, [([s for s in ALL if s != "T2"], (-4, 7))])
    dare(p, 321.9)

    p.mark(325, "Watery Grave")
    p.move(326.7, RED, -4, -5); p.cast(333.8, 46563, 5.0, by=BLUE); p.map(330.5, 1, 0x00200010); p.map(335.5, 1, 0x00800040)
    p.zone(335.5, "round", "donut", 0, 0, 40.0, 20.0, d=57.0, why="washed off the edge")
    two = [p.one(HEALS), p.one(RANGED)]; free = [s for s in ALL if s not in two]
    p.tower(334.8, 46564, 0, 0, 6.0, two, s=6.0, name="Deep Aerial", base=150); p.camp(334.7, [(two, (0, 0))], 391.0); p.camp(334.7, [(free, (0, 13))])
    p.status(335.2, two, 4829, 56.0, 0x12C)
    p.enemy(336.0, "GRAVE", 0x4B5C, "Watery Grave", 0, 0, 180, until=391.0, hp=7.0, add=True)
    p.target(337.9, False); p.target(337.9, False, BLUE)
    prs = [p.mix(free) for _ in range(6)]
    for n, t in enumerate((345.7, 354.1, 362.6, 371.1, 379.6, 388.3)):
        a = r.randrange(0, 360, 30); x, z = at(a, 19.0); u, v = at(a + 90, 19.0)
        p.move(t - 6.0, RED, x, z, a + 180); p.move(t - 6.0, BLUE, u, v, a + 270)
        s, o = prs[n][0], prs[n][1]
        p.icon(t - 5.0, s, 636); p.icon(t - 5.0, o, 635); p.tether(t - 5.0, RED, s, 57, 5.4); p.tether(t - 5.0, BLUE, o, 57, 5.4)
        p.cast(t, 46533 if n == 0 else 46535, 4.9); p.cast(t, 46534 if n == 0 else 46536, 4.9, by=BLUE)
        # Red's line past the bubble, blue's through it.
        p.F.info(46546, "Xtreme Wave", 170, rect(60, 8), AimFirst=True); p.F.info(46545, "Xtreme Wave", 170, rect(60, 8), AimFirst=True)
        p.aimed(t + 0.5, 46545, rect(60, 8), [s], x, z, name="Xtreme Wave", base=170); p.aimed(t + 0.5, 46546, rect(60, 8), [o], u, v, name="Xtreme Wave", base=170)
        p.go(t + 0.4, {s: at(a + 130, 18.5), o: at(a + 270, 18.5)}); p.camp(t + 0.4, [([w for w in free if w not in (s, o)], at(a + 210, 14.0))])
        p.raid(t + 2.1, 44487, 0, 170, "Scathing Steam", by=RED)
    p.target(390.6, True); p.target(390.6, True, BLUE); p.map(392.5, 1, 0x00020001); p.move(390.8, RED, -4, -5); p.move(390.8, BLUE, 4, -5)
    dare(p, 398.7)

    p.mark(402, "Split")
    p.move(406.9, RED, 0, -19, 180); p.cast(413.0, 46548, 5.0)
    p.aoe(414.3, 46527, rect(60, 8), 0, -20, 180, name="Flame Floater", base=300); p.camp(414.2, [(W, (-11, 0)), (E_, (11, 0))])
    puddle(p, 414.3, "split", "rect", 0, 0, 4.0, 21.0, d=34.0, obj=0x1EBF30)
    inferno(p, 424.3, W, west); dip(p, 429.2, E_, 6, 0, [22.5, 67.5, 112.5, 157.5], 9.0)
    p.icon(431.5, [W[0], W[1]], 659); p.say_cast(436.0, 46486, 4.3)
    for pr, z in ((("T1", "D1"), -11), (("H1", "D3"), 11)): p.stack(436.7, 46487, pr[0], pr, 6.0, name="Freaky Pyrotation"); p.camp(436.7, [(pr, (-12, z))])
    p.say_cast(435.8, 46541, 4.0, by=BLUE); p.target(435.8, False, BLUE)
    p.push(444.7, 46540, 10.0, s=7.0, facing=0, name="Sick Swell"); p.target(446.7, True, BLUE)
    for i, g in enumerate((W, E_)): p.camp(444.6, [(g, (-12 + 24 * i, 6))], 445.0); p.stack(447.2, 46544, g[1], g, 6.0, name="Awesome Slab"); p.camp(447.2, [(g, (-12 + 24 * i, -4))])
    dare(p, 452.9); p.show(460.3, 46458); p.show(460.3, 46459, by=BLUE)

    p.mark(462, "Xtreme Snaking")
    p.raid(467.4, 46510, 5.0, 320, "Xtreme Firesnaking"); p.status(467.8, W, 4827, 55.0); p.status(467.8, E_, 4828, 55.0)
    runners = p.mix(DPS)
    for n, t in enumerate((484.2, 494.7, 505.1, 515.5)):
        side = 1 if insane(p, t, n, True) >= 0 else -1; s = runners[n]
        # Whoever's turn it is gets clear of everyone as the blast on them goes.
        p.spread(t + 5.4, 46513 if n == 2 else 46512, [s], 15.0, name="Bailout", s=1.0, base=190)
        p.go(t + 5.3, {s: (0, -19 * side)}, exact=True); p.camp(t + 5.3, [([o for o in g if o != s], (x, -3 * side)) for g, x in ((W, -13), (E_, 13))])
    p.move(521.0, RED, -4, -5); p.move(521.0, BLUE, 4, -5); dare(p, 527.0); p.show(532.2, 46458); p.show(532.2, 46459, by=BLUE)
    dip(p, 542.1, E_, 6, 0, [22.5, 67.5, 112.5, 157.5], 9.0); inferno(p, 544.6, W, west)
    p.say_cast(551.6, 46530, 4.3); on = "H1"; p.icon(547.0, on, 666)
    others = [s for s in ALL if s != "T2"]
    for n, t in enumerate((552.3, 554.7, 557.1)):
        x, z = (-9 + 7 * n, 10); p.stack(t, 46531, on, others, 6.0, name="Pyrotation", base=900); p.camp(t, [(others, (x, z))], t + 0.2); puddle(p, t, f"pz{n}", "circle", x, z, 6.0, d=5.0, obj=0x1EBF32)
    impact(p, 553.4); p.go(553.3, {"T2": (16, -16)}, 557.0)
    dare(p, 566.5); dare(p, 575.6)
    p.mark(585, "Over the Falls (enrage)")
    p.enrage(596.4, 46588, 9.0)
