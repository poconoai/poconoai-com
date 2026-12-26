"""Every product once, with the kind of people it is for. The menus and the products page are written from this list, so that a new product
lands with its own kind and no menu grows past the screen (seen on 26 December 2026: 35 products stood in one column, 1,212 pixels high on a screen of 768).
regroup(V) is run at the end of every website release from W-470 on, in the root of this repository; it writes only products of version V or earlier.
A new product: add its row here with the number of its version, put its card on solutions.html, and run: python3 -c "import sys; sys.path.insert(0, 'tools'); import product_groups; product_groups.regroup(999)" """
import re, pathlib
# id on solutions.html, address, name in the menu, words beside it, name on the phone, since
R = [('medical', '/for-physicians.html', 'Medical Edition', 'physicians', 'Medical Edition', 0),
     ('for-therapists', '/for-therapists.html', 'Therapists Edition', 'notes, plans', 'Therapists Edition', 467),
     (None, '/for-dentists.html', 'Sentinel Dental', 'dentists', 'Sentinel Dental', 0),
     ('dentistry', None, None, None, None, 0),
     ('pharmacy', '/for-pharmacies.html', 'Pharmacy Edition', 'pharmacies', 'Pharmacy Edition', 0),
     ('drug-research', '/drug-research.html', 'Drug Research', 'prescribers', 'Drug Research', 0),
     ('drug-cabinet', '/drug-cabinet.html', 'Drug Cabinet', 'counts, refrigerators', 'Drug Cabinet', 0),
     ('veterinary', '/for-veterinarians.html', 'Veterinary Edition', 'animal clinics', 'Veterinary Edition', 0),
     ('legal', '/for-attorneys.html', 'Legal Edition', 'attorneys', 'Legal Edition', 0),
     ('rule-research', '/rule-research.html', 'Rule Research', 'regulations', 'Rule Research', 0),
     ('engineering', '/engineering-drafting/', 'Drafting &amp; Engineering', '', 'Drafting &amp; Engineering', 0)]
O = [('oil-gas', '/oil-gas.html', 'Oil &amp; Gas Industrial Edition', '', 'Oil &amp; Gas Industrial Edition', 0)]
B = [('bill-what-you-built', '/for-contractors.html', 'Bill What You Built', 'unbilled work', 'Bill What You Built', 0),
     ('contractors-edition', '/contractors-edition.html', 'Contractors Edition', 'extras, signed', 'Contractors Edition', 472),
     ('bids', '/bids.html', 'Bids', 'all they ask for', 'Bids', 469),
     ('tax-firm', '/for-tax-firms.html', 'Tax Firm Edition', 'preparers', 'Tax Firm Edition', 0),
     ('funeral-homes', '/funeral-homes.html', 'Funeral Homes', 'price lists', 'Funeral Homes', 473),
     ('bail-pi', '/bail-pi.html', 'Bail &amp; PI Desk', 'bonds, cases', 'Bail &amp; PI Desk', 0)]
A = [('first-hour', '/first-hour.html', 'First Hour', 'what your files say', 'First Hour', 0),
     ('meeting-room', '/meeting-room.html', 'Meeting Room', 'who does what', 'Meeting Room', 0),
     ('front-desk', '/front-desk.html', 'Front Desk', 'missed calls', 'Front Desk', 0),
     ('renewals', '/renewals.html', 'Renewals', 'last day to say no', 'Renewals', 0),
     ('staff-training', '/staff-training.html', 'Staff Training', 'your own rules', 'Staff Training', 471),
     ('work-safety', '/work-safety.html', 'Safety', 'OSHA&rsquo;s log', 'Safety', 470),
     ('security-plan', '/security-plan.html', 'Security Plan', 'in writing', 'Security Plan', 0),
     ('enterprise', '/enterprise.html', 'Enterprise', 'team workspace', 'Enterprise team workspace', 0),
     ('large-rooms', '/large-rooms.html', 'Large Rooms', 'calls for up to 50', 'Large Rooms', 476),
     ('estate-continuity', '/living-memorials/enterprise-estate-continuity.html', 'Estate Continuity', '', 'Estate Continuity', 0),
     ('founder-node', '/founder-node.html', 'Founder Mode', 'Founder Node', 'Founder Mode (Founder Node)', 0)]
