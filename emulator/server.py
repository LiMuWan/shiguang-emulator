"""Local-only desktop host. No public folder listing and no remote file URLs."""
import argparse, http.server, json, mimetypes, os, secrets
import subprocess, sys, tempfile, threading, time, traceback, webbrowser
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from library import Library, MAX, M, SYMBIAN, require
from engine import vmrp

ROOT=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
DATA=Path(os.getenv('LOCALAPPDATA',Path.home()))/'ShiguangPlay'
KEYS={'U','D','L','R','OK','LS','RS','CALL','END',*'0123456789*#'}
class Host:
    def __init__(self,data):
        self.lib=Library(ROOT,data)
        self.token=secrets.token_urlsafe(32)
        self.active=None
        self.last_image=None
        self.frame_sequence=0
        self.lock=threading.RLock()
        self.engine_lock=threading.Lock()
        self.last=time.monotonic()
    def status(self):
        try:
            from java.runner import ready
            j=ready()
        except (ImportError,OSError,RuntimeError): j=False
        return {'games':self.lib.items(),'prefs':self.lib.state['prefs'],'mrp':vmrp.ready(),'jar':j}
    def stop(self,sid=None):
        with self.lock:
            if self.active and (sid is None or self.active[0]==sid):
                old=self.active[2]
                self.active=None
                self.last_image=None
                if old:old.close()
    def start(self,body):
        with self.lock:
            i=body['id'];item,path=self.lib.find(i)
            device=self.lib.devices.get(body.get('model'),self.lib.devices['nokia'])
            t=item['kind']; w,h=device['width'],device['height']
            require(t not in SYMBIAN,'请使用塞班应用管理器安装或运行')
            if t=='apk':require(body.get('install') is True and body.get('target'),'请确认在虚拟机安装')
            self.stop()
            session=None
            data=self.lib.save_dir(i)
            if t=='jar':
                from java.runner import JavaSession
                size=self.lib.state['history'].get(i,{}).get('size','auto')
                if size!='auto':w,h=map(int,size.split('x'))
                session=JavaSession(path,data,w,h)
            elif t=='apk':
                from droid.runner import AndroidSession
                session=AndroidSession(path,data,w,h,target=body['target'])
            elif t=='pal':
                require(i=='pal98' and i in self.lib.base,'无效的本地游戏')
                from palhost import PalSession
                session=PalSession(path)
                w,h=320,200
            elif t=='mrp':require(vmrp.ready(),'MRP 引擎尚未准备')
            sid=secrets.token_hex(12)
            self.active=(sid,i,session,w,h)
            return {'sid':sid,'w':w,'h':h,'kind':t}
    def find(self,sid):
        with self.lock:
            require(self.active and self.active[0]==sid,'游戏会话已结束')
            return self.active
    def update(self,route,b):
        if route=='/symbian':
            from packages import manage
            with self.engine_lock:
                if b.get('action') not in ('launch','card'):return manage(self.lib,b)
                from symbian.handset import Handset
                with self.lock:
                    require(not self.active,'请先退出正在运行的游戏')
                    r=manage(self.lib,b)
                    runner=Handset(r['pid'])
                    sid=secrets.token_hex(12)
                    self.active=(sid,b.get('id'),runner,240,320)
                    return dict(games=r['games'],sid=sid,w=240,h=320,kind='symbian',uid=b.get('uid',''))
        if route=='/state':return dict(self.status(),devices=list(self.lib.devices.values()))
        if route=='/ping':return {}
        if route=='/start':return self.start(b)
        if route=='/stop':
            if b.get('sid'):self.stop(b['sid'])
            return {}
        if route=='/preferences':
            self.lib.prefs(b);return {}
        if route=='/change':
            with self.lock:
                if b['action']=='delete' and self.active and b['id']==self.active[1]:
                    raise ValueError('请先退出正在运行的游戏')
                self.lib.meta(b['id'],b['action'],b.get('value'))
                return self.status()
        if route=='/input':
            _,_,runner,w,h=self.find(b['sid'])
            require(runner is not None,'无活动输入设备')
            for event in b['events'][:64]:
                if event.get('cancel') and hasattr(runner,'cancel_touch'):
                    runner.cancel_touch()
                elif 'key' in event:
                    require(event['key'] in KEYS,'按键无效')
                    runner.key(event['key'],bool(event['down']))
                else:
                    x,y=int(event['x']),int(event['y'])
                    if 0<=x<w and 0<=y<h:runner.touch(x,y,bool(event['down']))
            return {}
        if route=='/prepare':
            name=b['kind']
            with self.engine_lock:
                if name=='mrp':vmrp.install()
                elif name=='jar':
                    from java.setup import install
                    install()
                else:raise ValueError('未知引擎')
            return self.status()
        if route=='/android':
            from droid.runner import probe
            return probe()
        if route=='/boot':
            from droid.runner import boot
            boot(b['name']);return {}
        if route=='/save':
            i=b['id']
            require(self.lib.find(i)[0]['kind']=='mrp' and isinstance(b['files'],dict),'存档类型错误')
            safe={}
            for key,v in b['files'].items():
                require(type(key) is str and not key.startswith('/') and len(key)<240 and '..' not in key and '\\' not in key and '\x00' not in key and type(v) is str,'存档路径异常')
                safe[key]=v
            require(len(safe)<=256,'存档过多')
            root=self.lib.save_dir(i)
            with self.lock:
                temp=root/'mrp.tmp'
                temp.write_text(json.dumps(safe,ensure_ascii=False),'utf8')
                temp.replace(root/'mrp.json')
            return {}
        raise ValueError('未找到该操作')

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    disable_nagle_algorithm=True
    def log_message(self,*args):pass
    @property
    def state(self):return self.server.host
    def setup(self):
        super().setup()
        self.connection.settimeout(45)
    def response(self,data,mime='application/octet-stream',code=200,extra=None):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        if extra:
            for k,v in extra.items():self.send_header(k,v)
        self.end_headers()
        if data:self.wfile.write(data)
    def result(self,o,code=200):
        self.response(json.dumps(o,ensure_ascii=False).encode(),'application/json; charset=utf-8',code)
    def authenticated(self,write=False):
        expected=self.server.address
        if self.headers.get('Host')!=expected:return False
        if write and self.headers.get('Origin')!='http://'+expected:return False
        return secrets.compare_digest(self.headers.get('X-Play','').encode(),self.state.token.encode())
    def do_GET(self):
        try:self.get()
        except (BrokenPipeError, ConnectionResetError,ConnectionAbortedError):return
        except (ValueError,OSError,KeyError) as e:self.result({'error':str(e)},400)
    def get(self):
        url=urlsplit(self.path);name=url.path
        if self.headers.get('Host')!=self.server.address:return self.result({},403)
        if name in ('/frame','/cartridge','/restore') or name.startswith('/engine/'):
            if not self.authenticated():return self.result({},403)
            self.state.last=time.monotonic()
            if name.startswith('/engine/'):
                asset=name[8:]
                require(vmrp.valid(asset),'引擎不完整')
                return self.response((vmrp.CACHE/asset).read_bytes())
            query=parse_qs(url.query)
            _,i,runner,w,h=self.state.find(query['sid'][0])
            if name=='/frame':
                require(runner is not None,'无外接屏幕')
                if runner.error:return self.result({'error':str(runner.error)},400)
                img=runner.frame()
                if not img:return self.result({'wait':str(getattr(runner,'status','正在读取游戏…'))})
                with self.state.lock:
                    if img is not self.state.last_image:
                        self.state.last_image=img
                        self.state.frame_sequence+=1
                    seq=str(self.state.frame_sequence)
                if query.get('seen')==[seq]:return self.response(b'',code=204)
                return self.response(img,'image/bmp' if img[:2]==b'BM' else 'image/jpeg' if img[:2]==b'\xff\xd8' else 'image/png',extra={'X-Frame':seq})
            require(self.state.lib.find(i)[0]['kind']=='mrp','游戏类型不符')
            if name=='/cartridge':return self.response(self.state.lib.find(i)[1].read_bytes())
            saves=self.state.lib.save_dir(i)/'mrp.json'
            return self.result(json.loads(saves.read_text('utf8')) if saves.is_file() else {})
        if name=='/':name='/index.html'
        allowed={p.name:p for p in (ROOT/'web').iterdir() if p.suffix in ('.js','.css','.html','.svg','.png','.ico')}
        if name[1:] not in allowed:return self.response(b'','text/plain',404)
        path=allowed[name[1:]]
        data=path.read_bytes()
        if name=='/index.html':
            data=data.replace(b'__HOST_TOKEN__',self.state.token.encode())
        mime={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8'}.get(path.suffix) or mimetypes.guess_type(str(path))[0]
        policy="default-src 'none'; base-uri 'none'; object-src 'none'; "
        if name=='/player.html':
            data=data.replace(b'/*HOST*/',(ROOT/'web/player.js').read_bytes())
            policy+="img-src data: blob:; script-src 'unsafe-inline' blob: 'wasm-unsafe-eval'; style-src 'unsafe-inline'; connect-src 'none'; frame-ancestors 'self'"
        else:
            policy+="script-src 'self'; img-src 'self' blob: data:; media-src blob:; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-src 'self'; frame-ancestors 'none'"
        return self.response(data,mime,extra={'Content-Security-Policy':policy})
    def do_POST(self):
        try:
            if not self.authenticated(True):
                self.close_connection=True
                return self.result({},403)
            self.state.last=time.monotonic()
            n=int(self.headers['Content-Length'])
            url=urlsplit(self.path)
            if url.path=='/import':
                name=parse_qs(url.query)['name'][0]
                kind=Path(name).suffix[1:].lower()
                if not 0<n<=MAX.get(kind,0):
                    self.close_connection=True
                    raise ValueError('支持 MRP、JAR（≤32 MB），APK、SIS、SISX、卡带 ZIP（≤256 MB），.n-gage（≤512 MB）')
                with tempfile.NamedTemporaryFile(dir=self.state.lib.data/'incoming',suffix='.'+kind,delete=False) as f:
                    path=Path(f.name)
                    while n:
                        chunk=self.rfile.read(min(n,M))
                        if not chunk:break
                        f.write(chunk);n-=len(chunk)
                try:
                    require(n==0,'安装包未传输完整')
                    game,duplicate=self.state.lib.add(path,name)
                finally:path.unlink(missing_ok=True)
                return self.result(dict(self.state.status(),selected=game,duplicate=duplicate))
            if not 0<n<=(6*M if url.path=='/save' else 65536):
                self.close_connection=True
                return self.result({},413)
            return self.result(self.state.update(url.path,json.loads(self.rfile.read(n))))
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):return
        except Exception as e:
            msg=str(e) if isinstance(e,(ValueError,RuntimeError,OSError,ImportError)) else '请求无效或无法读取游戏'
            self.result({'error':msg[:220]},400)

