using System;
using System.Numerics;
using System.Runtime.InteropServices;
using AnoMech;
using Dalamud.Game.Config;
using Dalamud.Hooking;
using FFXIVClientStructs.FFXIV.Client.Game;
using FFXIVClientStructs.FFXIV.Client.Game.Control;
using FFXIVClientStructs.FFXIV.Client.System.Input;

namespace Gauntlet.Live;

// What a fake consequence does to the local player in a real duty: it takes over the movement
// input (a forced march, a knockback, a root) or swallows action presses (a stun, a "death").
// Only the player's own input is changed, exactly as if they had pressed the keys themselves;
// nothing is sent that a player could not send. Adapted from FFXIV-RaidsRewritten (Ricimon, MIT),
// itself after vnavmesh's OverrideMovement and BossMod's ActionManagerEx (awgil).
public sealed unsafe class InputOverride : IDisposable
{
    private delegate void RmiWalkDelegate(void* self, float* sumLeft, float* sumForward, float* sumTurnLeft, byte* haveBackwardOrStrafe, byte* a6, byte bAdditiveUnk);
    private delegate bool RmiWalkIsInputEnabled(void* self);

    [StructLayout(LayoutKind.Explicit, Size = 0x2B0)]
    private struct CameraEx
    {
        [FieldOffset(0x140)] public float DirH;
    }

    private readonly Hook<RmiWalkDelegate>? walkHook;
    private readonly RmiWalkIsInputEnabled? inputEnabled1;
    private readonly RmiWalkIsInputEnabled? inputEnabled2;
    private readonly Hook<ActionManager.Delegates.UseAction>? useActionHook;
    private bool legacyMode;

    // World direction to walk in; zero with Rooted = stand still.
    public Vector3 ForcedDirection;
    public bool Rooted;
    public bool ActionsBlocked;

    public bool Available { get; }

    public InputOverride()
    {
        try
        {
            var scanner = Plugin.SigScanner;
            inputEnabled1 = Marshal.GetDelegateForFunctionPointer<RmiWalkIsInputEnabled>(scanner.ScanText("E8 ?? ?? ?? ?? 84 C0 75 10 38 43 3C"));
            inputEnabled2 = Marshal.GetDelegateForFunctionPointer<RmiWalkIsInputEnabled>(scanner.ScanText("E8 ?? ?? ?? ?? 84 C0 75 03 88 47 3F"));
            walkHook = Plugin.GameInterop.HookFromAddress<RmiWalkDelegate>(scanner.ScanText("E8 ?? ?? ?? ?? 80 7B 3E 00 48 8D 3D"), WalkDetour);
            useActionHook = Plugin.GameInterop.HookFromAddress<ActionManager.Delegates.UseAction>(ActionManager.Addresses.UseAction.Value, UseActionDetour);
            walkHook.Enable();
            useActionHook.Enable();
            Plugin.GameConfig.UiControlChanged += OnConfigChanged;
            ReadLegacyMode();
            Available = true;
        }
        catch (Exception e)
        {
            Plugin.Log.Warning($"[Gauntlet] Input override not available, consequences in real duties will only be shown: {e.Message}");
        }
    }

    public void Release()
    {
        ForcedDirection = Vector3.Zero;
        Rooted = false;
        ActionsBlocked = false;
    }

    private bool Overriding => Rooted || ForcedDirection != Vector3.Zero;

    private void WalkDetour(void* self, float* sumLeft, float* sumForward, float* sumTurnLeft, byte* haveBackwardOrStrafe, byte* a6, byte bAdditiveUnk)
    {
        walkHook!.Original(self, sumLeft, sumForward, sumTurnLeft, haveBackwardOrStrafe, a6, bAdditiveUnk);
        if (!Overriding) return;
        // The game itself has movement locked (a real knockback, a cutscene): leave it alone.
        var beingKnockedBack = *(byte*)((nint)self + 62) != 0;
        if (bAdditiveUnk != 0 || beingKnockedBack || !inputEnabled1!(self) || !inputEnabled2!(self)) return;

        *sumTurnLeft = 0f;
        if (ForcedDirection == Vector3.Zero || Plugin.ObjectTable.LocalPlayer is not { } player)
        {
            *sumLeft = 0f;
            *sumForward = 0f;
            return;
        }
        var wanted = MathF.Atan2(ForcedDirection.X, ForcedDirection.Z);
        var reference = player.Rotation;
        if (legacyMode && !InputManager.IsAutoRunning())
        {
            var camera = (CameraEx*)CameraManager.Instance()->GetActiveCamera();
            if (camera != null) reference = camera->DirH + MathF.PI;
        }
        var relative = wanted - reference;
        *sumLeft = MathF.Sin(relative);
        *sumForward = MathF.Cos(relative);
        *haveBackwardOrStrafe = 0;
    }

    private bool UseActionDetour(ActionManager* self, ActionType actionType, uint actionId, ulong targetId, uint extraParam,
        ActionManager.UseActionMode mode, uint comboRouteId, bool* outOptAreaTargeted)
    {
        if (ActionsBlocked && actionType is ActionType.Action or ActionType.Item) return false;
        return useActionHook!.Original(self, actionType, actionId, targetId, extraParam, mode, comboRouteId, outOptAreaTargeted);
    }

    private void OnConfigChanged(object? sender, ConfigChangeEvent e) => ReadLegacyMode();

    private void ReadLegacyMode()
        => legacyMode = Plugin.GameConfig.UiControl.TryGetUInt("MoveMode", out var mode) && mode == 1;

    public void Dispose()
    {
        if (Available) Plugin.GameConfig.UiControlChanged -= OnConfigChanged;
        walkHook?.Dispose();
        useActionHook?.Dispose();
    }
}
