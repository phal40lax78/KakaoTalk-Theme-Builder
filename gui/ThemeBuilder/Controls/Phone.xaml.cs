using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using System.Windows.Threading;

namespace KakaoTheme.Gui;

/// <summary>The phone: the frame the worker drew, with the editing laid over it. Pointing at an element outlines it
/// (and every element that shows the same picture), dropping a picture on it sets that picture, a click opens what edits
/// it (ZonePop: a colour, Replace and Remove, a bubble), a drag on a wide ground picture pans it, and the lock-screen key
/// switches the view. The colour in focus (Wiz.SelectedRole) outlines every element that shows it.
/// All positions inside the Screen grid are the frame's own render px, so a zone's rect needs no conversion.</summary>
public partial class Phone : UserControl
{
    /// <summary>A picture the user just dropped, shown above the frame until a frame that has it arrives, so the drop is
    /// answered at once and not after the render.</summary>
    sealed class Layer
    {
        public Canvas Host = null!;
        public Image Img = null!;
        public Zone Zone = null!;
        public double IW, IH;
        public int Rev = int.MaxValue;   // the worker revision that has it; unknown until the put replied
        public bool EditBound;           // a pan: its edit travels as a `set`, so a frame must also be past the pending edits
        public DateTime Born = DateTime.UtcNow;

        /// <summary>Cover-fit in the zone, the crop at `anchor` (0 left edge .. 1 right), as ground.py crops it.</summary>
        public void Place(double anchor)
        {
            var r = Zone.Rect;
            var s = Math.Max(r.Width / IW, r.Height / IH);
            Img.Width = IW * s;
            Img.Height = IH * s;
            Canvas.SetLeft(Img, r.X - (IW * s - r.Width) * anchor);
            Canvas.SetTop(Img, r.Y - (IH * s - r.Height) / 2);
        }
    }

    const double ClickPx = 6;
    const int FlashMs = 600;
    static readonly TimeSpan LayerLimit = TimeSpan.FromSeconds(20), BarAfter = TimeSpan.FromMilliseconds(150), VeilAfter = TimeSpan.FromMilliseconds(300);

    readonly List<Layer> layers = [];
    readonly DispatcherTimer tick = new() { Interval = TimeSpan.FromMilliseconds(100) };
    Frame? frame;
    Zone? hover, dropZone;
    bool dragging, dragBad, veiled;
    List<Zone> flash = [];   // the zones of a picture that was refused, outlined red for FlashMs
    Point down;
    Zone? downZone;
    bool moved;
    double a0;
    Layer? panLayer;
    List<Zone> pulse = [];   // zones a jump points at, outlined for a moment beside the colour in focus
    string? jumpId;          // the zone a jump wants, until the view that has it is on screen

    public Phone()
    {
        InitializeComponent();
        tick.Tick += (_, _) => Tick();
        Pop.ReplaceRequested += OnReplace;
        Pop.Closed += () => Wiz.SelectRole(null);
        Loaded += (_, _) =>
        {
            Unhook();
            Wiz.FrameShown += OnFrame; Wiz.FramesChanged += OnLive; Wiz.Changed += OnLive; Wiz.StatusChanged += Tick;
            Wiz.BuildingChanged += OnBuilding; Wiz.ScreenChanged += OnScreen; Loc.Changed += OnLive;
            Wiz.SelectedRoleChanged += OnRole; Wiz.JumpRequested += OnJump;
            tick.Start();
            if (Wiz.Shown is { } f) OnFrame(f);
            Tick();
        };
        Unloaded += (_, _) => { Unhook(); tick.Stop(); };
    }

    void Unhook()
    {
        Wiz.FrameShown -= OnFrame; Wiz.FramesChanged -= OnLive; Wiz.Changed -= OnLive; Wiz.StatusChanged -= Tick;
        Wiz.BuildingChanged -= OnBuilding; Wiz.ScreenChanged -= OnScreen; Loc.Changed -= OnLive;
        Wiz.SelectedRoleChanged -= OnRole; Wiz.JumpRequested -= OnJump;
    }

    /// <summary>Screen px per render px (the Viewbox's scale).</summary>
    double Scale => Box.ActualWidth > 0 ? Box.ActualWidth / Screen.Width : 1;

