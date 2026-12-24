using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using Dalamud.Game.ClientState.Objects.Enums;
using Dalamud.Game.ClientState.Objects.Types;
using Dalamud.Game.Text;
using Gauntlet.Engine;
using Gauntlet.Vfx;

namespace Gauntlet.Live;

// The engine's view of a real duty. It reads the real party and boss, draws effects on this client,
// and hands consequences to LiveController, which acts them out on the local player alone. Other
// players' fake statuses are tracked too, so "only if they already have the vuln" works the same
// on every client that runs the fight.
public sealed class LiveHost(LiveController owner, Vector3 offset, int seed) : IMechanicHost
{
    private readonly Random random = new(seed);
    private IGameObject? boss;

    private Vector3 ToWorld(Vector3 fight) => fight + offset;
    private Vector3 ToFight(Vector3 world) => world - offset;

    public IReadOnlyList<Actor> Party()
    {
        var actors = new List<Actor>(8);
        var local = Plugin.ObjectTable.LocalPlayer;
        var members = new List<(IBattleChara Chara, byte Role, bool Alive)>();
        if (owner.PartyList is { Length: > 0 } list)
        {
            for (var i = 0; i < list.Length && i < 8; i++)
                if (list[i]?.GameObject is IBattleChara chara)
                    members.Add((chara, list[i]!.ClassJob.ValueNullable?.Role ?? 0, list[i]!.CurrentHP > 0));
        }
        else if (local != null) members.Add((local, local.ClassJob.ValueNullable?.Role ?? 0, local.CurrentHp > 0));

        // Role: 1 tank, 4 healer, 2 melee, 3 ranged. Seats follow party-list order within a role.
        int tanks = 0, healers = 0, dps = 0;
        foreach (var (chara, role, alive) in members)
        {
            var slot = role switch
            {
                1 => $"T{++tanks}",
                4 => $"H{++healers}",
                _ => $"D{++dps}",
            };
            actors.Add(new Actor
            {
                Slot = slot,
                Name = chara.Name.TextValue,
                Position = ToFight(chara.Position),
                Rotation = chara.Rotation,
                Alive = alive && !chara.IsDead,
                IsLocal = local != null && chara.EntityId == local.EntityId,
                Handle = chara,
            });
        }
        return actors;
    }

    public (Vector3 Position, float Rotation)? Entity(uint dataId)
    {
        IGameObject? found;
        if (dataId != 0)
            found = Plugin.ObjectTable.Where(o => o.ObjectKind == ObjectKind.BattleNpc && o.BaseId == dataId)
                .OrderByDescending(o => o.IsTargetable).FirstOrDefault();
        else
        {
            // The boss: the targetable enemy with the most health, remembered for the pull.
            if (boss is not { IsTargetable: true } || !boss.IsValid())
                boss = Plugin.ObjectTable.OfType<IBattleNpc>()
                    .Where(o => o.IsTargetable && o.BattleNpcKind == BattleNpcSubKind.Combatant && o.MaxHp > 0)
                    .OrderByDescending(o => o.MaxHp).FirstOrDefault();
            found = boss;
        }
        return found == null ? null : (ToFight(found.Position), found.Rotation);
    }

    public int Random(int maxExclusive) => maxExclusive <= 1 ? 0 : random.Next(maxExclusive);

    public string? AggroSlot()
    {
        Entity(0);
        var target = boss?.TargetObjectId ?? 0;
        return target == 0 ? null : Party().FirstOrDefault(a => a.Handle is IGameObject o && o.GameObjectId == target)?.Slot;
    }

    public void Omen(string path, Vector3 position, float rotation, Vector3 scale, float seconds, string? followSlot)
    {
        Func<(Vector3, float)?>? follow = null;
        if (followSlot != null)
            follow = () => Party().FirstOrDefault(a => a.Slot == followSlot) is { } a ? (ToWorld(a.Position), rotation) : null;
        GauntletCore.Vfx.Ground(path, ToWorld(position), rotation, scale, seconds, follow);
    }

    public void Vfx(string path, Vector3 position, float rotation, float scale, float seconds)
        => GauntletCore.Vfx.Ground(path, ToWorld(position), rotation, new Vector3(scale), seconds);

    public void Lockon(Actor actor, uint lockonId)
    {
        if (actor.Handle is IGameObject obj && VfxService.LockonPath(lockonId) is { } path)
            GauntletCore.Vfx.OnCharacter(path, obj.Address, 6f);
    }

    // A real duty has no spare actor to play an action's animation from, and Gauntlet spawns none
    // into a live instance. The omen and the consequence are the hit.
    public void Strike(int actionId, Vector3 position, float rotation, bool fromBoss, IReadOnlyList<(Actor Actor, float DamagePercent)> caught, string cause, double points = 0) { }

    // Nothing is spawned into a live instance.
    public int SpawnObject(uint objectId, Vector3 position, float seconds) => 0;
    public void RemoveObject(int handle) { }
    public void Chaser(uint baseId, uint nameId, uint layoutId, string targetSlot, float seconds) { }
    public bool ChaserReached(string targetSlot) => false;
    public string? ChaserTouched(string targetSlot) => null;

    public void BossCast(uint actionId, float seconds)
    {
        var name = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>()?.GetRowOrDefault(actionId)?.Name.ExtractText();
        owner.ShowCast(string.IsNullOrEmpty(name) ? $"Action {actionId}" : name, seconds);
    }

    public void Tether(Actor a, Actor? b, int tetherId, float seconds)
    {
        if (a.Handle is not IGameObject from || VfxService.TetherPath((uint)Math.Max(0, tetherId)) is not { } path) return;
        var to = b?.Handle as IGameObject ?? boss;
        if (to != null) GauntletCore.Vfx.Between(path, from.Address, to.Address, seconds);
    }

    public bool HasStatus(Actor actor, uint statusId)
    {
        if (actor.Handle is not IBattleChara chara) return false;
        if (owner.HasFake(chara.EntityId, statusId)) return true;
        foreach (var status in chara.StatusList)
            if (status.StatusId == statusId) return true;
        return false;
    }

    public void ApplyStatus(Actor actor, uint statusId, uint param, float seconds, string source, int instance = 0)
    {
        if (actor.Handle is IBattleChara chara) owner.AddFake(chara.EntityId, actor.IsLocal, statusId, param, seconds, source, instance);
    }

    public void RemoveStatus(Actor actor, uint statusId)
    {
        if (actor.Handle is IBattleChara chara) owner.RemoveFake(chara.EntityId, statusId);
    }

    public void Kill(Actor actor, string cause)
    {
        if (actor.IsLocal) owner.KnockOut(cause);
    }

    public void Knockback(Actor actor, Vector3 from, float distance)
    {
        if (actor.IsLocal) owner.Shove(ToWorld(from), distance);
    }

    public void Announce(string text)
        => Plugin.ChatGui.Print(new XivChatEntry { Type = XivChatType.Echo, Message = $"[Gauntlet] {text}" });
}
