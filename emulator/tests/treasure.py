"""Headless, isolated test of the offline JAR picker. Never runs the imported file."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
from smoke import endpoint


def test_treasure():
    fixture = BytesIO()
    with ZipFile(fixture, "w") as z:
        z.writestr("META-INF/MANIFEST.MF", "MIDlet-Name: 本地测试程序\nMIDlet-1: Demo,,Demo\n")
        z.writestr("Demo.class", b"not executable")
    with TemporaryDirectory(prefix="sg-treasure-") as root, endpoint(Path(root), None) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, chromium_sandbox=True)
        page = browser.new_page(viewport={"width": 1280, "height": 820})
        page.set_default_timeout(6000)
        errors, blocked = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def guard(route):
            path = route.request.url
            if not path.startswith(url) or path.endswith(("/start", "/prepare")):
                blocked.append(path)
                return route.abort()
            route.continue_()

        page.route("**/*", guard)
        page.goto(url)
        press = page.keyboard.press
        click = page.locator
        click("#modelPicker").click()
        # Shortcut canvases with drop shadows must never intercept the menu.
        assert click("#modelPopup").evaluate("""popup => {
            const box = popup.getBoundingClientRect();
            return [...document.querySelectorAll('#shortcuts canvas')].every(icon => {
                const r = icon.getBoundingClientRect();
                const x = r.left + r.width / 2, y = r.top + r.height / 2;
                return x <= box.left || x >= box.right || y <= box.top || y >= box.bottom
                    || popup.contains(document.elementFromPoint(x, y));
            });
        }""")
        click('[data-device="n95"]').click()
        click('#host [data-key="0"]').click()
        assert page.evaluate("view==='apps'"), errors
        click('#host [data-key="#"]').click()
        assert page.evaluate("view==='treasure'"), errors
        with page.expect_file_chooser() as popup:
            press("q")
        chooser = popup.value
        assert chooser.element.get_attribute("accept") == ".jar"
        chooser.set_files(dict(name="demo.jar", mimeType="application/java-archive", buffer=fixture.getvalue()))
        page.locator(".entry").filter(has_text="本地测试程序").first.wait_for()
        assert ".apk" in click("#files").get_attribute("accept")
        page.evaluate("state.jar=true")
        press("Enter")
        assert not click("#modal").is_visible()
        press("Enter")
        assert "本地测试程序" in click("#content").inner_text()
        assert "启动游戏" in click("#actions").inner_text()
        click("#dismiss").click()
        press("e")
        press("e")
        assert page.evaluate("view==='apps'")
        press("e")
        click("#modelPicker").click()
        click('[data-device="n96"]').click()
        click('[data-app="treasure"]').click()
        page.evaluate("state.jar=false")
        for key in ["ArrowDown", "ArrowUp", "5", "5"]:
            press(key)
        assert "准备环境" in click("#actions").inner_text()
        click("#dismiss").click()
        press("Escape")
        assert page.evaluate("!active && view==='home'")
        browser.close()
        assert not errors and not blocked, (errors, blocked)
        print("PASS N95, N96, offline JAR import, details, trust and setup prompts, back")


if __name__ == "__main__":
    test_treasure()
