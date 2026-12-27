"""Abyssos: The Eighth Circle (Savage), second half. Hephaistos, waist up out of the north wall."""
from lib import *

T0 = 5000.0
HOME = {"T1": (-3, -9), "T2": (3, -9), "D1": (-5, -7), "D2": (5, -7), "H1": (-5, 3), "H2": (5, 3), "D3": (-9, 1), "D4": (9, 1)}
FIGHT = Fight("p8s2", "P8S Part 2 - Hephaistos II", 1088, 0x3AE5, "Hephaistos", 512.0, square=True, auto=29378, start=(0, -30), homes=HOME)
FIGHT.wreck = {31165: [3412], 31166: [3412]}                                                    # either of those on Natural Alignment: Forcible Failure
FIGHT.soaks["31155"] = dict(Assigned=True, Count=2, Max=2, Unsoaked=9999, Inside=True); FIGHT.soaks["31156"] = dict(Assigned=True, Count=3, Max=3, Unsoaked=9999, Inside=True)


def pyr(p, t): p.raid(t, 31199, 5.0, 370, "Aioniopyr")
def unholy(p, t): p.cast(t, 31197, 5.0); p.icon(t - 5.0, TANKS, 344); p.spread(t + 0.7, 31198, TANKS, 6.0, name="Tyrant's Unholy Darkness", base=950); p.go(t + 0.6, {"T1": (-14, -8), "T2": (14, -8)}); p.camp(t + 0.6, [(HEALS + DPS, (0, 4))])


def ashing(p, t, left=None, camp=True):
    left = p.coin() if left is None else left; x = -10.5 if left else 10.5; p.aoe(t, 31191 if left else 31192, rect(46, 21), x, -23, 180, s=6.0, name="Ashing Blaze", base=350, cast_id=None); p.cast(t, 31191 if left else 31192, 6.0, f=180)
    if camp: p.camp(t, [(ALL, (-x * 0.35, 2))])
    return -1 if x > 0 else 1


def lanes(p, t, free=None):
    """Clones along two walls, a lane each; what is left."""
    a, b = p.mix([0, 1, 2, 3]), p.mix([0, 1, 2, 3]); hot = a[:2]; hz = []
    for i, k in enumerate(hot): x = -15 + 10 * k; e = p.enemy(t - 7.5, f"LN{int(t)}{i}", 0x3AE7, "Illusory Hephaistos", x, -22, 180, until=t + 0.8); p.aoe(t, 31371, rect(60, 10), x, -22, 180, s=6.0, name="End of Days", base=330, by=e); hz.append((rect(60, 10), x, -22, 180))
    return [-15 + 10 * k for k in a[2:]], hz


def fires(p, t, kind, s, who=None, side=0):
    """The two who are cast on: with each other's party, or everyone apart; fire for the three furthest, ice for the two nearest."""
    if kind == "stack":
        for g, x in ((G1, -8), (G2, 8)): p.stack(t, 31167, g[1], g, 6.0, name="Forcible Fire III"); p.camp(t, [(g, (x, 0) if not side else (side * 10, -8 if x < 0 else 9))])
    else:
        spots = [(-15, -13), (-15, 0), (-15, 13), (-5, 8), (5, 8), (15, 13), (15, 0), (15, -13)] if not side else [(side * a, b) for a in (4.5, 16) for b in (-16, -6, 5, 16)]
        p.spread(t, 31168, ALL, 6.0, name="Forcible Fire II"); p.go(t, dict(zip(["H1", "T1", "D3", "D1", "D2", "D4", "T2", "H2"], spots)), exact=True)


def aligned(p, t, two): p.cast(t, 31163, 5.0); p.status(t + 1.0, two, 3412, 60.0)


def flip(p, t1, t2, ice, two):
    """Fire in twos on the three furthest and frost in threes on the two nearest: first one, then the other."""
    rest = [s for s in ALL if s not in two]
    for t, cold in ((t1, ice), (t2, not ice)):
        if cold: groups = [(rest[:3], (-3.5, -6)), (rest[3:], (3.5, -6))]; [(p.stack(t, 31166, g[0], g, 5.0, name="Forcible Difreeze"), p.camp(t, [(g, (q[0] * 1.9, q[1]))])) for g, q in groups]; p.go(t, {two[0]: (-13, 14), two[1]: (13, 14)})
        else: groups = [(rest[:2], (-15, 10)), (rest[2:4], (0, 17)), (rest[4:], (15, 10))]; [(p.stack(t, 31165, g[0], g, 6.0, name="Forcible Trifire"), p.camp(t, [(g, q)])) for g, q in groups]; p.go(t, {two[0]: (-3, -7), two[1]: (3, -7)})


