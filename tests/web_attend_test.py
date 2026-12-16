# -*- coding: utf-8 -*-
"""⚔️ 내전출석(#attend) 시험 — `python3 tests/web_attend_test.py`
  A 하단 '내전' 구역에 「⚔️ 내전출석」 탭이 있고, 누르면 #attend 로 열린다(주소창 #attend · 새로고침해도 그대로)
  B 조회는 로그인 없이도 된다 — KPI 4칸(진행중·막판·호출확정·대기자) · 진행중 블루·레드 인원 · 호출 확정 · 대기자(우선권 배지)
  C 비로그인 = 조회 전용 — 출석 버튼 대신 「디스코드 로그인하고 출석하기」, 안내 문구
  D 로그인: 내 상태(대기 n순위)에 맞춰 버튼이 열린다 · 출석취소는 action=cancel · 토큰을 같이 보낸다
  E me.can_prio=false 면 우선권 버튼이 흐려진다(진행자 안내 문구)
  F 진행자: 대기자 행 호출(promote · target) · 제외(drop_wait) · @멘션(mention_callers) · 정리(clean_callers)
  G 진행중 팀 칩 = 막판 체크(본인·진행자만) — 남의 칩은 진행자 아니면 요청을 보내지 않는다
  H 15초 자동 새로고침 + ↻ 새로고침 버튼 = /attend/state 를 다시 읽는다
  I 폰(360)·PC(1440) 가로 넘침 0 · pageerror 0 · 방문 로그(/visit)에 attend 가 남는다
"""
import asyncio, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
import web_ideal_test as WI
SRC = os.path.join(os.path.dirname(HERE), 'index.html')
fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)

# ── 봇이 실제로 주는 모양 그대로의 대기판 한 장 (2026-12-16 /attend/state 계약)
def board(me=None, **kw):
    d = {
        "ok": True, "ver": 5, "sid": "s-test-1", "start": 1797365000, "at": 1797366749,
        "teams": [
            {"name": "블루", "members": [
                {"name": "배불배불", "uid": "901", "mak": False}, {"name": "태 웅", "uid": "902", "mak": True},
                {"name": "프 싱", "uid": "903", "mak": False}, {"name": "히 히", "uid": "904", "mak": False},
                {"name": "지 르", "uid": "905", "mak": False}]},
            {"name": "레드", "members": [
                {"name": "앙앵모르딱", "uid": "911", "mak": False}, {"name": "삼겹살맛있더라", "uid": "912", "mak": False},
                {"name": "김쪼랭", "uid": "913", "mak": False}, {"name": "뎁뚜처럼", "uid": "914", "mak": True},
                {"name": "오기고리", "uid": "915", "mak": False}]}],
        "callers": [{"name": "하 오", "uid": "921", "note": "1팀 막판 충원"},
                    {"name": "동 동", "uid": "922", "note": "1팀 막판 충원"}],
        "waiters": [{"name": "지 한", "uid": "931", "prio": "full"},
                    {"name": "신 림", "uid": "932", "prio": "late"},
                    {"name": "준 재", "uid": "933", "prio": ""},
                    {"name": "정희수", "uid": "934", "prio": ""},
                    {"name": "맛동산장인 유미", "uid": "111", "prio": ""}],
        "counts": {"playing": 10, "mak": 2, "callers": 2, "waiters": 5},
        "me": me, "host": bool(me and me.get("is_host")),
    }
    d.update(kw)
    return d

ME = {"uid": "111", "name": "맛동산장인 유미", "is_host": False, "where": "wait", "mak": False, "prio": "", "can_prio": True}
ME_NOPRIO = dict(ME, can_prio=False)
HOST = {"uid": "111", "name": "맛동산장인 유미", "is_host": True, "where": "none", "mak": False, "prio": "", "can_prio": True}
ME_TEAM = {"uid": "902", "name": "태 웅", "is_host": False, "where": "team", "mak": True, "prio": "", "can_prio": False}

# 페이지 안에서 fetch 를 가로채 봇 대기판을 흉내 낸다(실제 봇은 라이브 확인에서 따로 부른다)
STUB = """(resp)=>{
  window.__attReq=[]; window.__allReq=[];
  window.__attResp=resp;
  const real=window.fetch.bind(window);
  window.__attSetup=(r)=>{ window.__attResp=r; };
  window.fetch=(u,o)=>{
    const url=String((u&&u.url)||u);
    let body=null; try{ body=o&&o.body?JSON.parse(o.body):null; }catch(e){}
    window.__allReq.push({url:url, body:body});
    if(url.indexOf('/attend/')>=0){
      window.__attReq.push({url:url, body:body});
      const r=window.__attResp, out=(typeof r==='function')?r(body,url):r;
      return Promise.resolve(new Response(JSON.stringify(out),{status:200,headers:{'content-type':'application/json'}}));
    }
    return real(u,o);
  };
}"""

KPI_JS = "()=>[...document.querySelectorAll('#attKpi .att-kv')].map(e=>e.textContent.trim())"
OV_JS = "()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})"
ROW_JS = """(sel)=>[...document.querySelectorAll(sel+' .att-row')].map(r=>({
  n:(r.querySelector('.att-nm')||{}).textContent||'',
  tags:[...r.querySelectorAll('.att-tag')].map(t=>t.textContent.trim()),
  note:(r.querySelector('.att-sub')||{}).textContent||'',
  btns:[...r.querySelectorAll('button')].map(b=>b.textContent.trim()),
  me:r.classList.contains('me')}))"""
TAB_JS = "()=>[...document.querySelectorAll('.tabs .tab')].map(t=>t.textContent.trim())"


async def scene_guest(pg, slow):
    out = {}
    await pg.evaluate(STUB, board(None))
    out['tabs'] = await pg.evaluate(TAB_JS)
    # 하단 「⚔️ 내전출석」 탭을 눌러 연다
    await pg.evaluate("""()=>{const b=[...document.querySelectorAll('.tabs .tab')].find(t=>t.textContent.indexOf('내전출석')>=0); if(b) b.click();}""")
    await pg.wait_for_selector('#attKpi .att-kv', timeout=8000)
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    out['hash'] = await pg.evaluate("()=>location.hash")
    out['sec'] = await pg.evaluate("()=>{const b=document.querySelector('.secnav .sec.on');return b?b.textContent.trim():''}")
    out['onTab'] = await pg.evaluate("()=>{const b=document.querySelector('.tabs .tab.on');return b?b.textContent.trim():''}")
    out['kpi'] = await pg.evaluate(KPI_JS)
    out['callers'] = await pg.evaluate(ROW_JS, '#attCallList')
    out['waiters'] = await pg.evaluate(ROW_JS, '#attWaitList')
    out['teams'] = await pg.evaluate("""()=>[...document.querySelectorAll('#attTeams .att-tbox')].map(b=>({
      name:b.querySelector('.att-thd span').textContent.trim(),
      sub:b.querySelector('.att-sub').textContent.trim(),
      chips:[...b.querySelectorAll('.att-chip')].map(c=>({n:c.textContent.trim(), mak:c.classList.contains('mak')}))}))""")
    out['state'] = await pg.evaluate("()=>document.getElementById('attState').textContent.trim()")
    out['btns'] = await pg.evaluate("()=>[...document.querySelectorAll('#attBtns button')].map(b=>b.textContent.trim())")
    out['note'] = await pg.evaluate("()=>document.getElementById('attNote').textContent.trim()")
    out['acts'] = await pg.evaluate("()=>[...document.querySelectorAll('#attCallAct button,#attWaitAct button')].map(b=>b.textContent.trim())")
    out['drag'] = await pg.evaluate("()=>({handles:document.querySelectorAll('.att-drag').length, draggable:document.querySelectorAll('#attWrap .att-row[draggable=\"true\"]').length})")
    out['when'] = await pg.evaluate("()=>document.getElementById('attWhen').textContent.trim()")
    out['sess'] = await pg.evaluate("()=>document.getElementById('attSess').textContent.trim()")
    out['req'] = await pg.evaluate("()=>window.__attReq.slice()")
    out['visit'] = await pg.evaluate("()=>window.__allReq.filter(r=>/\\/visit$/.test(r.url)).map(r=>r.body&&r.body.tab)")
    out['ov'] = await pg.evaluate(OV_JS)
    # ↻ 새로고침 = 다시 읽기
    n0 = len(out['req'])
    await pg.click('#attRf'); await pg.wait_for_timeout(600)
    out['req_manual'] = len(await pg.evaluate("()=>window.__attReq")) - n0
    if slow:
        n1 = await pg.evaluate("()=>window.__attReq.length")
        await pg.wait_for_timeout(2500)   # 2초 자동 ver 체크
        out['req_auto'] = (await pg.evaluate("()=>window.__attReq.length")) - n1
        out['auto_url'] = await pg.evaluate("()=>{const r=window.__attReq;return r.length?r[r.length-1].url:''}")
        out['when2'] = await pg.evaluate("()=>document.getElementById('attWhen').textContent.trim()")
        # 다른 탭으로 가면 폴링이 멈춘다(안 보는 화면을 계속 읽지 않게)
        await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(500)
        n2 = await pg.evaluate("()=>window.__attReq.length")
        await pg.wait_for_timeout(4500)
        out['req_after_leave'] = (await pg.evaluate("()=>window.__attReq.length")) - n2
        await pg.evaluate("()=>go('attend')")
        await pg.wait_for_timeout(700)
    out['overflow_src'] = await pg.evaluate("()=>document.querySelectorAll('#attWrap *').length")
    if slow:
        # 새 탭으로 #attend 주소만 열기 — 부팅 딥링크가 홈 대신 대기판을 연다
        p2 = await pg.context.new_page()
        try:
            await p2.goto("http://127.0.0.1:8765/index.html#attend")
            await p2.wait_for_function("()=>!!document.getElementById('attKpi')", timeout=25000)
            out['deep'] = await p2.evaluate("()=>[location.hash, (document.querySelector('.tabs .tab.on')||{}).textContent||'', !!document.getElementById('attKpi'), (document.querySelector('#attBtn')||{textContent:''}).textContent]")
        except Exception as e:
            out['deep'] = ['ERR', str(e)[:120]]
        finally:
            await p2.close()
    return out


