# Savage fights: where they stand

Each fight is a script here (`m1s.py`, `p1s.py`, ...) written with `lib.py`; `build.py` rolls it into the files the
plugin reads. `check.txt` names the fights the "Play the written fights headless" workflow plays on the next push
that touches this folder (second line: how many pulls each); its results are the notices on that run.

Loop: write or change a fight, `python3 build.py <key> --data <sheets>`, name it in check.txt, push, read the
notices, fix. Once clean, add its two generated files (`Fights/<key>.json`, `Replays/<key>.json.gz`) to publish it.

Sources: cactbot timelines (times, ids) and BossMod modules (shapes, ids, debuffs). Where neither says how a
pattern is laid out, the script makes one that works the same way; those are listed in the final write-up.

## After the first pass (22 December)

All of P1S-P12S (P9S is the older hand-written one) and M1S-M12S are written and play through headless. None has been
seen in the game yet. What is known to be simpler than, or a guess at, the real thing:

- P1S: cubes never need a swap; the fourfold shackles pick who is hit instead of measuring it. P2S: arrows check where you
  stand, they do not throw you. P3S: Death's Toll cones narrowed; adds die on a timer. P4S: orbs and Role Call passed on by
  the clock; Act 4 order of breaks invented.
- P5S: stones simplified to one safe quarter. P6S: Transmission always faces out. P7S: what hatches and who is tied is
  invented, bridges are not walked. P8S: snake first always; gazes do not petrify; High Concept towers handed out.
- P10S: no thrown tank towers, web bridges only for Touchdown. P11S: mirror and clone layouts rolled. P12S: chains start
  from rolled spots; Pangenesis and Caloric handed out by seat, heat from moving not counted.
- M11S: Triple Tyrannhilation cannot be hidden from. M12S: part 2 clones do not carry over who was tied to what.

## The Final Verdict (`verdict`): an original fight

Not one of the game's. Themis in P11S's room with only her own actions, orbs and clones, 186 s to the enrage. Build it by name (`build.py verdict`).
One rule: light is out and by fours, dark is in and by twos. The clone in Cross-Examination has its own colour, which says only where its second half goes; the stacks go by hers.
Order of the Court: the orbs go off in the order they appeared, each on its own side; the pair with that number stands about 50 (light) or 72 (dark) degrees either side of the six. Those spots are held exactly: left free, the bots nudged 2-3y off the first dark one when a tank was in its pair.
Checked headless: 32 pulls, no deaths, no wrong hits. HP is 52M, near the usual rate for its length; the DPS check has not been tried by people.

## Can it be seen, and can it be read

The harness draws nothing, so bots standing right says nothing about what a player sees. Two checks go by the game's sheets instead (`drawn.json`, rewritten by `drawn.py <sheets>` when a script names new actions):

- `looks.py`: a caster that vanishes and does not come back, a cast bar that ends in nothing, a marker drawn on other ground than what is hit, a hit with nothing shown before it.
- `reads.py`: rolls the fight 90 times; wherever an attack differs between pulls, something on the screen at least 1.2 s before has to tell which one it is.

Run both on every fight as it is written (`check.yml` does too); a new one is not finished until both are clean. They cannot tell whether a model or an effect really shows in the game, only that it is asked for. An animation under `/hide/` takes its caster off the screen: it belongs to a copy (`aimed(copies=...)`), or `lib.py` brings them back.

The arena's edge: `ArenaEdge.cs` draws the line `CustomZone` kills past, on every arena loaded by id. Give a fight the radius and shape of the floor the player sees, or the line and the room will disagree.
 
Floor effects: `looks.py` lists any switched on and never off, and towers with nothing marking them. `check.yml` also stops each fight while one is on and starts it again (`--cut`): whatever was showing must be off. `ReplayScript.FloorsOff` does that; an arena loaded by id has no resting state of its own to go back to.

## Watching a pull

Every new or changed fight is filmed and watched before it is called done. Put its key on line 3 of `check.txt`: the check plays one pull with `--film` and prints it on its log as `FILM <key> <base64 gzip>` lines. Join them, then `film.py <key> <film.json> <out.mp4> --data <sheets>` (`--stills 20,56.2` for single moments). Send the video to Anthony with the fight. It draws only what the game is told to show; a hit nothing explains is a dashed white outline. A floor effect needs a line in `floor_effect` to be drawn, else it is only named.

