"""AAC Cruiserweight M1 (Savage): Dancing Green."""
from lib import *

FIGHT = Fight("m5s", "M5S - Dancing Green", 1257, 0x47B9, "Dancing Green", 604.0, square=True, auto=41767, start=(0, 0))
FIGHT.soaks["42856"] = dict(Assigned=True, Count=2, Max=2, Unsoaked=9999, Inside=True)      # two sounds, no more and no fewer
HALF = rect(25, 50)
FROG = 0x47BA


def cut(p, t):
    p.cast(t, 42785, 5.0); p.show(t, 42785)
    p.icon(t - 5, TANKS, 471)
    p.aimed(t, 42786, cone(60, 45), TANKS, name="Deep Cut", base=900, gives=[(2088, 9.0)])
    p.go(t, {"T1": (-8, -3), "T2": (8, -3)}); p.camp(t, [(HEALS + DPS, (0, 9))])


def side(p, t, a):
    """A side: a cone for each role. B side: a line for each light party."""
    p.show(t, 37832 if a else 37833)
    if a:
        for g, d in ((TANKS, 0), (HEALS, 120), (DPS, 240)):
            p.stack(t, 42883, g[0], g, shape=cone(60, 45), name="Play A-side", base=400)
            p.camp(t, [(g, at(d, 7.0))], t + 0.3)
    else:
        for g, x in ((G1, -1), (G2, 1)):
            p.stack(t, 42884, g[0], g, shape=rect(50, 8), name="Play B-side", base=720)
            p.camp(t, [(g, (8 * x, 0))], t + 0.3)


def flip(p, t, a): p.say_cast(t, 42880 if a else 42881, 4.0)


def snap(p, t):
    """Two, three or four snaps to one side, then the needle on the other. t: when the needle drops."""
    n, west = r2(p), p.coin()
    cast = {2: [42792, 42793, 42794, 42203], 3: [42800, 42801, 42802, 42205], 4: [42809, 42810, 42811, 42207]}[n]
    if not west: cast = {2: [42795, 42796, 42797, 42204], 3: [42803, 42804, 42805, 42206], 4: [42812, 42813, 42814, 42208]}[n]
    ids = {2: [42798, 42799], 3: [42806, 42807, 42808], 4: [42815, 42816, 42817, 42818]}[n]
    f = 270 if west else 90
    gap = {2: [3.5], 3: [4.0, 3.5], 4: [4.5, 4.0, 3.5]}[n]
    p.cast(t - gap[0] - 0.4, p.one(cast), 5.0, f=180)
    for i, g in enumerate(gap): p.aoe(t - g, ids[i], HALF, 0, 0, f, s=1.0, name="Twist & Drop", base=230)
    p.aoe(t, ids[-1], HALF, 0, 0, f + 180, s=3.4, name="Drop the Needle", base=330)
    x = 1.5 if west else -1.5
    p.camp(t - gap[0] - 0.1, [(ALL, (x * 2, 0))], t - 3.3); p.camp(t - 0.2, [(ALL, (-x * 2, 0))], t + 0.1)


def r2(p): return p.one([2, 3, 4])


def inout(p, t, inside_first):
    p.cast(t, 42876 if inside_first else 42878, 5.0)
    first, second = ((37826, circle(7)), (37827, donut(5, 40))) if inside_first else ((37828, donut(5, 40)), (37829, circle(7)))
    p.aoe(t, first[0], first[1], name="Inside Out"); p.show(t + 2.4, 42877 if inside_first else 42879)
    p.aoe(t + 2.5, second[0], second[1], name="Inside Out")


def floor(p, times):
    f = p.one([0, 90])
    p.tiles = (f, times)
    p.say_cast(times[0] - 4.5, 42834, 2.5)
    for n, t in enumerate(times):
        way = f if n % 2 == 0 else 90 - f
        p.aoe(t, 42835, TILES, 0, 0, way, name="Funky Floor", base=230, by=p.helper(t - 3.6, t, 0, 0))
        p.map(t - 3.8, 3, 0x00020001 if way == 0 else 0x00200010)
    p.map(times[-1] + 0.3, 3, 0x00080004)


def dark(p, t, x, z):
    """That spot, or the one a tile over if the floor lights up under it next after t."""
    f, times = p.tiles
    n = next((i for i, w in enumerate(times) if w >= t - 0.05), None)
    if n is None: return (x, z)
    way = f if n % 2 == 0 else 90 - f
    return (x, z) if not inside(TILES, 0, 0, way, x, z) else (x - 5 if x > 0 else x + 5, z)