async def scene_member(pg):
    """로그인한 클랜원 — 대기 중(우선권 가능). 버튼 상태 → 출석취소 → 우선권."""
    out = {}
    await pg.evaluate("()=>localStorage.setItem('sgg_dc',JSON.stringify({id:'111',name:'맛동산장인 유미',token:'TOK_TEST_123456789012345678',exp:Date.now()+7200000}))")
    await pg.evaluate(STUB, board(ME))
    await pg.evaluate("()=>{dcLoad(); go('attend');}")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    out['boot_hash'] = await pg.evaluate("()=>location.hash")
    out['onTab'] = await pg.evaluate("()=>{const b=document.querySelector('.tabs .tab.on');return b?b.textContent.trim():''}")
    out['state'] = await pg.evaluate("()=>document.getElementById('attState').textContent.trim()")
    out['meName'] = await pg.evaluate("()=>document.getElementById('attMeName').textContent.trim()")
    out['btn'] = await pg.evaluate("""()=>[...document.querySelectorAll('#attBtns button')].map(b=>({t:b.parentNode&&b.textContent.trim(),
      off:b.disabled}))""")
    out['req0'] = await pg.evaluate("()=>window.__attReq.map(r=>r.url)")
    # 우선권 → value:'full'
    prio_waiters = [{"name": "맛동산장인 유미", "uid": "111", "prio": "full"}] + [w for w in board(ME)['waiters'] if w['uid'] != '111']
    prio_resp = board(dict(ME, prio="full"), waiters=prio_waiters, msg="💎 우선권 사용 — 대기 1순위로 올라갔어요.")
    await pg.evaluate("()=>window.__attSetup(%s)" % json.dumps(prio_resp, ensure_ascii=False))
    await pg.evaluate("""()=>{const b=[...document.querySelectorAll('#attBtns button')].find(x=>x.textContent.indexOf('우선권')>=0); b.click();}""")
    await pg.wait_for_timeout(900)
    out['prioReq'] = await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action).map(r=>r.body)")
    out['afterPrio'] = await pg.evaluate("()=>document.getElementById('attState').textContent.trim()")
    out['toast'] = await pg.evaluate("()=>{const t=document.getElementById('attToast');return t?t.textContent.trim():''}")
    out['handles'] = await pg.evaluate("()=>document.querySelectorAll('.att-drag').length")
    # 출석취소 → 사유 팝업(모달) → 빈칸 안내 → 사유 입력 후 확인 → action=cancel + reason
    cancel_resp = board(dict(ME, where="none"), counts={"playing": 10, "mak": 2, "callers": 2, "waiters": 4}, msg="❌ 출석을 취소했어요.",
                        waiters=[w for w in board(ME)['waiters'] if w['uid'] != '111'])
    await pg.evaluate("()=>window.__attSetup(%s)" % json.dumps(cancel_resp, ensure_ascii=False))
    n_before = await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action==='cancel').length")
    await pg.evaluate("""()=>{const b=[...document.querySelectorAll('#attBtns button')].find(x=>x.textContent.indexOf('출석 취소')>=0); b.click();}""")
    await pg.wait_for_timeout(250)
    out['modalOpen'] = await pg.evaluate("()=>!!document.getElementById('attCancelPop')")
    out['cancelReqBefore'] = (await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action==='cancel').length")) - n_before
    # 빈칸으로 확인 → 안내만 하고 닫지 않는다(요청 없음)
    await pg.evaluate("()=>document.getElementById('attCancelYes').click()")
    await pg.wait_for_timeout(250)
    out['modalErr'] = await pg.evaluate("()=>{const e=document.getElementById('attCancelErr');return e?e.textContent.trim():''}")
    out['modalStill'] = await pg.evaluate("()=>!!document.getElementById('attCancelPop')")
    out['cancelReqStill'] = (await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action==='cancel').length")) - n_before
    # 사유 입력 후 확인 → cancel · reason
    await pg.evaluate("""()=>{const ta=document.getElementById('attCancelReason'); ta.value='  급한   일이 생겨서 '; ta.dispatchEvent(new Event('input',{bubbles:true})); document.getElementById('attCancelYes').click();}""")
    await pg.wait_for_timeout(900)
    out['modalClosed'] = await pg.evaluate("()=>!document.getElementById('attCancelPop')")
    out['cancelReq'] = await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action).map(r=>r.body)")
    out['afterCancel'] = await pg.evaluate("()=>document.getElementById('attState').textContent.trim()")
    # 닫기 버튼·빈칸은 취소 요청을 보내지 않는다 — 다시 열고 닫아 본다
    await pg.evaluate("""()=>{const b=[...document.querySelectorAll('#attBtns button')].find(x=>x.textContent.indexOf('출석 취소')>=0); if(b) b.click();}""")
    await pg.wait_for_timeout(150)
    await pg.evaluate("()=>{const n=document.getElementById('attCancelNo'); if(n) n.click();}")
    await pg.wait_for_timeout(150)
    out['modalClosedByNo'] = await pg.evaluate("()=>!document.getElementById('attCancelPop')")
    return out


async def scene_noprio(pg):
    out = {}
    await pg.evaluate("()=>localStorage.setItem('sgg_dc',JSON.stringify({id:'111',name:'맛동산장인 유미',token:'TOK_TEST_123456789012345678',exp:Date.now()+7200000}))")
    await pg.evaluate(STUB, board(ME_NOPRIO))
    await pg.evaluate("()=>{dcLoad(); go('attend');}")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    out['btn'] = await pg.evaluate("""()=>[...document.querySelectorAll('#attBtns button')].map(b=>({t:b.textContent.trim(),off:b.disabled}))""")
    out['note'] = await pg.evaluate("()=>document.getElementById('attNote').textContent.trim()")
    return out


