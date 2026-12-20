using System;
using System.Collections.Generic;
using AnoMech.Core.Game.Party;
using System.Linq;
using AnoMech;
using AnoMech.Core.Native.Interfaces;
using AnoMech.Core.SimObjects;
using FFXIVClientStructs.FFXIV.Client.Game;

namespace Gauntlet.Sim;

// What each bot does in a fight: its job's own actions at the pace a player presses them. A
// filler loop of global cooldowns, with the job's cooldowns, damage-over-time and burst actions
// used whenever they come back. Each action deals what its tooltip says (the same reading a
// player's damage uses), so a bot's damage is its rotation and not a flat figure.
// Healer bots heal with their job's real spells, through the same code a player's heal goes
// through: a party heal when several are hurt, a single one for whoever is lowest, abilities
// before spells, and damage on the boss when nobody needs them.
// SIMPLIFIED: priority loops at level 100, not optimised openers. Gauges are not tracked; what a
// gauge would pay for is used at about the rate the gauge fills.
public static class BotRotation
{
    private sealed record Plan(string[] Filler, (string Name, float Every)[] Timed);

    private sealed record Heals(string[] Party, string[] Single, (string Name, float Every)[] PartyAbility, (string Name, float Every)[] SingleAbility);

    private static (string, float)[] T(params object[] pairs)
    {
        var list = new List<(string, float)>();
        for (var i = 0; i + 1 < pairs.Length; i += 2) list.Add(((string)pairs[i], Convert.ToSingle(pairs[i + 1])));
        return list.ToArray();
    }

