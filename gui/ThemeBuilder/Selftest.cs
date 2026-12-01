using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Media.Imaging;

namespace KakaoTheme.Gui;

/// <summary>`ThemeBuilder.exe --selftest &lt;theme folder&gt;`: the GUI's logic checked without a window, against the real
/// Python worker. The folder must be a throw-away copy of a theme (it is edited). It writes selftest.log next to the
/// folder (a windowed app has no console) and the exit code is the number of failed checks. It never touches the mouse,
/// the keyboard or the foreground.</summary>
public static class Selftest
{
    static readonly StringBuilder Log = new();
    static int fails;

    static void Check(bool ok, string what, string detail = "")
    {
        if (!ok) fails++;
        Log.AppendLine((ok ? "ok    " : "FAIL  ") + what + (detail == "" ? "" : "  (" + detail + ")"));
    }

    static async Task<bool> Until(Func<bool> done, int ms = 30000)
    {
        var sw = Stopwatch.StartNew();
        while (!done())
        {
            if (sw.ElapsedMilliseconds > ms) return false;
            await Task.Delay(30);
        }
        return true;
    }

    public static async Task<int> Run(string dir)
    {
        // No folder given (GetFullPath("") would throw): the log still gets written, under data/test.
        var root = dir == "" ? Path.Combine(Builder.Data, "test") : Path.GetDirectoryName(Path.GetFullPath(dir)) ?? ".";
        var logPath = Path.Combine(root, "selftest.log");
        try
        {
            // The window writes data/settings.json (the theme to reopen); a run of checks must never touch the real one.
            Directory.CreateDirectory(root);
            Settings.Use(Path.Combine(root, "settings.json"));
            Hits();
            RoleZones();
            GuideMaths();
            ReadyMaths();
            ShipMaths();
            SettingsMaths(root);
            if (!Directory.Exists(dir)) Check(false, "theme folder given", dir);
            else await Session(Path.GetFullPath(dir));
        }
        catch (Exception ex)
        {
            Check(false, "no exception", ex.ToString());
        }
        finally
        {
            Wiz.Shutdown();
        }
        Log.AppendLine(fails == 0 ? "ALL OK" : fails + " FAILED");
        Directory.CreateDirectory(Path.GetDirectoryName(logPath)!);
        File.WriteAllText(logPath, Log.ToString());
        return fails;
    }

    // ---- hit testing (no worker) ----

    static Zone Z(string id, double x0, double y0, double x1, double y1, string kind = "picture", string? key = "k", int z = 2, double slop = 0,
                  string shape = "rect", double r = 0, string? group = null) =>
        new(id, kind, null, key, shape, r, new Rect(x0, y0, x1 - x0, y1 - y0), z, slop, group, null, null, null, null, false);

    static void Hits()
    {
        var ground = Z("g", 0, 0, 720, 1440, "ground", "home", 0);
        var card = Z("card", 100, 100, 400, 300, "color", null, 1);
        var icon = Z("icon", 150, 150, 200, 200, z: 2);
        var line = Z("line", 100, 500, 400, 501, "color", null, 2, slop: 6);
        var dot = Z("dot", 500, 500, 540, 540, shape: "circle", z: 2);
        var rnd = Z("rnd", 600, 100, 700, 200, shape: "round", r: 50, z: 2);
        var bar = Z("bar", 0, 1300, 720, 1440, "color", null, 3);
        var tab = Z("tab", 20, 1320, 100, 1400, z: 4, group: "tabs");
        var tab2 = Z("tab2", 120, 1320, 200, 1400, z: 4, group: "tabs");
        var all = new List<Zone> { ground, card, icon, line, dot, rnd, bar, tab, tab2 };

        Check(Zones.Hit(all, 175, 175)?.Id == "icon", "hit: highest z wins over the card below it");
        Check(Zones.Hit(all, 120, 120)?.Id == "card", "hit: the card where no icon is");
        Check(Zones.Hit(all, 600, 800)?.Id == "g", "hit: the ground where nothing else is");
        Check(Zones.Hit(all, 250, 495)?.Id == "line", "hit: a thin line within its slop");
        Check(Zones.Hit(all, 250, 480)?.Id == "g", "hit: a thin line beyond its slop");
        Check(Zones.Hit(all, 250, 495, 0.5)?.Id == "line" && Zones.Hit(all, 250, 488, 0.5)?.Id == "line", "hit: slop grows when the phone is drawn smaller");
        Check(Zones.Hit(all, 502, 502)?.Id == "g", "hit: the corner of a circle's box is outside it");
        Check(Zones.Hit(all, 520, 520)?.Id == "dot", "hit: the middle of a circle");
        Check(Zones.Hit(all, 602, 102)?.Id == "g", "hit: the corner of a round rect is outside it");
        Check(Zones.Hit(all, 650, 150)?.Id == "rnd", "hit: the middle of a round rect");
        Check(Zones.Hit(all, 60, 1360)?.Id == "tab", "hit: z 4 above the bar at z 3");
        Check(Zones.Hit(all, 360, 1360)?.Id == "bar", "hit: the bar between the tabs");
        Check(Zones.Hit(all, 175, 175, 1, dropOnly: true)?.Id == "icon", "drop: a picture zone takes it");
        Check(Zones.Hit(all, 120, 120, 1, dropOnly: true)?.Id == "g", "drop: a colour zone falls through to the ground below");
        Check(Zones.Hit(all, 360, 1360, 1, dropOnly: true)?.Id == "g", "drop: a bar falls through too");
        Check(Zones.GroupOf(all, tab).Count() == 2 && Zones.GroupOf(all, icon).Count() == 1, "group: zones that share one picture, a lone zone alone");
        Check(Zones.SizeHint("home") == 0 && Zones.SizeHint("tabs.chats") == 256 && Zones.SizeHint("launcher") == 512, "size hints");

        var parsed = Zones.Parse(System.Text.Json.Nodes.JsonNode.Parse(
            """[{"id":"home.bg","kind":"ground","role":null,"key":"home","shape":"rect","r":0,"rect":[0,0,720,1440],"z":0,"slop":0,"pan":{"w":2000,"h":1440,"anchor":0.25}}]"""));
        Check(parsed.Count == 1 && parsed[0].Pan?.Anchor == 0.25 && parsed[0].Rect.Width == 720 && parsed[0].IsPicture, "zones parse");
    }

