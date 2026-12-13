// tools/test_live_demo_readiness.js — v431 (repair Phase 4): live-demo.js's readiness decision in every state, locally.
//   node tools/test_live_demo_readiness.js      exit 1 on any wrong decision
// No network: fetch is replaced by answers made here. The script is loaded as the browser would load it.
const fs = require('fs'), path = require('path'), assert = require('assert');
const listeners = [];
global.window = { open() { return null; }, location: {} };
global.document = { addEventListener(t, f) { listeners.push([t, f]); }, getElementById() { return null; } };
window.fetch = () => Promise.reject(new Error('no network in this test'));
new Function(fs.readFileSync(path.join(__dirname, '..', 'live-demo.js'), 'utf8'))();
const { readiness } = window.snLiveDemo;

const json = (status, body) => Promise.resolve({ ok: status >= 200 && status < 300, status,
  json: () => (typeof body === 'string' ? Promise.reject(new Error('not json')) : Promise.resolve(body)) });
const never = () => new Promise(() => {});
function site(statusFile, demo) {
  return (url) => url.endsWith('/demo-status.json') ? statusFile() : demo(url);
}
const cases = [
  ['no status file on the site', site(() => json(404, {}), () => json(200, { ready: true, service: 'sentinel-node' })), false, 'status_unknown'],
  ['the site says coming soon', site(() => json(200, { mode: 'soon' }), () => json(200, { ready: true, service: 'sentinel-node' })), false, 'not_live'],
  ['the demonstrator times out', site(() => json(200, { mode: 'live' }), never), false, 'timeout'],
  ['the demonstrator is unreachable (network or CORS)', site(() => json(200, { mode: 'live' }), () => Promise.reject(new TypeError('Failed to fetch'))), false, 'unreachable'],
  ['a wrong status (a proxy error page)', site(() => json(200, { mode: 'live' }), () => json(502, 'Bad gateway')), false, 'wrong_status'],
  ['not ready yet (503)', site(() => json(200, { mode: 'live' }), () => json(503, { ready: false, service: 'sentinel-node' })), false, 'wrong_status'],
  ['an unexpected answer (another program)', site(() => json(200, { mode: 'live' }), () => json(200, { ok: true })), false, 'unexpected'],
  ['an unreadable answer', site(() => json(200, { mode: 'live' }), () => json(200, '<html>')), false, 'unexpected'],
  ['ready', site(() => json(200, { mode: 'live' }), () => json(200, { ready: true, status: 'ok', service: 'sentinel-node' })), true, 'ready'],
];
(async () => {
  let failed = 0;
  for (const [name, fetcher, ok, why] of cases) {
    const started = Date.now();
    const r = await readiness(fetcher, 'https://poconoai.com', 'https://demo.example');
    try { assert.deepStrictEqual(r, { ok, why }); console.log('ok   ', name, `(${Date.now() - started} ms)`); }
    catch (e) { failed++; console.log('FAIL ', name, JSON.stringify(r)); }
  }
  assert.ok(listeners.some(([t]) => t === 'click'), 'the click handler is installed');
  console.log(failed ? `${failed} failed` : `all ${cases.length} readiness states decided correctly`);
  process.exit(failed ? 1 : 0);
})();