class LocalServer(http.server.ThreadingHTTPServer):
    allow_reuse_address=False
    daemon_threads=True
    def __init__(self,host):
        self.host=host
        super().__init__(('127.0.0.1',0),Handler)
        self.address=f'127.0.0.1:{self.server_port}'
        self.timeout=1
    def handle_error(self,request,client_address):
        if not isinstance(sys.exc_info()[1],OSError):super().handle_error(request,client_address)

def launch(url):
    for app in ['Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe']:
        for name in ('PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA'):
            path=Path(os.environ.get(name,''))/app
            if path.is_file():
                subprocess.Popen([str(path),'--app='+url,'--window-size=1380,900'])
                return
    webbrowser.open(url)

def desktop_window(url, folder):
    exe=ROOT/'desktop'/'ShiguangWindow.exe'
    if sys.platform!='win32' or not exe.is_file():return None
    try:
        return subprocess.Popen([str(exe),url,str(folder.resolve())],cwd=exe.parent)
    except OSError as error:
        (folder/'desktop-error.txt').write_text(str(error),encoding='utf8')
        return None

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--server',action='store_true',help='do not launch a browser or auto-exit')
    p.add_argument('--browser',action='store_true',help='use a conventional browser window')
    p.add_argument('--data',type=Path,default=DATA)
    args=p.parse_args()
    h=Host(args.data)
    with LocalServer(h) as serv:
        url='http://'+serv.address+'/'
        if args.server and os.getenv('SHIGUANG_URL'):
            Path(os.environ['SHIGUANG_URL']).write_text(url,encoding='utf8')
        if sys.stdout:print(url,flush=True)
        try:
            if not args.server:
                window=None if args.browser else desktop_window(url,args.data)
                if window is not None:
                    serv.timeout=.35
                    while window.poll() is None:serv.handle_request()
                    if window.returncode!=2:return
                    # The WebView2 runtime could not be initialized.
                    if os.getenv('SHIGUANG_TEST_TITLE'):raise RuntimeError('WebView2 startup failed')
                h.last=time.monotonic()
                launch(url)
            while args.server or time.monotonic()-h.last<150:serv.handle_request()
        except KeyboardInterrupt:pass
        finally:h.stop()
if __name__=='__main__':
    try:main()
    except Exception:
        DATA.mkdir(parents=True,exist_ok=True)
        (DATA/'startup-error.txt').write_text(traceback.format_exc(),encoding='utf8')
        if getattr(sys,'frozen',False) and sys.platform=='win32':
            import ctypes
            ctypes.windll.user32.MessageBoxW(0,'程序启动失败，详情见 '+str(DATA/'startup-error.txt'),'拾光',16)
        else:raise
