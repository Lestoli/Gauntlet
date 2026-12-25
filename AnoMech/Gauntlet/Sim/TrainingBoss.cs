using System;
using System.Linq;
using System.Text.RegularExpressions;
using AnoMech;
using AnoMech.Core.Native.Implementations;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Multiplayer;
using Dalamud.Game.ClientState.Objects.Enums;
using Dalamud.Game.ClientState.Objects.Types;
using FFXIVClientStructs.FFXIV.Client.Game;
using Lumina.Excel.Sheets;

namespace Gauntlet.Sim;

// Gives the simulated boss a health bar that the party's own actions take down, so a rotation can be
// practised against the fight's timeline. The simulator already plays every job's gauges, combos
// and procs client-side; this adds the damage: each action's tooltip potency turned into a number,
// shown as flytext and taken off the boss. In multiplayer the host keeps the one true total and
// every client reports what it dealt.
public sealed unsafe class TrainingBoss
{
    private static readonly Regex PotencyText = new(@"potency of ([\d,]+)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex DotText = new(@"damage over time[\s\S]{0,60}?(?<!Cure )Potency:\s*([\d,]+)[\s\S]{0,60}?Duration:\s*(\d+)s", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex GroundText = new(@"dealing (?:\w+ )?damage (?:with a potency of ([\d,]+) )?to any enemies who enter\.?\s*(?:Potency:\s*([\d,]+)\s*)?Duration:\s*(\d+)s", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    // A potency table by steps (a dance finish), Repertoire stacks (Pitch Perfect) or Coda (Radiant
    // Encore); not the same table's damage-bonus rows, which are percentages.
    private static readonly Regex StepText = new(@"(\d) (?:Steps?|Repertoire Stacks?|Coda):\s*([\d,]+)(?![\d,%])", RegexOptions.Compiled);
    private static readonly Regex ComboText = new(@"Combo Potency:\s*([\d,]+)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    // "340 when executed from a target's rear." and "Rear Combo Potency: 440", as the tooltips word positionals.
    private static readonly Regex PositionalText = new(@"([\d,]+)\s+when executed from a target's (rear|flank)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex PositionalComboText = new(@"(Rear|Flank)(?: Positional)? Combo Potency:\s*([\d,]+)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex PositionalLabelText = new(@"(Rear|Flank) Positional Potency:\s*([\d,]+)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private readonly System.Collections.Generic.Dictionary<uint, (int Base, int Combo, int Dot, int DotSeconds)> potencies = new();
    // Where an action wants the player to stand, and what it is worth from there, alone and in its combo.
    private readonly System.Collections.Generic.Dictionary<uint, (bool Rear, int Base, int Combo)> positionals = new();
    private const ushort TrueNorth = 1250;
    private const float ConfirmDelay = 0.6f;
    private readonly System.Collections.Generic.Queue<(float At, uint Sequence, uint After, byte Index)> confirmations = new();
    private readonly System.Collections.Generic.HashSet<uint> explained = new();
    // The local player's damage over time on the boss, by the action that applied it. The server
    // ticks every 3 seconds; so does this.
    private readonly System.Collections.Generic.Dictionary<uint, (float PerTick, float Remaining)> dots = new();
    private float sinceDotTick;
    private double botCarry;
    private readonly Random rolls = new();

    public bool Armed { get; private set; }
    public uint Hp { get; private set; }
    public uint MaxHp { get; private set; }
    // Seconds since the first hit landed; the clock stops when the boss dies.
    public float Elapsed { get; private set; }
    public ulong MyDamage { get; private set; }
    public ulong PartyDamage => MaxHp - Hp;
    public bool Defeated => Armed && MaxHp > 0 && Hp == 0;
    public event System.Action? Killed;

    private bool host;
    private bool started;
    private float sinceBroadcast;
    private uint lastBroadcastHp;

    public uint BossBaseId { get; private set; }

    public void Arm(uint maxHp, bool asHost, uint bossBaseId)
    {
        Armed = true;
        BossBaseId = bossBaseId;
        dots.Clear();
        confirmations.Clear();
        star = -1f;
        petQueue.Clear();
        ownBuffs.Clear();
        guaranteed = default;
        wildfire = default;
        seatBuffs.Clear();
        partyBuffs.Clear();
        hostPartyFactor = 1f;
        botCarry = 0;
        host = asHost;
        MaxHp = Hp = Math.Max(1u, maxHp);
        pools.Clear();
        gates.Clear();
        adds.Clear();
        Elapsed = 0f;
        MyDamage = 0;
        started = false;
        lastBroadcastHp = 0;
    }

    public void Disarm() => Armed = false;

    // ---- Bosses fought side by side (Chaos and Exdeath): each keeps its own health, and the one a
    // hit lands on is the one counted. A gated boss takes damage only from those holding its status;
    // anyone else's hit shows Invulnerable, as the game does.
    private readonly System.Collections.Generic.Dictionary<uint, (uint Hp, uint Max)> pools = new();
    private readonly System.Collections.Generic.Dictionary<uint, ushort> gates = new();
    public bool LastInvulnerable { get; private set; }

    public void AddBoss(uint baseId, uint maxHp, ushort gate)
    {
        if (gate != 0) gates[baseId] = gate;
        if (!Armed || baseId == BossBaseId) return;
        pools[baseId] = (Math.Max(1u, maxHp), Math.Max(1u, maxHp));
    }

    // Lesser enemies beside the boss: killing one is not killing the boss.
    private readonly System.Collections.Generic.HashSet<uint> adds = [];
    public bool IsAdd(uint baseId) => adds.Contains(baseId);

    public void AddExtra(uint baseId, uint maxHp)
    {
        if (!Armed || baseId == BossBaseId && !adds.Contains(baseId)) return;
        adds.Add(baseId);
        if (baseId == BossBaseId) MaxHp = Hp = Math.Max(1u, maxHp);
        else pools[baseId] = (Math.Max(1u, maxHp), Math.Max(1u, maxHp));
    }

    // An add that has gone: whoever was counted against it is back on the boss.
    public void DropExtra(uint baseId, uint bossId)
    {
        adds.Remove(baseId);
        if (baseId != BossBaseId) { pools.Remove(baseId); return; }
        if (!pools.Remove(bossId, out var pool)) return;
        BossBaseId = bossId;
        (Hp, MaxHp) = pool;
        dots.Clear();
        confirmations.Clear();
    }

    public void Gate(uint baseId, ushort status)
    {
        if (status != 0) gates[baseId] = status;
    }

    // Everyone with health here, the boss first.
    public System.Collections.Generic.IEnumerable<(uint Base, uint Hp, uint Max)> Everyone => pools.Select(p => (p.Key, p.Value.Hp, p.Value.Max)).Prepend((BossBaseId, Hp, MaxHp));
    public uint MaxOf(uint baseId) => baseId == BossBaseId ? MaxHp : pools.TryGetValue(baseId, out var pool) ? pool.Max : 0u;
    public uint HpOf(uint baseId) => baseId == BossBaseId ? Hp : pools.TryGetValue(baseId, out var pool) ? pool.Hp : 0u;

    // Bars that boss to this character: it holds a gate status the character lacks.
    // Only once the statuses are handed out: until then either boss can be hit.
    public bool Barred(uint baseId, AnoMech.Core.SimObjects.SimCharacter? who)
        => gates.TryGetValue(baseId, out var status) && who != null && !who.HasStatus(status)
           && Plugin.Game?.World.Party is { } party && Enumerable.Range(0, 8).Any(i => party.Get(i) is { } m && m.HasStatus(status));

    private void Focus(ulong targetObjectId)
    {
        if (pools.Count == 0) return;
        var target = Plugin.ObjectTable.FirstOrDefault(o => o.GameObjectId == targetObjectId);
        if (target == null || target.BaseId == BossBaseId || !pools.TryGetValue(target.BaseId, out var pool)) return;
        pools[BossBaseId] = (Hp, MaxHp);
        pools.Remove(target.BaseId);
        BossBaseId = target.BaseId;
        (Hp, MaxHp) = pool;
        dots.Clear();
        confirmations.Clear();
    }

    // What bots have dealt to each enemy, whatever its health did: for setting its health (tests only read it).
    public readonly System.Collections.Generic.Dictionary<uint, double> Dealt = new();
    public void Count(uint baseId, double amount) => Dealt[baseId] = (Dealt.TryGetValue(baseId, out var before) ? before : 0) + amount;

    public void DamageTo(uint baseId, uint amount)
    {
        if (!Armed || !host) return;
        if (baseId == BossBaseId) { started = true; Take(amount); return; }
        if (!pools.TryGetValue(baseId, out var pool) || pool.Hp == 0) return;
        started = true;
        pools[baseId] = (pool.Hp > amount ? pool.Hp - amount : 0u, pool.Max);
    }

    // Started part of the way through: what the party would have done by then is done.
    public void Already(uint baseId, double left)
    {
        if (!Armed || !host) return;
        if (baseId == BossBaseId) Hp = Math.Max(1u, (uint)(MaxHp * left));
        else if (pools.TryGetValue(baseId, out var pool)) pools[baseId] = (Math.Max(1u, (uint)(pool.Max * left)), pool.Max);
    }

    // Their health, as a share of the whole, made the same.
    public void Even(System.Collections.Generic.List<uint> bases)
    {
        if (!Armed || !host || bases.Count < 2 || bases.Any(b => HpOf(b) == 0)) return;
        var share = bases.Average(b => HpOf(b) / (double)MaxOf(b));
        foreach (var b in bases)
        {
            var hp = Math.Max(1u, (uint)(MaxOf(b) * share));
            if (b == BossBaseId) Hp = hp; else pools[b] = (hp, pools[b].Max);
        }
    }

    private IGameObject? Boss()
    {
        var baseId = BossBaseId;
        return Plugin.ObjectTable.FirstOrDefault(o => o.ObjectKind == ObjectKind.BattleNpc && o.BaseId == baseId && o.IsTargetable);
    }

    public void Tick(float deltaSeconds)
    {
        if (!Armed || !GauntletCore.InSim) return;
        if (started && Hp > 0) Elapsed += deltaSeconds;
        if (Boss() is { } boss)
        {
            var chara = (FFXIVClientStructs.FFXIV.Client.Game.Character.Character*)boss.Address;
            if (chara->MaxHealth != MaxHp) chara->MaxHealth = MaxHp;
            if (chara->Health != Hp) chara->Health = Hp;
        }
        foreach (var (other, pool) in pools)
            foreach (var o in Plugin.ObjectTable)
            {
                if (o.ObjectKind != ObjectKind.BattleNpc || o.BaseId != other || !o.IsTargetable) continue;
                var chara = (FFXIVClientStructs.FFXIV.Client.Game.Character.Character*)o.Address;
                if (chara->MaxHealth != pool.Max) chara->MaxHealth = pool.Max;
                if (chara->Health != pool.Hp) chara->Health = pool.Hp;
            }
        while (confirmations.Count > 0 && confirmations.Peek().At <= Elapsed)
        {
            var (_, sequence, after, index) = confirmations.Dequeue();
            if (Boss() is { } confirmed && SlotOf(confirmed.Address) is >= 0 and var slot)
                BattleCharaProxy.ForSlot(slot).ReceiveEffectResult(sequence, index, Math.Min(after, Hp));
        }
        buffClock += deltaSeconds;
        Snapshot(deltaSeconds);
        TickDots(deltaSeconds);
        TickPets();
        if (!host) return;
        sinceBroadcast += deltaSeconds;
        // Also every couple of seconds unchanged, so a peer that joined the run late still arms.
        if (sinceBroadcast >= 0.25f && Hp != lastBroadcastHp || sinceBroadcast >= 2f)
        {
            sinceBroadcast = 0f;
            lastBroadcastHp = Hp;
            Plugin.Multiplayer?.GauntletBroadcast(new GauntletBossHpMessage(Hp, MaxHp, Elapsed, BossBaseId, GauntletCore.Store.DamagePerPotency, PartyDamageFactor));
        }
    }

    // What this action deals to the boss right now, or nothing when it isn't aimed at it. Read
    // before the client advances its combo, so a combo step sees the step it follows.
    public (uint Amount, bool Crit, bool Direct) Roll(uint actionId, ulong targetObjectId)
    {
        LastInvulnerable = false;
        if (Armed) Focus(targetObjectId);
        if (Armed && Boss() is { } barred && barred.GameObjectId == targetObjectId && Barred(BossBaseId, Plugin.Game?.World.Party.Player))
        {
            LastInvulnerable = true;
            return default;
        }
        if (!Armed || Hp == 0 || Boss() is not { } boss) return default;
        NoteBuffs(actionId, true);
        var actionName = Natives.Data.ActionName(actionId);
        // Astrologian's star goes off by itself after 20 seconds; set off by hand it is the button's own hit.
        if (actionName.Equals("Earthly Star", StringComparison.OrdinalIgnoreCase)) star = Elapsed;
        if (actionName.Equals("Stellar Detonation", StringComparison.OrdinalIgnoreCase)) petQueue.RemoveAll(p => p.Name.Equals("Earthly Star", StringComparison.OrdinalIgnoreCase));
        if (PetHits.TryGetValue(Natives.Data.ActionName(actionId), out var pet))
            foreach (var (at, p) in pet) petQueue.Add((Elapsed + at, p, actionName));
        else pet = null;
        // Aimed at the boss, or an attack around the player (or at the ground) that reaches it.
        if (boss.GameObjectId != targetObjectId && !Reaches(actionId, boss))
        {
            if (explained.Add(actionId)) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] no damage for {Natives.Data.ActionName(actionId)} ({actionId}): not aimed at the boss (target {targetObjectId:X}).");
            return default;
        }
        var (basePotency, comboPotency, dotPotency, dotSeconds) = PotencyOf(actionId);
        if (dotPotency > 0 && dotSeconds > 0)
            dots[actionId] = (dotPotency * PerPotency * 1.12f * DamageFactor * EnochianFactor, dotSeconds);
        // Iron Jaws starts both of its bard's wounds over, as strong as they would be now.
        if (actionName.Equals("Iron Jaws", StringComparison.OrdinalIgnoreCase))
            foreach (var id in dots.Keys.ToList())
                if (DotOf(id) is { Potency: > 0 } wound) dots[id] = (wound.Potency * PerPotency * 1.12f * DamageFactor, wound.Seconds);
        var potency = basePotency;
        if (comboPotency > 0 && Natives.Data.Action(actionId) is { ComboFrom: not 0 } row)
        {
            var am = ActionManager.Instance();
            if (am != null && am->Combo.Action == row.ComboFrom && am->Combo.Timer > 0f) potency = comboPotency;
        }
        // A positional met (or True North up) swaps in the better number, alone or in its combo.
        // "Opo-opo's Fury Potency: 460" and its like: the better number while holding that status.
        lastPositionalMet = null;
        if (positionals.TryGetValue(actionId, out var positional)) lastPositionalMet = PositionalMet(boss, positional.Rear);
        if (lastPositionalMet == true)
        {
            var inCombo = comboPotency > 0 && potency == comboPotency;
            var better = inCombo ? positional.Combo : positional.Base;
            if (better > potency) potency = better;
        }
        // "Requiescat Potency: 920", "Enhanced Gibbet Potency: 460", "Flank Enhanced Potency: 520":
        // the better number while holding the status the line names (and, where it says so, from
        // the right side). Read as things stood before this action, which spends some of them.
        if (potency > 0)
            foreach (var (status, worth, sided) in ConditionsOf(actionId))
                if (worth > potency && Held(status) > 0 && (!sided || lastPositionalMet == true)) potency = worth;
        var weaponskill = Natives.Data.Action(actionId) is { ActionCategory: 3 };
        // What a gauge or a stack count adds, by the tooltip's own rule.
        if (actionName.Equals("Six-sided Star", StringComparison.OrdinalIgnoreCase)) potency += 80 * before.Chakra;
        else if (actionName.Equals("Apex Arrow", StringComparison.OrdinalIgnoreCase)) potency = Math.Max(potency, Most(actionId, 700) * Math.Clamp(before.SoulVoice, 20, 100) / 100);
        // Barrage: the next Refulgent Arrow strikes three times.
        else if (actionName.Equals("Refulgent Arrow", StringComparison.OrdinalIgnoreCase) && Held("Barrage") > 0) potency *= 3;
        else if (actionName.Equals("Aeolian Edge", StringComparison.OrdinalIgnoreCase) && before.Kazematoi > 0) potency += 100;
        else if (actionName.Equals("Stellar Detonation", StringComparison.OrdinalIgnoreCase)) potency = star >= 0f && Elapsed - star >= 10f ? 310 : 205;
        if (Held("Kassatsu") > 0 && Ninjutsu.Contains(actionName)) potency = (int)(potency * 1.3f);
        else if (actionName.Equals("Plentiful Harvest", StringComparison.OrdinalIgnoreCase)) potency = Math.Min(1000, potency + 40 * Math.Max(0, Held("Immortal Sacrifice") - 1));
        else if (actionName.Equals("Scathe", StringComparison.OrdinalIgnoreCase) && rolls.NextDouble() < 0.2) potency *= 2;
        // Ninja's shadow strikes with each weaponskill while Bunshin has stacks left.
        if (weaponskill && potency > 0 && Held("Bunshin") > 0) potency += 160;
        // Wildfire: counts the weaponskills landed in its ten seconds, then goes off for that many
        // (240 each at level 100, up to six), or at once when Detonator is pressed.
        if (actionName.Equals("Wildfire", StringComparison.OrdinalIgnoreCase)) wildfire = (buffClock + 10f, 0);
        else if (wildfire.Until > buffClock)
        {
            if (weaponskill && potency > 0 && wildfire.Count < 6) wildfire.Count++;
            if (actionName.Equals("Detonator", StringComparison.OrdinalIgnoreCase)) wildfire.Until = buffClock;
        }
        // Red mage: the proc the simulator rolls at 50% or 20% is certain under Acceleration, and
        // for Verflare and Verholy when their own mana is the lower one.
        if (Plugin.ObjectTable.LocalPlayer?.ClassJob.RowId == 35 && Plugin.Game?.World.Party.Player is { } mage)
        {
            ushort sure35 = actionId switch
            {
                25855 or 7505 when Held("Acceleration") > 0 => 1234,
                25856 or 7507 when Held("Acceleration") > 0 => 1235,
                7525 when before.Black < before.White => 1234,
                7526 when before.White < before.Black => 1235,
                _ => 0,
            };
            if (sure35 != 0 && !mage.HasStatus(sure35)) mage.AddStatus(sure35, 30f);
        }
        // Machinist's turret hits harder the more Battery it was set up with (the table is for 75).
        if (pet != null && actionName.Contains("Automaton Queen", StringComparison.OrdinalIgnoreCase) && before.Battery >= 50)
            for (var i = petQueue.Count - pet.Length; i < petQueue.Count; i++)
                if (i >= 0) petQueue[i] = petQueue[i] with { Potency = petQueue[i].Potency * before.Battery / 75 };
        if (potency <= 0 && dotPotency <= 0)
        {
            NoDamageFound.Add($"{Natives.Data.ActionName(actionId)} ({actionId})");
            if (explained.Add(actionId))
            {
                var tooltip = Tooltip(actionId);
                AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] no damage for {Natives.Data.ActionName(actionId)} ({actionId}): no potency read from \"{tooltip.Replace('\n', ' ')}\"");
            }
        }
        // Black mage: Astral Fire strengthens fire and weakens ice, Umbral Ice weakens fire, by
        // the stacks held when the spell went off.
        if (Plugin.ObjectTable.LocalPlayer?.ClassJob.RowId == 25 && before.Element != 0)
        {
            var tip = Tooltip(actionId);
            var stacks = Math.Clamp(Math.Abs(before.Element), 1, 3);
            if (tip.Contains("Deals fire damage", StringComparison.OrdinalIgnoreCase))
                potency = (int)(potency * (before.Element > 0 ? 1.2f + 0.2f * stacks : 1f - 0.1f * stacks));
            else if (tip.Contains("Deals ice damage", StringComparison.OrdinalIgnoreCase) && before.Element > 0)
                potency = (int)(potency * (1f - 0.1f * stacks));
            potency = (int)(potency * EnochianFactor);
        }
        // Inner Release, Reassemble, Life Surge: the next weaponskills are sure to be critical (and direct).
        // "Potency is increased to 680 when executed after Reawaken": the better number in sequence.
        var after = AfterText.Match(Tooltip(actionId));
        if (after.Success && int.TryParse(after.Groups[1].Value.Replace(",", ""), out var inOrder) && inOrder > potency
            && lastAction.Equals(after.Groups[2].Value.Trim(), StringComparison.OrdinalIgnoreCase))
            potency = inOrder;
        if (potency > 0 || dotPotency > 0) lastAction = actionName;
        var sure = (Crit: false, Direct: false);
        // "Delivers a critical direct hit" (Inner Chaos, Starfall Dance), "a critical hit" (Midare Setsugekka).
        var said = Tooltip(actionId);
        if (said.Contains("critical direct hit", StringComparison.OrdinalIgnoreCase)) sure = (true, true);
        else if (said.Contains("Delivers a critical hit", StringComparison.OrdinalIgnoreCase)) sure = (true, false);
        if (guaranteed.Stacks > 0 && guaranteed.Until > buffClock && potency > 0 && weaponskill && Guaranteed(guaranteed.By, actionName))
        {
            sure = (true, sure.Direct || guaranteed.Direct);
            guaranteed.Stacks--;
        }
        if (Guarantees.TryGetValue(actionName, out var grant))
            guaranteed = (grant.Stacks, buffClock + grant.Seconds, grant.Direct, actionName);
        var hit = RollPotency(potency, FormGuaranteesCrit(actionId) || sure.Crit, sure.Direct);
        // Monk: a critical weaponskill opens a chakra (Deep Meditation). The simulator's own job
        // table only knows the Meditation button, since it has no hit to be critical.
        // Under Brotherhood, each of its own weaponskills and spells has a further 20% chance of one.
        if (Plugin.ObjectTable.LocalPlayer?.ClassJob.RowId == 20 && !actionName.Equals("Six-sided Star", StringComparison.OrdinalIgnoreCase))
        {
            if (hit.Crit && weaponskill) OpenChakra();
            if (potency > 0 && Held("Meditative Brotherhood") > 0 && Natives.Data.Action(actionId) is { ActionCategory: 2 or 3 } && rolls.NextDouble() < 0.2) OpenChakra();
        }
        if (hit.Amount > 0 && lastPositionalMet == true) greens[hit.Amount] = Elapsed + 3f;
        return hit;
    }

    // Whether the last action rolled had a positional, and whether it was met.
    private bool? lastPositionalMet;
    private static readonly Regex FuryText = new(@"([A-Za-z-]+'s Fury) Potency:\s*([\d,]+)", RegexOptions.Compiled);
    private readonly System.Collections.Generic.Dictionary<uint, (string Status, int Potency)> furies = new();
    // Damage numbers about to pop that came from a positional that was met, by amount, each with when to forget it.
    private readonly System.Collections.Generic.Dictionary<uint, float> greens = new();
    private static readonly Regex FormCritText = new(@"Form Bonus:[^\r\n]{0,40}critical", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private static readonly Regex FormNameText = new(@"(Opo-opo|Raptor|Coeurl) Form Bonus", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    private readonly System.Collections.Generic.Dictionary<uint, ushort> formCrits = new();

    // A tooltip saying its form bonus is a guaranteed critical hit: the hit crits when used from
    // that form, or from anything that stands in for every form.
    private bool FormGuaranteesCrit(uint actionId)
    {
        if (!formCrits.TryGetValue(actionId, out var form))
        {
            var text = Tooltip(actionId);
            form = 0;
            if (FormCritText.IsMatch(text) && FormNameText.Match(text) is { Success: true } named)
                form = named.Groups[1].Value.ToLowerInvariant() switch { "opo-opo" => (ushort)107, "raptor" => (ushort)108, _ => (ushort)109 };
            formCrits[actionId] = form;
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] {Natives.Data.ActionName(actionId)} ({actionId}) form crit: {(form == 0 ? "none read" : form.ToString())} from \"{text.Replace('\n', ' ')}\"");
        }
        if (form == 0 || Plugin.Game?.World.Party.Player is not { } me) return false;
        // The form itself, Perfect Balance, or Formless Fist.
        return me.ActiveStatuses.Any(s => s.StatusId == form || s.StatusId is 110 or 2513);
    }

    // A positional that was met shows its number in green; missed, it is the ordinary colour.
    public void HookFlyText() => Plugin.FlyText.FlyTextCreated += OnFlyText;
    public void UnhookFlyText() => Plugin.FlyText.FlyTextCreated -= OnFlyText;

    private void OnFlyText(ref Dalamud.Game.Gui.FlyText.FlyTextKind kind, ref int val1, ref int val2, ref Dalamud.Game.Text.SeStringHandling.SeString text1,
        ref Dalamud.Game.Text.SeStringHandling.SeString text2, ref uint color, ref uint icon, ref uint damageTypeIcon, ref float yOffset, ref bool handled)
    {
        if (!Armed || greens.Count == 0 || val1 <= 0) return;
        foreach (var stale in greens.Where(g => g.Value < Elapsed).Select(g => g.Key).ToList()) greens.Remove(stale);
        if (!greens.Remove((uint)val1)) return;
        color = 0xFF40E060;
    }

    // An action's tooltip as the game shows it. The numbers in it are not plain text: most are
    // written as "this much at this level, that much above it", which only comes out once the
    // text is evaluated for the player; read raw, the potency is simply missing.
    public static string Tooltip(uint actionId)
    {
        try { return Natives.Data.ActionTooltip(actionId); }
        catch (Exception) { return ""; }
    }

    public ulong BossObjectId => Armed && Boss() is { } boss ? boss.GameObjectId : 0;

    // An attack with no target of its own (a circle around the player, a cone ahead of them)
    // still hits a boss standing inside its reach.
    private static bool Reaches(uint actionId, IGameObject boss)
    {
        if (Natives.Data.Action(actionId) is not { EffectRange: > 0 } row || Plugin.ObjectTable.LocalPlayer is not { } me) return false;
        if (row.CanTargetHostile) return false;
        var dx = boss.Position.X - me.Position.X;
        var dz = boss.Position.Z - me.Position.Z;
        var reach = row.EffectRange + boss.HitboxRadius;
        return dx * dx + dz * dz <= reach * reach;
    }

    // Behind is the quarter of the circle at the boss's back, flank the quarter on either side.
    private static bool PositionalMet(IGameObject boss, bool rear)
    {
        if (Plugin.ObjectTable.LocalPlayer is not { } me) return false;
        if (Plugin.Game?.World.Party.Player is { } sim && sim.ActiveStatuses.Any(s => s.StatusId == TrueNorth)) return true;
        var angle = MathF.Atan2(me.Position.X - boss.Position.X, me.Position.Z - boss.Position.Z) - boss.Rotation;
        while (angle > MathF.PI) angle -= 2 * MathF.PI;
        while (angle < -MathF.PI) angle += 2 * MathF.PI;
        var off = MathF.Abs(angle);
        return rear ? off >= 0.75f * MathF.PI : off is >= 0.25f * MathF.PI and < 0.75f * MathF.PI;
    }

    // How a player's hit is typed for its number: physical or magical, never the "unique" mark a
    // typeless hit gets. The sheet says for most actions; the job decides for the rest and for autos.
    public static (byte AttackType, byte Aspect) DamageTypeOf(uint actionId)
    {
        var type = Natives.Data.Action(actionId)?.AttackType ?? 0;
        if (type is >= 1 and <= 5) return ((byte)type, 7);
        var job = Plugin.PlayerState.ClassJob.RowId;
        var magic = job is 6 or 7 or 24 or 25 or 26 or 27 or 28 or 33 or 35 or 36 or 40 or 42;
        var spell = Natives.Data.Action(actionId)?.ActionCategory == 2;
        return ((byte)(magic || spell ? 5 : job is 2 or 20 ? 3 : job is 5 or 23 or 31 or 38 or 4 or 22 ? 2 : 1), 7);
    }

    // Actions used on the boss whose tooltip gave no potency to work from, for the window: either
    // they really deal none, or the wording is one the reader doesn't know yet.
    public System.Collections.Generic.SortedSet<string> NoDamageFound { get; } = new();

    // An auto-attack swing at the boss; the simulator runs the weapon timer.
    // Attack is 90 potency and Shot 80 on a 3-second weapon; a faster or slower one scales each swing to match.
    public (uint Amount, bool Crit, bool Direct) RollAuto(ulong targetObjectId, bool ranged, float weaponDelay = 3f)
    {
        if (Armed) Focus(targetObjectId);
        if (Armed && Barred(BossBaseId, Plugin.Game?.World.Party.Player)) return default;
        if (!Armed || Hp == 0 || Boss() is not { } boss || boss.GameObjectId != targetObjectId) return default;
        return RollPotency((int)MathF.Round((ranged ? 80 : 90) * Math.Clamp(weaponDelay, 1f, 5f) / 3f));
    }

    // What the player's last few actions did, to go out with the action to everyone else in the session.
    private readonly System.Collections.Generic.List<(uint Action, uint Amount, byte Flags)> landed = new();
    private (bool Crit, bool Direct) lastRoll;

    public (uint Amount, byte Flags) TakeLanded(uint actionId)
    {
        var i = landed.FindIndex(l => l.Action == actionId);
        if (i < 0) return default;
        var hit = landed[i];
        landed.RemoveAt(i);
        return (hit.Amount, hit.Flags);
    }

    // What the player's last few heals rolled their luck from, for the host to roll the same.
    private readonly System.Collections.Generic.List<(uint Action, int Seed)> seeds = new();
    public void NoteSeed(uint actionId, int seed)
    {
        if (seeds.Count > 8) seeds.RemoveAt(0);
        seeds.Add((actionId, seed));
    }
    public int TakeSeed(uint actionId)
    {
        var i = seeds.FindLastIndex(s => s.Action == actionId);
        return i < 0 ? 0 : seeds[i].Seed;
    }

    private readonly System.Collections.Generic.List<(uint Action, System.Collections.Generic.List<(AnoMech.Core.SimObjects.SimCharacter Member, uint Amount)> Healed)> mended = new();

    public void NoteHealed(uint actionId, System.Collections.Generic.List<(AnoMech.Core.SimObjects.SimCharacter Member, uint Amount)> healed)
    {
        if (!Armed || healed.Count == 0) return;
        if (mended.Count > 8) mended.RemoveAt(0);
        mended.Add((actionId, healed));
    }

    public System.Collections.Generic.List<(AnoMech.Core.SimObjects.SimCharacter Member, uint Amount)>? TakeHealed(uint actionId)
    {
        var i = mended.FindIndex(m => m.Action == actionId);
        if (i < 0) return null;
        var healed = mended[i].Healed;
        mended.RemoveAt(i);
        return healed;
    }

    // Whatever no action claimed by the time they went out belongs to none that comes later.
    public void ForgetLanded()
    {
        landed.Clear();
        mended.Clear();
        seeds.Clear();
    }

    // A peer's hit, shown on the host: confirmed on the boss like the host's own.
    public void ConfirmPeerHit(uint sequence, byte index)
    {
        if (!Armed || sequence == 0) return;
        confirmations.Enqueue((Elapsed + ConfirmDelay, sequence, Hp, index));
    }

    // ---- Damage buffs: read from each action's own tooltip, like its potency.
    // Self: only its user's damage. Party: everyone's, kept by the host and sent to all.
    public sealed record Buff(string Key, float Factor, float Seconds, bool Party);

    private static readonly System.Collections.Generic.Dictionary<uint, System.Collections.Generic.List<Buff>> buffKits = new();
    private static readonly (Regex Pattern, float PerPercent, bool AlwaysParty)[] BuffTexts =
    [
        (new(@"[Ii]ncreas(?:es|ing) (?:own )?(?:magic )?damage dealt by (\d+)%", RegexOptions.Compiled), 0.01f, false),
        (new(@"damage dealt by (?:self and )?(?:all )?(?:nearby )?party members(?: within[^.\n]{0,40}?)? by (\d+)%", RegexOptions.Compiled), 0.01f, true),
        (new(@"damage you deal (?:the )?target by (\d+)%", RegexOptions.Compiled), 0.01f, false),
        (new(@"[Ii]ncreas(?:es|ing) (?:target's |magic )?damage taken (?:by all nearby enemies )?by (\d+)%", RegexOptions.Compiled), 0.01f, true),
        // A critical hit is about 58% more and a direct hit 25% more, so a rate buff is worth that share.
        (new(@"[Ii]ncreas(?:es|ing) (?:the )?critical hit rate[^.\n]{0,80}?by (\d+)%", RegexOptions.Compiled), 0.0058f, false),
        (new(@"rate at which target takes critical hits by (\d+)%", RegexOptions.Compiled), 0.0058f, true),
        (new(@"direct hit rate[^.\n]{0,80}?by (\d+)%", RegexOptions.Compiled), 0.0025f, false),
    ];
    private static readonly Regex BuffName = new(@"(?:Grants|with) (?:a stack of |the effect of )?([A-Z][A-Za-z' -]+?)(?:,|\s{2}| to |$)", RegexOptions.Compiled);
    private static readonly Regex BuffSeconds = new(@"Duration:\s*(\d+)s", RegexOptions.Compiled);

    public static System.Collections.Generic.List<Buff> BuffsOf(uint actionId)
    {
        if (buffKits.TryGetValue(actionId, out var known)) return known;
        var found = new System.Collections.Generic.List<Buff>();
        var text = Tooltip(actionId);
        var name = Natives.Data.ActionName(actionId);
        // Buffs whose size the tooltip gives as a table, or that belong to the action a button turns into.
        if (name.Equals("Radiant Finale", StringComparison.OrdinalIgnoreCase)) found.Add(new Buff(name, 1.06f, 20f, true));
        else if (name.EndsWith("Technical Finish", StringComparison.OrdinalIgnoreCase)) found.Add(new Buff("Technical Finish", 1.05f, 20f, true));
        else if (name.EndsWith("Standard Finish", StringComparison.OrdinalIgnoreCase)) found.Add(new Buff("Standard Finish", 1.05f, 60f, false));
        else if (name.Equals("Starry Muse", StringComparison.OrdinalIgnoreCase)) found.Add(new Buff(name, 1.05f, 20f, true));
        else if (name.Equals("Finishing Move", StringComparison.OrdinalIgnoreCase)) found.Add(new Buff("Standard Finish", 1.05f, 60f, false));
        else if (text.Length > 0)
            foreach (var (pattern, perPercent, alwaysParty) in BuffTexts)
                foreach (Match m in pattern.Matches(text))
                {
                    if (!int.TryParse(m.Groups[1].Value, out var percent) || percent is <= 0 or > 200) continue;
                    var before = text[Math.Max(0, m.Index - 110)..m.Index];
                    var party = alwaysParty || before.Contains("party members", StringComparison.OrdinalIgnoreCase)
                        || m.Value.Contains("party members", StringComparison.OrdinalIgnoreCase);
                    var named = BuffName.Matches(before);
                    var key = named.Count > 0 ? named[^1].Groups[1].Value.Trim() : name;
                    if (key.EndsWith(" Effect", StringComparison.Ordinal)) key = key[..^7];
                    var seconds = BuffSeconds.Match(text, m.Index) is { Success: true } d ? float.Parse(d.Groups[1].Value) : 20f;
                    found.Add(new Buff($"{key}/{perPercent}", 1f + percent * perPercent, seconds, party));
                }
        // "Own damage by 10% and party members' by 5%" (Embolden): its user gets the larger one only.
        if (found.Count > 1 && found.Exists(b => b.Party) && found.Exists(b => !b.Party))
        {
            var shared = found.Find(b => b.Party)!;
            found = found.ConvertAll(b => b.Party ? b : b with { Factor = b.Factor / shared.Factor });
        }
        if (found.Count > 0)
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] buffs of {name} ({actionId}): {string.Join(", ", found.ConvertAll(b => $"{b.Key} x{b.Factor:0.###} {b.Seconds}s {(b.Party ? "party" : "self")}"))}");
        return buffKits[actionId] = found;
    }

