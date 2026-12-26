using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using System.Text.RegularExpressions;
using AnoMech;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game.Character;

namespace Gauntlet.Sim;

// What the player's own healing and defensive actions do, read from each action's tooltip as the
// game words it, so that it covers every job without a table per action: heals and heals over
// time, barriers, damage-taken reductions on self, a target or the party, the damage-dealt
// reductions put on the boss, and turning damage dealt into health. The simulator underneath only
// knows a short list of tank actions; everything here is kept by Gauntlet itself.
public static unsafe class PlayerKit
{
    public enum Scope { Self, Target, Party, Enemy }

    private sealed record Kit(string Name, int Cure, int HotCure, float HotSeconds, float All, float Physical, float Magic, float MitSeconds, Scope MitScope,
        float EnemyPhysical, float EnemyMagic, float EnemySeconds, float ShieldOfMaxHp, float ShieldOfHeal, float ShieldSeconds, float Lifesteal, float LifestealSeconds,
        Scope HealScope, float Reach, ushort StatusId, int ShieldPotency = 0,
        float HealDone = 0f, bool HealDoneParty = false, float HealReceived = 0f, float HealBuffSeconds = 0f);

    private sealed class Effect { public string Name = ""; public float All, Physical, Magic, Until; }
    // Again: how many more times the barrier comes back once used up (Haima), each at Full; what is left of
    // them when it runs out heals for AtEnd each.
    private sealed class Shield { public string Name = ""; public double Hp, Full, AtEnd; public float Until; public SimCharacter? By; public int Again; }
    private sealed class Hot { public string Name = ""; public double PerTick; public int Potency; public float Until; public SimCharacter? By; }

    private static readonly Dictionary<uint, Kit?> kits = new();
    private static readonly Dictionary<ulong, List<Effect>> effects = new();
    private static readonly Dictionary<ulong, List<Shield>> shields = new();
    private static readonly Dictionary<ulong, List<Hot>> hots = new();
    private static readonly List<Effect> onBoss = new();
    // Per member: the share of their damage that comes back as health, and until when.
    private static readonly Dictionary<ulong, (float Share, float Until)> lifesteals = new();
    private static float clock, sinceTick;

    // ---- Healing made stronger: by its caster's buffs (healing magic potency) and by what the
    // one healed is under (HP recovery via healing actions).
    private sealed class HealBuff { public string Name = ""; public float Factor; public float Until; public bool Done; }
    private static readonly Dictionary<ulong, List<HealBuff>> healBuffs = new();
    private static readonly Regex HealDoneText = new(@"[Ii]ncreas(?:es|ing) healing magic potency(?: of [^.\n]{0,50}?)? by (\d+)%", RegexOptions.Compiled);
    private static readonly Regex HealReceivedText = new(@"[Ii]ncreas(?:es|ing) (?:the )?HP recover(?:y|ed)(?: via| by)? healing actions(?: on self| for a party member or self)? by (\d+)%", RegexOptions.Compiled);

    // A healer's "healing magic potency" is in their spells alone, not their abilities (Zoe does nothing for
    // Ixochole); what the one healed is under counts for every heal.
    private static double HealScale(SimCharacter healer, SimCharacter healed, bool spell)
    {
        var scale = 1.0;
        if (spell && healBuffs.TryGetValue((ulong)healer.GameObjectId, out var mine))
            foreach (var b in mine) if (b.Done && b.Until > clock) scale *= b.Factor;
        if (healBuffs.TryGetValue((ulong)healed.GameObjectId, out var theirs))
            foreach (var b in theirs) if (!b.Done && b.Until > clock) scale *= b.Factor;
        return scale;
    }

    private static void AddHealBuff(SimCharacter member, string name, float factor, float seconds, bool done)
    {
        var list = ListFor(healBuffs, member);
        list.RemoveAll(b => b.Name == name && b.Done == done);
        list.Add(new HealBuff { Name = name, Factor = factor, Until = clock + MathF.Max(1f, seconds), Done = done });
    }

    // ---- Heals that wait for something: health falling below half or the effect running out
    // (Excogitation), the end of the effect (Exaltation, Earthly Star), each hit taken (Liturgy
    // of the Bell), each attack landed (Bloodwhetting).
    private enum Wait { LowOrEnd, End, Hurt, Deal }
    private sealed class Trigger { public string Name = ""; public Wait Wait; public int Potency; public float Until, NextAt; public int Stacks = 1; public bool Party; public SimCharacter? Healer; }
    private static readonly Dictionary<ulong, List<Trigger>> triggers = new();
    private static SimWorld? lastWorld;
    private static readonly Dictionary<string, (Wait Wait, int Potency, float Seconds, int Stacks, bool Party, bool OnTarget)> TriggerKits = new(StringComparer.OrdinalIgnoreCase)
    {
        ["Excogitation"] = (Wait.LowOrEnd, 800, 45f, 1, false, true),
        ["Heart of Corundum"] = (Wait.LowOrEnd, 900, 20f, 1, false, true),
        ["Shadowed Vigil"] = (Wait.LowOrEnd, 1200, 20f, 1, false, false),
        ["Exaltation"] = (Wait.End, 500, 8f, 1, false, true),
        ["Horoscope"] = (Wait.End, 200, 10f, 1, true, false),
        ["Earthly Star"] = (Wait.End, 720, 10f, 1, true, false),
        ["Macrocosmos"] = (Wait.End, 200, 15f, 1, true, false),
        ["Liturgy of the Bell"] = (Wait.Hurt, 400, 20f, 5, true, false),
        ["Tengentsu"] = (Wait.Hurt, 200, 4f, 1, false, false),
        ["Bloodwhetting"] = (Wait.Deal, 400, 8f, 99, false, false),
        ["Raw Intuition"] = (Wait.Deal, 400, 6f, 99, false, false),
        ["Nascent Flash"] = (Wait.Deal, 400, 8f, 99, false, false),
    };

