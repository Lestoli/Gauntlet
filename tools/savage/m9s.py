"""AAC Heavyweight M1 (Savage): Vamp Fatale."""
from lib import *

FIGHT = Fight("m9s", "M9S - Vamp Fatale", 1321, 0x4ADF, "Vamp Fatale", 604.0, square=True, auto=48039, start=(0, 0))
HALF = cone(64, 180)


def hardcore(p, t, big):
    """A blast round each tank, small or large."""
    p.say_cast(t - 2.0, 45914, 3.0); p.icon(t - 5, TANKS, 468)
    p.spread(t, 45952 if big else 45951, TANKS, 15.0 if big else 6.0, name="Hardcore", s=5.0, base=950)
    if big: p.go(t, {"T1": (-13.2, -13.2), "T2": (13.2, -13.2)}); p.camp(t, [(HEALS + DPS, (0, 14))])
    else: p.go(t, {"T1": (-8, -8), "T2": (8, -8)}); p.camp(t, [(HEALS + DPS, (0, 6))])


def rain(p, t, n):
    on = p.one(HEALS); p.icon(t - 5, on, 305); p.say_cast(t - 1.2, 45917, 3.8)
    for i in range(n): p.stack(t + i, 45955, on, ALL, 6.0, name="Brutal Rain", base=760)
    p.camp(t - 0.1, [(ALL, (0, 4))], t + n - 0.8)


def screech(p, t): p.say_cast(t - 0.8, 45875, 5.0); p.raid(t, 45926, 0, 360, "Sadistic Screech")


def stomp(p, t):
    """He lands in the middle; the bats wheel round, ring by ring, and burst where they stop."""
    p.cast(t - 0.9, 45898, 4.1); p.aoe(t, 45940, circle(10), s=5.0, name="Vamp Stomp")
    for w, (n, rad) in zip((4.1, 7.5, 11.1), ((2, 7.0), (3, 13.0), (4, 19.0))):
        a = p.r.randrange(0, 360, 10)
        for i in range(n):
            d = a + 360 / n * i; x, z = at(d, rad); x0, z0 = at(d - 90, rad)
            b = p.enemy(t + 0.4, f"BAT{int(t)}{int(w)}{i}", 0x4C2F, "Vampette Fatale", x0, z0, d, until=t + w + 1.0)
            for k in (1, 2, 3): u, v = at(d - 90 + 30 * k, rad); p.move(t + w - 3.6 + k * 0.9, b, u, v, d, speed=rad * 0.6)
            p.aoe(t + w, 45941, circle(8), x, z, s=1.0, name="Blast Beat", base=230)


def moons(p, t, x=0.0, z=0.0, stay=True):
    """One half, then the other. Returns which side is safe first (1 east)."""
    k = p.r.randrange(2); right = p.coin(); s = 1 if right else -1
    a, b = ((45943, 45944), (45947, 45948))[k] if right else ((45945, 45946), (45949, 45950))[k]
    p.cast(t - 0.7, 45902 + (k * 2 + (0 if right else 1)) % 4, 4.3)
    p.aoe(t, a, HALF, x, z, 90 * -s, s=5.0, name="Half Moon", base=330); p.aoe(t + 3.0, b, HALF, x, z, 90 * s, s=8.0, name="Half Moon", base=330)
    if stay: p.camp(t, [(ALL, (x + 2.5 * s, z + 3))]); p.camp(t + 3.0, [(ALL, (x - 2.5 * s, z + 3))])
    return s


def scratch(p, t, n, teams=None):
    """Eight cones, again and again, a half step on each time."""
    p.say_cast(t - 0.3, 45988, 2.3)
    a = p.r.randrange(0, 45, 5)
    for k in range(n):
        w = t + 2.33 * k; f = a + 22.5 * (k % 2)
        for i in range(8): p.aoe(w, 45989 if k == 0 else 45991, cone(40, 30), 0, 0, f + 45 * i, s=3.0 if k == 0 else 0, name="Sanguine Scratch", base=230)
        gap = f + 22.5
        if teams:
            for g, d in teams:
                near = min((gap + 45 * i for i in range(9)), key=lambda q: abs((q - d + 180) % 360 - 180) + (0.1 if (q - d) % 360 > 180 else 0))
                p.camp(w, [(g, at(near, 11.5))], w + 0.2, exact=True)
        else: p.go(w, {s: at(gap - 22.5 * (k % 2) + (22.5 * (k % 2)) + 45 * RING.index(s), 9.0) for s in ALL}, w + 0.2, exact=True)


