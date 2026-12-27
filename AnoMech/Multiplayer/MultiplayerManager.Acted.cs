using System;
using System.Linq;
using AnoMech.Core;
using AnoMech.Core.Game;
using AnoMech.Core.Game.Party;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using AnoMech.Core.UserActions;
using FFXIVClientStructs.FFXIV.Client.Game;
using FFXIVClientStructs.FFXIV.Client.Game.Object;

namespace AnoMech.Multiplayer;

public sealed partial class MultiplayerManager
{
    // ---- A player's own actions ---------------------------------------------

    // Retail's lock for most actions. The seat's character moves by its player's poses, which
    // that player's own lock already holds back.
    private const float ActionAnimationLock = 0.6f;
    private const uint NoTargetId = 0xE0000000;

    // Every client's player shows its own actions itself (UserActions); the rest of the party sees
    // them on that player's seat, as the host shows them there.
    private void OnActed(PlayerAction action)
    {
        if (!running || action.ActionType != ActionType.Action || MyClaimedRole is not { } seat) return;
        // A sage puts Kardia on before the pull, when the host isn't listening yet: it goes once it is.
        if (!IsHost && !peerRunStarted && action.Step == PlayerActionStep.Resolved && action.ActionId == Gauntlet.Sim.PlayerKit.KardiaAction && replay is { } early
            && early.HostActorOfObject(action.TargetId) is var on && on != PacketActor.None)
            earlyKardia = on;
        if (IsHost)
        {
            if (!hostScenarioStarted) return;
            // As below: held until its damage is rolled, or the others would see it do none.
            if (action.Step == PlayerActionStep.Resolved) { heldActions.Add(action); return; }
            SendHeldActions();
            ShowAction(seat, action.Step, action.ActionId, ObjectIdOf(action.TargetId), action.CastSeconds);
        }
        else if (peerRunStarted && replay is { } r)
        {
            // A finished action waits a frame: its damage is rolled just after this, and goes with it.
            if (action.Step == PlayerActionStep.Resolved) heldActions.Add(action);
            else _ = Send(new ActedMessage(MyPeerId, action.Step, action.ActionType, action.ActionId, r.HostActorOfObject(action.TargetId), action.CastSeconds));
        }
    }

    private readonly System.Collections.Generic.List<PlayerAction> heldActions = new();

    private uint? earlyKardia;

    private void SendHeldActions()
    {
        if (!IsHost && running && peerRunStarted && earlyKardia is { } on)
        {
            earlyKardia = null;
            _ = Send(new ActedMessage(MyPeerId, PlayerActionStep.Resolved, ActionType.Action, Gauntlet.Sim.PlayerKit.KardiaAction, on, 0f));
        }
        var training = Gauntlet.GauntletCore.Training;
        if (IsHost && running && hostScenarioStarted && MyClaimedRole is { } seat)
            foreach (var action in heldActions)
            {
                var (damage, flags) = training.TakeLanded(action.ActionId);
                ShowAction(seat, action.Step, action.ActionId, ObjectIdOf(action.TargetId), action.CastSeconds, training.TakeHealed(action.ActionId), damage, flags);
            }
        else if (!IsHost && running && replay is { } r)
            foreach (var action in heldActions)
            {
                var (damage, flags) = training.TakeLanded(action.ActionId);
                _ = Send(new ActedMessage(MyPeerId, action.Step, action.ActionType, action.ActionId, r.HostActorOfObject(action.TargetId), action.CastSeconds, damage, flags, training.TakeSeed(action.ActionId)));
            }
        heldActions.Clear();
        training.ForgetLanded();
    }

