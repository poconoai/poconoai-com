#!/usr/bin/env python3
"""tools/live_demo_switch.py — turn the site's live-demo links into "coming soon" and back (v430, 2026-12-13).

    python3 tools/live_demo_switch.py soon     every link to demo.yourlivingecho.com becomes plain "coming soon" text
    python3 tools/live_demo_switch.py live     every one of them goes back exactly as it was
    python3 tools/live_demo_switch.py status   counts of live links and coming-soon labels

Why: the public demonstrator (demo.yourlivingecho.com) is not answering yet (Marc, 2026-12-13 03:58: mark the demos
coming soon, not live, until Micah's demo server is up). Nothing is lost: each replaced link is kept, byte for byte,
in an HTML comment right after its label (<!--sn-live-demo:BASE64-->), and `live` puts it back. The same holds for
the Dental page's sign-in instructions and the search index's demo entry.

v431 (repair Phase 4): more invitation phrases (TEXTS); the audit and transparency logs are never edited (HISTORY);
run tools/check_live_copy.py after either direction — it fails if visible text still contradicts the mode.

After either direction run `node tools/build-partials.js --check` (it must report Files updated: 0), then commit.
Flip back only once https://demo.yourlivingecho.com/healthz answers from outside.
"""
import base64, glob, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'https://demo.yourlivingecho.com'
LINK = re.compile(r'<a\b[^>]*\bhref="' + re.escape(HOST) + r'[^"]*"[^>]*>.*?</a>', re.S)
# the Dental page's "how to sign in" line beside its live button
HOWTO = re.compile(r'<span style="color:#aac4d8;font-size:0.92em;">On the sign-in page, press <strong>Select demonstration user</strong>.*?</span>', re.S)
# whole phrases that invite a visitor in, said as "coming soon" instead (old text kept in a comment before the new)
TEXTS = [
    ('Try it yourself, on made-up records', 'Live demos on made-up records: coming soon'),
    ('Open the real software and click anything. Every person, record and job on the demonstrator is fictional, so please '
     'don&rsquo;t type real patient, client or customer information there.',
     'The live demonstrator of the real software is being set up. When it opens, every person, record and job on it will '
     'be fictional. Until then, ask for a walkthrough.'),
    ('Try it now, as a fictional physician:', 'Coming soon, as a fictional physician:'),
    ('Try it now, as a fictional attorney:', 'Coming soon, as a fictional attorney:'),
    # v431 (repair Phase 4): invitations the v430 switch missed — the homepage's jump link and FAQ answer, and the
    # product pages' section headings and "it opens…" notes still invited readers to try it live.
    ('Try it live on yourlivingecho.com: Medical, Legal, Bill What You Built, Living Echo',
     'Live demos coming soon: Medical, Legal, Bill What You Built, Living Echo'),
    ('Try the <a href="#try-it-live">live demonstrators</a> on made-up records, then',
     'The <a href="#try-it-live">live demonstrators</a> on made-up records are coming soon; meanwhile, ask for a '
     'walkthrough or'),
    ('Play with Bill What You Built.', 'Bill What You Built demo: coming soon.'),
    ('Test Legal Edition yourself.', 'Legal Edition demo: coming soon.'),
    ('Test Medical Edition yourself.', 'Medical Edition demo: coming soon.'),
    ('It opens yourlivingecho.com in a new tab.', 'When it opens, it will be at yourlivingecho.com.'),
    ('Try it live &middot; public demonstrator &middot; yourlivingecho.com',
     'Coming soon &middot; public demonstrator &middot; yourlivingecho.com'),
    ('<a href="#try-it-live">Try it live</a>', '<a href="#try-it-live">Live demo: coming soon</a>'),
    ('Try the real software at yourlivingecho.com', 'The real software at yourlivingecho.com: coming soon'),
    ('The public demonstrator runs the actual Sentinel Node software on fictional records. Pick yours:',
     'The public demonstrator will run the actual Sentinel Node software on fictional records. It is being set up:'),
]
#: v431: pages whose text is the record of what the site said before (the audit and transparency logs): their
#: phrases are never rewritten (their menus' links still switch like every page's)
HISTORY = {'audit.html', 'transparency.html'}
TEXT_KEPT = re.compile(r'<!--sn-ldt:([A-Za-z0-9+/=]+):([A-Za-z0-9+/=]+)-->')
KEPT = re.compile(r'<span class="sn-demo-soon[^"]*"[^>]*>.*?</span><!--sn-live-demo:([A-Za-z0-9+/=]+)-->', re.S)
# search-index.js: the one entry whose url is the demonstrator
SEARCH_KEPT = re.compile(r'/\*sn-live-demo:([A-Za-z0-9+/=]+)\*/\s*\{.*?\n  \},?', re.S)

