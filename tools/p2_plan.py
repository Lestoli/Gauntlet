"""Kefka phase 2 (Forsaken / the Path of Light): where each seat stands for every tower set, worked out
ahead and checked against how the set resolves, so the bots can simply walk there.

Coordinates are local to the arena middle: x east, z south (north is -z). Seats in party-list order are
T1 T2 H1 H2 D1 D2 D3 D4 (p1-8).

Rules (the static's strat):
  * Forsaken: line up p1-8 west to east.
  * Odd sets (2 stacks + 1 cone + 1 ball soak): the leftmost stack takes the left tower, the rightmost the
    right one (left/right as seen from between the towers looking at the middle). The soaking cone goes in the
    left tower and is hit by the left stack; the soaking ball goes in the right tower. Of the other two cones,
    one stands in the left stack outside the tower, the other baits the soaking cone (nearest to it, outside
    the stack and the tower). The other two balls stand in the right stack outside the tower.
  * Even sets (2 cones + 2 balls soak, from the last set's soakers): the lower-numbered ball and cone take the
    left tower, the higher ones the right. Cones stand on the inner side to take the copies' jumps (the four
    nearest Kefka); balls on the outer side. Of the other four, two take the other jumps and two bait the
    cones, nobody overlapping a jump.
  * Before sets 3, 5 and 7 the copies' half-room cleaves are baited: Future's End faces them at the party, so
    the party baits opposite the towers; Past's End turns them away, so the party baits between the towers.
"""
import math
import random

SEATS = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"]
ORDER = {s: i for i, s in enumerate(SEATS)}
TOWER_R = 4.0
TOWER_IN = 0.7     # soakers stand at least this far in from a tower's edge: plainly in it, not on the rim
SHAPE_R = 5.0
CONE_HALF = 45.0
ARENA = 17.5
SAFE = 0.6


def tower_at(i):
    a = math.radians((i - 1) * 45.0)
    return (8.0 * math.sin(a), -8.0 * math.cos(a))


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def norm(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n) if n > 1e-6 else (0.0, -1.0)


def frame(t):
    """Outward unit (from the middle through the tower) and the tangent."""
    u = norm(t)
    return u, (-u[1], u[0])


def left_right(ta, tb):
    m = ((ta[0] + tb[0]) / 2, (ta[1] + tb[1]) / 2)
    f = norm((-m[0], -m[1]))
    left = (f[1], -f[0])
    da = (ta[0] - m[0]) * left[0] + (ta[1] - m[1]) * left[1]
    return (ta, tb) if da > 0 else (tb, ta)


def in_cone(origin, toward, p, half=CONE_HALF, length=40.0):
    d = sub(p, origin)
    r = math.hypot(*d)
    if r < 1e-6 or r > length:
        return r < 1e-6
    f = norm(sub(toward, origin))
    cos = (d[0] * f[0] + d[1] * f[1]) / r
    return cos >= math.cos(math.radians(half + 5.0))


# ---- checking a set as it resolves: how far each rule is from being met (0 = met with room to spare)
def penalty(pos, soak_l, soak_r, tl, tr, stacks=(), balls=(), cones=(), jumps=None, cleaves=None):
    """pos: seat -> (x,z). soak_l/soak_r: the two seats meant for each tower. stacks: (holder, (members...)).
    balls: holders. cones: (holder, baiter). jumps: the four seats meant for the copies' jumps. cleaves:
    [(origin, direction unit)] half-rooms landing on this layout."""
    bad = 0.0
    for p in pos.values():
        bad += max(0.0, math.hypot(*p) - ARENA)
    for tower, mine in ((tl, soak_l), (tr, soak_r)):
        for s, p in pos.items():
            d = dist(p, tower)
            bad += max(0.0, d - (TOWER_R - TOWER_IN)) if s in mine else max(0.0, TOWER_R + SAFE - d)
    if jumps:
        for j in jumps:
            rj = math.hypot(*pos[j])
            for s, p in pos.items():
                if s in jumps:
                    if s != j:
                        bad += max(0.0, SHAPE_R + SAFE - dist(p, pos[j]))
                    continue
                bad += max(0.0, rj + SAFE - math.hypot(*p))
                bad += max(0.0, SHAPE_R + SAFE - dist(p, pos[j]))
    if cleaves:
        for origin, d in cleaves:
            for p in pos.values():
                bad += max(0.0, (p[0] - origin[0]) * d[0] + (p[1] - origin[1]) * d[1] + SAFE)
    for holder, members in stacks:
        for s, p in pos.items():
            if s == holder:
                continue
            d = dist(p, pos[holder])
            bad += max(0.0, d - (SHAPE_R - SAFE)) if s in members else max(0.0, SHAPE_R + SAFE - d)
    for holder in balls:
        for s, p in pos.items():
            if s != holder:
                bad += max(0.0, SHAPE_R + SAFE - dist(p, pos[holder]))
    for holder, baiter in cones:
        here, aim = pos[holder], pos[baiter]
        da = dist(aim, here)
        f = norm(sub(aim, here))
        for s, p in pos.items():
            if s in (holder, baiter):
                continue
            bad += max(0.0, da + SAFE - dist(p, here))
            v = sub(p, here)
            r = math.hypot(*v)
            if r > 1e-6:
                cos = (v[0] * f[0] + v[1] * f[1]) / r
                bad += 6.0 * max(0.0, cos - math.cos(math.radians(CONE_HALF + 8.0)))
    return bad


