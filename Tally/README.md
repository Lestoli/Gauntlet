# Tally

A DPS / HPS meter for FFXIV with per-skill breakdowns and pull history.

## Build

Double-click `build-tally.cmd` in your repos folder (extracts the first time, then builds). Add `Tally\Tally\bin\x64\Release\Tally.dll` under `/xlsettings` > Experimental > Dev Plugin Locations, enable it in `/xlplugins`.

`/tally` shows/hides the meter, `/tally settings`, `/tally clear`.

## Using it

- The **meter** shows one bar per player (coloured by role) with DPS and % share. **DPS/HPS** button switches between damage and healing; **...** opens settings.
- The dropdown at the top picks **Current / latest** or any **previous pull** (zone, start time, length).
- **Click a player** to see every skill: damage or healing, % of their total, DPS, hits, crit %, direct-hit %, average and max hit. Switch players from the dropdown in that window. DoTs and HoTs are listed as their status, e.g. "Higanbana (DoT)"; pet skills say "(pet)".

## Damage taken

The mode button cycles **DPS / HPS / Taken / GCD**. **Taken** ranks players by damage taken. Click a player, then **Damage taken**: every enemy attack (and enemy DoT) they took, with total, share, hits, average and max. Click an attack to list every hit: when it landed, how much, who it came from (crit / block / parry noted), and **every status they had at that moment** as icons (hover for the name; stack counts on the icon; debuffs underlined in red and listed first).

Statuses are read when the hit arrives, which is right after the game locks the damage in, so a mitigation used a split second too late can still show. Up to 300 hits per attack per pull are kept.

## GCD uptime and clipping

The meter's mode button cycles **DPS / HPS / GCD**. GCD mode ranks everyone by **GCD uptime**: how much of the fight their GCD kept rolling, plus how many times they **clipped** and how much time that cost. Hover for details; the player window shows it too.

- A GCD starts when its cast bar starts (casted GCDs) or when it lands (instant GCDs). GCD skills are the ones in the GCD cooldown group.
- How long a GCD should take: for you, the game's own GCD timer. For others, the skill's base recast × their speed, learned from their own GCDs (clips only make GCDs longer, so their fastest normal ones show their real speed), so no one needs to share stats.
- Time only counts while a hostile enemy is targetable and the player is alive, so downtime (boss untargetable, deaths) doesn't lower anyone's uptime.
- A late GCD (gap up to 2.5s) counts as a clip; longer gaps are idle time (moving, disengaging).

Other players' numbers are estimates within a few hundredths of a second: instant GCDs are timed when they land, and speed buffs change their GCD mid-fight.

## Where the numbers come from

Not the chat log (it depends on your chat filters and doesn't say who a DoT tick belongs to). Tally reads the combat data the battle log is built from:

- **Hits and heals** come from the action effect packets: skill, amount, crit and direct-hit flags.
- **DoT/HoT ticks** come separately (ActorControl category 23 on the target) with the status id, amount and usually who applied it. When the applier isn't included, Tally checks the target's statuses: whoever applied that status gets the tick; if several players did, it's split between them. Ticks with no status (some ground effects) are listed as "Ground / other DoT".
- **Pets and companions** count for their owner.

A pull starts with the first damage and ends a few seconds after you leave combat; its length runs from first to last event. Only you, your party and alliance are counted by default.

The tick hook uses the same ActorControl byte pattern as Herald; if a patch breaks it, the meter says so and only direct hits are counted until it's updated.
