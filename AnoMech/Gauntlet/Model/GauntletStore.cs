using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using AnoMech;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace Gauntlet.Model;

// Everything Gauntlet keeps between sessions, in its own file beside the plugin's config so the
// base simulator's config class stays untouched.
public sealed class GauntletStore
{
    public List<FightDef> Fights = [];
    public string SelectedFight = "";
    public GauntletSettings Settings = new();
    // Master switch for running armed fights on top of real duties.
    public bool LiveEnabled;
    // What one point of potency deals on the training boss before crits and buffs, for a melee
    // damage dealer; other roles scale from it (TrainingBoss.JobFactor). The default is best-in-slot
    // gear in AAC Heavyweight (Savage): a top Lindwurm II kill has a Dragoon at 81.5 per potency.
    public float DamagePerPotency = DefaultDamagePerPotency;
    // What one point of a healer's cure potency heals, before luck and buffs (JobStats; other jobs' heal
    // about three quarters of it).
    public float HealPerPotency = 82f;
    public const float DefaultDamagePerPotency = 81.5f;
    // Raised when the defaults above change, so settings saved under older defaults move to the new ones once.
    public int DefaultsVersion;
    public const int CurrentDefaults = 2;
    public bool LoopMechanics;
    // Healing practice: seconds between one hit's end and the next cast, the kinds left out, and whether a
    // bot in the other healer's seat heals too.
    public float HealTestGap = 8f;
    public List<string> HealTestOff = [];
    public bool HealTestCoHealer;
    public bool HealTestDummy;
    // Inn runs keep everyone at their own level instead of syncing to the duty's.
    public bool Unsynced = true;
    // With Unsynced: a job below level 100 is played as level 100 for the run (this client only).
    public bool RaiseToLevel100 = true;
    // Multiplies every boss's health: above 100 makes each damage check tighter.
    public float HpScalePercent = 100f;
    // What a bot in a damage-dealer seat deals per second; tanks deal 65% of it, healers 50%.
    public float BotDps = 18000f;
    // Bots deal what their rotations are worth at the damage-per-potency above; this scales it.
    public float BotDamagePercent = 100f;
    // Share of maximum health everyone regains per second while a healer is alive.
    public float RegenPercentPerSecond = 3f;
    // Each living healer bot heals the most hurt member by this share of their health every 2.5s.
    public float BotHealPercent = 22f;
    // The dead are raised this many seconds after falling, while anyone is left standing (0 = never).
    public float RaiseAfterSeconds = 8f;
    // Troubleshooting switches: each turns off one thing that touches the boss, to find what makes it twitch.
    public bool BotHitsAreReal = true;
    public bool BossFollowsTank = true;
    public bool BossAutoAttacks = true;
    // Put the party list in seat order (tanks, healers, damage dealers) with the player in their own seat.
    // Fill the game's own Party Members list with the simulated party in seat order, which is what
    // the party list is ordered by. Experimental: it writes into the client's social list.
    public bool PartyListBySeatExperimental = true;
    public bool ReorderHudArray;
    // A small window listing the party in seat order with each member's number.
    public bool ShowPartyOrder;
    // Scales every hit on the party: 100 = as the fight is written.
    public float DamageTakenPercent = 100f;
    // Bots come out of anything at one point of health at the least; only a hit that takes the whole party (an enrage) kills them.
    public bool BotsNeverDie = true;
    // Fights played back from a recording: hit the seats the recording has hit, wherever anyone stands.
    public bool ReplayHitsAsRecorded;
    // Other players' sounds (the bots' battle voices and hurt yells) off while a fight runs.
    public bool MuteBotVoices;
    // Fights played back from a recording: who plays whose part is redrawn within each role every phase.
    public bool ReplayShuffleSeats = true;
    // Recorded fights start this many seconds into the pull (0 = from the pull).
    public float ReplayStartAt;
    public Dictionary<string, FightStats> Stats = new();
    // A Firebase Realtime Database address (or anything speaking the same REST) the group shares.
    // Empty = statistics stay on this PC.
    public string LeaderboardUrl = "";

    private static readonly JsonSerializerSettings Json = new()
    {
        Formatting = Formatting.Indented,
        NullValueHandling = NullValueHandling.Include,
        ObjectCreationHandling = ObjectCreationHandling.Replace,
    };

    private static string FilePath => Path.Combine(Plugin.PluginInterface.ConfigDirectory.FullName, "gauntlet.json");

