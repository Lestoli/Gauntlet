using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech.Core.Game;
using AnoMech.Core.Game.Party;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game;
using FFXIVClientStructs.FFXIV.Client.Game.Object;

namespace Gauntlet.Harness;

// The game's side of the boundary (Core/Native/Interfaces) with no game: characters are records that
// take whatever the sim sends them at once, and everything a client would be shown goes to the Trace.

public sealed class FakeChara : IBattleCharaProxy
{
    public static readonly Dictionary<uint, FakeChara> ByEntity = new();
    public static readonly Dictionary<ulong, FakeChara> ByObject = new();

    public bool Exists { get; set; } = true;
    public int Slot { get; init; }
    public uint EntityId { get; init; }
    public GameObjectId GameObjectId => new() { ObjectId = EntityId, Type = 0 };
    public string Name { get; set; } = "";
    public byte ClassJob { get; set; }
    public uint BaseId { get; init; }
    public bool Helper { get; init; }
    // Spawned hidden until its pop-in control: nobody sees it (or what it does) before then.
    public bool Unseen;
    public bool IsLocal { get; init; }
    public bool IsParty { get; init; }
    public float SpawnedAt;
    public Vector3 Position { get; set; }
    public float Rotation { get; set; }
    public float HitboxRadius { get; set; } = 0.5f;
    public bool HasDrawObject => true;
    public bool IsDrawObjectVisible => !Helper;
    public byte ModelState { get; set; }
    public bool IsCasting => castLeft > 0f;
    public uint CastActionId { get; private set; }
    public float CurrentCastTime => TotalCastTime - castLeft;
    public float TotalCastTime { get; private set; }
    private float castLeft;
    // A zeroed BattleChara of the game's own layout, for the code that reads and writes health on the
    // character itself (PartyHealth, PlayerKit, TrainingBoss find it through the object table).
    public readonly unsafe nint Native = Alloc();
    private static unsafe nint Alloc()
    {
        var size = sizeof(FFXIVClientStructs.FFXIV.Client.Game.Character.BattleChara);
        var p = System.Runtime.InteropServices.Marshal.AllocHGlobal(size);
        new Span<byte>((void*)p, size).Clear();
        var c = (FFXIVClientStructs.FFXIV.Client.Game.Character.Character*)p;
        c->Health = c->MaxHealth = 100_000;
        c->Mana = c->MaxMana = 10_000;
        return p;
    }
    private unsafe FFXIVClientStructs.FFXIV.Client.Game.Character.Character* C => (FFXIVClientStructs.FFXIV.Client.Game.Character.Character*)Native;
    public unsafe uint Health { get => C->Health; set => C->Health = value; }
    public unsafe uint MaxHealth { get => C->MaxHealth; set => C->MaxHealth = value; }
    public unsafe uint Mana { get => C->Mana; set => C->Mana = value; }
    public unsafe uint MaxMana { get => C->MaxMana; set => C->MaxMana = value; }
    public byte TargetableStatus { get; set; }
    public readonly Dictionary<ushort, StatusSlot> Statuses = new();
    private readonly Dictionary<ushort, float> expiry = new();
    private readonly ushort[] tethers = new ushort[2];
    private static uint sequence = 1000;

    public void SetPos(Vector3 position, float rotation) { if (MathF.Abs(rotation - Rotation) > 0.01f) Trace.Turned(this, rotation); Position = position; Rotation = rotation; }
    // The client walks to an ActorMove target over a moment; the sim's own motion already paces it.
    public void Move(Vector3 position, float rotation, ActorMoveFlags flags, float speed) { if (Helper && Environment.GetEnvironmentVariable("HMOVES") == "1") Trace.Note("hmove", new() { ["a"] = $"{EntityId:X}", ["f"] = MathF.Round(rotation, 3) }); if (MathF.Abs(rotation - Rotation) > 0.01f) Trace.Turned(this, rotation); Position = position; Rotation = rotation; }
    public void NpcKnockback(Vector3 position, float rotation, float durationSeconds) { Position = position; Rotation = rotation; }

    public void Tick(float dt) { if (castLeft > 0f) castLeft = MathF.Max(0f, castLeft - dt); }

    public void ReceiveActorCast(ActorCastData cast)
    {
        CastActionId = cast.ActionId;
        TotalCastTime = castLeft = cast.CastTime;
        if (!IsParty) Trace.Cast(this, cast);
        else Trace.Press(this, cast.ActionId);
    }

    public uint ReceiveActionEffect(ActionEffectData effect)
    {
        castLeft = 0f;
        if (!IsParty) Trace.Act(this, effect);
        else Trace.Use(this, effect);
        return ++sequence;
    }

    public void ReceiveEffectResult(uint globalSequence, byte targetIndex, uint health, IReadOnlyList<EffectResultStatus>? statuses = null)
    {
        Health = health;
    }

