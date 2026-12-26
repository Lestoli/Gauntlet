using System;
using System.Collections.Generic;
using System.Linq;
using AnoMech;
using AnoMech.Core.Game.Party;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game.Character;

namespace Gauntlet.Sim;

// Health for the simulated party, which the base simulator doesn't keep (there a hit is either
// survivable or it isn't). Hits take a share of maximum health, it comes back steadily while a
// healer is alive, and reaching zero is a death. The numbers live in the client's own health
// fields, so the party list and nameplates show them.
public static unsafe class PartyHealth
{
    private static Character* Of(SimCharacter member)
    {
        var obj = Plugin.ObjectTable.SearchById((ulong)member.GameObjectId);
        return obj == null ? null : (Character*)obj.Address;
    }

    public static (uint Health, uint Max) Read(SimCharacter member)
    {
        var chara = Of(member);
        return chara == null ? (0u, 0u) : (chara->Health, chara->MaxHealth);
    }

    // What the hit takes, and the health left; the caller shows the number and handles a death.
    public static (uint Amount, uint Left) Take(SimCharacter member, double hit)
    {
        var amount = Amount(member, hit);
        return (amount, Lose(member, amount));
    }

    // The last hit taken, before barriers: for the headless harness to say what a death was made of.
    public static (uint Amount, double Barrier, uint Health) LastHit;

    // Takes a worked-out amount off, when the hit is seen to land.
    public static uint Lose(SimCharacter member, uint amount, bool neverKills = false)
    {
        var chara = Of(member);
        if (chara == null) return 0;
        LastHit = (amount, PlayerKit.BarrierOn(member), chara->Health);
        amount = PlayerKit.Absorb(member, amount);
        // A hit that only ever hurts (a gaze's damage, say) leaves at least one point.
        if (neverKills && chara->Health > 0 && amount >= chara->Health) amount = chara->Health - 1;
        var left = chara->Health > amount ? chara->Health - amount : 0;
        if (left == 0 && chara->Health > 0 && (PlayerKit.Undying(member) || Kept(member))) left = 1;
        chara->Health = left;
        if (amount > 0 && left > 0) PlayerKit.OnHurt(member);
        return left;
    }

    // A blow meant for everybody and more than anyone could live through (an enrage, a check failed) is under way.
    public static bool Wipe;

    // A bot that stays up whatever hits it.
    public static bool Kept(object member) => !Wipe && member is SimPartyNpc && GauntletCore.Store.BotsNeverDie;

    // Left standing at one point of health.
    public static void Keep(SimCharacter member)
    {
        var chara = Of(member);
        if (chara != null && chara->Health == 0) chara->Health = 1;
    }

    // Whole again (a healer's limit break).
    public static void Fill(SimCharacter member)
    {
        var chara = Of(member);
        if (chara != null && chara->Health > 0) chara->Health = chara->MaxHealth;
    }

    private static readonly Random rolls = new();

    // What an attack has just left on somebody: it doesn't make that same attack hurt more, whose damage only
    // shows a moment after the status does.
    public static readonly HashSet<(ulong Member, uint Status)> JustLeft = [];

