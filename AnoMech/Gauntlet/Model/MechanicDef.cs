using System.Collections.Generic;
using System.Numerics;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace Gauntlet.Model;

// One mechanic, in the JSON shape of the Mythic plugin's exports (field names, enum numbers and
// list shapes as that file format has them), so its exports paste straight in and Gauntlet's
// paste straight back. Fields this build doesn't act on are kept in Extra and written back on
// export, so a round trip loses nothing.
public sealed class MechanicDef
{
    public bool Enabled = true;
    public string Name = "New mechanic";
    // -1 combo, 1 attack on player position, 2 attack on entity, 3 attack on ground, 4 tether
    // between player and entity, 5 tether between players, 9 augment real attack (not played),
    // 10 random from bank.
    public int MechanicType = 3;
    // 0 circle, 1 rectangle, 2 cone.
    public int Shape;
    public int Variant;
    public float Length = 5f;
    public float Offset;
    // Rectangle: half width. Cone: half angle in degrees.
    public float Width = 2f;
    // Degrees; 0 = north (-Z), 90 = east (+X). On a player or entity it adds to their facing.
    public float Rotation;

    public List<string> PlayerNames = [];
    public List<string> PlayerNames2 = [];
    public List<Vec3> Positions = [];
    public List<string> PositionLists = [];
    public List<uint> DataIds = [];

    // Fight time for a top-level mechanic or combo. Ignored on a combo's children.
    public float MechanicDelay;
    // Pushes the whole mechanic back; the only timing a combo child has.
    public float GlobalDelay;
    // 0 on time, 4 only when a "random from bank" mechanic draws it. The event triggers (1 action
    // used, 3 lockon gained, 5 status gain, 6 status loss) are not played yet.
    public int TriggerType;
    public string BankTag = "";
    public int BankCnt = 1;
    public float AttackDelay;
    public float OmenSpawnDelay;
    public float OmenDuration;

    public bool Random;
    public int RandomPlayers;
    public string RandomPlayersTag = "";

    public string? VfxPath;
    public float VfxDuration = 2f;
    public bool UseScale;
    public float VfxScale = 1f;
    public uint LockonId;
    public int OmenId;
    // Draw the telegraph the game uses for this action (a ring looks like a ring), if it has one.
    public uint OmenAction;
    public bool AutoOmen;
    public Vec3 OmenScale = new() { X = 1f, Y = 1f, Z = 1f };

    public int MinPlayersInAttack;
    public int MaxPlayersInAttack;
    public bool PunishAll;
    public float AoeSize = 5f;
    public float Donut;
    // The action whose hit animation plays. 0 = no hit at all (visual only), 7 = invisible hit.
    public int Attack;
    // Played where the hit lands; the only hit visual a real duty can show.
    public string? AttackVfxPath;
    public bool RepeatAttack;
    public int RepeatAttackCount;
    public float RepeatAttackInterval = 1f;
    // How far each repeat moves along the attack's facing: an exaflare's step.
    public float RepeatAttackShift;
    public bool WildCharge;

    public int TetherId = 57;
    public float TetherDuration = 5f;
    public float TetherMin = 5f;
    public float TetherMax = 15f;

    public List<ConsequenceDef> Consequences = [];
    public int? RandomPunishmentCount;
    // Only players holding this status can be picked as targets (0 = anyone).
    public uint RequireStatus;
    // Left on everyone the hit catches, as the short vulnerability a spread or a pair leaves so
    // that a second one in the same moment is not survivable (see FightDef.DamageTakenByStatus).
    public uint HitStatus;
    public float HitStatusSeconds = 2f;
    public List<FilterDef> TargetFilter = [];
    public List<FilterDef> InMechanicFilter = [];
    // 0 on the player as they face, 1 aimed from AlterationPoint, 2 aimed from the entity AlterationDataId.
    public int TargetAlteration;
    public Vec3 AlterationPoint = new();
    public uint AlterationDataId;
    public bool ConsequenceNoSource;
    public bool RealtimePosition;
    public bool NumberPerCapturedLocation;
    public string Group = "";

