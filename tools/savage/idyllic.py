"""Idyllic Dream, the whole of it, from the second half of M12S (AAC Heavyweight M4, Savage), on its own.

Everything comes round again, and as whoever ended up with it: a tether goes off on its holder, and each player's own
clone repeats what its player did (lock, settle, `when` in ReplayScript). Played the way most parties do: of the player
clones, north round to south-east take stacks and south round to north-west take defamations, in the order round the clock.
Times, places, shapes and map effects are the duty's (cactbot, BossMod, Splatoon). m12s2 plays this same stretch."""
from lib import *

WURM, SHADOW, TEAR = 0x4B04, 0x4B0A, 0x4B0B
DOOM, LIGHTDOWN, FAR, NEAR, BLOODED = 3364, 4164, 4766, 4767, 4768
TOWER = dict(wind=0x1EBF25, dark=0x1EBF26, earth=0x1EBF27, fire=0x1EBF28)
STILL = dict(Status=BLOODED, Percent=70.0, Why="moved while Hot-blooded")
LAYOUTS = ({(-1, -1): "earth", (1, -1): "wind", (-1, 1): "dark", (1, 1): "fire"}, {(-1, -1): "wind", (1, -1): "earth", (-1, 1): "fire", (1, 1): "dark"})
ISLES = 33      # the map effect that turns the room into two platforms
# Part 2's room, as the duty recording has it the moment part 2 begins: sky 105 and these five floor effects. The state each rests in.
ROOM = {0: 0x4000, 1: 1, 31: 1, 32: 1, ISLES: 1}
SKY, RED, BLUE = 105, 106, 107


def enter(p, t=0.02):
    p.sky(t, SKY, 0.0); [p.map(t, i, v) for i, v in ((0, 0x20004000), (1, 0x00020001), (ISLES, 0x00020001), (31, 0x00010001), (32, 0x00020001))]
LENGTH = 217.0
FIGHT = Fight("idyllic", "Idyllic Dream (M12S)", 1327, 0x4B02, "Lindwurm II", LENGTH, auto=46367, hp=130.0, start=(0, 0), floors=ROOM, still=STILL, cleanse=[DOOM])


