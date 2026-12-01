# -*- coding: utf-8 -*-
"""🛒 롤은 장비빨(#deals) 시험 — `python3 tests/web_deals_test.py`
  A 상단 구역 바 = 내전 · 대회 · 라운지 · 🛒 롤은 장비빨 (라운지 바로 옆) · 라운지 하위 탭엔 특가가 없다
  B 「🛒 롤은 장비빨」을 누르면 #deals 가 열리고, 주소창 #deals 로 바로 들어와도 열린다
  C 카드 25장(맛장유 Pick 17종 포함) — 링크가 실제 쿠팡 파트너스 단축링크(https://link.coupang.com/a/…)이고 새 창(target=_blank)으로 연다
  D 카드의 상품명·가격이 data/deals.json 과 같고, 할인 상품에는 할인율 배지가 붙는다
  E 칩은 묶음(group) 기준 5개뿐: 전체 25 → 게이밍 기어 11 → 식품·건강 9 → 음향·테크 3 → 생활·뷰티 2 → 전체 25
  E2 카드 딱지는 상품종류(category) 그대로 (마우스·요거트·스피커 …)
  F 대가성 문구(쿠팡 파트너스)가 화면 위·아래 두 번 보인다
  G ⭐ 맛장유 Pick — item.pick 카드가 맨 앞에 오고 「⭐ 맛장유 Pick」 금색 배지·dl-pick 강조가 붙는다(다른 카드엔 없음)
  H 홈 「귀살대」 밑 빈 자리 랜덤 픽 카드 — 픽 상품만 뽑고, 배지·상품명·가격·쿠팡 링크·대가성 문구가 있고 🎲 으로 다른 픽이 나온다
  I 폰(360) · PC(1440) 가로 넘침 0 · 상단 구역 버튼이 한 줄 · 콘솔 오류 0
"""
import asyncio, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
import web_ideal_test as WI
SRC = os.path.join(os.path.dirname(HERE), 'index.html')
DATA = json.load(open(os.path.join(os.path.dirname(HERE), 'data', 'deals.json'), encoding='utf-8'))
PICKS = [it for it in DATA['items'] if it.get('pick')]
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
  pick:c.querySelector('.dl-pickbadge')?c.querySelector('.dl-pickbadge').textContent.trim():null,
  cls:c.className,
  target:c.querySelector('a.dl-thumb').getAttribute('target'),
  rel:c.querySelector('a.dl-thumb').getAttribute('rel')||''
}))"""
OV_JS = "()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})"
MJP_JS = """()=>{const h=document.querySelector('.mjp-mount'); if(!h) return null; const c=h.querySelector('.mjp');
  return {hidden:h.hidden, id:h.dataset.id||null, hasCard:!!c,
    name:c?c.querySelector('.mjp-nm').textContent.trim():null,
    price:c?c.querySelector('.mjp-pr b').textContent.trim():null,
    badge:c?c.querySelector('.mjp-badge').textContent.trim():null,
    go:c?c.querySelector('.mjp-go').textContent.trim():null,
    disc:c?c.querySelector('.mjp-disc').textContent.trim():null,
    href:c?c.querySelector('.mjp-in').getAttribute('href'):null,
    target:c?c.querySelector('.mjp-in').getAttribute('target'):null,
    img:c?c.querySelector('.mjp-th').getAttribute('src'):null,
    inAsk:!!h.closest('.kzboard') || !!h.closest('.kzleague') };}"""

async def scene(pg):
    out = {}
    # ── A: 홈 상단 구역 바
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(700)
    out['sec'] = await pg.evaluate("()=>[...document.querySelectorAll('.secnav .sec')].map(b=>b.textContent.trim())")
    out['sec_rects'] = await pg.evaluate("""()=>[...document.querySelectorAll('.secnav .sec')].map(b=>{const r=b.getBoundingClientRect();
        return {t:b.textContent.trim(),w:Math.round(r.width),h:Math.round(r.height)}})""")
    await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec[data-g=lounge]');if(b)b.click()}"); await pg.wait_for_timeout(500)
    out['lounge_tabs'] = await pg.evaluate("()=>[...document.querySelectorAll('.tabs .tab')].map(t=>t.textContent.trim())")
    # ── H: 홈 랜덤 픽 카드 (테스트 데이터엔 십이귀월 보드가 없어 같은 자리에 칸을 만들어 확인한다)
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(600)
    out['mjp_src'] = await pg.evaluate("""()=>({mounts:document.querySelectorAll('.mjp-mount').length})""")
    out['mjp1'] = await pg.evaluate("""async ()=>{const hv=document.querySelector('.hv2'); if(!hv) return {err:'no home'};
      const h=document.createElement('div'); h.className='mjp-mount'; h.id='mjpTest'; hv.appendChild(h); mjPickPaint();
      await new Promise(r=>setTimeout(r,1400));
      const q=document.querySelector('#mjpTest'); const c=q?q.querySelector('.mjp'):null;
      return {hidden:q?q.hidden:null, id:q?q.dataset.id:null, hasCard:!!c,
        name:c?c.querySelector('.mjp-nm').textContent.trim():null,
        price:c?c.querySelector('.mjp-pr b').textContent.trim():null,
        badge:c?c.querySelector('.mjp-badge').textContent.trim():null,
        go:c?c.querySelector('.mjp-go').textContent.trim():null,
        disc:c?c.querySelector('.mjp-disc').textContent.trim():null,
        href:c?c.querySelector('.mjp-in').getAttribute('href'):null,
        target:c?c.querySelector('.mjp-in').getAttribute('target'):null,
        img:c?c.querySelector('.mjp-th').getAttribute('src'):null};}""")
    out['mjp1']['sec_pick_ids'] = [str(it['id']) for it in PICKS]
    out['mjp1']['pick_names'] = [it['name'] for it in PICKS]
    try:
        await pg.evaluate("()=>mjPickShuffle()"); await pg.wait_for_timeout(300)
        out['mjp_shuf'] = await pg.evaluate(MJP_JS)
    except Exception as e:
        out['mjp_shuf'] = {'err': str(e)[:120]}
    await pg.evaluate("()=>{const h=document.getElementById('mjpTest'); if(h) h.remove()}")
    # ── B: 상단 「🛒 롤은 장비빨」 로 열기
    await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec[data-g=deals]');if(b)b.click()}")
    try:
        await pg.wait_for_selector('#dlGrid .dl-card', timeout=12000)
    except Exception as e:
        out['open_err'] = str(e)[:200]
    await pg.wait_for_timeout(700)
    out['hash'] = await pg.evaluate("()=>location.hash")
    out['hero'] = await pg.evaluate("()=>{const h=document.querySelector('.dl-hero h2');return h?h.textContent.trim():''}")
    out['sec_on'] = await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec.on');return b?b.textContent.trim():''}")
    out['subtab'] = await pg.evaluate("()=>[...document.querySelectorAll('.tabs .tab')].length")
    out['cards'] = await pg.evaluate(CARDS_JS)
    out['disc'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-disc')].map(e=>e.textContent.trim())")
    out['chips'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-chip')].map(b=>b.textContent.trim())")
    out['sel'] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-chip.on')].map(b=>b.textContent.trim())")
    out['foot'] = await pg.evaluate("()=>{const f=document.querySelector('.dl-foot');return f?f.textContent.trim():''}")
    out['root'] = await pg.evaluate("()=>{const r=document.getElementById('dlRoot');return r?r.className:''}")
    out['ov_pc'] = await pg.evaluate(OV_JS)
    out['f'] = {}
    for chip in ('게이밍 기어', '식품·건강', '음향·테크', '생활·뷰티'):
        await pg.click(".dl-chip:has-text('%s')" % chip); await pg.wait_for_timeout(250)
        out['f'][chip] = await pg.evaluate("()=>[...document.querySelectorAll('.dl-card')].map(c=>c.querySelector('.dl-name').textContent.trim())")
    await pg.click(".dl-chip:has-text('전체')"); await pg.wait_for_timeout(250)
    out['f_all'] = await pg.evaluate("()=>document.querySelectorAll('.dl-card').length")
    # B: 주소창 #deals 딥링크(다른 화면에 있다가 해시가 바뀐 경우)
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(400)
    await pg.evaluate("()=>{location.hash='#deals'}"); await pg.wait_for_timeout(1500)
    out['deep'] = await pg.evaluate("()=>({hash:location.hash,cards:document.querySelectorAll('.dl-card').length,hero:(document.querySelector('.dl-hero h2')||{}).textContent||'',secOn:(document.querySelector('.secnav .sec.on')||{}).textContent||''})")
    out['ov_after'] = await pg.evaluate(OV_JS)
    return out

async def main():
    tmp = tempfile.mkdtemp(prefix='deals_'); xlsx = os.path.join(tmp, 's.xlsx'); WI.build_xlsx(xlsx)
    items = DATA['items']
    src = open(SRC, encoding='utf-8').read()
    print('== 소스')
    ok(src.count('<div class="mjp-mount" hidden></div>') == 1, 'H 홈 판(십이귀월 보드) 안에 랜덤 픽 칸이 하나 있다')
    ok(src.index('mjp-mount') > src.index('kz-corps') and src.index('mjp-mount') < src.index('function kizukiBoard'), 'H 그 칸은 귀살대(kz-corps) 다음 · 내부티어 버튼 아래다')
    ok('mjPickPaint();' in src and src.index('mjPickPaint();') > src.index('function renderHome'), 'H 홈을 그릴 때마다 다시 뽑는다')
    ok('쿠팡 파트너스 활동으로 일정액의 수수료를 제공받을 수 있습니다.' in src, 'H 카드에 대가성 문구가 있다')
    for name, vp in (('PC 1440×900', (1440, 900)), ('폰 360×800', (360, 800))):
        res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=vp, after=scene)
        o = res['after']; log = res['meta']['log']
        print('==', name)
        ok(o['sec'] == ['내전', '대회', '라운지', '🛒 롤은 장비빨'], 'A 상단 구역 = 내전 · 대회 · 라운지 · 🛒 롤은 장비빨 %s' % o['sec'])
        ok(o['sec'][-1].endswith('롤은 장비빨') and o['sec'][-2] == '라운지', 'A 「롤은 장비빨」이 라운지 바로 옆이다')
        ok(all('특가' not in t for t in o['lounge_tabs']) and '미니게임' in o['lounge_tabs'], 'A 라운지 하위 탭엔 특가가 없다 %s' % o['lounge_tabs'])
        ok(all(32 <= r['h'] <= 46 for r in o['sec_rects']), 'I 상단 구역 버튼이 한 줄(높이 32~46) %s' % [(r['t'], r['h']) for r in o['sec_rects']])
        # H 랜덤 픽
        m = o['mjp1'] or {}
        ok(m.get('hasCard') and not m.get('hidden') and m.get('badge') == '⭐ 맛장유 Pick', 'H 홈에 「⭐ 맛장유 Pick」 카드가 뜬다 %s' % {k: m.get(k) for k in ('hasCard', 'hidden', 'badge')})
        ok(m.get('id') in m.get('sec_pick_ids', []), 'H 픽 상품 중에서 뽑는다 %s in %s' % (m.get('id'), m.get('sec_pick_ids')))
        ok(m.get('name') in m.get('pick_names', []), 'H 상품명이 data/deals.json 의 픽과 같다 %s' % (m.get('name') or '')[:40])
        ok(m.get('href', '').startswith('https://link.coupang.com/a/') and m.get('target') == '_blank', 'H 「쿠팡에서 보기」가 단축링크 · 새 창 %s' % m.get('href'))
        ok(bool(m.get('price')) and m.get('price').endswith('원'), 'H 가격 표기 %s' % m.get('price'))
        ok(m.get('disc') == '쿠팡 파트너스 활동으로 일정액의 수수료를 제공받을 수 있습니다.', 'H 대가성 문구 %s' % m.get('disc'))
        ok(m.get('img', '') == [it['image'] for it in PICKS if str(it['id']) == m.get('id')][0] and 'coupangcdn.com' in m.get('img', ''), 'H 썸네일 이미지가 JSON 의 image %s' % (m.get('img') or '')[:48])
        sh = o['mjp_shuf'] or {}
        ok(sh.get('id') and sh.get('id') != m.get('id'), 'H 🎲 을 누르면 다른 픽이 나온다 %s → %s' % (m.get('id'), sh.get('id')))
        # B
        ok(o.get('hash') == '#deals' and o.get('root') == 'dl-wrap' and o.get('open_err') is None, 'B 「🛒 롤은 장비빨」을 누르면 #deals 가 열린다 %s %s' % (o.get('hash'), o.get('root')))
        ok(o.get('hero') == '🛒 롤은 장비빨' and o.get('sec_on') == '🛒 롤은 장비빨', 'B 화면 제목·상단 구역이 「🛒 롤은 장비빨」 %s / %s' % (o.get('hero'), o.get('sec_on')))
        ok(o.get('subtab') == 0, 'B 한 칸짜리 구역이라 하위 탭 줄은 그리지 않는다 %s' % o.get('subtab'))
        ok([c['n'] for c in o['cards']] == [i['name'] for i in items], 'C·D 카드 %d장 · 상품명이 data/deals.json 과 같다' % len(items))
        ok(all(c['href'].startswith('https://link.coupang.com/a/') for c in o['cards']), 'C 링크가 모두 실제 쿠팡 파트너스 단축링크 %s' % [c['href'] for c in o['cards']][:2])
        ok(all(c['go'] == c['href'] and c['target'] == '_blank' and 'noopener' in c['rel'] for c in o['cards']), 'C 카드 이미지·버튼 모두 같은 단축링크 · 새 창(noopener)')
        ok(all(c['href'] == i['url'] for c, i in zip(o['cards'], items)), 'C 카드 링크가 JSON 의 url 과 1:1')
        ok(all(c['img'] == i['image'] for c, i in zip(o['cards'], items)), 'C 썸네일이 JSON 의 image 와 1:1')
        ok([c['won'] for c in o['cards']] == ['{:,}원'.format(int(i['price'])) for i in items], 'D 가격 표기 일치 %s' % [c['won'] for c in o['cards']])
        ok([c['off'] for c in o['cards']] == [(str(i['discountRate']) + '%') if i.get('discountRate') else None for i in items], 'D 할인 상품만 할인율 배지 %s' % [c['off'] for c in o['cards']])
        ok([c['cat'] for c in o['cards']] == [i['category'] for i in items], 'D 카테고리 딱지 %s' % sorted(set(c['cat'] for c in o['cards'])))
        groups = []
        for i in items:
            g = i.get('group') or i.get('category')
            if g not in groups: groups.append(g)
        ok(o['chips'] == ['전체'] + groups and o['sel'] == ['전체'], 'E 칩은 묶음 기준 %d개 · 기본 선택 전체 %s %s' % (len(groups) + 1, o['chips'], o['sel']))
        ok(len(o['chips']) <= 6 and all(g in ('게이밍 기어', '음향·테크', '식품·건강', '생활·뷰티') for g in groups), 'E 칩이 지저분해지지 않게 4묶음(+전체)로만 %s' % o['chips'])
        for chip in groups:
            want = [i['name'] for i in items if (i.get('group') or i.get('category')) == chip]
            ok(o['f'][chip] == want and len(want) > 0, 'E 「%s」 칩 → %d장 %s' % (chip, len(want), [n[:14] for n in want][:3]))
        ok(o['f_all'] == len(items), 'E 전체 칩으로 되돌아오면 %d장' % o['f_all'])
        ok(o['f']['게이밍 기어'][0] == [i['name'] for i in items if i['id'] == 'mouse-atk-f1v3-ultimate'][0], 'E 게이밍 기어 칩에서도 픽(ATK F1 V3 Ultimate+)이 맨 앞 %s' % (o['f'].get('게이밍 기어') or [''])[0][:40])
        ok(o['f']['식품·건강'][0] == [i['name'] for i in items if i['id'] == 'food-blueberry-organic-900g'][0], 'E 식품·건강 칩 첫 카드도 픽 %s' % (o['f'].get('식품·건강') or [''])[0][:40])
        picks = [i for i, c in enumerate(o['cards']) if c['pick']]
        ok(picks == [i for i, it in enumerate(items) if it.get('pick')] and all('dl-pick' in o['cards'][i]['cls'].split() for i in picks),
           'G 픽 카드가 맨 앞 %s' % picks)
        ok(all(c['pick'] == ('⭐ ' + it['pick']) and 'dl-pick' in c['cls'].split() for c, it in zip(o['cards'], items) if it.get('pick')),
           'G 픽 카드에 「⭐ 맛장유 Pick」 배지 · dl-pick 강조 %s' % [c['pick'] for c in o['cards']][:2])
        ok(all(c['pick'] is None and 'dl-pick' not in c['cls'] for c, it in zip(o['cards'], items) if not it.get('pick')), 'G 픽이 아닌 카드에는 배지가 없다')
        ok(o['disc'] == [DATA['disclosure'], DATA['disclosure']], 'F 대가성 문구(「이 페이지는 …」) 위·아래 %d회 · 문구 일치' % len(o['disc']))
        ok('가격' in o['foot'], 'F 가격 변동 안내 문구 있음')
        ok(o['deep']['hash'] == '#deals' and o['deep']['cards'] == len(items) and o['deep']['hero'] == '🛒 롤은 장비빨', 'B #deals 딥링크로 바로 열린다 %s' % o['deep'])
        ok(o['ov_pc']['sw'] <= o['ov_pc']['cw'] and o['ov_after']['sw'] <= o['ov_after']['cw'], 'I 가로 넘침 0 (%s / %s)' % (o['ov_pc'], o['ov_after']))
        ok(not log['pageerror'] and not log['console'], 'I 콘솔 오류 0 %s' % (log['pageerror'] + log['console']))
    print('ALL PASS' if not fails else 'FAIL %d' % len(fails))
    return 1 if fails else 0

sys.exit(asyncio.run(main()))
