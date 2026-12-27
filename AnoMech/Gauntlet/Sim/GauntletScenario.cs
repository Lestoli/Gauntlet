using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using AnoMech.Core.EnemyActions;
using AnoMech.Core.Game;
using AnoMech.Core.Game.Ai;
using AnoMech.Core.Game.Party;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.Scenarios;
using AnoMech.Core.SimObjects;
using Gauntlet.Engine;
using Gauntlet.Model;
using Gauntlet.Vfx;

namespace Gauntlet.Sim;

// The one scenario Gauntlet adds to the simulator's list. It loads the chosen arena and plays the
// selected fight: its phases (each a boss with its own health, the next starting when that boss
// dies), its mechanics on the engine, and its bot plan for every seat no person holds.
public sealed class GauntletScenario : IScenario
{
    public string Name => "Custom fight / training boss";
    public IPhase Phase => CustomZone.Phase;
    public bool SupportsSolo => true;
    public bool SupportsMultiplayer => true;
    public IReadOnlyList<IScenarioAi> AiStrats { get; } = [new GauntletAi()];
    public object SettingsOverrides => GauntletCore.Store.Settings;

    private SimWorld world = null!;
    private SimEnemy? boss;
    private MechanicRunner? runner;
    private BotDirector? bots;
    private FightDef? fight;
    private List<PhaseDef> phases = [];
    private int phase;
    private float phaseSeconds;
    private float sinceAuto;
    private float nextPhaseIn = -1f;
    private bool over;
    private int aggroSeat = -1;
    private Scripts.IFightScript? script;
    // Set by a fight script while it moves the boss itself: no turning to the tank, no swings.
    private float bossHeld;

    public MechanicRunner? Runner => runner;
    public string PhaseName => phase < phases.Count ? phases[phase].Name : "";

    public void DrawSettings() => GauntletCore.Window.DrawRunSettings();

    public void Run(SimWorld worldParam, int? selectedAi)
    {
        world = worldParam;
        boss = null;
        runner = null;
        bots = null;
        over = false;
        standingOn.Clear();
        aggroSeat = -1;
        aimedAt = null;
        following = false;
        nextPhaseIn = -1f;
        var settings = GauntletCore.Store.Settings;
        fight = GauntletCore.Store.Selected;

        // A fight without phases of its own gets one from the run settings' boss, if that is on.
        phases = fight?.Phases.Count > 0 ? fight.Phases
            : settings.Boss ? [new PhaseDef { Name = "", BossBaseId = settings.BossBaseId, BossNameId = settings.BossNameId, HpMillions = settings.BossHpMillions }]
            : [];
        GauntletCore.Training.Killed -= OnBossKilled;
        GauntletCore.Training.Killed += OnBossKilled;

        if (fight != null)
        {
            var host = new SimHost(world, fight.Center.ToVector3(), () => boss, () => aggroSeat >= 0 ? Slots[aggroSeat] : null);
            host.clock = () => runSeconds;
            simHost = host;
            runner = new MechanicRunner(fight, host)
            {
                OmenPath = VfxService.OmenPath,
                ActionOmen = action =>
                {
                    try
                    {
                        var row = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>().GetRowOrDefault(action);
                        return row is { } known && known.Omen.RowId != 0 ? VfxService.OmenPath(known.Omen.RowId) : null;
                    }
                    catch (Exception) { return null; }
                },
            };
            if (selectedAi.HasValue) bots = new BotDirector(world, fight, runner, () => boss, () => aggroSeat >= 0 ? Slots[aggroSeat] : null, seat => ProvokeBy(seat), host.TravellingChasers);
            PartyHealth.DamageByStatus = fight.DamageTakenByStatus;
            script = Scripts.FightScripts.Create(fight.Script, new Scripts.ScriptContext
            {
                World = world, Host = host, Runner = runner, Bots = bots, Boss = () => boss, Fight = fight,
                Aggro = () => aggroSeat >= 0 ? Slots[aggroSeat] : null, HoldBoss = seconds => bossHeld = seconds,
                AdoptBoss = (enemy, hpMillions, final) =>
                {
                    boss = enemy;
                    adoptedFinal = final;
                    adopted = true;
                    following = false;
                    // A boss that holds its spot holds it through provokes too (a provoke keeps whatever
                    // following the last target set asked for, and a new enemy starts out following).
                    if (phase < phases.Count && !phases[phase].BossFollowsTank) enemy.SetTarget(enemy.Target, follow: false);
                    var hp = hpMillions * 1_000_000f * Math.Clamp(GauntletCore.Store.HpScalePercent, 1f, 1000f) / 100f;
                    GauntletCore.Training.Arm((uint)Math.Clamp(hp, 1_000f, 4_000_000_000f), asHost: true, enemy.BNpcBaseId);
                },
                AddBoss = (enemy, hpMillions, gate) =>
                {
                    var hp = hpMillions * 1_000_000f * Math.Clamp(GauntletCore.Store.HpScalePercent, 1f, 1000f) / 100f;
                    GauntletCore.Training.AddBoss(enemy.BNpcBaseId, (uint)Math.Clamp(hp, 1_000f, 4_000_000_000f), gate);
                },
                End = cleared => Finish(cleared),
                Provoke = (slot, trade) => { var seat = Array.IndexOf(Slots, slot); if (seat >= 0) ProvokeBy(seat, trade); },
            });
        }
        else script = null;
        adopted = adoptedFinal = false;
        bossHeld = 0f;
        socialIn = 1.5f;
        StartPhase(0);
        GauntletCore.Stats.HostRun(fight?.Name ?? "", 1);
    }

