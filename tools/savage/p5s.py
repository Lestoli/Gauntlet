"""Abyssos: The Fifth Circle (Savage). Proto-Carbuncle. A small square room that turns to mirrors."""
from lib import *

FIGHT = Fight("p5s", "P5S - Proto-Carbuncle", 1082, 0x39EA, "Proto-Carbuncle", 602.0, radius=15.0, square=True, auto=31246, start=(0, 0), y=-300.0)
QUARTER = rect(15, 15); HALF = cone(60, 180)
QUADS = [(-7.5, -7.5), (7.5, -7.5), (7.5, 7.5), (-7.5, 7.5)]          # north-west, north-east, south-east, south-west


def howl(p, t): p.raid(t, 30496, 5.0, 350, "Sonic Howl")
def glow(p, t): p.raid(t, 30452, 5.0, 330, "Ruby Glow", by=p.helper(t - 5.5, t + 0.3, 0, 0)); p.cast(t, 30451, 5.0)


def mass(p, t):
    p.cast(t, 30493, 5.0); p.buster(t + 0.8, 30494, 0, 900, "Venomous Mass", r=6.0); p.go(t + 0.7, {"T1": (0, -10), "T2": (9, -4)}); p.camp(t + 0.7, [([s for s in ALL if s not in TANKS], (0, 7))])
    p.buster(t + 7.6, 30495, 0, 780, "Toxic Crunch", voke=True); p.cast(t + 7.2, 30794, 5.0)


def stones(p, t, spots, end):
    """spots: [(x, z, kind)], kind magic, poison or plain."""
    for i, (x, z, k) in enumerate(spots):
        a = f"0.0:ST{int(t)}{i}"; p.E(t, "obj", a=a, id=0x1EB78C, x=p.X(x), z=p.Z(z)); p.E(end, "unobj", a=a)
        if k != "plain": p.E(t + 2.5, "state", a=a, id=0x1EB78C, val=0x00010002 if k == "magic" else 0x00100080, x=p.X(x), z=p.Z(z))


def cells(p, t, cut, end): p.map(t, cut, 0x00020001); p.map(end, cut, 0x00080004)


def quarters(p, t, bad, base=300):
    p.show(t, 30464, by=p.helper(t - 0.5, t + 0.2, 0, 0))
    for q in bad: x, z = QUADS[q]; p.aoe(t, 30465, QUARTER, x, z - 7.5, 180, name="Ruby Reflection", base=base)


def rays(p, t, spots):
    for x, z, k in spots: p.aoe(t, 31230 if k != "poison" else 30463, circle(4) if k != "poison" else circle(13), x, z, s=11.5 if k != "poison" else 4.0, name="Topaz Ray" if k != "poison" else "Topaz Poison", base=250)


def ruby(p, t, stone, ray):
    """Three quarters light up or are poisoned; the fourth only has its stone in it."""
    glow(p, t); order = p.mix(range(4)); safe, pois, mag = order[0], order[1], order[2:]; sp = []
    cells(p, t + 1.0, 2, ray + 3.0)
    for q in range(4):
        x, z = QUADS[q]; sx, sz = (1 if x > 0 else -1), (1 if z > 0 else -1)
        if q == safe: sp.append((sx * 11, sz * 11, "plain") if p.coin() else (sx * 4, sz * 4, "plain"))
        elif q == pois: sp.append((sx * 13.5, sz * 13.5, "poison"))
        else: sp.append((sx * p.one([4, 11]), sz * p.one([4, 11]), "magic"))
    p.say_cast(stone, 30461, 4.0); stones(p, stone, sp, ray + 2.0); rays(p, ray, sp); quarters(p, ray + 0.6, mag)
    q = clear([(circle(13) if k == "poison" else circle(4), x, z, 0) for x, z, k in sp] + [(circle(7.6), QUADS[m][0], QUADS[m][1], 0) for m in mag] + [(rect(15, 15), QUADS[m][0], QUADS[m][1] - 7.5, 180) for m in mag], QUADS[safe], 13.5, True, 0.7, 0.75)
    return q


