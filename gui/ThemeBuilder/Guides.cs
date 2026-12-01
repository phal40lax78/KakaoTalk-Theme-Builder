namespace KakaoTheme.Gui;

public enum Guide { None, X0, X1, Y0, Y1, PadL, PadT, PadR, PadB }

/// <summary>A bubble picture's guides as the form holds them (kakaotheme/form.py): `x` and `y` are the stretch band
/// as fractions of the picture trimmed to its alpha; the text box is `pad`, the gap from the left, top, right and
/// bottom edge as a fraction of the picture's width or height.</summary>
public sealed record GuideSet(double X0, double X1, double Y0, double Y1, double PadL, double PadT, double PadR, double PadB)
{
    public double[] X => [X0, X1];
    public double[] Y => [Y0, Y1];
    public double[] Pad => [PadL, PadT, PadR, PadB];

    /// <summary>From the form's three lists; a missing or short one keeps form.py's default.</summary>
    public static GuideSet From(double[] x, double[] y, double[] pad)
    {
        double X(double[] a, int i, double d) => i < a.Length ? a[i] : d;
        return new(X(x, 0, 0.4), X(x, 1, 0.6), X(y, 0, 0.4), X(y, 1, 0.6),
                   X(pad, 0, 0.2), X(pad, 1, 0.2), X(pad, 2, 0.2), X(pad, 3, 0.2));
    }
}

/// <summary>The maths of the Fine-tune editor, apart from the window so a check can run it: where a pointer grabs,
/// and what a drag may set. The limits are the form's (form.py: frac_pair and set_value), so the worker never has to
/// correct what is sent.</summary>
public static class Guides
{
    /// <summary>The two ends of a stretch band stay at least this far apart (as fractions) and never cross.</summary>
    public const double Gap = 0.02;
    /// <summary>A text-box edge is at most this far in from its side: 0.45 on both sides still leaves a box.</summary>
    public const double PadMax = 0.45;
    /// <summary>Grab distance in screen px, and the reach of the handle at the middle of a text-box edge.</summary>
    public const double Tol = 7, HandleReach = 16;

    static double Cl(double v, double lo, double hi) => Math.Max(lo, Math.Min(hi, v));

    /// <summary>A band end at `v`, kept off the other end by Gap (`high` = it is the band's upper end).</summary>
    public static double Band(double v, bool high, double other) => Math.Round(high ? Cl(v, other + Gap, 1) : Cl(v, 0, other - Gap), 3);

    public static double Pad(double v) => Math.Round(Cl(v, 0, PadMax), 3);

    /// <summary>`g` with the guide `which` dragged to (fx, fy), fractions of the picture (they may lie outside it).</summary>
    public static GuideSet Apply(GuideSet g, Guide which, double fx, double fy) => which switch
    {
        Guide.X0 => g with { X0 = Band(fx, false, g.X1) },
        Guide.X1 => g with { X1 = Band(fx, true, g.X0) },
        Guide.Y0 => g with { Y0 = Band(fy, false, g.Y1) },
        Guide.Y1 => g with { Y1 = Band(fy, true, g.Y0) },
        Guide.PadL => g with { PadL = Pad(fx) },
        Guide.PadT => g with { PadT = Pad(fy) },
        Guide.PadR => g with { PadR = Pad(1 - fx) },
        Guide.PadB => g with { PadB = Pad(1 - fy) },
        _ => g,
    };

    /// <summary>Does dragging this guide move it left and right (true) or up and down?</summary>
    public static bool IsVertical(Guide g) => g is Guide.X0 or Guide.X1 or Guide.PadL or Guide.PadR;

    /// <summary>The guide a pointer at (x, y) px grabs on a picture drawn w by h px, None when it is not near one.
    /// A band line runs the whole picture; a text-box edge only along the box and has a handle at its middle. A fresh
    /// bubble has both on the same spot (the guess sets the box from the band), so near the handle the box edge wins
    /// and elsewhere the band does: both stay reachable.</summary>
    public static Guide Hit(GuideSet g, double x, double y, double w, double h, double tol = Tol)
    {
        var best = Guide.None;
        var bestScore = double.MaxValue;
        void Try(Guide id, double d, double bias)
        {
            if (d > tol || d + bias >= bestScore) return;
            best = id;
            bestScore = d + bias;
        }
        // A pad edge: how far the pointer is from it, and a bias by whether it is at the edge's handle.
        void Edge(Guide id, bool vertical, double pos, double lo, double hi, double along)
        {
            var d = Math.Abs((vertical ? x : y) - pos);
            var a = vertical ? y : x;
            if (a < lo - tol || a > hi + tol) return;
            Try(id, d, Math.Abs(a - along) <= HandleReach ? -1.5 : 0.75);
        }
        Try(Guide.X0, Math.Abs(x - g.X0 * w), 0);
        Try(Guide.X1, Math.Abs(x - g.X1 * w), 0);
        Try(Guide.Y0, Math.Abs(y - g.Y0 * h), 0);
        Try(Guide.Y1, Math.Abs(y - g.Y1 * h), 0);
        double top = g.PadT * h, bottom = (1 - g.PadB) * h, left = g.PadL * w, right = (1 - g.PadR) * w;
        Edge(Guide.PadL, true, left, top, bottom, (top + bottom) / 2);
        Edge(Guide.PadR, true, right, top, bottom, (top + bottom) / 2);
        Edge(Guide.PadT, false, top, left, right, (left + right) / 2);
        Edge(Guide.PadB, false, bottom, left, right, (left + right) / 2);
        return best;
    }
}
