using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Microsoft.Win32;

namespace KakaoTheme.Gui;

/// <summary>A control that shows live state: it redraws when the theme's state or the language changes, but only
/// while it is on screen (pages and rows that are not shown never listen).</summary>
public class LiveControl : UserControl
{
    public LiveControl()
    {
        Loaded += (_, _) =>
        {
            Wiz.Changed -= OnLive; Loc.Changed -= OnLive;
            Wiz.Changed += OnLive; Loc.Changed += OnLive;
            Refresh();
        };
        Unloaded += (_, _) => { Wiz.Changed -= OnLive; Loc.Changed -= OnLive; };
    }

    void OnLive() => Refresh();

    protected virtual void Refresh() { }
}

public static class Ui
{
    public static Brush B(string key) => (Brush)Application.Current.FindResource(key);

    public static Brush Hex(string hex)
    {
        try { return new SolidColorBrush((Color)ColorConverter.ConvertFromString(hex)); }
        catch (FormatException) { return Brushes.Transparent; }
    }

    /// <summary>The file picker for a picture (the extensions the worker said it takes); null when cancelled.</summary>
    public static string? PickPicture()
    {
        var exts = Wiz.Worker?.Exts ?? [".png", ".jpg", ".jpeg", ".webp", ".bmp"];
        var dlg = new OpenFileDialog
        {
            Filter = Loc.T("dlg_images") + "|" + string.Join(";", exts.Select(x => "*" + x)),
            CheckFileExists = true,
        };
        return dlg.ShowDialog() == true ? dlg.FileName : null;
    }

    /// <summary>The picture cut to the box of its pixels that are not transparent (alpha above 2), as the worker trims a bubble
    /// (ninepatch.py), so the guides are fractions of the same picture. The picture itself when it has no such pixel.</summary>
    public static BitmapSource? LoadTrimmed(string? path)
    {
        if (Load(path) is not { } img) return null;
        var c = new FormatConvertedBitmap(img, PixelFormats.Bgra32, null, 0);
        int w = c.PixelWidth, h = c.PixelHeight;
        var px = new byte[w * h * 4];
        c.CopyPixels(px, w * 4, 0);
        int x0 = w, y0 = h, x1 = -1, y1 = -1;
        for (var y = 0; y < h; y++)
            for (var x = 0; x < w; x++)
                if (px[(y * w + x) * 4 + 3] > 2)
                {
                    x0 = Math.Min(x0, x); x1 = Math.Max(x1, x);
                    y0 = Math.Min(y0, y); y1 = Math.Max(y1, y);
                }
        if (x1 < 0) return img;
        var t = new CroppedBitmap(img, new Int32Rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1));
        t.Freeze();
        return t;
    }

    /// <summary>A picture read fully into memory so the file is never locked and a rewritten file shows afresh;
    /// null when it is missing or WPF cannot decode it (WebP on an old Windows).</summary>
    public static BitmapImage? Load(string? path)
    {
        if (path == null || !File.Exists(path)) return null;
        try
        {
            var b = new BitmapImage();
            b.BeginInit();
            b.CacheOption = BitmapCacheOption.OnLoad;
            b.CreateOptions = BitmapCreateOptions.IgnoreImageCache;
            b.UriSource = new Uri(path);
            b.EndInit();
            b.Freeze();
            return b;
        }
        catch (Exception ex) when (ex is NotSupportedException or IOException or FileFormatException or InvalidOperationException)
        {
            return null;
        }
    }

    /// <summary>Fills a panel with one line per issue: errors red, warnings amber.</summary>
    public static void Issues(Panel p, IEnumerable<Issue> errors, IEnumerable<Issue> warnings)
    {
        p.Children.Clear();
        foreach (var (list, err) in new[] { (errors, true), (warnings, false) })
            foreach (var i in list)
                p.Children.Add(new TextBlock
                {
                    Text = (err ? "✖ " : "⚠ ") + Wiz.Describe(i, err),
                    Foreground = B(err ? "Bad" : "Warn"),
                    FontSize = 12,
                    TextWrapping = TextWrapping.Wrap,
                    Margin = new Thickness(0, 4, 0, 0),
                });
    }
}