    /// <summary>The zones of the view on screen (a frame of another view, still shown while the right one is drawn, is not pointable).</summary>
    IReadOnlyList<Zone> Live => frame != null && frame.View == Wiz.Screen && !Wiz.Building ? frame.Zones : [];

    // ---- what the worker gave ----

    void OnFrame(Frame f)
    {
        frame = f;
        FrameImg.Source = f.Image;
        Outline.Visibility = f.Image == null ? Visibility.Visible : Visibility.Collapsed;
        // A frame at or above a layer's revision has the picture in it; a pan's layer also waits for its edit to be sent.
        var edits = Wiz.Worker?.EditsPending == true;
        foreach (var l in layers.Where(l => l.Rev <= f.Rev && !(l.EditBound && edits)).ToList()) Discard(l);
        hover = null;
        Redraw();
        TryJump();
    }

    void OnLive() => Redraw();

    /// <summary>The colour in focus changed: its elements are outlined and pulse once.</summary>
    void OnRole()
    {
        RedrawSelect();
        if (Wiz.SelectedRole != null) Pulse();
    }

    void Pulse() => Select.BeginAnimation(OpacityProperty,
        new DoubleAnimation(0.15, 1, TimeSpan.FromMilliseconds(260)) { AutoReverse = true, RepeatBehavior = new RepeatBehavior(2), FillBehavior = FillBehavior.Stop });

    void OnJump(string id)
    {
        jumpId = id;
        TryJump();
    }

    /// <summary>A jump (Build with errors) points at a zone: once the view that has it is on screen, the zone pulses and opens what a
    /// click on it would.</summary>
    async void TryJump()
    {
        if (jumpId == null || frame == null || frame.View != Wiz.Screen || Wiz.Building) return;
        var id = jumpId;
        jumpId = null;
        if (frame.Zones.FirstOrDefault(z => z.Id == id) is not { } z) return;
        var mine = pulse = [z];
        RedrawSelect();
        Pulse();
        Activate(z, new Point((z.Rect.X + z.Rect.Width / 2) * Scale, (z.Rect.Y + z.Rect.Height / 2) * Scale));
        await Task.Delay(1500);
        if (pulse != mine) return;   // a newer jump owns the outline now
        pulse = [];
        RedrawSelect();
    }

    void OnBuilding()
    {
        UpdateCursor();
        Redraw();
    }

    void OnScreen()
    {
        foreach (var l in layers.ToList()) Discard(l);
        hover = null;
        Pop.Close();
        Redraw();
        Tick();
    }

    void Discard(Layer l)
    {
        Pictures.Children.Remove(l.Host);
        layers.Remove(l);
    }

    // ---- waiting ----

    /// <summary>The loud wait (spec 3.4): the bar after 150 ms, then the frame dimmed, the pill and the AppStarting cursor
    /// after 300 ms, with the seconds from 1 s on; and the pill alone while the worker is starting or has failed.
    /// The dropped-picture layers sit above FrameImg, so the veil does not dim them.</summary>
    void Tick()
    {
        var w = Wiz.Worker;
        var elapsed = w?.WaitSince is { } t ? DateTime.UtcNow - t : TimeSpan.Zero;   // WaitSince is UTC
        Bar.Visibility = w?.WaitSince != null && elapsed > BarAfter ? Visibility.Visible : Visibility.Collapsed;
        // An error leaves the frame undimmed, and a worker that is not ready has its own pill.
        var wasVeiled = veiled;
        veiled = w is { Phase: WorkerPhase.Ready, Error: null, WaitSince: not null } && elapsed > VeilAfter;
        FrameImg.Opacity = veiled ? 0.6 : 1;
        if (veiled != wasVeiled) UpdateCursor();
        foreach (var l in layers.Where(l => DateTime.UtcNow - l.Born > LayerLimit).ToList()) Discard(l);

        string? text = null;
        var red = false;
        if (w == null || w.Phase == WorkerPhase.Off)
            text = Setup.Python.Ok ? Loc.T("wait_warm") : string.Format(Loc.T("wait_prepare"), (int)Setup.Percent);   // editing opens when Python is there
        else if (w.Phase == WorkerPhase.Starting) text = Loc.T("wait_warm");
        else if (w.Phase == WorkerPhase.Failed || w.Error != null) { text = w.Error ?? Loc.T("err_worker_lost"); red = true; }
        else if (frame == null || frame.View != Wiz.Screen || veiled)
            text = Loc.T("wait_drawing") + (elapsed >= TimeSpan.FromSeconds(1) ? " " + (int)elapsed.TotalSeconds + " s" : "");

        Pill.Visibility = text == null ? Visibility.Collapsed : Visibility.Visible;
        if (text == null) return;
        PillText.Text = text;
        Pill.BorderBrush = Ui.B(red ? "Bad" : "LineStrong");
        PillText.Foreground = Ui.B(red ? "Bad" : "Ink");
        Spinner.Visibility = red ? Visibility.Collapsed : Visibility.Visible;
        RetryBtn.Visibility = DetailsBtn.Visibility = red ? Visibility.Visible : Visibility.Collapsed;
        Spin.Angle = (Spin.Angle + 30) % 360;
        // The phone's outline pulses while it is all there is.
        Outline.Opacity = frame == null ? 0.6 + 0.4 * Math.Abs(Math.Sin(Environment.TickCount64 / 500.0)) : 1;
    }

