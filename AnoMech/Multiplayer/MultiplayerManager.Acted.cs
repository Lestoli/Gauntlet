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
        if (IsHost)
        {
            if (hostScenarioStarted) ShowAction(seat, action.Step, action.ActionId, ObjectIdOf(action.TargetId), action.CastSeconds);
        }
        else if (peerRunStarted && replay is { } r)
            _ = Send(new ActedMessage(MyPeerId, action.Step, action.ActionType, action.ActionId, r.HostActorOfObject(action.TargetId), action.CastSeconds));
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
                healed = Gauntlet.Sim.PlayerKit.OnAction(Plugin.Game.World, Gauntlet.GauntletCore.TrainingBossEnemy(Plugin.Game.World), acted.ActionId,
                    (ulong)(HostObjectOf(acted.Target) ?? kitUser.GameObjectId), kitUser);
                // Their raise is an offer to whoever it was cast on, like a bot healer's.
                if (HostObjectOf(acted.Target) is { } raised)
                    Gauntlet.Sim.PartyHealth.PlayerRaise(Plugin.Game.World, kitUser, acted.ActionId, (ulong)raised);
            }
            catch (Exception e) { DiagnosticLog.Warn($"[Multiplayer] {Session.NameOf(acted.PeerId)}'s action {acted.ActionId}: its heals and cooldowns could not be applied: {e}"); }
        }
        if (acted.Step == PlayerActionStep.Resolved)
            DiagnosticLog.Info($"[Multiplayer] {Session.NameOf(acted.PeerId)} ({seat}) used {acted.ActionId} on actor {acted.Target:X}; healed {healed?.Count ?? 0}.");
        ShowAction(seat, acted.Step, acted.ActionId, HostObjectOf(acted.Target), NetGuard.Clamp(acted.CastSeconds, 0f, NetGuard.MaxPlayerCastSeconds), healed);
        // The party has one gauge, the host's, which every client shows: a peer's own client only
        // emptied its copy.
        if (acted.Step == PlayerActionStep.Resolved && LimitBreakHandler.IsLimitBreak(acted.ActionId))
            Plugin.Game.World.Party.LimitBreak.Spend();
        // The peer's copy of the party lacks the run's statuses, so the host's picks what comes off.
        if (acted.Step == PlayerActionStep.Resolved && Plugin.Game.World.Party.Get(seat) is { } caster
            && caster is ISimPartyMember { ClassJob: var job } && Esuna.CanCleanse(job))
            JobActions.ApplyDispel(caster, acted.ActionId, (ulong)(HostObjectOf(acted.Target) ?? caster.GameObjectId));
        // The bosses run on the host only, so only its copy can turn on the provoker.
        if (acted.Step == PlayerActionStep.Resolved && acted.ActionId == JobActions.Provoke
            && Plugin.Game.World.Party.Get(seat) is { } provoker && HostObjectOf(acted.Target) is { } provoked)
            JobActions.ApplyProvoke(provoker, acted.ActionId, (ulong)provoked);
    }

    // As the server shows a seat's own action to the party: its cast bar, the cast's cancel, the
    // action. The seat's own client has shown it already (PacketRecorder.ShownBy).
    private void ShowAction(PartyRole seat, PlayerActionStep step, uint actionId, GameObjectId? target, float castSeconds,
        System.Collections.Generic.List<(SimCharacter Member, uint Amount)>? healed = null)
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
                        var heal = new ActionEffectEntry(0x04, 0, 0, 0, (byte)(amount >> 16), amount > ushort.MaxValue ? (byte)0x40 : (byte)0, (ushort)amount);
                        if (reached.GameObjectId == at) { targets[0] = new ActionEffectTarget(at, [heal]); confirmed.Add((reached, 0)); }
                        else { targets.Add(new ActionEffectTarget(reached.GameObjectId, [heal])); confirmed.Add((reached, (byte)(targets.Count - 1))); }
                    }
                    var sequence = member.Casting.NativeActionEffect(actionId, animationLock, (ushort)actionId, 0, ActionType.Action, 0,
                        animationTargetId: at, targets: targets);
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
