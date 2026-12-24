"""AAC Heavyweight M3 (Savage): The Tyrant."""
from lib import *

FIGHT = Fight("m11s", "M11S - The Tyrant", 1325, 0x4AEC, "The Tyrant", 662.0, radius=26.0, square=True, auto=46085, start=(0, 0), begin=17.0)
WEAPON = {"axe": (0x4AF0, "Axe", 46403, 46104, circle(8)), "scythe": (0x4AF1, "Scythe", 46404, 46105, donut(5, 60)), "sword": (0x4AF2, "Sword", 46405, 46106, cross(40, 10))}


def steel(p, t, axe):
    """The axe: the tanks together, everyone else apart. The scythe: a cleave for each tank, the rest in one wedge."""
    p.say_cast(t - 6.7, 46114 if axe else 46115, 2.0)
    if axe:
        p.show(t - 1.2, 46090); p.tanks_shared(t - 1.1, 46091, 0, 1900, "Raw Steel", icon=None, spot=None)
        p.camp(t - 1.1, [(TANKS, (0, -4))], t + 0.1)
        p.spread(t, 46092, HEALS + DPS, 6.0, name="Impact", base=180); p.go(t - 0.1, {s: at(75 + 42 * i, 13.0) for i, s in enumerate(["H2", "D4", "D2", "D1", "D3", "H1"])})
    else:
        p.show(t - 0.4, 46093)
        p.aimed(t, 46095, cone(60, 90), TANKS, name="Raw Steel", base=900); p.go(t, {"T1": at(300, 7), "T2": at(60, 7)})
        p.stack(t, 46096, "H1", HEALS + DPS, shape=cone(60, 45), name="Heavy Hitter", base=1050); p.camp(t, [(HEALS + DPS, (0, 8))])


def weapons(p, times, order=None):
    """Weapons standing about the room; he goes from one to the next and does with each what it is for."""
    order = order or p.mix(["axe", "scythe", "sword"])
    start, way = p.r.randrange(0, 360, 60), p.one([1, -1])
    prev = (0.0, 0.0)
    n = len(order)
    for i, (k, t) in enumerate(zip(order, times)):
        base, name, jump, aoe, shape = WEAPON[k]
        x, z = at(start + way * 360 / max(3, n) * i, 11.0)
        p.enemy(times[0] - 11.0, f"W{int(t)}", base, name, x, z, until=t + 0.8)
        f = deg(x - prev[0], z - prev[1]); prev = (x, z)
        p.show(t - 2.0, jump, f=f); p.move(t - 1.9, BOSS, x, z, f)
        p.aoe(t, aoe, shape, x, z, f, s=2.0, name="Assault Evolved", base=300)
        inward = deg(-x, -z)
        def spot(d, r): u, v = at(d, r); return (x + u, z + v)
        if k == "axe": p.stack(t - 0.1, 46107, p.one(HEALS), ALL, 6.0, name="Heavy Weight", base=1150); p.camp(t - 0.1, [(ALL, spot(inward, 11.0))], t + 0.2)
        elif k == "scythe":
            p.aimed(t - 0.1, 46108, cone(60, 30), ALL, x, z, name="Sweeping Victory", base=160); p.go(t - 0.1, {s: spot(f + CLOCK[s], 3.6) for s in ALL}, t + 0.2, exact=True)
        else:
            # Between the arms of the cross, a light party either side.
            q = sorted((f + d for d in INTER), key=lambda d: abs((d - inward + 180) % 360 - 180))[:2]
            for g, d in zip((G1, G2), q): p.stack(t - 0.1, 46109, g[1], g, shape=rect(60, 6), name="Sharp Taste", base=640, by=p.helper(t - 0.5, t - 0.1, x, z)); p.camp(t - 0.1, [(g, spot(d, 10.0))], t + 0.2, exact=True)


def cometites(p, times):
    for t in times:
        for s in p.mix(ALL)[:4]: p.drop(t - 3.05, f"CT{int(t)}{s}", s); p.aoe(t, 46099, circle(6), s=3.0, name="Cometite", mark=f"CT{int(t)}{s}", base=140)


def comet(p, t, spread):
    if spread: p.spread(t, 46100, ALL, 6.0, name="Comet", s=5.0, icon=139); p.clock(t, 13.0)
    else: p.stack(t, 46101, p.one(HEALS), ALL, 6.0, name="Crushing Comet", s=5.0, icon=161, base=1200); p.camp(t, [(ALL, (0, 4))])


