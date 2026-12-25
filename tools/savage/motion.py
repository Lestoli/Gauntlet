"""How whoever is on the field gets about: whether they move and come and go the way an enemy does, or like a piece on a board.

    motion.py <key>... | --all  [--github]

pop       somebody everyone can see is in one place and then in another, with no move of theirs to carry them (a jump, a dash,
          a vanishing); beside it, how far
rush      walked at a pace nothing walks at, with no dash to go with it
skating   starts a cast bar or a swing while still on the way somewhere
cut       taken off the field before the move they have just made has had time to play
idle      stands there twenty seconds and more without a move, a cast, a step, a tether or a life bar: nothing it is there for
Exits 1 if there is any.
"""
import gzip, json, math, os, sys
from collections import defaultdict
here = os.path.dirname(os.path.abspath(__file__)); BOOKS = os.path.join(here, "..", "..", "AnoMech", "Gauntlet", "Replays")
DRAWN = {int(k): v for k, v in json.load(open(os.path.join(here, "drawn.json"))).items()}
line = lambda i: DRAWN.get(i, [0] * 5 + [""])[5]
# Moves with nothing to them that would carry anyone: a bare cast flick.
FLICK = ("",)
SCENERY = {"Haurchefant", "Aetherial Tear", "Embolus", "Liquid Rage", "Sword", "Scythe", "Axe", "Comet", "Mana Sphere", "Electromine", "Spotlight", "Serpent's Tongue", "Suneater"}      # things, not creatures: they stand there until something goes off at them
NOT_YET = {("m5s", "idle"): "the row of frogs at the back: which dance they do has not been seen"}      # (key, kind): why it stays, printed beside it and not counted


def look(key):
    book = json.load(gzip.open(f"{BOOKS}/{key}.json.gz")); found = defaultdict(lambda: defaultdict(list))
    for seg in book["Segments"]:
        for v in seg["Variants"]:
            who = v["Actors"]; ev = sorted(v["Events"], key=lambda e: e["t"]); own = defaultdict(list)
            for e in ev:
                a = e.get("a")
                if a in who and not who[a].get("Hidden"): own[a].append(e)
            busy = defaultdict(int)
            for e in ev:
                for k in ("a", "b", "on", "who"):
                    if e["k"] in ("tether", "status", "bind", "icon", "obj", "ctl", "state") and e.get(k) in who: busy[e[k]] += 1
            for a, L in own.items():
                tag = "boss" if a == "0.0:K" else "".join(c for c in a.split(":")[1] if not c.isdigit()) or a
                nm = f"{tag} ({who[a].get('Name')})"; at = None; way = None; came = 0.0; walk = None
                acts = [e for e in L if e["k"] in ("act", "play")]
                for e in L:
                    t = e["t"]
                    if e["k"] == "spawn": at, came, way, walk = (e["x"], e["z"]), t, e.get("f"), None
                    elif e["k"] in ("put", "walk"):
                        to = (e["x"], e["z"]); far = math.dist(at, to) if at else 0
                        if e["k"] == "put":
                            near = [x for x in acts if -2.0 <= x["t"] - t <= 1.7 and line(x["id"]) not in FLICK]
                            if far > 1.5 and t > 0.3 and t > came + 0.05 and not any(x["k"] == "line" and x["id"] in (7737, 7738, 4581) and 0 < t - x["t"] < 60 for x in L) and not near and not e.get("s") and "/hide" not in line(next((x["id"] for x in reversed(acts) if x["t"] <= t), 0)): found["pop"][nm].append((t, round(far)))
                            walk = None
                        else:
                            pace = e.get("s") or 6.0; walk = (t, t + far / pace)
                            if pace > 16 and far > 3 and not any(-1.0 <= x["t"] - t <= 1.0 for x in acts): found["rush"][nm].append((t, round(pace)))
                        at, way = to, e.get("f")
                    elif e["k"] == "turn": way = e.get("f")
                    if e["k"] in ("cast", "act") and walk and walk[0] + 0.15 < t < walk[1] - 0.35 and not book["Actions"].get(str(e["id"]), {}).get("Auto"): found["skating"][nm].append((t, e["id"]))
                    if e["k"] == "gone":
                        last = max((x for x in acts if x["t"] <= t), key=lambda x: x["t"], default=None)
                        if last and t - last["t"] < 0.9 and line(last["id"]) and "/hide" not in line(last["id"]): found["cut"][nm].append((t, last["id"]))
                gone = next((e["t"] for e in L if e["k"] == "gone"), None)
                if a != "0.0:K" and not who[a].get("Add") and not who[a].get("HpMillions") and not busy[a] and gone and gone - came > 20 and who[a].get("Name") not in SCENERY and not any(e["k"] in ("act", "play", "cast", "walk", "turn", "put", "line") for e in L): found["idle"][nm].append((came, round(gone - came)))
    out, bad = [], 0
    for kind in ("pop", "rush", "skating", "cut", "idle"):
        for nm, L in sorted(found[kind].items(), key=lambda kv: min(kv[1])):
            why = NOT_YET.get((key, kind)); bad += not why
            ts = sorted({round(t) for t, _ in L}); xs = sorted({x for _, x in L})
            out.append(f"  {'(known) ' if why else ''}{kind}: {nm} at {', '.join(map(str, ts[:9]))}{'…' if len(ts) > 9 else ''}s [{', '.join(map(str, xs[:6]))}]" + (f" ({why})" if why else ""))
    return out, bad


if __name__ == "__main__":
    keys = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(f[:-8] for f in os.listdir(BOOKS) if f.endswith(".json.gz") and f[:-8] not in ("dmu", "ucob", "p9s", "jobtest", "healtest"))
    total = 0
    for key in keys:
        if not os.path.exists(f"{BOOKS}/{key}.json.gz"): continue
        out, bad = look(key); total += bad
        text = f"{key} motion: " + ("nothing wrong" if not out else f"{bad} to fix\n" + "\n".join(out))
        print("::notice title=" + key + " motion::" + text.replace("%", "%25").replace("\n", "%0A") if "--github" in sys.argv else text)
    sys.exit(1 if total else 0)
