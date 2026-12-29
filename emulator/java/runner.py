"""Windows-only offline Java ME session. Give it a trusted MIDlet, never a desktop JAR."""
from collections import deque
from pathlib import Path
from zipfile import ZipFile, BadZipFile, ZIP_STORED, ZIP_DEFLATED
import hashlib
import os
import queue
import re
import shutil
import struct
import subprocess
import tempfile
import threading

from .setup import BASE, ready, runtime, nokia_extension
from .win_job import ChildGroup

KEYS = {"U":-1, "D":-2, "L":-3, "R":-4, "OK":-5, "LS":-6, "RS":-7, "CALL":-10, "END":-11}
KEYS.update({k:ord(k) for k in "0123456789*#"})
LIMIT = 32 * 1024**2


def _metadata(raw):
    if len(raw)>65536 or b"\0" in raw:
        raise ValueError("Java ME 描述文件异常")
    # Main section only. In a JAR, continuation lines start with one space.
    raw = raw.replace(b"\r\n",b"\n").replace(b"\r",b"\n").split(b"\n\n",1)[0].replace(b"\n ",b"")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("gb18030","replace")
    result = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep or not re.fullmatch(r"[\w-]{1,70}",key,re.ASCII):
            raise ValueError("MIDlet 清单字段错误")
        k = key.lower()
        if k in result:
            raise ValueError("MIDlet 清单有重复字段")
        result[k] = (key,value.strip())
    return result


def _limited(path, limit):
    with path.open("rb") as f:
        data = f.read(limit+1)
    if len(data)>limit:
        raise ValueError("Java ME 文件超出容量限制")
    return data


def _prepare(source, work):
    if source.suffix.lower()!=".jar" or not source.is_file():
        raise ValueError("请选择本地 Java ME JAR 程序")
    data = _limited(source,LIMIT)
    if not data.startswith(b"PK\x03\x04"):
        raise ValueError("无效的 JAR 文件头")
    jar = work / "game.jar"
    jar.write_bytes(data)
    try:
        with ZipFile(jar) as z:
            files = z.infolist()
            if len(files)>12000 or sum(info.file_size for info in files)>96*1024**2:
                raise ValueError("JAR 解压大小或条目数超限")
            names = set()
            for info in files:
                name = info.filename
                if (name.startswith("/") or "\\" in name or ":" in name or ".." in name.split("/") or
                        name in names or len(name)>512 or info.flag_bits&1 or
                        name.upper()=="META-INF/INDEX.LIST" or
                        info.compress_type not in (ZIP_STORED,ZIP_DEFLATED)):
                    raise ValueError("JAR 目录或压缩方式异常")
                names.add(name)
            mf = "META-INF/MANIFEST.MF"
            if mf not in names or z.getinfo(mf).file_size>65536:
                raise ValueError("缺少有效的 META-INF/MANIFEST.MF")
            attrs = _metadata(z.read(mf))
            if "class-path" in attrs or "multi-release" in attrs:
                raise ValueError("仅支持独立 Java ME 程序")
            for name in ("midlet-name","midlet-version","midlet-vendor","midlet-1"):
                if not attrs.get(name,("",""))[1]:
                    raise ValueError("Java ME 清单缺少 " + name)
            title = attrs["midlet-name"][1]
            if re.search(r'[\x00-\x1f]', title) or len(title)>160:
                raise ValueError("MIDlet 名称包含不支持的字符")
            for k, (_, value) in attrs.items():
                if re.fullmatch("midlet-[0-9]+",k):
                    fields = value.split(",")
                    entry = fields[-1].strip().replace(".","/") + ".class"
                    if len(fields)!=3 or entry not in names:
                        raise ValueError("找不到 MIDlet 入口类")
                    with z.open(entry) as clazz:
                        header = clazz.read(8)
                        if (len(header)!=8 or header[:4]!=b"\xca\xfe\xba\xbe" or
                                int.from_bytes(header[6:8],"big")>52):
                            raise ValueError("不支持的 MIDlet 字节码版本")
    except (BadZipFile, NotImplementedError, UnicodeError) as e:
        raise ValueError("JAR 结构无法读取") from e
    # A sibling JAD may supply local app settings. Never pass a URL or a second entry point.
    props = {}
    jad = source.with_suffix(".jad")
    if jad.is_file():
        for k, pair in _metadata(_limited(jad,65536)).items():
            if not k.startswith(("midlet-", "microedition-", "class-path")) and k not in attrs:
                props[k] = pair
    for name in ("midlet-name", "midlet-vendor", "midlet-version", "midlet-1"):
        props[name] = attrs[name]
    lines = ["MIDlet-Jar-URL: game.jar", "MIDlet-Jar-Size: "+str(len(data))]
    lines += [k+": "+v for k,v in props.values()]
    (work / "game.jad").write_bytes(("\r\n".join(lines)+"\r\n\r\n").encode("utf-8"))
    return hashlib.sha256(data).hexdigest()


