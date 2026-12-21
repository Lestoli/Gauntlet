"""The Unending Coil of Bahamut, written out by hand as a fight script, phase by phase.

Nothing here is copied from a recorded pull: no positions of the boss, the party or anything that
follows them, and no recorded targets. The recordings were only read to learn which attacks there
are, what shape they are, roughly when they go off and what the game picks at random. Each pull's
randomness is rolled here, many times over, and each run of the simulator plays one of those rolls.

Where the party stands is the static's strat, as Anthony described it (see each phase).

usage: ucob_script.py <ucob.json>   (replaces the written phases' pulls in place)
"""
import json, math, random, sys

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

    def E(self, t, k, **f):
        e = {"t": round(t, 2), "k": k}
        e.update({a: b for a, b in f.items() if b is not None})
        self.ev.append(e)

    def spot(self, t, seat, p, until, by=None, hold=False):
        self.E(t, "spot", who=seat, x=round(p[0], 2), z=round(p[1], 2), d=round(until - t, 2),
               s=round(by - t, 2) if by is not None else None, rel=1 if hold else None)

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
#   - (Not given: who baits Liquid Hell's chasing puddles is whoever the game picks, and they run them
#     along the edge on the side away from the party and the neurolinks.)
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
                self.E(t, "act", a=TW, id=9895, x=b[0], z=b[1], f=fc, on="MT", hits=[holder_at(t)])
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
        for seat, way in (("T1", 30.0), ("T2", -30.0)):
            if seat in self.busy(tc + 2.0): continue
            self.spot(tc + 1.8, seat, at(boss, (face + way) % 360.0, 6.5), tc + 8.6, hold=True)

    def fireball(self, ti, ta, pool=NONTANK, tank=True):
        target = self.r.choice(pool)
        self.E(ti, "icon", who=target, id=117)
        self.E(ta, "act", a=TW, id=9900, x=0.0, z=0.0, f=0.0, on=target, hits=[target])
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

    def liquid_hell(self, t0, arc):
        """Five drops 1.15s apart on one player, each leaving a burning puddle where it landed. The target
        runs them along the edge, 15 degrees a drop."""
        r = self.r
        options = [s for s in NONTANK if s not in self.busy(t0) and s not in self.busy(t0 + 6.0)]
        target = r.choice(options)
        self.jobs.append((target, t0 - 3.0, t0 + 5.5))
        for k in range(5):
            t = t0 + 1.15 * k
            self.spot(t - (3.0 if k == 0 else 1.15), target, at((0.0, 0.0), (arc + 15.0 * k) % 360.0, 17.5), t + 0.4, by=t - 0.2)
            key = f"0.0:F{int(t0)}_{k}"
            self.E(t, "mark", a=key, who=target)
            self.E(t, "act", a=TW, id=9901, x=0.0, z=0.0, f=0.0, on=target, hits=[target])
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
            self.E(hatch_at[i] + 9.9, "ctl", a=o, c=39, p=[0, 0, 0, 0])
            self.E(hatch_at[i] + 11.5, "gone", a=o)
        return targets

    def holder_at(self, t):
        swaps = getattr(self, "swaps", [])
        n = sum(1 for s in swaps if s + 0.6 <= t)
        return "T1" if n % 2 == 0 else "T2"

    def play(self):
        r = self.r
        self.swaps = [20.49 + 3.99, 58.42 + 3.99, 107.75 + 3.99]
        self.jobs = []          # (seat, from, to): a player busy with something of their own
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
        for i in range(1, 9): self.E(0.0, "spawn", a=RAG(i), x=0.0, z=-15.0, f=180.0, tg=False, hid=True, model=0, anim=[0, 0])
        self.E(0.91, "octl", a=ARENA_OBJ(7109960), c=413, p=[4, 8, 0, 0])
        # Tanked on waymark 1 facing north, then dragged to each next neurolink spot facing out.
        self.E(0.0, "hold", f=0.0, v=True)
        self.E(0.3, "walk", a=TW, x=WM[1][0], z=WM[1][1], f=0.0, s=6.0)
        self.E(self.move2, "walk", a=TW, x=WM[2][0], z=WM[2][1], f=240.0, s=4.0)
        self.E(self.move2, "hold", f=240.0, v=True)
        self.E(self.move3, "walk", a=TW, x=WM[3][0], z=WM[3][1], f=120.0, s=4.0)
        self.E(self.move3, "hold", f=120.0, v=True)

        self.plummet(7.07)
        self.twister(11.21 + g0)
        self.fireball(11.11 + g0, 16.38 + g0)
        self.death_sentence(20.49 + g0)
        self.plummet(27.73 + g1)
        self.neurolink(30.09 + g1, 1)
        self.liquid_hell(38.38 + g1, 90.0)
        self.generate(44.14 + g1, 1, [51.67 + g1], first=True)
        self.liquid_hell(50.59 + g1, 100.0)
        self.death_sentence(58.42 + g2)
        self.generate(66.49 + g2, 1, [74.06 + g2])
        self.twister(70.75 + g2)
        self.neurolink(75.11 + g3, 2)
        self.liquid_hell(83.36 + g3, 285.0)
        self.generate(89.17 + g3, 2, [96.79 + g3, 96.99 + g3])
        self.liquid_hell(95.61 + g3, 40.0)
        self.fireball(95.32 + g3, 102.59 + g3, DPS, tank=False)
        self.death_sentence(107.75 + g4)
        self.plummet(117.82 + g4)
        self.generate(118.94 + g5, 2, [124.90 + g5, 125.10 + g5])
        self.twister(123.12 + g5)
        if r.random() < 0.6: self.plummet(131.51 + g5)
        self.liquid_hell(132.63 + g5, 285.0)
        self.generate(138.44 + g5, 2, None)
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
            self.spot(hf + 1.0, seat, at((0.0, 0.0), 45.0 * k, 18.0), hf + 12.4, by=hf + 4.5)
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
        self.length = round(hf + 16.2, 2)
        self.ev.sort(key=lambda e: e["t"])


