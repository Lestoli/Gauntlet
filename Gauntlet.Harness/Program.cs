using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using AnoMech;
using AnoMech.Core.Game;
using AnoMech.Core.Game.Party;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using Dalamud.IoC;

namespace Gauntlet.Harness;

// Plays a Gauntlet fight with eight bots and no game, as fast as the machine runs it, and writes what
// happened (Trace) for tools/verify/fightcheck.py.
//
//   Gauntlet.Harness --fight "<fight name or replay key>" [--pulls N] [--seed S] [--seconds T] [--from T]
//                    [--data <datamined csv dir>] [--out trace.json] [--log]
public static class Program
{
    public static DirectoryInfo ConfigDir = new(Path.Combine(Path.GetTempPath(), "gauntlet-harness"));
    private static bool verbose, filming;
    private static int plansShown;
    private static readonly List<(float At, Delegate Run)> scheduled = [];
    private static float clock;

    public static int Main(string[] args)
    {
        string Arg(string name, string fallback)
        {
            var i = Array.IndexOf(args, name);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
        }
        var fightName = Arg("--fight", "dmu");
        var pulls = int.Parse(Arg("--pulls", "1"));
        var seed = int.Parse(Arg("--seed", "1"));
        var maxSeconds = float.Parse(Arg("--seconds", "900"), System.Globalization.CultureInfo.InvariantCulture);
        var data = Arg("--data", Environment.GetEnvironmentVariable("GAUNTLET_DATAMINE") ?? "datamine");
        var outPath = Arg("--out", "trace.json");
        verbose = args.Contains("--log");
        Gauntlet.Sim.BotRotation.PlanAtOnce = true;
        filming = args.Contains("--film");
        // --kill 8159:70-150: that boss loses its health over this many seconds, from the one to the other over the pulls (several with commas between).
        if (Arg("--kill", "") is { Length: > 0 } kill)
        {
            var c = System.Globalization.CultureInfo.InvariantCulture;
            foreach (var one in kill.Split(','))
            {
                var parts = one.Split(':', '-');
                var (quick, slow) = (float.Parse(parts[1], c), float.Parse(parts[^1], c));
                // 11340@3: only in the fourth stretch of the fight.
                var who = parts[0].Split('@');
                killIn[(uint.Parse(who[0]), who.Length > 1 ? int.Parse(who[1]) : -1)] = [.. Enumerable.Range(0, pulls).Select(i => quick + (slow - quick) * i / Math.Max(1, pulls - 1))];
            }
        }
        foreach (var w in Arg("--watch", "").Split(',', StringSplitOptions.RemoveEmptyEntries)) Trace.Watch.Add(uint.Parse(w));
        HitboxScale = float.Parse(Arg("--hitbox-scale", "1"), System.Globalization.CultureInfo.InvariantCulture);
        kitList = Arg("--kit", "");
        if (Arg("--jobs", "") is { Length: > 0 } jobList) Jobs = jobList.Split(',').Select(byte.Parse).ToArray();
        // As in the game unless asked: full damage, the bots' own heals and mitigation, and the dead stay down.
        // --easy: healers who never miss and nobody dying, to test the mechanics alone.
        easy = args.Contains("--easy");
        HealAfter = float.Parse(Arg("--heal-after", easy ? "2" : "0"), System.Globalization.CultureInfo.InvariantCulture);
        HealRate = float.Parse(Arg("--heal-rate", easy ? "0.2" : "0"), System.Globalization.CultureInfo.InvariantCulture);
        ConfigDir.Create();

        InstallServices();
        InstallNatives(data);
        SetStatic(typeof(Plugin), "Config", new Configuration());
        SetStatic(typeof(Plugin), "Game", new Game());
        InstallClock();
        try { SetStatic(typeof(Plugin), "Multiplayer", new AnoMech.Multiplayer.MultiplayerManager()); }
        catch (Exception e) { Say($"multiplayer stand-in failed: {e.Message}"); }
        try { GauntletCore.Initialize(); }
        catch (Exception e) { Say($"GauntletCore.Initialize threw (going on): {e}"); }

        if (Arg("--gauges", "") is { Length: > 0 } gauges) return GaugeCheck.Run(gauges, Jobs);
        var store = GauntletCore.Store;
        // The bundled fights, as the window's "add" puts them on the list.
        foreach (var resource in Gauntlet.Model.GauntletStore.BundledNames())
            try { if (Gauntlet.Model.GauntletStore.Import(Gauntlet.Model.GauntletStore.ReadBundled(resource)).Fight is { } f && store.Fights.All(x => x.Name != f.Name)) store.Fights.Add(f); }
            catch (Exception e) { Say($"bundled {resource}: {e.Message}"); }
        // "none": the training boss alone (the rotation check), in a duty arena with no mechanics.
        if (fightName == "none")
        {
            store.SelectedFight = "";
            store.Settings.Boss = true;
            store.Settings.Arena = -1;
            store.Settings.TerritoryId = uint.Parse(Arg("--territory", "1148"));
            store.DamageTakenPercent = 0f;
            return RunPulls(Plugin.Game.Catalog.Scenarios.OfType<Gauntlet.Sim.GauntletScenario>().First(), "training", pulls, seed, maxSeconds, outPath);
        }
        var fight = store.Fights.FirstOrDefault(f => f.Name == fightName)
                    ?? store.Fights.FirstOrDefault(f => f.Script.Equals("replay:" + fightName, StringComparison.OrdinalIgnoreCase))
                    ?? store.Fights.FirstOrDefault(f => f.Name.Contains(fightName, StringComparison.OrdinalIgnoreCase));
        if (fight == null)
        {
            Console.Error.WriteLine($"no fight '{fightName}'. Fights: {string.Join(", ", store.Fights.Select(f => f.Name))}");
            return 2;
        }
        // As picking it in the window does (GauntletWindow.SelectFight): its duty, centre and arena.
        store.SelectedFight = fight.Name;
        var settings = store.Settings;
        settings.Fight = fight.Name;
        settings.TerritoryId = fight.TerritoryId;
        (settings.CenterX, settings.CenterY, settings.CenterZ) = (fight.Center.X, fight.Center.Y, fight.Center.Z);
        settings.ArenaRadius = fight.ArenaRadius;
        settings.SquareArena = fight.SquareArena;
        settings.OwnMarks = fight.OwnMarks;
        settings.FloorStates = new(fight.FloorStates);
        settings.Arena = -1;
        var presets = Gauntlet.Sim.CustomZone.Presets;
        for (var i = 0; i < presets.Count; i++)
            if (presets[i].TerritoryId == fight.TerritoryId && fight.TerritoryId != 0) settings.Arena = i;
        // Off, so that a test shows who would have died; --kept for the plugin's own way.
        // One of them gets it wrong on purpose: --wrong D3:H1:98:100:Cruise (seat : on whom, or x/z : from : until : in which phase).
        if (Arg("--wrong", "").Split(':') is { Length: 5 } wrong)
            Gauntlet.Sim.Scripts.ReplayScript.Wrong = (wrong[0], wrong[1], float.Parse(wrong[2], System.Globalization.CultureInfo.InvariantCulture), float.Parse(wrong[3], System.Globalization.CultureInfo.InvariantCulture), wrong[4]);
        store.BotsNeverDie = args.Contains("--kept");
        store.DamageTakenPercent = float.Parse(Arg("--taken", easy ? "70" : "100"), System.Globalization.CultureInfo.InvariantCulture);
        // Start part way in (a later phase), as the window's start slider does.
        store.ReplayStartAt = float.Parse(Arg("--start", "0"), System.Globalization.CultureInfo.InvariantCulture);
        Say($"fight: {fight.Name} ({fight.Script})");
        DebugBotControl.Enabled = true;
        Plugin.Game.GodMode = easy;

        var scenario0 = Plugin.Game.Catalog.Scenarios.OfType<Gauntlet.Sim.GauntletScenario>().First();
        var key0 = fight.Script.StartsWith("replay:") ? fight.Script["replay:".Length..] : fight.Name;
        cutAt = float.Parse(Arg("--cut", "0"), System.Globalization.CultureInfo.InvariantCulture);
        return RunPulls(scenario0, key0, pulls, seed, maxSeconds, outPath);
    }

