"""AAC Cruiserweight M3 (Savage), down among the buildings still, the floor broken out square: Brute Abombinator to the end."""
from m7_common import *

T = 364.0
FIGHT = Fight("m7s3", "M7S Part 3 - Brute Abombinator", 1261, 0x4783, "Brute Abombinator", 307.0, center=(100.0, 5.0), y=-200.0, square=True, auto=42330, start=(0, 0), floors={0: 1, 1: 1})


def swing(p, t, club):
    """From one side of the room. Returns which."""
    w = p.one(CARD); x, z = at(w, 20.0)
    p.say_cast(t - 3.8, p.one([42402, 42411, 42412]), 3.0); p.move(t - 3.6, BOSS, x, z, w + 180)
    p.aoe(t, 42403 if club else 42405, cone(25, 180) if club else donut(21.7, 88), x, z, w + 180, s=6.7, name="Brutish Swing", base=290)
    return w


def lariat(p, t):
    """Across the room, a strip left on one side."""
    w = p.one(CARD); right = p.coin(); x, z = turn((-4 if right else 4, -22), w)
    p.say_cast(t - 0.5, 42407 if right else 42409, 3.5); p.move(t - 0.3, BOSS, *at(w, 19.0), w + 180)
    p.aoe(t, 42408 if right else 42410, rect(70, 32), x, z, w + 180, s=4.0, name="Lashing Lariat", base=330)
    p.camp(t, [(ALL, turn((16 if right else -16, 0), w))])


def tower(p, t):
    p.say_cast(t - 1.0, 42413, 4.0); p.move(t - 0.5, BOSS, 0, 0)
    p.tower(t, 42414, 0, 0, 8.0, ALL, s=5.0, base=85, name="Slaminator"); p.clock(t, 5.0)


def electro(p, t, w):
    """The beam down the middle, everyone apart at the sides."""
    x, z = at(w, 20.0)
    p.cast(t - 1.2, 43338, 0.7)
    p.aoe(t, 43358, rect(65, 14), x, z, w + 180, s=2.0, name="Glower Power", base=330)
    p.spread(t - 0.1, 42374, ALL, 6.0, name="Electrogenetic Force", base=180)
    p.go(t - 0.1, {s: turn(q, w) for s, q in zip(ALL, [(-10, -17), (-18, -8), (-10, 2), (-17, 12), (10, -17), (18, -8), (10, 2), (17, 12)])})


def pull(p):
    r = p.r; p.map(0.02, 1, 0x00020001)
    impact(p, 381.5 - T, 7)
    p.mark(393 - T, "Stoneringer 2")
    club = p.coin(); p.say_cast(395.3 - T, 42400 if club else 42401, 2.0)
    swing(p, 407.9 - T, club); p.raid(409.0 - T, 42553, 0, 250, "Revenge of the Vines"); lariat(p, 415.0 - T)
    w = swing(p, 423.3 - T, not club); electro(p, 426.4 - T, w)
    tower(p, 432.3 - T); impact(p, 441.5 - T, 8)
    smash(p, 464.2 - T)
    p.mark(474 - T, "Debris Deathmatch")
    p.say_cast(476.5 - T, 42416, 3.0)
    for i, s in enumerate(p.mix(HEALS + DPS)[:4]): p.tether(478.0 - T, p.enemy(477.5 - T, f"WALL{i}", 0x4785, "Brute Abombinator", *at(90 * i, 24.0), 90 * i + 180, until=520.0 - T), s, 325, 38.0)
    p.say_cast(481.6 - T, 42345, 3.0); p.move(483.7 - T, BOSS, 0, 0)
    sacs = [turn((11, 0), a) for a in (45, 135, 225, 315)]
    for t, aid, nm in ((486.7, 42346, "Spore Sac"), (492.3, 42347, "Pollen")):
        for x, z in sacs: p.aoe(t - T, aid, circle(8), x, z, s=4.0, name=nm, base=250)
    adds = [p.enemy(494.4 - T, f"BA{i}", 0x4784, "Blooming Abomination", x, z, 180, until=512.0 - T, hp=1.0, add=True) for i, (x, z) in enumerate(sacs)]
    spots = [(-14, -14), (14, -14), (14, 14), (-14, 14)]
    killer(p, 495.7 - T, spots); plants(p, 500.4 - T, spots, p.coin(), (42396, 42397))
    p.say_cast(512.7 - T, 42357, 4.0)
    p.mark(520 - T, "Seeds and pulp"); sinister(p, 531.8 - T, 19)
    for x, z in ((-11, 3), (0, -6), (11, 6)): p.aoe(538.5 - T, 42354, circle(12), x, z, s=3.0, name="Roots of Evil", base=230)
    pulp(p, 543.6 - T); impact(p, 550.0 - T, 8)
    p.mark(565 - T, "Stoneringer 2 with seeds")
    club = p.coin(); p.say_cast(567.7 - T, 42400 if club else 42401, 2.0); p.move(573.6 - T, BOSS, 0, 0)
    p.say_cast(579.6 - T, 43274, 4.0)
    a, b = p.role()
    for n, (t, four) in enumerate(((585.7, a), (599.8, b))):
        spots = [(-19, -19), (19, -19), (19, 19), (-19, 19)]
        p.icon(t - 5 - T, four, 466); p.spread(t - T, 42392, four, 6.0, name="Strange Seeds", s=5.0)
        p.go(t - T, dict(zip(four, spots))); p.camp(t - T, [([s for s in ALL if s not in four], (0, 0))])
        plants(p, t + 5.1 - T, spots, n == 1, (42393, 42394))
    swing(p, 590.4 - T, club); lariat(p, 595.4 - T); swing(p, 604.7 - T, not club); tower(p, 611.2 - T)
    smash(p, 627.3 - T); impact(p, 637.4 - T, 8)
    p.mark(655 - T, "Special Bombarian Special (enrage)")
    p.move(653.3 - T, BOSS, 0, 0)
    p.enrage(669.5 - T, 42417, 10.0, after=42419)
