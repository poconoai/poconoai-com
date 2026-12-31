#!/usr/bin/env node
/* tools/test_patient_demo.js: the rules of the fictional patient portal (patient-demo/), tested without a browser.
   Who may open what, what a guardian is not shown, that nothing of a withheld result or of another person's chart
   is in the files a visitor receives, and that the page cannot contact a server. Ends with 1 when a rule is broken. */
'use strict';
const fs = require('fs'), path = require('path');
const dir = path.join(__dirname, '..', 'patient-demo');
const DATA = require(path.join(dir, 'demo-data.js')), CORE = require(path.join(dir, 'demo-core.js'));
const core = CORE.make(DATA);
let n = 0, bad = 0;
function ok(what, cond) { n++; if (!cond) { bad++; console.log('NOT OK  ' + what); } }
const fresh = core.fresh(), alex = core.enter(fresh, 'alex'), morgan = core.enter(fresh, 'morgan');

// who can be entered as
ok('a fresh visit has nobody entered', core.person(fresh) === null && core.sections(fresh).length === 0);
ok('the patient can be entered as', core.person(alex).id === 'alex');
ok('the guardian can be entered as', core.person(morgan).id === 'morgan');
ok('the unrelated patient cannot be entered as', core.person(core.enter(fresh, 'casey')) === null);
ok('an unknown name cannot be entered as', core.person(core.enter(fresh, 'admin')) === null);

// the patient
ok('the patient has all four sections', core.sections(alex).join() === 'results,notes,messages,appointments');
ok('the patient opens the released result', core.open(alex, 'results', 'r-a1c').ok === true);
ok('the patient is told the withheld result is not released', core.open(alex, 'results', 'r-thyroid').why === 'not-released');
ok('the refusal of a withheld result carries no value', !('item' in core.open(alex, 'results', 'r-thyroid')));
ok('the list names the withheld result without values', core.results(alex).filter(r => r.status === 'withheld').every(r => !('value' in r) && !('range' in r) && !('explanation' in r)));
ok('the patient opens the visit note', core.open(alex, 'notes', 'n-checkup').ok === true);

// W-548: waiting, released, corrected
const vitd = core.open(alex, 'results', 'r-vitd');
ok('the patient opens the corrected result', vitd.ok === true && vitd.item.status === 'released');
ok('a corrected result names the report it replaces, its date, its number and the reason', vitd.item.corrects.daysAgo > vitd.item.daysAgo && !!vitd.item.corrects.value && !!vitd.item.corrects.why && vitd.item.corrects.value !== vitd.item.value);
ok('only the corrected result says that it replaces another', core.results(alex).filter(r => r.corrects).length === 1);
ok('the refusal of a waiting result gives its name and nothing else', Object.keys(core.open(alex, 'results', 'r-thyroid')).sort().join() === 'name,ok,why');
ok('the guardian is refused the corrected result', core.open(morgan, 'results', 'r-vitd').why === 'not-covered');

// separation from another chart: the same answer as for something that does not exist
ok('another patient’s result is "not found"', core.open(alex, 'results', 'r-casey').why === 'not-found');
ok('another patient’s note is "not found"', core.open(alex, 'notes', 'n-casey').why === 'not-found');
ok('something that does not exist is "not found" too', core.open(alex, 'results', 'r-nothing').why === 'not-found');
ok('the patient’s lists hold only the patient’s own', core.results(alex).concat(core.notes(alex)).every(x => x.patient === 'alex'));
ok('the guardian is not shown another chart either', core.open(morgan, 'notes', 'n-casey').why === 'not-found' && core.open(morgan, 'results', 'r-casey').why === 'not-found');
ok('nobody entered opens nothing', core.open(fresh, 'results', 'r-a1c').why === 'not-entered');
ok('an unknown kind of record is "not found"', core.open(alex, 'billing', 'x').why === 'not-found');

// the guardian sees fewer items
ok('the guardian has fewer sections than the patient', core.sections(morgan).join() === 'notes,appointments');
ok('the guardian is refused the released result', core.open(morgan, 'results', 'r-a1c').why === 'not-covered');
ok('the guardian is refused the withheld result without learning its state', core.open(morgan, 'results', 'r-thyroid').why === 'not-covered');
ok('the guardian’s result list is empty', core.results(morgan).length === 0);
ok('the guardian’s message list is empty', core.messages(morgan).length === 0);
ok('the guardian opens the visit note of the patient', core.open(morgan, 'notes', 'n-checkup').ok === true);
ok('the guardian cannot send a message', core.send(morgan, 'p-question') === morgan);
ok('the guardian sees the openings', core.openings(morgan).length === DATA.openings.length);

// W-547: the grant itself
const g = core.access(alex);
ok('the patient sees who else was given part of the record', g.length === 1 && g[0].id === 'morgan');
ok('the grant names what the guardian can and cannot open, and that is what the rules do', g[0].can.join() === core.sections(morgan).join() && g[0].cannot.join() === 'results,messages');
ok('the grant has a start in the past and an end in the future', g[0].grantedDaysAgo > 0 && g[0].endsInDays > 0);
ok('the guardian sees only the own grant', core.access(morgan).length === 1 && core.access(morgan)[0].id === 'morgan');
ok('nobody entered sees no grant', core.access(fresh).length === 0);

