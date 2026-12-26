using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using Dalamud.Bindings.ImGui;
using Dalamud.Interface.Windowing;
using Gauntlet.Model;
using Gauntlet.Sim;

namespace Gauntlet.Windows;

// Gauntlet's own window: the fight library and mechanic editor, the inn run's settings, and the
// switch for playing fights on top of real duties.
public sealed class GauntletWindow : Window, IDisposable
{
    private string auditNote = "";
    private static readonly string[] TypeNames = ["Combo", "On players", "On an entity", "On the ground", "Tether to entity", "Tether between players", "Augment real attack", "Random from bank"];
    private static readonly int[] TypeValues = [-1, 1, 2, 3, 4, 5, 9, 10];
    private static readonly string[] ShapeNames = ["Circle", "Rectangle", "Cone"];
    private static readonly string[] AimNames = ["As the player faces", "Aimed from a point", "Aimed from an entity"];

    private string pasteText = "";
    private string message = "";
    private MechanicDef? editing;
    private MechanicDef? editingParent;
    private bool testCentered = true;

    private static GauntletStore Store => GauntletCore.Store;

    public GauntletWindow() : base("Gauntlet###GauntletMain")
    {
        SizeConstraints = new WindowSizeConstraints { MinimumSize = new Vector2(720, 420), MaximumSize = new Vector2(float.MaxValue) };
        Size = new Vector2(980, 640);
        SizeCondition = ImGuiCond.FirstUseEver;
    }

    public void Dispose() { }

    public override void Draw()
    {
        if (!ImGui.BeginTabBar("##gauntlettabs")) return;
        if (ImGui.BeginTabItem("Fights"))
        {
            DrawFights();
            ImGui.EndTabItem();
        }
        if (ImGui.BeginTabItem("Inn run"))
        {
            ImGui.TextWrapped("In an inn room, open the simulator (/gauntlet sim), pick \"Custom fight / training boss\" under Gauntlet and press Start. "
                + "It plays the selected fight below. For a party, use the simulator's Multiplayer button: everyone needs this same build.");
            ImGui.Separator();
            DrawRunSettings();
            ImGui.EndTabItem();
        }
        if (ImGui.BeginTabItem("Leaderboard"))
        {
            DrawLeaderboard();
            ImGui.EndTabItem();
        }
        if (ImGui.BeginTabItem("Real duties"))
        {
            DrawLive();
            ImGui.EndTabItem();
        }
        ImGui.EndTabBar();
    }

