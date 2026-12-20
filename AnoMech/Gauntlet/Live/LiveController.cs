using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using AnoMech;
using Dalamud.Game.ClientState.Conditions;
using Dalamud.IoC;
using Dalamud.Plugin.Services;
using Gauntlet.Engine;
using Gauntlet.Model;
using Gauntlet.Vfx;

namespace Gauntlet.Live;

// Runs armed fights on top of real pulls. A pull starts when the local player enters combat inside
// the fight's duty and ends when combat does. Nothing here talks to the server: the mechanics are
// drawn on this client, checked against where the real party stands, and their consequences are
// acted out on the local player by taking over their own input.
public sealed class LiveController : IDisposable
{
    [PluginService] internal IPartyList? PartyList { get; private set; }

    public sealed class FakeStatus
    {
        public uint EntityId;
        public bool Local;
        public uint StatusId;
        public int Instance;
        public uint Param;
        public float Remaining;
        public string Source = "";
    }

    private readonly List<MechanicRunner> runners = [];
    private readonly List<FakeStatus> statuses = [];
    private InputOverride? input;
    private bool inCombat;
    private bool testing;

    // Local consequences still playing out.
    private Vector3 marchDirection;
    private float marchRemaining;
    private Vector3 shoveDirection;
    private float shoveRemaining;
    private float knockedOutRemaining;

    public string? KnockedOutBy { get; private set; }
    public bool KnockedOut => knockedOutRemaining > 0f;
    public (string Name, float Total, float Remaining)? Cast { get; private set; }
    public IReadOnlyList<FakeStatus> Statuses => statuses;
    public bool Running => runners.Count > 0;
    public float Elapsed => runners.Count > 0 ? runners[0].Elapsed : 0f;
    public int Failures => runners.Sum(r => r.Failures);
    public string Status { get; private set; } = "Off";

    public LiveController()
    {
        Plugin.PluginInterface.Inject(this);
        Plugin.DutyState.DutyCompleted += OnDutyCompleted;
    }

    private void OnDutyCompleted(Dalamud.Game.DutyState.IDutyStateEventArgs args)
    {
        if (Running && !testing) GauntletCore.Stats.Cleared();
    }

    public void Tick(float deltaSeconds)
    {
        var store = GauntletCore.Store;
        if (GauntletCore.InSim || !store.LiveEnabled && !testing)
        {
            if (Running || statuses.Count > 0) End("Off");
            Status = GauntletCore.InSim ? "In the simulator" : "Off";
            inCombat = false;
            return;
        }

        if (!testing)
        {
            var territory = Plugin.ClientState.TerritoryType;
            var armed = store.Fights.Where(f => f.ArmInDuty && f.TerritoryId == territory && f.TerritoryId != 0).ToList();
            var combat = Plugin.Condition[ConditionFlag.InCombat] && Plugin.Condition[ConditionFlag.BoundByDuty];
            if (combat && !inCombat && armed.Count > 0) Begin(armed, Vector3.Zero, PullSeed(territory));
            if (!combat && inCombat) End("Waiting for the pull");
            inCombat = combat;
            if (!Running)
                Status = armed.Count == 0 ? "No armed fight for this zone" : $"Armed: {string.Join(", ", armed.Select(f => f.Name))} - starts on pull";
        }
        else if (Running && runners.All(r => r.Finished) && statuses.Count == 0 && !KnockedOut) End("Test finished");

        foreach (var runner in runners) runner.Tick(deltaSeconds);
        if (Running) Status = $"{(testing ? "Test" : "Pull")} {Elapsed:0.0}s, {Failures} failed";
        TickConsequences(deltaSeconds);
    }

    // Plays one fight here and now without a pull, optionally moved so its centre is where the
    // player stands: for checking how a mechanic looks before taking it into a duty.
    public void StartTest(FightDef fight, bool centerOnMe)
    {
        End("Off");
        var offset = Vector3.Zero;
        if (centerOnMe && Plugin.ObjectTable.LocalPlayer is { } me) offset = me.Position - fight.Center.ToVector3();
        testing = true;
        Begin([fight], offset, Environment.TickCount);
    }

    public void StopTest()
    {
        if (testing) End("Off");
    }

    private void Begin(List<FightDef> fights, Vector3 offset, int seed)
    {
        input ??= new InputOverride();
        runners.Clear();
        if (!testing) GauntletCore.Stats.Begin(fights[0].Name);
        foreach (var fight in fights)
        {
            var runner = new MechanicRunner(fight, new LiveHost(this, offset, seed ^ fight.Name.GetHashCode(StringComparison.Ordinal)))
            {
                OmenPath = VfxService.OmenPath,
            };
            runner.Start();
            runners.Add(runner);
        }
    }

