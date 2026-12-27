"""Asphodelos: The Third Circle (Savage). Phoinix. The adds are pulled, then he comes back."""
from lib import *

FIGHT = Fight("p3s", "P3S - Phoinix", 1007, 0x353F, "Phoinix", 670.0, auto=870, start=(0, 0))
FIGHT.takes, FIGHT.bane = {26342: 2762}, {26350: [2762]}      # each cone takes one of Death's Toll; any left is death


def exalt(p, t): p.raid(t, 26374, 5.0, 350, "Scorched Exaltation")


def heat(p, t):
    p.cast(t, 26368, 5.0); [p.tether(t - 4.5, BOSS, s, 89, 5.2) for s in TANKS]
    p.spread(t + 0.5, 26369, TANKS, 6.0, name="Heat of Condemnation", base=900); p.go(t + 0.4, {"T1": at(270, 14.0), "T2": at(90, 14.0)}); p.camp(t + 0.4, [(HEALS + DPS, (0, 5))])


def plume(p, t, single, aids=(26302, 26303, 26304, 26305), after=(0, 6)):
    """One big one, or eight in pairs round the room and one in the middle to finish."""
    one, onehit, many, manyhit = aids
    if single:
        q = (0, 0) if p.coin() else at(p.one(INTER), 10.0); p.cast(t, one, 5.0)
        p.aoe(t + 6.1, onehit, circle(15), *q, s=6.0, name="Experimental Fireplume", base=330); a = deg(*q) + 180 if q != (0, 0) else 0; p.camp(t + 6.0, [(ALL, at(a, 17.0 if q == (0, 0) else 12.0))]); return
    d = p.one([0, 45, 90, 135]); way = p.one([1]); p.cast(t, many, 5.0)
    for i in range(4):
        for h in (0, 180): p.aoe(t + 2.1 + 1.0 * i, manyhit, circle(10), *at(d - 45 * i * way + h, 15.0), s=5.0, name="Experimental Fireplume", base=300)
    p.aoe(t + 6.1, manyhit, circle(10), 0, 0, s=5.0, name="Experimental Fireplume", base=300)
    hz = [(t + 2.1 + 1.0 * i, circle(10), *at(d - 45 * i + h, 15.0), 0) for i in range(4) for h in (0, 180)] + [(t + 6.1, circle(10), 0, 0, 0)]
    follow(p, route(p, hz, (0.0, 0.0), t - 2.0, size=18.5, step=1.5, grow=0.6) or [])


def wing(p, t, f=None, camp=True):
    f = p.one([0, 90, 180, 270]) if f is None else f; right = p.coin(); p.move(t - 6.5, BOSS, 0, 0, f); s = f + (90 if right else -90)
    p.cast(t, 26370 if right else 26371, 5.0, f=f); p.aoe(t, 26370 if right else 26371, cone(60, 180), 0, 0, s, name="Right Cinderwing" if right else "Left Cinderwing", base=330)
    if camp: p.camp(t, [(ALL, at(s + 180, 5.0))])
    return s


def breeze(p, t):
    p.cast(t - 3.0, 26372, 3.0)
    for s in ALL: k = f"SB{int(t)}{s}"; p.drop(t - 3.0, k, s); p.aoe(t, 26373, circle(6), s=2.9, name="Searing Breeze", mark=k, base=140)


def brand(p, cast, t, quarter=True):
    """The floor burns out from a cross; what is left is the corners between."""
    # Only the going off (00080004) has been seen; that it comes on the way most do is a guess.
    p.map(cast + 1.0, 0, 0x00020001); p.map(t + 0.5, 0, 0x00080004)
    p.say_cast(cast, 26318, 3.0); p.aoe(t, 28035, cross(40, 10), 0, 0, 0, s=t - cast - 0.2, name="Devouring Brand", base=300)


