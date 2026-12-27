"""AAC Light-heavyweight M3 (Savage): Brute Bomber."""
from lib import *

FIGHT = Fight("m3s", "M3S - Brute Bomber", 1230, 0x42C6, "Brute Bomber", 677.0, radius=15.0, square=True, auto=39554, start=(0, 0))
FIGHT.contacts = [dict(A=4020, Spark=0x42CA, Action=37875, Touch=1.5)]                          # a spark takes Bombarium off whoever walks into it
FIGHT.fatal = {4020: dict(Why="Bombarium went off")}
HALFROOM = rect(70, 34)


def impact(p, t, n):
    p.raid(t, 37925, 5.0, 100, "Brutal Impact")
    for i in range(1, n): p.raid(t + 1.05 * i, 37926, 0, 100, "Brutal Impact")


def sandwich(p, t, n):
    p.tanks_shared(t, 37923, 5.0, 620, "Knuckle Sandwich", icon=467, spot=(0, -7))
    for i in range(1, n): p.tanks_shared(t + 1.05 * i, 37924, 0, 400, "Knuckle Sandwich", icon=None, spot=None)
    p.camp(t + 1.05 * n, [(TANKS, (0, -7))]); p.camp(t + 1.05 * n, [(HEALS + DPS, (0, 7))])


def lariat(p, t, out=None, spread=None):
    """Close or far, and a cone at everyone or one a pair."""
    out = p.coin() if out is None else out
    spread = p.coin() if spread is None else spread
    cast = {(True, True): 37848, (False, True): 37849, (True, False): 37850, (False, False): 37851}[(out, spread)]
    hit = {(True, True): 37864, (False, True): 37865, (True, False): 37866, (False, False): 37867}[(out, spread)]
    p.say_cast(t - 0.8, cast, 6.2)
    p.aoe(t, hit, circle(10) if out else donut(10, 60), s=7.0, name="Lariat")
    r = 13.0 if out else 7.0
    if spread:
        p.aimed(t, 37852, cone(40, 45), ALL, name="Blazing Lariat", base=190)
        p.clock(t, r, off=0)
    else:
        for pr in PAIRS: p.stack(t, 37853, pr[0], pr, shape=cone(40, 20), name="Blazing Lariat")
        p.camp(t, [((RING[i], RING[i + 4]), at(CARD[i], r)) for i in range(4)])
    return out, spread


# Side by side for the throw in the order they stand once across.
LINE = ["D3", "H1", "T1", "T2", "D2", "D1", "H2", "D4"]
PLINE = [s for pr in PAIRS for s in pr]


def dive(p, t, near=None, spread=None):
    """It lands on a side of the room: far from it, or up against it and thrown across."""
    near = p.coin() if near is None else near            # near: the knockback
    spread = p.coin() if spread is None else spread
    cast = {(False, True): 37854, (True, True): 37855, (False, False): 37856, (True, False): 37857}[(near, spread)]
    hit = {(False, True): 37868, (True, True): 37869, (False, False): 37877, (True, False): 37878}[(near, spread)]
    f = p.one(CARD)
    x, z = at(f, 14.0)
    p.cast(t - 0.8, cast, 7.2, f=f)
    p.move(t - 0.6, BOSS, x, z, f + 180)
    if near:
        p.push(t, hit, 25.0, x, z, s=8.0, name="Dive", base=150)
        p.go(t, {s: turn(((i - 3.5) * 0.12, -12.4), f) for i, s in enumerate(LINE if spread else PLINE)}, t + 0.2, exact=True)
    else:
        p.F.info(hit, "Dive", 900, circle(60, Centre="caster"), Falloff=22.0, FarPercent=60.0, Percent=400.0, TankPercent=160.0, Base=0.0)
        who = p.helper(t - 8, t, x, z)
        p.E(t - 8, "cast", a=who, id=hit, s=7.7, f=0.0)
        p.E(t, "act", a=who, id=hit, x=p.X(x), z=p.Z(z), f=0.0, hits=list(ALL))
        p.camp(t, [(ALL, turn((0, 13.5), f))])
    # On the far side, side by side.
    b = t + 3.1
    if spread:
        p.spread(b, 37858, ALL, 5.0, name="Diveboom")
        spots = [(-8.2, 13.5), (-2.75, 13.5), (0, 8.7), (2.75, 13.5), (8.2, 13.5), (-5.5, 8.7), (5.5, 8.7), (2.75, 3.9)]
        order = ["D3", "T1", "T2", "D1", "D4", "H1", "H2", "D2"]
        p.go(b - 0.35, {s: turn(q, f) for s, q in zip(order, spots)}, b + 0.4)
    else:
        for pr in PAIRS: p.stack(b, 37859, pr[0], pr, 5.0, name="Diveboom")
        p.camp(b, [(pr, turn((x0, 12), f)) for pr, x0 in zip(PAIRS, (-11, -3.8, 3.8, 11))])
    p.move(t + 3.7, BOSS, 0, 0)


