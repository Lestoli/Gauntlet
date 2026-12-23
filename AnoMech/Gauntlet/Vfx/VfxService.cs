using System;
using System.Collections.Generic;
using System.Numerics;
using System.Runtime.InteropServices;
using System.Text;
using AnoMech;
using Dalamud.Hooking;
using FFXIVClientStructs.FFXIV.Client.Game.Object;
using FFXIVClientStructs.FFXIV.Client.Graphics.Scene;
using FFXIVClientStructs.FFXIV.Client.Graphics.Vfx;
using Lumina.Excel.Sheets;

namespace Gauntlet.Vfx;

// Spawns the game's own effect files at arbitrary places: ground omens and one-shot effects (static
// VFX) and markers stuck to a character (actor VFX). Purely visual and local to this client.
// The function signatures and the approach are those of VFXEditor (0ceal0t), by way of
// FFXIV-RaidsRewritten (Ricimon, MIT).
public sealed unsafe class VfxService : IDisposable
{
    private const string StaticVfxRunSig = "E8 ?? ?? ?? ?? B0 02 EB 02";
    private const string StaticVfxRemoveSig = "40 53 48 83 EC 20 48 8B D9 48 8B 89 ?? ?? ?? ?? 48 85 C9 74 28 33 D2 E8 ?? ?? ?? ?? 48 8B 8B ?? ?? ?? ?? 48 85 C9";
    private const string ActorVfxCreateSig = "40 53 55 56 57 48 81 EC ?? ?? ?? ?? 0F 29 B4 24 ?? ?? ?? ?? 48 8B 05 ?? ?? ?? ?? 48 33 C4 48 89 84 24 ?? ?? ?? ?? 0F B6 AC 24 ?? ?? ?? ?? 0F 28 F3 49 8B F8";
    private const string ActorVfxRemoveSig = "0F 11 48 10 48 8D 05";
    private const string VfxPool = "Client.System.Scheduler.Instance.VfxObject";

    private delegate nint StaticVfxRunDelegate(VfxObject* vfx, float a1, uint a2);
    private delegate nint StaticVfxRemoveDelegate(VfxObject* vfx);
    private delegate VfxData* ActorVfxCreateDelegate(byte* path, GameObject* caster, GameObject* target, float a4, char a5, ushort a6, char a7);
    private delegate nint ActorVfxRemoveDelegate(VfxData* vfx, char a2);

    private readonly StaticVfxRunDelegate? staticRun;
    private readonly ActorVfxCreateDelegate? actorCreate;
    private readonly Hook<StaticVfxRemoveDelegate>? staticRemoveHook;
    private readonly Hook<ActorVfxRemoveDelegate>? actorRemoveHook;

    private sealed class Live
    {
        public nint Address;
        public bool Actor;
        public float Remaining;
        public string? Tag;
        public Func<(Vector3 Position, float Rotation)?>? Follow;
    }

    private readonly List<Live> live = [];

    // False when a game patch moved the functions: everything here then does nothing, and the rest
    // of the plugin carries on without visuals.
    public bool Available { get; }
    public string? Unavailable { get; }

    public VfxService()
    {
        try
        {
            var scanner = Plugin.SigScanner;
            staticRun = Marshal.GetDelegateForFunctionPointer<StaticVfxRunDelegate>(scanner.ScanText(StaticVfxRunSig));
            actorCreate = Marshal.GetDelegateForFunctionPointer<ActorVfxCreateDelegate>(scanner.ScanText(ActorVfxCreateSig));
            staticRemoveHook = Plugin.GameInterop.HookFromAddress<StaticVfxRemoveDelegate>(scanner.ScanText(StaticVfxRemoveSig), StaticRemoveDetour);
            var actorRemoveRef = scanner.ScanText(ActorVfxRemoveSig) + 7;
            var actorRemove = Marshal.ReadIntPtr(actorRemoveRef + Marshal.ReadInt32(actorRemoveRef) + 4);
            actorRemoveHook = Plugin.GameInterop.HookFromAddress<ActorVfxRemoveDelegate>(actorRemove, ActorRemoveDetour);
            staticRemoveHook.Enable();
            actorRemoveHook.Enable();
            Available = true;
        }
        catch (Exception e)
        {
            Unavailable = e.Message;
            Plugin.Log.Warning($"[Gauntlet] VFX functions not found, omens and effects are off: {e.Message}");
        }
    }

    public static string? OmenPath(uint omenId)
    {
        var row = Plugin.DataManager.GetExcelSheet<Omen>()?.GetRowOrDefault(omenId);
        var name = row?.Path.ExtractText();
        return string.IsNullOrEmpty(name) ? null : $"vfx/omen/eff/{name}.avfx";
    }

