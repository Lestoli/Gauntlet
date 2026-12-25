# UserActions coverage — overview

How completely the `UserActions` module resolves each job's **client-observable, non-damage**
behaviour (job gauges, status grants/procs, combo advancement, button swaps, cast interrupts).
Damage, healing, and mitigation numbers are out of scope by design.

Two layers resolve a player's own actions client-side:
- **Data table** (`JobActions.cs`) — per-action scalar gauge writes, status grants, linear-combo
  gates, proc chances, status clears, gauge spends (`CostGauges`, keyed on `(job, costType)`), and
  passive/decay gauges (`TimedGauges`). `Jobs/JobTraitHandler.cs` holds what a job's traits do beyond
  one action (Blood Weapon's Blood, Wrathful, Life of the Dragon, Enshroud's end, the Queen's timer, the Faerie Gauge...).
- **Per-job state handlers** (`Jobs/<Job>StateHandler.cs`, one `IUserActionHandler` each) — the
  non-scalar gauge state a scalar can't hold: bitfields, packed bytes, enums, arrays. Present for
  SAM (Sen/Kaeshi), BLM (elemental gauge), SMN (trance/attunement), AST (cards), MNK (beast
  chakra/nadi), PCT (canvas/motifs), DNC (dance steps), VPR (serpent/dread combos).

One doc per job in this folder lists every action with a ✅/⚠️/❌/➖ mark and a short list of what
doesn't work. Marks: ✅ works · ⚠️ partial · ❌ not simulated · ➖ nothing to simulate.

## Per-job state

| Job | Remaining gaps |
|-----|----------------|
| DNC | — |
| RDM | — |
| AST | Horoscope's re-press |
| SCH | Emergency Tactics; the fairy herself is not in the arena |
| SMN | the summons themselves are not in the arena (their damage is) |
| BRD | Repertoire's own 3s countdown is not on the gauge |
| BLM | MP |
| the rest | none known |

Checked against real play: `Gauntlet.Harness --gauges tools/verify/ref/gauges.json` presses what a real level 100
player of each job pressed in the first 135 seconds of a 7.5 kill (FFLogs) through this module and compares the job
gauge at every press with the one the game sent that player. All 21 jobs match; what is left in the list it prints is
what the log had from elsewhere (a monk's critical hits, a paladin's auto-attacks, a Kaeshi or a song's flag a moment
later). Run it after touching anything here.

## Recurring open gaps

- **Gauges fed from outside**: SGE Addersting comes from a Eukrasian Diagnosis barrier used up, DRK Dark Arts from The
  Blackest Night's, SAM Kenki from Tengentsu taking a hit (PlayerKit → JobTraitHandler); MNK Chakra from critical hits and
  Brotherhood, DNC Esprit from the party (TrainingBoss).
- **Cast-time enablers** — Swiftcast (all casters/healers), BLM Triplecast, and RDM Acceleration are
  granted and consumed by `CastTimeHandler`; cast time is client-side, so the granted status makes the
  next cast instant. One enabler is consumed per spell in priority order Acceleration → Dualcast →
  Swiftcast. **RDM Dualcast** is granted (on cast completion) and consumed like the others, but the
  client ignores a granted Dualcast status for cast time, so `CastTimeHandler` answers the client's
  cast-time query (`GetAdjustedCastTime`) with 0 for the next spell itself. Duration cast-time
  reductions (Ley Lines, Lightspeed, Presence of Mind, PCT Inspiration) are granted in the data table
  and applied by the client.
  (SCH Seraphism, WHM Divine Caress, and AST Neutral Sect / Earthly Star / Macrocosmos are now wired.)
- **NIN mudras are tracked by the plugin** — the native Ten/Chi/Jin → Ninjutsu selector reads an
  internal ordered-sequence value FFXIVClientStructs never exposes, so `NinjaStateHandler` keeps the
  sequence and answers the client's action-id query (`GetAdjustedActionId`) with the jutsu.
- **What the buttons do with it** — that the client swaps and lights each button from these gauges and statuses is the
  client's own work and only seen in the game; the values themselves are the ones real play showed.
