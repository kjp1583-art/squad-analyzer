# -*- coding: utf-8 -*-
"""🧹 [2026-12-31] index.html 최상단 구조 정리 — `python3 tests/web_nav_cleanup_test.py`
  A 헤더 알약: 미니게임 중복 알약이 빠지고 스해분PRO·스쿼드해체분석기만 남는다(미니게임은 라운지 하위 탭 하나로)
  B 위계: 구역 탭 줄(#tabswrap)이 필터 줄(#fltrow = 협곡|칼바람·기간)보다 위, 필터 줄이 #view 보다 위
  C 홈 순서: 핵심 3카드(클랜원 전적표 · 챔피언별 승률·픽률 · 방금 끝난 내전)는 원래 자리 — 주간스쿼드·개발자 노트·최강 12인·단골/패치변화 아래 (2026-12-31 사장님 롤백)
  D 개발자 노트 「전체 보기」 링크는 블록 안에 1개만(헤더·푸터 중복 제거)
  E 라운지 10탭: 사용 빈도순 재배열(미니게임·업적 도감·시너지·명예의 전당·증내의 전당 | 전역일·거래소·성향유형·이상형월드컵·후원) + 묶음 구분선 1개
  F 해시 탭 진입(#games · #ach/style · #hof/aram) 그대로 동작, 탭 없는 화면(빈 화면)에선 탭 줄이 남지 않고 필터 줄이 맨 위로
  G 폰 390: 탭 줄 가로 스크롤 + 오른쪽에 더 있으면 끝단 페이드(mask), 끝까지 보면 페이드 해제 · PC 1280 한 줄에 들어감
  H 가로 넘침 0 · 콘솔 오류 0
"""
import asyncio, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
import web_ideal_test as WI
fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)
SRC = os.path.join(os.path.dirname(HERE), 'index.html')
HTML = open(SRC, encoding='utf-8').read()

