"""Windows: python build.py --sdk ... --jdk ... . Uses a disposable debug key outside the project."""
import argparse, os, shutil, subprocess, tempfile, zipfile
from pathlib import Path
root = Path(__file__).resolve().parent
cache = Path(tempfile.gettempdir())/"K21tools"
ap = argparse.ArgumentParser()
ap.add_argument('--sdk',type=Path,default=os.getenv("ANDROID_HOME",cache))
ap.add_argument('--jdk',type=Path,default=os.getenv("JAVA_HOME",r"C:\Program Files\JetBrains\CLion 2026.2.2\jbr"))
ap.add_argument('--test-only',action="store_true")
args = ap.parse_args()
jdk=args.jdk/"bin"
bt=args.sdk/"build-tools/35.0.0"
platform=args.sdk/"platforms/android-35/android.jar"
if args.sdk==cache:
    bt=cache/"android-15"
    platform=cache/"android-35/android.jar"
java=jdk/"java.exe"
javac=jdk/"javac.exe"
def run(*cmd):
    subprocess.run([str(c) for c in cmd],check=True)

def build(work):
    tests=work/'tests'
    tests.mkdir()
    run(javac,'-encoding','UTF-8','-d',tests,root/'src/cn/shiguang/k21/Snake.java',root/'tests/SnakeTest.java')
    run(java,'-ea','-cp',tests,'SnakeTest')
    if args.test_only:
        return
    out=root/'out'
    out.mkdir(exist_ok=True)
    src=list((root/'src').rglob('*.java'))+list((root.parent/'retro/android').rglob('*.java'))
    classes=work/'classes'
    classes.mkdir()
    run(javac,'-encoding','UTF-8','--release','8','-Xlint:-options','-classpath',platform,'-d',classes,*src)
    jar=work/'app.jar'
    with zipfile.ZipFile(jar,'w') as z:
        for file in classes.rglob('*.class'): z.write(file,file.relative_to(classes))
    run(java,'-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--release','--lib',platform,'--min-api','26','--output',work,jar)
    base=work/'base.apk'
    run(bt/'aapt2.exe','link','-o',base,'-I',platform,'--manifest',root/'AndroidManifest.xml')
    with zipfile.ZipFile(base,'a') as z:
        z.write(work/'classes.dex','classes.dex')
        for name in ('NineLights.mrp','KeyLab.mrp'):
            z.write(root.parent/'retro/mrp'/name,'assets/'+name)
        for asset in (root/'assets').glob('*.png'):
            z.write(asset,'assets/'+asset.name)
    aligned=work/'aligned.apk'
    run(bt/'zipalign.exe','-f','4',base,aligned)
    key=Path.home()/'.android'/'shiguang-k21-test.p12'
    key.parent.mkdir(exist_ok=True)
    if not key.exists():
        run(jdk/'keytool.exe','-genkeypair','-keystore',key,'-storepass','android','-alias','test','-dname','CN=K21 Debug','-validity','3650','-keyalg','RSA','-keysize','2048')
    dest=out/'K21-debug.apk'
    sign=[java,'-jar',bt/'lib/apksigner.jar']
    run(*sign,'sign','--ks',key,'--ks-pass','pass:android','--v4-signing-enabled','false','--out',dest,aligned)
    run(*sign,'verify','--verbose',dest)
    run(bt/'zipalign.exe','-c','4',dest)
    run(bt/'aapt2.exe','dump','badging',dest)
    print(dest)
with tempfile.TemporaryDirectory() as temp:
    build(Path(temp))
