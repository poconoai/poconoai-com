/* Fictional patient portal: the rules, with no page and no network in them.
   Who may open what is decided here, and tools/test_patient_demo.js tests it. */
(function (root) {
  'use strict';
  var BANNER = 'Fictional demonstration. Please do not enter personal information.';
  var AWAITING = 'Awaiting practice confirmation.';
  var SECTIONS = ['results', 'notes', 'messages', 'appointments'];
  var ENTERABLE = ['alex', 'morgan'];              // the unrelated patient can never be entered as

  function make(DATA) {
    function fresh() { return { v: 1, persona: null, sent: [], request: null }; }

    function person(state) { return state && state.persona ? DATA.people[state.persona] : null; }

    /* whose chart is on the screen: the patient's own, or the one a guardian was granted */
    function subject(state) {
      var p = person(state);
      if (!p) return null;
      return p.role === 'guardian' ? p.of : p.id;
    }

    function sections(state) {
      var p = person(state);
      if (!p) return [];
      if (p.role === 'guardian') return SECTIONS.filter(function (s) { return p.covers.indexOf(s) !== -1; });
      return SECTIONS.slice();
    }

    function covers(state, section) { return sections(state).indexOf(section) !== -1; }

    function enter(state, who) {
      if (ENTERABLE.indexOf(who) === -1) return state;
      var next = fresh(); next.persona = who; return next;
    }

    /* who else was given part of this record: a guardian learns only about their own access */
    function access(state) {
      var p = person(state), out = [], k, g;
      if (!p) return out;
      for (k in DATA.people) if (Object.prototype.hasOwnProperty.call(DATA.people, k)) {
        g = DATA.people[k];
        if (g.role !== 'guardian' || g.of !== subject(state) || (p.role === 'guardian' && g.id !== p.id)) continue;
        out.push({ id: g.id, name: g.name, can: SECTIONS.filter(function (s) { return g.covers.indexOf(s) !== -1; }),
                   cannot: SECTIONS.filter(function (s) { return g.covers.indexOf(s) === -1; }), grantedDaysAgo: g.grantedDaysAgo, endsInDays: g.endsInDays });
      }
      return out;
    }

    function byId(list, id) {
      for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
      return null;
    }

    /* One answer for "does not exist" and "belongs to somebody else": nobody learns that another chart is there. */
    function open(state, kind, id) {
      if (!person(state)) return { ok: false, why: 'not-entered' };
      var list = kind === 'results' ? DATA.results : kind === 'notes' ? DATA.notes : null;
      if (!list) return { ok: false, why: 'not-found' };
      var item = byId(list, String(id || ''));
      if (!item || item.patient !== subject(state)) return { ok: false, why: 'not-found' };
      if (!covers(state, kind)) return { ok: false, why: 'not-covered' };
      if (kind === 'results' && item.status !== 'released') return { ok: false, why: 'not-released', name: item.name };
      return { ok: true, item: item };
    }

    function mine(state, list, section) {
      if (!covers(state, section)) return [];
      var who = subject(state);
      return list.filter(function (x) { return x.patient === who; });
    }

    /* a withheld result is listed by name and state only */
    function results(state) {
      return mine(state, DATA.results, 'results').map(function (r) {
        return r.status === 'released' ? r : { id: r.id, patient: r.patient, name: r.name, status: 'withheld', daysAgo: r.daysAgo };
      });
    }
    function notes(state) { return mine(state, DATA.notes, 'notes'); }

    function messages(state) {
      if (!covers(state, 'messages')) return [];
      var from = mine(state, DATA.messages, 'messages').map(function (m) { return { from: 'practice', text: m.text, daysAgo: m.daysAgo }; });
      var sent = state.sent.map(function (id) { var p = byId(DATA.presets, id); return { from: 'you', text: p.text, daysAgo: 0, kept: true }; });
      return from.concat(sent);
    }

    /* only a sentence from the list can be sent; sending the same one twice changes nothing */
    function send(state, presetId) {
      if (!covers(state, 'messages') || !byId(DATA.presets, presetId) || state.sent.indexOf(presetId) !== -1) return state;
      var next = copy(state); next.sent.push(presetId); return next;
    }

    /* one request at a time; asking twice for the same opening changes nothing */
    function request(state, openingId) {
      if (!covers(state, 'appointments') || !byId(DATA.openings, openingId) || state.request) return state;
      var next = copy(state); next.request = openingId; return next;
    }
    function withdraw(state) {
      if (!state.request) return state;
      var next = copy(state); next.request = null; return next;
    }
    function openings(state) {
      if (!covers(state, 'appointments')) return [];
      return DATA.openings.map(function (o) {
        return { id: o.id, daysAhead: o.daysAhead, time: o.time, kind: o.kind, withWhom: o.withWhom,
                 status: state.request === o.id ? AWAITING : '', blocked: !!state.request && state.request !== o.id };
      });
    }

    function copy(state) { return { v: 1, persona: state.persona, sent: state.sent.slice(), request: state.request }; }

    /* what was kept in the browser tab is read back only if every part of it is one of ours */
    function restore(text) {
      try {
        var s = JSON.parse(text);
        if (!s || s.v !== 1) return fresh();
        if (s.persona !== null && ENTERABLE.indexOf(s.persona) === -1) return fresh();
        if (!Array.isArray(s.sent) || s.sent.length > DATA.presets.length) return fresh();
        var seen = {};
        for (var i = 0; i < s.sent.length; i++) {
          if (typeof s.sent[i] !== 'string' || !byId(DATA.presets, s.sent[i]) || seen[s.sent[i]]) return fresh();
          seen[s.sent[i]] = true;
        }
        if (s.request !== null && (typeof s.request !== 'string' || !byId(DATA.openings, s.request))) return fresh();
        var out = { v: 1, persona: s.persona, sent: s.sent.slice(), request: s.request };
        if (!out.persona && (out.sent.length || out.request)) return fresh();
        if (out.sent.length && !covers(out, 'messages')) return fresh();
        return out;
      } catch (e) { return fresh(); }
    }
    function keep(state) { return JSON.stringify(copy(state)); }

    return { fresh: fresh, enter: enter, person: person, subject: subject, access: access, sections: sections, covers: covers, open: open,
             results: results, notes: notes, messages: messages, send: send, request: request, withdraw: withdraw,
             openings: openings, restore: restore, keep: keep };
  }

  var api = { make: make, BANNER: BANNER, AWAITING: AWAITING, SECTIONS: SECTIONS };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; } else { root.PD_CORE = api; }
})(typeof self !== 'undefined' ? self : this);
