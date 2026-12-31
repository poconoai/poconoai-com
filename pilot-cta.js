/* =====================================================
   POCONO AI — Floating Pilot Program card  (v407, 2026-12-09)
   -----------------------------------------------------
   v407: the card's styles had been lost in an earlier release, so on every page it showed as bare text and a bare
   "x" button below the footer (reported by Marc on the live homepage). It now carries its own styles, injected
   once, like search.js, so it looks the same on every page whatever that page's stylesheets are. The copy
   names the pilots that are open today: Medical Edition, Legal Edition and Bill What You Built (contractors).
   Links are root-absolute so they work from pages in sub-folders.

   Privacy posture:
     * sessionStorage only (key: pai_pilot_cta_dismissed)
     * No cookies, no localStorage, no analytics
     * No third-party requests, no telemetry
     * No external scripts loaded by this code

   UX:
     * W-540: it never covers a choice. On a phone, tablet or zoomed screen the card stands in the page, after the
       content. On a wide screen it floats at the lower right and steps aside while a link, button, field or film is under it
     * W-552: on the home page it stands in the page, after the content, at every width
     * Not shown to patients, families, investors or on policy pages
     * Appears 6 seconds after the page is ready
     * Respects prefers-reduced-motion (no slide)
     * Keyboard accessible (Tab, Enter, Escape)
     * Once dismissed, hidden for the rest of the browser session
     * Not shown on the pilot and contact pages themselves
   ===================================================== */