async def scene_host(pg):
    out = {}
    await pg.evaluate("()=>localStorage.setItem('sgg_dc',JSON.stringify({id:'111',name:'맛동산장인 유미',token:'TOK_TEST_123456789012345678',exp:Date.now()+7200000}))")
    await pg.evaluate(STUB, board(HOST))
    await pg.evaluate("()=>{dcLoad(); go('attend');}")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    out['meName'] = await pg.evaluate("()=>document.getElementById('attMeName').textContent.trim()")
    out['acts'] = await pg.evaluate("()=>[...document.querySelectorAll('#attCallAct button,#attWaitAct button')].map(b=>b.textContent.trim())")
    out['drag'] = await pg.evaluate("()=>({handles:document.querySelectorAll('#attWaitList .att-drag,#attCallList .att-drag').length, draggable:document.querySelectorAll('#attWaitList .att-row[draggable=\"true\"],#attCallList .att-row[draggable=\"true\"]').length})")
    out['waitRowBtns'] = await pg.evaluate("()=>[...document.querySelectorAll('#attWaitList .att-row')][0].querySelectorAll('button').length")
    out['callRowBtns'] = await pg.evaluate("()=>[...document.querySelectorAll('#attCallList .att-row')][0].querySelectorAll('button').length")
    # 대기자 1번(지 한) 호출
    await pg.evaluate("""()=>{const r=document.querySelectorAll('#attWaitList .att-row')[0];
      const b=[...r.querySelectorAll('button')].find(x=>x.textContent.trim()==='호출'); b.click();}""")
    await pg.wait_for_timeout(800)
    # 호출자 1번 제외
    await pg.evaluate("""()=>{const r=document.querySelectorAll('#attCallList .att-row')[0];
      const b=[...r.querySelectorAll('button')].find(x=>x.textContent.trim()==='제외'); b.click();}""")
    await pg.wait_for_timeout(700)
    # @멘션 · 막판만큼 호출 · 일괄제거 · 명단정리
    for label in ('🔔 @멘션', '⚡ 막판만큼 호출', '호출자 일괄제거', '대기자 일괄제거', '📋 명단정리'):
        await pg.evaluate("""(lb)=>{const b=[...document.querySelectorAll('#attCallAct button,#attWaitAct button')].find(x=>x.textContent.trim()===lb); if(b) b.click();}""", label)
        await pg.wait_for_timeout(450)
    out['req'] = await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action).map(r=>({a:r.body.action,t:r.body.target||null,v:r.body.value||null}))")
    # 남의 칩 막판 → 진행자라 되지만, 요청 target 이 그 사람이어야 한다
    await pg.evaluate("""()=>{const c=[...document.querySelectorAll('#attTeams .att-chip')].find(x=>x.textContent.indexOf('프 싱')>=0); c.click();}""")
    await pg.wait_for_timeout(700)
    out['makReq'] = await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action==='mak').map(r=>r.body)")
    # ── 드래그 앤 드롭 — PC HTML5 DnD: 같은 목록 안 순서 변경(폴링 보류·드롭 하이라이트 확인 포함) ──
    out['dnd1'] = await pg.evaluate("""async ()=>{
      const rows=[...document.querySelectorAll('#attWaitList .att-row')];
      const dt=new DataTransfer();
      const n0=window.__attReq.length;
      rows[0].dispatchEvent(new DragEvent('dragstart',{bubbles:true,cancelable:true,dataTransfer:dt}));
      const paused=!!ATT.dragging;
      const zoneOn=document.querySelectorAll('#attWaitList.dropzone,#attCallList.dropzone').length;
      attTick();
      await new Promise(r=>setTimeout(r,250));
      const polled=window.__attReq.length-n0;
      const tgt=rows[2].getBoundingClientRect();
      const ev={bubbles:true,cancelable:true,dataTransfer:dt,clientX:tgt.left+tgt.width/2,clientY:tgt.bottom-2};
      rows[2].dispatchEvent(new DragEvent('dragover',ev));
      const marked=document.querySelectorAll('#attWaitList .att-row.drop-before,#attWaitList .att-row.drop-after').length;
      const over=document.querySelectorAll('#attWaitList.dropover').length;
      rows[2].dispatchEvent(new DragEvent('drop',ev));
      await new Promise(r=>setTimeout(r,700));
      const moves=window.__attReq.filter(r=>r.body&&r.body.action==='move').map(r=>r.body);
      return {paused, zoneOn, polled, marked, over, dragging:!!ATT.dragging, move:moves[0]||null};
    }""")
    # ── 드래그 앤 드롭 — 대기자 → 호출 확정 ──
    out['dnd2'] = await pg.evaluate("""async ()=>{
      const rows=[...document.querySelectorAll('#attWaitList .att-row')];
      const dt=new DataTransfer();
      rows[0].dispatchEvent(new DragEvent('dragstart',{bubbles:true,cancelable:true,dataTransfer:dt}));
      const tgt=document.querySelector('#attCallList .att-row').getBoundingClientRect();
      const ev={bubbles:true,cancelable:true,dataTransfer:dt,clientX:tgt.left+tgt.width/2,clientY:tgt.top+2};
      document.querySelector('#attCallList .att-row').dispatchEvent(new DragEvent('dragover',ev));
      document.querySelector('#attCallList .att-row').dispatchEvent(new DragEvent('drop',ev));
      await new Promise(r=>setTimeout(r,700));
      const moves=window.__attReq.filter(r=>r.body&&r.body.action==='move').map(r=>r.body);
      return {move:moves[moves.length-1]||null, n:moves.length};
    }""")
    # ── 터치(포인터) 드래그 — 호출 확정의 ⋮⋮ 핸들을 끌어 대기 명단으로 ──
    out['touch'] = await pg.evaluate("""async ()=>{
      const h=document.querySelector('#attCallList .att-drag');
      const hr=h.getBoundingClientRect();
      const rows=[...document.querySelectorAll('#attWaitList .att-row')];
      const tr=rows[1].getBoundingClientRect();
      const mk=(t,x,y)=>new PointerEvent(t,{bubbles:true,cancelable:true,pointerId:77,pointerType:'touch',isPrimary:true,clientX:x,clientY:y});
      h.dispatchEvent(mk('pointerdown',hr.left+hr.width/2,hr.top+hr.height/2));
      const started=!!ATT.dragging;
      const ghost=document.querySelectorAll('.att-ghost').length;
      document.dispatchEvent(mk('pointermove',tr.left+tr.width/2,tr.top+2));
      document.dispatchEvent(mk('pointerup',tr.left+tr.width/2,tr.top+2));
      await new Promise(r=>setTimeout(r,700));
      const moves=window.__attReq.filter(r=>r.body&&r.body.action==='move').map(r=>r.body);
      return {started, ghost, dragging:!!ATT.dragging, ghostsLeft:document.querySelectorAll('.att-ghost').length, move:moves[moves.length-1]||null, n:moves.length};
    }""")
    # ── 📋 명단정리 → post_summary · 토스트 ──
    out['sum'] = await pg.evaluate("""async ()=>{
      window.__attSetup(Object.assign({},window.__attResp,{msg:'📋 명단정리를 #인원호출 에 보냈어요.'}));
      const b=[...document.querySelectorAll('#attCallAct button')].find(x=>x.textContent.indexOf('명단정리')>=0);
      b.click(); await new Promise(r=>setTimeout(r,700));
      const t=document.getElementById('attToast');
      return {toast:t?t.textContent.trim():'', n:window.__attReq.filter(r=>r.body&&r.body.action==='post_summary').length};
    }""")
    return out


DRAG_BOOT = """async (fail, delay)=>{
  const names=()=>[...document.querySelectorAll('#attWaitList .att-row .att-nm')].map(e=>e.textContent.trim());
  const before=names();
  const prev=window.fetch;
  window.__mv=[];
  window.fetch=(u,o)=>{
    const url=String((u&&u.url)||u);
    if(url.indexOf('/attend/action')>=0&&o&&o.method==='POST'){
      let body=null; try{ body=JSON.parse(o.body); }catch(e){}
      window.__mv.push(body);
      const resp=fail?{ok:false,code:'error'}:window.__attResp;
      return new Promise(res=>setTimeout(()=>res(new Response(JSON.stringify(resp),{status:200,headers:{'content-type':'application/json'}})),delay));
    }
    return prev(u,o);
  };
  const dragTo=(fromRow,toRow,where)=>{
    const dt=new DataTransfer();
    fromRow.dispatchEvent(new DragEvent('dragstart',{bubbles:true,cancelable:true,dataTransfer:dt}));
    const rc=toRow.getBoundingClientRect();
    const y=where==='after'?rc.bottom-2:rc.top+2;
    const ev={bubbles:true,cancelable:true,dataTransfer:dt,clientX:rc.left+rc.width/2,clientY:y};
    toRow.dispatchEvent(new DragEvent('dragover',ev));
    toRow.dispatchEvent(new DragEvent('drop',ev));
  };
  return {names, before, dragTo, restore:()=>{ window.fetch=prev; }};
}"""

