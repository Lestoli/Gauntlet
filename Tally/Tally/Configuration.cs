using System;
using Dalamud.Configuration;
using ECommons.DalamudServices;

namespace Tally;

public enum MeterMode { Dps, Hps, Taken, Uptime }

[Serializable]
public class Configuration : IPluginConfiguration
{
    public int Version { get; set; } = 0;

    public bool ShowMeter = true;
    public bool LockMeter = false;
    /// <summary>Show the meter only while in an instance.</summary>
    public bool OnlyInInstance = false;
    /// <summary>Hide the meter when no pull has happened in this zone yet.</summary>
    public bool HideWhenEmpty = false;

    /// <summary>Only count you, your party and your alliance (not random players nearby).</summary>
    public bool PartyOnly = true;
    public bool CountPets = true;
    public int PullsKept = 30;
    /// <summary>Pull ends this many seconds after leaving combat with no more events.</summary>
    public float EndGraceSeconds = 3f;
    /// <summary>Pulls with less total damage than this are dropped (accidental pulls).</summary>
    public long MinPullDamage = 1;

    public MeterMode Mode = MeterMode.Dps;
    /// <summary>Old setting, kept so older configs load.</summary>
    public bool ShowHps = false;
    public bool ShowPercent = true;
    public bool AnonymizeNames = false;
    public float BarHeight = 24f;

    public void Save() => Svc.PluginInterface.SavePluginConfig(this);
}
