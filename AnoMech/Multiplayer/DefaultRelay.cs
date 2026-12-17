namespace AnoMech.Multiplayer;

// The server multiplayer uses unless the player picks their own in Settings.
// Gauntlet: kiyo's own relay (run-relay.cmd), which speaks plain ws:// on its own port; the
// original project's public relay is no longer the default.
public static class DefaultRelay
{
    public const string Address = "108.247.55.247:49004";
    public const string Url = "ws://" + Address;
    public const string Location = "kiyo's relay (US)";
}
