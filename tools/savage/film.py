"""Draws a bot pull from above, as a video: what the game is told to show, where everyone is, what hits whom.

    film.py <key> <film.json> <out.mp4> --data <sheets> [--stills t,t,...]

film.json comes from the harness (--film). It is a diagram, not the game's picture. A hit that nothing on the screen
explains is drawn as a dashed white outline, so it stands out.
"""
import bisect, cairocffi as cairo, csv, gzip, json, math, os, subprocess, sys
from collections import defaultdict
from multiprocessing import Process
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, "..", "..", "AnoMech", "Gauntlet")
W, H, FPS, A = 1280, 720, 30, 720
args = sys.argv[1:]
def opt(n, d=None):
    if n in args: i = args.index(n); v = args[i + 1]; del args[i:i + 2]; return v
    return d
sheets, stills = opt("--data"), opt("--stills")
key, src, dst = args[:3]
DRAWN = {int(k): v for k, v in json.load(open(os.path.join(here, "drawn.json"))).items()}
book = json.load(gzip.open(os.path.join(root, "Replays", key + ".json.gz"))); fight = json.load(open(os.path.join(root, "Fights", key + ".json")))
film = json.load(open(src)); EV, WHO, PARTS, END, ROLLS = [], {}, [], 0.0, []
for s_, seg in enumerate(film["Segments"]):      # its stretches end to end
    if not seg["Variants"]: continue
    V = seg["Variants"][0]; ROLLS.append((END, s_, V["Actors"].get("_rolled", {}).get("Name"))); PARTS.append((END, seg["Name"])); WHO.update(V["Actors"])
    for e in V["Events"]:
        if e["t"] < 0 and s_: continue
        if e["k"] == "cast": e["s"] = min(e["s"], max(0.0, V["Length"] - e["t"]))      # nobody goes on casting into the next stretch
        e["t"] += END; EV.append(e)
    END += V["Length"]
EV.sort(key=lambda e: e["t"])
CX, CZ = book["Center"]; R = fight["ArenaRadius"]; SQ = fight.get("SquareArena"); K = (A / 2 - 26) / (R + 3.0)
NAMES = {int(r[0]): r[1] for r in csv.reader(open(os.path.join(sheets, "Action.csv"), encoding="utf-8-sig")) if r[0].isdigit()}
NAMES.update({46297: "(clones move)", 46365: "(into the tear)", 46366: "(out of the tear)", 40244: "(head leaves)", 40177: "Hallowed Wings", 40178: "Hallowed Wings"})
ROOMS = [(at_, book["Segments"][n].get("Radius") or R, book["Segments"][n].get("Square", SQ) if book["Segments"][n].get("Radius") else SQ) for at_, n, _ in ROLLS]; K = (A / 2 - 26) / (max([R] + [x[1] for x in ROOMS]) + 3.0)
def room(t):
    """The room as it is at this moment: its size and shape can change with the phase."""
    global R, SQ
    _, R, SQ = next((x for x in reversed(ROOMS) if x[0] <= t), ROOMS[0] if ROOMS else (0, R, SQ))
JUMPS = [(0, "Pull")] + [(j["At"], j["Name"]) for j in fight.get("Jumps") or []]
if len(PARTS) > 1: JUMPS = PARTS
RED, ORANGE, GOLD, VIOLET, WHITE = (1, .32, .3), (1, .55, .15), (1, .86, .42), (.66, .42, 1), (1, 1, 1)
ROLE = {"T": (.35, .58, 1), "H": (.35, .85, .5), "D": (1, .42, .42)}
MARKS = [("A", (.95, .3, .3)), ("B", (.95, .8, .25)), ("C", (.3, .65, 1)), ("D", (.75, .45, 1)), ("1", (.95, .3, .3)), ("2", (.95, .8, .25)), ("3", (.3, .65, 1)), ("4", (.75, .45, 1))]
TOWER = {120: 1, 205: 1, 335: 2, 336: 3, 337: 4, 487: 1}
NUMBER = {**{79 + i: i + 1 for i in range(8)}, 336: 1, 337: 2, 338: 3, 339: 4, 437: 5, 438: 6, 439: 7, 440: 8, 334: 1, 335: 2}
# What the clones, orbs and mirrors are, where the sheets give them no name of their own.
LOOKS = {16117: ("Light mirror", GOLD, 1.0), 16118: ("Dark mirror", VIOLET, 1.0), 16119: ("Light orb", GOLD, 1.1), 16120: ("Dark orb", VIOLET, 1.1), 16121: ("Cylinder", WHITE, 1.0), 17832: ("Hourglass", (.8, .75, .55), 1.3), 17837: ("Hourglass", (.8, .75, .55), 1.3), 17836: ("Dragon head", (.55, .85, .8), 1.5)}
# Debuffs worth a badge over whoever holds them: (short name, colour).
BLUE, GREEN = (.35, .7, 1), (.45, .9, .55)
LOOKS.update({8160: ("orb", (1, .75, .3), 1.0), 19210: ("", (.45, .85, .8), 1.15), 19211: ("Tear", VIOLET, 1.2)})
CLONES = {368: (RED, "DEFAM"), 369: (BLUE, "STACK")}      # what a clone's tether will do
METEORS = {0x1EBF25: ("WIND", (.6, .95, .75)), 0x1EBF26: ("DARK", VIOLET), 0x1EBF27: ("EARTH", (.85, .7, .4)), 0x1EBF28: ("FIRE", (1, .4, .25))}
HELD = {2222: ("NISI A", GOLD), 2223: ("NISI B", BLUE), 2137: ("NISI C", VIOLET), 2138: ("NISI D", GREEN), 2142: ("WATER", (.3, .55, 1)), 2143: ("THUNDER", GOLD), 1121: ("ALONE", RED), 1122: ("STACK", BLUE), 1123: ("NEAR", GREEN), 1124: ("FAR", ORANGE), 700: ("THROTTLE", RED),
        2152: ("LED", GOLD), 2153: ("LIGHT", (1, 1, .8)), 2154: ("DRIVEN", VIOLET), 2155: ("DARK", (.5, .35, .8)), 2165: ("PRISON", WHITE), 1664: ("STACK", BLUE), 1665: ("BIG AOE", RED), 1666: ("ROT", VIOLET), 1670: ("DEFECT", GOLD), 1671: ("DOOM", (1, .25, .6)), 1667: ("safe: stack", GREEN), 1668: ("safe: aoe", GREEN), 1669: ("safe: rot", GREEN),
        2455: ("FIRE", ORANGE), 2462: ("ICE", (.6, .9, 1)), 2454: ("STACK", BLUE), 2456: ("EYE", VIOLET), 2460: ("ERUPT", RED), 2461: ("WATER", (.3, .55, 1)), 3263: ("CLAW", (1, .35, .3)), 3264: ("FANG", (.4, .65, 1)), 2463: ("AERO", GREEN), 4174: ("QUIETUS", VIOLET), 4208: ("RETURN", GOLD), 2464: ("RETURN", GOLD), 2452: ("SAVED", GOLD), 4163: ("STUN", WHITE)}