    // ---- the colour in focus: which zones show it (no worker) ----

    static Zone R(string id, string kind, string? role, string? side = null) =>
        new(id, kind, role, null, "rect", 0, new Rect(0, 0, 10, 10), 1, 0, null, null, null, side, null, false);

    static void RoleZones()
    {
        var bg = R("bg", "ground", "bg");
        var card = R("card", "color", "card");
        var me = R("me", "bubble", null, "me");
        var you = R("you", "bubble", null, "you");
        var meText = R("met", "color", "me_text");
        var home = new List<Zone> { bg, card };
        var chat = new List<Zone> { bg, me, you, meText };

        Check(Zones.OfRole(chat, "bg").SequenceEqual([bg]), "role: a colour role finds the zones that carry it");
        Check(!Zones.OfRole(chat, "accent").Any(), "role: a colour nothing shows finds nothing");
        Check(Zones.OfRole(chat, "bubble.me_fill").SequenceEqual([me]) && Zones.OfRole(chat, "bubble.me_border").SequenceEqual([me]),
              "role: a bubble colour finds the bubbles of its side, fill and border alike");
        Check(Zones.OfRole(chat, "bubble.you_fill").SequenceEqual([you]), "role: the other side's colour finds the other side's bubbles");
        Check(Zones.OfRole(chat, "me_text").SequenceEqual([meText]), "role: a text colour is a role, not a bubble colour");
        Check(Zones.ViewsWith("bubble.you_fill", [("home", home), ("chat", chat)]).SequenceEqual(["chat"]) &&
              Zones.ViewsWith("bg", [("home", home), ("chat", chat)]).SequenceEqual(["home", "chat"]),
              "role: the views that show a colour, in order");
        Check(Wiz.Sel("me_fill") == "bubble.me_fill" && Wiz.Sel("accent") == "accent" && Wiz.ColorKey("bubble.you_border") == "bubble.you_border" && Wiz.ColorKey("bg") == "colors.bg",
              "role: the selection name of a zone's role and the form key of a selection");
    }

    // ---- the Fine-tune guides (no worker) ----

    static void GuideMaths()
    {
        var g = GuideSet.From([], [], []);
        Check(g.X0 == 0.4 && g.X1 == 0.6 && g.PadB == 0.2, "guides: the form's defaults for a missing list");
        Check(Guides.Band(0.1, false, 0.4) == 0.1 && Guides.Band(0.5, false, 0.4) == 0.38 && Guides.Band(-1, false, 0.4) == 0,
              "guides: a band's lower end keeps the gap and the edge");
        Check(Guides.Band(0.9, true, 0.4) == 0.9 && Guides.Band(0.3, true, 0.4) == 0.42 && Guides.Band(2, true, 0.4) == 1,
              "guides: a band's upper end keeps the gap and the edge");
        Check(Guides.Apply(g, Guide.X0, 0.9, 0).X0 == 0.58 && Guides.Apply(g, Guide.Y1, 0, 0.1).Y1 == 0.42, "guides: the two ends of a band never cross");
        Check(Guides.Pad(-1) == 0 && Guides.Pad(0.9) == 0.45 && Guides.Pad(0.1234) == 0.123, "guides: the text box edge is 0 to 0.45, to 3 decimals");
        Check(Guides.Apply(g, Guide.PadR, 0.9, 0).PadR == 0.1 && Guides.Apply(g, Guide.PadB, 0, 0.4).PadB == 0.45 && Guides.Apply(g, Guide.PadL, 0.3, 0).PadL == 0.3,
              "guides: the right and bottom edges count from their own side");
        Check(Guides.Apply(g, Guide.None, 0.9, 0.9) == g, "guides: no guide held changes nothing");
        // A 300 x 200 px picture: the band lines at x 120 and 180, y 80 and 120; the box edges at x 60 and 240, y 40 and 160.
        Check(Guides.Hit(g, 122, 10, 300, 200) == Guide.X0 && Guides.Hit(g, 20, 118, 300, 200) == Guide.Y1, "guides: a band line is grabbed anywhere along it");
        Check(Guides.Hit(g, 62, 100, 300, 200) == Guide.PadL && Guides.Hit(g, 150, 158, 300, 200) == Guide.PadB, "guides: a box edge is grabbed on the box");
        Check(Guides.Hit(g, 150, 100, 300, 200) == Guide.None && Guides.Hit(g, 70, 100, 300, 200) == Guide.None, "guides: nothing is grabbed away from every guide");
        var same = g with { X0 = 0.2, PadL = 0.2 };   // a fresh bubble: the band and the box edge are on one spot
        Check(Guides.Hit(same, 60, 100, 300, 200) == Guide.PadL, "guides: where a box edge and a band line meet, the edge's handle takes it");
        Check(Guides.Hit(same, 60, 70, 300, 200) == Guide.X0, "guides: away from the handle the band line takes it");
        Check(Guides.Hit(same, 60, 10, 300, 200) == Guide.X0, "guides: above the box only the band line is there");
        Check(Guides.IsVertical(Guide.X1) && Guides.IsVertical(Guide.PadR) && !Guides.IsVertical(Guide.Y0) && !Guides.IsVertical(Guide.PadT),
              "guides: x and left/right edges move sideways, y and top/bottom edges up and down");
    }

