"""Anabaseios: The Twelfth Circle (Savage), first half. Athena."""
from lib import *

FIGHT = Fight("p12s1", "P12S Part 1 - Athena", 1154, 0x3F2B, "Athena", 470.0, square=True, auto=34423, start=(0, 0))
FIGHT.bane = {33550: [3576], 33551: [3577]}      # a tower of the colour they are already tilted to
HALF = cone(60, 180); COIL, BURST = donut(6, 70), circle(7)


def soul(p, t): p.raid(t, 33540, 5.0, 360, "On the Soul")
def glauk(p, t): p.buster(t, 33532, 5.0, 950, "Glaukopis", shape=rect(60, 5), voke=True); p.buster(t + 3.1, 33533, 0, 950, "Glaukopis", shape=rect(60, 5), icon=None)


def trinity(p, t, f=0, where=None):
    """Three swings, one side or the other each: the wings say which as they light. Close by the line between."""
    direct = p.coin(); a, b, c = (p.coin() for _ in range(3)); p.move(t - 11.0, BOSS, 0, 0, f)
    ids = ((33505, 33506), (33507, 33508), (33509, 33510)) if direct else ((33511, 33512), (33513, 33514), (33515, 33516)); p.cast(t - 0.1, ids[0][0 if a else 1], 10.0, f=f); hz = []
    for n, (w, right) in enumerate(zip((t, t + 2.6, t + 5.2), (a, b, c))):
        g = f + (90 if right else -90); hz.append((w, HALF, 0, 0, g))
        k = p.helper(t - 9.8 + n, w + 0.2, *at(g, 3.0)); p.icon(t - 9.6 + 1.0 * n, k, (421, 423, 425)[n] + (1 if right else 0)); p.aoe(w, ids[n][0 if right else 1], HALF, 0, 0, g, name="Trinity of Souls", base=330)
        q = at(g + 180, 2.2); p.camp(w - 0.05, [(ALL, (q[0] + at(f + 180, 4.0)[0], q[1] + at(f + 180, 4.0)[1]))], w + 0.15, exact=True)


def clone(p, t, key, x, z, f, until): return p.enemy(t, key, 0x3F2C, "Anthropos", x, z, f, until=until)


def light(p, t, xs, f=0):
    for i, x in enumerate(xs): q = turn((x, -20), f); c = clone(p, t - 9.0, f"RL{int(t)}{i}", *q, f + 180, t + 0.8); p.aoe(t, 33518, rect(60, 10), *q, f + 180, s=5.0, name="Ray of Light", base=330, by=c)


def tethers(p, t, key, tied, places):
    for i, (s, (src, q)) in enumerate(zip(tied, places)):
        c = clone(p, t - 16.0, f"{key}{i}", *src, deg(-src[0], -src[1]), t + 0.8); dark = i % 2; p.tether(t - 9.0, c, s, 251 if dark else 250, 9.0); aid = 33522 if dark else 33521; p.F.info(aid, "Shadowsear" if dark else "Searing Radiance", 190, rect(60, 6), AimFirst=True)
        p.cast(t - 0.1, aid, 9.0, by=c, on=s); p.E(t, "act", a=c, id=aid, x=0, z=0, f=0.0, on=s, hits=[s], gives=p.g(s, [(3577 if dark else 3576, 8.0)])); p.go(t - 0.1, {s: q}, t + 0.2)


def glow(p, t, who, spots, soakers):
    """Each leaves a tower where they stand; one of the other colour takes it."""
    for i, (s, q) in enumerate(zip(who, spots)): c = (i + 1) % 2; p.spread(t, 33548 + c, [s], 3.0, name="Astral Glow" if c else "Umbral Glow", base=150); p.go(t - 0.1, {s: q}, t + 0.2); p.tower(t + 3.0, 33550 + c, *q, 3.0, [soakers[i]], s=2.0, name="Astral Advance" if c else "Umbral Advance", base=150); p.go(t + 2.9, {soakers[i]: q})


