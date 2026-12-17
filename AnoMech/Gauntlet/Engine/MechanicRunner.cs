using System;
using System.Collections.Generic;
using System.Linq;
using System.Numerics;
using Gauntlet.Model;

namespace Gauntlet.Engine;

// Plays one fight's mechanics against a host. Owns its own clock so the same code runs inside the
// inn sim and on top of a real pull. All randomness goes through the host, which is what keeps
// every client of a multiplayer run (or every plugin user in a real party) on the same picks.
public sealed class MechanicRunner
{
    private const float TankShare = 0.42f, LethalPercent = 400f;

    private readonly FightDef fight;
    private readonly IMechanicHost host;
    private readonly List<(float At, int Order, Action Run)> queue = [];
    private readonly Dictionary<string, List<string>> taggedPicks = new();
    private int order;
    private float elapsed;

    public float Elapsed => elapsed;
    public bool Finished => queue.Count == 0;
    // Mechanics begun and failed this run, for the window's readout.
    public int Begun { get; private set; }
    public int Failures { get; private set; }
    public Func<uint, string?> OmenPath { get; init; } = _ => null;
    // The telegraph the game itself draws for an action, by action id (null = it has none).
    public Func<uint, string?> ActionOmen { get; init; } = _ => null;

    public MechanicRunner(FightDef fight, IMechanicHost host)
    {
        this.fight = fight;
        this.host = host;
    }

    // Who each mechanic picked this phase, by mechanic name: what a bot plan's TargetOf reads.
    public Dictionary<string, List<string>> Picked { get; } = new();

    // A hit that has been scheduled and not landed yet: what the bots dodge.
    public sealed record PendingHit(MechanicDef Mechanic, Func<Vector3> Origin, Func<float> Rotation, float At, string? SourceSlot)
    {
        // Set once the thing is on the floor and no longer following its player.
        public Func<bool>? Placed { get; init; }
    }
    public List<PendingHit> Pending { get; } = [];

    public int Phase { get; private set; }

    // Named spots the run has put down (a neurolink where the boss stood), in fight coordinates.
    public Dictionary<string, List<Vector3>> Markers { get; } = new();

    public void Start(int phase = 0)
    {
        Phase = phase;
        queue.Clear();
        taggedPicks.Clear();
        Picked.Clear();
        Pending.Clear();
        elapsed = 0f;
        if (phase == 0) Begun = Failures = 0;

        // Type 9 rewrites a real attack and the event triggers wait on the real fight; neither is
        // played yet, and a banked mechanic only plays when a "random from bank" draws it.
        var enabled = fight.Mechanics.Where(m => m.Enabled && m.Phase == phase && m.MechanicType != 9 && m.TriggerType is 0 or 4).ToList();
        var bank = enabled.Where(m => m.TriggerType == 4).ToList();
        enabled = enabled.Where(m => m.TriggerType == 0).ToList();
        var chosen = new List<MechanicDef>();
        foreach (var group in enabled.Where(m => !string.IsNullOrEmpty(m.Group)).GroupBy(m => m.Group))
        {
            var options = group.ToList();
            chosen.Add(options[host.Random(options.Count)]);
        }
        var index = 0;
        foreach (var m in enabled)
        {
            if (!string.IsNullOrEmpty(m.Group) && !chosen.Contains(m)) continue;
            var scope = index++.ToString();
            if (m.MechanicType == 10)
            {
                At(m.MechanicDelay + m.GlobalDelay, () =>
                {
                    foreach (var drawn in Shuffle(bank.Where(b => b.BankTag == m.BankTag).ToList()).Take(Math.Max(1, m.BankCnt)))
                        foreach (var part in drawn.IsCombo ? (drawn.Combo ?? []).Where(c => c is { Enabled: true, IsCombo: false }) : [drawn])
                            After(drawn.IsCombo ? part.GlobalDelay : 0f, () => Begin(part, scope));
                });
            }
            else if (m.IsCombo)
            {
                // Children all count from the combo's start; a child's own MechanicDelay is not
                // used and a combo inside a combo does not play.
                foreach (var child in m.Combo ?? [])
                    if (child is { Enabled: true, IsCombo: false })
                        At(m.MechanicDelay + m.GlobalDelay + child.GlobalDelay, () => Begin(child, scope));
            }
            else At(m.MechanicDelay + m.GlobalDelay, () => Begin(m, scope));
        }
    }