    public uint StartCastId;
    public float StartCastDelay;
    public float StartCastDuration = 1f;

    public List<string> FacePlayerNames = [];
    public int FaceRandomPlayers;
    public bool FaceRealtimePosition;

    public List<MechanicDef>? Combo;

    // Gauntlet addition: a failed hit kills outright instead of relying on a status to do it.
    public bool Kill;
    // Gauntlet additions for the inn. Damage as a share of the victim's maximum health (tanks can
    // take a different share); health comes back over time while a healer lives.
    public float DamagePercent;
    public float TankDamagePercent;
    // For what the bots expect: the hit in points before defence (instead of DamagePercent), whether it is magic,
    // and that it is only on some of the party.
    [Newtonsoft.Json.JsonIgnore] public double BaseDamage;
    [Newtonsoft.Json.JsonIgnore] public bool? Magic;
    [Newtonsoft.Json.JsonIgnore] public bool OnSome;
    // DamagePercent is the total, shared equally among everyone caught (a stack marker).
    public bool SplitDamage;
    // The boss itself uses the hit action (its real animation), instead of an unseen helper.
    public bool FromBoss;
    // A game object (EObj id) left where the hit lands for this long: the real twister, puddle...
    public uint SpawnObject;
    public float SpawnObjectSeconds = 8f;
    // A trap (a twister): it sits there, and the first time anyone is caught in it it goes off
    // once - they take the hit, everyone else within TrapBlastRadius is thrown TrapKnockback yalms
    // away from it, TrapAction plays, and it is gone. Uses the repeat fields as how long and how
    // often it checks.
    public bool Trap;
    public float TrapBlastRadius = 8f;
    public float TrapKnockback;
    public int TrapAction;
    // Seconds after it appears before touching it sets it off: the moment to step out of your own.
    public float TrapArmSeconds;
    // The object appears this long after the hit goes out (when the projectile is seen to arrive).
    public float SpawnObjectDelay;
    // A hit that follows its player until it lands and then stays put: what it leaves behind
    // (the repeats) is where it landed, not where the player goes next.
    public bool StaysWhereItLands;
    // What each repeat takes, when that is not what the first hit takes (-1: the same).
    public float RepeatDamagePercent = -1f;
    // The consequences belong to what lingers, not to the first hit; and not for this long after it.
    public bool ConsequencesOnRepeatsOnly;
    public float RepeatGraceSeconds;
    // The hit does nothing when its target stands within 3 yalms of a marker of this name
    // (a neurolink dropped by a phase).
    public string NullifiedNearMarker = "";
    // The opposite: the hit only happens when its target stands on such a marker.
    public string RequiresNearMarker = "";
    // An enemy of this base id walks from the boss to each target, arriving as the hit lands
    // (the hatch's orb).
    public uint ChaserBaseId;
    // Its name row and the duty's own layout instance for it: with these the client treats it as
    // the fight's real actor (its own look and spawn animation), not a bare model.
    public uint ChaserNameId;
    public uint ChaserLayoutId;
    // The hit goes off when the chaser sent at its target touches them; AttackDelay is then the longest it waits.
    public bool OnChaserArrival;
    // Never picks whoever the boss is on.
    public bool ExcludeAggro;
    // Shown to the party as the mechanic begins (a call for what is coming).
    public string Announce = "";
    // Read on the mechanic's own player as it goes off: it only happens if they pass (or, inverted, fail).
    public List<FilterDef> SourceFilter = [];
    public bool SourceFilterInvert;
    // Gauntlet addition: which of the fight's phases this belongs to; its times count from that
    // phase's start.
    public int Phase;

    [JsonExtensionData] public IDictionary<string, JToken> Extra = new Dictionary<string, JToken>();

    [JsonIgnore] public bool IsCombo => MechanicType == -1;
}

