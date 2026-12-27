"""Anabaseios: The Eleventh Circle (Savage). Themis. Light is out and by fours; dark is in and by twos."""
from lib import *

FIGHT = Fight("p11s", "P11S - Themis", 1152, 0x3EF2, "Themis", 678.0, auto=33332, start=(0, 0))
PR = (("T1", "D1"), ("T2", "D2"), ("H1", "D3"), ("H2", "D4"))
WIDE, NARROW = line(23, 26), line(23, 16)


def eunomia(p, t): p.raid(t, 33323, 5.0, 380, "Eunomia")
def dike(p, t):
    p.cast(t, 33325, 7.0); p.icon(t - 7, TANKS, 475); p.spread(t, 33327, ["T1"], 1.0, name="Dike", base=540); p.spread(t, 33328, ["T2"], 1.0, name="Dike", base=460); p.spread(t + 3.1, 33329, ["T2"], 1.0, name="Dike", base=540); p.spread(t + 3.1, 33330, ["T1"], 1.0, name="Dike", base=460); p.go(t, {"T1": (-4, -5), "T2": (4, -5)})


def styx(p, t, n):
    p.cast(t, 33303, 5.0); p.icon(t - 5, "H1", 305)
    for i in range(n): p.stack(t + 1.1 * i, 33303 if i == 0 else 33304, "H1", ALL, 6.0, name="Styx", base=560)
    p.camp(t, [(ALL, (0, 4))], t + 1.1 * n - 0.9)


def law(p, t, light, spots, until=None):
    """Fours on the healers, or twos on the damage dealers. spots: two for the one, four for the other."""
    if light: [(p.stack(t, 33276, g[1], g, 6.0, base=getattr(p.F, "law", None), name="Inevitable Law"), p.camp(t, [(g, q)], until)) for g, q in zip((G1, G2), spots)]
    else: [(p.stack(t, 33277, pr[1], pr, 3.0, name="Inevitable Sentence"), p.camp(t - 0.45, [(pr, q)], until, exact=True)) for pr, q in zip(PR, spots)]


def jury(p, t, law_t):
    """A line at each; then where they stood, circles to be out of or rings to be out of; then together."""
    light = p.coin(); p.move(t - 7.0, BOSS, 0, 0); p.cast(t, 33254 if light else 33255, 6.0); p.aimed(t + 0.2, 33256 if light else 33257, rect(50, 8), ALL, 0, 0, name="Jury Overruling", base=160, copies=(0x3EF4, "Themis"))
    r = 8.0 if light else 6.8; p.clock(t + 0.1, r, until=t + 0.35)
    for s in ALL: k = f"JR{int(t)}{s}"; p.drop(t + 0.3, k, s); p.aoe(t + 3.4, 33258 if light else 33259, circle(5) if light else donut(2, 9), s=3.1, name="Illusory Glare" if light else "Illusory Gloom", mark=k, base=200)
    p.clock(t + 3.3, 15.5 if light else 16.6)
    # Whoever is next to whom on the clock.
    if light: [(p.stack(law_t, 33276, g[0], g, 6.0, base=getattr(p.F, "law", None), name="Inevitable Law"), p.camp(law_t, [(g, q)])) for g, q in ((["H1", "D1", "D4", "T1"], (-10.5, -2)), (["H2", "D2", "D3", "T2"], (10.5, 2)))]
    else: [(p.stack(law_t, 33277, pr[1], pr, 3.0, name="Inevitable Sentence"), p.camp(law_t - 0.4, [(pr, at(a, 13.0))], law_t + 0.2, exact=True)) for pr, a in ((("T1", "D4"), 337.5), (("H2", "D3"), 67.5), (("T2", "D2"), 157.5), (("H1", "D1"), 247.5))]


