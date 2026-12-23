using System;
using System.Collections.Generic;
using System.Linq;
using AnoMech.Core.Native.Interfaces;
using Newtonsoft.Json;

namespace Gauntlet.Harness;

// Everything the sim showed the client, written in the replay file's own event format (Replays/*.json:
// cast, act, status, icon, tether, map, octl, ctl, tg, obj), cut into the fight's stretches, so
// tools/verify/fightcheck.py compares it with the recorded pulls exactly as it does a written fight.
// Extra kinds the recordings don't have: death (a party member died, and of what) and late (a bot
// that reached its spot too early, see Program.WatchBots).
public static class Trace
{
    public sealed class Variant
    {
        public string Source = "";
        public float Length;
        public Dictionary<string, object> Actors = new();
        public List<Dictionary<string, object?>> Events = [];
    }

    public sealed class Segment { public string Name = ""; public List<Variant> Variants = []; }

    public static readonly List<Segment> Segments = [];
    public static Func<(float At, int Segment, string Name, string Source)> Clock = () => (0f, -1, "", "");
    public static Func<uint, string?> SeatOf = _ => null;
    public static int Pull;
    public static readonly List<string> Deaths = [];

    private static Variant? Current(out float t, out string prefix)
    {
        var (at, seg, name, source) = Clock();
        t = at;
        prefix = $"{Math.Max(seg, 0)}.{Pull}";
        if (seg < 0) return null;
        while (Segments.Count <= seg) Segments.Add(new Segment());
        var s = Segments[seg];
        s.Name = name;
        var v = s.Variants.FirstOrDefault(x => x.Source == $"harness/{Pull}");
        if (v == null) s.Variants.Add(v = new Variant { Source = $"harness/{Pull}" });
        v.Length = Math.Max(v.Length, at);
        if (source.Length > 0) v.Actors["_rolled"] = new { Base = 0, Name = source, Hidden = true };
        return v;
    }

    private static void Add(string k, Dictionary<string, object?> f)
    {
        if (Current(out var t, out _) is not { } v) return;
        f["t"] = MathF.Round(t, 2);
        f["k"] = k;
        v.Events.Add(f);
    }

    private static string Name(FakeChara c)
    {
        if (Current(out _, out var prefix) is not { } v) return "?";
        var key = $"{prefix}:{c.EntityId:X}";
        if (!v.Actors.ContainsKey(key)) v.Actors[key] = new { Base = c.BaseId, Name = c.Name, Hidden = c.Helper };
        return key;
    }

    private static string? Who(ulong entity) => entity != 0 && FakeChara.ByEntity.TryGetValue((uint)entity, out var c) && c.IsParty ? SeatOf(c.EntityId) : null;

    public static void Spawned(FakeChara c) { c.SpawnedAt = Clock().At; Add("spawn", new() { ["a"] = Name(c), ["hid"] = c.Helper }); }

    public static void Gone(FakeChara c) { if (!c.IsParty) Add("gone", new() { ["a"] = Name(c) }); }

    public static void Cast(FakeChara c, ActorCastData cast)
        => Add("cast", new() { ["a"] = Name(c), ["id"] = cast.ActionId, ["s"] = MathF.Round(cast.CastTime, 2), ["on"] = cast.Target is { } g ? Who(g.ObjectId) : null,
            ["cx"] = MathF.Round(c.Position.X, 1), ["cz"] = MathF.Round(c.Position.Z, 1), ["f"] = MathF.Round(cast.Rotation, 3), ["ps"] = Positions() });

    // Who it is on as a recording has it: the first one hit, when it is drawn on its own caster.
    private static string? OnSeat(ActionEffectData e, List<string> hits)
    {
        var drawn = e.AnimationTarget is { } g ? Who(g.ObjectId) : null;
        return SelfOnly(e.ActionId) && hits.Count > 0 ? hits[0] : drawn;
    }

    // An action the game only lets its user aim at itself.
    private static bool SelfOnly(uint id) => AnoMech.Core.Native.Interfaces.Natives.Data.Action(id) is { CanTargetSelf: true, CanTargetHostile: false, TargetArea: false };

    public static void Act(FakeChara c, ActionEffectData e)
    {
        var hits = new List<string>();
        var gives = new List<object[]>();
        foreach (var target in e.Targets ?? [])
        {
            if (Who(target.Id.ObjectId) is not { } seat) continue;
            var hurt = false;
            foreach (var x in target.Effects ?? [])
            {
                // Hit: any effect on them (damage, or a status a no-damage hit like a tower hands out), as a
                // recording lists it.
                if (x.Type != 0) hurt = true;
            }
            if (hurt) hits.Add(seat);
        }
        Add("act", new() { ["a"] = Name(c), ["id"] = e.ActionId, ["unseen"] = c.Unseen, ["base"] = c.BaseId, ["on"] = OnSeat(e, hits), ["hits"] = hits,
            ["drawn"] = e.AnimationTarget is { } g ? Who(g.ObjectId) : null, ["selfonly"] = SelfOnly(e.ActionId),
            ["x"] = MathF.Round(e.Position.X, 2), ["z"] = MathF.Round(e.Position.Z, 2), ["f"] = MathF.Round(e.Rotation, 3),
            ["cx"] = MathF.Round(c.Position.X, 1), ["cz"] = MathF.Round(c.Position.Z, 1), ["cf"] = MathF.Round(c.Rotation, 3), ["ps"] = Positions() });
        // How the actor is turned over the next second and a half: an attack's effect turns with its caster.
        if (Watch.Contains(e.ActionId)) Turning[c] = (Clock().At, e.ActionId);
    }