    // Stop the first pull this far in and start again without leaving, as someone does after a wipe: what it had
    // switched on in the arena must be off again.
    private static float cutAt;

    private static int RunPulls(Gauntlet.Sim.GauntletScenario scenario, string key, int pulls, int seed, float maxSeconds, string outPath)
    {
        var game = Plugin.Game;

        for (var pull = 0; pull < pulls; pull++)
        {
            Trace.Pull = pull;
            clock = 0f;
            var p = new RunScenarioParams(scenario, new AllBots(), 0, 0, seed + pull);
            var before = game.LastRun;
            game.EnterAndStart(p, SessionMode.Local);
            var dt = 1f / 30f;
            var ended = false;
            // Until this pull's run exists (the zone-in and start are deferred a moment).
            while (clock < 20f && (game.LastRun == null || ReferenceEquals(game.LastRun, before))) Step(dt);
            if (game.LastRun == null || ReferenceEquals(game.LastRun, before)) { Say($"pull {pull} never started"); continue; }
            while (clock < maxSeconds && !ended)
            {
                Step(dt);
                if (cutAt > 0f && pull == 0 && clock >= cutAt && (FakeMapEffects.Showing.Count > 0 || clock > cutAt + 40f)) break;
                if (cutAt > 0f && pull == 1 && clock >= 3f)
                {
                    Console.WriteLine("RESTART " + (FakeMapEffects.Showing.Count == 0 ? "clean" : "left on: " + string.Join(", ", FakeMapEffects.Showing.Select(x => $"{x.Key}={x.Value:X8}"))));
                    return 0;
                }
                ended = game.LastRun is { Ended: true } || ReplayOver(scenario);
            }
            var deaths = Trace.Deaths.Count;
            Say($"pull {pull}: {clock:0.0}s simulated, {deaths} deaths so far, ended={ended}");
            if (Gauntlet.Sim.JobTest.Active) Console.WriteLine(Gauntlet.Sim.JobTest.Report(true));
            if (cutAt > 0f && pull == 0) { Console.WriteLine($"CUT at {clock:0.0}s with {FakeMapEffects.Showing.Count} floor effects on"); continue; }
            game.LeaveNow();
            for (var i = 0; i < 30; i++) Step(dt);
        }

        File.WriteAllText(outPath, Trace.Json(key));
        // --kit job:id,job:id,... : what the plugin makes of each of these actions, written beside the trace.
        if (kitList is { Length: > 0 } wanted)
            File.WriteAllText(outPath + ".kit", Newtonsoft.Json.JsonConvert.SerializeObject(File.ReadAllText(wanted).Split(',', StringSplitOptions.RemoveEmptyEntries).Select(w => w.Split(':')).Select(w =>
            {
                var (job, id) = (byte.Parse(w[0]), uint.Parse(w[1]));
                var (dot, seconds) = GauntletCore.Training.DotOf(id);
                return new { job, id, name = Natives.Data.ActionName(id), bot = Gauntlet.Sim.BotRotation.Worth(id, job), said = GauntletCore.Training.Describe(id), dot, seconds, tip = Natives.Data.ActionTooltip(id) };
            })));
        Console.WriteLine($"wrote {outPath}: {Trace.Segments.Sum(s => s.Variants.Count)} stretch pulls, {Trace.Deaths.Count} deaths");
        foreach (var d in Trace.Deaths.Take(40)) Console.WriteLine($"  death: {d}");
        if (verbose) Console.WriteLine("services asked for and stubbed: " + string.Join(", ", NullService.Missed.OrderBy(x => x)));
        return 0;
    }

