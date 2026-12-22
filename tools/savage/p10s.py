"""Anabaseios: The Tenth Circle (Savage). Pandaemonium.

The main platform is 26 by 30 with him at its north end; two narrow ones lie either side of it, reached over webs."""
from lib import *

HOME = {"T1": (-3, -10), "T2": (3, -10), "D1": (-5, -8), "D2": (5, -8), "H1": (-6, 3), "H2": (6, 3), "D3": (-9, 1), "D4": (9, 1)}
FIGHT = Fight("p10s", "P10S - Pandaemonium", 1150, 0x3F1D, "Pandaemonium", 644.0, radius=30.0, square=True, auto=33444, start=(0, -35), homes=HOME)
EIGHT = {"T1": (-10, -11), "T2": (10, -11), "D1": (-3.5, -4), "D2": (3.5, -4), "H1": (-10, 4), "H2": (10, 4), "D3": (-4, 11.5), "D4": (4, 11.5)}
FOURS = ((-9, -5), (9, -5), (-9, 9), (9, 9))


def ultima(p, t): p.raid(t, 33445, 5.0, 380, "Ultima")
def grasp(p, t):
    p.cast(t, 33439, 5.0); p.icon(t - 5.0, "T1", 467); p.camp(t, [(TANKS, (0, -10)), (HEALS + DPS, (0, 3))], t + 6.0)
    for n in range(4): p.stack(t + 0.4 + 1.75 * n, 33440, "T1", TANKS, 4.0, name="Soul Grasp", base=620)


def floor(p):
    p.zone(0.05, "edge", "outrect", 0, 0, 29.0, 30.0, why="fell off the edge"); p.zone(0.05, "front", "rect", 0, -23.5, 12.5, 8.4, why="fell off the edge")
    for i, x in enumerate((-1, 1)): p.zone(0.05, f"gap{i}", "rect", x * 17.0, -16.0, 3.9, 16.0, why="fell between the platforms"); p.zone(0.05, f"back{i}", "rect", x * 21.6, 16.2, 8.5, 16.2, why="fell off the edge")
    p.zone(0.05, "south", "rect", 0, 24.0, 13.0, 8.9, why="fell off the edge")


def over(p, t, back):
    """Webs either side: out to the narrow platforms by t, home once it is over."""
    for i, x in enumerate((-1, 1)):
        p.unzone(t - 9.0, f"gap{i}"); p.map(t - 9.0, 3 if x < 0 else 2, 0x00020001); p.zone(t - 9.0, f"gapn{i}", "rect", x * 17.0, -21.0, 3.9, 11.0, d=back + 5.0 - t + 9.0, why="fell between the platforms"); p.zone(t - 9.0, f"gaps{i}", "rect", x * 17.0, -2.5, 3.9, 2.5, d=back + 5.0 - t + 9.0, why="fell between the platforms")
        p.zone(back + 5.0, f"gap{i}", "rect", x * 17.0, -16.0, 3.9, 16.0, why="fell between the platforms"); p.map(back + 5.0, 3 if x < 0 else 2, 0x00080004)
    for g, x in ((G1, -1), (G2, 1)):
        p.go(t - 4.2, {s: (x * (10.5 - 0.5 * i), -7.5) for i, s in enumerate(g)}, t - 4.0, exact=True); p.go(t - 1.6, {s: (x * (25.0 - 0.6 * i), -7.5) for i, s in enumerate(g)}, exact=True)
        p.go(back + 1.0, {s: (x * (23.5 - 0.5 * i), -7.5) for i, s in enumerate(g)}, back + 1.2, exact=True); p.go(back + 4.0, {s: (x * (10.0 - 0.5 * i), -7.5) for i, s in enumerate(g)}, exact=True)


def holy(p, t, tight=None):
    """All of it but the very back; or all of it but a ring's worth round the middle."""
    near = p.coin(); p.cast(t, 33447 if near else 33446, 4.0); p.aoe(t, 33447 if near else 33446, donut(12, 40) if near else circle(36), 0, 0 if near else -35, name="Circles of Pandaemonium" if near else "Pandaemon's Holy", base=350); return near


