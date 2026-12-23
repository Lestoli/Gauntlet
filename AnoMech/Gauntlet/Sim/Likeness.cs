using System;
using AnoMech;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game.Character;

namespace Gauntlet.Sim;

// What someone in the party looks like right now, for a clone that takes their shape.
public static unsafe class Likeness
{
    public static NpcAppearance? Of(SimCharacter member)
    {
        try
        {
            var obj = Plugin.ObjectTable.SearchById((ulong)member.GameObjectId);
            if (obj == null || obj.Address == 0) return null;
            ref var drawn = ref ((Character*)obj.Address)->DrawData;
            var gear = new uint[10];
            for (var i = 0; i < gear.Length; i++) gear[i] = (uint)drawn.EquipmentModelIds[i].Value;      // model | variant << 16 | dye << 24
            var body = new byte[26];
            fixed (CustomizeData* from = &drawn.CustomizeData)
                for (var i = 0; i < body.Length; i++) body[i] = ((byte*)from)[i];
            if (body[0] == 0) return null;
            return new NpcAppearance(drawn.Weapon(DrawDataContainer.WeaponSlot.MainHand).ModelId.Value, drawn.Weapon(DrawDataContainer.WeaponSlot.OffHand).ModelId.Value, gear, body);
        }
        catch (Exception) { return null; }
    }
}
