"""AAC Heavyweight M4 (Savage), second half: Lindwurm II.

Which clone does what to whom is a web of tethers in the real fight. Here each attack goes off on the schedule and in the
shape it has there, but the pairings are rolled rather than carried over from who was tethered to what."""
import itertools
from lib import *

T = 3000.0
FIGHT = Fight("m12s2", "M12S Part 2 - Lindwurm II", 1327, 0x4B02, "Lindwurm II", 554.0, auto=46367, start=(0, 0))
HALF = cone(40, 180)
CLONE = 0x4B04


def clone(p, t, key, x, z, f, until): return p.enemy(t, key, CLONE, "Lindschrat", x, z, f, until=until)


def magic(p, t, key):
    """Six clones round the edge: two swing, two are shared by a pair, two throw at whoever stands by them."""
    a, upright = p.r.randrange(0, 360, 30), p.coin()
    for i in (0, 1):
        d = a + 180 * i; x, z = at(d, 14.0); c = clone(p, t - 9.0, f"{key}S{i}", x, z, d + 180, t + 2.0)
        f = d if upright else d + 90; p.cast(t + 0.4, 46298 if upright else 46299, 3.0, by=c, f=d + 180)
        for h in (0, 180): p.aoe(t + 0.8, 46300, cone(50, 30), x, z, f + h, s=4.0, name="Winged Scourge", base=230)
    prs = p.mix(PAIRS)
    for i, d in enumerate((60, 240)):
        q = at(a + d, 14.0); c = clone(p, t - 9.0, f"{key}T{i}", *q, a + d + 180, t + 2.0); p.cast(t - 0.7, 46301, 3.0, by=c)
        p.stack(t, 46302, prs[i][0], prs[i], 5.0, name="Top-tier Slam"); p.camp(t, [(prs[i], at(a + d, 11.0))])
    for i, d in enumerate((120, 300)):
        q = at(a + d, 14.0); c = clone(p, t - 9.0, f"{key}M{i}", *q, a + d + 180, t + 2.0); p.cast(t + 0.2, 46303, 3.0, by=c)
        p.spread(t + 0.7, 46304, prs[2 + i], 5.0, name="Mighty Magic", base=170)
        p.go(t + 0.6, {s: at(a + d + (-24 if k else 24), 11.0) for k, s in enumerate(prs[2 + i])})


def kick(p, t):
    f = p.one(INTER); p.aoe(t, 46375, HALF, 0, 0, f, s=5.0, by=BOSS, name="Snaking Kick", base=330)


def sobat(p, t):
    """Half the room at the tank, then again somewhere else, then a blast on each tank."""
    p.icon(t - 5.6, "T1", 598); p.cast(t - 0.6, 46368, 5.0); k = p.r.randrange(4)
    p.F.info(46369 + k, "Double Sobat", 950, HALF, AimFirst=True)
    p.E(t, "act", a=BOSS, id=46369 + k, x=0, z=0, f=0.0, on="T1", hits=["T1"]); p.go(t, {"T1": (0, -6)}, t + 0.3)
    p.camp(t, [([s for s in ALL if s != "T1"], (0, 6))], t + 0.3)
    f = [0, 90, 180, 270][k]; p.aoe(t + 4.6, 46373, HALF, 0, 0, f, s=4.6, name="Double Sobat", base=330)
    p.camp(t + 4.5, [(ALL, at(f + 180, 5.0))])
    p.spread(t + 7.0, 46374, TANKS, 10.0, name="Esoteric Finisher", base=600); p.go(t + 7.0, {"T1": (-15, -10), "T2": (15, -10)}); p.camp(t + 7.0, [(HEALS + DPS, (0, 11))])


def bursts(p, t, seats, aid=46311, r_=15.0, spots=None):
    p.spread(t, aid, seats, r_, name="Mana Burst", base=180); p.go(t, dict(zip(seats, spots)))


