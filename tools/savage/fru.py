"""Futures Rewritten (Ultimate), whole: Fatebreaker, Usurper of Frost, the Ice Veil, Oracle of Darkness, the two of them, Pandora.

When things happen: cactbot's timeline and BossMod's states. Shapes, who takes what and where they stand: BossMod's modules and the
notes of the Splatoon scripts for it. Diamond Dust, Light Rampant, Apocalypse and Darklit Dragonsong: the simulator's own scenarios of
those, taken from recordings. Ultimate Relativity, Crystallize Time and Pandora are the fights of those names, played here as they are.
What none of them say is guessed and is listed in NOTES.md. Each stretch's clock is its own.
"""
import re
from lib import *
import crystallize, pandora, relativity

FATED, PREY, FETTERS, MORTAL = 4166, 1051, 2304, 4372; THIN, STEEPED, CHAINS, CURSE, WEIGHT = 911, 2257, 4157, 4158, 4159
WATER, WATERMARK, LIGHTDOWN, DARKDOWN = 2461, 2458, 4164, 3323; GAIA = (0x100041F53, [0x0, 0x10001])
FULL = circle(100.0, Centre="caster"); rest = HEALS + DPS; OUT, BACK = 7737, 7747; IMAGE, MIRROR = 0x459C, 0x45A0
FIGHT = Fight("fru", "Futures Rewritten (Ultimate)", 1238, 0x459B, "Fatebreaker", 162.0, radius=20.0, auto=40116, start=(0, 0), hp=33.5, bugs=crystallize.BUGS, heads=crystallize.HEADS)
SPACED = {"T1": 0, "T2": 90, "H1": 270, "H2": 180, "D1": 225, "D2": 135, "D3": 315, "D4": 45}      # tanks and healers on the cardinals, their partners a step on
MATE = {"T1": "D4", "T2": "D2", "H1": "D3", "H2": "D1"}


def must(p, t, n, a, b, s, text): p.E(t, "must", n=n, hits=[a], on=b, s=s, text=text, v=True)
def around(c, r, seats): return {s: (c[0] + at(360 / len(seats) * i, r)[0], c[1] + at(360 / len(seats) * i, r)[1]) for i, s in enumerate(seats)}
def fade(p, t, who, on): p.E(t, "line", a=who, id=BACK if on else OUT, **({} if on else {"off": True}))
def parts(p, t, who, flags): p.E(t, "ctl", a=who, c=0x31, p=[flags, 0, 0, 0])
def local(q, x, z): return turn((x, z), q)
def spun(d): return max(1, int(round((((180 - d) / 360) % 1.0) * 65535)))      # the way an object faces, as the game writes it
def octant(o, r): return at(45.0 * o, r)