    // Damage on this phase's timeline that lands within the next while: what the party mitigates
    // ahead of. (Either variant of a random group is listed; a mitigation spent on the one that
    // didn't come is a small loss.)
    public IEnumerable<(float In, MechanicDef Mechanic)> Upcoming(float within)
    {
        foreach (var m in fight.Mechanics)
        {
            if (!m.Enabled || m.Phase != Phase || m.TriggerType != 0 || m.MechanicType is 9 or 10) continue;
            foreach (var part in m.IsCombo ? (m.Combo ?? []).Where(c => c is { Enabled: true, IsCombo: false }) : [m])
            {
                var lands = m.MechanicDelay + m.GlobalDelay + (m.IsCombo ? part.GlobalDelay : 0f) + part.AttackDelay;
                if (part.DamagePercent > 0f && lands > elapsed && lands <= elapsed + within) yield return (lands - elapsed, part);
            }
        }
    }

    public void Tick(float deltaSeconds)
    {
        elapsed += deltaSeconds;
        while (queue.Count > 0)
        {
            var next = 0;
            for (var i = 1; i < queue.Count; i++)
                if (queue[i].At < queue[next].At || queue[i].At == queue[next].At && queue[i].Order < queue[next].Order)
                    next = i;
            if (queue[next].At > elapsed) break;
            var run = queue[next].Run;
            queue.RemoveAt(next);
            try { run(); }
            catch (Exception e) { host.Announce($"A mechanic threw and was skipped: {e.Message}"); }
        }
    }

    public void Stop()
    {
        queue.Clear();
        Pending.Clear();
    }

    // For a fight script: the telegraph a shape would get, and a hit of its own for the bots to avoid.
    public (string Path, Vector3 Scale)? OmenOf(MechanicDef m) => OmenFor(m);
    public PendingHit AddPending(MechanicDef m, Vector3 origin, float rotation, float at, string? sourceSlot = null)
    {
        var hit = new PendingHit(m, () => origin, () => rotation, at, sourceSlot);
        Pending.Add(hit);
        return hit;
    }

    private void At(float time, Action run) => queue.Add((MathF.Max(time, elapsed), order++, run));
    private void After(float seconds, Action run) => At(elapsed + MathF.Max(0f, seconds), run);

    // One placed copy of the mechanic: where it is and which way it points, read at omen time and
    // again at hit time so a "realtime" mechanic follows its player.
    private sealed class Instance
    {
        public required Func<Vector3> Origin;
        public required Func<float> Rotation;
        public string? SourceSlot;
        public string? FollowSlot;
        // A trap that has gone off, and the object it left on the floor.
        public bool Spent;
        public int ObjectHandle;
        public float ArmedAt;
        public bool Landed;
        public float LandedAt;
    }