// messages: only from the list, never twice
const sent = core.send(alex, 'p-question');
ok('a message from the list is added', sent.sent.length === 1 && core.messages(sent).length === core.messages(alex).length + 1);
ok('the added message is marked as kept in the demonstration', core.messages(sent).some(m => m.from === 'you' && m.kept === true));
ok('the same message twice changes nothing', core.send(sent, 'p-question') === sent);
ok('a text that is not on the list is not accepted', core.send(alex, 'My name is Pat and my number is 555') === alex);
ok('sending does not change the earlier state', alex.sent.length === 0);

// appointments: one request, never a duplicate
const asked = core.request(alex, 'o-2');
ok('a request shows the words asked for', core.openings(asked).find(o => o.id === 'o-2').status === 'Awaiting practice confirmation.');
ok('asking again changes nothing', core.request(asked, 'o-2') === asked);
ok('a second opening cannot be asked for while one waits', core.request(asked, 'o-1') === asked && core.openings(asked).find(o => o.id === 'o-1').blocked === true);
ok('an opening that does not exist cannot be asked for', core.request(alex, 'o-99') === alex);
ok('a request can be withdrawn', core.withdraw(asked).request === null);
ok('the guardian may ask for a visit', core.request(morgan, 'o-1').request === 'o-1');

// a second visitor, and what is kept in the tab
ok('a second visitor starts clean', JSON.stringify(core.fresh()) === JSON.stringify({ v: 1, persona: null, sent: [], request: null }));
ok('what is kept can be read back', JSON.stringify(core.restore(core.keep(asked))) === JSON.stringify(asked));
for (const junk of ['', 'x', '{}', '{"v":2}', '{"v":1,"persona":"casey","sent":[],"request":null}', '{"v":1,"persona":"admin","sent":[],"request":null}',
  '{"v":1,"persona":"alex","sent":["hello"],"request":null}', '{"v":1,"persona":"alex","sent":["p-question","p-question"],"request":null}',
  '{"v":1,"persona":"alex","sent":[],"request":"o-99"}', '{"v":1,"persona":null,"sent":["p-question"],"request":null}',
  '{"v":1,"persona":"morgan","sent":["p-question"],"request":null}', '{"v":1,"persona":"alex","sent":"p-question","request":null}'])
  ok('tampered memory is thrown away: ' + junk.slice(0, 44), JSON.stringify(core.restore(junk)) === JSON.stringify(core.fresh()));

// what a visitor's browser receives
const files = ['index.html', 'demo.css', 'demo-data.js', 'demo-core.js', 'demo-ui.js'].map(f => [f, fs.readFileSync(path.join(dir, f), 'utf8')]);
const all = files.map(f => f[1]).join('\n');
const withheld = DATA.results.find(r => r.id === 'r-thyroid'), other = DATA.results.find(r => r.id === 'r-casey');
ok('the withheld result has no value in the files', !('value' in withheld) && !('range' in withheld) && !('explanation' in withheld) && !('reading' in withheld));
ok('the other chart has no value in the files', !('value' in other) && !('explanation' in other) && DATA.notes.find(x => x.id === 'n-casey').body.length === 0);
const html = files[0][1];
ok('the page shows the notice word for word', html.includes(CORE.BANNER) && CORE.BANNER === 'Fictional demonstration. Please do not enter personal information.');
ok('the page forbids contacting a server', /connect-src 'none'/.test(html) && /default-src 'none'/.test(html) && /form-action 'none'/.test(html));
ok('the page allows scripts and styles only from itself', /script-src 'self'/.test(html) && /style-src 'self'/.test(html) && !/unsafe-inline|unsafe-eval/.test(html));
ok('the page asks search engines to stay away', /<meta name="robots" content="noindex">/.test(html));
ok('the page has no place to type and no upload', !/<textarea|<input(?![^>]*type=["']?radio)|type=["']?(text|file|email|tel|password|search|number)/i.test(all.replace(/el\('input', \{ type: 'radio'/g, '')));
ok('no script asks the network for anything', !/\bfetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket|EventSource|\.src\s*=|import\s*\(/.test(files.slice(2).map(f => f[1]).join('\n')));
ok('nothing is loaded from another website', !/(?:src|href)=["']https?:\/\/(?!poconoai\.com\/patients\.html)/.test(html) && !/url\(\s*["']?https?:/.test(files[1][1]));
ok('nothing is written into the page as raw HTML', !/innerHTML|outerHTML|insertAdjacentHTML|document\.write/.test(files[4][1]));
ok('nothing is kept beyond the tab', !/localStorage|indexedDB|document\.cookie/.test(all));
ok('reset and exit are on the page', /id="pd-reset"/.test(html) && /id="pd-exit"/.test(html));
ok('reset and exit stand at the end of a screen too', (html.match(/data-do="reset"/g) || []).length === 2 && (html.match(/data-do="exit"/g) || []).length === 2);
ok('the way back to the guide stands before the portal and clears the visit', html.indexOf('class="pd-leave" href="/patients.html"') < html.indexOf('class="pd-brand"') && /each\('\.pd-leave', function \(\) \{ clear\(\); \}\)/.test(files[4][1]));
ok('entering as another person starts clean', JSON.stringify(core.enter(core.send(asked, 'p-question'), 'morgan')) === JSON.stringify(morgan));
ok('no real names of the company’s people are in the demonstration', !/Marcus|Micah|O.Dell|Kesarwani/.test(all));

console.log(bad ? `${bad} of ${n} rules broken` : `all ${n} rules of the fictional patient portal hold`);
process.exit(bad ? 1 : 0);
