#!/usr/bin/env python3
"""아리 카페 🧾 진상 손님(영수증 폭탄) 시험 — 2026-12-04 사장님 「만들기 빡센 주문을 하는 고난이도 손님」 시안 A.

  J1 출몰: 1장 1~2일차 0명 · 1장 3일차↑ 1명 · 2·3장 2명 · 4장 3명 · 첫 손님은 진상 아님
  J2 영수증: 담기 횟수(장별) · NO 줄 수 · 칩 12개 · 주문표가 가려지지 않는다 · 영수증 칸이 보인다
  J3 NO 줄을 담으면 실수 + 최고 B · 다 맞히면 S/A 에 보수 ×3 · 별점 +0.2
  J4 놓치면 리뷰 테러: 별점 −0.3 · 멘탈 −15
  J5 실제 하루 흐름에서 진상이 순번대로 들어온다 · 화면(PC·폰) 넘침 없음

사용: python3 tests/aricafe_jinsang_test.py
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


async def drain(pg, limit=200):
    for _ in range(limit):
        st = await pg.evaluate("()=>ARICA.vn.isOpen()?ARICA.vn.state():null")
        if not st:
            return
        if st.get('choice'):
            await pg.evaluate("(k)=>ARICA.evt.pick(k)", 'a')
        else:
            await pg.evaluate("()=>ARICA.vn.next()")
        await pg.wait_for_timeout(8)


async def fresh(br, url, vp=(1440, 900)):
    pg = await br.new_page(viewport={'width': vp[0], 'height': vp[1]})
    bad = []
    pg.on('pageerror', lambda e: bad.append(str(e)))
    await pg.add_init_script("localStorage.setItem('sqadmin','1')")
    await pg.goto(url); await pg.wait_for_timeout(400)
    await pg.evaluate("()=>ARICA.newGame()"); await pg.wait_for_timeout(200)
    await drain(pg); await pg.wait_for_timeout(300); await drain(pg)
    await pg.evaluate("()=>document.getElementById('ovBoss').classList.remove('on')")
    return pg, bad


async def main():
    httpd, URL = serve()
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print('SKIP playwright 없음'); return
    async with async_playwright() as p:
        exe = '/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None
        br = await p.chromium.launch(executable_path=exe, args=['--no-sandbox']) if exe else await p.chromium.launch()
        pg, bad = await fresh(br, URL)

        # J1 출몰 수
        res = {}
        for ch, day in [(0, 1), (0, 2), (0, 3), (1, 1), (2, 5), (3, 2)]:
            res[(ch, day)] = await pg.evaluate("([c,d])=>{ARICA.state.ch=c;ARICA.setDay(d);ARICA.startDay(true);return ARICA.jin.plan()}", [ch, day])
        n = {k: len(v) for k, v in res.items()}
        check('J1 1장 1·2일차 진상 없음', n[(0, 1)] == 0 and n[(0, 2)] == 0, n)
        check('J1 1장 3일차 1명 · 2장 2명 · 3장 2명 · 4장 3명', n[(0, 3)] == 1 and n[(1, 1)] == 2 and n[(2, 5)] == 2 and n[(3, 2)] == 3, n)
        check('J1 첫 손님(0번)은 진상이 아니다', all(0 not in v for v in res.values()))

        # J2 영수증 모양
        for ch in range(4):
            await pg.evaluate("(c)=>{ARICA.state.ch=c;ARICA.setDay(4);ARICA.startDay(true)}", ch)
            info = await pg.evaluate("""()=>{const out=[];for(let i=0;i<30;i++){const o=ARICA.jin.make('darkmocha');
              out.push({t:o.need.length,b:o.ban.length,clash:o.ban.some(x=>o.need.includes(x)),lines:o.lines.length})}return out}""")
            cfg = await pg.evaluate("()=>ARICA.jin.cfg")
            tmin, tmax = cfg['taps'][ch], cfg['taps'][ch] + 1
            check('J2 %d장 담기 %d~%d회 · NO %d줄 · NO 와 주문이 안 겹침' % (ch + 1, tmin, tmax, cfg['bans'][ch]),
                  all(tmin <= x['t'] <= tmax and x['b'] == cfg['bans'][ch] and not x['clash'] for x in info),
                  [(x['t'], x['b'], x['lines']) for x in info[:5]])
        await pg.evaluate("()=>{ARICA.state.ch=1;ARICA.setDay(6);ARICA.startDay(true);ARICA.forceJinsang('darkmocha')}")
        await pg.wait_for_timeout(200)
        ui = await pg.evaluate("""()=>({chips:document.querySelectorAll('#ingChips .ichip').length,
            rc:document.getElementById('craft').classList.contains('jin'),
            rlines:document.querySelectorAll('#jinRcpt .ln').length, nol:document.querySelectorAll('#jinRcpt .ln.no').length,
            guest:document.getElementById('guest').classList.contains('jin'), tag:document.getElementById('gCond').textContent})""")
        check('J2 칩 12개 · 영수증 칸 표시 · 손님 진상 표시', ui['chips'] == 12 and ui['rc'] and ui['rlines'] >= 6 and ui['nol'] == 2 and ui['guest'] and '진상' in ui['tag'], ui)
        await pg.wait_for_timeout(3200)
        hid = await pg.evaluate("()=>document.querySelectorAll('#order .sb.hid').length + (ARICA.cur().hideAt||0)")
        check('J2 진상 영수증은 가려지지 않는다(3일차↑여도)', hid == 0, hid)

        # J3 NO 줄 → 최고 B
        await pg.evaluate("()=>{ARICA.state.combo=0;ARICA.forceJinsang('darkmocha')}")
        ban = await pg.evaluate("()=>ARICA.cur().jin.ban[0]")
        ok = await pg.evaluate("(i)=>ARICA.tapIng(i)", ban)
        st = await pg.evaluate("()=>({e:ARICA.cur().errors,b:ARICA.cur().banHit})")
        check('J3 NO 줄 재료는 실수로 친다', ok is False and st['e'] == 1 and st['b'] == 1, st)
        await pg.evaluate("()=>{ARICA.seq().forEach(i=>ARICA.tapIng(i));const z=ARICA.extract.zone();ARICA.extract.stopAt((z[0]+z[1])/2)}")
        await pg.wait_for_timeout(500)
        t = await pg.evaluate("()=>document.getElementById('toast').textContent")
        check('J3 NO 줄을 담았으면 완벽 추출이어도 최고 B', ('B컵' in t) or ('C컵' in t), t)

        # J3 다 맞히면 보수 ×3 · 별점 상승
        async def serve_cup(jin):
            await pg.evaluate("()=>{ARICA.state.combo=0;ARICA.state.feverUntil=0;ARICA.state.stars=4;ARICA.state.gold=0}")
            await pg.evaluate("()=>ARICA.forceJinsang('darkmocha')" if jin else "()=>ARICA.forceCustomer('darkmocha',null)")
            await pg.evaluate("()=>{ARICA.day.ev=null;ARICA.day.discount=0;ARICA.day.rush=false;ARICA.cur().startedAt=Date.now()}")
            await pg.evaluate("()=>{ARICA.seq().forEach(i=>ARICA.tapIng(i));const z=ARICA.extract.zone();ARICA.extract.stopAt((z[0]+z[1])/2)}")
            await pg.wait_for_timeout(500)
            return await pg.evaluate("()=>({g:ARICA.state.gold,s:ARICA.state.stars,t:document.getElementById('toast').textContent})")
        a = await serve_cup(False)
        b = await serve_cup(True)
        check('J3 진상 S/A 는 보수 ×3', b['g'] >= a['g'] * 2.6 and ('S컵' in b['t'] or 'A컵' in b['t']), (a, b))
        check('J3 진상 S/A 는 별점이 일반 S 보다 +0.2 더', b['s'] - a['s'] > 0.15, (a['s'], b['s']))

        # J4 놓침
        await pg.evaluate("()=>{ARICA.state.stars=4;ARICA.state.mental=80;ARICA.forceJinsang('darkmocha');ARICA.day.active.pat=0.01}")
        await pg.wait_for_timeout(600)
        m = await pg.evaluate("()=>({s:ARICA.state.stars,m:ARICA.state.mental})")
        check('J4 진상을 놓치면 별점 −0.3 · 멘탈 −15 이상', m['s'] <= 3.71 and m['m'] <= 61, m)
        check('페이지 오류 없음', not bad, bad)
        await pg.close()

        # J5 실제 하루 흐름 + 화면 넘침
        for vp in [(1440, 900), (1280, 720), (390, 844)]:
            pg, bad = await fresh(br, URL, vp)
            await pg.evaluate("()=>{ARICA.state.ch=3;ARICA.setDay(4);ARICA.startDay(true)}")
            plan = await pg.evaluate("()=>ARICA.jin.plan()")
            seen = 0
            for _ in range(14):
                a = await pg.evaluate("()=>ARICA.day&&ARICA.day.active?{j:!!ARICA.day.active.jin,n:ARICA.day.spawnN}:null")
                if a is None:
                    await pg.evaluate("()=>ARICA.spawn(1)"); await pg.wait_for_timeout(900); continue
                if a['j']:
                    seen += 1
                    ov = await pg.evaluate("""()=>{const c=document.getElementById('craft').getBoundingClientRect(),r=document.getElementById('jinRcpt').getBoundingClientRect(),
                      ch=[...document.querySelectorAll('#ingChips .ichip')].map(e=>e.getBoundingClientRect());
                      return {inside:r.right<=c.right+1&&r.bottom<=c.bottom+1&&r.left>=c.left-1, chips:ch.every(x=>x.right<=c.right+1&&x.bottom<=c.bottom+1&&x.width>30),
                        docw:document.documentElement.scrollWidth<=innerWidth+1}}""")
                    check('J5 %dx%d 영수증·칩이 패널 안 · 가로 넘침 없음' % vp, ov['inside'] and ov['chips'] and ov['docw'], ov)
                    if vp == (390, 844):
                        await pg.screenshot(path='/tmp/aricafe_jin_m.png')
                await pg.evaluate("()=>ARICA.autoServe()"); await pg.wait_for_timeout(1900)
                if seen >= 1 and vp != (1440, 900):
                    break
            if vp == (1440, 900):
                check('J5 하루 흐름에서 진상이 들어온다(4장 %d명 예정)' % len(plan), seen >= 1, (plan, seen))
            check('J5 페이지 오류 없음 %dx%d' % vp, not bad, bad)
            await pg.close()
        await br.close()
    httpd.shutdown()
    print('\n' + ('ALL PASS' if not FAILS else 'FAILS: ' + ', '.join(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    asyncio.run(main())