    // Healers who never miss: anyone whose health hasn't dropped for HealAfter seconds is back to full.
    // A death is then a mechanic's doing (a hit worth a whole health bar, a second hit through a
    // vulnerability, an unsoaked tower), not the harness's bots not healing.
    private static bool easy;
    public static float HealAfter;
    // Share of maximum health healed per second while hurt.
    public static float HealRate;
    private const float Step_dt = 1f / 30f;
    private static readonly Dictionary<uint, (uint Hp, float Since)> lastHp = new();

    private static void TopUp()
    {
        foreach (var c in ((FakeBattleCharas)Natives.BattleCharas).All.Where(c => c.IsParty && c.Exists))
        {
            var hp = c.Health;
            var (was, since) = lastHp.GetValueOrDefault(c.EntityId, (hp, clock));
            if (hp < was) since = clock;
            // A fatal hit (godmode kept them standing): back to full at once, so the next hit counts on its own.
            if (HealAfter > 0f && (hp == 0 || (hp < c.MaxHealth && clock - since >= HealAfter))) { hp = c.Health = c.MaxHealth; since = clock; }
            // And healing all along, as a party's healers keep a tank up through a string of busters.
            else if (hp < c.MaxHealth && HealRate > 0f) hp = c.Health = (uint)Math.Min(c.MaxHealth, hp + c.MaxHealth * HealRate * Step_dt);
            lastHp[c.EntityId] = (hp, since);
        }
    }

