using System;
using System.Collections.Generic;
using AnoMech;
using Dalamud.Hooking;
using FFXIVClientStructs.FFXIV.Client.Game.UI;

namespace Gauntlet.Sim;

// Some job actions are not learned by level but handed out by a job quest. The client asks one
// function whether such an unlock has been earned; inside a run that plays at level 100 the answer
// is yes for every unlock that belongs to a player action, so the whole kit can be put on a hotbar
// and pressed. Outside such a run the question goes to the game untouched, and nothing is changed
// on the character: it is only what this client is told while it is in the sim.
public sealed unsafe class ActionUnlocks : IDisposable
{
    private readonly Hook<UIState.Delegates.IsUnlockLinkUnlockedOrQuestCompleted>? hook;
    private HashSet<uint>? actionUnlocks;

    public ActionUnlocks()
    {
        try
        {
            hook = Plugin.GameInterop.HookFromAddress<UIState.Delegates.IsUnlockLinkUnlockedOrQuestCompleted>(
                UIState.Addresses.IsUnlockLinkUnlockedOrQuestCompleted.Value, Detour);
            hook.Enable();
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] action unlocks: no hook ({e.Message}); quest-given actions stay as the character has them."); }
    }

    public void Dispose() => hook?.Dispose();

    private static bool Active => GauntletCore.InSim && GauntletCore.UnsyncedRun && GauntletCore.Store.RaiseToLevel100;

    private HashSet<uint> Unlocks()
    {
        if (actionUnlocks != null) return actionUnlocks;
        var set = new HashSet<uint>();
        try
        {
            foreach (var row in Plugin.DataManager.GetExcelSheet<Lumina.Excel.Sheets.Action>())
                if (row.IsPlayerAction && row.UnlockLink.RowId != 0) set.Add(row.UnlockLink.RowId);
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] action unlocks: could not read the action sheet ({e.Message})."); }
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] action unlocks: {set.Count} quest or link unlocks belong to player actions.");
        return actionUnlocks = set;
    }

    private bool Detour(UIState* self, uint unlockLinkOrQuestId, byte minQuestSequence, bool unknown)
    {
        var earned = hook!.Original(self, unlockLinkOrQuestId, minQuestSequence, unknown);
        if (earned) return true;
        try { return Active && Unlocks().Contains(unlockLinkOrQuestId); }
        catch (Exception) { return false; }
    }
}
