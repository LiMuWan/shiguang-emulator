"""Optional real LCDUI smoke test. Local MicroEmulator, no games or network required."""
from pathlib import Path
import os
import tempfile
import subprocess
import sys
import hashlib
from zipfile import ZipFile

here = Path(__file__).resolve().parent
emu = Path(sys.argv[1]).resolve()
if hashlib.sha256(emu.read_bytes()).hexdigest() != "dbd5f3eb8365d3e839d6a203149e0e3776fc1a0585e16ac1fc23f76c9fcae1c6":
    raise SystemExit("MicroEmulator SHA-256 mismatch")
with tempfile.TemporaryDirectory() as t:
    # Override the temporary LCD dimensions only. The SDK skin is not redistributed.
    xml_name = "org/microemu/device/default/device.xml"
    with ZipFile(emu) as z:
        config = z.read(xml_name)
    config = config.replace(b"<width>176</width>", b"<width>240</width>", 2)
    config = config.replace(b"<height>220</height>", b"<height>320</height>", 1)
    config = config.replace(b"<height>176</height>", b"<height>276</height>", 1)
    xml = Path(t) / xml_name
    xml.parent.mkdir(parents=True)
    xml.write_bytes(config)
    subprocess.run(["javac", "-encoding", "UTF-8", "-d", t, "-cp", str(emu),
                    str(here.parent / "tests/KeyLabCheck.java")], check=True)
    subprocess.run(["java", "-Djava.awt.headless=true", "-Duser.home="+t,
                    "-cp", t+os.pathsep+str(emu), "KeyLabCheck", str(here / "KeyLab.jad"),
                    str(here / "KeyLab.png")], check=True, timeout=15)
