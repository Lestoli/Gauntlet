"""The Omega Protocol (Ultimate), whole: Omega, Omega-M and Omega-F, Omega reconfigured, Blue Screen, Run: Dynamis, Alpha Omega.

When things happen: cactbot's timeline and BossMod's states. Shapes, who takes what and where they stand: BossMod's modules and the
notes of the Splatoon scripts for it. Party Synergy, the three Dynamis versions and the second Wave Cannon of Alpha Omega: the
simulator's own scenarios of those, taken from recordings. What none of them say is guessed and is listed in NOTES.md. Hello, World
runs on rules (BUGS), not on a script of who gets hit. Each phase's clock is its own.
"""
from lib import *

LINE = [3004, 3005, 3006, 3451]; LOOPER = 3456; MISSILE = [3424, 3495, 3496, 3497]; LASER = [3507, 3508, 3509, 3510]
FULL = circle(100.0, Centre="caster"); rest = HEALS + DPS; OUT, BACK = 7737, 7747
M, F_, MH, FH, FINAL, BEETLE = 0x3D60, 0x3D61, 0x3D62, 0x3D63, 0x394D, 0x3D6C
SYNC, OVER, UNDER, PERF, LATENT, LSYNC, CASC, LPERF = 3524, 3525, 3526, 3429, 3527, 3434, 3528, 3435
BUGS = [
    dict(Status=OVER, Action=31575, Seconds=21.0, Radius=20.0, Passes=True, Ward=3431, WardSeconds=200.0, Cures=[LATENT]),
    dict(Status=SYNC, Action=31574, Seconds=21.0, Radius=5.0, Passes=True, Ward=3430, WardSeconds=200.0, Cures=[LSYNC]),
    dict(Status=UNDER, Action=31578, Seconds=24.0, Radius=5.0, Touch=1.2, Linger=0.9, Ward=3432, WardSeconds=200.0, Dies="near", Lifts=CASC),
    dict(Status=PERF, Action=31579, Seconds=24.0, Radius=5.0, Touch=1.2, Linger=0.9, Ward=3433, WardSeconds=200.0, Dies="near", Lifts=LPERF),
    dict(Status=LATENT, Action=31577, Seconds=11.0, Dies="holder"), dict(Status=LSYNC, Action=31576, Seconds=11.0, Dies="holder"),
    dict(Status=CASC, Action=31585, Seconds=8.0, Dies="all", From=[31583]), dict(Status=LPERF, Action=31586, Seconds=8.0, Dies="all", From=[31584]),
]
FIGHT = Fight("top", "The Omega Protocol (Ultimate)", 1122, 0x3D5C, "Omega", 130.0, radius=20.0, auto=31741, start=(0, 0), hp=33.0, bugs=BUGS)


def must(p, t, n, a, b, s, text): p.E(t, "must", n=n, hits=[a], on=b, s=s, text=text, v=True)
def around(c, r, seats): return {s: (c[0] + at(360 / len(seats) * i, r)[0], c[1] + at(360 / len(seats) * i, r)[1]) for i, s in enumerate(seats)}
def fade(p, t, who, on): p.E(t, "line", a=who, id=BACK if on else OUT, **({} if on else {"off": True}))
def shape(p, t, who, flags, state):
    """Legs, a shield, or neither: which of its parts show, and what it is standing as."""
    p.E(t, "ctl", a=who, c=0x31, p=[flags, 0, 0, 0]); p.E(t + 0.02, "state", a=who, model=state)
def local(q, x, z): return turn((x, z), q)      # a spot said with q for north


# ------------------------------------------------------------------------------------------------ Omega
def beetle(p):
    F = p.F; F.grab = [89]; p.sky(0.0, 77, 0.0); p.begin(0, 0, 0); F.info(31498, "Blaster", 520, circle(15, Centre="target"))
    # ---- in line: towers in turn, and the two tethers for whoever is two behind
    p.mark(10.5, "Program Loop"); p.camp(8.0, [(["T1"], (0, -9.5)), (["T2"] + rest, (0, 10))], 14.0); p.say_cast(15.0, 31491, 4.0)
    order = p.mix(ALL); order = [order[2 * i:2 * i + 2] for i in range(4)]; T = [29.1 + 9 * n for n in range(4)]
    for n, two in enumerate(order): p.status(15.1, two, LINE[n], max(T[n], T[(n - 2) % 4]) - 15.1); p.status(15.1, two, LOOPER, 41.0)
    p.cast(29.0, 31495, 7.9); held = p.mix(order[1] + order[3])[:2]; p.camp(20.0, [([s for s in ALL if s not in held], (0, 0))], 21.0)
    p.go(20.6, {held[0]: at(90, 9.0), held[1]: at(270, 9.0)}, 21.05)
    for n in range(4):
        up = sorted(p.r.sample(range(4), 2)); free = [c for c in range(4) if c not in up]; t = T[n]; drops = order[(n + 2) % 4]; waits = [s for s in ALL if s not in order[n] + drops]
        if n: p.show(t, 31496 if n < 3 else 31497)
        for i in (0, 1):
            k = f"{BOSS}#{i + 1}"; p.tower(t, 31492, *at(90 * up[i], 14.0), 3.0, [order[n][i]], s=8.0 if n == 0 else 8.6, name="Storage Violation", base=210, fail=9999)
            p.tether(21.0 if not n else T[n - 1] + 0.35, k, held[i], 89, 8.4 if not n else 8.9); p.E(t + 0.04, "lock", a=k, on=drops[i], link=f"BL{n}{i}", id=89, d=0.5)
            p.E(t + 0.12, "act", a=BOSS, id=31498, x=0, z=0, f=0.0, on=drops[i], hits=[drops[i]], link=f"BL{n}{i}")
            p.go(t - 0.7, {drops[i]: at(90 * free[i], 18.0)}, t + 0.3, exact="take:" + k); p.go(t - 0.6, {held[i]: at(90 * i, 1.0)}, t + 0.3, exact="leave:" + k) if held[i] in waits else None
            p.go(t - 0.5, {order[n][i]: at(90 * up[i], 14.0)}, t + 0.3, exact=True)
        p.go(t - 0.5, around((0, 0), 1.0, [s for s in waits if s not in held]), t + 0.3, exact=True); held = drops
    # ---- Pantokrator: out of the puddles, then round with the flames, a missile and a line on each side every six seconds
    p.mark(63.5, "Pantokrator"); p.camp(62.0, [(["T1"], (0, -9.5)), (["T2"] + rest, (0, 10))], 66.0); p.say_cast(69.2, 31499, 5.0); order = p.mix(ALL); order = [order[2 * i:2 * i + 2] for i in range(4)]
    for n, two in enumerate(order): p.status(69.3, two, LINE[n], 12.0 + 6 * n); p.status(69.3, two, MISSILE[n], 12.0 + 6 * n); p.status(69.3, two, LASER[(n + 2) % 4], 12.0 + 6 * ((n + 2) % 4))
    p.go(72.0, around((0, 0), 0.6, ALL), 72.35, exact=True); q = p.r.randrange(12) * 30; w = p.one([1, -1]); sides = [[o[0] for o in order], [o[1] for o in order]]
    for s in ALL: p.drop(72.25, f"BI{s}", s); p.aoe(75.3, 31500, circle(5), s=3.0, mark=f"BI{s}", name="Ballistic Impact", base=500)
    p.show(75.3, 31499)
    for k in range(14):
        t = 75.3 + 2 * k; a = q + 30 * w * k; n = k // 3 - 1 if k % 3 == 0 and 3 <= k <= 12 else None; spots = {}
        for o in (0, 180): p.aoe(t, 31501 if k == 0 else 32368, cone(65, 60), f=(a + o) % 360, s=4.0, name="Flame Thrower", base=700)
        for g, side in enumerate(sides):
            here = a + 90 + 180 * g; near = [m for m in range(4) if k + 1 == 3 * m + 3 or k - 1 == 3 * m + 3]
            for i, s in enumerate(side): spots[s] = at(here + 28 * w, 17.2) if n == i else at(here + 18 * w, 11.5) if i in near else at(here + 5 * (i - 1.5), 7.0 + 0.4 * i)
            if n is not None:
                on = side[(n + 2) % 4]; spots[on] = at(here, 9.0); p.spread(t, 31502, [side[n]], 5.0, base=330, name="Guided Missile Kyrios")
                p.stack(t, 31503, on, [s for s in side if s != side[n]], base=560, name="Condensed Wave Cannon Kyrios", shape=rect(50, 6))
        p.go(t - 0.45, spots, t + 0.12, exact=True)
    # ---- five cones on each tank, lines on everybody else, twice
    p.mark(102.5, "Wave Cannon Kyrios"); p.icon(102.8, rest, 23); p.icon(111.9, rest, 23); fanned = {s: at(130 + 20 * i, 14.0) for i, s in enumerate(["H1", "D1", "D3", "D4", "D2", "H2"])}
    p.go(107.4, {**fanned, "T1": at(-62, 18.6), "T2": at(62, 18.6)}, 117.1, exact=True)
    for t in (108.0, 116.8): p.aimed(t, 31505, rect(50, 6), rest, base=300, name="Wave Cannon Kyrios")
    for i in range(5): p.show(108.0 + 2.06 * i, 31506); p.baited(108.05 + 2.06 * i, 31504, cone(60, 120), ["far", "far"], base=260, name="Diffuse Wave Cannon Kyrios", stands=["T1", "T2"])
    p.camp(121.0, [(["T1"], (0, -9.5)), (["T2"] + rest, (0, 10))], 126.0); p.enrage(127.7, 31480, 5.0, "Atomic Ray")