H = [('home-node', '/sentinel-home/', 'Home Node', 'Home Mode', 'Home Node (Home Mode)', 0),
     (None, '/rehability/', 'Memory Helper &amp; Rehability', '', 'Memory Helper &amp; Rehability', 0),
     ('home-control', '/home-control.html', 'Home Control', 'doors, lights', 'Home Control', 474),
     ('live-translation', '/live-translation.html', 'Live Translation', '', 'Live Translation', 475),
     ('tax-return', '/tax-return.html', 'Tax Return', 'your own 1040', 'Tax Return', 0),
     ('daylight', '/daylight.html', 'Daylight', '', 'Daylight', 0),
     ('living-echo', '/living-memorials/', 'Your Living Echo', '', 'Your Living Echo', 0),
     ('veteran-node', '/veteran-node/', 'Veteran Node', '', 'Veteran Node', 0)]
GROUPS = [('regulated', 'For regulated practices', 'Regulated practices', 'Drafts with the source behind every point, approved by the licensed professional before anything leaves the draft stage.', R),
          ('billing', 'For businesses that bill for their work', 'Trades and firms', 'What was agreed, what was done, what goes on the bill, and what a customer or a rule asks for.', B),
          ('office', 'For any office', 'Any office', 'Meetings, telephone, contracts, training, safety, and a plan for a bad day.', A),
          ('industry', 'For pipeline, plant and refinery operators', 'Oil and gas', 'Decision support and training for engineering review. It has no connection to equipment and no authority over it.', O),
          ('people', 'For people and households', 'At home', 'Private tools for daily life, memory and legacy, on a box in the home.', H)]

SHORT = {k: s for k, _h, s, _p, _r in GROUPS}
def _open(rows, v): return [r for r in rows if r[5] <= v]

def _menu(v, old):
    start = re.search(r'      <p class="nav-dd-section">Start here</p>\n.*?(?=\n    </div>)', old, re.S)[0]; feature = re.search(r'  <a href="/solutions\.html#products" class="nav-mega-feature">[^\n]*\n', old)[0]
    d = {k: (h, rows) for k, h, _s, _p, rows in GROUPS}
    def block(k):
        h, rows = d[k]; h = SHORT[k]
        return f'      <p class="nav-dd-section">{h}</p>\n' + ''.join(f'      <a href="{u}">{n}{f" <small>{w}</small>" if w else ""}</a>\n' for _i, u, n, w, _m, _s in _open(rows, v) if u)
    cols = (block('regulated'), block('billing') + block('industry'), block('office'), block('people') + start + '\n')
    return '<div class="nav-dropdown nav-mega" id="menu-products" data-cols="4" aria-label="Products">\n' + feature + '  <div class="nav-mega-inner">\n' + ''.join('    <div class="nav-mega-col">\n' + c + '    </div>\n' for c in cols) + '  </div>\n</div>\n'

def _phone(v, old):
    head = re.match(r'<div class="mob-static-links" aria-label="Products">\n    <p [^\n]*\n    <a href="/solutions\.html#products"[^\n]*\n', old)[0]; out = head
    for _k, _h, short, _p, rows in GROUPS:
        L = [r for r in _open(rows, v) if r[1]]
        out += f'    <details class="mob-group"><summary>{short} <span>{sum(1 for r in _open(rows, v) if r[0])}</span></summary>\n' + ''.join(f'    <a href="{u}">{m}</a>\n' for _i, u, _n, _w, m, _s in L) + '    </details>\n'
    return out + '  </div>'

