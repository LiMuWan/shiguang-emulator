"""Rebuild the original MIDlet reproducibly. Requires javac 8+ and MicroEmulator 2.0.4."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SHA = "dbd5f3eb8365d3e839d6a203149e0e3776fc1a0585e16ac1fc23f76c9fcae1c6"
FIELDS = ("MIDlet-Name: K21 KeyLab\r\nMIDlet-Vendor: K21\r\nMIDlet-Version: 1.0.0\r\n"
          "MIDlet-1: K21 KeyLab,,KeyLab\r\nMicroEdition-Profile: MIDP-2.0\r\n"
          "MicroEdition-Configuration: CLDC-1.1\r\n")
jar_path = ROOT / "KeyLab.jar"
parser = argparse.ArgumentParser()
parser.add_argument("microemu", type=Path, help="Local path to microemulator-2.0.4.jar")
parser.add_argument("--javac", default="javac")
args = parser.parse_args()
if hashlib.sha256(args.microemu.read_bytes()).hexdigest() != SHA:
    raise SystemExit("MicroEmulator SHA-256 mismatch")
with tempfile.TemporaryDirectory() as folder:
    subprocess.run([args.javac, "-source", "8", "-target", "8", "-Xlint:-options",
                    "-g:none", "-encoding", "UTF-8", "-cp", str(args.microemu),
                    "-d", folder, str(ROOT / "src" / "KeyLab.java")], check=True)
    with ZipFile(jar_path, "w") as out:
        out.writestr(ZipInfo("META-INF/MANIFEST.MF"),
                     ("Manifest-Version: 1.0\r\n" + FIELDS + "\r\n").encode())
        for path in sorted(Path(folder).glob("KeyLab*.class")):
            out.writestr(ZipInfo(path.name), path.read_bytes())
size = jar_path.stat().st_size
(ROOT / "KeyLab.jad").write_bytes((FIELDS + "MIDlet-Jar-URL: KeyLab.jar\r\n"
                                  f"MIDlet-Jar-Size: {size}\r\n").encode())
print(jar_path.name, size, "bytes", hashlib.sha256(jar_path.read_bytes()).hexdigest())
