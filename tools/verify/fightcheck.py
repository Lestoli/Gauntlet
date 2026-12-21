"""Scores a fight against the real one.

    fightcheck.py ref   <recorded replay.json> <out ref.json>        # keep only what the check compares
    fightcheck.py check <ref.json> <candidate.json> [--config c.json] [--out report.md] [--json score.json]

The candidate is anything in the replay file's event format: a written fight's rolled pulls (Replays/<key>.json),
or a trace the simulator wrote while a fight was played (Gauntlet's "Write fight trace" setting, or the headless
harness). Every pull of every stretch is compared with every recorded pull of the same stretch.

What is compared, and what is deliberately not:
  - compared: which enemy casts and actions go off, when, from what kind of actor, cast lengths; statuses (who by
    role, how many, how long); head markers; tethers; map effects; arena object states; boss lines; targetable flips
  - not compared: where anyone stood or walked, the boss's position, or where an attack was placed. The recordings
    say how a mechanic works and when it goes off, not how a fight should be played out.

Recorded pulls differ from each other (random spells, random targets), so the reference is a list of "slots": a
kind of event at roughly the same time in the recordings, with how often it was there, when (earliest, middle,
latest) and what it looked like each time. A candidate event matches the nearest slot of its kind.
"""
import json, sys, statistics, argparse
from collections import defaultdict, Counter

SEATS_ALL = ("T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4", "MT", "OT")
MECH_KINDS = {"cast", "act", "status", "icon", "tether", "map", "say", "tg", "octl", "ctl", "obj", "pop"}
BURST_GAP = 1.0          # events of one kind closer than this are one burst (eight debuffs at once)
SLOT_TOL = 2.5           # how far apart in time one slot's recorded bursts may be


def role(seat):
    if not seat: return "?"
    if seat in ("MT", "OT") or seat.startswith("T"): return "T"
    if seat.startswith("H"): return "H"
    if seat.startswith("D"): return "D"
    return "?"


def actor_kind(variant, a):
    """An actor's kind: its base id (and hidden flag), never its entity id, which differs per pull."""
    if a is None: return None
    info = variant.get("Actors", {}).get(a)
    if info: return f"{info.get('Base', 0)}{'h' if info.get('Hidden') else ''}"
    if ":O" in a: return "obj"
    if ":P" in a: return "player-obj"
    return "?"


def mech_events(variant, actions, cfg):
    """The events of one pull that the check compares, as (t, key, attrs)."""
    ign_s, ign_a = set(cfg.get("IgnoreStatuses", [])), set(cfg.get("IgnoreActions", []))
    out = []
    for e in variant["Events"]:
        k = e.get("k")
        if k not in MECH_KINDS: continue
        t = e["t"]
        if k in ("cast", "act"):
            aid = e.get("id", 0)
            info = actions.get(str(aid), {})
            if info.get("Auto") or aid in ign_a: continue
            key = (k, aid)
            attrs = {"from": actor_kind(variant, e.get("a"))}
            if k == "cast": attrs["s"] = round(e.get("s", 0), 2)
            if k == "act":
                attrs["targeted"] = e.get("on") not in (None, "") and not str(e.get("on", "")).startswith(("0.", "1.", "2."))
                for g in e.get("gives") or []:   # a written fight's hit hands out its statuses itself
                    if g[1] not in ign_s:
                        out.append((t, ("status", g[1]), {"who": g[0], "d": round(g[2], 1)}))
            out.append((t, key, attrs))
            # Who it hit: compared like a status (how many, which roles), so a cleave turned onto the party
            # shows even where it hands out nothing and kills nobody.
            # An attack the game only lets its user aim at itself, drawn on a player: it looks as if it came from them.
            if k == "act" and e.get("selfonly") and e.get("drawn") in SEATS_ALL:
                out.append((t, ("drawn on a player, not its caster:", aid), {"who": e["drawn"]}))
            if k == "act":
                for w in e.get("hits") or []:
                    out.append((t, ("hit", aid), {"who": w}))
        elif k == "status":
            if e.get("id") in ign_s: continue
            out.append((t, ("status", e["id"]), {"who": e.get("who"), "d": round(e.get("d", 0), 1)}))
        elif k == "icon":
            out.append((t, ("icon", e["id"]), {"who": e.get("who")}))
        elif k == "tether":
            out.append((t, ("tether", e["id"]), {"who": e.get("b"), "from": actor_kind(variant, e.get("a")), "d": round(e.get("d", 0), 1)}))
        elif k == "map":
            out.append((t, ("map", f"{e.get('i')}={e.get('val')}"), {}))
        elif k == "say":
            out.append((t, ("say", e.get("id") or e.get("text")), {}))
        elif k == "tg":
            out.append((t, ("tg", f"{actor_kind(variant, e.get('a'))}={e.get('v')}"), {}))
        elif k == "octl":
            out.append((t, ("octl", f"{e.get('c')}:{e.get('p')}"), {}))
        elif k == "ctl":
            out.append((t, ("ctl", f"{actor_kind(variant, e.get('a'))}:{e.get('c')}"), {}))
        elif k == "obj":
            out.append((t, ("obj", e.get("id")), {}))
        elif k == "pop":
            out.append((t, ("pop", e.get("id")), {}))
    ign_k = set(cfg.get("IgnoreKeys", []))
    out = [x for x in out if f"{x[1][0]} {x[1][1]}" not in ign_k]
    out.sort(key=lambda x: x[0])
    return out


