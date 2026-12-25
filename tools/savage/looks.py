"""Whether what a fight does can be seen. Nothing here is drawn: it goes by what each move is set to show in the sheets.

    looks.py <Replays/key.json.gz ...> [--github]

early       a cast or a move from somebody who is not there yet, or no longer: it never happens
vanished    a move takes its caster off the screen and nothing brings them back before they act again
unfinished  a cast bar that ends in nothing
turned      a caster on a line it makes, but not standing along it
unseen      a move of somebody's body done by a helper nobody can see, and by nobody else
bare        a tower with nothing on the floor, and nobody standing there, to show where it is
lasting     a floor effect switched on and never off
elsewhere   the marker or effect is drawn on other ground than what gets hit
unannounced something to keep out of with nothing shown beforehand: no marker, no cast bar, nobody there, no floor
Exits 1 if there is anything but the last.

    looks.py --cut <key.json.gz>      prints a moment with a floor effect on, for the restart test
"""
import gzip, json, math, os, sys
from collections import defaultdict
here = os.path.dirname(os.path.abspath(__file__))
DRAWN = {int(k): v for k, v in json.load(open(os.path.join(here, "drawn.json"))).items()}
NONE = [0, 0, 0, 0, 0, ""]
# Looked into and left, and why: printed, not counted.
KNOWN = {
    ("dmu", "floor effect"): "the floors of its last phases and the ground Forsaken burns stay for good", ("dmu", ":L"): "the recording's own clones come and go between Ultima Blasters",
    ("dmu", ":K by 478"): "Kefka goes and comes back, as recorded",
    ("m4s1", "Witch Hunt"): "replicas do these in the real fight; where they stand has not been seen",
    ("m4s1", "Spark"): "the squares are the size BossMod gives, drawn from their middle",
    ("m10s", "Xtreme Spectacular"): "whose line it is and from where has not been seen; the strip left is by the guides",
    ("m11s", "Arcadion Avalanche"): "one side of the split floor, which is where it matters",
    ("fru", "floor effect"): "the rooms of its phases: up for as long as each lasts", ("fru", "Explosion (40320)"): "Pandora's towers, as in the fight of her own",
    ("fru", "The Path of"): "Pandora's lines, as in the fight of her own",
    ("top", "floor effect 10"): "the room of the later phases: up from Omega-M and Omega-F on, for good",
    ("top", "for Optical Laser"): "the eye does it, not her", ("top", "for Cosmo Arrow"): "lines from the walls: which way he is turned says nothing",
    ("dsr", "Dimensional Collapse"): "it is drawn as it starts, three yalms, and grows to nine",
    ("dsr", "Holy Comet"): "twenty is how far one can be felt that lands on another",
    ("tea", "Hidden Mine"): "three yalms is what sets it off, eight how far the blast is drawn",
    ("tea", "Temporal Prison"): "the arena's own pieces come up as the prisons (its objects' states)",
    ("p1s", "Spell"): "the cube's own line; the hit goes round whoever has it",
    ("p2s", "Kampeos Harma"): "charges: drawn along the way, hit at the end of it",
    ("p3s", "Ashplume"): "", ("p4s1", "Belone Bursts"): "an orb bursting on whoever walks into it", ("p4s2", "Water III"): "",
    ("p5s", "Topaz Poison"): "the stone's own mark; the pool it leaves is bigger", ("p7s", "Immortal's Obol"): "falls off: fifteen is where it stops being deadly",
    ("p7s", "floor effect 0"): "the fight ends out on the platforms", ("p8s1", "Trailblaze"): "everyone is thrown; only the middle is deadly", ("p8s1", "Sun's Pinion"): "",
    ("p10s", "Touchdown"): "twenty by BossMod", ("p12s1", "Advance"): "who stands on these towers has not been seen", ("m8s1", "Moonbeam"): "", ("m11s", "Cosmic Kiss"): "", ("m11s", "Explosion (46136)"): "",
}
REAL = {int(k): v for k, v in json.load(open(os.path.join(here, "real.json"))).items()}
unseen_really = lambda i: 0x233C in (REAL.get(i) or [0, 0, []])[2]      # an unseen caster does it in the real thing too


def ground(info, d):
    """How what is drawn differs from what is hit, or None. d: cast type, range, width."""
    kind, (ct, far, wide) = info.get("Kind"), d[:3]
    if not far: return None
    if kind == "circle" and far >= 45: return None      # weaker the further off, or on everyone: what is written is where it is still deadly
    if kind == "circle" and info["Radius"] >= 40: return None
    if kind == "circle" and ct in (2, 5) and info["Radius"] < 40 and abs(info["Radius"] - far) > 1: return f"a circle of {far} drawn, {info['Radius']:g} hit"
    if kind == "donut" and ct == 10 and info["Radius"] < 30 and abs(info["Radius"] - far) > 1: return f"a ring out to {far} drawn, {info['Radius']:g} hit"
    if kind == "circle" and ct in (4, 12): return "a line drawn, a circle hit"
    if kind == "rect2" and ct == 12: return f"a line of {far} drawn ahead of its caster only, {info['Length']:g} both ways hit"
    if kind in ("rect", "rect2") and ct in (4, 12) and wide and abs(info["HalfWidth"] * 2 - wide) > 1: return f"a line {wide} wide drawn, {info['HalfWidth'] * 2:g} hit"
    if kind == "rect" and ct == 12 and info["Length"] < 30 and abs(info["Length"] - far) > 2: return f"a line {far} long drawn, {info['Length']:g} hit"
    return None


