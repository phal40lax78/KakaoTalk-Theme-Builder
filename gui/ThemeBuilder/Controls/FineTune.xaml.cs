using System.IO;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shapes;

namespace KakaoTheme.Gui;

/// <summary>The bubble picture, trimmed to its pixels and fitted in a frame, with the guides of its form values to drag: two
/// vertical lines and two horizontal ones for the band that stretches (`bubble.x`, `bubble.y`), and the four edges of the
/// text box (`bubble.pad`, a handle at the middle of each). Every move is one edit through Wiz (the worker merges the ones
/// made while it draws, so the chat on the phone and the bubbles sheet below follow the pointer). The limits are Guides'.</summary>
public partial class FineTune : UserControl
{
    const double W = 330, H = 240, Inset = 14, Edge = 6, HandleLong = 18, HandleShort = 6;

    readonly Image pic = new() { Stretch = Stretch.Fill, IsHitTestVisible = false };
    readonly Line[] band = new Line[4];            // X0 X1 Y0 Y1
    readonly Rectangle box = new() { IsHitTestVisible = false };
    readonly Rectangle[] handle = new Rectangle[4];   // PadL PadT PadR PadB
    GuideSet g = GuideSet.From([], [], []);
    Guide active;
    string? loaded;                                // the picture on show: its path and write time
    double ox, oy, pw, ph;                         // the picture's place in Pad

    public FineTune()
    {
        InitializeComponent();
        RenderOptions.SetBitmapScalingMode(pic, BitmapScalingMode.HighQuality);
        Pad.Children.Add(pic);
        var accent = Ui.B("Accent");
        for (var i = 0; i < band.Length; i++)
        {
            band[i] = new Line { Stroke = accent, StrokeThickness = 1.5, IsHitTestVisible = false };
            Pad.Children.Add(band[i]);
        }
        box.Stroke = Ui.B("Ink");
        box.StrokeThickness = 1.5;
        box.StrokeDashArray = [4, 3];
        Pad.Children.Add(box);
        for (var i = 0; i < handle.Length; i++)
        {
            handle[i] = new Rectangle { Fill = Brushes.White, Stroke = Ui.B("Ink"), StrokeThickness = 1.5, RadiusX = 3, RadiusY = 3, IsHitTestVisible = false };
            Pad.Children.Add(handle[i]);
        }
        Loaded += (_, _) =>
        {
            Unhook();
            Wiz.Changed += Refresh; Wiz.Edited += Refresh; Wiz.FramesChanged += Refresh; Wiz.FineTuneChanged += Refresh;
            Refresh();
        };
        Unloaded += (_, _) => Unhook();
        IsVisibleChanged += (_, _) => Refresh();
    }

    void Unhook()
    {
        Wiz.Changed -= Refresh; Wiz.Edited -= Refresh; Wiz.FramesChanged -= Refresh; Wiz.FineTuneChanged -= Refresh;
    }

    void Close_Click(object sender, RoutedEventArgs e) => Wiz.SetFineTune(false);

    static double[] Nums(JsonNode? n) =>
        n is JsonArray a ? a.Select(v => v is JsonValue jv && jv.TryGetValue<double>(out var d) ? d : v is JsonValue ji && ji.TryGetValue<int>(out var i) ? i : double.NaN)
                            .Where(d => !double.IsNaN(d)).ToArray() : [];

    void Refresh()
    {
        if (!Wiz.FineTuneOn || !IsVisible) return;
        var st = Wiz.State;
        if (st == null) return;
        // The picture went (Remove in the bubble popover): nothing to tune.
        if (!st.HasImage("bubble.file")) { Wiz.SetFineTune(false); return; }

        var path = st.File("bubble.file").Path!;
        var stamp = path + "|" + (File.Exists(path) ? File.GetLastWriteTimeUtc(path).Ticks : 0);
        if (stamp != loaded)
        {
            loaded = stamp;
            pic.Source = Ui.LoadTrimmed(path);
            Fit();
        }
        // While a guide is held the drag owns the values.
        if (active == Guide.None)
        {
            g = GuideSet.From(Nums(Wiz.Current("bubble.x")), Nums(Wiz.Current("bubble.y")), Nums(Wiz.Current("bubble.pad")));
            Place();
        }
        Sheet.Source = Wiz.Worker?.FrameOf("bubbles")?.Image;
    }

