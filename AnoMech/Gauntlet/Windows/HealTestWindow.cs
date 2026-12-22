using System;
using System.Linq;
using System.Numerics;
using AnoMech;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;
using Gauntlet.Sim;

namespace Gauntlet.Windows;

// What the healing practice measured: each hit and how fast the party was back up, and what every heal gave.
public sealed class HealTestWindow : Window
{
    private static readonly Vector4 Good = new(0.45f, 0.9f, 0.5f, 1f), Off = new(1f, 0.5f, 0.35f, 1f);

    public HealTestWindow() : base("Healing practice##GauntletHealTest")
    {
        SizeConstraints = new WindowSizeConstraints { MinimumSize = new Vector2(420, 220), MaximumSize = new Vector2(1400, 1600) };
        Size = new Vector2(560, 480);
        SizeCondition = ImGuiCond.FirstUseEver;
        RespectCloseHotkey = false;
    }

    public override bool DrawConditions() => HealTest.Any;

    public override void Draw()
    {
        ImGui.TextUnformatted(HealTest.Dummies ? $"{HealTest.DummyName} is the dummy: 20,000,000 health, kept near half." : HealTest.Coming.Length > 0 ? $"Now: {HealTest.Coming}" : "Heal up; the next hit is on its way.");
        if (!ImGui.BeginTabBar("##healtesttabs")) return;
        if (ImGui.BeginTabItem("Hits")) { DrawRounds(); ImGui.EndTabItem(); }
        if (ImGui.BeginTabItem("Healing")) { DrawHealing(); ImGui.EndTabItem(); }
        if (ImGui.BeginTabItem("Every heal")) { DrawHits(); ImGui.EndTabItem(); }
        ImGui.EndTabBar();
    }

    private static bool Table(string id, params string[] columns)
    {
        if (!ImGui.BeginTable(id, columns.Length, ImGuiTableFlags.RowBg | ImGuiTableFlags.BordersInnerH | ImGuiTableFlags.ScrollY | ImGuiTableFlags.SizingStretchProp)) return false;
        ImGui.TableSetupScrollFreeze(0, 1);
        foreach (var column in columns) ImGui.TableSetupColumn(column);
        ImGui.TableHeadersRow();
        return true;
    }

    private static void Cell(string text) { ImGui.TableNextColumn(); ImGui.TextUnformatted(text); }

    private static void DrawRounds()
    {
        if (!Table("##healtestrounds", "#", "Hit", "On", "Lowest", "Everyone up after", "Deaths")) return;
        foreach (var round in Enumerable.Reverse(HealTest.Rounds).ToList())
        {
            ImGui.TableNextRow();
            Cell(round.Number.ToString());
            Cell(round.Kind);
            Cell(round.On);
            Cell($"{round.Lowest:0}%");
            ImGui.TableNextColumn();
            if (round.FullAfter <= -2f) ImGui.TextDisabled("...");
            else if (round.FullAfter < 0f) ImGui.TextColored(Off, "not before the next");
            else ImGui.TextColored(Good, $"{round.FullAfter:0.0}s");
            ImGui.TableNextColumn();
            if (round.Deaths > 0) ImGui.TextColored(Off, round.Deaths.ToString());
        }
        ImGui.EndTable();
    }

    private static void DrawHits()
    {
        ImGui.TextDisabled("Each heal, tick and barrier as it landed, newest first; the amount is what one player got (the average, on several).");
        if (!Table("##healtesthits", "Time", "Seat", "Heal", "What", "On", "Potency", "Amount", "Per 100 potency")) return;
        foreach (var hit in Enumerable.Reverse(HealTest.Hits).ToList())
        {
            ImGui.TableNextRow();
            Cell($"{hit.At:0.0}");
            Cell(HealTest.Seats[hit.Seat]);
            Cell(hit.Name);
            Cell(hit.What);
            Cell(hit.Count >= 8 ? "everyone" : hit.On);
            Cell(hit.Potency > 0 ? $"{hit.Potency:0}" : "");
            Cell($"{hit.Amount:N0}");
            Cell(hit.Potency > 0 ? $"{100 * hit.Amount / hit.Potency:N0}" : "");
        }
        ImGui.EndTable();
    }

    private static void DrawHealing()
    {
        var minutes = MathF.Max(1f, HealTest.Now) / 60f;
        ImGui.TextDisabled("Health given back, wasted on someone already full, and taken by barriers.");
        if (!Table("##healtesthealing", "Seat", "Heal", "Uses", "Healed", "Overheal", "Absorbed", "Per minute")) return;
        foreach (var row in HealTest.Rows.Where(r => r.Healed + r.Over + r.Absorbed > 0).OrderBy(r => r.Seat is 2 or 3 ? 0 : 1).ThenBy(r => r.Seat).ThenByDescending(r => r.Healed + r.Absorbed).ToList())
        {
            ImGui.TableNextRow();
            Cell(HealTest.Seats[row.Seat]);
            Cell(row.Name);
            Cell(row.Uses > 0 ? row.Uses.ToString() : "");
            Cell($"{row.Healed:N0}");
            Cell(row.Healed + row.Over > 0 ? $"{100 * row.Over / (row.Healed + row.Over):0}%" : "");
            Cell(row.Absorbed > 0 ? $"{row.Absorbed:N0}" : "");
            Cell($"{(row.Healed + row.Absorbed) / minutes:N0}");
        }
        ImGui.EndTable();
    }
}
