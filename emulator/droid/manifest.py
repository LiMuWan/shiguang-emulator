"""Read a bounded binary Android manifest without invoking or extracting the APK."""

from __future__ import annotations

import re
import struct
import zipfile
import zlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import BinaryIO


@dataclass(frozen=True)
class ApkInfo:
    package: str
    activity: str
    min_sdk: int | None
    abis: tuple[str, ...]


_ANDROID = "http://schemas.android.com/apk/res/android"
_BAD = "APK 的二进制 AndroidManifest.xml 不完整或格式异常。"
_MAX_XML = 4 * 1024**2
_NO_INDEX = 0xFFFFFFFF
_PACKAGE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+")
_CLASS = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+")


def _require(condition: bool) -> None:
    if not condition:
        raise ValueError(_BAD)


def _strings(data: bytes, start: int, end: int, header: int):
    count, styles, flags, offset, style_offset = struct.unpack_from("<5I", data, start + 8)
    table = start + header
    limit = start + style_offset if style_offset else end
    _require(header >= 28 and count <= 100_000)
    _require(table + (count + styles) * 4 <= start + offset <= limit <= end)

    def length(pos, unit):
        _require(pos + unit <= limit)
        hi = int.from_bytes(data[pos : pos + unit], "little")
        pos += unit
        mark = 1 << (unit * 8 - 1)
        if hi & mark:
            _require(pos + unit <= limit)
            hi = ((hi - mark) << (unit * 8)) | int.from_bytes(data[pos : pos + unit], "little")
            pos += unit
        return hi, pos

    @lru_cache(maxsize=512)
    def read(index: int) -> str:
        _require(index < count)
        pos = start + offset + struct.unpack_from("<I", data, table + 4 * index)[0]
        if flags & 0x100:
            _, pos = length(pos, 1)
            size, pos = length(pos, 1)
            codec, term = "utf-8", b"\0"
        else:
            size, pos = length(pos, 2)
            size *= 2
            codec, term = "utf-16-le", b"\0\0"
        _require(size <= 4096 and pos + size + len(term) <= limit)
        _require(data[pos + size : pos + size + len(term)] == term)
        result = data[pos : pos + size].decode(codec)
        _require("\0" not in result)
        return result

    return read


def _events(data: bytes):
    tag, offset, total = struct.unpack_from("<HHI", data)
    _require(tag == 3 and offset == 8 and total == len(data))
    read = None
    stack = []
    rooted = False
    while offset < total:
        tag, head, size = struct.unpack_from("<HHI", data, offset)
        end = offset + size
        _require(8 <= head <= size and end <= total)
        if tag == 1:
            _require(read is None and head >= 28)
            read = _strings(data, offset, end, head)
        elif tag in (0x102, 0x103):
            ext = offset + head
            _require(read is not None and head >= 16 and ext + 8 <= end)
            ns, name_id = struct.unpack_from("<II", data, ext)
            name = read(name_id) if ns == _NO_INDEX else "_other"
            if tag == 0x103:
                _require(bool(stack) and stack.pop() == name)
            else:
                _require(ext + 20 <= end and len(stack) < 64)
                if not stack:
                    _require(not rooted and name == "manifest")
                    rooted = True
                stack.append(name)
                start, stride, count = struct.unpack_from("<3H", data, ext + 8)
                _require(
                    20 <= start and 20 <= stride and count <= 512 and ext + start + count * stride <= end
                )
                attrs = {}
                for i in range(count):
                    at = ext + start + i * stride
                    namespace, key, _, length, _, kind, val = struct.unpack_from("<3IHBBI", data, at)
                    _require(length == 8)
                    attr = read(key)
                    if attr in ("package", "split"):
                        if namespace != _NO_INDEX:
                            continue
                    elif attr in ("name", "enabled", "exported", "minSdkVersion"):
                        if namespace == _NO_INDEX or read(namespace) != _ANDROID:
                            continue
                    else:
                        continue
                    _require(attr not in attrs)
                    attrs[attr] = read(val) if kind == 3 else val if 16 <= kind <= 31 else None
                yield tuple(stack), attrs
        offset = end
    _require(rooted and not stack)


def _disabled(attrs, key):
    return attrs.get(key) in (0, "false", "0")


