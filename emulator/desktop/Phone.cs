using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;

sealed partial class ShiguangWindow
{
    // Regions are actual native hit regions. Even the desktop under rounded corners is clickable.
    [DllImport("gdi32.dll")] static extern IntPtr CreatePolygonRgn(Point[] points, int count, int mode);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
    [DllImport("user32.dll")] static extern int SetWindowRgn(IntPtr hwnd, IntPtr region, bool redraw);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr hwnd, IntPtr after, int x, int y, int width, int height, uint flags);

    enum Mode { Library, Phone, Full }
    Mode mode;
    Rectangle library, phone, startBounds;
    bool maximized;
    Command outline;
    Point startPoint;
    string gesture;

    static int Round(double n) { return (int)Math.Round(n); }
    static int Limit(int value, int low, int high) { return Math.Min(Math.Max(low, value),high); }
    static Point Center(Rectangle r) { return new Point(r.Left + r.Width/2, r.Top + r.Height/2); }
    static int InitialHeight(Rectangle area) { return Round(area.Height * .84); }
    int PhoneWidth(int h) { return Round((double)outline.width*h/outline.height); }
    int FitHeight(int h, Rectangle area)
    {
        int max = Math.Min(area.Height, area.Width * outline.height / outline.width);
        return Limit(h, 260, max);
    }

    string PlacementFile { get { return Path.Combine(data,"phone-window.txt"); } }
    void ReadPlacement()
    {
        try
        {
            if (!File.Exists(PlacementFile)) return;
            var v = File.ReadAllText(PlacementFile).Split(',');
            int x,y,w,h;
            if (v.Length==4 && int.TryParse(v[0],out x) && int.TryParse(v[1],out y) &&
                int.TryParse(v[2],out w) && int.TryParse(v[3],out h) &&
                x>-100000 && x<100000 && y>-100000 && y<100000 && w>0 && w<16000 && h>0 && h<32000)
                phone = new Rectangle(x,y,w,h);
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }
    void WritePlacement()
    {
        if (phone.IsEmpty) return;
        try { File.WriteAllText(PlacementFile,string.Join(",",phone.X,phone.Y,phone.Width,phone.Height)); }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    void ChangeMode(Mode next)
    {
        if (mode == next) return;
        gesture = null;
        Rectangle area = Screen.FromRectangle(Bounds).Bounds;
        if (mode == Mode.Library)
        {
            maximized = WindowState == FormWindowState.Maximized;
            library = maximized ? RestoreBounds : Bounds;
            WindowState = FormWindowState.Normal;
            FormBorderStyle = FormBorderStyle.None;
        }
        else if (mode == Mode.Phone)
        {
            TopMost = false;
            WritePlacement();
            SetWindowRgn(Handle, IntPtr.Zero, true);
        }
        mode = next;
        if (next == Mode.Library)
        {
            FormBorderStyle = FormBorderStyle.Sizable;
            Bounds = library;
            if (maximized) WindowState = FormWindowState.Maximized;
        }
        else if (next == Mode.Full) Bounds = area;
        view.Focus();
    }

    void FitAt(Point center, int height, Rectangle area)
    {
        int h = FitHeight(height,area), w = PhoneWidth(h);
        Place(new Rectangle(center.X-w/2, center.Y-h/2, w, h),area);
    }
    void Place(Rectangle r, Rectangle area)
    {
        r.X = Limit(r.X, area.Left, area.Right-r.Width);
        r.Y = Limit(r.Y, area.Top, area.Bottom-r.Height);
        bool reshape = Bounds.Size != r.Size || outline != lastShape;
        phone = r;
        Bounds = r;
        if (reshape) ClipPhone();
    }

    Command lastShape;
    void ClipPhone()
    {
        // SVG preserveAspectRatio defaults to xMidYMid meet. Use the actual physical client pixels.
        double k = Math.Min((double)ClientSize.Width / outline.width, (double)ClientSize.Height / outline.height);
        double dx = (ClientSize.Width - k*outline.width)/2, dy = (ClientSize.Height - k*outline.height)/2;
        var polygon = Array.ConvertAll(outline.points, p => new Point(Round(dx + p[0]*k),Round(dy + p[1]*k)));
        IntPtr shape = CreatePolygonRgn(polygon, polygon.Length, 2);
        if (shape == IntPtr.Zero) throw new InvalidOperationException("Cannot create handset outline");
        if (SetWindowRgn(Handle, shape, true) == 0)
        {
            DeleteObject(shape);
            throw new InvalidOperationException("Cannot clip handset");
        }
        // Windows owns the region on success, including when we later replace it.
        lastShape = outline;
    }

    void EnterPhone(Command c)
    {
        if (c.width<100 || c.width>500 || c.height<500 || c.height>1200 ||
            c.points==null || c.points.Length<8 || c.points.Length>2048 ||
            Array.Exists(c.points,p=>p==null || p.Length!=2 ||
                         !(p[0]>=0 && p[0]<=c.width && p[1]>=0 && p[1]<=c.height))) return;
        outline=c;
        Rectangle source = phone.IsEmpty ? Bounds : phone;
        Rectangle area = Screen.FromRectangle(source).WorkingArea;
        Point center = area.Contains(Center(source)) ? Center(source) : Center(area);
        ChangeMode(Mode.Phone);
        FitAt(center, phone.IsEmpty ? InitialHeight(area) : phone.Height, area);
        TopMost = c.pinned;
        // The initial frame removal and WebView resize can leave a background
        // launcher below normal windows despite WS_EX_TOPMOST. Reassert its
        // band once after the layout messages settle, without taking focus.
        if (c.pinned) BeginInvoke((Action)(() => {
            if (mode == Mode.Phone && TopMost && !closing)
                SetWindowPos(Handle, new IntPtr(-1), 0, 0, 0, 0, 0x0013); // no move, size or activation
        }));
    }

    void Apply(Command c)
    {
        if (c.type=="phone") { EnterPhone(c); return; }
        if (c.type=="window") { ChangeMode(Mode.Library); return; }
        if (c.type=="full") { ChangeMode(Mode.Full); return; }
        if (mode!=Mode.Phone || WindowState==FormWindowState.Minimized) return;
        Rectangle area = Screen.FromRectangle(phone).WorkingArea;
        switch(c.type)
        {
            case "pin":
                TopMost = c.pinned;
                break;
            case "zoom":
                if (gesture!=null || !(c.scale>=.5 && c.scale<=2)) break;
                double ax=Math.Max(0,Math.Min(c.x,1)), ay=Math.Max(0,Math.Min(c.y,1));
                int h=FitHeight(Round(phone.Height*c.scale),area), w=PhoneWidth(h);
                Place(new Rectangle(phone.X+Round((phone.Width-w)*ax),
                                    phone.Y+Round((phone.Height-h)*ay),w,h),area);
                break;
            case "center":
                FitAt(Center(area),InitialHeight(area),area);
                break;
            case "drag":
            case "resize":
                startBounds=phone;
                startPoint=new Point(Round(c.x),Round(c.y));
                gesture=c.type;
                break;
            case "move":
                if (gesture==null) break;
                int dx=Round(c.x)-startPoint.X, dy=Round(c.y)-startPoint.Y;
                if (gesture=="resize")
                {
                    int nh=FitHeight(startBounds.Height+dy,area), nw=PhoneWidth(nh);
                    Place(new Rectangle(Center(startBounds).X-nw/2,startBounds.Y,nw,nh),area);
                }
                else
                {
                    // Do not clamp mid-drag: adjacent monitors can have a gap or different DPIs.
                    Rectangle r=startBounds;
                    r.Offset(dx,dy);
                    phone=r;
                    Location=r.Location;
                }
                break;
            case "end":
                if (gesture==null) break;
                gesture=null;
                FitAt(Center(phone),phone.Height,area);
                WritePlacement();
                break;
        }
    }
}
