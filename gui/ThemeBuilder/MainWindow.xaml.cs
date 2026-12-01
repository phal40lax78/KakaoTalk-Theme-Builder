using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using Microsoft.Win32;

namespace KakaoTheme.Gui;

/// <summary>The one window: the toolbar (app icon, the theme's name and menu, the getting-ready chip, Build, Phone, language),
/// the Home and Chat pills, the phone and the notice line. It holds no theme rule; the phone edits through Wiz, the Python worker
/// writes the theme, and Setup, Ship and Settings keep the rest. What it does own is the order of things at startup, and the
/// questions it must ask (the licence, "save the changes?").</summary>
public partial class MainWindow : Window
{
    bool settingPill, settingLang, settingName;
    bool toolsChecked;      // Setup.Refresh has looked once: before that nothing about the tools is known, so nothing is shown
    bool localDirty;        // an edit was made that the state does not say yet (the star must not wait for the worker)
    bool touched;           // the user has edited something this session: the ghost line under the phone has done its job
    bool booting, opened;   // the worker is being started / a first theme was asked for
    bool saveAs;            // the name box is asking for a new title
    bool closeOk;
    TaskCompletionSource<Wiz.Answer>? asking;
    string askTitle = "";
    readonly DispatcherTimer tick = new() { Interval = TimeSpan.FromMilliseconds(500) };

    public MainWindow()
    {
        Settings.Load();
        Loc.I.Lang = Settings.Lang;
        InitializeComponent();
        // On a 1080p screen at 125 % the work area is about 824-864 DIP: 860 barely fits, and Windows' staggered default
        // spot (64 px down and more) pushed the notice row at the bottom off-screen. Clamp, and centre in the work area.
        var work = SystemParameters.WorkArea;
        Width = Math.Min(Width, work.Width);
        Height = Math.Min(Height, work.Height);
        WindowStartupLocation = WindowStartupLocation.CenterScreen;
        settingLang = true;
        KoBtn.IsChecked = Loc.I.Lang == "ko";
        EnBtn.IsChecked = Loc.I.Lang == "en";
        settingLang = false;

        Wiz.Ask = AskAsync;
        Wiz.Changed += OnChanged;
        Wiz.Edited += OnEdited;
        Wiz.NoticeChanged += Chrome;
        Wiz.FramesChanged += Chrome;
        Wiz.ScreenChanged += Chrome;
        Wiz.SelectedRoleChanged += Chrome;
        Wiz.BuildingChanged += Chrome;
        Wiz.StatusChanged += OnStatus;
        Wiz.FineTuneChanged += () => Fine.Visibility = Wiz.FineTuneOn ? Visibility.Visible : Visibility.Collapsed;
        Loc.Changed += Chrome;
        Setup.Changed += OnSetup;
        Ship.Changed += OnShip;
        Ship.LogRequested += () => ShowLog(Ship.LastJob);
        tick.Tick += (_, _) => Buttons();
        tick.Start();
        Chrome();

        Loaded += async (_, _) =>
        {
            if (Builder.Root == null) { Wiz.Notice(Loc.T("err_no_root")); return; }
            await Setup.Refresh();
            toolsChecked = true;
            Chrome();
            var fetch = Setup.EnsureAll();   // what is missing is fetched on its own, in order; the licence is asked before the Android part
            await Boot();                    // Python is there at once on a second run: the phone does not wait for the rest
            await fetch;
        };
    }

    // ---- startup ----

    /// <summary>Starts the worker as soon as Python passes, then opens a theme. Called again whenever Setup changes, so a first run
    /// (Python fetched a moment ago) starts it the moment the fetch is done.</summary>
    async Task Boot()
    {
        if (booting || Builder.Root == null || !Setup.Python.Ok) return;
        booting = true;
        if (!await Wiz.Start()) return;   // the phone says why and offers Retry; OnStatus goes on from there
        await OpenFirst();
    }