def tower8(p, t):
    """Eight pools, one each."""
    spots = [(-11, -11), (11, -11), (0, -7), (-7, 0), (7, 0), (0, 7), (-11, 11), (11, 11)]; seat = ["H1", "H2", "T1", "D1", "D2", "T2", "D3", "D4"]
    p.move(t, BOSS, 0, 0)
    for i, (q, s) in enumerate(zip(spots, seat)): p.map(t, 3 + i, 0x00020001); p.map(t + 10.0, 3 + i, 0x00080004); p.tower(t + 10.0, 30476, *q, 3.0, [s], s=9.5, name="Venom", base=150); p.go(t + 10.0, {s: q})


def venom(p, t, squall, where=None):
    """Apart, then the middle to be left, then with the healers; or the other way about."""
    p.cast(t, 30486 if squall else 30487, 5.0)
    def rain(w): p.spread(w, 30488, ALL, 5.0, name="Venom Rain"); p.go(w, dict(zip(ALL, [(-13, -13), (13, -13), (-13, 4), (13, 4), (-4.5, -6), (4.5, -6), (-5, 13), (5, 13)])))
    def pool(w):
        for g, x in ((G1, -8), (G2, 8)): p.stack(w, 30490, g[1], g, 5.0, name="Venom Pool"); p.camp(w, [(g, (x, 0))])
    (rain if squall else pool)(t + 3.9)
    p.camp(t + 6.8, [(ALL, (0, 0))]); [p.aoe(t + 9.9, 30489, circle(5), 0.5 * i, 0.4 * i, s=2.9, name="Venom Drops", base=160) for i in (-1, 0, 1)]; p.camp(t + 9.7, [(G1, (-8.5, 0)), (G2, (8.5, 0))], t + 10.0)
    (pool if squall else rain)(t + 12.9)


def claw(p, t):
    """Before him again and again, and once behind; which comes first is the name of it."""
    f = p.one(CARD); first = p.coin(); p.move(t - 7.0, BOSS, 0, 0, f); p.cast(t, 30478 if first else 30482, 6.0, f=f)
    a = t if first else t + 2.8
    for i in range(7): p.aoe(a + 0.7 * i, (30479 if i == 0 else 30480) if first else (30484 if i == 0 else 30485), cone(45, 180), 0, 0, f, name="Raging Claw", base=220)
    p.aoe(t + 6.4 if first else t, 30481 if first else 31244, cone(45, 180), 0, 0, f + 180, name="Raging Tail", base=330)
    p.camp(a, [(ALL, at(f + 180, 3.0))], a + 4.3)
    p.camp(t + 6.3 if first else t, [(ALL, at(f, 3.0))], (t + 6.5) if first else t + 0.1)


