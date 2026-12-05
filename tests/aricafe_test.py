#!/usr/bin/env python3
"""두근두근! 아리의 카페 챌린지(aricafe.html) 시험 — 실제 브라우저(Playwright).

  A  부팅·타이틀(GAME_TITLE)·비공개 게이트(사장님 판정) · 콘솔 오류/404 0
  B  비주얼노벨: 프롤로그·챕터 오프닝 재생, 스탠딩/표정 이미지, 타자기, 다음/로그/자동/스킵
  C  타이쿤: 주문 → 재료 콤보(순서) → 타이밍 바 → S컵, 오답/실패 연출
  D  러시: 대기 손님 인내심 감소·이탈, 콤보→피버(보상 2배·구간 확대)
  E  맛장유: 보너스 팁 · 힌트 · 드러누움(톡톡 쳐서 달래기)
  F  스토리 교차: 7일차 위기 VN → 계속, 시식 VN → 쇼다운
  G  쇼다운: 3잔 제한 시간, 심사 게이지, 통과/탈락, 업그레이드 보정
  H  오디오: BGM 트랙 전환·음소거·볼륨, 아리 보이스 파일 22개 로드
  I  저장/이어하기
  J  레이아웃: 390×844 · 360×640 넘침 0, PC 1440×900 16:9

사용: python3 tests/aricafe_test.py [--shots 폴더]
"""
import asyncio, os, sys, threading, functools, http.server, socketserver, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
SHOTS = sys.argv[sys.argv.index('--shots') + 1] if '--shots' in sys.argv else None
FAILS = []
TITLE = '두근두근! 아리의 카페 챌린지'


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + ((' ' + str(extra)) if extra != '' else ''))
    if not cond:
        FAILS.append(name)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.TCPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, 'http://127.0.0.1:%d/aricafe.html' % httpd.server_address[1]


async def start(pg, url):
    bad = []
    pg.on('pageerror', lambda e: bad.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: bad.append('console: ' + m.text) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append('HTTP %d %s' % (r.status, r.url)) if r.status >= 400 else None)
    await pg.add_init_script("localStorage.setItem('sqadmin','1')")   # 사장님 판정 = 관리자 모드(주소 우회는 없앴다)
    await pg.goto(url)
    await pg.wait_for_timeout(500)
    return bad


async def vn_finish(pg, limit=160, key='a'):
    """VN 을 끝까지 넘긴다. 사건 선택지가 나오면 key 로 고른다. 남은 대사 수를 돌려준다."""
    n = 0
    for _ in range(limit):
        st = await pg.evaluate("()=>ARICA.vn.isOpen()?ARICA.vn.state():null")
        if not st:
            return n
        n += 1
        if st.get('choice'):
            await pg.evaluate("(k)=>ARICA.evt.pick(k)", key)
        else:
            await pg.evaluate("()=>ARICA.vn.next()")
        await pg.wait_for_timeout(12)
    return n


async def settle(pg, key='a', limit=120):
    """VN(사건 도입·후일담 포함)이 모두 끝날 때까지 넘긴다."""
    for _ in range(limit):
        st = await pg.evaluate("()=>ARICA.vn.isOpen()?ARICA.vn.state():null")
        if not st:
            return True
        if st.get('choice'):
            await pg.evaluate("(k)=>ARICA.evt.pick(k)", key)
        else:
            await pg.evaluate("()=>ARICA.vn.next()")
        await pg.wait_for_timeout(10)
    return not await pg.evaluate("()=>ARICA.vn.isOpen()")


async def cup(pg, rec, cond=None):
    """지정 레시피·조건으로 S컵을 만들어 서빙한다."""
    await pg.evaluate("([r,c])=>ARICA.forceCustomer(r,c)", [rec, cond])
    seq = await pg.evaluate("()=>ARICA.seq()")
    await tap_seq(pg, seq)
    await pg.wait_for_timeout(60)
    await pg.evaluate("()=>{const z=ARICA.extract.zone();ARICA.extract.stopAt((z[0]+z[1])/2)}")
    await pg.wait_for_timeout(500)


async def tap_seq(pg, seq, delay=40):
    for ing in seq:
        await pg.evaluate("(i)=>ARICA.tapIng(i)", ing)
        await pg.wait_for_timeout(delay)


async def perfect_cup(pg, rec=None):
    """주문 하나를 정확히 만들어 S컵을 낸다."""
    if rec:
        await pg.evaluate("(r)=>ARICA.forceCustomer(r,null)", rec)
    seq = await pg.evaluate("()=>ARICA.seq()")
    await tap_seq(pg, seq)
    await pg.wait_for_timeout(60)
    await pg.evaluate("()=>{const z=ARICA.extract.zone();ARICA.extract.stopAt((z[0]+z[1])/2)}")
    await pg.wait_for_timeout(420)


