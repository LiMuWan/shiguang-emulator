"""Local package intake. Import, guest installation and starting an app are separate actions."""
import re
import struct
from library import SYMBIAN, require, digest

def inspect_symbian(path, kind):
    """Read only the container header. The guest installer interprets the payload."""
    if kind=='zip':
        from symbian import engine
        engine.validate_card(path)
        return 'N-Gage 一代 · 只读卡带 · 需原版 N-Gage 或 QD 固件'
    size=path.stat().st_size
    with path.open('rb') as f:
        header=f.read(96)
    require(len(header)>=64,'安装包过短，文件可能不完整')
    uid1,uid2,uid3=struct.unpack_from('<III',header)
    if kind=='n-gage':
        # The N-Gage 2.0 service, not a SIS installer, validates this opaque package.
        require(size>=1024 and not header.lstrip().lower().startswith(
            (b'mz',b'pk\x03\x04',b'<html',b'<!doctype',b'<?xml',b'\x7felf')) and
            uid1!=0x10201A7A and uid3!=0x10000419 and any(header),
            '请选择原始 .n-gage 游戏文件。平台安装包请用 SIS 或 SISX 导入')
        return 'N-Gage 2.0 · 需由设备内的 Games 平台验证'
    if uid1==0x10201A7A:
        field,length=struct.unpack_from('<II',header,16)
        require(field==12 and 32<=length<=size-24,'SISContents 缺失或安装包已截断')
        return f'Symbian 9+ · 安装包 UID 0x{uid3:08X}'
    require(uid3==0x10000419 and kind=='sis' and len(header)>=68,'无法识别塞班安装包，可能已损坏或扩展名有误')
    languages,files=struct.unpack_from('<HH',header,18)
    lang_off,file_off=struct.unpack_from('<II',header,48)
    require(0<languages<=256 and 64<=lang_off<=size-languages*2 and
            (not files or 64<=file_off<size),'旧版 SIS 文件头异常或已截断')
    return f'Symbian 早期版本 · 安装包 UID 0x{uid1:08X} · 需匹配早期系统'

def manage(lib,body):
    from symbian import engine
    action=body.get('action')
    if action=='status':return engine.status()
    if action=='prepare':return engine.prepare()
    if action=='open':return engine.launch()
    if action=='apps':return {'apps':engine.list_apps()}
    if action in ('install','card'):
        require(body.get('confirm') is True,'请确认在虚拟设备中安装')
        identifier=body['id']
        item,path=lib.find(identifier)
        kind=item['kind']
        require(kind in SYMBIAN,'这不是塞班安装包')
        require(digest(path)==identifier,'安装包内容已更改，请重新导入')
        inspect_symbian(path,kind)
        if kind=='zip':
            require(action=='card','请使用一代 N-Gage 卡带挂载功能')
            result=engine.launch_card(path)
            return {**result,'games':lib.items()}
        require(action=='install','只允许挂载一代 N-Gage 卡带 ZIP')
        result=engine.install(path,kind)
        state=result.get('state')
        if state in ('installed','staged'):
            added=result.get('added',[])
            uid=added[0]['uid'] if len(added)==1 else result.get('uid')
            lib.symbian_record(identifier,symState=state,symUid=uid)
        return {**result,'games':lib.items()}
    if action=='launch':
        uid=body.get('uid','')
        require(isinstance(uid,str) and re.fullmatch('0[xX][0-9a-fA-F]{8}',uid),'应用 UID 无效')
        # Package UID and executable UID need not match. Never run an arbitrary file path.
        app=next((a for a in engine.list_apps() if a['uid'].lower()==uid.lower()),None)
        require(app,'当前设备中找不到这个应用，请刷新应用列表')
        ident=body.get('id')
        if ident:require(lib.find(ident)[0]['kind'] in SYMBIAN,'请选择塞班安装包')
        result=engine.launch(app['uid'])
        if ident:
            lib.symbian_record(ident,symUid=app['uid'])
            # History is recorded only when a frame arrives at the handset.
        return {**result,'games':lib.items()}
    raise ValueError('未知塞班操作')

