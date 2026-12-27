"""Abyssos: The Eighth Circle (Savage), first half. Hephaistos. Always the snake first here, then the centaur."""
from lib import *

C = 100.0           # the snake's half of the log runs a hundred ahead
FIGHT = Fight("p8s1", "P8S Part 1 - Hephaistos", 1088, 0x3AC9, "Hephaistos", 476.0, square=True, auto=31047, start=(0, -10))


def genesis(p, t): p.raid(t, 31044, 5.0, 360, "Genesis of Flame")
def viper(p, t): p.buster(t, 31045, 5.0, 900, "Flameviper", shape=rect(60, 5), voke=True); p.buster(t + 3.2, 31046, 0, 900, "Flameviper", shape=rect(60, 5), icon=None)


def flares(p, t, octa, spots8, spots4):
    if octa: p.spread(t, 31000, ALL, 6.0, name="Emergent Octaflare"); p.go(t, dict(zip(["H1", "D3", "T1", "D1", "T2", "D2", "H2", "D4"], spots8)))
    else:
        for pr, q in zip((("H1", "D3"), ("T1", "D1"), ("T2", "D2"), ("H2", "D4")), spots4): p.stack(t, 31001, pr[0], pr, 3.0, name="Emergent Tetraflare"); p.go(t, {pr[0]: (q[0], q[1] - 0.6), pr[1]: (q[0], q[1] + 0.6)})


def forge(p, t, centre, f=0, aids=(30994, 30995), src=None):
    """Fangs down the middle, or wings to both sides. Returns what it covers."""
    if centre: hz = [(rect(42, 14), *turn((0, -21), f), f + 180)]
    else: hz = [(rect(42, 14), *turn((x, -21), f), f + 180) for x in (-14, 14)]
    if centre: p.aoe(t, aids[0], *hz[0], s=8.0, name="Scorching Fang", base=330)
    else: [p.aoe(t, aids[1], rect(14, 42), *turn((x, 0), f), f + (90 if x < 0 else 270), s=8.0, name="Sun's Pinion", base=330) for x in (-21, 21)]      # in from the walls
    return hz


def torches(p, t, cells):
    """Ten by ten each: which of the sixteen burn."""
    hz = [(rect(10, 10), -15 + 10 * a, -20 + 10 * b, 180) for a, b in cells]
    for h in hz: p.aoe(t, 31015, *h, s=10.0, name="Torch Flame", base=300)
    return hz


def lanes8(centre): return [(x, z) for x in ((-13.5, 13.5) if centre else (-5.7, 5.7)) for z in (-16, -5.5, 5.5, 16)]
def lanes4(centre): return [(-13.5, -8), (-13.5, 8), (13.5, -8), (13.5, 8)] if centre else [(0, -15), (0, -5), (0, 5), (0, 15)]


def concept(p, t, four=False): octa = p.coin(); p.say_cast(t, 30996 if octa else 30997, 3.0); return octa


def gorgons(p, t0, times, spots, key):
    """Four of them come up; two at a time they must be looked back at by those who can turn them to stone, and then burned."""
    p.say_cast(t0, 31018, 3.0); first, second = p.mix(ALL)[:4], []; order = p.mix([0, 1, 2, 3]); second = [s for s in ALL if s not in first]
    for n, (t, who) in enumerate(zip(times, (first, second))):
        eyes, blood = who[:2], who[2:]; p.status(t0 - 5.0, who, 3004 + n, t - t0 + 8.0); p.status(t0 - 5.0, eyes, 3351, t + 2.5 - t0 + 5.0); p.status(t0 - 5.0, blood, 3326, t + 5.6 - t0 + 5.0)
        for i, k in enumerate(order[2 * n:2 * n + 2]):
            d = spots[k]; q = at(d, 17.0); g = p.enemy(t0 + 1.0, f"{key}{n}{i}", 0x3ACC, "Gorgon", *q, d + 180, until=t + 5.7); p.cast(t, 31019, 8.0, by=g); p.show(t + 0.1, 26404, by=p.helper(t - 0.3, t + 0.5, *q))
            p.F.info(31021, "Eye of the Gorgon", 900, cone(25, 40)); h = p.helper(t + 2.0, t + 2.6, 0, 0, on=eyes[i]); p.E(t + 2.5, "act", a=h, id=31021, x=0, z=0, f=float(d), own=eyes[i]); p.go(t + 2.4, {eyes[i]: at(d, 8.0)}, t + 2.6)
            p.spread(t + 5.6, 31023, [blood[i]], 5.0, name="Blood of the Gorgon", base=150); p.go(t + 5.5, {blood[i]: at(d, 15.5)}, t + 5.7)
        rest = [s for s in ALL if s not in who]; p.camp(t + 2.4, [(rest + blood, (0, 0))], t + 2.6); p.camp(t + 5.5, [(rest + eyes, (0, 0))], t + 5.8)


