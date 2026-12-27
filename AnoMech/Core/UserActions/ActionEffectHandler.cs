using System.Linq;
using AnoMech.Core.Native.Implementations;
using AnoMech.Core.Native.Interfaces;
using FFXIVClientStructs.FFXIV.Client.Game;
using FFXIVClientStructs.FFXIV.Client.Game.Character;
using FFXIVClientStructs.FFXIV.Client.Game.Object;

namespace AnoMech.Core.UserActions;

// The server's ActionEffect for the player's own actions, which the sim firewall eats: replayed so
// the client plays the action landing (the hit on its target) and, for a linear combo step, carries
// the Type-0x1B marker that advances the client's own combo. Combo routes (Gnashing Fang etc.) use
// a separate system. Dedup of queued/re-entrant executions is UserActions' job, so OnAction only
// sees actual, once-per-execution calls.
internal sealed unsafe class ActionEffectHandler : IUserActionHandler
{
    public void OnAction(ActionType actionType, uint actionId, ulong targetId)
    {
        if (actionType != ActionType.Action) return;
        var role = PlayerCombo.RoleOf(actionId);

        var player = BattleCharaProxy.LocalPlayer;
        if (!player.Exists) return;
        var am = ActionManager.Instance();
        if (am == null) return;
        // SourceSequence makes the client treat it as that action resolving.
        var target = DeliveryTarget(player);
        // Aimed at a party member who isn't the target (a mouseover or a <tt> macro): that member.
        if (Plugin.Game is { } aiming)
            for (var i = 0; i < 8; i++)
                if (aiming.World.Party.Get(i) is { } picked && (ulong)picked.GameObjectId == targetId) target = picked.GameObjectId;
        if (Plugin.Game?.World.Party.Player is { } acting)
        {
            Gauntlet.Sim.PartyHealth.Acted(acting);
            var world = Plugin.Game.World;
            AnoMech.Core.SimObjects.SimCharacter? carded = null;
            for (var i = 0; i < 8; i++)
                if (world.Party.Get(i) is { } m && (ulong)m.GameObjectId == (ulong)target) carded = m;
            Gauntlet.GauntletCore.Training.NoteCard(actionId, acting, carded, true);
        }
        // Gauntlet: a tank's stance, and Shirk.
        if (Plugin.Game is { } stanced) Gauntlet.Sim.Threat.Pressed(stanced.World.Party.Player, actionId, (ulong)target);
        if (actionId == Gauntlet.Sim.PlayerKit.KardiaAction && !Gauntlet.GauntletCore.Training.Armed && Plugin.Game is { } waiting)
            Gauntlet.Sim.PlayerKit.EarlyKardia(waiting.World, target);
        // Gauntlet: a heal gives health back to the simulated party.
        var healed = Plugin.Game is { } simGame && Gauntlet.GauntletCore.Training.Armed
            ? Gauntlet.Sim.PlayerKit.OnAction(simGame.World, Gauntlet.GauntletCore.TrainingBossEnemy(simGame.World), actionId, target)
            : [];
        Gauntlet.GauntletCore.Training.NoteHealed(actionId, healed);
        if (Plugin.Game is { } shown && global::Gauntlet.GauntletCore.Training.Armed && shown.World.Party.Player is { } me)
            try { global::Gauntlet.Sim.StatusShow.OnAction(shown.World, global::Gauntlet.GauntletCore.TrainingBossEnemy(shown.World), actionId, me, target, true); }
            catch (System.Exception) { }
        // Gauntlet: the player's own raise is an offer to whoever it was cast on. On someone else's
        // run the host hears of the action and makes the offer.
        if (Plugin.Game is { } raiseGame && Gauntlet.GauntletCore.Training.Armed && Plugin.Multiplayer is not { GauntletIsPeer: true }
            && raiseGame.World.Party.Player is { } raiser)
        {
            Gauntlet.Sim.PartyHealth.PlayerRaise(raiseGame.World, raiser, actionId, target);
            Gauntlet.Sim.PartyHealth.Rescue(raiseGame.World, raiser, actionId, target);
        }
        // Gauntlet: against the training boss the action also carries its damage.
        Gauntlet.Sim.JobTest.MyPress(actionId, (byte)(Plugin.ObjectTable.LocalPlayer?.ClassJob.RowId ?? 0));
        var hit = Gauntlet.GauntletCore.Training.Roll(actionId, target);
        var entries = new System.Collections.Generic.List<ActionEffectEntry>(2);
        if (hit.Amount > 0)
        {
            var type = Gauntlet.Sim.TrainingBoss.DamageTypeOf(actionId);
            var damage = ActionEffectEntry.Damage(hit.Amount, type.AttackType, type.Aspect);
            entries.Add(damage with { Param0 = (byte)((hit.Crit ? 0x20 : 0) | (hit.Direct ? 0x40 : 0)) });
        }
        // A boss the player may not hit right now (Chaos and Exdeath each take only their own side's hits).
        // UNVERIFIED: that entry type 7 is the client's Invulnerable.
        if (hit.Amount == 0 && Gauntlet.GauntletCore.Training.LastInvulnerable) entries.Add(new ActionEffectEntry(7, 0, 0, 0, 0, 0, 0));
        // Every action lands so its hit plays on the target; a combo step also carries its marker.
        // It names the plain form the game keeps the combo under: Enchanted Riposte's marker says Riposte,
        // so the hotbar lights Enchanted Zwerchhau (whose combo is from Riposte) next.
        if (role != ComboRole.None) entries.Add(ActionEffectEntry.ActionMarker(PlayerCombo.ComboId(actionId), role == ComboRole.Continuation));
        // An attack around the player keeps the player as its animation target; its number goes on the boss.
        GameObjectId struck = hit.Amount > 0 && Gauntlet.GauntletCore.Training.BossObjectId is var bossId and not 0 && bossId != (ulong)target
            && Plugin.ObjectTable.FirstOrDefault(o => o.GameObjectId == bossId) is { } bossObject
            ? ((GameObject*)bossObject.Address)->GetGameObjectId() : target;
        var sequence = player.ReceiveActionEffect(new ActionEffectData(
            actionId, ActionType.Action, 0f, (ushort)actionId, 0, 0, player.Rotation, player.Position,
            AnimationTarget: target,
            Targets: WithHeals(entries.Count == 0 ? new ActionEffectTarget(struck) : new ActionEffectTarget(struck, entries), healed),
            SourceSequence: am->LastUsedActionSequence));
        if (hit.Amount > 0) Gauntlet.GauntletCore.Training.Landed(sequence, hit.Amount, actionId);
        if (hit.Amount > 0 && Plugin.Game is { } game && Plugin.Multiplayer is not { GauntletIsPeer: true }) Gauntlet.Sim.PlayerKit.OnDamageDealt(game.World, hit.Amount);
    }

