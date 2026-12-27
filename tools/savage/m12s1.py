"""AAC Heavyweight M4 (Savage), first half: the Lindwurm."""
from lib import *

HOME = {"T1": (-4, -6), "T2": (4, -6), "D1": (-7, -4), "D2": (7, -4), "H1": (-6, 5), "H2": (6, 5), "D3": (-10, 1), "D4": (10, 1)}
FIGHT = Fight("m12s1", "M12S Part 1 - the Lindwurm", 1327, 0x4AFB, "Lindwurm", 440.0, square=True, auto=46291, start=(0, -22), begin=12.0, homes=HOME)
FIGHT.purge = {46237: [4763]}; FIGHT.fatal = {4763: dict(Why="Rotting Flesh was not purged")}      # the sweep has to hit them


def fixer(p, t): p.raid(t, 46295, 5.0, 380, "The Fixer")


def slayer(p, t):
    """Orbs fly two at a time at whoever is nearest each side: green to anyone, red to a tank."""
    p.cast(t - 0.3, 46229, 12.0)
    left, right = p.mix(["T1", "H1", "D1", "D3"]), p.mix(["T2", "H2", "D2", "D4"])
    p.show(t - 15.2, 47044); p.show(t + 11.9, 47045)      # settles down to it, and up again
    for n in range(4):
        w = t + 3.0 * n
        for s, x in ((left[n], -13), (right[n], 13)):
            red = s in TANKS; p.enemy(w - 11.0 - 0.4 * n, f"OR{int(t)}{n}{'E' if x > 0 else 'W'}", 0x4B00 if red else 0x4B01, "Lindwurm", x * (1.25 - 0.17 * n), -14.0, 180, until=w + 1.3)
            p.spread(w, 46232 if s in TANKS else 46230, [s], 6.0, name="Mortal Slayer", base=850 if s in TANKS else 170); p.go(w, {s: (x, -9)}, w + 0.2)
        for q, x in ((left, -1), (right, 1)): p.go(w, {s: (x * (5.5 + 4 * (i % 3)), 5 + 5 * (i % 2)) for i, s in enumerate(q) if i != n})


def spotlights(p, times, seats=None):
    for t in times:
        for s in p.mix(seats or ALL)[:4]: k = f"SL{int(t)}{s}"; p.drop(t - 3.05, k, s); p.aoe(t, 46238, circle(5), s=3.0, name="Phagocyte Spotlight", mark=k, base=160)


def reach(p, t, left, hits=None):
    """A head comes up in the middle and sweeps one side of the room, from ten yalms behind it."""
    h = p.enemy(t - 11.2, f"SN{int(t)}", 0x4AFC, "Lindwurm", 0, 0, 180, until=t + 1.7)
    p.show(t - 10.2, 46235 if left else 46234, by=h); p.show(t - 0.2, 46954 if left else 46953, by=h); p.show(t - 0.2, 46190)
    p.cast(t - 0.3, 46185, 1.0); p.aoe(t, 46237, cone(35, 120), 10 if left else -10, 0, 270 if left else 90, s=10.6, name="Ravenous Reach", base=300 if not hits else 100, hits=hits, dd=not hits)


def shed(p, t, k):
    """Raidwide, then apart and together with a blast in the way, then each arm in turn: a slam on that half, or a shove across the room."""
    p.cast(t, p.one([46275, 46278]), 3.0); p.raid(t + 2.4, 44489, 0, 300, "Slaughtershed")
    four, rest = p.role(); w = t + 11.1; side = p.one([-1, 1])
    p.icon(w - 5, four, 375); p.icon(w - 5, rest[2], 317)
    p.spread(w, 46292, four, 6.0, name="Dramatic Lysis", base=180); p.stack(w, 46293, rest[2], rest, 6.0, name="Fourth-wall Fusion")
    p.aoe(w + 0.4, 46239, circle(12), 9 * side, 0, s=2.5, name="Burst", base=300)
    p.go(w, dict(zip(four, [(-18 * side, -13), (-18 * side, 13), (-6 * side, -13.5), (-6 * side, 13.5)]))); p.camp(w, [(rest, (-10 * side, 0))])
    arms = p.coin(); first = p.one([-1, 1])
    p.show(t + 4.1, {(True, -1): 46283, (True, 1): 46285, (False, -1): 46284, (False, 1): 46286}[(arms, first)])
    for n, s in enumerate((first, -first)):
        a = t + 17.7 + 4.65 * n
        if arms: p.show(a - 1.0, 46289 if s < 0 else 46290); p.aoe(a, 47548, rect(30, 20), 10 * s, -15, 180, s=1.0, name="Serpentine Scourge", base=330); p.camp(a, [(ALL, (-5 * s, 4))])
        else:
            p.show(a - 1.0, 46287 if s < 0 else 46288); x, z = 18 * s, -11; d = math.hypot(x, z); u, v = -x / d, -z / d
            p.push(a, 47559, 30.0, x, z, s=0.8, name="Raptor Knuckles", base=120); p.go(a, {m: (x + u * (1.4 + 0.12 * i), z + v * (1.4 + 0.12 * i)) for i, m in enumerate(ALL)}, a + 0.3, exact=True)


