"""Notes what the game's sheets draw for every action the fights name, for lib.py and the visual check.

    drawn.py <datamined csv folder>      (needs Action.csv and ActionTimeline.csv)
"""
import csv, json, os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
def rows(n): return csv.reader(open(os.path.join(sys.argv[1], n + ".csv"), encoding="utf-8-sig"))
named = set()
for f in os.listdir(here):
    if f.endswith(".py"): named |= {int(x) for x in re.findall(r"\b\d{5}\b", open(os.path.join(here, f), encoding="utf-8").read())}
for f in ("ucob_script.py", "dmu_script.py", "dmu_p3_script.py", "dmu_ce_script.py"):
    path = os.path.join(here, "..", f)
    if os.path.exists(path): named |= {int(x) for x in re.findall(r"\b9[89]\d\d\b|\b\d{5}\b", open(path, encoding="utf-8").read())}
near = {n + k for n in named for k in range(9)}      # some are written as a first one and a step from it
moves = {r[0]: r[1] for r in rows("ActionTimeline")}
r = rows("Action"); head = next(r); at = {n: head.index(n) for n in ("CastType", "EffectRange", "XAxisModifier", "Omen", "VFX", "AnimationEnd")}
out = {}
for x in r:
    if x[0].isdigit() and int(x[0]) in near and int(x[0]) > 9000:
        out[int(x[0])] = [int(x[at["CastType"]]), int(x[at["EffectRange"]]), int(x[at["XAxisModifier"]]), int(x[at["Omen"]]), int(x[at["VFX"]]), moves.get(x[at["AnimationEnd"]], "")]
json.dump(out, open(os.path.join(here, "drawn.json"), "w"), separators=(",", ":"))
print(len(out), "actions")