def fever(p, t, a, cast):
    """In and out to the beat; a cone at every other role each time, and each comes again on the next beat."""
    p.cast(t - 0.3, cast, 4.8)
    supports_first = p.coin()
    p.F.info(42852, "Get Down!", 150, cone(40, 22), AimFirst=True)
    beats = [t + 2.38 * n for n in range(8)]
    where = {}
    for n, w in enumerate(beats):
        out = n % 2 == 0
        p.aoe(w, (39908 if n == 0 else 42850) if out else 42851, circle(7) if out else donut(5, 40), s=5.2 if n == 0 else 0, name="Get Down!", base=300)
        mine = SUP if (n % 2 == 0) == supports_first else DPS
        p.aimed(w + 0.1, 42852, cone(40, 22), mine, name="Get Down!", base=150, keep=f"gd{int(t)}{n}")
        for i in range(4): p.aoe(w + 2.5, 42853, cone(40, 22), 0, 0, s=2.4, name="Get Down!", like=f"gd{int(t)}{n}{i}", base=200)
        # Those aimed at stand on their mark, the others half a step on, clear of the cones and of the last ones.
        for g in (SUP, DPS):
            base = 0 if g is SUP else 45
            for i, s in enumerate(g):
                p.go(w, {s: at(90 * i + base + (0 if g is mine else 22.5), 8.6 if out else 4.2)}, w + 0.25, exact=True)


