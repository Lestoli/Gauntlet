using System.Collections.Generic;
using System.Numerics;
using AnoMech.Core.Native.Implementations.Interop;
using AnoMech.Core.Native.Interfaces;

namespace AnoMech.Core.Native.Implementations;

internal sealed class LayoutFunctions : ILayoutFunctions
{
    public string DescribeActiveLayers() => LayoutQuery.DescribeActiveLayers();

    public string DescribeLiveEffects() => LayoutQuery.DescribeLiveEffects();

    public IReadOnlyList<string>? ClearArenaColliders(Vector3 center, float radius, bool square) => ArenaColliders.Clear(center, radius, square);

    public string DescribeSolidsNear(Vector3 position, float rotation) => ArenaColliders.DescribeAhead(position, rotation);
}
