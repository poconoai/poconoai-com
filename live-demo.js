/* live-demo.js — poconoai.com v426 (2026-12-12)
 *
 * The "Try it live" links go to Pocono AI's public demonstrator, demo.yourlivingecho.com. When a visitor clicks one,
 * this script first asks that address whether it answers (one request, to /healthz, made only on a click: nothing is
 * sent when a page loads; no cookies, no referrer). If it answers, the demo opens as before. If it does not (the
 * demonstrator's server has not been updated yet), the visitor gets a short note instead of a browser error.
 * Without JavaScript, or on a middle-click or Ctrl/Cmd-click, the link simply opens.
 */
(function () {
  'use strict';
  var DEMO = 'https://demo.yourlivingecho.com';
  var WAIT_MS = 6000;

  function answers() {
    return new Promise(function (resolve) {
      var settled = false;
      function done(ok) { if (!settled) { settled = true; resolve(ok); } }
      var timer = setTimeout(function () { done(false); }, WAIT_MS);
      try {
        fetch(DEMO + '/healthz', { mode: 'no-cors', cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' })
          .then(function () { clearTimeout(timer); done(true); },
                function () { clearTimeout(timer); done(false); });
      } catch (e) { clearTimeout(timer); done(false); }
    });
  }

  function note(back) {
    var old = document.getElementById('sn-live-demo-note');
    if (old) { old.remove(); }
    var box = document.createElement('div');
    box.id = 'sn-live-demo-note';
    box.setAttribute('role', 'alertdialog');
    box.setAttribute('aria-modal', 'true');
    box.setAttribute('aria-labelledby', 'sn-live-demo-note-h');
    box.setAttribute('aria-describedby', 'sn-live-demo-note-p');
    box.style.cssText = 'position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;' +
      'background:rgba(2,8,14,0.72);padding:20px;';
    box.innerHTML =
      '<div style="max-width:460px;width:100%;background:#0b1620;border:1px solid rgba(0,194,168,0.45);border-radius:14px;' +
      'padding:24px 24px 20px;box-shadow:0 20px 60px rgba(0,0,0,0.6);font-family:system-ui,-apple-system,Segoe UI,sans-serif;">' +
      '<h2 id="sn-live-demo-note-h" style="margin:0 0 10px;color:#fff;font-size:1.25em;line-height:1.3;">Whoops &mdash; the live demo hasn&rsquo;t been set up yet.</h2>' +
      '<p id="sn-live-demo-note-p" style="margin:0 0 18px;color:#c9d6e0;line-height:1.6;">Its app server needs to be updated. ' +
      'Please try again soon, or ask for a pilot conversation and we will walk you through it.</p>' +
      '<div style="display:flex;gap:10px;flex-wrap:wrap;">' +
      '<a href="/contact.html#pilot" style="padding:10px 18px;border-radius:999px;background:#00c2a8;color:#04111a;font-weight:700;text-decoration:none;">Request a Pilot Conversation</a>' +
      '<button type="button" data-close style="padding:10px 18px;border-radius:999px;background:transparent;border:1px solid rgba(255,255,255,0.35);color:#fff;font-weight:700;cursor:pointer;font:inherit;">Close</button>' +
      '</div></div>';
    function close() {
      box.remove();
      document.removeEventListener('keydown', onKey, true);
      if (back && back.focus) { try { back.focus(); } catch (e) { /* ignore */ } }
    }
    function onKey(ev) { if (ev.key === 'Escape') { ev.preventDefault(); close(); } }
    box.addEventListener('click', function (ev) {
      if (ev.target === box || (ev.target.closest && ev.target.closest('[data-close]'))) { close(); }
    });
    document.addEventListener('keydown', onKey, true);
    document.body.appendChild(box);
    var btn = box.querySelector('[data-close]');
    if (btn) { btn.focus(); }
  }

  document.addEventListener('click', function (ev) {
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) { return; }
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
    if (!a || a.href.indexOf(DEMO + '/') !== 0) { return; }
    ev.preventDefault();
    var href = a.href;
    var tab = null;
    if (a.target === '_blank') {
      // opened now, while the click still counts as the visitor's, so no pop-up blocker stops it
      try {
        tab = window.open('about:blank', '_blank');
        if (tab) {
          tab.opener = null;
          tab.document.title = 'Opening the live demo…';
          tab.document.body.style.cssText = 'background:#0b0f13;color:#c9d6e0;font:16px system-ui,sans-serif;padding:32px;';
          tab.document.body.textContent = 'Opening the live demo…';
        }
      } catch (e) { tab = null; }
    }
    answers().then(function (ok) {
      if (ok) {
        if (tab) { tab.location.replace(href); }
        else if (a.target === '_blank') { window.open(href, '_blank', 'noopener'); }
        else { window.location.href = href; }
        return;
      }
      if (tab) { try { tab.close(); } catch (e) { /* ignore */ } }
      note(a);
    });
  }, true);
}());
