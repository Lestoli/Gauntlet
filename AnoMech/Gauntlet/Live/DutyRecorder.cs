using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Numerics;
using AnoMech;
using Dalamud.Game.ClientState.Conditions;
using Dalamud.Game.ClientState.Objects.Enums;
using Dalamud.Game.ClientState.Objects.Types;
using Dalamud.Game.Text;
using Dalamud.Game.Text.SeStringHandling;
using Dalamud.Hooking;
using FFXIVClientStructs.FFXIV.Client.Game.Character;
using GameObjectId = FFXIVClientStructs.FFXIV.Client.Game.Object.GameObjectId;

namespace Gauntlet.Live;

// Writes down what a real duty does, so a fight can be rebuilt from the game itself rather than
// from guides: every enemy cast and hit (who, where, how much, of what kind), every status a
// player or enemy gains (and for how long), every tick of a damage-over-time, every head marker
// and tether, every map effect, and everything that appears, moves or changes state.
// Read-only: it only watches what the client is told. One file per duty entered, next to the
// plugin's other logs. Off inside the inn simulator.
public sealed unsafe class DutyRecorder : IDisposable
{
    private delegate void ActorControlDelegate(uint entityId, uint category, uint p1, uint p2, uint p3, uint p4, uint p5, uint p6, uint p7, uint p8, ulong targetId, byte replaying);

    private readonly Hook<ActionEffectHandler.Delegates.Receive>? effectHook;
    private readonly Hook<ActorControlDelegate>? controlHook;
    private StreamWriter? writer;
    private uint territory;
    private DateTime combatStart;
    private bool inCombat;

    public static DutyRecorder? Instance { get; private set; }
    public string? CurrentFile { get; private set; }

    public DutyRecorder()
    {
        Instance = this;
        try
        {
            effectHook = Plugin.GameInterop.HookFromAddress<ActionEffectHandler.Delegates.Receive>(ActionEffectHandler.Addresses.Receive.Value, OnEffect);
            effectHook.Enable();
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] recorder: no action effect hook: {e.Message}"); }
        try
        {
            controlHook = Plugin.GameInterop.HookFromSignature<ActorControlDelegate>("E8 ?? ?? ?? ?? 0F B7 0B 83 E9 64", OnControl);
            controlHook.Enable();
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] recorder: no actor control hook: {e.Message}"); }
        Plugin.ChatGui.ChatMessage += OnChat;
    }

    public void Dispose()
    {
        Plugin.ChatGui.ChatMessage -= OnChat;
        effectHook?.Dispose();
        controlHook?.Dispose();
        Close();
        if (Instance == this) Instance = null;
    }

    private bool Active => writer != null;

    // A duty being played back from the game's own duty recorder is written down like a live one.
    private static bool Playback => Plugin.Condition[ConditionFlag.DutyRecorderPlayback];
    private static bool InRealDuty => !GauntletCore.InSim && (Plugin.Condition[ConditionFlag.BoundByDuty] || Plugin.Condition[ConditionFlag.BoundByDuty56] || Playback);

    // UNVERIFIED: whether the client raises its own in-combat condition during playback. If it does
    // not, any player shown as in combat counts.
    private static bool Fighting()
    {
        if (Plugin.Condition[ConditionFlag.InCombat]) return true;
        if (!Playback) return false;
        foreach (var o in Plugin.ObjectTable)
            if (o is IBattleChara { ObjectKind: ObjectKind.Pc } c && (c.StatusFlags & StatusFlags.InCombat) != 0) return true;
        return false;
    }

    private readonly Dictionary<ulong, Vector3> stood = new();

