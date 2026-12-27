using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Numerics;
using System.Text.RegularExpressions;
using AnoMech;
using AnoMech.Core.EnemyActions;
using AnoMech.Core.Game;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using Gauntlet.Engine;
using Gauntlet.Model;
using Newtonsoft.Json;

namespace Gauntlet.Sim.Scripts;

// A fight played back from a recording of the real one (Live.DutyRecorder's file, turned into timed
// events by gen/rec2fight.py). Nothing here is written by hand for a particular fight: every cast,
// action, status, head marker, tether, map effect, actor control and model state goes out when and
// where the recording has it, from an actor of the recorded kind.
//
// What the recording cannot say is taken from the game's own data when the fight runs:
//   - an action's reach and shape: the Action sheet's cast type, range and width, and its telegraph's
//     name for a cone's angle. Who it catches is then decided by where everyone stands, so a
//     mechanic has to be dodged; the setting ReplayHitsAsRecorded hits the recorded seats instead.
//   - its damage: the converter's estimate from the health it was seen to take (see rec2fight.py).
// Bots are not walked along the recorded players' paths: they pick their own spots from what is
// about to land (Plan), taking the part their seat plays in it from who the recording had it hit.
public sealed class ReplayScript : IFightScript
{
    public sealed class ActorInfo { public uint Base; public string Name = ""; public bool Hidden; public float HpMillions; public float Radius; public bool Add;
        // A second boss, fought beside the first: the second light party and its tank are on it.
        public bool Pair;
        // Has to be down too before the stretch is over.
        public bool Both;
        // What it casts, for so long, once it is the last of them (Chaos and Exdeath: ten seconds to finish the other too).
        public uint Alone; public float AloneFor;
        // How it is dressed: its size row, what it is spawned with ([status, what comes with it]) and which parts show.
        public byte Scale;
        // Whose shape it takes ("U3": whoever that clone was bound to).
        public string? Copies;
        public uint[][] Wears = [];
        // One that is dressed as a person is: what is in its hand, and what it has on.
        public ulong Hand;
        public uint[] Dress = [];
        public int Parts = -1; }

    public sealed class ActionInfo
    {
        public string Name = "";
        public float Percent, TankPercent, Angle, Far, Near;
        // What it does before anyone's defence (a shared hit's is the whole of it); without one, whatever Percent
        // of a damage dealer's and TankPercent of a tank's health comes to.
        public float Base;
        public int Most;
        public bool Auto;
        // Hand corrections, where the sheet's shape is not the real one.
        public string Kind = "";            // none, single, circle, donut, cone, rect, cross
        public string Centre = "";          // caster, target, aimed
        public float Radius, Inner, HalfAngle, HalfWidth, Length;
        public bool Split, AimFirst;
        // Shared by fewer than this many: each of them has this debuff from it, and a second one is death.
        public int Need; public uint Short;
        // Death to whoever has one of these on (Bane) or has none of these (Only); and what it takes off those it hits (Purge).
        public uint[] Bane = [], Only = [], Purge = [];
        // Death to everyone if it hits someone with one of these on (Wreck); what it takes one of from each it hits; whom it kills by who they are.
        public uint[] Wreck = []; public uint Takes; public string[] Kills = [];
        // Death to those it hits if the two bosses' health is further apart than this share of the whole (0: no matter).
        public float Apart;
        // Cast facing the party ("toward", the middle of where they stand) or turned from them ("away").
        public string Bait = "";
        // The caster lands where it hit (a copy jumping onto a player).
        public bool Lands;
        // A cleave out of the caster's back: it faces one way and hits the other.
        public bool Behind;
        // A cleave to one side: its middle is this far (compass degrees) round from whoever it is aimed at.
        public float Skew;
        // Centred on its marked player but never hitting them (Double-trouble Trap): only those beside them.
        public bool Spares;
        // Hurts but never kills (a gaze that only punishes looking with a status, say).
        public bool NeverKills;
        // A gaze: kills whoever is looking at where it comes from ("away": look away), or whoever is not ("toward").
        public string Gaze = "";
        // A hit split with others (Split) that one role shares: "tanks" (Ultimate Embrace), so the other tank
        // stands in it with the marked one.
        public string Share = "";
        // Goes on whoever is nearest and farthest (Ranged), and the tanks take both (Wings of Destruction's
        // busters): the main tank close in front, the other far out the same way, everyone else behind.
        public bool TankBait;
        // A follow-up hit that goes on whoever the named action was cast at (Revolting Ruin III's second
        // cleave lands on the tank who took the first, not on whoever has the boss's attention by then).
        public uint SameTargetAs;
        // Cast at the main tank with another hit to follow on whoever is second in aggro: the other tank
        // provokes during it, so the same tank takes both.
        public bool Voke;
        // Leaves its tank unable to take the next one (Death Sentence): the other tank provokes as soon as it has landed.
        public bool SwapAfter;
        // Weaker the further from its middle: Percent on the spot, down to FarPercent from Falloff yalms out.
        public float Falloff, FarPercent;
        // What it does to those who stand where they should.
        public float Meant => Falloff > 0f ? Base * FarPercent / MathF.Max(1f, Percent) : Base;
        // Drops everyone it hits to a single point of health (Earthquake).
        public bool ToOne;
        // Shares the health of the bosses fought side by side out evenly between them (Aetherlink).
        public bool Evens;
        // Puts everyone back to full health instead (Phoenix's Flames of Rebirth).
        public bool Fills;
        // Kills whoever is not at full health (White Hole); bots only need to be well up.
        public bool NeedsFull;
    }

    // A debuff that spreads by its own rules, whoever has it: it goes off (or kills) as it runs out, passes to those
    // it hits or touches, and leaves something that keeps it from being caught again.
    public sealed class Bug
    {
        public uint Status, Action;         // what it is; what goes off at its holder as it runs out (0: nothing)
        public float Seconds = 8f;          // how long a copy caught from another lasts
        public float Radius;                // of what goes off
        public bool Passes;                 // to everyone that hits
        public float Touch;                 // to anyone this near its holder
        public float Linger;                // ...who stays there this long (0: at once)
        public uint Ward;                   // left on its holder as it runs out, and keeps the next one off...
        public float WardSeconds = 60f;
        public bool WardOnce;               // ...but only one of them
        public string Why = "";
        public string Dies = "";            // as it runs out: "holder", "near" (all it hits but the holder), "all"
        public uint[] Cures = [];           // taken off whoever its blast hits
        public uint Lifts;                  // taken off its holder as it runs out
        public uint[] From = [];            // attacks that hand it to whoever they hit
        public uint[] Not = [];             // not caught by anyone with one of these on (one decree nisi at a time)...
        public float Clash;                 // ...and the two of them die if they come this near each other
    }

    // Heads that fly half round the room and go off on the first two they touch: that blast is deadly to anyone without
    // the debuff Takes, which it takes off; it leaves a pool that takes the debuff Cures off the first to step in it.
    public sealed class HeadInfo
    {
        public float Radius = 12.6f, From = 0.1526f, Speed = 0.237f;    // where it flies: how far out, from what angle, how fast
        public float Blast = 12f, First = 2f, Next = 1f, Wait = 2f;     // how near it has to come, the first time and after
        public uint Action, Gone, Wipe;                                 // its blast; as it leaves; as it does not get to
        public uint Takes, Cures;
        public uint Pool, PoolEvent;
        public float PoolAfter = 0.9f, PoolStays = 17.8f, PoolReach = 1f;
    }

    public sealed class Event
    {
        public Event Copy() => (Event)MemberwiseClone();
        public float t;
        // A written fight's "where": the seat whose spot (now) this goes on, instead of x,z.
        public string? at;
        // An arrow dropped by a player: its way relative to the player's facing (0 ahead, 1 behind,
        // 2 right, 3 left), snapped to the nearest cardinal as the game does.
        public int? rel;
        public string k = "";
        public string? a, b, on, who, seat, n, sheet, text;
        // A debuff an attack leaves: on whoever that attack (its id) really caught, not whoever it was meant for.
        public uint via;
        // Goes out the way this seat is facing, if a real player has it (a bot faces as it is written); or, of a floor in two
        // colours, off under whichever this seat stands on.
        public string? own, under;
        public float x, z, f, s, d;
        public float? ax, az, y;
        public float od;
        public uint lay, ev;
        // The piece of the arena an object stands for (its shared group), where the duty names it by that.
        public uint gim;
        public int tl, tgt, rot;
        public bool tg, hid, boss, v, list;
        public uint id, val, par, df;
        // Meant for one person, or for those who share it (a line, a spread, a stack, a tower): whoever takes one
        // takes ten times as much from another in the same moment, or for vuln seconds after.
        public bool one;
        // Turned this far (compass degrees) from the attack it is "like".
        public float spin;
        public float vuln;
        public int i, c, model;
        // A status event's copy number: a second copy of a status held at once, with its own timer.
        public int inst;
        public int? deal;
        public int[]? anim;
        public long[]? p;
        public string[]? hits;
        public object[][]? gives;
        // Where an attack was aimed is remembered under this name as it goes off, and one that names it with
        // "like" goes off the same way from the same spot (a cone that comes again where the last one went).
        public string? keep, like;
        // Dangerous floor ("zone", until "unzone" or d seconds): n its shape (circle, donut, rect, outrect: all but
        // the rect), s its radius or half-width, l its length each way or the donut's hole, v if it kills.
        public float l;
        // Goes with whoever ends up holding something (a clone's tether, a tower): the seat it names is changed to theirs
        // the moment that is settled ("lock", "bind", a tower's "take").
        public string? link, take;
        // Only if what this clone's player did was this ("U3:slam"); its other self waits as an "off" event.
        public string? when;
        // Deadly to anyone it catches with this debuff.
        public uint bane;
        // Throws whoever it catches this far from its middle.
        public float push;
        // On whoever is nearest or furthest from its caster, not counting "who" ("near", "far"); "west", "east": the
        // nearest on that side of it.
        public string? pick;
        // Left on the one it is aimed at alone, not on those who share it.
        public uint front;
        public float frontFor;
        // The mechanic this belongs to (Variant.Ends): one that has started is played to its end before a phase change.
        public string? g;
    }

    // Moving with this on burns, once a second.
    public sealed class StillInfo { public uint Status; public float Percent = 60f; public string Why = "moved"; }

    // One stretch of one recorded pull. A fight is cut where everything on the field is replaced at
    // once (a phase change), and each stretch has as many versions as there are pulls that got
    // through it cleanly: every run draws one per stretch.
    // Where the boss's health moves a stretch on: at this share of it the fight goes to At, once every mechanic
    // that has started is over; those not started by then never come. The clock getting to At does the same.
    public sealed class PushInfo { public float Hp, At; }

    public sealed class Variant
    {
        public List<PushInfo> Pushes = [];
        // From here on its bots go as a loose strat's do (StratInfo.Loose), in a fight whose others do not.
        public float? Loose;
        // When each mechanic (Event.g) is over.
        public Dictionary<string, float> Ends = new();
        public Variant Copy() => (Variant)MemberwiseClone();
        public string Source = "";
        public string? Boss;
        public float End, Length;
        // The stretch's boss lost this much health (millions) in it, and was killed in it.
        public float BossLost;
        public bool Killed;
        public Dictionary<string, ActorInfo> Actors = new();
        public List<Event> Events = [];
    }

    // Radius, Square: this stretch's own room, where they are not all the same (Dragonsong's Reprise).
    public sealed class Segment { public string Name = ""; public float Start; public List<Variant> Variants = []; public float Radius; public bool Square; }

    // An attack that has to be taken several times (a black hole's beam): each hit moves its target one status
    // on, and the one after the last takes the crust off - or kills, with no crust left to take.
    public sealed class BeamInfo { public uint[] Stacks = []; public uint Crust; public uint[] Clears = []; }

    public sealed class DealRule { public string Rule = ""; public string Source = ""; }

    // A debuff that kills its holder (All: everyone) when it runs out, unless it has been taken off by then.
    public sealed class FatalInfo
    {
        public bool All; public string Why = "";
        // Deadly only to those who were hit by something while they had it ("spared"), or only to those who were not ("struck").
        public string? If;
    }
    // Two debuffs that are gone when a holder of each touches (A with B; Same: only those with as long left on them, a pair),
    // or one that an enemy (Spark: its base) takes off by touching. Action goes off as they do, on everyone.
    // or one that is handed over whole (B and Spark 0): its old holder has Leaves for a while, and cannot be given it back.
    public sealed class ContactInfo { public uint A, B, Spark, Action, Leaves; public float Seconds = 12f; public float Touch = 1.2f; public bool Same; }
    public sealed class PileInfo { public int Limit; public string Why = ""; }

    // Two colours, one or the other on everybody: someone with each touching trades them, and neither can again for a while.
    public sealed class Trade
    {
        public uint A, B, Lock;
        public float Touch = 1f, Seconds = 3f;
        public uint LineA, LineB;           // the tether each comes with, and to whom
        public string ToA = "", ToB = "";
    }

    public sealed class File
    {
        public string Key = "";
        // A fight written as a script (no recorded hits to replay).
        public bool Written;
        public float[] Center = [100f, 100f];
        public float End;
        public List<Segment> Segments = [];
        public Dictionary<string, ActionInfo> Actions = new();
        public List<Bug> Bugs = [];
        public Trade? Trade;
        // Debuffs that pile up one at a time ("via"), and how many are too many: the whole party goes.
        public Dictionary<string, PileInfo> Piles = new();
        public Dictionary<string, FatalInfo> Fatal = new();
        public List<ContactInfo> Contacts = [];
        public HeadInfo? Heads;
        public StillInfo? Still;
        // Debuffs that kill as they run out ("expire") unless a healer takes them off: a bot healer sees to one each.
        public uint[] Cleanse = [];
        // Shut away with one of these on (a gaol): what lands around them does not reach them, only what is meant for them.
        public uint[] Shelter = [];
        // "status:4192" -> handed to the N nearest to (or farthest from) an actor, "Chaos#4C34".
        public Dictionary<string, DealRule> Rules = new();
        // Enemy base id (hex) -> the status a player must hold to hurt it.
        public Dictionary<string, ushort> Gates = new();
        // Boss health is multiplied by this: a fight synced below the level the simulator plays at.
        public float HpScale = 1f;
        // Arena object (EObj id) -> the status anyone standing in it has (a neurolink).
        public Dictionary<string, AuraInfo> Auras = new();
        // Action id -> the groups its targets are drawn from at random, as many from each as the
        // recording had (the statue's beams: two supports and two damage dealers).
        public Dictionary<string, string[][]> Picks = new();
        // Action id -> a tower: how many must stand in it, and what everyone takes when too few do.
        public Dictionary<string, SoakInfo> Soaks = new();
        // Actions that throw everyone they catch, other than the one they are aimed at, off the arena.
        public List<uint> KnockOff = [];
        // Action id -> arena objects (EObj ids) it sets off, wiping the party, when it lands on one.
        public Dictionary<string, uint[]> Detonate = new();
        public Dictionary<string, KnockInfo> Knockbacks = new();
        public Dictionary<string, BeamInfo> Beams = new();
        // Action id -> the status its target holds (whoever has it now is who it goes off on).
        public Dictionary<string, uint> Holders = new();
        public Dictionary<string, PuddleInfo> Puddles = new();
        public Dictionary<string, TeleInfo> Teleporters = new();
        // Tether ids anyone can take by walking through the tether.
        public List<uint> Grab = [];
        public MarkerInfo? Markers;
        // Enemy base id (hex) -> how close it can be walked before it bites (a black hole): a hit and Damage Down,
        // once it has had a moment to form.
        public Dictionary<string, float> Deadly = new();
        // An attack that leaves something where it hit (a beam leaving a tower): attack id -> the action
        // the left thing casts. Those casters are put where this run's targets stood when it hit.
        public Dictionary<string, uint> LeavesOn = new();
        // A coin the game tosses each pull (Kefka's left or right hand): which cast comes, and what it brings.
        public List<CoinInfo> Coins = [];
        public StratInfo? Strat;
        // Action id -> whom each of a burst of its casts goes to, in order: "near" or "far" from the
        // boss or the caster (Wings of Destruction: the nearest and the farthest; the crystals: the two nearest).
        public Dictionary<string, RangeInfo> Ranged = new();
        // The room is a square, ArenaRadius from the middle to each side.
        public bool Square;
        // How far south the party starts; where each seat stands with nothing to do (x, z from the middle), for a
        // boss that isn't one to stand round (off the arena, or half its size).
        public float StartZ;
        public Dictionary<string, float[]> Homes = new();
    }

    // Shuffle: who of those picked gets which hit is random (Future's End: Kefka's own jump is on any of the
    // four nearest, the copies' on the rest).
    public sealed class RangeInfo { public string From = "boss"; public string[] Order = []; public uint[] With = []; public bool Shuffle; }

    // Where the bots go for a fight's mechanics, as the party plays them.
    public sealed class StratInfo
    {
        // Bots with a spot to be at later still dodge what lands before they set off for it.
        public bool Loose;
        // While one of these is coming, supports keep to the west half and damage dealers to the east.
        public List<uint> Sides = [];
        // Puddle droppers to the wall: the first set on the cardinals, the second on the intercardinals;
        // rocks to the wall spots the puddles don't use; everyone else to the middle.
        public uint Puddle, Rock;
        public float Wall = 18f;
        // The way a boss with no tank to hold it for anything faces as the fight starts (compass degrees), so its
        // tanks stand on that side; a "front" event changes it.
        public float? Front;
        // Each seat's waymark colour (0 red: A north / 1 north-east, 1 yellow: B east / 2 south-east,
        // 2 blue: C south / 3 south-west, 3 purple: D west / 4 north-west). Partners share a colour.
        public Dictionary<string, int> Colors = new();
        // Rocks of the second set stand this far out on their colour's cardinal, inside the puddles.
        public float RockIn = 8f;
        // Double-trouble Trap: its target at max melee (supports west, damage dealers east), its half just
        // inside them toward the boss, so the knockback throws them across.
        public uint Trap;
        public float TrapOut = 3f, TrapIn = 1.5f;
        // Attacks that go to whoever is nearest their caster: these seats stand at the caster to take them.
        public List<uint> Bait = [];
        public LineInfo? Line;
        // The way the main tank holds the boss facing (compass degrees, 0 north); null to hold it wherever it faces.
        public float? TankFacing;
        public string[] Baiters = [];
    }

    // Lasts: a burn that goes on this long after stepping out (0: only while standing in it). Tick: the share of health
    // it takes every three seconds. Also: a second status with it (heavy, in an Earth Shaker's puddle).
    public sealed class AuraInfo { public ushort Status; public float Radius = 3f; public float Lasts; public float Tick; public ushort Also; public ushort AlsoParam; }

    // Thrown back this far, from the caster or from the player it was aimed at, this long after it lands.
    // Wrong: how far it throws someone with Headwind or Tailwind who faces the wrong way (Tailwind
    // must face the source, Headwind away from it). All: it throws everyone, not only those it hits.
    // Faced: it does not move those who look at its caster.
    public sealed class KnockInfo { public float Distance = 15f; public string From = "caster"; public float Delay = 0.5f; public float Wrong; public bool All; public float Plain; public bool Faced; }

    // A puddle (several arena objects on one spot) that goes off when someone walks into it, its
    // damage shared by everyone standing in it.
    // Alone: it only gets whoever is on it (a twister catching who stood still), Arm seconds after it is dropped.
    public sealed class PuddleInfo { public float Radius = 2f; public uint Action; public float Total = 200f; public float Merge = 2.5f; public float Everyone = 90f; public uint Blowup; public bool Alone; public float Arm = 3f; }

    // An arrow on the floor: stepping on it carries you this far the way it points.
    public sealed class TeleInfo { public float Distance = 6f; public float Grace = 0f; public float Reach = 1.2f; }

    // Markers a tower hands out (Forsaken): each soaker's marker goes off where they stand and they
    // get a new one, from the odd or the even set's handout.
    public sealed class MarkerInfo
    {
        public Dictionary<string, string> Statuses = new();
        public Dictionary<string, uint> Icons = new();
        public Dictionary<string, uint> Fire = new();
        public uint Tower;
        public string[] Odd = [];
        public string[] Even = [];
        // The script hands the markers out (as statuses); the simulator only fires them.
        public bool Scripted;
        // A status of stacks that each tower soaked takes one off (Spell's Trouble).
        public uint Stacks;
        // What a shape leaves on each it hit (a short vulnerability), and for how long.
        public uint LeavesStatus;
        public float LeavesSeconds;
    }

    // A: the cast that brings ACast's hit, one on a single player that the party shares (a stack).
    // B: the cast that brings one hit per group (one per role), each on someone in that group.
    public sealed class CoinInfo { public uint A, AHit, B, BHit; public string[][] Groups = []; }
    // Assigned: the fight says which seats soak each one (the event's hits), instead of whoever is nearest.
    public sealed class SoakInfo { public bool Assigned; public int Count = 1; public int Max; public float Unsoaked = 300f; public bool Inside; public bool SameGroup; public bool InOrder; public uint Fail; }
    // A line the party forms for an attack (beams): seats west to east at these x offsets from the
    // middle, z from the middle. Formed once Before (a stack) has gone off; with a Spread due first,
    // all but Stay step Step yalms north or south, whichever is clear.
    public sealed class LineInfo
    {
        public List<uint> Ids = [];
        public string[] Order = [];
        public float[] X = [];
        public float Z;
        public float Lead = 10f;
        public List<uint> Before = [], Spread = [];
        public string[] Stay = [];
        public float Step = 6f;
        // Where each half stacks for the fire stack before the line forms (x from the middle).
        public float StackX = 8f;
        // Where each stepping seat goes for the spread (x, z from the middle; z negative is north), in order of preference.
        public Dictionary<string, float[][]> Spots = new();
    }