(function () {
  'use strict';

  if (window.__pocPilotCtaInit) return;
  window.__pocPilotCtaInit = true;

  try {
    if (sessionStorage.getItem('pai_pilot_cta_dismissed') === '1') return;
  } catch (e) { /* sessionStorage blocked — proceed without persistence */ }

  var path = (location.pathname || '').toLowerCase();
  var thisFile = path.split('/').pop();
  var SKIP = ['patients.html', 'patient-advocacy.html', 'investors.html', 'investors-hub.html', 'home-control.html', 'funeral-homes.html', 'privacy.html', 'terms.html',
    'pilot-brief.html', 'law-firm-pilot.html', 'pilot-workflow.html', 'pilot-program.html', 'contact.html', 'careers.html'];
  if (SKIP.indexOf(thisFile) !== -1 || /\/(sentinel-home|living-memorials|rehability|patient-demo)\//.test(path)) return;

  var copy;
  if (/(contractor|bill-what|bwyb)/.test(path)) {
    copy = { label: 'Contractor pilot', heading: 'Try it on your own jobs',
             body: 'Bill What You Built: 30 days on 3 to 5 of your recent jobs, on a computer in your office. Your reviewer decides every item.',
             cta: 'Request a contractor pilot', href: '/contact.html?topic=contractor#pilot' };
  } else if (/(attorney|law-firm|legal|privilege|e-discovery|ethics|deposition|litigation)/.test(path)) {
    copy = { label: 'Law-firm pilot', heading: 'Legal Edition pilot is open',
             body: 'One matter workflow on a Sentinel Node in your firm. An attorney approves every output before it leaves.',
             cta: 'See the law-firm pilot', href: '/law-firm-pilot.html' };
  } else if (/(physician|clinic|clinical|nurse|ehr|prior-auth|denials|medical|chart|cardio)/.test(path)) {
    copy = { label: 'Medical practice pilot', heading: 'Medical Edition pilot is open',
             body: '60 days, paid, on a managed Sentinel Node that Pocono AI owns, then month to month. A physician approves every packet.',
             cta: 'See the medical pilot', href: '/pilot-brief.html' };
  } else {
    copy = { label: 'Pilot program', heading: 'Pilots are open',
             body: 'Medical, Legal and Bill What You Built for contractors each start with a paid pilot on a Sentinel Node in your office.',
             cta: 'See the pilot program', href: '/pilot-program.html' };
  }

  var CSS =
    '#pai-pilot-cta{position:fixed;right:20px;bottom:20px;z-index:900;width:320px;max-width:calc(100vw - 40px);box-sizing:border-box;' +
      'padding:16px 18px 16px;border-radius:14px;background:#061622;border:1px solid rgba(0,194,168,0.45);' +
      'box-shadow:0 18px 50px rgba(0,0,0,0.5);color:#c2ccd6;font:400 14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;' +
      'opacity:0;transform:translateY(12px);transition:opacity .25s ease,transform .25s ease;pointer-events:none;}' +
    '#pai-pilot-cta.is-visible{opacity:1;transform:none;pointer-events:auto;}' +
    '#pai-pilot-cta.is-dismissing{opacity:0;transform:translateY(12px);}' +
    '#pai-pilot-cta .pai-pilot-cta-close{position:absolute;top:8px;right:8px;width:30px;height:30px;display:flex;align-items:center;justify-content:center;' +
      'padding:0;margin:0;border:1px solid rgba(255,255,255,0.14);border-radius:50%;background:rgba(255,255,255,0.04);color:#90a8ba;cursor:pointer;}' +
    '#pai-pilot-cta .pai-pilot-cta-close:hover,#pai-pilot-cta .pai-pilot-cta-close:focus-visible{color:#fff;border-color:#00c2a8;outline:2px solid #00c2a8;outline-offset:2px;}' +
    '#pai-pilot-cta .pai-pilot-cta-label{display:block;margin:0 34px 4px 0;font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#00c2a8;}' +
    '#pai-pilot-cta .pai-pilot-cta-heading{margin:0 34px 6px 0;padding:0;border:0;font-size:16px;line-height:1.3;font-weight:700;color:#fff;}' +
    '#pai-pilot-cta .pai-pilot-cta-body{margin:0 0 12px;font-size:13.5px;line-height:1.55;color:#c2ccd6;}' +
    '#pai-pilot-cta .pai-pilot-cta-link{display:inline-flex;align-items:center;padding:8px 14px;border-radius:999px;background:#00c2a8;color:#04111a;' +
      'font-weight:700;font-size:13.5px;text-decoration:none;}' +
    '#pai-pilot-cta .pai-pilot-cta-link:hover,#pai-pilot-cta .pai-pilot-cta-link:focus-visible{filter:brightness(1.08);outline:2px solid #00c2a8;outline-offset:2px;}' +
    '#pai-pilot-cta.is-visible.is-aside{opacity:0;visibility:hidden;pointer-events:none;}' +
    '@media (max-width:1099px),(max-height:599px){#pai-pilot-cta{position:relative;right:auto;bottom:auto;width:auto;max-width:640px;margin:32px 16px;box-shadow:none;}}' +
    '@media (min-width:672px) and (max-width:1099px){#pai-pilot-cta{margin:32px auto;}}' +
    '#pai-pilot-cta.is-in-page{position:relative;right:auto;bottom:auto;width:auto;max-width:640px;margin:32px auto;box-shadow:none;}' +
    '@media (max-width:671px){#pai-pilot-cta.is-in-page{margin:32px 16px;}}' +
    '@media (prefers-reduced-motion:reduce){#pai-pilot-cta{transition:none;transform:none;}}' +
    '@media print{#pai-pilot-cta{display:none!important;}}';

  function injectStyle() {
    if (document.getElementById('pai-pilot-cta-style')) return;
    var s = document.createElement('style');
    s.id = 'pai-pilot-cta-style';
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function show() {
    try { if (sessionStorage.getItem('pai_pilot_cta_dismissed') === '1') return; } catch (e) {}
    if (!document.body || document.getElementById('pai-pilot-cta')) return;
    injectStyle();

    var card = document.createElement('aside');
    card.id = 'pai-pilot-cta';
    if (!thisFile || path === '/index.html') card.className = 'is-in-page';
    card.setAttribute('role', 'region');
    card.setAttribute('aria-label', 'Pilot program invitation');
    card.innerHTML =
      '<button type="button" class="pai-pilot-cta-close" aria-label="Dismiss pilot program invitation" title="Dismiss">' +
        '<svg width="12" height="12" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false">' +
          '<line x1="2" y1="2" x2="12" y2="12"/><line x1="12" y1="2" x2="2" y2="12"/>' +
        '</svg>' +
      '</button>' +
      '<span class="pai-pilot-cta-label">' + esc(copy.label) + '</span>' +
      '<p class="pai-pilot-cta-heading">' + esc(copy.heading) + '</p>' +
      '<p class="pai-pilot-cta-body">' + esc(copy.body) + '</p>' +
      '<a class="pai-pilot-cta-link" href="' + copy.href + '">' + esc(copy.cta) + ' →</a>';
    var main = document.querySelector('main');
    if (main && main.parentNode) main.parentNode.insertBefore(card, main.nextSibling); else document.body.appendChild(card);
    setTimeout(function () { card.classList.add('is-visible'); }, 20);

    // Wide screens: step aside while something a visitor can use is under the card.
    var due = false;
    function covers() {
      due = false;
      if (getComputedStyle(card).position !== 'fixed' || card.contains(document.activeElement)) { card.classList.remove('is-aside'); return; }
      var c = card.getBoundingClientRect(), hit = false;
      document.querySelectorAll('main a[href],main button,main input,main select,main textarea,main summary,main video,main iframe,main [tabindex="0"],footer a[href],footer button').forEach(function (el) {
        if (hit) return;
        var r = el.getBoundingClientRect();
        if (r.width && r.right > c.left && r.left < c.right && r.bottom > c.top && r.top < c.bottom) hit = true;
      });
      card.classList.toggle('is-aside', hit);
    }
    function look() { if (!due) { due = true; requestAnimationFrame(covers); } }
    window.addEventListener('scroll', look, { passive: true });
    window.addEventListener('resize', look);
    covers();

    function dismiss(ev) {
      if (ev) { ev.preventDefault(); ev.stopPropagation(); }
      try { sessionStorage.setItem('pai_pilot_cta_dismissed', '1'); } catch (e) {}
      card.classList.remove('is-visible');
      card.classList.add('is-dismissing');
      setTimeout(function () { if (card && card.parentNode) card.parentNode.removeChild(card); }, 260);
      document.removeEventListener('keydown', onKey);
      window.removeEventListener('scroll', look);
      window.removeEventListener('resize', look);
    }
    function onKey(e) { if (e.key === 'Escape' && card.contains(document.activeElement)) dismiss(e); }
    card.querySelector('.pai-pilot-cta-close').addEventListener('click', dismiss);
    document.addEventListener('keydown', onKey);
  }

  function start() { setTimeout(show, 6000); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
