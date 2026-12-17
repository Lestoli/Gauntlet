using Dalamud.Game.Command;
using Dalamud.Interface.Windowing;
using Dalamud.Plugin;
using ECommons;
using ECommons.DalamudServices;
using Tally.Windows;

namespace Tally;

public sealed class Plugin : IDalamudPlugin
{
    private const string Command = "/tally";

    public Configuration Config { get; }
    public Encounters Encounters { get; }
    public CombatParser Parser { get; }
    public MeterWindow Meter { get; }
    public DetailWindow Detail { get; }
    public SettingsWindow SettingsWindow { get; }
    public WindowSystem WindowSystem { get; } = new("Tally");

    public Plugin(IDalamudPluginInterface pluginInterface)
    {
        ECommonsMain.Init(pluginInterface, this);

        Config = Svc.PluginInterface.GetPluginConfig() as Configuration ?? new Configuration();
        Encounters = new Encounters(Config);
        Parser = new CombatParser(Config, Encounters);

        Meter = new MeterWindow(this);
        Detail = new DetailWindow(this);
        SettingsWindow = new SettingsWindow(this);
        WindowSystem.AddWindow(Meter);
        WindowSystem.AddWindow(Detail);
        WindowSystem.AddWindow(SettingsWindow);

        Svc.PluginInterface.UiBuilder.Draw += WindowSystem.Draw;
        Svc.PluginInterface.UiBuilder.OpenMainUi += ToggleMeter;
        Svc.PluginInterface.UiBuilder.OpenConfigUi += SettingsWindow.Toggle;
        Svc.Framework.Update += OnFrameworkUpdate;

        Svc.Commands.AddHandler(Command, new CommandInfo(OnCommand)
        {
            HelpMessage = "Show/hide the meter. \"/tally settings\" opens settings, \"/tally clear\" forgets all pulls.",
        });
    }

    public void OpenDetails(Pull pull, uint entityId) => Detail.Show(pull, entityId);

    private void ToggleMeter()
    {
        Config.ShowMeter = !Config.ShowMeter;
        Config.Save();
    }

    private void OnFrameworkUpdate(Dalamud.Plugin.Services.IFramework framework)
    {
        Parser.PollCasts();
        Encounters.Update(framework.UpdateDelta.TotalSeconds);
    }

    private void OnCommand(string command, string args)
    {
        switch(args.Trim().ToLowerInvariant())
        {
            case "settings":
            case "config":
                SettingsWindow.Toggle();
                break;
            case "clear":
                Encounters.Clear();
                Meter.SelectedPull = null;
                break;
            default:
                ToggleMeter();
                break;
        }
    }

    public void Dispose()
    {
        Svc.Commands.RemoveHandler(Command);
        Svc.Framework.Update -= OnFrameworkUpdate;
        Svc.PluginInterface.UiBuilder.Draw -= WindowSystem.Draw;
        Svc.PluginInterface.UiBuilder.OpenMainUi -= ToggleMeter;
        Svc.PluginInterface.UiBuilder.OpenConfigUi -= SettingsWindow.Toggle;
        WindowSystem.RemoveAllWindows();
        Parser.Dispose();
        ECommonsMain.Dispose();
    }
}
