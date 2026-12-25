namespace AnoMech.Core.Native.Interfaces;

// The Action-sheet columns the sim reads. Omen paths are the Omen sheet's raw Path (usually a bare
// name under vfx/omen/eff/); null when the action has none.
public sealed record ActionRow(
    uint Id,
    string Name,
    float CastSeconds,
    CastType CastType,
    byte EffectRange,
    byte XAxisModifier,
    string? OmenPath,
    string? OmenAltPath,
    uint ActionCategory,
    bool CanTargetSelf,
    bool CanTargetParty,
    sbyte AttackType,
    byte Aspect,
    // Aimed at a ground point: the server's ActionEffect then carries no animation target.
    bool TargetArea,
    bool IsPlayerAction,
    byte ClassJobLevel,
    uint ClassJobCategory,
    // The rest of what the bots' rotations read: recast, the action it continues a combo from, whether
    // it can be aimed at an enemy and from how far, PvP, its own job.
    float RecastSeconds = 0f,
    uint ComboFrom = 0,
    bool CanTargetHostile = false,
    sbyte Range = 0,
    bool IsPvP = false,
    int ClassJob = -1,
    // What a job's gauge pays for it.
    byte CostType = 0,
    int Cost = 0);
