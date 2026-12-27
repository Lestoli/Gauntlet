"""The Epic of Alexander (Ultimate), whole: Living Liquid, the limit cut and the two robots, Alexander Prime, the adds, Perfect Alexander.

When things happen: cactbot's timeline and BossMod's states. Shapes and who takes what: BossMod's modules. The limit cut and
Wormhole Formation, and what the arena is dressed in: the simulator's own scenarios of those two, taken from recordings.
Perfect Alexander's copies, trines and prisons, Temporal Stasis: Splatoon's scripts for this duty. What none of them say is
guessed and is listed in NOTES.md. Each phase's clock is its own.
"""
from lib import *

NISI, JUDGED = [2222, 2223, 2137, 2138], [2224, 2225, 2139, 2140]
THROTTLE, WATER, THUNDER, FROZEN, ASSAULT, SHARED, ARREST, RESTRAIN, CODEX, PRISON = 700, 2142, 2143, 1119, 1121, 1122, 1123, 1124, 2146, 2165
PHYS, MAGIC = 695, 1138
BUGS = [dict(Status=n, Action=0, Seconds=38.0, Touch=1.3, Linger=0.3, Clash=1.0, Not=[m for m in NISI if m != n], Why="Final Decree Nisi") for n in NISI]
FIGHT = Fight("tea", "The Epic of Alexander (Ultimate)", 887, 0x2C47, "Living Liquid", 146.0, radius=20.0, auto=18808, start=(0, 0), auto_base=150, bugs=BUGS, cleanse=[THROTTLE], floors={i + 1: s for i, s in enumerate((1, 4, 1, 4, 4, 4, 4))})
HAND, RAGE, DOLL, EMBOLUS, JUSTICE, CHAKRAM, CHASER, SHIELD, SPHERE, SHANOA, HEART, PRIME, CRYSTAL, PERFECT, FATE, GAOL = 0x2C48, 0x2C49, 0x2C4A, 0x2C4B, 0x2C4C, 0x2C4D, 0x2C4E, 0x2C4F, 0x2C50, 0x2C51, 0x2C52, 0x2C53, 0x2C54, 0x2C55, 0x2C56, 0x2C81
FULL = circle(100.0, Centre="caster")
FLOORS = [(0x7C86C6, 0x7C5C3E), (0x7C86C8, 0x7C5C3F), (0x7C86C9, 0x7C5C40), (0x7C86CA, 0x7C5C41), (0x7C86CB, 0x7C5C42), (0x7C86CC, 0x7C5C43), (0x7C86CD, 0x7C5C44), (0x7C86CE, 0x7C5C45)]
AIM = 18809      # nothing seen or felt: only where somebody stood as a cone was aimed at them


def dress(p, sky, prime=False):
    """The room: its sky, the arena's own eight pieces, and Alexander Prime's floor from Temporal Stasis on."""
    p.sky(0.0, sky, 0.0)
    for i, (l, g) in enumerate(FLOORS): p.E(0.0, "obj", a=f"0.0:FL{i + 1}", id=2007457, x=p.X(0), z=p.Z(0), lay=l, gim=g, tl=4, tgt=5)
    if prime: p.map(0.0, 2, 0x00010001); p.director(0.0, 0x0, 0x40000007)


def must(p, t, n, who, text, on=None, s=None, sid=None, both=False): p.E(t, "must", n=n, hits=list(who), text=text, on=on, s=s, id=sid, v=both or None)
def step(p, t, spots, moving, d=2.0):
    """Ordained Motion or Stillness, judged at t: everyone on the move through it, or on their spot well before and after."""
    must(p, t, "moving" if moving else "still", ALL, "stood still in Ordained Motion" if moving else "moved in Ordained Stillness")
    if moving:
        a = {s: (x - d, z) for s, (x, z) in spots.items()}; b = {s: (x + d, z) for s, (x, z) in spots.items()}
        p.go(t - 0.35, a, t - 0.3, exact=True); p.go(t + 0.55, b, t + 0.75, exact=True)
    else: p.go(t - 1.2, spots, t + 0.9, exact=True)
def around(c, r=1.2, seats=ALL): return {s: (c[0] + at(360 / len(seats) * i, r)[0], c[1] + at(360 / len(seats) * i, r)[1]) for i, s in enumerate(seats)}


def unwind(p, rings, passes=()):
    """Places in a ring are anybody's: each takes the one that has nobody crossing anybody on the way (they are not to touch)."""
    import itertools
    taken = set(); times = sorted({q[0] for q in p.spots})
    for by in times:
        for t, pairs, places in passes:
            if t != by: continue
            def was_(seat): return tuple(max((o for o in p.spots if o[2] == seat and o[0] < by - 0.01), key=lambda o: o[0])[3:5])
            w = {s: was_(s) for two in pairs for s in two}; d2 = lambda s, x, z: (x - w[s][0]) ** 2 + (z - w[s][1]) ** 2
            best = min(itertools.permutations(places), key=lambda o: sum(min(d2(g, x - 0.4, z) + d2(r, x + 0.4, z), d2(g, x + 0.4, z) + d2(r, x - 0.4, z)) for (g, r), (x, z) in zip(pairs, o)))
            for (g, r), (x, z) in zip(pairs, best):
                k = 0.4 if d2(g, x - 0.4, z) + d2(r, x + 0.4, z) <= d2(g, x + 0.4, z) + d2(r, x - 0.4, z) else -0.4
                for q in p.spots:
                    if q[0] == by and q[2] in (g, r): q[3], q[4] = x - k if q[2] == g else x + k, z
        for r in rings:
            mine = [q for q in p.spots if q[0] == by and r.get(q[2]) == (q[3], q[4]) and id(q) not in taken]
            if len(mine) < 2 or len(mine) > 6: continue
            taken |= {id(q) for q in mine}; was = {}
            for q in mine:
                before = [o for o in p.spots if o[2] == q[2] and o[0] < by - 0.01]
                was[q[2]] = tuple(max(before, key=lambda o: o[0])[3:5]) if before else (q[3], q[4])
            places = [(q[3], q[4]) for q in mine]
            after = {q[2]: min((o for o in p.spots if o[2] == q[2] and o[0] > by + 0.01), key=lambda o: o[0], default=None) for q in mine}
            def on(s, a, b): n = after[s]; return 0.6 * ((a - n[3]) ** 2 + (b - n[4]) ** 2) if n else 0.0      # (and on to the next thing from there)
            best = min(itertools.permutations(places), key=lambda o: sum((a - was[q[2]][0]) ** 2 + (b - was[q[2]][1]) ** 2 + on(q[2], a, b) for q, (a, b) in zip(mine, o)))
            for q, (a, b) in zip(mine, best): q[3], q[4] = a, b


