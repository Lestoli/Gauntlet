"""What the three rooms of M7S share."""
from lib import *

SEED = cross(60, 4)


def impact(p, t, n):
    p.cast(t, 42331, 5.0)
    for i in range(n): p.raid(t + 0.2 + 1.03 * i, 42332, 0, 90, "Brutal Impact")


def ring(p, t, aid_cast):
    """Weapon in hand: the club swings close, the sword far."""
    club = p.coin()
    p.say_cast(t, aid_cast[0] if club else aid_cast[1], 2.0)
    return club


def smash(p, t):
    """Close or far from him, then the tanks take one together on whoever is nearest or farthest. t: the swing."""
    club = ring(p, t - 9.9, (42333, 42334))
    here = p.coin()
    p.say_cast(t - 1.0, 42335 if here else 42336, 3.0)
    p.aoe(t, 42337 if club else 42338, circle(12) if club else donut(9, 60), s=4.0, name="Brutish Swing", base=330)
    rt, rr = {(True, True): (13.2, 19.8), (True, False): (19.8, 13.2), (False, True): (1.0, 8.2), (False, False): (8.2, 1.0)}[(club, here)]
    p.F.info(42341, "Brutal Smash", 1700, circle(6, Centre="target"), Split=True, Share="tanks")
    p.E(t + 1.1, "act", a=p.helper(t + 0.6, t + 1.1, 0, 0, on="T1"), id=42341, x=0, z=0, f=0.0, on="T1", hits=["T1", "T2"])
    p.camp(t, [(TANKS, at(0 if not club else 45, rt)), (HEALS + DPS, at(180 if not club else 225, rr))], t + 1.3)


def killer(p, t, spots):
    for pr, q in zip(PAIRS, spots): p.stack(t, 42395, pr[0], pr, 6.0, name="Killer Seeds", s=5.0, icon=93); p.camp(t, [(pr, q)])


def plants(p, t, spots, turned, which=(42351, 42352)):
    """Where seeds fell, a cross of thorns."""
    out = []
    for x, z in spots:
        f = 45 if turned else 0
        p.aoe(t, which[1], SEED, x, z, f, s=3.0, name="Tendrils of Terror", base=300)
        out.append((SEED, x, z, f))
    return out


def sinister(p, t, size):
    """Four are chased by puddles, four drop seeds; then thorns from the seeds, a stack each side, and the puddles burst."""
    p.say_cast(t - 8.0, 42349, 4.0)
    chased, seeds = p.role()
    p.icon(t - 7.0, seeds, 466)
    spots = [at(45 + 90 * i, 20.0) for i in range(4)] if p.coin() else [at(90 * i, 15.0) for i in range(4)]
    turned = False
    trail = []
    for n in range(4):
        w = t - 4.0 + 2.0 * n
        for i, s in enumerate(chased):
            x, z = (-3 + 6 * (i % 2), -3 + 6 * (i // 2)) if n == 0 else (0, 0)
            k = f"SS{int(t)}{n}{i}"; p.drop(w - 3.05, k, s)
            p.aoe(w, 42353, circle(7), s=3.0, name="Sinister Seeds", mark=k, base=150)
    p.spread(t, 42350, seeds, 6.0, name="Sinister Seeds", s=7.0)
    # Each party's own on its own side: the stacks come right after.
    p.go(t, dict(zip(sorted(seeds, key=lambda s: s not in G1), sorted(spots, key=lambda q: q[0]))))
    hz = plants(p, t + 4.6, spots, turned)
    a = clear(hz, (-8, 4), size, True); b = clear(hz, (8, 4), size, True, apart=([a], 12.5))
    for g, q in zip((G1, G2), (a, b)):
        p.stack(t + 4.7, 42355, g[1], g, 6.0, name="Impact"); p.camp(t + 4.6, [(g, q)], t + 4.9)


def pulp(p, t):
    """Together, then apart: a cone at everyone."""
    p.say_cast(t - 1.0, 42359, 3.0)
    on = p.one(HEALS)
    p.stack(t, 42361, on, ALL, 6.0, name="Pulp Smash", icon=161); p.camp(t, [(ALL, (0, 5))])
    p.F.info(42363, "The Unpotted", 170, cone(60, 30), AimFirst=True)
    p.aimed(t + 2.0, 42363, cone(60, 30), ALL, 0, 5, name="The Unpotted", base=170)
    p.aoe(t + 2.1, 42362, circle(6), 0, 5, s=2.0, name="It Came from the Dirt", base=230)
    p.go(t + 1.95, {s: (at(CLOCK[s], 8.2)[0], at(CLOCK[s], 8.2)[1] + 5) for s in ALL}, t + 2.2, exact=True)
