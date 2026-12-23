"""Anabaseios: The Twelfth Circle (Savage), second half. Pallas Athena. Forty by thirty, with her at the north of it."""
from lib import itertools
import *

HOME = {"T1": (-3, -9), "T2": (3, -9), "D1": (-5, -7), "D2": (5, -7), "H1": (-5, 5), "H2": (5, 5), "D3": (-9, 3), "D4": (9, 3)}
FIGHT = Fight("p12s2", "P12S Part 2 - Pallas Athena", 1154, 0x3F35, "Pallas Athena", 528.0, center=(100.0, 95.0), square=True, auto=34424, start=(0, -22), homes=HOME)
C0 = (0.0, -5.0)          # the middle of what is left when she comes down to their size
ADD = 0x3F36


def ultima(p, t, small=False): p.raid(t, 34550 if small else 34434, 5.0, 370, "Ultima")


def grasp(p, t):
    """Half the room at whichever tank, twice; the party in the other."""
    p.cast(t, 33562, 5.0); p.icon(t - 5, "T1", 468); s = p.one([-1, 1])
    for w, tk in ((t + 0.3, "T1"), (t + 3.4, "T2")): p.aoe(w, 33564 if s < 0 else 33565, rect(30, 20), 10 * s, -15, 180, name="Palladian Grasp", base=900, hits=[tk], dd=False)
    p.go(t, {"T1": (9 * s, -4), "T2": (-6 * s, -4)}, t + 0.5); p.go(t + 3.3, {"T2": (9 * s, -4), "T1": (-6 * s, -4)}, t + 3.6); p.camp(t, [(HEALS + DPS, (-7 * s, 4))], t + 3.7)


def helm(p, t):
    p.cast(t, 33559, 5.0)
    for i in range(4): p.buster(t + 1.12 * i, 33560, 0, 140, "Crush Helm", icon=None)
    p.buster(t + 5.4, 33561, 0, 1000, "Crush Helm", icon=None)


def small(p, t, until):
    """She steps down among them, and all but a circle of seven goes."""
    p.raid(t, 33574, 7.0, 350, "Gaiaochos"); p.move(t - 6.0, BOSS, 0, -22); p.move(t + 0.5, BOSS, *C0, 180, speed=60); p.zone(t + 0.4, f"small{int(t)}", "donut", *C0, 60.0, 7.0, d=until - t - 0.4, why="fell away"); p.camp(t - 0.2, [(ALL, C0)], t + 1.0)


def geo(p, t):
    """Lines down it, lines across it, or a ring."""
    k = p.r.randrange(3); p.cast(t, (33577, 33579, 33578)[k], 7.0)
    if k == 0: [p.aoe(t + 0.6, 33580, rect(20, 4), x, -17, 180, name="Geocentrism", base=280) for x in (-5, 0, 5)]
    elif k == 1: [p.aoe(t + 0.6, 33580, rect(20, 4), -7, z, 90, name="Geocentrism", base=280) for z in (-10, -5, 0)]
    else: p.aoe(t + 0.6, 33620, circle(2), *C0, name="Geocentrism", base=280); p.aoe(t + 0.6, 33581, donut(3, 7), *C0, name="Geocentrism", base=280)
    if k == 2: return [(C0[0] + at(45 * i, 2.5)[0], C0[1] + at(45 * i, 2.5)[1]) for i in range(8)]
    line_ = [(u, v) for u in (-2.5, 2.5) for v in (-5.1, -1.7, 1.7, 5.1)]
    return [(u, C0[1] + v) if k == 0 else (v, C0[1] + u) for u, v in line_]


def adds(p, t, three=True):
    """Of a darkness on the edge, straight through the middle: between where they point."""
    a = p.r.randrange(0, 60, 15); n = 3 if three else 1
    for i in range(n): x, z = at(a + 60 * i, 9.0); q = (C0[0] + x, C0[1] + z); e = p.enemy(t - 9.0, f"HM{int(t)}{i}", ADD, "Hemitheos", *q, a + 60 * i + 180, until=t + 0.8); p.aoe(t, 33584, rect(20, 5), *q, a + 60 * i + 180, s=7.0, name="Ultima Ray", base=300, by=e)
    b = a + 30 if three else a + 90; return [(C0[0] + at(b + k, 6.4)[0], C0[1] + at(b + k, 6.4)[1]) for k in ((0, 60, 120, 180, 240, 300) if three else (0, 180))]


