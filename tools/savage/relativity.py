"""Ultimate Relativity, from the third phase of Futures Rewritten (Ultimate), on its own.

Its times and debuffs are the duty's; the spots are worked out here from the hourglasses: everyone keeps one direction
for all of it, out for their fire, at the glass for their laser, in the middle otherwise."""
from lib import *

FIRE, BLIZZARD, STACK, EYE, ERUPT, WATER, RETURN, CLOCKFACE, TURNING, STUN = 2455, 2462, 2454, 2456, 2460, 2461, 2464, 2459, 2970, 4163
A = 18.8      # when the debuffs go out
FIGHT = Fight("relativity", "Ultimate Relativity (FRU)", 1238, 17831, "Oracle of Darkness", A + 60.0, auto=40264, auto_base=170, hp=60.0, start=(0, 0),
              floors={40: 1, 41: 1}, wears=(0x100041F53, [0x0, 0x10001]))
FIRES, LASERS, STARTS = (11.0, 21.0, 31.0), (16.15, 26.2, 37.2), (12.1, 22.2, 33.15)
# Which way each goes from the layout's north, and whose lasers when: quick glasses, ordinary ones, slow ones.
WAVES = {0: (315, 45, 180), 1: (0, 135, 225), 2: (90, 270)}


def pull(p):
    p.E(0.02, "weather", id=105, d=0.0); north = 45 * p.r.randrange(8); dps, sup = p.mix(DPS), p.mix(SUP); ice_dps = p.coin()
    # A support early, one in the middle, two late; two damage dealers early, one in the middle, one late.
    way = {sup[0]: 0, sup[1]: 270, sup[2]: 315, sup[3]: 45, dps[0]: 135, dps[1]: 225, dps[2]: 90, dps[3]: 180}
    fire = {sup[0]: 0, sup[1]: 1, sup[2]: 2, sup[3]: 2, dps[0]: 0, dps[1]: 0, dps[2]: 1, dps[3]: 2}
    ice = dps[3] if ice_dps else sup[0]; late = [s for s in ALL if fire[s] == 2]; early = [s for s in ALL if s not in late]; water = dps[2]
    burns = [[s for s in ALL if fire[s] == n and s != ice] for n in range(3)]
    holders = []
    for n in range(3): holders.append(p.one([s for s in ALL if fire[s] != n and s not in holders and s != ice]))
    place = lambda s, r, off=0.0: at(north + way[s] + off, r)
    p.mark(8, "Ultimate Relativity"); p.raid(18.0, 40266, 10.0, 360, "Ultimate Relativity"); p.map(8.0, 40, 0x00200010); p.E(8.0, "weather", id=106, d=0.0)      # time stops: the sky with it
    for s in ALL:
        if s == ice: p.status(A, s, BLIZZARD, FIRES[1])
        else: p.status(A, s, FIRE, FIRES[fire[s]])
        p.status(A, s, EYE if s in late else WATER if s == water else ERUPT, 43.0); p.status(A, s, RETURN, 26.0 if s in late else 16.0)
    for n, s in enumerate(holders): p.status(A, s, STACK, FIRES[n])
    p.status(A, ALL, CLOCKFACE, 42.0)      # no icon of its own: the clock over each of them
    # Eight hourglasses; three are hurried and two held back.
    glass, slot = {}, lambda d: 26 + (north + d) // 45 % 8
    for d in range(0, 360, 45): x, z = at(north + d, 9.5); glass[d] = p.enemy(A, f"HG{d}", 17832, "Delight's Hourglass", x, z, (north + d + 180) % 360, until=A + 52.0, radius=1.0); p.map(A, slot(d), 0x00020001)
    p.cast(A + 8.7, 40293, 5.5)
    for n, tie, aid in ((0, 134, 40294), (2, 133, 40295)):
        for d in WAVES[n]: p.tether(A + 3.2, glass[d], BOSS, tie, 5.6); p.F.info(aid, "", 0, dict(Kind="none")); p.E(A + 8.85, "act", a=p.helper(A + 8.5, A + 8.9, *at(north + d, 9.5)), id=aid, x=0, z=0, f=0.0)
    for d in glass: p.map(A + 8.0, slot(d), 0x00200010)
    p.F.info(40279, "Dark Blizzard III", 230, donut(3, 12, Centre="target"))
    for n in range(3):
        t = A + FIRES[n]; mid = [s for s in ALL if s not in burns[n]]
        p.spread(t, 40276, burns[n], 8.0, base=190, name="Dark Fire III"); p.stack(t, 40277, holders[n], mid, 6.0, base=170 * len(ALL) * 0.62, name="Unholy Darkness")
        if n == 1: p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0, on=ice), id=40279, x=0, z=0, f=0.0, on=ice)
        p.go(t - 0.2, {s: place(s, 15.2) for s in burns[n]}, t + 0.2, exact=True); p.camp(t - 0.2, [(mid, (0, 0))], t + 0.2)
        # The nearest to a glass aims its first beam; it turns on from there, fifteen degrees at a time.
        hit = A + LASERS[n]; who = {d: next(s for s in ALL if way[s] == d) for d in WAVES[n]}
        for d in WAVES[n]:
            cw = p.one([1, -1]); x, z = at(north + d, 9.5); k = f"LS{d}"; p.map(A + STARTS[n] - 2.1, slot(d), 0x00800040); p.map(A + STARTS[n], slot(d), 0x02000100)
            p.cast(hit, 40291, hit - A - STARTS[n], by=glass[d]); p.status(A + STARTS[n], glass[d], TURNING, 4.0, par=0x15C if cw > 0 else 0x10D)
            p.baited(hit, 40235, rect(60, 5), ["near"], x, z, base=210, name="Sinbound Meltdown", keep=k, stands=[who[d]])
            for i in range(1, 10): p.aoe(hit + 2.04 + 1.075 * (i - 1), 40292, rect(50, 5), x, z, 0, base=250, name="Sinbound Meltdown", like=k + "0", spin=15.0 * cw * i)
            q = at(north + d - 67.5 * cw, 1.5); p.go(hit - 0.3, {who[d]: (x + q[0], z + q[1])}, hit + 0.3, exact=True)
        rest = [s for s in ALL if s not in who.values()]
        # Where they will be put back: the eruptions at arm's length, the water and the eyes in the middle.
        if n < 2:
            save = early if n == 0 else late; back = A + (16.0 if n == 0 else 26.0)
            spots = {s: place(s, 8.8 if s in early and s != water else 0.6 if s == water else 2.0) for s in save}
            p.save(back, save, A + 43.0 - back); p.go(back - 0.3, spots, back + 0.1, exact=True); rest = [s for s in rest if s not in save]
        if rest: p.camp(hit - 0.3, [(rest, (0, 0))], hit + 0.3)
    p.status(A + 39.95, ALL, STUN, 4.0); p.rewind(A + 41.03)
    for s in ALL: p.go(A + 41.2, {s: place(s, 2.0 if s in late else 0.6 if s == water else 8.8)}, A + 43.1, exact=True)
    t = A + 43.0; p.spread(t, 40274, [s for s in early if s != water], 6.0, base=190, name="Dark Eruption"); p.stack(t, 40271, water, late + [water], 6.0, name="Dark Water III")
    p.F.info(40278, "Shadoweye", 0, circle(100, Centre="caster"), Gaze="away")
    for s in late: p.E(t, "act", a=p.helper(t - 0.3, t, 0, 0, on=s), id=40278, x=0, z=0, f=0.0, on=s)
    p.map(t + 1.0, 40, 0x00400001); p.E(t + 1.0, "weather", id=105, d=0.0); [p.map(t + 5.0, slot(d), 0x00080004) for d in glass]
    p.cast(A + 46.9, 40286, 3.0); p.stack(A + 47.4, 40287, p.one(ALL), ALL, 6.0, name="Shell Crusher", by=BOSS); p.camp(A + 47.3, [(ALL, (0, 0))])
    p.raid(A + 57.0, 40282, 5.0, 360, "Shockwave Pulsar"); p.mark(A + 9, "First fires"); p.mark(A + 38, "Return")