    private static readonly Dictionary<byte, Plan> Plans = new()
    {
        // Tanks (their short mitigation and party mitigation are in the list too).
        [19] = new(["Fast Blade", "Riot Blade", "Royal Authority", "Atonement", "Supplication", "Sepulchre", "Holy Spirit"],
            T("Fight or Flight", 60, "Imperator", 60, "Confiteor", 60, "Blade of Faith", 60, "Blade of Truth", 60, "Blade of Valor", 60, "Blade of Honor", 60,
              "Goring Blade", 60, "Circle of Scorn", 30, "Expiacion", 30, "Intervene", 30, "Holy Sheltron", 25, "Rampart", 90, "Reprisal", 60, "Divine Veil", 90)),
        [21] = new(["Heavy Swing", "Maim", "Storm's Path", "Fell Cleave", "Heavy Swing", "Maim", "Storm's Eye", "Fell Cleave"],
            T("Inner Release", 60, "Primal Rend", 60, "Primal Ruination", 60, "Inner Chaos", 60, "Primal Wrath", 60, "Upheaval", 30, "Onslaught", 30,
              "Bloodwhetting", 25, "Rampart", 90, "Reprisal", 60, "Shake It Off", 90)),
        [32] = new(["Hard Slash", "Syphon Strike", "Souleater", "Bloodspiller"],
            T("Edge of Shadow", 20, "Living Shadow", 120, "Delirium", 60, "Scarlet Delirium", 60, "Comeuppance", 60, "Torcleaver", 60, "Disesteem", 60,
              "Salted Earth", 90, "Salt and Darkness", 90, "Carve and Spit", 60, "Shadowbringer", 60, "The Blackest Night", 25, "Rampart", 90, "Reprisal", 60, "Dark Missionary", 90)),
        [37] = new(["Keen Edge", "Brutal Shell", "Solid Barrel", "Burst Strike"],
            T("No Mercy", 60, "Gnashing Fang", 30, "Jugular Rip", 30, "Savage Claw", 30, "Abdomen Tear", 30, "Wicked Talon", 30, "Eye Gouge", 30, "Double Down", 60,
              "Sonic Break", 60, "Blasting Zone", 30, "Bow Shock", 60, "Reign of Beasts", 120, "Noble Blood", 120, "Lion Heart", 120, "Hypervelocity", 20,
              "Heart of Corundum", 25, "Rampart", 90, "Reprisal", 60, "Heart of Light", 90)),
        // Melee.
        [20] = new(["Dragon Kick", "Twin Snakes", "Demolish", "Leaping Opo", "Rising Raptor", "Pouncing Coeurl"],
            T("Riddle of Fire", 60, "Brotherhood", 120, "Riddle of Wind", 90, "the Forbidden Chakra", 8, "Elixir Burst", 40, "Rising Phoenix", 80, "Phantom Rush", 80,
              "Fire's Reply", 60, "Wind's Reply", 90)),
        [22] = new(["True Thrust", "Spiral Blow", "Chaotic Spring", "Wheeling Thrust", "Drakesbane", "Raiden Thrust", "Lance Barrage", "Heavens' Thrust", "Fang and Claw", "Drakesbane"],
            T("Lance Charge", 60, "Battle Litany", 120, "High Jump", 30, "Mirage Dive", 30, "Geirskogul", 60, "Nastrond", 60, "Stardiver", 60, "Starcross", 60,
              "Dragonfire Dive", 120, "Rise of the Dragon", 120, "Wyrmwind Thrust", 25)),
        [30] = new(["Spinning Edge", "Gust Slash", "Aeolian Edge", "Spinning Edge", "Gust Slash", "Armor Crush"],
            T("Raiton", 20, "Kunai's Bane", 60, "Dokumori", 120, "Bhavacakra", 12, "Dream Within a Dream", 60, "Hyosho Ranryu", 60, "Phantom Kamaitachi", 90,
              "Zesho Meppo", 60, "Tenri Jindo", 120, "Suiton", 60)),
        [34] = new(["Gyofu", "Jinpu", "Gekko", "Gyofu", "Shifu", "Kasha", "Gyofu", "Yukikaze", "Midare Setsugekka"],
            T("Higanbana", 60, "Hissatsu: Shinten", 8, "Ogi Namikiri", 120, "Kaeshi: Namikiri", 120, "Hissatsu: Senei", 60, "Zanshin", 120, "Shoha", 15,
              "Tendo Setsugekka", 60, "Tendo Kaeshi Setsugekka", 60)),
        [39] = new(["Slice", "Waxing Slice", "Infernal Slice", "Gibbet", "Gallows"],
            T("Shadow of Death", 30, "Arcane Circle", 120, "Gluttony", 60, "Soul Slice", 30, "Unveiled Gibbet", 15, "Plentiful Harvest", 120, "Void Reaping", 30,
              "Cross Reaping", 30, "Lemure's Slice", 30, "Communio", 30, "Perfectio", 60, "Sacrificium", 60)),
        [41] = new(["Steel Fangs", "Hunter's Sting", "Flanksting Strike", "Reaving Fangs", "Swiftskin's Sting", "Hindsbane Fang"],
            T("Vicewinder", 40, "Hunter's Coil", 40, "Swiftskin's Coil", 40, "Twinfang Bite", 20, "Twinblood Bite", 20, "Reawaken", 60, "First Generation", 60,
              "Second Generation", 60, "Third Generation", 60, "Fourth Generation", 60, "Ouroboros", 60, "Uncoiled Fury", 30, "Death Rattle", 8)),
        // Ranged.
        [23] = new(["Burst Shot", "Burst Shot", "Refulgent Arrow"],
            T("Stormbite", 45, "Caustic Bite", 45, "Raging Strikes", 120, "Battle Voice", 120, "Radiant Finale", 120, "the Wanderer's Minuet", 120, "Empyreal Arrow", 15,
              "Heartbreak Shot", 15, "Sidewinder", 60, "Apex Arrow", 80, "Blast Arrow", 80, "Pitch Perfect", 9, "Resonant Arrow", 120, "Radiant Encore", 120, "Troubadour", 90)),
        [31] = new(["Heated Split Shot", "Heated Slug Shot", "Heated Clean Shot"],
            T("Drill", 20, "Air Anchor", 40, "Chain Saw", 60, "Excavator", 60, "Full Metal Field", 120, "Wildfire", 120, "Blazing Shot", 9, "Double Check", 15,
              "Checkmate", 15, "Automaton Queen", 40, "Tactician", 90)),
        [38] = new(["Cascade", "Fountain", "Reverse Cascade", "Fountainfall"],
            T("Double Standard Finish", 30, "Quadruple Technical Finish", 120, "Devilment", 120, "Fan Dance", 6, "Fan Dance III", 30, "Fan Dance IV", 60, "Saber Dance", 12,
              "Starfall Dance", 120, "Tillana", 120, "Last Dance", 30, "Finishing Move", 60, "Dance of the Dawn", 120, "Shield Samba", 90)),
        // Casters.
        [25] = new(["Fire III", "Fire IV", "Fire IV", "Fire IV", "Paradox", "Fire IV", "Fire IV", "Fire IV", "Flare Star", "Blizzard III", "Blizzard IV", "Paradox"],
            T("High Thunder", 30, "Xenoglossy", 30, "Despair", 40)),
        [27] = new(["Ruby Rite", "Ruby Rite", "Topaz Rite", "Topaz Rite", "Topaz Rite", "Topaz Rite", "Emerald Rite", "Emerald Rite", "Emerald Rite", "Emerald Rite", "Ruin III"],
            T("Summon Ifrit II", 60, "Summon Titan II", 60, "Summon Garuda II", 60, "Crimson Cyclone", 60, "Crimson Strike", 60, "Mountain Buster", 15, "Slipstream", 60,
              "Summon Solar Bahamut", 120, "Enkindle Solar Bahamut", 120, "Sunflare", 120, "Energy Drain", 60, "Necrotize", 30, "Searing Light", 120, "Searing Flash", 120, "Ruin IV", 60)),
        [35] = new(["Jolt III", "Verthunder III", "Jolt III", "Veraero III", "Verfire", "Verthunder III", "Verstone", "Veraero III"],
            T("Enchanted Riposte", 35, "Enchanted Zwerchhau", 35, "Enchanted Redoublement", 35, "Verholy", 35, "Scorch", 35, "Resolution", 35, "Fleche", 25,
              "Contre Sixte", 35, "Embolden", 120, "Corps-a-corps", 35, "Engagement", 35, "Vice of Thorns", 120, "Grand Impact", 55, "Prefulgence", 110, "Magick Barrier", 120)),
        [42] = new(["Fire in Red", "Aero in Green", "Water in Blue", "Blizzard in Cyan", "Stone in Yellow", "Thunder in Magenta"],
            T("Starry Muse", 120, "Star Prism", 120, "Rainbow Drip", 120, "Mog of the Ages", 60, "Retribution of the Madeen", 120, "Hammer Stamp", 60, "Hammer Brush", 60,
              "Polishing Hammer", 60, "Holy in White", 20, "Comet in Black", 60)),
        // Healers, when nobody needs healing.
        [24] = new(["Glare III"], T("Dia", 30, "Glare IV", 40, "Afflatus Misery", 60)),
        [28] = new(["Broil IV"], T("Biolysis", 30, "Chain Stratagem", 120, "Energy Drain", 20, "Baneful Impaction", 120)),
        [33] = new(["Fall Malefic"], T("Combust III", 30, "Divination", 120, "Oracle", 120, "Lord of Crowns", 60)),
        [40] = new(["Dosis III"], T("Eukrasian Dosis III", 30, "Phlegma III", 40, "Psyche", 60, "Toxikon II", 45)),
    };

    private static readonly Dictionary<byte, Heals> Healing = new()
    {
        [24] = new(["Medica III", "Medica II"], ["Cure II"], T("Assize", 40, "Asylum", 90, "Temperance", 120, "Liturgy of the Bell", 180, "Plenary Indulgence", 60),
            T("Tetragrammaton", 30, "Benediction", 180, "Divine Benison", 30, "Aquaveil", 60)),
        [28] = new(["Concitation", "Succor"], ["Adloquium"], T("Indomitability", 30, "Whispering Dawn", 60, "Fey Blessing", 60, "Sacred Soil", 30, "Expedient", 120),
            T("Lustrate", 8, "Excogitation", 45, "Protraction", 60)),
        [33] = new(["Helios Conjunction", "Aspected Helios"], ["Benefic II"], T("Celestial Opposition", 60, "Collective Unconscious", 60, "Earthly Star", 60, "Macrocosmos", 180),
            T("Essential Dignity", 20, "Celestial Intersection", 30, "Exaltation", 60)),
        [40] = new(["Eukrasian Prognosis II", "Eukrasian Prognosis"], ["Eukrasian Diagnosis"], T("Ixochole", 30, "Kerachole", 30, "Physis II", 60, "Holos", 120, "Panhaima", 120),
            T("Druochole", 8, "Taurochole", 45, "Haima", 120)),
    };

