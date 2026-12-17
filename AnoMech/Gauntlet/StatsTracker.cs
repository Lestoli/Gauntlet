using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Threading.Tasks;
using AnoMech;
using AnoMech.Multiplayer;
using Gauntlet.Model;
using Newtonsoft.Json;

namespace Gauntlet;

// Per-fight pull statistics for this player: pulls attempted, pulls cleared, and seconds spent
// inside a pull. The clock only runs between a pull's start and its wipe or clear, so standing
// around between pulls adds nothing. Kept locally; shared with the group only when a leaderboard
// address is set, and then only this (character name, fight names, the four numbers).
public sealed class StatsTracker
{
    // A pull shorter than this is a misfire, not an attempt.
    private const float CountsAfterSeconds = 10f;

    public sealed class PlayerBoard
    {
        public string Name = "";
        public long Updated;
        public Dictionary<string, FightStats> Fights = new();
    }

    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromSeconds(10) };
    private string? fight;
    private float seconds;
    private bool counted;
    private bool dirty;
    private float sinceUpload;
    private string playerName = "";
    public string PlayerName => playerName;

    public bool Running => fight != null;
    public string? Fight => fight;
    public volatile Dictionary<string, PlayerBoard>? Remote;
    public volatile string RemoteStatus = "";

    public void Begin(string name)
    {
        if (fight != null) End();
        fight = string.IsNullOrWhiteSpace(name) ? "Training boss" : name;
        seconds = 0f;
        counted = false;
        if (Plugin.ObjectTable.LocalPlayer is { } me)
            playerName = $"{me.Name.TextValue}@{me.HomeWorld.ValueNullable?.Name.ExtractText() ?? "?"}";
    }

    public void Cleared()
    {
        if (fight == null) return;
        var stats = Entry(fight);
        if (!counted) stats.Pulls++;
        stats.Clears++;
        if (stats.BestClearSeconds <= 0 || seconds < stats.BestClearSeconds) stats.BestClearSeconds = seconds;
        fight = null;
        Changed(uploadNow: true);
    }

    public void End()
    {
        if (fight == null) return;
        fight = null;
        Changed(uploadNow: true);
    }

    public void Tick(float deltaSeconds)
    {
        sinceUpload += deltaSeconds;
        if (fight != null)
        {
            seconds += deltaSeconds;
            var stats = Entry(fight);
            stats.SecondsInPull += deltaSeconds;
            if (!counted && seconds >= CountsAfterSeconds)
            {
                counted = true;
                stats.Pulls++;
            }
            dirty = true;
        }
        if (dirty && sinceUpload > 60f) Changed(uploadNow: true);
    }

    // On a peer the host says when a pull starts and how it ended.
    internal void OnHostRun(string name, int state)
    {
        switch (state)
        {
            case 1: Begin(name); break;
            case 2: Cleared(); break;
            default: End(); break;
        }
    }

    // Host side: tell the peers, and do the same here.
    public void HostRun(string name, int state)
    {
        OnHostRun(name, state);
        Plugin.Multiplayer?.GauntletBroadcast(new GauntletRunMessage(name, state));
    }

    private static FightStats Entry(string name)
    {
        var all = GauntletCore.Store.Stats;
        if (!all.TryGetValue(name, out var stats)) all[name] = stats = new FightStats();
        return stats;
    }

    private void Changed(bool uploadNow)
    {
        dirty = false;
        GauntletCore.Store.Save();
        if (uploadNow) Upload();
    }

    private static string? BaseUrl()
    {
        var url = GauntletCore.Store.LeaderboardUrl.Trim().TrimEnd('/');
        return url.StartsWith("https://", StringComparison.OrdinalIgnoreCase) ? url : null;
    }

    // Firebase keys can't hold . $ # [ ] /
    private static string Key(string text)
        => new(text.Select(c => c is '.' or '$' or '#' or '[' or ']' or '/' ? '_' : c).ToArray());

    public void Upload()
    {
        sinceUpload = 0f;
        if (BaseUrl() is not { } url || playerName.Length == 0) return;
        var board = new PlayerBoard
        {
            Name = playerName,
            Updated = DateTimeOffset.UtcNow.ToUnixTimeSeconds(),
            Fights = GauntletCore.Store.Stats.ToDictionary(kv => Key(kv.Key), kv => kv.Value),
        };
        var body = JsonConvert.SerializeObject(board);
        var target = $"{url}/players/{Uri.EscapeDataString(Key(playerName))}.json";
        _ = Task.Run(async () =>
        {
            try
            {
                using var response = await Http.PutAsync(target, new StringContent(body, Encoding.UTF8, "application/json"));
                RemoteStatus = response.IsSuccessStatusCode ? "Uploaded." : $"Upload refused: {(int)response.StatusCode}";
            }
            catch (Exception e) { RemoteStatus = $"Upload failed: {e.Message}"; }
        });
    }

    public void Refresh()
    {
        if (BaseUrl() is not { } url) { RemoteStatus = "Set a leaderboard address (https://...) first."; return; }
        RemoteStatus = "Loading...";
        _ = Task.Run(async () =>
        {
            try
            {
                var text = await Http.GetStringAsync($"{url}/players.json");
                Remote = JsonConvert.DeserializeObject<Dictionary<string, PlayerBoard>>(text) ?? new();
                RemoteStatus = $"{Remote.Count} player(s).";
            }
            catch (Exception e) { RemoteStatus = $"Could not load: {e.Message}"; }
        });
    }
}