    private void Begin(MechanicDef m, string scope)
    {
        Begun++;
        if (m.StartCastId != 0)
            After(m.StartCastDelay, () => host.BossCast(m.StartCastId, MathF.Max(0.1f, m.StartCastDuration)));

        if (m.MechanicType is 4 or 5)
        {
            BeginTether(m, scope);
            return;
        }

        if (m.Announce.Length > 0) host.Announce(m.Announce);
        var instances = Place(m, scope);
        Picked[m.Name] = instances.Select(i => i.SourceSlot).OfType<string>().Distinct().ToList();
        if (m.LockonId != 0)
            foreach (var slot in instances.Select(i => i.SourceSlot).Where(s => s != null).Distinct())
                if (Find(slot!) is { } actor) host.Lockon(actor, m.LockonId);

        if (m.ChaserBaseId != 0 && m.AttackDelay > 0f)
            foreach (var slot in instances.Select(i => i.SourceSlot).OfType<string>().Distinct())
                host.Chaser(m.ChaserBaseId, m.ChaserNameId, m.ChaserLayoutId, slot, m.AttackDelay);

        if (!string.IsNullOrEmpty(m.VfxPath))
            foreach (var instance in instances)
                After(m.OmenSpawnDelay, () => host.Vfx(m.VfxPath!, instance.Origin(), instance.Rotation(), m.UseScale ? m.VfxScale : 1f, m.VfxDuration));

        if (m.OmenDuration > 0f && (m.OmenId > 0 || m.AutoOmen) && OmenFor(m) is { } omen)
            foreach (var instance in instances)
                After(m.OmenSpawnDelay, () => host.Omen(omen.Path, instance.Origin(), instance.Rotation(), omen.Scale, m.OmenDuration, instance.FollowSlot));

        if (m.Attack == 0) return;
        // Something that goes off on contact could go off at any moment: it counts as due now.
        var hits = instances.Select(i => new PendingHit(m, i.Origin, i.Rotation, m.OnChaserArrival ? elapsed : elapsed + m.AttackDelay, i.SourceSlot)).ToList();
        Pending.AddRange(hits);
        if (m.OnChaserArrival)
        {
            // Each copy goes off the moment its chaser touches its player, or when time runs out.
            var deadline = elapsed + m.AttackDelay;
            var waiting = instances.ToList();
            void Poll()
            {
                foreach (var instance in waiting.ToList())
                {
                    if (elapsed < deadline && (instance.SourceSlot == null || !host.ChaserReached(instance.SourceSlot))) continue;
                    waiting.Remove(instance);
                    Pending.RemoveAll(h => hits.Contains(h) && h.SourceSlot == instance.SourceSlot);
                    // Set off by someone other than the player it was after: it is theirs now,
                    // where they stand and by what they hold.
                    if (instance.SourceSlot != null && host.ChaserTouched(instance.SourceSlot) is { } got && got != instance.SourceSlot)
                    {
                        instance.SourceSlot = got;
                        var fallback = instance.Origin();
                        instance.Origin = () => Find(got)?.Position ?? fallback;
                    }
                    Resolve(m, instance, 0f, true);
                }
                if (waiting.Count > 0) After(0.05f, Poll);
            }
            After(0.05f, Poll);
            return;
        }
        After(m.AttackDelay, () =>
        {
            foreach (var hit in hits) Pending.Remove(hit);
            foreach (var instance in instances) Resolve(m, instance, 0f, true);
        });
        if (!m.RepeatAttack) return;
        for (var n = 1; n <= m.RepeatAttackCount; n++)
        {
            var shift = m.RepeatAttackShift * n;
            // Each repeat is a hit still to come as far as anyone avoiding it is concerned: a
            // puddle that lingers stays on the list until its last tick.
            var later = instances.Select(i => new PendingHit(m, () => i.Origin() + Shapes.Direction(i.Rotation()) * shift, i.Rotation,
                elapsed + m.AttackDelay + m.RepeatAttackInterval * n, i.SourceSlot) { Placed = () => i.Landed && m.StaysWhereItLands }).ToList();
            Pending.AddRange(later);
            After(m.AttackDelay + m.RepeatAttackInterval * n, () =>
            {
                foreach (var hit in later) Pending.Remove(hit);
                foreach (var instance in instances) Resolve(m, instance, shift, false);
            });
        }
    }

    private List<Instance> Place(MechanicDef m, string scope)
    {
        var instances = new List<Instance>();
        var bossPosition = host.Entity(0)?.Position ?? fight.Center.ToVector3();
        switch (m.MechanicType)
        {
            case 1:
                foreach (var target in Select(m, m.PlayerNames, m.RandomPlayers, m.RandomPlayersTag, scope, bossPosition))
                {
                    var slot = target.Slot;
                    var position = target.Position;
                    var facing = target.Rotation;
                    Func<Vector3> where = () => m.RealtimePosition ? Find(slot)?.Position ?? position : position;
                    // Aimed from a point or an entity through the player (a line stack, a wild
                    // charge), or simply as the player faces.
                    Func<Vector3?> aimedFrom = m.TargetAlteration switch
                    {
                        1 => () => m.AlterationPoint.ToVector3(),
                        2 => () => host.Entity(m.AlterationDataId)?.Position,
                        _ => () => null,
                    };
                    instances.Add(new Instance
                    {
                        Origin = () => m.WildCharge && aimedFrom() is { } source ? source : where(),
                        Rotation = () => aimedFrom() is { } source
                            ? Shapes.Toward(source, where()) - m.Rotation * Shapes.Deg
                            : Shapes.Relative(m.RealtimePosition ? Find(slot)?.Rotation ?? facing : facing, m.Rotation),
                        SourceSlot = slot,
                        FollowSlot = m.RealtimePosition && m.TargetAlteration == 0 ? slot : null,
                    });
                }
                break;
            case 2:
                foreach (var dataId in m.DataIds.Count > 0 ? m.DataIds : [0u])
                {
                    if (host.Entity(dataId) is not { } entity) continue;
                    Func<Vector3> origin = () => host.Entity(dataId)?.Position ?? entity.Position;
                    AddFacing(m, scope, instances, origin, () => Shapes.Relative(host.Entity(dataId)?.Rotation ?? entity.Rotation, m.Rotation));
                }
                break;
            default:
                foreach (var spot in Spots(m))
                    AddFacing(m, scope, instances, () => spot, () => Shapes.GroundRotation(m.Rotation));
                break;
        }
        return instances;
    }