# ------------------------------------------------------------------------------------------------ Fatebreaker
def fates(p):
    F = p.F; p.sky(0.0, 2, 0.0); p.begin(0, 0, 0); home = [(["T1"], (0, -7)), (["T2"], (3.5, 6)), (rest, (0, 7))]
    def cyclone(t, cast, spread, by, aids, r=8.0):
        """Cyclonic Break: a cone at each, turned on three times; with the second of them a blast on everybody, or one to every two."""
        p.say_cast(t - 0.7, aids[1 if spread else 0], cast, by=by); p.aimed(t, 40145, cone(60, 23), ALL, base=190, name="Cyclonic Break", keep=f"CB{int(t)}")
        for k in (1, 2, 3):
            for i in range(8): p.aoe(t + 2.0 * k, 40146, cone(50, 23), like=f"CB{int(t)}{i}", spin=22.5 * k, name="Cyclonic Break", base=600)
        p.go(t - 0.6, {s: at(a, r) for s, a in SPACED.items()}, t + 0.15, exact=True)
        if spread: p.spread(t + 2.0, 40149, ALL, 6.0, base=210, name="Sinsmite"); then = {s: at(a, r + 1.4) for s, a in SPACED.items()}
        else:
            two = p.one([list(MATE), list(MATE.values())])
            for s, m in MATE.items(): lead = s if s in two else m; p.stack(t + 2.0, 40147, lead, [s, m], 6.0, base=430, name="Sinsmoke")
            then = {**{s: at(SPACED[s], r) for s in MATE}, **{m: at(SPACED[s] + 4, r) for s, m in MATE.items()}}
        p.go(t + 1.6, then, t + 2.15, exact=True)
        for k, o in ((2, 22.5), (3, 0)): p.go(t + 2.0 * k - 0.4, {s: turn(c, o) for s, c in then.items()}, t + 2.0 * k + 0.15, exact=True)
    p.camp(4.0, home, 8.0); p.mark(6.5, "Cyclonic Break"); cyclone(14.6, 6.5, p.coin(), None, (40144, 40148)); p.camp(22.8, home, 34.0)
    p.buster(24.4, 40168, 5.0, base=700, name="Powder Mark Trail", on="T1", gives=[(FATED, 16.2)]); F.info(40169, "Burn Mark", 420, circle(10, Centre="target"))
    def burn(t): [p.E(t, "act", one=True, a=p.helper(t - 0.3, t, 0, 0, on=s), id=40169, x=0, z=0, f=0.0, on=s, hits=[s]) for s in TANKS]
    # ---- Utopian Sky: eight copies round the edge, and one of the four ways through is spared
    p.mark(30.5, "Utopian Sky"); p.show(28.5, 40173); spread = p.coin(); p.say_cast(35.2, 40155 if spread else 40154, 4.0); p.leave(35.4); clone = [p.enemy(35.6, f"SKY{i}", IMAGE, "Fatebreaker's Image", *at(45 * i, 19.6), (45 * i + 180) % 360, until=52.6) for i in range(8)]
    safe = p.r.randrange(4); burn(40.6); p.go(39.4, {**{s: at(q, 18.2) for s, q in (("H1", 270), ("H2", 90), ("D1", 225), ("D2", 135), ("D3", 315), ("D4", 45))}, "T1": (0, -6), "T2": (0, 6)}, 40.9, exact=True)
    for i in range(4):
        if i == safe: continue
        k = i + 4 * p.r.randrange(2); p.E(40.4, "state", a=clone[k], model=4); p.say_cast(49.5, 40158, 9.0, by=clone[k]); p.aoe(50.5, 40157, rect(50, 16), by=clone[k], f=(45 * k + 180) % 360, name="Blasting Zone", base=2000)
    one, two = ["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"]; ends = ((one, 45 * safe), (two, 45 * safe + 180))
    if spread: p.spread(50.4, 40160, ALL, 5.0, base=240, name="Sinbound Thunder III"); p.go(48.6, {s: at(q + o, r) for g, q in ends for s, (o, r) in zip(g, ((0, 18.8), (0, 12.6), (-18, 18.6), (18, 18.6)))}, 50.7, exact=True)
    else: [p.stack(50.4, 40159, g[1], g, 6.0, base=720, name="Sinbound Fire III") for g, _ in ends]; p.go(48.6, {s: c for g, q in ends for s, c in around(at(q, 16.5), 0.7, g).items()}, 50.7, exact=True)
    mid = p.enemy(48.0, "MID", IMAGE, "Fatebreaker's Image", 0, 0, 180, until=62.8); cyclone(56.6, 7.0, p.coin(), mid, (40329, 40330))
    # ---- Turn of the Heavens: a line each way, thrown to the side whose fires stay small, four with each of two held in the air
    p.mark(56.8, "Turn of the Heavens"); red = p.coin(); hot = p.one([1, -1]); s = -hot if red else hot      # flames on the hot side; the ones that grow are those he calls
    call = p.enemy(56.6, "CALL", IMAGE, "Fatebreaker's Image", 0, -19.5, 180, until=66.0); p.say_cast(63.8, 40150 if red else 40151, 7.0, by=call); la = p.enemy(56.6, "BSL", IMAGE, "Fatebreaker's Image", -19.5, 0, 90, until=68.2); fi = p.enemy(62.6, "BSF", IMAGE, "Fatebreaker's Image", 0, 19.5, 0, until=74.4)
    for side, base, nm in ((hot, 0x459D, "Halo of Flame"), (-hot, 0x459E, "Halo of Levin")):
        for j, q in enumerate((30, 90, 150)):
            x, z = at(q, 13.0); h = p.enemy(57.5, f"HALO{'E' if side > 0 else 'W'}{j}", base, nm, x * side, z, 180, until=75.6); big = side != s; p.aoe(74.9, 40153 if big else 40152, circle(10 if big else 5), s=7.9, by=h, name="Brightfire", base=900)
    p.aoe(64.8, 40163, line(40, 10), by=None, x=0, z=0, f=90, s=7.9, name="Burnt Strike", base=900); p.E(64.8, "play", a=la, id=40163); p.aoe(66.5, 40164, line(40, 20), f=90, s=1.7, name="Burnout", base=900)
    p.aoe(70.8, 40161, line(40, 10), f=0, s=7.9, name="Burnt Strike", base=900); p.E(70.8, "play", a=fi, id=40161)
    up, dn = ["T1", "H1", "D3", "D4"], ["T2", "H2", "D2", "D1"]; held = [p.one(up), p.one(dn)]; bf = [p.enemy(62.0, f"BOF{i}", IMAGE, "Fatebreaker's Image", x, z, 90 if x < 0 else 270, until=79.4) for i, (x, z) in enumerate(((-19.4, -5.4), (19.4, 5.4)))]
    for a, h, k in zip(bf, held, (0, 1)): p.tether(62.2, a, h, 249, 13.2); p.status(62.2, h, PREY, 13.2); p.cast(74.8, 40165, 10.0, by=a); p.E(75.4, "play", a=a, id=40171); p.status(75.4, h, FETTERS, 3.4); p.show(78.5, 40166, by=a)
    lane = lambda g, x, z: around((x * s, z), 0.6, g)
    p.go(64.3, {x: (at(SPACED[x], 8)[0] * 0.8, k * 8.0) for k, g in ((-1, up), (1, dn)) for x in g}, 64.95, exact=True); p.go(66.0, {**lane(up, 4.0, -12.0), **lane(dn, 4.0, 12.0)}, 66.7, exact=True); p.go(70.2, {**lane(up, 7.0, -5.4), **lane(dn, 7.0, 5.4)}, 70.95, exact=True); p.go(72.3, {**lane(up, 2.6, -5.4), **lane(dn, 2.6, 5.4)}, 72.9, exact=True)
    F.info(40162, "Blastburn", 180, circle(80.0, Centre="caster")); F.knocks["40162"] = dict(Distance=15.0, From="facing", Delay=0.3, All=True)
    p.E(72.8, "act", a=p.helper(72.5, 72.8, 0, 0, 90.0 if s > 0 else 270.0), id=40162, x=p.X(0), z=p.Z(0), f=90.0 if s > 0 else 270.0, hits=list(ALL))
    p.go(78.2, {**lane(up, 17.4, -5.4), **lane(dn, 17.4, 5.4)}, 78.8, exact=True); [p.stack(78.6, 40167, h, g, 6.0, base=720, name="Sinsmoke") for h, g in zip(held, (up, dn))]
    p.arrive(79.0, 0, -4, 0.0, tg=False); p.target(79.8, True); p.camp(83.0, home, 92.0); p.raid(86.0, 40170, 5.0, base=300, name="Burnished Glory")
    # ---- Fall of Faith: four tied one after another, a cone shared behind each or three to be kept apart
    p.mark(90.0, "Fall of Faith"); p.move(89.0, BOSS, 0, 0, 0); seats = p.mix(ALL); tied, help_ = seats[:4], sorted(seats[4:], key=["H1", "H2", "T1", "T2", "D1", "D2", "D3", "D4"].index); fire = [p.coin() for _ in tied]; groups = {-1: [tied[0], tied[2]] + help_[:2], 1: [tied[1], tied[3]] + help_[2:]}
    p.go(94.0, {x: (g * (5.5 if j < 2 else 7.0), (0, 0, -2.4, 2.4)[j] + (0 if j else 0.0)) for g, m in groups.items() for j, x in enumerate(m)}, 104.6, exact=True); p.go(105.0, {x: (5.5 if j < 2 else 7.0, (0, 0, -2.4, 2.4)[j]) for j, x in enumerate(groups[1])}, 107.5, exact=True)
    for i, x in enumerate(tied):
        g = -1 if i % 2 == 0 else 1; came = 92.4 + 2.0 * i; hit, tie = (105.5, 108.4, 110.8, 113.3)[i], (102.2, 105.2, 107.5, 109.9)[i]; src = BOSS if i == 0 else p.enemy(came - 0.3, f"FOF{i}", IMAGE, "Fatebreaker's Image", *((0, -9), (0, 9), (0, -9))[i - 1] if i != 3 else (0, -13), 180 if i != 2 else 0, until=hit + 1.4)
        p.cast(101.4 if i == 0 else came + 9.0, 40137 if fire[i] else 40140, 9.0, by=src); p.tether(came, src, x, 249 if fire[i] else 287, hit - came); p.status(came, x, PREY, tie - came); p.E(tie, "play", a=src, id=40171); p.status(tie, x, FETTERS, hit - tie); p.show(hit - 0.4, 40138 if fire[i] else 40141, by=src)
        spot = (g * 5.5, 0.0); m = [q for q in groups[g] if q != x]; last = (109.95, 112.45)[i % 2] if i < 2 else hit + 0.15; p.go(tie - 0.5 if i > 1 else tie + 2.0, {x: spot}, last if i > 1 else hit + 0.2, exact=True); a = p.helper(hit - 0.3, hit, 0, 0, on=x)
        if fire[i]: p.stack(hit, 40156, m[0], m, base=560, name="Sinblaze", shape=cone(60, 90, Inner=1.5), by=a); p.go(hit - 0.7, around((g * 8.4, 0), 0.4, m), last, exact=True)
        else:
            F.info(40143, "Bow Shock", 230, cone(60, 120, Inner=1.5), AimFirst=True); p.go(hit - 0.7, {q: (spot[0] + x_, z_) for q, (x_, z_) in zip(m, ((g * 2.6, 0), (0, -2.8), (0, 2.8)))}, last, exact=True)
            for q in m: p.E(hit, "act", one=True, a=a, id=40143, x=0, z=0, f=0.0, on=q, hits=[q])
        F.info(40142, "Sinsmite", 210, SINGLE); p.E(hit + 0.5, "act", a=a, id=40142, x=0, z=0, f=0.0, on=x, hits=[x])
    p.camp(117.5, home, 134.0); p.raid(121.3, 40170, 5.0, base=300, name="Burnished Glory"); p.buster(129.9, 40168, 5.0, base=700, name="Powder Mark Trail", on="T1", gives=[(FATED, 16.2)])
    # ---- Burnt Strike and three towers for six, on one side; the tanks and their marks on the other
    p.mark(131.0, "Explosion"); p.show(132.3, 40173); p.move(132.3, BOSS, 0, 0, 0); hot = p.coin(); d = p.one([1, -1]); counts = p.one([(1, 2, 3), (1, 3, 2), (2, 1, 3), (2, 3, 1), (3, 1, 2), (3, 2, 1), (2, 2, 2), (4, 1, 1), (1, 4, 1), (1, 1, 4)]); six = p.mix(rest); ids = {1: 40131, 2: 40122, 3: 40123, 4: 40124} if hot else {1: 40135, 2: 40125, 3: 40126, 4: 40127}
    p.aoe(141.3, 40129 if hot else 40133, line(40, 10), f=0, s=6.5, name="Burnt Strike", base=900); p.E(141.3, "play", a=BOSS, id=40129 if hot else 40133); where, near = {}, {}; i = 0; p.busy.append((134, 142))
    for n, z in zip(counts, (-10.0, 0.0, 10.0)):
        g = six[i:i + n]; i += n; p.tower(145.1, ids[n], 13.6 * d, z, 4.0, g, s=10.5, count=n, name=f"Explosion ({n})", base=200 if n > 1 else 230, fail=9999, exact=False); spots = around((13.6 * d, z), 1.0 if n > 1 else 0.0, g); where.update(spots); near.update({x: (1.4 * d, c[1]) for x, c in spots.items()})
    if hot:
        F.info(40130, "Blastburn", 180, rect(40, 50, Centre="caster")); F.knocks["40130"] = dict(Distance=15.0, From="facing", Delay=0.3, All=False)
        for side, who in ((d, six), (-d, TANKS)): p.E(143.1, "act", a=p.helper(142.8, 143.1, 0, 0, 90.0 if side > 0 else 270.0), id=40130, x=p.X(0), z=p.Z(0), f=90.0 if side > 0 else 270.0, hits=list(who))
        p.go(140.7, {**{x: (6.6 * d, c[1]) for x, c in where.items()}, "T1": (-6.6 * d, -7), "T2": (-6.6 * d, 7)}, 141.45, exact=True); p.go(142.7, {**near, "T1": (-1.8 * d, -7), "T2": (-1.8 * d, 7)}, 143.2, exact=True)
    else: p.aoe(143.1, 40134, line(40, 20), f=0, s=8.2, name="Burnout", base=900); p.go(140.7, {**where, "T1": (-12.0 * d, -9), "T2": (-12.0 * d, 9)}, 143.3, exact=True)
    p.go(144.8, where, 145.3, exact=True); burn(146.1); p.go(145.7, {"T1": (-13.5 * d, -9.5), "T2": (-13.5 * d, 9.5)}, 146.3, exact=True); p.camp(150.0, home, 156.0)
    p.mark(148.0, "Enrage"); p.enrage(160.2, 40128, 10.0, "Burnished Glory")


