#!/usr/bin/env python3
"""아리네 커피숍(aricafe.html) 시험 — 실제 브라우저(Playwright).
  A 부팅·타이틀·보스 등장(요구 스펙 4축) · 콘솔 오류 0
  B 영업 루프: 주문 → 원두 → 온도 → 추출(초록 구간) → 마무리 → S컵 · 골드/피버
  C 오답(온도) 판정 A · 인내심 0 퇴장
  D 레시피 연구 · 장비 · 재료 수급으로 스펙/메뉴 해금
  E 고양이 맛장유: 쓰다듬기(피버+9·멘탈+2·쿨다운) · 피버 진입(자동 추출·파티클 ≤24)
  F 보스 시식 성공 → 다음 장 · 실패 → 폐업 엔딩 → 재도전(계승 보정)
  G 마왕 신림 클리어 엔딩 · 저장/이어하기
  H 모바일 390×844 / 360×640 가로 넘침 0·세로 스크롤 0 · PC 1440×900 2단

사용: python3 tests/aricafe_test.py [--shots 폴더]
"""
import asyncio, os, sys, threading, functools, http.server, socketserver

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
SHOTS = sys.argv[sys.argv.index('--shots') + 1] if '--shots' in sys.argv else None
FAILS = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + ((' ' + str(extra)) if extra != '' else ''))
    if not cond:
        FAILS.append(name)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.TCPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, 'http://127.0.0.1:%d/aricafe.html?admin=1' % httpd.server_address[1]   # 🔒 비공개 게임 — 사장님 판정 파라미터로 연다


async def start(pg, url):
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    await pg.goto(url)
    await pg.wait_for_timeout(400)
    return errs


async def new_game(pg):
    await pg.click('#btnNew')
    await pg.wait_for_timeout(350)
    await pg.click('#bStart')
    await pg.wait_for_timeout(500)


async def perfect(pg, rec='latte'):
    """주문을 하나 띄우고 정확히 만들어 S컵을 낸다."""
    await pg.evaluate("(r)=>{ARICA.forceCustomer(r,null)}", rec)
    r = await pg.evaluate("()=>{const a=ARICA.day.active;const R=a.recId;return {rec:R,base:{americano:'esp',latte:'esp',cappuccino:'esp',milktea:'tea',coldbrew:'cb'}[R]||'esp',temp:{americano:'hot',latte:'hot',cappuccino:'ice',milktea:'hot'}[R]||'hot',top:{americano:'none',latte:'milk',cappuccino:'milk'}[R]||'none'}}")
    await pg.click('#optBase [data-base="%s"]' % r['base'])
    await pg.wait_for_timeout(80)
    await pg.click('#optTemp [data-temp="%s"]' % r['temp'])
    await pg.wait_for_timeout(120)
    await pg.evaluate("()=>{const z=ARICA.extract.zone();ARICA.extract.stopAt((z[0]+z[1])/2)}")
    await pg.wait_for_timeout(80)
    await pg.click('#optTop [data-top="%s"]' % r['top'])
    await pg.wait_for_timeout(450)


