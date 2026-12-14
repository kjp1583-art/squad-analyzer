// node tests/td_pending_log_test.js
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const src = fs.readFileSync(path.join(__dirname, '../towerdef_godot/keyart.js'), 'utf8');
const code = src.slice(src.indexOf('var LPEND ='), src.indexOf('// ── 키아트 덮개'));
const storage = new Map();
const pending = () => JSON.parse(storage.get('td_log_pend') || '[]');

function visit() {
  const requests = [];
  const window = {};
  vm.runInNewContext(code, {
    window,
    localStorage: { getItem: k => storage.get(k), setItem: (k, v) => storage.set(k, v) },
    dcUser: () => ({ token: 'test-only' }),
    setTimeout: fn => fn(),
    api: (url, body) => new Promise(resolve => requests.push({ url, body, resolve }))
  });
  return { submit: window.td_log, requests };
}

async function test() {
  const first = visit();
  first.submit('{"wave":10}');
  const rid = first.requests[0].body.log.rid;
  assert.ok(rid);
  assert.deepEqual(pending(), [{ wave: 10, rid }]);

  // 첫 요청의 응답을 받기 전에 탭을 닫고 다시 방문한다.
  const next = visit();
  assert.equal(next.requests[0].url, '/td/log');
  assert.equal(next.requests[0].body.log.rid, rid);
  next.requests[0].resolve({ ok: false, code: 'busy' });
  await new Promise(setImmediate);
  assert.deepEqual(pending(), [{ wave: 10, rid }]);

  const retry = visit();
  retry.submit({ wave: 20 });
  retry.requests[0].resolve({ ok: true });
  await new Promise(setImmediate);
  assert.deepEqual(pending().map(r => r.wave), [20]);
  for (const wave of [30, 40, 50]) retry.submit({ wave });
  retry.requests[1].resolve({ ok: false, code: 'net' });
  await new Promise(setImmediate);
  assert.deepEqual(pending().map(r => r.wave), [30, 40, 50]);
}
test().then(() => console.log('PASS'), e => { console.error(e); process.exitCode = 1; });
