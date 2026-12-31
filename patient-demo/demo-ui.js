/* Fictional patient portal: the page. It builds every screen from demo-data.js by the rules in demo-core.js.
   It reads and writes nothing but this browser tab's own memory, and it never contacts a server:
   the page's content security policy forbids it (connect-src 'none'). */
(function () {
  'use strict';
  var DATA = window.PD_DATA, CORE = window.PD_CORE;
  if (!DATA || !CORE) { return; }
  var core = CORE.make(DATA);
  var KEY = 'pd-state-v1';
  var memory = null;                                   // used when the browser gives no tab storage
  var NAMES = { results: 'Results', notes: 'Visit notes', messages: 'Messages', appointments: 'Appointments' };
  var GUIDE = document.body.getAttribute('data-guide') || 'https://poconoai.com/patients.html';

  /* When the browser refuses to keep anything for this tab, the page itself remembers, until it is closed. The page's
     own memory counts first: some browsers let a page read the tab's storage but not write to it. */
  function load() {
    if (memory) return core.restore(memory);
    try { var t = window.sessionStorage.getItem(KEY); return t ? core.restore(t) : core.fresh(); }
    catch (e) { return core.fresh(); }
  }
  function save(s) {
    var t = core.keep(s);
    try { window.sessionStorage.setItem(KEY, t); memory = null; }
    catch (e) { memory = t; try { window.sessionStorage.removeItem(KEY); } catch (e2) { /* nothing kept */ } }
    state = s;
  }
  function clear() {
    memory = null; state = core.fresh();
    try { window.sessionStorage.removeItem(KEY); } catch (e) { /* nothing kept */ }
  }
  var state = load();

  /* ---------- small helpers ---------- */
  function el(tag, attrs) {
    var n = document.createElement(tag), i, k;
    if (attrs) for (k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) {
      if (k === 'text') n.textContent = attrs[k];
      else if (k === 'on') { for (var ev in attrs.on) n.addEventListener(ev, attrs.on[ev]); }
      else if (attrs[k] === true) n.setAttribute(k, '');
      else if (attrs[k] !== false && attrs[k] != null) n.setAttribute(k, attrs[k]);
    }
    for (i = 2; i < arguments.length; i++) {
      var c = arguments[i];
      if (c == null || c === false) continue;
      if (Array.isArray(c)) c.forEach(function (x) { if (x) n.appendChild(typeof x === 'string' ? document.createTextNode(x) : x); });
      else n.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    }
    return n;
  }
  function p(text, cls) { return el('p', { text: text, 'class': cls || null }); }
  function link(text, href, cls) { return el('a', { href: href, text: text, 'class': cls || null }); }
  function button(text, fn, cls) { return el('button', { type: 'button', text: text, 'class': cls || 'pd-btn', on: { click: fn } }); }
  function weekday(d) { while (d.getDay() === 0 || d.getDay() === 6) d.setDate(d.getDate() + 1); return d; }
  function dayAhead(n) {
    var d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + n);
    return weekday(d).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' });
  }
  function day(n) { var d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + n); return d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }); }
  function words(list) { return list.map(function (s) { return NAMES[s].toLowerCase(); }).join(' and '); }
  function ago(n) { return n <= 0 ? 'today' : n === 1 ? 'yesterday' : n + ' days ago'; }
  function fictional(name) { return name + ' (fictional)'; }
  var said = '';
  function say(text) { said = text; }

  /* ---------- the frame around every screen ---------- */
  function frame() {
    var who = core.person(state), sub = core.subject(state);
    var line = document.getElementById('pd-who');
    line.textContent = !who ? 'Nobody has entered yet.'
      : who.role === 'guardian'
        ? fictional(who.name) + ', guardian with limited access to the record of ' + fictional(DATA.people[sub].name)
        : fictional(who.name) + ', patient';
    var nav = document.getElementById('pd-nav');
    nav.textContent = '';
    if (who) {
      var here = route().name;
      var items = [['home', 'Home']].concat(core.sections(state).map(function (s) { return [s, NAMES[s]]; }));
      var ul = el('ul', null);
      items.forEach(function (it) {
        var a = link(it[1], '#/' + it[0]);
        if (here === it[0]) a.setAttribute('aria-current', 'page');
        ul.appendChild(el('li', null, a));
      });
      nav.appendChild(ul);
    }
    nav.hidden = !who;
    document.getElementById('pd-end').hidden = !who;
    document.getElementById('pd-tohome').hidden = !who || route().name === 'home';
  }

  /* ---------- screens ---------- */
  function start() {
    return [
      el('h1', { text: 'Try the patient portal', tabindex: '-1' }),
      p('This is a made-up practice with made-up people. Look around as a patient or as a guardian. You do not sign in, and you type nothing.'),
      p('Nothing you do here is sent anywhere. Press Exit or Reset to clear it.'),
      el('div', { 'class': 'pd-grid' },
        el('section', { 'class': 'pd-card', 'aria-labelledby': 'pd-as-patient' },
          el('h2', { id: 'pd-as-patient', text: fictional('Alex Sample') + ', a patient' }),
          p('See a released test result, a corrected one, one that is still waiting, a visit summary, messages and appointment openings.'),
          button('Enter as the fictional patient', function () { save(core.enter(state, 'alex')); say('You are now looking at the portal as Alex Sample, a fictional patient.'); go('home'); }, 'pd-btn pd-btn--main')),
        el('section', { 'class': 'pd-card', 'aria-labelledby': 'pd-as-guardian' },
          el('h2', { id: 'pd-as-guardian', text: fictional('Morgan Sample') + ', a guardian' }),
          p('A guardian sees only what the practice has approved. Here that is visit summaries and appointments, and nothing else.'),
          button('Enter as the fictional guardian', function () { save(core.enter(state, 'morgan')); say('You are now looking at the portal as Morgan Sample, a fictional guardian with limited access.'); go('home'); }))),
      el('p', { 'class': 'pd-row' }, link('How this demonstration works', '#/how', 'pd-btn pd-btn--plain'))
    ];
  }

  function home() {
    var who = core.person(state), sub = DATA.people[core.subject(state)];
    var out = [el('h1', { text: 'Hello, ' + who.name.split(' ')[0] + '.', tabindex: '-1' })];
    out.push(p(who.role === 'guardian'
      ? 'You are looking at the record of ' + fictional(sub.name) + ' as a guardian. ' + fictional(DATA.practice.name) + ' has approved part of the record for you.'
      : 'This is your record at ' + fictional(DATA.practice.name) + '.'));
    var grid = el('div', { 'class': 'pd-grid' });
    if (core.covers(state, 'results')) {
      var rs = core.results(state), rel = rs.filter(function (r) { return r.status === 'released'; }).length;
      grid.appendChild(card('Results', rel + ' released, ' + (rs.length - rel) + ' waiting for review', 'results'));
    }
    if (core.covers(state, 'notes')) grid.appendChild(card('Visit notes', core.notes(state).length + ' visit summary', 'notes'));
    if (core.covers(state, 'messages')) grid.appendChild(card('Messages', core.messages(state).length + ' in your inbox', 'messages'));
    if (core.covers(state, 'appointments')) grid.appendChild(card('Appointments', state.request ? CORE.AWAITING : DATA.openings.length + ' openings', 'appointments'));
    out.push(grid);
    core.access(state).forEach(function (g) {
      var own = who.role === 'guardian';
      out.push(el('section', { 'class': 'pd-note', 'aria-labelledby': 'pd-access' },
        el('h2', { id: 'pd-access', text: own ? 'What you may see' : 'Who else can see part of your record' }),
        own ? null : p(fictional(g.name) + ', your guardian.'),
        el('ul', null,
          el('li', null, el('strong', { text: 'Can open: ' }), words(g.can) + '.'),
          el('li', null, el('strong', { text: 'Cannot open: ' }), words(g.cannot) + '.'),
          el('li', null, el('strong', { text: 'Approved: ' }), day(-g.grantedDaysAgo) + '. One staff member proposed it and a different one approved it.'),
          el('li', null, el('strong', { text: 'Ends: ' }), day(g.endsInDays) + '. After that day it stops.')),
        p(own ? 'To ask for more, or to end it, call the practice. Nobody can change it here.'
              : 'To change it or end it sooner, call the practice. If somebody can still see your record after that, call again and ask for the privacy contact.')));
    });
    return out;
  }
  function card(title, line, to) {
    return el('section', { 'class': 'pd-card' }, el('h2', { text: title }), p(line), link('Open ' + title.toLowerCase(), '#/' + to, 'pd-btn pd-btn--link'));
  }

  var STATE = { waiting: 'Waiting', released: 'Released', corrected: 'Corrected' };
  function stateOf(r) { return r.status !== 'released' ? 'waiting' : r.corrects ? 'corrected' : 'released'; }
  function badge(r) { var k = stateOf(r); return el('p', { 'class': 'pd-tag pd-tag--' + k, text: STATE[k] }); }
  function whoAnswers() {
    return el('section', { 'class': 'pd-note', 'aria-labelledby': 'pd-ask' },
      el('h2', { id: 'pd-ask', text: 'Who can answer a question?' }),
      p('Your own practice. Call it, or send it a message. If you feel ill or worried, call and do not wait for an answer here. In an emergency call 911.'));
  }

  function results() {
    var out = [el('h1', { text: 'Results', tabindex: '-1' }), p('Made-up results for a made-up person. They say nothing about your own health.', 'pd-small')];
    core.results(state).forEach(function (r) {
      var k = stateOf(r);
      if (k === 'waiting') {
        out.push(el('section', { 'class': 'pd-card pd-card--waiting' }, el('h2', { text: r.name }), badge(r),
          p('Not released yet. There is no number to read here.'),
          link('Why can I not see the ' + r.name + ' result?', '#/results/' + r.id, 'pd-btn pd-btn--link')));
      } else {
        out.push(el('section', { 'class': 'pd-card' }, el('h2', { text: r.name }), badge(r),
          p((k === 'corrected' ? 'Replaces the report of ' + day(-r.corrects.daysAgo) + '. ' : '') + 'Released ' + day(-r.daysAgo) + ' by ' + fictional(r.releasedBy) + '.'),
          link('Open the ' + r.name + ' result', '#/results/' + r.id, 'pd-btn pd-btn--link')));
      }
    });
    out.push(whoAnswers());
    return out;
  }

  function waiting(name) {
    return [
      el('h1', { text: 'This result has not been released yet', tabindex: '-1' }),
      p(name + ' (fictional)', 'pd-state'),
      p('There is no number here, because the practice has not released one. Two things come first:'),
      el('ol', null, el('li', { text: 'The lab sends its final report to the practice.' }), el('li', { text: 'A clinician at the practice reads it and releases it to you.' })),
      p('Waiting says nothing about whether a result is good or bad.'),
      p('To ask when it will be ready, call your practice.'),
      whoAnswers(),
      el('p', { 'class': 'pd-row' }, link('Back to results', '#/results', 'pd-btn pd-btn--plain'))
    ];
  }

  function result(id) {
    var got = core.open(state, 'results', id);
    if (!got.ok) return got.why === 'not-released' ? waiting(got.name) : refused(got, 'results');
    var r = got.item, c = r.corrects;
    return [
      el('h1', { text: r.name, tabindex: '-1' }), badge(r),
      p('Released ' + day(-r.daysAgo) + ' by ' + fictional(r.releasedBy) + ', ' + fictional(DATA.practice.name) + '.'),
      c ? el('section', { 'class': 'pd-card pd-card--corrected', 'aria-labelledby': 'pd-replaces' },
        el('h2', { id: 'pd-replaces', text: 'This report replaces an earlier one' }),
        p('Replaced: the report of ' + day(-c.daysAgo) + '. It said ' + c.value + '. That number was wrong.'),
        p(c.why)) : null,
      el('dl', { 'class': 'pd-facts' },
        el('dt', { text: c ? 'Your corrected result' : 'Your result' }), el('dd', { text: r.value }),
        el('dt', { text: 'The lab’s usual range' }), el('dd', { text: r.range }),
        el('dt', { text: 'Reading' }), el('dd', { text: r.reading })),
      el('section', { 'class': 'pd-card', 'aria-labelledby': 'pd-says' },
        el('h2', { id: 'pd-says', text: 'What your practice says' }),
        r.explanation.map(function (t) { return p(t); }),
        p('Signed: ' + fictional(r.releasedBy), 'pd-small')),
      whoAnswers(),
      el('section', { 'class': 'pd-note', 'aria-labelledby': 'pd-sees' },
        el('h2', { id: 'pd-sees', text: 'Who can see this result' }),
        el('ul', null,
          el('li', { text: 'You.' }),
          el('li', { text: 'The staff of your practice who are involved in your care.' }),
          el('li', { text: 'A guardian, only if your practice has approved that. In this demonstration the guardian cannot see results.' }))),
      p('A made-up result for a made-up person. It is not medical information, and it says nothing about your own health.', 'pd-small'),
      el('p', { 'class': 'pd-row' }, link('Ask about this result', '#/messages', 'pd-btn pd-btn--link'), link('Back to results', '#/results', 'pd-btn pd-btn--plain'))
    ];
  }

  function notes() {
    var out = [el('h1', { text: 'Visit notes', tabindex: '-1' })];
    core.notes(state).forEach(function (n) {
      out.push(el('section', { 'class': 'pd-card' }, el('h2', { text: n.title }),
        p('Signed ' + ago(n.daysAgo) + ' by ' + fictional(n.signedBy) + '.'),
        link('Open the visit summary', '#/notes/' + n.id, 'pd-btn pd-btn--link')));
    });
    return out;
  }
  function note(id) {
    var got = core.open(state, 'notes', id);
    if (!got.ok) return refused(got, 'notes');
    var n = got.item;
    return [
      el('h1', { text: n.title, tabindex: '-1' }),
      p('Signed ' + ago(n.daysAgo) + ' by ' + fictional(n.signedBy) + ', ' + fictional(DATA.practice.name) + '.'),
      el('section', { 'class': 'pd-card' }, n.body.map(function (t) { return p(t); })),
      p('A made-up note for a made-up person. It is not medical information.', 'pd-small'),
      el('p', { 'class': 'pd-row' }, link('Back to visit notes', '#/notes', 'pd-btn pd-btn--plain'))
    ];
  }

  function messages() {
    if (!core.covers(state, 'messages')) return refused({ why: 'not-covered' }, 'home');
    var out = [el('h1', { text: 'Messages', tabindex: '-1' })];
    var list = el('ol', { 'class': 'pd-thread' });
    core.messages(state).forEach(function (m) {
      list.appendChild(el('li', { 'class': m.from === 'you' ? 'pd-msg pd-msg--you' : 'pd-msg' },
        el('p', { 'class': 'pd-small', text: (m.from === 'you' ? 'You' : fictional(DATA.practice.name)) + ', ' + ago(m.daysAgo) }),
        p(m.text),
        m.kept ? p('Kept inside this demonstration. Nothing was sent.', 'pd-state') : null));
    });
    out.push(list);
    var left = DATA.presets.filter(function (x) { return state.sent.indexOf(x.id) === -1; });
    if (!left.length) { out.push(p('You have used every message in this demonstration. Press Reset to start again.', 'pd-note')); return out; }
    var set = el('fieldset', { 'class': 'pd-card' }, el('legend', { text: 'Choose a message to send' }));
    left.forEach(function (x, i) {
      set.appendChild(el('label', { 'class': 'pd-choice' },
        el('input', { type: 'radio', name: 'pd-preset', value: x.id, checked: i === 0 }), el('span', { text: x.text })));
    });
    set.appendChild(p('You choose from this list. There is nowhere to type, so nothing personal can be entered.', 'pd-small'));
    set.appendChild(button('Send this message', function () {
      var pick = document.querySelector('input[name="pd-preset"]:checked');
      if (!pick) return;
      save(core.send(state, pick.value));
      say('Message added. It stays inside this demonstration. Nothing was sent.');
      render(true);
    }, 'pd-btn pd-btn--main'));
    out.push(set);
    return out;
  }

  function appointments() {
    var out = [el('h1', { text: 'Appointments', tabindex: '-1' }),
      p('These are openings at ' + fictional(DATA.practice.name) + '. You ask for one. The practice then confirms or declines.')];
    core.openings(state).forEach(function (o) {
      var box = el('section', { 'class': 'pd-card' + (o.status ? ' pd-card--asked' : '') },
        el('h2', { text: dayAhead(o.daysAhead) + ', ' + o.time }),
        p(o.kind + ' with ' + fictional(o.withWhom) + '.'));
      if (o.status) {
        box.appendChild(p(o.status, 'pd-state'));
        box.appendChild(p('In the real portal you would see here whether the practice confirmed or declined. In this demonstration the request goes nowhere.', 'pd-small'));
        box.appendChild(button('Withdraw this request', function () { save(core.withdraw(state)); say('Request withdrawn.'); render(true); }, 'pd-btn'));
      } else if (o.blocked) {
        box.appendChild(p('You have one request waiting. Withdraw it to ask for a different time.', 'pd-small'));
      } else {
        box.appendChild(button('Request this visit', function () {
          save(core.request(state, o.id));
          say('Visit requested. ' + CORE.AWAITING);
          render(true);
        }, 'pd-btn pd-btn--main'));
      }
      out.push(box);
    });
    return out;
  }

  function how() {
    var rows = [
      ['Alex Sample, patient', 'Own released and corrected results, own visit summary, own messages, appointments', 'A result that is not released; anybody else’s record'],
      ['Morgan Sample, guardian', 'Alex’s visit summary and appointments', 'Alex’s results and messages; anybody else’s record'],
      ['Casey Example, another patient', 'Cannot be entered as in this demonstration', 'Is never shown to Alex or Morgan']
    ];
    var table = el('table', { 'class': 'pd-table' }, el('caption', { text: 'What each made-up person can open' }),
      el('thead', null, el('tr', null, el('th', { scope: 'col', text: 'Person' }), el('th', { scope: 'col', text: 'Can open' }), el('th', { scope: 'col', text: 'Cannot open' }))));
    var body = el('tbody', null);
    rows.forEach(function (r) { body.appendChild(el('tr', null, el('th', { scope: 'row', text: r[0] }), el('td', { text: r[1] }), el('td', { text: r[2] }))); });
    table.appendChild(body);
    return [
      el('h1', { text: 'How this demonstration works', tabindex: '-1' }),
      el('ul', null,
        el('li', { text: 'Every person, record, date and message here is made up.' }),
        el('li', { text: 'You do not sign in, and there is nowhere to type.' }),
        el('li', { text: 'After this page has loaded it contacts no server. The page’s own security rules forbid it.' }),
        el('li', { text: 'What you choose is remembered in this browser tab only. Reset and Exit clear it. Some browsers can reopen a closed tab, so press Exit on a shared computer.' }),
        el('li', { text: 'It shows the idea of a patient portal. It is not connected to any practice or to any real record.' })),
      el('div', { 'class': 'pd-scroll', role: 'region', 'aria-label': 'What each made-up person can open', tabindex: '0' }, table),
      el('section', { 'class': 'pd-note', 'aria-labelledby': 'pd-real' },
        el('h2', { id: 'pd-real', text: 'Real patient access' }),
        p('Real patient access is not open yet. When it opens, a patient gets in only by an invitation from their own practice. Nobody can register themselves.')),
      el('p', { 'class': 'pd-row' }, link('Back to the start', '#/', 'pd-btn pd-btn--plain'))
    ];
  }

  function left() {
    return [
      el('h1', { text: 'You have left the demonstration.', tabindex: '-1' }),
      p('Everything you chose here has been cleared from this tab. The Back button shows nothing of it.'),
      p('For your own results or records, call your own practice.'),
      el('p', { 'class': 'pd-row' }, link('Back to the patient guide', GUIDE, 'pd-btn pd-btn--main'), link('Start again', '#/', 'pd-btn pd-btn--link'))
    ];
  }

  function refused(got, back) {
    var title = got.why === 'not-covered' ? 'This is not included in your access'
      : 'We could not find that in this record';
    var text = got.why === 'not-covered' ? 'The practice decides what a guardian may see. This part of the record has not been approved for you.'
      : 'The address may be mistyped, or it may belong to a different record. Nothing from another record is ever shown here.';
    return [el('h1', { text: title, tabindex: '-1' }), p(text),
      el('p', { 'class': 'pd-row' }, link('Back', '#/' + (core.covers(state, back) ? back : 'home'), 'pd-btn pd-btn--plain'))];
  }

  /* ---------- finding the screen ---------- */
  function route() {
    var h = (window.location.hash || '').replace(/^#\/?/, '');
    var parts = h.split('/').filter(Boolean);
    return { name: parts[0] || 'start', id: parts[1] || '' };
  }
  function go(name) {
    var want = '#/' + (name === 'start' ? '' : name);
    if (window.location.hash === want) render(true); else window.location.hash = want;
  }
  var TITLES = { start: 'Try the patient portal', home: 'Home', results: 'Results', notes: 'Visit notes', messages: 'Messages', appointments: 'Appointments', how: 'How this demonstration works', left: 'You have left' };

  function render(focus) {
    var r = route(), view;
    if (r.name === 'left' && core.person(state)) clear();      // the page that says everything is cleared makes it so, however it is reached
    var open = { start: 1, how: 1, left: 1 };
    if (!core.person(state) && !open[r.name]) { window.location.replace('#/'); return; }
    if (r.name === 'start') view = start();
    else if (r.name === 'home') view = home();
    else if (r.name === 'results') view = r.id ? result(r.id) : (core.covers(state, 'results') ? results() : refused({ why: 'not-covered' }, 'home'));
    else if (r.name === 'notes') view = r.id ? note(r.id) : (core.covers(state, 'notes') ? notes() : refused({ why: 'not-covered' }, 'home'));
    else if (r.name === 'messages') view = messages();
    else if (r.name === 'appointments') view = core.covers(state, 'appointments') ? appointments() : refused({ why: 'not-covered' }, 'home');
    else if (r.name === 'how') view = how();
    else if (r.name === 'left') view = left();
    else view = refused({ why: 'not-found' }, 'home');
    var main = document.getElementById('pd-main');
    main.textContent = '';
    view.forEach(function (n) { if (n) main.appendChild(n); });
    frame();
    document.title = (TITLES[r.name] || 'Patient portal') + ' · Fictional patient portal';
    var status = document.getElementById('pd-status');
    status.textContent = said; said = '';
    var h1 = main.querySelector('h1');
    if (focus && h1) { h1.focus(); window.scrollTo(0, 0); }
    document.body.setAttribute('data-shown', window.location.hash || '#/');   // the screen for this address is complete
  }

  function each(what, fn) { Array.prototype.forEach.call(document.querySelectorAll(what), function (n) { n.addEventListener('click', fn); }); }
  each('[data-do="reset"]', function () { clear(); say('Reset. Everything you chose has been cleared.'); go('start'); });
  each('[data-do="exit"]', function () { clear(); say('You have left the demonstration.'); go('left'); });
  each('.pd-leave', function () { clear(); });          // the way back to the guide leaves nothing behind either
  window.addEventListener('hashchange', function () { state = load(); render(true); });
  window.addEventListener('pageshow', function (e) { if (e.persisted) { state = load(); render(false); } });
  document.getElementById('pd-tohome').appendChild(link('Back to portal home', '#/home', 'pd-btn pd-btn--link'));
  document.documentElement.className += ' pd-js';
  render(false);
})();