DRAG_FAST_JS = """async ()=>{
  const h=await window.__dragboot(false, 900);
  const names=h.names;
  document.getElementById('attWaitList').scrollIntoView({block:'center'});   // 목록을 화면 안으로(좌표로 놓으니까)
  let rows=[...document.querySelectorAll('#attWaitList .att-row')];
  h.dragTo(rows[rows.length-1], rows[0], 'before');       // 맨 아래(맛동산장인 유미)를 맨 위로
  const afterFirst=names();                               // ← 서버 응답(900ms) 전에 이미 바뀌어 있어야 한다
  const busy1=attMoveBusy();
  const s0=window.__attReq.length;
  attTick();                                              // 전송 중 — 폴링은 쉬어야 한다
  await new Promise(r=>setTimeout(r,260));
  const polledDuring=window.__attReq.length-s0;
  rows=[...document.querySelectorAll('#attWaitList .att-row')];
  h.dragTo(rows[1], rows[2], 'after');                    // 이어서 둘째 행을 셋째 자리로(연속 드래그)
  const afterSecond=names();
  await new Promise(r=>setTimeout(r,2500));               // 두 요청(각 900ms)이 끝날 때까지
  const drained=(!attMoveBusy()&&!ATT.mq.length);
  const moves=(window.__mv||[]).map(b=>({a:b.action,t:b.target,v:b.value,i:b.index}));
  h.restore();
  return {before:h.before, afterFirst, afterSecond, busy1, polledDuring, drained, moves};
}"""

DRAG_ROLLBACK_JS = """async ()=>{
  const h=await window.__dragboot(true, 120);             // 저장이 실패하는 상황
  const names=h.names;
  const rows=[...document.querySelectorAll('#attWaitList .att-row')];
  h.dragTo(rows[rows.length-1], rows[0], 'before');
  const afterDrop=names();
  await new Promise(r=>setTimeout(r,900));
  const afterFail=names();
  const t=document.getElementById('attToast');
  const toast=t?t.textContent.trim():'';
  h.restore();
  return {before:h.before, afterDrop, afterFail, toast};
}"""


async def scene_dragfast(pg):
    """🖱 드래그 반응속도(2026-12-16 사장님 「드래그로 인원 배치이동할 때 반응이 너무 느린데」)
       — 드롭하면 서버 응답을 기다리지 않고 화면이 먼저 바뀌고(낙관적), 저장은 뒤에서 따라간다."""
    out = {}
    await pg.evaluate("()=>localStorage.setItem('sgg_dc',JSON.stringify({id:'111',name:'맛동산장인 유미',token:'TOK_TEST_123456789012345678',exp:Date.now()+7200000}))")
    await pg.evaluate(STUB, board(HOST))
    await pg.evaluate("()=>{dcLoad(); go('attend');}")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    await pg.evaluate("()=>{ window.__dragboot = " + DRAG_BOOT + "; }")
    out['initial'] = await pg.evaluate("()=>[...document.querySelectorAll('#attWaitList .att-row .att-nm')].map(e=>e.textContent.trim())")
    out['fast'] = await pg.evaluate(DRAG_FAST_JS)
    out['rollback'] = await pg.evaluate(DRAG_ROLLBACK_JS)
    return out


async def scene_makself(pg):
    """게임 중인 본인 — 막판 체크됨 → 버튼이 '막판 취소' · 남의 칩은 진행자 아니면 요청하지 않는다."""
    out = {}
    await pg.evaluate("()=>localStorage.setItem('sgg_dc',JSON.stringify({id:'902',name:'태 웅',token:'TOK_TEST_123456789012345678',exp:Date.now()+7200000}))")
    await pg.evaluate(STUB, board(ME_TEAM))
    await pg.evaluate("()=>{dcLoad(); go('attend');}")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    out['state'] = await pg.evaluate("()=>document.getElementById('attState').textContent.trim()")
    out['btn'] = await pg.evaluate("""()=>[...document.querySelectorAll('#attBtns button')].map(b=>({t:b.textContent.trim(),off:b.disabled}))""")
    out['mine'] = await pg.evaluate("""()=>[...document.querySelectorAll('#attTeams .att-chip.me')].map(c=>c.textContent.trim())""")
    await pg.evaluate("""()=>{const b=[...document.querySelectorAll('#attBtns button')].find(x=>x.textContent.indexOf('막판')>=0); b.click();}""")
    await pg.wait_for_timeout(800)
    out['selfReq'] = await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action==='mak').map(r=>r.body)")
    # 남의 칩
    await pg.evaluate("""()=>{const c=[...document.querySelectorAll('#attTeams .att-chip')].find(x=>x.textContent.indexOf('프 싱')>=0); c.click();}""")
    await pg.wait_for_timeout(600)
    out['otherReq'] = await pg.evaluate("()=>window.__attReq.filter(r=>r.body&&r.body.action==='mak').length")
    out['otherToast'] = await pg.evaluate("()=>{const t=document.getElementById('attToast');return t?t.textContent.trim():''}")
    return out


async def scene_realtime(pg):
    """📡 [2026-12-16] 새로고침 없이 실시간 동기화 — 2초마다 ver 만 확인, 바뀔 때만 전체를 받아 자동 반영."""
    out = {}
    await pg.evaluate(STUB, board(None))
    # 보낸 ver 가 현재 ver 와 같으면 unchanged(서버 계약과 같은 모양), 다르면 전체 상태
    await pg.evaluate("""()=>{
      window.__sync={ver:5, board:null};
      window.__sync.board=window.__attResp;
      window.__attSetup((body,url)=>{
        const m=/[?&]ver=(\\d+)/.exec(url||"");
        if(m && String(window.__sync.ver)===m[1]) return {ok:true,unchanged:true,ver:window.__sync.ver};
        return Object.assign({},window.__sync.board,{ver:window.__sync.ver});
      });
    }""")
    await pg.evaluate("()=>go('attend')")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    await pg.wait_for_timeout(300)
    out['waiters0'] = await pg.evaluate("()=>[...document.querySelectorAll('#attWaitList .att-row .att-nm')].map(e=>e.textContent.trim())")
    n0 = await pg.evaluate("()=>window.__attReq.length")
    await pg.wait_for_timeout(2400)
    out['auto_reqs'] = await pg.evaluate("()=>window.__attReq.slice(%d).map(r=>r.url)" % n0)
    out['kpi_still'] = await pg.evaluate(KPI_JS)
    # 봇 상태가 바뀜(ver 6 + 새 대기자) → 2초 안에 새로고침 없이 반영
    nb = board(None); nb['ver'] = 6
    nb['waiters'] = nb['waiters'] + [{"name": "새친구", "uid": "999", "prio": ""}]
    nb['counts'] = dict(nb['counts'], waiters=6)
    await pg.evaluate("(b)=>{ window.__sync.ver=6; window.__sync.board=b; }", nb)
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attWaitList .att-row .att-nm')].some(e=>e.textContent.trim()==='새친구')", timeout=4500)
    out['loaded_new'] = await pg.evaluate("()=>[...document.querySelectorAll('#attWaitList .att-row .att-nm')].map(e=>e.textContent.trim())")
    out['kpi_new'] = await pg.evaluate(KPI_JS)
    # 탭 복귀(visibilitychange) → 2초를 기다리지 않고 즉시 체크
    b2 = dict(nb); b2['ver'] = 7
    b2['waiters'] = nb['waiters'] + [{"name": "복귀친구", "uid": "998", "prio": ""}]
    b2['counts'] = dict(nb['counts'], waiters=7)
    await pg.evaluate("(b)=>{ window.__sync.ver=7; window.__sync.board=b; }", b2)
    n1 = await pg.evaluate("()=>window.__attReq.length")
    await pg.evaluate("()=>document.dispatchEvent(new Event('visibilitychange'))")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attWaitList .att-row .att-nm')].some(e=>e.textContent.trim()==='복귀친구')", timeout=1200)
    out['vis_reqs'] = (await pg.evaluate("()=>window.__attReq.length")) - n1
    out['vis_loaded'] = await pg.evaluate("()=>[...document.querySelectorAll('#attWaitList .att-row .att-nm')].map(e=>e.textContent.trim())")
    # ↻ 수동 새로고침은 ver 없이 전체를 받는다
    n2 = await pg.evaluate("()=>window.__attReq.length")
    await pg.click('#attRf'); await pg.wait_for_timeout(350)
    out['manual_urls'] = await pg.evaluate("()=>window.__attReq.slice(%d).map(r=>r.url)" % n2)
    return out