def concepts(p, t, implode, ray, flip=False):
    """Shapes in a grid, four across and three down; each stands by theirs and takes its line, then into what is left between."""
    p.raid(t, 33585, 7.0, 350, "The Classical Concepts"); g = [(x, z) for z in (-8, 0, 8) for x in (-12, -4, 4, 12)]; kinds = p.mix([0x3F37] * 4 + [0x3F38] * 4 + [0x3F39] * 4)
    spots = [(-8, -4), (0, -4), (8, -4), (-8, 4), (0, 4), (8, 4), (-16, 4), (16, 4)]; m = p.mix(list(zip(p.mix(SUP), p.mix(DPS)))); order = [s for pr in m for s in pr]
    for i, (q, k) in enumerate(zip(g, kinds)): e = p.enemy(t + 1.0, f"CC{int(t)}{i}", k, "Concept", *q, 180, until=implode + 0.6); p.cast(implode - 0.1, 33587, 3.0, by=e)
    for i, (a, b) in enumerate(m): p.tether(t + 2.0, a, b, 129, 13.0); p.icon(t + 2.0, a, 367 + i); p.icon(t + 2.0, b, 367 + i)
    sit = dict(zip(order, [spots[i] for i in (0, 3, 1, 4, 2, 5, 6, 7)])); hold = t + 15.6 if not flip else t + 14.0; p.go(t + 11.0, sit, hold if flip else implode + 0.2)
    for s in order: q = min(g, key=lambda q: math.dist(q, sit[s])); p.tether(t + 9.0, f"0.0:CC{int(t)}{g.index(q)}", s, 1, 7.0)
    p.raid(hold, 33588, 0, 180, "Aspect Effect")
    if flip: p.cast(t + 17.1, 33590, 10.0); [p.move(t + 18.0, f"0.0:CC{int(t)}{i}", -q[0], -q[1], speed=10) for i, q in enumerate(g)]
    for q in g: p.aoe(implode, 33587, circle(4), *q, name="Implode", base=300)
    p.say_cast(ray - 0.3, 33571, 2.0); w, e_ = ["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"]
    p.F.info(33572, "Palladian Ray", 170, cone(100, 26), AimFirst=True)
    at_ray = {}
    for gg, x, fan_ in ((w, -8, (190, 218, 246, 162)), (e_, 8, (170, 142, 114, 198))):
        for s, f in zip(gg, fan_): p.E(ray, "act", a=p.helper(ray - 0.4, ray + 0.2, x, -3), id=33572, x=0, z=0, f=float(f), on=s, hits=[s]); u, v = at(f, 7.0 if f not in (246, 114) else 8.0); p.go(ray - 0.05, {s: (x + u, -3 + v)}, ray + 0.2); at_ray[s] = (x + u, -3 + v)
    if flip:
        # The shapes have crossed over, so any gap will do: each to the ones on their own side, the shortest way round.
        for gg, gaps in ((w, [(-8, -4), (-8, 4), (-16, 4), (0, -4)]), (e_, [(8, -4), (8, 4), (16, 4), (0, 4)])):
            p.go(implode - 0.1, dict(zip(gg, min(itertools.permutations(gaps), key=lambda o: max(math.dist(at_ray[s], q) for s, q in zip(gg, o))))))


def ekpyrosis(p, cast, t, t2):
    """From one end, so to the other; sparks walk in from the sides; then apart."""
    p.cast(cast, 33566, 4.0); s = p.one([-1, 1]); p.aoe(t, 34435, circle(24), 18 * s, 0, s=7.0, name="Ekpyrosis", base=350); rows = p.mix([-12, 0, 12])[:2]; safe = next(z for z in (-12, 0, 12) if z not in rows)
    for z in rows:
        for n in range(4): p.aoe(cast + 7.2 + 2.1 * n, 33567 if n == 0 else 33568, circle(6), -s * (18 - 8 * n), z, s=6.0 if n == 0 else 0.0, name="Ekpyrosis", base=260)
    p.camp(t - 0.1, [(ALL, (-15 * s, safe * 0.98))]); p.spread(t2, 33570, ALL, 6.0, name="Ekpyrosis"); p.go(t2, dict(zip(ALL, [(-s * x, z) for x, z in (((19, -6.4), (12.4, -6.4), (5.8, -6.4), (19, 0), (12.4, 0), (5.8, 6.4), (19, 6.4), (12.4, 6.4)) if safe == 0 else [(x, safe - (1 if safe > 0 else -1) * d) for x, d in ((19, -1.6), (12.4, -1.6), (5.8, -1.6), (19, 5.2), (12.4, 5.2), (5.8, 5.2), (19, 12), (12.4, 12))])])), exact=True)