def settle(pos, score, rng, steps=12000, fixed=()):
    """Nudges seats about until every rule holds (or it can do no better). Fixed seats stay put."""
    pos = dict(pos)
    best = score(pos)
    seats = [s for s in pos if s not in fixed]
    for n in range(steps):
        if best <= 1e-9:
            break
        s = rng.choice(seats)
        sigma = 2.5 if n < steps // 3 else 1.0 if n < 2 * steps // 3 else 0.35
        old = pos[s]
        pos[s] = (old[0] + rng.gauss(0, sigma), old[1] + rng.gauss(0, sigma))
        now = score(pos)
        if now <= best:
            best = now
        else:
            pos[s] = old
    return pos, best


def odd_set(holders, soakers, tl, tr, rng, cleaves=None):
    """holders: seat -> shape for everyone. soakers: the four soaking (2 stack, cone, ball)."""
    stacks = sorted([s for s in soakers if holders[s] == "stack"], key=ORDER.get)
    k = [s for s in soakers if holders[s] == "cone"][0]
    b = [s for s in soakers if holders[s] == "ball"][0]
    rest = [s for s in SEATS if s not in soakers]
    # Who goes where is by role, not shape (every recorded pull): the tank not soaking joins the stack that
    # hits the soaking cone, the two damage dealers not soaking take the other stack, and the healer not
    # soaking baits the soaking cone. (Named cones/balls below for the spots they take.)
    tank = [s for s in rest if s in ("T1", "T2")]
    healer = [s for s in rest if s in ("H1", "H2")]
    dps = sorted([s for s in rest if s.startswith("D")], key=ORDER.get)
    if len(tank) == 1 and len(healer) == 1 and len(dps) == 2:
        cones, balls = [tank[0], healer[0]], dps
    else:
        cones = sorted([s for s in rest if holders[s] == "cone"], key=ORDER.get)
        balls = sorted([s for s in rest if holders[s] == "ball"], key=ORDER.get)
    sl, sr = stacks[0], stacks[1]
    # Every odd set starts from one layout, so they all look the same: each stack on its tower's side facing the
    # other tower, the cone and the ball on the outer side, those not soaking outside, between and behind the
    # towers. (Sets 3, 5 and 7 need it, for the half-room cleaves just before them; the static wants set 1 to match.)
    # x to the right as seen facing the middle from between the towers, y outward.
    out = norm(((tl[0] + tr[0]) / 2, (tl[1] + tr[1]) / 2))
    right = norm(sub(tr, tl))
    at = lambda x, y: (right[0] * x + out[0] * y, right[1] * x + out[1] * y)
    pos = {k: at(-8.0, 7.3), sl: at(-4.4, 6.1), cones[0]: at(-4.4, 10.4), cones[1]: at(-9.3, 9.1),
           sr: at(2.95, 7.2), b: at(8.5, 6.2), balls[0]: at(0.0, 9.7), balls[1]: at(2.0, 10.5)}
    score = lambda p: penalty(p, (sl, k), (sr, b), tl, tr, stacks=[(sl, (k, cones[0])), (sr, tuple(balls))],
                              balls=[b], cones=[(k, cones[1])], cleaves=cleaves)
    pos, bad = settle(pos, score, rng)
    return pos, bad, (sl, k), (sr, b)


def even_set(holders, soakers, tl, tr, rng):
    """soakers hold two cones and two balls. Returns positions and the four jump targets."""
    cones = sorted([s for s in soakers if holders[s] == "cone"], key=ORDER.get)
    balls = sorted([s for s in soakers if holders[s] == "ball"], key=ORDER.get)
    rest = sorted([s for s in SEATS if s not in soakers], key=ORDER.get)
    # The tank and the lower-numbered damage dealer take the other two jumps; the healer and the
    # higher-numbered one bait the cones (every recorded pull).
    if [s[0] for s in rest] == ["T", "H", "D", "D"]:
        jumpers, baiters = [rest[0], rest[2]], [rest[1], rest[3]]
    else:
        jumpers, baiters = rest[:2], rest[2:]
    ul, vl = frame(tl)
    ur, vr = frame(tr)
    jumps = (cones[0], cones[1], jumpers[0], jumpers[1])
    # The jumps are taken in a box round Kefka: the two tower cones on the towers' inner edges, the
    # other two straight across the middle from them.
    pos = {cones[0]: add(tl, ul, -3.3), cones[1]: add(tr, ur, -3.3), balls[0]: add(tl, ul, 3.0), balls[1]: add(tr, ur, 3.0)}
    for j, c in zip(jumpers, (cones[1], cones[0])):
        pos[j] = (-pos[c][0], -pos[c][1])
    for c, bt, t in zip(cones, baiters, (tl, tr)):
        u, v = frame(t)
        pos[bt] = add(add(pos[c], v, 5.8), u, 1.0)
    score = lambda p: penalty(p, (cones[0], balls[0]), (cones[1], balls[1]), tl, tr, balls=balls,
                              cones=list(zip(cones, baiters)), jumps=jumps)
    pos, bad = settle(pos, score, rng, fixed=set(jumps) | set(balls))
    return pos, bad, jumps


def bait(towers, future, r=15.5):
    """Where the party stands as the copies start their half-rooms."""
    m = ((towers[0][0] + towers[1][0]) / 2, (towers[0][1] + towers[1][1]) / 2)
    d = norm(m)
    if future:
        d = (-d[0], -d[1])
    c = (d[0] * r, d[1] * r)
    t = (-d[1], d[0])
    spots = {}
    for i, s in enumerate(SEATS):
        row, col = divmod(i, 4)
        spots[s] = add(add(c, t, (col - 1.5) * 0.7), d, (row - 0.5) * 0.7)
    return spots, c


def cleaves_from(origins, baiters, future):
    """Each copy turns to one of the baiters at random: every way it could turn has to miss the towers."""
    out = []
    for o in origins:
        for b in baiters:
            d = norm(sub(b, o))
            if not future:
                d = (-d[0], -d[1])
            out.append((o, d))
    return out