def _foot(v):
    P = '        <p style="margin:0 0 {0};font-size:0.72em;font-weight:700;text-transform:uppercase;letter-spacing:0.14em;color:rgba(255,255,255,0.66);">{1}</p>\n'
    out = '      <div class="foot-products"><!-- FOOT-PRODUCTS -->\n' + P.format('10px', 'Products') + '        <a href="/solutions.html#products" style="color:#00c2a8;text-decoration:none;font-weight:600;">All {N} Products</a>\n        <div class="foot-groups">\n'
    kinds = [('regulated', 'Regulated practices', R), ('office', 'Any office', A), ('billing', 'Trades, firms, industry', B + O), ('people', 'At home', H)]
    for k, s, rows in kinds:
        out += '         <div>\n          <p><a href="/solutions.html#products-' + k + '">' + s + '</a></p>\n' + ''.join(f'          <a href="{u}" style="color:#8899aa;text-decoration:none;">{m}</a>\n' for _i, u, _n, _w, m, _s in _open(rows, v) if u) + '         </div>\n'
    return out + '        </div>\n      <!-- /FOOT-PRODUCTS --></div>\n'

def _page(v, t):
    cards = dict((m[1], m[0]) for m in re.finditer(r'      <article class="pl-card" id="p-([a-z0-9-]+)">.*?      </article>\n', t, re.S)); left = set(cards)
    a = t.index('  <div class="pl-dir-group" id="products-'); z = t.index('  <p class="pl-muted" style="margin-top:22px;"><strong>What the labels mean.')
    n = {}; body = ''
    for k, h, short, p, rows in GROUPS:
        ids = [r[0] for r in rows if r[0] in cards]; left -= set(ids); n[k] = (short, len(ids))
        body += f'  <div class="pl-dir-group" id="products-{k}">\n    <h3>{h}</h3>\n    <p>{p}</p>\n    <div class="pl-grid">\n' + ''.join(cards[i] for i in ids) + '    </div>\n  </div>\n'
    assert not left, left
    jump = '  <p class="pl-jump" aria-label="Kinds of products">' + ''.join(f'<a href="#products-{k}">{s} <span>{c}</span></a>' for k, (s, c) in n.items()) + '</p>\n'
    t = t[:a] + body + t[z:]; t = re.sub(r'  <p class="pl-jump".*?</p>\n', '', t); a = t.index('  <div class="pl-dir-group" id="products-'); return t[:a] + jump + t[a:], sum(c for _s, c in n.values())

CSS = '''
/* W-470 (2026-12-26): the products by the kind of people they are for: four columns that fit the screen, and folded groups on the phone (written by groups.py) */
.nav-mega[data-cols="4"] .nav-mega-inner { grid-template-columns: repeat(4, minmax(0, 252px)); }
#menu-products { max-height: calc(100vh - 116px); overflow-y: auto; }
.nav-mega a small { font-size: 0.86em; font-weight: 400; color: inherit; opacity: 0.65; overflow: hidden; text-overflow: ellipsis; }
.nav-mega .sn-demo-soon { padding: 7px 10px; font-size: 0.82em; }
.nav-mega .nav-dd-section { margin-left: 10px; color: rgba(255,255,255,0.55); }
.mob-group > summary { list-style: none; cursor: pointer; display: flex; align-items: center; justify-content: space-between; min-height: 48px; padding: 0 22px; font-weight: 700; border-top: 1px solid rgba(128,128,128,0.18); }
.mob-group > summary::-webkit-details-marker { display: none; }
.mob-group > summary span { font-weight: 500; font-size: 0.85em; opacity: 0.65; }
.mob-group > summary span::after { content: " \\25BE"; }
.mob-group[open] > summary span::after { content: " \\25B4"; }
.mob-group > summary:focus-visible { outline: 2px solid var(--teal, #00c2a8); outline-offset: -2px; }
.mob-group a { padding-left: 34px !important; }
.pl-jump { display: flex; flex-wrap: wrap; gap: 10px; margin: 18px 0 26px; }
.pl-jump a { display: inline-flex; gap: 8px; align-items: center; min-height: 44px; padding: 0 16px; border: 1px solid rgba(0,194,168,0.4); border-radius: 999px; color: #e6edf3; text-decoration: none; font-weight: 600; font-size: 0.92em; }
.pl-jump a span { color: #00c2a8; }
.pl-jump a:hover { background: rgba(0,194,168,0.12); }
.pl-dir-group { scroll-margin-top: 110px; }
.foot-products { grid-column: 1 / -1; padding-bottom: 26px; border-bottom: 1px solid rgba(255,255,255,0.07); }
.foot-groups { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 20px 32px; margin-top: 14px; }
.foot-groups > div { display: flex; flex-direction: column; gap: 6px; }
.foot-groups p { margin: 0 0 2px; }
.foot-groups p a { font-weight: 700 !important; text-decoration: none; }
'''

