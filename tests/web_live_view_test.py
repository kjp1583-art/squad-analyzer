# -*- coding: utf-8 -*-
"""🖥 세컨드 모니터 라이브 뷰 3패널 UI 시험 — desktop/web_ui/live_view.html (live_snapshot v1)

메모리 없이 `python3 tests/web_live_view_test.py` 로 돈다(Playwright + 로컬 http 서버).
  A. 정적 점검 — 공개 API(window.LIVE_VIEW.applySnapshot), 외부 데이터 요청 0(fetch/XHR/WebSocket/외부 스크립트 0),
     UI 이모지 0, 개인정보 패턴 0, 스펠 9종 자산 9개 존재, 챔피언 한글명 표 == assets/champs.json 역매핑.
  B. 520×940 · 420×640 — ?demo=1 진행 중 스냅샷: 콘솔 오류 0 · 가로/세로 넘침 0(스크롤 없음) · 세 패널 모두 화면 안 ·
     매치 보드(상태·시계·CS/분·챔프·KDA·CS·레벨·아이템 7칸·클랜 tier/nemesisLabel) · 수동 타이머 9종 표 ·
     오브젝트 4카드·다음 오브젝트 요약 · 텍스트 잘림 0.
  C. 대기 중(?demo=waiting · 스냅샷 없음) · validGame=false 숨김 · 다시 복귀.
  D. 수동 타이머 동작 — 탭 시작/리셋, 진영 전환, 초 수정 → localStorage 기억(새로고침 후 유지), 궁 쿨 입력값 기억,
     궁 입력 없이 탭하면 시작 안 함, 게임 종료/새 게임 시 초기화, 스냅샷 manualTimers 이어받기.
"""
import asyncio, functools, http.server, json, os, re, socketserver, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
WEBUI = os.path.join(REPO, "desktop", "web_ui")
HTML = os.path.join(WEBUI, "live_view.html")

fails = []


def ok(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


# ── A. 정적 점검 ─────────────────────────────────────────────
def static_checks():
    print("[A] 정적 점검")
    with open(HTML, encoding="utf-8") as f:
        src = f.read()
    ok(os.path.getsize(HTML) > 20000, "live_view.html 존재 (%d bytes)" % os.path.getsize(HTML))
    ok("window.LIVE_VIEW" in src and "applySnapshot: applySnapshot" in src, "공개 API window.LIVE_VIEW.applySnapshot 노출")
    ok("demoSnapshot" in src and "demo('" not in src, "?demo=1 미리보기 스냅샷 내장")
    # 외부 데이터 요청 금지 — 2999 밖에서 데이터를 가져오지 않는다
    ok(not re.search(r"\bfetch\s*\(|XMLHttpRequest|WebSocket|EventSource|navigator\.sendBeacon", src), "fetch/XHR/WebSocket/EventSource 0건")
    ok(not re.search(r"<script[^>]+src\s*=", src, re.I), "외부 스크립트 태그 0건")
    ok(not re.search(r"<link[^>]+href\s*=\s*[\"']https?:", src, re.I), "외부 스타일시트 0건")
    ext = set(re.findall(r"https?://[A-Za-z0-9.\-]+", src))
    ok(ext <= {"https://ddragon.leagueoflegends.com", "https://127.0.0.1"}, "외부 URL 은 Data Dragon 정적 이미지 폴백·문서 주석뿐 %s" % sorted(ext))
    ok("puuid" not in re.sub(r"puuid:\s*''", "", src), "puuid 값을 읽거나 표시하지 않음")
    # UI 이모지 0 (기존 웹 시험 규칙)
    emoji = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")
    hit = emoji.findall(src)
    ok(not hit, "UI 이모지 0건 %s" % (hit[:3],))
    # 개인정보 패턴 0
    ok(not re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", src), "이메일 0건")
    ok(not re.search(r"01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}", src), "휴대폰 번호 0건")
    # 스펠 9종 자산
    spells = ["SummonerFlash", "SummonerTeleport", "SummonerDot", "SummonerExhaust", "SummonerHeal",
              "SummonerBarrier", "SummonerBoost", "SummonerHaste", "SummonerSmite"]
    missing = [s for s in spells if not os.path.isfile(os.path.join(WEBUI, "assets", "live", s + ".png"))]
    ok(not missing, "소환사 주문 9종 아이콘 자산 존재(assets/live) 누락 %s" % missing)
    ok(len([n for n in os.listdir(os.path.join(WEBUI, "assets", "live", "items"))]) >= 10 if os.path.isdir(os.path.join(WEBUI, "assets", "live", "items")) else False,
       "샘플 아이템 아이콘 로컬 자산 존재")
    # CHAMP_KO == assets/champs.json 역매핑
    with open(os.path.join(WEBUI, "assets", "champs.json"), encoding="utf-8") as f:
        cmap = json.load(f)["map"]
    rev = {}
    for ko, en in cmap.items():
        if en not in rev or ((" " in ko and " " not in rev[en])):
            rev[en] = ko
    m = re.search(r"var CHAMP_KO = (\{.*?\});", src)
    js = json.loads(m.group(1)) if m else {}
    ok(js == rev, "CHAMP_KO 표가 assets/champs.json 역매핑과 같음 (%d종)" % len(rev))
    # 화이트리스트 밖 스냅샷 키를 쓰지 않는다 — 표시에 쓰는 스냅샷 키만
    ok(all(k in src for k in ["validGame", "objectTimers", "manualTimers", "csPerMin", "nemesisLabel"]), "live_snapshot v1 키 사용 확인")


# ── 하네스 ────────────────────────────────────────────────────
class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_server():
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=WEBUI))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