    /// <summary>The theme the window starts on: the one that was open last time, else a new unsaved one.</summary>
    async Task OpenFirst()
    {
        if (opened) return;
        opened = true;
        if (Settings.Last is { Length: > 0 } last && Directory.Exists(last) && await Wiz.Open(last)) return;
        await Wiz.New(ThemesDir, Loc.T("th_default"));   // a named theme from the start: an empty title is a build error (title_empty)
    }

    static string ThemesDir
    {
        get
        {
            var d = Path.Combine(Builder.Data, "themes");
            Directory.CreateDirectory(d);
            return d;
        }
    }

    void OnStatus()
    {
        if (booting && !opened && Wiz.Worker?.Phase == WorkerPhase.Ready && Wiz.State == null) _ = OpenFirst();   // after a Retry
        Chrome();
    }

    void OnSetup()
    {
        Chrome();
        _ = Boot();
        if (ChipPop.IsOpen) FillChip();
    }

    void OnShip()
    {
        Buttons();
        if (LogPop.IsOpen && LogBox.Text != Ship.Log) { LogBox.Text = Ship.Log; LogBox.ScrollToEnd(); }
    }

    // ---- chrome ----

    void OnChanged()
    {
        localDirty = false;
        Chrome();
    }

    void OnEdited()
    {
        if (!touched) { touched = true; Ghost.Visibility = Visibility.Collapsed; }
        if (localDirty) return;
        localDirty = true;
        SaveBtn.Visibility = Visibility.Visible;
    }

    void Chrome()
    {
        var st = Wiz.State;
        SyncName();
        SaveBtn.Visibility = st != null && (st.Dirty || localDirty) ? Visibility.Visible : Visibility.Collapsed;
        SaveBtn.IsEnabled = Wiz.Worker != null && !Wiz.Building;
        // The one instruction in the window: only under a new, untouched theme (the phone itself teaches the rest).
        Ghost.Visibility = st != null && st.Dir.Length == 0 && !touched ? Visibility.Visible : Visibility.Collapsed;
        // An empty title is the only error the name box owns: it shows on the box, not as words.
        NameBox.BorderBrush = Ui.B(st?.Errors.Any(i => i.Code == "title_empty") == true ? "Bad" : "LineStrong");
        MenuBtn.IsEnabled = Wiz.Worker != null;
        NoticeText.Text = Wiz.NoticeText ?? "";
        NoticeText.Foreground = Ui.B(Wiz.NoticeKind);
        NoticeText.ToolTip = Ship.LastJob == Job.Phone && Ship.Last == Outcome.NoPhone && Wiz.NoticeText != null ? Loc.T("nt_nophone_tip") : null;
        NoticeLink.Visibility = Wiz.NoticeLink != null && Wiz.NoticeText != null ? Visibility.Visible : Visibility.Collapsed;
        NoticeLink.Content = Wiz.NoticeLink?.label;
        Pill(AppsPill, "prev_apps", "apps");
        Pill(HomePill, "prev_home", "home");
        Pill(ChatPill, "prev_chat", "chat");
        Pill(LockPill, "prev_lock", "lock");
        settingPill = true;
        AppsPill.IsChecked = Wiz.Screen == "apps";
        HomePill.IsChecked = Wiz.Screen == "home";
        ChatPill.IsChecked = Wiz.Screen == "chat";
        LockPill.IsChecked = Wiz.Screen == "lock";
        settingPill = false;
        if (asking != null) AskText.Text = string.Format(Loc.T("ask_unsaved"), askTitle);

        // The getting-ready chip: one weighted bar over the three downloads; red with Retry when an attempt failed.
        var failed = Setup.Failure != null;
        ChipBtn.Visibility = toolsChecked && (!Setup.AllOk || failed) ? Visibility.Visible : Visibility.Collapsed;
        ChipRetry.Visibility = ChipBtn.Visibility == Visibility.Visible && failed && !Setup.Busy ? Visibility.Visible : Visibility.Collapsed;
        ChipBar.Value = failed ? 0 : Setup.Percent;
        ChipText.Text = failed ? Loc.T("rd_failed") : string.Format(Loc.T("rd_chip"), (int)Setup.Percent);
        ChipText.Foreground = Ui.B(failed ? "Bad" : "Ink");
        // The Android licence is Google's to ask: a banner until the user agrees (an SDK already there counts as agreed).
        LicenceBar.Visibility = toolsChecked && Setup.NeedLicence ? Visibility.Visible : Visibility.Collapsed;
        Buttons();
    }

