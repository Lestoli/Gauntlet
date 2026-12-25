using System;
using AnoMech.Core.Native.Implementations;
using FFXIVClientStructs.FFXIV.Client.Game;
using FFXIVClientStructs.FFXIV.Client.Game.Gauge;

namespace AnoMech.Core.UserActions.Jobs;

// Summoner's non-scalar gauge: the demi-summon trance (SummonTimer + the Phoenix/Solar-Bahamut
// "primed" bits and the three Arcanum), the elemental attunement (packed Attunement byte + AttunementTimer), and the
// two Aetherflow-stack bits. The Favor/Trance/Arcanum statuses are granted by the JobActions data
// table already — this only writes the SummonerGauge struct.
//
// Attunement is a packed byte: AttunementType = Attunement & 3, AttunementCount = Attunement >> 2,
// so a write is (count << 2) | type. All values as the gauge packets of a
// real pull show them.
internal sealed unsafe class SummonerStateHandler : IUserActionHandler
{
    // Attunement type codes (Attunement & 3). Ordered Fire/Earth/Wind = Ifrit/Titan/Garuda,
    // mirroring the summon and cost-type (72/73/74) ordering.
    private const byte Fire = 1;   // Ifrit
    private const byte Earth = 2;  // Titan
    private const byte Wind = 3;   // Garuda

    // Bits 2-3: which demi-summon is up or next (0 = Bahamut).
    private const AetherFlags SummonState = AetherFlags.PhoenixPrimed | AetherFlags.SolarBahamutFirstPrimed;

    public void OnAction(ActionType actionType, uint actionId)
    {
        if (actionType != ActionType.Action) return;
        if (PlayerJob.Current != JobId.Summoner) return;
        using var edit = JobGaugeEdit.Begin();
        var jgm = edit.Gauge;
        if (jgm == null) return;
        var g = &jgm->Summoner;

        switch (actionId)
        {
            // Demi-summon trances → 15s and the three Arcanum. The state bits say which demi-summon is up or
            // next: Solar Bahamut (first), Bahamut, Solar Bahamut (second), Phoenix, and round again.
            case 7427 or 3581 or 25831 or 36992:
                tranceLeft = TranceSeconds;
                g->SummonTimer = (ushort)(TranceSeconds * 1000f);
                g->AetherFlags |= Arcanum;
                (g->ReturnSummon, g->ReturnSummonGlam) = (CarbunclePet, CarbuncleGlam);
                elementalLeft = 0f;
                break;

            // Elemental summons → attunement (type + count) for 30s, for the gem's Arcanum.
            // Ifrit grants 2, Titan/Garuda grant 4. Base + level-90 "II" ids both resolve here.
            case 25805 or 25838: Attune(g, Fire, 2, AetherFlags.IfritReady); break;
            case 25806 or 25839: Attune(g, Earth, 4, AetherFlags.TitanReady); break;
            case 25807 or 25840: Attune(g, Wind, 4, AetherFlags.GarudaReady); break;

            // Attunement spenders (Gemshine/Precious Brilliance and their aspected forms) → -1 count.
            case 25883: case 25884:                     // Gemshine / Precious Brilliance
            case 25808: case 25809: case 25810:         // Ruby / Topaz / Emerald Ruin (sub-72)
            case 25811: case 25812: case 25813:         // Ruby / Topaz / Emerald Ruin II (sub-72)
            case 25817: case 25818: case 25819:         // Ruby / Topaz / Emerald Ruin III (sub-72)
            case 25814: case 25815: case 25816:         // Ruby / Topaz / Emerald Outburst (sub-72)
            case 25823: case 25824: case 25825:         // Ruby / Topaz / Emerald Rite
            case 25827: case 25828: case 25829:         // Ruby / Topaz / Emerald Disaster
            case 25832: case 25833: case 25834:         // Ruby / Topaz / Emerald Catastrophe
                SpendAttunement(g); break;

            // Aetherflow: Energy Drain / Siphon grant 2 stacks (both bits); Fester/Painflare/Necrotize spend 1.
            case 16508: case 16510:                     // Energy Drain / Energy Siphon
                g->AetherFlags = (g->AetherFlags & ~AetherFlags.Aetherflow) | AetherFlags.Aetherflow2; break;
            case 181: case 3578: case 36990:            // Fester / Painflare / Necrotize
                SpendAetherflow(g); break;
        }
    }

