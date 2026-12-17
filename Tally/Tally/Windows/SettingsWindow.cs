using System.Numerics;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;

namespace Tally.Windows;

public sealed class SettingsWindow : Window
{
    private readonly Plugin plugin;
    private Configuration Config => plugin.Config;

    public SettingsWindow(Plugin plugin) : base("Tally settings###TallySettings", ImGuiWindowFlags.AlwaysAutoResize)
    {
        this.plugin = plugin;
    }

    public override void PreDraw() => Theme.Push();
    public override void PostDraw() => Theme.Pop();

    public override void Draw()
    {
        var c = false;
        ImGui.TextUnformatted("Meter");
        c |= ImGui.Checkbox("Show meter", ref Config.ShowMeter);
        ImGui.SameLine();
        c |= ImGui.Checkbox("Lock position and size", ref Config.LockMeter);
        c |= ImGui.Checkbox("Only show inside instances", ref Config.OnlyInInstance);
        c |= ImGui.Checkbox("Hide until the first pull", ref Config.HideWhenEmpty);
        c |= ImGui.Checkbox("Show % share", ref Config.ShowPercent);
        ImGui.SameLine();
        c |= ImGui.Checkbox("Hide other players' names (show job)", ref Config.AnonymizeNames);
        ImGui.SetNextItemWidth(150);
        c |= ImGui.SliderFloat("Bar height", ref Config.BarHeight, 14f, 40f, "%.0f");

        ImGui.Separator();
        ImGui.TextUnformatted("Counting");
        c |= ImGui.Checkbox("Only me, my party and my alliance", ref Config.PartyOnly);
        c |= ImGui.Checkbox("Count pets and companions for their owner", ref Config.CountPets);
        ImGui.SetNextItemWidth(150);
        c |= ImGui.SliderInt("Pulls kept", ref Config.PullsKept, 1, 200);
        ImGui.SetNextItemWidth(150);
        c |= ImGui.SliderFloat("End a pull after out of combat for (s)", ref Config.EndGraceSeconds, 1f, 15f, "%.0f");
        ImGui.TextDisabled("Pulls are kept until the game or plugin restarts.");

        ImGui.Separator();
        if(ImGui.Button("Clear all pulls") && ImGui.GetIO().KeyCtrl)
        {
            plugin.Encounters.Clear();
            plugin.Meter.SelectedPull = null;
        }
        if(ImGui.IsItemHovered()) ImGui.SetTooltip("Hold Ctrl and click");
        if(plugin.Parser.TickHookError is { } err)
            ImGui.TextColored(new Vector4(1, 0.5f, 0.4f, 1), $"DoT/HoT ticks are not being counted: {err}");

        if(c) Config.Save();
    }
}