    void Retry_Click(object sender, RoutedEventArgs e) => Wiz.Worker?.Retry();

    void Details_Click(object sender, RoutedEventArgs e)
    {
        LogText.Text = Wiz.Worker?.StderrTail ?? "";
        LogText.ScrollToEnd();
        LogPop.IsOpen = true;
    }

    // ---- marks ----

    Shape Outlined(Zone z, Brush stroke, Brush? fill, double px, bool dashed = false)
    {
        var s = new System.Windows.Shapes.Path
        {
            Data = z.Geometry(), Stroke = stroke, Fill = fill, StrokeThickness = px / Math.Max(0.2, Scale),
            StrokeLineJoin = PenLineJoin.Round,
        };
        if (dashed) s.StrokeDashArray = [4, 3];
        return s;
    }

    static Brush Tint(string resource, double opacity)
    {
        var b = ((SolidColorBrush)Ui.B(resource)).Clone();
        b.Opacity = opacity;
        b.Freeze();
        return b;
    }

    void Redraw()
    {
        RedrawSelect();
        Marks.Children.Clear();
        if (frame == null || frame.View != Wiz.Screen) return;
        var accent = Ui.B("Accent");

        // A picture slot the form needs but does not have (or whose file is gone): dashed red.
        foreach (var z in Live.Where(z => z.State == "missing")) Marks.Children.Add(Outlined(z, Ui.B("Bad"), null, 2, true));

        // Issues: an outline on the element, and a dot on its corner (a nav zone that leads to the view with the issue gets the dot only).
        var seen = new HashSet<Zone>();
        foreach (var (z, _, error) in Wiz.IssueZones(frame))
        {
            if (!seen.Add(z)) continue;
            var brush = Ui.B(error ? "Bad" : "Warn");
            if (z.Kind != "nav") Marks.Children.Add(Outlined(z, brush, null, 3));
            var d = 18 / Math.Max(0.2, Scale);
            var dot = new Ellipse { Width = d, Height = d, Fill = brush, Stroke = Brushes.White, StrokeThickness = d / 8 };
            Canvas.SetLeft(dot, z.Rect.Right - d * 0.8);
            Canvas.SetTop(dot, z.Rect.Top - d * 0.2);
            Marks.Children.Add(dot);
        }

        foreach (var z in flash) Marks.Children.Add(Outlined(z, Ui.B("Bad"), Tint("Bad", 0.25), 3));

        if (dragging && dragBad)
        {
            if (dropZone != null)
                foreach (var z in Zones.GroupOf(frame.Zones, dropZone)) Marks.Children.Add(Outlined(z, Ui.B("Bad"), Tint("Bad", 0.25), 3));
        }
        else if (dragging)
        {
            // While a file is dragged over the phone every zone that takes a picture glows, the one under the cursor more.
            var under = dropZone == null ? [] : Zones.GroupOf(frame.Zones, dropZone).ToList();
            foreach (var z in Live.Where(z => z.Key != null))
                if (!under.Contains(z)) Marks.Children.Add(Outlined(z, Brushes.Transparent, Tint("Accent", 0.15), 0));
            foreach (var z in under) Marks.Children.Add(Outlined(z, accent, Tint("Accent", 0.35), 3));
        }
        else if (hover != null)
        {
            foreach (var z in Zones.GroupOf(frame.Zones, hover)) Marks.Children.Add(Outlined(z, accent, Tint("Accent", 0.10), 3));
            if (hover.State == "empty" && hover.Key != null)
            {
                var g = new TextBlock { Text = "+", FontSize = Math.Min(60, Math.Min(hover.Rect.Width, hover.Rect.Height) * 0.6), Foreground = accent, FontWeight = FontWeights.Bold };
                g.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
                Canvas.SetLeft(g, hover.Rect.X + (hover.Rect.Width - g.DesiredSize.Width) / 2);
                Canvas.SetTop(g, hover.Rect.Y + (hover.Rect.Height - g.DesiredSize.Height) / 2);
                Marks.Children.Add(g);
            }
        }
    }

