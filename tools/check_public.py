"""Validate the Git index before publishing. Run python -B tools/check_public.py after git add.

Reads only staged blobs (also works on a clean CI checkout). No network, external
dependencies, generated files or local configuration files are required.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "game-packages/SHA256SUMS.txt"
SAMPLES = {
    "K21-debug.apk": ("emulator/games/K21-debug.apk", "android/out/K21-debug.apk"),
    "KeyLab.jar": ("emulator/games/KeyLab.jar", "retro/midlet/KeyLab.jar"),
    "KeyLab.mrp": ("emulator/games/KeyLab.mrp", "retro/mrp/KeyLab.mrp"),
    "NineLights.jar": ("emulator/java/demo/NineLights.jar",),
    "NineLights.mrp": ("emulator/games/NineLights.mrp", "retro/mrp/NineLights.mrp"),
}
# Only these versions of the reviewed third-party binary dependencies and
# corresponding source ZIPs may appear, even when given plausible filenames.
PINNED = {
    "emulator/java/archives/microemu-nokiaui-2.0.4.jar": "f2ed0f8526a5788091d1fd97d4e474c2ff777a1d94fade8f8396c9e5931ea9a8",
    "emulator/java/archives/microemulator-2.0.4.jar": "dbd5f3eb8365d3e839d6a203149e0e3776fc1a0585e16ac1fc23f76c9fcae1c6",
    "emulator/java/licenses/asm-3.1-sources.zip": "7192812253956896289973f2a8ae53813af5611ddcb8beca7f9fa5b88a79b003",
    "emulator/java/licenses/microemu-nokiaui-2.0.4-sources.zip": "d3ea4b9127cbb7064ce2d27be10480082258dc68f8a9a687b602651dc9222900",
    "emulator/java/licenses/microemulator-2.0.4-sources.zip": "8f8e4a311c4ec6ae18cc8da5d3a4ee90e024e780aa1838f571ac7f50faeb41fe",
    "emulator/desktop/Microsoft.Web.WebView2.Core.dll": "88a3b62f45225a811cdb85df6dfd95c2bff9a0e43e3b04f813b125eaca56cc9f",
    "emulator/desktop/Microsoft.Web.WebView2.WinForms.dll": "29fc954c3fde1749817d158f3dd5ebe9efd3b3ce9708d86092fb1e9f023a1cb0",
    "emulator/desktop/WebView2Loader.dll": "462b36fd1be6ca9f7563466a89e57c41ef4a4def3e0a84fa885d203aea4a3aaf",
}
PUBLIC_ROOTS = set("""
    .github .gitignore .gitattributes README.md K21.md LICENSE CONTRIBUTING.md
    SECURITY.md CHANGELOG.md THIRD_PARTY.md requirements-dev.txt handbook.html
    index.html android docs emulator game-packages hardware preview retro system
    tests tools
""".split())
PRIVATE = set("""
    .codex .ssh .aws .gnupg .idea .vscode .venv .env .gradle __pycache__
    private secrets backups credentials profiles userdata appdata library saves
    packages firmware firmwares rom roms drives jre jdk engines webview2 runtime
    .pytest_cache .ruff_cache node_modules dist
    塞班实测 中文rpg实测 java游戏实测
""".split())
BLOCKED = set("""
    .apk .aab .apks .xapk .ipa .sis .sisx .jar .mrp .n-gage .ngage .jad
    .exe .msi .msix .com .dll .sys .dylib .so .app .class .dex .wasm .pyc
    .zip .rar .7z .tar .gz .bz2 .xz .iso .img .bin .rom .vpl .rpkg .fpsx .rofs
    .key .pem .jks .p12 .pfx .keystore .kdbx .ppk .ovpn .idsig .crt .der
    .sav .db .sqlite .sqlite3 .log .dmp .bak .dat .pak .obb .rms .mid .midi .mp3 .ogg
    .mkf .rpg .tmp .kicad_prl .pyd .pyo .raw .aif .rofs2 .rofs3 .fps .binx
""".split())
SECRET = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
    rb"(?:gh[pousr]_|github_pat_|sk-(?:proj-)?|xox[baprs]-)[a-zA-Z0-9_-]{20,}|"
    rb"(?:AKIA|ASIA)[0-9A-Z]{16}|AIza[\w-]{35}|"
    rb"https?://[^/\s:@]+:[^/\s@]+@|"
    rb"""(?i:\b(?:password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret|secret[_-]?key|token)\b['"]?\s*[:=]\s*['"]?[a-z0-9_+./=-]{12,}(?![a-z0-9_+./=(\-]))"""
)
HOME_PATH = re.compile(rb"(?i)(?:[a-z]:/+users/|/(?:users|home)/)[^/\s'<>]+/")
# This upstream POM includes historical deployment URLs under its own build server's home.
UPSTREAM_POM_SHA = "46576a0d19c6b568f23e4b261e4b9db8f8b2b0dd9e89e426ed76ce2a645c8513"


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL)


