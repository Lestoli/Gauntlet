using System.Linq;
using AnoMech.Core.Native.Interfaces;
using Lumina.Excel;
using LuminaAction = Lumina.Excel.Sheets.Action;
using LuminaBNpcBase = Lumina.Excel.Sheets.BNpcBase;
using LuminaBNpcName = Lumina.Excel.Sheets.BNpcName;
using LuminaClassJob = Lumina.Excel.Sheets.ClassJob;
using LuminaKnockback = Lumina.Excel.Sheets.Knockback;
using LuminaModelChara = Lumina.Excel.Sheets.ModelChara;
using LuminaModelSkeleton = Lumina.Excel.Sheets.ModelSkeleton;
using LuminaStatus = Lumina.Excel.Sheets.Status;
using LuminaTerritoryType = Lumina.Excel.Sheets.TerritoryType;
using LuminaTransformation = Lumina.Excel.Sheets.Transformation;
using LuminaContentFinderCondition = Lumina.Excel.Sheets.ContentFinderCondition;
using LuminaWeather = Lumina.Excel.Sheets.Weather;

namespace AnoMech.Core.Native.Implementations;

internal sealed class GameData : IGameData
{
    public ActionRow? Action(uint actionId)
        => Plugin.DataManager.GetExcelSheet<LuminaAction>().TryGetRow(actionId, out var row) ? Row(actionId, row) : null;

    private System.Collections.Generic.List<ActionRow>? all;
    public System.Collections.Generic.IEnumerable<ActionRow> Actions()
        => all ??= Plugin.DataManager.GetExcelSheet<LuminaAction>().Select(r => Row(r.RowId, r)).ToList();

    public string ActionTooltip(uint actionId)
    {
        if (Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.ActionTransient>(Dalamud.Game.ClientLanguage.English)?.GetRowOrDefault(actionId) is not { } row) return "";
        try { return Plugin.SeStringEvaluator.Evaluate(ReadAs(row.Description, JobOf(actionId)), default, Dalamud.Game.ClientLanguage.English).ExtractText(); }
        catch (System.Exception) { return row.Description.ExtractText(); }
    }

    // The job an action belongs to when the local player is not on it, else 0. A base class's actions
    // are read as its job's; one with no job of its own (a role action) is read as it stands.
    private static uint JobOf(uint actionId)
    {
        if (Plugin.DataManager.GetExcelSheet<LuminaAction>().GetRowOrDefault(actionId) is not { } action) return 0;
        uint owner = action.ClassJob.RowId;
        if (owner is 0 or > 42) return 0;
        uint mine = Plugin.PlayerState.ClassJob.RowId;
        if (mine == owner || (owner == 26 && mine is 27 or 28)) return 0;
        uint job = owner switch { 1 => 19, 2 => 20, 3 => 21, 4 => 22, 5 => 23, 6 => 24, 7 => 25, 26 => 27, 29 => 30, _ => owner };
        return job == mine ? 0 : job;
    }

    // A tooltip gives what a job's traits add (Kerachole's regen, Dosis III's full potency) only to a
    // player on that job: it asks for player parameter 68, the reader's class. The host reads the other
    // players' and the bots' actions too, so that question is answered with the action's own job. In the
    // text it is the bytes E9 45; F0 and the job's id is that number written out in as many bytes, so
    // the lengths around it still hold. Neither can turn up in plain English text.
    private static Lumina.Text.ReadOnly.ReadOnlySeString ReadAs(Lumina.Text.ReadOnly.ReadOnlySeString text, uint job)
    {
        if (job == 0) return text;
        byte[] bytes = text.Data.ToArray();
        for (var i = 0; i + 1 < bytes.Length; i++)
            if (bytes[i] == 0xE9 && bytes[i + 1] == 0x45)
            {
                bytes[i] = 0xF0;
                bytes[++i] = (byte)job;
            }
        return new Lumina.Text.ReadOnly.ReadOnlySeString(new System.ReadOnlyMemory<byte>(bytes));
    }

