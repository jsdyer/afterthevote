"""Exercise the built static application at its project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "afterthevote")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/afterthevote/"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                page = browser.new_page(viewport={"width":1120,"height":700})
                page.set_default_timeout(5000)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(url)
                assert page.locator(".record").count() == 1
                assert page.locator("#term").is_visible()
                assert page.locator(".hall").evaluate("n => n.naturalWidth > 0")
                fits(page)
                page.screenshot(path=str(screenshots / "gallery.png"))
                page.screenshot(path=str(screenshots / "desktop.png"),full_page=True)
                page.locator("#term").fill("11254")
                assert page.locator(".choices li:visible").count() == 1
                page.locator(".division summary").nth(1).click()
                assert page.locator(".division[open] .members li").count()==11
                assert "q=Pete+Fry" in page.locator(".division[open] a",has_text="Pete Fry").get_attribute("href")
                page.locator("#term").fill('<img src=x onerror="alert(1)">')
                assert "No matches" in page.locator("#found").inner_text()
                page.locator("#clear").click()
                page.locator("#outcome").select_option("Postponed")
                page.locator("[data-open=halloween]").click()
                assert "Halloween" in page.locator(".record h2").inner_text()
                assert "img" not in page.url
                page.locator("#second").select_option("food-grants")
                assert page.locator(".track").count() == 2
                page.locator("#share").click()
                page.reload()
                assert page.locator("#second").input_value()=="food-grants"
                page.locator("#swap").click()
                assert page.locator(".record").get_attribute("data-id")=="food-grants"
                page.locator("#single").click()
                assert page.locator("#contrast").is_hidden()
                page.locator(".permalink").click()
                assert page.url == url + "motions/food-grants/"
                assert page.locator("link[rel=canonical]").get_attribute("href").endswith("/motions/food-grants/")
                page.emulate_media(media="print")
                assert page.locator(".event").first.is_visible()
                assert page.locator(".print").is_hidden()
                page.emulate_media(media="screen")
                page.set_viewport_size({"width":390,"height":844})
                page.goto(url+"?file=unknown&with=speaker-updates")
                assert page.locator("#contrast").is_hidden()
                assert page.locator("#term").bounding_box()["y"]<700
                fits(page)
                page.screenshot(path=str(screenshots / "mobile.png"),full_page=True)
                page.locator("#term").fill("compensation")
                page.locator("[data-open=council-pay]").click()
                page.locator("#second").select_option("speaker-updates")
                fits(page)
                page.screenshot(path=str(screenshots / "compare.png"))
                page.set_viewport_size({"width":320,"height":660})
                page.locator(".division summary").first.click()
                fits(page)
                page.goto(url+"motions/")
                page.locator("#term").fill("A47")
                page.locator("[data-open=speaker-updates]").click()
                assert page.url == url + "motions/speaker-updates/"
                fits(page)
                page = browser.new_page(java_script_enabled=False)
                page.goto(url)
                page.locator("[data-open=halloween]").click()
                assert page.url.endswith("motions/halloween/")
                assert page.locator(".event").count()>=3
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
            server.server_close()

if __name__ == "__main__":
    main()
