"""The Weapon's Refrain (Ultimate), whole: Garuda, Ifrit, Titan, Lahabrea, The Ultima Weapon.

When things happen: cactbot's timeline and BossMod's states. Shapes and who takes what: BossMod's modules. Where Ultima and
the primals come out for Predation, Annihilation and Suppression, the boulders, the plumes, the gaols and what the arena is
dressed in: the simulator's own scenarios of those three, which were taken from recordings. What none of them say is guessed
and is listed in NOTES.md. Each phase's clock is its own.
"""
from lib import *

FIGHT = Fight("uwu", "The Weapon's Refrain (Ultimate)", 777, 8722, "Garuda", 183.0, radius=19.4, auto=870, start=(0, 0), auto_base=150)
SISTER, SPINY, SATIN, BOULDER, GAOL, NAIL, BIT, ORB, PLASM = 8723, 8726, 8725, 8728, 8729, 8731, 8733, 8735, 8736
LOW, CHARGED, WOKEN, SEARING, VISCOUS, FETTERED, CHAINED, DOOM = 1525, 1528, 1529, 1578, 1532, 292, 377, 210
FULL = circle(100.0, Centre="caster")


def dress(p, sky, after, ring=4):
    """The room: its sky, the floor, Titan's ring, and what changes once he is gone."""
    p.sky(0.0, sky, 0.0)
    p.E(0.0, "obj", a="0.0:FLOOR", id=2007457, x=p.X(0.16), z=p.Z(1.44), lay=7538913, gim=7538258, tl=1, tgt=5)
    p.E(0.0, "obj", a="0.0:RING", id=2007457, x=p.X(0), z=p.Z(0), lay=0x707FC0, gim=0x707FBF, tl=ring, tgt=5)
    p.E(0.0, "obj", a="0.0:REST", id=2007457, x=p.X(0), z=p.Z(0), lay=0x708E98, gim=0x708100, tl=4, tgt=5)
    for i, (l, g) in enumerate(((0x70F01A, 0x6E707A), (0x70F01B, 0x6E7079), (0x70F01C, 0x6E707C), (0x70F01D, 0x6E707B))):
        p.E(0.0, "obj", a=f"0.0:TURN{i}", id=2007457, x=p.X(0), z=p.Z(0), lay=l, gim=g, tl=1 if after else 4, tgt=5)


def feathers(p, t, seats=None):
    """Five feathers, each where its player stood two and a half seconds before."""
    for s in seats or p.mix(ALL)[:5]:
        k = f"FR{int(t * 10)}{s}"; p.drop(t - 2.5, k, s); p.aoe(t, 11085, circle(3), s=1.0, mark=k, name="Feather Rain", base=700)


def puddles(p, t, seats):
    for s in seats:
        k = f"WL{int(t * 10)}{s}"; p.drop(t - 3.0, k, s); p.aoe(t, 11109, circle(6), s=3.0, mark=k, name="Weight of the Land", base=700)


def eruptions(p, t, seats, n=4):
    for i in range(n):
        for s in seats:
            k = f"ER{int(t + 2 * i)}{s}"; p.drop(t + 2 * i - 3.0, k, s); p.aoe(t + 2 * i, 11098, circle(8), s=3.0, mark=k, name="Eruption", base=700)


def searing(p, t0, seat, n, by=BOSS):
    """Inferno Howl ends at t0; then its holder burns everyone within fourteen yalms, every six seconds."""
    p.say_cast(t0, 11099, 2.0, by=by, on=seat); p.status(t0 + 0.3, seat, SEARING, 6.0 * n + 1.0)
    p.F.info(11100, "Searing Wind", 420, circle(14, Centre="target"), Spares=True)
    for i in range(n):
        t = t0 + 6.0 * (i + 1); p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0), id=11100, x=0, z=0, f=0.0, on=seat, hits=[])


def lines(p, t, who, x, z, f, offs, aid, own=None, s=2.2, helper=11120):
    """Landslides out of one spot: `own` is the caster's, the rest are unseen helpers'."""
    for o in offs:
        if o == 0 and own: p.aoe(t, own, rect(44.5, 6), s=s, by=who, f=f % 360, name="Landslide", base=900); p.E(t - s - 0.03, "turn", a=who, f=f % 360)
        else: p.aoe(t, helper, rect(44.5, 6), x, z, (f + o) % 360, s=s, name="Landslide", base=900)


def landslides(p, t, who, x, z, f, woken=True):
    lines(p, t, who, x, z, f, (0, 45, -45, 135, -135), 0, own=11121 if woken else 11119)
    if woken: lines(p, t + 2.0, who, x, z, f, (22.5, -22.5, 90, -90, 180), 0, s=2.0, helper=11298)


def cyclone(p, t, seat, n):
    """Thermal Low taken off: the storm it leaves, stronger the more there was of it."""
    p.unstatus(t, seat, LOW); aid = (11079, 11189, 11190)[n - 1]
    p.raid(t + 0.1, aid, 0, base=(170, 260, 700)[n - 1], name="Super Cyclone", by=p.helper(t - 0.2, t + 0.1, 0, 0))


def charge_up(p, who, times, woken):
    """Aetherially Charged, a stack at a time, and then Woken."""
    for i, t in enumerate(times): p.E(t, "status", who=who, id=CHARGED, d=9999.0, par=i + 1)
    p.E(woken, "unstatus", who=who, id=CHARGED); p.E(woken, "status", who=who, id=WOKEN, d=9999.0); p.E(woken, "state", a=who, model=0, anim=[1, 0])


def born_woken(p, who, t, ultima=False):
    p.E(t + 0.1, "status", who=who, id=WOKEN, d=9999.0, **({"par": 97} if ultima else {})); p.E(t + 0.1, "state", a=who, model=0, anim=[1, 0])


