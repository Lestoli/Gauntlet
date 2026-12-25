"""Is it the right room? What each fight does to its arena, held against what the real one does.

usage: arena.py <key>... | --all  [--github]

ROOMS is the reference: what the game itself was seen to send. Three sources, named on each:
  rec      the server's own packets, out of a duty recording (tools/dat2rec.py)
  bossmod  BossMod Reborn's modules, which move their arena on these same map effects
  cactbot  cactbot's notes and timelines
  sim      the simulator's own scenarios for that phase (Futures Rewritten)
What nobody has seen is written as None, and said out loud: a sky with no reference is "not known", never "right".

Checked for every roll of a fight:
  room     the duty and the middle of the arena, its height included
  sky      the weather it opens with, and every one it changes to, in order
  missing  a floor change the real fight makes that this one never does
  strange  a state sent to a floor effect that the real fight never sends it
  stuck    a floor effect turned on and never off (unless the fight rests in it)
  unlit    deadly floor with nothing on the floor changing as it comes or goes: a hole nobody can see
"""
import gzip, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "..", "AnoMech", "Gauntlet")
ON, OFF, BLUE = 0x00020001, 0x00080004, 0x00200010
P = lambda *a: set(a)
span = lambda a, b, *s: {i: set(s) for i in range(a, b + 1)}
VISIONS = P(0x00020001, 0x00080010, 0x00200040, 0x00800100, 0x02000400, 0x08000010)
ISLES = P(ON, BLUE, 0x00800040, 0x02000040, 0x01000001)
LINDWURM2 = {0: P(0x20004000), 1: VISIONS, 31: P(0x00010001), 32: P(ON, OFF), 33: ISLES}
MOUSER = P(ON, BLUE, 0x01000004, 0x00800004, OFF, 0x00400004)
DUTY = "duty"      # what the duty tells the arena, not a map effect

