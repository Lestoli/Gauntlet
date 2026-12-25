"""Turns the game's own duty recording (a .dat from the replay folder) into the text record that
rec2fight.py reads, so a fight can be rebuilt from a recording without playing it back in game.

usage: dat2rec.py <replay.dat> <out.log> [--center X,Z]

The file is a header and then every packet the client was sent, each with its time. Packet kinds are
numbered differently every patch; they are told apart here by size and by what they hold, and the
table in KINDS is for the patch these recordings were made on (7.4x, December 2026). `--scan` prints
the size/count table to re-derive it for another patch.
"""
import csv, math, struct, sys
from collections import defaultdict, Counter

DATA = "/home/claude/datamine/"
KINDS = {842: "effect1", 872: "effect8", 700: "effect16", 804: "cast", 373: "control", 846: "controlself", 639: "controltarget",
         962: "move", 939: "setpos", 300: "npc", 209: "npc", 805: "free", 605: "result", 568: "object", 157: "statuslist", 525: "hp", 294: "hpafter", 185: "yell", 334: "mapeffect", 313: "weather"}
# The same for a recording from before that patch (7.4, June 2026): told by which cast packet it holds.
JUNE = {915: "effect1", 211: "effect8", 167: "effect16", 758: "cast", 488: "control", 457: "controlself", 637: "controltarget",
        950: "move", 655: "setpos", 619: "npc", 733: "free", 215: "result", 437: "object", 838: "statuslist", 222: "hp", 596: "hpafter", 613: "yell", 951: "mapeffect", 305: "weather"}
PETS = {"Carbuncle", "Eos", "Selene", "Seraph", "Earthly Star", "Solar Bahamut", "Emerald Garuda", "Topaz Titan", "Ruby Ifrit", "Emerald Carbuncle",
        "Topaz Carbuncle", "Ruby Carbuncle", "Demi-Phoenix", "Demi-Bahamut", "Automaton Queen", "Rook Autoturret", "Living Shadow", "Esteem", "Bunshin",
        "Liturgic Bell", "Garuda-Egi", "Titan-Egi", "Ifrit-Egi"}

def table(name, col=1):
    out = {}
    try:
        for r in csv.reader(open(DATA + name + ".csv", encoding="utf-8-sig")):
            if r and r[0].isdigit(): out[int(r[0])] = r[col]
    except FileNotFoundError: pass
    return out

def records(path):
    d = open(path, "rb").read()
    if d[:11] != b"FFXIVREPLAY": sys.exit("not a duty recording")
    p = 0x364
    while p + 12 <= len(d):
        op, ln, ms, obj = struct.unpack_from("<HHII", d, p)
        if p + 12 + ln > len(d): break
        yield ms / 1000.0, op, obj, d[p + 12:p + 12 + ln]
        p += 12 + ln

