# -*- coding: utf-8 -*-
"""🧮 분석기 실경로 ↔ 웹 내부티어 대조 (2026-12-18 앱·웹 산식 통일)

분석기를 창 없이 불러(tests/_analyzer_headless.py) 같은 xlsx 를 **실제 분석기 경로**로 돌린다:
  update_hof_stats() → compute_tier_assessment() / _sibguiwol_aram_roster()
시트 읽기(gspread·gviz CSV)만 xlsx 로 바꿔 끼우고, 웹은 tests/web_replay 로 index.html 을 재생한다.

  python3 tests/tier_eval_app_path_test.py                 # 합성 시트(가짜 닉네임) — 라벨·추정티어·칭호 100% 일치를 요구
  python3 tests/tier_eval_app_path_test.py --xlsx 시트.xlsx --report out.json
      # 실제 시트 스냅샷 — 일치율만 잰다(사람 묶기·탭 읽기 차이까지 포함한 실측). 저장소에 스냅샷·결과를 올리지 말 것.
"""
import argparse, asyncio, csv, datetime as dt, io, json, os, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'web_replay'))
os.environ['TZ'] = 'Asia/Seoul'
time.tzset()
_TMP_APPDATA = tempfile.mkdtemp(prefix='appdata_')
os.environ['APPDATA'] = _TMP_APPDATA            # 분석기가 저장소 안에 SquadAnalyzer/ 를 만들지 않게

NOW = '2026-11-27T18:30:00'
fails = []


def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)


def _cell(v):
    if v is None: return ''
    if isinstance(v, dt.datetime): return v.strftime('%Y-%m-%d %H:%M')
    if isinstance(v, dt.date): return v.isoformat()
    if isinstance(v, float) and v.is_integer(): return str(int(v))
    return str(v)


def load_tabs(xlsx):
    from openpyxl import load_workbook
    wb = load_workbook(xlsx, read_only=True, data_only=True)
    tabs = {}
    for ws in wb.worksheets:
        rows = [[_cell(c) for c in r] for r in ws.iter_rows(values_only=True)]
        while rows and not any(rows[-1]): rows.pop()
        tabs[ws.title] = rows
    return tabs


class FakeWS:
    def __init__(self, title, rows): self.title, self._rows = title, rows
    def get_all_values(self): return [list(r) for r in self._rows]


class FakeSS:
    def __init__(self, tabs): self.tabs = tabs
    def worksheets(self): return [FakeWS(t, r) for t, r in self.tabs.items()]
    def worksheet(self, t):
        if t not in self.tabs: raise KeyError(t)
        return FakeWS(t, self.tabs[t])


def run_app(xlsx, now_iso):
    from _analyzer_headless import load_analyzer
    S = load_analyzer()
    tabs = load_tabs(xlsx)
    S.global_spreadsheet = FakeSS(tabs)
    S.get_sheet_data_cached = lambda ws, force=False, prefer_service=False: ws.get_all_values()
    def fcsv(doc_id, gid=None, sheet=None, headers=None, timeout=20):
        rows = tabs.get(sheet) or []
        b = io.StringIO(); csv.writer(b).writerows(rows); return b.getvalue()
    S._fetch_public_csv = fcsv
    S._PEAK_SEASONS_CACHE = None
    S._DEPARTED_CACHE.update({"t": 0.0, "set": set()})
    S.global_alt_map.clear()
    S._apply_link_account_rows(tabs.get('LINK_ACCOUNT') or [])
    if tabs.get('CLAN_TIERS'): S.load_clan_tiers(tabs['CLAN_TIERS'])
    if tabs.get('CLAN_POSITIONS'): S.load_clan_positions(tabs['CLAN_POSITIONS'])
    S.load_bot_token = lambda *a, **k: None            # 마스터 티어표 동기화(네트워크) 끄기
    fixed = time.mktime(time.strptime(now_iso, '%Y-%m-%dT%H:%M:%S'))
    real_time = time.time
    time.time = lambda: fixed                           # 웹 --now 와 같은 시각(최근 30일 판정)
    try:
        S.update_hof_stats(force=True)
        rift, _ = S.compute_tier_assessment()
        aram, _ = S.compute_tier_assessment("hof_aram", "aram")
        aram_roster = S._sibguiwol_aram_roster()
    finally:
        time.time = real_time
    return {"rift": {a["name"]: a for a in rift}, "aram": {a["name"]: a for a in aram}, "aram_roster": aram_roster}


