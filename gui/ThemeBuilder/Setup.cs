using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Xml.Linq;

namespace KakaoTheme.Gui;

public record Req(bool Ok, string Detail);

/// <summary>Where an installer reports: log lines, the current phase, and progress (null = unknown length).</summary>
public record Sink(Action<string> Log, Action<string> Phase, Action<double?> Progress);

/// <summary>The maths of the one "getting ready" bar: the three requirements weigh what they download (MB), so the bar
/// moves at the speed of the bytes and not by thirds.</summary>
public static class Ready
{
    public static readonly double[] Weights = [50, 200, 130];   // Python, Java, Android

    /// <summary>0 to 100 from how much of each requirement is done (0 to 1, in Weights order).</summary>
    public static double Percent(double python, double java, double android)
    {
        double[] done = [python, java, android];
        double sum = 0;
        for (var i = 0; i < Weights.Length; i++) sum += Weights[i] * Math.Clamp(done[i], 0, 1);
        return sum * 100 / Weights.Sum();
    }
}

/// <summary>Getting ready: what the builder needs (Python with Pillow and numpy, a JDK, the Android build tools),
/// how to tell they are there, and how to fetch them. All network code of the app is in this file; every
/// download and every file it makes goes under data/tools/ (CLAUDE.md: nothing in %TEMP% or %APPDATA%).</summary>
public static class Setup
{
    const string PythonUrl = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip";
    const string GetPipUrl = "https://bootstrap.pypa.io/get-pip.py";
    const string JdkUrl = "https://aka.ms/download-jdk/microsoft-jdk-21-windows-x64.zip";
    const string AndroidRepo = "https://dl.google.com/android/repository/";

    public static string Tools => Path.Combine(Builder.Data, "tools");
    static string Downloads => Path.Combine(Tools, "downloads");

    public static Req Python { get; private set; } = new(false, "");
    public static Req Java { get; private set; } = new(false, "");
    public static Req Android { get; private set; } = new(false, "");
    public static bool AllOk => Python.Ok && Java.Ok && Android.Ok;
    public static event Action? Changed;

    static readonly HttpClient Http = CreateHttp();

    static HttpClient CreateHttp()
    {
        var h = new HttpClient { Timeout = TimeSpan.FromMinutes(45) };
        h.DefaultRequestHeaders.UserAgent.ParseAdd("KakaoThemeBuilder");
        return h;
    }

    // ---- detection ----

    public static async Task Refresh()
    {
        Python = await CheckPython();
        Java = CheckJava();
        Android = CheckAndroid();
        Changed?.Invoke();
    }

    static async Task<Req> CheckPython()
    {
        var (exit, o, _) = await Builder.RunPython(["-I", "-c", "import sys, PIL, numpy; assert sys.version_info >= (3, 9); print(sys.version.split()[0])"]);
        return exit == 0 ? new Req(true, o.Trim()) : new Req(false, "");
    }

    public static string? JdkDir() =>
        Directory.Exists(Tools) ? Directory.GetDirectories(Tools, "jdk-*").FirstOrDefault(d => File.Exists(Path.Combine(d, "bin", "java.exe"))) : null;

    static Req CheckJava() => JdkDir() is { } j ? new Req(true, Path.GetFileName(j)) : new Req(false, "");

    /// <summary>Same rule as kakaotheme/apk.py: data/tools/android-sdk first, then the Android Studio default. A package
    /// counts once its source.properties is there, which InstallAndroid writes last.</summary>
    public static string? SdkDir()
    {
        var local = Environment.GetEnvironmentVariable("LOCALAPPDATA") ?? "";
        foreach (var s in new[] { Path.Combine(Tools, "android-sdk"), Path.Combine(local, "Android", "Sdk") })
            if (File.Exists(Path.Combine(s, "build-tools", "33.0.2", "aapt2.exe")) && File.Exists(Path.Combine(s, "platforms", "android-33-ext4", "android.jar"))
                && AndroidPackages.All(p => File.Exists(Path.Combine(s, p.Dir, "source.properties"))))
                return s;
        return null;
    }