public sealed class ConsequenceDef
{
    public uint StatusConsequence;
    public uint StatusConsequenceParam;
    public float StatusConsequenceDuration = 30f;
    public bool StatusConsequenceCleanse;
    public float Delay;
    // Gauntlet addition: only for the player the mechanic was on, not everyone it caught.
    public bool SourceOnly;
    // Gauntlet addition, for a knockback: compass bearings (0 north, 90 east) where a wall stands,
    // and how wide each is to either side. Thrown that way, a player stops at the wall instead of going over the edge.
    public List<float> SafeBearings = [];
    public float SafeHalfWidth = 22.5f;
    // Gauntlet addition: when its Delay is up, it only happens to someone still holding this status (a doom not cleansed).
    public uint OnlyIfStatus;
    public bool Knockback;
    public float KnockbackDistance;
    // Gauntlet addition: this consequence is death (after Delay), e.g. a debuff's one fatal tick.
    public bool Kill;
    public List<FilterDef> ConsequenceFilter = [];
    [JsonExtensionData] public IDictionary<string, JToken> Extra = new Dictionary<string, JToken>();
}

// A condition on a player: every (or any) selector in Yes has to match and none (or not all) in No.
public sealed class FilterDef
{
    public bool YesAnd;
    public bool NoAnd;
    public List<SelectorDef> Yes = [];
    public List<SelectorDef> No = [];
    [JsonExtensionData] public IDictionary<string, JToken> Extra = new Dictionary<string, JToken>();
}

// The format's selector is a full Splatoon-style actor reference. Gauntlet reads the part mechanics
// actually use on players, "holds these statuses"; a selector with no status condition matches.
public sealed class SelectorDef
{
    public bool refActorRequireBuff;
    public List<uint> refActorBuffId = [];
    public bool refActorRequireAllBuffs;
    public bool refActorRequireBuffsInvert;
    [JsonExtensionData] public IDictionary<string, JToken> Extra = new Dictionary<string, JToken>();
}

public sealed class Vec3
{
    public float X, Y, Z;
    public Vector3 ToVector3() => new(X, Y, Z);
    public static Vec3 From(Vector3 v) => new() { X = v.X, Y = v.Y, Z = v.Z };
}

// A named set of ground spots; a mechanic that names the list draws Min..Max of them at random.
public sealed class PositionListDef
{
    public System.Guid Guid = System.Guid.NewGuid();
    public string Name = "List 1";
    public List<Vec3> Positions = [];
    public int Min = 1;
    public int Max = 1;
}

// Everything that plays in one arena: the mechanics, their spot lists, and where the arena is.
public sealed class FightDef
{
    public string Name = "New fight";
    // The duty this fight's mechanics are laid out for. In a real duty the fight arms itself only
    // there; in the inn it is the arena that gets loaded.
    public uint TerritoryId;
    public Vec3 Center = new() { X = 100f, Y = 0f, Z = 100f };
    public float ArenaRadius = 20f;
    // The arena is a square, ArenaRadius from its middle to each side.
    public bool SquareArena;
    // Written here: draw the edge, put down the standard waymarks.
    public bool OwnMarks;
    // What the arena's floor effects rest in (slot -> state), in one of the simulator's own arenas.
    public Dictionary<string, int> FloorStates = new();
    // Where to start from in the run settings: a mechanic's name and the second it starts at.
    public List<JumpDef> Jumps = [];
    public List<MechanicDef> Mechanics = [];
    public List<PositionListDef> PositionLists = [];
    // Run on top of the real fight when its duty is entered with the plugin's live mode on.
    public bool ArmInDuty;
    // Inn only. Each phase has its own boss and health; the next starts when that boss dies. With
    // none, the run uses the single boss from the run settings.
    public List<PhaseDef> Phases = [];
    // Inn only. Holding one of these statuses multiplies the damage taken (a tankbuster's vulnerability).
    // Placeholder number -> status name, resolved when a bundled fight is read.
    public Dictionary<string, string> StatusNames = new();
    public Dictionary<uint, float> DamageTakenByStatus = new();
    // Inn only: where the bots go and when. Seats a person holds are counted but never moved.
    public List<BotStepDef> BotPlan = [];
    // Bots step out of telegraphed attacks that aren't soaks, on top of the plan.
    public bool BotsDodge = true;
    // Inn only: a fight-specific script that plays what the mechanic list can't describe ("p9s").
    public string Script = "";
}

