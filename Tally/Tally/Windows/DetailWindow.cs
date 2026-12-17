using System;
using System.Linq;
using System.Numerics;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;
using ECommons.ImGuiMethods;

namespace Tally.Windows;

/// <summary>
/// One player in one pull: every skill (damage or healing), or everything they took, attack by
/// attack, down to each hit with the statuses (mitigations, shields, vulnerabilities) they had.
/// </summary>
public sealed class DetailWindow : Window
{
    private enum View { Damage, Healing, Taken, Gcd }

    private static readonly Vector4 BuffCol = new(0.45f, 0.85f, 0.5f, 1f);
    private static readonly Vector4 DebuffCol = new(1f, 0.45f, 0.4f, 1f);

    private readonly Plugin plugin;
    private int pullNumber;
    private uint entityId;
    private View view;
    private bool sortByName;
    private uint selectedAttack;

    public DetailWindow(Plugin plugin) : base("Tally - player###TallyDetail")
    {
        this.plugin = plugin;
        Size = new Vector2(680, 480);
        SizeCondition = ImGuiCond.FirstUseEver;
        SizeConstraints = new WindowSizeConstraints { MinimumSize = new Vector2(440, 220), MaximumSize = new Vector2(3000, 3000) };
    }

    public void Show(Pull pull, uint entity)
    {
        pullNumber = pull.Number;
        entityId = entity;
        view = plugin.Config.Mode switch { MeterMode.Hps => View.Healing, MeterMode.Taken => View.Taken, MeterMode.Uptime => View.Gcd, _ => View.Damage };
        selectedAttack = 0;
        IsOpen = true;
    }

    public override void PreDraw() => Theme.Push();
    public override void PostDraw() => Theme.Pop();

    public override void Draw()
    {
        var pulls = plugin.Encounters.Pulls;
        var pull = pulls.FirstOrDefault(p => p.Number == pullNumber);
        if(pull == null || !pull.Combatants.TryGetValue(entityId, out var c))
        {
            ImGui.TextDisabled("That pull is no longer kept.");
            return;
        }

        WindowName = $"Tally - {c.Name}###TallyDetail";
        ImGui.TextColored(MeterWindow.RoleColor(c.JobId), $"{MeterWindow.JobAbbr(c.JobId)}  {c.Name}");
        ImGui.SameLine();
        ImGui.TextDisabled($"  {plugin.Meter.PullLabel(pull, pulls, false)}");

        ImGui.TextUnformatted($"DPS {MeterWindow.N(c.Damage / pull.Seconds)}   HPS {MeterWindow.N(c.Healing / pull.Seconds)}   " +
                              $"taken {MeterWindow.N(c.DamageTaken)}   crit {MeterWindow.Pct(c.Crits, c.Hits)}   DH {MeterWindow.Pct(c.DirectHits, c.Hits)}");
        if(c.Gcds > 0)
            ImGui.TextUnformatted($"GCD uptime {c.UptimePct:0.0}%   clips {c.Clips} ({c.ClipTime:0.00}s)   idle {c.Idle:0.0}s of {c.Eligible:0}s   est. GCD {c.GcdEstimate:0.00}s");

        if(ImGui.RadioButton("Damage", view == View.Damage)) view = View.Damage;
        ImGui.SameLine();
        if(ImGui.RadioButton("Healing", view == View.Healing)) view = View.Healing;
        ImGui.SameLine();
        if(ImGui.RadioButton("Damage taken", view == View.Taken)) view = View.Taken;
        ImGui.SameLine();
        if(ImGui.RadioButton("GCD clips", view == View.Gcd)) view = View.Gcd;
        ImGui.SameLine();
        ImGui.Checkbox("Sort by name", ref sortByName);
        ImGui.SameLine();
        ImGui.SetNextItemWidth(170);
        if(ImGui.BeginCombo("##who", c.Name))
        {
            foreach(var other in pull.Combatants.Values.OrderByDescending(o => o.Damage))
                if(ImGui.Selectable($"{MeterWindow.JobAbbr(other.JobId)}  {other.Name}##{other.EntityId}", other.EntityId == entityId))
                {
                    entityId = other.EntityId;
                    selectedAttack = 0;
                }
            ImGui.EndCombo();
        }

        if(view == View.Taken) DrawTaken(pull, c);
        else if(view == View.Gcd) DrawGcd(pull, c);
        else DrawSkills(pull, c, view == View.Healing);
    }