    public static readonly HashSet<uint> Watch = [];
    public static readonly Dictionary<FakeChara, (float At, uint Id)> Turning = new();

    public static void Turned(FakeChara c, float rotation)
    {
        if (!Turning.TryGetValue(c, out var w)) return;
        if (Clock().At - w.At > 1.5f) { Turning.Remove(c); return; }
        Add("turn", new() { ["a"] = Name(c), ["id"] = w.Id, ["f"] = MathF.Round(rotation, 3) });
    }

    // A party member starting a cast (the press; its "use" comes when the cast ends).
    public static void Press(FakeChara c, uint id)
    {
        if (SeatOf(c.EntityId) is { } seat) Add("press", new() { ["who"] = seat, ["id"] = id });
    }

    // A party member's own action going off: what it was and the damage it dealt (for the rotation check).
    public static void Use(FakeChara c, ActionEffectData e)
    {
        if (SeatOf(c.EntityId) is not { } seat) return;
        Jobs[seat] = c.ClassJob;
        long dealt = 0;
        foreach (var target in e.Targets ?? [])
            foreach (var x in target.Effects ?? [])
                if (x.Type == 0x03) dealt += x.Value | ((long)x.Param3 << 16);
        Add("use", new() { ["who"] = seat, ["id"] = e.ActionId, ["dmg"] = dealt });
    }

    // Each seat's share of health, in hundredths.
    public static Dictionary<string, int> Health()
    {
        var now = new Dictionary<string, int>();
        foreach (var c in ((FakeBattleCharas)AnoMech.Core.Native.Interfaces.Natives.BattleCharas).All)
            if (c.IsParty && c.Exists && c.MaxHealth > 0 && SeatOf(c.EntityId) is { } seat) now[seat] = (int)MathF.Round(100f * c.Health / c.MaxHealth);
        return now;
    }

    public static void StatusOff(FakeChara c, uint id) { if (c.IsParty && SeatOf(c.EntityId) is { } seat) Add("lost", new() { ["who"] = seat, ["id"] = id }); }

    public static void Status(FakeChara c, StatusSlot s)
    {
        if (!c.IsParty) return;
        // A party member's own buffs (and their bots' raid buffs) are not the fight's.
        if (FakeChara.ByEntity.TryGetValue(s.SourceEntityId, out var from) && from.IsParty) return;
        if (SeatOf(c.EntityId) is not { } seat) return;
        Add("status", new() { ["who"] = seat, ["id"] = s.StatusId, ["d"] = MathF.Round(s.RemainingTime, 1), ["par"] = s.Param });
    }

    public static void Icon(FakeChara c, uint id)
    {
        if (c.IsParty) { if (SeatOf(c.EntityId) is { } seat) Add("icon", new() { ["who"] = seat, ["id"] = id }); }
        else Add("icon", new() { ["who"] = Name(c), ["id"] = id });
    }

    private static readonly Dictionary<uint, Dictionary<string, object?>> openTethers = new();

    public static void TetherOff(FakeChara c)
    {
        if (!openTethers.Remove(c.EntityId, out var e)) return;
        Current(out var t, out _);
        e["d"] = MathF.Round(MathF.Max(0f, t - Convert.ToSingle(e["t"])), 2);
    }

    public static void Tether(FakeChara c, uint id, uint target)
    {
        var holder = c;
        var to = FakeChara.ByEntity.TryGetValue(target, out var t) ? t : null;
        // The recordings name the enemy end as the actor and the player as b.
        if (c.IsParty && to is { IsParty: false }) (c, to) = (to, c);
        var e = new Dictionary<string, object?> { ["a"] = Name(c), ["b"] = to is { IsParty: true } ? SeatOf(to.EntityId) : to != null ? Name(to) : null, ["id"] = id };
        Add("tether", e);
        openTethers[holder.EntityId] = e;
    }

    // Engine housekeeping every actor gets (weapon drawn, combat state, effect on/off, model and
    // sub-mesh state, pop-in, zone-in): not the fight's own, and not in the recordings either.
    private static readonly HashSet<uint> Housekeeping = [0x00, 0x02, 0x04, 0x14, 0x15, 0x24, 0x30, 0x31, 0xC8, 0x62];
    // Model and animation states are the fight's own when sent later on, the engine's when sent as the actor appears.
    private static readonly HashSet<uint> AtSpawn = [0x3F, 0x3E];

