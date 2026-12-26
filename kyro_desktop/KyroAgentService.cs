using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Runtime.InteropServices;
using System.Speech.Recognition;
using System.Speech.Synthesis;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Media;
using Microsoft.Win32;

namespace KyroDesktop;

public sealed class KyroConfig
{
    public string AgentName { get; set; } = "KYRO";
    public string MascotColor { get; set; } = "#2563EB";
    public string ThemeMode { get; set; } = "dark";
    public string Language { get; set; } = "fr-FR";
    public string VoiceId { get; set; } = "fr-FR-RemyMultilingualNeural";
    public string VoiceRate { get; set; } = "+6%";
    public bool VoiceReply { get; set; } = true;
    public bool ForwardTelegram { get; set; } = false;
    public bool ShowMascot { get; set; } = true;
    public bool WakeWordEnabled { get; set; } = false;
    public bool WindowsMcpEnabled { get; set; } = false;
    public int WindowsMcpPort { get; set; } = 8767;
    public string WindowsMcpToken { get; set; } = "";
    public string WorkspaceDir { get; set; } = "";
    public string ServerUrl { get; set; } = "";
    public string ServerToken { get; set; } = "";
    public string Model { get; set; } = "gemini-helium-high";
    public double? PosX { get; set; }
    public double? PosY { get; set; }

    private static string ConfigPath =>
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".kyro_companion.json");

    public static KyroConfig Load()
    {
        try
        {
            if (File.Exists(ConfigPath))
            {
                var json = File.ReadAllText(ConfigPath, Encoding.UTF8);
                var cfg = JsonSerializer.Deserialize<KyroConfig>(json, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });
                if (cfg != null)
                {
                    if (string.IsNullOrWhiteSpace(cfg.WindowsMcpToken))
                        cfg.WindowsMcpToken = Guid.NewGuid().ToString("N");
                    return cfg;
                }
            }
        }
        catch { }
        return new KyroConfig { WindowsMcpToken = Guid.NewGuid().ToString("N") };
    }

    public void Save()
    {
        try
        {
            var json = JsonSerializer.Serialize(this, new JsonSerializerOptions { WriteIndented = true });
            File.WriteAllText(ConfigPath, json, Encoding.UTF8);
        }
        catch { }
    }

    public static bool IsStartupEnabled()
    {
        try
        {
            using var key = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run", false);
            return key?.GetValue("KyroCompanion") != null;
        }
        catch { return false; }
    }

    public static void SetStartupEnabled(bool enabled)
    {
        try
        {
            using var key = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run", true);
            if (key == null) return;
            if (enabled)
            {
                var exe = Environment.ProcessPath;
                if (!string.IsNullOrEmpty(exe))
                    key.SetValue("KyroCompanion", $"\"{exe}\"");
            }
            else
            {
                key.DeleteValue("KyroCompanion", false);
            }
        }
        catch { }
    }
}

public sealed record ModelOption(string Label, string Id, string Subtitle = "")
{
    public override string ToString() => Label;
}

public sealed record VoiceOption(string Id, string Label, string Lang, string Desc)
{
    public override string ToString() => Label;
}

public sealed record ChatAttachmentDto(string Name, string MimeType, string DataB64);

public sealed record VoiceTurnResult(
    bool Ok,
    string CallId,
    string UserText,
    string Reply,
    string SpokenText,
    string AudioB64,
    string Voice,
    int LatencyMs,
    int TurnsCount,
    string Error);

public sealed record CallEndResult(
    bool Ok,
    string CallId,
    int DurationS,
    int TurnsCount,
    string BilanText,
    string TranscriptText,
    bool SentTelegram,
    string Error);

