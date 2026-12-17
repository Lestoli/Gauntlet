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
                foreach (var a in actions.Where(a => a.IsPlayerAction && !a.IsPvP && a.ClassJobLevel is > 0 and <= 100
                    && (a.ClassJob.RowId == job.RowId || a.ClassJob.RowId == job.ClassJobParent.RowId)).OrderBy(a => a.ClassJobLevel))
                {
                    count++;
                    var tip = TrainingBoss.Tooltip(a.RowId).Replace("\r", " ").Replace("\n", " ");
                    text.AppendLine($"{a.RowId}\t{a.Name.ExtractText()}\tL{a.ClassJobLevel}\t{GauntletCore.Training.Describe(a.RowId)}\t{PlayerKit.Describe(a.RowId)}\t{tip}");
                }
            }
            var path = Path.Combine(dir, "audit-actions.log");
            File.WriteAllText(path, text.ToString());
            return $"Wrote {count} actions.";
        }
        catch (Exception e) { return "Failed: " + e.Message; }
    }
}