    public static GauntletStore Load()
    {
        try
        {
            if (File.Exists(FilePath))
            {
                var store = JsonConvert.DeserializeObject<GauntletStore>(File.ReadAllText(FilePath), Json) ?? new GauntletStore();
                if (store.DefaultsVersion < CurrentDefaults)
                {
                    store.DamagePerPotency = DefaultDamagePerPotency;
                    store.DamageTakenPercent = 100f;
                    store.DefaultsVersion = CurrentDefaults;
                    store.Save();
                }
                return store;
            }
        }
        catch (Exception e) { Plugin.Log.Warning($"[Gauntlet] Could not read {FilePath}: {e.Message}"); }
        return new GauntletStore { DefaultsVersion = CurrentDefaults };
    }

    public void Save()
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(FilePath)!);
            File.WriteAllText(FilePath, JsonConvert.SerializeObject(this, Json));
        }
        catch (Exception e) { Plugin.Log.Warning($"[Gauntlet] Could not save {FilePath}: {e.Message}"); }
    }

    public FightDef? Selected => Fights.FirstOrDefault(f => f.Name == SelectedFight);

    // Bundled fights are built into the DLL. One that was added to the list earlier is replaced by
    // the DLL's current version on every load, so a plugin update updates the fight too. To change
    // a bundled fight by hand, copy it under another name first.
    public const string BundledPrefix = "GauntletFights.";

    public static IEnumerable<string> BundledNames()
        => typeof(GauntletStore).Assembly.GetManifestResourceNames().Where(n => n.StartsWith(BundledPrefix, StringComparison.Ordinal)).OrderBy(n => n);

    private static string ReadBundledRaw(string resource)
    {
        using var stream = typeof(GauntletStore).Assembly.GetManifestResourceStream(resource)!;
        using var reader = new StreamReader(stream);
        return reader.ReadToEnd();
    }

    // A bundled fight can name a status instead of numbering it: "StatusNames" maps a placeholder
    // number used throughout the file to the status's name, looked up in the game's own data here.
    public static string ReadBundled(string resource)
    {
        var text = ReadBundledRaw(resource);
        try
        {
            if (Newtonsoft.Json.Linq.JObject.Parse(text)["StatusNames"] is not Newtonsoft.Json.Linq.JObject names) return text;
            var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>();
            foreach (var pair in names)
            {
                var wanted = pair.Value?.ToString() ?? "";
                var found = sheet.Where(r => r.Name.ExtractText().Equals(wanted, StringComparison.OrdinalIgnoreCase)).Select(r => r.RowId).ToList();
                if (found.Count == 0)
                {
                    AnoMech.Core.DiagnosticLog.Info($"bundled fight {resource}: no status named '{wanted}'");
                    continue;
                }
                AnoMech.Core.DiagnosticLog.Info($"bundled fight {resource}: '{wanted}' is status {found[0]}" + (found.Count > 1 ? $" (of {string.Join(", ", found)})" : ""));
                text = text.Replace(pair.Key, found[0].ToString());
            }
        }
        catch (Exception e) { Plugin.Log.Warning($"[Gauntlet] Status names in {resource} could not be resolved: {e.Message}"); }
        return text;
    }

    private static readonly Dictionary<string, string> Renamed = new() { ["UCOB - Phase 1 (Twintania)"] = "UCOB - Twintania and Nael" };

    // Bundled fights another one has replaced. A copy still in someone's list looks like the real thing beside
    // its replacement (and never gets its fixes), so it is marked as old, and if it was the one picked the
    // replacement is picked instead. It stays in the list: theirs to delete.
    private static readonly Dictionary<string, string> Superseded = new()
    {
        ["UCOB - Twintania and Nael"] = "GauntletFights.ucob.json",
        ["UCOB - Phase 1 (Twintania)"] = "GauntletFights.ucob.json",
    };

    private void MarkSuperseded()
    {
        foreach (var (old, resource) in Superseded)
        {
            if (Fights.FirstOrDefault(f => f.Name == old) is not { } was) continue;
            try
            {
                if (!BundledNames().Contains(resource) || Import(ReadBundled(resource)).Fight is not { } fresh || fresh.Name == old) continue;
                if (Fights.All(f => f.Name != fresh.Name)) Fights.Add(fresh);
                var name = "OLD, replaced - " + old;
                for (var n = 2; Fights.Any(f => f.Name == name); n++) name = $"OLD, replaced - {old} {n}";
                was.Name = name;
                was.ArmInDuty = false;
                if (SelectedFight == old)
                {
                    // As picking it in the window does.
                    SelectedFight = fresh.Name;
                    Settings.Fight = fresh.Name;
                    Settings.TerritoryId = fresh.TerritoryId;
                    (Settings.CenterX, Settings.CenterY, Settings.CenterZ) = (fresh.Center.X, fresh.Center.Y, fresh.Center.Z);
                    Settings.ArenaRadius = fresh.ArenaRadius;
                    Settings.SquareArena = fresh.SquareArena;
                }
                Plugin.Log.Information($"[Gauntlet] '{old}' has been replaced by '{fresh.Name}'.");
            }
            catch (Exception e) { Plugin.Log.Warning($"[Gauntlet] {old} could not be marked as replaced: {e.Message}"); }
        }
    }

    public int RefreshBundled()
    {
        MarkSuperseded();
        var replaced = 0;
        foreach (var resource in BundledNames())
        {
            try
            {
                var (fresh, _) = Import(ReadBundled(resource));
                if (fresh == null) continue;
                var index = Fights.FindIndex(f => f.Name == fresh.Name);
                // A bundled fight that has since been renamed: the copy saved under its old name is this one.
                if (index < 0 && Renamed.FirstOrDefault(r => r.Value == fresh.Name).Key is { } old)
                {
                    index = Fights.FindIndex(f => f.Name == old);
                    if (index >= 0 && SelectedFight == old) SelectedFight = fresh.Name;
                }
                if (index < 0) continue;
                fresh.ArmInDuty = Fights[index].ArmInDuty;
                Fights[index] = fresh;
                replaced++;
            }
            catch (Exception e) { Plugin.Log.Warning($"[Gauntlet] Bundled fight {resource} could not be read: {e.Message}"); }
        }
        return replaced;
    }

    public static string Export(object value, bool indented = false)
        => JsonConvert.SerializeObject(value, indented ? Formatting.Indented : Formatting.None);

    // Accepts what gets pasted in practice: a whole fight, one mechanic, an array of mechanics, or
    // several mechanic objects one after another with nothing between them.
    public static (FightDef? Fight, List<MechanicDef> Mechanics) Import(string text)
    {
        text = text.Trim();
        var mechanics = new List<MechanicDef>();
        if (text.Length == 0) return (null, mechanics);
        using var reader = new JsonTextReader(new StringReader(text)) { SupportMultipleContent = true };
        while (reader.Read())
        {
            var token = JToken.ReadFrom(reader);
            if (token is JArray array)
            {
                foreach (var item in array.OfType<JObject>())
                    if (item.ToObject<MechanicDef>() is { } m) mechanics.Add(m);
            }
            else if (token is JObject obj)
            {
                if (obj["Mechanics"] is JArray && obj["MechanicType"] == null)
                    return (obj.ToObject<FightDef>(), mechanics);
                if (obj.ToObject<MechanicDef>() is { } m) mechanics.Add(m);
            }
        }
        return (null, mechanics);
    }
}

