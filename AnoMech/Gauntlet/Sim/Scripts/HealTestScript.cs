using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using AnoMech.Core.SimObjects;
using Gauntlet.Engine;
using Gauntlet.Model;

namespace Gauntlet.Sim.Scripts;

// Healing practice: one hit after another from a boss that never dies, drawn at random from the kinds that
// are switched on, each kind once before any comes round again. The numbers are of the same size as the
// level 100 fights' (shares of maximum health before mitigation, taken from Dancing Mad's own hits). The
// bots stand where each hit wants them, the tanks and the party mitigate as in a fight, and a bot in the
// other healer's seat leaves the healing alone unless told otherwise.
public sealed class HealTestScript(ScriptContext context) : FightScriptBase(context)
{
    // Kokytos's own attacks, for their casts and animations.
    private const int AugurCast = 33100, Augur = 33101, Surge = 33051, Fist = 33135, DualityCast = 33105, DualityFire = 33106, DualityWind = 33107,
        DemolishCast = 33133, Demolish = 33134, Meld = 33152, Unseen = 7;
    private const uint StackMark = 62, SpreadMark = 139, BusterMark = 218, TwinBusterMark = 468;
    // Non-tanks take the first number, tanks the second.
    private const float RaidwideDps = 65f, RaidwideTank = 42f, HeavyDps = 92f, HeavyTank = 60f, BleedDps = 35f, BleedTank = 22f, BleedTickDps = 9f, BleedTickTank = 6f,
        QuickDps = 24f, QuickTank = 15f, BusterTank = 115f, TwinTank = 60f, StackShare = 55f, SpreadDps = 70f, SpreadTank = 40f, PickedDps = 85f, DoomDps = 70f;
    private const float DoomSeconds = 10f, Lead = 5f;

    private readonly List<string> bag = [];
    private readonly List<(float Lands, MechanicDef Hit)> coming = [];
    private uint bleeding, doom;

    protected override void Reset()
    {
        bag.Clear();
        coming.Clear();
        bleeding = StatusNamed("Bleeding", 2088);
        doom = StatusNamed("Doom", 210);
        HealTest.Begin(World);
        GauntletCore.HealTestWindow.IsOpen = true;
        BotRotation.ExtraUpcoming = within => coming.Where(c => c.Lands >= Now && c.Lands <= Now + within).Select(c => (c.Lands - Now, c.Hit)).ToList();
        World.Announce(HealTest.Dummies ? "Healing dummy: nothing will hit you. Heal the tank." : "Healing practice: the first hit comes in about ten seconds.");
    }

    protected override void Schedule()
    {
        Home();
        if (!HealTest.Dummies) At(Now + 6f, NextHit);
        At(Now, Watch);
    }

    private float watched;

    // Every frame or so: the measurements, and whether the bot healer keeps its hands off.
    private void Watch()
    {
        var since = watched > 0f && Now > watched ? Now - watched : 0f;
        watched = Now;
        var person = World.Party.Get(2) is { } first && first is not SimPartyNpc || World.Party.Get(3) is { } second && second is not SimPartyNpc;
        BotRotation.HealersHold = HealTest.Dummies || person && !GauntletCore.Store.HealTestCoHealer;
        HealTest.HoldDummies(MathF.Min(since, 1f));
        HealTest.Tick(MathF.Min(since, 1f));
        coming.RemoveAll(c => c.Lands < Now - 1f);
        After(0.05f, Watch);
    }

    private void NextHit()
    {
        var gap = Math.Clamp(GauntletCore.Store.HealTestGap, 2f, 60f);
        var allowed = HealTest.Kinds.Where(k => !GauntletCore.Store.HealTestOff.Contains(k)).ToList();
        if (allowed.Count == 0)
        {
            HealTest.Coming = "Every kind of hit is switched off.";
            After(2f, NextHit);
            return;
        }
        bag.RemoveAll(k => !allowed.Contains(k));
        if (bag.Count == 0) bag.AddRange(Shuffled(allowed));
        var kind = bag[0];
        bag.RemoveAt(0);
        // How long after its last hit the party is through with it.
        var lasts = Throw(kind);
        After(lasts, () => { HealTest.Coming = ""; Home(); });
        After(lasts + gap, NextHit);
    }

    private string MainTank => Ctx.Aggro() is { } holder && Seat(holder) is { Alive: true } ? holder : Seat("T1") is { Alive: true } ? "T1" : "T2";

    // Between hits: the tank on the boss in front, everyone else behind it.
    private void Home()
    {
        var tank = MainTank;
        foreach (var slot in Seats) Go(slot, slot == tank ? Pt(0f, 10.5f) : Pt(180f, 9f));
    }