def cells(p, t, inside):
    """Four are shut in with something to kill."""
    p.say_cast(t - 2.4, 45973, 3.8)
    for i, s in enumerate(inside):
        q = at(45 * i, 12.0); p.tower(t, 45974, *q, 4.0, [s], s=5.0, name="Bloody Bondage", base=150)
        p.enemy(t + 1.5, f"CELL{int(t)}{i}", (0x4AE3, 0x4AF3, 0x4AF4, 0x4AF4)[i], "Charnel Cell", *q, 180, until=t + 18.5, hp=1.4, add=True)
        p.go(t, {s: q}, t + 18.5)


def sonic(p, t, out, spread):
    p.say_cast(t - 0.8, 45980 if spread else 45981, 5.0)
    if spread:
        tank = next(s for s in out if s in TANKS); rest = [s for s in out if s != tank]
        p.aimed(t, 47235, cone(40, 60), [tank], name="Ultrasonic Spread", base=900); p.aimed(t, 45982, cone(40, 40), rest, name="Ultrasonic Spread", base=180)
        p.go(t, {tank: at(190, 8.0), **{s: at(d, 8.0) for s, d in zip(rest, (241, 282, 323))}}, exact=True)
    else: p.stack(t, 45983, out[0], out, shape=cone(40, 100), name="Ultrasonic Amp", base=720); p.camp(t, [(out, at(247, 8.0))])


