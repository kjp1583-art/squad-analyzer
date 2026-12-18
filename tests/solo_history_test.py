# -*- coding: utf-8 -*-
"""🗓 SOLO_RANK_HISTORY 주간 스냅샷 시험 (2026-12-18 회의 세션 18 · 사장님 승인)

  1) 순수 규칙(desktop/solo_history.py): ISO 주차 · 월 06:00 KST 정기 · 주당 멱등 · 놓친 주 보충 · 처음이면 바로(W0) · 14열
  2) 분석기 실경로: update_solo_ranks() 를 가짜 시트·가짜 Riot 응답으로 돌려
     - SOLO_RANK 는 예전과 같은 9열로 덮어쓰고(열 순서 불변) SOLO_RANK_HISTORY 엔 14열을 덧붙인다
     - 같은 주에 두 번 돌려도 한 번만 · 다음 주 월 06:00 전엔 안 쓰고 지나면 쓴다
     - Riot 전건 실패(수집 0건)면 SOLO_RANK 도 HISTORY 도 안 쓴다(기존 보호 가드)

  python3 tests/solo_history_test.py
"""
import datetime as dt, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, 'desktop'))
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='appdata_')
import solo_history as SH   # noqa: E402

fails = []


def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)


K = SH.KST
T = lambda *a: dt.datetime(*a, tzinfo=K)
tn = lambda s: str(s or '').split('#')[0].lower().replace(' ', '')

# ── 1) 순수 규칙 ──
ok(SH.iso_week(T(2026, 12, 18, 9)) == '2026-W51', 'ISO 주차 2026-12-18 = 2026-W51')
ok(SH.iso_week(T(2027, 1, 1, 9)) == '2026-W53', 'ISO 주차 연말(2027-01-01 = 2026-W53)')
ok(SH.week_due_at(T(2026, 12, 18, 9)) == T(2026, 12, 14, 6), '이번 주 정기 시각 = 월 06:00 KST')
ok(SH.next_due_after(T(2026, 12, 18, 9)) == T(2026, 12, 21, 6), '다음 정기 = 다음 월 06:00')
ok(SH.next_due_after(T(2026, 12, 21, 5, 59)) == T(2026, 12, 21, 6), '월 05:59 → 같은 날 06:00')
H = [SH.HEADER]
ok(SH.should_snapshot([], T(2026, 12, 18, 9))[0], '처음(빈 탭)이면 요일 무관 바로(W0)')
w51 = H + [['2026-12-18 09:00', '2026-W51', 'a']]
ok(not SH.should_snapshot(w51, T(2026, 12, 20, 23))[0], '같은 주 행이 있으면 다시 안 씀(멱등)')
ok(not SH.should_snapshot(w51, T(2026, 12, 21, 5, 30))[0], '다음 주 월 06:00 전엔 안 씀')
g = SH.should_snapshot(w51, T(2026, 12, 21, 6, 1))
ok(g[0] and g[1] == '정기', '월 06:01 = 정기 %s' % (g,))
g = SH.should_snapshot(w51, T(2026, 12, 23, 14))
ok(g[0] and g[1] == '보충', '월요일을 놓치면 그 주 안 다음 실행에 보충 %s' % (g,))
rows = SH.build_rows([{'name': '가나#KR1', 'riot': '가나#KR1', 'tier': 'DIAMOND', 'rank': 'II', 'lp': 40, 'wins': 30, 'losses': 20,
                       'score': 2700, 'source': 'league-v4'},
                      {'name': '가나#KR1', 'riot': 'x', 'tier': 'GOLD', 'score': 1},            # 같은 키 두 번 → 한 번만
                      {'name': '언랭#T', 'riot': '언랭#T', 'tier': 'UNRANKED', 'score': ''}], T(2026, 12, 18, 9, 5), tn)