    // ------------------------------------------------------------------ GCD clips

    private bool showIdle = true;

    private static string Fmt(double s) => $"{(int)s / 60}:{s % 60:00.0}";

    private static void ActionIcon(uint actionId, float size)
    {
        var row = ECommons.DalamudServices.Svc.Data.GetExcelSheet<Lumina.Excel.Sheets.Action>().GetRowOrDefault(actionId);
        if(row != null && ThreadLoadImageHandler.TryGetIconTextureWrap(row.Value.Icon, false, out var tex))
        {
            ImGui.Image(tex.Handle, new Vector2(size, size));
            if(ImGui.IsItemHovered()) ImGui.SetTooltip(row.Value.Name.ToString());
        }
        else ImGui.TextDisabled(actionId == 0 ? "start" : $"#{actionId}");
    }

    /// <summary>A strip across the whole pull with a mark per clip/gap, then the list.</summary>
    private void DrawGcd(Pull pull, Combatant c)
    {
        var gaps = c.Gaps.Where(g => g.IsClip || showIdle).ToList();
        ImGui.Checkbox("Include longer gaps (over 2.5s: moving, downtime you could have used...)", ref showIdle);

        // Timeline strip
        var dl = ImGui.GetWindowDrawList();
        var w = ImGui.GetContentRegionAvail().X;
        const float h = 34f;
        var p0 = ImGui.GetCursorScreenPos();
        ImGui.Dummy(new Vector2(w, h + 14));
        dl.AddRectFilled(p0, p0 + new Vector2(w, h), ImGui.GetColorU32(Theme.Track), 6f);
        var len = Math.Max(1, pull.Seconds);
        for(var m = 60; m < len; m += 60)
        {
            var x = p0.X + (float)(m / len) * w;
            dl.AddLine(new Vector2(x, p0.Y), new Vector2(x, p0.Y + h), ImGui.GetColorU32(new Vector4(1, 1, 1, 0.08f)));
            dl.AddText(new Vector2(x - 8, p0.Y + h + 1), ImGui.GetColorU32(Theme.Dim), $"{m / 60}m");
        }
        GcdGap? hovered = null;
        var mouse = ImGui.GetMousePos();
        foreach(var g in gaps)
        {
            var x = p0.X + (float)(g.At / len) * w;
            var bh = Math.Clamp((float)(g.Lost / (g.IsClip ? 1.0 : 5.0)), 0.15f, 1f) * (h - 4);
            var col = g.IsClip ? new Vector4(1f, 0.55f, 0.3f, 0.95f) : new Vector4(0.6f, 0.6f, 0.7f, 0.7f);
            var bw = Math.Max(2f, (float)(g.Lost / len) * w);
            var a = new Vector2(x, p0.Y + h - 2 - bh);
            var b = new Vector2(x + bw, p0.Y + h - 2);
            dl.AddRectFilled(a, b, ImGui.GetColorU32(col), 1f);
            if(mouse.X >= a.X - 2 && mouse.X <= b.X + 2 && mouse.Y >= p0.Y && mouse.Y <= p0.Y + h) hovered = g;
        }
        if(hovered != null)
            ImGui.SetTooltip($"{Fmt(hovered.At)}  {(hovered.IsClip ? "clip" : "gap")} {hovered.Lost:0.00}s\n" +
                             $"{Name(hovered.FromAction)} -> {Name(hovered.ToAction)}" +
                             (hovered.Weaves.Count > 0 ? $"\nwoven: {string.Join(", ", hovered.Weaves.Select(Name))}" : ""));

        if(gaps.Count == 0) { ImGui.TextDisabled("No clips. Clean."); return; }

        var flags = ImGuiTableFlags.RowBg | ImGuiTableFlags.ScrollY | ImGuiTableFlags.BordersInnerV;
        if(!ImGui.BeginTable("##gaps", 5, flags, ImGui.GetContentRegionAvail())) return;
        ImGui.TableSetupScrollFreeze(0, 1);
        ImGui.TableSetupColumn("When", ImGuiTableColumnFlags.WidthFixed, 60);
        ImGui.TableSetupColumn("Lost", ImGuiTableColumnFlags.WidthFixed, 60);
        ImGui.TableSetupColumn("After GCD", ImGuiTableColumnFlags.WidthStretch);
        ImGui.TableSetupColumn("Woven in between", ImGuiTableColumnFlags.WidthStretch);
        ImGui.TableSetupColumn("Next GCD", ImGuiTableColumnFlags.WidthStretch);
        ImGui.TableHeadersRow();
        var icon = ImGui.GetTextLineHeight() + 4;
        foreach(var g in gaps)
        {
            ImGui.TableNextRow();
            ImGui.TableNextColumn(); ImGui.TextUnformatted(Fmt(g.At));
            ImGui.TableNextColumn();
            ImGui.TextColored(g.IsClip ? new Vector4(1f, 0.6f, 0.35f, 1f) : Theme.Dim, $"{g.Lost:0.00}s");
            if(ImGui.IsItemHovered()) ImGui.SetTooltip(g.IsClip ? "Clip: the GCD sat ready this long before the next one" : "Longer gap (over 2.5s)");
            ImGui.TableNextColumn(); ActionIcon(g.FromAction, icon); ImGui.SameLine(); ImGui.TextUnformatted(Name(g.FromAction));
            ImGui.TableNextColumn();
            if(g.Weaves.Count == 0) ImGui.TextDisabled("-");
            for(var i = 0; i < g.Weaves.Count; i++)
            {
                if(i > 0) ImGui.SameLine(0, 2);
                ActionIcon(g.Weaves[i], icon);
            }
            ImGui.TableNextColumn(); ActionIcon(g.ToAction, icon); ImGui.SameLine(); ImGui.TextUnformatted(Name(g.ToAction));
        }
        ImGui.EndTable();
    }