def bonds(p, cast, t, spots=EIGHT, fours=FOURS, two=None):
    """Two debuffs each way round: apart, then in pairs or fours; or together first. Which goes first is on the timer."""
    p.cast(cast, 33441, 3.0); first = p.coin(); pairs = p.coin() if two is None else two; a, b = (t, t + 3.0) if first else (t + 3.0, t)
    p.status(cast + 0.7, ALL, 3550, a - cast - 0.7); lead = p.one([DPS, SUP]) if pairs else HEALS; p.status(cast + 0.7, lead, 3551 if pairs else 3696, b - cast - 0.7)
    p.spread(a, 33442, ALL, 6.0, name="Daemoniac Bonds"); p.go(a, spots)
    if pairs: [(p.stack(b, 33443, pr[0], pr, 4.0, name="Duodaemoniac Bonds"), p.camp(b, [(pr, q)])) for pr, q in zip((("T1", "D1"), ("T2", "D2"), ("H1", "D3"), ("H2", "D4")), fours)]
    else: [(p.stack(b, 34734, g[1], g, 4.0, name="Tetradaemoniac Bonds"), p.camp(b, [(g, (sum(q[0] for q in (fours[i], fours[i + 2])) / 2, 0 if fours is FOURS else -9))])) for i, g in enumerate((G1, G2))]


def pillars(p, t, then):
    """Eight towers; each leaves something that goes off round where it stood."""
    p.cast(t - 1.3, 33408, 5.0); order = p.mix([0, 1] * 4)
    for (s, q), k in zip(EIGHT.items(), order):
        p.tower(t, 33410, *q, 2.0, [s], s=6.0, name="Bury", base=150); p.go(t, {s: q}); e = p.enemy(t, f"PI{int(t)}{s}", 0x3F1F if k else 0x3F1E, "Pandaemoniac Pillar", *q, until=t + 6.0)
        p.aoe(t + 4.3, 33415 if k else 33413, donut(3, 8) if k else circle(4), *q, s=3.5, name="Cannonspawn" if k else "Imprisonment", base=250)
    # A ring to stand inside of, if there is one with nothing else over it.
    hz = [(donut(3, 8) if k else circle(4), *q, 0) for q, k in zip(EIGHT.values(), order)]; q = clear(hz, (0, 0), 12.4, True, 0.5, 0.5); p.camp(t + 4.2, [(ALL, q)], exact=True)
    n = holy(p, then); hz = [(donut(12, 40), 0, 0, 0)] if n else [(circle(36), 0, -35, 0)]
    for x in p.mix([-8, 0, 8])[:2]: p.enemy(then - 4.0, f"PT{int(t)}{x}", 0x3F20, "Pandaemoniac Pillar", x, -15, 180, until=then + 0.8); p.aoe(then + 0.1, 34736, rect(50, 7), x, -15, 180, s=3.0, name="Peal of Damnation", base=300); hz.append((rect(50, 7), x, -15, 180))
    p.camp(then, [(ALL, clear(hz, (0, 3), 12.0, True, 0.7, 0.5))], exact=True)


def wings(p, cast, t, web):
    """Two tied to him, each a third of the platform; the rest share a web with the partner they are given."""
    p.say_cast(cast, 33431, 3.0); two = [p.one(["D3", "H1"]), p.one(["D4", "H2"])]; [p.tether(cast + 1.0, BOSS, s, 242, t - cast - 1.0) for s in two]; x0 = 12.0
    p.F.info(33432, "Dividing Wings", 230, cone(60, 70), AimFirst=True)
    for s, x in zip(two, (-1, 1)): h = p.enemy(cast + 1.0, f"DW{int(t)}{s}", 0x3F21, "", x * 4, -14.5, 180, until=t + 0.6); p.E(t, "act", a=p.helper(t - 0.3, t + 0.2, x * 4, -14.5), id=33432, x=0, z=0, f=float(90 * x % 360), on=s, hits=[s]); p.go(t, {s: (x * x0, -13.5)}, t + 0.2)
    p.show(web, 34595); rest = [s for s in ALL if s not in two]; tk = TANKS; hot = [s for s in rest if s not in tk]; g = [tk, hot]; p.icon(web + 0.5, [tk[0], hot[0]], 428)
    p.stack(t + 0.2, 33407, tk[0], tk, 6.0, name="Steel Web", base=1500); p.stack(t + 0.2, 33407, hot[0], hot, 6.0, name="Steel Web", base=1500); p.camp(t, [(tk, (-6, 11)), (hot, (6, 11))])


def meltdown(p, t):
    """A line for all but two, and a line each for those."""
    p.cast(t, 33437, 5.0); two = [p.one(["D3", "H1"]), p.one(["D4", "H2"])]; p.icon(t - 5, two, 23); rest = [s for s in ALL if s not in two]; p.stack(t + 0.2, 33438, "T1", rest, shape=rect(50, 6), name="Pandaemoniac Meltdown", base=1100, by=p.helper(t - 0.5, t + 0.3, 0, -16)); p.camp(t, [(rest, (0, -2))])
    p.aimed(t + 0.3, 34737, rect(50, 4), two, 0, -16, name="Pandaemoniac Meltdown", base=180); p.go(t, {two[0]: (-9.5, -5), two[1]: (9.5, -5)})