def upheld(p, t, law_t):
    """He jumps on someone: everyone together and then out, or a tank alone and then in close."""
    light = p.coin(); p.move(t - 8.0, BOSS, 0, 0); p.cast(t - 0.4, 34771 if light else 34772, 7.3)
    if light:
        p.tether(t - 7.0, BOSS, "H1", 249, 7.0); p.stack(t, 33266, "H1", ALL, 6.0, by=BOSS, lands=True, name="Upheld Overruling", base=1100); p.camp(t, [(ALL, (0, 0))]); p.drop(t, f"UL{int(t)}", "H1"); p.aoe(t + 4.0, 33270, circle(13), 0, 0, s=3.5, name="Lightburst", base=330, mark=f"UL{int(t)}"); p.camp(t + 3.9, [(G1, (-16, 0)), (G2, (16, 0))]); law(p, law_t, True, ((-16, 0), (16, 0)))
    else:
        d = 0; q = at(d, 13.0); p.tether(t - 7.0, BOSS, "T1", 249, 7.0); p.spread(t, 33267, ["T1"], 13.0, by=BOSS, lands=True, name="Upheld Overruling", base=950); p.go(t, {"T1": q}, t + 0.3); p.camp(t, [([s for s in ALL if s != "T1"], at(d + 180, 6.0))])
        k = f"UD{int(t)}"; p.drop(t, k, "T1"); p.aoe(t + 4.0, 33271, donut(8, 50), *q, s=3.5, name="Dark Perimeter", base=330, mark=k); p.go(t + 3.9, {s: q for s in ALL}, exact=f"mark:{k}"); law(p, law_t, False, [tuple(a + b for a, b in zip(q, turn(w, d))) for w in ((-5, 1), (5, 1), (-2.6, 6.2), (2.6, 6.2))])


def line_out(p, t, t2, aids, light, x, f, base=330):
    """Down a line; then wider, or to both sides of it."""
    p.aoe(t, aids[0], NARROW, x, 0, f, s=8.2, name="Divisive Overruling", base=base); hz = [(t, NARROW, x, 0, f)]
    if light: p.aoe(t2, aids[1], WIDE, x, 0, f, s=10.8, name="Divine Ruination", base=base); hz.append((t2, WIDE, x, 0, f))
    else:
        for k, sgn in ((2, 1), (3, -1)): u, v = turn((16 * sgn, 0), f); p.aoe(t2, aids[k], NARROW, x + u, v, f, s=10.8, name="Ripples of Gloom", base=base); hz.append((t2, NARROW, x + u, v, f))
    return hz


def divisive(p, t, law_t):
    light = p.coin(); f = p.one([0, 90, 45, 135]); p.move(t - 7.0, BOSS, 0, 0); p.cast(t, 33260 if light else 33261, 6.3, f=f); line_out(p, t + 1.9, t + 4.5, (33262, 33263, 33264, 33265), light, 0, f)
    p.camp(t + 1.8, [(G1, turn((-9.6, 0), f)), (G2, turn((9.6, 0), f))])
    law(p, law_t, light, [turn(q, f) for q in (((-15.5, 0), (15.5, 0)) if light else ((0, -13), (0, -4.5), (0, 4.5), (0, 13)))])


def arche(p, t, light, sph=False, lines_=None):
    """Mirrors on the edge, a beam each."""
    lines_ = lines_ or p.mix([(-10, 0), (0, 0), (10, 0), (-10, 90), (0, 90), (10, 90)])[:4]; hz = []
    for i, (x, f) in enumerate(lines_): q = turn((x, -22), f); e = p.enemy(t - 7.5, f"MR{int(t)}{i}", 0x3EF5 if light else 0x3EF6, "", *q, f + 180, until=t + 0.8); p.aoe(t, 33299 if light else 33300, rect(50, 10), *q, f + 180, s=5.5, name="Arche", base=300, by=e); hz.append((t, rect(50, 10), *q, f + 180))
    return hz


