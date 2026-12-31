#!/usr/bin/env python3
"""tools/check_journeys.py: four visitors, from the home page to what they came for, in a real browser (stage 23).

  1. a buyer (medical practice, law firm, contractor) finds the pilot, its terms, and a form with the interest chosen;
  2. an investor finds the current stage and asks for materials;
  3. a patient reaches the fictional portal in two choices, opens a result and sees who can read it;
  4. a curious visitor sees what the product is, and an example, on the first pages.
It also checks: every address in sitemap.xml, sitemap.html and the search bar opens; no link or anchor on any page leads
nowhere; the usual searches put the right page first; pages work while outside services do not answer; signing out
of the fictional portal and pressing Back shows nothing; what a visitor types is sent nowhere and kept nowhere.
Runs on the local copy only: every request that would leave this computer is refused and written down.
Needs Python Playwright and Chrome (CHROME=/path/to/chrome). Ends with 1 when something is not right.
The application behind a sign-in is not tested here."""
import html
import os
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent.parent
trouble, done = [], []


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def want(cond, what):
    (done if cond else trouble).append(what)
    return cond


# ------------------------------------------------------------------ files: what is offered, and what is not yet
def offers():
    """W-559: a product at the Pilot stage has one way to ask for it, the form with its name chosen. A preview offers
    no pilot, no price and no order. The stages come from the application's catalog (data/product-manifest.json)."""
    import json
    stage = {p["website_name"]: p for p in json.loads((SITE / "data/product-manifest.json").read_text())["products"]}
    plain = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()
    chosen = set(re.findall(r'<option value="([^"]+)"', (SITE / "contact.html").read_text(encoding="utf-8")))
    for card in re.findall(r'<article class="pl-card"[^>]*>(.*?)</article>', (SITE / "solutions.html").read_text(encoding="utf-8"), re.S):
        name = re.search(r"<h4>([^<]+)</h4>", card)
        p = stage.get(html.unescape(name.group(1)).strip()) if name else None
        page = next((h.split("#")[0] for h in re.findall(r'href="(/[^"]+)"', card) if "contact" not in h), None)
        if not p or not page:
            continue
        t = file_of(page).read_text(encoding="utf-8", errors="replace")
        t = re.sub(r"<!--.*?-->|<script.*?</script>|<style.*?</style>", "", t[t.index("<main"):t.index("</main>")], flags=re.S)
        links = [(plain(b), h) for h, b in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t, re.S)]
        topics = {m.group(1) for _, h in links for m in [re.search(r"contact\.html\?topic=([\w-]+)", h)] if m}
        if p["stage"] == "pilot":
            want(len(topics) == 1 and topics <= chosen, f"{p['website_name']}: one way to ask for the pilot, with its name chosen in the form {sorted(topics)}")
            want(not [h for _, h in links if re.search(r"contact\.html(#|$)", h)], f"{p['website_name']}: no button opens the form with nothing chosen")
        if p["stage"] == "preview":
            bad = [w for w, h in links if re.search(r"\b(buy|order now|subscribe|start (a |your )?pilot|request a pilot|ask about a [\w ]*pilot)\b", w, re.I)]
            want(not bad, f"{p['website_name']} is a preview: no button sells it or offers a pilot {bad[:2]}")
            want(re.search(r"\bpreview\b", plain(t)[:900], re.I), f"{p['website_name']}: the page says near its top that it is a preview")


# ------------------------------------------------------------------ files: nothing leads nowhere
def file_of(path):
    path = unquote(path).lstrip("/")
    f = SITE / path if path else SITE / "index.html"
    if f.is_dir():
        f = f / "index.html"
    return f


def ids_of(f, cache={}):
    if f not in cache:
        t = f.read_text(encoding="utf-8", errors="replace")
        cache[f] = (t, set(re.findall(r"""\b(?:id|name)\s*=\s*["']([^"']+)["']""", t)))
    return cache[f]


def links():
    listed = [u.replace("https://poconoai.com", "") for u in re.findall(r"<loc>([^<]+)", (SITE / "sitemap.xml").read_text())]
    for u in listed:
        want(file_of(u).is_file(), f"sitemap.xml lists {u}, which does not exist") if not file_of(u).is_file() else None
    index = re.sub(r"/\*.*?\*/", "", (SITE / "search-index.js").read_text(encoding="utf-8"), flags=re.S)
    urls = re.findall(r'"?url"?\s*:\s*"([^"]+)"', index)
    pages = {file_of(u) for u in listed} | {SITE / "404.html", SITE / "patient-demo/index.html"}
    n = 0
    targets = [(SITE / "search-index.js", u) for u in urls]
    for f in sorted(pages):
        if not f.is_file():
            continue
        t = re.sub(r"<!--.*?-->|<script\b.*?</script>", "", ids_of(f)[0], flags=re.S | re.I)
        targets += [(f, html.unescape(h)) for h in re.findall(r"""<a\b[^>]*?\bhref\s*=\s*["']([^"']*)["']""", t, flags=re.I)]
        targets += [(f, html.unescape(h)) for h in re.findall(r"""<(?:img|source|video|script|iframe)\b[^>]*?\b(?:src|poster)\s*=\s*["']([^"']+)["']""", t, flags=re.I)]
    bad = {}
    for f, h in targets:
        if re.match(r"(mailto|tel|sms|javascript|data|blob):", h) or h in ("", "#"):
            continue
        base = "https://poconoai.com/" + ("" if f.name == "search-index.js" else str(f.relative_to(SITE)))
        u = urlsplit(urljoin(base, h))
        if u.netloc != "poconoai.com":
            continue
        n += 1
        to = file_of(u.path)
        if not to.is_file():
            bad.setdefault(f"{h}: no such file", []).append(str(f.relative_to(SITE)))
        elif u.fragment and to.suffix == ".html" and not u.fragment.startswith(("/", ":~:")):
            text, ids = ids_of(to)
            if unquote(u.fragment) not in ids and u.fragment != "top" and not (re.fullmatch(r"t=[0-9.]+", u.fragment) and "#t=(" in text) and not re.search(r"""['"]%s['"]""" % re.escape(u.fragment), text):
                bad.setdefault(f"{h}: no such place on that page", []).append(str(f.relative_to(SITE)))
    for k, v in sorted(bad.items()):
        trouble.append(f"{k} (from {len(v)}: {', '.join(v[:3])})")
    done.append(f"{n} links and pictures on {len(pages)} pages lead somewhere")


# ------------------------------------------------------------------ the browser
SEARCHES = [("patient portal", "/patients.html"), ("my results", "/patients.html"), ("guardian access", "/patients.html"),
            ("evidence ledger", "/evidence-ledger.html"), ("pricing", "/pricing.html"), ("investors", "/investors.html"),
            ("contact", "/contact.html"), ("careers", "/careers.html"), ("bill what you built", "/for-contractors.html|/bill-what-you-built.html"),
            ("law firm pilot", "/law-firm-pilot.html"), ("privacy", "/privacy.html"), ("living echo", "/living-memorials/"),
            ("dentist", "/for-dentists.html"), ("where the software stands", "/where-we-are.html")]
