using System;
using System.Linq;
using AnoMech.Core.Native.Implementations;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game;

namespace AnoMech.Core.UserActions.Jobs;

// What a job's traits and gauge timers do beyond one action's own effects, for the jobs without a
// state handler: written as the server's gauge packets in FFLogs show it (tools/verify/ref/gauges.json). Runs right
// after JobActionHandler; what the press found is in JobActions.Had / Was. The client counts the
// gauge timers down itself, so each is set once and only its end is kept here.
internal sealed unsafe class JobTraitHandler : IUserActionHandler
{
    private const uint AutomatonQueen = 16501, Hypercharge = 17209, BlazingShot = 36978, HeatBlast = 7410, AutoCrossbow = 16497;
    private const uint GaussRound = 2874, Ricochet = 2890, Infuriate = 52, Shadowstride = 36926, Unmend = 3624, InnerChaos = 16465, ChaoticCyclone = 16463;
    private const uint LivingShadow = 16472, Geirskogul = 3555, Enshroud = 24394, Communio = 24398, ArcaneCircle = 24405;
    private const uint PhantomKamaitachi = 25774;
    private const uint Dissipation = 3587, SummonSeraph = 16545, Aetherpact = 7437, DissolveUnion = 7869, Improvisation = 16014;
    private const ushort BloodWeapon = 742, BurgeoningFury = 3833, Wrathful = 3901, Overheated = 2688, Enshrouded = 2593, Bunshin = 1954;
    private const ushort ImmortalSacrifice = 2592, Improvising = 1827, RisingRhythm = 2696, Inspiration = 3689, Hyperphantasia = 3688, RainbowBright = 3679;
    private const byte OverheatRunning = 1, QueenRunning = 2, LotdUp = 2, FairyAway = 6;
    private const float QueenSeconds = 12.4f, QueenAwaySeconds = 20.9f, LotdSeconds = 20f, ShadowSeconds = 22.7f, SeraphSeconds = 22f, DissipationSeconds = 30f, UnionTick = 3f;

    private static readonly AnyGcdPredicate Gcd = new();
    private static readonly AnyWeaponskillPredicate Weaponskill = new();

    private float queenLeft, lotdLeft, fairyBackIn, unionIn, sacrificeIn, rhythmIn;
    private bool union;

    public void OnScenarioStart()
    {
        queenLeft = lotdLeft = fairyBackIn = unionIn = sacrificeIn = rhythmIn = 0f;
        union = false;
    }

    public void OnAction(ActionType actionType, uint actionId)
    {
        if (actionType != ActionType.Action || Plugin.Game?.Player is not { } player) return;
        switch (PlayerJob.Current)
        {
            case JobId.Warrior: Warrior(player, actionId); break;
            case JobId.DarkKnight: DarkKnight(actionId); break;
            case JobId.Dragoon when actionId == Geirskogul:
                lotdLeft = LotdSeconds;
                Edit(jgm => { jgm->Dragoon.LotdTimer = (short)(LotdSeconds * 1000f); jgm->Dragoon.LotdState = LotdUp; });
                break;
            // Bunshin: the shadow's attack with each weaponskill brings 5 Ninki.
            case JobId.Ninja when JobActions.Had(Bunshin) && actionId != PhantomKamaitachi && Weaponskill.Matches(actionId):
                Edit(jgm => jgm->Ninja.Ninki = (byte)Math.Min(100, jgm->Ninja.Ninki + 5));
                break;
            case JobId.Reaper: Reaper(player, actionId); break;
            case JobId.Machinist: Machinist(actionId); break;
            case JobId.Scholar: Scholar(actionId); break;
            case JobId.Dancer:
                if (actionId == Improvisation) rhythmIn = 3f;
                else if (JobActions.Had(Improvising)) EndImprovisation(player);
                break;
            // The last stack of Hyperphantasia spent: Inspiration ends and Rainbow Drip is ready at once.
            case JobId.Pictomancer when JobActions.Had(Hyperphantasia) && !player.HasStatus(Hyperphantasia):
                player.RemoveStatus(Inspiration);
                player.AddStatus(RainbowBright, 30f);
                break;
        }
    }