    public void ActorControl(uint category, uint a1 = 0, uint a2 = 0, uint a3 = 0, uint a4 = 0, uint a5 = 0, uint a6 = 0, uint a7 = 0, uint a8 = 0)
    {
        switch (category)
        {
            case 0x0F: castLeft = 0f; break;                                         // cast cancelled
            case 0x22: Trace.Icon(this, a1); break;                                   // head marker
            case 0x23: tethers[0] = (ushort)a2; Trace.Tether(this, a2, a3); break;     // tether on
            case 0x2F: tethers[0] = 0; Trace.TetherOff(this); break;
            case 0x24: Unseen = false; Trace.Shown(this); break;
            case 0x36: if ((TargetableStatus != 0) != (a1 != 0)) Trace.Targetable(this, a1 != 0); TargetableStatus = (byte)a1; break;
            case 0x3F: ModelState = (byte)a1; Trace.Control(this, category, a1, a2, a3, a4); break;
            case 0x0E: case 0x50: Trace.Died(this); break;                           // death animation / wall death
            default: if (!IsParty) Trace.Control(this, category, a1, a2, a3, a4); break;
        }
    }

    public void ActorControlTarget(uint category, GameObjectId target, uint a1 = 0, uint a2 = 0, uint a3 = 0, uint a4 = 0) { }
    public void ForcedFollow(uint? targetEntityId) { }
    public void StopForcedMove() { }

    public void ReceiveStatusList(IReadOnlyList<StatusSlot> statuses, uint health, uint mana, byte shield)
    {
        Health = health;
        Mana = mana;
        var now = new Dictionary<ushort, StatusSlot>();
        // Two of the same status at once (Tele-portent twice): the first in the list, as a recording of the
        // game sees it; the other shows once that one runs out.
        foreach (var s in statuses) if (s.StatusId != 0) now.TryAdd(s.StatusId, s);
        // New, or given again (its end moved by more than half a second): a list is only sent on a change,
        // so a refresh is told apart by when the status now runs out, not by the time left.
        var at = Trace.Clock().At;
        foreach (var (id, s) in now)
        {
            var ends = s.RemainingTime > 0f ? at + s.RemainingTime : float.MaxValue;
            if (!expiry.TryGetValue(id, out var was) || MathF.Abs(ends - was) > 0.5f) Trace.Status(this, s);
            expiry[id] = ends;
        }
        foreach (var id in expiry.Keys.Where(k => !now.ContainsKey(k)).ToList()) { expiry.Remove(id); Trace.StatusOff(this, id); }
        Statuses.Clear();
        foreach (var kv in now) Statuses[kv.Key] = kv.Value;
    }

    public ushort GetTetherId(byte slot) => slot < tethers.Length ? tethers[slot] : (ushort)0;
    public void Despawn() { Exists = false; Trace.Gone(this); }
    public string DescribeDrawState() => "";
    public string DescribeActionTimeline() => "";
    public string DescribeTimelineSlotIds() => "";
    public string DescribeModelSlots() => "";
}

public sealed class FakeBattleCharas : IBattleCharas
{
    private uint nextEntity = 0x40000001;
    private int nextSlot;
    public readonly List<FakeChara> All = [];
    public IBattleCharaProxy LocalPlayer { get; }

    public FakeBattleCharas()
    {
        var p = new FakeChara { Slot = -1, EntityId = 0x10000001, Name = "Player", ClassJob = 19, IsLocal = true, IsParty = true };
        LocalPlayer = p;
        Register(p);
    }

    private void Register(FakeChara c)
    {
        All.Add(c);
        FakeChara.ByEntity[c.EntityId] = c;
        FakeChara.ByObject[c.EntityId] = c;
    }

    public IBattleCharaProxy? SpawnBattleNpcFromPacket(EnemySpawnConfig config, Placement placement, out uint entityId)
    {
        entityId = nextEntity++;
        var c = new FakeChara
        {
            Slot = nextSlot++, EntityId = entityId, BaseId = config.BNpcBaseId, Name = Natives.Data.BNpcName(config.NameId) ?? $"bnpc {config.BNpcBaseId}",
            Unseen = config.Visibility == SpawnVisibility.HiddenUntilPopIn || ((config.DisplayFlags ?? 0) & 0x20) != 0,
            Helper = config.Visibility == SpawnVisibility.InvisibleHelper, Position = placement.Position, Rotation = placement.Rotation,
            TargetableStatus = (byte)(config.Targetable ? 1 : 0),
            // The game's own hitbox: the model's radius at the BNpc's scale (Kefka: 2 x 3 = 6 yalms).
            HitboxRadius = Natives.Data.BNpcBase(config.BNpcBaseId) is { } b
                && Natives.Data.ModelChara(config.ModelCharaId != 0 ? config.ModelCharaId : b.ModelChara) is { Radius: > 0f } m ? m.Radius * MathF.Max(0.1f, b.Scale) * Program.HitboxScale : 0.5f,
        };
        Register(c);
        Trace.Spawned(c);
        return c;
    }

