using System;
using AnoMech;

namespace Gauntlet.Sim;

// The bots are other players to the game, so every swing and every hit plays their battle voices and
// hurt yells. While a fight runs, other players' sounds are turned down to nothing; they come back as
// they were once it stops (or the plugin unloads).
public static class BotSounds
{
    private static uint? savedOther;
    private static uint? savedParty;
    private static DateTime lastKept;
    private static bool watching;

    public static bool Enabled => GauntletCore.Store.MuteBotVoices;

    // Called every tick of a running fight.
    public static void Keep()
    {
        lastKept = DateTime.UtcNow;
        if (!Enabled) { Restore(); return; }
        if (savedOther != null) return;
        try
        {
            if (Plugin.GameConfig.System.TryGetUInt("SoundOther", out var other)) savedOther = other;
            if (Plugin.GameConfig.System.TryGetUInt("SoundParty", out var party)) savedParty = party;
            Plugin.GameConfig.System.Set("SoundOther", 0u);
            Plugin.GameConfig.System.Set("SoundParty", 0u);
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] other players' sounds off for the fight (were {savedOther}/{savedParty}).");
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] could not turn bot sounds off: {e.Message}"); }
        if (!watching)
        {
            watching = true;
            Plugin.Framework.Update += Watch;
        }
    }

    private static void Watch(Dalamud.Plugin.Services.IFramework _)
    {
        if (savedOther != null && (DateTime.UtcNow - lastKept).TotalSeconds > 2) Restore();
    }

    public static void Restore()
    {
        if (savedOther == null && savedParty == null) return;
        try
        {
            if (savedOther is { } other) Plugin.GameConfig.System.Set("SoundOther", other);
            if (savedParty is { } party) Plugin.GameConfig.System.Set("SoundParty", party);
            AnoMech.Core.DiagnosticLog.Info("[Gauntlet] other players' sounds back as they were.");
        }
        catch (Exception) { }
        savedOther = savedParty = null;
    }

    public static void Dispose()
    {
        Restore();
        if (watching) Plugin.Framework.Update -= Watch;
        watching = false;
    }
}