# ------------------------------------------------------------------------------------------------ Usurper of Frost
def frost(p):
    F = p.F; p.sky(0.0, 35, 0.0); p.map(0.0, 23, 0x00020001); p.actors[BOSS]["Parts"] = 0xF0; p.begin(0, 0, 0, up=False); p.target(4.1, True); home = [(["T1"], (0, -8)), (["T2"], (3.5, 7)), (rest, (0, 8))]; p.camp(6.0, home, 24.0)
    p.mark(8.5, "Quadruple Slap"); p.buster(15.3, 40191, 5.0, base=900, name="Quadruple Slap", on="T1", icon=None); p.buster(19.4, 40192, 2.5, base=900, name="Quadruple Slap", on="T2", icon=None)
    # ---- Diamond Dust: in or out, then stars to leave behind, thrown between the icicles, round the rim, and the ice
    D = lambda x: x + 23.8; p.mark(24.0, "Diamond Dust"); p.move(D(0.7), BOSS, 0, 5, 180); p.say_cast(28.8, 40180, 3.0); p.map(D(7.05), 0, 0x00020001); p.map(D(11.15), 0, 0x00080004); p.raid(35.9, 40197, 5.0, base=360, name="Diamond Dust"); p.camp(33.0, home, D(15.5))
    first, axe, still, m, g = p.r.randrange(4), p.coin(), p.coin(), p.r.randrange(8), p.r.randrange(8); stones = p.one([SUP, DPS]); base = dict(zip(["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"], [0, 2, 6, 4, 5, 3, 7, 1]))
    def clock(s): want = (first + (s in stones)) & 1; return (base[s] + (0 if base[s] & 1 == want else 7 if s in SUP else 1)) % 8
    cl = {s: clock(s) for s in ALL}; plain = [s for s in ALL if s not in stones]; me = p.enemy(D(8.2), "OR", MIRROR, "Oracle's Reflection", 0, 0, 180, until=D(53.5), parts=0xFC); p.E(D(8.33), "line", a=me, id=4566); p.target(D(15.1), False); p.E(D(15.22), "line", a=BOSS, id=4581, off=True); p.busy.append((D(15), D(52.4)))
    parts(p, D(15.93), me, 0xF9); parts(p, D(22.33), me, 0xFC); p.aoe(D(20.95), 40202 if axe else 40203, circle(16) if axe else donut(4, 20), s=6.0, by=me, name="Axe Kick" if axe else "Scythe Kick", base=2000); p.icon(D(15.13), stones, 345)
    p.go(D(20.5), {s: octant(cl[s], (16 if axe else 0) + (3 if s in stones else 1) - (0.2 if axe else 0)) for s in ALL}, D(21.75), exact=True); p.baited(D(21.7), 40206, cone(60, 30), ["near"] * 4, base=280, name="the House of Light", stands=sorted(plain, key=lambda s: cl[s]))
    drop = {s: octant(cl[s], (18.8 if axe else 8) if s in stones else (4 if axe else 1)) for s in ALL}; p.go(D(23.0), drop, D(23.4), exact=True); p.spread(D(23.35), 40199, stones, 5.0, base=230, name="Frigid Stone")
    for t, offs in ((23.7, (0, 4)), (27.7, (1, 3, 5, 7)), (31.7, (2, 6))): [p.aoe(D(t), 40198, circle(10), *octant(first + o, 16), s=9.0, name="Icicle Impact", base=900) for o in offs]
    for s in stones: p.drop(D(23.35), f"FS{s}", s); [p.aoe(D(30.35), a, sh, f=f, s=4.9, mark=f"FS{s}", name="Frigid Needle", base=900) for a, sh, f in ((40200, circle(5), 0.0), (40201, cross(40, 5), 0.0), (40201, cross(40, 5), 45.0))]
    G1_, G2_ = ["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"]; o1 = 0 if first == 0 else first + 4; octs = {**{s: o1 for s in G1_}, **{s: o1 + 4 for s in G2_}}; cursed = (m - first) % 4 == 0; stars = [drop[s] for s in stones]
    def clearance(c): return min(min(math.dist(c, q) - 5, *(abs((c[0] - q[0]) * math.cos(math.radians(a)) + (c[1] - q[1]) * math.sin(math.radians(a))) - 2.5 for a in (0, 45, 90, 135))) for q in stars)
    def edge(o): o = o + (1 / 3 if cursed else 0); return max((o + k / 50 * 25 / 45 for k in range(-50, 51)), key=lambda q: (round(clearance(octant(q, 18.6)), 1), -abs(q - o)))
    safe = {o: edge(o) for o in (o1, o1 + 4)}; rot = {o: 1 if cursed or (lambda a, b: a[0] * b[0] + a[1] * b[1])(octant(o + 2, 1), octant(m, 10)) < 0 else -1 for o in safe}
    def rim(o, k): return octant(o + (1 / 3 if cursed else 0) + rot[o] * k * 0.5, 17.8)
    both = lambda f: {s: c for o, grp in ((o1, G1_), (o1 + 4, G2_)) for s, c in around(f(o), 0.5, grp).items()}
    p.go(D(27.2), {s: (c[0] * 1.0, c[1]) for s, c in both(lambda o: octant(safe[o], 3.0)).items()}, D(27.75), exact=True); p.E(D(25.33), "put", a=BOSS, x=p.X(0), z=p.Z(0), f=180.0, v=True, warp=True); fade(p, D(25.46), BOSS, True); p.push(D(27.6), 40207, 12.0, base=150, name="Heavenly Strike", by=BOSS); p.E(D(30.65), "line", a=BOSS, id=4581, off=True)
    p.go(D(30.0), both(lambda o: octant(safe[o], 18.6)), D(30.5), exact=True); mx, mz = octant(m, 10); p.E(D(24.48), "turn", a=me, f=float(45 * m)); p.E(D(25.15), "put", a=me, x=p.X(mx), z=p.Z(mz), f=float((45 * m + 180) % 360), v=True); p.say_cast(D(30.8), 40208, 5.0, by=me)
    for k in range(4):
        t = D(31.7 + 4.7 / 3 * k); p.go(t - 0.35, both(lambda o: rim(o, k)), t + 0.05, exact=True)
        for h, grp in (("H1", G1_), ("H2", G2_)):
            p.stack(t, 40209, h, grp, 6.0, base=430, name="Sinbound Holy"); q = f"SH{k}{h}"; p.drop(t - 0.02, q, h); p.E(t + 0.9, "obj", a=f"0.0:{q}", id=0x1EBC4F, x=p.X(0), z=p.Z(0), at=f"mark:{q}", tl=1, tgt=5); p.zone(t + 2.4, q, "circle", 0, 0, 6.0, d=10.0, kills=False, hurts=70, why="what the light left", mark=q); p.E(t + 13.0, "unobj", a=f"0.0:{q}")
    last = 5 if cursed else 4; p.go(D(39.4), both(lambda o: (lambda c: (c[0] * 17 / 18, c[1] * 17 / 18))(rim(o, last))), D(40.2), exact=True); pools = [rim(o, k) for o in safe for k in range(4)]
    gx, gz = octant(g, 19.8); p.E(D(32.75), "put", a=BOSS, x=p.X(gx), z=p.Z(gz), f=float((45 * g + 180) % 360), v=True, warp=True); fade(p, D(32.87), BOSS, True); F.info(40185, "Shining Armor", 0, circle(100.0, Centre="caster"), Gaze="away"); p.E(D(40.05), "act", a=BOSS, id=40185, x=0, z=0, f=0.0); p.show(D(40.05), 40184, by=me)
    parts(p, D(34.9), BOSS, 0xFC); parts(p, D(40.17), me, 0xF0); p.map(D(40.17), 23, 0x00200010); p.status(D(40.17), ALL, THIN, 12.3, par=320); parts(p, D(42.9), me, 0xF3); p.E(D(43.0), "line", a=BOSS, id=4581, off=True); p.E(D(47.28), "state", a=me, model=5); parts(p, D(48.57), me, 0xF0); p.E(D(49.54), "state", a=me, model=0)
    # Behind her or in front of her, and then the other: as near the line between as is safe, out of the pools.
    def backed(c): dx, dz = c[0] - mx, c[1] - mz; r = math.hypot(dx, dz); a = abs((deg(dx, dz) - 45 * m + 180) % 360 - 180); return r, a
    grid = [(x / 2, z / 2) for x in range(-37, 38) for z in range(-37, 38) if math.hypot(x / 2, z / 2) <= 18.0 and all(math.dist((x / 2, z / 2), q) > 6.9 for q in pools)]
    B = [c for c in grid if backed(c)[0] * math.sin(math.radians(max(0.0, min(90.0, 45 - backed(c)[1])))) > 1.3 and backed(c)[1] < 45]; Fr = [c for c in grid if backed(c)[1] > 45 and backed(c)[0] * math.sin(math.radians(min(90.0, backed(c)[1] - 45))) > 1.3]
    if not B: B = [c for c in ((x / 2, z / 2) for x in range(-37, 38) for z in range(-37, 38)) if math.hypot(*c) <= 18.0 and backed(c)[1] < 35 and backed(c)[0] > 3]
    b, fr = min(((b, f) for b in B for f in Fr if math.dist(b, f) < 9), key=lambda q: math.dist(*q) + 0.05 * math.hypot(*q[0])); front, back = (40193, 40196) if still else (40195, 40194); f0 = float((45 * m + 180) % 360); f1 = float(45 * m); one_, two_ = (b, fr) if still else (fr, b)
    if still: p.aoe(D(46.55), 40193, cone(30, 270), by=me, f=f0, s=3.5, name="Twin Stillness", base=2000); p.aoe(D(48.65), 40196, cone(40, 90), by=me, f=f1, name="Twin Stillness", base=2000)
    else: p.aoe(D(46.55), 40194, cone(40, 90), by=me, f=f1, s=3.5, name="Twin Silence", base=2000); p.aoe(D(48.65), 40195, cone(30, 270), by=me, f=f0, name="Twin Silence", base=2000)
    p.go(D(45.9), around(one_, 0.4, ALL), D(46.75), exact=True); p.go(D(48.2), around(two_, 0.4, ALL), D(48.8), exact=True); p.E(D(51.74), "line", a=me, id=4580, off=True); p.map(D(52.17), 23, 0x00400001); parts(p, D(51.9), BOSS, 0xF0); p.E(D(52.1), "put", a=BOSS, x=p.X(0), z=p.Z(0), f=0.0, v=True, warp=True); fade(p, D(52.17), BOSS, True); p.target(76.2, True)
    # ---- Hallowed Ray, and the mirrors
    p.mark(77.0, "Hallowed Ray"); who = p.one(rest); p.icon(78.4, who, 525); p.cast(83.3, 40210, 5.0); p.stack(83.9, 40211, who, ALL, base=1350, name="Hallowed Ray", shape=rect(65, 6), by=BOSS); p.go(83.0, around((0, 9), 0.7, ALL), 84.1, exact=True); p.camp(86.5, home, 94.0)
    p.mark(89.0, "Mirror, Mirror"); q = p.r.randrange(8) * 45; reds = p.one([(90, 270), (90, 180), (180, 270)]); p.say_cast(93.0, 40179, 3.0); melee, far = ["T1", "T2", "D1", "D2"], ["H1", "H2", "D3", "D4"]
    slot = lambda a: 1 + int((a % 360) // 45); p.map(93.5, slot(q), 0x00020001); [p.map(99.5, slot(q + r), 0x02000100) for r in reds]; blue = p.enemy(93.6, "MB", 0x45A1, "Frozen Mirror", *at(q, 20), (q + 180) % 360, until=121.0); rm = [p.enemy(99.6, f"MR{i}", 0x45A1, "Frozen Mirror", *at(q + r, 20), (q + r + 180) % 360, until=121.0) for i, r in enumerate(reds)]
    bx, bz = at(q + 180, 9.0); p.move(97.0, BOSS, bx, bz, (q) % 360, speed=6.0); p.camp(100.0, [(["T1"], at(q + 180, 14.5)), (["T2"] + DPS[:2], at(q + 180, 6.0)), (far, at(q, 9.0))], 103.0)
    p.aoe(107.1, 40203, donut(4, 20), s=6.0, by=BOSS, name="Scythe Kick", base=2000); p.aoe(107.1, 40204, donut(4, 20), by=blue, name="Reflected Scythe Kick", base=2000); p.busy.append((96, 108.5))
    def mirrored(c, face, dirs, d): return [(c[0] + at(face + o, d)[0], c[1] + at(face + o, d)[1]) for o in dirs]      # so far from a source, each this way off from where it points
    def light(t, src, seats, c, spots, moved): p.baited(t, 40206, cone(60, 30), ["near"] * 4, base=280, name="the House of Light", by=src, stands=seats); p.go(t - (1.1 if moved else 1.2), dict(zip(seats, spots)), t + 0.15, exact=True)
    light(107.8, BOSS, melee, None, mirrored((bx, bz), q + 180, (-40, 40, -84, 84), 3.0), False); light(107.8, blue, far, None, mirrored(at(q, 20), q + 180, (-68, 68, -30, 30), 3.6), False)
    for i, (r, seats) in enumerate(zip(reds, (melee, far) if (reds != (90, 180)) else (far, melee))):
        other = reds[1 - i]; o = (other - r + 540) % 360 - 180; sd = 1 if o < 0 else -1; dirs = (-68, 68, -30, 30) if abs(o) == 180 else (-68 * sd, 76 * sd, -28 * sd, 8 * sd)
        p.aoe(117.2, 40205, donut(4, 20), by=rm[i], s=9.9, name="Reflected Scythe Kick", base=2000); light(117.8, rm[i], seats, None, mirrored(at(q + r, 20), q + r + 180, dirs, 3.6), True)
    [p.map(119.5, slot(a), 0x00080004) for a in (q, *(q + r for r in reds))]; p.move(120.0, BOSS, 0, 0, 0, speed=9.0)
    def banish(t):
        """Banish III: one to every two, or one each."""
        pairs = p.coin(); p.say_cast(t - 0.1, 40220 if pairs else 40221, 5.0)
        if pairs:
            two = p.one([list(MATE), list(MATE.values())]); [p.stack(t, 40222, s if s in two else m_, [s, m_], 5.0, base=430, name="Banish III") for s, m_ in MATE.items()]; p.go(t - 0.5, {**{s: at(SPACED[s], 7.6) for s in MATE}, **{m_: at(SPACED[s] + 5, 7.6) for s, m_ in MATE.items()}}, t + 0.15, exact=True)
        else: p.spread(t, 40223, ALL, 5.0, base=250, name="Banish III Divided"); p.go(t - 0.5, {s: at(a, 8.4) for s, a in SPACED.items()}, t + 0.15, exact=True)
    banish(123.4); p.camp(127.0, home, 131.0)
    # ---- Light Rampant: six in a ring of chains with a tower each, two leaving pools, orbs, and a tower for four in the middle
    L = lambda x: x + 124.7; S_ = 1 / 2.358; sim = lambda n_, e_: (e_ * S_, -n_ * S_); p.mark(127.5, "Light Rampant"); p.show(126.4, 40175); p.raid(132.7, 40212, 5.0, base=330, name="Light Rampant"); prio = ["D3", "H1", "D4", "H2", "D1", "T1", "D2", "T2"]; wet = sorted(p.mix(ALL)[:2], key=prio.index)
    N = [s for s in ("T2", "T1", "H2", "H1") if s not in wet]; Z = [s for s in ("D3", "D4", "D1", "D2") if s not in wet]
    if len(N) == 4: Z.append(N.pop(0))
    if len(Z) == 4: N.append(Z.pop(0))
    order = N + Z + wet; ix = {s: i for i, s in enumerate(order)}; TW = [(-13.86, -8), (0, 16), (13.86, -8), (-13.86, 8), (0, -16), (13.86, 8)]; north = lambda s: ix[s] % 2 == 0; six = order[:6]
    conga = dict(H1=(-6.6, -4.2), H2=(-2.6, -7.2), T1=(2.7, -7.15), T2=(6.35, -4), D3=(-7.1, 4.3), D4=(-3, 7.45), D1=(2.45, 7.45), D2=(6.45, 4.4)); p.go(L(7.0), conga, L(9.0), exact=True); steep = p.mix(ALL)[:4]; stacks = {s: (s in steep) + (s in wet) for s in ALL}
    def lit(t, seats): [stacks.__setitem__(s, stacks[s] + 1) for s in seats]; [p.status(t, s, STEEPED, 27.0, par=stacks[s]) for s in seats]
    [p.status(L(8.75), s, STEEPED, 36.0, par=stacks[s]) for s in ALL if stacks[s]]; p.icon(L(8.75), wet, 375); w0 = p.r.randrange(6); heavy = [six[w0], six[(w0 + 1) % 6]]; p.status(L(8.75), heavy, WEIGHT, 16.2); p.status(L(8.75), six, CHAINS, 10.0); p.status(L(18.75), six, CURSE, 9.0)
    for i in range(6): p.tether(L(8.75), six[i], six[(i + 1) % 6], 110, 10.0); p.tether(L(18.75), six[i], six[(i + 1) % 6], 111, 9.0)
    for t in (19.2, 22.0, 24.9): [must(p, L(t), "far", six[i], six[(i + 1) % 6], 25.0, "the chain snapped: too near") for i in range(6)]
    p.target(L(10.95), False); p.E(L(11.1), "line", a=BOSS, id=4581, off=True); p.busy.append((L(10.5), L(40.2))); offs = (5, 3, 1, 4, 0, 2)
    for i in range(6): p.map(L(11.0), 9 + offs[i], 0x00020001); p.map(L(11.0), 15 + offs[i], 0x00010004); p.map(L(19.0), 9 + offs[i], 0x00080004); p.tower(L(19.0), 40213, *TW[i], 4.0, [six[i]], s=7.9, name="Bright Hunger", base=210, fail=9999)
    lit(L(19.1), six); line_ = {0: (7, 13.7), 1: (16.1, 0), 2: (7, -13.7), 3: (-7, -13.7), 4: (-16.1, 0), 5: (-7, 13.7)}; p.go(L(12.2), {s: sim(*line_[ix[s]]) for s in six}, L(12.5), exact=True); p.go(L(18.4), {s: TW[ix[s]] for s in six}, L(19.2), exact=True)
    walk = [(0, -44), (0, -30), (0, -14.6), (15, -15), (30, -15)]
    for k in range(5):
        t = L(15.85 + 1.58 * k); p.go(t - 0.3, {s: (lambda c: c if ix[s] == 6 else (-c[0], -c[1]))(sim(*walk[k])) for s in wet}, t + 0.05, exact=True); p.spread(t, 40218, wet, 6.0, base=150, name="Luminous Hammer")
        for s in wet: q_ = f"LH{k}{s}"; p.drop(t - 0.02, q_, s); p.E(t + 0.95, "obj", a=f"0.0:{q_}", id=0x1EBC4F, x=p.X(0), z=p.Z(0), at=f"mark:{q_}", tl=1, tgt=5); p.zone(t + 2.4, q_, "circle", 0, 0, 6.0, d=8.3, kills=False, hurts=70, why="what the light left", mark=q_); p.E(t + 12.0, "unobj", a=f"0.0:{q_}")
    p.go(L(22.9), {s: sim(44 if north(s) else -44, 0) for s in six}, L(23.2)); mids = {s: (lambda c: c if north(s) else (-c[0], -c[1]))(sim(43, 10.8)) for s in ALL}; two = [[s for s in ALL if north(s)], [s for s in ALL if not north(s)]]; spread_ = lambda c: {s: (c[s][0] + 0.5 * (i - 1.5), c[s][1]) for g_ in two for i, s in enumerate(g_)}
    p.go(L(24.6), spread_(mids), L(25.05), exact=True)
    for h in heavy: p.stack(L(25.0), 40217, h, next(g_ for g_ in two if h in g_), 5.0, base=640, name="Powerful Light")
    lit(L(25.1), ALL); nf = p.coin(); sets = ([TW[4], TW[5], TW[3]], [TW[1], TW[2], TW[0]]); sets = sets if nf else sets[::-1]
    for came, t, orbs, tag in ((19.6, 27.5, sets[0], "A"), (22.4, 30.45, sets[1], "B")): [p.aoe(L(t), 40219, circle(11), s=4.95, by=p.enemy(L(came), f"HL{tag}{i}", 0x45A2, "Holy Light", *c, 180, until=L(t + 1.8)), name="Burst", base=900) for i, c in enumerate(orbs)]
    def dodge(s, one): wide = (one == nf) == north(s); a, b = (35.0, 28.6) if wide else (42, 16.7); return sim(a, b) if north(s) else sim(-a, -b)
    def apart(one): return {s: (lambda c: (c[0] + (0.2 * i if (one == nf) == north(s) else 0.3 * (i - 1.5)) * (1 if north(s) else -1), c[1]))(dodge(s, one)) for g_ in two for i, s in enumerate(g_)}
    # The second time from further in: four of them have a tower in the middle to be at three seconds on.
    def nearer(s): c = (9.8, -9.8) if (nf is False) == north(s) else (3.0, -11.8); return c if north(s) else (-c[0], -c[1])
    p.go(L(27.0), apart(True), L(27.7), exact=True); p.go(L(29.7), {s: c for g_ in two for i, s in enumerate(g_) for c in [(nearer(s)[0] + 0.3 * (i % 2), nearer(s)[1] + 0.3 * (i // 2 - 0.5))]}, L(30.9), exact=True)
    low = sorted(ALL, key=lambda s: (stacks[s], ALL.index(s)))[:4]; p.map(L(25.7), 21, 0x00020001); p.map(L(25.7), 22, 0x00010004); p.map(L(33.8), 21, 0x00080004); p.tower(L(33.8), 18809, 0, 0, 4.0, low, s=7.9, name="Bright Hunger (four)", base=220, fail=9999); p.E(L(33.8), "play", a=p.helper(L(33.4), L(33.8), 0, 0), id=40213); lit(L(33.9), low)
    p.go(L(33.4), {**around((0, 0), 1.6, low), **{s: at(q_, 7.4) for s, q_ in zip([s for s in ALL if s not in low], (0, 90, 180, 270))}}, L(33.95), exact=True); p.arrive(L(30.2), 0, 0, 0, tg=False); banish(L(37.2)); p.target(L(40.08), True)
    p.mark(L(39.5), "the House of Light"); p.say_cast(L(45.05), 40189, 5.0); p.aimed(L(45.95), 40188, cone(60, 30), ALL, base=250, name="the House of Light"); p.go(L(45.3), {s: at(a, 7.6) for s, a in SPACED.items()}, L(46.1), exact=True); p.camp(174.0, home, 186.0)
    p.mark(176.5, "Absolute Zero"); p.cast(190.1, 40224, 10.0); F.info(40334, "Absolute Zero", 9999, FULL, Percent=9999.0, TankPercent=9999.0); p.E(191.0, "act", a=p.helper(190.4, 191.0, 0, 0), id=40334, x=0, z=0, f=0.0)


def joined(p, pull, off, drop=()):
    """A fight of its own, played from here on (off: where its clock starts): its own spots, casters and debuffs, moved along."""
    q = Pull(p.F, 0); q.r = p.r; pull(q); n = len(p.helpers); name = lambda v: f"0.0:H{int(v[5:]) + n}" if isinstance(v, str) and re.fullmatch(r"0\.0:H\d+", v) else v
    for a, x in q.actors.items():
        if a in p.actors and name(a) == a: continue
        p.actors[name(a)] = x if x["Hidden"] else {**x, "First": round(x["First"] + off, 2)}
    for h in q.helpers: p.helpers.append(dict(a=name(h["a"]), used=[(a + off, b + off) for a, b in h["used"]]))
    for e in q.ev:
        if e["k"] == "weather" and e["t"] < 0.1: continue      # already up
        if e["k"] == "spawn" and (e["a"] in drop or e["t"] == 0.0 and not re.fullmatch(r"0\.0:H\d+", e["a"])): continue
        e = {k: name(v) for k, v in e.items()}; e["t"] = e["t"] if e["k"] == "spawn" and e.get("hid") else round(e["t"] + off, 2); p.ev.append(e)
    p.spots += [[a + off, b + off, *c] for a, b, *c in q.spots]; p.busy += [(a + off, b + off) for a, b in q.busy]; p.marks += [(t + off, x) for t, x in q.marks]
    p.finishes += [(t + off, a, name(by), on) for t, a, by, on in q.finishes]; p.stretches += [(a + off, b + off, o) for a, b, o in q.stretches]


# ------------------------------------------------------------------------------------------------ the Ice Veil
def veil(p):
    """Crystals of Light at the four sides, of Darkness between them: a cone at whoever is nearest each dark one, a storm on whoever stands by
    each light one, and what it leaves. The veil has to be half gone before forty seconds are out."""
    F = p.F; p.sky(0.0, 35, 0.0); p.map(0.0, 23, 0x00020001); p.begin(0, 0, 0, up=False); p.camp(3.0, [(ALL, (0, 6))], 7.6); uf = p.enemy(0.1, "UF", 0x459F, "Usurper of Frost", 0, 0, 0, until=12.0, parts=0xF0)
    p.push(7.4, 40225, 10.0, base=120, name="Swelling Frost"); p.E(9.6, "line", a=uf, id=4581, off=True); p.map(9.8, 24, 0x00020001); p.mark(20.0, "Crystals")
    F.still = None; seats = dict(H1=270, H2=90, D3=0, D4=180, T1=315, T2=45, D1=225, D2=135); light = {q: p.enemy(24.4, f"CL{q}", 0x45A3, "Crystal of Light", *at(q, 15.0), (q + 180) % 360, hp=0.4, add=True, until=74.0) for q in (0, 90, 180, 270)}; dark = {q: p.enemy(24.4, f"CD{q}", 0x45A4, "Crystal of Darkness", *at(q, 8.6), (q + 180) % 360, hp=0.3, add=True, until=74.0) for q in (45, 135, 225, 315)}
    p.go(25.0, {s: at(q, 12.8 if q % 90 else 18.0) for s, q in seats.items()}, 38.4); near = {q: s for s, q in seats.items()}
    for q, a in light.items(): p.tether(26.0, a, BOSS, 8, 47.0)
    for q, a in dark.items(): p.tether(26.0, a, BOSS, 8, 47.0)
    for k in range(7):
        t = 39.4 + 5.2 * k
        if t < 70:
            for q, a in dark.items(): p.cast(t, 40258, 3.3, by=a); p.baited(t, 40262, cone(50, 20), ["near"], *at(q, 8.6), base=260, name="Sinbound Blizzard III", stands=[near[q]]); p.go(t - 0.3, {near[q]: at(q, 12.8)}, t + 0.2)
    ring = ((-22, 18.4), (22, 18.4), (0, 10.0)); F.info(40257, "Hiemal Ray", 90, circle(4, Centre="target"))
    for k in range(9):
        t = 40.4 + 3.17 * k
        for q, a in light.items():
            s = near[q]; o, r = ring[k % 3]; c = at(q + o, r); m = f"HS{q}{k}"; p.go(t - 3.5, {s: c}, t - 3.15, exact=True); p.drop(t - 3.3, m, s); p.show(t - 3.3, 40255, by=a)
            p.aoe(t, 40256, circle(7), s=3.2, mark=m, base=300, name="Hiemal Storm"); p.tether(t - 0.2, a, s, 84, 1.0)
            if k < 8: p.drop(t + 0.6, "R" + m, s); p.E(t + 0.7, "act", a=p.helper(t + 0.3, t + 0.7, 0, 0, on=s), id=40257, x=0, z=0, f=0.0, on=s, hits=[s]); p.E(t + 1.0, "obj", a=f"0.0:R{m}", id=0x1EA1CB, x=p.X(0), z=p.Z(0), at="mark:R" + m, tl=1, tgt=5); p.zone(t + 1.9, "R" + m, "circle", 0, 0, 4.0, d=5.5, kills=False, hurts=80, why="what the ray left", mark="R" + m); p.E(t + 7.4, "unobj", a=f"0.0:R{m}")
    p.target(44.0, True); p.mark(40.0, "Hiemal Storm"); p.map(73.4, 24, 0x00080004); p.enrage(70.7, 40259, 40.0, "Endless Ice Age")


# ------------------------------------------------------------------------------------------------ the Oracle of Darkness
def oracle(p):
    F = p.F; p.sky(0.0, 35, 0.0); p.map(0.0, 23, 0x00020001); p.begin(0, 0, 0, up=False); p.E(0.05, "line", a=BOSS, id=OUT, off=True); uf = p.enemy(0.1, "UF", 0x459F, "Usurper of Frost", 0, -3, 180, until=16.0, parts=0xF0); ga = p.enemy(4.0, "GA", 17830, "Gaia", 0, 3, 0, until=14.0)
    p.map(0.0, 24, 0x00080004)
    p.camp(4.0, [(ALL, (0, 9))], 24.0); p.mark(6.0, "Junction"); p.raid(12.0, 40226, 0, base=380, name="Junction"); p.E(12.4, "line", a=uf, id=4581, off=True); p.map(14.5, 23, 0x00080004); p.map(14.5, 40, 0x00020001); p.map(14.5, 41, 0x00020001); p.sky(14.5, 105, 1.0); p.arrive(25.4, 0, 0, 0, tg=False); p.target(26.3, True)
    F.info(40265, "Hell's Judgment", 1, FULL, ToOne=True); p.cast(30.3, 40265, 4.0); p.E(30.3, "act", a=BOSS, id=40265, x=0, z=0, f=0.0, hits=list(ALL)); p.busy.append((30.0, 40.0)); joined(p, relativity.pull, 26.4)
    A = lambda x: x + 113.8; home = [(["T1"], (0, -7)), (["T2"], (1.6, -7.4)), (rest, (0, 7))]; p.camp(106.5, home, 111.0); p.mark(103.0, "Black Halo"); p.cast(108.8, 40290, 5.0, on="T1"); p.icon(103.8, "T1", 259); p.stack(108.8, 40290, "T1", TANKS, base=1500, name="Black Halo", shape=cone(60, 90), by=BOSS)
    # ---- Apocalypse: three pairs of stacks, and lights that go off round the ring
    p.mark(A(1), "Apocalypse"); p.say_cast(A(4.1), 40269, 2.0); p.say_cast(A(12.2), 40270, 5.0); wait = dict(zip(ALL, p.mix([0, 0, 1, 1, 2, 2, 3, 3]))); holds = {n: [s for s in ALL if wait[s] == n] for n in range(4)}; p.icon(A(7.2), [s for s in ALL if wait[s]], 62)
    marked, struck = {1: 17.8, 2: 35.8, 3: 45.8}, {1: 22.8, 2: 41.8, 3: 50.8}
    for s in ALL:
        if wait[s]: p.status(A(12.8), s, WATER, struck[wait[s]] - 12.8); p.status(A(12.8), s, WATERMARK, marked[wait[s]] - 12.8)
    G = [list(SUP), list(DPS)]
    twice = lambda g: [next(s for s in g if wait[s] == n) for n in range(4) if sum(wait[s] == n for s in g) == 2]
    for a, b in zip(twice(G[0]), twice(G[1])): G[0][G[0].index(a)], G[1][G[1].index(b)] = b, a
    order = ["D1", "D2", "T1", "T2", "D3", "H1", "D4", "H2"]; G = [sorted(g, key=order.index) for g in G]; of = {s: next(g for g in G if s in g) for s in ALL}; box = lambda o, r, c: (at(45 * o, r)[0] + at(45 * o + 90, c)[0], at(45 * o, r)[1] + at(45 * o + 90, c)[1])
    def waters(n): p.icon(A(marked[n]), holds[n], 184); [p.stack(A(struck[n]), 40271, h, of[h], 6.0, base=720, name="Dark Water III") for h in holds[n]]
    for n in (1, 2, 3): waters(n)
    p.go(A(12.0), {s: box(-0.5 - 4 * i, 11 + (-2.25 if j < 2 else 2.25), 2.25 if j % 2 == 0 else -2.25) for i, g in enumerate(G) for j, s in enumerate(g)}, A(17.0)); p.say_cast(A(19.4), 40296, 4.0); rot, way = p.r.randrange(4), p.one([1, -1]); ref = lambda i: rot - way + 4 * i
    p.go(A(22.4), {s: c for i, g in enumerate(G) for s, c in around(at(45 * (-0.5 - 4 * i), 11), 0.6, g).items()}, A(22.95), exact=True)
    spoke = lambda n: (rot + way * n) % 8; p.map(A(20.1), 41, 0x00200010)
    lamps = {}
    for j in range(8): x, z = octant(j, 14); lamps[j] = f"0.0:AL{j}"; p.E(A(15.8), "obj", a=lamps[j], id=0x1EB0FF, x=p.X(x), z=p.Z(z), rot=spun(45 * j + (90 if way > 0 else 270)), tl=4, tgt=5, val=(0x42 + j) << 16 | 3)
    for j in (0, 1): lamps[8 + j] = f"0.0:AL{8 + j}"; p.E(A(15.8), "obj", a=lamps[8 + j], id=0x1EB0FF, x=p.X(0), z=p.Z(0), rot=spun(45 * rot + 180 * j), tl=4, tgt=5, val=(0x40 + j) << 16 | 3)
    for b in range(5):
        t = A(22.1 + 2.0 * b)
        if b < 2: [p.E(t, "octl", a=lamps[8 + j], c=413, p=[4, 1, 0, 0]) for j in (0, 1)]
        for n in sorted({n for n in (b - 2, b - 1, b) if n >= 0}): [p.E(t, "octl", a=lamps[j], c=413, p=[4, (0x20 if b == 4 else 0x10) if way > 0 else (0x80 if b == 4 else 0x40), 0, 0]) for j in (spoke(n), (spoke(n) + 4) % 8)]
    [p.E(A(45.5), "unobj", a=a) for a in lamps.values()]; p.map(A(45.25), 41, 0x00080001)
    for w in range(6):
        for c in ([(0, 0)] if w < 2 else []) + [octant(spoke(n) + o, 14) for n in range(max(0, w - 2), w + 1) for o in (0, 4)]: p.aoe(A(33.3 + 2.0 * w), 40297, circle(9), *c, base=900, name="Apocalypse")
    p.mark(A(21.5), "Spirit Taker"); p.cast(A(24.5), 40288, 3.0); p.spread(A(24.8), 40289, [p.one(ALL)], 5.0, base=230, name="Spirit Taker", by=BOSS, lands=True); p.go(A(24.5), {s: box(-0.5 - 4 * i, 6 if j < 2 else 15.5, 4.75 if j % 2 == 0 else -4.75) for i, g in enumerate(G) for j, s in enumerate(g)}, A(25.0), exact=True)
    p.E(A(27.6), "play", a=BOSS, id=40117); p.move(A(27.7), BOSS, 0, 0, 0); p.say_cast(A(34.9), 40273, 4.0); p.spread(A(36.0), 40274, ALL, 6.0, base=190, name="Dark Eruption", icon=139, icon_at=A(30.9))
    first = {}
    for i, g in enumerate(G): o = ref(i); first.update({g[0]: octant(o, 10), g[1]: octant(o - way, 10), g[2]: at(45 * o + 12.8, 19), g[3]: at(45 * o - 12.8, 19)})
    p.go(A(32.4), first, A(36.15), exact=True); p.go(A(37.0), {g[1]: octant(ref(i), 5.2) for i, g in enumerate(G)}, A(38.0), exact=True); p.go(A(37.0), {g[j]: octant(ref(i) + (0.05 if j == 2 else -0.05), 15.8) for i, g in enumerate(G) for j in (2, 3)}, A(37.45), exact=True); p.go(A(38.9), {s: c for i, g in enumerate(G) for s, c in around(octant(ref(i), 4.5), 0.4, g).items()}, A(41.95), exact=True)
    p.mark(A(38), "Darkest Dance"); p.cast(A(43.5), 40181, 5.0); i2 = next(i for i, g in enumerate(G) if "T2" in g); bait = octant(ref(i2) - way, 18.0); p.go(A(43.6), {"T2": bait, **around((0, 0), 0.6, [s for s in ALL if s != "T2"])}, A(44.2), exact=True); p.baited(A(44.0), 40182, circle(8, Centre="target"), ["far"], base=1150, name="Darkest Dance", by=BOSS, stands=["T2"])
    lx, lz = octant(ref(i2) - way, 11.7); iw = deg(-lx, -lz); p.busy.append((A(43), A(52))); p.move(A(44.6), BOSS, lx, lz, iw, speed=25.0); p.push(A(46.8), 40183, 21.0, base=170, name="Darkest Dance", by=BOSS)
    put = lambda r, o: {s: (lambda c, b: (lx + c[0] + 0.25 * (j % 2), lz + c[1] + 0.25 * (j // 2)))(at(iw + (o if i == 0 else -o), r), 0) for i, g in enumerate(G) for j, s in enumerate(g)}
    p.go(A(46.4), put(2.0, 30), A(46.9), exact=True); p.go(A(49.5), put(22.0, 32), A(50.95), exact=True); p.move(A(52.5), BOSS, 0, 0, 0); p.camp(A(54.0), home, A(58)); p.raid(A(56.4), 40282, 5.0, 360, "Shockwave Pulsar"); p.mark(A(58), "Memory's End"); p.enrage(A(70.2), 40336, 10.0, "Memory's End")


# ------------------------------------------------------------------------------------------------ the two of them
def darklit(p):
    F = p.F; S = 1 / 2.358; sim = lambda n_, e_: (e_ * S, -n_ * S); A = lambda x: x + 16.8; p.sky(0.0, 105, 0.0); [p.map(0.0, i, v) for i, v in ((23, 0x00080004), (40, 0x00020001), (41, 0x00020001))]; p.begin(3.5, 0, 0, up=False); p.E(0.05, "line", a=BOSS, id=OUT, off=True)
    uf = p.enemy(0.1, "UF", 17833, "Usurper of Frost", 0, 0, 180, radius=3.5, wears=[[2273, 547]], parts=0xFC, model=4, pair=True, hp=400.0); p.target(0.2, False, uf); p.target(3.8, True, uf); p.camp(3.0, [(ALL, (0, 7))], 14.0)
    p.mark(9.0, "Akh Rhai"); p.say_cast(12.2, 40246, 3.0, by=uf); p.map(13.0, 46, 0x00020001); fr = p.enemy(13.0, "FRAG", 17841, "Fragment of Fate", 0, -16, 0); p.enemy(13.0, "VG", 17845, "Gaia", -0.71, -16, 110, model=0x79); p.enemy(13.0, "VR", 17844, "Ryne", 0.71, -16, 228, model=0x07)
    gw = p.enemy(18.6, "GW", 17834, "Great Wyrm", 0, 0, 180, until=86.0); p.move(68.6, gw, -4, 0, 0); p.go(22.6, around((0, 0), 0.4, ALL), 23.45, exact=True); fan = dict(T1=(16.4, 10.1), T2=(10.1, 16.4), H1=(10.1, -16.4), H2=(16.4, -10.1), D1=(-16.4, 10.1), D2=(-10.1, 16.4), D3=(-10.1, -16.4), D4=(-16.4, -10.1)); p.go(25.3, {s: sim(*c) for s, c in fan.items()}, 31.6, exact=True)
    F.info(40238, "Akh Rhai", 260, circle(4, Centre="caster"))
    for i, s in enumerate(ALL): p.drop(23.4, f"AR{s}", s); p.E(23.45, "cast", a=p.helper(23.42, 26.0 + 6.0, 0, 0, mark=f"AR{s}"), id=40237, s=2.2, f=0.0)
    for s in ALL:
        a = next(h["a"] for h in p.helpers if any(abs(u[0] - 23.42) < 0.01 for u in h["used"]) and h.setdefault("rhai", s) == s)
        for k in range(10): p.E(25.95 + 0.59 * k, "act", a=a, id=40238, x=p.X(0), z=p.Z(0), f=0.0)
    def edge(t): p.raid(t, 40174, 5.0, base=120, name="Edge of Oblivion", by=fr)
    edge(28.4); p.E(29.4, "line", a=BOSS, id=BACK); p.target(29.5, True); p.move(32.2, BOSS, 0, 5, 0); p.mark(32.0, "Darklit Dragonsong")
    # ---- a ring of chains on a tank, a healer and two of the rest; two towers for them, four cones on the others
    tank, healer = p.one(TANKS), p.one(HEALS); d = p.mix(["D3", "D4", "D1", "D2"]); pair = [s for s in ("D3", "D4", "D1", "D2") if s in d[:2]]; free = [s for s in ("D4", "D3", "D1", "D2") if s in d[2:]]; kind = p.r.randrange(3); other = lambda s, g: next(x for x in g if x != s)
    links = ([healer, pair[1], tank, pair[0]], [healer, tank, pair[1], pair[0]], [healer, tank, pair[0], pair[1]])[kind]; line = [healer, tank, pair[1], pair[0], other(healer, HEALS), other(tank, TANKS), free[1], free[0]]
    if kind == 1: line[1], line[2] = line[2], line[1]
    if kind == 2: line[1], line[3] = line[3], line[1]
    wt, wf = p.r.randrange(4), p.r.randrange(4); wet = [line[wt], line[4 + wf]]; after = list(line)
    if (wt < 2) == (wf < 2): after[4 + wf], after[7 - wf] = after[7 - wf], after[4 + wf]
    p.icon(A(16.0), wet, 62); p.say_cast(A(21.1), 40301, 5.0); p.raid(A(21.1), 40239, 5.0, base=360, name="Darklit Dragonsong", by=uf); p.status(A(21.1), wet, WATER, 19.05); p.status(A(21.1), wet, WATERMARK, 14.0); p.status(A(21.9), ALL, STEEPED, 12.0, par=3); p.status(A(21.9), links, CHAINS, 7.0); p.status(A(28.9), links, CURSE, 14.0)
    for i in range(4): p.tether(A(21.9), links[i], links[(i + 1) % 4], 110, 7.0); p.tether(A(28.9), links[i], links[(i + 1) % 4], 111, 14.0)
    for t in (30.5, 33.0, 36.0, 40.0): [must(p, A(t), "far", links[i], links[(i + 1) % 4], 4.0, "the chain snapped: too near") for i in range(4)]
    row = dict(T1=(4.5, 5), T2=(0.2, 11.3), H1=(0.2, -11.3), H2=(4.5, -5), D1=(-25.5, 5), D2=(-21.2, 11.3), D3=(-21.2, -11.3), D4=(-25.5, -5)); p.go(A(20.6), {s: sim(*c) for s, c in row.items()}, A(24.2), exact=True); quad = lambda i, n_, e_: sim(n_ if i % 4 < 2 else -n_, e_ if i % 4 in (1, 2) else -e_)
    tie = lambda o: {s: quad(i, 19, 5.2) if i < 4 else quad(i, 6.7, 14.6) for i, s in enumerate(o)}; p.go(A(27.8), tie(line), A(28.6), exact=True); p.go(A(31.4), tie(after), A(33.2), exact=True); p.say_cast(A(32.2), 40187, 8.0, by=uf)
    for i, z in enumerate((-8.0, 8.0)): p.map(A(24.1), 42 + i, 0x00020001); p.map(A(24.1), 44 + i, 0x00010004); p.map(A(32.2), 42 + i, 0x00080004); p.tower(A(32.2), 18810, 0, z, 4.0, after[:2] if i == 0 else after[2:4], s=7.9, name="Bright Hunger", base=210, fail=9999); p.E(A(32.2), "play", a=p.helper(A(31.8), A(32.2), 0, z), id=40213)
    p.baited(A(33.05), 40190, cone(60, 60), ["near"] * 4, base=280, name="the Path of Light", stands=after[4:]); p.cast(A(35.2), 40288, 3.0); leapt = p.one(ALL); p.spread(A(35.6), 40289, [leapt], 5.0, base=230, name="Spirit Taker", by=BOSS, lands=True); p.mark(A(32), "Hallowed Wings")
    apart = {**{s: quad(i, 19, 17.2) for i, s in enumerate(after[:4])}, **{s: sim(0, e_) for s, e_ in zip(sorted(after[4:], key=lambda s: ((s in after[5:7]), s in SUP)), (-19, -38, 1, 20))}}; p.go(A(35.2), apart, A(35.8), exact=True)
    east = p.coin(); w = 1 if east else -1; p.aoe(A(40.3), 40228 if east else 40227, rect(80, 40), x=20 * w, z=40, f=0, base=2000, name="Hallowed Wings", cast_id=None); p.cast(A(40.3), 40228 if east else 40227, 5.0, by=uf); p.icon(A(35.1), wet, 184); two = [[s for i, s in enumerate(after) if i % 4 < 2], [s for i, s in enumerate(after) if i % 4 >= 2]]
    for g, n_ in zip(two, (17.3, -17.3)): c = sim(n_, -15.5 * w); p.go(A(39.4), around(c, 0.4, g), A(40.45), exact=True); p.stack(A(40.15), 40271, next(s for s in wet if s in g), g, 6.0, base=720, name="Dark Water III")
    b = -w if abs(apart[leapt][0]) < 2 else -1 if apart[leapt][0] > 0 else 1; p.mark(A(38.4), "Somber Dance"); p.cast(A(43.4), 40283, 5.0); p.go(A(43.4), {"T1": sim(0, 43 * b), **{s: c for g, n_ in zip(two, (15, -15)) for s, c in around(sim(n_, 0), 0.4, [s for s in g if s != "T1"]).items()}}, A(43.95), exact=True); p.baited(A(43.8), 40284, circle(8, Centre="target"), ["far"], base=900, name="Somber Dance", by=BOSS, stands=["T1"])
    p.busy.append((A(35), A(52))); p.move(A(44.6), BOSS, 10.7 * b, 0, 90.0 * -b if b > 0 else 90.0, speed=25.0); p.go(A(46.6), {"T1": (13.0 * b, 0), **{s: c for g, n_ in zip(two, (15, -15)) for s, c in around(sim(n_, -10 * b), 0.4, [s for s in g if s != "T1"]).items()}}, A(47.15), exact=True); p.baited(A(47.0), 40285, circle(8, Centre="target"), ["near"], base=900, name="Somber Dance", by=BOSS, stands=["T1"]); edge(A(50.4))
    morn(p, A(57.7), uf); afah(p, 83.8, uf); p.move(86.0, uf, 0, 5, 180); p.move(86.0, BOSS, 0, 0, 0); p.camp(88.0, [(["T1"], (0, -7)), (["T2"], (3, -7)), (rest, (0, 9))], 97.0)
    # ---- time stops
    joined(p, crystallize.pull, 84.3, ("0.0:UF",)); p.target(99.4, False, uf); p.target(148.3, True, uf); edge(105.4); edge(164.3); afah(p, 166.3, uf); p.mark(168.0, "Enrage"); p.cast(179.5, 40245, 10.0, by=uf); p.enrage(179.5, 40305, 10.0, "Memory's End")


def morn(p, t, uf):
    """Akh Morn, a stack on each tank, four times."""
    p.move(t - 6.0, uf, -4, 0, 0); p.move(t - 6.0, BOSS, 4, 0, 0); p.mark(t - 5, "Akh Morn"); p.say_cast(t - 0.7, 40247, 4.0, by=uf); p.say_cast(t - 0.7, 40302, 4.0); lp = (["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"])
    for k in range(4): [p.stack(t + 0.05 + 1.05 * k, aid, g[0], g, 4.0, base=230, name="Akh Morn") for g, aid in zip(lp, (40248, 40303))]
    p.camp(t - 0.4, [(lp[0], (-7, -5)), (lp[1], (7, -5))], t + 3.6)


def afah(p, t, uf):
    """Morn Afah: all of them on one, and the two of them to be about as hurt as each other (that is not looked at here)."""
    p.mark(t - 5.0, "Morn Afah"); p.say_cast(t - 0.8, 40249, 6.0, by=uf); p.say_cast(t - 0.8, 40304, 6.0); p.stack(t + 0.1, 40250, "T1", ALL, 4.0, base=1350, name="Morn Afah"); p.camp(t - 0.5, [(ALL, (0, -5))], t + 0.3)


def pandora_(p): [p.map(0.0, i, 0x00080004) for i in (23, 40, 41, 46)]; p.map(0.0, 47, 0x00020001); pandora.pull(p)


FIGHT.short = (MORTAL, {40167: 4, 40159: 4, 40147: 2, 40209: 4, 40217: 4, 40222: 2, 40277: 5, 40271: 4})
FIGHT.piles = {STEEPED: dict(Limit=5, Why="Lightsteep: five of Lightsteeped on one of them")}
PARTS = [(FIGHT, fates), (FIGHT.part("Usurper of Frost", 0x459F, "Usurper of Frost", 193.0, start=(0, 0), auto=40176, hp=35.0), frost),
         (FIGHT.part("The Ice Veil", 17829, "Ice Veil", 75.0, start=(0, 0), auto=0, hp=5.0), veil),
         (FIGHT.part("Oracle of Darkness", 17831, "Oracle of Darkness", 186.0, start=(0, 0), auto=40264, hp=40.0, wears=GAIA, auto_base=170), oracle),
         (FIGHT.part("Usurper and Oracle", 17835, "Oracle of Darkness", 182.0, start=(3.5, 0), auto=0, hp=38.0, wears=GAIA), darklit),
         (FIGHT.part("Pandora", 17839, "Pandora", 273.5, start=(0, 0), auto=0, hp=73.0), pandora_)]
FIGHT.part_name, FIGHT.killed = "Fatebreaker", True