    private float Throw(string kind)
    {
        HealTest.MinimumRound = 0f;
        switch (kind)
        {
            case "Raidwide": return Raidwide(kind, RaidwideDps, RaidwideTank);
            case "Heavy raidwide": return Raidwide(kind, HeavyDps, HeavyTank);
            case "Raidwide with a bleed": return Bleed(kind);
            case "Five quick raidwides": return Quick(kind);
            case "Tank buster": return Buster(kind);
            case "Buster on both tanks": return Twins(kind);
            case "Party stack": return Stacks(kind, Shuffled(Alive().Where(a => a.Slot is not ("T1" or "T2")).Select(a => a.Slot)).Take(1).ToList());
            case "Healer stacks": return Stacks(kind, Seats.Where(s => s is "H1" or "H2" && Seat(s) is { Alive: true }).ToList());
            case "Spread": return Spread(kind);
            case "Two players hit hard": return Picked(kind, false);
            default: return Picked(kind, true);
        }
    }

    // ---- what the bots are told is coming (BotRotation.LookAhead)
    private void Expect(float lands, float percent) => coming.Add((lands, new MechanicDef { Name = "raidwide", AoeSize = 60f, DamagePercent = percent }));
    private void ExpectOn(float lands, string tank, float percent)
        => coming.Add((lands, new MechanicDef { Name = "buster", PlayerNames = [tank], AoeSize = 1f, DamagePercent = percent, TankDamagePercent = percent }));

    private static bool IsTank(Actor a) => a.Slot is "T1" or "T2";

    private void Everyone(int action, string name, float dps, float tank)
        => H.Strike(action, Middle, 0f, false, Alive().Select(a => (a, IsTank(a) ? tank : dps)).ToList(), name);

    private float Raidwide(string kind, float dps, float tank)
    {
        HealTest.Coming = kind;
        H.BossCast(AugurCast, Lead);
        Expect(Now + Lead, dps);
        After(Lead, () => { HealTest.Landed(kind, "everyone"); Everyone(Augur, kind, dps, tank); });
        return Lead;
    }

    private float Bleed(string kind)
    {
        const float seconds = 15f;
        HealTest.Coming = kind;
        H.BossCast(AugurCast, Lead);
        Expect(Now + Lead, 60f);
        After(Lead, () =>
        {
            HealTest.Landed(kind, "everyone");
            HealTest.MinimumRound = seconds + 0.5f;
            Everyone(Augur, kind, BleedDps, BleedTank);
            After(0.9f, () => { if (bleeding != 0) foreach (var a in Alive()) H.ApplyStatus(a, bleeding, 0, seconds, kind); });
            for (var t = 3f; t <= seconds; t += 3f) After(t + 0.9f, () => Everyone(Unseen, kind, BleedTickDps, BleedTickTank));
        });
        // The next one may start before the bleed is quite over.
        return Lead + 9f;
    }

    private float Quick(string kind)
    {
        HealTest.Coming = kind;
        H.BossCast(AugurCast, Lead);
        Expect(Now + Lead, 100f);
        for (var i = 0; i < 5; i++)
        {
            var first = i == 0;
            After(Lead + 1.1f * i, () =>
            {
                if (first) { HealTest.Landed(kind, "everyone"); HealTest.MinimumRound = 5.6f; }
                Everyone(Surge, kind, QuickDps, QuickTank);
            });
        }
        return Lead + 4.4f;
    }

    private float Buster(string kind)
    {
        var tank = MainTank;
        HealTest.Coming = $"{kind} on {tank}";
        if (Seat(tank) is { Alive: true } marked) H.Lockon(marked, BusterMark);
        H.BossCast(Fist, Lead);
        ExpectOn(Now + Lead, tank, BusterTank);
        After(Lead, () =>
        {
            if (Seat(tank) is not { Alive: true } struck) return;
            HealTest.Landed(kind, tank);
            H.Strike(Fist, struck.Position, 0f, true, [(struck, BusterTank)], kind);
        });
        return Lead;
    }

    private float Twins(string kind)
    {
        var main = MainTank;
        var off = main == "T1" ? "T2" : "T1";
        HealTest.Coming = kind;
        foreach (var tank in new[] { main, off })
        {
            if (Seat(tank) is { Alive: true } marked) H.Lockon(marked, TwinBusterMark);
            ExpectOn(Now + Lead, tank, 2f * TwinTank);
        }
        After(1.5f, () => Go(off, Pt(90f, 10.5f)));
        H.BossCast(DualityCast, Lead);
        for (var i = 0; i < 2; i++)
        {
            var first = i == 0;
            After(Lead + 2.3f * i, () =>
            {
                if (first) { HealTest.Landed(kind, "T1, T2"); HealTest.MinimumRound = 3.4f; }
                if (Seat(main) is { Alive: true } a) H.Strike(DualityFire, a.Position, 0f, false, [(a, TwinTank)], kind);
                if (Seat(off) is { Alive: true } b) H.Strike(DualityWind, b.Position, 0f, false, [(b, TwinTank)], kind);
            });
        }
        return Lead + 2.3f;
    }