# W-544: twelve things a patient types, and four near neighbours that must stay where they belong.
PATIENT = ["patient portal", "patient login", "guardian access", "my results", "test results", "my lab results", "lab results",
           "my records", "mychart", "patient records", "records request", "correct my record"]
SEARCHES += [(w, "/patients.html") for w in PATIENT if w not in dict(SEARCHES)]
SEARCHES += [("My Lab-Results?", "/patients.html"), ("veterinary lab results", "/for-veterinarians.html"), ("bid requirements", "/bids.html"),
             ("MyChart interoperability test", "/medical-interoperability.html")]
SECRET = "Zebulon Quartermain 555-0142"


def visitor(browser, base, w, h, scale=1, js=True):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale, java_script_enabled=js)
    out = []

    def gate(route):
        if route.request.url.startswith(base):
            route.continue_()
        else:
            out.append((route.request.method, route.request.url, route.request.post_data or ""))
            route.abort()
    ctx.route("**/*", gate)
    page = ctx.new_page()
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)[:140]))
    return ctx, page, out


def at(page, base):
    u = page.url.replace(base, "")
    return u


def press(page, scope, name, where):
    """Press the first link or button with this name that a visitor can see."""
    loc = page.locator(scope).get_by_role("link", name=name).or_(page.locator(scope).get_by_role("button", name=name))
    for i in range(loc.count()):
        if loc.nth(i).is_visible():
            loc.nth(i).click()
            page.wait_for_load_state("load")
            return True
    trouble.append(f"{where}: nothing called {name!r} can be seen on {page.url}")
    return False


def menu(page, name, where):
    """From the menu bar, or from the phone menu when the bar is not there."""
    bar = page.locator("#desktop-nav")
    if bar.is_visible():
        return press(page, "#desktop-nav", name, where)
    page.locator("#mobile-menu").click()
    page.wait_for_timeout(400)
    return press(page, "#mobile-nav-panel", name, where)


def first_screen(page):
    """The words that stand on the first screen, without scrolling."""
    return page.evaluate("""() => [...document.querySelectorAll('main h1, main h2, main p, main a')].filter(e => { const r = e.getBoundingClientRect();
        return e.checkVisibility() && r.top >= 0 && r.top < innerHeight; }).map(e => e.textContent.trim().replace(/\\s+/g, ' ')).join(' | ')""")


def journeys(browser, base, size, w, h, scale):
    # 1. buyers
    for kind, page_of, words, topic in (
            ("Medical practice", "/for-physicians.html", ["60 days", "month to month"], "medical"),
            ("Law firm", "/for-attorneys.html", ["pilot"], "legal"),
            ("Contractor or trade", "/for-contractors.html", ["30-day"], "contractor")):
        who = f"{size}: {kind}"
        ctx, page, out = visitor(browser, base, w, h, scale)
        page.goto(base + "/")
        if press(page, "main", kind, who):
            want(at(page, base).startswith(page_of), f"{who}: the home page leads to {page_of}")
            body = page.inner_text("main")
            for word in words:
                want(word.lower() in body.lower(), f"{who}: its page says '{word}'")
            want(page.locator("#worked-example").count() == 1, f"{who}: its page has a worked example")
            ask = page.locator(f'main a[href*="contact.html?topic={topic}"]')
            if want(ask.count() > 0, f"{who}: its page leads to the form with its interest"):
                page.goto(base + "/" + ask.first.get_attribute("href").lstrip("/"))
                page.wait_for_timeout(200)
                chosen = page.evaluate("(() => { const s = document.getElementById('ct-inquiry-type'); return s.options[s.selectedIndex].text; })()")
                want(page.evaluate("document.getElementById('ct-inquiry-type').selectedIndex") > 0, f"{who}: the form opens with the interest chosen ({chosen})")
        want(not page.errors, f"{who}: no script error {page.errors[:1]}")
        ctx.close()

    # 2. an investor
    who = f"{size}: investor"
    ctx, page, out = visitor(browser, base, w, h, scale)
    page.goto(base + "/")
    if menu(page, "Investors", who):
        want(at(page, base).startswith("/investors.html"), f"{who}: the menu leads to the investor page")
        body = page.inner_text("main").lower()
        want("pre-seed" in body and "pilot" in body, f"{who}: the page states the stage")
        ask = page.locator('main a[href*="topic=investor"]').first
        ask.click()
        page.wait_for_load_state("load")
        page.wait_for_timeout(200)
        want("nvest" in page.evaluate("(() => { const s = document.getElementById('ct-inquiry-type'); return s.options[s.selectedIndex].text; })()"), f"{who}: the form opens with investor chosen")
    ctx.close()

    # 3. a patient: two choices from the home page to the portal
    who = f"{size}: patient"
    ctx, page, out = visitor(browser, base, w, h, scale)
    page.goto(base + "/")
    if menu(page, "Patients", who):
        want(at(page, base).startswith("/patients.html"), f"{who}: the menu leads to the patient page")
        want("not open" in page.inner_text("main").lower() or "not yet" in page.inner_text("main").lower(), f"{who}: the page says that real access is not open")
        want(page.locator("main form, main input, main textarea").count() == 0, f"{who}: the patient page asks for nothing")
        go = page.locator('main a[href*="patient-demo"]').first
        go.click()
        page.wait_for_selector("html.pd-js")
        want("/patient-demo/" in page.url, f"{who}: the second choice opens the fictional portal")
        page.get_by_role("button", name="Enter as the fictional patient").click()
        page.wait_for_url("**#/home")
        page.get_by_role("link", name="Open results").click()
        page.get_by_role("link", name="Open the Hemoglobin A1c result").click()
        page.wait_for_timeout(200)
        want("Who can see this result" in page.inner_text("body"), f"{who}: the result says who can see it")
        page.locator("#pd-exit").click()
        page.wait_for_url("**#/left")
        page.go_back()
        page.wait_for_timeout(300)
        want("5.4%" not in page.inner_text("body"), f"{who}: Back after leaving shows no result")
    ctx.close()

    # 4. a curious visitor
    who = f"{size}: curious visitor"
    ctx, page, out = visitor(browser, base, w, h, scale)
    page.goto(base + "/")
    seen = first_screen(page)
    want("AI that stays inside your building" in seen and "appliance" in seen, f"{who}: the first screen says what it is")
    want("See an example" in seen, f"{who}: the first screen offers an example")
    press(page, "main", "See an example", who)
    page.wait_for_timeout(500)
    want("$555" in page.inner_text("main") and page.evaluate("document.getElementById('example').getBoundingClientRect().top < innerHeight"), f"{who}: the example is shown")
    ctx.close()