def look(path, n=0):
    book = json.load(gzip.open(path)); acts = book["Actions"]; found = defaultdict(set)
    rolls = book["Segments"][n]["Variants"]
    about = path.replace("Replays", "Fights").replace(".json.gz", ".json"); rests = json.load(open(about)).get("FloorStates", {}) if os.path.exists(about) else {}
    for v in rolls:
        ev, who = v["Events"], v["Actors"]
        seen = {a for a, i in who.items() if not i.get("Hidden")}
        by, gone = defaultdict(list), defaultdict(list)
        for e in ev:
            if e.get("a") in seen and e["k"] in ("cast", "act", "play", "line"): by[e["a"]].append(e)
            if e["k"] == "gone": gone[e["a"]].append(e["t"])
        came = defaultdict(list)
        for e in ev:
            if e["k"] == "spawn": came[e["a"]].append(e["t"])
        for a, list_ in by.items():
            for e in list_:
                last = max((t for t in came[a] if t <= e["t"]), default=None)
                if e["k"] != "line" and (last is None or last > 1 and e["t"] < last + 0.3 or any(last < g < e["t"] for g in gone[a])): found["early"].add((e["t"], f"{e['k']} {e['id']} by {a}"))
        for a, list_ in by.items():
            for i, e in enumerate(list_):
                d = DRAWN.get(e["id"], NONE)
                if e["k"] == "cast" and not e.get("tell"):
                    end = e["t"] + e["s"]
                    if not any(x["k"] in ("act", "play") and x["id"] == e["id"] and -1.2 < x["t"] - end < 3 for x in list_): found["unfinished"].add((e["t"], f"{e['id']} by {a}")) if not v["Actors"][a].get("Add") and not any(e["t"] < g <= end + 0.1 for g in gone[a]) else None
                if e["k"] in ("act", "play") and "/hide/" in d[5]:
                    # Its own hits at the same moment are one move.
                    nxt = next((x for x in list_[i + 1:] if x["t"] > e["t"] + 0.05), None)
                    if nxt and nxt["k"] != "line" and "/show/" not in DRAWN.get(nxt["id"], NONE)[5] and not any(e["t"] < g <= nxt["t"] for g in gone[a]): found["vanished"].add((e["t"], f"{a} by {e['id']}, next does {nxt['id']} at {nxt['t']:.0f}s"))
        shown = sorted(e["t"] for e in ev if e["k"] in ("spawn", "icon", "tether", "map", "zone", "obj", "status") and (e["k"] != "spawn" or not e.get("hid")) or e["k"] == "cast" and (e["a"] in seen or DRAWN.get(e["id"], NONE)[3]))
        # Which way each stands when its move goes off, and the lines through it just after.
        way, at_, does = {}, {}, []
        for e in ev:
            if e["k"] in ("spawn", "put", "move", "turn") and e.get("a") in seen and not e.get("at"):
                way[e["a"]] = e.get("f", 0.0)
                if "x" in e: at_[e["a"]] = (e["x"], e["z"])
            if e["k"] in ("play", "act") and e.get("a") in at_ and e["id"] not in (0,) and "[SKL_ID]" in DRAWN.get(e["id"], NONE)[5] and not acts.get(str(e["id"]), {}).get("Auto"): does.append((e["t"], e["a"], e["id"], way[e["a"]], *at_[e["a"]]))
        for e in ev:
            info = acts.get(str(e["id"])) if e["k"] == "act" and e.get("a") not in seen and not e.get("on") else None
            if not info or info["Kind"] not in ("rect", "rect2") or not e["x"] or info["HalfWidth"] > 20: continue      # a wall of it rolling by is nobody's line
            a = math.radians(e.get("f", 0.0)); near = []
            for t, who_, aid, f, x, z in does:
                dx, dz = x - e["x"], z - e["z"]
                if 0 <= e["t"] - t < 2.4 and abs(dx * math.cos(a) + dz * math.sin(a)) < 1.0: near.append((min(abs(f - e["f"]) % 180, 180 - abs(f - e["f"]) % 180), who_, aid))
            if near and min(near)[0] > 10 and not any(abs(x[0] - e["t"]) < 2.4 and x[1] == min(near)[1] and acts.get(str(x[2]), {}).get("Kind") == "rect" for x in does) and not unseen_really(e["id"]): found["turned"].add((e["t"], f"{min(near)[1]} doing {min(near)[2]} for {info['Name']} ({e['id']})"))
        spot, marks = {}, []
        for e in ev:
            if e["k"] in ("spawn", "put", "move") and "x" in e and not e.get("at"): spot[e["a"]] = (e["x"], e["z"])
            if e["k"] == "cast" and (DRAWN.get(e["id"], NONE)[3] or e["id"] in (6049, 21266, 26392, 26393, 26394)) and e["a"] in spot: marks.append((e["t"], *spot[e["a"]]))
            # Pandora's towers are the arena's own (FRU).
            if e["k"] == "map" and book["Key"].startswith("pandora") and 51 <= e["i"] <= 53 and e["val"] == 0x00020001: marks.append((e["t"], *((93.94, 96.5), (106.06, 96.5), (100, 107))[e["i"] - 51]))
            if (e["k"] in ("obj", "zone") or e["k"] == "spawn" and not e.get("hid") and e["t"] > 1) and "x" in e: marks.append((e["t"], e["x"], e["z"]))
        for e in ev:
            if e["k"] == "act" and str(e["id"]) in book["Soaks"] and e["x"] and not any(e["t"] - 40 < t < e["t"] - 1 and abs(x - e["x"]) < 1.5 and abs(z - e["z"]) < 1.5 for t, x, z in marks):
                found["bare"].add((e["t"], f"{acts[str(e['id'])]['Name']} ({e['id']})"))
        doing = [(x["id"], x["t"]) for x in ev if x["k"] in ("act", "play") and x.get("a") in seen]
        for e in ev:
            if e["k"] == "act" and e["a"] not in seen and not unseen_really(e["id"]) and not any(v["Actors"][x["a"]].get("Base") in (REAL.get(e["id"]) or [0, 0, []])[2] for x in ev if x["k"] in ("act", "play") and x.get("a") in seen and abs(x["t"] - e["t"]) < 0.4) and "[SKL_ID]" in DRAWN.get(e["id"], NONE)[5] and not any(i == e["id"] and abs(t - e["t"]) < 0.5 for i, t in doing):
                found["unseen"].add((e["t"], f"{acts.get(str(e['id']), {}).get('Name')} ({e['id']})"))
            if e["k"] == "map" and not any(x["k"] == "map" and x["i"] == e["i"] and x["t"] > e["t"] for x in ev) and e["val"] & 0xFFFF != 4 and str(e["i"]) not in rests: found["lasting"].add((e["t"], f"floor effect {e['i']} ({e['val']:08X}) is never taken away"))
        for e in ev:
            info = acts.get(str(e["id"])) if e["k"] == "act" else None
            if not info or info.get("Auto") or not (info.get("Base") or info.get("Percent")) or info.get("Base", 0) > 9e6: continue
            wrong = ground(info, DRAWN.get(e["id"], NONE))
            # (cast type 5 reaches past its caster's own size, and is drawn so)
            if wrong and DRAWN.get(e["id"], NONE)[0] == 5 and e["a"] in seen and 0 < info["Radius"] - DRAWN[e["id"]][1] < 7: continue
            if wrong: found["elsewhere"].add((e["t"], f"{info['Name']} ({e['id']}): {wrong}"))
            if not e.get("hits") and not e.get("on") and not any(e["t"] - 14 <= t <= e["t"] - 0.8 for t in shown): found["unannounced"].add((e["t"], f"{info['Name']} ({e['id']})"))
    out, bad = [], 0
    for kind in ("early", "vanished", "unfinished", "turned", "unseen", "bare", "elsewhere", "lasting", "unannounced"):
        group = defaultdict(list)
        for t, what in found[kind]: group[what].append(t)
        for what in list(group):
            why = next((w for (k, n_), w in KNOWN.items() if k == book["Key"] and n_ in what), None)
            if why is not None and kind != "unannounced": out.append(f"  (known) {kind}: {what}" + (f": {why}" if why else "")); del group[what]
        if kind != "unannounced": bad += len(group)
        out += [f"  {kind}: {what} [{min(ts):.0f}s{'' if len(ts) == 1 else f', {len(ts)} times'}]" for what, ts in sorted(group.items(), key=lambda kv: min(kv[1]))]
    return book["Key"] + (" " + book["Segments"][n]["Name"] if len(book["Segments"]) > 1 else ""), out, bad


if __name__ == "__main__":
    if "--cut" in sys.argv:
        ev = json.load(gzip.open(sys.argv[-1]))["Segments"][0]["Variants"][0]["Events"]
        on = next((e["t"] for e in ev if e["k"] == "map" and e["val"] & 0xFFFF != 4), None)
        print("" if on is None else round(on + 1.0, 1)); sys.exit(0)
    total = 0
    for path in [a for a in sys.argv[1:] if not a.startswith("--")]:
      for n in range(len(json.load(gzip.open(path))["Segments"])):
        key, out, bad = look(path, n); total += bad
        text = f"{key} looks: " + ("nothing wrong" if not out else f"{bad} to fix, {len(out) - bad} to look at\n" + "\n".join(out))
        print("::notice title=" + key + " looks::" + text.replace("%", "%25").replace("\n", "%0A") if "--github" in sys.argv else text)
    sys.exit(1 if total else 0)
