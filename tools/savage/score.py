"""What went wrong in a harness run of a written fight.

    score.py <trace.json> <Replays/key.json.gz> [--github]

Every attack in the trace is held against the one the fight wrote: someone hit by what should hit nobody, someone
sharing a hit meant for another, a tower or a stack short, and every death. Grouped by attack, worst first.
"""
import gzip, json, sys
from collections import defaultdict

args = [a for a in sys.argv[1:] if not a.startswith("--")]
trace, book = json.load(open(args[0])), json.load(gzip.open(args[1]))
rolls = {v["Source"]: v for v in book["Segments"][0]["Variants"]}
acts, soaks, ranged = book["Actions"], book["Soaks"], book["Ranged"]
cx, cz = book["Center"]
found, pulls, died = defaultdict(list), 0, 0
for seg in trace["Segments"]:
    for v in seg["Variants"]:
        roll = rolls.get(v["Actors"].get("_rolled", {}).get("Name"))
        if roll is None: continue
        pulls += 1
        written = defaultdict(list)
        for e in roll["Events"]:
            if e["k"] == "act": written[e["id"]].append(dict(e))
        for e in v["Events"]:
            def note(what, seats, rank):
                ps = {k: (round(p[0] - cx, 1), round(p[1] - cz, 1)) for k, p in (e.get("ps") or {}).items()}
                found[(rank, what)].append((e["t"], v["Source"], roll["Source"], sorted(seats), ps, e))
            if e["k"] == "death" and acts and "nrage" in e.get("cause", ""): continue
            if e["k"] == "death":
                died += 1
                note(f"DEATH {e.get('cause', '')[:60]}", [e["who"]], 0)
            if e["k"] != "act" or str(e["id"]) not in acts: continue
            info = acts[str(e["id"])]
            if info.get("Auto") or not info["Base"] or info["Base"] > 9e6: continue
            near = [w for w in written[e["id"]] if abs(w["t"] - e["t"]) < 0.4 and not w.get("seen")]
            if not near: continue
            seat = e.get("on")
            w = next((w for w in near if w.get("on") == seat and seat), None) or min(near, key=lambda w: (-len(set(w.get("hits") or []) & set(e.get("hits") or [])), abs(w["t"] - e["t"])))
            w["seen"] = True
            want, got = set(w.get("hits") or []), set(e.get("hits") or [])
            name = f"{info['Name']} ({e['id']}) at {round(w['t'])}s"
            if str(e["id"]) in ranged:
                if len(got) > (len(want) if info.get("Split") else 1): note(f"{name}: baited hit took {len(got)}", got, 2)
                continue
            if want & {"MT", "OT"}:
                if len(got) > len(want): note(f"{name}: buster clipped others", got, 1)
                continue
            if str(e["id"]) in soaks:
                if len(got) != len(want): note(f"{name}: tower wants {len(want)}, took {len(got)}", got, 1)
                continue
            if not want and got: note(f"{name}: should hit nobody", got, 1)
            elif want and len(want) < 8 and got - want: note(f"{name}: also hit others", got - want, 1)
            if want and want - got and v is not None:
                gone = want - got
                if gone: note(f"{name}: missed those meant to take it", gone, 2)
out = [f"{book['Key']}: {pulls} pulls, {died} deaths, {sum(len(x) for k, x in found.items() if k[0] == 1)} wrong hits, {sum(len(x) for k, x in found.items() if k[0] == 2)} misses"]
for (rank, what), hits in sorted(found.items(), key=lambda kv: (kv[0][0], -len(kv[1])))[:int(next((a[6:] for a in sys.argv if a.startswith("--top=")), 45))]:
    ts = sorted(h[0] for h in hits)
    seats = defaultdict(int)
    for h in hits:
        for s in h[3]: seats[s] += 1
    t, _, src, who, ps, e = hits[0]
    c = f" from ({e['cx'] - cx:.0f},{e['cz'] - cz:.0f}) f{e.get('f', 0)}" if "cx" in e else ""
    out.append(f"{len(hits)}x {what} [{ts[0]:.0f}{'-%.0f' % ts[-1] if ts[-1] - ts[0] > 1 else ''}s] " + " ".join(f"{s}:{n}" for s, n in sorted(seats.items()))
               + f" | {src.split('/')[-1]}{c} " + (" ".join(f"{s}{'*' if s in who else ''}{p[0]:.0f},{p[1]:.0f}" for s, p in ps.items()) if len(out) < 20 else ""))
text = "\n".join(out)
if "--github" in sys.argv: print("::notice title=" + book["Key"] + "::" + text.replace("%", "%25").replace("\r", "").replace("\n", "%0A"))
else: print(text)
for seg in trace["Segments"]:
    for v in seg["Variants"]:
        bad = any(e["k"] == "death" for e in v["Events"]) or v["Actors"].get("_rolled", {}).get("Name", "").split("/")[-1] in ("8", "15")
        if bad:
            print("PULL", v["Source"], v["Actors"].get("_rolled", {}).get("Name"))
            for e in v["Events"]:
                if 52 < e["t"] < 58.6 and e["k"] in ("pos", "act", "death", "status", "press", "ctl", "cast"): print("TR", json.dumps({k: ({a: [round(c, 1) for c in b] for a, b in x.items()} if k == "ps" else x) for k, x in e.items() if k not in ("x", "z", "cx", "cz")}))