def bursts(events):
    """Groups a pull's events by key into bursts: {key: [burst]}; a burst is t, n, roles, attrs."""
    by = defaultdict(list)
    for t, key, a in events: by[key].append((t, a))
    out = {}
    for key, evs in by.items():
        bs = []
        for t, a in evs:
            if bs and t - bs[-1]["last"] <= BURST_GAP:
                b = bs[-1]
            else:
                b = {"t": t, "last": t, "items": []}
                bs.append(b)
            b["last"] = t
            b["items"].append(a)
        for b in bs:
            items = b.pop("items")
            b["n"] = len(items)
            whos = [i.get("who") for i in items if i.get("who")]
            b["roles"] = "".join(sorted(role(w) for w in whos)) if whos else ""
            b["d"] = statistics.median([i["d"] for i in items if "d" in i]) if any("d" in i for i in items) else None
            b["s"] = items[0].get("s")
            b["from"] = items[0].get("from")
        out[key] = bs
    return out


def make_slots(pulls_bursts, npulls):
    """The reference timeline: {key: [slot]}."""
    allb = defaultdict(list)
    for pi, pb in enumerate(pulls_bursts):
        for key, bs in pb.items():
            for b in bs: allb[key].append((b["t"], pi, b))
    slots = {}
    for key, items in allb.items():
        items.sort(key=lambda x: x[0])
        ss = []
        for t, pi, b in items:
            target = None
            for s in reversed(ss):
                if t - s["t"][0] > SLOT_TOL: break
                if pi not in s["pulls"]: target = s; break
            if target is None:
                target = {"t": [], "pulls": set(), "b": []}
                ss.append(target)
            target["t"].append(t); target["pulls"].add(pi); target["b"].append(b)
        for s in ss:
            s["mid"] = statistics.median(s["t"])
            s["lo"], s["hi"] = min(s["t"]), max(s["t"])
            s["seen"] = len(s["pulls"]) / npulls
        slots[key] = ss
    return slots


def family(key):
    """Keys that stand for the same thing in a different place: a map effect's state at any index (which
    tower lights is rolled, and the recordings have seen only some of the rolls)."""
    if key[0] == "map": return ("map", "*=" + str(key[1]).split("=")[1])
    if key[0] == "obj" and key[1] in TRINE_KINDS: return ("obj", "trine")
    return key


# Objects that are one of two kinds at random (DMU's trines point one way or the other).
TRINE_KINDS = {2015154, 2015155}


def alternatives(slots, npulls):
    """Events the fight picks between at random at the same moment (Future's End or Past's End, which towers
    light, which trine kind): slots of one kind, near in time, none always there. Returns a list of groups:
    {"kind", "keys", "lo", "hi", "counts": (min, max) of how many of them a pull had, "members": set of (key, slot index)}."""
    loose = []
    for key, ss in slots.items():
        for si, sl in enumerate(ss):
            if sl["seen"] < 0.95: loose.append((sl["mid"], key, si, sl))
    groups = []
    for kind in {k[0] for _, k, _, _ in loose}:
        items = sorted((x for x in loose if x[1][0] == kind), key=lambda x: x[0])
        cur = []
        for it in items:
            if cur and it[0] - cur[-1][0] > 1.2:
                groups.append(cur); cur = []
            cur.append(it)
        if cur: groups.append(cur)
    out = []
    for g in groups:
        if len({k for _, k, _, _ in g}) < 2: continue
        per = [0] * npulls
        for _, _, _, sl in g:
            for p in sl["pulls"]: per[p] += 1
        if sum(1 for x in per if x > 0) < 0.9 * npulls: continue
        out.append({"kind": g[0][1][0], "keys": {k for _, k, _, _ in g}, "lo": min(sl["lo"] for *_, sl in g), "hi": max(sl["hi"] for *_, sl in g),
                    "counts": (min(per), max(per)), "members": {(k, si) for _, k, si, _ in g}})
    return out


