// .NET Framework 4.6.2+, x64. The same WebView and game session live through every mode.
using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Text;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

sealed partial class ShiguangWindow : Form
{
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr hwnd);
    readonly WebView2 view = new WebView2();
    readonly string url, data;
    readonly string qqPath = FindQQ();
    static string FindQQ()
    {
        foreach (var folder in new[]{ Environment.SpecialFolder.ProgramFiles, Environment.SpecialFolder.ProgramFilesX86 })
        {
            string root = Environment.GetFolderPath(folder);
            if (String.IsNullOrEmpty(root)) continue;
            foreach (string client in new[]{ @"Tencent\QQNT\QQ.exe", @"Tencent\QQ\Bin\QQ.exe" })
            {
                string file = Path.Combine(root, client);
                if (File.Exists(file)) return file;
            }
        }
        return null;
    }
    readonly Timer closingTimer = new Timer { Interval = 2500 };
    bool ready, closing, allowClose;
    int result;

    [STAThread]
    static int Main(string[] args)
    {
        Uri target;
        if (args.Length != 2 || !Uri.TryCreate(args[0], UriKind.Absolute, out target) ||
            target.Scheme != "http" || target.Host != "127.0.0.1" || target.PathAndQuery != "/" ||
            target.UserInfo != "" || target.Fragment != "") return 2;
        try
        {
            try { SetProcessDpiAwarenessContext(new IntPtr(-4)); } catch (EntryPointNotFoundException) { }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            using (var app = new ShiguangWindow(target.AbsoluteUri, args[1]))
            {
                Application.Run(app);
                return app.result;
            }
        }
        catch (Exception ex) { Log(args[1], ex); return 2; }
    }

    static void Log(string folder, Exception e)
    {
        try { File.WriteAllText(Path.Combine(folder, "desktop-error.txt"), e.ToString()); }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    ShiguangWindow(string url, string data)
    {
        this.url = url;
        this.data = data;
        AutoScaleMode = AutoScaleMode.None;
        Text = Environment.GetEnvironmentVariable("SHIGUANG_TEST_TITLE") ?? "拾光 · 经典手机模拟器";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition = FormStartPosition.Manual;
        Rectangle area = Screen.FromPoint(Cursor.Position).WorkingArea;
        Location = area.Location;
        BackColor = Color.FromArgb(245,244,238);
        view.Dock = DockStyle.Fill;
        view.DefaultBackgroundColor = BackColor;
        Controls.Add(view);
        closingTimer.Tick += (s, e) => FinishClose();
        FormClosed += (s, e) => closingTimer.Dispose();
        ReadPlacement();
    }

    protected override void OnLoad(EventArgs e)
    {
        base.OnLoad(e);
        Rectangle area = Screen.FromHandle(Handle).WorkingArea;
        double dpi=1;
        try { dpi = Math.Max(1, GetDpiForWindow(Handle)/96.0); } catch (EntryPointNotFoundException) { }
        int w = Math.Min(Round(1380*dpi), area.Width - Round(20*dpi));
        int h = Math.Min(Round(930*dpi), area.Height - Round(20*dpi));
        Bounds = new Rectangle(area.Left + (area.Width-w)/2, area.Top + (area.Height-h)/2, w, h);
    }

    protected override async void OnShown(EventArgs ev)
    {
        base.OnShown(ev);
        try
        {
            var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(data, "WebView"));
            if (IsDisposed) return;
            await view.EnsureCoreWebView2Async(env);
            if (IsDisposed) return;
            var core = view.CoreWebView2;
            core.Settings.IsZoomControlEnabled = false;
            core.Settings.IsPinchZoomEnabled = false;
            core.Settings.IsStatusBarEnabled = false;
            core.Settings.AreBrowserAcceleratorKeysEnabled = false;
            core.Settings.AreDevToolsEnabled = false;
            core.Settings.AreDefaultContextMenusEnabled = false;
            core.Settings.AreHostObjectsAllowed = false;
            core.Settings.IsSwipeNavigationEnabled = false;
            core.NavigationStarting += (s,e) => { e.Cancel = e.Uri != url; };
            core.FrameNavigationStarting += (s,e) => { e.Cancel = e.Uri != url+"player.html" && e.Uri != "about:blank"; };
            core.NewWindowRequested += (s,e) => {
                e.Handled = true;
                if (e.IsUserInitiated && (e.Uri == "https://developer.android.com/studio/run/managing-avds?hl=zh-cn" ||
                    e.Uri == "https://im.qq.com/download/" ||
                    e.Uri == "https://eka2l1.github.io/quickstart/basic/installdevice/"))
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(e.Uri) { UseShellExecute = true });
            };
            core.DownloadStarting += (s,e) => { e.Cancel = true; };
            core.PermissionRequested += (s,e) => { e.State = CoreWebView2PermissionState.Deny; };
            core.WebMessageReceived += Receive;
            core.NavigationCompleted += (s,e) => {
                if (e.IsSuccess) { ready = true; view.Focus(); }
            };
            await core.AddScriptToExecuteOnDocumentCreatedAsync(
                "if(window===window.top){window.shiguangDesktop=true;window.shiguangQQ=" + (qqPath == null ? "false" : "true") + ";}");
            if (!IsDisposed) core.Navigate(url);
        }
        catch (Exception e)
        {
            if (IsDisposed) return;
            Log(data,e);
            result=2;
            FinishClose();
        }
    }

    // Only the top-level local document may request these window commands.
    [DataContract]
    sealed class Command
    {
        [DataMember] public string type { get; set; }
        [DataMember] public bool pinned { get; set; }
        [DataMember] public double x { get; set; }
        [DataMember] public double y { get; set; }
        [DataMember] public double scale { get; set; }
        [DataMember] public int width { get; set; }
        [DataMember] public int height { get; set; }
        [DataMember] public double[][] points { get; set; }
    }
    readonly DataContractJsonSerializer reader = new DataContractJsonSerializer(typeof(Command));
    void Receive(object sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        if (e.Source != url || IsDisposed) return;
        try
        {
            string json = e.WebMessageAsJson;
            if (json.Length > 196608) return;
            Command c;
            using (var stream = new MemoryStream(Encoding.UTF8.GetBytes(json)))
                c = (Command)reader.ReadObject(stream);
            if (c == null) return;
            if (closing)
            {
                if (c.type == "closed") BeginInvoke((Action)FinishClose);
                return;
            }
            if (c.type == "qq")
            {
                if (qqPath != null && File.Exists(qqPath))
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(qqPath) {
                        UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(qqPath) });
                return;
            }
            Apply(c);
        }
        catch (Exception ex) { Log(data,ex); }
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (e.CloseReason == CloseReason.UserClosing && ready && !allowClose)
        {
            e.Cancel = true;
            if (!closing)
            {
                closing = true;
                closingTimer.Start();
                try { view.CoreWebView2.PostWebMessageAsString("close"); }
                catch (Exception) { BeginInvoke((Action)FinishClose); }
            }
        }
        if (!e.Cancel) WritePlacement();
        base.OnFormClosing(e);
    }
    void FinishClose()
    {
        if (IsDisposed) return;
        closingTimer.Stop();
        allowClose = true;
        Close();
    }
}