# ------------------------------------------------------------------------------------------------ Living Liquid
def liquid(p):
    F = p.F; dress(p, 2); hand = "0.0:HAND"
    F.info(18864, "Fluid Swing", 640, cone(11.5, 90), AimFirst=True); F.info(18871, "Fluid Strike", 560, cone(11.6, 90), AimFirst=True)
    def cleaves(t, both=True):
        p.E(t, "act", one=True, a=BOSS, id=18864, x=0, z=0, f=0.0, on="T1", hits=["T1"])
        if both: p.E(t, "act", one=True, a=hand, id=18871, x=0, z=0, f=0.0, on="T2", hits=["T2"])
    def cascade(t): p.raid(t, 18470, 4.0, base=330, name="Cascade")
    def pain(t): p.raid(t, 18477, 3.0, base=230, name="Hand of Pain", by=hand)
    def splash(t, n):
        for i in range(n): p.raid(t + 1.1 * i, 18866, 0, base=62, name="Splash")
    def hands(t, d, near):
        """Prayer or Parting: the hand goes to the boss, or away from it. The tank is where it goes."""
        p.E(t - 5.1, "state", a=hand, model=20 if near else 19); x, z = (5.0, -1.5) if near else (11.0, -4.0)
        p.move(t - 3.8, hand, x, z, 75.0, speed=5.0); p.raid(t, 18475 if near else 18476, 0, base=110, name="Hand of Prayer" if near else "Hand of Parting", by=hand)
        p.E(t + 0.6, "state", a=hand, model=0); p.go(t - 2.2, {"T2": (x + 4.3, z - 1.4)}, t + d, exact=True)
    rest = HEALS + DPS; out = {"D3": 315, "H1": 225, "D4": 135, "H2": 45}; close = {"T1": 75, "T2": 105, "D1": 180, "D2": 270}
    cleaves(11.4, False); p.camp(11.0, [(["T1"], (0, -4)), (rest + ["T2"], (0, 5))], 11.8); cascade(19.5)
    # ---- her hand, three storms round the edge, four dolls
    p.mark(23.0, "Hands, storms and dolls"); p.enemy(24.0, "HAND", HAND, "Liquid Hand", 7.0, -2.0, 75, hp=22.0, pair=True)
    storms = {"W": (-17.0, 0.0), "S": (0.0, 17.0), "E": (17.0, 0.0)}
    for k, (x, z) in storms.items(): p.enemy(29.5, f"RAGE{k}", RAGE, "Liquid Rage", x, z, deg(-x, -z)); p.E(29.5, "obj", a=f"0.0:POOL{k}", id=0x1E9998, x=p.X(x), z=p.Z(z), tl=1, tgt=5); p.zone(30.5, f"STORM{k}", "circle", x, z, 2.5, d=F.length - 31, kills=False, hurts=60, why="a storm")
    p.go(26.0, {"T2": (11.3, -3.4)}, 30.0); near = p.coin(); hands(35.8, 2.3, near)
    def waves(t, who, u, then):
        """A storm's Protean Wave at whoever is nearest it, seen and stepped out of; and again unseen, for one to take each."""
        F.info(AIM, "", 0, cone(40, 30), AimFirst=True)
        for k, s in who.items():
            x, z = storms[k]; p.E(t - 3.0, "act", a=p.helper(t - 3.3, t - 3.0, x, z), id=AIM, x=0, z=0, f=0.0, on=s, hits=[s], keep=f"RW{k}{int(t)}"); p.aoe(t, 18869, cone(40, 30), x, z, s=3.0, like=f"RW{k}{int(t)}", name="Protean Wave", base=600)
        for k, s in then.items(): p.aimed(u, 18870, cone(40, 30), [s], *storms[k], base=250, name="Protean Wave")
    three = {"W": "D3", "S": "H1", "E": "D4"}; waves(36.7, three, 38.7, three)
    for t in (33.7, 38.7): p.go(t - 0.2, {s: at(out[s], 10.6) for s in three.values()}, t + 0.05, exact=True)
    p.camp(33.4, [(["T1"], (0, -4)), (["H2"] + MELEE, (0, 2.5))], 39.0); cleaves(37.7); p.solve(33.4, 38.9, only=["D3", "D4", "H1", "H2"] + MELEE)
    dolls = [p.enemy(34.7, f"DOLL{i}", DOLL, "Jagd Doll", *at(a, 17.0), (a + 180) % 360, until=63.0, hp=0.85, add=True) for i, a in enumerate(INTER)]
    held = p.mix(DPS)
    for d, s in zip(dolls, held): p.tether(35.2, d, s, 1, 14.0)
    for t in (39.7, 50.3):
        for d in dolls: p.aoe(t, 18462, circle(8.8), by=d, name="Exhaust", base=420, dd=False)
    p.go(39.55, {**{s: at(out[s], 6.6) for s in three.values()}, 'T1': (0, -3), 'T2': (3.5, -3.5), 'D1': (-1, 1), 'D2': (1, 1), 'H2': (0, 3)}, 39.9); p.camp(50.0, [(["T1"], (0, -4)), (["T2"], (3, -4)), (rest, (0, 3))], 50.6)
    # ---- the storms spit out an orb each: not to be walked into
    for k, a in (("W", 300), ("E", 60)): x, z = at(a, 12.5); p.enemy(41.6, f"ORB{k}", EMBOLUS, "Embolus", x, z, 180, until=64.0); p.zone(42.2, f"ORB{k}", "circle", x, z, 1.4, d=21.5, kills=False, hurts=70, why="an Embolus")
    pain(42.8); p.camp(56.2, [(["T1"], (0, -4)), (["T2"], (10.3, -3.0)), (rest, (0, 5))], 57.2); p.move(53.0, hand, 6.0, -1.7, 75.0, speed=4.0); cleaves(56.7)
    # ---- the dolls go into the storms: they should be nearly dead by then
    F.info(18464, "Reducible Complexity", 70, FULL)
    for i, (d, k) in enumerate(zip(dolls, "ESWW")):
        x, z = storms[k]; p.move(56.0, d, x, z, 0.0, speed=2.6); t = 60.6 + 0.4 * i; p.E(t, "feed", a=d, s=0.25, text="a doll swallowed with too much health left"); p.raid(t + 0.1, 18464, 0, base=70, name="Reducible Complexity", by=d)
    # ---- Protean Waves: one the way she faces and one at each of the four nearest; then the other four
    def proteans(t, storm):
        ins = dict(close)
        p.go(t - 3.2, {**{s: at(a, 3.6) for s, a in close.items()}, **{s: at(a, 10.6) for s, a in out.items()}}, t - 2.9, exact=True)
        F.info(18466, "Protean Wave", 600, cone(40, 30)); p.aoe(t, 18466, cone(40, 30), s=3.0, by=BOSS, f=0.0, name="Protean Wave", base=600)
        for s in close: p.E(t - 3.0, "act", a=p.helper(t - 3.3, t - 3.0, 0, 0), id=AIM, x=0, z=0, f=0.0, on=s, hits=[s], keep=f"PW{int(t)}{s}"); p.aoe(t, 18468, cone(40, 30), 0, 0, s=3.0, like=f"PW{int(t)}{s}", name="Protean Wave", base=600)
        for u, who in ((t + 2.1, close), (t + 5.2, out)):
            p.aoe(u, 18467, cone(40, 30), by=BOSS, f=0.0, name="Protean Wave", base=600); p.aimed(u, 18469, cone(40, 30), list(who), 0, 0, base=250, name="Protean Wave")
        for s in out: k = f"SL{int(t)}{s}"; p.drop(t + 2.1, k, s); p.aoe(t + 5.1, 18865, circle(5), s=3.0, mark=k, name="Sluice", base=600)
        p.go(t + 1.95, {**{s: at(a, 3.6) for s, a in close.items()}, **{s: at(a, 10.6) for s, a in out.items()}}, t + 2.2, exact=True)
        p.go(t + 4.95, {**{s: at(a, 3.2) for s, a in out.items()}, "T1": (7.4, -0.4), "T2": (8.6, 0.4), "D1": (0, 9.0), "D2": (-9.0, 0)}, t + 5.35, exact=True)
        p.solve(t - 3.0, t + 2.3)
        if storm:
            waves(t + 6.0, {"W": "D3", "S": "H1", "E": "D4"}, t + 8.1, {"W": "D2", "S": "D1", "E": "T2"}); p.go(t + 7.9, {"D2": (-9.0, 6.6), "D1": (6.6, 9.0), "T2": (9.0, -6.6), "T1": (0, -3.6), "H1": (-0.6, 1.6), "H2": (0.6, 1.6), "D3": (-1.2, 2.2), "D4": (1.2, 2.2)}, t + 8.3, exact=True)
    p.mark(63.0, "Protean Waves"); proteans(69.8, False); pain(70.0)
    p.mark(77.0, "Splash and Drainage"); splash(81.1, 6)
    F.info(18471, "Drainage", 620, circle(6, Centre="target"))
    for k, s, x in (("W", "T1", -7.0), ("E", "T2", 7.0)): p.tether(80.0, f"0.0:RAGE{k}", s, 3, 6.6); p.spread(86.6, 18471, [s], 6.0, name="Drainage", base=620, by=f"0.0:RAGE{k}"); p.go(86.2, {s: (x, -8.0)}, 86.8, exact=True)
    p.camp(86.2, [(rest, (0, 6))], 86.8); pain(89.1); cascade(91.7)
    p.mark(93.0, "Throttle")
    sick = p.mix(rest)[:3]; p.status(95.9, sick, THROTTLE, 11.0)
    for s in sick: p.E(106.9, "expire", who=s, id=THROTTLE, text="Throttle was not cleansed")
    p.show(95.9, 18472, by="0.0:RAGES")
    p.mark(101.0, "Protean Waves and storms"); proteans(107.0, True); pain(109.0); near = not near if p.coin(0.6) else near; hands(124.2, 1.5, near)
    p.camp(123.0, [(["T1"], (0, -4)), (rest, (0, 4))], 126.0)
    for k, a in (("W", 300), ("E", 60)): x, z = at(a, 12.5); p.enemy(119.1, f"ORC{k}", EMBOLUS, "Embolus", x, z, 180, until=143.0); p.zone(119.7, f"ORC{k}", "circle", x, z, 1.4, d=23.0, kills=False, hurts=70, why="an Embolus")
    splash(127.4, 6); pain(129.3); p.move(130.6, hand, 6.0, -1.7, 75.0, speed=5.0); p.camp(133.6, [(["T1"], (0, -4)), (["T2"], (10.3, -3.0)), (rest, (0, 5))], 134.6); cleaves(134.1)
    p.enrage(142.1, 18867, 4.0, "Cascade (enrage)")