LABELS = {
    'Live demonstrator': 'Live demonstrator: coming soon',
    'Try it live': 'Live demo coming soon', 'Try it live (yourlivingecho.com)': 'Live demo coming soon',
    'All 12 demonstrators': 'Live demos coming soon', 'See all 12 demonstrators': 'Live demos coming soon',
    'All 12': 'All demos: coming soon',
    'Play with Bill What You Built': 'Bill What You Built demo: coming soon', 'Play with the demo': 'Demo coming soon',
    'Try Sentinel Dental live': 'Dental live demo: coming soon',
    'Visit Your Living Echo': 'Your Living Echo demo: coming soon',
    'Visit Your Living Echo at yourlivingecho.com': 'Your Living Echo demo: coming soon',
    'Physicians: Medical': 'Physicians: Medical (coming soon)', 'Attorneys: Legal': 'Attorneys: Legal (coming soon)',
    'Contractors: Bill What You Built': 'Contractors: Bill What You Built (coming soon)',
    'Families: Your Living Echo': 'Families: Your Living Echo (coming soon)',
    'play with it live on yourlivingecho.com': 'try it live (coming soon)',
    'the live Medical demo': 'the Medical demo', 'the live Legal demo': 'the Legal demo',
    'live demonstrator on yourlivingecho.com': 'live demonstrator (coming soon)',
}

def b64(s): return base64.b64encode(s.encode('utf-8')).decode('ascii')
def unb64(s): return base64.b64decode(s).decode('utf-8')

def visible(inner):
    t = re.sub(r'<span[^>]*position:absolute[^>]*>.*?</span>', '', inner, flags=re.S)
    t = html.unescape(re.sub(r'<[^>]+>', '', t)).replace('↗', '')
    return ' '.join(t.split())

def label_for(text):
    if text in LABELS: return LABELS[text]
    m = re.search(r'(Medical|Legal|Dental)', text)
    return f'{m.group(1)} demo (coming soon)' if m else 'Live demo coming soon'

def soon_link(m):
    a = m.group(0)
    inner = re.search(r'>(.*)</a>$', a, re.S).group(1)
    cls = re.search(r'\bclass="([^"]*)"', a.split('>', 1)[0]); sty = re.search(r'\bstyle="([^"]*)"', a.split('>', 1)[0])
    style = ((sty.group(1).rstrip(';') + ';') if sty else '') + 'cursor:default;'
    if (cls and 'btn' in cls.group(1)) or (sty and 'padding' in sty.group(1) and 'border-radius' in sty.group(1)):
        style += 'background:transparent;border:1px dashed rgba(201,214,224,0.45);color:#c9d6e0;box-shadow:none;'
    else:
        style += 'opacity:0.85;text-decoration:none;'
    return (f'<span class="sn-demo-soon{(" " + cls.group(1)) if cls else ""}" style="{html.escape(style, quote=True)}" '
            f'title="The live demonstrator is being set up">{html.escape(label_for(visible(inner)), quote=False)}</span>'
            f'<!--sn-live-demo:{b64(a)}-->')

