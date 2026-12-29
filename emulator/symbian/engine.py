"""Portable Windows x64 EKA2L1 bridge. Setup is explicit and never supplies firmware.

Uses the upstream Qt CLI without its debug HTTP listener. The current directory
must be the engine directory on Windows (config.yml, devices.yml and saves).
https://github.com/EKA2L1/EKA2L1/tree/master/src/emu/qt/src
"""
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading

ROOT = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'ShiguangPlay' / 'engines' / 'eka2l1'
EXE = 'eka2l1_qt.exe'
ASSET = 'EKA2L1-Windows-x86_64.zip'
RELEASE = 'https://api.github.com/repos/EKA2L1/EKA2L1/releases/tags/continous'
DOWNLOAD = 'https://github.com/EKA2L1/EKA2L1/releases/download/continous/' + ASSET
GAMES_UID = '0x20003B78'
_LOCK = threading.RLock()
_MIB = 1024 * 1024
_NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
_CHILD = None


def _get(url):
    return urlopen(Request(url, headers={'User-Agent': 'ShiguangPlay/1.0'}), timeout=60)


def _fetch(path):
    # The upstream "continous" asset is replaced on release. Trust only its
    # GitHub release metadata, never a checksum/URL provided by the web UI.
    with _get(RELEASE) as response:
        metadata = json.loads(response.read(_MIB))
    asset = next((a for a in metadata['assets'] if a['name'] == ASSET), {})
    size, digest = asset.get('size', 0), asset.get('digest') or ''
    if (asset.get('browser_download_url') != DOWNLOAD or not 0 < size <= 256 * _MIB
            or not re.fullmatch('sha256:[0-9a-f]{64}', digest)):
        raise RuntimeError('GitHub 未提供可核验的 EKA2L1 Windows x64 官方版本。')
    sha = hashlib.sha256()
    with _get(DOWNLOAD) as response, path.open('xb') as out:
        while block := response.read(_MIB):
            if out.tell() + len(block) > size:
                raise RuntimeError('EKA2L1 下载大小与发布信息不符。')
            sha.update(block)
            out.write(block)
        if out.tell() != size or 'sha256:' + sha.hexdigest() != digest:
            raise RuntimeError('EKA2L1 下载校验失败，未安装。请重试。')
    return digest


def _quiet():
    if os.name!='nt':return None
    startup=subprocess.STARTUPINFO()
    startup.dwFlags=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=0
    return startup


def _run(folder, *args, timeout=60):
    try:
        result = subprocess.run([str(folder / EXE), *args], cwd=folder, timeout=timeout, startupinfo=_quiet(),
                                creationflags=_NO_WINDOW, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError('EKA2L1 响应超时，请在引擎中检查设备和应用列表。') from exc
    except OSError as exc:
        raise RuntimeError('无法运行 EKA2L1，请检查 Windows x64 和 VC++ 运行库。') from exc
    # The Qt command parser returns -1 even for the successful --list commands.
    if result.returncode not in (0, -1, 0xffffffff):
        raise RuntimeError(f'EKA2L1 退出异常 (0x{result.returncode & 0xffffffff:08X})。请检查运行库和设备固件。')
    return result.stdout.decode('utf-8', 'replace')


def _extract(archive, target):
    with ZipFile(archive) as z:
        if len(z.infolist()) > 10000 or sum(i.file_size for i in z.infolist()) > 800 * _MIB:
            raise RuntimeError('EKA2L1 安装包大小异常。')
        for entry in z.infolist():
            name = entry.filename
            if ('\\' in name or ':' in name or name.startswith('/') or '..' in name.split('/')
                    or (entry.external_attr >> 16) & 0o170000 == 0o120000):
                raise RuntimeError('EKA2L1 安装包包含异常路径。')
        z.extractall(target)
    help_text = _run(target, '--help', timeout=20)
    if not all(option in help_text for option in ('--install', '--listdevices', '--listapp', '--run')):
        raise RuntimeError('下载的 EKA2L1 版本未提供所需的命令行接口。')


def prepare():
    """Provision only an absent engine. Never upgrade or overwrite a profile."""
    with _LOCK:
        if os.name != 'nt':
            raise RuntimeError('当前只提供 Windows x64 版 EKA2L1。')
        state = status()
        if state['installed']:
            return state
        if ROOT.exists():
            raise RuntimeError('EKA2L1 目录已存在但缺少必要文件。为保护已有数据，未覆盖该目录。')
        try:
            ROOT.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=ROOT.parent, prefix='eka-') as work:
                archive, staging = Path(work) / ASSET, Path(work) / 'engine'
                sha = _fetch(archive)
                _extract(archive, staging)
                (staging / 'shiguang-source.txt').write_text(DOWNLOAD + '\n' + sha + '\n', encoding='ascii')
                staging.rename(ROOT)
        except (OSError, ValueError, KeyError, BadZipFile) as exc:
            raise RuntimeError('EKA2L1 准备失败，请检查 GitHub 连接、可用空间及本地目录。') from exc
        return status()


