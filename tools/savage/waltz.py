"""The Last Waltz. An original fight, not one of the game's: the Oracle of Darkness, at the difficulty of an ultimate.

Nothing in it shows anyone where to stand: only attacks, towers and debuffs. Everybody has a job at every beat, and who has
which next follows from whom the last ones hit (BUGS, the plugin's own rules), so a mistake is still there a round later.

Danse Macabre: AERO blasts all within 15 yalms, POWDER is shared by two. Both pass to whoever they hit who is not warded
against them, and leave their holder warded for two rounds. A holder of Aero takes a tower for one; a holder of Powder a
tower for two, with somebody warded against Aero; whoever is warded against Powder has to be caught by an Aero (one only)
while drawing a beam from her. So everyone goes: caught by Aero, Aero, second in a tower for two, Powder, caught by Aero...
Retrograde: she shows four attacks, and time runs backwards: they come last one first, on top of everyone's debuffs.
Finale: the first inside the second."""
import itertools
from lib import *

ERUPT, WATER, STACK, ICE = 2460, 2461, 2454, 2462
AERO, POWDER, AERO_WARD, POWDER_WARD, WARDED = 2463, 4166, 1668, 1667, 17.5
BUGS = [dict(Status=AERO, Action=40280, Seconds=7.5, Radius=15.0, Passes=True, Ward=AERO_WARD, WardSeconds=WARDED),
        dict(Status=POWDER, Action=40250, Seconds=7.5, Radius=5.0, Passes=True, Ward=POWDER_WARD, WardSeconds=WARDED)]
FIGHT = Fight("waltz", "The Last Waltz (Ultimate, original)", 1238, 17831, "Oracle of Darkness", 187.0, auto=40264, auto_base=140, hp=52.0, start=(0, 0),
              floors={40: 1, 41: 1}, wears=(0x100041F53, [0x0, 0x10001]), bugs=BUGS)
BEAT = 7.5


def pulsar(p, t, base=320): p.raid(t, 40282, 5.0, base, "Shockwave Pulsar")


def dance(p, t):
    """On whoever is farthest from her, then on whoever is nearest: a tank each time, the other tank out of it."""
    p.mark(t - 5, "Somber Dance"); p.say_cast(t, 40283, 5.0)
    p.baited(t + 0.6, 40284, circle(8, Centre="target"), ["far"], base=620, name="Somber Dance", stands=["T1"])
    p.baited(t + 3.6, 40285, circle(8, Centre="target"), ["near"], base=620, name="Somber Dance", stands=["T2"])
    p.go(t + 0.4, {"T1": at(0, 18.0)}, t + 3.9); p.go(t + 0.4, {"T2": at(0, 3.0)}, t + 3.9, exact=True)
    p.go(t + 0.4, {s: at(180 + 22 * (i - 2.5), 10.5) for i, s in enumerate(HEALS + DPS)}, t + 3.9)


class Floor:
    """Where everybody is, so that of the ways to do a beat the one with the least running is taken."""
    def __init__(self, where): self.at = dict(where)
    def best(self, plans):
        cost = lambda w: (max(0, max(math.dist(self.at[s], q) for s, q in w.items()) - 14) * 5, sum(math.dist(self.at[s], q) ** 2 for s, q in w.items()))
        w = min(plans, key=cost); self.at.update(w); return w