def footprint(p, t):
    p.move(t - 5.0, BOSS, 0, 0); p.push(t, 28937, 20.0, 0, 0, name="Footprint", base=230); d = p.mix(INTER)[:2]; p.go(t, {s: at(d[0] if s in G1 else d[1], 1.0 + 0.3 * (G1 if s in G1 else G2).index(s)) for s in ALL}, t + 0.3); return d


def quad(p, t, aids, cast=None):
    """From a wall: a great shove right across, so be near it; or a crush, so be as far as there is."""
    d = p.one(CARD); q = at(d, 20.0); impact = p.coin()
    if cast: p.cast(t - 0.8, 31236 if impact else 31237, 5.0, f=d + 180)
    p.move(t - 1.2, BOSS, *q, d + 180, speed=60)
    if impact: p.push(t, aids[0], 30.0, *q, s=0.8, name="Quadrupedal Impact", base=250); u = at(d + 180, 1.0); p.go(t, {s: (q[0] + u[0] * (2.0 + 0.15 * i), q[1] + u[1] * (2.0 + 0.15 * i)) for i, s in enumerate(ALL)}, t + 0.3, exact=True); return at(d + 180, 13.0)
    p.aoe(t, aids[1], circle(30), *q, s=0.8 if cast is None else 5.0, name="Quadrupedal Crush", base=400); e = at(d + 180 + p.one([-40, 40]), 25.0); e = (max(-18.5, min(18.5, e[0])), max(-18.5, min(18.5, e[1]))); p.camp(t, [(ALL, e)]); return e


