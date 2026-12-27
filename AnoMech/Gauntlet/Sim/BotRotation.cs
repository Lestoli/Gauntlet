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

    // What a bot's press of this action is worth against the boss: its own potency, or what its pet or
    // ground effect deals over its life (TrainingBoss.PetHits; a full Wildfire).
    internal static int Worth(uint id, byte job) =>
        GauntletCore.Training.BotPotency(id, job) + (Natives.Data.ActionName(id) is var name && name.Equals("Wildfire", StringComparison.OrdinalIgnoreCase) ? 1440
            : TrainingBoss.PetHits.TryGetValue(name, out var pet) ? (int)pet.Sum(h => h.Potency) : 0);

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
        [32] = T("The Blackest Night", 15, "Rampart", 90, "Shadowed Vigil", 120, "Dark Mind", 60, "Oblation", 60),
        [37] = T("Heart of Corundum", 25, "Rampart", 90, "Great Nebula", 120, "Camouflage", 90),
    };
    private static readonly Dictionary<byte, (string Name, float Every, float Seconds)> Invulnerable = new()
    {
        [19] = ("Hallowed Ground", 420, 10), [21] = ("Holmgang", 240, 10), [32] = ("Living Dead", 300, 10), [37] = ("Superbolide", 360, 10),
    };
    // The short one a tank can give the other instead of itself, on the same recast as its own.
    private static readonly Dictionary<byte, string> Lent = new() { [19] = "Intervention", [21] = "Nascent Flash", [32] = "The Blackest Night", [37] = "Heart of Corundum" };
    private static readonly Dictionary<byte, (string Name, float Every)[]> Personal = new()
    {
        [20] = T("Riddle of Earth", 120), [25] = T("Manaward", 120), [27] = T("Radiant Aegis", 60), [30] = T("Shade Shift", 120),
        [34] = T("Tengentsu", 15), [39] = T("Arcane Crest", 30), [42] = T("Tempera Coat", 120),
    };
    private static readonly (string Name, float Every)[] SecondWind = T("Second Wind", 120);
    // What a healer puts on the tank about to be hit.
    private static readonly Dictionary<byte, (string Name, float Every)[]> OnTank = new()
    {
        [24] = T("Aquaveil", 60, "Divine Benison", 30), [28] = T("Protraction", 60, "Excogitation", 45), [33] = T("Exaltation", 60, "Celestial Intersection", 30), [40] = T("Taurochole", 45, "Haima", 120),
    };
    // The spell a barrier healer casts on everyone just before a raidwide.
    private static readonly Dictionary<byte, string[]> Shielding = new() { [28] = ["Concitation", "Succor"], [40] = ["Eukrasian Prognosis II", "Eukrasian Prognosis"] };
    private static readonly HashSet<string> Reserved = new(
        PartyMit.Values.Concat(TankMit.Values).Concat(OnTank.Values).SelectMany(l => l.Select(x => x.Name)).Concat(Invulnerable.Values.Select(x => x.Name)).Concat(Lent.Values), StringComparer.OrdinalIgnoreCase);

    // A logged press the bot leaves out: its mitigation and heals are pressed for what is coming, not when
    // the log's fight needed them, and a button that neither hits nor buffs does nothing against the sim's boss.
    internal static bool LeftOut(uint id, byte job) =>
        Reserved.Contains(Natives.Data.ActionName(id)) || Moves.Contains(Natives.Data.ActionName(id)) && (crew == null || Worth(id, job) == 0) || PlayerKit.HasKit(id) && Worth(id, job) == 0 && GauntletCore.Training.DotOf(id).Potency == 0 && TrainingBoss.BuffsOf(id).Count == 0;

    // Buttons that move whoever presses them (a dash to the target, a leap back). A bot's place is the
    // strat's: a tank dashing through the boss mid-cast turned Revolting Ruin III onto the party.
    private static readonly HashSet<string> Moves = new(StringComparer.OrdinalIgnoreCase)
    {
        "Onslaught", "Intervene", "Trajectory", "Shadowstride", "Corps-a-corps", "Displacement", "Winged Glide", "Elusive Jump",
        "Thunderclap", "Hissatsu: Gyoten", "Hissatsu: Yaten", "Shukuchi", "Hell's Ingress", "Hell's Egress", "Regress", "Slither",
        "En Avant", "Icarus", "Smudge", "Aetherial Manipulation", "Repelling Shot", "Plunge",
    };

    // Healing practice: the healer bots only attack, and leave the party to the person healing.
    public static bool HealersHold;
    public static Engine.MechanicRunner? Runner;
    public static Func<int> AggroSeat = () => -1;
    // Hits a fight script deals itself, which the mechanic list does not know of.
    public static Func<float, IEnumerable<(float Lands, Gauntlet.Model.MechanicDef Hit)>>? ExtraUpcoming;

    private static float partyHitIn = float.MaxValue, tankHitIn = float.MaxValue, sinceLook = 1f;
    private static double partyHit, partyHitSum;
    private static bool? partyHitMagic;
    private static bool partyHitOnSome;
    private static readonly double[] tankHit = new double[2];
    private static readonly bool?[] tankHitMagic = new bool?[2];
    private static int tankHitSeat = -1;
    // The same for each tank's own hit: a shared buster, or one on each, has both of them brace.
    private static readonly float[] tankIn = [float.MaxValue, float.MaxValue];
    // One coming for somebody who is no tank (a black hole's line), by seat.
    private static readonly float[] soloIn = Enumerable.Repeat(float.MaxValue, 8).ToArray();
    private static readonly double[] soloHit = new double[8];

    // What is about to land, from the fight's own timeline: a hit on the whole party, or on a tank.
    private static void LookAhead(float delta)
    {
        if ((sinceLook += delta) < 0.4f)
        {
            for (var seat = 0; seat < 2; seat++) if (tankIn[seat] < 100f) tankIn[seat] -= delta;
            return;
        }
        sinceLook = 0f;
        partyHitIn = tankHitIn = float.MaxValue;
        partyHit = 0;
        tankHitSeat = -1;
        Array.Fill(tankIn, float.MaxValue);
        Array.Fill(soloIn, float.MaxValue);
        partyHitSum = 0;
        var everyone = new List<(float Lands, double Hit)>();
        if (Runner is not { } runner) return;
        foreach (var (lands, m) in runner.Upcoming(6f).Concat(ExtraUpcoming?.Invoke(6f) ?? []))
        {
            var names = m.PlayerNames.Select(n => n.Trim().ToUpperInvariant()).ToList();
            var onTank = names.Count > 0 && names.All(n => n is "MT" or "OT" or "T1" or "T2");
            if (onTank)
            {
                var worth = m.TankDamagePercent > 0f ? m.TankDamagePercent : m.DamagePercent;
                var points = m.BaseDamage > 0 ? m.BaseDamage : JobStats.Base(worth, true);
                if (points < 270_000) continue;
                var holder = AggroSeat() == 1 ? 1 : 0;
                foreach (var name in names)
                {
                    var seat = name switch { "T1" => 0, "T2" => 1, "OT" => 1 - holder, _ => holder };
                    if (lands < tankIn[seat]) (tankIn[seat], tankHit[seat], tankHitMagic[seat]) = (lands, points, m.Magic);
                    if (lands < tankHitIn) (tankHitIn, tankHitSeat) = (lands, seat);
                }
            }
            else if (names.Count == 1 && (m.BaseDamage > 0 || m.DamagePercent >= 20f) && Array.IndexOf(SoloSeats, names[0]) is >= 2 and var solo)
            {
                if (lands < soloIn[solo]) (soloIn[solo], soloHit[solo]) = (lands, m.BaseDamage > 0 ? m.BaseDamage : JobStats.Base(m.DamagePercent, false));
            }
            else if (names.Count == 0 && m.FacePlayerNames.Count == 0 && m.AoeSize >= 30f && m.Donut <= 0f && (m.DamagePercent >= 20f || m.BaseDamage >= 50_000) && lands < partyHitIn)
            {
                partyHitIn = lands;
                partyHit = m.BaseDamage > 0 ? m.BaseDamage : JobStats.Base(m.DamagePercent, false);
                partyHitMagic = m.Magic;
                partyHitOnSome = m.OnSome;
            }
            if (names.Count == 0 && m.FacePlayerNames.Count == 0 && m.AoeSize >= 30f && m.Donut <= 0f && (m.DamagePercent >= 20f || m.BaseDamage >= 50_000))
                everyone.Add((lands, m.BaseDamage > 0 ? m.BaseDamage : JobStats.Base(m.DamagePercent, false)));
        }
        // What they need the health for: the next one and any right behind it, before there is time to heal in between.
        partyHitSum = everyone.Where(h => h.Lands >= partyHitIn && h.Lands < partyHitIn + 2f).Sum(h => h.Hit);
    }

    // ---- The plan for every tank buster the fight still has (TankPlan), worked out off the game's thread.
    private static List<TankPlan.Press> presses = [];
    private static System.Threading.Tasks.Task<TankPlan.Result>? planning;
    private static float planningFrom;
    private static bool planned;
    private static System.Threading.Tasks.Task<PartyPlan.Result>? sharing;
    private static List<PartyPlan.Hit>? partyHits;
    private static bool shared;             // the party's cooldowns are planned too

    // What a party cooldown does where its tooltip isn't read as one: the ones that weaken the boss.
    private static readonly Dictionary<string, (float Magic, float Physical, float Seconds)> Weakens = new(StringComparer.OrdinalIgnoreCase)
        { ["Reprisal"] = (0.9f, 0.9f, 15f), ["Feint"] = (0.95f, 0.9f, 15f), ["Addle"] = (0.9f, 0.95f, 15f) };

    // Once the tanks' plan is in: the party's cooldowns over every hit on the party still to come.
    private static void PlanParty(SimWorld world, float now)
    {
        if (partyHits is not { Count: > 0 } hits) return;
        var input = new PartyPlan.Input { Hits = hits.Select(h => h with { In = h.In + planningFrom - now }).Where(h => h.In > 0.3f).ToList() };
        var least = double.MaxValue;
        for (var seat = 2; seat < 8; seat++)
            if (world.Party.Get(seat) is { } one && one.IsAlive() && PartyHealth.Read(one).Item2 is > 0 and var full) least = Math.Min(least, full);
        for (var seat = 0; seat < 8; seat++)
        {
            if (world.Party.Get(seat) is not { } member || !member.IsAlive()) continue;
            if (member is not SimPartyNpc bot || HealersHold && seat is 2 or 3 || !PartyMit.TryGetValue(bot.ClassJob, out var list)) continue;
            foreach (var (name, every) in list)
            {
                var id = Id(bot.ClassJob, name);
                if (id == 0) continue;
                var ready = seats[seat].Ready.TryGetValue(name, out var at) ? at - now : -1e6f;
                if (Weakens.TryGetValue(name, out var cut)) input.Buttons.Add(new(seat, name, name, id, every, cut.Seconds, cut.Magic, cut.Physical, 0, ready));
                else if (PlayerKit.Value(id, bot, least < double.MaxValue ? least : 0, 0) is { } worth)
                    input.Buttons.Add(new(seat, name, name is "Troubadour" or "Tactician" or "Shield Samba" ? "ranged" : name, id, every, worth.Seconds, worth.Magic, worth.Physical, worth.Shield * 0.95, ready));
            }
            if (Shielding.TryGetValue(bot.ClassJob, out var spells) && spells.Select(n => Id(bot.ClassJob, n)).FirstOrDefault(x => x != 0) is var spell and not 0
                && PlayerKit.Value(spell, bot, 0, 0) is { } barrier) input.Barrier = Math.Max(input.Barrier, barrier.Shield * 0.9);
        }
        if (least < double.MaxValue) input.Health = least;
        // One meant for a buster goes a little sooner where it can cover a hit on the party just before as well.
        foreach (var press in presses.Where(p => !p.Done && PartyMit.Values.Any(l => l.Any(x => x.Name == p.Button.Name))).ToList())
        {
            var at = press.At - now;
            var sooner = input.Hits.Where(h => h.Everyone && h.In < at + 0.3f && h.In - 2.5f > at - (press.Button.Seconds - 8f)).Select(h => h.In - 2.5f).DefaultIfEmpty(at).Min();
            if (sooner < at && sooner > 0.3f && !(seats[press.Seat].Ready.TryGetValue(press.Button.Name, out var back) && back - now > sooner)
                && !presses.Any(p => p != press && p.Seat == press.Seat && p.Button.Name == press.Button.Name && p.At < press.At && p.At - now + press.Button.Recast > sooner)) press.At = now + sooner;
        }
        foreach (var press in presses) if (!press.Done && PartyMit.Values.Any(l => l.Any(x => x.Name == press.Button.Name))) input.Taken.Add((press.Seat, press.Button.Name, press.At - now));
        sharingFrom = now;
        sharing = System.Threading.Tasks.Task.Run(() => PartyPlan.Solve(input));
        if (PlanAtOnce) ((IAsyncResult)sharing).AsyncWaitHandle.WaitOne();
    }

    private static float sharingFrom;
    // Played faster than real time (the harness): the plan is waited for, as it would be there by then in the game.
    public static bool PlanAtOnce;

    public static void PlanTanks(SimWorld world, List<TankPlan.Hit> hits, List<float> raids, List<PartyPlan.Hit>? party = null)
    {
        if (crew != null) return;
        var now = lastClock;
        partyHits = party;
        sharing = null;
        var input = new TankPlan.Input { Raids = raids };
        var healers = 0;
        for (var seat = 0; seat < 4; seat++)
        {
            if (world.Party.Get(seat) is not { } member) continue;
            var max = seat < 2 ? JobStats.MaxHealth(JobStats.JobOf(member)) : 325_133;
            if (seat < 2) input.Health[seat] = max;
            else if (member.IsAlive() && !(HealersHold && member is SimPartyNpc)) healers++;
            if (member is not SimPartyNpc bot || !bot.IsAlive())
            {
                // Somebody else's tank: they are taken to bring about as much of their own.
                if (seat < 2) for (var i = 0; i < hits.Count; i++) if (hits[i].Seat == seat) hits[i] = hits[i] with { Points = hits[i].Points * 0.4 };
                continue;
            }
            var job = bot.ClassJob;
            var s = seats[seat];
            TankPlan.Button? Make(string name, string slot, float every, bool always = false, float seconds = 0f)
            {
                var id = Id(job, name);
                if (id == 0 || PlayerKit.Value(id, bot, max) is not { } worth && !always) return null;
                worth = PlayerKit.Value(id, bot, max) ?? (1f, 1f, 1f, seconds, 0, false);
                var ready = s.Ready.TryGetValue(name, out var at) ? at - now : -1e6f;
                var end = s.Ends.TryGetValue(name, out var until) ? until - now : -1e6f;
                if (input.State.TryGetValue((seat, slot), out var had)) (ready, end) = (MathF.Max(ready, had.Ready), MathF.Max(end, had.End));
                input.State[(seat, slot)] = (ready, end);
                return new TankPlan.Button(seat, name, slot, id, every, seconds > 0f ? seconds : worth.Seconds, worth.Magic, worth.Physical, worth.Extra, worth.Shield, worth.PerHit);
            }
            if (seat < 2)
            {
                if (!TankMit.TryGetValue(job, out var own)) continue;
                for (var i = 0; i < own.Length; i++)
                    if (Make(own[i].Name, i == 0 ? "Short" : own[i].Name, own[i].Every) is { } button) input.Own[seat].Add(button);
                input.Gift[seat] = Make(Lent[job], "Short", own[0].Every);
                input.Reprisal[seat] = Make("Reprisal", "Reprisal", 60, always: true, seconds: 15f) is { } weaken ? weaken with { Magic = 0.9f, Physical = 0.9f } : null;
                var (never, every, lasts) = Invulnerable[job];
                input.Invulnerable[seat] = Make(never, never, every, always: true, seconds: lasts);
            }
            else if (!HealersHold)
            {
                if (OnTank.TryGetValue(job, out var gifts))
                    foreach (var (name, every) in gifts) if (Make(name, name, every) is { } button) input.Healers.Add(button);
                if (job is 28 or 40 && Make(job == 28 ? "Sacred Soil" : "Kerachole", job == 28 ? "Sacred Soil" : "Kerachole", 30) is { } ground) input.Healers.Add(ground);
            }
        }
        input.Hits = hits;
        input.HealPerSecond = 12_500 * healers;
        planningFrom = now;
        planning = System.Threading.Tasks.Task.Run(() => TankPlan.Solve(input));
        if (PlanAtOnce) ((IAsyncResult)planning).AsyncWaitHandle.WaitOne();
    }

    private static void TakePlan(SimWorld world, float now)
    {
        if (sharing is { IsCompleted: true } met)
        {
            sharing = null;
            if (met.IsFaulted) AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] party plan failed: {met.Exception?.GetBaseException()}");
            else
            {
                foreach (var press in met.Result.Presses) press.At += sharingFrom;
                presses = presses.Where(p => !p.Done).Concat(met.Result.Presses).OrderBy(p => p.At).ToList();
                shared = true;
                AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] party plan: {string.Join("; ", met.Result.Notes)}");
            }
        }
        if (planning is not { IsCompleted: true } done) return;
        planning = null;
        if (done.IsFaulted) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] tank plan failed: {done.Exception?.GetBaseException()}"); return; }
        presses = done.Result.Presses;
        foreach (var press in presses) press.At += planningFrom;
        planned = true;
        shared = false;
        PlanParty(world, now);
        AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] tank plan (leaves {done.Result.Lowest:P0} at worst): {string.Join("; ", done.Result.Notes)}");
    }

    // What the plan has this bot press now. True when it pressed something.
    private static bool PressPlanned(SimWorld world, SimEnemy boss, SimPartyNpc bot, int seat, Seat s, float now)
    {
        if (now < s.NextPress) return false;
        foreach (var press in presses)
        {
            if (press.At > now) break;
            if (press.Done || press.Seat != seat) continue;
            press.Done = true;
            var b = press.Button;
            if (now > press.At + 3f || s.Ready.TryGetValue(b.Name, out var at) && now < at || world.Party.Get(press.Target) is not { } target || !target.IsAlive()) continue;
            Spent(s, bot.ClassJob, b.Name, now, b.Recast, b.Seconds, b.Slot == "Short");
            s.NextPress = now + 0.6f;
            var on = Weakens.ContainsKey(b.Name) && Up(boss) ? boss.GameObjectId : b.Name == "Reprisal" ? boss.GameObjectId : b.Name is "Sacred Soil" or "Kerachole" ? bot.GameObjectId : target.GameObjectId;
            Use(world, boss, bot, seat < 2 ? seat : -1, s, b.Id, on, now, 0f);
            return true;
        }
        return false;
    }

    private static void Spent(Seat s, byte job, string name, float now, float every, float seconds, bool shared)
    {
        s.Ready[name] = now + every;
        s.Ends[name] = now + seconds;
        // A tank's own short one and the one it lends come back together.
        if (!shared || !TankMit.TryGetValue(job, out var own)) return;
        s.Ready[own[0].Name] = s.Ready[Lent[job]] = now + every;
    }

    // Something the plan counted on has gone on another hit: the rest is to be worked out again.
    public static bool OffPlan;

    // Meant for a buster it would not be back for.
    private static bool Kept(int seat, string name, float every, float now)
        => presses.Any(p => !p.Done && p.Seat == seat && p.At > now && p.At < now + every && p.Button.Name.Equals(name, StringComparison.OrdinalIgnoreCase));

    // One piece of mitigation for what is coming, if this bot has one back. True when it pressed something.
    private static bool Brace(SimWorld world, SimEnemy boss, SimPartyNpc bot, int seat, Seat s, float now)
    {
        var job = bot.ClassJob;
        if (HealersHold && Healing.ContainsKey(job)) return false;
        // The plan falling short (somebody died, a person did not do their part): whatever is left that saves them.
        var desperate = seat is 0 or 1 && tankIn[seat] is > 0.1f and < 1.4f && PartyHealth.Lethal(world, seat, tankHit[seat], tankHitMagic[seat]);
        // What is still to be pressed for it by plan comes first; and of the rest, what is not meant for a later one.
        if (desperate && tankIn[seat] > 0.85f && presses.Any(p => !p.Done && p.Target == seat && p.At > now - 0.7f && p.At <= now + tankIn[seat] - 0.5f)) desperate = false;
        if (desperate && TankMit.TryGetValue(job, out var anything)
            && (Ready(job, anything.Where(x => !Kept(seat, x.Name, x.Every, now)).ToArray(), s, now) ?? Ready(job, anything, s, now)) is { } last)
        {
            Use(world, boss, bot, seat, s, last, bot.GameObjectId, now);
            OffPlan = true;
            if (tankIn[seat] > 0.75f || !PartyHealth.Lethal(world, seat, tankHit[seat], tankHitMagic[seat])) return true;
        }
        if (desperate && tankIn[seat] < 0.9f && Invulnerable.TryGetValue(job, out var never) && Ready(job, [(never.Name, never.Every)], s, now) is { } saved)
        {
            Use(world, boss, bot, seat, s, saved, bot.GameObjectId, now);
            OffPlan = true;
            return true;
        }
        if (!planned && seat is 0 or 1 && tankIn[seat] is > 0.4f and < 4f && s.BracedTank < 4 && TankMit.TryGetValue(job, out var own)
            && PartyHealth.Threat(world, tankHit[seat], tankHitMagic[seat], seat) > 0.55 && Ready(job, own, s, now) is { } mine)
        {
            s.BracedTank++;
            Use(world, boss, bot, seat, s, mine, bot.GameObjectId, now);
            return true;
        }
        if (tankHitIn > 0.4f && tankHitIn < (planned ? 1.5f : 4f) && tankHitSeat >= 0 && (!planned || PartyHealth.Lethal(world, tankHitSeat, tankHit[tankHitSeat], tankHitMagic[tankHitSeat])) && s.BracedTank < 2 && OnTank.TryGetValue(job, out var gift) && world.Party.Get(tankHitSeat) is { } tank && tank.IsAlive()
            && PartyHealth.Threat(world, tankHit[tankHitSeat], tankHitMagic[tankHitSeat], tankHitSeat) > 0.55
            && Ready(job, gift.Where(x => !Kept(seat, x.Name, x.Every, now)).ToArray(), s, now) is { } given)
        {
            s.BracedTank++;
            Use(world, boss, bot, seat, s, given, tank.GameObjectId, now);
            return true;
        }
        // A damage dealer's own, for a hit that takes most of them.
        if (seat >= 4 && partyHitIn is > 0.4f and < 2.2f && Personal.TryGetValue(job, out var self) && PartyHealth.Threat(world, partyHit, partyHitMagic, seat) > 0.72 && Ready(job, self, s, now) is { } selfish)
        {
            Use(world, boss, bot, seat, s, selfish, bot.GameObjectId, now);
            return true;
        }
        if (seat >= 4 && job is 20 or 22 or 23 or 30 or 31 or 34 or 38 or 39 or 41 && PartyHealth.Read(bot) is var (left, all) && left < all * 0.5 && Ready(job, SecondWind, s, now) is { } wind)
        {
            Use(world, boss, bot, seat, s, wind, bot.GameObjectId, now);
            return true;
        }
        // (planned ahead: only where the plan has fallen short and somebody would die)
        if (partyHitIn > 0.4f && partyHitIn < (shared ? 1.3f : 4.5f) && s.BracedParty < 3 && PartyMit.TryGetValue(job, out var wideOnes)
            // Only as much as the hit calls for, so that there is some left for the next one.
            && PartyHealth.Threat(world, partyHit, partyHitMagic) > (shared ? 0.97 : partyHitOnSome ? 0.88 : 0.72)
            && Ready(job, wideOnes.Where(x => !PlayerKit.Running(world, bot, x.Name) && !Kept(seat, x.Name, x.Every, now)).ToArray(), s, now) is { } wide)
        {
            s.BracedParty++;
            var named = Natives.Data.ActionName(wide);
            // Reprisal, Feint and Addle weaken the boss; the rest are cast on the party.
            var onBoss = named is "Reprisal" or "Feint" or "Addle" && Up(boss);
            Use(world, boss, bot, seat, s, wide, onBoss ? boss.GameObjectId : bot.GameObjectId, now);
            return true;
        }
        if ((seat is 0 or 1 ? tankIn[seat] : tankHitIn) > 5.5f) s.BracedTank = 0;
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
            Read("rotations", sequences);
            Read("healers", healerDamage);
        }
        catch (Exception e) { AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] bot rotations could not be read: {e.Message}"); }
        return sequences;
    }

    // The healers played for damage alone (tools/healer_dps.py): the job damage test's only.
    private static readonly Dictionary<byte, (float At, uint Id)[]> healerDamage = new();

    private static void Read(string name, Dictionary<byte, (float At, uint Id)[]> into)
    {
        using var stream = typeof(BotRotation).Assembly.GetManifestResourceStream($"GauntletRotations.{name}.json");
        if (stream == null) return;
        using var doc = System.Text.Json.JsonDocument.Parse(stream);
        foreach (var job in doc.RootElement.EnumerateObject())
            if (byte.TryParse(job.Name, out var id))
            {
                // A press whose strength was up to a gauge (Pitch Perfect, Apex Arrow, Six-sided Star) has the potency it was made with.
                foreach (var (e, i) in job.Value.EnumerateArray().Select((e, i) => (e, i))) if (e.GetArrayLength() > 2) gauged[(into == healerDamage, id, i)] = e[2].GetInt32();
                into[id] = job.Value.EnumerateArray().Select(e => (e[0].GetSingle(), e[1].GetUInt32())).ToArray();
            }
    }

    private static readonly Dictionary<(bool Healer, byte Job, int Index), int> gauged = new();
    private static int gaugedNow;

    // The timed rotation this bot plays, if it plays one: healers in a fight heal by need instead.
    private static (float At, uint Id)[]? Logged(byte job)
    {
        var all = Sequences();
        if (Healing.ContainsKey(job)) return crew != null && healerDamage.TryGetValue(job, out var damage) ? damage : null;
        return all.TryGetValue(job, out var logged) && logged.Length > 0 ? logged : null;
    }

    // ---- Bots outside the party (the job damage test), in place of its eight seats.
    private static IReadOnlyList<SimPartyNpc>? crew;

    public static void SetCrew(IReadOnlyList<SimPartyNpc> bots)
    {
        crew = bots;
        foreach (var s in seats) s.Pull(0);
    }

    private static int SeatCount => crew?.Count ?? 8;

    private static SimPartyNpc? BotAt(SimWorld world, int seat)
    {
        while (seats.Count <= seat) { seats.Add(new Seat()); seats[^1].Pull(0); }
        return crew != null ? crew[seat] : world.Party.Get(seat) as SimPartyNpc;
    }

    private sealed class Seat
    {
        // As it stands before a pull.
        public void Pull(int seat)
        {
            NextGcd = 2f + seat * 0.31f;
            NextWeave = NextGcd + 0.8f;
            Step = 0;
            BracedTank = BracedParty = 0;
            Clock = 0f;
            Shielded = -100f;
            Index = 0;
            NextStance = 0f;
            NextPress = 0f;
            NextAuto = 1f + seat * 0.37f;
            Facing = 0;
            Swing = 0;
            FarSince = -1f;
            Sure = default;
            Bunshin = Kazematoi = Battery = Element = 0;
            Tripled = Kassatsu = Meisui = DivineMight = false;
            Requiescat = Overheated = 0;
            Wildfire = default;
            Pets.Clear();
            Coda.Clear();
            SwiftUntil = -1f;
            Ready.Clear();
            Ends.Clear();
            Buffs.Clear();
            Dots.Clear();
        }

        public float FarSince = -1f;
        // What its own buttons have set up for the next ones, as a player's do.
        public (int Stacks, float Until, bool Direct, string By) Sure;
        public int Bunshin, Kazematoi, Battery, Element;
        public bool Tripled, Kassatsu, Meisui, DivineMight;
        public int Requiescat, Overheated;
        public float OverheatedUntil;
        // Weaponskills landed while Wildfire burns, and what its pet has yet to do.
        public (float Until, int Count) Wildfire;
        public readonly List<(float At, double Potency, string Name)> Pets = [];
        public readonly HashSet<string> Coda = [];
        // Swings come sooner until then (Riddle of Wind, Army's Paeon).
        public float Swift = 1f, SwiftUntil = -1f;
        public float NextGcd, NextWeave;
        public int Step;
        public int BracedTank, BracedParty;
        public float Clock, Shielded = -100f;
        // In battle stance, and whom it faces: sent again now and then, and when its enemy changes.
        public float NextStance, NextAuto;
        public ulong Facing;
        public float NextPress;
        // When what it pressed runs out.
        public readonly Dictionary<string, float> Ends = new(StringComparer.OrdinalIgnoreCase);
        public byte Swing;
        public int Index;
        public readonly Dictionary<string, float> Ready = new(StringComparer.OrdinalIgnoreCase);
        public readonly Dictionary<string, (float Factor, float Until)> Buffs = new();
        public readonly Dictionary<uint, (double PerTick, float Until)> Dots = new();
    }

    private static readonly List<Seat> seats = [new(), new(), new(), new(), new(), new(), new(), new()];
    private static readonly Dictionary<(byte Job, string Name), uint> ids = new();
    private static readonly HashSet<string> missing = new();
    private static readonly Dictionary<byte, uint[]> loops = new();
    private static readonly Random rolls = new();
    private static SimEnemy? sponge;
    private static float sinceDots;
    private static float lastClock;

    public static void Reset()
    {
        facingHeld = float.MinValue;
        HealersHold = false;
        ExtraUpcoming = null;
        TargetFor = null;
        Hold = null;
        presses = [];
        planning = null;
        planned = false;
        sharing = null; shared = false; partyHits = null;
        // The job test's bots and countdown go with its run.
        if (crew != null) { crew = null; HeldClock = null; HeldUntil = float.MinValue; }
        for (var i = 0; i < seats.Count; i++) seats[i].Pull(i);
        sponge = null;
        sinceDots = 0f;
        lastClock = 0f;
        partyHitIn = tankHitIn = float.MaxValue;
        tankHitSeat = -1;
        Array.Fill(tankIn, float.MaxValue);
        warnedFar = false;
    }

    private static readonly Dictionary<uint, float> ranges = new();

    // Whether the bot can reach the boss with this action from where it stands: the action's own
    // range (3y for a melee attack) from the edge of the boss's hitbox, or its radius when it is
    // centred on the user. Out of reach it is not pressed, as the game would refuse it.
    private static bool warnedFar;

    private static bool InReach(SimPartyNpc bot, SimEnemy boss, uint action)
    {
        // In the job test everyone stands where their job plays from; a short-ranged button in a long-ranged
        // rotation (Phlegma, a red mage's swordplay) is pressed from there too.
        if (crew != null) return true;
        var near = Near(bot, boss, action);
        if (SeatOf(bot) is not { } s) return near;
        if (near) { s.FarSince = -1f; return true; }
        if (s.FarSince < 0f) s.FarSince = lastClock;
        // Kept out of range this long, the fight gives the bot nowhere in range to stand (no plan
        // for it, or a spot set too far out): it attacks from where it is and the log says so.
        if (lastClock - s.FarSince < 10f) return false;
        if (!warnedFar) { warnedFar = true; AnoMech.Core.DiagnosticLog.Info($"[Gauntlet] bot in seat {seats.IndexOf(s)} has been out of range of the boss for 10s; letting it attack from there."); }
        return true;
    }

    private static Seat? SeatOf(SimPartyNpc bot)
    {
        if (Plugin.Game?.World.Party is not { } party) return null;
        for (var i = 0; i < SeatCount; i++) if (ReferenceEquals(crew != null ? crew[i] : party.Get(i), bot)) return seats[i];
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

    // Bots that leave their enemy be for now (two bosses to be finished together, theirs well ahead of the other); null = nobody.
    public static Func<SimPartyNpc, bool>? Hold;

    // Turned for a gaze: they keep attacking, but don't turn back to the boss until it is over.
    private static float facingHeld = float.MinValue;
    public static void HoldFacing(float seconds) => facingHeld = lastClock + seconds;

    // Before the pull (a countdown) nobody acts.
    public static float HeldUntil = float.MinValue;
    public static Func<float>? HeldClock;

    // There to be hit. (The last boss may have gone, with the party healing up for the next.)
    private static bool Up(SimEnemy boss) => boss is { IsActive: true, Targetable: true };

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
        if (crew == null) TakePlan(world, phaseSeconds);
        for (var seat = 0; seat < SeatCount; seat++)
        {
            if (BotAt(world, seat) is not { } bot || !bot.IsAlive() || crew == null && PartyHealth.IsRaising(seat)) continue;
            var s = seats[seat];
            var job = bot.ClassJob;
            var boss = TargetFor?.Invoke(bot) is { IsActive: true } aimed ? aimed : mainBoss;
            Pets(world, boss, bot, s, phaseSeconds);
            var canHit = Up(boss) && GauntletCore.Training.HpOf(boss.BNpcBaseId) > 0 && !GauntletCore.Training.Barred(boss.BNpcBaseId, bot) && Hold?.Invoke(bot) != true;
            if (boss.IsActive) Stance(world, bot, s, boss, canHit, phaseSeconds);
            if (crew == null) PressPlanned(world, boss, bot, seat, s, phaseSeconds);
            // A logged rotation, where the job has one (healers heal by need instead).
            if (Logged(job) is { } logged)
            {
                if (crew == null && phaseSeconds >= s.NextWeave) { s.NextWeave = phaseSeconds + (seat is 0 or 1 && tankIn[seat] < 1.6f ? 0.2f : 0.7f); if (Brace(world, boss, bot, seat, s, phaseSeconds)) continue; }
                if (!canHit) continue;
                s.Clock += delta;
                // Two minutes past the two-minute mark every job's cycle starts over: back there, before the
                // log's next burst has begun (carrying on into it played one burst straight after another).
                var restart = Array.FindIndex(logged, e => e.At >= 120f);
                if (s.Index >= logged.Length || restart > 0 && s.Index > restart && logged[s.Index].At >= logged[restart].At + 120f)
                {
                    var ran = s.Index < logged.Length && restart > 0 ? logged[restart].At + 120f : s.Clock;
                    s.Index = Math.Max(0, restart);
                    s.Clock = logged[s.Index].At + s.Clock - ran;
                    if (s.Clock < logged[s.Index].At - 2.5f) s.Clock = logged[s.Index].At - 2.5f;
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
                    gaugedNow = gauged.GetValueOrDefault((logged == healerDamage.GetValueOrDefault(job), job, s.Index - 1));
                    Use(world, boss, bot, seat, s, id, boss.GameObjectId, phaseSeconds, lead);
                    gaugedNow = 0;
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
                if (!HealersHold && Healing.TryGetValue(job, out var heals) && HealAbility(world, boss, bot, s, heals, phaseSeconds)) continue;
                if (canHit && NextTimed(job, plan, s, phaseSeconds, ability: true) is { } weave && InReach(bot, boss, weave.Id)) Use(world, boss, bot, seat, s, weave.Id, boss.GameObjectId, phaseSeconds);
                continue;
            }
            if (phaseSeconds < s.NextGcd) continue;
            s.NextGcd = phaseSeconds + 2.5f;
            s.NextWeave = phaseSeconds + 0.75f;

            // A barrier on everyone just before a raidwide, from the healers whose job that is.
            if (!HealersHold && partyHitIn is > 1.5f and < 4.5f && partyHit >= 80_000 && s.Shielded < partyHitIn - 0.01f + phaseSeconds - 8f && Shielding.TryGetValue(job, out var barriers)
                && barriers.Select(n => Id(job, n)).FirstOrDefault(x => x != 0) is var barrier and not 0)
            {
                s.Shielded = phaseSeconds + partyHitIn;
                Use(world, boss, bot, -1, s, barrier, bot.GameObjectId, phaseSeconds);
                continue;
            }
            if (!HealersHold && Healing.TryGetValue(job, out var mending) && HealSpell(world, boss, bot, s, mending, phaseSeconds)) continue;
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
    // (for the damage a player's own swing does). Without these a party member stands sheathed and its
    // job's actions play without a battle stance.
    private static void Stance(SimWorld world, SimPartyNpc bot, Seat s, SimEnemy boss, bool canHit, float now)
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
        s.NextAuto = now + TrainingBoss.WeaponDelay(bot.ClassJob) * TrainingBoss.SwingHaste(bot.ClassJob) * (now < s.SwiftUntil ? s.Swift : 1f);
        var swing = ranged && bot.ClassJob != 38 ? 8u : 7u;
        bot.Casting.NativeActionEffect(swing, 0.1f, (ushort)swing, (byte)(s.Swing++ % 3), ActionType.Action, 0,
            animationTargetId: boss.GameObjectId, targets: Strike(world, boss, bot, s, swing, "Auto-attack", TrainingBoss.AutoPotency(bot.ClassJob, swing == 8, TrainingBoss.WeaponDelay(bot.ClassJob)), Scale(bot, s, now), false, false));
    }

    // Everything between a point of potency and the damage of this bot's hit right now, but luck.
    private static double Scale(SimPartyNpc bot, Seat s, float now)
    {
        var training = GauntletCore.Training;
        // In the job test a bot has its own buffs only, its party ones included.
        var scale = GauntletCore.Store.DamagePerPotency * Math.Clamp(GauntletCore.Store.BotDamagePercent, 0f, 1000f) / 100.0 * TrainingBoss.JobFactor(bot.ClassJob)
            * (crew != null ? 1f : training.PartyDamageFactor) * PartyHealth.WeaknessFactor(bot);
        foreach (var (factor, until) in s.Buffs.Values) if (until > now) scale *= factor;
        return scale;
    }

    // What its pets, its turret and Wildfire do on their own, when it is time for it.
    private static void Pets(SimWorld world, SimEnemy boss, SimPartyNpc bot, Seat s, float now)
    {
        if (s.Wildfire.Until > 0f && s.Wildfire.Until <= now)
        {
            if (s.Wildfire.Count > 0) s.Pets.Add((now, 240 * s.Wildfire.Count, "Wildfire"));
            s.Wildfire = default;
        }
        for (var i = s.Pets.Count - 1; i >= 0; i--)
        {
            var (at, potency, name) = s.Pets[i];
            if (at > now) continue;
            s.Pets.RemoveAt(i);
            if (!Up(boss) || GauntletCore.Training.HpOf(boss.BNpcBaseId) == 0) continue;
            var scale = potency * Scale(bot, s, now);
            // (Wildfire is never critical or direct.)
            var plain = name == "Wildfire";
            var dealt = (uint)Math.Clamp(scale * (plain ? 0.95 + rolls.NextDouble() * 0.10 : TrainingBoss.Luck(bot.ClassJob, rolls).Factor), 1, 9_999_999);
            Deal(boss, bot, name, dealt, scale * (plain ? 1 : TrainingBoss.AverageLuck(bot.ClassJob, false, false)));
            GauntletCore.Training.ShowBotTick(dealt, (uint)(ulong)bot.GameObjectId, 0);
        }
    }

    private static void Deal(SimEnemy boss, SimPartyNpc bot, string name, uint dealt, double expected)
    {
        var training = GauntletCore.Training;
        Threat.Add(bot, dealt);
        if (crew != null) JobTest.BotHit(bot.ClassJob, name, dealt, expected);
        training.Count(boss.BNpcBaseId, dealt);
        if (boss.BNpcBaseId != training.BossBaseId) training.DamageTo(boss.BNpcBaseId, dealt);
        else if (GauntletCore.Store.BotHitsAreReal) training.BotLanded(0, dealt);
        else training.BotDamage(dealt);
    }

    // One hit on the boss: taken off its health, and what to put in the action's effect for the number to show.
    private static List<ActionEffectTarget> Strike(SimWorld world, SimEnemy boss, SimPartyNpc bot, Seat s, uint action, string name, double potency, double scale, bool crit, bool direct)
    {
        var (luck, isCrit, isDirect) = TrainingBoss.Luck(bot.ClassJob, rolls, crit, direct);
        var dealt = (uint)Math.Clamp(potency * scale * luck, 1, 9_999_999);
        Deal(boss, bot, name, dealt, potency * scale * TrainingBoss.AverageLuck(bot.ClassJob, crit, direct));
        (crit, direct) = (isCrit, isDirect);
        if (!GauntletCore.Store.BotHitsAreReal) return [new ActionEffectTarget(boss.GameObjectId)];
        var kind = TrainingBoss.DamageTypeOf(action);
        var entry = ActionEffectEntry.Damage(dealt, kind.AttackType, kind.Aspect) with { Param0 = (byte)((crit ? 0x20 : 0) | (direct ? 0x40 : 0)) };
        // The swing is at the boss; the damage is carried by an unseen stand-in on the same
        // spot. Seven bots' worth of real hits on the boss's own model made it twitch.
        var standIn = Sponge(world, boss);
        return standIn == null ? [new ActionEffectTarget(boss.GameObjectId, [entry])]
            : [new ActionEffectTarget(boss.GameObjectId), new ActionEffectTarget(standIn.GameObjectId, [entry])];
    }

    // What this press is worth with what the bot's own buttons before it set up, and whether it is sure to
    // be critical or direct: the same rules a player's press goes through (TrainingBoss.Roll), from what
    // the bot has pressed instead of from gauges it doesn't have.
    private static (double Potency, bool Crit, bool Direct) Weigh(Seat s, uint action, string name, byte job, float now)
    {
        double potency = GauntletCore.Training.BotPotency(action, job);
        var weaponskill = Natives.Data.Action(action) is { ActionCategory: 3 };
        var said = TrainingBoss.Tooltip(action);
        if (TrainingBoss.PetHits.TryGetValue(name, out var pet))
            foreach (var (after, each) in pet) s.Pets.Add((now + after, each * (name == "Automaton Queen" ? Math.Clamp(s.Battery, 50, 100) / 50.0 : 1), name));
        if (name == "Wildfire") s.Wildfire = (now + 10f, 0);
        else if (s.Wildfire.Until > now && weaponskill && potency > 0 && s.Wildfire.Count < 6) s.Wildfire.Count++;
        if (s.Overheated > 0 && s.OverheatedUntil > now && weaponskill && potency > 0 && Natives.Data.Action(action) is { EffectRange: 0 }) potency += 20;
        switch (name)
        {
            case "Automaton Queen": s.Battery = 0; break;
            case "Heated Clean Shot": s.Battery = Math.Min(100, s.Battery + 10); break;
            case "Air Anchor" or "Chain Saw" or "Excavator": s.Battery = Math.Min(100, s.Battery + 20); break;
            case "Barrage": s.Tripled = true; break;
            case "Refulgent Arrow" when s.Tripled: potency *= 3; s.Tripled = false; break;
            case "Apex Arrow" or "Pitch Perfect" or "Six-sided Star" when gaugedNow > 0: potency = gaugedNow; break;
            case "Apex Arrow" or "Plentiful Harvest": potency = TrainingBoss.Most(action, (int)potency); break;
            case "Bunshin": s.Bunshin = 5; break;
            case "Kassatsu": s.Kassatsu = true; break;
            case "Armor Crush": s.Kazematoi = Math.Min(5, s.Kazematoi + 2); break;
            case "Aeolian Edge" when s.Kazematoi > 0: potency += 100; s.Kazematoi--; break;
            case "Hypercharge": (s.Overheated, s.OverheatedUntil) = (5, now + 10f); break;
            case "Blazing Shot" or "Heat Blast" when s.Overheated > 0: s.Overheated--; break;
            case "Riddle of Wind": (s.Swift, s.SwiftUntil) = (TrainingBoss.RiddleOfWind, now + 15f); break;
            case "Army's Paeon": (s.Swift, s.SwiftUntil) = (TrainingBoss.ArmysPaeon, now + 45f); break;
            case "Mage's Ballad" or "the Wanderer's Minuet" or "The Wanderer's Minuet": s.SwiftUntil = -1f; break;
            case "Meisui": s.Meisui = true; break;
            case "Bhavacakra" or "Zesho Meppo" when s.Meisui: potency += 150; s.Meisui = false; break;
            case "Royal Authority" or "Prominence": s.DivineMight = true; break;
            case "Imperator" or "Requiescat": s.Requiescat = 4; break;
            case "Confiteor" or "Blade of Faith" or "Blade of Truth" or "Blade of Valor": s.Requiescat = Math.Max(0, s.Requiescat - 1); break;
            // Divine Might's before Requiescat's, though it is the smaller; read at its best but for Requiescat (500).
            case "Holy Spirit" when s.DivineMight: s.DivineMight = false; break;
            case "Holy Spirit" when s.Requiescat > 0: s.Requiescat--; potency = 700; break;
            case "Holy Spirit": potency = 400; break;
        }
        if (s.Kassatsu && TrainingBoss.Ninjutsu.Contains(name)) { potency *= 1.3; s.Kassatsu = false; }
        if (weaponskill && potency > 0 && s.Bunshin > 0 && name != "Phantom Kamaitachi") { potency += TrainingBoss.Shadow; s.Bunshin--; }
        if (job == 25)
        {
            // BotPotency has fire at its best, under full Astral Fire.
            if (said.Contains("Deals fire damage", StringComparison.OrdinalIgnoreCase)) potency = potency / 1.8 * (s.Element > 0 ? 1.2 + 0.2 * s.Element : 1 + 0.1 * s.Element);
            if (s.Element > 0 && said.Contains("Deals ice damage", StringComparison.OrdinalIgnoreCase)) potency *= 1 - 0.1 * s.Element;
            if (s.Element != 0) potency *= TrainingBoss.Enochian;
            s.Element = name switch { "Fire III" or "Manafont" or "Flare" or "Despair" => 3, "Blizzard III" or "Blizzard IV" => -3, "Transpose" => s.Element > 0 ? -1 : 1, _ => s.Element };
        }
        var direct = said.Contains("critical direct hit", StringComparison.OrdinalIgnoreCase);
        var crit = direct || said.Contains("Delivers a critical hit", StringComparison.OrdinalIgnoreCase) || said.Contains("Guarantees a critical hit", StringComparison.OrdinalIgnoreCase);
        if (s.Sure.Stacks > 0 && s.Sure.Until > now && weaponskill && potency > 0 && TrainingBoss.Guaranteed(s.Sure.By, name))
        {
            (crit, direct) = (true, direct || s.Sure.Direct);
            s.Sure.Stacks--;
        }
        if (TrainingBoss.Grants(name, out var grant)) s.Sure = (grant.Stacks, now + grant.Seconds, grant.Direct, name);
        return (potency, crit, direct);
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

    // The tank the next buster kills as they stand now.
    private static SimCharacter? Doomed(SimWorld world, float from, float to)
    {
        for (var seat = 0; seat < 2; seat++)
            if (tankIn[seat] > from && tankIn[seat] < to && PartyHealth.Lethal(world, seat, tankHit[seat], tankHitMagic[seat]) && world.Party.Get(seat) is { } tank
                && PartyHealth.Read(tank) is var (health, max) && health < max * 0.97) return tank;
        return null;
    }

    // Healed to live through it with something left: a burn still ticking on them would finish them otherwise.
    private const double Spare = 1.45;

    // Somebody a hit of their own is coming for, with one on everybody right behind it, that the two together kill.
    private static SimCharacter? Aimed(SimWorld world, float from, float to)
    {
        for (var seat = 2; seat < 8; seat++)
            if (soloIn[seat] > from && soloIn[seat] < to && world.Party.Get(seat) is { } member && PartyHealth.Read(member) is var (health, max) && health < max * 0.97
                && PartyHealth.Lethal(world, seat, (soloHit[seat] + (partyHitIn < soloIn[seat] + 2.5f ? partyHit : 0)) * Spare, true)) return member;
        return null;
    }

    private static readonly string[] SoloSeats = ["T1", "T2", "H1", "H2", "D1", "D2", "D3", "D4"];

    // Somebody the next hit on the party kills, who would live through it with more health.
    private static bool Short(SimWorld world, float from, float to)
    {
        if (!(partyHitIn > from && partyHitIn < to)) return false;
        for (var seat = 2; seat < 8; seat++)
            if (world.Party.Get(seat) is { } member && PartyHealth.Read(member) is var (health, max) && health < max * 0.97 && PartyHealth.Lethal(world, seat, Math.Max(partyHit, partyHitSum) * Spare, partyHitMagic)) return true;
        return false;
    }

    private static bool HealAbility(SimWorld world, SimEnemy boss, SimPartyNpc bot, Seat s, Heals heals, float now)
    {
        var hurt = Hurt(world);
        if (hurt.Count == 0) return false;
        // Whoever is about to die comes first, then a party that is not full for what is about to land.
        if ((Doomed(world, 0.6f, 4f) ?? Aimed(world, 0.6f, 4f)) is { } first && (Ready(bot.ClassJob, heals.SingleAbility.Where(x => !Reserved.Contains(x.Name)).ToArray(), s, now) ?? Ready(bot.ClassJob, heals.SingleAbility.Where(x => !Kept(seats.IndexOf(s), x.Name, x.Every, now)).ToArray(), s, now)) is { } save) { Use(world, boss, bot, -1, s, save, first.GameObjectId, now); return true; }
        // Anyone nearly gone is not left for the next hit to finish.
        if (hurt[0].Share < 0.35 && Ready(bot.ClassJob, heals.SingleAbility.Where(x => !Reserved.Contains(x.Name)).ToArray(), s, now) is { } urgent) { Use(world, boss, bot, -1, s, urgent, hurt[0].Member.GameObjectId, now); return true; }
        if (Short(world, 0.6f, 4f) && Ready(bot.ClassJob, heals.PartyAbility.Where(x => !Reserved.Contains(x.Name)).ToArray(), s, now) is { } top) { Use(world, boss, bot, -1, s, top, bot.GameObjectId, now); return true; }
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
        // Three or more of them low: everyone at once, not one after another.
        if (Doomed(world, 1.8f, 5f) == null && hurt.Count(m => m.Share < 0.6) >= 3 && heals.Party.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var all and not 0) { Use(world, boss, bot, -1, s, all, bot.GameObjectId, now); return true; }
        if ((Doomed(world, 1.8f, 5f) ?? Aimed(world, 1.8f, 5f)) is { } first && heals.Single.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var save and not 0) { Use(world, boss, bot, -1, s, save, first.GameObjectId, now); return true; }
        // One or two nearly gone with the rest all right: them first.
        if (hurt[0].Share < 0.3 && hurt.Count(m => m.Share < 0.6) <= 2 && heals.Single.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var last and not 0) { Use(world, boss, bot, -1, s, last, hurt[0].Member.GameObjectId, now); return true; }
        if (Short(world, 1.8f, 5f) && heals.Party.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var top and not 0) { Use(world, boss, bot, -1, s, top, bot.GameObjectId, now); return true; }
        if (hurt.Count(m => m.Share < 0.7) >= 3 && heals.Party.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var wide and not 0)
        {
            Use(world, boss, bot, -1, s, wide, bot.GameObjectId, now);
            return true;
        }
        if (hurt[0].Share < (JobStats.IsTank(JobStats.JobOf(hurt[0].Member)) ? 0.65 : 0.55) && heals.Single.Select(n => Id(job, n)).FirstOrDefault(id => id != 0) is var one and not 0)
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
            s.Ends[name] = now + 10f;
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
        var training = GauntletCore.Training;
        var name = Natives.Data.ActionName(action);
        // What an action puts up (Kunai's Bane, Geirskogul, Spiral Blow) is not on its own hit.
        var scale = Scale(bot, s, now);
        if (crew == null)
        {
            try { healed = PlayerKit.OnAction(world, boss, action, (ulong)target, bot); } catch (Exception) { }
            try { StatusShow.OnAction(world, boss, action, bot, (ulong)target, false); } catch (Exception) { }
            training.NoteBuffs(action, false);
        }
        else
        {
            // An astrologian alone plays the cards on itself.
            if (name is "the Balance" or "the Spear") s.Buffs["card"] = (name == "the Spear" ? 1.06f : 1.03f, now + 15f);
        }
        foreach (var buff in TrainingBoss.BuffsOf(action))
            if (!buff.Party || crew != null) TrainingBoss.Renew(s.Buffs, TrainingBoss.Finale(s.Coda, name, buff), now);
        if (TrainingBoss.Song(name)) s.Coda.Add(name);
        TrainingBoss.Hold(s.Buffs, name, now);

        var (potency, sureCrit, sureDirect) = Weigh(s, action, name, bot.ClassJob, now);
        var atBoss = (ulong)target == (ulong)boss.GameObjectId && Up(boss) && training.HpOf(boss.BNpcBaseId) > 0;
        var (dot, dotSeconds) = training.DotOf(action);
        if (atBoss && dot > 0 && dotSeconds > 0) s.Dots[action] = (dot * scale * (bot.ClassJob == 25 && s.Element != 0 ? TrainingBoss.Enochian : 1f), now + dotSeconds);
        // Iron Jaws starts both of its bard's wounds over, as strong as they would be now.
        if (atBoss && name == "Iron Jaws")
            foreach (var wound in s.Dots.Keys.ToList())
                if (training.DotOf(wound) is { Potency: > 0 } again) s.Dots[wound] = (again.Potency * scale, now + again.Seconds);

        // A spell with a cast time is seen being cast first, and lands when the cast ends.
        var castSeconds = cast ?? CastTime(action);
        if (castSeconds > 0f && bot.MoveDestination == null)
        {
            bot.Casting.NativeCast(action, ActionType.Action, 0f, castSeconds, interruptible: false, rotation: bot.Rotation, position: bot.Position,
                targetId: atBoss ? boss.GameObjectId : target);
            world.Events.Add(castSeconds, () => { if (!bot.IsAlive()) return; scale = Scale(bot, s, lastClock); Land(); });      // (what is up as it goes off counts)
        }
        else Land();

        void Land()
        {
            if (crew != null) JobTest.BotPress(bot.ClassJob, action);
            var targets = new List<ActionEffectTarget>();
            var confirmed = new List<(SimCharacter Member, byte Index)>();
            foreach (var (reached, amount) in healed.Take(7))
            {
                if (amount == 0) continue;
                var heal = PlayerKit.Entry(reached, amount);
                targets.Add(new ActionEffectTarget(reached.GameObjectId, [heal]));
                confirmed.Add((reached, (byte)(targets.Count - 1)));
            }
            if (atBoss && potency > 0)
            {
                if (now >= facingHeld && boss.IsActive) bot.Face(boss.Position);
                targets.AddRange(Strike(world, boss, bot, s, action, name, potency, scale, sureCrit, sureDirect));
            }
            if (targets.Count == 0) targets.Add(new ActionEffectTarget(atBoss ? boss.GameObjectId : bot.GameObjectId));
            var sequence = bot.Casting.NativeActionEffect(action, 0.6f, Moves.Contains(name) ? (ushort)7 : (ushort)action, 0, ActionType.Action, 0, animationTargetId: atBoss ? boss.GameObjectId : target, targets: targets);
            if (sequence != 0)
                foreach (var (reached, index) in confirmed)
                    reached.Proxy?.ReceiveEffectResult(sequence, index, PartyHealth.Read(reached).Health);
        }
    }

    // A log's opener spell is cast during the countdown and goes off as the pull starts: a bot whose
    // log opens with one starts it that long before the countdown ends, and its clock starts there.
    private static void Precast(SimWorld world, SimEnemy mainBoss, float now, float untilPull)
    {
        for (var seat = 0; seat < SeatCount; seat++)
        {
            if (BotAt(world, seat) is not { } bot || !bot.IsAlive()) continue;
            var s = seats[seat];
            var job = bot.ClassJob;
            if (s.Index != 0 || s.Clock != 0f || Logged(job) is not { } logged) continue;
            var lead = Leads(job, logged)[0];
            if (lead <= 0f || untilPull > lead || LeftOut(logged[0].Id, job)) continue;
            var boss = TargetFor?.Invoke(bot) is { IsActive: true } aimed ? aimed : mainBoss;
            Use(world, boss, bot, seat, s, logged[0].Id, boss.GameObjectId, now, untilPull);
            s.Index = 1;
            s.Clock = logged[0].At - untilPull;
        }
    }

    // How long each logged spell was being cast: a log has when a spell went off, so a bot starts it
    // that much sooner. It began when the global cooldown before it came back, so the time from then
    // until it went off is its cast, up to its base cast time (a hastened or shortened one is less);
    // one that went off as soon as the cooldown was back was instant (Dualcast, Swiftcast, Divine
    // Might, a proc) and is instant for the bot too. Nothing is pressed while casting, so it can't
    // have begun before the press before it either.
    private static readonly Dictionary<byte, float[]> leadsByJob = new();

    private static float[] Leads(byte job, (float At, uint Id)[] logged)
    {
        if (leadsByJob.TryGetValue(job, out var known) && known.Length == logged.Length) return known;
        var leads = new float[logged.Length];
        var speed = LoggedSpeed(logged);
        var ready = float.NaN;
        for (var i = 0; i < logged.Length; i++)
        {
            if (GcdOf(logged[i].Id) is not { } recast) continue;
            var cast = CastTime(logged[i].Id);
            var lead = float.IsNaN(ready) ? cast : Math.Min(cast, Math.Max(0f, logged[i].At - ready));
            if (i > 0) lead = Math.Min(lead, logged[i].At - logged[i - 1].At);
            leads[i] = lead < 0.4f ? 0f : lead;
            ready = logged[i].At - leads[i] + recast * speed;
        }
        return leadsByJob[job] = leads;
    }

    // The global cooldown an action puts up before haste; none for an ability. One with a cooldown of
    // its own besides (Drill, Gnashing Fang) still puts up the ordinary one.
    private static float? GcdOf(uint action)
        => Natives.Data.Action(action) is { ActionCategory: 2 or 3, RecastSeconds: > 0f } row ? row.RecastSeconds > 10f ? 2.5f : row.RecastSeconds : null;

    // How fast whoever was logged was, as a share of the base recast: where most of their intervals lie.
    private static float LoggedSpeed((float At, uint Id)[] logged)
    {
        var ratios = new List<float>();
        (float At, float Recast)? before = null;
        foreach (var (at, id) in logged)
        {
            if (GcdOf(id) is not { } recast) continue;
            if (before is { } b && (at - b.At) / b.Recast is > 0.5f and < 1.1f and var ratio) ratios.Add(ratio);
            before = (at, recast);
        }
        var best = 1f;
        var most = 4;
        foreach (var low in ratios.OrderBy(r => r))
        {
            var near = ratios.Where(r => r >= low && r <= low + 0.04f).ToList();
            if (near.Count <= most) continue;
            most = near.Count;
            best = near.Average();
        }
        return best;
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
        for (var seat = 0; seat < SeatCount; seat++)
        {
            var ticker = BotAt(world, seat);
            var s = seats[seat];
            foreach (var id in s.Dots.Keys.ToList())
            {
                if (s.Dots[id].Until <= lastClock) { s.Dots.Remove(id); continue; }
                if (ticker == null) continue;
                var tick = s.Dots[id].PerTick * TrainingBoss.Luck(ticker.ClassJob, rolls).Factor;
                total += tick;
                Threat.Add(ticker, tick);
                // Shown as the game's own tick on the boss, credited to the bot, so a meter counts it as theirs.
                if (crew != null) JobTest.BotHit(ticker.ClassJob, Natives.Data.ActionName(id), tick, s.Dots[id].PerTick * TrainingBoss.AverageLuck(ticker.ClassJob, false, false));
                GauntletCore.Training.ShowBotTick((uint)tick, (uint)(ulong)ticker.GameObjectId, StatusShow.EnemyStatusOf(id));
            }
        }
        if (total >= 1) { GauntletCore.Training.Count(GauntletCore.Training.BossBaseId, total); GauntletCore.Training.BotDamage(total); }
    }

    // A job with no plan (a class below its job, or one added since): its basic combo at the flat figure.
    private static void Fallback(SimWorld world, SimEnemy boss, SimPartyNpc bot, int seat, float now)
    {
        var s = seats[seat];
        if (now < s.NextGcd || !Up(boss)) return;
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
        Threat.Add(bot, amount);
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
