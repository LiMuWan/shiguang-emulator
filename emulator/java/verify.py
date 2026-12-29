"""Windows regression suite. Run 'python -B verify.py [--probe]' after setup."""
from pathlib import Path
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from java.runner import JavaSession, ready, runtime, nokia_extension

LIGHTS = HERE / "demo/NineLights.jar"
PAD = HERE.parent / "games/KeyLab.jar"
if not PAD.is_file():
    PAD = HERE.parents[1] / "retro/midlet/KeyLab.jar"


def poll(s,fn,timeout=4):
    end = time.monotonic()+timeout
    while time.monotonic()<end:
        if fn():
            return
        if s.error:
            break
        time.sleep(.012)
    raise AssertionError(s.error+"\n"+"\n".join(s._diagnostics))


def start(game, root, w=240, h=320):
    s = JavaSession(game,root,w,h)
    try:
        poll(s,s.frame,13)
        assert struct.unpack(">II",s.frame()[16:24])==(w,h)
        return s
    except Exception:
        s.close()
        raise


def tap(s,c):
    before = s.frame()
    s.key(c,True)
    s.key(c,False)
    poll(s,lambda:s.frame()!=before)


def play(root):
    s=start(LIGHTS,root)
    try:
        initial=s.frame()
        tap(s,"1")
        tapped=s.frame()
        tap(s,"#")
        assert initial==s.frame()
        s.touch(42,90,True)
        s.touch(42,90,False)
        poll(s,lambda:s.frame()==tapped)
        tap(s,"5")
        tap(s,"8")
        solved=s.frame()
        assert len(list(root.rglob("lights.rs")))==1
        s.key("*",True)
        poll(s,lambda:bool(s.error))
        assert s._proc.poll()==0
    finally:
        s.close()
        s.close()
    s=start(LIGHTS,root)
    try:
        assert s.frame()==solved
        tap(s,"OK")
        assert s.frame()!=initial
        tap(s,"R")
        tap(s,"OK")
    finally:
        s.close()
    s=start(LIGHTS,root/"separate")
    try:
        assert s.frame()==initial
    finally:
        s.close()
    print("PASS: 240x320 puzzle, touch, reset, level advance, exit, RMS restore and profile isolation")


def pad(root):
    for w,h in [(128,160),(176,220),(320,240),(480,640)]:
        s=start(PAD,root,w,h)
        try:
            old=s.frame()
            for key in ("U","R","5"): s.key(key,True)
            poll(s,lambda:s.frame()!=old)
            time.sleep(.23)
            held=s.frame()
            poll(s,lambda:s.frame()!=held)
            last=s.frame()
            for key in ("U","R","5"): s.key(key,False)
            poll(s,lambda:s.frame()!=last)
        finally:
            s.close()
        print("PASS:",w,h,"key down, repeat, up")


def rejected(root):
    fake=root/"notgame.jar"
    fake.write_bytes(b"unrecognized stream")
    for path in (fake, HERE/"K21Host.jar"):
        try:
            JavaSession(path,root,240,320).close()
        except ValueError:
            continue
        raise AssertionError("Non-game JAR was accepted")
    print("PASS: reject invalid archive and desktop launcher")


def probe(root):
    compiler=shutil.which("javac")
    if not compiler:
        raise RuntimeError("--probe requires JDK 17+ on PATH")
    cp=[runtime()[1]]
    nokia=nokia_extension()
    extra=""
    if nokia:
        cp.append(nokia)
        extra="class NokiaProbe extends com.nokia.mid.ui.FullCanvas { protected void paint(Graphics g) {} }\n"
    source=root/"Probe.java"
    code=(HERE/"src/Probe.java").read_text(encoding="utf-8")
    sources=[source]
    m3g=HERE/"M3G.jar"
    if m3g.is_file():
        cp.append(m3g)
        sources.append(HERE/"src/M3GProbe.java")
        code=code.replace("Screen s = new Screen();","M3GProbe.check(); Screen s = new Screen();")
    if nokia:
        code=code.replace("Screen s = new Screen();","new NokiaProbe(); Screen s = new Screen();")
    source.write_text(code+extra,encoding="utf-8")
    subprocess.run([compiler,"-encoding","UTF-8","-Xlint:-options","--release","8",
                    "-cp",os.pathsep.join(map(str,cp)),"-d",root,*sources],check=True)
    game=root/"Probe.jar"
    with ZipFile(game,"w") as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nMIDlet-Name: Probe\r\n"
                   "MIDlet-Vendor: K21\r\nMIDlet-Version: 1.0\r\nMIDlet-1: Probe,,Probe\r\n\r\n")
        z.writestr("fixture.bin",b"Z")
        if m3g.is_file():
            # Single unfiltered RGB test pixel (0x804020).
            z.writestr("pixel.png",bytes.fromhex(
                "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
                "0000000c49444154789c636870500000022400e1ab5962270000000049454e44ae426082"))
        for file in root.glob("*.class"):
            z.write(file,file.name)
    game.with_suffix(".jad").write_bytes(b"K21-Mode: LOCAL\r\nMIDlet-Jar-URL: ignored.jar\r\n")
    s=start(game,root)
    try:
        def logs(marker):
            return marker in "\n".join(s._diagnostics)
        poll(s,lambda:logs("K21_HELD_0"))
        assert logs("K21_PERMISSIONS_OK")
        if m3g.is_file():
            assert logs("K21_M3G_OK")
        s.key("U",True)
        poll(s,lambda:logs("K21_HELD_2"))
        s.key("U",False)
        poll(s,lambda:"\n".join(s._diagnostics).count("K21_HELD_0")>=2)
    finally:
        s.close()
    print("PASS: 5 denied permission checks, game resource, JAD properties, GameCanvas polling"
          + (", Nokia FullCanvas" if nokia else "")
          + (", M3G texture, clipped rendering" if m3g.is_file() else ""))


if __name__=="__main__":
    if not ready():
        raise SystemExit("Run python setup.py first")
    with tempfile.TemporaryDirectory(prefix="k21-selftest-") as temp:
        root=Path(temp)
        rejected(root)
        play(root)
        pad(root)
        if "--probe" in sys.argv:
            probe(root)