def compare(web, app, cat):
    names = sorted(set(web) | set(app))
    both = [n for n in names if n in web and n in app]
    ev = [n for n in both if web[n].get('label') not in (None, '표본부족')]
    lab = [n for n in ev if web[n].get('label') != app[n].get('label')]
    impl = [n for n in ev if (web[n].get('implTier') or None) != (app[n].get('implTier') or None)]
    tw = {n: web[n].get('title') for n in names if n in web and web[n].get('title')}
    ta = {n: app[n].get('title') for n in names if n in app and app[n].get('title')}
    return {"web_n": len(web), "app_n": len(app), "only_web": [n for n in names if n not in app],
            "only_app": [n for n in names if n not in web], "evaluated": len(ev), "label_mismatch": lab,
            "impl_mismatch": impl, "title_same": tw == ta, "title_web": tw, "title_app": ta}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xlsx')
    ap.add_argument('--src', default=os.path.join(REPO, 'index.html'))
    ap.add_argument('--now', default=None)
    ap.add_argument('--report')
    a = ap.parse_args()
    import replay as R
    synth = not a.xlsx
    now = a.now or NOW
    if synth:
        import tier_eval_parity_test as P
        td = tempfile.mkdtemp(prefix='tierapp_')
        xlsx = os.path.join(td, 'sheet.xlsx'); P.build_with_aram(xlsx)
    else:
        xlsx = a.xlsx
    res = await R.replay(a.src, xlsx=xlsx, now=now, cats=('rift', 'aram'), shots=False, quiet=True, timeout_s=600)
    app = run_app(xlsx, now)
    rep = {}
    for cat in ('rift', 'aram'):
        web = {p['name']: p for p in res[cat]['players']}
        c = compare(web, app[cat], cat); rep[cat] = c
        same = c['evaluated'] - len(c['label_mismatch'])
        msg = '[%s] 라벨 일치 %d/%d (%.1f%%) · 추정티어 불일치 %d · 칭호 %s · 인원 웹 %d/앱 %d' % (
            cat, same, c['evaluated'], 100.0 * same / max(1, c['evaluated']), len(c['impl_mismatch']),
            '같음' if c['title_same'] else '다름', c['web_n'], c['app_n'])
        if synth:
            ok(not c['label_mismatch'] and not c['impl_mismatch'] and c['title_same'] and not c['only_web'] and not c['only_app'],
               msg + ('' if not c['label_mismatch'] else ' %s' % c['label_mismatch'][:4]))
        else:
            print('  ' + msg)
    web_aram = [None] * 12
    for p in res['aram']['players']:
        t = p.get('title') or ''
        if t.startswith('상현 '): web_aram[int(t[3:]) - 1] = p['name']
        elif t.startswith('하현 '): web_aram[6 + int(t[3:]) - 1] = p['name']
    web_aram = [x or '' for x in web_aram]
    if synth:
        ok(app['aram_roster'] == web_aram, '[aram] _sibguiwol_aram_roster 12인 = 웹 칼바람 상현·하현 %s' % (app['aram_roster'],))
    else:
        print('  [aram] 십이귀월 12인 %s' % ('같음' if app['aram_roster'] == web_aram else '다름'))
    if a.report:
        json.dump(rep, open(a.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if synth:
        print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails))
        sys.exit(1 if fails else 0)


if __name__ == '__main__':
    asyncio.run(main())
