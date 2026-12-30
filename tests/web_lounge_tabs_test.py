# -*- coding: utf-8 -*-
"""🧭 [2026-12-31] 라운지 탭에 업적 도감·시너지·명예의 전당·증내의 전당 — `python3 tests/web_lounge_tabs_test.py`
  A 내전 탭 줄에서 업적 도감·시너지가 빠지고 기존 탭(홈·내전기록·챔피언 티어·장인랭킹·내부티어·리포트·인간상성·스크림)은 그대로다
  B 라운지 탭 줄 = 기존 6개(미니게임·전역일·거래소·성향유형·이상형월드컵·후원) 그대로 + 새 4개(업적 도감·시너지·명예의 전당·증내의 전당)
  C 상단 도구 줄의 명예의 전당·증내의 전당 버튼은 중복이라 빠지고 새로고침만 남는다
  D 4개 탭을 누르면 그 화면이 열리고(라운지 구역 · 탭 on) 주소도 맞다(#ach/<탭> · #hof/<탭> · #hof/aram-<탭>)
  E 딥링크·새로고침: #ach/style · #hof/aram · #hof/record(협곡) · #hof/aram-record 가 각각 그 화면으로 열린다
  F 레이아웃: PC 1280 라운지 탭 10개가 한 줄에 넘침 없이 들어가고 · 폰 390 페이지 가로 넘침 0 · 탭 겹침 0 · 지금 탭이 탭 줄 안에 보임 · 콘솔 오류 0
"""
import asyncio, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
import web_ideal_test as WI
fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)
NORM = "t=>String(t).replace(/\\s+/g,'')"
READY = "()=>{const s=document.querySelector('#status'); return !!s && /플레이어 \\d+명/.test(s.textContent);}"

async def scene(pg, vp):
    o = {}
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(500)
    o['warTabs'] = await pg.evaluate("()=>[...document.querySelectorAll('.tabs .tab')].map(t=>t.textContent.replace(/\\s+/g,''))")
    o['catTools'] = await pg.evaluate("()=>[...document.querySelectorAll('.cat-tools button')].map(b=>b.textContent.trim())")
    await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec[data-g=lounge]'); if(b) b.click()}"); await pg.wait_for_timeout(800)
    o['loungeTabs'] = await pg.evaluate("()=>[...document.querySelectorAll('.tabs .tab')].map(t=>t.textContent.replace(/\\s+/g,''))")
    o['loungeFirst'] = await pg.evaluate("()=>({route:(history.state||{}).route, on:(document.querySelector('.tabs .tab.on')||{}).textContent||null})")
    o['metrics'] = await pg.evaluate("""()=>{const w=document.getElementById('tabswrap'), t=w.querySelector('.tabs'); const tr=t.getBoundingClientRect();
      const ts=[...document.querySelectorAll('.tabs .tab')].map(x=>x.getBoundingClientRect()); let ovl=0; for(let i=1;i<ts.length;i++) if(ts[i].left<ts[i-1].right-0.5) ovl++;
      return {cw:t.clientWidth, sw:t.scrollWidth, tw:document.documentElement.scrollWidth, dw:document.documentElement.clientWidth, ovl};}""")
    steps = {}
    for label, key in (('업적도감','ach'), ('시너지','duo'), ('명예의전당','hof'), ('증내의전당','aram')):
        r = await pg.evaluate("""(label)=>{ const norm = %s;
          const t=[...document.querySelectorAll('.tabs .tab')].find(x=>norm(x.textContent)===label); if(!t) return {err:'no tab'};
          t.click(); return {k:t.getAttribute('data-k')}; }""" % NORM, label)
        await pg.wait_for_timeout(1400)
        info = await pg.evaluate("""()=>{const on=document.querySelector('.tabs .tab.on'); const sec=document.querySelector('.secnav .sec.on'); const v=document.querySelector('#view');
          const h=(v&&(v.querySelector('h1,h2')||{}).textContent||'').replace(/\\s+/g,' ').trim().slice(0,30);
          const w=document.getElementById('tabswrap'), t=w.querySelector('.tabs');
          const a=on?on.getBoundingClientRect():null, b=t.getBoundingClientRect();
          return {route:(history.state||{}).route, arg:(history.state||{}).arg, on:on?on.textContent.replace(/\\s+/g,'').trim():null, sec:sec?sec.textContent.trim():null,
            head:h, hash:location.hash, sw:document.documentElement.scrollWidth, cw:document.documentElement.clientWidth,
            vis: !!a && a.left>=b.left-1 && a.right<=b.right+1,
            busy:/불러오는 중|불러오지 못했/.test((v&&v.innerText)||'')};}""")
        if key in ('hof','aram'): info['hofCat'] = await pg.evaluate("()=>HOF.cat")
        steps[label] = {**r, **info}
    o['steps'] = steps
    # 딥링크 — 같은 문서 안에서 해시 이동
    dl = {}
    for h in ('#ach/style', '#hof/aram'):
        await pg.evaluate("(h)=>{location.hash=h}", h); await pg.wait_for_timeout(1100)
        dl[h] = await pg.evaluate("()=>({route:(history.state||{}).route, ach:ACH_TAB, cat:HOF.cat, tab:HOF.tab, on:(document.querySelector('.tabs .tab.on')||{}).textContent.replace(/\\s+/g,'')||null, hash:location.hash})")
    o['deep'] = dl
    # 새로고침(새 문서) 딥링크 — 옛 #hof/<탭> 은 협곡, #hof/aram-<탭> 은 칼바람
    fresh = {}
    for h in ('#hof/record', '#hof/aram-record', '#ach/style'):
        await pg.goto('http://127.0.0.1:8765/index.html?fresh=%d' % abs(hash(h)) + h)   # 질의만 달리해 해시만 바뀐 경우와 구분(새 문서로 연다)
        await pg.wait_for_function(READY, timeout=60000); await pg.wait_for_timeout(1300)
        fresh[h] = await pg.evaluate("()=>({route:(history.state||{}).route, ach:ACH_TAB, cat:HOF.cat, tab:HOF.tab, on:(document.querySelector('.tabs .tab.on')||{}).textContent.replace(/\\s+/g,'')||null, sec:(document.querySelector('.secnav .sec.on')||{}).textContent||null})")
    o['fresh'] = fresh
    return o

