"""Kefka's phases of Dancing Mad, written out by hand as a fight script.

Nothing here is copied from a recorded pull: no positions of the boss, the party or anything
that follows them, and no recorded targets. The recordings were only read to learn which attacks
there are, what shape they are, roughly when they go off and what the game picks at random. Each
pull's randomness (spell combos, angles, who gets what) is rolled here, many times over, and each
run of the simulator plays one of those rolls.

usage: dmu_script.py <dmu.json.gz>   (replaces the Kefka stretch's pulls in place)
"""
import gzip, json, math, os, random, sys, tempfile
import p2_plan as P2
import dmu_p3_script as P3

SUP = ["T1", "T2", "H1", "H2"]
# Waymark colour partners (0 red A/1, 1 yellow B/2, 2 blue C/3, 3 purple D/4): one melee and one ranged,
# one support and one damage dealer each. UNVERIFIED: the static's actual pairs.
COLORS = {"T1": 0, "D3": 0, "T2": 1, "D4": 1, "H1": 2, "D1": 2, "H2": 3, "D2": 3}
DPS = ["D1", "D2", "D3", "D4"]
ALL = SUP + DPS
C = 100.0  # arena middle (x and z)

BOSS = "0.0:K"
def H(i): return f"0.0:H{i}"     # hidden casters
def S(i): return f"0.0:S{i}"     # statues (Graven images), hidden casters at fixed spots

# The statues around the arena and the floor marker: the arena's own scenery.
FIXTURES = [
    (2015166, 107.0, 43.0, 8.5, 12326803), (2015167, 95.0, 25.0, 27.0, 12326805), (2015166, 105.25, 34.0, 13.5, 12326804),
    (2015167, 95.0, 25.0, 12.5, 12326806), (2015165, 126.0, 41.5, 7.0, 12326800), (2015164, 102.5, 27.0, 22.5, 12326799),
    (2015165, 116.0, 43.0, 6.5, 12326802), (2015164, 92.0, 27.0, 15.0, 12326801), (2015163, 100.0, 56.0, 18.5, 12326797),
    (2015163, 100.0, 65.0, 0.0, 12326798), (2015156, 100.0, 100.0, 0.0, 12352657),
]
def FX(x, z):
    """The fixture (statue or floor marker) at a spot."""
    for oid, fx, fz, y, lay in FIXTURES:
        if fx == x and fz == z: return f"0.0:O{lay}"
    raise KeyError((x, z))
# Hidden statue casters, one at each statue: S1 north statue ... (index: spot)
# Four hidden casters at each statue that tethers players (one tether each).
POOLS = {(100.0, 56.0): 0, (102.5, 27.0): 1, (126.0, 41.5): 2, (95.0, 25.0): 3, (107.0, 43.0): 4, (100.0, 65.0): 5}
def P(spot, i): return f"0.0:Q{POOLS[spot]}{i}"
STATUE_AT = {1: (100.0, 56.0), 2: (100.0, 65.0), 3: (102.5, 27.0), 4: (126.0, 41.5), 5: (92.0, 27.0), 6: (95.0, 25.0), 7: (107.0, 43.0), 8: (105.25, 34.0), 9: (116.0, 43.0)}
# Where each statue attack comes from.
PULSE, CANNON, GRAVITAS, ROCK, INDULGENT, IDYLLIC, INDOLENT, MIDDLE = (100, 56), (100, 65), (102.5, 27), (126, 41.5), (95, 25), (107, 43), (105.25, 34), (100, 100)


