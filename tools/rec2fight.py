"""Turns a Gauntlet duty record into a fight the inn simulator replays.

usage: rec2fight.py <config.json>

The config names the recordings, which pull to follow, who sat in which seat, and the fight's name and
territory. Output: the fight file (one phase, script "replay:<key>") and the replay file of timed events.

What comes from the recording and what is estimated:
  - every enemy cast, action, status, head marker, tether, map effect, actor control and model state: as recorded
  - where each seat stood: the position logged each time that player was hit (sparse; bots walk between them)
  - an action's reach and shape: the game's own action data at run time (the replay player reads it), with
    the widest angle and distances at which it was seen to hit, from every pull in every recording, as a floor
  - an action's damage: the largest share of health it was seen to take from an unshielded-looking target,
    divided by ASSUMED_MIT to get back to the raw hit (the recorder sees health lost, not the raw amount)
"""
import json, math, re, sys, statistics
from collections import defaultdict

ASSUMED_MIT = 0.70
ABSORBED_PERCENT = 40.0
PETS = {"Carbuncle", "Eos", "Selene", "Seraph", "Earthly Star", "Solar Bahamut", "Emerald Garuda", "Topaz Titan", "Ruby Ifrit",
        "Emerald Carbuncle", "Topaz Carbuncle", "Ruby Carbuncle", "Demi-Phoenix", "Demi-Bahamut", "Automaton Queen", "Rook Autoturret",
        "Living Shadow", "Esteem", "Bunshin", "Liturgic Bell", "Garuda-Egi", "Titan-Egi", "Ifrit-Egi"}
SKIP_STATUS = {43, 44, 48, 49, 360, 365, 418, 1268}   # weakness, food, the duty's own echo-like buffs, cutscene
TANKS, HEALERS = {19, 21, 32, 37}, {24, 28, 33, 40}

WHO = r'(?:"(?P<{0}n>[^"]*)"(?:#(?P<{0}b>[0-9A-F]+))?/(?P<{0}e>[0-9A-F]+)|\?/(?P<{0}q>[0-9A-F]+)|(?P<{0}none>none))'
def who(m, p):
    if m.group(p + "none") or m.group(p + "q"): return None
    return {"name": m.group(p + "n"), "base": int(m.group(p + "b"), 16) if m.group(p + "b") else 0, "ent": m.group(p + "e")}

LINE = re.compile(r"^\s*(-?[0-9.]+) (.*)$")
R = {
 "present": re.compile(WHO.format("a") + r" job (\d+) lv \d+ hp (\d+)/(\d+) at ([-0-9.]+),([-0-9.]+)"),
 "appears": re.compile(WHO.format("a") + r" (\w+) at ([-0-9.]+),([-0-9.]+) facing (-?\d+) radius ([0-9.]+) targetable (\w+) model (\d+) anim (\d+)/(\d+)(?: flags (\d+) hp (\d+))?"),
 "gone": re.compile(WHO.format("a") + r"$"),
 "moves": re.compile(WHO.format("a") + r" to ([-0-9.]+),([-0-9.]+) facing (-?\d+)"),
 "targetable": re.compile(WHO.format("a") + r" (\w+)$"),
 "cast": re.compile(WHO.format("a") + r' (\d+) "([^"]*)" ([0-9.]+)s at ([-0-9.]+),([-0-9.]+) facing (-?\d+) on ' + WHO.format("b") + r"(?: omen ([0-9.]+))?"),
 "action": re.compile(WHO.format("a") + r' (\d+) "([^"]*)" from ([-0-9.]+),([-0-9.]+) facing (-?\d+) aimed ([-0-9.]+),([-0-9.]+) targets (\d+)'),
 "icon": re.compile(WHO.format("a") + r" (\d+)$"),
 "tether": re.compile(WHO.format("a") + r" id (\d+) to " + WHO.format("b")),
 "tether-": re.compile(WHO.format("a") + r"$"),
 "mapeffect": re.compile(r"index (\d+) .*=> 0x([0-9A-Fa-f]+)"),
 "control": re.compile(WHO.format("a") + r" category (\d+) (\d+) (\d+) (\d+) (\d+)"),
 "state": re.compile(WHO.format("a") + r" model (\d+) anim (\d+)/(\d+)"),
 "status+": re.compile(WHO.format("a") + r' (\d+) "([^"]*)" (-?[0-9.]+)s param (\d+) from ' + WHO.format("b")),
 "status-": re.compile(WHO.format("a") + r' (\d+) "([^"]*)" after'),
 "object": re.compile(r"(\d+) ([0-9A-F]+) at ([-0-9.]+),([-0-9.]+)(?: y ([-0-9.]+) layout ([0-9A-F]+) event ([0-9A-F]+) timeline (\d+) targetable (\d+) rot (\d+))?"),
 "objctl": re.compile(r"([0-9A-F]+) (\d+) category (\d+) (\d+) (\d+) (\d+) (\d+)"),
 "object-": re.compile(r"(\d+) ([0-9A-F]+)"),
 "stands": re.compile(WHO.format("a") + r" at ([-0-9.]+),([-0-9.]+)"),
 "say": re.compile(WHO.format("a") + r' (\w+) (\d+) "(.*)"$'),
 "weather": re.compile(r"(\d+) ([0-9.]+)$"),
 "health": re.compile(WHO.format("a") + r" (\d+)/(\d+)$"),
}
HIT = re.compile(r"^-> " + WHO.format("a") + r": (.*?)(?: \| job (\d+) lv \d+ hp (\d+)/(\d+) shield (\d+)% at ([-0-9.]+),([-0-9.]+).*)?$")