# ------------------------------------------------------------------------------------------------ Garuda
def garuda(p):
    F = p.F; dress(p, 28, False)
    F.info(11088, "Downburst", 620, cone(11.7, 90), AimFirst=True)
    def burst(t): p.E(t, "act", one=True, a=BOSS, id=11088, x=0, z=0, f=0.0, on="MT", hits=["MT"])
    def slip(t): p.aoe(t, 11091, cone(11.7, 90), s=2.5, by=BOSS, f=0.0, name="Slipstream", base=700)
    south = [s for s in ALL if s != "T1"]
    # ---- the song that opens it: the marked one behind the other tank, to her east
    p.mark(0.6, "Mistral Song"); aim = p.one(HEALS + DPS); p.icon(6.2, aim, 16); slip(8.8)
    F.info(11074, "Mistral Song", 720, SINGLE); p.E(11.4, "act", one=True, a=BOSS, id=11074, x=0, z=0, f=90.0, on="T2", who=aim, hits=["T2"], pick="path")
    p.camp(8.8, [(["T1"], (-5.5, 1.5))], 9.0); p.camp(11.2, [(["T1"], (0, -4))], 12)
    p.go(11.3, {"T2": (7.0, 0), aim: (9.5, 0)}, 11.6, exact=True); p.camp(11.3, [([s for s in south if s not in ("T2", aim)], (-5, 5))], 11.7)
    p.drop(11.4, "GW", "T2")
    for t in (17.5, 23.6, 29.7): p.aoe(t, 11073, circle(8), s=3.0, mark="GW", name="Great Whirlwind", base=700)
    # ---- the plumes: the other tank has the spiny one, whose cyclones give Thermal Low
    p.mark(19.0, "Plumes")
    spot = p.one([225, 135]); sx, sz = at(spot, 11.0)
    sp = p.enemy(20.0, "SPI", SPINY, "Spiny Plume", sx, sz, 0, until=46.0, hp=3.2, add=True); p.tether(20.6, sp, "T2", 17, 24.0)
    for i, d in enumerate((spot + 40, spot - 40)): p.enemy(20.0, f"SAT{i}", SATIN, "Satin Plume", *at(d, 11.0), 0, until=40.5, hp=1.3, add=True)
    F.info(11077, "Cyclone", 260, SINGLE)
    for n, t in ((1, 27.7), (2, 36.9)): p.E(t, "act", a=sp, id=11077, x=0, z=0, f=0.0, on="T2", hits=["T2"], gives=None); p.status(t + 0.1, "T2", LOW, 40.0, n)
    slip(24.2); burst(27.6); p.camp(24.2, [(["T1"], (-5.5, 1.5))], 24.3); p.camp(27.3, [(["T1"], (0, -4))], 28)
    # ---- she goes; feathers; she is back
    p.leave(34.9, fast=True); feathers(p, 37.5); p.arrive(38.3, 0, 0, 0.0); p.raid(42.2, 11092, 3.0, base=330, name="Mistral Shriek")
    p.aoe(46.0, 11078, circle(6.5), sx, sz, s=3.0, name="Gigastorm", base=700)
    p.E(46.2, "obj", a="0.0:SHIELD", id=0x1E8F68, x=p.X(sx), z=p.Z(sz), tl=1, tgt=5); p.E(68.0, "unobj", a="0.0:SHIELD", id=0x1E8F68)
    # ---- friction: two of them take it, and cool off in the shield one after another
    p.mark(48.5, "Friction"); by_ = at(spot, 6.0)
    for t, on in ((51.5, "D1"), (57.6, "D2")):
        p.stack(t, 11080, on, MELEE, 5.0, base=460, name="Friction", s=2.0, by=BOSS)
        p.status(t + 0.1, MELEE if t < 55 else ["D2"], LOW, 30.0, 1 if t < 55 else 2)
        p.camp(t, [(MELEE, by_), (["T1"], (0, -4)), (["T2"] + HEALS + RANGED, at(spot + (95 if spot == 225 else -95), 11.0))], t + 0.2, exact=True)
    F.info(11081, "Mesohigh", 420, circle(3, Centre="target"))
    p.unstatus(52.2, ["D1"], LOW); p.status(57.8, ["D1"], LOW, 30.0, 1)
    p.go(54.4, {"D1": (sx, sz)}, 55.2, exact=True); cyclone(p, 55.0, "D1", 1)
    p.go(60.6, {"D2": (sx, sz)}, 61.4, exact=True); cyclone(p, 61.2, "D2", 1); p.go(64.6, {"T2": (sx, sz)}, 65.4, exact=True); cyclone(p, 65.2, "T2", 2)
    p.unstatus(61.0, ["D1"], LOW)
    charge = [55.2, 61.4]
    p.leave(69.5, fast=True); feathers(p, 72.1); p.arrive(72.9, 0, 0, 0.0); p.raid(76.8, 11093, 3.0, base=400, name="Aerial Blast")
    # ---- her sisters: each sings at one she has marked, and the first in the way takes it: a tank
    p.mark(86.0, "Chirada and Suparna"); a = p.one(INTER); b = (a + p.one([90, 180, 270])) % 360
    sis = [p.enemy(87.5, k, SISTER, n, *at(d, 16.0), (d + 180) % 360, until=108.0) for k, n, d in (("CHI", "Chirada", a), ("SUP", "Suparna", b))]
    for s in sis: p.E(87.6, "line", a=s, id=7747)
    feathers(p, 92.9)
    first, second = sorted((a, b)); marked = p.mix(HEALS + DPS)[:2]; p.icon(94.4, marked, 16)
    F.info(11083, "Mistral Song", 720, SINGLE)
    p.aoe(100.1, 11090, donut(12, 25), s=3.0, name="Eye of the Storm", base=700); p.aoe(100.2, 11086, circle(8.7), s=3.0, by=BOSS, name="Wicked Wheel", base=700)
    away = next(d for d in (first + 180, second + 180, first + 90, first + 270) if d % 360 not in (first, second)) % 360
    for tank, d, s in (("T1", first, sis[0] if a == first else sis[1]), ("T2", second, sis[1] if a == first else sis[0])):
        on = marked[0 if tank == "T1" else 1]
        p.go(99.6, {tank: at(d, 11.2), on: at(d, 9.5)}, 100.3, exact=True); p.E(99.8, "act", one=True, a=s, id=11083, x=0, z=0, f=0.0, on=tank, who=on, hits=[tank], pick="path")
        p.drop(99.9, f"GX{tank}", tank); p.aoe(105.8, 11073, circle(8), s=3.0, mark=f"GX{tank}", name="Great Whirlwind", base=700)
    p.go(99.6, {s: at(away + (i - 2.5) * 5, 10.4) for i, s in enumerate(HEALS + DPS) if s not in marked}, 100.3, exact=True)
    feathers(p, 104.2); p.solve(100.4, 106.2)
    for s in sis: p.leave(106.5, s, fast=True)
    # ---- plumes again, and the tethers: two with Thermal Low take them
    p.mark(109.0, "Plumes and Mesohigh"); low = [p.one(MELEE), p.one(RANGED)]
    for i, d in enumerate((160, 200)): p.enemy(111.5, f"SPJ{i}", SPINY, "Spiny Plume", *at(d, 12.0), 0, until=133.0, hp=2.0, add=True); p.tether(112.0, f"0.0:SPJ{i}", low[i], 17, 7.0)
    for i, d in enumerate((130, 230)): p.enemy(111.5, f"SAU{i}", SATIN, "Satin Plume", *at(d, 12.0), 0, until=131.0, hp=1.3, add=True)
    for i, s in enumerate(low): p.E(118.4, "act", a=f"0.0:SPJ{i}", id=11077, x=0, z=0, f=0.0, on=s, hits=[s]); p.status(118.5, s, LOW, 20.0, 1)
    sis = [p.enemy(116.5, k, SISTER, n, *at(d, 15.0), (d + 180) % 360, until=134.0) for k, n, d in (("CHJ", "Chirada", 90), ("SUQ", "Suparna", 270))]
    slip(121.8); p.aoe(123.0, 11090, donut(12, 25), s=3.0, name="Eye of the Storm", base=700); p.camp(121.8, [(["T1"], (-5.5, 1.5))], 121.9)
    for s, on, x in zip(sis, low, (8.5, -8.5)):
        p.E(116.6, "line", a=s, id=7747); p.tether(120.2, s, on, 4, 4.8); p.show(125.0, 11081, by=s)
        p.spread(125.0, 11081, [on], 3.0, name="Mesohigh", base=420, by=s); p.go(122.9, {on: (x, 0)}, 125.3, exact=True)
    cyclone(p, 125.4, low[0], 1); cyclone(p, 126.6, low[1], 1); burst(125.1); p.camp(124.6, [(["T1"], (0, -4)), ([s for s in ALL if s not in low + ["T1"]], (0, 6))], 125.6)
    charge_up(p, BOSS, [charge[0], charge[1], 125.6], 127.0)
    feathers(p, 129.6)
    for s in sis: p.leave(132.0, s, fast=True)
    p.mark(139.0, "Woken: out, then in"); slip(142.2); p.camp(142.2, [(["T1"], (-5.5, 1.5))], 142.3)
    p.aoe(150.6, 11086, circle(8.7), s=3.0, by=BOSS, name="Wicked Wheel", base=700); p.aoe(152.6, 11087, donut(7, 20), name="Wicked Tornado", base=700)
    p.clock(150.4, 9.9, until=150.7); p.clock(152.5, 5.4, until=152.7); burst(155.4); p.camp(155.2, [(["T1"], (0, -4)), (south, (0, 5))], 155.6)
    slip(163.4); p.camp(163.4, [(["T1"], (-5.5, 1.5))], 163.5)
    p.leave(172.8, fast=True); feathers(p, 175.4); p.arrive(176.3, 0, 0, 0.0); p.enrage(181.5, 11093, 3.0, "Aerial Blast (enrage)", after=11155)


# ------------------------------------------------------------------------------------------------ Ifrit
RING8 = [at(45 * i, 15.6 if i % 2 else 18.0) for i in range(8)]
def plumes(p, t, spots=RING8, own=None):
    for x, z in spots: p.aoe(t, 11105, circle(8), x, z, s=4.0, name="Radiant Plume", base=700)