def pull(p):
    r = p.r
    p.raid(15.7, 46376, 5.0, 380, "Arcadia Aflame"); p.move(22.9, BOSS, 0, 0)
    p.mark(24, "Replication 1"); p.say_cast(28.0, 46296, 3.0); magic(p, 39.7, "A"); kick(p, 45.3); magic(p, 61.0, "B"); sobat(p, 70.0)

    p.mark(88, "Replication 2")
    p.say_cast(91.2, 46305, 3.0)
    for i, s in enumerate(ALL): p.enemy(92.5 + 1.5 * (i // 2), f"US{i}", 0x4B0A, "Understudy", *at(45 * i, 17.0), 45 * i + 180, until=176.0); p.tether(97.5, f"0.0:US{i}", s, 373, 7.0)
    p.say_cast(105.4, 46296, 3.0)
    order = p.mix(ALL); one, three, slam, proj = order[0], order[1:4], order[4:6], order[6:]
    base = r.randrange(0, 360, 45)
    for i in range(6): c = clone(p, 108.6, f"RC{i}", *at(60 * i, 7.0), 60 * i, 139.0); p.tether(113.8, c, order[1 + i], 368 if i < 3 else 369 if i < 5 else 367, 14.0)
    p.tether(113.8, BOSS, one, 374, 14.0)
    p.cast(127.3, 46307, 5.7); p.spread(127.8, 46308, [one], 5.0, name="Firefall Splash", base=170); p.move(127.7, BOSS, at(base, 16.0)[0], at(base, 16.0)[1] * 0.7, base + 180)
    # The room is not as deep as it is wide.
    deep = lambda d, r: (at(d, r)[0], at(d, r)[1] * 0.7)
    waves = [s for s in ALL if s != one][:4]; x, z = deep(base, 16.0)
    p.go(127.7, {one: deep(base, 19.2)}, 128.8); p.aimed(128.5, 46309, cone(50, 10), waves, x, z, name="Scalding Waves", base=170)
    stood = {s: tuple(u + v for u, v in zip((x, z), at(base + 180 + (-45 + 15 * i), 9.0))) for i, s in enumerate([s for s in ALL if s != one])}
    p.go(127.7, stood, 128.7, exact=True)
    p.show(131.0, 46310); bursts(p, 131.5, three, r_=13.0, spots=min(itertools.permutations([at(base + 60, 18.0), at(base + 180, 9.0), at(base + 300, 18.0)]), key=lambda o: max(math.dist(stood[s], q) for s, q in zip(three, o)))); p.camp(131.4, [([s for s in ALL if s not in three], at(base, 6.5))])
    groups = [[slam[0], one, three[0], proj[0]], [slam[1], three[1], three[2], proj[1]]]
    for g, d in zip(groups, (90, 270)): p.stack(135.5, 46312, g[0], g, 5.0, name="Heavy Slam"); p.camp(135.5, [(g, at(base + d, 11.0))])
    for m, d in zip(proj, (90, 270)): h = p.helper(136.9, 137.3, 0, 0, on=m); p.F.info(46315, "Hemorrhagic Projection", 220, cone(50, 50), Spares=True); p.E(137.3, "act", a=h, id=46315, on=m, x=0, z=0, f=float((base + d) % 360)); p.go(137.2, {m: at(base + d, 15.5)}); p.show(136.7, 46313, by="0.0:RC5")
    p.move(138.5, BOSS, 0, 0); kick(p, 141.1)
    p.mark(148, "Reenactment"); p.say_cast(151.3, 46316, 3.0)
    near = p.coin(); p.cast(159.4, 46382 if near else 46383, 5.0)
    prs = [(TANKS[0], "H1"), (TANKS[1], "H2")]
    turn0 = r.randrange(0, 180, 45)
    kinds = p.mix(["burst", "slam", "cone", "splash"])
    was = None
    near_ = lambda two: two if was is None or max(map(math.dist, was, two)) <= max(map(math.dist, was, two[::-1])) else two[::-1]      # each party to whichever is nearer them
    for n, (t, k) in enumerate(zip((159.4, 163.3, 167.4, 171.4), kinds)):
        d = turn0 + 45 * n; a, b = at(d, 15.0), at(d + 180, 15.0)
        for i, (qx, qz) in enumerate((a, b)): c = clone(p, t - 5.0, f"RE{n}{i}", qx, qz, d + 180 * (1 - i), t + 1.6)
        side = near_((at(d + 90, 13.0), at(d + 270, 13.0)))
        if k == "burst": [p.aoe(t + 0.6, 48099, circle(15), *q, s=2.0, name="Mana Burst", base=280) for q in (a, b)]
        elif k == "cone": [p.aoe(t + 0.6, 47394, cone(50, 45), *q, f, s=2.0, name="Hemorrhagic Projection", base=280) for q, f in ((a, d + 180), (b, d))]
        elif k == "splash":
            [p.aoe(t, 46317, circle(5), *q, name="Firefall Splash", base=250) for q in (a, b)]
            for q, f in ((a, d + 180), (b, d)): [p.aoe(t + 0.7, 47329, cone(50, 10), *q, f + o, name="Scalding Waves", base=200) for o in (-30, -10, 10, 30)]
        else:
            [p.tower(t + 0.8, 48733, *q, 5.0, g, s=2.0, name="Heavy Slam", base=170) for q, g in zip(near_((a, b)), (G1, G2))]; was = near_((a, b)); p.camp(t + 0.7, [(G1, was[0]), (G2, was[1])], t + 1.0)
            continue
        if n == 0:
            for pr, q in zip((G1, G2), side): p.stack(160.6, 46384, pr[0 if near else 1], pr, 6.0, name="Timeless Spite")
        p.camp(t + 0.5, [(G1, side[0]), (G2, side[1])], t + 1.3); was = side

    p.mark(180, "Blood Mana")
    p.say_cast(183.8, 46341, 3.0); alpha, beta = p.role(); p.status(184.2, alpha, 4769, 47.0); p.status(184.2, beta, 4771, 47.0); p.say_cast(190.0, 46331, 3.0)
    for i, x in enumerate((-12, 12)): p.enemy(193.3, f"BH{i}", 0x4B05, "Mana Sphere", x, 0, until=225.0)
    orbs = [0x4B06, 0x4B07, 0x4B08, 0x4B09]
    sets = [p.mix(range(4))[:2], p.mix(range(4))[:2]]
    # What each black hole swallows is what comes back out of it, first one then the other.
    for i, x in enumerate((-12, 12)):
        for k in (0, 1): m = p.enemy(193.7, f"MS{i}{k}", orbs[sets[k][i]], "Mana Sphere", x * 0.4, -12 + 24 * k, until=203.2 + 3.0 * k); p.move(198.0, m, x, 0, 0, speed=3.2)
    p.stack(200.7, 46334, alpha[0], alpha, 5.0, name="Bloody Burst"); p.stack(200.7, 46334, beta[0], beta, 5.0, name="Bloody Burst"); p.camp(200.7, [(alpha, (0, -8)), (beta, (0, 8))])
    p.raid(202.2, 46343, 0, 160, "Dramatic Lysis")
    p.say_cast(216.7, 46336, 3.0)
    def shapes(k, x, f): return {0: [(46337, circle(8), x, 0, 0)], 1: [(46338, donut(5, 60), x, 0, 0)], 2: [(46339, cone(40, 120), x, 0, f), (46339, cone(40, 120), x, 0, f + 180)], 3: [(46340, cone(40, 120), x, 0, f + 90), (46340, cone(40, 120), x, 0, f + 270)]}[k]
    for _ in range(200):
        hz = [(t, s[1], s[2], s[3], s[4], s[0]) for k, t in enumerate((218.3, 223.3)) for i, x in enumerate((-12, 12)) for s in shapes(sets[k][i], x, 0)]
        path = route(p, [h[:5] for h in hz], (0.0, 0.0), 212.0)
        if path: break
        sets = [p.mix(range(4))[:2], p.mix(range(4))[:2]]
    for h in hz: p.aoe(h[0], h[5], h[1], h[2], h[3], h[4], name="Blood Wakening", base=300)
    follow(p, path or [])
    near = p.coin(); p.cast(227.6, 46379 if near else 46380, 5.0)
    for g, d in zip((["T1", "H1", "D1"], ["T2", "D2", "D4"], ["H2", "D3"]), (0, 120, 240)): p.stack(228.8, 46381, g[0], g, 6.0, name="Wailing Wave", base=540); p.camp(228.8, [(g, at(d, 9.0))])
    p.raid(231.8, 46343, 0, 160, "Dramatic Lysis"); p.raid(235.8, 46376, 5.0, 380, "Arcadia Aflame"); sobat(p, 245.6); p.move(260.7, BOSS, 0, 0)

    p.mark(263, "Idyllic Dream")
    p.raid(268.8, 46345, 5.0, 360, "Idyllic Dream"); p.say_cast(275.0, 46305, 3.0)
    for i, s in enumerate(ALL): p.enemy(276.3 + 2.0 * (i // 4), f"UT{i}", 0x4B0A, "Understudy", *at(45 * i, 17.5), 45 * i + 180, until=462.0)
    def vision(t): p.say_cast(t, 48098, 4.0)
    vision(290.1); p.say_cast(296.2, 46296, 3.0)
    def play(t, hz):
        for s, x, z, f in hz: p.aoe(t, 46358 if s["Kind"] == "cone" else 48789, s, x, z, f, s=0, name="Power Gusher" if s["Kind"] == "cone" else "Snaking Kick", base=280)
        p.camp(t, [(ALL, clear(hz, (0, 0), 18.5))])
    def some(t, key):
        for _ in range(60):
            a = r.randrange(0, 360, 45); hz = []
            for i in range(2):
                x, z = at(a + 180 * i, 12.0); f = a + 90 * r.randrange(2); hz += [(cone(60, 90), x, z, f + h) for h in (0, 180)]
            hz.append((circle(10), *at(a + 90, 9.0), 0)); q = clear(hz, (0, 0), 18.5)
            if not any(inside(s, x, z, f, *q, 0.9) for s, x, z, f in hz): break
        for i in range(2): x, z = hz[2 * i][1:3]; c = clone(p, t - 9.0, f"{key}{i}", x, z, hz[2 * i][3], t + 1.5)
        clone(p, t - 9.0, f"{key}K", hz[4][1], hz[4][2], 0, t + 1.5)
        return hz
    vision(308.6); play(309.6, some(309.6, "G1")); p.say_cast(314.7, 46296, 3.0)
    order = p.mix(ALL)
    for i in range(8): c = clone(p, 317.9 + (i // 2), f"DC{i}", *at(45 * i, 14.0), 45 * i + 180, 336.0); p.tether(326.1, c, order[i], 368 if i % 2 else 369, 8.0)
    vision(334.3); play(338.9, some(338.9, "G2"))
    p.raid(342.8, 46322, 5.0, 340, "Lindwurm's Meteor"); p.say_cast(348.9, 46323, 3.0)
    p.cast(355.0, 46377, 3.0); p.spread(356.2, 47577, ALL, 6.0, name="Arcadian Arcanum"); p.clock(356.2, 14.0)
    vision(363.0)
    # The clones' turns: a pair shared, a pair hurled away, four times over.
    cl = p.mix(range(4))
    for n in range(4):
        t = 369.6 + 5.0 * n; d = 45 * cl[n]; far = [order[2 * n], order[(2 * n + 1) % 8]]
        for i in range(2): clone(p, t - 4.0, f"HS{n}{i}", *at(d + 180 * i, 16.0), d + 180 * (1 - i), t + 2.0)
        near_ = [s for s in ALL if s not in far]; g = [near_[::2], near_[1::2]]
        for i in range(2): p.stack(t, 46361, g[i][0], g[i], 5.0, name="Heavy Slam", base=560); p.camp(t, [(g[i], at(d + 90 + 180 * i, 5.5))])
        p.show(t + 0.8, 46359, by=f"0.0:HS{n}0"); p.spread(t + 1.2, 46360, far, 14.0, name="Mana Burst", base=180); p.go(t + 1.1, {far[0]: at(d, 19.0), far[1]: at(d + 180, 19.0)}); p.camp(t + 1.1, [(near_, (0, 0))])
    vision(393.6)
    p.mark(390, "Cosmic Kiss")
    p.zone(391.0, "isles", "islands", 0, 0, 10.0, 14.0, f=270, d=78.0, count=2, why="fell between the platforms"); p.move(389.0, BOSS, 0, -26)
    p.camp(390.5, [(G1, (-14, 0)), (G2, (14, 0))])
    for x, g in ((-14, G1), (14, G2)):
        spots = [(x - 5, -5), (x + 5, -5), (x + 5, 5), (x - 5, 5)]; g = p.mix(g)
        for s, q in zip(g, spots): p.tower(398.0, 46324, *q, 3.0, [s], name="Cosmic Kiss", base=150); p.go(397.9, {s: q})
        for o, q in zip((0x1EBF25, 0x1EBF26, 0x1EBF27, 0x1EBF28), spots): p.E(385.0, "obj", a=f"0.0:EL{x}{o}", id=o, x=p.X(q[0]), z=p.Z(q[1])); p.E(398.3, "unobj", a=f"0.0:EL{x}{o}")
        dark = g[1]; fz = 90 if x < 0 else 270
        p.F.info(46326, "Lindwurm's Dark II", 200, rect(50, 10)); h = p.helper(398.3, 398.7, 0, 0, on=dark); p.E(398.7, "act", a=h, id=46326, x=0, z=0, f=0.0, hits=[dark]); p.status(398.6, g[3], 4768, 5.0); p.status(398.9, g[1], 3364, 8.0)
        k = f"ST{x}"; p.drop(398.7, k, g[2]); p.aoe(403.7, 46327, circle(4), s=5.0, name="Lindwurm's Stone III", mark=k, base=230)
        p.camp(403.6, [(g, (x, -4))]); p.aimed(408.7, 46330, cone(60, 30), [g[0], g[3]], x, 0, name="Lindwurm's Thunder II", base=170); o = 1 if x > 0 else -1; p.go(408.7, {g[0]: (x + 4 * o, -6.5), g[3]: (x + 4 * o, 6.5)}); p.camp(408.7, [([g[1], g[2]], (x - 6 * o, 0))])
    p.say_cast(417.1, 46364, 3.0); vision(429.6)
    def isle(t, aid1=46358):
        for x, g in ((-14, G1), (14, G2)):
            f = p.one([0, 45, 90, 135]); c = clone(p, t - 6.0, f"IS{int(t)}{x}", x, 0, f, t + 1.4)
            if p.coin():
                for h in (0, 180): p.aoe(t, 46354, cone(12, 90), x, 0, f + h, name="Power Gusher", base=280)
                q = at(f + 90, 6.5); p.camp(t, [(g, (x + q[0], q[1]))])
            else:
                q = at(f, 8.0); p.move(t - 3.0, c, x + q[0], q[1]); p.aoe(t, 48789, circle(10), x + q[0], q[1], name="Snaking Kick", base=280); q = at(f + 180, 7.0); p.camp(t, [(g, (x + q[0], q[1]))])
    def replay(t):
        for x, g in ((-14, G1), (14, G2)):
            d = p.one(CARD); a, b = at(d, 6.0), at(d + 180, 8.5)
            p.show(t, 48099); p.aoe(t, 46318, circle(8), x + a[0], a[1], name="Mana Burst", base=250); p.tower(t + 0.3, 48733, x + b[0] * 0.7, b[1] * 0.7, 5.0, g, name="Heavy Slam", base=170); p.camp(t - 0.1, [(g, (x + b[0], b[1]))], t + 0.5)
    # Beams from one platform reach the other: only ever along the gap here.
    isle(430.6); p.say_cast(435.7, 46316, 3.0); replay(439.0); vision(444.8); isle(449.4); vision(452.3); replay(459.8); isle(464.8)
    p.raid(470.7, 46345, 5.0, 360, "Idyllic Dream"); p.move(471.5, BOSS, 0, 0); sobat(p, 479.6)
    p.mark(496, "Replication 5"); p.say_cast(499.8, 46188, 5.0)
    p.raid(513.2, 46387, 5.0, 230, "Arcadian Hell"); p.raid(513.3, 46388, 0, 230, "Arcadian Hell"); p.raid(529.4, 46387, 5.0, 230, "Arcadian Hell"); p.raid(529.5, 46389, 0, 230, "Arcadian Hell")
    for i in range(4): c = clone(p, 503.0, f"AH{i}", *at(45 + 90 * i, 15.0), 225 + 90 * i, 553.0); p.cast(513.2, 46388, 5.0, by=c)
    p.mark(540, "Arcadian Hell (enrage)")
    p.enrage(552.3, 46391, 10.0)