public static class KyroAgentService
{
    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromSeconds(180) };

    public static readonly List<ModelOption> Models = new()
    {
        new("Gemini Helium", "gemini-helium-high", "Rapide & efficace"),
        new("Gemini 4 Hydrogen", "gemini-4-hydrogen-medium", "Équilibré"),
        new("Gemini 4 Neon", "gemini-4-neon-medium", "Raisonnement rapide"),
        new("Gemini 4 Carbon", "gemini-4-carbon-medium", "Analyse profonde"),
        new("Orchestrator", "gemini-pro-orchestrator", "Planificateur + exécuteur"),
        new("Claude Sonnet 5.5", "claude-sonnet-5-5-medium", "Code & précision"),
    };

    public static readonly List<VoiceOption> FallbackVoices = new()
    {
        new("fr-FR-RemyMultilingualNeural", "Rémy (FR/EN)", "fr-FR", "Multilingue très naturel"),
        new("fr-FR-HenriNeural", "Henri (FR)", "fr-FR", "Naturel, clair et posé"),
        new("fr-FR-DeniseNeural", "Denise (FR)", "fr-FR", "Chaleureuse et fluide"),
        new("fr-FR-VivienneMultilingualNeural", "Vivienne (FR/EN)", "fr-FR", "Multilingue expressive"),
        new("fr-FR-EloiseNeural", "Éloïse (FR)", "fr-FR", "Jeune et dynamique"),
        new("en-US-AndrewMultilingualNeural", "Andrew (EN/FR)", "en-US", "Warm multilingual"),
        new("en-US-AvaMultilingualNeural", "Ava (EN/FR)", "en-US", "Crisp multilingual"),
        new("en-GB-RyanNeural", "Ryan (EN-GB)", "en-GB", "Calm British voice"),
    };

    private static string ResolveUrl(KyroConfig conf)
    {
        var raw = (conf.ServerUrl ?? "").Trim().TrimEnd('/');
        return string.IsNullOrEmpty(raw) ? "http://127.0.0.1:8766" : raw;
    }

    private static HttpRequestMessage BuildReq(HttpMethod method, string url, KyroConfig conf, object? body = null)
    {
        var req = new HttpRequestMessage(method, url);
        if (!string.IsNullOrWhiteSpace(conf.ServerToken))
            req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", conf.ServerToken.Trim());
        if (body != null)
            req.Content = new StringContent(JsonSerializer.Serialize(body), Encoding.UTF8, "application/json");
        return req;
    }

    public static async Task<(bool Ok, string Summary, string Version)> GetOverviewAsync(KyroConfig conf)
    {
        try
        {
            using var req = BuildReq(HttpMethod.Get, $"{ResolveUrl(conf)}/api/mobile/overview", conf);
            using var resp = await Http.SendAsync(req);
            var text = await resp.Content.ReadAsStringAsync();
            if (!resp.IsSuccessStatusCode) return (false, $"HTTP {(int)resp.StatusCode}", "");
            using var doc = JsonDocument.Parse(text);
            var root = doc.RootElement;
            var host = root.TryGetProperty("hostname", out var h) ? h.GetString() ?? "atlas" : "atlas";
            var cpu = root.TryGetProperty("cpu_percent", out var c) ? c.GetDouble() : 0;
            var ram = root.TryGetProperty("ram_used_percent", out var r) ? r.GetDouble() : 0;
            var ver = "";
            if (root.TryGetProperty("agy", out var agy) && agy.TryGetProperty("version", out var v))
                ver = v.GetString() ?? "";
            return (true, $"{host} · CPU {cpu:0}% · RAM {ram:0}%", ver);
        }
        catch (Exception ex)
        {
            return (false, ex.Message, "");
        }
    }

    public static async Task<(bool Ok, string Reply)> AskAsync(
        string prompt,
        string model,
        KyroConfig conf,
        List<ChatAttachmentDto>? attachments = null)
    {
        var configuredUrl = (conf.ServerUrl ?? "").Trim().TrimEnd('/');
        var targetUrl = ResolveUrl(conf);

        try
        {
            var attPayload = new List<object>();
            if (attachments != null)
            {
                foreach (var a in attachments)
                    attPayload.Add(new { name = a.Name, mime_type = a.MimeType, data_b64 = a.DataB64 });
            }

            using var req = BuildReq(HttpMethod.Post, $"{targetUrl}/api/mobile/chat", conf, new
            {
                message = prompt,
                model,
                send_telegram = conf.ForwardTelegram,
                attachments = attPayload,
            });

            using var resp = await Http.SendAsync(req);
            var body = await resp.Content.ReadAsStringAsync();
            if (resp.IsSuccessStatusCode)
            {
                using var doc = JsonDocument.Parse(body);
                var root = doc.RootElement;
                var ok = root.TryGetProperty("ok", out var okEl) && okEl.GetBoolean();
                var reply = root.TryGetProperty("reply", out var repEl) ? repEl.GetString() : null;
                var err = root.TryGetProperty("error", out var errEl) ? errEl.GetString() : null;
                return ok ? (true, reply ?? "C'est fait.") : (false, err ?? "Erreur agent.");
            }
            if (!string.IsNullOrEmpty(configuredUrl))
                return (false, $"Serveur HTTP {(int)resp.StatusCode}");
        }
        catch (Exception ex)
        {
            if (!string.IsNullOrEmpty(configuredUrl))
                return (false, $"Connexion impossible : {ex.Message}");
        }

        // Local agy CLI fallback when no remote server is configured
        var agy = FindAgyBinary();
        if (agy == null)
            return (false, "Atlas non configuré et agy introuvable sur ce PC. Va dans Paramètres.");

        return await Task.Run(() =>
        {
            try
            {
                var workDir = !string.IsNullOrWhiteSpace(conf.WorkspaceDir) && Directory.Exists(conf.WorkspaceDir)
                    ? conf.WorkspaceDir
                    : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
                var psi = new ProcessStartInfo
                {
                    FileName = agy,
                    WorkingDirectory = workDir,
                    RedirectStandardInput = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    StandardOutputEncoding = Encoding.UTF8,
                    StandardErrorEncoding = Encoding.UTF8,
                };
                psi.ArgumentList.Add("-p");
                psi.ArgumentList.Add(prompt);
                psi.ArgumentList.Add("--dangerously-skip-permissions");
                if (!string.IsNullOrWhiteSpace(model))
                {
                    psi.ArgumentList.Add("--model");
                    psi.ArgumentList.Add(model);
                }
                using var proc = Process.Start(psi);
                if (proc == null) return (false, "Impossible de lancer agy.");
                try { proc.StandardInput.Close(); } catch { }
                var outTask = proc.StandardOutput.ReadToEndAsync();
                var errTask = proc.StandardError.ReadToEndAsync();
                if (!proc.WaitForExit(130_000))
                {
                    try { proc.Kill(true); } catch { }
                    return (false, "Timeout après 120s.");
                }
                var txt = outTask.GetAwaiter().GetResult().Trim();
                if (string.IsNullOrEmpty(txt)) txt = errTask.GetAwaiter().GetResult().Trim();
                return (proc.ExitCode == 0, string.IsNullOrEmpty(txt) ? "C'est fait." : txt);
            }
            catch (Exception ex) { return (false, ex.Message); }
        });
    }

    public static async Task<List<VoiceOption>> FetchVoicesAsync(KyroConfig conf)
    {
        try
        {
            using var req = BuildReq(HttpMethod.Get, $"{ResolveUrl(conf)}/api/voice/voices", conf);
            using var resp = await Http.SendAsync(req);
            if (!resp.IsSuccessStatusCode) return FallbackVoices;
            using var doc = JsonDocument.Parse(await resp.Content.ReadAsStringAsync());
            if (!doc.RootElement.TryGetProperty("voices", out var arr) || arr.ValueKind != JsonValueKind.Array)
                return FallbackVoices;
            var list = new List<VoiceOption>();
            foreach (var el in arr.EnumerateArray())
            {
                var id = el.TryGetProperty("id", out var i) ? i.GetString() ?? "" : "";
                var label = el.TryGetProperty("label", out var l) ? l.GetString() ?? id : id;
                var lang = el.TryGetProperty("lang", out var lg) ? lg.GetString() ?? "" : "";
                var desc = el.TryGetProperty("desc", out var d) ? d.GetString() ?? "" : "";
                if (!string.IsNullOrEmpty(id)) list.Add(new VoiceOption(id, label, lang, desc));
            }
            return list.Count > 0 ? list : FallbackVoices;
        }
        catch { return FallbackVoices; }
    }

    public static async Task<string> PreviewVoiceAsync(KyroConfig conf, string voiceId)
    {
        return await SynthesizeTextAsync(conf, $"Salut ! Je suis {conf.AgentName}, prêt quand tu veux.", voiceId);
    }

    public static async Task<string> SynthesizeTextAsync(KyroConfig conf, string text, string? voiceId = null)
    {
        if (string.IsNullOrWhiteSpace(text)) return "";
        try
        {
            using var req = BuildReq(HttpMethod.Post, $"{ResolveUrl(conf)}/api/voice/preview", conf, new
            {
                voice = string.IsNullOrWhiteSpace(voiceId) ? conf.VoiceId : voiceId,
                rate = conf.VoiceRate,
                text = text.Length > 700 ? text[..700] : text
            });
            using var resp = await Http.SendAsync(req);
            if (!resp.IsSuccessStatusCode) return "";
            using var doc = JsonDocument.Parse(await resp.Content.ReadAsStringAsync());
            return doc.RootElement.TryGetProperty("audio_b64", out var b) ? b.GetString() ?? "" : "";
        }
        catch { return ""; }
    }

    public static async Task<string> StartCallAsync(KyroConfig conf, string model)
    {
        try
        {
            using var req = BuildReq(HttpMethod.Post, $"{ResolveUrl(conf)}/api/voice/call/start", conf, new
            {
                agent_name = conf.AgentName,
                model,
                voice = conf.VoiceId,
                rate = conf.VoiceRate,
                source = "windows_desktop"
            });
            using var resp = await Http.SendAsync(req);
            if (!resp.IsSuccessStatusCode) return "";
            using var doc = JsonDocument.Parse(await resp.Content.ReadAsStringAsync());
            return doc.RootElement.TryGetProperty("call_id", out var cid) ? cid.GetString() ?? "" : "";
        }
        catch { return ""; }
    }

    public static async Task<VoiceTurnResult> SendVoiceTurnAsync(KyroConfig conf, string callId, string userText, string model)
    {
        try
        {
            using var req = BuildReq(HttpMethod.Post, $"{ResolveUrl(conf)}/api/voice/turn", conf, new
            {
                call_id = string.IsNullOrEmpty(callId) ? null : callId,
                text = userText,
                language = conf.Language,
                model,
                voice = conf.VoiceId,
                rate = conf.VoiceRate,
                return_audio = true,
                agent_name = conf.AgentName,
                source = "windows_desktop"
            });
            using var resp = await Http.SendAsync(req);
            var raw = await resp.Content.ReadAsStringAsync();
            if (!resp.IsSuccessStatusCode)
                return new VoiceTurnResult(false, callId, userText, "", "", "", conf.VoiceId, 0, 0, $"HTTP {(int)resp.StatusCode}");
            using var doc = JsonDocument.Parse(raw);
            var r = doc.RootElement;
            return new VoiceTurnResult(
                Ok: r.TryGetProperty("ok", out var ok) && ok.GetBoolean(),
                CallId: r.TryGetProperty("call_id", out var cid) ? cid.GetString() ?? callId : callId,
                UserText: r.TryGetProperty("user_text", out var ut) ? ut.GetString() ?? userText : userText,
                Reply: r.TryGetProperty("reply", out var rp) ? rp.GetString() ?? "" : "",
                SpokenText: r.TryGetProperty("spoken_text", out var sp) ? sp.GetString() ?? "" : "",
                AudioB64: r.TryGetProperty("audio_b64", out var ab) ? ab.GetString() ?? "" : "",
                Voice: r.TryGetProperty("voice", out var vc) ? vc.GetString() ?? conf.VoiceId : conf.VoiceId,
                LatencyMs: r.TryGetProperty("latency_ms", out var lm) ? lm.GetInt32() : 0,
                TurnsCount: r.TryGetProperty("turns_count", out var tc) ? tc.GetInt32() : 0,
                Error: r.TryGetProperty("error", out var er) ? er.GetString() ?? "" : ""
            );
        }
        catch (Exception ex)
        {
            return new VoiceTurnResult(false, callId, userText, "", "", "", conf.VoiceId, 0, 0, ex.Message);
        }
    }

    public static async Task<CallEndResult> EndCallAsync(KyroConfig conf, string callId)
    {
        if (string.IsNullOrEmpty(callId))
            return new CallEndResult(true, "", 0, 0, "", "", false, "");
        try
        {
            using var req = BuildReq(HttpMethod.Post, $"{ResolveUrl(conf)}/api/voice/call/end", conf, new
            {
                call_id = callId,
                send_telegram = true
            });
            using var resp = await Http.SendAsync(req);
            var raw = await resp.Content.ReadAsStringAsync();
            if (!resp.IsSuccessStatusCode)
                return new CallEndResult(false, callId, 0, 0, "", "", false, $"HTTP {(int)resp.StatusCode}");
            using var doc = JsonDocument.Parse(raw);
            var r = doc.RootElement;
            return new CallEndResult(
                Ok: r.TryGetProperty("ok", out var ok) && ok.GetBoolean(),
                CallId: callId,
                DurationS: r.TryGetProperty("duration_s", out var ds) ? ds.GetInt32() : 0,
                TurnsCount: r.TryGetProperty("turns_count", out var tc) ? tc.GetInt32() : 0,
                BilanText: r.TryGetProperty("bilan_text", out var bt) ? bt.GetString() ?? "" : "",
                TranscriptText: r.TryGetProperty("transcript_text", out var tt) ? tt.GetString() ?? "" : "",
                SentTelegram: r.TryGetProperty("sent_telegram", out var st) && st.GetBoolean(),
                Error: ""
            );
        }
        catch (Exception ex)
        {
            return new CallEndResult(false, callId, 0, 0, "", "", false, ex.Message);
        }
    }

    public static async Task<(bool Ok, string Message)> TriggerServerUpdateAsync(KyroConfig conf)
    {
        try
        {
            using var req = BuildReq(HttpMethod.Post, $"{ResolveUrl(conf)}/api/server/agent/update", conf);
            using var resp = await Http.SendAsync(req);
            var raw = await resp.Content.ReadAsStringAsync();
            return (resp.IsSuccessStatusCode, resp.IsSuccessStatusCode ? "Mise à jour GitHub déclenchée sur Atlas !" : $"HTTP {(int)resp.StatusCode}: {raw}");
        }
        catch (Exception ex) { return (false, ex.Message); }
    }

    public static string? FindAgyBinary()
    {
        var up = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        foreach (var c in new[]
        {
            Path.Combine(up, "AppData", "Local", "agy", "bin", "agy.exe"),
            Path.Combine(up, "AppData", "Local", "agy", "bin", "agy.cmd"),
        })
            if (File.Exists(c)) return c;

        foreach (var dir in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';', StringSplitOptions.RemoveEmptyEntries))
            foreach (var exe in new[] { "agy.exe", "agy.cmd", "agy.bat" })
            {
                var p = Path.Combine(dir.Trim(), exe);
                if (File.Exists(p)) return p;
            }
        return null;
    }
}

