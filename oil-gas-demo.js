/* Oil & Gas Industrial Edition page (v444, unchanged in v445): "watch a comparison get pulled".
   An illustration that follows the product's own rule, with fictional numbers. It sends nothing anywhere, stores
   nothing, and needs no other file. The sentences in the amber box are the product's own. */
(function () {
  'use strict';
  var root = document.getElementById('og-demo');
  if (!root) { return; }
  var TIMES = [0, 5, 10, 15, 20, 30];
  var CURVES = { A: [1800, 1950, 2080, 2040, 2010, 2000], B: [1800, 2060, 2310, 2230, 2160, 2120] };
  var KINDS = { event: 'Things that happen', fix: 'What people do about it', sign: 'Review' };
  root.innerHTML =
    '<div class="og-demo-side"><h3 id="og-demo-do">What happens at the well?</h3><p class="og-hint" data-og="hint"></p>' +
    '<p class="og-mini" data-og="mini" aria-hidden="true"></p>' +
    '<div class="og-acts" data-og="acts" role="group" aria-labelledby="og-demo-do"></div>' +
    '<p><button type="button" class="og-reset" data-og="reset">Start again</button></p>' +
    '<h4 class="og-log-h" id="og-demo-log">What has happened</h4><ol class="og-log" data-og="log" aria-labelledby="og-demo-log"></ol></div>' +
    '<div class="og-screen" role="region" aria-label="The case page, as the product shows it">' +
    '<p class="og-band">SYNTHETIC TRAINING DATA &middot; every site, tag and number here is fictional</p>' +
    '<p class="og-rule">Document review only. No equipment action authorized.</p>' +
    '<h3 class="og-case">Bring well 7-2H on line: test separator pressure</h3>' +
    '<div aria-live="polite" aria-atomic="true"><p class="og-chips" data-og="chips"></p><div data-og="why"></div><p class="og-review" data-og="review"></p></div>' +
    '<div data-og="chart"></div><p class="og-study" data-og="study"></p></div>';
  var el = {};
  ['hint', 'mini', 'acts', 'reset', 'log', 'chips', 'why', 'review', 'chart', 'study'].forEach(function (k) { el[k] = root.querySelector('[data-og="' + k + '"]'); });
  var s, clock;

  function esc(t) { return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function key() { return [s.choke, s.studyFor, s.rev, s.confirmed, s.stale, s.dispute].join('|'); }
  function note(text) {
    var h = Math.floor(clock / 60), m = clock % 60;
    s.log.unshift([(h < 10 ? '0' : '') + h + ':' + (m < 10 ? '0' : '') + m, text]);
    clock += 5;
  }
  function has(who) { var k = key(); return s.signed.some(function (x) { return x.who === who && x.key === k; }); }
  function reasons() {
    var r = [];
    if (!s.confirmed) { r.push(['Nobody qualified has confirmed where this study came from', 'A qualified reviewer, other than the importer, confirms its source.']); }
    if (s.studyFor !== s.choke) { r.push(['CHK-702 has been replaced or revised since the study', 'A study of CHK-702 as it is now.']); }
    if (s.stale) { r.push(['The latest reading of CHK-702 position is 95 minutes old; the study allows 90', 'A reading of CHK-702 position from the last 90 minutes.']); }
    if (s.dispute === 'open') { r.push(['A field note disputes the indicated position of CHK-702', 'A documented resolution by a qualified person, then a matching study.']); }
    if (s.dispute === 'resolved') { r.push(['The disagreement was resolved after this study was made', 'A study made from the conditions found when it was resolved.']); }
    return r;
  }
  var ACTS = [
    { kind: 'event', label: 'The choke is replaced under the same tag', sub: 'Sand erosion. A larger trim goes on.',
      when: function () { return s.choke === 'A'; },
      run: function () { s.choke = 'B'; note('Choke CHK-702 is replaced with a larger trim, under the same tag (revision B).'); } },
    { kind: 'event', label: 'A technician disputes the indicated position', sub: '\u201CThe stem scale does not match the screen.\u201D',
      when: function () { return s.dispute === 'none'; },
      run: function () { s.dispute = 'open'; note('Field note: the indicated position of CHK-702 is disputed.'); } },
    { kind: 'event', label: 'The position reading goes stale', sub: 'No new reading for 95 minutes.',
      when: function () { return !s.stale; },
      run: function () { s.stale = true; note('The latest position reading is now 95 minutes old.'); } },
    { kind: 'fix', label: 'A fresh position reading arrives', sub: '',
      when: function () { return s.stale; },
      run: function () { s.stale = false; note('A new position reading is brought in.'); } },
    { kind: 'fix', label: 'A qualified person documents what was found', sub: 'Not the person who wrote the note.',
      when: function () { return s.dispute === 'open'; },
      run: function () { s.dispute = 'resolved'; note('A qualified reviewer records the resolution, with the document that shows it.'); } },
    { kind: 'fix', label: 'Bring in a study made for things as they are now', sub: 'From your own simulator. The box simulates nothing.',
      when: function () { return s.studyFor !== s.choke || s.dispute === 'resolved'; },
      run: function () {
        s.rev += 1; s.studyFor = s.choke; s.confirmed = false;
        if (s.dispute === 'resolved') { s.dispute = 'none'; }
        note('Study ST-F7-001 revision ' + s.rev + ' is brought in, made for choke revision ' + s.choke + '.');
      } },
    { kind: 'fix', label: 'A second person confirms where the study came from', sub: 'Never the person who brought it in.',
      when: function () { return !s.confirmed; },
      run: function () { s.confirmed = true; note('The source of revision ' + s.rev + ' is confirmed by a qualified reviewer.'); } },
    { kind: 'sign', label: 'Erin, engineering reviewer, records her review', sub: '',
      when: function () { return !reasons().length && !has('Erin'); },
      run: function () { s.signed.push({ who: 'Erin', key: key() }); note('Erin records: the document is reviewed.'); } },
    { kind: 'sign', label: 'Ravi, independent reviewer, records his review', sub: '',
      when: function () { return !reasons().length && !has('Ravi'); },
      run: function () { s.signed.push({ who: 'Ravi', key: key() }); note('Ravi records: the document is reviewed.'); } }
  ];

  function chart(vals, current) {
    var W = 560, H = 250, L = 52, R = 16, T = 30, B = 40, lo = 1700, hi = 2400;
    function x(t) { return L + (W - L - R) * t / 30; }
    function y(v) { return T + (H - T - B) * (hi - v) / (hi - lo); }
    var peak = 0, i;
    for (i = 1; i < vals.length; i++) { if (vals[i] > vals[peak]) { peak = i; } }
    var diff = vals[peak] - 1800;
    var out = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Test separator pressure in kPag over 30 minutes. The baseline stays at 1800. ' +
      'The alternative reaches ' + vals[peak] + ', a largest difference of plus ' + diff + ' at minute ' + TIMES[peak] + '.">';
    [1800, 2000, 2200, 2400].forEach(function (v) {
      out += '<line class="og-grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '"/><text class="og-tick" text-anchor="end" x="' + (L - 8) + '" y="' + (y(v) + 4) + '">' + v + '</text>';
    });
    TIMES.forEach(function (t) { out += '<text class="og-tick" text-anchor="middle" x="' + x(t) + '" y="' + (H - B + 18) + '">' + t + '</text>'; });
    out += '<text class="og-tick" text-anchor="middle" x="' + (L + (W - L - R) / 2) + '" y="' + (H - 6) + '">minutes from the snapshot &#183; kPag</text>';
    out += '<line class="og-base" x1="' + x(0) + '" x2="' + x(30) + '" y1="' + y(1800) + '" y2="' + y(1800) + '"/>';
    out += '<polyline class="og-alt" points="' + TIMES.map(function (t, n) { return x(t).toFixed(1) + ',' + y(vals[n]).toFixed(1); }).join(' ') + '"/>';
    TIMES.forEach(function (t, n) { out += '<circle class="og-dot" r="3.6" cx="' + x(t).toFixed(1) + '" cy="' + y(vals[n]).toFixed(1) + '"/>'; });
    out += '<text class="og-peak" x="' + (x(TIMES[peak]) + 8) + '" y="' + (y(vals[peak]) - 9) + '">largest difference +' + diff + ' at minute ' + TIMES[peak] + '</text></svg>';
    return (current ? '' : '<p class="og-histnote">Historical study. Not a current comparison.</p>') +
      '<div class="og-chart' + (current ? '' : ' og-chart--hist') + '">' + out + '</div>';
  }

  function hint(r, count, lapsed) {
    if (r.length) { return 'The page says what evidence is needed. Do the next thing on the list.'; }
    if (lapsed && count < 2) { return 'The earlier reviews stopped counting when something they rested on changed. They have to be made again.'; }
    if (count >= 2) { return s.choke === 'A' ? 'Reviewed. Now replace the choke and watch what happens to both reviews.' : 'Reviewed, on the inputs as they are now. Change anything and it starts again.'; }
    if (count === 1) { return 'One of two. A second, different reviewer is needed.'; }
    return 'Try this: let both reviewers record a review, then replace the choke.';
  }

  function render(first) {
    var r = reasons(), current = !r.length, k = key();
    var count = s.signed.filter(function (x) { return x.key === k; }).length, lapsed = s.signed.length - count;
    var standing = current && count >= 2 ? 'Reviewed' : 'In review';
    el.chips.innerHTML = '<span class="og-chip">' + standing + '</span> <span class="og-chip ' + (current ? 'og-chip--current' : 'og-chip--withheld') +
      (first ? '' : ' og-flash') + '">' + (current ? 'Current comparison' : 'Comparison withheld') + '</span>';
    el.why.innerHTML = current ? '' : '<div class="og-why"><h4>Comparison withheld</h4><p>The study below is not shown as a current prediction, because:</p><ul>' +
      r.map(function (x) { return '<li><strong>' + esc(x[0]) + '.</strong><span>Evidence needed: ' + esc(x[1]) + '</span></li>'; }).join('') +
      '</ul><p><strong>Next step for a person:</strong> get the evidence named above. A note alone does not clear a conflict.</p></div>';
    el.review.innerHTML = 'Standing: <strong>' + standing + '</strong>. ' + count + ' of 2 required reviews are recorded for the inputs as they are now.' +
      (lapsed ? ' <strong>' + lapsed + ' earlier decision' + (lapsed === 1 ? '' : 's') + ' no longer count' + (lapsed === 1 ? 's' : '') + '</strong>, because something they rested on has changed since.' : '') +
      (current ? '' : ' The comparison is withheld, so it cannot be marked reviewed.');
    el.chart.innerHTML = chart(CURVES[s.studyFor], current);
    el.study.textContent = 'Study ST-F7-001 revision ' + s.rev + ', made for choke revision ' + s.studyFor + '. ' +
      (s.confirmed ? 'Source confirmed by a second person.' : 'Source not confirmed yet.') + ' Choke fitted now: revision ' + s.choke + '.';
    el.hint.textContent = hint(r, count, lapsed);
    /* on a phone the case page is below the buttons, so the result of a press is also shown right here */
    el.mini.innerHTML = '<span class="og-chip ' + (current ? 'og-chip--current' : 'og-chip--withheld') + (first ? '' : ' og-flash') + '">' +
      (current ? 'Current comparison' : 'Comparison withheld') + '</span><span>' + count + ' of 2 reviews count' +
      (lapsed ? '; ' + lapsed + ' no longer count' + (lapsed === 1 ? 's' : '') : '') + '</span>';
    el.acts.innerHTML = '';
    var last = '';
    ACTS.forEach(function (a) {
      if (!a.when()) { return; }
      if (a.kind !== last) {
        var head = document.createElement('span');
        head.className = 'og-kind'; head.textContent = KINDS[a.kind]; el.acts.appendChild(head); last = a.kind;
      }
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'og-act'; b.setAttribute('data-kind', a.kind);
      b.innerHTML = esc(a.label) + (a.sub ? '<small>' + esc(a.sub) + '</small>' : '');
      b.addEventListener('click', function () { a.run(); render(false); var next = el.acts.querySelector('button'); if (next) { next.focus({ preventScroll: true }); } });
      el.acts.appendChild(b);
    });
    el.log.innerHTML = s.log.map(function (x) { return '<li><time>' + x[0] + ' UTC</time>' + esc(x[1]) + '</li>'; }).join('');
  }

  function start(first) {
    s = { choke: 'A', studyFor: 'A', rev: 1, confirmed: true, stale: false, dispute: 'none', signed: [], log: [] };
    clock = 15 * 60;
    note('Study ST-F7-001 revision 1 is on file, made for choke revision A. Its source is confirmed.');
    render(first);
  }
  el.reset.addEventListener('click', function () { start(true); var next = el.acts.querySelector('button'); if (next) { next.focus({ preventScroll: true }); } });
  start(true);
}());
