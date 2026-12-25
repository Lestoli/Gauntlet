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
    private sealed record Given(ushort Id, float Seconds, Scope Scope, bool Always = false);

    // What the tooltip doesn't name but 7.5 logs show the action giving (tools/verify, 0 seconds: until it is taken off).
    private static readonly Dictionary<uint, (ushort Id, float Seconds, Scope Scope)[]> More = new()
    {
        [24378] = [(2586, 30f, Scope.Enemy)], [24379] = [(2586, 30f, Scope.Enemy)],     // Shadow / Whorl of Death: Death's Design
        [36957] = [(3849, 20f, Scope.Enemy)], [36958] = [(3906, 15f, Scope.Enemy)],     // Dokumori, Kunai's Bane
        [2878] = [(861, 10f, Scope.Enemy)], [2887] = [(860, 10f, Scope.Enemy)],         // Wildfire, Dismantle
        [16006] = [(1823, 0f, Scope.Self), (1824, 0f, Scope.Target)],                   // Closed Position: Dance Partner
        [16192] = [(1847, 60f, Scope.Self)], [36984] = [(1847, 60f, Scope.Self)], [16196] = [(1848, 20f, Scope.Party)],   // Esprit
        [3552] = [(2681, 15f, Scope.Self)], [16464] = [(1857, 8f, Scope.Self)], [16139] = [(1898, 30f, Scope.Self)],   // Equilibrium, Nascent Flash, Brutal Shell
        [25837] = [(2706, 15f, Scope.Self)], [7562] = [(1204, 21f, Scope.Self)], [16476] = [(2514, 5f, Scope.Self)],   // Slipstream, Lucid Dreaming, Six-sided Star
        [24298] = [(2938, 15f, Scope.Party)], [24302] = [(2621, 15f, Scope.Party)], [24310] = [(3365, 30f, Scope.Party)],   // Kerakeia, Autophysis, Holosakos
        [24305] = [(2642, 15f, Scope.Target)], [24311] = [(2643, 15f, Scope.Party)],    // Haimatinon, Panhaimatinon
        [24294] = [(2610, 15f, Scope.Self)], [24300] = [(2611, 30f, Scope.Self)],       // Soteria, Zoe
        [25868] = [(2711, 20f, Scope.Party)],                                           // Expedient: Desperate Measures
        [16553] = [(1879, 15f, Scope.Party)], [16556] = [(1889, 30f, Scope.Target)],    // Opposition, Intersection
        [16559] = [(1892, 20f, Scope.Self)],                                            // Neutral Sect
    };

    private static readonly Dictionary<uint, List<Given>> cache = new();
    private static Dictionary<string, (ushort Id, bool Harmful)>? byName;

    private static readonly Regex Named = new(
        @"(?:Grants|grants|Additional Effect:|Inflicts|inflicts|applies|Applies)\s+(?:the effect of |a stack of |target with |self with |party members with )?([A-Z][A-Za-z'\-]+(?: [A-Z][A-Za-z'\-]+| of [A-Z][A-Za-z'\-]+){0,3})",
        RegexOptions.Compiled);
    private static readonly Regex Duration = new(@"Duration:\s*(\d+)s", RegexOptions.Compiled);
    private static readonly HashSet<string> Generic = new(StringComparer.OrdinalIgnoreCase) { "Regen", "Poison", "Bleeding", "Damage over Time", "Healing over Time" };
    private static readonly string[] OverTime = ["over time", "Regen", "Poison", "Bleeding"];

    // Of several statuses with one name, the ones 7.5 logs show the game giving (the sheet lists old ones first).
    internal static readonly HashSet<ushort> Current =
    [
        1911, 848, 2597, 4403, 3836, 1362, 2701, 3861, 409, 2720, 1191, 1193, 2687, 1833, 1944, 1951,   // Asylum, Collective Unconscious, Crest of Time Borrowed ... Tactician
        3887, 3888, 3889, 3890, 3891, 3892, 3855, 2972, 128,   // the six cards, Zanshin Ready, Bloodsown Circle, Barrage
    ];

    private static readonly Regex Extends = new(@"[Ee]xtends (?:duration of )?([A-Z][A-Za-z' ]+?)(?: duration)? by (\d+)s to a maximum of (\d+)s", RegexOptions.Compiled);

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
                if (name.Length < 3 || byName.ContainsKey(name) && !Current.Contains((ushort)row.RowId)) continue;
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
        if (More.TryGetValue(actionId, out var more))
            foreach (var (id, seconds, scope) in more)
            {
                found.RemoveAll(g => g.Id == id);
                found.Add(new Given(id, seconds, scope, true));
            }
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
        [1944] = ([1944, 299], [299]),     // Sacred Soil: damage taken down for those in it
        [1911] = ([1911, 1912], [1912]),   // Asylum: healing received up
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
        var extends = Extends.Match(TrainingBoss.Tooltip(actionId));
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
                if (byLocal && ReferenceEquals(who, local) && !g.Always) continue;
                // The statuses the game really puts on this one: the user keeps its own (Radiant Finale's
                // playing), everyone else (and often the user too) gets the party's (its damage up).
                ushort[] ids = Swapped.TryGetValue(g.Id, out var swap) ? (ReferenceEquals(who, user) ? swap.User : swap.Others)
                    : [g.Scope == Scope.Party && !g.Always && !ReferenceEquals(who, user) && PartyVariant(g.Id) is { } shared ? shared : g.Id];
                foreach (var id in ids)
                    try
                    {
                        var left = who.FindStatus(id)?.RemainingTime ?? 0f;
                        if (who.HasStatus(id)) who.RemoveStatus(id);
                        // "Extends Death's Design duration by 30s to a maximum of 60s"
                        var most = left > 0f && extends.Success && extends.Groups[1].Value.Trim().Equals(Natives.Data.StatusName(id), StringComparison.OrdinalIgnoreCase)
                            ? float.Parse(extends.Groups[3].Value) : 0f;
                        who.AddStatus(id, MathF.Max(g.Seconds, MathF.Min(most, left + g.Seconds)));
                    }
                    catch (Exception) { }
            }
        }
    }
}