public static class VoiceService
{
    private static SpeechSynthesizer? _synth;
    private static MediaPlayer? _player;
    private static string? _tempAudioPath;
    private static SpeechRecognitionEngine? _wakeEngine;

    public static event Action? WakeWordDetected;

    public static void StopSpeaking()
    {
        try
        {
            System.Windows.Application.Current?.Dispatcher.Invoke(() =>
            {
                _player?.Stop();
                _player?.Close();
            });
        }
        catch { }
        try { _synth?.SpeakAsyncCancelAll(); } catch { }
    }

    public static Task PlayMp3Base64Async(string b64, Action? onFinished = null)
    {
        var tcs = new TaskCompletionSource();
        if (string.IsNullOrWhiteSpace(b64))
        {
            onFinished?.Invoke();
            tcs.TrySetResult();
            return tcs.Task;
        }
        try
        {
            var bytes = Convert.FromBase64String(b64);
            var tmp = Path.Combine(Path.GetTempPath(), $"kyro_tts_{Guid.NewGuid():N}.mp3");
            File.WriteAllBytes(tmp, bytes);

            System.Windows.Application.Current?.Dispatcher.Invoke(() =>
            {
                try
                {
                    if (_tempAudioPath != null && File.Exists(_tempAudioPath))
                        try { File.Delete(_tempAudioPath); } catch { }
                    _tempAudioPath = tmp;

                    _player?.Close();
                    _player = new MediaPlayer();
                    _player.MediaEnded += (_, _) =>
                    {
                        onFinished?.Invoke();
                        tcs.TrySetResult();
                    };
                    _player.MediaFailed += (_, _) =>
                    {
                        onFinished?.Invoke();
                        tcs.TrySetResult();
                    };
                    _player.Open(new Uri(tmp));
                    _player.Play();
                }
                catch
                {
                    onFinished?.Invoke();
                    tcs.TrySetResult();
                }
            });
        }
        catch
        {
            onFinished?.Invoke();
            tcs.TrySetResult();
        }
        return tcs.Task;
    }

