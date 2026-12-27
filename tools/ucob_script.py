"""The Unending Coil of Bahamut, written out by hand as a fight script, phase by phase.

Nothing here is copied from a recorded pull: no positions of the boss, the party or anything that
follows them, and no recorded targets. The recordings were only read to learn which attacks there
are, what shape they are, roughly when they go off and what the game picks at random. Each pull's
randomness is rolled here, many times over, and each run of the simulator plays one of those rolls.

Where the party stands is the static's strat, as Anthony described it (see each phase).

usage: ucob_script.py <ucob.json.gz>   (replaces the written phases' pulls in place)
"""
import gzip, json, math, os, random, sys

SUP = ["T1", "T2", "H1", "H2"]
DPS = ["D1", "D2", "D3", "D4"]
ALL = SUP + DPS
NONTANK = ["H1", "H2"] + DPS
MELEE = ["D1", "D2"]
RANGED_PARTY = ["H1", "H2", "D3", "D4"]

# Waymarks (the static's): 1 north, 2 south-west and 3 south-east, the three neurolink spots; 4 south,
# where Nael is tanked. Arena centre (0, 0); north is -z.
WM = {1: (0.0, -8.0), 2: (-6.93, 4.0), 3: (6.93, 4.0), 4: (0.0, 9.0)}

# The arena's own scenery (the floor and its rings), as the duty has it.
ARENA = [(7146578, 0.02, 1), (7109960, 0.02, 1), (7103516, 0.02, 1), (7081610, 0.0, 4), (7081292, 0.0, 1), (7081291, 0.0, 1)]
def ARENA_OBJ(lay): return f"0.0:O{lay}"