def ask(v):
    """A person who presses "Request a walkthrough" at a preview lands on the form with that product chosen, and the mail names it (W-471)."""
    p = pathlib.Path('solutions.html'); t = p.read_text(encoding='utf-8'); L = []
    def one(m):
        c, i = m[0], m[1]
        if 'pl-stage--preview' not in c or i == 'oil-gas': return c
        L.append((i, re.search(r'<h4>(.*?)</h4>', c)[1])); return re.sub(r'/contact\.html(?:\?topic=[a-z-]+)?#pilot', f'/contact.html?topic={i}#pilot', c)
    s = re.sub(r'      <article class="pl-card" id="p-([a-z0-9-]+)">.*?      </article>\n', one, t, flags=re.S)
    if s != t: p.write_text(s, encoding='utf-8')
    p = pathlib.Path('contact.html'); t = p.read_text(encoding='utf-8'); t = re.sub(r'              <!-- PREVIEWS -->.*?<!-- /PREVIEWS -->\n', '', t, flags=re.S)
    at = '              <option value="home">'; assert t.count(at) == 1
    t = t.replace(at, '              <!-- PREVIEWS --><optgroup label="A product marked Preview">\n' + ''.join(f'              <option value="{i}">{n} (preview)</option>\n' for i, n in L) + '              </optgroup><!-- /PREVIEWS -->\n' + at); p.write_text(t, encoding='utf-8')
    ids = {i for i, _n in L}; q = 0
    for _k, _h, _s, _p, rows in GROUPS:
        for i, u, *_ in rows:
            i = 'dentistry' if u == '/for-dentists.html' else i; f = pathlib.Path(u.lstrip('/')) if u and u.endswith('.html') else None
            if i in ids and f and f.exists():
                a = f.read_text(encoding='utf-8'); b = re.sub(r'(er-btn--primary" href=")contact\.html(?:\?topic=[a-z-]+#pilot)?(">Contact us)', rf'\g<1>contact.html?topic={i}#pilot\2', a); q += '?topic=' + i in b
                if a != b: f.write_text(b, encoding='utf-8')
    print('previews on the form', len(L), 'pages that name theirs', q)