def pull(p):
    r = p.r
    genesis(p, 12.1); p.mark(15, "Conceptual Flare"); o = concept(p, 18.2); p.say_cast(24.4, 30967, 3.0)
    centre = p.coin(); odd = p.r.randrange(2); cells = [(a, b) for a in range(4) for b in range(4) if b % 2 == odd]; torches(p, 38.5, cells); p.cast(39.9, 30992 if centre else 30993, 7.0); forge(p, 40.9, centre)
    s8, s4 = lanes8(centre), lanes4(centre)
    def dry(q): z = q[1]; b = int((z + 20) // 10); return q if b % 2 != odd else (q[0], (-20 + 10 * b - 1.6) if b > 0 and abs(z - (-20 + 10 * b)) < 5.6 else (-20 + 10 * b + 11.6) if b < 3 else -20 + 10 * b - 1.6)
    for who, q in zip(["H1", "D3", "T1", "D1", "T2", "D2", "H2", "D4"], s8 if o else [q for q in s4 for _ in (0, 1)]): p.go(38.4, {who: dry(q)}, 38.6)
    flares(p, 41.1, o, s8, s4); viper(p, 48.3)

    p.mark(60, "Snake"); p.say_cast(63.9, 31052, 3.0); p.move(65.0, BOSS, 0, 0); p.aoe(71.2, 31017, circle(10), 0, 0, s=5.0, name="Snaking Kick", base=330, by=BOSS); p.say_cast(77.3, 31002, 3.0)
    gorgons(p, 83.4, (98.6, 106.7), p.one([CARD, INTER]), "GA"); p.raid(221.8 - C, 31210, 5.0, 380, "Ektothermos")

    p.mark(136, "Illusory Creation"); p.move(136.0, BOSS, 0, 0); p.say_cast(240.2 - C, 31004, 3.0); p.say_cast(246.3 - C, 31055, 3.0)
    def illusions(t, key):
        """One at the north wall, one at the west: what they leave between them is one square, two, or four corners."""
        a, b = p.one([(1, 1), (1, 0), (0, 1)]) if key == "IB" else p.one([(1, 1), (1, 0), (0, 1), (0, 0)])
        for i, (k, x, z, f) in enumerate(((a, 0, -20, 180), (b, -20, 0, 90))): e = p.enemy(t - 9.0, f"{key}{i}", 0x3ACD, "Illusory Hephaistos", x, z, f, until=t + 0.6); p.cast(t - 1.0, 31056 if k else 31057, 7.0, by=e, f=f)
        forge(p, t, a, 0, (31058, 31059)); forge(p, t, b, 270, (31058, 31059)); return a, b
    a, b = illusions(255.1 - C, "IA")
    four = {(1, 1): [(-13.5, -13.5), (13.5, -13.5), (13.5, 13.5), (-13.5, 13.5)], (1, 0): [(-16, -3), (-9, 3), (9, -3), (16, 3)], (0, 1): [(-3, -16), (3, -9), (-3, 9), (3, 16)], (0, 0): [(-6, -6), (6, -6), (6, 6), (-6, 6)]}[(a, b)]
    close = {(1, 1): (9.5, 9.5), (1, 0): (13, 0), (0, 1): (0, 13), (0, 0): (0, 0)}[(a, b)]
    fl, li = p.role(); p.cast(254.5 - C, 31009, 5.0); p.spread(255.3 - C, 29390, fl, 6.0, name="Hemitheos's Flare", base=180); near = (0, 0) if (a, b) == (0, 0) else close
    if (a, b) == (1, 0): four = [(-17.5, 5), (-10, -5), (9, 5.5), (17.8, 5.5)]; near = (12, -5.5)
    if (a, b) == (0, 1): four = [(5, -17.5), (-5, -10), (5.5, 9), (5.5, 17.8)]; near = (-5.5, 12)
    if (a, b) == (1, 1): four = [(-13.5, -13.5), (13.5, -13.5), (-13.5, 13.5), (17.5, 17.5)]; near = (9.0, 9.0)
    p.go(255.2 - C, dict(zip(fl, four))); p.camp(255.0 - C, [(li, near)], 255.5 - C); p.aimed(259.5 - C, 31008, rect(60, 5), li, 0, 0, name="Nest of Flamevipers", base=170); p.go(259.4 - C, {s: at(90 * i + 45, 5.0) for i, s in enumerate(li)}); p.go(259.4 - C, {s: at(90 * i, 15.0) for i, s in enumerate(fl)}); p.show(258.7 - C, 31010)
    a, b = illusions(267.2 - C, "IB"); o = p.coin() if (a, b) != (1, 1) else False; p.cast(266.8 - C, 31005 if o else 31006, 5.0)
    wide = {(1, 0): ([(x, z) for x in (-18.5, -8.6, 8.6, 18.5) for z in (-5.8, 5.8)], [(-17, 0), (-9, 0), (9, 0), (17, 0)]), (0, 1): ([(z, x) for x in (-18.5, -8.6, 8.6, 18.5) for z in (-5.8, 5.8)], [(0, -17), (0, -9), (0, 9), (0, 17)]), (1, 1): ([], [(-13.5, -13.5), (-13.5, 13.5), (13.5, -13.5), (13.5, 13.5)])}[(a, b)]; flares(p, 267.6 - C, o, *wide)
    odd = p.r.randrange(2); torches(p, 279.8 - C, [(x, z) for x in range(4) for z in range(4) if x % 2 == odd]); p.camp(279.7 - C, [(G1, (-15 + 10 * (1 - odd), 3)), (G2, (5 + 10 * (1 - odd), 3))]); genesis(p, 283.9 - C)

    p.mark(293 - C, "Centaur"); p.say_cast(296.4 - C, 31051, 3.0); d = footprint(p, 302.8 - C); p.cast(308.5 - C, 31027, 5.0); order = [p.mix(DPS), p.mix(SUP)]
    corner = [at(INTER[i], 22.0) for i in range(4)]
    for n in range(4): t = 309.7 - C + 2.12 * n; two = [order[0][n], order[1][n]]; p.raid(t, 31028, 0, 90, "Rearing Rampage"); p.spread(t + 0.1, 31029, two, 6.0, name="Uplift", base=150)
    for i, s in enumerate(ALL): p.go(309.6 - C, {s: at(CLOCK[s], 15.0)}, 316.5 - C)
    prs = p.mix(PAIRS); p.cast(321.4 - C, 31030, 5.0)
    for n, pr in enumerate(prs): p.stack(322.5 - C + 2.27 * n, 31031, pr[0], pr, 6.0, name="Stomp Dead"); p.camp(322.4 - C, [(pr, at(90 * n + 45, 10.0))], 329.6 - C)

    p.mark(343 - C, "Fourfold Fires"); p.move(340.0 - C, BOSS, 0, 0); o = concept(p, 346.7 - C); p.say_cast(352.8 - C, 30962, 3.0); [p.aoe(358.6 - C, 31060, circle(15), *at(k, 28.3), s=5.0, name="Abyssal Fires", base=330) for k in INTER]; p.camp(358.5 - C, [(ALL, (0, 3))])
    # Three snakes: each blast is all of the room near where it lies.
    ks = p.mix(INTER); p.say_cast(362.0 - C, 30960, 3.0)
    for i, k in enumerate(ks[:3]): e = p.enemy(362.0 - C, f"SU{i}", 0x3AD0, "Suneater", *at(k, 24.0), k + 180, until=387.0 - C)
    p.F.info(31013, "Cthonic Vent", 330, circle(23))
    for t, aid, hot in ((367.9, 31013, ks[:2]), (376.9, 31054, ks[2:3]), (385.9, 31014, ks[:1])):
        for k in hot: p.aoe(t - C, aid, circle(23), *at(k, 24.0), s=5.0 if aid == 31013 else 2.0, name="Cthonic Vent", base=330)
        q = clear([(circle(23), *at(k, 24.0), 0) for k in hot], (0, 0), 17.5, True, 1.0)
        if aid != 31054: p.camp(t - C - 0.1, [(ALL, q)])
    k = ks[2] + 180; o2 = p.coin(); p.cast(376.4 - C, 31005 if o2 else 31006, 5.0); grid = [turn((x, z), k) for x, z in ((-21, -4), (21, -4), (-14, -11), (14, -11), (-7, -18), (7, -18), (0, -11), (0, -25))]
    flares(p, 377.4 - C, o2, grid, [turn(q, k) for q in ((-16, -8), (16, -8), (-6, -17), (6, -17))])
    centre = p.coin(); p.cast(390.6 - C, 30992 if centre else 30993, 7.0); forge(p, 391.6 - C, centre); flares(p, 391.8 - C, o, lanes8(centre), lanes4(centre)); viper(p, 399.0 - C)

    p.mark(411 - C, "Snake 2"); p.say_cast(414.6 - C, 31052, 3.0); p.move(415.5 - C, BOSS, 0, 0); p.aoe(421.9 - C, 31017, circle(10), 0, 0, s=5.0, name="Snaking Kick", base=330, by=BOSS); p.say_cast(428.0 - C, 31002, 3.0); p.say_cast(434.1 - C, 31018, 3.0)
    m = [p.mix(DPS), p.mix(SUP)]
    for i, k in enumerate(INTER): g = p.enemy(435.0 - C, f"GB{i}", 0x3ACC, "Gorgon", *at(k, 20.0), k + 180, until=452.0 - C); p.cast(449.3 - C, 31019, 8.0, by=g)
    # In from the outside first; then two and two, those with the look and those with the blood.
    for i, x in enumerate((-15, 15)): h = p.enemy(442.0 - C, f"SP{i}", 0x3ACE, "Illusory Hephaistos", x, -22, 180, until=451.0 - C); p.aoe(450.3 - C, 31026, rect(60, 10), x, -22, 180, s=6.0, name="Gorgospit", base=300, by=h)
    p.camp(449.2 - C, [(ALL, (0, 0))], 450.4 - C)
    for t, w, off in ((451.8 - C, 0, INTER), (457.8 - C, 1, CARD)):
        four = [m[0][2 * w], m[0][2 * w + 1], m[1][2 * w], m[1][2 * w + 1]]; p.F.info(31021, "Eye of the Gorgon", 900, cone(25, 40))
        for s, k in zip(four[:2], off[:2]): h = p.helper(t - 0.4, t + 0.1, 0, 0, on=s); p.E(t, "act", a=h, id=31021, x=0, z=0, f=float(k), own=s); p.go(t - 0.1, {s: at(k, 6.0)}, t + 0.1); p.status(430.0 - C, s, 3351, t - 430.0 + C)
        p.spread(t, 31023, four[2:], 5.0, name="Blood of the Gorgon", base=150); p.go(t - 0.1, {s: at(k, 11.0 if w == 0 else 14.0) for s, k in zip(four[2:], off[2:])}, t + 0.1); p.status(430.0 - C, four[2:], 3326, t - 430.0 + C); p.camp(t - 0.1, [([s for s in ALL if s not in four], (0, 0))], t + 0.1)
    p.say_cast(456.4 - C, 31025, 3.0); f = p.one([0, 45]); lanes_ = [(-13, f), (13, f)] if p.coin() else [(-13, f + 90), (13, f + 90)]
    for i, (x, g) in enumerate(lanes_): q = turn((x, -24), g); h = p.enemy(457.5 - C, f"SQ{i}", 0x3ACE, "Illusory Hephaistos", *q, g + 180, until=466.0 - C); p.aoe(465.3 - C, 31026, rect(60, 10), *q, g + 180, s=6.0, name="Gorgospit", base=300, by=h)
    p.show(466.9 - C, 31022, by=p.helper(466.5 - C, 467.2 - C, 0, 0)); p.stack(467.8 - C, 31024, "H1", ALL, 6.0, name="Breath of the Gorgon", base=1200); p.camp(465.2 - C, [(ALL, (0, 2))], 468.2 - C); viper(p, 481.0 - C)

    p.mark(493 - C, "Centaur 2"); p.say_cast(496.6 - C, 31051, 3.0); footprint(p, 503.1 - C); quad(p, 510.2 - C, (28932, 28933), True); two = p.coin(); p.say_cast(515.8 - C, 30999 if two else 30998, 3.0)
    p.mark(524 - C, "Blazing Footfalls"); p.move(525.0 - C, BOSS, 0, 0); p.cast(531.0 - C, 31032, 12.0); p.target(531.0 - C, False)
    def blaze(t):
        """Straight through the middle: nobody in his way, and everyone thrown to the sides."""
        ns = p.coin(); f = 0 if ns else 90; q = turn((0, -20), f); p.move(t - 0.5, BOSS, *q, f + 180, speed=80); p.aoe(t, 31038, rect(42, 14), *q, f + 180, s=0.6, name="Trailblaze", base=400); p.move(t, BOSS, -q[0], -q[1], f + 180, speed=80)
        # Which side is whose, and how they get there from where they were thrown: solve.py.
        return f
    f = blaze(531.6 - C)
    if two: [(p.stack(532.8 - C, 31003, g[1], g, 6.0, name="Emergent Diflare"), p.camp(532.8 - C, [(g, turn((14 * s_, 2), f))])) for g, s_ in ((G1, -1), (G2, 1))]
    else: [(p.stack(532.8 - C, 31001, pr[0], pr, 3.0, name="Emergent Tetraflare"), p.camp(532.8 - C, [(pr, turn(q, f))])) for pr, q in zip((("H1", "D3"), ("T1", "D1"), ("T2", "D2"), ("H2", "D4")), ((-14, -4), (-14, 6), (14, -4), (14, 6)))]
    quad(p, 537.4 - C, (28934, 28935)); blaze(541.2 - C); land = quad(p, 545.0 - C, (28934, 28935)); odd = p.r.randrange(2); p.target(547.4 - C, True)
    torches(p, 548.6 - C, [(x, z) for x in range(4) for z in range(4) if (x + z) % 2 == odd]); p.move(549.0 - C, BOSS, 0, 0); p.camp(548.5 - C, [(ALL, clear([(rect(10, 10), -15 + 10 * x, -20 + 10 * z, 180) for x in range(4) for z in range(4) if (x + z) % 2 == odd], land, 18, True, 1.2))])
    genesis(p, 559.9 - C); p.mark(566 - C, "Genesis of Flame (enrage)"); p.enrage(573.1 - C, 31050, 5.0)
