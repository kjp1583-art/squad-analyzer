# -*- coding: utf-8 -*-
"""🤝 시너지·천적 표 시험 (P-21 · 2026-12-15) — 합성 시트(가짜 닉)로 웹 계산을 시트에서 따로 센 값과 대조한다.
  A. 웹 synOf() 의 같은 팀/상대 판·승 수 = 시트를 파이썬으로 직접 센 값 (전 짝)
  B. 프로필 분석 탭 🤝 카드: 잘 맞는 팀원 TOP5 ≤5 · 천적/잡는 상대 ≤3 · 전부 10판↑ · 같은 팀 목록은 전부 승률 50%↑(역시너지 비공개) · 전체 보기 표에 낮은 순 정렬 없음
  C. 이름을 누르면 1:1 화면(#pair/A/B) — 같은 팀·상대 숫자가 A 와 같고 판 목록이 총 판수와 맞는다 · 주소로 바로 열어도 같은 화면
  D. 폰 360 가로 넘침 0 · 콘솔·페이지 오류 0
  python3 tests/web_synergy_test.py [--src index.html]"""
import argparse, asyncio, json, os, sys, tempfile, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'web_replay')); sys.path.insert(0, HERE)
try:
    import replay as R, synth
    import openpyxl
except Exception as e:
    print('SKIP  playwright/openpyxl 없음 (%s) — 종료코드 0' % e); sys.exit(0)
from web_profile_tabs_test import make_big_xlsx, OPEN
NICK = synth.plain_names()[0]

def count(xlsx, me, canon=lambda n: n):
    ws = openpyxl.load_workbook(xlsx, read_only=True)['CLASSIC_NORMAL']
    games = {}
    for i, r in enumerate(ws.iter_rows(values_only=True)):
        if i == 0: continue
        games.setdefault(r[0], []).append(r)
    same, opp = {}, {}
    for gid, rows in games.items():
        sides = {}
        for r in rows:
            if r[8] in ('승리', '패배'): sides.setdefault(r[4], {})[canon(r[2])] = (r[8] == '승리')
        if len(sides) != 2 or me not in [n for s in sides.values() for n in s]: continue
        mine = next(s for s in sides.values() if me in s); other = next(s for s in sides.values() if s is not mine)
        w = mine[me]
        for n in mine:
            if n != me: e = same.setdefault(n, [0, 0]); e[0] += 1; e[1] += w
        for n in other:
            if n in mine: continue
            e = opp.setdefault(n, [0, 0]); e[0] += 1; e[1] += w
    return same, opp

JS = r"""async (a)=>{ const o={}; const sleep=ms=>new Promise(r=>setTimeout(r,ms));
  const S=synOf(); const me=canonOfName(a.nick); o.canon={}; for(const n of a.names) o.canon[n]=canonOfName(n);
  const dump=M=>{ const r={}; for(const [p,e] of (M.get(me)||new Map())) r[p]=[e.n,e.w]; return r; };
  o.same=dump(S.same); o.opp=dump(S.opp);
  if(profPhone()) setProfTab('ana'); await sleep(200);
  const card=document.querySelector('.syn-card'); o.card=!!card; o.cardVisible=!!(card&&card.getClientRects().length);
  o.blocks=[...document.querySelectorAll('.syn-card .syn-blk')].map(b=>({h:b.querySelector('.syn-h').textContent.trim().slice(0,12),rows:[...b.querySelectorAll('.syn-row')].map(r=>({n:r.querySelector('.syn-n').textContent.trim(),wr:r.querySelector('.syn-wr').textContent.trim(),up:r.querySelector('.syn-wr').classList.contains('up')}))}));
  document.querySelector('.syn-all').open=true; await sleep(100);
  o.tbSame=[...document.querySelectorAll('.syn-tr')].map(r=>r.children[1].textContent.trim()); o.tbRows=document.querySelectorAll('.syn-tr').length; o.sortBtns=[...document.querySelectorAll('#synAll .pmchip')].map(b=>b.textContent.trim());
  const first=document.querySelector('.syn-nm'); o.firstName=first?first.getAttribute('onclick'):'';
  if(first){ first.click(); await sleep(500); }
  o.pairHash=location.hash; o.pairBoxes=[...document.querySelectorAll('.syn-box')].map(b=>b.textContent.replace(/\s+/g,' ').trim());
  o.pairRows=document.querySelectorAll('.syn-g').length; o.pairTitle=(document.querySelector('.syn-pair h2')||{}).textContent||'';
  const m=/^#pair\/([^\/]+)\/([^\/]+)$/.exec(location.hash); o.pairNames=m?[decodeURIComponent(m[1]),decodeURIComponent(m[2])]:null;
  if(m){ const h=location.hash; await new Promise(r=>{ location.hash='#'; setTimeout(r,300); }); go('home'); await sleep(300);
    location.hash=h; await sleep(1200); o.deepTitle=(document.querySelector('.syn-pair h2')||{}).textContent||''; }
  o.m={sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth};
  return o; }"""