def wall(p, t):
    """A line the tank stands at the front of, the rest behind; what it leaves goes off."""
    d = p.one(CARD); p.cast(t - 0.2, 46123, 5.0); p.icon(t - 5, "T1", 525)
    for n, w in enumerate((t, t + 3.2)):
        a = d + 90 * n; p.stack(w, 46124, "T1" if n == 0 else "T2", ALL, shape=rect(60, 6), name="Great Wall of Fire", base=1500, by=BOSS)
        front, other = ("T1", "T2") if n == 0 else ("T2", "T1")
        p.go(w, {front: at(a, 7.0), other: at(a, 9.0)}); p.camp(w, [(HEALS + DPS, at(a, 12.0))])
        for o in (0,): p.aoe(w + 3.8, 46126, rect(60, 6), 0, 0, a, s=3.0, name="Explosion", base=280)


def omen(p, t):
    """Lanes in pairs, across and down, with a cleave from him before and behind."""
    p.say_cast(t - 9.1, 46130, 5.0)
    for _ in range(300):
        f = p.r.randrange(0, 360, 45)
        hz = []
        for i, d in enumerate((0, 1.6, 3.2, 4.6)):
            a = 0 if i % 2 == 0 else 90; xs = p.one([(-15, 5), (-5, 15), (-15, 15), (-5, 5)])
            for x in xs: hz.append((t + d, rect(60, 10), *turn((x, -28), a), a + 180))
        fury = [(t + 0.6, cone(60, 90), 0, 0, f), (t + 0.6, cone(60, 90), 0, 0, f + 180)]
        path = route(p, hz + fury, (0.0, 4.0), t - 3.0, size=19, step=2.0)
        if path: break
    for h in hz: p.aoe(h[0], 46131, h[1], h[2], h[3], h[4], s=6.0, name="Orbital Omen", base=280)
    p.say_cast(t - 0.4, 46127, 4.0, f=f)
    for i, h in enumerate(fury): p.aoe(h[0], 46128 + i, h[1], 0, 0, h[4], s=5.0, name="Fire and Fury", base=300)
    follow(p, path or [])


