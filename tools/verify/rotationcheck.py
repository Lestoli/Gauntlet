"""Scores the bots' rotations: what each one pressed in a headless run (Gauntlet.Harness, "use" events) against
the logged top-parse rotation it plays (AnoMech/Gauntlet/Rotations/rotations.json), plus the game's own rules
for every job (an action's recast, the global cooldown).

    rotationcheck.py <trace.json> [--rotations rotations.json] [--data <datamined csv dir>] [--out report.md] [--json s.json]

Per job, against the log:
  - missing:   a press in the log the bot never made (in the stretch the run covered)
  - extra:     a press the bot made that the log never has
  - late:      matched presses more than 1.5s off the log's clock
  - no damage: a press with a potency that dealt nothing in the sim, or one whose tooltip says it hits
               but whose potency the plugin reads as under 50 (a table by steps or stacks it misread)
Per job, against the game:
  - slower:    a step between two matched presses taking 0.75s+ longer than the log's (a stall, a clipped GCD)
  - too soon:  a button pressed k+1 times closer together than the log ever does (recasts, charges)
Score: missing/extra/no damage/too soon x10, late/slower x3. 0 means every bot plays its log like the log.

A run against the training boss alone (--fight none) has no mechanics, so every item there is the bots'
or the rotation file's fault, not a fight's.
"""
import json, csv, sys, os, argparse, difflib, statistics
from collections import defaultdict, Counter

JOBS = {19: "PLD", 20: "MNK", 21: "WAR", 22: "DRG", 23: "BRD", 24: "WHM", 25: "BLM", 27: "SMN", 28: "SCH", 30: "NIN",
        31: "MCH", 32: "DRK", 33: "AST", 34: "SAM", 35: "RDM", 37: "GNB", 38: "DNC", 39: "RPR", 40: "SGE", 41: "VPR", 42: "PCT"}

LATER = {2878, 16501, 16472, 36992, 7427, 25831, 25838, 25839, 25840}


def load_actions(data):
    rows = {}
    path = os.path.join(data, "Action.csv")
    with open(path, encoding="utf-8-sig") as f:
        r = csv.reader(f)
        head = next(r)
        col = {h: i for i, h in enumerate(head)}
        for row in r:
            if not row or not row[0].isdigit(): continue
            g = lambda c: row[col[c]] if c in col and col[c] < len(row) else ""
            rows[int(row[0])] = {"name": g("Name"), "cat": int(g("ActionCategory") or 0), "recast": int(g("Recast100ms") or 0) / 10.0,
                                 "cast": int(g("Cast100ms") or 0) / 10.0, "charges": int(g("MaxCharges") or 0), "group": int(g("CooldownGroup") or 0)}
    return rows