def dismissal(p, t, law_t, mirrors=None):
    """Thrown from him, then in or out."""
    light = p.coin(); p.move(t - 6.5, BOSS, 0, 0); p.cast(t - 0.5, 34692 if light else 34693, 5.0); f = p.one([0, 90]); hz = []
    if mirrors: hz = arche(p, mirrors, p.coin(), lines_=[(0, f), (p.one([-10, 10]), f + 90)])
    d1, d2 = f + 45, f + 225
    p.push(t, 34694 if light else 34695, 11.0, 0, 0, s=5.5, name="Dismissal Overruling", base=220); p.go(t - 0.1, {s: at((d1 if s in G1 else d2) + 6 * ((G1 if s in G1 else G2).index(s) - 1.5), 3.0) for s in ALL}, t + 0.3, exact=True)
    m = mirrors or t + 2.4
    if hz: p.camp(m - 0.1, [(G1, clear([h[1:] for h in hz], at(d1, 14.0), 18.0)), (G2, clear([h[1:] for h in hz], at(d2, 14.0), 18.0))])
    if light: p.aoe(t + 5.0, 34696, circle(13), 0, 0, s=10.5, name="Inner Light", base=330); law(p, law_t, True, (at(d1, 16.0), at(d2, 16.0)))
    else: p.aoe(t + 5.0, 34697, donut(8, 50), 0, 0, s=10.5, name="Outer Dark", base=330); law(p, law_t, False, [at(k, 5.2) for k in (315, 45, 225, 135)])


def messengers(p, t1, t2, law_t):
    """Two of her at the wall and then herself: three lines, each with its own second half."""
    for _ in range(400):
        f = p.one([0, 90]); xs = p.mix([-13, 13, 0])[:2]; kinds = [p.coin(), p.coin(), p.coin()]; hz = []
        def hzl(t, u, light, x, g): return [(t, NARROW, *turn((x, 0), g), g)] + ([(u, WIDE, *turn((x, 0), g), g)] if light else [(u, NARROW, *turn((x + 16 * s, 0), g), g) for s in (1, -1)])
        hz = hzl(t1, t1 + 3.2, kinds[0], xs[0], f) + hzl(t1, t1 + 3.2, kinds[1], xs[1], f) + hzl(t2, t2 + 2.6, kinds[2], 0, f + 90)
        path = route(p, hz, (0.0, 0.0), t1 - 4.0, step=1.0, grow=0.6)
        if path: break
    for i in (0, 1): q = turn((xs[i], -21), f); e = p.enemy(t1 - 10.0, f"SM{int(t1)}{i}", 0x3EF3, "Illusory Themis", *q, f + 180, until=t1 + 4.0); p.cast(t1 - 0.5, 33306 if kinds[i] else 33307, 8.7, by=e, f=f + 180)
    for h in hz:
        own = h in hz[-(2 if kinds[2] else 3):]; first = h[0] in (t1, t2); aid = (34741 if own else 33308) if first else ((34742 if own else 33309) if h[1] is WIDE else (34743 if own else 33310)); p.aoe(h[0], aid, *h[1:], s=9.0, name="Divisive Ruling" if first else "Divine Ruination" if h[1] is WIDE else "Ripples of Gloom", base=330)
    p.move(t2 - 9.0, BOSS, 0, 0); p.cast(t2 - 0.5, 34739 if kinds[2] else 34740, 7.8, f=(f + 90) % 180); follow(p, path or []); law(p, law_t, kinds[2], [turn(q, f + 90) for q in (((-15.5, 0), (15.5, 0)) if kinds[2] else ((0, -13), (0, -4.5), (0, 4.5), (0, 13)))])


def ruling(p, t):
    """One of her for the party, one for a tank; then out from the one and in close to the other."""
    # Hers go to whoever they are tied to: the tank takes theirs north, the party south.
    d, a, b = p.one(CARD), at(0, 13.5), at(180, 13.5)
    for i, (q, aid, tie) in enumerate(((a, 34769, "T1"), (b, 34768, "H1"))): e = p.enemy(t - 12.5, f"UR{int(t)}{i}", 0x3EF3, "Illusory Themis", *at(d + 90 + 180 * i, 15.0), d, until=t + 4.6); p.cast(t - 0.3, aid, 10.8, by=e); p.tether(t - 9.0, e, tie, 249, 9.0)
    p.spread(t, 33313, ["T1"], 13.0, by=f"0.0:UR{int(t)}0", lands=True, name="Upheld Ruling", base=500); rest = [s for s in ALL if s != "T1"]; p.stack(t, 33312, "H1", rest, 6.0, by=f"0.0:UR{int(t)}1", lands=True, name="Upheld Ruling", base=1050); p.go(t, {"T1": a}, t + 0.3); p.camp(t, [(rest, b)], t + 0.3)
    lit, dark = f"RL{int(t)}", f"RD{int(t)}"; p.drop(t, lit, "H1"); p.drop(t, dark, "T1")      # each goes off where the one it landed on stood
    p.aoe(t + 4.0, 33316, circle(13), *b, s=3.5, name="Lightburst", base=330, mark=lit); p.aoe(t + 4.0, 33317, donut(8, 50), *a, s=3.5, name="Dark Perimeter", base=330, mark=dark); p.go(t + 3.9, {s: a for s in ALL}, exact=f"mark:{dark}")