    public const string ResourcePrefix = "GauntletReplays.";
    // A hit nobody in any recorded pull was ever caught by: its damage is unknown, so it is made to hurt.
    private const float UnseenPercent = 150f;
    private const float HitLands = 0.7f;
    private const uint BindStatus = 2518;
    private static readonly string[] Seats = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];

    private readonly ScriptContext ctx;
    private readonly File? file;
    private readonly Dictionary<string, SimEnemy> live = new();
    private readonly Dictionary<string, float> movedAt = new();
    // Where each recorded seat's player stood (recorded seats, not the ones playing them).
    private readonly Dictionary<string, List<(float T, Vector3 Spot)>> stands = new();
    // Spawns go out a few a frame: the game drops a spawn sent in too big a burst.
    private const int SpawnsPerTick = 5;
    private readonly List<Event> toSpawn = [];
    private readonly Dictionary<string, Event> spawnOf = new();
    private readonly Dictionary<string, int> respawns = new();
    private readonly Dictionary<string, (Vector3 At, float Rotation)> respawnAt = new();
    private float sinceRetry;
    // An action aimed at a player that this run puts somewhere else than the recording: what it leaves
    // on the ground goes where it landed now.
    private readonly List<(float At, Vector3 Recorded, Vector3 Live)> aims = [];
    private readonly HashSet<(float At, Vector3 Recorded, uint Id)> aimUsed = [];
    private SimEnemy? stretchBoss;
    // A random handout under way (Picks): recorded seat -> the seat that has its part, until it ends.
    private readonly Dictionary<string, string> picked = new();
    private float pickedUntil;
    private readonly HashSet<string> pickedFor = [];
    // A hidden caster put on a player in the recording, and the seat it was put on this run.
    private readonly Dictionary<string, string> follows = new();
    private readonly Dictionary<Event, string> soakers = new();
    // An attack whose recorded target is dead this run goes to someone alive instead, as the game would pick.
    private readonly Dictionary<Event, string?> retargeted = new();
    private readonly List<(float At, string Slot, uint Status)> given = [];
    private readonly Dictionary<Event, string?> holderOf = new();
    private readonly Dictionary<string, float> objectSpawned = new();
    private readonly Dictionary<string, float> objectRotation = new();
    private readonly HashSet<string> spent = [];
    private readonly Dictionary<Event, string> dealtTo = new();
    private readonly Dictionary<string, float> carriedAt = new();
    private readonly HashSet<string> forcedPop = [];
    // When each player stepped onto each arrow: it only takes them once they have stood on it a moment.
    private readonly Dictionary<(string Arrow, string Slot), float> onArrow = new();
    private readonly Dictionary<string, (float Until, string? Chasing)> confused = new();
    private readonly Dictionary<string, (SimTether Tether, string Slot, ushort Id, float Until)> held = new();
    private readonly Dictionary<string, string> marker = new();
    private bool markersDealt;
    private int towerSet;
    private float towerAt = -99f;
    private readonly List<string> towerSoakers = [];
    // Where the targets of an attack that leaves something stood when it hit, waiting for what it leaves.
    private readonly List<(float At, uint Then, Vector3 Spot, string Slot)> leftAt = [];
    private readonly Dictionary<string, Vector3> leftOn = new();
    private readonly List<(float At, string Slot)> leftBy = [];
    // Line spots a bot may step to instead (north or south) when a spread is due.
    private readonly Dictionary<string, Vector3[]> flex = new();
    // When the spread the flex spots are for goes off.
    private float flexAt = float.MaxValue;
    private readonly Dictionary<string, Vector3> flexTaken = new();
    // Spots a bot goes straight to (its part in a mechanic), not weighed against anything else.
    private readonly HashSet<string> hard = [];
    // A spot held for something that lands at a set moment (the tank's cleave): what lands after that is
    // dodged once it has gone off, not before.
    private readonly Dictionary<string, float> heldFor = new();
    // A written fight's place for a seat until a time (an arrow box corner, a pair's spot by an arrow).
    private readonly Dictionary<string, (Vector3 At, float Until)> spots = new();
    private readonly Dictionary<string, float> trusted = new();
    private readonly HashSet<string> wary = [];
    private readonly HashSet<string> pinned = [];       // stood on whatever is burning there
    // Where each bot has set off for: once on the way to its place it keeps going, however early it gets there.
    private readonly Dictionary<string, Vector3> setOff = [];
    // Tethers a seat is to take (or give up), how far in front of their source it steps into them, and where it goes then.
    private readonly Dictionary<string, (bool Take, string[] From, float Reach, Vector3 To, float Until)> holds = new();
    // When a held spot must be reached by: the bot stays where it is until it has just time to get there.
    private readonly Dictionary<string, float> spotBy = new();
    // A shared buster's meeting point, by the hit (id and when).
    private readonly Dictionary<string, Vector3> sharedAt = new();
    // This plan's coming throws and the arrows on the floor (for keeping a throw from landing on one).
    private List<Knock> planKnocks = [];
    private List<Vector2> planArrows = [];
    private float lastPlanLog;
    // A cone or line keeps the way it was cast: the caster turns at the start of the cast and fires that way.
    private readonly Dictionary<string, (float Until, float Rotation)> castAim = new();
    private bool pushOnKill;
    // How many of the stretch's phase changes have been, how far they have moved what follows, and when the next may come.
    private int pushed;
    private float pushedBy, pushFrom;
    // For the check: a phase change moved everything from "from" on by so much; these mechanics never came, these ran on.
    public static Action<float, float, string[], string[]>? PhaseChanged;
    private float sincePlan;
    private readonly Dictionary<string, Vector3> planned = new();
    private readonly List<(float At, Action Run)> later = [];
    private readonly HashSet<uint> described = [];
    private readonly Dictionary<string, uint> names = new(StringComparer.OrdinalIgnoreCase);
    private int next, segment = -1;
    private Variant? now;
    private float last = -1f, endsAt, baseAt, skipTo, startedAt = float.MinValue, pullAt;
    private const float CountdownSeconds = 5f;
    private readonly HashSet<int> dealt = [];
    private readonly Dictionary<string, (int Handle, uint Id, Vector3 At)> objects = new();
    private readonly HashSet<(string Seat, ushort Status)> inAura = [];
    private float sinceAura;
    private readonly List<SimEnemy> gated = [];
    private bool ended;
    // Recorded seat -> the seat playing its part this stretch (shuffled within tanks, healers and damage dealers).
    private readonly Dictionary<string, string> part = new();
    // The way the tank holds the boss facing from now on (compass degrees), set by a "hold" event: a fight
    // whose boss is dragged between spots (Twintania to each neurolink) faces it a new way at each.
    private float? holdFacing, front;
    private bool Loose => file?.Strat?.Loose == true || now?.Loose is { } from && Now - baseAt >= from;
    private bool TwoBosses => now?.Actors.Values.Any(a => a.Both) == true;
    public float? RestFacing => (file is { Written: true } || TwoBosses) && (holdFacing ?? front ?? file.Strat?.Front) is { } way ? Rot(way) : null;
    // Who took something meant for one, and until when another is ten times worse (Event.one).
    private readonly Dictionary<string, float> hitAlone = new();
    private const ushort HitAloneStatus = 3414;     // Magic Vulnerability Up

    private SimHost H => ctx.Host;
    private SimWorld World => ctx.World;
    private float Now => ctx.Runner.Elapsed;
    private Vector3 Middle => ctx.Fight.Center.ToVector3();

    public ReplayScript(ScriptContext context, string key)
    {
        ctx = context;
        try
        {
            using var stream = typeof(ReplayScript).Assembly.GetManifestResourceStream(ResourcePrefix + key + ".json");
            using var packed = stream != null ? null : typeof(ReplayScript).Assembly.GetManifestResourceStream(ResourcePrefix + key + ".json.gz");
            if (stream == null && packed == null) { Log($"no recording named '{key}' is built in"); return; }
            using var reader = new StreamReader(stream ?? new System.IO.Compression.GZipStream(packed!, System.IO.Compression.CompressionMode.Decompress));
            file = JsonConvert.DeserializeObject<File>(reader.ReadToEnd());
            if (file == null) return;
            Log($"recording '{key}': {file.Segments.Count} stretches ({string.Join(", ", file.Segments.Select(g => $"{g.Variants.Count} from {g.Start:0}s"))}) to {file.End:0.0}s, {file.Actions.Count} actions");
        }
        catch (Exception e) { Log($"recording '{key}' could not be read: {e.Message}"); }
    }

    private static void Log(string text) => AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] replay: {text}");

    // ---- coordinates: the recording's are the duty's own x,z and compass degrees
    private Vector3 World3(float x, float z) => new(x, Middle.Y, z);
    private Vector3 Local(float x, float z) => new(x - Middle.X, 0f, z - Middle.Z);
    private static float Rot(float degrees) => Shapes.GroundRotation(degrees);

    public void Tick(float delta)
    {
        if (file == null || ctx.Runner.Phase != 0) return;
        if (last < 0f || Now < last) Reset();
        last = Now;
        // Each stretch follows the one before when its recorded pull reached the next.
        while (segment + 1 < file.Segments.Count && (segment < 0 || Now - baseAt >= now!.Length))
        {
            var start = segment < 0 ? pullAt - skipTo : baseAt + now!.Length;
            Begin(segment + 1, start);
        }
        if (now == null) return;
        WatchTanks();
        Spread();
        if (file!.Trade != null || file.Bugs.Any(b => b.Clash > 0f) || file.Contacts.Any(c => c.Same)) { Trades(H.Party()); KeepApart(H.Party()); }
        Fatals();
        Burning();
        Washing();
        Bonds();
        Cleansing();
        Leash();
        Widen(zones.Values.Any(z => z.E.n == "islands" && z.E.v && Now >= z.From && Now < z.Until));
        Fly();
        while (next < now.Events.Count && now.Events[next].t <= Now - baseAt)
        {
            var e = now.Events[next++];
            // Starting part-way in: what happened before the start only sets the stage (who is there,
            // where, the arena and weather); no attack from before it goes off.
            if (baseAt + e.t < startedAt)
            {
                if (e.deal is { } passed) dealt.Add(passed);
                // A status handed out before the start that would still be on: on, for what is left of it.
                // Settled as it was written, if the run starts after it.
                if (e.k is "bind" or "lock" && e.link != null && e.on != null)
                {
                    owners[e.link] = e.on;
                    if (e.k == "lock" && e.n != null) { if (!carried.TryGetValue(e.on, out var does)) carried[e.on] = does = []; does.Add(e.n); }
                    continue;
                }
                if (e.k == "handon" && e.on != null)
                {
                    foreach (var one in H.Party()) if (H.HasStatus(one, e.id)) { H.RemoveStatus(one, e.id); H.ApplyStatus(one, e.val, 0, e.c, "handed on"); }
                    if (Seat(e.on) is { Alive: true } since && baseAt + e.t + e.d > startedAt + 0.5f) H.ApplyStatus(since, e.id, 0, baseAt + e.t + e.d - Now, "handed on");
                    continue;
                }
                if (e.k == "status" && baseAt + e.t + e.d > startedAt + 0.5f)
                {
                    var still = e.Copy();
                    still.d = baseAt + e.t + e.d - Now;
                    still.via = 0;
                    try { Run(still); }
                    catch (Exception x) { Log($"{e.t:0.00} status (before the start) threw: {x.Message}"); }
                    continue;
                }
                // Where the bots had been told to stand for something still to come: they still go there.
                if (e.k == "spot" && baseAt + e.t + e.d > startedAt)
                {
                    var called = e.Copy();
                    var gone = Now - (baseAt + e.t);
                    called.d = e.d - gone;
                    if (e.s > 0f) called.s = MathF.Max(0.01f, e.s - gone);
                    try { Run(called); }
                    catch (Exception x) { Log($"{e.t:0.00} spot (before the start) threw: {x.Message}"); }
                    continue;
                }
                // One with no end (Epic Hero, In Line) is on until it is taken off; the tower shapes are dealt as they go.
                if (e.k == "status" && e.d <= 0f && file.Written && file.Markers?.Statuses.ContainsKey(e.id.ToString()) != true
                    || e.k == "unstatus" && file.Written)
                {
                    try { Run(e); }
                    catch (Exception x) { Log($"{e.t:0.00} {e.k} (before the start) threw: {x.Message}"); }
                    continue;
                }
                // A tether still up: on someone, for what is left of it (once what it comes from is there).
                if (e.k == "tether" && file.Written && baseAt + e.t + e.d > startedAt + 0.5f)
                {
                    var up = e.Copy();
                    up.d = baseAt + e.t + e.d - Now - 0.6f;
                    After(0.6f, () => { try { Run(up); } catch (Exception) { } });
                    continue;
                }
                // Black hole beams already taken count: their statuses are on, or the crust off.
                if (e.k == "act" && file.Beams.TryGetValue(e.id.ToString(), out var taken))
                {
                    if (Seat(e.on) is { Alive: true, Handle: SimCharacter struck } soaker) Beam(soaker, struck, taken, 0f);
                    continue;
                }
                // The floor as it is by the start: only the last of each, not all of them at once.
                if (e.k == "map" && file.Written)
                {
                    if (now.Events.Skip(next).TakeWhile(x => baseAt + x.t < startedAt).Any(x => x.k == "map" && x.i == e.i)) continue;
                    if ((e.val & 0xFFFF) == FloorOff) continue;
                }
                // Scenery's animation states (the statues showing), once the object is there to take them.
                if (e.k == "octl")
                {
                    var shown = e;
                    After(0.6f, () => { try { Run(shown); } catch (Exception) { } });
                    continue;
                }
                // How an actor looks by the start (its model state, having warped in or out): the last of each kind.
                if (e.k == "ctl" && e.c is 62 or 63 or 407 && file.Written)
                {
                    var from = now.Events.IndexOf(e);
                    if (now.Events.Skip(from + 1).TakeWhile(x => baseAt + x.t < startedAt).Any(x => x.k == "ctl" && x.a == e.a && x.c == e.c)) continue;
                    var look = e;
                    After(0.6f, () => { try { Run(look); } catch (Exception) { } });
                    continue;
                }
                // Something that had popped in by the start is shown, once it is there.
                if (e.k == "ctl" && e.c == 36)
                {
                    var popped = e;
                    After(0.6f, () => { try { Run(popped); } catch (Exception) { } });
                    continue;
                }
                // A walk from before the start is over: it stands where it was going. (One only just due still walks.)
                if (e.k == "walk" && Now - (baseAt + e.t) > 0.5f)
                {
                    if ((e.a == null ? ctx.Boss() : Enemy(e.a) ?? ctx.Boss()) is { IsActive: true } arrived)
                        arrived.SetPosition(new Placement(Local(e.x, e.z), Rot(e.f)));
                    continue;
                }
                if (e.k is "spawn" or "gone" or "put" or "move" or "tg" or "weather" or "map" or "director" or "obj" or "unobj" or "state" or "mark" or "walk" or "zone" or "unzone")
                    try { Run(e); }
                    catch (Exception x) { Log($"{e.t:0.00} {e.k} (before the start) threw: {x.Message}"); }
                continue;
            }
            if (e.deal is { } handout && dealt.Add(handout))
                try { Deal(handout); }
                catch (Exception x) { Log($"handout {handout} threw: {x.Message}"); }
            try { Run(e); }
            catch (Exception x) { Log($"{e.t:0.00} {e.k} threw: {x.Message}"); }
        }
        for (var i = 0; i < later.Count; i++)
        {
            if (later[i].At > Now) continue;
            var run = later[i].Run;
            later.RemoveAt(i--);
            try { run(); }
            catch (Exception x) { Log($"a delayed step threw: {x.Message}"); }
        }
        FlushSpawns(SpawnsPerTick);
        Retry(delta);
        Push();
        MoveOn();
        Track();
        Landed();
        Plan(delta);
        Auras(delta);
        Zones(delta);
        WatchAdds();
        WatchBoth();
        try { Rules(); }
        catch (Exception x) { Log($"rules threw: {x.Message}"); }
        Astray();
        if (!ended && segment == file.Segments.Count - 1 && Now - baseAt >= endsAt)
        {
            ended = true;
            if (!file.Written) World.Announce($"End of the recording ({(int)endsAt / 60}:{(int)endsAt % 60:00}): this is as far as any recorded pull went.");
            ctx.End?.Invoke(true);
        }
    }

    // A pull starts as the real one does: everyone at the south edge and a five second countdown.
    private void Countdown()
    {
        var row = 0;
        foreach (var member in H.Party())
        {
            if (member.Handle is not SimCharacter c) continue;
            var x = (row++ - 3.5f) * 1.6f;
            c.TeleportTo(new Placement(new Vector3(x, 0f, file is { StartZ: > 0f } ? MathF.Min(file.StartZ, skipTo > 0f ? 8f : 99f) : skipTo > 0f ? 8f : 17f), Rot(0f)));
        }
        BotRotation.HeldUntil = pullAt;
        BotRotation.HeldClock = () => Now;
        // Out of combat until the pull (Meditation fills the chakra, as it does before a real pull).
        var pulling = pullAt;
        AnoMech.Core.UserActions.JobActions.OutOfCombat = () => Now < pulling;
        foreach (var member in H.Party())
            if (member.IsLocal && member.Handle is SimCharacter self) self.ActorControl.SetInCombat(false);
        After(CountdownSeconds, () =>
        {
            foreach (var member in H.Party())
                if (member.IsLocal && member.Handle is SimCharacter self) self.ActorControl.SetInCombat(true);
        });
        if (GameCountdown.Start(CountdownSeconds)) return;
        for (var n = (int)CountdownSeconds; n >= 1; n--)
        {
            var shown = n;
            After(CountdownSeconds - n, () => World.Announce($"Battle commencing in {shown} seconds."));
        }
        After(CountdownSeconds, () => World.Announce("Engage!"));
    }

    // The floor effects a written fight has switched on, and what switches each off. An arena loaded by id has no
    // resting state to be put back to, so one a run ended in the middle of stayed on through every run after.
    private static readonly Dictionary<byte, uint> floorOn = new();
    private static int floorStay = -1;
    private const uint FloorOff = 4;     // the state a slot rests in with nothing showing

    private void Floor(byte slot, uint value)
    {
        World.Map.AddEffect(value, slot);
        if (file is not { Written: true }) return;
        if ((value & 0xFFFF) == FloorOff) { floorOn.Remove(slot); return; }
        floorStay = World.Map.Stay;
        // How the fight itself takes this one away; failing that, the way most go (the next of its timelines but one).
        uint? off = null;
        foreach (var version in file.Segments.SelectMany(s => s.Variants))
        {
            var on = false;
            foreach (var x in version.Events)
            {
                if (x.k != "map" || x.i != slot) continue;
                if (on && (x.val & 0xFFFF) == FloorOff) { off = x.val; break; }
                on = x.val == value;
            }
            if (off != null) break;
        }
        floorOn[slot] = off ?? (value >> 16 << 2 << 16 | FloorOff);
    }

    private void FloorsOff()
    {
        // One of the simulator's own arenas is put back to its resting state by each run's start.
        if (floorStay == World.Map.Stay && GauntletCore.Store.Settings.Arena < 0)
            // (A slot the fight itself rests in something is left to the resting state each run starts with.)
            foreach (var (slot, off) in floorOn.Where(x => !GauntletCore.Store.Settings.FloorStates.ContainsKey(x.Key.ToString()))) { World.Map.AddEffect(off, slot); Log($"floor effect {slot} was left on by the last run; off ({off:X8})"); }
        floorOn.Clear();
    }

    private void Reset()
    {
        FloorsOff();
        Widen(false);
        foreach (var enemy in live.Values)
            if (enemy.IsActive && enemy != ctx.Boss()) try { enemy.Despawn(); } catch (Exception) { }
        live.Clear();
        movedAt.Clear();
        later.Clear();
        ClearObjects();
        toSpawn.Clear();
        spawnOf.Clear();
        respawns.Clear();
        respawnAt.Clear();
        aims.Clear(); aimUsed.Clear();
        aimKept.Clear(); zones.Clear(); inZone.Clear(); addsUp.Clear();
        planned.Clear();
        braced.Clear();
        tracking.Clear();
        castTarget.Clear();
        PartyHealth.JustLeft.Clear();
        pullSeed = Random.Shared.Next();
        marks.Clear();
        washing.Clear();
        stretchBoss = null;
        picked.Clear();
        pickedFor.Clear();
        pickedUntil = 0f;
        follows.Clear();
        soakers.Clear();
        retargeted.Clear();
        ClearRules();
        segment = -1;
        now = null;
        next = 0;
        baseAt = 0f;
        ended = false;
        skipTo = Math.Clamp(GauntletCore.Store.ReplayStartAt, 0f, MathF.Max(0f, file?.End - 5f ?? 0f));
        if (skipTo > 0f) Log($"starting {skipTo:0}s in");
        // A countdown either way: from the pull, or into the point the fight starts from.
        pullAt = Now + CountdownSeconds;
        startedAt = pullAt - 0.01f;
        Countdown();
        dealt.Clear();
        gated.Clear();
        BotRotation.ExtraUpcoming = Upcoming;
        swap = default;
        planHolder = "";
        planState = -1;
        replan = false;
        BotRotation.TargetFor = TargetFor;
        BotRotation.Hold = Holding;
    }

    private void Begin(int index, float start)
    {
        var old = live.Values.Where(e => e.IsActive).Distinct().ToList();
        // Which of them were spawned as invisible helpers: one of those never stands in for a visible actor.
        var wasHidden = live.Where(kv => kv.Value.IsActive && spawnOf.TryGetValue(kv.Key, out var sp) && sp.hid).Select(kv => kv.Value).ToHashSet();
        live.Clear();
        movedAt.Clear();
        dealt.Clear();
        toSpawn.Clear();
        spawnOf.Clear();
        respawns.Clear();
        respawnAt.Clear();
        aims.Clear(); aimUsed.Clear();
        aimKept.Clear(); zones.Clear(); inZone.Clear(); addsUp.Clear();
        planned.Clear();
        stretchBoss = null;
        follows.Clear();
        soakers.Clear();
        ClearRules();
        gated.RemoveAll(g => !g.IsActive);
        fallen.Clear();
        segment = index;
        baseAt = start;
        if (file!.Segments[index] is { Radius: > 0f } room) Room(room.Radius, room.Square);
        var versions = file!.Segments[index].Variants;
        now = versions.Count == 0 ? null : versions[H.Random(versions.Count)];
        if (now != null && file.Coins.Count > 0) now = Tossed(now);
        // Who some of it goes to is settled as it is played: on a copy, so the next pull starts from the script again.
        if (now != null && (file.Trade != null || now.Events.Any(e => e.link != null || e.when != null)))
        {
            now = now.Copy();
            now.Events = now.Events.Select(e => file.Trade != null || e.link != null || e.when != null ? e.Copy() : e).ToList();
        }
        // Started past the first stretch, the run's own first boss is standing there with no stretch having
        // taken it on: it is this one's boss, or it goes like anything else left over.
        if (index > 0 && now != null && ctx.Boss() is { IsActive: true } unclaimed && !old.Contains(unclaimed) && !now.Events.Any(e => e.k == "spawn" && e.boss))
            old.Add(unclaimed);
        // Most pulls that got through this stretch killed its boss in it: killing it moves the fight on.
        pushOnKill = versions.Count > 0 && versions.Count(v => v.Killed) * 2 >= versions.Count;
        next = 0;
        pushed = 0;
        pushedBy = pushFrom = 0f;
        planState = -1;
        endsAt = now?.End ?? 0f;

        // What is on the field already stays where the next pull has the same kind of thing (the boss
        // carries on with its health); everything else the last stretch left goes.
        var kept = new HashSet<SimEnemy>();
        if (now != null)
            foreach (var e in now.Events.Where(e => e.k == "spawn" && e.t <= 0.05f && e.a != null))
            {
                if (Info(e.a) is not { } info) continue;
                var at = Local(e.x, e.z);
                var same = old.Where(o => !kept.Contains(o) && o.BNpcBaseId == info.Base).OrderBy(o => Vector3.DistanceSquared(o.Position, at)).FirstOrDefault();
                if (same == null || info.Hidden && Vector3.Distance(same.Position, at) > 3f) continue;
                if (!info.Hidden && !e.hid && wasHidden.Contains(same)) continue;
                kept.Add(same);
                live[e.a!] = same;
                // A boss carries on from where it is; only scenery is put back.
                if (Vector3.Distance(same.Position, at) > 0.5f && (info.HpMillions <= 0f && same != ctx.Boss() || file.Written && baseAt + e.t < startedAt))
                    same.SetPosition(new Placement(at, Rot(e.f)));
                same.SetTargetable(e.tg);
            }
        foreach (var enemy in old.Where(o => !kept.Contains(o)))
            try { enemy.Despawn(); } catch (Exception) { }
        ClearObjects();

        part.Clear();
        holdFacing = front = null;
        hitAlone.Clear(); burns.Clear();
        bugs.Clear(); close.Clear(); aside.Clear(); paces.Clear(); turned.Clear(); struckBy.Clear(); washed.Clear(); handedTo.Clear(); fatal.Clear(); meeting.Clear();
        foreach (var slot in colours.Keys.ToList()) Uncolour(slot);
        stood.Clear();
        leashes.Clear(); owners.Clear(); carried.Clear(); anchors.Clear(); burnt.Clear(); cleansing.Clear();
        flying.Clear();
        pools.Clear();
        foreach (var group in new[] { new[] { "T1", "T2" }, new[] { "H1", "H2" }, new[] { "D1", "D2", "D3", "D4" } })
        {
            var order = group.ToList();
            // A written fight's strats are by seat (the BLM is D4 and plays D4's part); only recorded pulls shuffle.
            if (GauntletCore.Store.ReplayShuffleSeats && now?.Source?.StartsWith("written/") != true)
                for (var i = order.Count - 1; i > 0; i--)
                {
                    var j = H.Random(i + 1);
                    (order[i], order[j]) = (order[j], order[i]);
                }
            for (var i = 0; i < group.Length; i++) part[group[i]] = order[i];
        }
        Paths();
        if (now == null) return;
        // The last boss's tank debuff (Death Sentence) does not follow them to the next: pushed early, it would still be on
        // whoever has to open on her.
        if (index > 0 && file.Written && start >= startedAt)
            foreach (var member in H.Party())
                foreach (var id in ctx.Fight.DamageTakenByStatus.Keys.Where(k => k <= ushort.MaxValue))
                    if (member.Handle is SimCharacter c && c.HasStatus((ushort)id)) H.RemoveStatus(member, (ushort)id);
        // A stretch whose markers go off together (Forsaken's shapes): their effect helpers are made
        // now, so the first ones are in place when they fire. Only here: the arena has few spare actors.
        if (file.Markers is { } shapes && now.Events.Any(x => x.k == "status" && shapes.Statuses.ContainsKey(x.id.ToString())))
            try { H.WarmUp(8); } catch (Exception) { }
        Log($"stretch {index} ({file.Segments[index].Name}) at {start:0.0}s: pull {now.Source}, {now.Length:0}s, parts {string.Join(" ", part.Select(kv => $"{kv.Key}>{kv.Value}"))}");
    }

    // The stretch's boss killed: the fight moves on to the next stretch now, as the real one pushes.
    private void Push()
    {
        if (!pushOnKill || file == null || segment + 1 >= file.Segments.Count || stretchBoss == null || Now - baseAt < 3f) return;
        var training = GauntletCore.Training;
        if (!training.Armed || training.HpOf(stretchBoss.BNpcBaseId) > 0) return;
        if (now?.Actors.Values.Any(a => a.Both && training.HpOf(a.Base) > 0) == true) return;
        Log($"stretch {segment} ({file.Segments[segment].Name}): its boss is down at {Now - baseAt:0.0}s; moving on");
        Begin(segment + 1, Now);
    }

    // The boss pushed to its next phase within a stretch (Twintania's neurolinks), by its health or by the clock.
    private void MoveOn()
    {
        if (now == null || file == null || pushed >= now.Pushes.Count || Now < startedAt) return;
        var t = Now - baseAt;
        var push = now.Pushes[pushed];
        var at = push.At + pushedBy;
        if (startedAt - baseAt > at) { pushed++; return; }      // the run starts after it
        if (t < pushFrom) return;
        var training = GauntletCore.Training;
        var byHealth = training.Armed && stretchBoss != null && training.BossBaseId == stretchBoss.BNpcBaseId && training.MaxHp > 0 && training.Hp <= training.MaxHp * (double)push.Hp;
        if (!byHealth && t < at - 0.3f) return;

        var events = now.Events;
        var starts = new Dictionary<string, float>();
        foreach (var e in events)
            if (e.g != null && e.k != "spot" && (!starts.TryGetValue(e.g, out var first) || e.t < first)) starts[e.g] = e.t;
        var begun = events.Take(next).Where(e => e.g != null && e.k != "spot").Select(e => e.g!).ToHashSet();
        var never = starts.Where(s => s.Value < at && !begun.Contains(s.Key)).Select(s => s.Key).ToHashSet();
        var over = byHealth ? t + 0.3f : at;
        foreach (var g in begun) over = MathF.Max(over, now.Ends.GetValueOrDefault(g));
        // The boss is where the next phase wants it first.
        if (stretchBoss is { IsActive: true })
            foreach (var e in events.Skip(next).Where(e => e.g == null && e.k == "walk" && e.t < at))
                over = MathF.Max(over, t + Vector3.Distance(stretchBoss.Position, Local(e.x, e.z)) / MathF.Max(1f, e.s) + 0.5f);
        var by = over - at;
        pushed++;
        pushFrom = over + 3f;
        if (!byHealth && by < 0.05f) return;

        var ahead = new List<Event>();
        for (var i = next; i < events.Count; i++)
        {
            var e = events[i];
            if (e.g != null && never.Contains(e.g)) continue;
            if (e.g != null && begun.Contains(e.g)) { ahead.Add(e); continue; }
            if (e.g == null && e.t < at)
            {
                // Its own attacks go on until then; whatever else was to happen first (where it is held) happens now.
                if (e.k == "act") { if (e.t < over - 0.5f) ahead.Add(e); continue; }
                var soon = e.Copy(); soon.t = t; ahead.Add(soon);
                continue;
            }
            var moved = e.Copy(); moved.t = e.t + by; ahead.Add(moved);
        }
        // Whoever was on their way to something that will not come now is free again.
        foreach (var e in events.Take(next).Where(e => e.k == "spot" && e.who != null && e.g != null && never.Contains(e.g) && e.t + e.d > t))
        {
            var seat = Part(e.who!);
            spots.Remove(seat); spotBy.Remove(seat); trusted.Remove(seat); wary.Remove(seat); pinned.Remove(seat);
        }
        now = now.Copy();
        now.Events = [.. events.Take(next), .. ahead.OrderBy(e => e.t)];
        now.Ends = now.Ends.ToDictionary(x => x.Key, x => begun.Contains(x.Key) ? x.Value : x.Value + by);
        now.Length += by;
        now.End += by;
        endsAt = now.End;
        pushedBy += by;
        replan = true;
        PhaseChanged?.Invoke(at, by, [.. never], [.. begun]);
        Log($"phase change {pushed} at {t:0.0}s ({(byHealth ? $"{push.Hp:P0} health" : "the clock")}): goes on at {over:0.0}s, moved {by:+0.0;-0.0}s; plays out {string.Join(", ", begun.Where(g => now.Ends.GetValueOrDefault(g) > t))}; skips {string.Join(", ", never)}");
    }

    private void ClearObjects()
    {
        foreach (var (handle, _, _) in objects.Values)
            if (handle != 0) try { H.RemoveObject(handle); } catch (Exception) { }
        objects.Clear();
    }

    // Standing in a neurolink and the like: its status while inside, gone on stepping out.
    private void Auras(float delta)
    {
        if (file == null || file.Auras.Count == 0 || (sinceAura += delta) < 0.25f) return;
        sinceAura = 0f;
        foreach (var (idText, aura) in file.Auras)
        {
            if (!uint.TryParse(idText, out var id) || aura.Status == 0) continue;
            var spots = objects.Values.Where(o => o.Id == id).Select(o => o.At).ToList();
            foreach (var member in H.Party())
            {
                var inside = member.Alive && spots.Any(at => Vector2.Distance(new(at.X, at.Z), new(member.Position.X, member.Position.Z)) <= aura.Radius);
                var key = (member.Slot, aura.Status);
                if (aura.Tick > 0f) Burning(member, key, aura, inside);
                var had = inAura.Contains(key);
                if (inside == had) continue;
                if (inside) inAura.Add(key); else inAura.Remove(key);
                if (aura.Lasts > 0f) continue;
                if (inside) { H.ApplyStatus(member, aura.Status, 0, 0f, "standing in it"); if (aura.Also != 0) H.ApplyStatus(member, aura.Also, aura.AlsoParam, 0f, "standing in it"); }
                else { H.RemoveStatus(member, aura.Status); if (aura.Also != 0) H.RemoveStatus(member, aura.Also); }
            }
        }
    }

    private readonly Dictionary<(string, ushort), (float Until, float Next)> burns = new();

    // A burning puddle: it hurts every three seconds for as long as its status is on.
    private void Burning(Actor member, (string, ushort) key, AuraInfo aura, bool inside)
    {
        if (!member.Alive) { burns.Remove(key); return; }
        var lit = burns.TryGetValue(key, out var burn) && Now < burn.Until + 0.1f;
        if (inside && (!lit || aura.Lasts <= 0f || burn.Until - Now < aura.Lasts - 2.5f))
        {
            if (aura.Lasts > 0f) H.ApplyStatus(member, aura.Status, 0, aura.Lasts, "stood in it");
            burn = (Now + MathF.Max(0.3f, aura.Lasts), lit ? burn.Next : Now + 3f);
            burns[key] = burn; lit = true;
        }
        if (!lit) { burns.Remove(key); return; }
        if (Now < burn.Next) return;
        burns[key] = (burn.Until, burn.Next + 3f);
        H.Strike(7, member.Position, 0f, false, [(member, member.Slot is "T1" or "T2" ? aura.Tick * 0.6f : aura.Tick)], "standing in a puddle");
    }

    private void Paths()
    {
        stands.Clear();
        if (now == null) return;
        foreach (var e in now.Events.Where(e => e.k == "pos" && e.seat != null))
        {
            if (!stands.TryGetValue(e.seat!, out var list)) stands[e.seat!] = list = [];
            list.Add((e.t, World3(e.x, e.z)));
        }
    }

    private Vector3? RecordedSpot(string? seat, float t)
    {
        if (seat == null || !stands.TryGetValue(seat, out var list) || list.Count == 0) return null;
        var best = list[0];
        foreach (var x in list)
            if (MathF.Abs(x.T - t) < MathF.Abs(best.T - t)) best = x;
        return MathF.Abs(best.T - t) < 3f ? best.Spot : null;
    }

    // ---- a handout the game decides by where everyone stands (the four nearest Chaos): decided again
    // from where everyone is now. Whoever it falls on takes over the part of the recorded player who
    // got it, trading parts with the one who would have, so the rest of the pull carries on as recorded.
    private void Deal(int handout)
    {
        if (now == null) return;
        var items = now.Events.Where(e => e.deal == handout).GroupBy(e => (e.k, e.id)).ToList();
        var party = H.Party().Where(p => p.Handle is SimCharacter).ToList();
        var locked = new HashSet<string>();
        // A written fight's parts are by seat: it is simply handed to whoever is nearest (or farthest) now.
        if (now.Source.StartsWith("written/"))
        {
            foreach (var item in items)
            {
                if (!file!.Rules.TryGetValue($"{item.Key.k}:{item.Key.id}", out var by)) continue;
                var source = SourceAt(by.Source);
                var order = party.Where(p => p.Alive).OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(source))).Select(p => p.Slot).ToList();
                if (by.Rule == "far") order.Reverse();
                var i = 0;
                // Someone already handed the other one of the pair doesn't get this one too.
                foreach (var slot in order.Where(o => !locked.Contains(o)).Take(item.Count()).ToList()) { dealtTo[item.ElementAt(i++)] = slot; locked.Add(slot); }
                Log($"{item.Key.k} {item.Key.id} ({by.Rule} {by.Source}): {string.Join(",", order.Take(item.Count()))}");
            }
            return;
        }
        foreach (var item in items)
        {
            var kind = item.Key.k;
            if (!file!.Rules.TryGetValue($"{kind}:{item.Key.id}", out var rule)) continue;
            var recorded = item.Select(e => kind == "tether" ? e.b : e.who).Where(s => s != null).Select(s => s!).Distinct().ToList();
            var k = recorded.Count;
            if (k == 0 || k >= party.Count) continue;
            var from = SourceAt(rule.Source);
            var ranked = party.OrderBy(p => Vector2.Distance(new(p.Position.X, p.Position.Z), new(from.X, from.Z))).Select(p => p.Slot).ToList();
            var chosen = rule.Rule == "far" ? ranked.Skip(ranked.Count - k).ToList() : ranked.Take(k).ToList();
            var inverse = part.ToDictionary(kv => kv.Value, kv => kv.Key);
            foreach (var seat in chosen)
            {
                if (recorded.Contains(inverse.GetValueOrDefault(seat, seat))) continue;
                // Trade with a seat outside the chosen that plays one of the recorded parts, of the same role if there is one.
                var other = part.Values.Where(r => !chosen.Contains(r) && !locked.Contains(r) && recorded.Contains(inverse.GetValueOrDefault(r, r)))
                    .OrderBy(r => r[0] == seat[0] ? 0 : 1).FirstOrDefault();
                if (other == null) continue;
                var mine = inverse.GetValueOrDefault(seat, seat);
                var theirs = inverse.GetValueOrDefault(other, other);
                part[mine] = other;
                part[theirs] = seat;
                inverse[other] = mine;
                inverse[seat] = theirs;
                Log($"{kind} {item.Key.id} ({rule.Rule} {rule.Source}): {seat} takes the part of {theirs} from {other}");
            }
            foreach (var seat in chosen) locked.Add(seat);
        }
        Paths();
    }

    private Vector3 SourceAt(string source)
    {
        if (now == null || source == "middle") return Middle;
        var hash = source.LastIndexOf('#');
        var name = hash > 0 ? source[..hash] : source;
        var baseHex = hash > 0 ? source[(hash + 1)..] : "";
        foreach (var (key, enemy) in live)
            if (enemy.IsActive && Info(key) is { } info && info.Name.Equals(name, StringComparison.OrdinalIgnoreCase) && $"{info.Base:X}" == baseHex)
                return enemy.Position + Middle;
        return Middle;
    }

    // Bosses fought side by side: each bot attacks the one its status lets it hurt.
    // Adds beside the boss, in the order they came. Those of a kind share one pool of health.
    private readonly List<(string Key, SimEnemy Enemy, uint Base, float Hp)> addsUp = [];

    private void WatchAdds()
    {
        if (addsUp.Count == 0 || ctx.Boss() is not { } boss) return;
        var training = GauntletCore.Training;
        foreach (var kind in addsUp.Select(a => a.Base).Distinct().ToList())
        {
            var some = addsUp.Where(a => a.Base == kind).ToList();
            if (some.All(a => !a.Enemy.IsActive) || training.Armed && training.HpOf(kind) == 0)
            {
                foreach (var a in some) { if (a.Enemy.IsActive) a.Enemy.Defeat(1f); live.Remove(a.Key); spawnOf.Remove(a.Key); }
                addsUp.RemoveAll(a => a.Base == kind);
                training.DropExtra(kind, boss.BNpcBaseId);
            }
        }
    }

    // Bosses fought side by side, one of them down: it leaves the field and does nothing more, what kept half the party
    // off the other goes with it, and the other starts on the last thing it does.
    private readonly HashSet<string> fallen = [];

    private void WatchBoth()
    {
        if (!TwoBosses || now == null || file == null || Now < startedAt + 1f) return;
        var training = GauntletCore.Training;
        if (!training.Armed || !now.Actors.Any(a => a.Value.Both || a.Key == now.Boss)) return;
        var them = now.Actors.Where(a => a.Value.Both || a.Key == now.Boss).ToList();
        if (them.Any(a => training.MaxOf(a.Value.Base) == 0)) return;
        foreach (var (key, info) in them)
        {
            if (fallen.Contains(key) || training.HpOf(info.Base) > 0 || them.All(a => fallen.Contains(a.Key) || a.Key == key)) continue;
            fallen.Add(key);
            Log($"{info.Name} is down first at {Now - baseAt:0.0}s");
            if (Enemy(key) is { } down) { down.SetTargetable(false); down.PlayActionTimeline(7737); }
            foreach (var gate in file.Gates.Values)
                foreach (var p in H.Party()) H.RemoveStatus(p, gate);
            foreach (var (other, last) in them)
                if (!fallen.Contains(other) && last.Alone != 0 && last.AloneFor > 0f)
                {
                    var from = Now - baseAt;
                    var act = last.Alone;
                    After(0.2f, () => { if (now != null && training.HpOf(last.Base) > 0) Cast(new Event { t = from + 0.2f, k = "cast", a = other, id = act, s = last.AloneFor - 0.3f }); });
                    After(0.2f + last.AloneFor, () => { if (now != null && now.Actors.ContainsKey(other) && training.HpOf(last.Base) > 0) Act(new Event { t = Now - baseAt, k = "act", a = other, id = act }); });
                }
        }
    }

    // Two bosses to be finished within a moment of each other, each by its own half of the party: near the end the bots of
    // the half that is ahead wait for the other.
    private bool Holding(SimPartyNpc bot)
    {
        if (gated.Count < 2 || !TwoBosses || fallen.Count > 0 || TargetFor(bot) is not { } mine) return false;
        double Left(SimEnemy e) => GauntletCore.Training.HpOf(e.BNpcBaseId) / (double)Math.Max(1u, GauntletCore.Training.MaxOf(e.BNpcBaseId));
        var here = Left(mine);
        return here < 0.12 && gated.Any(g => g != mine && Left(g) - here > (here < 0.03 ? 0.004 : 0.015));
    }

    // How much more of its health the other one of a pair has left than the boss has.
    private static float Gap(SimEnemy twin)
    {
        var t = GauntletCore.Training;
        if (!t.Armed || t.MaxOf(twin.BNpcBaseId) == 0 || t.MaxHp == 0) return 0f;
        return (float)(t.HpOf(twin.BNpcBaseId) / (double)t.MaxOf(twin.BNpcBaseId) - t.Hp / (double)t.MaxHp);
    }

    private SimEnemy? TargetFor(SimPartyNpc bot)
    {
        // Adds first, the oldest kind first; the tank holding the boss stays on it.
        if (addsUp.FirstOrDefault(a => a.Enemy is { IsActive: true, Targetable: true } && Info(a.Key)?.Pair == true).Enemy is { } twin
            && (H.Party().FirstOrDefault(p => p.Handle == bot)?.Slot is "T1" or "T2" || !addsUp.Any(a => a.Enemy is { IsActive: true, Targetable: true } && Info(a.Key)?.Pair != true)))
        {
            var seat = H.Party().FirstOrDefault(p => p.Handle == bot)?.Slot;
            // Two whose health has to stay close: the ranged ones go over to whichever has more left.
            if (seat is "D1" or "D2" or "D3" or "D4" && file!.Actions.Values.Any(a => a.Apart > 0f) && Gap(twin) is var gap && MathF.Abs(gap) > (seat is "D3" or "D4" ? 0.006f : 0.012f)) return gap > 0f ? twin : null;
            return seat is "T2" or "H2" or "D2" or "D4" ? twin : null;
        }
        if (addsUp.Count > 0 && !(ctx.Aggro() is { } tank && H.Party().FirstOrDefault(p => p.Slot == tank)?.Handle == bot)
            && addsUp.Where(a => a.Enemy is { IsActive: true, Targetable: true } && Info(a.Key)?.Pair != true).Select(a => a.Enemy).FirstOrDefault() is { } add) return add;
        if (gated.Count < 2 || file == null) return null;
        if (fallen.Count > 0) return gated.FirstOrDefault(g => g is { IsActive: true, Targetable: true });
        foreach (var boss in gated)
            if (boss.IsActive && boss.Targetable && file.Gates.TryGetValue($"{boss.BNpcBaseId:X}", out var status) && bot.HasStatus(status))
                return boss;
        return null;
    }

    private void Adopt(SimEnemy enemy, ActorInfo info)
    {
        var hp = (info.HpMillions > 0f ? info.HpMillions : 60f) * MathF.Max(0.01f, file!.HpScale);
        if (info.Add)
        {
            if (addsUp.Any(a => a.Enemy == enemy)) return;
            addsUp.Add((live.FirstOrDefault(kv => kv.Value == enemy).Key ?? "", enemy, info.Base, hp));
            var all = addsUp.Where(a => a.Base == info.Base).Sum(a => a.Hp) * 1_000_000f * Math.Clamp(GauntletCore.Store.HpScalePercent, 1f, 1000f) / 100f;
            GauntletCore.Training.AddExtra(info.Base, (uint)Math.Clamp(all, 1_000f, 4_000_000_000f));
            return;
        }
        if (file.Gates.TryGetValue($"{info.Base:X}", out var gate))
        {
            if (gated.Contains(enemy)) return;
            gated.RemoveAll(g => !g.IsActive || !g.Targetable && g != enemy);
            // The boss before, if it is still about (Kefka looking on), is after nobody now.
            if (gated.Count == 0 && ctx.Boss() is { IsActive: true } before && before != enemy) { before.SetTarget(null, follow: false); before.Follow(); }
            if (gated.Count == 0) { ctx.AdoptBoss?.Invoke(enemy, hp, false); GauntletCore.Training.Gate(info.Base, gate); }
            else ctx.AddBoss?.Invoke(enemy, hp, gate);
            gated.Add(enemy);
            Skipped(info.Base);
            if (now?.Actors.GetValueOrDefault(now.Boss ?? "") is { } chief && chief.Base == info.Base) stretchBoss = enemy;
            return;
        }
        if (ctx.Boss() == enemy && stretchBoss == enemy) return;
        stretchBoss = enemy;
        // The same boss again, still standing at the end of the stretch before (Bahamut between his trios): as hurt as it was.
        var training = GauntletCore.Training;
        var (had, of) = segment > 0 && training.Armed ? (training.HpOf(info.Base), training.MaxOf(info.Base)) : (0u, 0u);
        ctx.AdoptBoss?.Invoke(enemy, hp, segment >= file.Segments.Count - 1);
        if (had > 0 && had < of && training.MaxOf(info.Base) == of) training.Already(info.Base, had / (double)of);
        else Skipped(info.Base);
    }

    // A run that starts in the middle of a stretch that has to be won: its boss has lost what it would have by then.
    private void Skipped(uint baseId)
    {
        if (file is not { Written: true } || now is not { Length: > 0f } || now.Pushes.Count > 0 || startedAt < baseAt + 5f) return;
        GauntletCore.Training.Already(baseId, Math.Clamp(1.0 - (startedAt - baseAt) / now.Length, 0.03, 1.0));
    }

    // A written fight's hit list says "MT" / "OT" for the tanks: whoever it goes on (the main tank's hit
    // follows its target, so a provoke or a locked cast decides it), and the other tank. Left as the
    // bare words, the tank it was aimed at read the hit as someone else's and walked out of it, turning
    // a cleave aimed at it with it.
    private string TankPart(string recorded, Event e, Actor? main)
    {
        if (recorded is not ("MT" or "OT")) return Part(recorded);
        var mt = main is { Slot: "T1" or "T2" } && e.on is "MT" or null ? main.Slot : ctx.Aggro() ?? "T1";
        if (main is { Slot: "T1" or "T2" } && e.on == "OT") mt = main.Slot == "T1" ? "T2" : "T1";
        return recorded == "MT" ? mt : mt == "T1" ? "T2" : "T1";
    }

    private string Part(string recorded)
        => Now < pickedUntil && picked.TryGetValue(recorded, out var drawn) ? drawn : part.GetValueOrDefault(recorded, recorded);

    // The game draws this handout's targets at random from each group: the recorded ones are
    // given out again, as many from each group as there were.
    private void Pick(Event e)
    {
        if (now == null || file == null || !file.Picks.TryGetValue(e.id.ToString(), out var groups)) return;
        if (Now < pickedUntil && pickedFor.Contains(e.id.ToString())) return;
        picked.Clear();
        pickedFor.Clear();
        pickedFor.Add(e.id.ToString());
        var start = now.Events.IndexOf(e);
        var recorded = new HashSet<string>();
        for (var i = Math.Max(0, start); i < now.Events.Count && now.Events[i].t <= e.t + 1f; i++)
        {
            var x = now.Events[i];
            if (x.id != e.id || x.k is not ("act" or "cast")) continue;
            if (x.on is { } on && Seats.Contains(on)) recorded.Add(on);
            foreach (var h in x.hits ?? []) recorded.Add(h);
        }
        var alive = H.Party().Where(p => p.Alive).Select(p => p.Slot).ToHashSet();
        foreach (var group in groups)
        {
            var hit = group.Where(recorded.Contains).ToList();
            var rest = group.Where(g => !recorded.Contains(g)).ToList();
            var live = group.Select(g => part.GetValueOrDefault(g, g)).OrderBy(_ => H.Random(1000)).OrderBy(g => alive.Contains(g) ? 0 : 1).ToList();
            var chosen = live.Take(hit.Count).ToList();
            var others = live.Skip(hit.Count).ToList();
            for (var i = 0; i < hit.Count; i++) picked[hit[i]] = chosen[i];
            // The rest keep a seat of their own kind where they can (a tank part stays with a tank).
            foreach (var r in rest)
            {
                var own = part.GetValueOrDefault(r, r);
                var mate = others.FirstOrDefault(o => o == own) ?? others.FirstOrDefault(o => o[0] == own[0]) ?? others.FirstOrDefault();
                if (mate == null) continue;
                picked[r] = mate;
                others.Remove(mate);
            }
        }
        pickedUntil = Now + 6f;
        Log($"{Name(e.id)}: drawn {string.Join(" ", picked.Where(kv => recorded.Contains(kv.Key)).Select(kv => kv.Value))}");
    }

    // Who an action is aimed at; a drawn handout's is whoever it hit, as drawn again this run.
    private string? MainOf(Event e)
    {
        var recorded = file != null && file.Picks.ContainsKey(e.id.ToString()) && e.hits is { Length: > 0 } ? e.hits[0] : e.on;
        if (recorded == null || recorded is "MT" or "OT" || retargeted.Count == 0 && Seat(recorded) is { Alive: true }) return recorded;
        if (retargeted.TryGetValue(e, out var again)) return again;
        if (Seat(recorded) is not { Alive: false } dead) return recorded;
        // Someone alive of the same kind (support or damage dealer) that nothing else in this burst is aimed at.
        var supports = dead.Slot is "T1" or "T2" or "H1" or "H2";
        var aimedAt = now == null ? [] : now.Events.Where(x => x != e && x.id == e.id && MathF.Abs(x.t - e.t) < 0.3f)
            .Select(x => retargeted.TryGetValue(x, out var r) ? r : x.on is { } o ? Seat(o)?.Slot : null).Where(x => x != null).ToHashSet();
        var alive = H.Party().Where(p => p.Alive && !aimedAt.Contains(p.Slot)).ToList();
        // A puddle meant for the dead goes on their partner, who is standing for it alone, not on half of another pair.
        var pick = (file?.Strat is { } plan && (e.id == plan.Puddle || e.id == plan.Rock) && plan.Colors.TryGetValue(dead.Slot, out var colour)
                       ? alive.FirstOrDefault(p => plan.Colors.GetValueOrDefault(p.Slot, -1) == colour) : null)
                   ?? alive.Where(p => (p.Slot is "T1" or "T2" or "H1" or "H2") == supports).OrderBy(_ => H.Random(1000)).FirstOrDefault()
                   ?? alive.OrderBy(_ => H.Random(1000)).FirstOrDefault();
        retargeted[e] = pick?.Slot;
        return pick?.Slot;
    }

    // ---- the tanks' swap, and what they and the healers have planned for every buster still to come
    private (float Until, string From, string To) swap;
    private string planHolder = "";
    private int planState = -1;
    private bool replan;
    private readonly HashSet<string> airborne = [];

    // Thrown bots think again the moment they land.
    private void Landed()
    {
        foreach (var bot in H.Party())
            if (bot is { IsLocal: false, Handle: SimPartyNpc thrown })
                if (thrown.IsForcedMoving) airborne.Add(bot.Slot);
                else if (airborne.Remove(bot.Slot)) sincePlan = 99f;
    }

    private void Swap(string from, float cast)
    {
        var to = from == "T1" ? "T2" : "T1";
        // The boss keeps facing the way it cast through both hits; the new tank walks to its front after.
        ctx.HoldBoss(cast + 6f);
        if (H.Party().FirstOrDefault(p => p.Slot == to) is not { Alive: true } taker) return;
        // A person has to do it themselves: if they don't, the second one is theirs.
        swap = (Now + cast + 4f, from, taker.IsLocal || taker.Handle is not SimPartyNpc ? "" : to);
        planHolder = to;
        if (swap.To.Length > 0) After(cast * 0.5f, () => { if ((ctx.Aggro() ?? "T1") == from) ctx.Provoke?.Invoke(to, false); });
    }

    // A new plan at the start of each stretch, when a tank or a healer falls or gets up, and when the boss is on
    // someone the plan did not count on.
    private void WatchTanks()
    {
        if (now == null || file is not { Written: true }) return;
        var state = segment;
        foreach (var slot in new[] { "T1", "T2", "H1", "H2" }) state = state * 2 + (H.Party().Any(p => p.Slot == slot && p.Alive) ? 1 : 0);
        var holder = ctx.Aggro() ?? "T1";
        if (state != planState || BotRotation.OffPlan) replan = true;
        BotRotation.OffPlan = false;
        if (Now > swap.Until && holder is "T1" or "T2" && holder != planHolder) replan = true;
        if (!replan || Now < swap.Until) return;
        replan = false;
        planState = state;
        planHolder = holder;
        PlanTanks(holder == "T2" ? 1 : 0);
    }

    private void PlanTanks(int holder)
    {
        var hits = new List<TankPlan.Hit>();
        var raids = new List<float>();
        // What lands on the party, by moment: how much on each seat.
        var struckBy = new SortedDictionary<int, (float In, Dictionary<string, double> On, bool? Magic)>();
        var offset = baseAt - Now;
        for (var s = segment; s < file!.Segments.Count; s++)
        {
            var version = s == segment ? now! : file.Segments[s].Variants.FirstOrDefault();
            if (version == null) continue;
            var aimedAt = -1;
            foreach (var e in s == segment ? version.Events.Skip(next) : version.Events)
            {
                if (e.k is not ("cast" or "act") || offset + e.t < 0.2f || baseAt + e.t < startedAt && s == segment || !file.Actions.TryGetValue(e.id.ToString(), out var info)) continue;
                if (e.k == "cast")
                {
                    if (info.Voke) (aimedAt, holder) = (holder, 1 - holder);
                    continue;
                }
                var struck = e.hits ?? [];
                if (struck.Length >= 6 && info.Meant >= 200_000f && !info.Split) raids.Add(offset + e.t);
                // The shapes the towers set off: one on everybody.
                if (file.Markers is { Tower: not 0 } shapes && e.id == shapes.Tower && ShapeBase(shapes) is > 0f and var shape)
                {
                    var set = (int)MathF.Round((offset + e.t + 0.65f) * 10f);
                    if (!struckBy.Keys.Any(k => k > set - 8 && struckBy[k].On.Count == 8))
                    {
                        while (struckBy.ContainsKey(set)) set++;
                        struckBy[set] = (offset + e.t + 0.65f, Seats.ToDictionary(x => x, _ => (double)shape), true);
                    }
                    continue;
                }
                if (info.Meant > 0f && struck.Length > 0 && !info.Auto && !info.NeverKills && !info.ToOne && !struck.All(h => h is "MT" or "OT" or "T1" or "T2"))
                {
                    var moment = struckBy.Count > 0 && offset + e.t - struckBy.Values.Last().In is >= 0f and < 0.4f ? struckBy.Keys.Last() : (int)MathF.Round((offset + e.t) * 10f);
                    if (!struckBy.TryGetValue(moment, out var sum)) struckBy[moment] = sum = (offset + e.t, new(), Natives.Data.Action(e.id) is { AttackType: > 0 } kind ? kind.AttackType == 5 : null);
                    // A puddle dropped by a pair of the same colour is shared by the two of them, whichever was marked.
                    if (file.Strat is { } pairs && e.id == pairs.Puddle && struck.Length == 1 && pairs.Colors.TryGetValue(struck[0], out var colour))
                        struck = pairs.Colors.Where(c => c.Value == colour).Select(c => c.Key).ToArray();
                    foreach (var h in struck) sum.On[h] = sum.On.GetValueOrDefault(h) + info.Meant / (info.Split ? struck.Length : 1);
                }
                if (info.Base < 600_000f || struck.Length == 0 || !struck.All(h => h is "MT" or "OT" or "T1" or "T2")) continue;
                bool? magic = Natives.Data.Action(e.id) is { AttackType: > 0 } sheet ? sheet.AttackType == 5 : null;
                foreach (var h in struck)
                {
                    var seat = h switch { "MT" => info.Voke && aimedAt >= 0 ? aimedAt : holder, "OT" => 1 - holder, _ => (s == segment ? Part(h) : h) == "T2" ? 1 : 0 };
                    hits.Add(new TankPlan.Hit(offset + e.t, seat, info.Base / (info.Split ? struck.Length : 1), magic));
                }
            }
            offset += version.Length;
        }
        var party = struckBy.Values.Select(x => new PartyPlan.Hit(x.In, x.On.Where(o => o.Key is not ("T1" or "T2" or "MT" or "OT")).Select(o => o.Value).DefaultIfEmpty(0).Max(), x.Magic, x.On.Count >= 6))
            .Where(h => h.Points >= 90_000).ToList();
        BotRotation.PlanTanks(ctx.World, hits, raids, party);
    }

    private Actor? Aimed(Event e)
    {
        // The second hit of a swap, before the provoke it is waiting for has happened.
        if (e.on == "OT" && e.k == "act" && Now <= swap.Until && swap.To.Length > 0 && H.Party().FirstOrDefault(p => p.Slot == swap.From) is { Alive: true } still) return still;
        // Whoever it was cast at (the marked tank) is who it goes on, even if the other tank provokes mid-cast.
        if (e.a != null && e.k is "act" or "cast" && castTarget.TryGetValue(e.a, out var locked)
            && (locked.Id == e.id || file?.Actions.TryGetValue(e.id.ToString(), out var follow) == true && follow!.SameTargetAs == locked.Id) && Now <= locked.Until + 4f
            && H.Party().FirstOrDefault(p => p.Slot == locked.Slot) is { Alive: true } chosen) return chosen;
        var target = MainOf(e);
        if (target == null) return null;
        return retargeted.TryGetValue(e, out var live) ? H.Party().FirstOrDefault(p => p.Slot == live) : Seat(target);
    }

    private const uint ConfusedStatus = 1283;
    private const uint SleepStatus = 4894;
    private const uint DamageDownStatus = 2911;
    private readonly Dictionary<string, float> touched = new();
    private const uint HeadwindStatus = 1602;
    private const uint TailwindStatus = 1603;

    // The game holds 40 arena objects at most: the oldest a mechanic left (not the arena's own) make way.
    // Every puddle of this kind still lying goes off where it lies (Gravity III): it hits whoever is near.
    // A puddle going off, as the game plays it: lit, then burst, then gone.
    private void Burst(int handle)
    {
        // As the recordings have it: the burst state and its effect at once, the burst state again 3s on.
        H.ObjectControl(handle, 413, 4, 8, 0, 0);
        H.ObjectControl(handle, 409, 4, 0x80050570, 0, 0);
        After(3.08f, () => H.ObjectControl(handle, 413, 4, 8, 0, 0));
        After(3.6f, () => H.RemoveObject(handle));
    }

    // The main tank's limit break. A bot presses its own; a player in that seat has the gauge and presses it themselves.
    private static readonly ushort[] TankLimitBreaks = [196, 863, 864, 1931];
    private void TankLimitBreak()
    {
        if (Seat("T1") is not { Alive: true, IsLocal: false } tank) return;
        if (tank.Handle is not SimPartyNpc) return;
        try { World.Party.UseLimitBreak(AnoMech.Core.Game.Party.PartyRole.MainTank); }
        catch (Exception x) { Log($"tank limit break: {x.Message}"); }
        // Where the simulator's own actions are off (or it could not go out), the party still gets its cover.
        After(1.1f, () =>
        {
            foreach (var p in H.Party().Where(p => p.Alive && p.Handle is SimCharacter c && !TankLimitBreaks.Any(c.HasStatus)))
                H.ApplyStatus(p, 863, 0, 7f, "tank limit break");
        });
    }

    // A healer's limit break: everyone up and whole again, and rid of Doom.
    private void HealerLimitBreak()
    {
        if (Seat("H1") is { Alive: true, IsLocal: false, Handle: SimPartyNpc })
            try { World.Party.UseLimitBreak(AnoMech.Core.Game.Party.PartyRole.RegenHealer); }
            catch (Exception x) { Log($"healer limit break: {x.Message}"); }
        After(1.1f, () =>
        {
            foreach (var p in H.Party())
            {
                if (!p.Alive) continue;
                if (p.Handle is SimCharacter whole) PartyHealth.Fill(whole);
                H.RemoveStatus(p, 210);
            }
        });
    }

    private void PopAll(uint objectId)
    {
        if (file == null || !file.Puddles.TryGetValue(objectId.ToString(), out var puddle)) return;
        var info = file.Actions.TryGetValue(puddle.Action.ToString(), out var known) ? known : new ActionInfo();
        var radius = info.Radius > 0f ? info.Radius : 5f;
        var party = H.Party().Where(p => p.Alive).ToList();
        foreach (var (key, o) in objects.ToList())
        {
            if (o.Id != objectId || spent.Contains(key)) continue;
            spent.Add(key);
            var hit = party.Where(p => Vector2.Distance(Flat(p.Position), Flat(o.At)) < radius).ToList();
            // Every puddle goes off (its own animation), whether or not anyone stands in it.
            H.Strike((int)puddle.Action, o.At, 0f, false, hit.Select(p => (p, info.Percent > 0f ? info.Percent : 30f)).ToList(), Name(puddle.Action), info.Base);
            if (o.Handle == 0) continue;
            Burst(o.Handle);
        }
    }

    private void MakeRoom()
    {
        while (objects.Count >= 36)
        {
            var oldest = objects.Where(o => objectSpawned.GetValueOrDefault(o.Key) > baseAt + 1f || spent.Contains(o.Key))
                .OrderBy(o => spent.Contains(o.Key) ? 0 : 1).ThenBy(o => objectSpawned.GetValueOrDefault(o.Key)).Select(o => o.Key).FirstOrDefault();
            if (oldest == null) return;
            if (objects.Remove(oldest, out var gone) && gone.Handle != 0) H.RemoveObject(gone.Handle);
        }
    }

    private void ClearRules()
    {
        spots.Clear();
        holds.Clear();
        trusted.Clear();
        wary.Clear();
        pinned.Clear();
        setOff.Clear();
        spotBy.Clear();
        sharedAt.Clear();
        given.Clear();
        dealtTo.Clear();
        touched.Clear();
        holderOf.Clear();
        objectSpawned.Clear();
        objectRotation.Clear();
        spent.Clear();
        carriedAt.Clear();
        onArrow.Clear();
        forcedPop.Clear();
        foreach (var slot in confused.Keys.ToList()) Unconfuse(slot);
        confused.Clear();
        foreach (var h in held.Values) if (h.Tether.IsActive) try { h.Tether.Despawn(); } catch (Exception) { }
        held.Clear();
        foreach (var bond in bonds) if (bond.Line is { IsActive: true }) try { bond.Line.Despawn(); } catch (Exception) { }
        bonds.Clear();
        marker.Clear();
        markersDealt = false;
        towerSet = 0;
        towerAt = -99f;
        towerSoakers.Clear();
        puddleSets = 0;
        lastPuddleSet = -99f;
        rangedOf.Clear();
    }

    // With Tailwind you must face the source, with Headwind face away; the other way throws you much further.
    private float WindDistance(Actor a, Vector3 from, KnockInfo knock)
    {
        if (knock.Wrong <= 0f || a.Handle is not SimCharacter c) return knock.Distance;
        var head = c.HasStatus((ushort)HeadwindStatus);
        // With neither wind (it ran out, or was taken off earlier) it throws its plain distance.
        if (!head && !c.HasStatus((ushort)TailwindStatus)) return knock.Plain > 0f ? knock.Plain : knock.Distance;
        // Bots know which way to look; a button pressed at the boss in the same moment doesn't turn them round.
        if (c is SimPartyNpc && !a.IsLocal) return knock.Distance;
        var toSource = Shapes.Toward(a.Position, from);
        var facing = MathF.Abs(MathF.IEEERemainder(a.Rotation - toSource, 2f * MathF.PI)) < MathF.PI / 2f;
        return facing == !head ? knock.Distance : knock.Wrong;
    }

    // Who a holder's attack goes off on: whoever was handed the status most recently, one each.
    private Actor? HolderFor(Event e)
    {
        if (holderOf.TryGetValue(e, out var known)) return known == null ? null : H.Party().FirstOrDefault(p => p.Slot == known);
        var status = file!.Holders[e.id.ToString()];
        var taken = holderOf.Where(kv => kv.Key.id == e.id && MathF.Abs(kv.Key.t - e.t) < 0.3f).Select(kv => kv.Value).ToHashSet();
        var who = given.Where(g => g.Status == status && Now - g.At < 9f && !taken.Contains(g.Slot)).OrderByDescending(g => g.At).Select(g => g.Slot).FirstOrDefault();
        holderOf[e] = who;
        return who == null ? null : H.Party().FirstOrDefault(p => p.Slot == who && p.Alive);
    }

    private void Confuse(Actor a, float seconds)
    {
        if (a.Handle is not SimCharacter c) return;
        confused[a.Slot] = (Now + MathF.Max(1f, seconds), null);
        c.ActorControl.SetConfused(true);
    }

    private void Unconfuse(string slot)
    {
        if (H.Party().FirstOrDefault(p => p.Slot == slot)?.Handle is SimCharacter c)
        {
            c.ForceFollow(null);
            c.ActorControl.SetConfused(false);
        }
    }

    private void Rules()
    {
        if (file == null) return;
        var party = H.Party().ToList();

        // Confused: the party itself walks a confused player at the nearest ally and swings (SimParty);
        // here it only ends.
        foreach (var (slot, (until, _)) in confused.ToList())
        {
            var me = party.FirstOrDefault(p => p.Slot == slot);
            if (me is not { Alive: true } || Now >= until) { Unconfuse(slot); confused.Remove(slot); }
        }

        // A bot thrown past the edge falls: it dies and drops out of sight instead of standing on air.
        var edge = (ctx.Fight.ArenaRadius > 0f ? ctx.Fight.ArenaRadius : 20f) + (wide ? 6f : 1f);
        foreach (var p in party)
        {
            if (p.IsLocal || p.Handle is not SimPartyNpc fallen || InRoom(p.Position, edge)) continue;
            if (p.Alive) H.Kill(p, "fell off the arena");
            if (fallen.Position.Y > -20f) fallen.SetPosition(new Placement(fallen.Position with { Y = -40f }, fallen.Rotation));
        }

        // Walking into a black hole hurts and leaves Damage Down.
        if (file.Deadly.Count > 0)
            foreach (var (key, enemy) in live)
            {
                if (!enemy.IsActive || !file.Deadly.TryGetValue($"{enemy.BNpcBaseId:X}", out var reachOf)) continue;
                if (spawnOf.TryGetValue(key, out var formed) && Now - baseAt < formed.t + 2.8f) continue;
                var at = enemy.Position + Middle;
                foreach (var p in party)
                {
                    if (!p.Alive || Vector2.Distance(Flat(p.Position), Flat(at)) >= reachOf || Now - touched.GetValueOrDefault(p.Slot, -99f) < 3f) continue;
                    touched[p.Slot] = Now;
                    Log($"{p.Slot} walked into {Info(key)?.Name ?? "it"}");
                    H.Strike(7, p.Position, 0f, false, [(p, 40f)], $"walked into {Info(key)?.Name ?? "it"}");
                    H.ApplyStatus(p, DamageDownStatus, 0, 180f, "a black hole");
                }
            }

        // Arrows: stepping on one carries you the way it points, and it is used up.
        foreach (var (key, (handle, id, at)) in objects.ToList())
        {
            if (!file.Teleporters.TryGetValue(id.ToString(), out var tele) || spent.Contains(key)) continue;
            // Just dropped: a moment to step off it before it takes anyone.
            if (Now - objectSpawned.GetValueOrDefault(key) < 1f) continue;
            var rot = objectRotation.GetValueOrDefault(key);
            foreach (var p in party)
            {
                if (!p.Alive || Vector2.Distance(Flat(p.Position), Flat(at)) > tele.Reach || Now - carriedAt.GetValueOrDefault(p.Slot, -9f) < 0.78f)
                {
                    onArrow.Remove((key, p.Slot));
                    continue;
                }
                if (p.Handle is not SimCharacter c) continue;
                // A moment's grace to step back off before it takes you.
                if (!onArrow.TryGetValue((key, p.Slot), out var stepped)) { onArrow[(key, p.Slot)] = Now; continue; }
                if (Now - stepped < tele.Grace) continue;
                var to = at + Shapes.Direction(rot) * tele.Distance;
                // Taken off whatever was walking it (a confused chase) so the arrow's throw is not cancelled.
                c.ForceFollow(null);
                // Sent off by the arrows, a confused player swings at no one for the rest of it.
                if (c.ActorControl.Confused) c.HoldConfusedChase(12f);
                c.CarryTo(new Vector3(to.X - Middle.X, 0f, to.Z - Middle.Z));
                carriedAt[p.Slot] = Now;
                // As the game does: the arrow plays its launch and the player is bound for the second it carries them.
                H.ApplyStatus(p, BindStatus, 0, 1f, "an arrow");
                if (handle != 0) H.ObjectControl(handle, 106, 7, 0, 0, 0);
                spent.Add(key);
                if (handle != 0) After(0.4f, () => H.RemoveObject(handle));
                break;
            }
        }

        // Puddles: whoever walks in sets it off, and those standing in it share the blast.
        foreach (var (key, (handle, id, at)) in objects.ToList())
        {
            if (!file.Puddles.TryGetValue(id.ToString(), out var puddle) || spent.Contains(key) || !forcedPop.Contains(key) && Now - objectSpawned.GetValueOrDefault(key) < puddle.Arm) continue;
            if (!forcedPop.Contains(key) && !party.Any(p => p.Alive && Vector2.Distance(Flat(p.Position), Flat(at)) < puddle.Radius)) continue;
            if (puddle.Alone)
            {
                var caught = party.Where(p => p.Alive && Vector2.Distance(Flat(p.Position), Flat(at)) < puddle.Radius).ToList();
                var percent = file.Actions.TryGetValue(puddle.Action.ToString(), out var hurt) ? hurt.Percent : puddle.Everyone;
                Log($"{id} at ({at.X - Middle.X:0.#},{at.Z - Middle.Z:0.#}) caught {string.Join(",", caught.Select(c => c.Slot))}");
                if (handle != 0) Burst(handle);
                H.Strike((int)puddle.Action, at, 0f, false, caught.Select(p => (p, percent)).ToList(), "stood on");
                spent.Add(key);
                continue;
            }
            var group = objects.Where(o => o.Value.Id == id && !spent.Contains(o.Key) && Vector2.Distance(Flat(o.Value.At), Flat(at)) < puddle.Merge).ToList();
            var centre = new Vector3(group.Average(g => g.Value.At.X), Middle.Y, group.Average(g => g.Value.At.Z));
            // Set off by walking into it or dropping another on it: it blows up on the whole party.
            var everyone = party.Where(p => p.Alive).ToList();
            var setter = forcedPop.Contains(key) ? "a rock or another puddle" : party.FirstOrDefault(p => p.Alive && Vector2.Distance(Flat(p.Position), Flat(at)) < puddle.Radius)?.Slot ?? "?";
            Log($"puddle set off at ({centre.X - Middle.X:0.#},{centre.Z - Middle.Z:0.#}) by {setter}: blows up on all {everyone.Count}");
            // It blows up (the puddle's burst), then the blast reaches the whole room.
            foreach (var (gk, g) in group) if (g.Handle != 0) Burst(g.Handle);
            var blast = (int)(puddle.Blowup != 0 ? puddle.Blowup : puddle.Action);
            After(0.5f, () => H.Strike(blast, centre, 0f, false, everyone.Where(p => p.Alive).Select(p => (p, puddle.Everyone)).ToList(), "a puddle blowing up"));
            World.Announce("A puddle was set off.");
            foreach (var (gk, g) in group) spent.Add(gk);
        }

        // Tethers anyone can take: walking through one takes it.
        foreach (var (key, (tether, slot, tid, until)) in held.ToList())
        {
            if (Now >= until || !tether.IsActive || Enemy(key) is not { } source) { held.Remove(key); continue; }
            var holder = party.FirstOrDefault(p => p.Slot == slot);
            if (holder is not { Alive: true }) continue;
            var a = Flat(source.Position + Middle);
            var b = Flat(holder.Position);
            foreach (var p in party)
            {
                if (!p.Alive || p.Slot == slot || p.Handle is not SimCharacter taker) continue;
                // A bot on its way past leaves it be: it takes those it has been told to.
                if (World.Party.IsBotDriven(taker) && !(holds.TryGetValue(p.Slot, out var told) && told.Take && told.From.Contains(key))) continue;
                var q = Flat(p.Position);
                var ab = b - a;
                var along = Math.Clamp(Vector2.Dot(q - a, ab) / MathF.Max(0.01f, ab.LengthSquared()), 0f, 1f);
                if (along < 0.1f || along > 0.9f || Vector2.Distance(q, a + ab * along) > 0.7f) continue;
                try { tether.Despawn(); } catch (Exception) { }
                var moved = Tie(key, source, taker, tid, MathF.Max(0.5f, until - Now));
                held[key] = (moved, p.Slot, tid, until);
                break;
            }
        }
    }

    // ---- Forsaken's markers
    private void DealMarkers()
    {
        markersDealt = true;
        if (file?.Markers is not { } mk) return;
        var supportsGet = H.Random(2) == 0 ? "ball" : "cone";
        var dpsGet = supportsGet == "ball" ? "cone" : "ball";
        foreach (var (group, kind) in new[] { (new[] { "T1", "T2", "H1", "H2" }, supportsGet), (new[] { "D1", "D2", "D3", "D4" }, dpsGet) })
        {
            var order = group.OrderBy(_ => H.Random(1000)).ToList();
            for (var i = 0; i < order.Count; i++) SetMarker(order[i], i == 0 ? "stack" : kind);
        }
    }

    private void SetMarker(string slot, string kind)
    {
        if (file?.Markers is not { } mk || H.Party().FirstOrDefault(p => p.Slot == slot) is not { Alive: true } who) return;
        if (marker.TryGetValue(slot, out var old) && mk.Statuses.FirstOrDefault(kv => kv.Value == old).Key is { } oldId) H.RemoveStatus(who, uint.Parse(oldId));
        marker[slot] = kind;
        if (mk.Statuses.FirstOrDefault(kv => kv.Value == kind).Key is { } id) H.ApplyStatus(who, uint.Parse(id), 0, 0f, "Forsaken");
        if (mk.Icons.TryGetValue(kind, out var icon)) H.Lockon(who, icon);
    }

    private void Towered(List<Actor> caught)
    {
        if (Now - towerAt > 2f)
        {
            towerSet++;
            towerSoakers.Clear();
            var set = towerSet;
            // Where each shape will go off from and which way, worked out now and a helper put there
            // turned that way, so the effect starts out facing where it fires.
            After(0.25f, AimShapes);
            After(0.6f, () => ResolveTowers(set));
        }
        towerAt = Now;
        foreach (var c in caught) if (!towerSoakers.Contains(c.Slot)) towerSoakers.Add(c.Slot);
        // Each soak takes one of the soaker's stacks off.
        if (file?.Markers is { Stacks: > 0 } stacked)
            foreach (var c in caught)
                if (c.Handle is SimCharacter soaker && soaker.FindStatus((ushort)stacked.Stacks) is { } trouble)
                {
                    // One stack off, quietly (the last one takes the status off).
                    soaker.RemoveStatus((ushort)stacked.Stacks, 1);
                }
    }

    private void ResolveTowers(int set)
    {
        if (file?.Markers is not { } mk) return;
        var soakers = towerSoakers.ToList();
        foreach (var slot in soakers) Fire(slot);
        if (mk.Scripted) return;
        var handout = (set % 2 == 1 ? mk.Odd : mk.Even).OrderBy(_ => H.Random(1000)).ToList();
        for (var i = 0; i < soakers.Count && i < handout.Count; i++) SetMarker(soakers[i], handout[i]);
    }

    private readonly Dictionary<string, (Vector3 At, float Rotation)> shapeAim = new();

    private void AimShapes()
    {
        shapeAim.Clear();
        foreach (var slot in towerSoakers)
        {
            if (!marker.TryGetValue(slot, out var kind) || H.Party().FirstOrDefault(p => p.Slot == slot) is not { Alive: true } who) continue;
            var aim = ShapeAim(slot, kind, who);
            shapeAim[slot] = (who.Position, aim);
            H.Aim(who.Position, aim);
        }
    }

    private float ShapeAim(string slot, string kind, Actor who)
    {
        var outward = Shapes.Toward(Middle, who.Position);
        if (kind == "cone" && H.Party().Where(p => p.Alive && p.Slot != slot).OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(who.Position))).FirstOrDefault() is { } nearest)
            outward = Shapes.Toward(who.Position, nearest.Position);
        return outward;
    }

    // A marker going off where its holder stands: a shared stack, a ball on everyone near, or a cone outward.
    private void Fire(string slot)
    {
        if (file?.Markers is not { } mk || !marker.Remove(slot, out var kind) || !mk.Fire.TryGetValue(kind, out var action)) return;
        // Gone off: its status and the shape over the head go.
        if (mk.Statuses.FirstOrDefault(kv => kv.Value == kind).Key is { } spentId && H.Party().FirstOrDefault(p => p.Slot == slot) is { } holder) H.RemoveStatus(holder, uint.Parse(spentId));
        if (H.Party().FirstOrDefault(p => p.Slot == slot) is not { Alive: true } who) return;
        var info = file.Actions.TryGetValue(action.ToString(), out var known) ? known : new ActionInfo();
        var percent = info.Percent > 0f ? info.Percent : 80f;
        var alive = H.Party().Where(p => p.Alive).ToList();
        // A cone goes at whoever stands nearest its holder: as aimed a moment ago, from where the holder stood then.
        var from = who.Position;
        var outward = ShapeAim(slot, kind, who);
        if (shapeAim.Remove(slot, out var aimed)) (from, outward) = aimed;
        var size = info.Radius > 0f ? info.Radius : 5f;
        List<Actor> hit = kind switch
        {
            "cone" => alive.Where(p => p.Slot != slot && Inside(new Area("cone", from, outward, 0f, 0f, 40f, 0f, info.HalfAngle > 0f ? info.HalfAngle : 45f), p.Position)).ToList(),
            "ball" => alive.Where(p => Vector2.Distance(Flat(p.Position), Flat(who.Position)) < size).ToList(),
            _ => alive.Where(p => Vector2.Distance(Flat(p.Position), Flat(who.Position)) < size).ToList(),
        };
        // A stack takes exactly three: any other number and it kills those in it.
        var each = kind == "stack" ? hit.Count == 3 ? percent : 400f : percent;
        if (kind == "stack" && hit.Count != 3) World.Announce($"{Name(action)} on {slot} took {hit.Count}, not 3.");
        Log($"marker {kind} on {slot} hits [{string.Join(",", hit.Select(h => h.Slot))}]");
        H.Strike((int)action, from, outward, false, hit.Select(p => (p, each)).ToList(), Name(action), kind == "stack" && hit.Count != 3 ? 0 : info.Base);
        if (mk.LeavesStatus != 0 && hit.Count > 0)
        {
            var leaves = hit.Select(h => h.Slot).ToList();
            After(0.25f, () =>
            {
                foreach (var seat in leaves)
                    if (H.Party().FirstOrDefault(p => p.Slot == seat) is { Alive: true } still)
                    {
                        if (still.Handle is SimCharacter struck)
                        {
                            var left = ((ulong)struck.GameObjectId, mk.LeavesStatus);
                            PartyHealth.JustLeft.Add(left);
                            After(HitLands - 0.2f, () => PartyHealth.JustLeft.Remove(left));
                        }
                        H.ApplyStatus(still, mk.LeavesStatus, 0, mk.LeavesSeconds, Name(action));
                    }
            });
        }
    }

    // Arm's Length and Surecast stop a knockback.
    private bool Immune(Actor a) => a.Handle is SimCharacter c && (c.HasStatus(1209) || c.HasStatus(160));

    private string Name(uint id) => file != null && file.Actions.TryGetValue(id.ToString(), out var a) && a.Name.Length > 0 ? a.Name : $"action {id}";

    // The way someone faces: a player's own; a bot's the way the script has it turn (360: north), which its last cast may have undone.
    private static float Turned(Actor who, Event e) => !who.IsLocal && who.Handle is SimPartyNpc && e.f > 0f ? Rot(e.f) : who.Rotation;

    // A hidden caster sent to where a recorded player stood goes to where the player playing that part stands now.
    private (float X, float Z) Follow(Event e, float x, float z)
    {
        if (e.a != null && LeftSpot(e) is { } left) return (left.X, left.Z);
        if (Marked(e.at) is { } locked) return (locked.X, locked.Z);
        if (e.at != null && Seat(e.at) is { } onSeat)
        {
            // Behind them, by this much (Cruise Chaser's limit cut).
            if (e.k == "put" && e.l > 0f)
            {
                var back = onSeat.Position - Shapes.Direction(Turned(onSeat, e)) * e.l;
                return (back.X, back.Z);
            }
            if (e.a != null) follows[e.a] = onSeat.Slot;
            return (onSeat.Position.X, onSeat.Position.Z);
        }
        // On another body (a boss's unseen helper, where the boss is now).
        if (e.at != null && Enemy(e.at) is { } body) return (body.Position.X + Middle.X, body.Position.Z + Middle.Z);
        if (e.a == null || Info(e.a) is not { Hidden: true }) return (x, z);
        var at = World3(x, z);
        foreach (var seat in Seats)
        {
            if (RecordedSpot(seat, e.t) is not { } spot || Vector2.Distance(Flat(spot), Flat(at)) > 0.8f) continue;
            if (Seat(seat) is not { } holder) return (x, z);
            var moved = holder.Position + (at - spot);
            follows[e.a] = holder.Slot;
            aims.Add((Now, at, moved));
            return (moved.X, moved.Z);
        }
        follows.Remove(e.a);
        return (x, z);
    }
    // A hidden caster about to cast what an attack left behind goes where one of this run's targets of
    // that attack stood (each target its own), not where the recorded player stood.
    private Vector3? LeftSpot(Event e)
    {
        if (leftOn.TryGetValue(e.a!, out var had))
        {
            // Only while what was left is still what it casts next: put somewhere for another attack, it goes
            // there (Kefka's ice went off from where a Wave Cannon tower had stood).
            var next = now?.Events.Where(x => x.a == e.a && (x.k is "cast" or "act") && x.t >= e.t).Select(x => x.id).FirstOrDefault() ?? 0;
            if (next == 0 || file!.LeavesOn.ContainsValue(next)) return had;
            leftOn.Remove(e.a!);
            return null;
        }
        leftAt.RemoveAll(l => Now - l.At > 6f);
        if (leftAt.Count == 0 || now == null) return null;
        var start = now.Events.IndexOf(e);
        if (start < 0) return null;
        for (var i = start + 1; i < now.Events.Count && now.Events[i].t <= e.t + 1.5f; i++)
        {
            var next = now.Events[i];
            if (next.a != e.a || next.k is not ("cast" or "act")) continue;
            var slot = leftAt.FindIndex(l => l.Then == next.id);
            if (slot < 0) return null;
            var spot = leftAt[slot].Spot;
            // Counts as put on that player: what it casts goes off where it stands now.
            follows[e.a!] = leftAt[slot].Slot;
            leftAt.RemoveAt(slot);
            leftOn[e.a!] = spot;
            After(8f, () => leftOn.Remove(e.a!));
            return spot;
        }
        return null;
    }

    // A boss you can fight is not moved to where the recorded one was dragged: it stays where it is and
    // turns to its tank (the recording only says where attacks come from).
    private bool Fixed(string? key)
        => key != null && Info(key) is { Hidden: false } info && live.TryGetValue(key, out var who) && who.IsActive
           && (who.Targetable || info.HpMillions > 0f || who == ctx.Boss() || who == stretchBoss);

    private ActorInfo? Info(string? key) => key != null && now != null && now.Actors.TryGetValue(key, out var info) ? info : null;

    private void After(float seconds, Action run) => later.Add((Now + seconds, run));

    // ---- who a recorded name is now
    private Actor? Seat(string? slot)
    {
        if (slot == null) return null;
        if (slot is "MT" or "OT")
        {
            var holder = ctx.Aggro() ?? "T1";
            slot = slot == "MT" ? holder : holder == "T1" ? "T2" : "T1";
        }
        else slot = Part(slot);
        return H.Party().FirstOrDefault(p => p.Slot == slot);
    }

    private SimEnemy? Enemy(string? key)
    {
        if (key == null) return null;
        // One of several tethers it holds at once ("0.0:K#2"): each can be taken on its own.
        if (key.IndexOf('#') is var several and > 0) key = key[..several];
        if (live.TryGetValue(key, out var e) && e.IsActive) return e;
        // Still waiting its turn to spawn: it is needed now.
        var waiting = toSpawn.FindIndex(x => x.a == key);
        if (waiting < 0) return null;
        var spawn = toSpawn[waiting];
        toSpawn.RemoveAt(waiting);
        SpawnNow(spawn);
        return live.TryGetValue(key, out e) && e.IsActive ? e : null;
    }

    // Whoever a tether starts from can only have the one: of several to the same enemy, each starts from the player.
    private SimTether Tie(string key, SimCharacter from, SimCharacter to, ushort id, float seconds)
        => key.Contains('#') ? World.Tether(to, from, id, seconds) : World.Tether(from, to, id, seconds);

    private SimCharacter? Anyone(string? reference)
        => reference == null ? null : Enemy(reference) ?? Seat(reference)?.Handle as SimCharacter;

    private uint NameId(string name)
    {
        if (names.TryGetValue(name, out var known)) return known;
        uint found = 0;
        try
        {
            found = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.BNpcName>()
                .FirstOrDefault(r => r.Singular.ExtractText().Equals(name, StringComparison.OrdinalIgnoreCase)).RowId;
        }
        catch (Exception) { }
        return names[name] = found;
    }

    private void Run(Event e) => RunOwn(e);

    // ---- coins the game tosses each pull (which hand Kefka slaps with): the recording's pull had one
    // side; this run tosses again, and the stretch's events are rewritten to that side before anything
    // (the bots' planning included) reads them.
    private Variant Tossed(Variant recorded)
    {
        var copy = recorded.Copy();
        var list = new List<Event>(recorded.Events.Count);
        float tossedAt = -99f;
        var side = false;
        float mergedAt = -99f;
        foreach (var e in recorded.Events)
        {
            var coin = e.k is "cast" or "act" ? file!.Coins.FirstOrDefault(c => e.id == c.A || e.id == c.B || e.id == c.AHit || e.id == c.BHit) : null;
            if (coin == null) { list.Add(e); continue; }
            if (e.id == coin.A || e.id == coin.B)
            {
                if (e.t - tossedAt > 15f) { tossedAt = e.t; side = H.Random(2) == 1; Log($"{e.t:0.0}s: tossed {(side ? "one hit per role" : "one shared stack")}"); }
                var turned = e.Copy();
                turned.id = side ? coin.B : coin.A;
                list.Add(turned);
                continue;
            }
            if (e.t - tossedAt > 20f || e.id == coin.BHit && side || e.id == coin.AHit && !side) { list.Add(e); continue; }
            if (side)
                // One shared hit in the recording: one per group this run, each on someone of that group.
                foreach (var group in coin.Groups)
                {
                    var pick = group[H.Random(group.Length)];
                    var one = e.Copy();
                    one.id = coin.BHit;
                    one.on = pick;
                    one.hits = [pick];
                    list.Add(one);
                }
            else if (e.t - mergedAt > 0.5f)
            {
                // One per group in the recording: one shared hit on someone this run.
                mergedAt = e.t;
                var pick = Seats[H.Random(Seats.Length)];
                var one = e.Copy();
                one.id = coin.AHit;
                one.on = pick;
                one.hits = Seats.ToArray();
                list.Add(one);
            }
        }
        copy.Events = list;
        return copy;
    }

    private void RunOwn(Event e)
    {
        if (fallen.Count > 0 && e.a != null && fallen.Contains(e.a) && e.k is not ("gone" or "tether")) return;
        // The other one has begun on its last: nothing else of its own.
        if (fallen.Count > 0 && e.a != null && e.k is ("cast" or "act") && Info(e.a) is { Alone: not 0 }) return;
        switch (e.k)
        {
            case "spawn": Spawn(e); break;
            case "gone":
                toSpawn.RemoveAll(x => x.a == e.a);
                spawnOf.Remove(e.a ?? "");
                if (e.a != null && live.TryGetValue(e.a, out var leaving)) { if (leaving.IsActive) { if (Info(e.a)?.Hidden != false) leaving.Despawn(); else leaving.FadeOut(); } live.Remove(e.a); }
                break;
            case "put":
            {
                // v: a jump of the boss's own (Umbra Smash), not where a recorded tank had dragged it.
                if (Fixed(e.a) && !e.v) break;
                var (px, pz) = Follow(e, e.x, e.z);
                if (e.a != null && toSpawn.FindIndex(x => x.a == e.a) is >= 0 and var queued) toSpawn[queued] = Moved(toSpawn[queued], new Event { x = px, z = pz, f = e.f });
                else if (Enemy(e.a) is { } mover0)
                {
                    var landing = new Placement(Local(px, pz), e.l > 0f && Seat(e.at) is { } ahead_ ? Turned(ahead_, e) : Rot(e.f));
                    // A jump there (s: how long the model takes to settle; id: the move that carries it, if none of its own does).
                    // Already over by the start of a run that opens later on: it is simply there.
                    if (e.s <= 0f || baseAt + e.t < startedAt) mover0.SetPosition(landing);
                    else
                    {
                        if (e.id > 0 && Natives.Data.Action(e.id) is not null)
                            mover0.Cast(new EnemyAction(e.id) { Cast = new CastSpec { CastSecondsOverride = 0f, AnimationLock = 0.6f, FaceTarget = false } }, landing.Position);
                        mover0.LeapTo(landing, e.s);
                    }
                }
                break;
            }
            case "weather":
                if (e.id is > 0 and <= byte.MaxValue) World.Map.SetWeather((byte)e.id, MathF.Max(0f, e.d));
                break;
            case "move":
                if (!Fixed(e.a) && Enemy(e.a) is { } mover)
                {
                    var (mx, mz) = Follow(e, e.x, e.z);
                    var to = Local(mx, mz);
                    var since = movedAt.TryGetValue(e.a!, out var was) ? e.t - was : 99f;
                    movedAt[e.a!] = e.t;
                    var gap = Vector3.Distance(mover.Position, to);
                    // Samples a fraction of a second apart are a walk; a lone one is a jump.
                    // A written chase (an orb after its player) says its own speed.
                    if (e.s > 0f) mover.MoveTo(to, e.s, e.at != null && gap > 0.1f ? MathF.Atan2(to.X - mover.Position.X, to.Z - mover.Position.Z) : Rot(e.f));
                    else if (since < 0.6f && gap < 12f) mover.MoveTo(to, Math.Clamp(gap / MathF.Max(0.1f, since), 3f, 60f), Rot(e.f));
                    else mover.SetPosition(new Placement(to, Rot(e.f)));
                }
                break;
            case "tg":
                if (Enemy(e.a) is { } shown)
                {
                    shown.SetTargetable(e.v);
                    if (e.v && Info(e.a) is { } info) Adopt(shown, info);
                }
                break;
            // The bots turn for a gaze (v: away from it) and hold that way for d seconds.
            case "look":
                foreach (var turning in H.Party())
                    if (turning is { Alive: true, Handle: SimPartyNpc bot })
                    {
                        var to = Local(e.x, e.z) - bot.Position;
                        bot.SetRotation(MathF.Atan2(to.X, to.Z) + (e.v ? MathF.PI : 0f));
                    }
                BotRotation.HoldFacing(e.d);
                break;
            // Which way it stands for a cast that has no direction of its own in the sheets, though what comes of it does.
            case "turn":
                Enemy(e.a)?.SetRotation(Rot(e.f));
                break;
            case "cast": Cast(e); break;
            case "act": Act(e); break;
            // A cast's own finishing move, where something else does the damage: only the animation.
            case "play": Play(e); break;
            // An animation that is no action's (coming back after a vanish).
            case "line": Enemy(e.a)?.PlayActionTimeline((ushort)e.id); break;
            case "icon":
                if (file!.Markers is { } mk && mk.Icons.ContainsValue(e.id) && Seat(e.who) != null) break;
                if (Anyone(e.who) is { } marked) marked.AttachLockonVfx(e.id);
                break;
            case "tether":
                if (Anyone(e.a) is { } tetherFrom && Anyone(e.b) is { } tetherTo)
                {
                    // One anyone can take: once someone holds it, it is theirs until taken from them.
                    if (file!.Grab.Contains(e.id) && e.a != null)
                    {
                        if (held.TryGetValue(e.a, out var h) && h.Until > Now && h.Tether.IsActive) break;
                        var tether = Tie(e.a, tetherFrom, tetherTo, (ushort)e.id, MathF.Max(0.5f, e.d));
                        if (Seat(e.b) is { } holder) held[e.a] = (tether, holder.Slot, (ushort)e.id, Now + MathF.Max(0.5f, e.d));
                        break;
                    }
                    World.Tether(tetherFrom, tetherTo, (ushort)e.id, MathF.Max(0.5f, e.d));
                }
                break;
            case "status" when e.via != 0:
                foreach (var hurt in Caught(e))
                {
                    if (file!.Piles.TryGetValue(e.id.ToString(), out var pile)) Pile(hurt, e.id, e.d, pile);
                    else H.ApplyStatus(hurt, e.id, e.par, e.d, "left by it", e.inst);
                }
                break;
            case "status":
                if (Enemy(e.who) is { } buffed) { if (e.id <= ushort.MaxValue) buffed.AddStatus((ushort)e.id, e.d, e.par == 0 ? null : (ushort)e.par); }
                else if ((dealtTo.TryGetValue(e, out var dealtSlot) ? H.Party().FirstOrDefault(p => p.Slot == dealtSlot) : Seat(e.who)) is { Alive: true } target)
                {
                    if (file!.Markers is { } handed && handed.Statuses.TryGetValue(e.id.ToString(), out var handedKind))
                    {
                        if (handed.Scripted) SetMarker(target.Slot, handedKind);
                        else if (!markersDealt) DealMarkers();
                        break;
                    }
                    if (BugOf(e.id) is { } caught) { Catch(target, caught, e.d, true); break; }
                    if (file.Trade is { } two && (e.id == two.A || e.id == two.B)) { Colour(target, e.id, Now + e.d); break; }
                    H.ApplyStatus(target, e.id, e.par, e.d, "recording", e.inst);
                    if (file.Fatal.ContainsKey(e.id.ToString())) { fatal[(target.Slot, e.id)] = Now + e.d; fatalFrom[(target.Slot, e.id)] = Now; }
                    if (file.Holders.ContainsValue(e.id)) given.Add((Now, target.Slot, e.id));
                    if (e.id == ConfusedStatus) Confuse(target, e.d);
                }
                break;
            case "unstatus":
                if (e.id > ushort.MaxValue) break;
                if (Enemy(e.who) is { } cleared) cleared.RemoveStatus((ushort)e.id);
                else if (Seat(e.who) is { } freed) { H.RemoveStatus(freed, e.id); bugs.Remove((freed.Slot, e.id)); fatal.Remove((freed.Slot, e.id)); if (file!.Trade is { } both && (e.id == both.A || e.id == both.B)) Uncolour(freed.Slot); }
                break;
            case "map":
                Floor((byte)e.i, e.val);
                break;
            // What the duty tells the arena: some floors break on this rather than on a map effect.
            case "director":
                World.Map.DirectorUpdate(e.id, e.val);
                break;
            // The duty's own state, which some arenas are dressed by (the Weapon's Refrain).
            case "duty":
                Natives.Director.SetDirectorData(1, 0, [(byte)e.val]);
                break;
            case "ctl":
                if (Enemy(e.a) is { } told && e.p is { Length: >= 4 } p) told.ActorControl.Send((uint)e.c, (uint)p[0], (uint)p[1], (uint)p[2], (uint)p[3]);
                break;
            case "state":
                if (e.val != 0 && e.a != null && objects.TryGetValue(e.a, out var thing)) { if (thing.Item1 is var lamp and not 0) H.ObjectControl(lamp, 413, e.val >> 16, e.val & 0xFFFF, 0, 0); break; }
                if (Enemy(e.a) is { } changed)
                {
                    changed.ActorControl.SetModelState((byte)e.model);
                    if (e.anim is { Length: >= 2 } anim) { changed.SetAnimationState(0, (byte)anim[0]); changed.SetAnimationState(1, (byte)anim[1]); }
                }
                break;
            case "say": Say(e); break;
            case "obj":
                if (e.a != null && !objects.ContainsKey(e.a))
                {
                    var at = World3(e.x, e.z);
                    // Left by an attack on a player who stands somewhere else this run: it goes where that attack landed.
                    var placed = false;
                    if (Marked(e.at) is { } locked) { at = locked; placed = true; }
                    else if (e.at != null && Seat(e.at) is { } under) { at = under.Position; at.Y = Middle.Y; placed = true; }
                    // With the party stacked in the recording several attacks landed close together: each thing
                    // left goes with the attack that landed nearest it, and each attack leaves one of a kind.
                    var nearest = placed ? default : aims.Where(x => Now - x.At < 3f && !aimUsed.Contains((x.At, x.Recorded, e.id)))
                        .OrderBy(x => Vector2.Distance(Flat(x.Recorded), Flat(at))).FirstOrDefault();
                    if (nearest.At != 0f && Vector2.Distance(Flat(nearest.Recorded), Flat(at)) < 3f)
                    {
                        at = nearest.Live + (at - nearest.Recorded);
                        aimUsed.Add((nearest.At, nearest.Recorded, e.id));
                        placed = true;
                    }
                    // Dropped where a recorded player stood (an arrow as a debuff ends): under the player playing that part.
                    if (!placed && e.at == null && Now - baseAt > 1f)
                        foreach (var seat in Seats)
                            if (RecordedSpot(seat, e.t) is { } spot && Vector2.Distance(Flat(spot), Flat(at)) < 1f && Seat(seat) is { } dropper)
                            {
                                at = dropper.Position + (at - spot);
                                at.Y = Middle.Y;
                                break;
                            }
                    if (e.y is { } height) at.Y += height;
                    if (e.rel is { } way && e.at != null && Seat(e.at)?.Handle is SimCharacter facer)
                    {
                        var quarter = MathF.PI / 2f;
                        var turned = facer.Rotation + way switch { 1 => MathF.PI, 2 => -quarter, 3 => quarter, _ => 0f };
                        turned = MathF.Round(turned / quarter) * quarter;
                        var u = (turned + MathF.PI) / (2f * MathF.PI) * 65535f;
                        e.rot = (int)(((u % 65535f) + 65535f) % 65535f);
                        if (e.rot == 0) e.rot = 65535;
                    }
                    MakeRoom();
                    var handle = H.SpawnObject(e.id, at, e.rot == 0 ? 0f : e.rot / 65535f * 2f * MathF.PI - MathF.PI, e.lay, e.ev, (ushort)e.tl, (byte)e.tgt, e.val, e.gim);
                    objects[e.a] = (handle, e.id, at);
                    objectSpawned[e.a] = Now;
                    objectRotation[e.a] = e.rot / 65535f * 2f * MathF.PI - MathF.PI;
                    // Two puddles dropped on top of each other blow up at once.
                    if (file!.Puddles.TryGetValue(e.id.ToString(), out var dropped) && !dropped.Alone)
                    {
                        var droppedOn = objects.Where(o => o.Key != e.a && o.Value.Id == e.id && !spent.Contains(o.Key) && Vector2.Distance(Flat(o.Value.At), Flat(at)) < dropped.Radius * 1.8f).Select(o => o.Key).ToList();
                        if (droppedOn.Count > 0) foreach (var k in droppedOn.Append(e.a)) forcedPop.Add(k);
                    }
                    // Arrows dropped on top of each other cancel out: all of them go.
                    if (file!.Teleporters.ContainsKey(e.id.ToString()))
                    {
                        var stacked = objects.Where(o => o.Key != e.a && o.Value.Id == e.id && !spent.Contains(o.Key) && Vector2.Distance(Flat(o.Value.At), Flat(at)) < 1.5f)
                            .Select(o => o.Key).ToList();
                        if (stacked.Count > 0)
                            foreach (var k in stacked.Append(e.a))
                            {
                                spent.Add(k);
                                if (objects[k].Handle is var h and not 0) After(0.3f, () => H.RemoveObject(h));
                            }
                    }
                }
                break;
            case "octl":
                // A puddle's going off is played when it goes off this run, not when the recording's did.
                if (e.a != null && objects.TryGetValue(e.a, out var pud) && file!.Puddles.ContainsKey(pud.Id.ToString())
                    && (spent.Contains(e.a) || e.c == 409 || e.p is { Length: >= 1 } pp && pp[0] == 4)) break;
                if (e.a != null && objects.TryGetValue(e.a, out var lit) && lit.Handle != 0 && e.p is { Length: >= 4 } q)
                    H.ObjectControl(lit.Handle, (uint)e.c, (uint)q[0], (uint)q[1], (uint)q[2], (uint)q[3]);
                break;
            case "walk":
                // The boss walking somewhere (in from its spawn to the middle at the pull). An add that is dead by then does not send the boss instead.
                if ((e.a == null ? ctx.Boss() : Enemy(e.a) ?? (file!.Written && e.a != now?.Boss ? null : ctx.Boss())) is { IsActive: true } walker)
                    walker.MoveTo(Local(e.x, e.z), e.s > 0f ? e.s : 6f, Rot(e.f));
                break;
            case "mark":
                // Where a player stands as their debuff runs out: what it leaves goes there, wherever they go next.
                // "far": whoever stands furthest from an actor right now (Umbra Smash).
                if (e.a != null && e.who == "far" && Enemy(e.b) is { } farFrom)
                {
                    var furthest = H.Party().Where(p => p.Alive).OrderByDescending(p => Vector2.Distance(Flat(p.Position), Flat(farFrom.Position + Middle))).FirstOrDefault();
                    if (furthest == null) break;
                    marks[e.a] = furthest.Position with { Y = Middle.Y };
                    if (!e.v) farFrom.SetRotation(Shapes.Toward(farFrom.Position + Middle, furthest.Position));      // (v: it doesn't turn to them)
                    Log($"mark {e.a}: {furthest.Slot} is the furthest");
                    break;
                }
                if (e.a != null && e.who != null && Seat(e.who) is { } markedSeat)
                {
                    marks[e.a] = markedSeat.Position with { Y = Middle.Y };
                    // l: this far ahead of them (behind, if less than nothing), whichever way they face (a dive that carries on past them).
                    // A bot faces the way it is meant to (f), whatever it was turned to hit as this came.
                    if (e.l != 0f && markedSeat.Handle is SimCharacter ahead)
                    {
                        var facing = World.Party.IsBotDriven(ahead) ? Rot(e.f) : ahead.Rotation;
                        marks[e.a] += new Vector3(MathF.Sin(facing), 0f, MathF.Cos(facing)) * e.l;
                    }
                }
                break;
            case "spot":
                if (e.who != null)
                {
                    // A spot can be where a mark was taken (a player held where they stood when something picked them).
                    var spotAt = e.at != null && e.at.StartsWith("mark:") && marks.TryGetValue(e.at[5..], out var markedAt) ? markedAt : World3(e.x, e.z);
                    // At a pool a head left: where it really is, which is wherever the head was touched.
                    if (e.at != null && e.at.StartsWith("pool:") && pools.TryGetValue(e.at[5..], out var pool)) spotAt = pool.At + Middle;
                    // Taking one or two tethers and then holding them on the spot, or holding one until someone takes it
                    // and only then going to the spot: worked out as it goes (Holds).
                    if (e.at != null && (e.at.StartsWith("take:") || e.at.StartsWith("leave:")))
                        holds[Part(e.who)] = (e.at.StartsWith("take:"), e.at[(e.at.IndexOf(':') + 1)..].Split(','), e.f > 0f ? e.f : 3.6f, spotAt, Now + MathF.Max(0.1f, e.d));
                    else holds.Remove(Part(e.who));
                    // Behind an enemy facing whoever it picked (Damning Edict): the spot, or if that is in front of it, as far across its back.
                    // (v: straight across from it instead, where either side of the room will do.)
                    if (e.at != null && e.at.StartsWith("back:") && Enemy(e.at[5..]) is { } turnedOn)
                    {
                        var ahead = Shapes.Direction(turnedOn.Rotation);
                        var root = turnedOn.Position + Middle;
                        if (e.v && Vector3.Dot(spotAt - root, ahead) > 0f) spotAt = root * 2f - spotAt;
                        var depth = Vector3.Dot(spotAt - root, ahead);
                        if (depth > -3f) spotAt -= ahead * (depth + 3f);
                        var off = Flat(spotAt) - Flat(Middle);
                        if (off.Length() > 18f) { off = Vector2.Normalize(off) * 18f; spotAt = new Vector3(Middle.X + off.X, spotAt.Y, Middle.Z + off.Y); }
                    }
                    spots[Part(e.who)] = (spotAt, Now + MathF.Max(0.1f, e.d));
                    // Worked out ahead to be safe from what comes (the tower sets): held exactly, not nudged.
                    if (e.rel is 1 or 2 or 3) trusted[Part(e.who)] = Now + MathF.Max(0.1f, e.d);
                    else trusted.Remove(Part(e.who));
                    // ...unless something really is about to land there (left by a player who went another way).
                    if (e.rel == 2) wary.Add(Part(e.who)); else wary.Remove(Part(e.who));
                    if (e.rel == 3) pinned.Add(Part(e.who)); else pinned.Remove(Part(e.who));
                    // One of several tethers from the same enemy is fetched at once, not at the last moment.
                    if (e.s > 0f && !(e.at is { } fetched && fetched.Contains('#'))) spotBy[Part(e.who)] = Now + e.s;
                    else spotBy.Remove(Part(e.who));
                }
                break;
            case "face":
                if (Seat(e.who) is { Handle: SimCharacter turner } turned_ && (!turned_.IsLocal || AnoMech.Core.SimObjects.DebugBotControl.Enabled)) turner.SetRotation(Rot(e.f));
                break;
            case "pop":
                PopAll(e.id);
                break;
            case "expire":
                // Out of time with it still on (Primordial Crust not taken off).
                if (Seat(e.who) is { Alive: true, Handle: SimCharacter late } lateOne && late.HasStatus((ushort)e.id)) H.Kill(lateOne, e.text ?? "ran out of time");
                break;
            // A bot braces itself against what is about to throw it (Arm's Length, Surecast); a player has to do it themselves.
            case "brace":
                if (Seat(e.who) is { Alive: true, IsLocal: false, Handle: SimPartyNpc braced } bracing)
                {
                    var caster_ = bracing.Slot is "H1" or "H2" or "D4";
                    braced.UseAction(caster_ ? 7559u : 7548u);
                    if (!Immune(bracing)) H.ApplyStatus(bracing, caster_ ? 160u : 1209u, 0, 6f, "braced");
                }
                break;
            case "must":
                Must(e);
                break;
            // These two are to touch (their colours change hands), within d; and who should be holding the first by now.
            case "meet":
                if (e.who != null && e.on != null) meeting.Add((e.who, e.on, Now + e.d));
                break;
            case "recast": Recast(e); break;
            case "handon": HandOn(e); break;
            // Two tied together until they come close (n: "near") or get far enough apart ("far"): Hello, World's tethers.
            case "bond":
                if (Anyone(e.who) is { } bondFrom && Anyone(e.b) is { } bondTo)
                    bonds.Add((e, World.Tether(bondFrom, bondTo, (ushort)e.id, MathF.Max(0.5f, e.d) + 1f), Now + e.d));
                break;
            case "screen": Screen(e); break;
            // Hello, Near or Distant World: off whoever holds it, then on to the nearest or furthest from them, and again from there.
            case "hello": if (e.who != null) Hello(e, Part(e.who), 0); break;
            // Walked off by a debuff, whether they like it or not: at someone (v) or away from them, d yalms at walking pace.
            case "march":
                if (Seat(e.who) is { Alive: true, Handle: SimCharacter led } marcher && Seat(e.on) is { } beacon && beacon.Slot != marcher.Slot)
                {
                    var (own, theirs) = (marcher.Position, beacon.Position);
                    var gap = Vector2.Distance(Flat(own), Flat(theirs));
                    var far = e.v ? MathF.Min(e.d, gap) : e.d;
                    if (far > 0.2f) led.Push((e.v ? own * 2f - theirs : theirs) - Middle, far, far / 6f);
                }
                break;
            // Swallowed (a doll by a tornado): it had better be nearly dead.
            case "feed":
                if (Enemy(e.a) is { IsActive: true } meal && Info(e.a) is { } eaten)
                {
                    var all = addsUp.Where(x => x.Base == eaten.Base).Sum(x => x.Hp) * 1_000_000f * Math.Clamp(GauntletCore.Store.HpScalePercent, 1f, 1000f) / 100f;
                    var share = GauntletCore.Training.Armed && all > 0f ? GauntletCore.Training.HpOf(eaten.Base) / all : 0f;
                    Log($"{e.a} swallowed with {share:P0} left");
                    if (share > e.s) foreach (var one in H.Party().Where(p => p.Alive)) H.Strike(7, one.Position, 0f, false, [(one, 100f)], e.text ?? "swallowed with too much health");
                }
                // Killed instead of fed: that is the end of it too.
                else if (Info(e.a) is { } dead && GauntletCore.Training.Armed && GauntletCore.Training.MaxOf(dead.Base) > 0 && GauntletCore.Training.HpOf(dead.Base) == 0)
                    foreach (var one in H.Party().Where(p => p.Alive)) H.Kill(one, "a doll was killed, not swallowed");
                break;
            case "lbfull":
                World.Party.LimitBreak.Set(3f);
                break;
            case "lb":
                if (e.n == "heal") HealerLimitBreak(); else TankLimitBreak();
                break;
            // Where each stands now, to be put back there later ("rewind").
            case "save":
                foreach (var seat in e.hits ?? [])
                    if (Seat(seat) is { Alive: true } here)
                    {
                        stood[here.Slot] = here.Position - Middle;
                        World.PlaceGroundVfx(e.id, here.Position - Middle);
                    }
                break;
            case "rewind":
                foreach (var (slot, at) in stood)
                    if (H.Party().FirstOrDefault(p => p.Slot == slot) is { Alive: true, Handle: SimCharacter taken } back)
                        if (e.id > 0) taken.CarryTo(at, (ushort)e.id); else taken.TeleportTo(new Placement(at, taken.Rotation));
                break;
            case "bind": Bind(e); break;
            case "leash": if (e.a != null) leashes[e.a] = (e, null, ""); break;
            case "lock": Lock(e); break;
            case "settle": Settle(); break;
            case "head":
                if (e.a != null) flying.Add(new Flying { Key = e.a, Side = e.f, Off = Now, Out = Now + e.d });
                break;
            // Something on the floor that is only seen.
            case "vfx":
                World.PlaceGroundVfx(e.id, Local(e.x, e.z));
                break;
            case "front":
                front = e.f;
                break;
            case "hold":
                holdFacing = e.v ? e.f : null;
                break;
            case "zone":
                // Left where something was dropped.
                if (Marked(e.at) is { } droppedAt) { e = e.Copy(); (e.x, e.z) = (droppedAt.X, droppedAt.Z); }
                if (e.a != null) zones[e.a] = (e, Now, e.d > 0f ? Now + e.d : float.MaxValue);
                break;
            case "unzone":
                if (e.a != null) zones.Remove(e.a);
                break;
            // A pool that takes a debuff (id) off the first to step in it, and is gone with it (Wings of Salvation).
            case "wash":
                if (Marked(e.at) is { } washAt) washing.Add((washAt, e.s, e.id, Now + e.d, e.a));
                break;
            case "unobj":
                if (e.a != null && objects.Remove(e.a, out var gone) && gone.Handle != 0) H.RemoveObject(gone.Handle);
                break;
        }
    }

    private static Event Moved(Event e, Event to) => new()
    {
        t = e.t, k = e.k, a = e.a, x = to.x, z = to.z, f = to.f, tg = e.tg, hid = e.hid, boss = e.boss, list = e.list, df = e.df, model = e.model, anim = e.anim,
    };

    private void Spawn(Event e)
    {
        if (e.a == null || Info(e.a) is not { } info) return;
        if (live.TryGetValue(e.a, out var there))
        {
            // Already standing there since the end of the last stretch (Bahamut, come down as Nael falls), and theirs to fight from now on.
            if (e.tg && !e.hid && !info.Hidden && !info.Add && info.HpMillions > 0f && there.IsActive && ctx.Boss() != there && !file!.Gates.ContainsKey($"{info.Base:X}")) Adopt(there, info);
            return;
        }
        // The fight's first boss is the one the run already put in.
        if (e.boss && ctx.Boss() is { IsActive: true } first && (segment == 0 || first.BNpcBaseId == info.Base))
        {
            live[e.a] = first;
            // Started part-way in, it is still where the pull puts it: over to where this stretch has it.
            if (file!.Written && baseAt + e.t < startedAt) first.SetPosition(new Placement(Local(e.x, e.z), Rot(e.f)));
            Adopt(first, info);
            return;
        }
        spawnOf[e.a] = e;
        if (toSpawn.All(x => x.a != e.a)) toSpawn.Add(e);
    }

    private void FlushSpawns(int most)
    {
        for (var n = 0; n < most && toSpawn.Count > 0; n++)
        {
            var e = toSpawn[0];
            toSpawn.RemoveAt(0);
            SpawnNow(e);
        }
    }

    // A spawn the game dropped (it never arrived) is sent again, where the actor should be by now.
    private void Retry(float delta)
    {
        if ((sinceRetry += delta) < 0.5f) return;
        sinceRetry = 0f;
        foreach (var (key, enemy) in live.ToList())
        {
            if (enemy.IsActive || !spawnOf.TryGetValue(key, out var spawn) || respawns.GetValueOrDefault(key) >= 4) continue;
            respawns[key] = respawns.GetValueOrDefault(key) + 1;
            respawnAt[key] = (enemy.Position, enemy.Rotation);
            live.Remove(key);
            try { enemy.Despawn(); } catch (Exception) { }
            Log($"{key} ({Info(key)?.Name}) never arrived; sending it again");
            toSpawn.Add(spawn);
        }
    }

    private void SpawnNow(Event e)
    {
        if (e.a == null || Info(e.a) is not { } info || live.ContainsKey(e.a)) return;
        var placement = respawnAt.Remove(e.a, out var again) ? new Placement(again.At, again.Rotation) : new Placement(Local(e.x, e.z), Rot(e.f));
        var spawned = World.SpawnEnemy(new EnemySpawnConfig(
            BNpcBaseId: info.Base,
            NameId: NameId(info.Name),
            Level: 100,
            Targetable: e.tg,
            EnemyList: e.tg || e.list ? EnemyListMode.Always : EnemyListMode.Never,
            // Hidden until it pops in (a dragon, a copy of Nael): loaded unseen, shown by its pop-in control (36).
            Visibility: (e.df & 0x20) != 0 ? SpawnVisibility.HiddenUntilPopIn : e.hid ? SpawnVisibility.InvisibleHelper : SpawnVisibility.Visible,
            Placement: placement,
            DisplayFlags: e.df != 0 ? e.df : null,
            InitialModeAttributeFlags: info.Parts >= 0 ? (byte)info.Parts : null,
            Statuses: info.Wears.Length > 0 ? info.Wears.Select(w => new SpawnStatus((ushort)w[0], (ushort)w[1])).ToList() : null,
            Appearance: info.Copies is { } whose && Seat(owners.GetValueOrDefault(whose, whose))?.Handle is SimCharacter model ? Likeness.Of(model)
                : info.Hand != 0 || info.Dress.Length > 0 ? new NpcAppearance(MainHand: info.Hand, Equipment: info.Dress) : null,
            ModelScale: info.Scale,
            ModelState: (byte)e.model));
        if (spawned == null) { Log($"{e.t:0.00} could not spawn {info.Name} (base {info.Base:X})"); return; }
        live[e.a] = spawned;
        if (e.tg) Adopt(spawned, info);
    }

    private static bool Directional(uint actionId)
        => Natives.Data.Action(actionId) is { } row && (int)row.CastType is 3 or 4 or 8 or 11 or 12 or 13;

    private void Cast(Event e)
    {
        Pick(e);
        if (Enemy(e.a) is not { } caster || Natives.Data.Action(e.id) == null) return;
        var target = Anyone(e.on);
        var rotation = Rot(e.f);
        if (file != null && file.Actions.TryGetValue(e.id.ToString(), out var castInfo) && castInfo.AimFirst && Aimed(e) is { } aimed)
        {
            rotation = Shapes.Toward(caster.Position + Middle, aimed.Position);
            if (e.a != null) castTarget[e.a] = (Now + e.s + 1.5f, e.id, aimed.Slot);
            if (castInfo.Voke && aimed.Slot is "T1" or "T2") Swap(aimed.Slot, e.s);
        }
        // Baited: it picks someone at random as the cast starts and turns to face them; the cleave goes
        // out its front, or (Behind) out its back.
        if (file != null && file.Actions.TryGetValue(e.id.ToString(), out var baited) && baited.Bait.Length > 0
            && H.Party().Where(p => p.Alive).ToList() is { Count: > 0 } baiters)
        {
            var picked = baiters[H.Random(baiters.Count)];
            var from = caster.Position + Middle;
            if (Vector2.DistanceSquared(Flat(from), Flat(picked.Position)) > 0.04f)
                rotation = Shapes.Toward(from, picked.Position) + (baited.Bait == "away" ? MathF.PI : 0f);
            Log($"{Name(e.id)} from ({from.X - Middle.X:0.#},{from.Z - Middle.Z:0.#}) baited by {picked.Slot} ({baited.Bait})");
        }
        // A dive on whoever was marked for it (v): it turns to them as the cast starts and holds that line.
        if (e.v && Aimed(e) is { } marked)
        {
            var from = caster.Position + Middle;
            if (Vector2.DistanceSquared(Flat(from), Flat(marked.Position)) > 0.04f) rotation = Shapes.Toward(from, marked.Position);
            target = null;
        }
        // Something with a direction is cast facing that way, so its marker and its animation point where it hits.
        if (e.like != null && aimKept.TryGetValue(e.like, out var again)) rotation = again.Rotation;
        if (Directional(e.id) || e.like != null)
        {
            caster.SetRotation(rotation);
            // Aimed at a player (the tank's cleave): it keeps turning to them all through the cast and
            // goes off at wherever they are when it lands. Anything else holds the way it was cast.
            // A baited one (no player it is aimed at) holds the way it turned to its baiter.
            if (file != null && file.Actions.TryGetValue(e.id.ToString(), out var aimInfo) && aimInfo.AimFirst && aimInfo.Bait.Length == 0 && e.a != null) tracking[e.a] = (Now + e.s + 0.5f, e);
            else if (e.a != null) castAim[e.a] = (Now + e.s + 1f, rotation);
        }
        caster.Casting.NativeCast(e.id, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, e.od, e.s, interruptible: false,
            rotation: rotation, position: caster.Position, targetId: (target ?? caster).GameObjectId);
    }

    // ---- an action going out: its animation from the recorded actor, and its damage on whoever
    // its area catches now.
    private readonly record struct Area(string Kind, Vector3 At, float Rotation, float Radius, float Inner, float Length, float HalfWidth, float HalfAngle);

    private static readonly Regex Fan = new(@"fan_?(\d{2,3})", RegexOptions.Compiled | RegexOptions.IgnoreCase);

    // Where the caster will have been put by the time of this one, when that is still to come: until then it stands
    // where its last attack left it, which says nothing about this one.
    private Vector3? PutBefore(Event e)
    {
        if (now == null || e.a == null || now.Source?.StartsWith("written/") != true) return null;
        Event? last = null;
        for (var i = next; i < now.Events.Count && now.Events[i].t <= e.t && !ReferenceEquals(now.Events[i], e); i++)
            if (now.Events[i].k == "put" && now.Events[i].a == e.a) last = now.Events[i];
        return last == null || !string.IsNullOrEmpty(last.at) || last.l > 0f || Fixed(e.a) && !last.v || LeftSpot(last) != null ? null : World3(last.x, last.z);
    }

    private Area AreaOf(Event e, ActionInfo info, SimEnemy caster, Actor? main)
    {
        // A caster put on a player this run acts from where it was put, not where the recorded one stood.
        // A written fight's attacks go off from wherever their caster is (a boss dragged between spots).
        // A written fight that leaves the spot out (0, 0) means wherever the caster is now.
        var moved = PutBefore(e);
        var at = moved != null && (e.x == 0f && e.z == 0f || e.a != null && follows.ContainsKey(e.a)) ? moved.Value : e.a != null && (follows.ContainsKey(e.a) || now?.Source?.StartsWith("written/") == true && e.x == 0f && e.z == 0f) ? caster.Position + Middle : World3(e.x, e.z);
        var rotation = Rot(e.f);
        var aimed = e.ax is { } ax && e.az is { } az ? World3(ax, az) : (Vector3?)null;
        byte castType = 1, range = 0, width = 0;
        var omen = "";
        // The shape from the game's data through Natives (the headless harness answers it too); the
        // telegraph's file only from the game's own sheet.
        if (Natives.Data.Action(e.id) is { } shape)
        {
            castType = (byte)shape.CastType; range = shape.EffectRange; width = shape.XAxisModifier;
        }
        try
        {
            if (Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>()?.GetRowOrDefault(e.id) is { } row && row.Omen.RowId != 0)
                omen = ctx.Runner.OmenPath?.Invoke(row.Omen.RowId) ?? "";
        }
        catch (Exception) { }
        var hitbox = Info(e.a)?.Radius ?? 0f;
        var onTarget = main?.Position ?? aimed ?? at;
        var area = castType switch
        {
            2 => new Area("circle", onTarget, rotation, range, 0f, 0f, 0f, 0f),
            7 => new Area("circle", aimed ?? onTarget, rotation, range, 0f, 0f, 0f, 0f),
            5 or 6 => new Area("circle", at, rotation, MathF.Max(range + hitbox, info.Far + 0.3f), 0f, 0f, 0f, 0f),
            3 or 13 => new Area("cone", at, rotation, 0f, 0f, MathF.Max(range + hitbox, info.Far + 0.3f), 0f,
                Fan.Match(omen) is { Success: true } fan && float.TryParse(fan.Groups[1].Value, out var whole) && whole is >= 10f and <= 360f
                    ? whole / 2f
                    : new[] { 15f, 22.5f, 30f, 45f, 60f, 90f, 135f, 180f }.First(a => a >= MathF.Max(info.Most == 0 ? 45f : 10f, info.Angle) || a >= 180f)),
            4 => new Area("rect", at, rotation, 0f, 0f, MathF.Max(range + hitbox, info.Far + 0.3f), MathF.Max(0.5f, width / 2f), 0f),
            8 => new Area("rect", at, main != null ? Shapes.Toward(at, main.Position) : rotation, 0f, 0f,
                main != null ? Vector3.Distance(at, main.Position) + 1f : range, MathF.Max(0.5f, width / 2f), 0f),
            10 => new Area("donut", at, rotation, MathF.Max(range + hitbox, info.Far + 0.3f),
                info.Most > 0 && info.Near > 1.5f ? MathF.Floor(info.Near - 0.5f) : MathF.Max(1f, range * 0.4f), 0f, 0f, 0f),
            11 => new Area("cross", at, rotation, 0f, 0f, range + hitbox, MathF.Max(0.5f, width / 2f), 0f),
            12 => new Area("rect2", at, rotation, 0f, 0f, range + hitbox, MathF.Max(0.5f, width / 2f), 0f),
            _ => new Area("single", onTarget, rotation, 0f, 0f, 0f, 0f, 0f),
        };
        // Hand corrections from the fight's own file.
        if (info.Kind.Length > 0 && info.Kind != "charge") area = area with { Kind = info.Kind };
        // A charge from where its caster stood to a spot.
        else if (info.Kind == "charge" && aimed is { } end) area = area with { Kind = "rect", At = at, Rotation = Shapes.Toward(at, end), Length = Vector3.Distance(at, end) + 0.5f };
        if (e.a != null && castAim.TryGetValue(e.a, out var locked) && Now <= locked.Until && area.Kind is "cone" or "rect" or "rect2" or "cross")
            area = area with { Rotation = locked.Rotation };
        else if (info.AimFirst && main != null && Vector3.DistanceSquared(at, main.Position) > 0.25f) area = area with { Rotation = Shapes.Toward(at, main.Position) };
        // A cone or line the recording pointed at a player points at whoever has that part now, where they stand.
        else if (main != null && area.Kind is "cone" or "rect" or "rect2" && Vector3.DistanceSquared(at, main.Position) > 0.25f
                 && RecordedSpot(e.on is "MT" or "OT" && e.hits is { Length: > 0 } ? e.hits[0] : MainOf(e), e.t) is { } spotThen
                 && Vector2.DistanceSquared(Flat(spotThen), Flat(at)) > 0.25f
                 && MathF.Abs(Turn(Shapes.Toward(at, spotThen) - rotation)) < 25f * MathF.PI / 180f)
            area = area with { Rotation = Shapes.Toward(at, main.Position) };
        if (info.Behind && area.Kind is "cone" or "rect") area = area with { Rotation = area.Rotation + MathF.PI };
        if (info.Skew != 0f) area = area with { Rotation = area.Rotation - info.Skew * MathF.PI / 180f };
        if (info.Centre == "caster") area = area with { At = at };
        else if (info.Centre == "target") area = area with { At = onTarget };
        else if (info.Centre == "aimed" && aimed is { } spot) area = area with { At = spot };
        if (Marked(e.at) is { } onMark) area = area with { At = onMark };
        if (info.Radius > 0f) area = area with { Radius = info.Radius };
        if (info.Inner > 0f) area = area with { Inner = info.Inner };
        if (info.Length > 0f) area = area with { Length = info.Length };
        if (info.HalfWidth > 0f) area = area with { HalfWidth = info.HalfWidth };
        if (info.HalfAngle > 0f) area = area with { HalfAngle = info.HalfAngle };
        // Which tiles: the way it is cast (0 or 90) says.
        if (area.Kind == "cells") area = area with { At = Middle, Rotation = Rot(e.f), Inner = info.Inner };
        if (area.Kind == "checker") area = area with { At = Middle, Radius = 0f, Inner = MathF.Abs(e.f) > 45f ? 1f : 0f };
        // Again where an earlier one went; until that one has gone off nobody can know where.
        if (e.like != null)
            area = aimKept.TryGetValue(e.like, out var before) ? area with { At = before.At, Rotation = before.Rotation - e.spin * MathF.PI / 180f } : area with { Kind = "none" };
        if (described.Add(e.id))
            Log($"action {e.id} \"{info.Name}\": cast type {castType} range {range} width {width} omen '{omen}' -> {area.Kind} r {area.Radius:0.#} inner {area.Inner:0.#} len {area.Length:0.#} half-width {area.HalfWidth:0.#} half-angle {area.HalfAngle:0.#}; "
                + $"seen {info.Percent:0}% / tank {info.TankPercent:0}%, most {info.Most} hit, angle {info.Angle:0} near {info.Near:0.#} far {info.Far:0.#}");
        return area;
    }

    private static float Turn(float radians)
    {
        while (radians > MathF.PI) radians -= 2f * MathF.PI;
        while (radians < -MathF.PI) radians += 2f * MathF.PI;
        return radians;
    }

    private static bool Inside(Area area, Vector3 point)
    {
        MechanicDef Shape(int shape, float size = 0f, float donut = 0f, float length = 0f, float w = 0f)
            => new() { Shape = shape, AoeSize = size, Donut = donut, Length = length, Width = w };
        return area.Kind switch
        {
            "circle" => Shapes.Contains(Shape(0, area.Radius), area.At, area.Rotation, point),
            "donut" => Shapes.Contains(Shape(0, area.Radius, area.Inner), area.At, area.Rotation, point),
            // (Inner: not on whoever stands right where it starts.)
            "cone" => (area.Inner <= 0f || Vector2.Distance(Flat(area.At), Flat(point)) >= area.Inner) && Shapes.Contains(Shape(2, length: area.Length, w: area.HalfAngle), area.At, area.Rotation, point),
            "rect" => Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation, point),
            "rect2" => Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation, point)
                       || Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation + MathF.PI, point),
            "cross" => Enumerable.Range(0, 4).Any(q => Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation + q * MathF.PI / 2f, point)),
            // A chequered floor: tiles HalfWidth across either way from the middle of the room, every other one (Inner 0
            // or 1: which); Radius is how far past its edges counts.
            "checker" => Checkered(area, point),
            "cells" => Celled(area, point),
            _ => false,
        };
    }

    private static bool Checkered(Area area, Vector3 point)
    {
        var size = area.HalfWidth * 2f;
        bool Hot(float x, float z) => ((int)MathF.Floor(x / size) + (int)MathF.Floor(z / size) & 1) == (int)area.Inner;
        var (px, pz) = (point.X - area.At.X, point.Z - area.At.Z);
        var by = area.Radius;
        return Hot(px, pz) || by > 0f && (Hot(px + by, pz) || Hot(px - by, pz) || Hot(px, pz + by) || Hot(px, pz - by));
    }

    // ---- two colours that change hands when one of each touch (Clawbound and Fangbound)
    private readonly Dictionary<string, (uint Is, float Until, float Free)> colours = new();
    private readonly List<(string A, string B, float Until)> meeting = new();

    private void Colour(Actor who, uint status, float until)
    {
        if (file!.Trade is not { } trade || who.Handle is not SimCharacter body) return;
        foreach (var old in new[] { trade.A, trade.B }) if (old != status && body.HasStatus((ushort)old)) H.RemoveStatus(who, old);
        colours[who.Slot] = (status, until, colours.TryGetValue(who.Slot, out var had) ? had.Free : 0f);
        H.ApplyStatus(who, status, 0, until - Now, "bound");
        var red = status == trade.A;
        if (Enemy(red ? trade.ToA : trade.ToB) is { } eye) lines[who.Slot] = Tie($"TRADE{who.Slot}", body, eye, (ushort)(red ? trade.LineA : trade.LineB), until - Now);
    }
    private readonly Dictionary<string, SimTether> lines = new();

    private void Uncolour(string slot)
    {
        colours.Remove(slot);
        if (lines.Remove(slot, out var line)) try { line.Despawn(); } catch (Exception) { }
    }

    private void Trades(IReadOnlyList<Actor> party)
    {
        if (file!.Trade is not { } trade || colours.Count == 0) return;
        foreach (var slot in colours.Keys.ToList())
            if (colours[slot].Until <= Now || party.FirstOrDefault(p => p.Slot == slot) is not { Alive: true }) Uncolour(slot);
        foreach (var a in party.Where(p => colours.TryGetValue(p.Slot, out var c) && c.Is == trade.A && c.Free <= Now).ToList())
        {
            if (party.Where(p => colours.TryGetValue(p.Slot, out var c) && c.Is == trade.B && c.Free <= Now && Vector2.Distance(Flat(p.Position), Flat(a.Position)) <= trade.Touch)
                    .OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(a.Position))).FirstOrDefault() is not { } b) continue;
            var (ua, ub) = (colours[a.Slot].Until, colours[b.Slot].Until);
            foreach (var one in new[] { a, b })
            {
                if (lines.Remove(one.Slot, out var line)) try { line.Despawn(); } catch (Exception) { }
                colours[one.Slot] = colours[one.Slot] with { Free = Now + trade.Seconds };
                H.ApplyStatus(one, trade.Lock, 0, trade.Seconds, "bound");
            }
            Colour(a, trade.B, ub);
            Colour(b, trade.A, ua);
            Log($"{a.Slot} and {b.Slot} touched: {b.Slot} has {trade.A} now");
            meeting.RemoveAll(m => m.A == a.Slot && m.B == b.Slot || m.A == b.Slot && m.B == a.Slot);
        }
    }

    // Somebody swapped with someone else than was planned, or with nobody: from here on each plays the part of what they hold.
    private void Recast(Event e)
    {
        if (file!.Trade is not { } trade || now == null || e.hits == null) return;
        meeting.Clear();
        var (planned_, reds) = (e.hits.ToHashSet(), colours.Where(c => c.Value.Is == trade.A).Select(c => c.Key).ToHashSet());
        var (missing, extra) = (e.hits.Where(s => !reds.Contains(s) && colours.ContainsKey(s)).ToList(), reds.Where(s => !planned_.Contains(s)).ToList());
        for (var i = 0; i < Math.Min(missing.Count, extra.Count); i++)
        {
            var (a, b) = (missing[i], extra[i]);
            string Other(string slot) => slot == a ? b : slot == b ? a : slot;
            Log($"{b} still holds what {a} was to have: they play each other's part");
            Switch(spots, a, b); Switch(spotBy, a, b); Switch(trusted, a, b);
            foreach (var x in now.Events)
            {
                if (x.t < e.t - 0.05f || x.t > e.t + e.d || x.k is "status" or "unstatus") continue;
                if (x.on != null) x.on = Other(x.on);
                if (x.who != null) x.who = Other(x.who);
                if (x.seat != null) x.seat = Other(x.seat);
                if (x.at != null) x.at = Other(x.at);
                if (x.hits is { Length: > 0 and < 8 }) x.hits = x.hits.Select(Other).ToArray();
                if (x.gives != null) x.gives = x.gives.Select(g => g.Length > 0 && g[0] is { } first ? g.Select((v, n) => n == 0 ? (object)Other(first.ToString()!) : v).ToArray() : g).ToArray();
            }
        }
    }

    private static void Switch<T>(Dictionary<string, T> of, string a, string b)
    {
        var (hadA, hadB) = (of.Remove(a, out var wasA), of.Remove(b, out var wasB));
        if (hadA) of[b] = wasA!;
        if (hadB) of[a] = wasB!;
    }

    // The bots go round anybody they must not touch.
    private readonly HashSet<string> aside = new();
    private readonly Dictionary<string, Vector2> heading = new();
    private readonly Dictionary<string, (Vector2 At, float When, Vector2 Speed)> paces = new();
    private readonly Dictionary<string, (Vector2 Way, float At)> turned = new();
    private void KeepApart(IReadOnlyList<Actor> party)
    {
        if (ctx.Bots == null) return;
        foreach (var p in party)
        {
            var at = Flat(p.Position);
            if (!paces.TryGetValue(p.Slot, out var was)) { paces[p.Slot] = (at, Now, Vector2.Zero); continue; }
            var gone = Now - was.When;
            if (gone < 0.2f) continue;
            var pace = (at - was.At) / gone;
            paces[p.Slot] = (at, Now, pace.Length() > 12f ? Vector2.Zero : pace);
        }
        // How near these two may come: 0 for as near as they like.
        float Keep(Actor a, Actor b)
        {
            var keep = 0f;
            foreach (var bug in file!.Bugs)
                {
                if (bug.Clash <= 0f || !bugs.ContainsKey((a.Slot, bug.Status)) && !bugs.ContainsKey((b.Slot, bug.Status))) continue;
                var (has, other) = bugs.ContainsKey((a.Slot, bug.Status)) ? (a, b) : (b, a);
                if (bug.Not.Any(n => bugs.ContainsKey((other.Slot, n)))) keep = MathF.Max(keep, bug.Clash);
                // Nobody without one picks up a stray one either, only the one meant for them.
                else if (!bugs.ContainsKey((other.Slot, bug.Status)) && !(planned.TryGetValue(a.Slot, out var ga) && planned.TryGetValue(b.Slot, out var gb) && Vector3.Distance(ga, gb) < bug.Touch)) return -bug.Touch;
            }
            // A pair that goes off as it touches: not until it is their turn to (their places next to each other).
            foreach (var c in file.Contacts)
                if (c.Same && (fatal.TryGetValue((a.Slot, c.A), out var ends) && fatal.TryGetValue((b.Slot, c.B), out var with_) || fatal.TryGetValue((b.Slot, c.A), out ends) && fatal.TryGetValue((a.Slot, c.B), out with_)) && MathF.Abs(ends - with_) < 1.5f
                    && !(planned.TryGetValue(a.Slot, out var pa) && planned.TryGetValue(b.Slot, out var pb) && Vector3.Distance(pa, pb) < c.Touch * 1.5f)) keep = MathF.Max(keep, c.Touch);
            if (file.Trade is { } trade && colours.TryGetValue(a.Slot, out var ca) && colours.TryGetValue(b.Slot, out var cb) && ca.Is != cb.Is
                && MathF.Max(ca.Free, cb.Free) < Now + 0.7f && !meeting.Any(m => m.A == a.Slot && m.B == b.Slot || m.A == b.Slot && m.B == a.Slot)) keep = MathF.Max(keep, trade.Touch);
            return keep;
        }
        foreach (var bot in party)
        {
            if (!bot.Alive || bot.IsLocal || bot.Handle is not SimPartyNpc || !planned.TryGetValue(bot.Slot, out var goal)) { aside.Remove(bot.Slot); continue; }
            var at = Flat(bot.Position);
            // Off to a real player it is to swap with, wherever they are; two bots have their own place for it.
            meeting.RemoveAll(m => m.Until < Now);
            var swap = meeting.FirstOrDefault(m => m.A == bot.Slot || m.B == bot.Slot);
            var led = false;
            if (swap.A != null && party.FirstOrDefault(p => p.Slot == (swap.A == bot.Slot ? swap.B : swap.A)) is { Alive: true } partner && (partner.IsLocal || partner.Handle is not SimPartyNpc))
            {
                goal = partner.Position;
                led = true;
            }
            var to = Flat(goal) - at;
            var far = to.Length();
            Vector2? instead = null;
            // One gives way to another by their place on the list, or two of them would dance round each other; everybody goes
            // round somebody standing where they belong, or a real player.
            bool There(Actor o) => planned.TryGetValue(o.Slot, out var og) && Vector2.Distance(Flat(og), Flat(o.Position)) < 0.4f;
            bool Yields(Actor o, float keep) => o.IsLocal || o.Handle is not SimPartyNpc || There(o) && !There(bot) || string.CompareOrdinal(o.Slot, bot.Slot) < 0 && !There(bot)
                                                || Vector2.Distance(Flat(o.Position), at) < keep + 0.35f;
            var others = party.Where(o => o.Alive && o.Slot != bot.Slot).Select(o => (Who: o, Keep: Keep(bot, o)))
                .Where(o => o.Keep != 0f && Vector2.Distance(Flat(o.Who.Position), at) < 9f && Yields(o.Who, MathF.Abs(o.Keep))).ToList();
            if (others.Count > 0)
            {
                var straight = far > 0.15f ? to / far : Vector2.Zero;
                float Cost(Vector2 way, float length)
                {
                    var cost = 0f;
                    foreach (var (who, keep_) in others)
                    {
                        // (a stray pass takes a moment's touch: that one only matters a little)
                        var stray = keep_ < 0f;
                        var touch = MathF.Abs(keep_);
                        var keep = touch + (stray ? 0.1f : 0.55f);
                        var gap = Flat(who.Position) - at;
                        var theirs = paces.TryGetValue(who.Slot, out var pace) ? pace.Speed : Vector2.Zero;
                        if (who.Handle is SimPartyNpc && !who.IsLocal && planned.TryGetValue(who.Slot, out var og))
                            theirs = (aside.Contains(who.Slot) && heading.TryGetValue(who.Slot, out var hd) ? hd : Flat(og)) - Flat(who.Position) is var line && line.Length() > 0.3f ? line / line.Length() * 7f : Vector2.Zero;
                        // (a bot that has all but got there will stop there)
                        var theirGoal = who.Handle is SimPartyNpc && !who.IsLocal && planned.TryGetValue(who.Slot, out var tg) ? Vector2.Distance(Flat(tg), Flat(who.Position)) : 99f;
                        for (var t = 0.1f; t <= 0.81f; t += 0.1f)
                        {
                            var step = way * MathF.Min(7f * t, length);
                            var them = theirs * t;
                            if (them.Length() > theirGoal && them.Length() > 0f) them *= theirGoal / them.Length();
                            var near = (gap + them - step).Length();
                            if (near < keep) cost += (keep - near) * (stray ? 5f : near < touch + 0.1f ? 30f : 8f) * (1.1f - t);
                        }
                    }
                    var end = at + way * MathF.Min(length, 2f);
                    if (!ClearOfZones(new Vector3(end.X, goal.Y, end.Y), 0.2f) && ClearOfZones(bot.Position, 0.2f)) cost += 6f;
                    if ((end - Flat(Middle)).Length() > MathF.Max((at - Flat(Middle)).Length(), far > 0.15f ? Flat(goal - Middle).Length() : 0f) + 0.6f) cost += 3f;
                    return cost;
                }
                var plain = Cost(straight, far);
                if (plain > 0.5f)
                {
                    var (best, least) = (Vector2.Zero, Cost(Vector2.Zero, 0f) + (far > 0.15f ? 1.2f : 0f));
                    if (plain < least) (best, least) = (straight * far, plain);
                    for (var turn = -165; turn <= 180; turn += 15)
                    {
                        var (sin, cos) = MathF.SinCos(turn * MathF.PI / 180f);
                        var from = straight == Vector2.Zero ? Vector2.UnitY : straight;
                        var way = new Vector2(from.X * cos - from.Y * sin, from.X * sin + from.Y * cos);
                        foreach (var length in new[] { 0.8f, 2.5f })
                        {
                            var cost = Cost(way, length) + (straight == Vector2.Zero ? 0.3f * length : 0.9f * (1f - cos)) - (turned.TryGetValue(bot.Slot, out var last) && Now - last.At < 0.3f && Vector2.Dot(last.Way, way) > 0.85f ? 0.5f : 0f);
                            if (cost < least - 0.01f) (best, least) = (way * length, cost);
                        }
                    }
                    instead = at + best;
                    if (best != Vector2.Zero) turned[bot.Slot] = (best / best.Length(), Now);
                }
            }
            if (instead is { } step_) { aside.Add(bot.Slot); heading[bot.Slot] = step_; ctx.Bots.Order(bot.Slot, new Vector3(step_.X, bot.Position.Y, step_.Y), 7f); }
            else if (led) { aside.Add(bot.Slot); heading[bot.Slot] = Flat(goal); ctx.Bots.Order(bot.Slot, goal, 7f); }
            else if (aside.Remove(bot.Slot)) ctx.Bots.Order(bot.Slot, planned[bot.Slot], 7f);
        }
    }

    // ---- for tests: someone who gets it wrong on purpose (a seat, whom it stands on or the spot, between when, in which stretch)
    public static (string Seat, string To, float From, float Until, string Part)? Wrong;
    private void Astray()
    {
        if (Wrong is not { } wrong || segment < 0 || Now - baseAt < wrong.From || Now - baseAt > wrong.Until || !file!.Segments[segment].Name.Contains(wrong.Part)) return;
        var spot = wrong.To.Split('/') is { Length: 2 } xz ? Middle + new Vector3(float.Parse(xz[0]), 0f, float.Parse(xz[1])) : Seat(wrong.To)?.Position;
        if (spot is { } at) { planned[wrong.Seat] = at; ctx.Bots?.Order(wrong.Seat, at, 9f); }
    }

    // ---- what an attack leaves on those it really caught
    private readonly List<(float At, uint Id, HashSet<string> Who)> struckBy = new();
    // How often each attack has gone over each enemy (a fire to be put out).
    private readonly Dictionary<(string Enemy, uint Id), int> washed = new();

    private List<Actor> Caught(Event e)
    {
        var party = H.Party().Where(p => p.Alive).ToList();
        var hit = struckBy.Where(x => x.Id == e.via && Now - x.At < 0.6f).SelectMany(x => x.Who).ToHashSet();
        // All that this attack hands out now: each keeps their own, and whoever got in the way gets one like it too.
        var alike = now!.Events.Where(x => x.k == "status" && x.via == e.via && MathF.Abs(x.t - e.t) < 0.05f && x.who != null).ToList();
        var given = party.Where(p => p.Slot == e.who && hit.Contains(p.Slot)).ToList();
        if (ReferenceEquals(alike.FirstOrDefault(x => x.id == e.id), alike.FirstOrDefault(x => x.t == e.t && x.id == e.id && x.who == e.who)))
            given.AddRange(party.Where(p => hit.Contains(p.Slot) && alike.All(x => x.who != p.Slot)));
        return given;
    }

    // ---- debuffs that have to be dealt with before they run out
    private readonly Dictionary<(string Slot, uint Status), float> fatal = new();
    private readonly Dictionary<(string Slot, uint Status), float> fatalFrom = new();

    private void Fatals()
    {
        if (file!.Fatal.Count == 0 && file.Contacts.Count == 0) return;
        var party = H.Party().Where(p => p.Alive).ToList();
        foreach (var contact in file.Contacts)
        {
            foreach (var a in party.Where(p => fatal.ContainsKey((p.Slot, contact.A)) || H.HasStatus(p, contact.A)).ToList())
            {
                if (contact.Spark != 0)
                {
                    var spark = live.FirstOrDefault(l => l.Value.IsActive && Info(l.Key)?.Base == contact.Spark && Vector2.Distance(Flat(l.Value.Position + Middle), Flat(a.Position)) <= contact.Touch);
                    if (spark.Key == null) continue;
                    H.RemoveStatus(a, contact.A); fatal.Remove((a.Slot, contact.A));
                    if (contact.Action != 0) Act(new Event { t = Now - baseAt, k = "act", a = spark.Key, id = contact.Action, hits = [.. party.Select(p => p.Slot)] });
                    try { spark.Value.FadeOut(); } catch (Exception) { }
                    live.Remove(spark.Key);
                    continue;
                }
                if (contact.B == 0)
                {
                    if (party.FirstOrDefault(p => p.Slot != a.Slot && !H.HasStatus(p, contact.A) && !H.HasStatus(p, contact.Leaves) && Vector2.Distance(Flat(p.Position), Flat(a.Position)) <= contact.Touch) is not { } to
                        || a.Handle is not SimCharacter from || from.FindStatus((ushort)contact.A) is not { RemainingTime: > 0.6f } on) continue;
                    var left = MathF.Max(0.5f, on.RemainingTime);
                    H.RemoveStatus(a, contact.A);
                    H.ApplyStatus(to, contact.A, 0, left, "handed over");
                    H.ApplyStatus(a, contact.Leaves, 0, contact.Seconds, "handed over");
                    Log($"{a.Slot} hands {contact.A} to {to.Slot}");
                    continue;
                }
                var mine = fatal.GetValueOrDefault((a.Slot, contact.A));
                if (party.FirstOrDefault(p => p.Slot != a.Slot && H.HasStatus(p, contact.B) && Vector2.Distance(Flat(p.Position), Flat(a.Position)) <= contact.Touch
                        && (!contact.Same || MathF.Abs(fatal.GetValueOrDefault((p.Slot, contact.B)) - mine) < 1.5f)) is not { } b) continue;
                H.RemoveStatus(a, contact.A); H.RemoveStatus(b, contact.B);
                fatal.Remove((a.Slot, contact.A)); fatal.Remove((b.Slot, contact.B));
                Log($"{a.Slot} and {b.Slot} touched: {contact.A} and {contact.B} are gone");
                if (contact.Action != 0) Act(new Event { t = Now - baseAt, k = "act", a = now!.Boss, id = contact.Action, hits = [.. party.Select(p => p.Slot)] });
            }
        }
        foreach (var (key, until) in fatal.Where(x => x.Value <= Now).ToList())
        {
            fatal.Remove(key);
            if (party.FirstOrDefault(p => p.Slot == key.Slot) is not { } holder || !file.Fatal.TryGetValue(key.Status.ToString(), out var end)) continue;
            if (end.If != null)
            {
                var since = fatalFrom.GetValueOrDefault(key);
                var hit = struckBy.Any(x => x.At > since && x.At <= Now && x.Who.Contains(holder.Slot) && !(file.Actions.TryGetValue(x.Id.ToString(), out var by) && by.Auto));
                if (hit == (end.If == "struck")) continue;
            }
            World.Announce($"{holder.Slot}: {end.Why}");
            foreach (var one in end.All ? party : [holder]) H.Kill(one, end.Why);
        }
    }

    private void Pile(Actor who, uint status, float seconds, PileInfo pile)
    {
        if (who.Handle is not SimCharacter body) return;
        var had = body.FindStatus((ushort)status) is { } on ? Math.Max(Math.Max((int)on.StatusParam, (int)on.Stacks), 1) : 0;
        H.RemoveStatus(who, status);
        H.ApplyStatus(who, status, (uint)(had + 1), seconds, "piled up");
        if (had + 1 < pile.Limit) return;
        World.Announce($"{who.Slot}: {pile.Why}");
        foreach (var one in H.Party().Where(p => p.Alive)) H.Kill(one, pile.Why);
    }

    private void TooFew(ActionInfo info, List<Actor> caught)
    {
        World.Announce($"{info.Name} was shared by {caught.Count}, not {info.Need}.");
        After(0.4f, () =>
        {
            foreach (var one in caught.Select(c => H.Party().FirstOrDefault(p => p.Slot == c.Slot)))
                if (one is { Alive: true })
                {
                    if (H.HasStatus(one, info.Short)) H.Kill(one, $"{info.Name} shared by too few, twice");
                    else H.ApplyStatus(one, info.Short, 0, 9999f, info.Name);
                }
        });
    }

    // Handed on as it goes off (Mortal Vow): to one of those near its holder who has not had it yet. id: the debuff; val: what
    // the old holder is left with; e.d how long it lasts; e.s how near. Nobody there: that is the end of everybody.
    private readonly Dictionary<uint, string> handedTo = new();
    private void HandOn(Event e)
    {
        var party = H.Party().Where(p => p.Alive).ToList();
        // (it can run out in the same moment as it goes off)
        var holder = party.FirstOrDefault(p => H.HasStatus(p, e.id)) ?? party.FirstOrDefault(p => p.Slot == handedTo.GetValueOrDefault(e.id, e.who ?? ""));
        var near = holder == null ? [] : party.Where(p => p.Slot != holder.Slot && Vector2.Distance(Flat(p.Position), Flat(holder.Position)) <= e.s).ToList();
        var able = near.Where(p => !H.HasStatus(p, e.val)).ToList();
        if (holder == null || able.Count == 0)
        {
            World.Announce(e.text ?? "It was not handed on.");
            foreach (var one in party) H.Kill(one, e.text ?? "it was not handed on");
            return;
        }
        var next = able.FirstOrDefault(p => p.Slot == e.on) is { } meant && able.Count == 1 ? meant : able[H.Random(able.Count)];
        H.RemoveStatus(holder, e.id);
        H.ApplyStatus(holder, e.val, 0, e.c, "handed on");
        H.ApplyStatus(next, e.id, 0, e.d, "handed on");
        handedTo[e.id] = next.Slot;
        // One more than there should be: half their health is gone, and the next hit is one too many.
        foreach (var one in near.Where(p => p.Slot != next.Slot)) hitAlone[one.Slot] = Now + 10f;
        Log($"{holder.Slot} hands {e.id} on to {next.Slot} ({near.Count} near)");
    }

    // ---- debuffs that spread
    private readonly Dictionary<(string Slot, uint Status), float> bugs = new();
    private readonly Dictionary<(string From, string To, uint Status), (float From, float Last)> close = new();
    private readonly Dictionary<string, Vector3> stood = new();
    private Bug? BugOf(uint status) => file?.Bugs.FirstOrDefault(b => b.Status == status);

    private void Catch(Actor who, Bug bug, float seconds, bool dealt)
    {
        if (!who.Alive || who.Handle is not SimCharacter body) return;
        if (!dealt)
        {
            if (bug.Ward != 0 && body.HasStatus((ushort)bug.Ward))
            {
                if (bug.WardOnce) H.RemoveStatus(who, bug.Ward);
                return;
            }
            if (bugs.ContainsKey((who.Slot, bug.Status)) || bug.Not.Any(other => body.HasStatus((ushort)other))) return;
        }
        bugs[(who.Slot, bug.Status)] = Now + seconds;
        H.ApplyStatus(who, bug.Status, 0, seconds, Name(bug.Action));
    }

    private void Spread()
    {
        if (file!.Bugs.Count == 0) return;
        var party = H.Party();
        foreach (var (key, _) in bugs.ToList())
        {
            if (party.FirstOrDefault(p => p.Slot == key.Slot) is not { Alive: true } holder) { bugs.Remove(key); continue; }
            if (BugOf(key.Status) is not { Touch: > 0f } touching) continue;
            foreach (var near in party.Where(p => p.Alive && p.Slot != key.Slot && Vector2.Distance(Flat(p.Position), Flat(holder.Position)) <= touching.Touch))
            {
                var pair = (key.Slot, near.Slot, key.Status);
                if (touching.Linger > 0f)
                {
                    if (!close.TryGetValue(pair, out var since) || Now - since.Last > 0.25f) since = (Now, Now);
                    close[pair] = (since.From, Now);
                    if (Now - since.From < touching.Linger) continue;
                }
                Catch(near, touching, touching.Seconds, false);
            }
        }
        // Two that must not meet (two different decrees): both of them are gone.
        foreach (var (key, _) in bugs.ToList())
        {
            if (BugOf(key.Status) is not { Clash: > 0f } clash || party.FirstOrDefault(p => p.Slot == key.Slot) is not { Alive: true } one) continue;
            foreach (var other in party.Where(p => p.Alive && string.CompareOrdinal(p.Slot, key.Slot) > 0 && Vector2.Distance(Flat(p.Position), Flat(one.Position)) <= clash.Clash
                         && clash.Not.Any(n => bugs.ContainsKey((p.Slot, n)))).ToList())
            {
                H.Kill(one, $"touched {other.Slot} with a different {clash.Why}");
                H.Kill(other, $"touched {one.Slot} with a different {clash.Why}");
            }
        }
        // Everything due at once goes off together: what one hands out does not go off, or save anyone, in the same moment.
        var due = bugs.Where(b => b.Value <= Now).OrderBy(b => b.Value).Select(b => b.Key).ToList();
        if (due.Count == 0) return;
        foreach (var key in due) bugs.Remove(key);
        var hits = new List<(Bug Bug, Actor Holder, List<Actor> Caught)>();
        foreach (var (slot, status) in due)
            if (party.FirstOrDefault(p => p.Slot == slot) is { Alive: true } holder && BugOf(status) is { } bug)
                hits.Add((bug, holder, party.Where(p => p.Alive && bug.Radius > 0f && Vector2.Distance(Flat(p.Position), Flat(holder.Position)) <= bug.Radius).ToList()));
        foreach (var (bug, holder, caught) in hits)
        {
            H.RemoveStatus(holder, bug.Status);
            Log($"{Name(bug.Action)} ({bug.Status}) runs out on {holder.Slot}: [{string.Join(",", caught.Select(c => c.Slot))}]");
            if (bug.Action != 0 && Enemy($"0.0:BUG{holder.Slot}") is { } caster)
            {
                caster.SetPosition(new Placement(holder.Position - Middle, 0f));
                Act(new Event { t = Now - baseAt, k = "act", a = $"0.0:BUG{holder.Slot}", id = bug.Action, on = holder.Slot, hits = [holder.Slot] });
            }
        }
        foreach (var (bug, holder, caught) in hits)
        {
            foreach (var other in caught.Where(c => c.Slot != holder.Slot))
            {
                foreach (var cured in bug.Cures)
                    if (bugs.Remove((other.Slot, cured))) H.RemoveStatus(other, cured);
                if (bug.Dies == "near") H.Kill(other, Name(bug.Action));
                else if (bug.Passes) Catch(other, bug, bug.Seconds, false);
            }
            if (bug.Lifts != 0 && bugs.Remove((holder.Slot, bug.Lifts))) H.RemoveStatus(holder, bug.Lifts);
        }
        foreach (var (bug, holder, _) in hits)
        {
            if (bug.Ward != 0) H.ApplyStatus(holder, bug.Ward, 0, bug.WardSeconds, Name(bug.Action));
            if (bug.Dies == "holder") H.Kill(holder, bug.Why.Length > 0 ? bug.Why : "ran out of time with it still on");
            if (bug.Dies == "all") foreach (var one in party.Where(p => p.Alive)) H.Kill(one, "it was not cleared in time");
        }
    }

    // ---- things settled by who holds what
    private readonly Dictionary<string, string> owners = new();          // clone or tower -> whose it is
    private readonly Dictionary<string, HashSet<string>> carried = new();     // seat -> what the tethers they ended with do
    private readonly Dictionary<string, (Vector3 At, float Since)> anchors = new();
    private readonly Dictionary<string, float> burnt = new();
    private readonly Dictionary<string, (string On, float At)> cleansing = new();

    private void Relink(string key, string slot)
    {
        owners[key] = slot;
        if (now == null) return;
        foreach (var e in now.Events)
        {
            if (e.link != key || e.k is "lock" or "bind") continue;
            var was = e.pick != null ? e.who : e.on ?? e.who;
            if (was == null || was == slot) continue;
            if (e.on == was) e.on = slot;
            if (e.who == was) e.who = slot;
            if (e.at == was) e.at = slot;
            if (e.hits is { Length: 1 } one && one[0] == was) e.hits = [slot];
            if (e.gives != null) e.gives = e.gives.Select(g => g.Length > 0 && g[0]?.ToString() == was ? g.Select((x, i) => i == 0 ? (object)slot : x).ToArray() : g).ToArray();
        }
    }

    // A clone picks whoever is nearest it and has none yet.
    private void Bind(Event e)
    {
        if (e.link == null || Enemy(e.a) is not { } clone) return;
        var at = Flat(clone.Position + Middle);
        var taken = now!.Events.Where(x => x.k == "bind" && x.link != null && x.link != e.link && MathF.Abs(x.t - e.t) < 0.1f && owners.ContainsKey(x.link!)).Select(x => owners[x.link!]).ToHashSet();
        var mine = H.Party().Where(p => p.Alive && !taken.Contains(p.Slot)).OrderBy(p => Vector2.Distance(Flat(p.Position), at)).FirstOrDefault();
        if (mine?.Handle is not SimCharacter body) return;
        World.Tether(clone, body, (ushort)e.id, MathF.Max(0.5f, e.d));
        Log($"bound {e.link} to {mine.Slot}" + (mine.Slot != e.on ? $" (written for {e.on})" : ""));
        Relink(e.link, mine.Slot);
    }

    // The tether stays with whoever has it now, and so does all it will do.
    private void Lock(Event e)
    {
        if (e.a == null || e.link == null || e.on == null) return;
        var slot = e.on;
        if (held.TryGetValue(e.a, out var line))
        {
            // Two bots that never got their tethers the right way round (nobody was in the way of it): as the party plans it.
            if (line.Slot == e.on || Seat(line.Slot) is { IsLocal: true } || Seat(e.on) is null or { IsLocal: true } or { Alive: false }) slot = line.Slot;
            else Log($"lock {e.link}: {line.Slot} had it, given to {e.on}");
            try { line.Tether.Despawn(); } catch (Exception) { }
            held.Remove(e.a);
        }
        Log($"lock {e.link} ({e.n}): {slot}" + (slot != e.on ? $" (written for {e.on})" : ""));
        if (Enemy(e.a) is { } clone && Seat(slot)?.Handle is SimCharacter body) Tie(e.a, clone, body, (ushort)e.id, MathF.Max(0.5f, e.d));
        Relink(e.link, slot);
        if (!carried.TryGetValue(slot, out var does)) carried[slot] = does = [];
        if (e.n != null) does.Add(e.n);
    }

    // A tether on whoever is nearest or furthest right now, for as long as it lasts.
    private readonly Dictionary<string, (Event E, SimTether? Line, string On)> leashes = new();
    private void Leash()
    {
        foreach (var (key, (e, line, on)) in leashes.ToList())
        {
            var over = Now >= baseAt + e.t + e.d;
            if (over || Enemy(key) is not { } source) { try { line?.Despawn(); } catch (Exception) { } leashes.Remove(key); continue; }
            var at = Flat(source.Position + Middle);
            var order = H.Party().Where(p => p.Alive).OrderBy(p => Vector2.Distance(Flat(p.Position), at)).ToList();
            var who = e.pick == "far" ? order.LastOrDefault() : order.FirstOrDefault();
            if (who == null || who.Slot == on || who.Handle is not SimCharacter body) continue;
            try { line?.Despawn(); } catch (Exception) { }
            leashes[key] = (e, World.Tether(source, body, (ushort)e.id, MathF.Max(0.3f, baseAt + e.t + e.d - Now)), who.Slot);
        }
    }

    // What each clone will do again is what its own player ended up doing.
    private void Settle()
    {
        foreach (var e in now!.Events)
        {
            if (e.when == null || e.when.IndexOf(':') is var cut && cut < 0) continue;
            if (!owners.TryGetValue(e.when[..cut], out var slot)) continue;
            e.k = carried.TryGetValue(slot, out var does) && does.Contains(e.when[(cut + 1)..]) ? "act" : "off";
        }
    }

    private void Room(float radius, bool square)
    {
        (ctx.Fight.ArenaRadius, ctx.Fight.SquareArena) = (radius, square);
        (GauntletCore.Store.Settings.ArenaRadius, GauntletCore.Store.Settings.SquareArena) = (radius, square);      // the edge drawn, and the next run's
        // A smaller room than the one before (it can come early, with its boss killed): whoever stands outside is brought in,
        // and the wall waits until they are.
        var brought = false;
        foreach (var p in H.Party())
        {
            var flat = new Vector2(p.Position.X, p.Position.Z);
            var over = square ? MathF.Max(MathF.Abs(flat.X), MathF.Abs(flat.Y)) : flat.Length();
            if (!p.Alive || over < radius - 0.5f || p.Handle is not SimCharacter who) continue;
            var to = flat * ((radius - 2f) / over);
            who.TeleportTo(new Placement(new Vector3(to.X, p.Position.Y, to.Y), who.Rotation));
            brought = true;
        }
        void Wall() => World.EnforceArenaBoundary(square ? new AnoMech.Core.Map.SquareArena(radius) : new AnoMech.Core.Map.CircleArena(radius));
        if (!brought) { Wall(); return; }
        World.EnforceArenaBoundary(new AnoMech.Core.Map.CircleArena(99f));
        After(1f, Wall);
    }

    // With the room gone from under them it is the platforms that count, and they reach further out than its wall did.
    private bool wide;
    private void Widen(bool on)
    {
        if (on) ArenaEdge.Off = true;      // said every frame: a run that ends here leaves nothing switched off
        if (on == wide) return;
        wide = on;
        var radius = ctx.Fight.ArenaRadius > 0f ? ctx.Fight.ArenaRadius : 20f;
        World.EnforceArenaBoundary(on ? new AnoMech.Core.Map.CircleArena(radius + 6f) : ctx.Fight.SquareArena ? new AnoMech.Core.Map.SquareArena(radius) : new AnoMech.Core.Map.CircleArena(radius));
    }

    // What is asked of people at a moment: to be moving or standing still, near or far from each other (s yalms), or to
    // have something on them. Whoever has not done it dies.
    private void Must(Event e)
    {
        var asked = H.Party().Where(p => p.Alive && (e.hits == null || e.hits.Any(h => Part(h) == p.Slot))).ToList();
        if (e.n is "still" or "moving")
        {
            var stood_ = asked.ToDictionary(p => p.Slot, p => p.Position);
            // The bots see it on themselves: they take a step, or stop where they are, whatever else they were about to do.
            if (ctx.Bots != null)
                foreach (var p in asked.Where(p => !p.IsLocal && p.Handle is SimPartyNpc))
                {
                    var on = planned.TryGetValue(p.Slot, out var to) ? Flat(to) - Flat(p.Position) : Vector2.Zero;
                    if (e.n == "moving" && on.Length() > 1.2f) continue;
                    if (on.Length() < 0.3f && spots.TryGetValue(p.Slot, out var due)) on = Flat(due.At) - Flat(p.Position);
                    // Where it is off to, or else the way that brings it no nearer to anybody it stands apart from.
                    if (on.Length() < 0.3f)
                        on = Enumerable.Range(0, 8).Select(i => new Vector2(MathF.Sin(MathF.PI / 4f * i), MathF.Cos(MathF.PI / 4f * i)))
                            .OrderByDescending(d => H.Party().Where(o => o.Alive && o.Slot != p.Slot && Vector2.Distance(Flat(o.Position), Flat(p.Position)) is > 4f and < 16f)
                                .Select(o => Vector2.Distance(Flat(o.Position), Flat(p.Position) + d * 1.2f) - Vector2.Distance(Flat(o.Position), Flat(p.Position))).DefaultIfEmpty(0f).Min())
                            .ThenBy(d => Vector2.Distance(Flat(Middle), Flat(p.Position) + d)).First();
                    var step = e.n == "moving" ? p.Position + new Vector3(on.X, 0f, on.Y) / on.Length() * 1.2f : p.Position;
                    planned[p.Slot] = step;
                    braced[p.Slot] = MathF.Max(braced.GetValueOrDefault(p.Slot), Now + 0.55f);
                    ctx.Bots.Order(p.Slot, step, 7f);
                }
            After(0.5f, () =>
            {
                foreach (var p in H.Party().Where(p => p.Alive && stood_.ContainsKey(p.Slot)))
                {
                    var went = Vector2.Distance(Flat(p.Position), Flat(stood_[p.Slot]));
                    if (e.n == "still" ? went > 0.35f : went < 0.35f) { Log($"{p.Slot} went {went:0.0} yalms: {e.text}"); H.Kill(p, e.text ?? (e.n == "still" ? "moved" : "stood still")); }
                }
            });
            return;
        }
        // A line taken down its length: whoever is nearest the caster had better be a tank.
        if (e.n == "lead")
        {
            var from = Flat((Enemy(e.a)?.Position ?? Vector3.Zero) + Middle);
            if (asked.OrderBy(p => Vector2.Distance(Flat(p.Position), from)).FirstOrDefault() is { Slot: not ("T1" or "T2") } first) H.Kill(first, e.text ?? "stood in front of the tanks");
            return;
        }
        // On this side of the line through here: the way f points.
        if (e.n == "side")
        {
            var line = World3(e.x, e.z);
            foreach (var p in asked.Where(p => Vector3.Dot(p.Position - line, Shapes.Direction(Rot(e.f))) <= 0f)) { Log($"{p.Slot} on the wrong side: {e.text}"); H.Kill(p, e.text ?? "on the wrong side"); }
            return;
        }
        if (e.n == "struck")
        {
            if (e.a == null || washed.GetValueOrDefault((e.a, e.id)) >= Math.Max(1, e.par)) return;
            foreach (var one in H.Party().Where(p => p.Alive)) H.Kill(one, e.text ?? "it was not dealt with");
            return;
        }
        if (e.n == "alone")
        {
            // Under one of these, and nobody else under the same one.
            foreach (var p in asked)
            {
                var mine = live.Where(l => l.Value.IsActive && Info(l.Key)?.Base == e.id).Select(l => Flat(l.Value.Position + Middle)).Where(at => Vector2.Distance(at, Flat(p.Position)) <= e.s).ToList();
                if (mine.Count > 0 && !H.Party().Any(o => o.Alive && o.Slot != p.Slot && Vector2.Distance(mine[0], Flat(o.Position)) <= e.s)) continue;
                H.Kill(p, e.text ?? "not where they had to be");
            }
            return;
        }
        if (e.n == "lack") { foreach (var p in asked.Where(p => H.HasStatus(p, e.id))) H.Kill(p, e.text ?? "had it already"); return; }
        if (e.n == "have") { foreach (var p in asked.Where(p => !H.HasStatus(p, e.id))) H.Kill(p, e.text ?? "without what was asked for"); return; }
        if (Seat(e.on) is not { } other) return;
        foreach (var p in asked.Where(p => p.Slot != other.Slot))
        {
            var gap = Vector2.Distance(Flat(p.Position), Flat(other.Position));
            if (other.Alive && (e.n == "near" ? gap <= e.s : gap >= e.s)) continue;
            Log($"{p.Slot} and {other.Slot} {gap:0.0} yalms apart: {e.text}");
            H.Kill(p, e.text ?? "too far apart"); if (e.v) H.Kill(other, e.text ?? "too far apart");
        }
    }

    // e.val goes off as one breaks, e.par if it has not by the end of e.d (or one of them is dead); e.c is the debuff it stands for.
    private readonly List<(Event E, SimTether? Line, float Until)> bonds = [];
    private void Bonds()
    {
        foreach (var bond in bonds.ToList())
        {
            var (e, line, until) = bond;
            var (one, two) = (Seat(e.who), Seat(e.b));
            var gap = one != null && two != null ? Vector2.Distance(Flat(one.Position), Flat(two.Position)) : 0f;
            var whole = one is { Alive: true } && two is { Alive: true };
            var broke = whole && (e.n == "near" ? gap <= e.s : gap >= e.s);
            if (!broke && whole && Now < until) continue;
            bonds.Remove(bond);
            try { line?.Despawn(); } catch (Exception) { }
            if (e.c != 0) foreach (var end in new[] { one, two }) if (end != null) H.RemoveStatus(end, (uint)e.c);
            Log($"tether {e.who}-{e.b} {(broke ? "breaks" : "is not broken")} {gap:0.0} yalms apart");
            if (now != null) Act(new Event { t = Now - baseAt, k = "act", a = e.a, id = broke ? e.val : e.par, hits = [.. H.Party().Select(p => p.Slot)] });
        }
    }

    private void Hello(Event e, string on, int hop)
    {
        if (Seat(on) is not { } from) return;
        if (!from.Alive && hop == 0) { Log($"{on} is dead with it still to go off"); Act(new Event { t = Now - baseAt, k = "act", a = e.a, id = e.par, hits = [.. H.Party().Select(p => p.Slot)] }); return; }
        var target = from;
        if (hop > 0)
        {
            var order = H.Party().Where(p => p.Alive && p.Slot != on).OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(from.Position))).ToList();
            if ((e.n == "far" ? order.LastOrDefault() : order.FirstOrDefault()) is not { } next) return;
            target = next;
        }
        Log($"hello, {e.n} world {hop}: {target.Slot}");
        Act(new Event { t = Now - baseAt, k = "act", a = e.a, id = hop == 0 ? e.id : e.val, on = target.Slot, hits = [target.Slot] });
        if (hop < 2) After(e.d, () => Hello(e, target.Slot, hop + 1));
    }

    // A monitor: a blast on two of those it points at, whichever side of the boss (e.f) or of whoever carries it (e.c: 1 right, -1 left) that is.
    private void Screen(Event e)
    {
        var holder = Seat(e.who);
        if (e.who != null && holder is not { Alive: true }) return;
        var at = Flat(holder?.Position ?? Middle);
        var way = Flat(Shapes.Direction(Rot(e.f)));
        if (holder is { Handle: SimCharacter body } && !World.Party.IsBotDriven(body))
        {
            var ahead = Flat(Shapes.Direction(body.Rotation));
            way = new Vector2(-ahead.Y, ahead.X) * (e.c == 1 ? 1f : -1f);
        }
        var seen = H.Party().Where(p => p.Alive && p.Slot != holder?.Slot && Vector2.Dot(Flat(p.Position) - at, way) > 0f).Select(p => p.Slot).ToList();
        var meant = (e.hits ?? []).Select(Part).ToList();
        if (!meant.All(seen.Contains)) while (seen.Count > Math.Max(1, meant.Count)) seen.RemoveAt(H.Random(seen.Count));
        if (meant.All(seen.Contains)) seen = meant;
        Log($"screen of {e.who ?? "the boss"}: {string.Join(",", seen)}");
        foreach (var slot in seen) Act(new Event { t = Now - baseAt, k = "act", a = e.a, id = e.id, on = slot, hits = [slot], one = true });
    }

    private readonly List<(Vector3 At, float Radius, uint Status, float Until, string? Thing)> washing = [];
    private void Washing()
    {
        if (washing.Count == 0) return;
        washing.RemoveAll(pool =>
        {
            if (Now > pool.Until) return true;
            if (H.Party().FirstOrDefault(p => p.Alive && Vector2.Distance(Flat(p.Position), Flat(pool.At)) <= pool.Radius) is not { } bather) return false;
            Log($"{bather.Slot} steps in a cleansing pool");
            H.RemoveStatus(bather, pool.Status);
            if (pool.Thing != null && objects.Remove(pool.Thing, out var gone) && gone.Handle != 0) H.RemoveObject(gone.Handle);
            return true;
        });
    }

    private void Burning()
    {
        if (file!.Still is not { } rule) return;
        foreach (var p in H.Party())
        {
            if (!p.Alive || !H.HasStatus(p, rule.Status)) { anchors.Remove(p.Slot); continue; }
            if (!anchors.TryGetValue(p.Slot, out var anchor) || Now - anchor.Since < 0.35f && Vector3.Distance(p.Position, anchor.At) > 0.02f)
            {
                // A moment to come to a stop.
                if (!anchors.ContainsKey(p.Slot)) anchors[p.Slot] = (p.Position, Now); else anchors[p.Slot] = (p.Position, anchor.Since);
                continue;
            }
            if (Vector2.Distance(Flat(p.Position), Flat(anchor.At)) < 0.3f || Now < burnt.GetValueOrDefault(p.Slot)) continue;
            Log($"{p.Slot} moved with {rule.Status} on");
            anchors[p.Slot] = (p.Position, anchor.Since);
            burnt[p.Slot] = Now + 1f;
            H.Strike(7, p.Position, 0f, false, [(p, rule.Percent)], rule.Why);
        }
    }

    private void Cleansing()
    {
        if (file!.Cleanse.Length == 0) return;
        var party = H.Party();
        foreach (var (healer, (on, at)) in cleansing.ToList())
        {
            if (Now < at) continue;
            cleansing.Remove(healer);
            if (party.FirstOrDefault(p => p.Slot == healer) is not { Alive: true, Handle: SimPartyNpc presser } || party.FirstOrDefault(p => p.Slot == on) is not { Alive: true, Handle: SimCharacter sick } ill) continue;
            presser.UseAction(7568, sick);
            foreach (var status in file.Cleanse) H.RemoveStatus(ill, status);
            Log($"{healer} cleansed {on}");
        }
        // One each, whoever is nearer them; the other healer has the other.
        foreach (var healer in party.Where(p => p.Slot is "H1" or "H2" && p is { Alive: true, IsLocal: false } && !cleansing.ContainsKey(p.Slot)))
        {
            var ill = party.Where(p => p.Alive && file.Cleanse.Any(s => H.HasStatus(p, s)) && cleansing.Values.All(c => c.On != p.Slot)).ToList();
            var other = party.FirstOrDefault(p => p.Slot != healer.Slot && p.Slot is "H1" or "H2" && p.Slot != healer.Slot && p.Alive);
            var mine = ill.Where(p => ill.Count > 1 || other == null || Vector2.Distance(Flat(p.Position), Flat(healer.Position)) <= Vector2.Distance(Flat(p.Position), Flat(other.Position)))
                .OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(healer.Position))).FirstOrDefault();
            if (mine != null) cleansing[healer.Slot] = (mine.Slot, Now + 1.6f);
        }
    }

    // ---- heads that fly round, and the pools they leave
    private sealed class Flying { public string Key = ""; public float Side, Off, Out, Ready; public int Caught; public string Last = ""; }
    private readonly List<Flying> flying = [];
    private readonly Dictionary<string, (Vector3 At, string By, float From, float Until, SimEventObject? Seen)> pools = new();

    private void Fly()
    {
        if (file!.Heads is not { } rule || flying.Count == 0 && pools.Count == 0) return;
        var party = H.Party();
        Vector3 Path(Flying f, float t)
        {
            var angle = MathF.Min(MathF.PI, MathF.Max(0f, t - f.Off) * rule.Speed + rule.From);
            return new(f.Side * rule.Radius * MathF.Sin(angle), 0f, -rule.Radius * MathF.Cos(angle));
        }
        foreach (var f in flying.ToList())
        {
            if (Enemy(f.Key) is not { } head) { flying.Remove(f); continue; }
            if (Now >= f.Out)
            {
                // It never got its second: it takes everyone.
                flying.Remove(f);
                Act(new Event { t = Now - baseAt, k = "act", a = f.Key, id = rule.Wipe, x = 0f, z = 0f });
                foreach (var one in party.Where(p => p.Alive)) H.Kill(one, "a dragon head was not touched twice");
                continue;
            }
            var south = f.Off + (MathF.PI - rule.From) / rule.Speed;
            if (Now < south) head.MoveTo(Path(f, Now + 0.5f), rule.Radius * rule.Speed);
            var at = Path(f, Now);
            var reach = f.Caught == 0 ? rule.First : rule.Next;
            if (f.Last != "" && party.FirstOrDefault(p => p.Slot == f.Last) is not { Alive: true } || f.Last != "" && Vector2.Distance(Flat(party.First(p => p.Slot == f.Last).Position), Flat(at + Middle)) > rule.First) f.Last = "";
            if (Now < f.Off || Now < f.Ready || Now >= south) continue;
            if (party.Where(p => p.Alive && p.Slot != f.Last && Vector2.Distance(Flat(p.Position), Flat(at + Middle)) <= reach).MinBy(p => Vector2.Distance(Flat(p.Position), Flat(at + Middle))) is not { } touched) continue;
            f.Last = touched.Slot;
            f.Ready = Now + rule.Wait;
            var pool = (f.Side > 0f ? "E" : "W") + f.Caught++;
            var burst = "0.0:HEAD" + (f.Side > 0f ? "E" : "W");
            if (Enemy(burst) is { } caster)
            {
                caster.SetPosition(new Placement(at, 0f));
                Act(new Event { t = Now - baseAt, k = "act", a = burst, id = rule.Action, x = at.X, z = at.Z });
            }
            foreach (var near in party.Where(p => p.Alive && Vector2.Distance(Flat(p.Position), Flat(at + Middle)) <= rule.Blast).ToList())
                if (bugs.Remove((near.Slot, rule.Takes))) H.RemoveStatus(near, rule.Takes);
                else H.Kill(near, Name(rule.Action));
            Log($"head {pool} touched by {touched.Slot} at ({at.X:0.#},{at.Z:0.#})");
            After(rule.PoolAfter, () => pools[pool] = (at, touched.Slot, Now + 1f, Now + rule.PoolStays, World.SpawnEventObject(new EventObjectSpawnConfig
                { EObjId = rule.Pool, Placement = new Placement(at, 0f), EventId = rule.PoolEvent, TargetableStatus = 5, Arg2 = (uint)(0x50 + pools.Count) << 16 | 3 })));
            if (f.Caught < 2) { head.Activate(4); continue; }
            flying.Remove(f);
            Act(new Event { t = Now - baseAt, k = "act", a = f.Key, id = rule.Gone });
            After(4.2f, () => Run(new Event { k = "gone", a = f.Key }));
        }
        foreach (var (key, pool) in pools.ToList())
        {
            var gone = pool.Seen;
            if (Now >= pool.Until) { gone?.Despawn(); pools.Remove(key); continue; }
            if (Now < pool.From || party.FirstOrDefault(p => p.Alive && p.Slot != pool.By && Vector2.Distance(Flat(p.Position), Flat(pool.At + Middle)) <= rule.PoolReach) is not { } stepped) continue;
            pools.Remove(key);
            if (bugs.Remove((stepped.Slot, rule.Cures))) H.RemoveStatus(stepped, rule.Cures);
            Log($"pool {key} taken by {stepped.Slot}");
            gone?.DirectorEObjMod(7);
            After(3.3f, () => gone?.Despawn());
        }
    }

    private void Play(Event e)
    {
        if (Enemy(e.a) is not { } caster || Natives.Data.Action(e.id) == null) return;
        var on = (Anyone(e.on) ?? caster).GameObjectId;
        caster.Casting.NativeActionEffect(e.id, 0.3f, (ushort)e.id, 0, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0,
            rotation: caster.Rotation, position: caster.Position, animationTargetId: SimHost.DrawnOn(e.id, caster, caster.Position, on),
            targets: [new ActionEffectTarget(on)]);
    }

    private void Act(Event e)
    {
        // Played by the rules here when they happen this run, not when they did in the recording.
        if (file!.Markers is { } mk && mk.Fire.ContainsValue(e.id)) return;
        if (file.Puddles.Values.Any(p => p.Action == e.id)) return;
        Pick(e);
        if (Enemy(e.a) is not { } caster || Natives.Data.Action(e.id) is not { } row) return;
        var info = file!.Actions.TryGetValue(e.id.ToString(), out var known) ? known : new ActionInfo();
        if (info.Evens && now != null) GauntletCore.Training.Even([.. now.Actors.Where(a => a.Value.Both || a.Key == now.Boss).Select(a => a.Value.Base)]);
        if (info.Fills)
            foreach (var one in H.Party()) if (one is { Alive: true, Handle: SimCharacter risen }) After(0.8f, () => PartyHealth.Fill(risen));
        // The boss's swings follow who it was hitting in the pull: when that moves to a bot tank, the bot
        // provokes it (from where the recorded tank stood, so the boss does not turn). A player tank
        // takes it over only by provoking themselves.
        // A written fight with two bosses says which tank each one swings at.
        var ownTank = e.on is "T1" or "T2" && (file.Written || TwoBosses);
        if (info.Auto && !ownTank && e.hits is { Length: > 0 } && Seat(e.hits[0]) is { Alive: true, IsLocal: false } swinger && swinger.Slot != ctx.Aggro()
            && swinger.Slot is "T1" or "T2" && Seat(ctx.Aggro()) is not { IsLocal: true })
            ctx.Provoke?.Invoke(swinger.Slot, true);
        var main = info.Auto ? ownTank ? Seat(e.on) is { Alive: true } own ? own : Seat(e.on == "T1" ? "T2" : "T1") : Seat("MT") : RangedTarget(e, caster) ?? Aimed(e);
        if (file.Holders.ContainsKey(e.id.ToString())) main = HolderFor(e) ?? main;
        if (info.SwapAfter && main is { Slot: "T1" or "T2" })
        {
            var (had, takes) = (main.Slot, main.Slot == "T1" ? "T2" : "T1");
            After(0.5f, () =>
            {
                if ((ctx.Aggro() ?? "T1") == had && H.Party().FirstOrDefault(p => p.Slot == takes) is { Alive: true, IsLocal: false, Handle: SimPartyNpc }) ctx.Provoke?.Invoke(takes, true);
            });
        }
        if (e.a != null && held.TryGetValue(e.a, out var grabbed) && H.Party().FirstOrDefault(p => p.Slot == grabbed.Slot) is { } taker) main = taker;
        // Aimed at someone and nobody is left alive to take it: the game would not fire it.
        if (!info.Auto && main == null && retargeted.TryGetValue(e, out var none) && none == null) return;
        var area = AreaOf(e, info, caster, main);
        if (e.own != null && Seat(e.own) is { Alive: true } facing_ && (facing_.IsLocal || facing_.Handle is not SimPartyNpc)) area = area with { At = facing_.Position, Rotation = facing_.Rotation };
        if (e.under != null && Seat(e.under) is { Alive: true } stands_ && !Inside(area, stands_.Position)) area = area with { Rotation = area.Rotation + MathF.PI / 4f };
        if (e.keep != null) aimKept[e.keep] = (area.At, area.Rotation);
        // A cone or a line goes out the way its caster faces: turn it that way first (a back cleave: its back that way).
        var facing = (info.Behind ? area.Rotation + MathF.PI : area.Rotation) + info.Skew * MathF.PI / 180f;
        if (area.Kind is "cone" or "rect" or "rect2" or "cross") caster.SetRotation(facing);
        var alive = H.Party().Where(p => p.Alive).ToList();
        List<Actor> caught;
        if (GauntletCore.Store.ReplayHitsAsRecorded && !file.Written) caught = alive.Where(p => e.hits?.Any(h => Part(h) == p.Slot) == true || info.Auto && p.Slot == main?.Slot).ToList();
        else if (area.Kind == "none") caught = [];
        // Aimed at whoever the game marked (a doom, a tether): those it marked are the ones it hits.
        else if (area.Kind == "listed") caught = alive.Where(p => e.hits?.Any(h => Part(h) == p.Slot) == true).ToList();
        else if (area.Kind == "single") caught = main is { Alive: true } ? [main] : [];
        else caught = alive.Where(p => Inside(area, p.Position)).ToList();
        if (file.Shelter.Length > 0) caught.RemoveAll(p => e.hits?.Any(h => Part(h) == p.Slot) != true && file.Shelter.Any(s => H.HasStatus(p, s)));
        if (info.Spares && main != null) caught.RemoveAll(p => p.Slot == main.Slot);
        if (e.pick is not (null or "farthest" or "path")) caught.RemoveAll(p => p.Slot == e.who);      // it goes out from them
        if (e.own != null) caught.RemoveAll(p => p.Slot == e.own);

        if (area.Kind is not "none")
        {
            var local = alive.FirstOrDefault(p => p.IsLocal);
            Log($"hit {e.id} {area.Kind} at ({area.At.X - Middle.X:0.#},{area.At.Z - Middle.Z:0.#}) rot {area.Rotation:0.##} r {area.Radius:0.#} len {area.Length:0.#} on {main?.Slot ?? "-"}: [{string.Join(",", caught.Select(c => c.Slot))}]"
                + (local != null ? $" me {local.Slot}@({local.Position.X - Middle.X:0.#},{local.Position.Z - Middle.Z:0.#})" : ""));
        }
        if (file.LeavesOn.TryGetValue(e.id.ToString(), out var leaves) && main is { Alive: true })
            { leftAt.Add((Now, leaves, main.Position, main.Slot)); leftBy.Add((Now, main.Slot)); }
        if (file.Markers is { } towers && e.id == towers.Tower) Towered(caught);
        if (file.Strat is { } plan && e.id == plan.Puddle && Now - lastPuddleSet > 2f) { puddleSets++; lastPuddleSet = Now; }
        // A tower too few stood in: it goes off on everyone.
        var forced = 0f;
        if (file.Soaks.TryGetValue(e.id.ToString(), out var soak) && (caught.Count < soak.Count || soak.Max > 0 && caught.Count > soak.Max))
        {
            Log($"{Name(e.id)} at ({area.At.X - Middle.X:0.#},{area.At.Z - Middle.Z:0.#}) took {caught.Count}: it goes off on everyone");
            // Its own blast on the whole room (the River of Light), or the tower's hit on everyone.
            if (soak.Fail != 0)
            {
                var everyone = alive.ToList();
                var towerAt = area.At;
                After(0.3f, () => H.Strike((int)soak.Fail, towerAt, 0f, false, everyone.Where(p => p.Alive).Select(p => (p, soak.Unsoaked)).ToList(), Name(soak.Fail)));
            }
            else
            {
                // Inside: only on those standing in it (Enumeration).
                if (!soak.Inside) caught = alive;
                forced = soak.Unsoaked;
            }
            World.Announce(caught.Count < soak.Count ? $"{Name(e.id)} was not soaked." : $"{Name(e.id)} took too many.");
        }
        if (file.Written)
        {
            var caughtNow = caught.Select(c => c.Slot).ToHashSet();
            struckBy.RemoveAll(x => Now - x.At > 2f);
            struckBy.Add((Now, e.id, caughtNow));
            foreach (var (key, one) in live) if (one.IsActive && e.a != key && area.Kind is not ("none" or "single" or "listed") && Inside(area, one.Position + Middle)) washed[(key, e.id)] = washed.GetValueOrDefault((key, e.id)) + 1;
            if (info.Wreck.Length > 0 && caught.Any(c => info.Wreck.Any(w => H.HasStatus(c, w))))
            {
                World.Announce($"{info.Name} hit somebody it must not.");
                var all = alive.ToList();
                After(0.5f, () => { foreach (var one in all) if (one.Alive) H.Kill(one, $"{info.Name} hit somebody it must not"); });
            }
            if (info.Takes != 0)
                foreach (var hitNow in caught)
                    if (hitNow.Handle is SimCharacter cursed && cursed.FindStatus((ushort)info.Takes) is { } toll)
                    {
                        var (count, rest) = (Math.Max((int)toll.StatusParam, 1), toll.RemainingTime);
                        H.RemoveStatus(hitNow, info.Takes);
                        if (count > 1) H.ApplyStatus(hitNow, info.Takes, (uint)(count - 1), rest, "one less");
                    }
            foreach (var hitNow in caught) foreach (var off in info.Purge) { fatal.Remove((hitNow.Slot, off)); H.RemoveStatus(hitNow, off); }
            if (info.Need > 0 && info.Short != 0 && forced <= 0f && caught.Count > 0 && caught.Count < info.Need) TooFew(info, caught.ToList());
        }
        // Landing on something it sets off (a puddle under a rock): the whole party goes.
        // A rock touching a puddle at all sets it off.
        float Edge(uint id) => file.Puddles.TryGetValue(id.ToString(), out var pd) ? pd.Radius : 0.5f;
        if (file.Detonate.TryGetValue(e.id.ToString(), out var sets) && objects.Values.Any(o => sets.Contains(o.Id) && Inside(Grown(area) with { Radius = area.Radius + Edge(o.Id) }, o.At)))
        {
            World.Announce($"{Name(e.id)} set off a puddle.");
            var hitPuddles = objects.Where(o => sets.Contains(o.Value.Id) && !spent.Contains(o.Key) && Inside(Grown(area) with { Radius = area.Radius + Edge(o.Value.Id) }, o.Value.At)).Select(o => o.Key).ToList();
            After(HitLands, () => { foreach (var k in hitPuddles) forcedPop.Add(k); });
        }
        // Thrown back (a statue's tether, a shared knockback): from the caster, or from its target for everyone else.
        if (file.Knockbacks.TryGetValue(e.id.ToString(), out var knock))
        {
            var fromMain = knock.From == "main" && main != null;
            var from = fromMain ? main!.Position : ThrownFrom(knock, e, caster);
            var pushed = (knock.All ? alive : caught).Where(c => !fromMain || c.Slot != main!.Slot).ToList();
            After(knock.Delay, () =>
            {
                foreach (var a in pushed)
                    if (a.Alive && !Immune(a) && !(knock.Faced && Vector3.Dot(Shapes.Direction(a.Rotation), Vector3.Normalize(from - a.Position)) > 0.35f)) H.Knockback(a, from, WindDistance(a, from, knock));
            });
        }
        if (e.front != 0 && main is { Alive: true } foremost)
        {
            var before = foremost.Slot;
            After(0.9f, () => { if (H.Party().FirstOrDefault(p => p.Slot == before) is { Alive: true } hurt) H.ApplyStatus(hurt, e.front, 0, e.frontFor, info.Name); });
        }
        if (e.take != null && caught.Count == 1) Relink(e.take, caught[0].Slot);
        if (e.push > 0f && forced <= 0f)
        {
            var blown = caught.ToList();
            var pushedFrom = area.At;
            After(0.6f, () => { foreach (var a in blown) if (a.Alive) H.Knockback(a, pushedFrom, e.push); });
        }
        // Thrown off the arena: everyone it caught but the one it was meant for.
        if (file.KnockOff.Contains(e.id))
        {
            var thrown = caught.Where(c => c.Slot != main?.Slot).ToList();
            var centre = main?.Position ?? caster.Position + Middle;
            if (thrown.Count > 0) After(HitLands, () => { foreach (var a in thrown) if (a.Alive) H.Knockback(a, centre, 30f); });
        }

        foreach (var bug in file.Bugs.Where(b => b.From.Contains(e.id)))
            foreach (var hitBy in caught.ToList()) Catch(hitBy, bug, bug.Seconds, false);
        var isArea = area.Kind is not ("single" or "none" or "listed");
        var targets = new List<ActionEffectTarget>();
        var results = new List<(SimCharacter Member, uint Amount)>();
        var alone = file.Written && info.Split && forced <= 0f && caught.Count > 0 && e.hits is { Length: >= 2 } meant_ && caught.Count * 2 <= meant_.Length;
        var tooFar = info.Apart > 0f && addsUp.FirstOrDefault(a => a.Enemy is { IsActive: true } && Info(a.Key)?.Pair == true).Enemy is { } other_ && MathF.Abs(Gap(other_)) > info.Apart;
        if (tooFar) World.Announce($"{info.Name}: the two dragons' health was too far apart.");
        foreach (var actor in caught.Take(8))
        {
            if (actor.Handle is not SimCharacter member) continue;
            var tank = actor.Slot is "T1" or "T2";
            var percent = tank
                ? info.TankPercent > 0f ? info.TankPercent : info.Percent >= 400f ? info.Percent : info.Percent * 0.42f
                : info.Percent > 0f ? info.Percent : info.TankPercent > 0f ? MathF.Min(400f, info.TankPercent / 0.42f) : 0f;
            if (percent <= 0f && info.Most == 0 && isArea) percent = tank ? UnseenPercent * 0.42f : UnseenPercent;
            if (forced > 0f) percent = forced;
            if (info.Split && caught.Count > 0) percent /= caught.Count;
            if (info.Falloff > 0f)
                percent = info.FarPercent + (info.Percent - info.FarPercent) * (1f - Math.Clamp(Vector2.Distance(Flat(actor.Position), Flat(area.At)) / info.Falloff, 0f, 1f));
            if (info.NeedsFull)
            {
                var (health, most) = PartyHealth.Read(member);
                percent = most == 0 || health >= most * (actor.IsLocal ? 0.99f : 0.4f) ? 0f : 2000f;
            }
            if (info.Gaze.Length > 0) percent = member is SimPartyNpc || Looks(member, e) == (info.Gaze == "toward") ? 0f : 2000f;
            if (file.Beams.TryGetValue(e.id.ToString(), out var beam)) percent = Beam(actor, member, beam, percent);
            // Death however many share it, for what they have on, for what they are, or for the health of the two bosses.
            if (e.bane != 0 && member.HasStatus((ushort)e.bane) || info.Bane.Any(b => member.HasStatus((ushort)b)) || info.Only.Length > 0 && !info.Only.Any(b => member.HasStatus((ushort)b))
                || info.Kills.Contains(actor.Slot) || tooFar) percent = 2000f;
            if (percent <= 0f) { targets.Add(new ActionEffectTarget(member.GameObjectId)); continue; }
            var hit = info.Base > 0f && forced <= 0f && percent < 2000f ? info.Base / (info.Split && caught.Count > 0 ? caught.Count : 1) * (info.Falloff > 0f ? percent / MathF.Max(1f, info.Percent) : 1f) : JobStats.Base(percent, tank);
            // Meant for twice as many as are in it, or more: nobody lives through that share.
            if (alone) hit *= 4;
            var amount = PartyHealth.Amount(member, hit, row.AttackType <= 0 ? null : row.AttackType == 5);
            // Slashing Resistance Down (Death Sentence) is for what slashes: Nael's claws pierce.
            if (row.AttackType != 1 && member.HasStatus(1272) && PartyHealth.DamageByStatus.TryGetValue(1272, out var cut) && cut > 0f) amount = (uint)(amount / cut);
            if (e.one && hitAlone.TryGetValue(actor.Slot, out var until) && Now < until) amount = (uint)Math.Min(uint.MaxValue, amount * 10ul);
            if (info.ToOne) amount = Math.Max(1u, PartyHealth.Read(member).Health) - 1u;
            targets.Add(new ActionEffectTarget(member.GameObjectId, [ActionEffectEntry.Damage(amount, (byte)Math.Max((sbyte)0, row.AttackType), row.Aspect)]));
            results.Add((member, amount));
        }
        if (e.one)
            foreach (var actor in caught)
            {
                hitAlone[actor.Slot] = Now + MathF.Max(0.3f, e.vuln);
                if (e.vuln <= 0f) continue;
                var slot = actor.Slot;
                After(0.25f, () => { if (H.Party().FirstOrDefault(p => p.Slot == slot) is { Alive: true } still) H.ApplyStatus(still, HitAloneStatus, 0, e.vuln, info.Name); });
            }
        var shownOn = (main?.Handle as SimCharacter)?.GameObjectId ?? (caught.FirstOrDefault()?.Handle as SimCharacter)?.GameObjectId ?? caster.GameObjectId;
        // A ring round a player spares the one in the middle, who is still who it is drawn on.
        if (area.Kind == "donut" && H.Party().Where(p => p.Alive && Vector2.Distance(Flat(p.Position), Flat(area.At)) < 1f)
                .OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(area.At))).FirstOrDefault()?.Handle is SimCharacter middle)
            shownOn = middle.GameObjectId;
        if (targets.Count == 0) targets.Add(new ActionEffectTarget(shownOn));
        // Centred on the player it is aimed at: it goes off where that player is now, not where the recorded one stood.
        var onPlayer = main != null && area.Kind is "circle" or "donut" && Vector3.DistanceSquared(area.At, main.Position) < 0.01f;
        if (onPlayer && RecordedSpot(e.on is "MT" or "OT" && e.hits is { Length: > 0 } ? e.hits[0] : MainOf(e), e.t) is { } recordedSpot) aims.Add((Now, recordedSpot, area.At));
        aims.RemoveAll(x => Now - x.At > 5f);
        aimUsed.RemoveWhere(x => Now - x.At > 5f);
        // A written attack that leaves its spot out goes off from its caster (as in AreaOf).
        var shownAt = onPlayer || e.a != null && follows.ContainsKey(e.a) ? area.At - Middle : e.ax is { } ax && e.az is { } az ? Local(ax, az)
            : file.Written && e.x == 0f && e.z == 0f ? caster.Position : Local(e.x, e.z);
        var sequence = caster.Casting.NativeActionEffect(e.id, 0.3f, (ushort)e.id, 0, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0,
            rotation: facing, position: shownAt, animationTargetId: SimHost.DrawnOn(e.id, caster, area.At - Middle, shownOn), targets: targets);

        var cause = info.Name.Length > 0 ? info.Name : $"action {e.id}";
        if (results.Count > 0)
            After(HitLands, () =>
            {
                PartyHealth.Wipe = results.Count(r => r.Member.IsAlive()) == H.Party().Count(p => p.Alive) && results.All(r => r.Amount >= PartyHealth.Read(r.Member).Item2 * 2ul);
                try
                {
                    for (var i = 0; i < results.Count; i++)
                    {
                        var (member, amount) = results[i];
                        if (!member.IsAlive()) continue;
                        var left = PartyHealth.Lose(member, amount, info.NeverKills);
                        if (sequence != 0) member.Proxy?.ReceiveEffectResult(sequence, (byte)targets.FindIndex(t => t.Id == member.GameObjectId), left);
                        if (left == 0) member.Die(e.id, cause);
                    }
                }
                finally { PartyHealth.Wipe = false; }
            });
        // A copy that jumped onto its target stays where it landed.
        if (info.Lands && main is { } leapt && file.Written) caster.MoveTo(leapt.Position - Middle, MathF.Max(20f, Vector3.Distance(caster.Position + Middle, leapt.Position) / 0.45f));
        else if (info.Lands && main is { } landedOn) caster.SetPosition(new Placement(landedOn.Position - Middle, Shapes.Toward(caster.Position + Middle, landedOn.Position)));
        // What it leaves on those it caught, as the recording has it (each kind once).
        if (e.gives is { Length: > 0 } gives && caught.Count > 0)
        {
            var kinds = new Dictionary<uint, (float Seconds, uint Param)>();
            foreach (var g in gives)
                if (g.Length >= 4) kinds[Convert.ToUInt32(g[1])] = (Convert.ToSingle(g[2]), Convert.ToUInt32(g[3]));
            var slots = caught.Select(c => c.Slot).ToList();
            After(0.25f, () =>
            {
                foreach (var slot in slots)
                    if (H.Party().FirstOrDefault(p => p.Slot == slot) is { Alive: true } still)
                        foreach (var (status, (seconds, param)) in kinds)
                        {
                            H.ApplyStatus(still, status, param, seconds, cause);
                            if (status == ConfusedStatus) Confuse(still, seconds);
                        }
            });
        }
    }

    // Thrown away from its caster, or ("facing") all one way: the way it faces.
    private Vector3 ThrownFrom(KnockInfo knock, Event e, SimEnemy caster)
        => knock.From == "facing" ? Middle - Shapes.Direction(Rot(e.f)) * 1000f : caster.Position + Middle;

    // ---- dangerous floor: a broken tile, a pool, the room outside a narrowed arena
    private readonly Dictionary<string, (Vector3 At, float Rotation)> aimKept = new();
    private readonly Dictionary<string, (Event E, float From, float Until)> zones = new();
    private readonly Dictionary<string, float> inZone = new();
    private float zoneTick;

    private static bool InZone(Event e, Vector3 p)
    {
        var off = Flat(p) - new Vector2(e.x, e.z);
        var ahead = Flat(Shapes.Direction(Rot(e.f)));
        var along = MathF.Abs(Vector2.Dot(off, ahead));
        var across = MathF.Abs(off.X * ahead.Y - off.Y * ahead.X);
        return e.n switch
        {
            "donut" => off.Length() <= e.s && off.Length() >= e.l,
            "rect" => across <= e.s && along <= e.l,
            "outrect" => across > e.s || along > e.l,
            // A flooded square room: four stands and the walks between them are dry, less the stand that has gone (i: north-west,
            // north-east, south-west, south-east). s: how much narrower they count as.
            "flood" => Flooded(off, e.i, e.s),
            // All but i round platforms, s across from middle to edge, l out from the middle, the first of them f round.
            "islands" => Enumerable.Range(0, Math.Max(1, e.i)).All(k => Vector2.Distance(Flat(p), Island(e, k)) > e.s),
            _ => off.Length() <= e.s,
        };
    }

    private static bool Flooded(Vector2 off, int gone, float by)
    {
        var (x, z) = (MathF.Abs(off.X), MathF.Abs(off.Y));
        var stand = x >= 5.5f + by && x <= 13.5f - by && z >= 5.5f + by && z <= 13.5f - by;
        if (gone > 0 && (off.X > 0f ? 1 : 0) + (off.Y > 0f ? 2 : 0) + 1 == gone && x > 5.5f - by && z > 5.5f - by) return true;
        if (stand) return false;
        return !(x >= 7.5f + by / 2f && x <= 11.5f - by / 2f && z < 5.5f + by || z >= 7.5f + by / 2f && z <= 11.5f - by / 2f && x < 5.5f + by);
    }

    private static Vector2 Island(Event e, int k) => new Vector2(e.x, e.z) + Flat(Shapes.Direction(Rot(e.f + 360f / Math.Max(1, e.i) * k))) * e.l;

    // Platforms with nothing between them: walking up to the edge that faces the next one carries a player over, as
    // the winds there do.
    private float leaptAt = -99f;
    private void Leaps()
    {
        if (Now - leaptAt < 2f) return;
        foreach (var z in zones.Values.Where(z => z.E.n == "islands").Select(z => z.E).ToList())
            foreach (var p in H.Party().Where(p => p.Alive && p.Handle is not SimPartyNpc))
            {
                var at = Flat(p.Position);
                var from = Enumerable.Range(0, z.i).OrderBy(k => Vector2.Distance(at, Island(z, k))).First();
                var here = Island(z, from);
                if (Vector2.Distance(at, here) < z.s - 1.6f) continue;
                foreach (var k in new[] { (from + 1) % z.i, (from + z.i - 1) % z.i })
                {
                    var there = Island(z, k);
                    if (Vector2.Dot(Vector2.Normalize(at - here), Vector2.Normalize(there - here)) < 0.94f) continue;
                    if (zones.Values.Any(o => o.E != z && o.E.v && Now >= o.From && InZone(o.E, new Vector3(there.X, p.Position.Y, there.Y)))) continue;
                    var way = Vector2.Normalize(there - at);
                    leaptAt = Now;
                    H.Knockback(p, p.Position - new Vector3(way.X, 0f, way.Y), Vector2.Distance(at, there) - z.s + 3.5f);
                    return;
                }
            }
    }

    // How far off a zone a bot keeps: the same shape, a little larger.
    private static Event Widened(Event e, float by)
    {
        var w = e.Copy();
        if (e.n == "outrect") { w.s -= by; w.l -= by; }
        else if (e.n == "islands") w.s -= by;
        else if (e.n == "flood") w.s = by;
        else if (e.n == "donut") { w.s += by; w.l = MathF.Max(0f, w.l - by); }
        else { w.s += by; if (e.n == "rect") w.l += by; }
        return w;
    }

    // A gap between here and there that would kill whoever walked it (round platforms aside, which have winds between them).
    private bool Crosses(Vector3 from, Vector3 to)
    {
        var deadly = zones.Values.Where(z => z.E.v && z.E.n is not ("islands" or "outrect") && z.From - Now < 2f && Now <= z.Until && !InZone(z.E, from)).Select(z => z.E).ToList();
        if (deadly.Count == 0) return false;
        var steps = (int)(Vector2.Distance(Flat(from), Flat(to)) / 0.7f);
        for (var i = 1; i < steps; i++)
            if (deadly.Any(z => InZone(z, Vector3.Lerp(from, to, i / (float)steps)))) return true;
        return false;
    }

    private bool ClearOfZones(Vector3 p, float by = 0.7f) => zones.Values.All(z => Now > z.Until || z.From - Now > 2.5f || !InZone(Widened(z.E, by), p));

    // Where a script sends someone on purpose may be bad (a step through the water before being thrown over it), never deadly.
    private bool NotDeadly(Vector3 p) => zones.Values.All(z => !z.E.v || Now > z.Until || z.From - Now > 2.5f || !InZone(Widened(z.E, 0.2f), p));

    private void Zones(float delta)
    {
        foreach (var key in zones.Where(z => Now > z.Value.Until).Select(z => z.Key).ToList()) zones.Remove(key);
        if (zones.Count == 0) { inZone.Clear(); return; }
        Leaps();
        var tick = (zoneTick += delta) >= 1f;
        if (tick) zoneTick = 0f;
        foreach (var p in H.Party())
        {
            var on = p.Alive ? zones.Values.Where(z => Now >= z.From && InZone(z.E, p.Position)).Select(z => z.E).ToList() : [];
            if (on.Count == 0) { inZone.Remove(p.Slot); continue; }
            var there = inZone[p.Slot] = inZone.GetValueOrDefault(p.Slot) + delta;
            // A moment's grace; longer for a bot, which crosses a corner on its way somewhere rather than stands there.
            var grace = p.IsLocal || p.Handle is not SimPartyNpc ? 0.35f : zones.Values.Any(z => z.E.n == "islands") ? 5f : 1.5f;
            if (there < grace) continue;
            if (on.FirstOrDefault(z => z.v) is { } deadly) { H.Kill(p, deadly.text ?? "fell"); inZone.Remove(p.Slot); }
            else if (tick) H.Strike(7, p.Position, 0f, false, [(p, on.Max(z => z.od > 0f ? z.od : 20f))], on[0].text ?? "the floor");
        }
    }

    // Within the room, `inset` less than its size from the middle.
    private bool InRoom(Vector3 p, float size)
    {
        var off = Flat(p) - Flat(Middle);
        return file?.Square == true ? MathF.Max(MathF.Abs(off.X), MathF.Abs(off.Y)) <= size : off.Length() <= size;
    }

    // Whether they face the spot an attack comes from: within 45 degrees of it, as the game judges gazes.
    private bool Looks(SimCharacter who, Event e)
    {
        var to = Local(e.x, e.z) - who.Position;
        // Out of a player: from where they are, and never into their own eyes.
        if (file is { Written: true } && Seat(e.on) is { Handle: SimCharacter from })
        {
            if (from == who) return false;
            to = from.Position - who.Position;
        }
        var way = MathF.IEEERemainder(MathF.Atan2(to.X, to.Z) - who.Rotation, MathF.Tau);
        return MathF.Abs(way) <= MathF.PI / 4f;
    }

    // One beam taken: a status further on, or the crust off with the last. What it does to their health.
    private float Beam(Actor actor, SimCharacter member, BeamInfo beam, float percent)
    {
        var at = Array.FindLastIndex(beam.Stacks, st => member.HasStatus((ushort)st));
        if (at == beam.Stacks.Length - 1)
        {
            if (!member.HasStatus((ushort)beam.Crust)) return 2000f;
            foreach (var st in beam.Clears.Append(beam.Crust))
                if (member.HasStatus((ushort)st)) H.RemoveStatus(actor, st);
            Log($"{actor.Slot} is through its crust");
            return percent;
        }
        if (at >= 0) H.RemoveStatus(actor, beam.Stacks[at]);
        H.ApplyStatus(actor, beam.Stacks[at + 1], 0, 0f, "a black hole");
        // Still in its crust when the time runs out is a death: seen to by the event that ends it.
        return percent;
    }

    // ---- what the bosses say: the real line through the game's own battle talk when the
    // recording has its row, otherwise the words in chat.
    // Lets a test harness see each line said (it has no chat window).
    public static Action<uint>? Said;

    private void Say(Event e)
    {
        Said?.Invoke((uint)e.id);
        if (e.sheet == "InstanceContentTextData" && e.id != 0 && Enemy(e.a) is { } speaker) { speaker.BattleTalk(e.id, 5000); return; }
        if (string.IsNullOrEmpty(e.text)) return;
        var name = Info(e.a)?.Name ?? e.n ?? "";
        Plugin.ChatGui.Print(new Dalamud.Game.Text.XivChatEntry { Type = Dalamud.Game.Text.XivChatType.NPCDialogueAnnouncements, Name = name, Message = e.text });
    }

    // ---- bots: each picks its own spot from what is about to land. Its part in each hit (be in it -
    // a tower, a stack - or keep out) is the part of the recorded player it plays; where to stand for it
    // is worked out from the area as it will be this run, around its usual place by the boss.
    private const float Horizon = 5.5f;
    private const float BotRun = 6.5f;

    private readonly record struct Threat(float Due, Area Area, Actor? Main, bool OnPlayer, HashSet<string> Wanted, bool Split, List<Vector3>? Hazards);

    // A knockback coming: who it throws (the one it is aimed at, everyone, or whoever its area catches), from where, how far.
    private readonly record struct Knock(float Due, Vector3 From, float Distance, string? Only, bool All, Area? Area);

    private readonly Dictionary<string, float> braced = new();
    private readonly Dictionary<string, (float Until, Event Cast)> tracking = new();
    private readonly Dictionary<string, (float Until, uint Id, string Slot)> castTarget = new();

    private void Track()
    {
        foreach (var (key, (until, cast)) in tracking.ToList())
        {
            if (Now > until || Enemy(key) is not { IsActive: true } caster || Aimed(cast) is not { Alive: true } aimed) { tracking.Remove(key); continue; }
            var from = caster.Position + Middle;
            if (Vector2.DistanceSquared(Flat(from), Flat(aimed.Position)) > 0.25f) caster.SetRotation(Shapes.Toward(from, aimed.Position));
        }
    }
    private readonly Dictionary<string, Vector3> marks = new();

    // Where a seat taking or giving up tethers should be right now.
    private void Holds()
    {
        foreach (var (slot, (take, from, reach, to, until)) in holds.ToList())
        {
            if (Now > until || H.Party().FirstOrDefault(p => p.Slot == slot) is not { Alive: true } me) { holds.Remove(slot); continue; }
            var at = to;
            if (take)
                foreach (var key in from)
                {
                    if (held.TryGetValue(key, out var mine) && mine.Slot == slot) continue;
                    if (Enemy(key) is not { } source) continue;
                    var root = source.Position + Middle;
                    // Before it has anyone: in front of the source, on the way to the middle.
                    var end = held.TryGetValue(key, out var line) && H.Party().FirstOrDefault(p => p.Slot == line.Slot) is { } holder ? holder.Position : Middle;
                    var along = end - root;
                    at = root + along * Math.Clamp(reach / MathF.Max(1f, along.Length()), 0.15f, 0.85f);
                    break;
                }
            else if (from.Any(key => held.TryGetValue(key, out var mine) && mine.Slot == slot)) at = me.Position;
            spots[slot] = (at, until);
        }
    }

    // The next corner on the way to a spot round whatever must not be walked into (black holes).
    private Vector3 Round(Vector3 from, Vector3 to)
    {
        if (file == null || file.Deadly.Count == 0) return to;
        var holes = new List<(Vector2 At, float Keep)>();
        foreach (var enemy in live.Values)
            if (enemy.IsActive && file.Deadly.TryGetValue($"{enemy.BNpcBaseId:X}", out var reach)) holes.Add((Flat(enemy.Position + Middle), reach + 0.9f));
        if (holes.Count == 0) return to;
        var a = Flat(from);
        var b = Flat(to);
        bool Clear(Vector2 p, Vector2 q)
        {
            var d = q - p;
            var len = d.LengthSquared();
            foreach (var (h, keep) in holes)
            {
                var near = Vector2.Distance(h, p + d * (len < 1e-4f ? 0f : Math.Clamp(Vector2.Dot(h - p, d) / len, 0f, 1f)));
                // Standing closer than that already (or having to end there): no closer than it is.
                if (near < MathF.Min(keep, MathF.Min(Vector2.Distance(h, a), Vector2.Distance(h, b)) - 0.02f)) return false;
            }
            return true;
        }
        if (Clear(a, b)) return to;
        var nodes = new List<Vector2> { a, b };
        foreach (var (h, keep) in holes)
            for (var k = 0; k < 8; k++)
            {
                var p = h + new Vector2(MathF.Cos(k * MathF.PI / 4f), MathF.Sin(k * MathF.PI / 4f)) * (keep * 1.12f);
                if (Vector2.Distance(p, Flat(Middle)) < 18.5f && holes.All(o => Vector2.Distance(o.At, p) > o.Keep + 0.02f)) nodes.Add(p);
            }
        var cost = Enumerable.Repeat(float.MaxValue, nodes.Count).ToArray();
        var came = new int[nodes.Count];
        var done = new bool[nodes.Count];
        cost[0] = 0f;
        while (true)
        {
            var i = -1;
            for (var n = 0; n < nodes.Count; n++) if (!done[n] && cost[n] < float.MaxValue && (i < 0 || cost[n] < cost[i])) i = n;
            if (i < 0) return to;
            if (i == 1) break;
            done[i] = true;
            for (var n = 1; n < nodes.Count; n++)
            {
                var way = cost[i] + Vector2.Distance(nodes[i], nodes[n]) + 0.2f;
                if (done[n] || way >= cost[n] || !Clear(nodes[i], nodes[n])) continue;
                cost[n] = way;
                came[n] = i;
            }
        }
        var next = 1;
        while (came[next] != 0) next = came[next];
        return new Vector3(nodes[next].X, to.Y, nodes[next].Y);
    }

    private Vector3? Marked(string? at) => at != null && at.StartsWith("mark:") && marks.TryGetValue(at[5..], out var m) ? m : null;

    private void Plan(float delta)
    {
        if (ctx.Bots == null || now == null || file == null || Now < pullAt && skipTo <= 0f) return; // Starting part-way in: they walk to where they should be during the countdown.
        if ((sincePlan += delta) < 0.25f) return;
        sincePlan = 0f;
        var party = H.Party().ToList();
        var threats = new List<Threat>();
        var knocks = new List<Knock>();
        for (var i = next; i < now.Events.Count; i++)
        {
            var e = now.Events[i];
            var due = baseAt + e.t - Now;
            if (due > Horizon) break;
            if (e.k != "act" || due < -0.1f) continue;
            var info = file.Actions.TryGetValue(e.id.ToString(), out var known) ? known : new ActionInfo();
            if (info.Auto || Enemy(e.a) is not { } caster) continue;
            // Tank-baited (nearest and farthest): who it lands on is only decided as it lands, so it isn't
            // planned around as a threat; the spots in Mechanics put the tanks there.
            if (info.TankBait) continue;
            var main = RangedTarget(e, caster) ?? Aimed(e);
            Area area;
            try { area = AreaOf(e, info, caster, main); }
            catch (Exception) { continue; }
            // A cleave the bots' tank is about to take where the fight wants it held: it comes that way, wherever they are walking from.
            if (info.AimFirst && area.Kind == "cone" && (holdFacing ?? file.Strat?.TankFacing) is { } heldTo && main is { IsLocal: false, Slot: "T1" or "T2" } && caster == ctx.Boss()
                && !(e.a != null && castAim.TryGetValue(e.a, out var fixedAim) && Now <= fixedAim.Until)) area = area with { Rotation = Rot(heldTo) };
            if (file.Knockbacks.TryGetValue(e.id.ToString(), out var kb) && !kb.Faced)
            {
                var fromMain = kb.From == "main" && main != null;
                knocks.Add(new Knock(MathF.Max(0f, due) + kb.Delay, fromMain ? main!.Position : ThrownFrom(kb, e, caster), kb.Distance,
                    area.Kind is "single" or "listed" ? main?.Slot : null, kb.All, area.Kind is "single" or "none" or "listed" ? null : area));
            }
            if (area.Kind is "single" or "none" or "listed") continue;
            // Does no damage (a decoy: the marked ice that is safe to stand in): nothing to avoid. One never
            // seen to catch anyone (Most 0: everyone dodged it, Wings of Destruction) is not known to be
            // harmless, and its hit takes UnseenPercent: avoided like any other.
            if (info.Percent <= 0f && info.TankPercent <= 0f && info.Most > 0 && (e.gives == null || e.gives.Length == 0) && !file.Soaks.ContainsKey(e.id.ToString())
                && !file.Detonate.ContainsKey(e.id.ToString())) continue;
            var wanted = file.Soaks.TryGetValue(e.id.ToString(), out var soak) && !(soak.Assigned && e.hits is { Length: > 0 }) ? Soakers(e, soak, party) : new HashSet<string>((e.hits ?? []).Select(h => TankPart(h, e, main)));
            // Dropped where the plan puts it: only its own target takes it, not whoever the recorded party stacked.
            if (file.Strat is { } plan && (e.id == plan.Puddle || e.id == plan.Rock) && main != null)
            {
                wanted = [main.Slot];
                if (e.id == plan.Puddle && plan.Colors.TryGetValue(main.Slot, out var colour))
                    foreach (var (seat, c) in plan.Colors) if (c == colour) wanted.Add(seat);
            }
            // On the nearest or farthest: theirs alone, unless it is shared, when those the fight names go with them.
            if (file.Ranged.ContainsKey(e.id.ToString()) && main != null) wanted = info.Split && e.hits is { Length: > 1 } together ? [.. together, main.Slot] : [main.Slot];
            // Shared by the tanks: both belong in it, whoever was marked.
            if (info.Share == "tanks") wanted = ["T1", "T2"];
            var hazards = file.Detonate.TryGetValue(e.id.ToString(), out var sets) ? objects.Values.Where(o => sets.Contains(o.Id)).Select(o => o.At).ToList() : null;
            // Anything that hurts nobody it was seen to catch is only kept clear of if it does damage.
            var onPlayer = main != null && area.Kind is "circle" or "donut" && Vector3.DistanceSquared(area.At, main.Position) < 0.01f;
            threats.Add(new Threat(MathF.Max(0f, due), area, main, onPlayer, wanted, info.Split, hazards));
        }

        Holds();
        var (sides, drops) = Strategy(party);
        if (drops.Count > 0 && Now - lastPlanLog >= 1f)
        {
            lastPlanLog = Now;
            Log($"plan {Now - baseAt:0.0}s: " + string.Join(" ", party.Where(p => p.Alive).Select(p =>
                $"{p.Slot}{(hard.Contains(p.Slot) ? "!" : "")}@({p.Position.X - Middle.X:0},{p.Position.Z - Middle.Z:0})" + (drops.TryGetValue(p.Slot, out var d) ? $">({d.X - Middle.X:0},{d.Z - Middle.Z:0})" : ""))));
        }
        var boss = ctx.Boss();
        var bossAt = boss is { IsActive: true } ? boss.Position + Middle : Middle;
        var facing = (holdFacing ?? file.Strat?.TankFacing ?? front ?? file.Strat?.Front) is { } held ? Rot(held) : boss is { IsActive: true } ? boss.Rotation : 0f;
        var reach = boss is { IsActive: true } ? MathF.Max(1f, boss.HitboxRadius) : 3f;
        var arena = MathF.Max(8f, ctx.Fight.ArenaRadius > 0f ? ctx.Fight.ArenaRadius : 20f) - 1f;
        var aggro = ctx.Aggro() ?? "T1";

        // Arrows and puddles on the floor: kept off, unless the bot's part is to go into a puddle now.
        var floor = new List<(Vector3 At, float Radius, uint Id)>();
        foreach (var (key, o) in objects)
        {
            if (spent.Contains(key)) continue;
            if (file.Teleporters.TryGetValue(o.Id.ToString(), out var arrow)) floor.Add((o.At, arrow.Reach + 0.8f, o.Id));
            else if (file.Puddles.TryGetValue(o.Id.ToString(), out var pd)) floor.Add((o.At, pd.Radius + 0.8f, o.Id));
        }
        foreach (var enemy in live.Values)
            if (enemy.IsActive && file.Deadly.TryGetValue($"{enemy.BNpcBaseId:X}", out var deadly)) floor.Add((enemy.Position + Middle, deadly + 1f, 0u));
        var fires = Fires();
        floor.AddRange(fires.Select(f => (f.At, f.Radius + 0.7f, f.Id)));
        // Everyone but the baiters keeps well away from what they are baiting.
        if (baitAt is { } baiting) floor.Add((baiting, 7f, 0u));
        planKnocks = knocks;
        planArrows = floor.Where(f => file.Teleporters.ContainsKey(f.Id.ToString())).Select(f => Flat(f.At)).ToList();
        foreach (var bot in party)
        {
            if (!bot.Alive || bot.IsLocal || bot.Handle is not SimPartyNpc) continue;
            if (confused.ContainsKey(bot.Slot) || bot.Handle is SimCharacter sleeper && sleeper.HasStatus((ushort)SleepStatus)) continue;
            // Set for a knockback about to land: it holds still where it stands so the throw lands where it
            // was lined up for, and only moves again once it has been thrown.
            if (knocks.Where(k => k.All || k.Only == bot.Slot || k.Only == null && k.Area is { } ka && Inside(ka, bot.Position)).Select(k => k.Due).DefaultIfEmpty(99f).Min() is var knockIn
                && knockIn <= 1.2f && !Immune(bot))
                braced[bot.Slot] = MathF.Max(braced.GetValueOrDefault(bot.Slot), Now + knockIn + 0.5f + (zones.Count > 0 ? knocks.Select(k => k.Distance).DefaultIfEmpty(0f).Max() / 18f : 0f));
            if (braced.TryGetValue(bot.Slot, out var bracedTill) && Now < bracedTill)
            {
                // Thrown over a gap: it does not turn round and walk back to where it was standing.
                if (zones.Count > 0 && planned.TryGetValue(bot.Slot, out var stood) && ClearOfZones(bot.Position) && Crosses(bot.Position, stood))
                {
                    planned[bot.Slot] = bot.Position;
                    ctx.Bots.Order(bot.Slot, bot.Position, 7f);
                }
                continue;
            }
            // Landed: whatever it was walking to before it was thrown is forgotten.
            if (Loose && braced.Remove(bot.Slot) && planned.ContainsKey(bot.Slot))
            {
                planned[bot.Slot] = bot.Position;
                ctx.Bots.Order(bot.Slot, bot.Position, 7f);
            }
            var home = Home(bot.Slot, aggro, bossAt, facing, reach, arena);
            if (zones.Count > 0)
            {
                if (Crosses(bot.Position, home)) home = bot.Position;
                // Sent somewhere before the gap was there.
                if (planned.TryGetValue(bot.Slot, out var going) && (Crosses(bot.Position, going) || !ClearOfZones(going) && ClearOfZones(bot.Position)))
                {
                    planned[bot.Slot] = bot.Position;
                    ctx.Bots.Order(bot.Slot, bot.Position, 7f);
                }
            }
            var assigned = drops.TryGetValue(bot.Slot, out var dropAt);
            if (assigned) home = dropAt;
            // Stepping off the line for a spread: north or south, whichever nothing coming lands on.
            // (Kept, unless something that has come into view since lands on it: then picked again.)
            if (flex.TryGetValue(bot.Slot, out var steps) && flexTaken.TryGetValue(bot.Slot, out var kept) && steps.Any(c => Vector3.DistanceSquared(c, kept) < 0.01f)
                && threats.Where(t => !(t.Area.Kind == "circle" && t.Area.Radius >= 40f) && t.Due <= flexAt - Now + 0.3f && !t.OnPlayer).All(t => Fine(t, bot, party, kept)))
            {
                home = ThrownOnto(bot.Slot, kept, file.Strat?.Wall ?? 18f);
                dropAt = home;
                assigned = true;
            }
            // Picked only once everything landing before the spread is in view (so the pick can't be
            // caught out by an attack cast after it).
            else if (flex.TryGetValue(bot.Slot, out steps) && flexAt - Now <= Horizon)
            {
                var others = flexTaken.Where(kv => kv.Key != bot.Slot).Select(kv => kv.Value).ToList();
                var open = steps.Where(c => others.All(o => Vector2.Distance(Flat(o), Flat(c)) > 4f)).ToList();
                if (open.Count == 0) open = steps.ToList();
                // The strat's spread spots are already apart from each other: only what lands on the floor
                // (a cone, a puddle) decides between them, not where the others happen to stand right now.
                bool FineThere(Threat t, Vector3 c) => t.OnPlayer || Fine(t, bot, party, c);
                // Only what lands before the spread is over counts: after it the bot is back on its line spot.
                var spreadIn = flexAt - Now + 0.3f;
                home = open.FirstOrDefault(c => threats.Where(t => !(t.Area.Kind == "circle" && t.Area.Radius >= 40f) && t.Due <= spreadIn).All(t => FineThere(t, c)), open[0]);
                flexTaken[bot.Slot] = home;
                home = ThrownOnto(bot.Slot, home, file.Strat?.Wall ?? 18f);
                drops[bot.Slot] = home;
                dropAt = home;
                assigned = true;
            }
            // Its part. If something about to land covers the spot (a stack spot on the edge of the ice), it
            // stands just clear of it, on the nearest safe side, instead.
            var firstThreats = heldFor.TryGetValue(bot.Slot, out var holdingFor) ? threats.Where(t => t.Due <= holdingFor + 0.3f).ToList() : threats;
            // Where the party goes together, each to their own spot: what is aimed at someone is taken care of by the
            // spots, and says nothing yet while they are all still on their way.
            // Nor does what lands once they have moved on from there.
            if (Loose)
            {
                var leaves = spots.TryGetValue(bot.Slot, out var standing) ? standing.Until - Now + 0.2f : 99f;
                firstThreats = firstThreats.Where(t => t.Main == null && t.Due <= leaves).ToList();
            }
            if (!wary.Contains(bot.Slot) && trusted.TryGetValue(bot.Slot, out var trustedTill) && Now < trustedTill) firstThreats = [];
            // Not time to go yet: it keeps where it is, and out of the way of whatever comes before (what comes with
            // or after its part is what its spot is for).
            var before = 99f;
            if (Loose && assigned && spotBy.TryGetValue(bot.Slot, out var goBy)
                && !(setOff.TryGetValue(bot.Slot, out var bound) && Vector3.Distance(bound, dropAt) < 0.05f)
                && Now < goBy - Vector2.Distance(Flat(bot.Position), Flat(dropAt)) / BotRun - 1.0f)
            {
                assigned = false;
                home = bot.Position;
                before = goBy - Now - 0.8f;
            }
            // On its way there now: it does not think again on the last step because it is early.
            else if (assigned) setOff[bot.Slot] = dropAt;
            else setOff.Remove(bot.Slot);
            if (hard.Contains(bot.Slot) && assigned && (trusted.ContainsKey(bot.Slot) && NotDeadly(dropAt) && !(wary.Contains(bot.Slot) && threats.Any(t => t.Main == null && t.Due < 2.5f && !t.Wanted.Contains(bot.Slot) && spots.TryGetValue(bot.Slot, out var stay) && t.Due <= stay.Until - Now && Inside(t.Area, dropAt))) ? dropAt : SafeNear(bot, party, firstThreats, dropAt, arena)) is { } safeSpot)
            {
                // Off anything burning on the floor, unless the spot has to be stood on whatever is there (a tower).
                if (fires.Count > 0 && !pinned.Contains(bot.Slot)) safeSpot = OffFire(bot, party, threats, fires, safeSpot, arena);
                // Not before it has to: leaving at the last moment gives nothing away to anyone reading the bots.
                if (spotBy.TryGetValue(bot.Slot, out var by) && Now < by
                    && Now < by - Vector2.Distance(Flat(bot.Position), Flat(safeSpot)) / BotRun - 1.0f)
                {
                    if (fires.Count == 0) continue;
                    var clear = OffFire(bot, party, threats, fires, bot.Position, arena);
                    if (Vector3.Distance(clear, bot.Position) < 0.3f) continue;
                    safeSpot = clear;
                }
                dropAt = Around(bot.Position, Round(bot.Position, safeSpot), floor, fires, arena, TimeFor(bot));
                // A spot worked out to the inch is stood on to the inch: a yalm off in front of a knockback is three where it lands.
                var near = trusted.ContainsKey(bot.Slot) ? 0.1f : holds.ContainsKey(bot.Slot) ? 0.25f : 0.6f;
                if (Vector2.Distance(Flat(bot.Position), Flat(dropAt)) < near) continue;
                var was = planned.GetValueOrDefault(bot.Slot, new Vector3(float.NaN));
                if (!trusted.ContainsKey(bot.Slot) && !float.IsNaN(was.X) && Vector3.Distance(was, dropAt) < MathF.Min(near, 0.5f)) continue;
                planned[bot.Slot] = dropAt;
                // Late for it: they sprint, as anyone would.
                var pace = spotBy.TryGetValue(bot.Slot, out var due) && due > Now ? Vector2.Distance(Flat(bot.Position), Flat(dropAt)) / MathF.Max(0.1f, due - Now - 0.1f) : 7f;
                ctx.Bots.Order(bot.Slot, dropAt, Math.Clamp(pace, 7f, 8f));
                continue;
            }
            var side = sides ? bot.Slot is "T1" or "T2" or "H1" or "H2" ? -1 : 1 : 0;
            var myKnocks = knocks.Where(k => k.All || k.Only == bot.Slot || k.Only == null && k.Area is { } ka && Inside(ka, bot.Position)).OrderBy(k => k.Due).ToList();
            var mine = threats.Where(t => !(t.Area.Kind == "circle" && t.Area.Radius >= 40f) && t.Due < before).ToList();
            // Where it is is fine and near enough its place: it stays put and keeps attacking.
            if (Vector2.Distance(Flat(bot.Position), Flat(home)) < (assigned ? 1f : 3f) && myKnocks.Count == 0 && ClearOfZones(bot.Position) && mine.All(t => Fine(t, bot, party, bot.Position))
                && (side == 0 || MathF.Sign(bot.Position.X - Middle.X) == side) && floor.All(f => Vector2.Distance(Flat(f.At), Flat(bot.Position)) > f.Radius)) continue;
            var intoPuddle = threats.Any(t => t.Wanted.Contains(bot.Slot) && file.Puddles.Values.Any(pd => t.Area.Kind == "circle" && floor.Any(f => f.Id != 0 && Vector2.Distance(Flat(f.At), Flat(t.Area.At)) < 3f)));
            var baiter = file.Strat?.Baiters.Contains(bot.Slot) == true && baitAt != null;
            var avoid = floor.Where(f => !(intoPuddle && file.Puddles.ContainsKey(f.Id.ToString())) && !(baiter && f.At == baitAt)).Select(f => (f.At, f.Radius)).ToList();
            var spot = Around(bot.Position, Choose(bot, party, mine, home, arena, bossAt, reach, avoid, myKnocks, side, assigned), floor, fires, arena, TimeFor(bot));
            var had = planned.GetValueOrDefault(bot.Slot, new Vector3(float.NaN));
            if (!float.IsNaN(had.X) && Vector3.Distance(had, spot) < 0.8f) continue;
            planned[bot.Slot] = spot;
            var soonest = mine.Where(t => !Fine(t, bot, party, spot)).Select(t => t.Due).DefaultIfEmpty(9f).Min();
            ctx.Bots.Order(bot.Slot, spot, soonest < 4f ? 7f : 6f);
        }
        foreach (var bot in party) if (bot.Alive && !bot.IsLocal && bot.Handle is SimPartyNpc && !(braced.TryGetValue(bot.Slot, out var tillThen) && Now < tillThen)) WaitForIt(bot, party, threats, drops.ContainsKey(bot.Slot));
    }

    // Whatever its way leads through as it goes off is let go off first, from where it is clear of it, unless its own part won't wait.
    private void WaitForIt(Actor bot, List<Actor> party, List<Threat> threats, bool assigned)
    {
        if (!planned.TryGetValue(bot.Slot, out var to)) return;
        var way = Flat(to) - Flat(bot.Position);
        var length = way.Length();
        if (length < 0.4f) { Edge(bot, threats); return; }
        Vector3 After(float seconds) => bot.Position + new Vector3(way.X, 0f, way.Y) / length * MathF.Min(length, 7f * MathF.Max(0f, seconds));
        // Off a twister under its feet first of all.
        if (objects.Values.Any(o => file!.Puddles.TryGetValue(o.Id.ToString(), out var pd) && pd.Alone && Vector2.Distance(Flat(o.At), Flat(bot.Position)) < pd.Radius + 1f)) return;
        // Nothing about to land where it is.
        bool Safe(float until) => !threats.Any(o => o.Main == null && !o.OnPlayer && o.Due < until && !o.Wanted.Contains(bot.Slot) && !(o.Area.Kind == "circle" && o.Area.Radius >= 40f) && Inside(o.Area, bot.Position));
        foreach (var t in threats)
        {
            // On somebody else: not out of it, if it is to be shared, or into it, if it isn't theirs, just as it lands.
            if (t.Due is > 0f and <= 1.2f && t.OnPlayer && t.Main != null && t.Main.Slot != bot.Slot && Fine(t, bot, party, bot.Position) && !Fine(t, bot, party, After(t.Due + 0.1f)) && Safe(t.Due + 1f)
                && Vector2.Distance(Flat(t.Main.Position), Flat(After(t.Due + 0.1f))) is var off && (t.Wanted.Contains(bot.Slot) || off < t.Area.Radius + 0.2f)
                && !(spotBy.TryGetValue(bot.Slot, out var hurry) && hurry < Now + t.Due + length / BotRun + 0.1f)
                && !(spots.TryGetValue(bot.Slot, out var going) && going.Until - Now < t.Due + length / BotRun + 0.4f))
            {
                planned[bot.Slot] = bot.Position;
                ctx.Bots.Order(bot.Slot, bot.Position, 7f);
                return;
            }
            // Sharing something: nobody leaves the others with it, or takes it away from them, before it has landed.
            if (t.Due is > 0f and <= 1.2f && t.OnPlayer && t.Split && t.Main != null && (t.Main.Slot == bot.Slot || t.Wanted.Contains(bot.Slot))
                && !(spotBy.TryGetValue(bot.Slot, out var now_) && now_ < Now + 0.5f))
            {
                var reach = t.Area.Radius;
                var then = Flat(After(t.Due + 0.15f));
                var with = t.Main.Slot == bot.Slot ? party.Where(o => o.Alive && o.Slot != bot.Slot && t.Wanted.Contains(o.Slot)).ToList() : [t.Main];
                if (with.Count > 0 && with.All(o => Vector2.Distance(Flat(o.Position), Flat(bot.Position)) < reach - 0.3f)
                    && (t.Main.Slot == bot.Slot && Fine(t, bot, party, bot.Position) && !Fine(t, bot, party, After(t.Due + 0.1f)) || with.Any(o => Vector2.Distance(Flat(o.Position), then) > reach - 0.8f && !(planned.TryGetValue(o.Slot, out var theirs) && Vector2.Distance(Flat(theirs), Flat(to)) < reach - 0.8f)))
                    && Safe(t.Due + 1f))
                {
                    planned[bot.Slot] = bot.Position;
                    ctx.Bots.Order(bot.Slot, bot.Position, 7f);
                    return;
                }
            }
            // Set for something on each of them: not back among the others before it has gone off.
            if (t.Due is > 0f and <= 1.2f && t.OnPlayer && !t.Split && t.Wanted.Count <= 1 && t.Main?.Slot == bot.Slot && Fine(t, bot, party, bot.Position) && !Fine(t, bot, party, After(t.Due + 0.1f))
                && !threats.Any(o => o.Due < t.Due + 2.5f && !o.Equals(t)
                    && (o.OnPlayer ? o.Main?.Slot == bot.Slot && o.Due > t.Due + 0.3f : o.Main == null && !(o.Area.Kind == "circle" && o.Area.Radius >= 40f) && !o.Wanted.Contains(bot.Slot) && Inside(Grown(o.Area), bot.Position))))
            {
                planned[bot.Slot] = bot.Position;
                ctx.Bots.Order(bot.Slot, bot.Position, 7f);
                return;
            }
            if (t.Due is <= 0f or > 1.6f || t.Main != null || t.OnPlayer || t.Wanted.Contains(bot.Slot) || t.Area.Kind == "circle" && t.Area.Radius >= 40f) continue;
            if (spotBy.TryGetValue(bot.Slot, out var by) && by < Now + t.Due + length / BotRun + 0.05f) continue;
            // Off to be apart from the others in time for something on each of them, or to a spot with no time to it: no waiting.
            if (assigned && !spotBy.ContainsKey(bot.Slot) && !(spots.TryGetValue(bot.Slot, out var kept) && kept.Until - Now > t.Due + length / BotRun + 0.5f) || threats.Any(o => o.OnPlayer && o.Due > 0f && o.Due < t.Due + length / BotRun + 0.5f && (o.Main?.Slot == bot.Slot || o.Wanted.Contains(bot.Slot) || !Fine(o, bot, party, bot.Position)))) continue;
            // Where it is as the blow lands, a little sooner or later.
            var caught = false;
            foreach (var at in new[] { t.Due - 0.75f, t.Due - 0.6f, t.Due - 0.45f, t.Due - 0.3f, t.Due - 0.15f, t.Due, t.Due + 0.15f })
                caught |= at > 0f && Inside(at < t.Due - 0.2f ? t.Area : Grown(t.Area), After(at));
            // (at its very edge it is no place to wait)
            if (!caught || Inside(t.Area with { Radius = t.Area.Radius + 0.4f, HalfWidth = t.Area.HalfWidth + 0.4f, HalfAngle = t.Area.Kind == "cone" ? t.Area.HalfAngle + 3f : t.Area.HalfAngle }, bot.Position)) continue;
            // Nor where something else is about to land, too soon after to be off again.
            // (close in to a cone's point it is only a step out of the next one)
            if (!Safe(t.Due + (t.Area.Kind == "cone" ? Math.Clamp(0.15f + Vector2.Distance(Flat(t.Area.At), Flat(bot.Position)) * 0.12f, 0.35f, 1.2f) : 1.2f))) continue;
            planned[bot.Slot] = bot.Position;
            ctx.Bots.Order(bot.Slot, bot.Position, 7f);
            return;
        }
    }

    // Standing where it should be, but just within the edge of a puddle about to go off: the step it takes to be out of it.
    private void Edge(Actor bot, List<Threat> threats)
    {
        foreach (var t in threats)
        {
            // (one that was left where somebody stood is a puddle; one still on somebody is theirs)
            if (t.Due is <= 0f or > 1.4f || (t.Main != null || t.OnPlayer) && (t.Main == null || Vector2.Distance(Flat(t.Main.Position), Flat(t.Area.At)) < 1.5f) || t.Split || t.Wanted.Contains(bot.Slot) || t.Main == null && t.Wanted.Count > 0 || t.Area.Kind != "circle" || t.Area.Radius is < 2f or > 15f || t.Area.Inner > 0f) continue;
            // Off somewhere else before it lands: that will do.
            if (spots.TryGetValue(bot.Slot, out var leg) && leg.Until - Now < t.Due + 0.1f) continue;
            // Lined up for a throw that comes with it: not a step off that.
            if (planKnocks.Any(k => k.Due > -0.5f && k.Due < t.Due + 1f && (k.All || k.Only == null || k.Only == bot.Slot))) continue;
            var out_ = Flat(bot.Position) - Flat(t.Area.At);
            var step = t.Area.Radius + 0.6f - out_.Length();
            if (step is <= 0.1f or > 2.5f || out_.Length() < 0.5f) continue;
            foreach (var turn in new[] { 0f, 0.5f, -0.5f, 1f, -1f })
            {
                var (sin, cos) = MathF.SinCos(turn);
                var way = out_ / out_.Length();
                var to = bot.Position + new Vector3(way.X * cos - way.Y * sin, 0f, way.X * sin + way.Y * cos) * (step / MathF.Max(0.5f, cos));
                if (threats.Any(o => o.Main == null && !o.OnPlayer && o.Due < t.Due + 1.5f && !o.Wanted.Contains(bot.Slot) && !(o.Area.Kind == "circle" && o.Area.Radius >= 40f) && Inside(o.Area, to))
                    || !ClearOfZones(to) || objects.Values.Any(o => file!.Puddles.TryGetValue(o.Id.ToString(), out var pd) && Vector2.Distance(Flat(o.At), Flat(to)) < pd.Radius + 0.3f)) continue;
                planned[bot.Slot] = to;
                // ...and stays out of it until it has gone off.
                braced[bot.Slot] = MathF.Max(braced.GetValueOrDefault(bot.Slot), Now + t.Due + 0.1f);
                ctx.Bots.Order(bot.Slot, to, 7f);
                return;
            }
        }
    }

    // What burns on the floor, or is about to: where Liquid Hell or a Hypernova has just landed, before its fire is there.
    private List<(Vector3 At, float Radius, uint Id)> Fires()
    {
        var fires = new List<(Vector3, float, uint)>();
        if (file == null || now == null || file.Auras.Values.All(a => a.Tick <= 0f)) return fires;
        foreach (var o in objects.Values)
            if (file.Auras.TryGetValue(o.Id.ToString(), out var lit) && lit.Tick > 0f) fires.Add((o.At, lit.Radius, o.Id));
        foreach (var e in now.Events)
        {
            var due = baseAt + e.t - Now;
            if (due > 2f) break;
            if (due > 0f && e.k == "obj" && e.at != null && e.at.StartsWith("mark:") && marks.TryGetValue(e.at[5..], out var landed)
                && file.Auras.TryGetValue(e.id.ToString(), out var soon) && soon.Tick > 0f) fires.Add((landed, soon.Radius, e.id));
        }
        return fires;
    }

    // The nearest place to a spot that is clear of the fires and of whatever is about to land.
    private Vector3 OffFire(Actor bot, List<Actor> party, List<Threat> threats, List<(Vector3 At, float Radius, uint Id)> fires, Vector3 spot, float arena)
    {
        bool Clear(Vector3 p) => fires.All(f => Vector2.Distance(Flat(f.At), Flat(p)) > f.Radius + 0.7f);
        if (Clear(spot)) return spot;
        var danger = threats.Where(t => t.Main == null && t.Due < 3f && !(t.Area.Kind == "circle" && t.Area.Radius >= 40f) && !t.Wanted.Contains(bot.Slot)).ToList();
        // Its place is on fire, with cones sweeping round the room: where it is does as well, until something is about to land there or it is needed with the others.
        if (Vector2.Distance(Flat(bot.Position), Flat(spot)) < 9f && danger.Count(t => t.Area.Kind == "cone") >= 3 && Clear(bot.Position) && ClearOfZones(bot.Position) && danger.All(t => t.Due > 1.3f || Fine(t, bot, party, bot.Position))
            && !threats.Any(t => t.Due < 5f && t.Wanted.Contains(bot.Slot) && !(t.Area.Kind == "circle" && t.Area.Radius >= 40f))) return bot.Position;
        for (var r = 1f; r <= 9f; r += 0.5f)
            for (var a = 0; a < 360; a += 15)
            {
                var p = spot + Shapes.Direction(a * Shapes.Deg) * r;
                if (InRoom(p, arena) && Clear(p) && ClearOfZones(p) && danger.All(t => Fine(t, bot, party, p))) return p;
            }
        // Nowhere near it just now: it stays where it is for as long as that is all right.
        return Clear(bot.Position) && ClearOfZones(bot.Position) && danger.All(t => t.Due > 1.2f || Fine(t, bot, party, bot.Position)) ? bot.Position : spot;
    }

    // The way to a spot that walks over no arrow (stepping on one sends you off), through nothing that catches
    // whoever steps on it and through no fire: straight there when nothing is in the way, else the first corner
    // of the shortest way round. Fire is walked through only when there is no time to go round it.
    private Vector3 Around(Vector3 from, Vector3 to, List<(Vector3 At, float Radius, uint Id)> floor, List<(Vector3 At, float Radius, uint Id)> fires, float arena, float time)
    {
        if (file == null) return to;
        var a = Flat(from);
        var b = Flat(to);
        if (Vector2.Distance(a, b) < 0.5f) return to;
        var deadly = floor.Where(f => file.Teleporters.ContainsKey(f.Id.ToString()) || file.Puddles.TryGetValue(f.Id.ToString(), out var pd) && pd.Alone).Select(f => (At: Flat(f.At), Clear: 2.1f)).ToList();
        var burning = zones.Values.Where(z => z.E.n == "circle" && !z.E.v && z.E.s <= 9f && z.From - Now < 0.8f && Now < z.Until).Select(z => (At: new Vector2(z.E.x, z.E.z), Clear: z.E.s + 0.4f))
            .Concat(fires.Select(f => (At: Flat(f.At), Clear: f.Radius + 0.4f))).ToList();
        if (burning.Count > 0)
        {
            var (corner, length) = Way(a, b, deadly.Concat(burning).ToList(), arena);
            if (length >= 0f && length / BotRun <= time) return new Vector3(corner.X, to.Y, corner.Y);
        }
        var (past, _) = Way(a, b, deadly, arena);
        return new Vector3(past.X, to.Y, past.Y);
    }

    // How long this one has to get where it is going.
    private float TimeFor(Actor bot) => spotBy.TryGetValue(bot.Slot, out var by) ? MathF.Max(0f, by - Now + 0.3f)
        : spots.TryGetValue(bot.Slot, out var kept) ? MathF.Max(0f, kept.Until - Now - 1f) : 20f;

    // The first corner of the shortest way between two points past round things, and how long that way is (-1: there is none).
    private (Vector2 First, float Length) Way(Vector2 a, Vector2 b, List<(Vector2 At, float Clear)> round, float arena)
    {
        // What they stand in already, or are going into, is not in the way.
        var things = round.Where(o => Vector2.Distance(o.At, a) >= o.Clear * 0.75f && Vector2.Distance(o.At, b) >= o.Clear * 0.75f).ToList();
        bool Open(Vector2 p, Vector2 q)
        {
            var d = q - p;
            var length = d.LengthSquared();
            foreach (var o in things)
            {
                var t = length < 0.0001f ? 0f : Math.Clamp(Vector2.Dot(o.At - p, d) / length, 0f, 1f);
                // Starting or ending close by it: only no closer than that.
                var need = MathF.Min(o.Clear, MathF.Min(Vector2.Distance(o.At, p), Vector2.Distance(o.At, q)) - 0.02f);
                if (Vector2.Distance(o.At, p + d * t) < need) return false;
            }
            return true;
        }
        if (Open(a, b)) return (b, Vector2.Distance(a, b));
        var middle = Flat(Middle);
        var nodes = new List<Vector2> { a, b };
        foreach (var o in things)
            for (var i = 0; i < 10; i++)
            {
                var (sin, cos) = MathF.SinCos(MathF.PI / 5f * i);
                var p = o.At + new Vector2(sin, cos) * (o.Clear + 0.1f) / MathF.Cos(MathF.PI / 10f);
                if (Vector2.Distance(p, middle) > arena - 1f || things.Any(x => Vector2.Distance(x.At, p) < x.Clear)) continue;
                nodes.Add(p);
            }
        var cost = Enumerable.Repeat(float.MaxValue, nodes.Count).ToArray();
        var before = new int[nodes.Count];
        var done = new bool[nodes.Count];
        cost[0] = 0f;
        while (true)
        {
            var at = -1;
            for (var i = 0; i < nodes.Count; i++) if (!done[i] && cost[i] < float.MaxValue && (at < 0 || cost[i] < cost[at])) at = i;
            if (at < 0) return (b, -1f);
            if (at == 1) break;
            done[at] = true;
            for (var i = 1; i < nodes.Count; i++)
            {
                if (done[i]) continue;
                var there = cost[at] + Vector2.Distance(nodes[at], nodes[i]);
                if (there >= cost[i] || !Open(nodes[at], nodes[i])) continue;
                cost[i] = there;
                before[i] = at;
            }
        }
        var first = 1;
        while (before[first] != 0) first = before[first];
        return (nodes[first], cost[1]);
    }

    // Where a seat stands when nothing is coming: tanks in front, melee at the flanks, the rest a few
    // steps back behind the boss.
    private Vector3 Home(string slot, string aggro, Vector3 bossAt, float facing, float reach, float arena)
    {
        if (file?.Homes.TryGetValue(slot, out var own) == true && own.Length >= 2) return Middle + new Vector3(own[0], 0f, own[1]);
        float angle, distance;
        if (slot == aggro) { angle = 0f; distance = reach + 1f; }
        else if (slot is "T1" or "T2") { angle = 35f; distance = reach + 1.5f; }
        else if (slot == "D1") { angle = 135f; distance = reach + 1.2f; }
        else if (slot == "D2") { angle = -135f; distance = reach + 1.2f; }
        else if (slot == "D3") { angle = 160f; distance = reach + 8f; }
        else if (slot == "D4") { angle = -160f; distance = reach + 8f; }
        else if (slot == "H1") { angle = 150f; distance = reach + 6f; }
        else { angle = -150f; distance = reach + 6f; }
        var spot = bossAt + Shapes.Direction(facing + angle * Shapes.Deg) * distance;
        var off = spot - Middle;
        if (!InRoom(spot, arena)) spot = Middle + Vector3.Normalize(off) * arena;
        return spot;
    }

    private Vector3? SafeNear(Actor bot, List<Actor> party, List<Threat> threats, Vector3 spot, float arena)
    {
        var danger = threats.Where(t => t.Due < 4f && !(t.Area.Kind == "circle" && t.Area.Radius >= 40f) && !t.Wanted.Contains(bot.Slot)).ToList();
        // A throw coming for it must not land it on an arrow (which would carry it off).
        var throws = planKnocks.Where(k => k.Due < 4f && (k.All || k.Only == bot.Slot || k.Only == null && k.Area is { } ka && Inside(ka, spot))).ToList();
        bool Lands(Vector3 p) => throws.All(k =>
        {
            var away = Flat(p) - Flat(k.From);
            var to = Flat(p) + (away.LengthSquared() > 0.01f ? Vector2.Normalize(away) : Vector2.UnitX) * k.Distance;
            return planArrows.All(a => Vector2.Distance(a, to) > 2.2f);
        });
        bool Safe(Vector3 p) => InRoom(p, arena) && ClearOfZones(p) && danger.All(t => Fine(t, bot, party, p)) && Lands(p);
        if (Safe(spot)) return spot;
        for (var r = 0.5f; r <= 4f; r += 0.5f)
        {
            Vector3? best = null;
            for (var a = 0; a < 360; a += 10)
            {
                var p = spot + Shapes.Direction(a * Shapes.Deg) * r;
                if (Safe(p)) { best = p; break; }
            }
            if (best != null) return best;
        }
        return null;
    }

    private bool Fine(Threat t, Actor bot, List<Actor> party, Vector3 p)
    {
        var mine = t.Wanted.Contains(bot.Slot);
        if (t.OnPlayer && t.Main != null)
        {
            if (t.Main.Slot == bot.Slot && t.Hazards is { Count: > 0 } && t.Hazards.Any(h => Vector2.Distance(Flat(h), Flat(p)) < t.Area.Radius + 1f)) return false;
            if (t.Main.Slot == bot.Slot)
                // Marked: nobody who was not also caught by it in the recording near enough to share it.
                return party.All(o => o.Slot == bot.Slot || !o.Alive || t.Wanted.Contains(o.Slot) || Vector2.Distance(Flat(o.Position), Flat(p)) > t.Area.Radius + 0.5f);
            var near = Vector2.Distance(Flat(t.Main.Position), Flat(p));
            return mine ? near < MathF.Max(1f, t.Area.Radius - 1f) : near > t.Area.Radius + 0.8f;
        }
        var inside = Inside(t.Area, p);
        return mine ? inside && Inside(t.Area with { Radius = MathF.Max(0.5f, t.Area.Radius - 0.7f), HalfWidth = MathF.Max(0.3f, t.Area.HalfWidth - 0.5f) }, p) : !inside && !Inside(Grown(t.Area), p);
    }

    // Who stands in a tower: one of the same group (supports or damage dealers) as the player it was
    // dropped on, not that player, and not one already standing in another; nearest first, west to east.
    private HashSet<string> Soakers(Event e, SoakInfo soak, List<Actor> party)
    {
        if (soakers.TryGetValue(e, out var known)) return [known];
        if (now == null) return [];
        var burst = now.Events.Where(x => x.k == "act" && x.id == e.id && MathF.Abs(x.t - e.t) < 0.3f).ToList();
        var droppers = burst.Select(x => x.a != null ? follows.GetValueOrDefault(x.a) : null).Where(d => d != null).Select(d => d!).ToHashSet();
        foreach (var (at, slot) in leftBy) if (Now - at < 10f) droppers.Add(slot);
        if (soak.InOrder)
        {
            // Not decided until every tower has dropped where its beam landed: the beams pick who is free.
            if (burst.Any(x => x.a == null || !leftOn.ContainsKey(x.a))) return [];
            // Towers west to east to those who were not hit, in party list order (lower number west).
            var free = party.Where(p => p.Alive && !droppers.Contains(p.Slot)).OrderBy(p => Array.IndexOf(Seats, p.Slot)).ToList();
            var n = 0;
            foreach (var tower in burst.OrderBy(x => Enemy(x.a) is { } c ? c.Position.X : x.x - Middle.X))
                if (n < free.Count) soakers[tower] = free[n++].Slot;
            return soakers.TryGetValue(e, out var inLine) ? [inLine] : [];
        }
        var taken = new HashSet<string>(soakers.Where(kv => burst.Contains(kv.Key)).Select(kv => kv.Value));
        foreach (var tower in burst.OrderBy(x => Enemy(x.a)?.Position.X ?? x.x))
        {
            if (soakers.ContainsKey(tower)) continue;
            var at = Enemy(tower.a) is { } c ? c.Position + Middle : World3(tower.x, tower.z);
            var dropper = tower.a != null ? follows.GetValueOrDefault(tower.a) : null;
            var supports = dropper is "T1" or "T2" or "H1" or "H2";
            var who = party.Where(p => p.Alive && !droppers.Contains(p.Slot) && !taken.Contains(p.Slot)
                    && (!soak.SameGroup || dropper == null || (p.Slot is "T1" or "T2" or "H1" or "H2") == supports))
                .OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(at))).FirstOrDefault();
            if (who == null) continue;
            soakers[tower] = who.Slot;
            taken.Add(who.Slot);
        }
        return soakers.TryGetValue(e, out var mine) ? [mine] : [];
    }

    // The party's plan for what is coming: whether supports and damage dealers split west and east,
    // and the wall spots for puddle droppers and rocks.
    private (bool Sides, Dictionary<string, Vector3> Drops) Strategy(List<Actor> party)
    {
        var drops = new Dictionary<string, Vector3>();
        baitAt = null;
        hard.Clear();
        heldFor.Clear();
        if (file?.Strat is not { } plan || now == null) return (false, drops);
        var sides = false;
        var puddlers = new List<string>();
        var rocks = new List<string>();
        for (var i = next; i < now.Events.Count; i++)
        {
            var e = now.Events[i];
            var due = baseAt + e.t - Now;
            if (due > 10f) break;
            if (e.k != "act") continue;
            if (plan.Sides.Contains(e.id) && due < 7f) sides = true;
            if (e.id == plan.Puddle || e.id == plan.Rock)
            {
                var who = Aimed(e)?.Slot;
                if (who == null) continue;
                (e.id == plan.Puddle ? puddlers : rocks).Add(who);
            }
        }
        // A line for the beams, west to east.
        flex.Clear();
        if (plan.Line is { } line && line.Order.Length > 0)
        {
            float? lineDue = null, beforeDue = null, spreadDue = null;
            for (var i = next; i < now.Events.Count; i++)
            {
                var e = now.Events[i];
                var due = baseAt + e.t - Now;
                if (due > line.Lead) break;
                if (e.k != "act") continue;
                if (lineDue == null && line.Ids.Contains(e.id)) lineDue = due;
                if (lineDue == null && line.Before.Contains(e.id)) beforeDue ??= due;
                if (lineDue == null && line.Spread.Contains(e.id)) spreadDue ??= due;
            }
            // The stack first: supports west, damage dealers east, each half on one spot (knockbacks aimed onto it).
            if (lineDue != null && beforeDue != null)
                foreach (var seat in line.Order)
                {
                    var west = seat is "T1" or "T2" or "H1" or "H2";
                    drops[seat] = ThrownOnto(seat, Middle + new Vector3(west ? -line.StackX : line.StackX, 0f, line.Z), plan.Wall);
                    hard.Add(seat);
                }
            if (lineDue != null && beforeDue == null)
                for (var k = 0; k < line.Order.Length && k < line.X.Length; k++)
                {
                    var at = Middle + new Vector3(line.X[k], 0f, line.Z);
                    drops[line.Order[k]] = ThrownOnto(line.Order[k], at, plan.Wall);
                    hard.Add(line.Order[k]);
                    if (spreadDue != null) flexAt = Now + spreadDue.Value;
                    if (spreadDue != null && !line.Stay.Contains(line.Order[k]))
                        flex[line.Order[k]] = line.Spots.TryGetValue(line.Order[k], out var spots) && spots.Length > 0
                            ? spots.Where(c => c.Length >= 2).Select(c => Middle + new Vector3(c[0], 0f, c[1])).ToArray()
                            : [at + new Vector3(0f, 0f, line.Step), at - new Vector3(0f, 0f, line.Step)];
                }
        }
        // Baiters stand by the caster of what is coming (a crystal), side by side, facing in.
        for (var i = next; i < now.Events.Count; i++)
        {
            var e = now.Events[i];
            if (baseAt + e.t - Now > 8f) break;
            if (e.k != "act" || !plan.Bait.Contains(e.id) || Enemy(e.a) is not { } bait) continue;
            var at = bait.Position + Middle;
            var inward = Vector3.Normalize(new Vector3(Middle.X - at.X, 0f, Middle.Z - at.Z) + new Vector3(0.001f, 0f, 0f));
            var across = new Vector3(-inward.Z, 0f, inward.X);
            for (var b = 0; b < plan.Baiters.Length; b++)
                drops[plan.Baiters[b]] = at + inward * 1.5f + across * (b - (plan.Baiters.Length - 1) / 2f) * 1.2f;
            baitAt = at;
            break;
        }
        // A spot picked for a spread is kept until the spread is over, so the bot does not flip between them.
        if (flex.Count == 0) flexTaken.Clear();
        Mechanics(plan, party, drops);
        TankBaits(plan, party, drops);
        foreach (var (seat, (at, until)) in spots.ToList())
        {
            if (Now > until) { spots.Remove(seat); continue; }
            drops[seat] = at;
            hard.Add(seat);
        }
        if (puddlers.Count + rocks.Count == 0) return (sides, drops);
        // Puddles: each dropper stacks with its colour partner on its colour's cardinal (first set) or
        // intercardinal (second set) at the wall. Once dropped, the rocks spread to their colour's other
        // spot (the intercardinal at the wall; in the second set the cardinal, inside the puddles) and
        // everyone else waits in the middle.
        float[] cardinal = [0f, 90f, 180f, 270f], intercard = [45f, 135f, 225f, 315f];
        Vector3 At(float compass, float radius) => Middle + Shapes.Direction(Rot(compass)) * radius;
        var puddlePending = puddlers.Count > 0;
        var puddleDue = float.MaxValue;
        for (var i = next; i < now.Events.Count; i++)
        {
            var e = now.Events[i];
            if (e.k == "act" && e.id == plan.Puddle) { puddleDue = baseAt + e.t - Now; break; }
        }
        var goNow = puddleDue <= 4.6f;
        if (puddlePending)
        {
            var set = puddleSets;
            // Until it is time to go, everyone waits behind the boss and dodges from there.
            if (!goNow)
            {
                var waiting = party.Where(p => !hard.Contains(p.Slot) && p.Slot is not ("T1" or "T2")).ToList();
                for (var w = 0; w < waiting.Count; w++)
                {
                    drops[waiting[w].Slot] = Middle + new Vector3((w - (waiting.Count - 1) / 2f) * 1.2f, 0f, 3.5f);
                    hard.Add(waiting[w].Slot);
                }
                return (sides, drops);
            }
            foreach (var dropper in puddlers.Distinct())
            {
                if (!plan.Colors.TryGetValue(dropper, out var c) || hard.Contains(dropper)) continue;
                var spot = At(set % 2 == 0 ? cardinal[c] : intercard[c], plan.Wall);
                var holder = party.FirstOrDefault(p => p.Slot == dropper);
                drops[dropper] = spot;
                if (goNow) hard.Add(dropper);
                var partner = plan.Colors.FirstOrDefault(kv => kv.Value == c && kv.Key != dropper && !puddlers.Contains(kv.Key)).Key;
                if (partner == null || hard.Contains(partner)) continue;
                drops[partner] = spot;
                if (goNow) hard.Add(partner);
            }
        }
        else
        {
            var set = Math.Max(0, puddleSets - 1);
            foreach (var rock in rocks.Distinct())
            {
                if (!plan.Colors.TryGetValue(rock, out var c) || hard.Contains(rock)) continue;
                // Out along its colour's line, as far from every puddle lying (a rock touching one sets it off)
                // and from the party in the middle as it can be.
                var compass = set % 2 == 0 ? intercard[c] : cardinal[c];
                var rockSize = file.Actions.TryGetValue(plan.Rock.ToString(), out var rockInfo) && rockInfo.Radius > 0f ? rockInfo.Radius : 5f;
                var lying = objects.Where(o => !spent.Contains(o.Key) && file.Puddles.ContainsKey(o.Value.Id.ToString()))
                    .Select(o => (At: Flat(o.Value.At), Reach: file.Puddles[o.Value.Id.ToString()].Radius)).ToList();
                var best = set % 2 == 0 ? At(compass, plan.Wall) : At(compass, plan.RockIn);
                var bestRoom = float.MinValue;
                for (var r = 4f; r <= plan.Wall + 0.01f; r += 0.5f)
                {
                    var spot = At(compass, r);
                    var room = MathF.Min(r - rockSize - 2f, lying.Count == 0 ? 99f : lying.Min(l => Vector2.Distance(l.At, Flat(spot)) - rockSize - l.Reach));
                    if (room > bestRoom + 0.01f) { bestRoom = room; best = spot; }
                }
                drops[rock] = best;
                hard.Add(rock);
            }
            foreach (var p in party)
                if (!drops.ContainsKey(p.Slot) && !hard.Contains(p.Slot)) { drops[p.Slot] = Middle + Shapes.Direction(Array.IndexOf(Seats, p.Slot) * 45f * Shapes.Deg) * 1f; hard.Add(p.Slot); }
        }
        return (sides, drops);
    }

    // Where to stand so a knockback about to land on this seat throws it onto spot (kept inside the wall).
    private Vector3 ThrownOnto(string seat, Vector3 spot, float wall)
    {
        if (now == null || file == null) return spot;
        for (var i = next; i < now.Events.Count; i++)
        {
            var e = now.Events[i];
            var due = baseAt + e.t - Now;
            if (due > 12f) break;
            if (e.k != "act" || due < 0f || !file.Knockbacks.TryGetValue(e.id.ToString(), out var kb) || kb.From != "caster") continue;
            if (Aimed(e)?.Slot != seat || Enemy(e.a) is not { } from) continue;
            var away = Flat(spot) - Flat(from.Position + Middle);
            if (away.LengthSquared() < 0.01f) return spot;
            var dir = Vector2.Normalize(away);
            var before = new Vector3(spot.X - dir.X * kb.Distance, spot.Y, spot.Z - dir.Y * kb.Distance);
            var off = Flat(before) - Flat(Middle);
            if (off.Length() > wall) { off = Vector2.Normalize(off) * wall; before = new Vector3(Middle.X + off.X, spot.Y, Middle.Z + off.Y); }
            return before;
        }
        return spot;
    }

    // The party's own parts in mechanics that are not about dodging: the main tank holding a cleave
    // where the boss faces, the towers' soakers in them and the players the beams hit out of theirs.
    private void Mechanics(StratInfo plan, List<Actor> party, Dictionary<string, Vector3> drops)
    {
        if (now == null || file == null) return;
        var boss = ctx.Boss();
        var bossAt = boss is { IsActive: true } ? boss.Position + Middle : Middle;
        var reach = boss is { IsActive: true } ? MathF.Max(1f, boss.HitboxRadius) : 3f;
        var cleaveSeen = false;
        for (var i = next; i < now.Events.Count; i++)
        {
            var e = now.Events[i];
            var due = baseAt + e.t - Now;
            if (due > 6f) break;
            if (e.k != "act" || due < -0.2f) continue;
            var info = file.Actions.TryGetValue(e.id.ToString(), out var known) ? known : null;
            // A cleave on the main tank: it holds the boss's front, facing the way the fight wants it. Only the
            // next one counts: the swap's second cleave waits until the first has gone off.
            if (info is { AimFirst: true } && (holdFacing ?? plan.TankFacing) is { } held && Enemy(e.a) is { } caster && caster == boss && !cleaveSeen && Aimed(e) is { IsLocal: false } tank)
            {
                cleaveSeen = true;
                drops[tank.Slot] = bossAt + Shapes.Direction(Rot(held)) * (reach + 1.5f);
                hard.Add(tank.Slot);
                heldFor[tank.Slot] = MathF.Max(0f, due);
                // The other tank (carrying the last hit's vulnerability, or waiting to swap) stays out of it, to the side.
                if (party.FirstOrDefault(p => p.Slot is "T1" or "T2" && p.Slot != tank.Slot) is { IsLocal: false, Alive: true } other)
                {
                    // The side nothing coming right after covers (Gravitational Wave sweeps one half of the room
                    // under a second after the second cleave: no time to walk out of it then).
                    var sideways = held - 90f;
                    foreach (var way in new[] { held - 90f, held + 90f })
                    {
                        var covered = false;
                        for (var j = next; j < now.Events.Count; j++)
                        {
                            var x = now.Events[j];
                            var xDue = baseAt + x.t - Now;
                            if (xDue > due + 4f) break;
                            if (x.k != "act" || xDue < due || !file.Actions.TryGetValue(x.id.ToString(), out var xi) || xi.Kind != "cone" || xi.Centre != "caster" || xi.HalfAngle < 60f) continue;
                            var off = MathF.Abs(((way - x.f) % 360f + 540f) % 360f - 180f);
                            if (off < xi.HalfAngle + 15f) covered = true;
                        }
                        if (!covered) { sideways = way; break; }
                    }
                    drops[other.Slot] = bossAt + Shapes.Direction(Rot(sideways)) * (reach + 3f);
                    hard.Add(other.Slot);
                }
            }
            // A buster the tanks share: the other tank joins the marked one, at the last moment it can.
            if (info is { Share: "tanks" } && Aimed(e) is { Slot: "T1" or "T2" } sharedOn
                && party.FirstOrDefault(p => p.Slot is "T1" or "T2" && p.Slot != sharedOn.Slot) is { IsLocal: false, Alive: true } partner)
            {
                // Where the marked tank stood when this was first planned: both meet there (the marked one, a
                // bot, holds it), so neither walks after the other.
                var key = $"{e.id}@{baseAt + e.t:0.00}";
                if (!sharedAt.TryGetValue(key, out var meet)) sharedAt[key] = meet = sharedOn.Position;
                var toward = Vector2.Distance(Flat(meet), Flat(bossAt)) > 0.1f ? Vector3.Normalize(bossAt - meet) : Vector3.UnitZ;
                drops[partner.Slot] = meet + new Vector3(-toward.Z, 0f, toward.X) * 1.0f;
                hard.Add(partner.Slot);
                spotBy[partner.Slot] = Now + MathF.Max(0f, due);
                if (!sharedOn.IsLocal) { drops[sharedOn.Slot] = meet; hard.Add(sharedOn.Slot); }
            }
            if (plan.Trap != 0 && e.id == plan.Trap && due < 3.5f && Aimed(e) is { } trapped)
            {
                var west = trapped.Slot is "T1" or "T2" or "H1" or "H2";
                var side = Shapes.Direction(Rot(west ? 270f : 90f));
                if (!trapped.IsLocal) { drops[trapped.Slot] = bossAt + side * (reach + plan.TrapOut); hard.Add(trapped.Slot); }
                var mates = party.Where(p => p.Slot != trapped.Slot && (p.Slot is "T1" or "T2" or "H1" or "H2") == west && !p.IsLocal).ToList();
                // Where the throw lands each mate: kept off the arrows on the floor (landing on one sends them off).
                var holdAt = bossAt + side * (reach + plan.TrapOut);
                var arrowsDown = objects.Where(o => !spent.Contains(o.Key) && file.Teleporters.ContainsKey(o.Value.Id.ToString())).Select(o => Flat(o.Value.At)).ToList();
                var throwBy = file.Knockbacks.TryGetValue(plan.Trap.ToString(), out var trapKb) ? trapKb.Distance : 12f;
                for (var m = 0; m < mates.Count; m++)
                {
                    var baseSpot = bossAt + side * (reach + plan.TrapIn);
                    var chosen = baseSpot + new Vector3(0f, 0f, (m - (mates.Count - 1) / 2f) * 0.9f);
                    foreach (var nudge in new[] { 0f, 1f, -1f, 2f, -2f, 3f, -3f })
                    {
                        var at = baseSpot + new Vector3(0f, 0f, (m - (mates.Count - 1) / 2f) * 0.9f + nudge);
                        var away = Flat(at) - Flat(holdAt);
                        var lands = Flat(at) + (away.LengthSquared() > 0.01f ? Vector2.Normalize(away) : Vector2.UnitX) * throwBy;
                        if (arrowsDown.All(a => Vector2.Distance(a, lands) > 2.2f)) { chosen = at; break; }
                    }
                    drops[mates[m].Slot] = chosen;
                    hard.Add(mates[m].Slot);
                }
            }
            // Towers: once they have dropped, each soaker into its own and the beamed out of theirs.
            if (file.Soaks.TryGetValue(e.id.ToString(), out var soak) && soak.InOrder)
            {
                var soakedBy = Soakers(e, soak, party);
                if (Enemy(e.a) is not { } tower || e.a == null || !leftOn.ContainsKey(e.a) || !follows.TryGetValue(e.a, out var dropper)) continue;
                var at = tower.Position + Middle;
                foreach (var slot in soakedBy) { drops[slot] = at; hard.Add(slot); }
                if (!soakedBy.Contains(dropper))
                {
                    var outward = at + new Vector3(0f, 0f, -6f);
                    if (Vector2.Distance(Flat(outward), Flat(Middle)) > plan.Wall) outward = at + new Vector3(0f, 0f, 6f);
                    drops[dropper] = outward;
                    hard.Add(dropper);
                }
            }
        }
    }

    private readonly Dictionary<Event, string?> rangedOf = new();

    // Who a nearest/farthest attack goes to: decided once, when it is first looked at, by where everyone stands then.
    // Tank-baited busters (nearest and farthest, see ActionInfo.TankBait) about to land: the main tank inside
    // the boss's hitbox in front (nearest whatever else the floor leaves safe), the other far out the same way, everyone else behind the boss. After every other part, so nothing
    // coming later pulls anyone in nearer than the near tank.
    private Event? baitFor;
    private readonly Dictionary<string, Vector3> baitSpot = new();

    private void TankBaits(StratInfo plan, List<Actor> party, Dictionary<string, Vector3> drops)
    {
        if (now == null || file == null) return;
        var boss = ctx.Boss();
        var bossAt = boss is { IsActive: true } ? boss.Position + Middle : Middle;
        var reach = boss is { IsActive: true } ? MathF.Max(1f, boss.HitboxRadius) : 3f;
        for (var i = next; i < now.Events.Count; i++)
        {
            var e = now.Events[i];
            var due = baseAt + e.t - Now;
            if (due > 5f) break;
            if (e.k != "act" || due < -0.2f || !file.Actions.TryGetValue(e.id.ToString(), out var info)) continue;
            if (info.TankBait)
            {
                var front = (holdFacing ?? plan.TankFacing) is { } way ? Rot(way) : boss is { IsActive: true } ? boss.Rotation : MathF.PI;
                // A player tanking takes it where they stand: the line out from the boss runs their way,
                // so the bots line up behind the boss from them, not from where the boss happens to face.
                if (party.FirstOrDefault(p => p.Slot is "T1" or "T2" && p.Alive && p.IsLocal) is { } playerTank
                    && Flat(playerTank.Position - bossAt) is var off && off.Length() > 0.5f)
                    front = MathF.Atan2(off.X, off.Y);
                var tanks = party.Where(p => p.Slot is "T1" or "T2" && p.Alive && !p.IsLocal).ToList();
                var mainTank = ctx.Aggro() ?? "T1";
                // Clear of the near tank's circle whatever the boss's hitbox: the circle reaches its radius
                // out from a tank 1.5 in front, and the party stands at least that and 3 more behind.
                var behind = MathF.Max(reach + 4f, info.Radius + 3f);
                // The far one has to be the farthest by a clear margin, or the farthest is someone behind:
                // a player tank standing short of that pulls the party in nearer than them.
                var far = MathF.Max(18.5f, behind + 6f);
                if (party.FirstOrDefault(p => p.Slot is "T1" or "T2" && p.Slot != mainTank && p.Alive && p.IsLocal) is { } farPlayer)
                    behind = MathF.Max(reach + 1f, MathF.Min(behind, Vector2.Distance(Flat(farPlayer.Position), Flat(bossAt)) - 4f));
                // What still falls on the floor before it (Trine's triangles): each stands clear of those, as near the
                // spot they would have had as they can, and stays where that put them.
                var falls = new List<(Vector2 At, float Radius)>();
                for (var j = next; j < now.Events.Count; j++)
                {
                    var x = now.Events[j];
                    var xDue = baseAt + x.t - Now;
                    if (xDue > due + 0.2f || xDue > 4f) break;
                    if (x.k == "act" && xDue > -0.1f && x.on == null && x.id != e.id && file.Actions.TryGetValue(x.id.ToString(), out var fall) && fall.Kind == "circle" && !fall.TankBait
                        && fall.Percent > 0f && fall.Radius is > 0f and < 30f) falls.Add((new Vector2(x.x, x.z), fall.Radius + 0.8f));
                }
                if (baitFor != e) { baitFor = e; baitSpot.Clear(); }
                Vector3 OffFalls(string slot, Vector3 want, float least, float most)
                {
                    if (baitSpot.TryGetValue(slot, out var kept)) want = kept;
                    bool Free(Vector3 p) => falls.All(f => Vector2.Distance(f.At, Flat(p)) > f.Radius);
                    if (Free(want)) return want;
                    var best = want;
                    var nearest = float.MaxValue;
                    for (var r = least; r <= most + 0.01f; r += 0.5f)
                        for (var a = 0; a < 360; a += 8)
                        {
                            var p = bossAt + Shapes.Direction(a * Shapes.Deg) * r;
                            if (Vector2.Distance(Flat(p), Flat(want)) is var way && way < nearest && Free(p) && Vector2.Distance(Flat(p), Flat(Middle)) < 19f) (best, nearest) = (p, way);
                        }
                    return baitSpot[slot] = best;
                }
                foreach (var t in tanks)
                {
                    var own = bossAt + Shapes.Direction(front) * (t.Slot == mainTank ? 1.5f : far);
                    drops[t.Slot] = t.Slot == mainTank ? OffFalls(t.Slot, own, 0.5f, 4f) : OffFalls(t.Slot, own, far, far);
                    hard.Add(t.Slot);
                }
                // The rest behind the boss, spread across, nearer than the far tank and farther than the near one.
                var rest = party.Where(p => p.Slot is not ("T1" or "T2") && p.Alive && !p.IsLocal).OrderBy(p => Array.IndexOf(Seats, p.Slot)).ToList();
                for (var k = 0; k < rest.Count; k++)
                {
                    var across = (k - (rest.Count - 1) / 2f) * 14f * Shapes.Deg;
                    // (nearer than the far tank, farther than the near one and out of both their circles)
                    var farAt = Flat(drops.TryGetValue(tanks.FirstOrDefault(t => t.Slot != mainTank)?.Slot ?? "", out var farSpot) ? farSpot : bossAt + Shapes.Direction(front) * far);
                    if (falls.Count > 0) falls.Add((farAt, info.Radius + 1.5f));
                    drops[rest[k].Slot] = OffFalls(rest[k].Slot, bossAt + Shapes.Direction(front + MathF.PI + across) * behind, behind, far - 3f);
                    if (falls.Count > 0) falls.RemoveAt(falls.Count - 1);
                    hard.Add(rest[k].Slot);
                }
                return;
            }
        }
    }

    // Changes every pull, so the shuffles above differ from pull to pull.
    private int pullSeed = Environment.TickCount;

    private Actor? RangedTarget(Event e, SimEnemy caster)
    {
        // Picked as it goes off: whoever is furthest from the one doing it (Liquid Hell, Nael's Hypernova).
        if (e.pick == "farthest")
            return H.Party().Where(p => p.Alive).OrderByDescending(p => Vector2.Distance(Flat(p.Position), Flat(caster.Position + Middle))).FirstOrDefault();
        // Goes for one it marked and stops at the first in the way: whoever is nearest on the path there.
        if (e.pick == "path" && Seat(e.who) is { } marked)
        {
            var root = Flat(caster.Position + Middle); var gap = Flat(marked.Position) - root;
            var way = gap.Length() < 0.1f ? Vector2.UnitY : Vector2.Normalize(gap);
            return H.Party().Where(p => p.Alive && Flat(p.Position) - root is var off && Vector2.Dot(off, way) is var along && along > 0f && along < gap.Length() + 0.1f && MathF.Abs(off.X * way.Y - off.Y * way.X) < 2.5f)
                .OrderBy(p => Vector2.Dot(Flat(p.Position) - root, way)).FirstOrDefault() ?? marked;
        }
        if (file == null || now == null || !file.Ranged.TryGetValue(e.id.ToString(), out var rule) || rule.Order.Length == 0) return null;
        if (!rangedOf.ContainsKey(e))
        {
            var from = rule.From == "caster" ? caster.Position + Middle : (ctx.Boss() is { IsActive: true } b ? b.Position + Middle : Middle);
            var burst = now.Events.Where(x => x.k == "act" && (x.id == e.id || rule.With.Contains(x.id)) && MathF.Abs(x.t - e.t) < 0.4f
                && (rule.From != "caster" || x.a == e.a || Enemy(x.a) is { } other && Vector3.Distance(other.Position, caster.Position) < 1f)).OrderBy(x => x.t).ToList();
            var byDistance = H.Party().Where(p => p.Alive).OrderBy(p => Vector2.Distance(Flat(p.Position), Flat(from))).Select(p => p.Slot).ToList();
            var used = new HashSet<string>();
            var picks = new List<string?>();
            for (var i = 0; i < burst.Count; i++)
            {
                var want = burst[i].pick ?? rule.Order[Math.Min(i, rule.Order.Length - 1)];
                var not = burst[i].pick != null ? burst[i].who : null;
                var side = want is "west" ? -1f : want is "east" ? 1f : 0f;
                var pick = (want == "far" ? Enumerable.Reverse(byDistance) : byDistance).FirstOrDefault(sl => !used.Contains(sl) && sl != not
                    && (side == 0f || H.Party().Any(p => p.Slot == sl && (p.Position.X - from.X) * side > 0f)));
                if (pick != null) used.Add(pick);
                picks.Add(pick);
            }
            // The same shuffle every time it is worked out (planning ahead, then as each lands): seeded by the burst.
            if (rule.Shuffle)
            {
                var roll = new Random(HashCode.Combine(pullSeed, (int)(burst[0].t * 100f)));
                picks = picks.OrderBy(_ => roll.Next()).ToList();
            }
            for (var i = 0; i < burst.Count; i++) rangedOf[burst[i]] = picks[i];
        }
        // Planning ahead it is only a guess: who is nearest now. It is fixed when it lands.
        var slot = rangedOf.GetValueOrDefault(e);
        if (baseAt + e.t - Now > 0.05f) rangedOf.Remove(e);
        return slot == null ? null : H.Party().FirstOrDefault(p => p.Slot == slot);
    }

    private int puddleSets;
    private Vector3? baitAt;
    private float lastPuddleSet = -99f;

    // A margin all round, cones too: a cone's edge from its caster widens by 12 degrees, since one
    // turned to face the party at the last moment (a bait) can swing a little from where it was read.
    // A ring round the middle and what is past it, each in eighths: every other eighth, and the ones between them outside.
    private static bool Celled(Area a, Vector3 p)
    {
        bool Hot(Vector2 q)
        {
            var turn = a.Rotation - MathF.Atan2(q.X, q.Y);      // clockwise from where it starts
            var eighth = (int)MathF.Floor((turn + MathF.PI * 4f) / (MathF.PI / 4f));
            return (eighth + (q.Length() > a.Inner ? 1 : 0)) % 2 == 0;
        }
        var off = Flat(p) - Flat(a.At);
        if (Hot(off)) return true;
        if (a.HalfWidth <= 0f) return false;
        for (var i = 0; i < 8; i++) if (Hot(off + Flat(Shapes.Direction(i * MathF.PI / 4f)) * a.HalfWidth)) return true;
        return false;
    }

    private static Area Grown(Area a) => a.Kind == "cells" ? a with { HalfWidth = 0.8f } : a.Kind == "checker" ? a with { Radius = 0.7f } : a with { Radius = a.Radius + 0.8f, Inner = MathF.Max(0f, a.Inner - 0.8f), HalfWidth = a.HalfWidth + 0.8f, Length = a.Length + 0.8f,
        HalfAngle = a.Kind == "cone" ? MathF.Min(180f, a.HalfAngle + 12f) : a.HalfAngle };
    private static Vector2 Flat(Vector3 v) => new(v.X, v.Z);

    private Vector3 Choose(Actor bot, List<Actor> party, List<Threat> threats, Vector3 home, float arena, Vector3 bossAt, float reach,
        List<(Vector3 At, float Radius)> avoid, List<Knock> knocks, int side, bool assigned)
    {
        var from = bot.Position;
        if (threats.Count == 0 && knocks.Count == 0 && side == 0 && ClearOfZones(home) && avoid.All(f => Vector2.Distance(Flat(f.At), Flat(home)) > f.Radius)) return home;
        var candidates = new List<Vector3> { from, home };
        if (assigned) for (var a = 0; a < 360; a += 45) candidates.Add(home + Shapes.Direction(a * Shapes.Deg) * 1.5f);
        // About to be thrown: stand where the throw lands the bot on its spot (and a few steps around that).
        if (knocks.Count > 0)
        {
            var before = home;
            foreach (var k in Enumerable.Reverse(knocks))
            {
                var away = Flat(before) - Flat(k.From);
                var dir = away.LengthSquared() < 0.01f ? new Vector2(0f, 1f) : Vector2.Normalize(away);
                before = new Vector3(before.X - dir.X * k.Distance, before.Y, before.Z - dir.Y * k.Distance);
            }
            candidates.Add(before);
            for (var a = 0; a < 360; a += 45) candidates.Add(before + Shapes.Direction(a * Shapes.Deg) * 1.5f);
        }
        for (var r = 2f; r <= arena; r += 2f)
            for (var a = 0; a < 360; a += 15)
                candidates.Add(Middle + Shapes.Direction(a * Shapes.Deg) * r);
        candidates.Add(Middle);
        // The tiles near it.
        if (threats.Any(t => t.Area.Kind == "checker"))
            for (var x = -3; x <= 3; x++)
                for (var z = -3; z <= 3; z++)
                    candidates.Add(new Vector3(MathF.Floor((from.X - Middle.X) / 5f) * 5f + 2.5f + x * 5f + Middle.X, from.Y, MathF.Floor((from.Z - Middle.Z) / 5f) * 5f + 2.5f + z * 5f + Middle.Z));
        // The corners of a square room.
        if (file?.Square == true)
            foreach (var r in new[] { arena, arena - 3f, arena - 6f })
                for (var x = -1; x <= 1; x += 2)
                    for (var z = -1; z <= 1; z += 2)
                    {
                        candidates.Add(Middle + new Vector3(x * r, 0f, z * r));
                        candidates.Add(Middle + new Vector3(x * r, 0f, z * r * 0.6f));
                        candidates.Add(Middle + new Vector3(x * r * 0.6f, 0f, z * r));
                    }
        foreach (var t in threats)
            if (t.Main != null && t.Wanted.Contains(bot.Slot) && t.Main.Slot != bot.Slot) candidates.Add(t.Main.Position);
            else if (t.Wanted.Contains(bot.Slot) && t.Area.Kind == "circle") candidates.Add(t.Area.At);

        // A bot with a part to play (a tower, a spot in the line) is not pulled about by uptime or sides.
        var hasPart = assigned || threats.Any(t => t.Wanted.Contains(bot.Slot) && t.Main?.Slot != bot.Slot && t.Area.Kind == "circle" && t.Area.Radius < 40f);
        if (hasPart) side = 0;
        var best = home;
        var bestScore = float.MaxValue;
        foreach (var p in candidates)
        {
            var score = 0f;
            if (!InRoom(p, arena)) score += 500f;
            if (zones.Count > 0 && (!ClearOfZones(p) || Crosses(from, p))) score += 400f;
            var walk = Vector2.Distance(Flat(from), Flat(p));
            // Where the bot will be once each knockback has thrown it: what lands after is judged there.
            var landed = p;
            var throws = new List<(float Due, Vector3 At)>();
            foreach (var k in knocks)
            {
                var away = Flat(landed) - Flat(k.From);
                var dir = away.LengthSquared() < 0.01f ? new Vector2(0f, 1f) : Vector2.Normalize(away);
                landed = new Vector3(landed.X + dir.X * k.Distance, landed.Y, landed.Z + dir.Y * k.Distance);
                throws.Add((k.Due, landed));
                if (!InRoom(landed, arena + 1f) || zones.Count > 0 && !ClearOfZones(landed, 0.2f)) score += 200f;
            }
            foreach (var t in threats)
            {
                var weight = 1f / (0.6f + t.Due);
                if (t.Wanted.Contains(bot.Slot)) weight = MathF.Max(weight, 0.6f);
                var at = p;
                foreach (var (due, thrown) in throws) if (t.Due > due) at = thrown;
                if (!Fine(t, bot, party, at)) score += 100f * weight;
                else if (walk / BotRun > t.Due + 0.2f) score += 40f * weight;
            }
            if (side != 0 && MathF.Sign(p.X - Middle.X) != side) score += 30f;
            score += (assigned ? 5f : 0.12f) * Vector2.Distance(Flat(landed), Flat(home)) + 0.2f * walk;
            // Out of reach of the boss it stands idle: melee want to stay at its edge, the rest within 20y.
            var melee = bot.Slot is "T1" or "T2" or "D1" or "D2";
            // Uptime is not weighed for now: mechanics first.
            _ = melee;
            foreach (var (at, radius) in avoid) if (Vector2.Distance(Flat(at), Flat(p)) < radius) score += 60f;
            if (score < bestScore - 0.01f) { bestScore = score; best = p; }
        }
        return best;
    }

    // ---- what is about to land, for the bots' mitigation (BotRotation.LookAhead)
    private float ShapeBase(MarkerInfo shapes) => shapes.Fire.Values.Select(id => file!.Actions.TryGetValue(id.ToString(), out var a) ? a.Base : 0f).DefaultIfEmpty(0f).Max();

    private IEnumerable<(float Lands, MechanicDef Hit)> Upcoming(float within)
    {
        if (file == null || now == null) yield break;
        for (var i = next; i < now.Events.Count && baseAt + now.Events[i].t <= Now + within; i++)
        {
            var e = now.Events[i];
            if (e.k != "act" || !file.Actions.TryGetValue(e.id.ToString(), out var info) || info.Auto) continue;
            var lands = baseAt + e.t - Now;
            bool? magic = Natives.Data.Action(e.id) is { AttackType: > 0 } sheet ? sheet.AttackType == 5 : null;
            // The shapes go off as their towers are soaked, on everyone; a pair shares a puddle dropped on one of them.
            if (file.Markers is { Tower: not 0 } shapes && e.id == shapes.Tower && ShapeBase(shapes) is > 0f and var shape)
            {
                yield return (lands + 0.65f, new MechanicDef { Name = info.Name, AoeSize = 60f, BaseDamage = shape, Magic = true });
                continue;
            }
            if (file.Strat is { } pairs && e.id == pairs.Puddle && pairs.Colors.Count > 0)
            {
                yield return (lands, new MechanicDef { Name = info.Name, AoeSize = 60f, BaseDamage = info.Meant / 2f, Magic = magic, OnSome = true });
                continue;
            }
            // One that finds its targets when it goes off, or takes a few of the party, hard enough to need help.
            if (e.hits is null or { Length: 0 } ? info.Meant is >= 250_000f and < 900_000f && !info.Split
                : info.Meant is >= 230_000f and < 900_000f && !info.Split && e.hits.Length < 6 && !e.hits.All(h => h is "MT" or "OT"))
            {
                yield return (lands, new MechanicDef { Name = info.Name, AoeSize = 60f, BaseDamage = info.Meant, Magic = magic, OnSome = true });
                continue;
            }
            if (e.hits == null) continue;
            // One on a single person who is no tank.
            if (e.hits.Length == 1 && !info.Split && e.hits[0] is not ("MT" or "OT" or "T1" or "T2") && (info.Meant > 0f ? info.Meant : info.Percent is >= 30f and < 200f ? JobStats.Base(info.Percent, false) : 0) is >= 90_000 and var alone)
            {
                yield return (lands, new MechanicDef { Name = info.Name, PlayerNames = [Part(e.hits[0])], AoeSize = 1f, BaseDamage = (float)alone, Magic = magic });
                continue;
            }
            // A few of them together: each has to have the health for their part of it.
            if (e.hits.Length is >= 2 and < 6 && !e.hits.All(h => h is "MT" or "OT" or "T1" or "T2") && info.Meant / (info.Split ? e.hits.Length : 1) is >= 60_000f and < 600_000f and var part)
            {
                foreach (var one in e.hits.Where(h => h is not ("MT" or "OT" or "T1" or "T2")))
                    yield return (lands, new MechanicDef { Name = info.Name, PlayerNames = [Part(one)], AoeSize = 1f, BaseDamage = part, Magic = magic });
                continue;
            }
            if (e.hits.Length >= 6 && info.Percent >= 20f)
                yield return (baseAt + e.t - Now, new MechanicDef { Name = info.Name, AoeSize = 60f, DamagePercent = MathF.Min(info.Percent, 200f), BaseDamage = info.Meant / (info.Split ? Math.Max(1, e.hits.Length) : 1), Magic = magic });
            // A written fight names its tanks by who the boss is on (MT, OT), a recorded one by seat. A
            // buster both tanks share warns both.
            else if (e.hits.Length is 1 or 2 && e.hits.All(h => h is "MT" or "OT" or "T1" or "T2") && (info.TankPercent >= 40f || info.Base >= 600_000f) && e.on != null)
                foreach (var struck in e.hits)
                {
                    var tank = e.hits.Length == 1 ? Aimed(e)?.Slot ?? e.on : struck;
                    yield return (baseAt + e.t - Now, new MechanicDef { Name = info.Name, PlayerNames = [tank is "MT" or "OT" || e.hits.Length == 1 ? tank : Part(tank)], AoeSize = 1f, DamagePercent = info.TankPercent, TankDamagePercent = info.TankPercent, BaseDamage = info.Base / (info.Split ? e.hits.Length : 1), Magic = magic });
                }
        }
    }
}