public sealed class JumpDef { public string Name = ""; public float At; }

public sealed class PhaseDef
{
    public string Name = "Phase 1";
    public uint BossBaseId;
    public uint BossNameId;
    // Instead of a name id: the boss's name as the game writes it, looked up when the phase starts.
    public string BossName = "";
    public float HpMillions = 20f;
    // The phase ends when the boss falls to this much health instead of dying (0 = it dies).
    public float EndsAtHpPercent;
    // Carries on with the previous phase's boss and health bar instead of bringing in a new one.
    public bool SameBoss;
    // Seconds into the phase at which everyone dies if the boss still stands (0 = never).
    public float EnrageSeconds;
    // Counted from this boss's first hit instead, across every phase it lasts (a boss whose phases are health thresholds).
    public float EnrageBossSeconds;
    // Where the boss stands, as an offset from the arena centre, and its facing (degrees, 0 = north).
    public float BossX;
    public float BossZ;
    public float BossFacing = 180f;
    // The boss turns to this seat and swings at it: an auto-attack action id and seconds between.
    // Dropped where the boss stands as the phase starts, for the rest of the fight (EObj id), and
    // remembered under this marker name for mechanics and the bot plan.
    public uint DropObjectId;
    public string DropMarker = "";
    // A status everyone standing within 3 yalms of a dropped object holds for as long as they stay.
    public uint DropStatusId;
    // Each boss auto-attack takes this share of the tank's health.
    public float AutoAttackDamagePercent;
    public string TankSeat = "T1";
    // The duty's own layout instance for the boss, as for a chaser.
    public uint BossLayoutId;
    // What a boss that is dressed like a character carries and wears.
    public ulong BossMainHand;
    public uint[] BossEquipment = [];
    // The boss walks after whoever it is on, so the tank places it.
    public bool BossFollowsTank;
    // The boss holds the way it faces instead of turning to whoever it is on (its front and rear cleaves are read off it).
    public bool BossKeepsFacing;
    public uint AutoAttackId;
    public float AutoAttackInterval = 3f;
    // A boss that arrives untargetable becomes targetable this many seconds into its phase.
    public float TargetableAfter;
}

// One instruction of a bot plan: at Time in Phase, the seats it applies to are lined up by
// Priority and sent to Spots in that order (first matching seat to the first spot, and so on).
// A person's seat takes its place in the line so the bots land where the strat expects them.
public sealed class BotStepDef
{
    public string Note = "";
    // The first bot among the seats provokes the boss onto itself. Seats may also name MT (whoever
    // the boss is on) and OT (the other tank).
    public bool TakeAggro;
    public int Phase;
    public float Time;
    // Empty = every seat.
    public List<string> Seats = [];
    // Conditions on a seat, all optional: picked by / not picked by the named mechanic this phase,
    // holding / not holding a status.
    public string TargetOf = "";
    public string NotTargetOf = "";
    public uint Status;
    public uint NoStatus;
    // Only if this mechanic has begun in the current phase (which of two random variants is in play).
    public string IfMechanic = "";
    // With ToMarker: the first of the seats (in party-list order, or Priority) takes the first marker put down, the next the second, and so on, instead of each taking the nearest.
    public bool MarkerByOrder;
    // Go to where this mechanic is (a circle put down under someone), wherever that turned out to be.
    public string ToMechanic = "";
    // Of the seats the step would apply to, in order, only this one (0 = first). -1: all of them.
    public int PickIndex = -1;
    // The order seats are assigned in; seats not listed come last in T1..D4 order.
    public List<string> Priority = [];
    public List<Vec3> Spots = [];
    // Instead of Spots: stand on this seat (a stack), or keep this far from the boss toward north
    // rotated by Bearing degrees clockwise (a clock spot that follows the boss).
    public string FollowSeat = "";
    // Stand on whoever the named mechanic picked (a stack marker), and keep following them.
    public string FollowTargetOf = "";
    // Go to the nearest marker of this name (a neurolink).
    public string ToMarker = "";
    public float BossDistance;
    public float Bearing;
    public float Speed = 6f;
}
