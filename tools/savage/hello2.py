"""Hello, World 2: the second one of Omega's last form (O12S), on its own.

The bugs are the plugin's own rules here (BUGS), not a script of who gets hit: whoever an Overflow catches has it next,
whoever touches Underflow has it too. The times are the duty's: everything follows from who starts with what and for
how long. Only the spots the bots use are written."""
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
    F = p.F
    F.info(13168, "Critical Overflow Bug", 240, circle(20, Centre="caster")); F.info(13167, "Critical Synchronization Bug", 520, circle(5, Centre="caster"), Split=True)
    F.info(13169, "Critical Underflow Bug", 0, circle(5, Centre="caster")); F.info(13170, "Latent Defect", 0, SINGLE); F.info(13172, "Cascading Latent Defect", 0, circle(100, Centre="caster"))
    # A tank has Overflow and the other a Latent Defect; a healer a Latent Defect and the other Underflow; two of the
    # damage dealers Synchronization, short and long, one a Latent Defect and one nothing at all.
    (o, l1), (l2, u), (s1, s2, l3, n) = p.mix(TANKS), p.mix(HEALS), p.mix(DPS); L = [l1, l2, l3]
    p.clock(T, 10.0, until=T + 1.0); p.raid(T, 13166, 6.0, 330, "Hello, World"); p.mark(T - 8, "Hello, World 2")
    for who, bug, d in [(o, OVER, 8.0), (s1, SYNC, 8.0), (s2, SYNC, 13.0), (u, UNDER, 15.1)] + [(s, LATENT, 10.0) for s in L]: p.status(T + 0.1, who, bug, d)
    def at_(t, where, until=None): p.go(T + t, where, T + (until or t + 0.3), exact=True)
    # First Overflow south, on the three with a Latent Defect; the short stack north, with whoever has nothing.
    at_(7.6, {o: (0, 15), l1: (-2, 16.5), l2: (2, 16.5), l3: (0, 18), s1: (-5, -16.5), n: (-4, -17.5), s2: (9, -14), u: (0, -8)}, 8.3)
    # Underflow goes to whoever had Overflow. The long stack: shared with the one the short one came from.
    at_(10.6, {u: (0.4, 3), o: (-0.4, 3)}, 10.9)
    at_(12.6, {s1: (9.6, -14.6), s2: (9, -14)}, 13.3)
    # Three Overflows, to the edges; the last stack north; Underflow runs out alone, then its holder takes the east one.
    at_(14.6, {u: (10, -4)}, 16.6)
    at_(15.8, {l1: (18, 0), l2: (-18, 0), l3: (0, 18), n: (-5, -16.5), s2: (-4, -17.3), s1: (1.5, -17), o: (6.5, -17.3)}, 16.4)
    # The three without a ward against Overflow all take Underflow now, so that it runs out after the towers.
    at_(18.6, {o: (0, -14), s1: (0.7, -14), s2: (-0.7, -14), n: (0, -13.3)}, 19.0)
    at_(23.6, {u: (19, 0), s1: (-3, -11), n: (-4, -2), s2: (-15, -3), o: (-9.5, -16), l1: (-8, 14), l2: (-10.5, 13), l3: (-9.5, 15.5)}, 24.4)
    p.raid(T + 27.3, 13182, 5.0, 250, "Critical Error")
    at_(27.0, {l1: (-7, -2.5), l2: (-7.3, -0.5), l3: (-7, 1.5)}, 27.3)
    # Towers: whoever has Underflow, and only them; it takes the Cascading Latent Defect with it.
    for s, x in ((s1, 14), (n, 0), (s2, -14)): p.tower(T + 30.3, 13171, x, 0, 6.0, [s], s=7.0, name="Cascading Latent Defect", base=60, fail=2000)
    at_(29.8, {s1: (15, 0), n: (0, 1.5), s2: (-15, 0), o: (0, -17), u: (3, -17.5)}, 30.5)
    at_(31.2, {l1: (-2, -18), l2: (-4, -17), l3: (1.5, -18.5)}, 32.0)
    # And the last three Overflows, to the edges again.
    at_(33.0, {s1: (18.8, 0), s2: (-18.8, 0), n: (0, 18.8)}, 35.8); at_(34.8, {s: at(a, 17.8) for s, a in zip([o, u] + L, (0, 7, -7, -14, 14))}, 35.8)
    p.raid(T + 43.5, 13141, 0, 380, "Ion Efflux"); p.mark(T + 23, "Towers")
