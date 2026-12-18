# -*- coding: utf-8 -*-
"""🧮 내부티어 평가 앱·웹 통일 시험 (2026-12-18 회의 세션 18 · 사장님 승인 「앱·웹 산식 통일」)

같은 합성 시트(가짜 닉네임·PUUID — tests/web_tier_reliability_test.py 의 build_xlsx)를
  · 웹: 실제 index.html 을 헤드리스 브라우저로 재생(tests/web_replay) → ASSESSMENTS
  · 앱: desktop/tier_eval.py(분석기 compute_tier_assessment 가 쓰는 한 벌)
로 계산해 **라벨·추정 티어·십이귀월 칭호가 100% 같은지**, power·종합점수가 1e-6 안에서 같은지 본다(협곡·칼바람).
그리고 index.html 의 가중치·6종 상수와 tier_eval.py 상수표가 같은지 대조한다(한쪽만 고치면 실패).

  python3 tests/tier_eval_parity_test.py [--src index.html] [--keep]
"""
import argparse, asyncio, os, re, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'web_replay'))
sys.path.insert(0, os.path.join(REPO, 'desktop'))
os.environ['TZ'] = 'Asia/Seoul'
time.tzset()
import replay as R                      # noqa: E402
import web_tier_reliability_test as W   # noqa: E402
import tier_eval as TE                  # noqa: E402

NOW = '2026-11-27T18:30:00'
fails = []


def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)


CONSTS = ['TIER_MIN_GAMES', 'TIER_MIN_EVAL', 'TIER_POW_BORDER', 'TIER_POW_URGENT', 'SHRINK_WR', 'SHRINK_AI', 'SHRINK_EVAL',
          'ASSESS_Z', 'SHRINK_SOLOWR', 'W_SOLO', 'W_AI', 'W_WR', 'W_SOLOWR', 'W_MVP', 'W_TROLL', 'TD_HALF_LIFE', 'TD_MIN_W',
          'SOLO_REL_GAMES', 'SOLO_PEAK_ONLY', 'OFFROLE_W', 'POS_MIN_PLAYERS', 'PDEV_GRACE', 'REL_GOOD_G', 'REL_GOOD_SOLO',
          'REL_GOOD_DAYS', 'REL_WEAK_G', 'REL_WEAK_SOLO', 'REL_WEAK_DAYS', 'GHOST_DAYS']


def web_consts(src):
    """index.html 의 `const A=1, B=2;` 꼴 선언에서 숫자 상수만 꺼낸다."""
    out = {}
    for m in re.finditer(r'const\s+([^;\n]+);', src):
        for part in m.group(1).split(','):
            kv = part.split('=')
            if len(kv) == 2 and re.fullmatch(r'\s*[A-Z_]+\s*', kv[0]) and re.fullmatch(r'\s*[\d.]+\s*', kv[1]):
                out.setdefault(kv[0].strip(), float(kv[1]))
    return out


def build_with_aram(path):
    """협곡 시트를 만들고 같은 판을 칼바람 탭(KIWI_KIWI)에도 복사 + 휴면(90일 무기록) 1명을 더한다."""
    W.build_xlsx(path)
    from openpyxl import load_workbook
    wb = load_workbook(path)
    ws = wb['CLASSIC_NORMAL']
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    # 휴면: 2中 티어 · 140일 전 12판(평가 대상이지만 90일 무기록 → '휴면')
    import datetime as dt
    for i in range(12):
        day = (W.LAST - dt.timedelta(days=140 + i)).isoformat() + ' 21:00'
        r = ['#H%d' % i, day, '휴면이#T', 'pu-h', '블루팀', '미드', '아리', None, '승리' if i % 2 else '패배', None,
             'v16.10', '5/3/8', 22.0, 20000.0, None, None, None, None, None]
        ws.append(r); rows.append(r)
    wb['CLAN_TIERS'].append(['휴면이', '2中'])
    k = wb.create_sheet('KIWI_KIWI')
    for r in rows: k.append(r)
    wb.save(path)


