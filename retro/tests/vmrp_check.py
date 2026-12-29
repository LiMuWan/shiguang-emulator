"""Cross-check both original cartridges with a local, separately supplied vmrp WASM runtime.
Requires Python Playwright, Chrome and Pillow. No Internet access is used by the test page.
"""
import argparse
import hashlib
import mimetypes
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument("dist", type=Path, help="vmrp checkout, wasm/dist directory")
parser.add_argument("engine", type=Path, help="folder with vmrp.js and vmrp.wasm")
args = parser.parse_args()
checksums = {
    "vmrp.js":"bceb7317693f65e01a7853d2fa6ec581aebc8da78d958c1942b32fa0771b5eb0",
    "vmrp.wasm":"98d418a73d4fa70787153d2e212225dbab7d8aa2c19161eea8568c21dfd969b7",
}
for asset, checksum in checksums.items():
    if hashlib.sha256((args.engine / asset).read_bytes()).hexdigest() != checksum:
        raise SystemExit("Unexpected WASM distribution: " + asset)

def respond(route):
    url = urlparse(route.request.url)
    name = url.path.lstrip("/").replace("//","/")
    if url.netloc != "offline.invalid":
        route.abort()
        return
    if name in checksums:
        file = args.engine / name
    elif name in ("main.html", "midi.js", "fs/mythroad/system/gb12.uc2",
                  "fs/mythroad/system/gb16.uc2", "fs/cfunction.ext"):
        file = args.dist / name
    elif name == "fs/mythroad/dsm_gm.mrp":
        file = root / "mrp" / (demo + ".mrp")
    elif name == "fs.js":
        # Only load our exact cartridge. Omit the sample apps and plugins in upstream fs.js.
        script = (args.dist / name).read_text(encoding="utf8")
        script = "\n".join(s for s in script.splitlines() if ".mrp" not in s or "dsm_gm" in s)
        route.fulfill(body=script, content_type="text/javascript")
        return
    else:
        route.abort()
        return
    mime = {".wasm":"application/wasm",".js":"text/javascript"}.get(file.suffix)
    route.fulfill(path=file, content_type=mime or mimetypes.guess_type(file)[0] or "application/octet-stream")

def snapshot(suffix):
    output = root / "mrp" / ("vmrp-" + demo + "-" + suffix + ".png")
    page.locator("#canvas").screenshot(path=output, timeout=3000)
    return Image.open(output).convert("RGB")

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True, chromium_sandbox=True)
    for demo in ("NineLights", "KeyLab"):
        messages = []
        page = browser.new_page(service_workers="block")
        page.route("**/*", respond)
        page.on("console", lambda msg: messages.append(msg.text))
        page.on("pageerror", lambda error: messages.append("PAGEERROR " + str(error)))
        page.goto("https://offline.invalid/main.html", timeout=15000)
        page.wait_for_function("typeof Module._c_event === 'function' && Module.calledRun === true", timeout=10000)
        page.wait_for_timeout(300)
        if demo == "NineLights":
            before = snapshot("start")
            assert before.getpixel((16,50))[0]<100, "first light must start dark"
            for k in (1,5,8):
                page.evaluate("(k)=>{Module._c_event(0,k,0); Module._c_event(1,k,0)}",k)
            page.wait_for_timeout(200)
            after = snapshot("win")
            for x in (16,90,162):
                for y in (50,120,190):
                    assert after.getpixel((x,y))[0]>200, "expected all nine lights"
            assert after.getpixel((16,260))[1]>200, "expected success banner"
        else:
            for k in (12,15,5):
                page.evaluate("(k)=>Module._c_event(0,k,0)", k)
            page.wait_for_timeout(200)
            held = snapshot("chord")
            for pos in ((91,42),(161,77),(91,186)):
                assert held.getpixel(pos)[1]>200, "missing chord key"
            for k in (12,15,5):
                page.evaluate("(k)=>Module._c_event(1,k,0)", k)
        assert any("bridge_dsm_mr_start_dsm" in m and ": 0x0" in m for m in messages), messages[-8:]
        assert not any("PAGEERROR" in m or "mem_invalid" in m or "dealevent is nil" in m for m in messages)
        print("PASS vmrp WASM",demo)
        page.close()
    browser.close()