    private void End(string status)
    {
        if (!testing && Running) GauntletCore.Stats.End();
        foreach (var runner in runners) runner.Stop();
        runners.Clear();
        statuses.Clear();
        testing = false;
        marchRemaining = shoveRemaining = knockedOutRemaining = 0f;
        KnockedOutBy = null;
        Cast = null;
        input?.Release();
        GauntletCore.Vfx.Clear();
        Status = status;
    }

    // Everyone running the same fight has to roll the same picks without talking to each other, so
    // the seed comes from what every client sees alike: the zone and the server's clock, in
    // half-minute steps. Two clients entering combat either side of a step will disagree for that
    // pull; it is rare, and the next pull is fine.
    private static int PullSeed(uint territory)
        => HashCode.Combine(territory, DateTimeOffset.UtcNow.ToUnixTimeSeconds() / 30);

    public void OnTerritoryChanged()
    {
        if (Running || statuses.Count > 0) End("Off");
        inCombat = false;
    }

    internal bool HasFake(uint entityId, uint statusId) => statuses.Any(s => s.EntityId == entityId && s.StatusId == statusId);

    internal void AddFake(uint entityId, bool local, uint statusId, uint param, float seconds, string source, int instance = 0)
    {
        var existing = statuses.FirstOrDefault(s => s.EntityId == entityId && s.StatusId == statusId && s.Instance == instance);
        if (existing == null) statuses.Add(existing = new FakeStatus { EntityId = entityId, Local = local, StatusId = statusId, Instance = instance });
        existing.Param = param;
        existing.Remaining = seconds <= 0f ? 9999f : seconds;
        existing.Source = source;
        if (!local) return;
        if (StatusKinds.MarchOffset(statusId) is { } offset && Plugin.ObjectTable.LocalPlayer is { } me)
        {
            marchDirection = Shapes.Direction(me.Rotation + offset);
            marchRemaining = existing.Remaining;
        }
    }

    internal void RemoveFake(uint entityId, uint statusId)
    {
        foreach (var status in statuses.Where(s => s.EntityId == entityId && s.StatusId == statusId).ToList())
        {
            statuses.Remove(status);
            if (status.Local && StatusKinds.MarchOffset(statusId) != null) marchRemaining = 0f;
        }
    }

    internal void KnockOut(string cause)
    {
        knockedOutRemaining = MathF.Max(knockedOutRemaining, 10f);
        KnockedOutBy = cause;
    }

    internal void Shove(Vector3 from, float distance)
    {
        if (Plugin.ObjectTable.LocalPlayer is not { } me) return;
        var away = me.Position - from;
        away.Y = 0f;
        shoveDirection = away.LengthSquared() < 0.0001f ? Shapes.Direction(me.Rotation + MathF.PI) : Vector3.Normalize(away);
        // A shove is walked, at running speed, so it takes as long as the distance does.
        shoveRemaining = distance / StatusKinds.MarchSpeed;
    }

    internal void ShowCast(string name, float seconds) => Cast = (name, seconds, seconds);

    private void TickConsequences(float deltaSeconds)
    {
        for (var i = statuses.Count - 1; i >= 0; i--)
        {
            statuses[i].Remaining -= deltaSeconds;
            if (statuses[i].Remaining <= 0f) statuses.RemoveAt(i);
        }
        if (Cast is { } cast)
            Cast = cast.Remaining - deltaSeconds > 0f ? cast with { Remaining = cast.Remaining - deltaSeconds } : null;
        if (marchRemaining > 0f) marchRemaining -= deltaSeconds;
        if (shoveRemaining > 0f) shoveRemaining -= deltaSeconds;
        if (knockedOutRemaining > 0f && (knockedOutRemaining -= deltaSeconds) <= 0f) KnockedOutBy = null;

        if (input is not { Available: true }) return;
        var mine = statuses.Where(s => s.Local).ToList();
        var rooted = KnockedOut || mine.Any(s => StatusKinds.Roots(s.StatusId));
        input.Rooted = rooted;
        input.ActionsBlocked = KnockedOut || mine.Any(s => StatusKinds.BlocksActions(s.StatusId));
        input.ForcedDirection = rooted ? Vector3.Zero
            : shoveRemaining > 0f ? shoveDirection
            : marchRemaining > 0f ? marchDirection
            : Vector3.Zero;
    }

    public void Dispose()
    {
        Plugin.DutyState.DutyCompleted -= OnDutyCompleted;
        End("Off");
        input?.Dispose();
    }
}
