"""Pandora: the last phase of Futures Rewritten (Ultimate), on its own, from her first cast to the enrage.

Fulgent Blade, Paradise Regained, Polarizing Strikes, Pandora's Box; Fulgent Blade, Paradise Regained, Polarizing Strikes;
Fulgent Blade; Paradise Lost. Times, shapes and markers are the duty's (BossMod, and what replays of it show); every pull
rolls its own lines, towers and wings, and everyone's way through the lines is worked out (solve.py)."""
from lib import *

SEAM, LIGHTDOWN, DARKDOWN = 0x1EBBF7, 4164, 3323
LIGHT, DARK = (40307, 40308), (40118, 40309)      # a strip's first hit, and the rest
GLOW = 47      # the arena as it is for her
FIGHT = Fight("pandora", "Pandora (FRU P5)", 1238, 17839, "Pandora", 273.5, auto=0, hp=73.0, start=(0, 0), floors={GLOW: 1})
STRIP = rect(5, 80)


def rolls(r):
    """Three pairs of seams, one after the other: [[(foot, way its light goes), ...], ...]. Each pair crosses on a corner
    of the way through; the corners sit a quarter turn apart round a pocket seven yalms out."""
    k = 90 * r.randrange(4); mirror = r.choice([1, -1]); px, pz = r.choice([(0, 7), (0, -7), (7, 0), (-7, 0)]); out = []
    for (cx, cz), way in (((4.2, 10), 0), ((10, -4.2), 270), ((-4.2, -10), 180)):
        x, z = turn((cx, cz), -k); x, z = (x + px) * mirror, z + pz; pair = []; inward = r.random() < 0.5
        for j in (0, 1):
            d = (way - k - 225 * j) % 360 * mirror; n = at(d, 1.0); far = x * n[0] + z * n[1]
            if (far < 0) == (inward == (j == 0)): n, far = (-n[0], -n[1]), -far
            pair.append(((n[0] * far, n[1] * far), n))
        out.append(pair)
    return out


def blade(p, c, tag, extra=None):
    """c: when she starts casting. The raid is c + 6, the first strips c + 17.1, the stacks c + 32.95."""
    F = p.F; p.mark(c, "Fulgent Blade" + tag[1]); p.raid(c + 6.0, 40306, 6.0, 340, "Fulgent Blade")
    for _ in range(200):
        seams = rolls(p.r); strips = []
        for g, pair in enumerate(seams):
            for j, (foot, n) in enumerate(pair):
                for ids, s in ((LIGHT, 1), (DARK, -1)):
                    for h in range(9):
                        x, z = foot[0] + n[0] * s * 5 * h, foot[1] + n[1] * s * 5 * h
                        if abs(x * n[0] + z * n[1]) > 22.5: break
                        strips.append((c + 17.1 + 4.0 * g + 2.05 * h, ids[h > 0], x, z, deg(n[0] * s, n[1] * s), h))
        # Where the two parties stand for the stacks: her left and her right, clear of what rolls by just then.
        near = [(STRIP, x, z, f) for t, _, x, z, f, _ in strips if c + 32.3 < t < c + 33.7]
        ok = lambda x, z: not any(inside(s, a, b, f, x, z, 0.9) for s, a, b, f in near)
        best = [min(((abs(z + 1.0) + abs(abs(x) - 5.0), (x * w, z)) for x in (4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 8.0, 9.0) for z in [q * 0.5 for q in range(-12, 13)] if ok(x * w, z)), default=None) for w in (-1, 1)]
        if all(best): break
    west, east = best[0][1], best[1][1]
    for g, pair in enumerate(seams):
        for j, (foot, n) in enumerate(pair):
            a = f"0.0:SE{tag}{g}{j}"; rot = int((math.atan2(n[0], n[1]) + math.pi) / (2 * math.pi) * 65535) or 1
            p.E(c + 0.05, "obj", a=a, id=SEAM, x=p.X(foot[0]), z=p.Z(foot[1]), rot=rot, ev=0x800375BF, tl=4, tgt=5, val=(0x40 + 2 * g + j) << 16 | 3)
            for t, beat in ((c + 7.95, 0x00010002), (c + 9.95 + 4 * g, 0x00200010), (c + 17.0 + 4 * g, 0x00040008)): p.E(t, "state", a=a, val=beat)
            p.E(c + 19.25 + 4 * g, "unobj", a=a)
    for t, aid, x, z, f, h in strips:
        n = len(p.ev); p.aoe(t, aid, STRIP, x, z, f, s=0 if h else 7.0, name="The Path of Light" if aid in LIGHT else "The Path of Darkness", base=1500, dd=False)
        for e in p.ev[n:]:
            if e["k"] == "cast": e["od"] = 5.0      # the marker only shows for the last two seconds
    for t in (9.85, 13.05, 16.2, 19.3, 22.45): swing(p, c + t)
    p.cast(c + 32.85, 40310, 8.0)
    for g, q, aid in ((G1, west, 40311), (G2, east, 40312)):
        p.stack(c + 32.95, aid, p.one(g), g, 4.0, base=720, name="Akh Morn"); p.camp(c + 32.6, [(g, q)], c + 33.1, exact=True)
    if extra: extra(p, c, strips, west, east)
    else: p.solve(c + 16.5, c + 34.5)


