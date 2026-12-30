# -*- coding: utf-8 -*-
"""🎮 밴픽 시뮬레이터(banpick.html) 시험 — `python3 tests/web_banpick_test.py`

  A 첫 화면 — DDragon 챔피언 173명 · 패치 칩 · UI 이모지 0 · 3열(블루·가운데·레드) 배치 · 1280 가로 넘침 0
  B 타이머 — 로드하면 30초부터 줄어든다 · 일시정지하면 멈춘다 · 리셋하면 0:30 · 끄고 켜기
  C 20턴 순서 — 1차 밴 B-R-B-R-B-R · 1차 픽 B-R-R-B-B-R · 2차 밴 R-B-R-B · 2차 픽 R-B-B-R
                + 현재 턴 슬롯 하이라이트 · 완료 시 결과 카드(요약·세트 기록) · 결과 텍스트 이모지 0
  D 되돌리기·초기화 — 되돌리면 마지막 픽이 빠지고 결과 카드가 닫힌다 · 초기화는 현재 세트를 비운다
  E 하드 피어리스 Bo3 — 세트 승리 기록 → 다음 세트에서 이전 세트 픽 10명 잠금(회색·재선택 불가) · 밴은 초기화
                        · 2세트 뒤 20명 잠금 · 2승이면 시리즈 종료
  F 공유 링크 — 해시에 상태를 압축해 담고, 그 주소를 새로 열면 모드·팀·스코어·세트·픽·잠금이 그대로 복원된다
  G 자유 배치 — 타이머 숨김 · 빈 칸을 고르고 챔피언을 클릭해 배치 · 채운 칸을 누르면 비워진다
  H 검색·라인 필터 — '아트'·초성 'ㅇㅌㄹㅅ' 로 아트록스 · 정글 필터 49명
  I DDragon 폴백 — 외부 요청을 막아도 내장 목록으로 173명 동작(콘솔 오류 0)
  J 모바일 390 — 첫 화면·진행 중·완료 모두 가로 넘침 0
  K 시네마틱 컷인 — BAN(흑백 스플래시·BANNED 스탬프·1.3~1.6초 자동 닫힘·클릭 즉시 닫힘) · PICK(풀컬러·팀 색 테두리)
                · 연출 ON/OFF 토글(localStorage) · prefers-reduced-motion · 효과음 UI·Web Audio 제거(기본 무음) · 오디오 참조는 내장 BGM 2곡뿐
  L HUD — 턴 표시줄 캡션·강조색 · 20턴 타임라인(썸네일·현재 칸) · // SELECTED 프리뷰·확정 버튼 · 밴 없음(건너뛰기·해시 보존)
  M 방 만들기(로비) — 규칙·Bo1/3/5·타이머 → 바로 시작 · #room 주소
  N 레이아웃 — 1280×800 · 1600×900 한 화면 · 390 컷인/로비 가로 넘침 0 · 이모지 0 · 콘솔 오류 0 · BGM 바 화면 안
  O BGM 플레이어 — 상단 HUD 내장(이전·재생/일시정지·다음·곡명·볼륨·음소거·인라인 SVG·이모지 0) · 기본 준비 상태
                · 재생/트랙/볼륨 localStorage 저장 · 곡 끝 → 다음 곡 루프 · PICK 2 진입 시 재생 중이면 Final Lock 자동 전환
                · 일시정지 상태면 방해 금지 · 새로고침 복원
  P 3인 중계석 — HUD '중계' 토글(인라인 SVG·이모지 0·sqgg_bp_cast 저장) · manifest 79개(범용 60·시그니처 6·마무리 13)
                · open/ban1/pick1/ban2/pick2/last/noban/urgent/fearless/done 상황 매칭 · 같은 멘트 연속 중복 0
                · 시그니처 콜(파도+르블랑·노을+아리·바람+리신/징크스) 우선 재생 · BGM 자동 덕킹 35% → 종료 후 원복
                · 효과음 교체 슬롯(HEAD 200 → mp3 재생 / 미설정·404 → 무음 폴백, 기본 요청 0건) · 1280·1600·390 레이아웃
  Q 기본값 ON — 저장값 없음 첫 접속에서 중계 ON·BGM ON · 명시적 "0" 저장 시 OFF 유지
                · 자동재생 차단(NotAllowedError) 시 토글 UI ON 유지 + 첫 pointerdown/keydown 제스처에서 unlock·재생
  R LCK 3단 마무리 중계 — done → Step1 캐스터 질문(ari) → Step2 해설자 조합 분석(hee/gyeoul) → Step3 세트 개시(ari)
                · 블루/레드 10픽 역할군·구도 태그 점수화(poke/engage/scale/early/teamfight/balance) · Step1 해설자 호명 = Step2 화자
                · 세트 번호별 close_start_s1~s5 · BGM 덕킹 35% → 복귀 · 실제 mp3 요청·재생
"""
import json
import os
import re
import sys
import threading
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGE = "/banpick.html"
TURN_SEC = 30

EXPECT_SEQ = [
    "blue:ban:0", "red:ban:0", "blue:ban:1", "red:ban:1", "blue:ban:2", "red:ban:2",
    "blue:pick:0", "red:pick:0", "red:pick:1", "blue:pick:1", "blue:pick:2", "red:pick:2",
    "red:ban:3", "blue:ban:3", "red:ban:4", "blue:ban:4",
    "red:pick:3", "blue:pick:3", "blue:pick:4", "red:pick:4",
]
EMO_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u2300-\u23FF\u2190-\u21FF\u2139]")

STATE_JS = """() => {
  const tiles = [...document.querySelectorAll('#champGrid .champ')];
  return {
    locked: tiles.filter(t => t.classList.contains('locked')).map(t => t.dataset.champ),
    used: tiles.filter(t => t.classList.contains('used')).map(t => t.dataset.champ),
    avail: tiles.filter(t => !t.classList.contains('locked') && !t.classList.contains('used') && !t.classList.contains('hide')).map(t => t.dataset.champ),
    active: [...document.querySelectorAll('.slot.active')].map(s => s.dataset.side + ':' + s.dataset.type + ':' + s.dataset.idx),
    phase: document.querySelector('#phaseLabel').textContent.trim(),
    turn: document.querySelector('#turnLabel').textContent.trim(),
    now: document.querySelector('#turnNow').textContent.trim(),
    resultHidden: document.querySelector('#resultCard').hidden,
    text: document.querySelector('#resultText').textContent,
    score: [document.querySelector('#blueScore').textContent, document.querySelector('#redScore').textContent],
    lockNote: document.querySelector('#blueLockNote').textContent,
    bansFilled: document.querySelectorAll('.slot.ban.filled').length,
    picksFilled: document.querySelectorAll('.slot.pick.filled').length,
    timerTxt: document.querySelector('#timerTxt').textContent,
    timerBoxHidden: document.querySelector('#timerBox').hidden,
  };
}"""

EMO_JS = """() => {
  const re = /[\\u{1F000}-\\u{1FAFF}\\u{2300}-\\u{23FF}\\u{2600}-\\u{27BF}\\u{2B00}-\\u{2BFF}\\u{FE0F}\\u{200D}\\u{2139}\\u{2190}-\\u{21FF}]/gu;
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; while (n = w.nextNode()) { if (n.parentElement && /SCRIPT|STYLE/.test(n.parentElement.tagName)) continue; const m = (n.nodeValue || '').match(re); if (m) out.push(n.nodeValue.trim().slice(0, 20)); }
  const t = (document.title || '').match(re); if (t) out.push('TITLE:' + document.title);
  return out;
}"""

fails = []
SHOT_DIR = os.environ.get("BANPICK_SHOT_DIR", "")


def shot(pg, name):
    if not SHOT_DIR:
        return
    try:
        os.makedirs(SHOT_DIR, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print("  (shot failed: %s)" % e)


def ok(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_head(self):
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d+)-(\d*)", rng)
            path = self.translate_path(self.path)
            if m and os.path.isfile(path):
                size = os.path.getsize(path)
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
                end = min(end, size - 1)
                if start <= end:
                    f = open(path, "rb")
                    f.seek(start)
                    self.send_response(206)
                    self.send_header("Content-Type", self.guess_type(path))
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
                    self.send_header("Content-Length", str(end - start + 1))
                    self.end_headers()
                    self._range = (start, end)
                    return f
        return super().send_head()

    def copyfile(self, src, dst):
        rng = getattr(self, "_range", None)
        if rng:
            start, end = rng
            dst.write(src.read(end - start + 1))
            del self._range
            return
        super().copyfile(src, dst)


def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def ddragon_reachable():
    try:
        req = urllib.request.Request("https://ddragon.leagueoflegends.com/api/versions.json")
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def open_page(ctx, url):
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e))[:200])
    pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
    pg.wait_for_timeout(400)
    return pg, errs


def click_champ(pg, cid):
    pg.eval_on_selector('#champGrid .champ[data-champ="%s"]' % cid, "el => el.click()")


def state(pg):
    return pg.evaluate(STATE_JS)


def play_set(pg, n=20):
    seq = []
    for _ in range(n):
        st = state(pg)
        seq.append(st["active"][0] if st["active"] else None)
        click_champ(pg, st["avail"][0])
        pg.wait_for_timeout(15)
    return seq


def cast_state(pg):
    return pg.evaluate("""() => { const c = BANPICK.cast; const a = BANPICK.bgm.audio(); return {
      on: c.enabled(), loaded: c.loaded(), count: c.count(), sig: c.sigCount(), pools: c.poolCounts(),
      playing: c.playing(), cur: c.current(), id: c.currentId(), last: c.lastId(), queue: c.queue(), duck: c.duck(),
      armed: c.armed(), blocked: c.blocked(),
      bgmV: a ? a.volume : null,
      flags: BANPICK.sfx.flags(), custom: [BANPICK.sfx.custom('ban'), BANPICK.sfx.custom('pick')],
      lastCustom: BANPICK.sfx.lastCustom(),
      pressed: document.querySelector('#castBtn').getAttribute('aria-pressed'),
      speaking: document.querySelector('#castBtn').classList.contains('speaking'),
      ls: localStorage.getItem('sqgg_bp_cast'),
    }; }""")


def cast_wait(pg, pred_js, timeout=3000):
    t0 = time.time()
    while time.time() - t0 < timeout / 1000.0:
        if pg.evaluate(pred_js):
            return True
        pg.wait_for_timeout(50)
    return False


def cast_finish(pg, wait_ms=480):
    """현재 해설 클립을 끝쪽으로 보내 ended 를 발생시킨다 (Range 지원 로컬 서버 전용)."""
    t0 = time.time()
    while time.time() - t0 < 2.0:
        st = pg.evaluate("() => { const c = BANPICK.cast, a = c.audio(); return { p: c.playing(), d: (a && isFinite(a.duration)) ? a.duration : null }; }")
        if st["d"]:
            pg.evaluate("() => { const a = BANPICK.cast.audio(); a.currentTime = Math.max(0, a.duration - 0.12); }")
            break
        if not st["p"]:
            return
        pg.wait_for_timeout(40)
    pg.wait_for_timeout(wait_ms)


def cast_place(pg, cid):
    pg.eval_on_selector('#champGrid .champ[data-champ="%s"]' % cid, "el => el.click()")
    pg.wait_for_timeout(180)
    pg.evaluate("() => window.BANPICK.cutin.close()")


