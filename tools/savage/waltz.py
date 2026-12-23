"""The Last Waltz. An original fight, not one of the game's: the Oracle of Darkness, danced by what each has been given.

Everything is read off the debuffs and their timers; nobody has a set job. Supports and damage dealers mirror each other.
Only the game's own actions, marks and debuffs are used, none of them the way a duty does."""
from lib import *

FIRE, WATER, POWDER, FANG, WARD, LIGHT_DOWN, DARK_DOWN = 2455, 2461, 2451, 3264, 1668, 4164, 3323
BUGS = [dict(Status=POWDER, Action=40274, Seconds=6.5, Radius=6.0, Passes=True, Ward=WARD, WardSeconds=21.0, Cures=[FANG]),
        dict(Status=FANG, Dies="holder", Why="Wyrmfang ran out: no powder blast took it off")]
FIGHT = Fight("waltz", "The Last Waltz (Ultimate, original)", 1238, 17831, "Oracle of Darkness", 188.0, auto=40264, auto_base=140, hp=52.0, start=(0, 0),
              floors={40: 1, 41: 1}, wears=(0x100041F53, [0x0, 0x10001]), bugs=BUGS)
GLASS = "Sorrow's Hourglass"


def pulsar(p, t, base=330): p.raid(t, 40282, 5.0, base, "Shockwave Pulsar")


def waltz(p, t, beats, name):
    """Each beat one support and one damage dealer burn (Fire) and one of each has to be stood with (Water). The hourglass at
    the edge is north: after each beat it slides a quarter round, and everyone's places with it; its arrows say which way.
    Fire: the support's at north, the other's across. Water: the supports on the left of north, the damage dealers right."""
    p.mark(t - 4, name); p.say_cast(t, 40269, 4.0); north = 45 * p.r.randrange(8); n = len(beats)
    glass = p.enemy(t, f"NG{int(t)}", 17837, GLASS, *at(north, 18.5), north + 180, until=beats[-1] + 1.0, radius=1.0)
    plan = {}
    for k, group in (("S", SUP), ("D", DPS)):
        while True:
            burn, wet = p.mix(group)[:n], p.mix(group)[:n]
            if all(a != b for a, b in zip(burn, wet)): break
        plan[k] = (burn, wet)
        for i, b in enumerate(beats): p.status(t + 0.4, burn[i], FIRE, b - t - 0.4); p.status(t + 0.4, wet[i], WATER, b - t - 0.4)
    # In the longer one it may turn about after the third beat.
    turns = [p.one([1, -1])] * (n - 1)
    if n == 4: turns[2] = p.one([1, -1])
    # The arrows of the duty's own hourglasses, for as long as it stands there; then it goes, round the edge.
    for i, w in enumerate(turns):
        since = beats[i - 1] + 2.0 if i else t + 0.6
        p.status(since, glass, 2970, beats[i] - since, par=0x15C if w > 0 else 0x10D)
        here = north + 90 * sum(turns[:i])
        for k in range(1, 7): q = here + 15 * w * k; p.move(beats[i] + 0.2 + 0.25 * k, glass, *at(q, 18.5), f=(q + 180) % 360, speed=20.0)
    way = north
    for i, b in enumerate(beats):
        if i: way += 90 * turns[i - 1]
        (sf, sw), (df, dw) = (plan["S"][0][i], plan["S"][1][i]), (plan["D"][0][i], plan["D"][1][i])
        left, right = [s for s in SUP if s != sf], [s for s in DPS if s != df]
        p.spread(b, 40276, [sf, df], 8.0, base=170, name="Dark Fire III")
        p.stack(b, 40271, sw, left, 6.0, name="Dark Water III"); p.stack(b, 40271, dw, right, 6.0, name="Dark Water III")
        p.go(b - 0.15, {sf: at(way, 16.0), df: at(way + 180, 16.0)}, b + 0.15, exact=True)
        p.camp(b - 0.15, [(left, at(way - 90, 8.5)), (right, at(way + 90, 8.5))], b + 0.15, exact=True)


def dance(p, t):
    """On whoever is farthest from her, then on whoever is nearest: a tank each time, the other tank out of it."""
    p.mark(t - 5, "Somber Dance"); p.say_cast(t, 40283, 5.0)
    p.baited(t + 0.6, 40284, circle(8, Centre="target"), ["far"], base=620, name="Somber Dance", stands=["T1"])
    p.baited(t + 3.6, 40285, circle(8, Centre="target"), ["near"], base=620, name="Somber Dance", stands=["T2"])
    p.go(t + 0.4, {"T1": at(0, 18.0)}, t + 3.9); p.go(t + 0.2, {"T2": at(0, 3.0)}, t + 3.9, exact=True)
    p.go(t + 0.2, {s: at(180 + 22 * (i - 2.5), 10.5) for i, s in enumerate(HEALS + DPS)}, t + 3.9)