ok(len(SH.HEADER) == 14 and SH.HEADER == ["스냅샷시각", "주차", "키", "닉네임", "롤닉", "큐", "티어", "랭크", "LP", "승", "패", "판수", "점수", "출처"],
   '열 14개 · 순서 확정안 그대로')
ok(len(rows) == 2 and all(len(r) == 14 for r in rows), '같은 사람은 한 번 · 행마다 14칸')
ok(rows[0] == ['2026-12-18 09:05', '2026-W51', '가나', '가나#KR1', '가나#KR1', 'RANKED_SOLO_5x5', 'DIAMOND', 'II', 40, 30, 20, 50, 2700, 'league-v4'],
   '값 = 원시 필드(티어·랭크·LP·승·패·판수=승+패·큐) %s' % rows[0])
ok(rows[1][6] == 'UNRANKED' and rows[1][11] == '' and rows[1][12] == '', '언랭은 판수·점수 빈칸')


# ── 2) 분석기 실경로 ──
class WS:
    def __init__(self, title, rows=None): self.title, self.rows, self.col_count, self.row_count = title, rows or [], 14, 1000
    def get_all_values(self): return [list(r) for r in self.rows]
    def clear(self): self.rows = []
    def update(self, rows): self.rows = [list(r) for r in rows]
    def append_rows(self, rows, value_input_option=None): self.rows += [list(r) for r in rows]
    def add_cols(self, n): pass
    def add_rows(self, n): pass


class SS:
    def __init__(self, tabs): self.tabs = tabs
    def worksheet(self, t):
        if t not in self.tabs: raise KeyError(t)
        return self.tabs[t]
    def add_worksheet(self, title, rows=None, cols=None):
        self.tabs[title] = WS(title); return self.tabs[title]
    def worksheets(self): return list(self.tabs.values())


from _analyzer_headless import load_analyzer   # noqa: E402
S = load_analyzer()
CN = [['게임ID', '날짜', '소환사명'], ['#1', '2026-12-10 21:00', '가나#KR1'], ['#1', '2026-12-10 21:00', '다라#KR1'],
      ['#2', '2026-12-11 21:00', '마바#KR1']]
OLD_SOLO = [['닉네임', '티어', 'LP', '솔랭승', '솔랭패', '점수', '갱신', '아이콘', '레벨'],
            ['마바#KR1', 'GOLD I', '10', '5', '5', '1800', '2026-12-11 01:00', '', '']]
tabs = {'CLASSIC_NORMAL': WS('CLASSIC_NORMAL', CN), 'SOLO_RANK': WS('SOLO_RANK', OLD_SOLO)}
S.global_spreadsheet = SS(tabs)
S.get_sheet_data_cached = lambda ws, force=False, prefer_service=False: ws.get_all_values()
S.invalidate_sheet_cache = lambda *a, **k: None
S.load_riot_key = lambda: 'test-key'
S.CLAN_TIERS.clear() if hasattr(S, 'CLAN_TIERS') and isinstance(S.CLAN_TIERS, dict) else None
S.load_clan_tiers([['닉네임', '티어'], ['가나', '2上'], ['다라', '3中'], ['마바', '1下']])
with S.gui_lock:
    S.gui_data['hof_classic'] = {'global_stats': {'전체 (ALL)': {'p1': {'name': '가나#KR1'}, 'p2': {'name': '다라#KR1'}, 'p3': {'name': '마바#KR1'}}},
                                 'aliases': {}}
S.time.sleep = lambda *a: None
RESP = {'가나#KR1': {'tier': 'DIAMOND', 'rank': 'II', 'lp': 40, 'wins': 30, 'losses': 20, 'score': 2700},
        '다라#KR1': {'tier': 'UNRANKED', 'score': None},
        '마바#KR1': None}                                      # 조회 실패 → 이전 SOLO_RANK 행 보존
