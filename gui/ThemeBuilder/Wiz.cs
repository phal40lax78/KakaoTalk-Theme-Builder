using System.Globalization;
using System.IO;
using System.Text.Json.Nodes;

namespace KakaoTheme.Gui;

/// <summary>The window's one session: the open theme's state, the view on the phone and its frame, and the worker
/// that holds the theme. Edits are sent to the worker (Worker.cs), which merges them; nothing here writes a file.
/// Everything runs on the UI thread.</summary>
public static class Wiz
{
    public static Worker? Worker { get; private set; }
    public static FormState? State { get; private set; }
    /// <summary>The working copy that every edit, a build and the preview use.</summary>
    public static string? Work => State?.Work;
    public static string? NoticeText { get; private set; }

    /// <summary>The view the phone shows: apps (the phone's app screen), home, chat, or lock.</summary>
    public static string Screen { get; private set; } = "home";
    /// <summary>The newest frame of Screen.</summary>
    public static Frame? Shown { get; private set; }

    /// <summary>The state was replaced (and no edit is still on its way, so a slider is not pulled back mid-drag).</summary>
    public static event Action? Changed;
    /// <summary>A frame of Screen is there to show.</summary>
    public static event Action<Frame>? FrameShown;
    /// <summary>A frame of any view arrived (the pills' issue dots follow the frames).</summary>
    public static event Action? FramesChanged;
    public static event Action? ScreenChanged;
    /// <summary>The worker's phase, its wait or its error changed.</summary>
    public static event Action? StatusChanged;
    public static event Action? NoticeChanged;

    /// <summary>A build or USB install is running: the phone is read-only.</summary>
    public static bool Building { get; private set; }
    public static event Action? BuildingChanged;

    public static void BuildBusy(bool on)
    {
        Building = on;
        BuildingChanged?.Invoke();
    }

    /// <summary>The colour of the notice ("Bad", "Warn" or "Good": the App.xaml brush) and the one thing it offers to do (Show file).</summary>
    public static string NoticeKind { get; private set; } = "Bad";
    public static (string label, Action act)? NoticeLink { get; private set; }

    public static void Notice(string? text, string kind = "Bad", (string label, Action act)? link = null)
    {
        NoticeText = text;
        NoticeKind = kind;
        NoticeLink = link;
        NoticeChanged?.Invoke();
    }

    // ---- the worker ----

    /// <summary>Starts the worker (once); true when it said hello. It needs Python, so call it after Setup found one.</summary>
    public static async Task<bool> Start()
    {
        if (Worker == null)
        {
            var w = Worker = new Worker();
            w.StateArrived += st =>
            {
                State = FormState.FromJson(st);
                // The folder to reopen next time: the last saved one (a theme never saved has none, and keeps the older choice).
                if (State is { Dir.Length: > 0 } s && Settings.Last != s.Dir) { Settings.Last = s.Dir; Settings.Save(); }
                if (!w.EditsPending) Changed?.Invoke();
            };
            w.FrameReady += f =>
            {
                if (f.View == Screen) { Shown = f; FrameShown?.Invoke(f); }
                FramesChanged?.Invoke();
            };
            w.StatusChanged += () => StatusChanged?.Invoke();
            w.EditFailed += msg => Notice(msg);
        }
        await Worker.Start();
        return Worker.Phase == WorkerPhase.Ready;
    }

    public static void Shutdown() => Worker?.Shutdown();

    /// <summary>Makes `view` the one on the phone; a frame already drawn for it shows at once.</summary>
    public static void Show(string view)
    {
        if (view == Screen && Shown?.View == view) return;
        Screen = view;
        ScreenChanged?.Invoke();
        Worker?.Want(view);
        if (Worker?.FrameOf(view) is { } f) { Shown = f; FrameShown?.Invoke(f); }
    }

    // ---- themes ----

    /// <summary>What the Save / Don't save / Cancel question was answered with.</summary>
    public enum Answer { Save, Dont, Cancel }

