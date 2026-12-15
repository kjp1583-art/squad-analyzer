# -*- coding: utf-8 -*-
"""🧲 전적 목록 필터 칩 시험 (P-24 · 2026-12-15) — 합성 시트로 프로필 전적 탭의 결과·라인·챔피언 칩을 눌러 본다.
  A. 칩 줄이 있고 승 칩 → 보이는 카드가 전부 승리 · 요약 줄 · 머리글 「전적 (n / 전체)」
  B. 라인 칩·챔피언 칩 조합(AND) · 판수가 칩 없이 센 값과 같다 · 모두 해제 → 원복
  C. 주소 #p/닉/log?r=승&p=..&c=.. 에 실리고, 그 주소로 바로 열면 같은 필터가 걸린다 · 쓰지 않은 챔피언은 버린다
  D. 모스트 챔피언 누르면 그 챔피언 필터 · 다른 선수로 가면 필터가 풀린다
  E. 폰 360 가로 넘침 0 · 콘솔·페이지 오류 0
  python3 tests/web_pm_filter_test.py [--src index.html]  (playwright·openpyxl 없으면 SKIP)"""
import argparse, asyncio, json, os, sys, tempfile, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'web_replay'))
try:
    import replay as R, synth
    import openpyxl  # noqa: F401
except Exception as e:
    print('SKIP  playwright/openpyxl 없음 (%s) — 종료코드 0' % e); sys.exit(0)
sys.path.insert(0, HERE)
from web_profile_tabs_test import make_big_xlsx, OPEN, MEASURE

NICK = synth.plain_names()[0]

JS = r"""async (a)=>{
  const o={}; const sleep=ms=>new Promise(r=>setTimeout(r,ms));
  const cards=()=>[...document.querySelectorAll('#pmList .match')];
  const h2=()=>(document.getElementById('pmH2')||{}).textContent||'';
  const chip=(k,v)=>[...document.querySelectorAll('#pmBox .pmchip')].find(b=>(b.getAttribute('onclick')||'').indexOf("pmSet('"+k+"','"+v+"'")===0);
  o.chips=document.querySelectorAll('#pmBox .pmchip').length;
  o.h0=h2(); o.total=_pmList.length;
  // A 승
  chip('r','승').click(); await sleep(150);
  o.winN=pmFiltered().length; o.winAllW=pmFiltered().every(r=>r['결과']==='승리');
  o.winShown=cards().length; o.winCls=cards().every(c=>c.classList.contains('w')||/승리/.test(c.textContent));
  o.sum=(document.querySelector('#pmBox .pmsum')||{}).textContent||''; o.h1=h2(); o.hash1=location.hash;
  // B 라인
  const lane=[...document.querySelectorAll('#pmBox .pmchip')].map(b=>b.getAttribute('onclick')).find(x=>/pmSet\('p'/.test(x||''));
  o.laneChip=lane||''; if(lane){ eval(lane); await sleep(120); }
  o.laneN=pmFiltered().length; o.laneOk=pmFiltered().every(r=>r['결과']==='승리'&&laneOfPos(r['포지션'])===_pmFlt.p);
  const ch=[...document.querySelectorAll('#pmBox .pmchip')].map(b=>b.getAttribute('onclick')).find(x=>/pmSet\('c'/.test(x||''));
  if(ch){ eval(ch); await sleep(120); }
  o.champ=_pmFlt.c; o.bothN=pmFiltered().length; o.bothOk=pmFiltered().every(r=>r['결과']==='승리'&&laneOfPos(r['포지션'])===_pmFlt.p&&r['챔피언']===_pmFlt.c);
  o.hash2=location.hash; o.q=pmFltQuery();
  // 해제
  pmClear(); await sleep(120); o.clrN=pmFiltered().length; o.h3=h2(); o.hash3=location.hash;
  // C 주소로 열기
  const e=encodeURIComponent;
  const flt={r:'패'}; const topC=[...new Map(_pmList.map(r=>[r['챔피언'],1])).keys()][0];
  o.topC=topC;
  await new Promise(r=>{ location.hash='#p/'+e(a.nick)+'/log?r='+e('패')+'&c='+e(topC); setTimeout(r,1200); });
  o.openFlt=JSON.stringify(_pmFlt); o.openN=pmFiltered().length; o.openOk=pmFiltered().every(r=>r['결과']==='패배'&&r['챔피언']===topC);
  // 쓰지 않은 챔피언은 버린다
  await new Promise(r=>{ location.hash='#p/'+e(a.nick)+'/log?c='+e('없는챔프'); setTimeout(r,1200); });
  o.badFlt=JSON.stringify(_pmFlt);
  // D 모스트 챔피언 클릭
  pmClear(); const mc=[...document.querySelectorAll('[onclick^="pmGoChamp("]')]; o.mostN=mc.length;
  if(mc.length){ mc[0].click(); await sleep(250); o.goFlt=JSON.stringify(_pmFlt); o.goOk=pmFiltered().every(r=>r['챔피언']===_pmFlt.c); }
  // 다른 선수로
  go('player',a.other); await sleep(500); o.otherFlt=JSON.stringify(_pmFlt);
  o.m=(await (async()=>{ const de=document.documentElement; return {sw:de.scrollWidth,cw:de.clientWidth}; })());
  return o; }"""


