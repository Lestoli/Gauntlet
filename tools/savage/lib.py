"""What the savage fights are written with.

A fight is a module with a FIGHT (Fight) and a pull(p) that writes one pull: every time it is called it rolls
the pull's randomness (patterns, sides, who gets what) from p.r. build.py rolls each fight many times; a run in
the simulator plays one of the rolls.

Times are seconds from the pull, and an attack's time is when it hits (its cast ends). Spots are yalms from the
arena's middle, x east and z south; directions are compass degrees (0 north, 90 east). Damage is in thousands
before defence, on the scale the recorded level 100 fight gave: a raidwide 330-400, a buster 900 and up.

Facts (action, status and marker ids, shapes, timings) come from the public cactbot timelines and the BossMod
modules. No recorded positions are used: spots are worked out here.
"""
import copy, json, math, os, random, re

SUP, DPS = ["T1", "T2", "H1", "H2"], ["D1", "D2", "D3", "D4"]
ALL = SUP + DPS
TANKS, HEALS, MELEE, RANGED = ["T1", "T2"], ["H1", "H2"], ["D1", "D2"], ["D3", "D4"]
G1, G2 = ["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"]          # light parties
PAIRS = [("T1", "D1"), ("T2", "D2"), ("H1", "D3"), ("H2", "D4")]      # partners, a support and a damage dealer
# Clock spots: tanks and healers on the cardinals, damage dealers on the intercardinals.
CLOCK = {"T1": 0, "D3": 45, "H2": 90, "D2": 135, "T2": 180, "D1": 225, "H1": 270, "D4": 315}
CARD, INTER = [0, 90, 180, 270], [45, 135, 225, 315]
# Round the clock with partners on the same number and light parties side by side: RING[i % 4].
RING = ["T1", "H1", "T2", "H2", "D1", "D3", "D2", "D4"]
VULN, DDOWN = 2941, 2911
BOSS = "0.0:K"


def at(deg, r):
    a = math.radians(deg)
    return (r * math.sin(a), -r * math.cos(a))

def deg(x, z): return math.degrees(math.atan2(x, -z)) % 360.0
def turn(xz, d):
    """A spot turned clockwise about the middle."""
    a = math.radians(d); x, z = xz
    return (x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a))
def partner(seat):
    for a, b in PAIRS:
        if seat == a: return b
        if seat == b: return a

def circle(r, **k): return dict(Kind="circle", Radius=r, **k)
def donut(inner, outer, **k): return dict(Kind="donut", Radius=outer, Inner=inner, **k)
def cone(length, whole, **k): return dict(Kind="cone", Length=length, HalfAngle=whole / 2.0, **k)
def rect(length, width, **k): return dict(Kind="rect", Length=length, HalfWidth=width / 2.0, **k)      # out ahead of the caster
def line(length, width, **k): return dict(Kind="rect2", Length=length, HalfWidth=width / 2.0, **k)     # both ways
def cross(length, width, **k): return dict(Kind="cross", Length=length, HalfWidth=width / 2.0, **k)
# What the sheets say an action draws: {id: [cast type, range, width, omen, vfx, animation]}. Written by drawn.py.
_d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drawn.json")
DRAWN = {int(k): v for k, v in json.load(open(_d)).items()} if os.path.exists(_d) else {}
def vanishes(aid): return "/hide/" in DRAWN.get(aid, [0] * 5 + [""])[5]
def appears(aid): return "/show/" in DRAWN.get(aid, [0] * 5 + [""])[5]
# The game's own tower markers, which show how many each wants: {how many: {radius: an action that draws it}}.
TOWERS = {1: {2: 41910, 3: 30314, 4: 21480, 5: 6049, 6: 21266}, 2: {2: 42095, 3: 47321, 4: 40122, 5: 26392},
          3: {2: 42120, 3: 47322, 4: 40123, 5: 26393}, 4: {4: 40124, 5: 26394}}
def tower_marker(n, r):
    for m in (n, 1):
        fits = [k for k in TOWERS.get(m, {}) if k <= r + 0.01]
        if fits and n <= 4: return TOWERS[m][max(fits)]
    fits = [k for k in TOWERS[1] if k <= r + 0.01]      # no marker says eight: the plain one
    if fits: return TOWERS[1][max(fits)]
COMES_BACK = 7747      # warp/warp_end
# What the real duty was seen to do: {id: [cast bar, bar and what follows it before the hit, who does it (base ids)]}.
_r = os.path.join(os.path.dirname(os.path.abspath(__file__)), "real.json")
REAL = {int(k): v for k, v in json.load(open(_r)).items()} if os.path.exists(_r) else {}
OURS = {"verdict", "waltz"}      # fights of our own making borrow moves and time them as they please
# The move each uses to get from one place to another: {duty: {who (0: the boss): action}}.
HOPS = {1226: {0: 37640, 0x432C: 37640, 0x432A: 37640}, 1228: {0: 37219}, 1230: {0: 37876}, 1232: {0x43AA: 37577}, 1257: {0: 42693}, 1259: {0: 42611, 0x47A1: 42672}, 1261: {0: 42262},
        1263: {0x4727: 41871}, 1321: {0: 45874}, 1323: {0: 46456, 0x4B58: 46457}, 1325: {0: 46084}, 1327: {0x4B02: 46297, 0x4B04: 46297},
        1005: {0: 26678}, 1007: {0: 28438}, 1009: {0x35FD: 27086}, 1082: {0: 30453}, 1084: {0: 30796}, 1088: {0x3AC9: 28936}, 1152: {0: 34431}, 1154: {0x3F2E: 33557}, 1238: {17831: 40117, 17835: 40117}}
TILES = dict(Kind="checker", HalfWidth=2.5)      # f 0: the tiles that start at the middle and south-east; 90: the others
CELLS = dict(Kind="cells", Inner=12.0)      # eighths of a ring, and those between them past it; f where the first inner one starts
SINGLE = dict(Kind="single")


