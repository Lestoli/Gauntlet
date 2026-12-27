"""AAC Light-heavyweight M2 (Savage): Honey B. Lovely."""
import math
from lib import *

FIGHT = Fight("m2s", "M2S - Honey B. Lovely", 1228, 0x422D, "Honey B. Lovely", 610.0, auto=37320, start=(0, 0))
FIGHT.contacts = [dict(A=3932, B=3933, Same=True, Action=37291)]                                # Rotten Heart: the two of a pair, touching
FIGHT.fatal = {3932: dict(Why="Beeloved Venom ran out"), 3933: dict(Why="Beeloved Venom ran out")}
HEART = [3922, 3923, 3924, 3925, 3926]
OUT, IN, CROSS, FAN = circle(7), donut(7, 30), cross(30, 14), cone(30, 45)


def venom(p, t, spread, love=False, along=None):
    """The stored one: everyone apart, or in pairs. along: which way the line went, whose clouds are to be stood clear of."""
    if along is not None:
        rows = [(-10.2, -16), (-10.2, -5.3), (-10.2, 5.3), (-10.2, 16), (10.2, -16), (10.2, -5.3), (10.2, 5.3), (10.2, 16)]
        if spread: p.go(t, {s: turn(q, along) for s, q in zip(ALL, rows)})
        else: p.camp(t, [((RING[i], RING[i + 4]), turn((x, z), along)) for i, (x, z) in enumerate(((-11, -8), (11, -8), (11, 8), (-11, 8)))])
    if spread:
        p.spread(t, 39694 if love else 37257, ALL, 6.0, name="Spread Love" if love else "Splash of Venom")
        if along is None: p.clock(t, 14.0)
    else:
        for pr in PAIRS: p.stack(t, 39695 if love else 37258, pr[0], pr, 6.0, name="Drop of Love" if love else "Drop of Venom")
        if along is None: p.camp(t, [((RING[i], RING[i + 4]), at(INTER[i], 12.0)) for i in range(4)])


def beam(p, t, line_first, beat=False, clouds=True):
    """A line through the middle, or everywhere but the middle; what it leaves bursts as the stored one lands."""
    cast, hit = ((39692, 39696) if line_first else (39693, 39697)) if beat else ((37254, 39625) if line_first else (37255, 39626))
    f = p.one([0.0, 90.0])
    p.cast(t - 0.8, cast, 5.5, f=f)
    if line_first: p.aoe(t, hit, line(60, 14), 0, 0, f, s=6.2, name="Honey Beeline")
    else: p.aoe(t, hit, donut(6, 30), 0, 0, 0, s=6.2, name="Tempting Twist")
    if clouds:
        for i in range(3 if line_first else 1):
            x, z = turn((0, -14 + 14 * i), f) if line_first else (0, 0)
            p.enemy(t - 0.1, f"PC{int(t)}{i}", 0x422F if beat else 0x4231, "Sweetheart" if beat else "Poison Cloud", x, z, until=t + 5.6)
            p.aoe(t + 4.3, 39691 if beat else 37256, circle(8), x, z, s=3.3, name="Splinter", base=240)
    return f if line_first else None


def combo(p, t, centre):
    """In, cross, out with cones between - or the other way about. t: the first."""
    p.cast(t - 1.2, 37292 if centre else 37293, 5.0)
    first, last = (IN, 37300), (OUT, 37297)
    if not centre: first, last = last, first
    a = 0 if centre else 45
    p.aoe(t, first[1], first[0], name="Laceration")
    for d in CARD: p.aoe(t, 37299, FAN, 0, 0, a + d, name="Laceration")
    p.aoe(t + 3.0, 37298, CROSS, name="Laceration")
    p.aoe(t + 6.3, last[1], last[0], name="Laceration")
    for d in CARD: p.aoe(t + 6.3, 37299, FAN, 0, 0, a + 45 + d, name="Laceration")
    b = p.one(INTER)
    p.camp(t, [(ALL, at(b + (0 if centre else -45), 4.8 if centre else 9.5))], exact=True)
    p.camp(t + 3.0, [(ALL, at(b, 11.5))], exact=True)
    p.camp(t + 6.3, [(ALL, at(b - (45 if centre else 0), 9.5 if centre else 4.8))], exact=True)


