# Gauntlet

A Dalamud plugin by kiyo that does three things:

1. **Custom mechanics as data.** Build mechanics in a GUI or paste them as JSON. The format is the
   Mythic plugin's export format, so existing mechanics import as they are and export back.
2. **Play them on top of real fights.** Arm a fight for its duty and it starts on the pull. Drawn and
   judged on your own client; failing acts on your own character only (forced march, root, "down").
   Nothing is sent to the game's servers.
3. **Play them in an inn room.** The inn loads a copy of an arena, solo or with a party over a relay,
   with an optional boss that has a health bar your real rotation takes down.

`/gauntlet` opens the fights window. `/gauntlet sim` opens the inn simulator. `/gauntlet restart` starts the current run over without leaving the arena, in multiplayer too (for everyone).

## Installing

In game: `/xlsettings` → Experimental → Custom Plugin Repositories, paste this link, tick it, save:

```
https://raw.githubusercontent.com/Lestoli/Gauntlet/main/repo.json
```

Then `/xlplugins` → search for Gauntlet → install. The same link also lists **Tally**, kiyo's DPS meter, which counts the
simulated party as a party while you are in a Gauntlet run (its source is in `Tally/`). Updates arrive through the plugin installer like any other plugin.

## What it is built on

The inn simulator is [AnoMech](https://github.com/anomek/AnoMech) (AGPL-3.0-or-later) by Anomek and
contributors: the zone loading, fake party and bosses, packet firewall, client-side job resolution and
multiplayer relay are theirs, and every one of its ultimate scenarios is still in the list. Gauntlet's
own code is in `AnoMech/Gauntlet/`, plus small hooks in `Plugin.cs`, `ScenarioCatalog.cs`,
`InstanceSession.cs`, `ActionEffectHandler.cs`, `Protocol.cs` and `MultiplayerManager.*`.

The VFX spawning and input override used in real duties follow
[FFXIV-RaidsRewritten](https://github.com/Ricimon/FFXIV-RaidsRewritten) (MIT), which credits VFXEditor,
vnavmesh and BossMod for them.

Because it is a derivative of AnoMech, **Gauntlet is AGPL-3.0-or-later** too (see `LICENSE.md`):
anyone you give the built plugin to is entitled to this source.

Don't run AnoMech (or another fork of it) at the same time; they hook the same functions.

## Building

Needs the .NET 10 SDK and a game install that has been started once through XIVLauncher with Dalamud.

    dotnet build AnoMech/Gauntlet.csproj -c Release

Then add the built `Gauntlet.dll` (the build output names its path) under
`/xlsettings` > Experimental > Dev Plugin Locations, and enable Gauntlet in `/xlplugins`.

## Multiplayer

Everyone needs the same built DLL (the session checks a hash of it). Sessions go through a relay; the
plugin's default is kiyo's own (it is only up while his PC is running it). To run your own, see `AnoMech.Relay.Host/README.md`
and put its address in the simulator's settings.

## Fights with phases, bots and statistics

- A fight can carry `Phases` (each a boss with its own health; `EndsAtHpPercent` hands over to the next
  phase on the same boss with `SameBoss`), and each mechanic names its `Phase`. Times count from the
  phase's start. The run settings' health percentage scales every boss.
- `BotPlan` is the strat: at a time, the seats it names (optionally only those a mechanic picked, or
  holding a status) are lined up by `Priority` and sent to `Spots` in order, or told to follow a seat or
  a mechanic's target. Bots also step out of telegraphed non-soak attacks on their own.
- Bundled fights live in `AnoMech/Gauntlet/Fights/` and are generated; `ucob-p1.json` is UCOB phase 1.
- Pull statistics are kept per fight; set a shared leaderboard address to pool them with the group.

## Format notes

- Mechanic types: -1 combo, 1 on player position, 2 on entity, 3 on ground, 4 tether player-entity,
  5 tether between players, 10 random from bank. Type 9 (augment real attack) and the event triggers
  (action used, lockon gained, status gain/loss) are kept on import but not played yet.
- Filters read the "holds these statuses" part of a selector; other selector conditions are kept and
  treated as matching.
- Fields Gauntlet doesn't use are preserved untouched on export.
- `Kill` is Gauntlet's own field: a failed hit kills in the inn / holds you down for 10s in a duty.
