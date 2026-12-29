"""Optional, version-pinned vmrp WebAssembly host. No application or game packs downloaded."""
import hashlib,os,threading
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from tempfile import NamedTemporaryFile

SOURCE="https://vmrp.github.io/vmrp_v1.0/"
DIGESTS={
    "vmrp.js":"bceb7317693f65e01a7853d2fa6ec581aebc8da78d958c1942b32fa0771b5eb0",
    "vmrp.wasm":"98d418a73d4fa70787153d2e212225dbab7d8aa2c19161eea8568c21dfd969b7",
    "fs/cfunction.ext":"8f85e3cf8f0ed4a8e09eb658f9daba566989fbc06c510e4e76cd474dd275cad5",
    "fs/mythroad/system/gb12.uc2":"f8e9a443e28eecce3a99f0ebf26a197b1ef5e65bab5406054ff7e985d48274b3",
    "fs/mythroad/system/gb16.uc2":"6a6d819025765b4b967aa9dd5c7efc5c86b06265b73a14db91869b22bf3d2dd5",
}
CACHE=Path(os.getenv("LOCALAPPDATA",Path.home()))/"ShiguangPlay"/"vmrp-1"
install_lock=threading.Lock()
@lru_cache(maxsize=12)
def check(name,stamp,size):
    return hashlib.sha256((CACHE/name).read_bytes()).hexdigest()==DIGESTS[name]
def valid(name):
    if name not in DIGESTS:return False
    try:
        stat=(CACHE/name).stat()
        return check(name,stat.st_mtime_ns,stat.st_size)
    except OSError:return False
def ready():return all(valid(name) for name in DIGESTS)
def prepare(name,source=None):
    if valid(name):return
    target=CACHE/name
    if source is None:
        with urlopen(SOURCE+name,timeout=35) as f:data=f.read(4*1024**2)
    else:data=(Path(source)/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=DIGESTS[name]:raise ValueError("引擎文件版本与本机配置不一致")
    target.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=target.parent,delete=False) as tmp: tmp.write(data)
    os.replace(tmp.name,target)
def install(source=None):
    with install_lock,ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda name:prepare(name,source),DIGESTS))
    if not ready():raise RuntimeError("MRP 环境未就绪")
if __name__=='__main__':install(); print('vmrp files verified')
