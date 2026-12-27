#!/usr/bin/env python3
"""tools/check_tax_price.py — every page that names Tax Return's price names the one in data/tax-price.json (v488).

    python3 tools/check_tax_price.py     exit 1, with each discrepancy

data/tax-price.json is written by the application (sn/tools/write_price_snapshot.py); never edit it by hand. Reports on the past keep what they said."""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = {'index.html': 'tax-forms', 'tax-return.html': 'price', 'documentation-hub/projects/tax-return.html': 'price'}
ANSWERS = ['Free', '$9.95', '$14.95', '$19.95', '$24.95']


def problems():
    out, s = [], json.load(open(os.path.join(ROOT, 'data', 'tax-price.json'), encoding='utf-8'))
    d = lambda c: f'${c // 100}.{c % 100:02d}' if c % 100 else f'${c // 100}'
    base, more, hand = d(s['base_cents']), d(s['with_handling_cents']), d(s['handling_cents'])
    for name, mark in PAGES.items():
        page = open(os.path.join(ROOT, name), encoding='utf-8').read()
        m = re.search(r'<!-- tax-price -->(.*?)<!-- /tax-price -->', page, re.S)
        if not m:
            out.append(f'{name}: the price passage is missing')
            continue
        text = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', m[1])).split())
        for need in (base, more, f'one {hand} Pocono AI handling charge', '$0'):
            if need not in text:
                out.append(f'{name}: “{need}” is missing')
        for got in set(re.findall(r'\$\d+(?:\.\d\d)?', text)) - {base, more, hand, '$0'}:
            out.append(f'{name}: {got} is not a price of Tax Return')
        votes = re.findall(r'<a data-vote[^>]*>([^<]*)</a>', page)
        if votes and [html.unescape(v) for v in votes] != ANSWERS:
            out.append(f'{name}: the answers of the poll are {votes}')
    if s['status'] == 'proposed' and 'preview uses fictional information' not in open(os.path.join(ROOT, 'tax-return.html'), encoding='utf-8').read():
        out.append('tax-return.html: a proposed price needs the words of the preview')
    return out


if __name__ == '__main__':
    bad = problems()
    print('\n'.join(bad) or 'Tax Return costs the same on every page.')
    sys.exit(1 if bad else 0)