S.fetch_solo_rank_by_riotid = lambda rid, key, **k: RESP.get(rid)
clock = [T(2026, 12, 18, 9, 0).timestamp()]
real_now = SH.now_kst
SH.now_kst = lambda ts=None: real_now(clock[0] if ts is None else ts)

S.update_solo_ranks()
sr = tabs['SOLO_RANK'].rows
ok(sr and sr[0] == ['닉네임', '티어', 'LP', '솔랭승', '솔랭패', '점수', '갱신', '아이콘', '레벨'], 'SOLO_RANK 열 순서 그대로(9열)')
ok(len(sr) == 4 and {r[0] for r in sr[1:]} == {'가나#KR1', '다라#KR1', '마바#KR1'}, 'SOLO_RANK 는 예전처럼 최신값 덮어쓰기(보존 행 포함)')
hist = tabs.get('SOLO_RANK_HISTORY')
hr = hist.rows if hist else []
ok(hist is not None and hr[0] == SH.HEADER, 'SOLO_RANK_HISTORY 탭이 만들어지고 머리글 14열')
ok(len(hr) == 4 and all(r[1] == '2026-W51' and r[5] == 'RANKED_SOLO_5x5' for r in hr[1:]), '첫 스냅샷(W0) 3명 · 주차·큐 %s' % hr[1:])
by = {r[3]: r for r in hr[1:]}
ok(by.get('가나#KR1', [None] * 14)[6:13] == ['DIAMOND', 'II', 40, 30, 20, 50, 2700] and by['가나#KR1'][13] == 'league-v4', '조회 성공 행 = 원시 값')
ok(by.get('마바#KR1', [''] * 14)[6:8] == ['GOLD', 'I'] and '보존' in by['마바#KR1'][13], '조회 실패 행은 이전 값 + 출처에 「보존」 표시 %s' % by.get('마바#KR1'))
clock[0] = T(2026, 12, 20, 22, 0).timestamp()
S.update_solo_ranks()
ok(len(tabs['SOLO_RANK_HISTORY'].rows) == 4, '같은 주에 다시 돌아도 덧붙이지 않음(멱등)')
clock[0] = T(2026, 12, 21, 5, 0).timestamp()
S.update_solo_ranks()
ok(len(tabs['SOLO_RANK_HISTORY'].rows) == 4, '다음 주 월 05:00(정기 시각 전)엔 안 씀')
clock[0] = T(2026, 12, 21, 6, 1).timestamp()
S.update_solo_ranks()
hr = tabs['SOLO_RANK_HISTORY'].rows
ok(len(hr) == 7 and all(r[1] == '2026-W52' for r in hr[4:]) and hr[0] == SH.HEADER and hr.count(SH.HEADER) == 1,
   '월 06:01 = 2026-W52 덧붙임(머리글은 한 번만)')
# Riot 전건 실패 + 보존할 이전 행도 없음 → 수집 0건 가드
tabs['SOLO_RANK'].rows = [OLD_SOLO[0]]
RESP.clear()
clock[0] = T(2026, 12, 28, 7, 0).timestamp()
S.update_solo_ranks()
ok(tabs['SOLO_RANK'].rows == [OLD_SOLO[0]], '수집 0건이면 SOLO_RANK 를 안 건드림(기존 가드)')
ok(len(tabs['SOLO_RANK_HISTORY'].rows) == 7, '수집 0건이면 HISTORY 도 안 씀')
# 첫 행이 머리글이 아닌 엉뚱한 탭이면 건드리지 않는다
bad = WS('SOLO_RANK_HISTORY', [['메모', '사람이 쓴 칸']])
n = SH.append_snapshot(bad, [{'name': 'a#1', 'tier': 'GOLD', 'rank': 'I', 'score': 1}], T(2026, 12, 28, 7), tn, log=lambda m: None)
ok(n == 0 and bad.rows == [['메모', '사람이 쓴 칸']], '머리글이 다른 탭은 덮어쓰지 않음')

print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails))
sys.exit(1 if fails else 0)
