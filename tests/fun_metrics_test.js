// 🎯🚌🧪 재미 지수 3종(저격·버스·실험실) 시험 — index.html 의 P15 구간(순수 함수)을 그대로 떼어 가짜 데이터로 돌린다.
//   사용: node tests/fun_metrics_test.js
const fs = require('fs');
const s = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const m = /\/\*P15-BEGIN[\s\S]*?\/\*P15-END\*\//.exec(s);
if (!m) { console.log('FAIL P15 구간 없음'); process.exit(1); }
const F = new Function(m[0] + ';return {F3,f3BanName,f3Game,f3SideOf,targetedStats,busStats,labStats};')();
const { F3, f3BanName, f3Game, f3SideOf, targetedStats, busStats, labStats } = F;

let fails = 0;
const ok = (c, msg) => { console.log((c ? '  ok   ' : '  FAIL ') + msg); if (!c) fails++; };
let gid = 9000;

// 한 판 만들기 — parts 는 [{n:이름, side:'블루팀'|'레드팀', pos, score, res}], bans 는 {블루팀:[...], 레드팀:[...]}
function game(parts, bans) {
  const rows = [];
  for (const p of parts) rows.push({ '게임ID': '#' + gid, '소환사명': p.n, '진영': p.side,
    '챔피언': p.champ || '가렌', '포지션': p.pos || '미드', '점수': p.score == null ? '' : String(p.score),
    '결과': p.res || '', '밴': (bans && bans[p.side] && bans[p.side][0] === p.n) ? (p.ban || '밴 없음') : '밴 없음' });
  // 밴은 진영 쪽 첫 행에만 적는다(실제 시트처럼 한 행에 한 밴)
  gid++;
  return rows;
}
// 판 준비물 직접 만들기 — 사람 키 = 소환사명
function gm(o) {
  const g = f3Game(o.rows || [], null);
  g.id = '#' + (gid++);
  return g;
}
// 점수 있는 판 하나 — lower/other 는 이름, res 는 그 팀 결과
function ranked(teamScores, res, side) {
  const rows = [];
  for (const [n, sc] of teamScores) rows.push({ '소환사명': n, '진영': side || '블루팀', '점수': String(sc), '결과': res });
  return gm({ rows });
}

// ── 밴 표기 ───────────────────────────────────────────────
ok(f3BanName('리 신') === '리 신', '밴 이름은 그대로');
for (const v of ['', ' ', '-', '?', '밴 없음', '밴 안함', '승리', '패배', '무효']) ok(f3BanName(v) === '', '밴 아님: ' + JSON.stringify(v));
ok(f3BanName(null) === '', '밴 없음(null)');

// ── f3Game / f3SideOf ─────────────────────────────────────
{
  const g = gm({ rows: [
    { '소환사명': 'A', '진영': '블루팀', '점수': '20', '결과': '승리', '밴': '리 신' },
    { '소환사명': 'B', '진영': '레드팀', '점수': '18', '결과': '패배', '밴': '밴 없음' }] });
  ok(g.side['블루팀'].has('A') && g.side['레드팀'].has('B'), '진영별 참가자');
  ok(g.bans['블루팀'].has('리 신') && g.bans['레드팀'].size === 0, '진영별 밴');
  ok(g.any === true && g.res['블루팀'] === '승리' && g.res['레드팀'] === '패배', '판 결과·밴 유무');
  ok(f3SideOf(g, 'A') === '블루팀' && f3SideOf(g, 'B') === '레드팀' && f3SideOf(g, 'C') === '', 'f3SideOf');
  ok(g.sc['블루팀'].get('A') === 20, 'AI점수 숫자 변환');
}