async def scene(pg):
    o = {}
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(700)
    o['head'] = await pg.evaluate("()=>[...document.querySelectorAll('#hdpills a')].map(a=>a.textContent.replace(/\\s+/g,' ').trim())")
    o['wrapKids'] = await pg.evaluate("()=>[...document.querySelector('.wrap').children].map(e=>e.id||e.className)")
    o['rel'] = await pg.evaluate("""()=>{const t=document.getElementById('tabswrap'), f=document.getElementById('fltrow'), v=document.getElementById('view'), hv=document.querySelector('.hv2');
      const pos=(a,b)=>{ if(!a||!b) return null; const r=a.compareDocumentPosition(b); return (r&4)?'after':(r&2)?'before':'?'; };
      const kidIndex=sel=>{const e=hv&&hv.querySelector(sel); return e?[...hv.children].indexOf(e.closest('.hv2>*')):-1};
      return {tabBeforeFl:pos(t,f), flBeforeView:pos(f,v), tabsInsideView:!!(v&&v.querySelector('#tabswrap')),
        core:kidIndex('.home3'), hnd:kidIndex('.hnd-grid'), kz:kidIndex('.kzboard'), hc:kidIndex('.hc-card'),
        coreHeads:[...document.querySelectorAll('.home3 .card.core h2')].map(h=>h.textContent.replace(/\\s+/g,' ').trim())};}""")
    o['dnLinks'] = await pg.evaluate("()=>[...document.querySelectorAll('#devnotes-wrap a')].map(a=>a.textContent.replace(/\\s+/g,' ').trim()).filter(t=>/개발자 노트 전체/.test(t))")
    o['dnFoot'] = await pg.evaluate("()=>document.querySelectorAll('#devnotes-wrap a.dn-foot').length")
    # 라운지 탭 줄
    await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec[data-g=lounge]'); if(b) b.click()}"); await pg.wait_for_timeout(800)
    o['lounge'] = await pg.evaluate("""()=>{const w=document.getElementById('tabswrap'), t=w.querySelector('.tabs');
      const kids=[...w.querySelectorAll('.tabs > *')];
      return {tabs:[...w.querySelectorAll('.tab')].map(x=>x.getAttribute('data-k')), seps:kids.filter(x=>x.classList.contains('tab-sep')).length,
        sepAfter:kids.findIndex(x=>x.classList.contains('tab-sep')), sepBeforeK:(kids.findIndex(x=>x.classList.contains('tab-sep'))>=0?kids[kids.findIndex(x=>x.classList.contains('tab-sep'))+1].getAttribute('data-k'):null),
        tw:document.documentElement.scrollWidth, cw:document.documentElement.clientWidth, sw:t.scrollWidth, tcw:t.clientWidth,
        mask:(()=>{const cs=getComputedStyle(t); return cs.webkitMaskImage||cs.maskImage||'none';})(), end:w.classList.contains('p19-end')};}""")
    # 끝까지 스크롤 → 페이드 해제
    await pg.evaluate("""()=>{const w=document.getElementById('tabswrap'), t=w.querySelector('.tabs'); t.scrollLeft=t.scrollWidth; t.dispatchEvent(new Event('scroll'));}""")
    await pg.wait_for_timeout(300)
    o['maskEnd'] = await pg.evaluate("""()=>{const w=document.getElementById('tabswrap'), t=w.querySelector('.tabs'); const cs=getComputedStyle(t); return {mask:(cs.webkitMaskImage||cs.maskImage||'none'), end:w.classList.contains('p19-end')};}""")
    # 해시 탭 진입
    hs = {}
    for h in ('#games', '#ach/style', '#hof/aram'):
        await pg.evaluate("(h)=>{location.hash=h}", h); await pg.wait_for_timeout(900)
        hs[h] = await pg.evaluate("()=>({route:(history.state||{}).route, on:(document.querySelector('.tabs .tab.on')||{}).textContent.replace(/\\s+/g,'')||null, tw:document.documentElement.scrollWidth, cw:document.documentElement.clientWidth})")
    o['hash'] = hs
    # 탭 없는 화면(로딩 자리) — 탭 줄이 남지 않고 필터 줄이 맨 위(원래 자리)로
    await pg.evaluate("()=>renderEmpty()"); await pg.wait_for_timeout(400)
    o['empty'] = await pg.evaluate("""()=>{const f=document.getElementById('fltrow'), v=document.getElementById('view');
      return {tab:!!document.getElementById('tabswrap'), flBeforeView:(f&&v)?!!(f.compareDocumentPosition(v)&4):null, kids:[...document.querySelector('.wrap').children].map(e=>e.id||e.className)};}""")
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(600)
    o['backTab'] = await pg.evaluate("()=>!!document.getElementById('tabswrap')")
    return o