async def open_page(browser, port, w, h):
    pg = await browser.new_page(viewport={"width": w, "height": h})
    errs = []
    pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    return pg, errs


async def until(pg, js, timeout=2500):
    """js 식이 참이 될 때까지 폴링."""
    waited = 0
    while waited < timeout:
        if await pg.evaluate(js):
            return True
        await pg.wait_for_timeout(100)
        waited += 100
    return False


def snaps(pg):
    return pg.evaluate("() => window.LIVE_VIEW.getState()")


# ── B. 레이아웃·렌더 ──────────────────────────────────────────
async def layout_checks(browser, port, w, h):
    print("[B] %d×%d ?demo=1 진행 중" % (w, h))
    pg, errs = await open_page(browser, port, w, h)
    await pg.goto("http://127.0.0.1:%d/live_view.html?demo=1" % port)
    ok(await until(pg, "() => window.LIVE_VIEW && window.LIVE_VIEW.getState().status === '진행 중'"), "applySnapshot 적용·진행 중 상태")
    await pg.wait_for_timeout(350)

    m = await pg.evaluate("""() => {
      const r = document.documentElement;
      const box = (id) => { const b = document.getElementById(id).getBoundingClientRect();
        return {top: Math.round(b.top), bottom: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
      const vis = (el) => { const b = el.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
      const clip = [];
      document.querySelectorAll('.sp-nm,.obj-nm,.obj-st,.clan .tier,.clan .nemesis').forEach((el) => {
        if (el.textContent && el.scrollWidth > el.clientWidth + 1) clip.push(el.className + ':' + el.textContent.trim());
      });
      const tiles = [...document.querySelectorAll('.sp')].map((t) => t.querySelector('.sp-nm').textContent);
      const itemImgs = [...document.querySelectorAll('#meItems img, #oppItems img')].map((i) => i.naturalWidth > 0);
      return {
        sw: r.scrollWidth, sh: r.scrollHeight, iw: innerWidth, ih: innerHeight,
        panels: {match: box('panelMatch'), timers: box('panelTimers'), objects: box('panelObjects')},
        status: document.getElementById('statusText').textContent,
        statusLive: document.getElementById('statusBadge').classList.contains('is-live'),
        clock: document.getElementById('gameClock').textContent,
        cspm: document.getElementById('csPerMin').textContent,
        meName: document.getElementById('meName').textContent, oppName: document.getElementById('oppName').textContent,
        meLv: document.getElementById('meLevel').textContent, oppLv: document.getElementById('oppLevel').textContent,
        mePos: document.getElementById('mePos').textContent, oppPos: document.getElementById('oppPos').textContent,
        meKda: ['meK','meD','meA'].map((i) => document.getElementById(i).textContent).join('/'),
        oppKda: ['oppK','oppD','oppA'].map((i) => document.getElementById(i).textContent).join('/'),
        meCs: document.getElementById('meCs').textContent, oppCs: document.getElementById('oppCs').textContent,
        tier: document.getElementById('clanTier').textContent, nemesis: document.getElementById('nemesisLabel').textContent,
        meItems: document.querySelectorAll('#meItems .it').length, oppItems: document.querySelectorAll('#oppItems .it').length,
        meItemImgs: itemImgs.slice(0, 6).every(Boolean) && itemImgs.slice(7, 13).every(Boolean),
        meSpellIcons: document.querySelectorAll('#meSpells img').length, oppSpellIcons: document.querySelectorAll('#oppSpells img').length,
        tiles: tiles,
        objCards: document.querySelectorAll('.obj').length,
        objText: [...document.querySelectorAll('.obj')].map((c) => [c.dataset.key, c.querySelector('.obj-time').textContent, c.querySelector('.obj-st').textContent]),
        next: document.getElementById('nextObj').textContent,
        sm: ['smCs','smLv','smK','smD'].map((i) => document.getElementById(i).textContent),
        clip: clip,
        visPanels: ['panelMatch','panelTimers','panelObjects'].every((id) => vis(document.getElementById(id))),
        tilesVisible: [...document.querySelectorAll('.sp')].every((t) => vis(t)),
      };
    }""")
    ok(not errs, "콘솔 오류 0 %s" % (errs[:2],))
    ok(m["sw"] <= m["iw"] and m["sh"] <= m["ih"], "가로·세로 넘침 0(스크롤 없음) %s" % ((m["sw"], m["sh"], m["iw"], m["ih"]),))
    ok(m["visPanels"] and m["tilesVisible"], "세 패널·9타일 모두 표시")
    for name, b in m["panels"].items():
        ok(b["top"] >= 0 and b["bottom"] <= h and b["w"] > 200, "패널 %s 화면 안 %s" % (name, b))
    ok(m["panels"]["match"]["bottom"] <= m["panels"]["timers"]["top"] and m["panels"]["timers"]["bottom"] <= m["panels"]["objects"]["top"], "패널 세로 스택 순서(매치 → 타이머 → 오브젝트)")
    ok(m["status"] == "진행 중" and m["statusLive"], "상태 배지 '진행 중'")
    ok(re.match(r"^12:2\d$", m["clock"]) is not None, "게임 시계 12:2x %s" % m["clock"])
    ok(m["cspm"] == "7.4", "CS/분 7.4")
    ok(m["meName"] == "아리" and m["oppName"] == "제드", "내/상대 챔피언 한글명 %s vs %s" % (m["meName"], m["oppName"]))
    ok(m["meLv"] == "Lv 11" and m["oppLv"] == "Lv 10", "레벨 %s / %s" % (m["meLv"], m["oppLv"]))
    ok(m["mePos"] == "미드" and m["oppPos"] == "미드", "포지션 미드")
    ok(m["meKda"] == "4/1/3" and m["oppKda"] == "2/2/1", "KDA %s vs %s" % (m["meKda"], m["oppKda"]))
    ok(m["meCs"] == "92" and m["oppCs"] == "84", "CS %s vs %s" % (m["meCs"], m["oppCs"]))
    ok(m["tier"] == "내부티어 A+" and m["nemesis"] == "인간상성 · 3승 1패", "클랜 tier/nemesisLabel %s / %s" % (m["tier"], m["nemesis"]))
    ok(m["meItems"] == 7 and m["oppItems"] == 7 and m["meItemImgs"], "아이템 7칸·로컬 아이콘 로드")
    ok(m["meSpellIcons"] == 2 and m["oppSpellIcons"] == 2, "장착 소환사 주문 아이콘 2+2")
    ok(m["tiles"] == ["점멸", "순간이동", "점화", "탈진", "회복", "방어막", "정화", "유체화", "강타"], "주문 9종 기본 쿨표 순서 %s" % (m["tiles"],))
    ok(m["objCards"] == 4, "오브젝트 카드 4개")
    objs = {k: (t, s) for k, t, s in m["objText"]}
    ok(re.match(r"^2:\d\d$", objs["dragon"][0]) and objs["dragon"][1] == "생성 대기", "드래곤 카운트다운 %s" % (objs["dragon"],))
    ok(objs["voidgrubs"][0] == "0:00" and objs["voidgrubs"][1] == "종료", "공허유충 종료 표시 %s" % (objs["voidgrubs"],))
    ok(re.match(r"^2:\d\d$", objs["herald"][0]), "전령 카운트다운 %s" % (objs["herald"],))
    ok(re.match(r"^7:\d\d$", objs["baron"][0]), "바론 카운트다운 %s" % (objs["baron"],))
    ok("드래곤" in m["next"] and re.search(r"2:\d\d", m["next"]) is not None, "다음 오브젝트 요약 %s" % m["next"].strip())
    ok(m["sm"][:3] == ["+8", "+1", "+2"] and m["sm"][3] == "1 / 2", "요약 격차 %s" % (m["sm"],))
    ok(not m["clip"], "텍스트 잘림 0 %s" % (m["clip"][:3],))
    await pg.close()