def py_players(path, tab):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    rows = list(wb[tab].iter_rows(values_only=True))
    h = list(rows[0]); ix = {c: i for i, c in enumerate(h)}
    tiers = {TE_tnorm(r[0]): str(r[1]) for r in list(wb['CLAN_TIERS'].iter_rows(values_only=True))[1:] if r[0]}
    decl = {TE_tnorm(r[0]): r[1] for r in list(wb['CLAN_POSITIONS'].iter_rows(values_only=True))[1:] if r[0]}
    solo = {}
    for r in list(wb['SOLO_RANK'].iter_rows(values_only=True))[1:]:
        w, l = int(r[3] or 0), int(r[4] or 0)
        solo[TE_tnorm(r[0])] = {'score': float(r[5]), 'wins': w, 'losses': l, 'wr': (w / (w + l) * 100) if (w + l) else None,
                                'cur': float(r[5])}
    by = {}; all_rows = []
    for r in rows[1:]:
        d = {'day': str(r[ix['날짜']] or ''), 'pos': r[ix['포지션']], 'res': r[ix['결과']], 'ev': r[ix['매치평가']],
             'gid': r[ix['게임ID']], 'score': r[ix['점수']]}
        all_rows.append(d)
        by.setdefault(r[ix['소환사명']], []).append(d)
    ps = []
    for nm, rs in by.items():
        k = TE_tnorm(nm)
        if k not in tiers: continue
        ps.append({'name': nm, 'tier': tiers[k], 'rows': rs, 'solo': [solo.get(k)], 'departed': False, 'decl_pos': decl.get(k)})
    return ps, all_rows


def TE_tnorm(s):
    return str(s or '').split('#')[0].lower().replace(' ', '')


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(REPO, 'index.html'))
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    src = open(a.src, encoding='utf-8').read()

    # ── 상수표 대조 ──
    wc = web_consts(src)
    for c in CONSTS:
        ok(c in wc and abs(wc[c] - float(getattr(TE, c))) < 1e-12, '상수 %s 웹 %s = 앱 %s' % (c, wc.get(c), getattr(TE, c)))
    ok('DIFF_GAIN' not in wc and not hasattr(TE, 'DIFF_GAIN'), '난이도 보정 상수(DIFF_GAIN)는 웹·앱 어디에도 없다')

    td = tempfile.mkdtemp(prefix='tierpar_')
    x = os.path.join(td, 'sheet.xlsx'); build_with_aram(x)
    res = await R.replay(a.src, xlsx=x, now=NOW, cats=('rift', 'aram'), shots=False, quiet=True, timeout_s=300)
    now_ts = time.mktime(time.strptime(NOW, '%Y-%m-%dT%H:%M:%S'))
    for cat, tab in (('rift', 'CLASSIC_NORMAL'), ('aram', 'KIWI_KIWI')):
        web = {p['name']: p for p in res[cat]['players']}
        ps, all_rows = py_players(x, tab)
        app, _ = TE.compute(ps, all_rows, now_ts=now_ts, cat=cat)
        names = sorted(set(web) | set(app))
        ok(set(web) == set(app), '[%s] 평가 인원 같음 (웹 %d · 앱 %d)' % (cat, len(web), len(app)))
        mis = {'label': [], 'implTier': [], 'title': [], 'power': [], 'score': []}
        for n in names:
            w, p = web.get(n) or {}, app.get(n) or {}
            for k in ('label', 'implTier', 'title'):
                if (w.get(k) or None) != (p.get(k) or None): mis[k].append((n, w.get(k), p.get(k)))
            if (w.get('power') is None) != (p.get('power') is None) or (w.get('power') is not None and abs(w['power'] - p['power']) > 1e-6):
                mis['power'].append((n, w.get('power'), p.get('power')))
            ps_ = (p.get('detail') or {}).get('score')
            if (w.get('score') is None) != (ps_ is None) or (ps_ is not None and abs(w['score'] - ps_) > 1e-9):
                mis['score'].append((n, w.get('score'), ps_))
        ev = [n for n in names if (web.get(n) or {}).get('label') not in (None, '표본부족')]
        same = len(ev) - len({m[0] for m in mis['label'] if m[0] in ev})
        ok(not mis['label'], '[%s] 라벨 일치 %d/%d (%.1f%%) %s' % (cat, same, len(ev), 100.0 * same / max(1, len(ev)), mis['label'][:4]))
        ok(not mis['implTier'], '[%s] 추정 티어 일치 %s' % (cat, mis['implTier'][:4]))
        ok(not mis['title'], '[%s] 십이귀월 칭호 일치 (%d명) %s' % (cat, sum(1 for n in names if (web.get(n) or {}).get('title')), mis['title'][:4]))
        ok(not mis['power'], '[%s] power 1e-6 안 %s' % (cat, mis['power'][:3]))
        ok(not mis['score'], '[%s] 종합점수 일치 %s' % (cat, mis['score'][:3]))
        labs = sorted({(web.get(n) or {}).get('label') for n in names} - {None})
        if cat == 'rift':
            ok({'휴면', '적절'} <= set(labs) and any(l in labs for l in ('저평가', '고평가', '오염평가↑', '오염평가↓')),
               '[rift] 여러 라벨이 실제로 나와 비교가 의미 있다 %s' % labs)
    if not a.keep:
        import shutil; shutil.rmtree(td, ignore_errors=True)
    print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    asyncio.run(main())