    static Req CheckAndroid() => SdkDir() is { } s ? new Req(true, s) : new Req(false, "");

    // ---- getting ready: what is missing is fetched on its own, in order, under one weighted bar ----

    static readonly double[] progress = new double[3];   // how far each download got (0 to 1); a requirement that is there counts as 1
    static readonly Queue<string> lines = new();

    public static bool Busy { get; private set; }
    /// <summary>What went wrong with the last attempt (null when nothing did); the chip turns red and offers Retry.</summary>
    public static string? Failure { get; private set; }
    /// <summary>What is being fetched now, in words (empty when idle).</summary>
    public static string Phase { get; private set; } = "";
    public static string Log => string.Join("\n", lines);

    static bool Has(int i) => i == 0 ? Python.Ok : i == 1 ? Java.Ok : Android.Ok;

    static double Frac(int i) => Has(i) ? 1 : progress[i];

    /// <summary>0 to 100 over the three requirements, weighted by their download size.</summary>
    public static double Percent => Ready.Percent(Frac(0), Frac(1), Frac(2));

    /// <summary>The Android SDK licence is Google's to ask: it is agreed to when the user pressed Agree, or when an SDK is already
    /// installed (which was agreed to when it was installed). Never assumed otherwise.</summary>
    public static bool NeedLicence => !Android.Ok && !Settings.Licence;

    public static void AcceptLicence()
    {
        Settings.Licence = true;
        Settings.Save();
        Changed?.Invoke();
        _ = EnsureAll();
    }

    static void AddLog(string line)
    {
        lines.Enqueue(line);
        while (lines.Count > 400) lines.Dequeue();
    }

    /// <summary>Looks for the three requirements, and starts fetching each one that is missing: Python, then Java, then the
    /// Android tools (that one waits for the licence; AcceptLicence calls this again). Does nothing while it is already at it.
    /// A failure stays in Failure and the log; the next call tries again.</summary>
    public static async Task EnsureAll()
    {
        if (Busy) return;
        Busy = true;
        Failure = null;
        Changed?.Invoke();
        try
        {
            await Refresh();
            for (var i = 0; i < 3; i++)
            {
                if (Has(i)) continue;
                if (i == 2 && !Settings.Licence) break;
                var at = i;
                progress[at] = 0;   // a Retry starts this download over; the old high-water mark would make the bar jump and then stall
                var sink = new Sink(AddLog, p => { Phase = p; AddLog("-- " + p); Changed?.Invoke(); },
                                p =>
                                {
                                    if (p != null) progress[at] = Math.Max(progress[at], Math.Min(p.Value / 100, 0.95));   // never backwards, never full before it is there
                                    Changed?.Invoke();
                                });
                if (i == 0) await InstallPython(sink);
                else if (i == 1) await InstallJava(sink);
                else await InstallAndroid(sink);
                await Refresh();
                if (!Has(i)) throw new InvalidOperationException(Loc.T(i == 0 ? "req_python" : i == 1 ? "req_java" : "req_android") + ": " + Loc.T("req_missing"));
            }
        }
        catch (Exception ex)
        {
            Failure = Loc.T("setup_failed") + " " + ex.Message;
            AddLog("ERROR: " + ex);
        }
        finally
        {
            Busy = false;
            Phase = "";
            Changed?.Invoke();
        }
    }

    // ---- environment for the tools we start ----

    /// <summary>Temp files and the Android tools' home folder stay under data/tools/ too.</summary>
    public static void ToolEnv(ProcessStartInfo psi)
    {
        var tmp = Path.Combine(Tools, "tmp");
        Directory.CreateDirectory(tmp);
        psi.Environment["TEMP"] = tmp;
        psi.Environment["TMP"] = tmp;
        psi.Environment["ANDROID_USER_HOME"] = Path.Combine(Tools, "android-user");
    }

    // ---- installers ----

