using System;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace KyroDesktop;

public partial class CommandWindow : Window
{
    private readonly KyroConfig _conf;
    private bool _busy;

    public new event Action<string>? StateChanged;
    public event Action? SettingsRequested;

    public CommandWindow(KyroConfig conf)
    {
        InitializeComponent();
        _conf = conf;

        ModelBox.ItemsSource = KyroAgentService.Models;
        var match = KyroAgentService.Models.FirstOrDefault(m => m.Id == _conf.Model)
                    ?? KyroAgentService.Models[0];
        ModelBox.SelectedItem = match;
        RefreshBranding();
    }

    public void RefreshBranding()
    {
        var name = string.IsNullOrWhiteSpace(_conf.AgentName) ? "KYRO" : _conf.AgentName.Trim();
        BrandText.Text = name;
        PlaceholderText.Text = $"Ask {name} anything...";
    }

    public void FocusInput() => PromptBox.Focus();

    private void OnModelChanged(object sender, SelectionChangedEventArgs e)
    {
        if (ModelBox.SelectedItem is ModelOption opt)
        {
            _conf.Model = opt.Id;
            _conf.Save();
        }
    }

    private void OnSettingsClick(object sender, RoutedEventArgs e) => SettingsRequested?.Invoke();
    private void OnCloseClick(object sender, RoutedEventArgs e) => Hide();

    private void OnPromptTextChanged(object sender, TextChangedEventArgs e)
    {
        PlaceholderText.Visibility = string.IsNullOrEmpty(PromptBox.Text)
            ? Visibility.Visible
            : Visibility.Collapsed;
    }

    private void OnPromptKeyDown(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.Enter && !Keyboard.Modifiers.HasFlag(ModifierKeys.Shift))
        {
            e.Handled = true;
            _ = SendAsync(PromptBox.Text.Trim(), spoken: false);
        }
        else if (e.Key == Key.Escape)
        {
            Hide();
        }
    }

    private void OnSendClick(object sender, RoutedEventArgs e)
    {
        _ = SendAsync(PromptBox.Text.Trim(), spoken: false);
    }

    private void OnMicClick(object sender, RoutedEventArgs e)
    {
        _ = StartVoiceAsync();
    }

    public async System.Threading.Tasks.Task StartVoiceAsync()
    {
        if (_busy) return;
        SetBusy(true, "Listening...", Color.FromRgb(56, 189, 248), "listening");

        var (ok, text) = await VoiceService.ListenOnceAsync();
        if (!ok || string.IsNullOrWhiteSpace(text))
        {
            SetBusy(false, "Ready", Color.FromRgb(37, 99, 235), "idle");
            if (!ok && !string.IsNullOrWhiteSpace(text))
                AddBubble($"Voice error: {text}", isUser: false);
            return;
        }

        _busy = false;
        await SendAsync(text, spoken: true);
    }

    private void AddBubble(string text, bool isUser)
    {
        if (ChatScroll.Visibility != Visibility.Visible)
            ChatScroll.Visibility = Visibility.Visible;

        var tb = new TextBox
        {
            Text = text,
            IsReadOnly = true,
            TextWrapping = TextWrapping.Wrap,
            BorderThickness = new Thickness(0),
            Background = Brushes.Transparent,
            Foreground = isUser ? Brushes.White : new SolidColorBrush(Color.FromRgb(229, 231, 235)),
            FontFamily = new FontFamily("Segoe UI Variable, Segoe UI"),
            FontSize = 12.5,
            Padding = new Thickness(0),
        };

        var border = new Border
        {
            Child = tb,
            CornerRadius = new CornerRadius(14),
            Padding = new Thickness(12, 8, 12, 8),
            Margin = isUser ? new Thickness(48, 0, 0, 8) : new Thickness(0, 0, 24, 8),
            HorizontalAlignment = isUser ? HorizontalAlignment.Right : HorizontalAlignment.Left,
            Background = isUser
                ? new SolidColorBrush(Color.FromRgb(37, 99, 235))
                : new SolidColorBrush(Color.FromArgb(18, 255, 255, 255)),
        };

        ChatStack.Children.Add(border);
        ChatScroll.ScrollToEnd();
    }

    private void SetBusy(bool busy, string status, Color dotColor, string mascotState)
    {
        _busy = busy;
        SendBtn.IsEnabled = !busy;
        MicBtn.IsEnabled = !busy;
        PromptBox.IsEnabled = !busy;
        StatusText.Text = status;
        StatusDot.Fill = new SolidColorBrush(dotColor);
        StateChanged?.Invoke(mascotState);
    }

    private async System.Threading.Tasks.Task SendAsync(string prompt, bool spoken)
    {
        if (_busy || string.IsNullOrEmpty(prompt)) return;

        if (!spoken) PromptBox.Clear();
        AddBubble(prompt, isUser: true);
        SetBusy(true, "Thinking...", Color.FromRgb(56, 189, 248), "thinking");

        var model = (ModelBox.SelectedItem as ModelOption)?.Id ?? "gemini-4-hydrogen-medium";
        var (ok, reply) = await KyroAgentService.AskAsync(prompt, model, _conf);

        AddBubble(reply, isUser: false);
        if (ok)
        {
            SetBusy(false, "Ready", Color.FromRgb(37, 99, 235), "idle");
            if (spoken || _conf.VoiceReply)
                VoiceService.SpeakAsync(reply);
        }
        else
        {
            SetBusy(false, "Error", Color.FromRgb(245, 158, 11), "error");
        }

        PromptBox.Focus();
    }
}
