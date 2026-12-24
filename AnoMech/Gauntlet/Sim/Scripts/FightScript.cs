using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using AnoMech.Core.SimObjects;
using Gauntlet.Engine;
using Gauntlet.Model;

namespace Gauntlet.Sim.Scripts;

// What a fight script gets to work with: the same host and runner the mechanic list plays on, the
// bots, and the boss itself.
public sealed class ScriptContext
{
    public required SimWorld World;
    public required SimHost Host;
    public required MechanicRunner Runner;
    public BotDirector? Bots;
    public required Func<SimEnemy?> Boss;
    public required FightDef Fight;
    public required Func<string?> Aggro;
    // The script is moving the boss itself for this long: the scenario leaves it alone.
    public required Action<float> HoldBoss;
    // A script that brings in its own bosses: this one is now the one the party fights, with this
    // much health. final: its death clears the run.
    public Action<SimEnemy, float, bool>? AdoptBoss;
    // A second boss fought alongside the first: its own health, and the status needed to hurt it (0 = none).
    public Action<SimEnemy, float, ushort>? AddBoss;
    public Action<bool>? End;
    // A bot in that seat provokes the boss.
    public Action<string, bool>? Provoke;      // who, and whether the two tanks trade places at once
}

public interface IFightScript
{
    // Which way the boss stands when nothing else turns it (radians); null: to whoever tanks it.
    float? RestFacing => null;
    void Tick(float delta);
}

public static class FightScripts
{
    public static IFightScript? Create(string name, ScriptContext context) => name.ToLowerInvariant() switch
    {
        "p9s" => new P9SScript(context),
        JobTest.ScriptName => new JobTestScript(context),
        HealTest.ScriptName => new HealTestScript(context),
        var replay when replay.StartsWith("replay:", StringComparison.Ordinal) => new ReplayScript(context, name["replay:".Length..]),
        _ => null,
    };
}