class Fight:
    def __init__(self, key, name, territory, boss, boss_name, length, radius=20.0, square=False, center=(100.0, 100.0),
                 auto=0, auto_every=3.1, auto_base=150, hp=None, start=(0, -5), y=0.0, begin=None, homes=None, bugs=None, floors=None, wears=None, heads=None, still=None, cleanse=()):
        self.key, self.name, self.territory, self.boss, self.boss_name = key, name, territory, boss, boss_name
        self.length, self.radius, self.square, self.center = length, radius, square, center
        self.auto, self.auto_every, self.auto_base = auto, auto_every, auto_base
        self.hp = hp or round(length * 0.283, 1)     # what a party of bots does in that long
        self.start, self.y = start, y
        self.begin = begin or min(17.0, radius - 1.5)      # how far south the party starts
        self.homes = homes or {}
        self.bugs = bugs or []            # debuffs that spread by their own rules (ReplayScript.Bug)
        self.heads = heads                # heads that fly round, and the pools they leave (ReplayScript.HeadInfo)
        self.still, self.cleanse = still, list(cleanse)      # a debuff nobody may move with; debuffs a healer has to take off
        self.floors = floors or {}        # what the arena's floor effects rest in: {slot: state}
        self.wears = wears or (0, [])     # what the boss carries, and wears
        self.actions, self.soaks, self.knocks, self.ranged, self.grab = {}, {}, {}, {}, []
        self.uneven = {}       # an action has one strength: those given several
        self.status_damage = {str(VULN): 6.0}

    def part(self, name, boss, boss_name, length, start=(0, 0), auto=None, hp=None, killed=True, **more):
        """Another phase of this fight, with a boss of its own: everything else is shared."""
        F = copy.copy(self); F.part_name, F.boss, F.boss_name, F.length, F.start, F.killed = name, boss, boss_name, length, start, killed
        if auto is not None: F.auto = auto
        F.hp = hp or round(length * 0.283, 1)
        for k, v in more.items(): setattr(F, k, v)
        return F

    def faces(self, x, z):
        """A boss holds north with its tanks there; one against a wall faces the room."""
        return 0.0 if math.hypot(x, z) < self.radius * 0.55 else round((deg(x, z) + 180) % 360 / 45) * 45.0 % 360

    def info(self, aid, name, base, shape, **more):
        a = dict(Name=name, Base=base * 1000.0, Percent=100.0 if base else 0.0, TankPercent=100.0 if base else 0.0, Most=8 if not base else 1)
        a.update(shape); a.update(more)
        old = self.actions.get(str(aid))
        if old and any(old.get(k) != v for k, v in a.items() if k not in ("Name", "Base")):
            raise ValueError(f"{self.key}: action {aid} written two ways: {old} / {a}")
        if old and old["Base"] != a["Base"]: self.uneven[aid] = {old["Base"], a["Base"]} | self.uneven.get(aid, set())
        self.actions[str(aid)] = a


