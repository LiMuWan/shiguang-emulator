"""Offline self-tests. Local mock protocol server only. No SDK or AVD required.

From emulator/: python -m droid.check
"""

from __future__ import annotations

import hashlib
import io
import os
import socketserver
import struct
import tempfile
import threading
import time
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest.mock import patch

from . import avd, runner
from .manifest import inspect_stream

APK = Path(__file__).resolve().parents[1] / "games/K21-debug.apk"
AVD = "emulator-5554 device product:sdk_gphone64_x86_64 device:emu64xa transport_id:41\n"
USB = "R58EXAMPLE device usb:1-1 product:phone transport_id:33\n"
GUEST = b"[ro.boot.qemu]: [1]\n[ro.hardware]: [ranchu]\n[sys.boot_completed]: [1]\n"


def _png(w, h):
    def part(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    return b"".join(
        (
            b"\x89PNG\r\n\x1a\n",
            part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)),
            part(b"IDAT", zlib.compress(b"\x00" * (1 + w * 3) * h)),
            part(b"IEND", b""),
        )
    )


def _apk(manifest):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        z.writestr("AndroidManifest.xml", manifest)
        z.writestr("lib/x86_64/libexample.so", b"")
    return stream


class ApkTests(unittest.TestCase):
    def test_real_k21_apk(self):
        info = runner.inspect_apk(APK)
        self.assertEqual(
            (info.package, info.activity, info.min_sdk, info.abis),
            ("cn.shiguang.k21", "cn.shiguang.k21.Home", 26, ()),
        )

    def test_malformed_inputs(self):
        for stream in [io.BytesIO(b"HTML"), _apk(b"<manifest/>"), _apk(b"\0" * (4 * 1024**2 + 1))]:
            with self.assertRaises(ValueError):
                inspect_stream(stream)

    def test_abi_and_hostile_manifest(self):
        with zipfile.ZipFile(APK) as z:
            data = z.read("AndroidManifest.xml")
        self.assertEqual(inspect_stream(_apk(data)).abis, ("x86_64",))
        for before, after in [
            ("cn.shiguang.k21", "cn.shiguang.k2;"),
            ("Home", "Hom;"),
            ("LAUNCHER", "LAUNCHE_"),
        ]:
            modified = data
            for enc in ("utf-8", "utf-16-le"):
                modified = modified.replace(before.encode(enc), after.encode(enc))
            self.assertNotEqual(modified, data)
            with self.assertRaises(ValueError):
                inspect_stream(_apk(modified))


class FakeBridge(socketserver.BaseRequestHandler):
    def handle(self):
        sock = self.request
        sock.settimeout(3)
        model = self.server

        def read():
            count = int(avd._exact(sock, 4), 16)
            command = avd._exact(sock, count).decode("ascii")
            model.commands.append(command)
            return command

        try:
            request = read()
            if request == "host:devices-l":
                data = model.rows.encode()
                sock.sendall(b"OKAY" + f"{len(data):04x}".encode() + data)
                return
            if request != "host:tport:serial:emulator-5554":
                model.bad.append(request)
                return
            sock.sendall(b"OKAY" + struct.pack("<Q", model.transport))
            command = read()
            sock.sendall(b"OKAY")
            if command == "exec:getprop":
                sock.sendall(model.guest)
            elif command == "exec:cmd package path --user current cn.shiguang.k21":
                if model.existing:
                    sock.sendall(b"package:/data/app/~~example/cn.shiguang.k21-abcdef==/base.apk\n")
            elif command == "exec:sha256sum '/data/app/~~example/cn.shiguang.k21-abcdef==/base.apk'":
                sock.sendall(model.existing + b"  base.apk\n")
            elif command.startswith("exec:cmd package install -R -t --user current -S "):
                model.uploaded = avd._exact(sock, int(command.split()[-1]))
                sock.sendall(model.install)
            elif command.startswith("exec:am start -W ") and command.endswith(
                " -n cn.shiguang.k21/cn.shiguang.k21.Home"
            ):
                model.launch_received.set()
                if model.wait_at_launch:
                    sock.recv(1)
                    return
                sock.sendall(b"Status: ok\n")
            elif command == "exec:screencap -p":
                sock.sendall(model.png)
            elif (
                command.startswith("exec:input ")
                or command == "exec:am force-stop --user current cn.shiguang.k21"
            ):
                return
            else:
                model.bad.append(command)
        except (ConnectionError, TimeoutError):
            pass


