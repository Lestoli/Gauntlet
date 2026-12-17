using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using Dalamud.Bindings.ImGui;
using Dalamud.Game.ClientState.Conditions;
using Dalamud.Interface;
using Dalamud.Interface.Windowing;
using ECommons.DalamudServices;
using ECommons.ImGuiMethods;
using ClassJob = Lumina.Excel.Sheets.ClassJob;

namespace Tally.Windows;

/// <summary>The meter: one bar per player for the chosen pull. Click a bar for the skill breakdown.</summary>
public sealed class MeterWindow : Window
{
    private readonly Plugin plugin;
    private Configuration Config => plugin.Config;

    /// <summary>null = current/latest pull, otherwise a pull number.</summary>
    public int? SelectedPull { get; set; }

    public MeterWindow(Plugin plugin)
        : base("Tally###TallyMeter", ImGuiWindowFlags.NoScrollbar | ImGuiWindowFlags.NoCollapse | ImGuiWindowFlags.NoTitleBar)
    {
        this.plugin = plugin;
        IsOpen = true;
        RespectCloseHotkey = false;
        ShowCloseButton = false; // hide it with /tally or the settings instead
        Size = new Vector2(360, 250);
        SizeCondition = ImGuiCond.FirstUseEver;
        SizeConstraints = new WindowSizeConstraints { MinimumSize = new Vector2(220, 90), MaximumSize = new Vector2(2000, 2000) };
    }

    public override bool DrawConditions()
    {
        if(!Config.ShowMeter) return false;
        if(Config.OnlyInInstance && !Svc.Condition[ConditionFlag.BoundByDuty] && !Svc.Condition[ConditionFlag.BoundByDuty56] && !Svc.Condition[ConditionFlag.BoundByDuty95])
            return false;
        if(Config.HideWhenEmpty && plugin.Encounters.Pulls.Count == 0) return false;
        return true;
    }

    public override void PreDraw()
    {
        Flags = ImGuiWindowFlags.NoScrollbar | ImGuiWindowFlags.NoCollapse | ImGuiWindowFlags.NoTitleBar;
        if(Config.LockMeter) Flags |= ImGuiWindowFlags.NoMove | ImGuiWindowFlags.NoResize;
        Theme.Push();
    }

    public override void PostDraw() => Theme.Pop();

    private static readonly (MeterMode Mode, string Label, string Tip)[] Modes =
    {
        (MeterMode.Dps, "DPS", "Damage per second"),
        (MeterMode.Hps, "HPS", "Healing per second"),
        (MeterMode.Taken, "TAKEN", "Damage taken"),
        (MeterMode.Uptime, "GCD", "GCD uptime and clipping"),
    };