def dream(p, O):
    T = lambda s: O + s; F = p.F; r = p.r
    F.still, F.cleanse = STILL, [DOOM]; F.grab = [368, 369]; F.floors.update(ROOM)
    def go(t, where, until=None, exact=True): p.go(T(t), where, T(until or t + 0.3), exact=exact)
    def bunch(seats, x, z, k=0.7): return {s: (x + k * a, z + k * b) for s, (a, b) in zip(seats, ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (1, -1)))}
    def linked(key, write, when=None):
        """What this writes goes with whoever has `key` in the end."""
        n = len(p.ev); out = write()
        for e in p.ev[n:]:
            if e["k"] != "spawn" and (when or e.get("on") or e.get("who") or e.get("at") or e["k"] == "act"): e["link"] = key
            if when and e["k"] == "act":
                e["when"] = when[0]
                if not when[1]: e["k"] = "off"
        return out
    vision = lambda t: p.say_cast(T(t), 48098, 4.0)
    def isles(t, on, first=False):
        """Two platforms where the room was, and back."""
        if first: p.map(T(t - 9.1), ISLES, 0x00200010)
        p.map(T(t), ISLES, (0x00800040 if first else 0x02000040) if on else 0x01000001)
        p.map(T(t), 32, 0x00080004 if on else 0x00020001)
        if on: p.zone(T(t + 0.4), "isles", "islands", 0, 0, 10.0, 14.0, f=270, d=on - t - 0.4, count=2, why="fell between the platforms")
    p.mark(T(0), "Idyllic Dream")
    # Every Twisted Vision turns the room over, red and blue by turns; five seconds before each the middle shows it coming.
    for n, t in enumerate((10.0, 31.2, 49.8, 75.5, 104.2, 134.9, 170.8, 186.1, 193.5)):
        red = n % 2 == 0
        if n: p.map(T(t - 5.3), 1, 0x02000400 if red else 0x00200040)
        p.map(T(t), 1, 0x00080010 if not n else 0x08000010 if red else 0x00800100); p.sky(T(t), RED if red else BLUE)
    p.raid(T(8.8), 46345, 5.0, 360, "Idyllic Dream")

    # ---- a clone for everyone: four at once on the cardinals or between them, then the other four
    p.say_cast(T(15.0), 46305, 3.0); cards = p.coin()
    clock = sorted(ALL, key=CLOCK.get); own = {s: i for i, s in enumerate(clock)}
    first = [i for i in range(8) if (i % 2 == 0) == cards]; second = [i for i in range(8) if i not in first]
    where = [at(45 * i, 14.0) for i in range(8)]
    go(19.9, {s: at(CLOCK[s], 9.5) for s in ALL}, 23.6)
    for i, s in enumerate(clock):
        born = 16.3 if i in first else 18.3; blank = p.enemy(T(born), f"SH{i}", SHADOW, "Understudy", *where[i], 45 * i + 180, until=T(23.5), radius=0.5)
        p.E(T(20.4), "bind", a=blank, on=s, link=f"U{i}", id=373, d=3.0)
        p.enemy(T(23.4), f"UA{i}", SHADOW, "Understudy", *where[i], 45 * i + 180, until=T(31.4), radius=0.5, copies=f"U{i}")
    p.show(T(23.4), 46306, by=p.helper(T(23.2), T(23.5), 0, 0))
    vision(30.1)

    # ---- three of its own, north to south: one cleaves north and south, one east and west, one all round it. Not yet, though.
    p.mark(T(33), "Replication 3"); p.say_cast(T(36.2), 46296, 3.0)
    upright = p.one([-1, 1])      # which end the one that cleaves north and south is at: that end's sides are safe
    trio = {"V": (0, 7.5 * upright, 46352, 46356, (0, 180)), "H": (0, -7.5 * upright, 46351, 46355, (90, 270)), "K": (0, 0, 46353, 46357, None)}
    def cleaves(t, k, x, z): 
        for f in trio[k][4]: p.aoe(T(t), 46358, cone(60, 90), x, z, f, name="Power Gusher", base=280)
    def ring(t, x, z): p.aoe(T(t), 48789, circle(10), x, z, name="Snaking Kick", base=280)
    def foretell(t0, spots, who):
        """The cast bars and their markers, cut off as the room turns over."""
        for k, (x, z) in spots.items():
            p.E(T(t0), "cast", a=who[k], id=trio[k][2] if k != "K" or t0 < 100 else 48303, s=5.0, f=0.0, tell=True)
            for f in trio[k][4] or (): h = p.helper(T(t0), T(t0 + 5.0), x, z, f); p.E(T(t0), "cast", a=h, id=46354, s=5.0, f=float(f))
    three = {k: p.enemy(T(39.4), f"RT{k}", WURM, "Lindschrat", x, z, 180, until=T(49.7)) for k, (x, z, *_) in trio.items()}
    foretell(44.6, {k: v[:2] for k, v in trio.items()}, three); vision(48.6)

    # ---- eight of its own, by twos round the clock, stacks and defamations in turn; everyone fetches theirs
    p.mark(T(51), "Replication 4"); p.say_cast(T(54.7), 46296, 3.0)
    lead = p.one(["slam", "burst"]); kind = lambda i: lead if i % 2 == 0 else "burst" if lead == "slam" else "slam"
    # The clone each clone spot goes for: the stack of the first, second, third, fourth quarter, then the defamations.
    fetch = {}
    for n in range(8):
        want = "slam" if n < 4 else "burst"; fetch[n] = next(i for i in (2 * (n % 4), 2 * (n % 4) + 1) if kind(i) == want)
    holder = {fetch[own[s]]: s for s in ALL}; begins = p.mix(ALL)
    for i in range(8):
        c = p.enemy(T(57.9 + (i % 4)), f"DC{i}", WURM, "Lindschrat", *where[i], 45 * i + 180, until=T(75.4))
        p.tether(T(66.1), c, begins[i], 369 if kind(i) == "slam" else 368, 8.4)
        p.E(T(74.1), "lock", a=c, on=holder[i], link=f"R{i}", n=kind(i), id=373, d=1.2)
        p.go(T(70.0), {holder[i]: at(45 * i, 10.2)}, T(74.3), exact="take:" + c)
    go(62.0, {s: at(CLOCK[s], 6.0) for s in ALL}, 66.2, exact=False)
    p.E(T(74.15), "settle")
    does = {i: "slam" if i < 4 else "burst" for i in range(8)}      # what each player clone's player has taken

    # ---- the three again, and this time it lands
    vision(74.3)
    back = {k: p.enemy(T(75.6), f"RB{k}", WURM, "Lindschrat", x, z, 180, until=T(80.6)) for k, (x, z, *_) in trio.items()}
    for k, (x, z, _, move, _) in trio.items(): p.show(T(78.7 if k == "K" else 78.8), move, by=back[k])
    ring(78.7, 0, 0); cleaves(78.9, "V", *trio["V"][:2]); cleaves(78.9, "H", *trio["H"][:2])
    go(78.4, {**bunch(G1, -10.5, 9.0 * upright), **bunch(G2, 10.5, 9.0 * upright)}, 79.1)

    # ---- two platforms, four towers each, and half the party struck out of the white ones
    p.mark(T(80.5), "Lindwurm's Meteor"); p.raid(T(82.8), 46322, 5.0, 340, "Lindwurm's Meteor"); p.say_cast(T(88.9), 46323, 3.0); isles(86.8, 104.2, True)
    layout = r.choice(LAYOUTS); hit, spared = p.role()
    side = {s: -1 if s in G1 else 1 for s in ALL}; inner = ["T1", "T2", "D1", "D2"]
    towers = [(sx, ox, oz, what, 14 * sx + 4.243 * ox, 4.243 * oz) for sx in (-1, 1) for (ox, oz), what in layout.items()]
    def objects(t0, t1, tag):
        for i, (_, _, _, what, x, z) in enumerate(towers):
            a = f"0.0:EL{tag}{i}"; p.E(T(t0), "obj", a=a, id=TOWER[what], x=p.X(x), z=p.Z(z)); p.E(T(t0 + 0.3), "state", a=a, val=0x00010002); p.E(T(t1), "unobj", a=a)
    objects(88.9, 104.2, "A")
    # On the way to their own towers already: tanks and melee inside, the rest outside.
    ready = {}
    for sx, g in ((-1, G1), (1, G2)):
        for s in g: ready[s] = (14 * sx + 4.243 * (-sx if s in inner else sx), 4.243 * (-1 if s in SUP else 1) * -sx)
    go(86.0, ready, 96.6); p.say_cast(T(95.0), 46377, 3.0)
    p.spread(T(96.2), 47577, hit, 6.0, name="Arcadian Arcanum", base=170, gives=[(LIGHTDOWN, 46.0)])

    # ---- the eight clones' turns, by twos: on whoever has their tethers
    p.mark(T(101), "Stacks and defamations"); vision(103.0); isles(104.2, False)
    east = [clock[i] for i in (0, 1, 4, 5)]; west = [clock[i] for i in (2, 3, 6, 7)]
    for n in range(4):
        t = 109.6 + 5.0 * n; two = [n, n + 4]; what = kind(n)
        crowd = {**bunch(east, 5.8, -6.4, 0.6), **bunch(west, -5.8, -6.4, 0.6)}
        for i in two:
            c = p.enemy(T(t - 3.6), f"DD{i}", WURM, "Lindschrat", *where[i], 45 * i + 180, until=T(t + 2.2)); s = holder[i]; g = east if s in east else west
            if what == "slam": linked(f"R{i}", lambda: p.stack(T(t), 46361, s, g, 5.0, name="Heavy Slam", base=560, by=c, lands=True))
            else:
                p.show(T(t), 46359, by=c); linked(f"R{i}", lambda: p.spread(T(t + 1.2), 46360, [s], 20.0, name="Mana Burst", base=190))
        if what == "slam": go(t - 0.35, crowd, t + 0.25)
        else: go(t + 0.9, {**crowd, **{holder[i]: ((11.7 if holder[i] in east else -11.7), 14.7) for i in two}}, t + 1.45)

    # ---- the platforms again, and the towers go off
    p.mark(T(131), "Towers"); vision(133.6); isles(134.9, 170.8); objects(134.9, 138.3, "B")
    F.info(46324, "Cosmic Kiss", 150, circle(3, Centre="caster")); F.soaks["46324"] = dict(Assigned=True, Count=1, Max=1, Unsoaked=300.0)
    F.info(46326, "Lindwurm's Dark II", 200, rect(50, 10), AimFirst=True); F.info(46330, "Lindwurm's Thunder II", 170, cone(60, 30), AimFirst=True); F.ranged["46330"] = dict(From="caster", Order=["near"], With=[], Shuffle=False)
    F.info(46328, "Lindwurm's Glare", 110, SINGLE); F.info(46327, "Lindwurm's Stone III", 230, circle(4))
    now, late, job = {}, {}, {}
    for i, (sx, ox, oz, what, x, z) in enumerate(towers):
        white = what in ("wind", "dark"); g = G1 if sx < 0 else G2
        s = next(q for q in g if (q in inner) == (ox == -sx) and (q in spared) == white); job[s] = (what, sx, x, z, i); key = f"W{i}"
        h = p.helper(T(137.5), T(138.0), x, z)
        p.E(T(138.0), "act", one=True, a=h, id=46324, x=p.X(x), z=p.Z(z), f=0.0, hits=[s], take=key, bane=LIGHTDOWN if white else None, push=23.5 if what == "wind" else None)
        def after():
            if what == "fire": p.status(T(138.6), s, BLOODED, 5.0)
            if what == "dark":
                k = p.helper(T(138.3), T(138.7), x, z); p.E(T(138.7), "act", one=True, a=k, id=46326, x=0, z=0, f=0.0, on=s, hits=[s])
                p.status(T(138.7), s, DOOM, 8.0); p.E(T(146.6), "expire", who=s, id=DOOM, text="Doom was not cleansed")
            if white: p.status(T(138.7), s, NEAR if what == "dark" else FAR, 10.0)
        linked(key, after)
        if what == "earth": p.aoe(T(143.7), 46327, circle(4), x, z, s=5.0, name="Lindwurm's Stone III", base=230)
        # Off centre: the wind throws them away from its middle, over to the other platform; the line goes off the edge.
        now[s] = (x - 1.5 * sx, z) if what == "wind" else ((x, z + 1.5 * oz) if ox == -sx else (x + 1.5 * sx, z)) if what == "dark" else (x, z)
        if what == "wind": side[s] = -sx
    edge = {s: (max(-18.9, min(18.9, x)), z) for s, (x, z) in now.items()}      # inside the wall until the room is gone
    go(134.2, edge, 136.0); go(137.4, now, 138.2); go(138.25, {s: now[s] for s in ALL if job[s][0] == "fire"}, 143.8)
    # Near and far: the dark ones by the boss with a melee right beside them, the wind ones north, the ranged south.
    final = {s: (lambda q: (q[0] * side[s], q[1]))({"dark": (8.56, -2.65), "wind": (8.67, -7.6)}.get(job[s][0]) or ((10.5, -2.6) if s in inner else (8.6, 7.4))) for s in ALL}
    go(140.4, {s: (14.0 * side[s], 0.0) for s in ALL if job[s][0] == "earth"}, 143.9); go(148.0, final, 148.9)
    bait = {(side[s], s in inner): s for s in ALL if job[s][0] in ("earth", "fire")}
    for s in ALL:
        what, sx, x, z, i = job[s]
        if what not in ("dark", "wind"): continue
        on = bait[(side[s], True)] if what == "dark" else bait[(-side[s], False)]
        def bolt():
            h = p.helper(T(148.3), T(148.7), 0, 0, on=s); p.E(T(148.7), "act", one=True, a=h, id=46330, x=0, z=0, f=0.0, on=on, who=s, hits=[on], pick="near" if what == "dark" else "far")
            p.E(T(148.7), "act", a=p.helper(T(148.3), T(148.7), 0, 0, on=s), id=46328, x=0, z=0, f=0.0, on=s, hits=[s])
        linked(f"W{i}", bolt)

    # ---- the three once more: one goes into a tear, the other two out to a platform each
    p.mark(T(152), "Temporal Curtain"); p.say_cast(T(157.1), 46364, 3.0)
    stowed, left = p.mix("VH"); there = p.one([-1, 1])      # the platform the cleaves are on: the kick takes the whole of the other
    last = {k: p.enemy(T(154.5), f"RC{k}", WURM, "Lindschrat", x, z, 180, until=T(161.4 if k == stowed else 171.0)) for k, (x, z, *_) in trio.items()}
    p.enemy(T(157.6), "TEAR", TEAR, "Temporal Tear", *trio[stowed][:2], 180, until=T(162.0), radius=1.0); p.show(T(160.2), 46365, by=last[stowed])
    go(154.0, {s: (side[s] * 13.0, -3.0 + 2.0 * (i % 4)) for i, s in enumerate(ALL)}, 169.0, exact=False)
    for k, sx in ((left, there), ("K", -there)): p.show(T(163.3), 46297, by=last[k]); p.move(T(163.35), last[k], 14 * sx, 0, 180, speed=45)
    foretell(165.6, {left: (14 * there, 0), "K": (-14 * there, 0)}, last)

    # ---- the players' own clones, the first four of them: what their players did
    def again(t, four, tag):
        stand = {}
        for i in four:
            p.enemy(T(t - 6.4), f"U{tag}{i}", SHADOW, "Understudy", *where[i], 45 * i + 180, until=T(t + 2.0), radius=0.5, copies=f"U{i}")
            c = p.enemy(T(t - 3.0), f"UW{tag}{i}", WURM, "Lindschrat", *at(45 * i, 17.8), 45 * i + 180, until=T(t + 2.2))
            for did in ("slam", "burst"):
                want = does[i] == did; w = (f"U{i}:{did}", want); x, z = where[i]
                linked(f"_{tag}{i}", lambda: p.show(T(t), 46319 if did == "slam" else 46318, by=c), w)
                if did == "burst": linked(f"_{tag}{i}", lambda: p.aoe(T(t), 48099, circle(20), x, z, name="Mana Burst", base=250), w)
                else:
                    h = p.helper(T(t - 0.3), T(t + 0.2), x, z); g = (G2 if stand else G1) if want else []
                    F.info(48733, "Heavy Slam", 560, circle(5, Centre="caster"), Split=True); F.soaks["48733"] = dict(Assigned=True, Count=2, Max=0, Unsoaked=300.0)
                    linked(f"_{tag}{i}", lambda: p.E(T(t + 0.2), "act", a=h, id=48733, x=p.X(x), z=p.Z(z), f=0.0, hits=list(g)), w)
                    if want: stand[i] = g
        # Inside the circle, on the side away from both defamations.
        for i, g in stand.items():
            x, z = where[i]; bad = [where[j] for j in four if does[j] == "burst"]
            q = max(((x + a, z + b) for a in (-3, -2, -1, 0, 1, 2, 3) for b in (-3, -2, -1, 0, 1, 2, 3) if math.hypot(a, b) <= 3.2 and math.hypot(x + a, z + b) < 17.0), key=lambda q: min(math.dist(q, w) for w in bad))
            go(t - 0.4, bunch(g, *q, 0.5), t + 0.4)
    p.mark(T(167), "Reenactment 1"); vision(169.6); isles(170.8, False); p.say_cast(T(175.7), 46316, 3.0); again(179.0, first, "A")

    # ---- the two on the platforms: over to the one that is not kicked
    p.mark(T(181), "Safe platform"); vision(184.8); isles(186.1, 193.5)
    pair = {left: p.enemy(T(186.4), "RDC", WURM, "Lindschrat", 14 * there, 0, 180, until=T(191.0)), "K": p.enemy(T(186.4), "RDK", WURM, "Lindschrat", -14 * there, 0, 180, until=T(191.0))}
    p.show(T(189.2), 46357, by=pair["K"]); ring(189.2, -14 * there, 0); p.show(T(189.3), trio[left][3], by=pair[left]); cleaves(189.4, left, 14 * there, 0)
    spots = ((14 * there, -6.6), (14 * there, 6.6)) if left == "H" else ((7.6 * there, -1.2), (7.6 * there, 1.2))
    go(185.6, {**bunch(G1, *spots[0], 0.6), **bunch(G2, *spots[1], 0.6)}, 189.7)

    # ---- the other four, and what went into the tear comes out in the north
    p.mark(T(191.5), "Reenactment 2"); vision(192.3); isles(193.5, False); again(199.8, second, "B")
    p.enemy(T(195.0), "TEAR2", TEAR, "Temporal Tear", 0, -7.5, 180, until=T(200.5), radius=1.0)
    out = p.enemy(T(198.2), "ROUT", WURM, "Lindschrat", 0, -7.5, 180, until=T(207.0)); p.show(T(198.6), 46366, by=out)
    p.cast(T(204.6), 46362 if stowed == "H" else 46363, 3.0, by=out); cleaves(204.8, stowed, 0, -7.5)
    spots = ((-1.5, 1.5), (1.5, 1.5)) if stowed == "H" else ((-9.5, -7.5), (9.5, -7.5))
    go(204.4, {**bunch(G1, *spots[0], 0.5), **bunch(G2, *spots[1], 0.5)}, 205.1)
    p.raid(T(210.7), 46345, 5.0, 360, "Idyllic Dream")


def pull(p): enter(p); dream(p, 0.0)
