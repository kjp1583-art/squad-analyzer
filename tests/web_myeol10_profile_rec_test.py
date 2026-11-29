# -*- coding: utf-8 -*-
"""🏆 개인 전적 카드 「멸망전」 칸에 제10회 본선이 들어가는지 (2026-11-29 사장님 「10회 멸망전 꺼가 반영이 안 된 것 같은데」)
실제 `index.html` 을 열고 가짜 제10회 대회 + 가짜 판으로 myeolMainRecOf 를 확인한다.

  A 예선 — 같은 조 두 팀은 첫 판만 센다(재경기 판은 개인 전적에도 안 들어간다)
  B 몰수 — 몰수 처리된 두 팀(MYEOL_FORFEITS)이 실제로 붙은 판은 개인 전적에 안 들어간다
  C 8강 — 대진표 세트만(승부가 난 뒤 연습 판 제외) · 조가 다른 팀끼리 붙은 예선 시간대 판도 제외
  D 회차별 표기(eds) · 페이지 오류 0

시험 파일에는 실제 클랜원 닉네임을 적지 않는다 — 팀 이름은 페이지 상수에서 그대로 가져온다.
  python3 tests/web_myeol10_profile_rec_test.py
"""
import asyncio, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'web_replay'))
try:
    import replay as R, synth, openpyxl
except Exception as e:
    print('SKIP  playwright/openpyxl 없음 (%s)' % e); sys.exit(0)

fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)

JS = r"""(()=>{
  const POS0=['TOP','JGL','MID','BOT'];
  let SEQ=0;
  const FAKE_TEAMS = MYEOL10_GROUPS.flatMap(G=>G.caps.map(c=>({captain:c,name:'팀 '+c,
    players:POS0.map((ps,k)=>({nickname:'시험선수'+String(SEQ++).padStart(2,'0'),position:ps,tier:'마스터',price:100+k*10,pick:null}))})));
  const FAKE_DET = aucParseDetail({id:30, name:'제 10회 멸망전', mode:'AUCTION', finishedAt:'2026-11-26T10:00:00.000Z', teams:FAKE_TEAMS});
  AUCGG.det.set(30, FAKE_DET);
  AUCGG.list=[{id:30, name:'제 10회 멸망전', mode:'AUCTION', createdAt:'2026-11-20T00:00:00.000Z', finishedAt:FAKE_DET.finishedAt, teamCount:FAKE_TEAMS.length}];
  AUCGG.state='ok'; AUCGG.t=Date.now(); _aucLastTry=Date.now();
  const cfg=aucMyeolCfg(AUCGG.det.get(30));
  const mem=cap=>{ const t=cfg.teams.find(x=>x.cap===cap); return [t.cap,...t.m.map(x=>x[0])]; };
  const POS=['탑','정글','미드','원딜','서폿'];
  const row=(gid,day,n,side,res,i)=>({'게임ID':gid,'날짜':day,'소환사명':n+'#KR1','진영':side,'결과':res,'포지션':POS[i],'챔피언':'아리','KDA':'3/2/5','점수':'20'});
  const mk=(gid,day,w,l)=>{ const rows=[];
    mem(w).forEach((n,i)=>rows.push(row(gid,day,n,'블루팀','승리',i)));
    mem(l).forEach((n,i)=>rows.push(row(gid,day,n,'레드팀','패배',i))); return rows; };
  let S=0; const games=[];
  const add=(d,w,l)=>{ const g='#p'+(++S); games.push([g,{rows:mk(g,d,w,l)}]); };
  // 예선: 조 안 6경기(인덱스 낮은 팀 승) + [0,1] 재경기(반대 결과 — 세면 안 됨)
  MYEOL10_GROUPS.forEach(G=>{ const c=G.caps; let n=0;
    for(const [i,j] of [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]]) add('2026-11-28 19:'+String(10+(n++)*6).padStart(2,'0'), c[i], c[j]);
    add('2026-11-28 21:30', c[1], c[0]); });
  const B=MYEOL10_GROUPS[1].caps, A=MYEOL10_GROUPS[0].caps;
  add('2026-11-28 21:40', B[1], A[0]);   // 조가 다른 팀끼리 — 공식 경기 아님
  // 8강: 대진표 4매치 첫 팀 2승 + 연습 1판(반대 결과)
  MYEOL10_KO_PAIRS.qf.forEach(([a,b],i)=>{ add('2026-11-28 22:'+String(20+i*5).padStart(2,'0'), a, b); add('2026-11-28 22:'+String(40+i*5).padStart(2,'0'), a, b); add('2026-11-28 23:0'+i, b, a); });
  GAMES_ALL=new Map(games); DATA_SEQ++; _MYEOL_MEMO={seq:-1};
  const ff=MYEOL_FORFEITS[10][0];
  const pick=cap=>mem(cap)[1]+'#KR1';
  return {
    jir:myeolMainRecOf(pick(B[1])),            // B조 2번 팀(8강 1경기 a)
    loser:myeolMainRecOf(pick(ff.lose)),       // 몰수패 팀
    winner:myeolMainRecOf(pick(ff.win)),       // 몰수승 팀(8강 1경기 b)
    none:myeolMainRecOf('없는사람#KR1'),
    caps:{b1:B[1], ffw:ff.win, ffl:ff.lose, qf0:MYEOL10_KO_PAIRS.qf[0]},
  };
})()"""

