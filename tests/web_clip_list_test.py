# -*- coding: utf-8 -*-
"""📂 클랜영상 목록 시험 — `python3 tests/web_clip_list_test.py`
2026-11-29 사장님 「웹 메인 클랜영상에 영상신청 채널 최신 단 1개만 볼 수 있는 게 별로다,
                   영상목록을 띄우고 오래된 영상도 선택해서 볼 수 있게 해 줘」

  L1 봇 /clip/list 로 받은 목록 — 홈 큰 카드는 최신, 아래 「📂 지난 영상」 은 나머지(3개 + 전체 보기)
  L2 「전체 보기」 를 누르면 지난 영상 전부, 다시 누르면 접힌다
  L3 지난 영상 줄을 누르면 같은 팝업에서 그 영상이 재생되고, 그 영상 댓글을 /clip/comments 로 받는다
  L4 팝업 안 목록에서 다른 영상을 고르면 재생기가 그 영상으로 바뀌고(앞 영상은 정지·src 정리) 댓글도 바뀐다
  L5 그 상태에서 단 댓글은 고른 영상 id 로 간다 · 목록 댓글 수도 같이 오른다
  L6 닫으면 홈 카드 댓글 수는 최신 영상 것 그대로
  L7 2분 갱신으로 목록이 새로 와도 팝업 재생기는 그대로(목록만 다시 그린다)
  L8 봇이 아직 /clip/list 를 모르면(404) 예전 /clip/latest 한 건으로 그린다 — 목록 칸 없음
  L9 폰(360) 가로 넘침 0 · 콘솔 오류 0
  실제 봇·디스코드 CDN 은 부르지 않는다(봇 주소는 가짜 응답, 그 밖 외부 요청은 막는다).
"""
import asyncio, json, os, sys, threading, http.server, socketserver
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CHROME = os.environ.get("PW_CHROME") or next((p for p in [
    "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome",
    "/opt/pw-browsers/chromium-1194/chrome-linux/chrome",
    "/opt/pw-browsers/chromium/chrome-linux/chrome"] if os.path.exists(p)), None)
BOT = "https://hth3thmujs.apps.bot-hosting.cloud/clip"

fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)

def clip(i, n=0):
    return {"id": str(1575175253603254000 + i), "url": "https://cdn.discordapp.com/attachments/1/2/v%d.mp4?ex=1" % i,
            "filename": "v%d.mp4" % i, "caption": "영상%d" % i, "author": "올린이%d" % i,
            "created_at": "2026-11-%02dT10:00:00+00:00" % (20 + i % 9), "n": n}

CLIPS = [clip(9, 0), clip(8, 2), clip(7, 0), clip(6, 1), clip(5, 0), clip(4, 0)]
CMTS = {CLIPS[1]["id"]: [{"author": "옛팬", "text": "이거 레전드", "ts": 1795735464}, {"author": "둘째", "text": "ㅋㅋ", "ts": 1795735470}],
        CLIPS[3]["id"]: [{"author": "셋째", "text": "다시 봐도 웃김", "ts": 1795735480}]}

def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=REPO, **k)
        def log_message(self, *a): pass
    class S(socketserver.ThreadingTCPServer):
        allow_reuse_address = True; daemon_threads = True
    s = S(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]

ROWS = r"""(sel)=>[...document.querySelectorAll(sel+' .clp-row')].map(b=>({id:b.getAttribute('data-clpick'),t:b.querySelector('.clp-t').textContent,n:b.querySelector('.clp-n').textContent,on:b.classList.contains('on')}))"""