def actors_tw():
    a = {TW: {"Base": 8159, "Name": "Twintania", "Hidden": False, "First": 0.0, "HpMillions": 1.88}}
    for i in range(1, 9): a[RAG(i)] = {"Base": 6358, "Name": "Ragnarok", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 0.022}
    for i in range(1, 5): a[GEM(i)] = {"Base": 8162, "Name": "Nael Geminus", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.706}
    a[NAEL0] = {"Base": 8161, "Name": "Nael deus Darnus", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.706}
    for i in range(1, 12): a[OVI(i)] = {"Base": 8160, "Name": "Oviform", "Hidden": True, "First": 0.0, "Radius": 0.0, "HpMillions": 1.948}
    return a


PHASES = {"Twintania": (Twintania, actors_tw, TW)}


def main():
    path = sys.argv[1]
    only = sys.argv[2:] or list(PHASES)
    d = json.load(open(path))
    for n_seg, seg in enumerate(d["Segments"]):
        if seg["Name"] not in PHASES or seg["Name"] not in only: continue
        cls, actors, boss = PHASES[seg["Name"]]
        variants = []
        for n in range(40):
            p = cls(random.Random(7000 + 100 * n_seg + n))
            p.play()
            variants.append({"Source": f"written/{seg['Name'].lower().replace(' ', '-')}/{n}", "Boss": boss, "End": p.length, "Length": p.length,
                             "BossLost": 0.0, "Killed": False, "Whole": True, "Actors": actors(), "Events": p.ev})
        seg["Variants"] = variants
        print(f"{seg['Name']}: {len(variants)} written pulls")
    a = d["Actions"]
    # Plummet goes the way its tank holds the boss: aimed at them.
    a["9896"]["AimFirst"] = True
    # Fireball is a stack: its damage shared by everyone in it.
    a["9900"]["Split"] = True
    # Twisters catch whoever is still on one a moment after it drops.
    d["Puddles"]["2001168"] = {"Radius": 1.4, "Action": 9899, "Alone": True, "Arm": 0.45}
    a["9899"]["Percent"] = max(a["9899"].get("Percent", 0.0), 139.0)
    # Heavensfall throws everyone out from the middle.
    d["Knockbacks"]["9912"] = {"Distance": 11.0, "From": "caster", "Delay": 0.3}
    # Meteor Stream's helper lands where it hits.
    if d.get("Strat") is None:
        d["Strat"] = {"TankFacing": 0.0}
    json.dump(d, open(path, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