def ifrit(p):
    F = p.F; dress(p, 26, False); F.info(11094, "Incinerate", 520, cone(15, 120), AimFirst=True)
    def dash(t, who, d, base=900):
        x, z = at(d, 19.5); p.aoe(t, 11103, rect(49, 18), s=3.0, by=who, f=(d + 180) % 360, name="Crimson Cyclone", base=base)
    def burn(*ts):
        for t in ts: p.E(t, "act", one=True, a=BOSS, id=11094, x=0, z=0, f=0.0, on="MT", hits=["MT"])
    def seen(t, key, d):
        k = p.enemy(t, key, 8730, "Ifrit", *at(d, 19.5), (d + 180) % 360, until=t + 14.0); p.E(t + 0.15, "line", a=k, id=7747); return k
    d = p.one(CARD); x, z = at(d, 19.5); p.begin(x, z, (d + 180) % 360, up=False); p.mark(0.6, "Crimson Cyclone")
    p.busy.append((0.0, 14.0)); p.E(1.0, "line", a=BOSS, id=7747); dash(9.0, BOSS, d); plumes(p, 10.0); p.solve(7.0, 10.3)
    p.arrive(12.2, 0, 0, 0.0); p.target(13.1, True); p.raid(16.1, 11102, 3.0, base=370, name="Hellfire")
    p.push(24.3, 11095, 15.0, by=BOSS, base=170, name="Vulcan Burst"); p.camp(24.2, [(["T1"], (0, -2.6)), (["T2"] + HEALS + DPS, (0, 2.6))], 24.4, exact=True)
    burn(27.2, 30.3, 34.4); p.camp(26.9, [(["T1"], (0, -4)), ([s for s in ALL if s != "T1"], (0, 5))], 34.6)
    # ---- the nails: three together, one across the room from them. North is now where the three are.
    p.mark(36.0, "Infernal Nails"); c = p.one([45 * i for i in range(8)]); p.show(37.5, 461)
    for i, o in enumerate((180, 32, -32, 0)): p.enemy(38.0, f"NAIL{i}", NAIL, "Infernal Nail", *at(c + o, 15.0), 180, until=47.0 + 6 * i, hp=1.5, add=True)
    F.info(11096, "Infernal Surge", 150, FULL)
    for i in range(4): p.raid(47.4 + 6 * i, 11096, 0, base=150, name="Infernal Surge", by=p.helper(47.1 + 6 * i, 47.4 + 6 * i, 0, 0))
    tied = p.one(MELEE); p.tether(46.6, "T2", tied, 9, 22.0); p.status(46.6, ["T2", tied], CHAINED, 22.0, 1)
    h1, h2 = p.mix(HEALS); searing(p, 48.7, h1, 3); p.say_cast(51.3, 11097, 2.5); eruptions(p, 54.8, RANGED)
    q = lambda o, r: at(c + o, r)
    p.go(54.2, {h1: q(180, 18.0)}, 67.2, exact=True); near = ["T1", "T2", h2, "D1", "D2"]
    p.camp(54.2, [([s for s in near], q(0, 7.0))], 67.2)
    walk = {0: 12.0, 1: 40.0, 2: 68.0, 3: 96.0}
    for i in range(4): p.go(51.8 + 2 * i, {"D3": q(walk[i], 17.0), "D4": q(-walk[i], 17.0)}, 51.85 + 2 * i, exact=True)
    p.go(57.9, {"D3": q(96, 17.0), "D4": q(-96, 17.0)}, 59.0, exact=True); p.go(60.4, {"D3": q(125, 15.5), "D4": q(-125, 15.5)}, 61.0, exact=True); p.go(64.0, {"D3": q(70, 9.0), "D4": q(-70, 9.0)}, 65.0)
    # ---- away, and back in a corner
    k = p.one(INTER); bx, bz = at(k, 9.0); p.leave(71.7); p.arrive(74.6, bx, bz, float(k)); p.target(75.9, True); p.raid(78.9, 11102, 3.0, base=370, name="Hellfire")
    front, back = at(k, 12.5), at(k, 5.0); others = lambda *no: [s for s in ALL if s not in no and s != "T1"]
    p.camp(78.0, [(["T1"], front), (others(), back)], 84.0)
    p.mark(84.0, "Inferno Howl twice"); searing(p, 87.2, h1, 5); far = at(k + 180, 16.5); p.say_cast(90.3, 11097, 2.5); eruptions(p, 93.3, RANGED)
    two = [seen(93.0, f"IFA{i}", (k - 45 if (i == 0) else k + 45)) for i in range(2)]
    for i, w in enumerate(two): dash(100.3, w, k - 45 if i == 0 else k + 45)
    p.go(92.8, {h1: at(k + 120, 17.5)}, 95.4, exact=True)
    out = {0: (-33, 16), 1: (-64, 16), 2: (-95, 16), 3: (-120, 7.6)}
    for i in range(4): o, r = out[i]; p.go(90.3 + 2 * i, {"D3": at(k + o, r), "D4": at(k + o - 2, r + 0.8)}, 90.35 + 2 * i, exact=True)
    p.go(99.7, {h1: at(k + 180, 17.0)}, 101.2, exact=True)
    corner = {s: (at(k, 17.2)[0] + at(60 * i, 0.9)[0], at(k, 17.2)[1] + at(60 * i, 0.9)[1]) for i, s in enumerate([s for s in ALL if s not in RANGED + [h1]])}
    p.go(96.35, {s: at(k - 120, 7.6 + 0.8 * i) for i, s in enumerate(RANGED)}, 97.4, exact=True); p.go(99.9, {s: at(k - 90, 16.8 + 0.6 * i) for i, s in enumerate(RANGED)}, 100.4, exact=True)
    p.go(99.9, corner, 100.4, exact=True)
    searing(p, 105.2, h2, 5); crushed = p.one([s for s in ALL if s not in HEALS + ["T1"]]); p.icon(110.5, crushed, 117)
    p.stack(115.6, 11101, crushed, [s for s in ALL if s not in HEALS], 4.0, base=1050, name="Flaming Crush", by=BOSS)
    p.go(104.6, {h1: at(k + 95, 17.6), h2: at(k - 95, 17.6)}, 117.5, exact=True); p.camp(110.9, [([s for s in ALL if s not in HEALS], at(k, 13.2))], 116.0)
    # ---- four of him, one after another; the first is him, and leaves a cross behind
    p.mark(117.5, "Four charges"); p.leave(119.6); v = c      # where the last nail was
    turns = [v + 90, v + 45, v + 135, v + 270]; order = [0] + p.mix([1, 2, 3])
    whos = {}
    for n, i in enumerate(order):
        if i == 0: p.arrive(123.0, *at(turns[0], 19.5), (turns[0] + 180) % 360, tg=False); whos[i] = BOSS
        else: whos[i] = seen(122.8, f"IFB{i}", turns[i])
    for n, i in enumerate(order): dash(127.1 + 1.45 * n, whos[i], turns[i])
    for o in (45, -45): cx, cz = at(turns[0] + o, 19.5); p.aoe(129.3, 11104, rect(44.5, 10), cx, cz, (turns[0] + o + 180) % 360, name="Crimson Cyclone (cross)", base=900)
    safe = at(v, 16.8); p.go(126.4, {s: (safe[0] + at(72 * i, 0.8)[0], safe[1] + at(72 * i, 0.8)[1]) for i, s in enumerate(["T1", "T2"] + MELEE + RANGED)}, 131.7, exact=True)
    p.go(122.9, {h2: at(v + 180, 17.4)}, 135.6, exact=True); p.camp(122.8, [([s for s in ALL if s != h2], at(v, 9.0))], 123.5); p.go(126.4, {h1: at(v, 17.8)}, 131.7, exact=True)
    charge_up(p, BOSS, [47.4, 59.4, 65.4], 66.6)
    p.arrive(134.2, 0, 0, 0.0); p.target(135.5, True); burn(139.6, 142.7, 146.8); p.camp(139.0, [(["T1"], (0, -4)), ([s for s in ALL if s != "T1"], (0, 5))], 147.0)
    p.mark(147.5, "Eruptions and Flaming Crush"); p.say_cast(149.5, 11097, 2.5); eruptions(p, 153.0, RANGED)
    for i in range(4): p.go(150.0 + 2 * i, {"D3": at(150 - 26 * i, 16.5), "D4": at(210 + 26 * i, 16.5)}, 150.05 + 2 * i, exact=True)
    p.icon(157.5, "H1", 117); p.stack(162.6, 11101, "H1", ALL, 4.0, base=1350, name="Flaming Crush", by=BOSS); p.camp(162.2, [(ALL, (0, 6))], 162.8)
    p.enrage(168.6, 11102, 3.0, "Hellfire (enrage)", after=11155)