# ------------------------------------------------------------------------------------------------ Omega-M and Omega-F
LEGS, STAFF, SWORD, SHIELD = "legs", "staff", "sword", "shield"
def doubles(p, t, q, m, f, fa, ma, r=10.0):
    """Two of them face each other with q for the woman's side: legs or staff, sword or shield. Gives where it is safe."""
    fx, mx = at(q, r), at(q + 180, r)
    if f == LEGS:
        p.show(t, 31530, by=fa)
        for i, o in enumerate((1, -1)): p.aoe(t, 31531 + i, rect(80, 36), *local(q, 22.0 * o, -50.0), f=(q + 180) % 360, s=1.5, name="Superliminal Steel", base=2000)
    else: p.aoe(t, 31533, cross(100, 10), by=fa, f=(q + 180) % 360, s=1.5, name="Optimized Blizzard III", base=2000)
    if m == SHIELD: p.aoe(t, 31525, donut(10, 40), by=ma, f=q % 360, s=1.5, name="Beyond Strength", base=2000)
    else: p.aoe(t, 31526, circle(10), by=ma, f=q % 360, s=1.5, name="Efficient Bladework", base=2000)
    s = p.one([1, -1]); return local(q, *{(LEGS, SWORD): (0, -3.0), (LEGS, SHIELD): (0, 2.6), (STAFF, SWORD): (12.0 * s, 12.0), (STAFF, SHIELD): (6.9 * s, 7.0)}[f, m])
def reshape(p, t, who, kind): shape(p, t, who, 0x31, 4) if kind in (LEGS, SHIELD) else None