def _lines(path):
    try:
        with path.open('r', encoding='utf-8-sig', errors='replace') as f:
            return f.read(_MIB).splitlines()
    except OSError:
        return []


def _scalar(value):
    # Read only the scalar forms emitted by EKA2L1's YAML::Emitter.
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        try:
            return json.loads(value)
        except ValueError:
            return value[1:-1]
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value.split(' #', 1)[0].strip()


def _profile():
    config = {}
    for line in _lines(ROOT / 'config.yml'):
        key, _, value = line.partition(':')
        if key in ('data-storage', 'device'):
            config[key] = _scalar(value)
    storage = ROOT / (config.get('data-storage') or 'data')
    records = []
    for line in _lines(storage / 'devices.yml'):
        key, sep, value = line.partition(':')
        if not sep or not key.strip() or key.lstrip().startswith('#'):
            continue
        if not key[0].isspace():
            code = _scalar(key)
            records.append({'code': code})
        elif records and key.strip() in ('model', 'pending-deletion', 'isolated-drives'):
            records[-1][key.strip()] = _scalar(value)
    devices = [d for d in records if d.get('pending-deletion') != 'true']
    for device in devices:
        code = device['code'].lower()
        rom = storage / 'roms' / code / 'SYM.ROM'
        device['valid'] = bool(re.fullmatch(r'[a-z0-9][a-z0-9_. -]{0,63}', code)
                               and rom.is_file() and rom.stat().st_size
                               and (storage / 'drives' / 'z' / code).is_dir())
    index = config.get('device', '0')
    current = devices[int(index)] if re.fullmatch(r'[0-9]{1,5}', index) and int(index) < len(devices) else {}
    return storage, devices, current


def _running():
    if _CHILD is not None and _CHILD.poll() is None:
        return True
    # An engine window can outlive its launcher. Verify both PID and image
    # before preventing a second writer to the same persistent drives.
    pid = ''.join(_lines(ROOT / 'shiguang.pid'))
    if (os.name != 'nt' or not re.fullmatch(r'[0-9]{1,10}', pid)
            or (_CHILD is not None and _CHILD.pid == int(pid))):
        return False
    kernel = ctypes.WinDLL('kernel32')
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, int(pid))
    if not handle:
        return False
    try:
        exit_code = ctypes.c_ulong()
        if not kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(exit_code)) or exit_code.value != 259:
            return False
        size = ctypes.c_ulong(32768)
        image = ctypes.create_unicode_buffer(size.value)
        if kernel.QueryFullProcessImageNameW(ctypes.c_void_p(handle), 0, image, ctypes.byref(size)):
            return Path(image.value) == ROOT / EXE
        return False
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def status():
    """Read the current device without starting Qt or changing the profile."""
    installed = all((ROOT / file).is_file() for file in (EXE, 'Qt6Core.dll', 'qt/plugins/platforms/qwindows.dll'))
    storage, devices, current = _profile() if installed else (ROOT / 'data', [], {})
    running = installed and _running()
    ready = bool(current.get('valid'))
    name = current.get('model') or current.get('code', '')
    if not installed:
        message = '需先下载 EKA2L1 Windows x64 引擎。'
    elif running:
        message = 'EKA2L1 正在运行。完成操作后请先关闭引擎窗口，再刷新应用列表。'
    elif not ready:
        message = '请打开 EKA2L1，在“文件 → 安装 → 设备”中添加自己的兼容固件并选择设备。'
    else:
        message = '当前 Symbian 设备为 ' + name
    return dict(installed=installed, ready=ready, running=running, folder=str(ROOT),
                devices=[d.get('model') or d['code'] for d in devices], device=name,
                storage=str(storage), message=message)


def _require_idle(device=True):
    state = status()
    if not state['installed'] or state['running'] or (device and not state['ready']):
        raise RuntimeError(state['message'])


def _parse_apps(text):
    # Each registration is a caption and *application* UID. A SIS package UID
    # is not interchangeable and a single package can contain several apps.
    return [{'uid': '0x' + uid.upper(), 'name': name.strip() or '0x' + uid.upper()}
            for name, uid in re.findall(r'(?m)^[ \t]*\d+ : ([^\r\n]*?) \(0x([\da-fA-F]{8})\)\r*$', text)]


def list_apps():
    with _LOCK:
        _require_idle()
        output = _run(ROOT, '--listapp')
        if "Can't get app list server" in output or 'Unknown argument:' in output:
            raise RuntimeError('EKA2L1 无法读取应用列表，请确认当前设备可启动。')
        return _parse_apps(output)


