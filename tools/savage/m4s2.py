"""AAC Light-heavyweight M4 (Savage), second half: Wicked Thunder at the platform's edge."""
from lib import *

HOME = {"T1": (-3, -9), "T2": (3, -9), "D1": (-6, -7), "D2": (6, -7), "H1": (-5, 4), "H2": (5, 4), "D3": (-9, 1), "D4": (9, 1)}
FIGHT = Fight("m4s2", "M4S Part 2 - Wicked Thunder", 1232, 0x43AE, "Wicked Thunder", 418.0, center=(100.0, 165.0), square=True, auto=36446, start=(0, -22), begin=12.0, homes=HOME, floors={17: 1})
FIGHT.bane = {38437: [4000], 39257: [4000], 38438: [4001], 39258: [4001]}      # a cannon of their own charge
FIGHT.purge = {38437: [4001], 39257: [4001], 38438: [4000], 39258: [4000]}
FIGHT.fatal = {4000: dict(Why="Positron ran out"), 4001: dict(Why="Negatron ran out")}
T = 390.0        # the first half's length: times below are the whole fight's
HALF = cone(60, 180)


def pull(p):
    r = p.r
    raid, aoe = p.raid, p.aoe
    p.zone(0.05, "room", "outrect", 0, 0, 20.0, 15.0, why="fell off the platform")
    p.mark(402 - T, "Cross Tail Switch")
    p.cast(408.1 - T, 38386, 5.0)
    for n in range(9): raid(409.1 - T + 0.95 * n, 38387 if n < 8 else 38388, 0, 80 if n < 8 else 220, "Cross Tail Switch")
    # Sabertail: rows of fire walking across the platform.
    for i in range(3):
        side = p.one([-1, 1]); z = (-10, 0, 10)[i]
        for n in range(7): aoe(414.0 - T + 1.4 * i + 0.7 * n, 38389 if n == 0 else 38390, circle(6), side * (19 - 6.5 * n), z, s=6.0 if n == 0 else 0, name="Sabertail", base=220)
    p.cast(426.0 - T, 38391, 5.0)
    p.icon(421 - T, HEALS, 316)
    for t in (427.6, 429.0, 430.6):
        for g in (G1, G2): p.stack(t - T, 38392, g[1], g, 10.0, name="Wicked Blaze", base=480)
    p.camp(427.4 - T, [(G1, (-12, 0)), (G2, (12, 0))], 430.8 - T)

    def special(t, centre=None):
        centre = p.coin() if centre is None else centre
        p.cast(t - T, 38416 if centre else 38418, 5.0, f=180.0)
        for x in ([0] if centre else [-12.5, 12.5]): aoe(t + 1 - T, 38417 if centre else 38419, rect(40, 20 if centre else 15), x, -20, 180, s=6.0, name="Wicked Special", base=350)
        return centre
    special(437.2)

    def mustard(t, t2):
        p.mark(t - 9 - T, "Mustard Bomb")
        p.cast(t - 1 - T, 38430, 8.0)
        held, others = SUP, DPS
        for s in TANKS: p.tether(t - 8 - T, s, BOSS, 283, 8.0)
        p.F.info(38431, "Mustard Bomb", 500, circle(6, Centre="target"))
        p.spread(t - T, 38431, TANKS, 6.0, name="Mustard Bomb", base=500)
        p.spread(t - T, 38432, HEALS + RANGED, 6.0, name="Kindling Cauldron", base=170, gives=[(VULN, 9.0)])
        p.go(t - T, {"T1": (-8, -11), "T2": (8, -11), "D3": (-16, -2), "D4": (16, -2), "H1": (-9, 10), "H2": (9, 10), "D1": (0, 1), "D2": (0, 2)})
        # The tanks hand it to the two without the vulnerability before it goes off.
        p.status(t + 0.3 - T, TANKS, 4007, 5.0)
        p.camp(t + 4.6 - T, [(("T1", "D1"), (-7, -4)), (("T2", "D2"), (7, -4))], t + 5.2 - T)
        p.unstatus(t + 5.0 - T, TANKS, 4007); p.status(t + 5.0 - T, TANKS, 4008, 10.0); p.status(t + 5.0 - T, MELEE, 4007, t2 - t - 5.0)
        p.spread(t2 - T, 38433, MELEE, 6.0, name="Mustard Bomb", base=190)
        p.go(t2 - T, {"D1": (-15, -8), "D2": (15, -8)}); p.camp(t2 - T, [(TANKS, (0, -9)), (HEALS + RANGED, (0, 5))])
    mustard(453.1, 462.6)

    def tides(t):
        """A blast at one side then the other: far from it, or up against it to be thrown across."""
        left, knock = p.coin(), p.coin()
        x = -10 if left else 10
        p.say_cast(t - 9.5 - T, {(True, False): 38402, (True, True): 38403, (False, False): 38404, (False, True): 38405}[(left, knock)], 7.0)
        p.cast(t - 1 - T, {(True, False): 38406, (True, True): 38407, (False, False): 38408, (False, True): 38409}[(left, knock)], 5.0)
        for n in range(2):
            w, sx = t + 4.0 * n - T, x if n == 0 else -x
            if knock:
                p.push(w, 38415, 25.0, sx, 0, s=1.0, name="Switch of Tides", base=150)
                away = -1 if sx > 0 else 1
                p.go(w, {s: (sx + away * 1.8, (i - 3.5) * 0.12) for i, s in enumerate(ALL)}, w + 0.25, exact=True)
            else:
                aoe(w, 38414, circle(18), sx, 0, s=1.0, name="Tail Thrust")
                p.camp(w, [(ALL, (-17.5 if sx > 0 else 17.5, 11))], w + 0.2)
    p.mark(468 - T, "Aetherial Conversion"); tides(479.8)
    raid(500.9 - T, 38447, 5.0, 360, "Azure Thunder")

    p.mark(503 - T, "Twilight Sabbath")
    p.say_cast(507.0 - T, 38435, 3.0)
    # Four of her at the sides; two swing at once, each at half the platform.
    pos = [(0, -14, 180), (18, 0, 270), (0, 14, 0), (-18, 0, 90)]
    order = p.one([[0, 1, 2, 3], [0, 3, 2, 1], [2, 1, 0, 3], [2, 3, 0, 1]])
    for i, (x, z, f) in enumerate(pos): p.enemy(509.0 - T, f"TS{i}", 0x43AB, "Wicked Replica", x, z, f, until=528.0 - T)
    p.cast(514.1 - T, 38448, 4.0)
    for n, t in enumerate((518.1, 526.2)):
        for i in order[2 * n:2 * n + 2]:
            x, z, f = pos[i]; right = p.coin()
            aoe(t - T, 38441 if right else 38442, HALF, 0, 0, (f + (90 if right else -90)) % 360, s=1.0, by=f"0.0:TS{i}", name="Sidewise Spark", base=330)
    for s in p.one([SUP, DPS]): p.drop(514.1 - T, f"WF{s}", s); aoe(518.1 - T, 38449, circle(10), s=4.0, name="Wicked Fire", mark=f"WF{s}", base=230)
    p.camp(514.0 - T, [(ALL, (0, 0))])
    special(526.2, p.coin())

    p.mark(533 - T, "Midnight Sabbath")
    p.say_cast(536.4 - T, 39609, 3.0)
    pairs_first = p.coin()
    p.say_cast(547.4 - T, 38443 if pairs_first else 38444, 7.0)
    birds = p.coin()
    for n, t in enumerate((547.5, 551.5)):
        off = 0 if n == 0 else 45
        bird = birds if n == 0 else not birds
        for i in range(4):
            a = off + 90 * i; x, z = at(a, 14.0)
            w = p.enemy(538.0 - T, f"MS{n}{i}", 0x43AB, "Wicked Replica", x, z, a + 180, until=t + 1.0 - T)
            if bird: aoe(t - T, 38439, donut(5, 15), 0, 0, a + 180, s=1.0, by=w, name="Thundering", base=280)
            else: aoe(t - T, 38436, rect(40, 10), 0, 0, a + 180, s=1.0, by=w, name="Wicked Cannon", base=280)
        together = pairs_first if n == 0 else not pairs_first
        spots = {}
        for i in range(4):
            a, b = RING[i], RING[i + 4]
            if bird:
                x, z = at(off + 90 * i, 12.5); q = at(off + 90 * i + 90, 2.9)
                spots[a], spots[b] = ((x, z), (x + 0.4, z)) if together else ((x + q[0], z + q[1]), (x - q[0], z - q[1]))
            else:
                c = off + 45 + 90 * i
                spots[a], spots[b] = (at(c, 12.0), at(c + 2, 12.0)) if together else (at(c - 17, 14.2), at(c + 17, 14.2))
        p.go(t - T, spots, exact=True)
        if together:
            for i in range(4): p.stack(t + 0.1 - T, 38446, RING[i], (RING[i], RING[i + 4]), 5.0, name="Wicked Flare")
        else: p.spread(t + 0.1 - T, 38445, ALL, 5.0, name="Wicked Spark")
    special(556.5)
    raid(563.6 - T, 38043, 5.0, 360, "Wicked Thunder")

    p.mark(576 - T, "Flame Slash")
    p.cast(583.9 - T, 38420, 6.0, f=180.0)
    aoe(584.9 - T, 38421, rect(40, 20), 0, -20, 180, s=7.0, name="Flame Slash", base=350)
    p.zone(585.8 - T, "split", "rect", 0, 0, 10.0, 16.0, d=44.6, why="fell through the middle")
    p.map(585.0 - T, 17, 0x00020001); p.map(630.3 - T, 17, 0x00400001)
    p.camp(584.8 - T, [(G1, (-15, 0)), (G2, (15, 0))])
    p.say_cast(589.0 - T, 38422, 2.0)
    zs = (-11.2, -3.7, 3.7, 11.2)
    for g, x in ((G1, -15), (G2, 15)):
        for s, z in zip(g, zs):
            k = f"SW{'A' if x < 0 else 'B'}{zs.index(z)}"
            p.enemy(589.5 - T, k, 0x43AF, "Serpent's Tongue", x, z, until=632.0 - T)
            p.tower(593.0 - T, 38423, x, z, 3.0, [s], s=3.0, base=170, name="Raining Swords"); p.go(593.0 - T, {s: (x, z)})
    p.cast(609.1 - T, 38425, 16.0)
    lines = []
    last = {-15: None, 15: None}
    for n in range(9):
        for x in (-15, 15):
            z = p.one([q for q in zs if q != last[x]]); last[x] = z
            t = 610.1 + 2.3 * n - T
            k = f"0.0:SW{'A' if x < 0 else 'B'}{zs.index(z)}"
            p.tether(596.0 + 0.7 * n - T, k, BOSS, 279, 1.5)
            aoe(t, 38426 if n == 0 else 38427, circle(7), x, z, name="Chain Lightning", base=280)
    tides(637.2)
    mustard(653.1, 662.8)
    raid(678.6 - T, 38447, 5.0, 360, "Azure Thunder")

    p.mark(681 - T, "Sunrise Sabbath")
    p.say_cast(684.7 - T, 38434, 3.0); p.say_cast(690.8 - T, 39610, 3.0)
    first, second = p.mix(p.mix(SUP)[:2] + p.mix(DPS)[:2]), None
    second = p.mix([s for s in ALL if s not in first])
    for four, d in ((first, 23.0), (second, 38.0)):
        p.status(685.0 - T, four[1::2], 4000, d); p.status(685.0 - T, four[::2], 4001, d)      # every other one, as the cannons are
    for n, (t, bait, soak) in enumerate(((704.0, first, second), (720.6, second, first))):
        for i in range(4):
            x, z = at(90 * i, 15.0); c = p.enemy(t - 11.0 - T, f"SC{n}{i}", 0x43AB, "Wicked Replica", x, z, 90 * i + 180, until=t + 1.0 - T)
            p.E(t - 10.5 - T, "status", who=c, id=2970, d=11.0, par=0x2F4 + i % 2)
            aid = (38438 if i % 2 else 38437) if n == 0 else (39258 if i % 2 else 39257)
            p.F.info(aid, "Electron Stream", 190, rect(40, 12), AimFirst=True)
            p.F.ranged[str(aid)] = dict(From="caster", Order=["near"], With=[], Shuffle=False)
            q = at(90 * i + 17, 14.0)
            p.go(t - T, {bait[i]: q}, exact=True)
            p.E(t - T + 0.02 * i, "act", a=c, id=aid, x=0, z=0, f=0.0, on=bait[i], hits=[bait[i]])
        for g, z in ((soak[:2], -4.0), (soak[2:], 4.0)):
            p.tower(t + 0.2 - T, 38440 if n == 0 else 39259, 0, z, 3.0, g, s=3.0, base=150, name="Soaring Soulpress"); p.camp(t - T, [(g, (0, z))], t + 0.5 - T)
        if n == 0: special(711.8)
    tides(727.9)

    p.mark(736 - T, "Sword Quiver")
    for t in (743.1, 760.0, 776.9):
        where = r.randrange(3)
        p.cast(t - T, 38393 + where, 5.0)
        for i in range(4): raid(t + (1.3, 2.3, 3.3, 4.5)[i] - T, 38396 + i, 0, 130, "Sword Quiver")
        z0 = (-7, 0, 7)[where]
        for a in (0, 118, 242): aoe(t + 8.7 - T, 38400, line(60, 12), 0, z0, a, s=1.0, name="Burst", base=300)
        marked, rest = p.role()
        p.F.info(38401, "Laceration", 170, cone(40, 10), AimFirst=True)
        # Between the blades, two to a gap: the sides, and whichever end has the room.
        end = 180 if where < 2 else 0
        w, o = (34, 27.5) if where == 1 else (40, 28)
        def gap(a, r): x, z = at(a, r); return (x, max(-14.5, min(14.5, z + z0)))
        deep = 14.0 if where == 1 else 19.0
        four = [gap(86, 17.5), gap(274, 17.5), gap(end + w, deep / math.cos(math.radians(w))), gap(end - w, deep / math.cos(math.radians(w)))]
        more = [gap(94, 17.5), gap(266, 17.5), gap(end + o, deep / math.cos(math.radians(o))), gap(end - o, deep / math.cos(math.radians(o)))]
        p.aimed(t + 8.9 - T, 38401, cone(40, 10), marked, 0, z0, name="Laceration", base=170)
        p.go(t + 8.8 - T, {**dict(zip(marked, four)), **dict(zip(rest, more))}, exact=True)
    p.mark(792 - T, "Wicked Thunder (enrage)")
    p.enrage(804.5 - T, 38450, 10.0)
