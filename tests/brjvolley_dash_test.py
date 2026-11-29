#!/usr/bin/env python3
"""브장신 배구 대쉬(몸 날리기) 시험 — 엔진 규칙 + 키보드(Shift)·터치(💨 대쉬) 조작 + 그림.
사용: CHROME=... python3 tests/brjvolley_dash_test.py [스크린샷 저장 폴더]"""
import asyncio, os, sys, json
from playwright.async_api import async_playwright
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CHROME = os.environ.get('CHROME', '/opt/pw-browsers/chromium')
URL = 'file://' + os.path.join(ROOT, 'brjvolley.html')
SHOT = sys.argv[1] if len(sys.argv) > 1 else None
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f' {info}'))
    if not cond: fails.append(name)

ENGINE = r'''
const BV=window.BrjVolley;
window.D={
  // 공을 멀리 두고 ← + 때리기 → 대쉬. 거리·잠금·되돌아옴을 잰다
  run(side){ const g=BV.create({seed:3}); g.s.phase='rally'; const p=g.s.p[side], b=g.s.ball; b.x=side?110:320; b.y=40; b.vx=0; b.vy=0;
    const x0=p.x, mv=side?{l:true}:{r:true}, ev=[]; const A=i=>side?[{},i]:[i,{}];
    g.step(...A(Object.assign({hit:true},mv))); g.s.ev.forEach(e=>ev.push(e.t)); const started=p.dash>0;
    let moved=0, jumped=false; for(let i=0;i<BV.DASH_T+BV.REC_T-1;i++){ g.step(...A({u:true,l:!mv.l,r:!mv.r})); if(p.y<BV.GROUND) jumped=true; }
    const locked=p.dash===0&&p.rec>0; const dist=Math.abs(p.x-x0); g.step(...A({})); g.step(...A({u:true}));
    return {started,ev,dist,jumped,locked,free:p.dash===0&&p.rec===0&&p.y<BV.GROUND}; },
  // 공이 손에 닿으면 대쉬 대신 받아치기(옛 동작 그대로)
  digNear(){ const g=BV.create({seed:3}); g.s.phase='rally'; const p=g.s.p[0], b=g.s.ball; b.x=p.x+10; b.y=p.y-BV.PCY-30; b.vx=0; b.vy=0; b.cool=0;
    g.step({hit:true,r:true},{}); return {dash:p.dash, ev:g.s.ev.map(e=>e.t)}; },
  // 방향 없이 때리기 · 공중 · 대기(ready) 단계에선 대쉬하지 않는다
  noDash(){ const r={}; let g=BV.create({seed:3}); g.s.phase='rally'; g.s.ball.x=320; g.step({hit:true},{}); r.noDir=g.s.p[0].dash;
    g=BV.create({seed:3}); g.s.phase='rally'; g.s.ball.x=320; g.step({u:true},{}); g.step({hit:true,r:true},{}); r.air=g.s.p[0].dash;
    g=BV.create({seed:3}); g.reset(); g.step({hit:true,r:true},{}); r.ready=g.s.p[0].dash; return r; },
  // 땅에 떨어지기 직전 공에 몸을 날리면 퍼 올려 살린다
  save(){ const g=BV.create({seed:3}); g.s.phase='rally'; const p=g.s.p[0], b=g.s.ball; p.x=60; b.x=170; b.y=150; b.vx=0; b.vy=3; b.cool=0;
    g.step({hit:true,r:true},{}); const ev=[]; let minVy=9, pts=0;
    for(let i=0;i<40;i++){ g.step({},{}); g.s.ev.forEach(e=>{ ev.push(e.t); if(e.t==='point') pts++; }); minVy=Math.min(minVy,b.vy); if(ev.includes('save')) break; }
    return {saved:ev.includes('save'), pts, minVy, vx:b.vx}; },
  // 같은 공을 대쉬 없이 걸어가면 못 받는다(대쉬가 쓸모 있다는 확인)
  walk(){ const g=BV.create({seed:3}); g.s.phase='rally'; const p=g.s.p[0], b=g.s.ball; p.x=60; b.x=170; b.y=150; b.vx=0; b.vy=3; b.cool=0;
    let pt=-1; for(let i=0;i<60&&pt<0;i++){ g.step({r:true},{}); g.s.ev.forEach(e=>{ if(e.t==='point') pt=e.side; }); } return {pt}; },
  // 다음 서브에선 엎드린 상태가 풀린다
  serveReset(){ const g=BV.create({seed:3}); g.s.phase='rally'; g.s.ball.x=320; g.step({hit:true,r:true},{}); g.s.p[0].dash=5; g.s.phase='point'; g.s.timer=1; g.step({},{}); return {dash:g.s.p[0].dash,rec:g.s.p[0].rec,phase:g.s.phase}; },
  // 무작위 퍼징: 대쉬 중에도 선수가 코트를 벗어나지 않는다
  fuzz(){ let bad=null, dashes=0, r=77; const rnd=()=>{r=(r*1103515245+12345)&0x7fffffff;return r/0x7fffffff;}; const g=BV.create({seed:5}); g.reset();
    for(let f=0;f<30000&&!bad;f++){ g.step({l:rnd()<.4,r:rnd()<.4,u:rnd()<.08,d:rnd()<.3,hit:rnd()<.2},{l:rnd()<.4,r:rnd()<.4,u:rnd()<.08,d:rnd()<.3,hit:rnd()<.2}); g.s.ev.forEach(e=>{ if(e.t==='dash') dashes++; });
      if(g.s.phase==='over'){ g.reset(); }
      for(const p of g.s.p){ const lo=p.side?BV.NET_X+4+BV.PR:BV.PR, hi=p.side?BV.W-BV.PR:BV.NET_X-4-BV.PR; if(!(p.x>=lo-.01&&p.x<=hi+.01)||!Number.isFinite(p.x)) bad=JSON.stringify(p); } const B=g.s.ball; if(![B.x,B.y,B.vx,B.vy].every(Number.isFinite)) bad='NaN'; }
    return {bad,dashes}; },
  cpu(){ let d={}; for(const lv of ['easy','normal','hard']){ d[lv]=0; for(let sd=1;sd<=4;sd++){ const g=BV.create({seed:sd,level:lv}); g.reset(); let f=0; while(g.s.phase!=='over'&&f<40000){ g.step(g.cpuInput(0,lv),g.cpuInput(1,lv)); g.s.ev.forEach(e=>{ if(e.t==='dash') d[lv]++; }); f++; } } } return d; }
};
'''