def searches(browser, base):
    ctx, page, out = visitor(browser, base, 1280, 800)
    page.goto(base + "/")
    for words, right in SEARCHES:
        page.keyboard.press("Control+k")
        page.wait_for_selector(".pa-search-overlay.pa-open .pa-search-input")
        page.fill(".pa-search-input", words)
        page.wait_for_timeout(250)
        got = page.evaluate("[...document.querySelectorAll('.pa-search-opt')].slice(0,3).map(a => a.getAttribute('href'))")
        ok = got and any(got[0].split("#")[0].split("?")[0].endswith(r) for r in right.split("|"))
        want(ok, f"search '{words}' puts {right} first (got {got[:2]})")
        page.keyboard.press("Escape")
        page.wait_for_timeout(120)
    # what is typed goes nowhere and stays nowhere
    page.keyboard.press("Control+k")
    page.fill(".pa-search-input", SECRET)
    page.wait_for_timeout(300)
    page.goto(base + "/contact.html")
    for field in ("ct-name", "ct-org"):
        page.fill("#" + field, SECRET)
    page.fill("#ct-email", "zebulon@example.com")
    page.goto(base + "/patients.html")
    kept = page.evaluate("JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage), document.cookie])")
    word = "zebulon"
    want(word not in kept.lower(), "what a visitor types is not kept in the browser")
    want(not any(word in (u + d).lower() for _, u, d in out), "what a visitor types is sent to no other site")
    ctx.close()


def patients(browser, base):
    """W-545: the patient guide on a narrow phone. What is available stands above three choices, all in the first screen;
    nothing on the page sells anything; and all of it works with JavaScript switched off."""
    for js in (True, False):
        ctx, page, out = visitor(browser, base, 360, 800, js=js)
        name = "JavaScript " + ("on" if js else "off")
        page.goto(base + "/patients.html")
        low = [a.bounding_box() for a in page.locator(".pt-ways a").all()]
        want(len(low) == 3 and all(b and b["y"] + b["height"] <= 800 and b["height"] >= 44 for b in low), f"the three choices are in the first screen, {name}")
        now = page.locator(".pt-now").bounding_box()
        want(now and low and now["y"] < low[0]["y"], f"what is available today stands above the choices, {name}")
        sells = [t for t in page.locator("a:visible, button:visible").all_inner_texts() if any(w in t.lower() for w in ("pilot", "pricing", "quote", "buy"))]
        want(not page.locator(".nav-cta:visible, .mob-cta:visible, .foot-pitch:visible, main form, main input, main textarea").count() and not [t for t in sells if "request" in t.lower()], f"no sales button and no form on the patient guide, {name} ({sells[:4]})")
        page.locator(".pt-ways a", has_text="question for my practice").click()
        want(at(page, base).startswith("/patients.html#"), f"a question leads to a part of the same page, {name}")
        want(page.evaluate("document.querySelector(location.hash).getBoundingClientRect().top") < 400 if js else True, f"that part is on the screen, {name}")
        # W-546: "a result looks wrong" and "I want my records" both name the visitor's own practice, and nothing can be typed or uploaded
        for part, says in (("#correct", ("your practice", "correction", "who will answer")), ("#records", ("your practice", "copy", "cost"))):
            text = page.inner_text(part).lower()
            want(all(w in text for w in says) and not page.locator(part + " input, " + part + " textarea, " + part + " form, " + part + " [href^='mailto:'], " + part + " [href*='contact.html']").count(), f"{part} sends the reader to the practice and takes nothing, {name}")
        # W-547: a guardian can tell beforehand what will be missing, and where to change it
        g = page.inner_text("#guardian")
        want(all(w in g for w in ("Asking", "Approving", "Limits", "end date", "ending it")) and "test results" in g.split("Morgan cannot open")[1][:80] and "practice" in g.split("ended it?")[1], f"guardian access: grant, limits, end and help are explained, {name}")
        page.emulate_media(media="print")
        want(page.locator("#correct .pt-say").is_visible() and not page.locator("header:visible, footer:visible, .pt-ways:visible").count(), f"printed, the page is the words to say, without the menus, {name}")
        page.emulate_media(media="screen")
        page.goto(base + "/patients.html")
        page.locator(".pt-ways a", has_text="Show me an example").click()
        want(at(page, base).startswith("/patient-demo/"), f"the example opens, {name}")
        want("fictional" in page.inner_text("body").lower(), f"the example says that it is fictional, {name}")
        ctx.close()


def first_choice(browser, base):
    """W-552: on a phone and on a laptop, the first screen of the home page asks one question. Every answer, and help for
    patients, is on it, big enough to press, with and without JavaScript, and still free after the pilot card arrives."""
    for w, h in ((360, 800), (1363, 936)):
        for js in (True, False):
            ctx, page, out = visitor(browser, base, w, h, js=js)
            page.goto(base + "/")
            name = f"home page at {w} by {h}, JavaScript {'on' if js else 'off'}"
            if js:
                page.wait_for_timeout(6800)
                want(page.locator("#pai-pilot-cta").count() == 1, f"{name}: the pilot card has arrived")
            ways = page.locator(".hm-ways a, .hm-also a")
            free = page.evaluate("""() => [...document.querySelectorAll('.hm-ways a, .hm-also a')].filter(a => { const r = a.getBoundingClientRect();
                const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return r.top >= 0 && r.bottom <= innerHeight && r.height >= 44 && a.contains(top); }).length""")
            want(ways.count() == 10 and free == 10, f"{name}: ten choices on the first screen, all free to press ({free} of {ways.count()})")
            want(page.locator("main .hm h1").count() == 1 and not page.locator(".hm video, .hm iframe, .hm img").count(), f"{name}: no film or picture stands before the choice")
            ctx.close()


PEOPLE = (("Patients", "/patients.html"), ("Products", "/solutions.html#products"), ("Pricing", "/pricing.html"), ("Contact", "/contact.html"),
          ("Sell or introduce it", "/seller-kit.html"), ("Check the engineering", "/documentation-hub/technical/"), ("Invest", "/investors.html"), ("Study it", "/partners.html"))


def menus(browser, base):
    """W-554: with a finger on a phone and with keys on a laptop, each audience gets from the menu to its page; Escape
    closes a menu and gives the keyboard back to the button that opened it; an open menu stays on the screen."""
    for words, to in PEOPLE:
        ctx = browser.new_context(viewport={"width": 360, "height": 740}, has_touch=True, is_mobile=True)
        page = ctx.new_page()
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        page.goto(base + "/")
        page.locator("#mobile-menu").tap()
        page.wait_for_timeout(350)
        link = page.locator("#mobile-nav-panel a", has_text=words).first
        if not link.is_visible():
            page.locator("#mobile-nav-panel summary", has_text="I am here to").tap()
            page.wait_for_timeout(150)
        box = link.bounding_box()
        want(box and box["height"] >= 44 and box["y"] + box["height"] <= 740, f"phone menu: '{words}' is on the first screen of the menu, big enough for a finger")
        link.tap()
        page.wait_for_timeout(600)
        want(at(page, base).startswith(to), f"phone menu: '{words}' opens {to} (got {at(page, base)})")
        ctx.close()
    ctx, page, out = visitor(browser, base, 360, 740)
    page.goto(base + "/")
    page.focus("#mobile-menu")
    page.keyboard.press("Enter")
    page.wait_for_timeout(350)
    page.keyboard.press("Escape")
    page.wait_for_timeout(350)
    want(page.evaluate("document.activeElement.id") == "mobile-menu" and page.get_attribute("#mobile-menu", "aria-expanded") == "false", "phone menu: Escape closes it and returns to its button")
    ctx.close()
    ctx, page, out = visitor(browser, base, 1363, 760)
    page.goto(base + "/")
    for name, menu_id in (("Products", "menu-products"), ("More", "menu-more")):
        b = page.locator("#desktop-nav button", has_text=name)
        b.focus()
        page.keyboard.press("Enter")
        page.wait_for_timeout(250)
        r = page.locator("#" + menu_id).bounding_box()
        want(r and r["x"] >= 0 and r["x"] + r["width"] <= 1363 and r["y"] + r["height"] <= 760, f"{name} menu: all of it is on the screen, or it scrolls inside itself")
        page.keyboard.press("Tab")
        want(page.evaluate("!!document.activeElement.closest('#%s')" % menu_id), f"{name} menu: Tab goes into it")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        want(page.evaluate("document.activeElement.textContent.trim().startsWith('%s')" % name) and b.get_attribute("aria-expanded") == "false", f"{name} menu: Escape closes it and returns to its button")
    for words, to in PEOPLE[4:]:
        page.goto(base + "/")
        page.locator("#desktop-nav button", has_text="More").focus()
        page.keyboard.press("Enter")
        page.wait_for_timeout(200)
        for _ in range(12):
            page.keyboard.press("Tab")
            if words in page.evaluate("document.activeElement.textContent"):
                break
        page.keyboard.press("Enter")
        page.wait_for_timeout(600)
        want(at(page, base).startswith(to), f"More menu, keys only: '{words}' opens {to} (got {at(page, base)})")
    ctx.close()


