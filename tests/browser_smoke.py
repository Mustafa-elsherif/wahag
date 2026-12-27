"""Opens the built page in a browser, in both languages, and uses it.

python tests/browser_smoke.py [DIST]
"""

import functools
import http.server
import os
import re
import sys
import threading

from playwright.sync_api import Page, expect, sync_playwright


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_: object) -> None:
        pass


def use(page: Page, home: str) -> None:
    wrong: list[str] = []
    page.on("pageerror", lambda e: wrong.append(str(e)))
    page.on("console", lambda m: wrong.append(m.text) if m.type == "error" else None)
    page.goto(home)
    dots = page.locator(".map .dot")
    expect(dots.first).to_be_visible()
    assert dots.count() > 150
    expect(page.locator(".sheet h3")).to_have_text(re.compile("GS07"))
    page.locator('button[value="desert"]').click()
    expect(page.locator(".map img")).to_have_attribute("src", re.compile("desert"))
    page.locator('.map .dot[data-id="NW45"]').click(force=True)
    expect(page.locator(".sheet h3")).to_have_text(re.compile("NW"))
    page.locator("#month").press("Home")
    expect(page.locator(".time output")).to_contain_text(re.compile("2018|٢٠١٨"))
    page.locator('[data-hub="1"]').click()
    expect(page.locator(".map .hub")).to_have_count(1)
    wide = page.evaluate("document.documentElement.scrollWidth - innerWidth")
    assert wide <= 0, f"the page is {wide} pixels too wide"
    assert not wrong, wrong


def main() -> None:
    folder = sys.argv[1] if len(sys.argv) > 1 else "dist"
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Quiet, directory=folder)
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    home = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as play:
        browser = play.chromium.launch(channel=os.environ.get("WAHAG_BROWSER", "chrome") or None)
        for path in ("", "ar/"):
            for width in (390, 1280):
                use(browser.new_page(viewport={"width": width, "height": 860}), home + path)
        browser.close()
    print("The page works in both languages, on a phone and on a desk.")


if __name__ == "__main__":
    main()
