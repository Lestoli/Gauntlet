using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using AnoMech.Core.Native.Interfaces;

namespace Gauntlet.Harness;

// The game's sheets from the datamined CSVs (github.com/xivapi/ffxiv-datamining, csv/en), for a run
// without the game. Only the columns the sim reads (IGameData's row records).
public sealed class CsvGameData : IGameData
{
    private sealed class Sheet
    {
        public readonly Dictionary<string, int> Col = new();
        public readonly Dictionary<uint, string[]> Rows = new();
        public string Get(string[] r, string col) => Col.TryGetValue(col, out var i) && i < r.Length ? r[i] : "";
        public uint U(string[] r, string col) => uint.TryParse(Get(r, col), out var v) ? v : 0;
        public int I(string[] r, string col) => int.TryParse(Get(r, col), out var v) ? v : 0;
        public float F(string[] r, string col) => float.TryParse(Get(r, col), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var v) ? v : 0;
        public bool B(string[] r, string col) => Get(r, col).Equals("True", StringComparison.OrdinalIgnoreCase);
    }

    private readonly string dir;
    private readonly Dictionary<string, Sheet?> sheets = new();

    public CsvGameData(string dir) { this.dir = dir; }

    private Sheet? S(string name)
    {
        if (sheets.TryGetValue(name, out var s)) return s;
        var path = Path.Combine(dir, name + ".csv");
        if (!File.Exists(path)) return sheets[name] = null;
        s = new Sheet();
        var records = Records(File.ReadAllText(path));
        if (records.Count == 0) return sheets[name] = s;
        for (var i = 0; i < records[0].Count; i++) s.Col.TryAdd(records[0][i], i);
        foreach (var r in records.Skip(1))
            if (r.Count > 0 && uint.TryParse(r[0], out var id)) s.Rows[id] = r.ToArray();
        return sheets[name] = s;
    }

    // CSV records: quoted fields may hold commas, quotes and line breaks (the tooltips do).
    private static List<List<string>> Records(string text)
    {
        var rows = new List<List<string>>();
        var row = new List<string>();
        var cur = new System.Text.StringBuilder();
        var q = false;
        for (var i = 0; i < text.Length; i++)
        {
            var c = text[i];
            if (q)
            {
                if (c == '"' && i + 1 < text.Length && text[i + 1] == '"') { cur.Append('"'); i++; }
                else if (c == '"') q = false;
                else cur.Append(c);
            }
            else if (c == '"') q = true;
            else if (c == ',') { row.Add(cur.ToString()); cur.Clear(); }
            else if (c == '\n' || c == '\r')
            {
                if (c == '\r' && i + 1 < text.Length && text[i + 1] == '\n') i++;
                row.Add(cur.ToString()); cur.Clear();
                rows.Add(row); row = new List<string>();
            }
            else cur.Append(c);
        }
        if (cur.Length > 0 || row.Count > 0) { row.Add(cur.ToString()); rows.Add(row); }
        return rows;
    }

    private string? OmenPath(uint id)
    {
        if (id == 0 || S("Omen") is not { } o || !o.Rows.TryGetValue(id, out var r)) return null;
        var p = o.Get(r, "Path");
        return p.Length > 0 ? p : null;
    }

    public ActionRow? Action(uint actionId)
    {
        if (S("Action") is not { } s || !s.Rows.TryGetValue(actionId, out var r)) return null;
        return new ActionRow(actionId, s.Get(r, "Name"), s.U(r, "Cast100ms") / 10f, (CastType)s.U(r, "CastType"), (byte)s.U(r, "EffectRange"),
            (byte)s.U(r, "XAxisModifier"), OmenPath(s.U(r, "Omen")), OmenPath(s.U(r, "OmenAlt")), s.U(r, "ActionCategory"), s.B(r, "CanTargetSelf"),
            s.B(r, "CanTargetParty"), (sbyte)s.I(r, "AttackType"), (byte)s.U(r, "Aspect"), s.B(r, "TargetArea"), s.B(r, "IsPlayerAction"),
            (byte)s.U(r, "ClassJobLevel"), s.U(r, "ClassJobCategory"), s.U(r, "Recast100ms") / 10f, s.U(r, "ActionCombo"),
            s.B(r, "CanTargetHostile"), (sbyte)s.I(r, "Range"), s.B(r, "IsPvP"), s.I(r, "ClassJob"), (byte)s.U(r, "PrimaryCostType"), s.I(r, "PrimaryCostValue"));
    }