def low_vision(browser, base):
    """W-555: a laptop at 400 percent (320 by 256), after the late pilot card: help, a result and the way out can all be
    reached with taps and keys alone, nothing runs sideways, and no bar covers the words. Then motion and paper."""
    ctx = browser.new_context(viewport={"width": 320, "height": 256}, reduced_motion="reduce")
    page = ctx.new_page()
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    stuck = """() => [...document.querySelectorAll('body *')].filter(e => { const c = getComputedStyle(e), r = e.getBoundingClientRect();
        return (c.position === 'fixed' || c.position === 'sticky') && c.visibility !== 'hidden' && !e.closest('[inert]') && r.height > 40 && r.width > 200 && r.top < 256 && r.bottom > 0; }).map(e => e.tagName + '#' + e.id + '.' + e.className)"""
    page.goto(base + "/")
    page.wait_for_timeout(6800)
    for name, go in (("the patient guide", lambda: page.locator(".hm-also a").first.click()),
                     ("the example", lambda: page.locator(".pt-ways a", has_text="Show me an example").click()),
                     ("the portal", lambda: page.get_by_role("button", name="Enter as the fictional patient").click()),
                     ("the results", lambda: page.get_by_role("link", name="Open results").click()),
                     ("a result", lambda: page.get_by_role("link", name="Open the Hemoglobin A1c result").click())):
        go()
        page.wait_for_timeout(500)
        page.evaluate("scrollTo(0, 500)")
        page.wait_for_timeout(150)
        want(page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 1, f"400% zoom: {name} does not run sideways")
        bars = page.evaluate(stuck)
        want(not bars, f"400% zoom: no bar covers {name} ({bars[:2]})")
    want("5.4%" in page.inner_text("body"), "400% zoom: the result can be read")
    page.locator("#pd-exit").click()
    page.wait_for_timeout(300)
    want("5.4%" not in page.inner_text("body"), "400% zoom: the way out works, and the result is gone")
    for p in ("/", "/living-memorials/", "/founding-commercial-leadership.html"):
        page.goto(base + p)
        page.wait_for_timeout(500)
        moving = page.evaluate("document.getAnimations().filter(a => a.playState === 'running').length")
        want(moving == 0, f"{p}: nothing moves when the visitor asked for no motion ({moving})")
    ctx.close()
    ctx, page, out = visitor(browser, base, 1000, 800)
    for p in ("/patient-advocacy.html", "/rehability/", "/rehability/marcus-memory-helper/"):
        page.goto(base + p)
        page.evaluate("window.print = () => { window.shown = [...document.querySelectorAll('main h1, main .in-short')].length; window.cls = document.documentElement.className; }")
        page.get_by_role("button", name="Print the short version").click()
        want("print-short" in page.evaluate("window.cls || ''"), f"{p}: the short version can be printed")
        page.emulate_media(media="print")
        page.evaluate("document.documentElement.classList.add('print-short')")
        words = len(page.inner_text("main").split())
        want(20 < words < 140 and not page.locator("header:visible, footer:visible").count(), f"{p}: on paper the short version is short ({words} words), without the menus")
        page.emulate_media(media="screen")
    ctx.close()


def read_aloud(browser, base):
    """W-556: what the browser hands to a screen reader on the pages people need most. This is not a screen reader."""
    ctx, page, out = visitor(browser, base, 1280, 800)
    cdp = ctx.new_cdp_session(page)
    def heard():
        nodes = cdp.send("Accessibility.getFullAXTree")["nodes"]
        return [((n.get("role") or {}).get("value", ""), ((n.get("name") or {}).get("value") or "").strip()) for n in nodes if not n.get("ignored")]
    for p in ("/patients.html", "/patient-demo/", "/contact.html", "/for-physicians.html", "/investors.html", "/pricing.html"):
        page.goto(base + p)
        page.wait_for_timeout(300)
        tree = heard()
        bare = [r for r, n in tree if r in ("link", "button", "textbox", "combobox", "checkbox", "radio", "dialog", "form") and not n]
        want(not bare, f"{p}: every control has a name when read aloud ({bare[:3]})")
        want(sum(r == "main" for r, _ in tree) == 1 and next((n for r, n in tree if r == "heading"), "") != "", f"{p}: one main part, and it begins with a heading")
        want(not page.locator("main [role=alert]:visible").count(), f"{p}: nothing interrupts the reader when the page opens")
    page.goto(base + "/")
    page.keyboard.press("Control+k")
    page.wait_for_timeout(200)
    page.fill(".pa-search-input", "zzqqxx")
    page.wait_for_timeout(300)
    want("No results" in " ".join(page.locator(".pa-search-overlay [aria-live]").all_inner_texts()), "search: 'No results' is announced")
    seen = set()
    for _ in range(8):
        page.keyboard.press("Tab")
        seen.add(page.evaluate("(document.activeElement.getAttribute('aria-label') || document.activeElement.textContent || '').trim()"))
        want(page.evaluate("!!document.activeElement.closest('.pa-search-overlay')"), "search: Tab stays in the open window") if _ == 7 else None
    want(any("lose" in s for s in seen) and len(seen) >= 3, f"search: Tab reaches the field, Close and the links ({sorted(seen)[:4]})")
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    want(not page.locator(".pa-search-overlay.pa-open").count(), "search: Escape closes it from anywhere inside")
    ctx.close()


