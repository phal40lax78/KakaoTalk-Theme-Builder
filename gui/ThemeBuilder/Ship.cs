using System.Diagnostics;
using System.IO;
using System.Text;

namespace KakaoTheme.Gui;

public enum Job { None, Build, Phone }

/// <summary>How a build or an install ended, read from the exit code of the Python verb.</summary>
public enum Outcome { Done, NoPhone, Unauthorized, Failed }

/// <summary>What one of the two toolbar buttons looks like (spec 5). Queued: clicked before the tools were ready, it fires by
/// itself. Errors: the form has errors, a click leads to the first one.</summary>
public enum BtnMode { Idle, Queued, Errors, Running, Done, NoPhone, Unauthorized, Failed, Locked }

/// <summary>Build and Phone: one-shot runs of the Python builder (`build --no-install --progress`, `install`) on the working copy,
/// one at a time, with their progress, their log and how they ended. The windows' look follows from this state (Decide), which
/// is plain maths on purpose so the selftest can walk it with fake output.</summary>
public static class Ship
{
    /// <summary>How long a result stays on its button: a build's check, and a phone's answer.</summary>
    public static readonly TimeSpan DoneFor = TimeSpan.FromSeconds(4), PhoneFor = TimeSpan.FromSeconds(8);
    const int Steps = 6;

    public static Job Running { get; private set; }
    public static Job Queued { get; private set; }
    /// <summary>0 to 1 over the build's steps; the package step is indeterminate (nothing says how far it is).</summary>
    public static double Fraction { get; private set; }
    public static bool Indeterminate { get; private set; }
    public static Outcome? Last { get; private set; }
    public static Job LastJob { get; private set; }
    public static DateTime LastAt { get; private set; }
    public static string Log => log.ToString();
    public static event Action? Changed;
    /// <summary>The log should be shown (a run failed).</summary>
    public static event Action? LogRequested;

    static readonly StringBuilder log = new();

    /// <summary>How the verb is run; the selftest swaps in a fake that prints canned lines.</summary>
    public static Func<IEnumerable<string>, Action<string>, Task<(int exit, string stdout, string stderr)>> Runner { get; set; } =
        (args, onLine) => Builder.RunMain(args, onLine);

    // ---- pure maths ----

    /// <summary>"@step 3/6 icons" -> (3, 6, "icons"); null for any other line.</summary>
    public static (int n, int of, string name)? ParseStep(string line)
    {
        if (!line.StartsWith("@step ")) return null;
        var parts = line[6..].Trim().Split(' ', 2, StringSplitOptions.RemoveEmptyEntries);
        var nums = parts.Length > 0 ? parts[0].Split('/') : [];
        if (nums.Length != 2 || !int.TryParse(nums[0], out var n) || !int.TryParse(nums[1], out var of) || of < 1 || n < 1 || n > of) return null;
        return (n, of, parts.Length > 1 ? parts[1] : "");
    }

    /// <summary>The bar when step n of `of` has just begun: the steps before it are done.</summary>
    public static double StepFraction(int n, int of) => Math.Clamp((n - 1.0) / of, 0, 1);

    public static Outcome OutcomeOf(Job job, int exit) =>
        exit == 0 ? Outcome.Done : job == Job.Phone && exit == 3 ? Outcome.NoPhone : job == Job.Phone && exit == 4 ? Outcome.Unauthorized : Outcome.Failed;

    /// <summary>Which look a button has. `which` is the button; the rest is the world.</summary>
    public static BtnMode Decide(Job which, Job running, Job queued, int errors, Outcome? last, Job lastJob, TimeSpan since)
    {
        if (running == which) return BtnMode.Running;
        if (running != Job.None) return BtnMode.Locked;
        if (queued == which) return BtnMode.Queued;
        if (errors > 0) return BtnMode.Errors;
        if (last is { } o && lastJob == which)
            switch (o)
            {
                case Outcome.Done when since < (which == Job.Build ? DoneFor : PhoneFor): return BtnMode.Done;
                case Outcome.NoPhone when since < PhoneFor: return BtnMode.NoPhone;
                case Outcome.Unauthorized when since < PhoneFor: return BtnMode.Unauthorized;
                case Outcome.Failed: return BtnMode.Failed;
            }
        return BtnMode.Idle;
    }