    public static string? LockonPath(uint lockonId)
    {
        var row = Plugin.DataManager.GetExcelSheet<Lockon>()?.GetRowOrDefault(lockonId);
        var name = row?.IconName.ExtractText();
        return string.IsNullOrEmpty(name) ? null : $"vfx/lockon/eff/{name}.avfx";
    }

    public static string? TetherPath(uint tetherId)
    {
        var row = Plugin.DataManager.GetExcelSheet<Channeling>()?.GetRowOrDefault(tetherId);
        var name = row?.File.ExtractText();
        return string.IsNullOrEmpty(name) ? null : $"vfx/channeling/eff/{name}.avfx";
    }

    // follow: called every frame; a null answer leaves the effect where it is.
    public void Ground(string path, Vector3 position, float rotation, Vector3 scale, float seconds,
        Func<(Vector3 Position, float Rotation)?>? follow = null, string? tag = null)
    {
        if (!Available || string.IsNullOrEmpty(path) || !Plugin.DataManager.FileExists(path)) return;
        var vfx = VfxObject.Create(path, VfxPool);
        if (vfx == null) return;
        staticRun!(vfx, 0f, 0xFFFFFFFF);
        Place(vfx, position, rotation);
        vfx->Scale = scale;
        vfx->UpdateTransforms(true);
        vfx->SomeFlags &= 0xF7;
        live.Add(new Live { Address = (nint)vfx, Remaining = MathF.Max(0.1f, seconds), Follow = follow, Tag = tag });
    }

    public void OnCharacter(string path, nint character, float seconds) => Between(path, character, character, seconds);

    // An effect drawn from one character to another, such as a tether's line.
    public void Between(string path, nint character, nint target, float seconds)
    {
        if (!Available || character == 0 || target == 0 || string.IsNullOrEmpty(path) || !Plugin.DataManager.FileExists(path)) return;
        var bytes = Encoding.UTF8.GetBytes(path + '\0');
        VfxData* vfx;
        fixed (byte* p = bytes)
            vfx = actorCreate!(p, (GameObject*)character, (GameObject*)target, -1f, (char)0, 0, (char)0);
        if (vfx == null) return;
        live.Add(new Live { Address = (nint)vfx, Actor = true, Remaining = MathF.Max(0.1f, seconds) });
    }

    public void Tick(float deltaSeconds)
    {
        for (var i = live.Count - 1; i >= 0; i--)
        {
            var item = live[i];
            item.Remaining -= deltaSeconds;
            if (item.Remaining <= 0f)
            {
                live.RemoveAt(i);
                Remove(item);
                continue;
            }
            if (item.Actor || item.Follow?.Invoke() is not { } at) continue;
            var vfx = (VfxObject*)item.Address;
            Place(vfx, at.Position, at.Rotation);
            vfx->UpdateTransforms(true);
        }
    }

    // Effects put up under one name: whether any still stand, and taking them all down.
    public bool AnyTagged(string tag) => live.Exists(l => l.Tag == tag);

    public void ClearTagged(string tag)
    {
        var all = live.FindAll(l => l.Tag == tag);
        live.RemoveAll(l => l.Tag == tag);
        foreach (var item in all) Remove(item);
    }

    public void Clear()
    {
        var all = live.ToArray();
        live.Clear();
        foreach (var item in all) Remove(item);
    }

    private static void Place(VfxObject* vfx, Vector3 position, float rotation)
    {
        vfx->Position = position;
        vfx->Rotation = FFXIVClientStructs.FFXIV.Common.Math.Quaternion.CreateFromYawPitchRoll(rotation, 0f, 0f);
    }

    private void Remove(Live item)
    {
        if (item.Address == 0) return;
        try
        {
            if (item.Actor) actorRemoveHook!.Original((VfxData*)item.Address, (char)1);
            else staticRemoveHook!.Original((VfxObject*)item.Address);
        }
        catch (Exception e) { Plugin.Log.Warning($"[Gauntlet] Removing a VFX threw: {e.Message}"); }
    }

    // The game frees effects itself on a zone change; forget those before we free them twice.
    private nint StaticRemoveDetour(VfxObject* vfx)
    {
        live.RemoveAll(l => !l.Actor && l.Address == (nint)vfx);
        return staticRemoveHook!.Original(vfx);
    }

    private nint ActorRemoveDetour(VfxData* vfx, char a2)
    {
        live.RemoveAll(l => l.Actor && l.Address == (nint)vfx);
        return actorRemoveHook!.Original(vfx, a2);
    }

    public void Dispose()
    {
        Clear();
        staticRemoveHook?.Dispose();
        actorRemoveHook?.Dispose();
    }
}
