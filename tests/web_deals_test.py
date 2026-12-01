# -*- coding: utf-8 -*-
"""🛒 특가·장비(#deals) 시험 — `python3 tests/web_deals_test.py`
  A 라운지 구역에 「🛒 특가」 탭이 있고, 누르면 #deals 가 열린다
  B 카드 8장 — 링크가 실제 쿠팡 파트너스 단축링크(https://link.coupang.com/a/…)이고 새 창(target=_blank)으로 연다
  C 카드의 상품명·가격이 data/deals.json 과 같고, 할인 상품에는 할인율 배지가 붙는다
  D 카테고리 칩: 전체 8 → 마우스 2 → 키보드 1 → 전체 8
  E 대가성 문구(쿠팡 파트너스)가 화면 위·아래 두 번 보인다
  F 주소창 #deals 로 바로 들어와도 열린다
  G PC(1440×900)·폰(360×800) 가로 넘침 0 · 콘솔 오류 0
"""
import asyncio, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
import web_ideal_test as WI
SRC = os.path.join(os.path.dirname(HERE), 'index.html')
DATA = json.load(open(os.path.join(os.path.dirname(HERE), 'data', 'deals.json'), encoding='utf-8'))
fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)

CARDS_JS = """()=>[...document.querySelectorAll('.dl-card')].map(c=>({
  n:c.querySelector('.dl-name').textContent.trim(),
  href:c.querySelector('a.dl-thumb').getAttribute('href'),
  go:c.querySelector('a.dl-go').getAttribute('href'),
  img:c.querySelector('img').getAttribute('src'),
  won:c.querySelector('.dl-won').textContent.trim(),
  off:c.querySelector('.dl-off')?c.querySelector('.dl-off').textContent.trim():null,
  was:c.querySelector('.dl-was')?c.querySelector('.dl-was').textContent.trim():null,
  cat:c.querySelector('.dl-cat').textContent.trim(),
  target:c.querySelector('a.dl-thumb').getAttribute('target'),
  rel:c.querySelector('a.dl-thumb').getAttribute('rel')||''
}))"""
OV_JS = "()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})"

