"""Whether a fight can be played by eye. The bots are told where to stand; a player only has what is on the screen.

    reads.py [key ...] [--rolls N] [--github]

Rolls a fight many times. Wherever an attack comes out differently from one pull to the next, something seen at least
LEAD seconds before has to tell which it will be: a marker on the same ground, somebody standing there, or a cast bar,
marker, tether, floor change or arrival (or two of them together) that is always the same for the same outcome.
unreadable  nothing on the screen gives it away in time
unmarked    a shared hit on someone picked at random with nothing on them
"""
import importlib, math, os, sys
from collections import defaultdict
from itertools import combinations
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import lib
LEAD, LOOK = 1.2, 30.0


def phases(key):
    m = importlib.import_module(key); return getattr(m, "PARTS", None) or [(m.FIGHT, m.pull)]


def rolls(key, n, part=0):
    F, pull = phases(key)[part]
    for i in range(n):
        p = lib.Pull(F, f"read/{key}/{i}"); pull(p); p.stretches = []; p.finish(); yield F, p


def watch(F, p):
    """What is seen: [(t, slot, value, (x, z), facing, seat)], and the hits: [(t, id, x, z, f, on, name)]."""
    seen, hits, at_ = [], [], {}
    shown = {a for a, i in p.actors.items() if not i.get("Hidden")}; rank = defaultdict(int)
    def see(t, k, value, xz=None, f=None, seat=None, extra=""):
        s = (round(t, 1), k, extra); n = rank[s]; rank[s] += 1; seen.append((t, s + (n,), value, xz, f, seat))
    for e in p.ev:
        k, a = e["k"], e.get("a")
        if k in ("spawn", "put", "move") and not e.get("at"): at_[a] = (e["x"], e["z"], e.get("f", 0.0))
        elif k == "put": at_.pop(a, None)
        if k in ("spawn", "move") and a in shown: x, z, f = at_[a]; see(e["t"], k, (p.actors[a]["Base"], round(x), round(z), round(f) % 360), (x, z), f, extra=p.actors[a]["Base"])
        elif k == "cast":
            x, z, f = at_.get(a, (None, None, None)); omen = lib.DRAWN.get(e["id"], [0] * 6)[3]
            if a in shown or omen: see(e["t"], k, (e["id"], None if x is None else (round(x), round(z)), round(e["f"]) % 360), None if x is None else (x, z), e["f"], e.get("on"))
        elif k == "walk" and a in shown: see(e["t"], k, (p.actors[a]["Base"], round(e["x"]), round(e["z"])), (e["x"], e["z"]), extra=p.actors[a]["Base"])
        elif k in ("icon", "status"): see(e["t"], k, (e["id"], e["who"], e.get("par")), seat=e["who"])
        elif k == "tether": see(e["t"], k, (e["id"], e["a"], e["b"]), seat=e["a"]); seen.append((e["t"], ("other end",), None, None, None, e["b"]))
        elif k == "map": see(e["t"], k, (e["i"], e["val"]))
        elif k in ("zone", "obj"): see(e["t"], k, tuple(sorted((n, round(v) if isinstance(v, float) else v) for n, v in e.items() if n not in ("t", "d", "k") and not isinstance(v, (list, dict)))), (e["x"], e["z"]) if "x" in e else None, e.get("f"))
        elif k == "act":
            info = F.actions.get(str(e["id"])) or {}
            # A move that hurts nobody is there to be seen: who makes it, or on what.
            if not info.get("Base") and (a in shown and e["id"] != F.auto or e.get("on") in shown): see(e["t"], k, (e["id"], e.get("on"), *map(round, (at_.get(a) or (0, 0))[:2])), extra=e["id"])
            if info.get("Auto") or not info.get("Base") or info["Base"] > 9e6 or info.get("Bait"): continue
            own = e["x"] == 0 and e["z"] == 0
            x, z = (at_.get(a) or (None, None))[:2] if own else (e["x"], e["z"])
            hits.append((e["t"], e["id"], x, z, e.get("f", 0.0) % 360, e.get("on"), info, bool(e.get("at")), len(e.get("hits") or [])))
    return seen, hits


def told(values, cues):
    """Whether one of these, or two together, always goes with one outcome (and says so in more than a few pulls)."""
    many = len(values)
    def fits(keys):
        out = defaultdict(set)
        for v, k in zip(values, keys): out[k].add(v)
        return all(len(s) == 1 for s in out.values()) and len(out) <= many / 3
    slots = {s for c in cues for s in c}
    cols = {s: [c.get(s) for c in cues] for s in slots}
    cols = {s: v for s, v in cols.items() if len(set(v)) > 1}
    if any(fits(v) for v in cols.values()): return True
    # Two together: only those that say something general, not a number of their own every pull.
    few = [v for v in cols.values() if len(set(v)) <= 16][:60]
    return any(fits(list(zip(a, b))) for a, b in combinations(few, 2))