    /// <summary>The window's way of asking that question (given the theme's name); null for a run with no window.</summary>
    public static Func<string, Task<Answer>>? Ask { get; set; }

    /// <summary>Before something that leaves the open theme (New, Open, a window close): when it has unsaved changes, asks what to
    /// do with them. False when the user cancelled, or chose Save and the save failed: the theme stays open.</summary>
    public static async Task<bool> Settle()
    {
        await Flush();   // an edit made a moment ago is a change too
        if (State is not { Dirty: true } st || Ask == null) return true;
        switch (await Ask(st.Title(Loc.I.Lang)))
        {
            case Answer.Save: return await Save();
            case Answer.Dont: return true;
            default: return false;
        }
    }

    public static async Task<bool> New(string parent, string title)
    {
        if (!await Settle()) return false;
        return await Do("create", new JsonObject { ["parent"] = parent, ["title"] = title });
    }

    public static async Task<bool> Open(string dir)
    {
        if (!File.Exists(Path.Combine(dir, "form.json")) && !File.Exists(Path.Combine(dir, "theme.json")))
        {
            Notice(Loc.T("err_no_theme"));
            return false;
        }
        if (!await Settle()) return false;
        return await Do("open", new JsonObject { ["dir"] = Path.GetFullPath(dir) });
    }

    /// <summary>Writes the working copy to its theme folder (a new theme's folder is named after its title, here).</summary>
    public static async Task<bool> Save()
    {
        await Flush();   // `save` is sent ahead of a waiting `set` (Worker.Pump): the last edits must be in the copy first
        return await Do("save", new JsonObject());
    }

    /// <summary>Writes the working copy as another theme (a new folder, a new title and id); the open theme's folder is left as it is.</summary>
    public static async Task<bool> SaveAs(string title)
    {
        await Flush();
        return await Do("save_as", new JsonObject { ["title"] = title });
    }

    /// <summary>The name box: it holds the title of the language the window is in.</summary>
    public static void SetTitle(string text) => SetLater("title." + Loc.I.Lang, JsonValue.Create(text));

    static async Task<bool> Do(string op, JsonObject args)
    {
        if (Worker == null) return false;
        Notice(null);
        var r = await Worker.Request(op, args);
        if (!r.Ok) Notice(r.Error);
        return r.Ok;
    }

    // ---- edits ----

    /// <summary>The value a control should show: an edit still waiting to be written, else the stored one.</summary>
    public static JsonNode? Current(string key) =>
        Worker != null && Worker.TryPending(key, out var v) ? v?.DeepClone() : State?.At(key)?.DeepClone();

    /// <summary>An edit was made (and may not be in the state yet): what shows a colour redraws from Current at once.</summary>
    public static event Action? Edited;

    /// <summary>An edit of one form key (a colour, a slider, a removed picture); the worker merges the ones made while it is busy.</summary>
    public static void SetLater(string key, JsonNode? value) => SetManyLater((key, value));

    /// <summary>Edits that go together leave as one `set` (see Worker.SetMany).</summary>
    public static void SetManyLater(params (string key, JsonNode? value)[] edits)
    {
        if (State == null) return;
        Worker?.SetMany(edits);
        Edited?.Invoke();
    }

    /// <summary>Takes a picture out of its slot. The bubble picture also hands the bubbles back to the drawn style, in the
    /// same `set`, so the style never says "my picture" with no picture.</summary>
    public static void Remove(string key)
    {
        if (key == "bubble.file") SetManyLater(("bubble.file", null), ("bubble.style", JsonValue.Create("drawn")));
        else SetLater(key, null);
    }

    /// <summary>The file picker, then the picture into the slot (a place with no zone to drop on: a chip's popover). False when
    /// the picker was cancelled or the picture refused.</summary>
    public static async Task<bool> PutPicked(string key) =>
        !Building && Ui.PickPicture() is { } f && (await Put(key, f)).ok;