    public void OnTick(float deltaSeconds)
    {
        if (Plugin.Game?.Player is not { } player) return;
        switch (PlayerJob.Current)
        {
            case JobId.Dragoon when Ended(ref lotdLeft, deltaSeconds):
                Edit(jgm => { jgm->Dragoon.LotdTimer = 0; jgm->Dragoon.LotdState = 0; });
                break;
            // Bloodfest over: cartridges past three are gone.
            case JobId.Gunbreaker when !player.HasStatus(JobActions.BloodfestStatus):
                Edit(jgm => jgm->Gunbreaker.Ammo = Math.Min(jgm->Gunbreaker.Ammo, (byte)3));
                break;
            case JobId.Machinist:
                if (Ended(ref queenLeft, deltaSeconds))
                    Edit(jgm => { jgm->Machinist.SummonTimeRemaining = 0; jgm->Machinist.TimerActive &= unchecked((byte)~QueenRunning); });
                if (!player.HasStatus(Overheated))
                    Edit(jgm =>
                    {
                        if ((jgm->Machinist.TimerActive & OverheatRunning) == 0) return;
                        jgm->Machinist.OverheatTimeRemaining = 0;
                        jgm->Machinist.TimerActive &= unchecked((byte)~OverheatRunning);
                    });
                break;
            case JobId.Reaper:
                if (!player.HasStatus(Enshrouded)) EndEnshroud();
                // Everyone under Circle of Sacrifice has acted within a couple of seconds: a stack each.
                if (Ended(ref sacrificeIn, deltaSeconds) && Plugin.Game?.World.Party is { } party)
                {
                    var up = Enumerable.Range(0, 8).Count(i => party.Get(i) is { } member && member.IsAlive());
                    if (up > 0) player.AddStatus(ImmortalSacrifice, 30f, (ushort)up);
                }
                break;
            case JobId.Scholar:
                if (Ended(ref fairyBackIn, deltaSeconds)) Edit(jgm => { jgm->Scholar.DismissedFairy = 0; jgm->Scholar.SeraphTimer = 0; Mark(jgm, 0); });
                if (union && (unionIn -= deltaSeconds) <= 0f)
                {
                    unionIn += UnionTick;
                    Edit(jgm =>
                    {
                        if (jgm->Scholar.FairyGauge < 10) union = false;
                        else jgm->Scholar.FairyGauge -= 10;
                    });
                }
                break;
            case JobId.Dancer when rhythmIn > 0f && player.HasStatus(Improvising):
                if ((rhythmIn -= deltaSeconds) > 0f) break;
                rhythmIn = 3f;
                if (player.FindStatus(RisingRhythm) is { Stacks: < 4 } rhythm) player.AddStatus(RisingRhythm, rhythm.RemainingTime);
                break;
        }
    }

    // The Blackest Night used up: the next Edge or Flood of Shadow is free.
    public static void BarrierBroke(SimCharacter? by, string action)
    {
        if (by is null || !ReferenceEquals(by, Plugin.Game?.Player)) return;
        if (PlayerJob.Current == JobId.DarkKnight && action.Equals("The Blackest Night", StringComparison.OrdinalIgnoreCase))
            Edit(jgm => jgm->DarkKnight.DarkArtsState = 1);
        // Eukrasian Diagnosis: a barrier used up is an Addersting.
        if (PlayerJob.Current == JobId.Sage && action.Equals("Eukrasian Diagnosis", StringComparison.OrdinalIgnoreCase))
            Edit(jgm => jgm->Sage.Addersting = (byte)Math.Min(3, jgm->Sage.Addersting + 1));
    }

    // Third Eye / Tengentsu took a hit: 10 Kenki.
    public static void Foresaw(SimCharacter on)
    {
        if (ReferenceEquals(on, Plugin.Game?.Player) && PlayerJob.Current == JobId.Samurai)
            Edit(jgm => jgm->Samurai.Kenki = (byte)Math.Min(100, jgm->Samurai.Kenki + 10));
    }

    // The third Fell Cleave under Inner Release turns the fury to Wrathful, which readies Primal Wrath.
    private static void Warrior(SimPlayer player, uint actionId)
    {
        if (actionId is InnerChaos or ChaoticCyclone) RecastTimes.Cut(Infuriate, 5f);
        if (player.FindStatus(BurgeoningFury) is not { Stacks: >= 3 }) return;
        player.RemoveStatus(BurgeoningFury);
        player.AddStatus(Wrathful, 30f);
    }