# key: territory, middle (x, z, height), skies in order (None: nobody has looked), floor {slot: states}, source, what is left out and why
ROOMS = {
    "m1s": (1226, (100, 100, 0), None, span(0, 15, *MOUSER), "bossmod"),
    "m2s": (1228, (100, 100, 0), None, {}, "bossmod: the floor never changes"),
    "m3s": (1230, (100, 100, 0), None, {0x13: P(ON, BLUE, OFF), 0x0E: None, 0x0F: None}, "bossmod"),
    "m4s1": (1232, (100, 100, 0), None, {0: P(BLUE, 0x00400004, 0x00800004)}, "bossmod"),
    "m4s2": (1232, (100, 165, 0), None, {17: P(ON, 0x00400001)}, "bossmod"),
    "m5s": (1257, (100, 100, 0), None, {3: P(ON, BLUE, OFF), 4: P(0x02000200, 0x00800080, OFF)}, "bossmod"),
    "m6s": (1259, (100, 100, 0), None, {4: P(ON, 0x00800040, 0x02000100, BLUE, OFF), 5: P(ON, OFF), **span(0x1F, 0x23, ON, OFF)}, "bossmod"),
    "m7s1": (1261, (100, 100, 0), None, {}, "bossmod"),
    "m7s2": (1261, (100, 5, -200), None, {0: P(ON)}, "bossmod"),
    "m7s3": (1261, (100, 5, -200), None, {1: P(ON)}, "bossmod, Splatoon"),
    "m8s1": (1263, (100, 100, 0), None, {1: P(BLUE, ON, OFF)}, "bossmod, cactbot"),
    "m8s2": (1263, (100, 100, -150), None, span(0x16, 0x1A, ON, 0x00010001, OFF), "bossmod"),
    "m9s": (1321, (100, 100, 0), None, {0: P(ON, OFF), 0x0F: P(ON, OFF), 0x10: P(ON, OFF), 0x11: P(ON, BLUE, 0x00800040, OFF)}, "bossmod, cactbot"),
    "m10s": (1323, (100, 100, 0), None, {1: P(ON, BLUE, 0x00800040), **{i: P(ON, BLUE, 0x00800040, 0x02000100, 0x08000400, 0x20001000, OFF) for i in range(0x0E, 0x17)}}, "bossmod, cactbot"),
    "m11s": (1325, (100, 100, 0), None, {**span(0x16, 0x19, BLUE, OFF), DUTY: P(1, 2, 8, 16)}, "bossmod, cactbot"),
    "m12s1": (1327, (100, 100, 0), None, {0: P(ON, BLUE, OFF, 0x02000100, 0x08000400, 0x10000004), **{i: P(0x00010001, 0x00040004) for i in (*range(16, 21), *range(26, 31))}}, "rec, bossmod, cactbot"),
    "m12s2": (1327, (100, 100, 0), [105, 106, 107, 106, 107, 106, 107, 106, 107, 106], LINDWURM2, "rec"),
    "idyllic": (1327, (100, 100, 0), [105, 106, 107, 106, 107, 106, 107, 106, 107, 106], LINDWURM2, "rec"),
    # The ultimates: the skies are each stretch's own.
    "ucob": (733, (0, 0, 0), {"Twintania": [2, 21], "Nael deus Darnus": [21, 30], "Grand Octet": [30, 31], "Twintania and Nael": [31], "Golden Bahamut": [31, 32], "": [30]}, {}, "rec"),
    "dmu": (1363, (100, 100, 0), {"Kefka": [77, 78], "Kefka, second form": [78, 79, 89, 79], "Chaos and Exdeath": [79, 174], "Kefka Says": [174], "Kefka, last form": [174, 175]}, {0: P(0x00080004, 0x00200010, 0x00800040, 0x01000040, 0x04000200, 0x10000800), **{i: P(0x00010001, 0x00200010, 0x00080004) for i in range(20, 33)}, 33: P(0x00010001, 0x00100008), 1: P(0x00020001, 0x00080004), 2: P(0x00020001, 0x00080004), 3: P(0x00020001, 0x00080004), 4: P(0x00020001, 0x00080004), 5: P(0x00020001, 0x00080004), 6: P(0x00020001, 0x00080004), 7: P(0x00020001, 0x00080004), 8: P(0x00020001, 0x00080004), 17: P(0x00020001, 0x00080004), 18: P(0x00040001), 19: P(0x00080004), 34: P(0x00020001, 0x00080004)}, "rec"),
    "uwu": (777, (100, 100, 0), {"Garuda": [28], "Ifrit": [26], "Titan": [29], "Lahabrea": [95], "The Ultima Weapon": [95]}, {}, "the zone's own default is Garuda's (28), sim: Titan's and Ultima's; Ifrit's is his own trial's, a guess"),
    "tea": (887, (100, 100, 0), {"Living Liquid": [2], "Cruise Chaser and Brute Justice": [2, 105], "": [71]}, {**{i: P({1: 0x00010001, 2: 0x00040004, 3: 0x00010001}.get(i, 0x00040004)) for i in (1, 3, 4, 5, 6)}, 2: P(0x00010001), 7: P(0x00020004), DUTY: None}, "sim: the limit cut's and the third phase's; the last phase's sky has not been seen (the third's is kept)"),
    "dsr": (968, (100, 100, 0), {"Ser Adelphel and Ser Grinnaux": [2], "Ser Charibert": [2], "King Thordan": [2], "Nidhogg": [66], "The Eyes": [66], "Haurchefant": [2], "King Thordan again": [46], "Nidhogg and Hraesvelgr": [3], "Dragon-king Thordan": [47]},
            {**{i: P(0x00040004, ON, 0x00100001, 0x00400020) for i in range(8)}, 5: P(0x00040004, 0x00200020, ON, 0x00100001, 0x00400020), 8: P(0x00040004)}, "sim: Nidhogg's, both of the second half's and the last; the first Thordan's sky has not been seen, and the Eyes' is taken to be Nidhogg's"),
    "top": (1122, (100, 100, 0), {"Omega": [77], "Omega-M and Omega-F": [78], "Omega, Hello World": [78], "Blue Screen": [78], "Run: Dynamis": [174], "Alpha Omega": [175]}, {0x0A: P(0x00020001), **span(1, 8, 0x00020001, 0x00800040, 0x10000001, 0x00080004)},
            "sim (the eye, and the skies of Party Synergy, Run: Dynamis and Alpha Omega) and cactbot (the floor of the second phase); the first phase's sky is the zone's own, and those of Hello, World and Blue Screen nobody has looked at"),
    "p1s": (1003, (100, 100, 0), None, {i: None for i in range(24)}, "bossmod"),
    "p2s": (1005, (100, 100, 0), None, span(0, 4, BLUE, ON, OFF), "bossmod"),
    "p3s": (1007, (100, 100, 0), None, {0: P(ON, OFF)}, "bossmod (only the going off is seen there)"),
    "p4s1": (1009, (100, 100, 0), None, span(5, 20, ON, OFF), "bossmod"),
    "p4s2": (1009, (100, 100, 0), None, {}, "nothing known"),
    "p5s": (1082, (100, 100, -300), None, span(0, 10, ON, OFF, 0x00100020, 0x00100004), "bossmod"),
    "p6s": (1084, (100, 100, 0), None, span(1, 16, ON, 0x00400020, OFF), "bossmod, cactbot"),
    "p7s": (1086, (100, 100, 0), None, {0: P(ON, BLUE, 0x00800040, 0x02000100, 0x08000004), **span(1, 3, ON, BLUE, 0x00800004)}, "bossmod"),
    "p8s1": (1088, (100, 100, 0), None, {}, "nothing known"),
    "p8s2": (1088, (100, 100, 0), None, span(0x1A, 0x37, ON, OFF), "bossmod, cactbot"),
    "p9s": (1148, (100, 100, 0), None, {}, "older, hand-written"),
    "p10s": (1150, (100, 100, 0), None, {2: P(ON, OFF), 3: P(ON, OFF)}, "bossmod"),
    "p11s": (1152, (100, 100, 0), None, {i: P(ON, BLUE, 0x00800004, OFF) for i in (1, 2)}, "bossmod"),
    "p12s1": (1154, (100, 100, 0), None, {}, "nothing known"),
    "p12s2": (1154, (100, 95, 0), None, {9: P(0x02000001), 11: P(0x00800001), 12: P(OFF)}, "bossmod (only how the small room goes away is seen there, not how it comes)"),
    "verdict": (1152, (100, 100, 0), None, {i: P(ON, BLUE, 0x00800004, OFF) for i in (1, 2)}, "bossmod"),
    "fru": (1238, (100, 100, 0), {"Fatebreaker": [2], "Usurper of Frost": [35], "The Ice Veil": [35], "Oracle of Darkness": [35, 105, 106, 105], "Usurper and Oracle": [105, 106, 105], "Pandora": [108]}, {i: None for i in (*range(0, 25), *range(26, 48), *range(48, 54))}, "sim"),
    "relativity": (1238, (100, 100, 0), [105, 106, 105], {40: None, 41: None}, "sim"),
    "crystallize": (1238, (100, 100, 0), [105, 106, 105], {40: None, 41: None}, "sim"),
    "waltz": (1238, (100, 100, 0), [105], {40: None, 41: None}, "sim"),
    "pandora": (1238, (100, 100, 0), [108], {47: None}, "sim"),
    "pandora_spread": (1238, (100, 100, 0), [108], {47: None}, "sim"),
    "hello2": (805, (100, 100, 0), [78], {}, "the zone has 77, 78 and 79 and no more; which of 78 and 79 is a guess"),
}
# What is known to be off and cannot be put right from what there is to go on.
KNOWN = {
    ("dsr", "unlit"): "the tear itself hangs there, standing on the spot",
    ("uwu", "unlit"): "the ring shows four seconds before the ground past it kills, as it was recorded",
    ("p1s", "unlit"): "the cells' ring comes with the cast; what it sends the floor has not been seen",
    ("p12s2", "unlit"): "how the small room comes has not been seen, only how it goes",
    ("p7s", "stuck"): "the fight ends out on the platforms, and they stay",
}
# Every sky a duty has, as the game lists it: read out of the plugin's own log, or off its level file (Plugin.SaveLevels).
SKIES = {1122: {2, 77, 78, 79, 173, 174, 175, 176}, 887: {2, 71, 105}, 968: {2, 3, 46, 47, 66}, 805: {2, 77, 78, 79}, 1238: {2, 4, 35, 141, 142, 105, 106, 108, 132, 1}, 733: {2, 21, 30, 31, 32}, 1363: {2, 77, 78, 79, 89, 174, 175, 176}, 1327: {2, 105, 106, 107, 108}}