    /// <summary>Header: TALLY, mode pills, pull picker and a settings cog.</summary>
    private void DrawHeader(Pull? pull, List<Pull> pulls)
    {
        var dl = ImGui.GetWindowDrawList();
        var start = ImGui.GetCursorScreenPos();

        // Wordmark
        ImGui.TextColored(Theme.Accent, "TALLY");
        ImGui.SameLine(0, 10);

        // Mode pills
        foreach(var (mode, label, tip) in Modes)
        {
            var active = Config.Mode == mode;
            var ts = ImGui.CalcTextSize(label);
            var size = new Vector2(ts.X + 14, ts.Y + 4);
            var p = ImGui.GetCursorScreenPos() - new Vector2(0, 2);
            ImGui.SetCursorScreenPos(p);
            if(ImGui.InvisibleButton($"##mode{label}", size)) { Config.Mode = mode; Config.Save(); }
            var hov = ImGui.IsItemHovered();
            if(hov) ImGui.SetTooltip(tip);
            dl.AddRectFilled(p, p + size, ImGui.GetColorU32(active ? Theme.Accent with { W = 0.9f } : new Vector4(1, 1, 1, hov ? 0.1f : 0.04f)), size.Y / 2);
            dl.AddText(p + new Vector2(7, 2), ImGui.GetColorU32(active ? new Vector4(0.08f, 0.07f, 0.05f, 1) : Theme.Dim), label);
            ImGui.SameLine(0, 4);
        }

        // Analysis page and settings cog, right-aligned
        var cogW = 22f;
        ImGui.SameLine(ImGui.GetWindowContentRegionMax().X - cogW * 2 - 4);
        ImGui.PushStyleColor(ImGuiCol.Button, new Vector4(0, 0, 0, 0));
        if(Dalamud.Interface.Components.ImGuiComponents.IconButton(FontAwesomeIcon.ChartBar) && pull != null) OpenAnalysis(pull, pulls);
        if(ImGui.IsItemHovered()) ImGui.SetTooltip("Open this pull's analysis in your browser: every GCD and oGCD each player used, on a timeline");
        ImGui.SameLine(ImGui.GetWindowContentRegionMax().X - cogW);
        if(Dalamud.Interface.Components.ImGuiComponents.IconButton(FontAwesomeIcon.Cog)) plugin.SettingsWindow.Toggle();
        ImGui.PopStyleColor();

        // Pull line: clickable, opens the pull list
        var pullText = pull == null ? "No pulls yet" : PullLabel(pull, pulls, SelectedPull == null);
        ImGui.TextColored(Theme.Dim, pullText);
        if(ImGui.IsItemHovered()) { ImGui.SetMouseCursor(ImGuiMouseCursor.Hand); ImGui.SetTooltip("Click to look at another pull"); }
        if(ImGui.IsItemClicked()) ImGui.OpenPopup("##pulls");
        if(ImGui.BeginPopup("##pulls"))
        {
            if(ImGui.Selectable("Current / latest", SelectedPull == null)) SelectedPull = null;
            ImGui.Separator();
            for(var i = pulls.Count - 1; i >= 0; i--)
                if(ImGui.Selectable(PullLabel(pulls[i], pulls, false) + $"##p{pulls[i].Number}", SelectedPull == pulls[i].Number))
                    SelectedPull = pulls[i].Number;
            ImGui.EndPopup();
        }

        // Accent underline
        var y = ImGui.GetCursorScreenPos().Y + 1;
        var x0 = ImGui.GetWindowPos().X + 1;
        var x1 = x0 + ImGui.GetWindowWidth() - 2;
        dl.AddRectFilledMultiColor(new Vector2(x0, y), new Vector2(x1, y + 1),
            ImGui.GetColorU32(Theme.Accent with { W = 0.0f }), ImGui.GetColorU32(Theme.Accent with { W = 0.6f }),
            ImGui.GetColorU32(Theme.Accent with { W = 0.6f }), ImGui.GetColorU32(Theme.Accent with { W = 0.0f }));
        ImGui.Dummy(new Vector2(0, 4));
        _ = start;
    }

    /// <summary>One row (style D): dark row, job-colour stripe on the left, faint fill, icon, name, value.</summary>
    private bool DrawBar(string id, Vector2 pos, float width, float h, float frac, Vector4 col, uint jobId, int rank, string name, string value, string extra, bool me)
    {
        var dl = ImGui.GetWindowDrawList();
        var clicked = ImGui.InvisibleButton(id, new Vector2(width, h));
        var hov = ImGui.IsItemHovered();
        if(hov) ImGui.SetMouseCursor(ImGuiMouseCursor.Hand);
        const float r = 5f, stripe = 4f;

        // Row background, a touch lighter on hover
        dl.AddRectFilled(pos, pos + new Vector2(width, h), ImGui.GetColorU32(hov ? new Vector4(0.13f, 0.14f, 0.17f, 0.95f) : new Vector4(0.094f, 0.102f, 0.129f, 0.92f)), r);
        // Faint fill, strong at the left fading to the right
        var fw = Math.Max(0f, (width - stripe) * Math.Clamp(frac, 0f, 1f));
        if(fw > 1)
            dl.AddRectFilledMultiColor(pos + new Vector2(stripe, 0), pos + new Vector2(stripe + fw, h),
                ImGui.GetColorU32(col with { W = 0.27f }), ImGui.GetColorU32(col with { W = 0.07f }),
                ImGui.GetColorU32(col with { W = 0.07f }), ImGui.GetColorU32(col with { W = 0.27f }));
        // Job-colour stripe on the left edge
        dl.AddRectFilled(pos, pos + new Vector2(stripe, h), ImGui.GetColorU32(col with { W = 1f }), r, ImDrawFlags.RoundCornersLeft);
        if(me) dl.AddRect(pos, pos + new Vector2(width, h), ImGui.GetColorU32(Theme.Accent with { W = 0.55f }), r, ImDrawFlags.None, 1f);

        var x = pos.X + stripe + 6;
        if(ThreadLoadImageHandler.TryGetIconTextureWrap(Theme.JobIcon(jobId), false, out var tex))
        {
            var isz = h - 4;
            dl.AddImage(tex.Handle, new Vector2(x, pos.Y + 2), new Vector2(x + isz, pos.Y + 2 + isz));
            x += isz + 5;
        }

        var ty = pos.Y + (h - ImGui.GetTextLineHeight()) / 2;
        var shadow = ImGui.GetColorU32(new Vector4(0, 0, 0, 0.85f));
        void T(float tx, string t, Vector4 c) { dl.AddText(new Vector2(tx + 1, ty + 1), shadow, t); dl.AddText(new Vector2(tx, ty), ImGui.GetColorU32(c), t); }

        T(x, name, me ? Theme.Accent : Theme.Text);

        var ew = extra.Length > 0 ? ImGui.CalcTextSize(extra).X : 0;
        var vw = ImGui.CalcTextSize(value).X;
        var right = pos.X + width - 6;
        if(ew > 0) { T(right - ew, extra, Theme.Dim); right -= ew + 10; }
        T(right - vw, value, Theme.Text);
        T(right - vw + 0.6f, value, Theme.Text); // a touch bolder
        return clicked;
    }