def barrage(p, t):
    """Towers that throw you to the next: two of four, four of two, one of all. t: the first."""
    p.say_cast(t - 11.1, 37883, 4.0)
    f = p.one([0, 90]); p.map(t - 10.1, 0x0E if f == 0 else 0x0F, 0x00020001); p.map(t + 0.5, 0x0E if f == 0 else 0x0F, 0x00080004)
    lps = [G1, G2]
    corners = [(-11, 11), (11, 11)]
    where = {}
    for i, g in enumerate(lps):
        a = f + 180 * i
        x, z = at(a, 11.0)
        p.tower(t, 38542, x, z, 4.0, g, s=8.0, base=110, name="Explosion", knock=23.0)
        prs = [pr for pr in PAIRS if pr[0] in g]
        for j, pr in enumerate(prs):
            cx, cz = turn(corners[j], a)
            d = math.hypot(cx - x, cz - z); ux, uz = (cx - x) / d, (cz - z) / d
            for k, s in enumerate(pr): where[s] = (cx, cz)
            p.go(t, {s: (x + ux * 1.6, z + uz * 1.6) for s in pr}, t + 0.2, exact=True)
            p.tower(t + 3.0, 37884, cx, cz, 4.0, pr, s=11.0, base=110, name="Explosion", knock=19.0)
            out = math.hypot(cx, cz)
            p.go(t + 3.0, {s: (cx - cx / out * 0.4, cz - cz / out * 0.4) for s in pr}, t + 3.2, exact=True)
    p.tower(t + 6.0, 38543, 0, 0, 4.0, ALL, s=14.0, base=110, name="Explosion", knock=15.0)


def tag_team(p, t, second, ids, fury=False):
    """Two clones, each chained to half the party: be caught by your own and not by the other."""
    f = p.one(CARD)
    halves = p.role() if p.coin() else [G1, G2]
    for i, k in enumerate("AB"):
        x, z = turn((0, -14 + 28 * i), f)
        p.enemy(t - 18.0, f"TT{k}{int(t)}", 0x42CB, "Brute Bomber", x, z, f + 180 * (1 - i), until=second + 1.5)
        for s in halves[i]: p.tether(t - 9.4, f"0.0:TT{k}{int(t)}", s, 274, second - t + 9.0)
    # Each takes three fifths of the room, one on each side of the other; then back, on the same side or the other.
    swap = p.coin()
    for n, (w, s0) in enumerate(((t, 8.1 if fury else 6.1), (second, 3.1))):
        side = [1, -1] if n == 0 or not swap else [-1, 1]
        for i, k in enumerate("AB"):
            away = (n + i) % 2
            fx = f + 180 * (1 - away)
            x, z = turn((12 * side[i], -30 + 60 * away), f)
            p.cast(w - 0.1, ids[n][0], s0 - 1.2 if n == 0 else 3.0, by=f"0.0:TT{k}{int(t)}", f=fx)
            p.aoe(w, ids[n][1 + (i if side[0] > 0 else 1 - i) % 2], HALFROOM, x, z, fx, s=s0, name="Lariat Combo", base=150, hits=halves[i], dd=False)
            p.move(w, f"0.0:TT{k}{int(t)}", *turn((0, -14 + 28 * (1 - away)), f), fx)
            p.camp(w, [(halves[i], turn((9.5 * side[i], -4 + 8 * i), f))])