    private void StartPhase(int index)
    {
        phase = index;
        phaseSeconds = 0f;
        madeTargetable = false;
        sinceAuto = 0f;
        if (index == 0)
        {
            runner?.Markers.Clear();
            BotRotation.Reset();
            BotRotation.Runner = runner;
            BotRotation.AggroSeat = () => aggroSeat;
            PartyHealth.Reset();
            Threat.Begin(world);
            tankHold = -1;
        }
        if (index < phases.Count && phases[index].SameBoss && index > 0 && boss is { IsActive: true })
        {
            if (phases[index].Name.Length > 0) world.Announce(phases[index].Name);
        }
        else if (index < phases.Count)
        {
            var def = phases[index];
            boss = world.SpawnEnemy(new EnemySpawnConfig(
                BNpcBaseId: def.BossBaseId,
                NameId: NameIdOf(def),
                LayoutId: def.BossLayoutId,
                Level: 100,
                Appearance: def.BossMainHand != 0 || def.BossEquipment.Length > 0 ? new NpcAppearance(MainHand: def.BossMainHand, Equipment: def.BossEquipment) : null,
                Targetable: def.TargetableAfter <= 0f,
                EnemyList: EnemyListMode.Always,
                Placement: new Placement(new Vector3(def.BossX, 0f, def.BossZ), Shapes.GroundRotation(def.BossFacing))));
            if (boss == null) world.Announce($"Boss {def.BossBaseId} could not be spawned; check its base id.");
            var hp = def.HpMillions * 1_000_000f * Math.Clamp(GauntletCore.Store.HpScalePercent, 1f, 1000f) / 100f;
            GauntletCore.Training.Arm((uint)Math.Clamp(hp, 1_000f, 4_000_000_000f), asHost: true, def.BossBaseId);
            if (def.Name.Length > 0 && phases.Count > 1) world.Announce(def.Name);
        }
        else GauntletCore.Training.Disarm();
        if (index < phases.Count && phases[index].DropObjectId != 0 && boss is { IsActive: true } dropper && fight != null)
        {
            var dropAt = !phases[index].SameBoss && fallenAt is { } fell ? fell : dropper.Position;
            world.SpawnEventObject(new EventObjectSpawnConfig { EObjId = phases[index].DropObjectId, Placement = new Placement(dropAt, 0f) });
            if (phases[index].DropMarker.Length > 0 && runner != null)
            {
                if (!runner.Markers.TryGetValue(phases[index].DropMarker, out var marks)) runner.Markers[phases[index].DropMarker] = marks = [];
                marks.Add(dropAt + fight.Center.ToVector3());
            }
        }
        runner?.Start(index);
    }

