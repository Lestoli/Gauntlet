"""Chaos and Exdeath (P3 of Dancing Mad), written out as a fight script.

As in dmu_script: the recordings were read for which attacks there are, their shapes and when they go off.
Who gets what, where the orbs are, which way Kefka turns, which holes fire and so on are rolled here.
The party plays the static's strat: the wind orb is north (tank limit break on Vacuum Wave, two tethers on
one player in the short black hole sets).

"Rel" spots below are x east, z south as seen with the wind orb due north (0, -14).
"""
import math, random

SUP = ["T1", "T2", "H1", "H2"]
DPS = ["D1", "D2", "D3", "D4"]
ALL = SUP + DPS
C = 100.0
KEF, EXD, CHA, IMG = "2.0:K", "2.0:X", "2.0:C", "2.0:G"
OLD = "2.0:K2"
def H(i): return f"2.0:H{i}"
def CL(i): return f"2.0:L{i}"
def HO(w, i): return f"2.0:B{w}{i}"
FIRE, WATER, WIND = 2015290, 2015291, 2015292
LAYOUT = {(1, -1): 12327013, (1, 1): 12327014, (-1, 1): 12327015, (-1, -1): 12327016}   # by the corner (x, z) it is in
SELF = 0x40000000      # stands for the object's own id: the simulator puts this run's in
ENTROPY, FLUID, HEAD, TAIL = 1600, 1601, 1602, 1603
CRUST, FIRST, SECOND, THIRD, ACCRETION = 5454, 3004, 3005, 3006, 1604
RUN = 6.2
HEALTH = 27.0      # each; really 37.553, which takes more than a party of bots does


def direction(deg):
    """Compass degrees (0 north, 90 east) to x, z."""
    a = math.radians(deg)
    return math.sin(a), -math.cos(a)


def rot(p, deg):
    a = math.radians(deg)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


def line_gap(a, b, p):
    """How far p is from the line from a through b (only ahead of a)."""
    d = (b[0] - a[0], b[1] - a[1]); n = math.hypot(*d)
    q = (p[0] - a[0], p[1] - a[1])
    if (q[0] * d[0] + q[1] * d[1]) < 0: return math.hypot(*q)
    return abs(q[0] * d[1] - q[1] * d[0]) / n