    // ---- the worker ----

    static async Task<Frame?> FrameFor(string view, int ms = 30000)
    {
        Wiz.Show(view);
        return await Until(() => Wiz.Worker?.FrameOf(view) is { } f && Wiz.Worker.IsCurrent(f), ms) ? Wiz.Worker!.FrameOf(view) : null;
    }

    static byte[] Pixels(BitmapSource? img)
    {
        if (img == null) return [];
        var b = new byte[img.PixelWidth * img.PixelHeight * 4];
        var c = new FormatConvertedBitmap(img, System.Windows.Media.PixelFormats.Bgra32, null, 0);
        c.CopyPixels(b, img.PixelWidth * 4, 0);
        return b;
    }

    static async Task Session(string dir)
    {
        var started = await Wiz.Start();
        Check(started, "worker said hello", Wiz.Worker?.Error ?? "");
        if (!started) return;
        var w = Wiz.Worker!;
        Check(w.Exts.Contains(".png") && w.ImageKeys.Contains("home") && w.Views.Contains("lock"), "hello carries the extensions, image keys and views");

        Check(await Wiz.Open(dir), "open the theme", Wiz.NoticeText ?? "");
        Check(Wiz.State is { Work.Length: > 0 }, "state has a working copy");
        var work = Wiz.Work;

        var sw = Stopwatch.StartNew();
        var home = await FrameFor("home");
        Check(home is { Image: not null, Zones.Count: > 0 }, "a home frame with a picture and zones", sw.ElapsedMilliseconds + " ms");
        var chat = await FrameFor("chat");
        Check(chat is { Image: not null, Zones.Count: > 0 }, "a chat frame");
        var lockf = await FrameFor("lock");
        Check(lockf is { Image: not null, Zones.Count: > 0 }, "a lock frame");
        Check(home?.Zones.Any(z => z.Kind == "nav" && z.To == "lock") == true, "home has a nav zone to the lock screen");
        Check(lockf?.Zones.Any(z => z.Kind == "nav" && z.To == "home") == true, "lock has a nav zone back");
        var apps = await FrameFor("apps");
        Check(apps?.Zones.Count(z => z.Key == "launcher") == 1, "the apps view has the launcher's zone");

        // A colour edit changes the picture.
        Wiz.Show("home");
        home = await FrameFor("home");
        var before = Pixels(home?.Image);
        Wiz.SetLater("colors.bg", System.Text.Json.Nodes.JsonValue.Create("#AA3355"));
        Check(Wiz.Current("colors.bg")?.ToString() == "#AA3355", "Current shows an edit that is still on its way");
        var after = await Until(() => w.FrameOf("home") is { } f && w.IsCurrent(f) && !w.EditsPending);
        Check(after && !Pixels(w.FrameOf("home")?.Image).SequenceEqual(before), "a colour edit changes the home frame");
        Check(Wiz.State?.GetStr("colors.bg") == "#AA3355", "the edit is in the state");

        // The other views are drawn in the background after a quiet moment. The edit just made left their frames old and
        // nothing asks for them here (no FrameFor, no Show), so only the prefetch can bring them current.
        Check(await Until(() => w.FrameOf("chat") is { } c && w.IsCurrent(c) && w.FrameOf("lock") is { } k && w.IsCurrent(k)),
              "prefetch brings the other views current after an edit");

        // Many edits made at once leave as few `set`s.
        var sent = w.SetsSent;
        for (var i = 0; i < 30; i++) Wiz.SetLater("colors.accent", System.Text.Json.Nodes.JsonValue.Create("#00" + (10 + i).ToString("X2") + "FF"));
        await Wiz.Flush();
        Check(w.SetsSent - sent <= 2, "30 quick edits of one key merge", (w.SetsSent - sent) + " sets");
        Check(Wiz.State?.GetStr("colors.accent") == "#0027FF", "the last value wins", Wiz.State?.GetStr("colors.accent") ?? "");

        // The worker is cut off: it comes back with the same working copy and the edit that was not saved anywhere else.
        Check(Wiz.Work == work, "same working copy before the cut");
        w.Kill();
        var back = await Until(() => w.Phase == WorkerPhase.Ready && w.FrameOf("home") != null);
        Check(back, "a killed worker is restarted and draws again", w.Error ?? "");
        Check(Wiz.State?.GetStr("colors.bg") == "#AA3355" && Wiz.Work == work, "the restarted worker has the edits", Wiz.State?.GetStr("colors.bg") ?? "");

        // Pictures: a good one is taken, a bad one is refused in the user's words.
        var pic = Path.Combine(Path.GetDirectoryName(dir)!, "pic.png");
        var px = new byte[64 * 64 * 4];
        for (var i = 0; i < px.Length; i += 4) { px[i] = 200; px[i + 1] = 80; px[i + 2] = 40; px[i + 3] = 255; }
        var enc = new PngBitmapEncoder();
        enc.Frames.Add(BitmapFrame.Create(BitmapSource.Create(64, 64, 96, 96, System.Windows.Media.PixelFormats.Bgra32, null, px, 64 * 4)));
        using (var fs = File.Create(pic)) enc.Save(fs);
        var (ok, rev) = await Wiz.Put("profile", pic);
        Check(ok && rev > 0 && Wiz.State?.HasImage("profile") == true, "put a picture", "rev " + rev);
        var bad = Path.Combine(Path.GetDirectoryName(dir)!, "bad.png");
        File.WriteAllText(bad, "this is not a picture");
        var (ok2, _) = await Wiz.Put("profile", bad);
        Check(!ok2 && Wiz.NoticeText == Loc.T("err_bad_image"), "a file that is not a picture is refused", Wiz.NoticeText ?? "");
        Check(Wiz.State?.HasImage("profile") == true, "the refused file left the old picture");

        // Removing a picture empties the slot.
        Wiz.SetLater("profile", null);
        await Wiz.Flush();
        Check(Wiz.State?.HasImage("profile") == false, "removing a picture empties the slot");

        // The lock screen is reached by its nav zone and left by the one on it.
        Wiz.Show("lock");
        Check(Wiz.Screen == "lock" && await Until(() => Wiz.Shown?.View == "lock"), "the lock view shows");
        Wiz.Show("home");
        Check(Wiz.Screen == "home" && Wiz.Shown?.View == "home", "back to home at once (its frame was already drawn)");

        await Colours(w);
        await Tuning(dir, w);
        await Documents(dir);
    }