    // One instance per player it has to face, or a single one on its own rotation.
    private void AddFacing(MechanicDef m, string scope, List<Instance> instances, Func<Vector3> origin, Func<float> ownRotation)
    {
        if (m.FacePlayerNames.Count == 0)
        {
            instances.Add(new Instance { Origin = origin, Rotation = ownRotation });
            return;
        }
        foreach (var target in Select(null, m.FacePlayerNames, m.FaceRandomPlayers, "", scope, origin()))
        {
            var slot = target.Slot;
            var seen = target.Position;
            instances.Add(new Instance
            {
                Origin = origin,
                Rotation = () => Shapes.Toward(origin(), m.FaceRealtimePosition ? Find(slot)?.Position ?? seen : seen) - m.Rotation * Shapes.Deg,
                SourceSlot = slot,
            });
        }
    }

    private IEnumerable<Vector3> Spots(MechanicDef m)
    {
        foreach (var p in m.Positions) yield return p.ToVector3();
        foreach (var name in m.PositionLists)
        {
            var list = fight.PositionLists.FirstOrDefault(l => l.Name == name);
            if (list == null || list.Positions.Count == 0) continue;
            var max = Math.Clamp(list.Max, 1, list.Positions.Count);
            var min = Math.Clamp(list.Min, 1, max);
            var count = min + host.Random(max - min + 1);
            foreach (var p in Shuffle(list.Positions).Take(count)) yield return p.ToVector3();
        }
    }