def _stage_ngage(path, apps):
    # Upstream control/src/native.cpp stages N-Gage 2.0 packages on the
    # current E drive. --runng is only for first-generation mounted cards.
    if not any(app['uid'] == GAMES_UID for app in apps):
        raise RuntimeError('当前设备缺少 N-Gage 2.0 客户端。请先安装兼容的客户端 SIS。')
    storage, _, device = _profile()
    if not device.get('valid'):
        raise RuntimeError('当前 Symbian 设备不可用。')
    drives = storage / 'drives'
    if device.get('isolated-drives') == 'true':
        drives = drives / device['code'].lower()
    inbox = drives / 'e' / 'n-gage'
    inbox.mkdir(parents=True, exist_ok=True)
    with path.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    target = inbox / ('sg-' + digest[:24] + '.n-gage')
    if target.exists():
        with target.open('rb') as existing:
            if hashlib.file_digest(existing, 'sha256').hexdigest() != digest:
                raise RuntimeError('N-Gage 目录有同名文件，已保留原文件。')
    else:
        with tempfile.TemporaryDirectory(dir=inbox, prefix='sg-') as stage:
            candidate = Path(stage) / 'package.tmp'
            shutil.copyfile(path, candidate)
            candidate.rename(target)
    return dict(state='staged', uid=GAMES_UID, apps=apps, added=[],
                message='已传入虚拟手机的 E:\\n-gage 目录。请启动 N-Gage 2.0 客户端，在手机内完成安装。')


def install(path, kind='sis'):
    path = Path(path)
    kind = kind.lower().lstrip('.')
    suffix = path.suffix.lower()
    if kind not in ('sis', 'sisx', 'n-gage') or suffix not in (('.n-gage',) if kind == 'n-gage' else ('.sis', '.sisx')):
        raise ValueError('仅接受 SIS、SISX 或 N-Gage 2.0 游戏包。')
    if not path.is_file() or not path.stat().st_size:
        raise ValueError('安装包不存在或为空。')
    with _LOCK:
        apps = list_apps()
        if kind == 'n-gage':
            return _stage_ngage(path, apps)
        # Qt's Windows CLI reads narrow argv. Stage under an ASCII relative
        # name, including when the user profile or the source path is Chinese.
        with tempfile.TemporaryDirectory(dir=ROOT, prefix='sg-') as temp:
            local = Path(temp) / ('package' + suffix)
            shutil.copyfile(path, local)
            # --install alone leaves a GUI running. A following --listdevices
            # prints a success marker and exits only if installation succeeded.
            text = _run(ROOT, '--install', str(local.relative_to(ROOT)), '--listdevices', timeout=180)
        if not re.search(r'(?m)^\d+ : [^\r\n]*, epocver:', text):
            raise RuntimeError('EKA2L1 未确认安装成功。请核对固件、依赖和安装包，或在引擎内手动安装。')
        try:
            after = list_apps()
        except (RuntimeError, OSError):
            return dict(state='installed', apps=[], added=[], message='安装成功，请稍后刷新应用列表。')
        known = {app['uid'] for app in apps}
        added = [app for app in after if app['uid'] not in known]
        return dict(state='installed', apps=after, added=added,
                    message='安装成功。' if added else '安装成功，未发现新的独立启动入口。')


def _card_entries(path):
    if path.is_symlink() or os.path.isjunction(path):
        raise ValueError('请选择实际的卡带目录或 ZIP 文件。')
    if path.is_dir():
        for parent, folders, files in os.walk(path, followlinks=False):
            for name in folders + files:
                source = Path(parent) / name
                if source.is_symlink() or os.path.isjunction(source):
                    raise ValueError('卡带目录不能含有链接。')
                if source.is_file():
                    yield source.relative_to(path).as_posix(), source.stat().st_size
    elif path.suffix.lower() == '.zip' and path.is_file():
        with ZipFile(path) as archive:
            for entry in archive.infolist():
                if (entry.flag_bits & 1 or entry.compress_type not in (0, 8)
                        or (entry.external_attr >> 16) & 0o170000 == 0o120000):
                    raise ValueError('需要未加密、无链接的标准 ZIP 卡带。')
                yield entry.filename, entry.file_size
    else:
        raise ValueError('请选择含 System 目录的一代 N-Gage 卡带 ZIP 或目录。')


