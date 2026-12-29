"""Rebuild the launcher, M3G extension and demo. Use --m3g for the extension alone."""
from pathlib import Path
import sys
import subprocess
import tempfile
import shutil
from zipfile import ZipFile, ZipInfo
import setup

BASE = Path(__file__).resolve().parent
emu = setup.ARCHIVES / setup.EMU
if not setup._valid(emu,setup.EMU):
    if not setup.runtime():
        raise SystemExit("Run python setup.py first")
    emu = setup.runtime()[1]
compiler = shutil.which("javac")
if not compiler:
    raise SystemExit("Add a JDK 17+ bin directory to PATH")


def package(sources, dest, release, attributes="", license_file=None):
    with tempfile.TemporaryDirectory() as classes:
        subprocess.run([str(compiler), "-encoding", "UTF-8", "--release", str(release),
                        "-g:none", "-Xlint:-options", "-d", classes, "-cp", emu, *sources], check=True)
        with ZipFile(dest, "w") as out:
            out.writestr(ZipInfo("META-INF/MANIFEST.MF"),
                         ("Manifest-Version: 1.0\r\n"+attributes+"\r\n").encode())
            if license_file:
                out.writestr(ZipInfo("META-INF/LICENSE.txt"), license_file.read_bytes())
            for file in sorted(Path(classes).rglob("*.class")):
                out.writestr(ZipInfo(file.relative_to(classes).as_posix()),file.read_bytes())
        print(dest.name, dest.stat().st_size)


package(sorted((BASE / "m3g").rglob("*.java")), BASE / "M3G.jar", 17,
        "Implementation-Title: FreeJ2ME+ M3G for K21\r\nImplementation-Version: c9bfe279-k21.1\r\n",
        BASE / "licenses/FreeJ2ME-Plus.txt")
if "--m3g" in sys.argv:
    raise SystemExit(0)
messages = sorted((BASE / "src/javax/wireless/messaging").glob("*.java"))
package([BASE / "src/K21Host.java", *messages],BASE / "K21Host.jar",17)
if (BASE / "demo/NineLights.java").is_file():
    package([BASE / "demo/NineLights.java"], BASE / "demo/NineLights.jar",8,
            "MIDlet-Name: Nine Lights\r\nMIDlet-Vendor: K21\r\nMIDlet-Version: 1.0.0\r\n"
            "MIDlet-1: Nine Lights,,NineLights\r\nMicroEdition-Profile: MIDP-2.0\r\n"
            "MicroEdition-Configuration: CLDC-1.1\r\n")