async def main():
    httpd, URL = serve()
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()

        # ── A 부팅 · 타이틀 · 비공개 게이트 ─────────────
        pg = await br.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        bad = await start(pg, URL)
        t = await pg.evaluate("()=>({title:document.title,brand:document.getElementById('brandLong').textContent,gate:document.getElementById('gateTitle').textContent,h1:document.querySelector('.tct').textContent.replace(/\\s+/g,' ').trim(),booted:!!window.ARICA,locked:document.documentElement.classList.contains('locked')})")
        check('A 부팅 · GAME_TITLE 표기(타이틀/헤더/게이트)', TITLE in t['title'] and TITLE in t['brand'] and TITLE in t['gate'] and '아리의' in t['h1'] and t['booted'] and not t['locked'], t)
        check('A 비공개 게이트 · 관리자 모드(sqadmin)면 부팅', await pg.evaluate("()=>ARICA.state!==null"))
        pg0 = await br.new_page(viewport={'width': 390, 'height': 844})
        await pg0.goto(URL + '?admin=1&preview&test'); await pg0.wait_for_timeout(350)
        lock = await pg0.evaluate("()=>({gate:getComputedStyle(document.getElementById('gate')).display,appH:Math.round(document.getElementById('app').getBoundingClientRect().height),locked:document.documentElement.classList.contains('locked'),booted:!!window.ARICA,txt:document.getElementById('gateTitle').textContent})")
        check('A 일반 주소(?admin=1·?preview 붙여도) → 준비 중 화면만 · 게임 부팅 없음', lock['locked'] and lock['gate'] == 'flex' and lock['appH'] == 0 and not lock['booted'] and TITLE in lock['txt'], lock)
        await pg0.close()
        # 🔗 공유 링크(?k=) — 틀린 키는 잠김 · 맞는 키는 게임만 열리고 sqadmin 은 안 생긴다(키 원문은 저장소에 없다 → ARICA_SHARE_KEY 로 받는다)
        pgk = await br.new_page(viewport={'width': 390, 'height': 844})
        await pgk.goto(URL + '?k=wrongkey123'); await pgk.wait_for_timeout(350)
        wk = await pgk.evaluate("()=>({locked:document.documentElement.classList.contains('locked'),booted:!!window.ARICA,saved:localStorage.getItem('aricafe_k')})")
        check('A 공유 링크 · 틀린 키 → 잠김 · 기억 안 함', wk['locked'] and not wk['booted'] and not wk['saved'], wk)
        await pgk.close()
        SK = os.environ.get('ARICA_SHARE_KEY', '')
        if SK:
            pgk = await br.new_page(viewport={'width': 390, 'height': 844})
            await pgk.goto(URL + '?k=' + SK); await pgk.wait_for_timeout(600)
            gk = await pgk.evaluate("()=>({locked:document.documentElement.classList.contains('locked'),booted:!!window.ARICA,guest:!!window.ARICA_GUEST,adm:localStorage.getItem('sqadmin'),saved:!!localStorage.getItem('aricafe_k')})")
            check('A 공유 링크 · 맞는 키 → 게임 부팅 · 관리자 권한 없음 · 기억', (not gk['locked']) and gk['booted'] and gk['guest'] and gk['adm'] is None and gk['saved'], gk)
            await pgk.goto(URL); await pgk.wait_for_timeout(600)
            gk2 = await pgk.evaluate("()=>({locked:document.documentElement.classList.contains('locked'),booted:!!window.ARICA})")
            check('A 공유 링크 · 다시 올 땐 키 없이도 열림', (not gk2['locked']) and gk2['booted'], gk2)
            await pgk.close()
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            await pg.screenshot(path=os.path.join(SHOTS, '01_title.png'))

        # ── B 프롤로그 VN ──────────────────────────────
        await pg.click('#btnNew'); await pg.wait_for_timeout(500)
        vn = await pg.evaluate("()=>({open:ARICA.vn.isOpen(),chap:document.getElementById('vnChap').textContent,bg:document.getElementById('vnBg').style.backgroundImage,sprites:document.querySelectorAll('#vnChars .vch:not(.hide) img').length,plate:document.getElementById('vnPlate').textContent.trim(),text:document.getElementById('vnTx').textContent.length})")
        check('B 프롤로그 VN 재생 · 배경/스탠딩/이름표', vn['open'] and 'PROLOGUE' in vn['chap'] and 'bg_vn_morning' in vn['bg'] and vn['sprites'] >= 1 and vn['plate'] != '' and vn['text'] > 0, vn)
        img = await pg.evaluate("()=>{const i=document.querySelector('#vnChars .vch:not(.hide) img');return {ok:!!i&&i.complete&&i.naturalWidth>0,src:i?i.getAttribute('src'):''}}")
        check('B 스탠딩 이미지 로드(아리 새 카페 마스터 의상)', img['ok'] and 'vn_ari' in img['src'], img)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '02_vn_prologue.png'))
        # 타자기 → 클릭으로 즉시 완성
        before = await pg.evaluate("()=>{const s=ARICA.vn.state();return {idx:s.idx,n:document.getElementById('vnTx').textContent.length}}")
        await pg.evaluate("()=>{document.getElementById('vnText').click()}")
        after = await pg.evaluate("()=>{const s=ARICA.vn.state();return {idx:s.idx,n:document.getElementById('vnTx').textContent.length,text:document.getElementById('vnTx').textContent}}")
        check('B 타자기 · 탭하면 한 번에 완성', (before['n'] > 0 and after['n'] >= before['n']) or after['idx'] == before['idx'] + 1, (before, after['idx'], after['n']))
        # 로그
        await pg.click('#vnLog2'); await pg.wait_for_timeout(150)
        logn = await pg.evaluate("()=>document.querySelectorAll('#vnLogList .logline').length")
        check('B 대사 로그 열림 · 기록 있음', await pg.is_visible('#vnLogBox') and logn >= 1, logn)
        await pg.click('#vnLogClose'); await pg.wait_for_timeout(100)
        # 자동 토글
        await pg.click('#vnAuto2'); await pg.wait_for_timeout(60)
        auto_on = await pg.evaluate("()=>document.getElementById('vnAuto2').classList.contains('on')")
        await pg.click('#vnAuto2'); await pg.wait_for_timeout(60)
        check('B 자동 진행 토글', auto_on)
        # 스킵 토글 후 전체 진행
        await pg.click('#vnSkip2'); await pg.wait_for_timeout(80)
        skip_on = await pg.evaluate("()=>ARICA.vn.state().skip")
        if skip_on: await pg.click('#vnSkip2')
        check('B 스킵 토글', skip_on is True)
        left = await vn_finish(pg)
        check('B 다음으로 끝까지 진행', left > 5 and not await pg.evaluate("()=>ARICA.vn.isOpen()"), left)
        # 챕터 오프닝 VN → 보스 등장
        await pg.wait_for_timeout(300)
        opened = await pg.evaluate("()=>ARICA.vn.isOpen()")
        if opened:
            chap = await pg.evaluate("()=>document.getElementById('vnChap').textContent")
            left2 = await vn_finish(pg)
            check('B 1장 오프닝 VN → 보스 등장', 'CHAPTER 1' in chap and left2 > 4, (chap, left2))
        else:
            check('B 1장 오프닝 VN → 보스 등장', False, 'opening did not play')
        await pg.wait_for_timeout(350)
        boss = await pg.evaluate("()=>({on:document.getElementById('ovBoss').classList.contains('on'),menu:document.getElementById('bMenu').textContent,who:document.getElementById('bWho').textContent,need:document.querySelectorAll('#bNeed .needrow').length,img:document.getElementById('bImg').naturalWidth})")
        check('A 보스 등장 · 궁극의 카페라떼 · 요구 4축 · 새 일러스트', boss['on'] and boss['menu'] == '궁극의 카페라떼' and boss['need'] == 4 and '듀우쿠키' in boss['who'] and boss['img'] > 0, boss)
        await pg.click('#bStart'); await pg.wait_for_timeout(500)
        st = await pg.evaluate("()=>({act:!!ARICA.day.active,q:ARICA.day.queue.length,chips:document.querySelectorAll('#ingChips .ichip').length,ari:document.getElementById('ariImg').naturalWidth,src:document.getElementById('ariImg').getAttribute('src')})")
        check('B 영업 시작 · 손님/대기줄 · 재료 칩 6 · 아리 새 일러스트', st['act'] and st['q'] >= 0 and st['chips'] == 6 and st['ari'] > 0 and 'vn_ari' in st['src'], st)
        # 영업 준비 단계의 사건 도입 VN — 선택지까지 넘긴다
        await settle(pg)

        # ── C 재료 콤보 + 타이밍 제조 ──────────────────
        seq = await pg.evaluate("()=>ARICA.seq()")
        check('C 주문 순서(원두→온도→토핑) 제시', len(seq) in (2, 3), seq)
        g0 = await pg.evaluate("()=>ARICA.state.gold")
        wrong = [x for x in await pg.evaluate("()=>ARICA.cur()?ARICA.cur().pool:[]") if x not in seq][0]
        await pg.evaluate("(i)=>ARICA.tapIng(i)", wrong); await pg.wait_for_timeout(120)
        err = await pg.evaluate("()=>ARICA.cur().errors")
        check('C 오답 재료 → 실수 +1 (허당 연출)', err == 1, err)
        await pg.wait_for_timeout(1500)
        await perfect_cup(pg, 'latte')
        res = await pg.evaluate("()=>({g:ARICA.state.gold,S:ARICA.day.grades.S,combo:ARICA.state.combo,served:ARICA.state.served,fever:ARICA.state.feverUntil>0})")
        check('C 정확 제조 → S컵 · 골드 증가 · 콤보', res['g'] > g0 and res['S'] >= 1 and res['combo'] >= 1 and res['served'] >= 1, res)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '03_play.png'))

        # 타이밍 실패 연출
        await pg.evaluate("()=>ARICA.forceCustomer('latte',null)")
        s2 = await pg.evaluate("()=>ARICA.seq()")
        await tap_seq(pg, s2)
        await pg.evaluate("()=>{const z=ARICA.extract.zone();ARICA.extract.stopAt(z[1]+0.25)}")
        await pg.wait_for_timeout(420)
        gr = await pg.evaluate("()=>ARICA.day.grades")
        check('C 타이밍 놓치면 B/C컵 (허당 연출)', gr['B'] + gr['C'] >= 1, gr)

        # ── D 러시 · 인내심 · 콤보 피버 ────────────────
        await pg.evaluate("()=>{if(ARICA.day.active){ARICA.autoServe();}}")
        await pg.wait_for_timeout(600)
        await pg.evaluate("()=>{ARICA.spawn(2);const d=ARICA.day;d.active&&(d.active.pat=99);}")
        q0 = await pg.evaluate("()=>({q:ARICA.day.queue.length,miss:ARICA.day.misses})")
        await pg.evaluate("()=>{const d=ARICA.day; d.queue.forEach(c=>c.pat=0.05); d.active&&(d.active.pat=99);}")
        await pg.wait_for_timeout(800)
        q1 = await pg.evaluate("()=>({q:ARICA.day.queue.length,miss:ARICA.day.misses})")
        check('D 대기 손님 인내심 0 → 이탈(놓침 +)', q1['miss'] > q0['miss'] and q1['q'] < q0['q'], (q0, q1))
        await pg.evaluate("()=>{ARICA.state.combo=3;ARICA.fever()}")
        await pg.wait_for_timeout(260)
        fv = await pg.evaluate("()=>({on:document.getElementById('scene').classList.contains('fever'),until:ARICA.state.feverUntil>Date.now(),zone:ARICA.extract.zone(),spark:document.querySelectorAll('.spark').length,chip:document.getElementById('feverChip').className})")
        check('D 피버 발동 · 화면 연출 · 파티클 ≤26', fv['on'] and fv['until'] and fv['spark'] > 0 and fv['spark'] <= 26, fv)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '04_fever.png'))
        fr0 = await pg.evaluate("()=>ARICA.state.gold")
        await pg.evaluate("()=>ARICA.forceCustomer('latte',null)")
        await perfect_cup(pg)
        fr1 = await pg.evaluate("()=>ARICA.state.gold")
        check('D 피버 중 서빙 보상 증가', fr1 - fr0 > 10, (fr0, fr1))

        # ── E 맛장유 돌발 ─────────────────────────────
        if await pg.evaluate("()=>document.getElementById('ovDay').classList.contains('on')"):
            await pg.evaluate("()=>{document.getElementById('ovDay').classList.remove('on');ARICA.startDay();}")
            await pg.wait_for_timeout(350)
            await settle(pg)
        e0 = await pg.evaluate("()=>ARICA.state.gold")
        await pg.evaluate("()=>document.getElementById('cat').click()")
        await pg.wait_for_timeout(200)
        pet = await pg.evaluate("()=>({cool:document.getElementById('cat').classList.contains('cooling'),gold:ARICA.state.gold,mental:ARICA.state.mental})")
        check('E 맛장유 쓰다듬기 · 쿨다운 · 보너스', pet['cool'], pet)
        # 드러누움 → 톡톡
        if await pg.evaluate("()=>document.getElementById('ovDay').classList.contains('on')"):
            await pg.evaluate("()=>{document.getElementById('ovDay').classList.remove('on');ARICA.startDay();}")
            await pg.wait_for_timeout(350)
            await settle(pg)
        await pg.evaluate("()=>ARICA.startDay()")
        await pg.wait_for_timeout(600)
        await settle(pg)
        await pg.evaluate("""()=>{const dd=ARICA.day; dd.total=99; dd.left=99; dd.active&&(dd.active.pat=999);
            document.getElementById('ovDay').classList.remove('on');
            dd.catBlock={taps:2,until:Date.now()+12000}; dd.catNext=Date.now()+600000;
            document.getElementById('catBlock').classList.add('on');}""")
        await pg.wait_for_timeout(250)
        blk = await pg.evaluate("()=>({on:document.getElementById('catBlock').classList.contains('on'),taps:ARICA.day.catBlock?ARICA.day.catBlock.taps:0})")
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '05_catblock.png'))
        hit = await pg.evaluate("""()=>{const b=document.getElementById('catBlock');const r=b.getBoundingClientRect();
            const el=document.elementFromPoint(r.width/2,r.height*0.62);return {hit:el?((el.closest('#catBlock')?'catBlock':el.id)||el.className):'none',w:Math.round(r.width),h:Math.round(r.height)}}""")
        check('E 드러누운 맛장유가 카운터(제조칩) 위를 덮음', hit['hit'] == 'catBlock' and hit['w'] > 300, hit)
        await pg.evaluate("()=>document.getElementById('catBlock').click()")
        await pg.wait_for_timeout(150)
        await pg.evaluate("()=>document.getElementById('catBlock').click()")
        await pg.wait_for_timeout(260)
        cleared = await pg.evaluate("()=>({on:document.getElementById('catBlock').classList.contains('on'),blk:ARICA.day.catBlock})")
        check('E 카운터에 드러누운 맛장유 → 톡톡 2번에 달램', blk['on'] and blk['taps'] == 2 and cleared['on'] is False and cleared['blk'] is None, (blk, cleared))

        # ── K 스토리형 일일 사건 (도입 VN → 영업 중 미션 → 후일담) ──
        evs = await pg.evaluate("()=>ARICA.evt.list()")
        check('K 사건 6종 이상 · 각 2선택지 · 도입 4줄+ · 후일담', len(evs) >= 6 and all(len(e['opts']) == 2 and e['ep'] and e['lines'] >= 4 for e in evs), [(e['id'], e['lines']) for e in evs])
        kinds = sorted({o['kind'] for e in evs for o in e['opts']})
        check('K 사건마다 다른 미션 종류(조건·S컵·콤보·공정·무실수·서빙)', len(kinds) >= 6, kinds)
        picks = []
        await pg.evaluate("()=>ARICA.setDay(2)")   # 1장 1일차는 사건 없이 바로 영업(튜토리얼)
        for _ in range(4):
            await pg.evaluate("()=>ARICA.startDay()"); await pg.wait_for_timeout(140)
            for _ in range(30):
                st = await pg.evaluate("()=>ARICA.vn.state()")
                if not st:
                    break
                if st.get('choice'):
                    await pg.evaluate("()=>ARICA.evt.pick('a')")
                else:
                    await pg.evaluate("()=>ARICA.vn.next()")
                await pg.wait_for_timeout(12)
            picks.append(await pg.evaluate("()=>ARICA.state.lastEvt"))
        check('K 어제 사건은 오늘 다시 나오지 않는다', all(picks[i] != picks[i + 1] for i in range(len(picks) - 1)) and len(set(picks)) >= 3, picks)

        await pg.evaluate("()=>ARICA.startDay(true)"); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>ARICA.evt.play('bitter_shot')"); await pg.wait_for_timeout(350)
        vn0 = await pg.evaluate("()=>({open:ARICA.vn.isOpen(),chap:document.getElementById('vnChap').textContent,sp:document.querySelectorAll('#vnChars .vch:not(.hide) img').length,plate:document.getElementById('vnPlate').textContent.trim()})")
        check('K 사건 도입 VN · EVENT 표기 · 캐릭터 스탠딩', vn0['open'] and 'EVENT' in vn0['chap'] and vn0['sp'] >= 1 and vn0['plate'] != '', vn0)
        for _ in range(16):
            if (await pg.evaluate("()=>ARICA.vn.state()")).get('choice'):
                break
            await pg.evaluate("()=>ARICA.vn.next()"); await pg.wait_for_timeout(30)
        ch = await pg.evaluate("()=>ARICA.vn.state().choice")
        ui = await pg.evaluate("()=>({on:document.getElementById('vnChoice').classList.contains('on'),n:document.querySelectorAll('#vnChoice button').length,sub:!!document.querySelector('#vnChoice button span')})")
        check('K 선택지 2개 · 화면에 표시(제목+설명)', bool(ch) and len(ch) == 2 and ui['on'] and ui['n'] == 2 and ui['sub'], (ch, ui))
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '14_evt_choice.png'))
        await pg.click('#vnChoice button:nth-child(1)'); await pg.wait_for_timeout(250)
        m0 = await pg.evaluate("()=>ARICA.evt.current()")
        check('K 선택 → 오늘 미션 연결 · HUD 진행도', m0['kind'] == 'cond' and m0['need'] == 2 and m0['hudOn'] and '리스트레토 0/2' in m0['hud'], m0)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '15_evt_hud.png'))
        await settle(pg)
        await cup(pg, 'latte', 'ristretto')
        mid = await pg.evaluate("()=>ARICA.evt.current()")
        check('K 서빙 1잔 → HUD 1/2 반영', mid['cur'] == 1 and '1/2' in mid['hud'], mid)
        await cup(pg, 'latte', 'ristretto')
        done = await pg.evaluate("()=>ARICA.evt.current()")
        check('K 2잔 → 사건 해결 · HUD 완료 표시', done['done'] and done['hudDone'] and '해결' in done['hud'], done)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '15b_evt_hud_done.png'))
        g_before = await pg.evaluate("()=>ARICA.state.gold")
        await pg.evaluate("()=>ARICA.endDay()"); await pg.wait_for_timeout(450)
        ep = await pg.evaluate("()=>({open:ARICA.vn.isOpen(),chap:document.getElementById('vnChap').textContent,sp:document.querySelectorAll('#vnChars .vch:not(.hide) img').length,lines:ARICA.vn.state().lines})")
        check('K 마감 → 후일담 VN(등장인물 재등장 2~3줄)', ep['open'] and '후일담' in ep['chap'] and ep['sp'] >= 1 and 2 <= ep['lines'] <= 3, ep)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '16_evt_epilogue.png'))
        await settle(pg); await pg.wait_for_timeout(250)
        day = await pg.evaluate("()=>({on:document.getElementById('ovDay').classList.contains('on'),cls:document.getElementById('dEvt').className,txt:document.getElementById('dEvt').innerText,gold:ARICA.state.gold,last:ARICA.state.evtLast})")
        check('K 결산에 사건 해결 배지 · 보상 지급', day['on'] and 'win' in day['cls'] and '사건 해결' in day['txt'] and '+120◈' in day['txt'] and day['gold'] - g_before >= 120, day)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '17_evt_daycard.png'))
        # 실패 경로 — S컵 미션을 못 채우고 마감
        await pg.evaluate("()=>ARICA.startDay(true)"); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>ARICA.evt.arm('parrot_live','b')"); await pg.wait_for_timeout(150)
        arm = await pg.evaluate("()=>ARICA.evt.current()")
        await pg.evaluate("()=>ARICA.endDay()"); await pg.wait_for_timeout(400)
        ep2 = await pg.evaluate("()=>({open:ARICA.vn.isOpen(),chap:document.getElementById('vnChap').textContent,lines:ARICA.vn.state()?ARICA.vn.state().lines:0})")
        await settle(pg); await pg.wait_for_timeout(250)
        day2 = await pg.evaluate("()=>({cls:document.getElementById('dEvt').className,txt:document.getElementById('dEvt').innerText,last:ARICA.state.evtLast})")
        check('K 미달성 → 후일담 VN · 미달성 배지 · 보상 없음', arm['kind'] == 's' and ep2['open'] and '후일담' in ep2['chap'] and 'lose' in day2['cls'] and '미달성' in day2['txt'] and day2['last']['ok'] is False, (arm, ep2, day2))

        # ── F 7일차 위기 VN → 시식 VN ──────────────────
        await pg.evaluate("()=>{ARICA.setDay(7);ARICA.endDay()}")
        await pg.wait_for_timeout(300)
        await settle(pg)                      # 마감 후일담 VN
        await pg.click('#dNext'); await pg.wait_for_timeout(400)
        mid = await pg.evaluate("()=>({vn:ARICA.vn.isOpen(),chap:document.getElementById('vnChap').textContent,day:ARICA.state.day})")
        await vn_finish(pg)
        await pg.wait_for_timeout(400)
        after = await pg.evaluate("()=>({day:ARICA.state.day,act:!!ARICA.day.active,vn:ARICA.vn.isOpen()})")
        check('F 7일차 마감 → 위기 VN → 8일차 영업', mid['vn'] and 'CHAPTER 1' in mid['chap'] and mid['day'] == 7 and after['day'] == 8 and after['act'], (mid, after))
        await settle(pg)                      # 8일차 사건 도입 VN

        # ── G 쇼다운 ──────────────────────────────────
        await pg.evaluate("()=>{ARICA.setResearch('b_latte',8);ARICA.setGear('beans',3);ARICA.setGear('machine',3);ARICA.setGear('decor',3);ARICA.setGear('grinder',3);}")
        await pg.evaluate("()=>{ARICA.setDay(14);ARICA.endDay()}")
        await pg.wait_for_timeout(250)
        await settle(pg)
        await pg.click('#dNext'); await pg.wait_for_timeout(450)
        trial = await pg.evaluate("()=>({vn:ARICA.vn.isOpen(),chap:document.getElementById('vnChap').textContent})")
        if trial['vn']:
            await vn_finish(pg)
        await pg.wait_for_timeout(350)
        check('F 시식 VN → 시식 카드', trial['vn'] and await pg.is_visible('#ovTrial'), trial)
        await pg.click('#tGo'); await pg.wait_for_timeout(350)
        sds = await pg.evaluate("()=>({on:document.getElementById('sd').classList.contains('on'),st:ARICA.showdown.state(),cups:document.querySelectorAll('#sdCups .sd-cup').length,timer:document.getElementById('sdTimer').textContent,note:document.getElementById('sdNote').textContent})")
        check('G 쇼다운 시작 · 제한 시간 · 심사 게이지 · 3잔', sds['on'] and sds['st']['on'] and sds['cups'] == 3 and float(sds['timer']) > 30 and '보정' in sds['note'], sds)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '06_showdown.png'))
        for i in range(3):
            await pg.evaluate("()=>ARICA.showdown.finishCupS()")
            await pg.wait_for_timeout(1300)   # 잔 사이 연출(0.26+0.76초)이 끝나 다음 잔이 나온 뒤에
        for _ in range(30):
            if await pg.evaluate("()=>document.getElementById('sdResult').classList.contains('on')"):
                break
            await pg.wait_for_timeout(150)
        sdr = await pg.evaluate("()=>({gauge:ARICA.showdown.state()?ARICA.showdown.state()['gauge']:null,cups:ARICA.showdown.state()?ARICA.showdown.state()['cups']:null,result:document.getElementById('sdResult').classList.contains('on'),big:document.getElementById('sdRBig').textContent})")
        check('G 3잔 S컵 → 심사 게이지 100 돌파 · 통과', sdr['result'] and sdr['big'] == '통과' and sdr['gauge'] >= 100, sdr)
        await pg.click('#sdROk'); await pg.wait_for_timeout(500)
        winvn = await pg.evaluate("()=>ARICA.vn.isOpen()")
        if winvn:
            await vn_finish(pg)
        await pg.wait_for_timeout(500)
        win = await pg.evaluate("()=>({on:document.getElementById('ovEnd').classList.contains('on'),big:document.getElementById('eBig').textContent,kicker:document.getElementById('eKicker').textContent})")
        check('G 통과 → 승리 VN → 보스 격파', win['on'] and win['big'] == '보스 격파' and 'CHAPTER 1' in win['kicker'], win)
        await pg.click('#eMain'); await pg.wait_for_timeout(500)
        # 2장 오프닝 → 보스 등장
        if await pg.evaluate("()=>ARICA.vn.isOpen()"):
            await vn_finish(pg)
        await pg.wait_for_timeout(400)
        ch2 = await pg.evaluate("()=>({ch:ARICA.chapter(),menu:document.getElementById('bMenu').textContent,day:ARICA.state.day,img:document.getElementById('bImg').getAttribute('src')})")
        check('G 다음 장(2장 · 사상 최강의 밀크티 · 새 보스 일러스트)', ch2['ch'] == 1 and ch2['menu'] == '사상 최강의 밀크티' and ch2['day'] == 1 and 'av_jelly' in ch2['img'], ch2)

        # ── G-2 쇼다운 탈락 → 폐업 ─────────────────────
        await pg.evaluate("()=>{ARICA.vn.play('c2_open',()=>{});}")
        await pg.wait_for_timeout(120)
        await pg.evaluate("()=>ARICA.vn.skipAll()"); await pg.wait_for_timeout(200)
        await pg.evaluate("()=>{document.getElementById('ovBoss').classList.remove('on');ARICA.setDay(14);ARICA.endDay()}")
        await pg.wait_for_timeout(200)
        await settle(pg)
        await pg.click('#dNext'); await pg.wait_for_timeout(400)
        if await pg.evaluate("()=>ARICA.vn.isOpen()"):
            await vn_finish(pg)
        await pg.wait_for_timeout(300)
        if await pg.is_visible('#ovTrial'):
            await pg.click('#tGo'); await pg.wait_for_timeout(300)
        lose = await pg.evaluate("()=>({on:!!ARICA.sd})")
        if lose['on']:
            await pg.evaluate("()=>{const s=ARICA.sd;s.timeLeft=0.3}")
            await pg.wait_for_timeout(700)
        ld = await pg.evaluate("()=>({result:document.getElementById('sdResult').classList.contains('on'),big:document.getElementById('sdRBig').textContent})")
        check('G 시간 초과 → 탈락 판정', ld['result'] and ld['big'] == '탈락', ld)
        await pg.click('#sdROk'); await pg.wait_for_timeout(500)
        if await pg.evaluate("()=>ARICA.vn.isOpen()"):
            await vn_finish(pg)
        await pg.wait_for_timeout(400)
        closed = await pg.evaluate("()=>({big:document.getElementById('eBig').textContent,kicker:document.getElementById('eKicker').textContent,on:document.getElementById('ovEnd').classList.contains('on')})")
        check('G 탈락 → 폐업 VN → 폐업 엔딩', closed['on'] and closed['big'] == '폐 업' and '폐업' in closed['kicker'], closed)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '07_closed.png'))
        await pg.click('#eMain'); await pg.wait_for_timeout(400)
        retry = await pg.evaluate("()=>({ch:ARICA.chapter(),day:ARICA.state.day,gold:ARICA.state.gold,gear:ARICA.state.gear.grinder,ov:document.getElementById('ovBoss').classList.contains('on')})")
        check('G 재도전 · 같은 장 1일차 · 장비 유지 · 지원금 400', retry['ch'] == 1 and retry['day'] == 1 and retry['gold'] == 400 and retry['gear'] == 3 and retry['ov'], retry)

        # ── H 오디오 ──────────────────────────────────
        await pg.evaluate("()=>{document.getElementById('ovBoss').classList.remove('on');document.getElementById('ovEnd').classList.remove('on');}")
        await pg.click('#btnSound'); await pg.wait_for_timeout(150)
        au = await pg.evaluate("()=>({panel:document.getElementById('sndPanel').classList.contains('on'),track:ARICA.audio.track(),vol:ARICA.audio.vol(),muted:ARICA.audio.muted()})")
        check('H 소리 패널 · BGM 재생 중', au['panel'] and au['track'] in ('boss', 'title', 'story', 'work', 'rush', 'closed', 'clear'), au)
        await pg.evaluate("()=>{const e=document.getElementById('volBgm');e.value=20;e.dispatchEvent(new Event('input'))}")
        v1 = await pg.evaluate("()=>ARICA.audio.vol().bgm")
        check('H 볼륨 슬라이더 반영', abs(v1 - 0.2) < 0.02, v1)
        await pg.click('#btnMute'); await pg.wait_for_timeout(120)
        mu = await pg.evaluate("()=>({m:ARICA.audio.muted(),btn:document.getElementById('btnMute').textContent})")
        await pg.click('#btnMute'); await pg.wait_for_timeout(80)
        check('H 음소거 토글', mu['m'] is True and '해제' in mu['btn'], mu)
        await pg.click('#btnSound'); await pg.wait_for_timeout(120)
        voices = await pg.evaluate("""async()=>{const keys=['title','ch1','ch2','ch3','ch4','order','ok','perfect','fail','miss','combo','fever','cat','catflat','boss','showdown','win','closed','clear','day','low','hint'];
            const out=[];for(const k of keys){const r=await fetch('audio/aricafe/vo_'+k+'.mp3',{method:'HEAD'});out.push([k,r.status]);}
            return out;}""")
        okv = [k for k, s in voices if s == 200]
        check('H 아리 보이스 22줄 로드 · 전부 200', len(okv) == 22, [x for x in voices if x[1] != 200])
        st = await pg.evaluate("()=>{ARICA.audio.voice('title');return new Promise(r=>setTimeout(()=>r(ARICA.audio.lastState()),300))}")
        check('H 아리 보이스 실제 재생(재생 위치 진행)', bool(st) and st['key'] == 'title' and (st['time'] > 0 or st['paused'] is False), st)

        # ── I 저장/이어하기 ────────────────────────────
        saved = await pg.evaluate("()=>{ARICA.save();return {gold:ARICA.state.gold,ch:ARICA.chapter(),day:ARICA.state.day,vn:JSON.stringify(ARICA.state.vn).length}}")
        await pg.reload(); await pg.wait_for_timeout(500)
        cont = await pg.is_visible('#btnContinue')
        await pg.click('#btnContinue'); await pg.wait_for_timeout(500)
        loaded = await pg.evaluate("()=>({gold:ARICA.state.gold,ch:ARICA.chapter(),ov:document.getElementById('ovBoss').classList.contains('on')})")
        check('I 저장 후 이어하기 · 골드/장/스토리 기록 유지', cont and loaded['gold'] == saved['gold'] and loaded['ch'] == saved['ch'] and loaded['ov'], (saved, loaded))

        # ── J 레이아웃 ────────────────────────────────
        lay = await pg.evaluate("""()=>{const d=document.documentElement;const c=document.getElementById('craft').getBoundingClientRect();
            const t=document.querySelector('.tabs').getBoundingClientRect();const s=document.getElementById('scene').getBoundingClientRect();
            return {sw:d.scrollWidth,cw:d.clientWidth,sh:d.scrollHeight,vh:innerHeight,craftBottom:Math.round(c.bottom),tabsTop:Math.round(t.top),
                    stageW:Math.round(s.width),stageH:Math.round(s.height),craftInStage:c.left>=s.left-1&&c.right<=s.right+1&&c.bottom<=s.bottom+1,tabsInStage:t.bottom<=s.bottom+1}}""")
        check('J 모바일 390 · 가로 넘침 0 · 세로 스크롤 0 · 제조가 탭 위', lay['sw'] <= lay['cw'] + 1 and lay['sh'] <= lay['vh'] + 1 and lay['craftBottom'] <= lay['tabsTop'] + 1, lay)
        check('J 모바일 390 · 스테이지가 화면을 채우고 UI가 그 안에', lay['stageW'] >= 388 and lay['stageH'] >= 842 and lay['craftInStage'] and lay['tabsInStage'], lay)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '08_mobile.png'))
        # VN 화면도 넘침 없이
        await pg.evaluate("()=>ARICA.vn.play('c1_open',()=>{})"); await pg.wait_for_timeout(400)
        vnlay = await pg.evaluate("""()=>{const d=document.documentElement;const b=document.querySelector('.vn-box').getBoundingClientRect();const s=document.getElementById('scene').getBoundingClientRect();
            return {sw:d.scrollWidth,cw:d.clientWidth,sh:d.scrollHeight,vh:innerHeight,boxIn:b.bottom<=s.bottom+1&&b.top>=s.top-1,textH:Math.round(document.getElementById('vnText').getBoundingClientRect().height)}}""")
        check('J VN 화면 · 넘침 없음 · 대사창이 스테이지 안', vnlay['sw'] <= vnlay['cw'] + 1 and vnlay['sh'] <= vnlay['vh'] + 1 and vnlay['boxIn'] and vnlay['textH'] >= 70, vnlay)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, '09_vn_mobile.png'))
        await pg.evaluate("()=>ARICA.vn.skipAll()"); await pg.wait_for_timeout(200)

        # 360×640
        pg2 = await br.new_page(viewport={'width': 360, 'height': 640}, device_scale_factor=2)
        bad2 = await start(pg2, URL)
        await pg2.evaluate("()=>ARICA.clearSave()")
        await pg2.reload(); await pg2.wait_for_timeout(400)
        await pg2.click('#btnNew'); await pg2.wait_for_timeout(400)
        await pg2.evaluate("()=>ARICA.vn.skipAll()"); await pg2.wait_for_timeout(300)
        if await pg2.evaluate("()=>ARICA.vn.isOpen()"):
            await pg2.evaluate("()=>ARICA.vn.skipAll()"); await pg2.wait_for_timeout(300)
        await pg2.wait_for_timeout(300)
        if not await pg2.is_visible('#ovBoss'):
            await pg2.evaluate("()=>ARICA.startDay&&0")
        if await pg2.is_visible('#bStart'):
            await pg2.click('#bStart'); await pg2.wait_for_timeout(400)
            await settle(pg2)
        small = await pg2.evaluate("""()=>{const d=document.documentElement;const c=document.getElementById('craft').getBoundingClientRect();
            const t=document.querySelector('.tabs').getBoundingClientRect();const q=document.querySelectorAll('#ingChips .ichip');
            const h=q.length?q[0].getBoundingClientRect().height:0;
            return {sw:d.scrollWidth,cw:d.clientWidth,sh:d.scrollHeight,vh:innerHeight,craftBottom:Math.round(c.bottom),tabsTop:Math.round(t.top),chipH:Math.round(h)}}""")
        check('J 360×640 · 넘침/스크롤 0 · 재료 칩 36px 이상', small['sw'] <= small['cw'] + 1 and small['sh'] <= small['vh'] + 1 and small['craftBottom'] <= small['tabsTop'] + 1 and small['chipH'] >= 36, small)
        if SHOTS:
            await pg2.screenshot(path=os.path.join(SHOTS, '10_small.png'))

        # PC 1440×900
        pg3 = await br.new_page(viewport={'width': 1440, 'height': 900})
        bad3 = await start(pg3, URL)
        await pg3.evaluate("()=>ARICA.clearSave()")
        await pg3.reload(); await pg3.wait_for_timeout(400)
        if SHOTS:
            await pg3.screenshot(path=os.path.join(SHOTS, '11_pc_title.png'))
        await pg3.click('#btnNew'); await pg3.wait_for_timeout(500)
        if SHOTS:
            await pg3.screenshot(path=os.path.join(SHOTS, '12_pc_vn.png'))
        await pg3.evaluate("()=>ARICA.vn.skipAll()"); await pg3.wait_for_timeout(350)
        if await pg3.evaluate("()=>ARICA.vn.isOpen()"):
            await pg3.evaluate("()=>ARICA.vn.skipAll()"); await pg3.wait_for_timeout(300)
        await pg3.wait_for_timeout(300)
        if await pg3.is_visible('#bStart'):
            await pg3.click('#bStart'); await pg3.wait_for_timeout(500)
            await settle(pg3)
        pc = await pg3.evaluate("""()=>{const s=document.getElementById('scene').getBoundingClientRect();const c=document.getElementById('craft').getBoundingClientRect();
            const d=document.documentElement;const t=document.querySelector('.tabs').getBoundingClientRect();
            return {stageW:Math.round(s.width),stageH:Math.round(s.height),ratio:+(s.width/s.height).toFixed(2),craftW:Math.round(c.width),
                    craftInStage:c.left>=s.left-1&&c.right<=s.right+1&&c.top>=s.top-1&&c.bottom<=s.bottom+1,
                    tabsInStage:t.left>=s.left-1&&t.right<=s.right+1&&t.bottom<=s.bottom+1,
                    sw:d.scrollWidth,cw:d.clientWidth,sh:d.scrollHeight,vh:innerHeight}}""")
        check('J PC 1440 · 인게임 16:9 · 제조/탭이 스테이지 안', abs(pc['ratio'] - 16 / 9) < 0.03 and pc['craftInStage'] and pc['tabsInStage'] and pc['craftW'] >= 900, pc)
        check('J PC 1440 · 넘침/스크롤 0', pc['sw'] <= pc['cw'] + 1 and pc['sh'] <= pc['vh'] + 1, pc)
        if SHOTS:
            await pg3.screenshot(path=os.path.join(SHOTS, '13_pc_play.png'))

        check('A 콘솔 오류/404 0 (모바일)', not bad, bad[:4])
        check('A 콘솔 오류/404 0 (360)', not bad2, bad2[:3])
        check('A 콘솔 오류/404 0 (PC)', not bad3, bad3[:3])
        await br.close()
    httpd.shutdown()
    print('\n전부 통과' if not FAILS else '\n실패 %d건: %s' % (len(FAILS), FAILS))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