# ── C. 대기 중 · 숨김 ─────────────────────────────────────────
async def state_checks(browser, port):
    print("[C] 대기 중 · validGame=false 숨김 · 복귀")
    pg, errs = await open_page(browser, port, 520, 940)
    await pg.goto("http://127.0.0.1:%d/live_view.html" % port)
    await pg.wait_for_timeout(250)
    st = await pg.evaluate("""() => ({status: document.getElementById('statusText').textContent,
      wait: document.getElementById('statusBadge').classList.contains('is-wait'),
      clock: document.getElementById('gameClock').textContent, cspm: document.getElementById('csPerMin').textContent,
      me: document.getElementById('meName').textContent, tier: document.getElementById('clanTier').textContent,
      obj: document.querySelector('[data-testid="obj-remaining-dragon"]').textContent, next: document.getElementById('nextObj').textContent.trim(),
      hidden: document.getElementById('lvRoot').hidden})""")
    ok(st["status"] == "대기 중" and st["wait"] and not st["hidden"], "첫 화면 = 대기 중 배지")
    ok(st["clock"] == "00:00" and st["cspm"] == "0.0" and st["me"] == "—" and st["tier"] == "미등록", "빈 스냅샷 자리표시자 %s" % (st,))
    ok(st["obj"] == "—" and "대기 중" in st["next"], "오브젝트·요약 대기 표시 %s" % (st["obj"],))

    # ?demo=waiting
    await pg.goto("http://127.0.0.1:%d/live_view.html?demo=waiting" % port)
    await pg.wait_for_timeout(250)
    w = await pg.evaluate("""() => ({status: document.getElementById('statusText').textContent,
      wait: document.getElementById('statusBadge').classList.contains('is-wait'),
      clock: document.getElementById('gameClock').textContent, me: document.getElementById('meName').textContent,
      next: document.getElementById('nextObj').textContent.trim()})""")
    ok(w["status"] == "대기 중" and w["wait"] and w["clock"] == "00:00" and w["me"] == "—", "?demo=waiting 대기 중 렌더 %s" % (w,))
    ok("대기 중" in w["next"] and "다음" not in w["next"], "대기 중 요약 문구 %s" % w["next"])

    # validGame=false 숨김
    hid = await pg.evaluate("""() => { window.LIVE_VIEW.applySnapshot({ ok: true, validGame: false, status: '진행 중', gameTime: 300,
        me: { championId: 103, championName: 'Ahri', position: 'MIDDLE', level: 5, cs: 20, kills: 0, deaths: 1, assists: 0, items: [], spellKeys: ['SummonerFlash'] },
        opponent: { puuid: 'x', riotId: 'x', championId: 238, championName: 'Zed', level: 5, cs: 20, kills: 1, deaths: 0, assists: 0, items: [], spellKeys: ['SummonerFlash'], clan: null },
        csPerMin: 4.0, objectTimers: [], manualTimers: [] });
      return { hidden: document.getElementById('lvRoot').hidden, dataValid: document.documentElement.dataset.valid, valid: window.LIVE_VIEW.getState().valid }; }""")
    ok(hid["hidden"] and hid["dataValid"] == "false" and hid["valid"] is False, "validGame=false → 화면 숨김 %s" % (hid,))
    back = await pg.evaluate("""() => { window.LIVE_VIEW.demo(1);
      return { hidden: document.getElementById('lvRoot').hidden, dataValid: document.documentElement.dataset.valid,
               status: document.getElementById('statusText').textContent, me: document.getElementById('meName').textContent }; }""")
    ok(not back["hidden"] and back["dataValid"] == "true" and back["status"] == "진행 중" and back["me"] == "아리", "다음 스냅샷(진행 중)으로 복귀 %s" % (back,))
    # ?demo=hidden
    await pg.goto("http://127.0.0.1:%d/live_view.html?demo=hidden" % port)
    await pg.wait_for_timeout(200)
    ok(await pg.evaluate("() => document.getElementById('lvRoot').hidden === true"), "?demo=hidden → 숨김")
    ok(not errs, "콘솔 오류 0 %s" % (errs[:2],))
    await pg.close()


