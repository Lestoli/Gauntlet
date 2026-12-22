using System;
using System.Numerics;
using AnoMech;
using AnoMech.Multiplayer;
using Gauntlet.Live;
using Gauntlet.Model;
using Gauntlet.Sim;
using Gauntlet.Vfx;
using Gauntlet.Windows;

namespace Gauntlet;

// Gauntlet's own services, built once by the plugin and reached statically like the base
// simulator's. Everything Gauntlet adds hangs off this, so the simulator underneath can still be
// updated from upstream without much merging.
public static class GauntletCore
{
    public static GauntletStore Store { get; private set; } = new();
    public static VfxService Vfx { get; private set; } = null!;
    public static TrainingBoss Training { get; private set; } = null!;
    public static LiveController Live { get; private set; } = null!;
    public static StatsTracker Stats { get; private set; } = null!;
    public static GauntletWindow Window { get; private set; } = null!;
    public static JobTestWindow JobTestWindow { get; private set; } = new();
    public static HealTestWindow HealTestWindow { get; private set; } = new();

    private static bool wasInSim;

    // Set as a Gauntlet run enters its arena: the player and bots keep level 100 instead of being
    // synced down to the duty's level.
    public static bool UnsyncedRun { get; set; }

    public static void Initialize()
    {
        Sim.PartyHealth.HookPrompt();
        // For other plugins (a damage meter deciding whether the simulated party counts as a party).
        try { Plugin.PluginInterface.GetIpcProvider<bool>("Gauntlet.InSim").RegisterFunc(() => InSim); } catch (System.Exception) { }
        Store = GauntletStore.Load();
        if (Store.RefreshBundled() > 0) Store.Save();
        Vfx = new VfxService();
        Training = new TrainingBoss();
        Training.HookFlyText();
        Live = new LiveController();
        try { Recorder = new Live.DutyRecorder(); } catch (System.Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] recorder failed to start: {e.Message}"); }
        try { Unlocks = new Sim.ActionUnlocks(); } catch (System.Exception) { }
        Stats = new StatsTracker();
        Window = new GauntletWindow();
    }

    // The simulated boss the run is fought against, for what the player's actions put on it.
    public static AnoMech.Core.SimObjects.SimEnemy? TrainingBossEnemy(AnoMech.Core.SimObjects.SimWorld world)
        => System.Linq.Enumerable.FirstOrDefault(System.Linq.Enumerable.OfType<AnoMech.Core.SimObjects.SimEnemy>(world.Children),
            e => e.IsActive && e.Targetable && e.BNpcBaseId == Training.BossBaseId);

    // Writes down what a real duty does (see DutyRecorder).
    public static Live.DutyRecorder? Recorder { get; private set; }

    public static Sim.ActionUnlocks? Unlocks { get; private set; }

    public static bool InSim => Plugin.Game?.World.Map.IsInInstance ?? false;

    public static void Tick(float deltaSeconds)
    {
        var inSim = InSim;
        if (wasInSim && !inSim)
        {
            Vfx.Clear();
            Sim.PartySort.Restore();
            Training.Disarm();
            Sim.JobTest.End();
            Sim.HealTest.End();
            Sim.PartyHealth.GiveBack();
            Stats.End();
        }
        wasInSim = inSim;
        Vfx.Tick(deltaSeconds);
        Training.Tick(deltaSeconds);
        if (inSim && Training.Armed && Plugin.Game is { } game)
            try { Sim.PartyHealth.KeepShown(game.World, deltaSeconds); } catch (Exception) { }
        Live.Tick(deltaSeconds);
        Sim.PartyHealth.PeerTick(deltaSeconds);
        try { Recorder?.Tick(); } catch (System.Exception) { }
        Stats.Tick(deltaSeconds);
    }

    public static void OnTerritoryChanged()
    {
        Vfx.Clear();
        Live.OnTerritoryChanged();
    }

    // A ground effect on this client, optionally stuck to a party seat (sim only).
    public static void ShowOmen(string path, Vector3 world, float rotation, Vector3 scale, float seconds, int followSeat, float followRotation)
    {
        Func<(Vector3, float)?>? follow = null;
        if (followSeat is >= 0 and < 8)
            follow = () => SeatPosition(followSeat) is { } p ? (p, followRotation) : null;
        Vfx.Ground(path, world, rotation, scale, seconds, follow);
    }

    // Where a seat stands on this client. On a peer the seats are the host's characters as its own
    // game shows them, so the party list is the common ground between host and peer.
    private static Vector3? SeatPosition(int seat)
    {
        if (!InSim) return null;
        if (Plugin.Game.World.Party.Get(seat) is { IsActive: true } member)
            return Plugin.Game.World.Coordinates.ToGlobal(member.Position);
        return null;
    }

    public static void BroadcastVfx(string path, Vector3 world, float rotation, Vector3 scale, float seconds, int followSeat)
        => Plugin.Multiplayer?.GauntletBroadcast(new GauntletVfxMessage(path, world.X, world.Y, world.Z, rotation, scale.X, scale.Y, scale.Z, seconds, followSeat));

    internal static void OnPeerVfx(GauntletVfxMessage m)
    {
        // Host-controlled text reaching a native call: only the game's own effect files, by a
        // plain path, and sane numbers.
        if (m.Path is not { Length: > 8 and < 160 } path || !path.EndsWith(".avfx", StringComparison.Ordinal)) return;
        if (!(path.StartsWith("vfx/", StringComparison.Ordinal) || path.StartsWith("bg/", StringComparison.Ordinal)) || path.Contains("..")) return;
        foreach (var c in path)
            if (!(char.IsAsciiLetterOrDigit(c) || c is '/' or '_' or '.' or '-')) return;
        float[] numbers = [m.X, m.Y, m.Z, m.Rotation, m.ScaleX, m.ScaleY, m.ScaleZ, m.Seconds];
        foreach (var n in numbers)
            if (!float.IsFinite(n) || MathF.Abs(n) > 5000f) return;
        var scale = Vector3.Clamp(new Vector3(m.ScaleX, m.ScaleY, m.ScaleZ), new Vector3(0.01f), new Vector3(200f));
        ShowOmen(path, new Vector3(m.X, m.Y, m.Z), m.Rotation, scale, Math.Clamp(m.Seconds, 0.1f, 120f), m.FollowSeat, m.Rotation);
    }

    public static void Dispose()
    {
        try { Sim.BotSounds.Dispose(); } catch (Exception) { }
        Sim.PartySort.Restore();
        try { Sim.PartyHealth.GiveBack(); } catch (Exception) { }
        Sim.PartyHealth.UnhookPrompt();
        Training?.UnhookFlyText();
        try { Plugin.PluginInterface.GetIpcProvider<bool>("Gauntlet.InSim").UnregisterFunc(); } catch (System.Exception) { }
        Store.Save();
        Live?.Dispose();
        Recorder?.Dispose();
        Unlocks?.Dispose();
        Window?.Dispose();
        Vfx?.Dispose();
    }
}
