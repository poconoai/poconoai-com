/* evidence-exercise.js (W-573, 2026-12-31): the steps behind "what was found, used and left out", small enough to read.
   It is NOT the Sentinel Node and contains no AI. It matches words by the rules written below, so everybody gets the same result.
   In a terminal, with evidence-exercise.js and evidence-exercise.json in one folder:   node evidence-exercise.js            */
(function (root) {
  var SMALL = ['a', 'an', 'the', 'did', 'does', 'do', 'is', 'are', 'was', 'were', 'which', 'what', 'of', 'to', 'in', 'on', 'for', 'and', 'by', 'has', 'have'];
  function word(w) { return w.replace(/^completes$|^completed$/, 'complete').replace(/^recorded$/, 'record').replace(/^allergies$/, 'allergy').replace(/^visits$/, 'visit'); }
  function words(t) { return (t.toLowerCase().match(/[a-z0-9]+/g) || []).map(word).filter(function (w) { return SMALL.indexOf(w) < 0; }); }
  var RELATED = { pt: ['physical', 'therapy'] };                                       // rule 3

  /* 1. A paper is found when it holds at least 60 of 100 of the question's words.
     2. Papers are ranked by how many words they hold; with the same number, the newer one comes first.
     3. "PT" counts for "physical therapy", but only half.
     4. The draft uses the first two. Everything after that is left out, and the list says so.
     5. When one paper says "completed" and another says "not completed", the draft is held, also when one of the two was left out. */
  function run(papers, question, restored) {
    var q = words(question).filter(function (w, i, a) { return a.indexOf(w) === i; }), found = [];
    papers.forEach(function (p) {
      var have = words(p.text), direct = 0, related = 0;
      q.forEach(function (w) { if (have.indexOf(w) >= 0) direct++; else if (Object.keys(RELATED).some(function (k) { return have.indexOf(k) >= 0 && RELATED[k].indexOf(w) >= 0; })) related += 0.5; });
      if ((direct + related) / q.length >= 0.6) found.push({ id: p.id, title: p.title, date: p.date, text: p.text, score: direct + related, related: related > 0 });
    });
    found.sort(function (a, b) { return b.score - a.score || (a.date < b.date ? 1 : -1); });
    found.forEach(function (f, i) { f.used = i < 2 || (restored || []).indexOf(f.id) >= 0; f.why = f.used ? (i < 2 ? 'used in the draft' : 'put back by a person') : 'left out: ranked after the first two' + (f.related ? '; found only by related wording' : ''); });
    var says = function (f) { return /not completed/i.test(f.text) ? 'no' : /patient completed/i.test(f.text) ? 'yes' : ''; };
    var conflict = found.some(function (f) { return says(f) === 'yes'; }) && found.some(function (f) { return says(f) === 'no'; });
    var used = found.filter(function (f) { return f.used; });
    return { question: question, found: found, conflict: conflict,
      draft: used.length ? used.map(function (f) { return '"' + best(f.text, q) + '" [' + f.id + ']'; }).join(' ') : '',
      status: !found.length ? 'REFUSED: nothing in these papers answers this. That does not mean that it did not happen.' : conflict ? 'HELD: two papers disagree. A person has to decide.' : 'READY for a person to read. It is not approved.' };
  }
  function best(text, q) { var s = text.match(/[^.]+\./g).map(function (x) { return x.trim(); }), n = function (x) { var h = words(x); return q.filter(function (w) { return h.indexOf(w) >= 0 || (h.indexOf('pt') >= 0 && RELATED.pt.indexOf(w) >= 0); }).length; }; return s.slice().sort(function (a, b) { return n(b) - n(a) || s.indexOf(a) - s.indexOf(b); })[0]; }

  function sha(t) {
    if (typeof require === 'function' && typeof module === 'object') return Promise.resolve(require('crypto').createHash('sha256').update(t, 'utf8').digest('hex'));
    return root.crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)).then(function (b) { return Array.prototype.map.call(new Uint8Array(b), function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); });
  }
  /* each entry's fingerprint covers the entry and the fingerprint before it */
  function chain(entries) { return entries.reduce(function (p, e, i) { return p.then(function (list) { var prev = i ? list[i - 1].hash : '0'.repeat(64), body = JSON.stringify([i + 1, e.at, e.who, e.what, prev]); return sha(body).then(function (h) { list.push({ no: i + 1, at: e.at, who: e.who, what: e.what, prev: prev, hash: h }); return list; }); }); }, Promise.resolve([])); }
  function verify(list) { return chain(list).then(function (again) { for (var i = 0; i < list.length; i++) if (again[i].hash !== list[i].hash) return i + 1; return 0; }); }

  function all(data) {
    return data.cases.map(function (c) {
      var r = run(data.papers.filter(function (p) { return (c.missing || []).indexOf(p.id) < 0; }), c.question, c.restored), e = c.expected;
      var got = { status: r.status.split(':')[0].split(' ')[0], used: r.found.filter(function (f) { return f.used; }).map(function (f) { return f.id; }), left_out: r.found.filter(function (f) { return !f.used; }).map(function (f) { return f.id; }) };
      return { name: c.name, result: r, got: got, right: JSON.stringify(got) === JSON.stringify({ status: e.status, used: e.used, left_out: e.left_out }) };
    });
  }
  var api = { run: run, chain: chain, verify: verify, all: all };
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
    if (require.main === module) {
      var data = JSON.parse(require('fs').readFileSync(require('path').join(__dirname, 'evidence-exercise.json'), 'utf8')), ok = true;
      all(data).forEach(function (x) { ok = ok && x.right; console.log((x.right ? 'as expected  ' : 'DIFFERENT    ') + x.name + '\n    ' + x.result.question + '\n    draft: ' + (x.result.draft || '(none)') + '\n    ' + x.result.status); x.result.found.forEach(function (f) { console.log('      ' + f.id + '  ' + f.score + '  ' + f.why); }); });
      chain(data.audit).then(function (l) { var h = l[l.length - 1].hash; ok = ok && h === data.audit_fingerprint; console.log((h === data.audit_fingerprint ? 'as expected  ' : 'DIFFERENT    ') + 'fingerprint of the audit example: ' + h); process.exit(ok ? 0 : 1); });
    }
  } else root.evidenceExercise = api;
})(typeof window === 'object' ? window : globalThis);
