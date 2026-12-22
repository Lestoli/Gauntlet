using System;
using System.Collections.Generic;
using System.Numerics;
using AnoMech.Core.Game;
using AnoMech.Core.Game.Party;
using AnoMech.Core.SimObjects;

namespace Gauntlet.Sim.Scripts;

// A dummy that does nothing back, with one bot of every job around it (see JobTest). The bots are not
// in the party: the player is alone there, so no one's buffs reach anyone else.
public sealed class JobTestScript(ScriptContext context) : IFightScript
{
    // The bots walk in over the first seconds and start together, spells already cast in the countdown.
    private const float PullAt = 12f;
    private readonly List<SimPartyNpc> crew = [];
    private readonly HashSet<int> said = [];
    private int next;
    private float sinceSpawn;

    public void Tick(float delta)
    {
        if (next == 0 && crew.Count == 0)
        {
            JobTest.Begin();
            BotRotation.SetCrew(crew);
            BotRotation.HeldUntil = PullAt;
            BotRotation.HeldClock = () => JobTest.Now;
            GauntletCore.JobTestWindow.IsOpen = true;
        }
        JobTest.Tick(delta);
        if (next < JobTest.Jobs.Length && (sinceSpawn += delta) >= 0.15f)
        {
            sinceSpawn = 0f;
            var job = JobTest.Jobs[next];
            if (context.World.SpawnBystander(PartyPresets.ForJob(job, JobTest.Abbreviation(job)), Spot(next)) is { } bot) crew.Add(bot);
            else context.World.Announce($"No room for the {JobTest.Abbreviation(job)} bot.");
            next++;
        }
        var left = (int)MathF.Ceiling(PullAt - JobTest.Now);
        if (left is 5 or 0 && said.Add(left)) context.World.Announce(left == 5 ? "The bots start in 5 seconds. Start whenever you like; your own clock starts with your first attack." : "The bots have started.");
    }

    // Tanks and melee in a ring at the dummy, everyone else in a wider one.
    private Placement Spot(int index)
    {
        var close = index < 10;
        var (place, of) = close ? (index, 10) : (index - 10, JobTest.Jobs.Length - 10);
        var radius = close ? MathF.Min(context.Boss()?.HitboxRadius ?? 1f, 3f) + 2.2f : 13f;
        var angle = (place + 0.5f) / of * MathF.Tau;
        var at = new Vector3(MathF.Sin(angle) * radius, 0f, MathF.Cos(angle) * radius);
        return new Placement(at, MathF.Atan2(-at.X, -at.Z));
    }
}
