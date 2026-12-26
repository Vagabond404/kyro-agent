using System.Windows;

namespace KyroDesktop;

public partial class App : System.Windows.Application
{
    private KyroConfig _config = null!;
    private MascotWindow _mascot = null!;
    private MainWindow _main = null!;

    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);
        _config = KyroConfig.Load();
        _mascot = new MascotWindow(_config);
        _main = new MainWindow(_config, _mascot);

        _mascot.OpenStudioRequested += () =>
        {
            _main.Show();
            _main.Activate();
        };
        _mascot.VoiceRequested += () => _main.OpenVoicePage(autoStart: true);
        _mascot.HideRequested += () =>
        {
            _config.ShowMascot = false;
            _config.Save();
            _mascot.Hide();
            _main.RefreshBranding();
        };
        _mascot.SettingsRequested += () =>
        {
            _main.Show();
            _main.Activate();
        };
        _mascot.QuitRequested += ShutdownAll;

        _main.ConfigChanged += () =>
        {
            VoiceService.ConfigureWakeWord(_config.WakeWordEnabled, _config.AgentName);
        };

        VoiceService.WakeWordDetected += () =>
        {
            Dispatcher.Invoke(() => _main.OpenVoicePage(autoStart: true));
        };
        VoiceService.ConfigureWakeWord(_config.WakeWordEnabled, _config.AgentName);
        if (_config.WindowsMcpEnabled)
            WindowsMcpBridge.Start(_config);

        if (_config.ShowMascot)
            _mascot.Show();
        _main.Show();
    }

    private void ShutdownAll()
    {
        VoiceService.StopWakeWord();
        VoiceService.StopSpeaking();
        WindowsMcpBridge.Stop();
        _main.ForceClose();
        Shutdown();
    }

    protected override void OnExit(ExitEventArgs e)
    {
        VoiceService.StopWakeWord();
        WindowsMcpBridge.Stop();
        base.OnExit(e);
    }
}
