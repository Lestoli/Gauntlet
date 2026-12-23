"""The Last Waltz with one mistake a pull, to see that each is punished: run it in the check after touching the fight, and
never commit what it builds. Rolls take turns: a fire that stays in, a tower of the wrong colour, a blast nobody comes to,
a blast taken twice, a beam drawn through a tower, the wrong quarter."""
import waltz
from lib import *
F0 = waltz.FIGHT
FIGHT = Fight("waltz_wrong", "The Last Waltz, danced wrong", F0.territory, F0.boss, F0.boss_name, F0.length, auto=F0.auto, auto_base=140, hp=F0.hp, start=(0, 0), floors=F0.floors, wears=F0.wears, bugs=F0.bugs)
count = [0]

def pull(p):
    waltz.pull(p); n = count[0] % 6; count[0] += 1
    def swap(t, a, b):
        for s in p.spots:
            if abs(s[0] - t) < 0.4 and s[2] in (a, b): s[2] = b if s[2] == a else a
    def put(t, who, xz):
        for s in p.spots:
            if abs(s[0] - t) < 0.4 and s[2] == who: s[3], s[4] = xz; s[5] = True
    act = lambda t, ids: [e for e in p.ev if e["k"] == "act" and e["id"] in ids and abs(e["t"] - t) < 0.3]
    if n == 0: put(27.0, act(27.0, [40276])[0]["on"], at(0, 1.0))
    if n == 1: a, b = act(75.0, [33258])[0]["hits"][0], act(75.0, [36134])[0]["hits"][0]; swap(75.0, a, b)
    fang = sorted((e["d"], e["who"]) for e in p.ev if e["k"] == "status" and e["id"] == waltz.FANG and e["who"] in SUP)
    if n == 2: put(117.0, fang[0][1], at(0, 1.0))
    if n == 3: put(117.0, fang[1][1], next((s[3], s[4]) for s in p.spots if abs(s[0] - 117.0) < 0.4 and s[2] == fang[0][1]))
    if n == 4: b = act(75.1, [40235])[0]["on"]; put(75.1, b, at(0, 13.0))
    if n == 5: q = next((s[3], s[4]) for s in p.spots if abs(s[0] - 123.5) < 0.4 and s[2] == fang[2][1]); put(123.5, fang[2][1], (-q[0], q[1]))
