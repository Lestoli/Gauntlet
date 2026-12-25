# Checking a fight without the game

Three pieces that let a fight be built, played and checked automatically, so problems are caught before anyone loads it in game.

## 1. The reference: `ref/<key>.json`

These are the recorded pulls cut down to what the check compares: casts, hits, statuses, head markers, tethers, map effects, object states and targetable flips. Make one from a replay file built out of recordings (`rec2fight.py` output):

    python3 fightcheck.py ref <Replays/key.json built from recordings> ref/<key>.json

`ref/dmu.json` comes from the replay file as it was before the Kefka phases were written by hand (12 + 8 recorded pulls, plus 3 of Chaos and Exdeath).

## 2. The headless harness: `Gauntlet.Harness`

This runs the real simulator (GauntletScenario, ReplayScript, the bots) with no game. Fakes stand in for the game's side (`Core/Native/Interfaces`). The game's sheets come from the datamined CSVs (github.com/xivapi/ffxiv-datamining, `csv/en`). Everything the sim would show the client is written to a trace in the replay event format. A full Dancing Mad pull takes about a second.

    dotnet build AnoMech/Gauntlet.csproj -c Release
    dotnet build Gauntlet.Harness -c Release
    dotnet Gauntlet.Harness/bin/Release/net10.0-windows/Gauntlet.Harness.dll --fight dmu --pulls 12 --data <csv folder> --out trace.json

The party is all eight bots, and targets are rolled from all eight seats. Nothing is aimed the way the recording aimed it. The party is in godmode so one death doesn't end the pull, and every death is written down along with everyone's positions.

Healing is perfect: 20% a second while hurt, and full health after 2 seconds without damage. Every hit is taken at 70% (the mitigation the recorded hits were seen through). With that, a death from full health is a mechanic gone wrong. A death on top of earlier damage may only mean the damage estimates are high.

Options: `--seed`, `--seconds`, `--taken <percent>`, `--heal-rate <share per second>`, `--heal-after <seconds>`, `--log`.

The trace also has `death` events (who, cause, health before the hit) and the seats' positions on every cast, hit and death. Positions are only there for reading a problem afterwards, and they're never compared with the recordings.

## 3. The check: `fightcheck.py`

    python3 fightcheck.py check ref/dmu.json trace.json --config dmu.check.json --out report.md --json score.json

This compares every pull in the trace with every recorded pull of the same stretch and lists, most serious first:

- **deaths**
- **WRONG**: something that never happens in the real fight, something the real fight always does that's missing, the wrong cast length, a status on the wrong number of players or roles, or lasting the wrong time
- **timing**: outside what the recordings did, give or take 0.4s
- **notes**

It ends with a score: 0 is a perfect match, a wrong item counts 10, a timing item 3, a note 1.

What it doesn't check: where anyone stood, where the boss went, or where an attack was placed. It also doesn't check *who* was targeted, only how many and of which role.

The check also works on a written fight's file directly (`Replays/<key>.json`), but some things are only added while the fight plays (markers drawn from debuffs, puddles going off), so the harness trace is the real test.

`dmu.check.json` lists, with reasons, the few things the check leaves out or only checks for timing. For
example, `Rolled` covers handouts that depend on what the fight rolls, where the recordings are too few to pin
who gets them. Anything added there should say why.

`why.py trace.json "<stretch>" <seconds> [seat] [--all]` prints what touched a seat in the seconds before, with positions.

## The loop

Change the fight script, rebuild, play 12 pulls, check, read the worst item, fix it, and repeat. In game, the only things left to test are what only a player would notice.

## Rotations: `rotationcheck.py`

The same loop for the bots' job rotations. Every bot that isn't a healer plays a top parse's log
(`AnoMech/Gauntlet/Rotations/rotations.json`); the harness plays them against the training boss alone,
so anything the checker finds is the bot's or the rotation file's fault, not a fight's.

    # 8 seats, any jobs (ids: 19 PLD, 21 WAR, 32 DRK, 37 GNB, 20 MNK, 22 DRG, 30 NIN, 34 SAM, 39 RPR,
    # 41 VPR, 23 BRD, 31 MCH, 38 DNC, 25 BLM, 27 SMN, 35 RDM, 42 PCT; healers 24, 28, 33, 40)
    dotnet Gauntlet.Harness.dll --data <datamine> --fight none --pulls 1 --seconds 260 --jobs 19,21,20,22,30,34,39,41 --out rot.json
    python3 rotationcheck.py rot.json --data <datamine> --out rot.md

It lines each bot's presses up with its log (by the typical gap between the same presses) and reports
missing and extra presses, steps slower than the log's, presses of a button closer together than the
log ever has them (Action.csv's recasts and charges are pre-trait, so the log is the rule), presses
with a potency that dealt nothing, and buttons whose tooltip says they hit but whose potency the
plugin misreads. The trace's `Kit` (written by the harness) says what the plugin makes of each logged
button: its worth for a bot, and whether the bot leaves it out (mitigation kept for mechanics, buttons
that neither hit nor buff). Score 0: every bot plays its log as the log does.

Run the reference through it as a self-test when changing the checker: a log fed in as the bot's own
presses has to score 0.

`--hitbox-scale X` scales every enemy's hitbox. Spots that only work at the sheet's exact radius
(the game's can differ from ModelChara x Scale) show up at 0.7 or 1.3. In the harness, T1 is the
local player, walked by the sim's debug control rather than the strat, so it stands in for a person:
mechanics the bots plan around a player's position get exercised there.

## truth.py: an ultimate as played, against its recordings

`python3 tools/verify/truth.py tools/verify/ref/<key>.truth.json.gz <trace or film json> --config tools/verify/<key>.check.json [--segment NAME]`

Lines each pull up with the recordings by the casts they share, then compares everything a client is sent: casts, hits, spawns,
moves, jumps, statuses on the party and the bosses, head markers, tethers, floor effects, objects and what they are told to do, skies.
MISSING / EXTRA / EARLY / LATE / COUNT / LENGTH / BODY (somebody else does it) / MOVE / SELDOM (not in every pull of ours).
Sets the fight rolls (Future's End or Past's End, front or back halves, the five dragons) count as one: `ROLLED`.
Differences that are meant are in `KNOWN`, with why. check.yml runs it for every ultimate it plays; its lines start with `TRUTH`.
The reference files hold events only (no players' names): UCoB from four recordings of the 21st and 22nd of December, Dancing Mad from
the pulls of the 10th to the 15th. Only three of those reach Chaos and Exdeath, and none goes past 5:13 into it.

## Jobs: `potency.py` and `--gauges`

- `potency.py`: what each skill hit for in 84 top kills against the potency the plugin gives it.
- `Gauntlet.Harness --gauges tools/verify/ref/gauges.json`: a real player's presses of each job through the code the player's own
  buttons run, the job gauge compared with the game's at each press.
- `--fight "Job damage"`: every job's bot on its own dummy, four minutes; within 3.5% of what the logged player would have done alone.
