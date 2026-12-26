using System;
using System.Collections.Generic;
using AnoMech.Core.Native.Implementations;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game;

namespace AnoMech.Core.UserActions.Jobs;

// Who has a pet out: Eos for every scholar and Carbuncle for every summoner in the party, players and bots alike.
// Seraph takes Eos's place for her 22 seconds, Dissipation sends her away, and Carbuncle makes way for each summon.
// Spawn data: an Eos and a Seraph from a recorded duty; Carbuncle from the sheets (its own row next to them).
internal sealed unsafe class PetHandler : IUserActionHandler
{
    private readonly record struct Kind(uint BaseId, uint NameId, byte PetRow);
    private static readonly Kind Eos = new(1008, 1398, 6), Seraph = new(10487, 8227, 15), Carbuncle = new(13498, 10261, 23);

    private const uint SummonEos = 17215, SummonCarbuncle = 25798, SummonSeraph = 16545;
    private const ushort Dissipation = 791;
    private const float SeraphSeconds = 22f, TranceSeconds = 15f, ElementalSeconds = 6.1f, OrderDelay = 1f, RetrySeconds = 1f;
    private const byte ScholarJob = 28, SummonerJob = 27;

    // What the pet does when its owner's button orders it to (Seraph's own version second).
    private static readonly Dictionary<uint, (uint Eos, uint Seraph)> Orders = new()
    {
        [16537] = (803, 16550), [16538] = (805, 16551), [16543] = (16544, 16544), [16546] = (16547, 16547), [7437] = (7438, 7438), [25799] = (25841, 25841),
    };

    private sealed class Seat
    {
        public SimPet? Pet;
        public uint Out;                 // BaseId of the one that is out
        public float AwayFor, SeraphFor, RetryIn, OrderIn;
        public uint Order;
        public bool Gone;                // died with its owner; called back by hand
    }

    private static readonly Dictionary<SimCharacter, Seat> seats = new(ReferenceEqualityComparer.Instance);

    public static bool SeraphOut(SimCharacter owner) => seats.TryGetValue(owner, out var s) && s.SeraphFor > 0f;

    // A press by anyone in the party.
    public static void Ordered(SimCharacter by, uint actionId)
    {
        if (!seats.TryGetValue(by, out var s)) return;
        switch (actionId)
        {
            case SummonEos or SummonCarbuncle: s.Gone = false; s.RetryIn = 0f; break;
            case SummonSeraph: s.SeraphFor = SeraphSeconds; break;
            case 7427 or 25831 or 36992: s.AwayFor = TranceSeconds; break;
            case 25805 or 25806 or 25807 or 25838 or 25839 or 25840: s.AwayFor = ElementalSeconds; break;
        }
        if (Orders.TryGetValue(actionId, out var order)) (s.Order, s.OrderIn) = (s.SeraphFor > 0f ? order.Seraph : order.Eos, OrderDelay);
    }

    // Embrace, or Seraphic Veil.
    public static void Healed(SimCharacter owner, bool seraph)
    {
        if (seats.TryGetValue(owner, out var s) && s.Order == 0) (s.Order, s.OrderIn) = (seraph ? 16548u : 802u, 0.01f);
    }

    public void OnAction(ActionType actionType, uint actionId)
    {
        if (actionType == ActionType.Action && Plugin.Game?.Player is { } player) Ordered(player, actionId);
    }

    public void OnScenarioStart()
    {
        foreach (var s in seats.Values) s.Pet?.Despawn();
        seats.Clear();
    }

    public void OnTick(float deltaSeconds)
    {
        if (Plugin.Game?.World is not { } world) return;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } owner || owner is not ISimPartyMember { ClassJob: ScholarJob or SummonerJob } member) continue;
            if (!seats.TryGetValue(owner, out var s)) seats[owner] = s = new Seat();
            Run(world, owner, member.ClassJob, s, deltaSeconds);
        }
    }

    private static void Run(SimWorld world, SimCharacter owner, byte job, Seat s, float dt)
    {
        s.AwayFor = MathF.Max(0f, s.AwayFor - dt);
        s.SeraphFor = MathF.Max(0f, s.SeraphFor - dt);
        s.RetryIn = MathF.Max(0f, s.RetryIn - dt);
        if (!owner.IsAlive()) { s.Gone = owner is SimPlayer; s.SeraphFor = s.AwayFor = 0f; }

        Kind? wanted = !owner.IsAlive() || s.Gone || s.AwayFor > 0f ? null
            : job == SummonerJob ? Carbuncle
            : s.SeraphFor > 0f ? Seraph
            : owner.HasStatus(Dissipation) ? null
            : Eos;
        if (s.Pet is { IsActive: false }) s.Pet = null;
        if (s.Pet != null && s.Out != wanted?.BaseId) { s.Pet.Despawn(); s.Pet = null; }
        if (s.Pet == null)
        {
            if (wanted is not { } kind || s.RetryIn > 0f) return;
            s.RetryIn = RetrySeconds;
            s.Pet = world.SpawnPet(owner, kind.BaseId, kind.NameId, kind.PetRow);
            s.Out = kind.BaseId;
            return;
        }
        if (s.Order == 0 || (s.OrderIn -= dt) > 0f || s.Pet.PacketSpawnPending) return;
        s.Pet.PlayAction(s.Order);
        s.Order = 0;
    }

    // "Unable to execute action. No pet is summoned." / "Your current pet cannot use that action.": ours is out, so the press is good
    // unless its recast or its gauge says otherwise.
    private const uint NoPet = 635, WrongPet = 636, NotReady = 582;
    private const uint Aetherpact = 7437, Consolation = 16546;

    public uint? AdjustActionStatus(ActionType actionType, uint actionId, bool checkRecast)
    {
        if (actionType != ActionType.Action || LocalPlayerInputHooks.Refusal is not (NoPet or WrongPet)) return null;
        if (Plugin.Game?.Player is not { } player || !seats.TryGetValue(player, out var s) || s.Pet is not { PacketSpawnPending: false }) return null;
        if (actionId == Consolation && s.SeraphFor <= 0f || actionId == 16543 && s.SeraphFor > 0f) return null;
        var gauges = JobGaugeManager.Instance();
        if (actionId == Aetherpact && gauges != null && gauges->Scholar.FairyGauge < 10) return null;
        var am = ActionManager.Instance();
        if (am == null) return null;
        return checkRecast && am->IsRecastTimerActive(actionType, actionId) && am->GetCurrentCharges(actionId) == 0 ? NotReady : 0u;
    }
}
