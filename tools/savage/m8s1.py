"""AAC Cruiserweight M4 (Savage), first half: Howling Blade."""
from lib import *

FIGHT = Fight("m8s1", "M8S Part 1 - Howling Blade", 1263, 0x4727, "Howling Blade", 404.0, radius=12.0, auto=42222, start=(0, 0))
C = 106.8        # the pack is put down about here: everything after it comes that much sooner than the longest it can last


def fangs(p, t):
    """A cross, and either close with pairs or far with everyone apart."""
    wind, cards = p.coin(), p.coin()
    p.cast(t, {(1, 1): 41885, (1, 0): 41886, (0, 1): 41889, (0, 0): 41890}[(int(wind), int(cards))], 6.0)
    a = 0 if cards else 45
    p.F.info({(1, 1): 41885, (1, 0): 41886, (0, 1): 41889, (0, 0): 41890}[(int(wind), int(cards))], "Fang", 300, cross(15, 6))
    p.ev[-1]["f"] = float(a)
    p.E(t, "act", a=BOSS, id={(1, 1): 41885, (1, 0): 41886, (0, 1): 41889, (0, 0): 41890}[(int(wind), int(cards))], x=0, z=0, f=float(a), gives=[["T1", DDOWN, 20.0, 0]])
    if wind:
        p.aoe(t, 41887, donut(8, 20), s=6.0, name="Windfang", base=300)
        for i, pr in enumerate(PAIRS): p.stack(t + 0.1, 41888, pr[0], pr, shape=cone(40, 25), name="Windfang", base=360)
        p.camp(t, [(pr, at(a + 45 + 90 * i, 6.0)) for i, pr in enumerate(PAIRS)], exact=True)
    else:
        p.aoe(t, 41904, circle(9), s=6.0, name="Stonefang", base=300)
        p.aimed(t + 0.1, 41905, cone(40, 25), ALL, name="Stonefang", base=180)
        p.go(t, {s: at(a + 22.5 + 45 * i, 10.8) for i, s in enumerate(RING[:4] + RING[4:])}, exact=True)


def reign(p, t):
    """He and his shadows leap about, he lands at the edge, and it is close or far from there: tanks one side each, the
    party two and two behind him or across the room. t: the leaps."""
    near = p.coin()
    p.say_cast(t - 3.4, p.one([43281, 43282]) if near else p.one([43283, 43284]), 5.1)
    a = p.r.randrange(0, 360, 45)
    for i in range(3):
        x, z = at(a + 90 + 60 * i + 30, 7.5)
        p.aoe(t, 43308 + i, circle(6), x, z, s=6.7, name="Wolves' Reign", base=230)
    x, z = at(a, 7.5)
    p.aoe(t + 0.1, 43312 if near else 43313, circle(6), x, z, s=7.0, name="Wolves' Reign", base=230)
    p.move(t, BOSS, *at(a + 180, 9.0), a)
    p.say_cast(t + 1.0, 41880, 1.0, f=a)
    ox, oz = at(a + 180, 11.0)
    p.aoe(t + 1.6, 43369, rect(28, 10), ox, oz, a, s=1.5, name="Wolves' Reign", base=230)
    p.move(t + 1.6, BOSS, x, z, a + 180)
    p.say_cast(t + 3.0, 41881 if near else 41882, 1.0, f=a + 180)
    face = a + 180
    w = t + 3.5
    leaps = [(circle(6), *at(a + 120 + 60 * i, 7.5), 0) for i in range(3)] + [(circle(6), x, z, 0), (rect(28, 10), ox, oz, a)]
    if near: p.aoe(w, 42929, cone(40, 120), x, z, face, s=1.5, name="Wolves' Reign", base=300)
    else: p.aoe(w, 42930, circle(14), x, z, s=1.5, name="Wolves' Reign", base=300)
    def off(d, r): u, v = at(face + d, r); return (x + u, z + v)
    td, tr, pd, pr = (78, 6.0, 142, 3.8) if near else (53, 14.4, 12, 18.0)
    # Out of the leaps' way as near as can be to where each will have to be next.
    for g, d, r_ in ((["T1"], -td, tr), (["T2"], td, tr), (["H1", "D1", "D3"], -pd, pr), (["H2", "D2", "D4"], pd, pr)): p.camp(t + 1.5, [(g, clear(leaps, off(d, r_), 11.2, grow=0.7))], t + 1.7)
    p.aimed(w + 0.1, 41883, cone(40, 60), TANKS, x, z, name="Reign's End", base=700)
    p.go(w, {"T1": off(-td, tr), "T2": off(td, tr)}, exact=True)
    for g, d in ((["H1", "D1", "D3"], -pd), (["H2", "D2", "D4"], pd)):
        p.stack(w + 0.1, 41884, g[0], g, shape=cone(40, 30), name="Sovereign Scar", base=430, by=p.helper(w - 0.4, w + 0.1, x, z)); p.camp(w, [(g, off(d, pr))], exact=True)
    p.move(w + 4.0, BOSS, 0, 0)


