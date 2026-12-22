using System;
using System.Collections.Generic;
using System.Linq;
using AnoMech;
using AnoMech.Core.SimObjects;
using AnoMech.Multiplayer;

namespace Gauntlet.Sim;

// One hit of the healing practice and how the party came out of it. Lowest: the least health anyone
// living was left on, in percent. FullAfter: seconds until everyone living was back above 95%; -1 = not
// before the next one landed, -2 = still being healed.
public sealed record HealRound(int Number, string Kind, string On, float Lowest, float FullAfter, int Deaths);

// What one healer's button did over the run, in health.
public sealed record HealRow(int Seat, string Name, int Uses, double Healed, double Over, double Absorbed);

// The healing practice's measurements. The host keeps them (every heal lands on its copy of the party)
// and sends them on, so a healer in someone else's run sees their own.
public static class HealTest
{
    public const string ScriptName = "healtest";
    public static readonly string[] Seats = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];

    // Every kind of hit it can throw, by the name the settings switch them off with.
    public static readonly string[] Kinds =
        ["Raidwide", "Heavy raidwide", "Raidwide with a bleed", "Five quick raidwides", "Tank buster", "Buster on both tanks", "Party stack", "Healer stacks", "Spread", "Two players hit hard", "Doom (heal to full)"];

    public static bool Selected => GauntletCore.Store.Selected?.Script.Equals(ScriptName, StringComparison.OrdinalIgnoreCase) == true;

    public static bool Active { get; private set; }
    public static float Now { get; private set; }
    public static string Coming { get; set; } = "";
    public static readonly List<HealRound> Rounds = [];
    private static readonly Dictionary<(int Seat, string Name), HealRow> rows = new();
    public static IEnumerable<HealRow> Rows => rows.Values;
    public static bool Any => Rounds.Count > 0 || rows.Count > 0 || Coming.Length > 0;

    private static SimWorld? world;
    private static float landedAt = -1f, sinceSent;
    private static int deadBefore;
    private static readonly HashSet<int> fell = [];

    public static void Begin(SimWorld inWorld)
    {
        Active = true;
        world = inWorld;
        Now = 0f;
        Coming = "";
        Rounds.Clear();
        rows.Clear();
        landedAt = -1f;
        sinceSent = 0f;
    }

    public static void End()
    {
        if (!Active) return;
        Active = false;
        world = null;
    }

    // A hit is landing: from here until everyone is healed it is this round's.
    public static void Landed(string kind, string on)
    {
        if (!Active) return;
        CloseRound(-1f);
        Rounds.Add(new HealRound(Rounds.Count == 0 ? 1 : Rounds[^1].Number + 1, kind, on, 100f, -2f, 0));
        if (Rounds.Count > 40) Rounds.RemoveAt(0);
        landedAt = Now;
        fell.Clear();
        deadBefore = 0;
        for (var i = 0; i < 8; i++)
            if (world?.Party.Get(i) is { } member && !member.IsAlive()) { fell.Add(i); deadBefore++; }
    }

    private static void CloseRound(float after)
    {
        if (landedAt < 0f || Rounds.Count == 0) return;
        if (Rounds[^1].FullAfter <= -2f) Rounds[^1] = Rounds[^1] with { FullAfter = after };
        landedAt = -1f;
    }

    public static void Tick(float delta)
    {
        if (!Active || world is not { } party) return;
        Now += delta;
        // The health goes a moment after the action does (as the blow is seen to land).
        if (landedAt >= 0f && Rounds.Count > 0 && Now - landedAt > 0.9f)
        {
            var lowest = 100f;
            for (var i = 0; i < 8; i++)
            {
                if (party.Party.Get(i) is not { } member) continue;
                if (!member.IsAlive()) { fell.Add(i); continue; }
                var (health, max) = PartyHealth.Read(member);
                if (max > 0) lowest = MathF.Min(lowest, 100f * health / max);
            }
            Rounds[^1] = Rounds[^1] with { Lowest = MathF.Min(Rounds[^1].Lowest, lowest), Deaths = fell.Count - deadBefore };
            if (lowest >= 95f && Now - landedAt > MinimumRound) CloseRound(Now - landedAt);
        }
        if ((sinceSent += delta) < 1f) return;
        sinceSent = 0f;
        if (Plugin.Multiplayer is { IsHost: true } session)
            session.GauntletBroadcast(new GauntletHealTestMessage(Rounds.TakeLast(20).ToList(), rows.Values.ToList(), Coming, Now));
    }

    // A bleed or a string of hits is not over at the first moment everyone is up.
    public static float MinimumRound { get; set; }

    private static int SeatOf(SimCharacter who)
    {
        for (var i = 0; i < 8; i++)
            if (world?.Party.Get(i) is { } member && ReferenceEquals(member, who)) return i;
        return -1;
    }

    private static void Change(SimCharacter? healer, string name, Func<HealRow, HealRow> change)
    {
        if (!Active || healer == null || SeatOf(healer) is var seat && seat < 0) return;
        var key = (seat, name);
        rows[key] = change(rows.GetValueOrDefault(key) ?? new HealRow(seat, name, 0, 0, 0, 0));
    }

    public static void Pressed(SimCharacter healer, string name) => Change(healer, name, r => r with { Uses = r.Uses + 1 });
    public static void Healed(SimCharacter? healer, string name, double amount, double room)
    {
        if (amount <= 0) return;
        var given = Math.Min(amount, Math.Max(0, room));
        Change(healer, name, r => r with { Healed = r.Healed + given, Over = r.Over + amount - given });
    }
    public static void Absorbed(SimCharacter? healer, string name, double amount)
    {
        if (amount > 0) Change(healer, name, r => r with { Absorbed = r.Absorbed + amount });
    }

    // On another player's client: the host's numbers.
    public static void OnHost(IReadOnlyList<HealRound> rounds, IReadOnlyList<HealRow> healing, string coming, float now)
    {
        if (Active) return;
        var fresh = now < Now || !Any;
        Now = float.IsFinite(now) ? now : 0f;
        Coming = coming;
        Rounds.Clear();
        Rounds.AddRange(rounds.Where(r => r != null));
        rows.Clear();
        foreach (var row in healing)
            if (row is { Name.Length: > 0, Seat: >= 0 and < 8 }) rows[(row.Seat, row.Name)] = row;
        if (fresh) GauntletCore.HealTestWindow.IsOpen = true;
    }
}
