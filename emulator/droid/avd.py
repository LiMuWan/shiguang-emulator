"""Android Studio AVD discovery and localhost ADB smart-socket client.

Each exec connection selects a specific emulator serial and verifies its
transport ID. Never use ADB's default device, USB mode, or a remote server.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import shlex
import socket
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .manifest import ApkInfo

_LOCAL = "127.0.0.1"
_PORT = 5037
_SERIAL = re.compile(r"emulator-([0-9]{4})")
_AVD_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,119}")
_BOOT_LOCK = threading.Lock()
_boot_started = 0.0
_boot_process = None


def _sdk() -> Path | None:
    home = Path.home()
    roots = [Path(os.environ[var]) for var in ("ANDROID_HOME", "ANDROID_SDK_ROOT") if os.getenv(var)]
    roots.extend(
        [
            Path(os.getenv("LOCALAPPDATA", home / "AppData/Local")) / "Android/Sdk",
            home / "Android/Sdk",
            home / "Library/Android/sdk",
        ]
    )
    for root in roots:
        if root.is_absolute() and _tool(root, "emulator").is_file() and _tool(root, "adb").is_file():
            return root
    return None


def _tool(root: Path, name: str) -> Path:
    directory = "platform-tools" if name == "adb" else "emulator"
    return root / directory / (name + (".exe" if os.name == "nt" else ""))


def avds() -> list[str]:
    user = Path(
        os.getenv("ANDROID_EMULATOR_HOME") or os.getenv("ANDROID_USER_HOME") or Path.home() / ".android"
    )
    directory = Path(os.getenv("ANDROID_AVD_HOME") or user / "avd")
    if not directory.is_absolute():
        return []
    try:
        return sorted(
            f.stem
            for f in directory.glob("*.ini")
            if f.is_file() and _AVD_NAME.fullmatch(f.stem) and ".." not in f.stem
        )
    except OSError:
        return []


def _exact(sock, count: int) -> bytes:
    data = bytearray()
    while len(data) < count:
        block = sock.recv(count - len(data))
        if not block:
            raise ConnectionError("模拟器连接提前关闭。")
        data.extend(block)
    return bytes(data)


def _message(sock) -> bytes:
    size = _exact(sock, 4)
    if not re.fullmatch(rb"[0-9A-Fa-f]{4}", size):
        raise ConnectionError("本机 ADB 服务返回格式错误。")
    return _exact(sock, int(size, 16))


def _request(sock, service: str) -> None:
    data = service.encode("ascii")
    sock.sendall(f"{len(data):04x}".encode("ascii") + data)
    status = _exact(sock, 4)
    if status != b"OKAY":
        if status == b"FAIL":
            _message(sock)
        raise ConnectionError("模拟器连接失效，请确认本机的 Android SDK Platform-Tools 已更新。")


def _console_ok(port: int) -> bool:
    # Verify the local emulator console banner, no console tokens or commands.
    try:
        with socket.create_connection((_LOCAL, port), timeout=0.45) as sock:
            return _exact(sock, 16) == b"Android Console:"
    except OSError:
        return False


@dataclass(frozen=True)
class Target:
    serial: str
    transport: int

    @property
    def binding(self) -> str:
        return f"{self.serial}:{self.transport}"

    def __post_init__(self):
        match = _SERIAL.fullmatch(self.serial)
        if (
            not match
            or not (5554 <= int(match[1]) <= 5682)
            or int(match[1]) % 2
            or not 0 < self.transport < 2**64
        ):
            raise ValueError("仅支持本机 Android Studio 虚拟设备。")


def _devices() -> list[Target]:
    try:
        with socket.create_connection((_LOCAL, _PORT), timeout=0.65) as sock:
            _request(sock, "host:devices-l")
            rows = _message(sock).decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    candidates = []
    seen = set()
    duplicated = set()
    for row in rows:
        parts = row.split()
        if len(parts) < 2 or not _SERIAL.fullmatch(parts[0]):
            continue
        if parts[0] in seen:
            duplicated.add(parts[0])
        seen.add(parts[0])
        if parts[1] != "device" or any(p.startswith("usb:") for p in parts[2:]):
            continue
        ids = [p[13:] for p in parts if re.fullmatch(r"transport_id:[0-9]{1,20}", p)]
        if len(ids) != 1:
            continue
        try:
            candidates.append(Target(parts[0], int(ids[0])))
        except ValueError:
            continue
    return [t for t in candidates if t.serial not in duplicated and _console_ok(int(t.serial[9:]))]


class Avd:
    """An identified transport. A stopped session cannot issue further commands."""

    def __init__(self, target: Target):
        self.target = target
        self.launch_sent = False
        self._lock = threading.Lock()
        self._sockets = set()
        self._closed = False
        self._verified = False

    @contextlib.contextmanager
    def _open(self, command: str, timeout: float):
        with socket.create_connection((_LOCAL, _PORT), timeout=0.9) as sock:
            with self._lock:
                if self._closed:
                    raise ConnectionAbortedError("会话已结束。")
                self._sockets.add(sock)
            try:
                sock.settimeout(timeout)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                _request(sock, "host:tport:serial:" + self.target.serial)
                if int.from_bytes(_exact(sock, 8), "little") != self.target.transport:
                    raise ConnectionError("模拟器连接已更换。请重新打开游戏。")
                _request(sock, "exec:" + command)
                yield sock
            finally:
                with self._lock:
                    self._sockets.discard(sock)

    def close(self):
        with self._lock:
            self._closed = True
            for sock in self._sockets:
                with contextlib.suppress(OSError):
                    sock.shutdown(socket.SHUT_RDWR)

    @staticmethod
    def _all(sock, limit) -> bytes:
        result = bytearray()
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                return bytes(result)
            if len(result) + len(chunk) > limit:
                raise ConnectionError("模拟器返回数据过大。")
            result.extend(chunk)

    def verify(self) -> bool:
        # No write/input/capture command before checking the console and guest.
        if not _console_ok(int(self.target.serial[9:])):
            raise ConnectionError("未找到本机 AVD 控制台。")
        with self._open("getprop", 2) as sock:
            props = self._all(sock, 512 * 1024).decode("utf-8", "replace")
        values = dict(re.findall(r"^\[([^\]]+)\]: \[([^\]\r\n]*)\]", props, re.MULTILINE))
        if values.get("sys.boot_completed") != "1":
            return False
        if (values.get("ro.kernel.qemu") != "1" and values.get("ro.boot.qemu") != "1") or (
            values.get("ro.hardware") not in {"goldfish", "ranchu", "ranchu64"}
        ):
            raise RuntimeError("设备未通过本机 Android Studio AVD 核验，已拒绝操作。")
        self._verified = True
        return True

    def _exec(self, cmd: str, timeout=3, limit=65536) -> bytes:
        if not self._verified:
            raise RuntimeError("模拟器未完成核验。")
        with self._open(cmd, timeout) as sock:
            return self._all(sock, limit)

    def _present(self, apk, info):
        result = self._exec("cmd package path --user current " + info.package).decode("utf-8", "replace")
        paths = [p[8:] for p in result.splitlines() if p.startswith("package:")]
        if not paths:
            return False
        # Reuse an equal package. Never overwrite or uninstall a different one.
        if len(paths) == 1 and re.fullmatch(r"/data/app/[a-zA-Z0-9._/=+~-]+/base\.apk", paths[0]):
            apk.seek(0)
            digest = hashlib.file_digest(apk, "sha256").hexdigest()
            got = self._exec("sha256sum " + shlex.quote(paths[0]), timeout=25).split()
            if got and got[0] == digest.encode("ascii"):
                return True
        raise RuntimeError("此 AVD 已有同名应用，文件不同或无法核对。请使用另一台空白 AVD。")

    def install(self, apk, info: ApkInfo):
        if not self._verified:
            raise RuntimeError("模拟器未完成核验。")
        if self._present(apk, info):
            return
        size = apk.seek(0, os.SEEK_END)
        apk.seek(0)
        with self._open(f"cmd package install -R -t --user current -S {size}", 60) as sock:
            left = size
            while left:
                chunk = apk.read(min(left, 256 * 1024))
                if not chunk:
                    raise RuntimeError("APK 文件已变动，请再次导入。")
                sock.sendall(chunk)
                left -= len(chunk)
            result = self._all(sock, 65536)
        if not result.strip().startswith(b"Success"):
            failure = re.search(rb"INSTALL_[A-Z_]{3,96}", result)
            code = failure[0].decode("ascii") if failure else ""
            hint = {
                "INSTALL_FAILED_NO_MATCHING_ABIS": "本机架构不兼容，请换支持该游戏 ABI 的镜像。",
                "INSTALL_FAILED_OLDER_SDK": "请换较新版本的系统镜像。",
                "INSTALL_FAILED_DEPRECATED_SDK_VERSION": "虚拟机系统拒绝旧游戏，请使用兼容的旧版测试镜像。",
                "INSTALL_FAILED_MISSING_SPLIT": "请提供完整单文件 APK。",
                "INSTALL_FAILED_ALREADY_EXISTS": "同名应用已存在，未覆盖。",
                "INSTALL_FAILED_INSUFFICIENT_STORAGE": "虚拟机可用空间不足。",
            }.get(code, "检查签名、分包及系统版本。")
            raise RuntimeError(f"AVD 安装失败 {code}。{hint}")

    def launch(self, info: ApkInfo):
        target = shlex.quote(info.package + "/" + info.activity)
        cmd = (
            "am start -W --user current -a android.intent.action.MAIN "
            " -c android.intent.category.LAUNCHER -n " + target
        )
        if not self._verified:
            raise RuntimeError("模拟器未完成核验。")
        with self._open(cmd, timeout=20) as sock:
            # am start may already have taken effect while -W is waiting.
            # Closing the window at this point must still stop this package.
            self.launch_sent = True
            result = self._all(sock, 65536)
        if b"Status: ok" not in result or b"Error:" in result:
            raise RuntimeError("模拟器未成功打开 APK 入口，请检查虚拟机是否已解锁。")

    def capture(self):
        return self._exec("screencap -p", timeout=5, limit=24 * 1024**2)

    def input(self, args):
        if not re.fullmatch(r"(?:keyevent|tap|swipe)(?: [0-9]{1,5}){1,5}", args):
            raise ValueError("按键或坐标无效。")
        self._exec("input " + args, timeout=7)

    def stop_app(self, info: ApkInfo):
        self._exec("am force-stop --user current " + info.package, timeout=1)


def _pick() -> Target | None:
    targets = _devices()
    serial = os.getenv("K21_AVD_SERIAL")
    if serial:
        targets = [t for t in targets if t.serial == serial]
    if len(targets) > 1:
        raise RuntimeError("有多个 Android 模拟器，请只保留专用游戏 AVD，或设置 K21_AVD_SERIAL。")
    return targets[0] if targets else None


def booting() -> bool:
    return (
        _boot_started > 0
        and time.monotonic() - _boot_started < 150
        and (_boot_process is not None and _boot_process.poll() is None)
    )


def _message_no_avd(sdk, names):
    if booting():
        return "正在打开本机 AVD，首次冷启动可能需要几分钟。"
    if not sdk:
        return "未检测到 Android Studio 模拟器。请先安装 Android Emulator 和 Platform-Tools，并启动一台专用游戏 AVD。"
    if not names:
        return "请在 Android Studio 的设备管理器中创建并启动专用游戏 AVD。"
    return "请先启动一台专用 Android 虚拟设备，等待桌面显示后再试。"


def probe() -> dict:
    names, sdk = avds(), bool(_sdk())
    targets = _devices()
    serial = os.getenv("K21_AVD_SERIAL")
    if serial:
        targets = [t for t in targets if t.serial == serial]
    ready = False
    message = _message_no_avd(sdk, names)
    if len(targets) == 1:
        device = Avd(targets[0])
        try:
            ready = device.verify()
            message = f"{targets[0].serial} 已就绪" if ready else "AVD 正在开机，请等待桌面显示。"
        except (OSError, RuntimeError) as exc:
            message = str(exc) if isinstance(exc, RuntimeError) else "本机 AVD 暂未就绪。"
        finally:
            device.close()
    elif len(targets) > 1:
        message = "请只保留一台专用游戏 AVD，或设置 K21_AVD_SERIAL。"
    elif serial:
        message = "没有找到指定的 K21_AVD_SERIAL，未选择其他设备。"
    return {
        "ready": ready,
        "sdk": sdk,
        "avds": names,
        "running": [t.serial for t in targets],
        "message": message,
        "target": targets[0].binding if ready else None,
    }


def boot(name: str) -> None:
    """User-initiated launch only. No licensing, SDK download, or device creation."""
    global _boot_process, _boot_started
    with _BOOT_LOCK:
        sdk = _sdk()
        if not sdk:
            raise RuntimeError("找不到本机 Android SDK 的 Emulator 和 Platform-Tools。")
        if not isinstance(name, str) or name not in avds():
            raise RuntimeError("请从列表选择已建的 Android 虚拟设备。")
        if _devices() or booting():
            raise RuntimeError("已有模拟器正在运行或开机，请等待或先退出原来的模拟器。")
        env = os.environ.copy()
        for key in (
            "ANDROID_SERIAL",
            "ADB_SERVER_SOCKET",
            "ANDROID_ADB_SERVER_ADDRESS",
            "ANDROID_ADB_SERVER_PORT",
        ):
            env.pop(key, None)
        env["ANDROID_HOME"] = str(sdk)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        opts = {
            "cwd": sdk,
            "env": env,
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "creationflags": flags,
        }
        try:
            subprocess.run([_tool(sdk, "adb"), "start-server"], **opts, check=True, timeout=12)
            _boot_process = subprocess.Popen(
                [_tool(sdk, "emulator"), "-avd", name, "-read-only", "-no-snapshot", "-no-boot-anim"],
                **opts,
            )
            _boot_started = time.monotonic()
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError(
                "启动失败，请在 Android Studio 的设备管理器中检查镜像和虚拟化设置。"
            ) from exc


def connect(stopped: threading.Event, expected: str | None = None) -> Avd:
    until = time.monotonic() + 150
    while not stopped.is_set():
        target = _pick()
        if expected is not None and (target is None or target.binding != expected):
            raise RuntimeError("确认安装后虚拟设备发生了变化，请重新检测并确认。")
        if target is None and not booting():
            raise RuntimeError(_message_no_avd(bool(_sdk()), avds()))
        if target is not None:
            device = Avd(target)
            if device.verify():
                return device
            device.close()
        if time.monotonic() >= until:
            raise RuntimeError("等待 AVD 开机超时，请在虚拟机显示桌面后重试。")
        stopped.wait(0.8)
    raise ConnectionAbortedError("会话已结束。")