def chain(p, t, at_, coil, cones, start=None):
    """An orb runs down its chain: in on it, or away from it; and with it a wedge at each, or at each pair."""
    x, z = at_; edge = max(abs(x), abs(z)) > 12; coil = coil or (edge and cones == "eight"); p.aoe(t, 33500 if coil else 33499, COIL if coil else BURST, x, z, s=1.0, name="Superchain Coil" if coil else "Superchain Burst", base=330)
    if start is not None:
        p.enemy(start, f"SO{int(t * 10)}", 0x3F30, "", x, z, until=t + 0.2); m = p.enemy(start + 0.3, f"SC{int(t * 10)}", 0x3F32 if coil else 0x3F31, "", x + 14 * (1 if x <= 0 else -1), z + 10 * (1 if z <= 0 else -1), until=t); p.tether(start + 0.6, m, f"0.0:SO{int(t * 10)}", 229 if coil else 228, t - start - 0.6); p.move(start + 1.0, m, x, z, speed=17.2 / (t - start - 1.0))
        if cones: m = p.enemy(start + 0.3, f"SK{int(t * 10)}", 0x3F33 if cones == "eight" else 0x3F34, "", x - 14 * (1 if x >= 0 else -1), z + 10 * (1 if z <= 0 else -1), until=t); p.tether(start + 0.6, m, f"0.0:SO{int(t * 10)}", 230 if cones == "eight" else 231, t - start - 0.6); p.move(start + 1.0, m, x, z, speed=17.2 / (t - start - 1.0))
    r = 4.0 if coil else 9.0
    def fit(q): return (max(-19, min(19, q[0])), max(-19, min(19, q[1])))
    if cones == "eight": p.aimed(t + 0.05, 33501, cone(100, 28), ALL, x, z, name="Superchain Radiation", base=160); p.go(t - 0.05, {s: fit((x + at(CLOCK[s], r)[0], z + at(CLOCK[s], r)[1])) for s in ALL}, t + 0.2, exact=True)
    elif cones == "four":
        for i, pr in enumerate((("T1", "D1"), ("T2", "D2"), ("H1", "D3"), ("H2", "D4"))): d = (0, 90, 270, 180)[i] if not edge or coil else deg(-x, -z) + (-66, -22, 22, 66)[i]; p.stack(t + 0.05, 33502, pr[0], pr, shape=cone(100, 40), name="Superchain Emission", by=p.helper(t - 0.4, t + 0.2, x, z)); q = at(d, r); p.camp(t - 0.05, [(pr, (x + q[0], z + q[1]))], t + 0.2, exact=True)
    else: q = (x, z) if coil else fit((x * 0.2, z * 0.2 + (9.5 if abs(x) < 3 and abs(z) < 3 else 0))); p.camp(t - 0.05, [(ALL, q)], t + 0.2, exact=True)


def dialogos(p, t):
    """A tank near and the rest far, or the tank far and the rest near."""
    far = p.coin(); p.move(t - 6.0, BOSS, 0, 0); p.cast(t - 0.2, 33534 if far else 33535, 5.0); p.spread(t, 33536 if far else 33537, ["T1"], 6.0, name="Apodialogos" if far else "Peridialogos", base=1000); rest = [s for s in ALL if s != "T1"]; p.stack(t + 1.0, 33538, "H1", rest, 6.0, name="Dialogos", base=1150)
    p.go(t - 0.1, {"T1": (0, -16) if far else (0, -2.0)}, t + 1.2); p.camp(t - 0.1, [(rest, (0, 2.5) if far else (0, 14))], t + 1.2)


