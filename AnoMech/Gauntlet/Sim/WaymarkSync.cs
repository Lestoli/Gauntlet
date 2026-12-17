using System;
using System.Collections.Generic;
using System.Numerics;
using AnoMech;
using AnoMech.Core.Game;
using AnoMech.Core.Native.Interfaces;
using FFXIVClientStructs.FFXIV.Client.Game.UI;

namespace Gauntlet.Sim;

// The host's waymarks, whatever put them there (the fight's own layout, a waymark plugin, the
// host moving one), shown to everyone in the run: read off the host's client and sent when they
// change, and every few seconds for whoever joined late.
public static unsafe class WaymarkSync
{
    private static float since = 10f;
    private static string last = "";

    public static void HostTick(float deltaSeconds)
    {
        if (Plugin.Multiplayer is not { IsHost: true } mp) return;
        since += deltaSeconds;
        if (since < 1f) return;
        var controller = MarkingController.Instance();
        if (controller == null) return;
        byte mask = 0;
        var xyz = new float[24];
        var markers = controller->FieldMarkers;
        for (var i = 0; i < 8 && i < markers.Length; i++)
        {
            if (!markers[i].Active) continue;
            mask |= (byte)(1 << i);
            xyz[i * 3] = markers[i].Position.X;
            xyz[i * 3 + 1] = markers[i].Position.Y;
            xyz[i * 3 + 2] = markers[i].Position.Z;
        }
        var now = mask + ":" + string.Join(",", Array.ConvertAll(xyz, v => v.ToString("0.0")));
        if (now == last && since < 5f) return;
        last = now;
        since = 0f;
        mp.GauntletBroadcast(new AnoMech.Multiplayer.GauntletWaymarksMessage(mask, xyz));
    }

    public static void OnHost(byte mask, float[]? xyz)
    {
        if (xyz is not { Length: 24 }) return;
        var key = mask + ":" + string.Join(",", Array.ConvertAll(xyz, v => v.ToString("0.0")));
        if (key == last) return;
        last = key;
        var markers = new List<(WaymarkSlot, Vector3)>();
        for (var i = 0; i < 8; i++)
        {
            if ((mask & (1 << i)) == 0) continue;
            var p = new Vector3(xyz[i * 3], xyz[i * 3 + 1], xyz[i * 3 + 2]);
            if (!float.IsFinite(p.X + p.Y + p.Z) || MathF.Abs(p.X) > 5000f || MathF.Abs(p.Z) > 5000f) continue;
            markers.Add(((WaymarkSlot)i, p));
        }
        Natives.Waymarks.Place(markers);
    }
}
