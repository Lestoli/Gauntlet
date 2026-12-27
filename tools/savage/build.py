"""Rolls the savage fights into the files the plugin reads.

    build.py [key ...] [--data <datamined csv folder>] [--rolls N]

Writes AnoMech/Gauntlet/Replays/<key>.json.gz and AnoMech/Gauntlet/Fights/<key>.json. With --data, every action,
status and enemy id is looked up in the game's sheets, and what isn't there is listed.
"""
import csv, gzip, importlib, io, json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import lib, solve
root = os.path.join(here, "..", "..", "AnoMech", "Gauntlet")


def ids(folder, name):
    path = os.path.join(folder, name + ".csv")
    if not os.path.exists(path): return None
    with open(path, encoding="utf-8-sig") as f:
        rows = csv.reader(f)
        head = next(rows)
        col = head.index("Name") if "Name" in head else None
        return {int(r[0]): (r[col] if col is not None else "") for r in rows if r and r[0].isdigit()}


TAKEN = 0.7
# What a party can live through: the most any one of them may be meant to take within so many seconds, as a share of their
# health with nothing up. (A healer's or caster's; a tank's.) Attacks that go over it together are weakened together.
SOFT, HARD = ((3.2, 0.72), (6.5, 0.96), (12.5, 1.42)), ((3.6, 0.92), (6.5, 1.15), (12.5, 1.65))


def bearable(variants, actions, more=1.0):
    """Weakens what lands too close together for anyone to be healed through it. Gives {action: how much is left}."""
    cut = {}
    hits = []
    for v in variants:
        mine = {s: [] for s in lib.ALL}
        for e in v["Events"]:
            a = actions.get(str(e.get("id"))) if e["k"] == "act" else None
            if not a or not e.get("hits") or not 0 < a.get("Base", 0) < 9e6: continue
            who = [{"MT": "T1", "OT": "T2"}.get(s, s) for s in e["hits"]]
            for s in set(who): mine[s].append((e["t"], str(e["id"]), a["Base"] * a.get("Covered", a.get("FarPercent", 100.0) / 100 if a.get("Falloff") else 1.0) / (len(who) if a.get("Split") else 1)))      # (Covered: under a limit break; weaker with distance: taken from afar)
        hits += [(s in lib.TANKS, sorted(m)) for s, m in mine.items()]
    for span, most in zip((0, 1, 2), (0, 1, 2)):
        for _ in range(12):
            worst = {}
            for tank, m in hits:
                (long, top), whole = (HARD if tank else SOFT)[span], 325_000 / 0.48 if tank else 205_000 / 0.72
                first, total = 0, 0.0
                now = [(t, i, b * cut.get(i, 1.0)) for t, i, b in m]
                for k, (t, i, b) in enumerate(now):
                    total += b
                    while t - now[first][0] > long: total -= now[first][2]; first += 1
                    over = total / whole / top / more
                    if over > 1.005:
                        for _, j, _ in now[first:k + 1]: worst[j] = max(worst.get(j, 0), over)
            if not worst: break
            for j, over in worst.items(): cut[j] = cut.get(j, 1.0) / min(over, 1.25)
    return cut