def no_overflow(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def main():
    srv, base = serve()
    url = base + PAGE
    net = ddragon_reachable()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox"])
            ctx = b.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])

            # ── A 첫 화면 ─────────────────────────────────────────────
            print("[A] 첫 화면")
            pg, errs = open_page(ctx, url)
            pg.wait_for_timeout(1600 if net else 600)
            a = pg.evaluate("""() => ({
              n: document.querySelectorAll('#champGrid .champ').length,
              patch: document.querySelector('#patchChip').textContent,
              boHidden: document.querySelector('#boWrap').hidden,
              soHidden: document.querySelector('#startOverBtn').hidden,
              bw: document.querySelector('#bluePanel').getBoundingClientRect().width,
              cw: document.querySelector('.center').getBoundingClientRect().width,
              rw: document.querySelector('#redPanel').getBoundingClientRect().width,
              cols: getComputedStyle(document.querySelector('#board')).gridTemplateColumns,
              blueR: document.querySelector('#bluePanel').getBoundingClientRect().right,
              cL: document.querySelector('.center').getBoundingClientRect().left,
              cR: document.querySelector('.center').getBoundingClientRect().right,
              redL: document.querySelector('#redPanel').getBoundingClientRect().left,
              h: document.documentElement.scrollHeight,
              imgOk: [...document.querySelectorAll('#champGrid .champ img')].slice(0, 30).filter(i => i.naturalWidth > 0).length,
            })""")
            ok(a["n"] == 173, "챔피언 173명이 그리드에 뜬다 (%d)" % a["n"])
            ok(re.match(r"^패치 \d+\.\d+\.\d+$", a["patch"]) is not None, "패치 칩: %s" % a["patch"])
            ok(a["boHidden"] and a["soHidden"], "일반 모드 첫 화면에는 시리즈 선택·시리즈 초기화가 숨는다")
            ok(abs(a["bw"] - 236) < 1 and abs(a["rw"] - 236) < 1 and a["cw"] > 500, "1280 3열: 블루 %.0f · 가운데 %.0f · 레드 %.0f" % (a["bw"], a["cw"], a["rw"]))
            ok(a["blueR"] <= a["cL"] and a["cR"] <= a["redL"], "블루 → 챔피언 그리드 → 레드 순서로 나란히")
            ok(no_overflow(pg), "1280 가로 넘침 0")
            ok(a["h"] <= 920, "1280×900 한 화면에 들어온다 (높이 %d)" % a["h"])
            if net:
                ok(a["imgOk"] >= 25, "챔피언 초상화가 실제로 로드된다 (%d/30)" % a["imgOk"])
            emo = pg.evaluate(EMO_JS)
            ok(len(emo) == 0, "화면 글자·제목에 UI 이모지 0 %s" % (emo[:3] or ""))
            ok(len(errs) == 0, "첫 화면 콘솔 오류 0 %s" % errs[:2])

            # ── B 타이머 ──────────────────────────────────────────────
            print("[B] 30초 타이머")
            t0 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            pg.wait_for_timeout(1300)
            t1 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(t0 != t1, "타이머가 줄어든다 (%s → %s)" % (t0, t1))
            pg.click("#pauseBtn")
            pg.wait_for_timeout(150)
            tp = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            pg.wait_for_timeout(1100)
            tp2 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(tp == tp2, "일시정지하면 멈춘다 (%s)" % tp)
            pg.click("#pauseBtn")
            pg.wait_for_timeout(1100)
            tr = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(tr != tp, "재개하면 다시 줄어든다 (%s → %s)" % (tp, tr))
            pg.click("#timerResetBtn")
            pg.wait_for_timeout(120)
            tr2 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(tr2 in ("0:30", "0:29"), "리셋하면 0:30 으로 돌아간다 (%s)" % tr2)
            pg.click("#timerBtn")
            pg.wait_for_timeout(150)
            off = pg.evaluate("() => ({c: document.querySelector('#timerBtn').getAttribute('aria-checked'), t: document.querySelector('#timerTxt').textContent})")
            pg.wait_for_timeout(1100)
            off2 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(off["c"] == "false" and off["t"] == off2 and off2 == "0:30", "타이머를 끄면 0:30 에서 멈춘다")
            pg.click("#timerBtn")
            pg.wait_for_timeout(150)

            # ── C 20턴 순서 · 결과 ────────────────────────────────────
            print("[C] 20턴 순서와 결과")
            seq = play_set(pg)
            ok(seq == EXPECT_SEQ, "20턴 순서가 대회식 순서와 같다 (1차 밴 B-R-B-R-B-R / 1차 픽 B-R-R-B-B-R / 2차 밴 R-B-R-B / 2차 픽 R-B-B-R)")
            st = state(pg)
            ok(st["picksFilled"] == 10 and st["bansFilled"] == 10, "픽 10 · 밴 10 이 모두 채워진다")
            ok(st["active"] == [] and st["now"] == "드래프트 완료" and st["turn"] == "20 / 20", "완료되면 턴 하이라이트가 사라지고 '드래프트 완료'")
            ok(not st["resultHidden"], "완료되면 결과 카드가 뜬다")
            ok("밴픽 결과" in st["text"] and "밴:" in st["text"] and "픽:" in st["text"], "결과 텍스트에 밴·픽 요약이 담긴다")
            ok(EMO_RE.search(st["text"]) is None, "결과 텍스트에 이모지 0")
            # 턴 하이라이트가 그 턴에만 붙는지 (부분 진행 상태에서 확인)
            pg.click("#undoBtn")
            st2 = state(pg)
            ok(st2["active"] == ["red:pick:4"], "되돌리면 그 턴 슬롯(레드 픽 5)이 다시 하이라이트된다")
            click_champ(pg, seq[-1][1] if seq[-1][1] in st2["avail"] else st2["avail"][0])
            pg.wait_for_timeout(80)
            ok(not state(pg)["resultHidden"], "다시 채우면 결과 카드가 돌아온다")

            # ── D 되돌리기 · 초기화 ───────────────────────────────────
            print("[D] 되돌리기 · 초기화")
            pg.click("#undoBtn")
            pg.wait_for_timeout(80)
            st = state(pg)
            ok(st["picksFilled"] == 9 and st["resultHidden"] and st["turn"] == "20 / 20", "되돌리기: 마지막 픽이 빠지고 결과 카드가 닫힌다")
            pg.click("#resetBtn")
            pg.wait_for_timeout(120)
            st = state(pg)
            ok(st["picksFilled"] == 0 and st["bansFilled"] == 0 and st["turn"] == "1 / 20" and st["phase"] == "1차 밴", "초기화: 현재 세트의 픽·밴이 비고 1턴으로 돌아간다")
            ok(pg.is_disabled("#undoBtn"), "초기화 뒤에는 되돌리기가 없다")

            # ── E 하드 피어리스 Bo3 ───────────────────────────────────
            print("[E] 하드 피어리스 Bo3")
            pg.click('#modeSeg .segbtn[data-mode="fearless"]')
            pg.wait_for_timeout(150)
            pg.click('#boSeg .segbtn[data-bo="3"]')
            pg.wait_for_timeout(150)
            ok(no_overflow(pg), "시리즈 모드(피어리스 Bo3)에서도 1280 헤더 가로 넘침 0")
            ok(pg.evaluate("() => !document.querySelector('#boWrap').hidden && document.querySelector('#setChip').textContent.trim() === '세트 1 / 3'"), "하드 피어리스 Bo3 — 세트 표시 '세트 1 / 3'")
            pg.fill("#blueName", "T1")
            pg.press("#blueName", "Tab")
            pg.fill("#redName", "GEN")
            pg.press("#redName", "Tab")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => document.querySelector('#turnNow').textContent").find("T1") >= 0, "팀 이름을 바꾸면 턴 표시에도 반영된다")
            play_set(pg, 20)
            pg.wait_for_timeout(100)
            st = state(pg)
            ok(not st["resultHidden"] and not pg.is_hidden("#resWinner"), "1세트 완료 — 세트 승리 선택 버튼이 뜬다")
            ok(pg.is_disabled("#nextSetBtn") or pg.is_hidden("#nextSetBtn"), "승리 팀을 고르기 전에는 다음 세트 버튼이 잠겨 있다")
            pg.click("#winBlueBtn")
            pg.wait_for_timeout(120)
            st = state(pg)
            ok(st["score"] == ["1", "0"], "블루 승리 → 스코어 1 : 0")
            ok("세트 1" in pg.evaluate("() => document.querySelector('#resSets').textContent"), "세트 기록에 '세트 1' 이 남는다")
            s1 = pg.evaluate("() => { const st = BANPICK.state().sets[0]; return {picks: [...st.picks.blue, ...st.picks.red], bans: [...st.bans.blue, ...st.bans.red]}; }")
            pg.click("#nextSetBtn")
            pg.wait_for_timeout(200)
            st = state(pg)
            ok(len(st["locked"]) == 10, "다음 세트 시작 — 이전 세트에서 픽된 10명이 잠긴다 (%d)" % len(st["locked"]))
            ok(st["bansFilled"] == 0 and st["picksFilled"] == 0, "새 세트의 밴·픽은 비어 있다 (밴은 세트마다 초기화)")
            ok(st["phase"] == "1차 밴" and st["turn"] == "1 / 20", "새 세트는 1차 밴 1턴부터 시작한다")
            ok("10명 잠금" in st["lockNote"], "팀 패널에 '이전 세트 픽 10명 잠금' 안내")
            ok(set(st["locked"]) == set(s1["picks"]) and not (set(st["locked"]) & set(s1["bans"])), "잠금 = 1세트 픽 10명 · 1세트 밴은 잠기지 않는다 (밴 초기화)")
            locked_id = st["locked"][0]
            click_champ(pg, locked_id)
            pg.wait_for_timeout(100)
            st2 = state(pg)
            ok(st2["picksFilled"] == 0 and st2["bansFilled"] == 0, "잠긴 챔피언은 클릭해도 배치되지 않는다")
            ok("피어리스 잠금" in pg.evaluate("() => document.querySelector('#toast').textContent"), "잠긴 챔피언 클릭에는 안내 토스트")
            ok(pg.evaluate("(id) => document.querySelector('#champGrid .champ[data-champ=\"' + id + '\"]').getAttribute('aria-disabled') === 'true'", locked_id), "잠긴 챔피언 타일은 aria-disabled")
            # 2세트 진행 → 레드 승리 → 3세트 시작(20명 잠금)
            play_set(pg, 20)
            pg.wait_for_timeout(100)
            pg.click("#winRedBtn")
            pg.wait_for_timeout(120)
            st = state(pg)
            ok(st["score"] == ["1", "1"], "2세트 레드 승리 → 스코어 1 : 1")
            pg.click("#nextSetBtn")
            pg.wait_for_timeout(200)
            st = state(pg)
            ok(len(st["locked"]) == 20, "3세트 시작 — 누적 20명이 잠긴다 (%d)" % len(st["locked"]))
            # 3세트 마무리 → 블루 2승 → 시리즈 종료
            play_set(pg, 20)
            pg.wait_for_timeout(100)
            pg.click("#winBlueBtn")
            pg.wait_for_timeout(150)
            st = state(pg)
            ok(st["score"] == ["2", "1"], "3세트 블루 승리 → 스코어 2 : 1")
            ok(pg.is_hidden("#nextSetBtn") and pg.is_hidden("#resWinner"), "2승 달성 — 시리즈가 끝나 다음 세트·승리 선택이 사라진다")
            ok("시리즈 종료" in pg.evaluate("() => document.querySelector('#resTitle').textContent") and "T1" in pg.evaluate("() => document.querySelector('#resTitle').textContent"), "결과 제목: '시리즈 종료 — T1 승리'")
            ok(EMO_RE.search(pg.evaluate("() => document.querySelector('#resultText').textContent")) is None, "시리즈 결과 텍스트도 이모지 0")

            # ── F 공유 링크 ───────────────────────────────────────────
            print("[F] 공유 링크(URL 해시)")
            share = pg.evaluate("() => window.BANPICK.shareUrl()")
            ok("#b=" in share and len(share) < 1600, "공유 링크에 상태가 해시로 압축된다 (길이 %d)" % len(share))
            pg.click("#shareBtn")
            pg.wait_for_timeout(250)
            clip = pg.evaluate("() => navigator.clipboard.readText()")
            ok(clip == share, "공유 링크 복사 버튼이 같은 주소를 클립보드에 넣는다")
            pg2, errs2 = open_page(ctx, share)
            pg2.wait_for_timeout(300)
            r = pg2.evaluate("""() => ({
              cur: BANPICK.state().cur, mode: BANPICK.state().mode, bo: BANPICK.state().bo,
              names: [document.querySelector('#blueName').value, document.querySelector('#redName').value],
              score: [document.querySelector('#blueScore').textContent, document.querySelector('#redScore').textContent],
              text: document.querySelector('#resultText').textContent,
              lockedN: document.querySelectorAll('#champGrid .champ.locked').length,
              picks: document.querySelectorAll('.slot.pick.filled').length,
              title: document.querySelector('#resTitle').textContent,
            })""")
            ok(r["cur"] == 2 and r["mode"] == "fearless" and r["bo"] == 3, "새로 연 링크: 모드·Bo·세트(3) 복원")
            ok(r["names"] == ["T1", "GEN"] and r["score"] == ["2", "1"], "새로 연 링크: 팀 이름·스코어 복원")
            ok(r["lockedN"] == 20 and r["picks"] == 10, "새로 연 링크: 잠금 20명·픽 10칸 복원")
            ok(r["text"] == state(pg)["text"] and "시리즈 종료" in r["title"], "새로 연 링크: 결과 텍스트·제목이 같다")
            ok(len(errs2) == 0, "복원 페이지 콘솔 오류 0 %s" % errs2[:2])
            pg2.close()
            ok(len(errs) == 0, "본 화면 콘솔 오류 0 %s" % errs[:2])
            pg.close()

            # ── G 자유 배치 ───────────────────────────────────────────
            print("[G] 자유 배치 모드")
            pg, errs = open_page(ctx, url)
            pg.click("#freeBtn")
            pg.wait_for_timeout(150)
            st = state(pg)
            ok(st["timerBoxHidden"] and st["phase"] == "자유 배치", "자유 배치: 타이머가 숨고 '자유 배치' 표시")
            ok(st["active"] == [], "자유 배치: 턴 하이라이트 없음")
            # 빈 밴 칸을 고르고 챔피언 클릭
            pg.click('.slot.ban[data-side="blue"][data-idx="1"]')
            pg.wait_for_timeout(60)
            ok(pg.evaluate("() => document.querySelector('.slot.ban[data-side=\"blue\"][data-idx=\"1\"]').classList.contains('sel')"), "빈 칸을 누르면 선택 표시가 붙는다")
            click_champ(pg, "Aatrox")
            pg.wait_for_timeout(80)
            ok(pg.evaluate("() => BANPICK.state().sets[0].bans.blue[1]") == "Aatrox", "고른 칸에 챔피언이 들어간다")
            # 채운 칸을 누르면 비워진다
            pg.click('.slot.ban[data-side="blue"][data-idx="1"]')
            pg.wait_for_timeout(80)
            ok(pg.evaluate("() => BANPICK.state().sets[0].bans.blue[1]") is None, "채운 칸을 누르면 비워진다")
            # 고른 칸 없이 클릭 → 블루 픽 1 → 레드 픽 1 → …
            pg.click('.slot.ban[data-side="blue"][data-idx="0"]')
            pg.wait_for_timeout(50)
            pg.click('.slot.ban[data-side="blue"][data-idx="0"]')  # 선택 해제는 아니고 같은 빈 칸 다시 선택 → sel 유지
            click_champ(pg, "Ahri")
            pg.wait_for_timeout(80)
            pg.click('#undoBtn')
            pg.wait_for_timeout(80)
            for cid in ["Jinx", "Lulu", "Zed"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(60)
            picks = pg.evaluate("() => [BANPICK.state().sets[0].picks.blue, BANPICK.state().sets[0].picks.red]")
            ok(picks[0][0] == "Jinx" and picks[0][1] == "Lulu" and picks[0][2] == "Zed", "고른 칸이 없으면 블루 픽 1 → 2 → 3 순서로 채운다")
            # 자유 배치에서도 완료 결과
            for cid in state(pg)["avail"][:7]:
                click_champ(pg, cid)
                pg.wait_for_timeout(30)
            st = state(pg)
            ok(st["picksFilled"] == 10 and not st["resultHidden"], "자유 배치로 픽 10칸을 채우면 결과 카드가 뜬다")
            ok(len(errs) == 0, "자유 배치 콘솔 오류 0 %s" % errs[:2])

            # ── H 검색 · 라인 필터 ────────────────────────────────────
            print("[H] 검색 · 라인 필터")
            pg.click("#freeBtn")        # 자유 배치 끄기(턴 모드)
            pg.wait_for_timeout(100)
            pg.click("#resetBtn")
            pg.wait_for_timeout(100)
            pg.fill("#q", "아트")
            pg.wait_for_timeout(150)
            vis = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.name)")
            ok(vis == ["아트록스"], "부분 검색 '아트' → 아트록스 (%s)" % vis)
            pg.fill("#q", "ㅇㅌㄹㅅ")
            pg.wait_for_timeout(150)
            vis = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.name)")
            ok(vis == ["아트록스"], "초성 검색 'ㅇㅌㄹㅅ' → 아트록스 (%s)" % vis)
            pg.click("#qClear")
            pg.wait_for_timeout(120)
            ok(pg.evaluate("() => document.querySelectorAll('#champGrid .champ:not(.hide)').length") == 173, "검색어를 지우면 173명 전체")
            pg.click('#roleChips .chip[data-role="1"]')
            pg.wait_for_timeout(150)
            jg = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.champ)")
            ok(len(jg) == 49 and "LeeSin" in jg and "Ahri" not in jg, "정글 필터 49명 (리 신 포함 · 아리 제외) (%d)" % len(jg))
            pg.click('#roleChips .chip[data-role="4"]')
            pg.wait_for_timeout(150)
            sup = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.champ)")
            ok(len(sup) > 30 and "Lulu" in sup, "서폿 필터에 룰루 포함 (%d명)" % len(sup))
            pg.click('#roleChips .chip[data-role="all"]')
            pg.wait_for_timeout(150)
            pg.close()

            # ── I DDragon 폴백 ────────────────────────────────────────
            print("[I] DDragon 폴백")
            ctxb = b.new_context(viewport={"width": 1280, "height": 900})
            ctxb.route("**/*", lambda route: route.abort() if "ddragon.leagueoflegends.com" in route.request.url else route.continue_())
            pg, errs = open_page(ctxb, url)
            pg.wait_for_timeout(400)
            f = pg.evaluate("""() => ({
              n: document.querySelectorAll('#champGrid .champ').length,
              patch: document.querySelector('#patchChip').textContent,
              hasAatrox: !!document.querySelector('#champGrid .champ[data-champ="Aatrox"]'),
              name: document.querySelector('#champGrid .champ[data-champ="Aatrox"] .cname').textContent,
            })""")
            ok(f["n"] == 173 and f["hasAatrox"] and f["name"] == "아트록스", "외부 요청이 막혀도 내장 폴백 목록으로 173명 (아트록스)")
            ok(f["patch"] == "패치 16.24.1", "폴백 버전은 16.24.1 (%s)" % f["patch"])
            perr = [e for e in errs if e.startswith("pageerror")]
            ok(len(perr) == 0, "폴백 화면 스크립트 오류 0 %s" % perr[:2])
            pg.close()
            ctxb.close()

            # ── J 모바일 390 ──────────────────────────────────────────
            print("[J] 모바일 390")
            ctxm = b.new_context(viewport={"width": 390, "height": 844})
            pg, errs = open_page(ctxm, url)
            pg.wait_for_timeout(600)
            ok(no_overflow(pg), "390 첫 화면 가로 넘침 0")
            play_set(pg, 10)
            pg.wait_for_timeout(150)
            ok(no_overflow(pg), "390 진행 중(10턴) 가로 넘침 0")
            play_set(pg, 10)
            pg.wait_for_timeout(400)
            ok(no_overflow(pg), "390 완료·결과 카드 가로 넘침 0")
            ok(pg.evaluate("() => !document.querySelector('#resultCard').hidden"), "390 에서도 결과 카드가 뜬다")
            ok(len(errs) == 0, "390 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxm.close()

            # ── K 시네마틱 밴/픽 컷인 ─────────────────────────────────
            print("[K] 시네마틱 밴/픽 컷인")
            ctxh = b.new_context(viewport={"width": 1600, "height": 900})
            pg, errs = open_page(ctxh, url)
            pg.wait_for_timeout(1200 if net else 600)
            shot(pg, "01_board_initial_1600x900.png")
            k0 = pg.evaluate("""() => ({
              fx: document.querySelector('#fxBtn').getAttribute('aria-pressed'),
              sfxGone: !document.querySelector('#sfxBtn') && !document.querySelector('#sfxVol'),
              cutHidden: document.querySelector('#cutin').hidden,
              audio: document.querySelectorAll('audio,video').length,
            })""")
            ok(k0["fx"] == "true", "연출 토글 기본 ON")
            ok(k0["sfxGone"], "상단 효과음 토글·슬라이더 없음 (효과음 제거 · 기본 무음)")
            ok(k0["cutHidden"] and k0["audio"] == 0, "첫 화면 컷인 숨김 · DOM 오디오 태그 0 (BGM 은 스크립트 Audio)")
            refs = pg.evaluate("() => { const m = document.documentElement.innerHTML.match(/[A-Za-z0-9_./-]+\\.(?:mp3|wav|ogg|m4a)/gi) || []; return [...new Set(m)].sort(); }")
            ok(refs == ["assets/banpick/bgm_01.mp3", "assets/banpick/bgm_02.mp3"], "오디오 파일 참조는 내장 BGM 2곡뿐 — 해설 팩은 manifest.json 경유 (%s)" % refs)

            click_champ(pg, "Darius")
            pg.wait_for_timeout(480)
            ci = pg.evaluate("""() => {
              const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard'), img = document.querySelector('#cutinImg');
              const r = card.getBoundingClientRect();
              return { hidden: el.hidden, kind: el.dataset.kind, side: el.dataset.side, w: Math.round(r.width), h: Math.round(r.height),
                src: img.getAttribute('src'),
                stamp: document.querySelector('#cutinStamp').textContent.replace(/\\s+/g, ' ').trim(),
                name: document.querySelector('#cutinName').textContent,
                cap: document.querySelector('#cutinCap').textContent,
                banFilled: document.querySelectorAll('.slot.ban.filled').length,
                filter: getComputedStyle(img).filter,
                natural: img.naturalWidth };
            }""")
            ok(not ci["hidden"] and ci["kind"] == "ban" and ci["side"] == "blue", "밴 확정 → BAN 컷인 표시")
            ok(ci["banFilled"] == 1, "컷인 표시 중에도 슬롯은 즉시 반영")
            ok(ci["src"] == "https://ddragon.leagueoflegends.com/cdn/img/champion/loading/Darius_0.jpg", "세로 로딩 스플래시 URL 로드 (%s)" % ci["src"])
            ok(abs(ci["w"] - 300) <= 2 and abs(ci["h"] - 500) <= 2, "컷인 카드 300×500 (%dx%d)" % (ci["w"], ci["h"]))
            ok("SYSTEM_BAN" in ci["stamp"] and "BANNED" in ci["stamp"] and "LOCKED OUT" in ci["stamp"] and "블루팀" in ci["stamp"], "BANNED 스탬프 문구 (%s)" % ci["stamp"])
            ok("grayscale" in ci["filter"], "밴 스플래시 흑백 처리 (%s)" % ci["filter"])
            ok(ci["name"] == "다리우스" and "BAN" in ci["cap"], "컷인 하단 이름·캡션 (%s / %s)" % (ci["name"], ci["cap"]))
            if net:
                ok(ci["natural"] > 0, "밴 스플래시 이미지 실제 로드 (%dpx)" % ci["natural"])
            shot(pg, "04_cutin_ban_1600x900.png")
            tclose = time.time()
            pg.wait_for_function("() => document.querySelector('#cutin').hidden", timeout=3000)
            dt = time.time() - tclose + 0.48
            ok(1.15 <= dt <= 1.75, "컷인 자동 닫힘 1.3~1.6초 (약 %.2f초)" % dt)

            # 클릭 즉시 닫기 + 픽 컷인
            click_champ(pg, "Ahri")
            pg.wait_for_timeout(120)
            ok(pg.evaluate("() => !document.querySelector('#cutin').hidden && document.querySelector('#cutin').dataset.side === 'red'"), "레드 밴도 컷인 표시")
            pg.click("#cutinCard")
            pg.wait_for_timeout(80)
            ok(pg.evaluate("() => document.querySelector('#cutin').hidden"), "컷인 카드를 클릭하면 즉시 닫힌다")
            for cid in ["Jinx", "Lulu", "Zed", "LeeSin"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(40)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(60)
            ok(state(pg)["bansFilled"] == 6, "밴 6개 완료 → 픽 차례로 진입")
            click_champ(pg, "Viego")
            pg.wait_for_timeout(130)
            ci2 = pg.evaluate("""() => {
              const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard'), img = document.querySelector('#cutinImg');
              const r = card.getBoundingClientRect();
              return { hidden: el.hidden, kind: el.dataset.kind, side: el.dataset.side, w: Math.round(r.width), h: Math.round(r.height),
                src: img.getAttribute('src'), filter: getComputedStyle(img).filter,
                stamp: getComputedStyle(document.querySelector('#cutinStamp')).display,
                name: document.querySelector('#cutinName').textContent, cap: document.querySelector('#cutinCap').textContent,
                border: getComputedStyle(card).borderTopColor, picksFilled: document.querySelectorAll('.slot.pick.filled').length };
            }""")
            ok(not ci2["hidden"] and ci2["kind"] == "pick" and ci2["side"] == "blue", "픽 확정 → PICK 컷인 표시")
            ok(ci2["src"].endswith("/img/champion/loading/Viego_0.jpg") and ci2["filter"] == "none", "픽 컷인은 풀컬러 로딩 스플래시")
            ok(ci2["stamp"] == "none" and ci2["name"] == "비에고" and "PICK" in ci2["cap"], "픽 컷인 문구 (%s / %s)" % (ci2["name"], ci2["cap"]))
            ok(ci2["border"] == "rgb(34, 211, 238)", "블루 픽 테두리 네온 시안 (%s)" % ci2["border"])
            ok(ci2["picksFilled"] == 1, "픽 슬롯 즉시 반영")
            shot(pg, "05_cutin_pick_1600x900.png")
            pg.click("#cutinCard")
            pg.wait_for_timeout(60)

            # 연출 OFF → 건너뛰기 · localStorage 저장
            pg.click("#fxBtn")
            pg.wait_for_timeout(80)
            ok(pg.get_attribute("#fxBtn", "aria-pressed") == "false" and pg.evaluate("() => localStorage.getItem('sqgg_bp_fx')") == "0", "연출 OFF 토글 · localStorage 저장")
            click_champ(pg, "Nami")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => document.querySelector('#cutin').hidden") and state(pg)["picksFilled"] == 2, "연출 OFF — 컷인 없이 즉시 슬롯 반영")
            pg.reload(wait_until="domcontentloaded")
            pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pg.wait_for_timeout(500)
            ok(pg.get_attribute("#fxBtn", "aria-pressed") == "false", "새로고침 후에도 연출 OFF 유지")
            pg.click("#fxBtn")
            pg.wait_for_timeout(60)
            ok(pg.evaluate("() => localStorage.getItem('sqgg_bp_fx')") == "1", "연출 ON 복원 · 저장")
            # 효과음 제거 — Web Audio 합성 없음 · 교체 슬롯 기본 무음 · 요청 0건
            s0 = pg.evaluate("""() => ({
              noBtn: !document.querySelector('#sfxBtn'), noVol: !document.querySelector('#sfxVol'),
              audioCtxRefs: (document.documentElement.innerHTML.match(/AudioContext|webkitAudioContext/g) || []).length,
              flags: BANPICK.sfx.flags(), custom: [BANPICK.sfx.custom('ban'), BANPICK.sfx.custom('pick')],
              html: document.documentElement.innerHTML,
            })""")
            ok(s0["noBtn"] and s0["noVol"], "효과음 토글·슬라이더 제거됨")
            ok(s0["audioCtxRefs"] == 0, "Web Audio 합성 코드 0건 — 밴/픽 효과음 기본 무음")
            ok(s0["flags"] == {"ban": None, "pick": None} and s0["custom"] == [None, None], "효과음 교체 슬롯 기본값 { ban: null, pick: null } — 무음")
            ok("sfx_ban.mp3" not in s0["html"] and "sfx_pick.mp3" not in s0["html"], "효과음 mp3 경로 하드코딩 없음 (404 유발 요청 0건)")
            ok(len(errs) == 0, "컷인·토글 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxh.close()

            # prefers-reduced-motion 존중
            ctxr = b.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
            pg, errs = open_page(ctxr, url)
            click_champ(pg, "Aatrox")
            pg.wait_for_timeout(150)
            ok(pg.evaluate("() => document.querySelector('#cutin').hidden") and state(pg)["bansFilled"] == 1, "prefers-reduced-motion — 컷인 건너뛰고 즉시 반영")
            ok(len(errs) == 0, "reduced-motion 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxr.close()

            # ── L HUD · 타임라인 · 프리뷰/확정 · 밴 없음 ─────────────────
            print("[L] HUD · 20턴 타임라인 · 선택 프리뷰")
            ctxl = b.new_context(viewport={"width": 1600, "height": 900})
            pg, errs = open_page(ctxl, url)
            pg.wait_for_timeout(800)
            l0 = pg.evaluate("""() => ({
              turn: document.querySelector('#app').dataset.turn,
              cap: document.querySelector('#turnCap').textContent,
              now: document.querySelector('#turnNow').textContent.trim(),
              badge: document.querySelector('#ruleBadge').textContent,
              cells: document.querySelectorAll('#tlTrack .tl-cell').length,
              groups: [...document.querySelectorAll('#tlTrack .tl-lbl')].map(e => e.textContent),
              cur: [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i),
              tlW: Math.round(document.querySelector('#timeline').getBoundingClientRect().width),
              vw: window.innerWidth,
              cols: getComputedStyle(document.querySelector('#champGrid')).gridTemplateColumns.split(' ').length,
              noBan: !document.querySelector('#noBanBtn').hidden,
              confirmDisabled: document.querySelector('#confirmBtn').disabled,
              selName: document.querySelector('#selName').textContent,
            })""")
            ok(l0["turn"] == "blue" and l0["cap"] == "// BLUE_SIDE · BAN 01" and "블루팀 1밴 차례" in l0["now"], "턴 표시줄 캡션·현재 턴 (%s / %s)" % (l0["cap"], l0["now"]))
            ok(l0["badge"] == "표준", "규칙 배지 표준")
            ok(l0["cells"] == 20 and l0["groups"] == ["BAN 1", "PICK 1", "BAN 2", "PICK 2"], "타임라인 20칸 · BAN 1/PICK 1/BAN 2/PICK 2 그룹")
            ok(l0["cur"] == ["0"] and l0["tlW"] >= l0["vw"] - 1, "첫 턴 칸 강조 · 타임라인 풀폭 (%dpx)" % l0["tlW"])
            ok(l0["cols"] == 10, "데스크톱 챔피언 그리드 10열 (%d)" % l0["cols"])
            ok(l0["noBan"] and l0["confirmDisabled"] and l0["selName"] == "선택 대기", "밴 턴: '밴 없음' 노출 · 확정 버튼 비활성")

            pg.hover('#champGrid .champ[data-champ="Aatrox"]')
            pg.wait_for_timeout(120)
            l1 = pg.evaluate("""() => ({ name: document.querySelector('#selName').textContent,
              btn: document.querySelector('#confirmBtn').textContent, dis: document.querySelector('#confirmBtn').disabled,
              has: document.querySelector('#selIco').classList.contains('has') })""")
            ok(l1["name"] == "아트록스" and l1["btn"] == "블루팀 1밴 확정" and not l1["dis"] and l1["has"], "호버 → // SELECTED 프리뷰 + '블루팀 1밴 확정' 활성 (%s / %s)" % (l1["name"], l1["btn"]))
            pg.click("#confirmBtn")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => BANPICK.state().sets[0].bans.blue[0]") == "Aatrox", "확정 버튼으로 밴 확정")
            pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(60)
            l2 = pg.evaluate("""() => ({ turn: document.querySelector('#app').dataset.turn,
              cap: document.querySelector('#turnCap').textContent,
              cellFilled: document.querySelector('#tlTrack .tl-cell[data-i="0"]').classList.contains('filled'),
              cellSrc: document.querySelector('#tlTrack .tl-cell[data-i="0"] img').getAttribute('src'),
              cur: [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i),
              slotSrc: document.querySelector('.slot.ban[data-side="blue"][data-idx="0"] img').getAttribute('src') })""")
            ok(l2["turn"] == "red" and l2["cap"] == "// RED_SIDE · BAN 01", "다음 턴 레드 — 강조색·캡션 전환 (%s)" % l2["cap"])
            ok(l2["cellFilled"] and "Aatrox.png" in l2["cellSrc"] and l2["cur"] == ["1"], "타임라인 진행 칸에 초상화 썸네일 · 현재 칸 이동")
            ok(l2["slotSrc"] and "Aatrox.png" in l2["slotSrc"], "팀 보드 밴 슬롯 초상화")

            # 밴 없음
            pg.click("#noBanBtn")
            pg.wait_for_timeout(100)
            l3 = pg.evaluate("""() => ({ sk: BANPICK.state().sets[0].skips.red[0], cell: document.querySelector('#tlTrack .tl-cell[data-i="1"]').classList.contains('skip'),
              cur: [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i),
              slot: document.querySelector('.slot.ban[data-side="red"][data-idx="0"]').classList.contains('skipped'),
              hash: BANPICK.decodeState(BANPICK.shareUrl().split('#b=')[1]).sets[0].skips.red[0] })""")
            ok(l3["sk"] and l3["cell"] and l3["slot"] and l3["cur"] == ["2"], "밴 없음 — 건너뛰기 슬롯/타임라인 표시 · 다음 턴 진행")
            ok(l3["hash"] is True, "밴 없음 상태도 공유 해시에 보존")
            pg.click("#undoBtn")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => BANPICK.state().sets[0].skips.red[0]") is False and pg.evaluate("() => [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i)") == ["1"], "되돌리기로 밴 없음 취소")

            # 진행 중 화면 (밴 6개 후 픽 차례)
            for cid in ["Ahri", "Jinx", "Lulu", "Zed", "LeeSin"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(30)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(60)
            pg.hover('#champGrid .champ[data-champ="Darius"]')
            pg.wait_for_timeout(150)
            l4 = pg.evaluate("""() => ({
              cap: document.querySelector('#turnCap').textContent,
              now: document.querySelector('#turnNow').textContent.trim(),
              btn: document.querySelector('#confirmBtn').textContent,
              noBanHidden: document.querySelector('#noBanBtn').hidden,
              activePick: [...document.querySelectorAll('.slot.pick.active')].map(s => s.dataset.side + ':' + s.dataset.idx),
              pstat: document.querySelector('.slot.pick.active .pstat') ? document.querySelector('.slot.pick.active .pstat').textContent : '',
              anim: document.querySelector('.slot.pick.active') ? getComputedStyle(document.querySelector('.slot.pick.active')).animationName : '',
            })""")
            ok(l4["cap"] == "// BLUE_SIDE · PICK 01" and "블루팀 1픽 차례" in l4["now"], "픽 차례 캡션·턴 표시 (%s / %s)" % (l4["cap"], l4["now"]))
            ok(l4["btn"] == "블루팀 1픽 확정" and l4["noBanHidden"], "픽 확정 버튼 문구 · 밴 턴이 아니면 '밴 없음' 숨김")
            ok(l4["activePick"] == ["blue:0"] and l4["pstat"] == "선택 중...", "현재 픽 슬롯 '선택 중...' 표시 (%s)" % l4["activePick"])
            ok(l4["anim"] != "none", "현재 슬롯 펄스 애니메이션 (%s)" % l4["anim"])
            shot(pg, "03_inprogress_1600x900.png")
            ok(len(errs) == 0, "HUD·타임라인 콘솔 오류 0 %s" % errs[:2])

            # 방 만들기(로비)
            pg.click("#roomBtn")
            pg.wait_for_timeout(300)
            lb0 = pg.evaluate("""() => ({ open: BANPICK.lobby.isOpen(), create: document.querySelector('#lobby').textContent.indexOf('// CREATE_ROOM') >= 0,
              start: !!document.querySelector('#lobbyStart'), boDis: [...document.querySelectorAll('#lbBo .lb-opt')].every(b => b.disabled) })""")
            ok(lb0["open"] and lb0["create"] and lb0["start"], "방 만들기 로비 열림 · // CREATE_ROOM 카드")
            ok(lb0["boDis"], "표준 규칙에서는 시리즈 선택 잠금")
            ok(len(pg.evaluate(EMO_JS)) == 0, "로비 화면 UI 이모지 0")
            shot(pg, "02_lobby_1600x900.png")
            pg.click('#lbMode .lb-opt[data-lbmode="fearless"]')
            pg.click('#lbBo .lb-opt[data-lbbo="3"]')
            pg.click('#lbTimer .lb-opt[data-lbtimer="off"]')
            pg.wait_for_timeout(80)
            pg.click("#lobbyStart")
            pg.wait_for_timeout(200)
            lb1 = pg.evaluate("""() => ({ open: BANPICK.lobby.isOpen(), mode: BANPICK.state().mode, bo: BANPICK.state().bo,
              timer: document.querySelector('#timerBtn').getAttribute('aria-checked'), badge: document.querySelector('#ruleBadge').textContent,
              chip: document.querySelector('#setChip').textContent, boHidden: document.querySelector('#boWrap').hidden,
              cur: document.querySelector('#tlTrack .tl-cell.cur') ? document.querySelector('#tlTrack .tl-cell.cur').dataset.i : null })""")
            ok(not lb1["open"] and lb1["mode"] == "fearless" and lb1["bo"] == 3 and lb1["badge"] == "피어리스 Bo3", "바로 시작 — 하드 피어리스 Bo3 적용 (%s)" % lb1["badge"])
            ok(lb1["chip"] == "세트 1 / 3" and not lb1["boHidden"] and lb1["timer"] == "false" and lb1["cur"] == "0", "세트 표시·타이머 끄기·1턴부터 시작")
            pg.goto(url + "#room", wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pg.wait_for_timeout(400)
            ok(pg.evaluate("() => BANPICK.lobby.isOpen()"), "#room 주소로 로비 바로 열기")
            pg.click("#lobbyResume")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => !BANPICK.lobby.isOpen()"), "이어서 진행 — 로비 닫힘")
            pg.close()
            ctxl.close()

            # ── M 레이아웃 — 1280×800 · 1600×900 · 390×844 ──────────────
            print("[M] 레이아웃 1280×800 / 1600×900 / 390×844")
            ctxa = b.new_context(viewport={"width": 1280, "height": 800})
            pg, errs = open_page(ctxa, url)
            pg.wait_for_timeout(900)
            m0 = pg.evaluate("""() => ({
              sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
              sh: document.documentElement.scrollHeight,
              cols: getComputedStyle(document.querySelector('#champGrid')).gridTemplateColumns.split(' ').length,
              bw: Math.round(document.querySelector('#bluePanel').getBoundingClientRect().width),
              ctrls: ['#bgmPrev','#bgmPlay','#bgmNext','#bgmMute','#castBtn','#fxBtn','#pauseBtn','#undoBtn','#resetBtn','#shareTopBtn'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom)]; }),
              bgm: (() => { const r = document.querySelector('#bgmBar').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom), getComputedStyle(document.querySelector('#bgmName')).display, getComputedStyle(document.querySelector('#bgmVol')).display]; })(),
            })""")
            ok(m0["sw"] <= m0["cw"] and m0["sh"] <= 802, "1280×800 한 화면 · 가로 넘침 0 (높이 %d)" % m0["sh"])
            ok(m0["cols"] >= 10 and m0["bw"] == 236, "1280 그리드 10열 · 팀 패널 236 (%d열/%dpx)" % (m0["cols"], m0["bw"]))
            ok(all(0 <= c[0] and c[1] <= 1280 and c[3] <= 60 for c in m0["ctrls"]), "헤더 제어(BGM·중계·연출·일시정지·무르기·초기화·공유)가 화면 안에 노출")
            ok(m0["bgm"][0] >= 0 and m0["bgm"][1] <= 1280 and m0["bgm"][2] >= 0 and m0["bgm"][3] <= 46 and m0["bgm"][4] != "none" and m0["bgm"][5] != "none", "1280×800 BGM 바(곡명·볼륨 포함) 화면 안에 노출")
            shot(pg, "07_board_initial_1280x800.png")
            for cid in ["Aatrox", "Ahri", "Jinx", "Lulu", "Zed", "LeeSin", "Nami", "Jax"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(30)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(120)
            pg.hover('#champGrid .champ[data-champ="Darius"]')
            pg.wait_for_timeout(150)
            ok(no_overflow(pg) and pg.evaluate("() => document.documentElement.scrollHeight <= 802"), "1280×800 진행 중에도 한 화면")
            shot(pg, "08_inprogress_1280x800.png")
            ok(len(errs) == 0, "1280 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxa.close()

            ctxb2 = b.new_context(viewport={"width": 1600, "height": 900})
            pg, errs = open_page(ctxb2, url)
            pg.wait_for_timeout(700)
            b16 = pg.evaluate("""() => { const r = document.querySelector('#bgmBar').getBoundingClientRect();
              return { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom),
                name: getComputedStyle(document.querySelector('#bgmName')).display, vol: getComputedStyle(document.querySelector('#bgmVol')).display }; }""")
            ok(no_overflow(pg) and pg.evaluate("() => document.documentElement.scrollHeight <= 902"), "1600×900 한 화면 · 가로 넘침 0")
            ok(b16["l"] >= 0 and b16["r"] <= 1600 and b16["t"] >= 0 and b16["b"] <= 46 and b16["name"] != "none" and b16["vol"] != "none", "1600×900 BGM 바 곡명·볼륨까지 화면 안에 노출")
            shot(pg, "11_board_initial_1600x900.png")
            pg.close()
            ctxb2.close()

            ctxm2 = b.new_context(viewport={"width": 390, "height": 844})
            pg, errs = open_page(ctxm2, url)
            pg.wait_for_timeout(600)
            ok(no_overflow(pg), "390 첫 화면 가로 넘침 0 (타임라인 가로 스크롤 포함)")
            bm = pg.evaluate("""() => { const r = document.querySelector('#bgmBar').getBoundingClientRect();
              const p = document.querySelector('#bgmPlay').getBoundingClientRect();
              const c = document.querySelector('#castBtn').getBoundingClientRect();
              return { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), pw: Math.round(p.width), ph: Math.round(p.height), vw: window.innerWidth,
                cl: Math.round(c.left), cr: Math.round(c.right), cw: Math.round(c.width), ch: Math.round(c.height) }; }""")
            ok(bm["l"] >= 0 and bm["r"] <= bm["vw"] and bm["pw"] >= 24 and bm["ph"] >= 24, "390 BGM 바 화면 안 · 재생 버튼 터치 크기 (%d~%d / %d×%d)" % (bm["l"], bm["r"], bm["pw"], bm["ph"]))
            ok(bm["cl"] >= 0 and bm["cr"] <= bm["vw"] and bm["cw"] >= 24 and bm["ch"] >= 24, "390 중계 토글 화면 안 · 터치 크기 (%d~%d / %d×%d)" % (bm["cl"], bm["cr"], bm["cw"], bm["ch"]))
            if pg.evaluate("() => BANPICK.bgm.playing()"):
                pg.click("#bgmPlay")  # 기본 ON → OFF
                pg.wait_for_timeout(150)
            pg.click("#bgmPlay")
            pg.wait_for_timeout(500)
            ok(pg.evaluate("() => BANPICK.bgm.playing() && !BANPICK.bgm.audio().paused"), "390 에서도 BGM 재생 버튼이 동작한다")
            pg.click("#bgmPlay")
            pg.wait_for_timeout(120)
            shot(pg, "09_mobile_initial_390x844.png")
            pg.click("#roomBtn")
            pg.wait_for_timeout(250)
            ok(no_overflow(pg) and pg.evaluate("() => BANPICK.lobby.isOpen()"), "390 로비 가로 넘침 0")
            pg.click("#lobbyClose")
            pg.wait_for_timeout(120)
            click_champ(pg, "Darius")
            pg.wait_for_timeout(150)
            cm = pg.evaluate("""() => { const r = document.querySelector('#cutinCard').getBoundingClientRect();
              return { w: Math.round(r.width), h: Math.round(r.height), vw: window.innerWidth, vh: window.innerHeight, sw: document.documentElement.scrollWidth }; }""")
            ok(cm["w"] < 300 and cm["h"] < 500 and cm["w"] <= cm["vw"] and cm["h"] <= cm["vh"] and cm["sw"] <= cm["vw"], "390 컷인 카드 축소·화면 안 (%dx%d)" % (cm["w"], cm["h"]))
            shot(pg, "10_mobile_cutin_ban_390x844.png")
            pg.click("#cutinCard")
            pg.wait_for_timeout(80)
            ok(no_overflow(pg), "390 컷인 후 가로 넘침 0")
            ok(len(pg.evaluate(EMO_JS)) == 0 and len(errs) == 0, "390 이모지 0 · 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxm2.close()

            # ── O BGM 플레이어 — 내장 2곡 · 트랙 전환 · 볼륨 저장 · PICK 2 자동 전환 ──
            print("[O] BGM 플레이어")
            ctxn = b.new_context(viewport={"width": 1600, "height": 900})
            ctxn.add_init_script("if (localStorage.getItem('sqgg_bp_cast') === null) localStorage.setItem('sqgg_bp_cast', '0');")
            pg, errs = open_page(ctxn, url)
            pg.wait_for_timeout(600)
            n0 = pg.evaluate("""() => {
              const bar = document.querySelector('#bgmBar'), cb = document.querySelector('#castBtn');
              const br = bar.getBoundingClientRect(), cr = cb.getBoundingClientRect();
              const btns = ['#bgmPrev','#bgmPlay','#bgmNext','#bgmMute'].map(s => document.querySelector(s));
              const a = BANPICK.bgm.audio();
              return {
                inHud: !!bar.closest('.hud-ctrls'),
                gap: Math.round(cr.left - br.right),
                sameRow: Math.abs(br.top - cr.top) < 2,
                svgBtns: btns.filter(b => b && b.querySelectorAll('svg').length > 0).length,
                imgs: bar.querySelectorAll('img').length,
                text: bar.textContent.replace(/\\s+/g, ' ').trim(),
                name: document.querySelector('#bgmName').textContent,
                vol: document.querySelector('#bgmVol').value,
                volType: document.querySelector('#bgmVol').type,
                mutePressed: document.querySelector('#bgmMute').getAttribute('aria-pressed'),
                playing: BANPICK.bgm.playing(),
                paused: a ? a.paused : null,
                blocked: BANPICK.bgm.blocked(),
                armed: BANPICK.bgm.armed(),
                barPlaying: bar.classList.contains('playing'),
                label: document.querySelector('#bgmPlay').getAttribute('aria-label'),
                ls: [localStorage.getItem('sqgg_bp_bgm'), localStorage.getItem('sqgg_bp_bgm_vol'), localStorage.getItem('sqgg_bp_bgm_track')],
                bgmLeft: Math.round(br.left), bgmRight: Math.round(br.right), vw: window.innerWidth,
                tracks: BANPICK.bgm.tracks.map(t => t.title),
              };
            }""")
            ok(n0["inHud"] and n0["sameRow"] and 0 <= n0["gap"] <= 16, "BGM 바가 상단 HUD 중계 토글 바로 옆 같은 줄 (%dpx 간격)" % n0["gap"])
            ok(n0["svgBtns"] == 4 and n0["imgs"] == 0, "이전·재생·다음·음소거 모두 인라인 SVG 아이콘 (이미지 0)")
            ok(n0["name"] == "01. Draft Protocol" and "01. Draft Protocol" in n0["text"] and n0["volType"] == "range" and n0["vol"] == "60", "곡명 01. Draft Protocol · 볼륨 슬라이더(기본 60)")
            ok(n0["mutePressed"] == "false" and n0["playing"] is True and n0["ls"] == [None, None, None], "BGM 기본값 ON — 저장값 없음 · ON 상태 유지")
            ok(n0["barPlaying"] and n0["label"] == "BGM 일시정지" and ((not n0["paused"]) or (n0["blocked"] and n0["armed"])), "기본 ON 표시(이퀄라이저·일시정지 라벨) · 자동재생 차단 시 ON 유지 + armed")
            ok(n0["tracks"] == ["01. Draft Protocol", "02. Final Lock"], "내장 트랙 2곡 (%s)" % n0["tracks"])
            ok(n0["bgmLeft"] >= 0 and n0["bgmRight"] <= n0["vw"], "1600 BGM 바 화면 안")
            ok(EMO_RE.search(n0["text"]) is None and len(pg.evaluate(EMO_JS)) == 0, "BGM 바·화면 UI 이모지 0")

            # 기본 ON → 재생/일시정지 버튼 한 번 누르면 OFF (명시적 0 저장)
            pg.click("#bgmPlay")
            pg.wait_for_timeout(180)
            off0 = pg.evaluate("() => ({ playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, ls: localStorage.getItem('sqgg_bp_bgm'), barPlaying: document.querySelector('#bgmBar').classList.contains('playing'), armed: BANPICK.bgm.armed() })")
            ok(not off0["playing"] and off0["paused"] and off0["ls"] == "0" and not off0["barPlaying"] and not off0["armed"], "기본 ON 에서 재생 버튼 클릭 → 일시정지(OFF) · sqgg_bp_bgm=0 저장")

            # 다시 재생 버튼 클릭 → 즉시 재생
            pg.click("#bgmPlay")
            pg.wait_for_timeout(700)
            p1 = pg.evaluate("""() => { const a = BANPICK.bgm.audio(); return { playing: BANPICK.bgm.playing(), paused: a.paused, ct: a.currentTime, dur: a.duration, src: a.currentSrc, ls: localStorage.getItem('sqgg_bp_bgm'), barPlaying: document.querySelector('#bgmBar').classList.contains('playing'), label: document.querySelector('#bgmPlay').getAttribute('aria-label') }; }""")
            ok(p1["playing"] and not p1["paused"] and p1["ct"] > 0.1, "재생 버튼 클릭 → 즉시 재생 (t=%.2fs / %.1fs곡)" % (p1["ct"], p1["dur"]))
            ok(p1["src"].endswith("/assets/banpick/bgm_01.mp3") and p1["ls"] == "1", "1번 곡(bgm_01.mp3) 재생 · sqgg_bp_bgm=1 저장")
            ok(p1["barPlaying"] and p1["label"] == "BGM 일시정지", "재생 중 표시(이퀄라이저·일시정지 라벨)")

            # 다음 · 이전 곡 전환
            pg.click("#bgmNext")
            pg.wait_for_timeout(500)
            p2 = pg.evaluate("""() => { const a = BANPICK.bgm.audio(); return { idx: BANPICK.bgm.trackIndex(), name: document.querySelector('#bgmName').textContent, ls: localStorage.getItem('sqgg_bp_bgm_track'), playing: BANPICK.bgm.playing(), paused: a.paused, src: a.currentSrc, ct: a.currentTime }; }""")
            ok(p2["idx"] == 1 and p2["name"] == "02. Final Lock" and p2["ls"] == "1", "다음 곡 → 02. Final Lock · sqgg_bp_bgm_track=1 저장")
            ok(p2["playing"] and not p2["paused"] and p2["src"].endswith("/assets/banpick/bgm_02.mp3") and p2["ct"] > 0.05, "트랙을 바꿔도 재생이 이어진다 (bgm_02.mp3)")
            pg.click("#bgmPrev")
            pg.wait_for_timeout(350)
            p3 = pg.evaluate("() => ({ idx: BANPICK.bgm.trackIndex(), name: document.querySelector('#bgmName').textContent, ls: localStorage.getItem('sqgg_bp_bgm_track'), playing: BANPICK.bgm.playing() })")
            ok(p3["idx"] == 0 and p3["name"] == "01. Draft Protocol" and p3["ls"] == "0" and p3["playing"], "이전 곡 → 01. Draft Protocol · sqgg_bp_bgm_track=0")

            # 일시정지 토글
            pg.click("#bgmPlay")
            pg.wait_for_timeout(150)
            p4 = pg.evaluate("() => ({ playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, ls: localStorage.getItem('sqgg_bp_bgm'), barPlaying: document.querySelector('#bgmBar').classList.contains('playing') })")
            ok(not p4["playing"] and p4["paused"] and p4["ls"] == "0" and not p4["barPlaying"], "다시 누르면 일시정지 · sqgg_bp_bgm=0 저장")
            pg.click("#bgmPlay")
            pg.wait_for_timeout(400)

            # 볼륨 · 음소거
            pg.eval_on_selector("#bgmVol", "el => { el.value = 35; el.dispatchEvent(new Event('input', {bubbles: true})); }")
            pg.wait_for_timeout(80)
            v1 = pg.evaluate("() => ({ ls: localStorage.getItem('sqgg_bp_bgm_vol'), av: BANPICK.bgm.audio().volume, api: BANPICK.bgm.volume() })")
            ok(v1["ls"] == "35" and abs(v1["av"] - 0.35) < 0.01 and abs(v1["api"] - 0.35) < 0.01, "BGM 볼륨 슬라이더 → 오디오 볼륨 0.35 · sqgg_bp_bgm_vol=35 저장")
            pg.click("#bgmMute")
            pg.wait_for_timeout(80)
            m1 = pg.evaluate("() => ({ m: BANPICK.bgm.muted(), am: BANPICK.bgm.audio().muted, pressed: document.querySelector('#bgmMute').getAttribute('aria-pressed') })")
            ok(m1["m"] and m1["am"] and m1["pressed"] == "true", "음소거 버튼 → 오디오 muted · aria-pressed=true")
            pg.click("#bgmMute")
            pg.wait_for_timeout(80)
            m2 = pg.evaluate("() => ({ m: BANPICK.bgm.muted(), am: BANPICK.bgm.audio().muted, pressed: document.querySelector('#bgmMute').getAttribute('aria-pressed') })")
            ok(not m2["m"] and not m2["am"] and m2["pressed"] == "false", "음소거 해제")

            # 곡이 끝나면 다음 곡으로 루프
            pg.evaluate("() => { const a = BANPICK.bgm.audio(); a.currentTime = Math.max(0, a.duration - 0.35); }")
            try:
                pg.wait_for_function("() => BANPICK.bgm.trackIndex() === 1 && BANPICK.bgm.playing()", timeout=5000)
                pg.wait_for_timeout(300)
                lp = pg.evaluate("() => ({ idx: BANPICK.bgm.trackIndex(), name: document.querySelector('#bgmName').textContent, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, ct: BANPICK.bgm.audio().currentTime, src: BANPICK.bgm.audio().currentSrc })")
                ok(lp["idx"] == 1 and lp["name"] == "02. Final Lock" and lp["playing"] and not lp["paused"] and lp["ct"] > 0.05 and lp["src"].endswith("/assets/banpick/bgm_02.mp3"), "곡이 끝나면 다음 곡으로 자동 루프 (02. Final Lock)")
            except Exception as ex:
                ok(False, "곡이 끝나면 다음 곡으로 자동 루프 (%s)" % str(ex)[:80])

            # PICK 2 진입 시 재생 중 → 2번 곡 자동 전환
            pg.click("#bgmPrev")
            pg.wait_for_timeout(250)
            pg.click("#resetBtn")
            pg.wait_for_timeout(150)
            ok(pg.evaluate("() => BANPICK.bgm.trackIndex() === 0 && BANPICK.bgm.playing()") and state(pg)["turn"] == "1 / 20", "준비: 1번 곡 재생 중 · 1턴으로 초기화")
            for _ in range(16):
                st = state(pg)
                click_champ(pg, st["avail"][0])
                pg.wait_for_timeout(15)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(350)
            sw = pg.evaluate("""() => ({ phase: document.querySelector('#phaseLabel').textContent, idx: BANPICK.bgm.trackIndex(),
              name: document.querySelector('#bgmName').textContent, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused,
              src: BANPICK.bgm.audio().currentSrc, ct: BANPICK.bgm.audio().currentTime, lsTrack: localStorage.getItem('sqgg_bp_bgm_track') })""")
            ok(sw["phase"] == "2차 픽" and sw["idx"] == 1 and sw["name"] == "02. Final Lock" and sw["playing"] and not sw["paused"] and sw["src"].endswith("/assets/banpick/bgm_02.mp3"), "PICK 2 진입 → 재생 중이면 02. Final Lock 으로 자동 전환")
            ok(sw["lsTrack"] == "1", "자동 전환 트랙도 sqgg_bp_bgm_track=1 저장")
            ok(len(errs) == 0, "BGM 재생·전환 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxn.close()

            # 일시정지 상태로 PICK 2 진입 — 방해 금지 + 새로고침 복원
            ctxn2 = b.new_context(viewport={"width": 1600, "height": 900})
            ctxn2.add_init_script("if (localStorage.getItem('sqgg_bp_cast') === null) localStorage.setItem('sqgg_bp_cast', '0');")
            pg, errs = open_page(ctxn2, url)
            pg.wait_for_timeout(500)
            if pg.evaluate("() => BANPICK.bgm.playing()"):
                pg.click("#bgmPlay")  # 기본 ON → 명시적 일시정지(OFF)
                pg.wait_for_timeout(150)
            for _ in range(16):
                st = state(pg)
                click_champ(pg, st["avail"][0])
                pg.wait_for_timeout(15)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(300)
            q = pg.evaluate("""() => ({ phase: document.querySelector('#phaseLabel').textContent, idx: BANPICK.bgm.trackIndex(),
              name: document.querySelector('#bgmName').textContent, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused,
              ls: localStorage.getItem('sqgg_bp_bgm'), lsTrack: localStorage.getItem('sqgg_bp_bgm_track') })""")
            ok(q["phase"] == "2차 픽" and q["idx"] == 0 and q["name"] == "01. Draft Protocol" and not q["playing"] and q["paused"] and q["ls"] == "0", "일시정지 상태로 PICK 2 진입 — 트랙 전환·재생 없음 (방해 금지)")

            # 저장값: 재생 1 · 볼륨 40 · 트랙 1 로 만들어 새로고침
            pg.eval_on_selector("#bgmVol", "el => { el.value = 40; el.dispatchEvent(new Event('input', {bubbles: true})); }")
            pg.click("#bgmNext")
            pg.wait_for_timeout(150)
            pg.click("#bgmPlay")
            pg.wait_for_timeout(350)
            pre = pg.evaluate("() => [localStorage.getItem('sqgg_bp_bgm'), localStorage.getItem('sqgg_bp_bgm_vol'), localStorage.getItem('sqgg_bp_bgm_track')]")
            ok(pre == ["1", "40", "1"], "저장 상태 — 재생 1 · 볼륨 40 · 트랙 1 (%s)" % pre)
            pg.reload(wait_until="domcontentloaded")
            pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pg.wait_for_timeout(500)
            pg.wait_for_timeout(400)
            rl = pg.evaluate("() => ({ name: document.querySelector('#bgmName').textContent, vol: document.querySelector('#bgmVol').value, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, blocked: BANPICK.bgm.blocked(), ls: localStorage.getItem('sqgg_bp_bgm'), idx: BANPICK.bgm.trackIndex() })")
            ok(rl["name"] == "02. Final Lock" and rl["vol"] == "40" and rl["idx"] == 1 and rl["playing"] and rl["ls"] == "1", "새로고침 — 트랙·볼륨 복원 · 저장된 ON 상태 유지")
            ok((not rl["paused"]) or rl["blocked"], "저장된 ON 상태 — 자동재생 성공 또는 차단 시 blocked")
            if rl["paused"]:
                pg.keyboard.press("Shift")  # 첫 keydown 제스처 → unlock
                pg.wait_for_timeout(500)
            rl2 = pg.evaluate("() => { const a = BANPICK.bgm.audio(); return { playing: BANPICK.bgm.playing(), paused: a.paused, src: a.currentSrc, ct: a.currentTime, vol: a.volume }; }")
            ok(rl2["playing"] and not rl2["paused"] and rl2["src"].endswith("/assets/banpick/bgm_02.mp3") and rl2["ct"] > 0.1 and abs(rl2["vol"] - 0.4) < 0.01, "복원된 2번 곡 재생 (볼륨 0.4)")
            ok(len(errs) == 0, "복원·재시작 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxn2.close()

            # ── P 3인 중계석·자동 덕킹·효과음 교체 슬롯 ──────────────────
            # 기존 상호작용 시험은 명시적 OFF(0) 저장 상태에서 시작 (기본값 ON 시험은 Q 에서)
            print("[P] 3인 중계석 · BGM 덕킹 · 효과음 슬롯")
            ctxp = b.new_context(viewport={"width": 1600, "height": 900})
            ctxp.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgp = ctxp.new_page()
            perrs = []
            preqs = []
            pgp.on("pageerror", lambda e: perrs.append("pageerror: " + str(e))[:200])
            pgp.on("console", lambda m: perrs.append("console: " + m.text) if m.type == "error" else None)
            pgp.on("request", lambda r: preqs.append(r.method + " " + r.url) if "sfx_" in r.url else None)
            pgp.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgp.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgp.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgp.wait_for_timeout(300)
            p0 = pgp.evaluate("""() => {
              const b = document.querySelector('#castBtn'), bar = document.querySelector('#bgmBar');
              const br = b.getBoundingClientRect(), gr = bar.getBoundingClientRect();
              return {
                inHud: !!b.closest('.hud-ctrls'), svg: b.querySelectorAll('svg').length, img: b.querySelectorAll('img').length,
                text: b.textContent.replace(/\\s+/g, ' ').trim(),
                left: Math.round(br.left), right: Math.round(br.right), top: Math.round(br.top), bottom: Math.round(br.bottom),
                gap: Math.round(br.left - gr.right), sameRow: Math.abs(br.top - gr.top) < 2, vw: window.innerWidth,
              };
            }""")
            st0 = cast_state(pgp)
            ok(p0["inHud"] and p0["svg"] >= 1 and p0["img"] == 0 and "중계" in p0["text"], "상단 HUD BGM 바 옆 '중계' 토글 · 인라인 SVG (이미지 0)")
            ok(p0["sameRow"] and 0 <= p0["gap"] <= 16, "중계 토글이 BGM 바 바로 옆 같은 줄 (%dpx 간격)" % p0["gap"])
            ok(p0["left"] >= 0 and p0["right"] <= p0["vw"] and p0["top"] >= 0 and p0["bottom"] <= 46, "1600 중계 토글 화면 안 (%d~%d)" % (p0["left"], p0["right"]))
            ok(st0["loaded"] and st0["count"] == 79 and st0["sig"] == 6, "manifest 로드 — 해설 79개(범용 60 · 시그니처 6 · 마무리 13)")
            ok(st0["pools"] == {"open": 6, "ban1": 9, "pick1": 9, "ban2": 6, "pick2": 6, "last": 6, "noban": 3, "urgent": 3, "fearless": 6, "done": 6},
               "상황별 풀 10종 개수 일치 · 마무리 13개는 풀과 분리 (%s)" % st0["pools"])
            ok(st0["on"] is False and st0["pressed"] == "false" and st0["ls"] == "0" and st0["playing"] is False, "명시적 0 저장 시 OFF — 자동재생 없음")
            ok(st0["flags"] == {"ban": None, "pick": None} and st0["custom"] == [None, None], "효과음 교체 슬롯 기본 무음 { ban: null, pick: null }")
            ok(len(preqs) == 0, "효과음 미설정 — sfx_ 파일 요청 0건 (404 없음)")
            ok(len(pgp.evaluate(EMO_JS)) == 0, "중계 토글 포함 UI 이모지 0")
            ok(no_overflow(pgp), "1600×900 가로 넘침 0")
            shot(pgp, "12_cast_off_1600x900.png")

            # BGM 켜기 → 중계 ON → open 재생 + 덕킹 35%
            pgp.click("#bgmPlay")
            pgp.wait_for_timeout(500)
            ok(pgp.evaluate("() => BANPICK.bgm.playing() && Math.abs(BANPICK.bgm.audio().volume - 0.6) < 0.01"), "BGM 재생 준비 (볼륨 0.6)")
            pgp.click("#castBtn")
            ok(cast_wait(pgp, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2000), "중계 클릭 → 첫 클릭에 즉시 활성 · 해설 재생 시작")
            st1 = cast_state(pgp)
            ok(st1["on"] and st1["pressed"] == "true" and st1["ls"] == "1" and st1["speaking"], "중계 ON 상태 · sqgg_bp_cast=1 저장 · speaking 표시")
            ok(st1["cur"]["cue"] == "open" and re.match(r"^(ari|hee|gyeoul)_open_0[12]$", st1["id"]) is not None,
               "드래프트 시작 — open 멘트 재생 (%s)" % st1["id"])
            ok(st1["cur"]["url"] == "assets/banpick/voice/" + st1["cur"]["file"], "해설 파일 경로 assets/banpick/voice/ (%s)" % st1["cur"]["file"])
            ok(cast_wait(pgp, "() => BANPICK.cast.duck() <= 0.36", 1500), "해설 시작 → BGM 덕킹 35%")
            du = cast_state(pgp)
            ok(abs(du["duck"] - 0.35) < 0.01 and abs(du["bgmV"] - 0.6 * 0.35) < 0.02, "덕킹 중 BGM 볼륨 = 0.6 × 0.35 = 0.21 (%.3f)" % du["bgmV"])
            shot(pgp, "13_cast_speaking_1600x900.png")
            cast_finish(pgp)
            ok(cast_wait(pgp, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000), "해설 종료 → 큐 소진 후 덕킹 해제")
            du2 = cast_state(pgp)
            ok(abs(du2["bgmV"] - 0.6) < 0.01 and du2["speaking"] is False, "BGM 볼륨 원래 0.6 으로 부드럽게 복귀")

            # 부드러운 페이드 확인 — 덕킹/복귀 중간값 샘플
            samples = pgp.evaluate("""() => new Promise(res => {
              const out = []; const t0 = performance.now();
              BANPICK.cast.trigger('ban1');
              const iv = setInterval(() => {
                out.push(+BANPICK.cast.duck().toFixed(3));
                if (performance.now() - t0 > 420 || out.length > 40){ clearInterval(iv); res(out); }
              }, 24);
            })""")
            ok(any(0.4 < v < 0.99 for v in samples) and abs(samples[-1] - 0.35) < 0.01, "덕킹은 즉시 점프가 아닌 페이드 (중간값 %s → %.2f)" % (samples[:4], samples[-1]))
            cast_finish(pgp)
            cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)

            # 같은 멘트 연속 중복 방지 — ban1 6회 · urgent 4회
            ids = []
            for _ in range(6):
                pgp.evaluate("() => BANPICK.cast.trigger('ban1')")
                pgp.wait_for_timeout(120)
                ids.append(pgp.evaluate("() => BANPICK.cast.currentId()"))
                cast_finish(pgp)
                cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)
            ok(all("_ban1_" in (x or "") for x in ids) and all(ids[i] != ids[i + 1] for i in range(len(ids) - 1)) and len(set(ids)) >= 3,
               "ban1 풀 6회 연속 재생 — 연속 중복 0 · 서로 다른 멘트 %d종 (%s)" % (len(set(ids)), ids))
            uids = []
            for _ in range(4):
                pgp.evaluate("() => BANPICK.cast.trigger('urgent')")
                pgp.wait_for_timeout(120)
                uids.append(pgp.evaluate("() => BANPICK.cast.currentId()"))
                cast_finish(pgp)
                cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)
            ok(all("_urgent_" in (x or "") for x in uids) and all(uids[i] != uids[i + 1] for i in range(len(uids) - 1)), "urgent 풀(3개) 연속 재생에도 같은 멘트 연속 중복 0 (%s)" % uids)

            # 재생 중 새 상황이 오면 대기 큐를 최신으로 교체
            pgp.evaluate("() => BANPICK.cast.trigger('pick1')")
            pgp.wait_for_timeout(120)
            pgp.evaluate("() => BANPICK.cast.trigger('pick2')")
            pgp.wait_for_timeout(100)
            q1 = cast_state(pgp)
            ok(q1["cur"]["cue"] == "pick1" and q1["queue"] == ["pick2"], "재생 중 새 상황 → 대기 큐를 최신(pick2)으로 교체")
            cast_finish(pgp)
            ok(cast_wait(pgp, "() => BANPICK.cast.current() && BANPICK.cast.current().cue === 'pick2'", 1500), "현재 멘트가 끝나면 대기 중 pick2 재생")
            cast_finish(pgp)
            cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)
            ok(len(perrs) == 0, "중계·덕킹 콘솔 오류 0 %s" % perrs[:2])
            pgp.close()
            ctxp.close()

            # ── P-2 20턴 전체 상황 매칭 + 시그니처 콜(파도+르블랑) ────────────
            ctxq = b.new_context(viewport={"width": 1600, "height": 900})
            ctxq.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgq, qerrs = open_page(ctxq, url)
            pgq.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgq.click("#castBtn")
            pgq.wait_for_timeout(250)
            ok(cast_state(pgq)["cur"]["cue"] == "open", "세션 시작 — open")
            cast_finish(pgq)
            cast_wait(pgq, "() => !BANPICK.cast.playing()", 1500)
            pgq.fill("#blueName", "파도")
            pgq.press("#blueName", "Tab")
            pgq.fill("#redName", "T1")
            pgq.press("#redName", "Tab")
            pgq.wait_for_timeout(100)
            seq_cues = []
            def q_place(cid, expect_cue, expect_pat):
                cast_place(pgq, cid)
                c = cast_state(pgq)
                seq_cues.append((cid, c["cur"]["cue"] if c["cur"] else None, c["id"]))
                ok(c["cur"] is not None and c["cur"]["cue"] == expect_cue and re.search(expect_pat, c["id"] or "") is not None,
                   "%s → %s 멘트 (%s)" % (cid, expect_cue, c["id"]))
                cast_finish(pgq)
                cast_wait(pgq, "() => !BANPICK.cast.playing()", 1500)
            q_place("Aatrox", "ban1", r"_ban1_")
            pgq.click("#noBanBtn")
            pgq.wait_for_timeout(180)
            cb = cast_state(pgq)
            ok(cb["cur"] and cb["cur"]["cue"] == "noban" and "_noban_" in (cb["id"] or ""), "밴 없음 → noban 멘트 (%s)" % cb["id"])
            cast_finish(pgq)
            cast_wait(pgq, "() => !BANPICK.cast.playing()", 1500)
            for cid in ["Ahri", "Jinx", "Lulu", "Zed"]:
                q_place(cid, "ban1", r"_ban1_")
            # 1차 픽 — 블루 '파도' 팀이 르블랑 → 시그니처 우선
            q_place("Leblanc", "sig", r"^sig_.*pado_leblanc$")
            for cid in ["Viego", "Nami", "Jax", "Darius", "Ashe"]:
                q_place(cid, "pick1", r"_pick1_")
            for cid in ["Gwen", "Olaf", "Sett", "Shen"]:
                q_place(cid, "ban2", r"_ban2_")
            for cid in ["Yone", "Syndra"]:
                q_place(cid, "pick2", r"_pick2_")
            q_place("Aurora", "last", r"_last_")
            cast_place(pgq, "Ambessa")
            cf = cast_state(pgq)
            planq = pgq.evaluate("() => BANPICK.cast.closePlan()")
            ok(cf["cur"]["cue"] == "last" and cf["queue"] == ["close_ask", "close_comp", "close_start"],
               "마지막 5픽 → last 재생 + 3단 마무리 큐 대기 (%s)" % cf["queue"])
            ok(pgq.evaluate("() => BANPICK.cast.queueIds()") == [planq["askId"], planq["compId"], planq["startId"]],
               "큐 = [캐스터 질문 → 해설자 분석 → 세트 개시] (%s)" % pgq.evaluate("() => BANPICK.cast.queueIds()"))
            ok(planq["askId"].endswith("_" + planq["analyst"]) and planq["compId"] == "close_comp_" + planq["comp"],
               "Step1 해설자 호명 = Step2 화자 (%s → %s)" % (planq["askId"], planq["compId"]))
            cast_finish(pgq)
            ok(cast_wait(pgq, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 1500), "밴픽 완료 → Step1 캐스터 질문 (%s)" % pgq.evaluate("() => BANPICK.cast.currentId()"))
            c1 = cast_state(pgq)
            ok(c1["id"] == planq["askId"] and c1["cur"]["speaker"] == "ari" and c1["duck"] <= 0.36, "Step1 화자 ari · 해설자 호명 일치 · BGM 덕킹 35%")
            cast_finish(pgq)
            ok(cast_wait(pgq, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_comp_') === 0", 1500), "Step2 해설자 조합 분석 (%s)" % pgq.evaluate("() => BANPICK.cast.currentId()"))
            c2 = cast_state(pgq)
            ok(c2["id"] == planq["compId"] and c2["cur"]["speaker"] == planq["analyst"] and c2["duck"] <= 0.36, "Step2 화자 = %s 해설 · 덕킹 유지" % planq["analyst"])
            cast_finish(pgq)
            ok(cast_wait(pgq, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_start_') === 0", 1500), "Step3 세트 개시 콜 (%s)" % pgq.evaluate("() => BANPICK.cast.currentId()"))
            c3 = cast_state(pgq)
            ok(c3["id"] == "close_start_s1" and c3["cur"]["speaker"] == "ari", "Step3 세트 1 개시 콜 · 화자 ari")
            cast_finish(pgq)
            cast_wait(pgq, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000)
            ok(not state(pgq)["resultHidden"], "20턴 완료 결과 카드 정상")
            ok(len(qerrs) == 0, "20턴 중계 콘솔 오류 0 %s" % qerrs[:2])
            pgq.close()
            ctxq.close()

            # ── P-3 시그니처 콜 — 선수+챔피언 매칭 (노을+아리 · 바람+리신/징크스), 미매칭은 범용 풀 ──
            ctxr2 = b.new_context(viewport={"width": 1600, "height": 900})
            ctxr2.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgr, rerrs = open_page(ctxr2, url)
            pgr.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            for cid in ["Aatrox", "Darius", "Gwen", "Olaf", "Sett", "Shen"]:
                cast_place(pgr, cid)
            pgr.click("#castBtn")
            pgr.wait_for_timeout(250)
            cast_finish(pgr)
            cast_wait(pgr, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgr, "Ahri")
            cg = cast_state(pgr)
            ok(cg["cur"]["cue"] == "pick1" and "_pick1_" in (cg["id"] or ""), "기본 팀 이름 + 아리 → 시그니처 없이 범용 pick1 (%s)" % cg["id"])
            cast_finish(pgr)
            cast_wait(pgr, "() => !BANPICK.cast.playing()", 1500)
            pgr.close()
            ctxr2.close()

            ctxs = b.new_context(viewport={"width": 1600, "height": 900})
            ctxs.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgs, serrs = open_page(ctxs, url)
            pgs.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgs.fill("#blueName", "노을")
            pgs.press("#blueName", "Tab")
            pgs.fill("#redName", "바람")
            pgs.press("#redName", "Tab")
            pgs.wait_for_timeout(100)
            for cid in ["Aatrox", "Darius", "Gwen", "Olaf", "Sett", "Shen"]:
                cast_place(pgs, cid)
            pgs.click("#castBtn")
            pgs.wait_for_timeout(250)
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "Ahri")
            s1 = cast_state(pgs)
            ok(s1["cur"]["cue"] == "sig" and re.search(r"^sig_.*noeul_ahri$", s1["id"] or "") is not None, "노을 + 아리 → 시그니처 콜 (%s)" % s1["id"])
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "LeeSin")
            s2 = cast_state(pgs)
            ok(s2["cur"]["cue"] == "sig" and re.search(r"^sig_.*baram_leesin$", s2["id"] or "") is not None, "바람 + 리 신 → 시그니처 콜 (%s)" % s2["id"])
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "Jinx")
            s3 = cast_state(pgs)
            ok(s3["cur"]["cue"] == "sig" and re.search(r"^sig_.*baram_jinx$", s3["id"] or "") is not None, "바람 + 징크스 → 시그니처 콜 (%s)" % s3["id"])
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "Viego")
            s4 = cast_state(pgs)
            ok(s4["cur"]["cue"] == "pick1" and "_pick1_" in (s4["id"] or ""), "선수·챔피언 미매칭 픽 → 범용 pick1 (%s)" % s4["id"])
            cast_finish(pgs)
            ok(len(serrs) == 0, "시그니처 콜 콘솔 오류 0 %s" % serrs[:2])
            pgs.close()
            ctxs.close()

            # ── P-4 타이머 5초 이하 → urgent 자동 매칭 (가상 시계) ──────────────
            ctxu = b.new_context(viewport={"width": 1600, "height": 900})
            ctxu.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgu = ctxu.new_page()
            uerrs = []
            pgu.on("pageerror", lambda e: uerrs.append("pageerror: " + str(e))[:200])
            pgu.on("console", lambda m: uerrs.append("console: " + m.text) if m.type == "error" else None)
            pgu.clock.install()
            pgu.goto(url, wait_until="domcontentloaded", timeout=60000)
            for _ in range(50):
                pgu.wait_for_timeout(120)
                if pgu.evaluate("() => document.querySelectorAll('#champGrid .champ').length > 100 && BANPICK.cast.loaded()"):
                    break
            pgu.click("#castBtn")
            ok(cast_wait(pgu, "() => BANPICK.cast.playing()", 1500), "가상 시계 환경 — 중계 ON · open 재생")
            cast_wait(pgu, "() => { const a = BANPICK.cast.audio(); return !!a && isFinite(a.duration) && a.duration > 0; }", 3000)
            pgu.evaluate("() => { const a = BANPICK.cast.audio(); a.currentTime = Math.max(0, a.duration - 0.1); }")
            ok(cast_wait(pgu, "() => !BANPICK.cast.playing()", 2000), "open 클립 종료 → 다음 타이머 이벤트 대기")
            pgu.clock.fast_forward(25500)
            pgu.wait_for_timeout(200)
            u1 = cast_state(pgu)
            ok(u1["cur"] and u1["cur"]["cue"] == "urgent" and "_urgent_" in (u1["id"] or ""), "타이머 5초 이하 → urgent 멘트 자동 재생 (%s · %s)" % (u1["id"], pgu.evaluate("() => document.querySelector('#timerTxt').textContent")))
            ok(pgu.evaluate("() => document.querySelector('#timerBox').classList.contains('danger') && document.querySelector('#timerOver').hidden"), "타이머 위험(danger) 표시 · 시간 초과 전")
            uid_before = u1["id"]
            pgu.clock.run_for(700)
            pgu.wait_for_timeout(100)
            ok(pgu.evaluate("() => BANPICK.cast.currentId()") == uid_before, "urgent 는 한 턴에 1회만 — 같은 턴에서 중복 재생 없음")
            ok(len([e for e in uerrs if e.startswith("pageerror")]) == 0, "urgent 경로 스크립트 오류 0 %s" % uerrs[:2])
            pgu.close()
            ctxu.close()

            # ── P-5 피어리스 다음 세트 → fearless ───────────────────────────────
            ctxv = b.new_context(viewport={"width": 1600, "height": 900})
            ctxv.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgv, verrs = open_page(ctxv, url)
            pgv.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgv.click('#modeSeg .segbtn[data-mode="fearless"]')
            pgv.wait_for_timeout(100)
            pgv.click('#boSeg .segbtn[data-bo="3"]')
            pgv.wait_for_timeout(100)
            play_set(pgv, 20)
            pgv.wait_for_timeout(120)
            pgv.click("#castBtn")
            pgv.wait_for_timeout(250)
            cdone = cast_state(pgv)
            planv = pgv.evaluate("() => BANPICK.cast.closePlan()")
            ok(cdone["cur"] and cdone["cur"]["cue"] == "close" and cdone["id"] == planv["askId"],
               "드래프트 완료 상태에서 중계 ON → 3단 마무리 시작 (%s)" % cdone["id"])
            ok(pgv.evaluate("() => BANPICK.cast.queueIds()") == [planv["compId"], planv["startId"]], "남은 큐 = Step2 → Step3")
            for _ in range(3):
                cast_finish(pgv)
                pgv.wait_for_timeout(120)
            cast_wait(pgv, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000)
            pgv.click("#winBlueBtn")
            pgv.wait_for_timeout(100)
            pgv.click("#nextSetBtn")
            pgv.wait_for_timeout(220)
            cfe = cast_state(pgv)
            ok(cfe["cur"] and cfe["cur"]["cue"] == "fearless" and "_fearless_" in (cfe["id"] or ""), "피어리스 다음 세트 → fearless 멘트 (%s)" % cfe["id"])
            ok(pgv.evaluate("() => document.querySelector('#setChip').textContent") == "세트 2 / 3", "세트 2 / 3 시작")
            cast_finish(pgv)
            ok(len(verrs) == 0, "피어리스 세트 전환 콘솔 오류 0 %s" % verrs[:2])
            pgv.close()
            ctxv.close()

            # ── P-6 중계 토글 localStorage — 기본 ON · 명시적 0 유지 · 새로고침 복원 ──────────
            ctxw = b.new_context(viewport={"width": 1600, "height": 900})
            pgw = ctxw.new_page()
            werrs = []
            wreqs = []
            pgw.on("pageerror", lambda e: werrs.append("pageerror: " + str(e))[:200])
            pgw.on("console", lambda m: werrs.append("console: " + m.text) if m.type == "error" else None)
            pgw.on("request", lambda r: wreqs.append(r.url) if "sfx_" in r.url else None)
            pgw.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgw.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgw.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgw.wait_for_timeout(400)
            w0 = cast_state(pgw)
            ok(w0["on"] and w0["pressed"] == "true" and w0["ls"] is None and w0["count"] == 79, "중계 기본값 ON — 저장값 없음 · aria-pressed=true")
            ok(w0["playing"] or (w0["blocked"] and w0["armed"]), "기본 ON 첫 멘트 시도 — 재생 시작 또는 차단 시 armed 대기")
            pgw.click("#castBtn")
            pgw.wait_for_timeout(150)
            woff = pgw.evaluate("() => ({ ls: localStorage.getItem('sqgg_bp_cast'), on: BANPICK.cast.enabled(), playing: BANPICK.cast.playing(), armed: BANPICK.cast.armed(), paused: BANPICK.cast.audio() ? BANPICK.cast.audio().paused : true })")
            ok(woff == {"ls": "0", "on": False, "playing": False, "armed": False, "paused": True}, "중계 OFF → sqgg_bp_cast=0 · 재생 정지")
            pgw.reload(wait_until="domcontentloaded")
            pgw.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgw.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgw.wait_for_timeout(300)
            wr0 = cast_state(pgw)
            ok(wr0["on"] is False and wr0["pressed"] == "false" and wr0["ls"] == "0" and wr0["playing"] is False and wr0["cur"] is None, "명시적 0 저장 후 새로고침 — 중계 OFF 유지 · 자동재생 없음")
            pgw.click("#castBtn")
            pgw.wait_for_timeout(400)
            won = pgw.evaluate("() => ({ ls: localStorage.getItem('sqgg_bp_cast'), on: BANPICK.cast.enabled(), playing: BANPICK.cast.playing(), cue: BANPICK.cast.current() ? BANPICK.cast.current().cue : null })")
            ok(won["ls"] == "1" and won["on"] and won["playing"] and won["cue"] == "open", "중계 ON → sqgg_bp_cast=1 저장 · open 재생")
            pgw.reload(wait_until="domcontentloaded")
            pgw.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgw.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgw.wait_for_timeout(400)
            wr = cast_state(pgw)
            ok(wr["on"] and wr["pressed"] == "true" and wr["ls"] == "1" and wr["count"] == 79, "새로고침 — 중계 ON 상태·버튼 복원")
            ok(wr["playing"] or (wr["blocked"] and wr["armed"]), "저장된 ON — 자동재생 시작 또는 차단 시 armed")
            ok(len(wreqs) == 0, "기본 상태 효과음 파일 요청 0건")
            ok(len(werrs) == 0, "복원 경로 콘솔 오류 0 %s" % werrs[:2])
            pgw.close()
            ctxw.close()

            # ── P-7 효과음 교체 슬롯 — HEAD 200 이면 mp3 재생 · 없으면 무음 폴백 ──────
            ctxs1 = b.new_context(viewport={"width": 1600, "height": 900})
            ctxs1.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); window.BANPICK_CUSTOM_SFX = { ban: 'assets/banpick/bgm_01.mp3', pick: 'assets/banpick/voice/ari_open_01.mp3' };");
            pgs1, s1errs = open_page(ctxs1, url)
            ok(cast_wait(pgs1, "() => BANPICK.sfx.custom('ban') === 'assets/banpick/bgm_01.mp3' && BANPICK.sfx.custom('pick') === 'assets/banpick/voice/ari_open_01.mp3'", 3000),
               "교체 슬롯 활성 — HEAD 200 확인 후 ban/pick mp3 등록")
            cast_place(pgs1, "Aatrox")
            pgs1.wait_for_timeout(450)
            lc = pgs1.evaluate("() => ({ last: BANPICK.sfx.lastCustom(), a: (() => { const a = BANPICK.sfx.customAudio('ban'); return a ? { paused: a.paused, t: a.currentTime, src: a.src } : null; })() })")
            ok(lc["last"] and lc["last"]["kind"] == "ban" and lc["last"]["url"] == "assets/banpick/bgm_01.mp3" and lc["a"] and not lc["a"]["paused"] and lc["a"]["t"] > 0.05,
               "밴 확정 → 교체 슬롯 mp3 우선 재생 (t=%.2f)" % (lc["a"]["t"] if lc["a"] else -1))
            pgs1.evaluate("() => BANPICK.sfx.trigger('pick')")
            pgs1.wait_for_timeout(350)
            lc2 = pgs1.evaluate("() => BANPICK.sfx.lastCustom()")
            ok(lc2 and lc2["kind"] == "pick" and lc2["url"] == "assets/banpick/voice/ari_open_01.mp3", "픽 확정 → 교체 슬롯 pick mp3 재생 (%s)" % (lc2 or {}).get("url"))
            ok(len(s1errs) == 0, "교체 슬롯 활성 경로 콘솔 오류 0 %s" % s1errs[:2])
            pgs1.close()
            ctxs1.close()

            ctxs2 = b.new_context(viewport={"width": 1600, "height": 900})
            ctxs2.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); window.BANPICK_CUSTOM_SFX = { ban: 'assets/banpick/voice/no_such_sfx.mp3', pick: null };")
            pgs2, s2errs = open_page(ctxs2, url)
            pgs2.wait_for_timeout(600)
            ok(pgs2.evaluate("() => BANPICK.sfx.custom('ban') === null && BANPICK.sfx.custom('pick') === null"), "교체 슬롯 파일 없음(HEAD 404) → 슬롯 비움")
            cast_place(pgs2, "Aatrox")
            pgs2.wait_for_timeout(300)
            ok(pgs2.evaluate("() => BANPICK.sfx.lastCustom() === null && !BANPICK.sfx.customAudio('ban')"), "파일 없으면 무음 유지 — 합성음 없음 · 오류 없음")
            ok(len([e for e in s2errs if e.startswith("pageerror")]) == 0, "폴백 경로 스크립트 오류 0 %s" % s2errs[:2])
            pgs2.close()
            ctxs2.close()

            # ── Q 기본값 ON · 명시적 0 OFF · 자동재생 차단(NotAllowedError) 첫 제스처 unlock ──
            print("[Q] 기본값 ON · 명시적 OFF · 자동재생 차단 unlock")
            ctxq0 = b.new_context(viewport={"width": 1600, "height": 900})
            pg, q0errs = open_page(ctxq0, url)
            pg.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pg.wait_for_timeout(500)
            Q0_JS = """() => {
              const ca = BANPICK.cast.audio(), ba = BANPICK.bgm.audio();
              return {
                castOn: BANPICK.cast.enabled(), castPressed: document.querySelector('#castBtn').getAttribute('aria-pressed'),
                castLs: localStorage.getItem('sqgg_bp_cast'),
                castPlaying: BANPICK.cast.playing(), castBlocked: BANPICK.cast.blocked(), castArmed: BANPICK.cast.armed(),
                castCue: BANPICK.cast.current() ? BANPICK.cast.current().cue : null,
                castSpeaker: BANPICK.cast.current() ? BANPICK.cast.current().speaker : null,
                castPaused: ca ? ca.paused : null,
                bgmOn: BANPICK.bgm.playing(), bgmPressed: document.querySelector('#bgmBar').classList.contains('playing'),
                bgmLs: localStorage.getItem('sqgg_bp_bgm'), bgmBlocked: BANPICK.bgm.blocked(), bgmArmed: BANPICK.bgm.armed(),
                bgmPaused: ba ? ba.paused : null, duck: BANPICK.cast.duck()
              };
            }"""
            q0 = pg.evaluate(Q0_JS)
            ok(q0["castOn"] and q0["castPressed"] == "true" and q0["castLs"] is None, "첫 접속(저장값 없음) 중계 기본 ON · aria-pressed=true")
            ok(q0["bgmOn"] and q0["bgmPressed"] and q0["bgmLs"] is None, "첫 접속(저장값 없음) BGM 기본 ON · sqgg_bp_bgm 저장값 없음")
            ok((q0["castPlaying"] and not q0["castPaused"] and q0["castCue"] == "open") or (q0["castBlocked"] and q0["castArmed"] and q0["castPaused"] and q0["castCue"] is None),
               "중계 첫 멘트(open) 자동 시도 — 재생 또는 차단 시 ON 유지 + armed")
            ok((not q0["bgmPaused"]) or (q0["bgmBlocked"] and q0["bgmArmed"]), "BGM 자동 시도 — 재생 또는 차단 시 ON 유지 + armed")
            ok(len(q0errs) == 0, "기본값 ON 경로 콘솔 오류 0 %s" % q0errs[:2])
            pg.close()
            ctxq0.close()

            ctxq1 = b.new_context(viewport={"width": 1600, "height": 900})
            ctxq1.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pg, q1errs = open_page(ctxq1, url)
            pg.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pg.wait_for_timeout(400)
            pg.keyboard.press("a")  # 첫 제스처가 와도 명시적 OFF 유지
            pg.wait_for_timeout(300)
            q1 = pg.evaluate(Q0_JS)
            ok(not q1["castOn"] and q1["castPressed"] == "false" and not q1["castPlaying"] and not q1["castArmed"] and q1["castLs"] == "0" and q1["castCue"] is None,
               "명시적 0 저장 — 중계 OFF 유지 · 첫 제스처에도 자동 복귀 없음")
            ok(not q1["bgmOn"] and not q1["bgmPressed"] and q1["bgmPaused"] and not q1["bgmArmed"] and q1["bgmLs"] == "0", "명시적 0 저장 — BGM OFF 유지 · 첫 제스처에도 재생 안 함")
            ok(len(q1errs) == 0, "명시적 OFF 경로 콘솔 오류 0 %s" % q1errs[:2])
            pg.close()
            ctxq1.close()

            BLOCK_JS = ("window.__allowPlay = false; const __origPlay = HTMLMediaElement.prototype.play;"
                        " HTMLMediaElement.prototype.play = function(){ if (!window.__allowPlay) return Promise.reject(new DOMException('play blocked', 'NotAllowedError')); return __origPlay.apply(this, arguments); };")
            for umode in ("pointerdown", "keydown"):
                ctxq2 = b.new_context(viewport={"width": 1600, "height": 900})
                ctxq2.add_init_script(BLOCK_JS)
                pg, q2errs = open_page(ctxq2, url)
                pg.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
                pg.wait_for_timeout(600)
                b0 = pg.evaluate(Q0_JS)
                ok(b0["castOn"] and b0["castPressed"] == "true" and b0["castBlocked"] and b0["castArmed"] and not b0["castPlaying"] and b0["castPaused"] and b0["castCue"] is None,
                   "[%s] NotAllowedError — 중계 토글 ON 유지 · blocked/armed · 소리만 보류" % umode)
                ok(b0["bgmOn"] and b0["bgmPressed"] and b0["bgmBlocked"] and b0["bgmArmed"] and b0["bgmPaused"], "[%s] NotAllowedError — BGM 토글 ON 유지 · blocked/armed" % umode)
                ok(b0["duck"] >= 0.999, "[%s] 차단된 해설은 BGM 덕킹을 남기지 않는다 (duck %.2f)" % (umode, b0["duck"]))
                pg.evaluate("() => { window.__allowPlay = true; }")
                if umode == "pointerdown":
                    pg.mouse.click(4, 896)
                else:
                    pg.keyboard.press("a")
                pg.wait_for_timeout(700)
                b1 = pg.evaluate(Q0_JS)
                ok(b1["castPlaying"] and not b1["castPaused"] and b1["castArmed"] is False and b1["castCue"] == "open",
                   "[%s] 첫 제스처 → 중계 unlock · open 재생 (%s)" % (umode, b1["castSpeaker"]))
                ok(b1["bgmOn"] and not b1["bgmPaused"] and b1["bgmArmed"] is False, "[%s] 첫 제스처 → BGM unlock · 실제 재생" % umode)
                ok(b1["duck"] <= 0.36, "[%s] unlock 후 해설 덕킹 35%% (%.2f)" % (umode, b1["duck"]))
                ok(len(q2errs) == 0, "[%s] 차단·unlock 경로 콘솔 오류 0 %s" % (umode, q2errs[:2]))
                pg.close()
                ctxq2.close()

            # ── R LCK식 3단 마무리 중계 — Step1 질문 → Step2 조합 분석 → Step3 세트 개시 ──
            print("[R] LCK 3단 마무리 중계")
            vdir = os.path.join(ROOT, "assets", "banpick", "voice")
            man = json.load(open(os.path.join(vdir, "manifest.json"), encoding="utf-8"))
            close_items = [x for x in man["items"] if str(x.get("kind")) == "close"]
            ok(man["count"] == 79 and len(man["items"]) == 79, "manifest 79개 (기존 66 + 마무리 13)")
            ok(len(close_items) == 13, "마무리 중계 13종 등록 (질문 2 · 분석 6 · 개시 5)")
            asks = sorted([x["id"] for x in close_items if x["id"].startswith("close_ask_")])
            comps = sorted([x["id"] for x in close_items if x["id"].startswith("close_comp_")])
            starts = sorted([x["id"] for x in close_items if x["id"].startswith("close_start_")])
            ok(asks == ["close_ask_gyeoul", "close_ask_hee"], "Step1 질문 2종 (%s)" % asks)
            ok(comps == ["close_comp_balance", "close_comp_early", "close_comp_engage", "close_comp_poke", "close_comp_scale", "close_comp_teamfight"], "Step2 조합 분석 6종")
            ok(starts == ["close_start_s%d" % i for i in range(1, 6)], "Step3 세트 개시 5종")
            spk = {x["id"]: x["speaker"] for x in close_items}
            ok(spk["close_ask_hee"] == "ari" and spk["close_ask_gyeoul"] == "ari"
               and spk["close_comp_teamfight"] == "hee" and spk["close_comp_engage"] == "hee" and spk["close_comp_early"] == "hee"
               and spk["close_comp_poke"] == "gyeoul" and spk["close_comp_scale"] == "gyeoul" and spk["close_comp_balance"] == "gyeoul"
               and all(spk["close_start_s%d" % i] == "ari" for i in range(1, 6)),
               "화자 배정 — 질문/개시 ari · 분석 hee(한타·진입·초반)/gyeoul(포킹·후반·밸런스)")
            ok(all(os.path.isfile(os.path.join(vdir, x["file"])) and os.path.getsize(os.path.join(vdir, x["file"])) == x["bytes"] and x["bytes"] > 20000 for x in close_items),
               "마무리 mp3 13개 파일 존재·용량 일치 (총 %.0fKB)" % (sum(x["bytes"] for x in close_items) / 1024.0))

            ctxr = b.new_context(viewport={"width": 1600, "height": 900})
            ctxr.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgr2, r2errs = open_page(ctxr, url)
            pgr2.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            COMP_CASES = [
                ("teamfight", ["Malphite", "Amumu", "Orianna", "MissFortune", "Leona"], ["Kennen", "Sejuani", "Rumble", "Seraphine", "Nautilus"]),
                ("poke", ["Jayce", "Nidalee", "Xerath", "Varus", "Karma"], ["Zoe", "Ziggs", "Caitlyn", "Lux", "Zyra"]),
                ("engage", ["Malphite", "Amumu", "Diana", "Yasuo", "Leona"], ["Rell", "JarvanIV", "Vi", "Galio", "Alistar"]),
                ("scale", ["Jinx", "KogMaw", "Kayle", "Kassadin", "Vayne"], ["Smolder", "Azir", "AurelionSol", "Zeri", "Sona"]),
                ("early", ["Renekton", "LeeSin", "Zed", "Draven", "Pantheon"], ["Darius", "Elise", "Talon", "Kalista", "XinZhao"]),
            ]
            for expect, blue, red in COMP_CASES:
                r = pgr2.evaluate("""([blue, red]) => {
                  const st = BANPICK.state().sets[0]; st.picks.blue = blue; st.picks.red = red;
                  const plan = BANPICK.cast.closePlan();
                  return { plan: plan, taskIds: BANPICK.cast.closeTasks() };
                }""", [blue, red])
                an = r["plan"]["analyst"]
                ok(r["plan"]["comp"] == expect and an == ("hee" if expect in ("teamfight", "engage", "early") else "gyeoul")
                   and r["taskIds"] == ["close_ask_" + an, "close_comp_" + expect, "close_start_s1"],
                   "%s 조합 → %s 해설 · Step1/2/3 매칭 (%s)" % (expect, an, " → ".join(r["taskIds"])))
            bal = pgr2.evaluate("""() => {
              const st = BANPICK.state().sets[0];
              st.picks.blue = ["Garen", "Warwick", "Ahri", "Janna", "Soraka"];
              st.picks.red = ["Shen", "Udyr", "Ryze", "Caitlyn", "Nami"];
              const plan = BANPICK.cast.closePlan();
              return { plan: plan, taskIds: BANPICK.cast.closeTasks() };
            }""")
            ok(bal["plan"]["comp"] == "balance" and bal["plan"]["analyst"] == "gyeoul" and bal["taskIds"] == ["close_ask_gyeoul", "close_comp_balance", "close_start_s1"],
               "고른 조합(최고 점수 낮음) → balance · gyeoul (%s)" % bal["taskIds"])
            tg = pgr2.evaluate("""() => ({ yc: BANPICK.cast.compTags('Jayce'), mp: BANPICK.cast.compTags('Malphite'), jx: BANPICK.cast.compTags('Jinx'), dr: BANPICK.cast.compTags('Draven'), or: BANPICK.cast.compTags('Orianna') })""")
            ok("poke" in tg["yc"] and "engage" in tg["mp"] and "tank" in tg["mp"] and "scale" in tg["jx"] and "marksman" in tg["jx"] and "early" in tg["dr"] and "teamfight" in tg["or"],
               "조합 태그 — 역할군(engage/tank/marksman) + 구도(poke/scale/early/teamfight)")
            ok(len(r2errs) == 0, "조합 분석 콘솔 오류 0 %s" % r2errs[:2])
            pgr2.close()
            ctxr.close()

            # R-2 실제 done 재생 — poke 조합 3단 릴레이 · BGM 덕킹 35% → 복원 · 요청 파일
            ctxt = b.new_context(viewport={"width": 1600, "height": 900})
            pgt = ctxt.new_page()
            terrs = []
            treqs = []
            pgt.on("pageerror", lambda e: terrs.append("pageerror: " + str(e))[:200])
            pgt.on("console", lambda m: terrs.append("console: " + m.text) if m.type == "error" else None)
            pgt.on("request", lambda r: treqs.append(r.url) if "close_" in r.url else None)
            pgt.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgt.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgt.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgt.wait_for_timeout(500)
            pgt.evaluate("() => BANPICK.cast.stop()")
            if pgt.evaluate("() => BANPICK.bgm.audio().paused"):
                pgt.keyboard.press("a")
                pgt.wait_for_timeout(500)
            bt0 = pgt.evaluate("() => { const a = BANPICK.bgm.audio(); return { p: BANPICK.bgm.playing(), paused: a.paused, vol: a.volume, base: BANPICK.bgm.volume(), duck: BANPICK.cast.duck() }; }")
            ok(bt0["p"] and not bt0["paused"] and abs(bt0["vol"] - bt0["base"]) < 0.01, "BGM 재생 준비 (기본 볼륨 %.2f)" % bt0["vol"])
            pgt.evaluate("""() => {
              const st = BANPICK.state().sets[0];
              st.picks.blue = ["Jayce", "Nidalee", "Xerath", "Varus", "Karma"];
              st.picks.red = ["Zoe", "Ziggs", "Caitlyn", "Lux", "Zyra"];
              BANPICK.cast.trigger('done');
            }""")
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 2000), "done → Step1 캐스터 질문 시작")
            r1 = cast_state(pgt)
            ok(r1["id"] == "close_ask_gyeoul" and r1["cur"]["speaker"] == "ari" and pgt.evaluate("() => BANPICK.cast.queueIds()") == ["close_comp_poke", "close_start_s1"],
               "Step1 ari → '겨울 해설' 질문 (%s) · 큐 [close_comp_poke, close_start_s1]" % r1["id"])
            ok(cast_wait(pgt, "() => BANPICK.cast.duck() <= 0.36", 1500), "마무리 중계 시작 → BGM 덕킹 35%")
            r1b = cast_state(pgt)
            ok(abs(r1b["duck"] - 0.35) < 0.01 and abs(r1b["bgmV"] - bt0["base"] * 0.35) < 0.02, "덕킹 중 BGM 볼륨 = %.2f × 0.35 = %.3f" % (bt0["base"], r1b["bgmV"]))
            cast_finish(pgt)
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_comp_') === 0", 1500), "Step2 해설자 조합 분석 (%s)" % pgt.evaluate("() => BANPICK.cast.currentId()"))
            r2 = cast_state(pgt)
            ok(r2["id"] == "close_comp_poke" and r2["cur"]["speaker"] == "gyeoul" and r2["duck"] <= 0.36, "Step2 화자 gyeoul · poke 구도 멘트 · 덕킹 유지")
            cast_finish(pgt)
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_start_') === 0", 1500), "Step3 세트 개시 콜 (%s)" % pgt.evaluate("() => BANPICK.cast.currentId()"))
            r3 = cast_state(pgt)
            ok(r3["id"] == "close_start_s1" and r3["cur"]["speaker"] == "ari" and r3["duck"] <= 0.36, "Step3 ari · Bo1 = 1세트 개시 · 덕킹 유지")
            cast_finish(pgt)
            ok(cast_wait(pgt, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000), "마무리 중계 종료 → 덕킹 해제")
            r4 = cast_state(pgt)
            ok(abs(r4["bgmV"] - bt0["base"]) < 0.01, "BGM 볼륨 원래 %.2f 로 100%% 복귀 (%.3f)" % (bt0["base"], r4["bgmV"]))
            got_close = sorted(set(os.path.basename(u) for u in treqs if "/assets/banpick/voice/close_" in u))
            ok(got_close == ["close_ask_gyeoul.mp3", "close_comp_poke.mp3", "close_start_s1.mp3"], "3단 마무리 mp3 3개 실제 요청·재생 (%s)" % got_close)

            # R-3 피어리스 세트 번호 — 2세트 early 조합 → Step3 close_start_s2
            pgt.evaluate("""() => {
              const S = BANPICK.state();
              S.mode = 'fearless'; S.bo = 3; S.cur = 1;
              S.sets.push({ picks:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, bans:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, skips:{ blue:[false,false,false,false,false], red:[false,false,false,false,false] }, winner:null });
              const st = S.sets[1];
              st.picks.blue = ['Renekton','LeeSin','Zed','Draven','Pantheon'];
              st.picks.red = ['Darius','Elise','Talon','Kalista','XinZhao'];
              BANPICK.cast.stop();
              BANPICK.cast.trigger('done');
            }""")
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 2000), "2세트 done → Step1 시작")
            s2a = cast_state(pgt)
            ok(s2a["id"] == "close_ask_hee" and pgt.evaluate("() => BANPICK.cast.queueIds()") == ["close_comp_early", "close_start_s2"],
               "2세트 early 조합 → Step1 hee 질문 · 큐 [close_comp_early, close_start_s2]")
            cast_finish(pgt)
            cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_comp_') === 0", 1500)
            s2b = cast_state(pgt)
            ok(s2b["id"] == "close_comp_early" and s2b["cur"]["speaker"] == "hee", "Step2 hee · early 구도 멘트")
            cast_finish(pgt)
            cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_start_') === 0", 1500)
            s2c = cast_state(pgt)
            ok(s2c["id"] == "close_start_s2" and s2c["cur"]["speaker"] == "ari", "Step3 — 현재 세트(2세트)에 맞는 개시 콜 (%s)" % s2c["id"])
            cast_finish(pgt)
            cast_wait(pgt, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000)
            sv = pgt.evaluate("""() => {
              const S = BANPICK.state();
              const out = {};
              S.bo = 5; S.sets = []; for (let i=0;i<5;i++) S.sets.push({ picks:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, bans:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, skips:{ blue:[false,false,false,false,false], red:[false,false,false,false,false] }, winner:null });
              [0,1,3,4].forEach(c => { S.cur = c; out['s' + (c+1)] = BANPICK.cast.closePlan().startId; });
              return out;
            }""")
            ok(sv == {"s1": "close_start_s1", "s2": "close_start_s2", "s4": "close_start_s4", "s5": "close_start_s5"}, "Bo5 세트 번호별 Step3 매칭 (%s)" % sv)
            ok(len(terrs) == 0, "3단 마무리 재생 콘솔 오류 0 %s" % terrs[:2])
            pgt.close()
            ctxt.close()

            ctx.close()
            b.close()
    finally:
        srv.shutdown()

    print("ALL PASS" if not fails else "FAIL %d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
