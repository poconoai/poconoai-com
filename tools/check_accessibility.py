#!/usr/bin/env python3
"""tools/check_accessibility.py: can every page be read, reached and used (stage 22)? Measured in Chrome.

For every address in sitemap.xml, 404.html and the fictional portal, at 320, 360, 390, 768 and 1280 px and at 200% zoom:
text runs past no edge; contrast is 4.5:1 (3:1 for large text); links, buttons and fields have a name; pictures have a
description; headings skip no level; keyboard focus can be seen; small controls do not crowd; zoom is not blocked.
Then the open states: the search window, the two menus, the phone menu, and the portal's own screens.
Emulated sizes on a computer: no real phone and no screen reader. The rules are in accessibility_rules.js.
Usage: python3 tools/check_accessibility.py [page.html,folder/]   (all pages: about 4 minutes on two processors)
Needs Python Playwright and Chrome (CHROME=/path/to/chrome). Ends with 1 when something is not right."""
import os
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from multiprocessing import Pool
from pathlib import Path

from playwright.sync_api import sync_playwright

TOOLS = Path(__file__).resolve().parent
SITE = TOOLS.parent
RULES = (TOOLS / "accessibility_rules.js").read_text(encoding="utf-8")
SIZES = [("1280", 1280, 800), ("320", 320, 640), ("360", 360, 740), ("390", 390, 844), ("768", 768, 1024), ("200% zoom", 640, 400)]
KINDS = {"over": "text runs past the edge", "target": "small and crowded control", "contrast": "too faint", "noname": "no name",
         "alt": "picture without description", "iframe": "frame without a title", "svgimg": "drawing without a name", "skip": "heading skips a level",
         "aria": "label points nowhere", "click": "works only with a mouse", "hiddenfocus": "hidden but reachable", "tab": "forced tab order",
         "focus": "focus cannot be seen", "vp": "zoom is blocked"}
# drawn as decoration, or fading in when it is measured
KNOWN = {("games/homestead-survival.html", "contrast"), ("games/homestead-survival.html", "over"), ("games/wired-different.html", "contrast"),
         ("sentinel-demo.html", "skip")}
SCROLL = """async () => { const H = document.documentElement.scrollHeight; for (let y = 0; y < H; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 12)); }
  scrollTo(0, 0); await new Promise(r => setTimeout(r, 250)); }"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    def handle_error(self, *a):          # the browser hangs up on a film it no longer needs
        pass


def read(found, where, size, o, kinds=KINDS):
    if o.get("docw"):
        found.append(f"{where} @ {size}: the page is {o['docw']} px wide")
    for k, words in kinds.items():
        v = o.get(k)
        if v and (where, k) not in KNOWN:
            found.append(f"{where} @ {size}: {words} ({len(v)}): {str(v if isinstance(v, str) else v[0])[:170]}")


def visit(job):
    pages, states = job
    srv = Server(("127.0.0.1", 0), partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base, found = f"http://127.0.0.1:{srv.server_address[1]}/", []

    def fresh(b, w=1280, h=800):
        ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce", bypass_csp=True)
        page = ctx.new_page()
        page.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        return ctx, page
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
        for name in pages:
            ctx, page = fresh(b)
            page.on("pageerror", lambda e, n=name: found.append(f"{n}: script error {str(e)[:120]}"))
            page.goto(base + name, wait_until="load", timeout=30000)
            page.wait_for_timeout(150)
            page.evaluate(RULES)
            page.evaluate(SCROLL)
            for size, w, h in SIZES:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(120)
                read(found, name, size, page.evaluate("full => window.__audit(full)", size in ("1280", "320")))
            ctx.close()
        if states:
            some = {k: KINDS[k] for k in ("over", "target", "contrast", "noname", "focus")}
            for page_name in ("index.html", "living-memorials/"):
                for what, w, act in (("search", 1280, "search"), ("search", 390, "search"), ("Products menu", 1280, "menu-products"), ("More menu", 1280, "menu-more"), ("phone menu", 390, "phone")):
                    ctx, page = fresh(b, w, 844)
                    page.goto(base + page_name)
                    page.evaluate(RULES)
                    if act == "search":
                        page.keyboard.press("Control+k")
                        page.wait_for_selector(".pa-search-overlay.pa-open")
                        page.fill(".pa-search-input", "patient")
                    elif act == "phone":
                        page.locator("#mobile-menu").click()
                        page.evaluate("document.querySelectorAll('#mobile-nav-panel details').forEach(d => d.open = true)")
                    else:
                        page.locator(f'[data-dropdown="{act}"] .nav-toggle').click()
                    page.wait_for_timeout(500)
                    read(found, f"{page_name} with the {what} open", w, page.evaluate("window.__audit(true)"), some)
                    ctx.close()
            for who in ("patient", "guardian"):
                ctx, page = fresh(b, 390, 844)
                page.goto(base + "patient-demo/")
                page.get_by_role("button", name=f"Enter as the fictional {who}").click()
                page.evaluate(RULES)
                for h in ("home", "results", "results/r-a1c", "results/r-thyroid", "notes", "notes/n-checkup", "messages", "appointments"):
                    page.evaluate("h => { location.hash = h; }", "#/" + h)
                    page.wait_for_timeout(250)
                    read(found, f"patient-demo as the {who}, {h}", 390, page.evaluate("window.__audit(true)"))
                ctx.close()
        b.close()
    srv.shutdown()
    return found


if __name__ == "__main__":
    if len(sys.argv) > 1:
        pages, states = sys.argv[1].split(","), False
    else:
        pages = [u.replace("https://poconoai.com/", "") or "index.html" for u in re.findall("<loc>([^<]*)", (SITE / "sitemap.xml").read_text())]
        pages, states = list(dict.fromkeys(pages + ["404.html", "patient-demo/index.html"])), True
    with Pool(2) as pool:
        found = [x for part in pool.map(visit, [(pages[0::2], False), (pages[1::2], states)], chunksize=1) for x in part]
    for x in found:
        print("NOT RIGHT  " + x)
    print(f"{len(pages)} pages at {len(SIZES)} sizes" + (", the menus, the search window and the portal's screens" if states else "") + f": {len(found)} to repair")
    sys.exit(1 if found else 0)
