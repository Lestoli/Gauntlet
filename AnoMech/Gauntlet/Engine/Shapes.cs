using System;
using System.Numerics;
using Gauntlet.Model;

namespace Gauntlet.Engine;

public static class Shapes
{
    public const float Deg = MathF.PI / 180f;

    // Mechanic degrees (0 = north, clockwise) to the game's radians (0 = south, counter-clockwise).
    public static float GroundRotation(float degrees) => MathF.PI - degrees * Deg;
    public static float Relative(float facing, float degrees) => facing - degrees * Deg;
    public static Vector3 Direction(float rotation) => new(MathF.Sin(rotation), 0f, MathF.Cos(rotation));
    public static float Toward(Vector3 from, Vector3 to) => MathF.Atan2(to.X - from.X, to.Z - from.Z);

    public static bool Contains(MechanicDef m, Vector3 origin, float rotation, Vector3 point)
    {
        var dx = point.X - origin.X;
        var dz = point.Z - origin.Z;
        var forward = Direction(rotation);
        switch (m.Shape)
        {
            case 1:
            {
                var along = dx * forward.X + dz * forward.Z - m.Offset;
                var across = dx * forward.Z - dz * forward.X;
                return along >= 0f && along <= m.Length && MathF.Abs(across) <= m.Width;
            }
            case 2:
            {
                var distance = MathF.Sqrt(dx * dx + dz * dz);
                if (distance > m.Length) return false;
                if (distance < 0.001f) return true;
                var cos = (dx * forward.X + dz * forward.Z) / distance;
                return cos >= MathF.Cos(MathF.Min(180f, m.Width) * Deg);
            }
            default:
            {
                var distanceSq = dx * dx + dz * dz;
                return distanceSq <= m.AoeSize * m.AoeSize && (m.Donut <= 0f || distanceSq >= m.Donut * m.Donut);
            }
        }
    }
}