Arenas loaded by id put down A B C D on the cardinals and 1 2 3 4 on the intercardinals (1 north-east) at 0.6 of the radius (`CustomZone`).

## Hello, World 2 (`hello2`) and Ultimate Relativity (`relativity`)

Short fights of one mechanic each, written here from the duties' own timings (cactbot's and BossMod's data), not from AnoMech's scenario.

- `hello2`: the debuffs are rules (`BUGS`, `ReplayScript.Bug`), not a list of who gets hit: they go off at whoever holds them, pass to whoever they hit or touch, and leave a ward. The bots hold each spot until they must leave: drifting back to the boss in between passes Underflow around.
- `relativity`: `save`/`rewind` put everyone back; the later beams are `like` the first with a `spin`. It plays in the FRU arena (`OwnMarks` puts the standard waymarks and the edge there, `FloorStates` its third phase's floor).
- `build.py` fails if an attack is `like` one nothing keeps. It had no shape then and could never hit: ten clean pulls said nothing, and only the film showed it.

## What the test pulls take and heal

As in the game: full damage, only what the bots themselves heal and mitigate, and the dead stay down until raised. `--easy` is the old way (healers who never miss, 30% off every hit, nobody dying), for the mechanics alone. The score lists the lowest health of any seat over all pulls.

## Crystallize Time (`crystallize`)

Heads and pools are rules (`HEADS`, `ReplayScript.HeadInfo`): a head goes off on whoever it touches, kills anyone near without Wyrmclaw, and leaves a pool where that was; bots go to where the pool really is (`exact="pool:E0"`). Being thrown 30 yalms makes a yalm three, so `exact` spots are now stood on to the inch, by the wall too. Left out: the Fragment of Fate and its health.

## Working out the way through (solve.py), and what a party can take (bearable)

`STRETCHES` in `solve.py` lists the windows of each fight where dodging as it comes gets someone caught. For those, every
seat's way is worked out ahead against all that lands, the others' drops, deadly floors, gaps and knockbacks, and written as
spots: `soft` (kept to exactly, unless something really is about to land there) or `hold` (the same, and they stay put until
the hole beside them has closed). `caught ...` when building means no way was found for someone: look at that moment first.
- One stay in one place is one leg. Two legs in the same place overwrite each other's start.
- What a script gives (`p.go`, `p.camp`) is kept to. The start of a spot counts even when a knockback lands on the same moment.
- A bot that has set off keeps going (`setOff` in ReplayScript). Before, getting close early made it think again, and with a
  knockback coming it walked off elsewhere just before being thrown.
- A bot that is late sprints (7 to 8 yalms a second). More than about 20 yalms in three seconds is not walkable: give the
  nearest spots (P12S concepts).

`bearable()` in `build.py` weakens attacks that land too close together to be healed through: no more than `SOFT` (healers,
damage) or `HARD` (tanks) of their health inside 3, 6 and 12 seconds. It does not see autos or floors that hurt, so leave room
for those by hand. Tests run on real damage and only the bots' own healing.

## Idyllic Dream (`idyllic`, and the same stretch of `m12s2`)

`idyllic.dream(p, O)` writes all of it from second O. What goes to whom is settled as it is played:
- `bind`: each player clone takes whoever is nearest. `Copies="U3"` spawns a clone in the shape of whoever U3 is bound to (`Likeness`).
- Tethers 368 (defamation) and 369 (stack) start on anyone and are taken by walking through them (`exact="take:<clone>"` for
  bots). `lock` fixes each on its holder, and every later event with that `link` is moved to them. Two bots that got crossed
  up are put right; a player's mistake stays.
- `settle`: of each player clone's two selves (`when="U3:slam"` / `"U3:burst"`, one written as `off`) the one its player really did goes off.
- A tower's `take` moves what follows it (Doom, Hot-blooded, near and far) to whoever stood in it; `bane` kills whoever has
  Light Resistance Down; `push` is the wind's throw. `pick="near"/"far"` leaves out the one it comes from.
- `Still`: moving with Hot-blooded burns. `Cleanse`: each bot healer takes one Doom off; a player healer has to do their own.
- While the platforms are up the wall at 20 yalms is gone (`Widen`): they reach out to 24.
Map effect 33 is the room: 00200010 it is about to break up, 00800040 / 02000040 two platforms, 01000001 whole again.
Not known, so left out: whatever turns the room from red to blue at the first and second Twisted Vision.
`idyllic_wrong.py` is the same with mistakes put in; run it in the check after touching any of this: every pull should have deaths.

## Pandora (`pandora`, FRU's last phase)

Written from BossMod's timings and what replays of the duty show; no recording of our own. `rolls()` lays the six seams (32
layouts and which half is light); every strip hit is an `aoe`, and `p.solve` finds the ways through.
- `Skew` on an action: a cleave to one side of whoever it is aimed at (each wing is 240 degrees, its middle 60 off).
- `leash`: a tether kept on whoever is nearest or furthest. The buster after each cleave really goes on that person.
- Whoever has her swaps at each Paradise Regained: the other tank provokes during the cast, and keeps her until the next one.
- `pick="west"/"east"`: the nearest on that side takes the line; `front` leaves its debuff on them alone, `bane` kills a second of a kind.
- Pandora's Box has no `hits`, so nothing softens it: only the tank limit break (`lb`) does. The party list counts it as a wrong hit.
- Her health is what the bots can just about do. The limit break fills at 258s, as Ryne's does.