// What a multiplayer host shares with its peers before a run: only the things a peer's own client
// needs to load the same room and show the same boss. Plain properties, so the base simulator's
// settings sync carries it as is.
public sealed class GauntletSettings
{
    public string Fight { get; set; } = "";
    // Index into the simulator's own arenas, or -1 to load TerritoryId around Center.
    public int Arena { get; set; }
    public uint TerritoryId { get; set; }
    public float CenterX { get; set; } = 100f;
    public float CenterY { get; set; }
    public float CenterZ { get; set; } = 100f;
    public float ArenaRadius { get; set; } = 20f;
    public bool SquareArena { get; set; }
    // A fight written here: its edge is drawn and the standard waymarks put down, in the simulator's own arenas too.
    public bool OwnMarks { get; set; }
    // What the arena's floor effects rest in for this fight (slot -> state), over the arena's own.
    public System.Collections.Generic.Dictionary<string, int> FloorStates { get; set; } = new();
    public bool Boss { get; set; } = true;
    public uint BossBaseId { get; set; } = 8727;
    public uint BossNameId { get; set; } = 1801;
    public float BossHpMillions { get; set; } = 40f;
}

public sealed class FightStats
{
    public int Pulls;
    public int Clears;
    public double SecondsInPull;
    public double BestClearSeconds;
}