    /// <summary>The picture as large as the frame holds it, centred.</summary>
    void Fit()
    {
        if (pic.Source is not { } s || s.Width <= 0 || s.Height <= 0) { pw = ph = 0; return; }
        var k = Math.Min((W - 2 * Inset) / s.Width, (H - 2 * Inset) / s.Height);
        pw = s.Width * k;
        ph = s.Height * k;
        ox = (W - pw) / 2;
        oy = (H - ph) / 2;
        Canvas.SetLeft(pic, ox);
        Canvas.SetTop(pic, oy);
        pic.Width = pw;
        pic.Height = ph;
    }

    void Place()
    {
        var show = pw > 0 ? Visibility.Visible : Visibility.Collapsed;
        foreach (var b in band) b.Visibility = show;
        foreach (var h in handle) h.Visibility = show;
        box.Visibility = show;
        if (pw <= 0) return;

        void V(Line l, double f) { l.X1 = l.X2 = ox + f * pw; l.Y1 = oy - Edge; l.Y2 = oy + ph + Edge; }
        void Hz(Line l, double f) { l.Y1 = l.Y2 = oy + f * ph; l.X1 = ox - Edge; l.X2 = ox + pw + Edge; }
        V(band[0], g.X0); V(band[1], g.X1);
        Hz(band[2], g.Y0); Hz(band[3], g.Y1);

        double left = ox + g.PadL * pw, top = oy + g.PadT * ph, right = ox + (1 - g.PadR) * pw, bottom = oy + (1 - g.PadB) * ph;
        Canvas.SetLeft(box, left);
        Canvas.SetTop(box, top);
        box.Width = Math.Max(0, right - left);
        box.Height = Math.Max(0, bottom - top);

        void Put(Rectangle r, double cx, double cy, bool vertical)
        {
            r.Width = vertical ? HandleShort : HandleLong;
            r.Height = vertical ? HandleLong : HandleShort;
            Canvas.SetLeft(r, cx - r.Width / 2);
            Canvas.SetTop(r, cy - r.Height / 2);
        }
        Put(handle[0], left, (top + bottom) / 2, true);
        Put(handle[1], (left + right) / 2, top, false);
        Put(handle[2], right, (top + bottom) / 2, true);
        Put(handle[3], (left + right) / 2, bottom, false);
    }

    // ---- dragging ----

    static Cursor? CursorOf(Guide which) => which == Guide.None ? null : Guides.IsVertical(which) ? Cursors.SizeWE : Cursors.SizeNS;

    void Pad_Down(object sender, MouseButtonEventArgs e)
    {
        if (pw <= 0 || Wiz.Building) return;
        var p = e.GetPosition(Pad);
        active = Guides.Hit(g, p.X - ox, p.Y - oy, pw, ph);
        if (active == Guide.None) return;
        Pad.CaptureMouse();
        Drag(p);
    }

    void Pad_Move(object sender, MouseEventArgs e)
    {
        var p = e.GetPosition(Pad);
        if (active != Guide.None && e.LeftButton == MouseButtonState.Pressed) { Drag(p); return; }
        Pad.Cursor = pw > 0 ? CursorOf(Guides.Hit(g, p.X - ox, p.Y - oy, pw, ph)) : null;
    }

    void Pad_Up(object sender, MouseButtonEventArgs e)
    {
        if (active == Guide.None) return;
        // Clear first: ReleaseMouseCapture raises Pad_LostCapture, which must see a normal end.
        active = Guide.None;
        Pad.ReleaseMouseCapture();
    }

    // Capture can be taken mid-drag (alt-tab, a popup, a system dialog) and then
    // no mouse-up arrives; without this `active` stays set and Refresh stops
    // re-reading the guides from Wiz.
    void Pad_LostCapture(object sender, MouseEventArgs e)
    {
        if (active == Guide.None) return;
        active = Guide.None;
        Refresh();
    }

    void Pad_Leave(object sender, MouseEventArgs e)
    {
        if (active == Guide.None) Pad.Cursor = null;
    }

    void Drag(Point p)
    {
        g = Guides.Apply(g, active, (p.X - ox) / pw, (p.Y - oy) / ph);
        Place();
        Pad.Cursor = CursorOf(active);
        Wiz.SetLater(active is Guide.X0 or Guide.X1 ? "bubble.x" : active is Guide.Y0 or Guide.Y1 ? "bubble.y" : "bubble.pad",
                     new JsonArray((active is Guide.X0 or Guide.X1 ? g.X : active is Guide.Y0 or Guide.Y1 ? g.Y : g.Pad).Select(d => (JsonNode?)JsonValue.Create(d)).ToArray()));
    }
}
