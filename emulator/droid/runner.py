"""Latest-frame bridge for a single local Android Studio emulator."""

from __future__ import annotations

import contextlib
import json
import queue
import struct
import threading
import time
from pathlib import Path

from .avd import Avd, avds, boot, connect, probe
from .manifest import ApkInfo, inspect_apk, inspect_stream

__all__ = ["AndroidSession", "ApkInfo", "avds", "boot", "inspect_apk", "probe"]

KEYS = {
    "U": 19,
    "D": 20,
    "L": 21,
    "R": 22,
    "OK": 23,
    "LS": 82,
    "RS": 4,
    "CALL": 96,
    "END": 97,
    "*": 17,
    "#": 18,
    **{str(n): 7 + n for n in range(10)},
}


def _dimensions(frame: bytes) -> tuple[int, int]:
    if (
        frame[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
        or frame[-12:] != b"\0\0\0\0IEND\xaeB`\x82"
        or len(frame) < 57
    ):
        raise RuntimeError("AVD 未返回有效的 PNG 画面。")
    width, height = struct.unpack_from(">II", frame, 16)
    if not (0 < width <= 8192 and 0 < height <= 8192):
        raise RuntimeError("AVD 画面尺寸异常。")
    return width, height


class AndroidSession:
    """Never block the web server on screenshot compression, a gesture, or installation.

    A single frame is retained in memory. Touch is single-pointer and committed
    on release. The app, its settings and its data remain inside the chosen AVD.
    """

    def __init__(self, apk: Path, data_dir: Path, width: int, height: int, target: str | None = None):
        self.apk, self.data_dir = Path(apk), Path(data_dir)
        self.width, self.height = max(1, int(width)), max(1, int(height))
        self.error = ""
        self.status = "正在检查 APK"
        self.ready = False
        self._device: Avd | None = None
        self._cleanup: Avd | None = None
        self._closed = False
        self._target = target
        self._info: ApkInfo | None = None
        self._screen = None
        self._frame = b""
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._pending = queue.Queue(maxsize=64)
        self._held = {}
        self._touch = None
        self._worker = threading.Thread(target=self._run, name="K21-Android", daemon=True)
        self._worker.start()

    def _fail(self, exc):
        if not self._stop.is_set():
            if isinstance(exc, (OSError, ConnectionError)):
                self.error = "本机 Android 模拟器连接中断或超时，请确认 AVD 已启动。"
            elif isinstance(exc, (ValueError, RuntimeError)):
                self.error = str(exc)
            else:
                self.error = "Android 模拟器启动失败，请检查 APK 和本机 AVD。"
            self.status = self.error
            self.ready = False
            self._stop.set()

    def _run(self):
        sender = None
        try:
            with self.apk.open("rb") as stream:
                self._info = inspect_stream(stream)
                self.status = "正在连接本机 Android 模拟器"
                self._device = connect(self._stop, self._target)
                if self._stop.is_set():
                    return
                self.status = "正在检查或安装 APK"
                self._device.install(stream, self._info)
            if self._stop.is_set():
                return
            self.status = "正在打开游戏"
            self._device.launch(self._info)
            sender = threading.Thread(target=self._send, name="K21-Android-Input", daemon=True)
            sender.start()
            while not self._stop.is_set():
                start = time.monotonic()
                frame = self._device.capture()
                size = _dimensions(frame)
                with self._lock:
                    if self._stop.is_set():
                        break
                    self._screen, self._frame = size, frame
                    self.status, self.ready = "运行中", True
                self._stop.wait(max(0.0, 1 / 24 - (time.monotonic() - start)))
        except FileNotFoundError:
            self._fail(ValueError("找不到 APK，请重新导入。"))
        except (OSError, RuntimeError, ValueError) as exc:
            self._fail(exc)
        finally:
            self._stop.set()
            self.ready = False
            if sender:
                sender.join(0.1)
            if self._device:
                self._device.close()
            if self._device and self._device.launch_sent and self._info:
                # Re-verify the same transport before stopping only our package.
                cleanup = Avd(self._device.target)
                with self._lock:
                    self._cleanup = cleanup
                    if self._closed:
                        cleanup.close()
                try:
                    with contextlib.suppress(RuntimeError, OSError):
                        if cleanup.verify():
                            cleanup.stop_app(self._info)
                finally:
                    cleanup.close()

    def _send(self):
        # input keyevent is a complete Android tap. Repeat only direction keys
        # during a hold; keep repeats out of the queue so a release cancels them.
        try:
            while not self._stop.is_set():
                try:
                    cmd, when = self._pending.get(timeout=0.025)
                    if time.monotonic() - when > 0.55:
                        continue
                except queue.Empty:
                    cmd = None
                    with self._lock:
                        now = time.monotonic()
                        for code, due in self._held.items():
                            if code in ("U", "D", "L", "R") and now >= due:
                                self._held[code] = now + 0.11
                                cmd = f"keyevent {KEYS[code]}"
                                break
                if cmd and not self._stop.is_set():
                    self._device.input(cmd)
        except (OSError, RuntimeError, ValueError) as exc:
            self._fail(exc)

    def _enqueue(self, command):
        with contextlib.suppress(queue.Full):
            self._pending.put_nowait((command, time.monotonic()))

    def key(self, code: str, down: bool):
        if not self.ready or not isinstance(code, str) or code not in KEYS:
            return
        with self._lock:
            if not down:
                self._held.pop(code, None)
            elif code not in self._held:
                self._held[code] = time.monotonic() + 0.36
                self._enqueue(f"keyevent {KEYS[code]}")

    def touch(self, x: int, y: int, down: bool):
        if not self.ready:
            return
        with self._lock:
            w, h = self._screen
            px = max(0, min(w - 1, int(x) * w // self.width))
            py = max(0, min(h - 1, int(y) * h // self.height))
            now = time.monotonic()
            if down:
                if not self._touch:
                    self._touch = (px, py, now, w, h)
            elif self._touch:
                x0, y0, start, old_w, old_h = self._touch
                self._touch = None
                if (w, h) != (old_w, old_h):
                    return
                elapsed = int((now - start) * 1000)
                if abs(x0 - px) + abs(y0 - py) <= 5 and elapsed < 420:
                    self._enqueue(f"tap {px} {py}")
                else:
                    self._enqueue(f"swipe {x0} {y0} {px} {py} {min(2500, max(60, elapsed))}")

    def cancel_touch(self):
        """Lost pointer capture is not a tap, swipe or long-press."""
        with self._lock:
            self._touch = None

    def frame(self) -> bytes:
        return self._frame if self.ready else b""

    def close(self):
        self._stop.set()
        self.ready = False
        if self._device:
            self._device.close()
        self._worker.join(timeout=1.5)
        with self._lock:
            self._closed = True
            if self._cleanup:
                # Do not allow delayed cleanup to stop the next game session.
                self._cleanup.close()
            self._frame = b""
            self._held.clear()
            self._touch = None
        self.status = "已退出"


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="本机 Android Studio 虚拟机检查")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--boot", metavar="AVD", help="启动名称匹配的已建虚拟机")
    mode.add_argument("--inspect", metavar="APK", type=Path, help="仅检查 APK，不安装")
    args = parser.parse_args()
    try:
        if args.boot:
            boot(args.boot)
            print("已请求启动 AVD，请等待安卓桌面出现。")
        elif args.inspect:
            print(json.dumps(vars(inspect_apk(args.inspect)), ensure_ascii=False, indent=2))
        else:
            print(json.dumps(probe(), ensure_ascii=False, indent=2))
    except (ValueError, RuntimeError) as error:
        parser.exit(1, str(error))
