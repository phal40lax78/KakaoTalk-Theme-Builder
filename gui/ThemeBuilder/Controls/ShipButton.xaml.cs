using System.Windows;
using System.Windows.Controls;

namespace KakaoTheme.Gui;

/// <summary>A Build or Phone button: label, an optional fill (0 to 1, or indeterminate), a red count, and a tone for its state.</summary>
public partial class ShipButton : UserControl
{
    public event RoutedEventHandler? Click;

    public ShipButton() => InitializeComponent();

    void Btn_Click(object sender, RoutedEventArgs e) => Click?.Invoke(this, e);

    /// <summary>`tone` is an App.xaml brush ("Good", "Warn", "Bad", "Accent") for the border and the label, or null for the plain look.</summary>
    public void Apply(string label, double? fill, bool indeterminate, int count, string? tone, string? tip, bool enabled)
    {
        Label.Text = label;
        Fill.Visibility = fill == null && !indeterminate ? Visibility.Collapsed : Visibility.Visible;
        Fill.IsIndeterminate = indeterminate;
        if (fill != null && !indeterminate) Fill.Value = Math.Clamp(fill.Value, 0, 1);
        Count.Visibility = count > 0 ? Visibility.Visible : Visibility.Collapsed;
        CountText.Text = count.ToString();
        Btn.BorderBrush = Ui.B(tone ?? "LineStrong");
        Btn.Foreground = Ui.B(tone is "Good" or "Warn" or "Bad" ? tone : "Ink");
        Btn.ToolTip = tip;
        Btn.IsEnabled = enabled;
    }
}