async def main():
    httpd, URL = serve()
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch(args=['--allow-file-access-from-files'])
        # ── H 모바일 390×844 ─────────────────────────────
        pg = await br.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        errs = await start(pg, URL)
        check('A 부팅 · 타이틀/새로 시작 버튼', await pg.is_visible('#ovTitle') and await pg.is_visible('#btnNew'))
        # 🔒 비공개: 사장님 판정(?admin=1)이 없는 주소에서는 게임이 뜨지 않고 준비 중 화면만 보인다
        pg0 = await br.new_page(viewport={'width': 390, 'height': 844})
        await pg0.goto(URL.replace('?admin=1', '')); await pg0.wait_for_timeout(350)
        lock = await pg0.evaluate("()=>({gate:getComputedStyle(document.getElementById('gate')).display,appH:Math.round(document.getElementById('app').getBoundingClientRect().height),locked:document.documentElement.classList.contains('locked'),booted:!!window.ARICA})")
        check('A 비공개 — 일반 주소는 준비 중 화면만 · 게임 부팅 없음', lock['locked'] and lock['gate'] == 'flex' and lock['appH'] == 0 and not lock['booted'], lock)
        await pg0.close()
        check('A 스크립트 오류 0', not errs, errs[:2])
        await pg.click('#btnNew'); await pg.wait_for_timeout(350)
        boss = await pg.evaluate("()=>({menu:document.getElementById('bMenu').textContent,who:document.getElementById('bWho').textContent,need:document.querySelectorAll('#bNeed .needrow').length,btn:document.getElementById('bStart').textContent})")
        check('A 보스 등장 · 궁극의 카페라떼 · 요구 4축', boss['menu'] == '궁극의 카페라떼' and boss['need'] == 4 and '듀우쿠키' in boss['who'], boss)
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            await pg.screenshot(path=os.path.join(SHOTS, '01_boss.png'))
        await pg.click('#bStart'); await pg.wait_for_timeout(500)
        st = await pg.evaluate("()=>({act:!!ARICA.day.active,q:ARICA.day.queue.length,chips:document.querySelectorAll('#optBase .chip').length,tops:document.querySelectorAll('#optTop .chip').length,ari:document.getElementById('ariImg').naturalWidth})")
        check('B 영업 시작 · 손님/대기줄/제조 3단계', st['act'] and st['q'] > 0 and st['chips'] == 6 and st['tops'] == 6 and st['ari'] > 0, st)

        # ── B 정확 서빙 ─────────────────────────────────
        g0 = await pg.evaluate("()=>ARICA.state.gold")
        await perfect(pg, 'latte')
        res = await pg.evaluate("()=>({g:ARICA.state.gold,f:ARICA.state.feverGauge,combo:ARICA.state.combo,served:ARICA.state.served,S:ARICA.day.grades.S})")
        check('B S컵 · 골드 증가 · 피버 게이지 · 콤보', res['g'] > g0 and res['S'] >= 1 and res['f'] >= 14 and res['combo'] >= 1 and res['served'] >= 1, res)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '02_play.png'))

        # ── C 온도 오답 → A ─────────────────────────────
        await pg.evaluate("()=>ARICA.forceCustomer('latte',null)")
        await pg.click('#optBase [data-base="esp"]'); await pg.wait_for_timeout(60)
        await pg.click('#optTemp [data-temp="ice"]'); await pg.wait_for_timeout(120)
        await pg.evaluate("()=>{const z=ARICA.extract.zone();ARICA.extract.stopAt((z[0]+z[1])/2)}")
        await pg.wait_for_timeout(60)
        await pg.click('#optTop [data-top="milk"]'); await pg.wait_for_timeout(400)
        gr = await pg.evaluate("()=>ARICA.day.grades")
        check('C 온도 오답은 A컵(축 하나 −)', gr['A'] >= 1, gr)

        # ── C 인내심 0 퇴장 ─────────────────────────────
        miss0 = await pg.evaluate("()=>ARICA.day.misses")
        await pg.evaluate("()=>{ARICA.forceCustomer('americano',null);ARICA.day.active.pat=0.12}")
        await pg.wait_for_timeout(600)
        miss1 = await pg.evaluate("()=>ARICA.day.misses")
        check('C 인내심 0 → 손님 퇴장(놓침 +1)', miss1 == miss0 + 1, (miss0, miss1))

        # ── D 연구·장비·재료 ────────────────────────────
        await pg.evaluate("()=>ARICA.setGold(900)")
        t0 = await pg.evaluate("()=>ARICA.stats('b_latte').taste")
        await pg.click('#tabResearch'); await pg.wait_for_timeout(250)
        check('D 연구 시트 열림 · 보스 메뉴 카드', await pg.is_visible('#sheetResearch') and '궁극의 카페라떼' in (await pg.inner_text('#researchList')))
        await pg.click('[data-rec="b_latte"]'); await pg.wait_for_timeout(250)
        t1 = await pg.evaluate("()=>ARICA.stats('b_latte').taste")
        check('D 레시피 연구 → 맛 +6 · 골드 차감', t1 == t0 + 6, (t0, t1, await pg.evaluate("()=>ARICA.state.gold")))
        v0 = await pg.evaluate("()=>ARICA.state.gear.beans")
        await pg.click('[data-close="sheetResearch"]'); await pg.wait_for_timeout(150)
        await pg.click('#tabGear'); await pg.wait_for_timeout(250)
        await pg.click('[data-gear="beans"]'); await pg.wait_for_timeout(250)
        v1 = await pg.evaluate("()=>ARICA.state.gear.beans")
        t2 = await pg.evaluate("()=>ARICA.stats('b_latte').taste")
        check('D 장비(원두) Lv+1 · 맛 +7', v1 == v0 + 1 and t2 == t1 + 7, (v0, v1, t2))
        await pg.click('#ingList [data-base="tea"]'); await pg.wait_for_timeout(250)
        has_tea = await pg.evaluate("()=>!!ARICA.state.unlocked.base.tea")
        has_menu = await pg.evaluate("()=>!!document.querySelector('#researchList')")
        check('D 재료 수급(티) → 해금', has_tea, has_menu)
        await pg.evaluate("()=>document.querySelector('[data-close=\"sheetGear\"]').click()")
        await pg.wait_for_timeout(200)

        # ── E 고양이 ────────────────────────────────────
        await pg.evaluate("()=>{ARICA.state.feverGauge=0;ARICA.state.mental=60}")
        f0 = 0
        await pg.click('#cat'); await pg.wait_for_timeout(200)
        pet = await pg.evaluate("()=>({f:ARICA.state.feverGauge,m:ARICA.state.mental,cool:document.getElementById('cat').classList.contains('cooling')})")
        check('E 맛장유 쓰다듬기 · 피버 +9 · 멘탈 +2 · 쿨다운', pet['f'] == f0 + 9 and pet['m'] == 62 and pet['cool'], pet)
        await pg.click('#cat'); await pg.wait_for_timeout(150)
        pet2 = await pg.evaluate("()=>ARICA.state.feverGauge")
        check('E 쿨다운 중에는 효과 없음', pet2 == pet['f'], (pet['f'], pet2))
        # 피버 진입
        await pg.evaluate("()=>{ARICA.forceCustomer('latte',null);ARICA.state.feverGauge=100;ARICA.fever();}")
        await pg.wait_for_timeout(300)
        fv = await pg.evaluate("()=>({on:document.getElementById('scene').classList.contains('fever'),until:ARICA.state.feverUntil>Date.now(),cur:ARICA.cur()&&{base:ARICA.cur().base,timing:ARICA.cur().timing},spark:document.querySelectorAll('.spark').length})")
        check('E 피버 진입 · 자동 추출 · 파티클 ≤24', fv['on'] and fv['until'] and fv['cur']['base'] == 'esp' and fv['cur']['timing'] == 'perfect' and 0 < fv['spark'] <= 24, fv)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '03_fever.png'))
        await pg.click('[data-top="milk"]'); await pg.wait_for_timeout(400)

        # ── F 보스 심사 성공 ────────────────────────────
        await pg.evaluate("()=>{ARICA.setResearch('b_latte',12);ARICA.setGear('beans',5);ARICA.setGear('machine',5);ARICA.setGear('decor',5);ARICA.setGear('grinder',5);}")
        met = await pg.evaluate("()=>ARICA.needMet()")
        check('F 요구 스펙 충족 판정', met is True, await pg.evaluate("()=>ARICA.stats('b_latte')"))
        await pg.evaluate("()=>ARICA.trial()"); await pg.wait_for_timeout(300)
        check('F 시식 화면 · 요구 4행', await pg.is_visible('#ovTrial') and (await pg.evaluate("()=>document.querySelectorAll('#tNeed .needrow').length")) == 4)
        await pg.click('#tGo'); await pg.wait_for_timeout(400)
        win = await pg.evaluate("()=>({on:document.getElementById('ovEnd').classList.contains('on'),big:document.getElementById('eBig').textContent})")
        check('F 성공 → 보스 격파', win['on'] and win['big'] == '보스 격파', win)
        await pg.click('#eMain'); await pg.wait_for_timeout(400)
        ch2 = await pg.evaluate("()=>({ch:ARICA.chapter(),menu:document.getElementById('bMenu').textContent,day:ARICA.state.day})")
        check('F 다음 장 진입(2장 · 사상 최강의 밀크티 · 1일차)', ch2['ch'] == 1 and ch2['menu'] == '사상 최강의 밀크티' and ch2['day'] == 1, ch2)

        # ── I 폐업 → 재도전 ─────────────────────────────
        await pg.evaluate("()=>ARICA.trial()"); await pg.wait_for_timeout(250)
        await pg.click('#tGo'); await pg.wait_for_timeout(400)
        closed = await pg.evaluate("()=>({big:document.getElementById('eBig').textContent,kicker:document.getElementById('eKicker').textContent})")
        check('I 스펙 미달 → 폐업 엔딩', closed['big'] == '폐 업' and '폐업' in closed['kicker'], closed)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '04_closed.png'))
        await pg.click('#eMain'); await pg.wait_for_timeout(400)
        retry = await pg.evaluate("()=>({ch:ARICA.chapter(),day:ARICA.state.day,gold:ARICA.state.gold,lv:ARICA.state.rec.b_latte,gear:ARICA.state.gear.beans,ov:document.getElementById('ovBoss').classList.contains('on')})")
        check('I 재도전 · 같은 장 1일차 · 연구 60% · 장비 유지 · 지원금 400', retry['ch'] == 1 and retry['day'] == 1 and retry['gold'] == 400 and retry['lv'] == 7 and retry['gear'] == 5 and retry['ov'], retry)

        # ── G 마왕 클리어 ───────────────────────────────
        await pg.evaluate("()=>{document.getElementById('ovBoss').classList.remove('on');ARICA.openChapter(3);}")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{ARICA.setGold(3000);ARICA.buyIngredient('top','shot');ARICA.setResearch('b_americano',12);ARICA.setGear('beans',5);ARICA.setGear('machine',5);ARICA.setGear('decor',5);ARICA.setGear('grinder',5);}")
        met4 = await pg.evaluate("()=>ARICA.needMet()")
        await pg.evaluate("()=>ARICA.trial()"); await pg.wait_for_timeout(250)
        await pg.click('#tGo'); await pg.wait_for_timeout(400)
        clear = await pg.evaluate("()=>({big:document.getElementById('eBig').textContent,kicker:document.getElementById('eKicker').textContent})")
        check('G 마왕 신림 스펙 충족 · 클리어 엔딩', met4 and '클 리 어' in clear['big'] and '마왕' in clear['kicker'], (met4, clear))
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '05_clear.png'))
        await pg.click('#eSub'); await pg.wait_for_timeout(200)

        # ── G 저장/이어하기 ─────────────────────────────
        saved = await pg.evaluate("()=>({gold:ARICA.state.gold,ch:ARICA.chapter(),day:ARICA.state.day})")
        await pg.evaluate("()=>ARICA.save()")
        await pg.reload(); await pg.wait_for_timeout(500)
        cont = await pg.is_visible('#btnContinue')
        await pg.click('#btnContinue'); await pg.wait_for_timeout(400)
        loaded = await pg.evaluate("()=>({gold:ARICA.state.gold,ch:ARICA.chapter(),day:ARICA.state.day,ov:document.getElementById('ovBoss').classList.contains('on')})")
        check('G 저장 후 이어하기 · 골드/장/일 유지', cont and loaded['gold'] == saved['gold'] and loaded['ch'] == saved['ch'] and loaded['ov'], (saved, loaded))

        # ── H 레이아웃 ─────────────────────────────────
        lay = await pg.evaluate("""()=>{const d=document.documentElement;const c=document.getElementById('craft').getBoundingClientRect();
            const t=document.querySelector('.tabs').getBoundingClientRect();const s=document.getElementById('scene').getBoundingClientRect();
            return {sw:d.scrollWidth,cw:d.clientWidth,sh:d.scrollHeight,vh:innerHeight,craftBottom:Math.round(c.bottom),tabsTop:Math.round(t.top),sceneH:Math.round(s.height),craftH:Math.round(c.height),
                    stageW:Math.round(s.width),stageH:Math.round(s.height),craftInStage:c.left>=s.left-1&&c.right<=s.right+1&&c.bottom<=s.bottom+1,tabsInStage:t.bottom<=s.bottom+1}}""")
        check('H 모바일 390 · 가로 넘침 0', lay['sw'] <= lay['cw'] + 1, lay)
        check('H 모바일 390 · 세로 스크롤 0 · 제조 패널이 탭 위에', lay['sh'] <= lay['vh'] + 1 and lay['craftBottom'] <= lay['tabsTop'] + 1, lay)
        check('H 모바일 390 · 스테이지가 화면을 꽉 채우고 조작 UI가 그 안에', lay['stageW'] >= 388 and lay['stageH'] >= 842 and lay['craftInStage'] and lay['tabsInStage'], lay)
        check('A 런타임 오류 0(모바일 전체)', not errs, errs[:3])
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '06_mobile.png'))

        # 360×640
        pg2 = await br.new_page(viewport={'width': 360, 'height': 640}, device_scale_factor=2)
        e2 = await start(pg2, URL)
        await pg2.evaluate("()=>ARICA.clearSave()")
        await pg2.reload(); await pg2.wait_for_timeout(400)
        await new_game(pg2)
        small = await pg2.evaluate("""()=>{const d=document.documentElement;const c=document.getElementById('craft').getBoundingClientRect();
            const t=document.querySelector('.tabs').getBoundingClientRect();
            return {sw:d.scrollWidth,cw:d.clientWidth,sh:d.scrollHeight,vh:innerHeight,craftBottom:Math.round(c.bottom),tabsTop:Math.round(t.top)}}""")
        check('H 360×640 · 가로 넘침 0 · 세로 스크롤 0', small['sw'] <= small['cw'] + 1 and small['sh'] <= small['vh'] + 1 and small['craftBottom'] <= small['tabsTop'] + 1, small)
        check('H 360×640 · 오류 0', not e2, e2[:2])
        if SHOTS:
            await pg2.screenshot(path=os.path.join(SHOTS, '07_small.png'))

        # PC 1440×900
        pg3 = await br.new_page(viewport={'width': 1440, 'height': 900})
        e3 = await start(pg3, URL)
        await pg3.evaluate("()=>ARICA.clearSave()")
        await pg3.reload(); await pg3.wait_for_timeout(300)
        await new_game(pg3)
        pc = await pg3.evaluate("""()=>{const s=document.getElementById('scene').getBoundingClientRect();
            const c=document.getElementById('craft').getBoundingClientRect();const d=document.documentElement;
            const t=document.querySelector('.tabs').getBoundingClientRect();
            return {stageW:Math.round(s.width),stageH:Math.round(s.height),ratio:+(s.width/s.height).toFixed(2),
                    craftW:Math.round(c.width),craftInStage:c.left>=s.left-1&&c.right<=s.right+1&&c.top>=s.top-1&&c.bottom<=s.bottom+1,
                    tabsInStage:t.left>=s.left-1&&t.right<=s.right+1&&t.bottom<=s.bottom+1,
                    sw:d.scrollWidth,cw:d.clientWidth,sh:d.scrollHeight,vh:innerHeight}}""")
        check('H PC 1440 · 인게임 16:9 스테이지 한 판(제조·메뉴 버튼이 스테이지 안)', abs(pc['ratio'] - 16 / 9) < 0.03 and pc['craftInStage'] and pc['tabsInStage'] and pc['craftW'] >= 900, pc)
        check('H PC 1440 · 넘침/스크롤 0 · 오류 0', pc['sw'] <= pc['cw'] + 1 and pc['sh'] <= pc['vh'] + 1 and not e3, (pc, e3[:2]))
        if SHOTS:
            await pg3.screenshot(path=os.path.join(SHOTS, '08_pc.png'))

        await br.close()
    httpd.shutdown()
    print('\n전부 통과' if not FAILS else '\n실패 %d건: %s' % (len(FAILS), FAILS))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
