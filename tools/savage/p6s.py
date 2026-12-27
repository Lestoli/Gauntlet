"""Abyssos: The Sixth Circle (Savage). Hegemone."""
from lib import *

FIGHT = Fight("p6s", "P6S - Hegemone", 1084, 0x3A37, "Hegemone", 644.0, square=True, auto=31256, start=(0, 0))
FIGHT.bane = {30842: [3319], 30845: [3319], 30843: [3320], 30846: [3320]}      # what each has less resistance to
SQ = [0x0, 0x1, 0x2, 0x3, 0x5, 0x6, 0x9, 0xA, 0xC, 0xD, 0xE, 0xF, 0x8, 0xB, 0x4, 0x7]          # the floor's own numbers for the sixteen squares, from 1


def mid(c): return (-15 + 10 * (c & 3), -15 + 10 * (c >> 2))
def reach(c, plus):
    x, z = c & 3, c >> 2
    return {b for b in range(16) if ((b & 3) == x or (b >> 2) == z if plus else abs((b & 3) - x) == abs((b >> 2) - z))}
def dark4(p, t): p.raid(t, 30816, 5.0, 360, "Hemitheos's Dark IV")


def synergy(p, t):
    """A blast on each tank, or one wedge at the first."""
    if p.coin(): p.cast(t - 0.7, 30855, 6.3); p.icon(t - 6.5, TANKS, 344); p.spread(t, 30856, ["T1"], 5.0, name="Synergy", base=950); p.spread(t, 30857, ["T2"], 5.0, name="Synergy", base=950); p.go(t, {"T1": (-8, -6), "T2": (8, -6)}); p.camp(t, [(HEALS + DPS, (0, 7))])
    else: p.buster(t, 30858, 7.0, 950, "Chelic Synergy", shape=cone(60, 60), voke=True); p.go(t, {"T1": (0, -6), "T2": (-6.5, -0.5)}); p.camp(t, [(HEALS + DPS, (1.5, 6))])


def poly(p, t0, t, swap=False, extra=(), want=1, near=(0, 0), tries=300):
    """Squares marked with a plus or a cross, and what each takes with it; tied ones trade marks first. Returns the squares left."""
    for _ in range(tries):
        n = 4 if swap else p.one([2, 3]); at_ = p.mix(range(16))[:n]; kind = [p.coin() for _ in at_]; end = list(kind); pairs = []
        if swap:
            kind[1] = not kind[0]; kind[3] = not kind[2]; end = [kind[1], kind[0], kind[3], kind[2]]; pairs = [(0, 1), (2, 3)]
        hot = set().union(*(reach(c, k) for c, k in zip(at_, end))); cold = [c for c in range(16) if c not in hot]
        good = [c for c in cold if not any(inside(*h, *mid(c), 1.5) for h in extra)]
        if len(good) >= want: break
    p.cast(t0, 30824 if swap else 30822, 4.0)
    for c, k in zip(at_, kind): i = SQ.index(c) + 1; p.map(t0 + 0.8, i, 0x00020001 if k else 0x00400020); p.map(t + 0.3, i, 0x00080004)
    if swap:
        for j, (a, b) in enumerate(pairs):
            for e, c in ((0, a), (1, b)): p.enemy(t0 + 1.0, f"PS{int(t)}{j}{e}", 0x3AD9, "", *mid(at_[c]), until=t + 0.2)
            p.tether(t0 + 1.5, f"0.0:PS{int(t)}{j}0", f"0.0:PS{int(t)}{j}1", 207, t - t0 - 2.5)
    for c in hot: x, z = mid(c); p.aoe(t, 30823, rect(10, 10), x, z - 5, 180, s=1.0, name="Polyominous Dark IV", base=330)
    return sorted(good or cold or [0], key=lambda c: math.dist(mid(c), near)), hot


def cleaver(p, t, second):
    a = p.r.randrange(0, 60, 15); p.say_cast(t - 0.3, 30825, 4.0); hz = []
    for i in range(6): p.aoe(t, 30826, cone(30, 30), 0, 0, a + 60 * i, s=4.0, name="Exocleaver", base=300); p.aoe(second, 30827, cone(30, 30), 0, 0, a + 30 + 60 * i, name="Exocleaver", base=300)
    return a


