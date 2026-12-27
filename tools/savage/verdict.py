"""The Final Verdict. An original fight, not one of the game's: Themis, at the difficulty of an ultimate.

One law, taught by the savage: light is out and by fours, dark is in and by twos. Here it is asked for twice at once,
then four times from memory, then while being thrown about. Only her own actions, orbs and clones are used."""
from lib import *
from p11s import current, dismissal, messengers, ruling, styx, WIDE, NARROW

FIGHT = Fight("verdict", "The Final Verdict (Ultimate, original)", 1152, 0x3EF2, "Themis", 188.0, hp=52.0, auto=33332, auto_base=140, start=(0, 0))

LAW = FIGHT.law = 900      # shared by four or by six


def eunomia(p, t): p.raid(t, 33323, 5.0, 310, "Eunomia")


def cross_examination(p, t):
    """A line at each. Then where they stood goes off, and a clone cleaves the room with its own colour's second half;
    and the stacks after are by hers, not the clone's. The clone's line splits the clock in two halves of four."""
    hers, clones = p.coin(), p.coin(); f = p.one([0, 45, 90, 135]); r = 8.0 if hers else 6.8
    p.cast(t, 33254 if hers else 33255, 6.0); p.aimed(t + 0.2, 33256 if hers else 33257, rect(50, 8), ALL, 0, 0, name="Jury Overruling", base=170, copies=(0x3EF4, "Themis")); p.clock(t + 0.1, r, until=t + 0.35)
    e = p.enemy(t - 6.5, "CX", 0x3EF3, "Illusory Themis", *at(f, 21.0), f + 180, until=t + 7.4); p.cast(t + 3.1, 33306 if clones else 33307, 8.7, by=e, f=f + 180)
    echo, cut, half = circle(5) if hers else donut(2, 9), t + 3.6, t + 6.4
    for s in ALL: k = f"CX{s}"; p.drop(t + 0.3, k, s); p.aoe(cut, 33258 if hers else 33259, echo, s=3.1, name="Illusory Glare" if hers else "Illusory Gloom", mark=k, base=230)
    p.aoe(cut, 33308, NARROW, 0, 0, f, s=9.0, name="Divisive Ruling", base=330)
    after = [(WIDE, 0, 0, f)] if clones else [(NARROW, *turn((x, 0), f), f) for x in (16, -16)]
    for h in after: p.aoe(half, 33309 if clones else 33310, *h, s=9.8, name="Divine Ruination" if clones else "Ripples of Gloom", base=330)
    first = [(echo, *at(CLOCK[s], r), 0) for s in ALL] + [(NARROW, 0, 0, f)]
    sides = {1: [], -1: []}
    for s in ALL:
        off = (CLOCK[s] - f) % 360; side = 1 if off < 180 else -1; sides[side].append((off, s))
        off = max(40, min(140, off)) if side > 0 else max(220, min(320, off)); p.go(cut - 0.1, {s: clear(first, at(f + off, 16.8), 18.6, grow=0.6, step=0.75)}, cut + 0.1)
    for side, who in sides.items():
        who = [s for _, s in sorted(who, reverse=side < 0)]; x = side * (16.0 if clones else 4.8)
        if hers:
            q = turn((x, 0), f); p.stack(t + 9.0, 33276, next(s for s in who if s in HEALS), who, 6.0, name="Inevitable Law", base=LAW); p.camp(half - 0.1, [(who, q)], t + 9.2)
        else:
            for i, z in enumerate((-6, 6)): pr = who[2 * i:2 * i + 2]; q = turn((x, z), f); p.stack(t + 9.0, 33277, next(s for s in pr if s in DPS), pr, 3.0, name="Inevitable Sentence"); p.camp(half - 0.1, [(pr, q)], t + 9.2, exact=True)


def dike(p, t, north=True):
    """Both tanks, twice over."""
    p.cast(t, 33325, 7.0); p.icon(t - 7.0, TANKS, 475)
    for w, a, b in ((t, 33327, 33328), (t + 3.1, 33330, 33329)): p.buster(w, a, 0, 500, "Dike", on="T1", icon=None); p.buster(w, b, 0, 500, "Dike", on="T2", icon=None)
    if north: p.go(t, {"T1": (-4, -7), "T2": (4, -7)}, t + 3.3)