def pull(p):
    r = p.r
    soul(p, 11.1); p.mark(18, "Paradeigma 1"); p.say_cast(21.2, 33517, 3.0); xs = (-12, 12); [clone(p, 23.0, f"PA{i}", x, -19, 180, 42.8) for i, x in enumerate(xs)]; p.move(24.3, BOSS, 0, 0); trinity(p, 36.7)
    for t in (36.7, 41.7):
        for i, x in enumerate(xs): p.show(t - 0.1, 33519, by=f"0.0:PA{i}"); p.aoe(t + 0.05, 33520, rect(100, 4), x, -19, 180, name="White Flame", base=250)
    p.mark(54, "Paradeigma 2"); p.say_cast(57.3, 33517, 3.0); p.cast(65.0, 33541, 4.0); a, b = p.role(); p.move(66.0, BOSS, 0, 0)
    tethers(p, 74.8, "PB", a, [((-15, -19), (-12, 17)), ((-5, -19), (-5, 18)), ((5, -19), (5, 18)), ((15, -19), (12, 17))]); glow(p, 75.8, b, [(-9.6, -7), (9.6, -7), (-9.6, 5), (9.6, 5)], a)
    xs = p.one([(-15, 5), (-5, 15)]); light(p, 81.8, xs); q = {(-15, 5): -5, (-5, 15): 5}[xs]; p.camp(81.7, [(ALL, (q, 2))]); soul(p, 88.8); glauk(p, 97.0)

    p.mark(112, "Superchain Theory I"); p.say_cast(116.1, 33498, 5.0); p.move(117.0, BOSS, 0, 0); p.cast(123.2, 33541, 4.0); c = [p.coin() for _ in range(4)]; k = p.mix(["eight", "four"]); L = [at(a, 14.0) for a in p.mix(INTER)[:2]]; S = 118.0
    chain(p, 128.2, L[0], c[0], k[0], S); rr = [p.one(SUP), p.one(DPS)]; p.status(123.8, rr[0], 3581, 10.5); p.status(123.8, rr[1], 3582, 10.5)
    # Two rays from the middle, each with a pair in it to take the edge off.
    p.show(134.3, 33543)
    for i, g in enumerate((["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"])): d = deg(*L[1]) + (30 if i else -30); p.stack(134.3, 33544 + i, g[0], g, shape=rect(100, 6), name="Umbral Impact" if i == 0 else "Astral Impact", base=640, by=p.helper(133.9, 134.6, 0, 0)); p.camp(134.2, [(g, at(d, 11.0))], 134.4)
    chain(p, 136.2, L[1], c[1], None, S); chain(p, 139.4, (0, 0), c[2], k[1], S); chain(p, 142.4, L[0], True, None, S)
    w = p.mix(ALL); A = deg(*L[0]); p.spread(145.6, 33542, w[4:], 6.0, name="Theos's Holy", base=170); p.go(145.5, dict(zip(w[4:], [at(A, 18.0), at(A + 180, 3.0), at(A + 62, 18.0), at(A - 62, 18.0)])), 145.8); glow(p, 145.2, w[:4], [at(A + 35, 12.0), at(A - 35, 12.0), at(A + 90, 8.0), at(A - 90, 8.0)], w[4:])
    p.mark(150, "Trinity of Souls"); trinity(p, 158.4); p.mark(167, "Dialogos"); dialogos(p, 171.1); soul(p, 178.8)

    p.mark(191, "Paradeigma 3"); p.move(190.0, BOSS, 0, 0); p.say_cast(195.3, 33517, 3.0); p.cast(202.4, 33541, 4.0); a, b = p.role()
    tethers(p, 213.7, "PC", a, [((-15, -19), (-15, 16)), ((-10, 19), (-8, -16)), ((10, -19), (8, 16)), ((15, 19), (15, -16))])
    for s, q in zip(b[:2], ((-2.0, 6), (2.0, -6))): p.tower(212.5, 33554, *q, 3.0, [s], s=4.0, name="Shock", base=150); p.go(212.4, {s: q}, 213.9)
    p.camp(213.6, [([b[2]], (-1.5, 0)), ([b[3]], (1.5, 0))], 213.9)
    plus = p.coin(); s, u = b[2], b[3]; p.status(203.0, s, 3583, 17.5); p.status(203.0, u, 3584, 17.5); p.status(203.0, b[:2], 3579, 18.0)
    for m, aid, q, f in ((s, 33546, (-17, -17), 0), (u, 33547, (17, 17), 45)): key = f"TC{aid}"; p.drop(217.4, key, m); p.go(217.3, {m: q}, 217.6); p.aoe(220.5, aid, cross(40, 6), f=f, s=3.0, name="Theos's Cross" if f == 0 else "Theos's Saltire", mark=key, base=300)
    glow(p, 220.8, b[:2], [(-7.5, 4), (7.5, -4)], a[:2]); p.camp(220.4, [([s], (-9, -10)), ([u], (14, 5)), (a[2:], (2, 9))]); soul(p, 230.5); glauk(p, 242.1)
    p.mark(258, "Ultima Blade"); p.move(254.3, BOSS, 0, 0); p.show(265.3, 33523); p.raid(267.3, 33524, 0, 380, "Ultima Blade"); p.target(280.0, False); p.target(324.4, True); p.cast(290.0, 33525, 8.0); o = p.mix(ALL)
    # She goes to each in the order of their numbers, and drives through to the next.
    for i, s in enumerate(o): p.icon(268.5, s, (336, 337, 338, 339, 437, 438, 439, 440)[i])
    for n in range(8):
        t = 290.6 + 3.1 * n; x = -15 if n % 2 == 0 else 15; two = [o[n], o[(n + 4) % 8]]; p.stack(t, 33526, o[n], two, 6.0, name="Palladion", base=430); p.camp(t - 0.1, [(two, (x, 0))], t + 0.2); p.move(t - 0.2, BOSS, x, 0, 90 if x < 0 else 270, speed=80)
        if n < 7: p.go(t + 1.4, {o[(n + 4) % 8]: (x, 11 if n % 4 < 2 else -11)}); p.aoe(t + 1.0, 33527, rect(26, 4), x * 0.6, 0, 90 if x < 0 else 270, name="Shockwave", base=250); p.go(t + 1.5, {o[n]: (x, 11 if n % 4 < 2 else -11)})
    p.show(321.5, 33529); p.move(323.0, BOSS, 0, 0); p.raid(333.2, 33530, 7.0, 400, "Theos's Ultima")

    p.mark(347, "Superchain Theory IIA"); p.say_cast(352.6, 34554, 5.0); S = 354.0; trinity(p, 364.6); e = p.one([(0, -13), (0, 13)]); chain(p, 374.0, e, p.coin(), "four" if p.coin() else "eight", S); dialogos(p, 380.6); soul(p, 387.9)
    p.mark(398, "Superchain Theory IIB"); p.move(395.1, BOSS, 0, 0); p.say_cast(402.5, 34555, 5.0); S = 404.0; p.say_cast(408.6, 33517, 3.0); sd = p.one([-1, 1]); chain(p, 415.6, (13 * sd, 0), True, None, S); p.aoe(418.6, 33539, rect(120, 16), 0, -30, 180, s=5.0, name="Parthenos", base=350); p.camp(418.5, [(ALL, (13 * sd, 0))])
    chain(p, 422.5, (13 * sd, 0), p.coin(), "four", S); z = p.one([-15, 15]); light(p, 425.8, [z, 5 if z < 0 else -5], 90); p.camp(425.7, [(ALL, turn((-5 if z < 0 else 5, 2), 90))]); chain(p, 431.5, (0, 0), p.coin(), p.one(["four", "eight"]), S)
    up = p.one([-1, 1]); p.cast(434.3, 33503, 7.0); [p.aoe(435.4, 33504, rect(10, 20), x, -20 if up < 0 else 10, 180, s=1.0, name="Sample", base=400) for x in (-10, 10)]; p.camp(435.3, [(ALL, (0, 2 if up < 0 else -2))]); soul(p, 442.4); soul(p, 450.5)
    p.mark(456, "Theos's Ultima (enrage)"); p.enrage(466.0, 34134, 7.0)