    public static void SpeakFallback(string text, Action? onFinished = null)
    {
        if (string.IsNullOrWhiteSpace(text))
        {
            onFinished?.Invoke();
            return;
        }
        Task.Run(() =>
        {
            try
            {
                _synth ??= new SpeechSynthesizer();
                _synth.SpeakAsyncCancelAll();
                var clean = text.Length > 500 ? text[..500] : text;
                _synth.Speak(clean);
            }
            catch { }
            finally { onFinished?.Invoke(); }
        });
    }

    public static Task<(bool Ok, string Text)> ListenOnceAsync(int timeoutSeconds = 12)
    {
        return Task.Run(() =>
        {
            try
            {
                using var rec = new SpeechRecognitionEngine();
                rec.LoadGrammar(new DictationGrammar());
                rec.SetInputToDefaultAudioDevice();
                rec.BabbleTimeout = TimeSpan.FromSeconds(timeoutSeconds);
                rec.InitialSilenceTimeout = TimeSpan.FromSeconds(timeoutSeconds);
                var result = rec.Recognize(TimeSpan.FromSeconds(timeoutSeconds + 2));
                if (result == null || string.IsNullOrWhiteSpace(result.Text))
                    return (false, "");
                return (true, result.Text.Trim());
            }
            catch (Exception ex)
            {
                return (false, ex.Message);
            }
        });
    }