class Pull:
    def __init__(self, rng):
        self.r = rng
        self.ev = []
        self.casts = []   # boss cast windows, to keep auto-attacks out of them

    def E(self, t, k, **f):
        e = {"t": round(t, 2), "k": k}
        e.update({a: b for a, b in f.items() if b is not None})
        self.ev.append(e)

    # ---- small helpers
    def boss_cast(self, t, aid, s, on=None, f=0.0):
        self.E(t, "cast", a=BOSS, id=aid, s=s, f=f, on=on)
        self.casts.append((t, t + s + 1.0))

    def boss_act(self, t, aid, on=None, hits=None, f=0.0):
        self.E(t, "act", a=BOSS, id=aid, x=C, z=C, f=f, on=on, hits=hits)

    def put(self, t, who, x, z, f=180.0):
        self.E(t, "put", a=who, x=x, z=z, f=f)

    def put_on(self, t, who, seat):
        self.E(t, "put", a=who, x=C, z=C, f=180.0, at=seat)

    def tether_from(self, t, spot, seats, d):
        for i, seat in enumerate(seats):
            self.E(t, "tether", a=P(spot, i), b=seat, id=45, d=d)

    def anim(self, t, key, a, b):
        self.E(t, "octl", a=key, c=413, p=[a, b, 0, 0])

    def one_each(self):
        return self.r.choice(SUP), self.r.choice(DPS)

    def group(self):
        return list(SUP) if self.r.random() < 0.5 else list(DPS)

    # ---- Mystery Magic: Kefka's spells, two at a time
    def ice(self, t, cast_s=4.7, big=False):
        """Blizzard III Blowout: two diagonal cones, or four cones of two kinds; angles rolled."""
        a = self.r.choice([45.0, 135.0])
        if self.r.random() < 0.5:
            icon, parts = 676, [(47768, a), (47768, a + 180.0)]
        else:
            icon, parts = 675, [(47771, a), (47771, a + 180.0), (47774, a + 90.0), (47774, a + 270.0)]
        return icon, parts

    def thunder(self):
        """Thrumming Thunder III: four lines of two kinds, or two lines, from the north-west or north-east edge."""
        f = self.r.choice([135.0, 225.0])
        base = [(96.46, 75.25), (89.39, 82.32), (82.32, 89.39), (75.25, 96.46)]
        def turn(p):  # 135 -> 225 turns the spots a quarter round the middle
            dx, dz = p[0] - C, p[1] - C
            return (C - dz, C + dx) if f == 225.0 else p
        if self.r.random() < 0.5:
            spots = [turn(p) for p in base]
            return 677, f, [(47777, spots[0]), (47776, spots[1]), (47777, spots[2]), (47776, spots[3])]
        spots = [turn(base[2]), turn(base[0])]
        return 678, f, [(47775, spots[0]), (47775, spots[1])]

    def mystery(self, t, kinds, first_helper):
        """Mystery Magic at t: kinds is e.g. ("ice", "fire"). Returns when the spells land."""
        lands = t + 5.0
        icons, helper = [], first_helper
        self.boss_cast(t, 47764, 4.7)
        for kind in kinds:
            if kind == "ice":
                icon, parts = self.ice(t)
                icons.append(icon)
                for aid, f in parts:
                    self.put(t - 0.1, H(helper), C, C, f)
                    self.E(t, "cast", a=H(helper), id=aid, s=4.7, f=f)
                    self.E(lands, "act", a=H(helper), id=aid, x=C, z=C, f=f)
                    helper += 1
            elif kind == "thunder":
                icon, f, parts = self.thunder()
                icons.append(icon)
                for aid, (x, z) in parts:
                    self.put(t - 0.1, H(helper), x, z, f)
                    self.E(t, "cast", a=H(helper), id=aid, s=4.7, f=f)
                    self.E(lands, "act", a=H(helper), id=aid, x=x, z=z, f=f)
                    helper += 1
            elif kind == "fire":
                # The players' markers (128: a stack on a healer and a damage dealer; 127: a spread on everyone)
                # and Kefka's fire (674 as marked, 673 the other way round), all rolled: stacks go off if the
                # markers are stacks and the fire is plain, or spreads and the fire is turned (every recorded pull).
                stack_marks = self.r.random() < 0.5
                turned = self.r.random() < 0.5
                icons.append(673 if turned else 674)
                if stack_marks:
                    s, d = self.r.choice(["H1", "H2"]), self.r.choice(DPS)
                    self.E(t - 0.1, "icon", who=s, id=128)
                    self.E(t - 0.1, "icon", who=d, id=128)
                else:
                    s, d = self.r.choice(["H1", "H2"]), self.r.choice(DPS)
                    for seat in ALL: self.E(t - 0.1, "icon", who=seat, id=127)
                if stack_marks != turned:
                    # Two stacks, a healer's and a damage dealer's, each shared by its half of the party.
                    for on, grp in ((s, SUP), (d, DPS)):
                        self.put_on(lands + 0.7, H(helper), on)
                        self.E(lands + 0.78, "act", a=H(helper), id=47779, x=C, z=C, f=180.0, on=on, hits=list(grp),
                               gives=[[g, 2941, 0.96, 0] for g in grp])
                        helper += 1
                else:
                    # Spreads on everyone, each leaving its own short vulnerability.
                    for on in ALL:
                        self.put_on(lands + 0.7, H(helper % 8 + 1), on)
                        self.E(lands + 0.78, "act", a=H(helper % 8 + 1), id=47778, x=C, z=C, f=180.0, on=on, hits=[on],
                               gives=[[on, 2941, 0.96, 0]])
                        helper += 1
        for icon in icons: self.E(t - 0.1, "icon", who=BOSS, id=icon)
        self.boss_act(lands, 47764, on=BOSS)
        return lands

    def spot(self, t, seat, x, z, until, hold=False, by=None):
        self.E(t, "spot", who=seat, x=round(C + x, 2), z=round(C + z, 2), d=round(until - t, 2), rel=1 if hold else None,
               s=round(by - t, 2) if by is not None else None)

    def arrow_box(self, mixed, double, ways):
        """The arrow box: a square 24 yalms across, five arrows a side, every arrow sending you on to the
        next round it clockwise (west side north, north side east, east side south, south side west).
        Arrows are 0 up (north), 1 down (south), 2 right (east), 3 left (west), as on the map.
        Same-arrow players stand mid-side on the side their arrow runs along, then step to their right
        facing in. Two-arrow players take the corner where their first arrow's side ends: that arrow on
        the spot before the corner, the other on the corner, in the order they drop."""
        side = {0: (-12, 0, (0, 6)), 2: (0, -12, (-6, 0)), 1: (12, 0, (0, -6)), 3: (0, 12, (6, 0))}
        corner = {0: ((-12, -6), (-12, -12)), 2: ((6, -12), (12, -12)), 1: ((12, 6), (12, 12)), 3: ((-6, 12), (-12, 12))}
        first_until, second_until = 161.6, 164.45
        for seat in double:
            d = ways[seat][0]
            x, z, (dx, dz) = side[d]
            self.spot(153.7, seat, x, z, first_until)
            self.spot(161.65, seat, x + dx, z + dz, second_until)
        cw = {0: 2, 2: 1, 1: 3, 3: 0}
        for seat in mixed:
            d7, d10 = ways[seat]
            a = d7 if cw[d7] == d10 else d10
            before, at = corner[a]
            where = {a: before, cw[a]: at}
            self.spot(153.7, seat, *where[d7], first_until)
            self.spot(161.65, seat, *where[d10], second_until)

    def autos(self, start, end):
        t = start
        while t < end:
            if not any(a - 0.5 <= t <= b for a, b in self.casts):
                self.boss_act(t, 49746, on="MT", hits=["MT"])
            t += 3.05

    # ---- the phase
    def kefka(self):
        r = self.r
        self.E(0.0, "weather", id=77, d=0.0)
        for oid, x, z, y, lay in FIXTURES:
            self.E(0.0, "obj", a=f"0.0:O{lay}", id=oid, x=x, z=z, y=y, lay=lay, ev=2147710418, tl=4, tgt=5, rot=32767)
        for i in range(1, 13): self.E(0.0, "spawn", a=H(i), x=C, z=C, f=180.0, tg=False, hid=True)
        for i, (x, z) in STATUE_AT.items(): self.E(0.0, "spawn", a=S(i), x=x, z=z, f=180.0, tg=False, hid=True)
        self.E(0.0, "spawn", a=S(10), x=C, z=C, f=180.0, tg=False, hid=True)
        for spot in POOLS:
            for i in range(4): self.E(0.0, "spawn", a=P(spot, i), x=spot[0], z=spot[1], f=180.0, tg=False, hid=True)
        self.anim(11.06, FX(100.0, 100.0), 1, 2)
        # Kefka starts ten yalms north facing the party, and walks into the middle as he is pulled.
        self.E(0.0, "spawn", a=BOSS, x=C, z=C - 10.0, f=180.0, tg=True, hid=False, boss=True)
        self.E(1.4, "walk", a=BOSS, x=C, z=C, f=0.0, s=6.0)

        # Revolting Ruin III: a cone on the main tank, then one on the off tank.
        self.boss_cast(11.1, 50179, 4.7, on="MT")
        self.E(11.1, "icon", who="MT", id=218)
        # A tank swap: the second goes on the other tank. Neither leaves a vulnerability (none in any recorded pull).
        self.E(16.2, "act", a=BOSS, id=50179, x=C, z=C, f=0.0, on="MT", hits=["MT"])
        self.boss_act(19.3, 50401, on="OT", hits=["OT"])  # whoever is second in aggro: provoke mid-cast and it is the first tank again

        # Graven Image: the statues wake. Pulse Wave throws one half of the party back from the north statue.
        self.boss_act(25.5, 50173)
        self.boss_cast(27.2, 48370, 2.7)
        self.boss_act(30.2, 48370, on=BOSS)
        pulsed = self.group()
        self.anim(30.9, FX(100.0, 56.0), 1, 2)
        self.anim(35.93, FX(100.0, 56.0), 16, 32)
        self.tether_from(30.9, (100.0, 56.0), pulsed, 5.03)
        for seat in pulsed:
            self.E(36.03, "act", a=S(1), id=47785, x=PULSE[0], z=PULSE[1], f=180.0, on=seat, hits=[seat])

        # Mystery Magic: ice and fire. Then Wave Cannon on two supports and two damage dealers, each leaving a tower.
        self.mystery(33.4, ("ice", "fire"), 1)
        self.boss_cast(42.5, 47782, 2.7)
        beamed = r.sample(SUP, 2) + r.sample(DPS, 2)
        self.anim(38.27, FX(100.0, 65.0), 64, 128)
        self.anim(43.26, FX(100.0, 65.0), 256, 512)
        # One caster per beam, so each turns to its own target.
        for bi, seat in enumerate(beamed):
            self.E(43.36, "act", a=P((100.0, 65.0), bi), id=47784, x=CANNON[0], z=CANNON[1], f=180.0, on=seat, hits=[seat], gives=[[seat, 2941, 3.95, 0]])
        for i in range(4):
            self.E(43.9, "move", a=H(5 + i), x=C, z=C, f=180.0)   # each tower goes where a beam landed (LeavesOn)
            self.E(43.99, "cast", a=H(5 + i), id=47786, s=2.7, f=180.0)
            self.E(46.94, "act", a=H(5 + i), id=47786, x=C, z=C, f=180.0)

        # Double-trouble Trap: a support and a damage dealer are marked; each half then stacks on one of its own,
        # the marked one staying out.
        self.boss_act(45.49, 47782, on=BOSS)
        marked = self.one_each()
        for m in marked: self.E(45.49, "status", who=m, id=5078, d=5.0, par=0)
        self.mystery(49.6, ("thunder", "ice"), 1)
        # Each trap goes off on the one marked for it as the mark runs out, on that player's half.
        for grp, m in ((SUP, marked[0]), (DPS, marked[1])):
            h = H(11 if grp is SUP else 12)
            self.put_on(50.5, h, m)
            self.E(50.61, "act", a=h, id=47783, x=C, z=C, f=180.0, on=m, hits=[g for g in grp if g != m], gives=[[g, 2941, 0.95, 0] for g in grp if g != m])
        later = self.one_each()
        for m in later: self.E(51.2, "status", who=m, id=5078, d=68.0, par=0)

        # Light of Judgment, then three Hyperdrives on the main tank.
        self.boss_cast(58.7, 50722, 4.7)
        self.E(60.65, "map", i=0, val=524292)
        self.anim(60.65, FX(100.0, 100.0), 16, 32)
        self.boss_act(63.67, 50722, hits=list(ALL))
        for t in (66.89, 68.96, 71.02): self.boss_act(t, 49739, on="MT", hits=["MT"])

        # Graven Image again: Gravitas puddles on one half and rocks on the other, twice, with the statues' cones
        # and another Revolting Ruin in between.
        self.boss_act(76.9, 50173)
        self.boss_cast(78.5, 48370, 2.7)
        self.boss_act(81.45, 48370, on=BOSS)
        first = self.group()
        second = [s for s in ALL if s not in first]
        self.tether_from(82.27, (102.5, 27.0), first, 6.4)
        # The rock statue's tethers run until its rocks land (10.35s), the Gravitas statue's until its drops.
        self.tether_from(82.27, (126.0, 41.5), second, 10.35)
        self.anim(82.27, FX(102.5, 27.0), 1, 2)
        self.anim(82.27, FX(126.0, 41.5), 1, 2)
        self.boss_cast(83.57, 47765, 4.7)
        icon, parts = self.ice(83.57)
        self.E(83.47, "icon", who=BOSS, id=icon)
        for j, (aid, f) in enumerate(parts):
            self.put(83.5, H(1 + j), C, C, f)
            self.E(83.57, "cast", a=H(1 + j), id=aid, s=4.7, f=f)
            self.E(88.55, "act", a=H(1 + j), id=aid, x=C, z=C, f=f)
        self.boss_act(88.55, 47765, on=BOSS)
        for seat in first:
            self.E(88.72, "act", a=S(3), id=47788, x=GRAVITAS[0], z=GRAVITAS[1], f=180.0, on=seat, hits=[seat])
            # The puddle goes where the drop landed, wherever its player goes after.
            self.E(88.72, "mark", a=f"0.0:P1{seat}", who=seat)
            self.E(89.45, "obj", a=f"0.0:P1{seat}", id=2015266, x=C, z=C, y=0.0, lay=0, ev=2147710418, tl=1, tgt=5, rot=32767, at=f"mark:0.0:P1{seat}")
        for seat in second:
            self.E(92.72, "act", a=S(4), id=47792, x=ROCK[0], z=ROCK[1], f=180.0, on=seat, hits=[seat])
        self.boss_cast(93.47, 50179, 4.7, on="MT")
        self.E(93.47, "icon", who="MT", id=218)
        self.E(98.56, "act", a=BOSS, id=50179, x=C, z=C, f=0.0, on="MT", hits=["MT"])
        self.tether_from(98.67, (102.5, 27.0), second, 8.38)
        self.tether_from(98.67, (126.0, 41.5), first, 12.44)
        self.boss_act(101.68, 50401, on="OT", hits=["OT"])  # second in aggro, as before
        # The two statues' cones, from the middle, in either order; each statue lights up before its own.
        wills = [(47793, 270.0, (92.0, 27.0)), (47794, 90.0, (116.0, 43.0))]
        r.shuffle(wills)
        self.anim(97.49, FX(*wills[0][2]), 64, 128)
        self.anim(102.42, FX(*wills[0][2]), 256, 512)
        self.E(102.53, "act", a=S(10), id=wills[0][0], x=C, z=C, f=wills[0][1])
        for seat in second:
            self.E(107.16, "act", a=S(3), id=47788, x=GRAVITAS[0], z=GRAVITAS[1], f=180.0, on=seat, hits=[seat])
            self.E(107.16, "mark", a=f"0.0:P2{seat}", who=seat)
            self.E(107.91, "obj", a=f"0.0:P2{seat}", id=2015266, x=C, z=C, y=0.0, lay=0, ev=2147710418, tl=1, tgt=5, rot=32767, at=f"mark:0.0:P2{seat}")
        for seat in first:
            self.E(111.22, "act", a=S(4), id=47792, x=ROCK[0], z=ROCK[1], f=180.0, on=seat, hits=[seat])
        self.anim(110.54, FX(*wills[1][2]), 64, 128)
        self.anim(115.09, FX(102.5, 27.0), 16, 32)
        self.anim(115.09, FX(126.0, 41.5), 16, 32)
        self.anim(115.65, FX(*wills[1][2]), 256, 512)
        self.E(115.76, "act", a=S(10), id=wills[1][0], x=C, z=C, f=wills[1][1])

        # Traps again on a support and a damage dealer.
        for grp, on, h in ((SUP, later[0], H(11)), (DPS, later[1], H(12))):
            self.put_on(119.1, h, on)
            self.E(119.25, "act", a=h, id=47783, x=C, z=C, f=180.0, on=on, hits=[g for g in grp if g != on], gives=[[g, 2941, 0.95, 0] for g in grp if g != on])
        held = self.one_each()
        for m in held: self.E(119.88, "status", who=m, id=5078, d=49.0, par=0)

        # Gravity III: every puddle still lying goes off where it lies.
        # The puddles light up before they go, as in the game.
        for seat in ALL:
            for n in ("P1", "P2"):
                self.E(119.15, "octl", a=f"0.0:{n}{seat}", c=413, p=[16, 32, 0, 0])
        self.E(122.2, "pop", id=2015266)

        # Light of Judgment and Hyperdrive again, now in the second weather.
        self.E(128.55, "map", i=0, val=2097168)
        self.anim(128.55, FX(100.0, 100.0), 64, 128)
        self.E(128.55, "weather", id=78, d=4.0)
        self.boss_cast(128.65, 50722, 4.7)
        self.boss_act(133.63, 50722, hits=list(ALL))
        for t in (136.77, 138.92, 141.02): self.boss_act(t, 49739, on="MT", hits=["MT"])

        # Tele-trouncing: everyone gets a direction; two blasts on everyone leave an arrow under each, pointing
        # that player's way. One half's timers run longer.
        self.boss_cast(147.95, 47801, 4.7)
        self.boss_act(152.88, 47801, on=BOSS)
        long_half = self.group()
        short_half = [s for s in ALL if s not in long_half]
        # Directions 0 north, 1 south, 2 east, 3 west (Tele-portent 4876+ and 5079+ in that order). The long half
        # has two: a 4876+ one and the 5079+ one a quarter turn clockwise from it, one of them 7s (the first
        # arrow) and the other 10s (the second). The short half has one, given again for the second arrow.
        # Arrows are 0 up, 1 down, 2 right, 3 left (Tele-portent 4876+ and 5079+ in that order), relative to
        # the way the player faces as it drops. One half holds the same arrow twice; the other holds two, the
        # second a quarter turn clockwise from the first; the 7s one drops first, the 10s one second.
        cw = {0: 2, 2: 1, 1: 3, 3: 0}
        ways = {}
        for half in (long_half, short_half):
            dirs = [0, 1, 2, 3]
            r.shuffle(dirs)
            for seat, a in zip(half, dirs):
                if half is short_half:
                    # The short half holds the same arrow twice at once, two icons with their own timers (7s
                    # and 10s); a recording sees the first, and the second once the first runs out.
                    self.E(153.62, "status", who=seat, id=4876 + a, d=7.0, par=0, n="Tele-portent")
                    self.E(153.62, "status", who=seat, id=4876 + a, d=10.0, par=0, n="Tele-portent", inst=1)
                    ways[seat] = (a, a)
                    continue
                pair = [(4876 + a, a), (5079 + cw[a], cw[a])]
                r.shuffle(pair)
                (s7, d7), (s10, d10) = pair
                self.E(153.62, "status", who=seat, id=s7, d=7.0, par=0, n="Tele-portent")
                self.E(153.62, "status", who=seat, id=s10, d=10.0, par=0, n="Tele-portent")
                ways[seat] = (d7, d10)
        rot = {0: 65535, 1: 32767, 2: 49151, 3: 16383}
        # Each arrow goes where its player stood as the debuff ran out (7s, then 10s, after 153.62), however
        # they move after.
        for wave, (t_lock, t_hit, t_arrow) in enumerate(((160.62, 160.79, 161.61), (163.62, 163.75, 164.5))):
            for i, seat in enumerate(ALL):
                key = f"0.0:A{wave}{seat}"
                self.E(t_lock, "mark", a=key, who=seat)
                self.E(t_hit - 0.15, "put", a=H(1 + i), x=C, z=C, f=180.0, at=f"mark:{key}")
                self.E(t_hit, "act", a=H(1 + i), id=47802, x=C, z=C, f=180.0, on=seat, hits=[seat])
                self.E(t_arrow, "obj", a=key, id=2015267, x=C, z=C, y=0.0, lay=0, ev=2147710418, tl=0, tgt=5, rot=rot[ways[seat][wave]], at=f"mark:{key}")
        self.arrow_box(long_half, short_half, ways)
        self.boss_cast(162.04, 48370, 2.7)
        self.boss_act(165.03, 48370, on=BOSS)
        confused = self.group()
        asleep = [s for s in ALL if s not in confused]
        self.tether_from(165.74, (95.0, 25.0), confused, 9.04)
        self.tether_from(165.74, (107.0, 43.0), asleep, 9.04)
        self.anim(165.74, FX(95.0, 25.0), 1, 2)
        self.anim(165.74, FX(107.0, 43.0), 1, 2)
        self.boss_cast(167.08, 50516, 2.7)
        # Third trap: supports north-west, damage dealers south-east, the marked one a little further out so
        # the rest are thrown across. Then colour partners at their colour's cardinal arrow: melee just
        # inside it, ranged just outside it, for the wills.
        for grp, holder, (ux, uz) in ((SUP, held[0], (-0.7071, -0.7071)), (DPS, held[1], (0.7071, 0.7071))):
            self.spot(164.6, holder, ux * 7.0, uz * 7.0, 168.9)
            mates = [g for g in grp if g != holder]
            for k, m in enumerate(mates):
                off = (k - 1) * 0.4
                self.spot(164.6, m, ux * 4.5 - uz * off, uz * 4.5 + ux * off, 168.9)
        card = {0: (0, -12), 1: (12, 0), 2: (0, 12), 3: (-12, 0)}
        for c in range(4):
            pair = sorted([s for s, cc in COLORS.items() if cc == c], key=lambda s: 0 if s in ("T1", "T2", "D1", "D2") else 1)
            x, z = card[c]
            ux, uz = (x / 12.0, z / 12.0)
            # Far enough apart (8 yalms, the arrow between them) that the confused one's swing can't reach
            # the other: it walks at its partner and runs over the arrow instead.
            self.spot(169.3, pair[0], x - ux * 2.2, z - uz * 2.2, 174.7)
            if len(pair) > 1:
                # Out through the gap beside the arrow, not over it.
                px, pz = -uz * 3.0, ux * 3.0
                self.spot(169.3, pair[1], x - ux * 2.0 + px, z - uz * 2.0 + pz, 170.9)
                self.spot(170.9, pair[1], x + ux * 4.0 + px, z + uz * 4.0 + pz, 172.4)
                self.spot(172.4, pair[1], x + ux * 4.0, z + uz * 4.0, 174.7)
        for grp, on, h in ((SUP, held[0], H(11)), (DPS, held[1], H(12))):
            self.put_on(168.8, h, on)
            self.E(168.96, "act", a=h, id=47783, x=C, z=C, f=180.0, on=on, hits=[g for g in grp if g != on], gives=[[g, 2941, 0.95, 0] for g in grp if g != on])
        self.boss_act(170.07, 50516, on=BOSS)

        # The statues' wills: one half confused, the other asleep.
        self.anim(174.78, FX(95.0, 25.0), 16, 32)
        self.anim(174.78, FX(107.0, 43.0), 16, 32)
        # The gaze: Indolent Will (north-east statue, look away) or Ave Maria (north-west, the one with the question
        # mark, look at it), about as often in the recorded pulls. Each has its own fixture lighting up for it.
        toward = r.random() < 0.5
        gaze, eye = ("0.0:O12326806", (95.0, 25.0)) if toward else ("0.0:O12326804", (105.25, 34.0))
        self.anim(177.99, gaze, 64, 128)
        self.anim(187.76, gaze, 256, 512)
        self.E(187.0, "look", x=eye[0], z=eye[1], v=not toward, d=1.2)
        for seat in confused:
            self.E(174.78, "act", a=S(6), id=47797, x=INDULGENT[0], z=INDULGENT[1], f=180.0, on=seat, hits=[seat], gives=[[seat, 1283, 6.0, 0]])
        for seat in asleep:
            self.E(174.78, "act", a=S(7), id=47798, x=IDYLLIC[0], z=IDYLLIC[1], f=180.0, on=seat, hits=[seat], gives=[[seat, 4894, 6.0, 0], [seat, 2941, 0.95, 0]])
        self.boss_act(179.08, 50517, on=BOSS)
        self.boss_act(181.14, 50173)

        # Mystery Magic: thunder and fire, with the gaze as they land.
        lands = self.mystery(182.83, ("thunder", "fire"), 1)
        on = r.choice(DPS)
        self.E(187.86, "act", a=S(6) if toward else S(8), id=47795 if toward else 47796, x=eye[0], z=eye[1], f=180.0, on=on, hits=list(ALL))

        # Light of Judgment brings the next form.
        self.E(199.03, "tg", a=BOSS, v=False)
        self.boss_cast(199.14, 47803, 4.7)
        # The actor effects the game plays on Kefka (as recorded).
        self.E(143.09, "ctl", a=BOSS, c=407, p=[3210, 0, 0, 0])
        self.E(170.93, "ctl", a=BOSS, c=63, p=[4, 0, 0, 0])
        self.E(179.88, "ctl", a=BOSS, c=63, p=[0, 0, 0, 0])
        self.E(190.86, "ctl", a=BOSS, c=407, p=[3210, 0, 0, 0])
        self.E(199.05, "ctl", a=BOSS, c=407, p=[7737, 0, 0, 0])
        self.autos(3.0, 199.0)
        self.ev.sort(key=lambda e: e["t"])


