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
    private Point _pressScreen;
    private Point _winOrigin;
    private string _state = "idle";

    public event Action? ToggleCommandRequested;
    public event Action? VoiceRequested;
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
            Left = area.Right - Width - 24;
            Top = area.Bottom - Height - 24;
        }
    }

    public void ApplyAppearance()
    {
        SetState(_state);
    }

    private Color ParsePrimary()
    {
        try
        {
            var c = (Color)ColorConverter.ConvertFromString(_conf.MascotColor ?? "#2563EB");
            return c;
        }
        catch
        {
            return Color.FromRgb(37, 99, 235);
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
            Color col = state switch
            {
                "listening" => Color.FromRgb(56, 189, 248),
                "thinking" => Color.FromRgb(56, 189, 248),
                "error" => Color.FromRgb(245, 158, 11),
                _ => ParsePrimary(),
            };

            LosangeShape.Background = new SolidColorBrush(col);
            GlowCenter.Color = Color.FromArgb(state == "idle" ? (byte)115 : (byte)175, col.R, col.G, col.B);

            if (state == "listening" || state == "thinking")
                StartPulseAnimation(TimeSpan.FromSeconds(0.6), 0.45, 0.95);
            else if (state == "error")
                StartPulseAnimation(TimeSpan.FromSeconds(1.4), 0.4, 0.8);
            else
                StartPulseAnimation(TimeSpan.FromSeconds(2.4), 0.3, 0.65);
        });
    }

    private Point GetScreenPoint(MouseEventArgs e) => PointToScreen(e.GetPosition(this));

    private void OnMouseDown(object sender, MouseButtonEventArgs e)
    {
        _pressed = true;
        _dragging = false;
        _pressScreen = GetScreenPoint(e);
        _winOrigin = new Point(Left, Top);
        CaptureMouse();
    }

    private void OnMouseMove(object sender, MouseEventArgs e)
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
            ToggleCommandRequested?.Invoke();
        }
        _dragging = false;
    }

    private void OnMouseEnter(object sender, MouseEventArgs e)
    {
        MascotBody.RenderTransform = new ScaleTransform(1.06, 1.06);
    }

    private void OnMouseLeave(object sender, MouseEventArgs e)
    {
        MascotBody.RenderTransform = Transform.Identity;
    }

    private void OnMenuOpen(object sender, RoutedEventArgs e) => ToggleCommandRequested?.Invoke();
    private void OnMenuVoice(object sender, RoutedEventArgs e) => VoiceRequested?.Invoke();
    private void OnMenuSettings(object sender, RoutedEventArgs e) => SettingsRequested?.Invoke();
    private void OnMenuQuit(object sender, RoutedEventArgs e) => QuitRequested?.Invoke();
}