    private static void Fire(Trigger t, SimCharacter on)
    {
        if (lastWorld is not { } world) return;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || !member.IsAlive()) continue;
            if (t.Party ? Vector3.Distance(member.Position, on.Position) > 20.5f : member != on) continue;
            var chara = Of(member);
            if (chara == null || chara->Health == 0) continue;
            var amount = PerPotency(t.Healer ?? on) * t.Potency * HealScale(t.Healer ?? on, member, false) * Roll(out _);
            HealTest.Healed(t.Healer ?? on, t.Name, amount, chara->MaxHealth - (double)chara->Health, member, t.Potency);
            chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + (ulong)amount);
        }
    }

    // A member just lost health to a hit.
    public static void OnHurt(SimCharacter member)
    {
        if (!triggers.TryGetValue((ulong)member.GameObjectId, out var list)) return;
        foreach (var t in list.Where(t => t.Wait == Wait.Hurt && t.Stacks > 0 && clock >= t.NextAt).ToList())
        {
            t.NextAt = clock + 1f;
            t.Stacks--;
            if (t.Name.Equals("Tengentsu", StringComparison.OrdinalIgnoreCase)) AnoMech.Core.UserActions.Jobs.JobTraitHandler.Foresaw(member);
            Fire(t, member);
        }
        list.RemoveAll(t => t.Stacks <= 0);
    }

    private static void TickTriggers(SimWorld world)
    {
        lastWorld = world;
        foreach (var list in healBuffs.Values) list.RemoveAll(b => b.Until <= clock);
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || !triggers.TryGetValue((ulong)member.GameObjectId, out var list) || list.Count == 0) continue;
            var chara = Of(member);
            foreach (var t in list.ToList())
            {
                var low = t.Wait == Wait.LowOrEnd && chara != null && chara->MaxHealth > 0 && chara->Health > 0 && chara->Health < chara->MaxHealth / 2;
                var over = t.Until <= clock;
                if (!low && !over) continue;
                if (member.IsAlive() && (low || t.Wait is Wait.LowOrEnd or Wait.End)) Fire(t, member);
                list.Remove(t);
            }
        }
    }

    // Health one point of cure potency gives, from this healer (the host's setting, online).
    private static double PerPotency(SimCharacter healer)
        => Math.Clamp(Plugin.Multiplayer is { GauntletIsPeer: true } && HostHealPerPotency > 0f ? HostHealPerPotency : GauntletCore.Store.HealPerPotency, 0f, 10_000f)
           * (JobStats.IsHealer(JobStats.JobOf(healer)) ? 1.0 : 63.0 / 82.0);
    // On another player's client: the host's setting, so that the numbers it shows are the host's.
    public static float HostHealPerPotency;

    // ---- A heal varies by 3% either way and can be critical. Two clients work out the same press of an online
    // player's, so what it rolls comes from a number that goes along with it.
    private static readonly Random fresh = new();
    private static int seed;
    private static readonly List<(ulong Member, uint Amount)> crits = new();

    private static double Roll(int seat, int kind, out bool crit)
    {
        var x = unchecked((ulong)(uint)seed * 0x9E3779B97F4A7C15UL + (ulong)(seat + 1) * 0xBF58476D1CE4E5B9UL + (ulong)(kind + 1) * 0x94D049BB133111EBUL);
        double Next()
        {
            unchecked
            {
                x += 0x9E3779B97F4A7C15UL;
                var z = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9UL;
                z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
                return ((z ^ (z >> 31)) >> 11) / (double)(1UL << 53);
            }
        }
        crit = Next() < JobStats.HealCritRate;
        return (1 + JobStats.HealLuck * (Next() * 2 - 1)) * (crit ? JobStats.HealCrit : 1.0);
    }

    // One nobody else has to work out: a tick, or something that goes off by itself.
    private static double Roll(out bool crit)
    {
        crit = fresh.NextDouble() < JobStats.HealCritRate;
        return (1 + JobStats.HealLuck * (fresh.NextDouble() * 2 - 1)) * (crit ? JobStats.HealCrit : 1.0);
    }

    private static void NoteCrit(SimCharacter member, uint amount)
    {
        if (crits.Count > 64) crits.RemoveAt(0);
        crits.Add(((ulong)member.GameObjectId, amount));
    }

    // The entry an action shows a heal with; 0x20 is the game's mark of a critical one.
    public static AnoMech.Core.Native.Interfaces.ActionEffectEntry Entry(SimCharacter member, uint amount)
        => new(0x04, 0, crits.Contains(((ulong)member.GameObjectId, amount)) ? (byte)0x20 : (byte)0, 0, (byte)(amount >> 16), amount > ushort.MaxValue ? (byte)0x40 : (byte)0, (ushort)amount);

    // A further cut some short mitigations have for their first four seconds, under a status of its own.
    private static readonly Dictionary<string, (float All, string Status)> Opening = new(StringComparer.OrdinalIgnoreCase)
    {
        ["Holy Sheltron"] = (0.15f, "Knight's Resolve"), ["Intervention"] = (0.10f, "Knight's Resolve"),
        ["Bloodwhetting"] = (0.10f, "Stem the Flow"), ["Nascent Flash"] = (0.10f, "Stem the Flow"),
        ["Heart of Corundum"] = (0.15f, "Clarity of Corundum"),
    };

    // What an action is worth on a tank with this much health, for planning: what it leaves of a magic and of a
    // physical hit, the further cut of its first four seconds, how long it lasts, and what it takes or gives back.
    public static (float Magic, float Physical, float Extra, float Seconds, double Shield, bool PerHit)? Value(uint actionId, SimCharacter user, double max, double cures = 0.35)
    {
        var name = Natives.Data.ActionName(actionId);
        var each = PerPotency(user);
        if (name.Equals("Excogitation", StringComparison.OrdinalIgnoreCase)) return (1f, 1f, 1f, 45f, 800 * each * 0.7, false);
        if (KitOf(actionId) is not { } kit) return null;
        // A heal counts for a good deal less than a barrier: whoever it is for is mostly full before the hit (cures).
        var shield = each * (kit.ShieldPotency + kit.Cure * kit.ShieldOfHeal + (kit.Cure < 5000 ? kit.Cure * cures : 0)) + max * kit.ShieldOfMaxHp;
        var opening = Opening.TryGetValue(kit.Name, out var more) ? 1f - more.All : 1f;
        if (kit.MitSeconds <= 0f && shield <= 0) return null;
        return (1f - Math.Clamp(kit.All + kit.Magic, 0f, 1f), 1f - Math.Clamp(kit.All + kit.Physical, 0f, 1f), opening,
            kit.MitSeconds > 0f ? kit.MitSeconds : MathF.Max(10f, kit.ShieldSeconds), shield, kit.Name == "Haima");
    }

    // What is left of a member's barriers.
    public static double BarrierOn(SimCharacter member) => shields.TryGetValue((ulong)member.GameObjectId, out var list) ? list.Sum(s => s.Hp) : 0.0;

    // Holmgang and Living Dead: health stops at one.
    private static readonly Dictionary<ulong, (float Until, bool Again)> undying = new();
    public static bool Undying(SimCharacter member)
    {
        if (!undying.TryGetValue((ulong)member.GameObjectId, out var held) || held.Until <= clock) return false;
        // Living Dead turns into Walking Dead, ten seconds more.
        if (held.Again) { undying[(ulong)member.GameObjectId] = (clock + 10f, false); Show(member, 811, 10f); }
        return true;
    }

    // Whether everyone (or the boss) is already under the mitigation of this name: a second one adds nothing.
    public static bool Running(SimWorld world, SimCharacter user, string name)
        => onBoss.Any(e => e.Until > clock && e.Name.Equals(name, StringComparison.OrdinalIgnoreCase)) || Counts(user, name)
           || shields.TryGetValue((ulong)user.GameObjectId, out var list) && list.Any(s => s.Until > clock && s.Name.Equals(name, StringComparison.OrdinalIgnoreCase));

    private static readonly Regex Cure = new(@"Cure Potency:\s*([\d,]+)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex HotCure = new(@"(?:over time|Regen|Gradually restor\w*)[\s\S]{0,90}?Cure Potency:\s*([\d,]+)[\s\S]{0,60}?Duration:\s*(\d+)s", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex TakenAll = new(@"[Rr]educ(?:es?|ing)[^.\n]{0,80}?(?<!physical )(?<!magic )(?<!magical )damage taken[^.\n]{0,70}?by (\d+)%", RegexOptions.Compiled);
    private static readonly Regex TakenPhysical = new(@"physical damage taken[^.\n]{0,50}?by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex TakenMagic = new(@"magic(?:al)? damage taken[^.\n]{0,50}?by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex DealtAll = new(@"(?:[Ll]owers target's damage dealt|[Rr]educes damage dealt by nearby enemies) by (\d+)%", RegexOptions.Compiled);
    private static readonly Regex DealtPhysical = new(@"physical damage dealt by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex DealtMagic = new(@"magic(?:al)? damage dealt by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex Duration = new(@"Duration:\s*(\d+)s", RegexOptions.Compiled);
    private static readonly Regex BarrierOfMax = new(@"barrier[^.\n]{0,140}?(\d+)% of (?:the )?(?:target's |own |their |your )?maximum HP", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex BarrierOfHeal = new(@"(?:barrier|nullif\w+)[^.\n]{0,140}?(?:(\d+)% of )?the amount of HP restored", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex BarrierOfPotency = new(@"(?:barrier|nullif\w+)[^.\n]{0,140}?heal of ([\d,]+) potency", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex Steal = new(@"[Cc]onverts a portion of (?:physical )?damage dealt into HP", RegexOptions.Compiled);

    public static void Reset()
    {
        soteria.Clear(); eudaimonia.Clear(); undying.Clear(); crits.Clear();
        effects.Clear(); shields.Clear(); hots.Clear(); onBoss.Clear(); healBuffs.Clear(); triggers.Clear();
        clock = sinceTick = 0f;
        lifesteals.Clear();
    }

    // Whether the action heals, shields or mitigates by Gauntlet's reading of it.
    public static bool HasKit(uint actionId) => KitOf(actionId) != null;

    public static string Describe(uint actionId)
        => KitOf(actionId) is { } k
            ? $"heal {k.Cure}/{k.HealScope} hot {k.HotCure}x{k.HotSeconds}s mit {k.All:0.##}/{k.Physical:0.##}/{k.Magic:0.##} {k.MitSeconds}s {k.MitScope} boss {k.EnemyPhysical:0.##}/{k.EnemyMagic:0.##} {k.EnemySeconds}s shield {k.ShieldOfMaxHp:0.##}max/{k.ShieldOfHeal:0.##}heal/{k.ShieldPotency}pot {k.ShieldSeconds}s steal {k.Lifesteal:0.##}{(k.HealDone + k.HealReceived > 0f ? $" healing +{k.HealDone:0.##}done{(k.HealDoneParty ? "(party)" : "")}/+{k.HealReceived:0.##}received {k.HealBuffSeconds}s" : "")}{(TriggerKits.ContainsKey(k.Name) ? " waits" : "")}"
            : "kit -";

    private static Kit? KitOf(uint actionId)
    {
        if (kits.TryGetValue(actionId, out var known)) return known;
        // Some tooltips write the full-width sign (Eukrasian Diagnosis: "180％ of the amount").
        var text = TrainingBoss.Tooltip(actionId).Replace('\uFF05', '%');
        var row = Natives.Data.Action(actionId);
        if (row == null || text.Length == 0) return kits[actionId] = null;

        float Percent(Regex r) => r.Match(text) is { Success: true } m && int.TryParse(m.Groups[1].Value, out var v) ? v / 100f : 0f;
        float After(int index, float fallback) => Duration.Match(text, Math.Clamp(index, 0, text.Length)) is { Success: true } d ? float.Parse(d.Groups[1].Value) : fallback;
        int Number(Match m) => m.Success && int.TryParse(m.Groups[1].Value.Replace(",", ""), out var v) ? v : 0;

        var hot = HotCure.Match(text);
        var cures = Cure.Matches(text).Where(c => !hot.Success || c.Index < hot.Index || c.Index > hot.Index + hot.Length).ToList();
        var physical = Percent(TakenPhysical);
        var magic = Percent(TakenMagic);
        var all = Percent(TakenAll);
        var mitAt = new[] { TakenAll.Match(text), TakenPhysical.Match(text), TakenMagic.Match(text) }.Where(m => m.Success).Select(m => m.Index).DefaultIfEmpty(0).Min();
        var enemyAll = Percent(DealtAll);
        var enemyPhysical = MathF.Max(enemyAll, text.Contains("target's", StringComparison.OrdinalIgnoreCase) ? Percent(DealtPhysical) : 0f);
        var enemyMagic = MathF.Max(enemyAll, text.Contains("target's", StringComparison.OrdinalIgnoreCase) ? Percent(DealtMagic) : 0f);
        var ofMax = BarrierOfMax.Match(text);
        var ofHeal = BarrierOfHeal.Match(text);
        var steals = Steal.IsMatch(text);
        var ofPotency = BarrierOfPotency.Match(text);

        var partyWide = Regex.IsMatch(text, @"nearby party members|all party members|self and (?:all )?(?:nearby )?party", RegexOptions.IgnoreCase);
        var onAnother = row.CanTargetParty;
        var scope = partyWide ? Scope.Party : onAnother ? Scope.Target : Scope.Self;
        var healScope = row.EffectRange > 0 && row.CastType != CastType.SingleTarget || partyWide && !onAnother ? Scope.Party : onAnother ? Scope.Target : Scope.Self;

        var kit = new Kit(row.Name, cures.Count > 0 ? Number(cures[0]) : 0, hot.Success ? Number(hot) : 0, hot.Success ? float.Parse(hot.Groups[2].Value) : 0f,
            all, physical, magic, all + physical + magic > 0f ? After(mitAt, 10f) : 0f, scope,
            enemyPhysical, enemyMagic, enemyPhysical + enemyMagic > 0f ? After(0, 15f) : 0f,
            ofMax.Success ? int.Parse(ofMax.Groups[1].Value) / 100f : 0f,
            ofHeal.Success ? (ofHeal.Groups[1].Success ? int.Parse(ofHeal.Groups[1].Value) / 100f : 1f) : 0f,
            ofMax.Success || ofHeal.Success || ofPotency.Success ? After(ofMax.Success ? ofMax.Index : ofHeal.Success ? ofHeal.Index : ofPotency.Index, 30f) : 0f,
            steals ? 0.2f : 0f, steals ? After(0, 20f) : 0f, healScope, row.EffectRange > 0 ? row.EffectRange : 30f, StatusOf(actionId, ShownAs(row.Name)),
            ofPotency.Success ? Number(ofPotency) : 0);
        // What the wording alone gets wrong.
        kit = row.Name switch
        {
            "Benediction" => kit with { Cure = 100000, HealScope = Scope.Target },      // all of the target's health
            "Thrill of Battle" => kit with { Cure = 1000, HealScope = Scope.Self },     // +20% maximum health, restored
            "Protraction" => kit with { Cure = 300, HealScope = Scope.Target },         // +10% maximum health, restored
            "Hallowed Ground" or "Superbolide" => kit with { All = 1f, MitSeconds = 10f, MitScope = Scope.Self },
            "Plenary Indulgence" => kit with { Cure = 0 },                              // only adds to other heals
            // These heal when their barrier runs out, by what is left of it (see AddShield).
            "Haima" or "Panhaima" => kit with { Cure = 0 },
            // Only those under a barrier of its sage's, by which barrier (see Pepsis).
            "Pepsis" => kit with { Cure = 0 },
            // With each spell its sage lands (see Eudaimonia).
            "Philosophia" => kit with { Cure = 0 },
            "Seraphism" => kit with { Cure = 0, HotCure = 100, HotSeconds = 20f },
            "Sacred Soil" => kit with { All = 0.1f, MitSeconds = 15f, MitScope = Scope.Party, HotCure = 100, HotSeconds = 15f, HealScope = Scope.Party, StatusId = 0,
                Reach = 30f },                                                             // put down in the middle of the party, not where its caster stands
            // These heal when something happens, not when pressed (see TriggerKits).
            "Excogitation" or "Heart of Corundum" or "Shadowed Vigil" or "Exaltation" or "Horoscope" or "Macrocosmos" or "Liturgy of the Bell"
                or "Tengentsu" or "Bloodwhetting" or "Raw Intuition" or "Nascent Flash" => kit with { Cure = 0 },
            _ => kit,
        };
        var done = HealDoneText.Match(text);
        var received = HealReceivedText.Match(text);
        if (done.Success || received.Success)
            kit = kit with
            {
                HealDone = done.Success ? int.Parse(done.Groups[1].Value) / 100f : 0f,
                HealDoneParty = done.Success && done.Value.Contains("party members", StringComparison.OrdinalIgnoreCase),
                HealReceived = received.Success ? int.Parse(received.Groups[1].Value) / 100f : 0f,
                HealBuffSeconds = After(done.Success ? done.Index : received.Index, 15f),
            };
        var does = kit.HealDone + kit.HealReceived > 0f || kit.Cure + kit.HotCure > 0 || kit.MitSeconds > 0f || kit.EnemySeconds > 0f || kit.ShieldSeconds > 0f || kit.Lifesteal > 0f;
        if (does)
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] kit {row.Name} ({actionId}): heal {kit.Cure}/{kit.HealScope}, over time {kit.HotCure} for {kit.HotSeconds}s, taken -{kit.All:P0} all -{kit.Physical:P0} phys -{kit.Magic:P0} magic for {kit.MitSeconds}s on {kit.MitScope}, boss -{kit.EnemyPhysical:P0}/-{kit.EnemyMagic:P0} for {kit.EnemySeconds}s, barrier {kit.ShieldOfMaxHp:P0} of max / {kit.ShieldOfHeal:P0} of heal for {kit.ShieldSeconds}s, lifesteal {kit.Lifesteal:P0}");
        return kits[actionId] = does ? kit : null;
    }

    private static readonly Dictionary<string, ushort> statusByName = new();

    // Actions whose barrier or buff shows under another name.
    private static string ShownAs(string action) => action switch
    {
        "Adloquium" or "Succor" or "Concitation" or "Accession" => "Galvanize",
        "Eukrasian Prognosis" or "Eukrasian Prognosis II" => "Eukrasian Prognosis",
        _ => action,
    };

    // Several statuses can share a name, old ones first (Rampart's 71 before the one in use): the one the
    // simulator's own table gives for this action, and from then on for anything of that name.
    private static ushort StatusOf(uint actionId, string name)
    {
        foreach (var id in AnoMech.Core.UserActions.JobActions.StatusesOf(actionId))
            if (Natives.Data.StatusName(id).Equals(name, StringComparison.OrdinalIgnoreCase)) return statusByName[name] = id;
        return StatusNamed(name);
    }

    // The status of the same name, for its icon and timer; none for an action that grants nothing shown.
    private static ushort StatusNamed(string name)
    {
        if (statusByName.TryGetValue(name, out var id)) return id;
        var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>();
        var row = sheet?.Where(s => s.Icon != 0 && s.Name.ExtractText().Equals(name, StringComparison.OrdinalIgnoreCase))
            .OrderByDescending(s => s.RowId <= ushort.MaxValue && StatusShow.Current.Contains((ushort)s.RowId)).Select(s => (Lumina.Excel.Sheets.Status?)s).FirstOrDefault();
        return statusByName[name] = row is { RowId: > 0 and <= ushort.MaxValue } found ? (ushort)found.RowId : (ushort)0;
    }

    private static readonly Dictionary<string, ushort> partyStatusByName = new(StringComparer.OrdinalIgnoreCase);

    // The other status of an action's name that only says damage taken is reduced: what its party gets.
    private static ushort PartyStatusNamed(string name, ushort own)
    {
        if (partyStatusByName.TryGetValue(name, out var id)) return id;
        var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>();
        // One that says so itself is what everyone gets; another of its name is only an old copy.
        if (own != 0 && sheet?.GetRowOrDefault(own) is { } mine && mine.Description.ExtractText().StartsWith("Damage taken is reduced", StringComparison.OrdinalIgnoreCase))
            return partyStatusByName[name] = 0;
        var row = sheet?.FirstOrDefault(s => s.RowId != own && s.Icon != 0 && s.Name.ExtractText().Equals(name, StringComparison.OrdinalIgnoreCase)
            && s.Description.ExtractText().StartsWith("Damage taken is reduced", StringComparison.OrdinalIgnoreCase));
        return partyStatusByName[name] = row is { RowId: > 0 and <= ushort.MaxValue } found ? (ushort)found.RowId : (ushort)0;
    }

    private static Character* Of(SimCharacter member)
    {
        var obj = Plugin.ObjectTable.SearchById((ulong)member.GameObjectId);
        return obj == null ? null : (Character*)obj.Address;
    }

    private static List<T> ListFor<T>(Dictionary<ulong, List<T>> all, SimCharacter member)
    {
        var key = (ulong)member.GameObjectId;
        if (!all.TryGetValue(key, out var list)) all[key] = list = [];
        return list;
    }

    // The player pressed something. Returns who was healed and for how much, for the numbers shown.
    // actor: whose action it is when that is not this client's own player (on the host, another player's seat).
    public static List<(SimCharacter Member, uint Amount)> OnAction(SimWorld world, SimEnemy? boss, uint actionId, ulong targetObjectId, SimCharacter? actor = null, int luck = 0)
    {
        seed = luck != 0 ? luck : fresh.Next(1, int.MaxValue);
        if (actor == null) GauntletCore.Training.NoteSeed(actionId, seed);
        var healed = Apply(world, boss, actionId, targetObjectId, actor);
        // On another player's client the health shown is the host's, which hears of this heal later.
        if (Plugin.Multiplayer is { GauntletIsPeer: true })
            foreach (var (member, amount) in healed) PartyHealth.Expect(world, member, amount);
        return healed;
    }

    // ---- Sage. Whom each sage's Kardion is on, by seat: it stays from one pull to the next, as in the
    // game, and is on the main tank until its sage says otherwise.
    private const ushort KardiaStatus = 2604, KardionStatus = 2605, SoteriaStatus = 2610, ZoeStatus = 2611;
    public const uint KardiaAction = 24285;
    private const uint EukrasiaAction = 24290;
    private static readonly Dictionary<int, int> kardion = new();
    private static readonly Dictionary<ulong, (int Stacks, float Until)> soteria = new();
    private static readonly Dictionary<ulong, float> eudaimonia = new();
    private static float sinceKardia;

    private static int SeatOf(SimWorld world, SimCharacter who)
    {
        for (var i = 0; i < 8; i++)
            if (ReferenceEquals(world.Party.Get(i), who)) return i;
        return -1;
    }

    // Aimed at an enemy or at nothing, the game puts it on the sage.
    private static void PlaceKardia(SimWorld world, SimCharacter sage, SimCharacter on)
    {
        if (SeatOf(world, sage) is not (>= 0 and var seat) || SeatOf(world, on) is not (>= 0 and var partner)) return;
        kardion[seat] = partner;
        sinceKardia = 1f;
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] Kardia: seat {seat} on seat {partner}.");
    }

    // This client's own, pressed before the fight has begun.
    public static void EarlyKardia(SimWorld world, ulong targetObjectId)
    {
        if (world.Party.Player is not { } me) return;
        for (var i = 0; i < 8; i++)
            if (world.Party.Get(i) is { } member && (ulong)member.GameObjectId == targetObjectId) { PlaceKardia(world, me, member); return; }
    }

    private static SimCharacter? KardionOf(SimWorld world, SimCharacter sage)
        => SeatOf(world, sage) is >= 0 and var seat ? world.Party.Get(kardion.GetValueOrDefault(seat, 0)) : null;

    // Both statuses shown on whoever has them, the host's to give; a death takes them off, and they are back
    // once whoever fell is up.
    private static void ShowKardia(SimWorld world, float delta)
    {
        if ((sinceKardia += delta) < 0.5f) return;
        sinceKardia = 0f;
        var on = new HashSet<SimCharacter>();
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } sage || sage is not ISimPartyMember { ClassJob: 40 } || !sage.IsAlive()) continue;
            if (!sage.ActiveStatuses.Any(s => s.StatusId == KardiaStatus)) sage.AddStatus(KardiaStatus);
            if (KardionOf(world, sage) is not { } partner || !partner.IsAlive()) continue;
            on.Add(partner);
            if (!partner.ActiveStatuses.Any(s => s.StatusId == KardionStatus)) partner.AddStatus(KardionStatus, 0f, null, sage.GameObjectId);
        }
        for (var i = 0; i < 8; i++)
            if (world.Party.Get(i) is { } member && !on.Contains(member) && member.ActiveStatuses.Any(s => s.StatusId == KardionStatus))
                PartyHealth.Strip(member, KardionStatus);
    }

    // A scholar's faerie looks after the party unasked: Embrace on whoever is lowest, every 3.7 seconds as real ones do,
    // or Seraph's Seraphic Veil, which leaves a barrier too. Away under Dissipation.
    private const ushort DissipationStatus = 791;
    private const float EmbraceEvery = 3.7f, FaerieReach = 30f;
    private const double EmbracePotency = 180;
    private static readonly Dictionary<ulong, float> embraceAt = new();

    private static void FaerieHeals(SimWorld world)
    {
        if (HealTest.Dummies) return;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } scholar || scholar is not ISimPartyMember { ClassJob: 28 } || !scholar.IsAlive() || scholar.HasStatus(DissipationStatus)) continue;
            var key = (ulong)scholar.GameObjectId;
            if (embraceAt.TryGetValue(key, out var at) && clock < at && at - clock < 10f) continue;
            embraceAt[key] = clock + EmbraceEvery;
            SimCharacter? lowest = null;
            var least = 0.995;
            for (var j = 0; j < 8; j++)
            {
                if (world.Party.Get(j) is not { } member || !member.IsAlive() || Of(member) is var body && (body == null || body->MaxHealth == 0 || body->Health == 0)
                    || Vector3.Distance(member.Position, scholar.Position) > FaerieReach) continue;
                var part = body->Health / (double)body->MaxHealth;
                if (part < least) (lowest, least) = (member, part);
            }
            var seraph = AnoMech.Core.UserActions.Jobs.PetHandler.SeraphOut(scholar);
            AnoMech.Core.UserActions.Jobs.PetHandler.Healed(scholar, seraph);
            if (lowest == null) continue;
            var healed = new List<(SimCharacter Member, uint Amount)>();
            Give(scholar, lowest, seraph ? "Seraphic Veil" : "Embrace", EmbracePotency, HealScale(scholar, lowest, false), healed);
            if (seraph && healed.Count > 0) AddShield(lowest, "Seraphic Veil", healed[0].Amount, 30f, scholar);
        }
    }

    // One heal on one member, added to the numbers this action shows.
    private static void Give(SimCharacter healer, SimCharacter member, string name, double potency, double times, List<(SimCharacter Member, uint Amount)> healed)
    {
        var chara = Of(member);
        if (chara == null || chara->Health == 0 || potency <= 0) return;
        var kind = name switch { "Kardia" => 1, "Eudaimonia" => 2, _ => 3 };
        var amount = (uint)(PerPotency(healer) * potency * times * Roll(lastWorld is { } w ? SeatOf(w, member) : 0, kind, out var crit));
        if (crit) NoteCrit(member, amount);
        HealTest.Healed(healer, name, amount, chara->MaxHealth - (double)chara->Health, member, potency, crit: crit);
        chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + (ulong)amount);
        var at = healed.FindIndex(h => ReferenceEquals(h.Member, member));
        if (at >= 0) { healed[at] = (member, healed[at].Amount + amount); if (crit) NoteCrit(member, healed[at].Amount); }
        else healed.Add((member, amount));
    }

    // What a sage's spell heals besides itself: whoever has their Kardion, and everyone under Eudaimonia.
    private static void SageSpell(SimWorld world, SimCharacter me, uint actionId, string words, List<(SimCharacter Member, uint Amount)> healed)
    {
        if (words.Contains("Kardion granted by you", StringComparison.OrdinalIgnoreCase) && actionId != KardiaAction
            && KardionOf(world, me) is { } partner && partner.IsAlive())
        {
            var times = 1.0;
            var key = (ulong)me.GameObjectId;
            if (soteria.TryGetValue(key, out var more) && more.Until > clock && more.Stacks > 0)
            {
                times = 1.7;
                soteria[key] = (more.Stacks - 1, more.Until);
                if (more.Stacks == 1) PartyHealth.Strip(me, SoteriaStatus);
            }
            Give(me, partner, "Kardia", KitOf(KardiaAction) is { Cure: > 0 } granted ? granted.Cure : 170, times * HealScale(me, partner, false), healed);
        }
        if (IsSpell(actionId) && actionId != EukrasiaAction && eudaimonia.GetValueOrDefault((ulong)me.GameObjectId) > clock)
            for (var i = 0; i < 8; i++)
                if (world.Party.Get(i) is { } member && member.IsAlive()) Give(me, member, "Eudaimonia", 150, HealScale(me, member, false), healed);
    }

    private static bool IsSpell(uint actionId) => Natives.Data.Action(actionId)?.ActionCategory == 2;

    // Medica and its like heal those under Confession for more.
    private static readonly HashSet<string> Confessed = new(StringComparer.OrdinalIgnoreCase) { "Medica", "Medica II", "Medica III", "Cure III", "Afflatus Rapture" };

    private static List<(SimCharacter Member, uint Amount)> Apply(SimWorld world, SimEnemy? boss, uint actionId, ulong targetObjectId, SimCharacter? actor = null)
    {
        var healed = new List<(SimCharacter, uint)>();
        if ((actor ?? world.Party.Player) is not { } me) return healed;
        var aimed = Enumerable.Range(0, 8).Select(i => world.Party.Get(i)).FirstOrDefault(m => m != null && (ulong)m.GameObjectId == targetObjectId);
        lastWorld = world;
        AnoMech.Core.UserActions.Jobs.PetHandler.Ordered(me, actionId);
        var pressed = Natives.Data.ActionName(actionId);
        if (TriggerKits.TryGetValue(pressed, out var waits))
        {
            var on = waits.OnTarget && aimed is { } chosen && chosen.IsAlive() ? chosen : me;
            var list = ListFor(triggers, on);
            list.RemoveAll(t => t.Name.Equals(pressed, StringComparison.OrdinalIgnoreCase));
            list.Add(new Trigger { Name = pressed, Wait = waits.Wait, Potency = waits.Potency, Until = clock + waits.Seconds, Stacks = waits.Stacks, Party = waits.Party, Healer = me });
        }
        // Detonating the star by hand heals then and there; nothing is left to go off.
        else if (pressed.Equals("Stellar Detonation", StringComparison.OrdinalIgnoreCase) && triggers.TryGetValue((ulong)me.GameObjectId, out var stars))
            stars.RemoveAll(t => t.Name.Equals("Earthly Star", StringComparison.OrdinalIgnoreCase));
        // Improvised Finish: a barrier of 5% to 10% of maximum health by Rising Rhythm; taken at 8%.
        else if (pressed.Equals("Improvised Finish", StringComparison.OrdinalIgnoreCase))
        {
            for (var i = 0; i < 8; i++)
                if (world.Party.Get(i) is { } near && near.IsAlive() && Vector3.Distance(near.Position, me.Position) <= 15.5f && Of(near) is var body && body != null)
                    AddShield(near, pressed, HealTest.TrueMax(near, body->MaxHealth) * 0.08, 30f, me);
        }
        else if (pressed.Equals("Holmgang", StringComparison.OrdinalIgnoreCase)) { undying[(ulong)me.GameObjectId] = (clock + 10f, false); Show(me, 409, 10f); }
        else if (pressed.Equals("Living Dead", StringComparison.OrdinalIgnoreCase)) { undying[(ulong)me.GameObjectId] = (clock + 10f, true); Show(me, 810, 10f); }
        else if (pressed.Equals("Soteria", StringComparison.OrdinalIgnoreCase)) soteria[(ulong)me.GameObjectId] = (4, clock + 15f);
        else if (pressed.Equals("Philosophia", StringComparison.OrdinalIgnoreCase)) eudaimonia[(ulong)me.GameObjectId] = clock + 20f;
        // Pepsis: a sage's own Eukrasian barriers turned back into health.
        else if (pressed.Equals("Pepsis", StringComparison.OrdinalIgnoreCase))
        {
            for (var i = 0; i < 8; i++)
            {
                if (world.Party.Get(i) is not { } member || !member.IsAlive() || !shields.TryGetValue((ulong)member.GameObjectId, out var barriers)) continue;
                var mine = barriers.FirstOrDefault(s => ReferenceEquals(s.By, me) && s.Name.StartsWith("Eukrasian", StringComparison.Ordinal));
                if (mine == null || Vector3.Distance(member.Position, me.Position) > 20.5f) continue;
                barriers.Remove(mine);
                foreach (ushort shown in new ushort[] { 2607, 2608, 2609 }) PartyHealth.Strip(member, shown);
                Give(me, member, pressed, mine.Name == "Eukrasian Diagnosis" ? 450 : 350, HealScale(me, member, false), healed);
            }
            if (healed.Count > 0) HealTest.Pressed(me, pressed);
            return healed;
        }
        if (KitOf(actionId) is not { } kit) return healed;

        IEnumerable<SimCharacter> Reached(Scope scope) => scope switch
        {
            Scope.Party => Enumerable.Range(0, 8).Select(i => world.Party.Get(i)).OfType<SimCharacter>()
                .Where(m => m.IsAlive() && Vector3.Distance(m.Position, me.Position) <= kit.Reach + 0.5f),
            Scope.Target => [aimed is { } other && other.IsAlive() ? other : me],
            _ => [me],
        };

        // Kardia heals nothing when it is placed: it names who the sage's attacks will heal.
        if (kit.Name == "Kardia")
        {
            PlaceKardia(world, me, aimed ?? me);
            return healed;
        }
        // An attack that also heals: its user ("restores own HP"), or a sage's Kardia partner.
        IEnumerable<SimCharacter> healReach = Reached(kit.HealScope);
        var words = TrainingBoss.Tooltip(actionId);
        if ((words.StartsWith("Deals", StringComparison.OrdinalIgnoreCase) || words.StartsWith("Delivers", StringComparison.OrdinalIgnoreCase))
            && !words.Contains("party members", StringComparison.OrdinalIgnoreCase))
            healReach = words.Contains("Kardi", StringComparison.OrdinalIgnoreCase)
                ? []
                : [me];

        var spell = IsSpell(actionId);
        var reached = 0;
        if (!words.Contains("Kardion granted", StringComparison.OrdinalIgnoreCase) && (kit.Cure + kit.HotCure + kit.ShieldPotency > 0 || kit.ShieldOfMaxHp > 0f)) HealTest.Pressed(me, kit.Name);
        foreach (var member in healReach)
        {
            var chara = Of(member);
            if (chara == null || chara->Health == 0) continue;
            if (kit.Cure > 0)
            {
                var cure = (double)kit.Cure;
                // Essential Dignity: 400 rising to 900 as the target falls to 30% health.
                if (kit.Name == "Essential Dignity" && chara->MaxHealth > 0)
                    cure = kit.Cure + Math.Max(0, TrainingBoss.Most(actionId, 900) - kit.Cure) * Math.Clamp((1.0 - (double)chara->Health / chara->MaxHealth) / 0.7, 0.0, 1.0);
                if (Confessed.Contains(kit.Name) && effects.TryGetValue((ulong)member.GameObjectId, out var under) && under.Any(e => e.Name == "Plenary Indulgence" && e.Until > clock)) cure += 200;
                var plain = PerPotency(me) * cure * HealScale(me, member, spell);
                var amount = (uint)(plain * Roll(SeatOf(world, member), 0, out var crit));
                if (crit) NoteCrit(member, amount);
                HealTest.Healed(me, kit.Name, amount, chara->MaxHealth - (double)chara->Health, member, cure, crit: crit);
                chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + (ulong)amount);
                healed.Add((member, amount));
                // Only a single barrier spell's grows with a critical heal (Catalyze, Differential Diagnosis).
                var barrier = kit.Name is "Adloquium" or "Manifestation" or "Eukrasian Diagnosis" ? amount : plain;
                if (kit.ShieldOfHeal > 0f) AddShield(member, kit.Name, barrier * kit.ShieldOfHeal, kit.ShieldSeconds, me);
                // Neutral Sect: an astrologian's regens leave a barrier too.
                if (kit.Name is "Aspected Benefic" or "Aspected Helios" or "Helios Conjunction"
                    && healBuffs.TryGetValue((ulong)me.GameObjectId, out var sect) && sect.Any(b => b.Name == "Neutral Sect" && b.Until > clock))
                    AddShield(member, "Neutral Sect", amount * (kit.Name == "Aspected Benefic" ? 2.5 : 1.25), 30f, me);
            }
            reached++;
            if (kit.HotCure > 0)
            {
                // Cast again it starts over; it does not run twice.
                var running = ListFor(hots, member);
                running.RemoveAll(h => h.Name == kit.Name && ReferenceEquals(h.By, me));
                running.Add(new Hot { Name = kit.Name, By = me, Potency = kit.HotCure, PerTick = PerPotency(me) * kit.HotCure * HealScale(me, member, spell), Until = clock + kit.HotSeconds });
            }
            if (kit.ShieldOfMaxHp > 0f) AddShield(member, kit.Name, HealTest.TrueMax(member, chara->MaxHealth) * (double)kit.ShieldOfMaxHp, kit.ShieldSeconds, me);
            if (kit.ShieldPotency > 0)
            {
                var worth = PerPotency(me);
                AddShield(member, kit.Name, worth * kit.ShieldPotency * HealScale(me, member, spell), kit.ShieldSeconds, me,
                    kit.Name is "Haima" or "Panhaima" ? 5 : 0, worth * (kit.Name == "Haima" ? 150 : 100));
            }
        }
        // Zoe is spent by the next spell that heals.
        if (spell && reached > 0 && healBuffs.TryGetValue((ulong)me.GameObjectId, out var strengthened) && strengthened.RemoveAll(b => b.Name == "Zoe") > 0) PartyHealth.Strip(me, ZoeStatus);
        SageSpell(world, me, actionId, words, healed);

        if (kit.HealDone > 0f)
            foreach (var member in kit.HealDoneParty ? Reached(Scope.Party) : [me])
                AddHealBuff(member, kit.Name, 1f + kit.HealDone, kit.HealBuffSeconds, true);
        if (kit.HealReceived > 0f)
            foreach (var member in Reached(kit.MitScope))
                AddHealBuff(member, kit.Name, 1f + kit.HealReceived, kit.HealBuffSeconds, false);

        if (kit.MitSeconds > 0f)
            foreach (var member in Reached(kit.MitScope))
            {
                var list = ListFor(effects, member);
                list.RemoveAll(e => e.Name == kit.Name);
                list.Add(new Effect { Name = kit.Name, All = kit.All, Physical = kit.Physical, Magic = kit.Magic, Until = clock + kit.MitSeconds });
                if (Opening.TryGetValue(kit.Name, out var opening))
                {
                    list.RemoveAll(e => e.Name == opening.Status);
                    list.Add(new Effect { Name = opening.Status, All = opening.All, Until = clock + 4f });
                    Show(member, StatusNamed(opening.Status), 4f);
                }
                // Some actions have one status for their user and another of the same name for the
                // party (Temperance: the wings on the white mage, the mitigation on everyone).
                var shared = kit.MitScope == Scope.Party ? PartyStatusNamed(kit.Name, kit.StatusId) : (ushort)0;
                if (ReferenceEquals(member, me) || shared == 0) Show(member, kit.StatusId, kit.MitSeconds);
                if (shared != 0) Show(member, shared, kit.MitSeconds);
            }
        else if (kit.StatusId != 0 && kit.HealDone + kit.HealReceived > 0f)
            foreach (var member in kit.HealReceived > 0f ? Reached(kit.MitScope) : kit.HealDoneParty ? Reached(Scope.Party) : [me])
                Show(member, kit.StatusId, kit.HealBuffSeconds);
        else if (kit.StatusId != 0 && (kit.ShieldSeconds > 0f || kit.HotSeconds > 0f || kit.Lifesteal > 0f))
            foreach (var member in Reached(kit.ShieldSeconds > 0f || kit.HotSeconds > 0f ? kit.HealScope : Scope.Self))
                Show(member, kit.StatusId, MathF.Max(kit.ShieldSeconds, MathF.Max(kit.HotSeconds, kit.LifestealSeconds)));

        if (kit.EnemySeconds > 0f && boss is { IsActive: true } && (ulong)boss.GameObjectId == targetObjectId)
        {
            onBoss.RemoveAll(e => e.Name == kit.Name);
            onBoss.Add(new Effect { Name = kit.Name, Physical = kit.EnemyPhysical, Magic = kit.EnemyMagic, Until = clock + kit.EnemySeconds });
            if (kit.StatusId != 0 && !boss.HasStatus(kit.StatusId)) boss.AddStatus(kit.StatusId, kit.EnemySeconds);
        }
        if (kit.Lifesteal > 0f) lifesteals[(ulong)me.GameObjectId] = (kit.Lifesteal, clock + kit.LifestealSeconds);
        return healed;
    }

    private static void Show(SimCharacter member, ushort statusId, float seconds)
    {
        if (statusId != 0 && seconds > 0f && !member.HasStatus(statusId)) member.AddStatus(statusId, seconds);
    }

    // The barriers of a scholar's and a sage's spells don't stack: the bigger one stands.
    private static readonly HashSet<string> OneOnly = new(StringComparer.OrdinalIgnoreCase)
        { "Adloquium", "Succor", "Concitation", "Manifestation", "Accession", "Eukrasian Diagnosis", "Eukrasian Prognosis", "Eukrasian Prognosis II" };

    private static void AddShield(SimCharacter member, string name, double hp, float seconds, SimCharacter by, int again = 0, double atEnd = 0)
    {
        var list = ListFor(shields, member);
        HealTest.Barrier(by, name, hp, member);
        list.RemoveAll(s => s.Name == name);
        if (OneOnly.Contains(name))
        {
            if (list.Any(s => OneOnly.Contains(s.Name) && s.Hp > hp)) return;
            list.RemoveAll(s => OneOnly.Contains(s.Name));
        }
        list.Add(new Shield { Name = name, By = by, Hp = hp, Full = hp, Until = clock + MathF.Max(1f, seconds), Again = again, AtEnd = atEnd });
    }

    // Damage the player dealt: with Bloodbath or its like up, a share comes back as health.
    public static void OnDamageDealt(SimWorld world, uint amount, SimCharacter? actor = null)
    {
        if ((actor ?? world.Party.Player) is not { } me || !me.IsAlive()) return;
        // Bloodwhetting and its like: health back for each attack landed, about once a global cooldown.
        if (triggers.TryGetValue((ulong)me.GameObjectId, out var waiting))
            foreach (var t in waiting)
                if (t.Wait == Wait.Deal && clock >= t.NextAt && t.Until > clock) { t.NextAt = clock + 2f; Fire(t, me); }
        if (!lifesteals.TryGetValue((ulong)me.GameObjectId, out var steal) || clock >= steal.Until || steal.Share <= 0f) return;
        var lifesteal = steal.Share;
        var chara = Of(me);
        if (chara != null && chara->Health > 0) chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + (ulong)(amount * lifesteal));
    }

    // What is left of a hit of this kind after everything the member (and the boss) is under.
    public static float Scale(SimCharacter member, bool? magic)
    {
        var scale = 1f;
        if (effects.TryGetValue((ulong)member.GameObjectId, out var list))
            foreach (var e in list)
                scale *= 1f - Math.Clamp(e.All + (magic == true ? e.Magic : magic == false ? e.Physical : MathF.Min(e.Magic, e.Physical)), 0f, 1f);
        foreach (var e in onBoss)
            scale *= 1f - Math.Clamp(magic == true ? e.Magic : magic == false ? e.Physical : MathF.Min(e.Magic, e.Physical), 0f, 1f);
        return scale;
    }

    // What a member is under, for the headless harness to say what a death was made of.
    public static string Explain(SimCharacter member)
        => string.Join(" ", (effects.TryGetValue((ulong)member.GameObjectId, out var list) ? list : []).Select(e => $"{e.Name}:{e.All + e.Magic:0.##}").Concat(onBoss.Select(e => $"boss {e.Name}:{e.Magic:0.##}")));

    // Whether Gauntlet is already counting this status by its own reading of the action that gave it.
    public static bool Counts(SimCharacter member, string statusName)
        => effects.TryGetValue((ulong)member.GameObjectId, out var list) && list.Any(e => e.Name.Equals(statusName, StringComparison.OrdinalIgnoreCase));

    // Barriers take the hit first; returns what gets through to health.
    public static uint Absorb(SimCharacter member, uint amount)
    {
        if (!shields.TryGetValue((ulong)member.GameObjectId, out var list)) return amount;
        double left = amount;
        foreach (var shield in list)
        {
            var taken = Math.Min(shield.Hp, left);
            shield.Hp -= taken;
            HealTest.Absorbed(shield.By, shield.Name, taken);
            left -= taken;
            if (left <= 0) break;
        }
        // Haima's comes back for the next hit, as long as it has any left.
        foreach (var spent in list.Where(s => s.Hp <= 0.5 && s.Again > 0)) { spent.Again--; spent.Hp = spent.Full; }
        // A barrier used up goes off the status list too, as the game takes it off when it breaks.
        foreach (var broken in list.Where(s => s.Hp <= 0.5).Select(s => s.Name).Distinct().ToList())
        {
            if (list.Any(s => s.Hp > 0.5 && s.Name == broken)) continue;
            var shown = StatusNamed(ShownAs(broken));
            if (shown != 0 && !list.Any(s => s.Hp > 0.5 && StatusNamed(ShownAs(s.Name)) == shown) && member.HasStatus(shown)) member.RemoveStatus(shown);
            foreach (var given in StatusShow.Barriers(broken))
                if (given != shown && member.HasStatus(given)) member.RemoveStatus(given);
        }
        foreach (var broken in list.Where(s => s.Hp <= 0.5)) AnoMech.Core.UserActions.Jobs.JobTraitHandler.BarrierBroke(broken.By, broken.Name);
        list.RemoveAll(s => s.Hp <= 0.5);
        return (uint)left;
    }

    // On another player's client: only what the numbers of their own heals depend on. Without it no buff here
    // ever ran out, and a heal was worth more on a tank than on anyone else.
    public static void PeerTick(SimWorld world, float deltaSeconds)
    {
        clock += deltaSeconds;
        foreach (var list in effects.Values) list.RemoveAll(e => e.Until <= clock);
        foreach (var list in shields.Values) list.RemoveAll(s => s.Until <= clock);
        foreach (var list in healBuffs.Values) list.RemoveAll(b => b.Until <= clock);
        hots.Clear();
        triggers.Clear();
    }

    public static void Tick(SimWorld world, float deltaSeconds)
    {
        clock += deltaSeconds;
        ShowKardia(world, deltaSeconds);
        FaerieHeals(world);
        for (var i = 0; i < 8; i++)
            if (world.Party.Get(i) is { } holder && holder.IsAlive() && shields.TryGetValue((ulong)holder.GameObjectId, out var ending))
                foreach (var s in ending.Where(s => s.Until <= clock && s.Again > 0 && s.AtEnd > 0))
                {
                    var body = Of(holder);
                    if (body == null || body->Health == 0) continue;
                    var amount = s.AtEnd * s.Again * HealScale(s.By ?? holder, holder, false);
                    HealTest.Healed(s.By, s.Name, amount, body->MaxHealth - (double)body->Health, holder);
                    body->Health = (uint)Math.Min(body->MaxHealth, body->Health + (ulong)amount);
                }
        foreach (var list in effects.Values) list.RemoveAll(e => e.Until <= clock);
        foreach (var list in shields.Values) list.RemoveAll(s => s.Until <= clock);
        TickTriggers(world);
        onBoss.RemoveAll(e => e.Until <= clock);

        // Barriers show on the health bar as the game shows them.
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || Of(member) is var chara && chara == null) continue;
            var held = shields.TryGetValue((ulong)member.GameObjectId, out var mine) ? mine.Sum(s => s.Hp) : 0.0;
            var shown = chara->MaxHealth == 0 || !member.IsAlive() ? (byte)0 : (byte)Math.Clamp(held * 100.0 / chara->MaxHealth, 0, 100);
            if (chara->ShieldValue != shown) chara->ShieldValue = shown;
        }


        sinceTick += deltaSeconds;
        if (sinceTick < 3f) return;
        sinceTick %= 3f;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || !member.IsAlive()) continue;
            var chara = Of(member);
            if (chara == null || chara->Health == 0) continue;
            // The only healing nobody casts: 1% of maximum health each tick, on the same three-second
            // tick the regens use (the server's own tick never reaches a simulated fight).
            double gain = HealTest.Dummies ? 0 : chara->MaxHealth * 0.01;
            if (hots.TryGetValue((ulong)member.GameObjectId, out var ticking))
            {
                ticking.RemoveAll(h => h.Until <= clock - 0.05f);
                foreach (var tick in ticking)
                {
                    var ticked = tick.PerTick * Roll(out var crit);
                    HealTest.Healed(tick.By, tick.Name, ticked, chara->MaxHealth - (double)chara->Health - gain, member, tick.Potency, true, crit);
                    gain += ticked;
                }
            }
            chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + (ulong)gain);
        }
    }
}
