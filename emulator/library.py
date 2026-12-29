"""Content-addressed, per-user library. Import does not launch code or follow links in packages."""
from pathlib import Path
import os, hashlib, time, re, json, zipfile, struct, threading, tempfile
from collections import Counter

M=1024*1024
SYMBIAN={'sis','sisx','n-gage','zip'}
MAX={'mrp':32*M,'jar':32*M,'apk':256*M,'sis':256*M,'sisx':256*M,'n-gage':512*M,'zip':256*M}
SIZES={'auto','128x128','128x160','176x208','176x220','208x208','240x320','320x240','360x640','480x640'}
BUILTINS=[
    ('neon','星际穿梭','arcade','orbit','', '左右移动，5 或确认键冲刺'),
    ('lights','九宫灯','mrp','light','games/NineLights.mrp','数字 1–9 翻转邻灯，# 重置'),
    ('snake','像素小蛇','arcade','snake','','方向键转弯，确认键暂停'),
    ('jlights','九宫灯 · Java','jar','java','java/demo/NineLights.jar','数字键点亮九宫格'),
    ('jtest','按键实验室','jar','keys','games/KeyLab.jar','试试同时按住方向键和 5'),
    ('mtest','MRP 测键','mrp','keys','games/KeyLab.mrp','观察同时按下的键，右软键退出'),
    ('k21','拾光 K21','apk','droid','games/K21-debug.apk','Android 测试桌面，按 2 再按 1 玩小蛇')
]
def digest(file):
    with file.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def clean(s):
    return ''.join(ch for ch in str(s) if ch.isprintable())[:64].strip()
def require(v,msg):
    if not v:raise ValueError(msg)
def mrp_name(path):
    data=path.read_bytes()
    require(len(data)>20 and data[:4]==b'MRPG','文件缺少 MRPG 标识')
    start,length,index=struct.unpack_from('<III',data,4)
    start+=8
    require(16<=start<length==len(data),'MRP 长度或偏移有误')
    indexed=start>240
    at,end=(index,start) if indexed else (start,length)
    require(16<=at<end,'MRP 索引无效')
    entries=0
    while at<end:
        require(at+4<=end and entries<16384,'MRP 目录损坏或条目过多')
        n,=struct.unpack_from('<I',data,at);at+=4
        require(0<n<128 and at+n+(12 if indexed else 4)<=end,'MRP 目录不完整')
        key=data[at:at+n].rstrip(b'\0').replace(b'\\',b'/');at+=n
        require(key and not key.startswith(b'/') and b'..' not in key.split(b'/') and b':' not in key and b'\0' not in key,'MRP 资源名异常')
        if indexed:
            off,size=struct.unpack_from('<II',data,at);at+=12
        else:
            off=at+4;size,=struct.unpack_from('<I',data,at);at=off+size
        require(start<=off<=off+size<=length,'MRP 资源超出文件长度')
        entries+=1
    require(at==end and entries,'MRP 目录不完整')
    return clean(data[28:52].split(b'\0')[0].decode('gb18030','ignore')) if start>=52 else ''
def jar_name(path):
    with zipfile.ZipFile(path) as z:
        items=z.infolist()
        require(len(items)<=12000 and sum(i.file_size for i in items)<=96*M,'JAR 解压后过大')
        names={i.filename for i in items}
        require(len(names)==len(items) and all(not x.startswith('/') and '\\' not in x and ':' not in x and '..' not in x.split('/') for x in names),'JAR 存在异常路径或重复条目')
        require('META-INF/MANIFEST.MF' in names and z.getinfo('META-INF/MANIFEST.MF').file_size<=65536,'需要带清单的 Java ME JAR')
        text=z.read('META-INF/MANIFEST.MF').decode('utf8','replace')
        meta={k.strip().lower():v.strip() for line in re.sub(r'\r?\n ','',text).splitlines() for k,sep,v in [line.partition(':')] if sep}
        entry=meta.get('midlet-1','').split(',')
        require(len(entry)==3 and entry[2].strip().replace('.','/')+'.class' in names,'需要 Java ME 游戏，未找到 MIDlet-1 入口类')
        return clean(meta.get('midlet-name') or entry[0])
def inspect(path,kind):
    try:
        if kind in SYMBIAN:
            from packages import inspect_symbian
            return inspect_symbian(path,kind)
        if kind=='mrp':return mrp_name(path)
        if kind=='jar':return jar_name(path)
        if kind=='apk':
            from droid.runner import inspect_apk
            return inspect_apk(path).package
    except (zipfile.BadZipFile,KeyError,UnicodeError,struct.error,NotImplementedError) as exc:
        raise ValueError('安装包损坏或格式不支持') from exc
    raise ValueError('不支持该文件类型')