    private static string Name(uint actionId) =>
        actionId == 0 ? "(start)" : ECommons.DalamudServices.Svc.Data.GetExcelSheet<Lumina.Excel.Sheets.Action>().GetRowOrDefault(actionId)?.Name.ToString() ?? $"#{actionId}";

    // ------------------------------------------------------------------ skills

    private void DrawSkills(Pull pull, Combatant c, bool healing)
    {
        var total = healing ? c.Healing : c.Damage;
        var skills = c.Skills.Values.Where(s => healing ? s.Healing > 0 : s.Damage > 0);
        skills = sortByName ? skills.OrderBy(s => s.Name) : skills.OrderByDescending(s => healing ? s.Healing : s.Damage);

        var flags = ImGuiTableFlags.RowBg | ImGuiTableFlags.ScrollY | ImGuiTableFlags.BordersInnerV | ImGuiTableFlags.Resizable;
        var cols = healing ? 7 : 9;
        if(!ImGui.BeginTable("##skills", cols, flags, ImGui.GetContentRegionAvail())) return;
        ImGui.TableSetupScrollFreeze(0, 1);
        ImGui.TableSetupColumn("", ImGuiTableColumnFlags.WidthFixed, 22);
        ImGui.TableSetupColumn("Skill", ImGuiTableColumnFlags.WidthStretch);
        ImGui.TableSetupColumn(healing ? "Healing" : "Damage", ImGuiTableColumnFlags.WidthFixed, 80);
        ImGui.TableSetupColumn("%", ImGuiTableColumnFlags.WidthFixed, 50);
        ImGui.TableSetupColumn(healing ? "HPS" : "DPS", ImGuiTableColumnFlags.WidthFixed, 60);
        ImGui.TableSetupColumn(healing ? "Heals" : "Hits", ImGuiTableColumnFlags.WidthFixed, 45);
        ImGui.TableSetupColumn("Crit", ImGuiTableColumnFlags.WidthFixed, 50);
        if(!healing)
        {
            ImGui.TableSetupColumn("DH", ImGuiTableColumnFlags.WidthFixed, 50);
            ImGui.TableSetupColumn("Avg / Max", ImGuiTableColumnFlags.WidthFixed, 110);
        }
        ImGui.TableHeadersRow();

        foreach(var s in skills)
        {
            ImGui.TableNextRow();
            ImGui.TableNextColumn();
            Icon(s.Icon);
            var amount = healing ? s.Healing : s.Damage;
            var count = healing ? s.Heals : s.Hits;
            ImGui.TableNextColumn(); ImGui.TextUnformatted(s.Name);
            ImGui.TableNextColumn(); ImGui.TextUnformatted(MeterWindow.N(amount));
            ImGui.TableNextColumn(); ImGui.TextUnformatted(total > 0 ? $"{100.0 * amount / total:0.0}%" : "");
            ImGui.TableNextColumn(); ImGui.TextUnformatted(MeterWindow.N(amount / pull.Seconds));
            ImGui.TableNextColumn(); ImGui.TextUnformatted(count.ToString());
            ImGui.TableNextColumn();
            if(s.IsTick) ImGui.TextDisabled("-");
            else ImGui.TextUnformatted(MeterWindow.Pct(healing ? s.HealCrits : s.Crits, count));
            if(!healing)
            {
                ImGui.TableNextColumn();
                if(s.IsTick) ImGui.TextDisabled("-");
                else ImGui.TextUnformatted(MeterWindow.Pct(s.DirectHits, s.Hits));
                ImGui.TableNextColumn();
                ImGui.TextUnformatted(s.Hits > 0 ? $"{MeterWindow.N((double)s.Damage / s.Hits)} / {MeterWindow.N(s.MaxHit)}" : "");
            }
        }
        ImGui.EndTable();
    }

