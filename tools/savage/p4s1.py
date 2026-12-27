"""Asphodelos: The Fourth Circle (Savage), first half. Hesperos."""
from lib import *

FIGHT = Fight("p4s1", "P4S Part 1 - Hesperos", 1009, 0x35FD, "Hesperos", 440.0, square=True, auto=870, start=(0, 0))
FIGHT.contacts = [dict(A=2802, Leaves=2803, Seconds=12.0)]                                     # Role Call goes to whoever its holder touches
FIGHT.kills = {27098: TANKS, 27099: HEALS, 27100: DPS, 27102: SUP, 27103: DPS}                 # an orb is death to its own colour, a tower to the other half
CORNER = [(10, -10), (10, 10), (-10, 10), (-10, -10)]          # as the floor counts them: north-east, south-east, south-west, north-west
FIRE, BOLT, ACID, WATER = 0, 1, 2, 3
BOOM = {ACID: (27092, "Acid Pinax", 0x1), FIRE: (27093, "Lava Pinax", 0), WATER: (27094, "Well Pinax", 0), BOLT: (27095, "Levinstrike Pinax", 0)}


def decol(p, t): p.raid(t, 27145, 5.0, 340, "Decollation")
def evis(p, t): p.buster(t, 27144, 5.0, 900, "Elegant Evisceration"); p.buster(t + 3.2, 26649, 0, 900, "Elegant Evisceration", icon=None)


def rake(p, t, role=None):
    """Ties itself to one half of the party and rakes them; what comes next is for the other half."""
    role = role or p.one([SUP, DPS]); p.cast(t, 27096, 4.0); [p.tether(t - 4.0, BOSS, s, 165, 4.3) for s in role]
    p.spread(t, 27096, role, 1.0, name="Bloodrake", base=140); return role


def scene(p, t):
    """What each quarter of the floor is made of."""
    p.say_cast(t, 27083, 4.0); where = dict(zip((FIRE, BOLT, ACID, WATER), p.mix(range(4))))
    for e, c in where.items(): p.map(t + 1.0, 5 + 4 * e + c, 0x00020001)
    return where


def scatter(starts, bad, gap, size=18.5):
    """The nearest free spot for each, this far from each other's and out of what is about to go up."""
    grid = [(a * 0.75, b * 0.75) for a in range(-24, 25) for b in range(-24, 25)]
    grid = [q for q in grid if max(map(abs, q)) <= size and not bad(*q)]; best = None
    for turn_ in range(len(starts)):
        taken, far = [None] * len(starts), 0.0
        for i in [(k + turn_) % len(starts) for k in range(len(starts))]:
            free = [q for q in grid if all(t is None or math.dist(q, t) >= gap for t in taken)]
            q = min(free, key=lambda q: math.dist(q, starts[i])); taken[i] = q; far = max(far, math.dist(q, starts[i]))
        if best is None or far < best[0]: best = (far, taken)
    return best[1]


FLAT = [s for pr in PAIRS for s in pr]
def pinax(p, t, where, e, at_=None, toward=None):
    """One quarter goes up, and with it: apart, in pairs, thrown from the middle, or as far off as there is."""
    c = where[e]; x, z = CORNER[c]; aid, name, _ = BOOM[e]; p.aoe(t, aid, line(10, 20), x, z, 0, s=3.0, name=name, base=330)
    opp = CORNER[(c + 2) % 4]; a = deg(x, z); p.map(t + 0.5, 5 + 4 * e + c, 0x00080004)
    if e == ACID:
        hot = lambda u, v: abs(u - x) < 11.2 and abs(v - z) < 11.2
        at_ = at_ or {s: at(45 * i, 8.0) for i, s in enumerate(FLAT)}
        p.spread(t, 27088, ALL, 5.0, name="Mekhane Acid"); p.go(t, dict(zip(FLAT, scatter([at_[s] for s in FLAT], hot, 6.0))), exact=True)
    elif e == FIRE:
        hot = lambda u, v: abs(u - x) < 11.5 and abs(v - z) < 11.5
        at_ = at_ or {s: at(45 * i, 8.0) for i, s in enumerate(FLAT)}
        for pr, q in zip(PAIRS, scatter([((at_[pr[0]][0] + at_[pr[1]][0]) / 2, (at_[pr[0]][1] + at_[pr[1]][1]) / 2) for pr in PAIRS], hot, 8.5, 17.5)): p.stack(t, 27089, pr[0], pr, 6.0, name="Mekhane Lava"); p.camp(t, [(pr, q)], exact=True)
    elif e == WATER:
        p.push(t, 27090, 13.0, 0, 0, name="Mekhane Well", base=230); 
        # Thrown out all round but over the quarter that goes up with it; or all one way.
        way = {s: a + 45 + 20 + 32.8 * i for i, s in enumerate(FLAT)} if toward is None else {s: toward + (18 if (a - toward + 180) % 360 - 180 < 0 else -18) + 1.5 * (i - 3.5) for i, s in enumerate(FLAT)}
        p.go(t, {s: at(d, 2.5) for s, d in way.items()}, t + 0.3, exact=True); return {s: at(d, 15.5) for s, d in way.items()}
    else:
        p.raid(t, 27091, 0, 230, "Mekhane Levinstrike"); p.camp(t, [(ALL, (opp[0] * 1.5, opp[1] * 1.5))]); return {s: (opp[0] * 1.5, opp[1] * 1.5) for s in ALL}


