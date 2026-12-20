"""Chaos and Exdeath (Dancing Mad's third stretch) as a written fight: rolled pulls built from how the
recorded pulls run, never a recorded pull played back.

usage: dmu_ce_script.py <Replays/dmu.json>   (replaces the stretch's pulls in place)

What is taken from the recordings (rec/dmu_ce_recorded.json, the three recorded pulls without positions):
what is cast and when, cast lengths, which attacks there are and from which actor, the statuses and markers
the game hands out, the arena's own spots (where the crystals and black holes can be, the Kefka copies' ring).

What is rolled for every pull, never copied:
  - who gets what: every handout (Epic/Fated Hero, winds, places in line, markers, tethers) goes to a fresh
    shuffle of the seats (tanks among tanks, healers among healers, damage dealers among damage dealers)
  - where the crystals go: the three crystals take any three of the four corners, the arena turned or
    mirrored at random, and everything they set off turns with them
  - which recorded pull's timeline it follows (they differ a little in when things go off)
What is left out entirely: any movement of Kefka, Chaos or Exdeath (the tanks hold them), and anything aimed
at a recorded player's spot (an attack on a player goes where that player stands this run).
"""
import json, math, random, sys, os

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rec", "dmu_ce_recorded.json")
SEATS = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"]
GROUPS = [["T1", "T2"], ["H1", "H2"], ["D1", "D2", "D3", "D4"]]
BOSSES = {19504, 19506, 18475, 19508, 19509}   # Kefka (both forms), Chaos, Exdeath
CRYSTALS = {2015290, 2015291, 2015292}
C = 100.0
CORNERS = [(90.1, 90.1), (109.9, 90.1), (109.9, 109.9), (90.1, 109.9)]
CRYSTAL_FROM, CRYSTAL_TO = 66.0, 125.0         # the crystals' stretch: what they set off turns with them


def symmetry(rng):
    """One of the square's eight symmetries about the middle: (turns of 90 degrees, mirrored)."""
    return rng.randrange(4), rng.random() < 0.5


def apply_xy(sym, x, z):
    k, mirror = sym
    dx, dz = x - C, z - C
    if mirror: dx = -dx
    for _ in range(k): dx, dz = -dz, dx
    return round(C + dx, 2), round(C + dz, 2)


def apply_f(sym, f):
    """Compass degrees (0 north, clockwise) through the same symmetry."""
    k, mirror = sym
    if mirror: f = -f
    return round((f + 90.0 * k) % 360.0, 1)


def near_corner(x, z):
    return x is not None and z is not None and any(math.hypot(x - cx, z - cz) < 6.0 for cx, cz in CORNERS)


def build(src_variant, rng, n):
    perm = {}
    for g in GROUPS:
        sh = g[:]
        rng.shuffle(sh)
        perm.update(zip(g, sh))
    seat = lambda s: perm.get(s, s) if isinstance(s, str) else s
    sym = symmetry(rng)
    actors = src_variant["Actors"]
    base = lambda a: actors.get(a, {}).get("Base") if a else None
    hidden = lambda a: actors.get(a, {}).get("Hidden", False) if a else False
    events = []
    for e in src_variant["Events"]:
        k = e["k"]
        if k == "pos": continue
        # Kefka, Chaos and Exdeath are never walked as they were: their tanks hold them.
        if k in ("move", "put") and base(e.get("a")) in BOSSES: continue
        e = dict(e)
        for key in ("who", "on", "b", "seat"):
            if key in e: e[key] = seat(e[key])
        if "hits" in e and e["hits"]: e["hits"] = [seat(h) for h in e["hits"]]
        if "gives" in e and e["gives"]: e["gives"] = [[seat(g[0])] + list(g[1:]) for g in e["gives"]]
        # An attack aimed at a player goes where that player is this run (the engine places it on them).
        if k == "act" and e.get("on") in SEATS + ["MT", "OT"] and not hidden(e.get("a")):
            pass
        # The crystals and what they set off: turned and mirrored with this pull's roll.
        crystal_time = CRYSTAL_FROM <= e["t"] <= CRYSTAL_TO
        if (k == "obj" and e.get("id") in CRYSTALS) or (crystal_time and hidden(e.get("a")) and near_corner(e.get("x"), e.get("z"))):
            if e.get("x") is not None:
                e["x"], e["z"] = apply_xy(sym, e["x"], e["z"])
            if "f" in e and e["f"] is not None: e["f"] = apply_f(sym, e["f"])
            if k == "obj" and "rot" in e:
                # the object's own facing (0-65535 for a full turn, 0 = south) turns too
                deg = (e["rot"] / 65536.0) * 360.0
                deg = apply_f(sym, (180.0 - deg)) ; e["rot"] = int(((180.0 - deg) % 360.0) / 360.0 * 65536) % 65536
        events.append(e)
    events.sort(key=lambda e: e["t"])
    v = {k: src_variant[k] for k in src_variant if k not in ("Events", "Source")}
    v["Source"] = f"written/ce/{n}"
    v["Events"] = events
    return v


def main(path):
    d = json.load(open(path, encoding="utf-8-sig"))
    src = json.load(open(SRC))["Variants"]
    seg = next(s for s in d["Segments"] if s["Name"] == "Chaos and Exdeath")
    out = []
    for n in range(40):
        rng = random.Random(9000 + n)
        out.append(build(src[n % len(src)], rng, n))
    seg["Variants"] = out
    # The fire crystal knocks back the one it hits (and only them), from the crystal; the water one the same.
    for aid in ("47860", "47861"):
        if aid in d["Knockbacks"]:
            d["Knockbacks"][aid]["From"] = "caster"
    # Who gets Epic/Fated Hero and Exdeath's mark is this pull's roll (in the events), not who stands nearest.
    for rule in ("status:4192", "status:4194", "status:2998"):
        d["Rules"].pop(rule, None)
    json.dump(d, open(path, "w"), separators=(",", ":"))
    print(f"Chaos and Exdeath: {len(out)} written pulls")


if __name__ == "__main__":
    main(sys.argv[1])
