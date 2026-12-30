#!/usr/bin/env python3
"""tools/check_patient_demo.py: the fictional patient portal (patient-demo/) in a real browser.

It walks through the demonstration as the patient and as the guardian at six screen sizes and checks that
  1. the notice "Fictional demonstration. Please do not enter personal information." stands on every screen,
  2. no text runs past the side of the screen, and there is nowhere to type,
  3. the patient opens the released result, is told the other one is not released, and never sees another chart,
  4. a chosen message and a requested visit stay in the tab; the visit reads "Awaiting practice confirmation.",
  5. the guardian sees fewer items and is refused the result by its address,
  6. reload keeps the choices, Back works, Reset and Exit clear everything, and a second visitor starts clean,
  7. it can be used with the keyboard alone,
  8. after loading, the page asks no server for anything, and the browser refuses when it is asked to.
Needs Python Playwright and Chrome (CHROME=/path/to/chrome). Ends with 1 when something is not right."""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent.parent
NOTICE = "Fictional demonstration. Please do not enter personal information."
AWAITING = "Awaiting practice confirmation."
SIZES = [("phone 320", 320, 640, 1), ("phone 360", 360, 740, 1), ("phone 390", 390, 844, 1),
         ("tablet", 768, 1024, 1), ("desktop", 1280, 900, 1), ("200% zoom", 640, 450, 2)]
OWN = ("/patient-demo/", "/patient-demo/index.html", "/patient-demo/demo.css", "/patient-demo/demo-data.js",
       "/patient-demo/demo-core.js", "/patient-demo/demo-ui.js", "/favicon.ico")
trouble = []


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def until(page, expr, what="", tries=120):
    """Wait until expr is true. The page forbids evaluating text as script (no 'unsafe-eval'), which Playwright's own
    wait_for_function needs, so the question is asked from outside, again and again."""
    for _ in range(tries):
        if page.evaluate(expr):
            return True
        page.wait_for_timeout(50)
    if what:
        trouble.append(what + ": " + str(page.evaluate("[location.href, document.body.getAttribute('data-shown')]")))
    return False


def look(page, where, size):
    """What must hold on every screen."""
    until(page, "document.body.getAttribute('data-shown') === (location.hash || '#/')", f"{size}: {where} was never drawn completely")
    body = page.inner_text("body")
    if NOTICE not in body:
        trouble.append(f"{size}: the notice is missing on {where}")
    if not page.locator(".pd-banner").is_visible():
        trouble.append(f"{size}: the notice cannot be seen on {where}")
    over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    if over > 1:
        trouble.append(f"{size}: {where} is {over}px wider than the screen")
    if page.locator("input:not([type=radio]), textarea, select, [contenteditable]").count():
        trouble.append(f"{size}: {where} has a place to type")
    for must in ("#pd-reset", "#pd-exit"):
        if not page.locator(must).is_visible():
            trouble.append(f"{size}: {must} cannot be seen on {where}")
    small = page.evaluate("""() => [...document.querySelectorAll('button, a.pd-btn, .pd-nav a, .pd-choice')]
        .filter(e => e.offsetParent && (e.getBoundingClientRect().height < 43.5)).map(e => e.textContent.trim().slice(0, 30))""")
    if small:
        trouble.append(f"{size}: controls smaller than 44px on {where}: {small[:3]}")
    return body


def want(cond, what):
    if not cond:
        trouble.append(what)


