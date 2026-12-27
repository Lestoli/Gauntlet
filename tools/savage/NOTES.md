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
Every Twisted Vision turns the room over: sky 106 then 107 by turns, slot 1 with it (0x02000400 / 0x00200040 five seconds ahead, then
0x08000010 / 0x00800100), slot 32 off while the platforms are up. All from the March recording, which stops at the towers (T+138): the
three visions after that follow the same pattern but have not been seen.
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


Twintania and Nael, and golden Bahamut, are written without a recording. An actor marked `Both` has to be down too before the stretch is over, and lets each of two bosses swing at a tank of its own; `Fills` puts everyone back to full (Phoenix). Slashing Resistance Down only counts for what slashes now.
Guesses there: where the two are held (Twintania north, Nael south, both facing out), who baits Liquid Hell, every hit's strength past the ones the recordings have, what the two have to live; that the lanes of the exaflares can come from any of eight ways. Simpler: either of the two may die long before the other; everyone lies down for Teraflare but nobody dies of it; the enrage is one hit on all, not one each.
Thermionic Beam, and Megaflare's spreads and puddles, are as wide as the game draws them (4, 5, 6): the recordings had made the last two too small. `drawn.py` reads the ultimates' scripts in `tools/` as well, so `looks.py` and `film.py` know their old four-figure actions.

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

## Arenas (`arena.py`)

`python3 tools/savage/arena.py --all` holds every fight's room, sky, floor effects and deadly floor against `ROOMS`; the check workflow runs it
on whatever is on line 1 of check.txt. Run it after touching any `p.map`, `p.sky`, `p.director` or `p.zone`, and give a new fight its line in
`ROOMS` with where it was seen. A sky nobody has seen stays None and is printed as not known.
- A recording is the best source: in `FFXIV_004000174BAC5C65_002.dat` (March 2026) weather is opcode 784 (id, fade), map effects 472
  (director 0x800375D1, state, slot at byte 8), casts 992. Opcodes move every patch: weather is 8 bytes, rare, id then a float of 1.0; map
  effects 16 bytes beginning with the director.
- Skies seen for M12S: 105 as part 2 begins, 106 / 107 through Idyllic Dream, 108 between the parts. Part 1's is not known.
- M7S parts 2 and 3 are both at (100, 5), height -200. M8S part 2: a platform's effect ON is the platform being there.
- M11S's floor splits on a director update (0x8000000D: 1 whole, 2 split, 8 west gone, 16 east gone), not on a map effect; 0x16-0x19 are its portals.
- The plugin copies each duty's level file to `gauntlet-logs/levels` in its config folder once. The skies a duty has are listed in it.
Not known: how P12S part 2's small room arrives, P1S's ring round the cells, the cracks under M12S part 1's other layout, and the
sky of every savage fight but M12S part 2.

## Who does what, and how they move (`motion.py`, `real.json`)

