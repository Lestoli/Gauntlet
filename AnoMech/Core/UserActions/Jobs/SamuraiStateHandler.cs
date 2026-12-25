using AnoMech.Core.Native.Implementations;
using FFXIVClientStructs.FFXIV.Client.Game;
using FFXIVClientStructs.FFXIV.Client.Game.Gauge;

namespace AnoMech.Core.UserActions.Jobs;

// Samurai's Sen (Setsu/Getsu/Ka bitfield) and Kaeshi: Namikiri — the non-scalar state a plain
// ResourceGauge can't hold. Sen count drives the Iaijutsu button (1→Higanbana, 2→Tenka Goken,
// 3→Midare Setsugekka) via GetAdjustedActionId. Kenki, statuses (Tsubame-gaeshi's among them) and
// Meditation stay in the JobActions data table.
//
// This is the reference example for a per-job state handler: gate on job, switch on the executed
// action id, write the gauge struct through a JobGaugeEdit, and combo-gate anything the sheet marks a combo
// bonus (read PRE-advance combo via PlayerCombo — so state handlers run before ActionEffectHandler).
internal sealed unsafe class SamuraiStateHandler : IUserActionHandler
{
    public void OnAction(ActionType actionType, uint actionId)
    {
        if (actionType != ActionType.Action) return;
        if (PlayerJob.Current != JobId.Samurai) return;
        using var edit = JobGaugeEdit.Begin();
        var jgm = edit.Gauge;
        if (jgm == null) return;

        switch (actionId)
        {
            // Sen generators — only on a valid combo finisher (off-combo grants no Sen):
            case 7480 when Combo(actionId): jgm->Samurai.SenFlags |= SenFlags.Setsu; break;   // Yukikaze
            case 7481 when Combo(actionId): jgm->Samurai.SenFlags |= SenFlags.Getsu; break;   // Gekko
            case 7482 when Combo(actionId): jgm->Samurai.SenFlags |= SenFlags.Ka;    break;   // Kasha
            case 7484 when Combo(actionId): jgm->Samurai.SenFlags |= SenFlags.Getsu; break;   // Mangetsu (AoE)
            case 7485 when Combo(actionId): jgm->Samurai.SenFlags |= SenFlags.Ka;    break;   // Oka (AoE)
            // Iaijutsu consume all Sen; the Tsubame-gaeshi each readies goes by its status (JobActions table):
            case 7489 or 7488 or 7487 or 36965 or 36966 or 7495: jgm->Samurai.SenFlags = SenFlags.None; break;
            // Ogi Namikiri takes no Sen; its Kaeshi alone is on the gauge, for 30 seconds.
            case 25781: Namikiri(jgm, KaeshiAction.Namikiri, NamikiriSeconds); break;
            case 25782: Namikiri(jgm, default, 0f); break;
        }
    }

    private const float NamikiriSeconds = 30f;
    private float namikiriLeft;

    public void OnScenarioStart() => namikiriLeft = 0f;

    public void OnTick(float deltaSeconds)
    {
        if (namikiriLeft <= 0f || (namikiriLeft -= deltaSeconds) > 0f || PlayerJob.Current != JobId.Samurai) return;
        using var edit = JobGaugeEdit.Begin();
        if (edit.Gauge != null) Namikiri(edit.Gauge, default, 0f);
    }

    private void Namikiri(JobGaugeManager* jgm, KaeshiAction ready, float seconds)
    {
        namikiriLeft = seconds;
        jgm->Samurai.Kaeshi = ready;
        *(ushort*)((byte*)&jgm->Samurai + 0x08) = (ushort)(seconds * 1000f);   // its timer, which the client counts down
    }

    private static bool Combo(uint actionId) => PlayerCombo.IsActiveContinuation(actionId);
}