def fusedown(p, t, extra=None):
    """Half the bombs and half the party go off, then the other half. t: the first."""
    corners_first = p.coin()
    sup, dps = p.mix(SUP), p.mix(DPS)
    short, long_ = sup[:2] + dps[:2], sup[2:] + dps[2:]
    p.status(t - 11.0, short, 4024, 11.0, 0x2E3); p.status(t - 11.0, long_, 4025, 16.0, 0x2E4)
    for i in range(8):
        a = 45 * i
        x, z = at(a, 11.0 if i % 2 == 0 else 15.5)
        first = (i % 2 == 1) == corners_first
        p.enemy(t - 10.5, f"FUSE{int(t)}{i}", 0x42C7, "Lit Fuse", x, z, until=t + (0.6 if first else 5.6))
        w, aid, s0 = (t, 37889, 5.0) if first else (t + 5.0, 37890, 10.0)
        p.E(w - s0, "cast", a=f"0.0:FUSE{int(t)}{i}", id=aid, s=s0 - 0.3, f=0.0)
        p.F.info(aid, "Self-Destruct", 260, circle(8, Centre="caster"))
        p.E(w, "act", a=f"0.0:FUSE{int(t)}{i}", id=aid, x=0, z=0, f=0.0, gives=[["T1", DDOWN, 20.0, 0]])
    for w, who, others, corner, aid in ((t, short, long_, not corners_first, 37892), (t + 5.0, long_, short, corners_first, 37893)):
        p.spread(w + 0.1, aid, who, 6.0, name="Explosion", base=180)
        p.go(w, {s: at((45 if corner else 0) + 90 * i, 18.5 if corner else 13.5) for i, s in enumerate(who)}, w + 0.3)
        p.camp(w, [(others, (0, 0))], w + 0.3)


def special(p, t, ids, out, inn, sixth):
    """One raidwide after another, then out, then in."""
    for i, (a, d) in enumerate(zip(ids, (0, 1.5, 3.5, 5.7, 7.0))): p.raid(t + d, a, 0, 130, "Bombarian Special")
    p.aoe(t + 8.8, out, circle(10), s=6.0, name="Bombarian Special"); p.aoe(t + 11.3, inn, donut(6, 40), s=6.0, name="Bombarian Special")
    p.raid(t + 13.0, sixth, 0, 130, "Bombarian Special")
    p.clock(t + 8.8, 12.5); p.clock(t + 11.3, 4.0)


