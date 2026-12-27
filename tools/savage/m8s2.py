"""AAC Cruiserweight M4 (Savage), second half: Howling Blade on the five platforms."""
from lib import *

T = 642.0
PLAT = [180, 252, 324, 36, 108]
HOME = {"T1": at(180, 13.5), "T2": at(182, 13.8), "D1": at(168, 14.5), "D2": at(192, 14.5), "H1": at(170, 19), "H2": at(190, 19), "D3": at(176, 21), "D4": at(184, 21)}
FIGHT = Fight("m8s2", "M8S Part 2 - Howling Blade", 1263, 0x472E, "Howling Blade", 396.0, y=-150.0, radius=27.0, auto=42227, start=(0, 0), begin=20.0, homes=HOME, floors={0x16 + i: 1 for i in range(5)})


def on(i, dr=0.0, dx=0.0):
    """A spot on platform i: dr further out, dx to its right looking in."""
    x, z = at(PLAT[i % 5], 17.5 + dr); u, v = at(PLAT[i % 5] + 90, dx)
    return (x + u, z + v)


def pull(p):
    r = p.r
    p.zone(0.05, "gaps", "islands", 0, 0, 8.0, 17.5, f=180, count=5, why="fell between the platforms")

    def quake(t, where=(0, 1)):
        """The light parties on a platform each."""
        p.say_cast(t, 42074, 5.0)
        for g, i in zip((G1, G2), where): p.stack(t + 0.1, 42075, g[1], g, 8.0, name="Quake III", icon=93); p.camp(t, [(g, on(i))])

    def ray(t, gone=None):
        """Five are aimed at, one to a platform; the other three stand beside them."""
        five = p.mix(ALL)[:5]; rest = [s for s in ALL if s not in five]
        p.say_cast(t, 42076, 6.0); p.icon(t - 6, five, 14)
        order = sorted(five, key=RING.index); d = 0
        p.aimed(t + 0.1, 42077, rect(40, 17), order, name="Ultraviolent Ray", base=190)
        p.go(t, {s: on(i, 0, -2.5) for i, s in enumerate(order)}, exact=True)
        p.go(t, {s: on(i, 0, 5.2) for i, s in enumerate(rest)}, exact=True)

    def bite(t):
        p.say_cast(t, 42189, 7.0)
        p.spread(t + 0.1, 42190, TANKS, 8.0, name="Twinbite", base=1000)
        p.go(t, {"T1": on(4), "T2": on(1)}); p.camp(t, [(HEALS + DPS, on(2, 0, 3))])

    def blow(t):
        """Half the platforms, and near or far on the rest."""
        i = r.randrange(5); f = PLAT[i]; away = p.coin()
        p.say_cast(t - 1.0, 42079 if away else 42081, 6.0, f=f + 180)
        p.aoe(t, 42080 if away else 42082, cone(40, 180), 0, 0, f + 180, s=7.0, name="Hero's Blow", base=330)
        g = p.enemy(t - 8.0, f"GF{int(t)}", 0x4730, "Gleaming Fang", 0, 0, until=t + 1.0)
        p.aoe(t, 42083 if away else 42084, circle(22) if away else donut(15, 30), 0, 0, s=7.0, by=g, name="Fanged Maw" if away else "Fanged Perimeter", base=330)
        p.camp(t, [(ALL, on(i, 6.0 if away else -5.0))])

    def cleaver(t, i, back, aid=42086, cast=42085, s=5.0):
        """A platform goes."""
        p.say_cast(t - 1.0, cast, 4.0); p.aoe(t, aid, circle(8), *on(i), s=s, name="Mooncleaver", base=400)
        p.zone(t + 0.4, f"gone{i}", "circle", *on(i), 8.6, d=back - t, why="that platform is gone")
        p.map(t, 0x16 + i, 0x00080004)      # on is the platform being there
        if back < 395: p.map(back, 0x16 + i, 0x00020001)

    quake(662.3 - T); p.mark(665 - T, "Ultraviolent Ray 1"); ray(674.3 - T); bite(685.3 - T); blow(697.4 - T); ray(707.4 - T); quake(718.4 - T)

    p.mark(721 - T, "Mooncleaver and Elemental Purge")
    cleaver(731.6 - T, 0, 836.0 - T)
    p.say_cast(738.6 - T, 42087, 5.0)
    flare = p.one(TANKS); other = "T2" if flare == "T1" else "T1"
    p.icon(738.6 - T, flare, 23)
    p.aoe(743.7 - T, 42088, circle(16, Centre="target"), name="Aerotemporal Blast", base=500, hits=[flare], dd=False); p.ev[-1]["on"] = flare
    on_ = p.one(HEALS); p.icon(738.6 - T, on_, 93); p.stack(743.7 - T, 42089, on_, HEALS + DPS, 6.0, name="Geotemporal Blast", base=900)
    p.show(743.6 - T, 42092); p.aimed(743.8 - T, 42093, cone(40, 210), [other], name="Hunter's Harvest", base=900)
    # More than half the room goes with the tank it is for: the other two light platforms are all that is left.
    p.go(743.6 - T, {flare: on(2, 4), other: on(4, -2)}); p.camp(743.6 - T, [(HEALS + DPS, on(1, 0))])
    p.mark(747 - T, "Prowling Gale")
    p.say_cast(748.7 - T, 42094, 3.0)
    for i, pr in enumerate(PAIRS): p.tower(757.5 - T, 42095, *on(i + 1), 2.0, pr, s=8.0, name="Prowling Gale"); p.camp(757.4 - T, [(pr, on(i + 1))], 757.8 - T, exact=False)
    p.say_cast(759.8 - T, 43050, 7.0)
    p.mark(761 - T, "Twofold Tempest")
    p.cast(768.9 - T, 42097, 7.0)
    # The wind passes from platform to platform; each pair takes it in turn, and the ground there is lost.
    p.camp(768.0 - T, [(pr, on(i + 1, 0, 3)) for i, pr in enumerate(PAIRS)])
    for n, t in enumerate((769.4, 776.1, 782.7, 788.6)):
        i = n + 1; pr = PAIRS[n]
        p.tether(t - 5.5 - T, BOSS, pr[0], 84, 5.4)
        if n: p.show(t - T, 42100)
        p.stack(t + 0.1 - T, 42098, pr[0], pr, 6.0, name="Twofold Tempest", base=380); p.camp(t - T, [(pr, on(i, 4.5, 0))])
        back = (i + 1) % 5 if i < 4 else 1
        k = f"TT{n}"; p.drop(t + 0.1 - T, k, pr[0]); p.zone(t + 1.5 - T, f"wind{n}", "circle", 0, 0, 5.5, d=12.0, kills=False, hurts=50, why="stood in the wind", mark=k)
        p.E(t + 0.5 - T, "obj", a=f"0.0:TV{n}", id=0x1EBD8F, x=p.X(0), z=p.Z(0), at=f"mark:{k}"); p.E(t + 13.5 - T, "unobj", a=f"0.0:TV{n}")
        p.camp(t + 2.4 - T, [(pr, on(i, -5.0, 0))])

    p.mark(794 - T, "Champion's Circuit")
    p.say_cast(799.4 - T, 42101, 4.0)
    cw = p.one([1, -1])
    p.cast(810.3 - T, 42103 if cw > 0 else 42104, 7.3)
    # Each platform its own shape, all of them moving on one platform five times over.
    shapes = [("rect", 42105, 42110), ("small", 42106, 42111), ("far", 42107, 42112), ("cone", 42108, 42113), ("far2", 42109, 42114)]
    spot = {"rect": (0, 7.0), "small": (0, 0), "far": (-3.4, 0), "cone": (6.0, 0), "far2": (-3.4, 0)}
    teams = {0: ["T1", "D1"], 1: ["T2", "D2"], 3: ["H1", "D3"], 4: ["H2", "D4"]}
    p.unzone(804.0 - T, "gone0")
    for i, g in teams.items(): p.camp(806.0 - T, [(g, on(i))])
    for n, t in enumerate((811.0, 816.1, 820.4, 824.7, 828.9)):
        for i in range(5):
            nm, a, b = shapes[(i - cw * n) % 5]; aid = a if n == 0 else b
            s0 = 8.0 if n == 0 else 0.7
            if nm == "rect": p.aoe(t - T, aid, rect(30, 12), 0, 0, PLAT[i], s=s0, name="Champion's Circuit", base=300)
            elif nm == "small": p.aoe(t - T, aid, donut(4, 13), *on(i), s=s0, name="Champion's Circuit", base=300)
            elif nm == "cone": p.aoe(t - T, aid, cone(22, 60), 0, 0, PLAT[i], s=s0, name="Champion's Circuit", base=300)
            else:
                # The far part of that platform only.
                p.aoe(t - T, aid, rect(12.2, 24), *at(PLAT[i], 15.85), PLAT[i], s=s0, name="Champion's Circuit", base=300)
        for i, g in teams.items():
            nm = shapes[(i - cw * n) % 5][0]; dr, dx = spot[nm]; p.camp(t - T, [(g, on(i, dr, dx))], t + 0.2 - T, exact=True)
    quake(838.7 - T); p.mark(843 - T, "Ultraviolent Ray 3"); ray(852.7 - T); bite(863.7 - T)

    p.mark(870 - T, "Lone Wolf's Lament")
    p.say_cast(878.9 - T, 43052, 7.0); p.say_cast(884.1 - T, 42115, 3.0)
    prs = list(zip(p.mix(SUP), p.mix(DPS)))
    for n, (a, b) in enumerate(prs):
        close = n < 2
        p.status(884.8 - T, [a, b], 4396 if close else 4397, 20.0); p.tether(884.8 - T, a, b, 317 if close else 318, 18.5)
    # Close pairs stay on one platform, far ones as far apart as there is: one, one, two, two and two.
    p.say_cast(894.2 - T, 42117, 3.0)
    (a, b), (c, d), (e, f), (g, h) = prs
    for i, seats in enumerate(([a, b, e], [c, d], [g], [f], [h])):
        aid = {1: 42118, 2: 42119, 3: 42120}[len(seats)]
        q = on((0, 4, 1, 2, 3)[i]); p.tower(902.8 - T, aid, *q, 2.0, seats, s=8.0, name="Prowling Gale"); p.camp(902.7 - T, [(seats, q)], 903.0 - T)
    for n, (a, b) in enumerate(prs): p.E(902.6 - T, "must", n="near" if n < 2 else "far", hits=[a], on=b, s=14.0, text="too far from their pair" if n < 2 else "too near their pair", v=True)
    blow(912.4 - T); ray(924.6 - T)

    p.mark(927 - T, "Howling Eight")
    seq = [0, 1, 2, 3, 4]; first = [939.4, 959.1, 978.6, 998.2, 1017.8]
    ds = [0.8, 1.8, 2.7, 3.6, 4.2, 4.7, 5.1, 6.9]
    for n, t in enumerate(first):
        p.say_cast(t - T, 43522 if n == 0 else 42132, 8.0 if n == 0 else 5.0)
        for k, d in enumerate(ds): p.tower(t + d + 0.3 - T, (43523 if n == 0 else 42133) + k, *on(seq[n]), 8.0, ALL, s=8.0 if k == 0 else 0, base=58 if k < 7 else 90, name="Howling Eight", fail=80)
        p.go(t + 0.9 - T, {s: (on(seq[n])[0] + at(45 * i, 3.0)[0], on(seq[n])[1] + at(45 * i, 3.0)[1]) for i, s in enumerate(ALL)}, t + 7.3 - T)
        if n < 4: cleaver(t + 11.5 - T, seq[n], 500.0, 42829, 42828, 4.0); p.camp(t + 10.8 - T, [(ALL, on(seq[n] + 1))], t + 12.0 - T)
    p.mark(1024 - T, "Starcleaver (enrage)")
    p.enrage(1036.2 - T, 42141, 10.0, after=42142)
