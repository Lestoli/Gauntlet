namespace AnoMech.Multiplayer;

// The two things Gauntlet sends through a session: the host's custom effects and boss health to
// everyone, and a peer's own damage to the host.
public sealed partial class MultiplayerManager
{
    internal void GauntletBroadcast(MpMessage message)
    {
        if (!IsHost || stream == null || !running) return;
        _ = Send(message);
    }

    // This client is in someone else's run: the host owns the party's health and the fight.
    internal bool GauntletIsPeer => !IsHost && running;

    internal void GauntletAnswerRaise(bool accept)
    {
        if (IsHost || !running) return;
        AnoMech.Core.DiagnosticLog.Info($"[Multiplayer] answering the raise offer: {(accept ? "accept" : "decline")}.");
        _ = Send(new GauntletRaiseAnswerMessage(MyPeerId, accept));
    }

    internal void GauntletReport(uint damage, bool tick = false)
    {
        if (IsHost || !running) return;
        _ = Send(new GauntletBossDamageMessage(MyPeerId, damage, tick));
    }
}