    private readonly System.Collections.Generic.Dictionary<string, (float Factor, float Until)> ownBuffs = new();
    private readonly System.Collections.Generic.Dictionary<string, (float Factor, float Until)> partyBuffs = new();
    private float buffClock;
    private float hostPartyFactor = 1f;

    // This client's own action (mine), or another player's as the host hears of it.
    public void NoteBuffs(uint actionId, bool mine)
    {
        if (!Armed) return;
        foreach (var buff in BuffsOf(actionId))
        {
            if (buff.Party) { if (host) partyBuffs[buff.Key] = (buff.Factor, buffClock + buff.Seconds); }
            else if (mine) ownBuffs[buff.Key] = (buff.Factor, buffClock + buff.Seconds);
        }
    }

    private float Product(System.Collections.Generic.Dictionary<string, (float Factor, float Until)> buffs)
    {
        var product = 1f;
        foreach (var (factor, until) in buffs.Values) if (until > buffClock) product *= factor;
        return product;
    }

    // ---- Astrologian's cards: one member's damage, 6% on the kind the card suits and 3% otherwise.
    private readonly System.Collections.Generic.Dictionary<ulong, (float Factor, float Until)> seatBuffs = new();

    // casterIsLocal: this client's own player played it. Elsewhere the host hears of it.
    public void NoteCard(uint actionId, AnoMech.Core.SimObjects.SimCharacter? caster, AnoMech.Core.SimObjects.SimCharacter? target, bool casterIsLocal)
    {
        if (!Armed) return;
        var name = Natives.Data.ActionName(actionId);
        var balance = name.Equals("the Balance", StringComparison.OrdinalIgnoreCase);
        if (!balance && !name.Equals("the Spear", StringComparison.OrdinalIgnoreCase)) return;
        var on = target ?? caster;
        if (on == null) return;
        var job = on is AnoMech.Core.SimObjects.ISimPartyMember seated ? seated.ClassJob : (byte)0;
        var close = job is 19 or 21 or 32 or 37 or 20 or 22 or 30 or 34 or 39 or 41;
        var factor = close == balance ? 1.06f : 1.03f;
        var mine = Plugin.Game?.World.Party.Player;
        if (ReferenceEquals(on, mine)) ownBuffs["card"] = (factor, buffClock + 15f);
        // Another player's seat: the host applies it to the damage they report. Their own card on
        // themselves they have already counted on their own client.
        else if (host && !(!casterIsLocal && ReferenceEquals(on, caster))) seatBuffs[(ulong)on.GameObjectId] = (factor, buffClock + 15f);
    }