    /// <summary>The name box holds the title of the language the window is in. While it has the keyboard it is never rewritten
    /// (Python strips the title, which would eat a space just typed); it catches up when it loses it.</summary>
    void SyncName()
    {
        var st = Wiz.State;
        NameBox.IsEnabled = st != null && !Wiz.Building;
        if (!saveAs && !NameBox.IsKeyboardFocused)
        {
            var text = st == null ? "" : Wiz.Current("title." + Loc.I.Lang)?.ToString() ?? "";
            if (NameBox.Text != text)
            {
                settingName = true;
                NameBox.Text = text;
                settingName = false;
            }
        }
        Hint();
    }

    /// <summary>The grey words in an empty name box: what the theme is called in the other language, else a plain default.</summary>
    void Hint()
    {
        if (NameBox.Text.Length > 0 || Wiz.State == null) { NameHint.Text = ""; return; }
        if (saveAs) { NameHint.Text = Loc.T("th_saveas_hint"); return; }
        var other = Wiz.Current("title." + (Loc.I.Lang == "ko" ? "en" : "ko"))?.ToString()?.Trim();
        NameHint.Text = string.IsNullOrEmpty(other) ? Loc.T("th_default") : other;
    }

    void Name_Changed(object sender, TextChangedEventArgs e)
    {
        if (settingName) return;
        Hint();
        if (!saveAs) Wiz.SetTitle(NameBox.Text);
    }

    void Name_Lost(object sender, KeyboardFocusChangedEventArgs e)
    {
        if (saveAs) EndSaveAs();
        else SyncName();
    }

    async void Name_Key(object sender, KeyEventArgs e)
    {
        if (e.Key == Key.Escape && saveAs)
        {
            e.Handled = true;
            EndSaveAs();
            Keyboard.ClearFocus();
        }
        else if (e.Key == Key.Enter)
        {
            e.Handled = true;
            if (!saveAs) { Keyboard.ClearFocus(); return; }
            var title = NameBox.Text.Trim();
            if (title.Length == 0) return;
            saveAs = false;
            Keyboard.ClearFocus();
            await DoSaveAs(title);
        }
    }

    // ---- the pills and the language ----

    /// <summary>The pill's text, and a dot when an error (red) or a warning (amber) sits on that view. While a colour is in
    /// focus, a quiet dot marks the other view that also shows it.</summary>
    static void Pill(RadioButton b, string text, string view)
    {
        var row = new StackPanel { Orientation = Orientation.Horizontal };
        row.Children.Add(new TextBlock { Text = Loc.T(text) });
        var sev = Wiz.Severity(view);
        var also = sev == 0 && Wiz.SelectedRole is { } sel && view != Wiz.Screen && Wiz.ViewShows(view, sel);
        if (sev > 0 || also)
            row.Children.Add(new System.Windows.Shapes.Ellipse { Width = 9, Height = 9, Margin = new Thickness(8, 1, 0, 0), Fill = Ui.B(sev == 2 ? "Bad" : sev == 1 ? "Warn" : "Muted") });
        b.Content = row;
    }

    void Pill_Checked(object sender, RoutedEventArgs e)
    {
        if (settingPill || sender is not RadioButton { Tag: string t }) return;
        Wiz.Show(t);
    }

    // Checked fires while the XAML is still being read, possibly before Tag is set: only a real Tag counts.
    void Lang_Checked(object sender, RoutedEventArgs e)
    {
        if (settingLang || sender is not RadioButton { Tag: string t }) return;
        Loc.I.Lang = t;
        Settings.Lang = t;
        Settings.Save();
    }