# ------------------------------------------------------------------------------------------------ Titan
def titan(p):
    F = p.F; dress(p, 29, False); F.info(11106, "Rock Buster", 560, cone(10.5, 120), AimFirst=True); F.info(11107, "Mountain Buster", 760, cone(15.5, 90), AimFirst=True)
    def busters(t, u):
        for q, i in ((t, 11106), (u, 11107)): p.E(q, "act", one=True, a=BOSS, id=i, x=0, z=0, f=0.0, on="MT", hits=["MT"])
    def tumult(t, n):
        for i in range(n): p.raid(t + 1.11 * i, 11288, 0, base=105, name="Tumult")
    def fall(t, aid, x, z, far):
        F.info(aid, "Geocrush", 900, circle(100, Centre="caster"), Falloff=far, FarPercent=20.0); p.cast(t, aid, 3.0); p.E(t, "act", a=BOSS, id=aid, x=0, z=0, f=0.0, hits=list(ALL))
    def boulder(t, key, x, z):
        """Drops at t, bursts four seconds later."""
        b = p.enemy(t, key, BOULDER, "Bomb Boulder", x, z, 0, until=t + 6.6); p.aoe(t + 0.65, 11113, circle(4.3), by=b, name="Bury", base=260, dd=False)
        p.aoe(t + 6.25, 11114, circle(6.3), s=3.5, by=b, name="Burst", base=900)
    p.busy.append((0, 7.5)); p.target(0.01, False); p.mark(0.6, "Geocrush"); fall(6.0, 11517, 0, 0, 18.0); p.clock(5.8, 17.4, until=6.3); p.target(8.3, True)
    p.raid(11.3, 11152, 3.0, base=380, name="Earthen Fury"); busters(19.4, 22.5); p.camp(19.0, [(["T1"], (0, -5.5)), ([s for s in ALL if s != "T1"], (0, 6))], 23.0)
    p.say_cast(27.0, 11108, 2.5); puddles(p, 27.5, p.mix(ALL)[:4]); puddles(p, 30.5, p.mix(ALL)[:4]); p.solve(23.5, 31.0)
    # ---- he jumps to one side: get away from where he turned to; the edge goes with it
    d = p.one(CARD); S = p.one([1, -1]); q = lambda x, z: turn((x, z), d - 90)      # as if he had gone east
    p.mark(29.0, "Upheaval and gaols"); p.E(30.3, "turn", a=BOSS, f=float(d)); p.leave(30.6); tx, tz = at(d, 14.0); p.arrive(32.7, tx, tz, (d + 180) % 360, tg=False)
    fall(35.8, 11110, tx, tz, 24.0); p.busy.append((33, 39)); p.go(35.4, {s: at(d + 180 + (i - 3.5) * 7, 15.6) for i, s in enumerate(ALL)}, 36.0)
    p.E(32.8, "state", a="0.0:RING", val=(1 << 16) | 2); p.zone(36.9, "EDGE", "donut", 0, 0, 30.0, 16.0, d=F.length - 38, why="the shrunken edge"); p.target(38.1, True)
    p.show(38.2, 11112); bombs = [q(-11, 11), q(-11, -11), q(-5, 5), q(-5, -5), q(-12, -5 * S)]
    for i, (x, z) in enumerate(bombs): boulder(40.6, f"BB{i}", x, z)
    lx, lz = 27.0 / 27.23, 3.5 / 27.23
    F.knocks["11111"] = dict(Distance=24.0, From="caster", Delay=0.3, All=True); F.info(11111, "Upheaval", 260, FULL)
    p.cast(44.3, 11111, 4.0); p.E(44.3, "act", a=BOSS, id=11111, x=0, z=0, f=0.0, hits=list(ALL)); up = q(14 - 3.3 * lx, 3.3 * lz * S)
    p.go(43.9, {s: up for s in ALL}, 44.35, exact=True); p.go(46.0, {s: q(-12.8 + 0.2 * (i % 3), S * (3.5 + 0.2 * (i // 3))) for i, s in enumerate(ALL)}, 47.4, exact=True)
    # ---- the gaols: in a line, so that the bomb breaks the first and each breaks the next
    held = p.mix([s for s in ALL if s != "T1"])[:3]; held.sort(key=ALL.index); row = [q(5.4, 0.0), q(0.0, 1.0 * S), q(-6.7, 1.2 * S)]

    F.info(11115, "Rock Throw", 60, SINGLE); F.info(11116, "Rock Throw", 60, SINGLE)
    for i, s in enumerate(held): p.E(46.45, "act", a=BOSS if i == 2 else p.helper(46.2, 46.5, 0, 0, on=s), id=11115 if i == 2 else 11116, x=0, z=0, f=0.0, on=s, hits=[s])
    p.go(50.6, dict(zip(held, row)), 56.9, exact=True)
    free = [s for s in ALL if s not in held]
    def slide(t, f): landslides(p, t, BOSS, tx, tz, f, woken=False)
    f1 = (d + 180) % 360
    sixth = q(-12, 5 * S); boulder(48.65, "BB6", *sixth); slide(50.8, f1 + 22.5 * S); slide(55.3, (f1 + 22.5 * S) % 360)
    p.status(51.4, held, FETTERED, 6.6)
    for i, (s, xz) in enumerate(zip(held, row)):
        go_ = 57.2 - 1.1 * i; g = p.enemy(52.6, f"GAOL{i}", GAOL, "Granite Gaol", *xz, 0, until=go_ + 0.4); p.E(53.5, "cast", a=g, id=11117, s=16.0, f=0.0)
        p.aoe(go_, 11118, circle(6), by=g, name="Freefire", base=200, hits=[held[2]] if i == 2 else held[:2]); p.E(go_ + 0.85, "obj", a=f"0.0:SLU{i}", id=0x1EA988, x=p.X(xz[0]), z=p.Z(xz[1]), ev=0x80037573, tgt=5, val=(0x50 + i) << 16 | 3)
        p.unstatus(go_ + 1.0, s, FETTERED); p.zone(go_ + 2.6, f"SLUDGE{i}", "circle", *xz, 5.0, d=13.0, why="gaol sludge"); p.E(go_ + 18.0, "unobj", a=f"0.0:SLU{i}", id=0x1EA988)
    p.solve(47.4, 58.6); tumult(57.4, 8); p.go(59.5, {s: q(row_, -8.6 * S) for s, row_ in zip(held, (7.0, 0.0, -6.7))}, 60.5, exact=True)
    p.move(65.6, BOSS, *q(5.6, -4.5 * S), speed=6.0)
    charge_up(p, BOSS, [62.5, 65.5, 68.5], 71.5)
    p.camp(66.0, [(["T1"], q(6.0, -10.5 * S)), ([s for s in ALL if s != "T1"], q(12.5, -5.0 * S))], 69.5)
    # ---- woken: the lines come twice
    p.mark(67.0, "Woken: landslides twice"); bx, bz = q(5.6, -4.5 * S); p.say_cast(72.5, 11108, 2.5); puddles(p, 73.0, p.mix(ALL)[:4]); puddles(p, 76.0, p.mix(ALL)[:4])
    p.busy.append((75, 80.5)); landslides(p, 78.0, BOSS, bx, bz, p.r.randrange(0, 360, 15)); p.solve(69.8, 80.4)
    e = p.one(CARD); p.E(83.8, "turn", a=BOSS, f=float(e)); p.leave(84.1); ex, ez = at(e, 13.0); p.arrive(86.2, ex, ez, (e + 180) % 360, tg=False); fall(89.3, 11110, ex, ez, 24.0); p.busy.append((86, 92.5))
    p.go(88.9, {s: at(e + 180 + (i - 3.5) * 7, 14.8) for i, s in enumerate(ALL)}, 89.5); p.target(91.6, True)
    p.mark(90.0, "One gaol"); one = p.one([s for s in ALL if s != "T1"]); jail = at(e + 180, 4.0); p.E(91.7, "act", a=BOSS, id=11115, x=0, z=0, f=0.0, on=one, hits=[one])
    p.go(96.0, {one: jail}, 101.6, exact=True); p.status(96.6, one, FETTERED, 5.2); g = p.enemy(97.9, "GAOLX", GAOL, "Granite Gaol", *jail, 0, until=101.4, hp=1.0, add=True); p.E(98.7, "cast", a=g, id=11448, s=6.7, f=0.0); p.unstatus(101.4, one, FETTERED)
    p.move(94.0, BOSS, 0, -2, f=0.0, speed=6.0); p.camp(98.5, [(["T1"], (0, -7)), ([s for s in ALL if s not in ("T1", one)], (0, 3.5))], 101.0)
    p.busy.append((102, 108.4)); landslides(p, 105.9, BOSS, 0, -2, p.r.randrange(0, 360, 15)); p.solve(101.8, 108.2); tumult(111.0, 6); busters(118.6, 122.6)
    p.camp(118.0, [(["T1"], (0, -7.5)), ([s for s in ALL if s != "T1"], (0, 5))], 123.0)
    # ---- bombs round him, puddles, and the lines
    p.mark(123.5, "Bombs, puddles and landslides"); p.show(124.6, 11112); r0 = p.r.randrange(0, 360, 45); way = p.one([1, -1])
    for i in range(4): boulder(127.0 + 2.0 * i, f"BC{i}", *at(r0 + 90 * i * way, 6.0))
    for t in (129.6, 132.6, 135.7): puddles(p, t, p.mix(ALL)[:3])
    p.show(126.6, 11108); p.busy.append((131, 137.2)); landslides(p, 134.9, BOSS, 0, -2, p.r.randrange(0, 360, 15)); p.solve(124.0, 139.6)
    busters(143.0, 147.0); p.camp(142.6, [(["T1"], (0, -7.5)), ([s for s in ALL if s != "T1"], (0, 5))], 147.4)
    p.say_cast(151.6, 11108, 2.5)
    for t in (152.1, 155.1, 158.1): puddles(p, t, p.mix(ALL)[:4])
    p.solve(148.0, 158.6); tumult(159.8, 8); p.leave(175.5); p.arrive(178.0, 0, 0, 0.0, tg=False); p.enrage(182.8, 11152, 3.0, "Earthen Fury (enrage)", after=11155)


# ------------------------------------------------------------------------------------------------ Lahabrea, and Ultima waking
def lahabrea(p):
    F = p.F; dress(p, 95, True); p.begin(0, -10, 180, up=False); p.busy.append((0, 70)); p.E(0.02, "line", a=BOSS, id=7737, off=True)
    p.mark(0.6, "Freefire"); F.info(11509, "Freefire", 1100, circle(100, Centre="caster"), Falloff=18.0, FarPercent=20.0)
    h = p.helper(3.0, 9.0, 0, 0); p.E(4.0, "cast", a=h, id=11509, s=4.7, f=0.0); p.E(9.0, "act", a=h, id=11509, x=0, z=0, f=0.0, hits=list(ALL)); p.clock(8.7, 17.8, until=9.3)
    bits = [p.enemy(9.4, f"BIT{i}", BIT, "Magitek Bit", *at(45 * i + 22.5, 7.0 + 5.0 * (i % 2)), 180, until=24.6, hp=0.55, add=True) for i in range(8)]
    F.info(11122, "Self-detonate", 9999, FULL, Percent=9999.0, TankPercent=9999.0)
    for b in bits: p.E(12.0, "cast", a=b, id=11122, s=11.7, f=0.0)
    la = p.enemy(20.5, "LAH", 8732, "Lahabrea", 0, 0, 180, until=51.5, hp=3.3, tg=False); p.actors[la]["Add"] = True; p.camp(23.5, [(ALL, (0, 6))], 32.0)
    F.info(11123, "Blight", 1, FULL, ToOne=True); p.mark(20.0, "Blight and Dark IV"); p.E(24.2, "act", a=la, id=11123, x=0, z=0, f=0.0, hits=list(ALL)); p.status(24.6, ALL, DOOM, 9.0)
    p.E(24.8, "lbfull"); p.E(26.8, "lb", n="heal"); p.target(33.1, True, la); F.info(11124, "Dark IV", 9999, FULL, Percent=9999.0, TankPercent=9999.0)
    p.E(33.2, "cast", a=la, id=11124, s=16.7, f=0.0)
    p.mark(50.5, "Ultima"); p.arrive(53.0, 0, -10, 180.0, tg=False); p.E(52.5, "lbfull"); p.E(57.4, "lb"); p.raid(59.4, 11147, 5.0, base=1000, name="Ultima"); F.actions["11147"]["Covered"] = 0.2; p.camp(57.5, [(ALL, (0, 4))], 59.8)


# ------------------------------------------------------------------------------------------------ The Ultima Weapon
def ultima(p):
    F = p.F; dress(p, 95, True); p.E(1.0, "duty", val=1); born_woken(p, BOSS, 0.0, True)
    F.info(11130, "Viscous Aetheroplasm", 1300, circle(4, Centre="target"), Split=True)
    prim = {"G": (8722, "Garuda"), "I": (8730, "Ifrit"), "T": (8727, "Titan")}; count = {}
    def come(t, k, x, z, f, until):
        count[k] = count.get(k, 0) + 1; a = p.enemy(t - 0.25, f"{k}R{count[k]}", *prim[k], x, z, f % 360, until=until); p.E(t, "line", a=a, id=7747); born_woken(p, a, t - 0.2); p.leave(until - 2.0, a); return a
    def viscous(t, on, group=ALL, spot=(0, -5)):
        F.info(11129, "Viscous Aetheroplasm", 150, circle(2, Centre="target")); p.E(t, "act", a=BOSS, id=11129, x=0, z=0, f=0.0, on=on, hits=[on]); p.status(t + 0.1, on, VISCOUS, 10.9)
        p.stack(t + 11.1, 11130, on, group, 4.0, base=1250, name="Viscous Aetheroplasm")
    def homing(t, on): p.buster(t, 11131, 3.0, base=820, name="Homing Lasers", on=on, r=4.0, icon=None)
    def eye(t): p.aoe(t, 11090, donut(12, 25), s=3.0, name="Eye of the Storm", base=700)
    def tank_purge(t): p.raid(t, 11143, 4.0, base=360, name="Tank Purge")
    rest = [s for s in ALL if s not in TANKS]
    tank_purge(8.0); viscous(10.3, "T1"); homing(16.4, "T2"); p.camp(15.9, [(["T2"], (-8, -4)), (["T1"], (0, -5)), (rest, (4, 5))], 16.7); p.camp(21.0, [(["T1"], (0, -4.5)), (rest + ["T2"], (0, -2.5))], 21.6)
    # ---- Ultimate Predation: all four at once, and a second time two seconds later
    p.mark(23.5, "Ultimate Predation"); p.say_cast(27.5, 11126, 3.0); p.leave(31.9)
    for _ in range(400):
        gd = p.one(INTER); ud = p.one(INTER); idr = p.one([d for d in INTER if d != ud]); td = p.one(CARD); off = p.one([3.0, -3.0])
        gx, gz = at(gd, 4.24); ux, uz = at(ud, 17.0); ix, iz = at(idr, 19.4); tx, tz = at(td, 17.0); o = at(td + 90, off); tx, tz = tx + o[0], tz + o[1]; tf = (td + 180) % 360
        one = [(rect(44.5, 6), tx, tz, tf + a) for a in (0, 45, -45, 135, -135)] + [(rect(49, 18), ix, iz, idr + 180), (circle(8.7), gx, gz, 0)]
        two = [(rect(44.5, 6), tx, tz, tf + a) for a in (22.5, -22.5, 90, -90, 180)] + [(rect(44.5, 10), 19.4, 0, 270), (rect(44.5, 10), 0, -19.4, 180), (donut(7, 20), gx, gz, 0), (circle(14), ux, uz, 0)]
        ways = route(p, [(1.0, *h) for h in one] + [(3.0, *h) for h in two], (0.0, 0.0), -8.0, size=18.0, grow=0.8)
        if ways: break
    G, I, T = come(34.3, "G", gx, gz, gd + 180, 49.5), come(34.3, "I", ix, iz, idr + 180, 44.5), come(34.3, "T", tx, tz, tf, 49.5); p.arrive(34.3, ux, uz, (ud + 180) % 360, tg=False)
    p.aoe(42.2, 11103, rect(49, 18), s=3.0, by=I, f=(idr + 180) % 360, name="Crimson Cyclone", base=900); p.aoe(42.2, 11086, circle(8.7), s=3.0, by=G, name="Wicked Wheel", base=700)
    landslides(p, 42.2, T, tx, tz, tf)
    for x, z, f in ((19.4, 0, 270), (0, -19.4, 180)): p.aoe(44.2, 11104, rect(44.5, 10), x, z, f, name="Crimson Cyclone (cross)", base=900)
    p.aoe(44.2, 11087, donut(7, 20), gx, gz, name="Wicked Tornado", base=700); p.aoe(44.2, 11132, circle(14), by=BOSS, name="Ceruleum Vent", base=700)
    for j, (t, x, z) in enumerate(ways): p.go(41.0 + t, {s: (x + at(45 * i, 0.35)[0], z + at(45 * i, 0.35)[1]) for i, s in enumerate(ALL)}, 41.35 + t, exact=True)
    feathers(p, 49.4); p.solve(44.5, 49.8); p.leave(47.4, tg=False); p.arrive(49.7, 0, 0, 0.0)
    # ---- before the next: Ifrit from the north, Titan from a corner, Garuda and her sisters in the middle
    p.mark(52.0, "Ifrit, then Titan"); p.say_cast(56.9, 11476, 2.0); I = come(59.0, "I", 0, -19.5, 180, 73.0); p.say_cast(63.5, 11097, 2.5, by=I)
    bait = [s for s in RANGED]; eruptions(p, 64.0, bait)
    for i in range(4): p.go(61.0 + 2 * i, {"D3": at(150 - 27 * i, 17.0), "D4": at(210 + 27 * i, 17.0)}, 61.05 + 2 * i, exact=True)
    tied = p.one(MELEE); p.tether(68.9, "T2", tied, 9, 21.0); p.status(68.9, ["T2", tied], CHAINED, 21.0, 1); p.E(69.2, "act", a=p.helper(68.9, 69.2, 0, 0), id=11289, x=0, z=0, f=0.0, on=tied, hits=[]); F.info(11289, "Infernal Fetters", 0, dict(Kind="none"))
    p.say_cast(68.0, 11477, 2.0); cd = p.one(INTER); tx, tz = at(cd, 19.4); T = come(70.1, "T", tx, tz, cd + 180, 93.5)
    p.cast(73.1, 11133, 3.2); plumes(p, 73.9); p.show(72.3, 11112, by=T); r0 = p.r.randrange(6); ring = [(-3, -5), (3, -5), (6, 0), (3, 5), (-3, 5), (-6, 0)]
    for i in range(6):
        t = 74.7 + 2.0 * i; b = p.enemy(t, f"BU{i}", BOULDER, "Bomb Boulder", *ring[(r0 + i) % 6], 0, until=t + 6.6)
        p.aoe(t + 0.55, 11113, circle(4.3), by=b, name="Bury", base=260, dd=False); p.aoe(t + 6.15, 11114, circle(6.3), s=3.5, by=b, name="Burst", base=900)
    landslides(p, 78.7, T, tx, tz, cd + 180 + p.one([-15, 0, 15])); uf = p.r.randrange(0, 360, 15)
    p.busy.append((76, 80)); p.aoe(79.3, 11134, rect(46, 6), s=2.2, by=BOSS, f=float(uf), name="Landslide", base=900)
    for o in (45, -45): p.aoe(79.3, 11135, rect(46, 6), 0, 0, (uf + o) % 360, s=2.2, name="Landslide", base=900)
    p.solve(71.0, 90.9)
    for i in range(7): p.raid(83.8 + 1.1 * i, 11288, 0, base=100, name="Tumult", by=T)
    p.say_cast(84.4, 11475, 2.0); viscous(86.3, "T1"); G = come(86.5, "G", 0, 0, 180, 101.5)
    for i, (k, n, x) in enumerate((("CHU", "Chirada", 15), ("SUU", "Suparna", -15))):
        s = p.enemy(86.2, k, SISTER, n, x, 0, 270 if x > 0 else 90, until=98.0); p.E(86.5, "line", a=s, id=7747); p.aoe(91.3, 11084, circle(8.4), s=3.0, by=s, name="Wicked Wheel", base=700); p.leave(94.5, s, fast=True)
    p.raid(93.3, 11092, 3.0, base=330, name="Mistral Shriek", by=G); clear_ = 8.0 if ring[(r0 + 5) % 6][1] < 0 or ring[(r0 + 5) % 6][1] == 0 and ring[(r0 + 4) % 6][1] < 0 else -8.0; p.camp(90.7, [(ALL, (0, clear_))], 91.5); feathers(p, 96.6); homing(98.5, "T2"); feathers(p, 100.2)
    p.camp(93.6, [(["T1"], (-4.5, -6.5)), (rest + ["T2"], (0, -6.5))], 94.3); p.camp(96.9, [(["T1"], (0, 6.5)), (rest + ["T2"], (0, 5.0))], 97.6)
    p.camp(98.3, [(["T2"], (-10, 0)), (["T1"], (0, -6)), (rest, (5, 6))], 98.6)
    # ---- Ultimate Annihilation
    p.mark(101.5, "Ultimate Annihilation"); p.say_cast(105.8, 11596, 3.0); p.leave(110.2); sw = p.coin(); cd, od = (225, 135) if sw else (135, 225)
    p.arrive(112.6, 0, -10, 180.0); G = come(112.6, "G", 0, 19.5, 0, 131.0); I = come(112.6, "I", *at(cd, 19.4), cd + 180, 134.0); T = come(112.6, "T", *at(od, 19.4), od + 180, 121.5)
    low = p.one(DPS); second = p.one([s for s in HEALS]); p.status(110.5, [low, second], LOW, 60.0, 1); wind = next(s for s in HEALS if s != second)
    crush = p.one([s for s in rest if s not in (low,)]); p.icon(114.6, crush, 117); p.say_cast(116.9, 11108, 2.5, by=T)
    for t in (117.4, 120.4, 123.4): puddles(p, t, p.mix([s for s in rest if t < 118 or s != low])[:4])
    p.stack(119.6, 11101, crush, ALL, 4.0, base=1350, name="Flaming Crush", by=I); p.camp(119.4, [(ALL, (-5, -3))], 119.7, exact=True); eye(120.6); p.solve(113.8, 119.75)
    p.tether(117.7, G, low, 4, 4.9); p.spread(122.8, 11081, [low], 3.0, name="Mesohigh", base=420, by=G); p.go(122.4, {low: (0, 8.5)}, 123.0, exact=True); cyclone(p, 123.2, low, 1)
    # the orbs: whoever is due walks into each as it comes
    F.info(11137, "Aetheroplasm", 420, circle(6, Centre="caster"), Split=False); ox, oz = 2.0, -4.0
    for i, (t, who, h) in enumerate(((121.1, TANKS, 123.0), (127.1, TANKS, 128.9), (133.1, ["T1"], 136.4), (139.1, ["T1"], 141.0))):
        o = p.enemy(t, f"ORB{i}", ORB, "Aetheroplasm", ox, oz, 0, until=h + 0.6); p.E(h, "act", one=True, a=o, id=11137, x=0, z=0, f=0.0, hits=list(who)); p.go(h - 0.3, {s: (ox + 1.2 * (j * 2 - 1) if len(who) > 1 else ox, oz) for j, s in enumerate(who)}, h + 0.1, exact=True); p.show(t - 0.4, 11136)
    searing(p, 123.7, wind, 5, by=I); feathers(p, 127.4, p.mix(rest)[:5]); party = [s for s in rest if s != wind]
    p.leave(118.5, T); T2 = come(127.4, "T", *at(od, 19.4), od + 180, 139.0)
    p.aoe(131.9, 11103, rect(49, 18), s=3.0, by=I, f=(cd + 180) % 360, name="Crimson Cyclone", base=900)
    for x, z, f in ((0, 19.4, 0), (-19.4, 0, 90) if sw else (19.4, 0, 270)): p.aoe(134.1, 11104, rect(44.5, 10), x, z, f, name="Crimson Cyclone (cross)", base=900)
    landslides(p, 132.8, T2, *at(od, 19.4), od + 180)
    p.go(129.2, {wind: (0, 17.8)}, 129.9, exact=True); p.solve(119.9, 137.0)
    eye(137.8); G = come(133.0, "G", 0, 19.5, 0, 147.0); p.tether(135.1, G, second, 4, 5.1); p.spread(140.2, 11081, [second], 3.0, name="Mesohigh", base=420, by=G); p.go(137.5, {second: (9.0, 4.0)}, 140.4, exact=True); cyclone(p, 140.6, second, 1)
    tank_purge(143.0); feathers(p, 144.8); p.go(137.3, {wind: at(180, 11.0)}, 138.0); p.go(141.2, {wind: (-9.0, 10.0)}, 142.1, exact=True); p.go(147.3, {wind: (0, 15.0)}, 148.1, exact=True)
    p.camp(140.9, [([s for s in party if s != second], (-4.6, -9.0))], 141.9); p.camp(147.3, [([s for s in ALL if s != wind], (0, -5.5))], 148.0); p.solve(141.0, 145.2)
    p.leave(146.9); p.arrive(149.3, 0, 0, 0.0); eye(154.8); p.go(153.2, {wind: (0, 11.0)}, 154.9); p.camp(153.2, [([s for s in ALL if s != wind], (0, -5.0))], 154.9)
    # ---- between: busters, plumes inside, and thrown out of the eye
    p.mark(155.5, "Lasers and Vulcan Burst"); apart = [(["T2"], (-9, 0)), (["T1"], (0, -6)), (rest, (5, 6))]; homing(158.2, "T2"); p.camp(157.9, apart, 158.4)
    eye(166.3); p.cast(167.5, 11133, 3.2); plumes(p, 168.4, [(0, 0)] + [at(60 * i, 8.0) for i in range(6)]); p.go(166.1, {s: at(CLOCK[s], 11.0) for s in ALL}, 166.4); p.clock(168.2, 17.6, until=168.5)
    F.info(11128, "Diffractive Laser", 900, cone(18, 90), AimFirst=True)
    def diffract(t): p.E(t, "act", one=True, a=BOSS, id=11128, x=0, z=0, f=0.0, on="MT", hits=["MT"]); p.camp(t - 0.3, [(["T1"], (0, -6)), ([s for s in ALL if s != "T1"], (0, 5))], t + 0.3)
    diffract(171.5)
    for t, e in ((175.6, 177.6), (187.3, 189.5)):
        p.push(t, 11508, 15.0, by=BOSS, base=150, name="Vulcan Burst", delay=0.05); p.camp(t - 0.1, [(["T1"], (0, -0.7)), ([s for s in ALL if s != "T1"], (0, 0.7))], t + 0.05, exact=True); eye(e); p.camp(e - 0.2, [(["T1"], (0, -10.0)), ([s for s in ALL if s != "T1"], (0, 10.0))], e + 0.1, exact=True)
    homing(183.2, "T2"); p.camp(182.9, apart, 183.4); diffract(191.2)
    # ---- Ultimate Suppression
    p.mark(194.0, "Ultimate Suppression"); p.say_cast(199.0, 11597, 3.0); p.leave(203.5); suppress(p, F, come)
    p.arrive(241.8, 0, -8, 0.0); p.E(239.0, "lbfull"); p.E(246.5, "lb"); p.raid(248.7, 11147, 5.0, base=1000, name="Ultima"); F.actions["11147"]["Covered"] = 0.2; p.camp(246.5, [(["T1"], (0, -13)), ([s for s in ALL if s != "T1"], (0, -2))], 249.2); p.mark(243.0, "Ultima")
    # ---- Aetheric Boom: thrown ten yalms, and four pairs of orbs to take
    p.mark(252.0, "Aetheric Boom"); p.move(249.8, BOSS, 0, 0, f=0.0, speed=6.0); p.push(258.9, 11144, 10.0, s=4.0, by=BOSS, base=330, name="Aetheric Boom")
    p.camp(258.6, [(TANKS, at(225, 3.0)), (rest, at(135, 3.0))], 259.0, exact=True); F.info(11145, "Aetheroplasm", 900, circle(8, Centre="caster"), Split=True)
    for i, (t, dg, who) in enumerate(((263.4, 135, rest), (264.6, 225, TANKS), (268.6, 45, rest), (269.8, 315, TANKS))):
        x, z = at(dg, 11.3); ps = [p.enemy(259.1, f"UP{i}{j}", PLASM, "Ultimaplasm", *at(dg + o, 14.5), 180, until=t + 0.6) for j, o in enumerate((-16, 16))]
        for a_ in ps: p.move(t - 2.4, a_, x, z, 180.0, speed=2.2)
        p.E(t, "act", one=True, a=ps[0], id=11145, x=p.X(x), z=p.Z(z), f=0.0, hits=list(who)); p.camp(t - 0.5, [(who, (x, z))], t + 0.1, exact=True)

    # ---- one primal after another, in any order, with an aetheroplasm for each
    p.mark(274.0, "Primal roulette"); p.show(279.9, 11151); T0 = 281.9; hold = p.mix(["T1", "T2", p.one(rest)]); p.status(280.2, hold, VISCOUS, 9.0)
    for n, k in enumerate(p.mix("GIT")):
        t = T0 + (0, 20.0, 40.0)[n]; aid = {"G": 11475, "I": 11476, "T": 11477}[k]; p.say_cast(t, aid, 2.0); p.status(t, hold[n], VISCOUS, 8.6) if n else None
        if k == "G":
            G = come(t + 2.2, "G", 0, 0, 180, t + 16.8); p.aoe(t + 7.2, 11086, circle(8.7), s=3.0, by=G, name="Wicked Wheel", base=700); p.aoe(t + 9.3, 11087, donut(7, 20), 0, 0, name="Wicked Tornado", base=700)
            p.camp(t + 7.0, [(ALL, (0, 10.0))], t + 7.25, exact=True); p.camp(t + 8.75, [(ALL, (0, 5.2))], t + 9.5, exact=True); p.raid(t + 14.1, 11093, 3.0, base=400, name="Aerial Blast", by=G)
        elif k == "I":
            d = p.one([0, 180]) + p.one([0, 90]); I = come(t + 2.2, "I", *at(d, 19.4), d + 180, t + 18.0); p.aoe(t + 7.2, 11103, rect(49, 18), s=3.0, by=I, f=(d + 180) % 360, name="Crimson Cyclone", base=900)
            two = p.mix([s for s in rest])[:2]
            for s in two: p.drop(t + 4.2, f"EF{n}{s}", s); p.aoe(t + 7.2, 11098, circle(8), s=3.0, mark=f"EF{n}{s}", name="Eruption", base=700)
            p.camp(t + 4.1, [(ALL, (0, 5))], t + 4.3, exact=True); side = p.one([1, -1]); c = at(d + 90 * side, 15.0); p.camp(t + 7.0, [(ALL, c)], t + 8.7, exact=True)
            I2 = come(t + 11.0, "I", 0, 0, 180, t + 17.6); p.raid(t + 15.2, 11102, 3.0, base=390, name="Hellfire", by=I2)
        else:
            T = come(t + 2.0, "T", 0, 0, 180, t + 17.0); at_ = [(0, 9), (9, 6), (11, -4)]
            for j, (x, z) in enumerate(at_): p.drop(t + 2.1 + 3 * j, f"RW{n}{j}", "D3"); p.camp(t + 2.0 + 3 * j, [(ALL, (x, z))], t + 2.2 + 3 * j, exact=True); p.aoe(t + 5.1 + 3 * j, 11109, circle(6), s=3.0, mark=f"RW{n}{j}", name="Weight of the Land", base=700)
            p.camp(t + 11.0, [(ALL, (3, -9))], t + 11.3, exact=True); p.raid(t + 14.2, 11152, 3.0, base=390, name="Earthen Fury", by=T)
        p.stack(t + 8.5, 11130, hold[n], ALL, 4.0, base=1250, name="Viscous Aetheroplasm")
    p.enrage(355.0, 11148, 8.0, "Enrage", after=11155)


def suppress(p, F, come):
    """205.6: Garuda north-west, Ultima north-east, Ifrit south-east, Titan south-west, the sisters by the middle; six jobs for six players."""
    p.arrive(205.7, 13.7, -13.7, 225.0, tg=False); G = come(205.7, "G", -13.7, -13.7, 135, 219.9); I = come(205.7, "I", 13.7, 13.7, 315, 214.8); T = come(205.7, "T", -13.7, 13.7, 45, 214.0)
    sis = [p.enemy(205.5, k, SISTER, n, x, x, f, until=219.0) for k, n, x, f in (("CHV", "Chirada", 6, 315), ("SUV", "Suparna", -6, 135))]
    for s in sis: p.E(205.75, "line", a=s, id=7747); p.leave(216.2, s, fast=True)
    jobs = p.mix(HEALS + DPS); lit, songs, erupt, jail, crush = jobs[0], jobs[1:3], jobs[3:5], jobs[5], jobs[0 if p.coin() else 1]
    p.icon(208.8, songs, 16); p.say_cast(210.2, 11097, 2.5, by=I); eruptions(p, 210.8, erupt)
    for i in range(2): k = f"EG{i}"; p.drop(207.8 + 2 * i, k, jail); p.aoe(210.8 + 2 * i, 11098, circle(8), s=3.0, mark=k, name="Eruption", base=700)
    p.go(207.7, {s: at(270 + 18 * i, 17.6) for i, s in enumerate(jobs)}, 207.85); p.go(209.6, {s: (0.3 * (i - 3), 0) for i, s in enumerate(jobs)}, 209.85)
    p.go(211.6, {erupt[0]: (6.0, -3.2), erupt[1]: (6.4, -2.8)}, 211.85); p.go(213.6, {erupt[0]: (13.5, 1.0), erupt[1]: (13.8, 0.6)}, 213.9, exact=True)
    p.E(209.8, "act", a=T, id=11115, x=0, z=0, f=0.0, on=jail, hits=[jail]); cell = (8.0, 8.0); p.status(214.8, jail, FETTERED, 8.8)
    g = p.enemy(216.2, "GAOLU", GAOL, "Granite Gaol", *cell, 0, until=223.6); p.E(216.9, "cast", a=g, id=11448, s=6.7, f=0.0); p.E(223.5, "play", a=g, id=11118); p.unstatus(223.6, jail, FETTERED)
    p.go(212.5, {jail: cell}, 223.6, exact=True)
    # each sister goes for the one she marked and stops at the first in her way: a tank
    p.go(207.0, {"T1": (-5.2, 8.1), "T2": (-5.8, 7.6)}, 214.1, exact=True); p.go(212.5, {s: (-8.0 - 0.3 * i, 10.0) for i, s in enumerate(songs + [lit])}, 214.1, exact=True)
    for s, tank, on in zip(sis, TANKS, songs):
        p.E(213.2, "turn", a=s, f=deg(-8 - (6 if tank == "T1" else -6), 10 - (6 if tank == "T1" else -6))); p.E(214.0, "act", one=True, a=s, id=11083, x=0, z=0, f=0.0, on=tank, who=on, hits=[tank], pick="path")
        p.drop(214.0, f"GY{tank}", tank); p.aoe(220.1, 11073, circle(8), s=3.0, mark=f"GY{tank}", name="Great Whirlwind", base=700)
    f = p.one([114, 135, 167]); p.E(214.05, "turn", a=G, f=float(f)); p.aoe(216.1, 11150, cone(21.7, 150), s=2.0, by=G, f=float(f), name="Mistral Song", base=700)
    for t in (218.6, 220.5): feathers(p, t, [s for s in p.mix(ALL) if s != jail][:5])
    # the light: six pillars after one player, a second apart
    p.show(215.8, 11138)
    for i in range(6): t = 219.0 + 1.0 * i; p.drop(t - 1.0, f"LP{i}", lit); p.aoe(t, 11139, circle(3), s=1.0, mark=f"LP{i}", name="Light Pillar", base=700)
    way = p.mix([(11140, 0), (11141, -45), (11142, 45)])
    for t, (aid, o) in zip((221.0, 225.2, 229.3), way): p.busy.append((t - 3.1, t + 0.5)); p.aoe(t, aid, rect(46, 8), s=3.0, by=BOSS, f=(225.0 + o) % 360, name="Aetherochemical Laser", base=900)
    T = come(224.1, "T", -13.7, 13.7, 45, 235.0); landslides(p, 228.5, T, -13.7, 13.7, 45 + p.one([-20, 0, 20]))
    G = come(224.1, "G", -13.7, -13.7, 135, 236.5); I = come(225.0, "I", 13.7, 13.7, 315, 236.0); low = "T1"; p.status(207.0, low, LOW, 60.0, 1); p.tether(226.2, G, low, 4, 5.0)
    p.spread(231.4, 11081, [low], 3.0, name="Mesohigh", base=420, by=G); p.go(231.2, {low: (-5, -7.5)}, 231.6, exact=True); cyclone(p, 231.8, low, 1)
    p.icon(227.0, crush, 117); p.stack(232.3, 11101, crush, [s for s in ALL if s != low], 4.0, base=1350, name="Flaming Crush", by=I); p.camp(232.1, [([s for s in ALL if s != low], (7, 5))], 232.5, exact=True)
    p.solve(206.5, 231.7)
    feathers(p, 236.9); p.solve(232.6, 237.2); p.raid(237.6, 11143, 4.0, base=360, name="Tank Purge"); p.leave(239.4, tg=False)


FIGHT.part_name, FIGHT.killed = "Garuda", True; FIGHT.hp = 41.0; FIGHT.shelter = [FETTERED]
PARTS = [(FIGHT, garuda),
         (FIGHT.part("Ifrit", 8730, "Ifrit", 170.0, auto=11089, hp=32.0), ifrit),
         (FIGHT.part("Titan", 8727, "Titan", 184.5, auto=872, hp=36.0), titan),
         (FIGHT.part("Lahabrea", 8734, "The Ultima Weapon", 61.5, start=(0, -10), auto=0, hp=60.0, killed=False), lahabrea),
         (FIGHT.part("The Ultima Weapon", 8734, "The Ultima Weapon", 357.0, auto=11127, hp=66.0), ultima)]
