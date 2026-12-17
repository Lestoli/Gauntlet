using System;
using System.Collections.Generic;
using AnoMech.Core.Game.Party;
using System.Linq;
using AnoMech;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game;

namespace Gauntlet.Sim;

// What a bot is seen doing to the boss. Not a real rotation: each job loops its basic combo (or
// its strongest plain spell), which is enough for the party to look like it is fighting. The
// damage bots deal is the flat per-second figure from the run settings, not these animations.
public static class BotRotation
{
    private static readonly Dictionary<byte, uint[]> loops = new();
    private static readonly float[] next = new float[8];
    private static readonly int[] step = new int[8];

    public static void Reset()
    {
        for (var i = 0; i < 8; i++) { next[i] = 2f + i * 0.31f; step[i] = 0; }
        sponge = null;
    }

    public static void Tick(SimWorld world, SimEnemy boss, float phaseSeconds)
    {
        for (var seat = 0; seat < 8; seat++)
        {
            if (phaseSeconds < next[seat] || !boss.Targetable || world.Party.Get(seat) is not SimPartyNpc bot || !bot.IsAlive()) continue;
            next[seat] = phaseSeconds + 2.5f;
            // One global cooldown's worth of the bot's damage per press, so the party's numbers are
            // real hits on the boss: they show as flytext and a damage meter counts them per bot.
            var role = (AnoMech.Core.Game.Party.PartyRole)seat;
            var perSecond = GauntletCore.Store.BotDps * (role.IsTank() ? 0.65 : role.IsDps() ? 1.0 : 0.5) * PartyHealth.WeaknessFactor(bot);
            var crit = rolls.NextDouble() < 0.22;
            var direct = rolls.NextDouble() < 0.25;
            var amount = (uint)Math.Clamp(perSecond * 2.5 * (0.9 + rolls.NextDouble() * 0.2) * (crit ? 1.45 : 1.0) * (direct ? 1.2 : 1.0) / 1.14, 1, 9_999_999);
            PartyHealth.Acted(bot);
            var loop = LoopFor(bot.ClassJob);
            if (loop.Length == 0 || GauntletCore.Training.Hp == 0) { GauntletCore.Training.BotDamage(amount); continue; }
            if (!GauntletCore.Store.BotHitsAreReal)
            {
                // Animation only, the damage taken off quietly.
                bot.Face(boss.Position);
                var shown = loop[step[seat]++ % loop.Length];
                bot.Casting.NativeActionEffect(shown, 0.6f, (ushort)shown, 0, ActionType.Action, 0,
                    animationTargetId: boss.GameObjectId, targets: [new ActionEffectTarget(boss.GameObjectId)]);
                GauntletCore.Training.BotDamage(amount);
                continue;
            }
            var action = loop[step[seat]++ % loop.Length];
            bot.Face(boss.Position);
            var magic = bot.ClassJob is 6 or 7 or 24 or 25 or 26 or 27 or 28 or 33 or 35 or 36 or 40 or 42;
            var entry = ActionEffectEntry.Damage(amount, (byte)(magic ? 5 : 1), 7) with { Param0 = (byte)((crit ? 0x20 : 0) | (direct ? 0x40 : 0)) };
            // The swing is at the boss; the damage is carried by an unseen stand-in on the same
            // spot. Seven bots' worth of real hits on the boss's own model made it twitch.
            var standIn = Sponge(world, boss);
            var sequence = bot.Casting.NativeActionEffect(action, 0.6f, (ushort)action, 0, ActionType.Action, 0,
                animationTargetId: boss.GameObjectId,
                targets: standIn == null ? [new ActionEffectTarget(boss.GameObjectId, [entry])]
                    : [new ActionEffectTarget(boss.GameObjectId), new ActionEffectTarget(standIn.GameObjectId, [entry])]);
            GauntletCore.Training.BotLanded(sequence, amount);
        }
    }

    private static readonly Random rolls = new();
    private static SimEnemy? sponge;

    private static SimEnemy? Sponge(SimWorld world, SimEnemy boss)
    {
        if (sponge is not { IsActive: true })
            sponge = world.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: CustomZone.Instance.DutyInitData.HelperPool.BNpcBaseId, Level: 1,
                EnemyList: EnemyListMode.Never, Visibility: SpawnVisibility.InvisibleHelper));
        if (sponge != null && System.Numerics.Vector3.DistanceSquared(sponge.Position, boss.Position) > 0.25f)
            sponge.SetPosition(new AnoMech.Core.Game.Placement(boss.Position, 0f));
        return sponge;
    }

    private static uint[] LoopFor(byte job)
    {
        if (loops.TryGetValue(job, out var known)) return known;
        var sheet = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>();
        var mine = sheet == null ? [] : sheet.Where(a => a.IsPlayerAction && !a.IsPvP && a.ClassJobLevel is > 0 and <= 100
            && a.CanTargetHostile && a.ActionCategory.RowId is 2 or 3
            && Natives.Data.ClassJobCategoryIncludes(a.ClassJobCategory.RowId, job)).ToList();
        // The basic combo: the lowest-level weaponskill that starts one, and whatever chains off it.
        var chain = new List<uint>();
        var opener = mine.Where(a => a.ActionCategory.RowId == 3 && a.ActionCombo.RowId == 0 && mine.Any(b => b.ActionCombo.RowId == a.RowId))
            .OrderBy(a => a.ClassJobLevel).FirstOrDefault();
        if (opener.RowId != 0)
        {
            chain.Add(opener.RowId);
            while (chain.Count < 4 && mine.Where(a => a.ActionCombo.RowId == chain[^1]).OrderByDescending(a => a.ClassJobLevel).FirstOrDefault() is { RowId: not 0 } follow)
                chain.Add(follow.RowId);
        }
        else if (mine.Where(a => a.ActionCategory.RowId == 2 && a.Cast100ms is > 0 and <= 30).OrderByDescending(a => a.ClassJobLevel).FirstOrDefault() is { RowId: not 0 } spell)
            chain.Add(spell.RowId);
        else if (mine.OrderBy(a => a.ClassJobLevel).FirstOrDefault() is { RowId: not 0 } any)
            chain.Add(any.RowId);
        return loops[job] = chain.ToArray();
    }
}