    /// <summary>Completes when every edit made so far is in the working copy; called before anything that must see them.</summary>
    public static Task Flush() => Worker?.Idle() ?? Task.CompletedTask;

    /// <summary>Puts a picture file into the form. `rev` is the worker revision that has it (a frame at or above it shows it).</summary>
    public static async Task<(bool ok, int rev)> Put(string key, string file)
    {
        if (Worker == null) return (false, 0);
        Notice(null);
        var r = await Worker.Request("put", new JsonObject { ["key"] = key, ["file"] = file });
        // A picture Pillow cannot open: say so in the user's language (the raw PIL text is no help to a novice).
        if (!r.Ok) Notice(r.Error?.Contains("cannot read image") == true ? Loc.T("err_bad_image") : r.Error);
        return (r.Ok, r.Rev);
    }

    public static Task<bool> Preset(string name) => Do("preset", new JsonObject { ["name"] = name });

    // ---- issues ----

    public static string Describe(Issue i, bool error)
    {
        var k = (error ? "err_" : "warn_") + i.Code;
        if (!Loc.Has(k)) return i.Text;
        return string.Format(CultureInfo.InvariantCulture, Loc.T(k), i.Ratio, KeyName(i.Key), i.With == null ? "" : KeyName(i.With));
    }

    /// <summary>The human name of a form key: "colors.text" reads as "Text", "tabs.chats" as "Chats tab".</summary>
    public static string KeyName(string key)
    {
        var seg = key.Split('.');
        foreach (var k in new[] { "col_" + seg[^1], "bub_" + seg[^1], "img_" + key.Replace('.', '_') })
            if (Loc.Has(k)) return Loc.T(k);
        return key;
    }

    /// <summary>Does the zone show this form key: the picture it takes, the colour role of "colors.&lt;role&gt;", or the
    /// fill or border of the bubbles of one side ("bubble.me_fill")?</summary>
    public static bool Shows(Zone z, string key) =>
        z.Key == key || (key.StartsWith("colors.") && z.Role == key[7..]) || (key.StartsWith("bubble.") && Zones.Matches(z, key));

    /// <summary>The issues that name a form key (as the key itself or the one it is compared with), errors first.</summary>
    public static IEnumerable<(Issue issue, bool error)> IssuesOf(string key)
    {
        if (State is not { } st) yield break;
        foreach (var (list, error) in new[] { (st.Errors, true), (st.Warnings, false) })
            foreach (var i in list)
                if (i.Key == key || i.With == key) yield return (i, error);
    }

    /// <summary>2 = an error names the key, 1 = a warning does, 0 = nothing (a chip's ring).</summary>
    public static int SeverityOf(string key) => IssuesOf(key).Aggregate(0, (w, t) => Math.Max(w, t.error ? 2 : 1));

    /// <summary>What an issue dot says: one line per issue that points at this zone of the frame.</summary>
    public static string IssueText(Frame f, Zone z) => string.Join("\n", IssueZones(f).Where(t => t.zone == z).Select(t => Describe(t.issue, t.error)));

    // ---- the colour in focus ----

    /// <summary>The colour that a chip and the elements showing it both point at: a role ("accent") or a bubble colour
    /// ("bubble.me_fill"); null when none. Hovering or opening a chip sets it, and so does clicking an element.</summary>
    public static string? SelectedRole { get; private set; }
    public static event Action? SelectedRoleChanged;

    public static void SelectRole(string? sel)
    {
        if (SelectedRole == sel) return;
        SelectedRole = sel;
        SelectedRoleChanged?.Invoke();
    }

    static readonly string[] BubbleColors = ["me_fill", "me_border", "you_fill", "you_border"];

    /// <summary>The name SelectedRole uses for a zone's role: the four bubble colours are not roles of "colors".</summary>
    public static string Sel(string role) => BubbleColors.Contains(role) ? "bubble." + role : role;