# ------------------------------------------------------------------------------------------------ the limit cut, then both of them
def robots(p):
    F = p.F; dress(p, 2); cc = "0.0:CC"; p.begin(-3, 0, 0, up=False); p.busy.append((0, 36.0)); p.E(0.02, "line", a=BOSS, id=7737, off=True)
    p.enemy(0.0, "CC", CHASER, "Cruise Chaser", 3, 0, 0, hp=48.0); p.E(0.02, "line", a=cc, id=7737, off=True); p.actors[cc].update(Add=True, Pair=True)
    # ---- the limit cut: a cleave behind each odd number, a charge at each even one, blasts walking round the room
    p.mark(0.6, "Limit cut"); no = p.mix(ALL); p.E(4.1, "state", a=cc, model=0, anim=[1, 1])
    for i, s in enumerate(no): p.icon(4.19 + 0.03 * i, s, 79 + i)
    axis = p.r.randrange(0, 360, 45)
    for n, t in enumerate((6.27, 8.49, 10.69, 12.90, 15.05, 17.25, 19.49, 21.68, 23.83, 26.07)):
        for x, z in ([(0.0, 0.0)] if n % 5 == 4 else [at(axis + 45 * (n % 5), 14.0), at(axis + 45 * (n % 5) + 180, 14.0)]): p.aoe(t, 18480, circle(10), x, z, name="Hawk Blaster", base=700)
    F.knocks["18484"] = dict(Distance=5.0, From="caster", Delay=0.5, All=False); F.knocks["19279"] = dict(Distance=20.0, From="caster", Delay=0.5, All=False, Faced=True)
    F.info(18484, "Alpha Sword", 330, cone(30, 90), AimFirst=True); F.info(19279, "Super Blassty Charge", 330, rect(55, 10), AimFirst=True)
    # where each pair takes theirs: out where a blast has just been, the charge off to the side the blasts are not coming from
    pair = [(12.55, 13.64, 15.14, axis, 1), (17.16, 18.31, 19.80, axis + 90, 1), (21.80, 22.95, 24.42, axis, 1), (26.50, 27.58, 29.05, axis + 180, 1)]
    for n, (warp, hit, dash, d, side) in enumerate(pair):
        odd, even = no[2 * n], no[2 * n + 1]; one, two = turn((0.6, -13.2), d), turn((5.2 * side, -10.4), d)
        p.go(warp - 0.35 if n != 3 else 25.8, {odd: one}, 26.3 if n == 2 else hit + 0.1 if n == 1 else dash + 0.05, exact=True); p.E(warp - 0.3, "face", who=odd, f=d % 360); p.E(warp - 0.12, "face", who=odd, f=d % 360)
        p.E(warp - 0.1, "put", a=cc, at=odd, x=p.X(0), z=p.Z(0), f=float(d % 360 or 360), l=2.0, v=True, warp=True); p.E(warp, "line", a=cc, id=7747)
        p.E(hit, "act", one=True, a=cc, id=18484, x=0, z=0, f=0.0, on=odd, hits=[odd]); p.E(hit - 3.5, "brace", who=odd); p.status(hit + 0.1, odd, PHYS, 18.0)
        p.go(hit - 0.4 if n != 3 else 25.8, {even: two}, 26.3 if n == 2 else dash + 0.2, exact=True); p.E(dash - 3.0, "brace", who=even)
        cx, cz = turn((0.6, -11.2), d); p.E(dash - 0.7, "face", who=even, f=deg(cx - two[0], cz - two[1])); p.E(dash - 0.2, "face", who=even, f=deg(cx - two[0], cz - two[1]))
        p.E(dash, "act", one=True, a=cc, id=19279, x=0, z=0, f=0.0, on=even, hits=[even]); p.status(dash + 0.1, even, MAGIC, 16.0)
    def idle(t, r, but=(), u=None, d=0):
        for i, s in enumerate(no):
            if i not in but: a = at(d + 100 + 160 / 7 * i, r); p.go(t, {s: a}, u or t + 0.2, exact=True)
    for t, but in ((6.1, ()), (8.4, ()), (10.6, (0, 1)), (12.8, (0, 1)), (17.1, (0, 1, 2, 3)), (19.3, (2, 3)), (21.5, (2, 4, 5)), (23.7, (4, 5))): idle(t, 1.6, but, d=axis)
    for k, x, t, d in ((0, -3.0, 17.0, axis), (1, 5.8, 17.0, axis), (2, -3.0, 21.0, axis + 90)): p.go(t, {no[k]: turn((x, -3.4 if x < 0 else -4.9), d)}, t + (0.75 if k == 2 else 0.35), exact=True)
    idle(14.85, 11.8, (0, 1), 15.2, axis); idle(25.9, 11.8, (4, 5, 6, 7), 26.25, axis + 180)
    # ---- Brute Justice
    p.leave(31.09, cc); p.arrive(32.2, 5, -1.5, 0.0, who=cc, tg=False); p.arrive(32.0, -5, -1.5, 0.0, tg=False)
    p.raid(32.26, 18516, 0, base=330, name="J Kick"); p.sky(32.26, 105, 1.0); p.map(32.26, 7, 0x00020004); p.target(35.3, True); p.target(35.3, True, cc); p.camp(31.5, [(ALL, (0, 6))], 33.0)
    T1, T2 = (-5, -6.5), (5, -6.5); rest = HEALS + DPS
    p.camp(36.5, [(["T1"], T1), (["T2"], T2), (rest, (0, 5))], 44.0)
    def whirl(t): p.raid(t, 18882, 4.0, base=330, name="Whirlwind", by=cc)
    whirl(44.6); p.mark(43.5, "Judgment Nisi"); p.say_cast(47.6, 18494, 4.0)
    a, b = p.role(); mate = {s: partner(s) for s in ALL}; kind = p.mix(range(4)); first = dict(zip(a, kind)); has = [dict(first), {mate[s]: k for s, k in first.items()}]
    for s, k in first.items(): p.status(47.9, s, NISI[k], 36.5)
    rings, passes = [], []
    def ring(c, seats, r=2.4): rings.append(around(c, r, seats)); return rings[-1]
    p.go(47.5, {**ring((0, 6.5), rest, 3.2), "T1": T1, "T2": T2}, 57.0, exact=True)
    p.say_cast(53.7, 18495, 3.0)
    # ---- compressed water (six share it) and lightning (two do): whoever had one cannot take the next
    w1, l1 = p.mix(rest)[:2]; o1 = p.one(TANKS)
    w2, l2 = p.mix([s for s in rest if s not in (w1, l1)])[:2]; o2 = next(s for s in TANKS if s != o1)
    w3, l3 = p.mix([s for s in rest if s not in (w2, l2)])[:2]; o3 = o1
    def compressed(t, w, l, tank, d, at_w=(-9.0, 6.0), at_l=(9.5, -6.0)):
        p.icon(t - d, w, 68); p.icon(t - d, l, 69); p.status(t - d, w, WATER, d); p.status(t - d, l, THUNDER, d); six = [s for s in ALL if s not in (l, tank)]
        p.stack(t, 18496, w, six, 8.0, base=1050, name="Crashing Wave"); p.stack(t, 18497, l, [l, tank], 8.0, base=560, name="Crashing Thunder")
        p.go(t - 0.3, {**ring(at_w, six, 2.8), l: at_l, tank: (at_l[0] - 2.0, at_l[1] - 1.0)}, t + 0.3, exact=True); p.go(t + 2.4, {**ring((0, 5.5), rest, 3.2), "T1": T1, "T2": T2}, t + 3.4, exact=True)
    compressed(83.6, w1, l1, o1, 29.2)
    p.mark(56.0, "Chakrams and Optical Sight"); clock = {s: at(CLOCK[s], 17.2) for s in ALL}
    for _ in range(300):
        lines = [(q, (q + 180 + p.r.uniform(-24, 24)) % 360) for q in p.mix([22.5 + 45 * k for k in range(8)])[:2]]
        if not any(inside(rect(76, 6), *at(q, 21.5), f, *xz, 1.2) for q, f in lines for xz in clock.values()): break
    for i, (q, f) in enumerate(lines): k = p.enemy(54.6, f"CHK{i}", CHAKRAM, "Steam Chakram", *at(q, 21.5), f, until=64.5); p.aoe(62.5, 18517, rect(73, 6), s=6.0, by=k, f=f, name="Eye of the Chakram", base=700)
    p.say_cast(61.7, 18479, 2.0, by=cc); p.go(61.7, clock, 62.7, exact=True)
    for s in ALL: k = f"HB{s}"; p.drop(61.9, k, s); p.aoe(66.9, 18481, circle(10), s=5.0, mark=k, name="Hawk Blaster", base=700)
    p.go(66.4, {**ring((0, 2.5), rest, 3.0), "T1": (-3.5, -3.6), "T2": (3.5, -3.6)}, 67.2, exact=True)
    F.info(18487, "Photon", 1, SINGLE, ToOne=True); p.say_cast(68.8, 18486, 3.0, by=cc)
    for s in ALL: p.E(69.1, "act", a=p.helper(68.8, 69.1, 0, 0), id=18487, x=0, z=0, f=0.0, on=s, hits=[s])
    def swap(t, giving, places=None):
        """Nisi handed on: whoever has it next to whoever should."""
        giving = sorted(giving, key=lambda q: 0 if "T1" in q else 3 if "T2" in q else 1)      # the tanks' own on their own side
        places = places or [(-7.5, 5.0), (-2.5, 5.0), (2.5, 5.0), (7.5, 5.0)]; passes.append((t, giving, places))
        for i, (g, r) in enumerate(giving): x, z = places[i]; p.go(t, {g: (x - 0.4, z), r: (x + 0.4, z)}, t + 1.9, exact=True)
        far = T1 if places[0][1] > 6 else None      # (the tanks, coming back across each other: one after the other)
        p.go(t + 3.0, {**ring((0, 5.5), rest, 3.2), "T1": T1, **({} if far else {"T2": T2})}, t + 4.2, exact=True)
        if far: p.go(t + 5.6, {"T2": T2}, t + 5.9, exact=True)
    p.busy += [(68.0, 73.0), (172.0, 177.0)]; p.mark(69.5, "Nisi: first pass"); swap(72.4, [(s, mate[s]) for s in first])
    F.info(19058, "Spin Crusher", 620, cone(10, 90), AimFirst=True); p.cast(79.0, 19058, 3.0, by=cc, on="T2"); p.E(79.0, "act", one=True, a=cc, id=19058, x=0, z=0, f=0.0, on="T2", hits=["T2"]); p.go(76.0, {**ring((-3, 5.5), rest, 2.8), "T1": T1, "T2": (7, -5.5)}, 79.3, exact=True)
    # ---- Missile Command: fire on the two farthest, mines under them, three to a circle twice, and ice for the storm
    p.mark(86.0, "Missile Command"); sx, sz = 0.0, -14.0; storm = p.enemy(70.5, "RAGE", RAGE, "Liquid Rage", sx, sz, 180, until=105.0); p.E(70.5, "obj", a="0.0:POOL", id=0x1E9998, x=p.X(sx), z=p.Z(sz), tl=1, tgt=5); p.E(105.0, "unobj", a="0.0:POOL", id=0x1E9998); p.zone(71.5, "STORM", "circle", sx, sz, 2.5, d=33.0, kills=False, hurts=60, why="the storm")
    p.say_cast(90.8, 18509, 3.0); p.go(91.7, {"T2": (-3.5, 18.0), "D4": (3.0, 18.1)}, 92.0, exact=True); p.go(91.7, {'T1': T1, **ring((0, 4), [s for s in rest if s != 'D4'], 2.6)}, 92.0)
    F.info(18510, "Earth Missile", 600, circle(5))
    for s in ("T2", "D4"):
        k = f"EM{s}"; p.drop(91.9, k, s); p.aoe(94.9, 18510, circle(5), s=3.0, mark=k, name="Earth Missile", base=600); p.E(95.1, "obj", a=f"0.0:FIRE{s}", id=0x1E958C, at=f"mark:{k}", x=p.X(0), z=p.Z(0), tl=1, tgt=5); p.zone(95.6, f"FIRE{s}", "circle", 0, 0, 5.0, d=11.1, kills=False, hurts=90, mark=k, why="burning floor"); p.E(106.7, "unobj", a=f"0.0:FIRE{s}", id=0x1E958C)
    mines = {"T2": (-12.0, 9.0), "D4": (12.0, 9.0)}; p.go(93.75, mines, 94.0, exact=True)
    F.soaks["18514"] = dict(Assigned=True, Count=1, Max=0, Unsoaked=230); F.info(18514, "Hidden Mine", 260, circle(3.0, Centre="caster"))
    iced = "T1"; groups = p.mix([["H1", "D1", "D3"], ["H2", "D2", "D4"]])
    for s, by in (("T2", "T2"), ("D4", "T1")):
        x, z = mines[s]; p.aoe(96.9, 18513, circle(5), x, z, s=3.0, name="Hidden Minefield", base=600)
        p.E(103.2, "act", one=True, a=p.helper(102.9, 103.2, x, z), id=18514, x=p.X(x), z=p.Z(z), f=0.0, hits=[by]); p.go(102.7, {by: (x, z)}, 103.4, exact=True)
    F.info(18512, "Enumeration", 520, circle(5, Centre="target"), Split=True)
    for g, c in zip((["H1", "D1", "D3"], ["H2", "D2", "D4"]), ((-8.0, 1.5), (8.0, 1.5))): p.stack(99.0, 18512, p.one(g), g, 5.0, base=520, name="Enumeration", icon=65, icon_at=93.9); p.go(98.7, ring(c, g, 1.6), 99.2, exact=True)
    p.spread(99.0, 18511, [iced], 6.0, name="Earth Missile (ice)", base=330, icon=67, icon_at=93.9); p.go(98.7, {iced: (0, -10.2)}, 99.15, exact=True); p.drop(99.0, "ICE", iced)
    p.go(98.4, {"T2": (-13.5, 12.0)}, 99.3)
    p.E(99.2, "obj", a="0.0:ICE1", id=0x1E958D, at="mark:ICE", x=p.X(0), z=p.Z(0), tl=1, tgt=5); p.zone(99.9, "ICE1", "circle", 0, 0, 6.0, d=3.3, kills=False, hurts=90, mark="ICE", why="ice")
    p.E(103.0, "obj", a="0.0:ICE2", id=0x1E958E, at="mark:ICE", x=p.X(0), z=p.Z(0), tl=1, tgt=5); p.E(105.8, "unobj", a="0.0:ICE1", id=0x1E958D); p.zone(103.2, "ICE2", "circle", 0, 0, 10.0, d=5.6, kills=False, hurts=90, mark="ICE", why="ice"); p.E(108.8, "unobj", a="0.0:ICE2", id=0x1E958E)
    ice = p.enemy(104.6, "ICE", GAOL, "Gelid Gaol", sx, sz, 180, until=164.0)
    p.go(95.6, {**ring((0, 4.5), [s for s in rest if s != "D4"], 2.6), "T1": T1, "T2": (-12.5, 1.5), "D4": (11.0, 1.5)}, 97.2, exact=True); p.go(101.5, {**ring((0, 6), [s for s in rest], 2.8)}, 103.6)
    p.mark(103.6, "Nisi: second pass"); swap(106.4, [(mate[s], s) for s in first], [(-7.5, 7.0), (-2.5, 7.0), (2.5, 7.0), (7.5, 7.0)])
    compressed(113.0, w2, l2, o2, 28.7)
    # ---- Verdict: which decree each has to be holding when the gavel falls
    p.mark(107.5, "Verdict"); p.say_cast(114.8, 18491, 4.0); give = [s for s in first]; take = [mate[s] for s in first]
    want = dict(zip(take, p.mix([first[s] for s in give]))); back = p.mix(list(range(4))); want2 = dict(zip(give, back))
    for s in ALL: p.status(115.6, s, JUDGED[(want | want2)[s]], 47.2)
    p.say_cast(119.8, 18483, 2.0, by=cc); p.status_on = None; p.E(120.0, "status", who=cc, id=775, d=6.3); p.enemy(120.4, "SHIELD", SHIELD, "Plasma Shield", 4.6, 1.4, 180, until=131.5, hp=2.2, add=True)
    F.info(18502, "Flarethrower", 620, cone(100, 90), AimFirst=True); p.say_cast(121.8, 18501, 3.9, on="T1"); p.E(122.1, "act", one=True, a=BOSS, id=18502, x=0, z=0, f=0.0, on="T1", hits=["T1"], pick="near")
    p.go(119.5, {"T1": (-8.0, 1.0), "T2": T2, **ring((4.0, 5.5), rest, 3.2)}, 122.4, exact=True)
    holder = {first[s]: s for s in give}; p.mark(122.6, "Nisi: third pass"); swap(126.8, [(holder[want[r]], r) for r in take])
    whirl(133.9); compressed(142.5, w3, l3, o3, 28.8)
    p.mark(143.0, "Nisi: last pass"); holder2 = {want[r]: r for r in take}; swap(148.4, [(holder2[want2[r]], r) for r in give])
    p.go(131.5, {**ring((0, 5.5), rest, 3.2), "T1": T1, "T2": T2}, 139.0)
    # ---- Propeller Wind: behind the ice; and the gavel
    p.mark(150.0, "Propeller Wind and Gavel"); ccx, ccz = 5.0, -1.5; to = deg(sx - ccx, sz - ccz); p.aoe(160.8, 18482, cone(50, 334), s=6.0, by=cc, f=(to + 180) % 360, name="Propeller Wind", base=900, dd=False)
    ux, uz = at(to, 1.0); hx, hz = sx + ux * 3.2, sz + uz * 3.2
    # (side by side behind it, the two of each decree together and nobody else touching)
    last = want | want2; pairs_ = [[s for s in ALL if last[s] == k] for k in sorted(set(last.values()))]; unwind(p, rings, passes); lastx = lambda s: max((o for o in p.spots if o[2] == s and o[0] < 152.3), key=lambda o: o[0])[3]; pairs_.sort(key=lambda g: (("T2" in g) - ("T1" in g), sum(lastx(s) for s in g))); pairs_ = [sorted(g, key=lambda s: 0 if s in TANKS else 1) for g in pairs_]; vx, vz = at(to + 90, 1.0)
    side = 1 if vx > 0 else -1; slots = {s: (w_, j) for g_, w_ in zip(pairs_ if side > 0 else pairs_[::-1], (-2.85, -0.95, 0.95, 2.85)) for j, s in enumerate(g_)}
    p.go(152.4, {**{s: (side * w_ * 2.2, 4.0 + 1.6 * j) for s, (w_, j) in slots.items() if s in rest}, "T1": T1, "T2": T2}, 157.6, exact=True)
    p.go(160.3, {s: (hx + vx * w_ + ux * 0.35 * (-1 if j else 1), hz + vz * w_ + uz * 0.35 * (-1 if j else 1)) for s, (w_, j) in slots.items()}, 163.3, exact=True)
    p.raid(162.8, 18492, 5.0, base=330, name="Gavel")
    for s in ALL: must(p, 162.75, "have", [s], "judged without the right Final Decree Nisi", sid=NISI[(want | want2)[s]])
    for n in NISI: p.unstatus(162.9, ALL, n)
    unwind(p, rings, passes)
    p.E(163.6, "play", a=ice, id=19278)
    # ---- Photon, the shared fists, the jump and the ray
    p.say_cast(173.1, 18486, 3.0, by=cc); p.mark(165.0, "Photon and Double Rocket Punch")
    for s in ALL: p.E(173.4, "act", a=p.helper(173.1, 173.4, 0, 0), id=18487, x=0, z=0, f=0.0, on=s, hits=[s])
    p.camp(168.0, [(["T1"], T1), (["T2"], T2), (rest, (0, 5))], 176.0); p.tanks_shared(181.1, 18503, 4.0, base=1500, name="Double Rocket Punch", r=3.0, spot=(-5, -6.5), icon=None)
    p.mark(183.0, "Super Jump and Apocalyptic Ray"); far = p.one(RANGED); p.say_cast(188.4, 18505, 3.9)
    p.spread(188.8, 18506, [far], 10.0, name="Super Jump", base=640, by=BOSS); p.go(188.4, {far: (18.2, 0)}, 189.0, exact=True); p.camp(188.3, [([s for s in ALL if s != far], (-13.5, 0))], 195.6, exact=True)
    p.E(188.85, "put", a=BOSS, x=p.X(18.2), z=p.Z(0), f=270.0, v=True, warp=True, s=0.45); p.E(188.85, "front", f=270.0); p.show(190.7, 18507); p.go(190.7, {far: (17.0, -9.5)}, 195.6, exact=True); p.E(190.4, "turn", a=BOSS, f=270.0); p.busy.append((188, 197))
    for i in range(5): p.aoe(191.0 + 1.07 * i, 18508, cone(25.5, 90), 18.2, 0, 270.0, name="Apocalyptic Ray", base=700)
    p.move(197.5, BOSS, -5, -1.5, 0.0, speed=9.0); p.camp(199.0, [(["T1"], T1), (["T2"], T2), (rest, (0, 5))], 205.0); whirl(201.3); whirl(209.4)
    p.enrage(220.0, 18518, 8.0, "Final Sentence"); F.info(18490, "Eternal Darkness", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.cast(230.0, 18490, 8.0, by=cc); p.E(230.0, "act", a=cc, id=18490, x=0, z=0, f=0.0)


# ------------------------------------------------------------------------------------------------ Alexander Prime
def prime(p):
    F = p.F; dress(p, 71, True); p.begin(0, 0, 180, up=False); p.busy.append((0, 28.0)); rest = HEALS + DPS
    F.info(18539, "Alpha Sword", 420, cone(30, 90), AimFirst=True); F.info(18540, "Flarethrower", 420, cone(100, 90), AimFirst=True)
    F.info(18529, "Plaint of Severity", 260, SINGLE); F.info(18531, "Plaint of Surety", 0, SINGLE); F.info(18530, "Plaint of Solidarity", 560, circle(4, Centre="target"), Split=True)
    def severity(t, on):
        for s in on: p.E(t, "act", one=True, a=p.helper(t - 0.3, t, 0, 0, on=s), id=18529, x=0, z=0, f=0.0, on=s, hits=[s]); p.status(t + 0.1, s, PHYS, 14.0)
    def tied(t, a, b, near, d):
        """House Arrest (within five of each other) or Restraining Order (thirty apart), until t."""
        sid, tid = (ARREST, 28) if near else (RESTRAIN, 29); p.status(t - d, [a, b], sid, d); p.tether(t - d, a, b, tid, d)
        must(p, t, "near" if near else "far", [a], "House Arrest: too far apart" if near else "Restraining Order: too close", on=b, s=5.2 if near else 28.5, both=True)
        for s in (a, b): p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0, on=s), id=18531, x=0, z=0, f=0.0, on=s, hits=[s])
    # ---- Temporal Stasis: everyone where their debuff wants them as time stops
    p.mark(0.6, "Temporal Stasis"); S = p.one([1, -1])      # the side Cruise Chaser is on
    cc = p.enemy(5.0, "CC", CHASER, "Cruise Chaser", 6 * S, 0, 0, until=26.8); bj = p.enemy(5.0, "BJ", JUSTICE, "Brute Justice", -6 * S, 0, 0, until=26.8)
    for w in (cc, bj): p.E(5.15, "line", a=w, id=7747); p.leave(25.0, w)
    p.say_cast(16.0, 18522, 8.0); jobs = p.mix(ALL); near, far, assault, none = jobs[:2], jobs[2:4], jobs[4:6], jobs[6:]
    tied(19.1, *near, True, 11.0); tied(19.1, *far, False, 11.0); p.status(8.1, assault, ASSAULT, 11.0); severity(19.1, assault)
    place = {near[0]: (6, -2), near[1]: (6, 2), none[0]: (-6, -2), none[1]: (-6, 2), far[0]: (17.0 * S, 0), far[1]: (-15.5 * S, 0), assault[0]: (-18.2 * S, -1.6), assault[1]: (-18.2 * S, 1.6)}
    p.go(16.6, place, 23.7, exact=True); p.status(17.2, ALL, FROZEN, 6.5); p.vfx(17.2, 1013, 0, 0)
    byc, byj = (near, none) if S > 0 else (none, near)
    for t, s in ((21.1, byc[0]), (22.1, byc[1]), (23.2, far[0])): p.E(t, "act", one=True, a=cc, id=18539, x=0, z=0, f=0.0, on=s, hits=[s])
    for t, s in ((21.2, byj[0]), (23.4, byj[1])): p.E(t, "act", one=True, a=bj, id=18540, x=0, z=0, f=0.0, on=s, hits=[s])
    p.move(26.0, BOSS, 0, 0, 0.0); p.target(27.4, True)
    F.info(19072, "Chastening Heat", 760, circle(5, Centre="target"), SwapAfter=True); F.info(19074, "Divine Spear", 370, cone(24.2, 90), AimFirst=True)
    def chasten(t, ts):
        p.cast(t, 19072, 5.0, on="MT"); p.icon(t - 5.0, "MT", 218); p.E(t, "act", one=True, a=BOSS, id=19072, x=0, z=0, f=0.0, on="MT", hits=["MT"])
        for u in ts: p.E(u, "act", a=BOSS, id=19074, x=0, z=0, f=0.0, on="MT", hits=["MT"])
        p.camp(t - 0.5, [(["T1"], (0, -9.0)), (["T2"], (6.5, -4.5)), (rest, (0, 8.0))], t + 0.3); p.camp(ts[0] - 1.2, [(["T1"], (7.5, 3.5)), (["T2"], (0, -9.0)), (rest, (0, 8.0))], ts[-1] + 0.3)
    chasten(37.5, (40.6, 42.7, 44.8))
    # ---- Inception Formation: four chased by spheres, four with a crystal each
    p.mark(46.5, "Inception Formation"); p.say_cast(53.9, 18543, 4.0); p.leave(57.0); N = p.one([0, 180]); q = lambda x, z: turn((x, z), N)
    p.camp(56.0, [(ALL, (0, 0))], 63.0)
    p.arrive(59.0, *q(0, -21.5), (N + 180) % 360, tg=False); mixed = p.mix(ALL); chased, boxed = mixed[:4], mixed[4:]
    corner = [((-19.5, -7), (17.6, -3.0)), ((-19.5, 7), (12.6, -12.6)), ((19.5, -7), (-17.6, -3.0)), ((19.5, 7), (-12.6, -12.6))]
    for i, (s, (o, d)) in enumerate(zip(chased, corner)):
        k = p.enemy(60.6, f"SPH{i}", SPHERE, "Plasmasphere", *q(*o), (deg(*q(*o)) + 180) % 360, until=80.5); p.tether(61.2, k, s, 12, 19.0); p.go(66.0, {s: q(*d)}, 79.4, exact=True)
        p.move(63.5, k, *q(*d), None, speed=math.dist(o, d) / 14.6); p.spread(78.6 + 0.25 * i, 18546, [s], 6.0, name="Aetheroplasm", base=330, by=k)
    p.say_cast(68.4, 18523, 3.0); p.icon(69.1, boxed, 96); box = [(-6.5, 8.0), (6.5, 8.0), (-6.5, 16.0), (6.5, 16.0)]
    p.spread(74.2, 18524, boxed, 5.0, name="Judgment Crystal", base=300); p.go(73.8, {s: q(*b) for s, b in zip(boxed, box)}, 74.4, exact=True)
    for i, b in enumerate(box): k = p.enemy(74.5, f"CRY{i}", CRYSTAL, "Judgment Crystal", *q(*b), 180, until=88.0); p.raid(85.8 + 0.3 * i, 19080, 0, base=60, name="Tetrashatter", by=k)
    p.enemy(70.0, "SHA", SHANOA, "Shanoa", 0, 0, 180, until=77.0); p.show(74.5, 19020, by="0.0:SHA"); heart = p.enemy(75.2, "HEART", HEART, "True Heart", 0, 0, 180, until=101.0)
    # ---- Brute Justice's fire on whoever is nearest: a tank, the other, and one of the rest
    bj = p.enemy(76.5, "BK", JUSTICE, "Brute Justice", *q(0, -4.5), N, until=121.0); p.E(76.6, "line", a=bj, id=7747); cc = p.enemy(76.5, "CD", CHASER, "Cruise Chaser", *q(0, 21.0), N, until=121.0); p.E(76.6, "line", a=cc, id=7747)
    third = p.one([s for s in boxed if s not in TANKS] or [s for s in rest if s in chased])
    for t, s in ((85.5, "T1"), (87.7, "T2"), (89.8, third)):
        p.E(t, "act", one=True, a=bj, id=18540, x=0, z=0, f=0.0, on=s, hits=[s], pick="near"); p.go(t - 0.3, {s: q(0, -8.0)}, t + 0.15, exact=True)
    p.go(83.4, {s: q((-3.0, -1.0, 1.0, 3.0)[i % 4], 4.0 + 1.6 * (i // 4)) for i, s in enumerate(ALL)}, 83.6)
    for t, s in ((86.0, "T1"), (88.2, "T2"), (90.3, third)): p.go(t + 1.4, {s: q(10.5 if s != "T2" else -10.5, 1.0)}, t + 1.9, exact=True)
    p.camp(84.5, [([s for s in ALL if s not in ("T1", "T2", third)], q(0, 5.0))], 90.2)
    # ---- Inception: he comes out where the heart was going, and the cross with him
    p.mark(90.5, "Inception"); jobs = p.mix(rest); shared, r1, r2, a1, a2, free = jobs; way = p.one([90, 270]); d = (N + p.one([90, 270])) % 360; dn = 13.0
    p.leave(90.4, bj); p.status(91.9, shared, SHARED, 13.2); p.status(91.9, [a1, a2], ASSAULT, 13.2); tied(105.1, r1, r2, False, 13.2)
    F.info(18526, "Inception", 0, dict(Kind="none")); p.cast(97.0, 18526, 5.0); p.show(97.0, 18526); p.busy.append((90, 118)); p.move(95.5, heart, *at(d, 20.5), None, speed=7.5)
    p.arrive(100.2, *at(d, 21.5), (d + 180) % 360, tg=False); p.raid(99.4, 19024, 0, base=1, name="Enigma Codex", by=heart); p.status(99.5, ALL, CODEX, 9999.0)
    p.aoe(105.4, 18527, cross(100, 16), by=BOSS, f=(d + 180) % 360, name="Sacrament", base=900)
    west, east = at(d + 90, 1.0), at(d + 270, 1.0); W = lambda r, k=0.0: (west[0] * r + at(d + 180, k)[0], west[1] * r + at(d + 180, k)[1]); X = lambda r, k=0.0: (east[0] * r + at(d + 180, k)[0], east[1] * r + at(d + 180, k)[1])
    p.stack(105.1, 18530, shared, [shared, "T1", "T2", r1], 4.0, base=720, name="Plaint of Solidarity"); severity(105.1, [a1, a2])
    p.go(104.5, {shared: W(15.5, 1.5), "T1": W(15.0, -0.5), "T2": W(15.8, -1.0), r1: W(17.5, 0.5), r2: X(17.5, 0.0), a1: X(12.0, 5.5), a2: X(12.0, -5.0), free: X(15.0, 9.5)}, 105.8, exact=True)
    p.camp(96.5, [(ALL, (0, 0))], 101.0)
    # ---- Cruise Chaser's three on the nearest, and the jump on the farthest
    p.mark(107.0, "Alpha Sword and Super Jump"); e = p.one(CARD); bx, bz = at(e, 17.0); bj = p.enemy(107.0, "BL", JUSTICE, "Brute Justice", bx, bz, (e + 180) % 360, until=119.0); p.E(107.15, "line", a=bj, id=7747); p.E(106.0, "line", a=cc, id=7737, off=True); p.E(107.0, "put", a=cc, x=p.X(0), z=p.Z(0), f=float(e), v=True, warp=True); p.E(107.2, "line", a=cc, id=7747)
    three = [r1, r2, free]; angles = (e, e + 120, e + 240); tank = "T1"
    for t, s, a in zip((111.3, 112.4, 113.5), three, angles): p.E(t, "act", one=True, a=cc, id=18539, x=0, z=0, f=0.0, on=s, hits=[s], pick="near"); p.go(110.9, {s: at(a, 3.2)}, 113.8, exact=True)
    p.say_cast(114.3, 18505, 3.9, by=bj); p.spread(114.6, 18506, [tank], 10.0, name="Super Jump", base=640, by=bj); p.go(110.9, {tank: at(e + 180, 18.4)}, 114.9, exact=True)
    p.camp(110.9, [(["T2", shared, a1, a2], at(e + 180, 7.4))], 114.9, exact=True); p.leave(117.0, bj); p.leave(117.0, cc)
    p.arrive(115.6, 0, 0, 0.0, tg=False); p.target(116.3, True); chasten(126.9, (132.0, 134.1, 136.2))
    # ---- Wormhole Formation, as it was recorded: 0 there is 140.3 here
    p.mark(138.0, "Wormhole Formation"); w = lambda t: t + 140.3; p.say_cast(145.3, 18542, 4.0); p.leave(w(8.07), tg=False); p.target(w(8.0), False)
    J = p.coin(); M = p.coin(); jx = -15.2 if J else 15.2; p.camp(w(8.6), [(ALL, (0, 0))], w(16.0))
    p.arrive(w(10.27), 0, 21.5, 0.0, tg=False); bj = p.enemy(w(10.1), "BM", JUSTICE, "Brute Justice", jx, -15.2, deg(-jx, 15.2), until=w(46.6)); cc = p.enemy(w(10.1), "CE", CHASER, "Cruise Chaser", -jx, -15.2, deg(jx, 15.2), until=w(43.8))
    for a in (bj, cc): p.E(w(10.3), "line", a=a, id=7747)
    no = p.mix(ALL)
    for i, s in enumerate(no): p.icon(w(10.85) + 0.03 * i, s, 79 + i)
    p.say_cast(w(13.4), 19215, 2.0, by=cc); p.say_cast(w(16.47), 18495, 3.0, by=bj); p.say_cast(w(19.47), 18534, 3.0)
    for i, (x, z) in enumerate(((0.0, -21.5), (-21.5 if J else 21.5, 0.0))):
        # each at somebody; and they stand in the middle for it
        f = (deg(-x, -z) + p.r.uniform(-1.5, 1.5)) % 360; k = p.enemy(w(17.54), f"CHW{i}", CHAKRAM, "Steam Chakram", x, z, f, until=w(27.4)); p.aoe(w(25.4), 18517, rect(73, 6), s=6.0, by=k, f=f, name="Eye of the Chakram", base=700)
    holes = [(-11.09, 4.59), (11.09, -4.59)] if M else [(-11.09, -4.59), (11.09, 4.59)]; T = (31.30, 35.54, 39.77); came = (20.33, 31.55, 35.70)
    for n, (eo, r, aid, two) in enumerate(((0x1EA1DF, 8.0, 18537, (4, 5)), (0x1EA1E0, 6.0, 18536, (6, 7)), (0x1EA1E1, 3.0, 18535, (0, 1)))):
        F.soaks[str(aid)] = dict(Assigned=True, Count=1, Max=1, Unsoaked=200); F.info(aid, "Repentance", 300, circle(r, Centre="caster"))
        for j, (x, z) in enumerate(holes):
            o = f"0.0:HOLE{n}{j}"; p.E(w(came[n]), "obj", a=o, id=eo, x=p.X(x), z=p.Z(z), ev=0x80037586, tl=4, tgt=5); p.E(w(came[n] + 0.8), "state", a=o, val=(1 << 16) | 2); p.E(w(T[n] - 0.13), "state", a=o, val=(4 << 16) | 8); p.E(w(T[n] + 1.1), "unobj", a=o, id=eo)
            p.E(w(T[n]), "act", one=True, a=p.helper(w(T[n] - 0.3), w(T[n]), x, z), id=aid, x=p.X(x), z=p.Z(z), f=0.0, hits=[no[two[j]]])
    # Brute Justice's jump on the farthest, across from him, and his ray back from there; Cruise Chaser through all eight; the cross
    p.say_cast(w(26.5), 18505, 3.9, by=bj); F.info(18883, "Super Blassty Charge", 330, rect(55, 10), AimFirst=True); F.knocks["18883"] = dict(Distance=20.0, From="caster", Delay=0.5, All=False, Faced=True)
    L = lambda a, b: b if M else a; far = 3 if J else 2; lx, lz = (12.4, 12.3) if J else (-12.4, 12.3)
    slash, dash = L((-13.4, 12.6), (-14.0, 12.8)), L((14.0, 12.8), (13.4, 12.6)); nw, ne, mid = (-14.0, -14.0), (14.0, -14.0), (0.0, 0.0)
    spots = [[(19.6, nw), (31.4, L((-18.4, -2.4), (-18.3, -1.0))), (37.1, L((-11.3, -4.2), (-11.3, 2.8))), (39.9, mid)],
             [(19.6, ne), (31.4, L((18.9, -1.0), (18.9, 1.5))), (37.1, L((11.4, 3.2), (11.4, -4.2))), (39.9, mid)],
             [(19.6, slash if J else (-12.4, 12.3)), (26.9, slash), (31.05, L((-17.4, 1.0), (-18.2, -4.2))), (41.05, mid)],
             [(19.6, (12.4, 12.3) if J else dash), (26.9, dash), (32.5, L((18.0, 2.0), (18.2, 4.5))), (41.05, mid)],
             [(19.6, (-15.8, -8.6)), (25.45, L((-17.0, -5.0), (-17.0, 1.0))), (31.4, nw), (36.8, mid)],
             [(19.6, (14.8, -7.2)), (25.45, L((17.0, 1.4), (17.0, -4.7))), (31.4, ne), (36.8, mid)],
             [(19.6, (-17.3, -6.0)), (25.45, L((-18.0, 1.5), (-17.5, -3.0))), (31.4, L((-15.0, -2.6), (-15.5, 5.0))), (35.65, slash), (41.05, mid)],
             [(19.6, (16.6, -5.6)), (25.45, L((18.3, -3.0), (18.5, 2.5))), (31.4, L((16.0, 3.6), (16.0, -3.6))), (35.65, dash), (41.05, mid)]]
    for i, legs in enumerate(spots):
        for n, (t0, xz) in enumerate(legs):
            before = legs[n - 1][1] if n else mid; run = (0.05 if xz in (nw, ne) else 0.35) + math.dist(before, xz) / 6.3;  # she comes down by them: there in good time
            until = legs[n + 1][0] if n + 1 < len(legs) else 45.2
            p.go(w(min(t0 + (run if n else 3.6), until - 0.1)), {no[i]: xz}, w(until), exact=True)
    place = lambda i, t: next(xz for t0, xz in reversed(spots[i]) if t0 <= t)
    p.spread(w(26.8), 18506, [no[far]], 10.0, name="Super Jump", base=640, by=bj); p.E(w(26.85), "put", a=bj, x=p.X(lx), z=p.Z(lz), f=0.0, v=True, warp=True, s=0.45)
    ray = deg(*(nw[0] - lx, nw[1] - lz)) if J else deg(ne[0] - lx, ne[1] - lz); p.E(w(28.8), "turn", a=bj, f=ray); p.show(w(29.11), 18507, by=bj)
    for i in range(5): p.aoe(w(29.74 + 1.07 * i), 18508, cone(25.5, 90), lx, lz, ray, name="Apocalyptic Ray", base=700)
    hits = (26.70, 28.17, 30.93, 32.40, 35.18, 36.65, 39.41, 40.88); warps = {0: 25.62, 2: 29.85, 4: 34.10, 6: 38.33}
    for i, s in enumerate(no):
        t = w(hits[i]); me = place(i, hits[i])
        p.E(t - 3.6, "brace", who=s)
        if i in warps:
            v = w(warps[i]); f = (315 if me[1] < 0 else 225) if me[0] < 0 else 45
            for u in (0.3, 0.12): p.E(v - u, "face", who=s, f=float(f))
            p.E(v - 0.1, "put", a=cc, at=s, x=p.X(0), z=p.Z(0), f=float(f), l=2.0, v=True, warp=True); p.E(v, "line", a=cc, id=7747); p.E(t, "act", one=True, a=cc, id=18484, x=0, z=0, f=0.0, on=s, hits=[s]); p.status(t + 0.1, s, PHYS, 14.0)
        else:
            him = place(i - 1, hits[i - 1])
            for u in (0.6, 0.2): p.E(t - u, "face", who=s, f=deg(him[0] - me[0], him[1] - me[1]))
            p.E(t, "act", one=True, a=cc, id=18883, x=0, z=0, f=0.0, on=s, hits=[s]); p.status(t + 0.1, s, MAGIC, 14.0)
    p.leave(w(42.5), cc); p.aoe(w(33.61), 18519, cross(100, 16), s=6.0, by=BOSS, f=0.0, name="Sacrament", base=900); p.say_cast(w(42.2), 18509, 3.0, by=bj); p.leave(w(45.44), bj)
    p.F.info(19025, "Incinerating Heat", 1300, circle(5, Centre="target"), Split=True); hot = p.one(ALL); p.icon(w(40.78), hot, 93); p.stack(w(45.78), 19025, hot, ALL, 5.0, base=1300, name="Incinerating Heat", s=5.0, by=BOSS); p.camp(w(45.4), [(ALL, (0, 0))], w(46.0), exact=True)
    p.leave(w(47.95), tg=False); p.arrive(w(49.99), 0, 0, 0.0, tg=False); p.target(w(50.1), True)
    F.info(18512, "Enumeration", 520, circle(5, Centre="target"), Split=True); two = p.mix(DPS)[:2]; free = [s for s in DPS if s not in two]; p.icon(w(45.31), two, 65); g = [[two[0], "T1", "H1"], [two[1], "T2", "H2"]]
    for s, k, c in zip(two, g, ((7.0, 0), (-7.0, 0))): p.stack(w(50.44), 18512, s, k, 5.0, base=520, name="Enumeration"); p.camp(w(50.1), [(k, c)], w(50.7), exact=True)
    p.camp(w(50.1), [(free, (0, 8.5))], w(50.7), exact=True)
    p.mark(192.0, "Mega Holy"); p.raid(198.9, 19075, 4.0, base=360, name="Mega Holy"); p.raid(206.0, 19075, 4.0, base=360, name="Mega Holy"); p.camp(193.0, [(["T1"], (0, -9)), (["T2"], (-4, -8)), (rest, (0, 8))], 210.0)
    p.say_cast(215.4, 19029, 3.0); p.leave(221.0)


# ------------------------------------------------------------------------------------------------ the robots again, while he judges
def adds(p):
    F = p.F; dress(p, 71, True); p.begin(-4, 0, 180); p.busy.append((0, 5.5)); alex = p.enemy(0.0, "ALEX", PRIME, "Alexander Prime", 0, -21.5, 180); p.arrive(1.2, 0, -21.5, 180.0, who=alex, tg=False)
    cc = p.enemy(0.0, "CC", CHASER, "Cruise Chaser", 4, 0, 180, until=30.0, hp=2.9, add=True)
    F.info(18552, "Divine Judgment", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(3.9, "cast", a=alex, id=18552, s=64.7, f=180.0)
    p.mark(0.6, "J Storm"); p.raid(2.7, 18550, 0, base=330, name="J Storm")
    for i in range(20): p.raid(7.0 + 3.0 * i, 18551, 0, base=66, name="J Wave", by=p.helper(6.7 + 3.0 * i, 7.0 + 3.0 * i, 0, 0))
    F.info(18549, "Eternal Darkness", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(4.4, "cast", a=cc, id=18549, s=24.2, f=0.0); p.E(28.8, "act", a=cc, id=18549, x=0, z=0, f=0.0)
    p.camp(4.0, [(["T1"], (-4, -5)), (["T2"], (4, -5)), (HEALS + DPS, (0, 6))], 60.0); p.E(68.9, "act", a=alex, id=18552, x=0, z=0, f=0.0)


# ------------------------------------------------------------------------------------------------ Perfect Alexander
def perfect(p):
    F = p.F; dress(p, 71, True); p.begin(0, 0, 0, up=False); p.busy.append((0, 15)); p.E(0.02, "line", a=BOSS, id=7737, off=True); rest = HEALS + DPS
    p.mark(0.6, "Divine Judgment"); p.E(0.5, "lbfull"); p.E(4.0, "lb"); p.raid(6.0, 18554, 0, base=1000, name="Divine Judgment", by=p.helper(5.6, 6.0, 0, 0)); F.actions["18554"]["Covered"] = 0.2; p.camp(3.5, [(ALL, (0, 4))], 6.5)
    p.arrive(10.0, 0, 0, 0.0, tg=False); p.target(11.0, True)
    def ordained(t, moving): p.say_cast(t, 18558 if moving else 18559, 4.0)
    group = around((0, 8.0), 2.0)
    # ---- the Final Word: led to the light, or driven from the dark
    p.mark(12.0, "The Final Word"); p.say_cast(21.1, 18557, 4.0); q = p.mix(ALL); light, lf, dark, df = q[0], q[1:4], q[4], q[5:8]
    def words(t, d, light, lf, dark, df):
        for who, sid in ((lf, 2152), ([light], 2153), (df, 2154), ([dark], 2155)): p.status(t, who, sid, d)
    def march(t, light, lf, dark, df):
        for who, sid in ((lf, 3055), ([light], 3056), (df, 3057), ([dark], 3058)): p.status(t, who, sid, 4.0)
        must(p, t, "far", lf, "Contact Prohibition: too near the light", on=light, s=21.0); must(p, t, "near", df, "Escape Prohibition: too far from the dark", on=dark, s=5.6)
        for s in lf: p.E(t + 0.05, "march", who=s, on=light, v=True, d=19.0)
        for s in df: p.E(t + 0.05, "march", who=s, on=dark, d=19.0)
    words(21.1, 10.5, light, lf, dark, df); m1 = p.coin(); ordained(28.1, m1); ordained(38.3, not m1)
    where = {light: (0, -15.0), dark: (0, 13.5), **{s: ((i - 1) * 1.3, 9.6) for i, s in enumerate(lf)}, **{s: ((i - 1) * 1.3, 10.6) for i, s in enumerate(df)}}
    step(p, 28.1, where, m1, 1.4); p.go(30.6, where, 31.75, exact=True); march(31.6, light, lf, dark, df); step(p, 38.3, around((0, -1.5), 2.4), not m1, 1.6)
    # ---- Optical Sight, twice
    def sight(t, spread, cast=True, off=0.0):
        """Everyone marked, or two of them: apart, or four and four."""
        if spread: p.icon(t - 5.1, ALL, 139); p.spread(t, 18572, ALL, 6.0, name="Individual Reprobation", base=330); p.go(t - 0.3, {s: at(CLOCK[s] + off, 15.5) for s in ALL}, t + 0.2, exact=True)
        else: a, b = p.one(G1), p.one(G2); p.icon(t - 5.1, [a, b], 62); [p.stack(t, 18573, s, g, 6.0, base=820, name="Collective Reprobation") for s, g in ((a, G1), (b, G2))]; p.camp(t - 0.3, [(G1, (-8, 3)), (G2, (8, 3))], t + 0.2, exact=True)
    p.mark(41.0, "Optical Sight")
    for t in (50.6, 56.7): sp = p.coin(); p.say_cast(t - 2.1, 18570 if sp else 18571, 3.0); sight(t, sp)
    # ---- Fate Calibration alpha: everyone's double shows what will come, and then it does
    def doubles(t, until):
        for i, s in enumerate(ALL): x, z = at(45 * i + 22.5, 8.5); k = p.enemy(t, f"FP{int(t)}{s}", FATE, "Fate Projection", x, z, (45 * i + 202.5) % 360, until=until.get(s, 9e9) if isinstance(until, dict) else until, copies=s); p.tether(t + 0.1, s, k, 98, 6.0)
        return {s: f"0.0:FP{int(t)}{s}" for s in ALL}
    def shown(t, aid, on, x=0.0, z=0.0): p.show_at = None; h = p.helper(t - 0.3, t, x, z); F.info(aid, "", 0, dict(Kind="none")) if str(aid) not in F.actions else None; p.E(t, "act", a=h, id=aid, x=0, z=0, f=0.0, on=on)
    p.mark(60.0, "Fate Calibration alpha"); p.say_cast(69.6, 18555, 5.0); q = p.mix(ALL); defam, share, aggr, others = q[0], q[1], q[2:5], q[5:]
    gone = {defam: 85.6, share: 85.8, **{s: 86.2 for s in aggr}, **{s: 88.2 for s in others}}; F1 = doubles(69.9, gone); p.camp(69.5, [(ALL, (0, 6.5))], 70.5)
    p.cast(94.6, 18556, 21.8); p.busy.append((66, 112)); a1, a2 = p.coin(), p.coin()
    spin = p.r.randrange(0, 180, 45); dirs = [(spin + 45 * i + 180 * p.coin()) % 360 for i in range(4)]; safe = dirs.pop(p.r.randrange(4))
    four = {d: p.enemy(76.6, f"PA{d}", PERFECT, "Perfect Alexander", *at(d, 25.0), (d + 180) % 360, until=95.5) for d in dirs + [safe]}
    for a in four.values(): p.E(76.75, "line", a=a, id=7747)
    lead = four[dirs[0]]; p.say_cast(78.7, 18584, 1.0, by=lead); [shown(78.9, 19213 if a1 else 19214, F1[s]) for s in ALL]
    shown(84.7, 18596, None, *at(45 * ALL.index(defam) + 22.5, 8.5)); shown(85.3, 18598, F1[share]); [shown(85.7, 18597, F1[s]) for s in aggr]
    p.say_cast(86.8, 18858, 1.0, by=four[safe]); [shown(87.0, 18585 if a2 else 18586, F1[s]) for s in others]
    for i, d in enumerate(dirs): p.show(87.9 + 0.5 * i, 18591, by=four[d])
    p.target(97.5, False); p.leave(97.6, tg=False)
    s0 = {defam: at(safe, 18.0)}; left, right = at(safe + 90, 1.0), at(safe - 90, 1.0); ox, oz = at(safe + 180, 17.4)
    for i, s in enumerate(aggr): s0[s] = (ox + right[0] * (2.4 + 0.5 * (i % 2)) + at(safe, 1.0 * (i - 1))[0], oz + right[1] * (2.4 + 0.5 * (i % 2)) + at(safe, 1.0 * (i - 1))[1])
    for i, s in enumerate([share] + others): s0[s] = (ox + left[0] * (2.2 + 0.5 * (i % 2)) + at(safe, 0.7 * (i - 1.5))[0], oz + left[1] * (2.2 + 0.5 * (i % 2)) + at(safe, 0.7 * (i - 1.5))[1])
    def jog(t, moving):
        must(p, t, "moving" if moving else "still", ALL, "stood still in Ordained Motion" if moving else "moved in Ordained Stillness")
        if not moving: return
        v = at(safe, 0.75)
        p.go(t - 0.3, {s: (x - v[0] * (1 if s == defam else -1), z - v[1] * (1 if s == defam else -1)) for s, (x, z) in s0.items()}, t - 0.25, exact=True); p.go(t + 0.4, {s: (x + v[0] * (0.6 if s == defam else -0.6), z + v[1] * (0.6 if s == defam else -0.6)) for s, (x, z) in s0.items()}, t + 0.45, exact=True)
    p.E(99.6, "put", a=BOSS, x=p.X(0), z=p.Z(0), f=0.0, v=True, warp=True); p.E(99.9, "line", a=BOSS, id=7747)
    for t, u, m in ((99.0, 101.2, a1), (103.0, 105.0, a2)): p.go(t, s0, u if not m else t + 0.3, exact=True)
    if not a1: p.go(101.2, s0, 102.6, exact=True)
    if not a2: p.go(105.0, s0, 107.2, exact=True)
    p.show(101.7, 18859 if a1 else 18860); jog(101.8, a1); p.show(105.4, 18859 if a2 else 18860); jog(105.8, a2)
    F.info(18528, "Plaint of Obloquy", 330, circle(30, Centre="target")); p.spread(104.8, 18528, [defam], 30.0, name="Plaint of Obloquy", base=330)
    p.stack(105.3, 18530, share, [share] + others, 4.0, base=560, name="Plaint of Solidarity"); F.info(18529, "Plaint of Severity", 260, SINGLE)
    for s in aggr: p.E(105.9, "act", one=True, a=p.helper(105.6, 105.9, 0, 0, on=s), id=18529, x=0, z=0, f=0.0, on=s, hits=[s])
    for i, d in enumerate(dirs):
        k = p.enemy(104.2, f"PS{d}", PERFECT, "Perfect Alexander", *at(d, 25.0), (d + 180) % 360, until=109.5); p.E(104.35, "line", a=k, id=7747); p.aoe(105.8 + 0.5 * i, 18569, cross(100, 16), by=k, f=(d + 180) % 360, name="Sacrament", base=900)
    p.target(110.8, True)
    def punish(t, mark=True):
        """Three on both tanks together, and one on the other tank alone."""
        if mark: p.mark(t - 8.0, "Ordained Punishment")
        p.say_cast(t, 18578, 3.0); F.info(18579, "Ordained Capital Punishment", 760, circle(4, Centre="target"), Split=True, Share="tanks"); p.icon(t, "T1", 259)
        for i in range(3): p.E(t + 3.1 + 1.1 * i, "act", a=p.helper(t + 2.8 + 1.1 * i, t + 3.1 + 1.1 * i, 0, 0, on="T1"), id=18579, x=0, z=0, f=0.0, on="T1", hits=["T1", "T2"])
        p.camp(t + 2.8, [(TANKS, (0, -11)), (rest, (0, 8))], t + 5.6, exact=True); p.buster(t + 9.2, 18577, 5.0, base=800, name="Ordained Punishment", on="T2", r=5.0, icon=None); p.camp(t + 8.8, [(["T1"], (-9, -8)), (["T2"], (6, -11)), (rest, (0, 8))], t + 9.5)
    punish(120.0)
    # ---- Fate Calibration beta: light and dark, two pairs tied, three jumps, then in to him
    p.mark(134.0, "Fate Calibration beta"); p.say_cast(144.3, 19219, 5.0); q = p.mix(ALL); lb, l1, l2, l3, db, d1, d2, d3 = q
    F2 = doubles(144.6, {l1: 161.2, d1: 161.6, l2: 162.0, d2: 162.4, l3: 163.4, d3: 171.2, lb: 171.8, db: 171.8}); p.camp(144.2, [(ALL, (0, 6.5))], 145.4)
    p.cast(182.3, 19220, 34.8); p.busy.append((141, 212))
    for s in (lb, l1, l2, l3): p.E(157.5, "status", who=F2[s], id=2195, d=20.0, par=0x84)
    for s in (db, d1, d2, d3): p.E(157.5, "status", who=F2[s], id=2195, d=20.0, par=0x85)
    p.tether(157.5, F2[l1], F2[d1], 29, 3.5); p.tether(157.5, F2[l2], F2[d2], 28, 4.3)
    for t, aid, s in ((160.0, 18588, l1), (160.4, 18587, d1), (160.8, 18588, l2), (161.2, 18587, d2), (161.6, 18598, l3)): shown(t, aid, F2[s])
    ja = p.r.randrange(0, 360, 45) if False else 0; jump = [p.enemy(161.4, f"PJ{i}", PERFECT, "Perfect Alexander", *at(ja + o, 19.0), (ja + o + 180) % 360, until=196.6) for i, o in enumerate((-45, 0, 45))]
    for i, a in enumerate(jump): p.E(161.55, "line", a=a, id=7747); p.show(162.6 + 0.02 * i, 18589, by=a)
    sp = p.coin(); p.show(168.0, 18592 if sp else 18593, by=jump[1]); [shown(170.1, 18594 if sp else 18595, F2[s]) for s in (lb, db)]; p.show(173.5, 18590, by=jump[1])
    p.target(185.2, False); p.leave(185.3, tg=False); words(183.0, 4.2, lb, [l1, l2, l3], db, [d1, d2, d3])
    # as the light and the dark have it: the lit walk at one, the dark are walked from the other
    first = {lb: (-8.0, -16.0), db: (14.0, 0.0), l1: (11.0, -2.0), l2: (11.0, -1.4), l3: (10.4, -2.4), d2: (11.0, -2.0), d1: (11.0, 2.0), d3: (11.0, 0.0)}
    p.go(186.4, first, 187.45, exact=True); march(187.3, lb, [l1, l2, l3], db, [d1, d2, d3])
    for who, sid, tid in (((l1, d1), RESTRAIN, 29), ((l2, d2), ARREST, 28)): p.status(187.4, who, sid, 6.1); p.tether(187.4, *who, tid, 6.1)
    must(p, 193.5, "far", [l1], "Restraining Order: too close", on=d1, s=28.5, both=True); must(p, 193.5, "near", [l2], "House Arrest: too far apart", on=d2, s=5.2, both=True)
    p.status(187.4, l3, SHARED, 6.1); five = [l3, l1, l2, d2, d3]; p.stack(193.5, 18530, l3, five, 4.0, base=560, name="Plaint of Solidarity")
    p.go(193.1, {**around((0, -13.0), 0.9, five), d1: (0, 18.2), lb: (-13.0, 13.0), db: (13.0, 13.0)}, 194.75, exact=True)
    for a, s in zip(jump, (db, d1, lb)): F.info(18565, "J Jump", 420, circle(10, Centre="target")); p.E(194.5, "act", one=True, a=a, id=18565, x=0, z=0, f=0.0, on=s, hits=[s], pick="far")
    p.E(196.4, "put", a=BOSS, x=p.X(0), z=p.Z(0), f=0.0, v=True, warp=True); p.E(196.7, "line", a=BOSS, id=7747); p.show(198.5, 18861 if sp else 18862); sight(200.6, sp)
    p.aoe(205.5, 18566, donut(8, 60), by=BOSS, name="Radiant Sacrament", base=900); p.go(205.0, around((0, 0), 4.0), 205.8, exact=True); p.target(210.5, True)
    punish(218.8)
    # ---- trines: five rows of five, eight yalms apart, in three goes; then all together
    def trines(t, n):
        p.mark(t - 6.0, "Almighty Judgment"); p.say_cast(t, 18574, 3.0); set_ = {}
        while True:
            o, way, sx, sz = p.mix([0, 1, 2]), p.one([1, -1]), p.one([1, -1]), p.one([1, -1]); kind = lambda c: o[(c[0] + way * c[1]) % 3]; pockets = [(0, 0), (sx, 0), (0, sz), (sx, sz)]
            both = [(a, b) for a in pockets for b in pockets if kind(a) == 2 and kind(b) == 0 and abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1]
            if both: a, b = p.one(both); break
        for i in range(-2, 3):
            for j in range(-2, 3):
                g = o[(i + way * j) % 3]; set_[i, j] = g; x, z = 8.0 * i, 8.0 * j; h = p.helper(t + 4.0 + 2 * g, t + 11.4 + 2 * g, x, z)
                p.E(t + 4.6 + 2 * g, "cast", a=h, id=18575, s=1.2, f=0.0); p.show(t + 6.1 + 2 * g, 18575, by=h); p.aoe(t + 11.2 + 2 * g, 18576, circle(6), x, z, name="Almighty Judgment", base=900)
        p.camp(t + 10.4, [(ALL, (8.0 * a[0], 8.0 * a[1]))], t + 13.35 - 1.5, exact=True); p.camp(t + 15.0 - 0.4, [(ALL, (8.0 * b[0], 8.0 * b[1]))], t + 16.6, exact=True)
        mark = p.one(rest); p.stack(t + 16.3, 18580, mark, ALL, 6.0, base=1300, name="Irresistible Grace", s=5.0, by=BOSS); p.icon(t + 11.3, mark, 62)
        p.camp(t + 12.9, [(ALL, (8.0 * b[0] * 0.55 + 8.0 * a[0] * 0.45, 8.0 * b[1] * 0.55 + 8.0 * a[1] * 0.45))], t + 12.95)
    trines(238.2, 0); punish(264.6); trines(283.7, 1)
    # ---- Temporal Interference: one after another into a prison of their own; he has to be dead before the last
    p.mark(306.0, "Temporal Prison"); p.say_cast(314.8, 18582, 5.0); order = ["H1", "D4", "D3", "H2", "D2", "D1", "T2"]; p.cast(359.6, 18583, 41.6); p.busy.append((317, 361)); 
    F.info(19278, "Temporal Prison", 1, circle(4, Centre="caster")); F.soaks["19278"] = dict(Assigned=True, Count=1, Max=1, Unsoaked=400)
    for i, s in enumerate(order):
        t = 328.4 + 5.03 * i; xz = at(45 * (i + 1), 12.0); p.E(t - 8.0, "state", a=f"0.0:FL{i + 1}", val=0x04000840); p.E(t, "state", a=f"0.0:FL{i + 1}", val=0x10002000)
        p.E(t, "act", a=p.helper(t - 0.3, t, *xz), id=19278, x=p.X(xz[0]), z=p.Z(xz[1]), f=0.0, hits=[s]); p.status(t + 0.1, s, PRISON, 361.0 - t); p.go(t - 0.6, {s: xz}, 361.5, exact=True)
    F.info(18583, "Temporal Prison", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(359.6, "act", a=BOSS, id=18583, x=0, z=0, f=0.0)


FIGHT.part_name, FIGHT.killed = "Living Liquid", True; FIGHT.hp = 26.0
FIGHT.soaks["18512"] = dict(Assigned=True, Count=3, Max=3, Unsoaked=9999, Inside=True)      # Enumeration: three, or whoever is in it dies
PARTS = [(FIGHT, liquid),
         (FIGHT.part("Cruise Chaser and Brute Justice", JUSTICE, "Brute Justice", 232.0, auto=18811, hp=27.4), robots),
         (FIGHT.part("Alexander Prime", PRIME, "Alexander Prime", 222.0, auto=18812, hp=90.0, killed=False), prime),
         (FIGHT.part("Brute Justice and Cruise Chaser", JUSTICE, "Brute Justice", 70.0, start=(-4, 0), auto=18811, hp=7.0), adds),
         (FIGHT.part("Perfect Alexander", PERFECT, "Perfect Alexander", 362.0, auto=19083, hp=78.0), perfect)]
