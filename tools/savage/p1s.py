"""Asphodelos: The First Circle (Savage). Erichthonios."""
from lib import *

FIGHT = Fight("p1s", "P1S - Erichthonios", 1003, 0x3522, "Erichthonios", 602.0, square=True, auto=872, start=(0, 0))
FIGHT.bane = {26145: [2740], 26146: [2739]}      # the same spell twice running
HOT, COLD = 0, 45           # where the first inner eighth of each colour starts


def wrath(p, t): p.raid(t, 26154, 5.0, 350, "Warder's Wrath")


def walk(p, hz, t0, near=(0.0, 5.0)):
    path = route(p, [h[:5] for h in hz], near, t0, step=2.0)
    follow(p, path or [])


def flail(p, t, name="Gaoler's Flail"):
    """Two swings: one side then the other, or close in then far out, or the other way about."""
    f = p.one([0, 90, 180, 270]); kind = p.one(["RL", "LR", "IO", "OI"])
    W = {"R": (cone(60, 270), f + 90, 28070, 28074), "L": (cone(60, 270), f - 90, 28071, 28075), "I": (circle(12), 0, 28072, 28076), "O": (donut(12, 60), 0, 28073, 28077)}
    p.move(t - 11.0, BOSS, 0, 0, f); p.cast(t - 0.3, {"RL": 26102, "LR": 26103, "IO": p.one([26104, 26105]), "OI": p.one([26106, 26107])}[kind], 11.0, f=f)
    hz = [(w, *W[k][:1], 0, 0, W[k][1], W[k][2 + n]) for n, (k, w) in enumerate(zip(kind, (t, t + 2.8)))]
    for i, k in enumerate(kind):
        b = {"R": 0x3523, "L": 0x3523, "I": 0x3524, "O": 0x3525}[k]; p.enemy(t - 9.5 + 1.0 * i, f"FL{int(t)}{i}", b, "Flail", *at(f + (90 if k == "R" else -90 if k == "L" else 0), 4.0 + 2 * i), f, until=t + 2.8 * i + 0.3)
    for h in hz: p.aoe(h[0], h[5], h[1], 0, 0, h[4], name="Gaoler's Flail", base=330)
    walk(p, hz, t - 2.5)


def aether(p, t):
    """One swing and one colour of floor, in either order."""
    f = p.one([0, 90, 180, 270]); k = p.one("RLIO"); hot = p.coin()
    W = {"R": (cone(60, 270), f + 90, 28070), "L": (cone(60, 270), f - 90, 28071), "I": (circle(12), 0, 28072), "O": (donut(12, 60), 0, 28073)}[k]
    cells = (CELLS, float(HOT if hot else COLD), 26138 if hot else 26139)
    hits = p.mix([W, cells]); p.move(t - 11.0, BOSS, 0, 0, f)
    p.cast(t - 0.3, {"R": 26114, "L": 26115, "I": p.one([26116, 26117]), "O": p.one([26118, 26119])}[k], 11.0, f=f)
    p.status(t - 8.0, BOSS, 2195, 11.0, par=0x14C if hot else 0x14D)
    hz = [(t + 2.8 * n, h[0], 0, 0, h[1], h[2]) for n, h in enumerate(hits)]
    for h in hz: p.aoe(h[0], h[5], h[1], 0, 0, h[4], name="Gaoler's Flail" if h[5] > 28000 else "Powerful Fire" if hot else "Powerful Light", base=330)
    walk(p, hz, t - 2.5)


def pitiless(p, t):
    """The tank is swatted away; then holy lands on them, to share, or a flare, to be far from."""
    holy = p.coin(); d = p.one(CARD); p.move(t - 6.0, BOSS, 0, 0, d)
    p.F.knocks[str(26126 if holy else 26127)] = dict(Distance=15.0, From="caster", Delay=0.3, All=False)
    p.buster(t, 26126 if holy else 26127, 5.0, 750, "Pitiless Flail of Grace" if holy else "Pitiless Flail of Purgation"); p.go(t, {"T1": at(d, 3.0)}, t + 0.6)
    p.show(t + 3.0, 26128 if holy else 26129)
    if holy: p.stack(t + 3.4, 26130, "T1", ALL, 6.0, name="True Holy", base=1500); p.go(t + 3.3, {"T1": at(d, 15.0)}); p.camp(t + 3.3, [([s for s in ALL if s != "T1"], at(d, 13.5))])
    else: p.spread(t + 3.4, 26131, ["T1"], 20.0, name="True Flare", base=900); p.go(t + 3.3, {"T1": at(d, 18.5)}); p.camp(t + 3.3, [([s for s in ALL if s != "T1"], at(d + 180, 10.0))])