# ---------------------------------------------------------------- the jobs that pass
class Chain:
    """Who has what: `caught` (by an Aero), `aero`, `second` (in the tower for two), `powder`; a support and a damage dealer each."""
    def __init__(self, p, t, first):
        self.now = {k: dict(zip(("caught", "aero", "second", "powder"), p.mix(g))) for k, g in (("S", SUP), ("D", DPS))}
        for j in self.now.values():
            p.status(t, j["aero"], AERO, first - t); p.status(t, j["powder"], POWDER, first - t)
            p.status(t, j["second"], AERO_WARD, first - t + 10.5); p.status(t, j["caught"], POWDER_WARD, first - t + 10.5)
    def on(self):
        for k, j in self.now.items(): self.now[k] = dict(aero=j["caught"], second=j["aero"], powder=j["second"], caught=j["powder"])
    def last(self, floor):
        """The last ones must find nobody new: the Aeros apart, each Powder with whoever has just had one."""
        def plan(q, m):
            w = {}
            for k, side in (("S", 0), ("D", 180)):
                j = self.now[k]; a = q + side
                w[j["aero"]] = at(a, 18.6); w[j["powder"]] = at(a + 90 * m, 7.0); w[j["caught"]] = at(a + 90 * m, 7.6); w[j["second"]] = at(a + 90 * m, 18.0)
            return w
        return floor.best([plan(q, m) for q in range(0, 360, 45) for m in (1, -1)])


def setup(p):
    p.F.info(40280, "Dark Aero III", 60, circle(15, Centre="caster")); p.F.info(40250, "Powder Blast", 300, circle(5, Centre="caster"), Split=True)


def danse(p, t, first, rounds, floor):
    p.mark(t - 4, "Danse Macabre"); p.say_cast(t, 40301, 4.0); setup(p); c = Chain(p, t + 0.4, first)
    for n in range(rounds):
        b = first + BEAT * n; base = p.one([0, 45]); where = p.mix([base + 90 * i for i in range(4)]); ones, twos = where[:2], where[2:]
        p.cast(b + 0.4, 40291, 4.6)
        def plan(o, w):
            pos = {}
            for k, a, d in (("S", o[0], w[0]), ("D", o[1], w[1])):
                j = c.now[k]; far = o[1] if k == "S" else o[0]
                # Caught by their own side's Aero alone: on the side of that tower away from the other one.
                away = a - 45 if (far - a) % 360 == 90 else a + 45
                pos[j["aero"]] = at(a, 15.0); pos[j["powder"]] = at(d, 14.6); pos[j["second"]] = at(d, 15.6); pos[j["caught"]] = at(away, 5.0)
            return pos
        turn_ = lambda o: sorted(o, key=lambda q: q % 360)      # the support has the first clockwise from north
        w = plan(turn_(ones), turn_(twos)); floor.at.update(w); p.go(b - 0.25, w, b + 0.55, exact=True)
        S, D = c.now["S"], c.now["D"]
        for q, j in zip(turn_(ones), (S, D)): p.tower(b, 40237, *at(q, 15.0), 4.0, [j["aero"]], s=6.0, base=110, name="Lone Step", exact=True)
        for q, j in zip(turn_(twos), (S, D)): p.tower(b, 40320, *at(q, 15.0), 4.0, [j["powder"], j["second"]], s=6.0, base=75, name="Paired Step", exact=True)
        p.baited(b + 0.4, 40235, rect(60, 5), ["near", "near"], 0, 0, base=150, name="Sinbound Meltdown", stands=[S["caught"], D["caught"]])
        c.on()
    b = first + BEAT * rounds; p.go(b - 0.25, c.last(floor), b + 0.4, exact=True)


# ---------------------------------------------------------------- the room, shown and then backwards
def strikes(kind, f):
    """What goes off for each: [(action, shape, facing)]. f: the way that is safe."""
    if kind == "half": return [(25240, cone(40, 180), f + 180)]
    if kind == "quads": return [(23958, cone(60, 90), f + 90), (23958, cone(60, 90), f + 270)]
    if kind == "in": return [(22962, donut(10, 20), 0)]
    return [(20016, circle(10), 0)]


