using System;
using AnoMech.Core.Native.Implementations;
using FFXIVClientStructs.FFXIV.Client.Game;
using FFXIVClientStructs.FFXIV.Client.Game.Gauge;

namespace AnoMech.Core.UserActions.Jobs;

// Black Mage's elemental gauge — the Astral Fire / Umbral Ice state machine plus Umbral Hearts,
// Astral Soul, Enochian's countdown to the next Polyglot, and the Paradox marker, as the
// gauge packets of real pulls show them. Spending Polyglot and Amplifier's stay in the JobActions data table.
internal sealed unsafe class BlackMageStateHandler : IUserActionHandler
{
    // Resolved (post-GetAdjustedActionId) ids. Fire/Blizzard resolve to Paradox while its marker is up,
    // so the base ids only fire on the neutral/transition case. Fire II / Blizzard II upgrade to their
    // High-* variants at level 82 — both handled.
    private const uint Fire = 141, FireII = 147, HighFireII = 25794, FireIII = 152, FireIV = 3577;
    private const uint Blizzard = 142, BlizzardII = 25793, HighBlizzardII = 25795, BlizzardIII = 154, BlizzardIV = 3576;
    private const uint Freeze = 159, Flare = 162, FlareStar = 36989, Despair = 16505;
    private const uint UmbralSoul = 16506, Transpose = 149, Manafont = 158, Paradox = 25797;

    public void OnAction(ActionType actionType, uint actionId)
    {
        if (actionType != ActionType.Action) return;
        if (PlayerJob.Current != JobId.BlackMage) return;
        using var edit = JobGaugeEdit.Begin();
        var jgm = edit.Gauge;
        if (jgm == null) return;
        var g = &jgm->BlackMage;

        switch (actionId)
        {
            // Fire I: neutral/ice -> Astral Fire I, already-fire -> +1 (cap 3); burns one Umbral Heart.
            // VERIFY in-game: whether Fire I from Umbral Ice lands on AF1 (assumed here, per the brief)
            // or instead drops to neutral (the "removes Umbral Ice" reading of the tooltip).
            case Fire:
                SetStance(g, g->ElementStance <= 0 ? (sbyte)1 : (sbyte)Math.Min(g->ElementStance + 1, 3));
                ConsumeHearts(g, 1);
                break;

            case FireII or HighFireII:
                SetStance(g, 3);
                ConsumeHearts(g, 1);
                break;

            case FireIII or Despair:
                SetStance(g, 3);
                break;

            case Flare:
                SetStance(g, 3);
                ConsumeHearts(g, 3);   // Flare consumes all remaining (heart cap is 3)
                AddAstralSoul(g, 3);
                break;

            case FireIV:
                ConsumeHearts(g, 1);
                AddAstralSoul(g, 1);
                break;

            case FlareStar:
                SetAstralSoul(g, 0);   // spends the full 6 stacks
                break;

            // Enhanced Manafont (level 84+): AF3 + 3 Umbral Hearts + Paradox.
            case Manafont:
                SetStance(g, 3);
                g->UmbralHearts = 3;
                g->ParadoxActive = true;
                break;

            // Blizzard I: neutral/fire -> Umbral Ice I, already-ice -> +1 stack (cap -3).
            // VERIFY in-game: whether Blizzard I from Astral Fire lands on UI1 (assumed) or drops to neutral.
            case Blizzard:
                SetStance(g, g->ElementStance >= 0 ? (sbyte)-1 : (sbyte)Math.Max(g->ElementStance - 1, -3));
                break;

            case BlizzardII or HighBlizzardII or BlizzardIII:
                SetStance(g, -3);
                break;

            case BlizzardIV or Freeze:
                g->UmbralHearts = 3;
                break;

            case UmbralSoul:
                SetStance(g, (sbyte)Math.Max(g->ElementStance - 1, -3));
                g->UmbralHearts = (byte)Math.Min(g->UmbralHearts + 1, 3);
                break;

            case Transpose:
                if (g->ElementStance > 0) SetStance(g, -1);
                else if (g->ElementStance < 0) SetStance(g, 1);
                break;   // no-op at neutral

            case Paradox:
                g->ParadoxActive = false;
                break;
        }
    }

    // Astral Fire and Umbral Ice last until something changes them; the timer on the gauge is
    // Enochian's, a Polyglot every 30 seconds.
    public void OnTick(float deltaSeconds)
    {
        if (PlayerJob.Current != JobId.BlackMage || polyglotIn <= 0f || (polyglotIn -= deltaSeconds) > 0f) return;
        polyglotIn += PolyglotSeconds;
        using var edit = JobGaugeEdit.Begin();
        if (edit.Gauge == null) return;
        var g = &edit.Gauge->BlackMage;
        g->PolyglotStacks = (byte)Math.Min(g->PolyglotStacks + 1, 3);
        g->EnochianTimer = (short)(PolyglotSeconds * 1000f);
    }

    public void OnScenarioStart() => polyglotIn = 0f;

    private const float PolyglotSeconds = 30f;
    private float polyglotIn;

    // Enter/maintain an aspect. Leaving Astral Fire III, or Umbral Ice III with three Umbral Hearts, for the
    // other one readies Paradox; what Astral Soul there was goes with Astral Fire.
    private void SetStance(BlackMageGauge* g, sbyte stance)
    {
        if (g->ElementStance == 3 && stance < 0 || g->ElementStance == -3 && g->UmbralHearts == 3 && stance > 0) g->ParadoxActive = true;
        if (stance < 0) SetAstralSoul(g, 0);
        g->ElementStance = stance;
        if (g->EnochianActive) return;
        g->EnochianActive = true;
        g->EnochianTimer = (short)(PolyglotSeconds * 1000f);
        polyglotIn = PolyglotSeconds;
    }

    private static void ConsumeHearts(BlackMageGauge* g, int n)
        => g->UmbralHearts = (byte)Math.Max(g->UmbralHearts - n, 0);

    private static void SetAstralSoul(BlackMageGauge* g, int stacks)
        => g->AstralSoulStacks = Math.Clamp(stacks, 0, 6);

    private static void AddAstralSoul(BlackMageGauge* g, int delta)
        => SetAstralSoul(g, g->AstralSoulStacks + delta);
}
