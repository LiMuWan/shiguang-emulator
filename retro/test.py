"""Local checks. Requires a JDK, no device, network or Android SDK."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

root = Path(__file__).resolve().parent
src = root / "android/k21/retro"
parser = argparse.ArgumentParser()
parser.add_argument("--apk", type=Path, help="Also check the built desktop APK and its bytecode allowlist")
parser.add_argument("--jdk", type=Path, help="JDK home, containing bin/java and bin/javac")
args = parser.parse_args()
if args.jdk:
    os.environ["PATH"] = str(args.jdk / "bin") + os.pathsep + os.environ["PATH"]
if not shutil.which("javac") and os.name == "nt":
    # This workstation has a complete compiler in the bundled CLion runtime.
    jbr = Path(r"C:\Program Files\JetBrains\CLion 2026.2.2\jbr\bin")
    if (jbr / "javac.exe").is_file():
        os.environ["PATH"] = str(jbr) + os.pathsep + os.environ["PATH"]
with tempfile.TemporaryDirectory() as classes:
    files = [src / f"{name}.java" for name in ("RetroArchive", "MrpProgram", "MrpKeys")]
    tests = ("ArchiveCheck", "RuntimeCheck")
    files += [root / "tests" / f"{name}.java" for name in tests]
    subprocess.run(["javac", "-encoding", "UTF-8", "-d", classes, *files], check=True)
    for name in tests:
        subprocess.run(["java", "-Djava.awt.headless=true", "-cp", classes, name],
                       cwd=root, check=True, timeout=15)
if args.apk:
    with ZipFile(args.apk) as apk:
        dex = apk.read("classes.dex")
        for name in ("KeyLab.mrp", "NineLights.mrp"):
            data = (root / "mrp" / name).read_bytes()
            if apk.read("assets/" + name) != data or sha256(data).hexdigest().encode() not in dex:
                raise SystemExit("Inconsistent APK cartridge or digest: " + name)
            print("PASS assets and DEX allowlist", name)
