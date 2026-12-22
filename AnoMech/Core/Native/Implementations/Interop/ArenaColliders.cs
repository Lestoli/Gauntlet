using System;
using System.Collections.Generic;
using System.Numerics;
using FFXIVClientStructs.FFXIV.Client.System.Framework;
using FFXIVClientStructs.FFXIV.Common.Component.BGCollision;

namespace AnoMech.Core.Native.Implementations.Interop;

// Solid things standing in the middle of an arena, found and made walkable. A duty starts with its
// spawn pen shut: an unseen wall round where the party arrives, which the server opens at the pull.
// Nothing here says which wall that is for a territory without captured data, so whatever a level
// line across the arena runs into is taken for it. What anyone could be standing on is never touched.
internal static unsafe class ArenaColliders
{
    private const float Inset = 1f;             // the arena's own edge walls are left alone
    private const float Step = 0.75f;
    private static readonly float[] Heights = [0.6f, 1.4f];

    // Null while there is no floor to stand on yet (still loading); otherwise what was switched off.
    public static IReadOnlyList<string>? Clear(Vector3 center, float radius, bool square)
    {
        var framework = Framework.Instance();
        var module = framework == null ? null : framework->BGCollisionModule;
        if (module == null || module->SceneManager == null) return null;

        var reach = radius - Inset;
        if (reach <= 1f) return [];
        var floor = new HashSet<nint>();
        for (var x = -reach; x <= reach; x += 2f)
            for (var z = -reach; z <= reach; z += 2f)
                if (Cast(module, center + new Vector3(x, 2.5f, z), -Vector3.UnitY, 8f, out var under)) floor.Add((nint)under.Object);
        if (floor.Count == 0) return null;

        var cleared = new List<string>();
        for (var across = -reach; across <= reach; across += Step)
        {
            var half = square ? reach : MathF.Sqrt(MathF.Max(0f, reach * reach - across * across));
            if (half < 0.5f) continue;
            foreach (var height in Heights)
            {
                Line(new Vector3(-half, height, across), Vector3.UnitX, half * 2f);
                Line(new Vector3(half, height, across), -Vector3.UnitX, half * 2f);
                Line(new Vector3(across, height, -half), Vector3.UnitZ, half * 2f);
                Line(new Vector3(across, height, half), -Vector3.UnitZ, half * 2f);
            }
        }
        return cleared;

        void Line(Vector3 from, Vector3 way, float length)
        {
            for (var i = 0; i < 12 && length > 0.2f; i++)
            {
                if (!Cast(module, center + from, way, length, out var hit) || hit.Object == null) return;
                if (floor.Contains((nint)hit.Object))
                {
                    // Part of the ground's own mesh: past it, there may be more.
                    from += way * (hit.Distance + 0.2f);
                    length -= hit.Distance + 0.2f;
                    continue;
                }
                cleared.Add(Describe(hit, center));
                hit.Object->VisibilityFlags &= 0xFC;
            }
        }
    }

    // What stops a walk from here this way, for the log.
    public static string DescribeAhead(Vector3 position, float rotation)
    {
        var framework = Framework.Instance();
        var module = framework == null ? null : framework->BGCollisionModule;
        if (module == null) return "no collision";
        var found = new List<string>();
        for (var i = 0; i < 8; i++)
        {
            var angle = rotation + i * MathF.PI / 4f;
            if (Cast(module, position + new Vector3(0f, 0.6f, 0f), new Vector3(MathF.Sin(angle), 0f, MathF.Cos(angle)), 1.5f, out var hit) && hit.Object != null)
                found.Add($"{i * 45}deg {Describe(hit, default)}");
        }
        return found.Count == 0 ? "nothing solid within 1.5y" : string.Join(" | ", found);
    }

    // Every layer and every material, not only what the game's own walk test asks for.
    private static bool Cast(BGCollisionModule* module, Vector3 origin, Vector3 direction, float distance, out RaycastHit hit)
    {
        var flags = stackalloc int[] { -1, -1, 0, 0 };
        var result = new RaycastHit();
        var any = module->RaycastMaterialFilter(&result, &origin, &direction, distance, -1, flags);
        hit = result;
        return any;
    }

    private static string Describe(RaycastHit hit, Vector3 center)
    {
        var at = hit.Point - center;
        return $"{hit.Object->GetColliderType()} layout=0x{hit.Object->LayoutObjectId:X} material=0x{hit.Object->ObjectMaterialValue:X} at ({at.X:F1},{at.Y:F1},{at.Z:F1})";
    }
}