def pulls(path):
    """Yields each pull as a list of (t, kind, match-or-text)."""
    cur = None
    for raw in open(path, encoding="utf-8-sig"):
        m = LINE.match(raw.rstrip("\n"))
        if not m: continue
        t, rest = float(m.group(1)), m.group(2).strip()
        if rest == "combat begins":
            if cur: yield cur
            cur = []; continue
        if rest == "combat ends":
            if cur is not None: cur.append((t, "end", None)); yield cur
            cur = None; continue
        if cur is None: continue
        if rest.startswith("->"):
            h = HIT.match(rest)
            if h and cur and cur[-1][1] == "action": cur[-1][3].append(h)
            continue
        kind, _, body = rest.partition(" ")
        if kind not in R: continue
        mm = R[kind].match(body)
        if not mm: continue
        cur.append((t, kind, mm, []) if kind == "action" else (t, kind, mm))
    if cur: yield cur

def is_enemy(w): return w is not None and w["base"] != 0 and w["name"] not in PETS

def main():
    cfg = json.load(open(sys.argv[1]))
    seats = dict(cfg["Seats"]) if isinstance(cfg["Seats"], dict) else {}      # player name -> seat
    healers = set(cfg.get("Healers", []))

    def seat_up(pull):
        """Who sat where in this pull. Given outright, or worked out: the two largest health pools are
        the tanks, the named healers the healers, the rest damage dealers with the larger pools first."""
        if isinstance(cfg["Seats"], dict): return
        seats.clear()
        people, jobs = {}, {}
        for ev in pull:
            if ev[1] == "present" and ev[2].group("ab") is None:
                people[ev[2].group("an")] = max(int(ev[2].group(8)), int(ev[2].group(7)))
                jobs[ev[2].group("an")] = int(ev[2].group(6))
        for ev in pull:
            if ev[1] == "stands" and ev[2].group("an") not in people: people[ev[2].group("an")] = 0
        order = sorted(people, key=lambda n: (-people[n], n))
        if sum(1 for n in order if jobs.get(n) in TANKS) == 2 and sum(1 for n in order if jobs.get(n) in HEALERS) == 2:
            tanks = [n for n in order if jobs[n] in TANKS]; heals = [n for n in order if jobs.get(n) in HEALERS]
        else:
            tanks = [n for n in order if n not in healers][:2]
            heals = [n for n in order if n in healers][:2]
        rest = [n for n in order if n not in tanks and n not in heals][:4]
        for group, names in (("T", sorted(tanks)), ("H", sorted(heals)), ("D", rest)):
            for i, n in enumerate(names): seats[n] = f"{group}{i + 1}"
    cx, cz = cfg.get("Center", [100.0, 100.0])
    key = cfg["Key"]

    # ---- pass 1, every pull of every recording: what each action was seen to do
    seen = defaultdict(lambda: {"n": 0, "name": "", "share": [], "tank": [], "ang": 0.0, "far": 0.0, "near": 999.0, "counts": [], "casted": 0, "killed": 0, "gives": {}, "absorbed": 0, "devs": [], "devs1": [], "safe": [], "farfirst": 0.0, "hidden": 0, "events": []})
    every = {}
    for path in cfg["Recordings"]:
        for i, pull in enumerate(pulls(path)):
            every[(path, i)] = pull
            seat_up(pull)
            job = {}
            for ev in pull:
                if ev[1] == "present" and ev[2].group("ab") is None: job[ev[2].group("an")] = int(ev[2].group(5 + 0)) if False else None
            where = defaultdict(list)       # player name -> [(t, x, z)] from every hit in this pull
            for ev in pull:
                if ev[1] == "stands":
                    if ev[2].group("an") in seats: where[ev[2].group("an")].append((ev[0], float(ev[2].group(6)), float(ev[2].group(7))))
                    continue
                if ev[1] != "action": continue
                for h in ev[3]:
                    tw = who(h, "a")
                    if tw and tw["base"] == 0 and tw["name"] in seats and h.group(11): where[tw["name"]].append((ev[0], float(h.group(11)), float(h.group(12))))
            for name in where: where[name].sort()
            for ev in pull:
                if ev[1] == "cast" and is_enemy(who(ev[2], "a")): seen[int(ev[2].group(6))]["casted"] += 1
                if ev[1] != "action": continue
                m = ev[2]; a = who(m, "a")
                if not is_enemy(a): continue
                aid = int(m.group(6)); s = seen[aid]; s["n"] += 1; s["name"] = m.group(7)
                fx, fz, facing = float(m.group(8)), float(m.group(9)), float(m.group(10))
                hit_players = 0
                first, struck = None, set()
                ev_hits, ev_safe = [], []
                if a["base"] in set(cfg.get("HelperBases", [0x233C])): s["hidden"] += 1
                for h in ev[3]:
                    tw = who(h, "a")
                    if tw is None or tw["base"] != 0 or tw["name"] not in seats: continue
                    hit_players += 1
                    for st in re.finditer(r'gives (\d+) "', h.group(6)): s["gives"][int(st.group(1))] = 0.0
                    if h.group(7) is None: continue
                    jobid, hp, mx, shield = int(h.group(7)), int(h.group(8)), int(h.group(9)), int(h.group(10))
                    px, pz = float(h.group(11)), float(h.group(12))
                    struck.add(tw["name"])
                    if first is None: first = (px, pz)
                    ev_hits.append((math.hypot(px - fx, pz - fz), abs(((math.degrees(math.atan2(px - fx, -(pz - fz))) % 360) - facing + 180) % 360 - 180), math.hypot(px - first[0], pz - first[1])))
                    s["farfirst"] = max(s["farfirst"], math.hypot(px - first[0], pz - first[1]))
                    d = math.hypot(px - fx, pz - fz)
                    s["far"] = max(s["far"], d); s["near"] = min(s["near"], d)
                    s.setdefault("hitd", [])
                    if d > 0.5:
                        s["hitd"].append(d)
                        bearing = math.degrees(math.atan2(px - fx, -(pz - fz))) % 360
                        s["ang"] = max(s["ang"], abs((bearing - facing + 180) % 360 - 180))
                        s["devs"].append(abs((bearing - facing + 180) % 360 - 180))
                        if (px, pz) != first and math.hypot(first[0] - fx, first[1] - fz) > 0.5:
                            toward = math.degrees(math.atan2(first[0] - fx, -(first[1] - fz))) % 360
                            s["devs1"].append(abs((bearing - toward + 180) % 360 - 180))
                    dm = re.search(r"damage (\d+)", h.group(6))
                    if dm and mx > 0:
                        if int(dm.group(1)) == 0: s["absorbed"] += 1
                        share = int(dm.group(1)) / mx
                        if hp == 0: s["killed"] += 1
                        if share > 0: (s["tank"] if seats.get(tw["name"]) in ("T1", "T2") else s["share"]).append(share)
                # Those known to be standing somewhere at that moment and not caught: outside it.
                for name, samples in where.items():
                    if name in struck: continue
                    near = [p for p in samples if abs(p[0] - ev[0]) <= 0.25]
                    if not near: continue
                    px, pz = min(near, key=lambda p: abs(p[0] - ev[0]))[1:]; d = math.hypot(px - fx, pz - fz)
                    bearing = math.degrees(math.atan2(px - fx, -(pz - fz))) % 360
                    s["safe"].append((d, abs((bearing - facing + 180) % 360 - 180)))
                    ev_safe.append((d, abs((bearing - facing + 180) % 360 - 180), math.hypot(px - first[0], pz - first[1]) if first else 999.0))
                s["counts"].append(hit_players)
                if ev_hits: s["events"].append((ev_hits, ev_safe))

    def percent(shares, killed, auto=False):
        """The raw hit as a share of maximum health. Upper quartile of what it was seen to take (most
        hits land on some barrier, so the middle reads low), over the assumed mitigation; 400 = it
        killed or all but killed nearly a third of those it hit."""
        if not shares: return 0.0
        ordered = sorted(shares)
        if sum(1 for x in ordered if x >= 0.97) / len(ordered) >= 0.3: return 400.0
        if auto: return round(statistics.median(ordered) / 0.8 * 100, 0)
        return round(min(380.0, ordered[min(len(ordered) - 1, int(len(ordered) * 0.75))] / ASSUMED_MIT * 100), 0)

    autos = {aid for aid, s in seen.items() if s["casted"] == 0 and s["n"] >= 20 and s["counts"] and max(s["counts"]) == 1 and s["name"] == ""}

    # ---- pass 2: one stretch of one pull, as timed events
    auras = {int(k): v for k, v in cfg.get("Auras", {}).items()}
    aura_statuses = {v["Status"] for v in auras.values()}
    # The duty's own exit and its like are not part of the fight.
    skip_objects = set(cfg.get("SkipObjects", [])) | {2000139, 2000182}
    positional = set()
    if cfg.get("Rules"):
        positional = {n for n, r in json.load(open(cfg["Rules"])).items() if r.get("Rule")}

    def extra(m):
        """What else the spawn said: height, the layout instance it belongs to, the director, its starting state."""
        if not m.group(5): return {}
        return dict(y=float(m.group(5)), lay=int(m.group(6), 16), ev=int(m.group(7), 16), tl=int(m.group(8)), tgt=int(m.group(9)), rot=int(m.group(10)))

    def convert(chosen, t_from, t_to, opening, tag):
        seat_up(chosen)
        ev_out, actors, lastpos = [], {}, {}
        # How everything already on the field stood when this stretch begins.
        before, objs_before = {}, {}
        for ev in chosen:
            if ev[0] >= t_from: break
            # Only what the arena had from the pull's start (statues, orbs) is still standing in a later
            # stretch; what a mechanic left (puddles, arrows) went with it.
            if ev[1] == "object" and ev[0] <= 1.0: objs_before[ev[2].group(2)] = (int(ev[2].group(1)), float(ev[2].group(3)), float(ev[2].group(4)), extra(ev[2]))
            elif ev[1] == "object-": objs_before.pop(ev[2].group(2), None)
            if ev[1] not in ("present", "appears", "moves", "cast", "action", "targetable", "gone"): continue
            w = who(ev[2], "a")
            if not is_enemy(w): continue
            st = before.setdefault(w["ent"], {"tg": False})
            m = ev[2]
            if ev[1] == "present": st.update(x=float(m.group(9)), z=float(m.group(10)), f=180.0, tg=True)
            elif ev[1] == "appears": st.update(x=float(m.group(7)), z=float(m.group(8)), f=float(m.group(9)), tg=m.group(11) == "True", gone=False)
            elif ev[1] == "moves": st.update(x=float(m.group(6)), z=float(m.group(7)), f=float(m.group(8)))
            elif ev[1] == "cast": st.update(x=float(m.group(9)), z=float(m.group(10)), f=float(m.group(11)))
            elif ev[1] == "action": st.update(x=float(m.group(8)), z=float(m.group(9)), f=float(m.group(10)))
            elif ev[1] == "targetable": st["tg"] = m.group(6) == "True"
            elif ev[1] == "gone": st["gone"] = True
        def E(t, k, **kw): ev_out.append(dict(t=round(max(t, t_from - 1.0) if k in ("put", "spawn") else t, 2), k=k, **kw))
        def seat_of(w): return seats.get(w["name"]) if w and w["base"] == 0 else None
        def ref(w):
            """A seat, an enemy actor key, or None."""
            if w is None: return None
            if w["base"] == 0: return seats.get(w["name"])
            return tag + w["ent"] if is_enemy(w) else None
        HELPER_BASES = set(cfg.get("HelperBases", [0x233C]))
        unplaced = set()
        def actor(w, t, x=None, z=None, f=None):
            """An enemy first heard of mid-fight without having been seen to appear was there from the
            start: it is put in at 0 where it is first known to stand."""
            k = tag + w["ent"]
            if k not in actors:
                actors[k] = {"Base": w["base"], "Name": w["name"], "Hidden": w["base"] in HELPER_BASES, "First": 0.0}
                unplaced.add(k)
            st = before.get(w["ent"])
            if k in unplaced and st is not None and "x" in st and not st.get("gone"):
                unplaced.discard(k)
                E(t_from, "spawn", a=k, x=st["x"], z=st["z"], f=st["f"], tg=st["tg"], hid=actors[k]["Hidden"])
                lastpos[k] = (st["x"], st["z"], st["f"])
            elif k in unplaced and x is not None:
                unplaced.discard(k)
                E(t_from, "spawn", a=k, x=x, z=z, f=f or 0, tg=False, hid=actors[k]["Hidden"])
                lastpos[k] = (x, z, f or 0)
            return k
        def place(k, t, x, z, f, lead=0.3):
            old = lastpos.get(k)
            if old is None or math.hypot(old[0] - x, old[1] - z) > 0.3 or abs((old[2] - f + 180) % 360 - 180) > 3:
                E(t - lead, "put", a=k, x=x, z=z, f=f)
            lastpos[k] = (x, z, f)

        status_dur = {}     # (target ref, status id) -> [(t, seconds, param, source)]
        for ev in chosen:
            if ev[1] == "status+":
                m = ev[2]; tw = who(m, "a")
                status_dur.setdefault((ref(tw) if tw else None, int(m.group(6))), []).append((ev[0], abs(float(m.group(8))), int(m.group(9))))
        given = set()       # (target ref, status id, time bucket) handled by an action
        active = {}         # (target ref, status id) -> when it would run out by itself
        tethers = {}
        boss_key, mt, last_auto = None, None, {}
        end = 0.0
        for ev in chosen:
            t, kind = ev[0], ev[1]
            if t < 0 and kind != "end": continue          # lines logged after the wipe carry -1
            if kind != "end" and not (t_from <= t < t_to): continue
            end = max(end, t)
            m = ev[2] if kind != "end" else None
            if kind == "present":
                w = who(m, "a")
                if is_enemy(w) and opening:
                    k = tag + w["ent"]; actors[k] = {"Base": w["base"], "Name": w["name"], "Hidden": False, "First": 0.0, "HpMillions": round(int(m.group(8)) / 1e6, 2)}
                    x, z = float(m.group(9)), float(m.group(10))
                    E(0.0, "spawn", a=k, x=x, z=z, f=180, tg=True, hid=False, boss=boss_key is None)
                    lastpos[k] = (x, z, 180); boss_key = boss_key or k
            elif kind == "appears":
                w = who(m, "a")
                if not is_enemy(w) or m.group(6) != "BattleNpc": continue
                k = tag + w["ent"]; x, z, f = float(m.group(7)), float(m.group(8)), float(m.group(9))
                flags = int(m.group(15) or 0); hp = int(m.group(16) or 0)
                actors[k] = {"Base": w["base"], "Name": w["name"], "Hidden": flags & 0xF == 0x8, "First": round(t, 2), "Radius": float(m.group(10))}
                if hp > 1000: actors[k]["HpMillions"] = round(hp / 1e6, 3)
                E(t, "spawn", a=k, x=x, z=z, f=f, tg=m.group(11) == "True", hid=flags & 0xF == 0x8, df=flags, model=int(m.group(12)), anim=[int(m.group(13)), int(m.group(14))])
                lastpos[k] = (x, z, f)
            elif kind == "gone":
                w = who(m, "a")
                if is_enemy(w) and tag + w["ent"] in actors: E(t, "gone", a=tag + w["ent"])
            elif kind == "moves":
                w = who(m, "a")
                if is_enemy(w):
                    x, z, f = float(m.group(6)), float(m.group(7)), float(m.group(8))
                    fresh = tag + w["ent"] not in actors or tag + w["ent"] in unplaced
                    actor(w, t, x, z, f)
                    if not fresh: E(t, "move", a=tag + w["ent"], x=x, z=z, f=f)
                    lastpos[tag + w["ent"]] = (x, z, f)
            elif kind == "targetable":
                w = who(m, "a")
                if is_enemy(w) and tag + w["ent"] in actors: E(t, "tg", a=tag + w["ent"], v=m.group(6) == "True")
            elif kind == "cast":
                w = who(m, "a")
                if not is_enemy(w): continue
                x, z, f = float(m.group(9)), float(m.group(10)), float(m.group(11))
                k = actor(w, t, x, z, f); place(k, t, x, z, f)
                on = who(m, "b")
                E(t, "cast", a=k, id=int(m.group(6)), s=float(m.group(8)), f=f, on=ref(on) if on and on["ent"] != w["ent"] else None,
                  **({"od": float(m.group(17))} if m.group(17) else {}))
            elif kind == "action":
                w = who(m, "a")
                if not is_enemy(w): continue
                aid = int(m.group(6)); x, z, f = float(m.group(8)), float(m.group(9)), float(m.group(10))
                ax, az = float(m.group(11)), float(m.group(12))
                k = actor(w, t, x, z, f); place(k, t, x, z, f, lead=0.25)
                hits, gives, main, stand = [], [], None, {}
                for h in ev[3]:
                    tw = who(h, "a"); r = ref(tw)
                    if r is None: continue
                    if main is None: main = r
                    if tw["base"] == 0:
                        hits.append(r)
                        if h.group(11): stand[r] = (float(h.group(11)), float(h.group(12)))
                        for st in re.finditer(r'gives (\d+) "', h.group(6)):
                            sid = int(st.group(1))
                            cand = [c for c in status_dur.get((r, sid), []) if -0.2 <= c[0] - t <= 1.5]
                            dur, par = (cand[0][1], cand[0][2]) if cand else (10.0, 0)
                            gives.append([r, sid, dur, par])
                            if cand: given.add((r, sid, cand[0][0]))
                            active[(r, sid)] = t + dur if dur > 0 else 1e9
                            seen[aid]["gives"][sid] = max(seen[aid]["gives"].get(sid, 0.0), dur)
                for r, (px, pz) in stand.items(): E(t, "pos", seat=r, x=px, z=pz)
                target = main
                if aid in autos and hits:
                    mt = hits[0]; target = "MT"
                elif main in ("T1", "T2") and len(hits) == 1 and mt is not None:
                    target = "MT" if main == mt else "OT"
                e = dict(a=k, id=aid, x=x, z=z, f=f, on=target, hits=hits)
                if abs(ax) > 1 or abs(az) > 1: e["ax"], e["az"] = ax, az
                if gives: e["gives"] = gives
                E(t, "act", **e)
            elif kind == "icon":
                r = ref(who(m, "a"))
                if r: E(t, "icon", who=r, id=int(m.group(6)))
            elif kind == "tether":
                a, b = who(m, "a"), who(m, "b"); ra, rb = ref(a), ref(b)
                if ra and rb:
                    if a["base"] != 0: actor(a, t)
                    if b["base"] != 0: actor(b, t)
                    e = dict(t=round(t, 2), k="tether", a=ra, b=rb, id=int(m.group(6)), d=20.0); ev_out.append(e); tethers[a["ent"]] = e
            elif kind == "tether-":
                a = who(m, "a")
                if a and a["ent"] in tethers:
                    e = tethers.pop(a["ent"]); e["d"] = round(max(0.5, t - e["t"]), 2)
            elif kind == "mapeffect":
                E(t, "map", i=int(m.group(1)), val=int(m.group(2), 16))
            elif kind == "weather":
                E(t, "weather", id=int(m.group(1)), d=float(m.group(2)))
            elif kind == "control":
                w = who(m, "a")
                if is_enemy(w) and tag + w["ent"] in actors: E(t, "ctl", a=tag + w["ent"], c=int(m.group(6)), p=[int(m.group(i)) for i in (7, 8, 9, 10)])
            elif kind == "state":
                w = who(m, "a")
                if is_enemy(w) and tag + w["ent"] in actors: E(t, "state", a=tag + w["ent"], model=int(m.group(6)), anim=[int(m.group(7)), int(m.group(8))])
            elif kind == "status+":
                tw, sw = who(m, "a"), who(m, "b"); sid = int(m.group(6)); r = ref(tw)
                if r is None or sid in SKIP_STATUS or sid in aura_statuses or t < 0.05: continue
                from_enemy = is_enemy(sw); from_none = sw is None
                if not (from_enemy or from_none): continue
                if tw["base"] != 0 and not from_enemy: continue            # an enemy's own state from nowhere: leave it
                if (r, sid, t) in given: continue
                E(t, "status", who=r, id=sid, d=abs(float(m.group(8))), par=int(m.group(9)), n=m.group(7)); active[(r, sid)] = t + abs(float(m.group(8))) if abs(float(m.group(8))) > 0 else 1e9
            elif kind == "status-":
                r = ref(who(m, "a")); sid = int(m.group(6))
                if r and (r, sid) in active:
                    if t < active.pop((r, sid)) - 1.0: E(t, "unstatus", who=r, id=sid)
            elif kind == "object":
                if int(m.group(1)) not in skip_objects:
                    E(t, "obj", a=tag + m.group(2), id=int(m.group(1)), x=float(m.group(3)), z=float(m.group(4)), **extra(m))
            elif kind == "objctl":
                if int(m.group(2)) not in skip_objects:
                    E(t, "octl", a=tag + m.group(1), c=int(m.group(3)), p=[int(m.group(i)) for i in (4, 5, 6, 7)])
            elif kind == "object-":
                E(t, "unobj", a=tag + m.group(2), id=int(m.group(1)))
            elif kind == "stands":
                r = seat_of(who(m, "a"))
                if r: E(t, "pos", seat=r, x=float(m.group(6)), z=float(m.group(7)))
            elif kind == "say":
                w = who(m, "a")
                E(t, "say", a=tag + w["ent"] if is_enemy(w) and tag + w["ent"] in actors else None, sheet=m.group(6), id=int(m.group(7)), text=m.group(8))
        for k in unplaced: E(t_from, "spawn", a=k, x=cx, z=cz, f=0, tg=False, hid=True)
        sky = [ev for ev in chosen if ev[1] == "weather" and 0 <= ev[0] <= t_from + 0.05]
        if sky and not any(e["k"] == "weather" and e["t"] <= t_from + 0.05 for e in ev_out):
            E(t_from, "weather", id=int(sky[-1][2].group(1)), d=0.0)
        # A hidden helper that never casts, acts, tethers or marks anyone is left out: the game drops
        # spawns past a few dozen at once, and these would crowd out the ones that do something.
        busy = {e.get("a") for e in ev_out if e["k"] in ("cast", "act", "ctl", "state", "say", "tg")}
        busy |= {e.get("b") for e in ev_out if e["k"] == "tether"} | {e.get("who") for e in ev_out if e["k"] in ("icon", "status", "unstatus")}
        idle = {k for k, a in actors.items() if a.get("Hidden") and k not in busy and k != boss_key}
        if idle:
            ev_out[:] = [e for e in ev_out if e.get("a") not in idle]
            for k in idle: actors.pop(k, None)
        if not opening:
            for ent, (eobj, ox, oz, more) in objs_before.items():
                if eobj not in skip_objects: E(t_from, "obj", a=tag + ent, id=eobj, x=ox, z=oz, **more)
        # An actor the game brings in unseen and reveals later (how is not in the recording) is put in
        # just before the first thing it does instead.
        first_use = {}
        for e in ev_out:
            if e["k"] in ("cast", "act", "tg", "move", "ctl", "state") and e.get("a") and e["a"] not in first_use: first_use[e["a"]] = e["t"]
        for e in ev_out:
            if e["k"] == "spawn" and e.get("df", 0) & 0x20000 and e["a"] not in {x["a"] for x in ev_out if x["k"] == "ctl" and x["c"] == 36}:
                e["t"] = round(max(e["t"], first_use.get(e["a"], e["t"]) - 0.6), 2)
        for e in ev_out:
            if e["k"] == "put" and e.get("a") in first_use: pass
        # An actor brought in unseen is only left unseen when the recording also has what reveals it.
        popped = {e["a"] for e in ev_out if e["k"] == "ctl" and e["c"] == 36}
        for e in ev_out:
            if e["k"] == "spawn" and "df" in e and (e["df"] & 0xF == 0x8 or e["a"] not in popped or not e["df"] & 0x20000): e.pop("df")
        # Debuffs, markers and tethers the game hands out by where people stand: each handout is one deal,
        # decided again when the fight is played from where everyone then is.
        deal, last_t = 0, -99.0
        for e in sorted(ev_out, key=lambda e: e["t"]):
            name = {"status": "status", "icon": "icon", "tether": "tether"}.get(e["k"])
            if not name: continue
            ident = e["id"]
            seat_ = e.get("who") if name != "tether" else e.get("b")
            if seat_ not in ("T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4") or f"{name}:{ident}" not in positional: continue
            if e["t"] - last_t > 0.3: deal += 1
            last_t = e["t"]; e["deal"] = deal
        listed = {e["a"] for e in ev_out if e["k"] == "tg" and e["v"]}
        for e in ev_out:
            if e["k"] == "spawn" and e["a"] in listed: e["list"] = True
        ev_out.sort(key=lambda e: e["t"])
        for k, a in actors.items(): a.update(cfg.get("Actors", {}).get(f"{a['Base']:X}", {}))
        # How much health the stretch's boss lost in it: killing that much moves the fight on, as the
        # real one pushes to its next phase on health.
        lost, killed = None, False
        if boss_key or ev_out:
            bk = boss_key or next((e["a"] for e in ev_out if e["k"] == "spawn" and e.get("tg") or e["k"] == "tg" and e.get("v")), None)
            ent = bk.split(":", 1)[1] if bk else None
            hps = [(ev[0], int(ev[2].group(6)), int(ev[2].group(7))) for ev in chosen
                    if ev[1] == "health" and who(ev[2], "a") and who(ev[2], "a")["ent"] == ent]
            inside = [h for h in hps if t_from - 0.5 <= h[0] <= t_to + 0.5]
            if ent and inside:
                first = max([h for h in hps if h[0] <= t_from + 0.5] or inside[:1], key=lambda h: h[0])
                lost = round(max(0, first[1] - inside[-1][1]) / 1e6, 3)
                killed = inside[-1][1] <= inside[-1][2] * 0.01
        out = {"Boss": boss_key, "End": round(min(end, t_to), 2), "Actors": actors, "Events": ev_out}
        if lost: out["BossLost"] = lost
        if killed: out["Killed"] = True
        return out


    sheet = {}
    if cfg.get("ActionSheet"):
        import csv
        rows = csv.reader(open(cfg["ActionSheet"], encoding="utf-8-sig")); hdr = next(rows); ix = {n: i for i, n in enumerate(hdr)}
        for r in rows:
            if r and r[0].isdigit(): sheet[int(r[0])] = (int(r[ix["CastType"]]), float(r[ix["EffectRange"]]), float(r[ix["XAxisModifier"]]))

    def shape(aid, s, hitbox):
        """The area by the action sheet's cast type, range and width, with what the sheet does not
        hold (a cone's angle, a ring's hole, whether a circle sits on its target or its caster) read
        off who it did and did not catch."""
        if aid not in sheet: return {}
        ct, rng, wid = sheet[aid]
        far = s["far"] + 0.3
        samples = sum(len(h) + len(sf) for h, sf in s["events"])
        if ct in (2, 5, 6, 7):
            # The centre and size that best split who was caught from who was not, in every pull.
            best = None
            for centre, col in (("caster", 0), ("target", 2)):
                cands = sorted({round(x[col] + 0.05, 2) for h, sf in s["events"] for x in h} | {rng + (hitbox if ct in (5, 6) else 0)})
                for r in cands:
                    if r > 60 and ct == 2 and centre == "caster": continue
                    errors = sum(1 for h, sf in s["events"] for i, x in enumerate(h) if not (centre == "target" and i == 0) and x[col] > r) \
                           + sum(1 for h, sf in s["events"] for x in sf if x[col] <= r)
                    key_ = (errors, abs(r - rng), centre != "caster" if ct in (5, 6) else centre != "target")
                    if best is None or key_ < best[0]: best = (key_, centre, r)
            if best is None: return {"Kind": "single"}
            errors, centre, r = best[0][0], best[1], best[2]
            if samples and errors / samples > 0.12 and max(s["counts"] or [0]) < 8:
                return {"Kind": "listed", "Fit": round(1 - errors / samples, 2)}
            return {"Kind": "circle", "Centre": centre, "Radius": round(r, 1), "Fit": round(1 - errors / max(1, samples), 2)}
        def p90(v): v = sorted(v); return v[min(len(v) - 1, int(len(v) * 0.9))] if v else 0.0
        steps = [15.0, 22.5, 30.0, 45.0, 60.0, 90.0, 135.0, 180.0]
        if ct in (3, 13):
            length = round(rng + hitbox, 1)
            seen_angle = p90(s["devs"])
            # A few wild readings among many tight ones (a pull that fell apart): go by the bulk.
            if seen_angle >= 100 and s["devs"] and statistics.median(s["devs"]) <= 20:
                v = sorted(s["devs"]); seen_angle = v[min(len(v) - 1, int(len(v) * 0.75))]
            # Caught far off the way its caster faces, and tightly about whoever it names first: it is thrown at them.
            if seen_angle >= 60 and p90(s["devs1"]) <= seen_angle / 2:
                return {"Kind": "cone", "Centre": "caster", "AimFirst": True, "Length": length, "HalfAngle": next(a for a in steps if a >= max(30.0, p90(s["devs1"]))), "SeenAngle": round(p90(s["devs1"]))}
            def cone_errors(ha):
                return sum(1 for h, sf in s["events"] for x in h if x[0] > 1.5 and (x[1] > ha or x[0] > length + 1)) \
                     + sum(1 for h, sf in s["events"] for x in sf if 1.5 < x[0] <= length and x[1] <= ha)
            half = min(steps, key=lambda a: (cone_errors(a), abs(a - 45.0))) if s["events"] else 45.0
            return {"Kind": "cone", "Centre": "caster", "Length": length, "HalfAngle": half, "SeenAngle": round(seen_angle), "Fit": round(1 - cone_errors(half) / max(1, samples), 2)}
        if ct in (4, 12):
            # One way unless something behind its caster was caught.
            behind = any(a > 100 and d > 1.5 for d, a in zip(s.get("hitd", []), s["devs"]))
            return {"Kind": "rect2" if behind else "rect", "Centre": "caster", "Length": round(rng + hitbox, 1), "HalfWidth": max(0.5, wid / 2)}
        if ct == 8: return {"Kind": "charge", "Centre": "caster", "HalfWidth": max(0.5, wid / 2)}
        if ct == 10:
            hole = [d for d, a in s["safe"] if d < rng + hitbox]
            inner = float(math.floor(s["near"] - 0.5)) if s["counts"] and max(s["counts"]) > 0 and s["near"] > 1.5 else max(1.0, rng * 0.4)
            if hole: inner = max(inner if s["near"] < 900 and max(hole) < s["near"] else 0.0, round(max(hole) + 0.5, 1))
            return {"Kind": "donut", "Centre": "caster", "Radius": round(rng + hitbox, 1), "Inner": inner}
        if ct == 11: return {"Kind": "cross", "Centre": "caster", "Length": round(rng + hitbox, 1), "HalfWidth": max(0.5, wid / 2)}
        return {"Kind": "single"}

    radius = defaultdict(float)
    acts = {}
    for aid, s in seen.items():
        if s["n"] == 0: continue
        a = {"Name": s["name"], "Seen": s["n"], "Percent": percent(s["share"], s["killed"], aid in autos), "TankPercent": percent(s["tank"], 0, aid in autos),
             "Angle": round(s["ang"], 0), "Far": round(s["far"], 1), "Near": round(s["near"], 1) if s["near"] < 900 else 0.0,
             "Most": max(s["counts"]) if s["counts"] else 0, "Auto": aid in autos}
        # Seen to land a few times, always wholly on a barrier: a light hit of unknown size. Many such
        # landings and never any health lost is something that does no damage at all (a soak, a marker).
        if a["Percent"] == 0 and a["TankPercent"] == 0 and 0 < s["absorbed"] < 6: a["Percent"], a["TankPercent"], a["Absorbed"] = ABSORBED_PERCENT, round(ABSORBED_PERCENT * 0.42), True
        a.update(shape(aid, s, 0.0))
        a["CastType"] = sheet.get(aid, (0,))[0]
        acts[str(aid)] = a
    for aid, o in cfg.get("Actions", {}).items(): acts.setdefault(aid, {}).update(o)


    def anchor_at(pull, spec, after):
        """When this stretch begins in that pull: a set time, a boss becoming targetable, or a cast."""
        if "Time" in spec: return spec["Time"]
        for ev in pull:
            if ev[0] < after or ev[1] not in ("targetable", "cast", "appears", "present"): continue
            w = who(ev[2], "a")
            if w is None: continue
            if "Tg" in spec and ev[1] == "targetable" and f'{w["base"]:X}' == spec["Tg"] and ev[2].group(6) == "True": return ev[0]
            if "Cast" in spec and ev[1] == "cast" and int(ev[2].group(6)) == spec["Cast"]: return ev[0]
        return None

    bad_ids = set(cfg.get("FailStatuses", [43, 44, 2911]))
    segs = cfg["Segments"]
    plans = defaultdict(list)          # segment -> [(pull key, from, to, reached the next)]
    for key_, pull in every.items():
        last = max((ev[0] for ev in pull), default=0.0)
        times, after = [], -99.0
        for seg in segs:
            a = anchor_at(pull, seg["Anchor"], after) if "Anchor" in seg else seg["From"]
            if a is None: break
            times.append(a); after = a + 0.1
        for k, a in enumerate(times):
            b = times[k + 1] if k + 1 < len(times) else (segs[k]["To"] if "To" in segs[k] else last)
            whole = k + 1 < len(times) or ("To" in segs[k] and segs[k]["To"] <= last + 0.5)
            if not whole and (k + 1 < len(segs) and "MinLength" not in segs[k] or last - a < segs[k].get("MinLength", 0)): continue
            clean_to = min(b, a + segs[k]["CleanFor"]) if "CleanFor" in segs[k] else b
            bad = [ev[0] for ev in pull if ev[1] == "status+" and ev[2].group("ab") is None and int(ev[2].group(6)) in bad_ids and a <= ev[0] < clean_to]
            if bad and not cfg.get("AllowFails"): continue
            plans[k].append((key_, a, min(b, last), whole, len(bad)))

    segments, last_end, first, total = [], 0.0, None, 0.0
    for k, seg in enumerate(segs):
        variants = []
        # Whole and clean first (nobody died), then the longest.
        chosen_ = sorted(plans[k], key=lambda p: (not p[3], p[4] > 0, p[4], -(p[2] - p[1])))
        for (path, i), a, b, whole, fails in chosen_:
            pull = every[(path, i)]
            v = convert(pull, a, b, k == 0, f"{k}.{len(variants)}:")
            v["Source"] = path.split("/")[-1][:-4] + "/" + str(i)
            if k == 0 and not v["Boss"]: continue
            if sum(1 for e in v["Events"] if e["k"] == "pos") < 100: continue
            base = 0.0 if k == 0 else a
            for e in v["Events"]: e["t"] = round(e["t"] - base, 2)
            v["Length"] = round(b - base, 2)
            v["End"] = v["Length"]
            v["Whole"] = whole
            variants.append(v)
            if first is None: first = v
            if seg.get("Max") and len(variants) >= seg["Max"]: break
        print(f"  => {len(variants)} versions of stretch {k} ({seg.get('Name', '')}): " + ", ".join(f'{v["Source"][-14:]}({v["Length"]:.0f}s)' for v in variants))
        if not variants: break
        segments.append({"Name": seg.get("Name", ""), "Start": 0.0, "Variants": variants})
        total += max(v["Length"] for v in variants)
    end = last_end = total
    rules = {}
    if cfg.get("Rules"):
        for name, r in json.load(open(cfg["Rules"])).items():
            if r.get("Rule"): rules[name] = {"Rule": r["Rule"], "Source": r["Source"]}
    replay = {"Key": key, "Center": [cx, cz], "End": round(end, 2), "Segments": segments, "Actions": acts, "Rules": rules,
              "Gates": cfg.get("Gates", {}), "HpScale": cfg.get("HpScale", 1.0), "Auras": cfg.get("Auras", {}),
              "Picks": cfg.get("Picks", {}), "Soaks": cfg.get("Soaks", {}), "KnockOff": cfg.get("KnockOff", []), "Detonate": cfg.get("Detonate", {}),
              "Knockbacks": cfg.get("Knockbacks", {}), "Holders": cfg.get("Holders", {}), "Puddles": cfg.get("Puddles", {}),
              "Teleporters": cfg.get("Teleporters", {}), "Grab": cfg.get("Grab", []), "Markers": cfg.get("Markers"), "Deadly": cfg.get("Deadly", {}), "LeavesOn": cfg.get("LeavesOn", {}), "Coins": cfg.get("Coins", []), "Strat": cfg.get("Strat"), "Ranged": cfg.get("Ranged", {})}
    json.dump(replay, open(cfg["ReplayOut"], "w"), separators=(",", ":"))

    b = first["Actors"][first["Boss"]]
    bx, bz, _ = next((e["x"], e["z"], 0) for e in first["Events"] if e["k"] == "spawn" and e["a"] == first["Boss"])
    fight = {
        "Name": cfg["Name"], "TerritoryId": cfg["TerritoryId"], "Center": {"X": cx, "Y": 0.0, "Z": cz}, "ArenaRadius": cfg.get("ArenaRadius", 20.0), "BotsDodge": False,
        "Phases": [dict(Name=b["Name"], BossBaseId=b["Base"], BossName=b["Name"], HpMillions=round(b.get("HpMillions", 50.0) * cfg.get("HpScale", 1.0), 3), TankSeat="T1",
                        BossX=cfg.get("BossX", round(bx - cx, 2)), BossZ=cfg.get("BossZ", round(bz - cz, 2)), BossFacing=cfg.get("BossFacing", 180.0), BossKeepsFacing=False, BossFollowsTank=False, AutoAttackId=0)],
        "Script": "replay:" + key,
        "DamageTakenByStatus": cfg.get("DamageTakenByStatus", {}),
        "Mechanics": [{"Enabled": True, "Name": "End of the recording", "MechanicType": 3, "Shape": 0, "Phase": 0, "MechanicDelay": round(end + 30, 2),
                       "Attack": 0, "Consequences": [], "PlayerNames": [], "Positions": []}],
        "BotPlan": [], "PositionLists": [],
    }
    json.dump(fight, open(cfg["FightOut"], "w"), indent=1)
    print(f"{len(segments)} stretches to {end:.1f}s, {len(acts)} actions, autos {sorted(autos)}")

if __name__ == "__main__": main()