class Pull3:
    def __init__(self, rng, fixtures):
        self.r, self.ev, self.fix, self.h = rng, [], fixtures, 0

    def E(self, t, k, **f):
        e = {"t": round(t, 2), "k": k}
        e.update({a: b for a, b in f.items() if b is not None})
        self.ev.append(e)

    def cast(self, t, a, aid, s, f=0.0, **k): self.E(t, "cast", a=a, id=aid, s=s, f=f, **k)
    def act(self, t, a, aid, f=0.0, **k): self.E(t, "act", a=a, id=aid, x=0.0, z=0.0, f=round(f % 360, 1), **k)

    def helper(self):
        self.h = self.h % 24 + 1
        return H(self.h)

    def blast(self, t, aid, x=None, z=None, on=None, seat=None, f=180.0, **k):
        """From a hidden caster put on a spot (or a player) just before."""
        h = self.helper()
        if seat: self.E(t - 0.06, "put", a=h, x=C, z=C, f=f, at=seat)
        else: self.E(t - 0.2, "put", a=h, x=round(C + x, 2), z=round(C + z, 2), f=round(f % 360, 1))
        self.act(t, h, aid, f=f, on=on, **k)

    def spot(self, t, seat, p, until, by=None, at=None, f=None, v=None):
        self.E(t, "spot", who=seat, x=round(C + p[0], 2), z=round(C + p[1], 2), d=round(until - t, 2), rel=1,
               s=round(by - t, 2) if by is not None else None, at=at, f=f, v=v)

    def go(self, t, seats, until, by=None, at=None, v=None):
        """seats: seat -> where."""
        for s, p in seats.items(): self.spot(t, s, p, until, by, at, v=v)

    def walk(self, t, a, p, s=6.0, f=0.0): self.E(t, "walk", a=a, x=round(C + p[0], 2), z=round(C + p[1], 2), s=s, f=round(f % 360, 1))

    # ---- the phase
    def play(self):
        r = self.r
        self.opening()
        self.orbs()
        self.limit_cut()
        self.earthquake()
        self.moles()
        self.ev.sort(key=lambda e: e["t"])

    def opening(self):
        r = self.r
        self.E(0.0, "spawn", a=OLD, x=C, z=C, f=180.0, tg=False, hid=False)
        self.E(0.02, "ctl", a=OLD, c=407, p=[7737, 0, 0, 0]); self.E(0.94, "gone", a=OLD)
        self.E(0.0, "spawn", a=KEF, x=C, z=C, f=180.0, tg=False, hid=False, anim=[0, 0])
        for i in range(1, 25): self.E(0.0, "spawn", a=H(i), x=C, z=C, f=180.0, tg=False, hid=True)
        self.E(0.0, "weather", id=79, d=0.0)
        for oid, x, z, y, lay in self.fix:
            self.E(0.0, "obj", a=f"2.0:O{lay}", id=oid, x=x, z=z, y=y, lay=lay, ev=2147710418, tl=4, tgt=5, rot=32767)
        self.E(0.76, "ctl", a=KEF, c=407, p=[7747, 0, 0, 0])
        # Close in for Aero III Assault, which throws everyone out from him.
        for i, s in enumerate(ALL): self.spot(0.3, s, tuple(2.5 * v for v in direction(45 * i)), 6.8)
        self.cast(2.86, KEF, 50167, 2.7, 180.0)
        self.act(5.88, KEF, 50167, 180.0, on="D1", hits=list(ALL), gives=[[s, 774, 0.0, 3783] for s in ALL])
        self.E(6.65, "map", i=0, val=67109376)
        self.E(6.65, "weather", id=174, d=0.0)
        self.E(10.62, "ctl", a=KEF, c=407, p=[3218, 0, 0, 0])
        for s in ALL: self.E(39.17, "unstatus", who=s, id=774)
        self.cast(39.47, KEF, 47842, 3.7, 180.0)
        self.E(39.62, "spawn", a=IMG, x=C, z=52.5, f=180.0, tg=False, hid=False, anim=[0, 0])
        self.act(43.42, KEF, 47842, 180.0, on=KEF)
        self.E(43.83, "spawn", a=EXD, x=C + 8, z=C, f=180.0, tg=False, hid=False, anim=[0, 0], list=True)
        self.E(43.83, "spawn", a=CHA, x=C - 8, z=C, f=180.0, tg=False, hid=False, anim=[0, 0], list=True)
        for a in (CHA, EXD):
            self.E(44.43, "ctl", a=a, c=407, p=[7747, 0, 0, 0])
            self.E(46.59, "tg", a=a, v=True)
        self.E(46.59, "ctl", a=KEF, c=407, p=[7737, 0, 0, 0])
        self.E(48.65, "put", a=KEF, x=C, z=90.0, f=180.0)
        self.E(48.72, "ctl", a=KEF, c=407, p=[7747, 0, 0, 0])
        # The Decisive Battle: the four nearest Chaos and the four nearest Exdeath, each half by its own boss.
        self.decisive(46.72, 1, (-8.0, 0.0), (8.0, 0.0), 40.0)
        self.cast(50.88, KEF, 50516, 2.7, 180.0)
        self.act(53.87, KEF, 50516, 180.0, on=KEF)
        self.E(54.67, "ctl", a=KEF, c=63, p=[4, 0, 0, 0])
        # Both bosses together in the middle.
        self.walk(52.8, CHA, (-1.0, 0.0), 3.0, 90.0)
        self.walk(52.8, EXD, (1.0, 0.0), 3.0, 270.0)
        ring = {"T1": (5, 0), "T2": (-5, 0), "D1": (-2, 5), "D2": (2, 5), "H1": (-4, 4), "H2": (4, 4), "D3": (-3, -6), "D4": (3, -6)}
        self.go(52.0, ring, 72.5)

    def decisive(self, t, deal, chaos, exdeath, start):
        west = {"T1": (-3.5, 0), "D1": (-1.5, 3.5), "D2": (-1.5, -3.5), "H2": (-3, 5)}
        east = {"T2": (3.5, 0), "D3": (2.5, 4.5), "D4": (2.5, -4.5), "H1": (4, 4.5)}
        for s, o in west.items(): self.spot(start, s, (chaos[0] + o[0], chaos[1] + o[1]), t + 4.0)
        for s, o in east.items(): self.spot(start, s, (exdeath[0] + o[0], exdeath[1] + o[1]), t + 4.0)
        self.cast(t, CHA, 49890, 2.7, 180.0)
        self.cast(t, EXD, 49891, 2.7, 180.0)
        self.act(t + 2.99, CHA, 49890, 180.0, on=CHA)
        self.act(t + 2.99, EXD, 49891, 180.0, on=EXD)
        self.E(t + 2.99, "status", who=CHA, id=4193, d=0.0, n="Epic Villain")
        self.E(t + 2.99, "status", who=EXD, id=4195, d=0.0, n="Fated Villain")
        for s in west: self.E(t + 2.99, "status", who=s, id=4192, d=0.0, n="Epic Hero", deal=deal)
        for s in east: self.E(t + 2.99, "status", who=s, id=4194, d=0.0, n="Fated Hero", deal=deal)

    def orbs(self):
        r = self.r
        north = r.choice([45.0, 135.0, 225.0, 315.0])
        W = lambda p: rot(p, north)
        self.W, self.north = W, north
        short = r.choice([ENTROPY, FLUID])
        long = FLUID if short == ENTROPY else ENTROPY
        side = {short: r.choice([1, -1])}
        side[long] = -side[short]
        # Bowels of Agony: a support and a damage dealer each get Entropy and Dynamic Fluid, everyone a wind.
        s1, s2 = r.sample(SUP, 2); d1, d2 = r.sample(DPS, 2)
        who = {ENTROPY: (s1, d1), FLUID: (s2, d2)}
        self.wind = {s: r.choice([HEAD, TAIL]) for s in ALL}
        self.cast(64.1, CHA, 47858, 4.7, 90.0)
        self.act(69.04, CHA, 47858, 90.0, on="H2", hits=list(ALL))
        for s in ALL: self.E(69.04, "status", who=s, id=self.wind[s], d=68.0, n="Headwind" if self.wind[s] == HEAD else "Tailwind")
        for kind in (ENTROPY, FLUID):
            for s in who[kind]: self.E(69.04, "status", who=s, id=kind, d=19.1 if kind == short else 46.0, n="Entropy" if kind == ENTROPY else "Dynamic Fluid")
        orb = {ENTROPY: FIRE, FLUID: WATER}
        for oid, p in ((orb[short], (14.0 * side[short], 0.0)), (orb[long], (14.0 * side[long], 0.0)), (WIND, (0.0, -14.0))):
            x, z = W(p)
            face = math.degrees(math.atan2(-x, z)) % 360          # looking in at the middle
            self.E(69.22, "obj", a=f"2.0:Orb{oid}", id=oid, x=round(C + x, 2), z=round(C + z, 2), y=0.0, lay=LAYOUT[(1 if x > 0 else -1, 1 if z > 0 else -1)], ev=2147710418, tl=0, tgt=5,
                   rot=int(((180.0 - face) % 360.0 + 180.0) % 360.0 / 360.0 * 65535) or 1)

        # Chaos to the wind orb, facing it; Exdeath stays in the middle for his big Thunder III.
        self.walk(75.2, CHA, W((0.0, -10.3)), 6.0, north)
        self.walk(75.2, EXD, (0.0, 0.0), 3.0, 0.0)
        near = {"T1": (0, -17.5), "T2": (0, -5.0), "D1": (-4.0, -12.5), "D2": (4.0, -12.5), "H1": (-2.0, -15.5), "H2": (2.0, -15.5)}
        # Everything the two halves do for an element going off. Fire: supports left (looking in), damage dealers
        # right, so the two blasts don't cross; water: all on one spot, inside each other's rings.
        def group(kind):
            if kind == ENTROPY:
                left = {"T1": (3.6, -17.3), "T2": (3.9, -16.6), "H1": (3.2, -16.6), "H2": (3.5, -16.0)}
                right = {"D1": (-3.5, -17.0), "D2": (-3.5, -16.2)}
                return {**left, **right}
            return {s: (0.4 * math.cos(i), -17.0 + 0.4 * math.sin(i)) for i, s in enumerate(("T1", "T2", "H1", "H2", "D1", "D2"))}
        # The two ranged bait the orb that is about to go off, either side of it.
        def bait(kind): return {"D3": (15.5 * side[kind], 8.0), "D4": (15.5 * side[kind], -7.0)}
        turn = lambda d: {s: W(p) for s, p in d.items()}
        self.go(72.5, turn(near), 82.0)
        self.go(72.5, turn(bait(short)), 90.4, by=87.4)
        self.go(82.0, turn(group(short)), 90.4, by=87.2)
        self.E(81.12, "map", i=34, val=131073)
        for s in ALL:
            self.E(81.12, "unstatus", who=s, id=4192)
            self.E(81.12, "unstatus", who=s, id=4194)
        self.E(81.12, "unstatus", who=CHA, id=4193)
        self.E(81.12, "unstatus", who=EXD, id=4195)
        self.cast(81.25, EXD, 47890, 6.7)
        self.E(81.25, "tether", a=EXD, b=IMG, id=64, d=7.07)
        self.act(88.32, EXD, 47890)
        def element(t, kind):
            for s in who[kind]:
                hits = [s] if s in ("D3", "D4") else SUP if s in SUP else ["D1", "D2"]
                if kind == FLUID: hits = []
                self.blast(t, 47859 if kind == ENTROPY else 47862, seat=s, on=s, hits=hits, gives=[[s, 2941, 3.96, 0]])
            # The orb answers on the two nearest: rings from the fire orb, blasts that throw from the water orb.
            x, z = W((14.0 * side[kind], 0.0))
            for s in ("D4", "D3"):
                self.blast(t + 1.04, 47860 if kind == ENTROPY else 47861, x, z, on=s, hits=[] if kind == ENTROPY else [s], gives=[[s, 2941, 3.96, 0]])
            self.E(t + 0.95, "octl", a=f"2.0:Orb{orb[kind]}", c=607, p=[SELF, 1, 0, 100])
        element(88.2, short)
        self.E(92.32, "map", i=34, val=524292)

        # Thunder III on whoever is nearest Exdeath, twice: the off tank, then the main tank steps in for him.
        keep = {"H1": (-2.0, -16.5), "H2": (2.0, -16.5), "D1": (-4.5, -12.0), "D2": (4.5, -12.0)}
        self.go(90.4, turn(keep), 105.5)
        self.go(90.4, turn(bait(long)), 105.5, by=100.0)
        self.thunder(92.43, 97.45, (0.0, 0.0), {"T2": W((0, -2.0)), "T1": W((0, -9.0))}, {"T1": W((0, -2.0)), "T2": W((0, -16.0))})
        self.walk(101.2, EXD, W((0.0, -10.6)), 6.0, north)
        self.spot(101.0, "T1", W((0.0, -16.5)), 105.5)

        # Longitudinal (front and back first) or Latitudinal (sides first) Implosion, Chaos facing the wind orb.
        self.act(103.13, KEF, 50517, 180.0, on=KEF)
        self.E(103.93, "ctl", a=KEF, c=63, p=[0, 0, 0, 0])
        self.cast(105.27, KEF, 49878, 3.6, 180.0)
        self.act(109.17, KEF, 49878, 180.0, on=KEF)
        lat = r.random() < 0.5
        self.implosion(105.36, lat, north)
        inline = {s: (1.6 if s in SUP else -1.6, -16.0) for s in ("T1", "T2", "H1", "H2", "D1", "D2")}
        beside = {s: (6.3 if s in SUP else -6.3, -14.0) for s in inline}
        l = side[long]
        first, second = (inline, beside) if lat else (beside, inline)
        rin, rside = {"D3": (5.5 * l, 0.8), "D4": (7.0 * l, 0.0)}, {"D3": (15.0 * l, 0.5), "D4": (14.5 * l, -4.5)}
        first, second = {**first, **(rin if lat else rside)}, {**second, **(rside if lat else rin)}
        self.go(105.5, turn(first), 111.25, by=109.8)
        self.go(111.25, turn(second), 113.15)
        self.go(113.15, turn({**group(long), **bait(long)}), 117.3)
        self.E(114.32, "ctl", a=KEF, c=62, p=[0, 1, 0, 0])
        element(115.12 if long == ENTROPY else 115.6, long)
        self.link(138.75)

        # Umbra Smash jumps to whoever is furthest from Chaos: D3 baits it far out, then runs back in.
        wait = {s: (0.5 * math.cos(i * 0.9), -5.0 + 0.5 * math.sin(i * 0.9)) for i, s in enumerate(ALL)}
        self.go(117.3, turn({s: p for s, p in wait.items() if s != "D3"}), 134.65, by=123.5)
        self.spot(117.3, "D3", W((0.0, 18.0)), 125.65, by=124.6)
        self.spot(125.65, "D3", W(wait["D3"]), 134.65)
        self.E(125.45, "mark", a="umbra", who="far", b=CHA)
        self.cast(125.49, CHA, 47872, 4.7, north + 180.0)
        self.E(130.51, "act", a=CHA, id=47872, x=0.0, z=0.0, f=(north + 180.0) % 360, at="mark:umbra", hits=list(ALL))
        self.E(130.55, "put", a=CHA, x=C, z=C, f=(north + 180) % 360, at="mark:umbra", v=True, s=1.45)
        # Vacuum Wave: Headwind looking away from Exdeath, Tailwind at him, under the tank limit break.
        self.cast(125.6, EXD, 47891, 7.7, north + 180.0)
        self.E(124.5, "lbfull")
        self.E(131.3, "lb")
        for n in range(8):
            for s in ALL: self.E(132.9 + 0.22 * n, "face", who=s, f=(north + (180.0 if self.wind[s] == HEAD else 0.0)) % 360)
        self.act(133.55, EXD, 47891, north + 180.0, on="T1", hits=list(ALL))
        for s in ALL:
            self.E(134.9, "unstatus", who=s, id=HEAD)
            self.E(134.9, "unstatus", who=s, id=TAIL)
        # Every wind taken off is a two-person stack from the wind orb: all eight on one spot, so everyone shares all of them.
        self.go(134.7, turn({s: (0.6 * math.cos(i * 0.8), 4.6 + 0.6 * math.sin(i * 0.8)) for i, s in enumerate(ALL)}), 138.3)
        x, z = W((0.0, -14.0))
        self.E(137.32, "octl", a=f"2.0:Orb{WIND}", c=607, p=[SELF, 1, 0, 100])
        for s in ALL: self.blast(137.4, 47864, x, z, on=s, hits=list(ALL), gives=[[q, 1052, 0.96, 0] for q in ALL])

    def link(self, t):
        """Aetherlink: the two bosses' health evened out."""
        self.act(t, CHA, 49892, on=CHA)
        self.act(t, EXD, 49893, on=EXD)

    def implosion(self, t, lat, face):
        self.cast(t, CHA, 47870 if lat else 47869, 4.7, face)
        self.act(t + 4.95, CHA, 47870 if lat else 47869, face, on=CHA)
        for i, (at, off) in enumerate(((t + 5.72, 90.0 if lat else 0.0), (t + 7.68, 0.0 if lat else 90.0))):
            for back in (0.0, 180.0):
                h = self.helper()
                self.E(at - 0.08, "put", a=h, x=C, z=C, f=round((face + off + back) % 360, 1), at=CHA)
                self.act(at, h, 47871, face + off + back, hits=[])

    def thunder(self, t, hit, at, first, second, moved=None):
        """Two busters on whoever is nearest Exdeath; the tanks change places between them."""
        self.cast(t, EXD, 47881, 4.7)
        self.act(t + 4.95, EXD, 47881, on=EXD)
        self.go(moved or t - 1.9, first, hit + 0.2, by=None if moved else hit - 0.8)
        self.go(hit + 0.2, second, hit + 3.6)
        for n in (0, 1):
            on = "T2" if (list(first)[0] == "T2") == (n == 0) else "T1"
            h = self.helper()
            self.E(hit + 3.07 * n - 0.08, "put", a=h, x=C, z=C, f=0.0, at=EXD)
            self.act(hit + 3.07 * n, h, 47884, on=on, hits=[on], gives=[[on, 2998, 3.96, 0]])

    def limit_cut(self):
        r = self.r
        first, way = 45.0 * r.randrange(8), r.choice([1, -1])      # where Kefka first dashes from; 1 clockwise
        for n in range(8):
            t = 125.79 + 2.008 * n
            x, z = direction(first + way * 45.0 * n)
            self.E(t, "spawn", a=CL(n), x=C, z=C, f=180.0, tg=False, hid=False, anim=[0, 0])
            self.E(t + 0.55, "put", a=CL(n), x=round(C + 20 * x, 2), z=round(C + 20 * z, 2), f=(first + way * 45.0 * n + 180.0) % 360)
            self.act(t + 0.65, CL(n), 47843, first + way * 45.0 * n + 180.0, on=r.choice(ALL), hits=list(ALL))
        self.E(126.39, "ctl", a=KEF, c=62, p=[0, 0, 0, 0])
        order = list(ALL); r.shuffle(order)
        for n, s in enumerate(order):
            self.E(136.36, "icon", who=s, id=(336, 337, 338, 339, 437, 438, 439, 440)[n])
            # Number 1 opposite where he first dashed from, half a step the way he isn't turning, and on round from there.
            a = first + 180.0 - way * (22.5 + 45.0 * n)
            x, z = direction(a)
            self.spot(138.3, s, (18.5 * x, 18.5 * z), 150.9, by=147.3)
            # The lines come back the other way round, from the first one's side.
            b = first - way * 45.0 * n
            bx, bz = direction(b)
            at = 148.5 + 0.232 * n
            self.E(at - 0.08, "put", a=CL(n), x=round(C + 20 * bx, 2), z=round(C + 20 * bz, 2), f=(b + 180.0) % 360)
            self.act(at, CL(n), 47844, b + 180.0, on=s, hits=[s], gives=[[s, 2941, 2.95, 0]])
            self.E(152.3, "gone", a=CL(n))
        self.walk(134.6, CHA, (-4.0, 0.0), 6.0, 270.0)
        self.walk(137.0, EXD, (4.0, 0.0), 9.0, 90.0)
        # Straight after: the next pair of busters, and the bosses are split between the halves again.
        rest = {"H1": (4.0, 10.0), "H2": (-6.0, 6.0), "D1": (-5.0, 4.5), "D2": (-5.0, -4.5), "D3": (3.0, 10.0), "D4": (3.0, -10.0)}
        self.go(150.9, rest, 160.0)
        self.thunder(150.93, 155.98, (4.0, 0.0), {"T2": (7.0, 0.0), "T1": (-1.0, -6.0)}, {"T1": (7.0, 0.0), "T2": (-1.0, -6.0)})
        for e in self.ev:       # the tanks run in from their limit cut spots
            if e["k"] == "spot" and e["who"] in ("T1", "T2") and 148.9 < e["t"] < 149.2:
                e["d"] = round(e["d"] - (150.9 - e["t"]), 2); e["s"] = round(e["s"] - (150.9 - e["t"]), 2); e["t"] = 150.9
        self.decisive(161.08, 2, (-4.0, 0.0), (4.0, 0.0), 160.0)

    # ---- Earthquake and the black holes
    def earthquake(self):
        r = self.r
        self.E(167.98, "put", a=KEF, x=C, z=90.0, f=180.0)
        self.E(168.04, "ctl", a=KEF, c=407, p=[7747, 0, 0, 0])
        self.walk(166.0, CHA, (0.0, 0.0), 4.0, 270.0)
        self.walk(166.0, EXD, (5.0, 0.0), 4.0, 90.0)
        away = {s: (-5.0 + 0.7 * math.cos(i), 0.9 * math.sin(i)) for i, s in enumerate(ALL)}
        self.away = away
        rest = lambda: {s: p for s, p in away.items() if s[0] != "T"}
        self.go(165.2, rest(), 187.0)
        self.thunder(168.33, 173.37, (5.0, 0.0), {"T1": (8.0, 0.0), "T2": (-2.0, 0.0)}, {"T2": (8.0, 0.0), "T1": (-2.0, 0.0)})
        self.go(177.0, {s: away[s] for s in ("T1", "T2")}, 187.0)
        self.cast(170.2, KEF, 47845, 4.7, 180.0)
        self.act(175.16, KEF, 47845, 180.0, on=KEF)
        self.cast(173.42, CHA, 50545, 4.7)
        q = self.helper()
        self.E(173.3, "put", a=q, x=C, z=C, f=180.0)
        self.cast(173.42, q, 50546, 4.7, 180.0)
        self.act(178.33, CHA, 50545, on=CHA)
        self.act(178.33, q, 50546, 180.0, on="H1", hits=list(ALL))
        # Max: what makes him giant (the status and its size), then his appearing.
        self.E(178.2, "status", who=KEF, id=2536, d=0.0, par=506, n="Max")
        self.E(178.25, "ctl", a=KEF, c=63, p=[5, 0, 0, 0])
        self.E(178.3, "put", a=KEF, x=C, z=C, f=180.0)
        self.E(178.34, "ctl", a=KEF, c=407, p=[4564, 0, 0, 0])
        self.E(178.53, "obj", a="2.0:Earth", id=2015293, x=C, z=C + 4.0, y=0.0, lay=12643668, ev=2147710418, tl=0, tgt=5, rot=32767)

        # In line: a support and a damage dealer in each of three, and a healer and a damage dealer with
        # Accretion on top of the first two.
        healer = r.choice(["H1", "H2"])
        sup = [s for s in SUP if s != healer]; r.shuffle(sup)
        dps = list(DPS); r.shuffle(dps)
        acc = [healer, dps.pop()]
        if r.random() < 0.5: acc.reverse()
        (as_, bs, cs), (ad, bd, cd) = sup, dps
        aa, ba = acc
        lines = {FIRST: (as_, ad, aa), SECOND: (bs, bd, ba), THIRD: (cs, cd)}
        for st, life, name in ((FIRST, 72.0, "First in Line"), (SECOND, 106.0, "Second in Line"), (THIRD, 139.0, "Third in Line")):
            for s in lines[st]:
                self.E(180.7, "status", who=s, id=CRUST, d=life, n="Primordial Crust")
                self.E(180.7, "status", who=s, id=st, d=0.0, n=name)
                if 180.7 + life < 312: self.E(180.7 + life - 0.2, "expire", who=s, id=CRUST, text="Primordial Crust ran out")
        for s, t in ((aa if aa == healer else ba, 184.9), (ba if aa == healer else aa, 189.0)):
            self.E(180.7, "status", who=s, id=ACCRETION, d=14.0, n="Accretion")
            self.E(t, "unstatus", who=s, id=ACCRETION)
            self.quake(t + 0.9, s)

        # Giant Kefka, turned a new way each time.
        ways = [45.0 * r.randrange(8) for _ in range(5)]
        def warp(t, f):
            self.E(t, "ctl", a=KEF, c=407, p=[7738, 0, 0, 0])
            self.E(t + 1.95, "put", a=KEF, x=C, z=C, f=f)
            self.E(t + 2.06, "ctl", a=KEF, c=407, p=[7748, 0, 0, 0])
        warp(184.58, ways[0])
        where = self.slap(188.75, ways[0], 187.0)
        self.cast(194.55, EXD, 47867, 2.7)
        self.act(197.54, EXD, 47867, on=EXD)

        base, chir = r.choice([0.0, 45.0]), r.choice([22.5, -22.5])
        # Who takes what: (hole, from the first of the set) worked out per set of shots, as (time, [seat per hole]).
        # One damage dealer takes both of the second set, one support both of the ninth.
        w1 = self.holes(1, 197.8, base, chir, where,
                        [(198.4, 204.65, [0], [as_]), (204.7, 211.7, [1, 2], [ad, ad])], [207.0, 213.9, 213.9])
        # Thunder III, then Damning Edict (a half-room at whoever Chaos picks) into the next slap.
        self.go(213.95, rest(), 217.95)
        self.thunder(209.95, 215.0, at=(5.0, 0.0), first={"T1": (8.0, 0.0), "T2": (-3.0, 0.0)}, second={"T2": (8.0, 0.0), "T1": (-3.0, 0.0)}, moved=213.95)
        warp(215.04, ways[1])
        stand = self.slap(219.25, ways[1], None)
        self.edict(217.9, stand)
        self.go(223.0, stand, 227.9)

        w2 = self.holes(2, 228.2, base + 45.0, chir, stand,
                        [(229.0, 235.15, [0, 1, 2], [ad, as_, aa]), (None, 240.25, [0, 1, 2], [bd, as_, aa]), (None, 245.35, [0, 1, 2], [bd, bs, aa])], [247.6] * 3, kefka=ways[1] + 180.0)
        self.link(204.8)
        for t, s in ((236.7, ad), (241.8, as_), (246.9, aa)): self.quake(t, s)
        # The second Edict, with Kefka's line down the middle of the room behind it.
        warp(242.42, ways[2])
        sx, sz = direction(ways[2] + r.choice([90.0, -90.0]))
        off = {s: (10.8 * sx + 0.6 * math.cos(i), 10.8 * sz + 0.6 * math.sin(i)) for i, s in enumerate(ALL)}
        self.edict(247.65, off, cast=245.15, either=True)
        self.despair(246.75, ways[2], 47852)
        self.go(250.25, off, 252.0, at="back:" + CHA, v=True)
        self.go(252.0, rest(), 262.9, by=255.6)
        self.thunder(251.2, 256.25, (5.0, 0.0), {"T2": (8.0, 0.0), "T1": (-3.0, 0.0)}, {"T1": (8.0, 0.0), "T2": (-3.0, 0.0)})
        for e in self.ev:
            if e["k"] == "spot" and e["who"] in ("T1", "T2") and 249.2 < e["t"] < 249.4: e["t"] = 252.0; e["d"] -= 2.7; e["s"] = round(e["s"] - 2.7, 2)

        w3 = self.holes(3, 262.75, base + 90.0, chir, away,
                        [(264.35, 269.55, [0, 1, 2], [bd, bs, ba]), (None, 274.65, [0, 1, 2], [cd, bs, ba]), (None, 279.7, [0, 1, 2], [cd, cs, ba])], [282.1] * 3, kefka=ways[2] + 180.0)
        self.link(271.6)
        for t, s in ((271.05, bd), (276.1, bs), (281.2, ba)): self.quake(t, s)
        # White Hole (be full), Implosion and the last slap together. Chaos is turned to a corner off Kefka, so the
        # half of the room the hand spares holds one safe quarter for each cleave.
        warp(278.95, ways[3])
        f = ways[3]
        lat = r.random() < 0.5
        self.cast(285.7, EXD, 48486, 4.7)
        self.act(290.7, EXD, 48486, on="T1", hits=list(ALL))
        self.implosion(285.75, lat, f + 45.0)
        stand = self.slap(287.25, f, None)
        safe = 90.0 if self.right_safe else -90.0
        # The cleaves run along f+45 / f+225 and across it: the one that goes first decides the quarter to start in.
        first_axis = f + 45.0 + (90.0 if lat else 0.0)
        qs = [f + safe - 45.0, f + safe + 45.0]
        clear = [a for a in qs if abs((a - first_axis + 90.0) % 180.0 - 90.0) > 45.0]
        a1 = clear[0]; a2 = qs[1 - qs.index(a1)]
        one, two = ({s: (9.6 * direction(a)[0] + 0.5 * math.cos(i), 9.6 * direction(a)[1] + 0.5 * math.sin(i)) for i, s in enumerate(ALL)} for a in (a1, a2))
        self.go(282.3, one, 291.7, by=289.9)
        self.go(291.7, two, 293.6)
        self.go(293.6, stand, 295.95)

        w4 = self.holes(4, 296.1, base + 135.0, chir, stand,
                        [(298.0, 302.85, [1, 2], [cs, cs]), (302.95, 310.05, [0], [cd])], [312.9, 305.0, 305.0], despair=ways[4])
        # Kefka's line down the middle comes just as the last tether goes off: everyone else to one side of it.
        last = w4[cd]; hole = self.last_hole
        best = None
        for deg in range(0, 360, 5):
            for rad in (10.5, 11.5, 12.5, 13.5):
                p = tuple(rad * v for v in direction(deg))
                dx, dz = direction(ways[4])
                if abs(p[0] * dz - p[1] * dx) < 9.8 or line_gap(hole, last, p) < 4.6: continue
                if min(math.dist(p, h) for h in self.left) < 3.2: continue
                way = rad + 3.0 * sum(max(0.0, 3.0 - line_gap((0.0, 0.0), p, h)) for h in self.left)
                if best is None or way < best[0]: best = (way, p)
        if best is None: self.failed = True
        else:
            for i, s in enumerate(q for q in ALL if q != cd):
                self.spot(306.6, s, (best[1][0] + 0.4 * math.cos(i), best[1][1] + 0.4 * math.sin(i)), 313.0)
        self.quake(304.45, cs)
        self.E(311.5, "octl", a="2.0:Earth", c=607, p=[SELF, 1, 0, 100])
        self.act(253.8, KEF, 50362, ways[2], on=KEF)
        self.quake(311.5, cd)
        warp(300.5, ways[4])
        self.despair(304.85, ways[4], 47853, up=6)
        self.lay = ways[4]

        # Swings at each boss's own tank, between everything else.
        busy = [(e["t"], e["t"] + e["s"] + 1.2) for e in self.ev if e["k"] == "cast" and e["a"] in (CHA, EXD)]
        # (Not straight on top of a Thunder III: whoever took it gets a moment to be healed.)
        busters = [(e["t"], e["on"]) for e in self.ev if e["k"] == "act" and e["id"] in (47884, 47868)]
        quakes = {e["t"] for e in self.ev if e["k"] == "act" and e["id"] == 47866}
        for a, aid, on in ((CHA, 49746, "T1"), (EXD, 49744, "T2")):
            t = 56.0
            while t < 347:
                if not any(x - 0.6 <= t <= y for x, y in busy) and not 131 < t < 139 and not 147 < t < 151 and not 330 < t < 334 and not any(q == on and -0.8 < t - h < 3.6 for h, q in busters) and not any(-0.6 < t - h < 1.6 for h in quakes):
                    self.act(t, a, aid, on=on, hits=[on])
                t += 3.05

    # ---- the last of it (from a recorded clear: what is cast and when, and how hard it hits)
    def moles(self):
        """Blizzards dropped twice, Kefka's four stomps soaked by two at a time while the others share Knock Down in the
        middle, the two roles changing over; then nobody may stand still, and the two shared spots go off."""
        r = self.r
        stomps, shares = r.choice([(SUP, DPS), (DPS, SUP)])
        f = self.lay
        right, left = (tuple(10.0 * v for v in direction(f + a)) for a in (90.0, -90.0))      # his right foot comes down first
        ahead, behind = (tuple(10.0 * v for v in direction(f + a)) for a in (0.0, 180.0))
        def round_(p, seats, by=0.6): return {s: (p[0] + by * math.cos(i * 2.1), p[1] + by * math.sin(i * 2.1)) for i, s in enumerate(seats)}
        self.act(311.97, KEF, 50483, f, on=KEF)
        self.go(313.05, round_((0.0, 0.0), ALL), 319.3, by=318.6)
        self.cast(316.07, EXD, 47887, 2.7)
        self.act(319.1, EXD, 47887, on=EXD)
        def blizzards(t):
            for s in ALL:
                h = self.helper()
                self.E(t - 0.03, "mark", a=f"bz{int(t)}{s}", who=s)
                self.E(t, "put", a=h, x=C, z=C, f=0.0, at=f"mark:bz{int(t)}{s}")
                self.cast(t + 0.02, h, 47885, 2.7)
                self.act(t + 3.0, h, 47885, hits=[])
        blizzards(319.2); blizzards(322.25)
        self.go(319.3, {**round_(ahead, stomps[:2] + shares[:2]), **round_(behind, stomps[2:] + shares[2:])}, 322.35, by=321.9)
        self.cast(318.04, KEF, 47855, 4.7, f)
        self.act(323.03, KEF, 47855, f, on=KEF)
        for t, at in ((324.7, right), (326.07, left), (327.37, right), (328.68, left)):
            h = self.helper(); soaks = {324.7: stomps[:2], 326.07: stomps[2:], 327.37: shares[:2], 328.68: shares[2:]}[t]
            self.E(t - 1.6, "put", a=h, x=round(C + at[0], 2), z=round(C + at[1], 2), f=180.0)
            self.cast(t - 1.47, h, 47856, 1.2, 180.0)
            self.act(t, h, 47856, 180.0, hits=soaks, gives=[[s, 2941, 3.0, 0] for s in soaks])
        self.E(324.7, "ctl", a=KEF, c=63, p=[5, 0, 0, 0])
        self.cast(319.54, CHA, 47874, 4.7)
        self.act(324.52, CHA, 47874, on=CHA)
        for t, group, sign in ((324.6, shares, 319.54), (330.19, stomps, 325.04)):
            on = r.choice(group)
            self.E(sign, "icon", who=on, id=161)
            self.blast(t, 47875, seat=on, on=on, hits=list(group), gives=[[s, 2941, 1.96, 0] for s in group])
            self.E(t + 0.02, "mark", a=f"kd{int(t)}", who=on)
        self.go(322.35, round_(right, stomps[:2]), 324.8, by=324.3); self.go(322.35, round_(left, stomps[2:]), 326.17, by=325.5)
        self.go(322.35, round_((0.0, 0.0), shares), 324.7, by=324.2)
        self.go(324.7, round_(right, shares[:2]), 327.47, by=326.9); self.go(324.7, round_(left, shares[2:]), 328.78, by=328.3)
        self.go(324.8, round_((0.0, 0.0), stomps[:2]), 330.29, by=326.7); self.go(326.17, round_((0.4, 0.4), stomps[2:]), 330.29, by=328.1)
        # Blizzard III: whoever is not moving as it lands is frozen where they stand.
        self.E(329.23, "map", i=34, val=131073)
        self.E(329.42, "tether", a=EXD, b=IMG, id=64, d=4.03)
        self.cast(329.42, EXD, 47889, 3.7)
        self.act(333.45, EXD, 47889, on="T1", hits=list(ALL))
        self.E(333.3, "must", n="moving", hits=list(ALL), text="Blizzard III: frozen for standing still")
        self.E(337.43, "map", i=34, val=524292)
        way = dict(zip(shares + stomps, (67.5, 112.5, 247.5, 292.5, 22.5, 337.5, 157.5, 202.5)))
        ring = lambda turn_: {s: tuple(9.8 * v for v in direction(f + way[s] + turn_)) for s in ALL}
        self.go(327.47, {s: ring(0.0)[s] for s in shares[:2]}, 332.75); self.go(328.78, {s: ring(0.0)[s] for s in shares[2:]}, 332.75)
        self.go(330.29, {s: ring(0.0)[s] for s in stomps}, 332.75)
        self.go(332.75, ring(38.0), 335.2)
        self.cast(329.71, CHA, 47877, 4.7)
        self.act(334.71, CHA, 47877, on=CHA)
        for t in (324, 330):
            h = self.helper(); self.E(334.7, "put", a=h, x=C, z=C, f=180.0, at=f"mark:kd{t}"); self.act(334.8, h, 47878, 180.0, hits=[])
        near = {"T1": (-3.5, -3.0), "T2": (8.0, 0.0), "D1": (-2.0, 4.5), "D2": (3.5, 5.0), "H1": (-6.0, 5.0), "H2": (6.0, 6.5), "D3": (-1.0, 9.0), "D4": (2.5, 9.0)}
        self.go(335.3, near, 353.0)
        # What is left of the two of them by now is the end of the party.
        self.cast(348.2, CHA, 49753, 4.7); self.cast(348.2, EXD, 49752, 4.7)
        self.act(353.2, CHA, 49753, hits=[]); self.act(353.2, EXD, 49752, hits=[])

    def quake(self, t, out):
        """The earth crystal, as a crust or an Accretion comes off someone: everyone but them."""
        others = [s for s in ALL if s != out]
        self.blast(t, 47866, 0.0, 4.0, on=out, hits=others, gives=[[s, 3372, 1.96, 0] for s in others])

    def edict(self, t, stand, cast=None, either=None):
        """Damning Edict at whoever Chaos picks: everyone round behind him, on the side they are needed next."""
        self.cast(cast or t, CHA, 47873, 4.7, od=10.0)      # its marker held back past the end of the cast: never shown
        self.act((cast or t) + 5.0, CHA, 47873, hits=[])
        self.go(t + 0.1, stand, (cast or t) + 5.1, by=(cast or t) + 4.3, at="back:" + CHA, v=either)

    def despair(self, t, f, aid, up=5):
        self.cast(t, KEF, aid, 3.7, f)
        h = self.helper()
        x, z = direction(f + 180.0)      # from fifty yalms back, as it is: what is drawn runs a hundred ahead of its caster
        self.E(t - 0.1, "put", a=h, x=round(C + 50 * x, 2), z=round(C + 50 * z, 2), f=f)
        self.cast(t + 0.05, h, 47854, 4.7, f, od=4.0)
        self.act(t + 3.95, KEF, aid, f, on=KEF)
        self.act(t + 5.0, h, 47854, f, hits=[])
        self.E(t + 5.15, "ctl", a=KEF, c=63, p=[7, 0, 0, 0])
        self.E(t + 7.9, "ctl", a=KEF, c=63, p=[up, 0, 0, 0])

    def slap(self, t, f, start):
        """Slap Happy: the hand's half of the room, then the middle, then one shared cone or one per role."""
        r = self.r
        left = r.random() < 0.5            # his left hand comes down: the right half is safe, a cone per role
        self.right_safe = left
        hand = -90.0 if left else 90.0
        self.cast(t, KEF, 47847 if left else 47846, 4.7, f)
        self.act(t + 5.0, KEF, 47847 if left else 47846, f, on=KEF)
        hx, hz = direction(f + hand); bx, bz = direction(f + 180.0)
        for n, at in enumerate((5.78, 6.42, 7.07)):
            along = 10.0 * (1 - n)
            self.blast(t + at, 47848, 10 * hx + along * bx, 10 * hz + along * bz, hits=[])
        c = self.helper()
        self.E(t + 6.8, "put", a=c, x=C, z=C, f=180.0)
        self.cast(t + 6.9, c, 47849, 1.2, 180.0)
        self.act(t + 8.4, c, 47849, 180.0, hits=[])
        if left:
            dirs = {"T": f + 136.0, "H": f + 88.0, "D": f + 38.0}
            stand = {}
            for i, s in enumerate(ALL):
                x, z = direction(dirs[s[0]])
                stand[s] = (9.6 * x + 0.6 * math.cos(i), 9.6 * z + 0.6 * math.sin(i))
            for g in (SUP[:2], SUP[2:], DPS):
                on = r.choice(g)
                self.blast(t + 8.48, 47851, 0.0, 0.0, on=on, hits=list(g), gives=[[s, 2941, 1.96, 0] for s in g])
        else:
            x, z = direction(f - 90.0)
            stand = {s: (9.6 * x + 0.6 * math.cos(i), 9.6 * z + 0.6 * math.sin(i)) for i, s in enumerate(ALL)}
            self.blast(t + 8.48, 47850, 0.0, 0.0, on=r.choice(ALL), hits=list(ALL), gives=[[s, 2941, 1.96, 0] for s in ALL])
        if start is not None: self.go(start, stand, t + 8.9, by=t + 4.9)
        return stand

    def holes(self, w, t, base, chir, came, sets, gone, despair=None, kefka=None):
        """Eleven black holes: four in an inner ring, four between, and three at the edge that take someone with a
        tether. Whoever's turn it is walks into the tether and holds it clockwise of the hole, turned away from
        everyone in the middle."""
        r = self.r
        inner = [tuple(9.0 * v for v in direction(base + 90 * i)) for i in range(4)]
        mid = [tuple(13.5 * v for v in direction(base + chir + 90 * i)) for i in range(4)]
        gap = r.randrange(4)
        outer = [tuple(17.0 * v for v in direction(90.0 * (gap + 1 + i))) for i in range(3)]
        if r.random() < 0.5: outer.reverse()          # the first (or last) to fire alone is at one end of the three
        # Sets of three are read off giant Kefka: clockwise from him (one right at him first) the damage dealer's, the
        # support's, and last the Accretion player's, which is the first the other way round.
        if kefka is not None: outer.sort(key=lambda h: (math.degrees(math.atan2(h[0], -h[1])) - kefka + 1.0) % 360)
        every = outer + inner + mid
        for i, h in enumerate(every):
            self.E(t, "spawn", a=HO(w, i), x=round(C + h[0], 2), z=round(C + h[1], 2), f=round(math.degrees(math.atan2(-h[0], h[1])) % 360, 1), tg=False, hid=False, anim=[0, 0])
            self.E(gone[i] if i < 3 else gone[0] if w != 1 else 213.9, "gone", a=HO(w, i))
        centre = (0.0, 0.0)
        rest = {s: (1.1 * math.cos(i * 0.8), 1.1 * math.sin(i * 0.8)) for i, s in enumerate(ALL)}
        pos = dict(came)
        # Each hole's holding spot: clear of every hole, the beam clear of the middle, clockwise if it can be.
        def dest(hs, others):
            best = None
            for rad in (15.5, 14.5, 13.5, 12.5, 11.5, 10.5, 9.5, 8.5):
                for deg in range(0, 360, 5):
                    p = tuple(rad * v for v in direction(deg))
                    room = min(math.dist(p, h) for h in every)
                    if room < 3.3: continue
                    if any(line_gap(outer[h], p, centre) < 7.0 for h in hs): continue
                    if despair is not None:
                        dx, dz = direction(despair)
                        if abs(p[0] * dz - p[1] * dx) < 10.0: continue
                    bad = 0
                    for oh, op in others:
                        for h in hs:
                            if line_gap(outer[h], p, op) < 4.3 or line_gap(outer[oh], op, p) < 4.3: bad = 1
                    if bad: continue
                    a = math.degrees(math.atan2(outer[hs[0]][0], -outer[hs[0]][1]))
                    turn = (deg - a) % 360
                    cost = 0.0 if len(hs) > 1 else (0.0 if 25 <= turn <= 75 else 3.0 if 285 <= turn <= 335 else 9.0)
                    cost += abs(math.dist(p, outer[hs[0]]) - 10.0) * 0.25 + sum(math.dist(p, outer[h]) for h in hs[1:]) * 0.1 + max(0.0, 4.5 - room)
                    if best is None or cost < best[0]: best = (cost, p)
            return best[1] if best else None
        holding = {}                                   # hole -> (seat, where)
        name = lambda h: HO(w, h)
        for si, (tether, shot, hs, seats) in enumerate(sets):
            fresh = si == 0 or tether is not None
            start = t + 0.15 if si == 0 else sets[si - 1][1] + 0.35
            if tether:
                for h in hs: self.E(tether, "tether", a=name(h), b=r.choice(ALL), id=84, d=round(max(q[1] for q in sets if h in q[2]) - tether + 0.15, 2))
            for h, s in zip(hs, seats): self.E(shot, "act", a=name(h), id=47868, x=0.0, z=0.0, f=0.0, on=s, hits=[s])
            places, was = {}, dict(holding)
            for s in dict.fromkeys(seats):
                mine = [h for h, q in zip(hs, seats) if q == s]
                p = holding[mine[0]][1] if mine[0] in holding else dest(mine, [(h, places[q]) for h, q in zip(hs, seats) if q in places])
                if p is None: self.failed = True; p = tuple(0.6 * v for v in outer[mine[0]])
                places[s] = p
                # In front of the hole for one; near the middle, where the lines come together, for two.
                self.spot(start, s, p, shot + 0.3, at="take:" + ",".join(name(h) for h in mine), f=12.0 if len(mine) > 1 else 3.6)
            for s in ALL:
                if s in seats: continue
                old = [h for h, q in was.items() if q[0] == s]
                self.spot(start, s, rest[s], shot + 0.3, at="leave:" + ",".join(name(h) for h in old) if old else None)
            for h, s in zip(hs, seats): holding[h] = (s, places[s])
        final, last = sets[-1][1], {s: p for s, p in holding.values()}
        end = 313.0 if w == 4 else max(gone)
        if w != 4:
            for s in ALL: self.spot(final + 0.3, s, rest[s], end + 0.1)
        else: self.spot(final + 0.2, seats[0], places[seats[0]], end)
        self.last_hole, self.left = outer[sets[-1][2][0]], [h for i, h in enumerate(every) if i >= 3 or gone[i] > 311]
        return {s: last.get(s, rest[s]) for s in ALL}