    private List<ActionRow>? all;
    public IEnumerable<ActionRow> Actions() => all ??= S("Action") is { } s ? s.Rows.Keys.Select(id => Action(id)!).Where(a => a != null).ToList() : [];

    // The datamined tooltips are the game's text at the top level, with its bold marks as **.
    public string ActionTooltip(uint actionId)
        => S("ActionTransient") is { } s && s.Rows.TryGetValue(actionId, out var r) ? s.Get(r, "Description").Replace("**", "") : "";

    public KnockbackRow? Knockback(uint id)
        => S("Knockback") is { } s && s.Rows.TryGetValue(id, out var r)
            ? new KnockbackRow(id, (byte)s.U(r, "Distance"), (byte)s.U(r, "Speed"), (byte)s.U(r, "Direction")) : null;

    public ClassJobRow? ClassJob(uint id)
        => S("ClassJob") is { } s && s.Rows.TryGetValue(id, out var r)
            ? new ClassJobRow(id, s.U(r, "LimitBreak1"), s.U(r, "LimitBreak2"), s.U(r, "LimitBreak3")) : null;

    public BNpcBaseRow? BNpcBase(uint id)
        => S("BNpcBase") is { } s && s.Rows.TryGetValue(id, out var r) ? new BNpcBaseRow(id, s.F(r, "Scale"), s.U(r, "ModelChara")) : null;

    public ModelCharaRow? ModelChara(uint id)
        => S("ModelChara") is { } s && s.Rows.TryGetValue(id, out var r)
            ? new ModelCharaRow(id, (byte)s.U(r, "Type"), (ushort)s.U(r, "Model"), s.F(r, "Radius")) : null;

    public ModelSkeletonRow? ModelSkeleton(uint id)
        => S("ModelSkeleton") is { } s && s.Rows.TryGetValue(id, out var r) ? new ModelSkeletonRow(id, s.F(r, "Radius")) : null;

    public StatusRow? Status(ushort id)
        => S("Status") is { } s && s.Rows.TryGetValue(id, out var r)
            ? new StatusRow(id, s.Get(r, "Name"), s.B(r, "LockMovement"), s.B(r, "LockActions"), s.B(r, "LockControl"), (byte)s.U(r, "MaxStacks"),
                (byte)s.U(r, "ParamEffect"), s.B(r, "CanDispel"), (byte)s.U(r, "ExclusionGroup"), s.B(r, "Transfiguration")) : null;

    public TransformationRow? Transformation(uint id)
        => S("Transformation") is { } s && s.Rows.TryGetValue(id, out var r) ? new TransformationRow(id, s.U(r, "BNpcName")) : null;

    public TerritoryTypeRow? TerritoryType(uint id)
        => S("TerritoryType") is { } s && s.Rows.TryGetValue(id, out var r) ? new TerritoryTypeRow(id, s.U(r, "ContentFinderCondition")) : null;

    public ContentFinderConditionRow? ContentFinderCondition(uint id)
        => S("ContentFinderCondition") is { } s && s.Rows.TryGetValue(id, out var r)
            ? new ContentFinderConditionRow(id, (byte)s.U(r, "ClassJobLevelSync")) : null;

    public bool ClassJobCategoryIncludes(uint cat, byte classJob)
        => S("ClassJobCategory") is { } s && s.Rows.TryGetValue(cat, out var r) && classJob + 2 < r.Length
           && r[classJob + 2].Equals("True", StringComparison.OrdinalIgnoreCase);

    public string? BNpcName(uint id)
        => S("BNpcName") is { } s && s.Rows.TryGetValue(id, out var r) && s.Get(r, "Singular") is { Length: > 0 } n ? n : null;

    public bool WeatherExists(byte id) => S("Weather") is { } s && s.Rows.ContainsKey(id);
    public bool FileExists(string path) => true;
}
