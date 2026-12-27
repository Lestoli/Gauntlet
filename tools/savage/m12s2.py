"""AAC Heavyweight M4 (Savage), second half: Lindwurm II.

Which clone does what to whom is a web of tethers in the real fight. Here each attack goes off on the schedule and in the
shape it has there, but until Idyllic Dream (idyllic.py) the pairings are rolled rather than carried over from who was tethered to what."""
import itertools
import idyllic
from lib import *

T = 3000.0
FIGHT = Fight("m12s2", "M12S Part 2 - Lindwurm II", 1327, 0x4B02, "Lindwurm II", 554.0, auto=46367, start=(0, 0))
FIGHT.fatal = {4769: dict(Why="was hit with Mutation alpha on", If="spared"), 4771: dict(Why="was not hit with Mutation beta on", If="struck")}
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
    r = p.r; idyllic.enter(p)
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
    p.cast(127.3, 46307, 5.7); p.spread(127.8, 46308, [one], 5.0, name="Firefall Splash", base=170); p.move(127.7, BOSS, *at(base, 16.0), base + 180)
    waves = [s for s in ALL if s != one][:4]; x, z = at(base, 16.0)
    # Twenty yalms each, the three bursts: a quarter of the edge apiece, out there already, and everyone else in the fourth.
    out = dict(zip(three, [at(base + d, 18.5) for d in (90, 180, 270)]))
    stood = {**out, **{s: tuple(u + v for u, v in zip((x, z), at(base + 180 + d, 7.0))) for s, d in zip([s for s in ALL if s != one and s not in three], (-30, -13, 13, 30))}}
    waves = [s for s in stood if s not in three]
    p.go(127.7, {one: at(base, 19.2)}, 128.8); p.aimed(128.5, 46309, cone(50, 10), waves, x, z, name="Scalding Waves", base=170)
    p.go(127.7, stood, 128.7, exact=True)
    p.show(131.0, 46310); bursts(p, 131.5, three, r_=20.0, spots=[out[s] for s in three]); p.camp(131.4, [([s for s in ALL if s not in three], at(base, 15.5))])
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
        side = near_((at(d + 90, 14.5), at(d + 270, 14.5)))
        if k == "burst": [p.aoe(t + 0.6, 48099, circle(20), *q, s=2.0, name="Mana Burst", base=280) for q in (a, b)]
        elif k == "cone": [p.aoe(t + 0.6, 47394, cone(50, 45), *q, f, s=2.0, name="Hemorrhagic Projection", base=280) for q, f in ((a, d + 180), (b, d))]
        elif k == "splash":
            [p.aoe(t, 46317, circle(5), *q, name="Firefall Splash", base=250) for q in (a, b)]
            for q, f in ((a, d + 180), (b, d)): [p.aoe(t + 0.7, 47329, cone(50, 10), *q, f + o, name="Scalding Waves", base=200) for o in (-30, -10, 10, 30)]
        else:
            [p.tower(t + 0.8, 48733, *q, 5.0, g, s=2.0, name="Heavy Slam", base=140, need=2) for q, g in zip(near_((a, b)), (G1, G2))]; was = near_((a, b)); p.camp(t + 0.7, [(G1, was[0]), (G2, was[1])], t + 1.0)
            continue
        if n == 0:
            for pr, q in zip((G1, G2), side): p.stack(160.6, 46384, pr[0 if near else 1], pr, 6.0, name="Timeless Spite")
        p.camp(t + 0.5, [(G1, side[0]), (G2, side[1])], t + 1.3); was = side

    p.mark(180, "Blood Mana")
    p.say_cast(183.8, 46341, 3.0); alpha, beta = p.mix([list(G1), list(G2)]); p.status(184.2, alpha, 4769, 17.9); p.status(184.2, beta, 4771, 17.9); p.say_cast(190.0, 46331, 3.0)
    for i, x in enumerate((-12, 12)): p.enemy(193.3, f"BH{i}", 0x4B05, "Mana Sphere", x, 0, until=226.0); [p.show(u, 46332, by=f"0.0:BH{i}") for u in (217.7, 222.7)]
    orbs = [0x4B06, 0x4B07, 0x4B08, 0x4B09]
    sets = [p.mix(range(4))[:2], p.mix(range(4))[:2]]
    # What each black hole swallows is what comes back out of it, first one then the other.
    for i, x in enumerate((-12, 12)):
        for k in (0, 1): m = p.enemy(193.7, f"MS{i}{k}", orbs[sets[k][i]], "Mana Sphere", x * 0.4, -12 + 24 * k, until=205.4 + 3.0 * k); p.show(194.1, 46333, by=m); p.move(198.0, m, x, 0, 0, speed=3.2); p.show(204.1 + 3.0 * k, 46335, by=m)
    # Alpha is death to whoever is hit while it is on them, beta to whoever is not: two orbs burst on those with beta, their
    # tank's in the north and the other three's in the south; then the two change over, and the wave is for the other four.
    bt = [s for s in beta if s in TANKS][0]; three = [s for s in beta if s != bt]
    p.stack(200.7, 46334, bt, [bt], 5.0, name="Bloody Burst", base=390); p.stack(200.7, 46334, three[0], three, 5.0, name="Bloody Burst", base=390); p.camp(200.7, [([bt], (0, -10)), (three, (0, 10)), (alpha, (0, 0))], 201.2, exact=True)
    p.status(202.6, beta, 4769, 28.6); p.status(202.6, alpha, 4771, 28.6)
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
    # A wave each on whoever is nearest or farthest, shared by the four with beta; the others keep clear of it.
    p.F.info(46381, "Wailing Wave", 720, circle(6, Centre="target"), Split=True); p.F.ranged["46381"] = dict(From="boss", Order=["near"], With=[], Shuffle=False)
    p.stack(228.8, 46381, alpha[0], alpha, 6.0, name="Wailing Wave", base=720, by=BOSS); [e for e in p.ev if e["k"] == "act" and e["id"] == 46381][-1]["pick"] = "near" if near else "far"; p.camp(228.6, [(alpha, (0, 5.0 if near else 15.0)), (beta, (0, -15.0 if near else -5.0))], 229.2, exact=True)
    p.raid(231.8, 46343, 0, 160, "Dramatic Lysis"); p.raid(235.8, 46376, 5.0, 380, "Arcadia Aflame"); sobat(p, 245.6); p.move(260.7, BOSS, 0, 0)

    idyllic.dream(p, 260.0)
    p.move(471.5, BOSS, 0, 0); sobat(p, 479.6)
    p.mark(496, "Replication 5"); p.say_cast(499.8, 46188, 5.0)
    p.raid(513.2, 46387, 5.0, 230, "Arcadian Hell"); p.raid(513.3, 46388, 0, 230, "Arcadian Hell"); p.raid(529.4, 46387, 5.0, 230, "Arcadian Hell"); p.raid(529.5, 46389, 0, 230, "Arcadian Hell")
    for i in range(4): c = clone(p, 503.0, f"AH{i}", *at(45 + 90 * i, 15.0), 225 + 90 * i, 553.0); p.cast(513.2, 46388, 5.0, by=c)
    p.mark(540, "Arcadian Hell (enrage)")
    p.enrage(552.3, 46391, 10.0)