    // ---- getting ready, Build and Phone, settings (no worker) ----

    static void ReadyMaths()
    {
        // The bar is weighted by download size (Python 50, Java 200, Android 130 MB), so it moves with the bytes.
        Check(Ready.Percent(0, 0, 0) == 0 && Math.Abs(Ready.Percent(1, 1, 1) - 100) < 1e-9, "ready: nothing is 0 and everything is 100");
        Check(Math.Abs(Ready.Percent(1, 0, 0) - 50 * 100 / 380.0) < 1e-9 && Math.Abs(Ready.Percent(1, 1, 0) - 250 * 100 / 380.0) < 1e-9,
              "ready: Python is an eighth of the bar, Python and Java two thirds");
        Check(Math.Abs(Ready.Percent(2, -1, 0) - Ready.Percent(1, 0, 0)) < 1e-9, "ready: a fraction outside 0 to 1 is held to it");
        // A fetch in order: Python, then Java, then Android, each growing; the bar never goes back.
        (double, double, double)[] seq = [(0, 0, 0), (0.5, 0, 0), (1, 0, 0), (1, 0.5, 0), (1, 1, 0), (1, 1, 0.25), (1, 1, 0.5), (1, 1, 1)];
        var p = seq.Select(s => Ready.Percent(s.Item1, s.Item2, s.Item3)).ToArray();
        Check(p.Zip(p.Skip(1), (a, b) => b >= a).All(x => x) && p[0] == 0 && Math.Abs(p[^1] - 100) < 1e-9, "ready: a fetch in order only moves the bar forward", string.Join(" ", p.Select(x => (int)x)));
    }

    static void ShipMaths()
    {
        Check(Ship.ParseStep("@step 3/6 icons") is (3, 6, "icons") && Ship.ParseStep("@step 6/6 done") is (6, 6, "done"), "ship: a @step line is read");
        Check(Ship.ParseStep("building...") == null && Ship.ParseStep("@step 0/6 x") == null && Ship.ParseStep("@step 7/6 x") == null && Ship.ParseStep("@step a/b x") == null,
              "ship: any other line, or a step out of range, is not a step");
        Check(Ship.StepFraction(1, 6) == 0 && Ship.StepFraction(4, 6) == 0.5 && Math.Abs(Ship.StepFraction(6, 6) - 5 / 6.0) < 1e-9, "ship: the bar is the steps done before the one that began");
        Check(Ship.OutcomeOf(Job.Phone, 0) == Outcome.Done && Ship.OutcomeOf(Job.Phone, 3) == Outcome.NoPhone && Ship.OutcomeOf(Job.Phone, 4) == Outcome.Unauthorized &&
              Ship.OutcomeOf(Job.Phone, 1) == Outcome.Failed && Ship.OutcomeOf(Job.Build, 3) == Outcome.Failed && Ship.OutcomeOf(Job.Build, -1) == Outcome.Failed,
              "ship: exit 3 and 4 mean no phone and not allowed, only for the phone job");

        Func<double, TimeSpan> s = x => TimeSpan.FromSeconds(x);
        BtnMode D(Job which, Job running = Job.None, Job queued = Job.None, int errors = 0, Outcome? last = null, Job lastJob = Job.None, double since = 0) =>
            Ship.Decide(which, running, queued, errors, last, lastJob, s(since));
        Check(D(Job.Build) == BtnMode.Idle && D(Job.Phone) == BtnMode.Idle, "ship: nothing going on is idle");
        Check(D(Job.Build, queued: Job.Build) == BtnMode.Queued && D(Job.Phone, queued: Job.Build) == BtnMode.Idle, "ship: only the clicked button waits");
        Check(D(Job.Build, errors: 2) == BtnMode.Errors && D(Job.Build, queued: Job.Build, errors: 2) == BtnMode.Queued, "ship: errors lead to the first one, but a waiting click stays");
        Check(D(Job.Build, running: Job.Build) == BtnMode.Running && D(Job.Phone, running: Job.Build) == BtnMode.Locked, "ship: one job at a time, the other button is locked");
        Check(D(Job.Build, last: Outcome.Done, lastJob: Job.Build, since: 1) == BtnMode.Done && D(Job.Build, last: Outcome.Done, lastJob: Job.Build, since: 5) == BtnMode.Idle,
              "ship: a build shows its check for 4 s");
        Check(D(Job.Phone, last: Outcome.Done, lastJob: Job.Phone, since: 5) == BtnMode.Done && D(Job.Phone, last: Outcome.Done, lastJob: Job.Phone, since: 9) == BtnMode.Idle,
              "ship: a phone's answer stays for 8 s");
        Check(D(Job.Phone, last: Outcome.NoPhone, lastJob: Job.Phone, since: 3) == BtnMode.NoPhone && D(Job.Phone, last: Outcome.NoPhone, lastJob: Job.Phone, since: 9) == BtnMode.Idle &&
              D(Job.Phone, last: Outcome.Unauthorized, lastJob: Job.Phone, since: 3) == BtnMode.Unauthorized, "ship: no phone and not allowed show their words, then fade");
        Check(D(Job.Build, last: Outcome.Failed, lastJob: Job.Build, since: 3600) == BtnMode.Failed && D(Job.Phone, last: Outcome.Failed, lastJob: Job.Build, since: 1) == BtnMode.Idle,
              "ship: a failure stays on its own button until the next run");
    }