    // ------------------------------------------------------------------ damage taken

    private void DrawTaken(Pull pull, Combatant c)
    {
        var total = c.DamageTaken;
        if(total == 0)
        {
            ImGui.TextDisabled("No damage taken this pull.");
            return;
        }

        var avail = ImGui.GetContentRegionAvail();
        var topHeight = selectedAttack != 0 ? avail.Y * 0.42f : avail.Y;

        var attacks = c.Taken.Values.AsEnumerable();
        attacks = sortByName ? attacks.OrderBy(t => t.Name) : attacks.OrderByDescending(t => t.Damage);

        var flags = ImGuiTableFlags.RowBg | ImGuiTableFlags.ScrollY | ImGuiTableFlags.BordersInnerV | ImGuiTableFlags.Resizable;
        if(ImGui.BeginTable("##taken", 7, flags, new Vector2(avail.X, topHeight)))
        {
            ImGui.TableSetupScrollFreeze(0, 1);
            ImGui.TableSetupColumn("", ImGuiTableColumnFlags.WidthFixed, 22);
            ImGui.TableSetupColumn("Attack (click for every hit)", ImGuiTableColumnFlags.WidthStretch);
            ImGui.TableSetupColumn("Taken", ImGuiTableColumnFlags.WidthFixed, 80);
            ImGui.TableSetupColumn("%", ImGuiTableColumnFlags.WidthFixed, 50);
            ImGui.TableSetupColumn("Hits", ImGuiTableColumnFlags.WidthFixed, 45);
            ImGui.TableSetupColumn("Avg", ImGuiTableColumnFlags.WidthFixed, 65);
            ImGui.TableSetupColumn("Max", ImGuiTableColumnFlags.WidthFixed, 65);
            ImGui.TableHeadersRow();

            foreach(var t in attacks)
            {
                ImGui.TableNextRow();
                ImGui.TableNextColumn();
                Icon(t.Icon);
                ImGui.TableNextColumn();
                if(ImGui.Selectable($"{t.Name}##atk{t.Key}", selectedAttack == t.Key, ImGuiSelectableFlags.SpanAllColumns))
                    selectedAttack = selectedAttack == t.Key ? 0 : t.Key;
                ImGui.TableNextColumn(); ImGui.TextUnformatted(MeterWindow.N(t.Damage));
                ImGui.TableNextColumn(); ImGui.TextUnformatted($"{100.0 * t.Damage / total:0.0}%");
                ImGui.TableNextColumn(); ImGui.TextUnformatted(t.Hits.ToString());
                ImGui.TableNextColumn(); ImGui.TextUnformatted(MeterWindow.N((double)t.Damage / Math.Max(1, t.Hits)));
                ImGui.TableNextColumn(); ImGui.TextUnformatted(MeterWindow.N(t.MaxHit));
            }
            ImGui.EndTable();
        }

        if(selectedAttack == 0 || !c.Taken.TryGetValue(selectedAttack, out var sel)) return;

        ImGui.Separator();
        ImGui.TextUnformatted($"{sel.Name}: every hit, with what {c.Name} had on at the time");
        ImGui.SameLine();
        ImGui.TextDisabled("(hover an icon for its name; red underline = debuff)");

        if(!ImGui.BeginTable("##hits", 4, flags, ImGui.GetContentRegionAvail())) return;
        ImGui.TableSetupScrollFreeze(0, 1);
        ImGui.TableSetupColumn("Time", ImGuiTableColumnFlags.WidthFixed, 50);
        ImGui.TableSetupColumn("Damage", ImGuiTableColumnFlags.WidthFixed, 90);
        ImGui.TableSetupColumn("From", ImGuiTableColumnFlags.WidthFixed, 120);
        ImGui.TableSetupColumn("Statuses at the time", ImGuiTableColumnFlags.WidthStretch);
        ImGui.TableHeadersRow();

        var line = ImGui.GetTextLineHeight();
        foreach(var h in sel.Log)
        {
            ImGui.TableNextRow();
            ImGui.TableNextColumn(); ImGui.TextUnformatted(MeterWindow.FormatTime(h.PullTime));
            ImGui.TableNextColumn();
            var tags = (h.Crit ? " crit" : "") + (h.Blocked ? " block" : "") + (h.Parried ? " parry" : "");
            ImGui.TextUnformatted(MeterWindow.N(h.Amount) + tags);
            ImGui.TableNextColumn(); ImGui.TextUnformatted(h.Source);
            ImGui.TableNextColumn();

            // Debuffs first (vulnerabilities matter most), then buffs. Icons only; hover for the name.
            var first = true;
            var iconH = line * 1.4f;
            foreach(var st in h.Statuses.OrderBy(x => x.Buff))
            {
                if(!first)
                {
                    ImGui.SameLine(0, 2);
                    if(ImGui.GetContentRegionAvail().X < iconH) ImGui.NewLine();
                }
                first = false;
                StatusIcon(st, iconH);
            }
            if(first) ImGui.TextDisabled("(none)");
        }
        ImGui.EndTable();
        if(sel.Log.Count < sel.Hits) ImGui.TextDisabled($"Showing the first {sel.Log.Count} of {sel.Hits} hits.");
    }