async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--src', default=os.path.join(HERE, '..', 'index.html')); a = ap.parse_args()
    fails = []
    def ok(c, m):
        print(('  ok   ' if c else '  FAIL ') + m)
        if not c: fails.append(m)
    tmp = tempfile.mkdtemp(prefix='pmflt_'); xlsx = os.path.join(tmp, 'big.xlsx'); make_big_xlsx(xlsx)
    enc = urllib.parse.quote(NICK, safe='')
    async def run(pg):
        await pg.evaluate(OPEN, '#p/' + enc)
        await pg.evaluate("()=>{ if(profPhone()) setProfTab('log'); }")
        return await pg.evaluate(JS, {'nick': NICK, 'other': synth.plain_names()[1]})
    for vw, nm in ((1280, 'PC'), (360, '폰')):
        r = await R.replay(os.path.abspath(a.src), xlsx=xlsx, now=synth.NOW, out=None, shots=False, cats=('rift',), viewport=(vw, 900), quiet=True, after=run, timeout_s=300)
        o = r['after']; lg = r['meta']['log']
        print(nm, json.dumps({k: o[k] for k in o if k not in ('sum',)}, ensure_ascii=False)[:900])
        ok(o['chips'] >= 3, '%s A1 칩이 그려진다 (%s개)' % (nm, o['chips']))
        ok(o['winN'] > 0 and o['winAllW'] and o['winN'] < o['total'], '%s A2 승 칩 → 승리만 %s/%s' % (nm, o['winN'], o['total']))
        ok(o['winShown'] == min(20, o['winN']) and o['winCls'], '%s A3 보이는 카드 수 = min(20, 승 판수) (%s)' % (nm, o['winShown']))
        ok('승률 100%' in o['sum'] and '평균 KDA' in o['sum'], '%s A4 요약 줄: %s' % (nm, o['sum'][:60]))
        ok(o['h1'].startswith('전적 (%d / %d)' % (o['winN'], o['total'])), '%s A5 머리글 %s' % (nm, o['h1']))
        ok('r=' in o['hash1'], '%s C1 주소에 필터가 실린다 %s' % (nm, o['hash1']))
        ok(o['laneChip'] and o['laneOk'] and o['laneN'] <= o['winN'], '%s B1 라인 칩이 승과 AND 로 걸린다 (%s판)' % (nm, o['laneN']))
        ok(o['champ'] and o['bothOk'] and o['bothN'] <= o['laneN'], '%s B2 챔피언 칩까지 AND (%s · %s판)' % (nm, o['champ'], o['bothN']))
        ok(o['clrN'] == o['total'] and o['h3'] == '전적 (%d)' % o['total'] and '?' not in o['hash3'], '%s B3 모두 해제 → 원복 (%s · %s)' % (nm, o['h3'], o['hash3']))
        ok(o['openOk'] and o['openN'] >= 0 and '"r":"패"' in o['openFlt'] and o['topC'] in o['openFlt'], '%s C2 주소로 열면 같은 필터 %s' % (nm, o['openFlt']))
        ok('"c":""' in o['badFlt'], '%s C3 안 쓴 챔피언은 버린다 %s' % (nm, o['badFlt']))
        ok(o['mostN'] > 0 and o.get('goOk') and '"c":""' not in o['goFlt'], '%s D1 모스트 챔피언 누르면 그 챔피언 필터 %s' % (nm, o.get('goFlt')))
        ok(o['otherFlt'] == '{"r":"","p":"","c":""}', '%s D2 다른 선수로 가면 필터가 풀린다 %s' % (nm, o['otherFlt']))
        ok(o['m']['sw'] <= o['m']['cw'], '%s E1 가로 넘침 0 (%s ≤ %s)' % (nm, o['m']['sw'], o['m']['cw']))
        ok(not lg['pageerror'] and not [c for c in lg['console'] if 'error' in str(c).lower()], '%s E2 콘솔·페이지 오류 0 %s' % (nm, (lg['pageerror'] or lg['console'])[:2]))
    print('\n%s' % ('PASS' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)

if __name__ == '__main__':
    asyncio.run(main())
