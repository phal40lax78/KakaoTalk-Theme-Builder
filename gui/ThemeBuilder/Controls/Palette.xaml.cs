using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;

namespace KakaoTheme.Gui;

/// <summary>The colour list: the light, dark and from-my-picture start sets, then one row per colour role (its swatch and
/// name) under three headers (backgrounds, text, accent). Pointing at a row outlines every element of that colour on the
/// phone; clicking opens the colour's popover. An issue on a colour is a ring on its swatch, and the row's tooltip says
/// what the issue is. The bubbles' fill and border are not here: a click on a bubble opens them.</summary>
public partial class Palette : UserControl
{
    // The roles are the form's 13 (form.py ROLES), grouped by what they colour, each group under its header.
    static readonly (string header, string[] roles)[] Roles =
    [
        ("pal_grounds", ["bg", "chat_bg", "card", "pressed", "line", "input_bar"]),
        ("pal_text", ["text", "subtext", "me_text", "you_text"]),
        ("pal_accent", ["accent", "accent2", "on_accent"]),
    ];

    sealed record Chip(string Sel, Border Ring, Border Dot, TextBlock Name);

    readonly List<Chip> chips = [];
    readonly List<(Button button, TextBlock label, string name)> presets = [];
    readonly List<(TextBlock text, string loc)> headers = [];
    string? openSel;

    public Palette()
    {
        InitializeComponent();
        foreach (var name in new[] { "light", "dark", "from_home" }) presets.Add(Preset(name));
        foreach (var (b, _, name) in presets)
        {
            b.Click += async (_, _) =>
            {
                if (Wiz.Building) return;
                // With no home picture, From my background first asks for one (it becomes the home background), so the
                // button never sits greyed out waiting for a step done somewhere else.
                if (name == "from_home" && Wiz.State?.HasImage("home") != true && !await Wiz.PutPicked("home")) return;
                await Wiz.Preset(name);
            };
            Presets.Children.Add(b);
        }
        foreach (var (header, group) in Roles)
        {
            var h = new TextBlock { Style = (Style)FindResource("Small"), Foreground = Ui.B("Muted"), FontWeight = FontWeights.SemiBold, Margin = new Thickness(6, 8, 0, 2) };
            headers.Add((h, header));
            Groups.Children.Add(h);
            foreach (var role in group) Groups.Children.Add(MakeChip(role).Ring);
        }

        Pop.ReplaceRequested += key => _ = Wiz.PutPicked(key);
        Pop.Closed += () =>
        {
            openSel = null;
            Wiz.SelectRole(chips.FirstOrDefault(c => c.Ring.IsMouseOver)?.Sel);
        };
        Loaded += (_, _) =>
        {
            Unhook();
            Wiz.Changed += Refresh; Wiz.Edited += Refresh; Wiz.SelectedRoleChanged += Refresh; Wiz.BuildingChanged += Refresh; Loc.Changed += Refresh;
            Refresh();
        };
        Unloaded += (_, _) => Unhook();
    }

    void Unhook()
    {
        Wiz.Changed -= Refresh; Wiz.Edited -= Refresh; Wiz.SelectedRoleChanged -= Refresh; Wiz.BuildingChanged -= Refresh; Loc.Changed -= Refresh;
    }

    /// <summary>A start set: a plain button with its name, no glyph (the name says it).</summary>
    (Button, TextBlock, string) Preset(string name)
    {
        var label = new TextBlock { Style = (Style)FindResource("Small"), Foreground = Ui.B("Ink"), TextAlignment = TextAlignment.Center, TextWrapping = TextWrapping.Wrap };
        var b = new Button { Content = label, Padding = new Thickness(4, 6, 4, 6), Margin = new Thickness(3, 0, 3, 0), VerticalAlignment = VerticalAlignment.Stretch };
        return (b, label, name);
    }

    Chip MakeChip(string sel)
    {
        var dot = new Border { Width = 22, Height = 22, CornerRadius = new CornerRadius(11), BorderThickness = new Thickness(1.5), BorderBrush = Ui.B("LineStrong") };
        var name = new TextBlock { VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(10, 0, 0, 0), TextTrimming = TextTrimming.CharacterEllipsis };
        var row = new DockPanel();
        DockPanel.SetDock(dot, Dock.Left);
        row.Children.Add(dot);
        row.Children.Add(name);
        var ring = new Border
        {
            Padding = new Thickness(5, 3, 5, 3), CornerRadius = new CornerRadius(4), BorderThickness = new Thickness(1.5), BorderBrush = Brushes.Transparent,
            Margin = new Thickness(0, 0, 0, 1), Child = row, Cursor = Cursors.Hand, Background = Brushes.Transparent,
        };
        ring.MouseEnter += (_, _) => Wiz.SelectRole(sel);
        ring.MouseLeave += (_, _) => Wiz.SelectRole(openSel);
        ring.MouseLeftButtonUp += (_, _) => Open(ring, sel);
        var chip = new Chip(sel, ring, dot, name);
        chips.Add(chip);
        return chip;
    }

    /// <summary>The same popover a click on the colour's element opens, beside the row. The two backgrounds also hold their picture.</summary>
    void Open(FrameworkElement chip, string sel)
    {
        if (Wiz.Building || Wiz.State == null) return;
        openSel = sel;
        Wiz.SelectRole(sel);
        var ground = sel == "bg" ? "home" : sel == "chat_bg" ? "chat" : null;
        if (ground != null) Pop.OpenGround(chip, sel, ground, null, PlacementMode.Left);
        else Pop.OpenColor(chip, sel, null, PlacementMode.Left);
    }

    void Refresh()
    {
        var st = Wiz.State;
        foreach (var (text, loc) in headers) text.Text = Loc.T(loc);
        foreach (var c in chips)
        {
            var key = Wiz.ColorKey(c.Sel);
            var hex = Wiz.Current(key) is JsonValue v && v.TryGetValue<string>(out var s) ? s : null;
            c.Dot.Background = hex == null ? Brushes.Transparent : Ui.Hex(hex);
            // An error is a red ring, a warning an amber one; the row's tooltip says which and why (Wiz.Describe).
            var sev = Wiz.SeverityOf(key);
            c.Dot.BorderBrush = Ui.B(sev == 2 ? "Bad" : sev == 1 ? "Warn" : "LineStrong");
            c.Dot.BorderThickness = new Thickness(sev > 0 ? 3 : 1.5);
            c.Name.Text = Wiz.KeyName(key);
            c.Ring.BorderBrush = Wiz.SelectedRole == c.Sel ? Ui.B("Accent") : Brushes.Transparent;
            c.Ring.Background = Wiz.SelectedRole == c.Sel ? Ui.B("AccentSoft") : Brushes.Transparent;
            var issues = string.Join("\n", Wiz.IssuesOf(key).Select(t => Wiz.Describe(t.issue, t.error)));
            c.Ring.ToolTip = Loc.T("colw_" + c.Sel) + (issues == "" ? "" : "\n" + issues);
        }
        foreach (var (b, label, name) in presets)
        {
            var needHome = name == "from_home" && st?.HasImage("home") != true;
            b.IsEnabled = st != null && !Wiz.Building;
            label.Text = Loc.T(name == "light" ? "s3_light" : name == "dark" ? "s3_dark" : "s3_from_home");
            b.ToolTip = needHome ? Loc.T("s3_from_home_need") : null;
        }
    }

}