NEAR = [(-5, -8), (5, -8), (0, -4)]; FAR = [(-13, 13), (13, 13), (0, 12)]
def chains(p, t, purple, red, warn=5.0):
    """The three nearest one of them, and the three furthest from the other, each go off."""
    rest = [s for s in ALL if s not in (purple, red)]; near, far = rest[:3], rest[3:]
    for s in near: p.tether(t - warn, purple, s, 128, warn)
    for s in far: p.tether(t - warn, red, s, 129, warn)
    # (whoever really is nearest the one, and furthest from the other, as it goes off)
    for aid, r, who, seats, how in ((26151, 4.0, purple, near, "near"), (26152, 8.0, red, far, "far")):
        p.F.info(aid, "Chain Pain", 150, circle(r, Centre="target")); p.F.ranged[str(aid)] = dict(From="caster", Order=[how], With=[], Shuffle=False)
        for s in seats: p.E(t, "act", one=True, a=p.helper(t - 0.3, t, 0, 0, on=who), id=aid, x=0, z=0, f=0.0, on=s, hits=[s], pick=how, who=who)
    p.go(t, {red: (0, -17.5), purple: (0, -9), **dict(zip(near, NEAR)), **dict(zip(far, FAR))}, t + 0.3)


CUBE = {"R": (0x00020001, 0x00200020, 0x00080004), "B": (0x00800040, 0x02000200, 0x04000004), "P": (0x20001000, 0x80008000, 0x08000004)}
def cubes(p, cast, bursts):
    """Nine squares; the stack over each goes off cube by cube, and nobody can take the same colour twice running."""
    p.say_cast(cast, 26142, 2.0); up = p.coin(); p.cast(bursts[0] - 1.0, 26143 if up else 26144, 10.0)
    columns = [p.one(["RBR", "BRB", "BPR", "RPB", "RBP", "BRP", "PRB", "PBR"]) for _ in range(8)]
    turn_ = [315, 0, 45, 90, 135, 180, 225, 270]
    seats = dict(zip(["H1", "T1", "D1", "D2", "D3", "T2", "H2", "D4"], range(8)))
    for i, c in enumerate(columns):
        for k in range(3): p.map(cast + 2.8, 3 * i + k, CUBE[c[k]][0])
    for n, t in enumerate(bursts):
        layer = n if up else 2 - n
        if n:
            for i, c in enumerate(columns): p.map(t - 3.0, 3 * i + layer, CUBE[c[layer]][1])
        for i, c in enumerate(columns): p.map(t, 3 * i + layer, CUBE[c[layer]][2])
        where = {}
        for s, i in seats.items(): d = turn_[i]; where[s] = tuple((14 if v > 0.1 else -14 if v < -0.1 else 0) for v in (math.sin(math.radians(d)), -math.cos(math.radians(d))))
        for aid, k, st in ((26145, "R", 2740), (26146, "B", 2739), (26147, "P", 0)):
            hit = [s for s, i in seats.items() if columns[i][layer] == k]
            if hit:
                p.spread(t, aid, hit, 3.0, name={"R": "Hot Spell", "B": "Cold Spell", "P": "Disastrous Spell"}[k], base=130)
                if st: p.status(t + 0.1, hit, st, 14.0)
        p.go(t, where, t + 0.4)
        for x in (-7, 7): p.aoe(t + 0.3, 26148, line(20, 2), x, 0, 0, name="Painful Flux", base=250); p.aoe(t + 0.3, 26148, line(20, 2), 0, x, 90, name="Painful Flux", base=250)


def cells(p, t): p.raid(t, 26134, 7.0, 360, "Shining Cells"); p.zone(t + 0.6, f"ring{int(t)}", "donut", 0, 0, 40.0, 20.0, d=900.0, why="left the cells")


def oot(p, t, boom):
    """One of them is out of time: whichever colour they stand on goes off under everyone else on it."""
    s = p.one(["D1", "D2", "D3", "D4", "H1", "H2"]); p.cast(t, 26140, 4.0, on=s); p.status(t + 0.5, s, 2741, boom - t - 0.5)
    hot = p.coin(); f = float(HOT if hot else COLD); other = float(COLD if hot else HOT)
    p.aoe(boom, 28353 if hot else 28354, CELLS, 0, 0, f, name="Inevitable Flame" if hot else "Inevitable Light", base=170, hits=[s], dd=False)["under"] = s
    a = p.one([0, 90, 180, 270]); p.go(boom, {s: at(f + 22.5 + a, 8.0)}); p.camp(boom, [([o for o in ALL if o != s], at(other + 22.5 + a, 8.0))])