def light(browser, base):
    """W-557: no whole picture is stored inside a page, and the four busiest task pages ask for no film until someone presses play."""
    fat = []
    for f in sorted(SITE.rglob("*.html")):
        if "node_modules" in str(f) or "games" in f.parts:
            continue
        if re.search(r"base64,[A-Za-z0-9+/=]{40000,}", f.read_text(encoding="utf-8", errors="replace")):
            fat.append(str(f.relative_to(SITE)))
    want(not fat, f"no page carries a large picture inside its own text {fat[:3]}")
    ctx, page, out = visitor(browser, base, 360, 740)
    asked = []
    page.on("request", lambda r: asked.append(r.url))
    for p in ("/", "/patients.html", "/for-physicians.html", "/contact.html", "/patient-demo/"):
        del asked[:]
        page.goto(base + p)
        page.wait_for_timeout(700)
        films = [u for u in asked if re.search(r"\.(mp4|webm|mov)(\?|$)", u)]
        want(not films, f"{p}: no film is loaded before anyone presses play {films[:2]}")
    ctx.close()


LOST = (("/patient-portal-login.html", "/patients.html", "a patient with an old link"), ("/pricing-2025.html", "/pricing.html", "a buyer with a stale bookmark"),
        ("/partner-program/msp.html", "/channel-partners.html", "a seller"), ("/technical-documentation", "/documentation-hub/technical/", "an engineer"),
        ("/investor-deck.pdf", "/investors", "an investor"), ("/academic-partnerships", "/partners.html", "a researcher"))


def rescue(browser, base):
    """W-558: from a page that does not exist, a search without answers, and a computer without a mail program, each
    visitor gets back to the task. Codes and names in a failed address go nowhere."""
    for wrong, right, who in LOST:
        ctx, page, out = visitor(browser, base, 360, 740)
        page.route("**" + wrong + "*", lambda r: r.fulfill(status=404, content_type="text/html", body=(SITE / "404.html").read_text(encoding="utf-8")))
        page.goto(base + wrong + "?code=ZX81-SECRET&name=Jane")
        page.wait_for_timeout(700)
        want("This page is not here" in page.inner_text("h1"), f"{who}: is told that the page is not here")
        ways = page.locator("main .nh li a").evaluate_all("a => a.map(x => x.getAttribute('href'))")
        want(any(w.startswith(right) for w in ways), f"{who}: finds {right} on that page ({ways[:4]})")
        mail = page.get_attribute("#report-broken-link", "href")
        want("SECRET" not in mail and "Jane" not in mail and "ZX81" not in mail, f"{who}: the message about the broken link carries no code and no name")
        page.locator(f'main .nh li a[href^="{right}"]').first.click()
        page.wait_for_timeout(400)
        want(page.locator("h1").first.is_visible() and "not here" not in page.inner_text("h1"), f"{who}: is back on a real page")
        ctx.close()
    ctx, page, out = visitor(browser, base, 360, 740, js=False)
    page.goto(base + "/404.html")
    want(page.locator("main .nh li a:visible").count() == 9, "the page 'not here' offers nine ways on without JavaScript")
    ctx.close()
    ctx, page, out = visitor(browser, base, 360, 740)
    page.goto(base + "/")
    page.locator("[data-search-open]").first.click()
    page.fill(".pa-search-input", "zzqqxx")
    page.wait_for_timeout(300)
    page.locator(".pa-search-empty a", has_text="Help for patients").click()
    page.wait_for_timeout(400)
    want(at(page, base).startswith("/patients.html"), "a search without answers leads on to help for patients")
    page.goto(base + "/patients.html#an-old-part")
    want(page.locator("h1").is_visible() and page.evaluate("scrollY") < 50, "a link to a part that is gone opens the top of the page")
    ctx.close()


DECISIONS = (("/for-contractors.html", ("#2207", "runs up to 50 ft", "On the bill list: $0.00", "On the bill list: $555.00", "rejects it", "not as recovered"), ("/bill-what-you-built.html", "#limits", "#pilot")),
             ("/for-attorneys.html", ("June 2", "June 6", "Section 12", "Export held", "not liable"), ("/evidence-ledger.html", "#legal-limits", "/law-firm-pilot.html")),
             ("/for-physicians.html", ("completed physical therapy", "not completed", "Not signed", "2 of 12"), ("/evidence-ledger.html", "#medical-limits", "/pricing.html#medical-pilot")),)


def decisions(browser, base):
    """W-560 and after: the first thing a buyer meets is a decision they can check. The two records open with a finger, also
    without JavaScript; what was missed, who checks it and what is not proven is in words; and it is called made-up."""
    for p, words, ways in DECISIONS:
        for js in (True, False):
            ctx, page, out = visitor(browser, base, 360, 740, js=js)
            page.goto(base + p)
            name = f"{p}, JavaScript {'on' if js else 'off'}"
            first = page.evaluate("[...document.querySelectorAll('main section')].findIndex(s => s.id === 'worked-example')")
            want(0 < first <= 1, f"{name}: the decision is the first thing after the headline ({first})")
            for d in page.locator("#worked-example summary").all():
                d.click()
            t = page.inner_text("#worked-example")
            want(all(w.lower() in t.lower() for w in words), f"{name}: the evidence can be read {[w for w in words if w.lower() not in t.lower()]}")
            want("made-up" in t.lower() and all(q in t for q in ("Who checks it?", "What is not proven?")), f"{name}: it says made-up, who checks and what is not proven")
            for w in ways:
                want(page.locator(f'#worked-example a[href$="{w}"]').count() >= 1, f"{name}: leads to {w}")
            ctx.close()


def terms(browser, base):
    """W-563 and W-564: the four pilots can be compared and printed on one page, no price is invented, and the end of a pilot is explained."""
    ctx, page, out = visitor(browser, base, 360, 740)
    page.goto(base + "/pilot-program.html#compare")
    t = page.inner_text("#compare")
    want(all(w in t for w in ("What you pay", "How long", "Who you need", "The computer", "Included", "Optional", "After the pilot", "in writing before anything starts")), "the comparison answers what is paid, included, optional and agreed")
    want(not re.search(r"\$\s?\d", t), "the comparison invents no price")
    want(page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 1, "the comparison fits a phone")
    want(page.locator("#compare td[data-for]").count() == 32, "every pilot has an answer to every question")
    ctx.close()
    ctx = browser.new_context(viewport={"width": 1100, "height": 800})
    page = ctx.new_page()
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    page.goto(base + "/pilot-program.html")
    page.evaluate("document.documentElement.classList.add('print-short')")
    page.wait_for_timeout(200)
    pages = page.pdf(format="Letter").count(b"/Type /Page\n") or page.pdf(format="Letter").count(b"/Type /Page")
    page.goto(base + "/pricing.html#ending")
    t = page.inner_text("#ending")
    want(all(w in t for w in ("records first", "until you confirm", "wiped", "goes back to Pocono AI", "Not decided on this page")), "a buyer can read how a pilot ends without going on")
    for p in ("/pricing.html", "/investors.html", "/pilot-program.html", "/pilot-brief.html", "/terms.html", "/sla.html", "/for-physicians.html", "/trust.html", "/deployment.html"):
        page.goto(base + p)
        t = page.inner_text("main") if page.locator("main").count() else page.inner_text("body")
        bad = re.findall(r"[^.]*(?:50% of remaining|early termination[^.]*(?:fee|pay|%)|automatically renew|24-month (?:term|commitment)|12-month minimum)[^.]*", t, re.I)
        bad = [b for b in bad if "no longer" not in b and "no " not in b.lower()]
        want(not bad, f"{p}: no fee for leaving and no automatic renewal is implied {bad[:1]}")
    want(pages <= 2, f"the comparison prints on one sheet of paper ({pages} sides)")
    ctx.close()


