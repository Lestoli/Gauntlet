"""Abyssos: The Seventh Circle (Savage). Agdistis. The middle of the room goes; three round platforms are left, south, north-east and north-west.

What the eggs hatch into and who each is tied to is far more tangled in the real fight. Here each batch throws the same shapes
at the same moments, with a spot on every platform clear of them."""
from lib import *


FIGHT = Fight("p7s", "P7S - Agdistis", 1086, 0x3A2D, "Agdistis", 678.0, radius=27.0, auto=30949, start=(0, 0))
S, NE, NW = 180, 60, 300
PLAT = [S, NE, NW]
def pf(k, u=0.0, v=0.0):
    """A spot on a platform: u to the right as seen from the middle, v further out."""
    a = at(k, 16.5 + v); b = at(k + 90, u); return (a[0] + b[0], a[1] + b[1])
RING4 = [(0, 7.5), (-7.5, 0), (7.5, 0), (0, -7.5)]


def spark(p, t): p.raid(t, 30777, 5.0, 360, "Spark of Life")


def aero(p, t, k):
    """A blast on both tanks, apart; or one they share."""
    if p.coin(): p.cast(t, 30773, 7.0); p.spread(t + 0.3, 30775, TANKS, 8.0, name="Dispersed Aero II", base=950); p.go(t + 0.2, {"T1": pf((k + 120) % 360), "T2": pf((k + 240) % 360)}); p.camp(t + 0.2, [(HEALS + DPS, pf(k))])
    else: p.cast(t, 30774, 7.0); p.stack(t + 0.3, 30776, "T1", TANKS, 6.0, name="Condensed Aero II", base=1900); p.camp(t + 0.2, [(TANKS, pf((k + 120) % 360)), (HEALS + DPS, pf(k))])


def eggs(p, t, key, spots, base, name, until):
    p.say_cast(t - 5.1, 30736, 4.0)
    for i, (x, z, f) in enumerate(spots): p.enemy(t, f"{key}{i}", base, name, x, z, f, until=until)


def birds(p, t0, t, key, lanes):
    """Down a line each: [(x, z, facing)]."""
    eggs(p, t0, key, lanes, 0x3A32, "Immature Stymphalide", t + 1.0)
    for i, (x, z, f) in enumerate(lanes): p.cast(t, 30741, 3.0, by=f"0.0:{key}{i}", f=f); p.aoe(t, 30741, rect(60, 8), x, z, f, name="Stymphalian Strike", base=300, by=f"0.0:{key}{i}")
    return [(rect(60, 8), x, z, f) for x, z, f in lanes]


def holy(p, t, groups, places, s=6.0):
    for g, q in zip(groups, places): p.stack(t, 30779, next((x for x in g if x in HEALS), g[0]), g, 6.0, name="Hemitheos's Holy III", s=s); p.camp(t, [(g, q)])


def bough(p, t, kind):
    """Which platforms he brings a hand down on: the near one, the two far ones, or one whole side."""
    if kind == "far": p.cast(t - 0.5, 30758, 6.2); p.aoe(t, 30759, circle(18), *at(S, 24.0), s=7.0, name="Bough of Attis", base=400)
    elif kind == "near": p.cast(t - 0.5, 30753, 5.8); [p.aoe(t, 30754, circle(19), *at(k, 20.0), s=7.0, name="Bough of Attis", base=400) for k in (NE, NW)]
    else:
        w = kind == "west"; p.cast(t - 0.5, 30755 if w else 30756, 4.0); p.aoe(t, 30757, rect(50, 25), -14.5 if w else 14.5, -26, 180, s=5.0, name="Bough of Attis", base=500)


def bonds(p, t, aeros, holies, qa, qh, last=30747, aid2=30748):
    p.spread(t, last, aeros, 7.0, name="Hemitheos's Aero III", base=180); p.go(t, dict(zip(aeros, qa))); rest = [s for s in ALL if s not in aeros]
    g = [rest] if len(holies) == 1 else [rest[::2], rest[1::2]]
    for h, q, w in zip(holies, qh, g):
        w = [h] + [s for s in w if s != h and s not in holies]; p.stack(t, aid2, h, w, 6.0, name="Hemitheos's Holy III", base=1150); p.camp(t, [(w, q)])


def isles(p, t, d): p.zone(t, f"isles{int(t)}", "islands", 0, 0, 10.0, 16.5, f=S, d=d, count=3, why="fell between the platforms")