    // ---- pointing ----

    Zone? At(MouseEventArgs e, bool dropOnly = false) => Zones.Hit(Live, e.GetPosition(Input).X, e.GetPosition(Input).Y, Scale, dropOnly);

    /// <summary>What the pointer is over, in words (the tooltip).</summary>
    string? Tip(Zone? z)
    {
        if (z == null) return null;
        string? name = z.Key != null ? Wiz.KeyName(z.Key) : z.Role != null ? Wiz.KeyName(Wiz.ColorKey(Wiz.Sel(z.Role))) : null;
        if (z.Kind == "nav") name = Loc.T(z.To == "lock" ? "zone_lock" : "zone_home");
        // The best size before the file dialog: a click on an empty picture goes straight to it, with no popover to say so.
        if (name != null && Zones.SizeHint(z.Key) is > 0 and var size) name += "\n" + string.Format(Loc.T("hint_size"), size);
        // The dot on an element with an issue says what the issue is (the same words as the chip's tooltip).
        var issue = frame == null ? "" : Wiz.IssueText(frame, z);
        return issue == "" ? name : name == null ? issue : name + "\n" + issue;
    }

    void Input_MouseMove(object sender, MouseEventArgs e)
    {
        if (Wiz.Building) return;
        if (downZone?.Pan != null && e.LeftButton == MouseButtonState.Pressed)
        {
            var p = e.GetPosition(Input);
            if (!moved && Math.Abs(p.X - down.X) * Scale < ClickPx) return;
            Pan(p.X - down.X);
            return;
        }
        var z = At(e);
        if (z == hover) return;
        hover = z;
        Input.ToolTip = Tip(z);
        UpdateCursor();
        Redraw();
    }

    /// <summary>One place decides the cursor: refused while building, AppStarting while the veil is up, else what the pointer is over.</summary>
    void UpdateCursor()
    {
        var z = hover;
        Input.Cursor = Wiz.Building ? Cursors.No
            : veiled ? Cursors.AppStarting
            : z == null ? null : z.Pan != null ? Cursors.SizeWE : z.Kind == "nav" || z.Key != null || z.Role != null ? Cursors.Hand : null;
    }

    void Input_MouseLeave(object sender, MouseEventArgs e)
    {
        if (hover == null) return;
        hover = null;
        Redraw();
    }

    // ---- clicking and panning ----

    void Input_Down(object sender, MouseButtonEventArgs e)
    {
        if (Wiz.Building) return;
        down = e.GetPosition(Input);
        downZone = At(e);
        moved = false;
        panLayer = null;
        a0 = downZone?.Pan?.Anchor ?? 0;
        Input.CaptureMouse();
    }

    /// <summary>A drag on a ground picture wider than the screen: the picture follows the pointer. The overflow is what
    /// the anchor spans, so dragging by the whole overflow moves it from one end to the other.</summary>
    void Pan(double dx)
    {
        var z = downZone!;
        var over = z.Pan!.W * z.Rect.Height / z.Pan.H - z.Rect.Width;
        if (over <= 0) return;
        if (!moved)
        {
            moved = true;
            var path = Wiz.State?.File(z.Key ?? "").Path;
            if (Ui.Load(path) is { } bmp) panLayer = AddLayer(z, bmp);
        }
        var anchor = Math.Round(Math.Clamp(a0 - dx / over, 0, 1), 3);
        panLayer?.Place(anchor);
        Wiz.SetLater("anchor", anchor);
    }

