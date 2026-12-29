"""Prepare pinned Java 17 + MicroEmulator in a user cache. No admin or PATH changes."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request

BASE = (Path(sys.executable).resolve().parent / "java"
        if getattr(sys, "frozen", False) else Path(__file__).resolve().parent)
ARCHIVES = BASE / "archives"
JRE = "OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip"
EMU = "microemulator-2.0.4.jar"
NOKIA = "microemu-nokiaui-2.0.4.jar"
JRE_ROOT = "jdk-17.0.21.1+2-jre"
CACHE = (Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "K21" / "Java" / "17.0.21.1-2")
SOURCES = {
    JRE: ("https://github.com/adoptium/temurin17-binaries/releases/download/"
          "jdk-17.0.21.1%2B2/" + JRE,
          "739d8f2fd286dc2736d55cc8c9260980baefd275ad48cda242335bb0f08e0795", 43874958),
    EMU: ("https://repo.maven.apache.org/maven2/org/microemu/microemulator/2.0.4/" + EMU,
          "dbd5f3eb8365d3e839d6a203149e0e3776fc1a0585e16ac1fc23f76c9fcae1c6", 643996),
    NOKIA: ("https://repo.maven.apache.org/maven2/org/microemu/microemu-nokiaui/2.0.4/" + NOKIA,
            "f2ed0f8526a5788091d1fd97d4e474c2ff777a1d94fade8f8396c9e5931ea9a8", 11422),
}
LOCK = threading.Lock()


def _valid(path, name):
    try:
        if path.stat().st_size != SOURCES[name][2]:
            return False
        h = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(262144), b""):
                h.update(chunk)
        return h.hexdigest() == SOURCES[name][1]
    except OSError:
        return False


def runtime():
    """Return paths for a local prepared runtime, or None. Never triggers a download."""
    for base in (BASE / "runtime", CACHE):
        java = base / JRE_ROOT / "bin" / "java.exe"
        emu = base / EMU
        if java.is_file() and (java.parent.parent / "lib/modules").is_file() and _valid(emu, EMU):
            return java, emu
    return None


def ready():
    return runtime() is not None and (BASE / "K21Host.jar").is_file() and (BASE / "runtime.policy").is_file()


def nokia_extension():
    for folder in (ARCHIVES, BASE / "runtime", CACHE):
        if _valid(folder / NOKIA, NOKIA):
            return folder / NOKIA
    return None


def _fetch(name, target):
    url, _, limit = SOURCES[name]
    local = ARCHIVES / name
    if local.is_file():
        if not _valid(local, name):
            raise RuntimeError("离线依赖校验失败，请更换 " + name)
        shutil.copyfile(local, target)
    else:
        req = urllib.request.Request(url, headers={"User-Agent": "K21-Offline-Setup/1.0"})
        with urllib.request.urlopen(req, timeout=60) as response, target.open("wb") as out:
            n = 0
            for block in iter(lambda: response.read(262144), b""):
                n += len(block)
                if n > limit:
                    raise RuntimeError("依赖超过预期大小 " + name)
                out.write(block)
    if not _valid(target, name):
        raise RuntimeError("依赖 SHA-256 校验失败 " + name)


def install():
    """One-time, blocking and console-free. Run from a worker when called by a UI."""
    with LOCK:
        if runtime() is not None:
            return
        if os.name != "nt":
            raise RuntimeError("此安装程序需要 Windows x64")
        try:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="k21-install-", dir=CACHE.parent) as temp:
                stage = Path(temp)
                _fetch(EMU, stage / EMU)
                _fetch(JRE, stage / JRE)
                with ZipFile(stage / JRE) as archive:
                    archive.extractall(stage)
                java = stage / JRE_ROOT / "bin" / "java.exe"
                probe = subprocess.run([java, "-version"], stdin=subprocess.DEVNULL,
                                       capture_output=True, timeout=20,
                                       creationflags=subprocess.CREATE_NO_WINDOW,
                                       env={k:v for k,v in os.environ.items()
                                            if k.upper() in ("SYSTEMROOT","WINDIR","TEMP","TMP")})
                if probe.returncode or b'version "17.' not in probe.stderr:
                    raise RuntimeError("便携 Java 17 无法启动")
                CACHE.mkdir(exist_ok=True)
                if (CACHE / JRE_ROOT).exists():
                    # Keep other installations intact. Never recursively remove existing files.
                    if not (CACHE / JRE_ROOT / "bin/java.exe").is_file() or not (CACHE / JRE_ROOT / "lib/modules").is_file():
                        raise RuntimeError("本机 Java 缓存不完整，请将旧缓存移出 " + str(CACHE))
                else:
                    (stage / JRE_ROOT).rename(CACHE / JRE_ROOT)
                (stage / EMU).replace(CACHE / EMU)
            if runtime() is None:
                raise RuntimeError("Java 运行库校验未通过")
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError("Java 运行库准备失败，可将所需两份依赖放入 java/archives 后重试。"
                               + str(exc)[:200]) from exc


if __name__ == "__main__":
    if "--check" not in sys.argv:
        install()
        if "--nokia" in sys.argv and not nokia_extension():
            CACHE.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=CACHE) as stage:
                dest = Path(stage) / NOKIA
                _fetch(NOKIA, dest)
                dest.replace(CACHE / NOKIA)
    if not ready():
        raise SystemExit("Java 尚未就绪，请检查 K21Host.jar、runtime.policy 和运行库。")
    print("Java ME ready", runtime()[0])
