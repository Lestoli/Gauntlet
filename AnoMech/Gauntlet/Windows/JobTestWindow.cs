using System;
using System.Linq;
using System.Numerics;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;
using Gauntlet.Sim;

namespace Gauntlet.Windows;

// What the job damage test measured: every job's bot, the player's tries beside them, and the
// player's current try against the bot of the same job skill by skill and press by press.
public sealed class JobTestWindow : Window
{
    private static readonly Vector4 Good = new(0.45f, 0.9f, 0.5f, 1f), Off = new(1f, 0.5f, 0.35f, 1f);
    private byte shown;

    public JobTestWindow() : base("Job damage test##GauntletJobTest")
    {
        SizeConstraints = new WindowSizeConstraints { MinimumSize = new Vector2(420, 260), MaximumSize = new Vector2(1400, 1600) };
        Size = new Vector2(560, 620);
        SizeCondition = ImGuiCond.FirstUseEver;
        RespectCloseHotkey = false;
    }

    public override bool DrawConditions() => JobTest.Bots.Count > 0;

    public override void Draw()
    {
        var mine = JobTest.Mine;
        var seconds = JobTest.MineSeconds;
        if (mine.First < 0f) ImGui.TextUnformatted("Attack the dummy to start your try.");
        else if (JobTest.BotLog(mine.Job) is { } bot)
        {
            var me = mine.Over(seconds);
            var ready = JobTest.Now - bot.First >= seconds;
            var it = bot.Over(seconds);
            ImGui.TextUnformatted($"You on {JobTest.Abbreviation(mine.Job)}   {(int)seconds / 60}:{(int)seconds % 60:00}   {me.Expected:N0} dps   bot {(ready ? $"{it.Expected:N0}" : "not that far yet")}");
            if (ready && it.Expected > 0)
            {
                var off = (me.Expected / it.Expected - 1) * 100;
                ImGui.SameLine();
                ImGui.TextColored(Math.Abs(off) <= 3 ? Good : Off, $"{off:+0.0;-0.0}%");
            }
            ImGui.TextDisabled($"With average luck on critical and direct hits. As rolled: you {me.Dealt:N0}, bot {it.Dealt:N0}.");
        }
        ImGui.TextDisabled($"Stop for {JobTest.NewTryAfter:0} seconds to begin a new try. Everyone has only their own buffs, and no potion.");
        if (ImGui.Button("Copy results")) ImGui.SetClipboardText(JobTest.Report(false));
        if (!ImGui.BeginTabBar("##jobtesttabs")) return;
        if (ImGui.BeginTabItem("Every job")) { DrawJobs(); ImGui.EndTabItem(); }
        if (ImGui.BeginTabItem("You and the bot, by skill")) { DrawSkills(); ImGui.EndTabItem(); }
        if (ImGui.BeginTabItem("In order")) { DrawOrder(); ImGui.EndTabItem(); }
        if (ImGui.BeginTabItem("One bot")) { DrawBot(); ImGui.EndTabItem(); }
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

    private static void DrawJobs()
    {
        if (!Table("##jobtestjobs", "Job", "Bot dps", "As rolled", "Your try", "Bot, same length", "Difference")) return;
        foreach (var (log, over) in JobTest.Bots.Values.Where(b => b.First >= 0f).Select(b => (b, b.Over(JobTest.Now - b.First))).OrderByDescending(r => r.Item2.Expected))
        {
            ImGui.TableNextRow();
            Cell(JobTest.Abbreviation(log.Job));
            Cell($"{over.Expected:N0}");
            Cell($"{over.Dealt:N0}");
            if (!JobTest.Tried.TryGetValue(log.Job, out var t)) { Cell(""); Cell(""); Cell(""); continue; }
            Cell($"{t.Mine:N0} ({t.Seconds:0}s)");
            Cell($"{t.Bot:N0}");
            ImGui.TableNextColumn();
            var off = t.Bot > 0 ? (t.Mine / t.Bot - 1) * 100 : 0;
            ImGui.TextColored(Math.Abs(off) <= 3 ? Good : Off, $"{off:+0.0;-0.0}%");
        }
        ImGui.EndTable();
    }

    private static void DrawSkills()
    {
        var mine = JobTest.Mine;
        if (mine.First < 0f || JobTest.BotLog(mine.Job) is not { } bot) { ImGui.TextDisabled("Nothing to compare yet."); return; }
        var seconds = MathF.Max(1f, JobTest.MineSeconds);
        if (!Table("##jobtestskills", "Skill", "You", "Bot", "Your dps", "Bot dps", "Per use")) return;
        foreach (var r in JobTest.Compare(mine, bot, seconds))
        {
            ImGui.TableNextRow();
            Cell(r.Name);
            Cell(r.MyUses == 0 && r.Mine > 0 ? "" : r.MyUses.ToString());
            Cell(r.BotUses == 0 && r.Bot > 0 ? "" : r.BotUses.ToString());
            Cell(r.Mine > 0 ? $"{r.Mine:N0}" : "");
            Cell(r.Bot > 0 ? $"{r.Bot:N0}" : "");
            // The same button worth more or less in one hand than the other: a potency or a buff read wrong.
            ImGui.TableNextColumn();
            if (r.MyUses == 0 || r.BotUses == 0 || r.Mine <= 0 || r.Bot <= 0) continue;
            var off = (r.Mine / r.MyUses / (r.Bot / r.BotUses) - 1) * 100;
            ImGui.TextColored(Math.Abs(off) <= 5 ? Good : Off, $"{off:+0;-0;0}%");
        }
        ImGui.EndTable();
    }

    private static void DrawOrder()
    {
        var mine = JobTest.Mine;
        if (mine.First < 0f || JobTest.BotLog(mine.Job) is not { } bot) { ImGui.TextDisabled("Nothing to compare yet."); return; }
        var a = mine.Entries.Where(e => e.Press).ToList();
        var b = bot.Entries.Where(e => e.Press).ToList();
        if (!Table("##jobtestorder", "At", "You", "At", "Bot")) return;
        for (var i = 0; i < Math.Max(a.Count, Math.Min(b.Count, a.Count + 10)); i++)
        {
            ImGui.TableNextRow();
            Press(i < a.Count ? a[i] : null, mine.First);
            Press(i < b.Count ? b[i] : null, bot.First);
        }
        ImGui.EndTable();

        static void Press(JobTest.Entry? e, float from)
        {
            Cell(e is { } at ? $"{at.At - from:0.0}" : "");
            ImGui.TableNextColumn();
            if (e is not { } press) return;
            // Abilities woven between global cooldowns are set in.
            if (press.Gcd) ImGui.TextUnformatted(press.Name); else ImGui.TextDisabled("    " + press.Name);
        }
    }

    private void DrawBot()
    {
        if (shown == 0) shown = JobTest.Mine.Job != 0 ? JobTest.Mine.Job : JobTest.Jobs[0];
        ImGui.SetNextItemWidth(100);
        if (ImGui.BeginCombo("##jobtestbot", JobTest.Abbreviation(shown)))
        {
            foreach (var job in JobTest.Jobs)
                if (ImGui.Selectable(JobTest.Abbreviation(job), job == shown)) shown = job;
            ImGui.EndCombo();
        }
        if (JobTest.BotLog(shown) is not { } log || !Table("##jobtestone", "Skill", "Uses", "Dps", "Share")) return;
        var seconds = MathF.Max(1f, JobTest.Now - log.First);
        var total = Math.Max(1, log.Over(seconds).Expected);
        foreach (var (name, (uses, expected)) in log.BySkill(seconds).OrderByDescending(s => s.Value.Expected))
        {
            ImGui.TableNextRow();
            Cell(name);
            Cell(uses.ToString());
            Cell($"{expected / seconds:N0}");
            Cell($"{expected / seconds / total * 100:0.0}%");
        }
        ImGui.EndTable();
    }
}
