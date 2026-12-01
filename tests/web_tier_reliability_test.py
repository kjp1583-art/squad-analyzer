# -*- coding: utf-8 -*-
"""🛡 내부티어 평가 신뢰도 6종 개편 시험 (2026-11-30 사장님 승인 「일단 다 해볼까」)

합성 시트(가짜 닉네임·PUUID)만 쓴다 — 실제 클랜원 닉네임은 넣지 않는다.

  ① 시간 감쇠 — 반감기 60일·최소 25% 하한. 같은 성적이면 최근 판이 평가에 더 세게 반영된다.
  ② 매치 난이도 보정 — 판마다 양 팀 평균 티어로 기대승률(로지스틱)을 만들고, 열세 승리 가산·우세 패배 감산.
     티어 기록이 없는 판은 0.5(중립).
  ③ 솔랭 판수 신뢰도 — 솔랭 30판에서 1, 그 미만은 그만큼만. 솔랭 축 가중치가 같이 줄고 내전 지표가 비중을 가져간다.
  ④ 포지션 정규화·부포지션 감쇠 — 주 포지션은 '가장 많이 뛴 포지션'(설정 포지션이 아니다 · 뛴 기록이 없을 때만 설정 값).
     부포 판은 0.5배, AI점수는 주포지션 평균 대비로 보정.
  ⑤ 제로섬 슬롯 왜곡 완화 — 슬롯이 밀어낸 등급차는 '자기 티어 평균에서 벗어난 거리(pdev)'가 설명하는 만큼만 인정.
  ⑥ 화면 신뢰도 배지 — 상/중/하 + 근거 툴팁이 티어표·카드에 뜬다.

  python3 tests/web_tier_reliability_test.py [--src index.html] [--no-mutants]
"""
import argparse, asyncio, datetime as dt, os, random, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R

COLS = ['게임ID', '날짜', '소환사명', 'PUUID', '진영', '포지션', '챔피언', '밴', '결과', '매치평가', '패치버전', 'KDA', '점수', '딜량', '아이템', '주룬', '보조룬', '스펠', '지표']
CHAMPS = ['가렌', '아리', '이즈리얼', '쓰레쉬', '리신', '제드']
POS = ['탑', '정글', '미드', '원딜', '서폿']
TIERS = ['0', '1上', '1中', '1下', '2上', '2中', '2下', '3上', '3中', '3下']
LAST = dt.date(2026, 11, 26)          # 데이터의 마지막 기록일


def _roster():
    """티어마다 4명 — 같은 티어 안에서도 실력이 갈리게. 포지션은 5개를 돌려 배정한다."""
    rnd = random.Random(7)
    out = []
    for ti, t in enumerate(TIERS):
        for k in range(4):
            name = 'T%d%d#T' % (ti, k)
            out.append({'n': name, 'tier': t, 'str': 10 - ti * 0.85 - k * 0.4 + rnd.uniform(-0.5, 0.5),
                        'pos': POS[(ti + k) % 5]})
    return out


ROSTER = _roster()
BY_TIER = {}
for p in ROSTER:
    BY_TIER.setdefault(p['tier'], []).append(p)
SPECIAL = {
    '최근이': ('2中', '미드'), '옛날이': ('2中', '미드'), '부포': ('2中', '미드'),
    '저솔': ('2中', '미드'), '고솔': ('2上', '미드'), '서폿에이': ('2中', '서폿'),
    '언더독': ('3下', '미드'), '강자': ('0', '미드'), '선언만': ('2中', '서폿'),
}
# 설정(선언) 포지션 — ④ 는 '가장 많이 뛴 포지션'을 주 포지션으로 쓰고, 선언 값은 뛴 기록이 없을 때만 쓴다.
DECL = {'부포': '탑', '선언만': '서폿'}