def concept(p, t0, second):
    """High Concept. Three go off now and three later, huge, and what each is left with makes one half of what a tower wants."""
    p.raid(t0, 28938, 5.0, 330, "High Concept"); m = p.mix(DPS) + p.mix(SUP); m = p.mix(m); short, long_, (s2, s3) = m[:3], m[3:6], m[6:]
    ids = (3330, 3331, 3332); perf = (3333, 3334, 3335); t1, t2 = t0 + 8.1, t0 + 26.1
    for i in range(3): p.status(t0 + 0.8, short[i], ids[i], 7.3); p.status(t0 + 0.8, long_[i], ids[i], 25.3)
    p.status(t0 + 0.8, s2, 3346, 7.3); p.status(t0 + 0.8, s3, 3347, 7.3); p.target(t0, False); p.cast(t0 + 7.7, 31158, 3.0)
    corner = [(-18.5, -18.5), (-18.5, 18.5), (18.5, 18.5)]
    p.spread(t1, 31149, short, 20.0, name="Conceptual Shift", base=190); p.go(t1 - 0.1, dict(zip(short, corner)), t1 + 0.2)
    p.stack(t1, 31155, s2, [s2, long_[0]], 6.0, name="Splicer", base=380); p.stack(t1, 31156, s3, [s3, long_[1], long_[2]], 6.0, name="Splicer", base=560); p.camp(t1 - 0.1, [([s2, long_[0]], (18, -18)), ([s3, long_[1], long_[2]], (10, -7))], t1 + 0.2)
    for i in range(3): p.status(t1 + 0.2, short[i], perf[i], 14.0)
    # Which two make it: green is the first and second, blue the first and third, purple the second and third.
    def towers(t, spots, who, col, base):
        for (x, z), s in zip(spots, who): p.tower(t, 31159, x, z, 3.0, [s], s=8.0, name="Arcane Channel", base=150); p.go(t, {s: (x, z)})
        for i in col: p.map(t - 11.5, i, 0x00020001); p.map(t + 0.5, i, 0x00080004)
    c = p.r.randrange(3); two = {0: (short[1], short[2]), 1: (short[0], short[2]), 2: (short[0], short[1])}[c]; towers(t1 + 11.8, [(0, -10), (0, 10)], two, {0: (0x1E, 0x1F), 1: (0x28, 0x29), 2: (0x32, 0x33)}[c], 0)
    left = ashing(p, t1 + 11.8, camp=False); w = t1 + 11.8
    # The blaze takes one half; a tower at its line is held from just outside.
    p.camp(w, [([s for s in ALL if s not in two], (7 * left, 0))]); [p.go(w - 0.05, {s: (1.7 * left, z)}) for s, z in zip(two, (-10, 10))]
    p.cast(t2 - 0.4, 31158, 3.0); p.spread(t2, 31149, long_, 20.0, name="Conceptual Shift", base=190); p.go(t2 - 0.1, dict(zip(long_, corner)), t2 + 0.2); rest = [s for s in ALL if s not in long_]; p.camp(t2 - 0.1, [(rest, (17, -17))], t2 + 0.2)
    for i in range(3): p.status(t2 + 0.2, long_[i], perf[i], 14.0)
    four = [long_[0], long_[1], s2, s3] if not second else [long_[0], long_[1], long_[2], next(s for s in short if s not in two)]
    if not second: c = p.r.randrange(3); spots, codes = [(0, -15), (0, -5), (0, 5), (0, 15)], {0: (0x1A, 0x1B, 0x1C, 0x1D), 1: (0x24, 0x25, 0x26, 0x27), 2: (0x2E, 0x2F, 0x30, 0x31)}[c]
    else: spots = [(-5, -5), (5, -5), (-5, 5), (5, 5)]; codes = tuple(p.one([0x20, 0x2A, 0x34]) + i for i in range(4))
    t3 = t2 + 12.1 if not second else t0 + 38.3; towers(t3, spots, four, codes, 0); others = [s for s in ALL if s not in four]
    if not second:
        left = ashing(p, t3, camp=False); p.camp(t3, [(others, (7 * left, 0))]); [p.go(t3 - 0.05, {s: (1.7 * left, z)}) for s, (_, z) in zip(four, spots)]
    else:
        # Tied to those who are not needed: led off so that each line crosses nothing.
        for i, s in enumerate(others): x = (-15, -15, 15, 15)[i]; q = (x, -18 if i % 2 else 18); e = p.enemy(t3 - 11.0, f"EM{i}", 0x3AE6, "Illusory Hephaistos", *q, 0 if i % 2 == 0 else 180, until=t3 + 0.8); p.tether(t3 - 9.0, e, s, 84, 9.0); p.F.info(31161, "End of Days", 180, rect(60, 10), AimFirst=True); p.E(t3, "act", a=e, id=31161, x=0, z=0, f=0.0, on=s, hits=[s]); p.go(t3, {s: (math.copysign(18.6, x), -14.5 if i % 2 else 14.5)})
    p.target(t3 + 3.3, True); return t3


