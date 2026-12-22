"""AAC Cruiserweight M3 (Savage), the first room: Brute Abombinator."""
from m7_common import *

FIGHT = Fight("m7s1", "M7S Part 1 - Brute Abombinator", 1261, 0x4783, "Brute Abombinator", 152.0, square=True, auto=42330, start=(0, 0))


def pull(p):
    r = p.r
    impact(p, 10.5, 6)
    p.mark(22, "Stoneringer"); smash(p, 33.0)
    p.mark(40, "Spores and seeds")
    p.say_cast(43.3, 42345, 3.0)
    sacs = [turn((11, 0), a) for a in (45, 135, 225, 315)]
    for n, (t, aid) in enumerate(((48.4, 42346), (53.9, 42347))):
        for x, z in sacs: p.aoe(t, aid, circle(8), x, z, s=4.0, name="Spore Sac" if n == 0 else "Pollen", base=250)
    adds = [p.enemy(56.0, f"BA{i}", 0x4784, "Blooming Abomination", x, z, 180, until=90.0, hp=1.9, add=True) for i, (x, z) in enumerate(sacs)]
    sinister(p, 60.8, 19)
    for x, z in ((-11, 3), (0, -6), (11, 6), (2, 12)): p.aoe(70.7, 42354, circle(12), x, z, s=3.0, name="Roots of Evil", base=230)
    p.aoe(78.4, 43278, cross(50, 10), 0, 0, 0, s=7.0, by=adds[0], name="Crossing Crosswinds", base=230)
    p.say_cast(93.4, 42357, 4.0)
    p.mark(96, "Explosions")
    for _ in range(60):
        c = [(0, -16), (0, 16), (-16, 0), (16, 0), (0, 0)]
        three = p.mix(c[:4])[:3]
        hz = [(105.4 + 2.55 * n, circle(22), x, z, 0) for n, (x, z) in enumerate(three)]
        path = route(p, hz, (0.0, 0.0), 98.0, grow=0.4, step=1.5, speed=6.2)
        if path: break
    for t, sh, x, z, _ in hz: p.aoe(t, 42358, sh, x, z, s=9.0, name="Explosion", base=300)
    follow(p, path or [])
    smash(p, 118.5)
    pulp(p, 127.3)
    p.raid(148.0, 42364, 8.0, 330, "Neo Bombarian Special")
