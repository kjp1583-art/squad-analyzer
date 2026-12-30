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
"""
import os
import re
import sys
import threading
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


def ok(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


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
            ctx.close()
            b.close()
    finally:
        srv.shutdown()

    print("ALL PASS" if not fails else "FAIL %d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
