using System;
using System.Collections.Generic;
using System.Linq;
using AnoMech;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.UI.Misc;

namespace Gauntlet.Sim;

// The party list is drawn in the order of the player's own sort settings: three lists of jobs, one
// per role, kept by the client. The game's window for editing them only offers the members of a
// real party, so the bots can't be dragged there. For the length of a run these lists are set to
// the simulated party's seat order (tanks, healers, then the four damage dealers) and afterwards
// put back exactly as they were. Nothing is saved to disk: only the copy in memory is touched.
public static unsafe class PartySort
{
    private static ushort[]? tanks, healers, dps;

    public static void Apply(SimWorld world)
    {
        var module = PartyRoleListModule.Instance();
        if (module == null) return;
        var lists = new[] { module->TankOrder.ToArray(), module->HealerOrder.ToArray(), module->DpsOrder.ToArray() };
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] party sort before: tanks [{string.Join(",", lists[0])}] healers [{string.Join(",", lists[1])}] dps [{string.Join(",", lists[2])}]");
        // Only if they read as job lists; anything else is not what this was written for.
        if (lists.Any(l => l.Any(v => v > 60)))
        {
            AnoMech.Core.DiagnosticLog.Info("[Gauntlet] party sort left alone: the lists don't look like jobs.");
            return;
        }
        if (tanks == null) (tanks, healers, dps) = (lists[0], lists[1], lists[2]);

