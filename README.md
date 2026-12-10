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

## Pages the build does not touch

Self-contained families keep their own header and footer and are edited by hand: `documentation-hub/`, `global/`,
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