    // Gauntlet: each member a heal reached is listed with it, so the game shows the number on them.
    private static System.Collections.Generic.List<ActionEffectTarget> WithHeals(ActionEffectTarget first,
        System.Collections.Generic.List<(AnoMech.Core.SimObjects.SimCharacter Member, uint Amount)> healed)
    {
        var targets = new System.Collections.Generic.List<ActionEffectTarget> { first };
        foreach (var (member, amount) in healed.Take(7))
        {
            if (amount == 0 || !Natives.BattleCharas.IsInCharacterManager(member.GameObjectId.ObjectId)) continue;
            var heal = Gauntlet.Sim.PlayerKit.Entry(member, amount);
            if (member.GameObjectId == first.Id) targets[0] = new ActionEffectTarget(first.Id, [.. first.Effects ?? [], heal]);
            else targets.Add(new ActionEffectTarget(member.GameObjectId, [heal]));
        }
        return targets;
    }

    // The player's target, as the server delivers it; the player itself when the target isn't a
    // registered BattleChara the client could deliver to.
    private static GameObjectId DeliveryTarget(BattleCharaProxy player)
    {
        var tgt = (GameObject*)(Plugin.TargetManager.Target?.Address ?? 0);
        if (tgt == null) return player.GameObjectId;
        var cm = CharacterManager.Instance();
        if (cm == null || cm->LookupBattleCharaByEntityId(tgt->EntityId) == null) return player.GameObjectId;
        return tgt->GetGameObjectId();
    }
}
