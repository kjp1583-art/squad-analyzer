#!/usr/bin/env python3
"""아리 카페 2026-12-04 개선 시험 (사장님 「전부다 개선해줘」) — 실제 브라우저(Playwright).

  R1 바늘 속도: 뒤 장일수록 빨라진다(예전엔 pace.speed 를 곱해 4장이 1장보다 느렸다)
  R2 조건 채점: 추출 조건 실패는 가산 없음 · 「아무것도 넣지 않기」는 토핑을 빼고 성공하면 보너스 · 「얼음 3개」는 아이스 칩
  R3 성장: 스펙 0 이면 보스 쇼다운 S 3잔도 탈락 · 스펙을 채우면 통과 · 화면에 심사 배율·통과 조건 안내
  R4 주문 기억: 1장 1~2일차는 주문표 그대로, 3일차부터 잠깐 뒤 「?」로 가려짐 · 담는 순서 자유
  R5 사건: 12종 · 1장 1일차는 사건 없이 영업 · 이미 본 사건은 2줄 요약 + 선택지 · 후일담 생략
  R6 단골 얼굴: 일반 손님 아바타가 이니셜 대신 클랜원 얼굴(img/novel)
  R7 잠금: ?admin=1 · ?preview 로는 안 열린다

사용: python3 tests/aricafe_rework_test.py
"""
import asyncio, os, sys, threading, functools, http.server, socketserver

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
FAILS = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + ((' ' + str(extra)) if extra != '' else ''))
    if not cond:
        FAILS.append(name)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, 'http://127.0.0.1:%d/aricafe.html' % httpd.server_address[1]


async def drain(pg, key='a', limit=200):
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
        await pg.wait_for_timeout(8)
    return n


async def fresh(br, url):
    pg = await br.new_page(viewport={'width': 1440, 'height': 900})
    bad = []
    pg.on('pageerror', lambda e: bad.append(str(e)))
    await pg.add_init_script("localStorage.setItem('sqadmin','1')")
    await pg.goto(url); await pg.wait_for_timeout(400)
    await pg.evaluate("()=>ARICA.newGame()"); await pg.wait_for_timeout(200)
    await drain(pg)
    await pg.wait_for_timeout(300)
    await drain(pg)
    await pg.evaluate("()=>document.getElementById('ovBoss').classList.remove('on')")
    return pg, bad


async def needle_period(pg, ch, heat=2):
    """장 ch·불 세기 heat 에서 누르고 있을 때 0.2→0.8 을 지나는 시간(ms)."""
    await pg.evaluate("([c,h])=>{ARICA.state.ch=c;ARICA.state.mental=80;ARICA.startDay(true);ARICA.forceCustomer('americano',null);ARICA.extract.heat(h)}", [ch, heat])
    await pg.evaluate("()=>{ARICA.seq().forEach(i=>ARICA.tapIng(i))}")
    await pg.evaluate("()=>ARICA.extract.hold()")
    t = await pg.evaluate("""()=>new Promise(res=>{const c=ARICA.cur();let t0=null;function f(now){if(!c.running)return res(-1);
      if(t0===null&&c.pos>=0.2)t0=now; if(t0!==null&&c.pos>=0.8)return res(now-t0); requestAnimationFrame(f);} requestAnimationFrame(f);})""")
    await pg.evaluate("()=>ARICA.extract.stop()")
    await pg.wait_for_timeout(1900)
    return t


