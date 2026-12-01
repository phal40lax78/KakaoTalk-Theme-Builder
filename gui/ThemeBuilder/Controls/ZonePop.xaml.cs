using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;

namespace KakaoTheme.Gui;

/// <summary>What a click opens: a colour (the existing ColorRow), a picture (Replace and Remove), a ground (both), or a
/// bubble (drawn or my picture). The phone opens it at the click, the palette beside a chip. It edits through Wiz only;
/// choosing a picture is the owner's, which listens to ReplaceRequested.</summary>
public partial class ZonePop : UserControl
{
    /// <summary>Replace was pressed for this picture key (the owner shows the file picker and puts the file).</summary>
    public event Action<string>? ReplaceRequested;
    /// <summary>The popover went away (and was not reopened for another element).</summary>
    public event Action? Closed;

    public ZonePop()
    {
        InitializeComponent();
        // Escape closes it: a popover opened by a click has no focus, so the window hears the key, and a box inside it the popup.
        Pop.PreviewKeyDown += Esc;
        Loaded += (_, _) => { if (Window.GetWindow(this) is { } w) { w.PreviewKeyDown -= Esc; w.PreviewKeyDown += Esc; } };
    }

    void Esc(object sender, KeyEventArgs e)
    {
        if (e.Key != Key.Escape || !Pop.IsOpen) return;
        Pop.IsOpen = false;
        e.Handled = true;
    }

    public bool IsOpen => Pop.IsOpen;

    public void Close() => Pop.IsOpen = false;

    void Pop_Closed(object? sender, EventArgs e)
    {
        if (Pop.IsOpen) return;
        Body.Children.Clear();
        Closed?.Invoke();
    }

    /// <summary>Where it opens: at `offset` px from the target's corner (else at the pointer), or beside the target (Left,
    /// Bottom); flipped when the screen has no room.</summary>
    void Show(UIElement target, Point? offset, PlacementMode? mode)
    {
        // Custom, not the built-in modes: Windows' right-handed setting (MenuDropAlignment, on some touch PCs) mirrors them,
        // so a popover meant right of the pointer opened left of it, and one meant left of a chip opened right of it.
        // The callback works in screen px from the target's corner, so the point goes through PointToScreen (the Viewbox).
        var v = target.PointToScreen(offset ?? Mouse.GetPosition(target)) - target.PointToScreen(new Point());
        static CustomPopupPlacement At(double x, double y) => new(new Point(x, y), PopupPrimaryAxis.Horizontal);
        Pop.PlacementTarget = target;
        Pop.HorizontalOffset = Pop.VerticalOffset = 0;
        Pop.Placement = PlacementMode.Custom;
        Pop.CustomPopupPlacementCallback = (pop, tgt, _) => mode switch
        {
            PlacementMode.Left => [At(-pop.Width, 0), At(tgt.Width, 0)],
            PlacementMode.Bottom => [At(0, tgt.Height), At(0, -pop.Height)],
            _ => [At(v.X, v.Y), At(v.X - pop.Width, v.Y), At(v.X, v.Y - pop.Height), At(v.X - pop.Width, v.Y - pop.Height)],
        };
        Pop.IsOpen = true;
    }

    // ---- colour, picture, ground ----

    /// <summary>One colour: `sel` is a role ("accent") or a bubble colour ("bubble.me_fill"), see Wiz.SelectedRole.</summary>
    public void OpenColor(UIElement target, string sel, Point? offset = null, PlacementMode? mode = null)
    {
        Body.Children.Clear();
        Body.Children.Add(Row(Wiz.ColorKey(sel), true));
        Show(target, offset, mode);
    }

    /// <summary>A ground (a home or chat background): its colour, and the picture over it with Replace and Remove. A picture
    /// wider than the screen also gets its left-right position, the same `anchor` a drag on the phone sets.</summary>
    public void OpenGround(UIElement target, string sel, string key, Point? offset = null, PlacementMode? mode = null)
    {
        Body.Children.Clear();
        Body.Children.Add(Row(Wiz.ColorKey(sel), true));
        Body.Children.Add(PictureButtons(key));
        if (Wide(key))
            Body.Children.Add(new SliderRow { Key = "anchor", Min = 0, Max = 1, Default = 0.5, Label = "pic_pos", Low = "pic_pos_left", High = "pic_pos_right", Margin = new Thickness(0, 8, 0, 0) });
        Show(target, offset, mode);
    }

    /// <summary>Is the ground picture wider than the screen in a drawn view (its zone carries `pan`)?</summary>
    static bool Wide(string key) =>
        Wiz.State?.HasImage(key) == true && new[] { "home", "chat" }.Any(v => Wiz.Worker?.FrameOf(v)?.Zones.Any(z => z.Key == key && z.Pan != null) == true);

    /// <summary>A picture that is there (or was and the file is gone): its name and size hint, Replace and Remove.</summary>
    public void OpenPicture(UIElement target, string key, Point? offset = null, PlacementMode? mode = null)
    {
        Body.Children.Clear();
        Body.Children.Add(new TextBlock { Text = Wiz.KeyName(key), FontWeight = FontWeights.SemiBold });
        var size = Zones.SizeHint(key);
        if (size > 0)
            Body.Children.Add(new TextBlock { Text = string.Format(Loc.T("hint_size"), size), Style = (Style)Application.Current.FindResource("Small"), Margin = new Thickness(0, 2, 0, 0) });
        var buttons = PictureButtons(key);
        buttons.Margin = new Thickness(0, 8, 0, 0);
        Body.Children.Add(buttons);
        Show(target, offset, mode);
    }

