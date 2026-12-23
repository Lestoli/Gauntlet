"""Asphodelos: The Second Circle (Savage). Hippokampos.

Dry: four stands at (+-9.5, +-9.5), four across from their middles, and the walks between them."""
from lib import *

FIGHT = Fight("p2s", "P2S - Hippokampos", 1005, 0x359B, "Hippokampos", 630.0, square=True, auto=27978, start=(0, 0))
STAND = [(-9.5, -9.5), (9.5, -9.5), (-9.5, 9.5), (9.5, 9.5)]


def wet(x, z, by=0.6, gone=0):
    a, b = abs(x), abs(z)
    if gone and (x > 0) + 2 * (z > 0) + 1 == gone and a > 5.5 - by and b > 5.5 - by: return True
    if 5.5 + by <= a <= 13.5 - by and 5.5 + by <= b <= 13.5 - by: return False
    return not (7.5 + by <= a <= 11.5 - by and b < 5.5 + by or 7.5 + by <= b <= 11.5 - by and a < 5.5 + by)


def murky(p, t): p.raid(t, 26675, 5.0, 360, "Murky Depths")
def impact(p, t): p.tanks_shared(t, 26674, 5.0, 1900, "Doubled Impact")


def deluge(p, t, until):
    """The room floods; one of the four stands goes under with it."""
    p.raid(t, 26640, 5.0, 350, "Sewage Deluge"); gone = p.r.randrange(1, 5)
    p.map(t + 1.0, gone, 0x00200010); p.map(t + 5.5, 0, 0x00020001); p.map(t + 5.5, gone, 0x00020001)
    p.zone(t + 5.5, f"flood{int(t)}", "flood", 0, 0, 0.0, d=until - t - 5.5, kills=False, hurts=45, why="stood in the sewage", count=gone); p.map(until, 0, 0x00080004); p.map(until, gone, 0x00080004)
    return gone


def cataract(p, t, gone=0, near=(0, 6), who=ALL, f=None, bossf=None, extra=()):
    """The boss down a line, and a head from the wall over half the room; which half its wings say."""
    d = p.r.randrange(0, 360, 45); wing = p.coin(); line_ = p.one([a for a in (0, 45, 90, 135)])
    x, z = at(d, 0.0); side = d + (0 if wing else 180)          # the side that is hit
    p.move(t - 8.5, BOSS, 0, 0, line_); p.cast(t, 26648 if wing else 26647, 8.0, f=line_)
    h = p.enemy(t - 9.0, f"HD{int(t)}", 0x359C, "Hippokampos's head", x, z, d, until=t + 1.0)
    p.aoe(t, 26645 if wing else 26641, rect(50, 100), x, z, side, s=8.0, by=None, name="Winged Cataract" if wing else "Spoken Cataract", base=330)
    p.aoe(t, 26647 if not wing else 26648, line(50, 15), 0, 0, line_, name="Cataract", base=330)
    hz = [(rect(50, 100), 0, 0, side), (line(50, 15), 0, 0, line_), *extra]
    q = clear(hz, near, 13 if gone else 17, True, 0.8, 0.5, bad=(lambda x, z: wet(x, z, 0.5, gone)) if gone else None)
    if who: p.camp(t, [(who, q)], exact=True)
    return hz, q


def coherence(p, t, gone):
    """A flare on whoever holds the tether, then a line at the nearest, with everyone in it behind them."""
    a, b = [s for i, s in enumerate(STAND) if i + 1 != gone and 4 - i != gone]          # two stands across from each other
    p.move(t - 12.0, BOSS, 0, 0); p.cast(t, 26651, 12.0); p.tether(t - 11.0, BOSS, "T1", 84, 11.5)
    p.spread(t + 0.7, 26650, ["T1"], 15.0, name="Coherence", base=900); p.go(t + 0.6, {"T1": (a[0] * 1.25, a[1] * 1.25)}, t + 1.0)
    rest = [s for s in ALL if s != "T1"]; p.stack(t + 3.2, 26652, "T2", rest, shape=rect(50, 6), name="Coherence", base=1500, by=BOSS)
    p.go(t + 3.2, {s: (b[0] * k, b[1] * k) for s, k in zip(["T2", "D1", "D2", "D3", "D4", "H1", "H2"], (0.85, 0.95, 0.98, 1.02, 1.05, 1.1, 1.15))}, t + 3.5, exact=True)