def tremors(p, t):
    on = p.one(HEALS); p.icon(t - 5.9, on, 316); p.say_cast(t - 0.9, 41913, 5.0)
    for i in range(8): p.stack(t + 1.02 * i, 41915, on, ALL, 6.0, name="Tracking Tremors", base=430)
    p.camp(t - 0.1, [(ALL, (0, 4))], t + 7.3)


def divide(p, t):
    p.icon(t - 5, "T1", 598)
    p.F.info(41944, "Great Divide", 1900, rect(60, 6), Split=True, AimFirst=True, Share="tanks")
    p.cast(t, 41944, 5.0, on="T1"); p.E(t, "act", a=BOSS, id=41944, x=0, z=0, f=0.0, on="T1", hits=["T1", "T2"])
    p.camp(t, [(TANKS, (0, -7)), (HEALS + DPS, (0, 7))])


def heavens(p, t, spots4, both):
    """Half the party together, the other half apart."""
    together, apart = p.role()
    p.icon(t - 5, together[2] if together is SUP else together[0], 93); p.icon(t - 5, apart, 139)
    p.stack(t, 41920, together[-1], together, 6.0, name="Heavensearth", base=640); p.camp(t, [(together, both)], exact=True)
    p.spread(t, 41919, apart, 6.0, name="Suspended Stone", base=180); p.go(t, dict(zip(apart, spots4)), exact=True)


def apart_from(hz, r=11.0):
    """Four a good way from each other and one spot for four, all clear of what is coming."""
    for near in range(0, 360, 10):
        g = clear(hz, at(near, 9.0), 11.2, grow=0.8)
        four, ok = [], True
        for k in range(4):
            q = clear(hz, at(near + 95 + 57 * k, 11.0), 11.2, grow=0.8, apart=(four + [g], 6.6))
            if any(math.hypot(q[0] - a, q[1] - b) < 6.5 for a, b in four + [g]): ok = False
            four.append(q)
        if ok: return four, g
    return four, g


