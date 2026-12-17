using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Numerics;
using System.Text.RegularExpressions;
using AnoMech;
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
// Bots walk between the places each seat's real player was standing whenever they were hit.
public sealed class ReplayScript : IFightScript
{
    public sealed class ActorInfo { public uint Base; public string Name = ""; public bool Hidden; public float HpMillions; public float Radius; }

    public sealed class ActionInfo
    {
        public string Name = "";
        public float Percent, TankPercent, Angle, Far, Near;
        public int Most;
        public bool Auto;
        // Hand corrections, where the sheet's shape is not the real one.
        public string Kind = "";            // none, single, circle, donut, cone, rect, cross
        public string Centre = "";          // caster, target, aimed
        public float Radius, Inner, HalfAngle, HalfWidth, Length;
        public bool Split, AimFirst;
    }

    public sealed class Event
    {
        public float t;
        public string k = "";
        public string? a, b, on, who, seat, n, sheet, text;
        public float x, z, f, s, d;
        public float? ax, az;
        public bool tg, hid, boss, v, list;
        public uint id, val, par, df;
        public int i, c, model;
        public int[]? anim, p;
        public string[]? hits;
        public object[][]? gives;
    }

    // One stretch of one recorded pull. A fight is cut where everything on the field is replaced at
    // once (a phase change), and each stretch has as many versions as there are pulls that got
    // through it cleanly: every run draws one per stretch.
    public sealed class Variant
    {
        public string Source = "";
        public string? Boss;
        public float End;
        public Dictionary<string, ActorInfo> Actors = new();
        public List<Event> Events = [];
    }

    public sealed class Segment { public float Start; public List<Variant> Variants = []; }

    public sealed class File
    {
        public string Key = "";
        public float[] Center = [100f, 100f];
        public float End;
        public List<Segment> Segments = [];
        public Dictionary<string, ActionInfo> Actions = new();
    }

