// The headless harness (Gauntlet.Harness, tools/verify) runs the sim without the game and installs
// its fakes through the same internal seams the plugin uses (Natives, Plugin's services).
[assembly: System.Runtime.CompilerServices.InternalsVisibleTo("Gauntlet.Harness")]