        Write(module->TankOrder, Jobs(world, 0, 1), tanks!);
        Write(module->HealerOrder, Jobs(world, 2, 3), healers!);
        Write(module->DpsOrder, Jobs(world, 4, 5, 6, 7), dps!);
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] party sort during the run: tanks [{string.Join(",", module->TankOrder.ToArray())}] healers [{string.Join(",", module->HealerOrder.ToArray())}] dps [{string.Join(",", module->DpsOrder.ToArray())}]");
        // Sent again so the list is laid out afresh under the new order.
        Natives.PartyHud.Clear();
        Natives.PartyHud.Refresh(world.Party);
    }

    public static void Restore()
    {
        if (tanks == null) { RestoreSocial(); reordered = false; return; }
        var module = PartyRoleListModule.Instance();
        if (module != null)
        {
            tanks.CopyTo(module->TankOrder);
            healers!.CopyTo(module->HealerOrder);
            dps!.CopyTo(module->DpsOrder);
        }
        tanks = healers = dps = null;
        reordered = false;
        RestoreSocial();
    }

    // The game keeps the player at the top unless they drag themselves down in the Party Members
    // window, and that window only knows a real party. So the list the HUD draws from is put in
    // seat order directly, again whenever the game lays it out its own way.
    public static void Tick(SimWorld world)
    {
        if (!GauntletCore.Store.ReorderHudArray) return;
        var hud = FFXIVClientStructs.FFXIV.Client.UI.Agent.AgentHUD.Instance();
        if (hud == null) return;
        var count = Math.Min((int)hud->PartyMemberCount, 8);
        if (count < 2) return;
        var members = hud->PartyMembers;
        var want = new List<uint>();
        for (var seat = 0; seat < 8; seat++)
            if (world.Party.Get(seat) is { } member) want.Add(member.GameObjectId.ObjectId);
        var slot = 0;
        foreach (var entity in want)
        {
            if (slot >= count) break;
            var at = -1;
            for (var i = slot; i < count; i++)
                if (members[i].EntityId == entity) { at = i; break; }
            if (at < 0) continue;
            if (at != slot)
            {
                (members[slot], members[at]) = (members[at], members[slot]);
                members[slot].Index = (byte)slot;
                members[at].Index = (byte)at;
                if (!reordered) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] party list: moved entity {entity:X} from slot {at} to {slot}.");
            }
            slot++;
        }
        reordered = true;
    }

    private static bool reordered;

    // ---- The game's own way: the Party Members list in the Social window is what the party list
    // takes its order from (dragging yourself down there is how it is done in a real party). In
    // the simulator that list only holds the player, so it is filled in here with the whole
    // simulated party, already in seat order. Put back as it was on leaving.
    private static FFXIVClientStructs.FFXIV.Client.UI.Info.InfoProxyCommonList.CharacterData[]? savedSocial;
    private static uint savedCount;
    private static uint socialWritten;
    private static int appliedTimes;
    private static float sinceSocialCheck;

    // The game may put its own (one-entry) list back whenever the party is refreshed: written again when it has.
    public static void KeepSocial(SimWorld world, float deltaSeconds)
    {
        if (socialWritten == 0 || (sinceSocialCheck += deltaSeconds) < 1f) return;
        sinceSocialCheck = 0f;
        var proxy = FFXIVClientStructs.FFXIV.Client.UI.Info.InfoProxyPartyMember.Instance();
        if (proxy == null) return;
        var now = proxy->InfoProxyCommonList.InfoProxyPageInterface.InfoProxyInterface.EntryCount;
        if (now == socialWritten) return;
        if (appliedTimes < 4) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] social party list: the game put it back to {now} entries; writing it again.");
        ApplySocial(world);
    }

    public static void ApplySocial(SimWorld world)
    {
        if (!GauntletCore.Store.PartyListBySeatExperimental) return;
        var proxy = FFXIVClientStructs.FFXIV.Client.UI.Info.InfoProxyPartyMember.Instance();
        var groups = FFXIVClientStructs.FFXIV.Client.Game.Group.GroupManager.Instance();
        if (proxy == null || groups == null) return;
        var list = &proxy->InfoProxyCommonList;
        var count = list->InfoProxyPageInterface.InfoProxyInterface.EntryCount;
        if (appliedTimes == 0) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] social party list: {count} entries, room for {list->DataSize}, index size {list->DictSize}, data {(nint)list->CharData:X}, index {(nint)list->IndexData:X}.");
        // This list keeps no separate index (the pointer is null on a live client), only the entries.
        if (list->CharData == null || list->DataSize < 8 || count == 0 || count > list->DataSize) return;
        if (savedSocial == null)
        {
            savedCount = count;
            savedSocial = new FFXIVClientStructs.FFXIV.Client.UI.Info.InfoProxyCommonList.CharacterData[8];
            for (var i = 0; i < 8; i++) savedSocial[i] = list->CharData[i];
            AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] social party list: own entry has sort {savedSocial[0].Sort}, job {savedSocial[0].Job}, state {savedSocial[0].State}, flags {savedSocial[0].ExtraFlags:X}.");
        }
        // The player's own entry is the pattern for the rest: same world, online, in this place.
        var self = savedSocial[0];
        var localId = Plugin.ObjectTable.LocalPlayer?.EntityId ?? 0;
        var members = groups->MainGroup.PartyMembers;
        var written = 0;
        for (var seat = 0; seat < 8 && written < 8; seat++)
        {
            if (world.Party.Get(seat) is not { } member) continue;
            var entity = member.GameObjectId.ObjectId;
            ulong contentId = 0;
            for (var i = 0; i < groups->MainGroup.MemberCount && i < members.Length; i++)
                if (members[i].EntityId == entity) contentId = members[i].ContentId;
            if (contentId == 0) continue;
            var entry = self;
            if (entity != localId)
            {
                var bot = member as SimPartyNpc;
                entry.ContentId = contentId;
                entry.AccountId = contentId;
                entry.Job = bot?.ClassJob ?? entry.Job;
                entry.NameString = bot?.DisplayName ?? "";
                entry.FCTagString = "";
            }
            entry.Sort = (byte)written;
            list->CharData[written] = entry;
            if (appliedTimes == 0) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] social party list: {written + 1} = seat {seat}, {entry.NameString}, job {entry.Job}, content id {entry.ContentId:X}.");
            written++;
        }
        if (written < 2) return;
        list->InfoProxyPageInterface.InfoProxyInterface.EntryCount = (uint)written;
        // The window draws from what the list works out when its filters are applied: the entry
        // count alone left it showing one row (with the first seat's job in it).
        list->FilterGroup = FFXIVClientStructs.FFXIV.Client.UI.Info.InfoProxyCommonList.DisplayGroup.All;
        list->ApplyFilters();
        if (appliedTimes == 0) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] social party list: wrote {written} entries and applied filters; count now {list->InfoProxyPageInterface.InfoProxyInterface.EntryCount}.");
        socialWritten = (uint)written;
        appliedTimes++;
    }

    public static void RestoreSocial()
    {
        if (savedSocial == null) return;
        var proxy = FFXIVClientStructs.FFXIV.Client.UI.Info.InfoProxyPartyMember.Instance();
        if (proxy != null && proxy->InfoProxyCommonList.CharData != null)
        {
            var list = &proxy->InfoProxyCommonList;
            for (var i = 0; i < 8; i++) list->CharData[i] = savedSocial[i];
            list->InfoProxyPageInterface.InfoProxyInterface.EntryCount = savedCount;
        }
        savedSocial = null;
        socialWritten = 0;
        appliedTimes = 0;
    }

    private static List<ushort> Jobs(SimWorld world, params int[] seats)
    {
        var jobs = new List<ushort>();
        foreach (var seat in seats)
        {
            ushort job = world.Party.Get(seat) switch
            {
                SimPartyNpc bot => bot.ClassJob,
                not null => (ushort)Plugin.PlayerState.ClassJob.RowId,
                _ => 0,
            };
            // The client's lists name a job by the class it grows out of where there is one.
            job = job switch { 19 => 1, 20 => 2, 21 => 3, 22 => 4, 23 => 5, 24 => 6, 25 => 7, 27 => 26, 30 => 29, _ => job };
            if (job != 0 && !jobs.Contains(job)) jobs.Add(job);
        }
        return jobs;
    }

    // The seats' jobs first, in seat order, then whatever else the player's own list had, in its order.
    private static void Write(Span<ushort> list, List<ushort> first, ushort[] original)
    {
        var order = first.Concat(original.Where(j => j != 0 && !first.Contains(j))).Take(list.Length).ToList();
        for (var i = 0; i < list.Length; i++) list[i] = i < order.Count ? order[i] : (ushort)0;
    }
}