async def main():
    from playwright.async_api import async_playwright
    srv, port = serve(); base = "http://127.0.0.1:%d" % port
    state = {"list": True, "calls": [], "posts": []}
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]) if CHROME else await pw.chromium.launch(args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": 360, "height": 800}, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        errs, msgs = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: msgs.append(m.text) if m.type == "error" else None)

        async def route(r):
            u = r.request.url
            if u.startswith(base): return await r.continue_()
            if u.startswith(BOT):
                p = urlparse(u); state["calls"].append(p.path + ("?" + p.query if p.query else ""))
                hd = {"Access-Control-Allow-Origin": "*"}
                if p.path.endswith("/list"):
                    if not state["list"]: return await r.fulfill(status=404, headers=hd, body='{"ok":false,"code":"not_found"}')
                    return await r.fulfill(status=200, headers=hd, content_type="application/json",
                                           body=json.dumps({"ok": True, "clips": CLIPS, "reason": "ok"}))
                if p.path.endswith("/comments"):
                    cid = (parse_qs(p.query).get("id") or [""])[0]
                    return await r.fulfill(status=200, headers=hd, content_type="application/json",
                                           body=json.dumps({"ok": True, "clip_id": cid, "comments": CMTS.get(cid, [])}))
                if p.path.endswith("/latest"):
                    return await r.fulfill(status=200, headers=hd, content_type="application/json",
                                           body=json.dumps({"ok": True, "clip": CLIPS[0], "comments": [{"author": "a", "text": "최신 댓글", "ts": 1}]}))
                if p.path.endswith("/comment") and r.request.method == "POST":
                    b = json.loads(r.request.post_data or "{}"); state["posts"].append(b)
                    lst = CMTS.setdefault(b["clip_id"], []) + []
                    lst.append({"author": b["author"], "text": b["text"], "ts": 1795735999}); CMTS[b["clip_id"]] = lst
                    return await r.fulfill(status=200, headers=hd, content_type="application/json", body=json.dumps({"ok": True, "comments": lst}))
                if r.request.method == "OPTIONS":
                    return await r.fulfill(status=204, headers=dict(hd, **{"Access-Control-Allow-Headers": "Content-Type", "Access-Control-Allow-Methods": "GET,POST"}))
            return await r.abort()
        await pg.route("**/*", route)
        await pg.goto(base + "/index.html", wait_until="domcontentloaded")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("""()=>{ if(!document.getElementById('ytHomePane')) document.body.insertAdjacentHTML('beforeend','<div class="wrap" style="padding:0 12px"><div id="ytHomePane"></div></div>');
          CLIP_HOME.at=0; CLIP_HOME.busy=false; clipLoad(true); }""")
        await pg.wait_for_function("()=>document.getElementById('clCard')&&document.getElementById('clHomeList')", timeout=20000)
        await pg.wait_for_timeout(300)
        errs.clear(); msgs.clear()

        # L1
        h = await pg.evaluate("()=>({cid:document.getElementById('clCard').getAttribute('data-cid'),cnt:document.getElementById('clCardCmt').textContent,hd:document.querySelector('#clHomeList .clp-hd').textContent,more:(document.querySelector('#clHomeList .clp-more')||{}).textContent||''})")
        rows = await pg.evaluate(ROWS, "#clHomeList")
        ok(h["cid"] == CLIPS[0]["id"], "L1 홈 큰 카드는 최신 영상 %s" % h["cid"])
        ok("지난 영상" in h["hd"] and "5" in h["hd"], "L1 「지난 영상 5」 머리 %r" % h["hd"])
        ok([r["id"] for r in rows] == [c["id"] for c in CLIPS[1:4]], "L1 지난 영상 3개(최신 다음부터) %s" % [r["t"] for r in rows])
        ok(rows[0]["n"] == "2" and rows[2]["n"] == "1", "L1 줄마다 댓글 수 %s" % [r["n"] for r in rows])
        ok("전체 5개" in h["more"], "L1 「전체 5개 보기」 단추 %r" % h["more"])
        ok(await pg.evaluate("()=>document.querySelectorAll('video').length") == 0, "L1 목록을 그려도 홈에 <video> 0개")

        # L2
        await pg.click("#clHomeList .clp-more")
        rows = await pg.evaluate(ROWS, "#clHomeList")
        ok(len(rows) == 5 and rows[-1]["id"] == CLIPS[-1]["id"], "L2 펼치면 지난 영상 전부 %d" % len(rows))
        await pg.click("#clHomeList .clp-more")
        ok(len(await pg.evaluate(ROWS, "#clHomeList")) == 3, "L2 다시 누르면 접힌다")

        # L3
        state["calls"].clear()
        await pg.click('#clHomeList [data-clpick="%s"]' % CLIPS[1]["id"])
        await pg.wait_for_function("()=>document.querySelectorAll('#clCmtList .cl-row').length===2", timeout=5000)
        m = await pg.evaluate("()=>{const v=document.getElementById('clVideo');return {src:v&&v.getAttribute('src'),cid:v&&v.dataset.cid,ttl:document.getElementById('clTtl').textContent,cnt:document.getElementById('clCmtCnt').textContent}}")
        pl = await pg.evaluate(ROWS, "#clPlList")
        ok(m["cid"] == CLIPS[1]["id"] and m["src"] == CLIPS[1]["url"], "L3 고른 지난 영상이 팝업에서 재생 %s" % m["cid"])
        ok(m["ttl"] == "영상8" and m["cnt"] == "2", "L3 제목·댓글 수 %s" % m)
        ok(any(c.startswith("/clip/comments?id=" + CLIPS[1]["id"]) for c in state["calls"]), "L3 그 영상 댓글을 /clip/comments 로 받는다 %s" % state["calls"])
        ok(len(pl) == 6 and [r["on"] for r in pl] == [False, True, False, False, False, False], "L3 팝업 목록 6개 · 지금 영상 표시")

        # L4
        await pg.evaluate("()=>{const v=document.getElementById('clVideo'); window.__old=v; window.__p=0; v.pause=()=>{window.__p=1;};}")
        await pg.click('#clPlList [data-clpick="%s"]' % CLIPS[3]["id"])
        await pg.wait_for_function("()=>document.querySelectorAll('#clCmtList .cl-row').length===1", timeout=5000)
        m = await pg.evaluate("()=>{const v=document.getElementById('clVideo');return {cid:v.dataset.cid,src:v.getAttribute('src'),oldGone:!window.__old.isConnected,oldSrc:window.__old.hasAttribute('src'),paused:window.__p,ttl:document.getElementById('clTtl').textContent,tx:document.querySelector('#clCmtList .cl-row-tx').textContent,open:CLIP_MODAL.open}}")
        ok(m["cid"] == CLIPS[3]["id"] and m["src"] == CLIPS[3]["url"] and m["open"], "L4 팝업 안에서 다른 영상으로 넘어간다 %s" % m["cid"])
        ok(m["oldGone"] and not m["oldSrc"] and m["paused"] == 1, "L4 앞 영상은 정지·src 정리 %s" % m)
        ok(m["ttl"] == "영상6" and m["tx"] == "다시 봐도 웃김", "L4 제목·댓글도 그 영상 것 %s" % m)
        ok([r["on"] for r in await pg.evaluate(ROWS, "#clPlList")].index(True) == 3, "L4 목록 표시도 옮겨 간다")
        # 댓글 0개 영상 — 요청 없이 빈 목록
        state["calls"].clear()
        await pg.click('#clPlList [data-clpick="%s"]' % CLIPS[2]["id"])
        await pg.wait_for_timeout(300)
        e = await pg.evaluate("()=>({tx:document.getElementById('clCmtList').textContent,cnt:document.getElementById('clCmtCnt').textContent})")
        ok("아직 댓글이 없어요" in e["tx"] and e["cnt"] == "0" and not any("/comments" in c for c in state["calls"]),
           "L4 댓글 0개 영상은 부르지 않고 빈 칸 %s %s" % (e, state["calls"]))
        await pg.click('#clPlList [data-clpick="%s"]' % CLIPS[3]["id"])
        await pg.wait_for_function("()=>document.querySelectorAll('#clCmtList .cl-row').length===1", timeout=5000)

        # L5
        await pg.fill("#clNick", "시험꾼"); await pg.fill("#clText", "옛 영상에 댓글")
        await pg.click(".cl-send")
        await pg.wait_for_function("()=>document.querySelectorAll('#clCmtList .cl-row').length===2", timeout=5000)
        p = state["posts"][-1] if state["posts"] else {}
        rown = await pg.evaluate("(id)=>document.querySelector('#clPlList [data-clpick=\"'+id+'\"] .clp-n').textContent", CLIPS[3]["id"])
        ok(p.get("clip_id") == CLIPS[3]["id"] and p.get("text") == "옛 영상에 댓글", "L5 댓글은 고른 영상 id 로 %s" % p)
        ok(await pg.evaluate("()=>document.getElementById('clCmtCnt').textContent") == "2" and rown == "2", "L5 댓글 수(팝업·목록) 2 %s" % rown)

        # L7 — 갱신 와도 재생기 그대로
        await pg.evaluate("()=>{window.__v=document.getElementById('clVideo'); CLIP_HOME.at=0; clipLoad(true);}")
        await pg.wait_for_timeout(800)
        g = await pg.evaluate("()=>({same:window.__v===document.getElementById('clVideo'),open:CLIP_MODAL.open,cid:document.getElementById('clVideo').dataset.cid,rows:document.querySelectorAll('#clPlList .clp-row').length,cnt:document.getElementById('clCmtCnt').textContent})")
        ok(g["same"] and g["open"] and g["cid"] == CLIPS[3]["id"] and g["rows"] == 6 and g["cnt"] == "2", "L7 목록이 새로 와도 재생기·댓글 그대로 %s" % g)

        # L6
        await pg.click(".clm-x")
        await pg.wait_for_timeout(300)
        c = await pg.evaluate("()=>({open:CLIP_MODAL.open,cur:CLIP_HOME.cur,cnt:document.getElementById('clCardCmt').textContent,vids:document.querySelectorAll('video').length})")
        ok(not c["open"] and c["cur"] is None and c["cnt"] == "0" and c["vids"] == 0, "L6 닫으면 홈 카드 댓글 수는 최신 영상 것(0) %s" % c)
        await pg.click("#clCard")
        await pg.wait_for_timeout(300)
        o = await pg.evaluate("()=>({cid:document.getElementById('clVideo').dataset.cid,on:[...document.querySelectorAll('#clPlList .clp-row')].findIndex(b=>b.classList.contains('on')),tx:document.getElementById('clCmtList').textContent})")
        ok(o["cid"] == CLIPS[0]["id"] and o["on"] == 0 and "아직 댓글이 없어요" in o["tx"], "L6 큰 카드는 최신 영상을 연다 %s" % o)
        await pg.click(".clm-x")

        # L9
        ov = await pg.evaluate("()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})")
        ok(ov["sw"] <= ov["cw"] + 1, "L9 가로 넘침 0 %s" % ov)
        await pg.click("#clHomeList .clp-more")
        rw = await pg.evaluate("()=>Math.max(...[...document.querySelectorAll('#clHomeList .clp-row')].map(b=>b.scrollWidth-b.clientWidth))")
        ok(rw <= 1, "L9 목록 줄이 넘치지 않는다(긴 제목은 말줄임) %s" % rw)
        ok(not errs, "L9 콘솔 오류 0 %s" % errs[:2])
        net = [x for x in msgs if "Failed to load resource" not in x]
        ok(not net, "L9 콘솔 error 0 %s" % net[:2])

        # L8 — 예전 봇
        state["list"] = False
        await pg.evaluate("()=>{CLIP_HOME.list=[];CLIP_HOME.clip=null;CLIP_HOME.cmtFor=null;CLIP_HOME.comments=[];CLIP_HOME.at=0;clipLoad(true);}")
        await pg.wait_for_function("()=>CLIP_HOME.clip&&!CLIP_HOME.busy", timeout=5000)
        f = await pg.evaluate("()=>({cid:document.getElementById('clCard').getAttribute('data-cid'),list:!!document.getElementById('clHomeList'),cnt:document.getElementById('clCardCmt').textContent,ok:CLIP_HOME.listOk})")
        ok(f["cid"] == CLIPS[0]["id"] and not f["list"] and f["cnt"] == "1" and f["ok"] is False, "L8 /clip/list 가 없으면 /clip/latest 한 건 %s" % f)
        await pg.click("#clCard"); await pg.wait_for_timeout(200)
        ok(await pg.evaluate("()=>!document.getElementById('clPlList')&&document.querySelectorAll('#clCmtList .cl-row').length===1"), "L8 팝업에 목록 없이 댓글만")

        await ctx.close(); await br.close()
    srv.shutdown()
    print("\n전부 통과" if not fails else "\n실패 %d건" % len(fails))
    sys.exit(1 if fails else 0)

asyncio.run(main())
