"""고스트밴픽왕 v2 점수·로그 단위 테스트 — python3 desktop/coach_v2_test.py"""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import coach_v2 as V

bad = 0
def ok(n, c):
    global bad; print(('  ok   ' if c else '  FAIL ') + n); bad += (not c)

# 수축
ok('수축: 2전2승 < 20전14승 (k=10)', V.shrink(2, 2, 0.5, 10) < V.shrink(14, 20, 0.5, 10))
ok('수축: 판 0 이면 μ', abs(V.shrink(0, 0, 0.47, 10) - 0.47) < 1e-9)
ok('수축: k 클수록 평균 쪽', abs(V.shrink(4, 4, 0.5, 20) - 0.5) < abs(V.shrink(4, 4, 0.5, 5) - 0.5))
# N판 감쇠
ok('감쇠: 0번째 1.0 · H번째 0.5', V.ngame_weight(0, 40) == 1.0 and abs(V.ngame_weight(40, 40) - 0.5) < 1e-9)
ok('감쇠: H<=0 은 끔', V.ngame_weight(100, 0) == 1.0)
cnt = V.ngame_counts([('아리', 1)] * 3 + [('요네', 0)] * 50, h=20)
ok('감쇠: 최근 3판 아리가 옛 50판 요네보다 덜 무겁지는 않게 측정됨', cnt['아리'][0] > 2.8 and cnt['요네'][0] < 30)

# 밴: 밥줄 하나뿐인 상대 vs 뭘 해도 잘하는 상대
rows = [
    {'name': 'A', 'champ': '아리', 'p_show': 0.6, 'g': 30, 'w': 21},   # 아리 밥줄, 다음은 약함
    {'name': 'A', 'champ': '럭스', 'p_show': 0.2, 'g': 6, 'w': 2},
    {'name': 'B', 'champ': '제드', 'p_show': 0.6, 'g': 30, 'w': 21},   # 제드·탈론 둘 다 잘함
    {'name': 'B', 'champ': '탈론', 'p_show': 0.3, 'g': 30, 'w': 21},
]
c0 = V.ban_v2(rows, lam=0.0); c1 = V.ban_v2(rows, lam=2.0)
d = {c['c']: c for c in c1}
ok('밴: 낙폭 — 아리(대체 약함) > 제드(대체 같음 0)', d['아리']['drop'] > 0.1 and d['제드']['drop'] == 0.0)
ok('밴: λ 올리면 아리가 제드 위로', [c['c'] for c in c1].index('아리') < [c['c'] for c in c1].index('제드'))
ok('밴: 죽은 챔프 제외', '아리' not in [c['c'] for c in V.ban_v2(rows, dead=['아리'])])
two = V.ban_v2([{'name': 'A', 'champ': '아리', 'p_show': 0.5, 'g': 5, 'w': 3},
                {'name': 'B', 'champ': '아리', 'p_show': 0.5, 'g': 5, 'w': 3}])
ok('밴: 두 상대가 쓰면 등장확률 합산 1-(.5·.5)', two[0]['p'] == 0.75 and two[0]['who_e'] == 2)
ok('밴: 출력 칸', set(c1[0]) >= {'c', 's', 'p', 't', 'drop', 'n', 'ne', 'wr', 'wrs', 'conf', 'tags', 'who_e'})
weak = V.ban_v2([{'name': 'A', 'champ': '아리', 'p_show': 0.5, 'g': 2, 'w': 2}])
ok('밴: 표본 적으면 근거 약함·확신 하', '근거 약함' in weak[0]['tags'] and weak[0]['conf'] == '하')
ok('밴: 이상한 행은 건너뜀', V.ban_v2([{'champ': '', 'p_show': 1}, {'champ': 'x', 'p_show': 'a'}, None]) == [])

# 픽
pk = V.pick_v2([{'champ': '아리', 'g': 40, 'w': 26}, {'champ': '럭스', 'g': 10, 'w': 5}, {'champ': '제라스', 'g': 3, 'w': 3}])
ok('픽: 1위는 대체 대비 이득 > 0, 나머지는 ≤ 0', pk[0]['c'] == '아리' and pk[0]['s'] > 0 and all(c['s'] <= 0 for c in pk[1:]))
pk2 = V.pick_v2([{'champ': '아리', 'g': 40, 'w': 26}, {'champ': '럭스', 'g': 10, 'w': 5}], dead=['아리'])
ok('픽: 밴된 챔프 빠지면 남은 것이 1위', pk2[0]['c'] == '럭스')
ok('픽: 결핍 해소 가산 상한 0.06', V.pick_v2([{'champ': 'a', 'g': 0, 'w': 0}], lack={'a': 9})[0]['s'] == 0.06)

# 확신도
ok('확신도', V.conf_grade(1.0, 0.5, 20) == '상' and V.conf_grade(1.0, 0.85, 20) == '중' and V.conf_grade(1.0, 0.97, 20) == '하' and V.conf_grade(1, 0, 3) == '하')

# 로그
ln = V.log_line('ban', c1, '아리', sid='x', phase=2, turn=3, banned=['요네'])
ok('로그: 스키마 v2 필수 칸', all(k in ln for k in ('v', 'eng', 'ts', 'sid', 'mode', 'phase', 'turn', 'ally', 'enemy', 'banned', 'cands', 'actual', 'rank')) and ln['v'] == 2)
ok('로그: rank = 후보 순위', ln['rank'] == [c['c'] for c in c1].index('아리') + 1)
big = V.log_line('ban', [dict(c1[0], c='가' * 16, tags=['태그' * 10] * 6) for _ in range(10)], '')
ok('로그: 2KB 넘으면 후보를 줄인다', len(V.dumps(big).encode()) <= 2048 and json.loads(V.dumps(big))['cands'])

# 백테스트: KST 고정 · --now 재현 · JSONL
bt = os.path.join(HERE, 'coach_backtest.py')
def run(*a, env=None):
    return subprocess.run([sys.executable, bt, *a], capture_output=True, text=True, env=env, timeout=120).stdout
r1 = run('--trials', '60', '--now', '2026-12-17')
r2 = run('--trials', '60', '--now', '2026-12-17', env=dict(os.environ, TZ='UTC'))
ok('백테스트: 기준 날짜 고정하면 시간대와 무관하게 같은 수치', r1 and r1.split('(계산')[0] == r2.split('(계산')[0])
with tempfile.TemporaryDirectory() as td:
    p = os.path.join(td, 'log.jsonl')
    out = run('--trials', '40', '--now', '2026-12-17', '--log', p)
    lines = open(p, encoding='utf-8').read().splitlines()
    js = [json.loads(x) for x in lines]
    ok('백테스트: 판당 1줄 JSONL · 스키마 v2', len(lines) == 40 and all(j['v'] == 2 and j['mode'] == 'ban' and j['cands'] for j in js))
    ok('백테스트: 결과 칸(res.enemy_pick)·2KB', all('enemy_pick' in j['res'] for j in js) and max(len(x.encode()) for x in lines) <= 2048)
    ok('백테스트: v2 열 출력', 'v2-개선' in out)
print('통과' if not bad else f'실패 {bad}건'); raise SystemExit(1 if bad else 0)
