"""Windows developer build. UI, examples and Java policy stay next to the EXE."""
import tempfile,subprocess,sys,os,shutil,zipfile,hashlib
from pathlib import Path
from io import BytesIO

ROOT=Path(__file__).resolve().parent
NAME='拾光模拟器'
BUNDLE=ROOT.parent/(NAME+'-Windows.zip')
DESKTOP=ROOT/'desktop'
# Microsoft.Web.WebView2 1.0.2903.40, net462 plus the native x64 loader.
SDK={
    'Microsoft.Web.WebView2.Core.dll':'88a3b62f45225a811cdb85df6dfd95c2bff9a0e43e3b04f813b125eaca56cc9f',
    'Microsoft.Web.WebView2.WinForms.dll':'29fc954c3fde1749817d158f3dd5ebe9efd3b3ce9708d86092fb1e9f023a1cb0',
    'WebView2Loader.dll':'462b36fd1be6ca9f7563466a89e57c41ef4a4def3e0a84fa885d203aea4a3aaf',
}

def desktop():
    for file,digest in SDK.items():
        if hashlib.sha256((DESKTOP/file).read_bytes()).hexdigest()!=digest:
            raise RuntimeError('WebView2 SDK file mismatch: '+file)
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
                    '/out:ShiguangWindow.exe','/win32icon:'+str(ROOT/'web/mark.ico'),
                    '/r:System.Runtime.Serialization.dll','/r:Microsoft.Web.WebView2.Core.dll',
                    '/r:Microsoft.Web.WebView2.WinForms.dll','Window.cs','Phone.cs'],cwd=DESKTOP,check=True)

def icon():
    from playwright.sync_api import sync_playwright
    from PIL import Image
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        page=browser.new_page(viewport={'width':256,'height':256})
        page.set_content('<style>body{margin:0}svg{width:256px;height:256px}</style>'+(ROOT/'web/mark.svg').read_text('utf8'))
        img=Image.open(BytesIO(page.screenshot(omit_background=True)))
        img.save(ROOT/'web/mark.ico',sizes=[(n,n) for n in [16,24,32,48,64,128,256]])
        browser.close()

def build():
    icon()
    desktop()
    with tempfile.TemporaryDirectory(prefix='sg-build-') as temp:
        subprocess.run([sys.executable,'-m','PyInstaller','--clean','--noconfirm','--onefile','--windowed',
                        '--name',NAME,'--icon',str(ROOT/'web/mark.ico'),'--distpath',temp,
                        '--log-level','WARN','--paths',str(ROOT),'--hidden-import','java.runner',
                        '--hidden-import','java.setup','--hidden-import','droid.runner','--hidden-import','symbian.engine','--hidden-import','symbian.handset','--hidden-import','packages','--hidden-import','palhost',
                        '--specpath',temp,'--workpath',str(Path(temp)/'build'),str(ROOT/'server.py')],cwd=ROOT,check=True)
        candidate=ROOT/(NAME+'.tmp')
        shutil.copyfile(Path(temp)/(NAME+'.exe'),candidate)
        candidate.replace(ROOT/(NAME+'.exe'))

def package():
    required=['web/index.html','web/session.js','web/skins.js','web/feedback.js','java/K21Host.jar','java/runtime.policy',
              'devices.json','web/devices.js','web/devices.css','web/outline.js','web/desktop.js',
              'desktop/ShiguangWindow.exe','desktop/LICENSE.txt',
              'java/M3G.jar','java/licenses/FreeJ2ME-Plus.txt','java/m3g/javax/microedition/m3g/Graphics3D.java',
              'web/symbian.js','web/apps.js','web/apps.css','web/utilities.js','web/music.js','packages.py','palhost.py','symbian/engine.py','symbian/handset.py',
              'desktop/NOTICE.txt',*['desktop/'+file for file in SDK],
              'games/K21-debug.apk','README.md',NAME+'.exe']
    assert all((ROOT/x).is_file() for x in required)
    with zipfile.ZipFile(BUNDLE,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in sorted(ROOT.rglob('*')):
            rel=path.relative_to(ROOT)
            if not path.is_file() or any(x in rel.parts for x in ['__pycache__','.git','runtime']):continue
            if path.suffix.lower() in ('.pyc','.log','.tmp','.pem','.p12','.key','.pfx','.keystore','.jks','.idsig','.rom','.rpkg','.sis','.sisx','.n-gage'):continue
            if rel.parts[:2]==('java','archives') and path.suffix.lower()!='.jar':continue
            if any(p.startswith('.') for p in rel.parts):continue
            if rel.parts[0] not in ('java','droid','web','games','engine','tests','desktop','symbian','licenses') and len(rel.parts)>1:continue
            archive.write(path,NAME+'/'+rel.as_posix())
        for filename in ('LICENSE','THIRD_PARTY.md'):
            if (ROOT.parent/filename).is_file():
                archive.write(ROOT.parent/filename,NAME+'/'+filename)
    with zipfile.ZipFile(BUNDLE) as archive:
        assert archive.testzip() is None
        print(BUNDLE,'files:',len(archive.namelist()),'bytes:',BUNDLE.stat().st_size)

if __name__=='__main__':
    if '--desktop-only' in sys.argv:
        desktop()
        sys.exit()
    if '--zip-only' not in sys.argv:build()
    if '--exe-only' not in sys.argv:package()