def name_of(key, actions, names):
    k, i = key
    if k in ("cast", "act"):
        n = actions.get(str(i), {}).get("Name") or names.get(f"action:{i}")
        return f"{k} {i} {n or ''}".strip()
    if k == "status":
        return f"status {i} {names.get(f'status:{i}', '')}".strip()
    return f"{k} {i}"


def check_pull(cand_b, slots, actions, names, alts=(), rolled=frozenset()):
    """Issues for one candidate pull: list of (severity, t, key, text). Severity 3 = wrong, 2 = off, 1 = note."""
    issues = []
    used = defaultdict(set)
    in_alt = defaultdict(int)
    def alt_for(key, t):
        for gi, g in enumerate(alts):
            if g["kind"] == key[0] and (key in g["keys"] or family(key) in {family(k) for k in g["keys"]}) and g["lo"] - 1.5 <= t <= g["hi"] + 1.5: return gi
        return None
    for key, bs in cand_b.items():
        ss = slots.get(key)
        nm = name_of(key, actions, names)
        if not ss:
            for b in bs:
                issues.append((3, b["t"], key, f"{nm}: never happens in the real fight"))
            continue
        for b in bs:
            best, bd = None, 1e9
            for si, s in enumerate(ss):
                if si in used[key]: continue
                tol = max(1.5, (s["hi"] - s["lo"]) / 2 + 1.5)
                d = abs(b["t"] - s["mid"])
                if d <= tol and d < bd: best, bd = si, d
            if best is not None:
                for gi, g in enumerate(alts):
                    if (key, best) in g["members"]: in_alt[gi] += 1
            gi = alt_for(key, b["t"]) if best is None else None
            if gi is not None:
                # one of the things the fight picks between here: right if it is one of them, at their time
                in_alt[gi] += 1
                g = alts[gi]
                if b["t"] < g["lo"] - 0.4 or b["t"] > g["hi"] + 0.4:
                    issues.append((2, b["t"], key, f"{nm}: at {b['t']:.2f}s, real {g['lo']:.2f}-{g['hi']:.2f}s"))
                continue
            if best is None:
                near = min(ss, key=lambda s: abs(s["mid"] - b["t"]))
                issues.append((3, b["t"], key, f"{nm}: at {b['t']:.1f}s, but the real fight has it at "
                                               + ", ".join(f"{s['mid']:.1f}" for s in ss[:8]) + (" ..." if len(ss) > 8 else "")))
                continue
            used[key].add(best)
            s = ss[best]
            # timing: inside what the recordings did, give or take a little (for a rolled form, the timings of
            # every form of it at that moment: a tower seen lit at one index only once)
            lo, hi = s["lo"], s["hi"]
            if family(key) != key:
                for k2, ss2 in slots.items():
                    if family(k2) == family(key):
                        for s2 in ss2:
                            if abs(s2["mid"] - s["mid"]) < 1.5: lo, hi = min(lo, s2["lo"]), max(hi, s2["hi"])
            if b["t"] < lo - 0.4 or b["t"] > hi + 0.4:
                issues.append((2, b["t"], key, f"{nm}: at {b['t']:.2f}s, real {s['lo']:.2f}-{s['hi']:.2f}s (middle {s['mid']:.2f})"))
            ref = s["b"]
            if key[0] == "cast" and b["s"] is not None:
                rs = Counter(x["s"] for x in ref).most_common(1)[0][0]
                if rs is not None and abs(b["s"] - rs) > 0.15:
                    issues.append((3, b["t"], key, f"{nm}: cast {b['s']}s, real {rs}s"))
            if b["from"] and all(x["from"] for x in ref):
                rf = {x["from"] for x in ref}
                if b["from"] not in rf and b["from"] not in ("?",):
                    issues.append((1, b["t"], key, f"{nm}: comes from actor {b['from']}, real from {', '.join(sorted(rf))}"))
            if key[0] in ("status", "icon", "tether", "hit") and key[1] not in rolled:
                rn = {x["n"] for x in ref}
                if b["n"] not in rn:
                    issues.append((3, b["t"], key, f"{nm}: on {b['n']} players, real {'/'.join(map(str, sorted(rn)))}"))
                rr = {x["roles"] for x in ref if x["roles"]}
                if b["roles"] and rr and b["roles"] not in rr and b["n"] in rn:
                    issues.append((3, b["t"], key, f"{nm}: on roles {b['roles']}, real {' or '.join(sorted(rr))}"))
                rd = [x["d"] for x in ref if x["d"] is not None]
                if b["d"] is not None and rd and key[0] != "icon":
                    md = statistics.median(rd)
                    # some durations are rolled (one of two timers): any length the recordings had is right
                    if all(abs(b["d"] - x) > 0.6 for x in rd):
                        issues.append((3, b["t"], key, f"{nm}: lasts {b['d']}s, real {md}s"))
    for gi, g in enumerate(alts):
        lo, hi = g["counts"]
        if all(k[1] in rolled for k in g["keys"]): continue
        if not lo <= in_alt[gi] <= hi:
            names_ = ", ".join(sorted(name_of(k, actions, names) for k in g["keys"]))[:120]
            issues.append((3, g["lo"], (g["kind"], "alt"), f"{g['kind']} at {g['lo']:.1f}-{g['hi']:.1f}s: {in_alt[gi]} of [{names_}], real {lo}-{hi}"))
    # what the real fight always does and this pull doesn't
    alt_members = {m for g in alts for m in g["members"]}
    for key, ss in slots.items():
        nm = name_of(key, actions, names)
        for si, s in enumerate(ss):
            if si in used[key] or s["seen"] < 0.75 or (key, si) in alt_members: continue
            # the same thing in another rolled form (another tower, the other trine) at that moment
            if any(family(k) == family(key) and any(s["lo"] - 0.6 <= b["t"] <= s["hi"] + 0.6 for b in cb)
                   for k, cb in cand_b.items() if k != key): continue
            issues.append((3, s["mid"], key, f"{nm}: missing (real fight has it at {s['mid']:.1f}s in {s['seen']:.0%} of pulls)"))
    return issues


