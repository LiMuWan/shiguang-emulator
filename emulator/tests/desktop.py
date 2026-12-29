"""Integration test for the Windows WebView2 host.

From emulator/ run python -B tests/desktop.py or
python -B tests/desktop.py --exe 拾光模拟器.exe. Add --games to run both cartridges.
This opens a test window and briefly an 8 px non-activating z-order probe.
All game input goes through its isolated CDP session, never the desktop cursor.
"""
import argparse
import contextlib
import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FRAME = 0x00C00000 | 0x00040000  # WS_CAPTION | WS_THICKFRAME
GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WM_CLOSE = 0x0010
MODELS = {'nokia': 340 / 800, 'samsung': 320 / 826, 'moto': 344 / 910,
          'n95': 392 / 920, 'n96': 388 / 948}


def bind(lib, name, result, *params):
    func = getattr(lib, name)
    func.restype, func.argtypes = result, params
    return func


class Window:
    """Find only the new, uniquely titled host. WinForms can replace its HWND."""
    def __init__(self, title):
        self.title = title
        u, g = ct.windll.user32, ct.windll.gdi32
        if hasattr(u, 'SetProcessDpiAwarenessContext'):
            u.SetProcessDpiAwarenessContext(ct.c_void_p(-4))
        self.find = bind(u, 'FindWindowW', wt.HWND, wt.LPCWSTR, wt.LPCWSTR)
        self.rect = bind(u, 'GetWindowRect', wt.BOOL, wt.HWND, ct.POINTER(wt.RECT))
        self.style = bind(u, 'GetWindowLongW', wt.LONG, wt.HWND, ct.c_int)
        self.region = bind(u, 'GetWindowRgn', ct.c_int, wt.HWND, wt.HANDLE)
        self.create = bind(g, 'CreateRectRgn', wt.HANDLE, *([ct.c_int] * 4))
        self.delete = bind(g, 'DeleteObject', wt.BOOL, wt.HANDLE)
        self.inside = bind(g, 'PtInRegion', wt.BOOL, wt.HANDLE, ct.c_int, ct.c_int)
        self.post = bind(u, 'PostMessageW', wt.BOOL, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

    def hwnd(self):
        return self.find(None, self.title)

    def close(self):
        hwnd = self.hwnd()
        if hwnd:
            self.post(hwnd, WM_CLOSE, 0, 0)

    def snapshot(self):
        hwnd, rect = self.hwnd(), wt.RECT()
        if not hwnd or not self.rect(hwnd, ct.byref(rect)):
            return None
        w, h = rect.right - rect.left, rect.bottom - rect.top
        region = self.create(0, 0, 0, 0)
        if not region:
            raise OSError('CreateRectRgn failed')
        try:
            kind = self.region(hwnd, region)
            corners = [(x, y) for x in (1, w - 2) for y in (1, h - 2)]
            cut = bool(kind) and not any(self.inside(region, x, y) for x, y in corners)
            center = not kind or all(self.inside(region, w // 2, int(h * y))
                                     for y in (.05, .25, .5, .85))
            pinned = bool(self.style(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)
            return Bounds(rect.left, rect.top, w, h, self.style(hwnd, GWL_STYLE) & FRAME,
                          kind, cut and center, pinned)
        finally:
            self.delete(region)


@dataclass(frozen=True)
class Bounds:
    x: int
    y: int
    w: int
    h: int
    frame: int
    region: int
    clipped: bool
    pinned: bool = False

    def phone(self, aspect):
        return (self.frame == 0 and self.clipped and self.h > 100
                and abs(self.w / self.h - aspect) < .035)

    def restored(self, old):
        return (self.frame == old.frame and self.region == old.region and self.pinned == old.pinned
                and self.clipped == old.clipped and
                all(abs(getattr(self, k) - getattr(old, k)) <= 2 for k in 'xywh'))


def until(read, accept, description, seconds=15):
    deadline = time.monotonic() + seconds
    while True:
        value = read()
        if value is not None and accept(value):
            return value
        if time.monotonic() > deadline:
            raise AssertionError(f'{description}, last observed {value!r}')
        time.sleep(.05)


@contextlib.contextmanager
def launch(exe, folder):
    root = exe.parent if exe else ROOT
    if not (root / 'desktop/ShiguangWindow.exe').is_file():
        raise FileNotFoundError('Build desktop/ShiguangWindow.exe before the native test')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    title = 'Shiguang test ' + uuid.uuid4().hex
    host = Window(title)
    assert not host.hwnd()
    env = dict(os.environ, SHIGUANG_TEST_TITLE=title,
               WEBVIEW2_USER_DATA_FOLDER=str(folder / 'WebView2'),
               WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=(
                   f'--remote-debugging-address=127.0.0.1 --remote-debugging-port={port}'))
    cmd = [str(exe)] if exe else [sys.executable, '-B', 'server.py']
    proc = subprocess.Popen([*cmd, '--data', str(folder / 'library')], cwd=root,
                            env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        until(host.hwnd, bool, 'Waiting for test-only WinForms title', 90)
        yield host, f'http://127.0.0.1:{port}'
    finally:
        host.close()
        try:
            proc.wait(timeout=7)
        except subprocess.TimeoutExpired:
            # Only this test's own child. Never close windows by the regular app title.
            proc.terminate()
            proc.wait(timeout=5)


def attach(pw, endpoint):
    def listening():
        try:
            with socket.create_connection(('127.0.0.1', urlsplit(endpoint).port), .25):
                return True
        except OSError:
            return False
    until(listening, bool, 'Waiting for private WebView2 CDP port', 60)
    browser = pw.chromium.connect_over_cdp(endpoint, timeout=45000)

    context = browser.contexts[0]
    page = context.pages[0] if context.pages else context.wait_for_event('page', timeout=45000)
    page.wait_for_url(re.compile(r'^http://127[.]0[.]0[.]1:[0-9]+/'), timeout=45000,
                      wait_until='domcontentloaded')
    page.set_default_timeout(30000)
    page.locator('#host .k21-handset').wait_for()
    assert page.evaluate('!!window.chrome?.webview'), 'Expected WebView2, got a regular browser'
    return page


def select_model(page, model):
    # Windows may restore the frame before WebView2 has repainted the picker.
    page.locator('#modelPicker').wait_for(state='visible')
    page.evaluate('new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
    page.locator('#modelPicker').click()
    page.locator(f'[data-device="{model}"]:visible').click()
    page.locator(f'#host [data-model="{model}"]').wait_for()


def check_preference(page, host):
    """Use the real button, wait for persistence, and reopen the temporary library."""
    pin = page.locator('#pin')
    pin.wait_for()
    assert pin.get_attribute('aria-pressed') in ('true', 'false')
    if pin.get_attribute('aria-pressed') == 'true':
        with page.expect_response(lambda r: urlsplit(r.url).path == '/preferences') as result:
            pin.click()
        assert result.value.ok and pin.get_attribute('aria-pressed') == 'false'
    with page.expect_response(lambda r: urlsplit(r.url).path == '/preferences') as result:
        pin.click()
    assert result.value.ok and pin.get_attribute('aria-pressed') == 'true'
    assert not host.snapshot().pinned, 'Pin must never raise the library to topmost'
    page.reload()
    page.locator('#host .k21-handset').wait_for()
    assert pin.get_attribute('aria-pressed') == 'true' and not host.snapshot().pinned


def check_stacking(host, expected):
    """Put an unowned test window at the top of the ordinary window band."""
    u = ct.windll.user32
    create = bind(u, 'CreateWindowExW', wt.HWND, wt.DWORD, wt.LPCWSTR, wt.LPCWSTR,
                  wt.DWORD, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.HWND, wt.HMENU,
                  wt.HINSTANCE, wt.LPVOID)
    place = bind(u, 'SetWindowPos', wt.BOOL, wt.HWND, wt.HWND, *([ct.c_int] * 4), wt.UINT)
    destroy = bind(u, 'DestroyWindow', wt.BOOL, wt.HWND)
    visit = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    enumerate_windows = bind(u, 'EnumWindows', wt.BOOL, visit, wt.LPARAM)
    target, bounds = host.hwnd(), host.snapshot()
    assert target and bounds.pinned == expected
    # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW; WS_POPUP | SS_BLACKRECT. No parent or owner.
    probe = create(0x08000080, 'STATIC', host.title + ' probe', 0x80000004,
                   0, 0, 8, 8, None, None, None, None)
    if not probe:
        raise ct.WinError()
    try:
        # HWND_TOP alone can leave an inactive process behind the foreground
        # app. Demote our own hidden probe from TOPMOST to NOTOPMOST and show
        # without activation. Verify the probe is ordinary before comparing.
        for level,flags in [(-1,0x10),(-2,0x50)]:
            if not place(probe, level, bounds.x + bounds.w // 2, bounds.y + bounds.h // 2, 8, 8, flags):
                raise ct.WinError()
        assert not host.style(probe, GWL_EXSTYLE) & WS_EX_TOPMOST
        order = []

        @visit
        def collect(hwnd, _):
            if hwnd in (target, probe):
                order.append(hwnd)
            return len(order) < 2

        enumerate_windows(collect, 0)
        want = [target, probe] if expected else [probe, target]
        assert order == want, f'Expected pin={expected}, z-order {want}, got {order}'
    finally:
        destroy(probe)


def exercise(page, host):
    def bezel():
        wait_size(page,host)
        box = page.locator('#host .k21-handset').bounding_box()
        return box['x'] + box['width'] * .5, box['y'] + box['height'] * .05

    def tools(visible):
        for selector in ['header', '#modelPicker', '#pin', '#library', '#controls']:
            page.locator(selector).wait_for(state='visible' if visible else 'hidden')

    tools(True)
    check_preference(page, host)
    for model, aspect in MODELS.items():
        select_model(page, model)
        page.wait_for_timeout(500)
        normal = until(host.snapshot, lambda b: b.frame and not b.clipped and not b.pinned,
                       'Framed launcher without topmost')
        assert page.locator('#pin').get_attribute('aria-pressed') == 'true'
        page.locator('[data-id="snake"] .row').click()
        page.locator('#screen canvas').wait_for()
        until(lambda:page.evaluate("active?.live && active.game.id==='snake'"),bool,'snake loaded')
        # The snake can reach the wall during a slow CI wake-up. Check input
        # independently of the current round or the OS visibility state.
        page.keyboard.down('5')
        assert page.evaluate("held.get('keyDigit5')==='5'")
        page.keyboard.up('5')
        sid = page.evaluate('active.sid')
        tools(False)
        phone = until(host.snapshot, lambda b: b.phone(aspect) and b.pinned,
                      f'{model} pinned borderless clipped region')
        assert page.locator('#host [data-key]').count() == 21
        page.keyboard.down('ArrowLeft')
        try:
            assert page.evaluate("active.arcade.keys.has('L') && held.size===1")
        finally:
            page.keyboard.up('ArrowLeft')
        assert page.evaluate('!active.arcade.keys.size && !held.size')

        check_stacking(host, True)
        page.keyboard.press('p')
        until(host.snapshot, lambda b: b.phone(aspect) and not b.pinned, f'{model} P unpin')
        check_stacking(host, False)
        page.keyboard.press('p')
        until(host.snapshot, lambda b: b.phone(aspect) and b.pinned, f'{model} P pin')
        check_stacking(host, True)
        page.mouse.dblclick(*bezel())
        until(host.snapshot, lambda b:b.phone(aspect) and not b.pinned, 'Double click earpiece unpins', 3)
        assert page.locator('#pinNotice').inner_text() == '已取消置顶'
        page.mouse.dblclick(*bezel())
        until(host.snapshot, lambda b:b.phone(aspect) and b.pinned,'Double click earpiece pins', 3)
        assert page.locator('#pinNotice').inner_text() == '已置顶'

        page.mouse.move(*bezel())
        page.mouse.wheel(0, 120)
        small = until(host.snapshot, lambda b: b.phone(aspect) and b.h < phone.h - 2
                      and b.w < phone.w, f'{model} wheel shrink')
        page.mouse.move(*bezel())
        page.mouse.wheel(0, -120)
        big = until(host.snapshot, lambda b: b.phone(aspect) and b.h > small.h + 2
                    and b.w > small.w, f'{model} wheel grow')
        x, y = bezel()
        page.mouse.move(x, y)
        page.mouse.down()
        try:
            # One move: moving the HWND also shifts the WebView's screen origin.
            page.mouse.move(x + 32, y + 12)
        finally:
            page.mouse.up()
        moved = until(host.snapshot, lambda b: b.phone(aspect) and b.x > big.x + 5
                      and b.w == big.w and b.h == big.h, f'{model} drag from {big}')
        assert page.evaluate('active?.arcade && !held.size')
        wait_size(page,host)
        rim = page.locator('#host .bottom-edge').bounding_box()
        x,y = rim['x'] + rim['width']*.5, rim['y'] + rim['height']*.25
        page.mouse.move(x,y)
        page.mouse.down()
        page.mouse.move(x,y-32)
        page.mouse.up()
        until(host.snapshot,lambda b:b.phone(aspect) and b.h < moved.h - 8, 'Bottom rim resize')
        page.keyboard.press('Control+0')
        until(host.snapshot,lambda b:b.phone(aspect) and b.pinned and abs(b.h-phone.h)<=2,'Reset position')
        page.keyboard.press('h')
        tools(True)
        until(host.snapshot, lambda b: b.restored(normal), f'{model} H restore {normal}')
        assert page.locator('#pin').get_attribute('aria-pressed') == 'true'
        page.keyboard.press('h')
        tools(False)
        until(host.snapshot, lambda b: b.phone(aspect) and b.pinned, f'{model} H resume pinned')
        assert page.evaluate('active?.sid') == sid and page.evaluate('!!active?.arcade')
        page.keyboard.press('Escape')
        tools(True)
        until(host.snapshot, lambda b: b.restored(normal), f'{model} Esc restore {normal}')
        assert page.locator('#pin').get_attribute('aria-pressed') == 'true'
        assert page.evaluate('!active && !busy')
        print(f'PASS {model} {phone.w}x{phone.h} -> {small.w}x{small.h} -> {big.w}x{big.h}, '
              f'drag ({moved.x-big.x},{moved.y-big.y}), rim resize, reset, input, pin and z-order, '
              'H, Esc and original bounds')


def wait_size(page,host):
    def size():
        b=host.snapshot()
        if not b or not b.clipped:return False
        w,h=page.evaluate('[innerWidth*devicePixelRatio,innerHeight*devicePixelRatio]')
        return abs(w-b.w)<3 and abs(h-b.h)<3
    until(size,bool,'WebView matches window pixels')


def cartridges(page,host):
    from io import BytesIO
    from PIL import Image
    for model, game in [('n95','lights'),('n96','jlights')]:
        select_model(page, model)
        library_size=page.evaluate('[innerWidth,innerHeight]')
        page.locator('[data-id="'+game+'"] .row').click()
        until(lambda:page.evaluate('!!active?.live'),bool,'game ready',75)
        wait_size(page,host)
        before=until(host.snapshot,lambda b:b.pinned and b.phone(MODELS[model]),'Pinned game')
        sid=page.evaluate('active.sid')
        page.locator('#screen').hover()
        page.mouse.wheel(0,120)
        until(host.snapshot,lambda b:b.h<before.h-5 and b.clipped,'Wheel over game')
        wait_size(page,host)
        page.keyboard.press('1')
        page.locator('#host [data-key="5"]').click()
        page.keyboard.press('8')
        page.wait_for_timeout(400)
        def solved():
            # In both versions 1, 5, 8 lights every square. Inspect the
            # rendered LCD after zooming, including a mouse click on key 5.
            with Image.open(BytesIO(page.locator('#screen').screenshot())) as img:
                samples=[(22,55),(94,125)] if game=='lights' else [(38,84),(101,148)]
                return all(img.getpixel((round(x*img.width/240),round(y*img.height/320)))[0]>200
                           for x,y in samples)
        until(solved,bool,'Visible solved puzzle')
        if game=='lights':
            guest=page.frame_locator('#screen iframe').locator('body')
            guest.evaluate("()=>{window.testMarker=123}")
        page.keyboard.press('h')
        page.locator('#library').wait_for()
        until(host.snapshot, lambda b: b.frame and not b.clipped and not b.pinned, 'Restored tools')
        page.keyboard.press('h')
        wait_size(page,host)
        until(host.snapshot,lambda b:b.pinned and b.phone(MODELS[model]),'Resume pinned game')
        assert page.evaluate('active.sid')==sid
        if game=='lights':assert guest.evaluate('()=>window.testMarker')==123
        else:assert page.evaluate("document.querySelector('#stream').width") == 240
        page.keyboard.press('Equal')
        until(host.snapshot, lambda b: b.h>before.h*.95,'Keyboard zoom')
        wait_size(page,host)
        page.locator('#host [data-key="END"]').click()
        until(host.snapshot,lambda b:b.frame and not b.clipped and not b.pinned,'Red key returns to library')
        until(lambda:page.evaluate('[innerWidth,innerHeight]'),lambda size:size==library_size,
              'WebView matches restored library')
        assert page.evaluate('!active && !busy')
        print('PASS',model,game,'wheel on LCD, keypad after resize, H preserves session, +, red key')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path)
    parser.add_argument('--games',action='store_true',help='Also run prepared Java and MRP examples')
    args = parser.parse_args()
    errors = []
    with tempfile.TemporaryDirectory(prefix='shiguang-desktop-', ignore_cleanup_errors=True) as folder:
        with launch(args.exe.resolve() if args.exe else None, Path(folder)) as (host, endpoint):
            with sync_playwright() as pw:
                page = attach(pw, endpoint)
                page.on('pageerror', lambda e: errors.append(str(e)))
                exercise(page, host)
                if args.games:cartridges(page,host)
                assert not errors, errors


if __name__ == '__main__':
    main()