async def main():
    tmp = tempfile.mkdtemp(prefix='lng_'); xlsx = os.path.join(tmp, 's.xlsx'); WI.build_xlsx(xlsx)
    for name, vp in (('폰', (390, 844)), ('PC', (1280, 800))):
        res = await R.replay(os.path.join(os.path.dirname(HERE), 'index.html'), xlsx=xlsx, now=WI.NOW, cats=(), shots=False, quiet=True, viewport=vp, after=lambda pg, vp=vp: scene(pg, vp), timeout_s=300)
        o = res['after']; log = res['meta']['log']; print('==', name)
        W = o['warTabs']; L = o['loungeTabs']
        ok(not any(x in W for x in ('업적도감', '시너지')) and all(x in W for x in ('홈', '내전기록', '챔피언티어', '장인랭킹', '내부티어', '리포트', '인간상성', '스크림')), 'A 내전 탭 줄: 업적 도감·시너지 빠짐 · 기존 탭 그대로 %s' % W)
        ok(all(x in L for x in ('미니게임', '전역일', '거래소', '성향유형', '이상형월드컵', '후원')) and all(x in L for x in ('업적도감', '시너지', '명예의전당', '증내의전당')) and len(L) == 10, 'B 라운지 탭 줄: 기존 6 + 새 4 = 10개 %s' % L)
        ok(L[0] == '미니게임' and o['loungeFirst']['route'] == 'games', 'B 라운지 첫 탭은 여전히 미니게임(구역 버튼 → 미니게임) %s' % o['loungeFirst'])
        ok(o['catTools'] == ['↻ 새로고침'], 'C 상단 도구 줄엔 새로고침만(명예·증내 중복 버튼 없음) %s' % o['catTools'])
        st = o['steps']
        ok(st['업적도감']['route'] == 'ach' and st['업적도감']['sec'] == '라운지' and st['업적도감']['on'] == '업적도감' and st['업적도감']['hash'].startswith('#ach/') and '업적도감' in st['업적도감']['head'].replace(' ','' ), 'D 업적 도감 %s' % st['업적도감'])
        ok(st['시너지']['route'] == 'duo' and st['시너지']['sec'] == '라운지' and st['시너지']['on'] == '시너지' and '궁합' in st['시너지']['head'], 'D 시너지 %s' % st['시너지'])
        ok(st['명예의전당']['route'] == 'hof' and st['명예의전당'].get('hofCat') == 'rift' and st['명예의전당']['sec'] == '라운지' and st['명예의전당']['on'] == '명예의전당' and '명예의 전당' in st['명예의전당']['head'], 'D 명예의 전당 %s' % st['명예의전당'])
        ok(st['증내의전당']['route'] == 'hof' and st['증내의전당'].get('hofCat') == 'aram' and st['증내의전당']['sec'] == '라운지' and st['증내의전당']['on'] == '증내의전당' and '증내의 전당' in st['증내의전당']['head'] and st['증내의전당']['hash'].startswith('#hof/aram-'), 'D 증내의 전당 %s' % st['증내의전당'])
        ok(all(not s.get('busy') for s in st.values()), 'D 네 화면 모두 로딩·오류 문구 없이 그려진다')
        d = o['deep']
        ok(d['#ach/style']['route'] == 'ach' and d['#ach/style']['ach'] == 'style' and d['#ach/style']['on'] == '업적도감', 'E #ach/style → 업적 도감 실력·활약 %s' % d['#ach/style'])
        ok(d['#hof/aram']['route'] == 'hof' and d['#hof/aram']['cat'] == 'aram' and d['#hof/aram']['on'] == '증내의전당', 'E #hof/aram → 증내의 전당 %s' % d['#hof/aram'])
        f = o['fresh']
        ok(f['#hof/record']['route'] == 'hof' and f['#hof/record']['cat'] == 'rift' and f['#hof/record']['tab'] == 'record' and f['#hof/record']['on'] == '명예의전당', 'E #hof/record 새로 열기 → 협곡 전당 기록실 %s' % f['#hof/record'])
        ok(f['#hof/aram-record']['cat'] == 'aram' and f['#hof/aram-record']['tab'] == 'record' and f['#hof/aram-record']['on'] == '증내의전당', 'E #hof/aram-record 새로 열기 → 증내의 전당 기록실(새로고침 유지) %s' % f['#hof/aram-record'])
        ok(f['#ach/style']['route'] == 'ach' and f['#ach/style']['ach'] == 'style' and f['#ach/style']['on'] == '업적도감', 'E #ach/style 새로 열기 → 업적 도감 실력·활약 %s' % f['#ach/style'])
        m = o['metrics']
        if name == 'PC':
            ok(m['sw'] <= m['cw'] and m['ovl'] == 0 and m['tw'] <= m['dw'], 'F PC 1280 라운지 탭 10개 한 줄에 다 들어감(넘침 0 · 겹침 0) %s' % m)
        else:
            ok(m['tw'] <= m['dw'] and m['ovl'] == 0, 'F 폰 390 페이지 가로 넘침 0 · 탭 겹침 0(탭 줄은 가로 스크롤) %s' % m)
            ok(all(s['vis'] for s in st.values()), 'F 폰 390 지금 고른 탭이 탭 줄 안에 보인다 %s' % {k: s['vis'] for k, s in st.items()})
            ok(m['sw'] > m['cw'], 'F 폰 390 라운지 탭 줄은 가로로 스크롤된다 %s' % m)
        ok(all(s['sw'] <= s['cw'] + 1 for s in st.values()), 'F 네 화면 모두 페이지 가로 넘침 0')
        ok(not log['pageerror'] and not log['console'], 'F 콘솔 오류 0 %s %s' % (log['pageerror'][:1], log['console'][:1]))
    print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails)); sys.exit(1 if fails else 0)
asyncio.run(main())