def pull(p):
    r = p.r
    cut(p, 15.3)
    p.mark(22, "A-side, B-side")
    a = p.coin()
    flip(p, 27.0, a); snap(p, 37.8); side(p, 39.6, a)
    flip(p, 46.5, not a); snap(p, 57.2); side(p, 59.0, not a)
    p.raid(65.0, 42787, 5.0, 360, "Celebrate Good Times")

    p.mark(72, "Disco Infernal")
    p.raid(77.2, 42838, 4.0, 340, "Disco Infernal")
    times = [82.5 + 4.03 * n for n in range(10)]
    # Burn Baby Burn: in a spotlight, on a tile that is dark, as it runs out.
    early, late = p.role()
    p.status(77.8, early, 4461, 23.5 + 0.0); p.status(77.8, late, 4461, 31.5)
    floor(p, times)
    inout(p, 90.5, p.coin())
    spots = [(-12.5, -12.5), (12.5, -12.5), (12.5, 12.5), (-12.5, 12.5), (-12.5, -2.5), (2.5, -12.5), (12.5, 2.5), (-2.5, 12.5)]
    spots = [dark(p, 101.3 if i < 4 else 109.3, x, z) for i, (x, z) in enumerate(spots)]
    for i, (x, z) in enumerate(spots): p.enemy(79.0, f"SPOT{i}", 0x47BB, "Spotlight", x, z, until=112.0)
    # The light is on for whoever stands under it from a moment before.
    p.go(101.3, {s: spots[i] for i, s in enumerate(early)}); p.go(109.3, {s: spots[4 + i] for i, s in enumerate(late)})
    for w, four in ((101.4, early), (109.4, late)): p.E(w, "must", n="alone", hits=list(four), id=0x47BB, s=2.5, text="not alone in a spotlight")
    a = p.coin(); flip(p, 99.5, a); snap(p, 120.4); side(p, 122.2, a)
    p.raid(128.2, 42787, 5.0, 360, "Celebrate Good Times"); cut(p, 136.0)

    p.mark(143, "Arcady Night Fever")
    def dancers(t, d):
        for i in range(8): p.enemy(t, f"FR{int(t)}{i}", FROG, "Frogtourage", -14 + 4 * i, -21 if i % 2 else -23, 180, until=d)
    p.say_cast(146.9, 39474, 3.0); dancers(147.5, 204.0)
    fever(p, 155.2, True, 42848)
    p.cast(181.2, 42858, 5.8)
    prs = p.mix(list(zip(p.mix(SUP), p.mix(DPS))))
    ds = [185.7, 190.8, 195.9, 200.8]
    for i, (x, y) in enumerate(prs): p.status(175.5, x, 4462, ds[i] - 175.5); p.status(175.5, y, 4463, ds[i] - 175.5)
    last = None
    for n in range(8):
        west = p.coin(); t = 182.2 + 2.5 * n
        p.show(t - 0.1, 42861 if west else 42862, f=180)
        p.aoe(t, 39901, HALF, 0, 0, 270 if west else 90, name="Let's Dance!", base=250)
        x = 2.2 if west else -2.2
        zs = (-9, -3, 3, 9)
        p.go(t - 0.1, {s: (x, zs[i] + (0.0 if s in SUP else 2.6)) for i, pr in enumerate(prs) for s in pr}, t + 0.2, exact=True)
        if n % 2 == 1:
            i = n // 2
            w = ds[i]
            p.stack(w, 42856, prs[i][0], prs[i], 3.0, name="Minor Freak-out", base=180)
            p.go(w - 0.1, {s: (x, zs[i]) for s in prs[i]}, w + 0.1, exact=True)
    p.raid(208.7, 42863, 5.0, 360, "Let's Pose!")

    p.mark(224, "Ride the Waves")
    a = p.coin(); flip(p, 226.9, a)
    p.say_cast(232.6, 42836, 3.5)
    # Two tiles wide and one deep, walking south; the next row of them is a column over.
    col = p.coin(); p.map(232.9, 4, 0x02000200 if col else 0x00800080); p.map(274.0, 4, 0x00080004)
    for n in range(12):
        t = 236.4 + 2.0 * n
        for k in range(0, n + 1, 3):
            row = n - k
            if row > 7: continue
            for x in ((-15, 5) if (k // 3 % 2 == 0) == col else (-5, 15)): p.aoe(t, 42837, rect(5, 10, Centre="caster"), x, -20 + 5 * row, 180, name="Ride the Waves", base=230)
    def beats(t, pairs):
        p.cast(t, 42843 if pairs else 42845, 5.0)
        if pairs:
            for i, pr in enumerate(PAIRS): p.stack(t, 42844, pr[0], pr, 4.0, name="Quarter Beats", s=5.0)
        else: p.spread(t, 42846, ALL, 5.0, name="Eighth Beats", s=5.0)
    pairs = p.coin()
    beats(242.6, pairs); beats(250.6, not pairs)
    for t, two in ((242.6, pairs), (250.6, not pairs)):
        if two: p.camp(t, [(pr, (x, z)) for pr, (x, z) in zip(PAIRS, ((-10, -8), (10, -8), (-10, 8), (10, 8)))])
        else: p.go(t, {s: (-15 + 10 * (i % 4), -7 if i < 4 else 7) for i, s in enumerate(ALL)})
    inout(p, 260.7, p.coin())
    snap(p, 274.1); side(p, 275.9, a); cut(p, 283.6)
    p.raid(290.2, 42787, 5.0, 360, "Celebrate Good Times")

    p.mark(298, "Frogtourage: Moonburn")
    p.say_cast(301.4, 42847, 3.0)
    def moonburn(t, f=None, key="MB"):
        """Lines from the sides, a strip left between or beside them."""
        f = p.one([0, 90]) if f is None else f
        gap = p.one([-15, -5, 5, 15])
        lanes = {-15: [-2.5, 12.5], -5: [-17.5, 7.5], 5: [-7.5, 17.5], 15: [-12.5, 2.5]}[gap]
        for i, x in enumerate(lanes):
            sx, sz = turn((x, -20), f)
            p.enemy(t - 11.5, f"{key}{int(t)}{i}", FROG, "Frogtourage", sx, sz, f + 180, until=t + 1.5)
            p.aoe(t, 42868 if i else 42867, rect(40, 15), sx, sz, f + 180, s=10.5, name="Moonburn", base=300)
        return f, gap
    f, gap = moonburn(316.0)
    pairs = p.coin(); beats(315.5, pairs)
    if pairs: p.camp(315.5, [(pr, turn((gap, z), f)) for pr, z in zip(PAIRS, (-14, -5, 5, 14))])
    else: p.go(315.5, {s: turn((gap + (-3.6 if i % 2 else 3.6), -17.5 + 5 * i), f) for i, s in enumerate(ALL)})
    p.raid(323.6, 42838, 4.0, 340, "Disco Infernal")
    early, late = p.role()
    p.status(324.2, early, 4461, 11.0); p.status(324.2, late, 4461, 21.0)
    lights = [(-7.5, -7.5), (7.5, -7.5), (7.5, 7.5), (-7.5, 7.5)]
    for i, (x, z) in enumerate(lights): p.enemy(325.0, f"LT{i}", 0x47BB, "Spotlight", x, z, until=347.0)

    def backup(t, baiters, corners, key):
        """Four of them swing at whoever is nearest each."""
        for i, s in enumerate(baiters):
            d = 90 * i + (45 if corners else 0)
            x, z = at(d, 24.0 if corners else 18.0)
            k = p.enemy(t - 9.0, f"{key}{i}", FROG, "Frogtourage", x, z, d + 180, until=t + 1.5)
            p.cast(t, 42871, 8.9, by=k, f=d + 180)
            p.F.info(42872, "Back-up Dance", 170, cone(60, 45), AimFirst=True)
            p.F.ranged["42872"] = dict(From="caster", Order=["near"], With=[], Shuffle=False)
            q = turn((4.0, 0.0), d); b = at(d, 21.0 if corners else 16.0)
            spot = (max(-19, min(19, b[0] + q[0])), max(-19, min(19, b[1] + q[1])))
            p.go(t, {s: spot}, t + 0.2, exact=True)
            p.E(t, "act", a=k, id=42872, x=0, z=0, f=d + 180, on=s, hits=[s])
    for t, inn, out, key in ((335.2, early, late, "BA"), (345.1, late, early, "BB")):
        backup(t, out, False, key)
        p.go(t, {s: tuple(v * 0.6 for v in lights[i]) for i, s in enumerate(inn)}, t + 0.3, exact=True)
    a = p.coin(); flip(p, 340.0, a); snap(p, 355.1); side(p, 356.9, a)
    p.raid(362.9, 42787, 5.0, 360, "Celebrate Good Times")

    p.mark(371, "Arcady Night Encore")
    p.say_cast(374.3, 39474, 3.0); dancers(375.0, 424.0)
    fever(p, 382.6, True, 41840)
    p.cast(408.6, 41872, 5.8)
    last = None
    for n in range(8):
        f = p.one([d for d in CARD if d != last]); last = f; t = 409.6 + 1.52 * n
        p.show(t - 0.1, {270: 41874, 90: 41875, 0: 41873, 180: 41876}[f], f=180)
        p.aoe(t, 41877, HALF, 0, 0, f, name="Let's Dance! Remix", base=230)
        p.camp(t - 0.1, [(ALL, at(f + 180, 1.9))], t + 0.1, exact=True)
    p.raid(428.2, 42864, 5.0, 360, "Let's Pose!")

    p.mark(444, "Do the Hustle")
    p.say_cast(447.5, 42847, 3.0)
    def hustle(t, who, f, key, aid):
        if who == BOSS: p.aoe(t, aid, cone(50, 180), 0, 0, f, s=5.0, by=BOSS, name="Do the Hustle", base=300)
        else:
            x, z = at(f, 17.0); f2 = f + 180 + p.one([90, -90])
            k = p.enemy(t - 6.0, key, FROG, "Frogtourage", x, z, f + 180, until=t + 1.2)
            p.aoe(t, aid, cone(50, 180), 0, 0, f2, s=5.0, by=k, name="Do the Hustle", base=300)
    hustle(454.6, "F", 0, "HA", 42869); hustle(454.6, "F", 90, "HB", 42870)
    hustle(458.7, "F", 180, "HC", 42869); hustle(458.7, "F", 270, "HD", 42870)
    hustle(462.7, BOSS, p.one(CARD), None, 42788)
    for t, k in ((479.4, "BC"), (495.2, "BD")):
        # Two strips cross; four bait the frogs outside, the others wait where it is dark.
        f = p.one([0, 90])
        for i, x in enumerate((-12.5, 12.5)):
            sx, sz = turn((x, -20), f)
            p.enemy(t - 11.5, f"M{k}{i}", FROG, "Frogtourage", sx, sz, f + 180, until=t + 1.4)
            p.aoe(t - 0.1, 42868 if i else 42867, rect(40, 15), sx, sz, f + 180, s=10.5, name="Moonburn", base=300)
        two = (("T1", "D1") if k == "BC" else ("T2", "D2"))
        rest = [s for s in ALL if s not in two]
        for i, z in enumerate((-18.0, 18.0)):
            q = turn((-20.0, z * 0.72), f); g = p.enemy(t - 9.0, f"{k}{i}", FROG, "Frogtourage", q[0], q[1], f + 90, until=t + 1.4)
            p.cast(t, 42871, 8.9, by=g, f=f + 90)
            p.E(t, "act", a=g, id=42872, x=0, z=0, f=0.0, on=two[i], hits=[two[i]])
            p.go(t, {two[i]: turn((-3.0, z), f)}, t + 0.2, exact=True)
        p.go(t, {s: turn((2.5 if i % 2 else -2.5, -4 + 1.6 * i), f) for i, s in enumerate(rest)}, t + 0.2, exact=True)
    hustle(504.5, "F", 0, "HE", 42869); hustle(504.5, "F", 90, "HF", 42870)
    cut(p, 512.3)

    p.mark(518, "Funky Floor 2")
    floor(p, [523.2 + 4.03 * n for n in range(8)])
    pairs = p.coin()
    if pairs:
        for pr, (x, z) in zip(PAIRS, ((-7.5, -7.5), (7.5, -7.5), (-7.5, 7.5), (7.5, 7.5))): cx, cz = dark(p, 531.2, x, z); p.go(530.2, {pr[0]: (cx - 0.7, cz), pr[1]: (cx + 0.7, cz)}, 531.4, exact=True)
    beats(530.8, pairs); inout(p, 538.9, p.coin()); beats(550.6, not pairs)
    p.raid(557.9, 42787, 5.0, 340, "Celebrate Good Times"); p.raid(568.0, 42787, 5.0, 340, "Celebrate Good Times")
    p.mark(585, "Frogtourage Finale (enrage)")
    p.say_cast(588.3, 42209, 3.0)
    p.enrage(603.4, 42873, 12.0)