def _parse(data: bytes, abis: tuple[str, ...]) -> ApkInfo:
    minimum = None
    package = activity = candidate = ""
    app_seen = enabled = main = launch = False
    for path, attrs in _events(data):
        if len(path) == 1:
            package = attrs.get("package")
            if not isinstance(package, str) or len(package) > 240 or not _PACKAGE.fullmatch(package):
                raise ValueError("此 APK 包名无效或不受支持。")
            if attrs.get("split"):
                raise ValueError("这是分包 APK，请提供完整的单文件 APK。")
        elif path == ("manifest", "uses-sdk"):
            v = attrs.get("minSdkVersion")
            minimum = v if isinstance(v, int) else None
        elif path == ("manifest", "application"):
            _require(not app_seen)
            app_seen = True
            enabled = not _disabled(attrs, "enabled")
        elif path[:2] == ("manifest", "application") and path[2] in ("activity", "activity-alias"):
            if len(path) == 3:
                candidate = (
                    attrs.get("name")
                    if enabled and not any(_disabled(attrs, key) for key in ("enabled", "exported"))
                    else ""
                )
            elif path[3] == "intent-filter":
                if len(path) == 4:
                    main = launch = False
                elif len(path) == 5 and isinstance(candidate, str) and candidate:
                    main |= path[4] == "action" and attrs.get("name") == "android.intent.action.MAIN"
                    launch |= (
                        path[4] == "category" and attrs.get("name") == "android.intent.category.LAUNCHER"
                    )
                    if main and launch and not activity:
                        activity = candidate
    if not activity:
        raise ValueError("没有找到可从桌面启动的 MAIN / LAUNCHER 入口。")
    if activity.startswith("."):
        activity = package + activity
    elif "." not in activity:
        activity = package + "." + activity
    if len(activity) > 512 or not _CLASS.fullmatch(activity):
        raise ValueError("APK 入口名称无效或不受支持。")
    return ApkInfo(package, activity, minimum, abis)


def inspect_stream(stream: BinaryIO) -> ApkInfo:
    """Leave the descriptor open so the inspected bytes can be sent without reopening the path."""
    try:
        length = stream.seek(0, 2)
        if not 22 <= length <= 2 * 1024**3:
            raise ValueError("APK 长度异常，当前支持 2 GB 以内的单文件 APK。")
        stream.seek(max(0, length - 65557))
        tail = stream.read(65557)
        pos = tail.rfind(b"PK\x05\x06")
        _require(pos != -1 and pos + 22 <= len(tail))
        disk, cd_disk, n_disk, count, cd_len, _, comment = struct.unpack_from("<4H2IH", tail, pos + 4)
        if disk or cd_disk or n_disk != count or count >= 65535 or cd_len > 16 * 1024**2:
            raise ValueError("APK 目录过大或格式不受支持。")
        _require(pos + 22 + comment == len(tail) and tail[pos - 20 : pos - 16] != b"PK\x06\x07")
        with zipfile.ZipFile(stream, "r") as apk:
            entries = apk.infolist()
            manifests = [e for e in entries if e.filename == "AndroidManifest.xml"]
            if len(entries) != count or len(manifests) != 1:
                raise ValueError("APK 缺少唯一的 AndroidManifest.xml。")
            entry = manifests[0]
            _require(entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED))
            _require(0 < entry.file_size <= _MAX_XML and entry.compress_size <= _MAX_XML)
            _require(not entry.flag_bits & 1)
            abis = tuple(
                sorted(
                    {
                        m[1]
                        for e in entries
                        if (m := re.fullmatch(r"lib/([A-Za-z0-9_-]{1,32})/[^/]+\.so", e.filename))
                    }
                )
            )
            return _parse(apk.read(entry), abis)
    except (
        zipfile.BadZipFile,
        struct.error,
        zlib.error,
        UnicodeError,
        EOFError,
        NotImplementedError,
        OverflowError,
    ) as exc:
        raise ValueError(_BAD) from exc


def inspect_apk(path: Path) -> ApkInfo:
    try:
        with Path(path).open("rb") as stream:
            return inspect_stream(stream)
    except OSError as exc:
        raise ValueError("无法读取 APK，请重新选择文件。") from exc