class Pull:
    def __init__(self, fight, seed):
        self.F, self.r = fight, random.Random(seed)
        self.ev, self.spots, self.helpers, self.busy, self.actors, self.marks = [], [], [], [], {}, []
        self.warn = []
        self.stretches = []     # where everyone's way is worked out (solve.py)
        self.finishes = []      # (when, action, who, on whom): the move each cast bar ends in
        self.boss = BOSS
        if fight.bugs:
            # One unseen caster each, for what goes off at them as a debuff runs out.
            for s in ALL:
                a = f"0.0:BUG{s}"; self.actors[a] = dict(Base=9020, Name=fight.boss_name, Hidden=True, First=0.0, Radius=0.0)
                self.E(0.0, "spawn", a=a, x=self.X(0), z=self.Z(0), f=180.0, tg=False, hid=True)
        if fight.heads:
            for s in "EW":
                a = f"0.0:HEAD{s}"; self.actors[a] = dict(Base=9020, Name=fight.boss_name, Hidden=True, First=0.0, Radius=0.0)
                self.E(0.0, "spawn", a=a, x=self.X(0), z=self.Z(0), f=180.0, tg=False, hid=True)
        self.actors[BOSS] = dict(Base=fight.boss, Name=fight.boss_name, Hidden=False, First=0.0, HpMillions=fight.hp, **(dict(Hand=fight.wears[0], Dress=fight.wears[1]) if fight.wears[0] or fight.wears[1] else {}))
        self.E(0.0, "spawn", a=BOSS, x=self.X(fight.start[0]), z=self.Z(fight.start[1]), f=fight.faces(*fight.start), tg=True, hid=False, boss=True)

    def X(self, x): return round(self.F.center[0] + x, 2)
    def Z(self, z): return round(self.F.center[1] + z, 2)

    def E(self, t, k, **f):
        e = {"t": round(max(0.0, t), 2), "k": k}
        e.update({a: (round(b, 2) if isinstance(b, float) else b) for a, b in f.items() if b is not None})
        self.ev.append(e)
        return e

    def solve(self, t0, t1, only=None):
        """Work out everyone's way through this stretch, by way of the spots given (solve.py)."""
        self.stretches.append((t0, t1, only))
    def mark(self, t, name): self.marks.append((t, name))
    def coin(self, p=0.5): return self.r.random() < p
    def one(self, seq): return self.r.choice(list(seq))
    def mix(self, seq): return self.r.sample(list(seq), len(list(seq)))
    def role(self): return self.mix([list(SUP), list(DPS)])

    # ---- who does it
    def helper(self, t0, t1, x, z, f=180.0, on=None, mark=None):
        """An unseen caster on a spot (or on a player, or where a mark was taken), free again after t1."""
        t0 = max(0.05, t0)
        for h in self.helpers:
            if all(t1 + 0.6 < a or t0 - 0.4 > b for a, b in h["used"]): break
        else:
            h = dict(a=f"0.0:H{len(self.helpers) + 1}", used=[])
            self.helpers.append(h)
            self.actors[h["a"]] = dict(Base=9020, Name=self.F.boss_name, Hidden=True, First=0.0, Radius=0.0)
            self.E(0.0, "spawn", a=h["a"], x=self.X(0), z=self.Z(0), f=180.0, tg=False, hid=True)
        h["used"].append((t0, t1))
        # Onto a mark only once it has been made: what is seen from there would be seen in the middle of the room.
        made = max([e["t"] for e in self.ev if e["k"] == "mark" and e["a"] == mark] or [0.0]) if mark else 0.0
        self.E(max(t0 - 0.12, made), "put", a=h["a"], x=self.X(x), z=self.Z(z), f=f, at=on or (f"mark:{mark}" if mark else None))
        return h["a"]

    def enemy(self, t, key, base, name, x, z, f=180.0, until=None, hp=0.0, tg=False, radius=None, add=False, pair=False, wears=None, parts=None, scale=0, model=0, copies=None, dress=None):
        """Someone else on the field: a clone, an add, a sword."""
        # H1, H2… are the unseen casters and K is the boss: an add of that name would take one's place.
        if re.fullmatch(r"H\d+|K|HEAD[EW]|BUG\w\d", key): raise ValueError(f"{self.F.key}: an add cannot be called {key}")
        a = f"0.0:{key}"
        self.actors[a] = dict(Base=base, Name=name, Hidden=False, First=round(t, 2), HpMillions=hp)
        if add or pair: self.actors[a]["Add"] = tg = True
        if pair: self.actors[a]["Pair"] = True
        if radius is not None: self.actors[a]["Radius"] = radius
        if wears: self.actors[a]["Wears"] = wears
        if parts is not None: self.actors[a]["Parts"] = parts
        if scale: self.actors[a]["Scale"] = scale
        if copies: self.actors[a]["Copies"] = copies
        if dress: self.actors[a].update(Hand=dress[0], Dress=dress[1])      # what is in its hand, and what it has on
        self.E(t, "spawn", a=a, x=self.X(x), z=self.Z(z), f=f, tg=tg, hid=False, model=model or None)
        if until: self.E(until, "gone", a=a)
        return a

    def move(self, t, who, x, z, f=None, speed=None):
        """A jump to a spot, or a walk there at a speed. A boss faces north unless told, or the room from a wall."""
        if f is None: f = self.F.faces(x, z) if who == BOSS else 180.0
        if who == BOSS: self.E(t, "front", f=float(f))
        if speed: self.E(t, "walk", a=who, x=self.X(x), z=self.Z(z), f=f, s=speed)
        else: self.E(t, "put", a=who, x=self.X(x), z=self.Z(z), f=f, v=True)

    def begin(self, x, z, f=None, up=True):
        """Where the boss is as the phase starts, and whether it can be hit yet."""
        e = next(e for e in self.ev if e["k"] == "spawn" and e["a"] == BOSS); e.update(x=self.X(x), z=self.Z(z), f=self.F.faces(x, z) if f is None else float(f))
        if not up: self.E(0.01, "tg", a=BOSS, v=False)
    def leave(self, t, who=BOSS, fast=False, tg=True):
        """Off the field in a flash (warp start), as the primals and Ultima do."""
        self.E(t, "line", a=who, id=7738 if fast else 7737, off=True)
        if who == BOSS:
            if tg: self.target(t - 0.1, False)
            self.busy.append((t - 0.5, t + 60.0)); self._left = len(self.busy) - 1
    def arrive(self, t, x, z, f=None, who=BOSS, tg=True, lead=0.25):
        """...and back on it somewhere else (warp end)."""
        if f is None: f = self.F.faces(x, z) if who == BOSS else (deg(x, z) + 180) % 360
        self.E(t - lead, "put", a=who, x=self.X(x), z=self.Z(z), f=float(f), v=True, warp=True); self.E(t, "line", a=who, id=7747)
        if who == BOSS:
            self.E(t - lead, "front", f=float(f)); a, b = self.busy[self._left] if getattr(self, "_left", None) is not None else (t, t); 
            if getattr(self, "_left", None) is not None: self.busy[self._left] = (a, t + 1.5); self._left = None
            if tg: self.target(t + 1.5, True)

    def target(self, t, on, who=None): self.E(t, "tg", a=who or self.boss, v=on)

    # ---- casts and hits
    def cast(self, hit, aid, s, by=None, f=None, on=None):
        """A cast bar that ends at `hit`. No damage of its own."""
        by = by or self.boss
        self.E(hit - s, "cast", a=by, id=aid, s=max(0.2, s - 0.3), f=0.0 if f is None else f, on=on)
        self.finishes.append((hit, aid, by, on))
        # The sheets call most of these undirected, and the game would leave it standing as it was.
        if f is not None: self.E(hit - s - 0.05, "turn", a=by, f=float(f))
        if by == self.boss: self.busy.append((hit - s, hit + 0.6))

    def show(self, t, aid, by=None, f=None):
        """An action that only plays its animation."""
        if str(aid) not in self.F.actions: self.F.info(aid, "", 0, dict(Kind="none"))
        by = by or self.boss
        self.E(t, "act", a=by, id=aid, x=0, z=0, f=0.0 if f is None else f)
        if by == self.boss: self.busy.append((t - 0.3, t + 0.6))

    def say_cast(self, hit, aid, s, by=None, f=None, on=None):
        self.cast(hit, aid, s, by, f, on)
        self.show(hit, aid, by, f)

    def raid(self, hit, aid, s, base=350, name="", after=None, delay=0.0, by=None):
        """Damage on everyone. after: the action that does it, if the cast itself does not."""
        if s: self.cast(hit, aid, s, by)
        if after: self.show(hit, aid, by)
        hurts = after or aid
        self.F.info(hurts, name or "raidwide", base, circle(100.0, Centre="caster"))
        self.E(hit + delay, "act", a=by or self.boss, id=hurts, x=0, z=0, f=0.0, hits=list(ALL))

    def buster(self, hit, aid, s, base=1000, name="", on="MT", after=None, delay=0.0, r=0.0, gives=None, icon=218, by=None, voke=False, shape=None):
        """One tank (MT: whoever holds the boss, OT: the other). r: a blast round them the party keeps out of."""
        if s: self.cast(hit, aid, s, by, on=on)
        if after and s: self.show(hit, aid, by)
        hurts = after or aid
        self.F.info(hurts, name or "tankbuster", base, shape or (circle(r, Centre="target") if r else SINGLE), **({"Voke": True} if voke else {}), **({"AimFirst": True} if shape else {}))
        if icon: self.E(hit - (s or 5.0), "icon", who=on, id=icon)
        self.E(hit + delay, "act", one=True, a=by or self.boss, id=hurts, x=0, z=0, f=0.0, on=on, hits=[on], gives=self.g(on, gives))

    def g(self, who, gives): return [[who, s, d, 0] for s, d in gives] if gives else None

    def aoe(self, hit, aid, shape, x=0.0, z=0.0, f=0.0, s=0.0, base=300, name="", by=None, keep=None, like=None, mark=None, dd=True, cast_id=None, gives=None, hits=None, spin=None):
        """Something on the floor to keep out of. by: who casts it (an unseen helper otherwise)."""
        d = DRAWN.get(aid); real = REAL.get(cast_id or aid)
        if s and real and real[0] and not (by or mark or like) and self.F.key not in OURS and min(abs(s - real[0]), abs(s - real[1])) > 0.6: s = min(real[1], hit - 0.5)      # on the floor as long as it really is
        if shape["Kind"] == "rect2" and d and d[0] == 12 and d[1] >= shape["Length"] and not (by or mark or like):
            # The game draws it ahead of its caster only: cast from the far end, not from the middle.
            a = math.radians(f); ax, az = math.sin(a), -math.cos(a)
            back = shape["Length"] if abs(d[1] - 2 * shape["Length"]) < 1 else x * ax + z * az + d[1] / 2
            x, z, shape = x - ax * back, z - az * back, dict(Kind="rect", Length=float(d[1]), HalfWidth=shape["HalfWidth"])
        self.F.info(aid, name or "avoidable", base, shape)
        who = by or self.helper(hit - max(s, 0.3), hit, x, z, f, mark=mark)
        if s: self.E(hit - s, "cast", a=who, id=cast_id or aid, s=max(0.2, s - 0.3), f=f, like=like)
        if s and by == self.boss: self.busy.append((hit - s, hit + 0.6))
        own = by is not None or mark is not None
        g = list(gives or []) + ([(DDOWN, 20.0)] if dd and base else [])
        return self.E(hit, "act", a=who, id=aid, x=0 if own else self.X(x), z=0 if own else self.Z(z), f=f, keep=keep, like=like, spin=spin, gives=self.g("T1", g), hits=hits,
               at=f"mark:{mark}" if mark else None)

    def save(self, t, seats, d, vfx=1013):
        """Where these stand now, to be put back there by rewind()."""
        self.E(t, "save", id=vfx, hits=list(seats)); self.status(t, seats, 2452, d)
    def rewind(self, t): self.E(t, "rewind", id=8488)          # the clip they are drawn back in
    def head(self, t, who, side, d):
        """Off it flies, half round the room by the east (1) or the west (-1); not touched twice in d seconds, a wipe."""
        self.E(t, "head", a=who, f=float(side), d=d)
    def vfx(self, t, i, x, z): self.E(t, "vfx", id=i, x=self.X(x), z=self.Z(z))
    def drop(self, t, key, seat, l=None, f=None): self.E(t, "mark", a=key, who=seat, l=l, f=f)      # l: so far ahead of them, who are to face f

    def spread(self, hit, aid, seats, r, base=190, name="", s=0.0, icon=None, gives=None, icon_at=None, by=None, lands=False):
        """One each on these seats, not to be shared."""
        self.F.info(aid, name or "spread", base, circle(r, Centre="target"), **({"Lands": True} if lands else {}))
        for seat in seats:
            who = by or self.helper(hit - max(s, 0.3), hit, 0, 0, on=seat)
            if s: self.E(hit - s, "cast", a=who, id=aid, s=max(0.2, s - 0.3), f=0.0, on=seat)
            if icon: self.E(icon_at if icon_at is not None else hit - max(s, 5.0), "icon", who=seat, id=icon)
            self.E(hit, "act", one=True, a=who, id=aid, x=0, z=0, f=0.0, on=seat, hits=[seat], gives=self.g(seat, gives))

    def stack(self, hit, aid, on, members, r=6.0, base=None, name="", s=0.0, icon=None, gives=None, icon_at=None, shape=None, by=None, lands=False):
        """Shared by `members`, centred on one of them. base is the whole of it."""
        base = base or {8: 1300, 4: 720, 3: 560, 2: 380}.get(len(members), 170 * len(members))
        self.F.info(aid, name or "stack", base, shape or circle(r, Centre="target"), Split=True, **({"AimFirst": True} if shape else {}), **({"Lands": True} if lands else {}))
        who = by or self.helper(hit - max(s, 0.3), hit, 0, 0, on=None if shape else on)
        if s: self.E(hit - s, "cast", a=who, id=aid, s=max(0.2, s - 0.3), f=0.0, on=on)
        if icon: self.E(icon_at if icon_at is not None else hit - max(s, 5.0), "icon", who=on, id=icon)
        self.E(hit, "act", one=True, a=who, id=aid, x=0, z=0, f=0.0, on=on, hits=list(members), gives=self.g(on, gives))

    def aimed(self, hit, aid, shape, seats, x=0.0, z=0.0, base=190, name="", s=0.0, by=None, gives=None, keep=None, icon=None, tank=False, copies=None):
        """A cone or a line from a spot (or from `by`) at each of these seats. copies: (enemy, name), a copy of the
        caster for each, there only to do it (a move that vanishes would take the boss with it)."""
        self.F.info(aid, name or "aimed", base, shape, AimFirst=True)
        for i, seat in enumerate(seats):
            if copies: who = self.enemy(hit - 0.7, f"CP{int(hit * 10)}{seat}", copies[0], copies[1], x, z, CLOCK[seat], until=hit + 3.0)
            else: who = by or self.helper(hit - max(s, 0.3), hit, x, z)
            if s: self.E(hit - s, "cast", a=who, id=aid, s=max(0.2, s - 0.3), f=0.0, on=seat)
            if icon: self.E(hit - max(s, 5.0), "icon", who=seat, id=icon)
            self.E(hit, "act", one=True, a=who, id=aid, x=0, z=0, f=0.0, on=seat, hits=[seat], gives=self.g(seat, gives), keep=f"{keep}{i}" if keep else None)

    def baited(self, hit, aid, shape, order, x=0.0, z=0.0, base=190, name="", by=None, gives=None, keep=None, stands=None, From="caster"):
        """As aimed, on whoever is nearest or farthest as it goes off. stands: who the plan has take each (for the bots)."""
        self.F.info(aid, name or "baited", base, shape, AimFirst=shape["Kind"] in ("cone", "rect"))
        known = self.F.ranged.get(str(aid))
        if known and known["Order"] != list(order): raise ValueError(f"{self.F.key}: {aid} baited two ways")
        self.F.ranged[str(aid)] = dict(From=From, Order=list(order), With=[], Shuffle=False)
        for i in range(len(order)):
            who = by or self.helper(hit - 0.3, hit, x, z)
            self.E(hit, "act", one=True, a=who, id=aid, x=0, z=0, f=0.0, hits=[stands[i]] if stands else [], on=stands[i] if stands else None, gives=self.g("T1", gives), keep=f"{keep}{i}" if keep else None)

    def tower(self, hit, aid, x, z, r, seats, s=0.0, base=170, name="", count=None, fail=300, gives=None, exact=False, knock=None, need=None):
        if knock: self.F.knocks[str(aid)] = dict(Distance=knock, From="caster", Delay=0.3, All=False)
        n = count or len(seats)
        self.F.info(aid, name or "tower", base * n if n > 1 else base, circle(r, Centre="caster"), **({"Split": True} if n > 1 else {}))
        rule = dict(Assigned=True, Count=need or n, Max=n if exact else 0, Unsoaked=fail)
        if self.F.soaks.setdefault(str(aid), rule) != rule: raise ValueError(f"{self.F.key}: tower {aid} soaked two ways")
        # Many draw nothing of their own (the duty puts the tower up some other way): the plain marker, then.
        mark = None if DRAWN.get(aid, [0] * 4)[3] and s else tower_marker(n, r)
        if mark: s = s or 5.0
        who = self.helper(hit - max(s, 0.3), hit, x, z)
        if s: self.E(hit - s, "cast", a=who, id=mark or aid, s=max(0.2, s - 0.3), f=0.0)
        return self.E(hit, "act", one=True, a=who, id=aid, x=self.X(x), z=self.Z(z), f=0.0, hits=list(seats), gives=self.g(seats[0], gives))

    def push(self, hit, aid, dist, x=0.0, z=0.0, s=0.0, base=0, name="", by=None, facing=None, shape=None, delay=0.3):
        """A knockback on everyone, from a spot or all one way (facing)."""
        self.F.info(aid, name or "knockback", base, shape or circle(100.0, Centre="caster"))
        self.F.knocks[str(aid)] = dict(Distance=dist, From="facing" if facing is not None else "caster", Delay=delay, All=shape is None)
        who = by or self.helper(hit - max(s, 0.3), hit, x, z, facing or 0.0)
        if s: self.E(hit - s, "cast", a=who, id=aid, s=max(0.2, s - 0.3), f=facing or 0.0)
        self.E(hit, "act", a=who, id=aid, x=self.X(x), z=self.Z(z), f=facing or 0.0, hits=list(ALL) if base else None)

    def enrage(self, hit, aid, s, name="Enrage", after=None):
        self.cast(hit, aid, s)
        self.F.info(after or aid, name, 9999, circle(100.0, Centre="caster"), Percent=9999.0, TankPercent=9999.0)
        self.E(hit, "act", a=self.boss, id=after or aid, x=0, z=0, f=0.0)

    def charge(self, hit, aid, x, z, tx, tz, width, base=300, name="charge", s=0.0, dd=True):
        self.F.info(aid, name, base, dict(Kind="charge", HalfWidth=width / 2.0))
        f = deg(tx - x, tz - z)
        who = self.helper(hit - max(s, 0.3), hit, x, z, f)
        if s: self.E(hit - s, "cast", a=who, id=aid, s=max(0.2, s - 0.3), f=f)
        self.E(hit, "act", a=who, id=aid, x=self.X(x), z=self.Z(z), ax=self.X(tx), az=self.Z(tz), f=f, gives=self.g("T1", [(DDOWN, 20.0)] if dd else None))

    def tanks_shared(self, hit, aid, s, base=1900, name="", after=None, delay=0.0, r=6.0, icon=259, spot=(0, -8), cast=True):
        """A buster both tanks take together, the party out of it."""
        if s and cast: self.cast(hit, aid, s)
        hurts = after or aid
        self.F.info(hurts, name or "shared tankbuster", base, circle(r, Centre="target"), Split=True, Share="tanks")
        if icon: self.icon(hit - max(s, 4.0), "T1", icon)
        who = self.helper(hit + delay - 0.3, hit + delay, 0, 0, on="T1")
        self.E(hit + delay, "act", a=who, id=hurts, x=0, z=0, f=0.0, on="T1", hits=["T1", "T2"])
        if spot:
            self.camp(hit + delay, [(TANKS, spot)])
            self.go(hit + delay, {s: (((i % 3) - 1) * 3.0, abs(spot[1]) * 0.6 + 2 * (i // 3)) for i, s in enumerate(HEALS + DPS)})

    def spread8(self, hit, aid, r=6.0, by_ring=None, **k):
        self.spread(hit, aid, ALL, r, **k)
        if by_ring: self.go(hit, {s: at(CLOCK[s] + by_ring[1], by_ring[0]) for s in ALL})

    # ---- marks on people
    def status(self, t, seats, sid, d, par=0):
        for seat in ([seats] if isinstance(seats, str) else seats): self.E(t, "status", who=seat, id=sid, d=d, par=par)
    def unstatus(self, t, seats, sid):
        for seat in ([seats] if isinstance(seats, str) else seats): self.E(t, "unstatus", who=seat, id=sid)
    def icon(self, t, seats, iid):
        for seat in ([seats] if isinstance(seats, str) else seats): self.E(t, "icon", who=seat, id=iid)
    def tether(self, t, a, b, tid, d): self.E(t, "tether", a=a, b=b, id=tid, d=d)
    def map(self, t, i, val): self.E(t, "map", i=i, val=val)
    def sky(self, t, wid, fade=1.0): self.E(t, "weather", id=wid, d=fade)
    def director(self, t, val, cat=0x8000000D):
        """What the duty itself tells the arena (some floors break on this, not on a map effect)."""
        self.E(t, "director", id=cat, val=val)

    # ---- the floor
    def zone(self, t, key, kind, x, z, s, l=0.0, f=0.0, d=0.0, kills=True, hurts=None, why=None, mark=None, count=None):
        self.E(t, "zone", i=count, at=f"mark:{mark}" if mark else None, a=key, n=kind, x=self.X(x), z=self.Z(z), s=s, l=l, f=f, d=d, v=kills, od=hurts, text=why)
    def unzone(self, t, key): self.E(t, "unzone", a=key)

    # ---- where the bots stand: there by `by`, until `until`
    def go(self, by, where, until=None, exact=False):
        for seat, (x, z) in where.items(): self.spots.append([by, until or by + 0.4, seat, x, z, exact])

    def clock(self, by, r=8.0, off=0.0, until=None, seats=ALL):
        self.go(by, {s: at(CLOCK[s] + off, r) for s in seats}, until)
    def camp(self, by, groups, until=None, exact=False):
        """Groups together on a spot each: [(seats, (x, z)), ...]"""
        w = {}
        for seats, (x, z) in groups:
            for i, s in enumerate(seats):
                a = at(i * 360.0 / max(1, len(seats)), 0.5 if len(seats) > 1 else 0.0)
                w[s] = (x + a[0], z + a[1])
        self.go(by, w, until, exact)

    def alone(self):
        """Whoever takes something meant for one person is ten times weaker to the next such thing: for up to three
        seconds, but never into the next one the fight itself has them take."""
        def seats(e): return set(TANKS) if e.get("on") in ("MT", "OT") else set(e.get("hits") or ALL)
        mine = [e for e in self.ev if e["k"] == "act" and e.pop("one", None)]
        for e in mine:
            who = seats(e); gaps = [x["t"] - e["t"] for x in mine if x is not e and x["t"] >= e["t"] - 0.35 and who & seats(x)]
            room = min((abs(g) for g in gaps), default=99.0)
            if room < 0.35: continue
            e["one"] = True
            if room > 1.4: e["vuln"] = round(min(e.pop("long", 3.0), room - 0.5), 2)
        # Which of those aimed at the nearest takes which is only known as they go off: all as the shortest of them.
        for e in mine:
            if str(e["id"]) in self.F.ranged and "vuln" in e: e["vuln"] = min(x["vuln"] for x in mine if x["id"] == e["id"] and abs(x["t"] - e["t"]) < 0.1 and "vuln" in x)

    def visuals(self):
        """Every cast bar ends in its move, and whoever a move makes vanish comes back before they next do anything."""
        # Nobody can do anything before they are there: whoever starts casting as they arrive arrives a little sooner.
        came = {}
        for e in self.ev:
            if e["k"] == "spawn": came.setdefault(e["a"], []).append(e)
        for e in self.ev:
            if e["k"] not in ("cast", "act", "play") or e.get("a") not in came: continue
            spawns = came[e["a"]]
            if any(s["t"] <= max(0.0, e["t"] - 0.35) for s in spawns): continue
            first = min(spawns, key=lambda s: s["t"]); first["t"] = round(max(0.05, e["t"] - 0.8), 2)
            self.actors[e["a"]]["First"] = first["t"]
        gone = {}
        for e in self.ev:
            if e["k"] == "gone": gone.setdefault(e["a"], []).append(e["t"])
        for hit, aid, by, on in self.finishes:
            if self.actors.get(by, {}).get("Hidden"): continue
            if any(e["k"] == "act" and e.get("a") == by and e["id"] == aid and -1.0 < e["t"] - hit < 2.5 for e in self.ev): continue
            self.E(hit, "play", a=by, id=aid, on=on)
            for e in self.ev:      # not taken off the field in the middle of it
                if e["k"] == "gone" and e["a"] == by and hit - 0.5 <= e["t"] < hit + 1.5: e["t"] = round(hit + 1.5, 2)
        # A move of the boss's own body, done by an unseen helper on someone: nobody is seen doing it. The boss is.
        up = sorted({e["t"] for e in self.ev if e["k"] in ("act", "play") and e.get("a") == BOSS})
        for e in list(self.ev):
            if e["k"] != "act" or not self.actors.get(e.get("a"), {}).get("Hidden"): continue
            doer = self.doer(e)
            if doer:
                seen = [x["t"] for x in self.ev if x["k"] in ("act", "play") and x.get("a") == doer and abs(x["t"] - e["t"]) < 0.4]
                if seen: continue
                on = e.get("on") if e.get("on") not in ("MT", "OT") else None
                near = [x for x in self.ev if x.get("a") == doer and x["k"] in ("spawn", "put", "walk") and x["t"] <= e["t"]]
                near = max(near, key=lambda x: x["t"])
                if not on and doer != BOSS and not e.get("like") and e.get("x") and math.dist((near["x"], near["z"]), (e["x"], e["z"])) < 2.0: self.E(e["t"] - 0.05, "turn", a=doer, f=float(e.get("f") or 0.0))
                self.E(e["t"], "play", a=doer, id=e["id"], on=on)
                if doer == BOSS: up.append(e["t"])
                continue
            if not (e.get("on") or e.get("hits")): continue
            if "[SKL_ID]" not in DRAWN.get(e["id"], [0] * 5 + [""])[5] or vanishes(e["id"]) or appears(e["id"]) or any(abs(t - e["t"]) < 0.4 for t in up): continue
            on = e.get("on"); self.E(e["t"], "play", a=BOSS, id=e["id"], on=on if on not in ("MT", "OT") else None); up.append(e["t"])
        for a, info in self.actors.items():
            if info.get("Hidden"): continue
            does = sorted((e["t"], e["id"]) for e in self.ev if e.get("a") == a and e["k"] in ("act", "cast", "play"))
            for i, (t, aid) in enumerate(does):
                if not vanishes(aid) or not any(e["k"] in ("act", "play") and e.get("a") == a and e["id"] == aid and e["t"] == t for e in self.ev): continue
                if any(e["k"] == "line" and e.get("a") == a and e.get("off") and -0.5 < e["t"] - t < 1.0 for e in self.ev): continue      # gone for good, until it is said to be back
                after = next(((u, b) for u, b in does[i + 1:] if u > t + 0.05), None)
                if after is None and a != BOSS or after and appears(after[1]): continue
                if any(t < g <= (after[0] if after else 1e9) for g in gone.get(a, [])): continue
                back = min(t + 4.0, after[0] - 0.8) if after else t + 4.0
                if t + 0.4 < back < self.F.length - 2: self.E(back, "line", a=a, id=COMES_BACK)

    def doer(self, e):
        """Whose body makes this move in the real thing, if they are on the field: the nearest of them to where it comes from."""
        real = REAL.get(e["id"])
        if not real or 0x233C in real[2] or "[SKL_ID]" not in DRAWN.get(e["id"], [0] * 5 + [""])[5]: return None
        here, leaves, away = {}, {}, {}
        for x in self.ev:
            if x["k"] == "gone" and x["t"] >= e["t"] - 0.01: leaves[x["a"]] = min(x["t"], leaves.get(x["a"], 1e9))
        for x in sorted(self.ev, key=lambda x: x["t"]):
            if x["t"] > e["t"] + 0.01: break
            a = x.get("a")
            if a not in self.actors or self.actors[a].get("Hidden") and a != e.get("a"): continue
            if x["k"] in ("spawn", "put", "walk"): here[a] = (x["x"], x["z"])
            elif x["k"] == "gone": here.pop(a, None)
            elif x["k"] == "line" and x["id"] in (7737, 7738) and x.get("off"): away[a] = here.pop(a, None)      # off the field (leave)
            elif x["k"] == "line" and x["id"] == 7747 and away.get(a): here.setdefault(a, away.pop(a))
        at_ = (e["x"], e["z"]) if e.get("x") else here.get(e.get("a"))
        them = [a for a, i in self.actors.items() if a in here and not i.get("Hidden") and (i.get("Base") in real[2] or a == BOSS and self.F.boss in real[2])]
        if not them: return None
        # Something sent at someone (an orb): the one that is gone with it. Otherwise the nearest to where it comes from.
        if len(them) > 1:
            taken = {x["a"] for x in self.ev if x["k"] in ("act", "play") and x.get("a") in them and abs(x["t"] - e["t"]) < 0.4}
            them = [a for a in them if a not in taken]
            if not them: return None
            # Whoever's cast bar has just ended in it.
            bar = [x["a"] for x in self.ev if x["k"] == "cast" and x["a"] in them and -0.6 < e["t"] - (x["t"] + x["s"] + 0.3) < 1.7 and abs(x["id"] - e["id"]) <= 3]
            if bar: return min(bar, key=lambda a: math.dist(here[a], at_) if at_ and not e.get("on") else 0)
        if e.get("on") and len(them) > 1:
            first = min(them, key=lambda a: leaves.get(a, 1e9))
            return first if leaves.get(first, 1e9) - e["t"] < 3.0 else None
        info = self.F.actions.get(str(e["id"]), {})
        if at_ and info.get("Kind") in ("rect", "rect2"):
            # Anyone standing along its line will do: long ones are cast from their far end.
            f = math.radians(e.get("f") or 0.0); ax, az = math.sin(f), -math.cos(f)
            def off(a): dx, dz = here[a][0] - at_[0], here[a][1] - at_[1]; return abs(dx * az - dz * ax) if -12 < dx * ax + dz * az < info["Length"] + 2 else 99.0
            along = [a for a in them if off(a) < 1.5]
            if along: return min(along, key=lambda a: math.dist(here[a], at_))
        best = min(them, key=lambda a: math.dist(here[a], at_) if at_ else 0)
        # Another of them a way off is not the one that did it (a wave that has left its caster behind).
        return best if best == BOSS or not at_ or math.dist(here[best], at_) < 15.0 or len(them) == 1 else None

    def bars(self):
        """Cast bars as long as they really are, where there is the time for it; none where there is none."""
        if self.F.key in OURS: return
        mine = {}
        for e in self.ev:
            if e.get("a") in self.actors and e["k"] in ("spawn", "cast", "act", "play"): mine.setdefault(e["a"], []).append(e)
        for a, L in mine.items():
            if self.actors[a].get("Hidden"): continue
            L.sort(key=lambda e: e["t"])
            for e in [x for x in L if x["k"] == "cast"]:
                real = REAL.get(e["id"])
                if not real or real[0] is None or e.get("like"): continue
                now = e["s"] + 0.3; end = e["t"] + now
                if real[0] == 0: self.ev.remove(e); continue
                if min(abs(now - real[0]), abs(now - real[1])) <= 0.6: continue
                free = max([x["t"] + (0.4 if x["k"] == "spawn" else x["s"] + 0.5 if x["k"] == "cast" else 0.7) for x in L if x is not e and x["t"] < e["t"]] or [0.3])
                start = max(end - real[0], min(free, e["t"])) if real[0] > now else end - real[0]
                was = e["t"]; e["t"], e["s"] = round(start, 2), round(max(0.2, end - start - 0.3), 2)
                for x in self.ev:
                    if x["k"] == "turn" and x.get("a") == a and abs(x["t"] - (was - 0.05)) < 0.02: x["t"] = round(max(0.0, start - 0.05), 2)
                if a == BOSS: self.busy.append((start, end))

    def gait(self):
        """Nobody is in one place and then in another: a jump goes with the move that makes it, and the model lands a moment after."""
        hops = HOPS.get(self.F.territory, {})
        for a, info in self.actors.items():
            if info.get("Hidden"): continue
            hop = hops.get(info.get("Base"), 0) or (hops.get(0, 0) if a == BOSS else 0)
            L = sorted((e for e in self.ev if e.get("a") == a and e["k"] in ("spawn", "put", "walk", "act", "play", "cast", "gone")), key=lambda e: (e["t"], e["k"] not in ("spawn", "put", "walk")))
            at_, came = None, 0.0
            auto = self.F.auto
            for n, e in enumerate(L):
                if e["k"] == "spawn": at_, came = (e["x"], e["z"]), e["t"]; continue
                if e["k"] not in ("put", "walk"): continue
                if e.pop("warp", None): at_ = (e["x"], e["z"]); continue
                far = math.dist(at_, (e["x"], e["z"])) if at_ else 0.0; at_ = (e["x"], e["z"]); t = was = e["t"]
                if far <= 1.5 or t <= max(0.3, came + 0.05) or e["k"] == "walk" and (e.get("s") or 6) < 40: continue
                own = [x for x in L if x["k"] in ("act", "play") and x["id"] != auto and "[SKL_ID]" in DRAWN.get(x["id"], [0] * 5 + [""])[5]]
                gone = [x for x in own if vanishes(x["id"]) and -4.0 < x["t"] - t <= 0.05]
                with_ = [x for x in own if -0.3 <= x["t"] - t <= 0.6 and not vanishes(x["id"]) and not appears(x["id"])]
                casting = any(x["k"] == "cast" and x["t"] < t - 0.05 < x["t"] + x["s"] for x in L)
                if gone: continue
                if with_: e["k"] = "put"; e["v"] = True; e["s"] = round(max(0.3, with_[0]["t"] - t + 0.45), 2); continue
                if hop and not casting:
                    after = next((x["t"] for x in L[n + 1:] if x["k"] in ("act", "play", "cast", "put", "walk") and x["t"] > t - 0.01), 1e9)
                    before = max([x["t"] + (x["s"] + 0.4 if x["k"] == "cast" else 0.6) for x in L[:n] if x["k"] in ("act", "play", "cast", "spawn", "put") and x["t"] <= t] or [0.0]) if L[:n] else 0.0
                    if after - t < 1.0: t = max(min(t, before), after - 1.0)
                    e.update(k="put", t=round(t, 2), v=True, id=hop, s=round(min(0.9, max(0.35, after - t - 0.05)), 2))
                    if a == BOSS: self.busy.append((t - 0.3, t + 1.0))
                elif casting:
                    # In the middle of a bar: there first, and the bar after it.
                    bar = next(x for x in L if x["k"] == "cast" and x["t"] < t - 0.05 < x["t"] + x["s"]); ends = bar["t"] + bar["s"]
                    before = max([x["t"] + (x["s"] + 0.4 if x["k"] == "cast" else 0.5) for x in L if x["k"] in ("act", "play", "cast", "spawn", "put") and x is not bar and x["t"] < bar["t"]] or [0.0])
                    t = max(before, bar["t"] - 0.95); start = max(bar["t"], t + 0.95)
                    if ends - start < 1.0: continue
                    bar["t"], bar["s"] = round(start, 2), round(ends - start, 2)
                    if hop: e.update(k="put", t=round(t, 2), v=True, id=hop, s=0.9)
                    else: e.update(k="walk", t=round(t, 2), s=round(min(16.0, max(6.0, far / 0.95)), 1))
                    for x in self.ev:
                        if x["k"] == "front" and a == BOSS and abs(x["t"] - was) < 0.02 or x["k"] == "turn" and x.get("a") == a and t - 0.1 < x["t"] < start: x["t"] = round(t + 0.02 if x["k"] == "front" else start - 0.02, 2)
                elif e["k"] == "put":
                    # No jump of theirs is known: they run.
                    after = next((x["t"] for x in L[n + 1:] if x["k"] in ("act", "play", "cast", "put", "walk") and x["t"] > t + 0.01), t + 2.0)
                    pace = min(14.0, max(6.0, far / max(0.3, min(2.0, after - t - 0.1)))); need = far / pace
                    if after - t < need:
                        before = max([x["t"] + (x["s"] + 0.4 if x["k"] == "cast" else 0.7) for x in L[:n] if x["k"] in ("act", "play", "cast", "spawn")] or [0.0]); t = max(before, after - need)
                    e.update(k="walk", t=round(min(t, e["t"]), 2), s=round(pace, 1))

        # Gone only once its last move has been seen.
        for e in self.ev:
            if e["k"] != "gone" or self.actors.get(e["a"], {}).get("Hidden", True): continue
            last = max((x["t"] for x in self.ev if x.get("a") == e["a"] and x["k"] in ("act", "play") and x["t"] <= e["t"] and not vanishes(x["id"])), default=None)
            if last is not None and e["t"] - last < 1.2: e["t"] = round(last + 1.2, 2)

    def left_by(self):
        """A debuff given just as an attack lands on its holder is that attack's doing: whoever it catches has it."""
        acts = [e for e in self.ev if e["k"] == "act" and e.get("hits") and len(e["hits"]) < 8 and not (self.F.actions.get(str(e["id"])) or {}).get("Auto")]
        for e in self.ev:
            if e["k"] != "status" or e.get("who") not in ALL or e.get("via") is not None or e["id"] in getattr(self.F, "keeps", ()): continue
            by = [a for a in acts if -0.001 <= e["t"] - a["t"] <= 0.35 and e["who"] in a["hits"]]
            if by: e["via"] = max(by, key=lambda a: a["t"])["id"]

    def finish(self):
        F = self.F
        # What an attack does to whoever has a debuff on, or lacks one, and what it takes off them: {attack: [debuffs]}.
        for aid, sid in getattr(F, "takes", {}).items():
            if str(aid) in F.actions: F.actions[str(aid)]["Takes"] = sid
        for aid, share in getattr(F, "apart", {}).items():
            if str(aid) in F.actions: F.actions[str(aid)]["Apart"] = share
        for field in ("Bane", "Only", "Purge", "Wreck", "Kills"):
            for aid, ids in getattr(F, field.lower(), {}).items():
                if str(aid) in F.actions: F.actions[str(aid)][field] = list(ids)
        # Shared by too few: a debuff each (fight.short: the debuff, and how many each attack is for).
        for aid, n in getattr(F, "short", (0, {}))[1].items():
            if str(aid) in F.actions: F.actions[str(aid)].update(Need=n, Short=F.short[0])
        if self.stretches:
            import solve
            for t0, t1, only in sorted(self.stretches, key=lambda x: x[0]): solve.solve(self, t0, t1, only)
        thrown_ = [(e["t"], e["t"] + k.get("Delay", 0.3) + max(0.3, k["Distance"] / 20.0) + 0.08, None if k.get("All") or not e.get("hits") else set(e["hits"])) for e in self.ev if e["k"] == "act" and (k := F.knocks.get(str(e["id"]))) and not k.get("Faced")]
        for seat in ALL:
            mine = sorted((s for s in self.spots if s[2] == seat), key=lambda s: s[0])
            free, pos = 0.0, None
            for i, (by, until, _, x, z, exact) in enumerate(mine):
                if i + 1 < len(mine):
                    gap = math.hypot(mine[i + 1][3] - x, mine[i + 1][4] - z)
                    until = min(until, max(by + 0.1, mine[i + 1][0] - gap / 7.6 - 0.15))
                start = free if exact == "hold" else max(free, by - 7.0)
                # Nobody sets off while they are about to be thrown, or in the air.
                start = max([start] + [down for thrown, down, whom in thrown_ if (whom is None or seat in whom) and start < down and thrown < by - 0.5 and down < by + 0.05])
                if pos is not None and math.hypot(x - pos[0], z - pos[1]) / 6.3 > by - free + 0.4:
                    self.warn.append(f"{by:.1f}s {seat}: {math.hypot(x - pos[0], z - pos[1]):.0f}y in {by - free:.1f}s")
                self.E(start, "spot", who=seat, x=self.X(x), z=self.Z(z), d=until - start, s=max(0.01, by - start), rel=2 if exact in ("soft", "hold") else 1 if exact else None, at=exact if isinstance(exact, str) and exact not in ("soft", "hold") else None)
                free, pos = until + 0.01, (x, z)
        self.left_by(); self.alone(); self.bars(); self.visuals(); self.gait()
        if F.auto:
            F.info(F.auto, "", F.auto_base, SINGLE, Auto=True)
            t = 1.5
            gone = sorted((e["t"], e["v"]) for e in self.ev if e["k"] == "tg" and e["a"] == BOSS)
            # No swing on top of a tank buster: the tank gets a moment to be healed.
            heavy = [e["t"] for e in self.ev if e["k"] == "act" and set(e.get("hits") or ["-"]) <= {"MT", "OT", "T1", "T2"} and (F.actions.get(str(e["id"])) or {}).get("Base", 0) >= 450_000]
            while t < F.length - 2:
                up = True
                for g, v in gone:
                    if g <= t: up = v
                if up and not any(a - 0.3 <= t <= b for a, b in self.busy) and not any(-1.6 < t - h < 2.6 for h in heavy):
                    self.E(t, "act", a=BOSS, id=F.auto, x=0, z=0, f=0.0, on="MT", hits=["MT"])
                t += F.auto_every
        order = {"spawn": 0, "zone": 1, "mark": 2, "put": 2, "tg": 2, "status": 3}
        self.ev.sort(key=lambda e: (e["t"], order.get(e["k"], 5)))
        return self


def inside(shape, ox, oz, f, x, z, grow=0.0):
    """Whether a spot is in a shape cast from (ox, oz) facing f."""
    dx, dz = x - ox, z - oz
    r = math.hypot(dx, dz); k = shape["Kind"]
    if k == "circle": return r <= shape["Radius"] + grow
    if k == "donut": return shape["Inner"] - grow <= r <= shape["Radius"] + grow
    if k == "cells":
        def hot(a, b):
            eighth = math.floor(((math.degrees(math.atan2(a, -b)) - f) % 360) / 45)
            return (eighth + (1 if math.hypot(a, b) > shape["Inner"] else 0)) % 2 == 0
        return any(hot(x + a, z + b) for a, b in ((0, 0), (grow, 0), (-grow, 0), (0, grow), (0, -grow)))
    if k == "checker":
        size = shape["HalfWidth"] * 2
        hot = lambda a, b: (math.floor(a / size) + math.floor(b / size)) % 2 == (1 if abs(f) > 45 else 0)
        return any(hot(x + a, z + b) for a, b in ((0, 0), (grow, 0), (-grow, 0), (0, grow), (0, -grow)))
    if k == "cone":
        off = abs((deg(dx, dz) - f + 180) % 360 - 180)
        return r <= shape["Length"] + grow and r >= shape.get("Inner", 0) and (r < 0.1 or off <= shape["HalfAngle"] + (math.degrees(math.asin(min(1, grow / r))) if grow and r > 0 else 0))
    a = math.radians(f); ax, az = math.sin(a), -math.cos(a)
    along, across = dx * ax + dz * az, abs(dx * az - dz * ax)
    w, l = shape["HalfWidth"] + grow, shape["Length"] + grow
    if k == "rect": return -grow <= along <= l and across <= w
    if k == "rect2": return abs(along) <= l and across <= w
    if k == "cross": return (abs(along) <= l and across <= w) or (across <= l and abs(along) <= w)
    return False


def route(p, hazards, start, t0, size=None, step=2.0, grow=0.9, near=(0.0, 0.0), speed=5.6, bad=None):
    """A way through attacks that come one after another. hazards: [(t, shape, x, z, f)]. Returns [(t, x, z)]: where
    to be as each goes off, moving no more than it must; None if there is none."""
    size = size or p.F.radius - 1.2
    n = int(size // step)
    cells = [(i * step, j * step) for i in range(-n, n + 1) for j in range(-n, n + 1)
             if (max(abs(i), abs(j)) * step <= size if p.F.square else math.hypot(i, j) * step <= size)]
    times = sorted({round(h[0], 2) for h in hazards})
    cost, back = {start: 0.0}, []
    now = t0
    for t in times:
        here = [h for h in hazards if round(h[0], 2) == t]
        ok = [c for c in cells if not any(inside(s, x, z, f, c[0], c[1], grow) for _, s, x, z, f in here) and not (bad and bad(t, *c))]
        reach = (t - now) * speed
        new, frm = {}, {}
        for c in ok:
            best = None
            for q, v in cost.items():
                d = math.hypot(c[0] - q[0], c[1] - q[1])
                if d > reach + 0.01: continue
                w = v + d + 0.02 * math.hypot(c[0] - near[0], c[1] - near[1])
                if best is None or w < best[0]: best = (w, q)
            if best: new[c], frm[c] = best
        if not new: return None
        back.append((t, frm)); cost, now = new, t
    c = min(cost, key=cost.get)
    path = []
    for t, frm in reversed(back):
        path.append((t, c[0], c[1])); c = frm[c]
    return path[::-1]


def clear(hazards, near, size, square=False, grow=1.0, step=1.0, apart=None, bad=None):
    """The spot nearest `near` that none of these cover: [(shape, x, z, f)]. apart: (spots, how far from them)."""
    best = None
    n = int(size // step)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, z = i * step, j * step
            if (max(abs(x), abs(z)) if square else math.hypot(x, z)) > size: continue
            if any(inside(s, a, b, f, x, z, grow) for s, a, b, f in hazards): continue
            if apart and any(math.hypot(x - a, z - b) < apart[1] for a, b in apart[0]): continue
            if bad and bad(x, z): continue
            d = math.hypot(x - near[0], z - near[1])
            if best is None or d < best[0]: best = (d, (x, z))
    return best[1] if best else near


def fan(hazards, r, n, grow=1.0, start=0.0):
    """n spots evenly round a circle, turned as little as it takes to clear what is coming."""
    for k in range(0, 61):
        for sign in (1, -1):
            a = start + sign * 1.5 * k
            spots = [at(a + 360.0 / n * i, r) for i in range(n)]
            if not any(inside(s, x, z, f, *q, grow) for q in spots for s, x, z, f in hazards): return spots
    return [at(start + 360.0 / n * i, r) for i in range(n)]


def follow(p, path, seats=ALL):
    """The party along a route, all together."""
    for i, (t, x, z) in enumerate(path):
        for j, s in enumerate(seats):
            a = at(j * 360.0 / len(seats), 0.4)
            p.go(t - 0.1, {s: (x + a[0], z + a[1])}, t + 0.15, exact=True)