    static void SettingsMaths(string root)
    {
        var mine = Settings.File;
        var f = Path.Combine(root, "settings_maths.json");
        File.Delete(f);
        Settings.Use(f);
        Check(Settings.Lang == "ko" && Settings.Last == null && !Settings.Licence, "settings: no file is the defaults (Korean, nothing to reopen, licence not agreed)");
        Settings.Lang = "en"; Settings.Last = "C:\\x\\theme"; Settings.Licence = true;
        Settings.Save();
        Settings.Lang = "ko"; Settings.Last = null; Settings.Licence = false;
        Settings.Load();
        Check(Settings.Lang == "en" && Settings.Last == "C:\\x\\theme" && Settings.Licence, "settings: what was saved comes back");
        File.WriteAllText(f, "{ this is not json");
        Settings.Load();
        Check(Settings.Lang == "ko" && Settings.Last == null && !Settings.Licence, "settings: a broken file is the defaults, not an error");
        File.WriteAllText(f, """{"lang":"fr","last":"","licence":"yes"}""");
        Settings.Load();
        Check(Settings.Lang == "ko" && Settings.Last == null && !Settings.Licence, "settings: a wrong value is the default one, and the licence is never agreed by accident");
        File.Delete(f);
        Settings.Use(mine);
    }

    static bool SamePath(string? a, string? b) =>
        !string.IsNullOrEmpty(a) && !string.IsNullOrEmpty(b) &&
        string.Equals(Path.GetFullPath(a).TrimEnd('\\', '/'), Path.GetFullPath(b).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase);

    static void CopyDir(string from, string to)
    {
        Directory.CreateDirectory(to);
        foreach (var f in Directory.GetFiles(from)) File.Copy(f, Path.Combine(to, Path.GetFileName(f)), true);
        foreach (var d in Directory.GetDirectories(from)) CopyDir(d, Path.Combine(to, Path.GetFileName(d)));
    }

    /// <summary>The working copy as a document: a new theme, rename, save, save as, reopen, the question about unsaved changes, a
    /// hand-made theme; then Build and Phone against a fake builder (canned lines and exit codes).</summary>
    static async Task Documents(string dir)
    {
        var root = Path.GetDirectoryName(dir)!;
        var parent = Path.Combine(root, "docs");
        if (Directory.Exists(parent)) Directory.Delete(parent, true);
        Directory.CreateDirectory(parent);
        var asked = new List<string>();
        var reply = Wiz.Answer.Cancel;
        Wiz.Ask = t => { asked.Add(t); return Task.FromResult(reply); };
        Loc.I.Lang = "en";
        try
        {
            Check(Wiz.State is { Dirty: true }, "documents: the theme edited above is marked changed");
            var work0 = Wiz.Work;
            Check(!await Wiz.New(parent, "") && asked.Count == 1 && Wiz.Work == work0, "documents: Cancel keeps the changed theme open", asked.Count + " questions");
            reply = Wiz.Answer.Dont;
            Check(await Wiz.New(parent, "") && asked.Count == 2, "documents: Don't save drops the changes and starts a new theme", Wiz.NoticeText ?? "");
            Check(Wiz.State is { Dir: "", Id: "new_1", Dirty: false } && Wiz.Work!.EndsWith("_new_1"), "documents: a new theme is unsaved, unchanged, and in the one new copy");
            Check(await Wiz.Settle() && asked.Count == 2, "documents: a theme with no changes is left without a question");

            // Rename through the name box's path, then save: the folder is made from the title, under the parent given to New.
            Wiz.SetTitle("Chkdoc One");
            await Wiz.Flush();
            Check(Wiz.State is { Dirty: true } s1 && s1.GetStr("title.en") == "Chkdoc One", "documents: the name box edit is in the form and marks the theme changed");
            Check(await Wiz.Save(), "documents: save a new theme", Wiz.NoticeText ?? "");
            var one = Path.Combine(parent, "chkdoc_one");
            Check(Wiz.State is { Dirty: false, Id: "chkdoc_one" } s2 && SamePath(s2.Dir, one) && File.Exists(Path.Combine(one, "form.json")) && Wiz.Work!.EndsWith("chkdoc_one"),
                  "documents: the first save makes the folder from the title, and the copy takes the id", Wiz.State?.Dir ?? "");
            Check(SamePath(Settings.Last, one) && File.ReadAllText(Settings.File).Contains("chkdoc_one"), "documents: a saved theme is the one to reopen next time");
            var list = MainWindow.SavedThemes(parent);
            Check(list.Count == 1 && list[0].title == "Chkdoc One", "documents: the theme menu lists it by its title", string.Join(",", list.Select(t => t.title)));

            // Save As: a second theme; the first stays as it was saved.
            Check(await Wiz.SaveAs("Chkdoc Two"), "documents: save as", Wiz.NoticeText ?? "");
            var two = Path.Combine(parent, "chkdoc_two");
            Check(Wiz.State is { Dirty: false, Id: "chkdoc_two" } s3 && SamePath(s3.Dir, two) && s3.GetStr("title.en") == "Chkdoc Two" && Directory.Exists(one) &&
                  File.ReadAllText(Path.Combine(one, "form.json")).Contains("Chkdoc One"), "documents: save as makes another theme and leaves the first alone");
            Check(MainWindow.SavedThemes(parent).Count == 2, "documents: both are in the menu");

            // Opening another theme while this one has changes asks first; Save writes them before it goes.
            Wiz.SetTitle("Chkdoc Two B");
            await Wiz.Flush();
            reply = Wiz.Answer.Save;
            asked.Clear();
            Check(await Wiz.Open(one) && asked.Count == 1, "documents: opening another theme asks about the changes", asked.Count + " questions");
            Check(Wiz.State is { Dirty: false } s4 && SamePath(s4.Dir, one) && s4.GetStr("title.en") == "Chkdoc One" && File.ReadAllText(Path.Combine(two, "form.json")).Contains("Chkdoc Two B"),
                  "documents: Save wrote the changes to the old theme, and the other one is open as saved");

            // A hand-made theme (theme.json, no form.json) opens as a changed copy that a save turns into a form.
            var hand = Path.Combine(root, "chkhand");
            CopyDir(dir, hand);
            File.Delete(Path.Combine(hand, "form.json"));
            asked.Clear();
            Check(await Wiz.Open(hand) && asked.Count == 0, "documents: a hand-made theme opens", Wiz.NoticeText ?? "");
            Check(Wiz.State is { Dirty: true } h && SamePath(h.HandmadeSource, hand), "documents: a hand-made theme opens already changed, so closing it asks");
            Check(await Wiz.Save() && Wiz.State is { Dirty: false, HandmadeSource: "" } && File.Exists(Path.Combine(hand, "form.json")), "documents: saving it makes it a form theme", Wiz.NoticeText ?? "");

            await ShipRuns();
        }
        finally
        {
            Wiz.Ask = null;
            Loc.I.Lang = "ko";
        }
    }

