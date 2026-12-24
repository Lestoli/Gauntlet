using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using AnoMech.Core.EnemyActions;
using AnoMech.Core.Game;
using AnoMech.Core.Game.Party;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using GameObjectId = FFXIVClientStructs.FFXIV.Client.Game.Object.GameObjectId;
using Gauntlet.Engine;

namespace Gauntlet.Sim;

// The engine's view of the inn simulator. Mechanic coordinates are the real duty's; the sim works
// in offsets from the arena centre, so everything is shifted by the fight's own centre, which also
// lets a fight laid out for one arena play in another.
public sealed class SimHost(SimWorld world, Vector3 fightCenter, Func<SimEnemy?> boss, Func<string?> aggro) : IMechanicHost
{
    private static readonly string[] Slots = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];

    private Vector3 ToFight(Vector3 local) => local + fightCenter;
    private Vector3 ToLocal(Vector3 fight) => fight - fightCenter;
    private Vector3 ToWorld(Vector3 fight) => world.Coordinates.ToGlobal(ToLocal(fight));

    public IReadOnlyList<Actor> Party()
    {
        var party = new List<Actor>(8);
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member) continue;
            party.Add(new Actor
            {
                Slot = Slots[i],
                Name = Slots[i],
                Position = ToFight(member.Position),
                Rotation = member.Rotation,
                Alive = member.IsAlive(),
                IsLocal = member is SimPlayer,
                Handle = member,
            });
        }
        return party;
    }

    public (Vector3 Position, float Rotation)? Entity(uint dataId)
    {
        if (boss() is not { IsActive: true } b) return null;
        if (dataId != 0 && dataId != b.BNpcBaseId) return null;
        return (ToFight(b.Position), b.Rotation);
    }

    public int Random(int maxExclusive) => maxExclusive <= 1 ? 0 : world.Rng.Next(maxExclusive);
    public string? AggroSlot() => aggro();

    public void Omen(string path, Vector3 position, float rotation, Vector3 scale, float seconds, string? followSlot)
    {
        var at = ToWorld(position);
        GauntletCore.ShowOmen(path, at, rotation, scale, seconds, followSlot == null ? -1 : Array.IndexOf(Slots, followSlot), rotation);
        GauntletCore.BroadcastVfx(path, at, rotation, scale, seconds, followSlot == null ? -1 : Array.IndexOf(Slots, followSlot));
    }

    public void Vfx(string path, Vector3 position, float rotation, float scale, float seconds)
    {
        var at = ToWorld(position);
        GauntletCore.ShowOmen(path, at, rotation, new Vector3(scale), seconds, -1, rotation);
        GauntletCore.BroadcastVfx(path, at, rotation, new Vector3(scale), seconds, -1);
    }

    // Spawned on the boss and steered at the target a few times a second, timed to arrive with the hit.
    public void Chaser(uint baseId, uint nameId, uint layoutId, string targetSlot, float seconds)
    {
        var seat = Array.IndexOf(Slots, targetSlot);
        if (seat < 0 || boss() is not { } b) return;
        // As the duty spawns it: its own name and layout instance, never targetable or listed.
        var orb = world.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: baseId, NameId: nameId, Level: 100, Targetable: false, EnemyList: EnemyListMode.Never,
            Visibility: layoutId != 0 ? SpawnVisibility.InvisibleHelper : SpawnVisibility.Visible, LayoutId: layoutId, Placement: new Placement(b.Position, 0f)));
        if (orb == null) return;
        var chase = new Orb(orb);
        orbs[targetSlot] = chase;
        touched.Remove(targetSlot);
        const float interval = 0.1f;
        retargeted.Remove(targetSlot);
        var chasing = seat;
        for (var t = OrbHold; t < seconds; t += interval)
            world.Events.Add(t, () =>
            {
                if (!orb.IsActive || chase.Reached) return;
                // Its player died: it turns on someone else still standing, anyone at all.
                if (!world.Party.Get(chasing).IsAlive())
                {
                    var standing = Enumerable.Range(0, 8).Where(i => world.Party.Get(i).IsAlive()).ToList();
                    if (standing.Count == 0) return;
                    chasing = standing[world.Rng.Next(standing.Count)];
                    retargeted[targetSlot] = Slots[chasing];
                    world.Party.Get(chasing)?.AttachLockonVfx(118);
                }
                if (world.Party.Get(chasing) is not { } target) return;
                // It is after one player, but whoever it runs into first sets it off.
                for (var i = 0; i < 8; i++)
                {
                    if (world.Party.Get(i) is not { } near || !near.IsAlive()
                        || Vector3.Distance(orb.Position, near.Position) > (i == chasing ? OrbTouch : OrbTouchOthers)) continue;
                    chase.Reached = true;
                    touched[targetSlot] = Slots[i];
                    orb.MoveTo(orb.Position, OrbSpeed);
                    return;
                }
                orb.MoveTo(target.Position, OrbSpeed);
            });
        world.Events.Add(seconds + 1f, () => { if (orb.IsActive) orb.Despawn(); if (orbs.GetValueOrDefault(targetSlot) == chase) orbs.Remove(targetSlot); });
    }

    // It appears as the cast begins, waits a little over four seconds where it appeared, then
    // drifts after its player; it reaches its own player from further off than it does anyone else.
    private const float OrbHold = 4.3f, OrbSpeed = 4.9f, OrbTouch = 2.5f, OrbTouchOthers = 1.5f;
    private sealed class Orb(SimEnemy enemy) { public readonly SimEnemy Enemy = enemy; public bool Reached; }
    private readonly Dictionary<string, Orb> orbs = new();
    // Who each player's orb ran into, kept after the orb itself has burst and gone.
    private readonly Dictionary<string, string> touched = new();

    public bool ChaserReached(string targetSlot) => touched.ContainsKey(targetSlot);

    // Every orb still travelling: where it is, where the player it is after stands, and who that is.
    public IEnumerable<(Vector3 Position, Vector3 Target, string Slot)> TravellingChasers()
    {
        foreach (var (slot, orb) in orbs)
        {
            if (!orb.Enemy.IsActive || orb.Reached) continue;
            var seat = Array.IndexOf(Slots, slot);
            if (seat < 0 || world.Party.Get(seat) is not { } target) continue;
            yield return (ToFight(orb.Enemy.Position), ToFight(target.Position), slot);
        }
    }
    public string? ChaserTouched(string targetSlot) => touched.GetValueOrDefault(targetSlot) ?? retargeted.GetValueOrDefault(targetSlot);
    // Who an orb went after instead, once the player it was sent at had died.
    private readonly Dictionary<string, string> retargeted = new();

    // An orb at the spot is what bursts there: the blast is its own action, and it is gone after.
    private SimEnemy? OrbAt(Vector3 localPosition)
    {
        foreach (var (slot, orb) in orbs)
        {
            if (!orb.Enemy.IsActive || Vector3.Distance(orb.Enemy.Position, localPosition) > 3f) continue;
            orbs.Remove(slot);
            var enemy = orb.Enemy;
            world.Events.Add(0.8f, () => { if (enemy.IsActive) enemy.Despawn(); });
            return enemy;
        }
        return null;
    }

    public void Lockon(Actor actor, uint lockonId) => (actor.Handle as SimCharacter)?.AttachLockonVfx(lockonId);

    // Who an attack is drawn on. One the game only lets its user aim at itself (a cone, a line or a blast
    // out of the caster) is drawn on the caster; naming a player it caught draws it coming out of them.
    // Where the simulator's caster isn't standing where the attack goes off, the player it is on is the best there is.
    public static GameObjectId DrawnOn(uint actionId, SimCharacter caster, Vector3 centre, GameObjectId struck)
    {
        if (Natives.Data.Action(actionId) is not { CanTargetSelf: true, CanTargetHostile: false, TargetArea: false } row) return struck;
        var outOfCaster = row.CastType is CastType.Cone or CastType.Cone2 or CastType.Rectangle or CastType.Rectangle2 or CastType.Cross || row.EffectRange >= 20;
        return outOfCaster || Vector3.DistanceSquared(caster.Position, centre) < 2.25f ? caster.GameObjectId : struck;
    }

    public void Strike(int actionId, Vector3 position, float rotation, bool fromBoss, IReadOnlyList<(Actor Actor, float DamagePercent)> caught, string cause, double points = 0)
    {
        var known = actionId > 0 && Natives.Data.Action((uint)actionId) is not null;
        var b = boss();
        // A blast on a player (a stack, a ball) is drawn on the first one named: that is whoever it is centred
        // on, not whoever comes first in the party list among those it caught.
        if (known && caught.Count > 1 && Natives.Data.Action((uint)actionId)!.CastType is CastType.Circle)
            caught = caught.OrderBy(c => Vector2.DistanceSquared(new(c.Actor.Position.X, c.Actor.Position.Z), new(position.X, position.Z))).ToList();
        var hurt = caught.Where(c => c.DamagePercent > 0f && c.Actor.Handle is SimCharacter).ToList();

        // An invisible hit (a puddle's tick): the health goes, nothing is animated.
        if (actionId == 7)
        {
            foreach (var (actor, percent) in hurt)
            {
                var member = (SimCharacter)actor.Handle!;
                if (PartyHealth.Take(member, JobStats.Base(percent, actor.Slot is "T1" or "T2")).Left == 0) member.Die(SimCharacterDeathExtensions.Environment, cause);
            }
            return;
        }

        // Where nobody loses health it is only the animation: from the boss itself, or from one
        // of the arena's unseen helpers standing on the spot, as duties do for puddles and lines.
        if (hurt.Count == 0)
        {
            if (!known || b == null || actionId == 7) return;
            if (fromBoss)
            {
                b.Cast(new EnemyAction((uint)actionId) { Cast = new CastSpec { CastSecondsOverride = 0f, AnimationLock = 0.3f, FaceTarget = false } }, ToLocal(position));
                return;
            }
            // From one of our own unseen helpers put on the spot. A move only reaches the client's
            // model on its next update, so the helper is placed first and acts a moment after;
            // acting in the same frame plays the effect wherever it stood before.
            if (HelperAt(ToLocal(position), rotation, out var set) is not { } spot) return;
            var seen = caught.Where(c => c.Actor.Handle is SimCharacter).Take(8)
                .Select(c => new ActionEffectTarget(((SimCharacter)c.Actor.Handle!).GameObjectId)).ToList();
            if (seen.Count == 0) seen.Add(new ActionEffectTarget(spot.GameObjectId));
            world.Events.Add(set ? 0f : StrikerSettle, () =>
            {
                if (!spot.IsActive) return;
                spot.Casting.NativeActionEffect((uint)actionId, 0.3f, (ushort)actionId, 0, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0,
                    rotation: rotation, position: ToLocal(position), animationTargetId: DrawnOn((uint)actionId, spot, ToLocal(position), seen[0].Id), targets: seen);
            });
            return;
        }

        // With damage, the boss's action goes out naming exactly those caught and what each lost,
        // and each is confirmed with their new health: the number pops and the bar drops.
        var targets = new List<ActionEffectTarget>();
        var results = new List<(SimCharacter Member, uint Amount)>();
        var row = known ? Natives.Data.Action((uint)actionId) : null;
        foreach (var (actor, percent) in hurt.Take(8))
        {
            var member = (SimCharacter)actor.Handle!;
            var amount = PartyHealth.Amount(member, points > 0 ? points : JobStats.Base(percent, actor.Slot is "T1" or "T2"), row == null || row.AttackType <= 0 ? null : row.AttackType == 5);
            targets.Add(new ActionEffectTarget(member.GameObjectId,
                [ActionEffectEntry.Damage(amount, (byte)Math.Max((sbyte)0, row?.AttackType ?? 0), row?.Aspect ?? 0)]));
            results.Add((member, amount));
        }
        var shown = known && actionId != 7 ? (uint)actionId : 7u;
        // From the boss when it is the boss's own attack; otherwise from an unseen helper of ours
        // standing on the spot, so the boss doesn't act out a puddle or an orb bursting.
        // Something the boss throws at a spot on the ground, it turns to throw.
        var effectRotation = rotation;
        if (fromBoss) BossActedAt = clock();
        if (fromBoss && b != null && row?.TargetArea == true) { b.Face(ToLocal(position)); TurnedAwayAt = clock(); }
        // Anything else of its own it turns into first: toward the player it is on, or, for a
        // cleave out of itself, the way the cleave points.
        else if (fromBoss && b != null)
        {
            var at = ToLocal(position);
            var behind = MathF.Abs(MathF.IEEERemainder(rotation - b.Rotation, 2f * MathF.PI)) > 100f * Shapes.Deg;
            // A cleave out of its back (a rear kick) is its own rear attack: it keeps facing the way it
            // does, and the attack's animation goes out behind it.
            if (Vector3.DistanceSquared(at, b.Position) <= 1f && behind) effectRotation = b.Rotation;
            else b.Face(Vector3.DistanceSquared(at, b.Position) > 1f ? at : b.Position + Shapes.Direction(rotation) * 5f);
        }
        var burst = fromBoss ? null : OrbAt(ToLocal(position));
        var ready = true;
        SimEnemy? source = fromBoss ? b : burst ?? HelperAt(ToLocal(position), rotation, out ready);
        source ??= b;
        var placed = !fromBoss && burst == null && source != null && source != b && !ready;
        var aimAt = ToLocal(position);
        void Send()
        {
            var sequence = source is { IsActive: true }
                ? source.Casting.NativeActionEffect(shown, 0.3f, (ushort)shown, 0, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0,
                    rotation: source == b ? effectRotation : rotation, position: aimAt, animationTargetId: DrawnOn(shown, source, aimAt, results[0].Member.GameObjectId), targets: targets)
                : 0u;
            // The action goes out now; the health goes, and anyone it kills falls, when the blow
            // is seen to land, as the game holds a hit's result back for its animation.
            world.Events.Add(HitLands, () =>
            {
                for (var i = 0; i < results.Count; i++)
                {
                    var (member, amount) = results[i];
                    if (!member.IsAlive()) continue;
                    var left = PartyHealth.Lose(member, amount);
                    if (sequence != 0) member.Proxy?.ReceiveEffectResult(sequence, (byte)i, left);
                    if (left == 0) member.Die(known ? (uint)actionId : SimCharacterDeathExtensions.Environment, cause);
                }
            });
        }
        // A helper just moved needs a moment to be there (see above); the boss and an orb already are.
        if (placed) world.Events.Add(StrikerSettle, Send); else Send();
    }

    private readonly Dictionary<int, SimEventObject> objects = new();
    private int nextObject = 1;

    public int SpawnObject(uint objectId, Vector3 position, float seconds)
    {
        var spawned = world.SpawnEventObject(new EventObjectSpawnConfig { EObjId = objectId, Placement = new Placement(ToLocal(position), 0f) });
        if (spawned == null) return 0;
        var handle = nextObject++;
        objects[handle] = spawned;
        if (seconds > 0f) world.Events.Add(seconds, () => RemoveObject(handle));
        return handle;
    }

    // An arena object as the duty spawns it: its height, the layout instance it belongs to and the
    // state it starts in (a statue, an orb) - what the recording had in its spawn.
    public int SpawnObject(uint objectId, Vector3 position, float rotation, uint layoutId, uint eventId, ushort timeline, byte targetable, uint arg2 = 0, uint gimmick = 0)
    {
        var config = new EventObjectSpawnConfig
        {
            EObjId = objectId, Placement = new Placement(ToLocal(position), rotation), LayoutId = layoutId, EventId = eventId,
            Arg2 = arg2, GimmickId = gimmick, TimelineState = timeline, TargetableStatus = targetable == 0 ? (byte)1 : targetable,
        };
        var spawned = world.SpawnEventObject(config);
        if (spawned == null) return 0;
        var handle = nextObject++;
        objects[handle] = spawned;
        return handle;
    }

    public void ObjectControl(int handle, uint category, uint arg1, uint arg2, uint arg3, uint arg4)
    {
        if (!objects.TryGetValue(handle, out var spawned)) return;
        // Fading out names the object itself: this run's id, not the recorded one's.
        if (category == 607) spawned.FadeOut();
        else spawned.Control(category, arg1, arg2, arg3, arg4);
    }

    public void RemoveObject(int handle)
    {
        if (objects.Remove(handle, out var spawned)) spawned.Despawn();
    }

    // When the boss last turned from its tank to aim at the ground, by the run's clock.
    public float TurnedAwayAt { get; private set; } = -100f;
    // When the boss last did anything of its own: its ordinary swings wait for that to play out.
    public float BossActedAt { get; private set; } = -100f;
    public Func<float> clock = () => 0f;
    private const float StrikerSettle = 0.12f;
    private const float HitLands = 0.7f;
    private readonly SimEnemy?[] strikers = new SimEnemy?[12];
    private int nextStriker;

    // The next hit that is not the boss's own comes from this actor where it stands (an orb that
    // bursts, a rock that breaks) instead of from an unseen helper put on the spot.
    public SimEnemy? NextSource;

    // Helpers put in place and turned ahead of a hit, so that what they do points the right way:
    // a helper turned in the same moment it acts can show its effect on its old facing.
    private readonly List<(SimEnemy Helper, Vector3 At, float Rotation)> aimed = [];

    public void Aim(Vector3 position, float rotation)
    {
        if (Striker() is not { } helper) return;
        Place(helper, ToLocal(position), rotation);
        aimed.Add((helper, ToLocal(position), rotation));
    }

    // ready: it was already standing there, turned the right way, and can act at once.
    private SimEnemy? HelperAt(Vector3 local, float rotation, out bool ready)
    {
        ready = true;
        var given = NextSource;
        NextSource = null;
        if (given is { IsActive: true }) return given;
        for (var i = 0; i < aimed.Count; i++)
        {
            var (helper, at, facing) = aimed[i];
            if (!helper.IsActive || Vector3.DistanceSquared(at, local) > 0.25f
                || MathF.Abs(MathF.IEEERemainder(facing - rotation, 2f * MathF.PI)) > 0.02f) continue;
            aimed.RemoveAt(i);
            return helper;
        }
        ready = false;
        var fresh = Striker();
        if (fresh != null) Place(fresh, local, rotation);
        return fresh;
    }

    // A helper put on a spot and turned. The teleport alone (ActorSetPos) left the model facing the way it
    // was: the effect played the right way and then swung round with the model, a cone flipping 180
    // degrees after its hit. So it is also turned with a move packet (ActorMove), which the model takes,
    // as it does for the fight's own helpers walked onto their spots.
    private static void Place(SimEnemy helper, Vector3 local, float rotation)
    {
        helper.SetPosition(new Placement(local, rotation + 0.02f));
        helper.Face(local + Shapes.Direction(rotation) * 10f);
    }

    // Every helper spawned ahead of the fight: one spawned on the spot is still arriving when its first
    // effect plays, and the effect turns to wherever it turns up facing (a cone flipping round).
    public void WarmUp(int count)
    {
        for (var i = 0; i < Math.Min(count, strikers.Length); i++)
            if (strikers[i] is not { IsActive: true })
                strikers[i] = world.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: CustomZone.Instance.DutyInitData.HelperPool.BNpcBaseId, Level: 1,
                    EnemyList: EnemyListMode.Never, Visibility: SpawnVisibility.InvisibleHelper));
    }

    // A few of them in turn, so three twisters going off together each get their own.
    private SimEnemy? Striker()
    {
        // One that has been aimed and not yet used is left alone.
        aimed.RemoveAll(a => !a.Helper.IsActive);
        // Ones already standing in the arena first (warmed up, or used before): a helper spawned on the spot
        // is still arriving when its effect plays, and the effect comes from the middle of the room facing the
        // wrong way (a marker's cone looking as if it came from someone else).
        for (var k = 0; k < strikers.Length; k++)
        {
            var j = nextStriker++ % strikers.Length;
            if (strikers[j] is { IsActive: true } standing && !aimed.Exists(a => a.Helper == standing)) return standing;
        }
        var i = nextStriker++ % strikers.Length;
        for (var tries = 0; tries < strikers.Length && strikers[i] is { } busy && aimed.Exists(a => a.Helper == busy); tries++)
            i = nextStriker++ % strikers.Length;
        if (strikers[i] is { IsActive: true } ready) return ready;
        return strikers[i] = world.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: CustomZone.Instance.DutyInitData.HelperPool.BNpcBaseId, Level: 1,
            EnemyList: EnemyListMode.Never, Visibility: SpawnVisibility.InvisibleHelper));
    }

    public void BossCast(uint actionId, float seconds)
    {
        if (boss() is not { } b || Natives.Data.Action(actionId) == null) return;
        b.Cast(new EnemyAction(actionId) { Cast = new CastSpec { CastSecondsOverride = seconds } });
    }

    public void Tether(Actor a, Actor? b, int tetherId, float seconds)
    {
        if (a.Handle is not SimCharacter from) return;
        SimCharacter? to = b?.Handle as SimCharacter ?? boss();
        if (to == null) return;
        world.Tether(from, to, (ushort)tetherId, seconds);
    }

    public bool HasStatus(Actor actor, uint statusId) => (actor.Handle as SimCharacter)?.HasStatus((ushort)statusId) == true;

    public void ApplyStatus(Actor actor, uint statusId, uint param, float seconds, string source, int instance = 0)
    {
        if (statusId > ushort.MaxValue || actor.Handle is not SimCharacter member || Natives.Data.Status((ushort)statusId) == null) return;
        // Another copy is told apart by its source (the sim keeps same-id statuses from different sources apart).
        var from = instance == 0 ? default : (FFXIVClientStructs.FFXIV.Client.Game.Object.GameObjectId)(0xE0000000UL + (ulong)instance);
        member.AddStatus((ushort)statusId, seconds, param == 0 ? null : (ushort)param, from);
        // The sim shows the icon but nothing marches the player, so the walk is played as a push
        // along the direction the status names, for as long as it lasts.
        if (StatusKinds.MarchOffset(statusId) is { } offset && seconds > 0f)
        {
            var walk = MathF.Min(seconds, 20f);
            member.Push(member.Rotation + offset, StatusKinds.MarchSpeed * walk, walk);
        }
    }

    public void RemoveStatus(Actor actor, uint statusId) => (actor.Handle as SimCharacter)?.RemoveStatus((ushort)statusId);

    public void Kill(Actor actor, string cause)
    {
        // Just raised and still untouchable.
        if (actor.Handle is not SimCharacter member || member.HasStatus(PartyHealth.Transcendent)) return;
        member.Die(SimCharacterDeathExtensions.Environment, cause);
    }

    public void Knockback(Actor actor, Vector3 from, float distance)
        => (actor.Handle as SimCharacter)?.Push(ToLocal(from), distance, MathF.Max(0.3f, distance / 20f));

    public void Announce(string text) => world.Announce(text);
}