def halves(p, t, stone, ray, rush=None, pool=None, then=None):
    """The room cut corner to corner: one half lights up."""
    glow(p, t); n = p.one(INTER); cut = 0 if n in (135, 315) else 1; cells(p, t + 1.0, cut, ray + 8.0)      # n: which way the lit half lies
    walls = [n + 135, n + 225]; lit = [turn(q, n) for q in ((-6, -7), (6, -6))]; dark = [turn(q, n) for q in ((-9, 4), (9, 3.5))]
    sp = [(*q, "magic") for q in lit] + [(*q, "plain") for q in dark]; p.say_cast(stone, 30461, 4.0); stones(p, stone, sp, ray + 2.0); rays(p, ray, sp)
    p.show(ray + 0.6, 30456, by=p.helper(ray, ray + 0.8, 0, 0)); p.aoe(ray + 0.6, 30457, HALF, 0, 0, n, name="Ruby Reflection", base=330)
    q = turn((0, 9.5), n)
    if rush:
        # Through the room and back: near the wall he starts from, so that it is there and back again.
        d = round((p.one(walls)) / 90) * 90 % 360; x, z = at(d, 14.0); p.move(rush - 6.5, BOSS, x, z, d + 180); p.cast(rush, 30491, 6.0, f=d + 180)
        p.push(rush, 30491, 15.0, 0, 0, name="Double Rush", base=230, facing=d + 180); p.move(rush, BOSS, -x, -z, d, speed=60)
        p.push(rush + 2.0, 30492, 15.0, 0, 0, name="Double Rush", base=230, facing=d); p.move(rush + 2.0, BOSS, x, z, d + 180, speed=60)
        side = turn((0, 1), n); sx = side[0] if d in (0, 180) else side[1]; k = 7.5 if sx > 0 else -7.5
        w = (k, at(d, 10.5)[1]) if d in (0, 180) else (at(d, 10.5)[0], k)
        p.go(rush, {s: (w[0] + 0.2 * (i - 3.5) * (d in (0, 180)), w[1] + 0.2 * (i - 3.5) * (d not in (0, 180))) for i, s in enumerate(ALL)}, rush + 0.3, exact=True); b_ = at(d + 180, 15.0); p.go(rush + 1.9, {s: (w[0] + b_[0] + 0.2 * (i - 3.5) * (d in (0, 180)), w[1] + b_[1] + 0.2 * (i - 3.5) * (d not in (0, 180))) for i, s in enumerate(ALL)}, rush + 2.3, exact=True); q = (w[0] * 0.95, w[1] * 0.95)
        ok = clear([(circle(4), *s, 0) for s in lit + dark] + [(HALF, 0, 0, n)], w, 13.5, True, 0.6, 0.75); q = ok
    if pool:
        p.say_cast(pool - 0.2, 31202, 5.0)
        for g, s in zip((G1, G2), lit): p.stack(pool, 31203, g[1], g, 5.0, name="Venom Pool"); p.camp(pool, [(g, s)])
    p.camp(ray + 0.5, [(ALL, q)], exact=True)
    if then:
        # A swing over one half, or a ray that comes back off the mirrors over the other.
        f = p.one(CARD); ray2 = p.coin(); p.move(then - 6.0, BOSS, 0, 0, f); p.cast(then, 30455 if ray2 else 30458, 5.0, f=f)
        if ray2: p.aoe(then + 0.8, 30457, HALF, 0, 0, f + 180, name="Ruby Reflection", base=330); p.camp(then + 0.7, [(ALL, at(f, 5.0))])
        else: [p.aoe(then + 0.7 * i, 30459 if i == 0 else 30460, cone(45, 180), 0, 0, f, name="Raging Claw", base=220) for i in range(7)]; p.camp(then, [(ALL, at(f + 180, 4.0))], then + 4.3)