def choros(p, t, front=None):
    """Before and behind, then to the sides; or the sides first."""
    f = p.one(CARD); front = p.coin() if front is None else front; p.move(t - 6.0, BOSS, 0, 0, f); p.cast(t - 0.5, 30849 if front else 30851, 4.5, f=f); a = f if front else f + 90
    for h in (0, 180): p.aoe(t, 30853 if front else 30854, cone(40, 90), 0, 0, a + h, s=5.0, name="Choros Ixou", base=330); p.aoe(t + 3.1, 31212 if front else 31211, cone(40, 90), 0, 0, a + 90 + h, name="Choros Ixou", base=330)
    p.show(t + 2.6, 30852 if front else 30850); return a


def agonies(p, t, a=None, trade=True):
    """One to share, two to run with, one that is only safe up close. Tied pairs trade marks as they go off."""
    a = a if a is not None else p.r.randrange(0, 180, 90)
    m = p.mix(DPS), p.mix(SUP); h = p.one(HEALS); far = [m[0][0], next(s for s in m[1] if s != h)]; ring = m[0][1]
    p.say_cast(t - 7.9, 30828, 4.0)
    if trade: p.tether(t - 13.5, far[0], h, 202, 13.5); p.tether(t - 13.5, far[1], ring, 202, 13.5); p.icon(t - 7.5, far[0], 357); p.icon(t - 7.5, h, 359); p.icon(t - 7.5, far[1], 362); p.icon(t - 7.5, ring, 360)
    side = [s for s in ALL if s not in far]
    p.stack(t, 30830, h, side, 6.0, name="Unholy Darkness", base=960); p.spread(t, 30833, far, 15.0, name="Darkburst", base=200)
    p.aoe(t, 30837, donut(6, 15), name="Dark Perimeter", base=250, by=p.helper(t - 0.4, t + 0.1, 0, 0, on=ring))
    p.camp(t, [(side, at(a + 90, 9.0))], exact=True); p.go(t, {far[0]: at(a + 270 + 26, 20.5), far[1]: at(a + 270 - 26, 20.5)}); return side, far


def domes(p, t0, t, spot=None):
    p.say_cast(t0, 30859, 4.0)
    for s in ALL: k = f"DM{int(t)}{s}"; p.drop(t - 4.2, k, s); p.aoe(t, 30860, circle(5), s=4.0, name="Dark Dome", mark=k, base=160)


def spread_in(p, t, aid, name, cells, r=6.0, icon=101, s=8.0, base=170):
    spots = [(mid(c)[0] + u, mid(c)[1] + v) for c in cells for u, v in ((-3.5, -3.5), (3.5, 3.5), (3.5, -3.5), (-3.5, 3.5))]; take = []
    for q in spots:
        if all(math.dist(q, o) > r for o in take): take.append(q)
    p.spread(t, aid, ALL, r, name=name, s=s, icon=icon, base=base); return take