def pull(p):
    r = p.r
    impact(p, 11.5, 4); sandwich(p, 20.9, 4)
    p.mark(28, "Lariat and dive")
    spread = p.coin()
    lariat(p, 37.7, True, spread); dive(p, 48.7, None, spread)
    impact(p, 60.0, 4)
    p.mark(74, "Barbarous Barrage")
    barrage(p, 87.5)
    f = p.one(INTER)
    p.cast(95.5, 37886, 6.0, f=f); p.aoe(95.5, 37886, cone(40, 270), 0, 0, f, by=BOSS, name="Murderous Mist", base=330)
    p.go(93.5, {s: at(f + 180 + (i - 3.5) * 2, 1.8) for i, s in enumerate(ALL)}, 93.7, exact=True)
    p.camp(95.5, [(ALL, at(f + 180, 14.0))])
    p.say_cast(109.3, 37895, 4.0)
    o, s = lariat(p, 143.8, False); dive(p, 154.7, None, s)
    impact(p, 166.3, 6); sandwich(p, 177.6, 6)
    p.mark(191, "Tag Team")
    p.say_cast(195.4, 37863, 4.0); p.say_cast(204.6, 37861, 7.0)
    tag_team(p, 214.0, 218.3, [(39724, 39732, 39733), (39728, 39734, 39735)])
    lariat(p, 226.5)
    impact(p, 233.6, 6)
    p.mark(249, "Final Fusedown")
    p.say_cast(253.0, 37894, 4.0)
    fusedown(p, 265.1)
    dive(p, 278.0)

    p.mark(293, "Fusefield")
    p.say_cast(297.0, 37870, 4.0); p.say_cast(303.1, 37871, 3.0)
    p.map(296.2, 0x13, 0x00020001); p.map(305.3, 0x13, 0x00200010); p.map(345.4, 0x13, 0x00080004); p.zone(305.5, "fuse", "circle", 0, 0, 5.0, d=39.9, why="stepped in the sparks")
    order = p.mix(SUP[:2] + DPS[:2]) + p.mix(SUP[2:] + DPS[2:])
    first = order[:4]
    p.status(303.2, order[:4], 4020, 25.0); p.status(303.2, order[4:], 4020, 47.0)
    # Between two sparks' ways until it is their turn, so as not to take another's.
    p.go(304.5, {s: at(45 * i + 22.5, 10.5) for i, s in enumerate(order)}, 345.0)
    for i, s in enumerate(order):
        t = 307.0 + 5.4 * i
        a = i * 45
        x, z = at(a, 14.5 if i % 2 == 0 else 18.0)
        w = p.enemy(300.0, f"SPARK{i}", 0x42CA, "Sinister Spark", x, z, until=t + 1.8)
        hx, hz = at(a, 6.0)
        p.move(303.5, w, hx, hz, a + 180, speed=max(0.3, math.hypot(x - hx, z - hz) / (t - 303.5)))
        p.go(t - 0.3, {s: (hx, hz)}, t + 0.6, exact=True)
        p.F.info(37875, "Mana Explosion", 165, circle(100, Centre="caster"))
    sandwich(p, 353.7, 6)
    p.say_cast(370.8, 37927, 4.0)
    p.mark(382, "Bombarian Special")
    sp = p.coin()
    p.say_cast(389.9, 38738 if sp else 37898, 6.0)
    special(p, 391.0, (37899, 37900, 37901, 37902, 37903), 37904, 37905, 37906)
    p.aoe(410.5, 37907, circle(8), s=8.0, name="Bombarian Special")
    p.push(410.5, 37908, 10.0, s=8.0, name="Bombarian Special")
    # Ten yalms out from just clear of the blast would be off the edge anywhere but a corner.
    p.go(410.5, {s: at(INTER[i % 4] + (-4 if i < 4 else 4), 9.6) for i, s in enumerate(RING)}, 410.8, exact=True)
    if sp:
        p.spread(413.7, 38739, ALL, 5.0, name="Bombariboom")
        p.go(413.7, {s: at(INTER[i % 4] + (-17 if i < 4 else 17), 15.0) for i, s in enumerate(RING)})
    else:
        for pr in PAIRS: p.stack(413.7, 38740, pr[0], pr, 5.0, name="Bombariboom")
        p.camp(413.7, [((RING[i], RING[i + 4]), at(INTER[i], 17.0)) for i in range(4)])

    p.mark(421, "Fuses of Fury")
    p.say_cast(425.5, 37887, 4.0); p.say_cast(431.5, 37863, 4.0); p.say_cast(441.7, 37861, 7.0)
    fusedown(p, 444.6)
    tag_team(p, 456.6, 460.9, [(39896, 39917, 39918), (39913, 39919, 39920)], True)
    dive(p, 470.2)
    impact(p, 482.7, 8); sandwich(p, 496.1, 8)

    p.mark(511, "Fuse or Foe")
    p.say_cast(515.3, 37891, 4.0)
    sup, dps = p.mix(SUP), p.mix(DPS)
    short, long_ = sup[:2] + dps[:2], sup[2:] + dps[2:]
    p.status(516.0, short, 4024, 19.7, 0x2E3); p.status(516.0, long_, 4025, 24.8, 0x2E4)
    for _ in range(500):
        a0, way, side = r.randrange(0, 360, 45), p.one([1, -1]), p.one([0, 90])
        far = p.one([8, 9, 10, 11, 12, 13])
        hz = [(524.7 + 1.1 * n, cone(40, 60), 0, 0, (a0 + way * 45 * n) % 360) for n in range(8)]
        for i in range(2):
            x, z = at(side + 180 * i, far)
            hz += [(524.7, circle(8), x, z, 0), (528.7, donut(8, 16), x, z, 0), (532.7, donut(16, 24), x, z, 0)]
        path = route(p, hz, (0.0, 0.0), 518.0, step=1.5)
        if path: break
    p.E(518.5, "icon", who=BOSS, id=546 if way > 0 else 547)
    p.cast(524.2, 37916 if way > 0 else 37917, 5.5, f=a0)
    for n in range(8): p.aoe(hz[n][0], 39855 if n == 0 else 39856, cone(40, 60), 0, 0, hz[n][4], s=6.0 if n == 0 else 0.5, name="Infernal Spin")
    for i, (t, sh, x, z, _) in enumerate(hz[8:]): p.aoe(t, (37910, 37911, 37912, 37913, 37914, 37915)[i], sh, x, z, s=(6.0, 10.0, 14.0)[i % 3], name="Explosive Rain")
    follow(p, path or [])
    for w, who, others, aid in ((535.7, short, long_, 37892), (540.8, long_, short, 37893)):
        p.spread(w, aid, who, 6.0, name="Explosion", base=180)
        p.go(w, {s: at(45 + 90 * i, 17.0) for i, s in enumerate(who)}, w + 0.3); p.camp(w, [(others, (0, 0))], w + 0.3)
    lariat(p, 546.4)
    impact(p, 553.7, 8)

    p.mark(569, "Barbarous Barrage 2")
    barrage(p, 584.2)
    # It comes across from one side, then back.
    f, right = p.one(CARD), p.coin()
    again = p.coin()
    for n, (t, s0) in enumerate(((593.2, 6.1), (597.6, 3.1))):
        side = (1 if right else -1) * (1 if n == 0 or again else -1)
        x, z = turn((12 * side, -30 + 60 * n), f)
        fx = f + 180 * (1 - n)
        p.cast(t - 1.2 if n == 0 else t, (39657 if right else 39659) if n == 0 else (39661 if again else 39663), 4.9 if n == 0 else 3.0, f=fx)
        p.aoe(t, (39664 if right else 39665) if n == 0 else (39666 if again else 39667), HALFROOM, x, z, fx, s=s0, name="Lariat Combo")
        p.camp(t, [(ALL, turn((-10.5 * side, 0), f))])
        if n == 0: p.go(590.0, {s: at(deg(*turn((-10 * side, 10 if s in G1 else -10), f)) + (i % 4 - 1.5) * 2, 1.8) for i, s in enumerate(ALL)}, 590.2, exact=True)
    p.move(599.8, BOSS, 0, 0)
    sandwich(p, 613.0, 8)
    p.say_cast(635.4, 39320, 4.0)
    p.mark(647, "Special Bombarian Special (enrage)")
    p.say_cast(654.6, 37931, 6.0)
    special(p, 655.6, (37932, 37933, 37934, 37935, 37936), 37937, 37938, 37939)
    p.F.info(37941, "Enrage", 9999, circle(100, Centre="caster"), Percent=9999.0, TankPercent=9999.0)
    p.cast(675.2, 37940, 6.0); p.E(675.2, "act", a=BOSS, id=37941, x=0, z=0, f=0.0)
