using System.Collections.Generic;
using System.Numerics;

namespace Gauntlet.Engine;

// A party member as the engine sees one. Positions are world coordinates, rotations the game's own
// radians (0 = south, pi/2 = east). Hosts hand out fresh snapshots from Party().
public sealed class Actor
{
    // T1 T2 H1 H2 D1 D2 D3 D4.
    public string Slot = "";
    public string Name = "";
    public Vector3 Position;
    public float Rotation;
    public bool Alive = true;
    public bool IsLocal;
    // Whatever the host needs to find the character again (a SimCharacter, an entity id).
    public object? Handle;
}

// What the engine needs from the world it plays in. Two hosts exist: the inn sim (everything is
// simulated, deaths and statuses are the sim's) and a real duty (visuals plus consequences on the
// local player only; nothing is sent to the server).
public interface IMechanicHost
{
    IReadOnlyList<Actor> Party();
    // dataId 0 = the fight's boss. Null when it isn't there.
    (Vector3 Position, float Rotation)? Entity(uint dataId);
    int Random(int maxExclusive);
    // The seat the boss is attacking right now ("MT" in a mechanic's player list), if any.
    string? AggroSlot();

    // A ground telegraph. follow: stick to that party slot until it expires.
    void Omen(string path, Vector3 position, float rotation, Vector3 scale, float seconds, string? followSlot);
    void Vfx(string path, Vector3 position, float rotation, float scale, float seconds);
    void Lockon(Actor actor, uint lockonId);
    // The hit itself: the action's animation at the spot, and what it takes off each of those it
    // caught (a share of their maximum health; 0 = only shown as hit).
    void Strike(int actionId, Vector3 position, float rotation, bool fromBoss, IReadOnlyList<(Actor Actor, float DamagePercent)> caught, string cause, double points = 0);
    // Returns a handle for RemoveObject (0 = nothing spawned).
    int SpawnObject(uint objectId, Vector3 position, float seconds);
    void RemoveObject(int handle);

    // Gets whatever the host plays effects from ready before the fight starts.
    void WarmUp(int count) { }

    // A helper put on a spot and turned ahead of a hit from there (see Strike), so its effect points right.
    void Aim(System.Numerics.Vector3 position, float rotation) { }
    void Chaser(uint baseId, uint nameId, uint layoutId, string targetSlot, float seconds);
    // Whether the chaser sent at this player has touched them.
    bool ChaserReached(string targetSlot);
    // Who it touched: its own player, or someone who got in the way.
    string? ChaserTouched(string targetSlot);
    void BossCast(uint actionId, float seconds);
    void Tether(Actor a, Actor? b, int tetherId, float seconds);

    bool HasStatus(Actor actor, uint statusId);
    // instance: a second (third…) copy of the same status held at once, each with its own timer, as the
    // game does with Tele-portent; 0 is the usual one, given again on a reapply.
    void ApplyStatus(Actor actor, uint statusId, uint param, float seconds, string source, int instance = 0);
    void RemoveStatus(Actor actor, uint statusId);
    void Kill(Actor actor, string cause);
    void Knockback(Actor actor, Vector3 from, float distance);
    void Announce(string text);
}
