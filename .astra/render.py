"""Capture and inspect the eight release viewports with local Google Chrome."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import shutil

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
PAGES={"home":"/","feature":"/features/folder-tabs/","comparison":"/wa-folders-vs-cooby/",
       "guide":"/guides/make-folders-in-whatsapp-web/"}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass


@contextmanager
def server():
    http=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(ROOT)))
    thread=Thread(target=http.serve_forever,daemon=True)
    thread.start()
    try:yield f"http://127.0.0.1:{http.server_port}"
    finally:
        http.shutdown()
        http.server_close()
        thread.join()


def capture():
    out=ROOT/".astra/shots"
    out.mkdir(exist_ok=True)
    with server() as base,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("google-chrome"),args=["--headless=new","--disable-background-networking"])
        try:
            for width,height in [(390,844),(1280,800)]:
                page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1,reduced_motion="reduce")
                # Visual QA must never submit analytics, signup or checkout requests.
                page.route("**/*",lambda route:route.continue_() if route.request.method=="GET" and urlsplit(route.request.url).netloc==urlsplit(base).netloc else route.abort())
                for name,path in PAGES.items():
                    assert page.goto(base+path,wait_until="networkidle").status==200
                    assert page.locator("h1").count()==1
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(name,width,"horizontal overflow")
                    assert page.locator(".sitebar .action").bounding_box()["height"]>=44
                    if width==390:
                        page.locator(".mobile-menu summary").click()
                        assert page.locator(".mobile-menu nav").is_visible()
                        page.locator(".mobile-menu summary").click()
                    page.screenshot(path=out/f"{name}-{width}x{height}.png")
                    print(name,width,height)
                page.close()
        finally:browser.close()


if __name__=="__main__":
    capture()
