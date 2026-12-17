using System;
using System.Collections.Generic;
using AnoMech;
using Lumina.Excel.Sheets;

namespace Gauntlet.Engine;

// The few statuses whose effect the engine has to act out itself, because nothing else will: in a
// real duty the server knows nothing about them, and the simulator only draws their icon. Matched
// by the status's English name, since the game has several rows for each (one per fight).
public static class StatusKinds
{
    public const float MarchSpeed = 6f;

    private enum Kind { None, March, AboutFace, LeftFace, RightFace, Root, RootAndLock, Lock }

    private static readonly Dictionary<uint, Kind> cache = new();

    private static Kind Of(uint statusId)
    {
        if (statusId == 0) return Kind.None;
        if (cache.TryGetValue(statusId, out var known)) return known;
        var name = Plugin.DataManager.GetExcelSheet<Status>(Dalamud.Game.ClientLanguage.English)?.GetRowOrDefault(statusId)?.Name.ExtractText() ?? "";
        var kind = name switch
        {
            "Forced March" or "Forward March" => Kind.March,
            "About Face" => Kind.AboutFace,
            "Left Face" => Kind.LeftFace,
            "Right Face" => Kind.RightFace,
            "Bind" => Kind.Root,
            "Stun" or "Sleep" or "Deep Freeze" or "Petrification" or "Down for the Count" => Kind.RootAndLock,
            "Pacification" or "Silence" or "Amnesia" => Kind.Lock,
            _ => Kind.None,
        };
        // 1257 is the Forced March the mechanics authored so far use as "you are dead".
        if (statusId == 1257 && kind == Kind.None) kind = Kind.March;
        cache[statusId] = kind;
        return kind;
    }

    // How far the forced walk turns from the player's facing, in the game's radians
    // (counter-clockwise seen from above); null for a status that marches nobody.
    public static float? MarchOffset(uint statusId) => Of(statusId) switch
    {
        Kind.March => 0f,
        Kind.AboutFace => MathF.PI,
        Kind.LeftFace => MathF.PI / 2f,
        Kind.RightFace => -MathF.PI / 2f,
        _ => null,
    };

    public static bool Roots(uint statusId) => Of(statusId) is Kind.Root or Kind.RootAndLock;
    public static bool BlocksActions(uint statusId) => Of(statusId) is Kind.Lock or Kind.RootAndLock;
}