def pull(p):
    r = p.r
    p.zone(0.05, "room", "outrect", 0, 0, 20.0, 15.0, why="fell off the edge")
    fixer(p, 15.6); p.mark(28, "Mortal Slayer"); slayer(p, 40.9)

    p.mark(66, "Grotesquerie: Act 1")
    p.say_cast(70.0, 48829, 3.0); spotlights(p, (79.2, 81.2, 83.2, 85.2))
    burst, shared = p.role(); p.status(70.5, burst, 4761, 17.5); p.status(70.5, shared[2], 4762, 17.5); p.status(70.5, ALL, 4976, 17.5)
    left = p.coin(); s = 1 if left else -1; reach(p, 87.7, left)
    p.spread(88.0, 46250, burst, 6.0, name="Dramatic Lysis", base=160); p.stack(88.0, 46254, shared[2], shared, 6.0, name="Fourth-wall Fusion", base=640)
    p.go(87.9, dict(zip(burst, [(18 * s, -12), (18.5 * s, 1), (18 * s, 13), (8.5 * s, 14)]))); p.go(87.9, {m: (12.3 * s + s * at(d, 0.7)[0], -3 + at(d, 0.7)[1]) for m, d in zip(shared, (0, 300, 260, 215))})
    # Everyone throws a cone off to one side as it ends; theirs go out over the edge, or across the empty half.
    for m in ALL: h = p.helper(87.6, 88.05, 0, 0, on=m); p.F.info(46255, "Hemorrhagic Projection", 200, cone(60, 30), Spares=True); p.E(88.05, "act", a=h, id=46255, on=m, x=0, z=0, f=float((s * ((90, 90, 90, 180)[burst.index(m)] if m in burst else (0, 300, 260, 215)[shared.index(m)])) % 360), gives=[["T1", VULN, 1.0, 0]])
    b = p.one([-1, 1]); p.aoe(96.7, 46239, circle(12), 9 * b, 0, s=2.5, name="Burst", base=300)
    p.icon(92.3, TANKS, 344); p.spread(97.3, 46294, TANKS, 6.0, name="Visceral Burst", base=850); p.go(96.6, {"T1": (-17 * b, -12), "T2": (-4 * b, -13.5)}, 97.6)
    p.stack(97.3, 47545, "H1", HEALS + DPS, 6.0, name="Fourth-wall Fusion", base=1000); p.camp(96.6, [(HEALS + DPS, (-10 * b, 7))], 97.6)
    fixer(p, 107.3)

    p.mark(116, "Grotesquerie: Act 2")
    p.say_cast(119.5, 48830, 3.0)
    for n, t in enumerate((128.7, 130.7, 132.7, 134.7)):
        for i in range(4): p.aoe(t, 46262, circle(5), *(lambda q: (q[0], q[1] * 0.75))(at(45 * n + 90 * i, 12.0)), s=3.0, name="Phagocyte Spotlight", base=180)
    p.say_cast(134.7, p.one([46264, 46265, 46266, 46267]), 3.0); p.move(134.8, BOSS, 0, 0)
    order = list(zip(p.mix(SUP), p.mix(DPS)))
    for i, pr in enumerate(order): p.status(121.0, pr, (3004, 3005, 3006, 3451)[i], 45.0)
    p.camp(140.5, [(ALL, (0, 3))])
    for n in range(7):
        t = 140.7 + 5.0 * n; p.show(t - 0.1, 46268); p.aoe(t, 46398, donut(9, 13.5), 0, 0, name="Skinsplitter", base=300)
    for i, (a, c) in enumerate(order):
        t = 145.7 + 5.0 * i; p.tether(t - 5.0, a, c, 366, 5.0)
        p.go(t, {a: (-6.5, 0), c: (6.5, 0)}); p.spread(t + 0.3, 46260, [a, c], 4.0, name="Dramatic Lysis", base=150)
        q = at(90 * i + 45, 6.0); p.enemy(t, f"BV{i}", 0x4AFF, "Blood Vessel", *q, until=t + 7.6)
        two = order[(i + 2) % 4]; p.tower(t + 7.0, 46263, *q, 3.0, [two[0]], s=3.0, name="Roiling Mass", base=150); p.go(t + 7.0, {two[0]: q})
    p.aoe(176.7, 46274, circle(13), s=1.0, name="Constrictor", base=400); p.camp(176.5, [(G1, (-17, 3)), (G2, (17, 3))]); p.show(175.0, 46269)
    p.move(178.0, BOSS, 0, -22); p.cast(185.8, 47556, 3.0); p.raid(188.2, 47558, 0, 380, "Splattershed")

    p.mark(203, "Grotesquerie: Act 3")
    p.say_cast(205.9, 48831, 3.0); p.target(209.0, False); p.say_cast(211.0, 48649, 2.0); p.status(206.5, ALL, 4764, 11.5)
    card = p.coin()
    # Five pieces of floor go, and what is left is four islands: the cardinals, or the corners. Four seconds on some of it is
    # back; the rest stays gone for the better part of a minute.
    if card: hits = [(46245, 15, -12.5, -15), (46245, 15, -12.5, 5), (46245, 15, 12.5, -15), (46245, 15, 12.5, 5), (46244, 20, 0, -5)]
    else: hits = [(46244, 20, 0, -15), (46244, 20, 0, -5), (46244, 20, 0, 5), (46246, 10, -15, -5), (46246, 10, 15, -5)]
    # Two to an island, corner to corner of it (T1 H1 T2 H2, then who shares with each).
    if card: spots = [(-4, -14), (-19, 4), (11, 4), (-4, 6), (4, -6), (19, -4), (-11, -4), (4, 14)]
    else: spots = [(-19, -6), (-19, 14), (11, -6), (11, 14), (-11, -14), (19, -14), (-11, 6), (19, 6)]
    for i, (aid, w, x, z) in enumerate(hits):
        # A snake comes up through each piece, and goes down with it.
        n = 208.7 + 0.3 * i; h = p.enemy(n - 0.6, f"GE{i}", {20: 0x4AFD, 15: 0x4B27, 10: 0x4B28}[w], "Lindwurm", x, z + 5, 180, until=217.0)
        p.cast(n + 2.7, {20: 46240, 15: 46241, 10: 46242}[w], 2.7, by=h); p.show(214.9, {20: 46447, 15: 46448, 10: 46449}[w], by=h)
        # The cracks under those five pieces (only this layout's slots are known from a recording).
        if card: p.map(211.7 + 0.35 * i, 16 + i, 0x00010001); p.map(212.1 + 0.35 * i, 26 + i, 0x00010001); p.map(215.6, 16 + i, 0x00040004); p.map(215.6, 26 + i, 0x00040004)
        p.aoe(215.6, aid, rect(10, w), x, z, 180, s=1.0, name="Bring Down the House", base=330); p.zone(216.0, f"hole{i}", "rect", x, z + 5, w / 2, 5.0, d=3.6, why="fell through the floor")
    p.map(215.6, 0, 0x00020001 if card else 0x02000100); p.map(219.6, 0, 0x00200010 if card else 0x08000400); p.map(267.6, 0, 0x00080004 if card else 0x10000004)
    gone = [(x, z, 5.0, 5.0) for x in (-15, 15) for z in (-10, 10)] if card else [(0, -10, 5.0, 5.0), (0, 10, 5.0, 5.0), (-15, 0, 5.0, 5.0), (15, 0, 5.0, 5.0)]
    for i, (x, z, w, l) in enumerate(gone): p.zone(219.6, f"gap{i}", "rect", x, z, w, l, d=48.0, why="fell through the floor")
    seats = ["T1", "H1", "T2", "H2"] + DPS; p.go(215.4, dict(zip(seats, spots)), 218.2, exact=True)
    p.spread(218.0, 46256, ALL, 9.0, name="Dramatic Lysis", base=170)
    # What each leaves behind is the other's on that island.
    mate = [4, 6, 5, 7, 0, 2, 1, 3]
    for i, m in enumerate(seats): q = spots[mate[i]]; p.tower(220.6, 47395, *q, 3.0, [m], s=1.8, name="Metamitosis", base=140); p.go(220.5, {m: q}, 220.8)
    p.target(220.6, True); rest = HEALS + DPS; ways = [["H1", "D1", "D3"], ["H2", "D2", "D4"]]
    for i, x in enumerate((-10, 10)): h = p.enemy(221.0, f"SH{i}", 0x4AFC, "Lindwurm", x, -17, 180, until=231.5); p.cast(226.9, 46247, 3.0, by=h, f=180); p.aimed(228.0, 46251, rect(60, 10), [TANKS[i]], x, -15, name="Split Scourge", base=600); p.go(228.0, {TANKS[i]: (x * (0.95 if card else 1.25), -9)}, exact=True)
    # Off the islands by way of what has come back, not over the gaps.
    p.go(222.9, {"H1": (-7, 1), "D3": (-7, -1), "T2": (7, -2), "D2": (7, 1)} if card else {"T1": (-13, -8), "D1": (-7.5, -7.5), "T2": (13, -8), "D2": (7.5, -7.5), "H1": (-9, 8), "H2": (9, 8)}, 223.2, exact=True)
    if card: p.camp(227.9, [(rest, (0, 7))]); p.go(230.4, dict(zip(rest, [(-8, 12), (8, 12), (-11, 3), (11, 3), (0, 1), (0, 8)])), exact=True)
    else:
        p.camp(227.9, [(g, (x, 8)) for g, x in zip(ways, (-7.5, 7.5))])
        p.go(230.4, {s: (x * k, z) for g, k in zip(ways, (-1, 1)) for s, (x, z) in zip(g, ((13.5, 8), (7.5, 1), (7.5, 14)))}, exact=True)
    p.spread(230.4, 46248, rest, 5.0, name="Venomous Scourge", base=170)
    p.camp(238.0, [(ALL, (0, 0))], 251.0)
    fixer(p, 239.6)

    p.mark(248, "Curtain Call")
    p.say_cast(251.7, 48832, 3.0); spotlights(p, (255.7, 257.6, 259.6, 261.6, 263.6))
    rot, bst = p.role(); p.status(252.5, rot, 4763, 14.5); p.status(252.5, bst, 4761, 14.5)
    left = p.coin(); s = -1 if left else 1; reach(p, 266.5, left, rot)
    half = [(16, 0), (7, -10), (7, 1), (7, 11)] if card else [(15.5, -10), (15.5, 10), (7.5, 0), (7.5, 13)]      # on what floor there is
    away = [(18.7, 0), (7, -10), (12.2, 0), (7, 11)] if card else [(15.5, -10), (15.5, 10), (7.5, -13.5), (7.5, 6.5)]      # behind the sweep, which starts ten out
    p.spread(266.65, 46252, rot, 6.0, name="Cell Shedding", base=140); p.spread(266.8, 46250, bst, 6.0, name="Dramatic Lysis", base=160)
    p.go(266.4, {**{m: (x * s, z) for m, (x, z) in zip(rot, half)}, **{m: (-x * s, z) for m, (x, z) in zip(bst, away)}}, 267.0)
    b = p.one([-1, 1]); p.aoe(279.4, 46239, circle(12), 9 * b, 0, s=2.5, name="Burst", base=300)
    p.cast(286.1, 47555, 3.0); p.raid(288.5, 47558, 0, 380, "Splattershed")
    p.mark(301, "Mortal Slayer 2"); slayer(p, 314.4)
    for n, t in enumerate((338.5, 367.4, 396.3)): p.mark(t - 4, f"Slaughtershed {n + 1}"); shed(p, t, n)
    p.mark(420, "Refreshing Overkill (enrage)")
    fixer(p, 424.0)
    p.enrage(436.7, 46392, 10.0, after=46394)