def stream(p, cast, t):
    """Three of them turn a beam ten degrees at a time."""
    p.say_cast(cast, 33283, 4.0)
    for _ in range(400):
        w = p.one([1, -1]); a0 = p.r.randrange(0, 360, 15); src = [at(a0 + 120 * i, 13.0) for i in range(3)]; aim = [p.r.randrange(0, 360, 10) for _ in range(3)]
        hz = [(t + 1.02 * n, rect(50, 10), *q, a + w * 10 * n) for n in range(7) for q, a in zip(src, aim)]; path = route(p, hz, (0.0, 0.0), t - 6.0, step=1.5, grow=0.5, speed=5.0)
        if path: break
    for i, (q, a) in enumerate(zip(src, aim)): e = p.enemy(cast, f"AC{int(t)}{i}", 0x3EF9, "Arcane Cylinder", *q, a, until=t + 6.6); p.icon(t - 7.9, e, 156 if w > 0 else 157)
    for k, h in enumerate(hz): p.aoe(h[0], 33287 if k < 3 else 33288, *h[1:], s=8.0 if k < 3 else 0.0, name="Lightstream", base=280)
    follow(p, path or [])


def current(p, cast, t, blind=None):
    p.say_cast(cast, 33284, 4.0); a, w = p.one([0, 90]), p.one([1, -1]); p.map(t - 7.1, 2 if a == 90 else 1, 0x00020001 if w > 0 else 0x00200010)
    # Which way it goes round, on her as well; and the floor's own mark goes with the last of it.
    p.icon(t - 7.1, BOSS, 156 if w > 0 else 157); p.map(t + 7.8, 2 if a == 90 else 1, 0x00080004 if w > 0 else 0x00800004)
    for n in range(8):
        for q in ((0, 0), at(a + 22.5 * w * n, 13.0), at(a + 180 + 22.5 * w * n, 13.0)): p.aoe(t + 1.05 * n, 33289 if n == 0 else 33290, circle(8), *q, s=7.0 if n == 0 else 0.0, name="Dark Current", base=280)
    # In the two gaps, going round with it.
    if blind: p.spread(blind, 33322, ALL, 6.0, name="Blinding Light", s=5.0, icon=466)
    for n in range(8):
        w_ = t + 1.05 * n - 0.1; base = a + 22.5 * w * n
        p.go(w_, {s: at(base + (90 if s in G1 else 270) + ((-32, -11, 11, 32)[(G1 if s in G1 else G2).index(s)]), (18.3, 11.2, 18.3, 12.5)[(G1 if s in G1 else G2).index(s)]) for s in ALL}, w_ + 0.15, exact=True)


def ties(p, t, until):
    """Tied four ways: near ones must keep near, far ones keep far."""
    p.cast(t, 33278, 4.0); m = [("T1", "H1"), ("T2", "H2"), ("D1", "D3"), ("D2", "D4")]
    for i, pr in enumerate(m): p.tether(t + 1.0, *pr, 236 if i in (0, 3) else 240, until - t - 1.0)
    # (light with light, dark with dark: twenty yalms or more; one of each: seven at most)
    p.go(until - 0.6, {"T1": (-11, -7), "H1": (11, 7), "D2": (-11, 7), "D4": (11, -7), "T2": (0, -14), "H2": (1.5, -14), "D1": (0, 14), "D3": (1.5, 14)}, until + 0.2, exact=True)
    for i, pr in enumerate(m): p.E(until - 0.1, "must", n="far" if i in (0, 3) else "near", hits=[pr[0]], on=pr[1], s=20.0 if i in (0, 3) else 7.0, text="their tether was not right", v=True)


