using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using System.Text.RegularExpressions;
using AnoMech;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;

namespace Gauntlet.Sim;

// The statuses an action puts on people, shown where the game shows them: a raid buff on everyone it
// reaches (the party list included), a debuff or damage over time on the boss, a job's own buff on its
// user. Read from the action's tooltip and the Status sheet, so every job's work the same way.
public static class StatusShow
{
    private enum Scope { Self, Party, Target, Enemy }
    private sealed record Given(ushort Id, float Seconds, Scope Scope);

    private static readonly Dictionary<uint, List<Given>> cache = new();
    private static Dictionary<string, (ushort Id, bool Harmful)>? byName;

    private static readonly Regex Named = new(
        @"(?:Grants|grants|Additional Effect:|Inflicts|inflicts|applies|Applies)\s+(?:the effect of |a stack of |target with |self with |party members with )?([A-Z][A-Za-z'\-]+(?: [A-Z][A-Za-z'\-]+| of [A-Z][A-Za-z'\-]+){0,3})",
        RegexOptions.Compiled);
    private static readonly Regex Duration = new(@"Duration:\s*(\d+)s", RegexOptions.Compiled);
    private static readonly HashSet<string> Generic = new(StringComparer.OrdinalIgnoreCase) { "Regen", "Poison", "Bleeding", "Damage over Time", "Healing over Time" };
    private static readonly string[] OverTime = ["over time", "Regen", "Poison", "Bleeding"];

    private static Dictionary<string, (ushort Id, bool Harmful)> Statuses()
    {
        if (byName != null) return byName;
        byName = new(StringComparer.OrdinalIgnoreCase);
        try
        {
            foreach (var row in Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>())
            {
                if (row.Icon == 0 || row.RowId is 0 or > ushort.MaxValue) continue;
                var name = row.Name.ExtractText();
                if (name.Length < 3 || byName.ContainsKey(name)) continue;
                byName[name] = ((ushort)row.RowId, row.StatusCategory == 2);
            }
        }
        catch (Exception) { }
        return byName;
    }