def pull(p):
    r = p.r
    p.raid(10.4, 45956, 5.0, 360, "Killer Voice"); hardcore(p, 20.5, False)
    p.mark(24, "Vamp Stomp"); stomp(p, 30.6); rain(p, 46.7, 3)
    p.move(51.7, BOSS, 0, 0); screech(p, 60.7)

    p.mark(62, "Coffinmaker")
    # The room is cut down to its middle strip, and the saw eats a quarter of that at a time.
    p.map(61.0, 0x0F, 0x00020001); p.map(64.5, 0, 0x00020001)
    for i, x in enumerate((-15.0, 15.0)): p.zone(64.5, f"side{i}", "rect", x, 0, 5.0, 21.0, d=74.5, why="walked into the saws")
    p.target(67.5, False)
    c = p.enemy(66.5, "COFFIN", 0x4AE0, "Coffinmaker", 0, -24, 180, until=138.0, hp=13.0, add=True)
    lanes = (-7.5, -2.5, 2.5, 7.5)
    p.camp(66.5, [(ALL, (0, 6))])
    for n, (t, aid) in enumerate(((67.9, None), (75.1, 45928), (85.3, None), (92.5, 45929), (102.6, None), (109.8, 45930), (119.9, 45930))):
        row = {67.9: 0, 85.3: 1, 102.6: 2}.get(t)
        if aid is None:
            p.cast(t - 0.5, 46853, 4.5, by=c); p.aoe(t, 45927, rect(10, 20), 0, -20 + 10 * row, 180, s=5.0, name="Dead Wake", base=400)
            p.zone(t + 0.6, f"row{row}", "rect", 0, -15 + 10 * row, 10.0, 5.0, d=138.4 - t, why="walked into the saws"); p.map(t + 0.6, 0x11, (0x00020001, 0x00200010, 0x00800040)[row]); p.move(t + 0.6, c, 0, -14 + 10 * row, 180)
            continue
        top = -10 + 10 * (0 if t < 80 else 1 if t < 100 else 2)
        deep = top + 6 if t < 100 else top + 5
        s = moons(p, t, 0, 0, stay=False)
        for k, side in enumerate((s, -s)):
            keep = p.one([l for l in lanes if l * side > 0]); w = t + 3.0 * k
            hit = [l for l in lanes if l * side > 0 and l != keep] + [p.one([l for l in lanes if l * side < 0])]
            for l in hit: p.aoe(w, aid, rect({45928: 32, 45929: 22, 45930: 12}[aid], 5), l, top, 180, s=5.0, name="Coffinfiller", base=230)
            p.camp(w, [(ALL, (keep, deep))], w + 0.15, exact=True)
        if t in (75.1, 109.8): p.cast(t, 46854, 5.0, by=c)
    p.target(120.1, True); [p.map(139.0, i, 0x00080004) for i in (0x0F, 0x11, 0)]
    p.move(120.2, BOSS, 0, 15); screech(p, 137.9); p.move(143.2, BOSS, 0, 0)
    p.mark(145, "Crowd Kill")
    p.say_cast(152.3, 45886, 0.5); p.raid(157.3, 45933, 0, 380, "Crowd Kill")
    p.say_cast(171.3, 45889, 5.0); p.raid(172.6, 45936, 0, 380, "Finale Fatale")

    def round_(t, until):
        """The corners go."""
        p.map(t, 0x10, 0x00020001); p.map(until, 0x10, 0x00080004); p.zone(t + 0.4, f"round{int(t)}", "donut", 0, 0, 40.0, 20.0, d=until - t - 0.4, why="walked off the edge")
    round_(172.7, 271.4); round_(390.3, 569.8)
    def pulses(t, n=8):
        for s in p.mix(ALL)[:n]: p.drop(t - 4.05, f"PP{int(t)}{s}", s); p.aoe(t, 45939, circle(5), s=4.0, name="Pulping Pulse", mark=f"PP{int(t)}{s}", base=150)
    pulses(176.2, 4)
    p.mark(180, "Aetherletting")
    p.cast(190.2, 45967, 12.3)
    way, d0 = p.one([1, -1]), p.one([0, 90])
    for n in range(4):
        for h in (0, 180): p.aoe(190.3 + 2.1 * n, 45969, cone(40, 45), 0, 0, d0 + way * 45 * n + h, s=9.0 if n == 0 else 5.0, name="Aetherletting", base=230)
    one = d0 + way * 135; two = d0 + way * 45       # each pair drops theirs in the corners the cones have left or not yet come to
    prs = p.mix(PAIRS)
    for n, (t, c0) in enumerate(zip((192.3, 194.3, 196.3, 198.3), (one, two, two, one))):
        p.icon(t - 5, prs[n], 652)
        for i, s in enumerate(prs[n]):
            q = at(c0 + 180 * i + (-9 * way if n % 2 else 4 * way), 19.0)
            p.spread(t, 45970, [s], 6.0, name="Aetherletting", s=5.0, base=170); p.go(t, {s: q}, exact=True)
            k = f"AE{n}{i}"; p.drop(t, k, s); p.aoe(t + 14.4, 45971, cross(40, 10), s=14.0, name="Aetherletting", mark=k, base=280)
    p.camp(206.4, [(ALL, (0, 0))], 213.0)
    big = True
    hardcore(p, 219.7, big); pulses(224.7, 4)
    p.mark(226, "Vamp Stomp 2"); stomp(p, 229.8); moons(p, 245.9); rain(p, 256.1, 4)
    p.say_cast(268.0, 45892, 2.8); p.raid(271.3, 45938, 0, 380, "Insatiable Thirst"); p.move(274.1, BOSS, 0, 0); screech(p, 283.1)

    p.mark(288, "Flails and saws")
    # The room is cut down to the middle strip for this too.
    p.map(283.4, 0x0F, 0x00020001); p.map(286.9, 0, 0x00020001); p.map(356.6, 0x0F, 0x00080004); p.map(356.6, 0, 0x00080004)
    for i, x in enumerate((-15.0, 15.0)): p.zone(286.9, f"side{i}", "rect", x, 0, 5.0, 21.0, d=69.7, why="walked into the saws")
    for n, t in enumerate((295.3, 313.4, 331.5)):
        sides = [(0, -16), (0, 16)] if n % 2 == 0 else [(-6, 15), (6, -15)]
        for i, (x, z) in enumerate(sides):
            p.tower(t, 45963, x, z, 3.0, [TANKS[i]], s=7.0, name="Plummet", base=330); p.go(t, {TANKS[i]: (x, z)})
            p.enemy(t + 0.2, f"FL{n}{i}", 0x4AE1, "Fatal Flail", x, z, 180, until=t + 16.0, hp=1.8, add=True)
        nx, nz = r.uniform(-6, 6), r.uniform(-3, 3)
        p.aoe(t + 1.0, 46857, circle(3), nx, nz, s=7.0, name="Electrocution", base=200); p.enemy(t + 1.0, f"NA{n}", 0x4AE2, "Deadly Doornail", nx, nz, 180, until=t + 17.0)
        p.zone(t + 1.2, f"nail{n}", "circle", nx, nz, 3.2, d=15.5, kills=False, hurts=45, why="stood on the nail")
        # Saws along two rows, one each way.
        for row, d in ((-10, 1), (10, -1)):
            d = d if n % 2 == 0 else -d
            for k in range(12): p.aoe(t + 3.0 + 1.12 * k, 45931, rect(10, 5), d * (-18 + 3.2 * k), row, 90 if d > 0 else 270, name="Gravegrazer", base=200)
        if n < 2: p.raid(t + 9.0, 45956, 5.0, 330, "Killer Voice")
    screech(p, 355.5); p.say_cast(369.9, 45886, 0.5); p.raid(375.0, 45933, 0, 380, "Crowd Kill")
    p.say_cast(388.9, 45889, 5.0); p.raid(390.2, 45936, 0, 380, "Finale Fatale"); pulses(393.8, 4)

    p.mark(395, "Hell in a Cell")
    a, b = ["T1", "H1", "D1", "D3"], ["T2", "H2", "D2", "D4"]
    if p.coin(): a, b = b, a
    sp = p.coin()
    cells(p, 400.0, a); sonic(p, 407.9, b, sp); sonic(p, 415.0, b, not sp)
    sp = p.coin()
    cells(p, 422.3, b); sonic(p, 430.2, a, sp); sonic(p, 437.3, a, not sp)
    pulses(442.4, 4); pulses(446.4, 4)
    p.mark(448, "Undead Deathmatch")
    p.say_cast(451.4, 45984, 3.8)
    for g, x in ((G1, -11.5), (G2, 11.5)): p.tower(452.6, 45985, x, 0, 6.0, g, s=5.0, name="Bloody Bondage", base=120); p.camp(452.5, [(g, (x, 0))])
    teams = [(G1, 270), (G2, 90)]
    for t in (459.7, 477.7):
        scratch(p, t, 5, teams)
        w = t + 12.2
        for x in (-11.5, 11.5):
            circ = p.coin(); z0 = p.one([-6.5, 6.5]) if circ else 0.0
            k = p.enemy(w - 8.0, f"BB{int(t)}{int(x)}", 0x4C2F, "Vampette Fatale", -x, -z0, 180, until=w + 1.0); p.move(w - 1.5, k, x, z0)
            if circ: p.aoe(w, 45992 if t < 470 else 45994, circle(7), x, z0, s=1.0, name="Breakdown Drop", base=230)
            else: p.aoe(w, 45993 if t < 470 else 45995, donut(4, 15), x, z0, s=1.0, name="Breakwing Beat", base=100)
            p.camp(w, [(G1 if x < 0 else G2, (x, (-4.5 if z0 > 0 else 4.5) if circ else 0))], w + 0.2)
    rain(p, 496.9, 5); p.mark(503, "Vamp Stomp 3"); stomp(p, 509.9); moons(p, 526.0); hardcore(p, 536.1, True); pulses(541.1, 4)
    p.move(542.2, BOSS, 0, 0); scratch(p, 548.3, 5)
    p.say_cast(566.0, 45892, 2.8); p.raid(569.7, 45938, 0, 380, "Insatiable Thirst"); p.say_cast(582.5, 45886, 0.5); p.raid(587.6, 45933, 0, 380, "Crowd Kill")
    p.mark(590, "Finale Fatale (enrage)")
    p.enrage(601.2, 45934, 10.0, after=45937)