    void Input_Up(object sender, MouseButtonEventArgs e)
    {
        var z = downZone;
        downZone = null;
        Input.ReleaseMouseCapture();
        if (Wiz.Building) return;
        if (moved)
        {
            // The pan's sets go out while it moves, so the last one may already be in: then the current revision has the
            // final anchor and no later one need come (Rev + 1 would hold the layer for LayerLimit).
            if (panLayer != null)
            {
                var w = Wiz.Worker;
                if (w is { EditsPending: false } && frame != null && frame.View == Wiz.Screen && frame.Rev >= w.Rev) Discard(panLayer);
                else { panLayer.Rev = w?.Rev ?? 0; panLayer.EditBound = true; }
            }
            panLayer = null;
            return;
        }
        // A click is press and release within ClickPx of each other: pressing on one zone and releasing far away is not one.
        if (z == null || (e.GetPosition(Input) - down).Length * Scale >= ClickPx) return;
        Activate(z, null);
    }

    /// <summary>What a click on a zone does: a nav zone switches the view; anything else opens the popover that edits it and
    /// puts its colour in focus. `at` is where the popover opens (null: at the pointer).</summary>
    void Activate(Zone z, Point? at)
    {
        if (z.Kind == "nav") { if (z.To != null) Wiz.Show(z.To); return; }
        if (z.Kind == "bubble" && z.Side != null)
        {
            Wiz.SelectRole("bubble." + z.Side + "_fill");
            Pop.OpenBubble(Input, z.Side, at);
        }
        else if (z.Kind == "ground" && z.Role != null && z.Key != null)
        {
            var sel = Wiz.Sel(z.Role);
            Wiz.SelectRole(sel);
            Pop.OpenGround(Input, sel, z.Key, at);
        }
        else if (z.Key != null)
        {
            if (z.State == "filled" || z.State == "missing") Pop.OpenPicture(Input, z.Key, at); else OpenPicker(z);
        }
        else if (z.Role != null)
        {
            var sel = Wiz.Sel(z.Role);
            Wiz.SelectRole(sel);
            Pop.OpenColor(Input, sel, at);
        }
    }

    // ---- change a picture ----

    /// <summary>Replace in a popover: the zone that has the key, if the view shows one, else the form's own pick.</summary>
    void OnReplace(string key)
    {
        if (Live.FirstOrDefault(z => z.Key == key) is { } z) OpenPicker(z); else _ = Wiz.PutPicked(key);
    }

    void OpenPicker(Zone z)
    {
        if (Ui.PickPicture() is { } file) _ = PutFile(z, file);
    }

    // ---- the colour in focus ----

    void RedrawSelect()
    {
        Select.Children.Clear();
        if (frame == null || frame.View != Wiz.Screen) return;
        var accent = Ui.B("Accent");
        var zs = Wiz.SelectedRole is { } sel ? Zones.OfRole(Live, sel) : [];
        foreach (var z in zs.Concat(pulse).Distinct()) Select.Children.Add(Outlined(z, accent, Tint("Accent", 0.12), 3));
    }

    /// <summary>Puts a picture on the zone (and every zone that shows the same one). It appears at once as a layer, and the
    /// layer goes when the worker's frame has it, or at once when the file was refused.</summary>
    public async Task PutFile(Zone z, string file)
    {
        if (z.Key == null || Wiz.Building) return;
        var mine = new List<Layer>();
        var group = Zones.GroupOf(Live, z).ToList();   // taken now: the view may change while the put is out
        if (z.Kind != "bubble" && Ui.Load(file) is { } bmp)
        {
            var anchor = z.Kind == "ground" ? Wiz.State?.GetNum("anchor", 0.5) ?? 0.5 : 0.5;
            foreach (var m in Zones.GroupOf(Live, z).Where(m => m.Key == z.Key))
            {
                var l = AddLayer(m, bmp);
                l.Place(anchor);
                mine.Add(l);
            }
        }
        var (ok, rev) = await Wiz.Put(z.Key, file);
        foreach (var l in mine)
        {
            if (!ok || (frame != null && frame.Rev >= rev)) Discard(l); else l.Rev = rev;
        }
        if (!ok) _ = Flash(group);   // the notice line says why (Wiz.Put)
    }