def d2(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def along(bearing):
    """A unit step the way of a compass bearing (0 north, 90 east)."""
    r = math.radians(bearing)
    return (math.sin(r), -math.cos(r))
def at(p, bearing, dist):
    u = along(bearing)
    return (round(p[0] + u[0] * dist, 2), round(p[1] + u[1] * dist, 2))
def bearing_of(p):
    return math.degrees(math.atan2(p[0], -p[1])) % 360.0


class Pull:
    def __init__(self, rng):
        self.r = rng
        self.ev = []
        self.casts = []
        self.g = None           # the mechanic being written, and when each is over (a phase change waits for it)
        self.ends = {}
        self.pushes = []

    def one(self, name, over, write, *args, **kw):
        """A mechanic: once it has started it is played to its end, even if the boss is pushed meanwhile."""
        self.g = name; self.ends[name] = round(over, 2)
        try: return write(*args, **kw)
        finally: self.g = None

    def E(self, t, k, **f):
        e = {"t": round(t, 2), "k": k}
        e.update({a: b for a, b in f.items() if b is not None})
        if self.g: e["g"] = self.g
        self.ev.append(e)

    def spot(self, t, seat, p, until, by=None, hold=False, pin=False):
        self.E(t, "spot", who=seat, x=round(p[0], 2), z=round(p[1], 2), d=round(until - t, 2),
               s=round(by - t, 2) if by is not None else None, rel=3 if pin else 1 if hold else None)      # pin: whatever burns there (a tower)

    def arena(self):
        for lay, y, tl in ARENA:
            self.E(0.0, "obj", a=ARENA_OBJ(lay), id=2007457, x=0.0, z=0.0, y=y, lay=lay, ev=0, tl=tl, tgt=5, rot=32767)

    def sorted_seats(self, seats):
        return sorted(seats, key=ALL.index)


# ---------------------------------------------------------------- Twintania
#
# The static's strat:
#   - Twintania is tanked where the first neurolink will drop (waymark 1, north) with Plummet aimed north
#     from there; at each other spot (waymarks 2 and 3, where the next neurolinks drop) it is aimed straight
#     out to the arena's edge.
#   - Twisters: the safe stack is behind the boss: the ranged and healers stand there, the melee at max
#     melee on the flanks, and once the twisters drop everyone runs in under the boss.
#   - Hatch: the targets take the neurolinks on waymarks 1, 2 and 3; with two targets the one higher in the
#     party list takes the first neurolink (waymark 1), the other the second.
#   - Liquid Hell goes on whoever is furthest from Twintania, drop by drop (476 of the 623 drops in
#     the static's recorded pulls, and most of the rest the second furthest): a healer baits the first two sets, a ranged damage dealer the rest, out by the edge
#     where the static runs them.
TW = "0.0:T"
def RAG(i): return f"0.0:R{i}"      # Ragnarok: the hidden helpers of the transition
def GEM(i): return f"0.0:G{i}"      # Nael Geminus: Meteor Stream's helpers
NAEL0 = "0.0:N"                      # Nael deus Darnus coming in (Dalamud Dive)
def OVI(i): return f"0.0:V{i}"      # the Oviforms (Hatch)


# How far ahead or behind the middle pace each recorded pull ran, stretch by stretch (the first twister,
# the first neurolink, the second Death Sentence, the second neurolink, the third Death Sentence, the
# fourth Generate, the last neurolink, Heavensfall).
TW_PACES = [[-0.02, 1.71, 1.83, 3.3, 3.21, 3.14, 2.83, 2.65], [-0.02, 1.32, 1.32, 2.85, 2.61, 2.64, 2.34, 2.09], [0.01, 0.95, 0.91, 2.14, 1.88, 1.91, 1.54, 1.57],
            [0.04, 1.07, 0.92, 1.13, 1.17, 1.2, 0.76, 0.7], [0.02, 0.98, 0.82, 1.05, 0.84, 0.78, 0.13, 0.16], [0.02, 0.77, 0.89, 0.74, 0.65, 0.7, 0.29, 0.16],
            [-1.41, -0.77, -0.82, -0.82, -0.95, -0.96, -0.14, -0.17], [0.07, -2.23, -2.34, -0.73, -0.66, -0.71, -1.37, -1.29], [-0.02, -1.37, -1.29, -1.3, -1.26, -1.29, -1.7, -1.59],
            [0.02, -1.56, -1.53, -1.58, -1.59, -1.57, -1.92, -2.04], [-0.11, -2.36, -2.34, -1.91, -2.26, -2.26, -2.32, -2.29], [-0.05, -1.75, -1.64, -1.73, -1.96, -1.96, -2.58, -2.54]]


class Twintania(Pull):
    def autos(self, start, end, holder_at):
        t = start
        while t < end:
            if not any(a - 0.4 <= t <= b for a, b in self.casts):
                b, fc = self.boss_at(t)
                self.E(t, "act", a=TW, id=9895, x=b[0], z=b[1], f=fc, on="MT", hits=["MT"])
            t += 3.05

    def boss_at(self, t):
        """Where the boss is tanked at t (the waymark it is on, or walking to)."""
        if t < self.move2: return WM[1], 0.0
        if t < self.move3: return WM[2], 240.0
        return WM[3], 120.0

    def twister(self, tc):
        r = self.r
        boss, face = self.boss_at(tc + 2.0)
        behind = (face + 180.0) % 360.0
        self.E(tc, "cast", a=TW, id=9898, s=1.7, f=face)
        self.casts.append((tc, tc + 2.2))
        self.E(tc + 1.97, "act", a=TW, id=9898, x=boss[0], z=boss[1], f=face, on=TW, hits=[])
        # Before: the ranged and healers stacked behind the boss, the melee at max melee on the flanks.
        stack = at(boss, behind, 7.0)
        free = lambda seats: [x for x in seats if x not in self.busy(tc + 2.0)]
        for seat in free(RANGED_PARTY):
            self.spot(tc - 2.5, seat, stack, tc + 1.8, hold=True)
        if "D1" in free(MELEE): self.spot(tc - 2.5, "D1", at(boss, (face - 90.0) % 360.0, 4.0), tc + 1.8, hold=True)
        if "D2" in free(MELEE): self.spot(tc - 2.5, "D2", at(boss, (face + 90.0) % 360.0, 4.0), tc + 1.8, hold=True)
        for seat, way in (("T1", 35.0), ("T2", -35.0)):
            if seat not in self.busy(tc + 2.0): self.spot(tc - 1.5, seat, at(boss, (face + way) % 360.0, 4.0), tc + 1.8, hold=True)
        # Dropped under four of the party, where they stood as the cast went off.
        # (those held on a neurolink for an orb aren't among them: they'd have nowhere to go)
        dropped = r.sample([x for x in ALL if x not in self.busy(tc + 2.0)], 4)
        for i, seat in enumerate(dropped):
            key = f"0.0:W{int(tc)}_{i}"
            self.E(tc + 1.97, "mark", a=key, who=seat)
            self.E(tc + 2.2, "obj", a=key, id=2001168, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=4, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(tc + 8.1, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(tc + 8.4, "unobj", a=key)
        # As it goes off everyone runs in under the boss; the tanks step a few yalms round it.
        under = at(boss, behind, 2.0)
        for seat in free(NONTANK):
            self.spot(tc + 1.8, seat, under, tc + 8.6, hold=True)
        for seat, way in (("T1", 50.0), ("T2", -50.0)):
            if seat in self.busy(tc + 2.0): continue
            self.spot(tc + 1.8, seat, at(boss, (face + way) % 360.0, 6.5), tc + 8.6, hold=True)

    def fireball(self, ti, ta, pool=NONTANK, tank=True):
        target = self.r.choice(pool)
        self.E(ti, "icon", who=target, id=117)
        together = [s for s in NONTANK if s == target or s not in self.busy(ta)] + (["T2" if self.holder_at(ta) == "T1" else "T1"] if tank else [])
        self.E(ta, "act", a=TW, id=9900, x=0.0, z=0.0, f=0.0, on=target, hits=together)
        # Everyone but the tanks stacks behind the boss.
        boss, face = self.boss_at(ta)
        stack = at(boss, (face + 180.0) % 360.0, 2.0)
        off = "T2" if self.holder_at(ta) == "T1" else "T1"
        for seat in NONTANK + ([off] if tank else []):
            if seat in self.busy(ta): continue
            self.spot(ta - 3.0, seat, stack, ta + 0.6, by=ta - 0.5, hold=True)
        return target

    def busy(self, t):
        return {s for s, a, b in self.jobs if a - 0.5 <= t <= b + 0.5}

    def death_sentence(self, tc):
        self.E(tc, "cast", a=TW, id=9897, s=3.7, f=0.0, on="MT")
        self.casts.append((tc, tc + 4.2))
        self.E(tc + 3.99, "act", a=TW, id=9897, x=0.0, z=0.0, f=0.0, on="MT", hits=["MT"], gives=[["MT", 1272, 34.0, 0]])

    def plummet(self, t):
        self.E(t, "act", a=TW, id=9896, x=0.0, z=0.0, f=0.0, on="MT", hits=["MT"])

    def neurolink(self, t, n):
        self.E(t - 1.1, "ctl", a=TW, c=407, p=[148, 0, 0, 0])
        x, z = WM[n]
        self.E(t, "obj", a=f"0.0:L{n}", id=2001151, x=x, z=z, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767)
        self.neuros.append(n)

    def liquid_hell(self, t0, arc, baits, step=17.0, out=19.0):
        """Five drops 1.15s apart, each on whoever is furthest from Twintania as it goes off, leaving a burning puddle.
        One of the party baits them all (a healer the first two sets, a ranged damage dealer after): out by the edge
        beyond everyone else, running along it a step a drop."""
        free = [s for s in baits + [x for x in NONTANK if x not in baits] if s not in self.busy(t0) and s not in self.busy(t0 + 6.0)]
        target = free[0]
        self.jobs.append((target, t0 - 3.0, t0 + 5.5))
        for k in range(5):
            t = t0 + 1.15 * k
            self.spot(t - (3.0 if k == 0 else 1.15), target, at((0.0, 0.0), (arc + step * k) % 360.0, out), t + 0.4, by=t - 0.2)
            key = f"0.0:F{int(t0)}_{k}"
            self.E(t, "mark", a=key, who="far", b=TW, v=True)
            self.E(t, "act", a=TW, id=9901, x=0.0, z=0.0, f=0.0, on=target, hits=[target], pick="farthest")
            self.E(t + 1.22, "obj", a=key, id=2001150, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(t + 12.9, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(t + 13.2, "unobj", a=key)

    def generate(self, ti, count, hatch_at, first=False):
        """Generate: an Oviform for each marked player flies at them and hatches. The marked take the
        neurolinks: one target the first; two, the one higher in the party list the first, the other the second."""
        r = self.r
        last = hatch_at[-1] if hatch_at else ti + 7.0
        base = DPS
        pool = [s for s in base if s not in self.busy(ti) and s not in self.busy(last)] or DPS
        targets = self.sorted_seats(r.sample(pool, count))
        boss, face = self.boss_at(ti)
        self.E(ti + 0.09, "cast", a=TW, id=9902, s=2.7, f=face)
        self.casts.append((ti, ti + 3.3))
        self.E(ti + 3.06, "act", a=TW, id=9902, x=boss[0], z=boss[1], f=face, on=TW, hits=[])
        for i, seat in enumerate(targets):
            self.E(ti, "icon", who=seat, id=118)
            self.ovi += 1
            o = OVI(self.ovi)
            self.E(ti + 0.3, "spawn", a=o, x=boss[0], z=boss[1], f=face, tg=False, hid=True, model=0, anim=[0, 0])
            if hatch_at is None:
                self.E(ti + 6.5, "gone", a=o)
                continue
            link = WM[self.neuros[i]]
            self.jobs.append((seat, ti, hatch_at[i] + 0.5))
            self.spot(ti + 0.2, seat, link, hatch_at[i] + 0.6, by=hatch_at[i] - 1.0)
            # The orb chases them from a second and a half after the cast.
            t = ti + 4.66
            while t < hatch_at[i] - 0.15:
                self.E(t, "move", a=o, x=0.0, z=0.0, f=0.0, at=seat, s=7.0)
                t += 0.25
            self.E(hatch_at[i] - 0.1, "put", a=o, x=0.0, z=0.0, f=0.0, at=seat)
            hit = [seat]
            if first:
                # The first orb is shared: H1 (D2 when H1 is the one marked) meets the target on the neurolink.
                mate = "D2" if seat == "H1" else "H1"
                if mate not in self.busy(hatch_at[i]):
                    self.jobs.append((mate, hatch_at[i] - 3.0, hatch_at[i] + 0.5))
                    self.spot(hatch_at[i] - 3.0, mate, at(link, 90.0, 0.8), hatch_at[i] + 0.6, by=hatch_at[i] - 0.8, hold=True)
                    hit.append(mate)
            self.E(hatch_at[i], "act", a=o, id=9903, x=0.0, z=0.0, f=0.0, on=seat, hits=hit, gives=[[h, 1434, 15.96, 0] for h in hit])
            self.E(hatch_at[i] + 9.1, "ctl", a=o, c=39, p=[0, 0, 0, 0])
            self.E(hatch_at[i] + 11.0, "gone", a=o)
        return targets

    def holder_at(self, t):
        swaps = getattr(self, "swaps", [])
        n = sum(1 for s in swaps if s + 0.6 <= t)
        return "T1" if n % 2 == 0 else "T2"

    def play(self):
        r = self.r
        self.swaps = [20.49 + 3.99, 58.42 + 3.99, 107.75 + 3.99]
        self.jobs = []          # (seat, from, to): a player busy with something of their own
        self.healers, self.ranged = r.sample(["H1", "H2"], 2), r.sample(["D3", "D4"], 2)
        self.neuros = []
        self.ovi = 0
        # The pace of the phase (how fast the party pushes Twintania's health): one of the paces the recorded
        # pulls went at, stretch by stretch, and a little either way.
        pace = [x + r.uniform(-0.12, 0.12) for x in r.choice(TW_PACES)]
        g0, g1, g2, g3, g4, g5, g6, g7 = pace
        j = g1
        self.move2, self.move3 = 35.2 + g1, 79.6 + g3
        self.swaps = [20.49 + g0 + 3.99, 58.42 + g2 + 3.99, 107.75 + g4 + 3.99]
        self.E(0.0, "weather", id=2, d=0.0)
        self.arena()
        self.E(0.0, "spawn", a=TW, x=0.0, z=-15.0, f=180.0, tg=True, hid=False, boss=True)
        for i in range(1, 9): self.E(0.0, "spawn", a=RAG(i), x=0.0, z=0.0, f=180.0, tg=False, hid=True, model=0, anim=[0, 0])
        self.E(0.91, "octl", a=ARENA_OBJ(7109960), c=413, p=[4, 8, 0, 0])
        # Tanked on waymark 1 facing north, then dragged to each next neurolink spot facing out.
        self.E(0.0, "hold", f=0.0, v=True)
        self.E(0.3, "walk", a=TW, x=WM[1][0], z=WM[1][1], f=0.0, s=6.0)
        self.E(self.move2, "walk", a=TW, x=WM[2][0], z=WM[2][1], f=240.0, s=4.0)
        self.E(self.move2, "hold", f=240.0, v=True)
        self.E(self.move3, "walk", a=TW, x=WM[3][0], z=WM[3][1], f=120.0, s=4.0)
        self.E(self.move3, "hold", f=120.0, v=True)

        self.one("plummet 7", 7.07 + 0.8, self.plummet, 7.07)
        self.one("twister 11", 11.21 + g0 + 8.7, self.twister, 11.21 + g0)
        self.one("fireball 11", 16.38 + g0 + 0.8, self.fireball, 11.11 + g0, 16.38 + g0, tank=False)
        self.one("death sentence 20", 20.49 + g0 + 4.8, self.death_sentence, 20.49 + g0)
        # (not while the tanks are still trading places after Death Sentence)
        # (only when she is slow to be pushed: seven seconds after it began, if she hasn't left for the neurolink by then)
        if 30.09 + g1 - 1.1 > 20.49 + g0 + 7.5: self.one("plummet 27", 20.49 + g0 + 7.15 + 0.8, self.plummet, 20.49 + g0 + 7.15)
        self.neurolink(30.09 + g1, 1)
        self.one("liquid hell 38", 38.38 + g1 + 6.2, self.liquid_hell, 38.38 + g1, 28.0, self.healers)
        self.one("generate 44", 51.67 + g1 + 0.9, self.generate, 44.14 + g1, 1, [51.67 + g1], first=True)
        self.one("liquid hell 50", 50.59 + g1 + 6.2, self.liquid_hell, 50.59 + g1, 6.0, self.healers, -17.0)
        self.one("death sentence 58", 58.42 + g2 + 4.8, self.death_sentence, 58.42 + g2)
        self.one("generate 66", 74.06 + g2 + 0.9, self.generate, 66.49 + g2, 1, [74.06 + g2])
        self.one("twister 70", 70.75 + g2 + 8.7, self.twister, 70.75 + g2)
        self.neurolink(75.11 + g3, 2)
        self.one("liquid hell 83", 83.36 + g3 + 6.2, self.liquid_hell, 83.36 + g3, 333.0, self.ranged, -17.0)
        self.one("generate 89", 96.99 + g3 + 0.9, self.generate, 89.17 + g3, 2, [96.79 + g3, 96.99 + g3])
        self.one("liquid hell 95", 95.61 + g3 + 6.2, self.liquid_hell, 95.61 + g3, 62.0, self.ranged, -17.0)
        self.one("fireball 95", 102.59 + g3 + 0.8, self.fireball, 95.32 + g3, 102.59 + g3, NONTANK, tank=False)
        self.one("death sentence 107", 107.75 + g4 + 4.8, self.death_sentence, 107.75 + g4)
        self.one("plummet 114", 114.9 + g4 + 0.8, self.plummet, 114.9 + g4)
        self.one("generate 118", 127.05 + g5 + 0.9, self.generate, 118.94 + g5, 2, [126.75 + g5, 127.05 + g5])
        self.one("twister 123", 123.12 + g5 + 8.7, self.twister, 123.12 + g5)
        self.one("plummet 130", 130.35 + g5 + 0.8, self.plummet, 130.35 + g5)
        self.one("liquid hell 132", 132.63 + g5 + 6.2, self.liquid_hell, 132.63 + g5, 285.0, self.ranged)
        self.one("generate 138", 146.2 + g5 + 0.9, self.generate, 138.44 + g5, 2, [146.0 + g5, 146.2 + g5])
        # Her health moves her on: each neurolink at 74% and 44%, and she leaves when it is gone.
        self.pushes = [dict(Hp=0.74, At=round(30.09 + g1 - 1.2, 2)), dict(Hp=0.44, At=round(75.11 + g3 - 1.2, 2)), dict(Hp=0.0, At=round(143.12 + g5, 2))]
        # Twintania leaves: the last neurolink drops, and Nael comes in with the Heavensfall.
        self.E(143.12 + g5, "tg", a=TW, v=False)
        self.neurolink(144.36 + g6, 3)
        self.E(147.6 + g6, "ctl", a=TW, c=407, p=[7738, 0, 0, 0])
        hf = 151.53 + g7
        self.E(hf - 3.0, "weather", id=21, d=1.0)
        self.E(hf - 0.5, "hold", v=False)
        f73, f72, f71 = ARENA_OBJ(7081291), ARENA_OBJ(7081292), ARENA_OBJ(7081610)
        for dt, a, c, p in [(-0.08, f73, 413, [4, 8]), (0.36, f72, 410, [3, 0]), (0.36, f73, 413, [16, 32]), (0.36, f71, 409, [2, 2147811900]),
                            (3.83, f73, 410, [1, 0]), (3.93, f73, 413, [64, 128]), (5.74, f73, 413, [256, 512]), (7.44, f73, 413, [1024, 2048]),
                            (8.03, f73, 410, [1, 0]), (9.24, f73, 413, [4096, 8192]), (11.05, f73, 413, [16384, 32768]), (11.05, f71, 409, [1, 2147811900])]:
            self.E(hf + dt, "octl", a=a, c=c, p=p + [0, 0])
        self.E(hf, "act", a=RAG(8), id=9912, x=0.0, z=0.0, f=180.0, on=r.choice(ALL), hits=list(ALL))
        # Thermionic Burst: eight cones from the middle, then eight more turned half way between.
        waves = [[0.0 + 45.0 * k for k in range(8)], [23.0 + 45.0 * k for k in range(8)]]
        r.shuffle(waves)
        for w, (tc, ta) in enumerate(((hf + 3.95, hf + 6.91), (hf + 8.09, hf + 11.09))):
            for i, f in enumerate(waves[w]):
                self.E(tc, "cast", a=RAG(i + 1), id=9913, s=2.7, f=f)
                self.E(ta, "act", a=RAG(i + 1), id=9913, x=0.0, z=0.0, f=f, hits=[])
        # Meteor Stream: four of the party, then the other four, each one a spread under them.
        for i in range(1, 5): self.E(hf + 4.81, "spawn", a=GEM(i), x=0.0, z=-15.0, f=180.0, tg=False, hid=True, model=0, anim=[0, 0])
        for k, seat in enumerate(ALL):
            # Between the first eight cones, and as those have gone off between the next.
            a, b = waves[0][0] + 22.5 + 45.0 * k, waves[1][0] + 22.5 + 45.0 * k
            if b - a > 22.5: b -= 45.0
            self.spot(hf + 1.0, seat, at((0.0, 0.0), a, 17.0), hf + 7.0, by=hf + 4.5, hold=True)
            self.spot(hf + 7.0, seat, at((0.0, 0.0), b, 17.0), hf + 12.4, hold=True)
        order = list(ALL); r.shuffle(order)
        for half, ta in ((order[:4], hf + 5.51), (order[4:], hf + 8.71)):
            for i, seat in enumerate(half):
                self.E(ta - 0.25, "put", a=GEM(i + 1), x=0.0, z=0.0, f=180.0, at=seat)
                self.E(ta, "act", a=GEM(i + 1), id=9920, x=0.0, z=0.0, f=180.0, on=seat, hits=[seat])
        self.E(hf + 10.86, "spawn", a=NAEL0, x=0.0, z=-15.0, f=180.0, tg=False, hid=True, model=0, anim=[0, 0])
        self.E(hf + 11.56, "act", a=NAEL0, id=9921, x=0.0, z=0.0, f=180.0, on="MT", hits=["MT"])
        # Who has the boss: T1 first, swapped after each Death Sentence.
        swaps = sorted(e["t"] for e in self.ev if e["k"] == "act" and e.get("id") == 9897)
        def holder_at(t):
            n = sum(1 for s in swaps if s + 0.6 <= t)
            return "T1" if n % 2 == 0 else "T2"
        self.autos(3.94, 143.0 + g5, holder_at)
        # Whatever still burns on the floor goes out as she leaves.
        left = 143.12 + g5
        for e in self.ev:
            if e["k"] in ("octl", "unobj") and str(e["a"]).startswith(("0.0:F", "0.0:W")) and e["t"] > left: e["t"] = round(left if e["k"] == "octl" else left + 0.3, 2)
        self.length = round(hf + 16.2, 2)
        # No swing on top of Death Sentence: there is a moment to heal the tank in between.
        sentences = [e["t"] for e in self.ev if e["k"] == "act" and e["id"] == 9897]
        for e in self.ev:
            if e["k"] == "act" and e["id"] == 9895:
                for s in sentences:
                    if 0.0 <= e["t"] - s < 1.8: e["t"] = round(s + 1.8, 2)
        self.ev.sort(key=lambda e: e["t"])


def actors_tw():
    a = {TW: {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0, "HpMillions": 2.35}}
    for i in range(1, 9): a[RAG(i)] = {"Base": 6358, "Name": "Ragnarok", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 0.022}
    for i in range(1, 5): a[GEM(i)] = {"Base": 8162, "Name": "Nael Geminus", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.706}
    a[NAEL0] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.706}
    for i in range(1, 12): a[OVI(i)] = {"Base": 8160, "Name": "Oviform", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.948}
    return a


# ---------------------------------------------------------------- Nael deus Darnus
#
# The static's strat:
#   - Nael is tanked on waymark 4 (south), facing in; the party stacks with the tanks just in front of her
#     (between her and the middle): in for Lunar Dynamo, the same spot for Thermionic Beam ("thermo stacks
#     behind the boss", the party's side of her), straight out the way of the middle for Iron Chariot.
#   - Chain Lightning: looking out from 4 to the edge, the lower of the two in the party list takes the
#     front-left, the other the front-right, both still inside the dynamo; the party stays behind her.
#   - (Not given, so the plain way: the Doomed stand still for the Wings of Salvation that pick them, the
#     second Fireball's target takes it alone out of the way of the middle, everyone spreads for Raven Dive,
#     the Cauterize baits take their dragons round the edge beside them and come back
#     to the middle as the cast starts, and Meteor Stream spreads round the middle.)
NAEL = "0.0:ND"
BAHA = "0.0:B"; BAHA_H = "0.0:BH"
def NGEM(i): return f"0.0:NG{i}"     # Nael Geminus, seen (Meteor Stream)
def TWH(i): return f"0.0:L{i}"       # Thunderwing's hidden helpers: Chain Lightning's explosions
DRAGONS = {"Firehorn": 8163, "Iceclaw": 8164, "Thunderwing": 8165, "Tail of darkness": 8166, "Fang of light": 8167}
def DRG(name): return "0.0:D" + name.split()[0]
NAEL_HOME = WM[4]
QUOTES = {6492: "O hallowed moon, shine you the iron path!", 6493: "O hallowed moon, take fire and scorch my foes!",
          6494: "Blazing path, lead me to iron rule!", 6495: "Take fire, O hallowed moon!",
          6496: "From on high I descend, the iron path to walk!", 6497: "From on high I descend, the hallowed moon to call!",
          6500: "Fleeting light! Amid a rain of stars, exalt you the red moon!", 6501: "Fleeting light! 'Neath the red moon, scorch you the earth!"}
# What each quote does, after it (seconds from the quote): Dynamo, Chariot, Beam, Dive (Raven Dive).
QUOTE_DOES = {6492: [(5.05, "dynamo"), (8.2, "chariot")], 6493: [(5.05, "dynamo"), (8.2, "beam")],
              6494: [(5.1, "beam"), (8.2, "chariot")], 6495: [(5.1, "beam"), (8.2, "dynamo")],
              6496: [(5.25, "dive"), (8.35, "chariot")], 6497: [(5.25, "dive"), (8.35, "dynamo")]}
# When Nael goes down (her targetable going off), from the recordings' kill times.
NAEL_KILLS = [143.6, 143.3, 143.6, 143.4, 143.3, 143.6, 147.9, 150.8, 143.4]


def fan(seats, home, way):
    """Spread in front of Nael for Raven Dive, which throws whoever stands by its target into the wall and picks anyone:
    five yalms or so between each, near enough to get under her or out of her next one."""
    spots = [(0.0, 4.5), (-70.0, 4.5), (70.0, 4.5), (-30.0, 9.0), (30.0, 9.0), (-60.0, 9.0), (60.0, 9.0), (0.0, 9.3)] if len(seats) == 8 else \
            [(-40.0, 5.0), (40.0, 5.0), (-17.0, 9.6), (17.0, 9.6), (-52.0, 9.6), (52.0, 9.6)]
    return {seat: at(home, (way + b) % 360.0, r) for seat, (b, r) in zip(seats, spots)}


class Nael(Pull):
    IN = at(NAEL_HOME, 0.0, 4.0)        # the party's stack, just in front of her
    OUT = at(NAEL_HOME, 0.0, 11.5)      # out of Iron Chariot, the way of the middle

    def busy(self, t):
        return {s for s, a, b in self.jobs if a - 0.3 <= t <= b + 0.3}

    def job(self, seat, a, b):
        self.jobs.append((seat, a, b))

    def holder_at(self, t):
        n = sum(1 for s in self.swaps if s <= t)
        return ["T2", "T1", "T2", "T1"][min(n, 3)]

    def nael_aoe(self, t, kind):
        if kind == "dynamo":
            self.E(t, "act", a=NAEL, id=9916, x=0.0, z=0.0, f=0.0, hits=[])
            self.windows.append((t - 4.0, t + 0.4, self.IN, True))
        elif kind == "chariot":
            self.E(t, "act", a=NAEL, id=9915, x=0.0, z=0.0, f=0.0, hits=[])
            self.windows.append((t - 4.0, t + 0.4, self.OUT, True))
        elif kind == "beam":
            target = self.r.choice(ALL)
            self.E(t, "act", a=NAEL, id=9917, x=0.0, z=0.0, f=0.0, on=target, hits=list(ALL))
            self.windows.append((t - 3.5, t + 0.3, self.IN, True))
        elif kind == "dive":
            # Raven Dive: she leaps on anyone, with nothing to say who, and whoever is beside them is thrown into the wall.
            holder = self.holder_at(t)
            self.windows.append((t - 4.0, t + 0.3, fan([holder, "D1", "D2", "H1", "H2", "D3", "D4", "T1" if holder == "T2" else "T2"], NAEL_HOME, 0.0), True))
            target = self.r.choice(ALL)
            self.E(t, "act", a=NAEL, id=9918, x=0.0, z=0.0, f=0.0, on=target, hits=[target])

    def quote(self, t, qid):
        self.E(t, "say", a=NAEL, sheet="NpcYell", id=qid, text=QUOTES[qid])
        for dt, kind in QUOTE_DOES.get(qid, []):
            self.nael_aoe(t + dt, kind)

    def lightning(self, t):
        """Chain Lightning on two: Thunderstruck, then each explodes where they stand five seconds on."""
        pair = self.sorted_seats(self.r.sample(ALL, 2))
        self.E(t, "act", a=DRG("Thunderwing"), id=9927, x=0.0, z=0.0, f=0.0, on=pair[0], hits=pair)
        for seat in pair:
            self.E(t + 1.05, "status", who=seat, id=466, d=5.0, par=0, n="Thunderstruck")
        boom = t + 6.1
        for i, (seat, way) in enumerate(zip(pair, (135.0, 225.0))):
            self.job(seat, t + 0.2, boom + 0.2)
            self.spot(t + 0.2, seat, at(NAEL_HOME, way, 4.5), boom + 0.2, by=boom - 1.0, hold=True)
            self.E(boom - 0.1, "put", a=TWH(i + 1), x=0.0, z=0.0, f=0.0, at=seat)
            self.E(boom, "act", a=TWH(i + 1), id=9928, x=0.0, z=0.0, f=0.0, on=seat, hits=[])

    def fireball(self, tt, solo):
        target = self.r.choice(ALL)
        ta = tt + 5.08
        self.E(tt, "tether", a=DRG("Firehorn"), b=target, id=5, d=5.08)
        if solo:
            # Taken alone, out of the way of the middle.
            self.job(target, tt, ta + 0.3)
            self.spot(tt, target, self.OUT, ta + 0.3, by=ta - 0.8, hold=True)
            self.E(ta, "act", a=DRG("Firehorn"), id=9925, x=0.0, z=0.0, f=0.0, on=target, hits=[target], gives=[[target, 464, 60.0, 0]])
        else:
            self.windows.append((ta - 3.0, ta + 0.3, self.IN, True))
            self.E(ta, "act", a=DRG("Firehorn"), id=9925, x=0.0, z=0.0, f=0.0, on=target, hits=list(ALL))
            order = list(ALL); self.r.shuffle(order)
            for i, seat in enumerate(order):
                self.E(ta + (0.02 if i < 4 else 1.6), "status", who=seat, id=464, d=60.0, par=0, n="Firescorched")

    def deathstorm(self, t, n, wings):
        doomed = self.r.sample(ALL, n)
        self.E(t, "act", a=DRG("Tail"), id=9929, x=0.0, z=0.0, f=0.0, on=doomed[0], hits=doomed)
        for i, seat in enumerate(doomed):
            self.E(t + 1.04, "status", who=seat, id=210, d=[6.0, 10.0, 16.0][i], par=0, n="Doom")
        fang = DRG("Fang")
        for i, seat in enumerate(doomed):
            tc = wings[i]
            key = f"0.0:S{int(t)}_{i}"
            # Wings of Salvation picks the doomed where they stand; they wait for its light to come down on them.
            self.E(tc - 0.3, "mark", a=key, who=seat)
            self.E(tc - 0.3, "put", a=fang, x=0.0, z=0.0, f=0.0, at=f"mark:{key}")
            self.E(tc, "cast", a=fang, id=9930, s=2.7, f=0.0)
            self.E(tc + 2.75, "put", a=fang, x=self.home["Fang of light"][0], z=self.home["Fang of light"][1], f=self.home_f["Fang of light"])
            self.E(tc + 3.0, "act", a=fang, id=9930, x=0.0, z=0.0, f=0.0, hits=[])
            self.E(tc + 3.95, "obj", a=key, id=2003412, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.job(seat, tc - 0.3, tc + 5.1)
            self.E(tc - 0.25, "spot", who=seat, x=0.0, z=0.0, d=5.3, at=f"mark:{key}", rel=1)
            self.E(tc + 5.0, "unstatus", who=seat, id=210)
            self.E(tc + 5.0, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(tc + 5.6, "unobj", a=key)

    def iceballs(self, t0, n, gap):
        for k in range(n):
            seat = self.ice[self.icei % 8]
            self.E(t0 + gap * k, "act", a=DRG("Iceclaw"), id=9926, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat], gives=[[seat, 465, 60.0, 0]])
            self.icei += 1

    def claws(self, t0):
        for k in range(5):
            t = t0 + 0.8 * k
            self.E(t, "act", a=NAEL, id=9909, x=0.0, z=0.0, f=0.0, on=self.holder_at(t), hits=[self.holder_at(t)])
        self.busy_boss.append((t0 - 0.5, t0 + 4.0))

    def cauterize(self, waves, icons, ring):
        """Three waves of dives (two dragons, one, two), each aimed at the player Nael marked for it. The
        marked take theirs out to the edge, where the dragons' lines run along it clear of the party in the
        middle and of the next marked player waiting at their own spot, and come back in as the cast starts."""
        def line_hits(home, bait, p, margin=11.0):
            dx, dz = bait[0] - home[0], bait[1] - home[1]
            n = math.hypot(dx, dz) or 1.0
            ux, uz = dx / n, dz / n
            along_ = (p[0] - home[0]) * ux + (p[1] - home[1]) * uz
            if along_ < -1.0 or along_ > 49.0: return False
            return abs((p[0] - home[0]) * uz - (p[1] - home[1]) * ux) < margin
        def middle_clear(group, bait):
            for name in group:
                h = self.home[name]
                for k in range(16):
                    if line_hits(h, bait, at((0.0, 0.0), 22.5 * k, 8.5), 10.3): return False
                if line_hits(h, bait, (0.0, 0.0)): return False
            return True
        baits = []
        for i, (tc, group) in enumerate(waves):
            near = [self.bearing[name] for name in group]
            options = []
            for k in range(72 * 3):
                bb = 5.0 * (k % 72)
                spot = at((0.0, 0.0), bb, (21.5, 19.5, 17.5)[k // 72])
                if not middle_clear(group, spot): continue
                # The one marked before stands at theirs while these go off? (No: they've gone.) The one
                # marked next is out at theirs as these go off, so theirs must be clear of these lines.
                gapd = min(abs((bb - x + 180.0) % 360.0 - 180.0) for x in near)
                options.append((gapd, bb, spot))
            options.sort()
            baits.append(options)
        # Pick, wave by wave, the nearest spot to the dragons whose lines miss the next bait, if one can.
        chosen = [None, None, None]
        def ok(i, spot_i, spot_next):
            tc, group = waves[i]
            return all(not line_hits(self.home[n], spot_i, spot_next, 12.5) for n in group)
        for o2 in baits[2] or [(0, 0.0, (0.0, -21.5))]:
            for o1 in baits[1] or [(0, 0.0, (0.0, -21.5))]:
                if not ok(1, o1[2], o2[2]): continue
                for o0 in baits[0] or [(0, 0.0, (0.0, -21.5))]:
                    if not ok(0, o0[2], o1[2]): continue
                    chosen = [o0[2], o1[2], o2[2]]
                    break
                if chosen[0]: break
            if chosen[0]: break
        if not chosen[0]:
            chosen = [(o[0][2] if o else (0.0, -21.5)) for o in baits]
        leave = [118.0, 121.9, 127.8]
        for (tc, group), seat, go, bait in zip(waves, icons, leave, chosen):
            # Out early (the first two take Hypernova out there too), back to the middle as the cast starts.
            self.job(seat, go, tc + 2.0)
            # The Hypernovas on the way fall beside where they bait from, a puddle's width off each time.
            bb, br = bearing_of(bait), math.hypot(*bait)
            stops = {0: [(124.0 - 1.25, 22.0)], 1: [(126.0, 44.0), (127.6, 22.0)]}.get(waves.index((tc, group)), [])
            for until, step in stops:
                self.spot(go, seat, at((0.0, 0.0), bb + step, br), until, hold=True); go = until
            self.spot(go, seat, bait, tc + 0.4, pin=True)
            if tc < 127.0: self.spot(tc + 0.4, seat, self.IN, 127.7, hold=True)
            self.spot(max(tc + 0.4, 127.7), seat, ring[seat], 139.0, hold=True)
            for name in group:
                d = DRG(name)
                h = self.home[name]
                face = (math.degrees(math.atan2(bait[0] - h[0], -(bait[1] - h[1])))) % 360.0
                aid = 9931 + ["Firehorn", "Iceclaw", "Thunderwing", "Tail of darkness", "Fang of light"].index(name)
                self.E(tc - 0.3, "put", a=d, x=h[0], z=h[1], f=round(face, 1))
                self.E(tc, "cast", a=d, id=aid, s=3.7, f=round(face, 1), on=seat, v=True)
                self.E(tc + 4.0, "act", a=d, id=aid, x=0.0, z=0.0, f=round(face, 1), hits=[])

    def play(self):
        r = self.r
        self.jobs = []
        self.windows = []          # (from, to, where, hold): where the party is for Nael's own attacks
        self.busy_boss = []
        self.swaps = [12.2 + r.choice([0.0, 0.0, 0.0, 2.9]), 112.6]
        self.E(0.0, "weather", id=21, d=0.0)
        self.arena()
        self.E(0.0, "spawn", a=NAEL, x=NAEL_HOME[0], z=NAEL_HOME[1], f=0.0, tg=True, hid=False)
        self.E(0.05, "walk", a=NAEL, x=NAEL_HOME[0], z=NAEL_HOME[1], f=0.0, s=8.0)
        self.E(0.0, "spawn", a=TWH(1), x=0.0, z=-15.0, f=180.0, tg=False, hid=True)
        self.E(0.0, "spawn", a=TWH(2), x=0.0, z=-15.0, f=180.0, tg=False, hid=True)
        self.E(0.0, "spawn", a=BAHA_H, x=0.0, z=-15.0, f=180.0, tg=False, hid=True)
        self.E(0.0, "hold", v=True, f=0.0)
        self.E(0.55, "octl", a=ARENA_OBJ(7081610), c=409, p=[1, 2147811900, 0, 0])
        # The five dragons come in on five of the eight compass points round the edge, facing in.
        slots = r.sample(range(8), 5)
        names = list(DRAGONS); r.shuffle(names)
        self.home, self.home_f, self.bearing = {}, {}, {}
        for name, slot in zip(names, slots):
            b = 45.0 * slot
            p = at((0.0, 0.0), b, 24.0)
            self.home[name], self.home_f[name], self.bearing[name] = p, (b + 180.0) % 360.0, b
        # Nael's opening combo, then Bahamut's Favor and the dragons.
        self.claws(0.25)
        self.E(6.16, "cast", a=NAEL, id=9922, s=2.7, f=0.0)
        self.busy_boss.append((6.0, 9.5))
        for name in names:
            h = self.home[name]
            self.E(6.37, "spawn", a=DRG(name), x=h[0], z=h[1], f=self.home_f[name], tg=False, hid=True, model=0, anim=[0, 0])
            self.E(7.08, "ctl", a=DRG(name), c=36, p=[1, 142, 0, 0])
            self.E(7.08, "tg", a=DRG(name), v=False)
        self.E(9.16, "act", a=NAEL, id=9922, x=0.0, z=0.0, f=0.0, on=NAEL, hits=[])
        self.E(9.96, "status", who=NAEL, id=290, d=0.0, par=0, n="Damage Up")
        # Iceclaw's Iceballs go round the party in one order all phase.
        self.ice = list(ALL); r.shuffle(self.ice); self.icei = 0
        for t0, n, gap in ((19.16, 4, 2.06), (34.47, 4, 2.06), (60.79, 4, 2.05), (82.11, 4, 2.05), (96.39, 8, 1.12)):
            self.iceballs(t0, n, gap)
        # Quotes: what Nael says picks what she does.
        self.quote(17.3, r.choice([6492, 6493, 6493]))
        self.quote(45.62, r.choice([6494, 6495]))
        self.quote(78.97, r.choice([6496, 6497]))
        q4 = r.choice([6500, 6501])
        # Chain Lightning, four times.
        for t in (16.18, 41.31, 60.46, 87.56):
            self.lightning(t)
        # Fireballs: the party takes the first, third and fourth together, the second its target alone.
        self.fireball(23.12, False)
        self.fireball(38.3, True)
        self.fireball(64.42, False)
        self.fireball(85.6, False)
        # Deathstorm and the Wings of Salvation that cleanse it.
        self.deathstorm(26.18, 2, [26.18, 30.37])
        self.deathstorm(55.33, 3, [54.52, 58.71, 62.84])
        self.deathstorm(91.46, 3, [91.03, 95.21, 99.32])
        self.claws(36.64)
        self.claws(72.97)
        # Ravensbeak on the tank, and the swap.
        self.E(108.43, "cast", a=NAEL, id=9910, s=3.7, f=0.0, on="T1")
        self.busy_boss.append((108.3, 112.8))
        self.E(112.41, "act", a=NAEL, id=9910, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"], gives=[["T1", 1435, 45.0, 0]])
        # The last quote: Hypernova on the first two marked, the dragons' dives on all three marked, then
        # Meteor Stream with Dalamud Dive, or Dalamud Dive and a last Thermionic Beam.
        self.E(117.63, "say", a=NAEL, sheet="NpcYell", id=q4, text=QUOTES[q4])
        icons = r.sample(ALL, 3)
        for t, seat in zip((117.63, 121.63, 125.6), icons):
            self.E(t, "icon", who=seat, id=20)
        for i, t in enumerate((122.72, 124.28, 125.94, 127.54)):
            seat = icons[i // 2]
            key = f"0.0:H{i}"
            self.E(t, "mark", a=key, who="far", b=NAEL, v=True)
            self.E(t, "act", a=NAEL, id=9919, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat], pick="farthest")
            self.E(t + 1.5, "obj", a=key, id=2003393, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(t + 13.15, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(t + 13.6, "unobj", a=key)
        # Everyone round the middle (out of the dives' lines), the tank holding Nael on the south of it.
        ring = {}
        for kk, seat in enumerate(["T1", "H1", "D1", "D3", "T2", "H2", "D2", "D4"]):
            ring[seat] = at((0.0, 0.0), (180.0 + 45.0 * kk) % 360.0, 8.0 if kk else 9.0)
        holder = self.holder_at(130.0)
        if holder != "T1":
            ring["T1"], ring["T2"] = ring["T2"], ring["T1"]
        # The dives go in two, one, two round the circle; the pairs are dragons no more than a quarter turn apart.
        ring_order = sorted(self.home, key=lambda n: self.bearing[n])
        starts = []
        for k in range(5):
            o = ring_order[k:] + ring_order[:k]
            gaps = [(self.bearing[o[1]] - self.bearing[o[0]]) % 360.0, (self.bearing[o[4]] - self.bearing[o[3]]) % 360.0]
            if max(gaps) <= 90.0: starts.append(o)
        order = r.choice(starts) if starts else ring_order
        self.cauterize([(124.96, order[:2]), (128.98, order[2:3]), (132.95, order[3:])], icons, ring)
        for name in order[:2]: self.E(132.35, "gone", a=DRG(name))
        self.E(136.38, "gone", a=DRG(order[2]))
        for name in order[3:]: self.E(138.2, "gone", a=DRG(name))
        self.E(129.18, "ctl", a=NAEL, c=407, p=[7737, 0, 0, 0])
        for seat in ALL:
            if seat in icons: continue
            # In by Nael until the last Hypernova is down (they go on whoever is furthest from her: the ones out at the edge).
            near = ring[seat] if seat == holder else self.IN
            self.E(118.0, "spot", who=seat, x=near[0], z=near[1], d=9.7, s=6.0)
            self.E(127.7, "spot", who=seat, x=ring[seat][0], z=ring[seat][1], d=11.3, s=3.3)
        if q4 == 6500:
            # (those with a dragon are still on their way back in)
            gem = ([s for s in r.sample(NONTANK, 6) if s not in icons] + icons)[:4]
            for i, seat in enumerate(gem):
                # Nael's copies, come down on four of the party.
                self.E(131.2, "spawn", a=NGEM(i + 1), x=0.0, z=-15.0, f=180.0, tg=False, hid=False)
                self.E(132.0, "put", a=NGEM(i + 1), x=0.0, z=0.0, f=0.0, at=seat)
                self.E(134.6, "gone", a=NGEM(i + 1))
                self.E(132.25, "act", a=NGEM(i + 1), id=9920, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat])
            self.E(134.9, "walk", a=NAEL, x=ring[holder][0], z=ring[holder][1], f=0.0, s=40.0)
            self.E(135.3, "act", a=NAEL, id=9921, x=0.0, z=0.0, f=0.0, on=holder, hits=[holder])
        else:
            self.E(131.9, "walk", a=NAEL, x=ring[holder][0], z=ring[holder][1], f=0.0, s=40.0)
            self.E(132.29, "act", a=NAEL, id=9921, x=0.0, z=0.0, f=0.0, on=holder, hits=[holder])
            target = r.choice(ALL)
            stack = (0.0, 3.0)
            for seat in ALL:
                if seat in self.busy(134.5): continue
                self.spot(132.6, seat, stack, 134.9, by=134.2, hold=True)
            self.E(134.55, "act", a=NAEL, id=9917, x=0.0, z=0.0, f=0.0, on=target, hits=list(ALL))
        # Back in on her for the combo; then, as she goes down, Bahamut Prime's arrival.
        self.claws(139.51)
        kill = r.choice(NAEL_KILLS)
        self.E(kill, "tg", a=NAEL, v=False)
        self.E(kill + 0.1, "ctl", a=NAEL, c=407, p=[7737, 0, 0, 0])
        self.E(kill + 1.2, "weather", id=30, d=1.0)
        self.E(kill + 2.0, "spawn", a=BAHA, x=0.0, z=-15.0, f=180.0, tg=False, hid=False, df=POPS)
        self.E(kill + 4.38, "ctl", a=BAHA, c=36, p=[0, 0, 0, 0])
        self.E(kill + 4.4, "ctl", a=BAHA, c=407, p=[4561, 0, 0, 0])
        self.E(kill + 4.5, "obj", a="0.0:E", id=2009061, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767)
        self.E(kill + 5.35, "act", a=BAHA_H, id=9937, x=0.0, z=0.0, f=180.0, on=r.choice(ALL), hits=list(ALL))
        for dt in (8.3, 9.45, 10.55):
            self.E(kill + dt, "act", a=BAHA_H, id=9938, x=0.0, z=0.0, f=180.0, on=r.choice(ALL), hits=list(ALL))
        self.E(kill + 13.4, "act", a=BAHA_H, id=9939, x=0.0, z=0.0, f=180.0, on=r.choice(ALL), hits=list(ALL))
        self.E(kill + 14.35, "octl", a="0.0:E", c=106, p=[7, 0, 0, 0])
        # Nael's autos on whoever holds her, between her own casts.
        t = 3.05
        while t < kill - 0.5:
            if not any(a <= t <= b for a, b in self.busy_boss):
                self.E(t, "act", a=NAEL, id=9908, x=0.0, z=0.0, f=0.0, on=self.holder_at(t), hits=[self.holder_at(t)])
            t += 3.05
        # Where the party is the rest of the time: stacked in front of her; for her own attacks, as above.
        self.windows.sort()
        last = 0.5
        spans = []
        for a, b, where, hold in self.windows:
            a = max(a, last)            # one of Nael's attacks right after another: go once the first is done
            if a > last + 0.3: spans.append((last, a, self.IN, False))
            spans.append((a, b, where, hold))
            last = max(last, b)
        spans.append((last, 117.5, self.IN, False))
        for a, b, where, hold in spans:
            if a >= 117.5: continue
            b = min(b, 117.9)
            for seat in ALL:
                # The parts of the span the seat isn't busy with something of its own.
                cuts = sorted((ja, jb) for s2, ja, jb in self.jobs if s2 == seat and ja < b and a < jb)
                free, start = [], a
                for ja, jb in cuts:
                    if ja > start: free.append((start, ja))
                    start = max(start, jb)
                if start < b: free.append((start, b))
                for fa, fb in free:
                    if fb - fa < 0.3: continue
                    if isinstance(where, dict): self.spot(fa, seat, where[seat], fb, by=fb - 1.0, hold=True)
                    else: self.spot(fa, seat, where, fb, by=(fb - 0.5) if hold and fb == b else None, hold=hold)
        self.length = round(kill + 16.3, 2)
        self.ev.sort(key=lambda e: e["t"])


def actors_nael():
    a = {NAEL: {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0, "HpMillions": 2.9}}
    for name, base in DRAGONS.items():
        a[DRG(name)] = {"Base": base, "Name": name, "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.948}
    for i in (1, 2): a[TWH(i)] = {"Base": 6358, "Name": "Thunderwing", "Hidden": True, "First": 0.0, "Radius": 0.0}
    a[BAHA] = {"Base": 8168, "Name": "Bahamut Prime", "Hidden": False, "First": 0.0}
    a[BAHA_H] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    for i in range(1, 5): a[NGEM(i)] = {"Base": 8162, "Name": "Nael Geminus", "Hidden": False, "First": 0.0, "Radius": 0.0}
    return a


# ---------------------------------------------------------------- Bahamut Prime
#
# Bahamut is tanked in the middle facing north; the party stands behind him (south) for Flare Breath.
BP = "0.0:BP"
def BPH(i): return f"0.0:BH{i}"     # Bahamut Prime's hidden helpers
BOSS_SPOT = (0.0, 0.0)
MT_SPOT = (0.0, -3.0)
BEHIND = (0.0, 4.0)


class Baha(Pull):
    """The short stretch of Bahamut Prime alone before Quickmarch."""
    def play(self):
        self.E(0.0, "weather", id=30, d=0.0)
        self.arena()
        self.E(0.0, "spawn", a=BP, x=0.0, z=0.0, f=0.0, tg=True, hid=False)
        self.E(0.05, "walk", a=BP, x=0.0, z=0.0, f=0.0, s=6.0)
        self.E(0.0, "hold", v=True, f=0.0)
        for seat in ALL:
            self.spot(0.0, seat, MT_SPOT if seat == "T1" else BEHIND, 17.5, hold=True)
        for t in (0.0, 3.04, 6.1, 9.2, 16.19):
            self.E(t, "act", a=BP, id=9936, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.E(6.26, "act", a=BP, id=9940, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.E(10.29, "cast", a=BP, id=9941, s=3.7, f=0.0, on="T1")
        self.E(14.27, "act", a=BP, id=9941, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.length = 17.45
        self.ev.sort(key=lambda e: e["t"])


def actors_bp():
    return {BP: {"Base": 8168, "Name": "Bahamut Prime", "Hidden": False, "First": 0.0, "HpMillions": 4.6}}


# ---------------------------------------------------------------- Quickmarch Trio
#
# The static's strat, facing the way the trio come in from ("north"):
#   - Earth Shaker goes on both healers and one damage dealer: the healers take theirs east and west, the
#     damage dealer north; the Megaflare stack is south.
#   - (Not given, so the plain way: for the dives the supports take the west edge and the damage dealers
#     the east, clear of the three lanes; the four Megaflares spread round the south half and the healers'
#     spots; the tanks stand close in by Bahamut on the south side for Tempest Wing's tethers, in the gap
#     the shakers' cones leave.)
QM_NAEL = "0.0:QN"; QM_TWIN = "0.0:QT"


class Quickmarch(Pull):
    def rel(self, b, r):
        return at((0.0, 0.0), (self.B + b) % 360.0, r)

    def play(self):
        r = self.r
        self.E(0.0, "weather", id=30, d=0.0)
        self.arena()
        # Where the trio come in from: one of the eight compass points.
        self.B = 45.0 * r.randrange(8)
        face = (self.B + 180.0) % 360.0
        self.E(0.0, "spawn", a=BP, x=0.0, z=0.0, f=0.0, tg=True, hid=False)
        self.E(0.0, "cast", a=BP, id=9954, s=3.7, f=0.0)
        self.E(0.0, "spawn", a=QM_TWIN, x=8.0, z=5.0, f=270.0, tg=False, hid=False)
        self.E(0.0, "spawn", a=QM_NAEL, x=2.3, z=2.8, f=130.0, tg=False, hid=False)
        for i in range(1, 9):
            self.E(0.0, "spawn", a=BPH(i), x=0.0, z=-15.0, f=180.0, tg=False, hid=True)
        self.E(0.05, "ctl", a=QM_NAEL, c=407, p=[7747, 0, 0, 0])
        self.E(0.05, "ctl", a=QM_TWIN, c=407, p=[7748, 0, 0, 0])
        self.E(4.0, "act", a=BP, id=9954, x=0.0, z=0.0, f=0.0, on=BP, hits=[])
        self.E(6.07, "tg", a=BP, v=False)
        for a, p in ((BP, 7737), (QM_NAEL, 7737), (QM_TWIN, 7738)):
            self.E(6.14, "ctl", a=a, c=407, p=[p, 0, 0, 0])
        # The three dive across from one edge: Bahamut down the middle, Twintania and Nael ten yalms either side.
        bpos = at((0.0, 0.0), self.B, 22.0)
        tpos = at(bpos, (face + 90.0) % 360.0, 10.0)
        npos = at(bpos, (face - 90.0) % 360.0, 10.0)
        for a, p, c in ((BP, bpos, 7747), (QM_NAEL, npos, 7747), (QM_TWIN, tpos, 7748)):
            self.E(7.24, "walk" if a == BP else "put", a=a, x=p[0], z=p[1], f=face, s=80.0 if a == BP else None)
            self.E(7.25, "ctl", a=a, c=407, p=[c, 0, 0, 0])
        for a, aid in ((BP, 9953), (QM_NAEL, 9923), (QM_TWIN, 9906)):
            self.E(8.38, "cast", a=a, id=aid, s=3.7, f=face)
            self.E(12.36, "act", a=a, id=aid, x=0.0, z=0.0, f=face, hits=[])
        # Out of the lanes: supports on the west edge, the damage dealers on the east.
        dive_spot = {"T1": 250.0, "T2": 270.0, "H1": 290.0, "H2": 60.0, "D1": 75.0, "D2": 90.0, "D3": 105.0, "D4": 120.0}
        for seat, b in dive_spot.items():
            self.spot(5.0, seat, self.rel(b, 19.0), 13.55, by=10.5, hold=True)
        # Twisting Dive leaves twisters under four.
        for i, seat in enumerate(r.sample(ALL, 4)):
            key = f"0.0:QW{i}"
            self.E(13.5, "mark", a=key, who=seat)
            self.E(13.72, "obj", a=key, id=2001168, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=4, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(19.46, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(19.9, "unobj", a=key)
        # The game's picks: Megaflare on both healers and two damage dealers; three damage dealers marked for
        # the stack; Earth Shaker on both healers and the fourth damage dealer.
        stackers = r.sample(DPS, 3)
        shaker_d = [d for d in DPS if d not in stackers][0]
        spread = ["H1", "H2"] + r.sample(DPS, 2)
        # Spread for the Megaflares round the south half (the healers already on their east and west spots).
        # (all well in from the edge, where the twisters are)
        pre = {"H1": self.rel(270.0, 13.0), "H2": self.rel(90.0, 13.0),
               "D1": self.rel(52.0, 11.0), "D2": self.rel(120.0, 13.0), "D3": self.rel(146.0, 14.0), "D4": self.rel(172.0, 14.5),
               "T1": self.rel(200.0, 2.5), "T2": self.rel(220.0, 2.5)}
        for seat in ALL:
            self.spot(13.55, seat, pre[seat], 16.6 if seat in NONTANK else 26.0, hold=True)
        # Megaflare's puddles are placed under the four as they stand, the hits on them a second later.
        for i, seat in enumerate(spread):
            self.E(15.12, "put", a=BPH(5 + i), x=0.0, z=0.0, f=0.0, at=seat)
            self.E(15.42, "cast", a=BPH(5 + i), id=9949, s=2.7, f=0.0)
            self.E(16.48, "act", a=BPH(1 + i), id=9948, x=0.0, z=0.0, f=180.0, on=seat, hits=[seat])
            self.E(18.41, "act", a=BPH(5 + i), id=9949, x=0.0, z=0.0, f=0.0, hits=[])
        for seat in stackers:
            self.E(15.32, "icon", who=seat, id=39)
        self.E(16.48, "walk", a=BP, x=0.0, z=0.0, f=face, s=80.0)
        self.E(16.59, "ctl", a=BP, c=407, p=[7747, 0, 0, 0])
        self.E(17.68, "tg", a=BP, v=True)
        for seat in ("H1", "H2", shaker_d):
            self.E(17.68, "icon", who=seat, id=40)
        # Off the puddles to the shaker spots and the stack: the nearest floor clear of all four, on the way there.
        pools = [pre[q] for q in spread]
        if "D4" in spread: pools.append(tuple(0.45 * u + 0.55 * v for u, v in zip(pre["D4"], pre["D3"])))      # (furthest to go: not there yet)
        def clear(p, want):
            best = min(((x, z) for x in range(-17, 18) for z in range(-17, 18) if math.hypot(x, z) <= 17.5 and all(d2((x, z), q) > 6.9 for q in pools)), key=lambda c: d2(p, c) + 0.4 * d2(c, want) - 8.0 * min(8.8, min(d2(c, q) for q in pools)))
            return best      # (well clear: some were still on their way as the puddles came)
        for seat in NONTANK:
            want = self.rel(270.0, 8.5) if seat == "H1" else self.rel(90.0, 8.5) if seat == "H2" else self.rel(0.0, 13.0) if seat == shaker_d else self.rel(165.0, 10.0)
            self.spot(16.6, seat, clear(pre[seat], want), 18.5, hold=True)
        shake_at = {"H1": self.rel(270.0, 8.5), "H2": self.rel(90.0, 8.5), shaker_d: self.rel(0.0, 13.0)}
        for seat, p in shake_at.items():
            self.spot(18.5, seat, p, 23.2, hold=True)
        stack = self.rel(165.0, 10.0)
        for seat in stackers:
            self.spot(18.5, seat, stack, 23.2, hold=True)
        # Megaflare's stack, on one of the three.
        self.E(20.33, "put", a=BPH(8), x=0.0, z=0.0, f=180.0, at=stackers[0])
        self.E(20.43, "act", a=BPH(8), id=9950, x=0.0, z=0.0, f=180.0, on=stackers[0], hits=list(stackers))
        # Tempest Wing's tethers: on the two nearest Bahamut, the tanks.
        self.E(18.69, "tether", a="T1", b=BP, id=4, d=1.74)
        self.E(18.69, "tether", a="T2", b=BP, id=4, d=1.25)
        self.E(20.43, "tether", a="T1", b=BP, id=4, d=4.39)
        self.E(21.04, "tether", a="T2", b=BP, id=4, d=3.78)
        # Earth Shaker: a cone from Bahamut at each of the three.
        self.E(22.84, "act", a=BP, id=9945, x=0.0, z=0.0, f=180.0, on=BP, hits=[])
        for i, seat in enumerate(("H1", "H2", shaker_d)):
            key = f"0.0:QS{i}"
            p = shake_at[seat]
            f = bearing_of(p)
            self.E(22.74, "put", a=BPH(2 + i), x=0.0, z=0.0, f=round(f, 1))
            self.E(22.84, "mark", a=key, who=seat)
            self.E(22.84, "act", a=BPH(2 + i), id=9946, x=0.0, z=0.0, f=round(f, 1), on=seat, hits=[seat], gives=[[seat, 1053, 11.96, 0]])
            self.E(24.15, "obj", a=key, id=2004579, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(32.92, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(33.4, "unobj", a=key)
        self.E(24.82, "act", a=BP, id=9943, x=0.0, z=0.0, f=180.0, on="T1", hits=["T1", "T2"])
        # A burst round each of the two, which throws anyone else in it into the wall: the tanks stand apart until it is done.
        for i, t, seat in ((4, 26.01, "T1"), (3, 26.13, "T2")):
            self.E(t - 0.1, "put", a=BPH(i), x=0.0, z=0.0, f=0.0, at=seat)
            self.E(t, "act", a=BPH(i), id=9944, x=0.0, z=0.0, f=0.0, on=seat, hits=[])
        # Back on Bahamut: tanked facing north, the party behind.
        self.E(25.0, "walk", a=BP, x=0.0, z=0.0, f=0.0, s=6.0)
        self.E(25.0, "hold", v=True, f=0.0)
        for seat in ALL:
            if seat in TANKS2: self.spot(23.2, seat, (0.0, -5.0) if seat == "T1" else (-9.0, -5.0), 26.4, hold=True)
            self.spot(26.4 if seat in TANKS2 else 23.2, seat, MT_SPOT if seat == "T1" else BEHIND, 41.2, hold=True)
        for t in (26.9, 29.89, 32.92, 40.0):
            self.E(t, "act", a=BP, id=9936, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.E(28.92, "act", a=BP, id=9940, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.E(33.08, "cast", a=BP, id=9941, s=3.7, f=0.0, on="T1")
        self.E(37.06, "act", a=BP, id=9941, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.length = 41.2
        self.ev.sort(key=lambda e: e["t"])


def actors_qm():
    a = actors_bp()
    a[QM_NAEL] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0}
    a[QM_TWIN] = {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0}
    for i in range(1, 9): a[BPH(i)] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


# ---------------------------------------------------------------- Blackfire Trio
#
# The static's strat (facing Nael at the wall):
#   - Everyone stands dead in the middle for the first two Liquid Hells, then runs together to Nael's wall, there as the
#     fifth lands (taking Thermionic Beam together on the way), and splits along the wall the moment it has.
#   - At the wall the supports go left and the damage dealers right, each to the two towers on their
#     side. The four marked for the Megaflare stack run back to where they started, near the middle; of
#     the two left to soak a side's towers, the higher in the party list (D1-D4 on the right, T1 T2 H1 H2
#     on the left) takes the tower nearer the stack.
BF_NAEL = "0.0:FN"; BF_TWIN = "0.0:FT"


class Blackfire(Pull):
    def play(self):
        r = self.r
        self.E(0.0, "weather", id=30, d=0.0)
        self.arena()
        a = 45.0 * r.randrange(8)             # where Nael comes in
        start = at((0.0, 0.0), a + 180.0, 1.0)
        wall = at((0.0, 0.0), a, 19.5)
        self.E(0.0, "spawn", a=BP, x=0.0, z=0.0, f=0.0, tg=True, hid=False)
        self.E(0.0, "cast", a=BP, id=9955, s=3.7, f=0.0)
        self.E(0.0, "spawn", a=BF_TWIN, x=0.0, z=-15.0, f=180.0, tg=False, hid=False)
        self.E(0.0, "spawn", a=BF_NAEL, x=0.0, z=-15.0, f=180.0, tg=False, hid=False)
        for i in range(1, 6):
            self.E(0.0, "spawn", a=BPH(i), x=0.0, z=-15.0, f=180.0, tg=False, hid=True)
        self.E(0.05, "ctl", a=BF_NAEL, c=407, p=[7747, 0, 0, 0])
        self.E(0.05, "ctl", a=BF_TWIN, c=407, p=[7748, 0, 0, 0])
        self.E(3.98, "act", a=BP, id=9955, x=0.0, z=0.0, f=0.0, on=BP, hits=[])
        self.E(6.04, "tg", a=BP, v=False)
        for who, p in ((BP, 7737), (BF_NAEL, 7737), (BF_TWIN, 7738)):
            self.E(6.13, "ctl", a=who, c=407, p=[p, 0, 0, 0])
        # Nael at the edge one way, Twintania a quarter turn round, Bahamut across (diving through the middle).
        spots = {BF_NAEL: a, BF_TWIN: a + 90.0, BP: a + 225.0}
        for who, b in spots.items():
            p = at((0.0, 0.0), b, 24.0)
            self.E(7.16, "walk" if who == BP else "put", a=who, x=p[0], z=p[1], f=round((b + 180.0) % 360.0, 1), s=80.0 if who == BP else None)
        for who, p in ((BP, 7747), (BF_NAEL, 7747), (BF_TWIN, 7748)):
            self.E(7.26, "ctl", a=who, c=407, p=[p, 0, 0, 0])
        for seat in ALL:
            self.spot(0.0, seat, start, 9.55, hold=True)
        # Liquid Hell on one: everyone runs with them to Nael's wall, the drops landing behind.
        target = r.choice(NONTANK)
        self.E(8.32, "icon", who=target, id=41)
        for seat in ALL:
            self.spot(9.55, seat, wall, 13.08, hold=True)
        for k in range(5):
            t = 8.42 + 1.153 * k
            key = f"0.0:FL{k}"
            self.E(t, "mark", a=key, who=target)
            self.E(t, "act", a=BF_TWIN, id=9901, x=0.0, z=0.0, f=0.0, on=target, hits=list(ALL))
            self.E(t + 1.18, "obj", a=key, id=2001150, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(t + 13.07, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(t + 13.5, "unobj", a=key)
        bface = (a + 45.0) % 360.0
        self.E(8.42, "cast", a=BP, id=9953, s=3.7, f=bface)
        self.E(11.43, "act", a=BF_NAEL, id=9917, x=0.0, z=0.0, f=0.0, on=r.choice(ALL), hits=list(ALL))
        self.E(12.37, "act", a=BP, id=9953, x=0.0, z=0.0, f=bface, hits=[])
        self.E(14.25, "ctl", a=BF_TWIN, c=407, p=[7738, 0, 0, 0])
        # The Megaflare stack on a tank, a healer and two damage dealers (every recorded pull with all eight up); the other four take the towers.
        stackers = [r.choice(["T1", "T2"]), r.choice(["H1", "H2"])] + r.sample(DPS, 2)
        towers = {"front-left": at((0.0, 0.0), a - 45.0, 14.0), "back-left": at((0.0, 0.0), a - 135.0, 14.0),
                  "front-right": at((0.0, 0.0), a + 45.0, 14.0), "back-right": at((0.0, 0.0), a + 135.0, 14.0)}
        sup_soak = [s for s in SUP if s not in stackers]
        dps_soak = [s for s in DPS if s not in stackers]
        soak = {sup_soak[0]: towers["back-left"], sup_soak[1]: towers["front-left"],
                dps_soak[0]: towers["back-right"], dps_soak[1]: towers["front-right"]}
        for i, (seat, p) in enumerate(soak.items()):
            self.E(14.3, "put", a=BPH(1 + i), x=p[0], z=p[1], f=0.0)
            self.E(14.46, "cast", a=BPH(1 + i), id=9951, s=7.7, f=0.0)
            self.E(22.35, "act", a=BPH(1 + i), id=9951, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat])
            # Beside the tower, on the side away from the other one, until the second Hypernova has landed: one on them
            # there leaves the tower clear.
            tb = bearing_of(p); left = seat in SUP; near_front = abs((tb - a + 180.0) % 360.0 - 180.0) < 90.0
            wait = at((0.0, 0.0), tb + (28.0 if near_front != left else -28.0), 17.5)
            sg = -1.0 if left else 1.0
            self.spot(13.08, seat, at((0.0, 0.0), a + sg * 26.0, 19.0), 14.3, hold=True)
            self.spot(14.3, seat, wait, 20.7, by=17.5, hold=True)
            self.spot(20.7, seat, p, 22.5, by=22.1, pin=True)
        for seat in stackers:
            self.E(15.28, "icon", who=seat, id=39)
            sg = -1.0 if seat in SUP else 1.0
            self.spot(13.08, seat, at((0.0, 0.0), a + sg * 26.0, 19.0), 14.3, hold=True)
            self.spot(14.3, seat, at((0.0, 0.0), a + sg * 75.0, 11.0), 16.9, hold=True)
            self.spot(16.9, seat, at((0.0, 0.0), a + 180.0, 8.5), 22.8, by=19.6, hold=True)
        self.E(20.3, "put", a=BPH(5), x=0.0, z=0.0, f=0.0, at=stackers[2])
        self.E(20.4, "act", a=BPH(5), id=9950, x=0.0, z=0.0, f=180.0, on=stackers[2], hits=list(stackers))
        # Hypernova on four, one after another.
        for k, t in enumerate((18.58, 20.14, 21.77, 23.37)):
            seat = r.choice(ALL)
            key = f"0.0:FH{k}"
            self.E(t, "mark", a=key, who=seat)
            self.E(t, "act", a=BF_NAEL, id=9919, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat])
            self.E(t + 1.47, "obj", a=key, id=2003393, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(t + 13.15, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(t + 13.6, "unobj", a=key)
        self.E(24.93, "ctl", a=BF_NAEL, c=407, p=[7737, 0, 0, 0])
        # Bahamut back in the middle for Gigaflare, then tanked as before.
        self.E(21.49, "walk", a=BP, x=0.0, z=0.0, f=0.0, s=80.0)
        self.E(21.59, "ctl", a=BP, c=407, p=[7747, 0, 0, 0])
        self.E(22.64, "tg", a=BP, v=True)
        self.E(22.74, "cast", a=BP, id=9942, s=5.7, f=0.0)
        self.E(28.73, "act", a=BP, id=9942, x=0.0, z=0.0, f=0.0, on=r.choice(ALL), hits=list(ALL))
        self.E(22.8, "hold", v=True, f=0.0)
        for seat in ALL:
            self.spot(22.8, seat, MT_SPOT if seat == "T1" else BEHIND, 51.2, hold=True)
        for t in (22.6, 31.7, 34.8, 37.8, 40.9, 44.0, 47.0, 50.0):
            self.E(t, "act", a=BP, id=9936, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        for t in (37.91, 40.12, 42.21):
            self.E(t, "act", a=BP, id=9940, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.length = 51.25
        self.ev.sort(key=lambda e: e["t"])


def actors_bf():
    a = actors_bp()
    a[BF_NAEL] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0}
    a[BF_TWIN] = {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0}
    for i in range(1, 9): a[BPH(i)] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


# ---------------------------------------------------------------- Fellruin Trio
#
# The static's strat: spread out; for Aetheric Profusion the party takes the neurolink across from
# Bahamut, and the tanks the other two: T1 the one on his left looking at Bahamut from the party's
# neurolink, T2 the other. (Not given, so the plain way: in under Nael for Lunar Dynamo.)
FR_NAEL = "0.0:RN"; FR_TWIN = "0.0:RT"
def FR_GEM(i): return f"0.0:RG{i}"
FR_QUOTES = {6502: "From on high I descend, the moon and stars to bring!", 6503: "From hallowed moon I descend, a rain of stars to bring!"}


def neurolinks(pull, t=0.0):
    """The three neurolinks Twintania left (they stay all fight)."""
    for n in (1, 2, 3):
        x, z = WM[n]
        pull.E(t, "obj", a=f"0.0:NL{n}", id=2001151, x=x, z=z, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767)


class Fellruin(Pull):
    def play(self):
        r = self.r
        self.E(0.0, "weather", id=30, d=0.0)
        self.arena()
        neurolinks(self)
        # The trio between the neurolinks: Bahamut, Nael and Twintania, one each.
        spots = [60.0, 180.0, 300.0]; r.shuffle(spots)
        B, Nb, Tb = spots
        bpos, npos, tpos = (at((0.0, 0.0), b, 10.0) for b in spots)
        self.E(0.0, "spawn", a=BP, x=0.0, z=0.0, f=0.0, tg=True, hid=False)
        self.E(0.0, "cast", a=BP, id=9956, s=3.7, f=0.0)
        self.E(0.0, "spawn", a=FR_TWIN, x=0.0, z=-24.0, f=180.0, tg=False, hid=False)
        self.E(0.0, "spawn", a=FR_NAEL, x=0.0, z=24.0, f=0.0, tg=False, hid=False)
        for i in (1, 2):
            self.E(0.0, "spawn", a=BPH(i), x=0.0, z=-14.0, f=180.0, tg=False, hid=True)
        for i in range(1, 5):
            self.E(0.0, "spawn", a=FR_GEM(i), x=0.0, z=-15.0, f=180.0, tg=False, hid=False)
        self.E(0.09, "ctl", a=FR_NAEL, c=407, p=[7747, 0, 0, 0])
        self.E(0.09, "ctl", a=FR_TWIN, c=407, p=[7748, 0, 0, 0])
        self.E(3.97, "act", a=BP, id=9956, x=0.0, z=0.0, f=0.0, on=BP, hits=[])
        self.E(6.0, "tg", a=BP, v=False)
        for who, p in ((BP, 7737), (FR_NAEL, 7737), (FR_TWIN, 7738)):
            self.E(6.05, "ctl", a=who, c=407, p=[p, 0, 0, 0])
        for who, p, b in ((BP, bpos, B), (FR_NAEL, npos, Nb), (FR_TWIN, tpos, Tb)):
            self.E(7.19, "walk" if who == BP else "put", a=who, x=p[0], z=p[1], f=round((b + 180.0) % 360.0, 1), s=80.0 if who == BP else None)
        for who, p in ((BP, 7747), (FR_NAEL, 7747), (FR_TWIN, 7748)):
            self.E(7.19, "ctl", a=who, c=407, p=[p, 0, 0, 0])
        # Nael's line picks the order: Lunar Dynamo then Raven Dive, or the other way round.
        q = r.choice([6502, 6503])
        self.E(8.31, "say", a=FR_NAEL, sheet="NpcYell", id=q, text=FR_QUOTES[q])
        t_dyn, t_dive = (13.42, 16.68) if q == 6503 else (16.6, 13.5)
        ring = {seat: at((0.0, 0.0), 22.5 + 45.0 * k, 13.0) for k, seat in enumerate(ALL)}
        under = at(npos, (Nb + 180.0) % 360.0, 3.0)
        apart = fan(["T1", "D1", "D2", "H1", "H2", "D3", "D4", "T2"], npos, (Nb + 180.0) % 360.0)      # Raven Dive takes anyone
        for seat in ALL:
            if q == 6503:
                self.spot(8.5, seat, under, t_dyn + 0.3, by=t_dyn - 1.5, hold=True)
                self.spot(t_dyn + 0.3, seat, apart[seat], t_dive + 0.2, by=t_dive - 0.6, hold=True)
            else:
                self.spot(8.5, seat, apart[seat], t_dive + 0.2, by=t_dive - 0.6, hold=True)
                self.spot(t_dive + 0.2, seat, under, t_dyn + 0.3, by=t_dyn - 1.0, hold=True)
        self.E(t_dyn, "act", a=FR_NAEL, id=9916, x=0.0, z=0.0, f=0.0, hits=[])
        dived = r.choice(ALL)
        self.E(t_dive - 0.25, "put", a=FR_NAEL, x=npos[0], z=npos[1], f=round((Nb + 180.0) % 360.0, 1))
        self.E(t_dive, "act", a=FR_NAEL, id=9918, x=0.0, z=0.0, f=0.0, on=dived, hits=[dived])
        # Aetheric Profusion: everyone in a neurolink.
        party_n = at((0.0, 0.0), (B + 180.0) % 360.0, 8.0)
        t1_n = at((0.0, 0.0), (B - 60.0) % 360.0, 8.0)
        t2_n = at((0.0, 0.0), (B + 60.0) % 360.0, 8.0)
        after = max(t_dyn, t_dive) + 0.3
        for seat in ALL:
            self.spot(after, seat, t1_n if seat == "T1" else t2_n if seat == "T2" else party_n, 20.9, hold=True)
        self.E(15.44, "cast", a=FR_TWIN, id=9905, s=4.7, f=0.0)
        self.E(20.33, "act", a=FR_TWIN, id=9905, x=0.0, z=0.0, f=0.0, on="T2", hits=list(ALL))
        # Tempest Wing's tethers: the tanks, nearest Bahamut.
        for seat in r.sample(NONTANK, 2):
            self.E(13.32, "tether", a=seat, b=BP, id=4, d=0.99)
        self.E(14.31, "tether", a="T1", b=BP, id=4, d=5.08)
        self.E(14.31, "tether", a="T2", b=BP, id=4, d=5.08)
        self.E(19.49, "act", a=BP, id=9943, x=0.0, z=0.0, f=0.0, on="T2", hits=["T2", "T1"])
        # A burst round each of the two, which throws anyone else in it into the wall: a neurolink to each tank, the third for the rest.
        for i, t, seat in ((1, 20.63, "T1"), (2, 20.72, "T2")):
            self.E(t - 0.1, "put", a=BPH(i), x=0.0, z=0.0, f=0.0, at=seat)
            self.E(t, "act", a=BPH(i), id=9944, x=0.0, z=0.0, f=0.0, on=seat, hits=[])
        self.E(19.77, "ctl", a=FR_NAEL, c=407, p=[7737, 0, 0, 0])
        # Spread for Meteor Stream.
        for seat in ALL:
            self.spot(20.9, seat, ring[seat], 24.2, hold=True)
        for i, seat in enumerate(r.sample(ALL, 4)):
            self.E(23.7, "put", a=FR_GEM(i + 1), x=0.0, z=0.0, f=0.0, at=seat)
            self.E(23.8, "act", a=FR_GEM(i + 1), id=9920, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat])
        self.E(24.53, "ctl", a=FR_TWIN, c=407, p=[7738, 0, 0, 0])
        self.E(22.56, "tg", a=BP, v=True)
        self.E(22.56, "cast", a=BP, id=9942, s=5.7, f=0.0)
        self.E(28.59, "act", a=BP, id=9942, x=0.0, z=0.0, f=0.0, on=r.choice(ALL), hits=list(ALL))
        # Back on Bahamut (T2 has him now) in the middle.
        self.E(28.8, "walk", a=BP, x=0.0, z=0.0, f=0.0, s=6.0)
        self.E(28.8, "hold", v=True, f=0.0)
        for seat in ALL:
            self.spot(28.8, seat, MT_SPOT if seat == "T2" else BEHIND, 52.2, hold=True)
        for t in (28.6, 31.7, 34.7, 37.8, 44.8, 47.8, 50.8):
            self.E(t, "act", a=BP, id=9936, x=0.0, z=0.0, f=0.0, on="T2", hits=["T2"])
        for t in (33.81, 48.04):
            self.E(t, "act", a=BP, id=9940, x=0.0, z=0.0, f=0.0, on="T2", hits=["T2"])
        self.E(38.94, "cast", a=BP, id=9941, s=3.7, f=0.0, on="T2")
        self.E(42.86, "act", a=BP, id=9941, x=0.0, z=0.0, f=0.0, on="T2", hits=["T2"])
        self.length = 52.2
        self.ev.sort(key=lambda e: e["t"])


def actors_fr():
    a = actors_bp()
    a[FR_NAEL] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0}
    a[FR_TWIN] = {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0}
    for i in (1, 2): a[BPH(i)] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    for i in range(1, 5): a[FR_GEM(i)] = {"Base": 8162, "Name": "Nael Geminus", "Hidden": False, "First": 0.0, "Radius": 0.0}
    return a


# ---------------------------------------------------------------- Heavensfall Trio
#
# The static's strat, taking the three dragons' side as north:
#   - Everyone starts in the middle; for the dives the tanks go towards Nael, the ranged (D3, D4) the
#     opposite way, and the other four straight west or east (H1 and D1 west, H2 and D2 east).
#   - Towers: taken in party-list order (T1, T2, H1, H2, D1, D2, D3, D4) starting at Nael and going
#     counter-clockwise.
#   - (Not given, so the plain way: before Heavensfall's knockback each stands in from their tower, so it
#     throws them to it; the Thermionic Bursts are dodged by stepping into where the first pair went off;
#     Twintania's Fireball is taken together behind Bahamut.)
HF_NAEL = "0.0:HN"; HF_TWIN = "0.0:HT"
def RAGH(i): return f"0.0:HR{i}"


class Heavensfall(Pull):
    def play(self):
        r = self.r
        self.E(0.0, "weather", id=30, d=0.0)
        self.arena()
        neurolinks(self)
        B = 45.0 * r.randrange(8)
        side = r.choice([1.0, -1.0])
        Nb, Tb = (B + 45.0 * side) % 360.0, (B - 45.0 * side) % 360.0
        bpos, npos, tpos = (at((0.0, 0.0), b, 24.0) for b in (B, Nb, Tb))
        self.E(0.0, "spawn", a=BP, x=0.0, z=0.0, f=0.0, tg=True, hid=False)
        self.E(0.0, "cast", a=BP, id=9957, s=3.7, f=0.0)
        self.E(0.0, "spawn", a=HF_TWIN, x=0.0, z=-24.0, f=180.0, tg=False, hid=False)
        self.E(0.0, "spawn", a=HF_NAEL, x=0.0, z=24.0, f=0.0, tg=False, hid=False)
        for i in range(1, 13):
            self.E(0.0, "spawn", a=BPH(i), x=0.0, z=-15.0, f=180.0, tg=False, hid=True)
        for i in range(1, 17):
            self.E(0.0, "spawn", a=RAGH(i), x=0.0, z=0.0, f=0.0, tg=False, hid=True)
        self.E(0.12, "ctl", a=HF_NAEL, c=407, p=[7747, 0, 0, 0])
        self.E(0.12, "ctl", a=HF_TWIN, c=407, p=[7748, 0, 0, 0])
        self.E(3.98, "act", a=BP, id=9957, x=0.0, z=0.0, f=0.0, on=BP, hits=[])
        self.E(6.06, "tg", a=BP, v=False)
        for who, p in ((BP, 7737), (HF_NAEL, 7737), (HF_TWIN, 7738)):
            self.E(6.13, "ctl", a=who, c=407, p=[p, 0, 0, 0])
        for who, p, b in ((BP, bpos, B), (HF_NAEL, npos, Nb)):
            self.E(7.2, "walk" if who == BP else "put", a=who, x=p[0], z=p[1], f=round((b + 180.0) % 360.0, 1), s=80.0 if who == BP else None)
        for who, p in ((BP, 7747), (HF_NAEL, 7747), (HF_TWIN, 7748)):
            self.E(7.23, "ctl", a=who, c=407, p=[p, 0, 0, 0])
        self.E(8.2, "put", a=HF_TWIN, x=tpos[0], z=tpos[1], f=round((Tb + 180.0) % 360.0, 1))
        self.E(8.25, "icon", who=r.choice(ALL), id=41)
        self.E(8.3, "icon", who=r.choice(ALL), id=42)
        # The dives: Bahamut and Twintania each straight through the middle.
        for who, aid, b, t0 in ((BP, 9953, B, 8.42), (HF_TWIN, 9906, Tb, 8.5)):
            self.E(t0, "cast", a=who, id=aid, s=3.7, f=round((b + 180.0) % 360.0, 1))
            self.E(12.43, "act", a=who, id=aid, x=0.0, z=0.0, f=round((b + 180.0) % 360.0, 1), hits=[])
        dodge = {"T1": (Nb - 8.0, 10.0), "T2": (Nb + 8.0, 10.0), "D3": (Nb + 172.0, 10.0), "D4": (Nb + 188.0, 10.0),
                 "H1": (B - 98.0, 10.0), "D1": (B - 82.0, 10.0), "H2": (B + 82.0, 10.0), "D2": (B + 98.0, 10.0)}
        for seat, (b, d) in dodge.items():
            self.spot(5.0, seat, at((0.0, 0.0), b, d), 13.6, by=10.8, hold=True)
        # Eight towers at the edge; each player's is the next one counter-clockwise from Nael, in party order.
        tb = sorted(r.sample(range(16), 8))
        towers = [22.5 * k for k in tb]
        ccw = sorted(towers, key=lambda b: (Nb - b) % 360.0)
        mine = dict(zip(ALL, ccw))
        # The twisters drop under four of them; not where the way out of someone else's goes over them.
        def off(p, a, b):
            l = d2(a, b) or 1.0; u = max(0.0, min(1.0, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / l ** 2))
            return d2(p, (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
        start = {s: at((0.0, 0.0), *dodge[s]) for s in ALL}; out = {s: at((0.0, 0.0), mine[s], 16.0) for s in ALL}
        away = {s: at((0.0, 0.0), dodge[s][0], 15.0) for s in ALL}      # straight out first, clear of the ones beside them
        def reached(seat, secs):
            if secs <= 0.85: return away[seat]
            secs -= 0.85; a, b = away[seat], out[seat]; u = min(1.0, secs * 6.2 / max(0.1, d2(a, b)))
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        def ways(twisted, puddled):
            """Where each waits off the puddles and twisters, and where from the knockback takes them to their tower."""
            drops, pools = [start[s] for s in twisted], [reached(s, 1.5) for s in puddled]
            way = lambda a, b, by: all(off(w, a, b) > by for w in drops)
            plan, bad = {}, 0
            for seat in ALL:
                here, best = reached(seat, 1.9), None
                if not way(away[seat], out[seat], 2.5): bad += 1
                last = [q for q in (at((0.0, 0.0), mine[seat] + db, dr) for db in (0, 6, -6, 12, -12, 18, -18) for dr in (10.0, 9.0, 8.0, 7.0)) if way(q, q, 2.3)]
                for db in (0, 9, -9, 18, -18, 27, -27, 36, -36, 45, -45):
                    for dr in (13.0, 14.5, 11.5, 16.0, 17.5, 10.0, 8.0, 6.5):
                        w = at((0.0, 0.0), mine[seat] + db, dr)
                        if d2(here, w) > 14.0 or any(d2(w, q) < 7.0 for q in pools) or not way(here, w, 2.2): continue
                        best = next(((w, q) for q in last if d2(w, q) < 7.5 and way(w, q, 2.1)), None)
                        if best: break
                    if best: break
                if not best: bad += 1; best = (at((0.0, 0.0), mine[seat], 13.0), at((0.0, 0.0), mine[seat], 10.0))
                plan[seat] = best
            return bad, plan
        fewest = 99
        for _ in range(120):
            some, others = r.sample(ALL, 4), r.sample(ALL, 4)
            bad, plan = ways(some, others)
            if bad < fewest: fewest, twisted, puddled, routes = bad, some, others, plan
            if not bad: break
        self.unclean = fewest
        for i, seat in enumerate(twisted):
            key = f"0.0:HW{i}"
            self.E(13.55, "mark", a=key, who=seat)
            self.E(13.77, "obj", a=key, id=2001168, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=4, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(19.5, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(19.9, "unobj", a=key)
        for i, seat in enumerate(puddled):
            self.E(15.09, "put", a=BPH(9 + i), x=0.0, z=0.0, f=0.0, at=seat)
            self.E(15.39, "cast", a=BPH(9 + i), id=9949, s=2.7, f=0.0)
            self.E(18.4, "act", a=BPH(9 + i), id=9949, x=0.0, z=0.0, f=0.0, hits=[])
        for seat in ALL:
            self.spot(13.6, seat, away[seat], 14.45, hold=True)
            self.spot(14.45, seat, out[seat], 15.5, hold=True)
            self.spot(15.5, seat, routes[seat][0], 18.5, by=18.0, hold=True)
            self.spot(18.5, seat, routes[seat][1], 20.05, hold=True)
        for i, b in enumerate(towers):
            p = at((0.0, 0.0), b, 22.0)
            soaker = [s for s, x in mine.items() if x == b][0]
            self.E(14.14, "put", a=BPH(1 + i), x=p[0], z=p[1], f=0.0)
            self.E(14.44, "cast", a=BPH(1 + i), id=9951, s=7.7, f=0.0)
            self.E(22.42, "act", a=BPH(1 + i), id=9951, x=0.0, z=0.0, f=0.0, on=soaker, hits=[soaker])
            self.spot(20.4, soaker, at((0.0, 0.0), b, 21.0), 22.7, hold=True)
        self.E(14.92, "cast", a=HF_NAEL, id=9911, s=2.7, f=0.0)
        self.E(17.94, "act", a=HF_NAEL, id=9911, x=0.0, z=0.0, f=0.0, on=HF_NAEL, hits=[])
        self.E(20.0, "act", a=RAGH(1), id=9912, x=0.0, z=0.0, f=180.0, on=r.choice(ALL), hits=list(ALL))
        # The floor as Heavensfall breaks it (the same as at the end of Twintania).
        f73, f72, f71 = ARENA_OBJ(7081291), ARENA_OBJ(7081292), ARENA_OBJ(7081610)
        for dt, a, c, p in [(0.0, f73, 413, [4, 8]), (0.44, f72, 410, [3, 0]), (0.44, f73, 413, [16, 32]), (0.44, f71, 409, [2, 2147811900]),
                            (4.0, f73, 413, [64, 128]), (5.78, f73, 413, [256, 512]), (7.57, f73, 413, [1024, 2048]),
                            (9.33, f73, 413, [4096, 8192]), (11.12, f73, 413, [16384, 32768]), (11.12, f71, 409, [1, 2147811900]), (14.22, f73, 409, [1, 2147811900])]:
            self.E(20.0 + dt, "octl", a=a, c=c, p=p + [0, 0])
        # Thermionic Burst: pairs of cones from the middle, a sixteenth of a turn round each time; everyone
        # waits beside where the first pair will go off and steps into it once it has.
        f0 = 22.5 * r.randrange(16)
        turn = r.choice([22.5, -22.5])
        times = [(24.0, 27.01), (26.01, 29.02), (26.58, 29.61), (27.1, 30.08), (27.67, 30.64), (28.25, 31.22), (28.71, 31.76), (29.23, 32.32)]
        for k, (tc, ta) in enumerate(times):
            f = (f0 + turn * k) % 360.0
            for j, ff in enumerate((f, (f + 180.0) % 360.0)):
                h = RAGH(1 + 2 * k + j)
                self.E(tc, "cast", a=h, id=9913, s=2.7, f=round(ff, 1))
                if j == 0: self.E(tc, "octl", a=ARENA_OBJ(7081291), c=410, p=[1, 0, 0, 0])
                self.E(ta, "act", a=h, id=9913, x=0.0, z=0.0, f=round(ff, 1), hits=[])
        # Half go to the first cone, half to its partner, whichever is nearer their tower; spread along it.
        halves = {0: [], 1: []}
        for seat in ALL:
            d0 = abs((mine[seat] - f0 + 180.0) % 360.0 - 180.0)
            halves[0 if d0 <= 90.0 else 1].append(seat)
        while len(halves[0]) > 4: halves[1].append(halves[0].pop())
        while len(halves[1]) > 4: halves[0].append(halves[1].pop())
        for hk, seats in halves.items():
            fb = (f0 + 180.0 * hk) % 360.0
            for n, seat in enumerate(seats):
                d = 5.2 + 2.5 * n
                self.spot(22.7, seat, at((0.0, 0.0), fb - 28.0 * (1 if turn > 0 else -1), d), 27.05, by=26.0, hold=True)
                self.spot(27.05, seat, at((0.0, 0.0), fb, d), 32.5, hold=True)
        # Hypernova on three, one after another.
        for k, t in enumerate((25.58, 27.2, 28.82)):
            seat = r.choice(ALL)
            key = f"0.0:HH{k}"
            self.E(t, "mark", a=key, who=seat)
            self.E(t, "act", a=HF_NAEL, id=9919, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat])
            self.E(t + 1.43, "obj", a=key, id=2003393, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(t + 13.15, "octl", a=key, c=106, p=[7, 0, 0, 0])
            self.E(t + 13.6, "unobj", a=key)
        self.E(28.71, "ctl", a=HF_TWIN, c=407, p=[7748, 0, 0, 0])
        self.E(30.45, "ctl", a=HF_NAEL, c=407, p=[7737, 0, 0, 0])
        # Twintania's Fireball, taken together behind Bahamut; then Bahamut as before.
        fb_target = r.choice(NONTANK)
        self.E(29.77, "icon", who=fb_target, id=117)
        self.E(32.61, "ctl", a=BP, c=407, p=[7747, 0, 0, 0])
        self.E(33.4, "walk", a=BP, x=0.0, z=0.0, f=0.0, s=80.0)
        self.E(33.4, "hold", v=True, f=0.0)
        self.E(33.65, "tg", a=BP, v=True)
        for seat in ALL:
            self.spot(32.4, seat, MT_SPOT if seat == "T1" else BEHIND, 61.3, hold=True)
        self.E(34.83, "act", a=HF_TWIN, id=9900, x=0.0, z=0.0, f=0.0, on=fb_target, hits=list(NONTANK))
        self.E(36.95, "ctl", a=HF_TWIN, c=407, p=[7738, 0, 0, 0])
        self.E(33.74, "cast", a=BP, id=9942, s=5.7, f=0.0)
        self.E(39.71, "act", a=BP, id=9942, x=0.0, z=0.0, f=0.0, on=r.choice(ALL), hits=list(ALL))
        for t in (33.6, 42.7, 45.8, 48.8, 51.8, 55.0, 57.9, 60.9):
            self.E(t, "act", a=BP, id=9936, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        for t in (48.87, 51.04, 53.19):
            self.E(t, "act", a=BP, id=9940, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.length = 61.3
        self.ev.sort(key=lambda e: e["t"])


def actors_hf():
    a = actors_bp()
    a[HF_NAEL] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0}
    a[HF_TWIN] = {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0}
    for i in range(1, 13): a[BPH(i)] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    for i in range(1, 17): a[RAGH(i)] = {"Base": 6358, "Name": "Ragnarok", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


# ---------------------------------------------------------------- Tenstrike Trio
#
# The static's strat, read off how they moved in eight recorded pulls:
#   - Meteor Stream goes one a second on the damage dealers, then the healers, then the tanks: spread out all through it.
#   - The three marked for Hatch take a neurolink each (2, 1, 3 going down the party list: T1 T2 H1 H2 D1 D2 D4 D3), and
#     once theirs has gone off step straight out behind it. They stay marked, so the second three orbs come the same way:
#     three others stand in the neurolinks and take those (T1 or T2 on 2, D1 or H2 on 1, D4, D3 or D2 on 3).
#   - Earth Shakers: the first four take theirs round the north half with everyone else close in south, then the other
#     four round the south half with the first four close in north.
TS_TWIN = "0.0:TT"; TS_NAEL = "0.0:TN"
def TGEM(i): return f"0.0:TG{i}"
def TOVI(i): return f"0.0:TV{i}"


class Tenstrike(Pull):
    def play(self):
        r = self.r
        self.E(0.0, "weather", id=30, d=0.0)
        self.arena(); neurolinks(self)
        self.E(0.0, "spawn", a=BP, x=0.0, z=0.0, f=0.0, tg=True, hid=False)
        self.E(0.0, "cast", a=BP, id=9958, s=3.7, f=0.0)
        self.E(0.0, "spawn", a=TS_TWIN, x=0.0, z=24.0, f=0.0, tg=False, hid=False)
        self.E(0.0, "spawn", a=TS_NAEL, x=16.97, z=16.97, f=315.0, tg=False, hid=False)
        for i in range(1, 5): self.E(0.0, "spawn", a=TGEM(i), x=0.0, z=-15.0, f=180.0, tg=False, hid=False)
        for i in range(1, 5): self.E(0.0, "spawn", a=BPH(i), x=0.0, z=0.0, f=180.0, tg=False, hid=True)
        self.E(0.05, "ctl", a=TS_NAEL, c=407, p=[7747, 0, 0, 0]); self.E(0.05, "ctl", a=TS_TWIN, c=407, p=[7748, 0, 0, 0])
        self.E(3.93, "act", a=BP, id=9958, x=0.0, z=0.0, f=0.0, on=BP, hits=[])
        self.E(6.03, "tg", a=BP, v=False)
        for a, p in ((BP, 7737), (TS_NAEL, 7737), (TS_TWIN, 7738)): self.E(6.1, "ctl", a=a, c=407, p=[p, 0, 0, 0])
        # Twintania comes down in the middle; Bahamut and Nael stay away.
        self.E(7.12, "put", a=TS_TWIN, x=0.0, z=0.0, f=180.0)
        self.E(7.22, "ctl", a=TS_TWIN, c=407, p=[7748, 0, 0, 0])
        # The spread, clear of the neurolinks and of the way out behind each.
        home = {"T1": (190.0, 14.0), "T2": (213.0, 17.0), "H1": (270.0, 16.0), "H2": (312.0, 16.0), "D1": (45.0, 16.0), "D2": (78.0, 15.0), "D3": (165.0, 15.0), "D4": (140.0, 16.0)}
        home = {k: at((0.0, 0.0), *v) for k, v in home.items()}
        first = sorted(r.sample(ALL, 3), key=["T1", "T2", "H1", "H2", "D1", "D2", "D4", "D3"].index)
        links = {2: 240.0, 1: 0.0, 3: 120.0}
        takes = dict(zip((2, 1, 3), first))
        rest = [s for s in ALL if s not in first]
        second = {}
        for n, order in ((2, ["T1", "T2", "H1"]), (1, ["D1", "H2", "H1", "D2"]), (3, ["D4", "D3", "D2", "T2", "H1"])):
            second[n] = next(s for s in order + rest if s in rest and s not in second.values())
        for seat in ALL: self.spot(5.0, seat, home[seat], 60.0 if seat in rest else 9.3, by=11.2)
        # Generate, twice, on the same three.
        for ti, k0 in ((8.28, 0), (12.42, 3)):
            for seat in first: self.E(ti, "icon", who=seat, id=118)
            self.E(ti + 0.05, "cast", a=TS_TWIN, id=9902, s=2.7, f=180.0)
            self.E(ti + 3.05, "act", a=TS_TWIN, id=9902, x=0.0, z=0.0, f=180.0, on=TS_TWIN, hits=[])
            for i in range(3): self.E(ti + 0.15, "spawn", a=TOVI(k0 + i + 1), x=0.0, z=0.0, f=180.0, tg=False, hid=True, model=0, anim=[0, 0])
        for i, n in enumerate((2, 1, 3)):
            b = links[n]
            for k, seat, t0, hit in ((i + 1, takes[n], 12.93, (14.25, 13.75, 14.35)[i]), (i + 4, second[n], 16.99, (18.38, 17.92, 18.45)[i])):
                o = TOVI(k)
                # Six yalms in, where it meets whoever is in the neurolink.
                self.E(t0, "walk", a=o, x=at((0.0, 0.0), b, 6.5)[0], z=at((0.0, 0.0), b, 6.5)[1], f=b, s=5.2)
                self.E(hit, "act", a=o, id=9903, x=0.0, z=0.0, f=b, on=seat, hits=[seat], gives=[[seat, 1434, 15.96, 0]])
                self.E(hit + 9.1, "ctl", a=o, c=39, p=[0, 0, 0, 0]); self.E(hit + 11.0, "gone", a=o)
            self.spot(9.3, takes[n], at((0.0, 0.0), b, 8.6), 14.6, by=12.2, hold=True)
            self.spot(14.6, takes[n], at((0.0, 0.0), b, 18.5), 20.4, by=16.2, hold=True)
            self.spot(14.6, second[n], at((0.0, 0.0), b, 8.6), 19.4, by=16.9, hold=True)
        # Meteor Stream: one a second.
        dps, heal, tank = r.sample(DPS, 4), r.sample(["H1", "H2"], 2), r.sample(["T1", "T2"], 2)
        for k, (seat, t) in enumerate(zip(dps + heal + tank, (12.32, 13.33, 14.3, 15.38, 16.27, 17.29, 18.29, 19.29))):
            g = TGEM(k % 4 + 1)
            self.E(t - 0.1, "put", a=g, x=0.0, z=0.0, f=0.0, at=seat)
            self.E(t, "act", a=g, id=9920, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat])
        self.E(19.65, "ctl", a=TS_TWIN, c=407, p=[7738, 0, 0, 0])
        # Earth Shakers: four, then the other four.
        west = ["T2", "T1", "H1", "H2", "D1", "D2", "D4", "D3"]
        four = sorted(r.sample(ALL, 4), key=west.index); others = sorted([s for s in ALL if s not in four], key=west.index)
        south, north = at((0.0, 0.0), 180.0, 8.0), at((0.0, 0.0), 0.0, 6.0)
        waves = ((four, (257.0, 333.0, 33.0, 102.0), 20.24, 25.52), (others, (283.0, 210.0, 147.0, 78.0), 25.43, 30.5))
        for seat in others: self.spot(20.4, seat, south, 25.7, by=24.6, hold=True)
        for seat in four: self.spot(25.7, seat, north, 31.0, by=29.3, hold=True)
        for w, (seats, ways, ti, ta) in enumerate(waves):
            self.E(ta, "act", a=BP, id=9945, x=0.0, z=0.0, f=180.0, on=BP, hits=[])
            for i, (seat, b) in enumerate(zip(seats, ways)):
                self.E(ti, "icon", who=seat, id=40)
                self.spot(20.4 if w == 0 else 25.7, seat, at((0.0, 0.0), b, 20.0), ta + 0.2, by=ta - 0.8, hold=True)
                h, key = BPH(i + 1), f"0.0:TS{w}{i}"
                self.E(ta - 0.1, "put", a=h, x=0.0, z=0.0, f=b)
                self.E(ta, "mark", a=key, who=seat)
                self.E(ta, "act", a=h, id=9946, x=0.0, z=0.0, f=b, on=seat, hits=[seat], gives=[[seat, 1053, 11.96, 0]])
                self.E(ta + 1.32, "obj", a=key, id=2004579, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
                self.E(ta + 10.1, "octl", a=key, c=106, p=[7, 0, 0, 0]); self.E(ta + 10.6, "unobj", a=key)
        # Bahamut back in the middle, Gigaflare, then tanked as before.
        self.E(24.24, "put", a=BP, x=0.0, z=0.0, f=180.0, v=True)
        self.E(24.33, "ctl", a=BP, c=407, p=[7747, 0, 0, 0])
        self.E(25.43, "tg", a=BP, v=True)
        self.E(32.68, "cast", a=BP, id=9942, s=5.7, f=180.0)
        self.E(38.61, "act", a=BP, id=9942, x=0.0, z=0.0, f=180.0, on=r.choice(ALL), hits=list(ALL))
        self.E(31.0, "hold", v=True, f=0.0)
        for seat in ALL: self.spot(31.0, seat, MT_SPOT if seat == "T1" else BEHIND, 57.0, hold=True)
        for t in (32.52, 41.57, 44.63, 51.62, 54.66): self.E(t, "act", a=BP, id=9936, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.E(45.77, "cast", a=BP, id=9941, s=3.7, f=0.0, on="T1")
        self.E(49.77, "act", a=BP, id=9941, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.E(53.0, "act", a=BP, id=9940, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
        self.length = 57.05
        self.ev.sort(key=lambda e: e["t"])


def actors_ts():
    a = actors_bp()
    a[TS_NAEL] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0}
    a[TS_TWIN] = {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0}
    for i in range(1, 5): a[BPH(i)] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    for i in range(1, 5): a[TGEM(i)] = {"Base": 8162, "Name": "Nael Geminus", "Hidden": False, "First": 0.0, "Radius": 0.0}
    for i in range(1, 7): a[TOVI(i)] = {"Base": 8160, "Name": "Oviform", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.948}
    return a


# ---------------------------------------------------------------- Grand Octet
#
# The eight come in on the eight compass points: Bahamut, Nael and Twintania on three of them, the five dragons on the
# rest. With Bahamut on a cardinal the dives go counter-clockwise from him, on an intercardinal clockwise: Nael first, on
# the one she marked, the dragons in order round, Bahamut, and last Twintania on whoever has had no mark yet.
# The static's strat, read off how they moved in seven recorded pulls:
#   - Everyone in the middle until Nael has picked, then out to the edge across from Bahamut (an eighth further round if
#     that is where Nael is) and round the edge together, the way the dives go, a step ahead of them all.
#   - Past Bahamut and a bit further, then in to the middle for his dive.
#   - The Megaflare stack goes out beside Twintania, an eighth of a turn less than half on (15 degrees), with whoever
#     baits her; the other four take the towers. In again once the stack has gone off, out of her line and off the twisters.
GO_TWIN = "0.0:GT"; GO_NAEL = "0.0:GN"
def GDR(name): return "0.0:GD" + name.split()[0]


class Octet(Pull):
    def play(self):
        r = self.r
        self.E(0.0, "weather", id=30, d=0.0)
        self.arena(); neurolinks(self)
        self.E(0.0, "spawn", a=BP, x=0.0, z=0.0, f=0.0, tg=True, hid=False)
        self.E(0.0, "cast", a=BP, id=9959, s=3.7, f=0.0)
        self.E(0.0, "spawn", a=GO_TWIN, x=0.0, z=0.0, f=180.0, tg=False, hid=False)
        self.E(0.0, "spawn", a=GO_NAEL, x=0.0, z=0.0, f=180.0, tg=False, hid=False)
        for i in range(1, 6): self.E(0.0, "spawn", a=BPH(i), x=0.0, z=0.0, f=180.0, tg=False, hid=True)
        self.E(0.03, "ctl", a=GO_NAEL, c=407, p=[7747, 0, 0, 0]); self.E(0.03, "ctl", a=GO_TWIN, c=407, p=[7748, 0, 0, 0])
        slots = r.sample(range(8), 8)
        B, Nb, Tb = (45.0 * k for k in slots[:3])
        way = 1.0 if slots[0] % 2 else -1.0
        def turn(b): return ((b - B) * way) % 360.0          # how far round from Bahamut, the way the dives go
        def on(b, d): return at((0.0, 0.0), (B + way * b) % 360.0, d)
        dragons = sorted(zip(DRAGONS, (45.0 * k for k in slots[3:])), key=lambda x: turn(x[1]))
        for name, b in dragons:
            p = at((0.0, 0.0), b, 24.0)
            self.E(0.3, "spawn", a=GDR(name), x=p[0], z=p[1], f=(b + 180.0) % 360.0, tg=False, hid=True, model=0, anim=[0, 0])
            self.E(1.0, "ctl", a=GDR(name), c=36, p=[1, 142, 0, 0]); self.E(1.0, "tg", a=GDR(name), v=False)
        self.E(3.95, "act", a=BP, id=9959, x=0.0, z=0.0, f=0.0, on=BP, hits=[])
        self.E(6.0, "tg", a=BP, v=False)
        for a, p in ((BP, 7737), (GO_NAEL, 7737), (GO_TWIN, 7738)): self.E(6.05, "ctl", a=a, c=407, p=[p, 0, 0, 0])
        for a, b, c in ((BP, B, 7747), (GO_NAEL, Nb, 7747), (GO_TWIN, Tb, 7748)):
            p = at((0.0, 0.0), b, 24.0)
            self.E(7.15, "put", a=a, x=p[0], z=p[1], f=(b + 180.0) % 360.0, v=True)
            self.E(7.22, "ctl", a=a, c=407, p=[c, 0, 0, 0])
        # Who is marked, in the order they are dived on; whoever is left is Twintania's.
        order = r.sample(ALL, 8)
        self.E(12.3, "icon", who=order[0], id=119)
        for seat, t in zip(order[1:6], (12.3, 14.28, 16.29, 18.28, 20.26)): self.E(t, "icon", who=seat, id=20)
        self.E(29.28, "icon", who=order[6], id=41); self.E(38.2, "icon", who=order[7], id=42)
        def dive(a, b, aid, seat, tc, ta):
            self.E(tc - 0.3, "put", a=a, x=at((0.0, 0.0), b, 24.0)[0], z=at((0.0, 0.0), b, 24.0)[1], f=(b + 180.0) % 360.0, v=True)
            self.E(tc, "cast", a=a, id=aid, s=3.7, f=(b + 180.0) % 360.0, on=seat, v=True)
            self.E(ta, "act", a=a, id=aid, x=0.0, z=0.0, f=(b + 180.0) % 360.0, hits=[])
        dive(GO_NAEL, Nb, 9923, order[0], 12.45, 16.38)
        base = ["Firehorn", "Iceclaw", "Thunderwing", "Tail of darkness", "Fang of light"]
        for k, ((name, b), seat) in enumerate(zip(dragons, order[1:6])):
            tc = (19.5, 21.52, 23.55, 25.6, 27.58)[k]
            dive(GDR(name), b, 9931 + base.index(name), seat, tc, tc + 3.95)
            self.E(tc + 7.2, "gone", a=GDR(name))
        dive(BP, B, 9953, order[6], 29.6, 33.6)
        dive(GO_TWIN, Tb, 9906, order[7], 38.48, 42.42)
        # The party: middle, across from Bahamut, round the edge with the dives, in.
        for n, seat in enumerate(ALL): self.spot(4.5, seat, at((0.0, 0.0), 45.0 * n, 1.2), 12.75, hold=True)
        start = 180.0 if abs(turn(Nb) - 180.0) > 1.0 else 216.0
        out = {seat: 18.3 + 0.25 * (n % 4) for n, seat in enumerate(ALL)}
        for seat in ALL:
            self.spot(12.75, seat, on(start, out[seat]), 17.5, by=16.2, hold=True)
            t = 17.5
            while t < 31.4:
                # 17 degrees a second, so they are at 215 as the first dragon picks and at 25 past him as Bahamut does.
                b = max(start, 184.0 + 17.4 * (t + 0.7 - 17.5))
                self.spot(t, seat, on(b, out[seat]), t + 0.7, hold=True)
                t = round(t + 0.7, 2)
            self.spot(t, seat, at((0.0, 0.0), 45.0 * ALL.index(seat), 2.0), 34.6 if seat == order[7] else 36.6, hold=True)
        # The stack on a tank, a healer and two damage dealers, four towers eleven yalms out for the others.
        stack = [r.choice(["T1", "T2"]), r.choice(["H1", "H2"])] + r.sample(DPS, 2)
        for seat in stack: self.E(36.28, "icon", who=seat, id=39)
        tw = [45.0 * k for k in r.sample(range(8), 4)]
        for i, b in enumerate(tw):
            p = at((0.0, 0.0), b, 11.0); h = BPH(2 + i)
            self.E(35.05, "put", a=h, x=p[0], z=p[1], f=0.0)
            self.E(35.35, "cast", a=h, id=9951, s=7.7, f=0.0)
            self.E(43.3, "act", a=h, id=9951, x=0.0, z=0.0, f=0.0, on=None, hits=[])
        beside = at((0.0, 0.0), Tb + way * 16.0, 20.5)
        # Whoever has had no mark knows they are hers, and is out there before she picks.
        self.spot(34.6, order[7], beside, 41.4 if order[7] in stack else 38.7, by=38.0, hold=True)
        soakers = [s for s in ALL if s not in stack]
        # Whoever baits her takes the tower nearest where they bait her, the rest round from there in party order.
        soakers.sort(key=lambda s: (s != order[7], ALL.index(s)))
        def off(b): return abs((b - (Tb + way * 16.0) + 180.0) % 360.0 - 180.0)
        near = sorted(tw, key=off)
        left = sorted(near[1:], key=lambda b: ((b - near[0]) * way) % 360.0)
        for seat, b in zip(soakers, [near[0]] + left):
            p = at((0.0, 0.0), b, 11.0)
            if seat == order[7]: self.spot(38.7, seat, p, 43.5, by=42.4, pin=True)
            else: self.spot(36.6, seat, p, 43.5, by=42.0, pin=True)
        her = at((0.0, 0.0), Tb, 24.0)
        run = math.hypot(beside[0] - her[0], beside[1] - her[1])
        across = ((beside[1] - her[1]) / run, -(beside[0] - her[0]) / run)
        if across[0] * beside[0] + across[1] * beside[1] > 0: across = (-across[0], -across[1])
        clear = (beside[0] + across[0] * 8.0, beside[1] + across[1] * 8.0)
        for k, seat in enumerate(stack):
            if seat != order[7]: self.spot(36.6, seat, beside, 41.4, by=40.6, hold=True)
            # Straight off her line once it has hit: she goes through a second later. Then apart, for the twisters.
            self.spot(41.4, seat, clear, 42.6, by=41.5, hold=True)
            self.spot(42.6, seat, at((0.0, 0.0), Tb + way * (35.0 * k - 36.0), 9.0), 43.52, by=42.7, hold=True)
        self.E(41.25, "put", a=BPH(1), x=0.0, z=0.0, f=0.0, at=stack[0])
        self.E(41.37, "act", a=BPH(1), id=9950, x=0.0, z=0.0, f=0.0, on=stack[0], hits=list(stack))
        # Twisting Dive's twisters, under four of them as the towers go off; everyone steps off.
        for i, seat in enumerate(r.sample(ALL, 4)):
            key = f"0.0:GW{i}"
            self.E(43.45, "mark", a=key, who=seat)
            self.E(43.65, "obj", a=key, id=2001168, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=4, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(49.35, "octl", a=key, c=106, p=[7, 0, 0, 0]); self.E(49.8, "unobj", a=key)
        spread = {}
        for seat, b in zip(soakers, [near[0]] + left): spread[seat] = at((0.0, 0.0), b + 24.0, 14.0)
        for k, seat in enumerate(stack): spread[seat] = at((0.0, 0.0), Tb + way * (35.0 * k - 36.0), 4.3)
        for seat in ALL: self.spot(43.52, seat, spread[seat], 49.9, hold=True)
        for seat in ALL: self.spot(49.9, seat, at((0.0, 0.0), 45.0 * ALL.index(seat), 5.0), 59.7)
        # Bahamut leaves for the north edge, the sky turns, and he calls Twintania and Nael back beside him.
        self.E(47.57, "put", a=BP, x=0.0, z=-24.0, f=180.0, v=True)
        self.E(47.67, "ctl", a=BP, c=407, p=[7747, 0, 0, 0])
        self.E(49.05, "octl", a=ARENA_OBJ(7103516), c=413, p=[4, 8, 0, 0])
        self.E(49.05, "weather", id=31, d=1.0)
        self.E(49.17, "ctl", a=BP, c=407, p=[3216, 0, 0, 0])
        for a, x, c in ((GO_TWIN, -5.5, 7748), (GO_NAEL, 5.5, 7747)):
            self.E(51.6, "put", a=a, x=x, z=-11.0, f=180.0)
            self.E(51.7, "ctl", a=a, c=407, p=[c, 0, 0, 0])
            self.E(53.6, "tether", a=a, b=BP, id=67, d=4.59)
        self.E(58.2, "put", a=BPH(1), x=0.0, z=0.0, f=180.0)
        self.E(58.3, "act", a=BPH(1), id=9960, x=0.0, z=0.0, f=180.0, on=GO_TWIN, hits=[])
        for a in (GO_TWIN, GO_NAEL): self.E(58.5, "status", who=a, id=290, d=0.0, par=0, n="Damage Up")
        self.length = 59.6
        self.ev.sort(key=lambda e: e["t"])


def actors_go():
    a = actors_bp()
    a[GO_NAEL] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0}
    a[GO_TWIN] = {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0}
    for name, base in DRAGONS.items(): a[GDR(name)] = {"Base": base, "Name": name, "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.948}
    for i in range(1, 6): a[BPH(i)] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


# ---------------------------------------------------------------- Twintania and Nael
#
# No recording of these: cactbot's timeline and BossMod's states for when, the phases before for what each does.
# Twintania is held on the north side facing out, Nael on the south side facing out, as in her own phase, so the party between them
# has the three neurolinks to itself. The marked take waymarks 1, 2 and 3 in party order; whoever baits Liquid Hell runs
# it along the south edge. The tanks trade at each Death Sentence and Ravensbeak.
AD_QUOTES = {6504: "From hallowed moon I bare iron... out, together, apart", 6505: "out, apart, together",
             6506: "From hallowed moon I descend, upon burning earth to tread!", 6507: "From hallowed moon I bare iron, in my descent to wield!"}
AD_DOES = {6504: ("chariot", "beam", "dive"), 6505: ("chariot", "dive", "beam"), 6506: ("dynamo", "dive", "beam"), 6507: ("dynamo", "chariot", "dive")}
AD_TWIN = (0.0, -12.5)


class Adds(Nael):
    def holder_at(self, t): return ["T2", "T1", "T2"][sum(1 for s in self.swaps if s <= t)]
    def twin_holder(self, t): return "T1" if self.holder_at(t) == "T2" else "T2"

    def twins(self, tc, waits):
        """Twister: under four of them as the cast ends; everyone steps off to Nael's front."""
        self.E(tc, "cast", a=GO_TWIN, id=9898, s=1.7, f=0.0); self.busy_twin.append((tc - 0.2, tc + 2.4))
        self.E(tc + 1.97, "act", a=GO_TWIN, id=9898, x=0.0, z=0.0, f=0.0, on=GO_TWIN, hits=[])
        for i, seat in enumerate(self.r.sample([x for x in NONTANK if x not in self.busy(tc + 2.0)], min(4, len([x for x in NONTANK if x not in self.busy(tc + 2.0)])))):
            key = f"0.0:AW{int(tc)}_{i}"
            self.E(tc + 1.97, "mark", a=key, who=seat)
            self.E(tc + 2.2, "obj", a=key, id=2001168, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=4, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(tc + 8.1, "octl", a=key, c=106, p=[7, 0, 0, 0]); self.E(tc + 8.4, "unobj", a=key)
        self.windows.append((tc - 1.5, tc + 1.85, waits, True))
        if waits != self.IN: self.windows.append((tc + 1.85, tc + 5.0, self.IN, 'now'))
        else: self.windows.append((tc + 1.85, tc + 8.6, self.OUT, 'now'))

    def hell(self, t0, side):
        """Five drops on whoever is furthest from Twintania: a ranged player or healer runs them along the south edge."""
        target = self.r.choice(RANGED_PARTY); self.job(target, t0 - 3.0, t0 + 5.6)
        for k in range(5):
            t = t0 + 1.15 * k
            self.spot(t - (3.0 if k == 0 else 1.15), target, at((0.0, 0.0), side * (168.0 - 15.5 * k) % 360.0, 20.3), t + 0.4, by=t - 0.2, hold=True)
            key = f"0.0:AF{int(t0)}_{k}"
            self.E(t, "mark", a=key, who="far", b=GO_TWIN, v=True)
            self.E(t, "act", a=GO_TWIN, id=9901, x=0.0, z=0.0, f=0.0, on=target, hits=[target], pick="farthest")
            self.E(t + 1.22, "obj", a=key, id=2001150, x=0.0, z=0.0, y=0.0, lay=0, ev=2147710313, tl=0, tgt=5, rot=32767, at=f"mark:{key}")
            self.E(t + 12.9, "octl", a=key, c=106, p=[7, 0, 0, 0]); self.E(t + 13.2, "unobj", a=key)
        self.spot(t0 + 5.0, target, self.IN, t0 + 6.4, hold=True)
        self.busy_twin.append((t0 - 0.5, t0 + 5.0))

    def orbs(self, ti):
        """Generate: three marked, an orb each, met on the three neurolinks while the rest wait behind Nael."""
        targets = self.sorted_seats(self.r.sample(DPS, 3))
        self.E(ti + 0.09, "cast", a=GO_TWIN, id=9902, s=2.7, f=0.0); self.busy_twin.append((ti - 0.2, ti + 3.6))
        self.E(ti + 3.06, "act", a=GO_TWIN, id=9902, x=0.0, z=0.0, f=0.0, on=GO_TWIN, hits=[])
        for i, seat in enumerate(targets):
            link = WM[i + 1]; hatch = round(ti + 5.0 + d2(link, AD_TWIN) / 7.0, 2); self.ovi += 1; o = OVI(self.ovi)
            self.E(ti, "icon", who=seat, id=118)
            self.E(ti + 0.3, "spawn", a=o, x=AD_TWIN[0], z=AD_TWIN[1], f=0.0, tg=False, hid=True, model=0, anim=[0, 0])
            stay = max(hatch + 0.5, ti + 7.6); self.job(seat, ti, stay); self.spot(ti + 0.2, seat, link, stay, by=ti + 4.2, hold=True)
            t = ti + 4.66
            while t < hatch - 0.15: self.E(t, "move", a=o, x=0.0, z=0.0, f=0.0, at=seat, s=7.0); t += 0.25
            self.E(hatch - 0.1, "put", a=o, x=0.0, z=0.0, f=0.0, at=seat)
            self.E(hatch, "act", a=o, id=9903, x=0.0, z=0.0, f=0.0, on=seat, hits=[seat], gives=[[seat, 1434, 15.96, 0]])
            self.E(hatch + 9.1, "ctl", a=o, c=39, p=[0, 0, 0, 0]); self.E(hatch + 11.0, "gone", a=o)
        self.windows.append((ti + 0.5, ti + 5.0, self.FAR, True))

    def nael_aoe(self, t, kind):
        if kind != "dive": return Nael.nael_aoe(self, t, kind)
        # On anyone, and those beside them are thrown into the wall: the party spreads (the tanks are alone where they are).
        self.windows.append((t - 2.65, t + 0.3, fan(["D1", "D2", "H1", "H2", "D3", "D4"], NAEL_HOME, 0.0), True))
        target = self.r.choice(ALL)
        self.E(t, "act", a=NAEL, id=9918, x=0.0, z=0.0, f=0.0, on=target, hits=[target])

    def says(self, t, qid):
        self.E(t, "say", a=NAEL, sheet="NpcYell", id=qid, text=AD_QUOTES[qid])
        for dt, kind in zip((5.1, 8.2, 11.3), AD_DOES[qid]): self.nael_aoe(t + dt, kind)
        self.busy_boss.append((t + 4.6, t + 11.8))

    def both(self, tc):
        """Death Sentence and Ravensbeak together, and the tanks change over."""
        self.E(tc, "cast", a=GO_TWIN, id=9897, s=3.7, f=0.0, on=self.twin_holder(tc)); self.E(tc, "cast", a=NAEL, id=9910, s=3.7, f=0.0, on=self.holder_at(tc))
        a, b = self.twin_holder(tc), self.holder_at(tc)
        self.E(tc + 3.99, "act", a=GO_TWIN, id=9897, x=0.0, z=0.0, f=0.0, on=a, hits=[a], gives=[[a, 1272, 34.0, 0]])
        self.E(tc + 3.99, "act", a=NAEL, id=9910, x=0.0, z=0.0, f=0.0, on=b, hits=[b], gives=[[b, 1435, 45.0, 0]])
        self.busy_twin.append((tc - 0.2, tc + 4.8)); self.busy_boss.append((tc - 0.2, tc + 4.8))

    def play(self):
        r = self.r
        self.jobs, self.windows, self.busy_boss, self.busy_twin, self.ovi = [], [], [], [], 0
        self.swaps = [61.3, 116.9]
        self.E(0.0, "weather", id=31, d=0.0); self.arena(); neurolinks(self); self.E(0.0, "hold", v=True, f=0.0)
        self.E(0.0, "spawn", a=BP, x=0.0, z=-24.0, f=180.0, tg=False, hid=False)
        self.E(0.0, "spawn", a=GO_TWIN, x=-5.5, z=-11.0, f=180.0, tg=False, hid=False, boss=True); self.E(0.0, "spawn", a=NAEL, x=5.5, z=-11.0, f=180.0, tg=False, hid=False)
        for a in (GO_TWIN, NAEL): self.E(0.02, "status", who=a, id=290, d=0.0, par=0, n="Damage Up"); self.E(0.2, "tg", a=a, v=True)
        self.E(1.2, "walk", a=GO_TWIN, x=AD_TWIN[0], z=AD_TWIN[1], f=0.0, s=5.0); self.E(1.2, "walk", a=NAEL, x=NAEL_HOME[0], z=NAEL_HOME[1], f=180.0, s=8.0)
        first = r.choice([6504, 6505, 6506, 6507]); second = r.choice([6506, 6507] if first in (6504, 6505) else [6504, 6505])
        def combo(t):
            self.E(t, "act", a=GO_TWIN, id=9896, x=0.0, z=0.0, f=0.0, on=self.twin_holder(t), hits=[self.twin_holder(t)]); self.busy_twin.append((t - 1.0, t + 1.0)); self.claws(t)
        side = r.choice([1, -1]); self.FAR = (-side * 4.5, 14.5)      # behind Nael, out of the hatches and the fires
        combo(8.2); self.hell(11.3, side); self.orbs(17.2); self.twins(22.4, self.FAR); self.says(27.1, first); self.twins(39.5, self.IN)
        self.E(47.5, "cast", a=NAEL, id=9914, s=4.7, f=0.0); self.E(52.5, "act", a=NAEL, id=9914, x=0.0, z=0.0, f=0.0, hits=list(ALL)); self.busy_boss.append((47.0, 53.2))
        self.both(56.6); combo(64.7); self.hell(73.8, side); self.orbs(79.6); self.twins(84.9, self.FAR); self.says(89.7, second); self.twins(102.0, self.IN)
        self.both(112.2)
        self.E(124.1, "cast", a=NAEL, id=9914, s=4.7, f=0.0); self.E(129.1, "act", a=NAEL, id=9914, x=0.0, z=0.0, f=0.0, hits=list(ALL)); self.busy_boss.append((123.6, 140.0)); self.busy_twin.append((136.0, 142.0))
        for a, i in ((GO_TWIN, 9907), (NAEL, 9924)): self.E(137.1, "cast", a=a, id=i, s=2.7, f=0.0); self.E(140.1, "act", a=a, id=i, x=0.0, z=0.0, f=0.0, hits=[])
        for a, b in list(self.busy_twin): self.E(a + 0.25, "turn", a=GO_TWIN, f=0.0); self.E(b, "turn", a=GO_TWIN, f=0.0)
        for a, i, who, busy in ((GO_TWIN, 9895, self.twin_holder, self.busy_twin), (NAEL, 9908, self.holder_at, self.busy_boss)):
            t = 5.0
            while t < 136.0:
                if not any(x <= t <= y for x, y in busy): self.E(t, "act", a=a, id=i, x=0.0, z=0.0, f=0.0, on=who(t), hits=[who(t)])
                t += 3.05
        # The tanks: one north of Twintania, one south of Nael; out of the way of hers when they trade.
        cuts = [0.2, *self.swaps, 141.0]
        for a, b in zip(cuts, cuts[1:]):
            for seat, p in ((self.twin_holder(a + 0.1), (0.0, -17.6)), (self.holder_at(a + 0.1), (0.0, 12.6))):
                # (a Raven Dive or Beam on a tank is taken where they are; the Beam with the rest)
                t = a
                for x, y, where, hold in sorted(self.windows) + [(b, b, None, True)]:
                    if isinstance(where, dict): continue
                    beam = any(e["k"] == "act" and e["id"] == 9917 and abs(e["t"] - (y - 0.3)) < 0.01 for e in self.ev)
                    if where is not None and not beam and not (where == self.OUT and hold is True and p[1] > 0) or y < t: continue
                    if min(x, b) > t: self.spot(t, seat, p, min(x, b), hold=True)
                    if where is not None and x < b: self.spot(x, seat, at(where, 90.0 if seat == "T1" else 270.0, 0.8), y, by=y - 0.6, hold=True); t = y
        self.windows.sort(); last, spans = 0.5, []
        for a, b, where, hold in self.windows:
            a = max(a, last)
            if a > last + 0.3: spans.append((last, a, self.IN, False))
            spans.append((a, b, where, hold)); last = max(last, b)
        spans.append((last, 141.0, self.IN, False))
        for a, b, where, hold in spans:
            for seat in NONTANK:
                cuts = sorted((ja, jb) for s2, ja, jb in self.jobs if s2 == seat and ja < b and a < jb); free, start = [], a
                for ja, jb in cuts:
                    if ja > start: free.append((start, ja))
                    start = max(start, jb)
                if start < b: free.append((start, b))
                for fa, fb in free:
                    if fb - fa >= 0.3: self.spot(fa, seat, where[seat] if isinstance(where, dict) else where, fb, by=(fb - 1.2) if hold is True and fb == b else None, hold=bool(hold))
        self.length = 141.0
        self.ev.sort(key=lambda e: e["t"])


TANKS2 = ("T1", "T2")


def actors_adds():
    a = {GO_TWIN: {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0, "HpMillions": 0.81},
         NAEL: {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": False, "First": 0.0, "HpMillions": 1.22, "Add": True, "Pair": True, "Both": True},
         BP: {"Base": 8168, "Name": "Bahamut Prime", "Hidden": False, "First": 0.0}}
    for i in range(1, 7): a[OVI(i)] = {"Base": 8160, "Name": "Oviform", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


# ---------------------------------------------------------------- Golden Bahamut
#
# Nobody survives Teraflare: Phoenix raises them, and Bahamut comes back golden. Then the same three things at closer and closer
# quarters: Morn Afah (all of them on one), Akh Morn (both tanks, one hit more each time), and the exaflares, six lanes over the whole room, all one way, in
# three pairs three seconds apart.
def steps(blasts, t0, t1, start, home):
    """A way through the blasts: [(when, (x, z))], each step a tenth of what they can run in that time; as near home as it goes."""
    dt, pace = 0.25, 1.5; cells = [(x, z) for x in range(-15, 16) for z in range(-15, 16) if x * x + z * z <= 15.5 ** 2]; n = int(round((t1 - t0) / dt))
    near = {c: [(c[0] + i, c[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)] for c in cells}; ok = set(cells)
    hot = [[p for p, t in blasts if t - 0.4 <= t0 + dt * k <= t + 0.45] for k in range(n + 1)]
    cost = {min(cells, key=lambda c: d2(c, start)): 0.0}; back = []
    for k in range(1, n + 1):
        nxt, frm = {}, {}
        for c, v in cost.items():
            for m in near[c]:
                if m not in ok: continue
                w = v + 0.02 * d2(m, home) + (0.05 if m != c else 0.0)
                if w >= nxt.get(m, 1e9) or any(d2(m, p) < 7.0 for p in hot[k]): continue
                nxt[m] = w; frm[m] = c
        if not nxt: return None
        cost = nxt; back.append(frm)
    c = min(cost, key=cost.get); way = [c]
    for frm in reversed(back): c = frm[c]; way.append(c)
    return [(round(t0 + dt * k, 2), (float(p[0]), float(p[1]))) for k, p in enumerate(reversed(way))]


GH = lambda i: f"0.0:GH{i}"; PHX = "0.0:PHX"


class Golden(Pull):
    def stand(self, a, b, tanks=(0.0, -4.0), rest=(0.0, 4.5)):
        for k, seat in enumerate(ALL): self.spot(a, seat, at(tanks if seat in TANKS2 else rest, 60.0 * k, 0.6), b, hold=True)

    def play(self):
        r = self.r; self.busy = [(0.0, 62.5)]
        self.E(0.0, "weather", id=31, d=0.0); self.arena(); self.E(0.0, "hold", v=True, f=0.0)
        self.E(0.0, "spawn", a=BP, x=0.0, z=-24.0, f=180.0, tg=False, hid=False, boss=True); [self.E(0.0, "spawn", a=GH(i), x=0.0, z=0.0, f=180.0, tg=False, hid=True) for i in range(1, 25)]
        # Teraflare, Phoenix, and Bahamut again.
        self.stand(0.0, 60.0, (0.0, 0.0), (0.0, 2.0)); [self.E(3.0, "status", who=s, id=783, d=36.0, par=3783, n="Down for the Count") for s in ALL]
        self.E(16.2, "act", a=BP, id=9961, x=0.0, z=0.0, f=180.0, hits=list(ALL)); self.E(20.0, "ctl", a=BP, c=407, p=[7737, 0, 0, 0])
        self.E(33.0, "spawn", a=PHX, x=0.0, z=0.0, f=180.0, tg=False, hid=False); self.E(41.3, "act", a=PHX, id=9970, x=0.0, z=0.0, f=180.0, hits=[]); self.E(45.5, "gone", a=PHX)
        self.E(45.0, "weather", id=32, d=1.0); self.E(45.0, "octl", a=ARENA_OBJ(7146578), c=413, p=[4, 8, 0, 0])
        self.E(46.6, "put", a=BP, x=0.0, z=0.0, f=0.0, v=True); self.E(46.7, "ctl", a=BP, c=407, p=[7747, 0, 0, 0]); self.E(47.1, "act", a=BP, id=9991, x=0.0, z=0.0, f=0.0, hits=[]); self.E(50.0, "ctl", a=BP, c=407, p=[7747, 0, 0, 0]); self.E(47.6, "status", who=BP, id=1437, d=0.0, par=73, n="Lohs Daih")
        self.E(61.2, "tg", a=BP, v=True)
        def morn(t):
            who = r.choice(NONTANK); self.E(t - 6.0, "cast", a=BP, id=9964, s=5.7, f=0.0, on=who); self.E(t, "act", a=BP, id=9964, x=0.0, z=0.0, f=0.0, on=who, hits=list(ALL)); self.stand(t - 5.0, t + 0.5, (0.0, 3.2), (0.0, 3.2)); self.busy.append((t - 6.2, t + 0.8))
        def akh(t, n):
            self.E(t - 4.0, "cast", a=BP, id=9962, s=3.7, f=0.0, on="T1"); hits = [t] + [t + 2.2 + 1.1 * k for k in range(n - 1)]
            for k, u in enumerate(hits): self.E(u, "act", a=BP, id=9963 if k else 9962, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1", "T2"])
            self.stand(t - 3.5, hits[-1] + 0.5); self.busy.append((t - 4.2, hits[-1] + 0.8))
        def flares(t):
            b = 45.0 * r.randrange(8); lanes = [-20.0, -12.0, -4.0, 4.0, 12.0, 20.0]; r.shuffle(lanes); u, v = along(b), along(b + 90.0); blasts = []
            self.E(t - 4.0, "cast", a=BP, id=9967, s=3.7, f=0.0); self.E(t, "act", a=BP, id=9967, x=0.0, z=0.0, f=0.0, hits=[]); self.busy.append((t - 4.2, t + 0.8))
            for i, off in enumerate(lanes):
                h = GH(1 + i); t1 = t - 4.0 + 2.01 + 3.0 * (i // 2); sx, sz = v[0] * off - u[0] * 20.0, v[1] * off - u[1] * 20.0
                self.E(t1 - 0.1, "put", a=h, x=round(sx, 2), z=round(sz, 2), f=b); self.E(t1, "cast", a=h, id=9968, s=3.7, f=b)
                for k in range(6):
                    when = t1 + (3.97 if k == 0 else 5.58 + 1.476 * (k - 1)); p = (round(sx + u[0] * 8.0 * k, 2), round(sz + u[1] * 8.0 * k, 2)); blasts.append((p, when))
                    if k: self.E(when - 0.35, "put", a=h, x=p[0], z=p[1], f=b)
                    self.E(when, "act", a=h, id=9969 if k else 9968, x=p[0], z=p[1], f=b, hits=[])
            t0 = t - 1.0; way = steps(blasts, t0, t + 15.0, (0.0, 4.0), (0.0, 3.0))
            if not way: self.unclean = 1; return
            for (a, p), (c, _) in zip(way, way[1:]):
                for k, seat in enumerate(ALL): self.spot(a - 0.45, seat, at(p, 45.0 * k, 0.4), c - 0.4, hold=True)      # (it takes them that long to set off)
        for t in (67.2, 122.5, 155.8, 205.5, 256.2): morn(t)
        for t, n in ((73.3, 3), (105.0, 4), (167.9, 5), (217.6, 6)): akh(t, n)
        for t in (85.8, 134.6, 184.3, 235.1): flares(t)
        # The end: one on each of them, and then the rest, again and again.
        self.E(258.3, "cast", a=BP, id=9965, s=9.7, f=0.0)
        for k, t in enumerate((268.3, 270.5, 271.8, 273.1, 274.4, 275.7, 277.0, 278.3)): self.E(t, "act", a=BP, id=9966 if k else 9965, x=0.0, z=0.0, f=0.0, hits=[])
        self.busy.append((256.0, 290.0)); t = 63.5
        while t < 257.0:
            if not any(a <= t <= b for a, b in self.busy): self.E(t, "act", a=BP, id=9936, x=0.0, z=0.0, f=0.0, on="T1", hits=["T1"])
            t += 3.05
        self.length = 280.0
        self.ev.sort(key=lambda e: e["t"])


def actors_golden():
    a = {BP: {"Base": 8168, "Name": "Bahamut Prime", "Hidden": False, "First": 0.0, "HpMillions": 3.75}, PHX: {"Base": 8169, "Name": "Phoenix", "Hidden": False, "First": 33.0}}
    for i in range(1, 25): a[GH(i)] = {"Base": 6358, "Name": "Bahamut Prime", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


PHASES = {"Twintania": (Twintania, actors_tw, TW), "Nael deus Darnus": (Nael, actors_nael, NAEL),
          "Bahamut Prime": (Baha, actors_bp, BP), "Quickmarch Trio": (Quickmarch, actors_qm, BP),
          "Blackfire Trio": (Blackfire, actors_bf, BP),
          "Fellruin Trio": (Fellruin, actors_fr, BP),
          "Heavensfall Trio": (Heavensfall, actors_hf, BP),
          "Tenstrike Trio": (Tenstrike, actors_ts, BP),
          "Grand Octet": (Octet, actors_go, BP),
          "Twintania and Nael": (Adds, actors_adds, GO_TWIN), "Golden Bahamut": (Golden, actors_golden, BP)}
KILLED = {"Twintania and Nael", "Golden Bahamut"}      # over when they are down


POPS = 0x4002B      # spawned unseen, shown by the pop-in control (36)


def pop_ins(variant):
    """Who the game keeps unseen until it needs them. The recordings only say an actor was there: the dragons
    (their pop-in control is in every recorded pull), and Nael's copies and Nael herself coming in, who show as
    their attack goes off. The copies go again once their last one has."""
    actors, ev = variant["Actors"], variant["Events"]
    add = []
    for e in ev:
        if e["k"] != "spawn": continue
        base = actors[e["a"]]["Base"]
        if 8163 <= base <= 8167:
            e["df"] = POPS
        elif base == 8162 or base == 8161 and e.get("hid"):
            acts = [x["t"] for x in ev if x["k"] == "act" and x.get("a") == e["a"]]
            if not acts: continue
            e["df"] = POPS
            add.append({"t": round(min(acts) - 0.02, 2), "k": "ctl", "a": e["a"], "c": 36, "p": [0, 0, 0, 0]})
            if base == 8162 and not any(x["k"] == "gone" and x.get("a") == e["a"] for x in ev):
                add.append({"t": round(max(acts) + 2.4, 2), "k": "gone", "a": e["a"]})
    ev.extend(add)
    ev.sort(key=lambda e: e["t"])


def main():
    path = sys.argv[1]
    only = sys.argv[2:] or list(PHASES)
    d = json.load(gzip.open(path))
    for name in PHASES:
        if not any(g["Name"] == name for g in d["Segments"]): d["Segments"].append({"Name": name, "Start": 0.0, "Variants": []})
    for n_seg, seg in enumerate(d["Segments"]):
        if seg["Name"] not in PHASES or seg["Name"] not in only: continue
        cls, actors, boss = PHASES[seg["Name"]]
        variants = []
        for n in range(40):
            # (dealt again if somebody would have no clean way through)
            for again in range(200):
                p = cls(random.Random(7000 + 100 * n_seg + n + 100000 * again))
                p.play()
                if not getattr(p, "unclean", 0): break
            variants.append({"Source": f"written/{seg['Name'].lower().replace(' ', '-')}/{n}", "Boss": boss, "End": p.length, "Length": p.length,
                             "BossLost": 0.0, "Killed": seg["Name"] in KILLED, "Whole": True, "Actors": actors(), "Events": p.ev, "Pushes": p.pushes, "Ends": p.ends})
        # Two of Heavensfall's put a Hypernova's fire on somebody's own place between the cones: left out.
        variants = [v for v in variants if v["Source"] not in ("written/heavensfall-trio/9", "written/heavensfall-trio/36")]
        for v in variants: pop_ins(v)
        seg["Variants"] = variants
        print(f"{seg['Name']}: {len(variants)} written pulls")
    a = d["Actions"]
    d["End"] = round(sum(g["Variants"][0]["Length"] for g in d["Segments"]), 2)
    # Those no recording has.
    def info(i, name, shape, percent=100.0, **more): a[str(i)] = {"Name": name, "Seen": 0, "Percent": percent, "TankPercent": percent, "Angle": 180.0, "Far": 60.0, "Near": 0.0, "Most": 8, "Auto": False, "CastType": 2, **shape, **more}
    ring = lambda r, c: {"Kind": "circle", "Centre": c, "Radius": r}
    info(9914, "Megaflare", ring(80.0, "caster")); info(9907, "Twin Fury", ring(80.0, "caster"), 400.0); info(9924, "White Fury", ring(80.0, "caster"), 400.0)
    info(9961, "Teraflare", ring(80.0, "caster"), ToOne=True); info(9970, "Flames of Rebirth", {"Kind": "none"}, 0.0, Fills=True); info(9991, "", {"Kind": "none"}, 0.0)
    info(9964, "Morn Afah", ring(4.0, "target"), Split=True); info(9962, "Akh Morn", ring(4.0, "target"), Split=True, Most=2); info(9963, "Akh Morn", ring(4.0, "target"), Split=True, Most=2)
    info(9967, "Exaflare", {"Kind": "none"}, 0.0); info(9968, "Exaflare", ring(6.0, "caster"), 400.0, Most=0); info(9969, "Exaflare", ring(6.0, "caster"), 400.0, Most=0)
    info(9965, "Morn Afah (enrage)", ring(80.0, "caster"), 400.0); info(9966, "Morn Afah (enrage)", ring(80.0, "caster"), 400.0)
    # Plummet goes the way its tank holds the boss: aimed at them.
    a["9896"]["AimFirst"] = True
    # Fireball is a stack: its damage shared by everyone in it.
    a["9900"]["Split"] = True
    # Twisters catch whoever is still on one a moment after it drops.
    d["Puddles"]["2001168"] = {"Radius": 1.4, "Action": 9899, "Alone": True, "Arm": 0.45}
    a["9899"]["Percent"] = max(a["9899"].get("Percent", 0.0), 139.0)
    # Chain Lightning's explosion goes off round its player, not on them.
    a["9928"]["Spares"] = True
    # Deathstorm does a sliver of damage (so it shows who it caught).
    a["9929"]["Percent"] = max(a["9929"].get("Percent", 0.0), 1.0)
    a["9897"]["SwapAfter"] = True
    # What each does in points, before armour and mitigation (the recordings' shares of health, on the scale the savage
    # fights use); those left out kill whoever is in them. Then weakened where they come too close together to be healed.
    for i, k in {9895: 110, 9896: 300, 9900: 650, 9897: 640, 9901: 25, 9903: 45, 9912: 220, 9920: 170, 9921: 520, 9909: 95, 9908: 110, 9927: 40, 9926: 40, 9925: 80,
                 9917: 190, 9918: 80, 9910: 640, 9919: 25, 9937: 220, 9938: 60, 9939: 220, 9936: 110, 9940: 300, 9941: 640, 9948: 180, 9950: 190, 9946: 180, 9943: 400, 9944: 330,
                 9951: 60, 9942: 230, 9905: 110, 9914: 260, 9961: 1, 9964: 1350, 9962: 750, 9963: 260, 9968: 900, 9969: 900}.items(): a[str(i)]["Base"] = float(k * 1000)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "savage"))
    from build import bearable
    for i, left in bearable([v for s in d["Segments"] for v in s["Variants"]], a).items():
        if left < 0.995: a[i]["Base"] = float(round(a[i]["Base"] * left)); print(f"  weakened to be healable: {a[i]['Name'] or 'its swings'} {left:.0%}")
    # One of these is for one person: a second in the same moment is ten times worse.
    for s in d["Segments"]:
        for v in s["Variants"]:
            for e in v["Events"]:
                if e["k"] == "act" and e["id"] in (9920, 9948, 9946) and v["Source"].startswith("written/"): e["one"] = True; e["vuln"] = 1.5
    # What each puddle does to whoever is in it: the fire and the void burn on for fifteen seconds after, the Earth
    # Shaker's mud only while they are in it, and slows them. (How hard they burn isn't in the recordings: a guess.)
    d["Auras"]["2001150"] = {"Status": 250, "Radius": 5.0, "Lasts": 15.0, "Tick": 12.0}
    d["Auras"]["2003393"] = {"Status": 642, "Radius": 5.0, "Lasts": 15.0, "Tick": 12.0}
    d["Auras"]["2004579"] = {"Status": 287, "Radius": 5.0, "Tick": 25.0, "Also": 67, "AlsoParam": 50}
    # As wide as the game draws them (too few of the recordings' hits were at the edge to tell).
    for i, wide in ((9917, 4.0), (9948, 5.0), (9949, 6.0)): a[str(i)]["Radius"] = wide
    # Raven Dive and Tempest Wing's burst throw everyone in them but the player they are on, all the way to the wall.
    d["KnockOff"] = sorted({*(d.get("KnockOff") or []), 9918, 9944})
    a["9944"].update(Kind="circle", Centre="target", Radius=5.0, Spares=True, Most=0, Percent=60.0, TankPercent=40.0)
    # Bahamut's Favor strengthens the two dragons and hurts nobody.
    a["9960"]["Kind"] = "none"
    # A tower nobody stands in goes off on the whole room (Megaflare Strike).
    d["Soaks"]["9951"] = {"Count": 1, "Unsoaked": 300.0, "Fail": 9952}
    # Heavensfall throws everyone out from the middle.
    d["Knockbacks"]["9912"] = {"Distance": 11.0, "From": "caster", "Delay": 0.3}
    # Meteor Stream's helper lands where it hits.
    if d.get("Strat") is None:
        d["Strat"] = {"TankFacing": 0.0}
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as z: z.write(json.dumps(d, separators=(",", ":")).encode())


if __name__ == "__main__":
    main()