def pull(p):
    pyr(p, 16.0); unholy(p, 27.2)
    p.mark(34, "Natural Alignment"); two = [p.one(SUP), p.one(DPS)]; aligned(p, 40.4, two); p.say_cast(49.5, 31164, 3.0); stack = p.coin(); p.show(55.6, 31369)
    fires(p, 58.6, "stack" if stack else "spread", 0); [(p.drop(55.6, f"TF{s}", s), p.aoe(58.7, 31370, circle(6), s=3.0, name="Tyrant's Flare", mark=f"TF{s}", base=160)) for s in ALL]; p.camp(55.5, [(ALL, (0, 2))])
    side = ashing(p, 64.6, camp=False); fires(p, 64.8, "spread" if stack else "stack", 0, side=side); ice = p.coin(); p.show(70.0, 31164); flip(p, 76.4, 82.4, ice, two); pyr(p, 88.7); unholy(p, 101.9)
    p.mark(108, "High Concept"); concept(p, 118.6, False); p.say_cast(162.8, 31374, 3.0); pyr(p, 170.9)

    p.mark(178, "Limitless Desolation"); p.cast(185.3, 30189, 5.0); order = list(zip(p.mix(DPS), p.mix(SUP))); west = {**dict(zip(SUP, [(-15, -15), (-15, -5), (-5, -15), (-5, -5)])), **dict(zip(DPS, [(15, -15), (15, -5), (5, -15), (5, -5)]))}
    home = {**dict(zip(SUP, [(-17, -16), (-17, -5), (-6, -16), (-6, -5)])), **dict(zip(DPS, [(17, -16), (17, -5), (6, -16), (6, -5)]))}
    p.go(185.2, home, 186.6)
    # Fire on two at a time, a flare where each stood, and then a tower on their half of the room.
    for n, pr in enumerate(order):
        t = 186.5 + 3.0 * n; p.spread(t, 30192, list(pr), 6.0, name="Tyrant's Fire III", base=160); p.go(t, {s: home[s] for s in pr}, t + 0.2)
        for s, x in zip(pr, (1, -1)): p.drop(194.4 + 2.95 * n, f"LD{s}", s); p.aoe(197.5 + 2.95 * n, 31368, circle(8), s=3.0, name="Tyrant's Flare II", mark=f"LD{s}", base=250); q = (x * (15 if n % 2 == 0 else 5), 15 if n < 2 else 5); p.tower(197.5 + 2.95 * n, 31189, *q, 4.0, [s], s=8.0, name="Burst", base=160); p.go(197.4 + 2.95 * n, {s: q}); p.go(194.3 + 2.95 * n, {s: (x * (3.5 if n % 2 else 17), -1 if n < 2 else -5)}, 194.6 + 2.95 * n)
    pyr(p, 213.2); unholy(p, 226.3)
    p.mark(233, "Natural Alignment 2"); two = [p.one(SUP), p.one(DPS)]; aligned(p, 241.5, two); p.say_cast(247.6, 31170, 3.0); inv = p.coin(); p.status(248.5, two if inv else two[:1], 3349, 40.0); p.say_cast(253.7, 31164, 3.0); stack = p.coin()
    free, _ = lanes(p, 261.5); free = sorted(free); fires(p, 264.6, "stack" if stack else "spread", 0); fires(p, 270.6, "spread" if stack else "stack", 0); p.camp(261.4, [(G1, (free[0], 2)), (G2, (free[1], 2))]); ice = p.coin(); flip(p, 281.8, 287.9, ice, two); ashing(p, 293.8); pyr(p, 301.9); unholy(p, 315.0)
    p.mark(321, "High Concept 2"); concept(p, 331.7, True); p.mark(383, "Ego Death"); p.cast(390.0, 31162, 10.0); p.raid(390.2, 31366, 0, 200, "Ego Death"); p.status(392.0, ALL, 3406, 120.0)

    def dominion(t):
        """Four are hit apart; the towers after are for the other four first, then theirs."""
        p.raid(t, 31193, 7.0, 330, "Dominion"); four = p.mix(SUP)[:2] + p.mix(DPS)[:2]; rest = [s for s in ALL if s not in four]; p.spread(t + 1.1, 31195, four, 6.0, name="Orogenic Deformation", base=190)
        p.go(t + 1.0, dict(zip(four, [(-17, -8), (-7, -8), (7, -8), (17, -8)]))); p.camp(t + 1.0, [(rest, (0, 8))])
        for w, who, row in ((t + 8.1, rest, 5), (t + 14.1, four, 14)):
            for i, s in enumerate(who): q = (-15 + 10 * i, row); p.tower(w, 31196, *q, 3.0, [s], s=7.0, name="Orogenic Shift", base=150); p.go(w, {s: q})
    agon = lambda t: p.raid(t, 31266, 8.0, 400, "Aionagonia")
    p.mark(417, "Aionagonia"); agon(424.5); dominion(434.6); agon(453.8); dominion(463.9); agon(483.0); p.mark(489, "Ego Death (enrage)"); p.enrage(506.3, 31204, 16.0)