async def scene(pg):
    out = {}
    await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec[data-g=lounge]');if(b)b.click()}"); await pg.wait_for_timeout(500)
    out['tabs'] = await pg.evaluate("()=>[...document.querySelectorAll('.tabs .tab')].map(t=>t.textContent.trim())")
    await pg.evaluate("()=>{const t=[...document.querySelectorAll('.tabs .tab')].find(t=>t.textContent.includes('특가'));if(t)t.click()}")
    await pg.wait_for_selector('#dlGrid .dl-card', timeout=10000); await pg.wait_for_timeout(700)
    out['hash'] = await pg.evaluate("()=>location.hash")
    out['cards'] = await pg.evaluate(CARDS_JS)
    out['disc'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-disc')].map(e=>e.textContent.trim())")
    out['chips'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-chip')].map(b=>b.textContent.trim())")
    out['sel'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-chip.on')].map(b=>b.textContent.trim())")
    out['foot'] = await pg.evaluate("()=>{const f=document.querySelector('.dl-foot');return f?f.textContent.trim():''}")
    out['root'] = await pg.evaluate("()=>{const r=document.getElementById('dlRoot');return r?r.className:''}")
    out['ov_pc'] = await pg.evaluate(OV_JS)
    await pg.click(".dl-chip:has-text('마우스')"); await pg.wait_for_timeout(250)
    out['f_mouse'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-card .dl-name')].map(e=>e.textContent.trim())")
    await pg.click(".dl-chip:has-text('키보드')"); await pg.wait_for_timeout(250)
    out['f_kb'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-card .dl-name')].map(e=>e.textContent.trim())")
    await pg.click(".dl-chip:has-text('전체')"); await pg.wait_for_timeout(250)
    out['f_all'] = await pg.evaluate("()=>document.querySelectorAll('.dl-card').length")
    # 주소창 #deals 딥링크(다른 화면에 있다가 해시가 바뀐 경우)
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(400)
    await pg.evaluate("()=>{location.hash='#deals'}"); await pg.wait_for_timeout(1200)
    out['deep'] = await pg.evaluate("()=>({hash:location.hash,cards:document.querySelectorAll('.dl-card').length,tab:(document.querySelector('.tabs .tab.on')||{}).textContent||''})")
    out['ov_after'] = await pg.evaluate(OV_JS)
    return out

async def main():
    tmp = tempfile.mkdtemp(prefix='deals_'); xlsx = os.path.join(tmp, 's.xlsx'); WI.build_xlsx(xlsx)
    items = DATA['items']
    for name, vp in (('PC 1440×900', (1440, 900)), ('폰 360×800', (360, 800))):
        res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=vp, after=scene)
        o = res['after']; log = res['meta']['log']
        print('==', name)
        ok(any('특가' in t for t in o['tabs']), 'A 라운지 탭에 「🛒 특가」 %s' % o['tabs'])
        ok(o['hash'] == '#deals' and o['root'] == 'dl-wrap', 'A 탭을 누르면 #deals 화면이 열린다 %s %s' % (o['hash'], o['root']))
        ok([c['n'] for c in o['cards']] == [i['name'] for i in items], 'B·C 카드 %d장 · 상품명이 data/deals.json 과 같다' % len(items))
        ok(all(c['href'].startswith('https://link.coupang.com/a/') for c in o['cards']), 'B 링크가 모두 실제 쿠팡 파트너스 단축링크 %s' % [c['href'] for c in o['cards']][:2])
        ok(all(c['go'] == c['href'] and c['target'] == '_blank' and 'noopener' in c['rel'] for c in o['cards']), 'B 카드 이미지·버튼 모두 같은 단축링크 · 새 창(noopener)')
        ok(all(c['href'] == i['url'] for c, i in zip(o['cards'], items)), 'B 카드 링크가 JSON 의 url 과 1:1')
        ok(all(c['img'] == i['image'] for c, i in zip(o['cards'], items)), 'B 썸네일이 JSON 의 image 와 1:1')
        ok([c['won'] for c in o['cards']] == ['{:,}원'.format(int(i['price'])) for i in items], 'C 가격 표기 일치 %s' % [c['won'] for c in o['cards']])
        ok([c['off'] for c in o['cards']] == [(str(i['discountRate']) + '%') if i.get('discountRate') else None for i in items], 'C 할인 상품만 할인율 배지 %s' % [c['off'] for c in o['cards']])
        ok([c['cat'] for c in o['cards']] == [i['category'] for i in items], 'C 카테고리 딱지 %s' % sorted(set(c['cat'] for c in o['cards'])))
        ok(o['chips'] == ['전체', '마우스', '키보드', '헤드셋', '모니터', '모니터암', '마우스패드', '마이크'] and o['sel'] == ['전체'], 'D 카테고리 칩 순서·기본 선택 %s %s' % (o['chips'], o['sel']))
        ok(len(o['f_mouse']) == 2 and len(o['f_kb']) == 1 and o['f_all'] == 8, 'D 칩 거르기 마우스 2 · 키보드 1 · 전체 8 (%d/%d/%d)' % (len(o['f_mouse']), len(o['f_kb']), o['f_all']))
        ok(len(o['disc']) == 2 and all('쿠팡 파트너스 활동의 일환으로' in d and '수수료' in d for d in o['disc']), 'E 대가성 문구 위·아래 %d회' % len(o['disc']))
        ok('가격' in o['foot'], 'E 가격 변동 안내 문구 있음')
        ok(o['deep']['hash'] == '#deals' and o['deep']['cards'] == 8 and '특가' in o['deep']['tab'], 'F #deals 딥링크로 바로 열린다 %s' % o['deep'])
        ok(o['ov_pc']['sw'] <= o['ov_pc']['cw'] and o['ov_after']['sw'] <= o['ov_after']['cw'], 'G 가로 넘침 0 (%s / %s)' % (o['ov_pc'], o['ov_after']))
        ok(not log['pageerror'] and not log['console'], 'G 콘솔 오류 0 %s' % (log['pageerror'] + log['console']))
    print('ALL PASS' if not fails else 'FAIL %d' % len(fails))
    return 1 if fails else 0

sys.exit(asyncio.run(main()))
