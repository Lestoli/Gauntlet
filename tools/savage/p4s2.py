"""Asphodelos: The Fourth Circle (Savage), second half. Hesperos II.

What the thorns grow out of: twelve spots on the edge. Four burst wide, eight are towers."""
from lib import *

FIGHT = Fight("p4s2", "P4S Part 2 - Hesperos II", 1009, 0x3600, "Hesperos", 508.0, auto=870, start=(0, 0))
WIDE = circle(20)


def stream(p, t): p.raid(t, 27181, 5.0, 350, "Searing Stream")
def impulse(p, t): p.raid(t, 27180, 7.0, 390, "Ultimate Impulse")
def double(p, t): p.tanks_shared(t, 28280, 5.0, 1900, "Demigod Double")


def sight(p, t):
    """Two blasts: at the two nearest, or the two furthest. The tanks see that it is them."""
    near = p.coin(); p.cast(t, 27174 if near else 27175, 5.0); p.move(t - 6.0, BOSS, 0, 0)
    if near: w = {"T1": (-3, 0), "T2": (3, 0)}; rest = [(G1[1:], (-13, 0)), (G2[1:], (13, 0))]
    else: w = {"T1": (-19, 0), "T2": (19, 0)}; rest = [(HEALS + DPS, (0, 4))]
    p.F.ranged["27176" if near else "28123"] = dict(From="caster", Order=["near" if near else "far"], With=[], Shuffle=False)
    p.spread(t + 0.2, 27176 if near else 28123, TANKS, 5.0, name="Nearsight" if near else "Farsight", base=900, by=BOSS); p.go(t + 0.1, w); p.camp(t + 0.1, rest)


def thorn(p, t0, t, key, d, r, tower):
    key = "TH" + key      # (a bare H1 is one of the unseen casters, K the boss)
    p.enemy(t0, key, 0x3601, "Akantha", *at(d, r), d + 180, until=t + 0.5); p.show(t - 0.1, 27153 if tower else 27154, by="0.0:" + key)


def burst(p, t0, t, d, key):
    """Two of the wide ones, across from each other; between them two slivers of floor."""
    for i, a in enumerate((d, d + 180)): thorn(p, t0, t, f"{key}{i}", a, 20.0, False); p.aoe(t, 27149, WIDE, *at(a, 20.0), name="Hemitheos's Fire IV", base=330)


def soak(p, t0, t, key, who):
    for i, (s, d, r) in enumerate(who):
        q = at(d, r); thorn(p, t0, t, f"{key}{i}", d, r, True); p.tower(t, 27150, *q, 4.0, [s], name="Hemitheos's Thunder III", base=150); p.go(t, {s: q})