async def main():
    httpd, URL = serve()
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        br = await p.chromium.launch()

        # R7 잠금
        pg0 = await br.new_page()
        await pg0.goto(URL + '?admin=1&preview&test'); await pg0.wait_for_timeout(300)
        check('R7 ?admin=1·?preview 로는 잠금이 안 풀린다', await pg0.evaluate("()=>document.documentElement.classList.contains('locked')&&!window.ARICA"))
        await pg0.close()

        pg, bad = await fresh(br, URL)

        # R1 바늘 속도
        t1 = await needle_period(pg, 0)
        t4 = await needle_period(pg, 3)
        check('R1 4장 조리가 1장보다 빠르다', 0 < t4 < t1 * 0.85, (round(t1), round(t4)))
        tl = await needle_period(pg, 0, 1)
        th = await needle_period(pg, 0, 3)
        check('R8 불 세기: 강불이 약불보다 2배 이상 빠르다', 0 < th * 2 < tl, (round(tl), round(th)))
        # R8 누르고 있는 동안만 진행 · 떼면 잔열로 조금 더 간 뒤 판정
        await pg.evaluate("()=>{ARICA.state.combo=0;ARICA.forceCustomer('americano',null);ARICA.extract.heat(2);ARICA.seq().forEach(i=>ARICA.tapIng(i))}")
        p0 = await pg.evaluate("()=>ARICA.extract.pos()"); await pg.wait_for_timeout(400)
        p1 = await pg.evaluate("()=>ARICA.extract.pos()")
        await pg.evaluate("()=>ARICA.extract.hold()"); await pg.wait_for_timeout(500)
        p2 = await pg.evaluate("()=>ARICA.extract.pos()")
        await pg.evaluate("()=>ARICA.extract.release()")
        await pg.wait_for_timeout(300)
        st = await pg.evaluate("()=>({pos:ARICA.cur()?ARICA.cur().pos:null,timing:ARICA.cur()?ARICA.cur().timing:null,running:ARICA.extract.running()})")
        check('R8 안 누르면 그대로 · 누르면 진행 · 떼면 잔열 뒤 멈추고 판정', p0 == 0 and p1 == 0 and 0.15 < p2 < 0.4 and st['running'] is False and st['timing'] in ('perfect', 'good', 'miss') and st['pos'] > p2, (p0, p1, p2, st))
        await pg.wait_for_timeout(1800)
        # R8 실제 마우스로 꾹 눌렀다 떼기
        await drain(pg)
        await pg.evaluate("()=>document.getElementById('ovBoss').classList.remove('on')")
        await pg.evaluate("()=>{ARICA.state.combo=0;ARICA.forceCustomer('americano',null);ARICA.extract.heat(1);ARICA.seq().forEach(i=>ARICA.tapIng(i))}")
        box = await pg.evaluate("()=>{const r=document.getElementById('bar').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
        await pg.mouse.move(box[0], box[1]); await pg.mouse.down(); await pg.wait_for_timeout(600)
        hold = await pg.evaluate("()=>({pos:ARICA.extract.pos(),cls:document.getElementById('bar').className})")
        await pg.mouse.up(); await pg.wait_for_timeout(400)
        after = await pg.evaluate("()=>({running:ARICA.extract.running(),timing:ARICA.cur()&&ARICA.cur().timing})")
        check('R8 마우스 꾹 누르기 → 진행(hold 표시) · 떼기 → 판정', hold['pos'] > 0.1 and 'hold' in hold['cls'] and not after['running'], (hold, after))
        await pg.wait_for_timeout(1800)
        await pg.evaluate("()=>{ARICA.state.ch=0}")

        # R2 조건 채점
        async def serve_cup(rec, cond, where):
            await pg.evaluate("()=>{ARICA.state.combo=0}")
            await pg.evaluate("([r,c])=>ARICA.forceCustomer(r,c)", [rec, cond])
            seq = await pg.evaluate("()=>ARICA.seq()")
            for i in seq:
                await pg.evaluate("(i)=>ARICA.tapIng(i)", i)
            await pg.wait_for_timeout(40)
            stop = "(z[0]+z[1])/2" if where == 'in' else "Math.min(1,z[1]+0.05)"
            await pg.evaluate("()=>{const z=ARICA.extract.zone();ARICA.extract.stopAt(" + stop + ")}")
            await pg.wait_for_timeout(420)
            return seq, await pg.evaluate("()=>document.getElementById('toast').textContent")
        seq, tz = await serve_cup('latte', 'plain', 'in')
        check('R2 「아무것도 넣지 않기」 → 토핑 빼고 담기 · 성공하면 조건 완벽', 'milk' not in seq and '조건 완벽' in tz, (seq, tz))
        seq, tz = await serve_cup('latte', 'ice3', 'in')
        check('R2 「얼음 3개」 → 아이스 칩 · 성공하면 조건 완벽', 'ice' in seq and 'hot' not in seq and '조건 완벽' in tz, (seq, tz))
        seq, tz = await serve_cup('americano', 'ristretto', 'near')
        check('R2 리스트레토 주문을 구간 밖(good)으로 뽑으면 조건 보너스 없음 · S 아님', '조건 완벽' not in tz and 'S컵' not in tz, tz)

        # R4 주문 기억
        await pg.evaluate("()=>{ARICA.setDay(1);ARICA.startDay(true);ARICA.forceCustomer('latte',null)}")
        await pg.wait_for_timeout(3700)
        h1 = await pg.evaluate("()=>document.querySelectorAll('#order .sb.hid').length")
        await pg.evaluate("()=>{ARICA.setDay(3);ARICA.startDay(true);ARICA.forceCustomer('latte',null)}")
        vis0 = await pg.evaluate("()=>document.querySelectorAll('#order .sb.hid').length")
        await pg.wait_for_timeout(3700)
        h3 = await pg.evaluate("()=>({hid:document.querySelectorAll('#order .sb.hid').length,q:document.querySelectorAll('#order .sb .q').length,txt:document.getElementById('order').innerText})")
        check('R4 1장 1일차는 가리지 않고 · 3일차는 처음엔 보였다가 가려짐(?)', h1 == 0 and vis0 == 0 and h3['hid'] == 3 and h3['q'] == 3, (h1, vis0, h3))
        seq = await pg.evaluate("()=>ARICA.seq()")
        oks = [await pg.evaluate("(i)=>ARICA.tapIng(i)", i) for i in reversed(seq)]
        st = await pg.evaluate("()=>ARICA.step()")
        check('R4 담는 순서 자유(역순으로도 정답) · 담은 칸은 다시 보임', all(oks) and st['errors'] == 0 and st['running'], (oks, st))
        await pg.evaluate("()=>{const z=ARICA.extract.zone();ARICA.extract.stopAt((z[0]+z[1])/2)}"); await pg.wait_for_timeout(400)

        # R6 단골 얼굴
        await pg.evaluate("()=>ARICA.startDay(true)")
        av = None
        for _ in range(40):
            av = await pg.evaluate("()=>{const c=ARICA.forceCustomer('americano',null);const i=document.querySelector('#gAv img');return {who:c.who.id,src:i?i.getAttribute('src'):'',ini:!!document.querySelector('#gAv .avini')}}")
            if av['who'] in ('seungwoo','myeongtae','ttokku','yumi','hallabong','ongaeng','yeri','gaeul','hungry','usjeul'):
                break
        await pg.wait_for_timeout(300)
        av['ok'] = await pg.evaluate("()=>{const i=document.querySelector('#gAv img');return !!i&&i.complete&&i.naturalWidth>0}")
        allwho = await pg.evaluate("()=>{const out=[];const ids=['seungwoo','myeongtae','ttokku','yumi','hallabong','ongaeng','yeri','gaeul','hungry','usjeul'];return ids}")
        check('R6 일반 손님(단골) 아바타 = 클랜원 얼굴 그림(이니셜 아님)', ('img/novel/av_%s' % av['who']) in av['src'] and av['ok'] and not av['ini'], av)
        for i in allwho:
            check('R6 얼굴 파일 있음 ' + i, os.path.exists(os.path.join(ROOT, 'img', 'novel', 'av_%s.webp' % i)))

        # R5 사건
        evs = await pg.evaluate("()=>ARICA.evt.list()")
        check('R5 사건 12종 이상 · 미션 조건에 빨리·노토핑·룽고·얼음 3개 포함', len(evs) >= 12 and {'quick', 'plain', 'lungo', 'ice3'} <= {o['cond'] for e in evs for o in e['opts']}, len(evs))
        await drain(pg)
        await pg.evaluate("()=>{ARICA.setDay(1);ARICA.startDay()}"); await pg.wait_for_timeout(150)
        check('R5 1장 1일차는 사건 VN 없이 바로 영업', not await pg.evaluate("()=>ARICA.vn.isOpen()"), await pg.evaluate("()=>ARICA.vn.isOpen()&&document.getElementById('vnChap').textContent"))
        await pg.evaluate("()=>{ARICA.setDay(2);ARICA.state.evtSeen={};ARICA.startDay()}"); await pg.wait_for_timeout(150)
        first = await drain(pg)
        await pg.evaluate("()=>{const s=ARICA.state;ARICA.evt.list().forEach(e=>s.evtSeen[e.id]=1);ARICA.setDay(3);ARICA.startDay()}"); await pg.wait_for_timeout(150)
        chap = await pg.evaluate("()=>document.getElementById('vnChap').textContent")
        again = await drain(pg)
        check('R5 이미 본 사건은 요약 2줄 + 선택지(첫 관람보다 훨씬 짧다)', again <= 6 and first >= again * 2, (first, again, chap))
        await pg.evaluate("()=>ARICA.endDay()"); await pg.wait_for_timeout(300)
        check('R5 다시 본 사건은 후일담 VN 없이 결산 카드', not await pg.evaluate("()=>ARICA.vn.isOpen()") and await pg.evaluate("()=>document.getElementById('ovDay').classList.contains('on')"))

        # R3 성장 — 스펙 0 쇼다운
        out0 = await pg.evaluate("()=>{const d=document.createElement('div');d.innerHTML=ARICA.needRows();const o=d.querySelector('.sd-out');return o?{cls:o.className,t:o.textContent}:null}")
        check('R3 스펙 0 → 「통과 불가」 안내', out0 and 'bad' in out0['cls'] and '불가' in out0['t'], out0)

        async def showdown(pg):
            await pg.evaluate("()=>{document.getElementById('ovDay').classList.remove('on');ARICA.state.vn.c1_trial=1;ARICA.setDay(14);ARICA.endDay()}")
            await pg.wait_for_timeout(250); await drain(pg)
            await pg.evaluate("()=>{ARICA.trial()}"); await pg.wait_for_timeout(200); await drain(pg)
            await pg.evaluate("()=>ARICA.resolve()"); await pg.wait_for_timeout(400)
            for _ in range(3):
                await pg.evaluate("()=>ARICA.showdown.finishCupS()")
                await pg.wait_for_timeout(1300)
            for _ in range(30):
                if await pg.evaluate("()=>document.getElementById('sdResult').classList.contains('on')"):
                    break
                await pg.wait_for_timeout(150)
            return await pg.evaluate("()=>({big:document.getElementById('sdRBig').textContent,line:document.getElementById('sdRLine').textContent,note:document.getElementById('sdNote').textContent})")
        r0 = await showdown(pg)
        check('R3 스펙 0 이면 S 3잔이어도 탈락', r0['big'] == '탈락' and '×0.' in r0['note'], r0)
        pg2, bad2 = await fresh(br, URL)
        await pg2.evaluate("()=>{ARICA.setResearch('b_latte',3);ARICA.setGear('beans',2);ARICA.setGear('machine',2);ARICA.setGear('decor',1);ARICA.setGear('grinder',2);}")
        r1 = await showdown(pg2)
        check('R3 연구·장비로 스펙을 채우면 S 3잔 통과', r1['big'] == '통과', r1)

        check('R0 페이지 오류 0', not bad and not bad2, bad + bad2)
        await br.close()
    httpd.shutdown()
    print('\n' + ('전부 통과' if not FAILS else '실패 %d건: %s' % (len(FAILS), FAILS)))
    sys.exit(1 if FAILS else 0)


asyncio.run(main())
