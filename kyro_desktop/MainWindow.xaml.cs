using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using Microsoft.Win32;

namespace KyroDesktop;

public partial class MainWindow : Window
{
    private readonly KyroConfig _conf;
    private readonly MascotWindow _mascot;
    private readonly List<ChatAttachmentDto> _pendingAttachments = new();
    private List<VoiceOption> _voices = KyroAgentService.FallbackVoices;
    private bool _busy;
    private bool _voiceCallActive;
    private bool _voiceMuted;
    private string _activeCallId = "";
    private bool _allowClose;

    public event Action? ConfigChanged;

    public MainWindow(KyroConfig conf, MascotWindow mascot)
    {
        InitializeComponent();
        _conf = conf;
        _mascot = mascot;

        ModelBox.ItemsSource = KyroAgentService.Models;
        ModelBox.SelectedItem = KyroAgentService.Models.FirstOrDefault(m => m.Id == _conf.Model)
                                ?? KyroAgentService.Models[0];

        LoadSettingsIntoUi();
        RefreshBranding();
        _ = LoadVoicesAsync();
        _ = RefreshAtlasAsync();
    }

    public void ForceClose()
    {
        _allowClose = true;
        Close();
    }

    private void OnWindowClosing(object? sender, System.ComponentModel.CancelEventArgs e)
    {
        if (!_allowClose)
        {
            e.Cancel = true;
            Hide();
        }
    }

    private System.Windows.Media.Color ParsePrimary()
    {
        try { return (System.Windows.Media.Color)System.Windows.Media.ColorConverter.ConvertFromString(_conf.MascotColor ?? "#2563EB"); }
        catch { return System.Windows.Media.Color.FromRgb(37, 99, 235); }
    }

    public void RefreshBranding()
    {
        var name = string.IsNullOrWhiteSpace(_conf.AgentName) ? "KYRO" : _conf.AgentName.Trim();
        var col = ParsePrimary();
        var brush = new SolidColorBrush(col);

        Title = $"{name} Desktop Studio";
        BrandTitle.Text = name;
        HeroGreeting.Text = $"Salut, comment puis-je t'aider ?";
        VoiceBadgeText.Text = $"{name} Live · Voix neurale";
        SidebarLosange.Background = brush;
        HeroLosange.Background = brush;
        VoiceLosange.Background = brush;
        ToggleMascotTopBtn.Content = _conf.ShowMascot ? "👁 Masquer mascotte" : "👁 Afficher mascotte";
    }

    private void LoadSettingsIntoUi()
    {
        ServerUrlBox.Text = _conf.ServerUrl;
        ServerTokenBox.Text = _conf.ServerToken;
        AgentNameBox.Text = _conf.AgentName;
        ShowMascotCheck.IsChecked = _conf.ShowMascot;
        WakeWordCheck.IsChecked = _conf.WakeWordEnabled;
        StartupCheck.IsChecked = KyroConfig.IsStartupEnabled();
        VoiceReplyCheck.IsChecked = _conf.VoiceReply;
        ForwardTgCheck.IsChecked = _conf.ForwardTelegram;
        McpEnableCheck.IsChecked = _conf.WindowsMcpEnabled;
        McpTokenBox.Text = $"Token MCP local : {_conf.WindowsMcpToken}";
        McpStatusText.Text = WindowsMcpBridge.IsRunning ? $"Actif sur http://127.0.0.1:{_conf.WindowsMcpPort}" : "Arrêté";
    }

    private async Task LoadVoicesAsync()
    {
        _voices = await KyroAgentService.FetchVoicesAsync(_conf);
        SettingsVoiceBox.ItemsSource = _voices;
        VoiceCallSelectBox.ItemsSource = _voices;
        var selected = _voices.FirstOrDefault(v => v.Id == _conf.VoiceId) ?? _voices.FirstOrDefault();
        if (selected != null)
        {
            SettingsVoiceBox.SelectedItem = selected;
            VoiceCallSelectBox.SelectedItem = selected;
        }
    }