    // What an action's own tooltip doesn't carry: the pet's hits a summon stands for, in one lump.
    private static readonly Dictionary<string, int> Lumps = new(StringComparer.OrdinalIgnoreCase)
    {
        ["Living Shadow"] = 1930, ["Automaton Queen"] = 1995, ["Summon Solar Bahamut"] = 640, ["Summon Bahamut"] = 600, ["Summon Phoenix"] = 600, ["Wildfire"] = 1440,
        // Its patch ticks 50 for 15s on an enemy standing in it.
        ["Salted Earth"] = 250,
    };

    // What a bot's press of this action is worth against the boss: its own potency, or what its pet or
    // ground effect deals over its life.
    internal static int Worth(uint id, byte job) =>
        GauntletCore.Training.BotPotency(id, job) + (Lumps.TryGetValue(Natives.Data.ActionName(id), out var lump) ? lump : 0);

    // ---- Mitigation, kept for when damage is about to land and never burned on cooldown.
    private static readonly Dictionary<byte, (string Name, float Every)[]> PartyMit = new()
    {
        [19] = T("Reprisal", 60, "Divine Veil", 90), [21] = T("Reprisal", 60, "Shake It Off", 90), [32] = T("Reprisal", 60, "Dark Missionary", 90), [37] = T("Reprisal", 60, "Heart of Light", 90),
        [20] = T("Feint", 90), [22] = T("Feint", 90), [30] = T("Feint", 90), [34] = T("Feint", 90), [39] = T("Feint", 90), [41] = T("Feint", 90),
        [23] = T("Troubadour", 90), [31] = T("Tactician", 90), [38] = T("Shield Samba", 90),
        [25] = T("Addle", 90), [27] = T("Addle", 90), [35] = T("Addle", 90, "Magick Barrier", 120), [42] = T("Addle", 90),
        [24] = T("Temperance", 120, "Plenary Indulgence", 60, "Asylum", 90), [28] = T("Sacred Soil", 30, "Expedient", 120, "Fey Illumination", 120),
        [33] = T("Collective Unconscious", 60, "Neutral Sect", 120, "Sun Sign", 120), [40] = T("Kerachole", 30, "Holos", 120, "Panhaima", 120),
    };
    // A tank's own: the short one first, then one of the long ones.
    private static readonly Dictionary<byte, (string Name, float Every)[]> TankMit = new()
    {
        [19] = T("Holy Sheltron", 25, "Rampart", 90, "Guardian", 120, "Bulwark", 90),
        [21] = T("Bloodwhetting", 25, "Rampart", 90, "Damnation", 120, "Thrill of Battle", 90),
        [32] = T("The Blackest Night", 15, "Rampart", 90, "Shadowed Vigil", 120, "Dark Mind", 60),
        [37] = T("Heart of Corundum", 25, "Rampart", 90, "Great Nebula", 120, "Camouflage", 90),
    };
    // What a healer puts on the tank about to be hit.
    private static readonly Dictionary<byte, (string Name, float Every)[]> OnTank = new()
    {
        [24] = T("Aquaveil", 60, "Divine Benison", 30), [28] = T("Protraction", 60, "Excogitation", 45), [33] = T("Exaltation", 60, "Celestial Intersection", 30), [40] = T("Taurochole", 45, "Haima", 120),
    };
    // The spell a barrier healer casts on everyone just before a raidwide.
    private static readonly Dictionary<byte, string[]> Shielding = new() { [28] = ["Concitation", "Succor"], [40] = ["Eukrasian Prognosis II", "Eukrasian Prognosis"] };
    private static readonly HashSet<string> Reserved = new(
        PartyMit.Values.Concat(TankMit.Values).Concat(OnTank.Values).SelectMany(l => l.Select(x => x.Name)), StringComparer.OrdinalIgnoreCase);

    // A logged press the bot leaves out: its mitigation and heals are pressed for what is coming, not when
    // the log's fight needed them, and a button that neither hits nor buffs does nothing against the sim's boss.
    internal static bool LeftOut(uint id, byte job) =>
        Reserved.Contains(Natives.Data.ActionName(id)) || Moves.Contains(Natives.Data.ActionName(id)) || PlayerKit.HasKit(id) && Worth(id, job) == 0 && TrainingBoss.BuffsOf(id).Count == 0;

    // Buttons that move whoever presses them (a dash to the target, a leap back). A bot's place is the
    // strat's: a tank dashing through the boss mid-cast turned Revolting Ruin III onto the party.
    private static readonly HashSet<string> Moves = new(StringComparer.OrdinalIgnoreCase)
    {
        "Onslaught", "Intervene", "Trajectory", "Shadowstride", "Corps-a-corps", "Displacement", "Winged Glide", "Elusive Jump",
        "Thunderclap", "Hissatsu: Gyoten", "Hissatsu: Yaten", "Shukuchi", "Hell's Ingress", "Hell's Egress", "Regress", "Slither",
        "En Avant", "Icarus", "Smudge", "Aetherial Manipulation", "Repelling Shot", "Plunge",
    };

    public static Engine.MechanicRunner? Runner;
    public static Func<int> AggroSeat = () => -1;
    // Hits a fight script deals itself, which the mechanic list does not know of.
    public static Func<float, IEnumerable<(float Lands, Gauntlet.Model.MechanicDef Hit)>>? ExtraUpcoming;

    private static float partyHitIn = float.MaxValue, tankHitIn = float.MaxValue, sinceLook = 1f;
    private static float partyHitSize;
    private static int tankHitSeat = -1;

