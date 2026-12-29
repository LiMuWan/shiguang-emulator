"""Opt-in Windows integration test for a real, preconfigured EKA2L1 profile.

The UI uses a temporary library. The two apps run on the selected guest drives.
Requires an installed FreeDink S60v3 with game data and the N-Gage 2.0 client.
Does not install packages, download content, or start an N-Gage game.
"""

import argparse
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright
from desktop import ROOT, attach, launch, select_model, until, wait_size

sys.path.insert(0, str(ROOT))
from symbian import engine
from symbian.handset import wins


def exercise(page, host, model, games):
    select_model(page, model)
    page.locator(
        '[data-app="ngage"]' if games else '[data-app="symbian"]'
    ).first.click()
    if games:
        page.get_by_text("在手机中启动 N-Gage 2.0", exact=False).click()
        uid, width, key = engine.GAMES_UID, 240, "R"
    else:
        page.get_by_text("查看已装应用", exact=False).click()
        page.locator(".sym-row").filter(has_text="0xF01F9B4D").click()
        uid, width, key = "0xF01F9B4D", 320, "R"
    page.wait_for_function(
        "() => window.document.querySelector('#stream') && active?.live", timeout=25000
    )
    wait_size(page, host)
    assert page.evaluate("active.uid.toUpperCase()") == uid.upper()
    assert page.locator("#stream").evaluate("c=>c.width") == width
    page.wait_for_timeout(8500)
    pid = int((engine.ROOT / "shiguang.pid").read_text("ascii"))
    windows = [rect for _, _, _, rect, visible in wins(pid) if visible]
    assert windows and all(left + w < -5000 for left, _, w, _ in windows), windows
    assert host.snapshot().clipped and not host.snapshot().frame

    # Exercise the actual keys. Compare the upper part of the screen, away
    # from the phone buttons and avoiding the clock on the handset housing.
    def pixels():
        return page.locator("#stream").evaluate(
            "c => c.getContext('2d').getImageData(0,0,c.width,80).data.join(',')"
        )

    before = pixels()
    page.locator(f'#host [data-key="{key}"]').click(delay=105 if games else 295)
    until(
        lambda: pixels() != before, bool, "live display changed after keypad input", 7
    )
    page.keyboard.press("r")
    assert page.locator("#stream").evaluate("c=>c.height") == width
    page.keyboard.press("Escape")
    page.locator("#modelPicker").wait_for(timeout=10000)
    until(host.snapshot, lambda b: b.frame and not b.clipped, "library restored")
    until(lambda: not engine.status()["running"], bool, "guest closed")
    print("PASS", model, uid, "embedded guest, direction, rotate and exit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path)
    parser.add_argument(
        "--live", action="store_true", required=True, help="Run on current guest drives"
    )
    args = parser.parse_args()
    ids = {app["uid"] for app in engine.list_apps()}
    if not {"0xF01F9B4D", engine.GAMES_UID} <= ids:
        parser.error("Select a system with both FreeDink and N-Gage 2.0 installed")
    with tempfile.TemporaryDirectory(
        prefix="sg-sym-", ignore_cleanup_errors=True
    ) as tmp:
        with (
            launch(args.exe.resolve() if args.exe else None, Path(tmp)) as (
                host,
                endpoint,
            ),
            sync_playwright() as pw,
        ):
            page = attach(pw, endpoint)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            exercise(page, host, "n96", False)
            exercise(page, host, "n95", True)
            assert not errors, errors


if __name__ == "__main__":
    main()