    private async Task RefreshAtlasAsync()
    {
        AtlasStatusLabel.Text = "Connexion...";
        AtlasDot.Fill = new SolidColorBrush(System.Windows.Media.Color.FromRgb(245, 158, 11));
        var (ok, summary, ver) = await KyroAgentService.GetOverviewAsync(_conf);
        if (ok)
        {
            AtlasStatusLabel.Text = "Atlas connecté";
            AtlasMetaLabel.Text = string.IsNullOrEmpty(ver) ? summary : $"{summary} · agy {ver}";
            PcAtlasInfoText.Text = $"Connecté : {summary}" + (string.IsNullOrEmpty(ver) ? "" : $" (agy {ver})");
            AtlasDot.Fill = new SolidColorBrush(System.Windows.Media.Color.FromRgb(16, 185, 129));
        }
        else
        {
            AtlasStatusLabel.Text = "Hors ligne";
            AtlasMetaLabel.Text = summary;
            PcAtlasInfoText.Text = $"Non connecté à Atlas ({summary}). Configure URL + Token dans Paramètres.";
            AtlasDot.Fill = new SolidColorBrush(System.Windows.Media.Color.FromRgb(239, 68, 68));
        }
    }

    private void ShowPage(UIElement target, string subtitle)
    {
        ChatPage.Visibility = ReferenceEquals(target, ChatPage) ? Visibility.Visible : Visibility.Collapsed;
        VoicePage.Visibility = ReferenceEquals(target, VoicePage) ? Visibility.Visible : Visibility.Collapsed;
        PcPage.Visibility = ReferenceEquals(target, PcPage) ? Visibility.Visible : Visibility.Collapsed;
        SettingsPage.Visibility = ReferenceEquals(target, SettingsPage) ? Visibility.Visible : Visibility.Collapsed;
        PageSubtitle.Text = subtitle;
    }

    public void OpenVoicePage(bool autoStart = false)
    {
        Show();
        Activate();
        ShowPage(VoicePage, "Appel vocal Live");
        if (autoStart && !_voiceCallActive)
            _ = StartVoiceCallAsync();
    }

    private void OnNavChat(object sender, RoutedEventArgs e) => ShowPage(ChatPage, "Discussion");
    private void OnNavVoice(object sender, RoutedEventArgs e) => ShowPage(VoicePage, "Appel vocal Live");
    private void OnNavPc(object sender, RoutedEventArgs e)
    {
        ShowPage(PcPage, "PC & Atlas MCP");
        _ = RefreshAtlasAsync();
    }
    private void OnNavSettings(object sender, RoutedEventArgs e)
    {
        LoadSettingsIntoUi();
        ShowPage(SettingsPage, "Paramètres");
    }

    private void OnNewChatClick(object sender, RoutedEventArgs e)
    {
        ChatStack.Children.Clear();
        ChatStack.Children.Add(ChatEmptyHero);
        ChatEmptyHero.Visibility = Visibility.Visible;
        ShowPage(ChatPage, "Discussion");
    }

    private void OnModelChanged(object sender, SelectionChangedEventArgs e)
    {
        if (ModelBox.SelectedItem is ModelOption opt)
        {
            _conf.Model = opt.Id;
            _conf.Save();
        }
    }

    private void OnVoiceChanged(object sender, SelectionChangedEventArgs e)
    {
        if (VoiceCallSelectBox.SelectedItem is VoiceOption v)
        {
            _conf.VoiceId = v.Id;
            _conf.Save();
            SettingsVoiceBox.SelectedItem = v;
        }
    }

    private void OnToggleMascotClick(object sender, RoutedEventArgs e)
    {
        _conf.ShowMascot = !_conf.ShowMascot;
        _conf.Save();
        if (_conf.ShowMascot) _mascot.Show();
        else _mascot.Hide();
        RefreshBranding();
    }

    private void OnAttachClick(object sender, RoutedEventArgs e)
    {
        var dlg = new Microsoft.Win32.OpenFileDialog { Multiselect = true, Title = "Joindre des fichiers" };
        if (dlg.ShowDialog() != true) return;
        foreach (var path in dlg.FileNames.Take(6))
        {
            try
            {
                var info = new FileInfo(path);
                if (info.Length > 20 * 1024 * 1024) continue;
                var b64 = Convert.ToBase64String(File.ReadAllBytes(path));
                var ext = info.Extension.ToLowerInvariant();
                var mime = ext switch
                {
                    ".png" => "image/png",
                    ".jpg" or ".jpeg" => "image/jpeg",
                    ".webp" => "image/webp",
                    ".pdf" => "application/pdf",
                    _ => "application/octet-stream",
                };
                _pendingAttachments.Add(new ChatAttachmentDto(info.Name, mime, b64));
            }
            catch { }
        }
        RenderAttachments();
    }