    // What is about to land, from the fight's own timeline: a hit on the whole party, or on a tank.
    private static void LookAhead(float delta)
    {
        if ((sinceLook += delta) < 0.4f) return;
        sinceLook = 0f;
        partyHitIn = tankHitIn = float.MaxValue;
        partyHitSize = 0f;
        tankHitSeat = -1;
        if (Runner is not { } runner) return;
        foreach (var (lands, m) in runner.Upcoming(6f).Concat(ExtraUpcoming?.Invoke(6f) ?? []))
        {
            var names = m.PlayerNames.Select(n => n.Trim().ToUpperInvariant()).ToList();
            var onTank = names.Count > 0 && names.All(n => n is "MT" or "OT" or "T1" or "T2");
            if (onTank)
            {
                var worth = m.TankDamagePercent > 0f ? m.TankDamagePercent : m.DamagePercent;
                if (worth < 40f || lands >= tankHitIn) continue;
                tankHitIn = lands;
                var holder = AggroSeat();
                tankHitSeat = names[0] switch { "T1" => 0, "T2" => 1, "OT" => holder == 0 ? 1 : 0, _ => holder is 0 or 1 ? holder : 0 };
            }
            else if (names.Count == 0 && m.FacePlayerNames.Count == 0 && m.AoeSize >= 30f && m.Donut <= 0f && m.DamagePercent >= 20f && lands < partyHitIn)
            {
                partyHitIn = lands;
                partyHitSize = m.DamagePercent;
            }
        }
    }

    // One piece of mitigation for what is coming, if this bot has one back. True when it pressed something.
    private static bool Brace(SimWorld world, SimEnemy boss, SimPartyNpc bot, int seat, Seat s, float now)
    {
        var job = bot.ClassJob;
        if (seat == tankHitSeat && tankHitIn is > 0.4f and < 4f && s.BracedTank < 2 && TankMit.TryGetValue(job, out var own) && Ready(job, own, s, now) is { } mine)
        {
            s.BracedTank++;
            Use(world, boss, bot, seat, s, mine, bot.GameObjectId, now);
            return true;
        }
        if (tankHitIn is > 0.4f and < 4f && tankHitSeat >= 0 && s.BracedTank < 1 && OnTank.TryGetValue(job, out var gift) && world.Party.Get(tankHitSeat) is { } tank && tank.IsAlive()
            && Ready(job, gift, s, now) is { } given)
        {
            s.BracedTank++;
            Use(world, boss, bot, seat, s, given, tank.GameObjectId, now);
            return true;
        }
        if (partyHitIn is > 0.4f and < 4.5f && s.BracedParty < 1 && PartyMit.TryGetValue(job, out var shared) && Ready(job, shared, s, now) is { } wide)
        {
            s.BracedParty++;
            var named = Natives.Data.ActionName(wide);
            // Reprisal, Feint and Addle weaken the boss; the rest are cast on the party.
            var onBoss = named is "Reprisal" or "Feint" or "Addle" && boss.Targetable;
            Use(world, boss, bot, seat, s, wide, onBoss ? boss.GameObjectId : bot.GameObjectId, now);
            return true;
        }
        if (tankHitIn > 5.5f) s.BracedTank = 0;
        if (partyHitIn > 5.5f) s.BracedParty = 0;
        return false;
    }

    // ---- Rotations taken from top-ranked logs: each job's casts in order with their times, as
    // one of the best players of that job pressed them in a real kill. A bot presses the same
    // actions at the same pace, pausing whenever the boss can't be hit, and repeats the later
    // part if the fight outlasts the log. Being a real player's casts, the order already respects
    // the job's gauges, charges and cooldowns.
    private static Dictionary<byte, (float At, uint Id)[]>? sequences;

    internal static Dictionary<byte, (float At, uint Id)[]> Sequences()
    {
        if (sequences != null) return sequences;
        sequences = new();
        try
        {
            using var stream = typeof(BotRotation).Assembly.GetManifestResourceStream("GauntletRotations.rotations.json");
            if (stream != null)
            {
                using var doc = System.Text.Json.JsonDocument.Parse(stream);
                foreach (var job in doc.RootElement.EnumerateObject())
                    if (byte.TryParse(job.Name, out var id))
                        sequences[id] = job.Value.EnumerateArray().Select(e => (e[0].GetSingle(), e[1].GetUInt32())).ToArray();
            }
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] bot rotations could not be read: {e.Message}"); }
        return sequences;
    }

    private sealed class Seat
    {
        public float NextGcd, NextWeave;
        public int Step;
        public int BracedTank, BracedParty;
        public float Clock, Shielded = -100f;
        // In battle stance, and whom it faces: sent again now and then, and when its enemy changes.
        public float NextStance, NextAuto;
        public ulong Facing;
        public byte Swing;
        public int Index;
        public readonly Dictionary<string, float> Ready = new(StringComparer.OrdinalIgnoreCase);
        public readonly Dictionary<string, (float Factor, float Until)> Buffs = new();
        public readonly Dictionary<uint, (double PerTick, float Until)> Dots = new();
    }

    private static readonly Seat[] seats = [new(), new(), new(), new(), new(), new(), new(), new()];
    private static readonly Dictionary<(byte Job, string Name), uint> ids = new();
    private static readonly HashSet<string> missing = new();
    private static readonly Dictionary<byte, uint[]> loops = new();
    private static readonly Random rolls = new();
    private static SimEnemy? sponge;
    private static float sinceDots;
    private static float lastClock;

    public static void Reset()
    {
        ExtraUpcoming = null;
        TargetFor = null;
        for (var i = 0; i < 8; i++)
        {
            var s = seats[i];
            s.NextGcd = 2f + i * 0.31f;
            s.NextWeave = s.NextGcd + 0.8f;
            s.Step = 0;
            s.BracedTank = s.BracedParty = 0;
            s.Clock = 0f;
            s.Shielded = -100f;
            s.Index = 0;
            s.NextStance = 0f;
            s.NextAuto = 1f + i * 0.37f;
            s.Facing = 0;
            s.Swing = 0;
            s.Ready.Clear();
            s.Buffs.Clear();
            s.Dots.Clear();
        }
        sponge = null;
        sinceDots = 0f;
        lastClock = 0f;
        partyHitIn = tankHitIn = float.MaxValue;
        tankHitSeat = -1;
        Array.Fill(farSince, -1f);
        warnedFar = false;
    }

    private static readonly Dictionary<uint, float> ranges = new();

    // Whether the bot can reach the boss with this action from where it stands: the action's own
    // range (3y for a melee attack) from the edge of the boss's hitbox, or its radius when it is
    // centred on the user. Out of reach it is not pressed, as the game would refuse it.
    private static readonly float[] farSince = [-1f, -1f, -1f, -1f, -1f, -1f, -1f, -1f];
    private static bool warnedFar;