def build_xlsx(path):
    from openpyxl import Workbook
    rnd = random.Random(11)
    wb = Workbook(); ws = wb.active; ws.title = 'CLASSIC_NORMAL'; ws.append(COLS)
    players = {p['n']: p for p in ROSTER}
    every = [p['n'] for p in ROSTER]
    pu = {n: 'pu-%d' % i for i, n in enumerate(every + ['%s#T' % s for s in SPECIAL] + ['무명%d#T' % i for i in range(1, 6)])}
    gid = [9000]

    def put(g, day, name, side, pos, res, ev, score, kda='5/3/8'):
        ws.append(['#%d' % g, day, name, pu.get(name, 'pu-x'), side, pos, rnd.choice(CHAMPS), None, res, ev,
                   'v16.23', kda, score, 20000.0, None, None, None, None, None])

    def game(day, rows):
        """rows = [(이름, 진영, 포지션, 결과, 점수)] — 게임 하나를 그대로 적는다."""
        gid[0] += 1
        g = gid[0]
        # MVP = 이긴 팀 최고 점수 / 역적 = 진 팀 최저 점수
        win = [r for r in rows if r[3] == '승리']
        lose = [r for r in rows if r[3] == '패배']
        evs = {}
        if win:
            evs[max(win, key=lambda r: r[4])[0]] = 'MVP'
        if lose and rnd.random() < .3:
            evs[min(lose, key=lambda r: r[4])[0]] = '역적'
        for n, side, pos, res, sc in rows:
            put(g, day + ' 21:00', n, side, pos, res, evs.get(n), round(sc, 1))
        return g

    def rand_rows(picks, day):
        mu = sum(players[n]['str'] for n in picks) / len(picks)
        rows = []
        for i, n in enumerate(picks):
            p = 1 / (1 + pow(2.718281828, -(players[n]['str'] - mu) / 1.4))
            win = rnd.random() < p
            sc = max(4.0, min(48.0, 21 + (players[n]['str'] - 5) * 4.2 + rnd.uniform(-4, 4)))
            rows.append((n, '블루팀' if i < 5 else '레드팀', players[n]['pos'], '승리' if win else '패배', sc))
        return rows

    # ── 일반 판 56개: 티어·실력이 섞이게 ──
    for i in range(56):
        day = (LAST - dt.timedelta(days=i % 40)).isoformat()
        game(day, rand_rows(rnd.sample(every, 10), day))

    # ── ① 쌍둥이: 성적은 같고 날짜만 다르다(최근 vs 75일 전) ──
    for who, age in (('최근이', 2), ('옛날이', 75)):
        for i in range(12):
            day = (LAST - dt.timedelta(days=age + i % 3)).isoformat()
            others = rnd.sample(every, 9)
            win = i < 8
            rows = [(who + '#T', '블루팀', '미드', '승리' if win else '패배', 24.0)]
            rows += [(n, '블루팀' if j < 4 else '레드팀', players[n]['pos'],
                      ('승리' if win else '패배') if (j < 4) else ('패배' if win else '승리'),
                      22.0) for j, n in enumerate(others)]
            game(day, rows)

    # ── ③ 솔랭 판수: 저솔(5판)·고솔(100판). 성적은 같게 12판씩 ──
    for who in ('저솔', '고솔'):
        for i in range(12):
            day = (LAST - dt.timedelta(days=i)).isoformat()
            win = i < 7
            rows = [(who + '#T', '블루팀', '미드', '승리' if win else '패배', 24.0)]
            rows += [(n, '블루팀' if j < 4 else '레드팀', players[n]['pos'],
                      ('승리' if win else '패배') if (j < 4) else ('패배' if win else '승리'), 22.0)
                     for j, n in enumerate(rnd.sample(every, 9))]
            game(day, rows)

    # ── ② 난이도: 팀 전력이 크게 기운 판에서 이기거나 지는 사람(둘 다 12판 = 표본 문턱 넘김) ──
    weak = [p['n'] for p in BY_TIER['3下'] + BY_TIER['3中']]
    strong = [p['n'] for p in BY_TIER['0'] + BY_TIER['1上'] + BY_TIER['1中']]
    for i in range(12):   # 언더독 = 최약체 팀에 끼어 9승
        day = (LAST - dt.timedelta(days=i)).isoformat()
        win = i < 9
        rows = [('언더독#T', '블루팀', '미드', '승리' if win else '패배', 24.0)]
        rows += [(n, '블루팀', '탑', '승리' if win else '패배', 20.0) for n in weak[1:5]]
        rows += [(n, '레드팀', '탑', '패배' if win else '승리', 26.0) for n in strong[:5]]
        game(day, rows)
    for i in range(12):   # 강자 = 최강 팀에 끼어 3승
        day = (LAST - dt.timedelta(days=i)).isoformat()
        win = i < 3
        rows = [('강자#T', '레드팀', '미드', '승리' if win else '패배', 24.0)]
        rows += [(n, '레드팀', '탑', '승리' if win else '패배', 26.0) for n in strong[1:5]]
        rows += [(n, '블루팀', '탑', '패배' if win else '승리', 20.0) for n in weak[:5]]
        game(day, rows)

    # ── ② 중립: 티어 기록이 없는 사람만 있는 팀이 낀 판 ──
    day = (LAST - dt.timedelta(days=1)).isoformat()
    rows = [(n, '블루팀', '탑', '승리', 24.0) for n in every[:5]]
    rows += [('무명%d#T' % j, '레드팀', '탑', '패배', 22.0) for j in range(1, 6)]
    game(day, rows)

    # ── ④ 부포지션: 선언은 탑인데 미드만 12판 ──
    for i in range(12):
        day = (LAST - dt.timedelta(days=i)).isoformat()
        rows = [('부포#T', '블루팀', '미드', '승리' if i % 3 else '패배', 22.0)]
        rows += [(n, '블루팀' if j < 4 else '레드팀', players[n]['pos'], '승리' if (j < 4) == (i % 3 != 0) else '패배', 21.0)
                 for j, n in enumerate(rnd.sample(every, 9))]
        game(day, rows)

    # ── ④ 뛴 포지션이 하나도 없는 사람: 주 포지션은 설정(선언) 값을 쓴다 ──
    for i in range(12):
        day = (LAST - dt.timedelta(days=i)).isoformat()
        rows = [('선언만#T', '블루팀', '선택안함', '승리' if i % 2 else '패배', 21.0)]
        rows += [(n, '블루팀' if j < 4 else '레드팀', players[n]['pos'],
                  ('승리' if i % 2 else '패배') if (j < 4) else ('패배' if i % 2 else '승리'), 22.0)
                 for j, n in enumerate(rnd.sample(every, 9))]
        game(day, rows)

    # ── ④ 포지션 정규화: 서폿만 AI점수가 확 낮은 사람 ──
    for i in range(14):
        day = (LAST - dt.timedelta(days=i)).isoformat()
        rows = [('서폿에이#T', '블루팀', '서폿', '승리' if i % 2 else '패배', 12.0)]
        rows += [(n, '블루팀' if j < 4 else '레드팀', '원딜', '승리' if (j < 4) == (i % 2 == 0) else '패배', 24.0)
                 for j, n in enumerate(rnd.sample(every, 9))]
        game(day, rows)

    # 티어표
    tiers = [['닉네임', '티어']] + [[p['n'].split('#')[0], p['tier']] for p in ROSTER]
    tiers += [[s, SPECIAL[s][0]] for s in SPECIAL]
    # 솔랭 — 저솔 5판 / 고솔 100판 / 나머지는 40~80판
    solo = [['닉네임', '티어', 'LP', '솔랭승', '솔랭패', '점수', '갱신', '아이콘', '레벨']]
    for i, p in enumerate(ROSTER):
        solo.append([p['n'], 'DIAMOND II', 40 + i % 50, 40 + i % 30, 30 + i % 20, 2200 + (i % 7) * 60, '2026-11-26 13:00', 1000 + i, 200 + i])
    solo += [['최근이#T', 'DIAMOND II', 30, 50, 30, 2300, '2026-11-26 13:00', 1200, 300],
             ['옛날이#T', 'DIAMOND II', 30, 50, 30, 2300, '2026-11-26 13:00', 1201, 300],
             ['부포#T', 'DIAMOND II', 30, 50, 30, 2300, '2026-11-26 13:00', 1202, 300],
             ['서폿에이#T', 'DIAMOND II', 30, 50, 30, 2300, '2026-11-26 13:00', 1203, 300],
             ['언더독#T', 'DIAMOND II', 30, 50, 30, 2300, '2026-11-26 13:00', 1204, 300],
             ['강자#T', 'MASTER I', 200, 50, 30, 2900, '2026-11-26 13:00', 1205, 300],
             ['저솔#T', 'GOLD I', 10, 3, 2, 2000, '2026-11-26 13:00', 1206, 300],      # ③ 5판뿐
             ['고솔#T', 'MASTER I', 300, 60, 40, 2900, '2026-11-26 13:00', 1207, 300]]   # ③ 100판
    # 선언 포지션
    pos_rows = [['닉네임', '주포지션', '부포지션']]
    for p in ROSTER:
        pos_rows.append([p['n'], p['pos'], ''])
    for s, (t, pos) in SPECIAL.items():
        pos_rows.append([s + '#T', DECL.get(s, pos), ''])
    for name, rows in (('CLAN_TIERS', tiers), ('SOLO_RANK', solo), ('CLAN_POSITIONS', pos_rows),
                       ('LINK_ACCOUNT', [['본계정', '부계정 롤닉 (#태그 있어도 됨)', '메모 (선택)']]),
                       ('DEPARTED', [['닉네임', '갱신시각']])):
        w = wb.create_sheet(name)
        for r in rows:
            w.append(r)
    wb.save(path)