def trail(p, t, d):
    """He crosses the room: down the middle, then everyone apart; or down both sides, then in pairs."""
    mid = p.coin(); x, z = at(d, 19.0); p.move(t - 8.0, BOSS, x, z, d + 180); p.cast(t, 26363 if mid else 26364, 6.0, f=d + 180)
    lanes = [0] if mid else [-12.5, 12.5]
    for l in lanes: q = turn((l, -20), d); p.aoe(t + 0.3, 26365, rect(40, 15), *q, d + 180, name="Trail of Condemnation", base=330)
    p.move(t + 0.2, BOSS, -x, -z, d + 180)
    if mid:
        spots = [turn(q, d) for q in ((-10, -15.5), (10, -15.5), (-12.5, -5), (12.5, -5), (-12.5, 5.5), (12.5, 5.5), (-10, 15.5), (10, 15.5))]
        p.spread(t + 1.6, 26366, ALL, 6.0, name="Flare of Condemnation"); p.go(t + 0.2, dict(zip(ALL, spots)), t + 1.8)
    else:
        for pr, q in zip(PAIRS, ((0, -17), (0, -5.6), (0, 5.6), (0, 17))): p.stack(t + 1.6, 26367, pr[0], pr, 5.0, name="Sparks of Condemnation"); p.camp(t + 0.2, [(pr, turn(q, d))], t + 1.8)


def glory(p, t, second, single):
    """A plume, and what comes after shows only halfway through it."""
    plume(p, t, single, (26310, 26311, 26314, 26315)); stack = p.coin(); p.show(t + 3.0, 26316 if stack else 26312)
    if stack:
        for g, q in zip((G1, G2), ((-9, 3), (9, 3))): p.stack(second, 26317, g[1], g, 8.0, name="Gloryplume"); p.camp(second, [(g, q)])
    else: p.spread(second, 26313, ALL, 6.0, name="Gloryplume"); p.clock(second, 16.5)