    private static bool InReach(SimPartyNpc bot, SimEnemy boss, uint action)
    {
        var seat = Array.IndexOf(seats, SeatOf(bot));
        var near = Near(bot, boss, action);
        if (seat < 0) return near;
        if (near) { farSince[seat] = -1f; return true; }
        if (farSince[seat] < 0f) farSince[seat] = lastClock;
        // Kept out of range this long, the fight gives the bot nowhere in range to stand (no plan
        // for it, or a spot set too far out): it attacks from where it is and the log says so.
        if (lastClock - farSince[seat] < 10f) return false;
        if (!warnedFar) { warnedFar = true; AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] bot in seat {seat} has been out of range of the boss for 10s; letting it attack from there."); }
        return true;
    }

    private static Seat? SeatOf(SimPartyNpc bot)
    {
        if (Plugin.Game?.World.Party is not { } party) return null;
        for (var i = 0; i < 8; i++) if (ReferenceEquals(party.Get(i), bot)) return seats[i];
        return null;
    }

    private static bool Near(SimPartyNpc bot, SimEnemy boss, uint action)
    {
        if (!ranges.TryGetValue(action, out var range))
        {
            var row = Natives.Data.Action(action);
            range = row is not { } found ? 25f : !found.CanTargetHostile ? (found.EffectRange > 0 ? found.EffectRange : 100f) : found.Range < 0 ? 3f : found.Range == 0 ? 100f : found.Range;
            ranges[action] = range;
        }
        if (range >= 100f) return true;
        var dx = boss.Position.X - bot.Position.X;
        var dz = boss.Position.Z - bot.Position.Z;
        var reach = range + (boss.Proxy?.HitboxRadius ?? 0f) + 0.5f;
        return dx * dx + dz * dz <= reach * reach;
    }