RADIUS = {2461: 6, 2460: 6, 2463: 15, 1665: 20, 1664: 5, 1666: 5, 2455: 8, 2454: 6}      # shown round the holder over the last two seconds
HELD.update({3323: ("DARK DOWN", VIOLET), 3364: ("DOOM", (1, .25, .6)), 4164: ("LIGHT DOWN", GOLD), 4766: ("FAR", GREEN), 4767: ("NEAR", VIOLET), 4768: ("DON'T MOVE", (1, .4, .25))})
if key.startswith("waltz"):
    HELD.update({2463: ("AERO", (1, .4, .3)), 4166: ("POWDER", GOLD), 1668: ("no aero", GREEN), 1667: ("no powder", GREEN)}); RADIUS.update({2463: 15, 4166: 5})
    NAMES.update({int(k): v["Name"] for k, v in book["Actions"].items() if v["Name"] and not v.get("Auto")})
    TOLD = {40237: 1, 40320: 2}
SEATS = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"]
frames = [e for e in EV if e["k"] == "film"]
TIMES = [f["t"] for f in frames]
END_OF = {}      # when each object on the floor goes: as it is told to, or as the next stretch clears it
for e in EV:
    if e["k"] == "obj":
        END_OF[id(e)] = min([x["t"] for x in EV if x["k"] == "unobj" and x["id"] == e["id"] and x["a"] == e["a"] and x["t"] >= e["t"]] + [a for a, _ in PARTS if a > e["t"] + .01] + [1e9])
by = defaultdict(list)
for e in EV: by[e["k"]].append(e)
hidden = lambda a: WHO.get(a, {}).get("Hidden", True)
base = lambda a: WHO.get(a, {}).get("Base", 0)
BOSS = next(a for a in WHO if base(a) == fight["Phases"][0]["BossBaseId"])
# Each phase's own boss: the first of its kind on the field in it.
LEADS = set()
if fight["TerritoryId"] not in (733, 1363):
    for n, sg in enumerate(book["Segments"]):
        v = sg["Variants"][0]; kind = v["Actors"][v["Boss"]]["Base"] if v.get("Boss") else 0
        first = next((e["a"] for e in by["spawn"] if e["a"].startswith(f"{n}.0:") and base(e["a"]) == kind), None)
        LEADS |= {first} if first else {a for a in WHO if a.startswith(f"{n}.0:") and base(a) == kind}
MAIN = {a for a in WHO if a == BOSS or len(PARTS) > 1 and not hidden(a) and (base(a) in (8159, 8161, 8168) or a in LEADS)}
UCOB = fight["TerritoryId"] == 733
if UCOB and not film["Waymarks"]: film["Waymarks"] = [[4, 0, -8], [5, -6.93, 4], [6, 6.93, 4], [7, 0, 9]]
PUDS = {0x1EBC4F: ("light", (.95, .9, .6), 6.0), 0x1EA1CB: ("ray", (.7, .9, 1), 4.0)}
GROUND = {**(PUDS if fight["TerritoryId"] == 1238 else {}), **{2001151: ("neurolink", (.45, .8, 1), 2.0), 2001150: ("fire", (1, .35, .15), 4.0), 2001168: ("twister", (.75, .95, .85), 1.4), 2003393: ("hypernova", (.5, .3, .8), 5.0)}} if UCOB else (PUDS if fight["TerritoryId"] == 1238 else {})
# From the fight as written: floor that kills, and who has left the field for a while (warp start, warp end).
ZONES, AWAY = [], defaultdict(list)
for off, n, who in ROLLS:
    for v in book["Segments"][n]["Variants"]:
        if v["Source"] != who: continue
        for e in v["Events"]:
            if e["k"] == "zone" and e.get("v") and not e.get("at") and e["n"] in ("circle", "donut"): ZONES.append((off + e["t"], off + (e["t"] + e["d"] if e.get("d") else 1e9), e))
for e in by["ctl"]:
    if e.get("c") != 407: continue
    if e["p"][0] in (7737, 7738, 4581): AWAY[e["a"]].append([e["t"], 1e9])
    if e["p"][0] in (7747, 4561) and AWAY[e["a"]]: AWAY[e["a"]][-1][1] = min(AWAY[e["a"]][-1][1], e["t"])
if fight["TerritoryId"] not in (733, 1363):
    for sg in book["Segments"]:
        for i in sg["Variants"][0]["Actors"].values():      # each kind of add by its name
            if not i.get("Hidden") and i["Base"] not in LOOKS and (i.get("Add") or i["Name"] in ("Bomb Boulder", "Granite Gaol", "Aetheroplasm", "Ultimaplasm")): LOOKS[i["Base"]] = (i["Name"], (.6, .75, .6), 1.5)
