using System;
using FFXIVClientStructs.FFXIV.Client.UI.Agent;

namespace Gauntlet.Sim;

// The game's own pull countdown (the big numbers and "Engage!"), started on this client only: the
// countdown agent is what the server's countdown packet sets running, so setting it the same way
// shows the real thing without asking the server for one.
// UNVERIFIED: the agent's layout (time left at 0x28, running flag at 0x38) is the one community
// tools have read for 7.x; the bytes around it are logged so a different layout can be spotted.
internal static unsafe class GameCountdown
{
    private const int TimeLeft = 0x28;
    private const int Running = 0x38;

    public static bool Start(float seconds)
    {
        try
        {
            var agent = (byte*)AgentCountDownSettingDialog.Instance();
            if (agent == null) return false;
            var before = new System.Text.StringBuilder();
            for (var o = 0x20; o < 0x48; o += 4) before.Append($"{o:X2}:{*(uint*)(agent + o):X8} ");
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] countdown agent before: {before}");
            *(float*)(agent + TimeLeft) = seconds;
            *(agent + Running) = 1;
            return true;
        }
        catch (Exception e)
        {
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] countdown could not start: {e.Message}");
            return false;
        }
    }
}
