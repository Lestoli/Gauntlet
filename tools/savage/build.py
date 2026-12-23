"""Rolls the savage fights into the files the plugin reads.

    build.py [key ...] [--data <datamined csv folder>] [--rolls N]

Writes AnoMech/Gauntlet/Replays/<key>.json.gz and AnoMech/Gauntlet/Fights/<key>.json. With --data, every action,
status and enemy id is looked up in the game's sheets, and what isn't there is listed.
"""
import csv, gzip, importlib, io, json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import lib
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


def build(key, rolls, sheets):
    m = importlib.import_module(key)
    F = m.FIGHT
    variants, warned, jumps = [], {}, None
    for n in range(rolls):
        p = lib.Pull(F, f"{key}/{n}")
        m.pull(p)
        p.finish()
        lost = {e["like"] for e in p.ev if e.get("like")} - {e["keep"] for e in p.ev if e.get("keep")}
        assert not lost, f"{key}: aimed like {lost}, which nothing keeps: these would never hit anyone"
        for w in p.warn: warned[w] = warned.get(w, 0) + 1
        jumps = jumps or sorted(p.marks)
        variants.append(dict(Source=f"written/{key}/{n}", Boss=lib.BOSS, End=F.length, Length=F.length, BossLost=0.0, Killed=False, Whole=True, Actors=p.actors, Events=p.ev))
    # The strengths in these files were settled with 30% off every hit; the game takes nothing off. What is meant to be
    # taken is written that much weaker; what can be avoided stays as strong as it says.
    meant = {str(e["id"]) for v in variants for e in v["Events"] if e["k"] == "act" and e.get("hits")}
    actions = {i: dict(a, Base=round(a["Base"] * TAKEN)) if i in meant and a.get("Base") and a["Base"] < 9e6 else a for i, a in F.actions.items()}
    out = dict(Key=key, Written=True, Center=list(F.center), End=F.length, Square=F.square, HpScale=1.0,
               Segments=[dict(Name=F.name, Start=0.0, Variants=variants)], Actions=actions, Soaks=F.soaks, Knockbacks=F.knocks, Ranged=F.ranged,
               Grab=F.grab, Bugs=F.bugs, Heads=F.heads, StartZ=F.begin, Homes=F.homes, Strat=dict(Loose=True, Wall=F.radius - 2.0, Front=F.faces(*F.start)))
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
    for w, n in sorted(warned.items(), key=lambda kv: -kv[1])[:12]: print(f"   far to go ({n}/{rolls}): {w}")
    for i, b in sorted(F.uneven.items()): print(f"   {i} {F.actions[str(i)]['Name']}: given {len(b)} strengths ({', '.join(str(int(x / 1000)) for x in sorted(b))}), the last counts")
    if sheets:
        acts, stats, bases = sheets
        used = {(e["id"], e["k"]) for x in variants for e in x["Events"] if e["k"] in ("act", "cast")}
        for i in sorted({i for i, _ in used} - set(acts)): print(f"   NO ACTION {i}")
        for i in sorted({e["id"] for x in variants for e in x["Events"] if e["k"] == "status"} - set(stats)): print(f"   NO STATUS {i}")
        for i in sorted({a["Base"] for x in variants for a in x["Actors"].values()} - set(bases)): print(f"   NO ENEMY {i}")
    late = [e for x in variants for e in x["Events"] if e["t"] > F.length]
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