    public IBattleCharaProxy? SpawnDoppel(PartyMemberPreset preset, byte level, Placement placement, out uint entityId)
    {
        entityId = nextEntity++;
        var c = new FakeChara { Slot = nextSlot++, EntityId = entityId, Name = preset.Name, ClassJob = preset.ClassJob, IsParty = true, Position = placement.Position, Rotation = placement.Rotation };
        Register(c);
        return c;
    }

    public bool IsInCharacterManager(uint entityId) => FakeChara.ByEntity.TryGetValue(entityId, out var c) && c.Exists;
    public void ReleaseSlot(int slot) { }
}

public sealed class FakeEventObject(uint id, uint entity, Vector3 pos, float rot) : IEventObjectProxy
{
    public int Slot => 0;
    public uint EntityId => entity;
    public uint ObjectId => id;
    public Vector3 Position => pos;
    public float Rotation => rot;
    public void ActorControl(uint category, uint a1 = 0, uint a2 = 0, uint a3 = 0, uint a4 = 0, uint a5 = 0, uint a6 = 0, uint a7 = 0, uint a8 = 0)
        => Trace.ObjectControl(this, category, a1, a2, a3, a4);
    public void Despawn() => Trace.ObjectGone(this);
}

public sealed class FakeEventObjects : IEventObjects
{
    private uint next = 0x50000001;
    public IEventObjectProxy? Spawn(EventObjectSpawnConfig config, Placement placement)
    {
        var o = new FakeEventObject(config.EObjId, next++, placement.Position, placement.Rotation);
        Trace.Object(o);
        return o;
    }
}

public sealed class FakeWaymarks : IWaymarks
{
    public bool Place(IReadOnlyList<(AnoMech.Core.Game.WaymarkSlot Slot, Vector3 Position)> markers)
    {
        Trace.Waymarks = markers.Select(m => new[] { (float)(int)m.Slot, m.Position.X, m.Position.Z }).ToList();
        return true;
    }
    public void ClearAll() { }
}

public sealed class FakeMapEffects : IMapEffects
{
    public bool Loaded { get; set; } = true;
    // What shows now: a slot whose last state is not 4 (nothing).
    public static readonly System.Collections.Generic.Dictionary<byte, uint> Showing = new();
    public bool Apply(uint packetFlags, byte index)
    {
        Trace.Map(index, packetFlags);
        if ((packetFlags & 0xFFFF) == 4) Showing.Remove(index); else Showing[index] = packetFlags;
        return true;
    }
    public bool ApplySnapshot(ReadOnlySpan<ushort> states, bool zoneIn) { Showing.Clear(); return true; }  // every slot, put to rest
    public void LogAllSlots(string label) { }
    public void Dispose() { }
}

public sealed class FakeZone : IZoneControl
{
    public bool Active;
    public bool IsInInn() => true;
    public string? StartBlockedReason(out string? settling) { settling = null; return null; }
    public void EndSpeedBuffs() { }
    public bool IsActive => Active;
    public bool IsReady(bool mapEffects) => Active;
    public void TickGuard() { }
    public bool Enter(uint territoryId, Vector3 playerSpawn)
    {
        Active = true;
        if (Natives.BattleCharas.LocalPlayer is FakeChara p) p.Position = playerSpawn;
        return true;
    }
    public void Revert() => Active = false;
    public void ApplyWeather(byte weatherId) { }
    public void SetWeather(byte weatherId, float transition = 0.5f) { }
    public void TickWeather() { }
    public bool InjectIncomingPacket(uint sourceEntityId, ushort opcode, ReadOnlySpan<byte> body, string what)
    {
        Trace.Packet(sourceEntityId, what);
        return true;
    }
    public void HoldSendFirewall(bool hold) { }
    public uint MaxActionEffectCounter => 0;
    public void Dispose() { }
}

// The local player, walked by the sim's own orders (DebugBotControl) the way a headless client would.
public sealed class FakeInput : ILocalPlayerInput
{
    private Vector2? steer;
    private float speed;
#pragma warning disable CS0067
    public event Action<ActionType, uint, ulong>? ActionExecuted;
#pragma warning restore CS0067
    public bool MovementInputActive => steer != null;
    public bool IsJumping => false;
    public bool IsAutoAttacking => false;
    public bool PollActionUsed() => false;
    public bool PollCancelCast() => false;
    public IReadOnlyCollection<(uint ActionId, ActionType Type)> RecentActions => [];
    public void Steer(Vector2? direction, float speed) { steer = direction; this.speed = speed; }
    public Func<uint, uint?>? AdjustActionId { get; set; }
    public Func<ActionType, uint, int?>? AdjustCastTime { get; set; }
    public Func<ActionType, uint, bool, uint?>? AdjustActionStatus { get; set; }
    public void Tick(float dt)
    {
        if (steer is not { } d || d.LengthSquared() < 1e-6f || Natives.BattleCharas.LocalPlayer is not FakeChara p) return;
        var n = Vector2.Normalize(d);
        p.Position += new Vector3(n.X, 0f, n.Y) * speed * dt;
        p.Rotation = MathF.Atan2(n.X, n.Y);
    }
    public void Dispose() { }
}