## Pandora with spreads (`pandora_spread.py`)

Pandora with Sinbound Thunder III (5y) on everyone at each of the eight pulses before Akh Morn. The spots are planned ahead over all eight pulses (a small beam search): near home, runs under about 9y, the last one within 7.6y of the stack. About 12% a hit. The vulnerability ends before the next pulse, so only two at once kill.

## UCOB (`tools/ucob_script.py`, `Replays/ucob.json.gz`)

- Not a savage script: run `python3 tools/ucob_script.py AnoMech/Gauntlet/Replays/ucob.json.gz` and commit the result. `ucob` works in `check.txt`, `film.py`, `score.py` and `looks.py` (they take fights of many stretches).
- Twintania's phases follow her health (`Pushes`: 74%, 44%, 0%) or the clock, whichever comes first. A mechanic that has started (`Event.g`, over at `Ends`) is played out first; one that has not is skipped (`ReplayScript.MoveOn`).
- The harness only hurts a boss when told to: line 4 of `check.txt` (`--kill 8159:60-150`: her health gone in 60 to 150 seconds, spread over the pulls), line 5 the same for the film.
- Heavensfall is dealt again until everyone has a way round the twisters and puddles.
- Tenstrike and Grand Octet still play one recording back. Grand Octet wipes the bots every time: it needs writing, from the static's strat.


## The Last Waltz (`waltz`): an original fight

Not one of the game's: the Oracle of Darkness in FRU's arena, 185 s to the enrage. Rewritten from nothing after the first one was rightly called baby mode.
What was wrong with it, for any fight written here:
- Never a sign of where to stand (an hourglass that was "north"). Eight people play these: what is on the screen is attacks, towers and debuffs, and the positions are theirs to work out.
- "One gets out, the rest stack" is not a mechanic. Everybody has a job at every beat, the jobs limit each other's room, and a mistake is still there a round later.
How it works now:
- Danse Macabre: two debuffs pass by whoever their blast hits (`BUGS`) and leave a ward for two rounds, so each goes caught, Aero, second, Powder. One- and two-player towers and two beams on the nearest hold everyone in place meanwhile. Wards end after two beats and before three.
- Retrograde: four attacks shown (`tell`), then for real last one first, 1.4 s of warning each; four apart and four together, pairs, light parties or the ring of ice fall on any of them. `spots()` has room for every one in every shape.
- Finale: both at once, no towers.
- `waltz_wrong.py`: a mistake a pull; put it on line 1 of `check.txt` after touching the fight. Never commit what it builds.

