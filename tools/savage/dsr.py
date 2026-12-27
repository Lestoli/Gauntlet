"""Dragonsong's Reprise (Ultimate), whole: the Vault's knights, Ser Charibert, King Thordan, Nidhogg, the Eyes, Haurchefant,
King Thordan again, Nidhogg and Hraesvelgr, Dragon-king Thordan.

When things happen: cactbot's timeline and BossMod's states. Shapes, spots and who takes what: BossMod's modules. Nidhogg's dives, both
trios of the second Thordan, Wroth Flames and the exaflares: the simulator's own scenarios of those, taken from recordings. What none
of them say is guessed and is listed in NOTES.md. Each phase's clock is its own. The duty keeps every phase's floor in one place and
its sky says which is shown.
"""
from lib import *

SKYBLIND, PREY, BOILING, FREEZING, PYRETIC, DOOM, CHAINS = 2661, 562, 2898, 2899, 960, 2976, 769
LINE1, HIGH, SPINE, ELUSIVE, CLAW, FANG = 3004, 2755, 2756, 2757, 2775, 2776
SPREADING, ENTANGLED, VOW, ATONED, SHOCKED, LIGHT, SWORD = 2758, 2759, 2896, 2897, 2833, 943, 2056
FULL = circle(100.0, Centre="caster"); rest = HEALS + DPS
SWORDSMAN = 0x1000100C9
DRESS = dict(AD=(SWORDSMAN, [0x20001, 0x20001, 0x0, 0x20001]), GR=(0x500010194, [0x10002, 0x10002, 0x0, 0x40001]), CH=(0x4000E03E9, [0x10004, 0x10004, 0x0, 0xA0001]),
             NO=(0x400160321, [0x30004, 0x30004, 0x0, 0xC0001]), GU=(0x200300191, [0x30002, 0x30002, 0x0, 0x60001]), IG=(0x3000901F5, [0x30003, 0x30003, 0x0, 0x90001]),
             PA=(0x8000501F5, [0x20003, 0x20003, 0x0, 0x80001]), VE=(0x4001401F5, [0x10003, 0x10003, 0x0, 0x70001]), ZE=(0x3002305DD, [0x10001, 0x10001, 0x0, 0x10001]),
             JA=(SWORDSMAN, [0x30001, 0x30001, 0x0, 0x30001]), HE=(0x200300191, [0x20002, 0x20002, 0x0, 0x50001]), HA=(0x400160321, [0x20004, 0x20004, 0x0, 0xB0001]))
KNIGHT = dict(AD=(0x3139, "Ser Adelphel"), GR=(0x313A, "Ser Grinnaux"), CH=(0x313B, "Ser Charibert"), ZE=(0x3130, "Ser Zephirin"), JA=(0x3158, "Ser Janlenoux"), VE=(0x3159, "Ser Vellguine"),
              PA=(0x315A, "Ser Paulecrain"), IG=(0x315B, "Ser Ignasse"), HE=(0x315C, "Ser Hermenost"), GU=(0x315D, "Ser Guerrique"), HA=(0x315E, "Ser Haumeric"), NO=(0x315F, "Ser Noudenet"))
THORDAN = (0x1002805DD, [0x0, 0x20001]); NIDHOGG = (0x100011F49, []); AIM = 18809
FIGHT = Fight("dsr", "Dragonsong's Reprise (Ultimate)", 968, 0x3139, "Ser Adelphel", 141.0, radius=22.0, square=True, auto=25531, start=(0, -5), wears=DRESS["AD"], floors={i: 4 for i in range(9)})


def spread_(c, r, seats): return {s: (c[0] + at(360 / len(seats) * i, r)[0], c[1] + at(360 / len(seats) * i, r)[1]) for i, s in enumerate(seats)}
def far(p, t, a, b, s, text): p.E(t, "must", n="far", hits=[a], on=b, s=s, text=text, v=True)
def knight(p, t, k, x, z, f, until=None, tag="", **more):
    """One of the twelve, stepping out of thin air, and back into it."""
    a = p.enemy(t, k + tag, *KNIGHT[k], x, z, f % 360, dress=DRESS[k], until=until and until + 1.4, **more); p.E(t + 0.02, "line", a=a, id=4562)
    if until: p.E(until, "line", a=a, id=4573)
    return a
def rush(p, t, who, a, b, width, aid, base, name, s=0.0):
    """A charge down a line, the body with it."""
    f = deg(b[0] - a[0], b[1] - a[1]); p.E(t - max(s, 0.1) - 0.04, "turn", a=who, f=f)
    if s: p.aoe(t, aid, rect(float(DRAWN.get(aid, [0, 52])[1]), width), by=who, f=f, name=name, base=base, s=s)
    else:
        p.F.info(aid, name, base, dict(Kind="charge", HalfWidth=width / 2.0))
        p.E(t, "act", a=who, id=aid, x=p.X(a[0]), z=p.Z(a[1]), ax=p.X(b[0]), az=p.Z(b[1]), f=f, gives=p.g("T1", [(DDOWN, 20.0)]))
    p.E(t + 0.05, "walk", a=who, x=p.X(b[0]), z=p.Z(b[1]), f=f, s=70.0)
def aimat(p, t, keep, seat, x, z, shape):
    """Where somebody stood as a cone was aimed at them: nothing seen or felt."""
    p.F.info(AIM, "", 0, shape, AimFirst=True); p.E(t, "act", a=p.helper(t - 0.3, t, x, z), id=AIM, x=0, z=0, f=0.0, on=seat, hits=[seat], keep=keep)
def raise_(p, t, *who):
    for a in who: p.E(t, "tg", a=a, v=True)