Four checks, all on every key in check.txt: `score.py` (played), `looks.py` (seen), `arena.py` (the room), `motion.py` (how they get about).
`lib.py` settles three things for every fight as it is rolled, from `real.json` ({action: [cast bar, bar and the wait after, base ids of who does it]}, out of BossMod's notes):
- `bars`: a bar is as long as it really is where its caster has the time; an action with none gets none. Our own fights (`OURS`) are left alone.
- `doer`: a move of somebody's body cast by a helper is also played by whoever really makes it, if they are on the field: a bar just ended in it,
  else whoever is gone with it, else the nearest. Put the add on the field and it finds it.
- `gait`: nobody pops. `HOPS` has each boss's own reposition; a `put` with `s` is a leap (model settles s seconds later), with `id` the move that carries it.
  Read out of the March recording: the effect goes out aimed at the landing, ActorMove settles it 0.9s later for a reposition, 0.4-0.5s for a slam.
  Without a known move they run. Adds taken off the field fade (`FadeOut`), 1.2s after their last move at the soonest.
An add must not be called H1, H2… or K: those are the unseen casters and the boss (P4S part 2 had eleven that were).
Ravenous Reach (M12S) is from ten yalms behind the middle, sideways (46234/46953 east, 46235/46954 west), by the recording.


## Party cooldowns, and healers who look ahead (24 December)

- `PartyPlan` places the party's cooldowns over every hit still to come, after the tanks have had theirs (`TankPlan`): each goes where
  it takes the most off the whole fight's danger. The harness prints both plans; `DEATH`/`FELL` lines say how hard the hit was, what
  barrier and health it went into, and what mitigation was up.
- Reprisal did nothing, for bots or players, until this: its tooltip reads "damage dealt by nearby enemies" now.
- Shapes going off (Forsaken) hit tanks for a share of their own health. They hit in points now, less a tank's defences.
- `Doomed` / `Short` / `Aimed` in BotRotation: who the healers save first.
- Still thin: Chaos and Exdeath from 4:00 on (black holes), where about half the test pulls lose somebody.
- UCoB's recordings end with Grand Octet. What comes after (Twintania and Nael together, golden Bahamut) is from cactbot's timeline, BossMod's states and the simulator's own exaflares: see the end of the section on it.

## A fight in several phases, and building here (25 December)

- `PARTS = [(FIGHT, pull), (FIGHT.part(name, boss, ...), pull), ...]` in a script: each phase has its own clock and boss; killing a boss (`killed`) moves on.
  `p.leave`/`p.arrive` are the warps out and in; `p.begin` places the boss as a phase opens.
- `Falloff` works with `Base` now, `FarPercent` being what is left at the edge. `Covered` (build.py) says a hit lands under a limit break. `Shelter`: shut in a gaol.
  `pick="path"` with `who`: goes for one, stops at the first in the way. `lb` with n="heal" is the healers' limit break; `duty` is the director's own byte; `gim` an object's shared group.
- The plugin and the harness build and run on Linux with the .NET 10 SDK and Dalamud's zip (`DALAMUD_HOME`). The harness needs every sheet CsvGameData asks for: without ClassJobCategory the bots lose half their mitigation and the numbers mean nothing.
- `--kill base:seconds,base:seconds` pushes each boss; without it a fight in phases never leaves its first.

## The Weapon's Refrain (`uwu`)

All five phases, from cactbot's and BossMod's timings; places in Predation, Annihilation and Suppression from the simulator's own scenarios. Guesses: Ifrit's sky (26, his trial's) and Lahabrea's;
how many plumes and where; which boulders come second round Titan; the order of the four charges; damage of everything. Simpler than the real one: primals wake by the clock, not by being hit;
Friction's Thermal Low goes to fixed seats; satin plumes do not put anyone to sleep; Magitek Bits and Lahabrea die to ordinary damage (the healer's and tank's limit breaks are used, the caster's and melee's are not needed);
infernal fetters do not hurt; Titan's arena shrinks once; landslides are aimed when the pull is rolled, not at whoever they should follow; razor plumes are left out of Suppression.

## The Epic of Alexander (`tea`)

All five phases, from cactbot's timeline and BossMod's states and modules; the limit cut, Wormhole Formation, the arena's objects and the skies of the first three phases from the simulator's own recorded scenarios;
the doubles, the trines, the prisons, Temporal Stasis from Splatoon's scripts. New in the script engine for it: `must` (moving, standing still, near or far from someone, holding a status), `march` (walked to or from someone),
`feed` (an add swallowed: more than a quarter of its health left hurts everyone), `brace` (bots use Arm's Length or Surecast), `Faced` knockbacks (looking at the caster stops them), `Linger` and `Not` on a passed debuff (Nisi), `put` with `l` (behind whoever `at` names).
Guesses: damage of everything; where the storms, dolls and emboli stand; what the first hand asks for; the last phase's sky (the third's is kept); how many storms' tethers Drainage has (two, on the tanks); three throttles;
which seats the compressed debuffs, ice and mines pick; Inception's places after the crystals; three jumps in beta. Simpler than the real one: the hand goes where it should by itself, and Hand of Pain does not compare healths;
the dolls share one health (all of it gone before they are fed is a wipe); Nisi is copied by touching for a third of a second; the plasma shield can be hit from any side; the heart need not be steered, and crystals left up are not punished;
Temporal Stasis and the prisons do not hold a player still; Alexander Prime cannot be killed early.
The harness's `--kill` takes `base@stretch:seconds`, and works on adds.

## Dragonsong's Reprise (`dsr`)

Nine stretches: Ser Adelphel and Ser Grinnaux; Ser Charibert; King Thordan; Nidhogg; the Eyes; Haurchefant; King Thordan again; Nidhogg and Hraesvelgr; Dragon-king Thordan. Timings are cactbot's and BossMod's, shapes and roles BossMod's;
Nidhogg's dives, both trios of the second Thordan, Wroth Flames and the exaflares follow the simulator's own recorded scenarios. New for it: a room of its own per stretch (`Radius`, `Square` on a segment: `FIGHT.part(..., radius=, square=)`),
people's clothes and weapons on adds (`dress=(weapon, [equipment])`), `drop(..., l=, f=)` (a mark so far ahead of somebody, the way they face: the arrows' towers), `wash` (a pool that takes a debuff off the first to step in it).
An unseen caster set on a mark made at the same moment used to go before the mark was there, so its marker was drawn in the middle of the room (or where the last one was): fixed in `helper`, for every fight that does it.
Guesses: damage of everything; the first Thordan's sky, and so his floor (the duty's default is kept, under a round edge) and the Eyes' (Nidhogg's is kept); the swords and faces of Adelphel, Janlenoux, Hermenost and Haumeric; Spear of the Fury's line and where Haurchefant stands;
where Shining Blade's timing falls between the two that are known; where the dimensional pools and first towers lie; the last phase's towers (8.6 yalms out, a third of the room apart) and gigaflares (14 out); where the Eyes hang and Nidhogg himself behind them (left out).
Simpler than the real one: red and blue in the Eyes' phase change hands by the clock, for those standing together; the two soul tethers start on the tanks; Holiest Hallowing is left out, so there is nothing to interrupt; dragons need not be kept level;
Trinity's third goes to fixed seats in turn, not to whoever is nearest; which breath one had does not change what Cauterize does; Heavenly Heel does not make the next hits deadlier, though the tanks change over; Broad Swing's debuff is left out.