def coord(v): return v * 2000.0 / 65535.0 - 1000.0
def compass(v16):
    """A packed facing as a compass bearing (0 north, clockwise), the way the recorder writes it."""
    r = v16 / 65535.0 * 2 * math.pi - math.pi
    return round((180.0 - math.degrees(r)) % 360.0) % 360

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src, dst = args[0], args[1]
    off = (0.0, 0.0)
    for a in sys.argv[1:]:
        if a.startswith("--shift="): off = tuple(float(x) for x in a[8:].split(","))
    actions, statuses, bnames = table("Action"), table("Status"), table("BNpcName")
    # A player's job, from the actions they use (the recording does not always say it outright).
    hdr = next(csv.reader(open(DATA + "Action.csv", encoding="utf-8-sig")))
    action_job = table("Action", hdr.index("ClassJob"))
    parent = {19: 1, 20: 2, 21: 3, 22: 4, 23: 5, 24: 6, 25: 7, 27: 26, 28: 26, 30: 29}
    used = defaultdict(Counter)

    def job_of(e):
        c = used.get(e)
        if not c: return 0
        best = c.most_common(1)[0][0]
        # A base class's action is the job's too: pick the job that shares it, if one shows up.
        for job, base in parent.items():
            if base == best and c.get(job): return job
        return {v: k for k, v in parent.items()}.get(best, best) if best in parent.values() and best != 26 else best
    talk, yell = table("InstanceContentTextData"), table("NpcYell")
    if "--scan" in sys.argv:
        c = Counter((op, len(b)) for _, op, _, b in records(src))
        for (op, ln), n in c.most_common(60): print(op, ln, n, KINDS.get(op, ""))
        return

    seen = Counter(op for _, op, _, b in records(src) if len(b) == 32)
    if seen[758] > seen[804]: KINDS.clear(); KINDS.update(JUNE)
    out = open(dst, "w", encoding="utf-8")
    out.write(f"# Gauntlet duty record from the game's duty recording {src.split('/')[-1]}\n")
    out.write("# t = seconds since combat began (negative before). Positions are x,z; rotation in degrees, 0 = north, clockwise.\n")
    npc = {}        # entity -> dict(base, name, hp, max, x, z, f, targetable)
    pc = {}         # entity -> dict(job, hp, max, x, z)
    casting = {}
    fighting, t0, pulls = False, 0.0, 0
    armed = False   # the duty has (re)started and the next hostile action opens a pull
    stood = {}
    have = {}       # (target, status, source) -> seen, so a refresh is not written twice
    objects = {}    # entity -> (EObj id, x, z): arena objects (puddles, neurolinks)
    object_extra = {}   # entity -> the rest of its spawn: height, layout, director, timeline state, rotation

    def P(x, z): return f"{x + off[0]:.2f},{z + off[1]:.2f}"
    def who(e):
        if e in (0, 0xE0000000): return "none"
        if e >> 24 == 0x10: return f'"P{e:X}"/{e:X}'
        if e in npc and npc[e]["name"]: return f'"{npc[e]["name"]}"#{npc[e]["base"]:X}/{e:X}'
        return f"?/{e:X}"
    def line(t, text): out.write(f"{(t - t0) if fighting else -1:8.2f} {text}\n")
    pets = {p.lower() for p in PETS}
    def hostile(e): return e in npc and npc[e]["name"].lower() not in pets and npc[e]["name"] != ""
    weather = [(0, 0.0)]
    told_hp = {}
    def boss_hp(t, e):
        """A big enemy's health, each time it has moved by half a percent."""
        n = npc[e]
        if not fighting or n["max"] < 1000000 or not hostile(e): return
        if abs(told_hp.get(e, -1e12) - n["hp"]) < n["max"] * 0.005 and n["hp"] != 0: return
        told_hp[e] = n["hp"]
        line(t, f'health {who(e)} {n["hp"]}/{n["max"]}')
    def begin(t):
        nonlocal fighting, t0, pulls
        fighting, t0 = True, t; pulls += 1
        stood.clear(); have.clear()
        line(t, "combat begins")
        if weather[0][0]: line(t, f"weather {weather[0][0]} 0.00")
        for e, p in pc.items(): line(t, f'present {who(e)} job {job_of(e) or p["job"]} lv 100 hp {p["hp"]}/{max(p["max"], p["hp"])} at {P(p["x"], p["z"])}')
        for ent, (eobj, ox, oz) in objects.items():
            if eobj > 2000000: line(t, f"object {eobj} {ent:X} at {P(ox, oz)}{object_extra.get(ent, '')}")
        for e, n in npc.items():
            if not (n["alive"] and hostile(e)): continue
            if n["targetable"] and n["max"] > 1000: line(t, f'present {who(e)} job 0 lv 100 hp {n["hp"]}/{n["max"]} at {P(n["x"], n["z"])}')
            # Everything else already on the field when the pull starts.
            else: line(t, f'appears {who(e)} BattleNpc at {P(n["x"], n["z"])} facing {n["f"]} radius 0.00 targetable False model 0 anim 0/0 flags {n["flags"]} hp {n["max"]}')
    def end(t):
        nonlocal fighting
        if fighting: line(t, "combat ends")
        fighting = False
        # A reset brings everything back afresh: nothing from the pull that just ended is still there.
        for n in npc.values(): n["alive"] = False
        objects.clear()

    for t, op, obj, b in records(src):
        kind = KINDS.get(op)
        if kind is None: continue
        if kind == "npc" and len(b) >= 524 and obj >> 24 != 0x10:
            base, name = struct.unpack_from("<II", b, 64)
            hp, mx = struct.unpack_from("<II", b, 92)
            x, y, z = struct.unpack_from("<fff", b, 512)
            f = compass(struct.unpack_from("<H", b, 114)[0])
            flags = struct.unpack_from("<I", b, 100)[0]
            npc[obj] = dict(base=base, name=bnames.get(name, "").strip() if name else "", hp=hp, max=mx, x=x, z=z, f=f,
                            targetable=flags & 0x2000B == 0, alive=True, flags=flags)
            npc[obj]["name"] = npc[obj]["name"][:1].upper() + npc[obj]["name"][1:] if npc[obj]["name"] else ""
            if fighting and hostile(obj):
                line(t, f'appears {who(obj)} BattleNpc at {P(x, z)} facing {f} radius 0.00 targetable {"True" if npc[obj]["targetable"] else "False"} model 0 anim 0/0 flags {flags} hp {mx}')
        elif kind == "object" and len(b) >= 64:
            eobj = struct.unpack_from("<I", b, 4)[0]; ent = struct.unpack_from("<I", b, 8)[0]
            x, y, z = struct.unpack_from("<fff", b, 52)
            objects[ent] = (eobj, x, z)
            lay, ev = struct.unpack_from("<II", b, 12); rot = struct.unpack_from("<H", b, 34)[0]; tl = struct.unpack_from("<H", b, 44)[0]
            object_extra[ent] = f" y {y:.2f} layout {lay:X} event {ev:X} timeline {tl} targetable {b[2]} rot {rot}"
            if fighting and eobj > 2000000: line(t, f"object {eobj} {ent:X} at {P(x, z)}{object_extra[ent]}")
        elif kind == "free" and len(b) >= 8:
            e = struct.unpack_from("<I", b, 4)[0]
            if e in objects:
                eobj = objects.pop(e)[0]
                if fighting and eobj > 2000000: line(t, f"object- {eobj} {e:X}")
            if e in npc and npc[e]["alive"]:
                npc[e]["alive"] = False
                if fighting and hostile(e): line(t, f"gone {who(e)}")
        elif kind == "move" and len(b) >= 12:
            x, z = coord(struct.unpack_from("<H", b, 6)[0]), coord(struct.unpack_from("<H", b, 10)[0])
            f = compass(struct.unpack_from("<H", b, 0)[0])
            if obj in npc and obj >> 24 != 0x10:
                n = npc[obj]; moved = math.hypot(n["x"] - x, n["z"] - z)
                if fighting and hostile(obj) and (moved > 1.5 or abs((n["f"] - f + 180) % 360 - 180) > 28 and n["targetable"]):
                    line(t, f"moves {who(obj)} to {P(x, z)} facing {f}"); n["lx"], n["lz"] = x, z
                n["x"], n["z"], n["f"] = x, z, f
            elif obj >> 24 == 0x10:
                p = pc.setdefault(obj, dict(job=0, hp=0, max=0, x=x, z=z)); p["x"], p["z"] = x, z
                last = stood.get(obj)
                if fighting and (last is None or (last[0] - x) ** 2 + (last[1] - z) ** 2 > 1.0):
                    stood[obj] = (x, z); line(t, f"stands {who(obj)} at {P(x, z)}")
        elif kind == "setpos" and len(b) >= 20:
            x, y, z = struct.unpack_from("<fff", b, 8); f = compass(struct.unpack_from("<H", b, 0)[0])
            if obj in npc and obj >> 24 != 0x10:
                npc[obj]["x"], npc[obj]["z"], npc[obj]["f"] = x, z, f
                if fighting and hostile(obj): line(t, f"moves {who(obj)} to {P(x, z)} facing {f}")
            elif obj >> 24 == 0x10: pc.setdefault(obj, dict(job=0, hp=0, max=0, x=x, z=z)).update(x=x, z=z)
        elif kind == "hp" and len(b) >= 4:
            hp = struct.unpack_from("<I", b, 0)[0]
            if obj in npc and obj >> 24 != 0x10: npc[obj]["hp"] = hp; boss_hp(t, obj)
            elif obj >> 24 == 0x10: pc.setdefault(obj, dict(job=0, hp=0, max=0, x=0.0, z=0.0))["hp"] = hp
        elif kind == "cast" and len(b) >= 30:
            aid = struct.unpack_from("<I", b, 4)[0] or struct.unpack_from("<H", b, 0)[0]
            secs = struct.unpack_from("<f", b, 8)[0]; target = struct.unpack_from("<I", b, 12)[0]
            f = compass(struct.unpack_from("<H", b, 16)[0])
            x, z = coord(struct.unpack_from("<H", b, 24)[0]), coord(struct.unpack_from("<H", b, 28)[0])
            if hostile(obj):
                if not fighting and armed and target >> 24 == 0x10: begin(t)
                if fighting: line(t, f'cast {who(obj)} {aid} "{actions.get(aid, "")}" {secs:.2f}s at {P(x, z)} facing {f} on {who(target)}' + (f" omen {b[3] / 10:.1f}" if b[3] else ""))
        elif kind in ("effect1", "effect8", "effect16"):
            n = {"effect1": 1, "effect8": 8, "effect16": 16}[kind]
            aid = struct.unpack_from("<I", b, 8)[0]
            if obj >> 24 == 0x10:
                try:
                    j = int(action_job.get(aid, "0"))
                    if j > 0: used[obj][j] += 1
                except ValueError: pass
            f = compass(struct.unpack_from("<H", b, 26)[0]); count = b[33]
            targets = [struct.unpack_from("<I", b, 42 + n * 64 + 6 + i * 8)[0] for i in range(min(count, n))]
            enemy = hostile(obj)
            if not fighting and armed:
                # A pull opens with the first blow between the party and an enemy.
                if (enemy and any(x >> 24 == 0x10 for x in targets)) or (obj >> 24 == 0x10 and any(hostile(x) for x in targets) and any(b[42 + i * 64] in (3, 5, 6) for i in range(len(targets)))):
                    begin(t)
            if not (fighting and enemy): continue
            me = npc[obj]
            line(t, f'action {who(obj)} {aid} "{actions.get(aid, "")}" from {P(me["x"], me["z"])} facing {f} aimed 0.00,0.00 targets {len(targets)}')
            for i, target in enumerate(targets):
                parts = []
                for k in range(8):
                    ty, p0, p1, p2, p3, p4, val = struct.unpack_from("<BBBBBBH", b, 42 + i * 64 + k * 8)
                    if ty in (3, 5, 6): parts.append(f'damage {val + (p3 << 16 if p4 & 0x40 else 0)} {"magic" if p1 & 0xF == 5 else "physical"}')
                    elif ty == 14: parts.append(f'gives {val} "{statuses.get(val, "")}"')
                    elif ty in (32, 33): parts.append(f"effect {ty} {val} [{p0} {p1} {p2} {p3} {p4}]")
                text = "; ".join(parts) if parts else "effect 0 0 [0 0 0 0 0]"
                if target >> 24 == 0x10:
                    p = pc.setdefault(target, dict(job=0, hp=0, max=0, x=0.0, z=0.0))
                    text += f' | job {p["job"]} lv 100 hp {p["hp"]}/{max(p["max"], 1)} shield 0% at {P(p["x"], p["z"])} holding []'
                line(t, f"  -> {who(target)}: {text}")
        elif kind == "result" and len(b) >= 28:
            target = struct.unpack_from("<I", b, 8)[0]; hp, mx = struct.unpack_from("<II", b, 12)
            if target >> 24 == 0x10:
                p = pc.setdefault(target, dict(job=0, hp=0, max=0, x=0.0, z=0.0)); p["hp"], p["max"], p["job"] = hp, mx, b[24]
            for i in range(min(b[25], 4)):
                o = 28 + i * 16
                if o + 16 > len(b): break
                sid, par = struct.unpack_from("<HH", b, o + 2); dur = struct.unpack_from("<f", b, o + 8)[0]; source = struct.unpack_from("<I", b, o + 12)[0]
                if fighting and sid and (hostile(source) or source in (0, 0xE0000000) or hostile(target)) and t - have.get((target, sid), -99) > 2.0:
                    have[(target, sid)] = t; have[(target, sid, "list")] = t
                    line(t, f'status+ {who(target)} {sid} "{statuses.get(sid, "")}" {abs(dur):.2f}s param {par} from {who(source)}')
        elif kind == "statuslist" and len(b) >= 740:
            if not fighting: continue
            for i in range(60):
                sid, par, dur, source = struct.unpack_from("<HHfI", b, 20 + i * 12)
                if not sid or sid not in statuses or not (hostile(source) or source == 0xE0000000) or not (0 <= abs(dur) < 100000): continue
                if t - have.get((obj, sid), -99) < 1.5 or (obj, sid, "list") in have: continue
                have[(obj, sid)] = t; have[(obj, sid, "list")] = t
                line(t, f'status+ {who(obj)} {sid} "{statuses.get(sid, "")}" {abs(dur):.2f}s param {par} from {who(source)}')
        elif kind == "hpafter" and len(b) >= 16:
            actor, hp = struct.unpack_from("<II", b, 8)
            if actor in npc: npc[actor]["hp"] = hp; boss_hp(t, actor)
            elif actor in pc: pc[actor]["hp"] = hp
        elif kind == "weather" and len(b) >= 8:
            weather[0] = (b[0], struct.unpack_from("<f", b, 4)[0])
            if fighting: line(t, f"weather {b[0]} {weather[0][1]:.2f}")
        elif kind == "mapeffect" and len(b) >= 9:
            state, timeline = struct.unpack_from("<HH", b, 4); index = b[8]
            if fighting: line(t, f"mapeffect index {index} (0x{index:02X}) state 0x{state:04X} timeline 0x{timeline:04X} => 0x{timeline:04X}{state:04X}")
        elif kind in ("control", "controlself", "controltarget") and len(b) >= 20:
            cat = struct.unpack_from("<H", b, 0)[0]; p1, p2, p3, p4 = struct.unpack_from("<IIII", b, 4)
            if obj in objects and objects[obj][0] > 2000000 and fighting and kind == "control":
                line(t, f"objctl {obj:X} {objects[obj][0]} category {cat} {p1} {p2} {p3} {p4}")
                continue
            if kind == "controlself":
                if cat == 0x6D:
                    if p2 in (0x40000001, 0x40000006): armed = True
                    elif p2 in (0x40000005, 0x40000003, 0x40000002): end(t); armed = False
                continue
            if cat == 21 and fighting:
                have.pop((obj, p1), None); have.pop((obj, p1, "list"), None)
                line(t, f'status- {who(obj)} {p1} "{statuses.get(p1, "")}" after 0.00s (last showed 0.00s)')
            elif cat == 54 and obj in npc:
                npc[obj]["targetable"] = p1 != 0
                if fighting and hostile(obj): line(t, f'targetable {who(obj)} {"True" if p1 else "False"}')
            elif not fighting: continue
            elif cat == 34: line(t, f"icon {who(obj)} {p1}")
            elif cat == 35: line(t, f"tether {who(obj)} id {p2} to {who(p3)}")
            elif cat == 47: line(t, f"tether- {who(obj)}")
            elif cat in (407, 62, 63, 49, 48, 503, 36, 39) and hostile(obj): line(t, f"control {who(obj)} category {cat} {p1} {p2} {p3} {p4}")
        elif kind == "yell" and len(b) >= 16 and fighting:
            actor, _, name, text = struct.unpack_from("<IIII", b, 0)
            words = " ".join((yell.get(text) or talk.get(text) or "").replace('"', "'").split())
            line(t, f'say {who(actor)} {"NpcYell" if text in yell else "InstanceContentTextData"} {text} "{words}"')
    end(t)
    out.close()
    print(f"{pulls} pulls written to {dst}")

if __name__ == "__main__": main()