    // ---- the theme menu, Save, Save As, Info ----

    /// <summary>The saved themes under `root` (a folder with a form.json or a theme.json), most recently saved first, with the name to show.
    /// A folder's own mtime moves only when entries are added or removed, so the order is by its newest save file.</summary>
    internal static List<(string dir, string title)> SavedThemes(string root)
    {
        var list = new List<(string, string)>();
        if (!Directory.Exists(root)) return list;
        foreach (var d in new DirectoryInfo(root).GetDirectories().OrderByDescending(SavedAt).Take(30))
            if (File.Exists(Path.Combine(d.FullName, "form.json")) || File.Exists(Path.Combine(d.FullName, "theme.json")))
                list.Add((d.FullName, TitleOf(d.FullName)));
        return list;
    }

    static DateTime SavedAt(DirectoryInfo d) =>
        new[] { "form.json", "theme.json" }.Select(n => File.GetLastWriteTimeUtc(Path.Combine(d.FullName, n))).Max();   // a missing file reads as 1601

    static string TitleOf(string dir)
    {
        try
        {
            var f = Path.Combine(dir, "form.json");
            if (File.Exists(f) && JsonNode.Parse(File.ReadAllText(f))?["title"] is JsonObject t)
                foreach (var lang in new[] { Loc.I.Lang, Loc.I.Lang == "ko" ? "en" : "ko" })
                    if (t[lang] is JsonValue v && v.TryGetValue<string>(out var s) && s.Trim().Length > 0) return s.Trim();
        }
        catch (Exception ex) when (ex is IOException or JsonException or UnauthorizedAccessException) { }
        return Path.GetFileName(dir);
    }

    static bool Same(string? a, string? b) =>
        !string.IsNullOrEmpty(a) && !string.IsNullOrEmpty(b) &&
        string.Equals(Path.GetFullPath(a).TrimEnd('\\', '/'), Path.GetFullPath(b).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase);

    void Menu_Click(object sender, RoutedEventArgs e)
    {
        var busy = Wiz.Building || Wiz.Worker == null;
        var has = Wiz.State != null;
        var m = new ContextMenu { PlacementTarget = MenuBtn, Placement = PlacementMode.Bottom };
        m.Items.Add(new MenuItem { Header = Loc.T("th_saved"), IsEnabled = false });
        var saved = SavedThemes(ThemesDir);
        foreach (var (dir, title) in saved)
        {
            var d = dir;
            var item = new MenuItem { Header = title, IsChecked = Same(d, Wiz.State?.Dir), IsEnabled = !busy };
            item.Click += async (_, _) => await Wiz.Open(d);
            m.Items.Add(item);
        }
        if (saved.Count == 0) m.Items.Add(new MenuItem { Header = Loc.T("th_none"), IsEnabled = false });
        m.Items.Add(new Separator());
        Add(m, "th_new", null, busy, async () => { if (await Wiz.New(ThemesDir, Loc.T("th_default"))) FocusName(); });
        Add(m, "th_open", null, busy, async () =>
        {
            var dlg = new OpenFolderDialog { InitialDirectory = ThemesDir };
            if (dlg.ShowDialog(this) == true) await Wiz.Open(dlg.FolderName);
        });
        m.Items.Add(new Separator());
        Add(m, "th_save", "Ctrl+S", busy || !has, DoSave);
        Add(m, "th_save_as", "Ctrl+Shift+S", busy || !has, () => { BeginSaveAs(); return Task.CompletedTask; });
        Add(m, "th_info", null, !has, () => { OpenInfo(); return Task.CompletedTask; });
        m.IsOpen = true;
    }

    static void Add(ContextMenu m, string key, string? gesture, bool disabled, Func<Task> act)
    {
        var item = new MenuItem { Header = Loc.T(key), InputGestureText = gesture ?? "", IsEnabled = !disabled };
        item.Click += async (_, _) => await act();
        m.Items.Add(item);
    }

