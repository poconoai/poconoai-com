# Pocono AI — static site (poconoai.com)

A plain static site. The repo root is the publish directory (GitHub Pages: `CNAME` = poconoai.com, `.nojekyll`).
There is no framework and no `src/` folder: pages are edited where they live, and one Node script injects the
shared header and footer.

> Corrected in the December 2026 refresh. Earlier versions of this file described `src/`, `build.py` and
> `tools/*.py`. Those do not exist in this repository. `BUILD_NOTES.md` has the longer history of the partial system.

## Edit workflow

1. **Global navigation:** edit `partials/header.html` (desktop nav, the "More" dropdown, the search trigger and the
   mobile panel).
2. **Global footer:** edit `partials/footer.html`.
3. **A page's own content:** edit the page itself (for example `for-physicians.html`). Never edit between
   `<!-- INCLUDE:HEADER -->` … `<!-- /INCLUDE:HEADER -->` or the FOOTER markers; the build overwrites that region.
4. **Build:** `node tools/build-partials.js` (Node.js, no `npm install`).
5. **Confirm it is in sync:** `node tools/build-partials.js --check` must report `Files updated: 0` and exit 0.
6. Commit the changed pages and partials together.

`make build`, `make dry-run` and `make check` run the same commands.

## Checks before every commit (v431)

Run from the site root; each exits 1 with the page and the reason when something is wrong:

- `node tools/build-partials.js --check` — partials in sync (`Files updated: 0`). Its warnings are the pages this
  file lists below as having no markers (redirect stubs of about 1 KB, simulators, `rehability/*`, `veteran-node/`,
  `homestead.html`, the `*_updated.html` drafts and `footer.html` itself); they are expected.
- `python3 tools/check_site_claims.py` — the claims rules below.
- `python3 tools/live_demo_switch.py status`, then `python3 tools/check_live_copy.py` — in "coming soon" mode no
  visible text (headings, buttons, metadata, accessible names) may still invite a visitor to the live demonstrator.
  The link counter alone missed "Try it live" headings in v430.
- `python3 tools/check_product_parity.py` — the product cards, stage words and product counts match
  `data/product-manifest.json`, which the application exports from its catalog
  (`sn/tools/public_product_manifest.py --out …/data/product-manifest.json`). Never edit the manifest by hand.
- `python3 tools/check_phone_layout.py` (v432; needs Python Playwright and Chrome) — no text runs past the side of
  a 320 or 360 px phone, a tablet or a 200%-zoom screen on the main pages.
- `node tools/test_patient_demo.js` and `python3 tools/check_patient_demo.py` — the fictional patient portal in
  `tools/practice_portals.py` keeps the list of practices with a patient portal on `patients.html` (empty today; `data/practice-portals.json`), and `tools/test_practice_portals.py` tests it.
  `patient-demo/`: its access rules, and a walk through it in a real browser. It is static and separate from the live demo.
- `python3 tools/check_menu_bar.py` — the menu bar fits between the logo and the buttons at eight window widths.
- `python3 tools/check_journeys.py` — a buyer, an investor, a patient and a curious visitor get from the home page to what
  they came for, on a phone and a desktop; every link leads somewhere; the usual searches put the right page first.
- `python3 tools/check_accessibility.py` (about 4 minutes; or name pages) — contrast, names, headings, keyboard focus and
  screen edges on every page at six sizes, with the menus and the search window open. Its rules: `tools/accessibility_rules.js`.
- `node tools/test_live_demo_readiness.js` — `live-demo.js` decides correctly in every state (no status file, coming
  soon, timeout, unreachable, wrong status, unexpected answer, ready).

Switching the demo: `python3 tools/live_demo_switch.py soon|live` changes the links and phrases and writes
`demo-status.json`, the deploy-controlled signal `live-demo.js` reads before it offers the demonstrator. Switch to
`live` only once https://demo.yourlivingecho.com/readyz answers ready from outside and allows https://poconoai.com
(the appliance does this on a public demo from 4.23.196).

## Pages the build does not touch

Self-contained families keep their own header and footer and are edited by hand: `documentation-hub/`, `global/`, `patient-demo/`,
`living-memorials/`, `sentinel-home/`, `engineering-drafting/`, `games/`, `archive/`, `achive/`. Single files skipped on
purpose: `404.html`, `header.html`, `plain.html`, `portal.html`, `playground.html`, `resonance-mandala.html`,
`empire-v2.html`. The list lives in `SKIP_DIRS` / `SKIP_FILES` at the top of `tools/build-partials.js`.

Pages with no markers at all (one-pagers, simulators' own headers, `rehability/*` headers, `veteran-node/` header) are
reported as warnings and left alone.

## What the build does not do

It does not minify anything or touch CSS, JS, images or PDFs. `sitemap.xml`, `sitemap.html`, `robots.txt` and
`search-index.js` are maintained by hand: when you add a page, add it to all three. Cache-busting `?v=NNN` strings
are part of the partials and of each page's own `<head>`.

## Rules that never change

- Never edit `brand-v292.css`.
- Site version numbers only go forward; keep historical entries in `audit.html` intact.
- Anything in this folder is publicly downloadable once pushed. Keep private files out of it.
