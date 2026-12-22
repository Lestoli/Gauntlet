#!/usr/bin/env python3
"""The four healers played for damage alone, for the job damage test: Rotations/healers.json, in the
logged rotations' own form ([seconds, action id], the moment each goes off). Openers and cooldown order
as current guides give them; from there every damage button on cooldown, the DoT kept up, filler between.
Left out: anything that costs a heal to earn (Afflatus Misery's lilies, Toxikon's Addersting)."""
import json, os

CAST, GCD, END = 1.5, 2.5, 247.0

class Run:
    def __init__(s, filler, dot):
        s.out, s.filler, s.dot, s.cd, s.dot_at = [], filler, dot, {}, -99.0
        s.t = -CAST            # the pull's first spell is cast in the countdown
        s.haste_until = -99.0

    def ready(s, key, at): return s.cd.get(key, -99.0) <= at + 1e-6
    def use(s, key, every, at): s.cd[key] = at + every
    def press(s, at, i): s.out.append([round(max(0.0, at), 2), i])

    def play(s, weave, gcd=None, lightspeed=lambda at: False):
        n = 0
        while s.t < END:
            pace = 0.8 if s.t < s.haste_until else 1.0
            special = gcd(s, s.t, n) if gcd else None
            if special: seq, length = special
            elif n > 0 and s.t - s.dot_at >= 27.6: seq, length = [(0.0, i) for i in s.dot], GCD; s.dot_at = s.t
            else: seq, length = [(CAST, s.filler)], GCD * pace
            if len(seq) == 2: seq = [(0.0, seq[0][1]), (1.0, seq[1][1])]       # Eukrasia, then the dose
            instant = seq[-1][0] < CAST or lightspeed(s.t)
            if instant and len(seq) == 1: seq = [(0.0, seq[0][1])]
            for off, i in seq: s.press(s.t + off * (pace if off == CAST else 1), i)
            last = s.t + seq[-1][0] * pace
            slots = [last + 0.7, last + 1.4] if instant and len(seq) == 1 else [last + 0.15] if len(seq) == 1 else [last + 0.7]
            for at in slots:
                if at + 0.6 > s.t + length + 0.05: continue
                i = weave(s, at, n)
                if i: s.press(at, i)
            s.t += length
            n += 1
        return sorted([e for e in s.out if e[0] <= END - 2], key=lambda e: e[0])

def whm():
    r = Run(25859, [16532])
    r.sacred = 0
    def gcd(s, t, n):
        if n == 0 or t - s.dot_at >= 27.6: return None
        if s.sacred: s.sacred -= 1; return [(0.0, 37009)], GCD * (0.8 if t < s.haste_until else 1)
    def weave(s, at, n):
        if n >= 1 and s.ready("assize", at): s.use("assize", 40, at); return 3571
        if n >= 3 and s.ready("pom", at): s.use("pom", 120, at); s.haste_until = at + 15; s.sacred = 3; return 136
    return r.play(weave, gcd)

def sch():
    r = Run(25865, [16540])
    r.flow, r.impact = 0, False
    def weave(s, at, n):
        if n < 1: return None
        if n >= 2 and s.ready("chain", at): s.use("chain", 120, at); s.impact = True; return 7436
        if s.impact and n >= 7: s.impact = False; return 37012
        if s.flow: s.flow -= 1; return 167
        if s.ready("flow", at): s.use("flow", 60, at); s.flow = 3; return 166
        if s.ready("diss", at): s.use("diss", 180, at); s.flow = 3; return 3587
    return r.play(weave)

def ast():
    r = Run(25871, [16554])
    r.oracle, r.draw, r.light = False, 0, -1.0
    r.hand = [37023, 7444]      # drawn before the pull: the Balance and the Lord
    r.cd["draw"] = 0.0
    def weave(s, at, n):
        if n >= 2 and s.ready("light", at) and at % 120 < 30: s.use("light", 120, at); s.light = at + 15; return 3606
        if n >= 2 and s.ready("div", at): s.use("div", 120, at); s.oracle = True; return 16552
        if s.hand and n >= 2: return s.hand.pop(0)
        if n >= 2 and s.ready("draw", at):
            s.use("draw", 55, at); s.draw += 1
            s.hand = [37026] if s.draw % 2 else [37023, 7444]
            return 37018 if s.draw % 2 else 37017
        if s.oracle: s.oracle = False; return 37029
        if s.ready("star", at): s.use("star", 60, at); return 7439
    return r.play(weave, None, lambda t: t < r.light)

def sge():
    r = Run(24312, [24290, 24314])
    r.charges = [-99.0, -99.0]
    def gcd(s, t, n):
        if n < 3 or t - s.dot_at >= 27.6: return None
        # Two charges, forty seconds each: both early, then whenever one is back.
        full = sorted(s.charges)
        if full[0] <= t:
            s.charges = [full[1], max(full[1], t) + 40]
            return [(0.0, 24313)], GCD
    def weave(s, at, n):
        if n >= 3 and s.ready("psyche", at): s.use("psyche", 60, at); return 37033
    return r.play(weave, gcd)

if __name__ == "__main__":
    here = os.path.join(os.path.dirname(__file__), "..", "AnoMech", "Gauntlet", "Rotations", "healers.json")
    data = {"24": whm(), "28": sch(), "33": ast(), "40": sge()}
    json.dump(data, open(here, "w"), separators=(",", ":"))
    print({k: len(v) for k, v in data.items()})
