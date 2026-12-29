"""Build only the audited Git index in an isolated directory. No publishing."""
import hashlib
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
WINDOWS = "Shiguang-Windows-x64.zip"
GAMES = "Shiguang-Games.zip"
NAME = "拾光模拟器"


def run(directory, *argv):
    subprocess.run(argv, cwd=directory, check=True)


def verify(path, required):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if len(names) != len(z.infolist()) or z.testzip() or not required.issubset(names):
            raise RuntimeError(f"Invalid package {path.name} {required - names}")
        forbidden = {".rom", ".rpkg", ".vpl", ".mkf", ".rpg", ".sav", ".sisx", ".sis",
                     ".n-gage", ".jks", ".key", ".keystore", ".pfx", ".pem", ".p12", ".log"}
        for name in names:
            member = Path(name)
            if (member.suffix.lower() in forbidden or ".." in member.parts or member.is_absolute()
                    or "OpenJDK17U-jre" in name or member.name in {"library.json", "sdlpal.exe"}):
                raise RuntimeError(f"Unexpected release file {name}")
        print("Verified", path.name, len(names), "files")


def main():
    python = sys.executable
    if sys.platform != "win32" or sys.maxsize < 2**32:
        raise SystemExit("Build the Windows package with 64-bit Python on Windows")
    run(ROOT, python, "-B", "tools/check_public.py")
    with TemporaryDirectory(prefix="sg-release-", ignore_cleanup_errors=True) as folder:
        tree = Path(folder) / "source"
        tree.mkdir()
        run(ROOT, "git", "checkout-index", "-a", "--prefix=" + tree.as_posix() + "/")
        app = tree / "emulator"
        for script in ("tests/verify.py", "tests/latency.py", "retro/test.py"):
            extra = {"tests/latency.py": ["selftest"], "retro/test.py": ["--apk", "android/out/K21-debug.apk"]}
            run(tree, python, "-B", script, *extra.get(script, []))
        run(app, python, "-B", "tests/engine_test.py")
        run(app, python, "-B", "tests/software.py")
        run(app, python, "-B", "tests/treasure.py")
        run(app, python, "-B", "java/build.py")
        # The launcher includes the license for the interpreter actually used.
        shutil.copyfile(Path(sys.base_prefix)/"LICENSE.txt", app/"licenses/Python.txt")
        run(app, python, "-B", "build.py")
        win = tree / WINDOWS
        (tree / (NAME + "-Windows.zip")).rename(win)
        verify(win, {NAME + "/" + p for p in ("LICENSE", "THIRD_PARTY.md", "拾光模拟器.exe",
               "desktop/ShiguangWindow.exe", "java/K21Host.jar", "java/M3G.jar", "web/index.html",
               "web/treasure.js", "licenses/Python.txt", "java/licenses/NOTICE.md", "desktop/LICENSE.txt")})
        with zipfile.ZipFile(win) as z, zipfile.ZipFile(BytesIO(z.read(NAME + "/java/K21Host.jar"))) as host:
            for interface in ("Message", "BinaryMessage", "TextMessage", "MessageConnection", "MessageListener"):
                host.getinfo("javax/wireless/messaging/" + interface + ".class")
        games = tree / GAMES
        prefix = "Shiguang-Games/"
        with zipfile.ZipFile(games, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            base = tree / "game-packages"
            for path in sorted(base.rglob("*")):
                if path.is_file():
                    z.write(path, prefix + path.relative_to(base).as_posix())
            z.write(tree / "LICENSE", prefix + "COPYING")
        verify(games, {prefix + p for p in ("README.md", "LICENSE.txt", "COPYING", "SHA256SUMS.txt")})
        with zipfile.ZipFile(games) as z:
            for line in z.read(prefix+"SHA256SUMS.txt").decode().splitlines():
                expected, name = line.split("  ", 1)
                if hashlib.sha256(z.read(prefix + name)).hexdigest() != expected:
                    raise RuntimeError(f"Sample hash mismatch {name}")
        sums = tree / "SHA256SUMS.txt"
        sums.write_text("".join(hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.name+"\n"
                               for f in (win, games)), encoding="ascii", newline="\n")
        OUT.mkdir(exist_ok=True)
        for f in (win, games, sums):
            shutil.copyfile(f, OUT / f.name)
            print("Ready", f.name, f.stat().st_size)


if __name__ == "__main__":
    main()