class Library:
    def __init__(self,root,data):
        self.root,self.data=root,data
        models=json.loads((root/'devices.json').read_text('utf8'))
        self.devices={m['id']:m for m in models}
        require(len(self.devices)==len(models) and 'nokia' in self.devices,'机型目录缺少默认机型或存在重复编号')
        self.store=data/'library.json'
        self.lock=threading.RLock()
        for name in ['packages','saves','incoming']:(data/name).mkdir(parents=True,exist_ok=True)
        self.state={'items':{},'history':{},'prefs':{}}
        if self.store.is_file():self.state.update(json.loads(self.store.read_text('utf8')))
        self.base={}; self.known={}
        for i,title,kind,art,relative,hint in BUILTINS:
            if relative and not (root/relative).is_file(): continue
            self.base[i]=dict(id=i,title=title,kind=kind,art=art,hint=hint,builtin=True)
            if relative:self.known[digest(root/relative)]=i
        self.files={i:root/relative for i,_,_,_,relative,_ in BUILTINS if relative}
        pal=data/'engines'/'sdlpal'/'sdlpal.exe'
        if pal.is_file() and (pal.parent/'sss.mkf').is_file():
            self.files['pal98']=pal
            self.base['pal98']=dict(id='pal98',title='仙剑奇侠传 98 · 柔情篇',kind='pal',art='pal',builtin=True,
                hint='本机无声版 · 方向键移动，中键或 5 确认，右软键返回或打开菜单。使用独立的 SDLPAL 兼容引擎。')
    def commit(self):
        with tempfile.NamedTemporaryFile('w',dir=self.data,encoding='utf8',delete=False) as temp:
            json.dump(self.state,temp,ensure_ascii=False,indent=1)
        os.replace(temp.name,self.store)
    def items(self):
        with self.lock:
            all_items=[*self.state['items'].values(),*self.base.values()]
            if 'pal98' in self.base:
                all_items.sort(key=lambda game: game['id']!='pal98')
            return [dict(entry,**self.state['history'].get(entry['id'],{})) for entry in all_items]
    def find(self,i):
        with self.lock:
            item=self.base.get(i) or self.state['items'].get(i)
            require(item,'游戏已经移出库')
            path=self.files.get(i) or self.data/'packages'/(i+'.'+item['kind'])
            if item['kind']!='arcade': require(path.is_file(),'无法读取游戏副本，请重新导入')
            return item,path
    def add(self,path,name):
        kind=Path(name).suffix[1:].lower()
        require(kind in MAX,'支持 MRP、JAR、APK、SIS、SISX、.n-gage 和一代卡带 ZIP。JAD 请选对应的 JAR')
        require(0<path.stat().st_size<=MAX[kind],'文件为空或过大')
        ident=digest(path)
        with self.lock:
            if ident in self.known:return self.known[ident],True
            if ident in self.state['items']:return ident,True
        raw=inspect(path,kind)
        title=(clean(Path(name).stem) if kind=='apk' or kind in SYMBIAN else raw) or clean(Path(name).stem) or '新游戏'
        with self.lock:
            if ident in self.state['items']:return ident,True
            dest=self.data/'packages'/(ident+'.'+kind)
            os.replace(path,dest)
            game=dict(id=ident,title=title,kind=kind,art=kind,hint=raw if kind=='apk' or kind in SYMBIAN else clean(name),builtin=False)
            self.state['items']={ident:game,**self.state['items']}
            self.commit()
            return ident,False
    def meta(self,i,op,value=None):
        with self.lock:
            item,path=self.find(i)
            history=self.state['history'].setdefault(i,{})
            if op=='favorite':history['favorite']=not history.get('favorite',False)
            elif op=='played':history['last']=int(time.time()*1000)
            elif op=='size':
                require(item['kind']=='jar' and value in SIZES,'无效的 Java 屏幕尺寸')
                history['size']=value
            elif op=='keys':
                require(item['kind']=='apk' and type(value) is dict and len(value)<=20,'无效的触屏映射')
                for key,point in value.items():
                    require(key in {'U','D','L','R','OK','LS','RS','CALL',*'0123456789*#'} and
                            type(point) is list and len(point)==2 and
                            all(type(v) in (float,int) and 0<=v<=1 for v in point),'触屏按键坐标无效')
                history['keys']=value
            elif op=='rename':
                name=clean(value)
                require(name,'名称不能为空')
                history['name']=name
            elif op=='score':
                require(i in ('neon','snake') and type(value) is int and 0<=value<10**9,'分数无效')
                history['score']=max(history.get('score',0),value)
            elif op=='delete':
                require(not item.get('builtin'),'内置项目不能移除')
                self.state['items'].pop(i)
                self.state['history'].pop(i,None)
                self.commit()
                path.unlink(missing_ok=True)
                return
            else:raise ValueError('未知操作')
            self.commit()
    def prefs(self,values):
        valid={'model':self.devices,'pin':(True,False),'sound':(True,False),'pixel':(True,False),'large':(True,False)}
        with self.lock:
            for k,v in values.items():
                if k in valid and v in valid[k]:self.state['prefs'][k]=v
            self.commit()
    def symbian_record(self,i,**updates):
        with self.lock:
            require(self.find(i)[0]['kind'] in SYMBIAN,'请选择塞班安装包')
            self.state['history'].setdefault(i,{}).update(updates)
            self.commit()
    def save_dir(self,i):
        self.find(i)
        target=self.data/'saves'/i
        target.mkdir(parents=True,exist_ok=True)
        return target