    static ColorRow Row(string key, bool expanded)
    {
        var r = new ColorRow { Key = key };
        r.UseInline(expanded);
        return r;
    }

    static Button Btn(string loc, RoutedEventHandler click, bool enabled = true)
    {
        var b = new Button { Margin = new Thickness(0, 0, 8, 0), IsEnabled = enabled };
        b.SetBinding(ContentControl.ContentProperty, Loc.Bind(loc));
        b.Click += click;
        return b;
    }

    StackPanel PictureButtons(string key)
    {
        var row = new StackPanel { Orientation = Orientation.Horizontal };
        row.Children.Add(Btn("pic_replace", (_, _) => { Pop.IsOpen = false; ReplaceRequested?.Invoke(key); }));
        row.Children.Add(Btn("pic_remove", (_, _) => { Pop.IsOpen = false; Wiz.Remove(key); }, Wiz.State?.HasImage(key) == true));
        return row;
    }

    // ---- bubbles ----

    /// <summary>The bubbles of one side ("me" or "you"). The toggle mirrors `bubble.style`: drawn shows that side's fill, border
    /// and text, the corner roundness and the tail; my picture shows the picture, its size, both text colours and Fine-tune.</summary>
    public void OpenBubble(UIElement target, string side, Point? offset = null, PlacementMode? mode = null)
    {
        BuildBubble(side);
        Show(target, offset, mode);
    }

    void BuildBubble(string side)
    {
        Body.Children.Clear();
        var image = Wiz.Current("bubble.style") is JsonValue sv && sv.TryGetValue<string>(out var s) && s == "image";
        var toggle = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 10) };
        toggle.Children.Add(StyleToggle("s5_drawn", !image, "drawn", side));
        toggle.Children.Add(StyleToggle("s5_image", image, "image", side));
        Body.Children.Add(toggle);

        if (!image)
        {
            Body.Children.Add(Row("bubble." + side + "_fill", false));
            Body.Children.Add(Row("bubble." + side + "_border", false));
            Body.Children.Add(Row("colors." + side + "_text", false));
            Body.Children.Add(new SliderRow { Key = "bubble.round", Min = 0, Max = 1, Default = 0.5, Label = "s5_round_label", Low = "s5_square", High = "s5_pill" });
            var tail = new CheckBox { Margin = new Thickness(0, 2, 0, 2), IsChecked = !(Wiz.Current("bubble.tail") is JsonValue tv && tv.TryGetValue<bool>(out var t) && !t) };
            tail.SetBinding(ContentControl.ContentProperty, Loc.Bind("s5_tail_label"));
            tail.Click += (_, _) => Wiz.SetLater("bubble.tail", JsonValue.Create(tail.IsChecked == true));
            Body.Children.Add(tail);
            return;
        }

        var has = Wiz.State?.HasImage("bubble.file") == true;
        if (has && Ui.Load(Wiz.State?.File("bubble.file").Path) is { } bmp)
            Body.Children.Add(new Border
            {
                Background = Ui.B("Page"), CornerRadius = new CornerRadius(4), Padding = new Thickness(6), Margin = new Thickness(0, 0, 0, 8),
                Child = new Image { Source = bmp, MaxHeight = 80, Stretch = Stretch.Uniform, HorizontalAlignment = HorizontalAlignment.Left },
            });
        // Fine-tune works on the picture, so it sits with the picture's own buttons; greyed out, it says what turns it on.
        var buttons = PictureButtons("bubble.file");
        buttons.Margin = new Thickness(0, 0, 0, 10);
        var fine = Btn("bub_fine", (_, _) => { Pop.IsOpen = false; Wiz.SetFineTune(true); }, has);
        if (!has) fine.ToolTip = Loc.T("bub_fine_need");
        ToolTipService.SetShowOnDisabled(fine, true);
        buttons.Children.Add(fine);
        Body.Children.Add(buttons);
        Body.Children.Add(new SliderRow { Key = "bubble.size", Min = 0.6, Max = 1.6, Default = 1, Label = "s5_size_label", Low = "s5_small", High = "s5_big" });
        Body.Children.Add(Row("colors.me_text", false));
        Body.Children.Add(Row("colors.you_text", false));
    }

    RadioButton StyleToggle(string loc, bool on, string style, string side)
    {
        var b = new RadioButton { GroupName = "bubstyle", IsChecked = on, Style = (Style)Application.Current.FindResource("Segment") };
        b.SetBinding(ContentControl.ContentProperty, Loc.Bind(loc));
        // Set before the handler is added, so building the row is not a choice. The new style has other rows: build them after this event.
        b.Checked += (_, _) =>
        {
            Wiz.SetLater("bubble.style", JsonValue.Create(style));
            Dispatcher.BeginInvoke(() => BuildBubble(side));
        };
        return b;
    }
}
