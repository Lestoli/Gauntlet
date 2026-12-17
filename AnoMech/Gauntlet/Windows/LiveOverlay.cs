using System.Linq;
using System.Numerics;
using AnoMech;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;
using Lumina.Excel.Sheets;

namespace Gauntlet.Windows;

// What a real duty can't show natively: the local player's fake statuses with their timers, the
// fake boss cast bar, and the "you are down" notice. Click-through, top centre of the screen.
public sealed class LiveOverlay : Window
{
    public LiveOverlay() : base("##GauntletLiveOverlay",
        ImGuiWindowFlags.NoDecoration | ImGuiWindowFlags.NoInputs | ImGuiWindowFlags.NoBackground | ImGuiWindowFlags.NoMove
        | ImGuiWindowFlags.NoSavedSettings | ImGuiWindowFlags.NoFocusOnAppearing | ImGuiWindowFlags.NoNav | ImGuiWindowFlags.AlwaysAutoResize)
    {
        RespectCloseHotkey = false;
        DisableWindowSounds = true;
        IsOpen = true;
    }

    public override bool DrawConditions()
    {
        var live = GauntletCore.Live;
        return live.KnockedOut || live.Cast != null || live.Statuses.Any(s => s.Local);
    }

    public override void PreDraw()
    {
        var viewport = ImGui.GetMainViewport();
        ImGui.SetNextWindowPos(viewport.Pos + new Vector2(viewport.Size.X * 0.5f, viewport.Size.Y * 0.18f), ImGuiCond.Always, new Vector2(0.5f, 0f));
    }

    public override void Draw()
    {
        var live = GauntletCore.Live;
        if (live.Cast is { } cast)
        {
            ImGui.TextUnformatted(cast.Name);
            ImGui.ProgressBar(1f - cast.Remaining / System.MathF.Max(0.1f, cast.Total), new Vector2(320, 14), "");
        }
        if (live.KnockedOut)
            ImGui.TextColored(new Vector4(1f, 0.3f, 0.25f, 1f), $"DOWN - {live.KnockedOutBy}");
        var sheet = Plugin.DataManager.GetExcelSheet<Status>();
        foreach (var status in live.Statuses.Where(s => s.Local))
        {
            var row = sheet?.GetRowOrDefault(status.StatusId);
            if (row is { Icon: > 0 } && Plugin.TextureProvider.GetFromGameIcon(new Dalamud.Interface.Textures.GameIconLookup(row.Value.Icon)).GetWrapOrDefault() is { } icon)
            {
                ImGui.Image(icon.Handle, new Vector2(32, 42));
                ImGui.SameLine();
            }
            var name = row?.Name.ExtractText();
            ImGui.TextUnformatted($"{(string.IsNullOrEmpty(name) ? $"Status {status.StatusId}" : name)}  {(status.Remaining > 9000f ? "" : $"{status.Remaining:0}s")}   ({status.Source})");
        }
    }
}