def soon_howto(m):
    return ('<span class="sn-demo-soon" style="color:#aac4d8;font-size:0.92em;">The live demonstrator is being set up. '
            'Until it opens, ask for a walkthrough on the fictional practice.</span>'
            f'<!--sn-live-demo:{b64(m.group(0))}-->')

def write_status(mode):
    """v431: the deploy-controlled signal live-demo.js reads before offering the demo (never a guess from a fetch)."""
    import json
    with open(os.path.join(ROOT, 'demo-status.json'), 'w', encoding='utf-8') as fh:
        json.dump({'mode': mode, 'set_by': 'tools/live_demo_switch.py',
                   'meaning': 'live: the demo links are on and live-demo.js may open the demonstrator once its /readyz '
                              'answers ready; soon: the demonstrator is not offered'}, fh, indent=1)
        fh.write('\n')

def pages():
    for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' not in f: yield f

def soon():
    files = links = 0
    for f in pages():
        s = open(f, encoding='utf-8').read()
        n = len(LINK.findall(s)) + len(HOWTO.findall(s))
        for old, new in ([] if os.path.basename(f) in HISTORY else TEXTS):   # v431: the logs' words stay theirs
            if old in s: n += s.count(old); s = s.replace(old, f'<!--sn-ldt:{b64(old)}:{b64(new)}-->{new}')
        if not n: continue
        s = LINK.sub(soon_link, s); s = HOWTO.sub(soon_howto, s)
        open(f, 'w', encoding='utf-8').write(s); files += 1; links += n
    p = os.path.join(ROOT, 'search-index.js'); s = open(p, encoding='utf-8').read()
    m = re.search(r'  \{\n    "url": "' + re.escape(HOST) + r'[^"]*",.*?\n  \},?', s, re.S)
    if m:
        new = ('/*sn-live-demo:' + b64(m.group(0)) + '*/\n  {\n    "url": "contact.html#pilot",\n'
               '    "title": "Live demo: coming soon (ask for a walkthrough)",\n'
               '    "desc": "The live demonstrator of the real Sentinel Node software, on fictional records, is being set up. Until it opens, ask for a walkthrough or a pilot conversation.",\n'
               '    "headings": ["Live demo coming soon"],\n'
               '    "keywords": ["demo", "live demo", "demonstrator", "try it", "trial", "walkthrough", "yourlivingecho"]\n  }'
               + (',' if m.group(0).endswith(',') else ''))
        s = s[:m.start()] + new + s[m.end():]; open(p, 'w', encoding='utf-8').write(s); links += 1
    print(f'coming soon: {links} links and notes in {files} pages and the search index')
    write_status('soon')

def live():
    files = n = 0
    for f in list(pages()):
        s = open(f, encoding='utf-8').read()
        k = len(KEPT.findall(s)) + len(TEXT_KEPT.findall(s))
        if not k: continue
        s = KEPT.sub(lambda m: unb64(m.group(1)), s)
        while True:
            m = TEXT_KEPT.search(s)
            if not m: break
            new = unb64(m.group(2)); assert s[m.end():m.end() + len(new)] == new, (f, new[:40])
            s = s[:m.start()] + unb64(m.group(1)) + s[m.end() + len(new):]
        open(f, 'w', encoding='utf-8').write(s); files += 1; n += k
    p = os.path.join(ROOT, 'search-index.js'); s = open(p, encoding='utf-8').read()
    m = SEARCH_KEPT.search(s)
    if m: s = s[:m.start()] + unb64(m.group(1)) + s[m.end():]; open(p, 'w', encoding='utf-8').write(s); n += 1
    print(f'live again: {n} links and notes restored in {files} pages and the search index')
    write_status('live')

def status():
    live_n = soon_n = 0
    for f in pages():
        s = open(f, encoding='utf-8').read(); live_n += len(LINK.findall(s)); soon_n += len(KEPT.findall(s))
    print(f'live links to {HOST}: {live_n}; coming-soon labels: {soon_n}')

if __name__ == '__main__':
    {'soon': soon, 'live': live, 'status': status}.get((sys.argv[1:] or ['status'])[0], status)()
