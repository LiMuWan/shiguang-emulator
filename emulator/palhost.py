"""Run one pinned local SDLPAL build on its own drives, separate from EKA2L1."""

import ctypes as ct
import ctypes.wintypes as w
import os
import subprocess
import time
from typing import ClassVar

from library import digest, require
from symbian.handset import Handset, bind, owner, read_lcd, shelter, show, wins

CORE_SHA256 = "fe5289f762731632000c2a6513d1a3a3e4826933dbb2bc83783fbb8e14fe2030"
client = bind("GetClientRect", w.BOOL, w.HWND, ct.POINTER(w.RECT))


class PalSession(Handset):
    status = "正在启动 SDLPAL 兼容版…"
    keys: ClassVar[dict[str, int]] = {
        "L": 37,
        "R": 39,
        "U": 38,
        "D": 40,
        "OK": 13,
        "LS": 13,
        "RS": 27,
        "CALL": 32,
        "2": 38,
        "8": 40,
        "4": 37,
        "6": 39,
        "5": 13,
        "0": 27,
        "1": ord("S"),
        "3": ord("E"),
        "7": ord("D"),
        "9": ord("A"),
        "*": ord("Q"),
        "#": ord("R"),
    }

    def __init__(self, path):
        require(
            digest(path) == CORE_SHA256, "本机 SDLPAL 引擎文件变化，请核对来源和版本。"
        )
        for f in (
            "abc.mkf",
            "ball.mkf",
            "data.mkf",
            "f.mkf",
            "fbp.mkf",
            "fire.mkf",
            "gop.mkf",
            "map.mkf",
            "mgo.mkf",
            "pat.mkf",
            "rgm.mkf",
            "rng.mkf",
            "sss.mkf",
            "m.msg",
            "word.dat",
        ):
            require((path.parent / f).is_file(), "本机游戏数据缺少 " + f)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        env = dict(
            os.environ,
            SDL_VIDEODRIVER="windows",
            SDL_RENDER_DRIVER="software",
            SDL_AUDIODRIVER="dummy",
            SDL_VIDEO_WINDOW_POS="-22000,-22000",
        )
        proc = subprocess.Popen(
            [str(path)],
            cwd=path.parent,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
            startupinfo=startup,
        )
        self._attach(proc)

    def _loop(self):
        pid = self.proc.pid
        end = time.monotonic() + 13
        while not self.stop.is_set():
            start = time.monotonic()
            if self.proc.poll() is not None:
                self.error = "游戏程序已退出。"
                return
            if not self.lcd:
                for h, c, _, r, v in wins(pid):
                    if r[2] < 80:
                        continue
                    shelter(h)
                    if c != "SDL_app":
                        continue
                    if not v:
                        show(h, 4)
                        shelter(h)
                    self.window = self.lcd = h
                    break
            if self.lcd and owner(self.lcd) == pid:
                rc = w.RECT()
                if client(self.lcd, ct.byref(rc)):
                    img = read_lcd(self.lcd, rc.right, rc.bottom, (320, 200), True)
                    if img:
                        if img != self.image:
                            self.image = img
                        end = start + 8
            if start > end:
                self.error = "没有读到 SDLPAL 的游戏画面。"
                return
            self.stop.wait(
                max(0.004, (0.033 if self.lcd else 0.01) - (time.monotonic() - start))
            )

    def touch(self, x, y, down):
        self.key("OK", down)