    // What a hit of this many points comes to on this member right now, as the game works it out: less what
    // their armour takes off a hit of its kind, less everything they and the boss are under, give or take 5%.
    // magic: true or false for a hit of that kind, null for one of neither. roll: false for what to expect.
    public static uint Amount(SimCharacter member, double hit, bool? magic = null, bool roll = true)
    {
        var chara = Of(member);
        if (chara == null || chara->MaxHealth == 0 || member.HasStatus(Transcendent)) return 0;
        var scale = Math.Clamp(GauntletCore.Store.DamageTakenPercent, 0f, 1000f) / 100f;
        foreach (var (statusId, times) in DamageByStatus)
            if (statusId <= ushort.MaxValue && member.HasStatus((ushort)statusId) && !JustLeft.Contains(((ulong)member.GameObjectId, statusId)) && Applies((ushort)statusId, magic)) scale *= MathF.Max(0f, times);
        // The simulator's own table of tank mitigation, for whatever Gauntlet isn't already
        // counting from the action that gave it (so nothing counts twice).
        foreach (var status in member.ActiveStatuses)
            if (AnoMech.Core.UserActions.Mitigation.ByStatusId.TryGetValue(status.StatusId, out var worth)
                && !PlayerKit.Counts(member, AnoMech.Core.Native.Interfaces.GameDataExtensions.StatusName(AnoMech.Core.Native.Interfaces.Natives.Data, status.StatusId)))
                scale *= 1f - Math.Clamp(worth.Damage + (magic == true ? worth.Magic : magic == false ? worth.Physical : MathF.Min(worth.Magic, worth.Physical)), 0f, 1f);
        scale *= PlayerKit.Scale(member, magic);
        var amount = hit * JobStats.Through(JobStats.JobOf(member), magic) * scale;
        if (roll)
        {
            amount *= 1 + JobStats.Luck * (rolls.NextDouble() * 2 - 1);
        }
        return (uint)Math.Clamp(amount, 0, uint.MaxValue);
    }

    // The share of the most threatened member's health a hit on everyone would take, barriers counted.
    public static double Threat(SimWorld world, double hit, bool? magic, int only = -1)
    {
        var worst = 0.0;
        for (var i = 0; i < 8; i++)
        {
            if (only >= 0 && i != only || world.Party.Get(i) is not { } member || !member.IsAlive()) continue;
            var (_, max) = Read(member);
            if (max > 0) worst = Math.Max(worst, (Amount(member, hit, magic, roll: false) - PlayerKit.BarrierOn(member)) / max);
        }
        return worst;
    }

    // Whether this would kill a member as they stand now.
    public static bool Lethal(SimWorld world, int seat, double hit, bool? magic)
        => world.Party.Get(seat) is { } member && member.IsAlive() && !PlayerKit.Undying(member)
           && Amount(member, hit, magic, roll: false) * (1 + JobStats.Luck) - PlayerKit.BarrierOn(member) >= Read(member).Health;

    // ---- Each seat's health is its job's (JobStats), the player's own included: a hit is the same number for
    // everyone, so what they have to take it with has to be right too. The player's own goes back afterwards.
    private static (nint Address, uint Max)? own;

    private static void SetMax(Character* chara, uint max)
    {
        if (chara == null || max == 0 || chara->MaxHealth == max || chara->MaxHealth == 0) return;
        if (Plugin.ObjectTable.LocalPlayer?.Address == (nint)chara && own == null) own = ((nint)chara, chara->MaxHealth);
        var share = Math.Min(1.0, (double)chara->Health / chara->MaxHealth);
        chara->MaxHealth = max;
        if (chara->Health > 0) chara->Health = (uint)Math.Clamp(Math.Round(share * max), 1, max);
    }

    public static void GiveBack()
    {
        if (own is not { } kept) return;
        own = null;
        if (Plugin.ObjectTable.LocalPlayer is not { } me || me.Address != kept.Address) return;
        var chara = (Character*)me.Address;
        chara->MaxHealth = kept.Max;
        chara->Health = kept.Max;
    }

    // A magic vulnerability does nothing to a physical hit (an auto-attack), nor a physical one to a spell,
    // as in the game; a plain Vulnerability Up takes both.
    private static bool Applies(ushort statusId, bool? magic)
    {
        var name = AnoMech.Core.Native.Interfaces.GameDataExtensions.StatusName(AnoMech.Core.Native.Interfaces.Natives.Data, statusId);
        if (magic == false && name.StartsWith("Magic Vulnerability", StringComparison.OrdinalIgnoreCase)) return false;
        if (magic == true && name.StartsWith("Physical Vulnerability", StringComparison.OrdinalIgnoreCase)) return false;
        return true;
    }

