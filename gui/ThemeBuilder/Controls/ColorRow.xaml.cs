using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace KakaoTheme.Gui;

/// <summary>One colour of the form ("colors.text", "bubble.me_fill"). Texts: col_*/colw_* or bub_*/bubw_*.</summary>
public partial class ColorRow : LiveControl
{
    static readonly string[] Swatches =
    [
        "#FFFFFF", "#F7F8FA", "#E6E9EF", "#B5BDC9", "#6B7380", "#1F2329", "#000000", "#15171C",
        "#FFE3E3", "#FF6B6B", "#E03131", "#862E2E", "#FFE8CC", "#FFA94D", "#F5B400", "#B26A00",
        "#FFF3BF", "#51CF66", "#2E9E5B", "#0B6E4F", "#D0EBFF", "#3D7BF7", "#1C4FD6", "#12306B",
    ];
    static readonly Regex HexRx = new("^#?[0-9A-Fa-f]{6}$");

    string _key = "";
    bool _loading;

    public ColorRow()
    {
        InitializeComponent();
        foreach (var c in Swatches)
        {
            var b = new Button
            {
                Width = 28, Height = 28, Margin = new Thickness(2), Padding = new Thickness(0),
                Background = Ui.Hex(c), Tag = c, ToolTip = c, BorderThickness = new Thickness(1),
            };
            b.Click += (_, _) =>
            {
                Pop.IsOpen = false;
                if (_inline && _foldAfterPick) InlineHost.Visibility = Visibility.Collapsed;
                Commit((string)b.Tag);
            };
            Palette.Children.Add(b);
        }
    }

    bool _inline, _foldAfterPick;

    /// <summary>Shows the swatches inside the row (a popover must not open a popup of its own). `expanded`: they are open from
    /// the start and stay so; else the swatch button unfolds them and a pick folds them again, which keeps a popover with several
    /// colours short. Set it once, before the row is shown.</summary>
    public void UseInline(bool expanded)
    {
        _inline = true;
        _foldAfterPick = !expanded;
        ((Border)Pop.Child).Child = null;   // the grid leaves its popup and moves into the row
        InlineHost.Children.Add(Palette);
        InlineHost.Visibility = expanded ? Visibility.Visible : Visibility.Collapsed;
    }

    public string Key
    {
        get => _key;
        set
        {
            _key = value;
            var tail = value.Split('.')[^1];
            var p = value.StartsWith("bubble.") ? "bub" : "col";
            NameText.SetBinding(TextBlock.TextProperty, Loc.Bind(p + "_" + tail));
            WhereText.SetBinding(TextBlock.TextProperty, Loc.Bind(p + "w_" + tail));
        }
    }

    protected override void Refresh()
    {
        var st = Wiz.State;
        if (st == null || _key == "") return;
        var hex = Wiz.Current(_key) is JsonValue v && v.TryGetValue<string>(out var cur) ? cur : "#FFFFFF";
        _loading = true;
        Swatch.Background = Ui.Hex(hex);
        if (!HexBox.IsKeyboardFocused) HexBox.Text = hex;
        _loading = false;
        Ui.Issues(IssuePanel, st.Errors.Where(e => e.Key == _key), st.Warnings.Where(e => e.Key == _key));
    }

    void Commit(string hex)
    {
        hex = "#" + hex.TrimStart('#').ToUpperInvariant();
        _loading = true;
        Swatch.Background = Ui.Hex(hex);
        HexBox.Text = hex;
        _loading = false;
        Wiz.SetLater(_key, JsonValue.Create(hex));
    }

    void Swatch_Click(object sender, RoutedEventArgs e)
    {
        if (!_inline) Pop.IsOpen = true;
        else if (_foldAfterPick) InlineHost.Visibility = InlineHost.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
    }

    void Hex_Changed(object sender, TextChangedEventArgs e)
    {
        if (_loading) return;
        var t = HexBox.Text.Trim();
        if (HexRx.IsMatch(t))
        {
            // Keep the caret where the user is typing: only the swatch and the stored value follow.
            var hex = "#" + t.TrimStart('#').ToUpperInvariant();
            Swatch.Background = Ui.Hex(hex);
            Wiz.SetLater(_key, JsonValue.Create(hex));
        }
    }

    void Hex_LostFocus(object sender, RoutedEventArgs e) => Refresh();
}
