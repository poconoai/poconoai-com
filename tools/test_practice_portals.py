#!/usr/bin/env python3
"""The five situations of session 17: no practice, a wrong address, an invitation in the address, a portal that is down, an
approved one. Made-up practices only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import practice_portals as p
GOOD = {"practice": "Harbor Street Practice (fictional)", "town": "Easton, PA", "url": "https://portal.harbor-street.example/sign-in", "state": "open"}
n = bad = 0
def ok(what, cond):
    global n, bad
    n += 1
    if not cond: bad += 1; print("NOT OK ", what)
page = "x" + p.A + p.B + "y"
ok("no practice: the page stays as it is", p.apply(page, []) == page and p.problems([]) == [])
html = p.apply(page, [GOOD])
ok("an approved practice: one link, to its own address, shown in words", p.problems([GOOD]) == [] and html.count("<a ") == 1 and 'href="https://portal.harbor-street.example/sign-in"' in html and "The address is portal.harbor-street.example." in html)
down = p.apply(page, [{**GOOD, "state": "paused"}])
ok("a portal that is down: no link, and whom to call", "<a " not in down and "Not working right now" in down and "call the practice" in down)
ok("back to none: nothing is left behind", p.apply(p.apply(html, [{**GOOD, "state": "paused"}]), []) == page)
for what, change in {
    "http": {"url": "http://portal.harbor-street.example/"}, "a query": {"url": "https://portal.harbor-street.example/?invite=AB12"},
    "a fragment": {"url": "https://portal.harbor-street.example/#t=secret"}, "a name and password": {"url": "https://pat:pw@portal.harbor-street.example/"},
    "an invitation in the path": {"url": "https://portal.harbor-street.example/enroll/AB12-CD34-EF56"}, "a chart number": {"url": "https://portal.harbor-street.example/p/pat_5242fadf4e7a9f90"},
    "a private address": {"url": "https://192.168.1.20/"}, "a local name": {"url": "https://node.local/"}, "one of our own sites": {"url": "https://demo.yourlivingecho.com/medical"},
    "a script": {"url": "javascript:alert(1)"}, "an unknown state": {"state": "soon"}, "an empty name": {"practice": " "}}.items():
    ok("refused: " + what, p.problems([{**GOOD, **change}]) != [])
ok("refused: an entry that says more than a patient may know", p.problems([{**GOOD, "approved_by": "Dr. X"}]) != [])
ok("refused: the same address twice", p.problems([GOOD, GOOD]) != [])
ok("a name is written as text, never as code", "<img" not in p.apply(page, [{**GOOD, "practice": "<img src=x>"}]))
print(f"{bad} of {n} broken" if bad else f"all {n} rules for a practice's portal link hold")
sys.exit(1 if bad else 0)
