"""AAC Cruiserweight M3 (Savage), the second room: between the buildings."""
from m7_common import *

T = 158.0
HOME = {"T1": (0, -8), "T2": (4, -7), "D1": (-4, -5), "D2": (4, -3), "H1": (-4, 4), "H2": (4, 4), "D3": (-3, 8), "D4": (3, 8)}
FIGHT = Fight("m7s2", "M7S Part 2 - Brute Abombinator", 1261, 0x4783, "Brute Abombinator", 198.0, center=(100.0, 5.0), y=-200.0, radius=25.0, square=True, auto=42330, start=(0, -22), begin=12.0, homes=HOME, floors={0: 1})
WALLS = {0: (0, -25), 90: (12.5, 0), 180: (0, 25), 270: (-12.5, 0)}


def swing(p, t, club, glower=True):
    """He leaps to a wall and swings from there; then a beam down the middle of it while everyone spreads."""
    w = p.one([0, 180, 90, 270])
    x, z = WALLS[w]
    p.say_cast(t - 3.9, {0: 42381, 180: 42380, 90: 42383, 270: 42385}[w], 4.0)
    p.move(t - 3.7, BOSS, x, z, w + 180)
    p.aoe(t, 42386 if club else 42387, cone(25, 180) if club else donut(21.7, 88), x, z, w + 180, s=8.1, name="Brutish Swing", base=330)
    shape = cone(25, 180) if club else donut(21.7, 88)
    p.camp(t, [(ALL, clear([(shape, x, z, w + 180)], (0, 0), 24, True, grow=1.5, bad=lambda a, b: abs(a) > 11))])
    if not glower: return
    p.cast(t + 3.6, 42373, 2.7)
    b = t + 4.9
    p.aoe(b, 43340, rect(65, 14), x, z, w + 180, s=4.0, name="Glower Power", base=330)
    p.spread(b - 0.1, 42374, ALL, 6.0, name="Electrogenetic Force", base=180)
    if w in (0, 180): spots = [(-10.5, -19), (-10.5, -6.5), (-10.5, 6.5), (-10.5, 19), (10.5, -19), (10.5, -6.5), (10.5, 6.5), (10.5, 19)]
    else: spots = [(-8, -14.5), (0, -9.5), (8, -14.5), (-12, -8.8), (-8, 14.5), (0, 9.5), (8, 14.5), (12, 8.8)]
    p.go(b - 0.1, dict(zip(ALL, spots)), exact=True)


def flare(p, t):
    p.say_cast(t - 1.3, 42377, 5.3)
    s = p.one(HEALS + DPS); p.icon(t - 6.5, s, 327)
    p.aoe(t, 43156, circle(23, Centre="target"), name="Abominable Blink", base=200, hits=[s], dd=False); p.ev[-1]["on"] = s
    side = p.one([-1, 1])
    p.go(t, {s: (0, 23.5 * side)}); p.camp(t, [([o for o in ALL if o != s], (0, -8 * side))])


def pull(p):
    r = p.r
    p.map(0.02, 0, 0x00020001)
    p.zone(0.05, "room", "outrect", 0, 0, 12.5, 25.0, why="fell between the buildings")
    p.F.info(42367, "", 0, dict(Kind="none")); p.F.info(42368, "", 0, dict(Kind="none"))
    p.mark(168 - T, "Brutish Swing")
    club = ring(p, 170.4 - T, (42367, 42368)); swing(p, 184.4 - T, club)
    p.raid(195.2 - T, 42375, 5.0, 350, "Revenge of the Vines")
    p.mark(204 - T, "Thorny Deathmatch")
    p.say_cast(206.3 - T, 42376, 3.0); p.tether(207.5 - T, BOSS, "MT", 338, 40.0)
    club = ring(p, 210.4 - T, (42367, 42368)); flare(p, 222.5 - T)
    p.say_cast(231.6 - T, 42378, 4.0)
    for _ in range(60):
        hz = [(237.6 + 2 * n - T, circle(8), r.uniform(-12, 12), r.uniform(-24, 24), 0) for n in range(3) for _ in range(6)]
        path = route(p, hz, (0.0, 0.0), 232.0 - T, size=24, step=1.5, grow=0.7, bad=lambda t, x, z: abs(x) > 11.5)
        if path: break
    for t, sh, x, z, _ in hz: p.aoe(t, 42379, sh, x, z, s=5.0, name="Sporesplosion", base=230)
    follow(p, path or [])
    swing(p, 246.8 - T, club); p.raid(257.6 - T, 42375, 5.0, 350, "Revenge of the Vines")
    p.mark(264 - T, "Demolition Deathmatch")
    p.say_cast(266.7 - T, 42390, 3.0)
    for i, s in enumerate(p.mix(HEALS + DPS)[:4]): p.tether(268.0 - T, p.enemy(267.5 - T, f"WALL{i}", 0x4785, "Brute Abombinator", -15 if i % 2 else 15, -12 + 8 * i, 90 if i % 2 else 270, until=325.0 - T), s, 325, 50.0)
    flare(p, 281.1 - T)
    p.say_cast(288.1 - T, 42391, 4.0)
    club = ring(p, 295.2 - T, (42367, 42368))
    order = list(zip(p.mix(SUP), p.mix(DPS)))
    for n, t in enumerate((294.2, 299.2, 304.2, 309.2)):
        two = order[n]; turned = p.coin()
        # Never where the last pair's thorns are about to come up, nor in line with them.
        z = p.one([-20, 20]) if n == 0 else -z; u = (10.5, 3.6)[n % 2]; spots = [(-u, z), (u, z)]
        p.icon(t - 5 - T, two, 466); p.spread(t - T, 42392, two, 6.0, name="Strange Seeds", s=5.0)
        p.go(t - T, dict(zip(two, spots))); p.camp(t - T, [([s for s in ALL if s not in two], (0, -4 if z > 0 else 4))])
        plants(p, t + 4.7 - T, spots, turned, (42393, 42394))
    spots = [(-8, -18), (8, -6), (-8, 6), (8, 18)]
    killer(p, 319.1 - T, spots); plants(p, 323.8 - T, spots, p.coin(), (42396, 42397))
    swing(p, 329.2 - T, club); p.raid(340.0 - T, 42375, 5.0, 350, "Revenge of the Vines")
    p.raid(352.1 - T, 42398, 6.0, 360, "Powerslam")
