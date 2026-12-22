"""AAC Light-heavyweight M1 (Savage): Black Cat."""
from lib import *

FIGHT = Fight("m1s", "M1S - Black Cat", 1226, 0x4329, "Black Cat", 600.0, square=True, auto=39152, start=(0, 0))
SHADE = 0x432C
PROTEAN, HALF = cone(100, 45), cone(60, 180)
CARD, INTER = [0, 90, 180, 270], [45, 135, 225, 315]


def crossing(p, t, bait, again, x=0.0, z=0.0, gap=3.0, last=None, tag="q", cast=None):
    """Four cones on the nearest four, then on the nearest four again; then both sets come again where they went.
    Supports take the first on the cardinals, damage dealers the second between them."""
    k = f"{tag}{int(t)}"
    for n, seats in enumerate((SUP, DPS)):
        far = [s for s in ALL if s not in seats]
        when = t + n * gap
        p.go(when, {s: tuple(a + b for a, b in zip((x, z), at((CARD if s in SUP else INTER)[(SUP if s in SUP else DPS).index(s)], 4.0 if s in seats else 8.0))) for s in ALL}, when + 0.2)
        p.baited(when, bait, PROTEAN, ["near"] * 4, x, z, base=190, name="Quadruple Crossing", gives=[(VULN, 4.0)], keep=k + "ab"[n], stands=seats)
    for n in range(2):
        when = t + (2 + n) * gap
        for i in range(4): p.aoe(when, again, PROTEAN, x, z, s=1.6, name="Quadruple Crossing", like=f"{k}{'ab'[n]}{i}")
        p.go(when, {s: tuple(a + b for a, b in zip((x, z), at((INTER if n == 0 else CARD)[ALL.index(s) % 4], 6.0))) for s in ALL}, when + 0.2)


def paws(p, t, first, second, x=0.0, z=0.0, face=180.0, right=True, gap=3.0, s1=6.0, s2=9.0):
    """Half the room, then the other half. right: the first is the caster's right."""
    a = face + (90 if right else -90)
    p.aoe(t, first, HALF, x, z, a, s=s1, name="One-two Paw", base=320)
    p.aoe(t + gap, second, HALF, x, z, a + 180, s=s2, name="One-two Paw", base=320)


def swipe(p, t, boss=True, quad=None, cast=4.0):
    """In pairs, or in light parties."""
    quad = p.coin() if quad is None else quad
    a, b, c, d = (37981, 37982, 37983, 37984) if boss else (38015, 38016, 38017, 38018)
    return quad, (a, b) if quad else (c, d)


def swipe_hit(p, t, quad, hit):
    if quad:
        on = p.one([0, 1])
        for i, pr in enumerate(PAIRS):
            p.stack(t, hit, pr[on], pr, 4.0, name="Quadruple Swipe", s=5.0)
        p.camp(t, [(pr, at(INTER[i], 7.0)) for i, pr in enumerate(PAIRS)])
    else:
        for i, g in enumerate((G1, G2)): p.stack(t, hit, p.one([s for s in g if s in HEALS]), g, 5.0, name="Double Swipe", s=5.0)
        p.camp(t, [(G1, (-7, 0)), (G2, (7, 0))])