    public static async Task InstallPython(Sink s)
    {
        var dir = Path.Combine(Tools, "python");
        var exe = Path.Combine(dir, "python.exe");
        if (!File.Exists(exe))
        {
            s.Phase(Loc.T("setup_py_download"));
            var zip = Path.Combine(Downloads, "python-embed.zip");
            await Download(PythonUrl, zip, s);
            s.Phase(Loc.T("setup_unpack"));
            await Task.Run(() => ZipFile.ExtractToDirectory(zip, dir, true));
            File.Delete(zip);
        }
        // The embeddable Python ignores site-packages until `import site` is on: that is how pip gets in.
        foreach (var pth in Directory.GetFiles(dir, "python*._pth"))
        {
            var text = File.ReadAllText(pth);
            if (text.Contains("#import site")) File.WriteAllText(pth, text.Replace("#import site", "import site"));
        }
        if (!Directory.Exists(Path.Combine(dir, "Lib", "site-packages", "pip")))
        {
            s.Phase(Loc.T("setup_pip_get"));
            var gp = Path.Combine(Downloads, "get-pip.py");
            await Download(GetPipUrl, gp, s);
            await Python3(["-X", "utf8", gp, "--no-cache-dir", "--no-warn-script-location"], s);
            File.Delete(gp);
        }
        s.Phase(Loc.T("setup_pip_pkgs"));
        s.Progress(null);
        await Python3(["-X", "utf8", "-m", "pip", "install", "--no-cache-dir", "--no-warn-script-location", "pillow", "numpy"], s);
    }

    static async Task Python3(string[] args, Sink s)
    {
        var (exit, _, _) = await Builder.RunPython(args, s.Log, toolEnv: true);
        if (exit != 0) throw new InvalidOperationException(Loc.T("setup_pip_failed"));
    }

    public static async Task InstallJava(Sink s)
    {
        s.Phase(Loc.T("setup_jdk_download"));
        var zip = Path.Combine(Downloads, "jdk.zip");
        await Download(JdkUrl, zip, s);
        s.Phase(Loc.T("setup_unpack"));
        s.Progress(null);
        await Task.Run(() => ZipFile.ExtractToDirectory(zip, Tools, true));
        File.Delete(zip);
    }

    /// <summary>The three SDK packages the build uses (kakaotheme/apk.py), each with the folder it goes to.</summary>
    static readonly (string Path, string Dir)[] AndroidPackages =
    [
        ("build-tools;33.0.2", Path.Combine("build-tools", "33.0.2")),
        ("platforms;android-33-ext4", Path.Combine("platforms", "android-33-ext4")),
        ("platform-tools", "platform-tools"),
    ];