def pull(p):
    r = p.r
    stream(p, 16.0); p.move(24.0, BOSS, 0, 0); p.mark(26, "Act 1"); p.say_cast(31.2, 27148, 4.0); stream(p, 40.4); p.say_cast(54.6, 27183, 8.0)
    d = p.one([0, 90]); burst(p, 46.0, 57.7, d, "A"); burst(p, 46.0, 63.7, d + 90, "B")
    ring = {s: d + 90 + CLOCK[s] + 22.5 for s in ALL}; soak(p, 46.0, 60.7, "C", [(s, a, 17.0) for s, a in ring.items()])
    p.go(57.6, {s: at(d + 90 + (0 if abs((a - d - 90 + 180) % 360 - 180) < 90 else 180) + (12 if math.sin(math.radians(a - d - 90)) > 0 else -12), 18.0) for s, a in ring.items()})
    p.go(63.6, {s: at(d + (0 if abs((a - d + 180) % 360 - 180) < 90 else 180) + (8 if math.sin(math.radians(a - d)) > 0 else -8), 18.0) for s, a in ring.items()}); sight(p, 70.9)

    p.mark(78, "Act 2"); p.say_cast(83.0, 28340, 4.0); double(p, 92.2); p.move(97.0, BOSS, 0, 0); p.say_cast(102.4, 27184, 4.0)
    d = p.one([0, 90]); burst(p, 98.0, 115.5, d, "D"); burst(p, 98.0, 122.5, d + 90, "E"); a = d + 90
    one, two = p.mix(["T1", "H1", "D1", "D3"]), p.mix(["T2", "H2", "D2", "D4"])
    for i, s in enumerate((one[0], one[1], two[0], two[1])): p.icon(103.5, s, 303 if i % 2 == 0 else 301)
    p.tether(103.5, one[0], two[0], 172, 12.4); p.tether(103.5, one[1], two[1], 172, 19.7); p.tether(103.5, one[2], one[3], 172, 7.0); p.tether(103.5, two[2], two[3], 172, 20.7)
    p.raid(110.4, 27158, 0, 200, "Hemitheos's Dark IV"); p.cast(112.7, 27177, 4.0)
    for i, s in enumerate(ALL): k = f"DD{s}"; p.drop(112.7 - 2.5, k, s); p.aoe(113.7, 27178, circle(6), s=2.4, name="Dark Design", mark=k, base=160)
    p.camp(110.0, [(ALL, (0, 2))])
    for t, base, key in ((115.5, a, "F"), (122.5, a + 90, "G")):
        for n, g in enumerate((one, two)):
            c = base + 180 * n; me = g[3] if key == "F" else g[2]; soak(p, 98.0, t, f"{key}{n}", [(me, c + 26, 17.5)]); rest = [s for s in g if s != me]
            p.stack(t + 0.5, 27160, g[0], rest, 6.0, name="Hemitheos's Fire III", base=560); p.camp(t, [(rest, at(c - 8, 17.8))], t + 0.8)
    p.raid(124.2, 27162, 0, 200, "Hemitheos's Aero III"); impulse(p, 129.7)

    p.mark(138, "Act 3"); p.move(138.0, BOSS, 0, 0); p.say_cast(142.9, 28341, 4.0); p.say_cast(155.1, 27185, 4.0); p.cast(161.9, 27170, 4.5); d = p.one(CARD)
    far, near = HEALS + ["D3", "D4"], TANKS + ["D1", "D2"]
    def jump(t, who, q, others): p.move(t - 0.3, BOSS, *q, deg(-q[0], -q[1]), speed=60); p.spread(t, 27171, [who], 10.0, name="Kothornos Kick", base=190); p.go(t, {who: q}, t + 0.2)
    def quake(t, aid, who, q, off): p.show(t - 0.2, aid); p.aimed(t, 27173, cone(50, 45), who, *q, name="Kothornos Quake", base=170); p.go(t, {s: (q[0] + at(off + 52 * (i - 1.5), 5.0)[0], q[1] + at(off + 52 * (i - 1.5), 5.0)[1]) for i, s in enumerate(who)}, t + 0.2)
    q1 = at(d, 14.0); jump(163.3, "T1", q1, None); p.camp(163.3, [([s for s in near if s != "T1"], at(d + 180, 3.0)), (far, at(d + 180, 8.0))]); quake(167.4, 28276, near, q1, d)
    soak(p, 156.0, 168.2, "H", [(s, d + 180 + (-66, -118, 66, 118)[i], 17.0) for i, s in enumerate(far)])
    thorn(p, 156.0, 170.2, "K", d, 20.0, False); p.push(170.2, 27152, 13.0, *at(d, 20.0), name="Hemitheos's Water IV", base=180); p.go(170.1, {s: (at(d, 20.0)[0] + at(d + 180 + 7 * (i - 3.5), 9.0)[0], at(d, 20.0)[1] + at(d + 180 + 7 * (i - 3.5), 9.0)[1]) for i, s in enumerate(ALL)}, 170.4)
    q2 = at(d + 180, 15.0); jump(173.8, "H1", q2, None); soak(p, 156.0, 174.4, "L", [(s, d + (-75, -25, 25, 75)[i], 12.0) for i, s in enumerate(near)]); p.camp(173.7, [(["H2", "D3", "D4"], (0, 0))]); quake(177.8, 27172, far, q2, d + 180)
    sight(p, 187.7); p.cast(201.8, 27179, 5.0); p.buster(201.8, 27179, 0, 850, "Heart Stake", gives=[(2939, 5.0)]); p.buster(205.0, 28279, 0, 850, "Heart Stake", on="OT", icon=None)

    p.mark(209, "Act 4"); p.move(208.0, BOSS, 0, 0); p.say_cast(214.1, 28342, 4.0); stream(p, 223.3); p.say_cast(232.5, 27186, 4.0); stream(p, 240.6)
    # Four tied to a tower, four to a wide one: they break in turns, one of each at a time.
    water, dark = p.role(); water, dark = p.mix(water), p.mix(dark); off = p.one([0, 90, 180, 270])
    for i in range(4):
        dw, dk = off + 90 * i, off + 90 * i + 45; p.enemy(228.0, f"W{i}", 0x3601, "Akantha", *at(dw, 18.0), dw + 180, until=248.0 + 7 * i); p.enemy(228.0, f"X{i}", 0x3601, "Akantha", *at(dk, 20.0), dk + 180, until=250.0 + 7 * i)
        p.icon(233.0, water[i], 300); p.icon(233.0, dark[i], 301); p.tether(233.2, f"0.0:W{i}", water[i], 173, 13.8 + 7 * i); p.tether(233.2, f"0.0:X{i}", dark[i], 173, 13.8 + 7 * i)
        t = 247.0 + 7 * i; p.spread(t, 27156, [water[i]], 6.0, name="Hemitheos's Water III", base=180); p.raid(t, 27158, 0, 150, "Hemitheos's Dark IV")
        p.tower(t + 1.0, 27150, *at(dw, 18.0), 4.0, [water[i - 1]], name="Hemitheos's Thunder III", base=150); p.aoe(t + 2.0, 27149, WIDE, *at(dk, 20.0), s=2.0, name="Hemitheos's Fire IV", base=330)
        run = {water[i]: at(dw + 180, 17.0), dark[i]: at(dk + 180, 15.0), water[i - 1]: at(dw, 17.0)}; p.go(t, {water[i]: run[water[i]], dark[i]: run[dark[i]]}, t + 0.2); p.go(t + 0.9, {water[i - 1]: at(dw - 8, 17.0)}, t + 1.1)
        p.go(t + 0.2, {s: at(dk + 180 + 14 * (k - 2.5), 5.5) for k, s in enumerate(s for s in ALL if s not in run)}); p.camp(t + 2.0, [([water[i - 1]], at(dk - 85, 14.0))])
    impulse(p, 275.8); p.move(284.0, BOSS, 0, 0); stream(p, 290.1)

    p.mark(294, "Finale"); p.say_cast(299.3, 28343, 4.0); p.say_cast(308.5, 27188, 4.0); order = p.mix(ALL); p.cast(316.0, 28344, 5.0)
    for i, s in enumerate(ALL): p.enemy(303.0, f"Z{i}", 0x3601, "Akantha", *at(45 * i + 22.5, 18.0), 45 * i + 202.5, until=348.5); p.tether(309.0, f"0.0:Z{i}", ALL[i], 173, 18.0)
    ring = {s: 45 * i + 22.5 for i, s in enumerate(ALL)}
    for i, s in enumerate(order): p.spread(316.5 + 1.4 * i, 27164, [s], 5.0, name="Fleeting Impulse", base=170); p.status(316.6 + 1.4 * i, s, 2804, 30.0, par=i + 1)
    p.go(316.4, {s: at(a, 9.0) for s, a in ring.items()}, 326.6); p.raid(327.3, 27162, 0, 200, "Hemitheos's Aero III"); p.say_cast(336.0, 27189, 4.0)
    for i, s in enumerate(order): q = at(ring[s], 17.0); p.tower(339.1 + 1.2 * i, 27150, *q, 4.0, [s], name="Hemitheos's Thunder III", base=150); p.go(339.0, {s: q}, 339.2 + 1.2 * i)
    sight(p, 353.3); stream(p, 365.4); double(p, 374.5)

    p.mark(383, "Curtain Call"); p.move(383.0, BOSS, 0, 0); p.say_cast(387.7, 27190, 4.0)
    for i in range(0, 8, 2): p.status(388.5, order[i:i + 2], 2804, 22.0 + 10.0 * (i // 2))
    def sting(t):
        f = p.r.randrange(0, 45, 5); p.cast(t, 27166, 2.4)
        for i in range(8): p.aoe(t, 27168, cone(50, 24), 0, 0, f + 45 * i, s=2.4, name="Hell's Sting", base=300); p.aoe(t + 3.1, 27169, cone(50, 24), 0, 0, f + 22.5 + 45 * i, name="Hell's Sting", base=300)
        p.clock(t - 0.1, 9.0, f + 22.5); p.clock(t + 3.0, 9.0, f + 45)
    for t in (401.0, 421.2, 450.5, 470.7): sting(t)
    for t, pr in zip((410.5, 430.5, 459.5, 479.5), zip(order[::2], order[1::2])): p.tether(t - 6.0, *pr, 172, 6.0); p.raid(t, 27162, 0, 190, "Hemitheos's Aero III"); p.go(t, {pr[0]: (-16, 0), pr[1]: (16, 0)}); p.E(t + 0.1, "must", n="far", hits=[pr[0]], on=pr[1], s=24.0, text="the thorns were not pulled out", v=True)
    impulse(p, 440.4); impulse(p, 489.9); p.mark(494, "Ultimate Impulse (enrage)"); p.enrage(504.8, 27191, 10.0)
