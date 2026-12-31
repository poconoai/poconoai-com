#!/usr/bin/env python3
"""tools/check_menu_bar.py: the desktop menu fits between the logo and the buttons at eight window widths, on one line.
A menu that is too wide does not make the page wider (the header hides it), so check_phone_layout.py cannot see it.
Needs Python Playwright and Chrome (CHROME=/path/to/chrome). Ends with 1 when something touches."""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent.parent
WIDTHS = (1160, 1200, 1280, 1321, 1366, 1401, 1440, 1920)
ROOM = 4


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(SITE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base, trouble = f"http://127.0.0.1:{srv.server_address[1]}", []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    for w in WIDTHS:
        page = browser.new_page(viewport={"width": w, "height": 800})
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        page.goto(base + "/")
        page.wait_for_timeout(250)
        left, right, rows = page.evaluate("""() => {
            const n = [...document.querySelectorAll('#desktop-nav .nav-item')].filter(x => x.offsetParent).map(x => x.getBoundingClientRect());
            const r = q => document.querySelector(q).getBoundingClientRect();
            return [n[0].left - r('.header-inner .logo').right, r('.header-actions').left - n[n.length - 1].right, new Set(n.map(x => Math.round(x.top))).size]; }""")
        if left < ROOM or right < ROOM or rows != 1:
            trouble.append(f"{w}px: {left:.0f}px beside the logo, {right:.0f}px beside the buttons, {rows} line(s)")
        page.close()
    browser.close()
srv.shutdown()
print("\n".join(trouble) if trouble else f"the menu bar fits at {len(WIDTHS)} window widths")
sys.exit(1 if trouble else 0)
