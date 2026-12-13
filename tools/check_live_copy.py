#!/usr/bin/env python3
"""tools/check_live_copy.py — the visible-copy test the link counter could not be (v431, repair Phase 4).

v430 turned every link to the demonstrator into "coming soon", and `live_demo_switch.py status` counted zero live
links — while the homepage still said "Try it live on yourlivingecho.com" and three product pages still opened with
"Test … yourself." This reads what a visitor actually sees: each page's text with tags, comments, scripts and
styles removed, plus its title, meta descriptions and accessible names (aria-label, title, alt).

In "soon" mode (no live link to the demonstrator anywhere), a page fails when its visible text still invites the
reader to use the live demonstrator now. The audit and transparency logs are history and are not read.

    python3 tools/check_live_copy.py          exit 1 and the page, phrase and context of each problem
"""
import glob, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'https://demo.yourlivingecho.com'
HISTORY = {'audit.html', 'transparency.html'}
INVITES = [
    r'\btry it (?:live|now)\b(?!\s*\(coming soon\))',
    r'\btry (?:the|our) live\b',
    r'\bplay with (?:it|bill what you built|the demo)\b(?!\s*(?:\(coming soon\)|: coming soon))',
    r'\btest (?:medical|legal|dental) edition yourself\b',
    r'\bopens yourlivingecho\.com in a new tab\b',
    r'\b(?:open|visit) the (?:live )?demonstrator\b',
    # a sentence may hold a domain name (yourlivingecho.com): a dot before a letter does not end it
    r'\blive demonstrators?\b(?!(?:[^.]|\.(?=\w)){0,90}\bcoming soon\b)(?!(?:[^.]|\.(?=\w)){0,40}\bbeing set up\b)',
    r'\bsign in as a (?:fictional|demo)\b(?![^.]{0,60}\bcoming soon\b)',
]
PATTERN = re.compile('|'.join(f'(?:{p})' for p in INVITES), re.I)


def visible_text(page: str) -> str:
    page = re.sub(r'<!--.*?-->', ' ', page, flags=re.S)
    page = re.sub(r'<(script|style|noscript)\b.*?</\1>', ' ', page, flags=re.S | re.I)
    names = re.findall(r'\b(?:aria-label|title|alt|content)="([^"]*)"', page)
    text = re.sub(r'<[^>]+>', ' ', page)
    return ' '.join(html.unescape(' '.join([text, *names])).split())


def live_links() -> int:
    return sum(open(f, encoding='utf-8').read().count(f'href="{HOST}') for f in _pages())


def _pages():
    for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' not in f and os.path.basename(f) not in HISTORY:
            yield f


def problems() -> list[tuple[str, str]]:
    out = []
    for f in _pages():
        text = visible_text(open(f, encoding='utf-8').read())
        for m in PATTERN.finditer(text):
            out.append((os.path.relpath(f, ROOT), text[max(0, m.start() - 60):m.end() + 60]))
    return out


if __name__ == '__main__':
    if live_links():
        print(f'live mode ({live_links()} live links): nothing to check for "coming soon" wording')
        sys.exit(0)
    found = problems()
    for page, context in found:
        print(f'{page}: …{context}…')
    print(f'{len(found)} visible invitation(s) to a live demonstrator that is not live' if found
          else 'coming soon: no visible text invites a visitor to the live demonstrator')
    sys.exit(1 if found else 0)
