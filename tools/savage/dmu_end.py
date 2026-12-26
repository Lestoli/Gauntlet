"""The end of Dancing Mad (Ultimate): Kefka with Chaos and Neo Exdeath ("Kefka Says"), and Kefka's last form.

When things happen, who does them, what they leave on whom, how the floor changes and how hard it hits: a recorded clear
(June 2026). Shapes and what each lie turns round: BossMod, cactbot and the simulator's own scenarios of these. Nothing
of where anyone stood is used. What none of them say is guessed and is listed in NOTES.md.
Not built by itself: tools/dmu_script.py plays it after the phases it writes.
"""
from lib import *

FIGHT = Fight("dmu_end", "Dancing Mad (Ultimate), the end", 1363, 0x482B, "Kefka", 134.0, radius=20.0, auto=49746, auto_base=190, auto_every=3.04, start=(0, 0), hp=31.0)
FIGHT.taken, FIGHT.harder = 1.0, 1.35      # what the clear's numbers come to before anyone's defence, and more of it at a time than the others ask
rest = HEALS + DPS; OUT, BACK, SHOWN = 7737, 7747, 4561
LIES, SHRIEK, BOLT, WATER, BOMB, ENTROPY, FLUID = 2056, 5543, 5544, 5545, 5546, 5547, 5548
CHARGE, ICED, SPARKED = 1482, 1484, 1485; FIELD = 454
FIRE, ICE, THUNDER = 2902, 2903, 2998
FULL = circle(100.0, Centre="caster"); SELF = 0x40000000


def around(c, r, seats): return {s: (c[0] + at(360 / len(seats) * i, r)[0], c[1] + at(360 / len(seats) * i, r)[1]) for i, s in enumerate(seats)}
def ctl(p, t, who, *q): p.E(t, "ctl", a=who, c=q[0], p=list(q[1:]) + [0] * (5 - len(q)))
def spun(d): return max(1, int(round((((180 - d) / 360) % 1.0) * 65535)))      # the way an object faces, as the game writes it
def nothing(F, aid, name, shape): F.info(aid, name, 0, shape)


# ------------------------------------------------------------------------------------------------ Kefka Says
CONES = (45, 135, 225, 315); LANES = (-15, -5, 5, 15)

def lanes(way, off):
    """The two lines that hit: 40 long and 10 wide, side by side, every other one; way: which diagonal they run along."""
    return [(rect(40, 10), *[a + b for a, b in zip(at(way + 180, 20.0), at(way + 90, k))], way) for i, k in enumerate(LANES) if i % 2 == off]

def cones(off): return [(cone(40, 90), 0.0, 0.0, q) for i, q in enumerate(CONES) if i % 2 == off]