    private void RenderAttachments()
    {
        AttachmentsPanel.Children.Clear();
        AttachmentsPanel.Visibility = _pendingAttachments.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
        foreach (var att in _pendingAttachments.ToList())
        {
            var chip = new Border
            {
                Background = new SolidColorBrush(System.Windows.Media.Color.FromRgb(27, 32, 44)),
                BorderBrush = new SolidColorBrush(System.Windows.Media.Color.FromRgb(36, 43, 58)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(8),
                Padding = new Thickness(8, 3, 8, 3),
                Margin = new Thickness(0, 0, 6, 4),
                Child = new TextBlock { Text = $"📎 {att.Name}", Foreground = System.Windows.Media.Brushes.LightGray, FontSize = 11.5 }
            };
            AttachmentsPanel.Children.Add(chip);
        }
    }

    private void OnPromptKeyDown(object sender, System.Windows.Input.KeyEventArgs e)
    {
        if (e.Key == Key.Enter && !Keyboard.Modifiers.HasFlag(ModifierKeys.Shift))
        {
            e.Handled = true;
            _ = SendChatAsync(PromptBox.Text.Trim());
        }
    }

    private void OnSendClick(object sender, RoutedEventArgs e) => _ = SendChatAsync(PromptBox.Text.Trim());

    private async void OnChatMicClick(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        ChatMicBtn.Content = "🔴";
        _mascot.SetState("listening");
        var (ok, text) = await VoiceService.ListenOnceAsync();
        ChatMicBtn.Content = "🎤";
        _mascot.SetState("idle");
        if (ok && !string.IsNullOrWhiteSpace(text))
            await SendChatAsync(text, speakBack: true);
    }

    private void AddBubble(string text, bool isUser, bool isSystem = false)
    {
        ChatEmptyHero.Visibility = Visibility.Collapsed;
        var primary = ParsePrimary();
        var tb = new System.Windows.Controls.TextBox
        {
            Text = text,
            IsReadOnly = true,
            TextWrapping = TextWrapping.Wrap,
            BorderThickness = new Thickness(0),
            Background = System.Windows.Media.Brushes.Transparent,
            Foreground = isUser
                ? System.Windows.Media.Brushes.White
                : new SolidColorBrush(System.Windows.Media.Color.FromRgb(243, 245, 248)),
            FontSize = 13.5,
            Padding = new Thickness(0),
        };
        var border = new Border
        {
            Child = tb,
            CornerRadius = new CornerRadius(16),
            Padding = new Thickness(14, 10, 14, 10),
            Margin = isUser ? new Thickness(120, 0, 0, 12) : new Thickness(0, 0, 90, 12),
            HorizontalAlignment = isUser ? System.Windows.HorizontalAlignment.Right : System.Windows.HorizontalAlignment.Left,
            Background = isUser
                ? new SolidColorBrush(primary)
                : isSystem
                    ? new SolidColorBrush(System.Windows.Media.Color.FromRgb(27, 32, 44))
                    : new SolidColorBrush(System.Windows.Media.Color.FromRgb(19, 23, 32)),
            BorderBrush = new SolidColorBrush(System.Windows.Media.Color.FromRgb(36, 43, 58)),
            BorderThickness = isUser ? new Thickness(0) : new Thickness(1),
        };
        ChatStack.Children.Add(border);
        ChatScroll.ScrollToEnd();
    }

    private async Task SendChatAsync(string prompt, bool speakBack = false)
    {
        if (_busy || (string.IsNullOrWhiteSpace(prompt) && _pendingAttachments.Count == 0)) return;
        _busy = true;
        SendBtn.IsEnabled = false;
        PromptBox.Clear();
        var atts = _pendingAttachments.ToList();
        _pendingAttachments.Clear();
        RenderAttachments();

        var shown = string.IsNullOrWhiteSpace(prompt) ? $"({atts.Count} fichier(s) joint(s))" : prompt;
        AddBubble(shown, isUser: true);
        _mascot.SetState("thinking");

        var model = (ModelBox.SelectedItem as ModelOption)?.Id ?? _conf.Model;
        var (ok, reply) = await KyroAgentService.AskAsync(prompt, model, _conf, atts);
        AddBubble(reply, isUser: false);
        _mascot.SetState(ok ? "idle" : "error");
        _busy = false;
        SendBtn.IsEnabled = true;

        if (ok && (speakBack || _conf.VoiceReply))
        {
            var mp3 = await KyroAgentService.SynthesizeTextAsync(_conf, reply, _conf.VoiceId);
            if (!string.IsNullOrEmpty(mp3))
                _ = VoiceService.PlayMp3Base64Async(mp3);
            else
                VoiceService.SpeakFallback(reply);
        }
    }

    // --- LIVE VOICE CALL LOOP ---
    private void SetVoiceOrbState(string state, string status)
    {
        Dispatcher.Invoke(() =>
        {
            VoiceStatusText.Text = status;
            var col = state switch
            {
                "listening" => System.Windows.Media.Color.FromRgb(56, 189, 248),
                "thinking" => System.Windows.Media.Color.FromRgb(245, 158, 11),
                "speaking" => System.Windows.Media.Color.FromRgb(16, 185, 129),
                _ => ParsePrimary(),
            };
            VoiceLosange.Background = new SolidColorBrush(col);
            VoiceGlowColor.Color = System.Windows.Media.Color.FromArgb(145, col.R, col.G, col.B);
            _mascot.SetState(state);

            var anim = new DoubleAnimation(state == "idle" ? 0.3 : 0.55, state == "idle" ? 0.6 : 1.0,
                TimeSpan.FromSeconds(state == "speaking" || state == "listening" ? 0.45 : 1.8))
            {
                AutoReverse = true,
                RepeatBehavior = RepeatBehavior.Forever
            };
            VoiceGlow.BeginAnimation(OpacityProperty, anim);
        });
    }

    private void OnVoiceStartStopClick(object sender, RoutedEventArgs e)
    {
        if (_voiceCallActive)
            _ = EndVoiceCallAsync();
        else
            _ = StartVoiceCallAsync();
    }

    private void OnVoiceEndClick(object sender, RoutedEventArgs e) => _ = EndVoiceCallAsync();

    private void OnVoiceMuteClick(object sender, RoutedEventArgs e)
    {
        _voiceMuted = !_voiceMuted;
        VoiceMuteBtn.Content = _voiceMuted ? "🔇 Muet" : "🎤 Micro ON";
        if (_voiceMuted) VoiceService.StopSpeaking();
    }

    private void OnVoiceOrbClick(object sender, MouseButtonEventArgs e)
    {
        if (_voiceCallActive)
            VoiceService.StopSpeaking();
        else
            _ = StartVoiceCallAsync();
    }

    private async Task StartVoiceCallAsync()
    {
        _voiceCallActive = true;
        _voiceMuted = false;
        VoiceMuteBtn.Content = "🎤 Micro ON";
        VoiceStartStopBtn.Content = "⏸ En cours...";
        VoiceReplyText.Text = "";
        VoiceTranscriptText.Text = "";
        var model = (ModelBox.SelectedItem as ModelOption)?.Id ?? _conf.Model;
        SetVoiceOrbState("thinking", "Connexion à Atlas...");
        _activeCallId = await KyroAgentService.StartCallAsync(_conf, model);

        while (_voiceCallActive)
        {
            if (_voiceMuted)
            {
                SetVoiceOrbState("idle", "Micro en pause");
                await Task.Delay(300);
                continue;
            }

            SetVoiceOrbState("listening", "Je t'écoute...");
            var (ok, heard) = await VoiceService.ListenOnceAsync(timeoutSeconds: 15);
            if (!_voiceCallActive) break;
            if (!ok || string.IsNullOrWhiteSpace(heard)) continue;

            VoiceTranscriptText.Text = $"« {heard} »";
            SetVoiceOrbState("thinking", "Réflexion...");
            var turn = await KyroAgentService.SendVoiceTurnAsync(_conf, _activeCallId, heard, model);
            if (!_voiceCallActive) break;

            if (!string.IsNullOrEmpty(turn.CallId)) _activeCallId = turn.CallId;
            var replyText = turn.Ok ? turn.Reply : (string.IsNullOrEmpty(turn.Error) ? "Erreur réseau" : turn.Error);
            VoiceReplyText.Text = replyText;
            AddBubble(heard, isUser: true);
            AddBubble(replyText, isUser: false);

            SetVoiceOrbState("speaking", $"{_conf.AgentName} parle... ({turn.LatencyMs} ms)");
            if (!string.IsNullOrEmpty(turn.AudioB64))
                await VoiceService.PlayMp3Base64Async(turn.AudioB64);
            else
                VoiceService.SpeakFallback(replyText);
        }
    }

    private async Task EndVoiceCallAsync()
    {
        if (!_voiceCallActive && string.IsNullOrEmpty(_activeCallId)) return;
        _voiceCallActive = false;
        VoiceService.StopSpeaking();
        VoiceStartStopBtn.Content = "▶ Démarrer l'appel";
        SetVoiceOrbState("thinking", "Génération du bilan et envoi sur Telegram...");

        var cid = _activeCallId;
        _activeCallId = "";
        var end = await KyroAgentService.EndCallAsync(_conf, cid);
        SetVoiceOrbState("idle", end.Ok && end.TurnsCount > 0
            ? (end.SentTelegram ? "Bilan + transcription envoyés sur Telegram !" : "Appel terminé (bilan généré).")
            : "Appel terminé.");

        if (!string.IsNullOrWhiteSpace(end.BilanText))
        {
            ShowPage(ChatPage, "Discussion");
            AddBubble($"📋 Bilan d'appel ({end.TurnsCount} échanges)\n\n{end.BilanText}", isUser: false, isSystem: true);
        }
    }

    // --- PC & SETTINGS HANDLERS ---
    private void OnRefreshAtlasClick(object sender, RoutedEventArgs e) => _ = RefreshAtlasAsync();

    private async void OnUpdateServerClick(object sender, RoutedEventArgs e)
    {
        PcAtlasInfoText.Text = "Mise à jour depuis GitHub en cours...";
        var (ok, msg) = await KyroAgentService.TriggerServerUpdateAsync(_conf);
        PcAtlasInfoText.Text = msg;
        if (ok) await Task.Delay(2500);
        await RefreshAtlasAsync();
    }

    private void OnMcpToggle(object sender, RoutedEventArgs e)
    {
        _conf.WindowsMcpEnabled = McpEnableCheck.IsChecked == true;
        _conf.Save();
        if (_conf.WindowsMcpEnabled) WindowsMcpBridge.Start(_conf);
        else WindowsMcpBridge.Stop();
        McpStatusText.Text = WindowsMcpBridge.IsRunning ? $"Actif sur http://127.0.0.1:{_conf.WindowsMcpPort}" : "Arrêté";
    }

    private void OnColorSwatchClick(object sender, RoutedEventArgs e)
    {
        if (sender is System.Windows.Controls.Button b && b.Tag is string hex)
        {
            _conf.MascotColor = hex;
            _conf.Save();
            RefreshBranding();
            _mascot.ApplyAppearance();
        }
    }

    private async void OnPreviewVoiceClick(object sender, RoutedEventArgs e)
    {
        if (SettingsVoiceBox.SelectedItem is VoiceOption v)
        {
            var mp3 = await KyroAgentService.PreviewVoiceAsync(_conf, v.Id);
            if (!string.IsNullOrEmpty(mp3))
                await VoiceService.PlayMp3Base64Async(mp3);
        }
    }

    private async void OnSaveSettingsClick(object sender, RoutedEventArgs e)
    {
        _conf.ServerUrl = ServerUrlBox.Text.Trim();
        _conf.ServerToken = ServerTokenBox.Text.Trim();
        _conf.AgentName = string.IsNullOrWhiteSpace(AgentNameBox.Text) ? "KYRO" : AgentNameBox.Text.Trim();
        _conf.ShowMascot = ShowMascotCheck.IsChecked == true;
        _conf.WakeWordEnabled = WakeWordCheck.IsChecked == true;
        _conf.VoiceReply = VoiceReplyCheck.IsChecked == true;
        _conf.ForwardTelegram = ForwardTgCheck.IsChecked == true;
        if (SettingsVoiceBox.SelectedItem is VoiceOption v) _conf.VoiceId = v.Id;
        _conf.Save();
        KyroConfig.SetStartupEnabled(StartupCheck.IsChecked == true);

        RefreshBranding();
        _mascot.ApplyAppearance();
        if (_conf.ShowMascot) _mascot.Show(); else _mascot.Hide();
        ConfigChanged?.Invoke();

        SettingsTestText.Text = "Test en cours...";
        var (ok, summary, ver) = await KyroAgentService.GetOverviewAsync(_conf);
        SettingsTestText.Foreground = new SolidColorBrush(ok
            ? System.Windows.Media.Color.FromRgb(16, 185, 129)
            : System.Windows.Media.Color.FromRgb(245, 158, 11));
        SettingsTestText.Text = ok ? $"Connecté ({summary} · agy {ver})" : $"Échec : {summary}";
        if (ok) await LoadVoicesAsync();
    }
}
