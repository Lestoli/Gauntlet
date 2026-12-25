"""What went wrong in a harness run of a written fight.

    score.py <trace.json> <Replays/key.json.gz> [--github]

Every attack in the trace is held against the one the fight wrote: someone hit by what should hit nobody, someone
sharing a hit meant for another, a tower or a stack short, and every death. Grouped by attack, worst first.
"""
import gzip, json, sys
from collections import defaultdict

args = [a for a in sys.argv[1:] if not a.startswith("--")]
trace, book = json.load(open(args[0])), json.load(gzip.open(args[1]))
rolls = {v["Source"]: v for s in book["Segments"] for v in s["Variants"]}; many = len(book["Segments"]) > 1
acts, soaks, ranged = book["Actions"], book["Soaks"], book["Ranged"]
cx, cz = book["Center"]
fell = {}      # pull -> the first to die in it
every = __import__('collections').defaultdict(list)
found, pulls, died, health = defaultdict(list), 0, 0, defaultdict(list)      # health: time -> (lowest share, whose)
for seg in trace["Segments"]:
    for v in seg["Variants"]:
        roll = rolls.get(v["Actors"].get("_rolled", {}).get("Name"))
        if roll is None: continue
        pulls += 1
        written = defaultdict(list)
        plan = [dict(e) for e in roll["Events"] if e["k"] == "act"]
        # What a phase change skipped, and how far it moved what came after.
        for m in (e for e in v["Events"] if e["k"] == "push"):
            plan = [e for e in plan if e.get("g") not in m["never"]]
            for e in plan:
                if e["t"] >= m["from"] - 1e-3 and e.get("g") not in m["begun"]: e["t"] += m["by"]
        for e in plan: written[e["id"]].append(e)
        if many: v["Source"] += "@" + seg["Name"].replace(" ", "")
        # Written, and never gone off: whoever does it may never have come on the field.
        lasted = max((e["t"] for e in v["Events"] if e["k"] == "pos"), default=0); went = __import__('collections').Counter(e["id"] for e in v["Events"] if e["k"] == "act"); adds = {a for a, x in roll["Actors"].items() if x.get("Add") and not x.get("Pair")}
        for i, w in written.items():
            due = sum(1 for e in w if 0 < e["t"] < lasted - 1.5 and e.get("a") not in adds)
            if went[i] < due * 0.8: found[(1, f"{acts.get(str(i), {}).get('Name') or i} ({i}) in {seg['Name']}: NEVER WENT OFF, or not all")].append((w[0]["t"], v["Source"], roll["Source"], ["x"], {}, w[0]))
        for e in v["Events"]:
            def note(what, seats, rank):
                ps = {k: (round(p[0] - cx, 1), round(p[1] - cz, 1)) for k, p in (e.get("ps") or {}).items()}
                found[(rank, what)].append((e["t"], v["Source"], roll["Source"], sorted(seats), ps, e))
            if e["k"] == "pos" and e.get("hp") and e["t"] > 0:
                w = min(e["hp"], key=e["hp"].get); health[(seg["Name"] + " " if many else "") + str(round(e["t"] / 2) * 2)].append((e["hp"][w], w))
            if e["k"] == "death" and acts and "nrage" in e.get("cause", ""): continue
            if e["k"] == "death" and not e.get("cause"): continue
            if e["k"] == "death":
                died += 1
                every[v["Source"]].append(f"{e['t']:.0f} {e['who']} {e.get('cause', '').split(' (')[0][:26]} {e.get('hp', 100):.0f}%" + (f" ({e['took'] // 1000}k into {e['barrier'] // 1000}k+{e['left'] // 1000}k under {e.get('under', '')})" if e.get("took") else ""))
                if v["Source"] not in fell or e["t"] <= fell[v["Source"]][0][0] + 0.3: fell.setdefault(v["Source"], []).append((e["t"], e.get("cause", "").split(" (")[0], e["who"], e.get("hp", 100)))
                note((f"{seg['Name']}: " if many else "") + f"DEATH {e.get('cause', '')[:60]}" + (f" (already down to {round(e['hp'] / 20) * 20:.0f}%)" if e.get("hp", 100) < 85 else ""), [e["who"]], 0)
            if e["k"] != "act" or str(e["id"]) not in acts: continue
            info = acts[str(e["id"])]
            if info.get("Auto") or not (info.get("Base") or info.get("Percent")) or info.get("Base", 0) > 9e6: continue
            near = [w for w in written[e["id"]] if abs(w["t"] - e["t"]) < 0.4 and not w.get("seen")]
            if not near: continue
            # The same move played by a body at the same moment, for the look of it: not another hit.
            if not e.get("hits") and str(e["id"]) in soaks and any(x is not e and x["k"] == "act" and x["id"] == e["id"] and abs(x["t"] - e["t"]) < 0.4 and x.get("hits") for x in v["Events"]) and len(near) < len([x for x in v["Events"] if x["k"] == "act" and x["id"] == e["id"] and abs(x["t"] - e["t"]) < 0.4]): continue
            seat = e.get("on")
            w = next((w for w in near if w.get("on") == seat and seat), None) or min(near, key=lambda w: (-len(set(w.get("hits") or []) & set(e.get("hits") or [])), abs(w["t"] - e["t"])))
            w["seen"] = True
            want, got = set(w.get("hits") or []), set(e.get("hits") or [])
            name = f"{info['Name']} ({e['id']})" + (f" in {seg['Name']}" if many else f" at {round(w['t'])}s")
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
if fell: out.append("first to fall: " + "; ".join(f"{x[0][0]:.0f}s {x[0][1]} " + ",".join(f"{w}@{h:.0f}%" for _, _, w, h in x) for x in sorted(fell.values())))
low = sorted((min(v)[0], t, min(v)[1]) for t, v in health.items())
if low: out.append("lowest health: " + ", ".join(f"{h}% at {t}s ({w})" for h, t, w in sorted(low[:8], key=lambda x: str(x[1]))))
for (rank, what), hits in sorted(found.items(), key=lambda kv: (kv[0][0], -len(kv[1])))[:int(next((a[6:] for a in sys.argv if a.startswith("--top=")), 45))]:
    ts = sorted(h[0] for h in hits)
    seats = defaultdict(int)
    for h in hits:
        for s in h[3]: seats[s] += 1
    t, run, src, who, ps, e = hits[0]
    c = f" from ({e['cx'] - cx:.0f},{e['cz'] - cz:.0f}) f{e.get('f', 0)}" if "cx" in e else ""
    out.append(f"{len(hits)}x {what} [{ts[0]:.0f}{'-%.0f' % ts[-1] if ts[-1] - ts[0] > 1 else ''}s] " + " ".join(f"{s}:{n}" for s, n in sorted(seats.items()))
               + f" | {run.split('/')[-1]}:{src.split('/')[-1]}{c} " + (" ".join(f"{s}{'*' if s in who else ''}{p[0]:.0f},{p[1]:.0f}" for s, p in ps.items()) if len(out) < 20 else ""))
text = "\n".join(out)
for src, l in every.items():
    if "--github" in sys.argv: print(f"FELL {book['Key']} {src}: " + "; ".join(l[:9]))
if "--github" in sys.argv: print("::notice title=" + book["Key"] + "::" + text.replace("%", "%25").replace("\r", "").replace("\n", "%0A"))
else: print(text)