    private static ActionRow Row(uint actionId, LuminaAction row)
    {
        return new ActionRow(
            actionId,
            row.Name.ExtractText(),
            row.Cast100ms / 10f,
            (CastType)row.CastType,
            row.EffectRange,
            row.XAxisModifier,
            row.Omen.ValueNullable is { RowId: not 0 } omen ? omen.Path.ToString() : null,
            row.OmenAlt.ValueNullable is { RowId: not 0 } omenAlt ? omenAlt.Path.ToString() : null,
            row.ActionCategory.RowId,
            row.CanTargetSelf,
            row.CanTargetParty,
            (sbyte)row.AttackType.RowId,
            row.Aspect,
            row.TargetArea,
            row.IsPlayerAction,
            row.ClassJobLevel,
            row.ClassJobCategory.RowId,
            row.Recast100ms / 10f,
            row.ActionCombo.RowId,
            row.CanTargetHostile,
            row.Range,
            row.IsPvP,
            (int)row.ClassJob.RowId == 255 ? -1 : (int)row.ClassJob.RowId,
            row.PrimaryCostType,
            row.PrimaryCostValue);
    }

    public KnockbackRow? Knockback(uint knockbackId)
        => Plugin.DataManager.GetExcelSheet<LuminaKnockback>().TryGetRow(knockbackId, out var row)
            ? new KnockbackRow(knockbackId, row.Distance, row.Speed, row.Direction)
            : null;

    public ClassJobRow? ClassJob(uint classJobId)
        => Plugin.DataManager.GetExcelSheet<LuminaClassJob>().TryGetRow(classJobId, out var row)
            ? new ClassJobRow(classJobId, row.LimitBreak1.RowId, row.LimitBreak2.RowId, row.LimitBreak3.RowId)
            : null;

    public BNpcBaseRow? BNpcBase(uint bnpcBaseId)
        => Plugin.DataManager.GetExcelSheet<LuminaBNpcBase>().TryGetRow(bnpcBaseId, out var row)
            ? new BNpcBaseRow(bnpcBaseId, row.Scale, row.ModelChara.RowId)
            : null;

    public ModelCharaRow? ModelChara(uint modelCharaId)
        => Plugin.DataManager.GetExcelSheet<LuminaModelChara>().TryGetRow(modelCharaId, out var row)
            ? new ModelCharaRow(modelCharaId, row.Type, row.Model, row.Unknown0)
            : null;

    public ModelSkeletonRow? ModelSkeleton(uint skeletonId)
        => Plugin.DataManager.GetExcelSheet<LuminaModelSkeleton>().TryGetRow(skeletonId, out var row)
            ? new ModelSkeletonRow(skeletonId, row.Radius)
            : null;

    // Lumina names the ExclusionGroup column Unknown0.
    public StatusRow? Status(ushort statusId)
        => Plugin.DataManager.GetExcelSheet<LuminaStatus>().TryGetRow(statusId, out var row)
            ? new StatusRow(statusId, row.Name.ExtractText(), row.LockMovement, row.LockActions, row.LockControl, row.MaxStacks, row.ParamEffect,
                row.CanDispel, row.Unknown0, row.Transfiguration)
            : null;

    public TransformationRow? Transformation(uint transformationId)
        => Plugin.DataManager.GetExcelSheet<LuminaTransformation>().TryGetRow(transformationId, out var row)
            ? new TransformationRow(transformationId, row.BNpcName.RowId)
            : null;

    public TerritoryTypeRow? TerritoryType(uint territoryId)
        => Plugin.DataManager.GetExcelSheet<LuminaTerritoryType>().TryGetRow(territoryId, out var row)
            ? new TerritoryTypeRow(territoryId, row.ContentFinderCondition.RowId)
            : null;

    public ContentFinderConditionRow? ContentFinderCondition(uint contentFinderConditionId)
        => Plugin.DataManager.GetExcelSheet<LuminaContentFinderCondition>().TryGetRow(contentFinderConditionId, out var row)
            ? new ContentFinderConditionRow(contentFinderConditionId, row.ClassJobLevelSync)
            : null;

    // A bool column per ClassJob row, in row order, after Name.
    public bool ClassJobCategoryIncludes(uint classJobCategoryId, byte classJob)
        => Plugin.DataManager.GetExcelSheet<RawRow>(name: "ClassJobCategory").TryGetRow(classJobCategoryId, out var row)
           && row.ReadBoolColumn(classJob + 1);

    public string? BNpcName(uint nameId)
        => Plugin.DataManager.GetExcelSheet<LuminaBNpcName>().TryGetRow(nameId, out var row) ? NonEmpty(row.Singular.ExtractText()) : null;

    public bool WeatherExists(byte weatherId) => Plugin.DataManager.GetExcelSheet<LuminaWeather>().HasRow(weatherId);

    public bool FileExists(string path) => Plugin.DataManager.FileExists(path);

    private static string? NonEmpty(string text) => string.IsNullOrEmpty(text) ? null : text;
}
