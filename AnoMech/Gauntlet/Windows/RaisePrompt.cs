using System.Numerics;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;
using Gauntlet.Sim;

namespace Gauntlet.Windows;

// The simulator's stand-in for the game's "accept the raise?" window: a bot's raise waits on the
// player's answer, as a real one does, for as long as the offer lasts.
public sealed class RaisePrompt : Window
{
    public RaisePrompt() : base("Revive##GauntletRaisePrompt",
        ImGuiWindowFlags.NoCollapse | ImGuiWindowFlags.NoSavedSettings | ImGuiWindowFlags.AlwaysAutoResize | ImGuiWindowFlags.NoResize)
    {
        RespectCloseHotkey = false;
        DisableWindowSounds = true;
        ShowCloseButton = false;
        IsOpen = true;
    }

    // Only when the game's own window hasn't come up a couple of seconds into the offer.
    public override bool DrawConditions() => GauntletCore.InSim && PartyHealth.RaiseOfferedBy != null && !PartyHealth.NativePromptSeen && PartyHealth.RaiseOfferLeft < 58f;

    public override void PreDraw()
    {
        var viewport = ImGui.GetMainViewport();
        ImGui.SetNextWindowPos(viewport.Pos + viewport.Size * new Vector2(0.5f, 0.42f), ImGuiCond.Appearing, new Vector2(0.5f, 0.5f));
    }

    public override void Draw()
    {
        ImGui.TextUnformatted($"{PartyHealth.RaiseOfferedBy} is attempting to revive you with {PartyHealth.RaiseOfferedWith}.");
        ImGui.TextUnformatted("Accept and return to life here?");
        ImGui.TextDisabled($"Time remaining: {(int)System.MathF.Ceiling(PartyHealth.RaiseOfferLeft)}");
        ImGui.Spacing();
        if (ImGui.Button("Yes##gauntletraiseyes", new Vector2(120, 0))) PartyHealth.AnswerRaise(true);
        ImGui.SameLine();
        if (ImGui.Button("No##gauntletraiseno", new Vector2(120, 0))) PartyHealth.AnswerRaise(false);
    }
}