    public static void ConfigureWakeWord(bool enabled, string agentName)
    {
        StopWakeWord();
        if (!enabled) return;
        var clean = string.IsNullOrWhiteSpace(agentName) ? "KYRO" : agentName.Trim();
        try
        {
            var eng = new SpeechRecognitionEngine();
            var choices = new Choices(clean, $"Hey {clean}", $"Salut {clean}", $"Dis {clean}", $"Ok {clean}");
            var gb = new GrammarBuilder(choices);
            eng.LoadGrammar(new Grammar(gb));
            eng.SetInputToDefaultAudioDevice();
            eng.SpeechRecognized += (_, e) =>
            {
                if (e.Result.Confidence >= 0.58f)
                    WakeWordDetected?.Invoke();
            };
            eng.RecognizeAsync(RecognizeMode.Multiple);
            _wakeEngine = eng;
        }
        catch { }
    }

    public static void StopWakeWord()
    {
        try
        {
            _wakeEngine?.RecognizeAsyncCancel();
            _wakeEngine?.Dispose();
        }
        catch { }
        _wakeEngine = null;
    }
}

/// <summary>
/// Optional local Windows MCP HTTP bridge allowing your Atlas agent to view your screen,
/// click buttons, type text, open apps, and browse files when enabled.
/// </summary>
public static class WindowsMcpBridge
{
    private static HttpListener? _listener;
    private static CancellationTokenSource? _cts;
    public static bool IsRunning => _listener?.IsListening == true;