    // Its own seat only, a player's action only.
    private void OnPeerActed(ActedMessage acted)
    {
        if (Session.RoleOf(acted.PeerId) is not { } seat || !running || !hostScenarioStarted)
        {
            DiagnosticLog.Debug($"[Multiplayer] action {acted.ActionId} from {acted.PeerId} not shown: seated {Session.RoleOf(acted.PeerId) != null}, running {running}, started {hostScenarioStarted}.");
            return;
        }
        if (!Enum.IsDefined(acted.Step) || acted.ActionType != ActionType.Action || !SimAssets.AllowAction(acted.ActionId, "a player's action")) return;
        // Gauntlet: the party's health, barriers and mitigation live on the host, so another
        // player's heal or cooldown is applied here, from their seat, and shown with their action.
        System.Collections.Generic.List<(SimCharacter Member, uint Amount)>? healed = null;
        if (acted.Step == PlayerActionStep.Resolved && Gauntlet.GauntletCore.Training.Armed && Plugin.Game.World.Party.Get(seat) is { } kitUser)
        {
            // Whatever goes wrong in here, the action itself is still shown below.
            try
            {
                Gauntlet.Sim.PartyHealth.Acted(kitUser);
                Gauntlet.GauntletCore.Training.NoteBuffs(acted.ActionId, false);
                Gauntlet.GauntletCore.Training.NoteCard(acted.ActionId, kitUser,
                    HostObjectOf(acted.Target) is { } carded ? Enumerable.Range(0, 8).Select(i => Plugin.Game.World.Party.Get(i)).FirstOrDefault(m => m != null && (ulong)m.GameObjectId == (ulong)carded) : null, false);
                healed = Gauntlet.Sim.PlayerKit.OnAction(Plugin.Game.World, Gauntlet.GauntletCore.TrainingBossEnemy(Plugin.Game.World), acted.ActionId,
                    (ulong)(HostObjectOf(acted.Target) ?? kitUser.GameObjectId), kitUser, acted.Seed);
                // Their raise is an offer to whoever it was cast on, like a bot healer's.
                if (HostObjectOf(acted.Target) is { } raised)
                    Gauntlet.Sim.PartyHealth.PlayerRaise(Plugin.Game.World, kitUser, acted.ActionId, (ulong)raised);
                if (HostObjectOf(acted.Target) is { } rescued)
                    Gauntlet.Sim.PartyHealth.Rescue(Plugin.Game.World, kitUser, acted.ActionId, (ulong)rescued);
            }
            catch (Exception e) { DiagnosticLog.Warn($"[Multiplayer] {Session.NameOf(acted.PeerId)}'s action {acted.ActionId}: its heals and cooldowns could not be applied: {e}"); }
        }
        if (acted.Step == PlayerActionStep.Resolved)
            DiagnosticLog.Info($"[Multiplayer] {Session.NameOf(acted.PeerId)} ({seat}) used {acted.ActionId} on actor {acted.Target:X}; healed {healed?.Count ?? 0}, damage {acted.Damage}.");
        ShowAction(seat, acted.Step, acted.ActionId, HostObjectOf(acted.Target), NetGuard.Clamp(acted.CastSeconds, 0f, NetGuard.MaxPlayerCastSeconds), healed,
            Math.Min(acted.Damage, 2_000_000u), acted.HitFlags);
        // The party has one gauge, the host's, which every client shows: a peer's own client only
        // emptied its copy.
        if (acted.Step == PlayerActionStep.Resolved && LimitBreakHandler.IsLimitBreak(acted.ActionId))
            Plugin.Game.World.Party.LimitBreak.Spend();
        // The peer's copy of the party lacks the run's statuses, so the host's picks what comes off.
        if (acted.Step == PlayerActionStep.Resolved && Plugin.Game.World.Party.Get(seat) is { } caster
            && caster is ISimPartyMember { ClassJob: var job } && Esuna.CanCleanse(job))
            JobActions.ApplyDispel(caster, acted.ActionId, (ulong)(HostObjectOf(acted.Target) ?? caster.GameObjectId));
        // Aggro is the host's to count: their stance and Shirk are pressed here too. Their own client shows them their stance.
        if (acted.Step == PlayerActionStep.Resolved && Plugin.Game.World.Party.Get(seat) is { } stanced)
            recorder?.ShownBy(seat, () => Gauntlet.Sim.Threat.Pressed(stanced, acted.ActionId, (ulong)(HostObjectOf(acted.Target) ?? stanced.GameObjectId)));
        // The bosses run on the host only, so only its copy can turn on the provoker.
        if (acted.Step == PlayerActionStep.Resolved && acted.ActionId == JobActions.Provoke
            && Plugin.Game.World.Party.Get(seat) is { } provoker && HostObjectOf(acted.Target) is { } provoked)
            JobActions.ApplyProvoke(provoker, acted.ActionId, (ulong)provoked);
    }