    /// <summary>The name box takes the keyboard, after the menu that was closing has let go of it.</summary>
    void FocusName() => Dispatcher.BeginInvoke(new Action(() => { NameBox.Focus(); NameBox.SelectAll(); }), DispatcherPriority.Input);

    async void Save_Click(object sender, RoutedEventArgs e) => await DoSave();

    async Task DoSave()
    {
        if (Wiz.State == null || Wiz.Building) return;
        if (await Wiz.Save()) Wiz.Notice(Loc.T("nt_saved"), "Good");
    }

    async Task DoSaveAs(string title)
    {
        if (await Wiz.SaveAs(title)) Wiz.Notice(Loc.T("nt_saved"), "Good");
    }

    /// <summary>Save As asks the new title in the name box itself (it starts as the current one, selected); Enter saves, Esc or
    /// leaving the box gives up.</summary>
    void BeginSaveAs()
    {
        if (Wiz.State is not { } st || Wiz.Building) return;
        saveAs = true;
        settingName = true;
        NameBox.Text = st.Title(Loc.I.Lang);
        settingName = false;
        Hint();
        FocusName();
    }

    void EndSaveAs()
    {
        if (!saveAs) return;
        saveAs = false;
        SyncName();
    }

    /// <summary>Info: the two names, the version and its number, edited in a popover; each goes to the form as it is typed.</summary>
    void OpenInfo()
    {
        InfoBody.Children.Clear();
        InfoField("info_title_ko", "title.ko", false);
        InfoField("info_title_en", "title.en", false);
        InfoField("info_version", "version", false);
        InfoField("info_code", "version_code", true);
        InfoPop.IsOpen = true;
    }

    void InfoField(string label, string key, bool number)
    {
        InfoBody.Children.Add(new TextBlock { Text = Loc.T(label), Style = (Style)FindResource("Small"), Margin = new Thickness(0, 8, 0, 2) });
        var box = new TextBox { Text = Wiz.Current(key)?.ToString() ?? "" };
        box.TextChanged += (_, _) =>
        {
            if (!number) Wiz.SetLater(key, JsonValue.Create(box.Text));
            else if (int.TryParse(box.Text.Trim(), out var n) && n >= 1) Wiz.SetLater(key, JsonValue.Create(n));   // anything else waits until it is a number
        };
        InfoBody.Children.Add(box);
    }

    // ---- "save the changes?" ----

    Task<Wiz.Answer> AskAsync(string title)
    {
        asking?.TrySetResult(Wiz.Answer.Cancel);
        var tcs = asking = new TaskCompletionSource<Wiz.Answer>(TaskCreationOptions.RunContinuationsAsynchronously);
        askTitle = title;
        AskText.Text = string.Format(Loc.T("ask_unsaved"), title);
        AskBar.Visibility = Visibility.Visible;
        return tcs.Task;
    }

    void Answer(Wiz.Answer a)
    {
        var t = asking;
        asking = null;
        AskBar.Visibility = Visibility.Collapsed;
        t?.TrySetResult(a);
    }

    void Ask_Click(object sender, RoutedEventArgs e) =>
        Answer(sender == AskSave ? Wiz.Answer.Save : sender == AskDont ? Wiz.Answer.Dont : Wiz.Answer.Cancel);

    async void Window_Closing(object? sender, CancelEventArgs e)
    {
        if (closeOk) { Wiz.Shutdown(); return; }
        e.Cancel = true;
        if (asking != null) return;   // the question is already on screen
        if (!await Wiz.Settle()) return;
        closeOk = true;
        Close();
    }

    void Window_Key(object sender, KeyEventArgs e)
    {
        var mod = Keyboard.Modifiers;
        if (e.Key == Key.S && mod.HasFlag(ModifierKeys.Control) && !mod.HasFlag(ModifierKeys.Alt))
        {
            e.Handled = true;
            if (mod.HasFlag(ModifierKeys.Shift)) BeginSaveAs();
            else _ = DoSave();
        }
        else if (e.Key == Key.Escape && asking != null)
        {
            e.Handled = true;
            Answer(Wiz.Answer.Cancel);
        }
    }