async def scene_opt(pg):
    """⚡ [2026-12-16] 모든 버튼을 누르는 순간 화면 먼저(낙관적) — 실패하면 롤백 + 빨간 토스트."""
    out = {}
    await pg.evaluate("()=>localStorage.setItem('sgg_dc',JSON.stringify({id:'111',name:'맛동산장인 유미',token:'TOK_TEST_123456789012345678',exp:Date.now()+7200000}))")
    await pg.evaluate(STUB, board(ME))
    await pg.evaluate("()=>{dcLoad(); go('attend');}")
    await pg.wait_for_function("()=>[...document.querySelectorAll('#attKpi .att-kv')].every(e=>e.textContent.trim()!=='–')", timeout=8000)
    await pg.evaluate("""()=>{
      window.__opt={delay:700, resp:null, fail:false, reqs:[], ver:5};
      const prev=window.fetch;
      window.fetch=(u,o)=>{
        const url=String((u&&u.url)||u);
        if(url.indexOf('/attend/action')>=0){
          let body=null; try{ body=JSON.parse(o.body); }catch(e){}
          window.__opt.reqs.push(body);
          const resp = window.__opt.fail ? {ok:false,code:'error'} : (window.__opt.resp || window.__attResp);
          return new Promise(res=>setTimeout(()=>res(new Response(JSON.stringify(resp),{status:200,headers:{'content-type':'application/json'}})), window.__opt.delay));
        }
        if(url.indexOf('/attend/state')>=0){
          window.__attReq.push({url:url, body:null});
          const mm=/[?&]ver=(\\d+)/.exec(url);
          const body=(mm && String(mm[1])===String(window.__opt.ver))
            ? {ok:true,unchanged:true,ver:window.__opt.ver}
            : Object.assign({},window.__opt.cur||window.__attResp,{ver:window.__opt.ver});
          return Promise.resolve(new Response(JSON.stringify(body),{status:200,headers:{'content-type':'application/json'}}));
        }
        return prev(u,o);
      };
    }""")
    # 1) 출석 취소 — 누르는 순간(서버 응답 700ms 전) 미출석으로 바뀐다
    cancel_resp = board(dict(ME, where="none"), counts={"playing": 10, "mak": 2, "callers": 2, "waiters": 4},
                        waiters=[w for w in board(ME)['waiters'] if w['uid'] != '111'], msg="❌ 출석을 취소했어요.", ver=6)
    await pg.evaluate("(b)=>{ window.__opt.resp=b; window.__opt.cur=b; }", cancel_resp)
    await pg.evaluate("""()=>{const b=[...document.querySelectorAll('#attBtns button')].find(x=>x.textContent.indexOf('출석 취소')>=0); b.click();}""")
    await pg.wait_for_timeout(100)
    await pg.evaluate("""()=>{const ta=document.getElementById('attCancelReason'); ta.value='급한 일'; ta.dispatchEvent(new Event('input',{bubbles:true})); document.getElementById('attCancelYes').click();}""")
    out['immCancel'] = await pg.evaluate("""()=>({state:document.getElementById('attState').textContent.trim(),
       waiters:[...document.querySelectorAll('#attWaitList .att-row .att-nm')].map(e=>e.textContent.trim()), busy:ATT.busy})""")
    n0 = await pg.evaluate("()=>window.__attReq.length")
    await pg.evaluate("()=>{ attTick(); }")
    await pg.wait_for_timeout(150)
    out['poll_during'] = (await pg.evaluate("()=>window.__attReq.length")) - n0
    await pg.wait_for_timeout(900)
    out['afterCancel'] = await pg.evaluate("()=>({state:document.getElementById('attState').textContent.trim(), toast:(document.getElementById('attToast')||{}).textContent||'', busy:ATT.busy})")
    # 2) 출석 실패 → 낙관적으로 올라갔던 화면이 원래(미출석)로 롤백 + 빨간 토스트
    await pg.evaluate("()=>{ window.__opt.fail=true; const b=[...document.querySelectorAll('#attBtns button')].find(x=>x.textContent.indexOf('내전 출석')>=0); b.click(); }")
    out['immAttend'] = await pg.evaluate("()=>({state:document.getElementById('attState').textContent.trim(), busy:ATT.busy})")
    await pg.wait_for_timeout(950)
    out['afterFail'] = await pg.evaluate("""()=>({state:document.getElementById('attState').textContent.trim(), toast:(document.getElementById('attToast')||{}).textContent||'',
       busy:ATT.busy, waiters:[...document.querySelectorAll('#attWaitList .att-row .att-nm')].map(e=>e.textContent.trim()), toastErr:!!(document.getElementById('attToast')||{}).className.match(/err/)})""")
    # 3) 출석 성공 → 낙관적 화면 그대로 + 응답의 서버 상태·msg 토스트
    await pg.evaluate("(b)=>{ window.__opt.fail=false; window.__opt.resp=b; window.__opt.cur=b; }", board(ME, msg="✅ 출석 완료 — 대기 명단에 올라갔어요.", ver=7))
    await pg.evaluate("()=>{ const b=[...document.querySelectorAll('#attBtns button')].find(x=>x.textContent.indexOf('내전 출석')>=0); b.click(); }")
    out['immAttend2'] = await pg.evaluate("()=>document.getElementById('attState').textContent.trim()")
    await pg.wait_for_timeout(950)
    out['afterOk'] = await pg.evaluate("()=>({state:document.getElementById('attState').textContent.trim(), toast:(document.getElementById('attToast')||{}).textContent||''})")
    # 4) attApplyAct 순수 함수 — 나머지 버튼 액션도 서버 규칙 그대로 자리에서 바뀐다
    base_host = board(HOST); base_me = board(ME)
    out['pure'] = await pg.evaluate("""(b)=>{
      const H=JSON.parse(JSON.stringify(b.h)), M=JSON.parse(JSON.stringify(b.m)), R={};
      let s=attApplyAct(H,'promote','931',null,null,null);
      R.promote={callers:s.callers.map(x=>x.name), lastNote:(s.callers[s.callers.length-1]||{}).note, waiters:s.waiters.length};
      s=attApplyAct(H,'drop_caller','921',null,null,null); R.drop_caller={callers:s.callers.map(x=>x.name)};
      s=attApplyAct(H,'drop_wait','931',null,null,null); R.drop_wait={waiters:s.waiters.map(x=>x.name)};
      s=attApplyAct(H,'clean_callers',null,null,null,null); R.clean_callers={callers:s.callers.length, c:s.counts.callers};
      s=attApplyAct(H,'clean_waiters',null,null,null,null); R.clean_waiters={waiters:s.waiters.length, c:s.counts.waiters};
      s=attApplyAct(H,'mak','903',null,null,null);
      R.mak={m903:s.teams[0].members[2].mak, c:s.counts.mak};
      s=attApplyAct(H,'auto_promote',null,null,null,null);
      R.auto={callers:s.callers.length};
      const H2=JSON.parse(JSON.stringify(H));
      H2.teams[1].members[0].mak=true; H2.teams[1].members[1].mak=true;
      s=attApplyAct(H2,'auto_promote',null,null,null,null);
      R.auto2={callers:s.callers.length, third:(s.callers[2]||{}).name, note:(s.callers[2]||{}).note};
      s=attApplyAct(M,'cancel',null,null,null,null);
      R.cancel={where:s.me.where, waiters:s.waiters.map(x=>x.name)};
      s=attApplyAct(M,'prio',null,'full',null,null);
      R.prio={first:s.waiters[0].name, pr:s.waiters[0].prio, me:s.me.prio};
      s=attApplyAct(M,'attend',null,null,null,null); R.attend={where:s.me.where, n:s.waiters.length};
      return R;
    }""", {'h': base_host, 'm': base_me})
    return out