PROBE = r"""(() => {
  try{ renderTiers(); }catch(e){}
  const P=n=>{ const a=ASSESSMENTS.get(n); if(!a) return null;
    return {label:a.label,tier:a.tier,games:a.games,score:a.detail?a.detail.score:null,
      wr:a.detail?a.detail.wr:null,wrAdj:a.detail?a.detail.wrAdj:null,wrDiff:a.detail?a.detail.wrDiff:null,
      ai:a.detail?a.detail.ai:null,aiRaw:a.detail?a.detail.aiRaw:null,
      gap:a.implGap,diEff:a.diEff,dev:a.powerDev,soloRel:a.soloRel,rel:a.rel?a.rel.grade:null,
      relTitle:a.rel?a.rel.title:null,power:a.power==null?null:a.power}; };
  const shift=(day,n)=>{ const d=new Date(day+'T00:00:00'); d.setDate(d.getDate()+n); return d.toISOString().slice(0,10); };
  const last=dataLastDay();
  const out={last, now:new Date().toISOString().slice(0,10)};
  out.td={half:TD_HALF_LIFE,min:TD_MIN_W,
    w0:_rowWeight({'날짜':last,'포지션':'미드'},'미드'),
    w60:_rowWeight({'날짜':shift(last,-60),'포지션':'미드'},'미드'),
    w90:_rowWeight({'날짜':shift(last,-90),'포지션':'미드'},'미드'),
    w400:_rowWeight({'날짜':shift(last,-400),'포지션':'미드'},'미드')};
  out.off={mainRow:_rowWeight({'날짜':last,'포지션':'미드'},'미드'), declRow:_rowWeight({'날짜':last,'포지션':'탑'},'미드'),
           w:OFFROLE_W, main:_MAIN_POS.get('부포#T')||null, declOnly:_MAIN_POS.get('선언만#T')||null};
  out.terms={full:_assessTerms({solo:1,ai:1,wr:1,solowr:1,mvp:1,tr:1},1).map(x=>x[0]),
             low:_assessTerms({solo:1,ai:1,wr:1,solowr:1,mvp:1,tr:1},0.2).map(x=>x[0])};
  out.W={solo:W_SOLO,ai:W_AI,wr:W_WR,solowr:W_SOLOWR,mvp:W_MVP,troll:W_TROLL,border:TIER_POW_BORDER,urgent:TIER_POW_URGENT,gain:DIFF_GAIN,k:DIFF_K,grace:PDEV_GRACE};
  out.players={};
  for(const n of ['최근이','옛날이','언더독','강자','저솔','고솔','부포','서폿에이','선언만']) out.players[n]=P(n+'#T');
  let neutral=null;
  for(const [,g] of GAMES_ALL){ if((g.rows||[]).some(r=>String(r['소환사명']||'').indexOf('무명')===0)){
    neutral=(g.rows||[]).map(r=>{ const e=_DIFF_EXP.get(r); return e===undefined?'undefined':e; }); break; } }
  out.neutral=neutral;
  let pairs=0,bad=0;
  for(const [,g] of GAMES_ALL){
    const sd={};
    for(const r of (g.rows||[])){ const e=_DIFF_EXP.get(r); if(e==null) continue; (sd[r['진영']]||(sd[r['진영']]=[])).push(e); }
    const ks=Object.keys(sd); if(ks.length!==2) continue; pairs++;
    if(Math.abs(sd[ks[0]][0]+sd[ks[1]][0]-1)>1e-9) bad++;
  }
  out.diff={pairs,bad};
  let capBad=0, relCount={상:0,중:0,하:0}, nRel=0, urgentBad=0, negGap=0, relNoTitle=0, sumRel=0;
  for(const [n,a] of ASSESSMENTS){
    if(a.detail&&a.diEff!=null&&a.powDevRaw!=null&&a.powStep){
      const allow=a.powDevRaw/a.powStep+PDEV_GRACE+1e-9;
      const over=Math.abs(a.diEff)-allow;
      if(over>0){ capBad++; out.maxOver=Math.max(out.maxOver||0,Math.round(over*100)/100);
        (out.capList||(out.capList=[])).push({n,tier:a.tier,dev:a.powDevRaw,step:a.powStep,diEff:a.diEff,gap:a.implGap}); }
      if(Math.abs(a.diEff)>Math.abs(a.implGap)+1e-9) negGap++;
    }
    if(a.rel){ nRel++; relCount[a.rel.grade]=(relCount[a.rel.grade]||0)+1; if(!a.rel.title)relNoTitle++; }
    if(a.detail&&String(a.label).indexOf('긴급')===0&&(a.powerDev==null||a.powerDev<TIER_POW_URGENT)){ urgentBad++;
      (out.urgentList||(out.urgentList=[])).push({n,tier:a.tier,label:a.label,dev:a.powerDev,diEff:a.diEff,gap:a.implGap}); }
  }
  out.inv={capBad,negGap,urgentBad,relCount,nRel,relNoTitle};
  const chips=[...document.querySelectorAll('.tb-rel')];
  out.dom={tbRel:chips.length, sample:chips.length?chips[0].getAttribute('title'):null,
           relbHtml:(typeof relBadgeHtml==='function')?relBadgeHtml('최근이#T'):'',
           legend:(document.body.innerText||'').indexOf('신뢰도 배지')>=0};
  return out;
})()"""

fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)


async def run_once(src, td, tag):
    x = os.path.join(td, 's_%s.xlsx' % tag); build_xlsx(x)
    res = await R.replay(src, xlsx=x, now='2026-11-27T18:30:00', cats=('rift',), shots=False, quiet=True,
                         evals=(PROBE,), timeout_s=300)
    return res['evals'][0], res['meta']['log']


def check(S):
    W = S['W']
    ok(abs(W['solo'] - .25) < 1e-9 and abs(W['wr'] - .20) < 1e-9 and abs(W['mvp'] - .15) < 1e-9 and abs(W['troll'] - .10) < 1e-9,
       '기본 가중치는 그대로(솔랭 .25 · 승률 .20 · MVP .15 · 역적 .10) %s' % {k: W[k] for k in ('solo', 'wr', 'mvp', 'troll')})
    ok(abs(W['border'] - .25) < 1e-9 and abs(W['urgent'] - .45) < 1e-9, '경계선·긴급 컷 그대로(0.25 / 0.45)')

    # ① 시간 감쇠
    td = S['td']
    ok(abs(td['half'] - 60) < 1e-9 and abs(td['min'] - .25) < 1e-9, '① 반감기 60일 · 최소 가중 25%% (%s / %s)' % (td['half'], td['min']))
    ok(abs(td['w0'] - 1) < 1e-6, '① 오늘 판 = 가중 1 (%.4f)' % td['w0'])
    ok(abs(td['w60'] - .5) < .03, '① 60일 전 판 = 가중 0.5 (%.4f)' % td['w60'])
    ok(abs(td['w90'] - pow(.5, 1.5)) < .03, '① 90일 전 판 = 0.5^1.5 (%.4f)' % td['w90'])
    ok(abs(td['w400'] - .25) < 1e-9, '① 400일 전 판 = 하한 0.25 (%.4f)' % td['w400'])
    rec, old = S['players']['최근이'], S['players']['옛날이']
    ok(rec and old and rec['score'] is not None and old['score'] is not None and rec['score'] > old['score'] + 0.1,
       '① 성적이 같아도 최근 판이 더 세게 반영(종합 z 최근이 %s > 옛날이 %s)' % (rec and rec['score'], old and old['score']))

    # ② 난이도 보정
    ok(S['diff']['pairs'] > 10 and S['diff']['bad'] == 0,
       '② 기대승률은 양 팀 합이 1 (검사 %d판 · 어긋남 %d)' % (S['diff']['pairs'], S['diff']['bad']))
    ok(S['neutral'] and all(v is None for v in S['neutral']), '② 티어 기록이 없는 판은 중립(null) %s' % (S['neutral'],))
    un, st = S['players']['언더독'], S['players']['강자']
    ok(un and un['wrAdj'] is not None and un['wr'] is not None and un['wrAdj'] > un['wr'] + 5,
       '② 열세 팀에서 이긴 사람은 난이도 보정 승률이 올라간다 (%s → %s)' % (un and un['wr'], un and un['wrAdj']))
    ok(st and st['wrAdj'] is not None and st['wr'] is not None and st['wrAdj'] < st['wr'] - 5,
       '② 우세 팀에서 진 사람은 내려간다 (%s → %s)' % (st and st['wr'], st and st['wrAdj']))

    # ③ 솔랭 판수 신뢰도
    lo, hi = S['players']['저솔'], S['players']['고솔']
    ok(lo and lo['soloRel'] is not None and abs(lo['soloRel'] - 5 / 30) < .02, '③ 솔랭 5판 = 신뢰도 5/30 (%.3f)' % (lo and lo['soloRel']))
    ok(hi and hi['soloRel'] == 1, '③ 솔랭 100판 = 신뢰도 1 (%s)' % (hi and hi['soloRel']))
    t = S['terms']
    ok(abs(t['low'][0] - W['solo'] * .2) < 1e-9 and abs(t['low'][3] - W['solowr'] * .2) < 1e-9,
       '③ 신뢰도 0.2면 솔랭 축 가중치도 0.2배 (솔랭 %.3f · 솔랭승률 %.3f)' % (t['low'][0], t['low'][3]))
    ok(abs(t['low'][1] - W['ai']) < 1e-9 and abs(t['low'][2] - W['wr']) < 1e-9 and abs(t['low'][4] - W['mvp']) < 1e-9 and abs(t['low'][5] - W['troll']) < 1e-9,
       '③ 줄어든 솔랭 비중은 내전 지표 가중치를 건드리지 않는다(정규화로 넘어간다)')
    ok(abs(t['full'][0] - W['solo']) < 1e-9, '③ 신뢰도 1이면 예전과 같은 솔랭 가중치')

    # ④ 포지션 정규화·부포지션 감쇠
    o = S['off']
    ok(o['main'] == '미드', '④ 가장 많이 뛴 포지션을 주 포지션으로 쓴다(부포 = 설정 탑 · 실제 미드 12판 → 미드) %s' % o['main'])
    ok(o['declOnly'] == '서폿', '④ 뛴 포지션이 하나도 없을 때만 설정 포지션을 쓴다(선언만 = 서폿) %s' % o['declOnly'])
    ok(abs(o['mainRow'] - 1) < 1e-6, '④ 주포지션 판 = 가중 1 (%.4f)' % o['mainRow'])
    ok(abs(o['declRow'] - o['w']) < 1e-9 and abs(o['w'] - .5) < 1e-9, '④ 주포지션이 아닌 판(설정 탑) = 0.5배 (%.4f)' % o['declRow'])
    sp = S['players']['서폿에이']
    ok(sp and sp['ai'] is not None and sp['aiRaw'] is not None and sp['ai'] > sp['aiRaw'] + 1,
       '④ 포지션 평균 대비 보정 — 서폿 AI가 전체 평균 쪽으로 올라온다 (%s → %s)' % (sp and sp['aiRaw'], sp and sp['ai']))

    # ⑤ 제로섬 슬롯 왜곡 완화
    inv = S['inv']
    ok(inv['capBad'] == 0, '⑤ 밀린 등급차는 pdev/STEP+0.5 를 넘지 않는다 (위반 %d, 최대초과 %s) %s' % (inv['capBad'], S.get('maxOver'), S.get('capList')))
    ok(inv['negGap'] == 0, '⑤ 판정 등급차 ≤ 표에 보이는 밀림 등급차 (위반 %d)' % inv['negGap'])
    ok(inv['urgentBad'] == 0, '⑤ 긴급픽스는 power 차이 0.45 이상일 때만 (위반 %d) %s' % (inv['urgentBad'], S.get('urgentList')))
    ok(W['grace'] == .5, '⑤ 여유는 0.5등급 (%s)' % W['grace'])
    lab = [p['label'] for p in S['players'].values() if p]
    ok(any(l in ('저평가', '고평가') for l in lab), '⑤ 그래도 저/고평가는 남아 있다(규칙이 죽지 않았다) %s' % lab)

    # ⑥ 신뢰도 배지
    rc = inv['relCount']
    ok(sum(rc.values()) == inv['nRel'] and inv['nRel'] >= 30, '⑥ 전원에게 신뢰도 등급이 붙는다 (%s)' % rc)
    ok(rc.get('상', 0) > 0 and rc.get('중', 0) > 0 and rc.get('하', 0) > 0, '⑥ 상·중·하 세 등급이 모두 나온다 %s' % rc)
    ok(inv['relNoTitle'] == 0, '⑥ 배지마다 근거 툴팁이 있다')
    ok(S['dom']['tbRel'] >= inv['nRel'] - 5, '⑥ 티어표에 배지가 그려진다 (%d개 / 등급 %d명)' % (S['dom']['tbRel'], inv['nRel']))
    ok('relb' in (S['dom']['relbHtml'] or '') and '신뢰' in (S['dom']['relbHtml'] or ''),
       '⑥ 카드·프로필용 배지 HTML %r' % (S['dom']['relbHtml'] or '')[:80])
    ok(S['dom']['legend'], '⑥ 화면 안내문에 신뢰도 배지 설명이 있다')
    for n, p in S['players'].items():
        if p and p['rel']:
            ok(bool(p['relTitle']), '⑥ %s 배지 근거: %s' % (n, (p['relTitle'] or '')[:70]))
            break


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(REPO, 'index.html'))
    ap.add_argument('--no-mutants', action='store_true')
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix='tierrel_')
    S, log = await run_once(a.src, tmp, 'main')
    check(S)
    ok(not log['pageerror'], '페이지 예외 0  %s' % log['pageerror'][:2])
    ok(not log['console'], '콘솔 오류 0  %s' % log['console'][:2])

    if not a.no_mutants:
        src = open(a.src, encoding='utf-8').read()
        MUT = [
            ('시간 감쇠 끄기', 'const TD_HALF_LIFE=60, TD_MIN_W=0.25;', 'const TD_HALF_LIFE=1e9, TD_MIN_W=1;'),
            ('난이도 보정 끄기', 'const DIFF_K=6, DIFF_GAIN=0.25;', 'const DIFF_K=6, DIFF_GAIN=0;'),
            ('솔랭 신뢰도 끄기', 'const SOLO_REL_GAMES=30, SOLO_PEAK_ONLY=0.6;', 'const SOLO_REL_GAMES=0.0001, SOLO_PEAK_ONLY=1;'),
            ('부포지션 감쇠 끄기', 'const OFFROLE_W=0.5, POS_MIN_PLAYERS=4;', 'const OFFROLE_W=1, POS_MIN_PLAYERS=4;'),
            ('재배치 상한(pdev) 끄기', 'const PDEV_GRACE=0.5;', 'const PDEV_GRACE=99;'),
        ]
        for i, (label, old, new) in enumerate(MUT):
            if src.count(old) != 1:
                ok(False, '⑦ 변이 「%s」: 바꿀 자리를 찾지 못했다(%d곳) — 시험 갱신 필요' % (label, src.count(old)))
                continue
            d = os.path.join(tmp, 'mut%d' % i); os.makedirs(d, exist_ok=True)
            for sub in ('data', 'img'):
                link = os.path.join(d, sub)
                if not os.path.exists(link) and os.path.isdir(os.path.join(REPO, sub)):
                    os.symlink(os.path.join(REPO, sub), link)
            mp = os.path.join(d, 'index.html')
            open(mp, 'w', encoding='utf-8').write(src.replace(old, new))
            keep = list(fails); before = len(fails)
            try:
                S2, _ = await run_once(mp, tmp, 'mut%d' % i)
                check(S2)
                killed = len(fails) > before
            except Exception:
                killed = True
            del fails[before:]
            fails[:] = keep
            ok(killed, '⑦ 변이 「%s」 → 시험이 잡아낸다' % label)

    print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    asyncio.run(main())
