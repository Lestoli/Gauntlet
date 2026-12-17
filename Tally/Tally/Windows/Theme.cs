using System.Collections.Generic;
using System.Numerics;
using Dalamud.Bindings.ImGui;

namespace Tally.Windows;

/// <summary>Tally's look: dark glassy panels, rounded corners, a warm gold accent, job colours.</summary>
public static class Theme
{
    public static readonly Vector4 Bg = new(0.06f, 0.065f, 0.08f, 0.88f);
    public static readonly Vector4 Panel = new(0.11f, 0.115f, 0.14f, 0.9f);
    public static readonly Vector4 Accent = new(0.95f, 0.75f, 0.35f, 1f);
    public static readonly Vector4 Text = new(0.94f, 0.94f, 0.96f, 1f);
    public static readonly Vector4 Dim = new(0.6f, 0.62f, 0.68f, 1f);
    public static readonly Vector4 Track = new(1f, 1f, 1f, 0.05f);

    private static int colors, vars;

    public static void Push()
    {
        void C(ImGuiCol c, Vector4 v) { ImGui.PushStyleColor(c, v); colors++; }
        void V(ImGuiStyleVar s, float v) { ImGui.PushStyleVar(s, v); vars++; }
        void V2(ImGuiStyleVar s, Vector2 v) { ImGui.PushStyleVar(s, v); vars++; }

        C(ImGuiCol.WindowBg, Bg);
        C(ImGuiCol.ChildBg, new Vector4(0, 0, 0, 0));
        C(ImGuiCol.PopupBg, new Vector4(0.08f, 0.085f, 0.1f, 0.97f));
        C(ImGuiCol.Border, new Vector4(1f, 1f, 1f, 0.07f));
        C(ImGuiCol.TitleBg, Bg);
        C(ImGuiCol.TitleBgActive, Bg);
        C(ImGuiCol.TitleBgCollapsed, Bg);
        C(ImGuiCol.Text, Text);
        C(ImGuiCol.TextDisabled, Dim);
        C(ImGuiCol.FrameBg, Panel);
        C(ImGuiCol.FrameBgHovered, new Vector4(0.16f, 0.17f, 0.2f, 1f));
        C(ImGuiCol.FrameBgActive, new Vector4(0.2f, 0.21f, 0.25f, 1f));
        C(ImGuiCol.Button, new Vector4(1f, 1f, 1f, 0.06f));
        C(ImGuiCol.ButtonHovered, new Vector4(1f, 1f, 1f, 0.12f));
        C(ImGuiCol.ButtonActive, Accent with { W = 0.35f });
        C(ImGuiCol.Header, Accent with { W = 0.18f });
        C(ImGuiCol.HeaderHovered, Accent with { W = 0.28f });
        C(ImGuiCol.HeaderActive, Accent with { W = 0.38f });
        C(ImGuiCol.Tab, new Vector4(1f, 1f, 1f, 0.05f));
        C(ImGuiCol.TabHovered, Accent with { W = 0.3f });
        C(ImGuiCol.TabActive, Accent with { W = 0.25f });
        C(ImGuiCol.TableHeaderBg, new Vector4(1f, 1f, 1f, 0.05f));
        C(ImGuiCol.TableRowBgAlt, new Vector4(1f, 1f, 1f, 0.025f));
        C(ImGuiCol.TableBorderLight, new Vector4(1f, 1f, 1f, 0.05f));
        C(ImGuiCol.TableBorderStrong, new Vector4(1f, 1f, 1f, 0.08f));
        C(ImGuiCol.CheckMark, Accent);
        C(ImGuiCol.SliderGrab, Accent);
        C(ImGuiCol.SliderGrabActive, Accent);
        C(ImGuiCol.ScrollbarBg, new Vector4(0, 0, 0, 0));
        C(ImGuiCol.ScrollbarGrab, new Vector4(1f, 1f, 1f, 0.12f));
        C(ImGuiCol.ResizeGrip, new Vector4(1f, 1f, 1f, 0.05f));
        C(ImGuiCol.ResizeGripHovered, Accent with { W = 0.5f });
        C(ImGuiCol.ResizeGripActive, Accent);
        C(ImGuiCol.Separator, new Vector4(1f, 1f, 1f, 0.07f));

        V(ImGuiStyleVar.WindowRounding, 10f);
        V(ImGuiStyleVar.ChildRounding, 8f);
        V(ImGuiStyleVar.FrameRounding, 6f);
        V(ImGuiStyleVar.PopupRounding, 8f);
        V(ImGuiStyleVar.GrabRounding, 6f);
        V(ImGuiStyleVar.TabRounding, 6f);
        V(ImGuiStyleVar.ScrollbarRounding, 6f);
        V(ImGuiStyleVar.WindowBorderSize, 1f);
        V2(ImGuiStyleVar.WindowPadding, new Vector2(10, 8));
        V2(ImGuiStyleVar.ItemSpacing, new Vector2(6, 4));
    }

    public static void Pop()
    {
        ImGui.PopStyleColor(colors);
        ImGui.PopStyleVar(vars);
        colors = vars = 0;
    }

    // Job colours (close to the game's own).
    private static readonly Dictionary<uint, uint> JobHex = new()
    {
        [19] = 0xA8D2E6, [21] = 0xCF2621, [32] = 0xD126CC, [37] = 0x796D30,
        [24] = 0xFFF0DC, [28] = 0x8657FF, [33] = 0xFFE74A, [40] = 0x80A0F0,
        [20] = 0xD69C00, [22] = 0x4164CD, [30] = 0xAF1964, [34] = 0xE46D04, [39] = 0x965A90, [41] = 0x108210,
        [23] = 0x91BA5E, [31] = 0x6EE1D6, [38] = 0xE2B0AF,
        [25] = 0xA579D6, [27] = 0x2D9B78, [35] = 0xE87B7B, [42] = 0xFC92E1,
    };

    public static Vector4 JobColor(uint jobId, Vector4 fallback) =>
        JobHex.TryGetValue(jobId, out var h)
            ? new Vector4(((h >> 16) & 0xFF) / 255f, ((h >> 8) & 0xFF) / 255f, (h & 0xFF) / 255f, 1f)
            : fallback;

    /// <summary>Job icon id (the round framed job icons).</summary>
    public static uint JobIcon(uint jobId) => 62100 + jobId;
}