class BridgeTests(unittest.TestCase):
    def setUp(self):
        bridge = socketserver.ThreadingTCPServer(("127.0.0.1", 0), FakeBridge)
        bridge.daemon_threads = True
        bridge.commands, bridge.bad = [], []
        bridge.guest, bridge.rows = GUEST, AVD + USB
        bridge.transport = 41
        bridge.uploaded, bridge.existing = None, None
        bridge.install = b"Success\n"
        bridge.launch_received = threading.Event()
        bridge.wait_at_launch = False
        bridge.png = _png(240, 320)
        self.bridge = bridge
        self.addCleanup(bridge.server_close)
        thread = threading.Thread(target=bridge.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(bridge.shutdown)
        self.enterContext(patch.dict(os.environ, {"K21_AVD_SERIAL": ""}))
        self.enterContext(patch.object(avd, "_PORT", bridge.server_address[1]))
        self.enterContext(patch.object(avd, "_console_ok", return_value=True))
        self.enterContext(patch.object(avd, "_sdk", return_value=None))
        self.enterContext(patch.object(avd, "avds", return_value=[]))

    def wait_for(self, ready):
        end = time.monotonic() + 3
        while not ready() and time.monotonic() < end:
            time.sleep(0.01)
        self.assertTrue(ready(), self.bridge.commands[-8:])
        self.assertFalse(self.bridge.bad)

    def session(self, target=None):
        session = runner.AndroidSession(APK, APK.parent, 480, 640, target=target)
        self.addCleanup(session.close)
        self.wait_for(lambda: bool(session.ready or session.error))
        return session

    def test_no_avd_no_usb_target(self):
        self.bridge.rows = USB + (
            "10.10.2.1:5555 device transport_id:90\n"
            "emulator-5556 device usb:2-3 transport_id:12\n"
            "emulator-5555 device transport_id:21\n"
            "emulator-5554 offline transport_id:41\n"
            "emulator-6554 device transport_id:98\n"
        )
        self.assertFalse(runner.probe()["ready"])
        session = self.session()
        self.assertTrue(session.error)
        self.assertEqual(session.frame(), b"")
        self.assertEqual(set(self.bridge.commands), {"host:devices-l"})

    def test_multiple_and_duplicate_avds(self):
        self.bridge.rows = AVD + AVD.replace("5554", "5556")
        self.assertIn("多个", self.session().error)
        self.bridge.rows = AVD + AVD
        self.assertFalse(runner.probe()["ready"])
        self.assertEqual(set(self.bridge.commands), {"host:devices-l"})

    def test_missing_console(self):
        with patch.object(avd, "_console_ok", return_value=False):
            self.assertFalse(self.session().ready)
        self.assertEqual(set(self.bridge.commands), {"host:devices-l"})

    def test_reject_mismatched_transport(self):
        self.bridge.transport = 87
        self.assertTrue(self.session().error)
        self.assertFalse(any(s.startswith("exec:") for s in self.bridge.commands))

    def test_refuse_non_avd_guest(self):
        self.bridge.guest = b"[ro.hardware]: [real]\n[sys.boot_completed]: [1]\n"
        self.assertTrue(self.session().error)
        self.assertEqual([s for s in self.bridge.commands if s.startswith("exec:")], ["exec:getprop"])

    def test_install_launch_capture_input_and_exit(self):
        state = runner.probe()
        self.assertTrue(state["ready"])
        self.assertEqual(state["target"], "emulator-5554:41")
        session = self.session(state["target"])
        self.assertTrue(session.ready, session.error)
        self.assertEqual(self.bridge.uploaded, APK.read_bytes())
        self.assertEqual(session.frame(), self.bridge.png)
        session.key(";bad", True)
        session.key("U", True)
        session.key("U", True)
        session.key("U", False)
        session.key("5", True)
        session.key("5", False)
        session.touch(240, 320, True)
        session.touch(240, 320, False)
        session.touch(-1, 8, True)
        session.touch(100, 60, True)
        session.touch(500, 5000, False)
        self.wait_for(
            lambda: any(s.startswith("exec:input swipe 0 4 239 319 ") for s in self.bridge.commands)
        )
        session.close()
        self.assertIn("exec:input tap 120 160", self.bridge.commands)
        self.assertEqual(self.bridge.commands.count("exec:input keyevent 19"), 1)
        self.assertIn("exec:input keyevent 12", self.bridge.commands)
        self.assertIn("exec:am force-stop --user current cn.shiguang.k21", self.bridge.commands)
        self.assertFalse(session._worker.is_alive())
        self.assertEqual(session.frame(), b"")

    def test_confirmation_target_replaced(self):
        state = runner.probe()
        self.bridge.transport = 52
        self.bridge.rows = AVD.replace("transport_id:41", "transport_id:52")
        self.assertIn("发生了变化", self.session(state["target"]).error)
        self.assertIsNone(self.bridge.uploaded)
        self.assertFalse(any(cmd.startswith("exec:cmd package") for cmd in self.bridge.commands))

    def test_selected_avd_in_confirmation(self):
        self.bridge.rows += AVD.replace("5554", "5556").replace("transport_id:41", "transport_id:60")
        with patch.dict(os.environ, {"K21_AVD_SERIAL": "emulator-5554"}):
            self.assertEqual(runner.probe()["running"], ["emulator-5554"])

    def test_interrupted_launch_stops_app(self):
        self.bridge.wait_at_launch = True
        session = runner.AndroidSession(APK, APK.parent, 240, 320, target="emulator-5554:41")
        self.addCleanup(session.close)
        self.assertTrue(self.bridge.launch_received.wait(2))
        self.wait_for(lambda: session._device.launch_sent)
        session.close()
        self.assertIn("exec:am force-stop --user current cn.shiguang.k21", self.bridge.commands)
        self.assertNotIn("exec:screencap -p", self.bridge.commands)

    def test_cancel_touch_and_new_tap(self):
        session = self.session()
        session.touch(250, 320, True)
        session.cancel_touch()
        session.touch(140, 12, False)
        session.touch(50, 60, True)
        session.touch(50, 60, False)
        self.wait_for(lambda: "exec:input tap 25 30" in self.bridge.commands)
        sent = [cmd for cmd in self.bridge.commands if cmd.startswith("exec:input ")]
        self.assertEqual(sent, ["exec:input tap 25 30"])

    def test_handle_abi_mismatch(self):
        self.bridge.install = b"Failure [INSTALL_FAILED_NO_MATCHING_ABIS: arm]\n"
        self.assertIn("架构", self.session().error)
        self.assertFalse(any(s.startswith("exec:am ") for s in self.bridge.commands))

    def test_keep_existing_install(self):
        self.bridge.existing = hashlib.sha256(APK.read_bytes()).hexdigest().encode()
        session = self.session()
        self.assertTrue(session.ready, session.error)
        self.assertIsNone(self.bridge.uploaded)
        session.close()
        self.bridge.existing = b"0" * 64
        self.assertIn("同名", self.session().error)
        self.assertIsNone(self.bridge.uploaded)

    def test_stop_on_bad_png(self):
        self.bridge.png = b"invalid"
        self.assertIn("PNG", self.session().error)


class PreparationTests(unittest.TestCase):
    def test_boot_only_named_local_avd(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("adb", "emulator"):
                tool = avd._tool(root, name)
                tool.parent.mkdir()
                tool.touch()
            (root / "Game_31.ini").touch()
            self.enterContext(
                patch.dict(os.environ, {"ANDROID_HOME": str(root), "ANDROID_AVD_HOME": str(root)})
            )
            self.enterContext(patch.object(avd, "_devices", return_value=[]))
            self.enterContext(patch.object(avd, "_boot_process", None))
            self.enterContext(patch.object(avd, "_boot_started", 0))
            run = self.enterContext(patch.object(avd.subprocess, "run"))
            popen = self.enterContext(patch.object(avd.subprocess, "Popen"))
            self.assertEqual(avd.avds(), ["Game_31"])
            with self.assertRaises(RuntimeError):
                runner.boot("Game_31 -wipe-data")
            run.assert_not_called()
            runner.boot("Game_31")
            self.assertIn("-read-only", popen.call_args.args[0])
            self.assertNotIn("-wipe-data", popen.call_args.args[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
