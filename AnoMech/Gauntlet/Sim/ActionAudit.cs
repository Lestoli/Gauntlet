using System;
using System.IO;
using System.Linq;
using System.Text;
using AnoMech;
using AnoMech.Core;

namespace Gauntlet.Sim;

// Every job's actions as Gauntlet reads them: the damage, the healing and the cooldown each one is
// given, and the tooltip it was read from. Written to a file so wrong ones can be found and fixed.
public static class ActionAudit
{
    // True when the category names this job and at most two others (its base class, a sibling).
    private static bool OnlyFor(Lumina.Excel.Sheets.ClassJobCategory category, string abbreviation)
    {
        var mine = false;
        var named = 0;
        foreach (var property in typeof(Lumina.Excel.Sheets.ClassJobCategory).GetProperties())
        {
            if (property.PropertyType != typeof(bool) || property.Name.Length != 3 || property.GetValue(category) is not true) continue;
            named++;
            if (property.Name.Equals(abbreviation, StringComparison.OrdinalIgnoreCase)) mine = true;
        }
        return mine && named <= 3;
    }

    public static string Write()
    {
        try
        {
            if (DiagnosticLog.LogDirectory is not { } dir) return "Logging to disk is off.";
            var actions = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>();
            var jobs = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.ClassJob>();
            if (actions == null || jobs == null) return "No game data.";
            var text = new StringBuilder();
            var count = 0;
            foreach (var job in jobs.Where(j => j.RowId is > 0 and <= 42 && j.JobIndex > 0))
            {
                text.AppendLine($"== {job.Abbreviation.ExtractText()} ({job.RowId})");
                var abbreviation = job.Abbreviation.ExtractText();
                var parent = job.ClassJobParent.RowId;
                // The job's own buttons, then (marked *) what those buttons turn into: actions the
                // game files under this job alone without putting them on the hotbar list.
                bool Listed(Lumina.Excel.Sheets.Action a) => a.IsPlayerAction && a.ClassJobLevel is > 0 and <= 100
                    && (a.ClassJob.RowId == job.RowId || a.ClassJob.RowId == parent);
                bool Hidden(Lumina.Excel.Sheets.Action a)
                {
                    if (a.IsPlayerAction || a.Name.ExtractText().Length == 0 || a.Icon == 0) return false;
                    if (a.ClassJob.RowId == job.RowId || parent != 0 && a.ClassJob.RowId == parent && a.ClassJob.RowId != 0) return true;
                    return a.ClassJobCategory.ValueNullable is { } category && OnlyFor(category, abbreviation);
                }
                foreach (var a in actions.Where(a => !a.IsPvP && (Listed(a) || Hidden(a))).OrderBy(a => a.IsPlayerAction ? 0 : 1).ThenBy(a => a.ClassJobLevel))
                {
                    var tipRaw = TrainingBoss.Tooltip(a.RowId);
                    if (!a.IsPlayerAction && tipRaw.Length == 0) continue;
                    count++;
                    var tip = tipRaw.Replace("\r", " ").Replace("\n", " ");
                    text.AppendLine($"{a.RowId}\t{(a.IsPlayerAction ? "" : "*")}{a.Name.ExtractText()}\tL{a.ClassJobLevel}\t{GauntletCore.Training.Describe(a.RowId)}\t{PlayerKit.Describe(a.RowId)}\t{tip}");
                }
            }
            var path = Path.Combine(dir, "audit-actions.log");
            File.WriteAllText(path, text.ToString());
            return $"Wrote {count} actions.";
        }
        catch (Exception e) { return "Failed: " + e.Message; }
    }
}
