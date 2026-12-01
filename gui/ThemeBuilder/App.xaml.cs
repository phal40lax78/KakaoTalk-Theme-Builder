using System.Windows;

namespace KakaoTheme.Gui;

public partial class App : Application
{
    /// <summary>`ThemeBuilder.exe --selftest &lt;dir&gt;` runs the checks of Selftest.cs without a window and exits with their
    /// result (0 = all passed); anything else opens the window.</summary>
    protected override async void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);
        var i = Array.IndexOf(e.Args, "--selftest");
        if (i >= 0)
        {
            ShutdownMode = ShutdownMode.OnExplicitShutdown;
            var code = await Selftest.Run(i + 1 < e.Args.Length ? e.Args[i + 1] : "");
            Shutdown(code);
            return;
        }
        new MainWindow().Show();
    }
}