def home(v):
    """The home page names every product by its kind, not only the first ones (W-472)."""
    s = pathlib.Path('solutions.html').read_text(encoding='utf-8'); stage = {m[1]: re.search(r'<span class="pl-stage pl-stage--[a-z]+">[^<]+</span>', m[0])[0] for m in re.finditer(r'<article class="pl-card" id="p-([a-z0-9-]+)">.*?</article>', s, re.S)}
    p = pathlib.Path('index.html'); t = p.read_text(encoding='utf-8'); skip = {'medical', 'legal', 'bill-what-you-built'}; out = ''
    for h, rows in (('Regulated practices', R), ('Any office', A), ('Trades, firms and industry', B + O), ('At home', H)):
        out += f'      <div class="pl-panel"><h3>{h}</h3><ul style="list-style:none;padding:0;">' + ''.join(f'<li><a href="{u}" style="color:var(--teal);text-decoration:none;">{m}</a> {stage[i]}</li>' for i, u, _n, _w, m, _s in _open(rows, v) if i and u and i not in skip) + '</ul></div>\n'
    a = '    <div class="pl-grid" style="margin-top:16px;">\n      <div class="pl-panel"><h3>'; assert t.count(a) == 1; i = t.index(a); j = t.index('    </div>\n    <p style="text-align:center;margin:22px 0 0;"><a class="cta-button" href="/solutions.html#products">', i)
    t = t[:i] + '    <div class="pl-grid" style="margin-top:16px;">\n' + out + t[j:]
    L = lambda u, n, c='#d0dde6;font-weight:600': f'        <a href="{u}" style="color:{c};margin:0 8px;white-space:nowrap;">{n}</a>'
    i = t.index('Go straight to:</span>\n') + len('Go straight to:</span>\n'); j = t.index('</p>', i); n = re.search(r'All \d+ products', t[i:j])[0]
    quick = [L('/for-physicians.html', 'Medical'), L('/for-dentists.html', 'Dental'), L('/for-attorneys.html', 'Legal'), L('/for-contractors.html', 'Contractors &middot; Bill What You Built', '#00c2a8;font-weight:700'), L('/oil-gas.html', 'Oil&nbsp;and&nbsp;gas'), L('/solutions.html#products-billing', 'Trades&nbsp;and&nbsp;firms'), L('/solutions.html#products-office', 'Any&nbsp;office'), L('/solutions.html#products-people', 'At&nbsp;home'), L('/solutions.html#products', n + ' &rarr;')]
    p.write_text(t[:i] + '&middot;\n'.join(quick) + t[j:], encoding='utf-8'); print('home page names', out.count('<li>') + 4)

def regroup(v):
    m = [0, 0, 0, 0]
    for p in sorted(pathlib.Path('.').rglob('*.html')):
        s = t = p.read_text(encoding='utf-8')
        t, q = re.subn(r'<div class="nav-dropdown nav-mega" id="menu-products".*?\n</div>\n', lambda g: _menu(v, g[0]), t, count=1, flags=re.S); m[0] += q
        t, q = re.subn(r'(<div class="nav-dropdown" id="menu-more"[^\n]*\n  <p class="nav-dd-section">Products</p>\n  <a href="/solutions\.html#products"[^\n]*\n).*?(?=  <p class="nav-dd-section">Capabilities)', r'\1', t, count=1, flags=re.S); m[1] += q
        t, q = re.subn(r'<div class="mob-static-links" aria-label="Products">.*?\n  </div>', lambda g: _phone(v, g[0]), t, count=1, flags=re.S); m[2] += q
        old = re.search(r'All (\d+) Products</a>', t)
        if old:
            new = _foot(v).replace('{N}', old[1])
            t, q = re.subn(r'      <div class="foot-products"><!-- FOOT-PRODUCTS -->.*?<!-- /FOOT-PRODUCTS --></div>\n|      <div>\n        <p style="[^"\n]*">Products</p>\n        <div style="display:flex;flex-direction:column;gap:6px;">\n          <a href="/solutions\.html#products"[^\n]*\n.*?\n        </div>\n      </div>\n', lambda g: new, t, count=1, flags=re.S); m[3] += q
        if p.name == 'solutions.html' and p.parent == pathlib.Path('.'): t, n = _page(v, t)
        if t != s: p.write_text(t, encoding='utf-8')
    c = pathlib.Path('nav-v2026.css'); s = c.read_text(encoding='utf-8')
    if 'written by groups.py' not in s: c.write_text(s.rstrip('\n') + '\n' + CSS, encoding='utf-8')
    if v >= 471: ask(v)
    if v >= 472: home(v)
    pathlib.Path('tools/product_groups.py').write_text(pathlib.Path(__file__).read_text(encoding='utf-8'), encoding='utf-8')
    print('grouped: menus', m, 'cards', n); return n