    private void Resolve(MechanicDef m, Instance instance, float shift, bool first)
    {
        if (instance.Spent) return;
        var rotation = instance.Rotation();
        var origin = instance.Origin() + Shapes.Direction(rotation) * shift;
        if (first)
        {
            instance.Landed = true;
            instance.LandedAt = elapsed;
            if (m.StaysWhereItLands)
            {
                var landed = instance.Origin();
                instance.Origin = () => landed;
            }
        }
        if (first && m.SpawnObject != 0)
        {
            if (m.SpawnObjectDelay <= 0f) instance.ObjectHandle = host.SpawnObject(m.SpawnObject, origin, m.SpawnObjectSeconds);
            else After(m.SpawnObjectDelay, () => { if (!instance.Spent) instance.ObjectHandle = host.SpawnObject(m.SpawnObject, origin, m.SpawnObjectSeconds); });
        }
        if (first) instance.ArmedAt = elapsed + m.TrapArmSeconds;
        // A lingering hit ticks without replaying the action; only a repeat that moves (an
        // exaflare) is a new blast each time.
        var action = first || m.RepeatAttackShift != 0f ? m.Attack : 7;
        if (!string.IsNullOrEmpty(m.AttackVfxPath)) host.Vfx(m.AttackVfxPath!, origin, rotation, 1f, 2f);
        // A repeat has no telegraph of its own in the format; a short flash of the shape stands in.
        if (shift != 0f && OmenFor(m) is { } omen) host.Omen(omen.Path, origin, rotation, omen.Scale, 0.6f, null);

        var alive = host.Party().Where(a => a.Alive).ToList();
        var inside = alive.Where(a => Shapes.Contains(m, origin, rotation, a.Position) && Passes(m.InMechanicFilter, a)).ToList();
        // Whether the hit happens at all can hang on its target standing on a marker (a hatch taken
        // in a neurolink is one thing, a hatch taken anywhere else another).
        bool OnMarker(string name) => instance.SourceSlot != null && Find(instance.SourceSlot) is { } holder
            && Markers.TryGetValue(name, out var spots) && spots.Any(s => Vector3.DistanceSquared(s, holder.Position) <= 9f);
        if (m.SourceFilter.Count > 0 && instance.SourceSlot != null && Find(instance.SourceSlot) is { } holderNow
            && Passes(m.SourceFilter, holderNow) == m.SourceFilterInvert) return;
        if (m.NullifiedNearMarker.Length > 0 && OnMarker(m.NullifiedNearMarker)) return;
        if (m.RequiresNearMarker.Length > 0 && !OnMarker(m.RequiresNearMarker)) return;
        if (m.Trap)
        {
            if (inside.Count == 0 || elapsed < instance.ArmedAt) return;
            instance.Spent = true;
            host.RemoveObject(instance.ObjectHandle);
            host.Strike(m.TrapAction, origin, rotation, false, inside.Select(a => (a, 0f)).ToList(), m.Name);
            foreach (var victim in inside) host.Kill(victim, m.Name);
            if (m.TrapKnockback > 0f)
                foreach (var other in alive.Where(a => !inside.Contains(a) && Vector3.DistanceSquared(a.Position, origin) <= m.TrapBlastRadius * m.TrapBlastRadius))
                    host.Knockback(other, origin, m.TrapKnockback);
            Failures++;
            return;
        }
        var percent = !first && m.RepeatDamagePercent >= 0f ? m.RepeatDamagePercent : m.DamagePercent;
        // A tank takes less of the same hit, as a share of a larger pool: in top Lindwurm kills a
        // raidwide worth 162% of a damage dealer's health is 67% of a tank's. Hits written to kill stay whole.
        var caught = inside.Select(a => (a, m.SplitDamage ? percent / inside.Count
            : a.Slot is "T1" or "T2" && m.TankDamagePercent > 0f && first ? m.TankDamagePercent
            : a.Slot is "T1" or "T2" && !m.Kill && percent < LethalPercent ? percent * TankShare : percent)).ToList();
        if (action != 7 || caught.Any(c => c.Item2 > 0f)) host.Strike(action, origin, rotation, m.FromBoss, caught, m.Name);
        if (m.HitStatus != 0)
            foreach (var struck in inside)
                if (Find(struck.Slot) is { Alive: true } still) host.ApplyStatus(still, m.HitStatus, 0, m.HitStatusSeconds, m.Name);
        if (m.ConsequencesOnRepeatsOnly && (first || elapsed - instance.LandedAt < m.RepeatGraceSeconds)) return;
        List<Actor> victims;
        if (m.MinPlayersInAttack > 0 || m.MaxPlayersInAttack > 0)
        {
            // A soak: consequences only when the head count is wrong.
            var failed = inside.Count < m.MinPlayersInAttack || m.MaxPlayersInAttack > 0 && inside.Count > m.MaxPlayersInAttack;
            if (!failed) return;
            victims = m.PunishAll ? alive : inside;
        }
        else victims = inside;
        if (m.ConsequenceNoSource && instance.SourceSlot != null)
            victims = victims.Where(a => a.Slot != instance.SourceSlot).ToList();
        if (m.RandomPunishmentCount is > 0 and var count && count < victims.Count)
            victims = Shuffle(victims).Take(count).ToList();
        if (victims.Count == 0) return;

        var punished = false;
        foreach (var victim in victims)
        {
            // Conditions are read before this hit changes anything, so "vuln, then death if you
            // already had vuln" lets one hit through and kills on the second.
            var due = m.Consequences.Where(c => (!c.SourceOnly || victim.Slot == instance.SourceSlot) && Passes(c.ConsequenceFilter, victim)).ToList();
            punished |= due.Count > 0 || m.Kill;
            foreach (var c in due)
            {
                var slot = victim.Slot;
                After(c.Delay, () =>
                {
                    if (Find(slot) is not { Alive: true } now) return;
                    if (c.OnlyIfStatus != 0 && !host.HasStatus(now, c.OnlyIfStatus)) return;
                    if (c.StatusConsequenceCleanse) host.RemoveStatus(now, c.StatusConsequence);
                    else if (c.StatusConsequence != 0)
                        host.ApplyStatus(now, c.StatusConsequence, c.StatusConsequenceParam, c.StatusConsequenceDuration, m.Name);
                    if (c.Knockback && c.KnockbackDistance > 0f)
                    {
                        var distance = c.KnockbackDistance;
                        if (c.SafeBearings.Count > 0)
                        {
                            // Bearing from the middle of the arena: north is -Z, east is +X.
                            var middle = fight.Center.ToVector3();
                            var bearing = MathF.Atan2(now.Position.X - middle.X, -(now.Position.Z - middle.Z)) / Shapes.Deg;
                            var walled = c.SafeBearings.Any(b => MathF.Abs(MathF.IEEERemainder(bearing - b, 360f)) <= c.SafeHalfWidth);
                            if (walled) distance = MathF.Max(0f, MathF.Min(distance, fight.ArenaRadius - 1f - Vector3.Distance(now.Position, middle)));
                        }
                        if (distance > 0f) host.Knockback(now, origin, distance);
                    }
                    if (c.Kill) host.Kill(now, m.Name);
                });
            }
            if (m.Kill) host.Kill(victim, m.Name);
        }
        if (punished) Failures++;
    }