    private static string kitList = "";
    private static readonly Dictionary<(uint Base, int Stretch), List<float>> killIn = new();
    private static readonly Dictionary<(int Pull, uint Base, int Stretch), double> fallen = new();
    private static List<float>? Fall(uint id) => killIn.GetValueOrDefault((id, Trace.Clock().Segment)) ?? killIn.GetValueOrDefault((id, -1));

    private static void Step(float dt)
    {
        // Their health goes down along a line, whatever the bots do to it (what they did is noted beside it).
        if (GauntletCore.Training is { Armed: true } boss && Trace.Clock().At > 0f)
            foreach (var id in killIn.Keys.Select(k => k.Base).Distinct())
                if (Fall(id) is { } over && boss.HpOf(id) > 0)
                {
                    var key = (Trace.Pull, id, Trace.Clock().Segment);
                    var went = fallen[key] = fallen.GetValueOrDefault(key) + dt;
                    var left = 1.0 - went / over[Math.Min(Trace.Pull, over.Count - 1)];
                    if (left > 0) boss.Already(id, left); else if (id == boss.BossBaseId) boss.BotDamage(boss.MaxHp); else boss.DamageTo(id, boss.MaxOf(id));
                }
        clock += dt;
        TopUp();
        // Everyone's position twice a second, for reading a run afterwards (never compared).
        if ((int)(clock * 2f) != (int)((clock - dt) * 2f)) Trace.Note("pos", new() { ["ps"] = Trace.Positions(), ["hp"] = Trace.Health(), ["dealt"] = GauntletCore.Training.Dealt.ToDictionary(d => d.Key.ToString(), d => Math.Round(d.Value / 1e6, 2)), ["bosses"] = GauntletCore.Training is { Armed: true } alive ? alive.Everyone.DistinctBy(b => b.Base).ToDictionary(b => b.Base.ToString(), b => (int)(b.Hp * 100.0 / Math.Max(1u, b.Max))) : new Dictionary<string, int>() });
        if (filming && (int)(clock * 15f) != (int)((clock - dt) * 15f)) Trace.Film(((FakeBattleCharas)Natives.BattleCharas).All);
        foreach (var c in ((FakeBattleCharas)Natives.BattleCharas).All) c.Tick(dt);
        ((FakeInput)Natives.PlayerInput).Tick(dt);
        var due = scheduled.Where(s => s.At <= clock).ToList();
        foreach (var s in due) { scheduled.Remove(s); try { s.Run.DynamicInvoke(); } catch (Exception e) { Say($"scheduled call threw: {e.InnerException?.Message ?? e.Message}"); } }
        try { Natives.Tick(dt); } catch (Exception e) { Say($"Natives.Tick: {e.Message}"); }
        try { GauntletCore.Tick(dt); } catch (Exception e) { Say($"GauntletCore.Tick: {e}"); }
        try { Plugin.Game.Tick(dt); } catch (Exception e) { Say($"Game.Tick: {e}"); }
    }