def segment_pulls(replay):
    return {s["Name"]: s["Variants"] for s in replay["Segments"]}


def cmd_ref(src, out):
    d = json.load(open(src, encoding="utf-8-sig"))
    keep = {"Key": d["Key"], "Actions": {k: {"Name": v.get("Name", ""), "Auto": v.get("Auto", False)} for k, v in d.get("Actions", {}).items()},
            "Segments": []}
    for s in d["Segments"]:
        vs = []
        for v in s["Variants"]:
            if str(v.get("Source", "")).startswith("written/"): continue
            vs.append({"Source": v.get("Source"), "Length": v.get("Length"), "Actors": v.get("Actors", {}),
                       "Events": [e for e in v["Events"] if e.get("k") in MECH_KINDS]})
        keep["Segments"].append({"Name": s["Name"], "Variants": vs})
    json.dump(keep, open(out, "w"), separators=(",", ":"))
    print(f"{out}: " + ", ".join(f"{s['Name']} {len(s['Variants'])} pulls" for s in keep["Segments"]))


def cmd_check(ref_path, cand_path, cfg_path, out_md, out_json, only):
    ref = json.load(open(ref_path, encoding="utf-8-sig"))
    cand = json.load(open(cand_path, encoding="utf-8-sig"))
    cfg = json.load(open(cfg_path)) if cfg_path else {}
    actions = dict(ref.get("Actions", {}))
    for k, v in cand.get("Actions", {}).items(): actions.setdefault(k, v)
    names = cfg.get("Names", {})
    rseg, cseg = segment_pulls(ref), segment_pulls(cand)
    lines, total = [], {"wrong": 0, "off": 0, "note": 0, "pulls": 0}
    per_seg = {}
    for sname, cvs in cseg.items():
        if only and sname not in only: continue
        rvs = rseg.get(sname)
        if not rvs:
            lines.append(f"## {sname}\n\nNo recorded pulls to compare with.\n"); continue
        scfg = {**cfg, **cfg.get("Segments", {}).get(sname, {})}
        rb = [bursts(mech_events(v, actions, scfg)) for v in rvs]
        slots = make_slots(rb, len(rb))
        alts = alternatives(slots, len(rb))
        rolled = frozenset(scfg.get("Rolled", []))
        agg = defaultdict(lambda: {"n": 0, "sev": 0, "t": 0.0, "ex": ""})
        for v in cvs:
            iss = check_pull(bursts(mech_events(v, actions, scfg)), slots, actions, names, alts, rolled)
            seen = set()
            for sev, t, key, text in iss:
                # the same problem in many rolls is one problem: keyed by the event and its rough time
                gk = (key, round(t / 3), text.split(":")[1].split(",")[0].strip()[:24] if ":" in text else text)
                if gk in seen: continue
                seen.add(gk)
                a = agg[gk]; a["n"] += 1; a["sev"] = max(a["sev"], sev); a["t"] = t; a["ex"] = text
        n = len(cvs)
        # deaths (only in a trace the simulator wrote): with perfect healing and the usual mitigation,
        # every death is a mechanic the bots or the fight got wrong
        dead = defaultdict(lambda: {"pulls": set(), "seats": Counter(), "t": 0.0})
        for pi, v in enumerate(cvs):
            for e in v["Events"]:
                if e.get("k") != "death": continue
                cause = str(e.get("cause", "?")).split(" (")[0]
                if cause.startswith("_rsv_"): cause = "action " + cause.split("_")[2]
                # from near full health: one hit (or a vulnerability) did it, the fight or the bots are wrong;
                # on top of earlier damage: may only be the damage estimates being high
                lethal = e.get("hp", 100) >= 90
                g = dead[(cause, round(e["t"] / 4), lethal)]
                g["pulls"].add(pi); g["seats"][e.get("who")] += 1; g["t"] = e["t"]; g["hp"] = g.get("hp", []) + [e.get("hp", 100)]
        for (cause, _, lethal), g in dead.items():
            seats = ", ".join(f"{k} x{c}" if c > 1 else k for k, c in g["seats"].most_common())
            what = "DEATH" if lethal else "DEATH (stacked damage, was at %d%% health)" % statistics.median(g["hp"])
            agg[("death", cause, round(g["t"]), lethal)] = {"n": len(g["pulls"]), "sev": 3 if lethal else 1, "t": g["t"],
                                                              "ex": f"{what} {cause}: {seats}"}
        total["pulls"] += n
        items = sorted(agg.values(), key=lambda a: (-a["sev"], a["t"]))
        counts = Counter(a["sev"] for a in items)
        total["wrong"] += counts[3]; total["off"] += counts[2]; total["note"] += counts[1]
        per_seg[sname] = {"wrong": counts[3], "off": counts[2], "note": counts[1], "pulls": n, "recorded": len(rvs)}
        lines.append(f"## {sname}\n\n{n} pulls checked against {len(rvs)} recorded. "
                     f"**{counts[3]} wrong**, {counts[2]} timing off, {counts[1]} notes.\n")
        label = {3: "WRONG", 2: "timing", 1: "note"}
        deaths = sorted((a for a in items if a["ex"].startswith("DEATH")), key=lambda a: a["t"])
        if deaths:
            lines.append(f"**Deaths** with healers that never miss and a party's usual mitigation. From full health, one hit did it: "
                         f"a mechanic gone wrong. Stacked damage may be no more than the damage estimates being high. {len(deaths)} kinds\n")
            for a in deaths: lines.append(f"- `{a['t']:7.2f}` {a['ex']}  _(in {a['n']}/{n} pulls)_")
            lines.append("")
        items = [a for a in items if not a["ex"].startswith("DEATH")]
        for a in sorted(items, key=lambda a: (a["t"], -a["sev"])):
            lines.append(f"- `{a['t']:7.2f}` {label[a['sev']]}: {a['ex']}  _(in {a['n']}/{n} pulls)_")
        lines.append("")
    score = total["wrong"] * 10 + total["off"] * 3 + total["note"]
    head = (f"# Fight check: {cand.get('Key', cand_path)}\n\nScore {score} (0 is a perfect match; wrong x10, timing x3, notes x1). "
            f"{total['wrong']} wrong, {total['off']} timing off, {total['note']} notes.\n")
    text = head + "\n" + "\n".join(lines)
    if out_md: open(out_md, "w", encoding="utf-8").write(text)
    else: print(text)
    if out_json: json.dump({"score": score, **total, "segments": per_seg}, open(out_json, "w"), indent=1)
    print(f"score {score}: {total['wrong']} wrong, {total['off']} timing off, {total['note']} notes", file=sys.stderr)
    return score


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("ref"); r.add_argument("src"); r.add_argument("out")
    c = sub.add_parser("check"); c.add_argument("ref"); c.add_argument("cand")
    c.add_argument("--config"); c.add_argument("--out"); c.add_argument("--json"); c.add_argument("--segment", action="append")
    a = ap.parse_args()
    if a.cmd == "ref": cmd_ref(a.src, a.out)
    else: cmd_check(a.ref, a.cand, a.config, a.out, a.json, a.segment)