    private static void DarkKnight(uint actionId)
    {
        if (actionId == Unmend) RecastTimes.Cut(Shadowstride, 5f);
        // Blood Weapon: 10 Blood for each weaponskill or spell.
        var blood = JobActions.Had(BloodWeapon) && Gcd.Matches(actionId);
        var edge = actionId is 16470 or 16469 or 16467 or 16466;
        if (!blood && !edge && actionId != LivingShadow) return;
        Edit(jgm =>
        {
            var g = &jgm->DarkKnight;
            if (blood) g->Blood = (byte)Math.Min(100, g->Blood + 10);
            if (edge)
            {
                g->DarksideTimer = (ushort)Math.Min(60000, g->DarksideTimer + 30000);
                g->DarkArtsState = 0;
            }
            if (actionId == LivingShadow) g->ShadowTimer = (ushort)(ShadowSeconds * 1000f);
        });
    }

    private void Reaper(SimPlayer player, uint actionId)
    {
        switch (actionId)
        {
            case ArcaneCircle: sacrificeIn = 2f; break;
            case Enshroud: Edit(jgm => { jgm->Reaper.EnshroudedTimeRemaining = 30000; jgm->Reaper.VoidShroud = 0; }); break;
            case Communio:
                player.RemoveStatus(Enshrouded);
                EndEnshroud();
                break;
            // The avatar leaves with the last of the Lemure Shroud.
            case 24395 or 24396 or 24397:
                var left = 0;
                Edit(jgm => left = jgm->Reaper.LemureShroud);
                if (left == 0) { player.RemoveStatus(Enshrouded); EndEnshroud(); }
                break;
        }
    }

    private static void EndEnshroud() => Edit(jgm =>
    {
        jgm->Reaper.EnshroudedTimeRemaining = 0;
        jgm->Reaper.LemureShroud = jgm->Reaper.VoidShroud = 0;
    });

    private void Machinist(uint actionId)
    {
        switch (actionId)
        {
            case Hypercharge:
                Edit(jgm => { jgm->Machinist.OverheatTimeRemaining = 10000; jgm->Machinist.TimerActive |= OverheatRunning; });
                break;
            case AutomatonQueen:
                queenLeft = QueenAwaySeconds;
                Edit(jgm =>
                {
                    jgm->Machinist.SummonTimeRemaining = (short)(QueenSeconds * 1000f);
                    jgm->Machinist.LastSummonBatteryPower = (byte)JobActions.Was.Battery;
                    jgm->Machinist.TimerActive |= QueenRunning;
                });
                break;
            case BlazingShot or HeatBlast:
                RecastTimes.Cut(GaussRound, 15f);
                RecastTimes.Cut(Ricochet, 15f);
                break;
        }
    }

    // The Aetherflow actions that feed the Faerie Gauge: Energy Drain, Lustrate, Sacred Soil, Indomitability, Excogitation.
    private void Scholar(uint actionId)
    {
        switch (actionId)
        {
            case 167 or 189 or 188 or 3583 or 7434:
                Edit(jgm =>
                {
                    // Not while Dissipation has the fairy away; Seraph counts as one.
                    if (jgm->Scholar.DismissedFairy != 0 && jgm->Scholar.SeraphTimer == 0) return;
                    jgm->Scholar.FairyGauge = (byte)Math.Min(100, jgm->Scholar.FairyGauge + 10);
                });
                break;
            case Dissipation:
                union = false;
                fairyBackIn = DissipationSeconds;
                Edit(jgm => { jgm->Scholar.DismissedFairy = FairyAway; jgm->Scholar.SeraphTimer = 0; Mark(jgm, 8); });
                break;
            case SummonSeraph:
                union = false;
                fairyBackIn = SeraphSeconds;
                Edit(jgm => { jgm->Scholar.DismissedFairy = FairyAway; jgm->Scholar.SeraphTimer = (short)(SeraphSeconds * 1000f); });
                break;
            case Aetherpact: (union, unionIn) = (!union, UnionTick - 0.75f); break;
            case DissolveUnion or 16537 or 16538 or 16543: union = false; break;   // any other order to the fairy
        }
    }

    // What the packet carries next to the dismissed fairy while Dissipation runs.
    private static void Mark(JobGaugeManager* jgm, byte value) => *((byte*)&jgm->Scholar + 0x0D) = value;

    private void EndImprovisation(SimPlayer player)
    {
        rhythmIn = 0f;
        player.RemoveStatus(Improvising);
        player.RemoveStatus(RisingRhythm);
    }

    private static bool Ended(ref float left, float deltaSeconds)
    {
        if (left <= 0f) return false;
        left -= deltaSeconds;
        return left <= 0f;
    }

    private unsafe delegate void Write(JobGaugeManager* jgm);

    private static void Edit(Write write)
    {
        using var edit = JobGaugeEdit.Begin();
        if (edit.Gauge != null) write(edit.Gauge);
    }
}