def pull(p):
    p.buster(14.1, 26153, 5.0, 950, "Heavy Hand")
    p.say_cast(22.8, 26149, 3.0); a, b = p.mix(ALL)[:2]; p.status(23.5, a, 2742, 13.0); p.status(23.5, b, 2743, 13.0); wrath(p, 31.9)
    p.mark(35, "Chain Pain"); chains(p, 41.7, a, b)
    p.mark(46, "Gaoler's Flail"); flail(p, 58.5); p.mark(64, "Pitiless Flail"); pitiless(p, 72.1); flail(p, 91.9); wrath(p, 105.3)
    p.mark(114, "Intemperance"); p.move(118.0, BOSS, 0, 0); cubes(p, 118.5, (135.3, 146.4, 157.3)); wrath(p, 141.4); wrath(p, 151.6); pitiless(p, 167.9)
    p.mark(180, "Shining Cells"); cells(p, 188.2); aether(p, 208.6); pitiless(p, 224.2); aether(p, 243.7)
    p.mark(250, "Shackles of Time"); oot(p, 255.1, 270.0); p.buster(265.3, 26153, 5.0, 950, "Heavy Hand"); p.raid(278.4, 26135, 7.0, 360, "Slam Shut"); p.unzone(278.6, "ring188")
    p.mark(290, "Fourfold Shackles"); p.say_cast(294.2, 26150, 4.0)
    order = p.mix(ALL)
    for n in range(4): p.status(295.0, order[2 * n], (2885, 2886, 2887, 2923)[n], 8.0 + 5 * n); p.status(295.0, order[2 * n + 1], (2888, 2889, 2890, 2924)[n], 8.0 + 5 * n)
    for n in range(4): chains(p, 303.2 + 5.0 * n, order[2 * n], order[2 * n + 1], 4.0)
    wrath(p, 328.4)
    p.mark(338, "Intemperance 2"); p.move(341.0, BOSS, 0, 0); cubes(p, 341.6, (358.6, 369.6, 380.6))
    f = p.coin(); hits = [(circle(12), 28072 if f else 28076), (donut(12, 60), 28077 if f else 28073)]; hits = hits if f else hits[::-1]
    p.cast(373.7, 26104 if f else 26106, 6.0)
    for n, (s, aid) in enumerate(hits): p.aoe(374.0 + 2.8 * n, aid, s, name="Gaoler's Flail", base=330)
    walk(p, [(374.0 + 2.8 * n, s, 0, 0, 0) for n, (s, _) in enumerate(hits)], 370.5, (0.0, 13.0))
    wrath(p, 389.4)
    p.mark(400, "Shining Cells 2"); cells(p, 407.6)

    def time_(t): oot(p, t, t + 15.0); pitiless(p, t + 7.3); wrath(p, t + 24.1)
    def chain(t):
        p.say_cast(t, 26149, 3.0); a, b = p.mix(ALL)[:2]; p.status(t + 0.7, a, 2742, 18.0); p.status(t + 0.7, b, 2743, 18.0)
        p.cast(t + 11.1, 26137, 5.0); h = p.coin()
        for w, k in ((t + 12.0, h), (t + 20.3, not h)):
            g = float(HOT if k else COLD); p.aoe(w, 26138 if k else 26139, CELLS, 0, 0, g, name="Powerful Fire" if k else "Powerful Light", base=330)
            if w < t + 15: p.camp(w, [(ALL, at((COLD if k else HOT) + 22.5 + 90, 8.0))])
        chains(p, t + 18.4, a, b); wrath(p, t + 31.6)
    if p.coin(): p.mark(412, "Shackles of Time 2"); time_(417.8); p.mark(448, "Aetherchain"); chain(453.9)
    else: p.mark(412, "Aetherchain"); chain(417.8); p.mark(452, "Shackles of Time 2"); time_(458.6)
    p.mark(494, "Aetherflails"); aether(p, 506.8); aether(p, 525.2); aether(p, 543.4); wrath(p, 560.9); wrath(p, 570.1); wrath(p, 579.3)
    p.mark(588, "Lethe (enrage)"); p.enrage(598.8, 26136, 10.0)