def pull(p):
    howl(p, 14.9); p.mark(18, "Ruby Glow 1"); q = ruby(p, 22.0, 29.1, 42.7); p.camp(43.2, [(ALL, q)], exact=True); mass(p, 56.3)
    p.mark(68, "Venom Towers"); tower8(p, 72.1); mass(p, 94.1); p.move(108.0, BOSS, 0, 0); p.mark(111, "Ruby Glow 2"); halves(p, 115.6, 122.7, 136.1, rush=133.2); p.move(140.0, BOSS, 0, 0); howl(p, 146.4)
    p.mark(155, "Ruby Glow 3"); glow(p, 159.6); cells(p, 160.6, 2, 187.0); p.say_cast(165.7, 30466, 4.0); hz = []; now = p.r.randrange(4)
    # Four waves of them: which quarters light up, and when.
    for i in range(4):
        t = 176.7 + 2.6 * i; bad = [x for x in range(4) if x != now]; bad = bad if i > 1 else p.mix(bad)[:2]; quarters(p, t, bad)
        for b in bad: x, z = QUADS[b]; p.aoe(t - 2.6, 31231, circle(4), x + 2, z - 2, s=2.0 + 2 * i, name="Topaz Ray", base=230) if i else None
        p.camp(t, [(ALL, (QUADS[now][0] - 2.5, QUADS[now][1] + 2.5) if i == 0 else (QUADS[now][0] * 0.55, QUADS[now][1] * 0.55))], exact=True); now = (now + p.one([1, 3])) % 4
    mass(p, 193.1); p.move(207.0, BOSS, 0, 0); p.mark(207, "Venom Squall"); venom(p, 211.6, p.coin()); claw(p, 232.8)
    p.mark(241, "Starving Stampede")
    for i in range(4): p.enemy(243.0, f"LB{i}", 0x39ED, "Lively Bait", *at(45 + 90 * i, 9.0), until=271.8, hp=350000, tg=True, add=True)
    p.target(256.1, False); p.target(267.0, True)
    times = [257.0, 258.4, 259.8, 261.2, 262.5, 263.7, 264.9, 266.0]
    for _ in range(300):
        spots = p.mix([(-9, -9), (0, -11), (9, -9), (11, 0), (9, 9), (0, 11), (-9, 9), (-11, 0)]); hz = [(t, circle(12), *q, 0) for t, q in zip(times, spots)]
        path = route(p, hz, (0.0, 0.0), 254.0, size=13.5, step=1.5, grow=0.5)
        if path: break
    for i, h in enumerate(hz): j = p.enemy(247.0 + 0.6 * i, f"JW{i}", 0x39EB, "Jaws", h[2], h[3], until=h[0] + 0.2); p.aoe(h[0], 31235, circle(12), h[2], h[3], s=1.8, name="Starving Stampede", base=300); p.move(h[0] - 0.4, BOSS, h[2], h[3], 0, speed=60)
    follow(p, path or []); p.move(268.0, BOSS, 0, 0); p.show(272.4, 30793); howl(p, 285.6)
    p.mark(288, "Ruby Glow 4"); halves(p, 292.7, 298.8, 312.3, pool=305.9, then=319.2); mass(p, 332.1); p.move(346.0, BOSS, 0, 0)
    p.mark(348, "Ruby Glow 5"); q = ruby(p, 352.6, 359.7, 373.3); p.camp(373.8, [(ALL, q)], exact=True); venom(p, 374.2, True); tower8(p, 390.5); claw(p, 407.6); mass(p, 417.0); howl(p, 435.4)
    p.mark(438, "Ruby Glow 6"); p.move(440.0, BOSS, 0, 0); glow(p, 442.5); cells(p, 443.5, 2, 465.0); m = p.mix(range(4)); safe = p.mix(m[:2]); p.say_cast(448.6, 30461, 4.0)
    sp = [(QUADS[i][0] * 1.35, QUADS[i][1] * 1.35, "magic") for i in range(4)]; stones(p, 448.6, sp, 464.0); p.say_cast(455.5, 31202, 5.0)
    # The healers put two of the four out; those two quarters are then the ones to be in.
    for g, i in zip((G1, G2), safe): q = QUADS[i]; p.stack(455.7, 31203, g[1], g, 5.0, name="Venom Pool"); p.camp(455.7, [(g, (q[0] * 1.2, q[1] * 1.2))]); p.camp(462.7, [(g, (q[0] * 0.6, q[1] * 0.6))], exact=True)
    rays(p, 462.2, sp); quarters(p, 462.8, m[2:])
    d = p.one(CARD); x, z = at(d, 14.0); p.move(466.0, BOSS, x, z, d + 180); p.cast(472.7, 30491, 6.0, f=d + 180); p.push(472.7, 30491, 15.0, 0, 0, name="Double Rush", base=230, facing=d + 180); p.push(474.7, 30492, 15.0, 0, 0, name="Double Rush", base=230, facing=d)
    p.move(472.7, BOSS, -x, -z, d, speed=60); p.move(474.7, BOSS, x, z, d + 180, speed=60); p.camp(472.6, [(ALL, at(d, 10.5))], 473.0); p.camp(474.6, [(ALL, at(d, -4.5))], 475.0); p.move(478.0, BOSS, 0, 0)
    mass(p, 482.7); howl(p, 503.2); p.move(506.0, BOSS, 0, 0); p.mark(507, "Venom Squall 2"); venom(p, 511.4, p.coin()); claw(p, 530.7); mass(p, 544.1)
    p.mark(560, "Sonic Shatter"); p.raid(565.5, 30497, 5.0, 250, "Sonic Shatter"); [p.raid(568.6 + 3.1 * i, 30498, 0, 250, "Sonic Shatter") for i in range(4)]
    p.mark(588, "Acidic Slaver (enrage)"); p.enrage(598.1, 30499, 5.0)