def cost(browser, base):
    """W-565: the cost page against an example worked out by hand, no documents, a missing price, and a result below zero."""
    ctx, page, out = visitor(browser, base, 360, 740)
    page.goto(base + "/roi.html")
    def fill(**v):
        page.locator("#cm-clear").click()
        for k, x in v.items():
            page.fill("#" + k, str(x))
        page.locator(".cm-go").click()
        return page.inner_text("#cm-out")
    a = page.evaluate("poconoCost({n:60,t0:50,c1:32,s0:0,t1:15,r:4,c2:150,w:20,tw:20,m:300,f:1000,h:10,k:12})")
    want([round(a[k], 2) for k in ("today", "prepare", "check", "redo", "room", "monthly", "total", "noneTotal")] == [1600, 480, 600, 128, 392, 92, -216, -12120], f"cost: the example worked out by hand agrees {a}")
    base_v = dict(n=60, t0=50, c1=32, t1=15, r=4, c2=150, w=20, tw=20)
    t = fill(**base_v, m=300, f=1000, h=10, k=12)
    want("saves $92" in t and "costs $216 more" in t and "costs $12,120 more" in t, "cost: a month that saves, a year that costs more, and the case where nothing gets faster")
    t = fill(**base_v)
    want("below $392 a month" in t and "monthly fee is missing" in t and "not known yet" in t, "cost: a missing price stays missing and is not taken as zero")
    want("costs" in fill(**{**base_v, "t1": 60}, m=300, f=0) and "more" in page.inner_text("#cm-out h2"), "cost: a result below zero is said plainly")
    want("No documents" in fill(**{**base_v, "n": 0}, m=300), "cost: no documents, no saving")
    want("Something is missing" in fill(n=5), "cost: an unfinished form says what is missing")
    page.locator("#cm-ex").click()
    want("Made-up numbers" in page.inner_text("#cm-out"), "cost: the example is called made-up")
    page.locator("#cm-clear").click()
    want(not page.locator("#cm-out").is_visible() and page.input_value("#n") == "", "cost: Clear empties the page")
    page.reload()
    want(page.input_value("#n") == "" and page.evaluate("localStorage.length + sessionStorage.length + document.cookie.length") == 0, "cost: nothing is kept")
    ctx.close()


def writing(browser, base):
    """W-566: the last step, for a buyer, a partner, an investor and a patient, by keyboard on a phone screen, with no mail program. Nothing is sent."""
    for topic, word in (("medical", "Medical practice pilot"), ("partner", "Technical partner"), ("investor", "Investor")):
        ctx, page, out = visitor(browser, base, 360, 740)
        page.add_init_script("window.__left = []; document.addEventListener('click', () => {}, true);")
        page.goto(base + f"/contact.html?topic={topic}#pilot")
        want(word in page.evaluate("(() => { const s = document.getElementById('ct-inquiry-type'); return s.options[s.selectedIndex].text; })()"), f"{topic}: the right kind of message is chosen")
        want("Marcus" in page.inner_text("#ct-who") and "only when you press Send" in page.inner_text("#ct-who"), f"{topic}: it says who reads it and when it is sent")
        page.focus("#ct-email")
        page.keyboard.type("someone@example.com")
        for _ in range(4):
            page.keyboard.press("Tab")
            if page.evaluate("document.activeElement.id") == "ct-message":
                break
        page.keyboard.type("We would like to talk about one workflow.")
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        t = page.inner_text("#ct-status")
        want(page.locator("#ct-status").is_visible() and "Nothing has been sent yet" in t and "If nothing opened" in t, f"{topic}: without a mail program the message is there to copy, and nothing claims that it was sent")
        want("We would like to talk" in page.input_value("#ct-status-text") and "To: marcus@poconoai.com" in page.input_value("#ct-status-text"), f"{topic}: the copy carries the address and the words")
        want(not re.search(r"\b(thank you|received|submitted|we got)\b", t, re.I), f"{topic}: no receipt that nobody can give")
        want(not out or not any("example.com" in u + (d or "") for _, u, d in out), f"{topic}: nothing typed goes to another site")
        ctx.close()
    ctx, page, out = visitor(browser, base, 360, 740)
    page.goto(base + "/contact.html")
    page.fill("#ct-message", "my result")
    page.select_option("#ct-inquiry-type", "patient")
    want("call your own practice" in page.inner_text("#ct-patient") and not page.locator(".ct-submit-btn").is_visible() and page.input_value("#ct-message") == "", "patient: the form steps aside, empties the message and names the practice")
    page.locator("#ct-patient a").click()
    page.wait_for_timeout(300)
    want(at(page, base).startswith("/patients.html"), "patient: the way leads to the patient guide")
    page.goto(base + "/contact.html?topic=patient")
    want(page.locator("#ct-patient").is_visible(), "patient: a link that says patient opens the same words")
    ctx.close()


def seller(browser, base):
    """W-567 and after: a new seller can tell who fits, on a phone, and has the words to say no."""
    ctx, page, out = visitor(browser, base, 360, 740)
    page.goto(base + "/channel-partners.html")
    page.locator('main a[href="/seller-kit.html"]').first.click()
    page.wait_for_timeout(300)
    t = page.inner_text("#qualify")
    want(all(w in t for w in ("The work", "The people who decide", "The people who check", "The records", "What success is")), "seller: five questions, about the work, authority, checking, records and success")
    want("approval without a person" in t and "How to say no" in t and "preview" in t, "seller: the reasons to decline are there, with words to use")
    want("no customer results" in page.inner_text("main"), "seller: the page says first what we do not have")
    want(page.locator("main form, main input, main textarea").count() == 0, "seller: the page collects nothing")
    limits = (65, 195, 195, 130, 65)                      # what a calm speaker says in 30, 90, 90, 60 and 30 seconds, at 130 words a minute
    for who in ("doctor", "lawyer", "contractor"):
        rows = page.evaluate("id => [...document.getElementById('demo-' + id).nextElementSibling.nextElementSibling.querySelectorAll('td')].map(td => { const c = td.cloneNode(true); c.querySelectorAll('strong,em').forEach(e => e.remove()); return c.textContent.trim().split(/\\s+/).length; })", who)
        want(len(rows) == 5 and all(n <= m for n, m in zip(rows, limits)), f"seller: the script for a {who} fits into five minutes when spoken {rows}")
        link = page.evaluate("id => document.getElementById('demo-' + id).nextElementSibling.querySelector('a').getAttribute('href')", who)
        shown = visitor(browser, base, 360, 740)
        shown[1].goto(base + link)
        want(shown[1].locator("#worked-example summary").count() >= 2 and shown[1].locator("main input[type=password]").count() == 0, f"seller: the page for the {who} opens without a sign-in and has papers to open")
        shown[0].close()
    rows = page.locator("#answers tbody tr")
    want(rows.count() == 6 and all(r.locator("td").nth(1).locator("a").count() >= 1 and len(r.locator("td").nth(2).inner_text().split()) > 6 for r in rows.all()), "seller: six answers, each with a public source and a limit")
    t = page.inner_text("#answers").lower()
    want(not re.search(r"\b(guarantee|proven to|certified|our customers|saves you|hipaa compliant)\b", t), "seller: no answer invents a result, a customer or a certificate")
    t = page.inner_text("#handoff")
    want(all(w in t for w in ("The quote", "Installation", "Training the people", "broken, lost", "The review at the end")) and page.locator("#handoff tbody tr").count() == 8, "seller: quote, installation, training, incident and review each have an owner")
    note = page.inner_text("#intro")
    want("Next step: [" in note and "by [date]" in note and "promised no price" in note, "seller: an introduction names who does what by when")
    want("lists none today" in t, "seller: interested people are not called partners")
    t = page.inner_text("#practise")
    want(page.locator("#practise tbody tr").count() == 3 and "One wrong promise means: once more" in t and "one step, one name and one day" in t, "seller: three exercises, and when somebody is ready")
    ctx.close()