def pull(p):
    r = p.r
    raid = lambda t, b=350: (p.say_cast(t - 2.4, 41946, 1.6), p.raid(t, 42831, 0, b, "Extraplanar Pursuit"))
    raid(14.7)
    p.mark(22, "Stonefang / Windfang"); fangs(p, 29.5)
    p.mark(34, "Wolves' Reign"); reign(p, 43.0); raid(52.5)

    p.mark(59, "Millennial Decay")
    p.raid(66.0, 41906, 5.0, 350, "Millennial Decay")
    a, way = r.randrange(0, 360, 12), p.one([1, -1])
    lines = [(t, rect(40, 8), *at(a + way * 144 * i, 16.0), a + way * 144 * i + 180) for i, t in enumerate((78.2, 80.1, 82.1, 84.3, 86.3))]
    for i, (t, sh, x, z, f) in enumerate(lines):
        w = p.enemy(68.0, f"WD{i}", 0x472A, "Wolf of Wind", x, z, f, until=97.0)
        p.aoe(t, 41908, sh, x, z, f, s=8.0, by=w, name="Breath of Decay", base=230)
    p.say_cast(76.8, 41911, 5.0); p.push(76.8, 41912, 8.0, s=5.0, name="Aero III", base=0)
    first, second = p.role()
    for t, four, ls in ((78.6, first, lines[0:2]), (83.7, second, lines[2:4])):
        q = [at(a + 45 + 90 * i, 10.0) for i in range(4)] if t < 80 else fan([l[1:] for l in ls], 10.6, 4, start=a + 36)
        p.icon(t - 5, four, 376)
        p.spread(t, 41907, four, 5.0, name="Gust", base=170); p.go(t, dict(zip(four, q)))
        rest = [s for s in ALL if s not in four]
        if t < 80:
            # Thrown out from the middle, each straight to where they will be.
            p.go(76.7, {**{s: at(a + 45 + 90 * i, 1.8) for i, s in enumerate(four)}, **{s: at(a + (90 if i < 2 else 270), 1.8) for i, s in enumerate(rest)}}, 77.0, exact=True)
            p.camp(t, [(rest[:2], at(a + 90, 9.8)), (rest[2:], at(a + 270, 9.8))])
        else: p.camp(t, [(rest, clear([l[1:] for l in ls], (0, 0), 11.0, apart=(q, 6.0)))])
    p.say_cast(92.4, 41911, 5.0); p.push(92.4, 41912, 8.0, s=5.0, name="Aero III", base=0)
    soak, teth = p.role(); b = p.one([0, 45])
    p.go(92.3, {**{s: at(b + 90 * i, 1.5) for i, s in enumerate(soak)}, **{s: at(b + 45 + 90 * i, 1.5) for i, s in enumerate(teth)}}, 92.6, exact=True)
    for i, s in enumerate(soak): x, z = at(b + 90 * i, 9.0); p.tower(94.5, 41910, x, z, 2.0, [s], s=7.0, name="Prowling Gale"); p.go(94.4, {s: (x, z)}, 94.7, exact=True)
    for i, s in enumerate(teth):
        p.tether(88.5, f"0.0:WD{i}", s, 1, 6.0); d = b + 45 + 90 * i
        p.aimed(94.6, 41909, cone(40, 30), [s], *at(d + 180, 0.5), name="Winds of Decay", base=180); p.go(94.4, {s: at(d, 10.5)}, 94.8, exact=True)
    tremors(p, 101.3); raid(114.3)
    p.mark(117, "Great Divide"); divide(p, 123.2)

    p.mark(132, "Terrestrial Titans")
    p.say_cast(137.9, 41924, 4.0)
    for _ in range(300):
        base = r.randrange(0, 360, 6); dirs = [r.choice([90, -90, 144, -144]) for _ in range(5)]
        pil = [(*at(base + 72 * i, 8.0), base + 72 * i + dirs[i]) for i in range(5)]
        hz = [(rect(30, 10), x, z, f) for x, z, f in pil]
        cx = [(cross(21, 7), *at(base + 36, 10.0), base + 36 + 45)]
        q = clear(hz + cx, (0, 0), 10.8, grow=0.9)
        if not any(inside(s, x, z, f, *q, 0.8) for s, x, z, f in hz + cx): break
    for i, (x, z, f) in enumerate(pil):
        p.aoe(137.95, 41925, circle(5), x, z, s=4.0, name="Terrestrial Titans", base=230)
        p.aoe(152.9, 41926, rect(30, 10), x, z, f, s=8.0, name="Towerfall", base=300)
    p.raid(145.1, 42833, 4.0, 340, "Titanic Pursuit")
    g = p.enemy(146.5, "GFX", 0x472D, "Gleaming Fang", cx[0][1], cx[0][2], 0, until=154.0); p.aoe(152.9, 41943, cross(21, 7), 0, 0, cx[0][3], s=4.0, by=g, name="Fanged Crossing", base=300)
    p.camp(152.7, [(ALL, q)])
    reign(p, 162.2)

    p.mark(172, "Tactical Pack")
    p.move(172.4, BOSS, 0, -9); p.say_cast(177.7, 41928, 3.0); p.target(179.7, False)
    p.raid(186.8, 41949, 0, 330, "Howling Havoc")
    p.map(181.7, 1, 0x00200010); p.map(187.3, 1, 0x00020001); p.map(237.0, 1, 0x00080004); p.zone(187.4, "middle", "circle", 0, 0, 8.0, d=49.4, why="fell through the middle")
    wind = p.enemy(181.0, "PW", 0x472B, "Wolf of Wind", -9, 0, 90, until=249.0, hp=8.5, add=True)
    stone = p.enemy(181.0, "PS", 0x4731, "Wolf of Stone", 9, 0, 270, until=249.0, hp=8.5, add=True)
    p.cast(186.8, 41947, 5.0, by=wind); p.cast(186.8, 41948, 5.0, by=stone)
    p.status(188.0, G1, 4389, 60.0); p.status(188.0, G2, 4390, 60.0)
    pairs = list(zip(p.mix([s for s in G1 if s != "T1"]), p.mix([s for s in G2 if s != "T2"])))
    # Round the hole: everyone keeps to their wolf's side of it, and stays there.
    p.go(187.2, {"T1": (-8.5, -7.5), "T2": (8.5, -7.5)}, 191.9); p.camp(187.2, [(G1[1:], (-11, -0.4)), (G2[1:], (11, -0.4))], 191.9)
    for n, t in enumerate((196.9, 210.8, 224.8)):
        l, m = pairs[n]; stay = (205.8, 219.8, 236.8)[n]
        p.cast(t, 41932, 5.0, by=wind, f=90); p.cast(t, 41932, 5.0, by=stone, f=270)
        p.tether(t - 5, wind, m, 336, 5.2); p.tether(t - 5, stone, l, 335, 5.2)
        p.aimed(t + 0.1, 41933, cone(40, 90), ["T1"], by=wind, name="Alpha Wind", base=620); p.aimed(t + 0.1, 41954, cone(40, 90), ["T2"], by=stone, name="Alpha Stone", base=620)
        p.aimed(t + 0.2, 41935, rect(40, 6), [l], by=wind, name="Stalking Wind", base=180); p.aimed(t + 0.2, 41956, rect(40, 6), [m], by=stone, name="Stalking Stone", base=180)
        p.go(t, {"T1": (-8.5, -7.5), "T2": (8.5, -7.5), l: (-1.5, 11), m: (4.5, 10.5)}, stay)
        p.camp(t, [([s for s in G1 if s not in ("T1", l)], (-11, -0.4)), ([s for s in G2 if s not in ("T2", m)], (11, -0.4))], stay)
        p.raid(t + 6.0, 41967 if n % 2 else 41968, 0, 220, "Surge", by=wind)
    for t, aid, b in ((356.8, 42825, 50), (356.9, 42826, 50), (357.2, 42827, 50), (359.2, 43518, 90), (360.4, 41931, 260)): p.raid(t - C, aid, 0, b, "Ravenous Saber")
    p.move(248.5, BOSS, 0, 0); p.target(256.5, True)

    def charges(t, f, n=2):
        out = []
        for i in range(n): out.append((rect(30, 6), *at(f + 90 * i, 15.0), f + 90 * i + 180))
        for i, (s, x, z, g) in enumerate(out):
            fang = p.enemy(t - 5.0, f"GF{int(t * 10)}{i}", 0x472C, "Gleaming Fang", x, z, g, until=t + 1.6); p.move(t, fang, -x, -z, g)      # there, and across
            p.aoe(t, 41942, s, x, z, g, s=4.0, name="Fanged Charge", base=230)
        return out
    p.mark(369 - C, "Terrestrial Rage")
    p.show(372.9 - C, 42187); p.say_cast(377.9 - C, 41918, 3.0)
    f = r.randrange(0, 360, 15); charges(384.9 - C, f); charges(387.4 - C, f + 45)
    heavens(p, 386.2 - C, [at(f + 22.5 + 90 * i, 11.0) for i in range(4)], at(f + 67.5, 11.0))
    p.say_cast(387.0 - C, 41916, 3.0); p.target(388.3 - C, False); p.target(395.2 - C, True)
    f = r.randrange(0, 72, 6)
    sh = [(rect(40, 8), *at(f + 72 * i, 12.0), f + 72 * i + 210) for i in range(5)]      # past the middle, not over it
    for i, (s, x, z, d) in enumerate(sh):
        k = p.enemy(387.6 - C, f"SH{i}", 0x4728, "Howling Blade's shadow", x, z, d, until=393.0 - C); p.aoe(391.5 - C, 41917, s, x, z, d, s=2.0, by=k, name="Shadowchase", base=230)
    p.camp(391.4 - C, [(ALL, (0, 0))], 391.7 - C, exact=True)
    four, g = apart_from([]); heavens(p, 393.8 - C, four, g)
    f = p.one([0, 45, 90, 135])
    for x in ((-8, 8) if p.coin() else (-4, 4)):
        q = turn((x, -14), f); p.aoe(397.9 - C, 42890, rect(40, 8), *q, f + 180, s=2.5, name="Roaring Wind", base=230)
    reign(p, 405.8 - C)
    f = r.randrange(0, 180, 15)
    for x in (-9, 0, 9): q = turn((x, -14), f); p.aoe(412.1 - C, 42894, rect(40, 6), *q, f + 180, s=2.5, name="Weal of Stone", base=230)
    divide(p, 422.5 - C)

    p.mark(432 - C, "Beckon Moonlight")
    p.say_cast(436.7 - C, 41921, 3.0)
    for _ in range(200):
        start, step = r.choice([0, 90, 180, 270]), p.one([90, 270])
        hz = []
        for i, t in enumerate((450.7, 452.7, 454.7, 456.7)):
            d = start + step * i; right = p.coin(); x, z = at(d, 12.0)
            q = at(d + 180 + (90 if right else -90), 10.0)
            hz.append((t - C, rect(40, 20), x + q[0], z + q[1], d + 180, right, d))
        path = route(p, [h[:5] for h in hz], (0.0, 4.0), 449.3 - C, step=1.5, grow=0.8)
        if path: break
    for i, (t, s, x, z, d, right, o) in enumerate(hz):
        k = p.enemy(437.5 - C + i, f"MS{i}", 0x4729, "Moonlit Shadow", *at(o, 12.0), d, until=t + 1.0); p.show(438.7 - C + i, 41952 if right else 41953, by=k, f=d)
        p.aoe(t, 41922 if right else 41923, s, x, z, d, s=9.0, name="Moonbeam's Bite", base=300)
    p.say_cast(443.7 - C, 41918, 3.0)
    # All of it on the side the first bite leaves.
    ok = hz[0][6] + 180 + (270 if hz[0][5] else 90)
    charges(449.2 - C, ok + 45); heavens(p, 449.3 - C, [at(ok + d, 11.0) for d in (-75, -25, 25, 75)], at(ok, 4.8))
    follow(p, path or [])
    four, g = apart_from([]); heavens(p, 458.9 - C, four, g)
    f = r.randrange(0, 180, 15)
    for x in (-9, 0, 9): q = turn((x, -14), f); p.aoe(461.9 - C, 42898, rect(40, 6), *q, f + 180, s=2.5, name="Weal of Stone", base=230)
    fangs(p, 466.8 - C); tremors(p, 476.7 - C); raid(489.7 - C); raid(504.5 - C)
    p.mark(500 - C, "Extraplanar Feast (enrage)")
    p.enrage(509.2 - C, 41969, 4.0)