// The plumbing every script needs: a queue on the fight's own clock, compass geometry about the
// arena's middle, shapes that hit and are telegraphed like the mechanic list's, and bot orders.
public abstract class FightScriptBase(ScriptContext context) : IFightScript
{
    protected readonly ScriptContext Ctx = context;
    protected SimHost H => Ctx.Host;
    protected MechanicRunner R => Ctx.Runner;
    protected SimWorld World => Ctx.World;
    protected SimEnemy? Boss => Ctx.Boss() is { IsActive: true } b ? b : null;
    protected static readonly string[] Seats = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];
    protected static readonly string[] Supports = ["T1", "T2", "H1", "H2"];
    protected static readonly string[] Dps = ["D1", "D2", "D3", "D4"];

    private readonly List<(float At, int Order, Action Run)> queue = [];
    private int order;
    private float last = -1f;
    protected float Now => R.Elapsed;

    protected abstract void Schedule();
    protected virtual void Reset() { }

    public void Tick(float delta)
    {
        if (R.Phase != 0) return;
        // A fresh run, or the timeline starting over.
        if (last < 0f || Now < last)
        {
            queue.Clear();
            Reset();
            Schedule();
        }
        last = Now;
        while (true)
        {
            var next = -1;
            for (var i = 0; i < queue.Count; i++)
                if (queue[i].At <= Now && (next < 0 || queue[i].At < queue[next].At || queue[i].At == queue[next].At && queue[i].Order < queue[next].Order))
                    next = i;
            if (next < 0) break;
            var run = queue[next].Run;
            queue.RemoveAt(next);
            try { run(); }
            catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] script step threw: {e}"); }
        }
    }

    protected void At(float time, Action run) => queue.Add((time, order++, run));
    protected void After(float seconds, Action run) => At(Now + seconds, run);

    // ---- geometry: bearings are compass degrees (0 north, 90 east), distances from the middle
    protected Vector3 Middle => Ctx.Fight.Center.ToVector3();
    protected Vector3 Pt(float bearing, float radius)
        => Middle + new Vector3(radius * MathF.Sin(bearing * Shapes.Deg), 0f, -radius * MathF.Cos(bearing * Shapes.Deg));
    protected float BearingOf(Vector3 point) => MathF.Atan2(point.X - Middle.X, -(point.Z - Middle.Z)) / Shapes.Deg;
    protected static float Apart(float a, float b) => MathF.Abs(MathF.IEEERemainder(a - b, 360f));
    protected static float Flat(Vector3 a, Vector3 b) => Vector2.Distance(new(a.X, a.Z), new(b.X, b.Z));
    protected Vector3 BossAt => Boss is { } b ? b.Position + Middle : Middle;

    protected List<Actor> Alive() => H.Party().Where(a => a.Alive).ToList();
    protected Actor? Seat(string slot) => H.Party().FirstOrDefault(a => a.Slot == slot);
    protected List<T> Shuffled<T>(IEnumerable<T> items)
    {
        var list = items.ToList();
        for (var i = list.Count - 1; i > 0; i--)
        {
            var j = H.Random(i + 1);
            (list[i], list[j]) = (list[j], list[i]);
        }
        return list;
    }

    // ---- shapes
    protected static MechanicDef Circle(string name, float radius, float percent, float inner = 0f, bool split = false)
        => new() { Name = name, MechanicType = 3, Shape = 0, AoeSize = radius, Donut = inner, DamagePercent = percent, SplitDamage = split, Attack = 1 };
    protected static MechanicDef Cone(string name, float length, float halfAngle, float percent)
        => new() { Name = name, MechanicType = 3, Shape = 2, Length = length, Width = halfAngle, DamagePercent = percent, Attack = 1 };
    protected static MechanicDef Rect(string name, float length, float halfWidth, float percent)
        => new() { Name = name, MechanicType = 3, Shape = 1, Length = length, Width = halfWidth, DamagePercent = percent, Attack = 1 };

    // action: the game's own telegraph for that action is drawn if it has one (a tower looks like
    // a tower), in place of the plain shape.
    protected void Telegraph(MechanicDef shape, Vector3 at, float rotation, float seconds, int action = 0)
    {
        if (R.OmenOf(shape) is not { } omen) return;
        var path = omen.Path;
        if (action > 0)
            try
            {
                var row = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>().GetRowOrDefault((uint)action);
                if (row is { } known && known.Omen.RowId != 0 && R.OmenPath(known.Omen.RowId) is { Length: > 0 } real) path = real;
            }
            catch (Exception) { }
        H.Omen(path, at, rotation, omen.Scale, seconds, null);
    }

    // The bots treat it as a hit due at that time and keep out of it.
    protected void Warn(MechanicDef shape, Vector3 at, float rotation, float time)
    {
        var hit = R.AddPending(shape, at, rotation, time);
        At(time + 0.05f, () => R.Pending.Remove(hit));
    }

    // The action plays at the spot and everyone inside the shape takes its damage. Returns who.
    protected List<Actor> Blast(MechanicDef shape, int action, Vector3 at, float rotation, bool fromBoss = false)
    {
        var inside = Alive().Where(a => Shapes.Contains(shape, at, rotation, a.Position)).ToList();
        H.Strike(action, at, rotation, fromBoss,
            inside.Select(a => (a, shape.SplitDamage && inside.Count > 0 ? shape.DamagePercent / inside.Count : shape.DamagePercent)).ToList(), shape.Name);
        return inside;
    }

    // A debuff that makes the next such hit fatal: held already, the hit kills; otherwise it is given.
    protected void Mark(Actor actor, uint status, float seconds, string cause)
    {
        if (status == 0) return;
        if (H.HasStatus(actor, status))
        {
            H.Kill(actor, cause);
            return;
        }
        var slot = actor.Slot;
        After(0.25f, () => { if (Seat(slot) is { Alive: true } now) H.ApplyStatus(now, status, 0, seconds, cause); });
    }

    protected void Go(string slot, Vector3 spot, float speed = 6.3f) => Ctx.Bots?.Order(slot, Reachable(spot), speed);

    // A script can pull a spot back to where a bot can actually stand (out of a wall).
    protected virtual Vector3 Reachable(Vector3 spot) => spot;
    protected void GoAll(IEnumerable<string> slots, Vector3 spot, float speed = 6.3f)
    {
        foreach (var slot in slots) Go(slot, spot, speed);
    }

    // The status of that name: the usual row for this tier of fights if it carries the name,
    // otherwise the first row that does (0 if none).
    protected static uint StatusNamed(string name, uint usual = 0)
    {
        try
        {
            var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>();
            if (usual != 0 && sheet.GetRowOrDefault(usual) is { } row && row.Name.ExtractText().Equals(name, StringComparison.OrdinalIgnoreCase)) return usual;
            var found = sheet.FirstOrDefault(r => r.Name.ExtractText().Equals(name, StringComparison.OrdinalIgnoreCase)).RowId;
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] status '{name}' resolved to {found}");
            return found;
        }
        catch (Exception e)
        {
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] status '{name}' lookup failed: {e.Message}");
            return 0;
        }
    }

    protected void Log(string text) => AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] p9s {Now:0.0}: {text}");
}
