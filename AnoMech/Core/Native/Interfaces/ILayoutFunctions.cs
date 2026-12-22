using System.Collections.Generic;
using System.Numerics;

namespace AnoMech.Core.Native.Interfaces;

// The zone's LGB layout instances.
public interface ILayoutFunctions
{
    string DescribeActiveLayers();
    string DescribeLiveEffects();

    // Switches off whatever solid stands inside the arena (a duty's shut spawn pen), leaving the floor
    // and the edge. World coordinates. Null while the zone has no floor yet; otherwise what went.
    IReadOnlyList<string>? ClearArenaColliders(Vector3 center, float radius, bool square);

    // For the log: what is solid right by here.
    string DescribeSolidsNear(Vector3 position, float rotation);
}