def walk(browser, base, name, w, h, scale):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale)
    asked = []
    ctx.on("request", lambda r: asked.append(r.url))
    page = ctx.new_page()
    page.goto(base + "/patient-demo/")
    page.wait_for_selector("html.pd-js")
    body = look(page, "the start", name)
    want("Try the patient portal" in body, f"{name}: the start does not say 'Try the patient portal'")

    # the patient
    page.get_by_role("button", name="Enter as the fictional patient").click()
    page.wait_for_url("**#/home")
    body = look(page, "the patient's home", name)
    want("Alex Sample (fictional), patient" in body, f"{name}: the patient is not named as fictional")
    page.get_by_role("link", name="Open results").click()
    body = look(page, "results", name)
    want("Not released yet." in body and "Thyroid panel" in body, f"{name}: the waiting result is not explained")
    page.get_by_role("link", name="Open the Hemoglobin A1c result").click()
    body = look(page, "the released result", name)
    want("5.4%" in body and "What your practice says" in body and "Who can see this result" in body, f"{name}: the released result or its explanation is missing")
    page.goto(base + "/patient-demo/#/results/r-thyroid")
    body = look(page, "the withheld result by its address", name)
    want("has not been released yet" in body, f"{name}: the withheld result is not refused by its address")
    for other in ("#/results/r-casey", "#/notes/n-casey", "#/results/zzz"):
        page.goto(base + "/patient-demo/" + other)
        body = look(page, other, name)
        want("We could not find that in this record" in body and "Casey" not in body, f"{name}: {other} is not answered with 'not found'")
    page.goto(base + "/patient-demo/#/notes/n-checkup")
    body = look(page, "the visit note", name)
    want("yearly check-up" in body, f"{name}: the visit note does not open")

    # a message from the list
    page.goto(base + "/patient-demo/#/messages")
    look(page, "messages", name)
    page.get_by_role("button", name="Send this message").click()
    body = look(page, "messages after sending", name)
    want("Kept inside this demonstration. Nothing was sent." in body, f"{name}: the sent message is not marked as kept in the demonstration")
    want("Nothing was sent" in page.inner_text("#pd-status"), f"{name}: sending is not announced")

    # a visit
    page.goto(base + "/patient-demo/#/appointments")
    look(page, "appointments", name)
    page.get_by_role("button", name="Request this visit").first.click()
    body = look(page, "appointments after asking", name)
    want(AWAITING in body, f"{name}: the request does not read '{AWAITING}'")
    want(page.get_by_role("button", name="Request this visit").count() == 0, f"{name}: a second visit can be asked for while one waits")

    # reload keeps it, Back works
    page.reload()
    page.wait_for_selector("html.pd-js")
    want(AWAITING in look(page, "appointments after reload", name), f"{name}: reload loses the request")
    page.goto(base + "/patient-demo/#/home")
    want(AWAITING in look(page, "home with a request", name), f"{name}: home does not show the waiting request")
    page.go_back()
    page.wait_for_url("**#/appointments")
    want(AWAITING in look(page, "appointments after Back", name), f"{name}: Back loses the request")

    # reset, and Back after reset shows nothing of before
    page.locator("#pd-reset").click()
    until(page, "location.hash === '#/' || location.hash === ''")
    body = look(page, "the start after Reset", name)
    want("Nobody has entered yet." in body, f"{name}: Reset does not clear who entered")
    page.go_back()
    page.wait_for_timeout(150)
    until(page, "document.body.getAttribute('data-shown') === (location.hash || '#/')")
    body = page.inner_text("body")
    want(AWAITING not in body and "Alex Sample (fictional), patient" not in body, f"{name}: Back after Reset shows the old visit")

    # the guardian
    page.goto(base + "/patient-demo/#/")
    page.get_by_role("button", name="Enter as the fictional guardian").click()
    page.wait_for_url("**#/home")
    body = look(page, "the guardian's home", name)
    want("guardian with limited access" in body and "Not included in your access" in body, f"{name}: the guardian's limits are not explained")
    links = page.locator(".pd-nav a").all_inner_texts()
    want(links == ["Home", "Visit notes", "Appointments"], f"{name}: the guardian's menu is {links}")
    for refused in ("#/results", "#/results/r-a1c", "#/results/r-thyroid", "#/messages"):
        page.goto(base + "/patient-demo/" + refused)
        body = look(page, "guardian " + refused, name)
        want("This is not included in your access" in body and "5.4%" not in body and "Thyroid" not in body, f"{name}: the guardian is not refused {refused}")
    page.goto(base + "/patient-demo/#/notes/n-checkup")
    want("yearly check-up" in look(page, "the guardian's visit note", name), f"{name}: the guardian cannot open the visit note")

    # exit
    page.locator("#pd-exit").click()
    page.wait_for_url("**#/left")
    body = look(page, "after Exit", name)
    want("You have left the demonstration." in body and "Nobody has entered yet." in body, f"{name}: Exit does not clear the visit")
    page.goto(base + "/patient-demo/#/home")
    until(page, "location.hash === '#/' || location.hash === ''")

    # the network: nothing but the demonstration's own files, and a refusal when asked
    foreign = sorted({u for u in asked if not any(u.split("?")[0].endswith(o) for o in OWN) and not u.startswith("data:")})
    want(not foreign, f"{name}: the page asked for {foreign[:3]}")
    blocked = page.evaluate("""async () => { try { await fetch('/sitemap.xml'); return 'allowed'; } catch (e) { return 'refused'; } }""")
    want(blocked == "refused", f"{name}: the browser lets the page contact a server")
    ctx.close()


