// 브장신 배구 온라인 — 직결(P2P) 중 서버 백업 요청이 한 번 막혀도 따라잡는지 (2026-12-13 「서버 응답 없음」 20회 끊김)
// 예전: 직결 중엔 1초에 한 번만 백업하는데, 한 번 실패하면 밀린 입력이 120프레임을 넘고 서버가 120 초과 요청을 통째로 거절(bad) →
//       밀린 양이 줄지 않아 매 요청 실패 → 20초 뒤 끊김(+서버는 조용하다고 보고 기권패).
// 가짜 서버는 「옛 서버」 규칙(120 초과 = bad)을 그대로 따른다 — 새 웹은 옛 서버에서도 살아야 한다.
// 사용: node tests/brjvolley_backlog_test.js
const path = require('path');
require(path.join(__dirname, '..', 'brjvolley.js'));
const N = require(path.join(__dirname, '..', 'brjvolley_net.js'));
const m_p2p = (r) => r.p2p === 'on';
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('PASS', m); } else { fail++; console.log('FAIL', m); } };

function run(failAt, failN, ms) {
  return new Promise(res => {
    const srv = []; let calls = 0, bad = 0, maxLen = 0, t0 = 0;
    const fetch = async (u, o) => {
      const b = JSON.parse(o.body); calls++;
      if (!u.endsWith('/vb/sync')) return { json: async () => ({ ok: true }) };
      if (t0 && Date.now() - t0 > failAt && failN > 0) { failN--; throw new Error('blip'); }       // 요청 한 번(또는 몇 번) 유실
      maxLen = Math.max(maxLen, b.inputs.length);
      if (b.inputs.length > 120) { bad++; return { json: async () => ({ ok: false, code: 'bad' }) }; }
      for (let k = 0; k < b.inputs.length; k++) { const f = b.from + k; if (f < srv.length) continue; if (f > srv.length) break; srv.push(b.inputs[k]); }
      return { json: async () => ({ ok: true, state: 'play', got: srv.length, opp: [], opp_from: b.ack, sig: [], sig_next: 0 }) };
    };
    N.NET.P2P = false;
    const m = N.Match({ api: 'x', token: 't', room: 'r', side: 0, seed: 7, target: 99, fetch, onEnd: (i) => { m._endKind = i.kind; } });
    m.p2p.state = 'on'; m.status.p2p = 'on';                // 직결 중(입력은 직결로 오고, 서버는 1초에 한 번 백업만)
    m.start(); m.begin(); t0 = Date.now();
    let maxFails = 0;
    const iv = setInterval(() => {
      const f = m.G.s.t; for (let k = 0; k < 3; k++) if (m.opIn[f + k] === undefined) m.opIn[f + k] = 0;   // 상대 입력은 직결로 제때 온다
      m.dcLastAt = performance.now();                      // 직결이 살아 있다(조용하면 서버 중계로 되돌아가 버린다)
      m.tick(() => 0); maxFails = Math.max(maxFails, m.status.fails);
    }, 1000 / 60);
    setTimeout(() => { clearInterval(iv); m.stop(); res({ p2p: m.p2p.state, srv: srv.length, mine: m.myIn.length, bad, maxLen, maxFails, fails: m.status.fails, end: m._endKind, calls }); }, ms);
  });
}

(async () => {
  let r = await run(1e9, 0, 4000);
  ok(r.fails === 0 && r.bad === 0, `막힘 없음 — 실패 0 (${JSON.stringify(r)})`);
  ok(r.calls <= 8 && m_p2p(r), `직결 중엔 서버 백업이 1초에 한 번 꼴 (${r.calls}회)`);
  r = await run(1500, 1, 7000);
  ok(r.bad === 0 && r.maxLen <= 120, `한 번 유실 뒤에도 120 초과를 보내지 않는다 (최대 ${r.maxLen})`);
  ok(r.fails === 0 && !r.end, `한 번 유실 뒤 실패 카운터가 0 으로 돌아온다 (최대 ${r.maxFails}, 지금 ${r.fails})`);
  ok(r.mine - r.srv <= 80, `서버가 받은 입력이 다시 따라잡는다 (밀림 ${r.mine - r.srv})`);
  r = await run(1500, 3, 9000);
  ok(r.bad === 0 && r.fails === 0 && r.mine - r.srv <= 80, `세 번 연속 유실(약 3초)도 회복 (${JSON.stringify(r)})`);
  console.log(fail ? `${fail} FAIL` : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
