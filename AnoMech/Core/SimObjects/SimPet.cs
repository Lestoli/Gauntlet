using System.Numerics;
using AnoMech.Core.Game;
using AnoMech.Core.Game.Motion;
using AnoMech.Core.Game.Geometry;
using AnoMech.Core.Native.Interfaces;

namespace AnoMech.Core.SimObjects;

// A party member's pet (Eos, Seraph, Carbuncle), spawned as the server spawns one: a BattleNpc of sub-kind Pet that
// names its owner. It trails its owner about and does nothing by itself; PetHandler says when it is out.
public sealed class SimPet : SimNpc
{
    private const float Trail = 1.6f, Leash = 3.2f, LostAt = 35f, Speed = 7.2f;

    // The flags of a pet's own spawn packet, without the one that keeps it hidden until its pop-in.
    private const uint DisplayFlags = 0x40008;

    private readonly SimCharacter owner;
    public uint BaseId { get; }

    private SimPet(IBattleCharaProxy proxy, SimCharacter owner, uint baseId, SimWorld world)
        : base(proxy, world.Coordinates, self => new SimulatedMotion(() => self.Proxy, world.Coordinates, self.ActorControl, ObstacleField.Empty, null, npc: true))
    {
        this.owner = owner;
        BaseId = baseId;
    }

    internal static SimPet? Spawn(SimCharacter owner, uint baseId, uint nameId, byte petRow, SimWorld world)
    {
        if (owner.Proxy is not { Exists: true } body) return null;
        var config = new EnemySpawnConfig(BNpcBaseId: baseId, NameId: nameId, Level: 100, EnemyList: EnemyListMode.Never, Engaged: false,
            IsHostile: false, DisplayFlags: DisplayFlags, OwnerId: body.EntityId, PetRow: petRow, Placement: new Placement(Beside(owner), owner.Rotation));
        if (Natives.BattleCharas.SpawnBattleNpcFromPacket(config, world.Coordinates.ToGlobal(config.Placement), out var entityId) is not { } chara) return null;
        var pet = new SimPet(chara, owner, baseId, world);
        pet.BeginPacketSpawn(entityId, config.Placement);
        return pet;
    }

    public override void Tick(float deltaSeconds)
    {
        base.Tick(deltaSeconds);
        if (PacketSpawnPending || !IsActive) return;
        var apart = Vector3.Distance(Position, owner.Position);
        if (apart > LostAt) Motion.SetPosition(Beside(owner));
        else if (apart > Leash) Motion.MoveTo(Beside(owner), Speed, owner.Rotation);
    }

    private static Vector3 Beside(SimCharacter owner)
    {
        var angle = owner.Rotation + 2.5f;   // behind, to one side
        return owner.Position + new Vector3(System.MathF.Sin(angle), 0f, System.MathF.Cos(angle)) * Trail;
    }
}