    public float SeatFactor(AnoMech.Core.SimObjects.SimCharacter member)
        => seatBuffs.TryGetValue((ulong)member.GameObjectId, out var b) && b.Until > buffClock ? b.Factor : 1f;

    public float PartyDamageFactor => host ? Product(partyBuffs) : hostPartyFactor;
    public float DamageFactor => Product(ownBuffs) * PartyDamageFactor;

    // ---- The player's statuses and gauges as they stood a frame ago: an action's own
    // bookkeeping (spending the stack, emptying the gauge) runs before its damage is rolled.
    private readonly System.Collections.Generic.Dictionary<string, int> heldBefore = new(StringComparer.OrdinalIgnoreCase);
    private (int Chakra, int SoulVoice, int Battery, int Element, int White, int Black, int Kazematoi) before;
    private float espritIn;
    private float brotherhoodIn;

    private int Held(string status) => heldBefore.TryGetValue(status, out var stacks) ? stacks : 0;

    private void Snapshot(float deltaSeconds)
    {
        heldBefore.Clear();
        if (Plugin.Game?.World.Party.Player is { } me)
            foreach (var s in me.ActiveStatuses)
            {
                var name = Natives.Data.StatusName(s.StatusId);
                if (name.Length > 0) heldBefore[name] = Math.Max(1, s.Stacks);
            }
        // No player in the party (the headless harness: all eight are bots) means no gauge of theirs to read.
        if (Plugin.Game?.World.Party.Player is null) return;
        var gauges = FFXIVClientStructs.FFXIV.Client.Game.JobGaugeManager.Instance();
        if (gauges == null) return;
        var job = Plugin.ObjectTable.LocalPlayer?.ClassJob.RowId ?? 0;
        before = (job == 20 ? gauges->Monk.Chakra : 0, job == 23 ? gauges->Bard.SoulVoice : 0, job == 31 ? gauges->Machinist.Battery : 0,
            job == 25 ? gauges->BlackMage.ElementStance : 0, job == 35 ? gauges->RedMage.WhiteMana : 0, job == 35 ? gauges->RedMage.BlackMana : 0, job == 30 ? gauges->Ninja.Kazematoi : 0);
        // Dancer: a dance partner's weaponskills and spells feed Esprit (20%, 10 each), and everyone's do under Technical Finish.
        if (job == 38 && (JobTest.Active || Held("Closed Position") > 0) && (espritIn -= deltaSeconds) <= 0f)
        {
            espritIn = 2.5f;
            var feeding = Held("Technical Finish") > 0 ? 7 : 1;
            for (var i = 0; i < feeding; i++)
                if (rolls.NextDouble() < 0.2) gauges->Dancer.Esprit = (byte)Math.Min(100, gauges->Dancer.Esprit + 10);
        }
        // Brotherhood: the same 20% for every weaponskill or spell the rest of the party lands,
        // which is each of the other seven about once a global cooldown.
        if (job == 20 && Held("Meditative Brotherhood") > 0)
        {
            if ((brotherhoodIn -= deltaSeconds) > 0f) return;
            brotherhoodIn = 2.5f;
            var others = 0;
            if (Plugin.Game?.World.Party is { } party)
                for (var i = 0; i < 8; i++)
                    if (party.Get(i) is { } member && member != party.Player && !member.Dead) others++;
            // The job test counts the full party its bots' rotations were played in.
            if (JobTest.Active) others = 7;
            for (var i = 0; i < others; i++)
                if (rolls.NextDouble() < 0.2) OpenChakra();
        }
        else brotherhoodIn = 2.5f;
    }

