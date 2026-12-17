"""Reads every pull of a fight and works out how the game picks who gets each debuff, head marker
and tether: which roles can get it, and whether it goes by where people stand (the N nearest to or
farthest from someone). Writes the rules as JSON for rec2fight.py to put in the fight file.

usage: deals.py <out.json> <healer ids> <log>...
"""
import json, math, re, sys
from collections import defaultdict, Counter

LINE = re.compile(r"^\s*(-?[0-9.]+) (.*)$")
ACT = re.compile(r'^(?:present|appears|moves|cast|action) "([^"]*)"#([0-9A-F]+)/([0-9A-F]+).*? (?:at|from|to) ([-0-9.]+),([-0-9.]+)')
WHO = re.compile(r'"P([0-9A-F]+)"/')
SKIP = {43, 44, 48, 49, 360, 365, 418, 1268, 2941, 2911, 774}
HELPER = {"233C", "18D6"}

def pulls(path):
    cur = None
    for raw in open(path, encoding="utf-8-sig"):
        m = LINE.match(raw.rstrip("\n"))
        if not m: continue
        t, r = float(m.group(1)), m.group(2)
        if r == "combat begins": cur = []; continue
        if r == "combat ends":
            if cur: yield cur
            cur = None; continue
        if cur is not None and t >= 0: cur.append((t, r))

MIDDLE = (100.0, 100.0)

def main():
    global MIDDLE
    out, healers, logs = sys.argv[1], set(sys.argv[2].split(",")), sys.argv[3:]
    if healers and next(iter(healers)).startswith("@"):
        MIDDLE = tuple(float(v) for v in next(iter(healers))[1:].split(":")); healers = set()
    instances = defaultdict(list)     # (kind, id) -> [dict(t, who=[seats], roles, nearest={src: ok}, farthest={src: ok})]
    for path in logs:
        for pull in pulls(path):
            hp, job = {}, {}
            for t, r in pull:
                if r.startswith("present \"P"):
                    m = re.search(r'"P([0-9A-F]+)".* job (\d+) .* hp (\d+)/(\d+)', r)
                    hp[m.group(1)] = max(int(m.group(3)), int(m.group(4))); job[m.group(1)] = int(m.group(2))
            if len(hp) < 8: continue
            if sum(1 for p in hp if job[p] in (19, 21, 32, 37)) == 2 and sum(1 for p in hp if job[p] in (24, 28, 33, 40)) == 2:
                seat = {p: "T" if job[p] in (19, 21, 32, 37) else "H" if job[p] in (24, 28, 33, 40) else "D" for p in hp}
            else:
                order = sorted(hp, key=lambda p: (-hp[p], p))
                tanks = [p for p in order if p not in healers][:2]
                seat = {p: "T" for p in tanks}
                seat.update({p: "H" for p in hp if p in healers})
                seat.update({p: "D" for p in hp if p not in seat})
            stood, actors, groups = {}, {}, []
            for t, r in pull:
                if r.startswith("stands "):
                    m = re.match(r'stands "P([0-9A-F]+)"/\S+ at ([-0-9.]+),([-0-9.]+)', r)
                    if m: stood[m.group(1)] = (float(m.group(2)), float(m.group(3)))
                    continue
                a = ACT.match(r)
                if a and a.group(2) not in HELPER and a.group(1): actors[f"{a.group(1)}#{a.group(2)}"] = (float(a.group(4)), float(a.group(5)))
                kind = None
                if r.startswith("status+ \"P"):
                    m = re.match(r'status\+ "P([0-9A-F]+)"/\S+ (\d+) "[^"]*" \S+ param \d+ from (.*)$', r)
                    if not m or int(m.group(2)) in SKIP or (m.group(3).startswith('"P')): continue
                    kind, ident, who = "status", int(m.group(2)), m.group(1)
                elif r.startswith("icon \"P"):
                    m = re.match(r'icon "P([0-9A-F]+)"/\S+ (\d+)', r); kind, ident, who = "icon", int(m.group(2)), m.group(1)
                elif r.startswith("tether ") and ' to "P' in r:
                    m = re.match(r'tether .* id (\d+) to "P([0-9A-F]+)"', r)
                    if not m: continue
                    kind, ident, who = "tether", int(m.group(1)), m.group(2)
                if kind is None or who not in seat or len(stood) < 8: continue
                if groups and t - groups[-1]["t"] <= 0.3: g = groups[-1]
                else:
                    g = {"t": t, "items": defaultdict(list), "pos": dict(stood), "actors": dict(actors)}; groups.append(g)
                g["items"][(kind, ident)].append(who)
            for g in groups:
                for item, who in g["items"].items():
                    k = len(who)
                    if k >= 8: continue
                    sources = dict(g["actors"]); sources["middle"] = MIDDLE
                    near, far = {}, {}
                    for name, (sx, sz) in sources.items():
                        ranked = sorted(g["pos"], key=lambda p: math.hypot(g["pos"][p][0] - sx, g["pos"][p][1] - sz))
                        d = [math.hypot(g["pos"][p][0] - sx, g["pos"][p][1] - sz) for p in ranked]
                        # Only counts when the cut is clear (not two people the same distance at the edge).
                        near[name] = set(ranked[:k]) == set(who) and d[k] - d[k - 1] > 0.3
                        far[name] = set(ranked[-k:]) == set(who) and d[-k] - d[-k - 1] > 0.3
                    instances[item].append({"t": g["t"], "roles": "".join(sorted(seat[w] for w in who)), "near": near, "far": far})
    rules = {}
    for item, seen in sorted(instances.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        n = len(seen)
        if n < 3: continue
        roles = Counter(s["roles"] for s in seen)
        best = None
        for mode in ("near", "far"):
            tally = Counter()
            for s in seen:
                for src, ok in s[mode].items():
                    if ok: tally[src] += 1
            for src, c in tally.most_common(1):
                if c / n >= 0.85 and (best is None or c > best[2]): best = (mode, src, c)
        rule = {"Kind": item[0], "Id": item[1], "Seen": n, "Roles": dict(roles.most_common(6))}
        if best:
            rule.update({"Rule": best[0], "Source": best[1], "Agree": round(best[2] / n, 2)})
        rules[f"{item[0]}:{item[1]}"] = rule
        print(f"{item[0]:6} {item[1]:6} seen {n:3}  roles {dict(roles.most_common(4))}  " + (f"=> {best[0]} {best[1]} ({best[2]}/{n})" if best else ""))
    json.dump(rules, open(out, "w"), indent=1)

if __name__ == "__main__": main()