def tile(i): return (-15 + 10 * (i % 4), -15 + 10 * (i // 4))


def mouser(p, t):
    """The floor: every tile is struck, then all but four a second time, which breaks it."""
    p.cast(t, 37953, 10.0)
    corner = p.one([0, 2, 8, 10])                       # the four that hold: a quarter of the room
    safe = [corner, corner + 1, corner + 4, corner + 5]
    rest = [i for i in range(16) if i not in safe]
    # The party waits beside the quarter that holds until its tiles have had their one strike, then steps in.
    side = next(i for i in rest if (i + 1 in safe and i % 4 != 3) or (i - 1 in safe and i % 4 != 0))
    others = p.mix([i for i in rest if i != side])
    order = p.mix(safe) + others + [side] + p.mix(others) + [side]
    hits, seen = [], set()
    for n, i in enumerate(order):
        when = t + 1.5 + n // 3
        x, z = tile(i)
        again = i in seen; seen.add(i)
        p.aoe(when, 38054, rect(10, 10, Centre="caster"), x, z + 5, 0.0, base=380, name="Mouser")
        p.aoe(when - 10.5, 39276 if again else 37955, dict(Kind="none"), x, z + 5, 0.0, s=1.0, base=0, dd=False)
        p.map(when + 0.2, i, 0x00200010 if again else 0x00020001)
        if again: p.zone(when + 0.6, f"tile{i}", "rect", x, z, 5, 5, d=t + 17.0 - when, why="fell through a broken tile")
        if again: p.map(t + 17.0, i, 0x01000004)
        else: p.map(t + 17.2, i, 0x00800004) if i in safe else None
    sx, sz = tile(side); qx, qz = [sum(tile(i)[k] for i in safe) / 4 for k in (0, 1)]
    edge = 3.5 if qx > sx else -3.5
    p.camp(t + 1.4, [(ALL, (sx + edge, sz))], t + 2.6)
    p.camp(t + 3.6, [(ALL, (sx + edge + (3 if edge > 0 else -3), sz + (1 if qz > sz else -1)))], t + 12.0)


def elevate(p, t, on, thrown, extra=None):
    """It leaps at whoever is marked: a cross from their tile, and their tile (or the one they are thrown to) breaks."""
    cat = "0.0:COPY"
    col, row = p.one([1, 2]), p.one([1, 2])
    x, z = tile(row * 4 + col)
    p.icon(t - 7.7, on, 538)
    p.cast(t - 3.3, 37958 if thrown else 37960, 5.6, by=cat)
    p.go(t - 1.0, {on: (x, z)}, t + 0.3, exact=True)
    p.F.info(37959, "Elevate and Eviscerate", 260, SINGLE); p.F.info(37961, "Elevate and Eviscerate", 260, SINGLE)
    p.E(t - 0.9, "act", a=cat, id=37959 if thrown else 37961, x=0, z=0, f=0.0, on=on, hits=[on])
    p.aoe(t, 37962, cross(60, 10), x, z, 0.0, name="Shockwave")
    away = 1 if z < 0 else -1
    lx, lz = (x, z + 10 * away) if thrown else (x, z)
    p.aoe(t + (2.9 if thrown else 0.6), 39251 if thrown else 39252, rect(10, 10, Centre="caster"), lx, lz + 5, 0.0, name="Impact", base=240 if thrown else 0, dd=thrown)
    cx, cz = (15 if x < 0 else -15), (15 if z < 0 else -15)
    rest = [s for s in ALL if s != on]
    if extra == "line":
        s = p.one(rest)
        p.cast(t + 0.2, 38039, 5.0, on=s)
        p.stack(t + 0.5, 38040, s, rest, shape=rect(100, 5), name="Overshadow", by=BOSS, base=1100)
        p.camp(t, [(rest, (cx, cz))], t + 0.8)
    elif extra == "roles":
        p.say_cast(t + 0.2, 38041, 5.0)
        groups = [[s for s in g if s != on] for g in (TANKS, HEALS, DPS)]
        spots = [(cx, cz), (-cx if False else cx, -cz), (-cx, cz)]
        for g, sp in zip(groups, spots):
            if not g: continue
            p.stack(t + 1.0, 38042, p.one(g), g, shape=cone(100, 45), name="Splintering Nails", base=430 if len(g) > 2 else 330)
            p.camp(t, [(g, sp)], t + 1.2)
    else: p.camp(t, [(rest, (cx, cz))], t + 0.8)


def gale(p, t):
    """Thrown out from the middle, then a spread."""
    p.cast(t - 1.0, 37963, 6.0)
    p.push(t, 37964, 21.0, s=7.0, name="Grimalkin Gale")
    dirs = [45 + 90 * i + d for i in range(4) for d in (-10, 10)]
    seats = [s for pr in PAIRS for s in pr]
    p.go(t, {s: at(d, 1.6) for s, d in zip(seats, dirs)}, t + 0.2, exact=True)
    p.spread(t + 3.8, 39812, ALL, 5.0, name="Grimalkin Gale", s=5.0, icon=376)
    p.go(t + 3.7, {s: at(d, 22.0) for s, d in zip(seats, dirs)}, t + 4.0)


def pull(p):
    r = p.r
    p.mark(5, "Quadruple Crossing")
    p.cast(13.3, 37948, 5.0)
    crossing(p, 14.1, 37951, 37952)
    for t, a in ((16.3, 37949), (19.3, 37949), (22.4, 37950)): p.say_cast(t, a, 1.0)
    p.buster(32.4, 38037, 5.0, 850, "Biscuit Maker")
    p.buster(34.4, 38038, 0, 850, "Biscuit Maker", icon=None)

    p.mark(45, "Nine Lives 1")
    p.say_cast(49.4, 37985, 3.0)
    right = p.coin()
    p.cast(56.4, 37942 if right else 37945, 5.0, f=180.0)
    paws(p, 57.4, 37943 if right else 37947, 37944 if right else 37946, right=right)
    p.say_cast(64.4, 37986, 3.0)
    p.enemy(65.4, "S1", SHADE, "Soulshade", 0, 0, until=112.0)
    p.tether(65.6, "0.0:S1", BOSS, 102, 4.0)
    p.say_cast(78.7, 37985, 3.0)
    p.cast(80.7, 37988 if right else 37991, 5.0, by="0.0:S1", f=180.0)
    quad, (vis, hit) = swipe(p, 87.7)
    paws(p, 81.7, 37989 if right else 37993, 37990 if right else 37992, right=right)
    p.say_cast(86.7, vis, 4.0)
    swipe_hit(p, 87.7, quad, hit)
    p.say_cast(92.7, 37986, 3.0)
    left = p.coin()
    p.say_cast(99.7, 37975 if left else 38959, 5.0)
    lx = 10.0 if left else -10.0
    p.tether(94.9, BOSS, "0.0:S1", 12, 4.5)
    p.move(100.8, BOSS, lx, 0); p.show(100.8, 37976)
    crossing(p, 101.6, 37979, 37980, lx, 0, 2.9)
    for t, a in ((103.8, 37977), (106.8, 37977), (109.8, 37978)): p.say_cast(t, a, 1.0)
    _, (vis2, hit2) = swipe(p, 111.1, False, quad)
    p.say_cast(110.2, vis2, 4.0, by="0.0:S1")
    if quad: [p.stack(111.6, hit2, pr[p.one([0, 1])], pr, 4.0, name="Quadruple Swipe", s=5.0) for pr in PAIRS]
    else: [p.stack(111.6, hit2, g[1], g, 5.0, name="Double Swipe", s=5.0) for g in (G1, G2)]
    if quad: p.camp(111.6, [(pr, (lx + at(CARD[i], 6)[0], at(CARD[i], 6)[1])) for i, pr in enumerate(PAIRS)])
    else: p.camp(111.6, [(G1, (lx, -6)), (G2, (lx, 6))])
    p.raid(121.8, 38036, 5.0, 360, "Bloody Scratch")
    p.move(131.9, BOSS, 0, 0)

    for start, base in ((135.3, 0.0), (384.3, 249.0)):
        second = base > 0
        p.mark(start - 1, "Mouser 2" if second else "Mouser 1")
        mouser(p, 145.0 + base)
        p.say_cast(166.0 + (0.1 if not second else 0) + base, 37957, 3.0)
        p.enemy(167.0 + base, "COPY", 0x432A, "Copy Cat", 0, -8, until=(217.0 if not second else 218.6) + base)
        hits = p.one([(SUP, DPS), (DPS, SUP)])
        a, b = p.mix(hits[0])[:2], p.mix(hits[1])[:2]
        who = [a[0], b[0], a[1], b[1]]
        knock = p.one([[1, 1, 0, 0], [0, 0, 1, 1], [1, 0, 0, 1], [0, 1, 1, 0]])
        times = [179.2, 190.4, 201.6, 212.8] if not second else [428.2, 440.6, 453.1, 465.2]
        kinds = p.one([["line", "roles", "line", "roles"], ["roles", "line", "roles", "line"]])
        for n in range(4): elevate(p, times[n], who[n], bool(knock[n]), kinds[n] if second else None)
        end = 0.0 if not second else 252.6
        p.buster(223.2 + end, 38037, 5.0, 850, "Biscuit Maker")
        p.buster(225.2 + end, 38038, 0, 850, "Biscuit Maker", icon=None)
        gale(p, 236.2 + (0 if not second else 253.6))

    p.mark(251, "Nine Lives 2")
    p.say_cast(255.3, 37985, 3.0)
    # Leaping One-two Paw: it jumps to a side and cleaves from there; the clone does the same later.
    jump, first = p.coin(), p.coin()
    lx = 10.0 if jump else -10.0
    p.say_cast(262.3, {(True, True): 37965, (True, False): 37966, (False, True): 37967, (False, False): 37968}[(jump, first)], 5.0)
    p.move(263.3, BOSS, lx, 0); p.show(263.3, 37969 if first else 37972)
    paws(p, 264.1, 37970 if first else 37974, 37971 if first else 37973, lx, 0, right=first, gap=2.0, s1=0.8, s2=2.8)
    p.say_cast(271.3, 37986, 3.0)
    p.enemy(272.0, "S2", SHADE, "Soulshade", lx, 0, until=372.0)
    p.move(273.0, BOSS, 0, 0)
    p.say_cast(276.3, 37985, 3.0)
    j2 = p.coin()
    qx = 10.0 if j2 else -10.0
    p.say_cast(283.5, 37975 if j2 else 38959, 5.0)
    p.move(284.5, BOSS, qx, 0); p.show(284.5, 37976)
    crossing(p, 285.3, 37979, 37980, qx, 0, 2.95)
    p.say_cast(298.5, 37986, 3.0)
    p.enemy(299.2, "S3", SHADE, "Soulshade", qx, 0, until=372.0)
    p.move(300.5, BOSS, 0, 0)

    def cleaves(t):
        # Where the clone leaps from there, its tether says which way; two line stacks as its first cleave lands.
        px = 10.0 if p.coin() else -10.0
        p.tether(t - 13.0, "0.0:S2", BOSS, 102, 5.0)
        p.move(t - 0.9, "0.0:S2", px, 0)
        paws(p, t, 38004 if first else 38008, 38005 if first else 38007, px, 0, right=first, gap=2.0, s1=0.8, s2=2.8)
        p.cast(t - 0.8, 38019, 5.0)
        side = 1 if first else -1            # its right, facing south, is west: the party starts east of it
        sx = px + 5 * side
        for g, z in ((G1, -9.0), (G2, 9.0)):
            on = p.one([s for s in g if s in HEALS])
            p.E(t - 5.8, "act", a=p.helper(t - 6, t - 5.7, 0, 0), id=34722, x=0, z=0, f=0.0, on=on)
            p.stack(t, 38020, on, g, shape=rect(100, 6), name="Tempestuous Tear", by=BOSS, base=700)
            p.camp(t, [(g, (sx, z))], t + 0.2)
            p.camp(t + 1.9, [(g, (px - 4 * side, z))], t + 2.2)

    def proteans(t):
        p.tether(t - 13.0, "0.0:S3", BOSS, 102, 5.0)
        p.cast(t - 0.8, 38021, 7.0)
        firsts = p.role()
        px = 0.0
        p.move(t - 1.0, "0.0:S3", px, 0)
        k = f"n{int(t)}"
        near, far = SUP, DPS
        for n, seats in enumerate((near, far)):
            w = t + 2.9 * n
            p.go(w, {s: at((CARD if s in SUP else INTER)[(SUP if s in SUP else DPS).index(s)], 4.0 if s in seats else 12.0) for s in ALL}, w + 0.25)
            p.baited(w, 38013, PROTEAN, ["near"] * 4, px, 0, base=170, name="Quadruple Crossing", gives=[(VULN, 4.0)], keep=k + "ab"[n], stands=seats)
            when = t + 5.8 + 3.0 * n
            for i in range(4): p.aoe(when, 38014, PROTEAN, px, 0, s=1.6, name="Quadruple Crossing", like=f"{k}{'ab'[n]}{i}")
        p.spread(t + 0.15, 38022, far, 5.0, base=150, name="Nailchipper", s=8.0, icon=244)
        p.go(t + 5.7, {s: at(INTER[ALL.index(s) % 4], 5.0 if s in SUP else 12.0) for s in ALL}, t + 5.95)
        p.spread(t + 8.85, 38022, near, 5.0, base=150, name="Nailchipper", s=8.0, icon=244)
        p.go(t + 8.7, {s: at(CARD[ALL.index(s) % 4], 12.0 if s in SUP else 4.0) for s in ALL}, t + 9.1)
    if p.coin(): cleaves(324.4); proteans(349.5)
    else: proteans(325.4); cleaves(355.5)
    p.raid(369.7, 38036, 5.0, 360, "Bloody Scratch")
    p.move(382.0, BOSS, 0, 0)

    p.mark(507, "Raining Cats")
    order = [[a, b] for a, b in zip(p.mix(SUP), p.mix(DPS))]
    done = []
    for n, (t, a) in enumerate(((513.8, 39611), (519.8, 39612), (525.8, 39612), (531.8, 39613))):
        p.cast(t - 0.8, a, 6.0 if n == 0 else 5.0)
        two = order[n]
        for s in two: p.tether(t - 5.0, s, BOSS, 89, 5.0)
        rest = [s for s in ALL if s not in two]
        near = [s for s in rest if s in SUP][:2] + [s for s in rest if s in DPS][:1]
        far = [s for s in rest if s not in near]
        p.aimed(t, 38045, cone(100, 70), two, name="Raining Cats", base=200, gives=[(VULN, 3.0)])
        p.go(t, {two[0]: (-9, 0), two[1]: (9, 0)})
        p.camp(t, [(near, (0, -4)), (far, (0, 14))])
        p.F.ranged["38047"] = dict(From="boss", Order=["near", "far"], With=[], Shuffle=False)
        for g in (near, far): p.stack(t, 38047, g[0], g, 4.0, name="Raining Cats", base=520)

    p.mark(540, "Predaceous Pounce")
    p.say_cast(543.1, 37957, 3.0)
    p.enemy(544.0, "COPY2", 0x432A, "Copy Cat", 0, -14, until=566.5)
    for _ in range(60):
        a0, way = r.randrange(0, 360, 60), p.one([1, -1])
        pts = [at(a0 + way * d, 14.0) for d in p.one([[0, 120, 240, 60, 180, 300], [0, 180, 60, 240, 120, 300], [0, 60, 180, 240, 0, 120]])]
        t = 560.9
        hz, frm = [], (0.0, -14.0)
        for n, q in enumerate(pts):
            L = math.hypot(q[0] - frm[0], q[1] - frm[1])
            hz.append((t + n, rect(round(L, 2), 6), frm[0], frm[1], deg(q[0] - frm[0], q[1] - frm[1])))
            hz.append((t + n + 0.5, circle(11), q[0], q[1], 0.0))
            frm = q
        path = route(p, hz, (0.0, 0.0), 552.0)
        if path: break
    follow(p, path)
    for n, h in enumerate(hz):
        t, sh, x, z, f = h
        charge = n % 2 == 0
        tele = [38026, 38027, 38028, 38029, 38030, 38031, 38032, 38033, 38034, 38035, 39632, 39633][n]
        p.aoe(549.0 + n * 0.5 + 1, tele, dict(Kind="none"), x, z, f, s=1.0 + n, base=0, dd=False)
        if charge:
            q = pts[n // 2]
            p.move(t, "0.0:COPY2", q[0], q[1], f)
            p.charge(t, 39270, x, z, q[0], q[1], 6.0, name="Predaceous Pounce")
        else: p.aoe(t, 38025, sh, x, z, 0.0, name="Predaceous Pounce", s=0.0)
    right = p.coin()
    p.cast(567.5, 37942 if right else 37945, 5.0, f=180.0)
    paws(p, 568.5, 37943 if right else 37947, 37944 if right else 37946, right=right)
    p.mark(582, "Mouser (enrage)")
    p.enrage(598.0, 39822, 15.0)
