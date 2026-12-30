#!/usr/bin/env python3
"""tools/whole_site.py [--write]: one look at the whole website, before every push.

It goes through every page and checks that
  1. every whole page carries this version's stamp,
  2. every public page can be found with the search bar, and nothing in the list is gone,
  3. every page has the search bar (the games do not: there the keyboard belongs to the game),
  4. every public page is in sitemap.xml, and nothing else,
  5. every public page is on the page sitemap.html, and the number in its heading is right,
  6. every link inside the site leads to something that exists, down to the part of a page,
  7. no page's description breaks off in the middle of a sentence,
  8. no sign is written twice, and no page loads a font or a script from another website.
It ends with 1 when something is not right. With --write it first adds what is missing to the search list and corrects the numbers and days.
A page is public when it is a whole page, does not send the reader on, does not ask search engines to stay away, and is its own canonical address."""
import html
import json
import posixpath
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
BASE = "https://poconoai.com/"
WRITE = "--write" in sys.argv
STAMP = re.compile(r"<!-- v(\d+) (\d{4}-\d\d-\d\d) \S+-full-site-stamp -->")
NO_SEARCH = ("patient-demo/", "games/", "assets/games/", "homestead.html", "local-ai-empire-v2.html", "404.html")           # the keyboard belongs to the game; the page for a wrong address has its own links


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def address(p):
    return p[:-len("index.html")] if p == "index.html" or p.endswith("/index.html") else p


def tag(t, pattern):
    m = re.search(pattern, t, re.I | re.S)
    return next((g for g in m.groups() if g is not None), "") if m else ""


def read(p):
    t = (SITE / p).read_text(encoding="utf-8")
    body = re.sub(r"(?is)<(script|style|nav|footer|header|template)\b[^>]*>.*?</\1>", " ", t)
    head = t[:t.lower().find("</head>")] if "</head>" in t.lower() else t[:9000]
    metas = {clean(tag(m, r'name=["\']([^"\']+)')).lower(): clean(tag(m, r'content="([^"]*)"|content=\'([^\']*)\'')) for m in re.findall(r"(?is)<meta\b[^>]*>", head)}
    return {"page": p, "url": address(p), "whole": "<html" in t.lower() and not p.startswith("partials/"), "text": t,
            "title": clean(tag(head, r"<title[^>]*>(.*?)</title>")), "desc": metas.get("description", ""),
            "heads": list(dict.fromkeys(h for h in (clean(z) for z in re.findall(r"(?is)<h[12]\b[^>]*>(.*?)</h[12]>", body)) if h)),
            "onward": bool(re.search(r'(?i)http-equiv=["\']refresh', head)), "away": "noindex" in metas.get("robots", "").lower(),
            "canon": re.sub(r"^https?://(?:www\.)?poconoai\.com/?", "", tag(head, r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)|<link[^>]+href=["\']([^"\']+)["\'][^>]*rel=["\']canonical'))}


files = {p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file() and ".git" not in p.relative_to(SITE).parts}
everything = [read(p) for p in sorted(files) if p.endswith(".html")]
whole = [r for r in everything if r["whole"]]
public = [r for r in whole if not r["onward"] and not r["away"] and r["page"] != "404.html" and address(r["canon"] or r["page"]) == r["url"]]
urls = {r["url"] for r in public} | {r["page"] for r in public}
version, day = STAMP.search((SITE / "index.html").read_text(encoding="utf-8")).groups()
trouble = []

# 1. the stamp
trouble += [f"no stamp v{version}: {r['page']}" for r in whole if version not in {v for v, _d in STAMP.findall(r["text"])}]

# 2. the search bar's list
index = SITE / "search-index.js"
s = index.read_text(encoding="utf-8")
known = [address(u.split("#")[0].lstrip("/")) for u in re.findall(r'"url":\s*"([^"]+)"', s)]
absent = [r for r in public if r["url"] not in known]
if absent and WRITE:
    new = []
    for r in absent:
        words = [w for w in re.split(r"[/\-._]", r["url"]) if len(w) > 2 and w not in ("html", "index", "projects", "documentation", "hub")]
        entry = {"url": r["url"] or "index.html", "title": r["title"], "desc": r["desc"], "headings": r["heads"][:8], "keywords": [" ".join(words)] if words else []}
        new.append("\n".join("  " + z for z in json.dumps(entry, ensure_ascii=False, indent=2).split("\n")))
    end = s.rindex("\n];")
    s = s[:end].rstrip().rstrip(",") + ",\n" + ",\n".join(new) + "\n];\n"
    known += [r["url"] for r in absent]
    absent = []
trouble += [f"not in the search bar: {r['page']}" for r in absent]
trouble += [f"in the search bar, but not there: {u}" for u in sorted(set(known)) if not re.match(r"https?:", u) and u not in files and (u + "index.html") not in files]
if WRITE:
    s = re.sub(r"Search Index v\d+ \| .*?\n", f"Search Index v{version} | {len(known)} entries. Every public page is in it; tools/whole_site.py checks that before every push.\n", s, count=1)
    index.write_text(s, encoding="utf-8")