    [DllImport("user32.dll")]
    private static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")]
    private static extern void mouse_event(uint dwFlags, int dx, int dy, uint dwData, int dwExtraInfo);
    private const uint MOUSEEVENTF_LEFTDOWN = 0x0002;
    private const uint MOUSEEVENTF_LEFTUP = 0x0004;

    public static string CaptureScreenshotBase64()
    {
        var bounds = System.Windows.Forms.Screen.PrimaryScreen?.Bounds ?? new Rectangle(0, 0, 1920, 1080);
        using var bmp = new Bitmap(bounds.Width, bounds.Height);
        using (var g = Graphics.FromImage(bmp))
            g.CopyFromScreen(bounds.Location, System.Drawing.Point.Empty, bounds.Size);
        using var ms = new MemoryStream();
        bmp.Save(ms, ImageFormat.Png);
        return Convert.ToBase64String(ms.ToArray());
    }

    public static void Start(KyroConfig conf)
    {
        Stop();
        if (!conf.WindowsMcpEnabled) return;
        try
        {
            _cts = new CancellationTokenSource();
            _listener = new HttpListener();
            _listener.Prefixes.Add($"http://127.0.0.1:{conf.WindowsMcpPort}/");
            _listener.Start();
            var token = conf.WindowsMcpToken;
            var ct = _cts.Token;
            _ = Task.Run(async () =>
            {
                while (!ct.IsCancellationRequested && _listener?.IsListening == true)
                {
                    try
                    {
                        var ctx = await _listener.GetContextAsync();
                        _ = HandleRequestAsync(ctx, token);
                    }
                    catch { break; }
                }
            }, ct);
        }
        catch { }
    }