def build(key, rolls, sheets):
    m = importlib.import_module(key)
    F = m.FIGHT
    parts = getattr(m, "PARTS", None) or [(F, m.pull)]
    segments, warned, jumps, start = [], {}, [], 0.0
    # What each phase's bosses may have for bots to kill them in time, measured (health.json: phase / enemy -> millions).
    bars = json.load(open(os.path.join(here, "health.json"))).get(key, {}) if os.path.exists(os.path.join(here, "health.json")) else {}
    for n_, (G, pull) in enumerate(parts):
        mine, marks = [], None
        for n in range(rolls):
            p = lib.Pull(G, f"{key}/{n}" if len(parts) == 1 else f"{key}/{n_}/{n}")
            pull(p)
            if len(parts) == 1:
                for a, b in solve.STRETCHES.get(key, []): p.solve(a, b)
            p.finish()
            for a in p.actors.values():
                if (left := bars.get(f"{G.part_name if len(parts) > 1 else F.name}/{a['Base']}")) and a.get("HpMillions"): a["HpMillions"] = left
            lost = {e["like"] for e in p.ev if e.get("like")} - {e["keep"] for e in p.ev if e.get("keep")}
            assert not lost, f"{key}: aimed like {lost}, which nothing keeps: these would never hit anyone"
            for w in p.warn: w = (f"{G.part_name}: " if len(parts) > 1 else "") + w; warned[w] = warned.get(w, 0) + 1
            marks = marks or sorted(p.marks)
            v = dict(Source=f"written/{key}/{n}" if len(parts) == 1 else f"written/{key}-{n_ + 1}/{n}", Boss=lib.BOSS, End=G.length, Length=G.length, BossLost=0.0, Killed=len(parts) > 1 and G.killed, Whole=True, Actors=p.actors, Events=p.ev)
            if n_: v = json.loads(json.dumps(v).replace('"0.0:', f'"{n_}.0:'))      # each phase's actors by a name of their own
            mine.append(v)
        jumps += ([(start, G.part_name)] if len(parts) > 1 else []) + [(start + t, w) for t, w in marks if t > 0.5 or len(parts) == 1]
        segments.append(dict(Name=G.part_name if len(parts) > 1 else F.name, Start=start if len(parts) > 1 else 0.0, Variants=mine, **(dict(Radius=G.radius, Square=G.square) if len({(q.radius, q.square) for q, _ in parts}) > 1 else {}))); start += G.length
    variants = [v for s in segments for v in s["Variants"]]
    if len(parts) > 1: F.length = start; F.hp = parts[0][0].hp
    F.hp = bars.get(f"{parts[0][0].part_name if len(parts) > 1 else F.name}/{F.boss}", F.hp)
    # The strengths in these files were settled with 30% off every hit; the game takes nothing off. What is meant to be
    # taken is written that much weaker; what can be avoided stays as strong as it says.
    meant = {str(e["id"]) for v in variants for e in v["Events"] if e["k"] == "act" and e.get("hits")}
    actions = {i: dict(a, Base=round(a["Base"] * getattr(F, "taken", TAKEN))) if i in meant and a.get("Base") and a["Base"] < 9e6 else a for i, a in F.actions.items()}
    cut = bearable(variants, actions, getattr(F, "harder", 1.0))
    for i, left in cut.items(): actions[i] = dict(actions[i], Base=round(actions[i]["Base"] * left))
    if cut: print(f"   weakened to be healable: " + ", ".join(f"{actions[i]['Name'] or ''} {i} {left:.0%}" for i, left in sorted(cut.items(), key=lambda kv: kv[1])))
    out = dict(Key=key, Written=True, Center=list(F.center), End=F.length, Square=F.square, HpScale=1.0,
               Segments=segments, Actions=actions, Soaks=F.soaks, Knockbacks=F.knocks, Ranged=F.ranged,
               Grab=F.grab, Bugs=F.bugs, Trade=getattr(F, "trade", None), Piles=getattr(F, "piles", {}), Fatal=getattr(F, "fatal", {}), Contacts=getattr(F, "contacts", []), KnockOff=getattr(F, "knock_off", []), Heads=F.heads, Still=F.still, Cleanse=F.cleanse, Shelter=getattr(F, "shelter", []), StartZ=F.begin, Homes=F.homes, Strat=dict(Loose=True, Wall=F.radius - 2.0, Front=F.faces(*F.start)))
    text = json.dumps(out, separators=(",", ":")).encode()
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as g: g.write(text)
    open(os.path.join(root, "Replays", key + ".json.gz"), "wb").write(buf.getvalue())
    fight = dict(Name=F.name, TerritoryId=F.territory, Center=dict(X=F.center[0], Y=F.y, Z=F.center[1]), ArenaRadius=F.radius, OwnMarks=True, FloorStates={str(k): v for k, v in F.floors.items()}, SquareArena=F.square, BotsDodge=False,
                 Jumps=[dict(Name=n, At=round(max(0.0, t), 1)) for t, n in jumps],
                 Phases=[dict(Name=F.boss_name, BossBaseId=F.boss, BossName=F.boss_name, HpMillions=F.hp, TankSeat="T1", BossMainHand=F.wears[0], BossEquipment=F.wears[1], BossX=F.start[0], BossZ=F.start[1], BossFacing=F.faces(*F.start),
                              BossKeepsFacing=False, BossFollowsTank=False, AutoAttackId=0)],
                 Script="replay:" + key, DamageTakenByStatus=F.status_damage,
                 Mechanics=[dict(Enabled=True, Name="End of the fight", MechanicType=3, Shape=0, Phase=0, MechanicDelay=F.length + 30.0, Attack=0, Consequences=[], PlayerNames=[], Positions=[])],
                 BotPlan=[], PositionLists=[])
    json.dump(fight, open(os.path.join(root, "Fights", key + ".json"), "w"), indent=1)
    v = variants[0]
    print(f"{key}: {F.length:.0f}s, {len(v['Events'])} events, {len(F.actions)} actions, {max(len(x['Actors']) for x in variants)} actors, {len(buf.getvalue()) // 1024} KB")
    for w, n in sorted(warned.items(), key=lambda kv: (not kv[0].startswith("caught"), -kv[1]))[:14]: print(f"   far to go ({n}/{rolls}): {w}")
    for i, b in sorted(F.uneven.items()): print(f"   {i} {F.actions[str(i)]['Name']}: given {len(b)} strengths ({', '.join(str(int(x / 1000)) for x in sorted(b))}), the last counts")
    if sheets:
        acts, stats, bases = sheets
        used = {(e["id"], e["k"]) for x in variants for e in x["Events"] if e["k"] in ("act", "cast")}
        for i in sorted({i for i, _ in used} - set(acts)): print(f"   NO ACTION {i}")
        for i in sorted({e["id"] for x in variants for e in x["Events"] if e["k"] == "status"} - set(stats)): print(f"   NO STATUS {i}")
        for i in sorted({a["Base"] for x in variants for a in x["Actors"].values()} - set(bases)): print(f"   NO ENEMY {i}")
    late = [e for x in variants for e in x["Events"] if e["t"] > x["Length"]]
    if late: print(f"   {len(late)} events after the end, first {late[0]}")


if __name__ == "__main__":
    args = sys.argv[1:]
    def opt(name, d):
        if name in args:
            i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
        return d
    data, rolls = opt("--data", None), int(opt("--rolls", "16"))
    sheets = [ids(data, n) for n in ("Action", "Status", "BNpcBase")] if data else None
    keys = args or sorted(f[:-3] for f in os.listdir(here) if f[:1] in "pm" and f[1:2].isdigit() and "_" not in f and f.endswith(".py"))
    for k in keys: build(k, rolls, sheets)
