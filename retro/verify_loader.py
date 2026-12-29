"""Offline checksum and native ABI verification for one pinned upstream release. Does not install it."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

if len(sys.argv) != 2:
    raise SystemExit("python verify_loader.py PATH_TO_J2ME_Loader-1.9.1-open-release.apk")
apk = Path(sys.argv[1])
digest = sha256()
with apk.open("rb") as source:
    for piece in iter(lambda: source.read(1024 * 1024), b""):
        digest.update(piece)
if digest.hexdigest()!="e6ee43371bf05fdca7bbe88ae0ffc3d0d9a2ebd4a0312fea2b85d10568fabbc9":
    raise SystemExit("File differs from pinned GitHub 1.9.1-open APK. Verify source and version.")
with ZipFile(apk) as z:
    abi = {name.split("/")[1] for name in z.namelist() if name.startswith("lib/") and name.endswith(".so")}
if not {"armeabi-v7a", "arm64-v8a"} <= abi:
    raise SystemExit("Expected both ARM ABIs")
print("PASS J2ME Loader 1.9.1-open", digest.hexdigest(), sorted(abi))