    // Every filter in the list has to let the player through.
    private bool Passes(List<FilterDef> filters, Actor actor)
    {
        foreach (var filter in filters)
        {
            if (filter.Yes.Count > 0 && !(filter.YesAnd ? filter.Yes.All(s => Matches(s, actor)) : filter.Yes.Any(s => Matches(s, actor)))) return false;
            if (filter.No.Count > 0 && (filter.NoAnd ? filter.No.All(s => Matches(s, actor)) : filter.No.Any(s => Matches(s, actor)))) return false;
        }
        return true;
    }

    private bool Matches(SelectorDef selector, Actor actor)
    {
        if (!selector.refActorRequireBuff || selector.refActorBuffId.Count == 0) return true;
        var held = selector.refActorRequireAllBuffs
            ? selector.refActorBuffId.All(id => host.HasStatus(actor, id))
            : selector.refActorBuffId.Any(id => host.HasStatus(actor, id));
        return held != selector.refActorRequireBuffsInvert;
    }

    // Type 4 ties each chosen player to the boss, type 5 ties PlayerNames to PlayerNames2 pairwise.
    // When it runs out the pair has to be between TetherMin and TetherMax apart.
    private void BeginTether(MechanicDef m, string scope)
    {
        var center = host.Entity(0)?.Position ?? fight.Center.ToVector3();
        var first = Select(m, m.PlayerNames, m.RandomPlayers, m.RandomPlayersTag, scope, center);
        var second = m.MechanicType == 5
            ? Select(null, m.PlayerNames2, 0, "", scope, center).Where(a => first.All(f => f.Slot != a.Slot)).ToList()
            : [];
        for (var i = 0; i < first.Count; i++)
        {
            if (m.MechanicType == 5 && i >= second.Count) break;
            var a = first[i].Slot;
            var b = m.MechanicType == 5 ? second[i].Slot : null;
            host.Tether(first[i], b != null ? second[i] : null, m.TetherId, m.TetherDuration);
            After(m.TetherDuration, () =>
            {
                if (Find(a) is not { Alive: true } from) return;
                var to = b != null ? Find(b) : null;
                if (b != null && to is not { Alive: true }) return;
                var other = to?.Position ?? host.Entity(m.DataIds.Count > 0 ? m.DataIds[0] : 0)?.Position ?? center;
                var distance = Vector2.Distance(new(from.Position.X, from.Position.Z), new(other.X, other.Z));
                if (distance >= m.TetherMin && (m.TetherMax <= 0f || distance <= m.TetherMax)) return;
                Failures++;
                foreach (var victim in to != null ? new[] { from, to } : [from])
                {
                    foreach (var c in m.Consequences)
                        if (c.StatusConsequence != 0 && Passes(c.ConsequenceFilter, victim))
                            host.ApplyStatus(victim, c.StatusConsequence, c.StatusConsequenceParam, c.StatusConsequenceDuration, m.Name);
                    if (m.Kill) host.Kill(victim, m.Name);
                }
            });
        }
    }

