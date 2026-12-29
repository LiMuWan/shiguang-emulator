"""Desktop Symbian sessions. Read only the Qt display owned by the child we launched.

Use physical pixels on every DPI, never the user desktop. No global keyboard input,
debug HTTP listener, desktop screenshots, or copying the Qt frame and menus.
"""

import ctypes as ct
import ctypes.wintypes as w
import struct
import subprocess
import threading
import time

from . import engine

u = ct.WinDLL("user32", use_last_error=True)


def bind(name, ret, *args):
    fn = getattr(u, name)
    fn.restype = ret
    fn.argtypes = args
    return fn


enum = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
pidof = bind("GetWindowThreadProcessId", w.DWORD, w.HWND, ct.POINTER(w.DWORD))
getrect = bind("GetWindowRect", w.BOOL, w.HWND, ct.POINTER(w.RECT))
getname = bind("GetWindowTextW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)
getcls = bind("GetClassNameW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)
setpos = bind(
    "SetWindowPos",
    w.BOOL,
    w.HWND,
    w.HWND,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    w.UINT,
)
post = bind("PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
estyle = bind("GetWindowLongW", ct.c_long, w.HWND, ct.c_int)
style = bind("SetWindowLongW", ct.c_long, w.HWND, ct.c_int, ct.c_long)
visible = bind("IsWindowVisible", w.BOOL, w.HWND)
enumall = bind("EnumWindows", w.BOOL, enum, w.LPARAM)
enumkids = bind("EnumChildWindows", w.BOOL, w.HWND, enum, w.LPARAM)


def owner(h):
    p = w.DWORD()
    pidof(h, ct.byref(p))
    return p.value


def wins(pid, root=None):
    ws = []

    @enum
    def visit(h, _):
        if owner(h) == pid:
            buf = ct.create_unicode_buffer(300)
            getcls(h, buf, 300)
            cls = buf.value
            getname(h, buf, 300)
            r = w.RECT()
            getrect(h, ct.byref(r))
            ws.append(
                (
                    h,
                    cls,
                    buf.value,
                    (r.left, r.top, r.right - r.left, r.bottom - r.top),
                    visible(h),
                )
            )
        return True

    if root:
        enumkids(root, visit, 0)
    else:
        enumall(visit, 0)
    return ws


def shelter(h):
    s = estyle(h, -20)
    flags = 0x08000080
    if (s & flags) != flags or s & 0x40000:
        style(h, -20, (s & ~0x40000) | flags)
    setpos(h, None, -22000, -22000, 0, 0, 0x215)


dpi = bind("SetThreadDpiAwarenessContext", ct.c_void_p, ct.c_void_p)
show = bind("ShowWindow", w.BOOL, w.HWND, ct.c_int)
mapvk = bind("MapVirtualKeyW", w.UINT, w.UINT, w.UINT)
getdc = bind("GetWindowDC", w.HDC, w.HWND)
free_dc = bind("ReleaseDC", ct.c_int, w.HWND, w.HDC)
printwin = bind("PrintWindow", w.BOOL, w.HWND, w.HDC, w.UINT)
g = ct.WinDLL("gdi32", use_last_error=True)


def gfx(name, ret, *args):
    fn = getattr(g, name)
    fn.argtypes = args
    fn.restype = ret
    return fn


memdc = gfx("CreateCompatibleDC", w.HDC, w.HDC)
del_dc = gfx("DeleteDC", w.BOOL, w.HDC)
bitmap = gfx("CreateCompatibleBitmap", w.HANDLE, w.HDC, ct.c_int, ct.c_int)
sel = gfx("SelectObject", w.HANDLE, w.HDC, w.HANDLE)
delete = gfx("DeleteObject", w.BOOL, w.HANDLE)
stretch_mode = gfx("SetStretchBltMode", ct.c_int, w.HDC, ct.c_int)
stretch = gfx(
    "StretchBlt", w.BOOL, w.HDC, *([ct.c_int] * 4), w.HDC, *([ct.c_int] * 4), w.DWORD
)
dib = gfx(
    "CreateDIBSection",
    w.HANDLE,
    w.HDC,
    ct.c_void_p,
    w.UINT,
    ct.POINTER(ct.c_void_p),
    w.HANDLE,
    w.DWORD,
)
flush = gfx("GdiFlush", w.BOOL)
KEYS = {
    "U": 38,
    "D": 40,
    "L": 37,
    "R": 39,
    "LS": 112,
    "RS": 113,
    "OK": 13,
    "CALL": 114,
    "END": 115,
}
KEYS.update({str(n): 48 + n for n in range(10)})
KEYS.update({"*": 106, "#": 111})


def read_lcd(h, width, height, target=(240, 320), client_only=False):
    # Crop the guest surface to its native aspect ratio before downsampling.
    if not (80 <= width <= 4096 and 96 <= height <= 4096):
        return None
    out_w, out_h = target
    ww = min(width, round(height * out_w / out_h))
    hh = min(height, round(width * out_h / out_w))
    size = out_w * out_h * 4
    info = struct.pack("<IiiHHIIiiII", 40, out_w, -out_h, 1, 32, 0, size, 0, 0, 0, 0)
    dc = getdc(h)
    if not dc:
        return None
    src = memdc(dc)
    dst = memdc(dc)
    full = bitmap(dc, width, height)
    bits = ct.c_void_p()
    small = dib(dc, info, 0, ct.byref(bits), None, 0)
    a = b = None
    try:
        if not all((src, dst, full, small, bits.value)):
            return None
        a = sel(src, full)
        b = sel(dst, small)
        if not printwin(h, src, 3 if client_only else 2):
            return None
        # COLORONCOLOR avoids GDI's default bitwise AND on neighboring samples.
        stretch_mode(dst, 3)
        if not stretch(
            dst,
            0,
            0,
            out_w,
            out_h,
            src,
            (width - ww) // 2,
            (height - hh) // 2,
            ww,
            hh,
            0xCC0020,
        ):
            return None
        flush()
        return (
            struct.pack("<2sIHHI", b"BM", 54 + size, 0, 0, 54)
            + info
            + ct.string_at(bits, size)
        )
    finally:
        if a:
            sel(src, a)
        if b:
            sel(dst, b)
        if full:
            delete(full)
        if small:
            delete(small)
        if src:
            del_dc(src)
        if dst:
            del_dc(dst)
        free_dc(h, dc)


class Handset:
    keys = KEYS
    status = "正在启动塞班设备…"

    def __init__(self, pid):
        child = engine._CHILD
        if child is None or child.pid != pid or child.poll() is not None:
            raise RuntimeError("塞班进程已结束")
        self._attach(child)

    def _attach(self, child):
        self.proc = child
        self.stop = threading.Event()
        self.lcd = self.window = None
        self.image = None
        self.error = ""
        self.pressed = set()
        self.thread = threading.Thread(
            target=self._paint, daemon=True, name="PhoneLCD"
        )
        self.thread.start()

    def frame(self):
        return self.image

    def _paint(self):
        previous = dpi(-4)
        try:
            self._loop()
        except (
            OSError,
            RuntimeError,
            ValueError,
            ct.ArgumentError,
            struct.error,
        ) as exc:
            self.error = "接入手机屏幕失败。" + str(exc)
        finally:
            if previous:
                dpi(previous)

    def _loop(self):
        pid = self.proc.pid
        end = time.monotonic() + 18
        seen = set()
        check = 0
        size = None
        phase = 0
        while not self.stop.is_set():
            now = time.monotonic()
            if self.proc.poll() is not None:
                self.error = (
                    "塞班程序已退出。"
                    if self.image and self.proc.returncode == 0
                    else "塞班程序已退出，可能与当前设备或运行库不兼容。"
                )
                return
            if not self.lcd or now >= check:
                check = now + 0.4
                for h, cls, name, rect, v in wins(pid):
                    if (
                        not cls.startswith("Qt")
                        or "QWindow" not in cls
                        or rect[2] < 100
                    ):
                        continue
                    if "OwnDC" in cls:
                        continue
                    if not name.startswith("EKA2L1 ") and not v:
                        continue
                    if not v and not any(
                        "OwnDC" in c for _, c, _, _, _ in wins(pid, h)
                    ):
                        continue
                    if (v and rect[0] > -18000) or h not in seen:
                        shelter(h)
                        seen.add(h)
                    if not name.startswith("EKA2L1") or rect[2] < 236:
                        continue
                    if not v and not wins(pid, h):
                        continue
                    # First show is suppressed in STARTUPINFO. Keep the source off the
                    # virtual desktop and out of the taskbar, including across resizes.
                    if not v and h != self.window:
                        shelter(h)
                        show(h, 4)
                        shelter(h)
                    self.window = h
                    for kid, c, caption, box, vis in wins(pid, h):
                        if (
                            vis
                            and ("OwnDC" in c or caption == "Emulator display")
                            and box[3] >= 96
                        ) and self.lcd != kid:
                            size = None
                            self.lcd = kid
                if self.lcd and (owner(self.lcd) != pid or not visible(self.lcd)):
                    self.lcd = None
            if (
                self.lcd
                and owner(self.lcd) == pid
                and self.window
                and owner(self.window) == pid
            ):
                # Offscreen Qt/WGL retains a stale front buffer when fully occluded.
                # Alternate 2px of unused gutter, keeping the actual LCD at 480x640.
                if size is None:
                    wr = w.RECT()
                    dr = w.RECT()
                    if getrect(self.window, ct.byref(wr)) and getrect(
                        self.lcd, ct.byref(dr)
                    ):
                        dx = (wr.right - wr.left) - (dr.right - dr.left)
                        dy = (wr.bottom - wr.top) - (dr.bottom - dr.top)
                        if 0 <= dx < 270 and 0 <= dy < 450:
                            size = (dx + 500, dy + 640)
                if size:
                    phase ^= 2
                    setpos(
                        self.window,
                        None,
                        -22000,
                        -22000,
                        size[0] + phase,
                        size[1],
                        0x214,
                    )
                    if self.stop.wait(0.017):
                        return
                r = w.RECT()
                if getrect(self.lcd, ct.byref(r)):
                    img = read_lcd(self.lcd, r.right - r.left, r.bottom - r.top)
                    if img:
                        if img != self.image:
                            self.image = img
                        end = now + 12
            if now > end:
                self.error = "没有读到设备画面。请确认固件与应用能够启动。"
                return
            self.stop.wait(
                max(0.003, (0.040 if self.lcd else 0.012) - (time.monotonic() - now))
            )

    def key(self, name, down):
        h = self.lcd
        if not h or self.proc.poll() is not None or owner(h) != self.proc.pid:
            return
        vk = self.keys.get(name)
        if not vk or down == (name in self.pressed):
            return
        if down:
            self.pressed.add(name)
        else:
            self.pressed.discard(name)
        bits = 1 | (mapvk(vk, 0) << 16)
        if vk in (37, 38, 39, 40, 111):
            bits |= 1 << 24
        if not down:
            bits |= 0xC0000000
        post(h, 256 if down else 257, vk, bits)

    def touch(self, x, y, down):
        # Touch coordinates in Qt client pixels. Some S60 keypad games ignore them.
        h = self.lcd
        if not h or self.proc.poll() is not None or owner(h) != self.proc.pid:
            return
        previous = dpi(-4)
        try:
            r = w.RECT()
            if not getrect(h, ct.byref(r)):
                return
            width, height = r.right - r.left, r.bottom - r.top
            scale = min(width / 240, height / 320)
            pos = (int(height * 0.5 + (y - 160) * scale) << 16) | int(
                width * 0.5 + (x - 120) * scale
            )
            if down:
                post(h, 512, 0, pos)
            post(h, 513 if down else 514, int(down), pos)
        finally:
            if previous:
                dpi(previous)

    def close(self):
        self.stop.set()
        for name in tuple(self.pressed):
            self.key(name, False)
        if self.proc.poll() is None:
            for h, c, name, rect, v in wins(self.proc.pid):
                if h == self.window or (c.startswith("Qt") and v):
                    post(h, 16, 0, 0)
            try:
                self.proc.wait(1.65)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                self.proc.wait(2)
        self.thread.join(0.3)