    public static void Stop()
    {
        try { _cts?.Cancel(); } catch { }
        try { _listener?.Stop(); _listener?.Close(); } catch { }
        _listener = null;
    }

    private static async Task HandleRequestAsync(HttpListenerContext ctx, string expectedToken)
    {
        try
        {
            var path = ctx.Request.Url?.AbsolutePath ?? "/";
            if (path == "/ping")
            {
                await WriteJsonAsync(ctx, 200, new { ok = true, service = "kyro-windows-mcp", host = Environment.MachineName });
                return;
            }
            var auth = ctx.Request.Headers["Authorization"] ?? "";
            if (!auth.StartsWith("Bearer ", StringComparison.OrdinalIgnoreCase) ||
                auth[7..].Trim() != expectedToken)
            {
                await WriteJsonAsync(ctx, 401, new { ok = false, error = "Unauthorized" });
                return;
            }
            using var sr = new StreamReader(ctx.Request.InputStream, Encoding.UTF8);
            var bodyStr = await sr.ReadToEndAsync();
            using var doc = string.IsNullOrWhiteSpace(bodyStr) ? null : JsonDocument.Parse(bodyStr);

            if (path == "/screenshot")
            {
                await WriteJsonAsync(ctx, 200, new { ok = true, image_b64 = CaptureScreenshotBase64(), mime = "image/png" });
            }
            else if (path == "/click" && doc != null)
            {
                int x = doc.RootElement.GetProperty("x").GetInt32();
                int y = doc.RootElement.GetProperty("y").GetInt32();
                SetCursorPos(x, y);
                mouse_event(MOUSEEVENTF_LEFTDOWN, x, y, 0, 0);
                mouse_event(MOUSEEVENTF_LEFTUP, x, y, 0, 0);
                await WriteJsonAsync(ctx, 200, new { ok = true, clicked = new { x, y } });
            }
            else if (path == "/open" && doc != null)
            {
                var target = doc.RootElement.GetProperty("target").GetString() ?? "";
                Process.Start(new ProcessStartInfo(target) { UseShellExecute = true });
                await WriteJsonAsync(ctx, 200, new { ok = true, opened = target });
            }
            else if (path == "/files/list")
            {
                var dir = doc?.RootElement.TryGetProperty("path", out var p) == true
                    ? p.GetString() ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
                    : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
                var entries = new List<object>();
                foreach (var d in Directory.GetDirectories(dir))
                    entries.Add(new { name = Path.GetFileName(d), is_dir = true });
                foreach (var f in Directory.GetFiles(dir))
                    entries.Add(new { name = Path.GetFileName(f), is_dir = false });
                await WriteJsonAsync(ctx, 200, new { ok = true, path = dir, entries });
            }
            else
            {
                await WriteJsonAsync(ctx, 404, new { ok = false, error = "Unknown endpoint" });
            }
        }
        catch (Exception ex)
        {
            await WriteJsonAsync(ctx, 500, new { ok = false, error = ex.Message });
        }
    }

    private static async Task WriteJsonAsync(HttpListenerContext ctx, int status, object payload)
    {
        var json = JsonSerializer.Serialize(payload);
        var buf = Encoding.UTF8.GetBytes(json);
        ctx.Response.StatusCode = status;
        ctx.Response.ContentType = "application/json";
        ctx.Response.ContentLength64 = buf.Length;
        await ctx.Response.OutputStream.WriteAsync(buf);
        ctx.Response.Close();
    }
}