    public Pull? ShownPull()
    {
        var pulls = plugin.Encounters.Pulls;
        if(SelectedPull is int n) return pulls.FirstOrDefault(p => p.Number == n) ?? pulls.LastOrDefault();
        return pulls.LastOrDefault();
    }

    public override void Draw()
    {
        var pulls = plugin.Encounters.Pulls;
        var pull = ShownPull();

        DrawHeader(pull, pulls);

        if(pull == null)
        {
            ImGui.TextDisabled("Hit something to start a pull.");
            return;
        }

        if(Config.Mode == MeterMode.Uptime)
        {
            DrawUptime(pull);
            return;
        }

        var hps = Config.Mode == MeterMode.Hps;
        var taken = Config.Mode == MeterMode.Taken;
        var rows = pull.Combatants.Values
            .Select(c => (C: c, Amount: taken ? c.DamageTaken : hps ? c.Healing : c.Damage))
            .Where(r => r.Amount > 0)
            .OrderByDescending(r => r.Amount)
            .ToList();
        var total = rows.Sum(r => r.Amount);
        var top = rows.Count > 0 ? rows[0].Amount : 1;

        var unit = taken ? "taken/s" : hps ? "HPS" : "DPS";
        ImGui.TextColored(Theme.Dim, $"{FormatTime(pull.Seconds)}");
        ImGui.SameLine();
        ImGui.TextColored(Theme.Text, $"{N(total / pull.Seconds)} {unit}");
        ImGui.SameLine();
        ImGui.TextColored(Theme.Dim, $"· {N(total)} total");

        var width = ImGui.GetContentRegionAvail().X;
        var h = Config.BarHeight;
        var meId = Svc.Objects.LocalPlayer?.EntityId ?? 0;
        var index = 0;

        foreach(var (c, amount) in rows)
        {
            index++;
            var pos = ImGui.GetCursorScreenPos();
            var job = JobAbbr(c.JobId);
            var name = Config.AnonymizeNames && c.EntityId != meId ? job : c.Name;
            var pct = Config.ShowPercent && total > 0 ? $"{100.0 * amount / total:0.0}%" : "";
            if(DrawBar($"##bar{c.EntityId}", pos, width, h, (float)amount / top, Theme.JobColor(c.JobId, RoleColor(c.JobId)),
                       c.JobId, index, name, N(amount / pull.Seconds), pct, c.EntityId == meId))
                plugin.OpenDetails(pull, c.EntityId);

            if(ImGui.IsItemHovered())
                ImGui.SetTooltip(taken
                    ? $"{c.Name}\n{N(amount)} damage taken\nBiggest: {TopTaken(c)}\nClick for every attack"
                    : $"{c.Name}\n{N(amount)} {(hps ? "healing" : "damage")}\n" +
                      (hps ? "" : $"Crit {Pct(c.Crits, c.Hits)}   DH {Pct(c.DirectHits, c.Hits)}   Max hit {N(c.MaxHit)}\n") +
                      "Click for every skill");
            ImGui.Dummy(new Vector2(0, 1));
        }

        if(rows.Count == 0) ImGui.TextDisabled(taken ? "No damage taken yet." : hps ? "No healing yet." : "No damage yet.");
        if(plugin.Parser.TickHookError != null) ImGui.TextColored(new Vector4(1, 0.5f, 0.4f, 1), "DoT/HoT ticks not counted (hook failed)");
    }