async def after(pg):
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    async def h(route):
        await route.fulfill(status=200, content_type='application/json',
                            headers={'access-control-allow-origin': '*'}, body=json.dumps({'tournaments': []}))
    await pg.route('**/auc-gg.up.railway.app/**', h)
    o = await pg.evaluate(JS)
    o['errs'] = errs[:3]
    return o

async def main():
    with tempfile.TemporaryDirectory() as td:
        x = os.path.join(td, 's.xlsx'); wb = openpyxl.Workbook(); wb.remove(wb.active)
        for n, rs in synth.build_tabs().items():
            ws = wb.create_sheet(n)
            for r in rs: ws.append(r)
        wb.save(x)
        res = await R.replay(os.path.join(HERE, '..', 'index.html'), xlsx=x, out=td, now='2026-11-29T23:30:00',
                             shots=False, viewport=(430, 960), after=after, quiet=True, timeout_s=300)
    o = res['after'] or {}
    print('  ', json.dumps(o, ensure_ascii=False)[:600])
    caps = o.get('caps') or {}
    ok(caps.get('qf0') == [caps.get('b1'), caps.get('ffw')], '준비: 8강 1경기 = B조 2번 팀 vs 몰수승 팀 %s' % caps)
    j = o.get('jir') or {}
    # 예선 1승(…) : B조 2번 팀 = 1번에게 패 · 3·4번에게 승 = 2-1 (재경기 승·조 밖 판 제외) + 8강 2-0 (연습 패 제외) → 4-1
    ok(j.get('w') == 4 and j.get('l') == 1, 'A·C 예선 첫 판만 + 8강 세트만 → 4승 1패 (%s)' % j)
    ok([e.get('ed') for e in j.get('eds') or []] == [10], 'D 회차별 표기에 제10회 (%s)' % j.get('eds'))
    lo = o.get('loser') or {}
    ok(lo.get('w') == 0 and lo.get('l') == 2, 'B 몰수패 팀 — 몰수 판의 실제 경기는 빼고 0승 2패 (%s)' % lo)
    wi = o.get('winner') or {}
    # 몰수승 팀(C조 4번) = 예선 0-2(몰수 판 제외) + 8강 0-2 → 0-4
    ok(wi.get('w') == 0 and wi.get('l') == 4, 'B 몰수승 팀도 몰수 판은 개인 전적 없음 → 0승 4패 (%s)' % wi)
    ok(o.get('none') is None, 'D 본선 기록 없는 사람은 칸이 안 생긴다')
    ok(not o.get('errs'), 'D 페이지 오류 0 %s' % (o.get('errs') or [])[:1])
    print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails))
    sys.exit(1 if fails else 0)

asyncio.run(main())