    // An actor popping into view.
    public static void Shown(FakeChara c) => Add("shown", new() { ["a"] = Name(c), ["base"] = c.BaseId });

    public static void Targetable(FakeChara c, bool on) { if (!c.IsParty) Add("tg", new() { ["a"] = Name(c), ["v"] = on }); }

    public static void Control(FakeChara c, uint category, uint a1, uint a2, uint a3, uint a4)
    {
        if (AtSpawn.Contains(category) && Clock().At - c.SpawnedAt < 0.5f) return;
        if (!Housekeeping.Contains(category)) Add("ctl", new() { ["a"] = Name(c), ["c"] = category, ["p"] = new[] { a1, a2, a3, a4 } });
    }

    public static void Died(FakeChara c)
    {
        if (!c.IsParty || SeatOf(c.EntityId) is not { } seat) return;
        Add("death", new() { ["who"] = seat });
        var (at, _, name, _) = Clock();
        Deaths.Add($"{name} {at:0.0}s {seat}");
    }

    // Where every seat stands (world x, z): for reading a death or a wrong hit afterwards. The check
    // never compares positions with the recordings.
    public static Func<Dictionary<string, float[]>> Positions = () => new();

    public static void Map(byte index, uint flags) => Add("map", new() { ["i"] = index, ["val"] = flags });

    public static void Object(FakeEventObject o) => Add("obj", new() { ["id"] = o.ObjectId, ["a"] = $"obj:{o.EntityId:X}", ["x"] = MathF.Round(o.Position.X, 1), ["z"] = MathF.Round(o.Position.Z, 1) });

    public static void ObjectGone(FakeEventObject o) => Add("unobj", new() { ["id"] = o.ObjectId, ["a"] = $"obj:{o.EntityId:X}" });

    public static void ObjectControl(FakeEventObject o, uint category, uint a1, uint a2, uint a3, uint a4)
        => Add("octl", new() { ["a"] = $"obj:{o.EntityId:X}", ["c"] = category, ["p"] = new[] { a1, a2, a3, a4 } });

    public static void Packet(uint source, string what) => Add("pkt", new() { ["what"] = what });

    public static void Say(uint textId) => Add("say", new() { ["id"] = textId });

    public static void Note(string k, Dictionary<string, object?> f) => Add(k, f);

    // Everyone in sight, often enough to play back (tools/savage/film.py).
    public static void Film(IEnumerable<FakeChara> all)
    {
        if (Current(out _, out _) == null) return;
        var party = new Dictionary<string, float[]>();
        var others = new Dictionary<string, float[]>();
        foreach (var c in all)
        {
            if (!c.Exists || c.Helper && c.BaseId != 8160) continue;      // Twintania's orbs are helpers with an effect on
            var at = new[] { MathF.Round(c.Position.X, 2), MathF.Round(c.Position.Z, 2), MathF.Round(c.Rotation, 2), c.Unseen ? 1f : 0f };
            if (!c.IsParty) others[Name(c)] = at;
            else if (SeatOf(c.EntityId) is { } seat) party[seat] = [at[0], at[1], at[2], c.MaxHealth == 0 ? 1f : MathF.Round((float)c.Health / c.MaxHealth, 2)];
        }
        Add("film", new() { ["p"] = party, ["e"] = others });
    }

    public static List<float[]> Waymarks = [];

    public static Dictionary<string, int> Jobs = new();
    // What the plugin makes of each logged button for the jobs that played: its potency for a bot,
    // whether the bot leaves it out, and whether its tooltip names a potency at all.
    public static Dictionary<string, Dictionary<string, object>> Kit()
    {
        var kit = new Dictionary<string, Dictionary<string, object>>();
        var seqs = Gauntlet.Sim.BotRotation.Sequences();
        foreach (var job in Jobs.Values.Distinct())
        {
            if (!seqs.TryGetValue((byte)job, out var seq)) continue;
            var rows = new Dictionary<string, object>();
            foreach (var id in seq.Select(e => e.Id).Distinct())
            {
                var tip = Natives.Data.ActionTooltip(id);
                rows[id.ToString()] = new
                {
                    Potency = Gauntlet.Sim.BotRotation.Worth(id, (byte)job),
                    // All of it over time (Salted Earth): it never shows as a hit of its own.
                    Ticks = Gauntlet.GauntletCore.Training.DotOf(id).Potency > 0,
                    LeftOut = Gauntlet.Sim.BotRotation.LeftOut(id, (byte)job),
                    TipPotency = System.Text.RegularExpressions.Regex.IsMatch(tip, @"Delivers an? [a-z ]*attack|(Deals|dealing) [a-z ]*damage", System.Text.RegularExpressions.RegexOptions.IgnoreCase),
                };
            }
            kit[job.ToString()] = rows;
        }
        return kit;
    }

    public static string Json(string key) => JsonConvert.SerializeObject(new { Key = key, Waymarks, Jobs, Kit = Kit(), Segments }, Formatting.None);
}
