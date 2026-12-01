using System.IO;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace KakaoTheme.Gui;

/// <summary>data/settings.json: the language of the window, the theme folder to reopen, and whether the Android SDK licence
/// was agreed to. Read once, written on every change. A missing or broken file is the defaults, never an error.</summary>
public static class Settings
{
    static string? path;

    /// <summary>Where the file is (the selftest points it at its own folder, so it never writes the real one).</summary>
    public static string File => path ?? System.IO.Path.Combine(Builder.Data, "settings.json");

    public static string Lang { get; set; } = "ko";
    public static string? Last { get; set; }
    /// <summary>The user pressed Agree on the Android SDK licence banner. Never set by anything else.</summary>
    public static bool Licence { get; set; }

    public static void Use(string file)
    {
        path = file;
        Load();
    }

    public static void Load()
    {
        Lang = "ko"; Last = null; Licence = false;
        try
        {
            if (System.IO.File.Exists(File) && JsonNode.Parse(System.IO.File.ReadAllText(File)) is JsonObject o)
            {
                if (o["lang"] is JsonValue l && l.TryGetValue<string>(out var ls) && ls is "ko" or "en") Lang = ls;
                if (o["last"] is JsonValue t && t.TryGetValue<string>(out var ts) && ts.Length > 0) Last = ts;
                Licence = o["licence"] is JsonValue g && g.TryGetValue<bool>(out var gb) && gb;
            }
        }
        catch (Exception ex) when (ex is IOException or JsonException or UnauthorizedAccessException) { }
    }

    public static void Save()
    {
        try
        {
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(File)!);
            var o = new JsonObject { ["lang"] = Lang, ["last"] = Last, ["licence"] = Licence };
            System.IO.File.WriteAllText(File, o.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { }   // a settings file that cannot be written must not stop the window
    }
}