def pull(p):
    r = p.r
    spark(p, 13.0); aero2 = p.coin()
    p.cast(26.3, 30774 if aero2 else 30773, 7.0)
    if aero2: p.stack(26.6, 30776, "T1", TANKS, 6.0, name="Condensed Aero II", base=1900); p.camp(26.5, [(TANKS, (0, -10)), (HEALS + DPS, (0, 5))])
    else: p.spread(26.6, 30775, TANKS, 8.0, name="Dispersed Aero II", base=950); p.go(26.5, {"T1": (-12, -5), "T2": (12, -5)}); p.camp(26.5, [(HEALS + DPS, (0, 7))])
    p.mark(37, "Immortal's Obol"); p.cast(42.7, 30732, 5.5); p.aoe(44.7, 30733, circle(15), 0, 0, s=7.5, name="Immortal's Obol", base=400); order = p.mix(PLAT); k0, k1 = order[0], order[1]
    p.camp(44.5, [(G1, pf(k0, 0, 2)), (G2, pf(k1, 0, 2))]); isles(p, 45.5, 640.0); p.map(43.0, 0, 0x00020001); p.map(45.0, 0, 0x00200010); p.map(45.3, 0, 0x00800040); [p.map(46.0, b, 0x00020001) for b in (1, 2, 3)]
    # Sparks that walk across the platforms, a step at a time.
    for i, k in enumerate((k0, k1)):
        a = p.one([-1, 1]); hz = []
        for n in range(6):
            u = a * (-12 + 6.0 * n); t = 51.6 + 1.3 * n; q = pf(k, u, 5); p.aoe(t, 30767 if n == 0 else 30768, circle(6), *q, s=7.0 if n == 0 else 0.0, name="Blades of Attis", base=230); hz.append((t, circle(6), *q, 0))
        p.camp(51.4, [((G1, G2)[i], pf(k, 0, -6.5))], 59.5)
    p.say_cast(56.0, 30766, 3.0)

    p.mark(60, "Forbidden Fruit"); p.say_cast(75.8, 30778, 3.0); u = p.one([-1, 1]); lanes = [(*pf(NE, 5.5 * u, 9), NE + 180), (*pf(NW, -5.5 * u, 9), NW + 180)]; birds(p, 64.5, 80.3, "BA", lanes)
    p.enemy(64.5, "BU0", 0x3A31, "Immature Io", *pf(S), until=81.0); p.aoe(80.0, 30738, circle(10), *pf(S), s=3.0, name="Static Moon", base=300); bough(p, 80.0, "far")
    holy(p, 79.9, (G1, G2), (pf(NW, 4.5 * u, 0), pf(NE, -4.5 * u, 0))); aero(p, 91.7, S); spark(p, 102.5)

    p.mark(108, "Inviolate Bonds"); p.say_cast(111.8, 30746, 4.0); m = p.mix(DPS); h = p.mix(HEALS)
    p.status(112.5, m[0], 3308, 9.4); p.status(112.5, m[1], 3397, 20.4); p.status(112.5, h[0], 3309, 9.4); p.status(112.5, h[1], 3398, 20.4)
    bough(p, 121.7, "near"); bonds(p, 121.9, m[:1], h[:1], [pf(S, 8, 3)], [pf(S, -5, 0)])
    w = p.one(["west", "east"]); k = NE if w == "west" else NW; bough(p, 129.9, w); p.camp(129.7, [(ALL, pf(k))]); bonds(p, 132.9, m[1:2], h[1:], [pf(k, 7.5, 3)], [pf(k, -5, 0)])
    p.mark(137, "Roots of Attis"); p.say_cast(138.6, 30734, 3.0); [p.map(139.5, b, 0x00200010) for b in (1, 2, 3)]; [p.map(141.5, b, 0x00800004) for b in (1, 2, 3)]; aero(p, 157.1, S)

    p.mark(163, "Forbidden Fruit 3"); p.say_cast(176.0, 31221, 3.0); where = {s: PLAT[i] for i, g in enumerate((("T1", "H1", "D1"), ("T2", "D2", "D4"), ("H2", "D3"))) for s in g}
    p.push(182.0, 31243, 16.0, 0, 0, s=6.0, name="Hemitheos's Aero IV", base=220); p.go(181.9, {s: at(k + (-6 if i % 2 else 6), 1.8) for i, (s, k) in enumerate(where.items())}, 182.3)
    p.spread(185.8, 30770, ALL, 6.0, name="Hemitheos's Holy", s=5.0, icon=101)
    for i, g in enumerate((("T1", "H1", "D1"), ("T2", "D2", "D4"), ("H2", "D3"))): p.go(185.7, dict(zip(g, [pf(PLAT[i], *q) for q in ((-7, -4), (7, -4), (0, 7))])), 186.0)
    birds(p, 170.9, 188.6, "BB", [(*pf(k, 0, 9), k + 180) for k in PLAT]); p.go(188.5, {s: pf(k, -7 if i % 2 else 7, 0) for i, (s, k) in enumerate(where.items())}); p.say_cast(194.1, 30734, 3.0)

    p.mark(203, "Forbidden Fruit 4"); order = p.mix(PLAT); eggs(p, 210.6, "MA", [(*pf(k), k + 180) for k in order[:2]], 0x3A33, "Immature Minotaur", 226.5); k = order[2]
    # One each side of a tied pair swings a quarter; the platform with nothing on it is for the stack.
    for i, kk in enumerate(order[:2]):
        s = TANKS[i]; p.tether(212.0, f"0.0:MA{i}", s, 57, 14.0); p.cast(226.0, 30744, 2.5, by=f"0.0:MA{i}"); p.F.info(30745, "Bullish Swipe", 300, cone(60, 90), AimFirst=True); p.E(226.4, "act", a=p.helper(226.0, 226.5, *pf(kk)), id=30745, x=0, z=0, f=float(kk), on=s, hits=[s]); p.go(226.3, {s: pf(kk, 0, 7)}, 226.6)
    holy(p, 223.4, [HEALS + DPS], [pf(k)])
    p.mark(233, "Bough of Attis"); bough(p, 240.6, "near"); p.camp(240.4, [(ALL, pf(S))]); w = p.one(["west", "east"]); bough(p, 248.7, w); p.camp(248.5, [(ALL, pf(NE if w == "west" else NW))]); aero(p, 258.3, S)

    p.mark(264, "Forbidden Fruit 5"); where5 = p.mix(PLAT)
    def pairs(t0, t, key, kinds, order, groups):
        """A platform each with something on it, tied to one of those who go there."""
        base = {"mino": (0x3A33, "Immature Minotaur", 30743, "Bullish Slash", cone(60, 45)), "bull": (0x3A31, "Immature Io", 30740, "Static Path", rect(60, 8)), "bird": (0x3A32, "Immature Stymphalide", 30742, "Bronze Bellows", rect(60, 8))}
        p.say_cast(t0 - 5.1, 30736, 4.0)
        for i, (kd, k, g) in enumerate(zip(kinds, order, groups)):
            b, n, aid, nm, shape = base[kd]; e = p.enemy(t0, f"{key}{i}", b, n, *pf(k, 0, -4), k, until=t + 0.8); s = g[0]; p.tether(t0 + 2.0, e, s, {"mino": 57, "bull": 6, "bird": 17}[kd], t - t0 - 2.0)
            p.F.info(aid, nm, 230, shape, AimFirst=True); p.E(t, "act", a=e, id=aid, x=0, z=0, f=float(k), on=s, hits=[s]); p.go(t - 0.1, {s: pf(k, -5, 6)}, t + 0.2); p.camp(t - 0.1, [(g[1:], pf(k, 7.5, -4))], t + 0.2)
    trio = (("T1", "H1", "D1"), ("T2", "D2", "D4"), ("H2", "D3")); pairs(271.1, 286.7, "PA", p.mix(["mino", "bull", "mino"]), where5, trio)
    p.mark(296, "Multicast"); p.say_cast(300.9, 31221, 3.0); p.push(307.0, 30772, 16.0, 0, 0, s=6.0, name="Hemitheos's Aero IV", base=220); a, b = p.mix(PLAT)[:2]; p.go(306.9, {s: at((a if s in G1 else b) + 4 * ((G1 if s in G1 else G2).index(s) - 1.5), 1.8) for s in ALL}, 307.3)
    for n in range(4): [p.aoe(311.0 + 1.3 * n, 30768, circle(6), *pf(k, -9 + 6 * n, 6), name="Blades of Attis", base=230) for k in (a, b)]
    holy(p, 309.7, (G1, G2), (pf(a, 0, -5), pf(b, 0, -5))); p.camp(311.0, [(G1, pf(a, 0, -6.5)), (G2, pf(b, 0, -6.5))], 315.5); aero(p, 324.2, S)

    p.mark(331, "Shadow of Attis"); o = p.mix(PLAT); p.show(342.7, 30763)
    for i, (k, g) in enumerate(zip(o, trio)): p.tower(354.4, 30764, *pf(k, 5, 0), 5.0, g[1:2], s=10.0, name="Burst", base=160); p.enemy(339.0, f"SB{i}", 0x3A32, "Immature Stymphalide", *pf(k, 0, -8), k, until=355.5); p.tether(341.0, f"0.0:SB{i}", g[0], 17, 13.0)
    p.F.info(30742, "Bronze Bellows", 230, rect(60, 8), AimFirst=True)
    for i, (k, g) in enumerate(zip(o, trio)): p.E(354.2, "act", a=f"0.0:SB{i}", id=30742, x=0, z=0, f=float(k), on=g[0], hits=[g[0]]); p.go(354.1, {g[0]: pf(k, -7, 4)}, 354.5); p.camp(354.1, [(g[1:2], pf(k, 6.0, 0)), (g[2:], pf(k, 4.5, -8.6))], 354.6)
    spark(p, 363.3); p.mark(370, "Immortal's Obol 2"); p.cast(376.1, 30732, 5.5); p.aoe(378.1, 30733, circle(15), 0, 0, s=7.5, name="Immortal's Obol", base=400); p.camp(378.0, [(ALL, pf(S, 0, 2))])

    p.mark(391, "Inviolate Purgation"); p.say_cast(396.4, 30750, 4.0); m = p.mix(DPS + [x for x in SUP if x in TANKS]); used = None; T = (407.5, 422.5, 437.5, 452.5)
    an = p.mix(DPS); hn = p.mix(HEALS) + p.mix(TANKS)
    for i in range(4): p.status(397.0, an[i], (3310, 3391, 3392, 3393)[i], T[i] - 397.0); p.status(397.0, hn[i], (3311, 3394, 3395, 3396)[i], T[i] - 397.0)
    # Each blast leaves a storm that takes its whole platform fifteen seconds on, with the next blasts: never where the last one went.
    for i, t in enumerate(T):
        free = p.mix([k for k in PLAT if k != used]); a, b = free[0], free[1]; bonds(p, t, [an[i]], [hn[i]], [pf(a, 0, 5)], [pf(b)]); p.aoe(t + 15.1, 30751, circle(16), *pf(a), s=14.0, name="Hemitheos's Tornado", base=350)
        if i == 0: birds(p, 390.3, 407.9, "BC", [(*pf(b, 8.0, 9), b + 180)]); 
        used = a
    p.camp(467.3, [(ALL, pf(next(k for k in PLAT if k != used)))]); p.raid(429.7, 30946, 6.0, 230, "Light of Life"); p.raid(460.8, 30946, 6.0, 230, "Light of Life")

    p.mark(474, "Hemitheos's Glare"); p.say_cast(486.4, 30734, 3.0); p.cast(493.5, 30760, 5.0); o = p.mix(PLAT); chased = [p.one(["T1", "T2"]), p.one(DPS)]; rest = [s for s in ALL if s not in chased]
    for n in range(6):
        t = 498.6 + 1.0 * n
        for i, s in enumerate(chased): key = f"GL{n}{i}"; p.drop(t - 0.9, key, s); p.aoe(t, 30761 if n == 0 else 30762, circle(6), s=0.8 if n else 0.85, name="Hemitheos's Glare", mark=key, base=45, dd=False)
    for i, s in enumerate(chased): [p.go(497.7 + 1.0 * n, {s: pf(o[i], *turn((0, -7.5), 60 * n))}) for n in range(7)]
    p.camp(498.0, [(rest, pf(o[2], -4.5, 0))], 505.0); birds(p, 481.3, 501.1, "BD", [(*pf(o[2], 5, 9), o[2] + 180)])

    def harvest(cast, t, key, aid, name, kinds): p.mark(cast - 6, name); p.say_cast(cast, aid, 4.0); pairs(cast + 5.1, t, key, p.mix(kinds), p.mix(PLAT), trio)
    harvest(508.0, 528.7, "HA", 31311, "Famine's Harvest", ["mino", "mino", "mino"]); harvest(540.6, 561.3, "HB", 31312, "Death's Harvest", ["bull", "bull", "bird"]); harvest(573.3, 594.0, "HC", 31313, "War's Harvest", ["mino", "bull", "bird"])
    spark(p, 607.0); p.mark(617, "Bough of Attis 2"); bough(p, 626.3, "near"); p.camp(626.1, [(ALL, pf(S))], 626.4); holy(p, 627.5, (G1, G2), (pf(S, -7, -1), pf(S, 7, -1))); w = p.one(["west", "east"]); bough(p, 634.4, w); p.camp(634.2, [(ALL, pf(NE if w == "west" else NW))]); spark(p, 643.1); spark(p, 656.3)
    p.mark(664, "Light of Life (enrage)"); p.enrage(673.5, 30783, 10.0)
