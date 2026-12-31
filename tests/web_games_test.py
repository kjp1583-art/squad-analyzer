# -*- coding: utf-8 -*-
"""🎮 스쿼드 미니게임 포털 시험 — `python3.13 tests/web_games_test.py`
  A 상단 탭에 「🎮 미니게임」이 있고 옛 「🦐 서바이벌」 탭은 없다 · 헤더 알약엔 미니게임 링크가 없다(라운지 하위 탭으로 일원화)
  B 탭을 누르면 포털이 열린다(#games · 대표 배너 · 일반인에게는 게임 카드 7장(스쿼드 타워디펜스·흐접새우·스콰드 생존게임·브장신 키우기·브장신 배구·라이어 게임·혈압 레이스 추첨) + 준비 중 칸, 사장님 판정이면 비공개 「아리네 커피숍」 포함 8장) · 카드의 플레이 링크가 각 게임 html
  C 장르 필터(액션 → 흐접새우만, 이야기 → 스콰드 생존게임만, 파티 → 라이어·혈압 레이스 2장, 전략 → 스쿼드 타워디펜스만, 전체 → 7장 · 경영 칩은 비공개 게임뿐이라 일반인에게 없음) · 대표 배너 점을 누르면 다른 게임으로
  D 게임 소식에 두 게임의 패치노트가 게임 이름표와 함께 나온다
  E 플레이를 누르면 「마지막으로 한 게임」이 기억되고 다시 열면 「이어서 하기」가 뜬다
  F 폰(360)·PC(1280) 가로 넘침 0 · 콘솔 오류 0"""
