using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace KakaoTheme.Gui;

public record Issue(string Key, string Code, string Text, string? With, double Ratio);

public record FileEntry(string? Path, bool Exists);

/// <summary>The worker's `state` object, parsed tolerantly: a missing or null field is a default, never an exception.</summary>
public sealed class FormState
{
    /// <summary>Dir: the saved theme folder (empty for a theme never saved). Work: the working copy every edit goes to.</summary>
    public string Dir = "", Work = "", Id = "", Apk = "", HandmadeSource = "";
    public bool Ok, ApkExists, Dirty;
    public JsonNode? Form;
    public Dictionary<string, FileEntry> Files = new();
    public List<Issue> Errors = new(), Warnings = new();

    public static FormState? FromJson(JsonNode? node)
    {
        if (node is not JsonObject r) return null;
        var s = new FormState
        {
            Dir = Str(r["dir"]), Work = Str(r["work"]), Id = Str(r["id"]), Apk = Str(r["apk"]), HandmadeSource = Str(r["handmade_source"]),
            Ok = Bool(r["ok"]), ApkExists = Bool(r["apk_exists"]), Dirty = Bool(r["dirty"]),
            Form = r["form"],
        };
        if (r["files"] is JsonObject files)
            foreach (var (k, v) in files)
                s.Files[k] = new FileEntry(v?["path"] is JsonValue p && p.TryGetValue<string>(out var ps) ? ps : null, Bool(v?["exists"]));
        s.Errors = Issues(r["errors"]);
        s.Warnings = Issues(r["warnings"]);
        return s;
    }

    static bool Bool(JsonNode? n) => n is JsonValue v && v.TryGetValue<bool>(out var b) && b;

    static List<Issue> Issues(JsonNode? n)
    {
        var l = new List<Issue>();
        if (n is JsonArray a)
            foreach (var i in a)
                if (i is JsonObject o)
                    l.Add(new Issue(Str(o["key"]), Str(o["code"]), Str(o["text"]), o["with"] is { } w ? Str(w) : null, Num(o["ratio"])));
        return l;
    }

    static string Str(JsonNode? n) => n is JsonValue v && v.TryGetValue<string>(out var s) ? s : "";

    static double Num(JsonNode? n)
    {
        if (n is not JsonValue v) return 0;
        if (v.TryGetValue<double>(out var d)) return d;
        return v.TryGetValue<int>(out var i) ? i : 0;
    }

    /// <summary>A form value by dotted path ("colors.bg", "bubble.x", "passcode.2"); null when absent.</summary>
    public JsonNode? At(string path)
    {
        var n = Form;
        foreach (var seg in path.Split('.'))
            n = n switch
            {
                JsonObject o => o[seg],
                JsonArray a when int.TryParse(seg, out var i) && i >= 0 && i < a.Count => a[i],
                _ => null,
            };
        return n;
    }

    public string GetStr(string path, string def = "") => At(path) is JsonValue v && v.TryGetValue<string>(out var s) ? s : def;
    public double GetNum(string path, double def = 0) => At(path) is { } n && n is JsonValue ? Num(n) : def;
    public bool GetBool(string path, bool def = false) => At(path) is JsonValue v && v.TryGetValue<bool>(out var b) ? b : def;
    public double[] GetNums(string path) => At(path) is JsonArray a ? a.Select(Num).ToArray() : [];
    public FileEntry File(string key) => Files.TryGetValue(key, out var f) ? f : new FileEntry(null, false);
    public bool HasImage(string key) => File(key).Path != null;

    /// <summary>The theme's name for the top bar: Korean or English title, else the id.</summary>
    public string Title(string lang)
    {
        var a = GetStr("title." + lang).Trim();
        var b = GetStr("title." + (lang == "ko" ? "en" : "ko")).Trim();
        return a.Length > 0 ? a : b.Length > 0 ? b : Id;
    }
}

/// <summary>Bridge to the Python builder: every theme rule lives there, this only starts it and reads what it prints.</summary>
public static class Builder
{
    public static string? Root { get; } = FindRoot();

    /// <summary>The one folder for everything the app downloads, makes or keeps (CLAUDE.md: data/ next to the exe).</summary>
    public static string Data => Path.Combine(Root ?? AppContext.BaseDirectory, "data");

    /// <summary>The portable Python Setup fetched when it is there, else whatever `python` is on PATH.</summary>
    public static string Python
    {
        get
        {
            var p = Path.Combine(Data, "tools", "python", "python.exe");
            return File.Exists(p) ? p : "python";
        }
    }

    // One-shot Python calls (builds, installs, tool setup) run one at a time. The resident worker (Worker.cs) is its own
    // process with one request in flight, and edits only its working copy, so it does not wait here.
    static readonly SemaphoreSlim Gate = new(1, 1);

    static string? FindRoot()
    {
        for (var d = new DirectoryInfo(AppContext.BaseDirectory); d != null; d = d.Parent)
            if (File.Exists(Path.Combine(d.FullName, "kakaotheme", "__main__.py"))) return d.FullName;
        return null;
    }

    public static async Task<(int exit, string stdout, string stderr)> RunPython(IEnumerable<string> args, Action<string>? onLine = null,
                                                                                bool toolEnv = false)
    {
        await Gate.WaitAsync();
        try
        {
            var psi = new ProcessStartInfo(Python)
            {
                WorkingDirectory = Root ?? AppContext.BaseDirectory,
                CreateNoWindow = true,
                UseShellExecute = false,
                RedirectStandardInput = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8,
                StandardErrorEncoding = Encoding.UTF8,
            };
            foreach (var a in args) psi.ArgumentList.Add(a);
            if (toolEnv) Setup.ToolEnv(psi);
            var so = new StringBuilder();
            var se = new StringBuilder();
            try
            {
                using var p = Process.Start(psi)!;
                p.StandardInput.Close();
                await Task.WhenAll(Pump(p.StandardOutput, onLine, so), Pump(p.StandardError, onLine, se));
                await p.WaitForExitAsync();
                return (p.ExitCode, so.ToString(), se.ToString());
            }
            catch (Win32Exception)
            {
                return (-1, "", Loc.T("err_no_python"));
            }
        }
        finally { Gate.Release(); }
    }

    internal static async Task Pump(StreamReader r, Action<string>? onLine, StringBuilder? sink)
    {
        string? line;
        while ((line = await r.ReadLineAsync()) != null)
        {
            sink?.AppendLine(line);
            onLine?.Invoke(line);
        }
    }

    /// <summary>The builder's own entry point: -I ignores PYTHON* env vars, so UTF-8 pipes and unbuffered
    /// output (a live build log) come as options -X utf8 and -u.</summary>
    public static Task<(int exit, string stdout, string stderr)> RunMain(IEnumerable<string> args, Action<string>? onLine = null) =>
        RunPython(["-I", "-X", "utf8", "-u", Path.Combine(Root!, "kakaotheme", "__main__.py"), .. args], onLine);
}