def bubbles(p, t, gone=0, wave=None):
    if wave:
        # Thrown off whatever side he lands on, then two stacks.
        d = p.one(CARD); x, z = at(d, 12.0); p.move(wave - 4.0, BOSS, x, z, d + 180); p.push(wave, 26671, 13.0, x, z, s=7.5, name="Shockwave", base=170, by=None)
        p.go(wave, {s: (x + at(d + 180 + (-12 if s in G1 else 12), 4.0)[0], z + at(d + 180 + (-12 if s in G1 else 12), 4.0)[1]) for s in ALL}, wave + 0.3)
    p.say_cast(t - 14.6, 26666, 3.0)
    q = [s for i, s in enumerate(STAND) if i + 1 != gone] if gone else [at((d if wave else 0) + 90, 9.0), at((d if wave else 0) + 270, 9.0)]
    if wave and not gone: q = [at(d + 180 - 65, 8.5), at(d + 180 + 65, 8.5)]
    for g, s in zip((G1, G2), q[:2] if wave else (q[0], q[1])): p.stack(t, 26667, g[1], g, 6.0, name="Ominous Bubbling"); p.camp(t, [(g, s)])


def avarice(p, t, boom):
    """Two to keep away, one to be with."""
    p.say_cast(t, 26663, 4.0); out = [p.one(TANKS), p.one(DPS)]; h = p.one(HEALS); left = boom - t - 1.0
    p.status(t + 1.0, out, 2768, left); p.status(t + 1.0, h, 2769, left)
    return out, h


def avarice_end(p, t, out, h, q, near=0.0):
    p.spread(t, 26665, out, 10.0, name="Deadly Current", base=190); rest = [s for s in ALL if s not in out]; p.stack(t, 26664, h, rest, 6.0, name="Hard Water", base=1000)
    p.camp(t, [(rest, q)]); a = deg(*q) if math.hypot(*q) > 1 else 0; p.go(t, dict(zip(out, (at(a + 130, 17.0), at(a + 230, 17.0)))))


def flow(p, t, seats, where):
    """Arrows: whoever's points at them is thrown into them. Both have to be on the line, the right way round."""
    prs = [(seats[i], seats[i + 1]) for i in range(0, len(seats), 2)]
    for (a, b), (qa, qb, sa, sb) in zip(prs, where):
        for s, q, st in ((a, qa, sa), (b, qb, sb)):
            p.tower(t, 26658, *q, 3.0, [s], name="Great Typhoon", base=150); p.go(t, {s: q}, t + 0.3)
        p.show(t + 0.5, 26657)


N_, S_, W_, E_ = 2770, 2771, 2772, 2773
LINES = [((-9.5, -11), (-9.5, 11), S_, N_), ((9.5, -11), (9.5, 11), S_, N_), ((-11, -4), (11, -4), E_, W_), ((-11, 4), (11, 4), E_, W_)]


def eruption(p, t, seats, spots=None):
    p.say_cast(t - 4.0, 26672, 3.0)
    for n in range(3):
        for s in p.mix(seats)[:3]: k = f"SE{int(t)}{n}{s}"; p.drop(t + 1.8 * n - 3.0, k, s); p.aoe(t + 1.8 * n, 26673, circle(6), s=2.9, name="Sewage Eruption", mark=k, base=150)


def dive(p, t, d=None):
    """A copy of him along one wall takes that half of the room."""
    d = p.one(CARD) if d is None else d; x, z = turn((10, -26), d); h = p.enemy(t - 18.0, f"DV{int(t)}", 0x386A, "Hippokampos", x, z, d + 180, until=t + 0.8)
    p.cast(t, 26670, 6.0, by=h, f=d + 180); p.aoe(t, 26670, rect(50, 20), x, z, d + 180, name="Dissociation", base=330, by=h); return (rect(50, 20), x, z, d + 180)