async def main():
    # A·E 정적 확인 — 헤더 알약에 미니게임 링크 없음
    head = re.search(r'<div class="hdpills" id="hdpills">(.*?)</div>', HTML, re.S).group(1)
    ok('href="#games"' not in head and '미니게임' not in head and '스해분PRO' in head and '스쿼드해체분석기' in head, 'A 헤더 알약: 미니게임 중복 링크 빠짐 · 스해분PRO·스쿼드해체분석기 유지')
    m = re.search(r'\{k:"lounge",label:"라운지",tabs:\[(.*?)\]\}', HTML, re.S).group(1)
    keys = re.findall(r'\["([a-z_]+)"', m)
    ok(keys == ['games', 'ach', 'duo', 'hof', 'aram', '_sep', 'army', 'market', 'gpti', 'ideal', 'donate'], 'E 라운지 탭 정의: 빈도순 10탭 + 구분선 자리 %s' % keys)
    dn = re.search(r'function devnotesHomeHtml\(\)\{(.*?)\n\}', HTML, re.S).group(1)
    ok('dn-all' not in dn and dn.count('개발자 노트 전체 보기') == 1 and 'dn-foot' in dn, 'D 개발자 노트 전체 보기 링크 1개(푸터)')

    tmp = tempfile.mkdtemp(prefix='navc_'); xlsx = os.path.join(tmp, 's.xlsx'); WI.build_xlsx(xlsx)
    for name, vp in (('폰', (390, 844)), ('PC', (1280, 800))):
        res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=(), shots=False, quiet=True, viewport=vp, after=scene, timeout_s=300)
        o = res['after']; log = res['meta']['log']; print('==', name)
        ok(not any('미니게임' in h for h in o['head']) and any('스해분PRO' in h for h in o['head']), 'A 헤더 알약에 미니게임 없음 %s' % o['head'])
        ok(o['rel']['tabBeforeFl'] == 'after' and o['rel']['flBeforeView'] == 'after' and not o['rel']['tabsInsideView'], 'B 구역 탭 줄 → 필터 줄 → 본문 순서 %s' % o['rel'])
        ok(o['wrapKids'][:4] == ['panel', 'tabswrap', 'fltrow', 'patchnote'], 'B .wrap 자식 순서 %s' % o['wrapKids'][:5])
        r = o['rel']
        ok(len(r['coreHeads']) == 3 and any('클랜원 전적표' in h for h in r['coreHeads']) and any('챔피언별 승률' in h for h in r['coreHeads']) and any('방금 끝난 내전' in h for h in r['coreHeads'])
           and 0 <= r['hnd'] < r['core'] and (r['kz'] < 0 or r['kz'] < r['core']) and (r['hc'] < 0 or r['hc'] < r['core']), 'C 홈 핵심 3카드가 원래 자리(맨 아래) (주간/개발노트 %s < 최강12인 %s · 단골/패치변화 %s < core %s · %s)' % (r['hnd'], r['kz'], r['hc'], r['core'], r['coreHeads']))
        ok(len(o['dnLinks']) == 1 and o['dnFoot'] == 1, 'D 개발자 노트 전체 보기 링크 1개 %s' % o['dnLinks'])
        L = o['lounge']
        ok(L['tabs'] == ['games', 'ach', 'duo', 'hof', 'aram', 'army', 'market', 'gpti', 'ideal', 'donate'], 'E 라운지 탭 10개 순서 %s' % L['tabs'])
        ok(L['seps'] == 1 and L['sepBeforeK'] == 'army', 'E 묶음 구분선 1개 · 증내의 전당 뒤/전역일 앞 %s' % L)
        hs = o['hash']
        ok(hs['#games']['route'] == 'games' and hs['#games']['on'] == '미니게임' and hs['#ach/style']['route'] == 'ach' and hs['#hof/aram']['route'] == 'hof', 'F 해시 진입 유지 %s' % hs)
        ok(o['empty']['tab'] is False and o['empty']['flBeforeView'] is True and o['backTab'] is True, 'F 탭 없는 화면엔 탭 줄 없음 · 필터 줄 원래 자리 · 돌아오면 탭 복귀 %s' % o['empty'])
        if name == '폰':
            ok(L['sw'] > L['tcw'] and ('linear-gradient' in L['mask']) and not L['end'], 'G 폰 390 탭 줄 가로 스크롤 + 끝단 페이드 %s' % {k: L[k] for k in ('sw', 'tcw', 'mask', 'end')})
            ok(o['maskEnd']['end'] is True and o['maskEnd']['mask'] == 'none', 'G 끝까지 보면 페이드 해제 %s' % o['maskEnd'])
        else:
            ok(L['sw'] <= L['tcw'] + 1, 'G PC 1280 라운지 10탭 한 줄에 들어감 %s' % {k: L[k] for k in ('sw', 'tcw')})
        ok(L['tw'] <= L['cw'] + 1 and all(h['tw'] <= h['cw'] + 1 for h in hs.values()), 'H 가로 넘침 0')
        ok(not log['pageerror'] and not log['console'], 'H 콘솔 오류 0 %s %s' % (log['pageerror'][:1], log['console'][:1]))
    print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails)); sys.exit(1 if fails else 0)
asyncio.run(main())