def name(i):
    # (the newest fights' names are placeholders in the sheets: the fight's own file has them)
    said = [x for x in (NAMES.get(i), book["Actions"].get(str(i), {}).get("Name")) if x and not x.startswith("_rsv_")]
    return said[0] if said else f"#{i}"

def tint(i):
    d = DRAWN.get(i, [0] * 5 + [""])
    return GOLD if d[3] in (482, 483) else VIOLET if d[3] in (484, 485, 486, 501) else None

# Each moment's hits together, for the list at the side.
FEED = []
for e in by["act"]:
    info = book["Actions"].get(str(e["id"]), {})
    if info.get("Auto"): continue
    seen = not hidden(e["a"]); hits = e["hits"]
    if not (hits or seen or info.get("Base")): continue
    line = next((f for f in FEED if abs(f[0] - e["t"]) < 1.3 and f[1] == name(e["id"])), None)
    if line: line[2] |= set(hits); line[3] |= seen
    else: FEED.append([e["t"], name(e["id"]), set(hits), seen, info.get("Base", 0) > 0])
# Hourglasses turning (a status on an enemy is not in the pull's record: from the fight as written).
TURNS = []
roll = next((v for v in book["Segments"][0]["Variants"] if v["Source"] == WHO.get("_rolled", {}).get("Name")), None)
if roll:
    where = {e["a"]: (e["x"], e["z"]) for e in roll["Events"] if e["k"] == "spawn"}
    for e in roll["Events"]:
        if e["k"] == "status" and e["id"] == 2970:
            x, z = where[e["who"]]; a = next((n for n, v in frames[len(frames) // 2]["e"].items() if math.hypot(v[0] - x, v[1] - z) < .6), None)
            if key.startswith("waltz"): f = next((f for f in frames if f["t"] >= e["t"]), frames[-1]); a = next((n for n in f["e"] if base(n) == 17837), None)
            if a: TURNS.append(dict(t=e["t"], who=a, par=e["par"], d=e["d"] if key.startswith("waltz") else 14))
VANISH = {}
for e in by["act"]:
    if "/hide/" in DRAWN.get(e["id"], [0] * 5 + [""])[5] and not hidden(e["a"]): VANISH.setdefault(e["a"], []).append((e["t"], min((x["t"] for k in ("act", "cast") for x in by[k] if x["a"] == e["a"] and x["t"] > e["t"] + .5), default=1e9)))
POSED = defaultdict(list)
for e in by["act"]:
    if not hidden(e["a"]) and not book["Actions"].get(str(e["id"]), {}).get("Auto"): POSED[e["a"]].append((e["t"], name(e["id"])))
# A hit is explained by a marker shown over it, or by an effect of its own, or by somebody seen doing something then.
def explained(e):
    d = DRAWN.get(e["id"], [0] * 5 + [""])
    if d[3] and any(c["a"] == e["a"] and c["id"] == e["id"] and 0 < e["t"] - c["t"] < 20 for c in by["cast"]): return True
    if d[4] or (d[5] and "hitclip" not in d[5] and "[SKL_ID]" not in d[5]): return True
    return any(abs(t - e["t"]) < 1.6 for a in POSED for t, _ in POSED[a])


HOLDS = defaultdict(list)      # seat -> [(from, until, status)]
for e in by["status"]:
    if e["id"] in HELD and e["who"] in SEATS:
        off = min((x["t"] for x in by["lost"] if x["who"] == e["who"] and x["id"] == e["id"] and x["t"] >= e["t"] - .01), default=1e9); HOLDS[e["who"]].append((e["t"], min(e["t"] + (e["d"] or 999), off), e["id"], e["d"]))
SAVED = [(e["t"], e["t"] + e["d"], e["who"]) for e in by["status"] if e["id"] == 2452]
def held(s, t): return sorted({i: (u, i, d) for f, u, i, d in HOLDS[s] if f <= t < u}.values())


def pos(x, z): return A / 2 + (x - CX) * K, A / 2 + (z - CZ) * K
def lerp(a, b, k): return a + (b - a) * k
def state(t):
    i = max(0, bisect.bisect_right(TIMES, t) - 1)
    while i + 1 < len(frames) and frames[i + 1]["t"] <= t: i += 1
    while i > 0 and frames[i]["t"] > t: i -= 1
    a, b = frames[i], frames[min(i + 1, len(frames) - 1)]
    k = 0 if a is b else min(1, max(0, (t - a["t"]) / max(.001, b["t"] - a["t"])))
    def mix(p, q):
        out = {}
        for n, v in p.items():
            w = q.get(n, v); turn = math.remainder(w[2] - v[2], 2 * math.pi)
            out[n] = (lerp(v[0], w[0], k), lerp(v[1], w[1], k), v[2] + turn * k, v[3])
        return out
    return mix(a["p"], b["p"]), mix(a["e"], b["e"])


class Pen:
    def __init__(self): self.s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); self.c = cairo.Context(self.s)
    def text(self, s, x, y, size=15, col=WHITE, a=1.0, bold=False, mid=False, right=False):
        c = self.c; c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size)
        w = c.text_extents(s)[4]; c.move_to(x - (w / 2 if mid else w if right else 0), y); c.set_source_rgba(*col, a); c.show_text(s); return w
    def disc(self, x, y, r, col, a=1.0, line=0):
        self.c.new_path(); self.c.arc(x, y, r, 0, 7); self.c.set_source_rgba(*col, a)
        if line: self.c.set_line_width(line); self.c.stroke()
        else: self.c.fill()
    def shape(self, kind, x, z, f, info, col, fill, edge, dash=False):
        """On the floor, from world coordinates; f as the game has it."""
        c = self.c; px, py = pos(x, z); c.save(); c.new_path(); c.translate(px, py)
        if kind == "circle": c.arc(0, 0, info["Radius"] * K, 0, 7)
        elif kind == "donut": c.arc(0, 0, info["Radius"] * K, 0, 2 * math.pi); c.close_path(); c.new_sub_path(); c.arc_negative(0, 0, info["Inner"] * K, 2 * math.pi, 0); c.close_path()
        else:
            c.rotate(-f)      # its own +z is ahead
            if kind == "cone": a = info["HalfAngle"] * math.pi / 180; c.move_to(0, 0); c.arc(0, 0, info["Length"] * K, math.pi / 2 - a, math.pi / 2 + a); c.close_path()
            else:
                w, l = info["HalfWidth"] * K, info["Length"] * K; c.rectangle(-w, -l if kind in ("rect2", "cross") else 0, 2 * w, 2 * l if kind in ("rect2", "cross") else l)
                if kind == "cross": c.rectangle(-l, -w, 2 * l, 2 * w)
        c.restore()
        if kind == "donut": c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.set_source_rgba(*col, fill); c.fill_preserve(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
        c.set_source_rgba(*col, edge); c.set_line_width(2); c.set_dash([7, 6] if dash else []); c.stroke(); c.set_dash([])


def omen_shape(i):
    ct, far, wide = DRAWN[i][:3]
    if ct in (2, 5): return "circle", dict(Radius=far)
    if ct == 10: b = book["Actions"].get(str(i), {}); return "donut", dict(Radius=far, Inner=b.get("Inner") or far * .4)
    if ct in (3, 13): b = book["Actions"].get(str(i), {}); return "cone", dict(Length=far, HalfAngle=b.get("HalfAngle") or 45)
    if ct in (4, 12, 8): return "rect", dict(Length=far, HalfWidth=wide / 2)
    if ct == 11: return "cross", dict(Length=far, HalfWidth=wide / 2)
    return None, None


def arrow_ring(p, x, y, r, cw, col, a, t, n=3):
    c = p.c; spin = t * 1.6 * (1 if cw else -1)
    for i in range(n):
        s = spin + i * 2 * math.pi / n; e = s + (1.5 if cw else -1.5); c.new_path(); (c.arc if cw else c.arc_negative)(x, y, r, s, e); c.set_line_width(5); c.set_source_rgba(*col, a); c.stroke()
        hx, hy = x + r * math.cos(e), y + r * math.sin(e); d = e + (math.pi / 2 if cw else -math.pi / 2)
        c.move_to(hx + 13 * math.cos(d), hy + 13 * math.sin(d)); [c.line_to(hx + 10 * math.cos(d + q), hy + 10 * math.sin(d + q)) for q in (2.1, -2.1)]; c.close_path(); c.fill()


# Whose shape each player clone has: by where it stood when it was bound to them.
OWNED = []
if fight["TerritoryId"] == 1327:
    for e in by["tether"]:
        if e.get("id") == 373 and base(e["a"]) == 19210:
            f = next((f for f in frames if f["t"] >= e["t"] and e["a"] in f["e"]), None)
            if f: OWNED.append((*f["e"][e["a"]][:2], e["b"], e["t"]))


def isles(t):
    """The room's floor as two platforms (M12S), or None."""
    if fight["TerritoryId"] != 1327: return None
    last = [e for e in by["map"] if e["i"] == 33 and e["t"] <= t]
    return last[-1]["val"] if last and last[-1]["val"] in (0x00200010, 0x00800040, 0x02000040) else None


def floor_effect(p, i, val, since, t):
    """The room's own effects this knows how to draw; the rest are only named at the side."""
    if fight["TerritoryId"] == 1152 and i in (1, 2):
        cw = val == 0x00020001; x, y = A / 2, A / 2; a = min(1, since / .5); p.disc(x, y, 13 * K, VIOLET, .8 * a, 3)
        for k in (0, 1): d = (0 if i == 1 else math.pi / 2) + k * math.pi; p.disc(x + 13 * K * math.sin(d), y - 13 * K * math.cos(d), 9, VIOLET, a)
        p.disc(x, y, 9, VIOLET, a); arrow_ring(p, x, y, 13 * K + 11, cw, VIOLET, a, t, 2)
        return "Dark Current ring, turning " + ("clockwise" if cw else "counter-clockwise")
    if fight["TerritoryId"] == 1238 and 26 <= i <= 39: return None      # the hourglasses, drawn where they stand
    if fight["TerritoryId"] == 1238 and (i == 47 or 48 <= i <= 50): return None
    if fight["TerritoryId"] == 1238 and 51 <= i <= 53:
        x, y = pos(CX + (-6.06, 6.06, 0)[i - 51], CZ + (-3.5, -3.5, 7)[i - 51]); p.disc(x, y, 3 * K, (.35, .8, 1), .16); p.disc(x, y, 3 * K, (.35, .8, 1), .95, 3)
        for j in (0, 1): p.disc(x + (j - .5) * 15, y, 5, (.6, .9, 1), 1)
        return "Tower for two"
    if fight["TerritoryId"] == 1238 and i == 40: return "Time stopped (the floor frozen)" if val == 0x00200010 else None
    if fight["TerritoryId"] == 1327 and i == 33: return {0x00200010: "The room is about to break up", 0x00800040: "Two platforms", 0x02000040: "Two platforms"}.get(val)
    return f"Effect {i} ({val:08X})"


def frame(p, t):
    room(t); c = p.c; party, foes = state(t); c.set_source_rgb(.055, .06, .085); c.paint()
    # ---- the arena
    c.save(); c.new_path()
    split = isles(t); apart = split not in (None, 0x00200010)
    if SQ: c.rectangle(A / 2 - R * K, A / 2 - R * K, 2 * R * K, 2 * R * K)
    elif apart:
        for dx in (-14, 14): c.new_sub_path(); c.arc(A / 2 + dx * K, A / 2, 10 * K, 0, 7)
    else: c.arc(A / 2, A / 2, R * K, 0, 7)
    c.set_source_rgb(.115, .125, .17); c.fill_preserve(); c.clip()
    c.set_source_rgba(1, 1, 1, .045); c.set_line_width(1)
    for k in range(-30, 31, 5): c.move_to(*pos(CX + k, CZ - 40)); c.line_to(*pos(CX + k, CZ + 40)); c.move_to(*pos(CX - 40, CZ + k)); c.line_to(*pos(CX + 40, CZ + k))
    c.stroke()
    if split == 0x00200010:
        for dx in (-14, 14): c.new_path(); c.arc(A / 2 + dx * K, A / 2, 10 * K, 0, 7); c.set_source_rgba(*ORANGE, .8); c.set_line_width(2); c.set_dash([8, 6]); c.stroke(); c.set_dash([])
    for slot, x, z in film["Waymarks"]:
        n, col = MARKS[int(slot)]; x, y = pos(x, z); r = 17
        c.new_path(); c.arc(x, y, r, 0, 7) if int(slot) < 4 else c.rectangle(x - r, y - r, 2 * r, 2 * r); c.set_source_rgba(*col, .16); c.fill_preserve(); c.set_source_rgba(*col, .6); c.set_line_width(1.5); c.stroke()
        p.text(n, x, y + 7, 19, col, .75, True, True)
    # floor effects
    lit = {}
    for e in by["map"]:
        if e["t"] <= t: lit[e["i"]] = e
    on_floor = [floor_effect(p, i, e["val"], t - e["t"], t) for i, e in lit.items() if e["val"] & 0xFFFF != 4]; on_floor = [x for x in on_floor if x]
    # telegraphs
    tele = {}
    for e in by["cast"]:
        left = e["t"] + e["s"] - t
        if not (e["t"] <= t and left > -.12) or e["id"] not in DRAWN or not DRAWN[e["id"]][3]: continue
        if e["id"] in (40307, 40118) and left > 2.0: continue      # these only show at the end (Fulgent Blade)
        kind, info = omen_shape(e["id"]); om = DRAWN[e["id"]][3]; n = TOWER.get(om)
        if not kind: continue
        a = min(1, (t - e["t"]) / .25) * min(1, max(0, (left + .12) / .12)); col = tint(e["id"]) or ORANGE; k = 1 - max(0, left) / max(.1, e["s"])
        if n:
            x, y = pos(e["cx"], e["cz"]); p.disc(x, y, info["Radius"] * K, (.35, .8, 1), .14 * a); p.disc(x, y, info["Radius"] * K, (.35, .8, 1), .95 * a, 3); p.disc(x, y, info["Radius"] * K * (1 - k), (.35, .8, 1), .5 * a, 2)
            for j in range(n): p.disc(x + (j - (n - 1) / 2) * 15, y, 5, (.6, .9, 1), a)
        else: p.shape(kind, e["cx"], e["cz"], e["f"], info, col, (.13 + .16 * k) * a, .85 * a)
        label = (f"{n}-player tower" if n else name(e["id"])); tele[label] = max(tele.get(label, 0), left)
    # hits
    for e in by["act"]:
        dt = t - e["t"]
        if not 0 <= dt < .5: continue
        info = book["Actions"].get(str(e["id"]), {}); kind = info.get("Kind")
        if info.get("Auto") or not info.get("Base") or kind in (None, "none", "single", "listed", "") or kind == "circle" and info["Radius"] > 40: continue
        fade = 1 - dt / .5; at_ = info.get("Centre") == "target"; ok = explained(e); x, z = (e["x"], e["z"]) if at_ or kind in ("circle", "donut") else (e["cx"], e["cz"]) if e["x"] == 0 else (e["x"], e["z"])
        if kind in ("circle", "donut", "cone", "rect", "rect2", "cross"): p.shape(kind, x, z, e["f"] - math.radians(info.get("Skew") or 0), info, (tint(e["id"]) or (RED if ok else WHITE)), .5 * fade if ok else .05, fade, not ok)
    c.restore()
    c.new_path(); c.set_source_rgba(1, .5, .12, .9); c.set_line_width(3)
    if SQ: c.rectangle(A / 2 - R * K, A / 2 - R * K, 2 * R * K, 2 * R * K)
    elif apart:
        for dx in (-14, 14): c.new_sub_path(); c.arc(A / 2 + dx * K, A / 2, 10 * K, 0, 7)
    else: c.arc(A / 2, A / 2, R * K, 0, 7)
    c.stroke()
    for s in SEATS:
        if s not in party: continue
        for u, i, d in held(s, t):
            if i in RADIUS and u - t < 2: x, y = pos(*party[s][:2]); c.save(); c.arc(A / 2, A / 2, R * K, 0, 7) if not SQ else c.rectangle(A / 2 - R * K, A / 2 - R * K, 2 * R * K, 2 * R * K); c.clip(); p.disc(x, y, RADIUS[i] * K, HELD[i][1], .10); p.disc(x, y, RADIUS[i] * K, HELD[i][1], .6, 2); c.restore()
    for f, u, s in SAVED:
        if f <= t < u: x, y = pos(*state(f)[0][s][:2]); p.disc(x, y, 9, GOLD, .9, 2); p.text(s, x, y + 4, 9, GOLD, .9, True, True)
    for e in by["obj"]:
        if e["id"] not in METEORS: continue
        off = min((x["t"] for x in by["unobj"] if x["id"] == e["id"] and x.get("a", e["a"]) == e["a"] and x["t"] >= e["t"]), default=1e9)
        if e["t"] <= t < off: nm, col = METEORS[e["id"]]; x, y = pos(e["x"], e["z"]); p.disc(x, y, 3 * K, col, .2); p.disc(x, y, 3 * K, col, .95, 3); p.text(nm, x, y - 3 * K - 6, 12, col, 1, True, True)
    for e in by["obj"]:
        if e["id"] != 0x1EB0FF: continue      # Apocalypse's lights: each flares, curling the way they go round, ahead of the blast there
        off = min((x["t"] for x in by["unobj"] if x["id"] == e["id"] and x.get("a", e["a"]) == e["a"] and x["t"] >= e["t"]), default=1e9)
        if not e["t"] <= t < off: continue
        x, y = pos(e["x"], e["z"]); p.disc(x, y, 6, VIOLET, .5); b = max((b["t"] for b in by["octl"] if b.get("a") == e["a"] and b.get("c") == 413 and b["t"] <= t), default=-9)
        if t - b < 1.6: q = (t - b) / 1.6; p.disc(x, y, (2 + 3 * q) * K, VIOLET, .6 * (1 - q)); p.disc(x, y, (2 + 3 * q) * K, WHITE, .9 * (1 - q), 3)
    for e in by["obj"]:
        if e["id"] != 0x1EBBF7: continue      # a seam: the lines start from it, both ways
        off = min((x["t"] for x in by["unobj"] if x["id"] == e["id"] and x.get("a", e["a"]) == e["a"] and x["t"] >= e["t"]), default=1e9); armed = [b["t"] for b in by["octl"] if b.get("a") == e["a"] and b.get("p", [0])[0] == 32]
        if not e["t"] + 7.9 <= t < off: continue
        dx, dz = e["x"] - CX, e["z"] - CZ; far = math.hypot(dx, dz) or 1; nx, nz = -dz / far, dx / far; half = math.sqrt(max(0, R * R - far * far)); lit = any(b <= t for b in armed)
        for wide, a in ((9, .25 if lit else .1), (2.5, .95 if lit else .5)):
            c.new_path(); c.move_to(*pos(e["x"] - nx * half, e["z"] - nz * half)); c.line_to(*pos(e["x"] + nx * half, e["z"] + nz * half)); c.set_line_width(wide); c.set_source_rgba(*(GOLD if lit else WHITE), a); c.stroke()
    # ---- the pools dragon heads leave: there until someone steps in
    for i, e in enumerate(by["obj"]):
        if e["id"] != 0x1EBD41: continue
        off = min((x["t"] for x in by["unobj"] if x["id"] == e["id"] and x.get("a", e["a"]) == e["a"] and x["t"] >= e["t"]), default=1e9)
        if e["t"] <= t < off: x, y = pos(e["x"], e["z"]); p.disc(x, y, 1.6 * K, (.35, .75, 1), .45); p.disc(x, y, 1.6 * K, (.7, .9, 1), .95, 2); p.text("pool", x, y + 4, 10, WHITE, .9, True, True)
    for e in by["obj"]:
        if e["id"] not in GROUND: continue
        off = END_OF.get(id(e), 1e9)
        if e["t"] <= t < off: nm, col, r = GROUND[e["id"]]; x, y = pos(e["x"], e["z"]); p.disc(x, y, r * K, col, .25); p.disc(x, y, r * K, col, .9, 2); p.text(nm, x, y + r * K + 11, 10, col, .8, False, True)
    # ---- tethers
    def spot(n): v = party.get(n) or foes.get(n); return pos(v[0], v[1]) if v else None
    for e in by["tether"]:
        if e["t"] <= t < e["t"] + e.get("d", 5) and spot(e["a"]) and spot(e["b"]):
            c.new_path(); c.move_to(*spot(e["a"])); c.line_to(*spot(e["b"])); c.set_line_width(4); c.set_source_rgba(*((.72, .45, 1) if e.get("id") == 133 else (VIOLET if e["id"] == 1 else GOLD) if key.startswith("pandora") else CLONES[e["id"]][0] if e.get("id") in CLONES else (.8, .82, .9) if e.get("id") == 373 else (.95, .75, .3)), .8); c.stroke()
    if fight["TerritoryId"] == 1363:      # Celestriad's towers, dim until it is their turn; the ground Forsaken leaves
        for e in by["obj"]:
            if e["id"] not in (2015294, 2015295, 2015296) or not e["t"] <= t < e["t"] + 24.2: continue
            nm, col = {2015294: ("fire", (1, .45, .2)), 2015295: ("ice", (.5, .8, 1)), 2015296: ("thunder", (.8, .55, 1))}[e["id"]]; x, y = pos(e["x"], e["z"])
            told = [q["p"][1] for q in by["octl"] if q["a"] == e["a"] and q["c"] == 413 and e["t"] <= q["t"] <= t]; lit = told and told[-1] == 32
            p.disc(x, y, 3 * K, col, .45 if lit else .08); p.disc(x, y, 3 * K, col, 1 if lit else .3, 2); p.text(nm, x, y + 3 * K + 11, 10, col, 1 if lit else .5, mid=True)
        cells = {20: (0, 0), 21: (13.5, 0), 22: (0, -13.5), 23: (-13.5, 0), 24: (0, 13.5), 25: (13.5, 13.5), 26: (13.5, -13.5), 27: (-13.5, -13.5), 28: (-13.5, 13.5)}
        for e in by["map"]:
            if e["i"] in cells and e["val"] == 0x00200010 and e["t"] <= t: x, y = pos(CX + cells[e["i"]][0], CZ + cells[e["i"]][1]); p.disc(x, y, 8 * K, (.75, .2, .3), .3); p.disc(x, y, 8 * K, (.75, .2, .3), .8, 2)
    for a, b, e in ZONES:
        if not a <= t < b: continue
        px, py = pos(e["x"], e["z"]); c.new_path()
        if e["n"] == "circle": c.arc(px, py, e["s"] * K, 0, 7); c.set_source_rgba(.45, .3, .1, .6); c.fill()
        else: c.arc(px, py, R * K, 0, 2 * math.pi); c.new_sub_path(); c.arc_negative(px, py, e["l"] * K, 2 * math.pi, 0); c.set_source_rgba(.5, .05, .05, .45); c.fill()
    # ---- enemies
    for a, (x, z, f, unseen) in sorted(foes.items(), key=lambda kv: kv[0] in MAIN):
        fade = 1
        for off, back in VANISH.get(a, []):
            if off <= t < back and a not in MAIN: fade = max(0, 1 - (t - off) / .9)
        born = next((e["t"] for e in by["spawn"] if e["a"] == a), 0); fade *= min(1, max(.15, (t - born) / .4))
        for off, back in AWAY.get(a, []):
            if off <= t < back: fade = max(0, 1 - (t - off) / .9)
        if unseen or fade <= 0: continue
        px, py = pos(x, z); nm, col, size = LOOKS.get(base(a), ("", (.93, .9, .82) if a in MAIN else (.72, .74, .85), 2.6 if a in MAIN else 2.1)); r = size * K
        act = next(((u, n) for u, n in reversed(POSED[a]) if u <= t < u + .9), None)
        if act: q = (t - act[0]) / .9; p.disc(px, py, r * (1 + 1.1 * q), GOLD, (1 - q) * fade, 4)
        if nm and size == 1.5: p.text(nm, px, py + r * 1.7 + 14, 10, col, .8 * fade, False, True)
        if size < 2: p.disc(px, py, r * 1.7, col, .25 * fade); p.disc(px, py, r, col, fade)
        else:
            c.save(); c.translate(px, py); c.rotate(-f); c.new_path(); c.move_to(0, r * 1.35); c.line_to(r * .85, -r * .75); c.line_to(0, -r * .35); c.line_to(-r * .85, -r * .75); c.close_path(); c.restore()
            c.set_source_rgba(*col, (.95 if a in MAIN else .7) * fade); c.fill_preserve(); c.set_source_rgba(.05, .05, .08, fade); c.set_line_width(2); c.stroke()
        cast = next((e for e in by["cast"] if e["a"] == a and e["t"] <= t < e["t"] + e["s"] and not hidden(a)), None)
        label = act[1] if act else name(cast["id"]) if cast and size > 2 else ""
        ex, ey = min(max(px, 70), A - 70), min(max(py - r * 1.5 - 6, 24), A - 20)
        if label: p.text(label, ex, ey, 14, GOLD if act else WHITE, fade, True, True)
        if base(a) == 19210:
            whose = next((s for ox, oz, s, u in OWNED if math.hypot(ox - x, oz - z) < 1 and t >= u), None)
            if whose: p.disc(px, py, 10, ROLE[whose[0]], .85 * fade); p.text(whose, px, py + 4, 11, (.03, .03, .05), fade, True, True)
        tied = next((e for e in by["tether"] if e["a"] == a and e.get("id") in CLONES and e["t"] <= t < e["t"] + e.get("d", 5)), None)
        if tied: p.text(CLONES[tied["id"]][1], ex, ey, 13, CLONES[tied["id"]][0], 1, True, True)
        for e in TURNS:
            if e["who"] == a and 0 <= t - e["t"] < e["d"]: arrow_ring(p, px, py, r + 9, e["par"] == 0x15C, ORANGE, min(1, 14 - (t - e["t"])), t, 2)
        for e in by["icon"]:
            if e["who"] == a and 0 <= t - e["t"] < 8 and e["id"] in (156, 157): arrow_ring(p, px, py, r * 1.9, e["id"] == 156, ORANGE, min(1, 8 - (t - e["t"])), t)
    # ---- the party
    for s in SEATS:
        if s not in party: continue
        x, z, f, hp = party[s]; px, py = pos(x, z); col = ROLE[s[0]]
        for back in (.15, .3, .45, .6):
            q = state(max(frames[0]["t"], t - back))[0].get(s)
            if q and math.hypot(q[0] - x, q[1] - z) > .3: p.disc(*pos(q[0], q[1]), 7, col, .3 - back * .4)
        struck = next((e for e in by["act"] if 0 <= t - e["t"] < .45 and s in e["hits"] and not book["Actions"].get(str(e["id"]), {}).get("Auto")), None)
        if struck: p.disc(px, py, 14 + 26 * (t - struck["t"]), WHITE, 1 - (t - struck["t"]) / .45, 3)
        p.disc(px, py, 12, (.04, .04, .06)); p.disc(px, py, 11, col); p.text(s, px, py + 4.5, 12, (.03, .03, .05), 1, True, True)
        if any(e["who"] == s and e["id"] == 3414 and e["t"] <= t < e["t"] + e["d"] for e in by["status"]): p.text("x10", px + 17, py + 14, 11, (.9, .55, 1), 1, True, True)
        for e in by["icon"]:
            if e["who"] != s or not 0 <= t - e["t"] < 8: continue
            if e["id"] in NUMBER: p.disc(px, py - 25, 11, (.1, .3, .75)); p.text(str(NUMBER[e["id"]]), px, py - 20, 15, WHITE, 1, True, True)
            elif t - e["t"] < 5.5: c.new_path(); c.move_to(px, py - 17); c.line_to(px - 8, py - 31); c.line_to(px + 8, py - 31); c.close_path(); c.set_source_rgba(*RED, 1); c.fill()
        mine = [h for h in held(s, t) if not HELD[h[1]][0].startswith("safe")]
        if mine:
            u, i, d = mine[0]; label = HELD[i][0] + (f" {max(0, u - t):.0f}" if u < 900 else ""); w_ = 8 + 6.4 * len(label); c.set_source_rgba(.04, .04, .06, .85); c.rectangle(px - w_ / 2, py + 14, w_, 14); c.fill(); p.text(label, px, py + 25, 10.5, HELD[i][1], 1, True, True)
    for s in SEATS:
        if any(e["who"] == s and 0 <= t - e["t"] < 3 for e in by["death"]) and s in party: p.text("DEAD", *pos(*party[s][:2]), 15, RED, 1, True, True)
    # ---- the side
    x0 = A + 24; w = W - x0 - 28; c.set_source_rgb(.085, .092, .125); c.rectangle(A + 4, 0, W - A - 4, H); c.fill()
    p.text(fight["Name"] if len(fight["Name"]) < 48 else fight["Name"][:46] + "…", x0, 36, 19, WHITE, 1, True); sec = [j for j in JUMPS if j[0] <= t][-1]; p.text(sec[1], x0, 64, 17, GOLD, 1, True); p.text(f"{int(t) // 60}:{t % 60:04.1f}", W - 28, 64, 17, WHITE, .9, True, right=True)
    y = 92
    casts = [e for e in by["cast"] if not hidden(e["a"]) and e["t"] <= t < e["t"] + e["s"] and e["s"] > 1.1 and LOOKS.get(base(e["a"]), ("",))[0] == ""]
    p.text("CASTING", x0, y, 11, WHITE, .5, True); y += 8
    rows = {}
    for e in casts: rows.setdefault((e["a"] in MAIN, name(e["id"]), round(e["t"], 1), DRAWN.get(e["id"], [0] * 5)[4]), e)
    for (boss, nm, *_), e in sorted(rows.items(), key=lambda kv: not kv[0][0])[:3]:
        k = (t - e["t"]) / e["s"]; c.set_source_rgba(1, 1, 1, .1); c.rectangle(x0, y, w, 24); c.fill(); c.set_source_rgba(*(ORANGE if boss else (.45, .5, .7)), .8); c.rectangle(x0, y, w * k, 24); c.fill()
        tone = {393: "  (light)", 394: "  (dark)"}.get(DRAWN.get(e["id"], [0] * 5)[4], ""); p.text(nm + tone, x0 + 9, y + 17, 14, WHITE, 1, True); p.text("Boss" if boss else "Clone / add", x0 + w - 8, y + 17, 12, WHITE, .75, right=True); y += 29
    y = 205; p.text("SHOWN ON THE FLOOR", x0, y, 11, WHITE, .5, True); y += 20
    for s in on_floor[:2]: p.text(s, x0, y, 14, (.8, .65, 1)); y += 20
    for s, left in sorted(tele.items(), key=lambda kv: kv[1])[:5 - min(2, len(on_floor))]: p.text(s, x0, y, 14, WHITE, .95); p.text(f"{max(0, left):.1f}s", W - 28, y, 14, WHITE, .7, right=True); y += 20
    y = 338; p.text("JUST HAPPENED", x0, y, 11, WHITE, .5, True); y += 21
    for u, nm, hits, seen, hurts in [f for f in FEED if f[0] <= t < f[0] + 7][-7:][::-1]:
        a = max(.3, 1 - (t - u) / 9); p.text(f"{int(u) // 60}:{int(u) % 60:02d}", x0, y, 13, WHITE, .55 * a); p.text(nm, x0 + 42, y, 14, WHITE, a, True)
        who = "everyone" if len(hits) == 8 else " ".join(s for s in SEATS if s in hits) if hits else "nobody hit" if hurts else "animation"; p.text(who, W - 28, y, 13, RED if hits else WHITE, a if hits else .5 * a, right=True); y += 22
    y = 520; p.text("PARTY", x0, y, 11, WHITE, .5, True)
    for i, s in enumerate(SEATS):
        x, yy = x0 + (i % 2) * (w / 2 + 5), y + 12 + i // 2 * 27; hp = party.get(s, (0, 0, 0, 0))[3]; col = ROLE[s[0]]; bw = w / 2 - 5
        c.set_source_rgba(1, 1, 1, .09); c.rectangle(x, yy, bw, 21); c.fill(); c.set_source_rgba(*col, .6); c.rectangle(x, yy, bw * hp, 21); c.fill(); p.text(s, x + 7, yy + 15, 13, WHITE, 1, True); p.text(f"{hp * 100:.0f}%" if not held(s, t) else "", x + bw - 7, yy + 15, 12, WHITE, .85, right=True)
        v = next((e for e in by["status"] if e["who"] == s and e["id"] == 3414 and e["t"] <= t < e["t"] + e["d"]), None)
        labels = " · ".join(HELD[i][0].lower() + (f" {u - t:.0f}" if u - t < 100 and not HELD[i][0].startswith("safe") else "") for u, i, d in held(s, t))
        if labels: p.text(labels[:34], x + 32, yy + 15, 11, WHITE, .95)
        if v and not labels: p.text(f"x10  {v['t'] + v['d'] - t:.0f}s", x + 40, yy + 15, 12, (.95, .75, 1), 1, True)
    p.text("Drawn from what the game is told to show. Dashed white: a hit with nothing on screen.", x0, 652, 11.5, WHITE, .5)
    # chapters
    y = 676; c.set_source_rgba(1, 1, 1, .1); c.rectangle(x0, y, w, 8); c.fill(); c.set_source_rgba(*GOLD, .9); c.rectangle(x0, y, w * t / END, 8); c.fill()
    for u, _ in JUMPS[1:]: c.set_source_rgba(1, 1, 1, .7); c.rectangle(x0 + w * u / END, y - 3, 1.5, 14); c.fill()


def film_part(out, a, b):
    p = Pen(); tmp = out[:-4] + ".part.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for n in range(a, b): frame(p, n / FPS); p.s.flush(); ff.stdin.write(bytes(p.s.get_data()))
    ff.stdin.close()
    if ff.wait() == 0: os.replace(tmp, out)


if __name__ == "__main__":
    if stills:
        p = Pen()
        for t in stills.split(","): frame(p, float(t)); p.s.write_to_png(f"{dst[:-4]}-{t}.png")
        sys.exit()
    total = int(END * FPS); parts = [f"{dst[:-4]}.{i}.mp4" for i in (0, 1)]; cut = total // 2
    jobs = [Process(target=film_part, args=(parts[0], 0, cut)), Process(target=film_part, args=(parts[1], cut, total))]
    [j.start() for j in jobs]; [j.join() for j in jobs]
    with open(dst + ".txt", "w") as f: f.writelines(f"file '{os.path.abspath(q)}'\n" for q in parts)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", dst + ".txt", "-c", "copy", "-movflags", "+faststart", dst])
    [os.remove(q) for q in parts + [dst + ".txt"]]