def swing(p, t):
    """Her own swing does nothing; a helper strikes both tanks."""
    p.show(t - 0.7, 40114); p.F.info(40115, "", 140, SINGLE, Auto=True)
    for s in TANKS: p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0), id=40115, x=0, z=0, f=0.0, on=s, hits=[s])


def paradise(p, c, first, tag):
    """c: when she starts casting. first: the tank who has her."""
    F = p.F; other = "T2" if first == "T1" else "T1"; p.mark(c, "Paradise Regained" + tag[1]); p.say_cast(c + 4.0, 40319, 4.0)
    turned = p.r.randrange(3); one = 180 + 120 * turned; flip = p.one([1, -1]); two, three = one + 120 * flip, one - 120 * flip      # compass
    slot = lambda d: {180: 53, 300: 51, 60: 52}[d % 360]
    F.info(40320, "Explosion", 340, circle(3, Centre="caster"), Split=True); F.soaks["40320"] = dict(Assigned=True, Count=2, Max=2, Unsoaked=400.0)
    pairs = (HEALS, MELEE, RANGED)
    for k, (d, g) in enumerate(zip((one, two, three), pairs)):
        show, hit = c + 4.7 + 3.5 * k, c + 14.4 + 3.5 * k; x, z = at(d, 7.0); i = slot(d)
        p.map(show, i, 0x00020001); p.map(show, i - 3, 0x00010004); p.map(hit, i, 0x00080004)
        p.E(hit, "act", one=True, a=p.helper(hit - 0.3, hit, x, z), id=40320, x=p.X(x), z=p.Z(z), f=0.0, hits=list(g), gives=p.g(g[0], [(VULN, 6.96)]))
    # ---- the wings: dark sweeps her right and takes the nearest, light her left and takes the furthest
    dark = p.coin(); bar = 40233 if dark else 40313; F.info(bar, "Wings Dark and Light", 0, dict(Kind="none"), AimFirst=True, Voke=True)
    p.E(c + 7.0, "state", a=BOSS, model=4); p.cast(c + 14.0, bar, 6.9, on="MT"); p.E(c + 19.0, "state", a=BOSS, model=0)
    F.info(40315, "Wings Dark and Light: dark", 900, cone(60, 240), AimFirst=True, Skew=60.0); F.info(40314, "Wings Dark and Light: light", 900, cone(60, 240), AimFirst=True, Skew=-60.0)
    for aid, way in ((39880, "near"), (39879, "far")): F.info(aid, "Wings Dark and Light: " + ("dark" if way == "near" else "light"), 700, circle(4, Centre="target")); F.ranged[str(aid)] = dict(From="caster", Order=[way], With=[], Shuffle=False)
    for k, (tank, bait, black) in enumerate(((first, other, dark), (other, first, not dark))):
        t = c + 14.4 + 3.7 * k; way = "near" if black else "far"
        p.E(c + 7.0 if k == 0 else c + 15.7, "leash", a=BOSS, id=1 if black else 2, pick=way, d=8.2 if k == 0 else 3.6)
        p.E(t, "act", one=True, a=BOSS, id=40315 if black else 40314, x=0, z=0, f=0.0, on=tank if k == 0 else "MT", hits=[tank])
        p.E(t + 0.8, "act", one=True, a=p.helper(t + 0.4, t + 0.8, 0, 0), id=39880 if black else 39879, x=0, z=0, f=0.0, on=bait, hits=[bait])
    # ---- first the south (the first tower) is left clear, then the north
    here = lambda d, r: at(one + d, r); s1 = 120 if dark else -120
    ways = {first: here(s1, 7.0), other: here(0, 2.0) if dark else here(-45, 12.0)}
    ways.update({s: here(12 * w, 8.6 if dark else 7.6) for s, w in zip(HEALS, (-1, 1))})
    for g, w in ((MELEE, flip), (RANGED, -flip)): ways.update({s: here(w * (28 + 9 * i), 8.2 if dark else 6.0) for i, s in enumerate(g)})
    p.E(c + 14.0, "turn", a=BOSS, f=(one + s1) % 360.0); p.go(c + 14.1, ways, c + 15.35, exact=True)
    s2 = 60 if dark else -60      # the other wing now
    ways = {other: here(s2, 7.0), first: here(180, 12.0) if dark else here(180, 2.0)}
    ways.update({s: here(180 + 14 * w, 3.0 if dark else 8.6) for s, w in zip(HEALS, (-1, 1))})
    for g, d in ((MELEE, 120 * flip), (RANGED, -120 * flip)):
        q = here(d, 7.0); n = here(d + (90 if d > 0 else -90), 1.0); ways.update({s: (q[0] + n[0] * (1.5 + 0.8 * i), q[1] + n[1] * (1.5 + 0.8 * i)) for i, s in enumerate(g)})
    p.E(c + 17.8, "turn", a=BOSS, f=(one + s2) % 360.0); p.go(c + 17.6, ways, c + 19.0, exact=True); p.go(c + 21.2, {s: ways[s] for s in RANGED}, c + 21.6, exact=True)
    p.E(c + 21.6, "front", f=0.0); p.E(c + 21.7, "turn", a=BOSS, f=0.0)
    return other