# ------------------------------------------------------------------------------------------------ Ser Adelphel and Ser Grinnaux, Ser Charibert behind them
def knights(p):
    F = p.F; p.sky(0.0, 2, 0.0); gr = "0.0:GR"; K1, K2 = (0, -8.5), (0, 0)
    p.begin(-5, -6); p.enemy(0.0, "GR", *KNIGHT["GR"], 3.5, 0, 0, hp=16.0, pair=True, dress=DRESS["GR"]); T1, T2 = (-6, -10.5), (4, -5)
    ch = "0.0:CH"; home = [(["T1"], T1), (["T2"], T2), (rest, (0, 5))]
    def holy(t, base=330): p.raid(t, 25300, 4.0, base=base, name="Holiest of Holy")
    p.camp(4.0, home, 11.0); holy(10.0)
    # ---- in with Grinnaux; Adelphel throws himself at a tank and cleaves; then a stack
    p.mark(14.0, "Empty Dimension and Holy Shield Bash"); p.move(15.5, gr, 0, 0, 0, speed=6.0); p.move(15.5, BOSS, -12.0, -4.6, 90, speed=8.0)
    p.tether(18.4, BOSS, "T1", 84, 4.8); p.aoe(23.2, 25306, donut(6, 70), s=5.0, by=gr, name="Empty Dimension", base=900)
    p.camp(22.4, [(["T1"], (3.4, -4.4)), (["T2"], (0, 3.6)), (rest, (0, 4.2))], 23.5, exact=True)
    p.E(23.1, "turn", a=BOSS, f=90.0); F.info(25297, "Holy Shield Bash", 620, dict(Kind="charge", HalfWidth=4.0)); p.E(23.2, "act", one=True, a=BOSS, id=25297, x=p.X(-12), z=p.Z(-4.6), ax=p.X(4.5), az=p.Z(-4.6), f=90.0, hits=["T1"]); p.E(23.25, "walk", a=BOSS, x=p.X(1.4), z=p.Z(-4.5), f=90.0, s=60.0)
    F.info(25299, "Holy Bladedance", 190, cone(16, 90), AimFirst=True); p.show(25.3, 25298, f=90.0); p.busy.append((18, 28.5))
    for i in range(6): p.E(25.3 + 0.48 * i, "act", a=BOSS, id=25299, x=0, z=0, f=0.0, on="T1", hits=["T1"])
    p.go(24.6, {"T1": (5.0, -4.6)}, 28.0, exact=True); knight(p, 20.5, "CH", 0, -17, 180, until=30.0, tag="A"); who = p.one(rest)
    p.stack(28.2, 25309, who, [s for s in ALL if s != "T1"], 4.0, base=950, name="Heavensblaze", s=5.0, by="0.0:CHA", icon=None); p.icon(23.4, who, 62)
    p.camp(27.8, [(["T2"] + rest, (0, 5.2))], 28.5, exact=True); p.move(30.0, BOSS, -5, -6, 0, speed=6.0); p.camp(31.5, home, 34.0)
    # ---- Hyperdimensional Slash: four lines to the walls, each leaving a tear there, and a cone for the other four; then the other way round
    p.mark(33.0, "Hyperdimensional Slash"); p.move(36.5, gr, 0, 0, 180, speed=8.0)
    p.E(38.3, "tg", a=BOSS, v=False); p.E(38.3, "tg", a=gr, v=False); p.leave(38.4, BOSS, tg=False); p.busy.append((37, 55)); knight(p, 37.0, "CH", 0, 0, 180, until=54.0, tag="B")
    a, b = p.role(); a = p.mix([*a[:2], *b[:2]]); b = [s for s in p.mix(ALL) if s not in a]; north = [300, 330, 30, 60]; south = [240, 210, 150, 120]
    for t, aid, four, others, walls, way in ((43.6, 25302, a, b, north, 180), (50.7, 25365, b, a, south, 0)):
        if aid == 25302: p.say_cast(t, aid, 5.0, by=gr)
        else: p.show(t, aid, by=gr)
        for s in four: p.icon(t - 4.9, s, 234)
        p.aimed(t + 1.2, 25303, rect(70, 8), four, 0, 0, base=240, name="Hyperdimensional Slash"); lead = others[0]
        p.stack(t + 1.2, 25582, lead, others, base=620, name="Hyperdimensional Slash (cone)", shape=cone(40, 120), by="0.0:CHB")
        p.go(t + 0.8, {**{s: at(q, 19.6) for s, q in zip(four, walls)}, **spread_(at(way, 5.0), 0.8, others)}, t + 1.4, exact=True)
        for i, q in enumerate(walls):
            x, z = (max(-21.0, min(21.0, v)) for v in at(q, 24.0)); k = p.enemy(t + 1.7, f"TEAR{way}{i}", 0x330F, "Aetherial Tear", x, z, 180, until=68.0); p.zone(t + 2.6, f"TEAR{way}{i}", "circle", x, z, 3.0, d=66.0 - t, why="an Aetherial Tear")
    p.arrive(54.3, -5, -6, 0.0, tg=False); p.target(54.8, True); p.target(54.8, True, gr); F.info(25308, "Faith Unmoving", 0, circle(80.0, Centre="caster"))
    # ---- Faith Unmoving into Shining Blade: Adelphel crosses from wall to wall, and what he crosses goes off after him
    def faith(t, s=4.0): F.knocks["25308"] = dict(Distance=16.0, From="caster", Delay=0.3, All=False); p.E(t - s, "cast", a=gr, id=25308, s=s - 0.3, f=0.0); p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0), id=25308, x=p.X(0), z=p.Z(0), f=0.0, hits=list(ALL))
    p.mark(54.0, "Shining Blade"); edge = p.r.randrange(4) * 90; w = p.one([90, -90]); A, B = at(edge, 21.0), at(edge + w, 21.0); C, D = (-B[0], -B[1]), (-A[0], -A[1])
    faith(59.8); p.raid(60.9, 25300, 4.0, base=330, name="Holiest of Holy"); p.go(59.4, {s: at(edge + 180 - w * 0.5 + 5 * (i - 3.5), 2.6) for i, s in enumerate(ALL)}, 59.9, exact=True); p.busy.append((55.5, 71))
    p.leave(62.3 - 0.9); p.arrive(62.4, *A, (edge + 180) % 360, tg=False, lead=0.2)
    def ball(t, u, x, z): k = p.enemy(t, f"BALL{int(t * 100)}{int(x)}", 0x330E, "Brightsphere", x, z, 180, until=u + 0.6); p.aoe(u, 25295, circle(9), x, z, s=1.0, by=k, name="Bright Flare", base=700)
    ball(63.4, 65.2, *A)
    for i, (P, Q) in enumerate(((A, B), (B, C), (C, D), (D, A))):
        t = 63.4 + 1.1 * i; rush(p, t, BOSS, P, Q, 6.0, 25294, 700, "Shining Blade"); mids = [((P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2)] if i % 2 == 0 else [(P[0] * 7.5 / 22, P[1] * 7.5 / 22), (Q[0] * 7.5 / 22, Q[1] * 7.5 / 22)]
        for j, m in enumerate(mids + ([Q] if i < 3 else [])): ball(t + 0.15 + 0.08 * j, t + 2.0 + 0.3 * j, *m)
    p.leave(67.6, tg=False); p.solve(60.6, 69.5); p.buster(69.3, 25301, 0, base=760, name="Execution", r=5.0, icon=None); p.arrive(69.3, -4, -6, 0.0, tg=False); p.target(70.8, True); p.target(67.5, False, gr); p.target(70.8, True, gr)
    p.camp(73.0, home, 76.0)
    # ---- Heavensflame: paired off and chained, thrown to the walls, and a blast on everybody
    p.mark(74.0, "Heavensflame"); p.move(75.0, gr, 0, 0, 0, speed=6.0); ch = knight(p, 79.0, "CH", 0, -15, 180, until=92.0, tag="C"); p.say_cast(88.2, 25310, 7.0, by=ch)
    sup, dps = p.mix(SUP), p.mix(DPS); F.info(25312, "Holy Chain", 0, dict(Kind="none"))
    for i, (x, y) in enumerate(zip(sup, dps)):
        p.icon(81.2, [x, y], 281 + i); p.tether(85.2, x, y, 9, 2.2); p.status(85.2, [x, y], CHAINS, 2.4); far(p, 88.3, x, y, 30.0, "Holy Chain")
    p.go(85.8, {**{s: at(45 * i, 2.2) for i, s in enumerate(sup)}, **{s: at(45 * i + 180, 2.2) for i, s in enumerate(dps)}}, 86.25, exact=True); faith(86.2)
    p.spread(88.8, 25311, ALL, 10.0, name="Heavensflame", base=260); p.go(88.4, {**{s: at(45 * i, 19.0) for i, s in enumerate(sup)}, **{s: at(45 * i + 180, 19.0) for i, s in enumerate(dps)}}, 89.0, exact=True); p.camp(94.0, home, 96.0)
    # ---- in with Grinnaux, or out from him
    p.mark(98.0, "Empty or Full Dimension"); empty = p.coin(); holy(102.2)
    p.aoe(104.2, 25306 if empty else 25307, donut(6, 70) if empty else circle(6), s=5.0, by=gr, name="Empty Dimension" if empty else "Full Dimension", base=900)
    p.camp(103.7, [(["T1"], (-3, -3) if empty else (-6, -10.5)), (["T2"], (3, -3) if empty else (5, -8)), (rest, (0, 3) if empty else (0, 10))], 104.4, exact=True)
    p.camp(107.0, home, 110.0); holy(122.2)
    # ---- both still up: each strengthens the other, and that is that
    p.mark(119.0, "Enrage"); p.say_cast(127.4, 25292, 3.0); p.say_cast(127.4, 25293, 3.0, by=gr); p.cast(133.6, 25308, 4.0, by=gr); p.cast(133.6, 25300, 4.0)
    F.info(25368, "Holiest of Holy (enrage)", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(133.7, "act", a=BOSS, id=25368, x=0, z=0, f=0.0)


# ------------------------------------------------------------------------------------------------ Ser Charibert, once for each time the story goes this way
def charibert(p, saved=False):
    F = p.F; p.sky(0.0, 2, 0.0); p.begin(0, 0, 180); p.busy.append((0, 60)); T = 0.0
    p.cast(35.9, 25316, 35.4)
    p.mark(0.6, "Spear of the Fury"); z = knight(p, 0.5, "ZE", 0, -21, 180, until=13.0); h = p.enemy(3.0, "HF", 0x333D, "Haurchefant", 0, -8.5, 0, until=36.0)
    p.aoe(10.0, 25314, rect(22, 10), s=9.4, by=z, f=180.0, name="Spear of the Fury", base=2000)
    if saved: p.E(3.2, "lbfull"); p.E(6.6, "lb")
    p.raid(10.6, 25315, 0, base=240 if not saved else 180, name="Shockwave", by=z)
    p.camp(8.5, [(ALL, (0, 9.0))], 11.0)
    # ---- the two nearest him, four times over; and each is a blast to be left somewhere, eight seconds on
    p.mark(11.5, "Brightwing"); two = p.mix([list(q) for q in PAIRS]); two = [[a, b] for a, b in two]
    for n, (a, b) in enumerate(two):
        t = 15.9 + 5.0 * n; F.info(25369, "Brightwing", 250, cone(18, 30), AimFirst=True)
        p.baited(t, 25369, cone(18, 30), [0, 1], 0, 0, base=250, name="Brightwing", by=BOSS, stands=[a, b], gives=None)
        p.go(t - 0.4, {a: at(110, 4.0), b: at(250, 4.0)}, t + 0.1, exact=True); p.status(t + 0.15, [a, b], SKYBLIND, 7.9 - 2.4)
        for s, sg in ((a, 1), (b, -1)):
            k = f"SB{s}"; p.drop(t + 5.4, k, s); p.aoe(t + 7.9, 25370, circle(3), s=2.5, mark=k, name="Skyblind", base=600)
            p.go(t + 5.2, {s: at(74 * sg, 13.0)}, t + 5.45, exact=True); p.go(t + 7.4, {s: at(58 * sg, 8.5 + 0.8 * n)}, t + 11.0)
        waiting = [s for q in two[n + 1:] for s in q]; p.go(t - 0.5, {s: at(180 + 12 * (i - (len(waiting) - 1) / 2), 9.0) for i, s in enumerate(waiting)}, t + 0.2)
    F.info(25316, "Pure of Heart", 380, circle(80.0, Centre="caster")); p.E(35.9, "act", a=BOSS, id=25316, x=0, z=0, f=0.0, hits=list(ALL)); p.target(37.8, False); p.leave(37.9, tg=False)
    if saved:
        # ---- the spear itself, to be broken before it goes through him
        p.mark(38.0, "Pierce"); sp = p.enemy(37.6, "SPEAR", 0x2E22, "Spear of the Fury", 0, -12.5, 180, hp=1.1, add=True, until=54.0); p.camp(41.0, [(TANKS, (0, -9.5)), (MELEE, (0, -9)), (HEALS + RANGED, (0, 2))], 44.0)
        p.cast(52.0, 26971, 11.0, by=sp); F.info(26971, "Pierce", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(52.0, "act", a=sp, id=26971, x=0, z=0, f=0.0, hits=None)
def interlude(p): charibert(p, True)


# ------------------------------------------------------------------------------------------------ King Thordan
def mights(p, t, on="T1", aid=25541):
    p.F.info(aid, "Ascalon's Might", 330, cone(50, 60), AimFirst=True)
    for i in range(3): p.E(t + 1.63 * i, "act", a=BOSS, id=aid, x=0, z=0, f=0.0, on=on, hits=[on])
    p.busy.append((t - 1.0, t + 5.0))
def concealed(p, t, frm, by=BOSS):
    """Ascalon's Mercy Concealed: a cone at where each of them stood as the bar ended."""
    p.say_cast(t, 25544, 3.0, by=by)
    for s in ALL: aimat(p, t + 0.1, f"MC{int(t)}{s}", s, *frm, cone(50, 30)); p.aoe(t + 1.6, 25545, cone(50, 30), *frm, s=1.5, like=f"MC{int(t)}{s}", name="Ascalon's Mercy Concealed", base=700)
def rounds(p, t, *ks, r=12.0):
    """Knights of the Round: up they come behind him."""
    p.show(t, 25581); [knight(p, t + 0.3, k, *at(360 / len(ks) * i + 15, r), (360 / len(ks) * i + 195) % 360, until=t + 9.8, tag="R") for i, k in enumerate(ks)]
def heel(p, t, tank="MT"):
    p.buster(t, 25543, 4.0, base=900, name="Heavenly Heel", on="T1", icon=218)

def thordan(p):
    F = p.F; p.sky(0.0, 2, 0.0); p.begin(0, 0, 0); party = [(["T1"], (0, -6)), (["T2"], (3, 5)), (rest, (0, 6))]
    p.mark(2.0, "Ascalon's Mercy Concealed"); concealed(p, 7.0, (0, 0)); p.clock(6.7, 7.0, until=7.2); p.solve(7.0, 8.7); p.camp(9.9, party, 16.0); mights(p, 10.2)
    # ---- Strength of the Ward: charges but for one line, the earth rolling out from the middle, cones from behind
    p.mark(16.5, "Strength of the Ward"); p.show(16.2, 25540); rounds(p, 17.3, "IG", "VE", "PA", "GU", "ZE", "HE"); p.say_cast(24.4, 25555, 4.0); p.leave(27.4)
    ax = p.r.randrange(4) * 45; gu = knight(p, 29.6, "GU", 0, 0, 180, until=37.5, tag="S"); lines = [q for q in (0, 45, 90, 135) if q != ax]
    for k, q in zip(("IG", "VE", "PA"), lines):
        q = (q + 180 * p.coin()) % 360; a = at(q, 23.0); who = knight(p, 29.6, k, *a, q + 180, tag="S", until=39.0); rush(p, 37.0, who, a, at(q + 180, 23.0), 16.0, 25556, 900, "Spiral Thrust", s=6.0)
    def quake(t, x=0.0, z=0.0, by=gu):
        p.say_cast(t - 1.7, 25557, 4.3, by=by); shapes = [circle(6), donut(6, 12), donut(12, 18), donut(18, 24), donut(24, 30)]
        for i, sh in enumerate(shapes): p.aoe(t + 1.9 * i, 25558 + i, sh, x, z, s=6.0 if not i else 0.0, name="Heavy Impact", base=700)
    quake(37.0); one, two = p.mix([G1, G2]); spots = {s: xz for e, g in ((ax, one), (ax + 180, two)) for s, xz in zip(g, (at(e - 19, 19.5), at(e + 19, 19.5), at(e, 13.0), at(e, 19.6)))}
    p.arrive(33.4, *(TH := at(ax + 90, 19.0)), tg=False); p.say_cast(36.7, 25548, 5.7); p.camp(29.0, [(ALL, (0, 4))], 30.4)
    p.go(36.4, spots, 37.2, exact=True); p.spread(37.05, 25549, ALL, 5.0, name="Lightning Storm", base=240); p.solve(36.9, 41.0); concealed(p, 42.1, TH)
    p.go(41.9, {**spread_(at(ax, 1.2), 0.5, one), **spread_(at(ax + 180, 1.2), 0.5, two)}, 42.25, exact=True); p.solve(38.0, 45.0)
    # ---- the second half: leaps on three, a stack, a tank each side of it for the shield bash; then towers for all but them
    p.mark(45.0, "Skyward Leap and Holy Shield Bash"); q = p.r.randrange(8) * 45; leapt = p.mix(p.one([HEALS + MELEE, HEALS + RANGED, DPS, rest]))[:3]; stay = [s for s in rest if s not in leapt]
    ig, ve, pa = (knight(p, 46.0, k, *at(q + 180 + o, 9.0), q, until=55.0, tag="L") for k, o in (("IG", -25), ("VE", 0), ("PA", 25))); ad, ja = (knight(p, 46.0, k, *at(q + o, 4.0), q + o, until=59.5, tag="L") for k, o in (("AD", -60), ("JA", 60)))
    gl = knight(p, 43.4, "GR", *at(q + 180, 1.5), q, until=54.5, tag="L"); p.say_cast(51.1, 25563, 8.0, by=gl)
    for o, r in ((0, 0.0), (52, 12.0), (308, 12.0), (140, 12.0), (220, 12.0)): p.aoe(52.1, 25564, circle(9), *at(q + o, r), s=9.0, name="Dimensional Collapse", base=700)
    for s in leapt: p.icon(47.2, s, 330)
    for a, s, o in ((ad, "T1", -18), (ja, "T2", 18)): p.tether(47.2, a, s, 84, 6.4)
    p.say_cast(51.8, 25550, 4.7); mk = p.one(stay); p.icon(47.2, mk, 62); p.stack(52.1, 25551, mk, stay + TANKS, 8.0, base=900, name="the Dragon's Rage")
    F.info(25565, "Skyward Leap", 420, circle(24, Centre="target"))
    p.go(51.6, {**{s: at(q + o, 19.5) for s, o in zip(leapt, (100, 180, 260))}, "T1": at(q - 18, 19.5), "T2": at(q + 18, 19.5), **spread_(at(q, 19.0), 0.7, stay)}, 53.1, exact=True)
    for a, s in zip((ig, ve, pa), leapt): p.E(53.0, "act", one=True, a=a, id=25565, x=0, z=0, f=0.0, on=s, hits=[s])
    F.info(25299, "Holy Bladedance", 190, cone(16, 90), AimFirst=True)
    for a, s, o in ((ad, "T1", -18), (ja, "T2", 18)):
        x, z = at(q + o, 16.5); fx, fz = at(q + o * 60 / 18, 4.0); f = deg(x - fx, z - fz); F.info(25297, "Holy Shield Bash", 620, dict(Kind="charge", HalfWidth=4.0)); p.E(53.35, "turn", a=a, f=f); p.E(53.4, "act", one=True, a=a, id=25297, x=p.X(fx), z=p.Z(fz), ax=p.X(at(q + o, 20.0)[0]), az=p.Z(at(q + o, 20.0)[1]), f=f, hits=[s]); p.E(53.45, "walk", a=a, x=p.X(x), z=p.Z(z), f=f, s=60.0)
        p.show(55.3, 25298, by=a, f=(q + o) % 360)
        for i in range(6): p.E(55.4 + 0.42 * i, "act", a=a, id=25299, x=0, z=0, f=0.0, on=s, hits=[s])
        p.go(53.2, {s: at(q + o, 19.6)}, 58.4, exact=True)
    he = knight(p, 46.0, "HE", *at(q + 180, 14.0), q, until=58.0, tag="L"); p.say_cast(54.0, 25566, 8.2, by=he)
    for s, o in zip(leapt + stay, (120, 180, 240, 0, 60, 300)): x, z = at(q + o, 12.0 if o else 8.0); p.tower(56.8, 25567, x, z, 3.0, [s], s=11.0, name="Conviction", base=170); p.go(56.3, {s: (x, z)}, 56.95, exact=True)
    p.arrive(57.4, 0, 0, 0.0); p.camp(63.0, party, 65.0); p.mark(60.0, "Heavenly Heel"); p.raid(65.0, 25542, 6.0, base=360, name="Ancient Quaga"); heel(p, 75.2); mights(p, 78.4, "T2")
    p.go(78.0, {"T2": (0, -6), "T1": (4, 5)}, 83.0)
    # ---- Sanctity of the Ward: two gazes, two swordsmen round the room, and Zephirin at each half in turn
    p.mark(84.0, "Sanctity of the Ward"); p.show(84.5, 25540); rounds(p, 85.6, "AD", "JA", "ZE", "CH", "HA", "HE"); p.say_cast(92.7, 25569, 4.0); p.leave(95.7)
    side = p.one([1, -1]); south = p.coin(); f0 = 180 if south else 0; way = p.one([1, -1]); ze = knight(p, 97.6, "ZE", 0, 0, 0, until=112.0, tag="Z"); eye = p.r.randrange(8); em = p.mix(ALL); half = {0: G1, 1: G2}
    def runs(x0, face, cw):
        P = [(x0, 0.0), at(face, 20.5), at(face + 112.5 * cw, 20.5), at(face + 225 * cw, 20.5)]; return P
    # both turn the same way round: one sets off north, the other south
    track = {"AD": runs(5.0, f0, way), "JA": runs(-5.0, f0 + 180, way)}; haz = []
    for k, P in track.items():
        a = knight(p, 97.6, k, *P[0], f0 if k == "AD" else f0 + 180, until=112.0, tag="Z")
        def orb(t, u, x, z, n): b = p.enemy(t, f"ORB{k}{n}", 0x330E, "Brightsphere", x, z, 180, until=u + 0.6); p.aoe(u, 25295, circle(9), x, z, s=1.0, by=b, name="Bright Flare", base=700); haz.append((u, circle(9), x, z, 0.0))
        orb(105.9, 108.0, *P[0], 0)
        for i in range(3):
            t = 105.9 + 1.9 * i; rush(p, t, a, P[i], P[i + 1], 6.0, 25570, 700, "Shining Blade"); haz.append((t, rect(math.dist(P[i], P[i + 1]), 6), *P[i], deg(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1])))
            for j, g in enumerate([.5, 1.0] if i == 0 else [1 / 3, 2 / 3, 1.0]): orb(t + 0.2 + 0.1 * j, round(t + 2.4 + 0.12 * j, 2), P[i][0] + (P[i + 1][0] - P[i][0]) * g, P[i][1] + (P[i + 1][1] - P[i][1]) * g, 3 * i + j + 1)
    p.map(103.2, eye, 0x00020001); p.map(107.4, eye, 0x00400020); p.map(106.4, eye, 0x00100001)
    p.arrive(100.6, 0, -19.5, 180.0, tg=False); p.say_cast(105.4, 25552, 4.0); ex, ez = at(45 * eye, 40.0)
    F.info(25553, "the Dragon's Gaze", 0, circle(100, Centre="caster"), Gaze="away"); F.info(25554, "the Dragon's Glory", 0, circle(100, Centre="caster"), Gaze="away")
    p.E(106.55, "act", a=BOSS, id=25553, x=0, z=0, f=180.0); p.E(106.55, "act", a=p.helper(106.0, 106.6, ex, ez), id=25554, x=p.X(ex), z=p.Z(ez), f=0.0)
    lead = [p.one(HEALS + DPS), None]; lead[1] = p.one([s for s in rest if (s in G1) != (lead[0] in G1)]); p.icon(100.9, lead[0], 50); p.icon(100.9, lead[1], 51)
    teams = [G1 if lead[i] in G1 else G2 for i in (0, 1)]; best = None; apart = lambda t, x, z: math.hypot(x, z) < 5.0
    for sgn in (0, 180):
        for start in range(0, 180, 15):
            s0 = at(start, 16.5); s0 = (round(s0[0] / 1.5) * 1.5, round(s0[1] / 1.5) * 1.5); r_ = route(p, haz, s0, 104.6, grow=1.2, step=1.5, speed=5.8, bad=apart) or route(p, haz, s0, 104.6, grow=0.9, step=1.5, speed=6.0, bad=apart)
            if r_ and (best is None or sum(math.dist(u[1:], v[1:]) for u, v in zip(r_, r_[1:])) < best[0]): best = (sum(math.dist(u[1:], v[1:]) for u, v in zip(r_, r_[1:])), s0, r_)
    if best:
        _, s0, path = best
        for g, sg in ((teams[0], 1), (teams[1], -1)): p.go(104.3, spread_((s0[0] * sg, s0[1] * sg), 0.7, g), 104.7, exact=True); follow(p, [(t, x * sg, z * sg) for t, x, z in path], g)
    else: p.warn.append("caught: no way round Sanctity")
    for i, t in enumerate((106.2, 108.0, 109.8, 111.6)):
        who = lead[i % 2]; p.stack(t, 25571, who, teams[i % 2], 6.0, base=330, name="Sacred Sever", by=ze); 
    # ---- the second half: storms on four, stakes, towers, two hunted round the rim, thrown out to the last towers
    p.E(112.4, "line", a=BOSS, id=7737); p.mark(112.5, "Hiemal Storm and towers"); hunt = p.one([SUP, DPS]); other = DPS if hunt is SUP else SUP; order = p.mix(hunt); q0 = p.one([0, 90]); prey = order[:2]; quad = {order[0]: q0, order[1]: q0 + 180, order[2]: q0 + 90, order[3]: q0 + 270}
    for s, o in zip(p.mix(other), (0, 90, 180, 270)): quad[s] = o
    pr = {o: [s for s in ALL if quad[s] % 360 == o] for o in (0, 90, 180, 270)}
    ha, he, cf = knight(p, 113.4, "HA", -6, 0, 90, until=127.0, tag="Y"), knight(p, 113.4, "HE", 0, 6, 0, until=142.0, tag="Y"), knight(p, 113.4, "CH", 6, 0, 270, until=127.0, tag="Y")
    p.icon(114.0, prey, 285); p.status(114.0, prey, PREY, 25.0); cold = [s for s in ALL if s in other]
    p.say_cast(123.3, 25574, 7.0, by=ha); p.say_cast(123.3, 28590, 7.0, by=cf)
    for o in INTER: x, z = at(o, 12.0); p.aoe(123.8, 28591, circle(7), x, z, s=7.5, name="Heavens' Stake", base=700)
    p.aoe(123.8, 28592, donut(15, 30), 0, 0, s=7.5, name="Heavens' Stake", base=700)
    for i, s in enumerate(cold): p.spread(123.8, 25575, [s], 7.0, name="Hiemal Storm", base=300); p.E(124.4, "obj", a=f"0.0:ICE{s}", id=0x1EB682, x=0, z=0, at=s, tl=1, tgt=5)
    
    for o in (0, 90, 180, 270):
        c = next(s for s in pr[o] if s in cold); h = next(s for s in pr[o] if s not in cold); p.go(123.3, {c: at(o, 11.5), h: at(o, 11.0)}, 123.95, exact=True)
    F.actions["25575"]["Split"] = True; F.actions["25575"]["Base"] = 520000.0
    for e in p.ev:
        if e["k"] == "act" and e["id"] == 25575: e["hits"] = list(pr[quad[e["on"]] % 360]); e.pop("one", None)
    towers1 = {}
    for o in (0, 90, 180, 270):
        c = next(s for s in pr[o] if s in cold); h = next(s for s in pr[o] if s not in cold)
        if h in prey: towers1[h] = at(o, 18.0); towers1[c] = at(o + p.one([45, -45]), 6.0) if p.coin(0.6) else at(o + p.one([30, -30]), 18.0)
        else:
            w_ = p.mix([-30, 0, 30])[:2]; towers1[h] = at(o + w_[0], 18.0); towers1[c] = at(o + w_[1], 18.0)
    seen = []
    for s, xz in list(towers1.items()):
        if any(math.dist(xz, y) < 3 for y in seen): o = quad[s]; xz = towers1[s] = at(o + 30, 18.0) if not any(math.dist(at(o + 30, 18.0), y) < 3 for y in seen) else at(o - 30, 18.0)
        seen.append(xz)
    p.say_cast(125.2, 29563, 9.2, by=he)
    for s, (x, z) in towers1.items(): p.tower(127.95, 29564, x, z, 3.0, [s], s=12.0, name="Conviction", base=170); p.go(127.5, {s: (x, z)}, 128.05, exact=True)
    # ---- the comets
    no = knight(p, 121.0, "NO", 0, -6, 180, until=142.0, tag="Y"); p.say_cast(128.7, 25576, 12.0, by=no); spin = p.one([1, -1]); F.info(25577, "Holy Comet", 260, circle(5, Centre="target"))
    for n in range(7):
        t = 129.6 + 1.4 * n
        for s in prey:
            q_ = quad[s] + spin * (8 + 25 * n); p.go(t - 0.1, {s: at(q_, 19.4)}, t + 0.05, exact=True); p.enemy(t + 0.1, f"COM{s}{n}", 0x312F, "Holy Comet", *at(q_, 19.4), 180, until=143.0); p.spread(t, 25577, [s], 5.0, name="Holy Comet", base=95)
    rest_ = [s for s in ALL if s not in prey]; last = {s: (quad[s] + 180) % 360 for s in prey}; free = [o for o in range(0, 360, 45) if o not in last.values()]
    for s in sorted(rest_, key=lambda s: quad[s] % 360): o = min(free, key=lambda o: abs((o - quad[s] - (20 if s in cold else -20) + 180) % 360 - 180)); free.remove(o); last[s] = o
    gb = knight(p, 134.0, "GR", 0, 0, 0, until=142.0, tag="Y"); F.info(25308, "Faith Unmoving", 0, circle(80.0, Centre="caster")); F.knocks["25308"] = dict(Distance=16.0, From="caster", Delay=0.3, All=False)
    p.E(139.12, "play", a=gb, id=25308); p.E(135.1, "cast", a=gb, id=25308, s=3.7, f=0.0); p.E(139.1, "act", a=p.helper(138.8, 139.1, 0, 0), id=25308, x=p.X(0), z=p.Z(0), f=0.0, hits=rest_)
    for s in prey: p.E(137.2, "brace", who=s)
    p.go(130.9, {s: at(quad[s] + (20 if s in cold else -20), 6.0) for s in rest_}, 132.0); p.go(138.6, {s: at(last[s], 2.0) for s in rest_}, 139.2, exact=True); p.go(140.6, {s: at(last[s], 18.0) for s in ALL}, 142.0, exact=True); p.say_cast(139.2, 28650, 8.2, by=he)
    for s in ALL: x, z = at(last[s], 18.0); p.tower(141.9, 28651, x, z, 3.0, [s], s=11.0, name="Conviction", base=170)
    # ---- Ultimate End, and the two swings
    p.mark(145.0, "Ultimate End"); p.E(145.0, "put", a=BOSS, x=p.X(0), z=p.Z(0), f=0.0, v=True, warp=True); p.E(145.2, "line", a=BOSS, id=7747)
    p.target(146.5, True); p.camp(149.0, party, 152.0); p.show(146.6, 25532); p.leave(156.0, tg=True)
    p.arrive(158.4, 0, 0, 0.0, tg=False); p.show(160.1, 25533); p.raid(160.1, 25534, 0, base=620, name="Ultimate End"); p.show(165.8, 25535); p.target(165.0, True); p.busy.append((158, 167))
    for t in (172.4, 180.9):
        left = p.coin(); p.mark(t - 4.0, "Broad Swing"); p.say_cast(t, 25537 if left else 25536, 3.0, f=0.0); sides = [(300, 60, 180), (60, 300, 180)][0 if left else 1]
        for i, f in enumerate(sides): p.aoe(t + 0.8 + i, 25538, cone(40, 120), by=BOSS, f=float(f), name="Broad Swing", base=700)
        a, b, c = sides; p.camp(t + 0.4, [(ALL, at(180, 5.0))], t + 0.5); p.solve(t - 0.5, t + 2.9); p.camp(t + 4.6, party, t + 5.0); p.busy.append((t - 3.2, t + 3.4))
    p.enrage(192.0, 25539, 6.0, "Aetheric Burst")


# ------------------------------------------------------------------------------------------------ Nidhogg
AIM2 = 28532      # as AIM, at whoever is nearest
def nearest(p, t, keep, seat, mark, shape):
    p.F.ranged[str(AIM2)] = dict(From="caster", Order=[0], With=[], Shuffle=False); p.F.info(AIM2, "", 0, shape, AimFirst=True)
    p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0, mark=mark) if isinstance(mark, str) else p.helper(t - 0.3, t, *mark), id=AIM2, x=0, z=0, f=0.0, on=seat, hits=[seat], keep=keep)

