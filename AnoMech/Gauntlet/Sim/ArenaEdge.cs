using System;
using System.Numerics;
using AnoMech;

namespace Gauntlet.Sim;

// The line past which the arena kills, drawn on the floor in the game's own marker. An arena loaded by
// territory id comes without its duty's death wall (the server puts that up), and CustomZone still kills
// whoever leaves it. The simulator's own arenas bring theirs. Runs on every client in the room, from the
// same settings the boundary is built from.
public static class ArenaEdge
{
    private const string Tag = "arena edge", Marker = "vfx/omen/eff/general02f.avfx";
    private const float HalfWidth = 0.2f, Lasts = 20f, Overlap = 1f;
    private static (Vector3 Center, float Radius, bool Square) drawn;
    private static float again;
    // The room is something else for now (two platforms, drawn by the game): no edge to show.
    public static bool Off;

    public static void Tick(float deltaSeconds)
    {
        var settings = GauntletCore.Store.Settings;
        if (settings.Arena >= 0 && !settings.OwnMarks || GauntletCore.Vfx is not { Available: true } vfx) return;
        if (Off) { Off = false; if (drawn != default) vfx.ClearTagged(Tag); drawn = default; return; }
        var now = (new Vector3(settings.CenterX, settings.CenterY, settings.CenterZ), settings.ArenaRadius, settings.SquareArena);
        // Another fight picked: its edge is elsewhere. Otherwise put up afresh before the last one runs out,
        // or if the game threw them away.
        if (now != drawn) vfx.ClearTagged(Tag);
        else if ((again -= deltaSeconds) > 0f && vfx.AnyTagged(Tag)) return;
        drawn = now;
        again = Lasts;
        Draw(vfx, now.Item1, now.ArenaRadius, now.SquareArena);
    }

    private static void Draw(Vfx.VfxService vfx, Vector3 center, float radius, bool square)
    {
        // Its outer side is the line itself.
        var sides = square ? 4 : Math.Clamp((int)(radius * 2f), 24, 72);
        var to = square ? radius - HalfWidth : (radius - HalfWidth) * MathF.Cos(MathF.PI / sides);
        var length = square ? radius * 2f : 2f * (radius - HalfWidth) * MathF.Sin(MathF.PI / sides) + 0.1f;
        for (var i = 0; i < sides; i++)
        {
            var angle = i * 2f * MathF.PI / sides;
            var outward = new Vector3(MathF.Sin(angle), 0f, MathF.Cos(angle));
            var along = new Vector3(outward.Z, 0f, -outward.X);
            vfx.Ground(Marker, center + outward * to - along * (length / 2f), MathF.Atan2(along.X, along.Z), new Vector3(HalfWidth, 1f, length), Lasts + Overlap, tag: Tag);
        }
    }
}