    /// <summary>Build and Phone on a fake builder: the lines it prints move the bar, its exit code says how it ended.</summary>
    static async Task ShipRuns()
    {
        var real = Ship.Runner;
        var fractions = new List<(double, bool)>();
        string[]? got = null;
        var logs = 0;
        void Log() => logs++;
        Ship.LogRequested += Log;
        var work = Wiz.Work!;
        string[] steps = ["building", "@step 1/6 form", "@step 2/6 bubbles", "@step 3/6 icons", "@step 4/6 resources", "@step 5/6 package", "@step 6/6 done"];
        try
        {
            Ship.Runner = (args, onLine) =>
            {
                got = args.ToArray();
                foreach (var l in steps) { onLine(l); fractions.Add((Ship.Fraction, Ship.Indeterminate)); }
                return Task.FromResult((0, "", ""));
            };
            await Ship.Run(Job.Build);
            Check(got is ["build", _, "--no-install", "--progress"] && SamePath(got[1], work), "ship: Build runs the verb on the working copy, with progress and no install", string.Join(" ", got ?? []));
            Check(fractions.Count == 7 && fractions[0] == (0, false) && fractions[3] == (2 / 6.0, false) && fractions[5].Item2 && fractions[6] == (1, false) &&
                  fractions.Zip(fractions.Skip(1), (a, b) => b.Item1 >= a.Item1).All(x => x), "ship: the @step lines move the bar forward, the package step has no length",
                  string.Join(" ", fractions.Select(f => f.Item1.ToString("0.00") + (f.Item2 ? "~" : ""))));
            Check(Ship.Running == Job.None && Ship.Last == Outcome.Done && Ship.LastJob == Job.Build && Ship.Fraction == 1 && !Wiz.Building && Ship.Log.Contains("@step 3/6 icons"),
                  "ship: a finished build is done, full, and the window is editable again");
            Check(Wiz.NoticeKind == "Good" && Wiz.NoticeText == Loc.T("nt_built") && Wiz.NoticeLink?.label == Loc.T("nt_show_file"), "ship: a built APK says so, with Show file");

            // The phone: exit 3 and 4 have their own words, and the APK still stands.
            Ship.Runner = (args, onLine) => { got = args.ToArray(); onLine("no device"); return Task.FromResult((3, "", "")); };
            await Ship.Run(Job.Phone);
            Check(got is ["install", _, "--progress"] && Ship.Last == Outcome.NoPhone && Wiz.NoticeKind == "Warn" && Wiz.NoticeText == Loc.T("nt_nophone") && Wiz.NoticeLink != null && logs == 0,
                  "ship: exit 3 is no phone: a warning with Show file, no log forced open", Wiz.NoticeText ?? "");
            Ship.Runner = (_, _) => Task.FromResult((4, "", ""));
            await Ship.Run(Job.Phone);
            Check(Ship.Last == Outcome.Unauthorized && Wiz.NoticeKind == "Warn" && Wiz.NoticeText == Loc.T("nt_allow"), "ship: exit 4 asks to tap Allow on the phone");
            Ship.Runner = (_, onLine) => { onLine("boom"); return Task.FromResult((1, "", "")); };
            await Ship.Run(Job.Build);
            Check(Ship.Last == Outcome.Failed && Wiz.NoticeKind == "Bad" && Wiz.NoticeText == Loc.T("nt_build_failed") && logs == 1 && Ship.Log.Contains("boom"),
                  "ship: a failed build is red and opens the log");
            Ship.Runner = (_, _) => Task.FromResult((0, "", ""));
            await Ship.Run(Job.Phone);
            Check(Ship.Last == Outcome.Done && Wiz.NoticeText == Loc.T("nt_installed") && Wiz.NoticeLink == null, "ship: an installed theme says where to find it in KakaoTalk");

            // One job at a time; a click made early waits and is taken back by a second click; a run clears the wait.
            var gate = new TaskCompletionSource<(int, string, string)>();
            var started = 0;
            Ship.Runner = (_, _) => { started++; return gate.Task; };
            var first = Ship.Run(Job.Build);
            var second = Ship.Run(Job.Phone);
            await Until(() => started == 1, 10000);   // the run first waits for the edits to be in the copy
            Check(Ship.Running == Job.Build && Wiz.Building && started == 1, "ship: a second run while one is going does not start", started + " started");
            Check(Ship.Decide(Job.Phone, Ship.Running, Ship.Queued, 0, Ship.Last, Ship.LastJob, TimeSpan.Zero) == BtnMode.Locked, "ship: the other button is locked meanwhile");
            Ship.Queue(Job.Phone);
            Check(Ship.Queued == Job.Phone, "ship: a click made early waits");
            Ship.Queue(Job.Phone);
            Check(Ship.Queued == Job.None, "ship: a second click on a waiting job takes it back");
            gate.SetResult((0, "", ""));
            await first;
            await second;
            Check(Ship.Running == Job.None && !Wiz.Building && Ship.Last == Outcome.Done, "ship: the run ends and the phone window is editable again");
        }
        finally
        {
            Ship.Runner = real;
            Ship.LogRequested -= Log;
        }
    }

