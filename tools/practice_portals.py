#!/usr/bin/env python3
"""tools/practice_portals.py: which practices have a patient portal, on the patient guide (W-551, session 17 of the 2027 plan).

  practice_portals.py          is patients.html what data/practice-portals.json says, and is every entry safe? (1 = no)
  practice_portals.py --write  writes the list into patients.html

An entry says only what a patient may know:
  {"practice": "...", "town": "...", "url": "https://...", "state": "open" | "paused"}
It is added after the practice has signed its own go record (kept privately, never here). The address is the practice's
sign-in page and nothing else: no invitation, no code, no name, no question mark. An empty list, as today, leaves the guide
as it is: help, and the made-up example. "paused" keeps the practice on the page, without a link, and says to call."""
import json, re, sys
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent.parent
A, B = "<!-- PRACTICES -->", "<!-- /PRACTICES -->"
KEYS = {"practice", "town", "url", "state"}


def problems(rows):
    out = [] if isinstance(rows, list) else ["the file is not a list"]
    seen = set()
    for i, r in enumerate(rows if isinstance(rows, list) else []):
        at = f"entry {i + 1}: "
        if not isinstance(r, dict) or set(r) != KEYS or not all(isinstance(v, str) and v.strip() for v in r.values()):
            out.append(at + "needs practice, town, url and state, in words, and nothing else"); continue
        u = urlsplit(r["url"])
        host = (u.hostname or "").lower()
        if u.scheme != "https" or "." not in host: out.append(at + "the address must be https:// and a real host name")
        if u.username or u.password or u.query or u.fragment or "?" in r["url"] or "#" in r["url"]:
            out.append(at + "the address may not carry a name, a code or anything after ? or #")
        if re.fullmatch(r"[0-9.]+|.*(localhost|\.local|\.internal|\.lan)", host) or ":" in host: out.append(at + "a private address")
        if host == "poconoai.com" or host.endswith((".poconoai.com", "yourlivingecho.com")): out.append(at + "a site of Pocono AI is not a practice's portal")
        if len([p for p in u.path.split("/") if p]) > 3 or re.search(r"[A-Za-z0-9_-]{16,}|[A-Z0-9]{4}-[A-Z0-9]{4}", u.path):
            out.append(at + "the path looks like an invitation or a chart number")
        if r["state"] not in ("open", "paused"): out.append(at + "the state is open or paused")
        if host in seen: out.append(at + "the same address twice")
        seen.add(host)
    return out


def block(rows):
    if not rows: return A + B
    items = []
    for r in sorted(rows, key=lambda r: r["practice"].lower()):
        name = f"<strong>{escape(r['practice'])}</strong>, {escape(r['town'])}"
        host = escape(urlsplit(r["url"]).hostname)
        items.append(f'      <li><a href="{escape(r["url"])}" rel="noopener noreferrer">{name}</a><br>The address is {host}. Look for it at the top of your browser before you sign in.</li>'
                     if r["state"] == "open" else f"      <li>{name}<br><strong>Not working right now.</strong> Please call the practice.</li>")
    return (A + '\n    <h3 id="practices">Practices with a patient portal</h3>\n    <p>Choose your own practice. You need the sign-in that it gave you. If yours is not here, '
            'call it.</p>\n    <ul>\n' + "\n".join(items) + "\n    </ul>\n    " + B)


def apply(html, rows):
    i, j = html.index(A), html.index(B) + len(B)
    return html[:i] + block(rows) + html[j:]


def main():
    rows = json.loads((SITE / "data/practice-portals.json").read_text(encoding="utf-8"))
    bad = problems(rows)
    page = SITE / "patients.html"
    html = page.read_text(encoding="utf-8")
    if not bad and "--write" in sys.argv: page.write_text(apply(html, rows), encoding="utf-8")
    elif not bad and apply(html, rows) != html: bad.append("patients.html is not what the list says: run with --write")
    if rows and "No practice has opened a portal with us" in html: bad.append("the top of patients.html still says that no practice has a portal")
    for b in bad: print("  ", b)
    print(f"practice portals: {len(rows)} on the patient guide, {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