// ── 🎯 저격지수 ───────────────────────────────────────────
{
  // 내가 뛴 8판 중 4판 상대 밴(50%), 내가 빠진 60판 중 6판 밴(10%) → +40%p
  const mine = [];
  for (let i = 0; i < 8; i++) mine.push({ '챔피언': '레넥톤', '결과': i % 2 ? '승리' : '패배' });
  for (let i = 0; i < 8; i++) mine.push({ '챔피언': '가렌', '결과': '승리' });   // 총 16판(가렌 8 · 레넥톤 8)
  const games = [];
  for (let i = 0; i < 8; i++) {
    const rows = [{ '소환사명': '나', '진영': '블루팀', '챔피언': '레넥톤', '결과': i % 2 ? '승리' : '패배' }];
    // 상대 팀은 늘 뭔가를 밴한다(밴 기록이 있는 판만 집계 대상) — 4판은 레넥톤
    rows.push({ '소환사명': '상대', '진영': '레드팀', '결과': '패배', '밴': i < 4 ? '레넥톤' : '모데카이저' });
    games.push(gm({ rows }));
  }
  for (let i = 0; i < 60; i++) {
    const rows = [{ '소환사명': '남', '진영': '블루팀', '결과': '승리' }];
    rows.push({ '소환사명': '남2', '진영': '레드팀', '결과': '패배', '밴': i < 6 ? '레넥톤' : '모데카이저' });
    games.push(gm({ rows }));
  }
  const r = targetedStats('나', mine, games);
  ok(r && Math.round(r.idx) === 40, '내 판 50% − 불참 10% = +40%p (' + (r && r.idx) + ')');
  ok(r && r.champ === '레넥톤' && r.champG === 8 && r.inG === 8 && r.outG === 60, '대표 챔프·표본 ' + JSON.stringify(r && { c: r.champ, cg: r.champG, i: r.inG, o: r.outG }));
  ok(r && Math.round(r.outR) === 10, '기준선 밴율 10% (' + (r && r.outR) + ')');

  // 판이 14판이면(문턱 15) 제외
  ok(targetedStats('나', mine.slice(0, 14), games) === null, '내전 15판 미만이면 제외');
  // 내가 빠진 판이 59판이면(문턱 60) 제외
  ok(targetedStats('나', mine, games.slice(0, 8 + 59)) === null, '불참 판 60판 미만이면 제외');
  // 주력 챔프 4판 미만은 대상 아님 — 3판짜리만 있으면 null
  const few = []; for (let i = 0; i < 20; i++) few.push({ '챔피언': '챔프' + i, '결과': '승리' });   // 챔프마다 1판
  ok(targetedStats('나', few, games) === null, '주력 챔프 4판 미만이면 제외');

  // 우리 팀 밴은 세지 않는다(상대 밴만)
  const games2 = [];
  for (let i = 0; i < 8; i++) games2.push(gm({ rows: [
    { '소환사명': '나', '진영': '블루팀', '결과': '승리', '밴': '레넥톤' },      // 내 팀이 밴
    { '소환사명': '상대', '진영': '레드팀', '결과': '패배', '밴': '모데카이저' }] }));
  for (let i = 0; i < 60; i++) games2.push(gm({ rows: [{ '소환사명': '남', '진영': '블루팀', '결과': '승리', '밴': '모데카이저' }] }));
  const r2 = targetedStats('나', mine, games2);
  ok(r2 && Math.round(r2.idx) === 0 && Math.round(r2.inR) === 0, '내 팀 밴은 저격으로 세지 않는다 (' + (r2 && r2.idx) + ')');

  // 밴 기록이 없는 판은 아예 세지 않는다
  const games3 = games.map(g => { g.any = false; return g; });
  ok(targetedStats('나', mine, games3) === null, '밴 기록 없으면 제외');
}