    private static string TopTaken(Combatant c)
    {
        var t = c.Taken.Values.OrderByDescending(x => x.Damage).FirstOrDefault();
        return t == null ? "-" : $"{t.Name} {N(t.Damage)}";
    }

    private void DrawUptime(Pull pull)
    {
        var rows = pull.Combatants.Values.Where(c => c.Gcds > 0).OrderByDescending(c => c.UptimePct).ToList();
        ImGui.TextColored(Theme.Dim, $"{FormatTime(pull.Seconds)}");
        ImGui.SameLine();
        ImGui.TextColored(Theme.Text, "GCD uptime");
        ImGui.SameLine();
        ImGui.TextColored(Theme.Dim, "· downtime not counted");

        var width = ImGui.GetContentRegionAvail().X;
        var h = Config.BarHeight;
        var meId = Svc.Objects.LocalPlayer?.EntityId ?? 0;
        var index = 0;
        foreach(var c in rows)
        {
            index++;
            var pos = ImGui.GetCursorScreenPos();
            var pct = c.UptimePct;
            var col = pct >= 98 ? new Vector4(0.3f, 0.85f, 0.45f, 1) : pct >= 93 ? new Vector4(0.95f, 0.78f, 0.3f, 1) : new Vector4(0.92f, 0.38f, 0.33f, 1);
            var job = JobAbbr(c.JobId);
            var name = Config.AnonymizeNames && c.EntityId != meId ? job : c.Name;
            if(DrawBar($"##up{c.EntityId}", pos, width, h, (float)(pct / 100), col, c.JobId, index, name,
                       $"{pct:0.0}%", c.Clips > 0 ? $"{c.Clips} clips · {c.ClipTime:0.0}s" : "", c.EntityId == meId))
                plugin.OpenDetails(pull, c.EntityId);

            if(ImGui.IsItemHovered())
                ImGui.SetTooltip($"{c.Name}\nGCD uptime {pct:0.0}%  ({c.Idle:0.0}s idle of {c.Eligible:0}s)\n" +
                                 $"Clips: {c.Clips}, {c.ClipTime:0.00}s lost\nGCDs: {c.Gcds}   est. GCD {c.GcdEstimate:0.00}s\nClick for every skill");
            ImGui.Dummy(new Vector2(0, 1));
        }
        if(rows.Count == 0) ImGui.TextDisabled("No GCDs yet.");
    }

    private static void OpenAnalysis(Pull pull, List<Pull> pulls)
    {
        try
        {
            var path = Report.Write(pull, pulls);
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(path) { UseShellExecute = true });
        }
        catch(Exception ex) { ECommons.DalamudServices.Svc.Log.Error(ex, "Tally: analysis page"); }
    }

    public string PullLabel(Pull p, List<Pull> pulls, bool current)
    {
        var idx = pulls.IndexOf(p) + 1;
        var label = $"Pull {idx}  {p.Start:HH:mm}  {FormatTime(p.Seconds)}  {p.ZoneName}{(p.Live ? "  (live)" : "")}";
        return current ? $"Current: {label}" : label;
    }

    // ------------------------------------------------------------------ helpers

    public static string N(double v) => v >= 1_000_000 ? $"{v / 1_000_000:0.00}M" : v >= 10_000 ? $"{v / 1000:0.0}k" : $"{v:0}";
    public static string Pct(int part, int whole) => whole == 0 ? "-" : $"{100.0 * part / whole:0.0}%";
    public static string FormatTime(double s) => $"{(int)s / 60}:{(int)s % 60:00}";

    public static string JobAbbr(uint jobId) =>
        Svc.Data.GetExcelSheet<ClassJob>().GetRowOrDefault(jobId)?.Abbreviation.ToString() ?? "";

    public static Vector4 RoleColor(uint jobId) =>
        (Svc.Data.GetExcelSheet<ClassJob>().GetRowOrDefault(jobId)?.Role ?? 0) switch
        {
            1 => new Vector4(0.25f, 0.45f, 0.95f, 1f), // tank
            4 => new Vector4(0.25f, 0.8f, 0.35f, 1f),  // healer
            2 or 3 => new Vector4(0.85f, 0.25f, 0.25f, 1f), // dps
            _ => new Vector4(0.6f, 0.6f, 0.6f, 1f),
        };
}