    // ---- the stretch the replay script is in, and its own clock
    private static object? Script(Gauntlet.Sim.GauntletScenario s)
        => typeof(Gauntlet.Sim.GauntletScenario).GetField("script", BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(s);

    private static T? Field<T>(object o, string name)
        => o.GetType().GetField(name, BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(o) is T v ? v : default;

    private static bool ReplayOver(Gauntlet.Sim.GauntletScenario s)
        => Script(s) is { } r && Field<bool>(r, "ended");

    private static void InstallClock()
    {
        var scenario = Plugin.Game.Catalog.Scenarios.OfType<Gauntlet.Sim.GauntletScenario>().First();
        Trace.Clock = () =>
        {
            if (Script(scenario) is not { } r) return (clock, 0, "", "");
            var seg = Field<int>(r, "segment");
            var baseAt = Field<float>(r, "baseAt");
            var now = scenario.Runner?.Elapsed ?? clock;
            var file = r.GetType().GetField("file", BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(r);
            var name = "";
            if (file != null && seg >= 0 && file.GetType().GetField("Segments")?.GetValue(file) is System.Collections.IList segs && seg < segs.Count)
                name = segs[seg]!.GetType().GetField("Name")!.GetValue(segs[seg]) as string ?? "";
            var variant = r.GetType().GetField("now", BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(r);
            var source = variant?.GetType().GetField("Source")?.GetValue(variant) as string ?? "";
            return (now - baseAt, seg, name, source);
        };
        Trace.Positions = () =>
        {
            var o = new Dictionary<string, float[]>();
            var party = Plugin.Game.World.Party;
            for (var i = 0; i < 8; i++)
                if (party.Get(i) is { } m && FakeChara.ByEntity.TryGetValue(m.EntityId, out var c))
                    o[Seats[i]] = [MathF.Round(c.Position.X, 1), MathF.Round(c.Position.Z, 1)];
            return o;
        };
        Trace.SeatOf = entity =>
        {
            var party = Plugin.Game.World.Party;
            for (var i = 0; i < 8; i++)
                if (party.Get(i) is { } m && m.EntityId == entity) return Seats[i];
            return null;
        };
    }

    private static readonly string[] Seats = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];

    // Every seat a bot: the harness has no player to steer.
    private sealed record AllBots : IPartyProvider
    {
        public IReadOnlyList<PartySlot?> Roster(uint playerJob)
            => Enum.GetValues<PartyRole>().Select(role => (PartySlot?)new BotSlot(Jobs is { } jobs && (int)role < jobs.Length
                ? PartyPresets.Standard[(int)role] with { ClassJob = jobs[(int)role] }
                : PartyPresets.Standard[(int)role])).ToList();
    }

    // --jobs 19,21,...: the class job of each seat in order (T1 T2 H1 H2 D1 D2 D3 D4).
    public static byte[]? Jobs;
    // Enemy hitboxes scaled (--hitbox-scale): a fight's spots must not lean on the sheet's exact radius.
    public static float HitboxScale = 1f;

    // ---- installing the stand-ins
    internal static void SetStatic(Type t, string name, object? value)
    {
        var p = t.GetProperty(name, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
        if (p != null) { (p.SetMethod ?? p.DeclaringType!.GetProperty(name, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)!.SetMethod)!.Invoke(null, [value]); return; }
        var f = t.GetField($"<{name}>k__BackingField", BindingFlags.Static | BindingFlags.NonPublic) ?? t.GetField(name, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
        f?.SetValue(null, value);
    }

    private static void InstallServices()
    {
        foreach (var p in typeof(Plugin).GetProperties(BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public))
        {
            if (p.GetCustomAttribute<PluginServiceAttribute>() == null || !p.PropertyType.IsInterface) continue;
            if (p.PropertyType == typeof(Dalamud.Plugin.Services.IDataManager)) { SetStatic(typeof(Plugin), p.Name, new NullDataManager()); continue; }
            var answers = new Dictionary<string, Func<object?[]?, object?>>();
            switch (p.PropertyType.Name)
            {
                case "IPluginLog":
                    foreach (var level in new[] { "Verbose", "Debug", "Information", "Info", "Warning", "Error", "Fatal" })
                        answers[level] = a =>
                        {
                            var text = Format(a);
                            if (KillLine.Match(text) is { Success: true } k) { Death(k.Groups[1].Value, k.Groups[2].Value); return null; }
                            if (plansShown < 12 && (text.Contains("party plan") || text.Contains("tank plan")) && ++plansShown > 0) Console.WriteLine(text);
                            if (verbose || level is "Warning" or "Error" or "Fatal") Say($"[{level}] {text}");
                            return null;
                        };
                    break;
                case "IDalamudPluginInterface":
                    answers["get_ConfigDirectory"] = _ => ConfigDir;
                    answers["GetPluginConfigDirectory"] = _ => ConfigDir.FullName;
                    answers["get_AssemblyLocation"] = _ => new FileInfo(typeof(Plugin).Assembly.Location);
                    break;
                case "IObjectTable":
                    answers["SearchById"] = a => GameObject(a![0] is ulong u ? (uint)u : 0);
                    answers["SearchByEntityId"] = a => GameObject(a![0] is uint u ? u : 0);
                    answers["get_LocalPlayer"] = _ => null;
                    answers["GetEnumerator"] = _ => Enumerable.Empty<Dalamud.Game.ClientState.Objects.Types.IGameObject>().GetEnumerator();
                    break;
                case "IFramework":
                    answers["RunOnTick"] = a => { Schedule(a); return System.Threading.Tasks.Task.CompletedTask; };
                    answers["Run"] = a => { (a![0] as Delegate)?.DynamicInvoke(); return System.Threading.Tasks.Task.CompletedTask; };
                    answers["RunOnFrameworkThread"] = a => { (a![0] as Delegate)?.DynamicInvoke(); return System.Threading.Tasks.Task.CompletedTask; };
                    answers["get_IsInFrameworkUpdateThread"] = _ => true;
                    break;
            }
            SetStatic(typeof(Plugin), p.Name, NullService.Create(p.PropertyType, answers));
        }
    }

    // A game object over a fake character's own memory.
    private static object? GameObject(uint entity)
    {
        if (!FakeChara.ByEntity.TryGetValue(entity, out var c) || !c.Exists) return null;
        return NullService.Create<Dalamud.Game.ClientState.Objects.Types.IBattleChara>(new()
        {
            ["get_Address"] = _ => c.Native,
            ["get_EntityId"] = _ => c.EntityId,
            ["get_GameObjectId"] = _ => (ulong)c.EntityId,
            ["get_CurrentHp"] = _ => c.Health,
            ["get_MaxHp"] = _ => c.MaxHealth,
            ["get_IsValid"] = _ => true,
            ["IsValid"] = _ => true,
        });
    }

    // Game.Kill reports every death, godmode or not (the harness plays in godmode so one death
    // doesn't end the pull and every later mechanic still gets tested).
    private static readonly System.Text.RegularExpressions.Regex KillLine = new(@"\[Game\] Kill: (\w+) died at .*? -- (.*)$");

    private static void Death(string role, string cause)
    {
        if (!Enum.TryParse<PartyRole>(role, out var r)) return;
        var seat = Seats[(int)r];
        // Whether one hit did it from (near) full health, or it came on top of earlier damage the
        // healing hadn't caught up with: the second may be the damage estimate, the first never is.
        var before = 1f;
        if (Plugin.Game.World.Party.Get((int)r) is { } m && FakeChara.ByEntity.TryGetValue(m.EntityId, out var c) && lastHp.TryGetValue(c.EntityId, out var was) && c.MaxHealth > 0)
            before = was.Hp / (float)c.MaxHealth;
        Trace.Note("death", new() { ["who"] = seat, ["cause"] = cause, ["hp"] = MathF.Round(before * 100f), ["took"] = Gauntlet.Sim.PartyHealth.LastHit.Amount, ["barrier"] = (int)Gauntlet.Sim.PartyHealth.LastHit.Barrier, ["left"] = Gauntlet.Sim.PartyHealth.LastHit.Health, ["under"] = Plugin.Game.World.Party.Get((int)r) is AnoMech.Core.SimObjects.SimCharacter hurt ? Gauntlet.Sim.PlayerKit.Explain(hurt) : "", ["ps"] = Trace.Positions() });
        var (at, _, name, _) = Trace.Clock();
        Trace.Deaths.Add($"{name} {at:0.0}s {seat}: {cause}");
    }

    private static string Format(object?[]? a)
    {
        if (a == null || a.Length == 0) return "";
        if (a[0] is string s && a.Length > 1 && a[1] is object[] rest && rest.Length > 0)
            try { return string.Format(s.Replace("{", "{{").Replace("}", "}}"), rest); } catch { return s; }
        return string.Join(" ", a.Where(x => x is not object[] { Length: 0 }));
    }

    private static void Schedule(object?[]? a)
    {
        if (a == null || a.Length == 0 || a[0] is not Delegate d) return;
        var delay = a.OfType<TimeSpan>().FirstOrDefault();
        var ticks = a.Skip(1).OfType<int>().FirstOrDefault();
        scheduled.Add((clock + (float)delay.TotalSeconds + ticks / 30f, d));
    }

    private static void InstallNatives(string data)
    {
        void N(string name, object v) => typeof(Natives).GetProperty(name)!.SetMethod!.Invoke(null, [v]);
        N("Data", new CsvGameData(data));
        N("BattleCharas", new FakeBattleCharas());
        N("EventObjects", new FakeEventObjects());
        N("PlayerInput", new FakeInput());
        N("Zone", new FakeZone());
        N("MapEffects", new FakeMapEffects());
        N("Waymarks", new FakeWaymarks());
        Gauntlet.Sim.Scripts.ReplayScript.Said = id => Trace.Say(id);
        Gauntlet.Sim.Scripts.ReplayScript.PhaseChanged = (from, by, never, begun) => Trace.Note("push", new() { ["from"] = MathF.Round(from, 2), ["by"] = MathF.Round(by, 2), ["never"] = never, ["begun"] = begun });
        N("Director", NullService.Create<IInstanceContentDirector>(new()
        {
            ["BattleTalk"] = a => { Trace.Say((uint)a![1]!); return true; },
            ["ProcessDirectorUpdate"] = _ => true,
        }));
        foreach (var name in new[] { "UserActions", "Layout", "Rsv", "Rsf", "PartyHud", "HaterList", "PlayerConditions", "LimitBreak", "Bgm" })
        {
            var prop = typeof(Natives).GetProperty(name)!;
            N(name, NullService.Create(prop.PropertyType));
        }
    }

    private static readonly Dictionary<string, int> said = new();
    // Each distinct message at most three times (a per-frame failure would drown the rest).
    public static void Say(string text)
    {
        var key = text.Length > 120 ? text[..120] : text;
        said[key] = said.GetValueOrDefault(key) + 1;
        if (said[key] <= 3) Console.Error.WriteLine($"[{clock,7:0.00}] {text}");
    }
}