def steps(p, t):
    p.cast(t - 1.0, 33433, 6.0); p.camp(t - 0.2, [(HEALS + DPS, (0, 6))], t + 2.6)
    for i, s in enumerate(TANKS): x = -9 if i == 0 else 9; p.tower(t + 2.4 * i, 33434 + i, x, -8, 4.0, [s], s=7.1 + 2.4 * i, name="Wicked Step", base=900); p.go(t + 2.4 * i, {s: (x, -8)})


def tangle(p, cast, t):
    p.say_cast(cast, 34594, 3.0); two = p.mix(DPS)[:2] + p.mix(HEALS)[:2]; p.icon(cast + 1.0, two, 430)
    spots = [(-9.5, -2), (9.5, -2), (-9.5, 10), (9.5, 10)]
    for s, q in zip(two, spots): k = f"EW{int(t)}{s}"; p.drop(t - 3.05, k, s); p.go(t - 3.1, {s: q}); p.aoe(t, 33406, circle(5), s=3.0, name="Entangling Web", mark=k, base=180)
    p.camp(t - 0.2, [(ALL, (0, 3))])


def spit(p, t): p.say_cast(t - 10.0, 33404, 3.0); p.icon(t - 7.0, ALL, 427); p.spread(t, 33405, ALL, 6.8, name="Silkspit"); p.go(t, EIGHT)


def ray(p, t, passage):
    """Half of it, and then thin lines through where the spheres hang."""
    left = p.coin(); s = -1 if left else 1; p.cast(t, 33417 if left else 33419, 5.0); p.aoe(t + 0.2, 33418, rect(50, 26), 13 * s, -20, 180, s=5.2, name="Pandaemoniac Ray", base=350)
    zs = p.mix([-12, -8, -4, 0, 4, 8, 12])[:4]; [(p.enemy(t - 3.0, f"SP{int(t)}{i}", 0x3F22, "Arcane Sphere", -s * 14, z, 270, until=passage + 0.5), p.aoe(passage, 33420, line(40, 2), -s * 14, z, 90, s=1.0, name="Jade Passage", base=280)) for i, z in enumerate(zs)]
    q = clear([(line(40, 2), 0, z, 90) for z in zs] + [(rect(60, 28), 14 * s, -30, 180)], (-6 * s, 2), 12, True, 0.7, 0.5); p.camp(t, [(ALL, (-6 * s, 2))]); p.camp(passage - 0.1, [(ALL, q)], exact=True); return s


def touchdown(p, t):
    """He comes down on the middle of it: everyone has to be off it, over the webs."""
    p.cast(t, 33421, 8.0); p.aoe(t + 1.0, 33422, circle(20), 0, 0, s=9.0, name="Touchdown", base=500); over(p, t + 0.8, t + 7.0)


SIDE8 = {s: ((-1 if s in G1 else 1) * 25, -28 + 7.6 * (G1 if s in G1 else G2).index(s)) for s in ALL}
SIDE4 = ((-25, -11), (25, -11), (-25, -2), (25, -2))


def hell(p, t, kill=False):
    """Eight blows down the length of it, the tanks in front of them all, then a gust to the south edge."""
    p.cast(t, 33423, 5.0); p.camp(t + 0.9, [(["T1"], (0, -13.5)), (["T2"], (0, -12)), (HEALS + DPS, (0, -4))], t + 12.4)
    for n, d in enumerate((1.0, 3.0, 4.8, 6.5, 8.2, 9.8, 11.1, 12.3)): p.raid(t + d, (33424, 33425, 33426, 33427, 34489, 34490, 34491, 34492)[n], 0, 110 + 10 * n, "Harrowing Hell")
    if not kill: p.push(t + 16.2, 33428, 20.0, 0, 0, s=3.9, name="Harrowing Hell", base=250, facing=180); p.go(t + 16.1, {s: (0.8 * (i - 3.5), -12.5) for i, s in enumerate(ALL)}, t + 16.6)