    /// <summary>The form key of a selected colour.</summary>
    public static string ColorKey(string sel) => sel.StartsWith("bubble.") ? sel : "colors." + sel;

    /// <summary>Does the view show the colour somewhere in its last frame?</summary>
    public static bool ViewShows(string view, string sel) =>
        Worker?.FrameOf(view) is { } f && f.Zones.Any(z => Zones.Matches(z, sel));

    // ---- jumping to a problem ----

    /// <summary>The first error that has a place on the phone: its view (the one on screen first), the zone and the issue.</summary>
    public static (string view, Zone zone, Issue issue)? FirstError()
    {
        if (State is not { } st) return null;
        foreach (var e in st.Errors)
            foreach (var v in new[] { Screen, "home", "chat", "lock", "apps" }.Distinct())   // apps: the launcher's only zone
                if (Worker?.FrameOf(v) is { } f)
                    foreach (var (z, i, error) in IssueZones(f))
                        if (error && i == e) return (v, z, i);
        return null;
    }

    /// <summary>The phone should point at this zone (pulse it and open what a click on it opens).</summary>
    public static event Action<string>? JumpRequested;

    /// <summary>Build with errors: shows the view of the first error and points at it. An error with no place on the phone
    /// (the name) goes to the notice line, so the click never does nothing.</summary>
    public static void JumpToFirstError()
    {
        if (FirstError() is not { } t)
        {
            if (State?.Errors.FirstOrDefault() is { } e) Notice(Describe(e, true));
            return;
        }
        // An error on the lock screen shows as a dot on Home's back icon: go there, then point at the real zone.
        if (t.zone.Kind == "nav" && t.zone.To is { } to)
        {
            Show(to);
            if (FirstError() is { } u && u.zone.Kind != "nav") t = u;
        }
        else Show(t.view);
        JumpRequested?.Invoke(t.zone.Id);
    }

    // ---- the bubble Fine-tune editor ----

    /// <summary>The Fine-tune editor is open: the phone shows the chat, and the bubbles sheet is kept drawn beside it.</summary>
    public static bool FineTuneOn { get; private set; }
    public static event Action? FineTuneChanged;

    public static void SetFineTune(bool on)
    {
        if (FineTuneOn == on) return;
        FineTuneOn = on;
        if (on) Show("chat");
        Worker?.Also(on ? "bubbles" : null);
        FineTuneChanged?.Invoke();
    }

    /// <summary>The zones of a frame that an issue points at, with the issue. An issue about a picture or colour that sits
    /// on another view (the lock screen's) points at the nav zone that leads there.</summary>
    public static IEnumerable<(Zone zone, Issue issue, bool error)> IssueZones(Frame f)
    {
        var st = State;
        if (st == null) yield break;
        foreach (var (list, error) in new[] { (st.Errors, true), (st.Warnings, false) })
            foreach (var i in list)
            {
                var keys = i.With == null ? new[] { i.Key } : new[] { i.Key, i.With };
                foreach (var key in keys)
                {
                    var here = f.Zones.Where(z => z.Kind != "nav" && Shows(z, key)).ToList();
                    if (here.Count > 0) { foreach (var z in here) yield return (z, i, error); continue; }
                    foreach (var nav in f.Zones.Where(z => z.Kind == "nav" && z.To != null && Worker?.FrameOf(z.To) is { } g && g.Zones.Any(z2 => Shows(z2, key))))
                        yield return (nav, i, error);
                }
            }
    }

    /// <summary>What a pill shows for a view: 2 = an error is on it, 1 = a warning, 0 = nothing (read from the frame drawn last).
    /// A back icon's dot is the other view's issue, which that view's own pill shows, so it does not count here.</summary>
    public static int Severity(string view)
    {
        var f = Worker?.FrameOf(view);
        if (f == null) return 0;
        var worst = 0;
        foreach (var (z, _, error) in IssueZones(f)) if (z.Kind != "nav") worst = Math.Max(worst, error ? 2 : 1);
        return worst;
    }
}
