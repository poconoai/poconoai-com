"""v432: no visible text runs past the side of a phone, tablet or 200%-zoom screen (checked in headless Chrome).

The page-width check alone missed buttons that were cut off: the page did not scroll sideways, but a section clipped
them. For each page and viewport, every element that directly holds visible text is measured; one whose box runs past
the screen's left or right edge (more than 1 px), outside a sideways scroller or an off-canvas menu, is reported.
Needs Python Playwright and Chrome (CHROME=/path/to/chrome, default /usr/bin/google-chrome); nothing leaves the
computer (only the local copy is loaded). Usage, from the site root:
    python3 tools/check_phone_layout.py [SITE_ROOT] [page.html,page2.html]
Exits 1 and prints each page, size and text when something runs off the screen.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
PAGES = sys.argv[2].split(",") if len(sys.argv) > 2 else [
    "index.html", "bill-what-you-built.html", "for-contractors.html", "solutions.html", "for-physicians.html",
    "for-attorneys.html", "physicians-hub.html", "sentinel-demo.html", "pricing.html", "contact.html"]
VIEWPORTS = {"phone_320": (320, 640), "phone_360": (360, 740), "tablet_768": (768, 1024), "zoom200_1366": (683, 450)}
JS = """() => {
  const W = window.innerWidth, out = [];
  const inScroller = el => { for (let n = el.parentElement; n; n = n.parentElement) {
      const s = getComputedStyle(n); if (['auto','scroll'].includes(s.overflowX)) return true;
      if (s.position === 'fixed' && (n.getBoundingClientRect().right <= 0 || n.getBoundingClientRect().left >= W)) return true;
      if (s.visibility === 'hidden' || s.display === 'none' || s.opacity === '0') return true; } return false; };
  for (const el of document.body.querySelectorAll('*')) {
    const own = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(' ');
    if (!own) continue;
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (r.width === 0 || r.height === 0 || s.visibility === 'hidden' || s.display === 'none') continue;
    if (r.right > W + 1 || r.left < -1) { if (inScroller(el)) continue;
      out.push({text: own.slice(0, 70), tag: el.tagName, cls: el.className && String(el.className).slice(0, 50),
                left: Math.round(r.left), right: Math.round(r.right), ws: s.whiteSpace}); } }
  return out; }"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(SITE)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}/"
found = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    for name in PAGES:
        for vp, (w, h) in VIEWPORTS.items():
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
            page = ctx.new_page()
            page.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
            page.goto(base + name, wait_until="load")
            page.wait_for_timeout(200)
            hits = page.evaluate(JS)
            if hits:
                found[f"{name} @ {vp}"] = hits
            ctx.close()
    browser.close()
server.shutdown()
if found:
    for where, hits in found.items():
        for h in hits:
            print(f"{where}: \"{h['text']}\" runs from {h['left']} to {h['right']} px")
    sys.exit(1)
print(f"{len(PAGES)} pages at {len(VIEWPORTS)} sizes: no text runs past the screen edge")