def parse_manifest(raw: bytes) -> dict[str, str]:
    expected = {}
    for line in raw.decode("utf-8-sig").splitlines():
        match = re.fullmatch(r"([a-fA-F0-9]{64}) [ *](?:game-packages/)?(.+)", line)
        if not match:
            raise ValueError("invalid manifest")
        digest, name = match.groups()
        if name in expected or not (
            re.fullmatch(r"java-me/[A-Za-z0-9_-]+\.jar", name)
            or name in {"samples/" + s for s in SAMPLES}
            or name in {"README.md", "LICENSE.txt"}
        ):
            raise ValueError("unexpected manifest entry")
        expected[name] = digest.lower()
    if sum(n.startswith("java-me/") for n in expected) != 8:
        raise ValueError("expected eight Java ME games")
    if any("samples/" + s not in expected for s in SAMPLES):
        raise ValueError("missing sample checksums")
    return {"game-packages/" + k: v for k, v in expected.items()}


def private_path(path: str) -> bool:
    parts = path.casefold().split("/")
    name = parts[-1]
    return (
        path.partition("/")[0] not in PUBLIC_ROOTS
        or any(part in PRIVATE or part.startswith((".env", "openjdk", "jre-", "jdk-")) for part in parts)
        or name in {"library.json", "devices.yml", "local.properties", "id_rsa", "id_ed25519", ".netrc", ".npmrc"}
        or any(ord(c) < 32 or c in "\\:" for c in path)
    )


def main() -> int:
    if git("rev-parse", "--show-prefix").strip():
        raise ValueError("not at repository root")
    files = {}
    for row in git("ls-files", "-z", "--stage").split(b"\0"):
        if not row:
            continue
        header, name = row.split(b"\t", 1)
        mode, oid, stage = header.split()
        if stage != b"0" or mode not in {b"100644", b"100755"}:
            raise ValueError("not a regular staged file")
        files[name.decode("utf-8")] = oid
    if MANIFEST not in files:
        raise ValueError("manifest not staged")
    expected = parse_manifest(git("cat-file", "blob", files[MANIFEST].decode("ascii")))
    for sample, paths in SAMPLES.items():
        for path in paths:
            expected[path] = expected["game-packages/samples/" + sample]
    errors = []
    for path in expected.keys() - files.keys():
        errors.append(f"{path}: missing required file")
    roots = {s.replace("\\", "/").casefold().encode() for s in (str(ROOT), os.path.realpath(ROOT))}
    extras = {"hardware/keypad/keypad-EVT-A.zip", "retro/midlet/KeyLab.jad"}
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        for number, (path, oid) in enumerate(files.items(), 1):
            if private_path(path) or SECRET.search(path.encode()):
                errors.append(f"Index entry {number}: private or unsafe path")
                continue
            allowed = path in PINNED or path in expected or path in extras
            if not allowed and (Path(path).suffix.casefold() in BLOCKED
                                or path.startswith(("game-packages/java-me/", "game-packages/samples/"))):
                errors.append(f"{path}: unreviewed archive, binary or local data")
                continue
            proc.stdin.write(oid + b"\n")
            proc.stdin.flush()
            result, kind, size = proc.stdout.readline().split()
            if result != oid or kind != b"blob" or int(size) > 64 * 1024 * 1024:
                raise ValueError("unexpected git object")
            raw = proc.stdout.read(int(size))
            if len(raw) != int(size) or proc.stdout.read(1) != b"\n":
                raise ValueError("incomplete git object")
            digest = expected.get(path, PINNED.get(path))
            if digest and hashlib.sha256(raw).hexdigest() != digest:
                errors.append(f"{path}: SHA-256 mismatch")
            if not allowed and raw.startswith((b"MZ", b"PK\x03\x04", b"MRPG", b"\x7fELF", b"7z\xbc\xaf", b"\x7a\x1a\x20\x10")):
                errors.append(f"{path}: disguised executable or archive")
            if SECRET.search(raw):
                errors.append(f"{path}: possible credential")
            normalized = raw.replace(b"\0", b"").replace(b"\\", b"/").replace(b"//", b"/").lower()
            upstream_pom = (path == "emulator/java/licenses/microemu-2.0.4.pom"
                            and hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == UPSTREAM_POM_SHA)
            if (not upstream_pom and HOME_PATH.search(normalized)) or any(root in normalized for root in roots):
                errors.append(f"{path}: absolute local path")
        proc.stdin.close()
        if proc.wait() != 0:
            raise ValueError("git failed")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Public index OK: {len(files)} files, 8 Java ME games, 5 samples and their source copies.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError, ValueError):
        sys.exit("Cannot verify staged files. Check the Git index and game-packages/SHA256SUMS.txt (8 games, 5 samples).")
