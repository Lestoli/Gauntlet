"""Everything a player sees in a written fight, held against recordings of the real one.

    truth.py <recorded.json> <written or trace.json> [--segment NAME] [--config c.json] [--all]

fightcheck.py scores attacks and debuffs on a fixed clock. This lines each pull up by its casts first (a pull
that starts a second late isn't "a second late" everywhere) and also compares what fightcheck leaves out: when
bodies appear and go, when and how far they move, turns, animation controls, floor objects and their states,
weather, targetability. Both files are in the replay format (rec2fight.py makes the recorded one).

A line says what the real pulls had against what ours have, per pull:
  MISSING   the real fight always has it, ours never (or less often)
  EXTRA     ours has it, no recording does
  LATE/EARLY  more than 0.35 s outside what the recordings did
  COUNT / LENGTH / BODY   a different number of them, another duration or cast bar, done by another body
  MOVE      a body travels, or jumps, where the other doesn't
"""
import json, gzip, sys, statistics as st, argparse
from collections import defaultdict, Counter

SEATS = {"T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4", "MT", "OT"}


def load(p):
    b = open(p, "rb").read()
    return json.loads((gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf-8-sig"))


def base(v, a):
    i = v.get("Actors", {}).get(a)
    return (i.get("Base", 0), bool(i.get("Hidden"))) if i else (("obj",) if a and ":" in str(a) else (a,))


def bname(b):
    return f"{b[0]}{'h' if len(b) > 1 and b[1] and not 8159 <= b[0] <= 8168 else ''}"      # (whether one is unseen yet is written differently)


# One of a set, in an order the fight rolls: the five dragons' dives.
ROLLED = {47837: 47836, 47822: 47821, 47827: 47826, 47831: 47830, 47833: 47832, 47851: 47850, 9932: 9931, 9933: 9931, 9934: 9931, 9935: 9931, 47869: 47870, 47847: 47846}


def anchors(v):
    """The casts (and phase changes) of a pull in order."""
    return [((e["k"], ROLLED.get(e["id"], e["id"])) if e["k"] == "cast" else ("ctl", bname(base(v, e["a"])), e.get("c")), e["t"]) for e in v["Events"]
            if e["k"] == "cast" or (e["k"] == "ctl" and e.get("c") == 407)]


def match(lead, got):
    """Which cast of one pull is which of the other's: the longest run of casts in the same order."""
    # Of two as long, the one whose times agree better: a cycle that repeats could be matched to the one after.
    n, m = len(lead), len(got); L = [[0.0] * (m + 1) for _ in range(n + 1)]
    gain = lambda i, j: 1 - .01 * min(abs(lead[i][1] - got[j][1]), 40)
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            L[i][j] = max(L[i + 1][j], L[i][j + 1], L[i + 1][j + 1] + gain(i, j) if lead[i][0] == got[j][0] else 0)
    i = j = 0; out = []
    while i < n and j < m:
        if lead[i][0] == got[j][0] and L[i][j] == L[i + 1][j + 1] + gain(i, j): out.append((i, j)); i += 1; j += 1
        elif L[i + 1][j] >= L[i][j + 1]: i += 1
        else: j += 1
    return out


def warp(lead, got):
    """Piecewise-linear map from a pull's clock to the lead's, through the casts they share."""
    pts = [(got[j][1], lead[i][1]) for i, j in match(lead, got)]; keep = []
    for k, (a, b) in enumerate(pts):
        if not keep or (a - keep[-1][0] > .5 and b - keep[-1][1] > .3): keep.append((a, b))
    pts = keep
    if not pts: return lambda t: t
    def f(t):
        if t <= pts[0][0]: return t + pts[0][1] - pts[0][0]
        for (a, b), (c, d) in zip(pts, pts[1:]):
            if t <= c:
                # a longer wait before a phase change: keep to the nearer cast's clock instead of stretching
                if abs((c - a) - (d - b)) > 1: return b + t - a if t - a < c - t else d - (c - t)
                return b + (t - a) * (d - b) / (c - a)
        return t + pts[-1][1] - pts[-1][0]
    return f


# Written differently on purpose, or not in the recordings as such.
KNOWN = {**{f"ctl {b} 36": "the dragons are spawned unseen; the pop-in control is not in our own log" for b in range(8163, 8168)}, **{f"tg {b} False": "the same" for b in range(8163, 8168)},
         "ctl 8160 36": "", "ctl 8162 36": "Nael's copies are unseen until they hit; the recordings only have them there", "ctl 8168 36": "", "gone 8162": "the same",
         "ctl 8161 36": "", "status 4193": "Epic Villain and Fated Villain, on the two bosses: in the game's own log, not in the raw recordings", "status 4195": "the same", "status 2536": "the same",
         "octl 607": "an object told to fade out, where the game takes it away", "obj 2001151": "the neurolinks stay all fight; each stretch puts them back"}


def features(v, acts, w, ignore):
    out = []
    autos = {int(k) for k, x in acts.items() if x.get("Auto")}
    pos = {}
    def add(t, key, **a): out.append((w(t), key, a))
    placed = set()
    for n, e in enumerate(v["Events"]):
        k, t, a = e["k"], e["t"], e.get("a")
        b = base(v, a) if a else None
        if k in ("cast", "act"):
            if a in SEATS or e.get("id") in autos or e.get("id") in ignore: continue
            if e["id"] in ROLLED.values(): b = ("rolled", False)
            if e["id"] in ROLLED: e = {**e, "id": ROLLED[e["id"]]}; b = ("rolled", False)
            add(t, (k, e["id"]), by=b, s=e.get("s"))
            for g in e.get("gives") or []:                  # what a recorded hit put on whom
                if g[0] in SEATS and g[1] not in ignore: add(t, ("status", g[1], "party"), d=g[2])
        elif k == "status":
            who = e.get("who")
            if e["id"] in ignore: continue
            add(t, ("status", e["id"], "party" if who in SEATS else bname(base(v, who))), d=e.get("d"), st=e.get("st") or e.get("n") or e.get("x"))
        elif k == "lost": add(t, ("unstatus", e["id"], "party"))
        elif k == "unstatus": add(t, ("unstatus", e["id"], "party" if e.get("who") in SEATS else "body"))
        elif k == "icon": add(t, ("icon", e["id"]))
        elif k == "tether": add(t, ("tether", e["id"], bname(b) if b else "?"))
        elif k == "map" and e.get("i"): add(t, ("map", f"tower={e.get('val')}"))          # which tower is rolled
        elif k == "map": add(t, ("map", f"{e.get('i')}={e.get('val')}"))
        elif k == "weather": add(t, ("weather", e.get("id", e.get("w"))))
        elif k == "obj": add(t, ("obj", e.get("id")))
        elif k == "unobj": pass
        elif k == "octl": add(t, ("octl", f"{e.get('c')}:{e.get('p')}"))
        elif k == "ctl" and e.get("c") in (23, 21, 1540, 607): pass          # the damage numbers of whatever is ticking on it
        elif k == "ctl": add(t, ("ctl", bname(b), f"{e.get('c')}:{e.get('p')}"))
        elif k == "tg": add(t, ("tg", bname(b), str(e.get("v"))))
        elif k == "say": add(t, ("say", str(e.get("id") or e.get("text"))))
        elif k == "play": add(t, ("play", bname(b), e.get("id")))
        elif k == "spawn":
            pos[a] = (e.get("x", 0), e.get("z", 0)); placed.add(a)
            if not b[1]: add(t, ("spawn", bname(b)))
        elif k == "gone":
            if b and not b[1]: add(t, ("gone", bname(b)))
        elif k in ("put", "walk", "move") and a not in SEATS and b and len(b) > 1:
            if b[1] or "x" not in e: continue
            p = pos.get(a); q = (e["x"], e["z"])
            if k == "put" and p and any(x["k"] == "cast" and x.get("a") == a and 0 <= x["t"] - t < .4 for x in v["Events"][n:n + 40]) and ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5 < 9: continue
            pos[a] = q
            if p is None: continue
            far = ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5
            if k == "put" and far > 1.5 or far > 7: add(t, ("jump", bname(b)), far=far)
            elif far > .6: add(t, ("walk", bname(b)), far=far)
    # a walk is one thing however many steps it is written in
    res = []; last = {}
    for t, key, a in sorted(out, key=lambda x: x[0]):
        if key[0] == "walk":
            if key in last and t - last[key] < 1.5: last[key] = t; continue
            last[key] = t
        res.append((t, key, a))
    return res


def compare(ref, got, acts, names, ignore=(), every=False):
    A = [anchors(v) for v in ref]
    # the clock: the recorded pull that shares the most casts with the others
    score = [sum(len(match(x, y)) for y in A) for x in A]; mid = A[score.index(max(score))]
    F = []
    for v, an in zip(ref, A):
        w = warp(mid, an); end = w(v.get("Length") or 1e9); F.append((features(v, acts, w, ignore), end))
    G = []
    for v in got:
        w = warp(mid, anchors(v)); G.append((features(v, acts, w, ignore), w(v.get("Length") or 1e9)))
    def slots(P):
        by = defaultdict(list)
        for i, (fs, _) in enumerate(P):
            last = {}
            for t, k, a in fs:                      # eight debuffs at once are one thing
                if k in last and t - last[k][0] < .6: last[k][2].append(a)
                else:
                    last[k] = (t, i, [a]); by[k].append(last[k])
        out = {}
        for k, xs in by.items():
            xs.sort(key=lambda x: x[0]); ss = []
            for x in xs:
                c = [s for s in ss[-6:] if x[1] not in {y[1] for y in s} and x[0] - st.median([y[0] for y in s]) < 1.6]
                if c: c[0].append(x)
                else: ss.append([x])
            out[k] = [[(t, i, a) for t, i, l in s for a in l] for s in ss]
        return out
    R, M = slots(F), slots(G); out = []
    # What this side of it never writes down (a played pull has no steps, a recording no walks the game made up).
    played = any(e["k"] == "film" or "ps" in e for e in got[0]["Events"])
    deaf = {"walk", "jump", "gone", "unstatus", "weather", "octl", "say", "spawn"} - {k[0] for k in M} if played else set()
    if played: deaf |= {"walk", "jump", "unstatus", "gone", "spawn"}
    def nm(k): return " ".join(map(str, k)) + (" " + names.get(k[1], "") if k[0] in ("cast", "act") else "")
    for k in sorted(set(R) | set(M), key=str):
        if k[0] in deaf: continue
        rs, ms = R.get(k, []), M.get(k, []); used = set()
        for r in rs:
            rt = [x[0] for x in r]; lo, hi, m = min(rt), max(rt), st.median(rt)
            alive = [i for i, (_, end) in enumerate(F) if end > hi - .2] or [0]
            seen = len({x[1] for x in r}) / len(alive)
            per = Counter(x[1] for x in r); best = None
            for j, s in enumerate(ms):
                if j in used: continue
                d = abs(st.median([x[0] for x in s]) - m)
                if d < 2.2 and (best is None or d < best[0]): best = (d, j)
            if best is None:
                if seen >= .8: out.append((m, "MISSING", nm(k), f"real {seen:.0%}, {st.median(per.values()):g} a pull"))
                elif every and seen >= .3: out.append((m, "missing?", nm(k), f"real {seen:.0%}"))
                continue
            used.add(best[1]); s = ms[best[1]]; mt = [x[0] for x in s]; mm = st.median(mt)
            gs = len({x[1] for x in s}) / len(G)
            slack = 1.3 if k[0] == "status" and played else .35
            if mm < lo - slack or mm > hi + slack: out.append((m, "LATE" if mm > m else "EARLY", nm(k), f"ours {mm:.2f}, real {lo:.2f}-{hi:.2f}"))
            if seen >= .95 and gs < .9: out.append((m, "SELDOM", nm(k), f"ours in {gs:.0%}, real {seen:.0%}" + ("; the others at " + ", ".join(f"{min(near, key=lambda t: abs(t - m)):.1f} (pull {q})" if near else "never" for q in sorted(set(range(len(G))) - {x[1] for x in s}) for near in [[x[0] for c in ms for x in c if x[1] == q]]) if played else "")))
            mp = Counter(x[1] for x in s); rn, gn = set(per.values()), set(mp.values())
            if not gn & rn or (min(gn) > max(rn)) or (max(gn) < min(rn)): out.append((m, "COUNT", nm(k), f"ours {sorted(gn)}, real {sorted(rn)}"))
            for f, tol, word in (("s", .12, "bar"), ("d", .6, "lasts")):
                rv = [x[2][f] for x in r if x[2].get(f) is not None]; gv = [x[2][f] for x in s if x[2].get(f) is not None]
                bad = sorted({round(g, 1) for g in gv if rv and min(abs(g - y) for y in rv) > tol})
                if bad: out.append((m, "LENGTH", nm(k), f"{word} {bad[:5]}, real {sorted({round(y, 1) for y in rv})[:6]}"))
            rb = {x[2]["by"] for x in r if x[2].get("by")}; gb = {x[2]["by"] for x in s if x[2].get("by")}
            if {x[0] for x in gb} - {x[0] for x in rb} and rb: out.append((m, "BODY", nm(k), f"ours {[bname(x) for x in gb]}, real {[bname(x) for x in rb]}"))
            rf = [x[2]["far"] for x in r if "far" in x[2]]; gf = [x[2]["far"] for x in s if "far" in x[2]]
            if rf and gf and not min(rf) * .6 - 2 <= st.median(gf) <= max(rf) * 1.4 + 2: out.append((m, "MOVE", nm(k), f"ours {st.median(gf):.0f} y, real {min(rf):.0f}-{max(rf):.0f} y"))
        for j, s in enumerate(ms):
            if j not in used:
                mt = st.median([x[0] for x in s]); n = len({x[1] for x in s}) / len(G)
                out.append((mt, "EXTRA", nm(k), f"in {n:.0%} of ours" + ("" if rs else ", never in any recording")))
    out.sort()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("got"); ap.add_argument("--segment"); ap.add_argument("--all", action="store_true")
    ap.add_argument("--config"); ap.add_argument("--skip", default="", help="kinds to leave out, comma separated"); o = ap.parse_args()
    R, G = load(o.ref), load(o.got); acts = {**G.get("Actions", {}), **R.get("Actions", {})}
    cfg = json.load(open(o.config)) if o.config else {}
    ign = set(cfg.get("IgnoreStatuses", [])) | set(cfg.get("IgnoreActions", []))
    off = {tuple(k.split(" ", 1)) for k in cfg.get("IgnoreKeys", [])}
    names = {int(k): x.get("Name", "") for k, x in acts.items()}
    rs = {s["Name"]: s["Variants"] for s in R["Segments"]}
    for s in G["Segments"]:
        if o.segment and o.segment not in s["Name"]: continue
        r = rs.get(s["Name"])
        if not r: print(f"## {s['Name']}: no recording"); continue
        x = [l for l in compare(r, s["Variants"], acts, names, ign, every=o.all) if l[2].split()[0] not in o.skip.split(",") and tuple(l[2].split()[:2]) not in off and not (any(l[2].startswith(k) for k in KNOWN) and (l[1] == "EXTRA" or l[2].split()[0] in ("ctl", "tg")))]
        print(f"## {s['Name']}: {len(s['Variants'])} of ours against {len(r)} recorded, {len(x)} differences")
        for t, w, n, d in x: print(f"  {t:7.2f} {w:8} {n}: {d}")