import asyncio, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
import web_ideal_test as WI
fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)
async def scene(pg):
    out = {}
    await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec[data-g=lounge]');if(b)b.click()}"); await pg.wait_for_timeout(500)   # 🗂 미니게임 탭은 「라운지」 구역에 있다(2026-11-23 메뉴 구역 개편)
    out['tabs'] = await pg.evaluate("()=>[...document.querySelectorAll('.tabs .tab')].map(t=>t.textContent.trim())")
    out['head'] = await pg.evaluate("()=>[...document.querySelectorAll('a.coachlink')].map(a=>a.textContent.trim())")
    await pg.evaluate("()=>{document.addEventListener('click',e=>{const a=e.target.closest('a.mg-play');if(a)e.preventDefault();},true)}")   # 시험 중엔 페이지 이동 막기
    await pg.evaluate("()=>{try{localStorage.removeItem('sgg_mg_last')}catch(e){}}")
    await pg.evaluate("()=>{const t=[...document.querySelectorAll('.tabs .tab')].find(t=>t.textContent.includes('미니게임'));t.click()}")
    await pg.wait_for_selector('#mgRoot .mg-card', timeout=8000); await pg.wait_for_timeout(900)
    out['hash'] = await pg.evaluate("()=>location.hash")
    out['cards'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card:not(.soon)')].map(c=>({n:c.querySelector('.mg-name').textContent.trim(),href:c.querySelector('a.mg-play').getAttribute('href')}))")
    out['f_mgmt'] = await pg.evaluate("()=>{const b=[...document.querySelectorAll('button.mg-chip')].find(b=>b.textContent.includes('경영')); if(!b) return ['NO_CHIP']; b.click(); return [...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim())}")
    await pg.click("button.mg-chip:has-text('전체')"); await pg.wait_for_timeout(120)   # 준비 중 칸은 '전체'에서만 — 다음 확인 전에 되돌린다
    out['soon'] = await pg.evaluate("()=>document.querySelectorAll('.mg-card.soon').length")
    out['hero'] = await pg.evaluate("()=>!!document.querySelector('.mg-hero .mg-hero-t')")
    out['feed'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-fi .mg-fg')].map(e=>e.textContent.trim())")
    await pg.click("button.mg-chip:has-text('액션')"); out['f_act'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim())")
    await pg.click("button.mg-chip:has-text('이야기')"); out['f_story'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim())")
    await pg.click("button.mg-chip:has-text('스포츠')"); out['f_sport'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim())")
    await pg.click("button.mg-chip:has-text('파티')"); out['f_party'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim())")
    await pg.click("button.mg-chip:has-text('전략')"); out['f_strat'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim())")   # 🏰 [2026-12-14] 스쿼드 타워디펜스
    await pg.click("button.mg-chip:has-text('육성')"); out['f_raise'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim())")
    out['bj_btns'] = await pg.evaluate("()=>[...document.querySelectorAll('.mg-card[data-mg=bj] .mg-act > *')].map(e=>e.textContent.trim())")
    # 🔒 사장님 판정(localStorage sqadmin)일 때만 비공개 「아리네 커피숍」 카드가 보인다
    out['owner'] = await pg.evaluate("()=>{mgFilter('all'); const names=()=>[...document.querySelectorAll('.mg-card:not(.soon) .mg-name')].map(e=>e.textContent.trim()); const n=()=>document.querySelectorAll('.mg-card:not(.soon)').length; const had=!!document.querySelector('.mg-card[data-mg=ac]'); const plain=names(); localStorage.setItem('sqadmin','1'); mgPaint(); const own=names(); const acHref=(document.querySelector('.mg-card[data-mg=ac] a.mg-play')||{}).href||''; localStorage.removeItem('sqadmin'); mgPaint(); return {had, plain, own, ac:acHref, back:n()}}")
    await pg.click("button.mg-chip:has-text('전체')"); out['f_all'] = await pg.evaluate("()=>document.querySelectorAll('.mg-card:not(.soon)').length")
    h0 = await pg.evaluate("()=>document.querySelector('.mg-hero-t').textContent")
    await pg.evaluate("()=>document.querySelectorAll('.mg-hero-dots i')[1].click()"); h1 = await pg.evaluate("()=>document.querySelector('.mg-hero-t').textContent")
    out['hero_changed'] = h0 != h1
    await pg.click(".mg-card[data-mg=sv] a.mg-play")
    out['last'] = await pg.evaluate("()=>localStorage.getItem('sgg_mg_last')")
    await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(300)
    await pg.evaluate("()=>go('games')"); await pg.wait_for_selector('#mgRoot .mg-card', timeout=8000)
    out['recent'] = await pg.evaluate("()=>{const e=document.querySelector('.mg-recent');return e?e.textContent.trim():''}")
    out['ov'] = await pg.evaluate("()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})")
    return out
async def main():
    tmp = tempfile.mkdtemp(prefix='mg_'); xlsx = os.path.join(tmp, 's.xlsx'); WI.build_xlsx(xlsx)
    for name, vp in (('폰', (360, 800)), ('PC', (1280, 800))):
        res = await R.replay(os.path.join(os.path.dirname(HERE), 'index.html'), xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=vp, after=scene)
        o = res['after']; log = res['meta']['log']
        print('==', name)
        ok(any('미니게임' in t for t in o['tabs']) and not any('서바이벌' in t for t in o['tabs']), 'A 탭: 🎮 미니게임 있음 · 옛 서바이벌 탭 없음 %s' % o['tabs'][-4:])
        ok(all('미니게임' not in t for t in o['head']) and not any('생존게임' in t for t in o['head']), 'A 헤더 알약에 미니게임 중복 링크 없음(라운지 탭으로 일원화 — 2026-12-31) %s' % o['head'])
        ok(o['hash'] == '#games' and o['hero'], 'B 포털이 열린다(#games · 대표 배너) %s' % o['hash'])
        ok([c['href'] for c in o['cards']] == ['towerdef_godot/', 'survivors.html', 'novel.html', 'brjhunt.html', 'brjvolley.html', 'liar.html', 'bpdraw.html'] and o['soon'] == 1, 'B 카드 7장 · 링크 맞음(일반인에게 비공개 「아리네 커피숍」 없음) · 준비 중 칸 1 %s' % o['cards'])
        ok(o['owner']['had'] == False and o['owner']['back'] == 7 and len(o['owner']['plain']) == 7 and ('☕ 아리네 커피숍' not in o['owner']['plain']), 'B 일반인(로그아웃)에게는 아리네 카드가 없고 7장 %s' % (o['owner']['plain'],))
        ok(len(o['owner']['own']) == 8 and '☕ 아리네 커피숍' in o['owner']['own'] and o['owner']['ac'].endswith('/aricafe_godot/'), 'B 사장님 판정(sqadmin)이면 비공개 「아리네 커피숍」 포함 8장 %s' % (o['owner']['own'],))
        ok(o['f_mgmt'] == ['NO_CHIP'], 'C 일반인에게 경영 칩 없음(비공개 게임뿐) %s' % o['f_mgmt'])
        ok(o['f_act'] == ['🦐 흐접새우 서바이벌'] and o['f_story'] == ['📖 스콰드 생존게임'] and o['f_raise'] == ['🍗 브장신 키우기'] and o['f_sport'] == ['🏐 브장신 배구'] and o['f_party'] == ['🕵 라이어 게임', '🏁 혈압 레이스 추첨'] and o['f_strat'] == ['🏰 스쿼드 타워디펜스'] and o['f_all'] == 7, 'C 장르 필터(파티 = 라이어·혈압 레이스 2장 · 전략 = 타워디펜스 · 전체 7장) %s %s %s %s %s %s' % (o['f_act'], o['f_story'], o['f_raise'], o['f_party'], o['f_strat'], o['f_all']))
        ok(o['bj_btns'] == ['▶ 지금 플레이'], 'B 브장신 카드는 웹 게임(brjhunt.html)이라 「지금 플레이」 버튼 %s' % o['bj_btns'])
        ok(o['hero_changed'], 'C 대표 배너 점으로 게임이 바뀐다')
        ok('아리네 커피숍' not in o['feed'] and '흐접새우 서바이벌' in o['feed'] and '스콰드 생존게임' in o['feed'] and '브장신 키우기' in o['feed'] and '브장신 배구' in o['feed'] and '라이어 게임' in o['feed'] and '혈압 레이스 추첨' in o['feed'] and '스쿼드 타워디펜스' in o['feed'], 'D 게임 소식에 일곱 게임이 이름표와 함께 나온다(비공개 게임 소식 없음) %s' % o['feed'][:8])
        ok('sgg_mg_last' not in (o['last'] or '') and '"id":"sv"' in (o['last'] or ''), 'E 마지막으로 한 게임 기억 %s' % o['last'])
        ok('이어서 하기' in o['recent'] and '흐접새우' in o['recent'], 'E 다시 열면 이어서 하기 %s' % o['recent'])
        ok(o['ov']['sw'] <= o['ov']['cw'] + 1, 'F 가로 넘침 없음 %s' % o['ov'])
        ok(not log['pageerror'] and not log['console'], 'F 콘솔 오류 0 %s %s' % (log['pageerror'][:1], log['console'][:1]))
    print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails)); sys.exit(1 if fails else 0)
asyncio.run(main())