    // T1 T2 H1 H2 D1-D4 name seats, S1-S4 the four supports, P1-P8 the nth closest to `from`.
    private List<Actor> Select(MechanicDef? m, List<string> names, int randomCount, string tag, string scope, Vector3 from)
    {
        var key = string.IsNullOrEmpty(tag) ? null : $"{scope}/{tag}";
        var party = host.Party().Where(a => a.Alive).ToList();
        if (key != null && taggedPicks.TryGetValue(key, out var remembered))
            return remembered.Select(slot => party.FirstOrDefault(a => a.Slot == slot)).OfType<Actor>().ToList();

        var byDistance = party.OrderBy(a => Vector3.DistanceSquared(a.Position, from)).ToList();
        string[] supports = ["T1", "T2", "H1", "H2"];
        var picked = new List<Actor>();
        foreach (var name in names)
        {
            var token = name.Trim().ToUpperInvariant();
            Actor? actor = null;
            if (token.Length == 2 && token[0] == 'P' && int.TryParse(token[1..], out var nth))
                actor = nth >= 1 && nth <= byDistance.Count ? byDistance[nth - 1] : null;
            else if (token.Length == 2 && token[0] == 'S' && int.TryParse(token[1..], out var s) && s is >= 1 and <= 4)
                actor = party.FirstOrDefault(a => a.Slot == supports[s - 1]);
            else if (token == "OT")
            {
                // The tank the boss is not on.
                var holder = host.AggroSlot() ?? "T1";
                actor = party.FirstOrDefault(a => a.Slot == (holder == "T1" ? "T2" : "T1"));
            }
            else if (token == "MT")
                actor = party.FirstOrDefault(a => a.Slot == host.AggroSlot()) ?? party.FirstOrDefault(a => a.Slot == "T1") ?? party.FirstOrDefault(a => a.Slot == "T2");
            else actor = party.FirstOrDefault(a => a.Slot == token) ?? party.FirstOrDefault(a => a.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
            if (actor != null && !picked.Contains(actor)) picked.Add(actor);
        }
        if (m is { ExcludeAggro: true }) picked = picked.Where(a => a.Slot != host.AggroSlot()).ToList();
        if (m != null)
            picked = picked.Where(a => (m.RequireStatus == 0 || host.HasStatus(a, m.RequireStatus)) && Passes(m.TargetFilter, a)).ToList();
        if (randomCount > 0 && randomCount < picked.Count)
            picked = Shuffle(picked).Take(randomCount).ToList();
        if (key != null) taggedPicks[key] = picked.Select(a => a.Slot).ToList();
        return picked;
    }

    private Actor? Find(string slot) => host.Party().FirstOrDefault(a => a.Slot == slot);

    private List<T> Shuffle<T>(IReadOnlyList<T> items)
    {
        var list = items.ToList();
        for (var i = list.Count - 1; i > 0; i--)
        {
            var j = host.Random(i + 1);
            (list[i], list[j]) = (list[j], list[i]);
        }
        return list;
    }

    private static readonly int[] FanAngles = [20, 30, 45, 60, 90, 120, 150, 180, 210, 270];

    private (string Path, Vector3 Scale)? OmenFor(MechanicDef m)
    {
        if (m.OmenAction != 0 && ActionOmen(m.OmenAction) is { Length: > 0 } own) return (own, ShapeScale(m));
        if (m.OmenId > 0)
        {
            if (OmenPath((uint)Math.Max(0, m.OmenId)) is not { } named) return null;
            // An explicit omen is scaled by the author; an all-ones scale falls back to the hit's size.
            var given = m.OmenScale.ToVector3();
            return (named, given == Vector3.One ? ShapeScale(m) : given);
        }
        switch (m.Shape)
        {
            case 1: return ("vfx/omen/eff/general02f.avfx", ShapeScale(m));
            case 2:
                var full = (int)MathF.Round(m.Width * 2f);
                var angle = FanAngles.OrderBy(a => Math.Abs(a - full)).First();
                return ($"vfx/omen/eff/gl_fan{angle:000}_1bf.avfx", ShapeScale(m));
            default: return ("vfx/omen/eff/general_1bf.avfx", ShapeScale(m));
        }
    }

    private static Vector3 ShapeScale(MechanicDef m) => m.Shape switch
    {
        1 => new Vector3(m.Width, 1f, m.Length),
        2 => new Vector3(m.Length, 1f, m.Length),
        _ => new Vector3(m.AoeSize, 1f, m.AoeSize),
    };
}