def nidhogg(p):
    F = p.F; p.sky(0.0, 66, 0.0); p.begin(0, 0, 0, up=False); p.busy.append((0, 9)); stack = (0, -8.5); drake = "0.0:DR"
    p.E(0.02, "line", a=BOSS, id=7737, off=True); p.E(1.0, "line", a=BOSS, id=7747); p.target(5.3, True); p.show(3.0, 26376); p.raid(5.3, 26377, 0, base=400, name="Final Chorus"); p.camp(4.0, [(["T1"], (0, -3)), (["T2"] + rest, (0, 4))], 9.0)
    dr = [p.enemy(1.0, f"DR{i}", 0x313E, "Nidhogg", 23, 4, 0) for i in range(8)]
    for a in dr: p.E(1.02, "line", a=a, id=7737, off=True)
    def show_(t, a, mark, f, on=True):
        if on: p.E(t, "put", a=a, x=p.X(0), z=p.Z(0), at=f"mark:{mark}" if isinstance(mark, str) else None, f=f, v=True, warp=True) if isinstance(mark, str) else p.E(t, "put", a=a, x=p.X(mark[0]), z=p.Z(mark[1]), f=f, v=True, warp=True); p.E(t + 0.02, "line", a=a, id=7747)
    def hide(t, a): p.E(t, "line", a=a, id=7737)
    # ---- Dive from Grace: three goes of jumps, each leaving towers; whoever stands in one has a lance through them next
    p.mark(16.0, "Dive from Grace"); p.say_cast(23.5, 26381, 5.0); q = p.mix(ALL); one, two, three = q[:3], q[3:5], q[5:]; pat = p.one([[1, 2], [3], [2, 3], [1], [1, 3], [2]])
    kind = {}
    for n, g in enumerate((one, two, three)):
        for i, s in enumerate(g): p.status(18.6, s, LINE1 + n, (14.7, 24.8, 35.8)[n]); p.icon(18.6, s, 319 + n); kind[s] = HIGH if n + 1 not in pat else ([HIGH, SPINE, ELUSIVE] if len(g) == 3 else [SPINE, ELUSIVE])[i]
    for n, g in enumerate((one, two, three)):
        for s in g: p.status(24.25, s, kind[s], (9.1, 19.1, 30.1)[n])
    out = [p.coin(), p.coin()]; wide = lambda w: out[w // 2] if w % 2 == 0 else not out[w // 2]
    SP3, SP2 = [(0, 8.0), (8.0, 0), (-8.0, 0)], [(8.0, -8.5), (-8.0, -8.5)]
    rounds_ = [(33.32, 37.42, 39.92, 41.63, 47.0, one, SP3), (43.33, 47.43, 49.93, 51.64, 57.0, two, SP2), (54.31, 58.42, 60.92, 62.64, 67.9, three, SP3)]
    takes = [three, None, None]; takes[1] = [one[1], one[2]]; takes[2] = [one[0], two[0], two[1]]
    F.info(26385, "Darkdragon Dive", 260, circle(5, Centre="caster")); F.soaks["26385"] = dict(Assigned=True, Count=1, Max=0, Unsoaked=300)
    F.info(26378, "Geirskogul", 900, rect(62, 8))
    free = 0
    for n, (tj, tt, th, ta, tg_, g, SP) in enumerate(rounds_):
        soak = takes[n]; land = []
        for i, s in enumerate(g):
            a = dr[(free + i) % 8]; k = f"DV{n}{i}"; x, z = SP[i]; K = kind[s]; aid = {HIGH: 26382, SPINE: 26383, ELUSIVE: 26384}[K]
            # an arrow goes over them, 14 yalms on: ahead, or behind; everyone faces west
            p.E(tj, "face", who=s, f=270.0) if K != HIGH else None; p.drop(tj + 0.02, k, s, **({} if K == HIGH else dict(l=14.0 if K == SPINE else -14.0, f=270.0))); land.append((x, z) if K == HIGH else (x - 14.0, z) if K == SPINE else (x + 14.0, z))
            p.go(tj - 0.5, {s: (x, z)}, tj + 0.05, exact=True)
            if K != HIGH: [p.E(tj - u, "face", who=s, f=270.0) for u in (0.45, 0.2, 0.05)]
            p.E(tj - 0.15, "put", a=a, at=s, x=p.X(0), z=p.Z(0), f=90.0 if K == ELUSIVE else 270.0, v=True, warp=True)
            p.spread(tj, aid, [s], 5.0, name={HIGH: "Dark High Jump", SPINE: "Dark Spineshatter Dive", ELUSIVE: "Dark Elusive Jump"}[K], base=230, by=a)
            show_(tt - 0.15, a, k, 0, False); p.E(tt - 0.2, "put", a=a, at=f"mark:{k}", x=p.X(0), z=p.Z(0), f=90.0 if K == ELUSIVE else 270.0, v=True, warp=True)
        # whichever tower is nearest to where each of them stands anyway
        want = list(range(len(g))); order = sorted(range(len(g)), key=lambda i: land[i][0]); w = soak
        for i, s in zip(order, w):
            a = dr[(free + i) % 8]; k = f"DV{n}{i}"; x, z = land[i]; r = math.hypot(x, z); wheel = None
            h = p.helper(tt, th, 0, 0, mark=k); p.E(tt, "cast", a=h, id=26385, s=2.3, f=0.0); p.E(tt, "cast", a=a, id=26385, s=2.2, f=0.0); p.E(th, "act", one=True, a=h, id=26385, x=0, z=0, f=0.0, at=f"mark:{k}", hits=[s]); p.E(th, "play", a=a, id=26385)
            rr = r if n == 1 else (10.6 if wide({0: 1, 2: 3}[n]) else 5.6); p.go(th - 0.35, {s: (x * rr / r, z * rr / r)}, th + 0.1, exact=True)
            p.go(ta - 0.3, {s: (x * (r + 1.5) / r, z * (r + 1.5) / r)}, ta + 0.1, exact=True)
            nearest(p, ta, f"GK{n}{i}", s, k, rect(62, 8)); p.aoe(tg_, 26378, rect(62, 8), s=4.5, by=a, like=f"GK{n}{i}", name="Geirskogul", base=900); hide(tg_ + 1.9, a)
        free += len(g)
    for w, t in enumerate((36.94, 39.99, 58.45, 61.48)): p.aoe(t, 26389 if wide(w) else 26390, circle(8) if wide(w) else donut(8, 40), by=BOSS, name="Gnashing Wheel" if wide(w) else "Lashing Wheel", base=700)
    for w, t in enumerate((33.2, 54.7)): p.say_cast(t, 26386 if out[w] else 26387, 7.6)
    p.busy.append((18, 66))
    for t, g in ((33.48, one), (55.0, three)): five = [s for s in ALL if s not in g]; p.stack(t, 26388, five[0], five, 6.0, base=900, name="Eye of the Tyrant", by=BOSS); p.go(t - 0.4, spread_(stack, 0.8, five), t + 0.15, exact=True)
    idle = [s for s in ALL if s not in takes[2]]; p.go(60.5, spread_((0, -5.0 if not wide(3) else -10.6), 0.8, idle), 61.6, exact=True)
    p.solve(24.5, 68.0); p.mark(62.0, "Drachenlance")
    # ---- a cleave out of his front
    def lance(t):
        p.E(t - 3.0, "turn", a=BOSS, f=0.0); p.say_cast(t, 26379, 2.9, f=0.0); p.aoe(t + 0.65, 26380, cone(13, 90), by=p.helper(t - 3.0, t + 0.7, 0, 0, 0.0), f=0.0, s=3.5, name="Drachenlance", base=900); p.busy.append((t - 3.2, t + 1.0))
        p.go(t - 3.2, {"T1": (0, -4.0)}, t - 2.9); p.camp(t + 0.4, [(["T1"], (5.5, 3.0)), (["T2"] + rest, (0, 5))], t + 0.8, exact=True)
    lance(72.95)
    # ---- four towers for one to four of them, two soul tethers, and three more lances
    p.mark(73.6, "Darkdragon Dive towers"); need = p.mix(p.one([[2, 2, 2, 2], [1, 1, 2, 4], [1, 1, 3, 3], [1, 2, 2, 3]])); C = [(8, -8), (8, 8), (-8, 8), (-8, -8)]; pool = p.mix(rest); groups = [[] for _ in C]; tied = p.r.randrange(4)
    lone = p.one([i for i in range(4) if i != tied and need[i] < 4] or [i for i in range(4) if i != tied]); groups[tied].append("T2"); groups[lone].append("T1")
    for i in range(4):
        while len(groups[i]) < need[i]: groups[i].append(pool.pop())
    for i, (x, z) in enumerate(C):
        a = dr[i]; show_(74.9, a, (x, z), deg(-x, -z)); n = need[i]; p.E(75.1, "cast", a=a, id=26390 + n, s=4.7, f=0.0)
        p.tower(80.05, 26390 + n, x, z, 5.0, groups[i], s=5.0, count=n, name="Darkdragon Dive", base=230); p.E(80.05, "play", a=a, id=26390 + n); p.go(79.7, spread_((x, z), 1.0 if n > 1 else 0.0, groups[i]), 80.15, exact=True); d = math.hypot(x, z)
        if i == tied: continue
        b = next((s for s in groups[i] if s != "T1"), groups[i][0])
        if groups[i] == ["T1"]: b = next(s for g in groups for s in g if s in rest and len(g) > 1 and g is not groups[i])
        p.go(81.5, {b: (x * (d + 1.6) / d, z * (d + 1.6) / d)}, 81.85, exact=True); others = [s for s in groups[i] if s != b]; p.go(81.4, spread_((x * 0.55, z * 0.55), 0.6, others), 81.9, exact=True)
        nearest(p, 81.72, f"GK3{i}", b, (x, z), rect(62, 8)); p.aoe(87.2, 26378, rect(62, 8), s=4.5, by=a, like=f"GK3{i}", name="Geirskogul", base=900)
    for a in dr[:4]: hide(89.2, a)
    p.tether(79.8, BOSS, "T1", 84, 7.4); p.tether(79.8, dr[tied], "T2", 84, 7.4); F.info(26396, "Soul Tether", 640, circle(5, Centre="target"))
    for a, s in ((BOSS, "T1"), (dr[tied], "T2")): p.E(87.16, "act", one=True, a=a, id=26396, x=0, z=0, f=0.0, on=s, hits=[s])
    p.go(86.6, {"T1": (0, -13.0) , "T2": (C[tied][0] * 1.2, C[tied][1] * 1.2)}, 87.3); p.solve(80.1, 87.6)
    p.camp(92.0, [(["T1"], (0, -4)), (["T2"] + rest, (0, 5))], 100.0); lance(110.8); p.enrage(123.9, 29750, 11.0, "Revenge of the Horde")


# ------------------------------------------------------------------------------------------------ his eyes
def eyes(p):
    F = p.F; p.sky(0.0, 66, 0.0); p.begin(-7, -3, 0, up=False); p.enemy(0.0, "RE", 0x3142, "Right Eye", 7, -3, 0, hp=11.0, pair=True); re = "0.0:RE"; p.target(0.02, False, re); p.busy.append((0, 5))
    p.target(3.9, True); p.target(3.9, True, re); es = p.enemy(0.4, "ES", 0x333F, "Estinien", 0, -3, 180); al = p.enemy(0.4, "AL", 0x35C9, "Alphinaud", 0, 13, 0, until=9.0); ys = p.enemy(0.4, "YS", 0x333E, "Ysayle", -2.5, 15, 0, until=9.0); hf = p.enemy(0.4, "HF", 0x333D, "Haurchefant", 2.5, 15, 0, until=9.0)
    p.tether(1.0, BOSS, es, 178, 84.0); p.tether(1.0, re, es, 179, 84.0); p.show(4.0, 26822, by=ys); p.show(4.0, 26821, by=hf); home = [(["T1"], (-7, -8)), (["T2"], (7, -8)), (rest, (0, 6))]; p.camp(4.0, home, 11.8)
    p.raid(11.2, 26810, 0, base=360, name="Resentment", by=es)
    # ---- Hatebound: four red, four blue, anybody. Whoever has the wrong one trades it in the middle, by touching (TRADE):
    #      red for the gold orbs, two to each; blue for the azure ones, one to each
    p.mark(13.0, "Hatebound"); p.say_cast(19.6, 26814, 3.0); p.say_cast(19.6, 26814, 3.0, by=re); red, blue = list(DPS), list(SUP)
    n = p.r.randrange(5); wrong = (p.mix(blue)[:n], p.mix(red)[:n]); reds = [s for s in red if s not in wrong[1]] + wrong[0]
    for s in ALL: p.status(20.4, s, CLAW if s in reds else FANG, 47.6)
    lane = [(0, 1.5), (0, 4.0), (0, 6.5), (0, 9.0)]; p.go(19.8, {s: at(CLOCK[s], 9.5) for s in ALL}, 20.9)
    for (x, z), s, b in zip(lane, *wrong): p.go(23.4, {s: (x - 0.3, z), b: (x + 0.3, z)}, 24.0, exact=True); p.E(21.2, "meet", who=s, on=b, d=5.5)
    F.info(26817, "Flare Nova", 420, circle(6, Centre="caster"), Split=True); F.soaks["26817"] = dict(Assigned=True, Count=2, Max=0, Unsoaked=330); F.info(26815, "Flare Star", 200, circle(6, Centre="caster")); F.soaks["26815"] = dict(Assigned=True, Count=1, Max=0, Unsoaked=330)
    for i, (x, z) in enumerate(((-17, 0), (17, 0))):
        k = p.enemy(20.4, f"GP{i}", 0x3140, "The Gilded Price", x, z, 180, until=28.6); g = [red[i], red[i + 2]]; p.E(27.4, "act", one=True, a=k, id=26817, x=0, z=0, f=0.0, hits=g); p.go(27.0, spread_((x * 0.9, z), 0.9, g), 27.6, exact=True)
    for i, ((x, z), s) in enumerate(zip(((-10, -7), (10, -7), (-10, 7), (10, 7)), blue)):
        k = p.enemy(20.4, f"AP{i}", 0x313F, "The Azure Price", x, z, 180, until=34.6); p.E(33.4, "act", one=True, a=k, id=26815, x=0, z=0, f=0.0, hits=[s]); p.go(33.0, {s: (x, z)}, 33.6, exact=True)
    p.camp(26.8, [(["T1"], (-3, -9)), (["T2"], (3, -9))], 27.7); p.go(26.8, {"H1": (-2.5, 6), "H2": (2.5, 6)}, 27.7); p.go(33.0, {s: at(45 + 90 * i, 3.0) for i, s in enumerate(red)}, 33.7)
    # ---- Mirage Dive: at any two who are red and not hit already, four times over. The reds stand out on their own, and
    #      whoever was hit trades with someone blue before the next.
    p.mark(39.0, "Mirage Dive"); p.say_cast(45.7, 26819, 3.0); p.say_cast(45.7, 26819, 3.0, by=re); ds = [p.enemy(43.0, f"MD{i}", 0x313E, "Nidhogg", x, -19, 180, until=66.0) for i, x in enumerate((-14, 14))]
    for a in ds: p.E(43.02, "line", a=a, id=7737, off=True)
    F.info(26820, "Mirage Dive", 330, circle(4, Centre="target"))
    out = dict(zip(red, (105, 150, 210, 255))); mid = {"T1": (-3.5, -6.5), "T2": (3.5, -6.5), "H1": (-2.5, 2.5), "H2": (2.5, 2.5)}; hit = {}
    def stand(t, until): p.go(t, {**{s: at(q, 13.0) for s, q in out.items()}, **mid}, until)
    p.go(38.0, {**mid, "D1": (-7, 5), "D2": (7, 5), "D3": (-2.5, 7), "D4": (2.5, 7)}, 41.0)
    for n in range(4):
        t = 46.5 + 5.1 * n; p.E(t - 2.0, "recast", hits=list(out), d=66.0 - t); stand(t - 0.5, t + 0.15); pair = p.mix([s for s in out if t - hit.get(s, -99) > 15.05])[:2]
        for a, s in zip(ds, pair):
            p.E(t - 0.02, "must", n="lack", hits=[s], text="hit by a second Mirage Dive", id=3131); hit[s] = t
            p.E(t - 0.35, "put", a=a, at=s, x=p.X(0), z=p.Z(0), f=180.0, v=True, warp=True); p.E(t, "act", one=True, a=a, id=26820, x=0, z=0, f=0.0, on=s, hits=[s], gives=p.g(s, [(3131, 15.0)]))
        if n == 3: break
        fresh = sorted(mid, key=lambda s: (hit.get(s, -99), p.r.random()))[:2]
        pair.sort(key=lambda s: out[s]); fresh.sort(key=lambda s: mid[s][0]); pair.reverse()
        for s, b in zip(pair, fresh):
            x, z = at(out[s], 9.0); p.go(t + 2.0, {s: (x + 0.3, z), b: (x - 0.3, z)}, t + 2.5, exact=True); p.E(t + 0.3, "meet", who=s, on=b, d=3.4)
        for s, b in zip(pair, fresh): out[b], mid[s] = out.pop(s), mid.pop(b)
    p.unstatus(68.0, ALL, CLAW); p.unstatus(68.0, ALL, FANG); p.camp(69.0, home, 76.0)
    p.mark(66.0, "Steep in Rage"); p.raid(71.6, 26813, 6.0, base=200, name="Steep in Rage"); p.say_cast(71.6, 26813, 6.0, by=re); next(e for e in p.ev if e["k"] == "act" and e["id"] == 26813 and e["a"] == re)["hits"] = list(ALL); p.enrage(91.1, 26402, 6.0, "Revenge of the Horde")


# ------------------------------------------------------------------------------------------------ King Thordan, as it might have been
def twisters(p, t, until, tag):
    """Left where each of them stands: not to be touched, nor stood near anyone's."""
    for s in ALL:
        k = f"TW{tag}{s}"; p.drop(t, k, s); p.E(t + 0.1, "obj", a=f"0.0:{k}", id=2001168, x=p.X(0), z=p.Z(0), at=f"mark:{k}", tl=1, tgt=5); p.E(until, "unobj", a=f"0.0:{k}")
        p.zone(t + 1.6, k, "circle", 0, 0, 1.3, d=until - t - 1.6, mark=k, why="a Twister")
def cauterize(p, t, who, x, z, f, aid): p.aoe(t, aid, rect(48, 20), s=6.0, by=who, f=f % 360, name="Cauterize", base=900); p.E(t + 0.05, "walk", a=who, x=p.X(x + at(f, 46)[0]), z=p.Z(z + at(f, 46)[1]), f=f % 360, s=70.0)

def dragoncrown(p):
    F = p.F; p.sky(0.0, 46, 0.0); p.begin(0, 0, 0); party = [(["T1"], (0, -6)), (["T2"], (3, 5)), (rest, (0, 6))]
    p.camp(3.0, party, 20.0); p.say_cast(6.0, 27526, 4.0); p.say_cast(12.2, 27527, 3.0)
    ghosts = [p.enemy(6.4, f"GH{i}", b, n, x, z, f, until=20.0) for i, (b, n, x, z, f) in enumerate(((0x3166, "Vedrfolnir", 15, 0, 270), (0x3167, "Darkscale", 0, -15, 180), (0x3168, "Vidofnir", -15, 0, 90)))]
    for a in ghosts: p.tether(7.0, a, BOSS, 165, 5.0)
    p.show(22.7, 25540); rounds(p, 23.8, "IG", "VE", "PA", "GR", "CH"); p.say_cast(30.9, 27529, 4.0); p.leave(33.9)
    # ---- Wrath of the Heavens. Everything is laid out from where Vedrfolnir comes down
    p.mark(24.0, "Wrath of the Heavens"); W = lambda t: t + 24.9; w = p.r.randrange(4) * 90; flip = p.one([1, -1]); V = lambda b, r: at(b + w, r); R = lambda x, z: turn((x, z), w); G = lambda x, z: R(x, z if flip > 0 else -z)
    q = p.mix(ALL); tie1, tie2, leap = q[:3]; struck = q[3:5]; heaven = p.one(q[5:]); caut = p.one([s for s in q[3:] if s != heaven]); flare = p.one([s for s in q[3:] if s != heaven])
    if flare == caut: flare = p.one([s for s in q[3:] if s not in (heaven, caut)])
    vd = p.enemy(W(10.5), "VD", 0x3166, "Vedrfolnir", *V(0, 23), (180 + w) % 360, until=W(36.0)); ve, ig = knight(p, W(10.5), "VE", *V(-30, 23), 150 + w, until=W(19.84), tag="W"), knight(p, W(10.5), "IG", *V(30, 23), 210 + w, until=W(19.84), tag="W")
    dk, vf = p.enemy(W(10.5), "DK", 0x3156, "Darkscale", *V(270, 23), (90 + w) % 360, until=W(36.0)), p.enemy(W(10.5), "VF", 0x3157, "Vidofnir", *V(90, 23), (270 + w) % 360, until=W(36.0))
    gr = knight(p, W(16.9), "GR", *G(0, -9), (180 + w) if flip > 0 else w, until=W(34.5), tag="W"); ch = knight(p, W(16.9), "CH", *G(0, 9), w if flip > 0 else 180 + w, until=W(34.5), tag="W"); pa = knight(p, W(17.6), "PA", *V(295, 19.0), 115 + w, until=W(19.84), tag="W")
    p.tether(W(11.75), ig, tie1, 5, 6.1); p.tether(W(11.75), ve, tie2, 5, 6.1); p.icon(W(11.75), leap, 14); stay = [s for s in ALL if s not in (tie1, tie2, leap)]
    p.go(W(17.0), {tie1: V(210, 19.6), tie2: V(150, 19.6), leap: V(295, 19.2), **{s: R(18.4, -3.0 + 1.5 * i) for i, s in enumerate(stay)}}, W(18.0), exact=True)
    F.info(27530, "Spiral Pierce", 420, rect(50, 16), AimFirst=True)
    for a, s, b in ((ig, tie1, 210), (ve, tie2, 150)): p.E(W(17.85), "act", one=True, a=a, id=27530, x=0, z=0, f=0.0, on=s, hits=[s]); p.E(W(17.9), "walk", a=a, x=p.X(V(b, 21)[0]), z=p.Z(V(b, 21)[1]), f=(b + w) % 360, s=70.0)
    p.aoe(W(17.81), 27531, rect(60, 10), s=6.0, by=vd, f=(180 + w) % 360, name="Twisting Dive", base=900); p.E(W(17.86), "walk", a=vd, x=p.X(V(180, 24)[0]), z=p.Z(V(180, 24)[1]), f=(180 + w) % 360, s=70.0)
    F.info(29346, "Skyward Leap", 420, circle(24, Centre="target")); p.E(W(17.85), "act", one=True, a=pa, id=29346, x=0, z=0, f=0.0, on=leap, hits=[leap])
    p.show(W(15.4), 27535, by=dk); p.status(W(15.6), struck, SHOCKED, 15.8); p.icon(W(17.91), caut, 20); twisters(p, W(18.45), W(22.83), "W")
    # everyone's own way out from the middle, and what was left behind
    p.arrive(W(17.96), 0, 0, 0.0, tg=False); p.say_cast(W(23.35), 25546, 3.3); pro = dict(zip([heaven] + [s for s in stay if s not in (caut, heaven)], (68, 107, 132, 158))); fan_ = {tie1: V(270, 17.5), tie2: V(225, 17.5), leap: V(302, 17.5), caut: G(0, 19.0), **{s: G(*at(b, 12.0)) for s, b in pro.items()}}
    off = {tie1: V(210, 15.5), tie2: V(150, 15.5), leap: V(295, 15.5), **{s: R(14.6, -3.0 + 1.5 * i) for i, s in enumerate(stay)}}; p.go(W(19.7), off, W(19.9), exact=True)
    p.go(W(23.6), {s: xz for s, xz in fan_.items() if s != flare}, W(24.25), exact=True); p.go(W(23.6), {flare: fan_[flare]}, W(25.66), exact=True); F.info(25547, "Ascalon's Mercy Revealed", 260, cone(50, 30), AimFirst=True)
    for s in ALL: p.E(W(24.16), "act", one=True, a=p.helper(W(23.8), W(24.16), 0, 0), id=25547, x=0, z=0, f=0.0, on=s, hits=[s])
    p.say_cast(W(24.16), 25572, 3.5, by=ch)
    F.info(27537, "Liquid Heaven", 150, circle(6, Centre="target")); lane = pro[heaven]; trail = [G(*at(b, r)) for b, r in ((68, 12.0), (68, 17.9), (52, 17.6), (36, 17.4), (28, 19.3))]
    for i, t in enumerate((24.21, 25.36, 26.56, 27.66, 28.86)):
        k = f"LH{i}"; p.E(W(t), "act", one=True, a=vd, id=27537, x=0, z=0, f=0.0, on=heaven, hits=[heaven]); p.drop(W(t), k, heaven); p.E(W(t) + 0.4, "obj", a=f"0.0:{k}", id=2012804, x=p.X(0), z=p.Z(0), at=f"mark:{k}", tl=1, tgt=5); p.E(W(38.0), "unobj", a=f"0.0:{k}")
        p.zone(W(t) + 1.8, k, "circle", 0, 0, 5.5, d=38.0 - t - 1.8, mark=k, kills=False, hurts=70, why="Liquid Heaven")
        if i: p.go(W(t) - 0.2, {heaven: trail[i]}, W(t) + 0.02, exact=True)
    for i, t in enumerate((24.16, 25.62, 27.14, 28.66)): k = f"AF{i}"; p.drop(W(t), k, flare); p.aoe(W(t) + 4.0, 25573, circle(8), s=4.0, mark=k, name="Altar Flare", base=700)
    p.go(W(28.35), {flare: G(-5.5, 6.0)}, W(28.7), exact=True); mx, mz = G(0, 19.0)
    for a, b in ((dk, 270), (vf, 90)): x, z = V(b, 23); cauterize(p, W(31.2), a, x, z, deg(mx - x, mz - z), 27533 if a is dk else 27534)
    p.aoe(W(31.4), 25306, donut(6, 70), s=5.0, by=gr, name="Empty Dimension", base=900)
    p.go(W(30.9), {**spread_(G(2.0, -5.2), 0.6, [s for s in ALL if s not in struck]), struck[0]: G(-3.2, -12.6), struck[1]: G(4.4, -11.9)}, W(32.85), exact=True); p.spread(W(31.47), 27536, struck, 5.0, name="Chain Lightning", base=260); p.solve(W(18.4), W(33.0))
    p.target(W(32.24), True); p.camp(W(36.5), party, 66.0); p.raid(63.4, 25542, 6.0, base=360, name="Ancient Quaga"); heel(p, 73.8); p.go(76.4, {"T2": (0, -6), "T1": (4, 5)}, 83.0); mights(p, 77.0, "T2")
    # ---- Death of the Heavens. The dragons from Darkscale's side, the knights from Guerrique's
    p.mark(83.0, "Death of the Heavens"); D = lambda t: t + 85.2; p.show(83.0, 25540); rounds(p, 84.1, "NO", "GU", "ZE", "CH", "GR"); p.say_cast(91.2, 27538, 4.0); p.leave(94.2)
    w = p.r.randrange(4) * 90; g = (w + 180 * p.coin()) % 360; V = lambda b, r: at(b + w, r); K = lambda x, z: turn((x, z), g); q = p.mix(ALL); doom, clean = q[:4], q[4:]; line_ = [s for s in ["H1", "D3", "D1", "T1", "T2", "D2", "D4", "H2"]]; doom.sort(key=line_.index); clean.sort(key=line_.index)
    gu = knight(p, D(10.6), "GU", *K(0, -9), 180 + g, until=D(22.6), tag="D"); ze = knight(p, D(10.6), "ZE", *V(60, 23), 240 + w, until=D(27.2), tag="D"); vd = p.enemy(D(10.6), "VD2", 0x3166, "Vedrfolnir", *V(120, 23), (300 + w) % 360, until=D(30.0))
    dk, vf = p.enemy(D(10.6), "DK2", 0x3156, "Darkscale", *V(0, 23), (180 + w) % 360, until=D(30.0)), p.enemy(D(10.6), "VF2", 0x3157, "Vidofnir", *V(270, 23), (90 + w) % 360, until=D(36.0)); th = p.r.randrange(8) * 45; eye = (th // 45 + 4 + p.one([-1, 0, 1])) % 8
    p.arrive(D(10.67), *at(th, 21.5), th + 180, tg=False); p.map(D(12.88), eye, 0x00020001); p.map(D(36.37), eye, 0x00100001); p.map(D(37.3), eye, 0x00400020); p.show(D(13.0), 27540, by=dk); p.status(D(13.1), doom, DOOM, 30.0)
    for s in doom: p.E(D(43.0), "expire", who=s, id=DOOM, text="Doom: nobody stepped in a pool of Salvation")
    p.go(D(12.6), {s: K((i - 3.5) * 2.4, 0.0) for i, s in enumerate(line_)}, D(13.2)); p.say_cast(D(19.5), 25557, 4.3, by=gu)
    for i, sh in enumerate((circle(6), donut(6, 12), donut(12, 18), donut(18, 24), donut(24, 30))): p.aoe(D(21.23 + 1.89 * i), 25558 + i, sh, *K(0, -9), s=6.0 if not i else 0.0, name="Heavy Impact", base=700)
    for a, b, aid, ln, wd in ((ze, 60, 27539, 50, 10), (vd, 120, 27531, 60, 10)): p.aoe(D(23.1), aid, rect(ln, wd), s=6.0, by=a, f=(b + 180 + w) % 360, name="Spear of the Fury" if a is ze else "Twisting Dive", base=900); p.E(D(23.15), "walk", a=a, x=p.X(V(b + 180, 23)[0]), z=p.Z(V(b + 180, 23)[1]), f=(b + 180 + w) % 360, s=70.0)
    cauterize(p, D(23.1), dk, *V(0, 23), 180 + w, 27533); p.say_cast(D(22.8), 25548, 5.7); p.say_cast(D(22.4), 27541, 5.3, by=vf)
    p.go(D(22.8), {**dict(zip(doom, (K(-12.0, 0), K(-11.2, -14.6), K(11.2, -14.6), K(12.0, 0)))), **dict(zip(clean, (K(-18.2, 0), K(-11.7, 13.9), K(11.7, 13.9), K(18.2, 0))))}, D(23.82), exact=True)
    p.spread(D(23.25), 25549, ALL, 5.0, name="Lightning Storm", base=240); twisters(p, D(23.75), D(28.13), "D"); F.info(27542, "Wings of Salvation", 150, circle(4))
    for s in clean:
        k = f"WS{s}"; p.drop(D(23.2), k, s); p.aoe(D(33.2), 27542, circle(4), s=10.0, mark=k, name="Wings of Salvation", base=300); p.E(D(33.5), "obj", a=f"0.0:PL{s}", id=2012805, x=p.X(0), z=p.Z(0), at=f"mark:{k}", tl=1, tgt=5); p.E(D(34.0), "wash", a=f"0.0:PL{s}", at=f"mark:{k}", s=2.2, id=DOOM, d=12.0)
    p.go(D(30.6), {**{s: K(*xz) for s, xz in zip(doom, ((-5, 0), (-1.5, 1.5), (1.5, 1.5), (5, 0)))}, **{s: K(-1.5 + i, -2.5) for i, s in enumerate(clean)}}, D(31.3)); p.solve(D(20.0), D(31.0))
    # circles on two of the doomed, thrown to the sides; the other two to the pools behind, their partners opposite
    pools = [K(-18.2, 0), K(-11.7, 13.9), K(11.7, 13.9), K(18.2, 0)]; far2 = [doom[0], doom[3]]; tri, sq = doom[1], doom[2]; cl = p.mix(clean); mt, ms, c1, c2 = cl; way = lambda xz: deg(*xz)
    spoke = {doom[0]: way(pools[0]), doom[3]: way(pools[3]), tri: way(pools[1]), sq: way(pools[2]), mt: way(pools[1]) + 180, ms: way(pools[2]) + 180, c1: g, c2: g + 180}
    for i, (a, b) in enumerate(((far2[0], far2[1]), (tri, mt), (sq, ms), (c1, c2))): p.icon(D(31.23), [a, b], 281 + i); p.tether(D(35.23), a, b, 9, 2.4); p.status(D(35.23), [a, b], CHAINS, 2.6); far(p, D(38.33), a, b, 30.0, "Holy Chain")
    cf = knight(p, D(22.1), "CH", *K(9, 0), 270 + g, until=D(41.6), tag="D"); gr = knight(p, D(22.1), "GR", 0, 0, g, until=D(41.6), tag="D"); no = knight(p, D(22.1), "NO", *K(0, 9), g, until=D(42.4), tag="D")
    p.say_cast(D(38.3), 25310, 7.0, by=cf); p.say_cast(D(40.4), 27543, 8.0, by=no); p.say_cast(D(35.3), 25552, 4.0); F.info(25308, "Faith Unmoving", 0, circle(80.0, Centre="caster")); F.knocks["25308"] = dict(Distance=16.0, From="caster", Delay=0.3, All=False)
    p.E(D(36.39), "play", a=gr, id=25308); p.E(D(32.37), "cast", a=gr, id=25308, s=3.7, f=0.0); p.E(D(36.37), "act", a=p.helper(D(36.0), D(36.37), 0, 0), id=25308, x=p.X(0), z=p.Z(0), f=0.0, hits=list(ALL)); ex, ez = at(45 * eye, 40.0)
    F.info(25553, "the Dragon's Gaze", 0, circle(100, Centre="caster"), Gaze="away"); F.info(25554, "the Dragon's Glory", 0, circle(100, Centre="caster"), Gaze="away")
    p.E(D(36.43), "act", a=BOSS, id=25553, x=0, z=0, f=180.0); p.E(D(36.43), "act", a=p.helper(D(36.0), D(36.5), ex, ez), id=25554, x=p.X(ex), z=p.Z(ez), f=0.0)
    p.go(D(35.6), {s: at(b, 2.5) for s, b in spoke.items()}, D(36.4), exact=True); p.spread(D(38.85), 25311, ALL, 10.0, name="Heavensflame", base=260)
    p.go(D(38.3), {**{s: at(b, 18.6) for s, b in spoke.items()}, doom[1]: pools[1], doom[2]: pools[2]}, D(39.0), exact=True); [p.camp(D(42.9 + 1.7 * i), [(ALL, at(g + 45 * i, 8.6))], D(43.6 + 1.7 * i)) for i in range(8)]
    # ---- the meteors, all of them, before they come down
    p.E(D(39.4), "line", a=BOSS, id=7737); p.mark(D(39.5), "Meteor Circles"); F.info(27544, "Meteor Impact", 9999, FULL, Percent=9999.0, TankPercent=9999.0)
    for i in range(8): x, z = at(45 * i, 14.0); a = p.enemy(D(41.28), f"MC{i}", 0x3660, "Meteor Circle", x, z, 45.0 * i, hp=0.15, add=True, until=D(56.4)); p.E(D(56.2), "act", a=a, id=27544, x=0, z=0, f=0.0)
    p.E(140.0, "put", a=BOSS, x=p.X(0), z=p.Z(0), f=0.0, v=True, warp=True); p.E(140.2, "line", a=BOSS, id=7747); p.target(141.7, True); p.camp(146.0, party, 151.0); p.busy.append((D(20), 142.0))
    p.raid(150.1, 25542, 6.0, base=360, name="Ancient Quaga"); heel(p, 160.3); p.go(163.0, {"T2": (0, -6), "T1": (4, 5)}, 169.0); mights(p, 163.4, "T2"); p.enrage(177.5, 27528, 6.0, "Aetheric Burst")


# ------------------------------------------------------------------------------------------------ Nidhogg and Hraesvelgr
def dragons(p):
    F = p.F; p.sky(0.0, 3, 0.0); p.begin(-22, 0, 90); hr = "0.0:HR"; p.enemy(0.0, "HR", 0x3145, "Hraesvelgr", 22, 0, 270, hp=21.0, pair=True); p.busy.append((0, 400)); p.target(0.02, False); p.target(0.02, False, hr); p.target(2.3, True); p.target(2.3, True, hr)
    home = [(["T1"], (-9, 0)), (["T2"], (9, 0)), (rest, (0, 5))]; p.camp(3.0, home, 12.0)
    for t in (6.0, 9.4, 12.8): autos(p, t, hr)
    tied_ = p.mix(rest); fire, ice = tied_[:3], tied_[3:]
    def ties(t, far_): 
        for s in fire: p.tether(t, s, BOSS, 194, far_)
        for s in ice: p.tether(t, s, hr, 195, far_)
    def breath(t, one=None):
        """Cones at whoever is tethered, from both; a dragon that glows breathes ahead of itself, or both have their orb shared."""
        n, h = one in (None, "N"), one in (None, "H"); p.say_cast(t, 27955 if n else 27954, 6.3, f=90.0); p.say_cast(t, 27957 if h else 27956, 6.3, by=hr, f=270.0); p.aoe(t + 0.7, 27960, donut(20, 35), s=7.0, name="Swirling Blizzard", base=700)
        p.aimed(t + 0.8, 27958, cone(100, 20), fire, by=BOSS, base=230, name="Flame Breath"); p.aimed(t + 0.8, 27959, cone(100, 20), ice, by=hr, base=230, name="Ice Breath")
    # ---- Wyrmsbreath: pairs of fire and ice; one of the two has something for its own tank instead
    p.mark(10.0, "Wyrmsbreath"); ties(13.8, 7.0); glow = p.coin(); m = 1 if glow else -1      # glow: Hraesvelgr breathes ahead, Nidhogg has the blast
    breath(20.0, "H" if glow else "N"); F.info(27964 if glow else 27963, "Holy Breath" if glow else "Dark Breath", 700, cone(50, 30)); p.aoe(20.8, 27964 if glow else 27963, cone(50, 30), by=hr if glow else BOSS, f=270.0 if glow else 90.0, name="Holy Breath" if glow else "Dark Breath", base=700)
    alone, other = ("T1", "T2") if glow else ("T2", "T1"); F.info(27965, "Staggering Breath", 640, circle(15, Centre="target")); p.E(20.8, "act", one=True, a=BOSS if glow else hr, id=27965, x=0, z=0, f=0.0, on=alone, hits=[alone])
    for e in p.ev:      # each pair is in both of theirs
        if e["k"] == "act" and e["id"] in (27958, 27959): i = (fire if e["on"] in fire else ice).index(e["on"]); e["hits"] = [fire[i], ice[i]]
    for (x, z), a, b in zip(((-5, 18.4), (5, 18.4), (0, 8.2)), fire, ice): p.go(20.0, {a: (x - 0.5, z), b: (x + 0.5, z)}, 21.0, exact=True)
    p.go(20.0, {alone: (-14.6 * m, -12.0), other: (14.6 * m, -12.0)}, 21.0, exact=True)
    # ---- Mortal Vow: on a damage dealer, and handed on by standing together as it comes due
    p.mark(22.0, "Mortal Vow"); vow = p.one(DPS); left = [s for s in MELEE + RANGED if s != vow]; F.info(27952, "Mortal Vow", 120, circle(5, Centre="target")); p.E(28.0, "act", one=True, a=BOSS, id=27952, x=0, z=0, f=0.0, on=vow, hits=[vow]); p.status(28.1, vow, VOW, 34.0)
    p.go(27.6, {s: at(q, 13.0) for s, q in zip(DPS, (225, 135, 200, 160))}, 28.2, exact=True); p.camp(27.6, [(["T1"], (-9, 0)), (["T2"], (9, 0)), (HEALS, (0, -2))], 28.3)
    who = [vow, "T1", "T2", left[0], left[1]]
    def hand(t, i, spot=(0.0, 0.0), was=None):
        a, b = who[i], who[i + 1]; F.info(27953, "Mortal Vow", 360, circle(5, Centre="target"), Split=True); p.E(t, "act", a=BOSS, id=27953, x=0, z=0, f=0.0, on=a, hits=[a, b]); p.go(t - 0.5, {a: (spot[0] - 0.8, spot[1]), b: (spot[0] + 0.8, spot[1])}, t + 0.1, exact=True)
        p.E(t + 0.05, "handon", who=a, on=b, id=VOW, val=ATONED, d=34.0, c=170, s=5.0, text="Mortal Vow was not handed on: Nidhogg enrages")
        out = [s for s in ALL if s not in (a, b)]; side_ = 1 if spot[1] <= 0 else -1
        if was:     # from where they stood for the last thing: the near side, west to east, so that nobody has to set off before it lands
            line = [s for s in out if s not in TANKS]; line.sort(key=lambda s: was[s][0]); it = iter(line); out = [s if s in TANKS else next(it) for s in out]; side_ = 1 if sum(was[s][1] for s in line) >= 0 else -1
        p.go(t - 0.6, {s: (spot[0] + 11.0 * (1 if j % 2 else -1) if s in TANKS else spot[0] + (j - 2.5) * 1.6, spot[1] + 9.0 * side_) for j, s in enumerate(out)}, t + 0.15)
    def afah(t):
        p.mark(t - 8.0, "Akh Afah"); p.say_cast(t, 27971, 8.0, f=90.0); p.say_cast(t, 27969, 8.0, by=hr, f=270.0); p.stack(t + 0.3, 27970, "H1", G1, 4.0, base=720, name="Akh Afah", by=BOSS); p.stack(t + 0.3, 27972, "H2", G2, 4.0, base=720, name="Akh Afah", by=hr)
        p.camp(t - 0.1, [(G1, (0, -6.0)), (G2, (0, 6.0))], t + 0.5, exact=True)
    for t in (32.0, 41.8): autos(p, t, hr)
    afah(39.3); p.camp(34.0, home, 35.0)
    # ---- Hallowed Wings: half the room, tanks nearest or farthest; and Nidhogg down one side
    def wings(t, side, near):
        aid = (27939 if near else 27940) if side > 0 else (27942 if near else 27943); p.say_cast(t, aid, 7.5, by=hr, f=270.0); p.aoe(t + 0.9, 27941 if side > 0 else 27944, rect(50, 22), 22.0, 11.0 * side, 270.0, name="Hallowed Wings", base=900)
        F.info(27945, "Hallowed Plume", 640, circle(10, Centre="target"))
        for s in TANKS: p.E(t + 0.8, "act", one=True, a=hr, id=27945, x=0, z=0, f=0.0, on=s, hits=[s])
    p.mark(43.5, "Hallowed Wings"); side, lane, near = p.one([1, -1]), p.one([1, -1]), p.coin(); top = p.one([1, -1]); p.leave(43.3); p.arrive(44.4, 11 * lane, 34 * top, 0.0 if top > 0 else 180.0); wings(52.4, side, near)
    p.aoe(53.5, 27966, rect(80, 22), s=5.0, by=BOSS, f=0.0 if top > 0 else 180.0, name="Cauterize", base=900); p.E(53.55, "walk", a=BOSS, x=p.X(11 * lane), z=p.Z(-34 * top), f=0.0 if top > 0 else 180.0, s=80.0)
    cx, cz = -11.0 * lane, -11.0 * side; o = 8.5 if near else -8.5; p.go(52.4, {"T1": (cx + o, cz - 8.5), "T2": (cx + o, cz + 8.5), **spread_((cx - o, cz), 0.7, rest)}, 53.8, exact=True)
    p.leave(54.2); p.arrive(56.4, -22, 0, 90.0); p.camp(59.0, [(ALL, (0, 6))], 60.0); hand(62.0, 0); autos(p, 58.4, hr)
    # ---- Wroth Flames: three goes of three orbs, Hraesvelgr down a lane, four hits to be walked out of the fire, and what is on people
    p.mark(63.0, "Wroth Flames"); O = lambda t: t + 62.9; p.say_cast(67.4, 27973, 2.5, f=90.0); sx, sy = p.one([1, -1]), p.one([1, -1]); rows = [p.one([(-1, 0, 1), (-1, 1, 0), (0, -1, 1), (0, 1, -1), (1, -1, 0), (1, 0, -1)]) for _ in range(3)]
    lane = p.one([-1, 0, 1]); top = p.one([1, -1]); q = p.mix(ALL); spread4, tangle, free2 = q[:4], q[4:6], q[6:]; p.status(O(5.97), spread4, SPREADING, 92.2 - O(5.97)); p.status(O(5.97), tangle, ENTANGLED, 92.2 - O(5.97))
    p.leave(O(5.0), hr, tg=False); p.target(O(4.98), False, hr); p.arrive(O(6.17), 11 * lane, 34 * top, 0.0 if top > 0 else 180.0, who=hr, tg=False); p.target(O(7.4), True, hr); p.target(O(15.35), False, hr)
    p.aoe(78.3, 27967, rect(80, 22), s=5.0, by=hr, f=0.0 if top > 0 else 180.0, name="Cauterize", base=900); p.E(78.35, "walk", a=hr, x=p.X(11 * lane), z=p.Z(-34 * top), f=0.0 if top > 0 else 180.0, s=80.0); p.E(79.4, "line", a=hr, id=7737); p.arrive(O(20.56), 22, 0, 270.0, who=hr, tg=False); p.target(O(21.8), True, hr)
    for n, (t, (ox, oz)) in enumerate(zip((6.63, 8.65, 11.83), ((0, 0), (13 * sx, 13 * sy), (-13 * sx, -13 * sy)))):
        hit = O((13.55, 15.53, 18.54)[n]) + 5.0
        for c in range(3): x, z = ox + (c - 1) * 6.0, oz + rows[n][c] * 6.0; a = p.enemy(O(t), f"SP{n}{c}", 0x33B6, "Scarlet Price", x, z, 180, until=hit + 1.4); p.aoe(hit, 26409, cross(44, 6), s=5.0, by=a, f=0.0, name="Flame Blast", base=900)
    p.icon(O(7.2), T := p.one(ALL), 62); p.cast(78.2, 27974, 8.0, f=90.0); e_ = 1 if lane < 0 else -1; s_ = -sy; path = [(20.5 * e_, 15.0 * s_), (13.0 * e_, 15.0 * s_), (5.6 * e_, 13.6 * s_), (-0.4 * e_, 9.1 * s_), (-0.4 * e_, 1.6 * s_)]
    F.info(27975, "Akh Morn", 560, circle(6, Centre="target"), Split=True); F.info(27974, "Akh Morn", 560, circle(6, Centre="target"), Split=True)
    for i, t in enumerate((78.2, 79.85, 81.42, 82.95)):
        p.E(t, "act", a=BOSS, id=27975 if i else 27974, x=0, z=0, f=0.0, on=T, hits=list(ALL)); k = f"AM{i}"; p.drop(t, k, T); p.E(t + 0.97, "obj", a=f"0.0:{k}", id=2012803, x=p.X(0), z=p.Z(0), at=f"mark:{k}", tl=1, tgt=5); p.E(t + 14.8, "unobj", a=f"0.0:{k}"); p.zone(t + 2.2, k, "circle", 0, 0, 5.6, d=12.2, mark=k, kills=False, hurts=80, why="the fire of Akh Morn")
    for (x, z), t, u in zip(path[:2] + path[3:], (77.2, 79.7, 83.7, 85.2), (78.35, 81.5, 83.85, 86.6)): p.go(t, spread_((x, z), 0.45, ALL), u, exact=True)
    # out from the sides, or out from the middle
    def tailwing(t, wing):
        if wing: p.say_cast(t, 27947, 5.5, f=90.0); [p.aoe(t + 1.0, 27948, rect(50, 21), -22.0, 14.5 * s, 90.0, s=6.5, name="Hot Wing", base=900) for s in (1, -1)]
        else: p.say_cast(t, 27949, 5.5, f=90.0); p.aoe(t + 1.0, 27950, rect(50, 16), -22.0, 0.0, 90.0, s=6.5, name="Hot Tail", base=900)
    wing = p.coin(); p.mark(84.0, "Hot Wing or Hot Tail"); tailwing(90.2, wing)
    if wing: at4, two = [(-18, 2.5), (-12, -2.5), (-6, 2.5), (0, 0)], [(15, 0), (8, 1)]
    else: at4, two = [(-20, -13), (-13, -19.5), (-5, -19.5), (-3, -11)], [(17, -11), (6, -12)]; at4 = [(x, z * s_) for x, z in at4]; two = [(x, z * s_) for x, z in two]
    p.go(90.8, was := {**dict(zip(spread4, at4)), tangle[0]: (two[0][0] - 0.6, two[0][1]), free2[0]: (two[0][0] + 0.6, two[0][1]), tangle[1]: (two[1][0] - 0.6, two[1][1]), free2[1]: (two[1][0] + 0.6, two[1][1])}, 92.4, exact=True)
    p.spread(92.2, 29739, spread4, 5.0, name="Spreading Flames", base=230)
    for a, b in zip(tangle, free2): p.stack(92.2, 29740, a, [a, b], 4.0, base=380, name="Entangled Flames")
    p.solve(84.6, 92.5); hand(96.1, 1, was=was); autos(p, 98.4, hr); autos(p, 101.8, hr); p.camp(99.5, home, 102.0); afah(108.4)
    # ---- wings again, with the tail
    p.mark(111.5, "Hallowed Wings and Hot Wing or Tail"); side, near, wing = p.one([1, -1]), p.coin(), p.coin(); wings(120.4, side, near); tailwing(120.4, wing); z_ = -side * (2.0 if wing else 15.0); o = 1 if near else -1
    p.go(120.2, {"T1": (19.5 * o, z_), "T2": (7.0 * o, z_), **spread_((-6.5 * o, z_ if not wing else -side * 2.0), 0.6, rest)}, 121.6, exact=True); p.camp(125.0, [(ALL, (0, 6))], 126.0); hand(130.1, 2); autos(p, 125.4, hr)
    # ---- Wyrmsbreath again: nobody's crossing another's, the tanks together; then a dragon for each half, by which breath they had
    p.mark(131.0, "Wyrmsbreath"); tied_ = p.mix(rest); fire, ice = tied_[:3], tied_[3:]; ties(133.9, 7.0); breath(140.1)
    p.go(140.2, {**dict(zip(fire, ((-17, -9.5), (-12, -5.8), (-17, 9.5)))), **dict(zip(ice, ((17, 9.5), (12, 5.8), (17, -9.5)))), "T1": (-0.6, 0), "T2": (0.6, 0)}, 141.1, exact=True)
    for a, aid, s, n in ((BOSS, 27961, "T1", "Dark Orb"), (hr, 27962, "T2", "Holy Orb")): F.info(aid, n, 900, circle(6, Centre="target"), Split=True, Share="tanks"); p.E(140.9, "act", a=a, id=aid, x=0, z=0, f=0.0, on=s, hits=list(TANKS))
    p.status(141.0, fire, BOILING, 12.6); p.status(141.0, ice, FREEZING, 12.6)
    p.mark(142.0, "Cauterize and Touchdown"); p.leave(146.2); p.leave(146.2, hr, tg=False); p.target(146.1, False, hr); m = p.one([1, -1]); p.arrive(147.3, -11 * m, -30, 180.0); p.arrive(147.3, 11 * m, -30, 180.0, who=hr, tg=False); p.target(148.8, True, hr)
    for a, aid, s, g_, x in ((BOSS, 27968, "T1", ice, -11 * m), (hr, 27969, "T2", fire, 11 * m)):
        # the same dive, but shared
        aid2 = 27966 if a == BOSS else 27967; p.aoe(153.4, aid2, rect(80, 22), s=5.0, by=a, f=180.0, name="Cauterize", base=900, dd=False, hits=[s] + g_); p.E(153.45, "walk", a=a, x=p.X(x), z=p.Z(34), f=180.0, s=80.0)
        p.go(152.6, {s: (x, -8.0), **{q_: (x + (i - 1) * 1.6, 4.0) for i, q_ in enumerate(g_)}}, 153.6, exact=True)
    must_still = fire; p.status(153.6, fire, PYRETIC, 2.5); p.E(154.6, "must", n="still", hits=list(fire), text="moved with Pyretic"); p.go(154.2, {q_: (11 * m + (i - 1) * 1.6, 4.0) for i, q_ in enumerate(fire)}, 156.2, exact=True)
    p.target(153.7, False); p.target(153.7, False, hr); p.E(154.6, "line", a=BOSS, id=7737); p.E(154.6, "line", a=hr, id=7737); F.info(28903, "Touchdown", 1100, circle(80, Centre="caster"), Falloff=20.0, FarPercent=22.0)
    for a, z in ((BOSS, 0.0), (hr, 25.0)): p.E(159.5, "put", a=a, x=p.X(0), z=p.Z(z if z else 0), f=0.0, v=True, warp=True); p.show(160.2, 27968, by=a); p.E(160.4, "act", a=p.helper(160.0, 160.4, 0, z), id=28903, x=p.X(0), z=p.Z(z), f=0.0, hits=list(ALL))
    p.camp(159.8, [(ALL, (0, -20.4))], 160.7, exact=True); p.target(161.0, True); p.target(161.0, True, hr)
    p.E(161.2, "line", a=BOSS, id=7737); p.E(161.2, "line", a=hr, id=7737); p.arrive(162.4, -22, 0, 90.0, tg=False); p.arrive(162.4, 22, 0, 270.0, who=hr, tg=False); hand(164.4, 3, (0.0, -9.0)); p.camp(168.0, home, 175.0)
    p.mark(162.0, "Enrage"); p.cast(186.8, 27937, 23.0, f=90.0); p.cast(186.8, 27937, 23.0, by=hr, f=270.0); F.info(27937, "Revenge of the Horde", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(186.8, "act", a=BOSS, id=27937, x=0, z=0, f=0.0)
    for a in ("27966", "27967"): F.actions[a]["Split"] = True      # shared, where more than one of them is in it
def autos(p, t, hr):
    """Both of them breathe on their own tank."""
    p.F.info(26416, "", 150, SINGLE, Auto=True); p.F.info(27938, "", 150, SINGLE); p.F.info(27946, "", 150, SINGLE)
    p.E(t, "act", a=BOSS, id=27938, x=0, z=0, f=90.0, on="T1", hits=["T1"]); p.E(t + 0.1, "act", a=hr, id=27946, x=0, z=0, f=270.0, on="T2", hits=["T2"])


# ------------------------------------------------------------------------------------------------ Dragon-king Thordan
def dragonking(p):
    F = p.F; p.sky(0.0, 47, 0.0); p.begin(0, 0, 0, up=False); p.E(0.02, "line", a=BOSS, id=7737, off=True); p.raid(2.0, 29156, 0, base=170, name="Shockwave"); p.E(12.0, "line", a=BOSS, id=7747); p.raid(17.8, 29752, 0, base=380, name="Alternative End"); p.target(26.8, True); p.busy.append((0, 27))
    home = [(["T1"], (-1.5, -5)), (["T2"], (6, 1)), (rest, (0, 6.5))]; p.camp(1.5, [(ALL, (0, 6))], 20.0)
    turnn = [0]
    def trinity(t):
        """One at each tank, and one at whoever else is nearest."""
        s = (MELEE + RANGED)[turnn[0] % 4]; turnn[0] += 1; p.show(t - 1.1, 28062); others = [x for x in rest if x != s]
        for aid, x in ((28063, "T1"), (28064, "T2"), (28065, s)): F.info(aid, "Trinity", 260 if x in TANKS else 190, circle(3, Centre="target")); p.E(t, "act", one=True, a=BOSS, id=aid, x=0, z=0, f=0.0, on=x, hits=[x])
        p.go(t - 0.3, {"T1": (0, -5), "T2": (5, 0), s: (-5, 0.5), **spread_((0, 8.0), 1.2, others)}, t + 0.15)
    def sword(t, end):
        """Flames: out from him. Ice: in under him. His sword says which."""
        flames = p.coin(); p.E(end - 5.0, "status", who=BOSS, id=SWORD, d=t - end + 5.0, par=298 if flames else 299); p.E(t, "act", a=BOSS, id=28049 if flames else 28050, x=0, z=0, f=0.0); F.info(28049, "Flames of Ascalon", 900, circle(8)); F.info(28050, "Ice of Ascalon", 900, donut(8, 50)); return flames
    def exa(e):
        p.mark(e - 6.2, "Exaflare's Edge"); p.say_cast(e, 28059, 6.0); fl = sword(e + 1.2, e); D8 = [45 * i for i in range(8)]
        while True:
            H = [p.one(D8) for _ in range(3)]; starts = [at(180 + 120 * i, 8.0) for i in range(3)]; lines = [[(a, h, [(a[0] + at(h, 7.0 * n)[0], a[1] + at(h, 7.0 * n)[1]) for n in range(1, 6)]) for h in (hd, hd + 90, hd - 90)] for a, hd in zip(starts, H)]
            hits_ = lambda i, j: any(math.dist(q, starts[j]) <= 7.0 for _, _, st in lines[i] for q in st)
            if sum(not any(hits_(i, j) for i in range(3) if i != j) for j in range(3)) == 1: break
        for a, hd, group in zip(starts, H, lines):
            p.aoe(e + 0.9, 28060, circle(6), *a, f=float(hd), s=6.9, name="Exaflare's Edge", base=900)
            for _, h, st in group:
                for n, (x, z) in enumerate(st):
                    if math.hypot(x, z) < 26: p.aoe(e + 0.9 + 1.87 * (n + 1), 28061, circle(6), x, z, f=float(h % 360), name="Exaflare's Edge", base=900)
        p.camp(e - 3.5, [(ALL, (0, 4.0))], e - 3.3); p.solve(e - 1.0, e + 11.0); p.camp(e + 12.2, home, e + 12.6)
    def morn(e, n):
        p.mark(e - 6.2, "Akh Morn's Edge"); p.say_cast(e, 28051, 6.0); fl = sword(e + 0.8, e); r = 10.4 if fl else 6.2; g = [["T1", "T2"], ["H1", "D1", "D3"], ["H2", "D2", "D4"]]
        for i, (seats, q) in enumerate(zip(g, (0, 240, 120))):
            x, z = at(q, 8.6); first, then = (29454, 28055) if not i else (29452 + i - 1, 28054)
            F.info(first, "Akh Morn's Edge", 470 if not i else 560, circle(4), Split=True); F.soaks[str(first)] = dict(Assigned=True, Count=1, Max=0, Unsoaked=400); F.info(then, "Akh Morn's Edge", 285 if not i else 340, circle(4), Split=True); F.soaks[str(then)] = dict(Assigned=True, Count=1, Max=0, Unsoaked=400)
            h = p.helper(e - 6.0, e + 0.7, x, z); p.E(e - 6.0, "cast", a=h, id=first, s=6.4, f=0.0); p.E(e + 0.7, "act", a=h, id=first, x=p.X(x), z=p.Z(z), f=0.0, hits=seats); p.go(e + 0.3, spread_(at(q, r), 0.7, seats), e + 0.95, exact=True); p.go(e + 2.0, spread_((x, z), 0.8, seats), e + 2.9 + 1.1 * (n - 2), exact=True)
            for j in range(n - 1): t = e + 2.8 + 1.1 * j; p.E(t, "act", a=p.helper(t - 0.3, t, x, z), id=then, x=p.X(x), z=p.Z(z), f=0.0, hits=seats)
        for j in range(n - 1): p.show(e + 2.6 + 1.1 * j, 28052 if j % 2 == 0 else 28053)
        p.camp(e + 5.6 + 1.1 * (n - 2), home, e + 6.2 + 1.1 * (n - 2))
    def giga(e):
        p.mark(e - 8.2, "Gigaflare's Edge"); p.say_cast(e, 28057, 8.0); fl = sword(e + 1.1, e); d = p.r.randrange(3) * 120; w = p.one([120, -120]); F.info(28058, "Gigaflare's Edge", 900, circle(20)); hz = []
        for i, aid in enumerate((28058, 28114, 28115)): x, z = at(d + w * i, 14.0); p.aoe(e + 1.0 + 3.9 * i, aid, circle(20), x, z, s=9.0 + 4.0 * i, name="Gigaflare's Edge", base=900)
        p.solve(e - 1.0, e + 9.2); p.camp(e + 11.5, home, e + 12.0)
    exa(37.1); trinity(46.3); trinity(50.4); morn(58.3, 5); trinity(70.9); trinity(75.0); giga(84.9); trinity(104.0); trinity(108.0); exa(115.9); trinity(124.9); trinity(128.9); morn(136.9, 6); trinity(150.6); trinity(154.7); giga(164.6); trinity(183.9); trinity(188.0)
    exa(195.9); trinity(204.9); trinity(208.9); morn(216.8, 7); trinity(231.6); trinity(235.7)
    # ---- Morn Afah's Edge: three towers for all of them, harder every time
    p.mark(237.4, "Morn Afah's Edge"); e = 247.6; p.say_cast(e, 28206, 10.0); g = [["T1", "H1", "D1"], ["T2", "H2", "D2"], ["D3", "D4"]]
    for i, seats in enumerate(g):
        x, z = at(120 * i, 8.6)
        for j, t in enumerate((248.3, 251.5, 254.6, 257.7, 260.8)):
            aid = 29455 + i if not j else 28208; F.info(aid, "Morn Afah's Edge", 900 if not j else 9000, circle(4), Split=True, **({} if not j else dict(Percent=9999.0, TankPercent=9999.0))); F.soaks[str(aid)] = dict(Assigned=True, Count=1, Max=0, Unsoaked=9999)
            h = p.helper(t - (10.0 if not j else 0.3), t, x, z); 
            if not j: p.E(t - 10.4, "cast", a=h, id=aid, s=10.1, f=0.0)
            p.E(t, "act", a=h, id=aid, x=p.X(x), z=p.Z(z), f=0.0, hits=seats)
        p.go(247.6, spread_((x, z), 0.8, seats), 261.0, exact=True)
    for t in (250.7, 253.8, 256.9, 260.0): p.show(t, 28207)


FIGHT.knock_off = [26820]
FIGHT.trade = dict(A=CLAW, B=FANG, Lock=2777, Touch=1.0, Seconds=3.0, LineA=52, LineB=51, ToA=BOSS, ToB="0.0:RE")
FIGHT.part_name, FIGHT.killed = "Ser Adelphel and Ser Grinnaux", True; FIGHT.hp = 16.0
FIGHT.apart = {27970: 0.03, 27972: 0.03}      # Akh Afah: the two dragons within three hundredths of each other
PARTS = [(FIGHT, knights),
         (FIGHT.part("Ser Charibert", 0x313B, "Ser Charibert", 46.0, auto=0, hp=20.0, killed=False, wears=DRESS["CH"]), charibert),
         (FIGHT.part("King Thordan", 0x313C, "King Thordan", 194.0, auto=25531, hp=44.0, radius=21.0, square=False, wears=THORDAN), thordan),
         (FIGHT.part("Nidhogg", 0x313D, "Nidhogg", 125.5, auto=26416, hp=31.0, wears=NIDHOGG), nidhogg),
         (FIGHT.part("The Eyes", 0x3141, "Left Eye", 92.5, start=(-7, -3), auto=0, hp=11.0), eyes),
         (FIGHT.part("Haurchefant", 0x313B, "Ser Charibert", 54.0, auto=0, hp=20.0, killed=False, wears=DRESS["CH"]), interlude),
         (FIGHT.part("King Thordan again", 0x3143, "King Thordan", 179.0, auto=25531, hp=36.0, radius=21.0, square=False, wears=THORDAN, floors={**FIGHT.floors, 5: 0x20}), dragoncrown),
         (FIGHT.part("Nidhogg and Hraesvelgr", 0x3144, "Nidhogg", 188.5, start=(-22, 0), auto=0, hp=21.0), dragons),
         (FIGHT.part("Dragon-king Thordan", 0x3148, "Dragon-king Thordan", 262.0, auto=0, hp=60.0, radius=21.0, square=False), dragonking)]