    /// <summary>The colour in focus, a bubble colour edit, the issues on chips and zones, and the Build jump.</summary>
    static async Task Colours(Worker w)
    {
        var json = (Func<string, JsonNode?>)(s => JsonValue.Create(s));
        // The roles come from the frames the worker drew.
        var home = await FrameFor("home");
        var chat = await FrameFor("chat");
        Check(home != null && Zones.OfRole(home.Zones, "bg").Any(), "role: the home frame has a zone of the bg colour");
        Check(chat != null && Zones.OfRole(chat.Zones, "bubble.me_fill").Any() && Zones.OfRole(chat.Zones, "bubble.you_fill").Any(),
              "role: the chat frame has zones for both sides' bubble colour");
        Check(Wiz.ViewShows("chat", "bubble.me_fill"), "role: ViewShows finds a view that has the colour");

        var seen = 0;
        void Heard() => seen++;
        Wiz.SelectedRoleChanged += Heard;
        Wiz.SelectRole("accent");
        Wiz.SelectRole("accent");
        Wiz.SelectRole(null);
        Wiz.SelectedRoleChanged -= Heard;
        Check(seen == 2 && Wiz.SelectedRole == null, "role: choosing a colour raises the event once, and again when it is let go", seen + " events");

        // A bubble colour set through Wiz changes the chat frame.
        var before = Pixels(chat?.Image);
        Wiz.SetLater("bubble.me_fill", json("#12AB34"));
        Check(await Until(() => w.FrameOf("chat") is { } c && w.IsCurrent(c) && !w.EditsPending) && !Pixels(w.FrameOf("chat")?.Image).SequenceEqual(before),
              "a bubble colour set through Wiz changes the chat frame");
        Check(Wiz.State?.GetStr("bubble.me_fill").ToUpperInvariant() == "#12AB34", "the bubble colour is in the state");

        // Edits that go together leave as one `set`.
        var sent = w.SetsSent;
        Wiz.SetManyLater(("bubble.round", JsonValue.Create(0.2)), ("bubble.tail", JsonValue.Create(false)));
        await Wiz.Flush();
        Check(w.SetsSent - sent == 1 && Wiz.State?.GetBool("bubble.tail", true) == false, "two edits made together are one set", (w.SetsSent - sent) + " sets");

        // A warning: text on its own background cannot be read; it is a ring on the chip and a dot on the pill.
        var bg = Wiz.State?.GetStr("colors.bg") ?? "#FFFFFF";
        Wiz.SetLater("colors.text", json(bg));
        await Wiz.Flush();
        Check(await Until(() => Wiz.SeverityOf("colors.text") == 1), "issues: text on its own background is a warning on the text chip", "severity " + Wiz.SeverityOf("colors.text"));
        Check(Wiz.IssuesOf("colors.bg").Any() && Wiz.Describe(Wiz.IssuesOf("colors.text").First().issue, false) != "", "issues: the same warning is on the background chip, with words");
        Check(await Until(() => Wiz.Severity("home") >= 1 || Wiz.Severity("chat") >= 1), "issues: a view with a warning gets a dot on its pill");
        Wiz.SetLater("colors.text", json("#111111"));

        // An error: a colour that is not a colour. Build leads to the first one.
        Wiz.SetLater("colors.accent", json("#GGG"));
        await Wiz.Flush();
        Check(await Until(() => Wiz.SeverityOf("colors.accent") == 2), "issues: a bad colour is an error on its chip", "severity " + Wiz.SeverityOf("colors.accent"));
        Check(Wiz.State?.Errors.Count > 0, "build: the error count is more than zero", (Wiz.State?.Errors.Count ?? 0) + " errors");
        Wiz.Show("home");
        var onHome = await FrameFor("home");
        await FrameFor("chat");
        var first = Wiz.FirstError();
        Check(first is { zone: not null } && Wiz.IssueText(first.Value.view == "chat" ? w.FrameOf("chat")! : onHome!, first.Value.zone) != "", "build: the first error has a zone on the phone, and words for its dot");
        string? jumped = null;
        void Jump(string id) => jumped = id;
        Wiz.JumpRequested += Jump;
        Wiz.JumpToFirstError();
        Wiz.JumpRequested -= Jump;
        Check(first is { } f && f.zone is { } z && jumped == z.Id && (z.Kind == "nav" || Wiz.Screen == f.view), "build: Build leads to the view and the zone of the first error", jumped ?? "none");
        Wiz.SetLater("colors.accent", json("#2060C0"));
        await Wiz.Flush();
        Check(await Until(() => Wiz.State?.Errors.Count == 0) && Wiz.FirstError() == null, "build: with the error mended there is none to lead to");
    }