    /// <summary>Fetches the three packages straight from Google's package list, the same zips sdkmanager would fetch,
    /// checked against the list's SHA-1. Not through sdkmanager: since cmdline-tools 23 it hands off to the "Android CLI",
    /// which unpacks a bundle into ANDROID_USER_HOME and renames it, and that rename fails with "Access is denied" while
    /// the virus scanner still holds the fresh files. For the same reason nothing here is moved after unpacking: each zip
    /// is written straight into its final folder, its source.properties last, so a half-unpacked package is never counted
    /// as there (SdkDir) and is unpacked again on Retry.</summary>
    public static async Task InstallAndroid(Sink s)
    {
        s.Phase(Loc.T("setup_and_list"));
        s.Progress(null);
        var doc = XDocument.Parse(await Http.GetStringAsync(AndroidRepo + "repository2-3.xml"));
        string Child(XElement e, string n) => e.Elements().First(c => c.Name.LocalName == n).Value.Trim();
        var archives = AndroidPackages.Select(p =>
        {
            var complete = doc.Descendants().FirstOrDefault(e => e.Name.LocalName == "remotePackage" && (string?)e.Attribute("path") == p.Path)
                ?.Descendants().Where(e => e.Name.LocalName == "archive")
                .FirstOrDefault(a => a.Descendants().Where(h => h.Name.LocalName == "host-os").All(h => h.Value.Trim() == "windows"))
                ?.Elements().FirstOrDefault(e => e.Name.LocalName == "complete")
                ?? throw new InvalidOperationException(Loc.T("setup_and_nolist") + " " + p.Path);
            return (p.Dir, Url: AndroidRepo + Child(complete, "url"), Sha1: Child(complete, "checksum"), Size: double.Parse(Child(complete, "size")));
        }).ToArray();

        var sdk = Path.Combine(Tools, "android-sdk");
        var total = archives.Sum(a => a.Size);
        double before = 0;
        foreach (var a in archives)
        {
            var dir = Path.Combine(sdk, a.Dir);
            if (!File.Exists(Path.Combine(dir, "source.properties")))
            {
                s.Phase(Loc.T("setup_and_download") + " " + a.Dir.Replace('\\', '/'));
                var zip = Path.Combine(Downloads, Path.GetFileName(new Uri(a.Url).LocalPath));
                var done = before;
                // One bar over the three zips, by their sizes in the list.
                await Download(a.Url, zip, new Sink(s.Log, s.Phase, p => s.Progress(p is { } v ? (done + a.Size * v / 100) * 100 / total : null)));
                await using (var f = File.OpenRead(zip))
                    if (!string.Equals(Convert.ToHexString(await SHA1.HashDataAsync(f)), a.Sha1, StringComparison.OrdinalIgnoreCase))
                    {
                        f.Close();
                        File.Delete(zip);
                        throw new InvalidOperationException(Loc.T("setup_and_hash"));
                    }
                s.Phase(Loc.T("setup_unpack"));
                await Task.Run(() => Unpack(zip, dir));
                File.Delete(zip);
            }
            before += a.Size;
            s.Progress(before * 100 / total);
        }
    }

    /// <summary>Unpacks a package zip into dir, dropping the zip's one top folder (build-tools comes as "android-13/");
    /// source.properties goes last, as the mark that the whole package is there.</summary>
    static void Unpack(string zip, string dir)
    {
        if (Directory.Exists(dir)) Directory.Delete(dir, true);
        using var z = ZipFile.OpenRead(zip);
        var root = Path.GetFullPath(dir) + Path.DirectorySeparatorChar;
        ZipArchiveEntry? mark = null;
        foreach (var e in z.Entries)
        {
            var cut = e.FullName.IndexOf('/');
            var rel = cut < 0 ? "" : e.FullName[(cut + 1)..];
            if (rel.Length == 0 || rel.EndsWith('/')) continue;
            if (rel == "source.properties") { mark = e; continue; }
            var dest = Path.GetFullPath(Path.Combine(dir, rel));
            if (!dest.StartsWith(root, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException(e.FullName);   // no "../" out of the folder
            Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
            e.ExtractToFile(dest, true);
        }
        mark?.ExtractToFile(Path.Combine(dir, "source.properties"), true);
    }

    static async Task Download(string url, string dest, Sink s)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
        s.Log(url);
        try
        {
            using var r = await Http.GetAsync(url, HttpCompletionOption.ResponseHeadersRead);
            r.EnsureSuccessStatusCode();
            var total = r.Content.Headers.ContentLength;
            await using var src = await r.Content.ReadAsStreamAsync();
            await using var dst = File.Create(dest);
            var buf = new byte[81920];
            long done = 0;
            var last = DateTime.MinValue;
            int n;
            while ((n = await src.ReadAsync(buf)) > 0)
            {
                await dst.WriteAsync(buf.AsMemory(0, n));
                done += n;
                if (total > 0 && DateTime.UtcNow - last > TimeSpan.FromMilliseconds(150))
                {
                    last = DateTime.UtcNow;
                    s.Progress(done * 100.0 / total.Value);
                }
            }
            s.Log(string.Format("{0:0.#} MB", done / 1048576.0));
        }
        catch
        {
            if (File.Exists(dest)) File.Delete(dest);   // never leave half a download to be unpacked next time
            throw;
        }
    }
}