def pull(p):
    r = p.r
    dark4(p, 14.2); synergy(p, 28.7); p.move(36.0, BOSS, 0, 0)
    p.mark(38, "Aetheric Polyominoid"); a = cleaver(p, 54.7, 57.2)
    hz = [(cone(30, 30), 0, 0, a + 60 * i) for i in range(6)]; safe, hot = poly(p, 42.0, 54.6, near=(-5, 0), want=2)
    grid = [(x, z) for x in range(-19, 20) for z in range(-19, 20) if (int((x + 20) // 10) + 4 * int((z + 20) // 10)) not in hot and min((x + 20) % 10, 10 - (x + 20) % 10, 5) > 0.9 and min((z + 20) % 10, 10 - (z + 20) % 10, 5) > 0.9 and not any(inside(*h, x, z, 0.8) for h in hz)]
    gs = [sorted(grid, key=lambda q: math.dist(q, w))[0] for w in ((-8, 4), (8, 4))]; p.say_cast(48.6, 30865, 4.0)
    if math.dist(*gs) < 9: gs[1] = max(grid, key=lambda q: min(math.dist(q, gs[0]), 14) - 0.2 * math.hypot(*q))
    for g, q in zip((G1, G2), gs):
        d = deg(*q); k = round((d - a) / 60); w = at(a + 60 * k, max(8.0, math.hypot(*q)))
        p.camp(54.6, [(g, q)], 54.9, exact=True); p.stack(57.0, 30866, g[1], g, 6.0, name="Unholy Darkness", s=6.0); p.camp(56.9, [(g, w)], 57.4, exact=True)
    p.mark(62, "Pathogenic Cells"); order = p.mix(ALL); p.cast(71.6, 30820, 8.0); p.move(63.0, BOSS, 0, 0)
    # One after another they each turn him away from the rest.
    for i, s in enumerate(order): p.icon(63.4, s, 79 + i); t = 71.7 + 1.94 * i; p.aimed(t, 30821, cone(40, 90), [s], 0, 0, name="Pathogenic Cells", base=180, by=BOSS); p.go(t, {s: (0, -8)}, t + 0.15)
    for i, s in enumerate(order):
        if i: p.go(71.6, {s: (-9 if i % 2 else 9, 1.5)}, 71.7 + 1.94 * (i - 1) + 0.1)
        if i < 7: p.go(71.7 + 1.94 * (i + 1), {s: (9 if i % 2 else -9, 1.5)}, 85.6)
    p.mark(93, "Exchange of Agonies"); p.move(95.0, BOSS, 0, 0); p.say_cast(97.7, 30797, 3.0); b = choros(p, 111.6); side, far = agonies(p, 112.3, b)
    p.camp(111.5, [(side, at(b + 90, 9.0))], 112.8, exact=True); p.camp(114.6, [(side, at(b + 142, 11.0)), (far[:1], at(b + 325, 20.5)), (far[1:], at(b + 215, 20.5))])
    synergy(p, 129.2); dark4(p, 141.4)
    p.mark(148, "Transmission"); p.move(149.0, BOSS, 0, 0); p.cast(153.2, 30817, 5.0); m = p.mix(ALL); snake, wing = m[:4], m[4:]
    for s in snake: p.status(153.8, s, 3400, 14.2); p.tether(153.6, s, BOSS, 208, 2.5)
    for s in wing: p.status(153.8, s, 3315, 14.2); p.tether(153.6, s, BOSS, 209, 2.5)
    b = choros(p, 166.1); ring = {s: b + (90 if s in G1 else 270) + 17 * ((G1 if s in G1 else G2).index(s) - 1.5) for s in ALL}
    p.go(166.0, {s: at(d, 14.0) for s, d in ring.items()}, 168.3)
    for s in ALL: h = p.helper(167.6, 168.0, 0, 0, on=s); p.F.info(31214, "Reek Havoc", 220, cone(60, 30)); p.F.info(31215, "Chelic Claw", 220, cone(60, 30)); p.E(168.0, "act", a=h, id=31214 if s in snake else 31215, x=0, z=0, f=float(ring[s] % 360), own=s)
    p.camp(169.1, [(G1, at(b + 90 + 60, 10.0)), (G2, at(b + 270 + 60, 10.0))])
    p.mark(176, "Polyominoid Sigma"); p.say_cast(179.0, 30797, 3.0); safe, _ = poly(p, 185.7, 200.1, True); domes(p, 195.3, 200.3); c = mid(safe[0]); p.camp(196.0, [(ALL, (c[0] * 0.4, c[1] * 0.4) if math.hypot(*c) > 10 else (c[0] - 8 if c[0] > 0 else c[0] + 8, c[1]))]); p.camp(200.0, [(ALL, c)], exact=True)
    p.mark(206, "Exchange of Agonies 2"); p.move(207.0, BOSS, 0, 0); p.say_cast(209.8, 30797, 3.0); a = cleaver(p, 224.4, 227.0); p.say_cast(216.5, 30828, 4.0)
    m = p.mix([("T1", "D1"), ("T2", "D2"), ("H1", "D3"), ("H2", "D4")]); [p.tether(211.0, x, y, 202, 13.0) for x, y in m]
    for i, g in enumerate((G1, G2)): d = a + 30 + 180 * i; p.stack(224.6, 31247, g[1], g, 6.0, name="Unholy Darkness", s=7.0); p.camp(224.3, [(g, at(d, 11.0))], 224.8); p.camp(226.9, [(g, at(d + 30, 11.0))])
    synergy(p, 240.0); dark4(p, 252.2)
    p.mark(258, "Polyominoid Sigma 2"); p.move(258.0, BOSS, 0, 0); p.say_cast(262.0, 30797, 3.0); p.say_cast(273.3, 30865, 4.0); [(p.stack(278.0, 30866, g[1], g, 6.0, name="Unholy Darkness", s=6.0), p.camp(278.0, [(g, (x, 0))])) for g, x in ((G1, -8), (G2, 8))]
    safe, _ = poly(p, 268.7, 282.3, True); p.camp(282.2, [(ALL, mid(safe[0]))], exact=True)
    p.mark(290, "Dark Ashes"); p.move(290.0, BOSS, 0, 0); p.say_cast(294.0, 30861, 4.0); b = choros(p, 302.0); p.spread(303.0, 30862, ALL, 6.0, name="Dark Ashes", s=8.0, icon=101)
    fan_ = [(14, -4.0), (14, 4.0), (19, -11.5), (19, 11.5)]
    for g, h in ((G1, 0), (G2, 180)): p.go(301.9, {s: turn(q, b + h) for s, q in zip(g, fan_)}, 303.2); p.go(305.0, {s: at(b + h + (38 if q[1] < 0 else 142), 12.0) for s, q in zip(g, fan_)})

    p.mark(313, "Cachexia"); p.move(313.0, BOSS, 0, 0); p.cast(317.6, 30838, 3.0); order = p.mix(ALL); snakes = [order[2 * i] for i in range(4)]; wings = [order[2 * i + 1] for i in range(4)]
    p.status(318.0, snakes, 3319, 42.0); p.status(318.0, wings, 3320, 42.0)
    for i in range(4): p.status(318.0, order[2 * i:2 * i + 2], 3321, 8.6 + 4.0 * i)
    p.cast(334.8, 30840, 6.0)
    # They go off two at a time out at the edge, then two at a time each side of him take what they can bear.
    for i in range(4): t = 326.6 + 4.02 * i; p.spread(t, 30839, order[2 * i:2 * i + 2], 8.0, name="Aetheronecrosis", base=160); p.go(t, {order[2 * i]: (-17.5, 13), order[2 * i + 1]: (17.5, 13)}, t + 0.2)
    for i in range(4):
        t = 335.8 + 4.03 * i; k = i; p.spread(t, 30842, [wings[k]], 5.0, name="Glossal Predation", base=180); p.spread(t, 30843, [snakes[k]], 5.0, name="Chelic Predation", base=180); p.go(t, {wings[k]: (-6, -4), snakes[k]: (6, -4)}, t + 0.2)
    snakes_side = p.coin(); p.cast(356.9, 30844, 6.0); d = 90 if snakes_side else 270
    p.aoe(356.9, 30845, cone(30, 180), 0, 0, d, name="Ptera Ixou", base=140, hits=wings, dd=False); p.aoe(356.9, 30846, cone(30, 180), 0, 0, d + 180, name="Ptera Ixou", base=140, hits=snakes, dd=False)
    p.camp(356.8, [(wings, at(d, 6.0)), (snakes, at(d + 180, 6.0))])
    synergy(p, 372.9); dark4(p, 384.3); p.mark(390, "Polyominoid and Dark Sphere"); p.move(391.0, BOSS, 0, 0); safe, _ = poly(p, 395.0, 408.6, want=5, tries=900); p.say_cast(401.6, 30863, 4.0)
    # Two far apart with the spheres, the rest clear of them.
    out = max(((a_, b_) for a_ in safe for b_ in safe), key=lambda q: math.dist(mid(q[0]), mid(q[1]))); two = [p.one(SUP), p.one(DPS)]; rest = [s for s in ALL if s not in two]
    ctr = max(safe, key=lambda c: min(math.dist(mid(c), (mid(o)[0] * 1.15, mid(o)[1] * 1.15)) for o in out)); p.spread(407.9, 30864, two, 10.0, name="Dark Sphere", s=6.0, icon=328, base=200)
    p.go(407.8, {s: (mid(o)[0] * 1.15, mid(o)[1] * 1.15) for s, o in zip(two, out)}); p.camp(407.8, [(rest, mid(ctr))], 408.8, exact=True)
    p.say_cast(407.7, 30859, 4.0); p.go(408.5, {s: (mid(o)[0], mid(o)[1]) for s, o in zip(two, out)}, 408.8); [(p.drop(408.8, f"DN{s}", s), p.aoe(412.6, 30860, circle(5), s=3.7, name="Dark Dome", mark=f"DN{s}", base=160)) for s in ALL]
    p.mark(420, "Exchange of Agonies 3"); p.move(421.0, BOSS, 0, 0); p.say_cast(423.4, 30797, 3.0); b = choros(p, 437.3); side, far = agonies(p, 437.8, b); p.camp(437.2, [(side, at(b + 90, 9.0))], 438.1, exact=True); p.camp(440.3, [(side, at(b + 142, 11.0)), (far[:1], at(b + 325, 20.5)), (far[1:], at(b + 215, 20.5))])
    p.mark(447, "Polyominoid Sigma 3"); p.say_cast(449.9, 30797, 3.0); b = choros(p, 468.3)
    hz = [(cone(40, 90), 0, 0, b + h) for h in (0, 180)]; safe, hot = poly(p, 456.6, 469.6, True, hz); q = mid(safe[0]); p.camp(468.2, [(ALL, q)], 469.8, exact=True)
    d = deg(*q); p.camp(471.3, [(ALL, at(min((b, b + 180), key=lambda w: abs((d - w + 180) % 360 - 180)), 9.0))])
    synergy(p, 485.7); dark4(p, 497.1); p.mark(505, "Cachexia 2"); p.move(505.0, BOSS, 0, 0); p.cast(509.7, 30838, 3.0); p.cast(517.4, 30817, 5.0); p.say_cast(525.1, 30797, 3.0); m = p.mix(ALL); snakes, wings = m[:4], m[4:]
    p.status(510.0, snakes, 3319, 38.0); p.status(510.0, wings, 3320, 38.0); p.status(518.0, m[::2], 3400, 28.4); p.status(518.0, m[1::2], 3315, 28.4)
    # Which half each may stand in, and in it a square nothing marks.
    d = p.one([90, 270])
    lo = [c for c in range(16) if (mid(c)[0] > 0) == (d == 90)]; hi = [c for c in range(16) if c not in lo]; safe, hot = both(p, 531.8, 545.3, lo, hi)
    a_ = min((c for c in lo if c not in hot), key=lambda c: abs(mid(c)[1])); b_ = min((c for c in hi if c not in hot), key=lambda c: abs(mid(c)[1])); p.cast(545.4, 30844, 6.0)
    p.aoe(545.5, 30845, cone(30, 180), 0, 0, d, name="Ptera Ixou", base=140, hits=wings, dd=False); p.aoe(545.5, 30846, cone(30, 180), 0, 0, d + 180, name="Ptera Ixou", base=140, hits=snakes, dd=False)
    for g, c in ((wings, a_), (snakes, b_)): p.stack(545.6, 30847, g[0], g, 6.0, name="Unholy Darkness", s=6.0); p.camp(545.2, [(g, mid(c))], 545.8, exact=True)
    p.mark(554, "Polyominoid and Dark Dome"); p.move(555.0, BOSS, 0, 0); safe, _ = poly(p, 558.7, 571.7); domes(p, 567.3, 572.1); c = mid(safe[0]); p.camp(567.8, [(ALL, (c[0] * 0.3, c[1] * 0.3 + (8 if c[1] < 0 else -8)))]); p.camp(571.6, [(ALL, c)], exact=True)
    b = choros(p, 592.8); hz = [(cone(40, 90), 0, 0, b + h) for h in (0, 180)]; safe, hot = poly(p, 583.7, 593.5, False, hz); q = mid(safe[0]); p.camp(592.7, [(ALL, q)], 593.7, exact=True)
    d = deg(*q); p.camp(595.8, [(ALL, at(min((b, b + 180), key=lambda w: abs((d - w + 180) % 360 - 180)), 9.0))])
    synergy(p, 609.6); dark4(p, 621.8); p.mark(630, "Hemitheos's Dark IV (enrage)"); p.enrage(640.7, 30867, 10.0)


def both(p, t0, t, lo, hi):
    """As before, but with somewhere to stand in each half."""
    for _ in range(2000):
        at_ = p.mix(range(16))[:4]; k = [p.coin(), None, p.coin(), None]; k[1], k[3] = not k[0], not k[2]; end = [k[1], k[0], k[3], k[2]]; hot = set().union(*(reach(c, e) for c, e in zip(at_, end)))
        if any(c not in hot for c in lo) and any(c not in hot for c in hi): break
    p.cast(t0, 30824, 4.0)
    for c, w in zip(at_, k): i = SQ.index(c) + 1; p.map(t0 + 0.8, i, 0x00020001 if w else 0x00400020); p.map(t + 0.3, i, 0x00080004)
    for j, (a, b) in enumerate(((0, 1), (2, 3))):
        for e, c in ((0, a), (1, b)): p.enemy(t0 + 1.0, f"PS{int(t)}{j}{e}", 0x3AD9, "", *mid(at_[c]), until=t + 0.2)
        p.tether(t0 + 1.5, f"0.0:PS{int(t)}{j}0", f"0.0:PS{int(t)}{j}1", 207, t - t0 - 2.5)
    for c in hot: x, z = mid(c); p.aoe(t, 30823, rect(10, 10), x, z - 5, 180, s=1.0, name="Polyominous Dark IV", base=330)
    return [], hot