def actors3():
    a = {OLD: {"Base": 19506, "Name": "Kefka", "Hidden": False, "First": 0.0}, KEF: {"Base": 19504, "Name": "Kefka", "Hidden": False, "First": 0.0},
         IMG: {"Base": 19505, "Name": "Graven image", "Hidden": False, "First": 39.62, "Radius": 0.0},
         EXD: {"Base": 19509, "Name": "Exdeath", "Hidden": False, "First": 43.83, "Radius": 0.0, "HpMillions": HEALTH, "Both": True, "Alone": 50718, "AloneFor": 10.0},
         CHA: {"Base": 19508, "Name": "Chaos", "Hidden": False, "First": 43.83, "Radius": 0.0, "HpMillions": HEALTH, "Alone": 50719, "AloneFor": 10.0}}
    for i in range(1, 25): a[H(i)] = {"Base": 9020, "Name": "Kefka", "Hidden": True, "First": 0.0}
    for i in range(8): a[CL(i)] = {"Base": 19451, "Name": "Kefka", "Hidden": False, "First": 125.79, "Radius": 0.0}
    for w in range(1, 5):
        for i in range(11): a[HO(w, i)] = {"Base": 19512, "Name": "Black hole", "Hidden": False, "First": 197.8, "Radius": 0.0}
    return a