# 3. the search bar itself
trouble += [f"no search bar: {r['page']}" for r in whole if not r["onward"] and not r["page"].startswith(NO_SEARCH) and ("/search.js" not in r["text"] or "data-search-open" not in r["text"])]

# 4. sitemap.xml
x = (SITE / "sitemap.xml").read_text(encoding="utf-8")
there = [re.sub(r"^https?://(?:www\.)?poconoai\.com/?", "", u.strip()) for u in re.findall(r"<loc>([^<]+)", x)]
trouble += [f"not in sitemap.xml: {r['page']}" for r in public if r["url"] not in there and r["page"] not in there]
trouble += [f"in sitemap.xml, but not a public page: {u}" for u in there if u not in urls]
trouble += [f"twice in sitemap.xml: {u}" for u in sorted(set(there)) if there.count(u) > 1]

# 5. sitemap.html
page = SITE / "sitemap.html"
m = page.read_text(encoding="utf-8")
list_ = m[m.index("<!-- SITEMAP:GENERATED START -->"):m.index("<!-- SITEMAP:GENERATED END -->")]
shown = [address(h.lstrip("./")) for h in re.findall(r'<li><a href="([^"#?:]+)(?:#[^"]*)?"', list_)]
trouble += [f"not on the sitemap page: {r['page']}" for r in public if r["url"] not in shown]
trouble += [f"on the sitemap page, but not there: {u}" for u in shown if u not in files and (u + "index.html") not in files]
trouble += [f"twice on the sitemap page: {u or 'index.html'}" for u in sorted(set(shown)) if shown.count(u) > 1]
if WRITE:
    m = re.sub(r"Every page on poconoai\.com — \d+ entries", f"Every page on poconoai.com — {len(shown)} entries", m)
    page.write_text(m, encoding="utf-8")
if f"— {len(shown)} entries" not in m:
    trouble.append(f"the sitemap page's heading has the wrong number; the list has {len(shown)}")

# 6. links inside the site
ids = {r["page"]: set(re.findall(r'\b(?:id|name)=["\']([^"\']+)', r["text"])) for r in everything}
opens_itself = {r["page"] for r in everything if "location.hash" in r["text"]}             # a page whose own script opens the part, such as the practice in the installation simulator
seen = set()
for r in whole:
    t = re.sub(r"(?is)<!--.*?-->|<script\b[^>]*>.*?</script>", " ", r["text"])
    for h in re.findall(r"""(?is)<(?:a|area|link|img|source|video|audio|iframe|script|track)\b[^>]*?\s(?:href|src|poster)=["']([^"']+)""", t):
        h = html.unescape(h).strip().replace(BASE, "/")
        if re.match(r"(?i)[a-z][a-z0-9+.\-]*:|//", h) or "${" in h or "{{" in h:
            continue
        way, _, part = h.partition("#")
        way = way.split("?")[0]
        to = r["page"] if not way else posixpath.normpath(way.lstrip("/") if way.startswith("/") else posixpath.join(posixpath.dirname(r["page"]), way))
        to = "index.html" if to in (".", "") else to
        if to not in files and to + "/index.html" in files:
            to += "/index.html"
        if to not in files:
            seen.add((h, "leads nowhere", r["page"]))
        elif part and to.endswith(".html") and part not in ids.get(to, set()) and part != "top" and to not in opens_itself:
            seen.add((h, "that part of the page is not there", r["page"]))

# 7. a description that breaks off in the middle of a sentence
trouble += [f"the description breaks off: {r['page']}" for r in whole if not r["onward"] and re.search(r"(…|\.\.\.)$", r["desc"])]

# 8. signs written twice, and fonts or scripts from another website
for p in sorted(SITE.rglob("*.html")):
    r = p.relative_to(SITE).as_posix()
    if ".git" in p.parts or r in ("audit.html", "transparency.html"): continue
    t = p.read_text(encoding="utf-8")
    if re.search(r"&amp;(rsquo|lsquo|mdash|ndash|amp|ldquo|rdquo|middot|nbsp);", t): trouble.append(f"a sign is written twice (&amp;rsquo;): {r}")
    if re.search(r"""(?:<script[^>]+src=|<link[^>]+rel=["']?stylesheet[^>]+href=|@import url\()["']https?://(?!poconoai\.com)""", t) or "fonts.googleapis.com" in t: trouble.append(f"loads a font or a script from another website: {r}")

by = {}
for h, why, p in sorted(seen):
    by.setdefault((h, why), []).append(p)
trouble += [f"link {h}: {why} ({len(p)} page{'s' * (len(p) > 1)}, first {p[0]})" for (h, why), p in sorted(by.items())]

print(f"version {version}: {len(whole)} whole pages, {len(public)} of them public; {len(set(known))} addresses in the search bar, {len(there)} in sitemap.xml, {len(shown)} on the sitemap page; {len(trouble)} to repair")
for z in trouble:
    print("  ", z)
sys.exit(1 if trouble else 0)
