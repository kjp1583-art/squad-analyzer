# -*- coding: utf-8 -*-
"""📖 칼바람 챔피언 도감 시험 (P-40 · 2026-12-15) — 합성 시트(가짜 닉·가짜 챔프 이름)로 칼바람 프로필의 도감 카드를 본다.
  A. 칼바람에서만 뜬다(협곡 프로필엔 없음)
  B. 만난 종 수 = 시트를 파이썬으로 직접 센 서로 다른 챔프 수 · 분모 = 챔피언 목록 종 수(목록이 100종↑이면) / 목록이 없으면 클랜이 만난 종 수 + 안내
  C. 못 만난 챔프 접힌 목록 = 분모 − 분자 · 만난 챔프와 겹치지 않는다 · 공백 표기 다른 이름은 한 종으로
  D. 가로 넘침 0 · 콘솔·페이지 오류 0
  python3 tests/web_aramdex_test.py [--src index.html]"""
import argparse, asyncio, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'web_replay')); sys.path.insert(0, HERE)
try:
    import replay as R, synth
    import openpyxl
except Exception as e:
    print('SKIP  playwright/openpyxl 없음 (%s) — 종료코드 0' % e); sys.exit(0)
NICK = synth.plain_names()[0]
CH = ['챔%02d' % i for i in range(60)]          # 가짜 챔프 60종 — 실제 이름이 아니다
def build(path):
    tabs = synth.build_tabs(); rows = tabs['CLASSIC_NORMAL']; hdr = rows[0]; ki = []
    for n, r in enumerate(rows[1:]):
        r = list(r); r[0] = '#K%d' % (int(r[0].lstrip('#')) + 90000); r[5] = '선택안함'
        r[6] = CH[(n * 7 + sum(map(ord, r[2])) % 5) % 45]          # 45종만 쓴다(60종 중 15종은 아무도 못 만남)
        if n % 37 == 0: r[6] = '챔 %02d' % (n % 5)         # 공백이 낀 표기 — 한 종으로 세어야 한다
        ki.append(r)
    tabs['KIWI_KIWI'] = [hdr] + ki
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    for n, rs in tabs.items():
        ws = wb.create_sheet(n)
        for r in rs: ws.append(r)
    wb.save(path); return ki
def meet(ki, me):
    s = set(); n = 0
    for r in ki:
        if r[2] == me and r[8] in ('승리', '패배'): s.add(r[6].replace(' ', '')); n += 1
    return s, n

JS = r"""async (a)=>{ const o={}; const sleep=ms=>new Promise(r=>setTimeout(r,ms));
  o.rift=!!(typeof aramDexCardHtml==='function')&&aramDexCardHtml(canonOfName(a.nick))==='';   // 협곡에선 빈 문자열
  switchCat('aram'); for(let i=0;i<60&&(CURRENT_CAT!=='aram'||!PLAYERS.size);i++) await sleep(200); await sleep(600);
  o.cat=CURRENT_CAT; go('player',a.nick); await sleep(900);
  const read=()=>{ const c=document.querySelector('.dex-card'); if(!c) return null;
    return {n:+(c.querySelector('.dex-n').firstChild.textContent), tot:+(c.querySelector('.dex-n .muted').textContent.replace(/[^0-9]/g,'')),
      note:/클랜이 칼바람에서 만난/.test(c.textContent), missN:+((c.querySelector('.dex-miss summary')||{textContent:''}).textContent.replace(/[^0-9]/g,'')||0),
      missChips:[...c.querySelectorAll('.dex-miss .dex-c')].map(e=>e.getAttribute('title')), topChips:[...c.querySelectorAll('.dex-c')].length}; };
  o.fallback=read();
  // 챔피언 목록이 도착한 상태 흉내 — 120종(60종 + 가짜 60종)
  const fake=[]; for(let i=0;i<60;i++){ fake.push('챔'+String(i).padStart(2,'0')); fake.push('목록'+i); }
  for(const n of fake) CHAMP_CANON[n]=n; _FUNIDX={};
  go('player',a.nick); await sleep(600); o.list=read();
  const dex=aramDexOf(canonOfName(a.nick)); o.metList=[...dex.met.keys()];
  o.m={sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};
  return o; }"""

async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--src', default=os.path.join(HERE, '..', 'index.html')); a = ap.parse_args()
    fails = []
    def ok(c, m):
        print(('  ok   ' if c else '  FAIL ') + m)
        if not c: fails.append(m)
    tmp = tempfile.mkdtemp(prefix='dex_'); xlsx = os.path.join(tmp, 'b.xlsx'); ki = build(xlsx)
    seen, games = meet(ki, NICK); clan = {r[6].replace(' ', '') for r in ki}
    async def run(pg): return await pg.evaluate(JS, {'nick': NICK})
    for vw, nm in ((1280, 'PC'), (360, '폰')):
        r = await R.replay(os.path.abspath(a.src), xlsx=xlsx, now=synth.NOW, out=None, shots=False, cats=('rift',), viewport=(vw, 900), quiet=True, after=run, timeout_s=300)
        o = r['after']; lg = r['meta']['log']
        print(nm, json.dumps({k: o[k] for k in ('cat', 'fallback', 'list', 'm')}, ensure_ascii=False)[:700])
        ok(o['rift'], '%s A1 협곡 프로필에는 도감 카드가 없다' % nm)
        ok(o['cat'] == 'aram' and o['fallback'] is not None, '%s A2 칼바람 프로필에 도감 카드가 뜬다' % nm)
        f = o['fallback']
        ok(f['n'] == len(seen), '%s B1 만난 종 수 = 시트 직접 센 값 (%s vs %s · %d판)' % (nm, f['n'], len(seen), games))
        ok(f['tot'] == len(clan) and f['note'], '%s B2 목록이 없으면 클랜이 만난 종 수(%s)로 + 안내 문구 (%s)' % (nm, len(clan), f['tot']))
        ok(f['missN'] == f['tot'] - f['n'] and len(f['missChips']) == f['missN'], '%s C1 못 만난 챔프 %s종 = 분모−분자 · 칩 %s개' % (nm, f['missN'], len(f['missChips'])))
        l = o['list']
        ok(l['tot'] >= 120 and not l['note'] and l['n'] == len(seen), '%s B3 목록(120종↑)이 있으면 그 종 수가 분모·안내 없음 (%s/%s)' % (nm, l['n'], l['tot']))
        ok(l['missN'] == l['tot'] - l['n'] and not (set(l['missChips']) & set(o['metList'])), '%s C2 못 만난 목록에 만난 챔프가 섞이지 않는다 (%s종)' % (nm, l['missN']))
        ok(o['m']['sw'] <= o['m']['cw'], '%s D1 가로 넘침 0 (%s ≤ %s)' % (nm, o['m']['sw'], o['m']['cw']))
        ok(not lg['pageerror'] and not [c for c in lg['console'] if 'error' in str(c).lower()], '%s D2 콘솔·페이지 오류 0 %s' % (nm, (lg['pageerror'] or lg['console'])[:2]))
    print('\n%s' % ('PASS' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
if __name__ == '__main__':
    asyncio.run(main())
