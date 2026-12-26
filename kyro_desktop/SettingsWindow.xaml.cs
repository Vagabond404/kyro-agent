using System.Windows;
using System.Windows.Controls;

namespace KyroDesktop;

public partial class SettingsWindow : Window
{
    private readonly KyroConfig _conf;
    private string _selectedColor;

    public SettingsWindow(KyroConfig conf)
    {
        InitializeComponent();
        _conf = conf;
        _selectedColor = string.IsNullOrWhiteSpace(conf.MascotColor) ? "#2563EB" : conf.MascotColor;

        NameBox.Text = string.IsNullOrWhiteSpace(conf.AgentName) ? "KYRO" : conf.AgentName;
        WorkspaceBox.Text = conf.WorkspaceDir ?? "";
        UrlBox.Text = conf.ServerUrl ?? "";
        TokenBox.Password = conf.ServerToken ?? "";
        VoiceReplyCheck.IsChecked = conf.VoiceReply;
        StartupCheck.IsChecked = KyroConfig.IsStartupEnabled();
        SelectedColorLbl.Text = _selectedColor;
    }

    private void OnColorPick(object sender, RoutedEventArgs e)
    {
        if (sender is Button btn && btn.Tag is string hex)
        {
            _selectedColor = hex;
            SelectedColorLbl.Text = hex;
        }
    }

    private void OnCancel(object sender, RoutedEventArgs e) => DialogResult = false;

    private void OnSave(object sender, RoutedEventArgs e)
    {
        _conf.AgentName = string.IsNullOrWhiteSpace(NameBox.Text) ? "KYRO" : NameBox.Text.Trim();
        _conf.MascotColor = _selectedColor;
        _conf.WorkspaceDir = WorkspaceBox.Text.Trim();
        _conf.ServerUrl = UrlBox.Text.Trim();
        _conf.ServerToken = TokenBox.Password.Trim();
        _conf.VoiceReply = VoiceReplyCheck.IsChecked == true;
        _conf.Save();

        KyroConfig.SetStartupEnabled(StartupCheck.IsChecked == true);
        DialogResult = true;
    }
}
