"""The Last Waltz with one mistake a pull, to see what it does: run it in the check after touching the fight, and never
commit what it builds. In turn: nobody caught by an Aero, somebody caught by both, a Powder with nobody, two going the
order she showed instead of backwards, somebody stacking when they are to be apart, a warded one missing at the last."""
import waltz
from lib import *
F0 = waltz.FIGHT
FIGHT = Fight("waltz_wrong", "The Last Waltz, danced wrong", F0.territory, F0.boss, F0.boss_name, F0.length, auto=F0.auto, auto_base=140, hp=F0.hp, start=(0, 0), floors=F0.floors, wears=F0.wears, bugs=F0.bugs)
count = [0]

def pull(p):
    kept = []; was = waltz.Chain
    class Watched(was):
        def __init__(self, *a): super().__init__(*a); self.log = [{k: dict(v) for k, v in self.now.items()}]; kept.append(self)
        def on(self): super().on(); self.log.append({k: dict(v) for k, v in self.now.items()})
    waltz.Chain = Watched
    try: waltz.pull(p)
    finally: waltz.Chain = was
    n = count[0] % 6; count[0] += 1; jobs = kept[0].log
    def where(t, s): return next(x for x in p.spots if abs(x[0] - t) < 0.4 and x[2] == s)
    def put(t, s, xz): x = where(t, s); x[3], x[4] = xz
    if n == 0: j = jobs[0]["S"]; a = where(25.75, j["aero"]); put(25.75, j["caught"], (-a[3] / 3, -a[4] / 3))
    if n == 1: j = jobs[1]["S"]; put(33.25, j["caught"], (0.5, 0.5))
    if n == 2: j = jobs[0]["D"]; put(25.75, j["second"], (0, 2))
    if n == 3:
        for s in ("H1", "D3"): x, y = where(86.75, s), where(104.75, s); x[3], x[4], y[3], y[4] = y[3], y[4], x[3], x[4]
    if n == 4: e = [e for e in p.ev if e["k"] == "act" and e["id"] == 40274]; a = where(e[0]["t"] - 0.25, e[1]["on"]); put(e[0]["t"] - 0.25, e[0]["on"], (a[3] + 2, a[4]))
    if n == 5: j = kept[0].now["S"]; put(55.75, j["caught"], (0, 0))
    p.F.name = FIGHT.name