def engineering(browser, base):
    """W-572 and after: a technical reader finds every way out, what was tested and what depends on settings."""
    ctx, page, out = visitor(browser, base, 360, 740)
    page.goto(base + "/how-it-works.html#data-flow")
    t = page.inner_text("#data-flow")
    want(page.locator("#data-flow tbody tr").count() == 20 and all(w in t for w in ("Epic", "MyChart", "Reminder texts", "Web search", "Notices on a phone", "Payments", "Help from Pocono AI", "Updates", "Backups", "exported", "One switch stands above them all")), "engineering: six steps of normal work and fourteen ways out, as the software itself lists them")
    want(page.locator("#data-flow table").nth(1).locator("tbody tr").evaluate_all("r => r.every(x => x.querySelectorAll('td').length === 4 && [...x.querySelectorAll('td')].every(d => d.innerText.trim().length > 1))"), "engineering: each way out names what moves, who switches it on and how far it is tested")
    want(page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 1, "engineering: it fits a phone")
    page.goto(base + "/trust.html")
    t = page.inner_text("main")
    bad = [w for w in ("structurally cannot receive", "No transmission to intercept", "No remote server to breach", "eliminates the transmission entirely", "Data Never Leaves", "hobby project", "24 Experts", "Simulated Verdict") if w.lower() in t.lower()]
    want(not bad and page.locator('main a[href="/how-it-works.html#data-flow"]').count() >= 1, f"engineering: the trust page makes no absolute promise and leads to the list {bad}")
    # W-573: the exercise gives the same results in the browser as on the command line, a changed line is noticed, and it says what it is not
    ctx2, page2, out2 = visitor(browser, base, 360, 740)
    page2.goto(base + "/evidence-exercise.html")
    page2.click("#ex-run")
    page2.wait_for_timeout(400)
    want("5 of 5 came out as expected" in page2.inner_text("#ex-sum"), "exercise: five of five come out as expected")
    t = page2.inner_text("main")
    want(all(w in t for w in ("Refused: nothing answers this", "Held: two papers disagree", "it is not the Sentinel Node", "never supplied", "What this cannot prove")), "exercise: an answer, a refusal, a conflict, a missing paper, and what it is not")
    page2.click("#ex-check")
    page2.wait_for_timeout(300)
    want("All 6 lines match" in page2.inner_text("#ex-chain"), "exercise: the fingerprints match the published one")
    page2.click("#ex-cheat")
    page2.wait_for_timeout(300)
    want("do not match from line 6" in page2.inner_text("#ex-chain"), "exercise: a changed line is noticed")
    ctx2.close()
    import subprocess
    r = subprocess.run(["node", str(SITE / "evidence-exercise.js")], capture_output=True, text=True)
    want(r.returncode == 0 and r.stdout.count("as expected") == 6 and "DIFFERENT" not in r.stdout, "exercise: the same on the command line")
    page.goto(base + "/medical-interoperability.html#how-far")
    t = page.inner_text("#how-far")
    want(page.locator("#how-far table").first.locator("tbody tr").count() == 5 and t.count("Not yet") >= 8 and "Not built" in t and "unverified" in t, "connections: stand-in, test area, practice and real use are kept apart, in both directions")
    want("No hospital, practice or company has switched on access" in t, "connections: nobody is said to have access who has not confirmed it")
    page.goto(base + "/deployment-guide.html#drills")
    t = page.inner_text("#drills")
    want(t.count("Planned") == 3 and "95 mg/dL" in t and "made-up practice" in t and "not appliance hardware" in t, "drills: what ran, on what, checked how, and three that are only planned")
    want("did not notice" in t and "not released yet" in t, "drills: the mistake that the drill found is there")
    import csv
    rows = list(csv.DictReader(open(SITE / "pilot-example.csv", encoding="utf-8")))
    counted = [r for r in rows if r["counts"] == "yes"]
    usable = [r for r in counted if r["reader_1"] in ("kept", "small")]
    page.goto(base + "/pilot-evidence-framework.html#method")
    t = page.inner_text("#method")
    share = f"{round(100 * len(usable) / len(counted))}%"
    want(f"{len(usable)} of {len(counted)}" in t and share in t, f"method: the figure on the page is what the list gives ({len(usable)} of {len(counted)}, {share})")
    want("discharge summary" in rows[10]["note"] and "draft 11" in t and "invented drafts" in t, "method: the failure can be found in the list, and the example is called invented")
    # W-577: the three investor pages give the same counts
    page.goto(base + "/investors.html#status")
    t = page.inner_text("#status")
    want(all(w in t for w in ("Zero means we counted", "Unknown", "Not disclosed", "Modeled", "we counted 3")) and t.count("December 30, 2026") + t.count("December 31, 2026") >= 7, "investors: zero, unknown, not disclosed and modeled are apart, and the counts have dates")
    page.goto(base + "/investors-hub.html")
    h = page.inner_text("#status")
    want("revenue zero, paid accounts zero, pilots zero" in h and "One conversation" in h, "investors: the hub gives the same counts")
    page.goto(base + "/where-we-are.html#four-places")
    w = page.inner_text("#four-places")
    want("No customer runs a Sentinel Node today" in w and "A-1176 to A-1179" in w and "Not released" in w, "investors: at a customer, released, main line and review are four places")
    # W-578: the table is what the calculator gives, and a case that never pays is there
    page.goto(base + "/installation-economics.html")
    got = []
    for i in range(4):
        page.click(f".ie-b button >> nth={i}")
        got.append(page.inner_text("#ie-out"))
    want("after 8 months" in got[0] and "75%" in got[0] and "$12,000" in got[0], "economics: the example pays back after 8 months, with a margin of 75%")
    want("after 18 months" in got[1] and "35%" in got[1] and "never comes back" in got[2] and "$1,500" in got[3], "economics: more help, a case that never pays, and a customer who leaves early")
    page.fill("#ie-fee", "")
    want("Please put a number" in page.inner_text("#ie-out"), "economics: an empty field is asked for, not counted as zero")
    want("invented" in page.inner_text("main .say.no") and "No customer has shown it" in page.inner_text("main"), "economics: the numbers are called invented, and the 75% modeled")
    # W-579: four steps, each with a proof, a person and a way to fail
    page.goto(base + "/investors.html#next")
    rows = page.locator("#next tbody tr")
    want(rows.count() == 4 and all(all(c.strip() for c in rows.nth(i).locator("td").all_inner_texts()) for i in range(4)), "investors: four next steps, each with what it shows, its proof, a person and a way to fail")
    want("None of these has happened" in page.inner_text("#next") and "\u2713" not in page.inner_text(".uof-list"), "investors: nothing planned looks done")
    # W-580: the patient film starts only when somebody presses play, and nothing is lost without it
    ctx3, page3, out3 = visitor(browser, base, 360, 740)
    media = []
    page3.on("request", lambda r: media.append(r.url) if r.url.endswith(".mp4") else None)
    page3.goto(base + "/patients.html#film")
    page3.wait_for_timeout(500)
    v = page3.locator("#film video")
    want(not media and v.get_attribute("autoplay") is None and v.get_attribute("controls") is not None, "film: not a byte of it is loaded before somebody presses play")
    page3.locator("#film summary").focus()
    page3.keyboard.press("Enter")
    t = page3.inner_text("#film")
    vtt = (SITE / "assets/media/who-can-see-my-results-36s.vtt").read_text(encoding="utf-8")
    said = " ".join(l for l in vtt.split("\n") if l and "-->" not in l and l != "WEBVTT")
    plain = lambda x: "".join(c for c in x.lower() if c.isalnum())
    want(all(plain(p) in plain(t) for p in said.split(". ")), "film: every sentence of the film stands on the page, opened by keyboard")
    want(page3.locator("#film ol li").count() == 4 and all(i.get_attribute("alt") for i in page3.locator("#film ol img").all()), "film: four steps with pictures that have a description")
    v.evaluate("v => { v.muted = true; return v.play(); }")
    page3.wait_for_timeout(1500)
    want(v.evaluate("v => v.currentTime > 0.3 && v.videoWidth === 720 && Math.round(v.duration) === 36"), "film: it plays, and it is 36 seconds long")
    ctx3.close()
    # W-581: the 20-second films are easy to find, and the long one opens at the job
    page.goto(base + "/videos.html#twenty-seconds")
    want(page.locator("#twenty-seconds video").count() == 2 and all(v.get_attribute("preload") == "none" and v.get_attribute("autoplay") is None for v in page.locator("#twenty-seconds video").all()), "films: two short ones on the films page, and none starts by itself")
    for q in page.locator("#twenty-seconds summary").all():
        q.click()
    t = page.inner_text("#twenty-seconds")
    want("discharge summary" in t and "physician" in t and "Section 12" in t and "attorney" in t, "films: what was missing and who decided can be read")
    page.goto(base + "/for-physicians.html")
    page.click('.dc-more a[href="#medical-video"]')
    want("#medical-video" in page.url and page.locator("#medical-video").is_visible(), "films: the physician's example leads to its film")
    page.goto(base + "/what-got-left-out.html#t=130")
    want(page.evaluate("() => { const v = document.querySelector('#film video'); return v.controls && document.querySelector('.wg-cover').hidden; }"), "films: a link to a time takes the cover away and shows the player")
    # W-582: nobody promises without "by default" that data can never leave
    loose = []
    for f in sorted(SITE.glob("*.html")):
        if f.name in ("audit.html", "transparency.html") or "v38" in f.name:
            continue
        for m in re.finditer(r"(?i)(no (PHI|data|client data)|zero data|nothing|records never|data never) leaves? (your|the) (building|office|practice)", f.read_text(encoding="utf-8")):
            near = f.read_text(encoding="utf-8")[max(0, m.start() - 90):m.end() + 60].lower()
            if not any(w in near for w in ("default", "as installed", "while it", "at this step", "switches it on")):
                loose.append((f.name, m.group(0)))
    want(not loose, f"promises: nothing says without a condition that data never leaves ({loose[:4]})")
    # W-583: the drives are wiped unless the office needs something else, and a destroyed drive is paid for
    page.goto(base + "/pricing.html#ending")
    t = page.inner_text("#ending")
    want("wiped" in t and "Wiping is what we do unless you say otherwise" in t and "you pay for those drives" in t, "ending: wiped by default, other ways possible, destroyed drives are paid for")
    # W-584: the box is sent, not brought: no page says anything else
    came = [f.name for f in sorted(SITE.glob("*.html")) if f.name not in ("audit.html", "transparency.html") and "v38" not in f.name
            and re.search(r"owns, installs and maintains|We install it in your|installs it in your office|We install the appliance", f.read_text(encoding="utf-8"))]
    want(not came, f"arrival: no page says that we come and install it ({came[:3]})")
    # ENGINEERING
    ctx.close()


