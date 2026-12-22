using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using AnoMech;
using AnoMech.Core.Native.Interfaces;

namespace Gauntlet.Sim;

// The job damage test: one bot of every job on a dummy, and the player's own job measured against the
// bot of the same job. Everyone's damage counts only the buffs they put up themselves, so a number is
// the job and its rotation and nothing else.
public static class JobTest
{
    public const string ScriptName = "jobtest";

    // Tanks, melee, ranged, casters, healers.
    public static readonly byte[] Jobs = [19, 21, 32, 37, 20, 22, 30, 34, 39, 41, 23, 31, 38, 25, 27, 35, 42, 24, 28, 33, 40];

    // One press, or one hit: what it did, and what it would do with exactly average luck.
    public readonly record struct Entry(float At, string Name, float Amount, float Expected, bool Press, bool Gcd);

    public sealed class Log
    {
        public byte Job;
        public readonly List<Entry> Entries = [];
        public float First = -1f, LastPress = -1f;

        public void Add(Entry e)
        {
            // A log writes some buttons twice, once for the press and once for what it sets off (a dance's finish).
            if (e.Press && Entries.FindLast(x => x.Press) is { Name: not null } last && last.Name == e.Name && e.At - last.At < 0.35f) return;
            if (First < 0f) First = e.At;
            if (e.Press) LastPress = e.At;
            Entries.Add(e);
        }

        // Its first `seconds` seconds, in damage a second.
        public (double Dealt, double Expected) Over(float seconds)
        {
            double dealt = 0, expected = 0;
            foreach (var e in Entries)
            {
                if (e.Press || e.At - First > seconds) continue;
                dealt += e.Amount;
                expected += e.Expected;
            }
            var over = Math.Max(1f, seconds);
            return (dealt / over, expected / over);
        }

        public Dictionary<string, (int Uses, double Expected)> BySkill(float seconds)
        {
            var found = new Dictionary<string, (int Uses, double Expected)>(StringComparer.OrdinalIgnoreCase);
            foreach (var e in Entries)
            {
                if (e.At - First > seconds) continue;
                var (uses, expected) = found.GetValueOrDefault(e.Name);
                found[e.Name] = (uses + (e.Press ? 1 : 0), expected + e.Expected);
            }
            return found;
        }
    }

    public static bool Active { get; private set; }
    public static float Now { get; private set; }
    // Bots, by job; and the player's current try.
    public static readonly Dictionary<byte, Log> Bots = new();
    public static Log Mine { get; private set; } = new();
    // The player's latest try on each job since the plugin loaded, against the bot over the same length.
    public static readonly Dictionary<byte, (float Seconds, double Mine, double Bot)> Tried = new();
    // A break this long ends a try; the next press starts a new one.
    public const float NewTryAfter = 15f;

    public static bool Selected => GauntletCore.Store.Selected?.Script.Equals(ScriptName, StringComparison.OrdinalIgnoreCase) == true;

    public static void Begin()
    {
        Active = true;
        Now = 0f;
        Bots.Clear();
        foreach (var job in Jobs) Bots[job] = new Log { Job = job };
        Mine = new Log();
    }

    public static void End() => Active = false;

    public static void Tick(float delta)
    {
        if (!Active) return;
        Now += delta;
        if (MineSeconds >= 20f && BotLog(Mine.Job) is { } bot && Now - bot.First >= MineSeconds)
            Tried[Mine.Job] = (MineSeconds, Mine.Over(MineSeconds).Expected, bot.Over(MineSeconds).Expected);
    }

    // How long the player's try has gone on: to now, or to a global cooldown after the last press.
    public static float MineSeconds => Mine.First < 0f ? 0f : MathF.Min(Now, MathF.Max(Mine.LastPress, Mine.First) + 2.5f) - Mine.First;

    public static Log? BotLog(byte job) => Bots.TryGetValue(job, out var log) && log.First >= 0f ? log : null;

    public static void BotPress(byte job, uint action) { if (Active && Bots.TryGetValue(job, out var log)) log.Add(Press(action)); }
    public static void BotHit(byte job, string name, double amount, double expected)
    {
        if (Active && Bots.TryGetValue(job, out var log)) log.Add(new Entry(Now, name, (float)amount, (float)expected, false, false));
    }

    private static Entry Press(uint action)
        => new(Now, Natives.Data.ActionName(action), 0f, 0f, true, Natives.Data.Action(action) is { ActionCategory: 2 or 3 });