def pull(p):
    r = p.r
    murky(p, 16.0); impact(p, 26.3); p.move(31.5, BOSS, 0, 0)
    p.mark(35, "Sewage Deluge"); g = deluge(p, 38.8, 92.0); cataract(p, 61.8, g, near=(9, 0)); p.mark(66, "Coherence"); coherence(p, 81.9, g); murky(p, 98.4)
    p.mark(102, "Shockwave"); bubbles(p, 119.7, wave=115.9); p.move(128.1, BOSS, 0, 0)
    p.mark(130, "Predatory Avarice"); out, h = avarice(p, 134.5, 158.5); _, q = cataract(p, 152.2); avarice_end(p, 158.5, out, h, q)
    p.mark(168, "Channeling Flow"); p.move(168.0, BOSS, 0, 0); p.say_cast(171.9, 26654, 5.0); m = p.mix(ALL)
    for i, l in enumerate(LINES): p.status(172.8, m[2 * i], l[2], 14.4); p.status(172.8, m[2 * i + 1], l[3], 14.4)
    flow(p, 187.2, m, LINES)
    impact(p, 202.2); murky(p, 212.3); p.move(221.5, BOSS, 0, 0)
    p.mark(224, "Shockwave 2"); g = deluge(p, 228.9, 257.0)
    # From the middle of a flooded room: off the side he lands on, onto the stands past it.
    free = [i for i in range(4) if i + 1 != g]; d = p.one([a for a, pair in ((0, (2, 3)), (180, (0, 1)), (90, (0, 2)), (270, (1, 3))) if all(k in free for k in pair)])
    pair = {0: (2, 3), 180: (0, 1), 90: (0, 2), 270: (1, 3)}[d]; x, z = at(d, 9.5); p.move(242.4, BOSS, x, z, d + 180); p.push(246.4, 26671, 13.0, x, z, s=7.5, name="Shockwave", base=170)
    for g_, k in zip((G1, G2), pair):
        tx, tz = STAND[k]; l = math.hypot(tx - x, tz - z); u = ((tx - x) / l, (tz - z) / l); p.go(246.3, {s: (x + u[0] * (l - 13.0) + 0.1 * i, z + u[1] * (l - 13.0)) for i, s in enumerate(g_)}, 246.6, exact=True)
    p.say_cast(235.6, 26666, 3.0)
    for g_, k in zip((G1, G2), pair): p.stack(250.2, 26667, g_[1], g_, 6.0, name="Ominous Bubbling"); p.camp(250.2, [(g_, STAND[k])])

    p.mark(253, "Kampeos Harma"); p.cast(259.3, 26659, 8.3); m = p.mix(ALL); blue, purple = m[:4], m[4:]
    for i in range(4): p.icon(251.5, blue[i], 145 + i); p.icon(251.5, purple[i], 149 + i)
    p.target(259.3, False); p.target(266.7, True); c = p.one([45, 135, 225, 315]); p.move(258.6, BOSS, *at(c, 12.0), c + 180)
    hd = p.enemy(258.6, "KH", 0x359C, "Hippokampos's head", *at(c + 90, 12.0), c + 270, until=266.6)
    # Blue one way across the room and back, purple the other; whoever's turn it is not waits by the walls between.
    for n in range(4):
        t = 259.7 + 1.82 * n
        for four, o, who, aid in ((blue, c, BOSS, 26660), (purple, c + 90, hd, 26661 if n < 3 else 26662)):
            q = at(o + (180 if n % 2 == 0 else 0), 21.0); p.spread(t, aid, [four[n]], 5.0, name="Kampeos Harma", base=230); p.go(t, {four[n]: q}, t + 0.2); p.move(t - 0.3, who, q[0] * 0.8, q[1] * 0.8, o + (0 if n % 2 == 0 else 180), speed=60)
            if n < 2: w = at(o + (180 if n % 2 == 0 else 0) + 45, 17.0); p.go(259.6, {four[n + 2]: w}, 261.4 + 1.8 * n if n else 261.6)
            if n < 2: p.go(t + 1.8, {four[n]: at(o + (180 if n % 2 == 0 else 0) - 45, 17.0)}, 265.4)
    p.move(269.9, BOSS, 0, 0); impact(p, 281.7); murky(p, 290.8); p.move(297.0, BOSS, 0, 0)

    def overflow(cast, short, long_, soak=True, gone=0):
        """Arrows in two turns; whoever is not flying takes the water."""
        p.say_cast(cast, 28098, 5.0); pass
        m = p.mix(ALL); one, two = m[:4], m[4:]; use = LINES[2:] if gone else p.one([LINES[:2], LINES[2:]])
        for i, l in enumerate(use): p.status(cast + 0.8, one[2 * i], l[2], short - cast - 0.5); p.status(cast + 0.8, one[2 * i + 1], l[3], short - cast - 0.5); p.status(cast + 0.8, two[2 * i], l[2], long_ - cast - 0.5); p.status(cast + 0.8, two[2 * i + 1], l[3], long_ - cast - 0.5)
        flow(p, short, one, use); flow(p, long_, two, use)
        if soak:
            apart = [(0, -16), (0, 16), (0, -5), (0, 5)] if use[0][0][0] == use[0][1][0] else [(-16, -13), (16, 13), (-16, 13), (16, -13)]
            for t, s in ((short - 1.0, two), (long_ - 0.6, one)): p.show(t - 3.0, 26679); p.spread(t, 26680, s, 6.0, name="Tainted Flood"); p.go(t, dict(zip(s, apart)))
        return one, two
    p.mark(300, "Channeling Overflow"); overflow(304.4, 319.7, 334.7); cataract(p, 345.2); p.move(357.9, BOSS, 0, 0)
    p.mark(360, "Dissociation"); out, h = avarice(p, 364.4, 388.5); p.say_cast(370.8, 26668, 4.0)
    for _ in range(40):
        d = p.one(CARD); hd_ = (rect(50, 20), *turn((10, -26), d), d + 180); w, ln, wing = p.r.randrange(0, 360, 45), p.one([0, 45, 90, 135]), p.coin(); hz = [hd_, (rect(50, 100), 0, 0, w), (line(50, 15), 0, 0, ln)]
        q = clear(hz, (0, 0), 17, True, 0.8, 0.5)
        if not any(inside(*h_, *q, 0.7) for h_ in hz): break
    dive(p, 388.9, d); p.move(380.0, BOSS, 0, 0, ln); p.cast(388.9, 26648 if wing else 26647, 8.0, f=ln); p.enemy(379.5, "HD388", 0x359C, "Hippokampos's head", 0, 0, w if wing else w + 180, until=390.0)
    p.aoe(388.9, 26645 if wing else 26641, rect(50, 100), 0, 0, w, s=8.0, name="Winged Cataract" if wing else "Spoken Cataract", base=330); p.aoe(388.9, 26647 if not wing else 26648, line(50, 15), 0, 0, ln, name="Cataract", base=330)
    rest = [s for s in ALL if s not in out]; p.stack(384.6, 26664, h, rest, 6.0, name="Hard Water", base=1000); p.spread(384.6, 26665, out, 10.0, name="Deadly Current", base=190); a = deg(*q)
    p.camp(384.5, [(rest, q)]); p.go(384.5, dict(zip(out, (at(a + 130, 17.0), at(a + 230, 17.0))))); p.camp(388.8, [(ALL, q)], exact=True)
    p.mark(398, "Sewage Eruption"); p.say_cast(402.6, 26668, 4.0); dive(p, 421.6); eruption(p, 419.8, ALL); p.show(425.2, 26679); p.spread(428.2, 26680, ALL, 6.0, name="Tainted Flood"); p.clock(428.2, 15.0)
    p.mark(431, "Coherence 2"); coherence(p, 437.8, 1); impact(p, 453.4); murky(p, 461.5); p.move(471.7, BOSS, 0, 0)
    p.mark(475, "Sewage Deluge 3"); g = deluge(p, 479.2, 531.0); overflow(496.1, 511.3, 526.2, soak=False, gone=g); coherence(p, 514.8, g)
    p.mark(535, "Sewage Eruption 2"); p.say_cast(538.8, 26668, 4.0); dive(p, 555.9); eruption(p, 556.0, ALL)
    bubbles(p, 577.9, wave=573.9); impact(p, 588.3); murky(p, 600.4); murky(p, 611.6)
    p.mark(615, "Sewage Deluge (enrage)"); p.enrage(626.5, 26676, 10.0)