def outages(browser, base):
    """Outside services do not answer in any of these visits (every request that leaves is refused)."""
    ctx, page, out = visitor(browser, base, 390, 844)
    for p in ("/", "/solutions.html", "/for-physicians.html", "/contact.html", "/living-memorials/", "/videos.html", "/careers.html"):
        page.goto(base + p)
        want(page.locator("h1").first.is_visible(), f"{p} works while outside services do not answer")
    want(not page.errors, f"no script error while outside services do not answer {page.errors[:2]}")
    hosts = sorted({urlsplit(u).netloc for _, u, _ in out})
    query = [u for _, u, _ in out if re.search(r"(name|email|mrn|patient|dob)=", u, re.I)]
    want(not query, f"no address of another site carries a person's details {query[:2]}")
    ctx.close()
    ctx, page, out = visitor(browser, base, 390, 844)
    for p in ("/patients.html", "/patient-demo/"):
        page.goto(base + p)
        page.wait_for_timeout(600)
    print("   other sites asked from the patient pages:", sorted({urlsplit(u).netloc for _, u, _ in out}) or "none", "| from the other pages:", hosts)
    ctx.close()
    ctx, page, out = visitor(browser, base, 390, 844, js=False)
    for p, link in (("/", "/patients.html"), ("/patients.html", "/patient-demo/"), ("/for-physicians.html", "/contact.html")):
        page.goto(base + p)
        want(page.locator(f'main a[href*="{link}"]').first.is_visible(), f"{p} leads to {link} without scripts")
    ctx.close()


def main():
    links()
    offers()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
        for size in (("phone 390", 390, 844, 1), ("desktop", 1280, 800, 1)):
            try:
                journeys(b, base, *size)
            except Exception as e:                       # a visitor who gets stuck is a finding, not a crash
                trouble.append(f"{size[0]}: a visitor got stuck: {str(e)[:220]}")
        searches(b, base)
        patients(b, base)
        first_choice(b, base)
        menus(b, base)
        low_vision(b, base)
        read_aloud(b, base)
        light(b, base)
        rescue(b, base)
        decisions(b, base)
        terms(b, base)
        cost(b, base)
        writing(b, base)
        seller(b, base)
        engineering(b, base)
        outages(b, base)
        b.close()
    srv.shutdown()
    for t in trouble:
        print("NOT RIGHT  " + t)
    print(f"four journeys at 2 sizes, {len(SEARCHES)} searches, all links: {len(done)} points right, {len(trouble)} not")
    return 1 if trouble else 0


if __name__ == "__main__":
    sys.exit(main())
