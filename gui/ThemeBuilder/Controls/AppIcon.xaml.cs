using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace KakaoTheme.Gui;

/// <summary>The app icon, at the left of the theme name: a drop zone for the "launcher" picture (drop, click to pick when empty,
/// a popover with Replace and Remove when it has one, right-click removes). It shows the icon the worker cut, which every frame
/// names (Frame.Launcher); a picture just dropped shows at once, until a frame that has it arrives.</summary>
public partial class AppIcon : UserControl
{
    const string Key = "launcher";
    static readonly TimeSpan Limit = TimeSpan.FromSeconds(20);

    string? loadedPath;
    int loadedRev = -1;
    BitmapSource? cut;
    BitmapSource? dropped;
    int droppedRev = int.MaxValue;   // the worker revision that has the dropped picture; unknown until the put replied
    DateTime droppedAt;

    public AppIcon()
    {
        InitializeComponent();
        Pop.ReplaceRequested += _ => Pick();
        Loaded += (_, _) =>
        {
            Wiz.FramesChanged -= Refresh; Wiz.Changed -= Refresh; Wiz.BuildingChanged -= Refresh; Loc.Changed -= Refresh;
            Wiz.FramesChanged += Refresh; Wiz.Changed += Refresh; Wiz.BuildingChanged += Refresh; Loc.Changed += Refresh;
            Refresh();
        };
        Unloaded += (_, _) => { Wiz.FramesChanged -= Refresh; Wiz.Changed -= Refresh; Wiz.BuildingChanged -= Refresh; Loc.Changed -= Refresh; };
    }

    /// <summary>The newest frame of any view: they all name the same cut icon, so the newest says which one is current.</summary>
    static Frame? Newest() =>
        new[] { "home", "chat", "lock", "apps" }.Select(v => Wiz.Worker?.FrameOf(v)).Where(f => f?.Launcher != null).OfType<Frame>().OrderByDescending(f => f.Rev).FirstOrDefault();

    void Refresh()
    {
        if (Newest() is { } f && (f.Rev != loadedRev || f.Launcher != loadedPath))
        {
            loadedRev = f.Rev;
            loadedPath = f.Launcher;
            cut = Ui.Load(f.Launcher) ?? cut;   // the file is rewritten by a later cut: read it now
        }
        if (dropped != null && (loadedRev >= droppedRev || DateTime.UtcNow - droppedAt > Limit)) dropped = null;
        Pic.Source = dropped ?? cut;
        Pic.Opacity = Wiz.Building ? 0.5 : 1;
        ToolTip = Loc.T("icon_tip") + "\n" + string.Format(Loc.T("hint_size"), Zones.SizeHint(Key));
    }

    bool Takes(string file) => (Wiz.Worker?.Exts ?? [".png", ".jpg", ".jpeg", ".webp", ".bmp"]).Contains(System.IO.Path.GetExtension(file).ToLowerInvariant());

    /// <summary>The one file of a drag when it is a picture this slot takes; a folder or a theme file is the window's (it opens it).</summary>
    string? PictureOf(DragEventArgs e) =>
        e.Data.GetDataPresent(DataFormats.FileDrop) && e.Data.GetData(DataFormats.FileDrop) is string[] { Length: > 0 } f && File.Exists(f[0]) && Takes(f[0]) ? f[0] : null;

    void Icon_DragOver(object sender, DragEventArgs e)
    {
        if (PictureOf(e) == null) return;
        e.Effects = Wiz.Building || Wiz.State == null ? DragDropEffects.None : DragDropEffects.Copy;
        e.Handled = true;
        Rim.BorderBrush = Ui.B(e.Effects == DragDropEffects.None ? "Bad" : "Accent");
    }

    void Icon_DragLeave(object sender, DragEventArgs e) => Rim.BorderBrush = Ui.B("LineStrong");

    async void Icon_Drop(object sender, DragEventArgs e)
    {
        Rim.BorderBrush = Ui.B("LineStrong");
        if (PictureOf(e) is not { } file) return;
        e.Handled = true;
        if (Wiz.Building || Wiz.State == null || await Put(file)) return;
        Rim.BorderBrush = Ui.B("Bad");   // refused: red for a moment (the notice line says why)
        await Task.Delay(600);
        Rim.BorderBrush = Ui.B("LineStrong");
    }

    void Pick()
    {
        if (!Wiz.Building && Wiz.State != null && Ui.PickPicture() is { } file) _ = Put(file);
    }

    /// <summary>Shows the picture at once and sends it; false when the worker refused it (it goes again).</summary>
    async Task<bool> Put(string file)
    {
        dropped = Ui.Load(file);
        droppedRev = int.MaxValue;
        droppedAt = DateTime.UtcNow;
        Refresh();
        var (ok, rev) = await Wiz.Put(Key, file);
        if (ok) droppedRev = rev;
        else { dropped = null; Refresh(); }
        return ok;
    }

    void Icon_Click(object sender, MouseButtonEventArgs e)
    {
        if (Wiz.Building || Wiz.State == null) return;
        if (Wiz.State.HasImage(Key)) Pop.OpenPicture(this, Key, mode: PlacementMode.Bottom);
        else Pick();
    }

    void Icon_RightClick(object sender, MouseButtonEventArgs e)
    {
        if (!Wiz.Building && Wiz.State?.HasImage(Key) == true) Wiz.Remove(Key);
    }
}