def shift(p, t, jump, d, start):
    """He crosses to one wall. A sword: a cleave out from it. A cloak: everyone thrown away from it."""
    x, z = at(d, 17.0); sword = p.coin(); k = CARD.index(d); aid = (27138, 27140, 27139, 27141)[k] if sword else (27133, 27135, 27134, 27136)[k]
    p.cast(jump, aid, 7.5, f=d); p.move(jump, BOSS, x, z, d + 180, speed=40)
    if sword: p.aoe(t, 27142, cone(50, 120), x, z, d + 180, name="Shifting Strike", base=330); p.camp(t, [(ALL, min((turn((-17.5, -15.5), d), turn((17.5, -15.5), d)), key=lambda q: math.dist(q, start["T1"])))])
    else: p.push(t, 27137, 25.0, x, z, name="Shifting Strike", base=230); u = at(d + 180, 2.0); p.go(t, {s: (x + u[0] + (0.15 * (i - 4) * (u[1] != 0 and abs(u[1]) > 1)), z + u[1] + (0.15 * (i - 4) * (abs(u[0]) > 1))) for i, s in enumerate(ALL)}, t + 0.3, exact=True)


def pinaxes(p, t):
    """The whole of it: the first two, then two more round a shift."""
    w = scene(p, t); a, b = p.mix([WATER, BOLT]); c, d = p.mix([ACID, FIRE]); p.mark(t + 8, "Pinax"); p.cast(t + 13.2, 27087, 5.0)
    q = pinax(p, t + 23.2, w, a); pinax(p, t + 26.3, w, c, q); p.move(t + 28.2, BOSS, 0, 0); x, z = CORNER[w[b]]
    # He goes to a wall by where that leaves the party: the far corner's for the lightning; for the water, wherever they let it throw them.
    wall = p.one([(90 if x < 0 else 270), (180 if z < 0 else 0)]) if b == BOLT else p.one(CARD)
    q = pinax(p, t + 36.1, w, b, toward=wall); shift(p, t + 39.8, t + 38.2, wall, q); pinax(p, t + 47.0, w, d); p.move(t + 50.0, BOSS, 0, 0)


def roles(p, t):
    """Four are cast in a part that isn't theirs, and hand it on to those whose it is before it goes off."""
    p.say_cast(t, 27110, 4.0); have = p.one([SUP, DPS]); get = [s for s in ALL if s not in have]
    p.show(t + 0.8, 27111); p.status(t + 0.9, have, 2802, 15.6); m = p.mix(get)      # (by touching: FIGHT.contacts)
    p.go(t + 0.7, {**{s: at(90 * i + 45, 9.0) for i, s in enumerate(have)}, **{o: at(90 * i + 45, 4.0) for i, o in enumerate(m)}}, t + 6.0, exact=True)      # nobody by anybody as it lands
    for i, (s, o) in enumerate(zip(have, m)): x, z = at(90 * i + 45, 8.0); p.go(t + 7.0, {s: (x - 0.3, z), o: (x + 0.3, z)}, t + 8.0, exact=True)
    p.E(t + 16.3, "must", n="lack", hits=list(have), id=2802, text="still had a part that was not theirs")
    tethers(p, t + 17.0, have); p.raid(t + 16.4, 27113, 0, 160, "Cursed Casting")


def tethers(p, t, who, aid=27119, cast=True, party=True):
    if cast: p.cast(t - 0.8, 27117, 6.5)
    [p.tether(t - 6.0, BOSS, s, 89, 6.2) for s in who]; rest = [s for s in ALL if s not in who]
    p.spread(t, aid, who, 5.0, name="Inversive Chlamys", base=190); p.go(t, {s: at(90 * i + 45, 19.0) for i, s in enumerate(who)})
    if party: p.camp(t, [(rest, (0, 4))])