    // What an enemy says: the battle-talk box and the lines that go to chat. The row it comes from is
    // looked up by its words, so a replayed fight can have the game say the real line, voice and all.
    private void OnChat(Dalamud.Game.Chat.IHandleableChatMessage chat)
    {
        try
        {
            if (!Active || chat.LogKind is not (XivChatType.NPCDialogue or XivChatType.NPCDialogueAnnouncements)) return;
            var words = chat.Message.TextValue;
            var name = chat.Sender.TextValue;
            var speaker = Plugin.ObjectTable.FirstOrDefault(o => o is IBattleNpc && o.Name.TextValue == name);
            var (sheet, row) = TextRow(words);
            var text = words.Replace("\r", " ").Replace("\n", " ").Replace("\"", "'");
            Line($"say {(speaker != null ? Who(speaker) : $"\"{name}\"/0")} {sheet} {row} \"{text}\"");
        }
        catch (Exception) { }
    }

    private static readonly Dictionary<string, (string, uint)> textRows = new();
    private static (string Sheet, uint Row) TextRow(string text)
    {
        if (textRows.TryGetValue(text, out var known)) return known;
        (string, uint) found = ("none", 0);
        try
        {
            var talk = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.InstanceContentTextData>().FirstOrDefault(r => r.Text.ExtractText() == text);
            if (talk.RowId != 0) found = ("InstanceContentTextData", talk.RowId);
            else
            {
                var yell = Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.NpcYell>().FirstOrDefault(r => r.Text.ExtractText() == text);
                if (yell.RowId != 0) found = ("NpcYell", yell.RowId);
            }
        }
        catch (Exception) { }
        return textRows[text] = found;
    }

    private void Close()
    {
        writer?.Dispose();
        writer = null;
        seen.Clear();
        statuses.Clear();
        casting.Clear();
    }

    private void Open()
    {
        try
        {
            var folder = Path.Combine(Plugin.PluginInterface.ConfigDirectory.FullName, "gauntlet-logs");
            Directory.CreateDirectory(folder);
            CurrentFile = Path.Combine(folder, $"record-{Plugin.ClientState.TerritoryType}-{DateTime.Now:yyyyMMdd-HHmmss}.log");
            writer = new StreamWriter(CurrentFile, false, System.Text.Encoding.UTF8) { AutoFlush = true };
            territory = Plugin.ClientState.TerritoryType;
            inCombat = false;
            writer.WriteLine($"# Gauntlet duty record, territory {territory}, {DateTime.Now:O}");
            writer.WriteLine("# t = seconds since combat began (negative before). Positions are x,z; rotation in degrees, 0 = north, clockwise.");
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] recorder could not open its file: {e.Message}"); }
    }

    private void Line(string text)
    {
        if (writer == null) return;
        var t = inCombat ? (DateTime.Now - combatStart).TotalSeconds : -1;
        writer.WriteLine(string.Create(CultureInfo.InvariantCulture, $"{t,8:0.00} {text}"));
    }

    private static string P(Vector3 p) => string.Create(CultureInfo.InvariantCulture, $"{p.X:0.00},{p.Z:0.00}");
    // The game's radians (0 = south, counter-clockwise) as a compass bearing.
    private static string Deg(float rotation) => string.Create(CultureInfo.InvariantCulture, $"{((180f - rotation * 180f / MathF.PI) % 360f + 360f) % 360f:0}");
    private static string F(float value) => value.ToString("0.00", CultureInfo.InvariantCulture);

    private static string Who(IGameObject? o) => o == null ? "?" : o is IBattleNpc n ? $"\"{o.Name}\"#{n.BaseId:X}/{o.EntityId:X}" : $"\"{o.Name}\"/{o.EntityId:X}";
    private static string Who(uint entityId) => entityId is 0 or 0xE0000000 ? "none" : Who(Plugin.ObjectTable.SearchByEntityId(entityId)) is var w && w != "?" ? w : $"?/{entityId:X}";
    private static string ActionName(uint id) => Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>().GetRowOrDefault(id)?.Name.ExtractText() ?? "";
    private static string StatusName(uint id) => Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Status>().GetRowOrDefault(id)?.Name.ExtractText() ?? "";

    private sealed class Seen
    {
        public Vector3 Position;
        public float Rotation;
        public bool Targetable;
        public byte ModelState, Anim0, Anim1;
        public string Label = "";
    }

    private readonly Dictionary<ulong, Seen> seen = new();
    private readonly Dictionary<(uint Entity, uint Status, uint Source), (float Remaining, DateTime Since, ushort Param)> statuses = new();
    private readonly Dictionary<uint, uint> casting = new();

    public void Tick()
    {
        var real = InRealDuty;
        if (!real || Plugin.ClientState.TerritoryType != territory && Active) Close();
        if (!real) return;
        if (!Active) Open();
        if (!Active) return;

        var fighting = Fighting();
        if (fighting && !inCombat)
        {
            combatStart = DateTime.Now;
            inCombat = true;
            Line("combat begins");
            foreach (var o in Plugin.ObjectTable)
                if (o is IBattleChara c && (o.ObjectKind == ObjectKind.Pc || o is IBattleNpc { IsTargetable: true }))
                    Line($"present {Who(o)} job {c.ClassJob.RowId} lv {c.Level} hp {c.CurrentHp}/{c.MaxHp} at {P(o.Position)}");
        }
        else if (!fighting && inCombat)
        {
            Line("combat ends");
            inCombat = false;
            statuses.Clear();
        }

        var present = new HashSet<ulong>();
        var held = new HashSet<(uint, uint, uint)>();
        foreach (var o in Plugin.ObjectTable)
        {
            if (o.ObjectKind is not (ObjectKind.BattleNpc or ObjectKind.EventObj or ObjectKind.Pc)) continue;
            present.Add(o.GameObjectId);
            var isEnemy = o.ObjectKind != ObjectKind.Pc;
            // Where each player is, whenever they have gone a step from where they were last written.
            if (!isEnemy && inCombat && (!stood.TryGetValue(o.GameObjectId, out var stoodAt) || Vector3.DistanceSquared(stoodAt, o.Position) > 1f))
            {
                stood[o.GameObjectId] = o.Position;
                Line($"stands {Who(o)} at {P(o.Position)}");
            }
            byte model = 0, a0 = 0, a1 = 0;
            if (o is ICharacter && o.Address != IntPtr.Zero)
            {
                var chara = (Character*)o.Address;
                model = chara->Timeline.ModelState;
                a0 = chara->Timeline.AnimationState[0];
                a1 = chara->Timeline.AnimationState[1];
            }
            if (isEnemy)
            {
                if (!seen.TryGetValue(o.GameObjectId, out var was))
                {
                    seen[o.GameObjectId] = was = new Seen { Position = o.Position, Rotation = o.Rotation, Targetable = o.IsTargetable, ModelState = model, Anim0 = a0, Anim1 = a1, Label = Who(o) };
                    if (inCombat)
                        Line($"appears {Who(o)} {o.ObjectKind} at {P(o.Position)} facing {Deg(o.Rotation)} radius {F(o.HitboxRadius)} targetable {o.IsTargetable} model {model} anim {a0}/{a1}");
                }
                else
                {
                    // A named enemy that jumps, turns sharply or changes how it can be seen or hit.
                    var moved = Vector3.Distance(was.Position, o.Position);
                    var turned = MathF.Abs(MathF.IEEERemainder(was.Rotation - o.Rotation, 2f * MathF.PI));
                    if (inCombat && o.Name.TextValue.Length > 0 && (moved > 1.5f || turned > 0.5f && o.IsTargetable))
                        Line($"moves {Who(o)} to {P(o.Position)} facing {Deg(o.Rotation)}");
                    if (moved > 1.5f || turned > 0.5f) { was.Position = o.Position; was.Rotation = o.Rotation; }
                    if (was.Targetable != o.IsTargetable)
                    {
                        Line($"targetable {Who(o)} {o.IsTargetable}");
                        was.Targetable = o.IsTargetable;
                    }
                    if (was.ModelState != model || was.Anim0 != a0 || was.Anim1 != a1)
                    {
                        Line($"state {Who(o)} model {model} anim {a0}/{a1}");
                        (was.ModelState, was.Anim0, was.Anim1) = (model, a0, a1);
                    }
                }
            }
            if (o is not IBattleChara battler) continue;
            if (isEnemy)
            {
                var now = battler.IsCasting ? battler.CastActionId : 0u;
                casting.TryGetValue(o.EntityId, out var before);
                if (now != 0 && now != before)
                    Line($"cast {Who(o)} {now} \"{ActionName(now)}\" {F(battler.TotalCastTime)}s at {P(o.Position)} facing {Deg(o.Rotation)} on {Who((uint)battler.CastTargetObjectId)}");
                casting[o.EntityId] = now;
            }
            if (!inCombat) continue;
            foreach (var status in battler.StatusList)
            {
                if (status.StatusId == 0) continue;
                var key = (o.EntityId, status.StatusId, status.SourceId);
                held.Add(key);
                var fresh = !statuses.TryGetValue(key, out var had);
                // Gained, or put on again (its time jumped back up).
                if (fresh || status.RemainingTime > had.Remaining + 1f)
                    Line($"status+ {Who(o)} {status.StatusId} \"{StatusName(status.StatusId)}\" {F(status.RemainingTime)}s param {status.Param} from {Who(status.SourceId)}");
                statuses[key] = (status.RemainingTime, fresh ? DateTime.Now : had.Since, status.Param);
            }
        }
        foreach (var key in statuses.Keys.Where(k => !held.Contains(k)).ToList())
        {
            var (remaining, since, _) = statuses[key];
            if (inCombat) Line($"status- {Who(key.Entity)} {key.Status} \"{StatusName(key.Status)}\" after {F((float)(DateTime.Now - since).TotalSeconds)}s (last showed {F(remaining)}s)");
            statuses.Remove(key);
        }
        foreach (var gone in seen.Keys.Where(k => !present.Contains(k)).ToList())
        {
            if (inCombat) Line($"gone {seen[gone].Label}");
            seen.Remove(gone);
        }
    }

    public void MapEffect(uint index, ushort state, ushort timeline)
    {
        if (Active) Line($"mapeffect index {index} (0x{index:X2}) state 0x{state:X4} timeline 0x{timeline:X4} => 0x{(uint)(timeline << 16 | state):X8}");
    }

    private void OnControl(uint entityId, uint category, uint p1, uint p2, uint p3, uint p4, uint p5, uint p6, uint p7, uint p8, ulong targetId, byte replaying)
    {
        controlHook!.Original(entityId, category, p1, p2, p3, p4, p5, p6, p7, p8, targetId, replaying);
        if (!Active || !inCombat) return;
        try
        {
            switch (category)
            {
                // A damage-over-time or regen tick: p1 the status, p2 3 = damage / 4 = healing, p3 how much.
                case 23:
                    if (p2 == 3 && Plugin.ObjectTable.SearchByEntityId(entityId) is { ObjectKind: ObjectKind.Pc })
                        Line($"tick {Who(entityId)} {p1} \"{StatusName(p1)}\" {p3} from {Who(p4)}");
                    break;
                case 34:
                    Line($"icon {Who(entityId)} {p1}");
                    break;
                case 35:
                    Line($"tether {Who(entityId)} id {p2} to {Who(p3)}");
                    break;
                case 47:
                    Line($"tether- {Who(entityId)}");
                    break;
                // Things a duty tells an actor to do that have no other trace: play a timeline, change animation state.
                case 62 or 63 or 407 or 503:
                    Line($"control {Who(entityId)} category {category} {p1} {p2} {p3} {p4}");
                    break;
            }
        }
        catch (Exception) { }
    }

    private void OnEffect(uint casterEntityId, Character* caster, Vector3* targetPos, ActionEffectHandler.Header* header, ActionEffectHandler.TargetEffects* effects, GameObjectId* targetIds)
    {
        try { if (Active && inCombat) Record(casterEntityId, caster, targetPos, header, effects, targetIds); }
        catch (Exception) { }
        effectHook!.Original(casterEntityId, caster, targetPos, header, effects, targetIds);
    }

    private void Record(uint casterEntityId, Character* caster, Vector3* targetPos, ActionEffectHandler.Header* header, ActionEffectHandler.TargetEffects* effects, GameObjectId* targetIds)
    {
        var source = Plugin.ObjectTable.SearchByEntityId(casterEntityId);
        // Only what enemies do; what players do is the damage meter's business.
        if (source == null || source.ObjectKind == ObjectKind.Pc || source is IBattleNpc { BattleNpcKind: BattleNpcSubKind.Pet or BattleNpcSubKind.Buddy }) return;
        var at = targetPos != null ? *targetPos : source.Position;
        Line($"action {Who(source)} {header->ActionId} \"{ActionName(header->ActionId)}\" from {P(source.Position)} facing {Deg(source.Rotation)} aimed {P(at)} targets {header->NumTargets}");
        for (var i = 0; i < header->NumTargets; i++)
        {
            var target = Plugin.ObjectTable.SearchById(targetIds[i].Id);
            var parts = new List<string>();
            foreach (ref var e in effects[i].Effects)
            {
                switch (e.Type)
                {
                    case 0: break;
                    case 3 or 5 or 6:
                    {
                        var amount = (uint)e.Value + ((e.Param4 & 0x40) != 0 ? (uint)e.Param3 << 16 : 0u);
                        var kind = (e.Param1 & 0xF) switch { 1 or 2 or 3 => "physical", 5 => "magic", 6 => "darkness", 7 => "unique", var k => $"type{k}" };
                        parts.Add($"damage {amount} {kind}{(e.Type == 5 ? " blocked" : e.Type == 6 ? " parried" : "")}{((e.Param0 & 0x20) != 0 ? " crit" : "")}");
                        break;
                    }
                    case 14 or 15:
                        parts.Add($"gives {e.Value} \"{StatusName(e.Value)}\"");
                        break;
                    case 32 or 33:
                        parts.Add($"knockback row {e.Value} type {e.Type}");
                        break;
                    default:
                        parts.Add($"effect {e.Type} {e.Value} [{e.Param0} {e.Param1} {e.Param2} {e.Param3} {e.Param4}]");
                        break;
                }
            }
            if (parts.Count == 0) continue;
            var state = "";
            if (target is IBattleChara t && target.ObjectKind == ObjectKind.Pc)
                state = $" | job {t.ClassJob.RowId} lv {t.Level} hp {t.CurrentHp}/{t.MaxHp} shield {t.ShieldPercentage}% at {P(target.Position)} holding [{string.Join(" ", t.StatusList.Where(s => s.StatusId != 0).Select(s => s.StatusId))}]";
            Line($"  -> {Who(target)}: {string.Join("; ", parts)}{state}");
        }
    }
}