def _environment(java):
    copy = {"SYSTEMROOT", "WINDIR", "TEMP", "TMP"}
    env = {k:v for k,v in os.environ.items() if k.upper() in copy}
    env["PATH"] = str(java.parent) + os.pathsep + str(Path(os.environ["SYSTEMROOT"]) / "System32")
    return env


class JavaSession:
    """Exactly one JVM, one bounded input queue, one latest PNG. close() is idempotent."""
    def __init__(self, jar: Path, data_dir: Path, width: int, height: int):
        paths = runtime()
        if not paths or not ready():
            raise RuntimeError("Java ME 引擎未准备好，请先运行 Java 运行库安装程序")
        if not (96<=width<=800 and 96<=height<=800 and width*height<=384000):
            raise ValueError("Java ME 画面尺寸超出限制")
        self.width, self.height = int(width), int(height)
        self.error = ""
        self._png = b""
        self._diagnostics = deque(maxlen=24)
        self._stop = threading.Event()
        self._connected = threading.Event()
        self._closed = False
        self._lock = threading.Lock()
        self._messages = queue.Queue(maxsize=128)
        self._tmp = tempfile.TemporaryDirectory(prefix="k21-me-",ignore_cleanup_errors=True)
        work = Path(self._tmp.name).resolve()
        self._proc = self._group = None
        try:
            digest = _prepare(Path(jar),work)
            self.save_dir = Path(data_dir).resolve() / digest
            self.save_dir.mkdir(parents=True,exist_ok=True)
            (self.save_dir / ".microemulator").mkdir(exist_ok=True)
            java, emu = paths
            engine = work / "engine"
            engine.mkdir()
            host = engine / "K21Host.jar"
            library = engine / "microemulator.jar"
            shutil.copyfile(BASE / "K21Host.jar",host)
            shutil.copyfile(emu,library)
            # Keep the optional software renderer outside the privileged engine.
            # The JVM loads its classes lazily, so 2D games need no renderer setup.
            classpath = [host, library]
            if (BASE / "M3G.jar").is_file():
                m3g = work / "m3g.jar"
                shutil.copyfile(BASE / "M3G.jar", m3g)
                classpath.append(m3g)
            extension = nokia_extension()
            if extension:
                shutil.copyfile(extension, work / "nokia.jar")
            policy = work / "runtime.policy"
            shutil.copyfile(BASE / "runtime.policy",policy)
            command = [str(java), "-Xms12m", "-Xmx96m", "-Xss512k", "-XX:MaxMetaspaceSize=72m",
                       "-XX:ReservedCodeCacheSize=48m", "-XX:ActiveProcessorCount=2",
                       "-XX:+UseSerialGC", "-XX:+ExitOnOutOfMemoryError", "-Djava.awt.headless=true",
                       "-Duser.home="+str(self.save_dir), "-Dfile.encoding=UTF-8",
                       "-Djava.io.tmpdir="+str(work), "-Dk21.work="+str(work),
                       "-Dk21.engine="+engine.as_uri(), "-Djava.security.manager",
                       "-Djava.security.policy=="+policy.as_uri(), "-cp", os.pathsep.join(map(str, classpath)),
                       "k21.host.K21Host", str(self.width), str(self.height)]
            self._proc = subprocess.Popen(command, cwd=work, env=_environment(java),
                                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                          creationflags=subprocess.CREATE_NO_WINDOW)
            self._group = ChildGroup(self._proc)
            self._threads = [threading.Thread(target=fn,daemon=True,name="K21-ME"+fn.__name__)
                             for fn in (self._log,self._reader,self._writer,self._watchdog)]
            for thread in self._threads:
                thread.start()
            self._send("BOOT")
        except Exception:
            self.close()
            raise

    def _send(self, command):
        if self._stop.is_set():
            return
        try:
            self._messages.put_nowait((command+"\n").encode("ascii"))
        except queue.Full:
            self._fail("Java ME 无法及时处理输入，已停止以防按键卡住")

    def key(self, code: str, down: bool):
        if code in KEYS:
            self._send("K %d %d" % (KEYS[code],bool(down)))

    def touch(self, x: int, y: int, down: bool):
        x = min(self.width-1,max(0,int(x)))
        y = min(self.height-1,max(0,int(y)))
        self._send("T %d %d %d" % (x,y,bool(down)))

    def frame(self) -> bytes:
        return self._png

    def _fail(self, message):
        if not self._stop.is_set():
            self.error = message
            self._stop.set()
            self._connected.set()
            self._group.close()

    def _writer(self):
        stream = self._proc.stdin
        try:
            while not self._stop.is_set():
                try:
                    block = self._messages.get(timeout=.1)
                except queue.Empty:
                    continue
                stream.write(block)
                stream.flush()
            stream.write(b"Q\n")
            stream.flush()
        except (ValueError,OSError):
            pass

    def _log(self):
        try:
            while True:
                block = self._proc.stderr.readline(4096)
                if not block:
                    break
                self._diagnostics.append(block.decode("utf-8","replace").strip())
        except (ValueError,OSError):
            pass

    def _reader(self):
        stream = self._proc.stdout
        try:
            while not self._stop.is_set():
                head = stream.read(4)
                if len(head)!=4:
                    break
                length = struct.unpack(">I",head)[0]
                if length<24 or length>2048000:
                    raise ValueError("size")
                png = stream.read(length)
                if (len(png)!=length or not png.startswith(b"\x89PNG\r\n\x1a\n") or
                        struct.unpack(">II",png[16:24])!=(self.width,self.height)):
                    raise ValueError("frame")
                self._png = png
                self._connected.set()
        except (OSError,ValueError):
            self._fail("Java ME 画面数据异常，已停止")
        if not self._stop.is_set():
            # The last pipe can close just before Windows signals process termination.
            # Allow a deliberate MIDlet exit to finish before closing the Job Object.
            try:
                status = self._proc.wait(timeout=.55)
            except subprocess.TimeoutExpired:
                status = None
            hints = "\n".join(self._diagnostics)
            if "AccessControlException" in hints:
                self._fail("该程序请求了离线引擎不允许的操作")
            elif self._png and status == 0:
                self._fail("Java ME 程序已退出")
            elif self._png:
                self._fail("Java ME 游戏意外中断，请检查所需的系统接口和厂商扩展")
            else:
                self._fail("Java ME 启动失败，请检查 MIDlet 格式或机型扩展")

    def _watchdog(self):
        # A cold JVM on a throttled Windows laptop may take > 25s. The first
        # frame still appears immediately, and close() cancels this wait.
        if not self._connected.wait(60):
            self._fail("Java ME 启动超时，请换用兼容的本地 MIDlet")
        while not self._stop.wait(5):
            try:
                used = count = 0
                for file in (self.save_dir / ".microemulator").rglob("*"):
                    used += file.stat().st_size
                    count += 1
                    if used>16*1024**2 or count>1024:
                        self._fail("该游戏存档超过本机限制")
                        return
            except OSError:
                pass  # an RMS file may be deleted while being enumerated

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._stop.set()
            self._connected.set()
            if self._proc is not None:
                try:
                    self._proc.wait(timeout=.55)
                except subprocess.TimeoutExpired:
                    # Windows may still be releasing pipes after a resume from sleep.
                    # Close the kill-on-close job even if the final wait times out.
                    if self._group:
                        self._group.close()
                    else:
                        self._proc.kill()
                    try:
                        self._proc.wait(timeout=1.5)
                    except subprocess.TimeoutExpired:
                        # Don't close buffered streams while their reader owns the lock.
                        threading.Thread(target=self._reap,daemon=True,name="K21-ME-close").start()
                        return
            self._cleanup()

    def _reap(self):
        self._proc.wait()
        self._cleanup()

    def _cleanup(self):
        if self._proc is not None:
            if self._group:
                self._group.close()
            for thread in getattr(self,"_threads",()):
                if thread.ident and thread is not threading.current_thread():
                    thread.join(timeout=.25)
            for stream in (self._proc.stdin,self._proc.stdout,self._proc.stderr):
                try:
                    stream.close()
                except OSError:
                    pass
        self._tmp.cleanup()