def near(hit, seen):
    """The hit's own ground was shown: a marker or somebody on the spot, or on its line."""
    t, _, x, z, f, *_ = hit
    if x is None: return True
    for u, _, _, xz, g, _ in seen:
        if xz is None or not t - LOOK <= u <= t - LEAD: continue
        dx, dz = xz[0] - x, xz[1] - z
        if math.hypot(dx, dz) < 1.6 and not (abs(x - 100) < 1.6 and abs(z - 100) < 1.6): return True
        if hit[6]["Kind"] in ("rect", "rect2", "charge", "cone"):
            a = math.radians(f)
            if abs(dx * math.cos(a) + dz * math.sin(a)) < 1.6 and math.hypot(dx, dz) < 60 and (g is None or min(abs((g - f) % 180), 180 - abs((g - f) % 180)) < 3): return True
        # One of a row that sets off from a marker, the way it points or square to it (exaflares).
        if hit[6]["Kind"] == "circle" and f and g is not None and g % 45 == 0:
            for turn in (0, 90, 180, 270):
                a = math.radians(g + turn); ahead, aside = dx * -math.sin(a) + dz * math.cos(a), abs(dx * math.cos(a) + dz * math.sin(a))
                if aside < 1.6 and 0 < ahead < 60: return True
    return False


def read(key, n, part=0):
    pulls = [watch(F, p) for F, p in rolls(key, n, part)]; found = {}
    when = sorted({round(h[0], 1) for _, hs in pulls for h in hs})
    for t in when:
        here_ = [[h for h in hs if abs(h[0] - t) < 0.06 and not h[7]] for _, hs in pulls]
        ground = [[h for h in hs if not h[5] and h[8] < 6] for hs in here_]
        if sum(1 for g in ground if g) >= n / 3:
            cues = [{s: v for u, s, v, *_ in seen if v is not None and t - LOOK <= u <= t - LEAD} for seen, _ in pulls]
            what = [tuple(sorted(h[1] for h in g)) for g in ground]
            name = next(h[6]["Name"] for g in ground for h in g)
            if len(set(what)) > 1 and not told(what, cues): found[(t, "unreadable", name)] = f"which of {len(set(what))} it is"
            where = [tuple(sorted((round(h[2] or 0), round(h[3] or 0), round(h[4])) for h in g)) for g in ground]
            if len(set(where)) > 1 and not told(where, cues):
                blind = sum(1 for g, (seen, _) in zip(ground, pulls) if any(not near(h, seen) for h in g))
                if blind > n / 10: found[(t, "unreadable", name)] = found.get((t, "unreadable", name), "") + (" and " if (t, "unreadable", name) in found else "") + f"where it lands ({blind * 100 // n}% of pulls)"
        for hs, (seen, _) in zip(here_, pulls):
            for h in hs:
                # When all eight are in one of these, everyone knows theirs whoever it lands on.
                if h[5] and h[6].get("Split") and sum(x[8] for x in hs if x[1] == h[1]) < 8 and not any(s[5] == h[5] and t - LOOK <= s[0] <= t - LEAD for s in seen):
                    if len({x[5] for g in here_ for x in g if x[1] == h[1]}) > 1: found[(t, "unmarked", h[6]["Name"])] = "someone at random"
    return found


if __name__ == "__main__":
    args = sys.argv[1:]; n = 90
    if "--rolls" in args: i = args.index("--rolls"); n = int(args[i + 1]); del args[i:i + 2]
    keys = [a for a in args if not a.startswith("--")] or sorted(f[:-3] for f in os.listdir(here) if f[:1] in "pm" and f[1:2].isdigit() and "_" not in f and f.endswith(".py"))
    for key in keys:
        many = phases(key); found = {}
        for i, (F, _) in enumerate(many): found.update({(t, kind, (F.part_name + ": " if len(many) > 1 else "") + name): why for (t, kind, name), why in read(key, n if len(many) == 1 else min(n, 45), i).items()})
        text = f"{key} reads: " + ("everything is shown in time" if not found else f"{len(found)} to look at\n" + "\n".join(f"  {kind}: {name} at {t:.0f}s, {why}" for (t, kind, name), why in sorted(found.items())))
        print("::notice title=" + key + " reads::" + text.replace("%", "%25").replace("\n", "%0A") if "--github" in args else text, flush=True)