NAMES = {25240: "Severed Hour", 23958: "Time Bomb", 22962: "Outer Hour", 20016: "Inner Hour"}
def room(p, show, beats, kinds):
    """She shows them two seconds apart; they go off last one first."""
    seq = [(k, p.one([0, 90, 180, 270]) if k == "half" else p.one([45, 135]) if k == "quads" else 0) for k in kinds]
    for i, (kind, f) in enumerate(seq):
        for aid, shape, g in strikes(kind, f):
            u = show + 2.0 * i; h = p.helper(u, u + 1.6, 0, 0, g % 360); p.E(u, "cast", a=h, id=aid, s=1.3, f=float(g % 360), tell=1)
    back = seq[::-1]
    for b, (kind, f) in zip(beats, back):
        for aid, shape, g in strikes(kind, f): p.aoe(b, aid, shape, 0, 0, float(g % 360), s=1.4, name=NAMES[aid], base=340)
    return back


def spots(job, kind, f, o):
    """Where a beat's groups can stand in what is left of the room. o: which of the ways round."""
    if kind == "in": return {"spread": ([at(o + 90 * i, 8.6) for i in range(4)], (0, 0)), "pairs": [at(o + 90 * i, 6.6) for i in range(4)], "parties": [at(o, 5.5), at(o + 180, 5.5)], "ice": (0, 0)}[job]
    if kind == "out": return {"spread": ([at(o + 90 * i, 17.0) for i in range(4)], at(o + 45, 14.0)), "pairs": [at(o + 90 * i, 14.5) for i in range(4)], "parties": [at(o, 13.5), at(o + 180, 13.5)], "ice": at(o, 13.5)}[job]
    if kind == "half": return {"spread": ([at(f + a, 17.0) for a in (-75, -25, 25, 75)], at(f, 5.0)), "pairs": [at(f + a, 14.5) for a in (-68, -23, 23, 68)], "parties": [at(f - 45, 11.0), at(f + 45, 11.0)], "ice": at(f, 7.0)}[job]
    q = f + 180 * (o // 45 % 2)
    return {"spread": ([at(q - 30, 17.5), at(q + 30, 17.5), at(q + 150, 17.5), at(q + 210, 17.5)], at(q, 8.0)), "pairs": [at(q + a, 14.5) for a in (-25, 25, 155, 205)], "parties": [at(q, 11.0), at(q + 180, 11.0)], "ice": at(q, 8.0)}[job]


def huddle(seats, xz): return {s: (xz[0] + a, xz[1] + b) for s, (a, b) in zip(seats, ((0, 0), (0.7, 0), (-0.7, 0), (0, 0.7), (0, -0.7), (0.6, 0.6), (-0.6, -0.6), (0.6, -0.6)))}


def retrograde(p, t, show, given, beats, floor):
    """Four apart and four together; four pairs; light parties; everyone inside one ring of ice: when is on the debuffs, and
    where there is room for it is whichever of the four she showed comes then."""
    p.mark(t - 4, "Retrograde"); p.say_cast(t, 40298, 4.0); back = room(p, show, beats, p.mix(["half", "quads", "in", "out"]))
    p.F.info(40279, "Dark Blizzard III", 260, donut(3, 12, Centre="target"))
    for b, job, (kind, f) in zip(beats, p.mix(["spread", "pairs", "parties", "ice"]), back):
        d = b - given; ways = []
        if job == "spread":
            apart = p.r.sample(ALL, 4); rest = [s for s in ALL if s not in apart]; on = p.one(rest)
            p.status(given, apart, ERUPT, d); p.status(given, on, STACK, d)
            p.spread(b, 40274, apart, 6.0, base=180, name="Dark Eruption"); p.stack(b, 40277, on, rest, 6.0, base=640, name="Unholy Darkness")
            for o in (0, 45, 90, 135, 180, 225, 270, 315):
                four, mid = spots(job, kind, f, o); ways += [dict(zip(x, four)) | huddle(rest, mid) for x in itertools.permutations(apart)]
        elif job == "pairs":
            hold, join = p.role(); hold, join = sorted(hold, key=ALL.index), sorted(join, key=ALL.index); p.status(given, hold, WATER, d)
            two = [(a, next(x for x in join if partner(a) == x)) for a in hold]
            for a, x in two: p.stack(b, 40271, a, [a, x], 6.0, base=340, name="Dark Water III")
            for o in (0, 45):
                for order in itertools.permutations(two): w = {}; [w.update(huddle(x, q)) for x, q in zip(order, spots(job, kind, f, o))]; ways.append(w)
        elif job == "parties":
            a, x = p.r.sample(ALL, 2); left, right = list(G1), list(G2); p.status(given, [a, x], STACK, d)
            other_one = {k: v for m, n in (("T1", "T2"), ("H1", "H2"), ("D1", "D2"), ("D3", "D4")) for k, v in ((m, n), (n, m))}
            for g, other in ((left, right), (right, left)):
                if a in g and x in g: y = other_one[x] if other_one[x] != a else x; g[g.index(x)] = y; other[other.index(y)] = x; break
            if a in right: left, right = right, left
            p.stack(b, 40277, a, left, 6.0, base=640, name="Unholy Darkness"); p.stack(b, 40277, x, right, 6.0, base=640, name="Unholy Darkness")
            for o in range(0, 360, 45): u, v = spots(job, kind, f, o); ways += [huddle(left, u) | huddle(right, v), huddle(left, v) | huddle(right, u)]
        else:
            on = p.one(ALL); p.status(given, on, ICE, d); p.E(b, "act", a=p.helper(b - 0.3, b, 0, 0, on=on), id=40279, x=0, z=0, f=0.0, on=on)
            for o in range(0, 360, 45): ways.append(huddle([on] + [s for s in ALL if s != on], spots(job, kind, f, o)))
        p.go(b - 0.25, floor.best(ways), b + 0.3, exact=True)


def finale(p, t, show, given, first, floor):
    p.mark(t - 4, "Finale"); p.say_cast(t, 40240, 4.0); setup(p); beats = [first + BEAT * i for i in range(4)]
    back = room(p, show, beats, p.mix(["half", "quads", "out", p.one(["half", "quads", "out"])])); c = Chain(p, given, first)
    for b, (kind, f) in zip(beats, back):
        S, D = c.now["S"], c.now["D"]
        def plan(o, m, swap):
            w = {}
            for (k, side), j in zip((("S", 0), ("D", 1)), (D, S) if swap else (S, D)):
                if kind == "half": sg = 1 if side else -1; a, near, two = at(f + 84 * sg, 18.4), at(f + 66 * sg, 8.0), at(f + 18 * sg * m, 17.6)
                elif kind == "quads": q = f + 180 * side; a, near, two = at(q - 39 * m, 18.4), at(q - 33 * m, 9.0), at(q + 38 * m, 18.0)
                else: q = o + 180 * side; a, near, two = at(q, 18.4), at(q + 25 * m, 12.8), at(q + 90 * m, 17.6)
                w[j["aero"]] = a; w[j["caught"]] = near; w.update(huddle([j["powder"], j["second"]], two))
            return w
        w = floor.best([plan(o, m, x) for o in range(0, 360, 45) for m in (1, -1) for x in (0, 1)]); p.go(b - 0.25, w, b + 0.4, exact=True); c.on()
    b = first + BEAT * 4; p.go(b - 0.25, c.last(floor), b + 0.4, exact=True)


def pull(p):
    p.E(0.02, "weather", id=105, d=0.0); floor = Floor({s: at(CLOCK[s], 8.0) for s in ALL})
    pulsar(p, 10.0); danse(p, 16.5, 26.0, 4, floor)                       # beats at 26, 33.5, 41, 48.5, and the last at 56
    pulsar(p, 63.0)
    retrograde(p, 69.5, 71.0, 79.5, (87.0, 93.0, 99.0, 105.0), floor)
    pulsar(p, 111.5); dance(p, 119.0)
    finale(p, 128.0, 129.5, 138.0, 145.5, floor)                          # 145.5, 153, 160.5, 168, and the last at 175.5
    p.mark(177.0, "Memory's End (enrage)"); p.enrage(185.5, 40305, 8.5, "Memory's End (enrage)")