def pull(p):
    eunomia(p, 16.0); dike(p, 26.1); p.mark(33, "Jury Overruling"); jury(p, 42.3, 48.3); p.mark(52, "Upheld Overruling"); upheld(p, 61.9, 67.3); p.move(70.3, BOSS, 0, 0); p.mark(72, "Divisive Overruling"); divisive(p, 79.9, 85.3); styx(p, 93.7, 5)
    p.mark(103, "Arcane Revelation"); p.move(105.2, BOSS, 0, 0); p.say_cast(113.3, p.one([33293, 33294]), 5.0); dismissal(p, 120.9, 126.7, 123.4); p.mark(143, "Shadowed Messengers"); p.move(145.5, BOSS, 0, 0); p.say_cast(152.6, 33305, 4.0); messengers(p, 165.9, 170.2, 176.6); ruling(p, 180.6)
    p.mark(185, "Jury Overruling 2"); jury(p, 191.0, 197.0); styx(p, 203.3, 6); p.mark(216, "Lightstream"); p.move(217.0, BOSS, 0, 0); stream(p, 220.9, 233.2); divisive(p, 241.6, 247.0); eunomia(p, 256.8); upheld(p, 271.4, 276.8); p.move(286.6, BOSS, 0, 0)
    p.mark(288, "Dark and Light"); ties(p, 293.9, 352.0); p.say_cast(307.0, p.one([33295, 33296]), 5.0); s = [at(a, 14.0) for a in p.mix(INTER)[:2]]
    for i, q in enumerate(s): e = p.enemy(308.5, f"US{i}", 0x3EF7, "", *q, until=317.5); p.aoe(316.7, 33301, circle(15), *q, s=5.5, name="Unlucky Lot", base=320, by=e)
    p.camp(316.6, [(ALL, clear([(circle(15), *q, 0) for q in s], (0, 0), 18.0))]); jury(p, 323.9, 329.9); divisive(p, 341.5, 346.9); p.raid(353.2, 33282, 4.0, 330, "Emissary's Will"); styx(p, 361.4, 7); dike(p, 380.2)
    p.mark(393, "Dark Current"); p.move(395.4, BOSS, 0, 0); current(p, 402.5, 410.6, 412.8); p.mark(420, "Jury Overruling 3"); jury(p, 426.6, 432.6); upheld(p, 446.2, 451.6); p.move(456.4, BOSS, 0, 0); divisive(p, 466.2, 471.6); eunomia(p, 483.9)
    p.mark(500, "Letter of the Law"); p.move(503.1, BOSS, 0, 0); p.say_cast(510.2, 34770, 4.0); p.say_cast(517.3, p.one([33297, 33298]), 5.0); f = p.one(CARD); hz = arche(p, 527.0, True, lines_=[(-10, f), (0, f + 90)]); p.aoe(527.0, 33301, circle(15), *turn((14, 14), f), s=5.5, name="Unlucky Lot", base=320); p.say_cast(526.4, 33318, 3.0)
    p.camp(526.9, [(ALL, clear([h[1:] for h in hz] + [(circle(15), *turn((14, 14), f), 0)], (0, -10), 18.0))]); ruling(p, 530.7)
    for i, pr in enumerate(PR): q = at((315, 45, 225, 135)[i], 11.5); p.tower(539.6, 33319, *q, 4.0, pr, s=8.0, name="Explosion", base=150); p.camp(539.5, [(pr, q)])
    dismissal(p, 548.6, 554.4); styx(p, 561.6, 8); p.mark(576, "Lightstream 2"); p.move(577.0, BOSS, 0, 0); stream(p, 580.4, 592.6); divisive(p, 600.4, 605.8); dike(p, 619.5); jury(p, 638.7, 644.7); eunomia(p, 655.8)
    p.mark(662, "Ultimate Verdict (enrage)"); p.enrage(672.5, 33324, 10.0)