    private void OpenChakra()
    {
        var gauges = FFXIVClientStructs.FFXIV.Client.Game.JobGaugeManager.Instance();
        if (gauges == null) return;
        var most = Held("Meditative Brotherhood") > 0 ? 10 : 5;
        if (gauges->Monk.Chakra < most) gauges->Monk.Chakra++;
    }

    private static readonly Regex ConditionText = new(@"(?:^|[\r\n]|\.\s)\s*([A-Z][A-Za-z' -]{2,40}?) Potency:\s*([\d,]+)", RegexOptions.Compiled);
    private static readonly Regex BonusText = new(@"([A-Z][A-Za-z' -]{2,40}?) Bonus:\s*Potency is increased to ([\d,]+)", RegexOptions.Compiled);
    private static readonly System.Collections.Generic.Dictionary<uint, System.Collections.Generic.List<(string Status, int Potency, bool Sided)>> conditions = new();

    private static System.Collections.Generic.List<(string Status, int Potency, bool Sided)> ConditionsOf(uint actionId)
    {
        if (conditions.TryGetValue(actionId, out var known)) return known;
        var found = new System.Collections.Generic.List<(string, int, bool)>();
        var name = Natives.Data.ActionName(actionId);
        foreach (Match m in ConditionText.Matches(Tooltip(actionId)))
        {
            var label = m.Groups[1].Value.Trim();
            if (!int.TryParse(m.Groups[2].Value.Replace(",", ""), out var worth) || label.EndsWith("Cure", StringComparison.Ordinal)
                || label is "Combo" or "Rear Positional" or "Flank Positional" or "Rear Combo" or "Flank Combo") continue;
            var sided = false;
            foreach (var side in new[] { "Flank ", "Rear " })
                if (label.StartsWith(side, StringComparison.Ordinal)) { sided = true; label = label[side.Length..]; }
            if (label == "Enhanced") label = found.Find(f => f.Item1.StartsWith("Enhanced ", StringComparison.Ordinal)).Item1 ?? "Enhanced " + name;
            found.Add((label, worth, sided));
        }
        // "Meisui Bonus: Potency is increased to 850".
        foreach (Match m in BonusText.Matches(Tooltip(actionId)))
            if (int.TryParse(m.Groups[2].Value.Replace(",", ""), out var worth)) found.Add((m.Groups[1].Value.Trim(), worth, false));
        return conditions[actionId] = found;
    }