async def main():
    tmp = tempfile.mkdtemp(prefix='attend_'); xlsx = os.path.join(tmp, 's.xlsx'); WI.build_xlsx(xlsx)
    src = open(SRC, encoding='utf-8').read()
    print('== 소스')
    ok('{k:"war",label:"내전",tabs:[["home","홈"],["attend","⚔️ 내전출석"]' in src, 'A 내전 구역 홈 바로 뒤에 「⚔️ 내전출석」 탭')
    ok("if(route==='attend'){" in src and 'renderAttend()' in src, 'A go(\'attend\') 라우트가 있다')
    ok('sqVisit(route)' in src[:src.index("if(route==='attend')")], 'A 방문 로그(sqVisit)는 go() 맨 앞에서 그대로 잡힌다')
    ok('ATT_EVERY=2000' in src, 'H 2초 간격 초경량 자동 체크')
    ok('visibilitychange' in src and 'attTick()' in src, 'H 브라우저 탭 복귀 시 즉시 체크')
    ok('attApplyAct' in src and 'attApplyAct(before,action' in src, 'I 모든 버튼 낙관적 업데이트')
    ok('호출자 일괄제거' in src and '대기자 일괄제거' in src and '호출자 정리' not in src and '대기자 정리' not in src,
       'G 버튼 명칭 = 호출자/대기자 일괄제거')
    ok('https://hth3thmujs.apps.bot-hosting.cloud/attend' in src, 'API 주소가 봇 /attend')
    ok('data-att="mention_callers"' in src and 'data-att="auto_promote"' in src and 'data-att="drop_caller"' in src and 'data-att="drop_wait"' in src and 'data-att="promote"' in src and 'data-att="clean_callers"' in src and 'data-att="clean_waiters"' in src,
       'F 진행자 7가지 조작이 화면에 다 있다')
    ok('data-att="post_summary"' in src and '📋 명단정리' in src, 'F 진행자 명단정리(디스코드 전송) 버튼')
    ok('data-drag-zone="callers"' in src and 'data-drag-zone="waiters"' in src and 'class="att-drag"' in src and '.att-list.dropzone' in src,
       'F 드래그 핸들(⋮⋮) · 드롭 영역 하이라이트 스타일')
    ok('ATT.dragging' in src and 'pointerdown' in src and 'dragstart' in src and 'dragover' in src,
       'F PC HTML5 DnD + 터치 포인터 드래그 · 드래그 중 폴링 보류')
    ok('attCancelOpen' in src and 'id="attCancelReason"' in src and 'body.reason=String(reason)' in src,
       'D 출석 취소는 사유를 적는 팝업(모달)을 거친다')
    ok("const BUILD_ID=\"202612161640\"" in src, 'BUILD_ID 갱신')
    ok('디스코드 <b>#내전출석</b> 에도 봇이 <b>롤닉네임#태그</b> 로 한 줄 올려요' in src, '안내: 웹 출석은 #내전출석 에 봇 글로도 올라간다')
    notes = json.load(open(os.path.join(os.path.dirname(HERE), 'data', 'patch_notes.json'), encoding='utf-8'))['notes']
    mine = [n for n in notes[:3] if n['id'] == '2026-12-16-내전출석-버튼-속도-일괄제거-실시간']
    ok(bool(mine) and mine[0]['area'] == 'squad' and mine[0]['date'] == '2026-12-16' and '일괄제거' in mine[0]['title'],
       '패치노트 area:squad 항목이 앞쪽에 있다 %s' % ([n['id'] for n in notes[:3]],))

    for name, vp, slow in (('PC 1440×900', (1440, 900), True), ('폰 360×800', (360, 800), False)):
        res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=vp,
                             after=(lambda p, s=slow: scene_guest(p, s)))
        o, log = res['after'], res['meta']['log']
        print('==', name, '(비로그인)')
        ok('⚔️ 내전출석' in o['tabs'], 'A 내전 탭 줄에 「⚔️ 내전출석」 %s' % o['tabs'])
        ok(o['onTab'].endswith('내전출석') and o['sec'] == '내전', 'A 탭을 누르면 그 탭이 켜진다 %s / %s' % (o['onTab'], o['sec']))
        ok(o['hash'] == '#attend', 'A 주소가 #attend %s' % o['hash'])
        ok(o['kpi'] == ['10명', '2명', '2명', '5명'], 'B KPI = 진행중 10 · 막판 2 · 호출 2 · 대기 5 %s' % o['kpi'])
        ok(len(o['callers']) == 2 and o['callers'][0]['n'] == '하 오' and '📣 호출' in o['callers'][0]['tags'] and o['callers'][0]['note'] == '1팀 막판 충원',
           'B 호출 확정 명단(번호·닉·호출 배지·사유) %s' % (o['callers'][:1],))
        ok([w['n'] for w in o['waiters']] == ['지 한', '신 림', '준 재', '정희수', '맛동산장인 유미'], 'B 대기자 순서 = 서버 순(우선권 순) %s' % [w['n'] for w in o['waiters']])
        ok('💎 풀' in o['waiters'][0]['tags'] and '💠 지각' in o['waiters'][1]['tags'] and not o['waiters'][2]['tags'], 'B 우선권 배지(풀·지각) %s' % [w['tags'] for w in o['waiters'][:3]])
        ok(len(o['teams']) == 2 and o['teams'][0]['name'] == '블루' and o['teams'][1]['name'] == '레드', 'B 진행중 팀 = 블루·레드 %s' % [t['name'] for t in o['teams']])
        ok(o['teams'][0]['sub'] == '5명 · 막판 1명' and sum(1 for c in o['teams'][0]['chips'] if c['mak']) == 1
           and o['teams'][1]['chips'][3]['mak'] and o['teams'][1]['chips'][3]['n'].startswith('🔚'), 'B 팀별 인원·막판 배지 %s %s' % (o['teams'][0]['sub'], [c['n'] for c in o['teams'][1]['chips']]))
        ok(len(o['btns']) == 1 and '디스코드 로그인하고 출석하기' in o['btns'][0], 'C 비로그인 = 로그인 버튼 하나 %s' % o['btns'])
        ok('조회 전용' in o['state'] and '디스코드 로그인' in o['note'], 'C 비로그인 안내 문구 %s / %s' % (o['state'][:30], o['note'][:40]))
        ok(o['acts'] == [], 'C 진행자 버튼은 숨긴다 %s' % o['acts'])
        ok(o['drag'] == {'handles': 0, 'draggable': 0}, 'C 비로그인은 드래그 핸들·드래그 행이 없다 %s' % (o['drag'],))
        ok(len(o['req']) >= 1 and '/attend/state' in o['req'][0]['url'] and 'token=' not in o['req'][0]['url'], 'B 비로그인은 토큰 없이 조회 %s' % o['req'][0]['url'][:80])
        ok('attend' in o['visit'], 'I 방문 로그(/visit)에 attend %s' % o['visit'])
        ok(o['req_manual'] == 1, 'H ↻ 새로고침 = 다시 읽기 %d' % o['req_manual'])
        if slow:
            ok(o['req_auto'] >= 1, 'H 2초 뒤 저절로 다시 체크한다 %d회' % o['req_auto'])
            ok('ver=' in (o.get('auto_url') or ''), 'H 자동 체크는 초경량 ver 쿼리를 보낸다 %s' % (o.get('auto_url') or '')[-50:])
            ok(o['when2'].endswith('갱신'), 'H 갱신 시각 표시 %s' % o['when2'])
            ok(o['req_after_leave'] == 0, 'H 다른 탭으로 가면 폴링이 멈춘다 %d회' % o['req_after_leave'])
        ok(o['ov']['sw'] <= o['ov']['cw'], 'I 가로 넘침 0 %s' % o['ov'])
        ok('이번 세션' in o['sess'] and '출석 17명' in o['sess'], 'B 세션 시작·인원 %s' % o['sess'])
        ok(not log['pageerror'], 'I pageerror 0 %s' % log['pageerror'])
        ok(not [c for c in log['console'] if 'Failed to load resource' not in c], 'I 콘솔 오류 0 %s' % log['console'][:2])
        if slow:
            ok(o.get('deep', [''])[0] == '#attend' and o['deep'][1].endswith('내전출석') and o['deep'][2] is True,
               'A 주소창에 #attend 만 쳐도 대기판이 열린다 %s' % (o.get('deep'),))

    res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=(1200, 900), after=scene_member)
    o, log = res['after'], res['meta']['log']
    print('== 로그인 클랜원(대기 중)')
    ok(o['boot_hash'] == '#attend' and o['onTab'].endswith('내전출석'), 'A 탭을 열면 주소가 #attend %s / %s' % (o['boot_hash'], o['onTab']))
    ok('대기 5순위' in o['state'], 'D 내 상태 = 대기 5순위 %s' % o['state'])
    ok(o['meName'].startswith('맛동산장인 유미'), 'D 내 이름 %s' % o['meName'])
    bm = {b['t']: b['off'] for b in o['btn']}
    ok(bm.get('✅ 내전 출석') is True and bm.get('❌ 출석 취소') is False and bm.get('💎 우선권') is False, 'D 대기 중이면 출석은 잠기고 취소·우선권이 열린다 %s' % bm)
    ok(any('token=TOK_TEST' in u for u in o['req0']), 'D 로그인하면 토큰을 같이 보낸다 %s' % o['req0'][:1])
    ok(o['handles'] == 0, 'D 일반 클랜원은 드래그 핸들이 없다 %s' % o['handles'])
    pr = [b for b in o['prioReq'] if b['action'] == 'prio']
    ok(pr and pr[0]['value'] == 'full' and pr[0]['token'] == 'TOK_TEST_123456789012345678', 'D 우선권 = action prio · value full %s' % pr)
    ok('풀우선권' in o['afterPrio'] and '대기 1순위' in o['afterPrio'], 'D 우선권 결과가 바로 화면에 %s' % o['afterPrio'])
    ok(o['toast'] and '우선권' in o['toast'], 'D 서버 msg 를 토스트로 %s' % o['toast'])
    ok(o['modalOpen'] is True and o['cancelReqBefore'] == 0, 'D 출석 취소를 누르면 즉시 취소하지 않고 사유 팝업을 띄운다 %s %s' % (o['modalOpen'], o['cancelReqBefore']))
    ok('사유' in o['modalErr'] and o['modalStill'] is True and o['cancelReqStill'] == 0, 'D 빈칸으로 확인하면 입력 안내만 하고 닫지 않는다 %s %s %s' % (o['modalErr'], o['modalStill'], o['cancelReqStill']))
    cc = [b for b in o['cancelReq'] if b['action'] == 'cancel']
    ok(cc and cc[0]['token'] == 'TOK_TEST_123456789012345678' and cc[0].get('reason') == '급한 일이 생겨서', 'D 사유를 적고 확인 → action cancel · reason(공백 정리) %s' % cc)
    ok(o['modalClosed'] is True and o['modalClosedByNo'] is True, 'D 확인·닫기 뒤 팝업이 닫힌다 %s %s' % (o['modalClosed'], o['modalClosedByNo']))
    ok('미출석' in o['afterCancel'], 'D 취소하면 미출석으로 %s' % o['afterCancel'])
    ok(not log['pageerror'], 'pageerror 0 %s' % log['pageerror'])

    res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=(1200, 900), after=scene_noprio)
    o = res['after']
    print('== 우선권 자격 없음')
    bm = {b['t']: b['off'] for b in o['btn']}
    ok(bm.get('💎 우선권') is True, 'E can_prio=false 면 우선권 버튼이 흐려진다 %s' % bm)
    ok('우선권 역할' in o['note'], 'E 진행자 대신 쓸 수 있다는 안내 %s' % o['note'][:70])

    res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=(1440, 900), after=scene_host)
    o, log = res['after'], res['meta']['log']
    print('== 진행자')
    ok('진행자' in o['meName'], 'F 진행자 배지 %s' % o['meName'])
    ok(o['acts'] == ['🔔 @멘션', '📋 명단정리', '호출자 일괄제거', '⚡ 막판만큼 호출', '대기자 일괄제거'], 'F 진행자 조작 5개(명단정리·일괄제거 포함) %s' % o['acts'])
    ok(o['drag'] == {'handles': 7, 'draggable': 7}, 'F 진행자 화면의 모든 행(호출 2·대기 5)에 ⋮⋮ 핸들과 draggable %s' % (o['drag'],))
    ok(o['waitRowBtns'] == 2 and o['callRowBtns'] == 1, 'F 대기자 행=호출·제외 / 호출자 행=제외 %d %d' % (o['waitRowBtns'], o['callRowBtns']))
    acts = [(r['a'], r['t']) for r in o['req']]
    ok(('promote', '931') in acts, 'F 대기자 호출 = promote · target 그 사람 %s' % acts[:1])
    ok(('drop_caller', '921') in acts, 'F 호출자 제외 = drop_caller · target %s' % acts[1:2])
    ok('mention_callers' in [a for a, _ in acts] and 'auto_promote' in [a for a, _ in acts] and 'clean_callers' in [a for a, _ in acts] and 'clean_waiters' in [a for a, _ in acts],
       'F @멘션·자동호출·정리 요청 %s' % [a for a, _ in acts])
    ok(o['makReq'] and o['makReq'][0]['target'] == '903', 'G 진행자는 남의 칩도 막판 체크(target=그 사람) %s' % o['makReq'])
    d1 = o['dnd1']
    ok(d1['paused'] is True and d1['polled'] == 0, 'F 드래그 중에는 15초 폴링 렌더를 보류한다 %s' % (d1,))
    ok(d1['zoneOn'] == 2 and d1['marked'] == 1 and d1['over'] == 1, 'F 드래그 중 두 목록 드롭 영역 하이라이트 + 끼워 넣을 자리 표시 %s' % (d1,))
    ok(d1['move'] == {'action': 'move', 'target': '931', 'value': 'waiters', 'index': 2, 'token': 'TOK_TEST_123456789012345678'},
       'F 같은 목록 안 드래그 = move(waiters, index 2) — 지 한을 세 번째로 %s' % (d1['move'],))
    ok(d1['dragging'] is False, 'F 드롭 뒤 드래그 상태 해제')
    d2 = o['dnd2']
    ok(d2['move'] == {'action': 'move', 'target': '931', 'value': 'callers', 'index': 0, 'token': 'TOK_TEST_123456789012345678'},
       'F 대기자 → 호출 확정 드래그 = move(callers, index 0) %s' % (d2['move'],))
    tt = o['touch']
    ok(tt['started'] is True and tt['ghost'] == 1 and tt['dragging'] is False and tt['ghostsLeft'] == 0,
       'F 터치 ⋮⋮ 핸들 드래그: 고스트 따라오기 · 끝나면 정리 %s' % (tt,))
    ok(tt['move'] and tt['move']['action'] == 'move' and tt['move']['value'] == 'waiters' and tt['move']['target'] == '921' and tt['move']['index'] == 1,
       'F 호출 확정 → 대기 명단 터치 드래그 = move(waiters, index 1) %s' % (tt['move'],))
    ok(o['sum']['n'] == 2 and '명단정리' in o['sum']['toast'], 'F 📋 명단정리 → post_summary · 토스트 %s' % (o['sum'],))
    ok(not log['pageerror'], 'pageerror 0 %s' % log['pageerror'])

    res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=(1440, 900), after=scene_dragfast)
    o, log = res['after'], res['meta']['log']
    print('== 드래그 반응속도(낙관적 업데이트)')
    ok(o['initial'] == ['지 한', '신 림', '준 재', '정희수', '맛동산장인 유미'], '드래그 전 대기 순서 %s' % (o['initial'],))
    f = o['fast']
    ok(f['afterFirst'][0] == '맛동산장인 유미' and f['afterFirst'][1:] == f['before'][:4],
       '드롭 즉시(서버 응답 900ms 전) 화면이 먼저 바뀐다 %s' % (f['afterFirst'],))
    ok(f['busy1'] is True and f['polledDuring'] == 0, '전송 중에는 15초 폴링이 화면을 덮지 않는다 %s / %s' % (f['busy1'], f['polledDuring']))
    ok(f['afterSecond'] == ['맛동산장인 유미', '신 림', '지 한', '준 재', '정희수'],
       '연속 드래그도 막히지 않고 그 자리에서 반영 %s' % (f['afterSecond'],))
    ok(f['drained'] is True and len(f['moves']) == 2 and all(m['a'] == 'move' for m in f['moves']),
       '뒤에서 두 번 다 저장된다(큐가 비면 끝) %s' % (f['moves'],))
    ok(f['moves'] and f['moves'][0]['t'] == '111' and f['moves'][0]['v'] == 'waiters' and f['moves'][0]['i'] == 0
       and f['moves'][-1]['t'] == '931' and f['moves'][-1]['v'] == 'waiters' and f['moves'][-1]['i'] == 2,
       '보낸 move 의 target·목록·자리가 맞다 %s' % (f['moves'],))
    r = o['rollback']
    ok(r['afterDrop'] != r['before'] and r['afterFail'] == r['before'],
       '저장이 실패하면 원래 자리로 되돌린다 %s → %s' % (r['afterDrop'], r['afterFail']))
    ok('되돌렸' in r['toast'], '실패 안내(빨간 토스트) %s' % (r['toast'],))
    ok(not log['pageerror'], 'pageerror 0 %s' % log['pageerror'])

    res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=(1200, 900), after=scene_makself)
    o = res['after']
    print('== 게임 중 본인')
    ok('게임 중' in o['state'] and '막판 체크됨' in o['state'], 'G 내 상태 = 게임 중 · 막판 %s' % o['state'])
    bm = {b['t']: b['off'] for b in o['btn']}
    ok(any(k.startswith('🔚 막판 취소') for k in bm) and bm.get('🔚 막판 취소') is False, 'G 막판은 켜져 있으면 「막판 취소」 %s' % bm)
    ok(any(c.startswith('🔚 태 웅') for c in o['mine']), 'G 내 칩에 막판 표시 %s' % o['mine'])
    ok(o['selfReq'] and 'target' not in o['selfReq'][0], 'G 본인 막판 = target 없이 %s' % o['selfReq'])
    ok(o['otherReq'] == 1 and '진행자만' in o['otherToast'], 'G 남의 칩은 진행자 아니면 요청 안 보냄 %d / %s' % (o['otherReq'], o['otherToast']))

    res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=(1200, 900), after=scene_realtime)
    o, log = res['after'], res['meta']['log']
    print('== 실시간 동기화(2초 ver 체크)')
    ok(len(o['auto_reqs']) >= 1 and all('ver=5' in u for u in o['auto_reqs']),
       '2초마다 ver=5 만 확인한다(unchanged 응답) %s' % [u.split('?')[-1] for u in o['auto_reqs'][:2]])
    ok(o['kpi_still'] == ['10명', '2명', '2명', '5명'], 'unchanged 응답에서는 화면을 그대로 둔다 %s' % o['kpi_still'])
    ok('새친구' in o['loaded_new'] and o['kpi_new'][3] == '6명',
       '봇 ver 가 바뀌면 새로고침 없이 최신 명단을 받아 반영 %s / %s' % (o['loaded_new'][-1:], o['kpi_new']))
    ok(o['vis_reqs'] >= 1 and '복귀친구' in o['vis_loaded'],
       '탭 복귀(visibilitychange) → 2초 안 기다리고 즉시 체크 %d / %s' % (o['vis_reqs'], o['vis_loaded'][-1:]))
    ok(o['manual_urls'] and any('ver=' not in u for u in o['manual_urls']),
       '↻ 수동 새로고침은 ver 없이 전체를 다시 읽는다 %s' % [u.split('?')[-1] for u in o['manual_urls']])
    ok(not log['pageerror'], 'pageerror 0 %s' % log['pageerror'])

    res = await R.replay(SRC, xlsx=xlsx, now=WI.NOW, cats=('rift',), shots=False, quiet=True, viewport=(1200, 900), after=scene_opt)
    o, log = res['after'], res['meta']['log']
    print('== 모든 버튼 낙관적 업데이트(누르자마자 반영·실패 시 롤백)')
    ok('미출석' in o['immCancel']['state'] and '맛동산장인 유미' not in o['immCancel']['waiters'] and bool(o['immCancel']['busy']),
       '출석 취소: 응답 700ms 전에 이미 미출석·대기에서 빠짐 %s %s %s' % (o['immCancel']['state'], o['immCancel']['waiters'], o['immCancel']['busy']))
    ok(o['poll_during'] == 0, '전송 중에는 2초 폴링이 화면을 덮지 않는다 %s' % o['poll_during'])
    ok('미출석' in o['afterCancel']['state'] and not o['afterCancel']['busy'],
       '응답이 오면 서버 상태로 자리잡고 잠금이 풀린다 %s' % o['afterCancel'])
    ok('대기' in o['immAttend']['state'] and bool(o['immAttend']['busy']),
       '내전 출석: 누르자마자 대기 명단에 올라간다 %s' % o['immAttend'])
    ok('미출석' in o['afterFail']['state'] and '맛동산장인 유미' not in o['afterFail']['waiters']
       and o['afterFail']['toastErr'] is True and not o['afterFail']['busy'],
       '실패하면 롤백 + 빨간 에러 토스트 %s' % o['afterFail'])
    ok('대기' in o['immAttend2'], '다시 출석 누르자마자 대기로 바뀐다 %s' % o['immAttend2'])
    ok('출석' in o['afterOk']['toast'], '성공하면 서버 msg 토스트 %s' % o['afterOk'])
    p = o['pure']
    ok(p['promote'] == {'callers': ['하 오', '동 동', '지 한'], 'lastNote': '수동 호출', 'waiters': 4},
       '호출(promote): 대기에서 빠지고 호출 확정 맨 뒤로 %s' % (p['promote'],))
    ok(p['drop_caller'] == {'callers': ['동 동']}, '호출 제외(drop_caller) 즉시 반영 %s' % (p['drop_caller'],))
    ok('지 한' not in p['drop_wait']['waiters'] and len(p['drop_wait']['waiters']) == 4,
       '대기 제외(drop_wait) 즉시 반영 %s' % (p['drop_wait'],))
    ok(p['clean_callers'] == {'callers': 0, 'c': 0} and p['clean_waiters'] == {'waiters': 0, 'c': 0},
       '호출자·대기자 일괄제거 즉시 반영 %s %s' % (p['clean_callers'], p['clean_waiters']))
    ok(p['mak'] == {'m903': True, 'c': 3}, '막판 체크 즉시 반영 %s' % (p['mak'],))
    ok(p['auto2'] == {'callers': 4, 'third': '지 한', 'note': '막판 자동 충원'},
       '막판만큼 호출(auto_promote) 즉시 반영 %s' % (p['auto2'],))
    ok(p['cancel'] == {'where': 'none', 'waiters': ['지 한', '신 림', '준 재', '정희수']},
       '취소 즉시 내 상태·대기 명단 반영 %s' % (p['cancel'],))
    ok(p['prio'] == {'first': '맛동산장인 유미', 'pr': 'full', 'me': 'full'},
       '우선권 즉시 맨 앞으로 %s' % (p['prio'],))
    ok(not log['pageerror'], 'pageerror 0 %s' % log['pageerror'])

    print()
    print(('전부 통과' if not fails else '실패 %d건' % len(fails)))
    for f in fails: print('  -', f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