def pull(p):
    r = p.r
    p.director(0.02, 0x01)
    p.zone(0.05, "floor", "outrect", 0, 0, 20.0, 20.0, d=361.7, why="fell off the edge")
    crown = lambda t: p.raid(t, 46086, 5.0, 360, "Crown of Arcadia")
    crown(10.6)
    axe = p.coin(); p.mark(14, "Raw Steel Trophy"); steel(p, 25.1, axe); p.move(33.1, BOSS, 0, 0)
    p.mark(36, "Trophy Weapons"); p.say_cast(38.4, 46102, 3.0); p.say_cast(48.2, 46103, 6.0); weapons(p, (50.4, 55.5, 60.6)); p.move(67.7, BOSS, 0, 0)
    p.mark(75, "Void Stardust"); p.say_cast(72.7, 46102, 3.0); p.say_cast(79.8, 46098, 4.0); cometites(p, (83.9, 85.9, 87.9)); sp = p.coin(); comet(p, 89.9, sp)
    p.say_cast(92.7, 46103, 2.5); weapons(p, (94.9, 100.0, 105.1)); p.move(107.0, BOSS, 0, 0); cometites(p, (110.2, 112.2, 114.2)); comet(p, 116.2, not sp); crown(122.2)
    p.mark(131, "Dance of Domination")
    p.move(130.4, BOSS, 0, 0); p.say_cast(134.6, 47035, 2.0); p.raid(141.3, 46111, 0, 200, "Dance of Domination")
    for i in range(5): p.raid(142.0 + 0.6 * i, 46113, 0, 60, "Dance of Domination")
    p.raid(145.5, 47082, 0, 260, "Dance of Domination")
    f = p.one([0, 90, 45, 135])
    for x in (-10, 10): p.aoe(150.7, 46112, rect(60, 10), *turn((x, -28), f), f + 180, s=5.0, name="Explosion", base=300)
    for pr, q in zip(PAIRS, ((0, -14), (0, 0), (0, 14), (17.6, 2))): p.stack(150.5, 46116, pr[0], pr, 6.0, name="Eye of the Hurricane", s=5.0, icon=161); p.camp(150.5, [(pr, turn(q, f) if f % 90 == 0 or q[0] == 0 else turn((18.5, 0), f))])
    steel(p, 163.8, not axe); p.move(171.8, BOSS, 0, 0)

    p.mark(174, "Ultimate Trophy Weapons")
    p.raid(178.9, 46117, 5.0, 330, "Charybdistopia"); p.say_cast(184.6, 47085, 3.0); p.say_cast(192.4, 47086, 5.0)
    six = p.mix(["axe", "scythe", "sword"]) + p.mix(["axe", "scythe", "sword"])
    weapons(p, [194.6 + 5.1 * i for i in range(6)], six); p.move(221.2, BOSS, 0, 0)
    for i, pr in enumerate((("T1", "D1"), ("T2", "D2"), ("H1", "D3"), ("H2", "D4"))):
        x, z = at(CARD[i], 13.0); m = p.enemy(214.0, f"MA{i}", 0x4AEF, "Maelstrom", x, z, CARD[i], until=227.5)
        p.F.info(46119, "Powerful Gust", 170, cone(60, 90), AimFirst=True); p.F.ranged["46119"] = dict(From="caster", Order=["near"], With=[], Shuffle=False)
        p.go(226.2, {pr[0]: at(CARD[i] - 3, 18.0), pr[1]: at(CARD[i], 4.5)}); p.E(226.3, "act", a=m, id=46119, x=0, z=0, f=0.0, on=pr[0], hits=[pr[0]])
    p.say_cast(227.3, 46120, 3.0); p.cast(238.4, 46121, 6.0); p.raid(240.4, 46122, 9.0, 400, "One and Only", by=p.helper(231.0, 240.6, 0, 0))
    p.mark(246, "Great Wall of Fire"); wall(p, 252.8)
    p.mark(262, "Orbital Omen"); omen(p, 275.2); p.move(285.0, BOSS, 0, 0)

    p.mark(288, "Meteorain")
    p.say_cast(292.1, 46132, 5.0)
    drops = p.mix(SUP[2:] + DPS); corners = p.mix([(-17, -17), (17, -17), (17, 17), (-17, 17), (0, -18), (0, 18)])
    for n, t in enumerate((300.1, 310.2, 320.2)):
        two = drops[2 * n:2 * n + 2]; where = corners[2 * n:2 * n + 2]
        p.icon(t - 7.0, two, 244)
        # A fireball down a line, the tank in front; two away with the meteors.
        d = p.one([a for a in (45, 135, 225, 315, 90, 270) if all(abs((deg(*w) - a + 180) % 360 - 180) > 35 for w in where)] or [90])
        rest = [s for s in ALL if s not in two and s not in TANKS]
        p.cast(t - 0.1, 46137, 5.0); p.stack(t, 46138, "T1" if n % 2 == 0 else "T2", TANKS + rest, shape=rect(60, 6), name="Fearsome Fireball", base=1200, by=BOSS)
        p.camp(t, [(TANKS, at(d, 6.5)), (rest, at(d, 11.0))])
        p.spread(t + 1.2, 46133, two, 4.0, name="Cosmic Kiss", base=190); p.go(t + 1.1, dict(zip(two, where)))
        for i, w in enumerate(where): p.enemy(t + 1.2, f"CO{n}{i}", 0x4AED, "Comet", *w, until=(t + 14.0 if n < 2 else 347.5) if not (n == 0 and i == 0) else 347.5)
        if n:
            s = p.one(TANKS); p.tether(t - 6.7, BOSS, s, 57, 5.7); p.buster(t - 0.9, 46134, 0, 700, "Foregone Fatality", on=s, icon=None)
            p.aoe(t + 3.8, 46136, circle(8), *corners[2 * n - 1], s=3.0, name="Explosion", base=250)
    p.buster(329.3, 46134, 0, 700, "Foregone Fatality", on="T1", icon=None)
    p.cast(330.1, 46137, 5.0); p.stack(330.2, 46138, "T2", ALL, shape=rect(60, 6), name="Fearsome Fireball", base=1200, by=BOSS); p.camp(330.1, [(TANKS, (6.5, 0)), (HEALS + DPS, (11, 0))])
    p.aoe(334.0, 46136, circle(8), *corners[3], s=3.0, name="Explosion", base=250)
    # Behind the last meteor for these: nothing here can block a blast yet, so they are only shown at what is left of them.
    p.say_cast(341.9, 46140, 7.0); w = corners[0]; p.camp(342.8, [(ALL, (w[0] * 1.08, w[1] * 1.08))], 347.0)
    for t in (344.0, 345.4, 346.8): p.raid(t, 46141, 0, 110, "Shockwave")

    p.mark(353, "Flatliner")
    p.cast(359.8, 46143, 4.0)
    p.push(361.8, 47760, 15.0, s=6.0, name="Flatliner", base=200)
    p.go(361.7, {s: ((-2.0 if s in G1 else 2.0), 0.25 * (G1 if s in G1 else G2).index(s)) for s in ALL}, 362.0, exact=True)
    p.zone(362.0, "wide", "outrect", 0, 0, 26.0, 20.0, d=117.0, why="fell off the edge"); p.zone(362.6, "gap", "rect", 0, 0, 6.0, 20.5, d=116.0, why="fell down the middle")
    west, east = list(G1), list(G2)
    sx = {**{s: -16 for s in west}, **{s: 16 for s in east}}
    p.director(362.0, 0x02)
    p.say_cast(375.9, 46144, 5.0)
    def towers(t, cross_=True, safe=None):
        nonlocal sx
        for side in (-16, 16):
            g = [s for s in ALL if sx[s] == side]; g = sorted(g, key=lambda s: s[0] != "T")
            for i, pr in enumerate((g[:2], g[2:])):
                z = -10 if i == 0 else 10; p.tower(t, 46148, side, z, 4.0, pr, s=10.0, name="Explosion", base=130, knock=23.0)
                if safe is None or side != safe: d = -1 if side > 0 else 1; p.go(t, {s: (side + 0.9 * d, z + 0.15 * k) for k, s in enumerate(pr)}, t + 0.25, exact=True)
                else: d = 1 if z < 0 else -1; p.go(t, {s: (side + 0.15 * k, z + 0.9 * d) for k, s in enumerate(pr)}, t + 0.25, exact=True)
        for s in ALL:
            if safe is None: sx[s] = -sx[s]
            else: sx[s] = safe
    towers(389.0)
    out = p.coin()      # the portals come in two pairs, one and then the other: 0x16 with 0x18, 0x17 with 0x19
    for t in (403.9, 436.0):
        p.cast(t - 1.0, 46150, 8.0)
        lanes = [-21, 11] if out == (t < 420) else [-11, 21]
        for x in lanes: k = {-21: 0x16, -11: 0x17, 11: 0x18, 21: 0x19}[x]; p.map(t - 8.0, k, 0x00200010); p.map(t + 1.0, k, 0x00080004)
        for x in lanes: p.aoe(t, 46146, rect(60, 10), x, -25, 180, name="Majestic Meteorain", base=280)
        for m in (3.9, 1.9, -0.2):
            for s in p.mix(ALL)[:3]: k = f"MM{int(t)}{int(m)}{s}"; p.drop(t - m - 3.05, k, s); p.aoe(t - m, 46145, circle(6), s=3.0, name="Majestic Meteor", mark=k, base=160)
        hot = [p.one([s for s in ALL if sx[s] < 0]), p.one([s for s in ALL if sx[s] > 0])]; p.icon(t - 9.0, hot, 244)
        p.aimed(t + 0.1, 46151, rect(60, 6), hot, name="Fire Breath", base=190)
        for side, x in ((-16, lanes[0]), (16, lanes[1])):
            keep = (-11 if x == -21 else -21) if side < 0 else (11 if x == 21 else 21)
            g = [s for s in ALL if sx[s] == side]
            h = next(s for s in g if s in hot)
            p.go(t, {h: (keep, -15)}); p.camp(t, [([s for s in g if s != h], (keep, 9))])
        if t < 420: towers(421.1)
    p.cast(445.3, 46152, 5.0)
    for side in (-16, 16):
        g = [s for s in ALL if sx[s] == side]; on = next((s for s in g if s in HEALS), g[0]); p.icon(440.0, on, 305)
        for n in range(5): p.stack(446.4 + 1.4 * n, 46153, on, g, 6.0, name="Massive Meteor", base=330)
        p.camp(446.3, [(g, (side, 0))], 452.2)
    safe = p.one([-16, 16]); towers(458.8, safe=safe)
    p.say_cast(459.1, p.one([46154, 46156, 46158, 46160]), 6.0)
    p.aoe(468.7, 46155 if safe > 0 else 46159, rect(20.5, 40), -5.5 if safe > 0 else 5.5, 0, 270 if safe > 0 else 90, s=9.0, name="Arcadion Avalanche", base=400)
    p.director(469.2, 0x08 if safe > 0 else 0x10); p.zone(469.6, "side", "rect", -safe, 0, 10.0, 20.5, d=9.6, why="that side is gone")
    p.camp(468.5, [(ALL, (safe, 0))]); p.camp(478.0, [(ALL, (8 if safe > 0 else -8, 0))], 479.5)
    p.zone(479.2, "again", "outrect", 0, 0, 20.0, 20.0, why="fell off the edge"); crown(479.4); p.director(479.4, 0x01)
    p.mark(484, "Great Wall of Fire 2"); wall(p, 490.7); omen(p, 513.1); crown(521.8)

    p.mark(527, "Ecliptic Stampede")
    p.move(527.0, BOSS, 0, 0); p.say_cast(534.1, 46162, 5.0)
    f = p.one([45, 135])
    for a in (f, f + 180): p.aoe(541.2, 46163, circle(20), *at(a, 24.0), s=6.0, name="Mammoth Meteor", base=320)
    prey = [p.one(HEALS), p.one(DPS)]; p.icon(535.5, prey, 30)
    others = [s for s in ALL if s not in prey]
    # The two hunted walk the edge, leaving fire behind them.
    for n in range(6):
        t = 541.2 + 3.0 * n
        for i, s in enumerate(prey):
            q = at(f + 90 + 180 * i + 24 * (n - 1), 18.5)
            p.spread(t, 46164, [s], 5.0, name="Atomic Impact", base=120); p.go(t, {s: q}); k = f"AI{n}{i}"; p.drop(t, k, s)
            p.zone(t + 1.0, f"fire{n}{i}", "circle", 0, 0, 5.0, d=12.0, kills=False, hurts=45, why="stood in the fire", mark=k); p.E(t + 0.5, "obj", a=f"0.0:AO{n}{i}", id=0x1EBF24, x=p.X(0), z=p.Z(0), at=f"mark:{k}"); p.E(t + 13.0, "unobj", a=f"0.0:AO{n}{i}")
    p.camp(541.0, [(others, (0, 0))])
    fo = [s for s in others if s not in TANKS]
    for i, tk in enumerate(TANKS): q = at(f + 90 * (2 * i) + 45, 9.0); p.tower(557.2, 46166, *q, 4.0, [tk], s=5.0, name="Cosmic Kiss", base=700); p.go(557.2, {tk: q})
    for i in range(2): q = at(f + 180 * i + 135, 9.0); p.tower(557.2, 46167, *q, 4.0, fo[2 * i:2 * i + 2], s=5.0, name="Weighty Impact", base=190); p.camp(557.2, [(fo[2 * i:2 * i + 2], q)])
    lines = p.mix(ALL)[:4]
    # Each drags a line out to a corner; then everyone else shares fireballs, two ways or four.
    for i, s in enumerate(lines):
        x, z = at(90 * i, 19.0); m = p.enemy(559.0, f"TY{i}", 0x4AEA, "The Tyrant", x, z, 90 * i + 180, until=568.0); p.tether(559.7, m, s, 57, 7.0)
        p.F.info(46169, "Majestic Meteowrath", 180, rect(60, 10), AimFirst=True); p.E(566.8, "act", a=m, id=46169, x=0, z=0, f=0.0, on=s, hits=[s])
        p.go(566.7, {s: at(90 * i + 45, 25.5)}, exact=True)
    p.camp(566.7, [([s for s in ALL if s not in lines], (0, 0))])
    two = p.coin(); p.cast(570.2, 47037 if two else 46170, 6.0)
    teams = ((G1, 270), (G2, 90)) if two else [(pr, 90 * i) for i, pr in enumerate(PAIRS)]
    for g, d in teams: p.stack(571.1, 47038 if two else 46171, g[0], g, shape=rect(60, 6), name="Fireball", base=640 if two else 330, by=BOSS); p.camp(571.1, [(g, at(d, 9.0))])
    crown(579.4); p.move(584.6, BOSS, 0, 0)

    p.mark(588, "Heartbreak Kick")
    for t, n in ((594.4, 5), (613.5, 6), (634.6, 7)):
        p.say_cast(t - 1.1, 46173, 5.0)
        for i in range(n): p.tower(t + 2.0 * i, 46174, 0, 0, 4.0, ALL, base=105, name="Heartbreak Kick", fail=60)
        p.camp(t - 0.1, [(ALL, (0, 1.5))], t + 2.0 * n - 1.6)
    p.mark(650, "Heartbreaker (enrage)")
    p.enrage(659.6, 46178, 8.0, after=46179)
