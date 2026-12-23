using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using AnoMech.Core.Game;
using AnoMech.Core.Map;
using AnoMech.Core.Scenarios;
using AnoMech.Core.SimObjects;
using Gauntlet.Model;

namespace Gauntlet.Sim;

// The room a Gauntlet run loads. Either one of the simulator's own arenas (already known to load
// and dress correctly) or any territory by id, entered at the fight's centre. Reads the shared
// settings live, so a multiplayer peer loads whatever the host picked.
public sealed class CustomZone : IZone
{
    public static readonly CustomZone Instance = new();
    public static readonly Phase Phase = new(Instance, "", null, 0);

    private static GauntletSettings Settings => GauntletCore.Store.Settings;

    // The simulator's built-in arenas, by index.
    public static IReadOnlyList<IZone> Presets
        => Plugin.Game.Catalog.Zones.Where(z => z is not CustomZone).ToList();

    private static IZone? Preset => Settings.Arena >= 0 && Settings.Arena < Presets.Count ? Presets[Settings.Arena] : null;
    private static Vector3 Center => new(Settings.CenterX, Settings.CenterY, Settings.CenterZ);

    public string Name => "Gauntlet";
    public uint TerritoryId => Preset?.TerritoryId ?? Settings.TerritoryId;
    public Vector3 Origin => Preset?.Origin ?? Center;

    public IReadOnlyList<WaymarkLayout> WaymarkPresets
        => (Settings.OwnMarks ? null : Preset?.WaymarkPresets) ?? [
            // Letters on the cardinals, numbers on the intercardinals, 1 north-east: put down unless another is picked.
            new WaymarkLayout("Standard (letters cardinal, numbers intercardinal)", AnoMech.Core.Game.WaymarkPresets.Ring(Settings.ArenaRadius * 0.6f)),
            new WaymarkLayout("Standard, closer in", AnoMech.Core.Game.WaymarkPresets.Ring(Settings.ArenaRadius * 0.4f)),
            new WaymarkLayout("None", []),
        ];

    // A territory nobody captured a replay for: no entrance barrier to open, no map effects, and
    // the generic invisible helper the duties themselves use for their casts.
    public DutyInitData DutyInitData
        => Preset?.DutyInitData ?? new DutyInitData(new EntranceBarrier(0, 0, 0, Center, 0f), Center, new HelperPool(9020, 24), [], [], []);

    public void Run(SimWorld world)
    {
        // One of the simulator's own arenas dresses itself, but its death wall belongs to its own
        // scenarios; a Gauntlet fight brings the wall either way.
        Preset?.Run(world);
        world.EnforceArenaBoundary(Settings.SquareArena ? new SquareArena(Settings.ArenaRadius) : new CircleArena(Settings.ArenaRadius));
    }
}