def look(key):
    fight = json.load(open(f"{OUT}/Fights/{key}.json")); book = json.load(gzip.open(f"{OUT}/Replays/{key}.json.gz"))
    if key not in ROOMS: return ["  room: there is no reference for this one at all"], 1, 0
    terr, mid, skies, floor, source = ROOMS[key]
    rests = {int(i): v for i, v in (fight.get("FloorStates") or {}).items()}
    bad, ask = defaultdict(int), []
    c = fight["Center"]; here = (c["X"], c["Z"], c["Y"])
    if fight["TerritoryId"] != terr: bad[f"room: duty {fight['TerritoryId']}, should be {terr}"] += 1
    if max(abs(a - b) for a, b in zip(here, mid)) > 0.6: bad[f"room: the middle is {here}, should be {mid}"] += 1
    if not any(c.get(k) for k in ("X", "Z")) and any(mid): bad["room: no middle"] += 1
    sent = defaultdict(set)
    for name, v in ((s.get("Name"), v) for s in book["Segments"] for v in s["Variants"]):
        ev = sorted(v["Events"], key=lambda e: e["t"]); end = book["Segments"][0].get("End") or book.get("End") or ev[-1]["t"]
        sky = [(e["t"], e["id"]) for e in ev if e["k"] == "weather"]
        due = skies.get(name, skies.get("")) if isinstance(skies, dict) else skies
        if due and [i for _, i in sky] != due: bad[f"sky: {[i for _, i in sky]}, should be {due}" + (f" ({name})" if len(book["Segments"]) > 1 else "")] += 1
        if sky and sky[0][0] > 0.1: bad[f"sky: the first is not set until {sky[0][0]:.0f}s"] += 1
        for t, i in sky:
            if terr in SKIES and i not in SKIES[terr]: bad[f"sky: {i} is not one this duty has"] += 1
        shifts, now = [], {}
        for e in ev:
            slot, val = (e["i"], e["val"]) if e["k"] == "map" else (DUTY, e["val"]) if e["k"] == "director" else (None, 0)
            if slot is None: continue
            shifts.append(e["t"]); sent[slot].add(val); now[slot] = (val, e["t"])
            if slot not in floor: (None if source == "sim" else bad.__setitem__(f"strange: floor effect {slot} does nothing in this duty that anyone has seen", 1))
            elif floor[slot] and (val & 0xFFFFFFFF) not in floor[slot]: bad[f"strange: floor effect {slot} is never sent {val:08X}"] += 1
        for slot, (val, t) in now.items():
            if slot != DUTY and val & 0xFFFF != 4 and (slot not in rests or val & 0xFFFF != rests[slot] and source != "sim" and terr != 1327) and not isinstance(skies, dict): bad[f"stuck: floor effect {slot} is turned on and never off"] += 1
        shifts += [e["t"] for e in ev if e["k"] in ("obj", "unobj", "state") and terr == 777]      # (its floors are objects)
        lit = lambda t: any(abs(t - x) <= 2.6 for x in shifts)
        for e in ev:
            if e["k"] != "zone" or not e.get("v") or e.get("at") or e["t"] < 0.1: continue
            until = e["t"] + (e.get("d") or 9999)
            if not lit(e["t"]): bad[f"unlit: '{e['a'].rstrip('0123456789')}' kills ({e.get('text')}) and the floor shows nothing"] += 1
            elif until < end - 3 and not lit(until): bad[f"unlit: '{e['a'].rstrip('0123456789')}' is safe again and the floor shows nothing"] += 1
    for slot, states in floor.items():
        if slot not in sent and slot not in rests: ask.append(f"missing: floor effect {slot} is used in the real fight, never here")
    if len(ask) > 4: ask = ask[:3] + [f"missing: and {len(ask) - 3} more"]
    if skies is None:
        ask.append("sky: not known; the duty's own default" if not any(e["k"] == "weather" for s in book["Segments"] for v in s["Variants"][:1] for e in v["Events"]) else "sky: set, with nothing to hold it against")
    for w in sorted(bad):
        why = KNOWN.get((key, w.split(":")[0]))
        if why: ask.append(f"{w} ({why})"); del bad[w]
    out = [f"  {w}" for w in sorted(bad)] + [f"  (look) {w}" for w in ask]
    return out, len(bad), len(ask)


if __name__ == "__main__":
    keys = [a for a in sys.argv[1:] if not a.startswith("--")] or [k for k in ROOMS if os.path.exists(f"{OUT}/Replays/{k}.json.gz") and k != "p9s"]
    total = 0
    for key in keys:
        if not os.path.exists(f"{OUT}/Fights/{key}.json"): continue
        out, bad, ask = look(key); total += bad
        text = f"{key} arena: " + ("nothing wrong" if not out else f"{bad} to fix, {ask} not known\n" + "\n".join(out))
        print("::notice title=" + key + " arena::" + text.replace("%", "%25").replace("\n", "%0A") if "--github" in sys.argv else text)
    sys.exit(1 if total else 0)