def turrets(p, t, rounds):
    """The towers again, and then they turn: two at a time, each at someone, the line hard enough to throw whoever is in it."""
    p.cast(t - 1.3, 34735, 5.0); rows = [-12, -4, 4, 12]; seat = dict(zip(ALL, [(x, z) for z in rows for x in (-11, 11)]))
    for s, q in seat.items(): p.tower(t, 33410, *q, 2.0, [s], s=6.0, name="Bury", base=150); p.go(t, {s: q})
    names = list(seat); prs = p.mix([(0, 1), (2, 3), (4, 5), (6, 7)])
    for n, pr in enumerate(prs):
        for i in pr: e = p.enemy(t, f"TU{i}", 0x3F20, "Pandaemoniac Pillar", *seat[names[i]], 90 if i % 2 == 0 else 270, until=rounds[n] + 0.8); p.icon(t + 2.0, e, 336 + n)
    for n, (w, pr) in enumerate(zip(rounds, prs)):
        who = [ALL[(2 * n + k) % 8] for k in (0, 1)]
        for i, s in zip(pr, who): x, z = seat[names[i]]; p.F.info(33416, "Peal of Condemnation", 220, rect(50, 5), AimFirst=True); p.E(w, "act", a=f"0.0:TU{i}", id=33416, x=0, z=0, f=90.0 if x < 0 else 270.0, on=s, hits=[s]); p.go(w - 0.1, {s: (-x * 0.7, z + (2.8 if z < 0 else -2.8) * (0 if i % 2 == 0 else 2))}, w + 0.3)
        zz = seat[names[pr[0]]][1]; p.camp(w - 0.1, [([s for s in ALL if s not in who], (0, zz + (13 if zz < 0 else -13)))], w + 0.3)


def pull(p):
    floor(p); ultima(p, 14.1); grasp(p, 23.2); p.mark(31, "Dividing Wings"); wings(p, 34.7, 48.5, 40.8)
    n = holy(p, 58.7); p.camp(58.6, [(ALL, (0, 4 if n else 11))]); steps(p, 68.5); p.mark(75, "Entangling Web"); tangle(p, 78.6, 89.6)
    p.mark(92, "Pandaemoniac Pillars"); pillars(p, 97.3, 102.9); spit(p, 118.4); p.mark(121, "Daemoniac Bonds"); meltdown(p, 131.9); touchdown(p, 144.2); bonds(p, 122.8, 146.2, SIDE8, SIDE4)
    ultima(p, 159.8); grasp(p, 168.9); p.mark(182, "Pandaemoniac Turrets"); turrets(p, 195.4, (206.1, 210.7, 215.1, 219.7)); bonds(p, 185.0, 224.4); ray(p, 233.8, 237.6); ultima(p, 249.3); grasp(p, 258.4)
    p.mark(270, "Wicked Step"); steps(p, 278.6); tangle(p, 288.7, 299.6); spit(p, 308.9); p.mark(312, "Pandaemoniac Pillars 2"); pillars(p, 317.5, 323.1); s = ray(p, 330.6, 335.6)
    p.mark(336, "Touchdown"); touchdown(p, 356.8); meltdown(p, 375.3); grasp(p, 384.6); p.mark(402, "Pandaemoniac Web"); wings(p, 405.0, 418.0, 411.1); p.show(411.1, 34596); p.cast(422.0, 33446, 4.0); p.aoe(422.0, 33446, circle(36), 0, -35, name="Pandaemon's Holy", base=350); p.camp(421.9, [(ALL, (0, 11))]); tangle(p, 419.0, 431.0)
    p.mark(434, "Harrowing Hell"); hell(p, 437.8); bonds(p, 432.8, 459.3); ultima(p, 480.5); grasp(p, 490.6); p.mark(505, "Wicked Step 2"); steps(p, 514.0); tangle(p, 523.1, 534.1)
    p.mark(539, "Parted Plumes"); p.say_cast(543.8, 33429, 3.0); way = p.one([1, -1]); f0 = p.r.randrange(0, 20, 5)
    # Wedges from the middle that walk round it: in behind them.
    for n in range(8):
        t = 546.8 + 1.0 * n
        for h in (0, 180): p.aoe(t, 33430, cone(50, 20), 0, 0, f0 + way * 20 * n + h, s=4.0, name="Parted Plumes", base=280)
    p.camp(546.6, [(ALL, at(f0 - way * 22, 10.0))], 555.0)
    ray(p, 556.6, 559.7); n = holy(p, 563.8); p.camp(563.7, [(ALL, (0, 4 if n else 11))]); spit(p, 579.1); p.mark(583, "Pandaemoniac Pillars 3"); pillars(p, 587.7, 593.3); meltdown(p, 600.8)
    p.mark(619, "Harrowing Hell 2 (enrage)"); hell(p, 623.5, True); p.enrage(639.7, 33428, 3.9, after=33436)