def pull(p):
    p.zone(0.05, "room", "outrect", 0, 0, 20.0, 15.0, why="fell off the edge")
    ultima(p, 12.1); grasp(p, 24.2); p.mark(33, "Gaiaochos"); small(p, 40.8, 95.0); p.say_cast(51.9, 33583, 3.0); six = adds(p, 63.8); p.go(63.7, {s: (six[i // 2][0] * (1 - 0.03 * (i % 2)), six[i // 2][1]) for i, s in enumerate(ALL)}, exact=True)
    prs = [(ALL[i], ALL[i + 1]) for i in range(0, 8, 2)]; [p.tether(59.0, a, b, 9, 6.1) for a, b in prs]; p.show(65.1, 34182); p.say_cast(74.1, 33575, 3.0)
    q8 = geo(p, 84.2); p.icon(80.0, ALL, 22); p.spread(85.2, 33582, ALL, 1.0, name="Divine Excoriation", base=170); p.go(84.6, dict(zip(ALL, q8)), 85.4, exact=True); ultima(p, 94.4, True); p.move(95.5, BOSS, 0, -22)
    p.mark(102, "The Classical Concepts"); concepts(p, 108.6, 130.0, 133.4); ultima(p, 143.8); helm(p, 153.8)

    p.mark(166, "Caloric Theory"); fire = p.mix([("T1", "D1"), ("T2", "D2"), ("H1", "D3"), ("H2", "D4")]); p.raid(173.2, 33592, 8.0, 300, "Caloric Theory"); p.icon(165.5, [fire[0][0], fire[1][0]], 303)
    q4 = [(-9, -4), (9, -4), (-9, 9), (9, 9)]
    for i in (0, 1): p.stack(173.4, 33597, fire[i][0], [*fire[i]], 4.0, name="Caloric Theory", base=380); p.camp(173.3, [(fire[i], q4[i]), (fire[i + 2], q4[i + 2])])
    # Each step taken adds to the heat, so nobody goes far: fire is shared by those beside it, and wind kept apart.
    hot = [x for pr in fire[:2] for x in pr]; air = [x for pr in fire[2:] for x in pr]; p.status(174.0, ALL, 3589, 24.0, par=1); p.status(174.0, hot, 3590, 11.5); p.status(174.0, air, 3591, 22.8)
    for g, q in (((hot[0], hot[1], air[0], air[1]), (-9, 3)), ((hot[2], hot[3], air[2], air[3]), (9, 3))): p.stack(185.9, 33594, g[0], g, 4.0, name="Pyre Pulse"); p.camp(185.8, [(g, q)], 186.1)
    p.stack(197.3, 33594, hot[0], hot[:2], 4.0, name="Pyre Pulse", base=380); p.stack(197.3, 33594, hot[2], hot[2:], 4.0, name="Pyre Pulse", base=380); p.spread(197.3, 33595, air, 7.0, name="Dynamic Atmosphere", base=170); p.camp(197.2, [(hot[:2], (-6, -3)), (hot[2:], (6, -3))]); p.go(197.2, dict(zip(air, [(-15.5, 3), (-6, 11), (15.5, 3), (6, 11)])))
    p.mark(203, "Ekpyrosis"); ekpyrosis(p, 207.6, 215.4, 218.5); ultima(p, 226.8)

    p.mark(235, "Pangenesis"); p.raid(241.0, 33599, 7.0, 330, "Pangenesis"); p.say_cast(246.0, 33602, 4.0); W, E_ = p.mix(["T1", "H1", "D1", "D3"]), p.mix(["T2", "H2", "D2", "D4"]); lt = p.coin()
    p.status(241.6, [W[2], W[3], E_[2], E_[3]], 3593, 30.0, par=1); p.status(241.6, [W[0], E_[0]], 3576 if lt else 3577, 14.0)
    for n, t in enumerate((254.9, 260.0, 265.0)):
        for g, x in ((W, -12), (E_, 12)):
            duo = [(g[:2], (x, 0))] if n == 0 else [((g[0], g[2]), (x, -7)), ((g[1], g[3]), (x, 7))] if n == 1 else [((g[1], g[2]), (x, -7)), ((g[0], g[3]), (x, 7))]
            for k, (two, q) in enumerate(duo): col = (lt + n + k) % 2; e = p.enemy(t - 5.5, f"PG{n}{k}{x}", ADD, "Hemitheos", *q, until=t + 0.6); p.tower(t, 33603 + col, *q, 3.0, two, s=5.0, name="Umbral Advent" if col == 0 else "Astral Advent", base=150); p.camp(t - 0.1, [(two, q)], t + 0.2); p.status(t + 0.2, two, 3576 + (1 - col), 6.0)
            if n == 0: p.camp(t - 0.1, [(g[2:], (x, 9))])
    for i, s in enumerate(TANKS): e = p.enemy(266.5, f"FF{i}", 0x3F3A, "Forbidden Factor", -10 + 20 * i, 0, until=278.0); p.tether(268.0, e, s, 84, 9.4)
    p.spread(277.4, 33607, TANKS, 18.0, name="Factor In", base=900); p.go(277.3, {"T1": (-19, 14), "T2": (19, 14)}); p.camp(277.3, [(HEALS + DPS, (0, -12))]); grasp(p, 281.6)
    p.mark(290, "The Classical Concepts 2"); concepts(p, 296.8, 325.2, 322.1, True); ultima(p, 333.1); helm(p, 343.0)

    p.mark(355, "Caloric Theory 2"); p.raid(362.5, 33592, 8.0, 300, "Caloric Theory"); a, b = p.one(SUP), p.one(DPS); p.icon(354.7, a, 469); p.icon(354.7, b, 470); p.spread(362.7, 33598, [a], 7.0, name="Caloric Theory", base=190); p.spread(362.7, 34706, [b], 7.0, name="Caloric Theory", base=190)
    rest = [s for s in ALL if s not in (a, b)]; p.go(362.6, {a: (-13, 4), b: (13, 4)}); p.camp(362.6, [(rest, (0, 0))]); p.status(363.0, b, 3592, 6.0, par=8); p.status(363.0, [s for s in ALL if s != b], 3591, 27.2)
    # The hot one goes from hand to hand along the room, a blast behind it each time.
    hand = [b] + [s for s in p.mix(ALL) if s != b]; trail = [(-13 + 26 * k / 7, 7 if k % 2 else -4) for k in range(8)]
    for n, s in enumerate(hand):
        t = 369.3 + 3.0 * n; k = f"EE{n}"; p.drop(t - 3.05, k, s); p.aoe(t, 33596, circle(7), s=3.0, name="Entropic Excess", mark=k, base=250); p.go(t - 3.1, {s: trail[n]}); p.status(t - 3.0, s, 3592, 3.0, par=8 - n)
    p.spread(390.3, 33595, ALL, 7.0, name="Dynamic Atmosphere", base=160); # Whoever had it last is at the east end still.
    last = [hand[7]] + [s for s in ALL if s != hand[7]]; p.go(390.2, dict(zip(last, [(19.2, 2.6)] + [(-4, -12), (4, -12), (-12, -4), (12, -4), (-19, 8), (-6, 10), (6, 10)]))); ekpyrosis(p, 392.6, 400.4, 403.5); ultima(p, 411.7)

    p.mark(420, "Gaiaochos 2"); small(p, 425.9, 495.0); p.say_cast(437.0, 33583, 3.0); p.say_cast(443.1, 33575, 3.0); prs = [(ALL[i], ALL[i + 1]) for i in range(0, 8, 2)]; [p.tether(448.1, a, b, 9, 5.9) for a, b in prs]
    q8 = geo(p, 453.2); p.go(453.6, dict(zip(ALL, q8)), 454.0, exact=True); two = adds(p, 456.6, False); p.camp(456.5, [(G1, two[0]), (G2, two[1])], 456.75); p.spread(457.7, 33582, ALL, 1.0, name="Divine Excoriation", base=170); p.go(457.55, {s: tuple(C0[j] + ((two[k][j] - C0[j]) * (5.9 if i > 1 else 3.7) + (two[k][1 - j] - C0[1 - j]) * (1 if j else -1) * (1.4 if i % 2 else -1.4)) / 6.4 for j in (0, 1)) for k, g in enumerate((G1, G2)) for i, s in enumerate(g)}, 458.0, exact=True)
    p.show(454.0, 34182); p.say_cast(465.2, 33583, 3.0)
    for t in (476.2, 490.1):
        # Each through a pair, and only the front one feels it.
        for i in (0, 1): x = -3.6 + 7.2 * i; e = p.enemy(t - 9.0, f"UB{int(t)}{i}", ADD, "Hemitheos", x, C0[1] - 9.0, 180, until=t + 0.8); g = (G1, G2)[i]; p.tether(t - 8.0, e, g[2], 84, 8.0); p.stack(t, 33608, g[0], g, shape=rect(20, 6), name="Ultima Blow", base=1100, by=e); p.go(t - 0.1, {s: (x, C0[1] - 3.6 + 1.8 * k) for k, s in enumerate(g)}, t + 0.2)
        ultima(p, t + 4.3, True)
    p.move(495.6, BOSS, 0, -22); p.mark(505, "Ignorabimus (enrage)"); p.enrage(523.4, 33609, 15.0)