def check(trace, rotations, actions):
    kit = trace.get("Kit", {})
    jobs = {s: j for s, j in trace.get("Jobs", {}).items()}
    uses = defaultdict(list)
    for seg in trace["Segments"]:
        for v in seg["Variants"]:
            presses = defaultdict(list)
            for e in v["Events"]:
                if e.get("k") == "press": presses[(e["who"], e["id"])].append(e["t"])
                # auto-attacks (7, 8) are not pressed: left out of the rotation
                if e.get("k") == "use" and e["id"] not in (7, 8):
                    # A log's cast is when it went off (the end of a spell's cast), so the bot's is too.
                    uses[e["who"]].append((e["t"], e["id"], e.get("dmg", 0)))
    report = {}
    for seat, job in sorted(jobs.items()):
        name = JOBS.get(job, str(job))
        mine = sorted(uses.get(seat, []))
        ref = sorted((p[0], p[1]) for p in rotations.get(str(job)) or [])   # (a third value is what the gauge made it worth)
        items = []
        if not mine:
            items.append((10, f"pressed nothing"))
        if ref and mine:
            # Mitigation and defensive buttons the bots keep for what is coming (BotRotation's Reserved),
            # not for when the log's fight needed them: left out of the match.
            left = {int(i) for i, k in kit.get(str(job), {}).items() if k["LeftOut"]}
            ref = [(t, i) for t, i in ref if i not in left]
            mine = [m for m in mine if m[1] not in left]
            # The run's clock and the log's: lined up by the typical gap between the same presses in both
            # (the first press alone is off by an opener spell's cast).
            first = difflib.SequenceMatcher(a=[i for _, i in ref], b=[i for _, i, _ in mine], autojunk=False)
            gaps = [mine[b + k][0] - ref[a + k][0] for a, b, n in first.get_matching_blocks() for k in range(n)]
            offset = statistics.median(gaps) if gaps else mine[0][0] - ref[0][0]
            # The bots go back to the two-minute mark two minutes after it (BotRotation): the log is only followed until then.
            restart = next((t for t, _ in ref if t >= 120.0), ref[-1][0])
            end = min(ref[-1][0], mine[-1][0] - offset, restart + 120.0) - 2.0
            mine = [m for m in mine if m[0] - offset <= end]
            ref_in = [(t, i) for t, i in ref if t <= end]
            a = [i for _, i in ref_in]
            b = [i for _, i, _ in mine]
            sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
            lags = []
            missing, extra = [], []
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == "equal":
                    for k in range(i2 - i1):
                        lags.append(((mine[j1 + k][0] - offset) - ref_in[i1 + k][0], ref_in[i1 + k]))
                if tag in ("delete", "replace"): missing += ref_in[i1:i2]
                if tag in ("insert", "replace"): extra += [(t - offset, i) for t, i, _ in mine[j1:j2]]
            # Two presses swapped (a weave a moment before or after its GCD) read as a missing one and an
            # extra one of the same button close by: that is timing, not a wrong press.
            for m in list(missing):
                # (an opener spell can land up to its cast late: the training boss has no countdown to precast in)
                tol = max(2.0, actions.get(m[1], {}).get("cast", 0) + 0.5) if m[0] < 1.0 else 2.0
                near = [x for x in extra if x[1] == m[1] and abs(x[0] - m[0]) <= tol]
                if near:
                    missing.remove(m); extra.remove(min(near, key=lambda x: abs(x[0] - m[0])))
            # and the edge of the stretch compared, where either side may stop a press short
            for t, i in missing:
                if t <= end - 1.5: items.append((10, f"missing {actions.get(i, {}).get('name', i)} ({i}) at {t:.1f}s"))
            for t, i in extra:
                if t <= end - 1.5: items.append((10, f"extra {actions.get(i, {}).get('name', i)} ({i}) at {t:.1f}s"))
            # Drift: each step between two matched presses taking longer than the log's (a stall, a GCD
            # clipped by a weave); and the lag it adds up to.
            for (l0, r0), (l1, r1) in zip(lags, lags[1:]):
                if l1 - l0 > 0.75:
                    items.append((3, f"{l1 - l0:.1f}s slower than the log from {actions.get(r0[1], {}).get('name', r0[1])} ({r0[0]:.1f}s) to {actions.get(r1[1], {}).get('name', r1[1])}"))
            worst = max((abs(l) for l, _ in lags), default=0.0)
            if worst > 1.5:
                at = next(r for l, r in lags if abs(l) == worst)
                items.append((3, f"{worst:.1f}s off the log's clock at worst ({actions.get(at[1], {}).get('name', at[1])}, {at[0]:.1f}s)"))
            dmg_by = defaultdict(int)
            for _, i, d in mine: dmg_by[i] += d
        # Recasts: Action.csv's recast and charges are the base ones, before traits (more charges) and the
        # job's own reductions (Heat Blast on Double Check, Fell Cleave on Infuriate), so the log is the
        # rule: no k+1 presses of a button closer together than the log ever has them (k = 1..3, which
        # covers charges).
        if ref:
            log_at = defaultdict(list)
            for t, i, *_ in rotations.get(str(job), []): log_at[i].append(t)
            bot_at = defaultdict(list)
            for t, i, _ in mine: bot_at[i].append(t)
            for i, ts in bot_at.items():
                row = actions.get(i, {})
                if row.get("cat") in (2, 3) or row.get("recast", 0) < 5 or len(log_at.get(i, [])) < 2: continue
                lt = log_at[i]
                for k in (1, 2, 3):
                    if len(lt) <= k: break
                    tightest = min(lt[n] - lt[n - k] for n in range(k, len(lt)))
                    for n in range(k, len(ts)):
                        if ts[n] - ts[n - k] < tightest - 0.6:
                            items.append((10, f"{row['name']} pressed {k + 1} times in {ts[n] - ts[n - k]:.1f}s at {ts[n]:.1f}s; the log never does it in under {tightest:.1f}s"))
                            break
        # a damaging button that dealt nothing in the sim
        if mine:
            dealt = defaultdict(int); count = Counter()
            for _, i, d in mine: dealt[i] += d; count[i] += 1
            info = kit.get(str(job), {})
            for i, c in count.items():
                row, k = actions.get(i, {}), info.get(str(i))
                # (a summon's or Wildfire's own damage comes later, under another name)
                if k and k["Potency"] > 0 and dealt[i] == 0 and c >= 2 and i not in LATER:
                    items.append((10, f"{row.get('name', i)} ({i}) dealt no damage in {c} presses"))
                if k and k["TipPotency"] and k["Potency"] < 50 and not k["LeftOut"] and not k.get("Ticks"):
                    items.append((10, f"{row.get('name', i)} ({i}): its tooltip says it hits, the plugin reads a potency of {k['Potency']}"))
        total = sum(d for _, _, d in mine)
        secs = (mine[-1][0] - mine[0][0]) if len(mine) > 1 else 0
        report[seat] = {"job": name, "items": items, "presses": len(mine), "dps": round(total / secs) if secs > 0 else 0}
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--rotations", default=os.path.join(here, "..", "..", "AnoMech", "Gauntlet", "Rotations", "rotations.json"))
    ap.add_argument("--data", default=os.environ.get("GAUNTLET_DATAMINE", "datamine"))
    ap.add_argument("--out"); ap.add_argument("--json")
    a = ap.parse_args()
    report = check(json.load(open(a.trace)), json.load(open(a.rotations)), load_actions(a.data))
    score = sum(w for r in report.values() for w, _ in r["items"])
    lines = [f"# Rotation check\n\nScore {score} (0: every bot plays its logged rotation as the log does, within the game's rules).\n"]
    for seat, r in report.items():
        lines.append(f"## {seat} {r['job']}: {r['presses']} presses, {r['dps']:,} damage a second, {sum(w for w, _ in r['items'])} points\n")
        for w, text in r["items"][:40]: lines.append(f"- {'WRONG' if w >= 10 else 'off'}: {text}")
        if len(r["items"]) > 40: lines.append(f"- ... and {len(r['items']) - 40} more")
        lines.append("")
    text = "\n".join(lines)
    if a.out: open(a.out, "w").write(text)
    else: print(text)
    if a.json: json.dump({"score": score, "seats": {s: {"job": r["job"], "points": sum(w for w, _ in r["items"])} for s, r in report.items()}}, open(a.json, "w"))
    print(f"score {score}", file=sys.stderr)


if __name__ == "__main__":
    main()
