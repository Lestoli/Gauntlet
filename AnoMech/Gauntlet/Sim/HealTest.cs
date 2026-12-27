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

// One heal, tick or barrier as it landed: what it was, on whom (Count of them, for the same on several), the cure
// potency behind it (0 = not told by one number) and the health it was worth, full health or not.
public sealed record HealHit(float At, int Seat, string Name, string What, string On, int Count, double Potency, double Amount);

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
    public static readonly List<HealHit> Hits = [];

    // ---- the dummy: no hits, one bot with far too much health to fill, and everyone put back to half
    public static bool Dummies { get; private set; }
    private const uint DummyHealth = 20_000_000;
    private static SimCharacter? dummy;
    private static uint dummyMax;
    private static readonly float[] offHalf = new float[8];

    public static string DummyName => dummy != null && SeatOf(dummy) is >= 0 and var seat ? Seats[seat] : "Nobody";

    public static bool IsDummy(SimCharacter member) => Dummies && ReferenceEquals(member, dummy);

    // What a share of maximum health is a share of, for a barrier on the dummy.
    public static uint TrueMax(SimCharacter member, uint max) => Dummies && ReferenceEquals(member, dummy) && dummyMax > 0 ? dummyMax : max;

    // The dummy gets its own health back (its character can outlive the run).
    public static unsafe void PutBack()
    {
        if (dummy is { } was && dummyMax > 0 && Of(was) is var chara && chara != null) { chara->MaxHealth = dummyMax; chara->Health = Math.Min(chara->Health, dummyMax); }
        dummy = null;
        dummyMax = 0;
        Array.Clear(offHalf);
    }

    private static unsafe FFXIVClientStructs.FFXIV.Client.Game.Character.Character* Of(SimCharacter member)
    {
        var obj = Plugin.ObjectTable.SearchById((ulong)member.GameObjectId);
        return obj == null ? null : (FFXIVClientStructs.FFXIV.Client.Game.Character.Character*)obj.Address;
    }

    public static unsafe void HoldDummies(float delta)
    {
        if (!Dummies || world is not { } party) return;
        for (var i = 0; i < 8; i++)
        {
            if (party.Party.Get(i) is not { } member || !member.IsAlive() || Of(member) is var chara && chara == null || chara->MaxHealth == 0) continue;
            if (dummy == null && member is SimPartyNpc) { dummy = member; dummyMax = chara->MaxHealth; }
            if (ReferenceEquals(member, dummy))
            {
                var fresh = chara->MaxHealth != DummyHealth;
                chara->MaxHealth = DummyHealth;
                if (fresh || chara->Health < DummyHealth / 5 * 2 || chara->Health > DummyHealth / 5 * 3) chara->Health = DummyHealth / 2;
                continue;
            }
            var half = chara->MaxHealth / 2 + 1;
            offHalf[i] = chara->Health == half ? 0f : offHalf[i] + delta;
            if (offHalf[i] > 3f) { chara->Health = half; offHalf[i] = 0f; }
        }
    }

    private static void Note(SimCharacter? healer, string name, string what, SimCharacter? on, double potency, double amount)
    {
        if (!Active || healer == null || on == null || SeatOf(healer) is var seat && seat < 0) return;
        var target = SeatOf(on) is >= 0 and var at ? Seats[at] : "";
        // The same from one press on several: one line.
        for (var i = Hits.Count - 1; i >= 0 && Now - Hits[i].At < 0.05f; i--)
            if (Hits[i] is var h && h.Seat == seat && h.Name == name && h.What == what && h.Potency == potency)
            {
                Hits[i] = h with { Count = h.Count + 1, On = $"{h.On}, {target}", Amount = (h.Amount * h.Count + amount) / (h.Count + 1) };
                return;
            }
        Hits.Add(new HealHit(Now, seat, name, what, target, 1, potency, amount));
        if (Hits.Count > 60) Hits.RemoveAt(0);
    }

    public static void Barrier(SimCharacter? healer, string name, double amount, SimCharacter on) => Note(healer, name, "Barrier", on, 0, amount);

    public static bool Any => Hits.Count > 0 || Rounds.Count > 0 || rows.Count > 0 || Coming.Length > 0;

    private static SimWorld? world;
    private static float landedAt = -1f, sinceSent;
    private static int deadBefore;
    private static readonly HashSet<int> fell = [];

    public static void Begin(SimWorld inWorld)
    {
        PutBack();
        Dummies = GauntletCore.Store.HealTestDummy;
        Active = true;
        world = inWorld;
        Now = 0f;
        Coming = "";
        Rounds.Clear();
        rows.Clear();
        Hits.Clear();
        landedAt = -1f;
        sinceSent = 0f;
    }

    public static void End()
    {
        if (!Active) return;
        Active = false;
        PutBack();
        Dummies = false;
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
            session.GauntletBroadcast(new GauntletHealTestMessage(Rounds.TakeLast(20).ToList(), rows.Values.ToList(), Coming, Now, Hits.ToList()));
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
    public static void Healed(SimCharacter? healer, string name, double amount, double room, SimCharacter? on = null, double potency = 0, bool tick = false, bool crit = false)
    {
        if (amount <= 0) return;
        Threat.Add(healer, Math.Min(amount, Math.Max(0, room)));
        Note(healer, name, (tick ? "Tick" : "Heal") + (crit ? ", critical" : ""), on, potency, amount);
        var given = Math.Min(amount, Math.Max(0, room));
        Change(healer, name, r => r with { Healed = r.Healed + given, Over = r.Over + amount - given });
    }
    public static void Absorbed(SimCharacter? healer, string name, double amount)
    {
        if (amount > 0) Change(healer, name, r => r with { Absorbed = r.Absorbed + amount });
    }

    // On another player's client: the host's numbers.
    public static void OnHost(IReadOnlyList<HealRound> rounds, IReadOnlyList<HealRow> healing, string coming, float now, IReadOnlyList<HealHit>? hits = null)
    {
        if (Active) return;
        var fresh = now < Now || !Any;
        Now = float.IsFinite(now) ? now : 0f;
        Coming = coming;
        Rounds.Clear();
        Rounds.AddRange(rounds.Where(r => r != null));
        Hits.Clear();
        if (hits != null) Hits.AddRange(hits.Where(h => h is { Name.Length: > 0, What: not null, On: not null, Seat: >= 0 and < 8 }));
        rows.Clear();
        foreach (var row in healing)
            if (row is { Name.Length: > 0, Seat: >= 0 and < 8 }) rows[(row.Seat, row.Name)] = row;
        if (fresh) GauntletCore.HealTestWindow.IsOpen = true;
    }
}
