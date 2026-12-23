"""Hello, World 2: the second one of Omega's last form (O12S), on its own.

The bugs are the plugin's own rules here (BUGS), not a script of who gets hit: whoever an Overflow catches has it next,
whoever touches Underflow has it too. The times are the duty's: everything follows from who starts with what and for
how long. Only the spots the bots use are written."""
import math
from lib import *

SYNC, OVER, UNDER, SYNC_WARD, OVER_WARD, UNDER_WARD, LATENT, CASCADE = 1664, 1665, 1666, 1667, 1668, 1669, 1670, 1671
BUGS = [
    dict(Status=OVER, Action=13168, Seconds=8.0, Radius=20.0, Passes=True, Ward=OVER_WARD, WardOnce=True, Cures=[LATENT], From=[13182]),
    dict(Status=SYNC, Action=13167, Seconds=8.0, Radius=5.0, Passes=True, Ward=SYNC_WARD, WardOnce=True, Cures=[LATENT]),
    dict(Status=UNDER, Action=13169, Seconds=15.0, Radius=5.0, Touch=1.2, Ward=UNDER_WARD, WardSeconds=30.0, Dies="near", Lifts=CASCADE),
    dict(Status=LATENT, Action=13170, Seconds=10.0, Dies="holder"),
    dict(Status=CASCADE, Action=13172, Seconds=8.0, Dies="all", From=[13171]),
]
T = 14.0
FIGHT = Fight("hello2", "Hello, World 2 (O12S)", 805, 0x247F, "Omega", T + 48.0, auto=0, hp=60.0, start=(0, 0), begin=15.0, bugs=BUGS)


def pull(p):
    F = p.F; p.E(0.02, "weather", id=78, d=0.0)      # the zone starts on 77, its other form's sky; 78 is the likeliest for this one (not confirmed)
    F.info(13168, "Critical Overflow Bug", 135, circle(20, Centre="caster")); F.info(13167, "Critical Synchronization Bug", 190, circle(5, Centre="caster"), Split=True)
    F.info(13169, "Critical Underflow Bug", 0, circle(5, Centre="caster")); F.info(13170, "Latent Defect", 0, SINGLE); F.info(13172, "Cascading Latent Defect", 0, circle(100, Centre="caster"))
    # A tank has Overflow and the other a Latent Defect; a healer a Latent Defect and the other Underflow; two of the
    # damage dealers Synchronization, short and long, one a Latent Defect and one nothing at all.
    (o, l1), (l2, u), (s1, s2, l3, n) = p.mix(TANKS), p.mix(HEALS), p.mix(DPS); L = [l1, l2, l3]
    p.raid(T, 13166, 6.0, 330, "Hello, World"); p.mark(T - 8, "Hello, World 2")
    for who, bug, d in [(o, OVER, 8.0), (s1, SYNC, 8.0), (s2, SYNC, 13.0), (u, UNDER, 15.1)] + [(s, LATENT, 10.0) for s in L]: p.status(T + 0.1, who, bug, d)
    # Where each has to be, and by when; they hold it, and leave for the next at the last moment (drifting back to the
    # boss in between would pass Underflow around).
    S = {s: [] for s in ALL}
    def at_(t, where, until=None):
        for s, xz in where.items(): S[s].append((T + t, T + (until or t + 0.3), xz))
    at_(-0.5, {s: at(CLOCK[s], 11.0) for s in ALL}, 0.6)
    # First Overflow south, on the three with a Latent Defect; the short stack north, with whoever has nothing.
    at_(7.6, {o: (0, 15), l1: (-2, 16.5), l2: (2, 16.5), l3: (0, 18), s1: (-5, -16.5), n: (-4, -17.5), s2: (9, -14)}, 8.3)
    # Whoever has Underflow steps clear first, out of the first Overflow and out of everyone's way.
    lines = [(S[s][0][2], S[s][1][2]) for s in ALL if s != u]
    def gap(q, a, b): f = max(0, min(1, ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / math.dist(a, b) ** 2)); return math.dist(q, (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
    at_(4.2, {u: max(((x, z) for x in range(-17, 18) for z in range(-17, -1) if math.hypot(x, z) < 18 and math.dist((x, z), (0, 15)) > 20.5 and math.dist((x, z), (0.4, 3)) < 17 and math.dist((x, z), (-5, -16.5)) > 5.5 and min(gap(S[s][0][2], S[u][0][2], (x, z)) for s in ALL if s != u) > 2), key=lambda q: min(gap(q, *l) for l in lines))}, 8.3)
    # Underflow goes to whoever had Overflow. The long stack: shared with the one the short one came from.
    at_(11.2, {u: (0.4, 3), o: (-0.4, 3)}, 11.5)
    at_(12.6, {s1: (9.6, -14.6)}, 13.3); at_(12.6, {s2: (9, -14)}, 13.3)
    # Three Overflows, to the edges; the last stack north; Underflow runs out alone, then its holder takes the east one.
    at_(14.6, {u: (10, -4)}, 16.6)
    at_(15.6, {l1: (18, 0), l2: (-18, 0), l3: (0, 18), n: (5.5, -17.2), s2: (6.3, -16.8), s1: (0, -17.7), o: (-5.6, -17)}, 16.5)
    # The three without a ward against Overflow all take Underflow now, so that it runs out after the towers.
    at_(18.6, {o: (0, -14), s1: (0, -14.8), s2: (0.8, -14), n: (0.2, -13.2)}, 19.0)
    at_(23.6, {u: (19, 0), s1: (-3, -9), n: (-4, -2), s2: (-15, -3), o: (-7, -17), l1: (0, 16), l2: (-3, 16.5), l3: (3, 16.5)}, 24.4)
    at_(25.9, {o: (-7, -17)}, 26.5)
    p.raid(T + 27.3, 13182, 5.0, 200, "Critical Error")
    # Towers: whoever has Underflow, and only them; it takes the Cascading Latent Defect with it.
    for s, x in ((s1, 14), (n, 0), (s2, -14)): p.tower(T + 30.3, 13171, x, 0, 6.0, [s], s=7.0, name="Cascading Latent Defect", base=60, fail=2000)
    at_(29.8, {s1: (15, 0), n: (0, 0), s2: (-15, 0), o: (-7, 9), u: (8, 12)}, 30.6)
    # And the last three Overflows, to the edges again, the others away from them in the south.
    at_(33.9, {s1: (18.8, 0), s2: (-18.8, 0), n: (0, -18.8)}, 35.8); at_(34.8, {s: at(a, 17.8) for s, a in zip([o, u] + L, (190, 170, 180, 185, 175))}, 35.8)
    for s, legs in S.items():
        for i, (by, until, xz) in enumerate(legs):
            if i + 1 < len(legs):
                nby, _, nxz = legs[i + 1]; until = max(until, nby - math.dist(xz, nxz) / 6.0 - 0.3)
            p.go(by, {s: xz}, until, exact=True)
    p.paths = S; p.roles = dict(O=o, U=u, S1=s1, S2=s2, N=n, L1=l1, L2=l2, L3=l3)
    p.raid(T + 43.5, 13141, 0, 280, "Ion Efflux"); p.mark(T + 23, "Towers")