def actors():
    a = {BOSS: {"Base": 19504, "Name": "Kefka", "Hidden": False, "First": 0.0, "HpMillions": 56.33}}
    for i in range(1, 13): a[H(i)] = {"Base": 9020, "Name": "Kefka", "Hidden": True, "First": 0.0, "Radius": 0.0}
    for i in range(1, 11):
        a[S(i)] = {"Base": 19505, "Name": "Graven image", "Hidden": True, "First": 0.0, "Radius": 0.0}
    for spot in POOLS:
        for i in range(4): a[P(spot, i)] = {"Base": 19505, "Name": "Graven image", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


# ---------------- Kefka, second form
B2 = "1.0:K"
def H2(i): return f"1.0:H{i}"
def CL(i): return f"1.0:C{i}"
# Tower spots by the arena's own floor lights: 1 north, then clockwise every 45 degrees, 8 yalms out.
def spot(i):
    a = math.radians((i - 1) * 45.0)
    return (round(C + 8.0 * math.sin(a), 2), round(C - 8.0 * math.cos(a), 2))
TRINE_SPOTS = [(85.57, 105.0, 4), (97.11, 115.0, 5), (111.55, 110.0, 4), (102.89, 85.0, 4), (114.43, 95.0, 5), (88.45, 90.0, 5), (100.0, 100.0, None)]
TRINE_LAYOUT = {(85.57, 105.0): 12326893, (88.45, 90.0): 12326901, (97.11, 115.0): 12326880, (100.0, 100.0): 12326881,
                (102.89, 85.0): 12326886, (111.55, 110.0): 12326897, (114.43, 95.0): 12326883}


class Pull2(Pull):
    def boss_cast(self, t, aid, s, on=None, f=0.0):
        self.E(t, "cast", a=B2, id=aid, s=s, f=f, on=on)
        self.casts.append((t, t + s + 1.0))

    def boss_act(self, t, aid, on=None, hits=None, f=0.0):
        self.E(t, "act", a=B2, id=aid, x=C, z=C, f=f, on=on, hits=hits)

    def autos(self, start, end):
        t = start
        while t < end:
            if not any(a - 0.5 <= t <= b for a, b in self.casts):
                self.boss_act(t, 49746, on="MT", hits=["MT"])
            t += 3.05

    def plan_towers(self, holders, pairs, towers, ends, shape_status):
        r = self.r
        rng = random.Random(r.random())
        stacks = [s for s in ALL if holders[s] == "stack"]
        # The stacks soak with their mirror partners (T1-H2, T2-H1, D1-D4, D2-D3), as in the recorded pulls:
        # each four holds a tank, a healer and two damage dealers.
        mirror = {"T1": "H2", "H2": "T1", "T2": "H1", "H1": "T2", "D1": "D4", "D4": "D1", "D2": "D3", "D3": "D2"}
        group_a = set(stacks + [mirror[s] for s in stacks])
        group_b = set(ALL) - group_a
        held = dict(holders)
        jumped = None
        free_from = 36.6
        fe_times = sorted(ends)
        for n, t in enumerate(towers, start=1):
            tl, tr = P2.left_right(P2.tower_at(pairs[n - 1][0]), P2.tower_at(pairs[n - 1][1]))
            soakers = sorted(group_a if n in (1, 2, 3, 8) else group_b, key=ALL.index)
            tower_from = free_from
            best = None
            for attempt in range(6):
                if n % 2 == 1:
                    cleaves = None
                    if n in (3, 5, 7) and jumped is not None:
                        fe = fe_times[(n - 3) // 2]
                        future = ends[fe]
                        ct = fe + 12.7
                        bait, centroid = P2.bait((tl, tr), future)
                        cleaves = P2.cleaves_from(list(jumped) + [(0.0, 0.0)], list(bait.values()), future)
                    pos, bad, _, _ = P2.odd_set(held, soakers, tl, tr, rng, cleaves=cleaves)
                    jumps_now = None
                else:
                    pos, bad, jumps = P2.even_set(held, soakers, tl, tr, rng)
                    jumps_now = [pos[j] for j in jumps]
                if best is None or bad < best[1]:
                    best = (pos, bad, jumps_now)
                if bad <= 1e-9:
                    break
            pos, bad, jumps_now = best
            if n in (3, 5, 7) and jumped is not None:
                fe = fe_times[(n - 3) // 2]
                ct = fe + 12.7
                bait, _ = P2.bait((tl, tr), ends[fe])
                for seat in ALL:
                    self.spot(free_from, seat, bait[seat][0], bait[seat][1], ct + 0.4, hold=True, by=ct - 0.3)
                tower_from = ct + 0.4
            for seat in ALL:
                # Held a while past the soak, so nobody walks off while the shapes are still going off.
                self.spot(tower_from, seat, pos[seat][0], pos[seat][1], t + 3.0, hold=True, by=t - 0.5)
            self.worst = max(getattr(self, "worst", 0.0), bad)
            jumped = jumps_now if jumps_now is not None else jumped
            # The soakers' shapes go off; each gets a new one.
            handout = ["ball", "ball", "cone", "cone"] if n % 2 == 1 else ["stack", "stack", "cone", "ball"]
            r.shuffle(handout)
            for seat, kind in zip(soakers, handout):
                held[seat] = kind
                # A new shape half a second after the soak, for the first six sets (none after the seventh).
                if n < 7:
                    self.E(t + 0.9, "status", who=seat, id=shape_status[kind], d=0.0, par=0)
            free_from = t + 2.2
        # The last ending comes after the last set: the party baits it the same way, from where the last towers were.
        if len(fe_times) > 3:
            fe = fe_times[3]
            ct = fe + 12.7
            tl, tr = P2.left_right(P2.tower_at(pairs[-1][0]), P2.tower_at(pairs[-1][1]))
            bait, _ = P2.bait((tl, tr), ends[fe])
            for seat in ALL:
                self.spot(free_from, seat, bait[seat][0], bait[seat][1], ct + 0.4, hold=True, by=ct - 0.3)

    def second(self):
        r = self.r
        self.E(0.0, "weather", id=78, d=0.0)
        for oid, x, z, y, lay in FIXTURES:
            self.E(0.0, "obj", a=f"1.0:O{lay}", id=oid, x=x, z=z, y=y, lay=lay, ev=2147710418, tl=4, tgt=5, rot=32767)
        for i in range(1, 13): self.E(0.0, "spawn", a=H2(i), x=C, z=C, f=180.0, tg=False, hid=True)
        self.E(1.5, "map", i=0, val=16777280)
        self.E(1.47, "octl", a="1.0:O12352657", c=413, p=[4, 512, 0, 0])
        self.E(1.5, "weather", id=79, d=2.0)
        self.E(4.5, "map", i=0, val=8388672)
        self.E(5.0, "spawn", a=B2, x=C, z=C, f=0.0, tg=False, hid=False, boss=True)
        self.E(8.45, "tg", a=B2, v=True)

        # Ultimate Embrace on the main tank.
        # Ultimate Embrace: a buster on the main tank that both tanks share.
        self.boss_cast(15.8, 49740, 4.7, on="MT")
        self.E(15.8, "icon", who="MT", id=259)
        self.boss_act(20.8, 49740, on="MT", hits=["MT", "OT"])

        # Forsaken: the party lines up p1-8 west to east during the cast; then everyone takes four stacks of
        # Spell's Trouble and a shape (a stack and three of one shape for the supports, a stack and three of
        # the other for the damage dealers).
        for i, seat in enumerate(ALL):
            self.spot(29.0, seat, -10.5 + 3.0 * i, 0.0, 36.6, hold=True, by=35.0)
        self.E(28.9, "map", i=17, val=524292)
        self.boss_cast(28.9, 47804, 6.7)
        self.boss_act(36.0, 47804, hits=list(ALL))
        self.E(36.0, "map", i=17, val=131073)
        self.E(36.9, "weather", id=89, d=2.0)
        self.E(37.6, "map", i=18, val=262145)
        shape_status = {"stack": 5084, "ball": 5085, "cone": 5086}
        sup_kind = r.choice(["ball", "cone"])
        holders = {}
        for group, kind in ((SUP, sup_kind), (DPS, "cone" if sup_kind == "ball" else "ball")):
            order = list(group)
            r.shuffle(order)
            for i, seat in enumerate(order):
                holders[seat] = "stack" if i == 0 else kind
        for seat in ALL:
            # The game sends 30s with it every time but never counts it down: it stays until its stacks are soaked off.
            self.E(37.6, "status", who=seat, id=5083, d=0.0, par=4, n="Spell's Trouble")
            self.E(37.6, "status", who=seat, id=shape_status[holders[seat]], d=0.0, par=0)

        # The Path of Light: eight sets of two towers a quarter turn apart, the pair stepping round by one spot each set.
        start, step = r.randint(1, 8), r.choice([1, -1])
        # When each set goes off (the recordings' middle).
        towers = [48.76, 58.85, 69.81, 79.84, 90.84, 100.88, 111.91, 121.98]
        pairs = []
        for n, t in enumerate(towers):
            a = (start - 1 + n * step) % 8 + 1
            b = (a + 1) % 8 + 1
            pairs.append((a, b))
            for j, i in enumerate((a, b)):
                self.E(t - 10.15, "map", i=i, val=131073)
                self.E(t - 7.1, "map", i=i, val=524292)
                x, z = spot(i)
                h = H2(1 + j + 2 * (n % 2))
                self.put(t - 0.3, h, x, z)
                self.E(t, "act", a=h, id=47806, x=x, z=z, f=180.0)

        # Future's End or Past's End: four jumps (Kefka's and three copies') on the four nearest Kefka, then the
        # copies' half-rooms: Future's End turns them to the party, Past's End away from it.
        for i in range(1, 4): self.E(58.1, "spawn", a=CL(i), x=C, z=C, f=180.0, tg=False, hid=False)
        ends = {}
        for t in (51.72, 72.9, 93.95, 114.92):
            future = r.random() < 0.5
            ends[t] = future
            cast_id, kefka_jump, copy_jump, ending = (47826, 47830, 47832, 47836) if future else (47827, 47831, 47833, 47837)
            self.boss_cast(t, cast_id, 6.1)
            self.boss_act(t + 6.35, cast_id, on=B2)
            marked = r.sample(ALL, 4)
            self.E(t + 6.75, "act", a=B2, id=kefka_jump, x=C, z=C, f=0.0, on=marked[0], hits=[marked[0]], gives=[[marked[0], 2941, 1.96, 0]])
            for i, seat in enumerate(marked[1:]):
                self.E(t + 6.8 + 0.05 * i, "act", a=CL(1 + i), id=copy_jump, x=C, z=C, f=180.0, on=seat, hits=[seat], gives=[[seat, 2941, 1.96, 0]])
            ct = t + 12.7
            for i in range(3):
                self.E(ct + 0.1 * i, "cast", a=CL(1 + i), id=ending, s=4.7, f=0.0)
                self.E(ct + 5.0 + 0.1 * i, "act", a=CL(1 + i), id=ending, x=C, z=C, f=0.0)
            self.boss_cast(ct, ending, 4.7)
            self.E(ct + 5.0, "act", a=B2, id=ending, x=C, z=C, f=0.0)

        # Where everyone stands for each set, worked out to resolve cleanly (see p2_plan).
        self.plan_towers(holders, pairs, towers, ends, shape_status)
        for i in range(1, 4): self.E(136.6, "gone", a=CL(i))

        self.boss_cast(137.2, 47805, 4.7)
        self.boss_act(142.1, 47805, hits=list(ALL))
        self.E(142.9, "weather", id=79, d=0.0)
        self.E(143.9, "map", i=19, val=524292)

        # Trine: seven triangles fall in three waves (three, one, three); each marker's three blasts land in its triangle.
        self.boss_cast(150.4, 47839, 2.7)
        self.boss_act(153.4, 47839, on=B2)
        order = list(TRINE_SPOTS)
        r.shuffle(order)
        waves = [order[:3], order[3:4], order[4:]]
        h = 1
        for w, (shown, lands) in enumerate(zip((154.24, 156.25, 158.24), (166.3, 168.3, 170.3))):
            for x, z, kind in waves[w]:
                kind = kind or r.choice([4, 5])
                key = f"1.0:T{w}{x}"
                self.E(shown, "obj", a=key, id=2015150 + kind, x=x, z=z, y=0.0, lay=TRINE_LAYOUT[(x, z)], ev=2147710418, tl=2, tgt=5, rot=32767)
                self.E(shown + 1.2, "octl", a=key, c=413, p=[16, 32, 0, 0])
                self.E(shown + 2.7, "octl", a=key, c=413, p=[64, 128, 0, 0])
                self.E(lands - 0.1, "octl", a=key, c=413, p=[4, 8, 0, 0])
                pts = [(x - 2.887, z - 5.0), (x - 2.887, z + 5.0), (x + 5.774, z)] if kind == 4 else [(x + 2.887, z - 5.0), (x + 2.887, z + 5.0), (x - 5.774, z)]
                for px, pz in pts:
                    helper = H2(1 + (h - 1) % 12)
                    self.put(lands - 0.4, helper, round(px, 2), round(pz, 2))
                    self.E(lands, "act", a=helper, id=47840, x=round(px, 2), z=round(pz, 2), f=180.0)
                    h += 1
                self.E(lands + 1.0, "unobj", a=f"1.0:T{w}{x}")
        # Wings of Destruction: half the room from one side, then the nearest and farthest take the wings.
        west = r.random() < 0.5
        wx, wz, wid, wf = (82.78, 141.25, 47821, 356.0) if west else (120.01, 139.97, 47822, 0.0)
        # Kefka casts it (as in every recording); the half it covers is set by where the act says it goes from.
        self.E(156.5, "cast", a=B2, id=wid, s=3.7, f=wf)
        self.E(160.5, "act", a=B2, id=wid, x=wx, z=wz, f=wf)
        self.boss_cast(166.7, 50311, 3.7)
        self.boss_act(170.7, 50311, on=B2)
        self.put(170.6, H2(11), C, C)
        for seat in ("MT", "OT"):
            self.E(170.8, "act", a=H2(11), id=47823, x=C, z=C, f=180.0, on=seat, hits=[seat], gives=[[seat, 2941, 0.95, 0]])

        self.boss_cast(172.8, 49740, 4.7, on="MT")
        self.E(172.8, "icon", who="MT", id=259)
        self.boss_act(177.8, 49740, on="MT", hits=["MT", "OT"])
        # The actor effects the game plays (as recorded): Kefka's entrance, the copies leaving after each
        # ending, Kefka's wing pose for each Wings of Destruction.
        self.E(5.2, "ctl", a=B2, c=407, p=[4565, 0, 0, 0])
        for t in (51.72, 72.9, 93.95, 114.92):
            for i in range(3): self.E(t + 21.0 + 0.2 * i, "ctl", a=CL(1 + i), c=407, p=[7737, 0, 0, 0])
        self.E(156.5, "ctl", a=B2, c=62, p=[0, 2 if west else 1, 0, 0])
        self.E(163.55, "ctl", a=B2, c=62, p=[0, 0, 0, 0])
        self.E(166.7, "ctl", a=B2, c=62, p=[0, 3, 0, 0])
        self.E(172.6, "ctl", a=B2, c=62, p=[0, 0, 0, 0])
        self.autos(9.0, 180.0)
        self.ev.sort(key=lambda e: e["t"])


def actors2():
    a = {B2: {"Base": 19506, "Name": "Kefka", "Hidden": False, "First": 0.0, "HpMillions": 44.109}}
    for i in range(1, 4): a[CL(i)] = {"Base": 19513, "Name": "Kefka", "Hidden": False, "First": 58.1, "Radius": 0.0}
    for i in range(1, 13): a[H2(i)] = {"Base": 9020, "Name": "Kefka", "Hidden": True, "First": 0.0, "Radius": 0.0}
    return a


# What the fight's phases and their parts are called in the window's list, by each phase's own clock.
PARTS = [("Kefka", 0.0), ("Kefka, second form", 201.0), ("Forsaken", 229.0), ("Trine", 351.0), ("Chaos and Exdeath", 381.5), ("The crystals", 445.0), ("Limit Cut", 507.0), ("Earthquake", 549.0),
         ("Black holes", 579.0), ("Black holes 2", 609.5), ("Black holes 3", 644.0), ("Black holes 4", 677.5), ("Blizzards and stomps", 694.0)]


SHARED = {47764, 47765, 47768, 47771, 47774, 47775, 47776, 47777, 49746, 50173, 50516, 50517}      # the first phase's own


def ending(d, path):
    """The last two phases, written the way the other fights are (savage/dmu_end.py): built there, and put after these."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savage"); sys.path.insert(0, here)
    import build
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(t + "/Replays"); os.makedirs(t + "/Fights"); was, build.root = build.root, t; build.build("dmu_end", 40, None); build.root = was
        end, about = json.load(gzip.open(t + "/Replays/dmu_end.json.gz")), json.load(open(t + "/Fights/dmu_end.json"))
    n = len(d["Segments"]); begins = sum(s["Variants"][0]["Length"] for s in d["Segments"])
    for i, s in reversed(list(enumerate(end["Segments"]))):      # the last first: 1.0 becomes 4.0 before 0.0 becomes 3.0
        for v in s["Variants"]: v["Loose"] = 0.0
        d["Segments"].insert(n, dict(json.loads(json.dumps(s).replace(f'"{i}.0:', f'"{i + n}.0:').replace(f"mark:{i}.0:", f"mark:{i + n}.0:")), Start=0.0))
    for k in ("Actions", "Soaks", "Ranged", "Knockbacks"):
        for a, x in end[k].items():
            if k != "Actions" or int(a) not in SHARED: d[k][a] = x
    d["End"] = begins + end["End"]
    fight = path.replace("Replays", "Fights").replace(".json.gz", ".json"); f = json.load(open(fight)); f["Name"] = "Dancing Mad (Ultimate)"
    f["Jumps"] = [dict(Name=a, At=t) for a, t in PARTS] + [dict(j, At=round(j["At"] + begins, 1)) for j in about["Jumps"]]; f["Mechanics"][0]["MechanicDelay"] = d["End"] + 30.0
    json.dump(f, open(fight, "w"), indent=1)


def main():
    path = sys.argv[1]
    d = json.load(gzip.open(path))
    d["Segments"] = d["Segments"][:3]
    seg = d["Segments"][0]
    variants = []
    for n in range(40):
        p = Pull(random.Random(1000 + n))
        p.kefka()
        variants.append({"Source": f"written/kefka-1/{n}", "Boss": BOSS, "End": 201.0, "Length": 201.0, "BossLost": 0.0,
                         "Killed": False, "Whole": True, "Actors": actors(), "Events": p.ev})
    seg["Variants"] = variants
    second = []
    for n in range(40):
        # A pull whose tower sets can't all be stood cleanly is rolled again.
        for k in range(12):
            p = Pull2(random.Random(5000 + n + 1000 * k))
            p.second()
            if getattr(p, "worst", 0.0) <= 1e-6:
                break
        second.append({"Source": f"written/kefka-2/{n}", "Boss": B2, "End": 180.5, "Length": 180.5, "BossLost": 0.0,
                       "Killed": True, "Whole": True, "Actors": actors2(), "Events": p.ev})
    d["Segments"][1]["Variants"] = second
    third = P3.write(d, FIXTURES)
    d["Written"] = True
    # Double-trouble Trap goes off around its marked player without hitting them: only the three beside them.
    d["Actions"]["47783"]["Spares"] = True
    # Ultimate Embrace is shared by the two tanks (both hit in every recorded pull).
    d["Actions"]["49740"]["Share"] = "tanks"
    # Wings of Destruction's two busters on the nearest and the farthest: the tanks take them (every recorded pull).
    d["Actions"]["47823"]["TankBait"] = True
    # Revolting Ruin III's second cleave goes on the tank the first one was cast at, even once the other has provoked.
    for k in ("47830", "47831", "47832", "47833"):
        if k in d.get("Ranged", {}): d["Ranged"][k]["Shuffle"] = True
    # The first cone goes on the tank it was cast at, the second on whoever is second in aggro then. So the other tank
    # provokes during the cast (all seven recorded): one tank takes both, the other has the boss after.
    d["Actions"]["50401"].pop("SameTargetAs", None)
    d["Actions"]["50179"]["Voke"] = True
    # Each shape leaves a 1.96s vulnerability on those it hit (every recorded pull).
    d["Markers"]["LeavesStatus"] = 2941
    d["Markers"]["LeavesSeconds"] = 1.96
    # The gaze at the end kills whoever looks the wrong way and does nothing to the rest (the health it was seen to
    # take was Flagrant Fire's, 0.8s later).
    for k, way in (("47795", "toward"), ("47796", "away")):
        a = d["Actions"][k]
        a.pop("NeverKills", None)
        a["Percent"] = a["TankPercent"] = 0.0
        a["Gaze"] = way
    # The statues' wills (Indulgent, Idyllic) hurt and hand out their status, but never kill outright.
    for k in ("47797", "47798"):
        if k in d["Actions"]: d["Actions"][k]["NeverKills"] = True
    # What each hit does before anyone's defence, mitigation or barrier, worked back from a recorded clear (each
    # target's damage and barrier lost, over their job's defence and whatever they were under: eight jobs agree to
    # within the game's own 5% roll). A shared hit's is the whole of it.
    BASE = {50722: 398, 47778: 235, 47779: 245, 47783: 560, 47784: 396, 47786: 325, 47788: 528, 47791: 72, 47792: 27, 47797: 267, 47798: 267,
            47804: 743, 47805: 569, 47808: 250, 47809: 250, 47810: 250, 47823: 1261, 47830: 215, 47831: 215, 47832: 215, 47833: 215,
            47843: 54, 47844: 162, 47850: 2256, 47851: 283, 47858: 214, 47859: 314, 47860: 313, 47861: 315, 47864: 430, 47866: 107, 47884: 1000,
            49739: 1230, 49740: 4240, 49744: 190, 49746: 190, 50179: 1960, 50401: 1960}
    for k, thousands in BASE.items():
        if str(k) in d["Actions"]: d["Actions"][str(k)]["Base"] = thousands * 1000.0
    # An arrow takes whoever is on it for a fifth of a second, not someone thrown across it mid-flight.
    d["Teleporters"]["2015267"]["Grace"] = 0.2
    ending(d, path)
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as z: z.write(json.dumps(d, separators=(",", ":")).encode())
    print(f"Kefka phases 1 and 2, Chaos and Exdeath: {len(variants)} + {len(second)} + {third} written pulls")


if __name__ == "__main__":
    main()