# ── D. 수동 타이머 ───────────────────────────────────────────
async def timer_checks(browser, port):
    print("[D] 수동 타이머 동작 · localStorage 기억")
    pg, errs = await open_page(browser, port, 520, 940)
    await pg.goto("http://127.0.0.1:%d/live_view.html?demo=1" % port)
    await pg.evaluate("() => localStorage.clear()")
    await pg.reload()
    await pg.wait_for_timeout(350)

    # 기본 대상 = 상대
    ok(await pg.evaluate("() => document.getElementById('sideSeg').querySelector('button.on').dataset.side") == "opp", "기본 타이머 대상 = 상대")
    ok(await pg.evaluate("() => document.querySelector('.sp[data-key=SummonerFlash]').classList.contains('eq-opp') && document.querySelector('.sp[data-key=SummonerFlash]').classList.contains('eq-me')"), "점멸 = 내·상대 모두 장착 표시")
    ok(await pg.evaluate("() => document.querySelector('.sp[data-key=SummonerDot]').classList.contains('eq-me') && !document.querySelector('.sp[data-key=SummonerDot]').classList.contains('eq-opp')"), "점화 = 나만 장착 표시")

    # 점멸 탭 시작(상대) → 300초 카운트다운
    await pg.click('[data-testid="spell-SummonerFlash"]')
    await pg.wait_for_timeout(150)
    s = await snaps(pg)
    t = s["timers"].get("spell:opp:SummonerFlash")
    ok(t is not None and 298 <= t["remaining"] <= 300 and t["duration"] == 300, "탭 시작 → 상대 점멸 300초 %s" % (t,))
    cd1 = await pg.evaluate("() => document.querySelector('.sp[data-key=SummonerFlash] .sp-cd').textContent")
    ok(re.match(r"^[45]:\d\d$", cd1) is not None and await pg.evaluate("() => document.querySelector('.sp[data-key=SummonerFlash]').classList.contains('is-run')"), "타일 카운트다운 표시 %s" % cd1)
    await pg.wait_for_timeout(1300)
    s2 = await snaps(pg)
    cd2 = await pg.evaluate("() => document.querySelector('.sp[data-key=SummonerFlash] .sp-cd').textContent")
    ok(s2["timers"]["spell:opp:SummonerFlash"]["remaining"] < t["remaining"] and cd2 != cd1, "1초 뒤 남은 초 감소 %s → %s" % (cd1, cd2))

    # 진영 전환(나) → 타일은 상대 타이머 미니표시, 나도 점멸 시작
    await pg.click('[data-testid="side-me"]')
    await pg.wait_for_timeout(150)
    mini = await pg.evaluate("() => document.querySelector('.sp[data-key=SummonerFlash] .sp-other').textContent")
    ok("상대" in mini, "다른 진영 타이머 미니 표시 %s" % mini)
    await pg.click('[data-testid="spell-SummonerFlash"]')
    await pg.wait_for_timeout(120)
    s3 = await snaps(pg)
    ok("spell:me:SummonerFlash" in s3["timers"] and "spell:opp:SummonerFlash" in s3["timers"], "진영별 타이머 따로 동작")

    # 다시 탭 = 리셋
    await pg.click('[data-testid="spell-SummonerFlash"]')
    await pg.wait_for_timeout(120)
    s4 = await snaps(pg)
    ok("spell:me:SummonerFlash" not in s4["timers"] and not await pg.evaluate("() => document.querySelector('.sp[data-key=SummonerFlash]').classList.contains('is-run')"), "다시 탭 → 리셋")
    await pg.click('[data-testid="side-opp"]')
    await pg.click('[data-testid="spell-SummonerFlash"]')  # 상대 것도 리셋
    await pg.wait_for_timeout(100)
    ok(len((await snaps(pg))["timers"]) == 0, "상대 타이머도 리셋 → 0건")

    # 초 수정 → 로컬 저장 + 다음 클릭부터 우선
    inp = '[data-testid="spell-cd-SummonerFlash"]'
    await pg.fill(inp, "240")
    await pg.dispatch_event(inp, "change")
    await pg.wait_for_timeout(100)
    ok((await snaps(pg))["spellCd"].get("SummonerFlash") == 240, "점멸 쿨 수정 240 저장")
    await pg.click('[data-testid="spell-SummonerFlash"]')
    await pg.wait_for_timeout(120)
    t2 = (await snaps(pg))["timers"].get("spell:opp:SummonerFlash")
    ok(t2 is not None and t2["duration"] == 240 and 238 <= t2["remaining"] <= 240, "수정한 240초로 시작 %s" % (t2,))
    # 실행 중 길이 수정 → 남은 시간도 바뀐다
    await pg.fill(inp, "60")
    await pg.dispatch_event(inp, "change")
    await pg.wait_for_timeout(150)
    t3 = (await snaps(pg))["timers"]["spell:opp:SummonerFlash"]
    ok(t3["duration"] == 60 and t3["remaining"] <= 60, "실행 중 타이머 길이 수정 반영 %s" % (t3,))
    await pg.click('[data-testid="spell-SummonerFlash"]')  # 리셋

    # 궁극기 — 입력 없이 탭하면 시작 안 함
    await pg.click("#ultTapOpp")
    await pg.wait_for_timeout(120)
    ok(len((await snaps(pg))["timers"]) == 0, "궁 쿨 입력 없이 탭 → 시작 안 함")
    await pg.fill('[data-testid="ult-cd-opp"]', "100")
    await pg.dispatch_event('[data-testid="ult-cd-opp"]', "change")
    await pg.click("#ultTapOpp")
    await pg.wait_for_timeout(150)
    ut = (await snaps(pg))["timers"].get("ult:opp:238")
    ok(ut is not None and ut["duration"] == 100 and 98 <= ut["remaining"] <= 100, "상대 궁(제드) 100초 시작 %s" % (ut,))
    utx = await pg.evaluate("() => document.getElementById('ultTimeOpp').textContent")
    ok(re.match(r"^1:[34]\d$", utx) is not None, "궁 카운트다운 표시 %s" % utx)
    await pg.click("#ultTapOpp")
    await pg.wait_for_timeout(100)
    ok("ult:opp:238" not in (await snaps(pg))["timers"], "궁 다시 탭 → 리셋")

    # 새로고침 후에도 수정값·궁 입력값 기억(localStorage)
    await pg.reload()
    await pg.wait_for_timeout(400)
    v = await pg.evaluate("""() => ({flash: document.querySelector('[data-testid="spell-cd-SummonerFlash"]').value,
      ult: document.getElementById('ultCdOpp').value, st: window.LIVE_VIEW.getState()})""")
    ok(v["flash"] == "60" and v["ult"] == "100", "새로고침 후 점멸 쿨 60(마지막 수정값)·제드 궁 100 기억 %s" % ((v["flash"], v["ult"]),))
    ok(v["st"]["spellCd"].get("SummonerFlash") == 60 and v["st"]["ultCd"].get("238") == 100, "getState 에 저장값 반영")
    await pg.click('[data-testid="spell-SummonerFlash"]')
    await pg.wait_for_timeout(120)
    ok((await snaps(pg))["timers"]["spell:opp:SummonerFlash"]["duration"] == 60, "저장된 60초로 시작")

    # 게임 종료(대기 중) → 타이머 초기화
    await pg.evaluate("() => window.LIVE_VIEW.demo('waiting')")
    await pg.wait_for_timeout(100)
    ok(len((await snaps(pg))["timers"]) == 0, "대기 중 전환 → 수동 타이머 초기화")

    # 새 게임(챔프 변경) → 타이머 초기화
    await pg.evaluate("() => window.LIVE_VIEW.demo(1)")
    await pg.wait_for_timeout(150)
    await pg.click('[data-testid="spell-SummonerFlash"]')
    await pg.wait_for_timeout(100)
    ok(len((await snaps(pg))["timers"]) == 1, "새 판 시작 후 타이머 1건")
    await pg.evaluate("""() => window.LIVE_VIEW.applySnapshot({ ok: true, validGame: true, status: '진행 중', gameTime: 5,
        me: { championId: 13, championName: 'Ryze', position: 'MIDDLE', level: 1, cs: 0, kills: 0, deaths: 0, assists: 0, items: [], spellKeys: ['SummonerFlash','SummonerTeleport'] },
        opponent: { puuid: '', riotId: '', championId: 238, championName: 'Zed', level: 1, cs: 0, kills: 0, deaths: 0, assists: 0, items: [], spellKeys: ['SummonerFlash'], clan: null },
        csPerMin: 0, objectTimers: [], manualTimers: [] })""")
    await pg.wait_for_timeout(100)
    ok(len((await snaps(pg))["timers"]) == 0, "챔프 변경(새 게임) → 수동 타이머 초기화")

    # 스냅샷 manualTimers 이어받기 (로컬에 없는 id)
    await pg.evaluate("""() => window.LIVE_VIEW.applySnapshot({ ok: true, validGame: true, status: '진행 중', gameTime: 30,
        me: { championId: 13, championName: 'Ryze', position: 'MIDDLE', level: 2, cs: 5, kills: 0, deaths: 0, assists: 0, items: [], spellKeys: ['SummonerFlash','SummonerTeleport'] },
        opponent: { puuid: '', riotId: '', championId: 238, championName: 'Zed', level: 2, cs: 4, kills: 0, deaths: 0, assists: 0, items: [], spellKeys: ['SummonerFlash'], clan: null },
        csPerMin: 0, objectTimers: [],
        manualTimers: [{ id: 'spell:opp:SummonerFlash', opponentIndex: 0, kind: 'spell', key: 'SummonerFlash', duration: 300, startedAt: 0, remaining: 120 }] })""")
    await pg.wait_for_timeout(120)
    mt = (await snaps(pg))["timers"].get("spell:opp:SummonerFlash")
    ok(mt is not None and 118 <= mt["remaining"] <= 120, "스냅샷 manualTimers 이어받기 %s" % (mt,))

    # 420×640 에서도 탭 동작
    await pg.set_viewport_size({"width": 420, "height": 640})
    await pg.wait_for_timeout(150)
    await pg.click('[data-testid="spell-SummonerTeleport"]')
    await pg.wait_for_timeout(120)
    ok((await snaps(pg))["timers"].get("spell:opp:SummonerTeleport") is not None, "420×640 에서도 타이머 탭 동작")
    ok(not errs, "콘솔 오류 0 %s" % (errs[:2],))
    await pg.close()


async def main():
    static_checks()
    from playwright.async_api import async_playwright
    srv, port = start_server()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            await layout_checks(browser, port, 520, 940)
            await layout_checks(browser, port, 420, 640)
            await state_checks(browser, port)
            await timer_checks(browser, port)
            await browser.close()
    finally:
        srv.shutdown()
    print("\n" + ("ALL PASS" if not fails else "FAIL %d건\n - %s" % (len(fails), "\n - ".join(fails))))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    asyncio.run(main())
