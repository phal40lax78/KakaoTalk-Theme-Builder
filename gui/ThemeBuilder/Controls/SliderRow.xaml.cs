using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;

namespace KakaoTheme.Gui;

/// <summary>A form number as a slider. With Index >= 0 the key holds a list (bubble.x, bubble.pad) and this row edits
/// one element; for a pair (Count 2: a stretch band) the two ends never cross.</summary>
public partial class SliderRow : LiveControl
{
    string _key = "";
    bool _loading = true;   // true until the first Refresh: setting Min/Max coerces the value and must not be saved

    public SliderRow() => InitializeComponent();

    public string Key { get => _key; set => _key = value; }
    public int Index { get; set; } = -1;
    public int Count { get; set; } = 1;
    public double Min { get => Bar.Minimum; set => Bar.Minimum = value; }
    public double Max { get => Bar.Maximum; set => Bar.Maximum = value; }
    public double Default { get; set; }

    /// <summary>Loc keys: the row's label and the captions under the two ends of the bar.</summary>
    public string Label { set => LabelText.SetBinding(TextBlock.TextProperty, Loc.Bind(value)); }
    public string Low { set => LowText.SetBinding(TextBlock.TextProperty, Loc.Bind(value)); }
    public string High { set => HighText.SetBinding(TextBlock.TextProperty, Loc.Bind(value)); }

    protected override void Refresh()
    {
        var st = Wiz.State;
        if (st == null || _key == "") return;
        var n = Wiz.Current(_key);
        double v = Default;
        if (Index < 0) { if (n is JsonValue j && j.TryGetValue<double>(out var d)) v = d; }
        else if (n is JsonArray a && Index < a.Count && a[Index] is JsonValue e && e.TryGetValue<double>(out var d2)) v = d2;
        _loading = true;
        Bar.Value = v;
        ValueText.Text = (int)Math.Round(v * 100) + "%";
        _loading = false;
    }

    void Bar_Changed(object sender, RoutedPropertyChangedEventArgs<double> e)
    {
        if (_loading || Wiz.State == null) return;
        var v = Math.Round(Bar.Value, 3);
        ValueText.Text = (int)Math.Round(v * 100) + "%";
        if (Index < 0) { Wiz.SetLater(_key, JsonValue.Create(v)); return; }
        var arr = Wiz.Current(_key) as JsonArray ?? new JsonArray();
        while (arr.Count < Count) arr.Add(JsonValue.Create(Default));
        if (Count == 2)   // a band keeps its low end below its high end
        {
            var other = arr[1 - Index] is JsonValue o && o.TryGetValue<double>(out var od) ? od : Default;
            v = Index == 0 ? Math.Min(v, other - 0.02) : Math.Max(v, other + 0.02);
        }
        arr[Index] = JsonValue.Create(Math.Round(v, 3));
        Wiz.SetLater(_key, arr);
    }
}