    // ---- the runs ----

    /// <summary>A line of the verb's output: it goes to the log, and a "@step" line moves the bar.</summary>
    public static void Feed(string line)
    {
        log.AppendLine(line);
        if (ParseStep(line) is { } s)
        {
            Fraction = StepFraction(s.n, s.of);
            Indeterminate = s.name == "package";
            if (s.name == "done") Fraction = 1;
        }
        Changed?.Invoke();
    }

    /// <summary>Clicked: starts the job, or (tools or edits not ready) waits for them. Clicking a waiting job cancels it.</summary>
    public static void Queue(Job job)
    {
        Queued = Queued == job ? Job.None : job;
        Changed?.Invoke();
    }

    public static void CancelQueue()
    {
        if (Queued == Job.None) return;
        Queued = Job.None;
        Changed?.Invoke();
    }

    /// <summary>Builds the working copy (what is on the phone screen) into data/build/&lt;id&gt;/, or builds it if needed and sends it
    /// to the phones. One job at a time; the phone window is read-only meanwhile.</summary>
    public static async Task Run(Job job)
    {
        if (Running != Job.None || Wiz.State is not { } st) return;
        Running = job;
        Queued = Job.None;
        Fraction = 0;
        Indeterminate = false;
        Last = null;
        log.Clear();
        Wiz.Notice(null);
        Wiz.BuildBusy(true);
        Changed?.Invoke();
        var exit = -2;
        try
        {
            await Wiz.Flush();   // the files the build reads are the ones the edits have written
            string[] args = job == Job.Build ? ["build", st.Work, "--no-install", "--progress"] : ["install", st.Work, "--progress"];
            string err;
            (exit, _, err) = await Runner(args, Feed);
            if (exit == -1) log.AppendLine(err.Trim());   // Python itself was not there
        }
        catch (Exception ex)
        {
            log.AppendLine(ex.ToString());
        }
        finally
        {
            Running = Job.None;
            LastJob = job;
            Last = OutcomeOf(job, exit);
            LastAt = DateTime.UtcNow;
            if (Last == Outcome.Done && job == Job.Build) { Fraction = 1; Indeterminate = false; }
            Wiz.BuildBusy(false);
            Tell(job, Last.Value, st);
            Changed?.Invoke();
        }
    }

    /// <summary>The notice line after a run: what happened, in the colour that says how bad it is.</summary>
    static void Tell(Job job, Outcome o, FormState st)
    {
        var show = (Loc.T("nt_show_file"), (Action)(() => ShowFile(st.Apk)));
        switch (o)
        {
            case Outcome.Done when job == Job.Build: Wiz.Notice(Loc.T("nt_built"), "Good", show); break;
            case Outcome.Done: Wiz.Notice(Loc.T("nt_installed"), "Good"); break;
            case Outcome.NoPhone: Wiz.Notice(Loc.T("nt_nophone"), "Warn", show); break;
            case Outcome.Unauthorized: Wiz.Notice(Loc.T("nt_allow"), "Warn"); break;
            default:
                Wiz.Notice(Loc.T(job == Job.Build ? "nt_build_failed" : "nt_install_failed"), "Bad", (Loc.T("wait_details"), () => LogRequested?.Invoke()));
                LogRequested?.Invoke();
                break;
        }
    }

    /// <summary>The APK in Explorer (its folder when the file is not there).</summary>
    public static void ShowFile(string apk)
    {
        var arg = File.Exists(apk) ? "/select,\"" + apk + "\"" : "\"" + (Path.GetDirectoryName(apk) ?? "") + "\"";
        Process.Start(new ProcessStartInfo("explorer.exe", arg) { UseShellExecute = true });
    }
}