    // The host's number in someone else's run, so everyone's damage is on one scale.
    private float hostPerPotency;
    private float PerPotency => (!host && hostPerPotency > 0f ? hostPerPotency : GauntletCore.Store.DamagePerPotency)
        * JobFactor((byte)(Plugin.ObjectTable.LocalPlayer?.ClassJob.RowId ?? 0));

    // What a point of potency is worth by job, against a melee damage dealer's: the damage traits
    // tooltips leave out (casters and healers 30%, physical ranged 20%) and each role's own stats.
    // Measured in one top Lindwurm II kill: Dragoon and Reaper 81.5 a potency, Dark Knight 72.4,
    // Bard 98.6, Pictomancer 117, Astrologian 109, Scholar 111.
    public static float JobFactor(byte job) => job switch
    {
        19 or 21 or 32 or 37 => 0.89f,
        24 or 28 or 33 or 40 => 1.35f,
        23 or 31 or 38 => 1.21f,
        25 or 27 or 35 or 36 or 42 => 1.43f,
        _ => 1f,
    };

    // A stat tincture pressed in the simulation: the Medicated status for 30 seconds and what it is
    // worth to the player's own damage (about 7% in best-in-slot gear). Nothing reaches the server,
    // so no real one is used up.
    private float potionAt = -10f;
    public bool NotePotion(uint itemId)
    {
        var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Item>();
        if (!sheet.TryGetRow(itemId % 1_000_000 % 500_000, out var item)) return false;
        // Medicine that raises a stat: a tincture by name, or anything on their long timer that is
        // not an elixir or ether. Healing potions sit on a short one.
        var named = item.Name.ExtractText();
        bool Has(string word) => named.Contains(word, StringComparison.OrdinalIgnoreCase);
        var stat = Has("Tincture") || Has("draught") || Has("Infusion") || item.Cooldowns >= 240 && !Has("Elixir") && !Has("Ether");
        if (item.ItemUICategory.RowId != 44 || !stat) return false;
        if (buffClock - potionAt < 1f) return true;
        potionAt = buffClock;
        Plugin.Game?.Player?.AddStatus(49, 30f);
        ownBuffs["Medicated"] = (1.07f, buffClock + 30f);
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] potion {item.Name.ExtractText()} ({itemId}): Medicated for 30s, damage x1.07");
        return true;
    }

    // A tick on the boss credited to whoever dealt it: the number shows and a meter counts it.
    public void ShowTick(uint amount, uint sourceEntityId)
    {
        if (amount != 0 && sourceEntityId != 0) SendTick(0, amount, sourceEntityId);
    }

    // The host's goes through the boss's own actor, which is what carries it to everyone else in the
    // session; written straight to the character it shows on this client alone.
    private void SendTick(uint statusId, uint amount, uint sourceEntityId)
    {
        if (host && Plugin.Game is { } game && GauntletCore.TrainingBossEnemy(game.World)?.Proxy is { Exists: true } shared)
        {
            shared.ActorControl(23, statusId, 3, amount, sourceEntityId);
            return;
        }
        if (Boss() is { } ticked && SlotOf(ticked.Address) is >= 0 and var slot)
            BattleCharaProxy.ForSlot(slot).ActorControl(23, statusId, 3, amount, sourceEntityId);
    }

    // What a pet does after its summoner's button, which the button's own tooltip leaves out:
    // seconds after the press, and the potency of each hit. APPROXIMATE (level 100 values).
    private static readonly System.Collections.Generic.Dictionary<string, (float At, int Potency)[]> PetHits = new(StringComparer.OrdinalIgnoreCase)
    {
        ["Summon Bahamut"] = [(2.5f, 150), (5.5f, 150), (8.5f, 150), (11.5f, 150)],
        ["Summon Phoenix"] = [(2.5f, 150), (5.5f, 150), (8.5f, 150), (11.5f, 150)],
        ["Summon Solar Bahamut"] = [(2.5f, 160), (5.5f, 160), (8.5f, 160), (11.5f, 160)],
        ["Earthly Star"] = [(20f, 310)],
        ["Living Shadow"] = [(6.8f, 340), (9f, 340), (11.2f, 340), (13.4f, 340), (15.6f, 570)],
        ["Automaton Queen"] = [(5f, 180), (6.5f, 180), (8f, 180), (9.5f, 180), (11f, 180), (13f, 510), (15f, 585)],
    };
    private readonly System.Collections.Generic.List<(float At, int Potency, string Name)> petQueue = new();

    private void TickPets()
    {
        if (wildfire.Until > 0f && wildfire.Until <= buffClock)
        {
            if (wildfire.Count > 0) petQueue.Add((Elapsed, 240 * wildfire.Count, "Wildfire"));
            wildfire = default;
        }
        if (petQueue.Count == 0 || Hp == 0) return;
        for (var i = petQueue.Count - 1; i >= 0; i--)
        {
            if (petQueue[i].At > Elapsed) continue;
            var hit = RollPotency(petQueue[i].Potency);
            var petName = petQueue[i].Name;
            petQueue.RemoveAt(i);
            if (hit.Amount == 0) continue;
            JobTest.MyHit(petName, hit.Amount, lastExpected);
            if (Plugin.ObjectTable.LocalPlayer is { } me) ShowTick(hit.Amount, me.EntityId);
            MyDamage += hit.Amount;
            started = true;
            if (host) Take(hit.Amount);
            else
            {
                Hp = Hp > hit.Amount ? Hp - hit.Amount : 0;
                Plugin.Multiplayer?.GauntletReport(hit.Amount, true);
            }
        }
    }

    private static readonly System.Collections.Generic.Dictionary<string, (int Stacks, float Seconds, bool Direct)> Guarantees = new(StringComparer.OrdinalIgnoreCase)
    {
        ["Inner Release"] = (3, 15f, true), ["Berserk"] = (3, 15f, true), ["Reassemble"] = (1, 5f, true), ["Life Surge"] = (1, 5f, false),
    };
    private (int Stacks, float Until, bool Direct, string By) guaranteed;
    private float star = -1f;

    // Inner Release's are for Fell Cleave and Decimate only; the others go to whatever weaponskill is next.
    internal static bool Guaranteed(string by, string weaponskill)
        => !by.Equals("Inner Release", StringComparison.OrdinalIgnoreCase) || weaponskill is "Fell Cleave" or "Decimate";

    internal static bool Grants(string action, out (int Stacks, float Seconds, bool Direct) grant) => Guarantees.TryGetValue(action, out grant);

    internal static readonly System.Collections.Generic.HashSet<string> Ninjutsu = new(StringComparer.OrdinalIgnoreCase)
        { "Fuma Shuriken", "Katon", "Raiton", "Hyoton", "Huton", "Doton", "Suiton", "Goka Mekkyaku", "Hyosho Ranryu" };

    // "Potency increases up to 700": the number a full gauge gives.
    private static readonly Regex MostText = new(@"increases up to ([\d,]+)", RegexOptions.Compiled | RegexOptions.IgnoreCase);
    internal static int Most(uint actionId, int otherwise)
        => MostText.Match(Tooltip(actionId)) is { Success: true } m && int.TryParse(m.Groups[1].Value.Replace(",", ""), out var most) ? most : otherwise;

    // Enochian: 27% more from everything a black mage casts under Astral Fire or Umbral Ice (a trait, so no
    // tooltip carries it; the official job guide's number at level 100).
    internal const float Enochian = 1.27f;
    private float EnochianFactor => before.Element != 0 && Plugin.ObjectTable.LocalPlayer?.ClassJob.RowId == 25 ? Enochian : 1f;

    // What luck is worth on average: a critical hit 58% more, a direct hit 25% more.
    internal static double AverageLuck(bool crit, bool direct) => (crit ? 1.58 : 1 + 0.22 * 0.58) * (direct ? 1.25 : 1 + 0.25 * 0.25);
    private double lastExpected;

    // Seconds between auto-attacks, as the job's weapon and its haste have it. Haste brings swings sooner
    // without weakening them.
    internal static float WeaponDelay(byte job) => job switch
    {
        19 => 2.24f, 21 => 3.36f, 32 => 2.96f, 37 => 2.80f, 20 => 2.56f, 22 => 2.80f, 30 => 2.56f, 34 => 2.64f, 39 => 3.20f, 41 => 2.64f, 23 => 3.04f, 31 => 2.64f, 38 => 3.12f, _ => 3.12f,
    };
    internal static float SwingHaste(byte job) => job switch { 20 => 0.80f, 30 => 0.85f, 34 => 0.87f, 41 => 0.85f, _ => 1f };
    private string lastAction = "";
    private (float Until, int Count) wildfire;
    private static readonly Regex AfterText = new(@"Potency is increased to ([\d,]+) when executed after ([A-Z][A-Za-z' ]+?)\.", RegexOptions.Compiled);

    private (uint Amount, bool Crit, bool Direct) RollPotency(int potency, bool forcedCrit = false, bool forcedDirect = false)
    {
        if (potency <= 0) return default;
        // Damage Down on the player (a failed mechanic's mark) halves what they deal.
        var weakened = Plugin.Game?.World.Party.Player is { } me && me.ActiveStatuses.Any(s => Natives.Data.StatusName(s.StatusId) == "Damage Down");
        var crit = forcedCrit || rolls.NextDouble() < 0.22;
        var direct = forcedDirect || rolls.NextDouble() < 0.25;
        var amount = potency * PerPotency * (0.95 + rolls.NextDouble() * 0.10) * DamageFactor;
        if (weakened) amount *= 0.5;
        if (Plugin.Game?.World.Party.Player is { } self) amount *= PartyHealth.WeaknessFactor(self);
        lastExpected = potency * PerPotency * DamageFactor * AverageLuck(forcedCrit, forcedDirect);
        if (crit) amount *= 1.58;
        if (direct) amount *= 1.25;
        lastRoll = (crit, direct);
        return ((uint)Math.Clamp(amount, 1, 9_999_999), crit, direct);
    }

    // The hit just went out in the player's own ActionEffect: confirm it on the boss, as the
    // server's EffectResult would, which is what makes the number pop and the bar move.
    public void Landed(uint globalSequence, uint amount, uint actionId = 0)
    {
        if (!Armed || Boss() is not { } boss) return;
        if (actionId != 0)
        {
            if (landed.Count > 8) landed.RemoveAt(0);
            landed.Add((actionId, amount, (byte)((lastRoll.Crit ? 0x20 : 0) | (lastRoll.Direct ? 0x40 : 0))));
        }
        started = true;
        JobTest.MyHit(actionId is 0 or 7 or 8 ? "Auto-attack" : Natives.Data.ActionName(actionId), amount, lastExpected);
        MyDamage += amount;
        var after = Hp > amount ? Hp - amount : 0;
        // The boss's place in the character manager's own list, which is not its object-table index.
        // Confirmed a beat later, as the server's result arrives after the action and not with
        // it: confirming in the same frame made the boss react to every hit twice over.
        confirmations.Enqueue((Elapsed + ConfirmDelay, globalSequence, after, 0));
        if (host) Take(amount);
        else
        {
            Hp = after;
            Plugin.Multiplayer?.GauntletReport(amount);
        }
    }

    // Ticks have no flytext of their own here; they come off the bar and count toward the totals.
    private void TickDots(float deltaSeconds)
    {
        if (dots.Count == 0 || Hp == 0) return;
        sinceDotTick += deltaSeconds;
        foreach (var id in dots.Keys.ToList())
        {
            var dot = dots[id];
            dot.Remaining -= deltaSeconds;
            if (dot.Remaining <= 0f) dots.Remove(id); else dots[id] = dot;
        }
        if (sinceDotTick < 3f) return;
        sinceDotTick = 0f;
        var total = (uint)dots.Values.Sum(d => d.PerTick);
        if (total == 0) return;
        foreach (var (id, dot) in dots) JobTest.MyHit(Natives.Data.ActionName(id), dot.PerTick, dot.PerTick);
        // Each one as the game's own damage-over-time tick on the boss, credited to the player:
        // the number shows, and a meter reading ticks counts it.
        if (Plugin.ObjectTable.LocalPlayer is { } me)
            foreach (var dot in dots.Values)
                if ((uint)dot.PerTick > 0) ShowTick((uint)dot.PerTick, me.EntityId);
        MyDamage += total;
        started = true;
        if (host) Take(total);
        else
        {
            Hp = Hp > total ? Hp - total : 0;
            Plugin.Multiplayer?.GauntletReport(total, true);
        }
    }

    // A bot's hit went out in its own ActionEffect: confirm it on the boss and take it off.
    // What a bot's use of this action is worth: the tooltip's best case (in its combo, from the
    // right side, with the status that strengthens it), since a bot plays its rotation cleanly.
    public int BotPotency(uint actionId, byte job)
    {
        var (basePotency, comboPotency, _, _) = PotencyOf(actionId);
        var best = Math.Max(basePotency, comboPotency);
        if (best <= 0) return 0;
        if (positionals.TryGetValue(actionId, out var positional)) best = Math.Max(best, Math.Max(positional.Base, positional.Combo));
        foreach (var (_, worth, _) in ConditionsOf(actionId)) best = Math.Max(best, worth);
        var tip = Tooltip(actionId);
        if (job == 25 && tip.Contains("Deals fire damage", StringComparison.OrdinalIgnoreCase)) best = (int)(best * 1.8f);
        var steps = AfterText.Match(tip);
        if (steps.Success && int.TryParse(steps.Groups[1].Value.Replace(",", ""), out var inOrder)) best = Math.Max(best, inOrder);
        return best;
    }

    public (int Potency, int Seconds) DotOf(uint actionId)
    {
        var (_, _, dot, seconds) = PotencyOf(actionId);
        return (dot, seconds);
    }

    public void BotLanded(uint globalSequence, uint amount)
    {
        if (!Armed || !host || Hp == 0) return;
        started = true;
        // No confirmation for a bot's hit: the client resolves it on its own, and each one sent
        // made the boss flinch.
        Take(amount);
    }

    // What the bots in the party dealt this frame, host only.
    // A bot's damage-over-time tick, shown on the boss as the game shows one (a meter reads who it came from).
    public void ShowBotTick(uint amount, uint sourceEntityId, uint statusId)
    {
        if (!Armed || amount == 0 || Hp == 0) return;
        SendTick(statusId, amount, sourceEntityId);
    }

    public void BotDamage(double amount)
    {
        if (!Armed || !host || Hp == 0) return;
        started = true;
        botCarry += amount;
        if (botCarry < 1) return;
        var whole = (uint)botCarry;
        botCarry -= whole;
        Take(whole);
    }

    private static int SlotOf(nint address)
    {
        var manager = FFXIVClientStructs.FFXIV.Client.Game.Character.CharacterManager.Instance();
        if (manager == null) return -1;
        var list = manager->BattleCharas;
        for (var i = 0; i < list.Length; i++)
            if ((nint)(FFXIVClientStructs.FFXIV.Client.Game.Character.BattleChara*)list[i] == address) return i;
        return -1;
    }

    internal void OnPeerDamage(uint amount)
    {
        if (!Armed || !host) return;
        started = true;
        Take(Math.Min(amount, 2_000_000));
    }

    internal void OnHostHp(uint hp, uint maxHp, float elapsed, uint bossBaseId, float perPotency = 0f, float partyDamage = 1f)
    {
        if (host && Armed) return;
        hostPartyFactor = Math.Clamp(partyDamage <= 0f ? 1f : partyDamage, 0.1f, 5f);
        hostPerPotency = Math.Clamp(perPotency, 0f, 500f);
        if (!Armed || BossBaseId != bossBaseId) Arm(maxHp, asHost: false, bossBaseId);
        MaxHp = Math.Clamp(maxHp, 1u, 4_000_000_000u);
        Hp = Math.Min(hp, MaxHp);
        Elapsed = Math.Clamp(elapsed, 0f, 36000f);
        started = Hp < MaxHp;
    }

    private void Take(uint amount)
    {
        if (Hp == 0) return;
        Hp = Hp > amount ? Hp - amount : 0;
        if (Hp == 0) Killed?.Invoke();
    }

    public string Describe(uint actionId)
    {
        var (b, c, d, s) = PotencyOf(actionId);
        var buffs = string.Join(" ", BuffsOf(actionId).ConvertAll(x => $"{x.Key} x{x.Factor:0.###} {x.Seconds}s {(x.Party ? "party" : "self")}"));
        return $"potency {b} combo {c} dot {d}x{s}s{(PetHits.ContainsKey(Natives.Data.ActionName(actionId)) ? " +pet" : "")}{(buffs.Length > 0 ? " buffs[" + buffs + "]" : "")}";
    }

    private (int Base, int Combo, int Dot, int DotSeconds) PotencyOf(uint actionId)
    {
        if (potencies.TryGetValue(actionId, out var known)) return known;
        var text = Tooltip(actionId);
        // A second row of the same action with no tooltip of its own (a log can name either): the
        // tooltip of the one that has it.
        if (string.IsNullOrWhiteSpace(text) && Natives.Data.Action(actionId) is { IsPlayerAction: true } bare)
            foreach (var twin in Natives.Data.Actions())
                if (twin.Id != actionId && twin.IsPlayerAction && !twin.IsPvP && twin.Name == bare.Name && Tooltip(twin.Id) is { Length: > 0 } said) { text = said; break; }
        var dot = DotText.Match(text);
        var result = (Parse(PotencyText.Match(text)), Parse(ComboText.Match(text)), Parse(dot),
            dot.Success && int.TryParse(dot.Groups[2].Value, out var seconds) ? seconds : 0);
        // Heals and shields also say "potency of": only actions that can hit an enemy count.
        var action = Natives.Data.Action(actionId);
        if (action is null || text.Contains("Restores", StringComparison.OrdinalIgnoreCase) && !text.Contains("Delivers", StringComparison.OrdinalIgnoreCase)
            && !text.Contains("Deals", StringComparison.OrdinalIgnoreCase))
            result = (0, 0, 0, 0);
        // A patch on the ground that hurts whatever stands in it (Doton, Salted Earth, Slipstream's
        // windstorm) ticks for as long as it lasts; it is not one hit.
        var ground = GroundText.Match(text);
        if (ground.Success && action is not null)
        {
            var each = int.TryParse((ground.Groups[1].Success ? ground.Groups[1].Value : ground.Groups[2].Value).Replace(",", ""), out var g) ? g : 0;
            if (each > 0 && int.TryParse(ground.Groups[3].Value, out var lasts))
                result = (ground.Groups[1].Success && result.Item1 == each ? 0 : result.Item1, result.Item2, each, lasts);
        }
        // A dance's finish gives its potency as a table by steps: the row its name says ("Double",
        // "Quadruple"), or the last row for the plain name.
        if (result.Item1 == 0 && action is not null && StepText.Matches(text) is { Count: > 0 } rows)
        {
            var name = action.Name;
            var steps = name.StartsWith("Single", StringComparison.OrdinalIgnoreCase) ? 1 : name.StartsWith("Double", StringComparison.OrdinalIgnoreCase) ? 2
                : name.StartsWith("Triple", StringComparison.OrdinalIgnoreCase) ? 3 : name.StartsWith("Quadruple", StringComparison.OrdinalIgnoreCase) ? 4 : -1;
            foreach (Match row in rows)
                if ((steps < 0 || row.Groups[1].Value == steps.ToString()) && int.TryParse(row.Groups[2].Value.Replace(",", ""), out var worth))
                    result = (steps < 0 ? Math.Max(result.Item1, worth) : worth, result.Item2, result.Item3, result.Item4);
        }
        // A counter that strikes back when its user is hit (Vengeance, Damnation) is not a hit of its own.
        if (text.Contains("every time you suffer", StringComparison.OrdinalIgnoreCase)) result = (0, 0, 0, 0);
        // The star's hit comes when it goes off, not when it is set (PetHits).
        if (action is not null && action.Name.Equals("Earthly Star", StringComparison.OrdinalIgnoreCase)) result = (0, 0, 0, 0);
        potencies[actionId] = result;
        if (result.Item1 > 0)
        {
            var alone = PositionalText.Match(text);
            var labelled = PositionalLabelText.Match(text);
            var combo = PositionalComboText.Match(text);
            var rear = alone.Success ? alone.Groups[2].Value : labelled.Success ? labelled.Groups[1].Value : combo.Success ? combo.Groups[1].Value : null;
            if (rear != null)
                positionals[actionId] = (rear.Equals("rear", StringComparison.OrdinalIgnoreCase),
                    alone.Success ? Parse(alone) : labelled.Success && int.TryParse(labelled.Groups[2].Value.Replace(",", ""), out var l) ? l : 0,
                    combo.Success && int.TryParse(combo.Groups[2].Value.Replace(",", ""), out var c) ? c : 0);
        }
        return result;
    }

    private static int Parse(Match match)
        => match.Success && int.TryParse(match.Groups[1].Value.Replace(",", ""), out var value) ? value : 0;
}