async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=CHROME, args=['--allow-file-access-from-files'])
        pg = await br.new_page(viewport={'width': 1100, 'height': 720}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300); await pg.evaluate(ENGINE)
        for side in (0, 1):
            r = await pg.evaluate(f'D.run({side})')
            check(f'대쉬 시작(side {side}): 방향+때리기, 공이 멀 때', r['started'] and 'dash' in r['ev'], r)
            check(f'대쉬 거리 60~95px (side {side})', 60 <= r['dist'] <= 95, r)
            check(f'대쉬·엎드림 동안 점프 불가 (side {side})', not r['jumped'] and r['locked'], r)
            check(f'엎드림이 끝나면 다시 움직인다 (side {side})', r['free'], r)
        r = await pg.evaluate('D.digNear()'); check('공이 닿으면 대쉬 대신 받아치기', r['dash'] == 0 and 'dig' in r['ev'], r)
        r = await pg.evaluate('D.noDash()'); check('방향 없음·공중·서브 대기 중엔 대쉬 안 함', r == {'noDir': 0, 'air': 0, 'ready': 0}, r)
        r = await pg.evaluate('D.save()'); check('몸 날려 받으면 공을 퍼 올린다(구출)', r['saved'] and r['pts'] == 0 and r['minVy'] <= -7 and r['vx'] > 0, r)
        r = await pg.evaluate('D.walk()'); check('같은 공을 걸어서는 못 받는다', r['pt'] == 1, r)
        r = await pg.evaluate('D.serveReset()'); check('다음 서브 때 대쉬 상태가 풀린다', r['dash'] == 0 and r['rec'] == 0 and r['phase'] == 'ready', r)
        r = await pg.evaluate('D.fuzz()'); check('퍼징 3만 프레임: 코트 이탈·NaN 없음', r['bad'] is None and r['dashes'] > 50, r)
        r = await pg.evaluate('D.cpu()'); check('CPU 도 몸을 날린다(어려움 > 0)', r['hard'] > 0 and r['normal'] > 0, r)

        # 키보드: 왼쪽 Shift → 보고 있는 쪽(오른쪽)으로 대쉬
        await pg.click('[data-start="cpu"][data-level="easy"]'); await pg.wait_for_timeout(200)
        await pg.evaluate("(()=>{const g=__vb.game; g.s.phase='rally'; g.s.timer=0; g.s.ball.x=330; g.s.ball.y=40; g.s.ball.vx=0; g.s.ball.vy=0; g.s.p[0].x=80; g.s.p[0].face=1;})()")
        await pg.keyboard.press('ShiftLeft'); await pg.wait_for_timeout(120)
        st = await pg.evaluate('({d:__vb.game.s.p[0].dash,r:__vb.game.s.p[0].rec,x:__vb.game.s.p[0].x,f:__vb.game.s.p[0].face})')
        check('키보드: Shift 로 보고 있는 쪽에 대쉬', (st['d'] > 0 or st['r'] > 0) and st['x'] > 85, st)
        if SHOT:
            await pg.wait_for_timeout(60); await pg.locator('#cv').screenshot(path=os.path.join(SHOT, 'dash_pc.png'))
        await pg.wait_for_timeout(800)
        await pg.evaluate("(()=>{const g=__vb.game; g.s.phase='rally'; g.s.ball.x=330; g.s.ball.y=40; g.s.ball.vy=0; g.s.p[0].x=180; g.s.p[0].dash=0; g.s.p[0].rec=0; g.s.p[0].hitLock=0;})()")
        await pg.keyboard.down('KeyA'); await pg.keyboard.press('ShiftLeft'); await pg.wait_for_timeout(100); await pg.keyboard.up('KeyA')
        st = await pg.evaluate('({d:__vb.game.s.p[0].dash,r:__vb.game.s.p[0].rec,x:__vb.game.s.p[0].x})')
        check('키보드: A + Shift 는 왼쪽으로', (st['d'] > 0 or st['r'] > 0) and st['x'] < 170, st)
        await pg.wait_for_timeout(800)
        # 길게 눌러도 한 번만(가장자리) — 대쉬 끝난 뒤 다시 날지 않는다
        await pg.evaluate("(()=>{const g=__vb.game; g.s.phase='rally'; g.s.ball.x=330; g.s.ball.y=40; g.s.ball.vy=0; g.s.p[0].x=60; g.s.p[0].face=1;})()")
        await pg.keyboard.down('ShiftLeft'); await pg.wait_for_timeout(900)
        st = await pg.evaluate('({d:__vb.game.s.p[0].dash,r:__vb.game.s.p[0].rec})'); await pg.keyboard.up('ShiftLeft')
        check('Shift 를 꾹 눌러도 한 번만 난다', st['d'] == 0 and st['r'] == 0, st)
        check('PC: 오류 없음', not errs, errs[:3])

        # 폰: 💨 대쉬 버튼 + 가로 넘침 없음
        ctx = await br.new_context(viewport={'width': 360, 'height': 740}, has_touch=True, is_mobile=True, device_scale_factor=2)
        mp = await ctx.new_page(); merrs = []; mp.on('pageerror', lambda e: merrs.append(str(e)))
        await mp.goto(URL); await mp.wait_for_timeout(300)
        await mp.click('[data-start="cpu"][data-level="easy"]'); await mp.wait_for_timeout(200)
        check('폰: 대쉬 버튼이 보인다', await mp.is_visible('#bd'))
        ow = await mp.evaluate('document.documentElement.scrollWidth>innerWidth+1')
        bb = await mp.evaluate("(()=>{const r=document.getElementById('pad').getBoundingClientRect(); return [...document.querySelectorAll('#pad button')].every(b=>{const q=b.getBoundingClientRect(); return q.left>=0&&q.right<=innerWidth;});})()")
        check('폰: 가로 넘침 없음 · 버튼이 화면 안', not ow and bb)
        await mp.evaluate("(()=>{const g=__vb.game; g.s.phase='rally'; g.s.timer=0; g.s.ball.x=330; g.s.ball.y=40; g.s.ball.vy=0; g.s.p[0].x=80; g.s.p[0].face=1;})()")
        box = await mp.locator('#bd').bounding_box()
        await mp.dispatch_event('#bd', 'pointerdown'); await mp.wait_for_timeout(50); await mp.dispatch_event('#bd', 'pointerup'); await mp.wait_for_timeout(80)
        st = await mp.evaluate('({d:__vb.game.s.p[0].dash,r:__vb.game.s.p[0].rec,x:__vb.game.s.p[0].x})')
        check('폰: 대쉬 버튼으로 몸을 날린다', (st['d'] > 0 or st['r'] > 0) and st['x'] > 85, st)
        if SHOT:
            await mp.screenshot(path=os.path.join(SHOT, 'dash_m.png'))
        check('폰: 오류 없음', not merrs, merrs[:3])
        await br.close()
    print('\n전부 통과' if not fails else f'\n실패 {len(fails)}: {fails}')
    sys.exit(1 if fails else 0)

asyncio.run(main())