    // The client counts both timers down itself; only their ends are kept here.
    public void OnTick(float deltaSeconds)
    {
        if (PlayerJob.Current != JobId.Summoner) return;
        var tranceOver = tranceLeft > 0f && (tranceLeft -= deltaSeconds) <= 0f;
        var attunementOver = attunedLeft > 0f && (attunedLeft -= deltaSeconds) <= 0f;
        var elementalOver = elementalLeft > 0f && (elementalLeft -= deltaSeconds) <= 0f;
        if (!tranceOver && !attunementOver && !elementalOver) return;
        using var edit = JobGaugeEdit.Begin();
        if (edit.Gauge == null) return;
        var g = &edit.Gauge->Summoner;
        // Carbuncle is back.
        if (tranceOver || elementalOver) (g->SummonTimer, g->ReturnSummon, g->ReturnSummonGlam) = (0, 0, 0);
        if (tranceOver)
        {
            g->AetherFlags = (g->AetherFlags & ~SummonState) | (g->AetherFlags & SummonState) switch
            {
                AetherFlags.SolarBahamutFirstPrimed => AetherFlags.None,
                AetherFlags.None => AetherFlags.SolarBahamutSecondPrimed,
                AetherFlags.SolarBahamutSecondPrimed => AetherFlags.PhoenixPrimed,
                _ => AetherFlags.SolarBahamutFirstPrimed,
            };
        }
        if (attunementOver) (g->AttunementTimer, g->AttunementCount, g->AttunementType) = (0, 0, 0);
    }

    // A pull opens with Solar Bahamut. Runs after ResetHandler has emptied the gauge.
    public void OnScenarioStart()
    {
        tranceLeft = attunedLeft = elementalLeft = 0f;
        if (PlayerJob.Current != JobId.Summoner) return;
        using var edit = JobGaugeEdit.Begin();
        if (edit.Gauge == null) return;
        var g = &edit.Gauge->Summoner;
        g->AetherFlags = AetherFlags.SolarBahamutFirstPrimed;
    }

    private const AetherFlags Arcanum = AetherFlags.IfritReady | AetherFlags.TitanReady | AetherFlags.GarudaReady;
    private const float TranceSeconds = 15f, AttunedSeconds = 30f;
    private const ushort ElementalMs = 8000;
    private const byte CarbunclePet = 23, CarbuncleGlam = 3;
    private const float ElementalSeconds = 6.1f;
    private float tranceLeft, attunedLeft, elementalLeft;

    private void Attune(SummonerGauge* g, byte type, byte count, AetherFlags arcanum)
    {
        attunedLeft = AttunedSeconds;
        g->AetherFlags &= ~arcanum;
        g->AttunementType = type;
        g->AttunementCount = count;
        g->AttunementTimer = (ushort)(AttunedSeconds * 1000f);
        g->SummonTimer = ElementalMs;
        (g->ReturnSummon, g->ReturnSummonGlam) = (CarbunclePet, CarbuncleGlam);
        elementalLeft = ElementalSeconds;
    }

    private static void SpendAttunement(SummonerGauge* g)
    {
        int count = g->AttunementCount;
        if (count <= 0) return;
        count--;
        if (count == 0) { g->AttunementType = 0; g->AttunementTimer = 0; }
        g->AttunementCount = (byte)count;
    }

    private static void SpendAetherflow(SummonerGauge* g)
    {
        // The two bits are a count: 2, 1, 0.
        var left = Math.Max(0, (int)(g->AetherFlags & AetherFlags.Aetherflow) - 1);
        g->AetherFlags = (g->AetherFlags & ~AetherFlags.Aetherflow) | (AetherFlags)left;
    }
}