    /// <summary>Outlines zones red for FlashMs.</summary>
    async Task Flash(List<Zone> zs)
    {
        flash = zs;
        Redraw();
        await Task.Delay(FlashMs);
        if (flash != zs) return;   // a newer flash owns the marks now
        flash = [];
        Redraw();
    }

    Layer AddLayer(Zone z, BitmapSource bmp)
    {
        // Clip is in the element's own coordinates, so the clip lives on a host that covers the whole screen.
        var img = new Image { Source = bmp, Stretch = Stretch.Fill };
        var host = new Canvas { Width = Screen.Width, Height = Screen.Height, Clip = z.Geometry() };
        host.Children.Add(img);
        Pictures.Children.Add(host);
        var l = new Layer { Host = host, Img = img, Zone = z, IW = bmp.PixelWidth, IH = bmp.PixelHeight };
        l.Place(z.Pan?.Anchor ?? 0.5);
        layers.Add(l);
        return l;
    }

    // ---- files dragged onto the phone ----

    /// <summary>A theme folder or its form.json/theme.json: opens that theme. Anything else must be a picture the worker takes.</summary>
    static string? ThemeOf(string path)
    {
        if (Directory.Exists(path)) return path;
        var n = System.IO.Path.GetFileName(path).ToLowerInvariant();
        return n is "form.json" or "theme.json" ? System.IO.Path.GetDirectoryName(path) : null;
    }

    bool Takes(string file) => (Wiz.Worker?.Exts ?? [".png", ".jpg", ".jpeg", ".webp", ".bmp"]).Contains(System.IO.Path.GetExtension(file).ToLowerInvariant());

    static string? FirstFile(DragEventArgs e) =>
        e.Data.GetDataPresent(DataFormats.FileDrop) && e.Data.GetData(DataFormats.FileDrop) is string[] { Length: > 0 } f ? f[0] : null;

    void Input_DragOver(object sender, DragEventArgs e)
    {
        e.Handled = true;
        var f = FirstFile(e);
        if (f == null || Wiz.Building) { e.Effects = DragDropEffects.None; return; }
        if (ThemeOf(f) != null) { e.Effects = DragDropEffects.Copy; return; }
        var p = e.GetPosition(Input);
        // A file the worker does not take is refused (Effects None) and the zone under it is outlined red.
        var bad = !Takes(f);
        var z = Zones.Hit(Live, p.X, p.Y, Scale, dropOnly: true);
        e.Effects = z != null && !bad ? DragDropEffects.Copy : DragDropEffects.None;
        if (!dragging || z != dropZone || bad != dragBad)
        {
            dragging = true;
            dropZone = z;
            dragBad = bad;
            Redraw();
        }
    }

    void Input_DragLeave(object sender, DragEventArgs e)
    {
        // A refused file gets no Drop, only this: still over the phone means it was let go here, so say why it was refused.
        var p = e.GetPosition(Input);
        if (dragging && dragBad && p.X >= 0 && p.Y >= 0 && p.X < Input.ActualWidth && p.Y < Input.ActualHeight)
            Wiz.Notice(Loc.T("err_bad_image"));
        EndDrag();
    }

    void EndDrag()
    {
        if (!dragging) return;
        dragging = false;
        dragBad = false;
        dropZone = null;
        Redraw();
    }

    async void Input_Drop(object sender, DragEventArgs e)
    {
        e.Handled = true;
        var f = FirstFile(e);
        var p = e.GetPosition(Input);
        EndDrag();
        if (f == null || Wiz.Building) return;
        if (ThemeOf(f) is { } dir) { await Wiz.Open(dir); return; }
        // WPF raises no Drop for a drag that answered Effects None, so a refused file is stopped in Input_DragOver (red outline) and told in Input_DragLeave.
        if (!Takes(f)) return;
        if (Zones.Hit(Live, p.X, p.Y, Scale, dropOnly: true) is { } z) await PutFile(z, f);
    }
}
