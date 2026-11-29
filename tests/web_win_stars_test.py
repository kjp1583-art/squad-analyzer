# -*- coding: utf-8 -*-
"""⭐ 프로필 카드 우승 황금별 · 파이널 MVP 특별 별 (2026-11-30 사장님
   「십이귀월 마크 생기는 곳 옆에 멸망전·점수전 우승 횟수만큼 고급스러운 황금색 별」 · 「파이널mvp를 받으면 특별한 별」)

실제 `index.html` 을 열고 집계를 가짜로 세운 뒤 kzWinCounts/winStarsHtml 을 확인한다.

  A 세는 출처 — 멸망전(MYEOL).wins + 점수전(CAREER '점수전' 행) / 0이면 별 없음
  B 파이널 MVP — MYEOL_FINALS_MVPS 별칭 대조(망무새). 일반 우승과 함께면 특별한 별이 앞
  C 툴팁 — 파이널 MVP·멸망전·점수전 내역이 한 줄에
  D 배치 — 상단 배지 줄(.kz-toprow)에 엠블럼과 나란히 서고, 이름(.pname)을 덮지 않는다

  LD_LIBRARY_PATH=/workspace/work/pwlibs/root/usr/lib/x86_64-linux-gnu python3 tests/web_win_stars_test.py
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "file://" + os.path.join(os.path.dirname(HERE), "index.html")

fails = []
def ok(c, m):
    print(("  ok   " if c else "  FAIL ") + m)
    if not c: fails.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_function("typeof winStarsHtml==='function' && typeof kzWinCounts==='function'", timeout=30000)

    ok(not errs, "페이지 스크립트 오류 0 (%s)" % ("; ".join(errs[:2]) or "없음"))

    # 집계 가짜 세팅
    pg.evaluate("""() => {
      MYEOL = new Map([["테스트우승", {name:"테스트우승", wins:2}], ["테스트엠브이피", {name:"테스트엠브이피", wins:1}]]);
      CAREERS = [
        {title:"제3회 점수전 우승", name:"테스트우승", riot:"", date:"2026-05-01", cur:false},
        {title:"제4회 점수전 우승", name:"테스트우승", riot:"", date:"2026-06-01", cur:true},
        {title:"제2회 멸망전 우승", name:"테스트엠브이피", riot:"", date:"2026-04-01", cur:false}
      ];
    }""")

    # A 세는 출처
    c = pg.evaluate("kzWinCounts('테스트우승')")
    ok(c == {"mv": 0, "mw": 2, "jw": 2, "total": 4}, "A 멸망전 2 + 점수전 2 = 총 4 (%s)" % c)
    ok(pg.evaluate("winStarsHtml('아무도없는사람')") == "", "A 기록 없는 선수는 별 없음(빈 문자열)")
    h = pg.evaluate("winStarsHtml('테스트우승')")
    ok(h.count('class="kz-star win"') == 4 and h.count("kz-star mvp") == 0, "A 별 4개 · MVP 별 0개")
    ok("멸망전 우승 2회 · 점수전 우승 2회 (우승 총 4회)" in h, "C 툴팁에 멸망전·점수전 내역")
    ok("우승 4회" in h, "A 캡션에 총 우승 횟수")

    # B 파이널 MVP — 실제 보관 기록(망무새 = 제9회 파이널 MVP)
    c = pg.evaluate("kzWinCounts('망무새')")
    ok(c["mv"] == 1, "B 망무새 파이널 MVP 1회 (%s)" % c)
    h = pg.evaluate("winStarsHtml('망무새')")
    ok("파이널 MVP 1회" in h, "C 툴팁에 파이널 MVP 내역")
    first = h.find('class="kz-star mvp"'); win = h.find('class="kz-star win"')
    ok(first >= 0 and (win < 0 or first < win), "B 특별한 별이 일반 우승 별보다 앞 (mvp@%s win@%s)" % (first, win))

    # B-2 우승 + MVP 동시 보유자 모양(가짜 주입)
    h = pg.evaluate("""() => {
      const _n = "테스트엠브이피";
      MYEOL_FINALS_MVPS.push({title:"멸망전 파이널 MVP", name:_n, riot:"", date:"2026-11-29 (제10회)", note:"시험"});
      const out = winStarsHtml(_n);
      MYEOL_FINALS_MVPS.pop();
      return out;
    }""")
    ok(h.count('class="kz-star mvp"') == 1 and h.count('class="kz-star win"') == 1, "B 우승 1 + MVP 1 = 별 2개")
    ok(h.find('class="kz-star mvp"') < h.find('class="kz-star win"'), "B MVP 별이 맨 앞")

    # D 실제 카드에 넣어 배치 확인 — 엠블럼(가짜 132x121) 옆에 별이 겹치지 않고, 이름을 덮지 않는다
    layout = pg.evaluate("""() => {
      const host = document.createElement("div");
      host.className = "card hasbanner";
      host.style.cssText = "position:relative;width:900px;margin:20px;padding:18px";
      host.innerHTML = '<div class="pbanner" style="background-image:none"></div>'
        + '<div class="kz-toprow"><div class="kizuki-emblem up"><svg viewBox="0 0 140 128" width="132" height="121"></svg><div class="kz-cap">십이귀월 · 상현</div></div>'
        + winStarsHtml("테스트엠브이피") + '</div>'
        + '<div class="prof profemb"><div class="profmain"><div class="pname">이름 테스트</div></div></div>';
      document.body.appendChild(host);
      const r = el => el.getBoundingClientRect();
      const hr = r(host);
      const row = r(host.querySelector(".kz-toprow"));
      const em = r(host.querySelector(".kizuki-emblem"));
      const st = r(host.querySelector(".kz-stars"));
      const nm = r(host.querySelector(".pname"));
      const out = {emRight: em.right, stLeft: st.left, rowTop: row.top - hr.top, rowBottom: row.bottom - hr.top, nameTop: nm.top - hr.top,
                   overlapXN: Math.max(0, Math.min(em.right, st.right) - Math.max(em.left, st.left)),
                   gaps: Math.round(st.left - em.right), starW: Math.round(st.width)};
      host.remove();
      return out;
    }""")
    ok(layout["gaps"] >= 8, "D 엠블럼과 별 사이 간격 %spx (겹침 0)" % layout["gaps"])
    ok(layout["rowBottom"] <= layout["nameTop"], "D 배지 줄이 이름을 덮지 않음 (배지 %s ≤ 이름 %s)" % (layout["rowBottom"], layout["nameTop"]))
    ok(layout["rowTop"] < 40, "D 배지 줄이 카드 상단 중앙(엠블럼 자리)에 있음 (top %s)" % layout["rowTop"])

    # D-2 엠블럼 없이 별만 — 같은 상단 중앙에 선다
    lay2 = pg.evaluate("""() => {
      const host = document.createElement("div");
      host.className = "card"; host.style.cssText = "position:relative;width:900px;margin:20px;padding:18px";
      host.innerHTML = '<div class="kz-toprow">' + winStarsHtml("테스트우승") + '</div>'
        + '<div class="prof"><div class="profmain"><div class="pname">이름 테스트</div></div></div>';
      document.body.appendChild(host);
      const hr = host.getBoundingClientRect(), sr = host.querySelector(".kz-stars").getBoundingClientRect();
      const nm = host.querySelector(".pname").getBoundingClientRect();
      const out = {centerOff: Math.round((sr.left + sr.width / 2) - (hr.left + hr.width / 2)),
                   top: Math.round(sr.top - hr.top), nameTop: Math.round(nm.top - hr.top), stars: host.querySelectorAll(".kz-star").length};
      host.remove(); return out;
    }""")
    ok(abs(lay2["centerOff"]) <= 2, "D 엠블럼 없는 선수도 상단 중앙 정렬 (오프셋 %spx)" % lay2["centerOff"])
    ok(lay2["top"] < 40 and lay2["nameTop"] > lay2["top"], "D 별이 이름 위 여백에 놓임 (별 %s · 이름 %s)" % (lay2["top"], lay2["nameTop"]))

    b.close()

print()
if fails:
    print("FAIL %d건" % len(fails)); sys.exit(1)
print("ALL PASS")
