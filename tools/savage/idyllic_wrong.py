"""Idyllic Dream with mistakes put in, to see that each is punished. Not a fight: nothing here is built into the plugin."""
import idyllic
from lib import *
F0 = idyllic.FIGHT
FIGHT = Fight("idyllic_wrong", "Idyllic Dream, wrong", F0.territory, F0.boss, F0.boss_name, F0.length, auto=F0.auto, hp=F0.hp, start=(0, 0), floors={33: 1}, still=idyllic.STILL)


def pull(p):
    n = p.r.randrange(4); idyllic.dream(p, 0.0)
    p.F.cleanse = [] if p.F.key.endswith("wrong") else p.F.cleanse      # nobody cleanses Doom in any of them
    kind = ["doom only", "white tower with Light Resistance Down", "moves while Hot-blooded", "two tethers the wrong way round"][n]
    p.mark(1, kind); p.actors[BOSS]["Name"] = p.F.boss_name
    if n == 1:
        soak = {e["take"]: e for e in p.ev if e.get("take")}; bad = next(e for e in soak.values() if e.get("bane")); s = bad["hits"][0]
        other = next(e["hits"][0] for e in soak.values() if not e.get("bane") and (e["x"] > 100) == (bad["x"] > 100))
        for q in p.spots:
            if 133 < q[0] < 138.1 and q[2] in (s, other): q[2] = other if q[2] == s else s
    if n == 2:
        s = next(e["who"] for e in p.ev if e["k"] == "status" and e["id"] == 4768)
        for q in p.spots:
            if q[2] == s and 138.1 < q[0] < 139: q[3] *= 0.8; q[0] = 141.0
    if n == 3:
        locks = [e for e in p.ev if e["k"] == "lock"]; a = next(e for e in locks if e["n"] == "slam"); b = next(e for e in locks if e["n"] == "burst"); a["on"], b["on"] = b["on"], a["on"]
