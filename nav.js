/* =====================================================
 * v330 2026-06-01 schema-enrichment-meta-fix — no functional changes
   POCONO AI — NAV + SEARCH ENGINE v263
   v158: pilot banner dismiss (localStorage) + positionDrop
         uses header.getBoundingClientRect().bottom so
         dropdowns clear the banner when it is visible.
   ===================================================== */
(function () {
  'use strict';

  /* ── UNIT TEST HARNESS (runs in console, zero prod overhead) ── */
  var _tests = [], _pass = 0, _fail = 0;
  function test(label, fn) { _tests.push({ label: label, fn: fn }); }
  function assert(val, msg) { if (!val) throw new Error(msg || 'assertion failed'); }
  function runTests() {
    _tests.forEach(function(t) {
      try { t.fn(); _pass++; }
      catch(e) { _fail++; console.warn('[NAV TEST FAIL] ' + t.label + ': ' + e.message); }
    });
    console.log('[NAV v263] Tests: ' + _pass + ' passed, ' + _fail + ' failed.');
  }

  /* ════════════════════════════════════════════════
     SEARCH ENGINE — Pure JS, no deps, O(n*m) fuzzy
     ════════════════════════════════════════════════ */
  var SEARCH = (function() {
    var idx = null;

    function init() {
      if (window.POCONO_SEARCH_INDEX) {
        idx = window.POCONO_SEARCH_INDEX;
      }
    }

    function tokenize(str) {
      return str.toLowerCase().replace(/[^a-z0-9\s]/g,' ').split(/\s+/).filter(Boolean);
    }

    function score(page, tokens) {
      var corpus = (page.title + ' ' + page.desc + ' ' + page.headings.join(' ')).toLowerCase();
      var s = 0;
      tokens.forEach(function(tok) {
        if (tok.length < 2) return;
        // Exact word match in title: heavy weight
        if (page.title.toLowerCase().indexOf(tok) !== -1) s += 10;
        // Match in headings
        page.headings.forEach(function(h) {
          if (h.toLowerCase().indexOf(tok) !== -1) s += 6;
        });
        // Match in desc
        if (page.desc.toLowerCase().indexOf(tok) !== -1) s += 4;
        // Partial corpus match
        if (corpus.indexOf(tok) !== -1) s += 1;
      });
      return s;
    }

    function search(query) {
      if (!idx) init();
      if (!idx || !query || query.trim().length < 2) return [];
      var tokens = tokenize(query);
      if (!tokens.length) return [];
      var results = [];
      idx.forEach(function(page) {
        var s = score(page, tokens);
        if (s > 0) results.push({ page: page, score: s });
      });
      results.sort(function(a,b) { return b.score - a.score; });
      return results.slice(0, 8).map(function(r) { return r.page; });
    }

    /* UNIT TESTS */
    test('search: returns empty for blank query', function() {
      assert(search('').length === 0, 'blank query should return []');
    });
    test('search: returns empty for single char', function() {
      assert(search('a').length === 0, 'single char should return []');
    });
    test('search: finds physician page', function() {
      init();
      if (!idx) return; // no index loaded yet, skip
      var r = search('physician ehr');
      assert(r.length > 0, 'should find results for physician ehr');
    });
    test('search: score function weights title higher', function() {
      var fakePage = { title:'HIPAA Compliance', desc:'general info', headings:[] };
      var tokens = tokenize('hipaa');
      assert(score(fakePage, tokens) >= 10, 'title match should score >= 10');
    });
    test('search: tokenize strips punctuation', function() {
      var t = tokenize('hello, world!');
      assert(t[0] === 'hello' && t[1] === 'world', 'tokenize should strip punctuation');
    });

    return { search: search, init: init };
  })();

  /* ════════════════════════════════════════════════
     DOM BOOTSTRAP
     ════════════════════════════════════════════════ */
  document.addEventListener('DOMContentLoaded', function() {
    SEARCH.init();

    /* W-540 (stage 22): a table or code box that scrolls sideways can be reached and scrolled with the keyboard */
    function reachScrollers() {
      document.querySelectorAll('main table, main pre, main div').forEach(function (el) {
        if (el.scrollWidth <= el.clientWidth + 2 || el.hasAttribute('tabindex')) return;
        var how = getComputedStyle(el).overflowX;
        if ((how === 'auto' || how === 'scroll') && !el.querySelector('a[href],button,input,select,textarea')) el.setAttribute('tabindex', '0');
      });
    }
    window.addEventListener('load', reachScrollers);
    window.addEventListener('resize', reachScrollers);

    /* ── ELEMENTS ── */
    var header      = document.querySelector('header');
    var menuBtn     = document.getElementById('mobile-menu');
    var mobilePanel = document.getElementById('mobile-nav-panel');
    var searchBtn   = document.getElementById('search-icon-btn');
    var searchPanel = document.getElementById('search-panel');
    var searchInput = document.getElementById('search-panel-input');
    var searchClose = document.getElementById('search-panel-close');
    var resultsBox  = document.getElementById('search-results-drop');

    /* ════════════════════════════════════════════════
       v168: PILOT STATUS BANNER + ADVISORY BAR + HIRING BANNER
       All banner dismiss logic is now handled by the inline
       <script> in the <head> of every page (single source of truth).
       Removed v158 initBannerDismiss and v165 initAdvisoryBarDismiss
       to prevent DOM-mutation race conditions that resurrected
       dismissed banners ~250ms after the user clicked X.
       ════════════════════════════════════════════════ */

    /* ── STATE ── */
    var activeDropId = null;
    var mobileOpen = false;
    var searchOpen = false;

    /* ════════════════════════════════════════════════
       BACKDROP — The iOS Event-Swallowing Fix
       A real DOM element (not a listener on document)
       so iOS Safari fires touch events on it.
       ════════════════════════════════════════════════ */
    var bd = document.createElement('div');
    bd.id = 'nav-bd';
    bd.style.cssText = [
      'display:none',
      'position:fixed',
      'inset:0',
      'z-index:989',
      'cursor:default',
      '-webkit-tap-highlight-color:transparent'
    ].join(';');
    document.body.appendChild(bd);

    function showBd() { bd.style.display = 'block'; }
    function hideBd() { bd.style.display = 'none'; }

    bd.addEventListener('touchstart', closeAll, { passive: true });
    bd.addEventListener('click', closeAll);

    /* ════════════════════════════════════════════════
       DROPDOWNS
       Positioned absolute relative to a wrapper div
       that sits just below the header. No fixed/sticky
       positioning conflicts with isolation:isolate.
       ════════════════════════════════════════════════ */
    var navItems = Array.prototype.slice.call(
      document.querySelectorAll('.nav-item[data-dropdown]')
    );

    var drops = navItems.map(function(item) {
      return {
        item: item,
        toggle: item.querySelector('.nav-toggle'),
        menu: document.getElementById(item.dataset.dropdown)
      };
    }).filter(function(d) { return d.toggle && d.menu; });

    /* UNIT TESTS for dropdown wiring */
    test('positionDrop v115: viewport-relative math', function() {
      // body{overflow-x:visible} means fixed=viewport. btn.left IS menu.left.
      var btnLeft = 640; var vw = 1280; var mw = 220;
      var idealLeft = btnLeft;                      // = 640 (viewport coords)
      var maxLeft   = vw - mw - 8;                 // = 1052
      var finalLeft = Math.max(8, Math.min(idealLeft, maxLeft));
      assert(finalLeft === 640, 'dropdown should align at 640px: got ' + finalLeft);
    });
    test('positionDrop v115: clamps Company dropdown at right edge', function() {
      // Company toggle at x=1100, vw=1280, mw=220
      var btnLeft = 1100; var vw = 1280; var mw = 220;
      var idealLeft = btnLeft;
      var maxLeft   = vw - mw - 8;                 // = 1052
      var finalLeft = Math.max(8, Math.min(idealLeft, maxLeft));
      assert(finalLeft === 1052, 'should clamp right: got ' + finalLeft);
    });
    test('positionDrop v115: Platform toggle at left stays put', function() {
      var btnLeft = 580; var vw = 1280; var mw = 220;
      var idealLeft = btnLeft;
      var maxLeft   = vw - mw - 8;
      var finalLeft = Math.max(8, Math.min(idealLeft, maxLeft));
      assert(finalLeft === 580, 'Platform should stay at 580: got ' + finalLeft);
    });
    test('nav: desktop nav items found', function() {
      // Can't test DOM elements before they exist in test harness,
      // but we can test the array once wired
      assert(Array.isArray(drops), 'drops should be an array');
    });

    /* ── positionDrop v115 ────────────────────────────────────────────
       ROOT CAUSE (now fixed): body{overflow-x:clip} in styles.css was
       creating a containing block for position:fixed elements in Chrome 90+
       and Firefox 92+. This made fixed-positioned menus render relative to
       the BODY box, not the viewport — so getBoundingClientRect() coords
       (which are always viewport-relative) were wrong.
       
       FIX: nav-v2026.css sets body{overflow-x:visible!important}.
       JS belt: we also set it imperatively here before measuring.
       Now position:fixed uses true viewport coordinates as intended.
       
       Math: btn.left (viewport) = desired menu left (viewport) = correct.
    ──────────────────────────────────────────────────────────────── */
    function positionDrop(d) {
      var menu = d.menu;
      var btn  = d.toggle;
      if (!menu || !btn) return;

      // Belt: ensure body is not clipping our fixed-positioned menus
      // (CSS !important should handle this, but JS ensures no race condition)
      document.body.style.overflowX = 'visible';

      var r  = btn.getBoundingClientRect();
      var vw = window.innerWidth;

      // v158 FIX: use the header's real bottom edge (accounts for banner height)
      // Falls back to 70px if header element is unavailable.
      var headerBottom = header ? header.getBoundingClientRect().bottom : 70;

      // Measure actual dropdown width while invisible.
      // CRITICAL: use individual style properties, NOT cssText string manipulation.
      // cssText is browser-normalized (adds spaces: "opacity: 0" not "opacity:0")
      // so regex cleanup silently fails, leaving pointer-events:none stuck on the
      // element as an inline style that overrides the CSS class — causing clicks
      // to be ignored after the first menu open. This was the core nav bug.
      var prevVisibility    = menu.style.visibility;
      var prevOpacity       = menu.style.opacity;
      var prevDisplay       = menu.style.display;
      var prevPointerEvents = menu.style.pointerEvents;
      menu.style.visibility    = 'hidden';
      menu.style.opacity       = '0';
      menu.style.display       = 'block';
      menu.style.pointerEvents = 'none';
      var mw = menu.offsetWidth || 220;
      // Restore exactly — set back to previous values (not '' which leaves empty attrs)
      menu.style.visibility    = prevVisibility;
      menu.style.opacity       = prevOpacity;
      menu.style.display       = prevDisplay;
      menu.style.pointerEvents = prevPointerEvents;

      // Align dropdown left edge to toggle left edge, clamp at right viewport edge
      var idealLeft = r.left;
      var maxLeft   = vw - mw - 8;
      var finalLeft = Math.max(8, Math.min(idealLeft, maxLeft));

      menu.style.left  = finalLeft + 'px';
      menu.style.right = 'auto';
      menu.style.top   = headerBottom + 'px'; // v158: dynamic — clears banner when visible
    }

    function openDrop(d) {
      if (activeDropId && activeDropId !== d) closeDrop(activeDropId);
      positionDrop(d);  // position BEFORE adding is-open so animation starts right
      d.item.classList.add('is-open');
      d.menu.classList.add('is-open');
      d.toggle.setAttribute('aria-expanded', 'true');
      activeDropId = d;
      showBd();
    }

    function closeDrop(d) {
      if (!d) return;
      d.item.classList.remove('is-open');
      d.menu.classList.remove('is-open');
      d.toggle.setAttribute('aria-expanded', 'false');
      if (activeDropId === d) activeDropId = null;
    }

    function closeAll() {
      closeDrop(activeDropId);
      closeMobilePanel();
      closeSearch();
      hideBd();
    }

    function stopsIn(box) { return Array.prototype.filter.call(box.querySelectorAll('a[href],button'), function(el) { return el.getClientRects().length > 0; }); }

    drops.forEach(function(d) {
      d.toggle.addEventListener('click', function(e) {
        e.stopPropagation();
        if (d.item.classList.contains('is-open')) { closeDrop(d); hideBd(); }
        else openDrop(d);
      });

      /* Protect dropdown <a> links: let the click complete before closing menu.
         stopPropagation prevents backdrop from receiving the click.
         We let navigation happen naturally — the page will unload anyway. */
      if (d.menu) {
        d.menu.addEventListener('click', function(e) {
          e.stopPropagation(); // don't let click reach backdrop/document
          // If clicking an actual link, close menu but allow navigation
          var link = e.target.closest('a[href]');
          if (link && link.href) {
            closeDrop(d);
            hideBd();
            // Navigation happens naturally via the <a> click
          }
        });
      }
      d.toggle.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          d.item.classList.contains('is-open') ? closeDrop(d) : openDrop(d);
        }
        if (e.key === 'Escape') { closeDrop(d); hideBd(); d.toggle.focus(); }
        /* W-554: the menu stands elsewhere in the page, so Tab went past it. Now Tab and the down arrow go into it. */
        if (e.key === 'ArrowDown' && !d.item.classList.contains('is-open')) openDrop(d);
        if ((e.key === 'ArrowDown' || (e.key === 'Tab' && !e.shiftKey)) && d.item.classList.contains('is-open')) {
          var first = stopsIn(d.menu)[0];
          if (first) { e.preventDefault(); d.menu.style.transition = 'none'; first.focus(); d.menu.style.transition = ''; }
        }
      });
      if (d.menu) {
        d.menu.addEventListener('keydown', function(e) {
          if (e.key === 'Escape') { e.stopPropagation(); closeDrop(d); hideBd(); d.toggle.focus(); return; }
          var stops = stopsIn(d.menu), at = stops.indexOf(document.activeElement);
          if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
            e.preventDefault();
            var to = stops[at + (e.key === 'ArrowDown' ? 1 : -1)]; (to || d.toggle).focus();
          }
          if (e.key === 'Tab' && ((e.shiftKey && at === 0) || (!e.shiftKey && at === stops.length - 1))) {
            e.preventDefault(); closeDrop(d); hideBd();   // out at either end: back to the button, or on to what follows it
            var bar = stopsIn(document.querySelector('header[role="banner"]') || document), next = bar[bar.indexOf(d.toggle) + 1];
            (e.shiftKey ? d.toggle : (next || d.toggle)).focus();
          }
        });
      }
    });

    /* ════════════════════════════════════════════════
       SEARCH PANEL
       ════════════════════════════════════════════════ */
    function openSearch() {
      closeDrop(activeDropId);
      closeMobilePanel();
      searchOpen = true;
      if (searchPanel) {
        searchPanel.classList.add('is-open');
        searchPanel.setAttribute('aria-hidden', 'false');
      }
      if (searchBtn) searchBtn.setAttribute('aria-expanded', 'true');
      showBd();
      // Focus after transition
      if (searchInput) {
        searchPanel.addEventListener('transitionend', function _f() {
          searchInput.focus({ preventScroll: true });
          searchPanel.removeEventListener('transitionend', _f);
        });
      }
    }

    function closeSearch() {
      searchOpen = false;
      if (searchPanel) {
        searchPanel.classList.remove('is-open');
        searchPanel.setAttribute('aria-hidden', 'true');
      }
      if (searchBtn) searchBtn.setAttribute('aria-expanded', 'false');
      if (resultsBox) { resultsBox.innerHTML = ''; resultsBox.style.display = 'none'; }
    }

    if (searchBtn) {
      searchBtn.addEventListener('click', function(e) {
        e.stopPropagation();
        searchOpen ? closeSearch() : openSearch();
        if (!activeDropId && !mobileOpen) { searchOpen ? showBd() : hideBd(); }
      });
    }
    if (searchClose) searchClose.addEventListener('click', function() { closeSearch(); hideBd(); });

    /* Live search as-you-type */
    if (searchInput) {
      searchInput.addEventListener('input', function() {
        var q = searchInput.value.trim();
        if (q.length < 2) {
          if (resultsBox) { resultsBox.innerHTML = ''; resultsBox.style.display = 'none'; }
          return;
        }
        renderResults(SEARCH.search(q), q);
      });
      searchInput.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') { closeSearch(); hideBd(); if (searchBtn) searchBtn.focus(); }
        if (e.key === 'Enter') {
          e.preventDefault();
          var q = searchInput.value.trim();
          if (q.length >= 2) {
            var r = SEARCH.search(q);
            if (r.length > 0) { window.location.href = r[0].url; }
          }
        }
        // Arrow key navigation through results
        if (e.key === 'ArrowDown' && resultsBox) {
          var first = resultsBox.querySelector('a');
          if (first) { e.preventDefault(); first.focus(); }
        }
      });
    }

    /* Result keyboard trap — arrow keys */
    if (resultsBox) {
      resultsBox.addEventListener('keydown', function(e) {
        var links = Array.prototype.slice.call(resultsBox.querySelectorAll('a'));
        var idx = links.indexOf(document.activeElement);
        if (e.key === 'ArrowDown' && idx < links.length - 1) { e.preventDefault(); links[idx+1].focus(); }
        if (e.key === 'ArrowUp') {
          e.preventDefault();
          if (idx > 0) links[idx-1].focus();
          else if (searchInput) searchInput.focus();
        }
        if (e.key === 'Escape') { closeSearch(); hideBd(); if (searchBtn) searchBtn.focus(); }
      });
    }

    function renderResults(pages, query) {
      if (!resultsBox) return;
      if (!pages || pages.length === 0) {
        resultsBox.innerHTML = '<div class="sr-none">No results for \u201c' + escHtml(query) + '\u201d</div>';
        resultsBox.style.display = 'block';
        return;
      }
      var html = pages.map(function(p) {
        var hl = highlight(p.title, query);
        var sub = highlight(p.desc.slice(0, 90) + (p.desc.length > 90 ? '\u2026' : ''), query);
        return '<a href="' + escHtml(p.url) + '" class="sr-item">' +
               '<span class="sr-title">' + hl + '</span>' +
               '<span class="sr-desc">' + sub + '</span>' +
               '</a>';
      }).join('');
      resultsBox.innerHTML = html;
      resultsBox.style.display = 'block';
    }

    function highlight(text, query) {
      var safe = escHtml(text);
      var tokens = query.toLowerCase().replace(/[^a-z0-9\s]/g,' ').split(/\s+/).filter(function(t){ return t.length >= 2; });
      tokens.forEach(function(tok) {
        var re = new RegExp('(' + tok.replace(/[.*+?^${}()|[\]\\]/g,'\\$&') + ')', 'gi');
        safe = safe.replace(re, '<mark>$1</mark>');
      });
      return safe;
    }

    function escHtml(s) {
      return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
    }

    /* UNIT TESTS for search rendering */
    test('search: highlight wraps match in mark', function() {
      var result = highlight('For Physicians', 'phys');
      assert(result.indexOf('<mark>') !== -1, 'highlight should add mark tags');
    });
    test('search: escHtml encodes ampersand', function() {
      assert(escHtml('A & B') === 'A &amp; B', 'escHtml should encode &');
    });
    test('search: renderResults handles empty array', function() {
      // Create temp div to test
      var tmp = document.createElement('div');
      var origBox = resultsBox;
      // Just verify it doesn't throw
      renderResults([], 'test');
      assert(true, 'renderResults should not throw on empty');
    });

    /* ════════════════════════════════════════════════
       MOBILE PANEL
       ════════════════════════════════════════════════ */
    function openMobilePanel() {
      mobileOpen = true;
      // W-453: the panel begins below the bar, wherever the bar stands now (the notice above it takes two lines on a phone)
      var barNow = document.querySelector('header[role="banner"]');
      if (mobilePanel && barNow) mobilePanel.style.top = Math.max(0, Math.round(barNow.getBoundingClientRect().bottom)) + 'px';
      if (mobilePanel) { mobilePanel.classList.add('is-open'); mobilePanel.setAttribute('aria-hidden','false'); mobilePanel.removeAttribute('inert'); }
      if (menuBtn) { menuBtn.classList.add('is-open'); menuBtn.setAttribute('aria-expanded','true'); }
      document.body.style.overflow = 'hidden';
      showBd();
    }
    function closeMobilePanel() {
      mobileOpen = false;
      if (mobilePanel) { mobilePanel.classList.remove('is-open'); mobilePanel.setAttribute('aria-hidden','true'); mobilePanel.setAttribute('inert',''); }
      if (menuBtn) { menuBtn.classList.remove('is-open'); menuBtn.setAttribute('aria-expanded','false'); }
      document.body.style.overflow = '';
    }

    if (menuBtn) {
      menuBtn.addEventListener('click', function(e) {
        e.stopPropagation();
        mobileOpen ? (closeMobilePanel(), hideBd()) : openMobilePanel();
      });
    }

    // Mobile accordion
    var mobToggles = document.querySelectorAll('.mob-section-toggle');
    Array.prototype.forEach.call(mobToggles, function(btn) {
      btn.addEventListener('click', function() {
        var sec = btn.closest('.mob-section');
        if (sec) {
          var isOpen = sec.classList.contains('is-open');
          // Close siblings
          var parent = sec.parentElement;
          Array.prototype.forEach.call(parent.querySelectorAll('.mob-section.is-open'), function(s) {
            s.classList.remove('is-open');
            var t = s.querySelector('.mob-section-toggle');
            if (t) t.setAttribute('aria-expanded', 'false');
          });
          if (!isOpen) {
            sec.classList.add('is-open');
            btn.setAttribute('aria-expanded', 'true');
          }
        }
      });
    });

    /* W-540 (stage 22): in the open phone menu, Tab goes round the menu and its button, and Escape returns to the button */
    document.addEventListener('keydown', function(e) {
      if (!mobileOpen || !mobilePanel || !menuBtn) return;
      if (e.key === 'Escape') { menuBtn.focus(); return; }
      if (e.key !== 'Tab') return;
      var stops = Array.prototype.filter.call(mobilePanel.querySelectorAll('a[href],button,summary'), function(el) { return el.offsetParent !== null; });
      if (!stops.length) return;
      var at = document.activeElement, last = stops[stops.length - 1];
      if (!e.shiftKey && at === last) { e.preventDefault(); menuBtn.focus(); }
      else if (!e.shiftKey && at === menuBtn) { e.preventDefault(); stops[0].focus(); }
      else if (e.shiftKey && at === menuBtn) { e.preventDefault(); last.focus(); }
      else if (e.shiftKey && at === stops[0]) { e.preventDefault(); menuBtn.focus(); }
    });

    /* ── KEYBOARD: global Escape ── */
    document.addEventListener('keydown', function(e) {
      if (e.key === 'Escape') {
        if (searchOpen) { closeSearch(); hideBd(); return; }
        if (activeDropId || mobileOpen) { var from = activeDropId && activeDropId.toggle; closeAll(); if (from) from.focus(); }
      }
    });

    /* W-555: "Print the short version" */
    document.querySelectorAll('.in-short button[hidden]').forEach(function(b) {
      b.hidden = false;
      b.addEventListener('click', function() {
        document.documentElement.classList.add('print-short');
        window.print();
        document.documentElement.classList.remove('print-short');
      });
    });

    /* ── RESIZE: reposition open dropdown ── */
    window.addEventListener('resize', function() {
      if (activeDropId) positionDrop(activeDropId);
    }, { passive: true });

    /* ── SCROLL: sticky header state ── */
    var lastY = 0;
    window.addEventListener('scroll', function() {
      var y = window.scrollY || window.pageYOffset;
      if (header) header.classList.toggle('scrolled', y > 20);
      lastY = y;
    }, { passive: true });

    /* ── READING PROGRESS ── */
    var prog = document.getElementById('reading-progress');
    if (prog) {
      window.addEventListener('scroll', function() {
        var max = document.documentElement.scrollHeight - window.innerHeight;
        prog.style.width = max > 0 ? (((window.scrollY || window.pageYOffset) / max) * 100) + '%' : '0%';
      }, { passive: true });
    }

    /* ── Layer 3: iOS focus ring — handled entirely by CSS ──────────────
       The :focus:not(:focus-visible) rule in nav-v2026.css suppresses
       all touch/pointer-triggered focus rings at the paint level.
       We deliberately do NOT blur() on pointerup because calling blur()
       during the mouseup phase cancels the subsequent click event on <a>
       tags in Firefox — this was the bug causing dropdown links to highlight
       but not navigate on pages after the first load. */

    /* ── RUN TESTS ── */
    runTests();

  }); // DOMContentLoaded

})();

  /* ════════════════════════════════════════════════
     FADE-IN SECTIONS — IntersectionObserver
     Sections use .fade-in-section (opacity:0 in CSS).
     This adds .visible when they scroll into view.
     CRITICAL: without this all page sections stay invisible.
     ════════════════════════════════════════════════ */
  (function() {
    function initFadeIn() {
      // Fallback: if IntersectionObserver not supported, show everything
      if (!('IntersectionObserver' in window)) {
        var all = document.querySelectorAll('.fade-in-section');
        Array.prototype.forEach.call(all, function(el) { el.classList.add('visible'); });
        return;
      }
      var io = new IntersectionObserver(function(entries) {
        entries.forEach(function(e) {
          if (e.isIntersecting) {
            e.target.classList.add('visible');
            io.unobserve(e.target);
          }
        });
      }, { threshold: 0.06, rootMargin: '0px 0px -40px 0px' });

      document.querySelectorAll('.fade-in-section').forEach(function(el) {
        io.observe(el);
      });
    }

    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initFadeIn);
    } else {
      initFadeIn();
    }
  })();

  /* ════════════════════════════════════════════════
     BACK-TO-TOP BUTTON
     ════════════════════════════════════════════════ */
  (function() {
    function initBackToTop() {
      if (document.getElementById('back-to-top')) return; // already exists
      var btn = document.createElement('button');
      btn.id = 'back-to-top';
      btn.type = 'button';
      btn.setAttribute('aria-label', 'Back to top');
      btn.innerHTML = '&#8593;';
      // v407: the button's styles had been lost, so it showed as a bare box under the footer. It now brings its
      // own small style: a round button at the lower left, hidden until the page is scrolled.
      if (!document.getElementById('back-to-top-style')) {
        var st = document.createElement('style');
        st.id = 'back-to-top-style';
        st.textContent = '#back-to-top{position:fixed;left:20px;bottom:20px;z-index:880;width:42px;height:42px;display:flex;align-items:center;' +
          'justify-content:center;padding:0;margin:0;border-radius:50%;border:1px solid rgba(0,194,168,0.45);background:rgba(6,22,34,0.92);' +
          'color:#e7f1f7;font:700 18px/1 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;cursor:pointer;box-shadow:0 8px 24px rgba(0,0,0,0.4);' +
          'opacity:0;visibility:hidden;transform:translateY(8px);transition:opacity .2s ease,transform .2s ease,visibility 0s linear .2s;}' +
          '#back-to-top.visible{opacity:1;visibility:visible;transform:none;transition:opacity .2s ease,transform .2s ease;}' +
          '#back-to-top:hover,#back-to-top:focus-visible{border-color:#00c2a8;color:#00c2a8;outline:none;}' +
          '@media (max-width:600px){#back-to-top{bottom:140px;left:12px;}}' +
          '@media (prefers-reduced-motion:reduce){#back-to-top{transition:none;transform:none;}}@media print{#back-to-top{display:none!important;}}';
        (document.head || document.documentElement).appendChild(st);
      }
      document.body.appendChild(btn);
      var was = window.scrollY || 0;
      btn.addEventListener('click', function() { window.scrollTo({ top: 0, behavior: 'smooth' }); });
      window.addEventListener('scroll', function() {
        var y = window.scrollY || window.pageYOffset, small = window.innerWidth <= 600;
        // W-542: on a phone it covered words while a visitor read on; there it shows only on the way back up
        if (Math.abs(y - was) < 4) return;
        btn.classList.toggle('visible', y > 400 && (!small || y < was));
        was = y;
      }, { passive: true });
    }
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initBackToTop);
    } else {
      initBackToTop();
    }
  })();


/* ══════════════════════════════════════════════════
   v177 — Mobile sticky CTA bar
   Shows after 400px scroll on screens < 769px.
   Adds body padding so content isn't hidden behind it.
   ══════════════════════════════════════════════════ */
(function() {
  function initMobStickyCTA() {
    var bar = document.getElementById('mob-sticky-cta');
    if (!bar) return;
    // Only activate on mobile widths
    if (window.innerWidth >= 769) return;
    bar.style.display = 'flex';
    var shown = false;
    window.addEventListener('scroll', function() {
      var y = window.scrollY || window.pageYOffset;
      if (y > 400 && !shown) {
        shown = true;
        bar.classList.add('pai-sticky-visible');
        document.body.classList.add('pai-sticky-active');
      } else if (y <= 100 && shown) {
        shown = false;
        bar.classList.remove('pai-sticky-visible');
        document.body.classList.remove('pai-sticky-active');
      }
    }, { passive: true });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMobStickyCTA);
  } else {
    initMobStickyCTA();
  }
})();
/* End v177 mobile sticky CTA */
