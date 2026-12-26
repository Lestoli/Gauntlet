using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text.Json;
using AnoMech;
using AnoMech.Core.Native.Implementations.Pointers;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using AnoMech.Core.UserActions;
using AnoMech.Core.UserActions.Jobs;
using FFXIVClientStructs.FFXIV.Client.Game;

namespace Gauntlet.Harness;

// Plays the presses of a real player of each job (FFLogs, tools/verify/ref/gauges.json) through the job code the
// player's own buttons run, and compares the job gauge with the one the game sent that player at each step.
//   --gauges tools/verify/ref/gauges.json [--jobs 19,21,...]
internal static unsafe class GaugeCheck
{
    private static JobGaugeManager* gauge;
    private static uint job;

    public static int Run(string path, byte[]? only)
    {
        gauge = (JobGaugeManager*)NativeMemory.AllocZeroed((nuint)sizeof(JobGaugeManager));
        gauge->CurrentGauge = (FFXIVClientStructs.FFXIV.Client.Game.Gauge.JobGauge*)((byte*)gauge + 8);
        // Where the client keeps its gauge manager, and the packet that fills it.
        var address = typeof(JobGaugeManager).GetNestedType("Addresses", BindingFlags.Public | BindingFlags.NonPublic)!.GetField("Instance")!.GetValue(null)!;
        address.GetType().GetField("Value")!.SetValue(address, (nint)gauge);
        PacketDispatcherPointers.HandleActorGaugePacketDelegate land = (to, packet) => Buffer.MemoryCopy(packet->Values, (byte*)to + ActorGaugePacket.ManagerValuesOffset, ActorGaugePacket.ValuesLength, ActorGaugePacket.ValuesLength);
        typeof(PacketDispatcherPointers).GetProperty("HandleActorGaugePacket", BindingFlags.Static | BindingFlags.Public)!.SetMethod!.Invoke(null, [land]);
        var classJob = typeof(Dalamud.Plugin.Services.IPlayerState).GetProperty("ClassJob")!.PropertyType;
        Program.SetStatic(typeof(Plugin), "PlayerState", NullService.Create<Dalamud.Plugin.Services.IPlayerState>(new()
        {
            ["get_ClassJob"] = _ => Activator.CreateInstance(classJob, null, job, null),
        }));
        typeof(Natives).GetProperty("UserActions")!.SetMethod!.Invoke(null, [NullService.Create(typeof(Natives).GetProperty("UserActions")!.PropertyType, new() { ["get_Enabled"] = _ => true })]);
        // Every combo a log's player pressed was a good one but where the gauge says otherwise.
        PlayerCombo.Stand = _ => true;
        var party = Plugin.Game.World.Party;
        var player = new SimPlayer(Plugin.Game.World.Coordinates, Plugin.Game.World.Obstacles);
        typeof(SimParty).GetMethod("SetSlot", BindingFlags.NonPublic | BindingFlags.Instance)!.Invoke(party, [AnoMech.Core.Game.Party.PartyRole.MainTank, player]);

        var logs = JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(path))!;
        var bad = 0;
        foreach (var (id, log) in logs.OrderBy(l => int.Parse(l.Key)))
        {
            job = uint.Parse(id);
            if (only != null && !only.Contains((byte)job)) continue;
            bad += Job(player, log);
        }
        return bad == 0 ? 0 : 1;
    }

    private static readonly byte[] real = new byte[16];

    private static int Job(SimPlayer player, string log)
    {
        IUserActionHandler[] handlers =
        [
            new JobActionHandler(), new JobTraitHandler(), new SamuraiStateHandler(), new BlackMageStateHandler(), new SummonerStateHandler(), new AstrologianStateHandler(),
            new MonkStateHandler(), new PictomancerStateHandler(), new DancerStateHandler(), new ViperStateHandler(), new NinjaStateHandler(), new BardStateHandler(), new TimedGaugeHandler(),
        ];
        new Span<byte>((byte*)gauge + 8, sizeof(JobGaugeManager) - 8).Clear();
        gauge->ClassJobId = (byte)job;
        foreach (var s in player.ActiveStatuses.ToList()) player.RemoveStatus(s.StatusId);
        JobActions.ApplyStartingResources(player, new Random(1));
        var pets = new PetHandler();
        if (AnoMech.Core.Native.Interfaces.Natives.BattleCharas.LocalPlayer is FakeChara me) me.ClassJob = (byte)job;
        pets.OnScenarioStart();
        string petOut = "", petLog = "";
        foreach (var h in handlers) h.OnScenarioStart();
        var now = 0f;
        var known = false;
        int steps = 0, wrong = 0, shown = 0;
        string last = "", pressed = "";
        var lines = log.Split(';').Select(l => l.Split(',')).ToList();
        for (var i = 0; i < lines.Count; i++)
        {
            var e = lines[i];
            var at = float.Parse(e[0], CultureInfo.InvariantCulture) / 1000f;
            while (now < at) { var dt = Math.Min(0.05f, at - now); now += dt; Count(dt); player.Tick(dt); foreach (var h in handlers) h.OnTick(dt); if (job is 27 or 28) Pets(dt); }
            if (e[1] == "c")
            {
                var action = uint.Parse(e[2]);
                if (action > 60000) continue;
                last = $"{Natives.Data.Action(action)?.Name} ({action})";
                JobActions.Remember(player);
                if (job is 27 or 28) pets.OnAction(ActionType.Action, action);
                foreach (var h in handlers) h.OnAction(ActionType.Action, action, 0);
                foreach (var h in handlers) h.OnTick(0.0001f);
                pressed = e[0];
                continue;
            }
            // What the packet held, from its third byte on: the gauge's own fields from 0x08.
            Decode(e, real);
            var mine = new byte[14];
            new ReadOnlySpan<byte>((byte*)gauge + 0x10, 14).CopyTo(mine);
            if (!known) { known = true; Take(); continue; }
            // Between presses: an auto-attack's, a party member's or a hit taken's doing, which the log's gauge has and this run doesn't.
            if (e[0] != pressed) { Take(); continue; }
            steps++;
            var differs = Fields().Where(f => !f.Same(mine)).ToList();
            if (differs.Count > 0)
            {
                wrong++;
                if (shown++ < 14) Console.WriteLine($"   {at,7:0.00} after {last}: {string.Join(", ", differs.Select(f => f.Say(mine)))}");
            }
            // On from what the game had, so each step is judged on its own.
            Take();
        }
        if (petLog.Length > 0) Console.WriteLine($"   pets:{petLog}");
        pets.OnScenarioStart();
        void Pets(float dt)
        {
            pets.OnTick(dt);
            Plugin.Game.World.Tick(dt);
            var now2 = Plugin.Game.World.Children.OfType<SimPet>().Where(p => p.IsActive).Select(p => Natives.Data.BNpcName(p.BaseId switch { 1008 => 1398u, 10487 => 8227u, _ => 10261u }) ?? "?").DefaultIfEmpty("none").Aggregate((a, b) => a + "+" + b);
            if (now2 != petOut) petLog += $" {now:0.0}s {petOut = now2};";
        }
        Console.WriteLine($"{(AnoMech.Core.UserActions.JobId)job}: {steps} gauge updates, {wrong} differ");
        return wrong;
    }

    private static void Take() => new ReadOnlySpan<byte>(real, 0, 14).CopyTo(new Span<byte>((byte*)gauge + 0x10, 14));

    private static void Decode(string[] e, byte[] into)
    {
        Array.Clear(into);
        Span<byte> all = stackalloc byte[16];
        for (var w = 0; w < 4; w++) BitConverter.TryWriteBytes(all[(w * 4)..], uint.Parse(e[2 + w], NumberStyles.HexNumber));
        for (var b = 0; b < 14; b++) into[b] = all[b + 2];
    }

    // The client's own countdowns, by where they sit (from 0x08) and in milliseconds.
    private static int[] Timers() => (JobId)job switch
    {
        JobId.Bard or JobId.BlackMage or JobId.Dragoon or JobId.Samurai => [0], JobId.Machinist or JobId.Summoner => [0, 2],
        JobId.Reaper => [2], JobId.Paladin or JobId.Gunbreaker => [2], JobId.DarkKnight => [2, 4, 6], JobId.Monk => [6], JobId.Viper => [4, 6], JobId.Scholar => [2], _ => [],
    };

    private static void Count(float dt)
    {
        foreach (var t in Timers())
        {
            var v = (ushort*)((byte*)gauge + 0x10 + t);
            *v = (ushort)Math.Max(0, *v - (int)MathF.Round(dt * 1000f));
        }
    }

    private sealed record Field(string Name, int At, int Size, bool Timer)
    {
        private int Of(ReadOnlySpan<byte> g) => Size == 2 ? BitConverter.ToUInt16(g[At..]) : g[At];
        public bool Same(ReadOnlySpan<byte> mine) => Timer ? Math.Abs(Of(mine) - Of(real)) < 1500 : Of(mine) == Of(real);
        public string Say(ReadOnlySpan<byte> mine) => $"{Name} {Of(mine):X} (game {Of(real):X})";
    }

    private static List<Field> Fields()
    {
        var timers = Timers().ToList();
        if ((JobId)job == JobId.WhiteMage) timers.Add(2);
        if ((JobId)job == JobId.Sage) timers.Add(0);
        var list = new List<Field>();
        for (var b = 0; b < 14; b++)
        {
            // Rolled by chance or a random dance, the viewer's own countdown, a passing animation flag.
            if ((JobId)job == JobId.Dancer && b is (0 or 2 or 3 or 4 or 5) || (JobId)job == JobId.Bard && b is (2 or 3) || (JobId)job == JobId.Pictomancer && b == 5) continue;
            if (timers.Contains(b)) { list.Add(new($"timer@{b + 8:X}", b, 2, true)); b++; }
            else list.Add(new($"@{b + 8:X}", b, 1, false));
        }
        return list;
    }
}