def pull(p):
    r = p.r
    exalt(p, 13.7); heat(p, 22.8); p.move(29.0, BOSS, 0, 0); p.mark(28, "Experimental Fireplume"); plume(p, 34.0, p.coin()); wing(p, 44.6)
    p.mark(52, "Darkened Fire"); p.move(52.0, BOSS, 0, 0); p.say_cast(58.8, 26297, 6.0); off = p.one([0, 45])
    fires = [at(off + 90 * i, 8.5) for i in range(4)]
    for i, q in enumerate(fires): p.enemy(59.8, f"DF{i}", 0x3545, "Darkened Fire", *q, until=78.5)
    p.say_cast(67.0, 26300, 5.0); order = p.mix(ALL)
    for i, s in enumerate(order): p.icon(63.0, s, 268 + i)
    # One at a time, in the order of the numbers, each onto a fire that needs it.
    for i, s in enumerate(order):
        t = 69.0 + 1.24 * i; q = fires[i % 4]; a = off + 90 * (i % 4); p.spread(t, 26301, [s], 7.0, name="Brightened Fire", base=150); p.go(t, {s: at(a, 12.5)}, t + 0.2)
        if i < 7: p.go(68.8, {s: at(off + 45 + 90 * (i % 4), 17.0)}, 69.0) if i else None
        if i < 7: p.go(t + 1.6, {s: at(off + 45 + 90 * (i % 4), 17.5)}, 78.4)
    for i in range(4): p.E(78.45, "must", n="struck", a=f"0.0:DF{i}", id=26301, par=2, text="a Darkened Fire was not put out")
    heat(p, 96.5); exalt(p, 104.7)
    p.mark(110, "Devouring Brand"); p.move(110.0, BOSS, 0, 0); brand(p, 114.9, 131.9); single = p.coin()
    p.cast(122.0, 26302 if single else 26304, 5.0)
    if single: p.aoe(128.2, 26303, circle(15), 0, 0, s=6.0, name="Experimental Fireplume", base=330); p.camp(128.1, [(ALL, at(p.one(INTER), 17.0))])
    else: plume(p, 122.0, False)
    c = p.one(INTER); breeze(p, 135.2); p.camp(131.8, [(ALL, at(c, 13.0))]); p.camp(134.8, [(ALL, at(c + 90, 12.0))])
    wing(p, 140.4); heat(p, 149.5); p.mark(154, "Trail of Condemnation"); plume(p, 157.6, p.coin()); p.target(162.2, False); trail(p, 172.0, p.one(CARD))
    p.raid(181.0, 26322, 0, 160, "Blazing Rain")

    p.mark(180, "Sunbirds")
    for i in range(4): p.enemy(180.8, f"SM{i}", 0x3541, "Sunbird", *at(45 + 90 * i, 11.0), 225 + 90 * i, until=214.0, hp=600000, tg=True, add=True)
    for t in (189.0, 197.1, 205.2): p.raid(t, 26322, 0, 160, "Blazing Rain")
    A = 84.0                     # the birds that follow come when these are gone
    p.raid(300.0 - A, 26326, 0, 260, "Flames of Undeath")
    big = [at(45 + 90 * i, 15.0) for i in range(4)]
    for i, q in enumerate(big): p.enemy(301.1 - A, f"LG{i}", 0x3543, "Sunbird", *q, 225 + 90 * i, until=345.0 - A, hp=900000, tg=True, add=True)
    for t in (308.3, 316.4, 324.4, 332.5): p.raid(t - A, 26322, 0, 150, "Blazing Rain")
    # Each bird runs down whoever it is tied to, and the one tied to them.
    m = p.mix(PAIRS)
    for i, (a, b) in enumerate(m):
        w = 317.5 - A; p.tether(w - 11.0, f"0.0:LG{i}", a, 57, 11.0); p.tether(w - 11.0, a, b, 57, 11.0); p.cast(w - 0.3, 26336, 5.0, by=f"0.0:LG{i}")
        for n, (s, q) in enumerate(((a, at(45 + 90 * i + 78, 17.5)), (b, at(45 + 90 * i + 60, 5.0)))): p.spread(w + 2.3 * n, 26337, [s], 3.0, name="Fireglide Sweep", base=230); p.go(w + 2.3 * n, {s: q}, w + 2.3 * n + 0.3)
    B = 230.0
    p.raid(500.0 - B, 26326, 0, 260, "Flames of Undeath"); p.move(268.0, BOSS, 0, 0); p.target(502.0 - B, True); p.raid(521.2 - B, 26340, 10.0, 380, "Dead Rebirth")
    p.mark(300, "Fledgling Flight"); heat(p, 536.4 - B); p.move(312.0, BOSS, 0, 0); p.say_cast(547.6 - B, 26282, 3.0)

    def flight(t0, t, toll=False):
        """A bird over each, set down where they stand, looking the way their mark points."""
        order = p.mix(ALL); marks = [296, 298, 297, 299] * 2          # east, south, west, north
        way = {296: 90, 298: 180, 297: 270, 299: 0}; seats = []
        for s, k in zip(order, marks): p.icon(t0, s, k); seats.append((s, way[k]))
        # Each looks out over the edge from the side its mark names, so the middle is left alone.
        for i, (s, d) in enumerate(seats):
            q = turn((5.0 if i < 4 else -5.0, -15.0), d); b = p.enemy(t0 + 8.0, f"EY{int(t)}{i}", 0x3540, "Sparkfledged", *q, d, until=t + 1.0); p.cast(t, 26342, 6.0, by=b, f=d)
            p.aoe(t, 26342, cone(60, 90), *q, d, name="Ashen Eye", base=300, by=b); p.go(t0 + 7.9, {s: q}, t0 + 8.2)
        p.camp(t - 0.1, [(ALL, (0, 2))])
    flight(550.5 - B, 561.9 - B); p.mark(338, "Experimental Gloryplume"); p.move(338.0, BOSS, 0, 0); glory(p, 574.9 - B, 588.1 - B, False)

    p.mark(370, "Fountain of Fire"); p.move(372.0, BOSS, 0, 0); p.say_cast(606.1 - B, 26343, 4.0); p.say_cast(614.2 - B, 26346, 5.0)
    c0 = p.one(INTER)
    for n, t in enumerate((616.1, 621.1, 626.1, 631.1)):
        w = t - B; q = at(c0 + 90 * n, 13.0); h = HEALS[n % 2]; f = p.enemy(w - 5.5, f"FF{n}", 0x3546, "Fountain of Fire", *q, until=w + 0.5); p.tower(w, 26345, *q, 3.0, [h], name="Fountain of Death", base=170); p.go(w, {h: q})
    for n, t in enumerate((614.3, 619.4, 624.4)):
        w = t - B; two = [(DPS[(n) % 4]), DPS[(n + 2) % 4]]
        for i, s in enumerate(two):
            d = c0 + 45 + 90 * n + 180 * i; b = p.enemy(w - 6.0, f"SS{n}{i}", 0x3544, "Sunshadow", *at(d + 150, 19.0), d + 330, until=w + 1.0); p.tether(w - 5.5, b, s, 84, 5.8); p.spread(w, 26348, [s], 3.0, name="Fireglide", base=230); p.go(w, {s: at(d, 17.5)})
        # The two who are free take the middle with the tanks.
        p.camp(w, [([s for s in DPS if s not in two] + TANKS, (0, 3))])
    exalt(p, 637.4 - B); exalt(p, 644.5 - B); heat(p, 655.6 - B)

    p.mark(436, "Firestorms of Asphodelos"); p.move(434.0, BOSS, 0, 0); p.raid(670.3 - B, 26352, 5.0, 380, "Firestorms of Asphodelos")
    for t in (681.7, 687.8, 696.9, 708.9, 721.0, 728.1, 736.2): p.raid(t - B, 26322, 0, 90, "Blazing Rain")

    def flames(t):
        """Three pairs of cones; into where the first were once they have gone."""
        a = p.r.randrange(0, 180, 15); p.say_cast(t - 8.0, 26353, 3.0); hz = []
        for n in range(3):
            for h in (0, 180): p.aoe(t + n, 26354 + n, cone(50, 60), 0, 0, a + 60 * n + h, s=5.0 + n, name="Flames of Asphodelos", base=300); hz.append((t + n, cone(50, 60), 0, 0, a + 60 * n + h))
        p.camp(t + 0.9, [(G1, at(a + 134, 8.0)), (G2, at(a + 314, 8.0))], t + 1.05); p.camp(t + 1.9, [(G1, at(a + 170, 8.0)), (G2, at(a + 350, 8.0))], t + 2.4)
        return a
    k1 = p.coin(); a = flames(684.5 - B); p.cast(683.7 - B, 26306 if k1 else 26308, 5.0)
    def plume2(t, stack):
        if stack: [(p.stack(t, 26307, pr[0], pr, 5.0, name="Ashplume"), p.camp(t, [(pr, at(90 * i + 45, 10.0))])) for i, pr in enumerate(PAIRS)]
        else: p.spread(t, 26309, ALL, 6.0, name="Ashplume"); p.clock(t, 16.5)
    plume2(689.8 - B, k1); flames(702.7 - B)
    p.mark(476, "Storms of Asphodelos"); t = 713.0 - B; p.cast(t - 0.1, 26357, 8.0); tw = [at(0, 12.5), at(120, 12.5), at(240, 12.5)]
    for i, q in enumerate(tw): b = p.enemy(t - 7.0, f"TW{i}", 0x3547, "Darkblaze Twister", *q, until=t + 28.5); p.tether(t - 6.0, b, ["T1", "T2", "D1"][i], 84, 6.0)
    p.spread(t + 0.1, 26359, HEALS + ["D3", "D4", "D2"], 6.0, name="Beacons of Asphodelos"); p.go(t, dict(zip(["H1", "H2", "D3", "D4", "D2"], (at(60, 12), at(180, 7), at(300, 12), at(180, 18.5), at(0, 3)))))
    for s, q, d in zip(("T1", "T2", "D1"), tw, (0, 120, 240)): p.F.info(26358, "Winds of Asphodelos", 230, cone(50, 60), AimFirst=True); p.E(t, "act", a=p.helper(t - 0.3, t + 0.1, *q), id=26358, x=0, z=0, f=float(d), on=s, hits=[s]); p.go(t, {s: at(d, 17.5)})
    p.mark(488, "Darkblaze Twister"); p.cast(719.0 - B, 26360, 4.0); dark = p.r.randrange(3); d = 120 * dark
    p.tether(724.0 - B, f"0.0:TW{dark}", BOSS, 168, 14.0); breeze(p, 729.1 - B); k2 = p.coin(); p.cast(735.2 - B, 26306 if k2 else 26308, 5.0)
    # Off the dark one, into the ring between a burning one's middle and its edge.
    x, z = tw[dark]; w = 738.0 - B; p.cast(w, 26361, 15.0, by=f"0.0:TW{dark}")
    goals = []
    for i, g in zip([i for i in range(3) if i != dark], (G1, G2)):
        bx, bz = tw[i]; l = math.hypot(bx - x, bz - z); u = ((bx - x) / l, (bz - z) / l); p.cast(740.0 - B, 26362, 15.0, by=f"0.0:TW{i}")
        e = l - 6.1 - 13.0; p.go(w, {s: (x + u[0] * (e + 0.05 * n), z + u[1] * (e + 0.05 * n)) for n, s in enumerate(g)}, w + 0.3, exact=True); p.aoe(740.0 - B, 26362, donut(7, 20), bx, bz, name="Burning Twister", base=330); o_ = tw[next(j for j in range(3) if j not in (i, dark))]; l2 = math.hypot(bx - o_[0], bz - o_[1]); p.camp(740.0 - B, [(g, (bx + (bx - o_[0]) / l2 * 4.6, bz + (bz - o_[1]) / l2 * 4.6))], exact=True)
    p.push(w, 26361, 13.0, x, z, name="Dark Twister", base=120)
    plume2(743.6 - B, k2); exalt(p, 749.3 - B)

    p.mark(528, "Death's Toll"); p.move(528.0, BOSS, 0, 0); p.say_cast(762.5 - B, 26349, 5.0)
    m = p.mix(ALL); tolls = {**{s: 1 for s in m[:4]}, **{s: 2 for s in m[4:6]}, **{s: 4 for s in m[6:]}}
    for s, k in tolls.items(): p.status(763.5 - B, s, 2762, 33.0, par=k)
    order = p.mix(ALL); t = 783.0 - B
    # The birds are set down looking across the middle, so that the ones with four to lose can lose them.
    for i, s in enumerate(order):
        d = 90 * (i % 4); p.icon(771.5 - B, s, (299, 296, 298, 297)[i % 4]); q = at(d + (-20 if i < 4 else 20), 17.0); p.go(779.4 - B, {s: q}, 779.7 - B)
    p.F.info(26342, "Ashen Eye", 120, cone(60, 90))
    for n in range(4):
        d = 90 * n; q = at(d, 17.0); b = p.enemy(779.5 - B, f"TO{n}", 0x3540, "Sparkfledged", *q, d + 180, until=t + n + 0.5); p.cast(t + n * 1.0, 26342, 3.0, by=b, f=d + 180)
        hit = [s for s, k in tolls.items() if k == 4 or k == 1 and m.index(s) == n or k == 2 and n % 2 == m.index(s) - 4]
        p.aoe(t + n * 1.0, 26342, cone(60, 90), *q, d + 180, name="Ashen Eye", base=110, hits=hit, dd=False)
    p.camp(t - 0.1, [(m[6:], (0, 0))], t + 3.2)
    for n in range(4): p.go(t - 0.1, {m[n]: at(90 * n, 9.0)}, t + 3.2)
    for i in range(2): p.go(t - 0.1, {m[4 + i]: at(90 * i, 4.5)}, t + 3.2)
    p.raid(794.9 - B, 26350, 8.0, 380, "Life's Agonies"); p.mark(570, "Experimental Gloryplume 2"); p.move(570.0, BOSS, 0, 0); glory(p, 807.2 - B, 816.6 - B, True); p.target(817.3 - B, False)
    trail(p, 827.1 - B, p.one(CARD)); p.target(831.8 - B, True); p.move(600.0, BOSS, 0, 0)
    p.mark(606, "Devouring Brand 2"); brand(p, 839.9 - B, 856.9 - B); p.cast(847.0 - B, 26302, 5.0); p.aoe(853.1 - B, 26303, circle(15), 0, 0, s=6.0, name="Experimental Fireplume", base=330)
    c = p.one(INTER); p.camp(853.0 - B, [(ALL, at(c, 17.0))]); p.camp(856.8 - B, [(ALL, at(c, 13.0))]); breeze(p, 860.2 - B); p.camp(859.8 - B, [(ALL, at(c + 90, 12.0))]); wing(p, 865.4 - B); exalt(p, 876.5 - B); exalt(p, 883.6 - B)
    p.mark(656, "Final Exaltation (enrage)"); p.enrage(895.8 - B, 27691, 10.0)
