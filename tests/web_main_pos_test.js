// 🧭 주 포지션 = '가장 많이 뛴 포지션' 시험 — index.html 의 _computeMainPos 만 떼어 가짜 데이터로 돌린다.
//   사용: node tests/web_main_pos_test.js
//   [2026-11-30 사장님 「설정된 포지션이 아니라 가장많이 플레이한 포지션으로」]
const fs = require('fs');
const s = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const a = s.indexOf('function _computeMainPos(');
if (a < 0) { console.log('FAIL _computeMainPos 없음'); process.exit(1); }
const b = s.indexOf('\n}\n', a);
if (b < 0) { console.log('FAIL _computeMainPos 끝을 찾지 못함'); process.exit(1); }
const src = s.slice(a, b + 3);

let fails = 0;
const ok = (c, msg) => { console.log((c ? '  ok   ' : '  FAIL ') + msg); if (!c) fails++; };

const POS_ORDER = { "탑": 0, "정글": 1, "미드": 2, "원딜": 3, "서폿": 4 };
const POS_LIST = ["탑", "정글", "미드", "원딜", "서폿"];
const LANE_ALIAS = { '탑솔': '탑', '정굴': '정글', '바텀': '원딜', '서포터': '서폿' };
const laneOfPos = p => {
  const k = String(p || '').trim();
  if (LANE_ALIAS[k]) return LANE_ALIAS[k];
  return Object.prototype.hasOwnProperty.call(POS_ORDER, k) ? POS_LIST[POS_ORDER[k]] : '';
};
const row = (pos, day, res) => ({ '포지션': pos, '날짜': day, '결과': res || '승리' });

let DECL = {};                                    // 설정 포지션(CLAN_POSITIONS)
let DATA = {};
// 함수 안에서 _MAIN_POS 를 새로 대입하므로, 감싸서 그 지역 변수를 돌려 받는다
function compute() {
  const body = 'let _MAIN_POS=new Map();\n' + src + '\n_computeMainPos();\nreturn _MAIN_POS;';
  const posDecl = nm => DECL[nm] ? { main: DECL[nm], sub: '' } : null;
  const fn = new Function('PLAYERS_ALL', 'laneOfPos', 'POS_LIST', 'posDecl', body);
  return fn(new Map(Object.entries(DATA)), laneOfPos, POS_LIST, posDecl);
}

// ① 설정은 탑인데 실제로는 미드만 뛴다 → 미드
DECL = { '부포#T': '탑' };
DATA = { '부포#T': [...Array(8)].map((_, i) => row('미드', '2026-11-' + String(i + 1).padStart(2, '0'))) };
ok(compute().get('부포#T') === '미드', '① 설정(탑)보다 많이 뛴 미드를 주 포지션으로');

// ② 설정과 실제가 같으면 그대로
DECL = { '같음#T': '정글' };
DATA = { '같음#T': [...Array(5)].map((_, i) => row('정글', '2026-11-0' + (i + 1))) };
ok(compute().get('같음#T') === '정글', '② 설정·실제가 같으면 정글');

// ③ 설정이 없으면 당연히 최다 플레이
DECL = {};
DATA = { '설정없음#T': [row('원딜', '2026-11-01'), row('원딜', '2026-11-02'), row('탑', '2026-11-03')] };
ok(compute().get('설정없음#T') === '원딜', '③ 설정이 없으면 최다 플레이 포지션');

// ④ 동률이면 최근에 뛴 쪽
DECL = { '동률#T': '탑' };
DATA = { '동률#T': [row('탑', '2026-11-01'), row('탑', '2026-11-02'), row('서폿', '2026-11-03'), row('서폿', '2026-11-20')] };
ok(compute().get('동률#T') === '서폿', '④ 2:2 동률이면 최근에 뛴 서폿(설정 탑이어도)');

// ⑤ 판수·최근이 모두 같으면 POS_LIST 순서로 고정(탑 → 서폿)
DECL = { '완전동률#T': '서폿' };
DATA = { '완전동률#T': [row('서폿', '2026-11-05'), row('탑', '2026-11-05'), row('탑', '2026-11-05'), row('서폿', '2026-11-05')] };
ok(compute().get('완전동률#T') === '탑', '⑤ 완전 동률은 탑→서폿 순서로 고정');

// ⑥ 라인이 잡히는 판이 없으면 설정 포지션
DECL = { '선언만#T': '서폿' };
DATA = { '선언만#T': [row('선택안함', '2026-11-01'), row('', '2026-11-02'), row('?', '2026-11-03')] };
ok(compute().get('선언만#T') === '서폿', '⑥ 뛴 포지션이 없을 때만 설정 포지션');

// ⑦ 설정도 없고 라인도 없으면 값이 없다
DECL = {};
DATA = { '무명#T': [row('선택안함', '2026-11-01')] };
ok(!compute().has('무명#T'), '⑦ 설정·기록 둘 다 없으면 주 포지션 없음');

// ⑧ 결과 대기·무효 판은 세지 않는다
DECL = {};
DATA = { '대기#T': [row('탑', '2026-11-01', '결과 대기'), row('탑', '2026-11-02', '무효'), row('미드', '2026-11-03')] };
ok(compute().get('대기#T') === '미드', '⑧ 결과 대기·무효 판은 포지션 집계에서 뺀다');

// ⑨ 별칭 포지션(탑솔·바텀)도 같은 라인으로 묶는다
DECL = {};
DATA = { '별칭#T': [row('탑솔', '2026-11-01'), row('탑솔', '2026-11-02'), row('탑솔', '2026-11-03'), row('원딜', '2026-11-04')] };
ok(compute().get('별칭#T') === '탑', '⑨ 탑솔 같은 별칭도 탑으로 묶어 센다');

// ⑩ 날짜 없는 옛 기록도 판수로는 센다
DECL = {};
DATA = { '날짜없음#T': [row('서폿'), row('서폿'), row('미드', '2026-11-28')] };
ok(compute().get('날짜없음#T') === '서폿', '⑩ 날짜 없는 판도 판수에 센다');

console.log(fails ? 'FAIL ' + fails : 'ALL PASS');
process.exit(fails ? 1 : 0);