    private static readonly float[] healIn = new float[8];
    private static readonly float[] deadFor = new float[8];

    public static void Reset()
    {
        PlayerKit.Reset();
        HealTest.PutBack();
        expected.Clear();
        Array.Clear(healIn);
        Array.Clear(deadFor);
        Array.Clear(weakUntil);
        Array.Clear(castLeft);
        Array.Clear(swiftAt);
        Array.Fill(raising, -1);
        Array.Fill(acceptIn, -1f);
        Array.Clear(answers);
        Array.Clear(sentHealth);
        sinceVitals = sinceVitalsSent = 0f;
        clock = 0f;
        EndOffer();
    }

    // The fallen get back up after a while, as long as the party hasn't wiped. (Healer bots heal
    // with their own spells, in BotRotation.)
    // A healer bot in the middle of a raise presses nothing else.
    public static bool IsRaising(int seat) => seat is >= 0 and < 8 && raising[seat] >= 0;

    public static void BotCare(SimWorld world, float deltaSeconds)
    {
        PlayerKit.Tick(world, deltaSeconds);
        var store = GauntletCore.Store;
        Raises(world, deltaSeconds);
        SyncVitals(world, deltaSeconds);
    }

    // ---- online: the host's health and barriers, to every other client

    private static readonly uint[] sentHealth = new uint[8];
    private static readonly byte[] sentShield = new byte[8];
    private static float sinceVitals, sinceVitalsSent;

