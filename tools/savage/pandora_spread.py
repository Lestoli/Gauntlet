"""Pandora with a spread on everyone every time the lines of Fulgent Blade pulse: ours, not the duty's.

Eight pulses, two seconds apart, up to Akh Morn. Everyone keeps to their own part of the room and finds a gap of their own
there, five yalms from anybody else's; the west half is the party that stacks west afterwards."""
import numpy as np
import pandora
from lib import *

F0 = pandora.FIGHT
FIGHT = Fight("pandora_spread", "Pandora (FRU P5) - spreads on every line", F0.territory, F0.boss, F0.boss_name, F0.length, auto=0, hp=F0.hp, start=(0, 0), floors=F0.floors)
BOLT, MARKER, R = 40160, 558, 5.0      # Sinbound Thunder III; a five yalm circle on someone for five seconds
HOME = {"T1": 338, "H1": 293, "D3": 248, "D1": 203, "T2": 22, "H2": 67, "D4": 112, "D2": 157}
GRID = np.array([(x, z) for x in np.arange(-18.5, 18.6, 0.5) for z in np.arange(-18.5, 18.6, 0.5) if math.hypot(x, z) <= 18.5])


def spreads(p, c, strips, west, east):
    pulses = []
    for t in sorted({round(s[0], 2) for s in strips if s[0] < c + 32.3}):
        if pulses and t - pulses[-1][0] < 0.4: pulses[-1].append(t)
        else: pulses.append([t])
    rng = np.random.default_rng(p.r.randrange(1 << 30)); seats = list(HOME); home = np.array([at(HOME[s], 12.0) for s in seats])
    stack = np.array([west if s in G1 else east for s in seats]); here = None
    gap = lambda a, b: np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1])
    beam = [(0.0, [], 0.0)]      # (cost, where everyone is at each pulse so far, longest run): the few best plans are carried on
    for n, ts in enumerate(pulses):
        ok = np.ones(len(GRID), bool)
        for t, _, x, z, f, _ in strips:
            if round(t, 2) in ts: a = at(f, 1.0); d = (GRID[:, 0] - x) * a[0] + (GRID[:, 1] - z) * a[1]; ok &= ~((d > -0.6) & (d < 5.6))
        P = GRID[ok]; left = len(pulses) - 1 - n; found = []; ds = gap(P, stack); dh = gap(P, home)
        near = gap(P, P) >= R + 0.5
        for score, plan, longest in beam:
            here = plan[-1] if plan else None; dp = gap(P, here) if plan else np.zeros_like(dh)
            # Near home and not far from where they are; by the last of them, near where they have to stack as well.
            cost = 0.5 * dh + 0.6 * dp + 9 * np.maximum(0, dp - 7.5) + (6 * np.maximum(0, ds - 7.5) + ds if left == 0 else 0.4 * ds if left == 1 else 0)
            for k in range(50):
                c2 = cost + (rng.random(cost.shape) * 2.5 if k else 0); order = rng.permutation(8) if k % 2 else np.argsort(-c2.min(0)); free = np.ones(len(P), bool); pick = []
                for s in order:
                    i = int(np.where(free, c2[:, s], 1e9).argmin())
                    if not free[i]: break
                    pick.append((s, i)); free &= near[i]
                else:
                    q = np.zeros((8, 2)); v = 0.0
                    for s, i in pick: q[s] = P[i]; v += cost[i, s]
                    found.append((score + v, plan + [q], max(longest, max(dp[i, s] for s, i in pick))))
        assert found, f"no room for eight at {ts[0]}"
        found.sort(key=lambda f: f[0]); beam = found[:12]
    _, plan, run = beam[0]
    p.widest = max(getattr(p, "widest", 0), run); p.home = max(getattr(p, "home", 0), np.hypot(*(plan[-1] - stack).T).max())
    for ts, here in zip(pulses, plan):
        p.go(ts[0] - 0.12, {s: tuple(float(v) for v in here[i]) for i, s in enumerate(seats)}, ts[-1] + 0.1, exact=True)
        # Its vulnerability is gone before the next pulse (see alone()): a second one at the same moment is what kills.
        p.spread(ts[0] + 0.02, BOLT, ALL, R, base=46, name="Sinbound Thunder III")
    for t in (12.1, 17.2, 22.3, 27.4): p.icon(c + t, ALL, MARKER)
    p.solve(c + 32.0, c + 34.5)


def pull(p): pandora.pull(p, spreads)