def write(d, fixtures, count=40):
    out = []
    for n in range(count):
        for k in range(40):
            p = Pull3(random.Random(9000 + n + 1000 * k), fixtures)
            p.failed = False
            p.play()
            if not p.failed: break
        else: print("pull", n, "never came out clean:", p.failed)
        out.append({"Source": f"written/chaos-exdeath/{n}", "Boss": CHA, "End": 355.0, "Length": 355.0, "BossLost": 0.0, "Loose": 313.0,
                    "Killed": True, "Whole": True, "Actors": actors3(), "Events": p.ev})
    d["Segments"][2]["Variants"] = out
    a = d["Actions"]
    def fix(aid, **k): a.setdefault(str(aid), {}).update(k)
    # Vacuum Wave is what throws the party (the recorded estimate had put it on the big Thunder III).
    d["Knockbacks"].pop("47890", None)
    d["Knockbacks"]["47891"] = {"Distance": 10, "Wrong": 40, "Plain": 20, "From": "caster", "Delay": 1.06, "All": True}
    fix(47890, Radius=15.0, Centre="caster", Percent=250.0, TankPercent=110.0)
    fix(47891, Percent=0.0, TankPercent=0.0)
    fix(47861, Percent=70.0, TankPercent=45.0)
    fix(47862, Kind="donut", Radius=10.0, Inner=4.0, Centre="caster", Percent=250.0, TankPercent=250.0, Spares=True)
    fix(47860, Kind="donut", Radius=10.0, Inner=4.0, Centre="target", Percent=250.0, TankPercent=250.0, Most=1, Spares=True)
    fix(47859, Percent=75.0, TankPercent=45.0)
    fix(47872, Falloff=20.0, Percent=220.0, TankPercent=220.0, FarPercent=22.0, Centre="target")
    fix(47864, Split=True, Percent=165.0, TankPercent=165.0, Radius=6.0, Centre="target")
    fix(47884, Kind="circle", Centre="target", Radius=5.0, Percent=300.0, TankPercent=80.0)
    fix(47844, Kind="rect", AimFirst=True, Percent=70.0, TankPercent=36.0)
    fix(47843, Percent=16.0, TankPercent=8.0)
    # The cleaves and half-rooms nobody was seen to survive (or stand in).
    for aid in (47871, 47848, 47849, 47854, 47873): fix(aid, Percent=250.0, TankPercent=250.0, Most=1)
    fix(47869, **{k: v for k, v in a["47870"].items()})
    a["47871"].update(Kind="cone", Centre="caster", Length=40.0, HalfAngle=45.0)
    a["47873"].update(Bait="toward", Kind="rect", Centre="caster", Length=60.0, HalfWidth=40.0)
    a["47854"].update(Kind="rect", Centre="caster", Length=100.0, HalfWidth=8.0)
    a["47868"].update(Kind="rect", AimFirst=True, Percent=36.0, TankPercent=16.0)
    fix(47850, Split=True, Percent=400.0, TankPercent=400.0, AimFirst=True)
    fix(47851, Percent=55.0, TankPercent=30.0, AimFirst=True)
    fix(47866, Percent=22.0, TankPercent=16.0, Spares=True)
    fix(50546, ToOne=True, Percent=1.0, TankPercent=1.0)
    fix(48486, NeedsFull=True, Percent=1.0, TankPercent=1.0, Most=8)
    ring = dict(Kind="circle", Centre="caster", Most=1)
    a["47885"] = dict(ring, Name="Blizzard III", Radius=6.0, Percent=250.0, TankPercent=250.0)
    a["47856"] = dict(ring, Name="Stomp-a-Mole", Radius=5.0, Percent=100.0, TankPercent=100.0, Base=230000.0)
    a["47875"] = dict(ring, Name="Knock Down", Radius=6.0, Centre="target", Split=True, Percent=100.0, TankPercent=100.0, Base=880000.0)
    a["47878"] = dict(ring, Name="Big Bang", Radius=6.0, Percent=250.0, TankPercent=250.0)
    a["47889"] = dict(Name="Blizzard III", Kind="circle", Centre="caster", Radius=100.0, Percent=0.0, TankPercent=0.0, Most=8)
    a["49752"] = dict(ring, Name="Meteor", Radius=100.0, Percent=9999.0, TankPercent=9999.0); a["49753"] = dict(a["49752"], Name="Bowels of Agony")
    a["50718"], a["50719"] = dict(a["49752"]), dict(a["49753"])
    fix(49892, Evens=True)
    for aid, name in ((47887, "Blizzard III"), (47855, "Stomp-a-Mole"), (47874, "Knock Down"), (47877, "Big Bang"), (50483, "")): a[str(aid)] = dict(Name=name, Kind="none")
    d["Soaks"]["47856"] = {"Count": 2, "Max": 0, "Unsoaked": 300, "Assigned": True, "Fail": 47857}
    # The recordings only have the game's scrambled names for these.
    for aid, name in {47842: "Definition of Insanity", 47843: "Ultima Blaster", 47844: "Ultima Blaster", 47846: "Slap Happy", 47847: "Slap Happy", 47848: "Slap Happy", 47849: "Slap Happy",
                      47850: "Shocking Impact", 47851: "Shockwave", 47852: "Look upon Me and Despair", 47853: "Look upon Me and Despair", 47854: "Look upon Me and Despair",
                      47858: "Bowels of Agony", 47859: "Entropy", 47860: "the fire crystal", 47861: "the water crystal", 47862: "Dynamic Fluid", 47864: "Cyclone", 47866: "Earthquake",
                      47867: "Black Hole", 47868: "Nothingness", 47869: "Longitudinal Implosion", 47870: "Latitudinal Implosion", 47871: "Implosion", 47872: "Umbra Smash", 47873: "Damning Edict",
                      47881: "Thunder III", 47884: "Thunder III", 47890: "Thunder III", 47891: "Vacuum Wave", 48486: "White Hole", 49890: "The Decisive Battle", 49891: "The Decisive Battle",
                      50545: "Earthquake", 50546: "Earthquake"}.items():
        a.setdefault(str(aid), {})["Name"] = name
    d["Beams"] = {"47868": {"Stacks": [5452, 5453], "Crust": CRUST, "Clears": [FIRST, SECOND, THIRD]}}
    d["Ranged"]["47884"] = {"From": "caster", "Order": ["near"]}
    # The hand and what it brings are rolled in the script.
    d["Coins"] = []
    d["Strat"]["Bait"] = []
    return len(out)
