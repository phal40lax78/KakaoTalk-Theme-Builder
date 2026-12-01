using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Media;

namespace KakaoTheme.Gui;

/// <summary>One element of a rendered view that a user can point at (kakaotheme/preview.py, Canvas.zone): its
/// rect is in the view's own render px, so the phone needs no conversion except for `Slop`.</summary>
public sealed record Zone(string Id, string Kind, string? Role, string? Key, string Shape, double R, Rect Rect, int Z, double Slop,
                          string? Group, string? State, ZonePan? Pan, string? Side, string? To, bool Solid)
{
    public bool IsPicture => Kind is "picture" or "ground" or "bubble";
    public double Area => Rect.Width * Rect.Height;

    /// <summary>True when (x, y) is inside the shape grown by `slop` px on every side.</summary>
    public bool Contains(double x, double y, double slop)
    {
        var r = new Rect(Rect.X - slop, Rect.Y - slop, Rect.Width + 2 * slop, Rect.Height + 2 * slop);
        if (!r.Contains(x, y)) return false;
        switch (Shape)
        {
            case "circle":
            {
                var rx = r.Width / 2; var ry = r.Height / 2;
                var dx = (x - (r.X + rx)) / rx; var dy = (y - (r.Y + ry)) / ry;
                return dx * dx + dy * dy <= 1;
            }
            case "round":
            {
                var rad = Math.Min(R + slop, Math.Min(r.Width, r.Height) / 2);
                var cx = Math.Clamp(x, r.X + rad, r.Right - rad);
                var cy = Math.Clamp(y, r.Y + rad, r.Bottom - rad);
                return (x - cx) * (x - cx) + (y - cy) * (y - cy) <= rad * rad;
            }
            default: return true;
        }
    }

    public Geometry Geometry()
    {
        Geometry g = Shape == "circle" ? new EllipseGeometry(Rect)
                   : Shape == "round" ? new RectangleGeometry(Rect, R, R)
                   : new RectangleGeometry(Rect);
        g.Freeze();
        return g;
    }
}

/// <summary>A ground picture wider than the screen: its own size and the anchor (0 left edge .. 1 right) the crop sits at.</summary>
public sealed record ZonePan(double W, double H, double Anchor);

public static class Zones
{
    public static List<Zone> Parse(JsonNode? list)
    {
        var l = new List<Zone>();
        if (list is not JsonArray a) return l;
        foreach (var n in a)
        {
            if (n is not JsonObject o || o["rect"] is not JsonArray { Count: 4 } r) continue;
            var v = r.Select(Num).ToArray();
            ZonePan? pan = o["pan"] is JsonObject p ? new ZonePan(Num(p["w"]), Num(p["h"]), Num(p["anchor"])) : null;
            l.Add(new Zone(Str(o["id"]) ?? "", Str(o["kind"]) ?? "", Str(o["role"]), Str(o["key"]), Str(o["shape"]) ?? "rect", Num(o["r"]),
                           new Rect(v[0], v[1], Math.Max(0, v[2] - v[0]), Math.Max(0, v[3] - v[1])), (int)Num(o["z"]), Num(o["slop"]),
                           Str(o["group"]), Str(o["state"]), pan, Str(o["side"]), Str(o["to"]),
                           o["solid"] is JsonValue s && s.TryGetValue<bool>(out var sb) && sb));
        }
        return l;
    }

    static string? Str(JsonNode? n) => n is JsonValue v && v.TryGetValue<string>(out var s) ? s : null;

    static double Num(JsonNode? n)
    {
        if (n is not JsonValue v) return 0;
        if (v.TryGetValue<double>(out var d)) return d;
        return v.TryGetValue<int>(out var i) ? i : 0;
    }

    /// <summary>The zone under (x, y): the highest z whose shape contains the point, a smaller area winning a tie.
    /// `scale` is screen px per render px: a thin zone's slop is meant in screen px, so it grows when the phone
    /// is drawn smaller than 1:1. `dropOnly` keeps zones that take a picture (key != null), so a drop on text,
    /// a line or a bar falls through to the picture or the ground below it.</summary>
    public static Zone? Hit(IReadOnlyList<Zone> zones, double x, double y, double scale = 1, bool dropOnly = false)
    {
        Zone? best = null;
        foreach (var z in zones)
        {
            if (dropOnly && z.Key == null) continue;
            if (!z.Contains(x, y, z.Slop / Math.Min(1, scale > 0 ? scale : 1))) continue;
            if (best == null || z.Z > best.Z || (z.Z == best.Z && z.Area < best.Area)) best = z;
        }
        return best;
    }

    /// <summary>The zones that share the zone's group (or the zone alone), for the hover outline and a drop.</summary>
    public static IEnumerable<Zone> GroupOf(IReadOnlyList<Zone> zones, Zone z) =>
        z.Group == null ? [z] : zones.Where(o => o.Group == z.Group);

    /// <summary>Does the zone show the colour `sel`: a role as the worker names it ("accent"), or a bubble colour
    /// ("bubble.me_fill"), which every bubble of that side shows? Nothing is listed by hand: the roles come from the
    /// `role` of the zones the worker drew.</summary>
    public static bool Matches(Zone z, string sel)
    {
        if (!sel.StartsWith("bubble.")) return z.Role == sel;
        var role = sel[7..];
        return (z.Kind == "bubble" && z.Side == role.Split('_')[0]) || z.Role == role;
    }

    public static IEnumerable<Zone> OfRole(IEnumerable<Zone> zones, string sel) => zones.Where(z => Matches(z, sel));

    /// <summary>The views (of those given, in order) that show the colour `sel` somewhere.</summary>
    public static IEnumerable<string> ViewsWith(string sel, IEnumerable<(string View, IReadOnlyList<Zone> Zones)> views) =>
        views.Where(v => v.Zones.Any(z => Matches(z, sel))).Select(v => v.View);

    /// <summary>The recommended picture size of a key in px, 0 when the picture has none (a background, a bubble).</summary>
    public static int SizeHint(string? key) => key switch { null or "home" or "chat" or "bubble.file" => 0, "launcher" => 512, _ => 256 };
}