    private static List<Given> Of(uint actionId)
    {
        if (cache.TryGetValue(actionId, out var known)) return known;
        var found = new List<Given>();
        try
        {
            var text = TrainingBoss.Tooltip(actionId);
            var action = Natives.Data.Action(actionId);
            var actionName = Natives.Data.ActionName(actionId);
            var names = Statuses();
            var seen = new HashSet<ushort>();
            void Add(string name, int at)
            {
                // Words the tooltips use for a kind of effect, not the status they mean (Medica III's
                // regen is its own "Medica III" status; "Regen" is a white mage spell's).
                if (Generic.Contains(name.Trim())) return;
                if (!names.TryGetValue(name.Trim(), out var status)) return;
                // Several statuses share a name, old ones first (Reprisal's 753, with its old icon): the one the
                // simulator's own table gives for this action is the one in use.
                if (AnoMech.Core.UserActions.JobActions.StatusesOf(actionId).FirstOrDefault(id => Natives.Data.StatusName(id).Equals(name.Trim(), StringComparison.OrdinalIgnoreCase)) is var current and not 0)
                    status = (current, status.Harmful);
                if (!seen.Add(status.Id)) return;
                var around = text[Math.Max(0, at - 140)..Math.Min(text.Length, at + 80)];
                var seconds = Duration.Match(text, Math.Min(at, text.Length)) is { Success: true } d ? float.Parse(d.Groups[1].Value) : 15f;
                Scope scope;
                if (status.Harmful) scope = Scope.Enemy;
                else if (around.Contains("party members", StringComparison.OrdinalIgnoreCase) || around.Contains("nearby party", StringComparison.OrdinalIgnoreCase)) scope = Scope.Party;
                else if (action is { CanTargetParty: true } && around.Contains("target", StringComparison.OrdinalIgnoreCase)) scope = Scope.Target;
                else scope = Scope.Self;
                found.Add(new Given(status.Id, seconds, scope));
            }
            foreach (Match m in Named.Matches(text))
            {
                // The longest name the words make that is a status ("Battle Litany", not "Battle").
                var words = m.Groups[1].Value.Split(' ');
                for (var n = words.Length; n >= 1; n--)
                {
                    var name = string.Join(' ', words.Take(n));
                    if (!names.ContainsKey(name)) continue;
                    Add(name, m.Index);
                    break;
                }
            }
            // A status of the action's own name (Chain Stratagem, Divination, a damage or healing over time).
            // Not for an attack whose tooltip only mentions a duration for something else: Dragon Kick, Twin
            // Snakes, Demolish and Storm's Eye share their names with statuses from long ago that they no
            // longer give.
            var ownName = !text.Contains("potency", StringComparison.OrdinalIgnoreCase)
                || OverTime.Any(w => text.Contains(w, StringComparison.OrdinalIgnoreCase));
            if (ownName && text.Contains("Duration", StringComparison.OrdinalIgnoreCase)) Add(actionName, Math.Max(0, text.IndexOf("Duration", StringComparison.OrdinalIgnoreCase)));
        }
        catch (Exception) { }
        if (found.Count > 0)
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] statuses of {Natives.Data.ActionName(actionId)} ({actionId}): {string.Join(", ", found.Select(g => $"{g.Id} {g.Seconds}s {g.Scope}"))}");
        return cache[actionId] = found;
    }

    // The damage-over-time status an action leaves on its target, if any (for showing a bot's ticks).
    public static uint EnemyStatusOf(uint actionId) => Of(actionId).FirstOrDefault(g => g.Scope == Scope.Enemy)?.Id ?? 0;

    // The barrier statuses an action of this name puts on (Galvanize, Catalyze...): they come off
    // when its barrier is used up.
    private static readonly Dictionary<string, List<ushort>> barriers = new();
    public static List<ushort> Barriers(string actionName)
    {
        if (barriers.TryGetValue(actionName, out var known)) return known;
        var found = new List<ushort>();
        try
        {
            var action = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>()
                .FirstOrDefault(r => r.IsPlayerAction && r.Name.ExtractText() == actionName);
            var statuses = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>();
            if (action.RowId != 0)
                foreach (var given in Of(action.RowId))
                {
                    var text = statuses.GetRow(given.Id).Description.ExtractText();
                    if (text.Contains("barrier", StringComparison.OrdinalIgnoreCase) || text.Contains("absorb", StringComparison.OrdinalIgnoreCase)) found.Add(given.Id);
                }
        }
        catch (Exception) { }
        return barriers[actionName] = found;
    }

    // Where the tooltip's status is the user's own and the party gets another of the same name (or an old
    // one the game no longer gives): what the user and everyone else really get.
    private static readonly Dictionary<ushort, (ushort[] User, ushort[] Others)> Swapped = new()
    {
        [2722] = ([2722, 2964], [2964]),   // Radiant Finale: the bard plays; everyone's damage is up
        [865] = ([2216], [2216]),          // the Wanderer's Minuet: critical hit rate up
        [135] = ([2217], [2217]),          // Mage's Ballad: damage up
        [137] = ([2218], [2218]),          // Army's Paeon: direct hit rate up
        [1239] = ([1239, 1297], [1297]),   // Embolden: the red mage's own, the party's
        [1197] = ([1951], [1951]),         // Tactician: damage taken down (the old one gave TP)
        [298] = ([299], [299]),            // Sacred Soil: damage taken down for those in it
        [739] = ([1912], [1912]),          // Asylum: healing received up
    };

    // A status the user wears whose party gets another of the same name (Temperance: the wings on the
    // white mage, "damage taken is reduced" on everyone else).
    private static readonly Dictionary<ushort, ushort?> partyVariant = new();
    private static ushort? PartyVariant(ushort own)
    {
        if (partyVariant.TryGetValue(own, out var known)) return known;
        ushort? found = null;
        try
        {
            var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>();
            var name = sheet.GetRow(own).Name.ExtractText();
            if (sheet.GetRow(own).Description.ExtractText().StartsWith("Damage taken is reduced", StringComparison.OrdinalIgnoreCase)) return partyVariant[own] = null;
            var other = sheet.FirstOrDefault(r => r.RowId != own && r.Icon != 0 && r.Name.ExtractText() == name
                && r.Description.ExtractText().StartsWith("Damage taken is reduced", StringComparison.OrdinalIgnoreCase));
            if (other.RowId is > 0 and <= ushort.MaxValue) found = (ushort)other.RowId;
        }
        catch (Exception) { }
        return partyVariant[own] = found;
    }

    // An action used by a bot or by the player (byLocal): its statuses go on whoever it reaches. The
    // player's own statuses on themselves the game shows already.
    public static void OnAction(SimWorld world, SimEnemy? boss, uint actionId, SimCharacter user, ulong targetId, bool byLocal)
    {
        var given = Of(actionId);
        if (given.Count == 0) return;
        var party = Enumerable.Range(0, 8).Select(i => world.Party.Get(i)).OfType<SimCharacter>().Where(m => m.IsAlive()).ToList();
        var local = world.Party.Player;
        foreach (var g in given)
        {
            IEnumerable<SimCharacter> on = g.Scope switch
            {
                Scope.Self => [user],
                Scope.Party => party.Where(m => Vector3.Distance(m.Position, user.Position) <= 30.5f),
                Scope.Target => party.Where(m => (ulong)m.GameObjectId == targetId).DefaultIfEmpty(user),
                _ => boss is { IsActive: true } ? [boss] : [],
            };
            foreach (var who in on)
            {
                if (byLocal && ReferenceEquals(who, local)) continue;
                // The statuses the game really puts on this one: the user keeps its own (Radiant Finale's
                // playing), everyone else (and often the user too) gets the party's (its damage up).
                ushort[] ids = Swapped.TryGetValue(g.Id, out var swap) ? (ReferenceEquals(who, user) ? swap.User : swap.Others)
                    : [g.Scope == Scope.Party && !ReferenceEquals(who, user) && PartyVariant(g.Id) is { } shared ? shared : g.Id];
                foreach (var id in ids)
                    try
                    {
                        if (who.HasStatus(id)) who.RemoveStatus(id);
                        who.AddStatus(id, g.Seconds);
                    }
                    catch (Exception) { }
            }
        }
    }
}
