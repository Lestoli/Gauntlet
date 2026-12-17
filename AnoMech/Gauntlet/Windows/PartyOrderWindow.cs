using System.Numerics;
using AnoMech;
using AnoMech.Core.SimObjects;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;

namespace Gauntlet.Windows;

// The party in the order strategies count it: tanks, healers, then the four damage dealers, each
// with its number, the player in their own seat. The game's own party list keeps the player at the
// top in the simulator (moving yourself needs the Party Members window, which only knows a real
// party), so this is where the numbers are read from.
public sealed class PartyOrderWindow : Window
{
    private static readonly string[] Seats = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];

    public PartyOrderWindow() : base("Party order##GauntletPartyOrder",
        ImGuiWindowFlags.AlwaysAutoResize | ImGuiWindowFlags.NoCollapse | ImGuiWindowFlags.NoFocusOnAppearing | ImGuiWindowFlags.NoNav)
    {
        RespectCloseHotkey = false;
        DisableWindowSounds = true;
        ShowCloseButton = false;
        IsOpen = true;
    }

    public override bool DrawConditions() => GauntletCore.InSim && GauntletCore.Store.ShowPartyOrder && Plugin.Game?.World.Party.Player != null;

    public override void Draw()
    {
        if (Plugin.Game?.World is not { } world) return;
        var jobs = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.ClassJob>();
        var number = 0;
        for (var seat = 0; seat < 8; seat++)
        {
            if (world.Party.Get(seat) is not { } member) continue;
            number++;
            var bot = member as SimPartyNpc;
            var job = bot != null ? bot.ClassJob : (uint)Plugin.PlayerState.ClassJob.RowId;
            var abbreviation = jobs?.GetRowOrDefault(job)?.Abbreviation.ExtractText() ?? "";
            var name = bot != null ? bot.DisplayName : Plugin.ObjectTable.LocalPlayer?.Name.TextValue ?? "You";
            var line = $"{number}  {Seats[seat]}  {abbreviation}  {name}";
            if (bot == null) ImGui.TextColored(new Vector4(1f, 0.85f, 0.3f, 1f), line + "  (you)");
            else if (!member.IsAlive()) ImGui.TextDisabled(line);
            else ImGui.TextUnformatted(line);
        }
    }
}