    // One stack for the party, or one on each healer for a light party each. Shared by whoever stands in it,
    // so one short hurts more.
    private float Stacks(string kind, List<string> on)
    {
        if (on.Count == 0) return 0.5f;
        HealTest.Coming = on.Count == 1 ? $"{kind} on {on[0]}" : kind;
        var living = Alive().Count;
        foreach (var slot in on)
            if (Seat(slot) is { } marked) H.Lockon(marked, StackMark);
        H.BossCast(DemolishCast, Lead);
        string Goes(string slot) => on.Count == 1 ? on[0] : slot is "T1" or "H1" or "D1" or "D3" ? on[0] : on[^1];
        // Two stacks: a healer who is a bot takes their group's side; a person's group comes to them.
        if (on.Count > 1)
            After(1.5f, () => { for (var i = 0; i < on.Count; i++) Go(on[i], Pt(i == 0 ? 270f : 90f, 9f)); });
        // In at the last moment, then along with whoever it is on.
        for (var t = Lead - 2.6f; t < Lead - 0.2f; t += 0.4f)
            After(t, () =>
            {
                foreach (var slot in Seats)
                    if (!on.Contains(slot) && Seat(Goes(slot)) is { Alive: true } centre) Go(slot, centre.Position);
            });
        After(Lead, () =>
        {
            HealTest.Landed(kind, string.Join(", ", on));
            var whole = StackShare * MathF.Max(2f, (float)living / on.Count);
            foreach (var slot in on)
                if (Seat(slot) is { Alive: true } centre) Blast(Circle(kind, 6f, whole, split: true), Demolish, centre.Position, 0f);
        });
        return Lead + 0.4f;
    }

    // Everyone to their own spot, by party list number: 1 north, 2 east, 3 west, 4 south, then south-west,
    // south-east, north-west, north-east.
    private float Spread(string kind)
    {
        float[] bearings = [0f, 90f, 270f, 180f, 225f, 135f, 315f, 45f];
        HealTest.Coming = kind;
        foreach (var a in Alive()) H.Lockon(a, SpreadMark);
        H.BossCast(DemolishCast, Lead);
        After(Lead - 2.8f, () => { for (var i = 0; i < 8; i++) Go(Seats[i], Pt(bearings[i], 11f)); });
        After(Lead, () =>
        {
            HealTest.Landed(kind, "everyone");
            foreach (var centre in Alive())
            {
                var caught = Alive().Where(a => Flat(a.Position, centre.Position) <= 5f).Select(a => (a, IsTank(a) ? SpreadTank : SpreadDps)).ToList();
                H.Strike(Meld, centre.Position, 0f, false, caught, kind);
            }
        });
        return Lead + 0.4f;
    }

    // Two who are not tanks, hit on their own; with doom, dead when it runs out unless healed to full.
    private float Picked(string kind, bool doomed)
    {
        var on = Shuffled(Alive().Where(a => !IsTank(a)).Select(a => a.Slot)).Take(2).ToList();
        if (on.Count == 0) return 0.5f;
        HealTest.Coming = $"{kind} on {string.Join(" and ", on)}";
        H.BossCast(AugurCast, Lead);
        After(Lead, () =>
        {
            HealTest.Landed(kind, string.Join(", ", on));
            foreach (var slot in on)
            {
                if (Seat(slot) is not { Alive: true } struck) continue;
                H.Strike(Meld, struck.Position, 0f, false, [(struck, doomed ? DoomDps : PickedDps)], kind);
                if (doomed) After(1f, () => Doom(slot, Now + DoomSeconds));
            }
        });
        return Lead + (doomed ? 4f : 0f);
    }

    private void Doom(string slot, float ends)
    {
        if (Seat(slot) is not { Alive: true, Handle: SimCharacter } struck) return;
        if (doom != 0) H.ApplyStatus(struck, doom, 0, ends - Now, "Doom");
        Check();

        void Check()
        {
            if (Seat(slot) is not { Alive: true, Handle: SimCharacter now } still) return;
            var (health, max) = PartyHealth.Read(now);
            if (max > 0 && health >= max * 0.99f)
            {
                if (doom != 0) H.RemoveStatus(still, doom);
                return;
            }
            if (Now >= ends) { H.Kill(still, "Doom"); return; }
            After(0.1f, Check);
        }
    }
}
