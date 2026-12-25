"""Ways through a stretch of a fight, for all eight: p.solve(t0, t1) in a fight's script.

Everything that lands in the stretch is known here, so each seat's way is worked out ahead: at every moment something
lands, somewhere it does not hit them (nor what is on them the others), reachable from where they were, by way of every
spot the script itself gives them. The least walking wins, and it is done as late as it can be. Shapes left where someone
stood move with that person's way, so it goes round a few times until nobody is caught."""
import math, random
import numpy as np

RUN, EARLY, LATE, TURN = 6.3, 0.25, 0.12, 0.3        # yalms a second; there this long before, and after; and to get going
MARGIN = 0.75


_grids = {}
def base(radius, square):
    if (radius, square) not in _grids:
        G = grid(radius, square); _grids[radius, square] = G, np.hypot(G[:, None, 0] - G[None, :, 0], G[:, None, 1] - G[None, :, 1])
    return _grids[radius, square]


def grid(radius, square, step=1.25):
    n = int(radius // step) + 1; r = radius - 1.3
    pts = [(i * step, j * step) for i in range(-n, n + 1) for j in range(-n, n + 1)]
    return np.array([(x, z) for x, z in pts if (max(abs(x), abs(z)) <= r if square else math.hypot(x, z) <= r)], dtype=np.float32)


def covered(shape, ox, oz, f, P, grow):
    """Which of these spots a shape cast from (ox, oz) facing f covers: lib.inside, for many at once."""
    dx, dz = P[:, 0] - ox, P[:, 1] - oz; r = np.hypot(dx, dz); k = shape["Kind"]
    if k == "circle": return r <= shape["Radius"] + grow
    if k == "donut": return (r >= shape["Inner"] - grow) & (r <= shape["Radius"] + grow)
    if k in ("cells", "checker"):
        out = np.zeros(len(P), bool)
        for a, b in ((0, 0), (grow, 0), (-grow, 0), (0, grow), (0, -grow)):
            x, z = P[:, 0] + a, P[:, 1] + b
            if k == "cells": out |= (np.floor(((np.degrees(np.arctan2(x, -z)) - f) % 360) / 45) + (np.hypot(x, z) > shape["Inner"])) % 2 == 0
            else: size = shape["HalfWidth"] * 2; out |= (np.floor(x / size) + np.floor(z / size)) % 2 == (1 if abs(f) > 45 else 0)
        return out
    if k == "cone":
        off = np.abs((np.degrees(np.arctan2(dx, -dz)) - f + 180) % 360 - 180)
        return (r <= shape["Length"] + grow) & ((r < 0.1) | (off <= shape["HalfAngle"] + np.degrees(np.arcsin(np.minimum(1, grow / np.maximum(r, 0.01))))))
    a = math.radians(f); ax, az = math.sin(a), -math.cos(a); along, across = dx * ax + dz * az, np.abs(dx * az - dz * ax)
    w, l = shape["HalfWidth"] + grow, shape["Length"] + grow
    if k == "rect": return (along >= -grow) & (along <= l) & (across <= w)
    if k == "rect2": return (np.abs(along) <= l) & (across <= w)
    if k == "cross": return (np.abs(along) <= l) & (across <= w) | (across <= l) & (np.abs(along) <= w)
    return np.zeros(len(P), bool)


def deg(x, z): return math.degrees(math.atan2(x, -z)) % 360.0


def zoned(e, P, cx, cz, by, at_=None):
    """Which of these spots a dangerous floor covers (ReplayScript.InZone)."""
    ox, oz = at_ or (e["x"] - cx, e["z"] - cz); dx, dz = P[:, 0] - ox, P[:, 1] - oz; r = np.hypot(dx, dz); s, l = e.get("s", 0.0), e.get("l", 0.0)
    a = math.radians(e.get("f", 0.0)); ax, az = math.sin(a), -math.cos(a); along, across = np.abs(dx * ax + dz * az), np.abs(dx * az - dz * ax); k = e["n"]
    if k == "circle": return r <= s + by
    if k == "donut": return (r <= s + by) & (r >= l - by)
    if k == "rect": return (across <= s + by) & (along <= l + by)
    if k == "outrect": return (across > s - by) | (along > l - by)
    if k == "flood":
        x, z = np.abs(dx), np.abs(dz); gone = ((dx > 0) * 1 + (dz > 0) * 2 + 1 == e.get("i", 0)) & (x > 5.5 - by) & (z > 5.5 - by)
        stand = (x >= 5.5 + by) & (x <= 13.5 - by) & (z >= 5.5 + by) & (z <= 13.5 - by)
        walk = (x >= 7.5 + by / 2) & (x <= 11.5 - by / 2) & (z < 5.5 + by) | (z >= 7.5 + by / 2) & (z <= 11.5 - by / 2) & (x < 5.5 + by)
        return gone | ~(stand | walk)
    return np.zeros(len(P), bool)


class Way:
    """Where someone is, and when: [(from, until, x, z)], in order."""
    def __init__(self, legs): self.legs = legs
    def at(self, t):
        before = [l for l in self.legs if l[0] <= t + 0.3]
        return (before[-1] if before else self.legs[0])[2:4]


def solve(p, t0, t1, only=None, rounds=10):
    F = p.F; cx, cz = F.center; ALL = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"]; name = lambda s: {"MT": "T1", "OT": "T2"}.get(s, s)
    G, DG = base(F.radius, F.square); ev = sorted(p.ev, key=lambda e: e["t"])
    drops, ahead = {}, {}
    for e in ev:
        if e["k"] == "mark" and e.get("who"): drops[e["a"]] = (e["t"], name(e["who"]))
        if e["k"] == "mark" and e.get("l"): ahead[e["a"]] = (e["l"] * math.sin(math.radians(e["f"])), -e["l"] * math.cos(math.radians(e["f"])))
    moves = {}
    for e in ev:
        if e["k"] in ("spawn", "put", "walk", "move"): moves.setdefault(e.get("a"), []).append(e)
    # Far enough back to have in it where everything that lands in it was left.
    left = [drops[e["at"][5:]][0] for e in ev if e["k"] == "act" and t0 <= e["t"] <= t1 and str(e.get("at", "")).startswith("mark:") and e["at"][5:] in drops]
    t0 = max(t0 - 6.0, min([t0] + [q - 0.4 for q in left]))
    keeps = {e["keep"]: e for e in ev if e["k"] == "act" and e.get("keep")}
    fixed = {s: sorted((q for q in p.spots if q[2] == s and q[1] >= t0 - 8 and q[0] <= t1 + 8), key=lambda q: q[0]) for s in ALL}
    ways, left_at = {}, {}
    rnd = random.Random(int(t0 * 100))

    def place(what, t, me=None):
        """Where a mark, a seat or an actor is; None if that hangs on someone whose way is not known yet."""
        if what in ALL or name(what) in ALL: s = name(what); return ways[s].at(t) if s in ways else None
        if what in drops:
            when, s = drops[what]
            at_ = left_at[what] if what in left_at else place(s, when)
            if at_ is not None and what in ahead: at_ = (at_[0] + ahead[what][0], at_[1] + ahead[what][1])      # past them, the way they are to face
            return at_
        last = [e for e in moves.get(what, []) if e["t"] <= t + 0.01]
        if not last: return (0.0, 0.0)
        e = last[-1]; at_ = e.get("at")
        if at_: return place(at_[5:] if at_.startswith("mark:") else at_, e["t"])
        return (e["x"] - cx, e["z"] - cz)

    things = []
    for e in ev:
        if e["k"] != "act" or not t0 - 0.01 <= e["t"] <= t1 + 0.01: continue
        i = F.actions.get(str(e["id"]))
        if i and i.get("Kind") == "charge" and e.get("ax"): i = dict(i, Kind="rect", Length=math.dist((e["x"], e["z"]), (e["ax"], e["az"])) + 0.5)      # from where it sets off to where it ends
        if not i or i.get("Auto") or not i["Base"] or i["Base"] > 9e6 or i.get("Kind") in (None, "none", "single", "listed", "charge") or i.get("Gaze"): continue
        if i["Kind"] == "circle" and i["Radius"] >= 40: continue
        if str(e["id"]) in F.soaks: continue
        things.append((e, i))

    # Dangerous floor: {key: (event, until)}. A gap right across the room cannot be crossed.
    floors = {}
    for e in ev:
        if e["k"] == "zone": floors[e["a"]] = [e, e["t"] + (e.get("d") or 9999)]
        elif e["k"] == "unzone" and e["a"] in floors: floors[e["a"]][1] = min(floors[e["a"]][1], e["t"])
    floors = [(e, u) for e, u in floors.values() if e["t"] <= t1 + 1 and u >= t0 and e["n"] != "islands" and (not e.get("at") or e["at"][5:] in drops)]
    whole = [(e, u) for e, u in floors if e["n"] == "rect" and e.get("l", 0) >= F.radius - 1 and e.get("v")]

    # Throws: {when: [(from where, or None with a facing, how far, whom)]}: whoever is thrown goes on from where they land.
    throws = [(e["t"] + F.knocks[str(e["id"])].get("Delay", 0.3), e, F.knocks[str(e["id"])]) for e in ev if e["k"] == "act" and str(e["id"]) in F.knocks and not F.knocks[str(e["id"])].get("Faced") and t0 - 1 <= e["t"] <= t1]

    def landed(s, P, a, b):
        """Where each of these spots leads to by way of what throws this seat between two moments; None if nothing does."""
        for t, e, k in throws:
            if not a - 0.05 <= e["t"] < b - 0.05: continue
            o = place(e["on"], e["t"]) if k["From"] == "main" else place(e["a"], e["t"]) if not e.get("x") else (e["x"] - cx, e["z"] - cz)
            if o is None or k["From"] == "main" and name(e["on"]) == s: continue
            if k["From"] == "facing": f = math.radians(e.get("f", 0.0)); d = np.tile(np.array([[math.sin(f), -math.cos(f)]], np.float32), (len(P), 1))
            else: d = P - np.array([o], np.float32); d = d / np.maximum(np.hypot(d[:, 0], d[:, 1]), 0.05)[:, None]
            info = F.actions[str(e["id"])]; hit = np.ones(len(P), bool) if k.get("All") or info["Kind"] not in ("circle", "rect", "cone", "donut") else covered(info, *o, e.get("f", 0.0), P, 0.0)
            return P + d * k["Distance"] * hit[:, None]
        return None

    def cast_from(e, i, aim=None):
        """(x, z, facing) of what lands, or None."""
        t = e["t"]
        if i.get("Centre") == "target" and e.get("on"):
            at_ = place(e["on"], t); return None if at_ is None else (*at_, 0.0)
        if e.get("at", "").startswith("mark:"): o = place(e["at"][5:], t)
        elif e.get("x"): o = (e["x"] - cx, e["z"] - cz)
        else: o = place(e["a"], t)
        if o is None: return None
        f = e.get("f", 0.0)
        if e.get("like") in keeps:
            k = cast_from(keeps[e["like"]], F.actions[str(keeps[e["like"]]["id"])])
            if k is None: return None
            return (k[0], k[1], (k[2] + e.get("spin", 0.0)) % 360)
        if i.get("AimFirst") and e.get("on"):
            who = place(aim or e["on"], t)
            if who is None: return None
            f = deg(who[0] - o[0], who[1] - o[1])
        return (*o, f)

    def plan(s, wander):
        """One seat's way: what they leave behind themselves settled one after another, each clear of the last."""
        mine = sorted((t, key) for key, (t, who) in drops.items() if who == s and t0 <= t <= t1)
        for _, key in mine: left_at.pop(key, None)
        known = {}
        for t, key in mine: path(s, known, wander); known[key] = tuple(ways[s].at(t)); left_at[key] = known[key]
        return path(s, known, wander)

    def path(s, own, wander):
        mine = fixed[s]; when, must, ban, on_me = set(), {}, {}, []
        for by, until, _, x, z, exact in mine:
            for t in (by, until):
                if any(e["t"] <= t <= e["t"] + 0.6 and by <= e["t"] and t > by for _, e, _ in throws): continue      # thrown off it by then
                if t0 - 8 <= t <= t1 + 8: when.add(round(t, 2)); must[round(t, 2)] = (x, z)
        for e, i in things:
            hits = {name(h) for h in e.get("hits") or []} | ({name(e["on"])} if i.get("Spares") else set()); t = e["t"]; when.add(t)
            if s not in hits:
                src = e.get("at", "")[5:] if e.get("at") else None
                if src in drops and drops[src][1] == s and src not in own and t0 <= drops[src][0] <= t1: continue
                for aim in ("T1", "T2") if e.get("on") in ("MT", "OT") and i.get("AimFirst") else (None,):
                    c = cast_from(e, i, aim) if aim != s else None
                    if c: ban.setdefault(t, []).append((i, *c))
            if e.get("at") and drops.get(e["at"][5:], (0, 0))[1] == s and i["Kind"] == "circle":
                td = drops[e["at"][5:]][0]; on_me.append((td, i["Radius"], [o for o in ALL if o != s and o not in hits and o in ways], t))
            if name(e.get("on") or "") == s and i.get("Centre") == "target" and i["Kind"] == "circle": on_me.append((t, i["Radius"], [o for o in ALL if o != s and o not in hits and o in ways], t))
        for key, (t, who) in drops.items():
            if who == s and t0 <= t <= t1:
                when.add(t)
                if key in own: must.setdefault(round(t, 2), own[key])
        when = sorted(when)
        # And all the while in between.
        for by, until, _, x, z, exact in mine:
            for t in when:
                if by < t < until and not any(e["t"] <= t and by <= e["t"] for _, e, _ in throws): must.setdefault(round(t, 2), (x, z))
        # Moments a few hundredths apart are one.
        steps = []
        for t in when:
            if steps and t - steps[-1][-1] < 0.2 and not (round(t, 2) in must and any(round(q, 2) in must and must[round(q, 2)] != must[round(t, 2)] for q in steps[-1])): steps[-1].append(t)
            else: steps.append([t])
        extra = [m for m in dict.fromkeys(must.values())]
        P = np.vstack([G, np.array(extra, np.float32)]) if extra else G; where = {m: len(G) + n for n, m in enumerate(extra)}
        if extra:
            E = P[len(G):]; cross_ = np.hypot(E[:, None, 0] - G[None, :, 0], E[:, None, 1] - G[None, :, 1]); D = np.block([[DG, cross_.T], [cross_, np.hypot(E[:, None, 0] - E[None, :, 0], E[:, None, 1] - E[None, :, 1])]])
        else: D = DG
        homes = np.array(HOME[s] if s not in F.homes else F.homes[s]); pull_ = 0.004 * (1 if not wander else rnd.uniform(0.2, 2.0)) *  np.hypot(P[:, 0] - homes[0], P[:, 1] - homes[1])
        cost, back = None, []
        for k, ts in enumerate(steps):
            here = pull_.astype(np.float32); forced = next((must[round(t, 2)] for t in ts if round(t, 2) in must), None)
            for t in ts:
                for i, x, z, f in ban.get(t, []):
                    here += np.where(covered(i, x, z, f, P, MARGIN), 1000.0, 0.0) + np.where(covered(i, x, z, f, P, 0.15), 1500.0, 0.0)
                for u, r, others, lands in on_me:
                    if u == t:
                        for o in others: ox, oz = ways[o].at(lands); here += np.where(np.hypot(P[:, 0] - ox, P[:, 1] - oz) <= r + MARGIN, 1200.0, 0.0)
            for z, u in floors:
                if z["t"] - 0.3 <= ts[-1] and u >= ts[0]:
                    o = place(z["at"][5:], ts[0]) if z.get("at") else None
                    if z.get("at") and (o is None or drops[z["at"][5:]][1] == s and drops[z["at"][5:]][0] > ts[0] - 1): continue
                    here += np.where(zoned(z, P, cx, cz, 0.8, o), 3000.0 if z.get("v") else 700.0, 0.0)
            if forced is not None: only_ = np.full(len(P), 1e7); only_[where[forced]] = 0.0; here = np.minimum(here, 3000) + only_
            if cost is None: cost = here; back.append(None)
            else:
                room = ts[0] - steps[k - 1][-1]; reach, stretch = RUN * (room - EARLY - LATE - TURN), RUN * room
                # Not every place to come from: the cheapest, some of everywhere, and whatever is in reach of where they must be next.
                src = np.argpartition(cost, 160)[:160] if len(cost) > 200 else np.arange(len(cost))
                some = np.arange(k % 4, len(cost), 4); src = np.union1d(src, some[cost[some] < cost.min() + 900])
                if where: src = np.union1d(src, np.array(list(where.values()), int))
                if forced is not None: src = np.union1d(src, np.argsort(cost + 30 * np.maximum(0, D[:, where[forced]] - max(reach, 0)))[:60])
                far = landed(s, P, steps[k - 1][-1], ts[0]); d = D[src] if far is None else np.hypot(far[src][:, None, 0] - P[None, :, 0], far[src][:, None, 1] - P[None, :, 1])
                go = cost[src][:, None] + d * np.float32(1.0 - 0.003 * min(k, 100)) + np.where(d <= max(reach, 0.01), np.float32(0), np.where(d <= stretch, np.float32(60) + 30 * np.maximum(0, d - reach), np.float32(4000)))
                for z, u in whole:
                    if z["t"] <= ts[-1] and u >= steps[k - 1][-1]:
                        a = math.radians(z.get("f", 0.0)); side = np.sign((P[:, 0] - z["x"] + cx) * math.cos(a) + (P[:, 1] - z["z"] + cz) * math.sin(a)); was_ = side if far is None else np.sign((far[:, 0] - z["x"] + cx) * math.cos(a) + (far[:, 1] - z["z"] + cz) * math.sin(a)); go = go + np.where(was_[src][:, None] * side[None, :] < 0, np.float32(6000), np.float32(0))
                pick = go.argmin(0); back.append(src[pick]); cost = go[pick, np.arange(go.shape[1])] + here
        at_ = int(cost.argmin()); path = [at_]
        for b in reversed(back[1:]): at_ = int(b[at_]); path.append(at_)
        path.reverse(); legs = []
        for ts, q in zip(steps, path):
            xz = (float(P[q][0]), float(P[q][1]))
            if legs and tuple(legs[-1][2:4]) == xz: legs[-1][1] = ts[-1]
            else: legs.append([ts[0], ts[-1], *xz])
        ways[s] = Way(legs); return float(cost.min())

    # Whoever has the most said about where they go first.
    order = sorted(only or ALL, key=lambda s: (-len(fixed[s]), ALL.index(s)))
    for s in ALL:
        if only and s not in only and fixed[s]: ways[s] = Way([[q[0], q[1], q[3], q[4]] for q in fixed[s]])
    total, best = {}, (1e18, {}, {})

    def still():
        """How many are caught, as everyone's way now stands."""
        n = 0; who = [s for s in ALL if s in ways]
        for e, i in things:
            hits = {name(h) for h in e.get("hits") or []} | ({name(e["on"])} if i.get("Spares") else set()); c = cast_from(e, i)
            if c: n += sum(1 for s, o in zip(who, covered(i, *c, np.array([ways[s].at(e["t"]) for s in who], np.float32), 0.1)) if o and s not in hits)
        return n
    for n in range(rounds):
        for s in order: total[s] = plan(s, n)
        caught = still()
        if n and caught * 10000 + sum(total.values()) < best[0]: best = (caught * 10000 + sum(total.values()), dict(ways), dict(left_at))
        if n and not caught: break
        if n > 1: rnd.shuffle(order)
    ways.clear(); ways.update(best[1]); left_at.clear(); left_at.update(best[2])
    # What still catches whom, for whoever writes the fight.
    for e, i in things:
        hits = {name(h) for h in e.get("hits") or []} | ({name(e["on"])} if i.get("Spares") else set()); c = cast_from(e, i)
        if c is None: continue
        here = np.array([ways[s].at(e["t"]) for s in ALL if s in ways], np.float32); who = [s for s in ALL if s in ways]
        got = [s for s, o in zip(who, covered(i, *c, here, 0.1)) if o and s not in hits]
        if got: p.warn.append(f"caught {i['Name']} ({e['id']}) at {e['t']:.0f}s from ({c[0]:.0f},{c[1]:.0f}) f{c[2]:.0f}"); p.caught = getattr(p, "caught", []) + [(e["id"], e["t"], got, [tuple(round(float(q)) for q in ways[s].at(e["t"])) for s in got])]
    # Where the floor is deadly in between, they stay put until they have to go: nobody wanders back to the boss over a hole.
    deadly = [(e["t"], u) for e, u in floors if e.get("v") and e["n"] != "outrect" and not (e["n"] == "donut" and e["s"] >= F.radius)]
    if deadly:
        for s in order:
            legs = ways[s].legs; after = min((q for q in fixed[s] if q[0] > t1), key=lambda q: q[0], default=None)
            for n, l in enumerate(legs):
                nxt = legs[n + 1] if n + 1 < len(legs) else ([after[0], after[1], after[3], after[4]] if after else None)
                end = nxt[0] - math.hypot(nxt[2] - l[2], nxt[3] - l[3]) / RUN - 0.75 if nxt else 1e9
                end = min(end, max((u for a, u in deadly if a < min(end, l[1] + 60) and u > l[1]), default=l[1]), l[1] + 60)
                end = min([end] + [e["t"] for _, e, _ in throws if e["t"] > l[1] - 0.5 or l[0] <= e["t"] <= l[1] + 0.05])
                if end > l[1]: l[1] = end
    for s in order:
        for a, b, x, z in ways[s].legs:
            if b < t0 or a > t1 or any(abs(q[3] - x) < 0.01 and abs(q[4] - z) < 0.01 and q[0] <= a + 0.01 and q[1] >= b - 0.01 for q in fixed[s]): continue
            covers = [q for q in fixed[s] if abs(q[3] - x) < 0.01 and abs(q[4] - z) < 0.01 and q[0] <= b and q[1] >= a]
            for q in covers: p.spots.remove(q) if q in p.spots else None
            exact = next((q[5] for q in covers if q[5]), "hold" if deadly else "soft")
            p.spots.append([a - (EARLY if not covers else 0.0), b + (LATE if not covers else 0.0), s, x, z, exact])


HOME = {"T1": (0, -6), "T2": (-4, -5), "D1": (-4, 4), "D2": (4, 4), "H1": (-5, 9), "H2": (5, 9), "D3": (-4, 11), "D4": (4, 11)}


# The stretches of each fight where the way through is worked out here: where dodging as it comes gets someone caught.
STRETCHES = {
    "m10s": [(58, 66), (208, 222), (227, 231), (254, 262), (343, 392), (497, 503), (518, 523)],
    "m11s": [(83, 92), (109, 117), (222, 228), (386, 462)],
    "m12s1": [(76, 99), (144, 167), (213, 233), (252, 266)],
    "m12s2": [(125, 140), (158, 170), (336, 341), (401, 406), (484, 490)],
    "m2s": [(27, 32), (45, 50), (273, 299), (341, 363), (386, 391), (469, 479)],
    "m4s1": [(43, 48)], "m4s2": [(17, 33), (134, 139)],
    "m5s": [(96, 118), (236, 252), (524, 541)],
    "m6s": [(473, 510), (555, 560), (584, 594)],
    "m7s1": [(54, 73)], "m7s2": [(138, 170)], "m7s3": [(56, 61), (125, 134), (162, 177), (260, 265)],
    "m8s1": [(40, 46), (78, 90), (159, 165), (275, 281), (284, 290), (296, 305)],
    "m9s": [(188, 213.5)],
    "p12s1": [(128, 141), (292, 300)], "p12s2": [(214, 228), (381, 392), (399, 413)],
    "p1s": [(241, 248), (371, 376)], "p2s": [(48, 60), (231, 264), (412, 425), (550, 562)], "p3s": [(551, 558), (594, 599)],
    "p4s1": [(374, 393)], "p4s2": [(471, 476)], "p5s": [(174, 179)], "p6s": [(328, 349)], "p7s": [(352, 356), (497, 506)],
    "p8s1": [(157, 162), (219, 231), (296, 307), (434, 462)], "p8s2": [(193, 198), (256, 273), (367, 372)],
}