def validate_card(path):
    """Check an original game-card file tree without unpacking it or executing it."""
    names, files = set(), set()
    size = 0
    try:
        for name, length in _card_entries(Path(path)):
            size += length
            if len(names) >= 30000 or size > 512 * _MIB:
                raise ValueError('卡带文件过多或解压后超过 512 MB。')
            parts = name.removesuffix('/').split('/')
            if (re.search(r'[\x00-\x1f:*?"<>|\\]', name) or len(name) > 512
                    or any(not part or part.endswith((' ', '.')) or Path(part).is_reserved() for part in parts)):
                raise ValueError('卡带中有异常路径。')
            normalized = name.casefold()
            if normalized in names:
                raise ValueError('卡带中有重复路径。')
            names.add(normalized)
            if length:
                files.add(normalized)
    except (BadZipFile, OSError, NotImplementedError) as exc:
        raise ValueError('无法读取卡带，请检查目录或 ZIP 是否完整。') from exc
    # The CLI accepts one game, optionally accompanied by a second build in
    # the <code>_1 folder and a Browser directory. APP and AIF are paired.
    prefix = 'system/apps/'
    codes = {name.split('/')[2] for name in files if name.startswith(prefix) and name.count('/') >= 3}
    codes.discard('browser')
    if len(codes) > 1 and not (len(codes) == 2 and any(code + '_1' in codes for code in codes)):
        raise ValueError('一张卡带只支持一个游戏。')
    for code in codes:
        stem = f'{prefix}{code}/{code}'
        if stem + '.app' in files and stem + '.aif' in files:
            return True
    raise ValueError('卡带根目录需有 System/Apps/游戏目录，包含同名的 APP 和 AIF 文件。')


def _spawn(options, message):
    global _CHILD
    _CHILD = subprocess.Popen([str(ROOT / EXE), *options], cwd=ROOT, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              creationflags=_NO_WINDOW, startupinfo=_quiet() if options else None)
    try:
        (ROOT / 'shiguang.pid').write_text(str(_CHILD.pid), encoding='ascii')
    except OSError:
        pass
    if _CHILD.poll() is not None:
        raise RuntimeError('EKA2L1 未启动，请检查应用和当前固件。')
    return dict(pid=_CHILD.pid, message=message)


def launch_card(path):
    """Read-only first-generation card mount. No MMC or DRM settings are changed."""
    path = Path(path).absolute()
    with _LOCK:
        _require_idle()
        validate_card(path)
        try:
            argument = os.path.join('.', os.path.relpath(path, ROOT))
        except ValueError:  # Different volume.
            argument = str(path)
        stage = None
        try:
            if not argument.isascii():
                if path.is_dir() and ROOT.is_relative_to(path):
                    raise ValueError('卡带目录不能包含模拟器目录。')
                # Narrow argv on Windows. An ordinary content-addressed ZIP in
                # the library already has a safe ASCII path relative to ROOT.
                stage = tempfile.TemporaryDirectory(dir=ROOT, prefix='sg-card-')
                source = Path(stage.name) / ('card' if path.is_dir() else 'card.zip')
                (shutil.copytree if path.is_dir() else shutil.copyfile)(path, source)
                argument = str(source.relative_to(ROOT))
            reply = _spawn(['--mount', argument, '--runng'], '已请求 EKA2L1 以只读方式加载一代 N-Gage 卡带。')
        except Exception:
            if stage:
                stage.cleanup()
            raise
        if stage:
            def release(child, temp):
                child.wait()
                temp.cleanup()
            threading.Thread(target=release, args=(_CHILD, stage), daemon=True).start()
        return reply


def launch(uid=None):
    """Open the device manager or a registered app by hexadecimal UID."""
    args = []
    if uid is not None:
        text = f'{uid:X}' if isinstance(uid, int) else str(uid).strip()
        if not re.fullmatch(r'(?:0[xX])?[0-9a-fA-F]{1,8}', text) or not int(text, 16):
            raise ValueError('需要有效的 Symbian 应用 UID。')
        # FreeDink's SDL port maps the action/click key to Symbian left Ctrl.
        # A dedicated profile keeps cursor navigation in game, and leaves
        # the user's default and Games profiles untouched.
        if int(text,16)==0xF01F9B4D:
            directory=ROOT/'bindings'
            source=directory/'default.yml'
            dest=directory/'shiguang-freedink.yml'
            if source.is_file() and not dest.exists():
                original=source.read_text('utf-8-sig')
                profile=re.sub(r'(keycode:\s*16777220\s+target:\s*)167\b',r'\g<1>22',original,count=1)
                if profile!=original:
                    with dest.open('x',encoding='utf-8') as out:out.write(profile)
            if dest.is_file():args+=['--keybindprofile','shiguang-freedink']
        args += ['--run', f'0x{int(text, 16):08X}']
    with _LOCK:
        _require_idle(uid is not None)
        return _spawn(args, '正在接入手机屏幕。' if uid is not None
                      else '已打开 EKA2L1。可在“文件 → 安装 → 设备”中导入自己的固件。')