def pair(p):
    F = p.F; p.sky(0.0, 78, 0.0); p.map(0.0, 0x0A, 0x00020001); p.actors[BOSS]["Parts"] = 0x10; p.begin(-5, -4, 0, up=False)
    f = p.enemy(0.0, "F", F_, "Omega-F", 5, -4, 0, hp=22.0, pair=True, parts=0x10); p.target(0.02, False, f); p.target(2.3, True); p.target(2.3, True, f)
    home = [(["T1"], (-5.5, -8)), (["T2"], (5.5, -8)), (G1[1:], (-4, 2)), (G2[1:], (4, 2))]; p.camp(4.5, home, 13.5)
    p.say_cast(6.4, 31552, 3.0); p.say_cast(6.4, 31553, 3.0, by=f); p.status(6.5, G2, 3499, 75.0); p.status(6.5, G1, 3500, 75.0)
    p.buster(14.5, 32362, 5.0, base=850, name="Solar Ray", on="T1", r=5.0); p.buster(14.5, 32363, 5.0, base=850, name="Solar Ray", on="T2", r=5.0, by=f)
    p.go(13.8, {"T1": (-7.5, -10), "T2": (7.5, -10)}, 15.0, exact=True); p.camp(17.0, home, 26.0)
    # ---- Party Synergy: a partner to be kept near or far, two of them to be dodged, spread, thrown, stacked
    p.mark(26.5, "Party Synergy"); p.say_cast(30.9, 31550, 3.0); p.say_cast(30.9, 31551, 3.0, by=f); p.leave(34.0); p.target(33.9, False, f); fade(p, 34.0, f, False)
    a, b, q = p.r.randrange(8) * 45, p.r.randrange(8) * 45, p.r.randrange(8) * 45 + 22.5; distant = p.coin(); kinds = p.one([SWORD, SHIELD]), p.one([STAFF, LEGS])
    p.camp(33.0, [(ALL, (0, 3))], 36.0); two = p.mix(ALL); two = [two[2 * i:2 * i + 2] for i in range(4)]
    for i, (x, y) in enumerate(two): p.icon(33.95, [x, y], 416 + i); p.status(33.95, [x, y], 3428 if distant else 3427, 27.0); p.tether(33.95, x, y, 222, 27.0)
    eye = 1 + a // 45; [p.map(t, eye, v) for t, v in ((33.95, 0x00020001), (43.95, 0x00800040), (46.7, 0x10000001), (52.8, 0x00080004))]
    fa = p.enemy(36.0, "FA", FH, "Omega-F", *at(q, 10), (q + 180) % 360, until=46.7, parts=0x31 if kinds[1] == LEGS else 0x10); ma = p.enemy(36.0, "MA", MH, "Omega-M", *at(q + 180, 10), q % 360, until=46.7, parts=0x31 if kinds[0] == SHIELD else 0x10)
    for who, k in ((fa, kinds[1]), (ma, kinds[0])): reshape(p, 36.05, who, k); fade(p, 36.16, who, True); fade(p, 44.4, who, False)
    safe = doubles(p, 41.3, q, kinds[0], kinds[1], fa, ma); p.go(40.8, around(safe, 0.5, ALL), 41.45, exact=True)
    p.arrive(36.2, 0, 0, 180, tg=False); p.E(36.0, "put", a=f, x=p.X(at(b, 13)[0]), z=p.Z(at(b, 13)[1]), f=(b + 180) % 360, v=True, warp=True); fade(p, 36.2, f, True)
    p.show(40.5, 31515); p.show(42.6, 31510); p.show(46.7, 31518); p.show(50.8, 31520); p.show(40.5, 31516, by=f); p.show(42.6, 31511, by=f); p.show(46.7, 31517, by=f); p.show(50.8, 31519, by=f)
    # The eye's line, and a blast on everyone either side of it: partners across from each other.
    rows = [(-11, -15.6), (-11, -5.4), (-11, 5.4), (-11, 15.6)]; lefts = [x for x, _ in two]; rights = [y for _, y in two]; where = {}
    for i, (x, y) in enumerate(two):
        lx, lz = rows[i]; rx, rz = -lx, lz
        if distant: lx, rx = (-18.0, 18.0) if i in (1, 2) else (lx, rx); rz = -rz if i in (0, 3) else rz
        where[x], where[y] = local(a, lx, lz), local(a, rx, rz)
    p.go(47.2, where, 48.2, exact=True); eyed = p.helper(46.0, 48.2, *at(a, 45), (a + 180) % 360); p.spread(47.7, 31535, ALL, 7.0, base=260, name="Optimized Fire III")
    p.E(46.7, "cast", a=eyed, id=31521, s=1.1, f=(a + 180) % 360); F.info(31521, "Optical Laser", 2000, rect(100, 16)); p.E(48.0, "act", a=eyed, id=31521, x=p.X(at(a, 45)[0]), z=p.Z(at(a, 45)[1]), f=(a + 180) % 360)
    def glitch(t):
        for x, y in two:
            must(p, t, "far", x, y, 34.0 if distant else 20.0, "Remote Glitch: too near" if distant else "Mid Glitch: too near")
            if not distant: must(p, t, "near", x, y, 26.0, "Mid Glitch: too far apart")
    glitch(47.6)
    # Thrown from the middle to between the swords, four to a side, a stack on two of them.
    marked = p.mix(ALL)[:2]; west = [x for x, _ in two]; same = [s for s in marked if s in west]
    if len(same) != 1: i = next(i for i, pr in enumerate(two) if marked[0] in pr); west[i] = next(s for s in two[i] if s != west[i])
    east = [s for s in ALL if s not in west]; W, E_ = b + 270, b + 90 if distant else b + 180; p.icon(48.65, marked, 100)
    for i in range(4): c = p.enemy(42.0, f"SW{i}", MH, "Omega-M", *at(b + 45 + 90 * i, 13), (b + 225 + 90 * i) % 360, until=64.7, parts=0x10); fade(p, 42.2, c, True); p.aoe(59.1, 31526, circle(10), by=c, s=1.5, name="Efficient Bladework", base=2000); fade(p, 62.45, c, False)
    p.cast(54.9, 31534, 1.0); F.info(31534, "Discharger", 160, circle(100.0, Centre="caster")); F.knocks["31534"] = dict(Distance=13.0, From="caster", Delay=0.3, All=True)
    k = p.helper(54.6, 54.9, 0, 0); p.show(54.9, 31510); p.E(54.9, "act", a=k, id=31534, x=p.X(0), z=p.Z(0), f=0.0, hits=list(ALL))
    p.go(54.4, {**around(at(W, 2.4), 0.35, west), **around(at(E_, 2.4), 0.35, east)}, 55.0, exact=True); far_ = 18.6 if distant else 15.4
    p.go(58.4, {**around(at(W, far_), 0.4, west), **around(at(E_, far_), 0.4, east)}, 59.3, exact=True); glitch(58.95)
    for s, g in zip(marked, (west, east) if marked[0] in west else (east, west)): p.stack(59.1, 31536, s, g, 6.0, base=620, name="Spotlight")
    p.move(60.5, BOSS, -5, -4, 0, speed=7.0); p.E(60.5, "walk", a=f, x=p.X(5), z=p.Z(-4), f=0.0, s=14.0); p.target(62.1, True); p.target(62.1, True, f); p.camp(63.5, home, 82.0)
    # ---- Limitless Synergy: she shields him; a tank to each tether, an arrow through the middle
    p.mark(77.0, "Limitless Synergy"); p.say_cast(72.2, 32369, 1.0, by=f); p.say_cast(82.4, 31544, 5.0); p.say_cast(82.4, 31545, 5.0, by=f); p.unstatus(82.5, G2, 3499); p.unstatus(82.5, G1, 3500)
    p.show(85.5, 31554, by=f); p.show(87.4, 31556, by=f); p.target(87.4, False); q = p.r.randrange(8) * 45
    c = [p.enemy(86.0, f"LS{i}", b_, n_, *at(q + o, 19.0), (q + o + 180) % 360, until=u, parts=0x10) for i, (b_, n_, o, u) in enumerate(((MH, "Omega-M", 0, 122.0), (FH, "Omega-F", 180, 100.0), (FH, "Omega-F", 90, 114.0)))]
    for who in c: fade(p, 86.2, who, True)
    fade(p, 98.0, c[1], False); first = p.mix(rest)[:2]
    for i, (who, tank) in enumerate(zip(c[:2], TANKS)):
        p.cast(95.5, 31540 + i, 7.9, by=who); p.tether(87.6, who, tank, 84, 8.0); x, z = at(q + 180 * i + 25, 18.8); p.go(94.8, {tank: (x, z)}, 95.8, exact=True)
        F.info(32629, "Optimized Bladedance", 900, cone(100, 90), AimFirst=True); p.E(95.6, "act", one=True, a=who, id=32629, x=0, z=0, f=0.0, on=tank, hits=[tank])
    p.aoe(95.7, 31539, rect(100, 10), by=c[2], f=(q + 270) % 360, s=8.0, name="Optimized Sagittarius Arrow", base=2000)
    p.go(94.9, around(at(q + 180, 7.6), 0.6, rest), 95.9, exact=True); p.camp(101.5, home, 102.0)
    # ---- he leaps on the two nearest, then on the one nearest: that one wants company, and three want to be left alone
    p.mark(100.0, "Beyond Defense"); shape(p, 98.6, c[0], 0x31, 4); p.show(98.5, 32369, by=c[0]); p.move(99.5, c[0], 0, 0, 180); p.cast(106.5, 31527, 4.9, by=c[0]); flare = p.mix(rest)[:3]; trio = [s for s in rest if s not in flare]; p.icon(101.7, flare, 346)
    p.cast(109.5, 31537, 8.0, by=c[2]); p.baited(106.7, 31528, circle(5), [0, 1], base=640, name="Beyond Defense", by=c[0], stands=["T1", "T2"], gives=[(VULN, 5.0)])
    p.go(106.0, {"T1": (-3.8, -1), "T2": (3.8, -1), **around((0, -10.5), 0.6, trio), **{s: at(o, 18.6) for s, o in zip(flare, (270, 180, 90))}}, 106.9, exact=True)
    F.info(31538, "Optimized Meteor", 300, circle(100, Centre="target"), Falloff=20.0, FarPercent=15.0)
    for s in flare: p.E(109.7, "act", a=c[2], id=31538, x=0, z=0, f=0.0, on=s, hits=list(ALL))
    F.actions.pop("31529", None); p.baited(110.0, 31529, circle(6), [0], base=520, name="Pile Pitch", by=c[0], stands=[trio[0]]); F.actions["31529"]["Split"] = True; next(e for e in reversed(p.ev) if e["k"] == "act" and e["id"] == 31529)["hits"] = trio
    p.go(109.2, {**around((0, -4), 0.5, trio), "T1": (-4, -14), "T2": (4, -14), **{s: at(o, 18.8) for s, o in zip(flare, (270, 180, 90))}}, 110.2, exact=True); fade(p, 112.0, c[2], False); fade(p, 119.8, c[0], False)
    p.camp(115.0, home, 117.0); p.target(114.0, True); p.cast(117.2, 31522, 5.0); p.cast(117.2, 31523, 5.0, by=f); p.raid(118.8, 31524, 1.5, base=520, name="Cosmo Memory")
    p.cast(147.4, 31557, 28.0); F.info(31557, "Laser Shower", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(147.4, "act", a=BOSS, id=31557, x=0, z=0, f=0.0)


# ------------------------------------------------------------------------------------------------ Omega, put back together
def bond(p, t, x, y, near, d, live=True):
    """Hello, World's tethers: a local one goes as its two come within ten yalms, a remote one as they are more than that apart."""
    F = p.F; F.info(31587, "Patch", 95, FULL); F.info(32505, "Patch", 9999, FULL, Percent=9999.0, TankPercent=9999.0)
    if "0.0:TIES" not in p.actors: p.actors["0.0:TIES"] = dict(Base=9020, Name=F.boss_name, Hidden=True, First=0.0, Radius=0.0); p.E(0.0, "spawn", a="0.0:TIES", x=p.X(0), z=p.Z(0), f=180.0, tg=False, hid=True)
    p.status(t, [x, y], 3529 if near else 3530, d); p.E(t, "bond", a="0.0:TIES", who=x, b=y, id=224 if near else 225, n="near" if near else "far", s=10.0, d=d, val=31587, par=32505, c=3529 if near else 3530)
def screen(p, t, way, hits, who=None, right=True):
    """A monitor, on the boss or on somebody: a blast on two of those on the side it points to."""
    p.F.info(31597, "Oversampled Wave Cannon", 200, circle(7, Centre="target"))
    p.E(t, "screen", a="0.0:TIES" if "0.0:TIES" in p.actors else BOSS, id=31597, f=float(way % 360), c=1 if right else -1, who=who, hits=list(hits))
    if who: [p.E(t - q, "face", who=who, f=float((way + (-90 if right else 90)) % 360)) for q in (1.2, 0.8, 0.4, 0.1)]

def final(p):
    F = p.F; p.sky(0.0, 78, 0.0); p.map(0.0, 0x0A, 0x00020001); p.begin(0, 0, 0, up=False); p.leave(0.02, tg=False)
    m, w = (p.enemy(0.0, k, b, n, x, 0, a, until=u, parts=0x10) for k, b, n, x, a, u in (("M", M, "Omega-M", -2.5, 90, 14.5), ("W", F_, "Omega-F", 2.5, 270, 14.5)))
    p.show(9.3, 31561, by=m); p.show(12.3, 31562, by=m); p.show(12.3, 31563, by=w)
    # ---- rings from the middle, fists on the floor, stacks and spreads, all at once
    p.mark(5.0, "Wave Repeater and Colossal Blow"); o = p.r.randrange(2) * 60; order = p.mix(ALL); alone, marked, free = order[:4], order[4:6], order[6:]
    p.status(9.2, alone, 3425, 19.2); p.status(9.2, marked, 3426, 18.1); p.go(6.0, around((0, 0), 7.5, ALL), 9.5)
    groups = [[alone[0]], [marked[0], free[0]], [alone[1]], [alone[2]], [marked[1], free[1]], [alone[3]]]
    for i in range(6):
        first = i % 2 == 0; a = p.enemy(12.7 if first else 15.2, f"ARM{i}", 0x3D66 if i % 4 < 2 else 0x3D67, "Left Arm Unit" if i % 4 < 2 else "Right Arm Unit", *at(o + 60 * i, 14), (o + 60 * i + 180) % 360, until=30.8)
        fade(p, 12.9 if first else 15.4, a, True); p.aoe(26.4 if first else 28.9, 31566, circle(11), by=a, s=2.0, name="Colossal Blow", base=900)
    for t in (14.3, 22.4): [p.aoe(t + d, 31567 + i, sh, s=5.0 if not i else 0.0, name="Wave Repeater", base=600) for i, (d, sh) in enumerate(((0.0, circle(6)), (2.05, donut(6, 12)), (4.15, donut(12, 18)), (6.25, donut(18, 24))))]
    p.E(15.3, "obj", a="0.0:PIT", id=0x1EB821, x=p.X(0), z=p.Z(0), tl=1, tgt=5); p.zone(15.8, "PIT", "circle", 0, 0, 6.0, d=14.8, kills=False, hurts=80, why="what is left in the middle"); p.E(30.7, "unobj", a="0.0:PIT")
    for t, u, r, a1, a2 in ((13.4, 14.6, 13.6, 38, 78), (16.0, 18.7, 19.2, 38, 78), (20.0, 20.8, 16.2, 38, 78), (24.0, 24.8, 16.2, 38, 78), (26.0, 26.75, 19.2, 38, 78), (28.3, 29.1, 16.3, 11, 104)):
        for i, g in enumerate(groups): c = at(o + 60 * i + (a1 if i % 2 == 0 else a2 - 60), r); p.go(t, around(c, 0.5 if len(g) > 1 else 0.0, g), u, exact=True)
    for s, g in ((marked[0], groups[1]), (marked[1], groups[4])): p.stack(27.3, 31572, s, g, 6.0, base=420, name="High-powered Sniper Cannon")
    p.spread(28.4, 31571, alone, 6.0, base=260, name="Sniper Cannon")
    p.arrive(31.4, 0, 0, 0, tg=False); p.show(31.0, 31564); p.target(32.3, True); home = [(["T1"], (0, -9)), (["T2"], (3, 9)), (rest, (0, 9))]; p.camp(33.5, home, 41.2); p.go(43.8, {s: at(CLOCK[s], 10.0) for s in ALL}, 64.0, exact=True)
    # ---- Hello, World: four rounds of towers, everyone a different part in each
    p.mark(35.5, "Hello, World"); p.raid(41.3, 31573, 5.0, base=430, name="Hello, World")
    parts = p.mix(ALL); parts = [parts[2 * i:2 * i + 2] for i in range(4)]      # who starts with: Overflow, a remote tether, Synchronization, a local tether
    red = p.coin(); over_, sync_ = (UNDER, PERF) if red else (PERF, UNDER); T = [65.4 + 21 * k for k in range(4)]
    role = lambda k, r: parts[(r - k) % 4]
    F.info(31575, "Critical Overflow Bug", 190, circle(20, Centre="caster")); F.info(31574, "Critical Synchronization Bug", 330, circle(5, Centre="caster"), Split=True); F.info(31578, "Critical Underflow Bug", 130, circle(5, Centre="caster")); F.info(31579, "Critical Performance Bug", 130, circle(5, Centre="caster"))
    for a in (31576, 31577): F.info(a, "Latent Defect", 0, SINGLE)
    for a in (31585, 31586): F.info(a, "Cascading Latent Defect", 0, FULL)
    for two, prep, bug, end in ((parts[0], 3437, OVER, T[0]), (parts[2], 3436, SYNC, T[0])): p.status(41.4, two, prep, 3.0); p.status(44.4, two, bug, end - 44.4)
    for two, prep, bug in ((parts[0], 3438 if red else 3439, over_), (parts[2], 3439 if red else 3438, sync_)): p.status(41.4, two, prep, 3.0); p.status(44.4, two, bug, T[0] + 6.0 - 44.4)
    for k in range(4):
        for r, prep, line_ in ((1, 3441, 201), (3, 3503, 200)):
            two = role(k, r); p.status(41.4, two, prep, T[k] - 1.1 - 41.4); frm = T[k - 1] + 10.0 if k else 44.4; p.tether(frm, *two, line_, T[k] - 1.1 - frm); bond(p, T[k] - 1.1, *two, r == 3, 10.0)
    for k, t in enumerate(T):
        m = (p.r.randrange(8) * 45); O, R, S, L = (role(k, r) for r in range(4)); p.mark(t - 11, f"Latent Defect {k + 1}"); p.say_cast(t - 1.0, 31599, 9.0)
        if k < 3: p.status(t - 10.0, L, LATENT, 11.0); p.status(t - 10.0, R, LSYNC, 11.0)
        for i, sg in enumerate((-1, 1)):
            p.tower(t, 31583 if red else 31584, *at(m + 45 * sg, 14.5), 6.0, [O[i]], s=10.0, name="Cascading Latent Defect" if red else "Latent Performance Defect", base=60, fail=9999)
            p.tower(t, 31584 if red else 31583, *at(m + 180 + 45 * sg, 14.5), 6.0, [S[i]], s=10.0, name="Latent Performance Defect" if red else "Cascading Latent Defect", base=60, fail=9999)
            last = k == 3; b = m + 180
            p.go(t - 0.8, {O[i]: at(m + 45 * sg, 16.2), S[i]: at(b + 25 * sg, 12.7), R[i]: at(b + 11.5 * sg, 12.7), L[i]: at(m + 76 * sg, 15.7) if not last else at(b + 11.5 * sg, 10.4)}, t + 0.25, exact=True)
            if not last:
                # Each takes the next one's bug from whoever had it, then leaves them alone; the pair with the stacks parts, the other two meet.
                p.go(t + 1.9, {S[i]: at(b + 45 * sg, 14.5)}, t + 20.0, exact=True); p.go(t + 2.4, {R[i]: at(b + 45 * sg, 13.7)}, t + 3.8, exact=True)
                p.go(t + 2.2, {L[i]: at(m + 48 * sg, 15.6)}, t + 3.7, exact=True); p.go(t + 5.1, {L[i]: at(m + 24 * sg, 6.5)}, t + 20.0, exact=True)
                p.go(t + 5.2, {R[i]: at(b + 24 * sg, 6.5)}, t + 20.0, exact=True); p.go(t + 1.0, {O[i]: at(m + 45 * sg, 16.2)}, t + 20.0, exact=True)
            else: p.go(t + 3.2, {O[i]: at(m + 45 * sg, 16.2), S[i]: at(b + 45 * sg, 15.5), L[i]: at(b + 12 * sg, 4.0), R[i]: at(b + 90 * sg, 13.0)}, t + 6.3, exact=True)
    p.camp(145.5, home, 151.0); p.mark(139.0, "Critical Error"); p.raid(150.1, 31588, 8.0, base=480, name="Critical Error")
    # ---- Oversampled Wave Cannon: one on the boss, three on people, two hit by each
    p.mark(157.0, "Oversampled Wave Cannon"); right = p.coin(); q = lambda x, z: (-x if right else x, z)
    seats = p.mix(ALL); mon, non = seats[:3], sorted(seats[3:], key=["H1", "H2", "T1", "T2", "D1", "D2", "D3", "D4"].index); p.cast(171.4, 31595 if right else 31596, 10.0); p.show(171.4, 31595 if right else 31596)
    sides = [p.coin() for _ in mon]; [p.status(161.4, s, 3452 if r else 3453, 10.0) for s, r in zip(mon, sides)]
    p.go(170.5, {**{s: q(*c) for s, c in zip(mon, ((10, -11), (-11, -9), (-11, 9)))}, **{s: q(*c) for s, c in zip(non, ((1, -15.5), (15.8, -4.2), (15.8, 4.2), (9, 12), (1, 16)))}}, 171.8, exact=True)
    screen(p, 171.5, 90 if right else 270, mon[1:]); e = 270 if right else 90
    screen(p, 171.5, e, non[1:3], mon[0], sides[0]); screen(p, 171.5, 0, [non[0], mon[0]], mon[1], sides[1]); screen(p, 171.5, 180, non[3:], mon[2], sides[2])
    p.camp(176.5, home, 180.0); p.enrage(187.4, 31560, 10.0, "Ion Efflux")


# ------------------------------------------------------------------------------------------------ Blue Screen
def bluescreen(p):
    F = p.F; p.sky(0.0, 78, 0.0); p.map(0.0, 0x0A, 0x00020001); p.begin(0, 0, 0, up=False); p.leave(0.02, tg=False); p.arrive(5.6, 0, 0, 0, tg=False); p.target(6.7, True); p.camp(8.5, [(["T1"], (0, -9)), (["T2"] + rest, (0, 9))], 12.0)
    p.mark(9.0, "Wave Cannon"); p.say_cast(21.0, 31617, 5.0); q = 22.5
    order = ["T1", "D2", "D4", "H2", "T2", "D1", "H1", "D3"]; clock = {s: q + 45 * i for i, s in enumerate(order)}; east, west = order[:4], order[4:]
    for i, (a, b, c, r) in enumerate(((21.4, 26.7, 27.0, 13.8), (31.5, 36.6, 36.8, 14.0), (41.6, 46.7, 46.9, 14.0))):
        if i: p.show(a, 31618 + i)
        p.go(a - 0.8, {s: at(clock[s], r) for s in ALL}, a + 0.15, exact=True); p.aimed(a, 31614, rect(100, 6), ALL, base=230, name="Wave Cannon", keep=f"P{i}")
        for j in range(8): p.aoe(b, 31616, rect(100, 6), s=5.0, like=f"P{i}{j}", name="Wave Cannon", base=700)
        two = p.mix(west)[0], p.mix(east)[0]; p.icon(c - 8.4, two, 23)
        for on, g, w in zip(two, (west, east), (270, 90)): p.stack(c, 31615, on, g, base=640, name="Wave Cannon (shared)", shape=rect(100, 6))
        if i == 1: p.go(33.1, {s: at(clock[s], 11.0) for s in ALL}, 33.5, exact=True)
        p.go(b - 1.0, {**around(at(270, 10.2 if i == 1 else 13.8), 0.35, west), **around(at(90, 10.2 if i == 1 else 13.8), 0.35, east)}, c + 0.2, exact=True)
    for t in (29.4, 46.6): [p.aoe(t + d, 31567 + i, sh, s=5.0 if not i else 0.0, name="Wave Repeater", base=600) for i, (d, sh) in enumerate(((0.0, circle(6)), (2.0, donut(6, 12)), (4.0, donut(12, 18)), (6.05, donut(18, 24))))]
    p.go(50.2, {**around(at(270, 9.8), 0.35, west), **around(at(90, 9.8), 0.35, east)}, 53.0, exact=True); p.camp(56.0, [(["T1"], (0, -9)), (["T2"] + rest, (0, 9))], 61.0)
    p.mark(53.0, "Blue Screen"); p.cast(61.6, 31611, 8.0); F.info(31612, "Blue Screen", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(62.6, "act", a=p.helper(61.6, 62.6, 0, 0), id=31612, x=0, z=0, f=0.0)


# ------------------------------------------------------------------------------------------------ Run: Dynamis
AIM, AIM2 = 18809, 28532
def nearest(p, t, keep, seat, x, z, shape):
    """Where whoever was nearest stood as it was aimed: nothing seen or felt."""
    p.F.ranged[str(AIM2)] = dict(From="caster", Order=[0], With=[], Shuffle=False); p.F.info(AIM2, "", 0, shape, AimFirst=True)
    p.E(t, "act", a=p.helper(t - 0.3, t, x, z), id=AIM2, x=0, z=0, f=0.0, on=seat, hits=[seat], keep=keep)
def ties(p):
    if "0.0:TIES" not in p.actors: p.actors["0.0:TIES"] = dict(Base=9020, Name=p.F.boss_name, Hidden=True, First=0.0, Radius=0.0); p.E(0.0, "spawn", a="0.0:TIES", x=p.X(0), z=p.Z(0), f=180.0, tg=False, hid=True)
def hello(p, t, near, far_, where):
    """Hello, Near World and Hello, Distant World, from these two. Gives whom each should reach."""
    F = p.F; ties(p); F.info(32505, "Patch", 9999, FULL, Percent=9999.0, TankPercent=9999.0); out = set()
    for who, n, first, then in ((near, "near", 31625, 31626), (far_, "far", 33040, 33041)):
        F.info(first, "Hello, Near World" if n == "near" else "Hello, Distant World", 165, circle(8, Centre="target")); F.info(then, F.actions[str(first)]["Name"], 130, circle(4, Centre="target"))
        for aid in (first, then): F.soaks[str(aid)] = dict(Assigned=True, Count=1, Max=1, Unsoaked=9999)      # anyone else in it: that is a wipe
        p.E(t, "hello", a="0.0:TIES", who=who, n=n, id=first, val=then, par=32505, d=1.0); on = who; out.add(on)
        for hop in range(2):
            on = sorted((s for s in ALL if s != on), key=lambda s: math.dist(where[s], where[on]), reverse=n == "far")[0]; out.add(on)
        # (nobody but whoever it is on may be within eight yalms of the first, or four of the others)
    for t_, s in ((t + 0.1, near), (t + 0.1, far_)): p.unstatus(t_, s, 3442 if s == near else 3443)
    return out
def dyna(p, t, who, n):
    for s in who: n[s] = min(3, n[s] + 1); p.status(t, s, 3444, 240.0, par=n[s])
def solar(p, t, woman=False):
    a, b = (33197, 31490) if woman else (33196, 31489); p.buster(t, a, 5.0, base=700, name="Solar Ray", on="T1", r=5.0); p.buster(t + 3.2, b, 0, base=700, name="Solar Ray", on="T2", r=5.0)
    p.go(t - 0.6, {"T1": (-3.5, -7.5), "T2": (5.0, -7.5)}, t + 3.5, exact=True)
def arm(k, i): return dict(base=0x3D66 if k else 0x3D67, name="Left Arm Unit" if k else "Right Arm Unit")

def dynamis(p):
    F = p.F; F.grab = [89]; p.sky(0.0, 174, 0.0); p.map(0.0, 0x0A, 0x00020001); p.actors[BOSS]["Parts"] = 0x10; p.begin(0, 0, 0, up=False); p.target(15.6, True); n = {s: 0 for s in ALL}; ties(p)
    home = [(["T1"], (-2.5, -7.5)), (["T2"], (4.0, -7.5)), (HEALS, (0, 8.5)), (DPS, (0, 6.5))]; p.camp(13.0, home, 33.0); solar(p, 23.6); p.camp(28.8, home, 41.0)
    # ==== Delta: tied two by two, a fist behind each, arms round the wall
    D = lambda x: x + 33.0; E = p.one([1, -1]); p.mark(34.0, "Run: Dynamis (Delta)"); p.raid(40.0, 31624, 5.0, base=360, name="Run: Dynamis (Delta Version)")
    order = p.mix(ALL); X = lambda x, z: (x * E, z); p.leave(D(10.0)); eye = 1 if E == 1 else 5
    for t, v in ((10.0, 0x00020001), (26.1, 0x00800040), (28.8, 0x10000001), (43.8, 0x00080004)): p.map(D(t), eye, v)
    bt = p.enemy(D(9.8), "BD", BEETLE, "Omega", *X(-20, 0), 90 if E == 1 else 270, until=D(58.6)); fo = p.enemy(D(9.8), "FD", FINAL, "Omega", *X(20, 0), 270 if E == 1 else 90, until=D(45.5)); fade(p, D(10.2), bt, True); fade(p, D(10.2), fo, True)
    for i, near in ((0, False), (2, False), (4, True), (6, True)):
        two = order[i:i + 2]; p.tether(D(10.1), *two, 200 if near else 201, 17.9); p.status(D(10.1), two, 3503 if near else 3441, 17.9); bond(p, D(28.1), *two, near, 36.0 if near else 18.0)
    nw, fw = p.mix(order[:4])[:2]; p.status(D(10.1), nw, 3442, 44.0); p.status(D(10.1), fw, 3443, 44.0)
    p.go(D(16.0), {s: X(*c) for s, c in zip(order, ((-6, -3), (-6, 3), (-10, -7), (-10, 7), (4, -6), (4, 6), (9.5, -10), (9.5, 10)))}, D(18.6), exact=True)
    # A fist of one colour or the other behind each: every one has to meet one of the other colour.
    col = [0, 1] + p.mix([0, 1]) if p.coin() else [1, 0] + p.mix([0, 1]); far4 = [0, 1] + p.mix([0, 1]); col = col[:2] + col[2:] + far4; close, wide = list(order[:4]), list(order[4:])
    if col[0] == col[2]: close[0], close[1] = close[1], close[0]
    if col[4] == col[6]: wide[0], wide[1] = wide[1], wide[0]
    p.show(D(17.3), 31628, by=bt); pre = ((-6, -3), (-6, 3), (-10, -7), (-10, 7), (4, -6), (4, 6), (9.5, -10), (9.5, 10))
    fist = {s: p.enemy(D(18.9), f"FIST{s}", 0x3D5D if col[i] == 0 else 0x3D5E, "Rocket Punch", X(*pre[i])[0], X(*pre[i])[1] + 2.0, 0, until=D(35.2)) for i, s in enumerate(order)}
    meet = {s: X(*c) for s, c in zip(close + wide, ((-10, -3), (-10, 3), (-10, -7), (-10, 7), (8.5, -10), (8.5, 10), (9.5, -10), (9.5, 10)))}
    p.go(D(27.0), meet, D(28.5), exact=True); p.go(D(29.8), {**meet, close[2]: X(-10, -4.4), close[3]: X(-10, 4.4)}, D(30.25), exact=True)
    for s in ALL: p.drop(D(30.1), f"FI{s}", s); p.aoe(D(33.1), 31482, circle(3), s=3.0, mark=f"FI{s}", name="Explosion", base=600); p.E(D(30.6), "walk", a=fist[s], x=p.X(meet[s][0]), z=p.Z(meet[s][1]), f=0.0, s=2.5); p.E(D(33.1), "play", a=fist[s], id=31482, x=0, z=0, f=0.0)
    for a, b in ((0, 2), (1, 3)): [must(p, D(30.15), "near", g[a], g[b], 6.0, "their fists did not meet") for g in (close, wide)]
    lz = p.helper(D(28.5), D(30.2), *((0, -45) if E == 1 else (0, 45)), 180.0 if E == 1 else 0.0); lf = 180.0 if E == 1 else 0.0
    p.E(D(28.9), "cast", a=lz, id=31521, s=1.0, f=lf); F.info(31521, "Optical Laser", 2000, rect(100, 16)); p.E(D(30.2), "act", a=lz, id=31521, x=p.X(0), z=p.Z(-45 if E == 1 else 45), f=lf)
    # The arms: each turns to whoever is nearest it, and on from there. He leaps on one of the two nearest him.
    shape(p, D(28.2), BOSS, 0x31, 4); p.arrive(D(28.4), 0, 0, 180, tg=False); p.show(D(20.3), 32630, by=fo); arms = [p.enemy(D(23.3), f"DA{k}", 0x3D66 if k % 2 else 0x3D67, "Left Arm Unit" if k % 2 else "Right Arm Unit", *at(60 * k, 20), 60 * k + 180, until=D(43.6)) for k in range(6)]
    spin = [p.one([1, -1]) for _ in range(6)]; bait = {k: s for k, s in zip([(-60 * E) % 360 // 60, (-120 * E) % 360 // 60, 0, 3, (60 * E) % 360 // 60, (120 * E) % 360 // 60], close[2:] + wide)}
    for k, a in enumerate(arms):
        fade(p, D(23.5), a, True); p.icon(D(25.3), a, 156 if spin[k] == 1 else 157); nearest(p, D(35.6), f"DH{k}", bait[k], *at(60 * k, 20), rect(100, 8)); fade(p, D(41.6), a, False)
        p.E(D(35.65), "cast", a=a, id=31600, s=2.3, f=0.0, like=f"DH{k}"); p.aoe(D(38.1), 31600, rect(100, 8), by=a, like=f"DH{k}", name="Hyper Pulse", base=2000)
        for j in range(1, 6): p.aoe(D(38.1 + 0.58 * j), 31601, rect(100, 8), by=a, like=f"DH{k}", spin=20.0 * spin[k] * j, name="Hyper Pulse", base=2000)
    goes = {**{s: at(60 * k - 8.6 * spin[k], 19.2) for k, s in bait.items()}, close[0]: (0, -5.8), close[1]: (0, 6.0)}; off = {s: (lambda a, b, g: (a[0] + (b[0] - a[0]) * g, a[1] + (b[1] - a[1]) * g))(meet[s], c, min(1.0, 7.6 / math.dist(meet[s], c))) for s, c in goes.items()}
    p.go(D(32.5), off, D(32.9), exact=True); p.go(D(35.0), goes, D(35.72), exact=True)
    p.cast(D(35.5), 31527, 4.9); h = p.one([1, -1]); left = h == E; hop = close[0]; mon = p.one([s for s in close if s != hop]); mr = p.coin(); p.cast(D(40.5), 31639 if left else 31638, 9.9, by=fo); p.status(D(30.6), mon, 3452 if mr else 3453, 9.9)
    p.E(D(35.7), "act", one=True, a=BOSS, id=31528, x=0, z=0, f=0.0, on=hop, hits=[hop], gives=p.g(hop, [(VULN, 6.0)])); F.info(31528, "Beyond Defense", 640, circle(5), AimFirst=False); F.ranged["31528"] = dict(From="caster", Order=[0, 1], With=[], Shuffle=False)
    trio = [s for s in close if s != hop]; mid = {**{s: (0.5 * i - 0.5, -h * 1.0) for i, s in enumerate(trio)}, mon: (0, -3.0 * h), hop: (13 * E, -1.0 * h)}; p.go(D(38.9), {s: c for s, c in mid.items() if s in close[2:]}, D(39.2), exact=True)
    p.go(D(37.7), {**{s: c for s, c in mid.items() if s in close[:2]}, wide[0]: X(0, -12), wide[1]: X(0, 12), wide[2]: X(9, -10.5), wide[3]: X(9, 10.5)}, D(38.3), exact=True)
    corners = {wide[0]: X(-10, -12), wide[1]: X(-10, 12), wide[2]: X(10, -12), wide[3]: X(10, 12)}; p.go(D(40.1), {**{s: (0.5 * i - 0.5, -h * 1.0) for i, s in enumerate(trio)}, mon: (0, -3.0 * h), hop: (13 * E, -1.0 * h), **corners}, D(41.15), exact=True)
    side = lambda q: [s for s in wide if corners[s][1] * q > 0]; screen(p, D(40.5), 180 if h > 0 else 0, side(h)); screen(p, D(40.55), 0 if h > 0 else 180, side(-h), mon, mr)
    F.actions.pop("31529", None); F.info(31529, "Pile Pitch", 520, circle(6), AimFirst=False); F.actions["31529"]["Split"] = True; F.ranged["31529"] = dict(From="caster", Order=[0], With=[], Shuffle=False); p.E(D(41.0), "act", one=True, a=BOSS, id=31529, x=0, z=0, f=0.0, on=trio[0], hits=trio)
    # Swivel Cannon: most of the room, and the near and distant worlds in what is left.
    p.leave(D(44.0), tg=False); fade(p, D(43.5), fo, False); sw = p.one([1, -1]); Z = lambda x, z: (x * E, z * sw)      # (the safe side: south if 1)
    p.aoe(D(53.4), 31637 if sw == E else 31636, cone(60, 210), *X(-20, 0), f=0.0 if sw == 1 else 180.0, s=9.9, by=bt, name="Swivel Cannon", base=2000)
    others = [s for s in order[:4] if s not in (nw, fw)]; bad, good = (wide[0], wide[1]) if sw == 1 else (wide[1], wide[0]); a6, a7 = (wide[3], wide[2]) if sw == 1 else (wide[2], wide[3])
    last = {fw: Z(0, 19), nw: Z(0, 6.4), others[0]: Z(8.6, 16.5), others[1]: Z(9.0, 15.5), bad: Z(-10, 3.9), good: Z(-10, 10), a6: Z(14.5, 12.4), a7: Z(-19, 1.6)}
    p.go(D(50.0), {**last, bad: Z(-10, -9)}, D(50.3), exact=True); p.go(D(52.6), last, D(56.5), exact=True); got = hello(p, D(54.1), nw, fw, last); dyna(p, D(56.4), got, n); fade(p, D(56.6), bt, False)
    shape(p, D(54.0), BOSS, 0x32, 0); p.arrive(D(54.2), 0, 0, 0, tg=False); p.target(D(58.2), True); p.camp(D(60.5), [([s for s in rest if s not in (a6, a7)], (0, 7)), ([s for s in TANKS if s not in (a6, a7)], (0, -7.5))], D(61.0)); p.go(D(61.2), {a6: (2.0, 3.5), a7: (-2.0, 3.5)}, D(62.4), exact=True)
    p.camp(98.0, home, 104.0); solar(p, 105.2, True); p.camp(110.5, home, 122.0)
    # ==== Sigma: partners across from each other, six cones and two beams, thrown to the towers, the room swept, and hello
    S = lambda x: x + 112.95; p.mark(115.5, "Run: Dynamis (Sigma)"); p.raid(121.7, 32788, 5.0, base=360, name="Run: Dynamis (Sigma Version)"); A = p.r.randrange(8) * 45; distant = p.coin(); p.leave(S(11.82))
    two = p.mix(ALL); two = [two[2 * i:2 * i + 2] for i in range(4)]; L = lambda q, x, z: turn((x, z), q)
    for i, (x, y) in enumerate(two): p.icon(S(11.82), [x, y], 416 + i); p.status(S(11.82), [x, y], 3428 if distant else 3427, 31.5); p.tether(S(11.82), x, y, 222, 31.5)
    plus = p.mix(ALL)[:6]; dyna(p, S(11.9), plus, n); nw, fw = p.mix(ALL)[:2]; p.status(S(11.82), nw, 3442, 56.0); p.status(S(11.82), fw, 3443, 56.0)
    p.arrive(S(13.96), *at(A, 20), (A + 180) % 360, tg=False); bt = p.enemy(S(19.7), "BS", BEETLE, "Omega", 0, 0, (A + 180) % 360, until=S(33.0)); fade(p, S(19.93), bt, True); p.show(S(27.63), 31640, by=bt); fade(p, S(30.75), bt, False)
    fo = p.enemy(S(16.7), "FS", FINAL, "Omega", 0, 0, (A + 180) % 360, until=S(35.6)); fade(p, S(16.95), fo, True); p.say_cast(S(30.0), 31603, 8.0, by=fo); fade(p, S(33.25), fo, False)
    line_ = {}
    for i, (x, y) in enumerate(two): line_[x], line_[y] = L(A, -2, -17.6 + 2.6 * i), L(A, 2, -17.6 + 2.6 * i)
    p.go(S(17.0), line_, S(19.0)); full, half = two[:2], two[2:]      # two whole pairs marked, and one of each of the others
    slot = [full[0][0], half[1][0], full[1][1], half[0][1], full[0][1], half[1][1], full[1][0], half[0][0]]; R = 18.6 if distant else 12.5
    p.icon(S(21.9), [s for i, s in enumerate(slot) if i not in (1, 7)], 244); fan_ = {s: at(A + 45 * i, R) for i, s in enumerate(slot)}; p.go(S(29.0), fan_, S(31.2), exact=True)
    hands = []
    for k, (o, who) in enumerate(((135, slot[7]), (225, slot[1]))):
        a = p.enemy(S(11.7), f"SA{k}", 0x3D67, "Right Arm Unit", *at(A + o, 10), (A + o + 180) % 360, until=S(72.0)); fade(p, S(11.91), a, True); p.E(S(12.53), "leash", a=a, id=17, pick="far", d=18.3); hands.append(a)
        p.baited(S(30.93), 31602, rect(100, 6), ["far"], base=300, name="Hyper Pulse", by=a, stands=[who]); fade(p, S(32.98), a, False)
    p.aimed(S(31.02), 31604, cone(100, 45), [s for i, s in enumerate(slot) if i not in (1, 7)], 0, 0, base=300, name="Wave Cannon")
    def glitch(t):
        for x, y in two:
            must(p, t, "far", x, y, 34.0 if distant else 20.0, "Remote Glitch: too near" if distant else "Mid Glitch: too near")
            if not distant: must(p, t, "near", x, y, 26.0, "Mid Glitch: too far apart")
    glitch(S(30.9)); B = A + 180 * p.coin(); p.status(S(28.39), ALL, LOOPER, 18.0)
    if distant: spots = [(-19, -0.6), (0.7, -18.8), (-12.9, 13.0), (-0.7, -18.8), (12.5, 13.4), (-12.5, 13.4), (19, -0.6), (12.9, 13.0)]; ups = [((0, -17), (1, 3)), ((12.02, 12.02), (4, 7)), ((-12.02, 12.02), (2, 5)), ((17, 0), (6,)), ((-17, 0), (0,))]
    else: spots = [(-15.7, 6.5), (-6.5, -15.7), (-6.5, 15.7), (6.5, -15.7), (6.5, 15.7), (-15.4, 6.9), (15.7, 6.5), (15.4, 6.9)]; ups = [((15.706, 6.506), (6, 7)), ((-15.706, 6.506), (0, 5)), ((6.506, -15.706), (3,)), ((-6.506, -15.706), (1,)), ((6.506, 15.706), (4,)), ((-6.506, 15.706), (2,))]
    # (the way round is free: whichever has them walk least from where they stood)
    best = min(range(8), key=lambda o: sum(math.dist(fan_[slot[(i + o) % 8]], L(B, *spots[i])) for i in range(8))); who = [slot[(i + best) % 8] for i in range(8)]; dest = {who[i]: L(B, *spots[i]) for i in range(8)}
    for (x, z), sq in ups: p.tower(S(43.68), 31492 if len(sq) == 1 else 31493, *L(B, x, z), 3.0, [who[i] for i in sq], s=10.0, name="Storage Violation" + (" (two)" if len(sq) > 1 else ""), base=150, fail=9999)
    p.show(S(26.16), 32559); p.show(S(28.25), 31510); p.show(S(32.36), 32560); p.show(S(36.47), 31520); p.show(S(38.56), 31555); p.E(S(39.3), "put", a=BOSS, x=p.X(0), z=p.Z(0), f=float((B + 180) % 360), v=True, warp=True); F.knocks["31534"] = dict(Distance=13.0, From="caster", Delay=0.3, All=True); F.info(31534, "Discharger", 160, circle(100.0, Centre="caster"))
    p.go(S(39.1), {s: turn((0, -1.75), deg(*c)) for s, c in dest.items()}, S(39.85), exact=True); p.cast(S(39.75), 31534, 1.0); p.show(S(39.75), 31510); p.E(S(39.75), "act", a=p.helper(S(39.4), S(39.75), 0, 0), id=31534, x=p.X(0), z=p.Z(0), f=0.0, hits=list(ALL))
    p.go(S(42.6), dest, S(43.85), exact=True); glitch(S(43.2)); p.leave(S(42.79), tg=False)
    # The room swept from the middle by the thing behind it; she cuts it up meanwhile.
    C = p.r.randrange(8) * 45; cw = p.one([1, -1]); kind = p.one([LEGS, STAFF]); shape(p, S(45.82), BOSS, 0x31 if kind == LEGS else 0x10, 4 if kind == LEGS else 0); p.arrive(S(45.97), *at(C, 10), (C + 180) % 360, tg=False); rp = p.enemy(S(45.8), "REAR", 0x3D6B, "Rear Power Unit", 0, 0, C, until=S(67.0)); fade(p, S(45.97), rp, True); p.icon(S(47.88), rp, 156 if cw == 1 else 157); fade(p, S(66.13), rp, False)
    p.mark(S(46.0), "Rear Lasers"); W = lambda x, z: turn((-x * cw, z), C)      # (written for it turning the other way)
    p.aoe(S(57.97), 31631, rect(50, 12), *at(C + 180, 25), f=float(C), s=3.0, name="Rear Lasers", base=2000); p.E(S(57.97), "play", a=rp, id=31631, x=0, z=0, f=float(C))      # (drawn ahead of whoever casts it: from behind, for both ways)
    for j in range(1, 14): f = float((C + 9 * j * cw) % 360); p.E(S(57.97 + 0.585 * j) - 0.03, "turn", a=rp, f=f); p.aoe(S(57.97 + 0.585 * j), 31632, rect(50, 12), *at(f + 180, 25), f=f, name="Rear Lasers", base=2000); p.E(S(57.97 + 0.585 * j), "play", a=rp, id=31632, x=0, z=0, f=f)
    rest_ = p.mix([s for s in ALL if s not in (nw, fw)]); hb, J = rest_[:2], rest_[2:]; seatW = {hb[0]: (-13.5, -13.7), J[0]: (0, -19.3), hb[1]: (13.5, -13.7), J[1]: (19.3, -0.4), J[2]: (18.5, 5), J[3]: (0, 19.3), nw: (9.8, 0), fw: (0, 9.8)}
    up = [hb[0], J[0], hb[1]]; down = [s for s in ALL if s not in up]; p.go(S(56.3), {**around(W(7.4, -16.4), 0.4, up), **around(W(-7.4, 16.4), 0.4, down)}, S(58.4), exact=True)
    if kind == LEGS:
        p.show(S(61.15), 31530); p.go(S(60.5), {**around(W(2.0, -17.8), 0.4, up), **around(W(-2.0, 17.8), 0.4, down)}, S(61.25), exact=True)
        for i, o in enumerate((1, -1)): p.aoe(S(61.15), 31531 + i, rect(80, 36), *local(C, 22.0 * o, -50.0), f=(C + 180) % 360, s=1.5, name="Superliminal Steel", base=2000)
    else: p.aoe(S(61.15), 31533, cross(100, 10), by=BOSS, f=(C + 180) % 360, s=1.5, name="Optimized Blizzard III", base=2000); p.go(S(60.5), {**around(W(7.4, -16.4), 0.4, up), **around(W(-7.4, 16.4), 0.4, down)}, S(61.25), exact=True)
    for k, (a, o, who_) in enumerate(((hands[0], (-14.14, 14.14), hb[1]), (hands[1], (14.14, 14.14), hb[0]))):
        x, z = W(*o); p.E(S(45.7), "put", a=a, x=p.X(x), z=p.Z(z), f=deg(-x, -z), v=True, warp=True); fade(p, S(45.97), a, True); p.E(S(46.59), "leash", a=a, id=17, pick="far", d=21.3); p.baited(S(67.97), 31602, rect(100, 6), ["far"], base=300, name="Hyper Pulse", by=a, stands=[who_]); fade(p, S(70.05), a, False)
    end = {s: W(*c) for s, c in seatW.items()}; p.go(S(65.7), {**end, **{s: W(*at(*c)) for s, c in ((J[1], (114, 17)), (J[2], (107, 18)), (nw, (135, 10)), (hb[1], (28, 18.5)))}}, S(65.9), exact=True); p.go(S(67.3), end, S(70.2), exact=True); got = hello(p, S(67.8), nw, fw, end); dyna(p, S(70.0), got, n); p.leave(S(64.21), tg=False); shape(p, S(66.26), BOSS, 0x32, 0); p.arrive(S(69.38), 0, 0, 0, tg=False); p.target(S(72.46), True)
    p.camp(188.0, home, 192.0); solar(p, 194.3, True); p.camp(200.0, home, 212.0)
    # ==== Omega: two and two of them, twice over, with cones from the middle; hello with monitors, hello with tethers
    O = lambda x: x + 204.55; p.mark(204.6, "Run: Dynamis (Omega)"); p.raid(210.7, 32789, 5.0, base=360, name="Run: Dynamis (Omega Version)"); dyna(p, O(9.2), ALL, n); dyna(p, O(9.25), p.mix(ALL)[:4], n)
    q1 = p.one(INTER); q2 = (q1 + p.one([90, 270])) % 360; front = p.coin(); picks = p.r.sample([(m, f) for m in (SWORD, SHIELD) for f in (STAFF, LEGS)], 2); fo = p.enemy(O(11.1), "FO", FINAL, "Omega", 0, 0, 0, until=O(47.1), scale=0); fade(p, O(11.34), fo, True); p.say_cast(O(23.48), 31643 if front else 31644, 8.0, by=fo); p.show(O(27.54), 31608 if front else 31607, by=fo)
    for k, (q, (m, f), t, axis) in enumerate(((q1, picks[0], O(24.5), 0 if front else 90), (q2, picks[1], O(28.5), 90 if front else 0))):
        came = O(11.35) + 3.95 * k; fa = p.enemy(came - 0.3, f"OF{k}", 0x3D6A, "Omega-F", *at(q, 10), (q + 180) % 360, until=O(33.8), parts=0x31 if f == LEGS else 0x10); ma = p.enemy(came - 0.3, f"OM{k}", 0x3D69, "Omega-M", *at(q + 180, 10), q, until=O(33.8), parts=0x31 if m == SHIELD else 0x10)
        for who_, kind in ((fa, f), (ma, m)): reshape(p, came - 0.2, who_, kind); fade(p, came, who_, True); fade(p, O(31.63), who_, False)
        doubles(p, t, q, m, f, fa, ma)
        for o in (0, 180): p.aoe(t + 0.15, 31609, cone(100, 120), f=float((axis + o) % 360), s=1.0, name="Diffuse Wave Cannon", base=2000)
        c = next(c for c in (q + 45, q - 45) if (c - axis) % 180 == 90); c, r = {(LEGS, SWORD): (c, 2.7), (LEGS, SHIELD): (c + 180, 2.7), (STAFF, SWORD): (c + 180, 17.0), (STAFF, SHIELD): (c + 180, 10.0)}[f, m]
        p.go(t - 0.55, around(at(c, r), 0.35, ALL), t + 0.25, exact=True)
    p.leave(O(31.6)); ones = p.mix(ALL); nw, fw, nw2, fw2 = ones[:4]; p.status(O(9.2), [nw, nw2], 3442, 32.0); p.status(O(9.2), [fw, fw2], 3443, 32.0); p.status(O(9.2), [nw, fw], 3004, 32.0); p.status(O(9.2), [nw2, fw2], 3005, 50.0); [p.status(O(9.3), s, i, 50.0) for s, i in ((nw2, 3442), (fw2, 3443))]
    m0, m1, *J = p.mix([s for s in ALL if s not in (nw, fw)]); lft = p.coin(); V = lambda x, z: (x if lft else -x, z); p.mark(O(31.7), "Hello, World and monitors"); p.cast(O(41.6), 31639 if lft else 31638, 9.9, by=fo); fade(p, O(44.81), fo, False)
    end = {nw: V(9.6, 0), fw: V(0.2, -10), m0: V(-10.4, -10), m1: V(-10.4, 10), J[0]: V(0.2, -19.2), J[1]: V(18.9, -3.6), J[2]: V(18.6, 4.6), J[3]: V(0.2, 19.2)}; p.go(O(40.6), end, O(43.6), exact=True); got = hello(p, O(41.25), nw, fw, end); screen(p, O(41.8), 270 if lft else 90, [m0, m1]); dyna(p, O(43.4), got, n)
    G = p.one(CARD); p.mark(O(44.5), "Blaster"); bt = p.enemy(O(41.0), "BO", BEETLE, "Omega", *at(G, 20), (G + 180) % 360, until=O(63.0)); fade(p, O(41.29), bt, True); p.cast(O(57.5), 32374, 11.9, by=bt); p.show(O(57.53), 31641, by=bt); fade(p, O(60.65), bt, False); F.info(32373, "Blaster", 420, circle(15, Centre="target"))
    pool = p.mix([s for s in ALL if s not in (nw2, fw2)]); tie, free = pool[:2], pool[2:]; held = p.mix(free)[:2]; end = {s: turn(c, G) for s, c in zip([nw2, fw2] + tie + free, ((0, 9.6), (9.6, 0), (-9.5, -16.3), (9.5, -16.3), (-18.9, 0), (-3.8, 18.6), (4.4, 18.5), (18.9, 0)))}
    p.go(O(48.5), {**{s: turn((0, 0.6 * i - 1.5), G) for i, s in enumerate([s for s in ALL if s not in held])}, held[0]: turn((-6, -7), G), held[1]: turn((6, -7), G)}, O(49.5))
    for i in (0, 1):
        k = f"{bt}#{i + 1}"; p.tether(O(45.35), k, held[i], 89, 12.3); p.E(O(57.55), "lock", a=k, on=tie[i], link=f"BO{i}", id=89, d=0.5); p.E(O(57.62), "act", a=bt, id=32373, x=0, z=0, f=0.0, on=tie[i], hits=[tie[i]], link=f"BO{i}")
        p.go(O(56.2), {tie[i]: end[tie[i]]}, O(61.8), exact="take:" + k); p.go(O(55.8), {held[i]: end[held[i]]}, O(61.8), exact="leave:" + k)
    p.go(O(56.2), {s: c for s, c in end.items() if s not in tie + held}, O(61.8), exact=True); got = hello(p, O(59.27), nw2, fw2, end); dyna(p, O(61.4), got, n)
    p.arrive(O(59.5), 0, 0, 0, tg=False); p.target(O(63.59), True); p.camp(271.0, home, 274.0); solar(p, 276.8, True); p.camp(283.0, home, 293.0)
    p.mark(287.0, "Blind Faith"); p.cast(298.5, 31623, 10.0); F.info(32626, "Blind Faith", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(299.6, "act", a=p.helper(298.4, 299.6, 0, 0), id=32626, x=0, z=0, f=0.0)


# ------------------------------------------------------------------------------------------------ Alpha Omega
def weave(p, t0, start, blasts, baits, first=None, end=None, small=6.0):
    """All eight together through blasts that march across the room while what lands on them is left behind: [(t, x, z, r)], and when
    each puddle is aimed (it lands three seconds on). Gives where to be, and when."""
    r = p.r; step = 0.94; T = [t0 + step * i for i in range(int((max([b[0] for b in blasts] + [q + 3.0 for q in baits]) - t0) / step + 1.95))]
    beam = [(0.0, [start])]; aim = {min(range(len(T)), key=lambda i: abs(T[i] - q)): q for q in baits}
    for i in range(1, len(T)):
        due = [(x, z, w, t) for t, x, z, w in blasts if T[i - 1] - 0.05 < t <= T[i] + 0.12]; land = [k for k, q in aim.items() if T[i - 1] - 0.05 < q + 3.0 <= T[i] + 0.12]; new = {}
        for cost, way in beam:
            x0, z0 = way[-1]
            for d, h in [(0.0, 0)] + [(5.0, 22.5 * h) for h in range(16)] + [(2.6, 45 * h) for h in range(8)]:
                dx, dz = at(h, d); x, z = x0 + dx, z0 + dz
                if math.hypot(x, z) > 17.6: continue
                # (they set off with just time to get there)
                def then(u): g = 1.0 if d < 0.01 else max(0.0, min(1.0, 1.0 - 6.3 * (T[i] - 0.2 - u) / d)); return (x0 + dx * g, z0 + dz * g)
                if any(math.dist(then(u + j), (a, b)) < w + 1.0 for a, b, w, u in due for j in (-0.24, -0.1, 0.06, 0.2)): continue
                if any(math.dist(then(aim[k] + 3.0 + j), way[k]) < small + 1.1 for k in land if k < len(way) for j in (-0.24, -0.1, 0.06, 0.2)): continue
                c = cost + 0.4 * d + 0.10 * math.hypot(x, z) + r.random() * 1.5; key = (round(x / 1.5), round(z / 1.5), round(way[-1][0] / 3), round(way[-1][1] / 3))
                if key not in new or c < new[key][0]: new[key] = (c, way + [(x, z)])
        beam = sorted(new.values(), key=lambda v: v[0])[:500]
        if not beam: return None
    way = min(beam, key=lambda v: v[0] + (9 * math.dist(v[1][-1], end) if end else 0))[1]; return list(zip(T, way)), [(T[k], way[k]) for k in sorted(aim)]

def alpha(p):
    F = p.F; p.sky(0.0, 175, 0.0); p.map(0.0, 0x0A, 0x00020001); p.begin(0, 0, 0, up=False); p.target(9.7, True); U = lambda x: x - 1145.0
    home = [(["T1"], (-4.5, -9)), (["T2"], (6.5, -9)), (HEALS, (0, 10.5)), (DPS, (0, 9))]; p.camp(8.0, home, 20.0)
    def big(t, aid, s, name): p.E(t - 9.0, "lbfull"); p.E(t - 2.6, "lb"); p.raid(t, aid, s, base=1000, name=name); F.actions[str(aid)]["Covered"] = 0.2
    def gale(t):
        for u in (t, t + 3.1 + 0.1): p.show(u - 0.9, 31747); p.buster(u, 32223, 0, base=300, name="Flash Gale", on="T1", r=5.0, icon=None); p.buster(u + 0.02, 32223, 0, base=300, name="Flash Gale", on="T2", r=5.0, icon=None)
        p.camp(t - 0.6, home, t + 3.5)
    def arrow(t, solve_to):
        """Cosmo Arrow: three lines each way, from the middle out or from the edges in, and what comes off each marches on."""
        p.say_cast(t, 31650, 6.0); inner = p.coin(); lines = [(-15 if inner else 0, False), (15, not inner), (0 if inner else -15, True)]; now = []
        def lay(u, off, aid, width, s, n):
            for x, z, f in ((-20, off, 90.0), (off, -20, 180.0)): p.aoe(u, aid, rect(40.0 if aid == 31651 else 100.0, width), x, z, f=f, s=s, name="Cosmo Arrow", base=900)
        for off, early in lines: lay(t + (2.0 if early else 4.0), off, 31651, 10, 8.0, 0)
        def off_(early): return [(l + 7.5 * d, d) for l, e in lines if e == early for d in (1, -1) if abs(l + 7.5 * d) <= 20]
        for k in range(7):
            now = [(l + 5 * d, d) for l, d in now if abs(l + 5 * d) <= 20]
            if k == 0: now = off_(True)
            if k == 1: now += off_(False)
            for l in sorted({l for l, _ in now}): lay(t + 4.0 + 2.0 * k, l, 31652, 5, 0.0, 1)
        p.solve(t + 1.5, solve_to)
    def dive(t):
        p.cast(t, 31654, 5.6); F.info(31655, "Cosmo Dive", 700, circle(8), AimFirst=False); F.info(31656, "Cosmo Dive (shared)", 900, circle(6), AimFirst=False); F.actions["31656"]["Split"] = True; F.ranged["31655"] = dict(From="caster", Order=["near", "near"], With=[], Shuffle=False); F.ranged["31656"] = dict(From="caster", Order=["far"], With=[], Shuffle=False); lead = p.one(rest)
        for s in TANKS: p.E(t + 2.4, "act", one=True, a=BOSS, id=31655, x=0, z=0, f=0.0, on=s, hits=[s])
        p.E(t + 2.45, "act", one=True, a=BOSS, id=31656, x=0, z=0, f=0.0, on=lead, hits=[lead] + [s for s in rest if s != lead]); p.go(t + 1.9, {"T1": (-6.0, -4.5), "T2": (6.0, -4.5), **around((0, 12.5), 0.6, [s for s in rest if s != lead]), lead: (0, 13.6)}, t + 2.6, exact=True)
    def cannon(t, start, end):
        """Unlimited Wave Cannon: four lines of blasts right across, one after another round the room, and puddles under everybody."""
        p.say_cast(t, 31660, 5.0); aims = [t + 5.0 + 1.88 * i for i in range(6)]
        for _ in range(12):
            a, w = p.r.randrange(8) * 45, p.one([1, -1]); blasts = [(t + 7.0 + 1.0 * k + 1.1 * i, *at(a + 45 * w * k, 24.0 - 8.0 * i), 8.0) for k in range(4) for i in range(7)]
            if found := weave(p, t + 5.0 - 0.94 * 5, start, blasts, aims, end=end): break
        else: p.warn.append("caught: no way through the blasts"); return
        way, left = found
        for n, (u, x, z, _) in enumerate(blasts): i, k = n % 7, n // 7; p.aoe(u, 31661 if not i else 31662, circle(8), x, z, f=float((a + 45 * w * k + 180) % 360), s=12.0 if not i else 0.0, name="Wave Cannon", base=900)
        for i, ((b, _), q) in enumerate(zip(left, aims)):
            for s in ALL: p.drop(b, f"WP{int(t)}{i}{s}", s); p.aoe(q + 3.0, 31663, circle(6), s=2.95, mark=f"WP{int(t)}{i}{s}", name="Wave Cannon", base=500)
        for i, (u, (x, z)) in enumerate(way): p.go(u - 0.2, around((x, z), 0.45, ALL), u + 0.02, exact=True)
    def proteans(t, free=True):
        one, two = p.mix(p.role()); p.cast(t + 7.9, 31657, 10.9); [p.aimed(u, 31659, rect(100, 8), g, base=280, name="Wave Cannon") for u, g in ((t, one), (t + 2.0, two))]
        lead = p.one(rest); p.stack(t + 8.3, 31658, lead, ALL, base=1700, name="Wave Cannon (wild charge)", shape=rect(100, 8), by=BOSS); p.E(t + 8.28, "must", n="lead", a=BOSS, text="was first in line for the wild charge")
        p.go(t + 7.6, {**around((0, 9.0), 0.6, TANKS), **around((0, 12.0), 0.8, [s for s in rest if s != lead]), lead: (0, 12.6)}, t + 8.5, exact=True)
        if free: p.go(t - 0.6, {s: at(CLOCK[s], 12.0) for s in ALL}, t + 2.15, exact=True)
    p.mark(13.5, "Cosmo Memory"); big(U(1167.8), 31649, 6.0, "Cosmo Memory"); gale(U(1172.8))
    p.mark(U(1175.5), "Cosmo Arrow and Cosmo Dive"); arrow(U(1182.2), U(1198.3)); dive(U(1196.9)); gale(U(1207.0))
    p.mark(U(1209.8), "Unlimited Wave Cannon"); cannon(U(1215.4), (0, 9.0), (0, 2.0)); proteans(U(1236.0)); gale(U(1249.3))
    p.mark(U(1252.0), "Cosmo Arrow and Wave Cannon"); arrow(U(1258.7), U(1272.9)); proteans(U(1269.9), False); gale(U(1283.2))
    p.mark(U(1286.0), "Unlimited Wave Cannon and Cosmo Dive"); cannon(U(1291.7), (0, 9.0), (0, 8.0)); dive(U(1310.0)); gale(U(1320.1))
    # ---- Cosmo Meteor: out of the puddles, spread and spread again, comets and meteors to break, three flares
    m = U(1331.6); p.mark(m - 6.0, "Cosmo Meteor"); p.say_cast(m, 31664, 5.0); p.go(m - 0.4, around((0, 2), 0.6, ALL), m + 0.15, exact=True)
    for s in ALL: p.drop(m + 0.1, f"CM{s}", s); p.aoe(m + 4.0, 31666, circle(10), s=3.9, mark=f"CM{s}", name="Cosmo Meteor", base=700)
    first, then = p.role(); ring = {s: at(22.5 + 45 * i, 15.6) for i, s in enumerate([x for pr in zip(first, then) for x in pr])}; p.go(m + 3.5, ring, m + 12.4, exact=True)
    for t, g in ((5.1, first), (6.1, then), (11.1, first), (12.1, then)): p.spread(m + t, 32699, g, 5.0, base=230, name="Cosmo Meteor")
    comets = [p.enemy(m + 4.6, f"CC{i}", 0x3D6F, "Cosmo Comet", *at(45 * i, 9.5), 180, hp=0.04, add=True) for i in range(8)]; stones = [p.enemy(m + 4.6, f"BM{i}", 0x3D6E, "Cosmo Meteor", *at(120 * i + 60, 12.5), 180, hp=0.2, add=True) for i in range(3)]
    for a in comets + stones: p.target(m + 4.65, False, a); p.target(m + 7.7, True, a)
    F.info(31669, "Cosmo Meteor (not broken in time)", 9999, FULL, Percent=9999.0, TankPercent=9999.0)
    for a in comets: p.E(m + 15.6, "act", a=a, id=31669, x=0, z=0, f=0.0)
    for a in stones: p.E(m + 25.4, "act", a=a, id=31669, x=0, z=0, f=0.0)
    flare = p.mix(rest)[:3]; five = [s for s in ALL if s not in flare]; p.icon(m + 15.0, flare, 346); lead = p.one([s for s in five if s not in TANKS]); F.info(31668, "Cosmo Meteor (flare)", 230, circle(100, Centre="target"), Falloff=20.0, FarPercent=15.0)
    p.go(m + 22.5, {**around((0, -14.0), 0.7, five), **{s: at(o, 18.7) for s, o in zip(flare, (250, 180, 110))}}, m + 23.3, exact=True); p.stack(m + 23.1, 31667, lead, five, 6.0, base=560, name="Cosmo Meteor (shared)"); p.show(m + 24.1, 31665)
    for s in flare: p.E(m + 23.1, "act", a=p.helper(m + 22.8, m + 23.1, 0, 0, on=s), id=31668, x=0, z=0, f=0.0, on=s, hits=list(ALL))
    # ---- everyone's last: twice over what no party lives through on its own
    p.camp(m + 28.0, home, m + 60.0); p.mark(U(1361.0), "Magic Number"); big(U(1366.7), 31670, 5.0, "Magic Number"); p.E(U(1368.5), "lb", n="heal"); big(U(1382.8), 31670, 5.0, "Magic Number"); p.E(U(1384.5), "lb", n="heal")
    p.mark(U(1404.0), "Enrage"); p.enrage(U(1421.9), 31648, 16.0, "Run: Dynamis")


PARTS = [(FIGHT, beetle), (FIGHT.part("Omega-M and Omega-F", M, "Omega-M", 149.5, start=(-5, -4), auto=31742, hp=22.0), pair),
         (FIGHT.part("Omega, Hello World", 0x3D65, "Omega", 189.5, start=(0, 0), auto=31744, hp=42.0), final),
         (FIGHT.part("Blue Screen", 0x3D65, "Omega", 64.0, start=(0, 0), auto=0, hp=15.0), bluescreen),
         (FIGHT.part("Run: Dynamis", 0x3D68, "Omega-M", 301.0, start=(0, 0), auto=31746, hp=36.0), dynamis),
         (FIGHT.part("Alpha Omega", 0x3D6D, "Alpha Omega", 279.0, start=(0, 0), auto=0, hp=58.0), alpha)]
FIGHT.part_name, FIGHT.killed = "Omega", True