def says(p):
    F = p.F; r = p.r; NX, CH = "0.0:NX", "0.0:CH"
    p.sky(0.0, 174, 0.0); p.map(0.0, 0, 0x04000200); p.map(0.0, 19, 0x00080004); p.begin(0, 0, 0, up=False)
    ctl(p, 1.12, BOSS, 407, BACK); p.target(3.1, True)
    home = [(["T1"], (0, -7)), (["T2"], (4, -5)), (rest, (0, 6.5))]
    p.camp(5.0, home, 16.8); p.mark(6.0, "Kefka Says"); p.say_cast(13.28, 49884, 5.0)
    for a, base, nm, q, how in ((NX, 0x4C36, "Neo Exdeath", 45, SHOWN), (CH, 0x4C33, "Chaos", 315, BACK)):
        x, z = at(q, 20.0 if a == NX else 18.0); p.enemy(13.15, a[4:], base, nm, x, z, (q + 180) % 360, radius=0.0); ctl(p, 13.28, a, 407, how)
    p.show(16.44, 50173)
    lie = lambda t, who, true, base: p.E(t, "status", who=who, id=LIES, d=0.0, par=base + (1 if true else 0))

    # ---- Mystery Magic: a cone two ways and every other lane, each as it is shown or the other way about
    def ice(t, true, off, own=None):
        if own: p.say_cast(t, 47765, 5.0)
        for i, q in enumerate(CONES):
            hot = i % 2 == off
            if hot: p.aoe(t, 47768 if true else 47774, cone(40, 90), f=q, s=5.0, base=900, name="Blizzard III Blowout")
            elif not true: p.aoe(t, 47771, cone(40, 90), f=q, s=5.0, base=0, name="Blizzard III Blowout (shown)")
    def bolt(t, true, off, way, own=None):
        if own: p.say_cast(t, 50654, 5.0)
        for i, k in enumerate(LANES):
            a, b = at(way + 180, 20.0), at(way + 90, k); x, z = a[0] + b[0], a[1] + b[1]
            if i % 2 == off: p.aoe(t, 47775 if true else 47777, rect(40, 10), x, z, way, s=5.0, base=900, name="Thrumming Thunder III")
            elif not true: p.aoe(t, 47776, rect(40, 10), x, z, way, s=5.0, base=0, name="Thrumming Thunder III (shown)")
    roll = lambda: dict(it=p.coin(), io=r.randrange(2), bt=p.coin(), bo=r.randrange(2), way=p.one([135, 225]))
    M = [roll() for _ in range(5)]
    def hazards(m, i=True, b=True): return ([(s, x, z, f) for s, x, z, f in cones(m["io"])] if i else []) + ([(s, x, z, f) for s, x, z, f in lanes(m["way"], m["bo"])] if b else [])
    def spot(m, near=(0.0, 3.0), size=8.0, bad=None, grow=1.7, **k): return clear(hazards(m, **k), near, size, step=0.5, grow=grow, bad=bad)
    for m, t in zip(M, (22.87, 37.81, 52.95)):
        p.mark(t - 5.2, "Mystery Magic"); p.icon(t - 5.1, BOSS, 676 if m["it"] else 675); p.icon(t - 5.1, BOSS, 678 if m["bt"] else 677); p.say_cast(t, 47764, 5.0); ice(t, m["it"], m["io"]); bolt(t, m["bt"], m["bo"], m["way"])
        p.go(t - 0.6, around(spot(m), 0.6, ALL), t + 0.15, exact=True); p.camp(t + 3.4, home, t + 5.0)

    # ---- Grand Cross three times, Inferno and Tsunami between: what each leaves comes later, some of it the other way about
    first = p.coin(); true = {1: p.coin(), 2: p.coin(), 3: p.coin(), 4: p.coin()}
    W1 = p.mix(SUP) + p.mix(DPS); W2 = []
    for g in (W1[:4], W1[4:]): W2 += p.mix(g[2:]) + p.mix(g[:2])
    p.mark(18.0, "Grand Cross")
    def cross_(t, k, hit): lie(t - 0.08, NX, true[k], 1121); p.raid(hit, 47892, hit - t, base=320, name="Grand Cross", by=NX); p.unstatus(t + 10.3, NX, LIES)
    cross_(18.33, 1, 27.26); cross_(33.20, 2, 42.18); cross_(48.09, 3, 57.12)
    d = 51.0 if first else 76.0
    for i, s in enumerate(W1):
        k = i % 4
        if k == 0: p.status(27.26, s, SHRIEK, 60.0)
        p.status(27.26, s, (BOMB, BOMB, BOLT, WATER)[k], (51.0, 76.0, d, d)[k])
    d = 61.0 if first else 36.0
    for i, s in enumerate(W2):
        k = i % 4
        if k == 0: p.status(42.18, s, SHRIEK, 69.0)
        p.status(42.18, s, (BOMB, BOMB, BOLT, WATER)[k], (61.0, 36.0, d, d)[k])
    early = p.coin(); flames, spray = p.coin(), p.coin()      # Inferno first, or Tsunami; whether each means it
    for t, hit, inferno, given in ((23.44, 32.43, early, 32.95), (38.31, 47.29, not early, 49.09)):
        ok = flames if inferno else spray; lie(t - 0.08, CH, ok, 1119); own, all_ = (47902, 47904) if inferno else (47903, 47905)
        h = p.helper(t - 0.3, hit, 0, 0); p.E(t, "cast", a=h, id=all_, s=8.7, f=180.0); p.say_cast(hit, own, 9.0, by=CH)
        F.info(all_, "Inferno" if inferno else "Tsunami", 320, FULL); p.E(hit, "act", a=h, id=all_, x=0, z=0, f=0.0, hits=list(ALL))
        p.status(given, ALL, ENTROPY if inferno else FLUID, 94.1 - given if inferno else 117.0 - given)
    ctl(p, 50.38, CH, 407, OUT); p.E(52.2, "gone", a=CH)
    # Wounded white or black, with Beyond Death or an Allagan Field on top: the first has to be hit by its own colour, the second by the other.
    white = {s: p.coin() for s in ALL}; dead = [s for g in (p.mix(SUP), p.mix(DPS)) for s in g[:2]]; T = true[3]
    marks = lambda s: ((5541 if white[s] else 5542) if T else (4887 if white[s] else 4888), (1382 if T else 5464) if s in dead else FIELD)
    for s in ALL: p.status(58.55, s, marks(s)[0], 0.0); p.status(58.55, s, marks(s)[1], 15.0)

    # ---- Flood of Naught
    p.mark(56.0, "Flood of Naught"); p.say_cast(59.18, 50516, 3.0); ctl(p, 59.95, BOSS, 63, 4); q = 45 * r.randrange(8); nx, nz = at(q, 20.0); face = (q + 180) % 360
    ctl(p, 60.13, NX, 407, OUT); p.E(62.09, "put", a=NX, x=p.X(nx), z=p.Z(nz), f=float(face), v=True, warp=True); ctl(p, 62.24, NX, 407, SHOWN)
    right = p.coin()      # the white one on his right
    lie(64.15, NX, true[4], 1121); p.say_cast(69.22, (50066 if right else 50067) if true[4] else (50082 if right else 50081), 5.0, by=NX, f=face); p.unstatus(71.0, NX, LIES)
    side = lambda own_right: at(face + (90 if own_right else -90), 9.5)
    takes = {s: white[s] == (s in dead) for s in ALL}      # who takes the white one
    for col, aid, nm in ((True, 50068, "White Antilight"), (False, 50069, "Black Antilight")):
        on_right = right == col; dx, dz = side(on_right); mine = [s for s in ALL if takes[s] == col]
        p.aoe(69.77, aid, rect(47, 21), nx + dx, nz + dz, face, s=5.5, base=95, name=nm, dd=False, hits=mine)
        p.E(69.75, "must", n="side", hits=mine, x=p.X(0), z=p.Z(0), f=float((face + (90 if on_right else -90)) % 360), text=f"hit by the wrong Antilight with {'Beyond Death or an Allagan Field' if mine else ''}")
        p.go(69.0, around(tuple(0.62 * v for v in (dx, dz)), 1.1, mine), 69.9, exact=True)
        for s in mine: p.unstatus(69.95, s, marks(s)[0]); p.status(69.97, s, 5541 if col else 5542, 3.6)
    p.aoe(69.77, 50070, rect(48, 2), nx, nz, face, s=5.5, base=2000, name="Edge of Death")
    for s in dead: p.unstatus(69.95, s, marks(s)[1])
    ctl(p, 72.39, NX, 407, OUT); p.E(74.2, "gone", a=NX); p.show(72.94, 50517); ctl(p, 73.81, BOSS, 63, 0)
    nothing(F, 47900 if T else 47901, "Death Surge", FULL)
    for s in ALL:
        if s not in dead: p.unstatus(73.5, s, FIELD); p.E(73.61, "act", a=p.helper(73.3, 73.6, 0, 0, on=s), id=47900 if T else 47901, x=0, z=0, f=0.0)

    # ---- What was left on them, the short ones and the long ones: lightning and water, one alone and one shared by three; bombs
    def lit(t, W, ok, m=None):
        """Lightning is for one alone and water for three, or the other way about. m: the cones that come right after."""
        for g, (three, one_) in ((W[:4], (0, 270)), (W[4:], (180, 90))):
            many, lone = (g[3], g[2]) if ok else (g[2], g[3]); them = [g[0], g[1], many]
            def place(c): return at(c + (14 * next(s_ for s_ in (1, -1) if (int((c + 45 * s_) % 360) // 90) % 2 != m["io"]) if m else 0), 10.0)
            p.stack(t, 47898 if ok else 47897, many, them, 8.0, base=690, name="Death Wave" if ok else "Death Bolt"); p.spread(t, 47896 if ok else 47899, [lone], 8.0, base=290, name="Death Bolt" if ok else "Death Wave")
            where[t].update({**around(place(three), 0.6, them), lone: place(one_)})
        for s in ALL: p.unstatus(t, s, BOLT); p.unstatus(t, s, WATER)
    where = {78.29: {}, 103.36: {}}; short, long_ = (W1, W2) if first else (W2, W1); ok1, ok2 = (true[1], true[2]) if first else (true[2], true[1])
    p.mark(75.0, "Mana Charge"); p.say_cast(78.09, 47780, 3.0); p.E(78.89, "status", who=BOSS, id=CHARGE, d=0.0); lit(78.29, short, ok1); lit(103.36, long_, ok2, M[3])
    nothing(F, 47893, "Death Bomb", SINGLE)
    def bombs(t, W, ok, w):
        """Not a step with a real one as it runs out, and never still with a false one."""
        for s in W: 
            p.E(t - 0.25, "must", n="still" if ok else "moving", hits=[s], text="Acceleration Bomb: moved" if ok else "Acceleration Bomb (a lie): stood still"); p.unstatus(t, s, BOMB)
            x, z = w[s]; a = at(deg(x, z) + 90, 0.0); k = max(0.1, math.hypot(x, z)); out = (x - x / k * 1.7, z - z / k * 1.7)
            if ok: p.go(t - 0.9, {s: (x, z)}, t + 0.6, exact=True)
            else: p.go(t - 0.55, {s: out}, t - 0.45, exact=True); p.go(t - 0.02, {s: (x, z)}, t + 0.35, exact=True)
    movers = lambda k, W, ok: [] if ok else [W[k], W[k + 4]]
    lies1 = movers(0, W1, true[1]) + movers(1, W2, true[2]); lies2 = movers(1, W1, true[1]) + movers(0, W2, true[2])
    p.go(77.6, {s: c for s, c in where[78.29].items() if s not in lies1}, 78.6, exact=True); p.go(102.6, {s: c for s, c in where[103.36].items() if s not in lies2}, 104.45, exact=True)
    bombs(78.26, [W1[0], W1[4]], true[1], where[78.29]); bombs(78.18, [W2[1], W2[5]], true[2], where[78.29]); bombs(103.36, [W1[1], W1[5]], true[1], where[103.36]); bombs(103.18, [W2[0], W2[4]], true[2], where[103.36])
    p.go(104.2, {s: where[103.36][s] for s in lies2}, 104.45, exact=True)
    # ---- Thunder in a safe lane, and there the two shrieks: everyone in line with the two of them, looking out (or in)
    m = M[3]; p.mark(81.0, "Thrumming Thunder III"); p.icon(81.2, BOSS, 678 if m["bt"] else 677); p.E(81.2, "status", who=BOSS, id=SPARKED, d=0.0); bolt(86.3, m["bt"], m["bo"], m["way"], own=True)
    def shriek(t, W, ok, lane, away):
        """lane: (which way it runs, how far off the middle)."""
        way, off = lane; o = at(way + 90, off); two = [W[0], W[4]]; aid = 47894 if ok else 47895
        F.info(aid, "Death Shriek", 0, FULL, Gaze="away" if ok else "toward", Spares=True); put = {}
        for end, g in ((0, W[:4]), (180, W[4:])):
            for s, k in zip([g[0]] + g[1:], (2.0, 6.4, 7.6, 8.8)): c = at(way + end, k); put[s] = (o[0] + c[0], o[1] + c[1], (way + end + (0 if ok else 180)) % 360)
        for s in two: p.unstatus(t, s, SHRIEK); p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0, on=s), id=aid, x=0, z=0, f=0.0, on=s, hits=[x for x in ALL if x != s])
        p.go(away, {s: v[:2] for s, v in put.items()}, t + 0.3, exact=True)
        for k in range(6): [p.E(t - 0.9 + 0.2 * k, "face", who=s, f=float(v[2])) for s, v in put.items()]
    k = next(k for i, k in enumerate(LANES) if abs(k) == 5 and i % 2 != m["bo"]); shriek(87.32, W1, true[1], (m["way"], k), 85.7)
    p.raid(96.39, 49738, 5.0, base=290, name="Ultima Upsurge")
    # ---- Inferno's flames and Tsunami's spray, dropped together in the middle: out of them, or into the hole of the ring
    def stray(t, hit, aid, ring, name):
        for s in ALL:
            p.drop(t - 0.05, f"ST{int(t)}{s}", s); p.aoe(hit, aid, donut(6, 40) if ring else circle(6), s=hit - t, mark=f"ST{int(t)}{s}", base=900, name=name); p.ev[-2]["od"] = 4.0
        p.go(t - 0.7, around((0, 0), 0.5, ALL), t + 0.1, exact=True)
    p.mark(91.0, "Stray Flames"); stray(94.15, 99.12, 47906 if flames else 47907, not flames, "Stray Flames"); p.unstatus(94.1, ALL, ENTROPY)
    if flames: p.go(98.6, {s: at(deg(*where[103.36][s]), 10.0) for s in ALL}, 99.3, exact=True)
    else: p.go(98.6, around((0, 0), 0.5, ALL), 99.25, exact=True)
    p.mark(99.2, "Blizzard III Blowout"); p.icon(99.24, BOSS, 676 if m["it"] else 675); p.E(99.24, "status", who=BOSS, id=ICED, d=0.0); ice(104.27, m["it"], m["io"], own=True); p.unstatus(105.0, BOSS, CHARGE)
    shriek(111.32, W2, true[2], (0, 0.0), 110.4)
    # ---- Mana Release: both spells again, as they were charged or the other way about
    e = M[4]; p.mark(110.0, "Mana Release"); p.icon(110.29, BOSS, 676 if e["it"] == m["it"] else 675); p.icon(110.29, BOSS, 678 if e["bt"] == m["bt"] else 677); p.say_cast(117.41, 47781, 7.0); p.unstatus(118.12, BOSS, ICED); p.unstatus(118.12, BOSS, SPARKED)
    ice(122.48, e["it"], e["io"]); bolt(122.48, e["bt"], e["bo"], e["way"]); stray(117.0, 122.02, 47908 if spray else 47909, spray, "Stray Spray"); p.unstatus(116.95, ALL, FLUID)
    end = spot(e, near=(0.0, 2.0), size=4.6, grow=1.1) if spray else spot(e, near=(0.0, 8.0), size=13.0, bad=lambda x, z: math.hypot(x, z) < 7.8)
    p.go(121.6, around(end, 0.4, ALL), 122.65, exact=True); p.camp(125.5, home, 132.0)
    p.mark(124.0, "Enrage"); p.enrage(131.4, 47803, 5.0, "Light of Judgment")


# ------------------------------------------------------------------------------------------------ Kefka's last form
Q = lambda t: t - 879.0      # the clear's clock (the pause before he comes down is cut short)
GRID = {20: (0, 0), 21: (13.5, 0), 22: (0, -13.5), 23: (-13.5, 0), 24: (0, 13.5), 25: (13.5, 13.5), 26: (13.5, -13.5), 27: (-13.5, -13.5), 28: (-13.5, 13.5)}


def last(p):
    F = p.F; r = p.r
    p.sky(0.0, 174, 0.0); p.map(0.0, 0, 0x04000200); p.map(0.0, 19, 0x00080004); p.begin(0, 0, 0, up=False); ctl(p, 0.02, BOSS, 407, OUT)
    # He goes down in one last Ultima Upsurge, and the room with him.
    old = p.enemy(0.0, "OLD", 0x482B, "Kefka", 0, 0, 0, until=9.4); p.show(0.76, 50173, by=old); p.raid(7.16, 49738, 5.0, base=290, name="Ultima Upsurge", by=old); ctl(p, 7.9, old, 407, OUT)
    p.sky(9.17, 175, 0.0); p.map(9.17, 0, 0x10000800); [p.map(9.17, i, 0x00010001) for i in range(20, 34)]; p.camp(6.5, [(["T1"], (0, -7)), (["T2"], (3, -6)), (rest, (0, 6))], 26.0); p.arrive(17.4, 0, 0, 0, tg=False); p.target(20.2, True)

    def repeater(t):
        """Four raidwides in two seconds."""
        p.mark(t - 4.0, "Ultima Repeater"); p.cast(t, 47936, 4.0); p.show(t, 47936); F.info(47937, "Ultima Repeater", 105, FULL)
        for k in (1.13, 1.80, 2.53, 3.21): p.E(t + k, "act", a=p.helper(t + k - 0.3, t + k, 0, 0), id=47937, x=0, z=0, f=0.0, hits=list(ALL))
    def fell(*times):
        """The tanks share one, the healers one, the damage dealers one."""
        p.mark(times[0] - 0.8, "Fell Forces")
        for t in times:
            p.show(t - 0.75, 50770)
            for aid, g, rad, base in ((50771, TANKS, 3.0, 1020), (50772, HEALS, 5.0, 260), (50773, DPS, 5.0, 520)): p.stack(t, aid, p.one(g), g, rad, base=base, name="Fell Forces")
        p.camp(times[0] - 0.5, [(TANKS, (0, -5.6)), (HEALS, (-6.0, 4.6)), (DPS, (5.4, 6.0))], times[-1] + 0.15, exact=True)
    repeater(Q(906.27)); fell(Q(912.26), Q(915.42), Q(918.53))

    # ---- Flood: two lanes at a time from one side and the other, told a second apart and gone off six seconds after
    p.mark(Q(918.8), "Flood"); p.say_cast(Q(923.85), 49471, 5.0); a, b = p.one([(135, 225), (225, 135)]); fa, fb = p.coin(), p.coin()
    pairs = lambda flip: ([(5, -15), (15, -5)] if not flip else [(-5, 15), (-15, 5)]); order = [(a, pairs(fa)[0]), (b, pairs(fb)[0]), (a, pairs(fa)[1]), (b, pairs(fb)[1])]; haz = []
    for k, (way, two) in enumerate(order):
        tell, hit = Q(918.94 + 1.02 * k), Q((924.97, 925.99, 926.96, 928.0)[k])
        for off in two:
            x, z = at(way + 90, off); p.aoe(tell + 1.45, 49539, line(20, 10), x, z, way, s=1.45, base=0, name="Flood (shown)"); p.aoe(hit, 49769, line(20, 10), x, z, way, base=900, name="Flood"); haz.append((hit, line(20, 10), x, z, way))
        p.stack(hit - 0.1, 47951, p.one(rest), ALL, 6.0, base=720, name="Chaotic Flood")
    here = None
    for k in range(4):
        fits = [c for c in (0, 90, 180, 270) if not any(inside(s, x, z, f, *at(c, 3.3), 0.9) for t, s, x, z, f in haz[2 * k:2 * k + 2])]
        ahead = [c for c in fits if k == 3 or any(not any(inside(s, x, z, f, *at(d, 3.3), 0.9) for t, s, x, z, f in haz[2 * k + 2:2 * k + 4]) and (d - c) % 360 != 180 for d in (0, 90, 180, 270))]
        here = min(ahead or fits, key=lambda c: (0 if here is None else min((c - here) % 360, (here - c) % 360), c)); t = haz[2 * k][0]
        if k == 0: p.go(t - 0.5, around(at(here, 3.3), 0.4, ALL), t + 0.12, exact=True)
        else: p.go(t - 0.12, around(at(here, 3.3), 0.4, ALL), t + 0.12, exact=True)

    # ---- Maddening Orchestra
    def orchestra(t):
        """A flare on each tank and a holy on the three nearest of the rest; then the tanks share one while the other three take theirs;
        and last what the first pair left on the tanks, one to be taken as far off as can be."""
        near, far = ["D1", "D2", "H1"], ["D3", "D4", "H2"]; p.mark(t - 5.5, "Maddening Orchestra"); p.say_cast(t - 0.92, 47952, 5.0); p.show(t + 2.24, 47953)
        p.spread(t, 47954, TANKS, 5.0, base=600, name="Flare", gives=[(VULN, 0.96)]); p.baited(t, 47956, circle(5.0, Centre="target"), ["near"] * 3, base=190, name="Holy", stands=near)
        p.go(t - 0.8, {"T1": (-5.6, -9.4), "T2": (5.6, -9.4), "D1": (-7.4, 1.4), "D2": (7.4, 1.4), "H1": (0, 7.4), "D3": (-11.2, 9.0), "D4": (11.2, 9.0), "H2": (0, 15.0)}, t + 0.15, exact=True)
        p.status(t + 0.1, near, VULN, 3.86); flare, holy = p.mix(TANKS); p.status(t + 0.52, holy, 5351, 6.0); p.status(t + 0.52, flare, 5350, 6.0)
        u = t + 3.11; p.stack(u, 47955, p.one(TANKS), TANKS, 5.0, base=1300, name="Chaotic Flare"); p.baited(u, 47956, circle(5.0, Centre="target"), ["near"] * 3, base=190, name="Holy", stands=far); p.status(u + 0.1, far, VULN, 3.86)
        p.go(u - 0.35, {**around((0, -9.0), 0.5, TANKS), "D3": (-7.0, 3.0), "D4": (7.0, 3.0), "H2": (0, 7.6), "D1": (-13.6, -1.8), "D2": (13.6, -1.8), "H1": (-8.4, 12.0)}, u + 0.1, exact=True)
        w = t + 6.6; F.info(47957, "Flare Diffusion", 240, circle(25.0, Centre="target")); p.E(w, "act", one=True, a=p.helper(w - 0.3, w, 0, 0, on=flare), id=47957, x=0, z=0, f=0.0, on=flare, hits=[flare])
        p.stack(w, 47958, holy, [holy] + near, 6.0, base=900, name="Chaotic Holy")
        p.go(w - 0.3, {flare: (0, -18.4), **around((0, 8.4), 0.6, [holy] + near), "H2": (0, 17.0), "D3": (-11.0, 11.0), "D4": (11.0, 11.0)}, w + 0.15, exact=True)
    orchestra(Q(937.88)); fell(Q(949.16), Q(952.26))

    # ---- Celestriad: nine towers in three elements, four of them each time; nobody twice in the same
    p.mark(Q(953.7), "Celestriad"); p.say_cast(Q(958.69), 47938, 5.0); order = p.mix([FIRE, ICE, THUNDER]); aid = {FIRE: 47939, ICE: 47940, THUNDER: 47941}; thing = {FIRE: 2015294, ICE: 2015295, THUNDER: 2015296}; name = {FIRE: "Fire III", ICE: "Blizzard III", THUNDER: "Thunder III"}
    seats = p.mix(ALL); held = {order[i]: seats[2 * i:2 * i + 2] for i in range(3)}; free = seats[6:]
    for e, two in held.items(): p.status(Q(958.69), two, e, 20.0)
    ring = lambda i: at(20 + 40 * i, 10.0)
    for i in range(9): x, z = ring(i); p.E(Q(958.88), "obj", a=f"0.0:CT{i}", id=thing[order[i // 3]], x=p.X(x), z=p.Z(z), y=0.0, lay=0xBC1A06 + i, ev=2147710418, tl=2, tgt=5, rot=spun(20 + 40 * i)); p.E(Q(983.06), "octl", a=f"0.0:CT{i}", c=607, p=[SELF, 5, 3, 100])
    double = p.mix(order)
    for k, (up, t, choice) in enumerate(((Q(961.74), Q(967.89), True), (Q(967.80), Q(973.92), False), (Q(973.81), Q(979.93), True))):
        out = p.coin(); put = {}
        if choice:      # Quake: ten yalms about him. Tornado: everything past them.
            p.cast(t - 0.76, 49742 if out else 49743, 4.3); p.show(t - 0.76, 49742 if out else 49743); p.aoe(t + 0.1, 47946 if out else 47947, circle(10) if out else donut(10, 40), base=900, name="Quake" if out else "Tornado")
        for e, them in held.items():
            now = order[(order.index(e) + (1, 2, 0)[k]) % 3]; mine = [3 * order.index(now) + j for j in p.mix((0, 1, 2))]
            for i, who in zip(mine, [them] + ([free] if double[k] == now else [])):
                x, z = ring(i); F.info(aid[now], name[now], 330, circle(3.0, Centre="caster"), Split=True); F.soaks.setdefault(str(aid[now]), dict(Assigned=True, Count=2, Max=0, Unsoaked=300, Fail=aid[now] + 3))
                p.E(up, "octl", a=f"0.0:CT{i}", c=413, p=[16, 32, 0, 0]); p.E(t - 0.1, "octl", a=f"0.0:CT{i}", c=413, p=[1, 64, 0, 0])
                p.E(t, "act", one=True, a=p.helper(t - 0.3, t, x, z), id=aid[now], x=p.X(x), z=p.Z(z), f=0.0, hits=list(who), bane=now); p.status(t + 0.58, who, now, 20.0)
                for s, o in zip(who, (-5, 5)): put[s] = at(20 + 40 * i + o, (11.8 if out else 8.2) if choice else 10.0)
        p.go(t - 0.7, put, t + 0.25, exact=True)
    repeater(Q(988.20)); p.camp(Q(987.0), [(["T1"], (0, -6)), (["T2"], (3, -5)), (rest, (0, 6))], Q(991.6)); fell(Q(994.16), Q(997.33))

    # ---- Stray Apocalypse: twelve lines of six bursts from the north-west and the north-east by turns, then one on each of them
    p.mark(Q(998.7), "Stray Apocalypse"); p.say_cast(Q(1002.76), 47931, 4.0); nothing(F, 47932, "Stray Apocalypse (shown)", circle(6))
    path = None
    while path is None:
        trio = [p.mix([(1, 4), (2, 5), (3, 6)]) for _ in range(2)]; sets = [(Q(998.75) + 2.5 * k, k % 2, trio[k % 2][k // 2]) for k in range(6)]; H = []
        for t, east, two in sets:
            for i in two:
                x, z, dx = (5.0 * i, -35.0 + 5.0 * i, -5.0) if east else (-35.0 + 5.0 * i, -5.0 * i, 5.0)
                for j in range(6): H.append((t + 4.67 + 0.5 * j, circle(6), x + dx * (j + 1), z + 5.0 * (j + 1), 0.0))
        path = route(p, H, (0.0, 0.0), Q(1000.0), step=1.0, size=14.0, grow=0.7, speed=4.4)
    for t, east, two in sets:
        for i in two:
            x, z = (5.0 * i, -35.0 + 5.0 * i) if east else (-35.0 + 5.0 * i, -5.0 * i); f = 225.0 if east else 135.0; h = p.helper(t, t + 4.1, x, z, f)
            p.E(t, "cast", a=h, id=47932, s=3.7, f=f); p.E(t + 4.02, "act", a=h, id=47932, x=0, z=0, f=f)
    for t, s, x, z, f in H: p.aoe(t, 47933, s, x, z, base=270, name="Stray Apocalypse")
    for t, x, z in path: p.go(t - 0.05, around((x, z), 0.25, ALL), t + 0.03, exact=True)
    p.say_cast(Q(1019.89), 47934, 5.0); p.mark(Q(1015.0), "Stray Entropy"); p.spread(Q(1020.80), 47935, ALL, 5.0, base=260, name="Stray Entropy")
    p.go(Q(1020.2), {s: at(CLOCK[s], 8.6) for s in ALL}, Q(1020.95), exact=True)
    orchestra(Q(1029.97)); fell(Q(1041.25), Q(1044.45), Q(1047.50))

    # ---- Forsaken: where they stand is burnt, and two more of nine places that stay so; four times over, and then the end
    p.mark(Q(1048.9), "Forsaken"); p.cast(Q(1058.83), 47925, 10.0); p.raid(Q(1058.83), 47925, 0, base=320, name="Forsaken"); n, flip = r.randrange(4), p.coin()
    def cell(x, z): x = -x if flip else x; return turn((x, z), 90.0 * n)
    slot = {(round(x, 1), round(z, 1)): i for i, (x, z) in GRID.items()}
    k3 = p.one([(0, -13.5), (13.5, 0), (0, 13.5)]); others = [c for c in ((0, -13.5), (13.5, 0), (0, 13.5)) if c != k3]
    grounds = [((0, 0), (-13.5, 13.5)), ((13.5, 13.5), (13.5, -13.5)), ((-13.5, -13.5), k3), tuple(others)]; stand = [cell(*c) for c in ((-6.8, 6.8), (-6.8, -6.8), (6.8, -6.8), (6.8, 6.8), (-6.8, 6.8))]
    F.info(47926, "Forsaken", 230, FULL); p.camp(Q(1057.6), [(ALL, stand[0])], Q(1059.05), exact=True)
    for k, t in enumerate((1058.83, 1067.03, 1075.14, 1083.36)):
        if k: p.E(Q(t), "act", a=BOSS, id=47926, x=0, z=0, f=0.0, hits=list(ALL)); p.busy.append((Q(t) - 0.5, Q(t) + 0.8))
        hit = Q(t) + 5.05; on = p.one(rest); p.icon(Q(t), on, 161); p.drop(Q(t) + 0.02, f"FO{k}", on); p.aoe(hit, 47928, circle(8), s=5.0, mark=f"FO{k}", base=900, name="Forsaken (where they stood)")
        for x, z in (cell(*c) for c in grounds[k]):
            p.aoe(hit, 47927, circle(8), x, z, s=5.0, base=900, name="Forsaken Ground"); i = slot[(round(x, 1) + 0.0, round(z, 1) + 0.0)]; p.map(hit + 0.56, i, 0x00200010); p.zone(hit + 0.6, f"FG{i}", "circle", x, z, 7.6, kills=False, hurts=90, why="the forsaken ground")
        p.map(Q(t) + 2.06, 29 + k, 0x00200010); p.stack(hit, 47929, on, ALL, 6.0, base=1200, name="Forsaken Bonds"); p.camp(hit - 0.6, [(ALL, stand[k + 1])], Q((1067.03, 1075.14, 1083.36, 1092.0)[k]) + 0.2, exact=True)
    p.map(Q(1094.23), 33, 0x00100008); [p.map(Q(1094.23), i, 0x00080004) for i in range(29, 33)]
    p.camp(Q(1093.0), [(ALL, tuple(0.8 * v for v in stand[4]))], Q(1118.0)); p.mark(Q(1093.4), "Forsaken Null"); p.enrage(Q(1119.39), 47930, 26.0, "Forsaken Null")


# What the bars are called where the move itself hurts nobody (the sheets only have the game's scrambled names for some).
for a, n in {47764: "Mystery Magic", 47765: "Blizzard III Blowout", 50654: "Thrumming Thunder III", 49884: "Kefka Says", 47902: "Inferno", 47903: "Tsunami", 50066: "Flood of Naught", 50067: "Flood of Naught", 50081: "Flood of Naught",
             50082: "Flood of Naught", 47780: "Mana Charge", 47781: "Mana Release", 47936: "Ultima Repeater", 49471: "Flood", 47952: "Maddening Orchestra", 47953: "Maddening Orchestra", 47938: "Celestriad", 49742: "Catastrophic Choice",
             49743: "Catastrophic Choice", 47931: "Stray Apocalypse", 47934: "Stray Entropy"}.items(): FIGHT.info(a, n, 0, dict(Kind="none"))


PARTS = [(FIGHT.part("Kefka Says", 0x482B, "Kefka", 134.0, (0, 0), hp=26.3), says), (FIGHT.part("Kefka, last form", 0x4C37, "Kefka", 243.0, (0, 0), auto=0, hp=47.5, killed=True), last)]