    // As the server shows a seat's own action to the party: its cast bar, the cast's cancel, the
    // action. The seat's own client has shown it already (PacketRecorder.ShownBy).
    private void ShowAction(PartyRole seat, PlayerActionStep step, uint actionId, GameObjectId? target, float castSeconds,
        System.Collections.Generic.List<(SimCharacter Member, uint Amount)>? healed = null, uint damage = 0, byte hitFlags = 0)
    {
        if (recorder is not { } r || Plugin.Game.World.Party.Get(seat) is not { } member) return;
        r.ShownBy(seat, () =>
        {
            switch (step)
            {
                case PlayerActionStep.CastStarted:
                    member.Casting.NativeCast(actionId, ActionType.Action, 0f, castSeconds, interruptible: true, targetId: target);
                    break;
                case PlayerActionStep.Resolved:
                    var at = target ?? member.GameObjectId;
                    var animationLock = AutoAttackHandler.IsAutoAttack(actionId) ? AutoAttackHandler.SwingLock : ActionAnimationLock;
                    // Each member a heal reached is named with its number, and confirmed with the
                    // health it leaves them on, which is what carries it to every client.
                    var targets = new System.Collections.Generic.List<ActionEffectTarget> { new(at) };
                    var confirmed = new System.Collections.Generic.List<(SimCharacter Member, byte Index)>();
                    foreach (var (reached, amount) in (healed ?? []).Take(7))
                    {
                        if (amount == 0) continue;
                        var heal = Gauntlet.Sim.PlayerKit.Entry(reached, amount);
                        if (reached.GameObjectId == at) { targets[0] = new ActionEffectTarget(at, [heal]); confirmed.Add((reached, 0)); }
                        else { targets.Add(new ActionEffectTarget(reached.GameObjectId, [heal])); confirmed.Add((reached, (byte)(targets.Count - 1))); }
                    }
                    // Gauntlet: what it did to the training boss, so the number shows here and for
                    // everyone watching, and a damage meter credits its player.
                    byte? struck = null;
                    if (damage > 0 && Gauntlet.GauntletCore.Training.BossObjectId is var bossId and not 0)
                    {
                        var kind = Gauntlet.Sim.TrainingBoss.DamageTypeOf(actionId);
                        var hit = ActionEffectEntry.Damage(damage, kind.AttackType, kind.Aspect) with { Param0 = (byte)(hitFlags & 0x60) };
                        var index = targets.FindIndex(t => (ulong)t.Id == bossId);
                        if (index >= 0) targets[index] = new ActionEffectTarget(targets[index].Id, [hit]);
                        else if (ObjectIdOf(bossId) is { } bossObject && targets.Count < 8) { targets.Add(new ActionEffectTarget(bossObject, [hit])); index = targets.Count - 1; }
                        if (index >= 0) struck = (byte)index;
                    }
                    var sequence = member.Casting.NativeActionEffect(actionId, animationLock, (ushort)actionId, 0, ActionType.Action, 0,
                        animationTargetId: at, targets: targets);
                    if (struck is { } boss) Gauntlet.GauntletCore.Training.ConfirmPeerHit(sequence, boss);
                    if (sequence != 0)
                        foreach (var (reached, index) in confirmed)
                            reached.Proxy?.ReceiveEffectResult(sequence, index, Gauntlet.Sim.PartyHealth.Read(reached).Health);
                    break;
                case PlayerActionStep.Interrupted:
                    member.Casting.Cancel(CastCancelReason.Silent);
                    break;
            }
        });
    }

    // A peer's target, named as the host's packets name actors.
    private static GameObjectId? HostObjectOf(uint actor)
    {
        if (PacketActor.IsSeat(actor, out var role)) return Plugin.Game.World.Party.Get(role)?.GameObjectId;
        if (!PacketActor.IsSpawned(actor)) return null;
        return Plugin.Game.World.Children.OfType<SimEnemy>().FirstOrDefault(e => e.EntityId == actor)?.GameObjectId;
    }

    private static GameObjectId? ObjectIdOf(ulong id)
        => (uint)id is 0 or NoTargetId ? null : new GameObjectId { ObjectId = (uint)id, Type = (byte)(id >> 32) };
}