    /// <summary>A status icon with its stack count drawn on it, a red underline for debuffs, and the name on hover.</summary>
    private static void StatusIcon(StatusSnap st, float height)
    {
        if(st.Icon != 0 && ThreadLoadImageHandler.TryGetIconTextureWrap(st.Icon, false, out var tex))
            ImGui.Image(tex.Handle, new Vector2(height * tex.Width / Math.Max(1, tex.Height), height));
        else
            ImGui.Button(st.Name.Length > 0 ? st.Name[..1] : "?", new Vector2(height * 0.75f, height));

        var min = ImGui.GetItemRectMin();
        var max = ImGui.GetItemRectMax();
        var dl = ImGui.GetWindowDrawList();
        if(!st.Buff)
            dl.AddRectFilled(new Vector2(min.X, max.Y - 2), max, ImGui.GetColorU32(DebuffCol));
        if(st.Stacks > 1)
        {
            var txt = st.Stacks.ToString();
            var sz = ImGui.CalcTextSize(txt);
            var pos = new Vector2(max.X - sz.X - 1, max.Y - sz.Y - 2);
            dl.AddText(pos + new Vector2(1, 1), ImGui.GetColorU32(new Vector4(0, 0, 0, 1)), txt);
            dl.AddText(pos, ImGui.GetColorU32(new Vector4(1, 1, 1, 1)), txt);
        }
        if(ImGui.IsItemHovered())
            ImGui.SetTooltip(st.Stacks > 1 ? $"{st.Name} x{st.Stacks}" : st.Name);
    }

    private static void Icon(uint icon, float size = 0)
    {
        if(size <= 0) size = ImGui.GetTextLineHeight();
        if(icon != 0 && ThreadLoadImageHandler.TryGetIconTextureWrap(icon, false, out var tex))
            ImGui.Image(tex.Handle, new Vector2(size * tex.Width / Math.Max(1, tex.Height), size));
        else
            ImGui.Dummy(new Vector2(size, size));
    }
}