    public const string ResourcePrefix = "GauntletReplays.";
    // A hit nobody in any recorded pull was ever caught by: its damage is unknown, so it is made to hurt.
    private const float UnseenPercent = 150f;
    private const float HitLands = 0.7f;
    private static readonly string[] Seats = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];

    private readonly ScriptContext ctx;
    private readonly File? file;
    private readonly Dictionary<string, SimEnemy> live = new();
    private readonly Dictionary<string, float> movedAt = new();
    private readonly Dictionary<string, List<(float T, Vector3 Spot)>> stands = new();
    private readonly Dictionary<string, int> standNext = new();
    private readonly List<(float At, Action Run)> later = [];
    private readonly HashSet<uint> described = [];
    private readonly Dictionary<string, uint> names = new(StringComparer.OrdinalIgnoreCase);
    private int next, segment = -1;
    private Variant? now;
    private float last = -1f, endsAt;
    private bool ended;
    // Recorded seat -> the seat playing its part this stretch (shuffled within tanks, healers and damage dealers).
    private readonly Dictionary<string, string> part = new();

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
            if (stream == null) { Log($"no recording named '{key}' is built in"); return; }
            using var reader = new StreamReader(stream);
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
        while (segment + 1 < file.Segments.Count && Now >= file.Segments[segment + 1].Start) Begin(segment + 1);
        if (now == null) return;
        while (next < now.Events.Count && now.Events[next].t <= Now)
        {
            var e = now.Events[next++];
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
        Walk();
        if (!ended && segment == file.Segments.Count - 1 && Now >= endsAt)
        {
            ended = true;
            World.Announce($"End of the recording ({(int)endsAt / 60}:{(int)endsAt % 60:00}): this is as far as any recorded pull went.");
            ctx.End?.Invoke(true);
        }
    }

    private void Reset()
    {
        foreach (var enemy in live.Values)
            if (enemy.IsActive && enemy != ctx.Boss()) try { enemy.Despawn(); } catch (Exception) { }
        live.Clear();
        movedAt.Clear();
        later.Clear();
        segment = -1;
        now = null;
        next = 0;
        ended = false;
        BotRotation.ExtraUpcoming = Upcoming;
    }

    private void Begin(int index)
    {
        // Whatever the last stretch left standing goes: a stretch brings in everything it uses.
        foreach (var enemy in live.Values)
            if (enemy.IsActive) try { enemy.Despawn(); } catch (Exception) { }
        live.Clear();
        movedAt.Clear();
        segment = index;
        var versions = file!.Segments[index].Variants;
        now = versions.Count == 0 ? null : versions[H.Random(versions.Count)];
        next = 0;
        endsAt = now?.End ?? 0f;

        part.Clear();
        foreach (var group in new[] { new[] { "T1", "T2" }, new[] { "H1", "H2" }, new[] { "D1", "D2", "D3", "D4" } })
        {
            var order = group.ToList();
            if (GauntletCore.Store.ReplayShuffleSeats)
                for (var i = order.Count - 1; i > 0; i--)
                {
                    var j = H.Random(i + 1);
                    (order[i], order[j]) = (order[j], order[i]);
                }
            for (var i = 0; i < group.Length; i++) part[group[i]] = order[i];
        }
        stands.Clear();
        standNext.Clear();
        if (now == null) return;
        foreach (var e in now.Events.Where(e => e.k == "pos" && e.seat != null))
        {
            var seat = Part(e.seat!);
            if (!stands.TryGetValue(seat, out var list)) stands[seat] = list = [];
            list.Add((e.t, World3(e.x, e.z)));
        }
        Log($"stretch {index} from {file.Segments[index].Start:0}s: pull {now.Source}, parts {string.Join(" ", part.Select(kv => $"{kv.Key}>{kv.Value}"))}");
    }

    private string Part(string recorded) => part.GetValueOrDefault(recorded, recorded);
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

    private SimEnemy? Enemy(string? key) => key != null && live.TryGetValue(key, out var e) && e.IsActive ? e : null;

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

    private void Run(Event e)
    {
        switch (e.k)
        {
            case "spawn": Spawn(e); break;
            case "gone":
                if (Enemy(e.a) is { } leaving) { leaving.Despawn(); live.Remove(e.a!); }
                break;
            case "put":
                Enemy(e.a)?.SetPosition(new Placement(Local(e.x, e.z), Rot(e.f)));
                break;
            case "move":
                if (Enemy(e.a) is { } mover)
                {
                    var to = Local(e.x, e.z);
                    var since = movedAt.TryGetValue(e.a!, out var was) ? e.t - was : 99f;
                    movedAt[e.a!] = e.t;
                    var gap = Vector3.Distance(mover.Position, to);
                    // Samples a fraction of a second apart are a walk; a lone one is a jump.
                    if (since < 0.6f && gap < 12f) mover.MoveTo(to, Math.Clamp(gap / MathF.Max(0.1f, since), 3f, 60f), Rot(e.f));
                    else mover.SetPosition(new Placement(to, Rot(e.f)));
                }
                break;
            case "tg":
                if (Enemy(e.a) is { } shown)
                {
                    shown.SetTargetable(e.v);
                    if (e.v && Info(e.a) is { } info)
                        ctx.AdoptBoss?.Invoke(shown, info.HpMillions > 0f ? info.HpMillions : 60f, false);
                }
                break;
            case "cast": Cast(e); break;
            case "act": Act(e); break;
            case "icon":
                if (Anyone(e.who) is { } marked) marked.AttachLockonVfx(e.id);
                break;
            case "tether":
                if (Anyone(e.a) is { } tetherFrom && Anyone(e.b) is { } tetherTo) World.Tether(tetherFrom, tetherTo, (ushort)e.id, MathF.Max(0.5f, e.d));
                break;
            case "status":
                if (Enemy(e.who) is { } buffed) { if (e.id <= ushort.MaxValue) buffed.AddStatus((ushort)e.id, e.d, e.par == 0 ? null : (ushort)e.par); }
                else if (Seat(e.who) is { Alive: true } given) H.ApplyStatus(given, e.id, e.par, e.d, "recording");
                break;
            case "unstatus":
                if (e.id > ushort.MaxValue) break;
                if (Enemy(e.who) is { } cleared) cleared.RemoveStatus((ushort)e.id);
                else if (Seat(e.who) is { } freed) H.RemoveStatus(freed, e.id);
                break;
            case "map":
                World.Map.AddEffect(e.val, (byte)e.i);
                break;
            case "ctl":
                if (Enemy(e.a) is { } told && e.p is { Length: >= 4 } p) told.ActorControl.Send((uint)e.c, (uint)p[0], (uint)p[1], (uint)p[2], (uint)p[3]);
                break;
            case "state":
                if (Enemy(e.a) is { } changed)
                {
                    changed.ActorControl.SetModelState((byte)e.model);
                    if (e.anim is { Length: >= 2 } anim) { changed.SetAnimationState(0, (byte)anim[0]); changed.SetAnimationState(1, (byte)anim[1]); }
                }
                break;
            case "say": Say(e); break;
        }
    }

    private void Spawn(Event e)
    {
        if (e.a == null || Info(e.a) is not { } info || live.ContainsKey(e.a)) return;
        // The fight's first boss is the one the run already put in.
        if (e.boss && ctx.Boss() is { IsActive: true } first)
        {
            live[e.a] = first;
            return;
        }
        var spawned = World.SpawnEnemy(new EnemySpawnConfig(
            BNpcBaseId: info.Base,
            NameId: NameId(info.Name),
            Level: 100,
            Targetable: e.tg,
            EnemyList: e.tg || e.list ? EnemyListMode.Always : EnemyListMode.Never,
            Visibility: e.hid ? SpawnVisibility.InvisibleHelper : SpawnVisibility.Visible,
            Placement: new Placement(Local(e.x, e.z), Rot(e.f)),
            DisplayFlags: e.df != 0 ? e.df : null,
            ModelState: (byte)e.model));
        if (spawned == null) { Log($"{e.t:0.00} could not spawn {info.Name} (base {info.Base:X})"); return; }
        live[e.a] = spawned;
        if (e.tg) ctx.AdoptBoss?.Invoke(spawned, info.HpMillions > 0f ? info.HpMillions : 60f, false);
    }

    private void Cast(Event e)
    {
        if (Enemy(e.a) is not { } caster || Natives.Data.Action(e.id) == null) return;
        var target = Anyone(e.on);
        caster.Casting.NativeCast(e.id, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0f, e.s, interruptible: false,
            rotation: Rot(e.f), position: caster.Position, targetId: (target ?? caster).GameObjectId);
    }

    // ---- an action going out: its animation from the recorded actor, and its damage on whoever
    // its area catches now.
    private readonly record struct Area(string Kind, Vector3 At, float Rotation, float Radius, float Inner, float Length, float HalfWidth, float HalfAngle);

    private static readonly Regex Fan = new(@"fan_?(\d{2,3})", RegexOptions.Compiled | RegexOptions.IgnoreCase);

    private Area AreaOf(Event e, ActionInfo info, SimEnemy caster, Actor? main)
    {
        var at = World3(e.x, e.z);
        var rotation = Rot(e.f);
        var aimed = e.ax is { } ax && e.az is { } az ? World3(ax, az) : (Vector3?)null;
        byte castType = 1, range = 0, width = 0;
        var omen = "";
        try
        {
            if (Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>().GetRowOrDefault(e.id) is { } row)
            {
                castType = row.CastType; range = row.EffectRange; width = row.XAxisModifier;
                if (row.Omen.RowId != 0) omen = ctx.Runner.OmenPath?.Invoke(row.Omen.RowId) ?? "";
            }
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
        if (info.AimFirst && main != null && Vector3.DistanceSquared(at, main.Position) > 0.25f) area = area with { Rotation = Shapes.Toward(at, main.Position) };
        if (info.Centre == "caster") area = area with { At = at };
        else if (info.Centre == "target") area = area with { At = onTarget };
        else if (info.Centre == "aimed" && aimed is { } spot) area = area with { At = spot };
        if (info.Radius > 0f) area = area with { Radius = info.Radius };
        if (info.Inner > 0f) area = area with { Inner = info.Inner };
        if (info.Length > 0f) area = area with { Length = info.Length };
        if (info.HalfWidth > 0f) area = area with { HalfWidth = info.HalfWidth };
        if (info.HalfAngle > 0f) area = area with { HalfAngle = info.HalfAngle };
        if (described.Add(e.id))
            Log($"action {e.id} \"{info.Name}\": cast type {castType} range {range} width {width} omen '{omen}' -> {area.Kind} r {area.Radius:0.#} inner {area.Inner:0.#} len {area.Length:0.#} half-width {area.HalfWidth:0.#} half-angle {area.HalfAngle:0.#}; "
                + $"seen {info.Percent:0}% / tank {info.TankPercent:0}%, most {info.Most} hit, angle {info.Angle:0} near {info.Near:0.#} far {info.Far:0.#}");
        return area;
    }

    private static bool Inside(Area area, Vector3 point)
    {
        MechanicDef Shape(int shape, float size = 0f, float donut = 0f, float length = 0f, float w = 0f)
            => new() { Shape = shape, AoeSize = size, Donut = donut, Length = length, Width = w };
        return area.Kind switch
        {
            "circle" => Shapes.Contains(Shape(0, area.Radius), area.At, area.Rotation, point),
            "donut" => Shapes.Contains(Shape(0, area.Radius, area.Inner), area.At, area.Rotation, point),
            "cone" => Shapes.Contains(Shape(2, length: area.Length, w: area.HalfAngle), area.At, area.Rotation, point),
            "rect" => Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation, point),
            "rect2" => Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation, point)
                       || Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation + MathF.PI, point),
            "cross" => Enumerable.Range(0, 4).Any(q => Shapes.Contains(Shape(1, length: area.Length, w: area.HalfWidth), area.At, area.Rotation + q * MathF.PI / 2f, point)),
            _ => false,
        };
    }

    private void Act(Event e)
    {
        if (Enemy(e.a) is not { } caster || Natives.Data.Action(e.id) is not { } row) return;
        var info = file!.Actions.TryGetValue(e.id.ToString(), out var known) ? known : new ActionInfo();
        var main = Seat(info.Auto ? "MT" : e.on);
        var area = AreaOf(e, info, caster, main);
        var alive = H.Party().Where(p => p.Alive).ToList();
        List<Actor> caught;
        if (GauntletCore.Store.ReplayHitsAsRecorded) caught = alive.Where(p => e.hits?.Any(h => Part(h) == p.Slot) == true || info.Auto && p.Slot == main?.Slot).ToList();
        else if (area.Kind == "none") caught = [];
        else if (area.Kind == "single") caught = main is { Alive: true } ? [main] : [];
        else caught = alive.Where(p => Inside(area, p.Position)).ToList();

        var isArea = area.Kind is not ("single" or "none");
        var targets = new List<ActionEffectTarget>();
        var results = new List<(SimCharacter Member, uint Amount)>();
        foreach (var actor in caught.Take(8))
        {
            if (actor.Handle is not SimCharacter member) continue;
            var tank = actor.Slot is "T1" or "T2";
            var percent = tank
                ? info.TankPercent > 0f ? info.TankPercent : info.Percent >= 400f ? info.Percent : info.Percent * 0.42f
                : info.Percent > 0f ? info.Percent : info.TankPercent > 0f ? MathF.Min(400f, info.TankPercent / 0.42f) : 0f;
            if (percent <= 0f && info.Most == 0 && isArea) percent = tank ? UnseenPercent * 0.42f : UnseenPercent;
            if (info.Split && caught.Count > 0) percent /= caught.Count;
            if (percent <= 0f) { targets.Add(new ActionEffectTarget(member.GameObjectId)); continue; }
            var amount = PartyHealth.Amount(member, percent, row.AttackType <= 0 ? null : row.AttackType == 5);
            targets.Add(new ActionEffectTarget(member.GameObjectId, [ActionEffectEntry.Damage(amount, (byte)Math.Max((sbyte)0, row.AttackType), row.Aspect)]));
            results.Add((member, amount));
        }
        var shownOn = (main?.Handle as SimCharacter)?.GameObjectId ?? (caught.FirstOrDefault()?.Handle as SimCharacter)?.GameObjectId ?? caster.GameObjectId;
        if (targets.Count == 0) targets.Add(new ActionEffectTarget(shownOn));
        var sequence = caster.Casting.NativeActionEffect(e.id, 0.3f, (ushort)e.id, 0, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0,
            rotation: Rot(e.f), position: e.ax is { } ax && e.az is { } az ? Local(ax, az) : Local(e.x, e.z), animationTargetId: shownOn, targets: targets);

        var cause = info.Name.Length > 0 ? info.Name : $"action {e.id}";
        if (results.Count > 0)
            After(HitLands, () =>
            {
                for (var i = 0; i < results.Count; i++)
                {
                    var (member, amount) = results[i];
                    if (!member.IsAlive()) continue;
                    var left = PartyHealth.Lose(member, amount);
                    if (sequence != 0) member.Proxy?.ReceiveEffectResult(sequence, (byte)targets.FindIndex(t => t.Id == member.GameObjectId), left);
                    if (left == 0) member.Die(e.id, cause);
                }
            });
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
                        foreach (var (status, (seconds, param)) in kinds) H.ApplyStatus(still, status, param, seconds, cause);
            });
        }
    }

    // ---- what the bosses say: the real line through the game's own battle talk when the
    // recording has its row, otherwise the words in chat.
    private void Say(Event e)
    {
        if (e.sheet == "InstanceContentTextData" && e.id != 0 && Enemy(e.a) is { } speaker) { speaker.BattleTalk(e.id, 5000); return; }
        if (string.IsNullOrEmpty(e.text)) return;
        var name = Info(e.a)?.Name ?? e.n ?? "";
        Plugin.ChatGui.Print(new Dalamud.Game.Text.XivChatEntry { Type = Dalamud.Game.Text.XivChatType.NPCDialogueAnnouncements, Name = name, Message = e.text });
    }

    // ---- bots: each stands where its seat's real player was the next time they were hit, leaving
    // the last such place only when it has to in order to get there.
    private void Walk()
    {
        if (ctx.Bots == null) return;
        foreach (var (seat, list) in stands)
        {
            var i = standNext.GetValueOrDefault(seat);
            while (i < list.Count && list[i].T <= Now) i++;
            if (i >= list.Count) { standNext[seat] = i; continue; }
            if (H.Party().FirstOrDefault(p => p.Slot == seat) is not { Alive: true, IsLocal: false } bot) { standNext[seat] = i; continue; }
            var (due, spot) = list[i];
            var gap = Vector3.Distance(bot.Position, spot);
            if (gap < 0.4f || due - Now > gap / 6f + 1.5f) { standNext[seat] = i; continue; }
            var speed = Math.Clamp(gap / MathF.Max(0.3f, due - Now - 0.4f), 6.3f, 14f);
            ctx.Bots.Order(seat, spot, speed);
            standNext[seat] = i;
        }
    }

    // ---- what is about to land, for the bots' mitigation (BotRotation.LookAhead)
    private IEnumerable<(float Lands, MechanicDef Hit)> Upcoming(float within)
    {
        if (file == null || now == null) yield break;
        for (var i = next; i < now.Events.Count && now.Events[i].t <= Now + within; i++)
        {
            var e = now.Events[i];
            if (e.k != "act" || e.hits == null || !file.Actions.TryGetValue(e.id.ToString(), out var info) || info.Auto) continue;
            if (e.hits.Length >= 6 && info.Percent >= 20f)
                yield return (e.t - Now, new MechanicDef { Name = info.Name, AoeSize = 60f, DamagePercent = MathF.Min(info.Percent, 200f) });
            else if (e.hits.Length == 1 && e.hits[0] is "T1" or "T2" && info.TankPercent >= 40f && e.on != null)
                yield return (e.t - Now, new MechanicDef { Name = info.Name, PlayerNames = [e.on is "MT" or "OT" ? e.on : Part(e.on)], AoeSize = 1f, DamagePercent = info.TankPercent, TankDamagePercent = info.TankPercent });
        }
    }
}