async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--src', default=os.path.join(HERE, '..', 'index.html')); a = ap.parse_args()
    fails = []
    def ok(c, m):
        print(('  ok   ' if c else '  FAIL ') + m)
        if not c: fails.append(m)
    tmp = tempfile.mkdtemp(prefix='syn_'); xlsx = os.path.join(tmp, 'big.xlsx'); make_big_xlsx(xlsx)
    enc = urllib.parse.quote(NICK, safe='')
    ALLN = sorted({r[2] for r in openpyxl.load_workbook(xlsx, read_only=True)['CLASSIC_NORMAL'].iter_rows(min_row=2, values_only=True)})
    async def run(pg):
        await pg.evaluate(OPEN, '#p/' + enc); return await pg.evaluate(JS, {'nick': NICK, 'names': ALLN})
    for vw, nm in ((1280, 'PC'), (360, '폰')):
        r = await R.replay(os.path.abspath(a.src), xlsx=xlsx, now=synth.NOW, out=None, shots=False, cats=('rift',), viewport=(vw, 900), quiet=True, after=run, timeout_s=300)
        o = r['after']; lg = r['meta']['log']
        cm = o['canon']; exp_same, exp_opp = count(xlsx, NICK, lambda n: cm.get(n, n))
        def eq(web, exp):
            bad = [(k, web.get(k), exp.get(k)) for k in set(web) | set(exp) if (web.get(k) or [0, 0]) != (exp.get(k) or [0, 0])]
            return bad
        b1, b2 = eq(o['same'], exp_same), eq(o['opp'], exp_opp)
        ok(not b1 and exp_same, '%s A1 같은 팀 판·승 = 시트 직접 센 값 (%d명) %s' % (nm, len(exp_same), b1[:3]))
        ok(not b2 and exp_opp, '%s A2 상대 판·승 = 시트 직접 센 값 (%d명) %s' % (nm, len(exp_opp), b2[:3]))
        ok(o['card'] and (nm == '폰' or o['cardVisible']), '%s B1 🤝 카드가 분석 탭에 있다 %s' % (nm, o['blocks'] and [b['h'] for b in o['blocks']]))
        names = [b['h'] for b in o['blocks']]
        lim = {'잘 맞는 팀원': 5, '나를 잘 잡는 상대': 3, '내가 잘 잡는 상대': 3}
        limof = lambda h: next((v for k, v in lim.items() if h.startswith(k)), 0)
        ok(all(len(b['rows']) <= limof(b['h']) for b in o['blocks']), '%s B2 TOP 개수 제한 (5/3/3) %s' % (nm, [(b['h'], len(b['rows'])) for b in o['blocks']]))
        ok(all(int(x['n'].split()[-1].rstrip('판')) >= 10 for b in o['blocks'] for x in b['rows']), '%s B3 전부 10판↑' % nm)
        ok(all(x['up'] for b in o['blocks'] if b['h'].startswith(('잘 맞는 팀원','내가 잘 잡는 상대')) for x in b['rows']) and all(not x['up'] for b in o['blocks'] if b['h'].startswith('나를 잘 잡는 상대') for x in b['rows']), '%s B4 같은 팀 목록은 50%%↑만(역시너지 비공개) · 천적은 50%%↓만' % nm)
        ok(o['tbRows'] > 0 and not any('낮은' in t for t in o['sortBtns']), '%s B5 전체 보기 표(%s줄) · 낮은 순 정렬 버튼 없음 %s' % (nm, o['tbRows'], o['sortBtns']))
        ok(all(('%' not in t) or int(t.split('·')[1].strip().rstrip('%')) >= 50 for t in o['tbSame']), '%s B6 전체 보기 표의 같은 팀 칸은 50%%↑만 승률을 보인다(낮으면 판수만) %s' % (nm, [t for t in o['tbSame'] if '%' in t and int(t.split('·')[1].strip().rstrip('%')) < 50][:3]))
        ok(o['pairNames'] and o['pairNames'][0] == NICK, '%s C1 이름 → 1:1 화면 %s' % (nm, o['pairHash'][:60]))
        if o['pairNames']:
            other = o['pairNames'][1]; es, eo = exp_same.get(other, [0, 0]), exp_opp.get(other, [0, 0])
            txt = ' | '.join(o['pairBoxes'])
            ok(('%d판' % es[0]) in o['pairBoxes'][0] and ('%d판' % eo[0]) in o['pairBoxes'][1], '%s C2 1:1 숫자가 시트 값과 같다 (같은 팀 %s · 상대 %s) · %s' % (nm, es, eo, txt[:90]))
            ok(o['pairRows'] == min(40, es[0] + eo[0]), '%s C3 판 목록 %s줄 = min(40, %d)' % (nm, o['pairRows'], es[0] + eo[0]))
            ok(o['deepTitle'] and o['deepTitle'] == o['pairTitle'], '%s C4 주소로 바로 열어도 같은 화면' % nm)
        ok(o['m']['sw'] <= o['m']['cw'], '%s D1 가로 넘침 0 (%s ≤ %s)' % (nm, o['m']['sw'], o['m']['cw']))
        ok(not lg['pageerror'] and not [c for c in lg['console'] if 'error' in str(c).lower()], '%s D2 콘솔·페이지 오류 0 %s' % (nm, (lg['pageerror'] or lg['console'])[:2]))
    print('\n%s' % ('PASS' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)

if __name__ == '__main__':
    asyncio.run(main())
