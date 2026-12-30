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

  function load() {
    try { var t = window.sessionStorage.getItem(KEY); return t ? core.restore(t) : core.fresh(); }
    catch (e) { return memory ? core.restore(memory) : core.fresh(); }
  }
  function save(s) {
    var t = core.keep(s);
    try { window.sessionStorage.setItem(KEY, t); } catch (e) { memory = t; }
    state = s;
  }
  function clear() {
    try { window.sessionStorage.removeItem(KEY); } catch (e) { /* nothing kept */ }
    memory = null; state = core.fresh();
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
  }

  /* ---------- screens ---------- */
  function start() {
    return [
      el('h1', { text: 'Try the patient portal', tabindex: '-1' }),
      p('This is a made-up practice with made-up people. Look around as a patient or as a guardian. You do not sign in, and you type nothing.'),
      p('Nothing you do here is sent anywhere. It is forgotten when you close this tab or press Reset.'),
      el('div', { 'class': 'pd-grid' },
        el('section', { 'class': 'pd-card', 'aria-labelledby': 'pd-as-patient' },
          el('h2', { id: 'pd-as-patient', text: fictional('Alex Sample') + ', a patient' }),
          p('See a released test result with the practice’s explanation, a result that is still waiting, a visit summary, messages and appointment openings.'),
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
    if (who.role === 'guardian') {
      out.push(el('section', { 'class': 'pd-note', 'aria-labelledby': 'pd-not-yours' },
        el('h2', { id: 'pd-not-yours', text: 'Not included in your access' }),
        p('Test results and messages. The practice decides what a guardian may see. One staff member proposes it and a different one approves it.')));
    }
    return out;
  }
  function card(title, line, to) {
    return el('section', { 'class': 'pd-card' }, el('h2', { text: title }), p(line), link('Open ' + title.toLowerCase(), '#/' + to, 'pd-btn pd-btn--link'));
  }

  function results() {
    var out = [el('h1', { text: 'Results', tabindex: '-1' })];
    core.results(state).forEach(function (r) {
      if (r.status === 'released') {
        out.push(el('section', { 'class': 'pd-card' }, el('h2', { text: r.name }),
          p('Released ' + ago(r.daysAgo) + ' by ' + fictional(r.releasedBy) + '.'),
          link('Open the ' + r.name + ' result', '#/results/' + r.id, 'pd-btn pd-btn--link')));
      } else {
        out.push(el('section', { 'class': 'pd-card pd-card--waiting' }, el('h2', { text: r.name }),
          p('Not released yet.', 'pd-state'),
          p('Your clinician reviews a result before it is released to you. Nothing about this result is shown until then.')));
      }
    });
    return out;
  }

  function result(id) {
    var got = core.open(state, 'results', id);
    if (!got.ok) return refused(got, 'results');
    var r = got.item;
    return [
      el('h1', { text: r.name, tabindex: '-1' }),
      p('Released ' + ago(r.daysAgo) + ' by ' + fictional(r.releasedBy) + ', ' + fictional(DATA.practice.name) + '.'),
      el('dl', { 'class': 'pd-facts' },
        el('dt', { text: 'Your result' }), el('dd', { text: r.value }),
        el('dt', { text: 'The lab’s usual range' }), el('dd', { text: r.range }),
        el('dt', { text: 'Reading' }), el('dd', { text: r.reading })),
      el('section', { 'class': 'pd-card', 'aria-labelledby': 'pd-says' },
        el('h2', { id: 'pd-says', text: 'What your practice says' }),
        r.explanation.map(function (t) { return p(t); }),
        p('Signed: ' + fictional(r.releasedBy), 'pd-small')),
      el('section', { 'class': 'pd-note', 'aria-labelledby': 'pd-sees' },
        el('h2', { id: 'pd-sees', text: 'Who can see this result' }),
        el('ul', null,
          el('li', { text: 'You.' }),
          el('li', { text: 'The staff of your practice who are involved in your care.' }),
          el('li', { text: 'A guardian, only if your practice has approved that. In this demonstration the guardian cannot see results.' }))),
      p('A made-up result for a made-up person. It is not medical information.', 'pd-small'),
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
      ['Alex Sample, patient', 'Own released result, own visit summary, own messages, appointments', 'A result that is not released; anybody else’s record'],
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
        el('li', { text: 'What you choose is remembered in this browser tab only. Reset, Exit or closing the tab clears it.' }),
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
      p('Everything you chose here has been cleared from this tab.'),
      el('p', { 'class': 'pd-row' }, link('Start again', '#/', 'pd-btn pd-btn--link'), link('Patients and families guide', GUIDE, 'pd-btn pd-btn--plain'))
    ];
  }

  function refused(got, back) {
    var title = got.why === 'not-released' ? 'This result has not been released yet'
      : got.why === 'not-covered' ? 'This is not included in your access'
      : 'We could not find that in this record';
    var text = got.why === 'not-released' ? 'Your clinician reviews a result before it is released to you. Nothing about it is shown until then.'
      : got.why === 'not-covered' ? 'The practice decides what a guardian may see. This part of the record has not been approved for you.'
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

  document.getElementById('pd-reset').addEventListener('click', function () {
    clear(); say('Reset. Everything you chose has been cleared.'); go('start');
  });
  document.getElementById('pd-exit').addEventListener('click', function () {
    clear(); say('You have left the demonstration.'); go('left');
  });
  window.addEventListener('hashchange', function () { state = load(); render(true); });
  window.addEventListener('pageshow', function (e) { if (e.persisted) { state = load(); render(false); } });
  document.documentElement.className += ' pd-js';
  render(false);
})();