def hearts(p, t, d):
    p.status(t, ALL, HEART[0], d, 0x2DA)


def tower(p, t, seat, x, z):
    p.tower(t, 37283, x, z, 4.0, [seat], s=8.0, base=90, name="Fracture", fail=120)


def buster(p, t, cleaves):
    if cleaves:
        p.cast(t - 1.2, 37275, 4.0)
        p.icon(t - 5.0, TANKS, 471)
        p.aimed(t, 37277, cone(50, 90), TANKS, name="Stinging Slash", base=950)
        p.go(t, {"T1": (-7, -4), "T2": (7, -4)}); p.camp(t, [(HEALS + DPS, (0, 9))])
    else:
        p.cast(t - 1.2, 37276, 4.0)
        p.tanks_shared(t, 37278, 0, 1900, "Killer Sting")


def pull(p):
    r = p.r
    p.raid(10.6, 37251, 5.0, 340, "Call Me Honey")
    p.mark(12, "Venom and beeline")
    spread, ln = p.coin(), p.coin()
    p.say_cast(17.7, 37252 if spread else 37253, 5.0)
    along = beam(p, 29.6, ln); venom(p, 34.0, spread, along=along)
    p.say_cast(40.0, 37253 if spread else 37252, 5.0)
    along = beam(p, 48.4, not ln); venom(p, 53.0, not spread, along=along)
    slash = p.coin()
    buster(p, 61.2, slash)

    p.mark(70, "1st Beat")
    p.cast(73.2, 39972, 2.0); p.show(73.2, 39972)
    p.raid(79.5, 39551, 0, 330, "Honey B. Live")
    hearts(p, 79.8, 107)
    combo(p, 88.6, p.coin())
    p.say_cast(103.0, 37279, 4.0)
    order = p.mix(ALL) + p.mix(ALL)
    for n in range(6):
        t = 113.2 + 4 * n
        a = r.randrange(0, 360, 45)
        for k in range(2):
            seat = order[2 * n + k]
            tower(p, t, seat, *at(a + 180 * k, 13.0))
            p.go(t, {seat: at(a + 180 * k, 13.0)}, t + 0.3)
            count = order[:2 * n + k + 1].count(seat)
            p.status(t + 0.3, seat, HEART[count], 187 - t, 0x2DA + count)
    p.cast(136.3, 39805, 3.0); p.aoe(137.3, 39806, circle(10), s=4.0, name="Loveseeker")
    p.say_cast(150.4, 37279, 4.0)
    for g, x in ((G1, -9), (G2, 9)):
        p.stack(158.5, 37280, g[1], g, 6.0, name="Heartsick", icon=517, icon_at=151.5)
        p.camp(158.5, [(g, (x, 0))])
    combo(p, 169.8, p.coin())
    p.raid(187.2, 37263, 5.0, 330, "Honey B. Finale")
    buster(p, 202.4, not slash)

    p.mark(205, "Alarm Pheromones 1")
    p.say_cast(209.6, 37245, 3.0)
    # Bees dive across one after another.
    for _ in range(40):
        hz = []
        for n in range(14):
            a = r.randrange(0, 360, 15); q = at(a, 22.0); aim = at(r.randrange(360), r.uniform(0, 8))
            hz.append((220.2 + n * 1.3, rect(50, 8), q[0], q[1], deg(aim[0] - q[0], aim[1] - q[1])))
        path = route(p, hz, (0.0, 0.0), 214.0)
        if path: break
    for n, (t, sh, x, z, f) in enumerate(hz):
        b = p.enemy(t - 8.0, f"BEE{n}", 0x422E, "Groupbee", x, z, f, until=t + 1.2)
        p.cast(t - 0.7, 37272, 6.3, by=b, f=f)
        p.aoe(t, 39629, sh, x, z, f, s=7.0, name="Blinding Love", base=230)
    follow(p, path or [])

    p.mark(243, "2nd Beat")
    p.cast(247.6, 39973, 2.0); p.show(247.6, 39973)
    p.raid(253.9, 39975, 0, 340, "Honey B. Live"); hearts(p, 254.2, 56)
    spread, ln = p.coin(), p.coin()
    p.say_cast(261.8, 39688 if spread else 39689, 5.0)
    p.say_cast(271.9, 37279, 4.0)
    first, other = p.role()
    for n in range(6):
        t = 276.0 + 2 * n
        for i in range(2):
            k = f"HS{n}{i}"; s = p.one(ALL)
            p.drop(t - 3.1, k, s)
            p.aoe(t, 37287, circle(6), s=3.0, name="Heart-Struck", mark=k, base=150)
    p.stack(280.0, 37280, first[0], first, 6.0, name="Heartsick", icon=517, icon_at=273.0)
    p.camp(280.0, [(first, (0, -11))])
    p.spread(286.0, 37281, first, 6.0, name="Heartsore", icon=515, icon_at=279.0)
    p.go(286.0, {s: at(CARD[i], 17.0) for i, s in enumerate(first)})
    for i, s in enumerate(other):
        tower(p, 287.0, s, *at(INTER[i], 11.0)); p.go(287.0, {s: at(INTER[i], 11.0)})
    p.status(280.3, first, HEART[1], 30, 0x2DB); p.status(286.3, first, HEART[2], 24, 0x2DC); p.status(287.3, other, HEART[1], 23, 0x2DB)
    along = beam(p, 296.8, ln, True); venom(p, 301.2, spread, True, along=along)
    p.raid(310.2, 37263, 5.0, 340, "Honey B. Finale")

    p.mark(318, "Alarm Pheromones 2")
    spread, ln = p.coin(), p.coin()
    p.say_cast(328.5, 37252 if spread else 37253, 5.0)
    p.say_cast(333.6, 37245, 3.0)
    p.cast(340.1, 37268, 4.7)
    stung = p.mix(ALL)
    side = p.one([0, 90])
    # The lanes first: the stings are taken where none of them comes just then, away from the poison already down.
    bees, lanes, laid = [], [], []
    for n in range(6):
        t = 344.0 + 4.0 * n; off = p.one([(-15, 5), (-5, 15), (-15, 15), (-5, 5)]); f = side + p.one([0, 180]); bees.append((t, off, f)); lanes += [(t, *turn((o, 22), f), f) for o in off]
    for n in range(4):
        t = 341.5 + 5.0 * n
        two = stung[2 * n:2 * n + 2]
        p.show(t, 37268 if n == 0 else 37269)
        p.icon(t - 5, two, 234)
        for i, s in enumerate(two):
            a = side + 45 + 180 * i + (n - 1.5) * 24
            p.spread(t + 1.6, 37267, [s], 6.0, name="Poison Sting", s=6.0, base=150)
            free = lambda q: not any(-0.4 < w - t - 1.6 < 1.4 and inside(rect(45, 10), x, z, f, *q, 0.8) for w, x, z, f in lanes) and all(math.dist(q, l) > 11.5 for l in laid)
            q = next((at(a + d, r) for d in (0, 10, -10, 20, -20, 30, -30, 40, -40, 55, -55, 70, -70) for r in (18.5, 14.5) if free(at(a + d, r))), at(a, 18.5)); laid.append(q); p.go(t + 1.6, {s: q})
            p.drop(t + 1.6, f"PS{n}{i}", s)
            p.zone(t + 2.6, f"ps{n}{i}", "circle", 0, 0, 5.5, d=24, kills=False, hurts=40, why="stood in the poison", mark=f"PS{n}{i}")
            p.E(t + 2.4, "obj", a=f"0.0:PS{n}{i}", id=0x1EBAA1, x=p.X(0), z=p.Z(0), at=f"mark:PS{n}{i}")
            p.E(t + 26.6, "unobj", a=f"0.0:PS{n}{i}")
    for n in range(6):
        t, off, f = bees[n]
        for i, o in enumerate(off):
            x, z = turn((o, 22), f)
            b = p.enemy(t - 6.5, f"CB{n}{i}", 0x422E, "Groupbee", x, z, f, until=t + 1.0)
            p.cast(t - 0.7, 37264, 5.3, by=b, f=f)
            p.aoe(t, 39627, rect(45, 10), x, z, f, s=6.0, name="Blinding Love", base=230)
    p.cast(367.0, 37288, 4.0)
    for g, x in ((G1, -5), (G2, 5)):
        p.stack(368.0, 37289, g[1], g, 6.0, name="Bee Sting", s=5.0, icon=161)
        p.camp(368.0, [(g, turn((x * 1.6, 0), side))])
    buster(p, 376.2, p.coin())
    along = beam(p, 389.0, ln); venom(p, 393.4, spread, along=along)

    p.mark(402, "3rd Beat")
    p.cast(406.5, 39974, 2.0); p.show(406.5, 39974)
    p.raid(412.8, 39976, 0, 340, "Honey B. Live"); hearts(p, 413.1, 72)
    early, late = p.role()
    p.status(412.9, early, 3934, 26.0); p.status(412.9, late, 3934, 46.0)
    spread, ln = p.coin(), p.coin()
    p.say_cast(419.7, 39688 if spread else 39689, 5.0)
    for t0, burst, soak in ((428.0, early, late), (447.6, late, early)):
        combo(p, t0, p.coin())
        tb, tt = (438.9, 442.2) if t0 < 430 else (458.9, 461.9)
        p.spread(tb, 37302, burst, 14.0, name="Big Burst", base=220)
        p.go(tb, {s: at(CARD[i], 19.0) for i, s in enumerate(burst)})
        p.camp(tb, [(soak, (0, 0))])
        for i, s in enumerate(soak):
            tower(p, tt, s, *at(INTER[i], 11.0)); p.go(tt, {s: at(INTER[i], 11.0)})
        p.status(tt + 0.3, soak, HEART[1], 485 - tt, 0x2DB)
    along = beam(p, 472.5, ln, True); venom(p, 476.9, spread, True, along=along)
    p.raid(484.9, 37263, 5.0, 340, "Honey B. Finale")
    buster(p, 499.2, p.coin())

    p.mark(505, "Rotten Heart")
    p.say_cast(511.3, 37290, 1.0)
    p.raid(515.0, 37330, 0, 300, "Rotten Heart")
    pairs = p.mix(list(zip(p.mix(SUP), p.mix(DPS))))
    ends = [531.5, 548.6, 565.7, 582.9]
    for n, (a, b) in enumerate(pairs):
        p.status(515.2, a, 3932, ends[n] - 517.0); p.status(515.2, b, 3933, ends[n] - 517.0)
        p.tether(515.2, a, b, 224, ends[n] - 5.5 - 515.2)
        # They touch once the raidwide before theirs has been healed.
        t = ends[n] - 6.0
        p.camp(t, [((a, b), (0, 6))], t + 0.8, exact=True); p.F.info(37291, "Big Burst", 200, circle(100.0, Centre="caster"))      # (as they touch: CONTACTS)
        rest = [s for pr in pairs[n + 1:] for s in pr]
        p.go(t, {s: at(i * 60 + 200, 12.0) for i, s in enumerate(rest)})
        p.raid(ends[n], 37251, 5.0, 330, "Call Me Honey")
    p.mark(592, "Sheer Heart Attack (enrage)")
    p.enrage(608.1, 37303, 10.0, after=37304)