    // ---- getting ready: the chip, the licence ----

    void Chip_Click(object sender, RoutedEventArgs e)
    {
        FillChip();
        ChipPop.IsOpen = !ChipPop.IsOpen;
    }

    void ChipRetry_Click(object sender, RoutedEventArgs e) => _ = Setup.EnsureAll();

    /// <summary>The three requirements with a mark each, what is being fetched now, why the last try failed, and the log.</summary>
    void FillChip()
    {
        ChipBody.Children.Clear();
        void Row(string key, bool ok) =>
            ChipBody.Children.Add(new TextBlock
            {
                Text = (ok ? "✓ " : "○ ") + Loc.T(key) + (ok ? " · " + Loc.T("rd_ok") : " · " + Loc.T(key + "_size")),
                Foreground = Ui.B(ok ? "Good" : "Ink"),
                Margin = new Thickness(0, 2, 0, 2),
            });
        Row("req_python", Setup.Python.Ok);
        Row("req_java", Setup.Java.Ok);
        Row("req_android", Setup.Android.Ok);
        if (Setup.Busy && Setup.Phase != "")
            ChipBody.Children.Add(new TextBlock { Text = Setup.Phase, Style = (Style)FindResource("Small"), Margin = new Thickness(0, 6, 0, 0) });
        if (Setup.Failure is { } f)
            ChipBody.Children.Add(new TextBlock { Text = f, Foreground = Ui.B("Bad"), TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 6, 0, 0) });
        if (Setup.Log != "")
        {
            var log = new TextBox { Text = Setup.Log, IsReadOnly = true, Height = 120, FontFamily = new FontFamily("Consolas"), FontSize = 11, Margin = new Thickness(0, 8, 0, 0),
                                    VerticalScrollBarVisibility = ScrollBarVisibility.Auto, HorizontalScrollBarVisibility = ScrollBarVisibility.Auto };
            log.ScrollToEnd();
            ChipBody.Children.Add(log);
        }
    }

    void Agree_Click(object sender, RoutedEventArgs e) => Setup.AcceptLicence();

    void Terms_Click(object sender, RoutedEventArgs e)
    {
        try { Process.Start(new ProcessStartInfo("https://developer.android.com/studio/terms") { UseShellExecute = true }); }
        catch (Exception ex) when (ex is System.ComponentModel.Win32Exception or InvalidOperationException) { }
    }

    // ---- Build and Phone ----

    static bool ToolsReady => Setup.AllOk;

    /// <summary>Both buttons follow Ship.Decide; a click made before the tools were ready (Queued) fires here, the moment they are.</summary>
    void Buttons()
    {
        FireQueued();
        var st = Wiz.State;
        var errors = st?.Errors.Count ?? 0;
        var since = DateTime.UtcNow - Ship.LastAt;
        var pct = (int)Setup.Percent;
        Look(BuildBtn, Job.Build, Loc.T("s9_title"));
        Look(PhoneBtn, Job.Phone, Loc.T("bt_phone"));

        void Look(ShipButton b, Job job, string name)
        {
            var mode = Ship.Decide(job, Ship.Running, Ship.Queued, errors, Ship.Last, Ship.LastJob, since);
            var on = st != null;
            switch (mode)
            {
                case BtnMode.Queued:
                    b.Apply(string.Format(Loc.T("bt_queued"), name, pct), Setup.Percent / 100, false, 0, "Accent", null, true);
                    break;
                case BtnMode.Errors:
                    b.Apply(name, null, false, errors, "Bad", st!.Errors.Count > 0 ? Wiz.Describe(st.Errors[0], true) : null, true);
                    break;
                case BtnMode.Running:
                    var steps = job == Job.Build || Ship.Fraction is > 0 and < 1 || Ship.Indeterminate;
                    if (steps) b.Apply(string.Format(Loc.T("bt_building"), (int)(Ship.Fraction * 100)), Ship.Fraction, Ship.Indeterminate, 0, "Accent", Loc.T("log_title"), true);
                    else b.Apply(Loc.T("bt_sending"), null, true, 0, "Accent", Loc.T("log_title"), true);
                    break;
                case BtnMode.Done:
                    b.Apply("✓ " + (job == Job.Build ? name : Loc.T("bt_installed")), null, false, 0, "Good", null, true);
                    break;
                case BtnMode.NoPhone:
                    b.Apply(Loc.T("bt_nophone"), null, false, 0, "Warn", Loc.T("nt_nophone_tip"), true);
                    break;
                case BtnMode.Unauthorized:
                    b.Apply(Loc.T("bt_allow"), null, false, 0, "Warn", Loc.T("nt_allow"), true);
                    break;
                case BtnMode.Failed:
                    b.Apply(Loc.T("bt_failed"), null, false, 0, "Bad", Loc.T("log_title"), true);
                    break;
                case BtnMode.Locked:
                    b.Apply(name, null, false, 0, null, null, false);
                    break;
                default:
                    b.Apply(name, null, false, 0, null, ToolsReady ? null : string.Format(Loc.T("rd_chip"), pct), on);
                    break;
            }
        }
    }

    void FireQueued()
    {
        if (Ship.Queued == Job.None || Ship.Running != Job.None || !ToolsReady || Wiz.State is not { } st || Wiz.Building) return;
        var job = Ship.Queued;
        if (st.Errors.Count > 0)
        {
            Ship.CancelQueue();
            Wiz.JumpToFirstError();
            return;
        }
        _ = Ship.Run(job);
    }

    void Build_Click(object sender, RoutedEventArgs e) => Press(Job.Build);

    void Phone_Click(object sender, RoutedEventArgs e) => Press(Job.Phone);

    void Press(Job job)
    {
        if (Wiz.State is not { } st) return;
        var mode = Ship.Decide(job, Ship.Running, Ship.Queued, st.Errors.Count, Ship.Last, Ship.LastJob, DateTime.UtcNow - Ship.LastAt);
        switch (mode)
        {
            case BtnMode.Errors: Wiz.JumpToFirstError(); break;
            case BtnMode.Running: ShowLog(job); break;
            case BtnMode.Locked: break;
            case BtnMode.Queued: Ship.Queue(job); break;   // a second click on a waiting job takes it back
            default:
                if (ToolsReady) _ = Ship.Run(job);
                else Ship.Queue(job);
                break;
        }
    }

    void ShowLog(Job job)
    {
        LogPop.PlacementTarget = job == Job.Phone ? PhoneBtn : BuildBtn;
        LogBox.Text = Ship.Log;
        LogBox.ScrollToEnd();
        LogPop.IsOpen = true;
    }

    void NoticeLink_Click(object sender, RoutedEventArgs e) => Wiz.NoticeLink?.act();

    // ---- a theme folder dropped anywhere on the window (the phone takes pictures itself) ----

    static string? ThemeOf(DragEventArgs e)
    {
        if (!e.Data.GetDataPresent(DataFormats.FileDrop) || e.Data.GetData(DataFormats.FileDrop) is not string[] { Length: > 0 } f) return null;
        if (Directory.Exists(f[0])) return f[0];
        return Path.GetFileName(f[0]).ToLowerInvariant() is "form.json" or "theme.json" ? Path.GetDirectoryName(f[0]) : null;
    }

    void Window_DragOver(object sender, DragEventArgs e)
    {
        e.Effects = ThemeOf(e) != null && !Wiz.Building && Wiz.Worker != null ? DragDropEffects.Copy : DragDropEffects.None;
        e.Handled = true;
    }

    async void Window_Drop(object sender, DragEventArgs e)
    {
        if (ThemeOf(e) is { } dir && !Wiz.Building && Wiz.Worker != null) await Wiz.Open(dir);
        e.Handled = true;
    }
}