## The Omega Protocol (`top`)

Six stretches: Omega; Omega-M and Omega-F; Omega, Hello World (with the intermission before it and Oversampled Wave Cannon after); Blue Screen; Run: Dynamis (Delta, Sigma, Omega); Alpha Omega. Timings are cactbot's and BossMod's, shapes and roles BossMod's;
Party Synergy, the three Dynamis versions and the squares of Cosmo Arrow follow the simulator's own recorded scenarios. Hello, World runs on rules (`BUGS`): Overflow and Synchronization go to whoever they hit, the rots to whoever stays within 1.2 yalms for 0.9 seconds, and all go off on their own clocks.
New for it: `bond` (two tied together until near or far enough), `screen` (a monitor: a blast on two of those it points at; a player's own facing counts), `hello` (near and distant world, three hops, worked out as they go), `must` with `lead` (the first in a line has to be a tank),
several tethers to be taken from the same enemy (`0.0:K#1`, `0.0:K#2`), and bots only take the tethers they are told to, not every one they walk through.
Guesses: damage of everything; the skies of Hello, World and Blue Screen (78 is kept); how far out the towers of the first phase are (14); that both rounds of Wave Cannon Kyrios are on all six who are not tanks, and Ballistic Impact on all eight; where the two with the tethers, the archer and the flares are in Limitless Synergy;
which of the arms are left and right in the intermission; where Unlimited Wave Cannon's four lines start (45 degrees apart, right across the middle); how many comets and meteors there are, where, and what they have to live; how far apart the flares have to be.
Simpler than the real one: Packet Filter is only shown, it does not keep anyone from hurting either of the two; Omega-M is out of reach during Passage of Arms, rather than shielded; Dynamis stacks are counted and shown, but do nothing, and who has the monitors and tethers of the last version does not hang on them;
fists that meet the wrong colour are only judged by who should have met whom; Magic Number and Cosmo Memory have the limit breaks used on time by themselves; a rot is not caught in passing, only by standing together.

## Futures Rewritten (`fru`)

Six stretches: Fatebreaker; the Usurper of Frost; the Ice Veil; the Oracle of Darkness; Usurper and Oracle; Pandora. Timings are cactbot's and BossMod's, shapes and roles BossMod's; Diamond Dust, Light Rampant, Apocalypse and Darklit Dragonsong follow the simulator's own
recorded scenarios. Ultimate Relativity, Crystallize Time and Pandora are the fights of those names, set into it by `joined` (a fight played from a given moment on, with its own spots, casters and debuffs). The short ones are still there by themselves.
`score.py` now also names every attack that was written and never went off: an unseen caster that never came on the field had two stretches passing with nobody hit.
Guesses: damage of everything; Fatebreaker's sky; which strategy each part is stood for (tanks and healers on the cardinals, Fall of Faith west and east); where the storms of the Ice Veil land and how long what they leave lasts, that they are on whoever is by each crystal, and what the crystals have to live;
when the veil itself can first be hit; what Junction looks like before the Oracle is there; how many of Darklit's chains' yalms are too few (4, for the simulator's 9.5 is marked unsure and the strategy itself comes near it).
Simpler than the real one: the Usurper cannot be killed in the shared phase and the two need not be kept level for Morn Afah, only the Oracle's health ends it; the Fragment of Fate is not hurt by anything; nobody is frozen by Swelling Frost; a fifth stack of Lightsteeped does nothing; a snapped chain does its own damage;
a tower of Fatebreaker's takes any number from what it asks for up; Black Halo and the dances do not leave a tank weak to the next.

## Dancing Mad (`dmu`)

Five stretches. Kefka and his second form come from the recordings (`tools/dmu_script.py`); Chaos and Exdeath is written (`tools/dmu_p3_script.py`), and so are Kefka Says and the last form (`tools/savage/dmu_end.py`), from a recorded pull that got to the last enrage. `dat2rec.py` reads recordings of both patches by itself.
All of it is made with `python3 tools/dmu_script.py AnoMech/Gauntlet/Replays/dmu.json.gz`. New for it: two bosses kept level and what happens when only one falls (`Both`, `Alone`), a boss each half of the party may hit, `must` with `side`, bots that go loose part of the way through a stretch.
Bots' damage on a boss was never counted in the test harness, so every fight's health had only ever been tried with `--kill`: it counts now. `--kill` brings a boss down along a line, whatever bots do to it, and what they dealt is in each `pos` note.
Guesses: damage of everything; the order of the floor's corner squares (25 and 26); that Chaotic Holy is meant for four together (the recorded party used an invulnerability); which way each strategy goes.
Simpler than the real one: health is what bots manage in the time (Chaos and Exdeath 28 million each of 37.6, Kefka Says 27.5 of 34, the last form 47.5 of 56.9); the pause before the last form is ten seconds; standing still in the last Blizzard III kills instead of freezing;
the squares Forsaken puts under players are not snapped to the grid, nor left burning; raid-wides are eased where too many land at once for bots to heal.

## Health (`health.json`)

What a phase's bosses may have for bots to kill them before it ends: nine tenths of the least that bots were seen to deal by then, where that is less than what the fight asks for. `build.py` puts it in. Measured with each boss held alive to the end of its phase and what bots dealt it read from the `dealt` notes; adds that have to die by a moment are set the same way in the fights themselves. UCoB's is in `ucob_script.py`.
Every fight was then played through without `--kill`: all of them end with the boss dead, 20 to 60 seconds before the enrage. A boss that comes back in the next stretch without having been killed (Bahamut between his trios) keeps the health it had.
When a phase with a smaller room starts early, whoever stands outside it is brought in, and its wall starts a second later.

## UCoB: Raven Dive and Tempest Wing

From the recordings: Tempest Wing's second part (9944) is a burst of five yalms round each tethered player, a second after the tethers go off, that throws everyone else in it 50 yalms (Knockback row 111). The tanks stand apart from each other and from the rest until both are done.
Raven Dive (9918) throws whoever is within three yalms of its target (nobody was caught by one in 40 recorded, so this is from guides); its target is anyone, with nothing shown, so everyone spreads for it.

## Getting it wrong

What a mistake does is a rule, not a script of who was meant to be hit:
- `soaks` with Count and Max: any other number in it goes off on everyone (Hello, Near/Distant World for exactly one); with Inside, only on those standing in it (Enumeration, for exactly three).
- `fight.short`: a stack with too few in it leaves a debuff on each (Mark of Mortality), and a second is death. Any stack with half its people or fewer kills them.
- `fight.piles`: a debuff that piles up, and how many are too many (Lightsteeped).
- A status given within 0.35 s of an attack on its holder is that attack's (`via`): whoever it really catches has it.
- `handon` (Mortal Vow): to one of those near its holder; nobody there wipes. `BUGS` with `Clash` (Nisi): two different ones touching kills both.
- `fight.trade` (Clawbound and Fangbound): touching trades them, 3 s before either can again; `meet` sends a bot to a real player; `recast` swaps parts when somebody holds another colour than planned.
- `KeepApart` in ReplayScript steers bots round anybody they must not touch.
- By attack id: `bane` (death to whoever has one of these debuffs on), `only`, `kills` (by seat), `wreck` (hits somebody with it on: everyone dies), `purge` (takes debuffs off), `takes` (one of a pile), `apart` (the two bosses' health further apart than this: death to those hit).
- `fight.fatal`: a debuff that kills when it runs out; `If="struck"` only those not hit meanwhile, `"spared"` only those who were.
- `fight.contacts`: two debuffs gone as their holders touch, one a spark takes off, or one handed on whole (Role Call).
- Events: `own` (a cone goes out the way a real player faces), `under` (the colour of floor they really stand on), `must` with `struck` / `alone` / `near` / `far` / `lack`.
These have to stand above `PARTS`, which copies the fight.
Try one with the harness: `--wrong D3:H1:98:100:Cruise` (seat, whom it stands on or x/z, from, until, part of the phase's name).

Aggro (`Threat.cs`): everybody's own damage and healing, ten times over in a tank's stance; Provoke goes 10% over the top, Shirk gives away a quarter.