    /// <summary>The Fine-tune editor's session: the chat on the phone and the bubbles sheet kept drawn while guides are edited.</summary>
    static async Task Tuning(string dir, Worker w)
    {
        // A bubble picture: 80 x 60, a clear 8 px frame around an opaque body whose colour changes along its width, so a
        // moved stretch band changes the drawing.
        var file = Path.Combine(Path.GetDirectoryName(dir)!, "bubble.png");
        var px = new byte[80 * 60 * 4];
        for (var y = 0; y < 60; y++)
            for (var x = 0; x < 80; x++)
            {
                var i = (y * 80 + x) * 4;
                var inside = x >= 8 && x < 72 && y >= 8 && y < 52;
                px[i] = (byte)(x * 3); px[i + 1] = (byte)(80 + y); px[i + 2] = (byte)(255 - x * 3); px[i + 3] = (byte)(inside ? 255 : 0);
            }
        var enc = new PngBitmapEncoder();
        enc.Frames.Add(BitmapFrame.Create(BitmapSource.Create(80, 60, 96, 96, System.Windows.Media.PixelFormats.Bgra32, null, px, 80 * 4)));
        using (var fs = File.Create(file)) enc.Save(fs);

        var trimmed = Ui.LoadTrimmed(file);
        Check(trimmed is { PixelWidth: 64, PixelHeight: 44 }, "fine-tune: the picture is trimmed to its pixels", trimmed == null ? "null" : trimmed.PixelWidth + "x" + trimmed.PixelHeight);

        var (ok, _) = await Wiz.Put("bubble.file", file);
        Check(ok && Wiz.State?.HasImage("bubble.file") == true && Wiz.State.GetStr("bubble.style") == "image", "fine-tune: a bubble picture is put and the bubbles use it");
        var gs = GuideSet.From(Wiz.State!.GetNums("bubble.x"), Wiz.State.GetNums("bubble.y"), Wiz.State.GetNums("bubble.pad"));
        Check(gs.X1 - gs.X0 >= Guides.Gap - 1e-9 && gs.Y1 - gs.Y0 >= Guides.Gap - 1e-9 && gs.Pad.All(p => p is >= 0 and <= Guides.PadMax),
              "fine-tune: the guessed guides are inside the limits", string.Join(",", gs.X) + " " + string.Join(",", gs.Y) + " " + string.Join(",", gs.Pad));

        Wiz.Show("home");
        Wiz.SetFineTune(true);
        Check(Wiz.FineTuneOn && Wiz.Screen == "chat", "fine-tune: opening it puts the chat on the phone");
        var sheet = await Until(() => w.FrameOf("bubbles") is { } b && w.IsCurrent(b) && b.W == 720 && b.H == 1180);
        Check(sheet, "fine-tune: the bubbles sheet is drawn (720 x 1180) while it is open");
        var before = Pixels(w.FrameOf("bubbles")?.Image);

        // A drag is a stream of edits; the worker draws the newest and the sheet changes with it.
        for (var i = 0; i < 8; i++)
        {
            var g = Guides.Apply(gs, Guide.X1, 0.6 + i * 0.03, 0);
            Wiz.SetLater("bubble.x", new JsonArray(JsonValue.Create(g.X0), JsonValue.Create(g.X1)));
        }
        await Wiz.Flush();
        var moved = await Until(() => w.FrameOf("bubbles") is { } b && w.IsCurrent(b) && !w.EditsPending);
        Check(moved && !Pixels(w.FrameOf("bubbles")?.Image).SequenceEqual(before), "fine-tune: dragging a band guide redraws the bubbles sheet");
        var want = Guides.Apply(gs, Guide.X1, 0.6 + 7 * 0.03, 0).X1;
        Check(Wiz.State?.GetNums("bubble.x") is [_, var hi] && Math.Abs(hi - want) < 1e-9, "fine-tune: the last guide position is the one kept", Wiz.State == null ? "" : string.Join(",", Wiz.State.GetNums("bubble.x")));

        // The worker clamps what a drag could not (a pad past its limit).
        Wiz.SetLater("bubble.pad", new JsonArray(JsonValue.Create(0.9), JsonValue.Create(0.0), JsonValue.Create(0.2), JsonValue.Create(0.2)));
        await Wiz.Flush();
        Check(Wiz.State?.GetNums("bubble.pad") is [0.45, ..], "fine-tune: a box edge past the limit is held at 0.45 by the form too");

        Wiz.SetFineTune(false);
        Check(!Wiz.FineTuneOn, "fine-tune: closing it");

        // Removing the picture hands the bubbles back to the drawn style in the same set.
        var sent = w.SetsSent;
        Wiz.Remove("bubble.file");
        await Wiz.Flush();
        Check(w.SetsSent - sent == 1 && Wiz.State?.HasImage("bubble.file") == false && Wiz.State.GetStr("bubble.style") == "drawn",
              "removing the bubble picture also returns the style to drawn, in one set", (w.SetsSent - sent) + " sets");
    }
}
