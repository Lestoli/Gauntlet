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
