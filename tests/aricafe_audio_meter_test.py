#!/usr/bin/env python3
"""아리 카페 BGM/효과음 파형 검사 — 지직거림(클리핑·파형 불연속) 0 확인.

실제 브라우저(Playwright)에서 게임을 띄우고, 마스터(컴프레서 뒤) 신호를
ScriptProcessor 로 탭해 피크와 인접 샘플 최대 변화량을 잰다.

  · peak  < 0.99  : 출력이 1.0을 넘어 잘리지 않는다(클리핑 없음)
  · jump  < 0.40  : 샘플이 툭 끊기는 지점(클릭/팝)이 없다
  · 트랙 전환(title→work→rush→boss→clear)·효과음 연타·음소거/볼륨 변화까지 훑는다

사용: python3 tests/aricafe_audio_meter_test.py
"""
import asyncio, functools, http.server, os, socketserver, sys, threading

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

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def serve():
    h = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.TCPServer(('127.0.0.1', 0), h)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return 'http://127.0.0.1:%d/aricafe.html' % httpd.server_address[1]


async def main():
    from playwright.async_api import async_playwright
    url = serve()
    async with async_playwright() as p:
        br = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await br.new_page(viewport={'width': 390, 'height': 844})
        await pg.add_init_script("window.__ARICAFE_METER=1")
        await pg.add_init_script("localStorage.setItem('sqadmin','1')")
        await pg.goto(url)
        await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>ARICA.clearSave()")
        await pg.reload()
        await pg.wait_for_timeout(1200)
        await pg.click('#btnNew')          # 사용자 제스처 → 오디오 언락
        await pg.wait_for_timeout(600)
        has = await pg.evaluate("()=>!!(window.SND && SND.meterInfo && SND.meterInfo())")
        check('검사 탭 연결(마스터 컴프레서 뒤)', has)
        if not has:
            await br.close()
            print('실패', FAILS)
            sys.exit(1)

        async def sample(ms):
            await pg.evaluate("()=>SND.meterReset()")
            await pg.wait_for_timeout(ms)
            return await pg.evaluate("()=>SND.meterInfo()")

        # 1) 타이틀 BGM
        await pg.evaluate("()=>SND.bgm('title')")
        m = await sample(2200)
        check('타이틀 BGM · 클리핑 0 · 불연속 0 · 들리는 크기', m['peak'] < 0.99 and m['jump'] < 0.40 and m['peak'] > 0.06, m)

        # 2) 트랙 전환 4회 (전환 클릭이 가장 잘 나는 구간)
        for tr in ['work', 'rush', 'boss', 'clear']:
            await pg.evaluate("(t)=>SND.bgm(t)", tr)
            await pg.wait_for_timeout(700)
            m = await sample(1400)
            check('트랙 전환 %s · 클리핑 0 · 불연속 0' % tr, m['peak'] < 0.99 and m['jump'] < 0.40, m)

        # 3) 효과음 연타
        await pg.evaluate("()=>SND.bgm('rush')")
        await pg.wait_for_timeout(400)
        await pg.evaluate("()=>SND.meterReset()")
        for k in ['tap', 'tick', 'order', 'good', 'perfect', 'bad', 'miss', 'coin', 'combo', 'fever', 'cat', 'page', 'boss', 'start', 'lose', 'clear', 'pop']:
            await pg.evaluate("(k)=>{SND.sfx(k);SND.sfx(k)}", k)
            await pg.wait_for_timeout(90)
        m = await sample(900)
        check('효과음 17종 연타 · 클리핑 0 · 불연속 0', m['peak'] < 0.99 and m['jump'] < 0.40, m)

        # 4) 볼륨 최대 + 음소거 해제 상태
        await pg.evaluate("()=>{SND.setVol('bgm',1);SND.setVol('sfx',1);SND.setMute(false);SND.bgm('boss')}")
        await pg.wait_for_timeout(600)
        m = await sample(1800)
        check('볼륨 100% 최대 · 클리핑 0', m['peak'] < 0.99, m)

        # 5) 음소거 → 무음
        await pg.evaluate("()=>SND.setMute(true)")
        await pg.wait_for_timeout(500)
        m = await sample(800)
        check('음소거 시 무음', m['peak'] < 0.02, m)

        # 6) 백그라운드 타이머 지연 시뮬레이션 후 복귀(음 몰림 방지)
        await pg.evaluate("()=>{SND.setMute(false);SND.bgm('title')}")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const t=Date.now();while(Date.now()-t<350);}")
        m = await sample(1200)
        check('타이머 지연 후 복귀 · 클리핑 0 · 불연속 0', m['peak'] < 0.99 and m['jump'] < 0.40, m)

        await br.close()
    print('\n전부 통과' if not FAILS else '\n실패: %s' % FAILS)
    sys.exit(1 if FAILS else 0)


asyncio.run(main())
