using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Speech.Recognition;
using System.Speech.Synthesis;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using Microsoft.Win32;

namespace KyroDesktop;

public sealed class KyroConfig
{
    public string AgentName { get; set; } = "KYRO";
    public string MascotColor { get; set; } = "#2563EB";
    public string Language { get; set; } = "fr";
    public bool VoiceReply { get; set; } = false;
    public string WorkspaceDir { get; set; } = "";
    public string ServerUrl { get; set; } = "";
    public string ServerToken { get; set; } = "";
    public string Model { get; set; } = "gemini-4-hydrogen-medium";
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
                if (cfg != null) return cfg;
            }
        }
        catch { }
        return new KyroConfig();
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

public sealed record ModelOption(string Label, string Id)
{
    public override string ToString() => Label;
}

public static class KyroAgentService
{
    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromSeconds(180) };

    public static readonly List<ModelOption> Models = new()
    {
        new("Gemini 4 Hydrogen", "gemini-4-hydrogen-medium"),
        new("Gemini 4 Neon", "gemini-4-neon-medium"),
        new("Gemini 4 Carbon", "gemini-4-carbon-medium"),
        new("Gemini Helium", "gemini-helium-high"),
        new("Orchestrator", "gemini-pro-orchestrator"),
        new("Claude Sonnet 5.5", "claude-sonnet-5-5-medium"),
    };

    public static string? FindAgyBinary()
    {
        var userProfile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        var candidates = new[]
        {
            Path.Combine(userProfile, "AppData", "Local", "agy", "bin", "agy.exe"),
            Path.Combine(userProfile, "AppData", "Local", "agy", "bin", "agy.cmd"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "agy", "bin", "agy.exe"),
        };
        foreach (var c in candidates)
        {
            if (File.Exists(c)) return c;
        }

        var pathEnv = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (var dir in pathEnv.Split(';', StringSplitOptions.RemoveEmptyEntries))
        {
            foreach (var exe in new[] { "agy.exe", "agy.cmd", "agy.bat" })
            {
                var p = Path.Combine(dir.Trim(), exe);
                if (File.Exists(p)) return p;
            }
        }
        return null;
    }

    public static async Task<(bool Ok, string Reply)> AskAsync(string prompt, string model, KyroConfig conf)
    {
        var configuredUrl = (conf.ServerUrl ?? "").Trim().TrimEnd('/');
        var targetUrl = string.IsNullOrEmpty(configuredUrl) ? "http://127.0.0.1:8766" : configuredUrl;

        // 1) Try remote server (or local bridge if running)
        try
        {
            using var req = new HttpRequestMessage(HttpMethod.Post, $"{targetUrl}/api/mobile/chat");
            if (!string.IsNullOrWhiteSpace(conf.ServerToken))
                req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", conf.ServerToken.Trim());

            var payload = JsonSerializer.Serialize(new { message = prompt, model });
            req.Content = new StringContent(payload, Encoding.UTF8, "application/json");

            using var resp = await Http.SendAsync(req);
            var body = await resp.Content.ReadAsStringAsync();
            if (resp.IsSuccessStatusCode)
            {
                using var doc = JsonDocument.Parse(body);
                var root = doc.RootElement;
                var ok = root.TryGetProperty("ok", out var okEl) && okEl.GetBoolean();
                var reply = root.TryGetProperty("reply", out var repEl) ? repEl.GetString() : null;
                var err = root.TryGetProperty("error", out var errEl) ? errEl.GetString() : null;
                return ok ? (true, reply ?? "Done.") : (false, err ?? "Agent error.");
            }
            if (!string.IsNullOrEmpty(configuredUrl))
                return (false, $"Server HTTP {(int)resp.StatusCode}");
        }
        catch (Exception ex)
        {
            if (!string.IsNullOrEmpty(configuredUrl))
                return (false, $"Connection failed: {ex.Message}");
        }

        // 2) Direct native local `agy` execution (with closed stdin so it never hangs)
        var agy = FindAgyBinary();
        if (agy == null)
        {
            return (false, "Antigravity CLI (agy) not found on this PC. Install agy or configure a remote server in Settings.");
        }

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
                psi.ArgumentList.Add("--print-timeout");
                psi.ArgumentList.Add("120s");
                if (!string.IsNullOrWhiteSpace(model))
                {
                    psi.ArgumentList.Add("--model");
                    psi.ArgumentList.Add(model);
                }

                using var proc = Process.Start(psi);
                if (proc == null) return (false, "Failed to start agy.");

                // Critical: close stdin immediately so agy never blocks waiting for input
                try { proc.StandardInput.Close(); } catch { }

                var stdoutTask = proc.StandardOutput.ReadToEndAsync();
                var stderrTask = proc.StandardError.ReadToEndAsync();
                if (!proc.WaitForExit(130_000))
                {
                    try { proc.Kill(true); } catch { }
                    return (false, "Timeout after 120s.");
                }

                var outText = stdoutTask.GetAwaiter().GetResult().Trim();
                var errText = stderrTask.GetAwaiter().GetResult().Trim();
                var final = !string.IsNullOrEmpty(outText) ? outText : (!string.IsNullOrEmpty(errText) ? errText : "Done.");
                return (proc.ExitCode == 0, final);
            }
            catch (Exception ex)
            {
                return (false, ex.Message);
            }
        });
    }
}

public static class VoiceService
{
    private static SpeechSynthesizer? _synth;

    public static void SpeakAsync(string text)
    {
        if (string.IsNullOrWhiteSpace(text)) return;
        Task.Run(() =>
        {
            try
            {
                _synth ??= new SpeechSynthesizer();
                _synth.SpeakAsyncCancelAll();
                var clean = text.Length > 500 ? text[..500] : text;
                _synth.SpeakAsync(clean);
            }
            catch { }
        });
    }

    public static Task<(bool Ok, string Text)> ListenOnceAsync()
    {
        return Task.Run(() =>
        {
            try
            {
                using var engine = new SpeechRecognitionEngine();
                engine.LoadGrammar(new DictationGrammar());
                engine.SetInputToDefaultAudioDevice();
                var result = engine.Recognize(TimeSpan.FromSeconds(10));
                if (result != null && !string.IsNullOrWhiteSpace(result.Text))
                    return (true, result.Text.Trim());
                return (false, "");
            }
            catch (Exception ex)
            {
                return (false, ex.Message);
            }
        });
    }
}