    // A phase can give the boss's name instead of its name id; the game's own sheet has the number.
    private static uint NameIdOf(PhaseDef def)
    {
        if (def.BossName.Length == 0) return def.BossNameId;
        try
        {
            var found = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.BNpcName>()
                .Where(r => r.Singular.ExtractText().Equals(def.BossName, StringComparison.OrdinalIgnoreCase)).Select(r => r.RowId).ToList();
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] boss name '{def.BossName}': " + (found.Count == 0 ? "not found" : string.Join(", ", found)));
            if (found.Count > 0) return found[0];
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] boss name lookup failed: {e.Message}"); }
        return def.BossNameId;
    }

    private void OnBossKilled()
    {
        if (over || phase >= phases.Count || GauntletCore.Training.IsAdd(GauntletCore.Training.BossBaseId)) return;
        // One of a script's own bosses, with more of the fight to come: it stays down until the script moves on.
        if (adopted && !adoptedFinal)
        {
            world.Announce($"{boss?.DisplayName ?? "Boss"} is out of health; the fight goes on as recorded.");
            return;
        }
        var training = GauntletCore.Training;
        var seconds = MathF.Max(1f, training.Elapsed);
        world.Announce($"{(phases[phase].Name.Length > 0 ? phases[phase].Name : "Boss")} down in {(int)seconds / 60}:{(int)seconds % 60:00} - party {training.MaxHp / seconds:N0} dps.");
        // Where it fell is where the next phase's drop (a last neurolink) goes.
        if (boss is { IsActive: true }) fallenAt = boss.Position;
        boss?.Defeat(2f);
        runner?.Stop();
        if (phase + 1 < phases.Count) nextPhaseIn = 3f;
        else Finish(cleared: true);
    }

    private void Finish(bool cleared)
    {
        if (over) return;
        over = true;
        runner?.Stop();
        GauntletCore.Stats.HostRun(fight?.Name ?? "", cleared ? 2 : 0);
        if (cleared) world.Announce("Cleared.");
    }

    public void Tick(float delta, float elapsed)
    {
        if (over) return;
        if (!world.Party.IsAlive)
        {
            Finish(cleared: false);
            return;
        }
        if (nextPhaseIn > 0f)
        {
            if ((nextPhaseIn -= delta) <= 0f) StartPhase(phase + 1);
            return;
        }
        phaseSeconds += delta;
        try { PartySort.Tick(world); } catch (Exception) { }
        try { PartySort.KeepSocial(world, delta); } catch (Exception) { }
        // A moment into the run, once the party is all there.
        if (socialIn > 0f && (socialIn -= delta) <= 0f)
            try { PartySort.ApplySocial(world); } catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] social party list failed: {e.Message}"); }
        PartyHealth.Regenerate(world, delta);
        PartyHealth.BotCare(world, delta);
        WaymarkSync.HostTick(delta);
        TickMarkerStatuses();
        runner?.Tick(delta);
        try { script?.Tick(delta); }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] fight script threw: {e}"); }
        bots?.Tick(delta);

        if (phase < phases.Count)
        {
            var def = phases[phase];
            TickBoss(def, delta);
            var training = GauntletCore.Training;
            if (def.EndsAtHpPercent > 0f && phase + 1 < phases.Count && training.MaxHp > 0
                && training.Hp * 100.0 / training.MaxHp <= def.EndsAtHpPercent)
            {
                runner?.Stop();
                StartPhase(phase + 1);
                return;
            }
            if (def.EnrageBossSeconds > 0f && GauntletCore.Training.Elapsed >= def.EnrageBossSeconds && !GauntletCore.Training.Defeated)
            {
                world.Announce($"Enrage: {def.Name} was not killed in {def.EnrageBossSeconds:0}s.");
                world.Party.WipeAllPlayers(SimCharacterDeathExtensions.Environment, "Enrage");
                return;
            }
            if (def.EnrageSeconds > 0f && phaseSeconds >= def.EnrageSeconds && !GauntletCore.Training.Defeated)
            {
                world.Announce($"Enrage: {def.Name} was not killed in {def.EnrageSeconds:0}s.");
                world.Party.WipeAllPlayers(SimCharacterDeathExtensions.Environment, "Enrage");
                return;
            }
        }
        else if (runner is { Finished: true })
        {
            // No boss to kill: surviving the timeline is the clear.
            if (GauntletCore.Store.LoopMechanics) runner.Start(0);
            else Finish(cleared: true);
        }
        if (phase < phases.Count && runner is { Finished: true } && GauntletCore.Store.LoopMechanics && !HealTest.Selected && !JobTest.Selected && !GauntletCore.Training.Defeated)
            runner.Start(phase);
    }

    private readonly Dictionary<(string Marker, int Seat), bool> standingOn = new();

    // Standing in a dropped object (a neurolink) gives its status; stepping out takes it away.
    private void TickMarkerStatuses()
    {
        if (runner == null || fight == null) return;
        foreach (var def in phases.Take(phase + 1))
        {
            if (def.DropStatusId == 0 || def.DropMarker.Length == 0 || !runner.Markers.TryGetValue(def.DropMarker, out var spots)) continue;
            for (var seat = 0; seat < 8; seat++)
            {
                if (world.Party.Get(seat) is not { } member) continue;
                var at = member.Position + fight.Center.ToVector3();
                var inside = member.IsAlive() && spots.Any(s => Vector3.DistanceSquared(s, at) <= 9f);
                var was = standingOn.GetValueOrDefault((def.DropMarker, seat));
                if (inside == was) continue;
                standingOn[(def.DropMarker, seat)] = inside;
                if (inside) member.AddStatus((ushort)def.DropStatusId);
                else member.RemoveStatus((ushort)def.DropStatusId);
            }
        }
    }

    private static readonly string[] Slots = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];
    private SimCharacter? aimedAt;
    private bool adopted, adoptedFinal;
    private Vector3? fallenAt;
    private Vector3? bossHeading;
    private float socialIn;
    private SimHost? simHost;
    private float runSeconds;
    private float facedAt;
    private bool madeTargetable;
    private readonly float[] upFor = new float[2];
    private bool following;

    // A bot tank's Provoke: the boss turns to it at once, and the two tanks trade places.
    private int tankHold = -1;       // the tank whose boss it is to hold
    private float sinceSwap, sinceNew;
    private SimEnemy? threatOf;

    private void ProvokeBy(int seat, bool trade = true)
    {
        if (seat == aggroSeat || world.Party.Get(seat) is not SimPartyNpc taker || !taker.IsAlive() || boss is not { IsActive: true }) return;
        taker.Face(boss.Position);
        taker.PlayAction(7533);
        if (aggroSeat >= 0 && trade) bots?.TakeOver(aggroSeat, seat);
        Taken(aggroSeat, seat);
        aggroSeat = seat;
    }

    // Provoked: the new one is over the top of the list, and a bot that had it gives some of its own away and drops its stance.
    private void Taken(int from, int to)
    {
        Threat.ToTop(to);
        if (to < 2) tankHold = to;
        if (from is 0 or 1 && from != to && world.Party.Get(from) is SimPartyNpc) Threat.Hand(from, to);
        sinceSwap = 0f;
    }

    // The boss faces its tank and swings at it, and every living bot chips at the boss.
    private void TickBoss(PhaseDef def, float delta)
    {
        if (boss is not { IsActive: true })
        {
            // Between two bosses there is nobody to hit, but there is a party to heal.
            if (boss != null && script != null) BotRotation.Tick(world, boss, phaseSeconds);
            return;
        }
        if (def.TargetableAfter > 0f && !madeTargetable)
        {
            // Not there to be hit yet: no target, no swings, nothing from the party.
            if (phaseSeconds < def.TargetableAfter) return;
            madeTargetable = true;
            boss.SetTargetable(true);
        }
        // Aggro as in the game: the boss stays on whoever it is hitting until they die, then turns
        // to the other tank, then to anyone left. Someone raised comes back with none.
        if (!ReferenceEquals(threatOf, boss)) { if (threatOf != null) Threat.NewBoss(); threatOf = boss; sinceNew = 0f; }
        if (boss.Targetable) sinceNew += delta;       // (healers are ahead of everyone until there is something to hit)
        sinceSwap += delta;
        for (var i = 0; i < 8; i++)
            if (!world.Party.Get(i).IsAlive()) Threat.Fell(i);
        // Everybody's own total of damage and healing (ten times as much under a tank's stance): whoever goes over the one
        // who has it takes it. A moment at the start for the tank to get a hit in; with two bosses each tank keeps their own.
        if (aggroSeat >= 0 && world.Party.Get(aggroSeat).IsAlive() && boss.Targetable && sinceNew > (Threat.Of(aggroSeat) > 0 ? 4f : 8f) && sinceSwap > 1f && Threat.Top() is >= 0 and var most && most != aggroSeat
            // (A bot tank in its stance keeps the bots off by itself, and has the first twenty seconds of a boss to get ahead of a player.)
            && !(aggroSeat < 2 && Threat.InStance(aggroSeat) && world.Party.Get(aggroSeat) is SimPartyNpc && (world.Party.Get(most) is SimPartyNpc || sinceNew < 20f))
            && Threat.Of(most) > Threat.Of(aggroSeat) && !(most < 2 && aggroSeat < 2 && GauntletCore.Training.Everyone.Count(b => b.Hp > 0) > 1))
        {
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] the boss turns to {Slots[most]} ({Threat.Of(most):0}) from {Slots[aggroSeat]} ({Threat.Of(aggroSeat):0}).");
            if (most < 2 && aggroSeat < 2) bots?.TakeOver(aggroSeat, most);
            if (most < 2) tankHold = most;
            aggroSeat = most;
            sinceSwap = 0f;
        }
        if (aggroSeat < 0 || !world.Party.Get(aggroSeat).IsAlive())
        {
            var first = Array.FindIndex(Slots, s => s.Equals(def.TankSeat, StringComparison.OrdinalIgnoreCase));
            int[] order = aggroSeat < 0 && first >= 0 ? [first, 0, 1, 4, 5, 6, 7, 2, 3] : [0, 1, 4, 5, 6, 7, 2, 3];
            var next = aggroSeat >= 0 && Threat.Top() is >= 0 and var angriest ? angriest : order.FirstOrDefault(i => world.Party.Get(i).IsAlive(), -1);
            if (next is 0 or 1) tankHold = next;
            if (next >= 0 && aggroSeat >= 0) bots?.TakeOver(aggroSeat, next);
            aggroSeat = next;
        }
        // A bot tank back on its feet with the boss on someone who isn't a tank provokes it back, once it
        // has got up.
        for (var seat = 0; seat < 2; seat++)
        {
            var member = world.Party.Get(seat);
            if (member is not SimPartyNpc tankBot || !tankBot.IsAlive()) { upFor[seat] = 0f; continue; }
            upFor[seat] += delta;
            if (aggroSeat >= 2 && upFor[seat] >= 1.5f)
            {
                ProvokeBy(seat);
                break;
            }
        }
                // A player's Provoke turns the boss by itself (it is provokable); follow where it went.
        if (boss.Target != null && boss.Target != aimedAt && boss.Target.IsAlive())
            for (var i = 0; i < 8; i++)
                if (world.Party.Get(i) == boss.Target && i != aggroSeat)
                {
                    if (aggroSeat >= 0) bots?.TakeOver(aggroSeat, i);
                    Taken(aggroSeat, i);
                    aggroSeat = i;
                }
        if (tankHold < 0 && aggroSeat is 0 or 1) tankHold = aggroSeat;
        for (var seat = 0; seat < 2; seat++) Threat.Hold(seat, seat == tankHold);
        var tank = aggroSeat >= 0 ? world.Party.Get(aggroSeat) : null;
        if (tank != null && (boss.Target != tank || following != def.BossFollowsTank))
        {
            boss.SetProvokable(true);
            boss.SetTarget(tank, follow: false);
            following = def.BossFollowsTank;
        }
        // Walks after its tank only once they are well out of reach and stops a little short, and
        // never mid-cast: chasing every step made it twitch between walking and attacking.
        if (def.BossFollowsTank && GauntletCore.Store.BossFollowsTank && tank != null && !boss.IsCasting)
        {
            var gap = Vector3.Distance(boss.Position, tank.Position);
            if (gap > 6.5f && (bossHeading is not { } heading || Vector3.DistanceSquared(heading, tank.Position) > 1f))
            {
                bossHeading = tank.Position;
                boss.MoveTo(tank.Position + Vector3.Normalize(boss.Position - tank.Position) * 4.5f, 6f);
            }
            else if (gap <= 6.5f) bossHeading = null;
        }
        aimedAt = boss.Target;
        if (bossHeld > 0f)
        {
            bossHeld -= delta;
            runSeconds += delta;
            sinceAuto = 0f;
            BotRotation.Tick(world, boss, phaseSeconds);
            return;
        }
        // Back round to its tank a moment after turning away to aim at the ground, and otherwise
        // only now and then: turning it every frame fights with whatever it is animating.
        runSeconds += delta;
        // Tanks swap by standing where the boss already faces, so it turns only when its tank has
        // been well off to one side for a while, not for a provoke or a few steps. The while starts over
        // with each cast: its attack lands a moment after the bar is done, and with everyone behind it
        // (Damning Edict) turning at the end of the bar looked like the attack going into the party.
        if (boss.IsCasting) facedAt = runSeconds;
        if (GauntletCore.Store.BossFollowsTank && !def.BossKeepsFacing && tank != null && !boss.IsCasting && simHost != null && runSeconds - simHost.TurnedAwayAt > 1.1f
            && Vector3.DistanceSquared(boss.Position, tank.Position) > 1f)
        {
            var want = script?.RestFacing ?? MathF.Atan2(tank.Position.X - boss.Position.X, tank.Position.Z - boss.Position.Z);
            var off = MathF.Abs(MathF.IEEERemainder(want - boss.Rotation, 2 * MathF.PI));
            if (off <= 50f * MathF.PI / 180f) facedAt = runSeconds;
            else if (runSeconds - facedAt > 2.5f)
            {
                facedAt = runSeconds;
                boss.Face(boss.Position + new Vector3(MathF.Sin(want), 0f, MathF.Cos(want)) * 5f);
            }
        }
        sinceAuto += delta;
        // Coming out of a cast the boss takes a moment before it swings again: the gap a tank swap happens in.
        if (boss.IsCasting) sinceAuto = MathF.Min(sinceAuto, MathF.Max(1f, def.AutoAttackInterval) - 1.5f);
        // Nor does it swing on top of another attack of its own: cutting one animation short with the next is what made it jerk.
        if (simHost != null && runSeconds - simHost.BossActedAt < 1.8f) sinceAuto = MathF.Min(sinceAuto, MathF.Max(1f, def.AutoAttackInterval) - 0.9f);
        if (GauntletCore.Store.BossAutoAttacks && !HealTest.Dummies && def.AutoAttackId != 0 && tank != null && sinceAuto >= MathF.Max(1f, def.AutoAttackInterval) && !boss.IsCasting
            && Natives.Data.Action(def.AutoAttackId) != null)
        {
            sinceAuto = 0f;
            if (def.AutoAttackDamagePercent > 0f)
            {
                var amount = PartyHealth.Amount(tank, JobStats.Base(def.AutoAttackDamagePercent, true), magic: false);
                var left = PartyHealth.Lose(tank, amount);
                var sequence = boss.Casting.NativeActionEffect(def.AutoAttackId, 0.3f, (ushort)def.AutoAttackId, 0, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0,
                    rotation: boss.Rotation, animationTargetId: tank.GameObjectId, targets: [new ActionEffectTarget(tank.GameObjectId, [ActionEffectEntry.Damage(amount, 1, 0)])]);
                if (sequence != 0) tank.Proxy?.ReceiveEffectResult(sequence, 0, left);
                if (left == 0) tank.Die(def.AutoAttackId, "auto-attacks");
            }
            else boss.Cast(new EnemyAction(def.AutoAttackId) { Cast = new CastSpec { CastSecondsOverride = 0f, AnimationLock = 0.3f } }, tank);
        }
        BotRotation.Tick(world, boss, phaseSeconds);

    }
}