def second_visitor(browser, base):
    a = browser.new_context(viewport={"width": 390, "height": 844})
    pa = a.new_page()
    pa.goto(base + "/patient-demo/")
    pa.get_by_role("button", name="Enter as the fictional patient").click()
    pa.goto(base + "/patient-demo/#/appointments")
    pa.get_by_role("button", name="Request this visit").first.click()
    b = browser.new_context(viewport={"width": 390, "height": 844})
    pb = b.new_page()
    pb.goto(base + "/patient-demo/#/appointments")
    until(pb, "(location.hash === '#/' || location.hash === '') && document.body.getAttribute('data-shown') === '#/'")
    body = pb.inner_text("body")
    want("Nobody has entered yet." in body and AWAITING not in body, "a second visitor does not start clean")
    tab = a.new_page()                       # a new tab of the same visitor starts clean too: nothing is kept beyond the tab
    tab.goto(base + "/patient-demo/#/appointments")
    until(tab, "(location.hash === '#/' || location.hash === '') && document.body.getAttribute('data-shown') === '#/'")
    want(AWAITING not in tab.inner_text("body"), "a new tab still shows the first tab's request")
    a.close()
    b.close()


def keyboard_only(browser, base):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.goto(base + "/patient-demo/")
    page.wait_for_selector("html.pd-js")
    page.keyboard.press("Tab")
    want(page.evaluate("document.activeElement.className") == "pd-skip", "the first Tab does not reach the skip link")
    for _ in range(12):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.textContent.trim()") == "Enter as the fictional patient":
            break
    page.keyboard.press("Enter")
    until(page, "document.body.getAttribute('data-shown') === '#/home'")
    want(page.evaluate("document.activeElement.tagName") == "H1", "after entering, the heading is not focused for a screen reader")
    for _ in range(14):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.textContent.trim()") == "Open results":
            break
    page.keyboard.press("Enter")
    until(page, "document.body.getAttribute('data-shown') === '#/results'")
    seen = page.evaluate("""() => { const e = document.querySelector('.pd-nav a'); e.focus(); const s = getComputedStyle(e); return s.outlineStyle + ' ' + s.outlineWidth; }""")
    want("none" not in seen and not seen.endswith(" 0px"), f"keyboard focus cannot be seen ({seen})")
    names = page.evaluate("""() => [...document.querySelectorAll('button, a')].filter(e => !e.textContent.trim() && !e.getAttribute('aria-label')).length""")
    want(names == 0, "a button or link has no name")
    ctx.close()


def main():
    srv = start_server()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
        for size in SIZES:
            walk(browser, base, *size)
        second_visitor(browser, base)
        keyboard_only(browser, base)
        browser.close()
    srv.shutdown()
    if trouble:
        print(f"fictional patient portal: {len(trouble)} to repair")
        for t in trouble[:40]:
            print("  ", t)
        sys.exit(1)
    print(f"fictional patient portal: patient and guardian walked through at {len(SIZES)} sizes, a second visitor and the keyboard alone: nothing to repair")


if __name__ == "__main__":
    main()