    // The action of this name the job really has: its own button first, then what a button turns into.
    private static uint Id(byte job, string name)
    {
        if (ids.TryGetValue((job, name), out var known)) return known;
        var named = Natives.Data.Actions().Where(a => !a.IsPvP && a.ClassJobLevel <= 100 && a.Name.Equals(name, StringComparison.OrdinalIgnoreCase)
            && (a.ClassJob == job || Natives.Data.ClassJobCategoryIncludes(a.ClassJobCategory, job))).ToList();
        var pick = named.OrderByDescending(a => a.IsPlayerAction).ThenByDescending(a => a.ClassJob == job).ThenBy(a => a.Id).FirstOrDefault();
        uint found = pick?.Id ?? 0;
        if (found == 0 && missing.Add($"{job}/{name}")) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] bot rotation: job {job} has no action named \"{name}\"; skipped.");
        return ids[(job, name)] = found;
    }

    // Which enemy a bot attacks, where a fight has more than one at once; null = the fight's boss.
    public static Func<SimPartyNpc, SimEnemy?>? TargetFor;

    // Before the pull (a countdown) nobody acts.
    public static float HeldUntil = float.MinValue;
    public static Func<float>? HeldClock;

    public static void Tick(SimWorld world, SimEnemy mainBoss, float phaseSeconds)
    {
        if (HeldClock != null && HeldClock() < HeldUntil)
        {
            lastClock = phaseSeconds;
            Precast(world, mainBoss, phaseSeconds, HeldUntil - HeldClock());
            return;
        }
        var delta = Math.Clamp(phaseSeconds - lastClock, 0f, 1f);
        lastClock = phaseSeconds;
        TickDots(world, delta);
        LookAhead(delta);
        for (var seat = 0; seat < 8; seat++)
        {
            if (world.Party.Get(seat) is not SimPartyNpc bot || !bot.IsAlive() || PartyHealth.IsRaising(seat)) continue;
            var s = seats[seat];
            var job = bot.ClassJob;
            var boss = TargetFor?.Invoke(bot) is { IsActive: true } aimed ? aimed : mainBoss;
            var canHit = boss.Targetable && GauntletCore.Training.HpOf(boss.BNpcBaseId) > 0 && !GauntletCore.Training.Barred(boss.BNpcBaseId, bot);
            Stance(bot, s, boss, canHit, phaseSeconds);
            // A logged rotation, where the job has one (healers heal by need instead).
            if (!Healing.ContainsKey(job) && Sequences().TryGetValue(job, out var logged) && logged.Length > 0)
            {
                if (phaseSeconds >= s.NextWeave) { s.NextWeave = phaseSeconds + 0.7f; if (Brace(world, boss, bot, seat, s, phaseSeconds)) continue; }
                if (!canHit) continue;
                s.Clock += delta;
                if (s.Index >= logged.Length)
                {
                    // Out of log: back to the two-minute mark, where every job's cycle starts over.
                    var restart = Array.FindIndex(logged, e => e.At >= 120f);
                    s.Index = restart < 0 ? 0 : restart;
                    s.Clock = logged[s.Index].At;
                }
                var pressed = 0;
                var leads = Leads(job, logged);
                while (s.Index < logged.Length && logged[s.Index].At - leads[s.Index] <= s.Clock && pressed < 2)
                {
                    var id = logged[s.Index].Id;
                    var lead = leads[s.Index];
                    // Too far to hit (a melee pulled away by a mechanic): the rotation waits where
                    // it is and picks up from the same button once back in range.
                    if (Natives.Data.Action(id) is not null && GauntletCore.Training.BotPotency(id, job) > 0 && !InReach(bot, boss, id))
                    {
                        s.Clock = logged[s.Index].At;
                        break;
                    }
                    s.Index++;
                    if (Natives.Data.Action(id) is null) continue;
                    if (LeftOut(id, job)) continue;
                    Use(world, boss, bot, seat, s, id, boss.GameObjectId, phaseSeconds, lead);
                    pressed++;
                }
                continue;
            }
            if (!Plans.TryGetValue(job, out var plan)) { Fallback(world, boss, bot, seat, phaseSeconds); continue; }

            // Between global cooldowns: one ability that has come back.
            if (phaseSeconds >= s.NextWeave && phaseSeconds < s.NextGcd)
            {
                s.NextWeave = phaseSeconds + 0.75f;
                if (Brace(world, boss, bot, seat, s, phaseSeconds)) continue;
                if (Healing.TryGetValue(job, out var heals) && HealAbility(world, boss, bot, s, heals, phaseSeconds)) continue;
                if (canHit && NextTimed(job, plan, s, phaseSeconds, ability: true) is { } weave && InReach(bot, boss, weave.Id)) Use(world, boss, bot, seat, s, weave.Id, boss.GameObjectId, phaseSeconds);
                continue;
            }
            if (phaseSeconds < s.NextGcd) continue;
            s.NextGcd = phaseSeconds + 2.5f;
            s.NextWeave = phaseSeconds + 0.75f;

            // A barrier on everyone just before a raidwide, from the healers whose job that is.
            if (partyHitIn is > 1.5f and < 4.5f && partyHitSize >= 25f && s.Shielded < partyHitIn - 0.01f + phaseSeconds - 8f && Shielding.TryGetValue(job, out var barriers)
                && barriers.Select(n => Id(job, n)).FirstOrDefault(x => x != 0) is var barrier and not 0)
            {
                s.Shielded = phaseSeconds + partyHitIn;
                Use(world, boss, bot, -1, s, barrier, bot.GameObjectId, phaseSeconds);
                continue;
            }
            if (Healing.TryGetValue(job, out var mending) && HealSpell(world, boss, bot, s, mending, phaseSeconds)) continue;
            if (!canHit) continue;
            if (NextTimed(job, plan, s, phaseSeconds, ability: false) is { } timed && InReach(bot, boss, timed.Id)) { Use(world, boss, bot, seat, s, timed.Id, boss.GameObjectId, phaseSeconds); continue; }
            for (var tries = 0; tries < plan.Filler.Length; tries++)
            {
                var id = Id(job, plan.Filler[s.Step++ % plan.Filler.Length]);
                if (id == 0) continue;
                if (!InReach(bot, boss, id)) break;
                Use(world, boss, bot, seat, s, id, boss.GameObjectId, phaseSeconds);
                break;
            }
        }
    }

    // A bot in a fight has its weapon out, is in combat, has the enemy targeted and auto-attacks it
    // (the swing's animation only: its damage is in the bots' figures already). Without these a
    // party member stands sheathed and its job's actions play without a battle stance.
    private static void Stance(SimPartyNpc bot, Seat s, SimEnemy boss, bool canHit, float now)
    {
        var target = (ulong)boss.GameObjectId;
        if (now >= s.NextStance || s.Facing != target)
        {
            s.NextStance = now + 8f;
            s.Facing = target;
            bot.ActorControl.SetWeaponDrawn(true);
            bot.ActorControl.SetInCombat(true);
            bot.ActorControl.SetTarget(boss.GameObjectId);
        }
        if (!canHit || now < s.NextAuto || bot.MoveDestination != null) return;
        var ranged = bot.ClassJob is 5 or 23 or 31 or 38;
        var reach = (ranged ? 25f : 3f) + (boss.Proxy?.HitboxRadius ?? 0f) + 0.5f;
        var dx = boss.Position.X - bot.Position.X;
        var dz = boss.Position.Z - bot.Position.Z;
        if (dx * dx + dz * dz > reach * reach) return;
        s.NextAuto = now + (ranged ? 3.0f : 2.6f);
        var swing = ranged && bot.ClassJob != 38 ? 8u : 7u;
        bot.Casting.NativeActionEffect(swing, 0.1f, (ushort)swing, (byte)(s.Swing++ % 3), ActionType.Action, 0,
            animationTargetId: boss.GameObjectId, targets: [new ActionEffectTarget(boss.GameObjectId)]);
    }

    // The first cooldown that is back: an ability (for a weave) or a spell or weaponskill (for the global cooldown).
    private static (uint Id, string Name)? NextTimed(byte job, Plan plan, Seat s, float now, bool ability)
    {
        foreach (var (name, every) in plan.Timed)
        {
            if (Reserved.Contains(name) || s.Ready.TryGetValue(name, out var at) && now < at) continue;
            var id = Id(job, name);
            if (id == 0) { s.Ready[name] = float.MaxValue; continue; }
            var isAbility = Natives.Data.Action(id) is not { ActionCategory: 2 or 3 };
            if (isAbility != ability) continue;
            // Mitigation that only helps its user is for whoever the boss is on.
            s.Ready[name] = now + every;
            return (id, name);
        }
        return null;
    }

    private static List<(SimCharacter Member, double Share)> Hurt(SimWorld world)
    {
        var list = new List<(SimCharacter, double)>();
        for (var i = 0; i < 8; i++)
        {
            if (world.Party.Get(i) is not { } member || !member.IsAlive()) continue;
            var (health, max) = PartyHealth.Read(member);
            if (max == 0 || health == 0) continue;
            list.Add((member, (double)health / max));
        }
        return list.OrderBy(m => m.Item2).ToList();
    }

    private static bool HealAbility(SimWorld world, SimEnemy boss, SimPartyNpc bot, Seat s, Heals heals, float now)
    {
        var hurt = Hurt(world);
        if (hurt.Count == 0) return false;
        var many = hurt.Count(m => m.Share < 0.8) >= 3;
        if (many && Ready(bot.ClassJob, heals.PartyAbility.Where(x => !Reserved.Contains(x.Name)).ToArray(), s, now) is { } wide) { Use(world, boss, bot, -1, s, wide, bot.GameObjectId, now); return true; }
        if (hurt[0].Share < 0.75 && Ready(bot.ClassJob, heals.SingleAbility.Where(x => !Reserved.Contains(x.Name)).ToArray(), s, now) is { } one) { Use(world, boss, bot, -1, s, one, hurt[0].Member.GameObjectId, now); return true; }
        return false;
    }

    private static bool HealSpell(SimWorld world, SimEnemy boss, SimPartyNpc bot, Seat s, Heals heals, float now)
    {
        var hurt = Hurt(world);
        if (hurt.Count == 0) return false;
        var job = bot.ClassJob;
        if (hurt.Count(m => m.Share < 0.7) >= 3 && heals.Party.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var wide and not 0)
        {
            Use(world, boss, bot, -1, s, wide, bot.GameObjectId, now);
            return true;
        }
        if (hurt[0].Share < 0.55 && heals.Single.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var one and not 0)
        {
            Use(world, boss, bot, -1, s, one, hurt[0].Member.GameObjectId, now);
            return true;
        }
        return false;
    }

    private static uint? Ready(byte job, (string Name, float Every)[] list, Seat s, float now)
    {
        foreach (var (name, every) in list)
        {
            if (s.Ready.TryGetValue(name, out var at) && now < at) continue;
            var id = Id(job, name);
            if (id == 0) { s.Ready[name] = float.MaxValue; continue; }
            s.Ready[name] = now + every;
            return id;
        }
        return null;
    }

    // One action by a bot: what it heals, shields and buffs (as the same action would for a
    // player), what it deals, and the animation with its numbers.
    private static void Use(SimWorld world, SimEnemy boss, SimPartyNpc bot, int seat, Seat s, uint action, FFXIVClientStructs.FFXIV.Client.Game.Object.GameObjectId target, float now, float? cast = null)
    {
        PartyHealth.Acted(bot);
        List<(SimCharacter Member, uint Amount)> healed = [];
        try { healed = PlayerKit.OnAction(world, boss, action, (ulong)target, bot); } catch (Exception) { }
        try { StatusShow.OnAction(world, boss, action, bot, (ulong)target, false); } catch (Exception) { }
        var training = GauntletCore.Training;
        training.NoteBuffs(action, false);
        foreach (var buff in TrainingBoss.BuffsOf(action))
            if (!buff.Party) s.Buffs[buff.Key] = (buff.Factor, now + buff.Seconds);

        var name = Natives.Data.ActionName(action);
        var potency = training.BotPotency(action, bot.ClassJob);
        if (Lumps.TryGetValue(name, out var lump)) potency += lump;
        var atBoss = (ulong)target == (ulong)boss.GameObjectId && boss.Targetable && training.HpOf(boss.BNpcBaseId) > 0;
        var role = seat >= 0 ? (PartyRole)seat : PartyRole.RegenHealer;
        var scale = GauntletCore.Store.DamagePerPotency * Math.Clamp(GauntletCore.Store.BotDamagePercent, 0f, 1000f) / 100.0 * TrainingBoss.JobFactor(bot.ClassJob)
            * training.PartyDamageFactor * PartyHealth.WeaknessFactor(bot);
        foreach (var (factor, until) in s.Buffs.Values) if (until > now) scale *= factor;
        var (dot, dotSeconds) = training.DotOf(action);
        if (atBoss && dot > 0 && dotSeconds > 0) s.Dots[action] = (dot * scale * 1.12, now + dotSeconds);

        // A spell with a cast time is seen being cast first, and lands when the cast ends.
        var castSeconds = cast ?? CastTime(action);
        if (castSeconds > 0f && bot.MoveDestination == null)
        {
            bot.Casting.NativeCast(action, ActionType.Action, 0f, castSeconds, interruptible: false, rotation: bot.Rotation, position: bot.Position,
                targetId: atBoss ? boss.GameObjectId : target);
            world.Events.Add(castSeconds, () => { if (bot.IsAlive()) Land(); });
        }
        else Land();

        void Land()
        {
            var targets = new List<ActionEffectTarget>();
            var confirmed = new List<(SimCharacter Member, byte Index)>();
            foreach (var (reached, amount) in healed.Take(7))
            {
                if (amount == 0) continue;
                var heal = new ActionEffectEntry(0x04, 0, 0, 0, (byte)(amount >> 16), amount > ushort.MaxValue ? (byte)0x40 : (byte)0, (ushort)amount);
                targets.Add(new ActionEffectTarget(reached.GameObjectId, [heal]));
                confirmed.Add((reached, (byte)(targets.Count - 1)));
            }
            uint dealt = 0;
            if (atBoss && potency > 0)
            {
                var said = TrainingBoss.Tooltip(action);
                var crit = said.Contains("critical direct hit", StringComparison.OrdinalIgnoreCase) || said.Contains("Delivers a critical hit", StringComparison.OrdinalIgnoreCase) || rolls.NextDouble() < 0.22;
                var direct = said.Contains("critical direct hit", StringComparison.OrdinalIgnoreCase) || rolls.NextDouble() < 0.25;
                dealt = (uint)Math.Clamp(potency * scale * (0.95 + rolls.NextDouble() * 0.10) * (crit ? 1.58 : 1.0) * (direct ? 1.25 : 1.0), 1, 9_999_999);
                bot.Face(boss.Position);
                if (GauntletCore.Store.BotHitsAreReal)
                {
                    var kind = TrainingBoss.DamageTypeOf(action);
                    var entry = ActionEffectEntry.Damage(dealt, kind.AttackType, kind.Aspect) with { Param0 = (byte)((crit ? 0x20 : 0) | (direct ? 0x40 : 0)) };
                    // The swing is at the boss; the damage is carried by an unseen stand-in on the same
                    // spot. Seven bots' worth of real hits on the boss's own model made it twitch.
                    var standIn = Sponge(world, boss);
                    if (standIn == null) targets.Add(new ActionEffectTarget(boss.GameObjectId, [entry]));
                    else { targets.Add(new ActionEffectTarget(boss.GameObjectId)); targets.Add(new ActionEffectTarget(standIn.GameObjectId, [entry])); }
                }
            }
            if (targets.Count == 0) targets.Add(new ActionEffectTarget(atBoss ? boss.GameObjectId : bot.GameObjectId));
            var sequence = bot.Casting.NativeActionEffect(action, 0.6f, (ushort)action, 0, ActionType.Action, 0, animationTargetId: atBoss ? boss.GameObjectId : target, targets: targets);
            if (sequence != 0)
                foreach (var (reached, index) in confirmed)
                    reached.Proxy?.ReceiveEffectResult(sequence, index, PartyHealth.Read(reached).Health);
            if (dealt > 0)
            {
                if (boss.BNpcBaseId != training.BossBaseId) training.DamageTo(boss.BNpcBaseId, dealt);
                else if (GauntletCore.Store.BotHitsAreReal) training.BotLanded(sequence, dealt);
                else training.BotDamage(dealt);
            }
    
        }
    }

    // A log's opener spell is cast during the countdown and goes off as the pull starts: a bot whose
    // log opens with one starts it that long before the countdown ends, and its clock starts there.
    private static void Precast(SimWorld world, SimEnemy mainBoss, float now, float untilPull)
    {
        for (var seat = 0; seat < 8; seat++)
        {
            if (world.Party.Get(seat) is not SimPartyNpc bot || !bot.IsAlive()) continue;
            var s = seats[seat];
            var job = bot.ClassJob;
            if (s.Index != 0 || s.Clock != 0f || Healing.ContainsKey(job) || !Sequences().TryGetValue(job, out var logged) || logged.Length == 0) continue;
            var lead = Leads(job, logged)[0];
            if (lead <= 0f || untilPull > lead || LeftOut(logged[0].Id, job)) continue;
            var boss = TargetFor?.Invoke(bot) is { IsActive: true } aimed ? aimed : mainBoss;
            Use(world, boss, bot, seat, s, logged[0].Id, boss.GameObjectId, now, untilPull);
            s.Index = 1;
            s.Clock = logged[0].At - untilPull;
        }
    }

    // How long each logged spell was being cast: a log has when a spell went off, so a bot starts it
    // that much sooner. The base cast, or the time since the press before it where that is shorter (a
    // hastened cast; nothing is pressed while casting, so a weave marks where the cast can have begun
    // at the earliest); a spell that went off soon after the last press was cast instantly (Dualcast,
    // Swiftcast, Acceleration, a proc) and is instant for the bot too.
    private static readonly Dictionary<byte, float[]> leadsByJob = new();

    private static float[] Leads(byte job, (float At, uint Id)[] logged)
    {
        if (leadsByJob.TryGetValue(job, out var known) && known.Length == logged.Length) return known;
        var leads = new float[logged.Length];
        for (var i = 0; i < logged.Length; i++)
        {
            var row = Natives.Data.Action(logged[i].Id);
            if (row is not { ActionCategory: 2 or 3 }) continue;
            var cast = CastTime(logged[i].Id);
            var since = i == 0 ? float.MaxValue : logged[i].At - logged[i - 1].At;
            leads[i] = cast <= 0f ? 0f : since < 1.2f ? 0f : Math.Min(cast, since);
        }
        return leadsByJob[job] = leads;
    }

    private static readonly Dictionary<uint, float> castTimes = new();

    private static float CastTime(uint action)
    {
        if (castTimes.TryGetValue(action, out var known)) return known;
        var row = Natives.Data.Action(action);
        return castTimes[action] = row is { } found && found.IsPlayerAction ? found.CastSeconds : 0f;
    }

    private static void TickDots(SimWorld world, float delta)
    {
        if ((sinceDots += delta) < 3f) return;
        sinceDots = 0f;
        double total = 0;
        for (var seat = 0; seat < seats.Length; seat++)
        {
            var s = seats[seat];
            foreach (var id in s.Dots.Keys.ToList())
            {
                if (s.Dots[id].Until <= lastClock) { s.Dots.Remove(id); continue; }
                total += s.Dots[id].PerTick;
                // Shown as the game's own tick on the boss, credited to the bot, so a meter counts it as theirs.
                if (world.Party.Get(seat) is SimPartyNpc ticker)
                    GauntletCore.Training.ShowBotTick((uint)s.Dots[id].PerTick, (uint)(ulong)ticker.GameObjectId, StatusShow.EnemyStatusOf(id));
            }
        }
        if (total >= 1) GauntletCore.Training.BotDamage(total);
    }

    // A job with no plan (a class below its job, or one added since): its basic combo at the flat figure.
    private static void Fallback(SimWorld world, SimEnemy boss, SimPartyNpc bot, int seat, float now)
    {
        var s = seats[seat];
        if (now < s.NextGcd || !boss.Targetable) return;
        s.NextGcd = now + 2.5f;
        var role = (PartyRole)seat;
        var perSecond = GauntletCore.Store.BotDps * (role.IsTank() ? 0.65 : role.IsDps() ? 1.0 : 0.5) * PartyHealth.WeaknessFactor(bot);
        var amount = (uint)Math.Clamp(perSecond * 2.5 * (0.9 + rolls.NextDouble() * 0.2), 1, 9_999_999);
        PartyHealth.Acted(bot);
        var loop = LoopFor(bot.ClassJob);
        if (loop.Length > 0 && GauntletCore.Training.Hp > 0)
        {
            bot.Face(boss.Position);
            var shown = loop[s.Step++ % loop.Length];
            bot.Casting.NativeActionEffect(shown, 0.6f, (ushort)shown, 0, ActionType.Action, 0,
                animationTargetId: boss.GameObjectId, targets: [new ActionEffectTarget(boss.GameObjectId)]);
        }
        GauntletCore.Training.BotDamage(amount);
    }

    private static SimEnemy? Sponge(SimWorld world, SimEnemy boss)
    {
        if (sponge is not { IsActive: true })
            sponge = world.SpawnEnemy(new EnemySpawnConfig(BNpcBaseId: CustomZone.Instance.DutyInitData.HelperPool.BNpcBaseId, Level: 1,
                EnemyList: EnemyListMode.Never, Visibility: SpawnVisibility.InvisibleHelper));
        if (sponge != null && System.Numerics.Vector3.DistanceSquared(sponge.Position, boss.Position) > 0.25f)
            sponge.SetPosition(new AnoMech.Core.Game.Placement(boss.Position, 0f));
        return sponge;
    }

    private static uint[] LoopFor(byte job)
    {
        if (loops.TryGetValue(job, out var known)) return known;
        var mine = Natives.Data.Actions().Where(a => a.IsPlayerAction && !a.IsPvP && a.ClassJobLevel is > 0 and <= 100
            && a.CanTargetHostile && a.ActionCategory is 2 or 3
            && Natives.Data.ClassJobCategoryIncludes(a.ClassJobCategory, job)).ToList();
        var chain = new List<uint>();
        var opener = mine.Where(a => a.ActionCategory == 3 && a.ComboFrom == 0 && mine.Any(b => b.ComboFrom == a.Id))
            .OrderBy(a => a.ClassJobLevel).FirstOrDefault();
        if (opener != null)
        {
            chain.Add(opener.Id);
            while (chain.Count < 4 && mine.Where(a => a.ComboFrom == chain[^1]).OrderByDescending(a => a.ClassJobLevel).FirstOrDefault() is { } follow)
                chain.Add(follow.Id);
        }
        else if (mine.OrderBy(a => a.ClassJobLevel).FirstOrDefault() is { } any)
            chain.Add(any.Id);
        return loops[job] = chain.ToArray();
    }
}
