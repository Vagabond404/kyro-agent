using System.Windows;

namespace KyroDesktop;

public partial class App : Application
{
    private KyroConfig _config = null!;
    private MascotWindow _mascot = null!;
    private CommandWindow _command = null!;

    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);
        _config = KyroConfig.Load();
        _command = new CommandWindow(_config);
        _mascot = new MascotWindow(_config);

        _mascot.ToggleCommandRequested += ToggleCommandWindow;
        _mascot.VoiceRequested += () =>
        {
            if (!_command.IsVisible) ShowCommandAnchored();
            _ = _command.StartVoiceAsync();
        };
        _mascot.SettingsRequested += OpenSettingsDialog;
        _mascot.QuitRequested += () => Shutdown();

        _command.StateChanged += st => _mascot.SetState(st);
        _command.SettingsRequested += OpenSettingsDialog;
        _command.SizeChanged += (_, _) =>
        {
            if (_command.IsVisible) AnchorCommandWindow();
        };

        _mascot.Show();
    }

    private void ToggleCommandWindow()
    {
        if (_command.IsVisible)
        {
            _command.Hide();
            return;
        }
        ShowCommandAnchored();
    }

    private void ShowCommandAnchored()
    {
        _command.UpdateLayout();
        AnchorCommandWindow();
        _command.Show();
        _command.Activate();
        _command.FocusInput();
    }

    private void AnchorCommandWindow()
    {
        var area = SystemParameters.WorkArea;
        double mx = _mascot.Left;
        double my = _mascot.Top;
        double cw = _command.ActualWidth > 0 ? _command.ActualWidth : _command.Width;
        double ch = _command.ActualHeight > 0 ? _command.ActualHeight : 140;

        double left = mx + _mascot.Width - cw;
        if (left < area.Left + 8) left = area.Left + 8;
        if (left + cw > area.Right - 8) left = area.Right - cw - 8;

        // Always keep bottom edge above mascot so chat grows UPWARD and never overlaps mascot
        double top = my - ch - 2;
        if (top < area.Top + 8)
            top = my + _mascot.Height + 2;

        _command.Left = left;
        _command.Top = top;
    }

    private void OpenSettingsDialog()
    {
        var dlg = new SettingsWindow(_config) { Owner = _mascot };
        if (dlg.ShowDialog() == true)
        {
            _mascot.ApplyAppearance();
            _command.RefreshBranding();
        }
    }
}
