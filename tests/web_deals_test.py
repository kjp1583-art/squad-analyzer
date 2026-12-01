# -*- coding: utf-8 -*-
"""🛒 롤은 장비빨(#deals) 시험 — `python3 tests/web_deals_test.py`
  A 상단 구역 바 = 내전 · 대회 · 라운지 · 🛒 롤은 장비빨 (라운지 바로 옆) · 라운지 하위 탭엔 특가가 없다
  B 「🛒 롤은 장비빨」을 누르면 #deals 가 열리고, 주소창 #deals 로 바로 들어와도 열린다
  C 카드 52장(맛장유 Pick 36종 포함) — 링크가 실제 쿠팡 파트너스 단축링크(https://link.coupang.com/a/…)이고 새 창(target=_blank)으로 연다
  D 카드의 상품명·가격이 data/deals.json 과 같고, 할인 상품에는 할인율 배지가 붙는다
  E 칩은 묶음(group) 기준 5개뿐: 전체 52 → 게이밍 기어 14 → 음향·테크 10 → 식품·건강 14 → 생활·뷰티 14 → 전체 52
  E2 카드 딱지는 상품종류(category) 그대로 (마우스·요거트·스피커 …)
  F 대가성 문구(쿠팡 파트너스)가 화면 위·아래 두 번 보인다
  G ⭐ 맛장유 Pick — item.pick 카드가 맨 앞에 오고 「⭐ 맛장유 Pick」 금색 배지·dl-pick 강조가 붙는다(다른 카드엔 없음)
  H 홈 「귀살대」 밑 빈 자리 랜덤 픽 카드 — 부제는 「건강정보에 미쳐있는 맛장유가 고른템」, 픽 상품 중 서로 다른 3개가 위아래 세 줄로 뜨고, 줄마다 배지·상품명·가격·할인율·쿠팡 링크가 있으며 대가성 문구는 목록 아래 한 번 · 🎲 을 누르면 지금 3개를 뺀 다른 3개가 나온다
  J 카드 맨 밑 「롤은 장비빨 전체 목록 보기 →」를 누르면 #deals 전체 목록(52장)이 열린다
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
  const rows=[...h.querySelectorAll('.mjp-in')].map(a=>({name:a.querySelector('.mjp-nm').textContent.trim(),
    price:a.querySelector('.mjp-pr b').textContent.trim(),
    off:a.querySelector('.mjp-off')?a.querySelector('.mjp-off').textContent.trim():null,
    go:a.querySelector('.mjp-go').textContent.trim(),
    href:a.getAttribute('href'), target:a.getAttribute('target'), rel:a.getAttribute('rel')||'',
    img:a.querySelector('.mjp-th').getAttribute('src'),
    top:Math.round(a.getBoundingClientRect().top), left:Math.round(a.getBoundingClientRect().left)}));
  const disc=c?c.querySelector('.mjp-disc'):null;
  const last=rows.length?rows[rows.length-1]:null;
  return {hidden:h.hidden, ids:(h.dataset.ids||'').split(',').filter(Boolean), id:h.dataset.id||null, hasCard:!!c,
    badge:c?c.querySelector('.mjp-badge').textContent.trim():null,
    tt:c?c.querySelector('.mjp-tt').textContent.trim():null,
    ttClip:(()=>{const e=c&&c.querySelector('.mjp-tt'); return e?(e.scrollWidth>e.clientWidth+1):null;})(),
    disc:disc?disc.textContent.trim():null,
    discCount:c?c.querySelectorAll('.mjp-disc').length:0,
    discAfter:!!(disc&&last&&Math.round(disc.getBoundingClientRect().top)>=last.top),
    rows:rows,
    ov:{sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth},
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
      const h=document.createElement('div'); h.className='mjp-mount'; h.id='mjpTest'; if(window.innerWidth<700) h.style.width='280px'; hv.appendChild(h); mjPickPaint();
      await new Promise(r=>setTimeout(r,1400));
      return (()=>{const q=document.querySelector('#mjpTest'); if(!q) return {err:'no mount'};
        const c=q.querySelector('.mjp');
        const rows=[...q.querySelectorAll('.mjp-in')].map(a=>({name:a.querySelector('.mjp-nm').textContent.trim(),
          price:a.querySelector('.mjp-pr b').textContent.trim(),
          off:a.querySelector('.mjp-off')?a.querySelector('.mjp-off').textContent.trim():null,
          go:a.querySelector('.mjp-go').textContent.trim(),
          href:a.getAttribute('href'), target:a.getAttribute('target'), rel:a.getAttribute('rel')||'',
          img:a.querySelector('.mjp-th').getAttribute('src'),
          top:Math.round(a.getBoundingClientRect().top), left:Math.round(a.getBoundingClientRect().left)}));
        const disc=c?c.querySelector('.mjp-disc'):null;
        const last=rows.length?rows[rows.length-1]:null;
        return {hidden:q.hidden, ids:(q.dataset.ids||'').split(',').filter(Boolean), id:q.dataset.id||null, hasCard:!!c,
          badge:c?c.querySelector('.mjp-badge').textContent.trim():null,
          tt:c?c.querySelector('.mjp-tt').textContent.trim():null,
          ttClip:(()=>{const e=c&&c.querySelector('.mjp-tt'); return e?(e.scrollWidth>e.clientWidth+1):null;})(),
          disc:disc?disc.textContent.trim():null,
          discCount:c?c.querySelectorAll('.mjp-disc').length:0,
          discAfter:!!(disc&&last&&Math.round(disc.getBoundingClientRect().top)>=last.top),
          rows:rows, ov:{sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}};})();}""")
    out['mjp1']['sec_pick_ids'] = [str(it['id']) for it in PICKS]
    out['mjp1']['pick_names'] = [it['name'] for it in PICKS]
    out['mjp1']['pick_by_id'] = [{'id': str(it['id']), 'name': it['name'], 'price': '{:,}원'.format(int(it['price'])),
                                  'off': (str(it['discountRate']) + '%') if it.get('discountRate') else None,
                                  'url': it['url'], 'image': it['image']} for it in PICKS]
    try:
        await pg.evaluate("()=>mjPickShuffle()"); await pg.wait_for_timeout(300)
        out['mjp_shuf'] = await pg.evaluate(MJP_JS)
        await pg.evaluate("()=>mjPickShuffle()"); await pg.wait_for_timeout(300)
        out['mjp_shuf2'] = await pg.evaluate(MJP_JS)
    except Exception as e:
        out['mjp_shuf'] = {'err': str(e)[:120]}
    out['mjp_unit'] = await pg.evaluate("""()=>{const L=mjPickList();
      const ids=x=>x.map(it=>String(it.id));
      return {n:L.length, three:ids(mjPickDraw(L,[])),
        one:ids(mjPickDraw(L.slice(0,1),[])),
        excl:ids(mjPickDraw(L, L.map(it=>String(it.id)))),
        dup:(()=>{for(let i=0;i<40;i++){const p=ids(mjPickDraw(L,[])); if(new Set(p).size!==p.length) return true;} return false;})()};}""")
    # ── J: 카드 맨 밑 「롤은 장비빨 전체 목록 보기 →」 → #deals
    out['mjp_cta'] = await pg.evaluate("""()=>{const q=document.querySelector('#mjpTest .mjp'); if(!q) return null;
      const b=q.querySelector('.mjp-all'); if(!b) return {err:'no button'};
      const rows=[...q.querySelectorAll('.mjp-in')], last=rows[rows.length-1];
      const rb=b.getBoundingClientRect(), rc=q.getBoundingClientRect();
      return {tag:b.tagName, txt:b.textContent.trim(), cls:b.className,
        afterList: !!(last && rb.top >= last.getBoundingClientRect().top),
        afterDisc: (()=>{const d=q.querySelector('.mjp-disc'); return !!(d && rb.top >= d.getBoundingClientRect().top);})(),
        w:Math.round(rb.width), inner:Math.round(rc.width - 22), ov:{sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}};}""")
    out['mjp_cta_click'] = await pg.evaluate("""async ()=>{const b=document.querySelector('#mjpTest .mjp-all'); if(!b) return {err:'no button'};
      b.click(); await new Promise(r=>setTimeout(r,1500));
      const o={hash:location.hash, hero:(document.querySelector('.dl-hero h2')||{}).textContent||'',
        cards:document.querySelectorAll('#dlGrid .dl-card').length, secOn:(document.querySelector('.secnav .sec.on')||{}).textContent||''};
      go('home'); await new Promise(r=>setTimeout(r,400)); return o;}""")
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
    # 카드 위 딱지(상품종류)와 「⭐ 맛장유 Pick」 배지가 겹치지 않는지(긴 상품종류도 … 로 줄인다)
    out['cat_overlap'] = await pg.evaluate("""()=>{const cs=[...document.querySelectorAll('.dl-card')];
      return cs.map(c=>{const a=c.querySelector('.dl-cat'), b=c.querySelector('.dl-pickbadge'); if(!a||!b) return null;
        const r1=a.getBoundingClientRect(), r2=b.getBoundingClientRect();
        const ov=!(r1.right<=r2.left||r2.right<=r1.left||r1.bottom<=r2.top||r2.bottom<=r1.top);
        return ov?{name:c.querySelector('.dl-name').textContent.trim().slice(0,20), cat:a.textContent.trim()}:null;}).filter(Boolean);}""")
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
    ok('건강정보에 미쳐있는 맛장유가 고른템' in src and '맛장유가 골라 둔 아이템' not in src, 'H 카드 부제가 사장님이 정한 문구다')
    for name, vp in (('PC 1440×900', (1440, 900)), ('폰 360×800', (360, 800))):
        res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=vp, after=scene)
        o = res['after']; log = res['meta']['log']
        print('==', name)
        ok(o['sec'] == ['내전', '대회', '라운지', '🛒 롤은 장비빨'], 'A 상단 구역 = 내전 · 대회 · 라운지 · 🛒 롤은 장비빨 %s' % o['sec'])
        ok(o['sec'][-1].endswith('롤은 장비빨') and o['sec'][-2] == '라운지', 'A 「롤은 장비빨」이 라운지 바로 옆이다')
        ok(all('특가' not in t for t in o['lounge_tabs']) and '미니게임' in o['lounge_tabs'], 'A 라운지 하위 탭엔 특가가 없다 %s' % o['lounge_tabs'])
        ok(all(32 <= r['h'] <= 46 for r in o['sec_rects']), 'I 상단 구역 버튼이 한 줄(높이 32~46) %s' % [(r['t'], r['h']) for r in o['sec_rects']])
        # H 랜덤 픽 2개
        m = o['mjp1'] or {}
        rows = m.get('rows') or []
        byid = {p['id']: p for p in (m.get('pick_by_id') or [])}
        ok(m.get('hasCard') and not m.get('hidden') and m.get('badge') == '⭐ 맛장유 Pick', 'H 홈에 「⭐ 맛장유 Pick」 카드가 뜨다 %s' % {k: m.get(k) for k in ('hasCard', 'hidden', 'badge')})
        ok(m.get('tt') == '건강정보에 미쳐있는 맛장유가 고른템', 'H 카드 부제 = 「건강정보에 미쳐있는 맛장유가 고른템」 %s' % m.get('tt'))
        ok(m.get('ttClip') is False, 'H 카드 부제가 잘리지 않고 한 번에 보인다(…) — 폰 실제 카드 폭 280px %s' % m.get('ttClip'))
        ok(len(rows) == 3 and len(m.get('ids') or []) == 3, 'H 카드에 상품이 3개 뜬다 %d줄 / ids %s' % (len(rows), m.get('ids')))
        ok(len(set(m.get('ids') or [])) == len(m.get('ids') or []) == 3 and all(i in m.get('sec_pick_ids', []) for i in m.get('ids') or []),
           'H 픽 상품 중에서 서로 다른 3개를 뽑는다 %s in %d종' % (m.get('ids'), len(m.get('sec_pick_ids') or [])))
        ok(all(byid.get(i) for i in m.get('ids') or []), 'H 뽑힌 id 가 모두 data/deals.json 의 픽 %s' % m.get('ids'))
        ok([r['name'] for r in rows] == [byid[i]['name'] for i in m.get('ids') or []], 'H 줄 순서·상품명이 JSON 과 같다 %s' % [(r['name'] or '')[:18] for r in rows])
        ok([r['price'] for r in rows] == [byid[i]['price'] for i in m.get('ids') or []], 'H 줄마다 가격 표기 %s' % [r['price'] for r in rows])
        ok([r['off'] for r in rows] == [byid[i]['off'] for i in m.get('ids') or []], 'H 할인 상품은 할인율 %s' % [r['off'] for r in rows])
        ok([r['href'] for r in rows] == [byid[i]['url'] for i in m.get('ids') or []], 'H 줄마다 쿠팡 파트너스 단축링크 %s' % [r['href'] for r in rows])
        ok(all((r['href'] or '').startswith('https://link.coupang.com/a/') and r['target'] == '_blank' and 'noopener' in (r['rel'] or '') for r in rows),
           'H 「쿠팡에서 보기」가 단축링크 · 새 창(noopener)')
        ok(all(r['go'] == '쿠팡에서 보기 →' for r in rows), 'H 줄마다 「쿠팡에서 보기 →」 버튼 %s' % [r['go'] for r in rows])
        ok([r['img'] for r in rows] == [byid[i]['image'] for i in m.get('ids') or []] and all('coupangcdn.com' in (r['img'] or '') for r in rows),
           'H 줄마다 썸네일이 JSON 의 image %s' % [(r['img'] or '')[:40] for r in rows])
        ok(m.get('discCount') == 1 and m.get('disc') == '쿠팡 파트너스 활동으로 일정액의 수수료를 제공받을 수 있습니다.', 'H 대가성 문구는 카드 아래 한 번 %s' % m.get('disc'))
        ok(m.get('discAfter'), 'H 대가성 문구가 2줄 아래에 있다')
        ok(len(rows) == 3 and max(r['left'] for r in rows) - min(r['left'] for r in rows) <= 1
           and rows[0]['top'] < rows[1]['top'] < rows[2]['top'] and rows[1]['top'] - rows[0]['top'] > 40 and rows[2]['top'] - rows[1]['top'] > 40,
           'H 세 상품이 위아래 세 줄(같은 왼쪽 정렬) %s' % [(r['left'], r['top']) for r in rows])
        ok(m.get('ov', {}).get('sw', 1) <= m.get('ov', {}).get('cw', 0), 'H 카드가 가로로 넘치지 않는다 %s' % m.get('ov'))
        sh, sh2 = o.get('mjp_shuf') or {}, o.get('mjp_shuf2') or {}
        ok(len(sh.get('ids') or []) == 3 and len(set(sh.get('ids') or [])) == 3 and not (set(sh.get('ids') or []) & set(m.get('ids') or [])),
           'H 🎲 을 누르면 지금 3개를 뺀 다른 3개가 나온다 %s → %s' % (m.get('ids'), sh.get('ids')))
        ok(len(sh2.get('ids') or []) == 3 and len(set(sh2.get('ids') or [])) == 3 and not (set(sh2.get('ids') or []) & set(sh.get('ids') or [])),
           'H 🎲 을 한 번 더 누르면 또 다른 3개 %s → %s' % (sh.get('ids'), sh2.get('ids')))
        ok([r['name'] for r in (sh.get('rows') or [])] == [byid[i]['name'] for i in sh.get('ids') or [] if i in byid], 'H 🎲 뒤에도 상품명·순서가 맞다')
        u = o.get('mjp_unit') or {}
        ok(len(u.get('three') or []) == 3 and len(set(u.get('three') or [])) == 3 and not u.get('dup'), 'H 뽑기는 3개 · 40번 돌려도 같은 상품 두 번 없음 %s' % u.get('three'))
        ok(len(u.get('one') or []) == 1, 'H 후보가 1개뿐이면 1개만(빈 줄 없이) %s' % u.get('one'))
        ok(len(u.get('excl') or []) == 3 and len(set(u.get('excl') or [])) == 3, 'H 후보가 모자라면 중복 없이 3개를 채운다 %s' % u.get('excl'))
        j = o.get('mjp_cta') or {}
        ok(j.get('tag') == 'BUTTON' and j.get('txt') == '롤은 장비빨 전체 목록 보기 →', 'J 카드 맨 밑에 「롤은 장비빨 전체 목록 보기 →」 버튼 %s' % j)
        ok(j.get('afterList') is True and j.get('afterDisc') is True and abs((j.get('w') or 0) - (j.get('inner') or 1)) <= 2,
           'J 버튼이 대가성 문구·목록 아래에 카드 폭 그대로 붙는다 %s' % j)
        k = o.get('mjp_cta_click') or {}
        ok(k.get('hash') == '#deals' and k.get('hero') == '🛒 롤은 장비빨' and k.get('cards') == len(items),
           'J 버튼을 누르면 #deals 전체 목록이 열린다 %s' % k)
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
        ok(o.get('cat_overlap') == [], 'D 카드 위 상품종류 딱지가 「⭐ 맛장유 Pick」 배지와 겹치지 않는다 %s' % o.get('cat_overlap'))
        ok(o['disc'] == [DATA['disclosure'], DATA['disclosure']], 'F 대가성 문구(「이 페이지는 …」) 위·아래 %d회 · 문구 일치' % len(o['disc']))
        ok('가격' in o['foot'], 'F 가격 변동 안내 문구 있음')
        ok(o['deep']['hash'] == '#deals' and o['deep']['cards'] == len(items) and o['deep']['hero'] == '🛒 롤은 장비빨', 'B #deals 딥링크로 바로 열린다 %s' % o['deep'])
        ok(o['ov_pc']['sw'] <= o['ov_pc']['cw'] and o['ov_after']['sw'] <= o['ov_after']['cw'], 'I 가로 넘침 0 (%s / %s)' % (o['ov_pc'], o['ov_after']))
        ok(not log['pageerror'] and not log['console'], 'I 콘솔 오류 0 %s' % (log['pageerror'] + log['console']))
    print('ALL PASS' if not fails else 'FAIL %d' % len(fails))
    return 1 if fails else 0

sys.exit(asyncio.run(main()))
