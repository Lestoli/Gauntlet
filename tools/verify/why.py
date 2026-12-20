"""Why did a seat die (or get hit)? Prints what touched it in the seconds before, from a harness trace.

usage: why.py <trace.json> <segment> <time> [seat] [--pull N] [--before S]
"""
import json, sys, argparse
ap = argparse.ArgumentParser(); ap.add_argument("trace"); ap.add_argument("segment"); ap.add_argument("t", type=float)
ap.add_argument("seat", nargs="?"); ap.add_argument("--pull", type=int, default=0); ap.add_argument("--before", type=float, default=4.0)
ap.add_argument("--all", action="store_true", help="everyone's position at each cast and hit")
a = ap.parse_args()
d = json.load(open(a.trace))
seg = next(s for s in d["Segments"] if s["Name"] == a.segment)
v = seg["Variants"][a.pull]
names = {k: f"{x.get('Name')}{' (helper)' if x.get('Hidden') else ''}" for k, x in v["Actors"].items()}
print(v["Source"], "rolled", v["Actors"].get("_rolled", {}).get("Name"))
for e in v["Events"]:
    if not (a.t - a.before <= e["t"] <= a.t + 0.6): continue
    seat = a.seat
    who = e.get("who"); hits = e.get("hits") or []
    if e["k"] in ("spawn", "gone", "ctl", "octl", "obj", "unobj", "pkt"): continue
    if seat and e["k"] in ("status", "icon", "death") and who != seat: continue
    if seat and e["k"] == "act" and seat not in hits and e.get("on") != seat: continue
    extra = ""
    if "ps" in e and seat: extra = f" {seat} at {e['ps'].get(seat)}"
    if "cx" in e: extra += f" caster at ({e['cx']}, {e['cz']}) facing {e.get('f')}"
    if e["k"] in ("cast", "act") and "ps" in e and a.all: extra += " | " + " ".join(f"{k}{tuple(p)}" for k, p in e["ps"].items())
    if e["k"] == "death" and "ps" in e: extra = " positions " + " ".join(f"{k}{tuple(p)}" for k, p in e["ps"].items())
    src = names.get(e.get("a"), e.get("a", ""))
    print(f"  {e['t']:7.2f} {e['k']:6s} {e.get('id', '')!s:6s} {src:22s} on={e.get('on')} who={who} hits={hits} d={e.get('d')} cause={e.get('cause', '')}{extra}")