    // Also drawn inside the simulator's own window as this scenario's settings.
    public void DrawRunSettings()
    {
        var settings = Store.Settings;
        var changed = false;

        if (ImGui.BeginCombo("Fight##gauntletfight", string.IsNullOrEmpty(Store.SelectedFight) ? "(none - boss only)" : Store.SelectedFight))
        {
            if (ImGui.Selectable("(none - boss only)", Store.SelectedFight.Length == 0)) { Store.SelectedFight = ""; changed = true; }
            foreach (var fight in Store.Fights)
                if (ImGui.Selectable(fight.Name, fight.Name == Store.SelectedFight)) { SelectFight(fight); changed = true; }
            // The fights built into the plugin that aren't on the list yet: picking one adds it.
            foreach (var (resource, name) in BundledTitles())
            {
                if (Store.Fights.Any(f => f.Name == name)) continue;
                if (!ImGui.Selectable($"{name} (built in)##bundled{resource}")) continue;
                try
                {
                    if (GauntletStore.Import(ReadBundled(resource)).Fight is { } added)
                    {
                        Store.Fights.Add(added);
                        SelectFight(added);
                        changed = true;
                    }
                }
                catch (Exception e) { message = e.Message; }
            }
            ImGui.EndCombo();
        }

        var presets = CustomZone.Presets;
        var arenaLabel = settings.Arena >= 0 && settings.Arena < presets.Count ? presets[settings.Arena].Name : "The fight's own duty (by territory id)";
        if (ImGui.BeginCombo("Arena##gauntletarena", arenaLabel))
        {
            if (ImGui.Selectable("The fight's own duty (by territory id)", settings.Arena < 0)) { settings.Arena = -1; changed = true; }
            for (var i = 0; i < presets.Count; i++)
                if (ImGui.Selectable(presets[i].Name, settings.Arena == i)) { settings.Arena = i; changed = true; }
            ImGui.EndCombo();
        }
        if (settings.Arena < 0)
        {
            var territory = (int)settings.TerritoryId;
            if (ImGui.InputInt("Territory id##gauntletterr", ref territory)) { settings.TerritoryId = (uint)Math.Max(0, territory); changed = true; }
            var center = new Vector3(settings.CenterX, settings.CenterY, settings.CenterZ);
            if (ImGui.InputFloat3("Arena centre##gauntletcenter", ref center)) { (settings.CenterX, settings.CenterY, settings.CenterZ) = (center.X, center.Y, center.Z); changed = true; }
            var radius = settings.ArenaRadius;
            if (ImGui.InputFloat("Arena radius / half width##gauntletradius", ref radius)) { settings.ArenaRadius = Math.Clamp(radius, 5f, 100f); changed = true; }
            var square = settings.SquareArena;
            if (ImGui.Checkbox("Square arena##gauntletsquare", ref square)) { settings.SquareArena = square; changed = true; }
            ImGui.TextDisabled("Leaving this area kills, like a death wall. A territory the simulator has no data for loads undressed.");
            if (settings.TerritoryId == 0) ImGui.TextColored(new Vector4(1f, 0.5f, 0.3f, 1f), "Set a territory id, or pick one of the arenas above.");
        }

        ImGui.Separator();
        var boss = settings.Boss;
        if (ImGui.Checkbox("Boss with a health bar##gauntletboss", ref boss)) { settings.Boss = boss; changed = true; }
        if (settings.Boss)
        {
            var baseId = (int)settings.BossBaseId;
            var nameId = (int)settings.BossNameId;
            var hp = settings.BossHpMillions;
            ImGui.SetNextItemWidth(120);
            if (ImGui.InputInt("Boss base id (BNpcBase)##gauntletbase", ref baseId, 0)) { settings.BossBaseId = (uint)Math.Max(0, baseId); changed = true; }
            ImGui.SetNextItemWidth(120);
            if (ImGui.InputInt("Boss name id (BNpcName)##gauntletname", ref nameId, 0)) { settings.BossNameId = (uint)Math.Max(0, nameId); changed = true; }
            ImGui.SetNextItemWidth(120);
            if (ImGui.InputFloat("Health, millions##gauntlethp", ref hp)) { settings.BossHpMillions = Math.Clamp(hp, 0.01f, 4000f); changed = true; }
            var perPotency = Store.DamagePerPotency;
            ImGui.SetNextItemWidth(120);
            if (ImGui.InputFloat("Damage per potency for a melee DPS; other roles scale from it (the host's is used online)##gauntletdpp", ref perPotency)) { Store.DamagePerPotency = Math.Clamp(perPotency, 1f, 500f); changed = true; }

            var training = GauntletCore.Training;
            if (training.Armed && GauntletCore.InSim)
            {
                var seconds = MathF.Max(1f, training.Elapsed);
                ImGui.ProgressBar(training.MaxHp == 0 ? 0f : (float)training.Hp / training.MaxHp, new Vector2(-1, 0),
                    $"{training.Hp:N0} / {training.MaxHp:N0}");
                ImGui.TextUnformatted($"{(int)training.Elapsed / 60}:{(int)training.Elapsed % 60:00}   you {training.MyDamage / seconds:N0} dps   party {training.PartyDamage / seconds:N0} dps");
            }
            if (training.NoDamageFound.Count > 0 && ImGui.CollapsingHeader($"Actions that dealt no damage ({training.NoDamageFound.Count})##gauntletmiss"))
            {
                ImGui.TextWrapped(string.Join(", ", training.NoDamageFound));
                if (ImGui.Button("Copy this list")) ImGui.SetClipboardText(string.Join(", ", training.NoDamageFound));
            }
        }
        if (Sim.JobTest.Selected)
        {
            ImGui.TextWrapped("One bot of every job plays its rotation on a dummy that does nothing back; you are alone in the party. Attack it on any job to compare your damage with that job's bot.");
            if (Sim.JobTest.Bots.Count > 0 && ImGui.Button("Show the results")) GauntletCore.JobTestWindow.IsOpen = true;
        }
        if (Sim.HealTest.Selected)
        {
            ImGui.TextWrapped("One hit after another to heal through, sized like the level 100 fights' and drawn at random from the kinds ticked below. The bots mitigate and stand where they should; the healing is yours.");
            var still = Store.HealTestDummy;
            if (ImGui.Checkbox("Healing dummy: no hits, a tank with 20 million health kept near half, and every heal's number listed (from the next start)##gauntlethealdummy", ref still)) { Store.HealTestDummy = still; changed = true; }
            var gap = Store.HealTestGap;
            ImGui.SetNextItemWidth(120);
            if (ImGui.InputFloat("Seconds to heal before the next cast##gauntlethealgap", ref gap, 1f, 5f, "%.0f")) { Store.HealTestGap = Math.Clamp(gap, 2f, 60f); changed = true; }
            var other = Store.HealTestCoHealer;
            if (ImGui.Checkbox("A bot in the other healer's seat heals too##gauntlethealother", ref other)) { Store.HealTestCoHealer = other; changed = true; }
            foreach (var kind in Sim.HealTest.Kinds)
            {
                var on = !Store.HealTestOff.Contains(kind);
                if (!ImGui.Checkbox($"{kind}##gauntletheal{kind}", ref on)) continue;
                Store.HealTestOff.Remove(kind);
                if (!on) Store.HealTestOff.Add(kind);
                changed = true;
            }
            if (Sim.HealTest.Any && ImGui.Button("Show the results##gauntletheal")) GauntletCore.HealTestWindow.IsOpen = true;
        }
        ImGui.Separator();
        var scale = Store.HpScalePercent;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputFloat("Boss health, % of the fight's own (higher = tighter damage check)##gauntletscale", ref scale)) { Store.HpScalePercent = Math.Clamp(scale, 1f, 1000f); changed = true; }
        var botShare = Store.BotDamagePercent;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputFloat("Bot damage, % of what their rotations are worth##gauntletbotdps", ref botShare)) { Store.BotDamagePercent = Math.Clamp(botShare, 0f, 1000f); changed = true; }
        ImGui.TextDisabled("Everyone regains 1% of their health every three seconds; all other healing is cast.");
        var healPer = Store.HealPerPotency;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputFloat("Healing per point of potency (a healer in this gear: 82; the host's is used online)##gauntlethpp", ref healPer)) { Store.HealPerPotency = Math.Clamp(healPer, 0f, 10_000f); changed = true; }
        if (ImGui.Button("Write the action audit##gauntletaudit")) auditNote = Gauntlet.Sim.ActionAudit.Write();
        if (auditNote.Length > 0) { ImGui.SameLine(); ImGui.TextUnformatted(auditNote); }
        var raise = Store.RaiseAfterSeconds;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputFloat("Bots raise the dead (0 = never, otherwise how many seconds until they notice, 2 at most)##gauntletraise", ref raise)) { Store.RaiseAfterSeconds = Math.Clamp(raise, 0f, 120f); changed = true; }
        var realList = Store.PartyListBySeatExperimental;
        if (ImGui.Checkbox("Real party list in seat order, you in your role's place (experimental: fills the game's Party Members list for the run)##gauntletreallist", ref realList)) { Store.PartyListBySeatExperimental = realList; changed = true; }
        if (ImGui.CollapsingHeader("Troubleshooting: what touches the boss##gauntlettrouble"))
        {
            ImGui.TextWrapped("If the boss twitches, untick these one at a time (start a new run after each) and note which one stops it.");
            var real = Store.BotHitsAreReal;
            if (ImGui.Checkbox("Bots' hits land on the boss as real damage (off: they only animate; a damage meter won't see them)##gauntletrealhits", ref real)) { Store.BotHitsAreReal = real; changed = true; }
            var follows = Store.BossFollowsTank;
            if (ImGui.Checkbox("The boss walks after and turns to its tank (off: it stays where it starts)##gauntletfollow", ref follows)) { Store.BossFollowsTank = follows; changed = true; }
            var autos = Store.BossAutoAttacks;
            if (ImGui.Checkbox("The boss auto-attacks##gauntletautos", ref autos)) { Store.BossAutoAttacks = autos; changed = true; }
        }
        var taken = Store.DamageTakenPercent;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputFloat("Damage the party takes, % of the fight's own##gauntlettaken", ref taken)) { Store.DamageTakenPercent = Math.Clamp(taken, 0f, 1000f); changed = true; }
        var kept = Store.BotsNeverDie;
        if (ImGui.Checkbox("Bots never die (they stay up at 1 HP; an enrage still takes everyone)##gauntletkept", ref kept)) { Store.BotsNeverDie = kept; changed = true; }
        var asRecorded = Store.ReplayHitsAsRecorded;
        if (ImGui.Checkbox("Recorded fights: hit whoever the recording has hit, wherever they stand (off = you have to dodge)##gauntletasrecorded", ref asRecorded)) { Store.ReplayHitsAsRecorded = asRecorded; changed = true; }
        var shuffle = Store.ReplayShuffleSeats;
        if (ImGui.Checkbox("Recorded fights: redraw who gets which debuffs and markers every run##gauntletshuffle", ref shuffle)) { Store.ReplayShuffleSeats = shuffle; changed = true; }
        var startAt = Store.ReplayStartAt;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputFloat("Start the fight this many seconds in, after a countdown (0 = from the pull; DMU: 75 puddles/rocks, 144 arrows, 226 Forsaken)##gauntletstartat", ref startAt, 5f, 30f, "%.0f"))
        { Store.ReplayStartAt = Math.Max(0f, startAt); changed = true; }
        if (Store.ReplayStartAt > 0f) { ImGui.SameLine(); ImGui.TextDisabled($"({(int)Store.ReplayStartAt / 60}:{(int)Store.ReplayStartAt % 60:00})"); }
        if (Store.Selected is { Jumps.Count: > 0 } jumpable)
        {
            ImGui.SetNextItemWidth(280);
            var from = jumpable.Jumps.LastOrDefault(j => j.At <= Store.ReplayStartAt + 0.5f && Store.ReplayStartAt > 0f);
            if (ImGui.BeginCombo("Start from##gauntletjump", from?.Name ?? "The pull"))
            {
                if (ImGui.Selectable("The pull##jump0", from == null)) { Store.ReplayStartAt = 0f; changed = true; }
                foreach (var jump in jumpable.Jumps)
                    if (ImGui.Selectable($"{(int)jump.At / 60}:{(int)jump.At % 60:00}  {jump.Name}##jump{jump.At}", ReferenceEquals(jump, from))) { Store.ReplayStartAt = jump.At; changed = true; }
                ImGui.EndCombo();
            }
        }
        var unsynced = Store.Unsynced;
        if (ImGui.Checkbox("Stay at my own level (no level sync to the duty)##gauntletunsync", ref unsynced)) { Store.Unsynced = unsynced; changed = true; }
        if (unsynced)
        {
            var toCap = Store.RaiseToLevel100;
            if (ImGui.Checkbox("Play at level 100 if my job is lower (in the sim only)##gauntletraise", ref toCap)) { Store.RaiseToLevel100 = toCap; changed = true; }
        }
        ImGui.TextDisabled("Bots fill every seat nobody holds when Solo is off in the simulator window, and follow the fight's bot plan.");
        if (Store.Selected is { Phases.Count: > 0 } phased)
            ImGui.TextDisabled($"This fight brings its own bosses: {string.Join(", ", phased.Phases.Where(p => !p.SameBoss).Select(p => $"{p.Name} {p.HpMillions * Store.HpScalePercent / 100f:0.#}M"))}.");
        var loop = Store.LoopMechanics;
        if (ImGui.Checkbox("Start the mechanics again when the timeline ends##gauntletloop", ref loop)) { Store.LoopMechanics = loop; changed = true; }
        if (changed) Store.Save();
    }

    private static void SelectFight(FightDef fight)
    {
        Store.SelectedFight = fight.Name;
        var settings = Store.Settings;
        settings.Fight = fight.Name;
        settings.TerritoryId = fight.TerritoryId;
        (settings.CenterX, settings.CenterY, settings.CenterZ) = (fight.Center.X, fight.Center.Y, fight.Center.Z);
        settings.ArenaRadius = fight.ArenaRadius;
        settings.SquareArena = fight.SquareArena;
        settings.OwnMarks = fight.OwnMarks;
        settings.FloorStates = new(fight.FloorStates);
        Store.ReplayStartAt = 0f;
        // One of the simulator's own arenas when the fight is for that duty; otherwise by id.
        var presets = CustomZone.Presets;
        settings.Arena = -1;
        for (var i = 0; i < presets.Count; i++)
            if (presets[i].TerritoryId == fight.TerritoryId && fight.TerritoryId != 0) settings.Arena = i;
    }

    private void DrawLive()
    {
        var live = GauntletCore.Live;
        var enabled = Store.LiveEnabled;
        if (ImGui.Checkbox("Play armed fights on top of real pulls", ref enabled)) { Store.LiveEnabled = enabled; Store.Save(); }
        ImGui.TextWrapped("A fight marked \"Arm in its duty\" starts when you enter combat inside that duty and stops when combat ends. "
            + "Everything is drawn and judged on your own client; nothing is sent to the game's servers. A failed mechanic acts on your own "
            + "character only: a forced march walks you, a stun or \"death\" holds you still. Party members running the same fight see the "
            + "same picks; those without the plugin see nothing.");
        ImGui.TextUnformatted($"Status: {live.Status}");
        if (!GauntletCore.Vfx.Available) ImGui.TextColored(new Vector4(1f, 0.5f, 0.3f, 1f), $"Effects are off, the game's VFX functions were not found: {GauntletCore.Vfx.Unavailable}");

        ImGui.Separator();
        ImGui.TextUnformatted("Try a fight right here, without a pull:");
        ImGui.Checkbox("Move it so its centre is where I stand", ref testCentered);
        if (Store.Selected is { } fight)
        {
            if (ImGui.Button($"Play \"{fight.Name}\" now")) live.StartTest(fight, testCentered);
            ImGui.SameLine();
        }
        else ImGui.TextDisabled("Select a fight on the Fights tab first.");
        if (ImGui.Button("Stop")) live.StopTest();
    }

    private void DrawFights()
    {
        ImGui.BeginChild("##fightlist", new Vector2(220, 0), true);
        if (ImGui.BeginCombo("##bundled", "Add a bundled fight..."))
        {
            foreach (var path in BundledFights())
                if (ImGui.Selectable(path[BundledPrefix.Length..].Replace(".json", "")))
                {
                    try { Import(new FightDef(), ReadBundled(path)); }
                    catch (Exception e) { message = e.Message; }
                }
            ImGui.EndCombo();
        }
        if (ImGui.Button("New fight"))
        {
            var fight = new FightDef { Name = Unique("New fight"), TerritoryId = Plugin.ClientState.TerritoryType };
            Store.Fights.Add(fight);
            SelectFight(fight);
            Store.Save();
        }
        ImGui.Separator();
        foreach (var fight in Store.Fights)
            if (ImGui.Selectable($"{fight.Name}##{fight.GetHashCode()}", fight.Name == Store.SelectedFight))
            {
                SelectFight(fight);
                editing = null;
                Store.Save();
            }
        ImGui.EndChild();
        ImGui.SameLine();

        ImGui.BeginChild("##fightbody", new Vector2(0, 0), false);
        if (Store.Selected is { } selected) DrawFight(selected);
        else ImGui.TextWrapped("Make a fight, or paste a whole exported fight into the box of any fight's Import section.");
        ImGui.EndChild();
    }

    private const string BundledPrefix = GauntletStore.BundledPrefix;
    private static IEnumerable<string> BundledFights() => GauntletStore.BundledNames();

    // Each built-in fight's name, read once (the Fight list offers those not added yet).
    private static List<(string Resource, string Name)>? bundledTitles;
    private static List<(string Resource, string Name)> BundledTitles()
    {
        if (bundledTitles != null) return bundledTitles;
        bundledTitles = [];
        foreach (var resource in BundledFights())
            try
            {
                if (GauntletStore.Import(ReadBundled(resource)).Fight is { } f) bundledTitles.Add((resource, f.Name));
            }
            catch (Exception) { }
        return bundledTitles;
    }
    private static string ReadBundled(string resource) => GauntletStore.ReadBundled(resource);

    private static string Clock(double seconds) => seconds >= 3600 ? $"{(int)seconds / 3600}h {(int)seconds % 3600 / 60:00}m" : $"{(int)seconds / 60}:{(int)seconds % 60:00}";

    private void DrawLeaderboard()
    {
        var stats = GauntletCore.Stats;
        ImGui.TextWrapped("Pulls count once they last ten seconds. Time only runs between a pull's start and its wipe or clear. "
            + "Consistency is clears out of pulls.");
        var url = Store.LeaderboardUrl;
        ImGui.SetNextItemWidth(420);
        if (ImGui.InputText("Shared leaderboard address (optional)", ref url, 256)) { Store.LeaderboardUrl = url; Store.Save(); }
        ImGui.TextDisabled("A Firebase Realtime Database address, e.g. https://your-project-default-rtdb.firebaseio.com/gauntlet. "
            + "When set, your character name and these numbers are sent there after each pull.");
        if (ImGui.Button("Refresh")) stats.Refresh();
        ImGui.SameLine();
        if (ImGui.Button("Upload mine now")) stats.Upload();
        ImGui.SameLine();
        ImGui.TextDisabled(stats.RemoteStatus);

        var rows = new List<(string Fight, string Player, FightStats Stats)>();
        foreach (var (fight, mine) in Store.Stats) rows.Add((fight, "You", mine));
        if (stats.Remote is { } remote)
            foreach (var board in remote.Values.Where(b => b.Name != stats.PlayerName || stats.PlayerName.Length == 0))
                foreach (var (fight, theirs) in board.Fights)
                    rows.Add((fight, board.Name, theirs));
        if (rows.Count == 0) { ImGui.TextDisabled("No pulls yet."); return; }

        foreach (var group in rows.GroupBy(r => r.Fight).OrderBy(g => g.Key))
        {
            if (!ImGui.CollapsingHeader($"{group.Key}##lb{group.Key}", ImGuiTreeNodeFlags.DefaultOpen)) continue;
            if (!ImGui.BeginTable($"##lbt{group.Key}", 6, ImGuiTableFlags.RowBg | ImGuiTableFlags.SizingStretchProp)) continue;
            foreach (var column in new[] { "Player", "Clears", "Pulls", "Consistency", "Time in pulls", "Best clear" }) ImGui.TableSetupColumn(column);
            ImGui.TableHeadersRow();
            foreach (var row in group.OrderByDescending(r => r.Stats.Clears).ThenByDescending(r => r.Stats.SecondsInPull))
            {
                ImGui.TableNextRow();
                ImGui.TableNextColumn(); ImGui.TextUnformatted(row.Player);
                ImGui.TableNextColumn(); ImGui.TextUnformatted(row.Stats.Clears.ToString());
                ImGui.TableNextColumn(); ImGui.TextUnformatted(row.Stats.Pulls.ToString());
                ImGui.TableNextColumn(); ImGui.TextUnformatted(row.Stats.Pulls == 0 ? "-" : $"{row.Stats.Clears * 100.0 / row.Stats.Pulls:0}%");
                ImGui.TableNextColumn(); ImGui.TextUnformatted(Clock(row.Stats.SecondsInPull));
                ImGui.TableNextColumn(); ImGui.TextUnformatted(row.Stats.BestClearSeconds > 0 ? Clock(row.Stats.BestClearSeconds) : "-");
            }
            ImGui.EndTable();
        }
    }

    private string Unique(string name)
    {
        var candidate = name;
        for (var n = 2; Store.Fights.Any(f => f.Name == candidate); n++) candidate = $"{name} {n}";
        return candidate;
    }

    private void DrawFight(FightDef fight)
    {
        var changed = false;
        var name = fight.Name;
        ImGui.SetNextItemWidth(300);
        if (ImGui.InputText("Name##fightname", ref name, 96) && name.Trim().Length > 0 && Store.Fights.All(f => f == fight || f.Name != name))
        {
            fight.Name = name;
            Store.SelectedFight = name;
            Store.Settings.Fight = name;
            changed = true;
        }
        var territory = (int)fight.TerritoryId;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputInt("Duty territory id##fightterr", ref territory, 0)) { fight.TerritoryId = (uint)Math.Max(0, territory); changed = true; }
        ImGui.SameLine();
        if (ImGui.Button("Use the zone I'm in")) { fight.TerritoryId = Plugin.ClientState.TerritoryType; changed = true; }
        var center = fight.Center.ToVector3();
        ImGui.SetNextItemWidth(300);
        if (ImGui.InputFloat3("Arena centre##fightcenter", ref center)) { fight.Center = Vec3.From(center); changed = true; }
        ImGui.SameLine();
        if (ImGui.Button("Use where I stand") && Plugin.ObjectTable.LocalPlayer is { } me) { fight.Center = Vec3.From(me.Position); changed = true; }
        var radius = fight.ArenaRadius;
        ImGui.SetNextItemWidth(120);
        if (ImGui.InputFloat("Arena radius##fightradius", ref radius)) { fight.ArenaRadius = Math.Clamp(radius, 5f, 100f); changed = true; }
        var arm = fight.ArmInDuty;
        if (ImGui.Checkbox("Arm in its duty (real pulls)##fightarm", ref arm)) { fight.ArmInDuty = arm; changed = true; }
        if (changed) { SelectFight(fight); Store.Save(); }

        if (ImGui.CollapsingHeader("Import / export"))
        {
            ImGui.TextWrapped("Paste Mythic exports here: one mechanic, several one after another, a list, or a whole Gauntlet fight.");
            ImGui.InputTextMultiline("##paste", ref pasteText, 2_000_000, new Vector2(-1, 90));
            if (ImGui.Button("Add to this fight")) Import(fight, pasteText);
            ImGui.SameLine();
            if (ImGui.Button("Add from clipboard")) Import(fight, ImGui.GetClipboardText() ?? "");
            ImGui.SameLine();
            if (ImGui.Button("Copy whole fight")) { ImGui.SetClipboardText(GauntletStore.Export(fight, true)); message = "Fight copied."; }
            ImGui.SameLine();
            if (ImGui.Button("Copy all mechanics (Mythic format)"))
            {
                ImGui.SetClipboardText(string.Join("\n\n", fight.Mechanics.Select(m => GauntletStore.Export(m))));
                message = $"{fight.Mechanics.Count} mechanics copied.";
            }
            ImGui.SameLine();
            if (ImGui.Button("Delete fight") && ImGui.GetIO().KeyCtrl)
            {
                Store.Fights.Remove(fight);
                Store.SelectedFight = "";
                Store.Save();
                return;
            }
            if (ImGui.IsItemHovered()) ImGui.SetTooltip("Hold Ctrl and click.");
            if (message.Length > 0) ImGui.TextDisabled(message);
        }

        if (ImGui.CollapsingHeader("Spot lists"))
            DrawSpotLists(fight);

        ImGui.Separator();
        if (ImGui.Button("Add mechanic")) { fight.Mechanics.Add(editing = new MechanicDef { Positions = [Vec3.From(fight.Center.ToVector3())], AutoOmen = true, OmenDuration = 3f, AttackDelay = 3f, Attack = 7 }); editingParent = null; Store.Save(); }
        ImGui.SameLine();
        if (ImGui.Button("Add combo")) { fight.Mechanics.Add(editing = new MechanicDef { Name = "New combo", MechanicType = -1, Combo = [] }); editingParent = null; Store.Save(); }

        var half = ImGui.GetContentRegionAvail().X * 0.42f;
        ImGui.BeginChild("##mechlist", new Vector2(half, 0), true);
        DrawMechanicList(fight.Mechanics, null);
        ImGui.EndChild();
        ImGui.SameLine();
        ImGui.BeginChild("##mechedit", new Vector2(0, 0), true);
        if (editing != null) DrawEditor(fight, editing);
        else ImGui.TextDisabled("Pick a mechanic to edit it.");
        ImGui.EndChild();
    }

    private void Import(FightDef fight, string text)
    {
        try
        {
            var (whole, mechanics) = GauntletStore.Import(text);
            if (whole != null)
            {
                whole.Name = Unique(whole.Name);
                Store.Fights.Add(whole);
                SelectFight(whole);
                message = $"Imported the fight \"{whole.Name}\" ({whole.Mechanics.Count} mechanics).";
            }
            else
            {
                fight.Mechanics.AddRange(mechanics);
                message = mechanics.Count == 0 ? "Nothing to import in that text." : $"Added {mechanics.Count} mechanic(s).";
            }
            Store.Save();
        }
        catch (Exception e) { message = $"That isn't valid JSON: {e.Message}"; }
    }

    private void DrawSpotLists(FightDef fight)
    {
        if (ImGui.Button("New list")) { fight.PositionLists.Add(new PositionListDef { Name = $"List {fight.PositionLists.Count + 1}" }); Store.Save(); }
        PositionListDef? remove = null;
        foreach (var list in fight.PositionLists)
        {
            ImGui.PushID(list.Guid.ToString());
            var changed = false;
            ImGui.SetNextItemWidth(160);
            changed |= ImGui.InputText("##listname", ref list.Name, 64);
            ImGui.SameLine();
            ImGui.SetNextItemWidth(70);
            changed |= ImGui.InputInt("min", ref list.Min, 0);
            ImGui.SameLine();
            ImGui.SetNextItemWidth(70);
            changed |= ImGui.InputInt("max", ref list.Max, 0);
            ImGui.SameLine();
            if (ImGui.Button("+ where I stand") && Plugin.ObjectTable.LocalPlayer is { } me) { list.Positions.Add(Vec3.From(me.Position)); changed = true; }
            ImGui.SameLine();
            if (ImGui.Button("Clear")) { list.Positions.Clear(); changed = true; }
            ImGui.SameLine();
            if (ImGui.Button("Delete")) remove = list;
            ImGui.TextDisabled(string.Join("  ", list.Positions.Select(p => $"({p.X:0.#}, {p.Z:0.#})")));
            if (changed) Store.Save();
            ImGui.PopID();
        }
        if (remove != null) { fight.PositionLists.Remove(remove); Store.Save(); }
    }

    private void DrawMechanicList(List<MechanicDef> mechanics, MechanicDef? parent)
    {
        MechanicDef? remove = null, duplicate = null;
        for (var i = 0; i < mechanics.Count; i++)
        {
            var m = mechanics[i];
            ImGui.PushID(i + (parent?.GetHashCode() ?? 0));
            if (ImGui.Checkbox("##on", ref m.Enabled)) Store.Save();
            ImGui.SameLine();
            var time = parent == null ? m.MechanicDelay + m.GlobalDelay : parent.MechanicDelay + parent.GlobalDelay + m.GlobalDelay;
            var label = $"{(int)time / 60}:{time % 60:00.0}  {m.Name}{(string.IsNullOrEmpty(m.Group) ? "" : $"  [{m.Group}]")}";
            if (ImGui.Selectable(label, editing == m)) { editing = m; editingParent = parent; }
            if (ImGui.BeginPopupContextItem("##ctx"))
            {
                if (ImGui.Selectable("Copy as JSON")) ImGui.SetClipboardText(GauntletStore.Export(m));
                if (ImGui.Selectable("Duplicate")) duplicate = m;
                if (ImGui.Selectable("Delete")) remove = m;
                ImGui.EndPopup();
            }
            if (m.IsCombo)
            {
                ImGui.Indent();
                DrawMechanicList(m.Combo ??= [], m);
                ImGui.Unindent();
            }
            ImGui.PopID();
        }
        if (duplicate != null)
        {
            var (_, copies) = GauntletStore.Import(GauntletStore.Export(duplicate));
            if (copies.Count == 1) { copies[0].Name += " copy"; mechanics.Insert(mechanics.IndexOf(duplicate) + 1, copies[0]); }
            Store.Save();
        }
        if (remove != null)
        {
            mechanics.Remove(remove);
            if (editing == remove) editing = null;
            Store.Save();
        }
    }

    private void DrawEditor(FightDef fight, MechanicDef m)
    {
        var c = false;
        c |= ImGui.InputText("Name", ref m.Name, 96);
        var typeIndex = Math.Max(0, Array.IndexOf(TypeValues, m.MechanicType));
        if (ImGui.Combo("Type", ref typeIndex, TypeNames, TypeNames.Length)) { m.MechanicType = TypeValues[typeIndex]; if (m.IsCombo) m.Combo ??= []; c = true; }

        if (editingParent == null)
        {
            c |= ImGui.InputFloat("Fight time (s)", ref m.MechanicDelay);
            c |= ImGui.InputText("Group (one of a group plays per pull)", ref m.Group, 64);
            var banked = m.TriggerType == 4;
            if (ImGui.Checkbox("Only when drawn from a bank", ref banked)) { m.TriggerType = banked ? 4 : 0; c = true; }
            if (banked || m.MechanicType == 10) c |= ImGui.InputText("Bank tag", ref m.BankTag, 64);
            if (m.MechanicType == 10) c |= ImGui.InputInt("How many to draw", ref m.BankCnt);
        }
        else c |= ImGui.InputFloat("Seconds after the combo starts", ref m.GlobalDelay);

        if (m.IsCombo)
        {
            if (ImGui.Button("Add a part")) { (m.Combo ??= []).Add(editing = new MechanicDef { Positions = [Vec3.From(fight.Center.ToVector3())], AutoOmen = true, OmenDuration = 3f, AttackDelay = 3f, Attack = 7 }); editingParent = m; c = true; }
            if (c) Store.Save();
            return;
        }
        if (m.MechanicType is 9 or 10) { if (c) Store.Save(); return; }

        ImGui.Separator();
        if (m.MechanicType is 1 or 4 or 5)
        {
            c |= Names("Players (T1 T2 H1 H2 D1-D4, S1-S4, P1-P8 = nth closest)", m.PlayerNames);
            c |= ImGui.InputInt("Pick this many at random (0 = all)", ref m.RandomPlayers);
            c |= ImGui.InputText("Pick tag (same tag = same players)", ref m.RandomPlayersTag, 64);
            var require = (int)m.RequireStatus;
            if (ImGui.InputInt("Only players with status id", ref require, 0)) { m.RequireStatus = (uint)Math.Max(0, require); c = true; }
        }
        if (m.MechanicType == 5) c |= Names("Tethered to (second players)", m.PlayerNames2);
        if (m.MechanicType == 1)
        {
            c |= ImGui.Checkbox("Follows the player until it hits", ref m.RealtimePosition);
            c |= ImGui.Combo("Aim", ref m.TargetAlteration, AimNames, AimNames.Length);
            if (m.TargetAlteration == 1) c |= EditPosition("Aim point", m.AlterationPoint);
            if (m.TargetAlteration == 2) c |= UInt("Aim entity base id (0 = boss)", ref m.AlterationDataId);
            if (m.TargetAlteration != 0) c |= ImGui.Checkbox("Starts at the aim point (line stack / wild charge)", ref m.WildCharge);
        }
        if (m.MechanicType == 2) c |= Ids("Entity base ids (empty = boss)", m.DataIds);
        if (m.MechanicType == 3)
        {
            ImGui.TextUnformatted($"Spots: {string.Join("  ", m.Positions.Select(p => $"({p.X:0.#}, {p.Z:0.#})"))}");
            if (ImGui.Button("+ arena centre")) { m.Positions.Add(Vec3.From(fight.Center.ToVector3())); c = true; }
            ImGui.SameLine();
            if (ImGui.Button("+ where I stand") && Plugin.ObjectTable.LocalPlayer is { } me) { m.Positions.Add(Vec3.From(me.Position)); c = true; }
            ImGui.SameLine();
            if (ImGui.Button("Clear spots")) { m.Positions.Clear(); c = true; }
            c |= Names("Spot lists", m.PositionLists);
        }
        if (m.MechanicType is 2 or 3)
        {
            c |= Names("Aim at players (one copy each)", m.FacePlayerNames);
            c |= ImGui.InputInt("Aim at this many at random", ref m.FaceRandomPlayers);
            c |= ImGui.Checkbox("Keeps turning until it hits", ref m.FaceRealtimePosition);
        }

        if (m.MechanicType is 4 or 5)
        {
            c |= ImGui.InputInt("Tether id", ref m.TetherId);
            c |= ImGui.InputFloat("Lasts (s)", ref m.TetherDuration);
            c |= ImGui.InputFloat("Safe from (yalms)", ref m.TetherMin);
            c |= ImGui.InputFloat("Safe up to (yalms)", ref m.TetherMax);
        }
        else
        {
            ImGui.Separator();
            c |= ImGui.Combo("Shape", ref m.Shape, ShapeNames, ShapeNames.Length);
            if (m.Shape == 0)
            {
                c |= ImGui.InputFloat("Radius", ref m.AoeSize);
                c |= ImGui.InputFloat("Donut hole radius", ref m.Donut);
            }
            else
            {
                c |= ImGui.InputFloat("Length", ref m.Length);
                c |= ImGui.InputFloat(m.Shape == 1 ? "Half width" : "Half angle (degrees)", ref m.Width);
            }
            c |= ImGui.InputFloat("Rotation (0 = north, 90 = east)", ref m.Rotation);

            ImGui.Separator();
            c |= ImGui.Checkbox("Automatic telegraph", ref m.AutoOmen);
            c |= ImGui.InputInt("Omen id (overrides automatic)", ref m.OmenId, 0);
            c |= ImGui.InputFloat("Telegraph appears after (s)", ref m.OmenSpawnDelay);
            c |= ImGui.InputFloat("Telegraph lasts (s)", ref m.OmenDuration);
            c |= UInt("Lockon marker id", ref m.LockonId);
            c |= ImGui.InputFloat("Hit lands after (s)", ref m.AttackDelay);
            c |= ImGui.InputInt("Hit action id (0 = no hit, 7 = invisible)", ref m.Attack, 0);
            var hitVfx = m.AttackVfxPath ?? "";
            if (ImGui.InputText("Hit effect path (.avfx)", ref hitVfx, 160)) { m.AttackVfxPath = hitVfx.Length == 0 ? null : hitVfx; c = true; }
            c |= ImGui.Checkbox("Repeats", ref m.RepeatAttack);
            if (m.RepeatAttack)
            {
                c |= ImGui.InputInt("Extra hits", ref m.RepeatAttackCount);
                c |= ImGui.InputFloat("Seconds between", ref m.RepeatAttackInterval);
                c |= ImGui.InputFloat("Steps forward each time (yalms)", ref m.RepeatAttackShift);
            }
            c |= UInt("Boss cast bar: action id", ref m.StartCastId);
            if (m.StartCastId != 0) c |= ImGui.InputFloat("Cast length (s)", ref m.StartCastDuration);

            ImGui.Separator();
            c |= ImGui.InputInt("Needs at least this many inside", ref m.MinPlayersInAttack);
            c |= ImGui.InputInt("And at most", ref m.MaxPlayersInAttack);
            c |= ImGui.Checkbox("A wrong head count punishes everyone", ref m.PunishAll);
            c |= ImGui.Checkbox("The targeted player is spared", ref m.ConsequenceNoSource);
        }

        ImGui.Separator();
        ImGui.TextUnformatted("When it catches someone:");
        c |= ImGui.Checkbox("Kills outright", ref m.Kill);
        ConsequenceDef? remove = null;
        for (var i = 0; i < m.Consequences.Count; i++)
        {
            var q = m.Consequences[i];
            ImGui.PushID(1000 + i);
            ImGui.SetNextItemWidth(90);
            c |= UInt("status", ref q.StatusConsequence);
            ImGui.SameLine();
            ImGui.SetNextItemWidth(70);
            c |= ImGui.InputFloat("s", ref q.StatusConsequenceDuration);
            ImGui.SameLine();
            var needs = q.ConsequenceFilter.SelectMany(f => f.Yes).FirstOrDefault(s => s.refActorRequireBuff)?.refActorBuffId.FirstOrDefault() ?? 0;
            var needsInt = (int)needs;
            ImGui.SetNextItemWidth(90);
            if (ImGui.InputInt("only if they hold status", ref needsInt, 0))
            {
                q.ConsequenceFilter = needsInt <= 0 ? [] : [new FilterDef { Yes = [new SelectorDef { refActorRequireBuff = true, refActorBuffId = [(uint)needsInt] }] }];
                c = true;
            }
            ImGui.SameLine();
            if (ImGui.SmallButton("x")) remove = q;
            ImGui.SetNextItemWidth(90);
            c |= ImGui.InputFloat("knockback yalms", ref q.KnockbackDistance);
            q.Knockback = q.KnockbackDistance > 0f;
            ImGui.PopID();
        }
        if (remove != null) { m.Consequences.Remove(remove); c = true; }
        if (ImGui.Button("Add a status")) { m.Consequences.Add(new ConsequenceDef { StatusConsequence = 1257 }); c = true; }
        if (m.Extra.Count > 0) ImGui.TextDisabled($"{m.Extra.Count} other Mythic fields are kept as imported.");
        if (c) Store.Save();
    }

    private static bool UInt(string label, ref uint value)
    {
        var asInt = (int)value;
        if (!ImGui.InputInt(label, ref asInt, 0)) return false;
        value = (uint)Math.Max(0, asInt);
        return true;
    }

    private static bool EditPosition(string label, Vec3 value)
    {
        var v = value.ToVector3();
        if (!ImGui.InputFloat3(label, ref v)) return false;
        (value.X, value.Y, value.Z) = (v.X, v.Y, v.Z);
        return true;
    }

    private static bool Names(string label, List<string> names)
    {
        var text = string.Join(" ", names);
        if (!ImGui.InputText(label, ref text, 256)) return false;
        names.Clear();
        names.AddRange(text.Split([' ', ','], StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries));
        return true;
    }

    private static bool Ids(string label, List<uint> ids)
    {
        var text = string.Join(" ", ids);
        if (!ImGui.InputText(label, ref text, 256)) return false;
        ids.Clear();
        foreach (var part in text.Split([' ', ','], StringSplitOptions.RemoveEmptyEntries))
            if (uint.TryParse(part, out var id)) ids.Add(id);
        return true;
    }
}