// ── 🚌 버스탑승지수 ───────────────────────────────────────
{
  const games = [];
  // 하위권(4등)으로 4판 — 3승 1패
  for (let i = 0; i < 4; i++) games.push(ranked([['나', 10], ['a', 30], ['b', 28], ['c', 26], ['d', 24]], i < 3 ? '승리' : '패배'));
  // 1등으로 4판 — 1패 3승
  for (let i = 0; i < 4; i++) games.push(ranked([['나', 40], ['a', 30], ['b', 28], ['c', 26], ['d', 24]], i === 0 ? '패배' : '승리'));
  // 2~3등으로 8판(집계 대상 아님, 총판수만 채움)
  for (let i = 0; i < 8; i++) games.push(ranked([['나', 30], ['a', 40], ['b', 28], ['c', 26], ['d', 24]], '승리'));
  const parts = []; for (let i = 0; i < 16; i++) parts.push({ '결과': '승리' });
  const r = busStats('나', parts, games);
  ok(r && Math.round(r.lowR) === 75 && Math.round(r.topLR) === 25, '하위권 승률 75% · 1등 패율 25% (' + JSON.stringify(r && { l: r.lowR, t: r.topLR }) + ')');
  ok(r && Math.round(r.idx) === 50, '지수 = 50%p (' + (r && r.idx) + ')');
  ok(r && r.low === 4 && r.top === 4 && r.g === 16, '표본 하위권 4 · 1등 4 · 전체 16');

  // 1등 3판이 안 되면 제외
  ok(busStats('나', parts, games.filter((g, i) => !(i >= 4 && i < 6))) === null, '1등 3판 미만이면 제외');
  // 전체 15판 미만이면 제외
  ok(busStats('나', parts.slice(0, 14), games) === null, '내전 15판 미만이면 제외');
  // 점수가 3명뿐인 팀은 순위를 매기지 않는다
  const thin = []; for (let i = 0; i < 16; i++) thin.push(ranked([['나', 10], ['a', 30], ['b', 28]], '승리'));
  ok(busStats('나', parts, thin) === null, '점수 4명 미만 팀은 순위 없음');
  // 4등과 5등을 모두 하위권으로 센다 — 5명 중 5등 3판도 하위권
  const low5 = []; for (let i = 0; i < 3; i++) low5.push(ranked([['a', 40], ['b', 30], ['c', 28], ['d', 26], ['나', 10]], '승리'));
  for (let i = 0; i < 3; i++) low5.push(ranked([['나', 40], ['a', 30], ['b', 28], ['c', 26], ['d', 24]], '패배'));
  for (let i = 0; i < 10; i++) low5.push(ranked([['나', 30], ['a', 40], ['b', 28], ['c', 26], ['d', 24]], '승리'));
  const r5 = busStats('나', parts, low5);
  ok(r5 && r5.low === 3 && Math.round(r5.lowR) === 100 && Math.round(r5.topLR) === 100, '5등도 하위권 · 1등 전패 (' + JSON.stringify(r5 && { l: r5.lowR, t: r5.topLR }) + ')');
  // 결과가 없는 판(결과 대기)은 순위 집계에서 뺀다
  ok(busStats('나', parts, [ranked([['나', 10], ['a', 30], ['b', 28], ['c', 26], ['d', 24]], '결과 대기')]) === null, '결과 대기 판은 집계 제외');
}

// ── 🧪 실험실지수 ─────────────────────────────────────────
{
  const mk = (n, uniq, extra) => {
    const rows = [];
    for (let i = 0; i < n; i++) rows.push({ '게임ID': '#' + (1000 + i), '날짜': '2026-11-' + String((i % 28) + 1).padStart(2, '0') + ' 21:00',
      '챔피언': '챔프' + (i % uniq), '결과': '승리' });
    return rows.concat(extra || []);
  };
  let r = labStats(mk(30, 24));
  ok(r && r.uniq === 24 && r.n === 30 && Math.round(r.pct) === 80, '30판 중 24챔프 = 80% (' + JSON.stringify(r) + ')');
  r = labStats(mk(20, 10));
  ok(r && r.n === 20 && Math.round(r.pct) === 50, '20판이면 실제 판수 기준 (10/20 = 50%)');
  ok(labStats(mk(14, 7)) === null, '15판 미만이면 제외');
  // 최근 30판만 — 31번째(가장 오래된) 판은 창 밖
  const old = { '게임ID': '#old', '날짜': '2026-10-01 21:00', '챔피언': '아주옛날챔프', '결과': '승리' };
  r = labStats(mk(30, 10).concat([old]));
  ok(r && r.n === 30 && r.uniq === 10, '최근 30판만 센다(31번째 옛 판 제외) ' + JSON.stringify(r));
  // 날짜 순서가 뒤섞여 있어도 최근 것부터
  const rows = mk(30, 30);
  rows.reverse();
  r = labStats(rows);
  ok(r && Math.round(r.pct) === 100, '정렬이 뒤섞여도 최근 30판');
  // 결과 대기·무효는 판수에서 뺀다
  const rows2 = mk(15, 15).concat([{ '게임ID': '#x', '날짜': '2026-11-30 21:00', '챔피언': '대기챔프', '결과': '결과 대기' }]);
  r = labStats(rows2);
  ok(r && r.n === 15 && r.uniq === 15, '결과 대기 판은 빼고 센다 ' + JSON.stringify(r));
  // '?' 챔피언은 고유 수에서 뺀다
  const rows3 = []; for (let i = 0; i < 16; i++) rows3.push({ '게임ID': '#' + i, '날짜': '2026-11-20 21:00', '챔피언': i === 0 ? '?' : '가렌', '결과': '승리' });
  r = labStats(rows3);
  ok(r && r.uniq === 1 && r.n === 16, "'?' 챔피언은 고유 수에서 제외");
}

console.log(fails ? 'FAIL ' + fails : 'ALL PASS');
process.exit(fails ? 1 : 0);