    public static void MyPress(uint action, byte job)
    {
        if (!Active || job == 0 || action is 7 or 8) return;
        if (Mine.Job != job || Mine.LastPress >= 0f && Now - Mine.LastPress > NewTryAfter) Mine = new Log { Job = job };
        // A try starts with an action that is part of the damage, not a sprint or a stance.
        if (Mine.First < 0f && GauntletCore.Training.BotPotency(action, job) <= 0 && TrainingBoss.BuffsOf(action).Count == 0) return;
        Mine.Add(Press(action));
    }

    public static void MyHit(string name, double amount, double expected)
    {
        // A hit with no try under way (auto-attacks walking up, a tick after the last try ended).
        if (!Active || Mine.First < 0f || Now - Mine.LastPress > NewTryAfter) return;
        Mine.Add(new Entry(Now, name, (float)amount, (float)expected, false, false));
    }

    public static string Abbreviation(byte job)
        => job switch
        {
            19 => "PLD", 20 => "MNK", 21 => "WAR", 22 => "DRG", 23 => "BRD", 24 => "WHM", 25 => "BLM", 27 => "SMN", 28 => "SCH", 30 => "NIN", 31 => "MCH",
            32 => "DRK", 33 => "AST", 34 => "SAM", 35 => "RDM", 37 => "GNB", 38 => "DNC", 39 => "RPR", 40 => "SGE", 41 => "VPR", 42 => "PCT", _ => $"job {job}",
        };

    // Every skill of the player's try beside the bot's, over the same stretch.
    public static List<(string Name, int MyUses, int BotUses, double Mine, double Bot)> Compare(Log mine, Log bot, float seconds)
    {
        var a = mine.BySkill(seconds);
        var b = bot.BySkill(seconds);
        return a.Keys.Union(b.Keys, StringComparer.OrdinalIgnoreCase)
            .Select(name => (name, a.GetValueOrDefault(name).Uses, b.GetValueOrDefault(name).Uses, a.GetValueOrDefault(name).Expected / seconds, b.GetValueOrDefault(name).Expected / seconds))
            .OrderByDescending(r => Math.Max(r.Item4, r.Item5)).ThenByDescending(r => r.Item3).ToList();
    }

    // The whole test as text, to paste elsewhere.
    public static string Report(bool skills)
    {
        var text = new StringBuilder();
        text.AppendLine("Job  bot dps  bot dps (average luck)  seconds");
        foreach (var log in Bots.Values.Where(b => b.First >= 0f).OrderByDescending(b => b.Over(Now - b.First).Expected))
        {
            var seconds = Now - log.First;
            var (dealt, expected) = log.Over(seconds);
            text.AppendLine($"{Abbreviation(log.Job)}  {dealt:0}  {expected:0}  {seconds:0}");
        }
        foreach (var (job, t) in Tried)
            text.AppendLine($"You on {Abbreviation(job)}: {t.Mine:0} against the bot's {t.Bot:0} over {t.Seconds:0}s ({(t.Bot > 0 ? (t.Mine / t.Bot - 1) * 100 : 0):+0.0;-0.0}%)");
        if (Mine.First >= 0f && BotLog(Mine.Job) is { } bot)
        {
            var seconds = MathF.Max(1f, MineSeconds);
            text.AppendLine($"{Abbreviation(Mine.Job)} by skill over {seconds:0}s: skill, your uses, bot uses, your dps, bot dps");
            foreach (var r in Compare(Mine, bot, seconds)) text.AppendLine($"{r.Name}  {r.MyUses}  {r.BotUses}  {r.Mine:0}  {r.Bot:0}");
            text.AppendLine("Your presses: " + string.Join(", ", Mine.Entries.Where(e => e.Press).Select(e => $"{e.At - Mine.First:0.0} {e.Name}")));
        }
        if (skills)
            foreach (var log in Bots.Values.Where(b => b.First >= 0f))
            {
                var seconds = MathF.Max(1f, Now - log.First);
                text.AppendLine($"{Abbreviation(log.Job)}: " + string.Join("; ", log.BySkill(seconds).OrderByDescending(s => s.Value.Expected)
                    .Select(s => $"{s.Key} x{s.Value.Uses} {s.Value.Expected / seconds:0}")));
            }
        return text.ToString();
    }
}
