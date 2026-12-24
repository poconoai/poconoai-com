#!/usr/bin/env python3
"""tools/check_product_parity.py — the website says what the product catalog says (v431, repair Phase 4).

    python3 tools/check_product_parity.py     exit 1, with each discrepancy, when the site and the catalog disagree

The authority is the application's product catalog (Pocono-AI sn/config/products/catalog.yaml), exported as the small
public manifest data/product-manifest.json by sn/tools/public_product_manifest.py (only public facts: id, name, stage,
the stage's word, whether a paid pilot is offered, Dental inside Medical, the demo's mode). Regenerate it there and
copy it here; never edit it by hand to make this pass.

Checked:
  * solutions.html has one card per catalog product, and each card's stage chip is the catalog's word (Working,
    Pilot, Beta, Preview). A paid-pilot offer is shown as its own chip ("Paid pilot offered") beside a product's
    stage when the product is not itself at the Pilot stage — never in place of the stage.
  * every visible "N products" on the site is the catalog's count (13 since Oil & Gas Industrial Edition, core
    4.23.219). Dental is an experience inside Medical and is never counted as a product of its own.
  * the demo mode in the manifest matches demo-status.json (written by tools/live_demo_switch.py).
"""
import glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = {'audit.html', 'transparency.html'}
CARD = re.compile(r'<h4>(?P<name>[^<]+)</h4><span>(?P<chips>(?:<span class="pl-stage[^"]*">[^<]*</span>\s*)+)</span>')
CHIP = re.compile(r'<span class="pl-stage pl-stage--(?P<kind>[a-z]+)">(?P<word>[^<]*)</span>')


def visible(page):
    page = re.sub(r'<!--.*?-->', ' ', page, flags=re.S)
    page = re.sub(r'<(script|style)\b.*?</\1>', ' ', page, flags=re.S | re.I)
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', page)).split())


def problems():
    out = []
    manifest = json.load(open(os.path.join(ROOT, 'data', 'product-manifest.json'), encoding='utf-8'))
    page = open(os.path.join(ROOT, 'solutions.html'), encoding='utf-8').read()
    cards = {html.unescape(m.group('name')).strip(): [(c.group('kind'), c.group('word')) for c in CHIP.finditer(m.group('chips'))]
             for m in CARD.finditer(page)}
    names = {p['website_name'] for p in manifest['products']}
    for p in manifest['products']:
        chips = cards.get(p['website_name'])
        if chips is None:
            out.append(f"solutions.html: no card for {p['website_name']} ({p['id']})")
            continue
        stage = next((w for k, w in chips if k not in ('offer', 'free')), None)
        if stage != p['stage_word']:
            out.append(f"solutions.html: {p['website_name']} shows {stage!r}; the catalog says {p['stage_word']!r}")
        offered = any(k == 'offer' for k, _w in chips)
        if p['paid_pilot_offered'] and p['stage'] != 'pilot' and not offered:
            out.append(f"solutions.html: {p['website_name']} offers a paid pilot; show it beside the stage")
        if offered and not p['paid_pilot_offered']:
            out.append(f"solutions.html: {p['website_name']} shows a pilot offer the catalog does not list")
    for extra in sorted(set(cards) - names):
        out.append(f"solutions.html: a card for {extra!r}, which is not a catalog product")
    count = manifest['product_count']
    for f in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in f or os.path.basename(f) in HISTORY:
            continue
        text = visible(open(f, encoding='utf-8').read())
        for m in re.finditer(r'\b(\d+|twelve|thirteen) (?:Sentinel )?products\b', text, re.I):
            n = {'twelve': 12, 'thirteen': 13}.get(m.group(1).lower(), None) or int(m.group(1))
            if n != count:
                out.append(f"{os.path.relpath(f, ROOT)}: says {m.group(0)!r}; the catalog has {count}")
    status = json.load(open(os.path.join(ROOT, 'demo-status.json'), encoding='utf-8'))
    if status.get('mode') != manifest.get('public_demo'):
        out.append(f"demo-status.json says {status.get('mode')!r}; the manifest says {manifest.get('public_demo')!r}")
    return out


if __name__ == '__main__':
    found = problems()
    for p in found:
        print(p)
    print(f'{len(found)} discrepancy(ies) between the site and the product catalog' if found
          else 'the site matches the product catalog')
    sys.exit(1 if found else 0)
