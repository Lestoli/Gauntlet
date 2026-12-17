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
        Scope HealScope, float Reach, ushort StatusId, int ShieldPotency = 0);

    private sealed class Effect { public string Name = ""; public float All, Physical, Magic, Until; }
    private sealed class Shield { public string Name = ""; public double Hp; public float Until; }
    private sealed class Hot { public double PerTick; public float Until; }

    private static readonly Dictionary<uint, Kit?> kits = new();
    private static readonly Dictionary<ulong, List<Effect>> effects = new();
    private static readonly Dictionary<ulong, List<Shield>> shields = new();
    private static readonly Dictionary<ulong, List<Hot>> hots = new();
    private static readonly List<Effect> onBoss = new();
    // Per member: the share of their damage that comes back as health, and until when.
    private static readonly Dictionary<ulong, (float Share, float Until)> lifesteals = new();
    private static float clock, sinceTick;

    // Share of maximum health one point of cure potency gives back; an 800-potency heal is ~16%.
    // The host's setting: every heal lands on the host's copy of the party.
    private static double HealPerPotency => Math.Clamp(GauntletCore.Store.HealPercentPer100Potency, 0f, 100f) / 10000.0;

    private static readonly Regex Cure = new(@"Cure Potency:\s*([\d,]+)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex HotCure = new(@"(?:over time|Regen|Gradually restor\w*)[\s\S]{0,90}?Cure Potency:\s*([\d,]+)[\s\S]{0,60}?Duration:\s*(\d+)s", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex TakenAll = new(@"[Rr]educ(?:es?|ing)[^.\n]{0,80}?(?<!physical )(?<!magic )(?<!magical )damage taken[^.\n]{0,70}?by (\d+)%", RegexOptions.Compiled);
    private static readonly Regex TakenPhysical = new(@"physical damage taken[^.\n]{0,50}?by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex TakenMagic = new(@"magic(?:al)? damage taken[^.\n]{0,50}?by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex DealtAll = new(@"[Ll]owers target's damage dealt by (\d+)%", RegexOptions.Compiled);
    private static readonly Regex DealtPhysical = new(@"physical damage dealt by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex DealtMagic = new(@"magic(?:al)? damage dealt by (\d+)%", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex Duration = new(@"Duration:\s*(\d+)s", RegexOptions.Compiled);
    private static readonly Regex BarrierOfMax = new(@"barrier[^.\n]{0,140}?(\d+)% of (?:the )?(?:target's |own |their |your )?maximum HP", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex BarrierOfHeal = new(@"(?:barrier|nullif\w+)[^.\n]{0,140}?(?:(\d+)% of )?the amount of HP restored", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex BarrierOfPotency = new(@"(?:barrier|nullif\w+)[^.\n]{0,140}?heal of ([\d,]+) potency", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex Steal = new(@"[Cc]onverts a portion of (?:physical )?damage dealt into HP", RegexOptions.Compiled);

    public static void Reset()
    {
        kardia.Clear();
        effects.Clear(); shields.Clear(); hots.Clear(); onBoss.Clear();
        clock = sinceTick = 0f;
        lifesteals.Clear();
    }

    public static string Describe(uint actionId)
        => KitOf(actionId) is { } k
            ? $"heal {k.Cure}/{k.HealScope} hot {k.HotCure}x{k.HotSeconds}s mit {k.All:0.##}/{k.Physical:0.##}/{k.Magic:0.##} {k.MitSeconds}s {k.MitScope} boss {k.EnemyPhysical:0.##}/{k.EnemyMagic:0.##} {k.EnemySeconds}s shield {k.ShieldOfMaxHp:0.##}max/{k.ShieldOfHeal:0.##}heal/{k.ShieldPotency}pot {k.ShieldSeconds}s steal {k.Lifesteal:0.##}"
            : "kit -";

    private static Kit? KitOf(uint actionId)
    {
        if (kits.TryGetValue(actionId, out var known)) return known;
        var text = TrainingBoss.Tooltip(actionId);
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
            steals ? 0.2f : 0f, steals ? After(0, 20f) : 0f, healScope, row.EffectRange > 0 ? row.EffectRange : 30f, StatusNamed(row.Name),
            ofPotency.Success ? Number(ofPotency) : 0);
        // What the wording alone gets wrong.
        kit = row.Name switch
        {
            "Benediction" => kit with { Cure = 100000, HealScope = Scope.Target },      // all of the target's health
            "Thrill of Battle" => kit with { Cure = 1000, HealScope = Scope.Self },     // +20% maximum health, restored
            "Protraction" => kit with { Cure = 500, HealScope = Scope.Target },         // +10% maximum health, restored
            "Plenary Indulgence" => kit with { Cure = 0 },                              // only adds to other heals
            _ => kit,
        };
        var does = kit.Cure + kit.HotCure > 0 || kit.MitSeconds > 0f || kit.EnemySeconds > 0f || kit.ShieldSeconds > 0f || kit.Lifesteal > 0f;
        if (does)
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] kit {row.Name} ({actionId}): heal {kit.Cure}/{kit.HealScope}, over time {kit.HotCure} for {kit.HotSeconds}s, taken -{kit.All:P0} all -{kit.Physical:P0} phys -{kit.Magic:P0} magic for {kit.MitSeconds}s on {kit.MitScope}, boss -{kit.EnemyPhysical:P0}/-{kit.EnemyMagic:P0} for {kit.EnemySeconds}s, barrier {kit.ShieldOfMaxHp:P0} of max / {kit.ShieldOfHeal:P0} of heal for {kit.ShieldSeconds}s, lifesteal {kit.Lifesteal:P0}");
        return kits[actionId] = does ? kit : null;
    }

    private static readonly Dictionary<string, ushort> statusByName = new();

    // The status of the same name, for its icon and timer; none for an action that grants nothing shown.
    private static ushort StatusNamed(string name)
    {
        if (statusByName.TryGetValue(name, out var id)) return id;
        var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>();
        var row = sheet?.FirstOrDefault(s => s.Icon != 0 && s.Name.ExtractText().Equals(name, StringComparison.OrdinalIgnoreCase));
        return statusByName[name] = row is { RowId: > 0 and <= ushort.MaxValue } found ? (ushort)found.RowId : (ushort)0;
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
    private static readonly Dictionary<SimCharacter, SimCharacter> kardia = new();

    public static List<(SimCharacter Member, uint Amount)> OnAction(SimWorld world, SimEnemy? boss, uint actionId, ulong targetObjectId, SimCharacter? actor = null)
    {
        var healed = new List<(SimCharacter, uint)>();
        if (KitOf(actionId) is not { } kit || (actor ?? world.Party.Player) is not { } me) return healed;
        var aimed = Enumerable.Range(0, 8).Select(i => world.Party.Get(i)).FirstOrDefault(m => m != null && (ulong)m.GameObjectId == targetObjectId);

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
            if (aimed != null) kardia[me] = aimed; else kardia.Remove(me);
            return healed;
        }
        // An attack that also heals: its user ("restores own HP"), or a sage's Kardia partner.
        IEnumerable<SimCharacter> healReach = Reached(kit.HealScope);
        var words = TrainingBoss.Tooltip(actionId);
        if ((words.StartsWith("Deals", StringComparison.OrdinalIgnoreCase) || words.StartsWith("Delivers", StringComparison.OrdinalIgnoreCase))
            && !words.Contains("party members", StringComparison.OrdinalIgnoreCase))
            healReach = words.Contains("Kardi", StringComparison.OrdinalIgnoreCase)
                ? (kardia.TryGetValue(me, out var partner) && partner.IsAlive() ? [partner] : [])
                : [me];

        foreach (var member in healReach)
        {
            var chara = Of(member);
            if (chara == null || chara->Health == 0) continue;
            if (kit.Cure > 0)
            {
                var cure = (double)kit.Cure;
                // Essential Dignity: 400 rising to 900 as the target falls to 30% health.
                if (kit.Name == "Essential Dignity" && chara->MaxHealth > 0)
                    cure = 400 + 500 * Math.Clamp((1.0 - (double)chara->Health / chara->MaxHealth) / 0.7, 0.0, 1.0);
                var amount = (uint)(chara->MaxHealth * HealPerPotency * cure);
                chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + (ulong)amount);
                healed.Add((member, amount));
                if (kit.ShieldOfHeal > 0f) AddShield(member, kit.Name, amount * (double)kit.ShieldOfHeal, kit.ShieldSeconds);
            }
            if (kit.HotCure > 0) ListFor(hots, member).Add(new Hot { PerTick = chara->MaxHealth * HealPerPotency * kit.HotCure, Until = clock + kit.HotSeconds });
            if (kit.ShieldOfMaxHp > 0f) AddShield(member, kit.Name, chara->MaxHealth * (double)kit.ShieldOfMaxHp, kit.ShieldSeconds);
            if (kit.ShieldPotency > 0) AddShield(member, kit.Name, chara->MaxHealth * HealPerPotency * kit.ShieldPotency, kit.ShieldSeconds);
        }

        if (kit.MitSeconds > 0f)
            foreach (var member in Reached(kit.MitScope))
            {
                var list = ListFor(effects, member);
                list.RemoveAll(e => e.Name == kit.Name);
                list.Add(new Effect { Name = kit.Name, All = kit.All, Physical = kit.Physical, Magic = kit.Magic, Until = clock + kit.MitSeconds });
                Show(member, kit.StatusId, kit.MitSeconds);
            }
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

    private static void AddShield(SimCharacter member, string name, double hp, float seconds)
    {
        var list = ListFor(shields, member);
        list.RemoveAll(s => s.Name == name);
        list.Add(new Shield { Name = name, Hp = hp, Until = clock + MathF.Max(1f, seconds) });
    }

    // Damage the player dealt: with Bloodbath or its like up, a share comes back as health.
    public static void OnDamageDealt(SimWorld world, uint amount, SimCharacter? actor = null)
    {
        if ((actor ?? world.Party.Player) is not { } me || !me.IsAlive()) return;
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
            left -= taken;
            if (left <= 0) break;
        }
        list.RemoveAll(s => s.Hp <= 0.5);
        return (uint)left;
    }

    public static void Tick(SimWorld world, float deltaSeconds)
    {
        clock += deltaSeconds;
        foreach (var list in effects.Values) list.RemoveAll(e => e.Until <= clock);
        foreach (var list in shields.Values) list.RemoveAll(s => s.Until <= clock);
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
        sinceTick = 0f;
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || !member.IsAlive() || !hots.TryGetValue((ulong)member.GameObjectId, out var ticking)) continue;
            ticking.RemoveAll(h => h.Until <= clock - 3f);
            var chara = Of(member);
            if (chara == null || chara->Health == 0 || ticking.Count == 0) continue;
            chara->Health = (uint)Math.Min(chara->MaxHealth, chara->Health + (ulong)ticking.Sum(h => h.PerTick));
        }
    }
}