def rondo(p, t, rounds):
    """Four towers a round, two light and two dark. Whoever's Resistance Down is about to run out takes one of the other
    colour (its own kills); the four who wait each draw a beam from an hourglass. A tower leaves its own colour's
    debuff, which runs out with the round after next. Of two for one colour the support takes the first clockwise from north."""
    p.mark(t - 4, "Rondo"); p.say_cast(t, 40301, 4.0); (a, b, c, d), (e, f, g, h) = p.mix(SUP), p.mix(DPS)
    first, second = {a: "L", b: "D", e: "L", f: "D"}, {c: "L", d: "D", g: "L", h: "D"}
    down = {"L": LIGHT_DOWN, "D": DARK_DOWN}; other = {"L": "D", "D": "L"}; has = {**first, **second}
    for who, r in ((first, rounds[0]), (second, rounds[1])):
        for s, k in who.items(): p.status(t + 0.4, s, down[k], r + 0.9 - t - 0.4)
    glass, slot = {}, lambda q: 26 + q // 45 % 8
    for q in INTER:
        x, z = at(q, 9.5); glass[q] = p.enemy(t + 0.3, f"RG{q}", 17832, "Delight's Hourglass", x, z, (q + 180) % 360, until=rounds[-1] + 2.0, radius=1.0); p.map(t + 0.4, slot(q), 0x00020001)
    for i, r in enumerate(rounds):
        go_, wait = (first, second) if i % 2 == 0 else (second, first); hues = p.mix("LLDD")
        for k in "LD":
            spots = [q for q, x in zip(CARD, hues) if x == k]; mine = sorted((s for s in go_ if has[s] != k), key=lambda s: s in DPS)
            for q, s in zip(spots, mine):
                x, z = at(q, 14.0); gives = [(down[k], rounds[i + 2] + 0.9 - r - 0.7)] if i + 2 < len(rounds) else None
                tw = p.tower(r, 33258 if k == "L" else 36134, x, z, 5.0 if k == "L" else 4.0, [s], s=5.0, base=135, name="Light Tower" if k == "L" else "Dark Tower", fail=260, gives=gives, exact=True)
                tw["bane"] = down[k]
                # The game's own tower on top of the colour, so it reads as one to stand in.
                w = p.helper(r - 5.0, r, x, z); p.E(r - 5.0, "cast", a=w, id=21480, s=4.7, f=0.0)
                p.go(r - 0.2, {s: (x, z)}, r + 0.2, exact=True)
        for s in go_: has[s] = other[has[s]]
        # Beams: the supports on the west glasses, the damage dealers on the east, party order from the north.
        who = dict(zip((315, 225), sorted((s for s in wait if s in SUP), key=ALL.index))) | dict(zip((45, 135), sorted((s for s in wait if s in DPS), key=ALL.index)))
        for q, s in who.items():
            x, z = at(q, 9.5); p.map(r - 4.0, slot(q), 0x00800040); p.map(r - 1.9, slot(q), 0x02000100); p.cast(r + 0.1, 40291, 3.9, by=glass[q])
            p.baited(r + 0.1, 40235, rect(60, 5), ["near"], x, z, base=150, name="Sinbound Meltdown", stands=[s]); p.go(r - 0.1, {s: at(q, 12.0)}, r + 0.3, exact=True)
    for q in INTER: p.map(rounds[-1] + 1.6, slot(q), 0x00080004)


def powder(p, t, beats):
    """One support and one damage dealer carry Powder; it goes off at each beat and passes to whoever it catches. The
    others have Wyrmfang, which kills as it runs out, and only a blast takes it off: the shortest first. Whoever has had it
    stays out of the rest. Two quarters of the room go up at every beat, the other two at the next."""
    p.mark(t - 4, "Pass the Powder"); p.say_cast(t, 40296, 4.0); safe = p.one([45, 135])
    chains = [p.mix(SUP), p.mix(DPS)]
    for line_ in chains:
        p.status(t + 0.4, line_[0], POWDER, beats[0] - t - 0.4)
        for i, s in enumerate(line_[1:]): p.status(t + 0.4, s, FANG, beats[i] + 2.0 - t - 0.4)
    p.F.info(40274, "Powder Blast", 120, circle(6, Centre="caster"))
    for i, b in enumerate(beats):
        out = safe + 90 * (i + 1)
        for q in (out, out + 180): p.aoe(b, 23958, cone(60, 90), 0, 0, q % 360, s=4.5, name="Time Bomb", base=330)
        for side, line_ in enumerate(chains):
            # Supports in the northern safe quarter, damage dealers in the southern one.
            quarter = next(q % 360 for q in (out + 90, out + 270) if (math.cos(math.radians(q)) > 0) == (side == 0))
            near = line_[i:i + 2]; rest = [s for s in line_ if s not in near]
            if i == 3: near, rest = [line_[3]], line_[:3]
            p.go(b - 0.2, {s: at(quarter + 5 * (2 * j - 1) * (len(near) > 1), 17.0) for j, s in enumerate(near)}, b + 0.35, exact=True)
            p.go(b - 0.2, {s: at(quarter + 14 * (j - (len(rest) - 1) / 2), 7.5) for j, s in enumerate(rest)}, b + 0.35, exact=True)


def pull(p):
    p.E(0.02, "weather", id=105, d=0.0)
    pulsar(p, 11.0); waltz(p, 17.5, (27.0, 33.5, 40.0), "First Waltz"); dance(p, 48.0); pulsar(p, 58.0)
    rondo(p, 65.0, (75.0, 81.5, 88.0, 94.5)); pulsar(p, 102.0)
    powder(p, 108.5, (117.0, 123.5, 130.0, 136.5)); dance(p, 144.0)
    waltz(p, 152.5, (161.0, 166.5, 172.0, 177.5), "Encore")
    p.mark(178.5, "Curtain (enrage)"); p.enrage(187.0, 40305, 8.5, "Memory's End (enrage)")