    // At once when anything changed (no more than twenty times a second), and every two seconds regardless.
    private static void SyncVitals(SimWorld world, float deltaSeconds)
    {
        if (Plugin.Multiplayer is not { IsHost: true } session) return;
        sinceVitalsSent += deltaSeconds;
        if ((sinceVitals += deltaSeconds) < 0.05f) return;
        sinceVitals = 0f;
        var health = new uint[8];
        var max = new uint[8];
        var shield = new byte[8];
        var changed = sinceVitalsSent >= 2f;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || !member.IsAlive() || Of(member) is var chara && chara == null) continue;
            health[i] = chara->Health;
            max[i] = chara->MaxHealth;
            shield[i] = chara->ShieldValue;
            changed |= health[i] != sentHealth[i] || shield[i] != sentShield[i];
        }
        if (!changed) return;
        sinceVitalsSent = 0f;
        health.CopyTo(sentHealth, 0);
        shield.CopyTo(sentShield, 0);
        session.GauntletBroadcast(new AnoMech.Multiplayer.GauntletVitalsMessage(health, max, shield, GauntletCore.Store.HealPerPotency));
    }

    // On another player's client: each seat's health and barrier set to the host's, scaled to
    // this client's own maximum for that seat. The dead are left to the packets that kill and raise.
    public static void OnHostVitals(SimWorld world, uint[]? health, uint[]? max, byte[]? shield, float healPercent = 0f)
    {
        if (health is not { Length: 8 } || max is not { Length: 8 } || shield is not { Length: 8 }) return;
        PlayerKit.HostHealPerPotency = float.IsFinite(healPercent) ? healPercent : 0f;
        // The host's number has gone up by a heal of ours: it is in there now.
        if (held is { } before)
            for (var i = 0; i < 8; i++)
            {
                if (max[i] == 0 || before.Max[i] == 0) continue;
                var rise = (double)health[i] / max[i] - (double)before.Health[i] / before.Max[i];
                for (var e = 0; e < expected.Count && rise > 0; e++)
                {
                    if (expected[e].Seat != i || rise < expected[e].Share * 0.5 && health[i] < max[i]) continue;
                    rise -= expected[e].Share;
                    expected.RemoveAt(e--);
                }
            }
        held = (health, max, shield);
        ShowVitals(world, health, max, shield);
    }

    // The host's last word on the party's health and barriers. Status packets carry a barrier of
    // their own (none, usually) and would blank it here until the host next sends one.
    private static (uint[] Health, uint[] Max, byte[] Shield)? held;

    // This client's own heals the host has not answered yet, as shares of each member's health: shown at once
    // rather than a round trip later, and dropped if the host doesn't bear them out.
    private static readonly List<(int Seat, double Share, long Until)> expected = new();

    public static void Expect(SimWorld world, SimCharacter member, uint amount)
    {
        var chara = Of(member);
        if (chara == null || chara->MaxHealth == 0 || amount == 0) return;
        for (var i = 0; i < 8; i++)
            if (ReferenceEquals(world.Party.Get(i), member)) expected.Add((i, (double)amount / chara->MaxHealth, Environment.TickCount64 + 800));
    }

    // Every frame, on every client of a run.
    public static void KeepShown(SimWorld world, float deltaSeconds)
    {
        if (Plugin.Multiplayer is { GauntletIsPeer: true }) PlayerKit.PeerTick(world, deltaSeconds);
        else
        {
            expected.Clear();
            for (var i = 0; i < 8; i++)
                if (world.Party.Get(i) is { } member && !HealTest.IsDummy(member) && JobStats.JobOf(member) is not 0 and var job) SetMax(Of(member), JobStats.MaxHealth(job));
        }
        expected.RemoveAll(e => e.Until < Environment.TickCount64);
        if (Plugin.Multiplayer is not { GauntletIsPeer: true }) held = null;
        else if (held is { } last) ShowVitals(world, last.Health, last.Max, last.Shield);
        MirrorToPartyList(world);
    }

    // The game keeps the party list's numbers apart from the characters', and brings them up to date
    // from packets alone. Health written straight to a character (regens, the host's vitals, and on
    // another player's client their own heals, whose packets it skips) has to be copied over.
    private static void MirrorToPartyList(SimWorld world)
    {
        var groups = FFXIVClientStructs.FFXIV.Client.Game.Group.GroupManager.Instance();
        if (groups == null) return;
        var count = Math.Min((int)groups->MainGroup.MemberCount, 8);
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member) continue;
            var chara = Of(member);
            if (chara == null || chara->MaxHealth == 0) continue;
            var entity = member.GameObjectId.ObjectId;
            for (var slot = 0; slot < count; slot++)
            {
                ref var listed = ref groups->MainGroup.PartyMembers[slot];
                if (listed.EntityId != entity) continue;
                if (listed.CurrentHP != chara->Health) listed.CurrentHP = chara->Health;
                if (listed.MaxHP != chara->MaxHealth) listed.MaxHP = chara->MaxHealth;
                break;
            }
        }
    }

    private static void ShowVitals(SimWorld world, uint[] health, uint[] max, byte[] shield)
    {
        for (var i = 0; i < 8; i++)
        {
            if (max[i] == 0 || health[i] == 0 || world.Party.Get(i) is not { } member) continue;
            var chara = Of(member);
            if (chara == null || chara->MaxHealth == 0 || chara->Health == 0) continue;
            SetMax(chara, max[i]);
            var share = (double)Math.Min(health[i], max[i]) / max[i];
            foreach (var e in expected) if (e.Seat == i) share += e.Share;
            var scaled = (uint)Math.Clamp(share * chara->MaxHealth, 1.0, chara->MaxHealth);
            if (chara->Health != scaled) chara->Health = scaled;
            var barrier = Math.Min(shield[i], (byte)100);
            if (chara->ShieldValue != barrier) chara->ShieldValue = barrier;
        }
    }

    // ---- online: raises offered to, and cast by, the other players

    // Per seat held by another player: their answer to the raise they were offered, once it arrives.
    private static readonly bool?[] answers = new bool?[8];

    public static void OnPeerAnswer(int seat, bool accept)
    {
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] raise answer from seat {seat}: {(accept ? "accept" : "decline")} (offer open: {seat is >= 0 and < 8 && acceptIn[seat] >= 0f}).");
        if (seat is >= 0 and < 8 && acceptIn[seat] >= 0f) answers[seat] = accept;
    }

    // On another player's client: the host raised the member in this seat (this client's own
    // player included). Without this the seat stays dead here and stands still for good.
    public static void OnHostRaised(SimWorld world, int seat)
    {
        if (seat is < 0 or > 7 || world.Party.Get(seat) is not { } member) return;
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] seat {seat} raised by the host (dead here: {member.Dead}).");
        if (member.Dead) member.RaiseUp();
        if (member == world.Party.Player) EndOffer();
    }

    // On the offered player's own client: the host says a raise is waiting (or no longer is).
    public static void OnHostOffer(string by, string with, float seconds)
    {
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] raise offer from the host: by '{by}' with '{with}', {seconds:0}s.");
        if (by.Length == 0 || seconds <= 0f) { EndOffer(); return; }
        playerAnswer = null;
        RaiseOfferedBy = by;
        RaiseOfferedWith = with.Length > 0 ? with : "Raise";
        RaiseOfferLeft = seconds;
        NativePromptSeen = false;
    }

    // On another player's client nothing else counts the offer down.
    public static void PeerTick(float deltaSeconds)
    {
        if (RaiseOfferedBy == null || Plugin.Multiplayer is not { GauntletIsPeer: true }) return;
        if ((RaiseOfferLeft -= deltaSeconds) <= 0f) EndOffer();
    }

    private static readonly System.Collections.Generic.HashSet<uint> RaiseActions = [125, 173, 3603, 24287, 7523];

    // A player (this one, or on the host another one) cast a raise on a fallen member.
    public static bool PlayerRaise(SimWorld world, SimCharacter caster, uint actionId, ulong targetObjectId)
    {
        if (!RaiseActions.Contains(actionId) || !caster.IsAlive()) return false;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { Dead: true } fallen || (ulong)fallen.GameObjectId != targetObjectId || acceptIn[i] >= 0f) continue;
            Offer(caster, fallen, i, actionId, show: false);
            return true;
        }
        return false;
    }

    private static string NameOf(SimCharacter member)
        => member is SimPartyNpc npc ? npc.DisplayName : Plugin.ObjectTable.SearchById((ulong)member.GameObjectId)?.Name.TextValue ?? "A party member";

    private static void EndOfferFor(SimWorld world, int seat)
    {
        answers[seat] = null;
        if (world.Party.Get(seat) == world.Party.Player) EndOffer();
        else Plugin.Multiplayer?.GauntletBroadcast(new AnoMech.Multiplayer.GauntletRaiseOfferMessage(seat, "", "", 0f));
    }

    // The running fight's vulnerabilities: status id to how many times the damage.
    public static System.Collections.Generic.Dictionary<uint, float> DamageByStatus = new();

    public const ushort Transcendent = 418, Weakness = 43, BrinkOfDeath = 44, RaiseOffered = 148;
    private const float RaiseCast = 8f, SwiftcastRecast = 60f, WeaknessSeconds = 100f, AcceptAfter = 1.5f;
    private static float clock;
    private static readonly float[] weakUntil = new float[8];
    // Per raiser: who they are raising and how long the cast has left; when Swiftcast is back.
    private static readonly int[] raising = [-1, -1, -1, -1, -1, -1, -1, -1];
    private static readonly float[] castLeft = new float[8];
    private static readonly float[] swiftAt = new float[8];
    // Per fallen member: seconds until they take the raise they have been given, or -1.
    private static readonly float[] acceptIn = [-1, -1, -1, -1, -1, -1, -1, -1];

    // Set while the local player has a raise waiting on their answer: who cast it.
    public static string? RaiseOfferedBy { get; private set; }
    public static string RaiseOfferedWith { get; private set; } = "";
    public static float RaiseOfferLeft { get; private set; }
    private static bool? playerAnswer;
    private static readonly System.Numerics.Vector3?[] raisedAt = new System.Numerics.Vector3?[8];
    // Whether the game's own yes/no window came up for the offer; the plugin's stand-in only shows if it didn't.
    public static bool NativePromptSeen { get; private set; }

    public static void HookPrompt()
    {
        Plugin.AddonLifecycle.RegisterListener(Dalamud.Game.Addon.Lifecycle.AddonEvent.PostSetup, "SelectYesno", OnPrompt);
        Plugin.AddonLifecycle.RegisterListener(Dalamud.Game.Addon.Lifecycle.AddonEvent.PostReceiveEvent, "SelectYesno", OnPrompt);
    }

    public static void UnhookPrompt() => Plugin.AddonLifecycle.UnregisterListener(OnPrompt);

    // The server would hear the answer; here nobody does, so the click itself is the answer.
    private static void OnPrompt(Dalamud.Game.Addon.Lifecycle.AddonEvent type, Dalamud.Game.Addon.Lifecycle.AddonArgTypes.AddonArgs args)
    {
        if (RaiseOfferedBy == null) return;
        if (type == Dalamud.Game.Addon.Lifecycle.AddonEvent.PostSetup) { NativePromptSeen = true; return; }
        if (args is not Dalamud.Game.Addon.Lifecycle.AddonArgTypes.AddonReceiveEventArgs click || (int)click.AtkEventType != 25) return;
        if (click.EventParam == 0) AnswerRaise(true);
        else if (click.EventParam == 1) AnswerRaise(false);
    }
    public static void AnswerRaise(bool accept)
    {
        // On someone else's run the answer goes to the host, who does the raising.
        if (Plugin.Multiplayer is { GauntletIsPeer: true } session)
        {
            session.GauntletAnswerRaise(accept);
            EndOffer();
            return;
        }
        playerAnswer = accept;
    }
    private static void EndOffer() { RaiseOfferedBy = null; playerAnswer = null; }

    private static uint RaiseAction(byte job) => job switch { 24 => 125u, 28 => 173u, 27 => 173u, 33 => 3603u, 40 => 24287u, 35 => 7523u, _ => 0u };

    // Raising as the game does it: a healer (or a summoner or red mage) spends Swiftcast on it when
    // it is up and otherwise stands through the 8s cast; the fallen gets the offer, takes it, and
    // is back where they fell on low health, untouchable for 5s and with Weakness for 100s, or
    // Brink of Death if they were still weak when they died.
    private static void Raises(SimWorld world, float deltaSeconds)
    {
        var store = GauntletCore.Store;
        if (store.RaiseAfterSeconds <= 0f) return;
        clock += deltaSeconds;
        var notice = MathF.Min(store.RaiseAfterSeconds, 2f);

        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { Dead: true } fallen) { deadFor[i] = 0f; acceptIn[i] = -1f; continue; }
            deadFor[i] += deltaSeconds;
            if (acceptIn[i] < 0f) continue;
            if (fallen is not SimPartyNpc)
            {
                // A person answers for themselves, this client's by its own prompt and anyone
                // else's by a message from theirs; the offer lapses with its status.
                var local = fallen == world.Party.Player;
                var answer = local ? playerAnswer : answers[i];
                acceptIn[i] -= deltaSeconds;
                if (local) RaiseOfferLeft = acceptIn[i];
                if (answer == true) { acceptIn[i] = -1f; EndOfferFor(world, i); GetUp(fallen, i); }
                else if (answer == false || acceptIn[i] <= 0f)
                {
                    acceptIn[i] = -1f;
                    deadFor[i] = 0f;
                    Strip(fallen, RaiseOffered);
                    EndOfferFor(world, i);
                }
                continue;
            }
            if ((acceptIn[i] -= deltaSeconds) > 0f) continue;
            acceptIn[i] = -1f;
            GetUp(fallen, i);
        }

        var anyRaiser = false;
        for (var seat = 0; seat < 8; seat++)
        {
            var raiser = world.Party.Get(seat) as SimPartyNpc;
            var action = raiser != null && raiser.IsAlive() ? RaiseAction(raiser.ClassJob) : 0u;
            if (raiser == null || action == 0)
            {
                raising[seat] = -1;
                continue;
            }
            anyRaiser = true;
            if (raising[seat] >= 0)
            {
                var target = world.Party.Get(raising[seat]);
                if (target is not { Dead: true } || acceptIn[raising[seat]] >= 0f)
                {
                    raiser.Casting.Cancel(AnoMech.Core.Game.CastCancelReason.Interrupted);
                    raising[seat] = -1;
                    continue;
                }
                if ((castLeft[seat] -= deltaSeconds) > 0f) continue;
                Offer(raiser, target, raising[seat], action);
                raising[seat] = -1;
                continue;
            }
            // Someone down long enough to have been noticed, whom nobody is already on.
            var pick = -1;
            for (var i = 0; i < 8 && pick < 0; i++)
                if (world.Party.Get(i) is { Dead: true } && deadFor[i] >= notice && acceptIn[i] < 0f && Array.IndexOf(raising, i) < 0) pick = i;
            if (pick < 0 || world.Party.Get(pick) is not { } chosen) continue;
            raiser.Face(chosen.Position);
            if (clock >= swiftAt[seat])
            {
                swiftAt[seat] = clock + SwiftcastRecast;
                raiser.PlayAction(7561);
                Offer(raiser, chosen, pick, action);
                continue;
            }
            raising[seat] = pick;
            castLeft[seat] = RaiseCast;
            healIn[seat] = RaiseCast + 0.5f;
            raiser.Casting.NativeCast(action, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0f, RaiseCast, true, targetId: chosen.GameObjectId);
        }

        // Nobody left who can raise: so a practice run doesn't just end there, the fallen get up
        // on their own after a long wait.
        if (!anyRaiser)
            for (var i = 0; i < 8; i++)
                if (world.Party.Get(i) is { Dead: true } stuck && deadFor[i] >= 20f) GetUp(stuck, i);
    }

    // show: play the raise from the raiser (a bot's; a player's own action has already been shown).
    private static void Offer(SimCharacter raiser, SimCharacter target, int targetSeat, uint action, bool show = true)
    {
        if (show && raiser is SimPartyNpc bot)
            bot.Casting.NativeActionEffect(action, 0.6f, (ushort)action, 0, FFXIVClientStructs.FFXIV.Client.Game.ActionType.Action, 0,
                animationTargetId: target.GameObjectId, targets: [new AnoMech.Core.Native.Interfaces.ActionEffectTarget(target.GameObjectId)]);
        // Sourced from the raiser: that is what the client's own revive prompt reads to name them.
        target.AddStatus(RaiseOffered, 60f, null, raiser.GameObjectId);
        acceptIn[targetSeat] = AcceptAfter;
        raisedAt[targetSeat] = raiser.Position;
        if (target is not SimPartyNpc)
        {
            acceptIn[targetSeat] = 60f;
            answers[targetSeat] = null;
            var with = AnoMech.Core.Native.Interfaces.Natives.Data.Action(action)?.Name ?? "Raise";
            if (Plugin.Game?.World.Party.Player == target)
            {
                playerAnswer = null;
                RaiseOfferedBy = NameOf(raiser);
                RaiseOfferedWith = with;
                RaiseOfferLeft = 60f;
                NativePromptSeen = false;
            }
            // Another player's: their own client puts the question to them.
            else Plugin.Multiplayer?.GauntletBroadcast(new AnoMech.Multiplayer.GauntletRaiseOfferMessage(targetSeat, NameOf(raiser), with, 60f));
        }
    }

    // Takes a status off whoever put it on: the simulator looks a status up by its source too,
    // so one given with a caster is not found (and stays) when asked for without it.
    public static void Strip(SimCharacter member, ushort statusId)
    {
        foreach (var held in System.Linq.Enumerable.ToList(System.Linq.Enumerable.Where(member.ActiveStatuses, s => s.StatusId == statusId)))
            member.RemoveStatus(statusId, null, held.SourceObject);
    }

    // Transcendent ends the moment its holder acts, as in the game.
    public static void Acted(SimCharacter member)
    {
        if (member.HasStatus(Transcendent)) Strip(member, Transcendent);
    }

    private static void GetUp(SimCharacter fallen, int seat)
    {
        Strip(fallen, RaiseOffered);
        // You come back beside whoever raised you, where they stood when they did it.
        if (raisedAt[seat] is { } beside) fallen.TeleportTo(new AnoMech.Core.Game.Placement(beside, fallen.Rotation));
        raisedAt[seat] = null;
        fallen.RaiseUp();
        // Every other client holds them as dead until told: a dead seat stops following its player.
        Plugin.Multiplayer?.GauntletBroadcast(new AnoMech.Multiplayer.GauntletRaisedMessage(seat));
        // Again once they are up: taken off the dead, the client can be left still showing it.
        Strip(fallen, RaiseOffered);
        deadFor[seat] = 0f;
        var chara = Of(fallen);
        if (chara != null && chara->MaxHealth > 0) chara->Health = Math.Max(1u, chara->MaxHealth / 4);
        fallen.AddStatus(Transcendent, 5f);
        fallen.AddStatus(clock < weakUntil[seat] ? BrinkOfDeath : Weakness, WeaknessSeconds);
        weakUntil[seat] = clock + WeaknessSeconds;
    }

    // Rescue: the party member it was cast on is pulled to its caster, as a forced move (which
    // their own client plays when a person sits in that seat).
    public const uint RescueAction = 7571;

    public static void Rescue(SimWorld world, SimCharacter caster, uint actionId, ulong targetObjectId)
    {
        if (actionId != RescueAction) return;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || (ulong)member.GameObjectId != targetObjectId || member == caster || !member.IsAlive()) continue;
            var to = caster.Position - member.Position;
            var distance = MathF.Sqrt(to.X * to.X + to.Z * to.Z);
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] Rescue: seat {i} pulled {distance:0.0}y.");
            if (distance > 1.5f) member.Push(MathF.Atan2(to.X, to.Z), distance - 1f, 0.6f);
            return;
        }
    }

    // What Weakness or Brink of Death leaves of someone's damage.
    public static double WeaknessFactor(SimCharacter member)
        => member.HasStatus(BrinkOfDeath) ? 0.5 : member.HasStatus(Weakness) ? 0.75 : 1.0;

    public static void Regenerate(SimWorld world, float deltaSeconds)
    {
        // Gone: the party no longer regains health by itself beyond the 1% a tick in PlayerKit.Tick.
        return;
#pragma warning disable CS0162
        // It stands in for what healer bots would be casting between their plain heals, so only
        // bots give it: a healer seat a real player sits in heals with that player's own spells,
        // and with both healers played there is none.
        var bots = (world.Party.Get(PartyRole.RegenHealer) is SimPartyNpc regenBot && regenBot.IsAlive() ? 1 : 0)
            + (world.Party.Get(PartyRole.ShieldHealer) is SimPartyNpc shieldBot && shieldBot.IsAlive() ? 1 : 0);
        if (bots == 0) return;
        var share = Math.Clamp(GauntletCore.Store.RegenPercentPerSecond, 0f, 100f) / 100f * deltaSeconds * bots / 2f;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || !member.IsAlive()) continue;
            var chara = Of(member);
            if (chara == null || chara->Health == 0 || chara->Health >= chara->MaxHealth) continue;
            chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + Math.Max(1.0, chara->MaxHealth * (double)share));
        }
    }
}
