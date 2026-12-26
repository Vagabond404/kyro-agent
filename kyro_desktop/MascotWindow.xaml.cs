using System;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;

namespace KyroDesktop;

public partial class MascotWindow : Window
{
    private readonly KyroConfig _conf;
    private bool _dragging;
    private bool _pressed;
    private System.Windows.Point _pressScreen;
    private System.Windows.Point _winOrigin;
    private string _state = "idle";

    public event Action? OpenStudioRequested;
    public event Action? VoiceRequested;
    public event Action? HideRequested;
    public event Action? SettingsRequested;
    public event Action? QuitRequested;

    public MascotWindow(KyroConfig conf)
    {
        InitializeComponent();
        _conf = conf;
        PlaceInitial();
        ApplyAppearance();
    }

    private void PlaceInitial()
    {
        var area = SystemParameters.WorkArea;
        if (_conf.PosX.HasValue && _conf.PosY.HasValue)
        {
            Left = Math.Max(area.Left, Math.Min(_conf.PosX.Value, area.Right - Width));
            Top = Math.Max(area.Top, Math.Min(_conf.PosY.Value, area.Bottom - Height));
        }
        else
        {
            Left = area.Right - Width - 22;
            Top = area.Bottom - Height - 20;
        }
    }

    public void ApplyAppearance()
    {
        NameText.Text = string.IsNullOrWhiteSpace(_conf.AgentName) ? "KYRO" : _conf.AgentName.Trim();
        SetState(_state);
    }

    private System.Windows.Media.Color ParsePrimary()
    {
        try
        {
            return (System.Windows.Media.Color)System.Windows.Media.ColorConverter.ConvertFromString(_conf.MascotColor ?? "#2563EB");
        }
        catch
        {
            return System.Windows.Media.Color.FromRgb(37, 99, 235);
        }
    }

    private void StartPulseAnimation(TimeSpan duration, double from, double to)
    {
        var anim = new DoubleAnimation(from, to, duration)
        {
            AutoReverse = true,
            RepeatBehavior = RepeatBehavior.Forever,
            EasingFunction = new SineEase { EasingMode = EasingMode.EaseInOut }
        };
        GlowEllipse.BeginAnimation(OpacityProperty, anim);
    }

    public void SetState(string state)
    {
        _state = state;
        Dispatcher.Invoke(() =>
        {
            var col = state switch
            {
                "listening" => System.Windows.Media.Color.FromRgb(56, 189, 248),
                "thinking" => System.Windows.Media.Color.FromRgb(56, 189, 248),
                "speaking" => System.Windows.Media.Color.FromRgb(16, 185, 129),
                "error" => System.Windows.Media.Color.FromRgb(245, 158, 11),
                _ => ParsePrimary(),
            };

            LosangeShape.Background = new SolidColorBrush(col);
            GlowCenter.Color = System.Windows.Media.Color.FromArgb(state == "idle" ? (byte)115 : (byte)190, col.R, col.G, col.B);

            if (state == "listening" || state == "speaking")
                StartPulseAnimation(TimeSpan.FromSeconds(0.45), 0.5, 1.0);
            else if (state == "thinking")
                StartPulseAnimation(TimeSpan.FromSeconds(0.7), 0.4, 0.9);
            else if (state == "error")
                StartPulseAnimation(TimeSpan.FromSeconds(1.2), 0.35, 0.85);
            else
                StartPulseAnimation(TimeSpan.FromSeconds(2.5), 0.28, 0.62);
        });
    }

    private System.Windows.Point GetScreenPoint(System.Windows.Input.MouseEventArgs e) => PointToScreen(e.GetPosition(this));

    private void OnMouseDown(object sender, MouseButtonEventArgs e)
    {
        _pressed = true;
        _dragging = false;
        _pressScreen = GetScreenPoint(e);
        _winOrigin = new System.Windows.Point(Left, Top);
        CaptureMouse();
    }

    private void OnMouseMove(object sender, System.Windows.Input.MouseEventArgs e)
    {
        if (!_pressed) return;
        var curr = GetScreenPoint(e);
        var dx = curr.X - _pressScreen.X;
        var dy = curr.Y - _pressScreen.Y;
        if (!_dragging && (Math.Abs(dx) > 5 || Math.Abs(dy) > 5))
            _dragging = true;
        if (_dragging)
        {
            var source = PresentationSource.FromVisual(this);
            double scaleX = source?.CompositionTarget?.TransformFromDevice.M11 ?? 1.0;
            double scaleY = source?.CompositionTarget?.TransformFromDevice.M22 ?? 1.0;
            Left = _winOrigin.X + dx * scaleX;
            Top = _winOrigin.Y + dy * scaleY;
        }
    }

    private void OnMouseUp(object sender, MouseButtonEventArgs e)
    {
        if (!_pressed) return;
        _pressed = false;
        ReleaseMouseCapture();
        if (_dragging)
        {
            _conf.PosX = Left;
            _conf.PosY = Top;
            _conf.Save();
        }
        else
        {
            OpenStudioRequested?.Invoke();
        }
        _dragging = false;
    }

    private void OnMouseEnter(object sender, System.Windows.Input.MouseEventArgs e)
    {
        MascotBody.RenderTransform = new ScaleTransform(1.07, 1.07);
        NamePill.BeginAnimation(OpacityProperty, new DoubleAnimation(1.0, TimeSpan.FromMilliseconds(160)));
    }

    private void OnMouseLeave(object sender, System.Windows.Input.MouseEventArgs e)
    {
        MascotBody.RenderTransform = Transform.Identity;
        NamePill.BeginAnimation(OpacityProperty, new DoubleAnimation(0.0, TimeSpan.FromMilliseconds(220)));
    }

    private void OnMenuOpen(object sender, RoutedEventArgs e) => OpenStudioRequested?.Invoke();
    private void OnMenuVoice(object sender, RoutedEventArgs e) => VoiceRequested?.Invoke();
    private void OnMenuHide(object sender, RoutedEventArgs e) => HideRequested?.Invoke();
    private void OnMenuSettings(object sender, RoutedEventArgs e) => SettingsRequested?.Invoke();
    private void OnMenuQuit(object sender, RoutedEventArgs e) => QuitRequested?.Invoke();
}