def contempt(p, t):
    """Both tanks hit twice over while mirrors rake the room in two waves."""
    lanes = [(-10, 0), (0, 0), (10, 0), (-10, 90), (0, 90), (10, 90)]
    for _ in range(300):
        waves = [p.mix(lanes)[:4], p.mix(lanes)[:4]]; hz = [(t + 0.6 + 3.0 * n, rect(50, 10), *turn((x, -22), f), f + 180) for n, w in enumerate(waves) for x, f in w]
        # The tanks take theirs on the north side, everyone else on the south.
        path = route(p, hz, (0.0, 8.0), t - 3.0, step=1.0, grow=0.9, near=(0.0, 8.0), bad=lambda _, x, z: z < 1)
        north = route(p, hz, (0.0, -8.0), t - 3.0, step=1.0, grow=0.9, near=(0.0, -8.0), bad=lambda _, x, z: z > -4)
        if path and north and math.dist(path[0][1:], path[1][1:]) > 4: break
    dike(p, t, False)
    for i, h in enumerate(hz): lit = i < 4; e = p.enemy(h[0] - 6.5, f"MR{i}", 0x3EF5 if lit else 0x3EF6, "", h[2], h[3], h[4], until=h[0] + 0.8); p.aoe(h[0], 33299 if lit else 33300, *h[1:], s=5.5 if lit else 4.0, name="Arche", base=300, by=e)
    follow(p, path or [], HEALS + DPS); follow(p, north or [], TANKS)


BEAT = 4.6
def order_of_the_court(p, t):
    """Four orbs come up one after another round the room, and are spent in that order. Each takes its own side of the
    room, and its colour says in or out. The pair whose number it is draws a line each; the other six share."""
    p.say_cast(t - 9.5, 34770, 4.0); start, way = p.one(CARD), p.one([1, -1]); hues = p.mix(p.one([[1, 0, 1, 0], [1, 1, 0, 0], [1, 0, 0, 1], [1, 1, 1, 0], [1, 0, 0, 0]]))
    prs = list(zip(p.mix(SUP), p.mix(DPS)))
    for n, (light, pr) in enumerate(zip(hues, prs)):
        w = t + BEAT * n; d = start + 90 * way * n; q = at(d, 18.0); o = p.enemy(t - 9.0 + 1.25 * n, f"OC{n}", 0x3EF7 if light else 0x3EF8, "", *q, d + 180, until=w + 1.0)
        # As it comes up it shows once what it will do: its own blast, and in or out.
        up = t - 9.0 + 1.25 * n; core = p.helper(up + 0.3, up + 1.3, 0, 0)
        for who, tell in ((o, 33301 if light else 33302), (core, 33270 if light else 33271)): p.E(up + 0.3, "cast", a=who, id=tell, s=0.9, f=0.0, tell=1)
        p.icon(t - 8.8, pr, 336 + n); p.status(t - 8.5, pr, (3004, 3005, 3006, 3451)[n], w - t + 8.5)
        p.aoe(w, 33301 if light else 33302, circle(15), *q, s=2.6, name="Unlucky Lot", base=330, by=o)
        p.aoe(w, 33270 if light else 33271, circle(13) if light else donut(8, 50), 0, 0, s=2.6, name="Lightburst" if light else "Dark Perimeter", base=330)
        rest = [s for s in ALL if s not in pr]; on = p.one([s for s in rest if s in HEALS]); back = d + 180; r, wide = (15.6, 50) if light else (6.4, 72)
        p.aimed(w + 0.1, 33256 if light else 33257, rect(50, 8), pr, 0, 0, name="Jury Overruling", base=170, copies=(0x3EF4, "Themis"))
        p.stack(w + 0.1, 33276, on, rest, 6.0, name="Inevitable Law", base=LAW)
        if not n: p.camp(w - 1.6, [(rest, at(back, 7.0)), (pr[:1], at(back + wide, 7.0)), (pr[1:], at(back - wide, 7.0))])
        p.camp(w - 0.1, [(rest, at(back, r))], w + 0.25, exact=True); p.go(w - 0.1, {pr[0]: at(back + wide, r), pr[1]: at(back - wide, r)}, w + 0.25, exact=True)


def pull(p):
    eunomia(p, 12.0); p.mark(13, "Cross-Examination"); cross_examination(p, 20.0)
    p.mark(29, "Contempt"); contempt(p, 37.0)
    p.mark(43, "Order of the Court"); p.move(44.0, BOSS, 0, 0); order_of_the_court(p, 57.0); eunomia(p, 78.0)
    p.mark(80, "Split Decision"); ruling(p, 92.0); dismissal(p, 100.5, 106.3, 103.0)
    p.mark(108, "Dark Current"); p.move(108.5, BOSS, 0, 0); current(p, 113.0, 121.0, 123.2); p.say_cast(130.5, 33318, 3.0)
    for i, pr in enumerate((("T1", "D4"), ("H2", "D3"), ("T2", "D2"), ("H1", "D1"))): q = at(337.5 + 90 * i, 11.5); p.tower(135.0, 33319, *q, 4.0, pr, s=6.0, name="Explosion", base=160); p.camp(134.9, [(pr, q)])
    p.mark(136, "Last Witnesses"); dike(p, 143.5); messengers(p, 152.0, 156.3, 162.2)
    p.mark(164, "Closing Statement"); styx(p, 169.5, 6)
    p.mark(175, "Ultimate Verdict (enrage)"); p.enrage(186.0, 33324, 10.0)