def pull(p):
    decol(p, 15.0); rake(p, 23.2); p.say_cast(30.3, 27116, 4.0); rake(p, 38.5)
    p.mark(43, "Director's Belone"); p.move(44.0, BOSS, 0, 0); roles(p, 47.7); decol(p, 73.1); evis(p, 82.3); p.move(94.0, BOSS, 0, 0)
    p.mark(96, "Setting the Scene"); pinaxes(p, 100.7); evis(p, 156.5); rake(p, 167.8)
    p.mark(175, "Vengeful Belone"); p.move(176.0, BOSS, 0, 0); w = scene(p, 179.0); p.say_cast(191.1, 28194, 4.0)
    # Eight orbs, each death to those of its own colour: two for the healers, two for the tanks, four for the rest.
    orb = p.mix(["T1", "T2"] + ["H1", "H2"] + DPS); off = p.one([0, 22.5])
    take = dict(zip(p.mix(DPS), p.mix(SUP))); soak = {**take, **{v: k for k, v in take.items()}}
    p.say_cast(199.3, 27122, 4.0); safe = p.one([FIRE, BOLT, ACID, WATER])
    for e in (FIRE, BOLT, ACID, WATER):
        if e != safe: p.enemy(198.0, f"PX{e}", 0x35FE, "Pinax", *CORNER[w[e]], until=231.5)
    three = [e for e in (FIRE, BOLT, ACID, WATER) if e != safe]
    for i, e in enumerate(three): p.tether(200.1, f"0.0:PX{e}", f"0.0:PX{three[(i + 1) % 3]}", 17, 12.0)
    rake(p, 207.5); p.cast(212.0, 27097, 4.0)
    for i, o in enumerate(orb):
        d = 45 * i + off; q = at(d, 13.0); role = 0x13A if o in TANKS else 0x13C if o in HEALS else 0x13B; b = p.enemy(192.0, f"OB{i}", 0x35FF, "Orb", *at(d, 18.0), d + 180, until=217.0); p.E(192.3, "status", who=b, id=2056, d=25.0, par=role)
        p.move(211.0, b, *q, d + 180, speed=2.0); aid = 27098 if o in TANKS else 27099 if o in HEALS else 27100; s = soak[o]
        p.tower(216.7, aid, *q, 2.5, [s], name="Belone Bursts", base=150); p.go(216.7, {s: q}); p.status(216.8, s, 2927 if o in TANKS else 2926 if o in HEALS else 2925, 40.0)
    p.mark(222, "Periaktoi"); p.cast(230.8, 27124, 5.0)
    ids = {ACID: (27125, 27129), FIRE: (27126, 27130), WATER: (27127, 27131), BOLT: (27128, 27132)}
    for e in three: p.aoe(230.8, ids[e][1], line(10, 20), *CORNER[w[e]], 0, name=BOOM[e][1], base=600)
    p.show(230.8, ids[safe][0], by=p.helper(230.3, 231.0, *CORNER[w[safe]])); p.camp(230.7, [(ALL, CORNER[w[safe]])]); [p.map(231.5, 5 + 4 * e + c, 0x00080004) for e, c in w.items()]

    def coils(t, tie, n=0):
        """Towers only one half may stand in; the other half are tied."""
        dps = p.coin(); who = DPS if dps else SUP; p.say_cast(t - 10.8, 27101, 4.0); rest = [s for s in ALL if s not in who]
        for i, s in enumerate(who): q = at(90 * i, 9.0); p.tower(t, 27102 if dps else 27103, *q, 4.0, [s], s=9.0, name="Burst", base=160); p.go(t, {s: q})
        if tie: tethers(p, t + 0.2, rest, 28437, party=False)
        return who
    p.mark(240, "Belone Coils"); rake(p, 243.0); p.move(246.0, BOSS, 0, 0); coils(260.9, True); p.say_cast(267.4, 27116, 4.0); rake(p, 275.6)
    p.move(277.0, BOSS, 0, 0); coils(294.5, False); p.mark(296, "Director's Belone 2"); roles(p, 297.9); decol(p, 323.3); evis(p, 332.5)
    p.move(344.0, BOSS, 0, 0); p.mark(346, "Setting the Scene 2"); pinaxes(p, 350.9); decol(p, 403.2); decol(p, 412.4); decol(p, 421.6)
    p.mark(428, "Decollation (enrage)"); p.enrage(437.6, 27147, 5.0)