def strikes(p, c):
    """c: when the first two lines go. Light to the west of her, dark to the east; whoever is in front changes sides."""
    F = p.F; p.mark(c - 6.5, "Polarizing Strikes"); p.cast(c - 0.1, 40316, 6.5)
    for aid, name in ((40317, "Cruel Path of Light"), (40318, "Cruel Path of Darkness")):
        F.info(aid, name, 560, rect(60, 6), AimFirst=True, Split=True); F.ranged[str(aid)] = dict(From="caster", Order=["near"], With=[], Shuffle=False)
    side = {**{s: -1 for s in G1}, **{s: 1 for s in G2}}; step = {s: (-0.8 + 0.8 * i, 0.5 * (i % 2)) for i, s in enumerate(["T1", "H1", "D1", "D3"])}; step.update({b: step[a] for a, b in zip(G1, G2)})
    for r, lead in enumerate((TANKS, MELEE, RANGED, HEALS)):
        t = c + 4.6 * r; front = {side[s]: s for s in lead}; where = {}
        for s in ALL:
            w = side[s]; x, z = at(180 - 45 * w, 5.0 if s in lead else 8.8)
            if s not in lead: a = step[s]; x, z = x + a[0] * 0.7, z + a[0] * w * 0.7 + a[1]
            where[s] = (x, z)
        p.go(t - 0.3, where, t + 0.12, exact=True)
        for w, aid, down, again in ((-1, 40317, LIGHTDOWN, 40119), (1, 40318, DARKDOWN, 40120)):
            g = [s for s in ALL if side[s] == w]; key = f"PS{int(c)}{r}{w}"
            p.E(t, "act", one=True, a=p.helper(t - 0.5, t, 0, 0), id=aid, x=0, z=0, f=0.0, on=front[w], hits=[front[w]] + [s for s in g if s != front[w]], pick="west" if w < 0 else "east", keep=key, bane=down, front=down, frontFor=15.95)
            p.aoe(t + 2.6, again, rect(60, 6), 0, 0, 180 - 45 * w, name="Cruel Path of " + ("Light" if w < 0 else "Darkness"), base=1500, like=key, dd=False)
        if r < 3: p.cast(t + 4.5, 40234, 2.5)
        p.go(t + 2.35, {s: (1.4 * ((i % 4) - 1.5), 8.6 + 1.2 * (i // 4)) for i, s in enumerate(ALL)}, t + 2.75, exact=True)
        for s in lead: side[s] *= -1


def pull(p, extra=None):
    F = p.F; p.E(0.02, "weather", id=108, d=0.0)
    swing(p, 3.2)
    blade(p, 5.3, "A ", extra)
    tank = paradise(p, 42.4, "T1", "A "); strikes(p, 78.0)
    # ---- the box: only a tank's limit break keeps anyone alive
    p.mark(98, "Pandora's Box"); p.E(100.2, "lbfull"); p.cast(112.2, 40326, 12.0); p.E(109.6, "lb"); F.info(40326, "Pandora's Box", 1000, circle(100, Centre="caster")); p.E(112.2, "act", a=BOSS, id=40326, x=0, z=0, f=0.0)
    p.camp(110.0, [(ALL, (0, 4))], 112.5)
    blade(p, 118.4, "B 2", extra); paradise(p, 159.7, tank, "B 2"); strikes(p, 190.0)
    blade(p, 209.0, "C 3", extra)
    p.mark(250.3, "Paradise Lost (enrage)"); p.E(258.0, "lbfull"); p.cast(262.3, 40327, 12.0)
    F.info(40328, "Paradise Lost (enrage)", 9999, circle(100, Centre="caster"), Percent=9999.0, TankPercent=9999.0); p.show(262.3, 40327)
    h = p.helper(250.4, 271.8, 0, 0); p.E(250.4, "cast", a=h, id=40328, s=21.4, f=0.0); p.E(271.8, "act", a=h, id=40328, x=0, z=0, f=0.0)
