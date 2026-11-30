# -*- coding: utf-8 -*-
"""🖼 개인전적 PC 배너(.pbanner) 얼굴 잘림 회귀 테스트 (2026-11-30 사장님 「세라핀 머리 잘림」 제보)

실제 index.html 을 열어 계산된 스타일·배치로 확인한다.

  A 세로 기준 — PC(카드 폭 ~1016px)에서 그림을 위에서 자르지 않는다 (background-position 세로 0%)
    · 그림(스플래시 1215x717)이 cover 로 폭에 맞춰 커지면 높이 599px, 상자 270px → 위에서 330px 가 남는다
    · 30% 였을 때는 그림 위쪽 16%가 잘려 세라핀(얼굴 top 12%)·아리·조이 같은 챔피언 머리가 잘렸다
  B 표시 구간 계산 — 얼굴 top 이 그림 높이의 3~20% 인 챔피언들이 모두 배너 안(화면 y ≥ 0)에 들어온다
  C 다른 요소 그대로 — 닉네임·칩·비교박스 위치와 배너 높이·불투명도·페이드 마스크는 예전 값 그대로
  D 모바일 360 — cover 가 세로에 맞춰져 세로 위치가 영향이 없다(그림 높이 = 상자 높이), 배치도 그대로
  E 페이지 스크립트 오류 0

  LD_LIBRARY_PATH=/workspace/work/pwlibs/root/usr/lib/x86_64-linux-gnu python3 tests/web_pbanner_face_test.py
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "file://" + os.path.join(os.path.dirname(HERE), "index.html")

fails = []
def ok(c, m):
    print(("  ok   " if c else "  FAIL ") + m)
    if not c:
        fails.append(m)

# 얼굴 top — ddragon 스플래시(1215x717)에서 YuNet 으로 잰 값(비율). 여러 챔피언 중 위쪽에 얼굴이 있는 축.
FACE_TOP = {"세라핀": 0.121, "아리": 0.173, "조이": 0.036, "럭스": 0.199, "다리우스": 0.033, "애니": 0.247}
CARD_W = 1016          # 1440 화면에서 .wrap(1080) - 좌우 여백 → 카드 폭
BANNER_H = 270
ART_W, ART_H = 1215, 717

with sync_playwright() as p:
    b = p.chromium.launch()

    def open_page(width):
        pg = b.new_page(viewport={"width": width, "height": 1100})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(PAGE)
        pg.wait_for_function("typeof renderPlayer==='function'", timeout=30000)
        return pg, errs

    def card_metrics(pg):
        """개인전적 상단 카드와 같은 구조를 만들어 계산된 값·배치를 잰다."""
        return pg.evaluate("""() => {
          let host=document.getElementById('probeHost');
          if(!host){host=document.createElement('div');host.id='probeHost';document.body.appendChild(host);}
          host.innerHTML = `<div class="wrap"><div class="card hasbanner" style="margin-top:10px;position:relative">
            <div class="pbanner" style="background-image:url('data:image/gif;base64,R0lGODlhAQABAAAAACw=')"></div>
            <div class="prof"><div class="profmain">
              <div class="pname"><button class="favbtn">★</button>테스트 <span class="ptag">#KR1</span></div>
              <div class="pchips pc-st"><span class="tier">마스터</span></div>
              <div class="cmpbox"><div class="cmpbox-h"><b>스탯 요약</b></div></div>
            </div></div></div></div>`;
          const card=host.querySelector('.card'), bn=host.querySelector('.pbanner');
          bn.getAnimations().forEach(a=>{ try{a.finish();}catch(e){} });   // 등장 애니메이션(pb-in) 끝값으로
          const cs=getComputedStyle(bn), cr=card.getBoundingClientRect();
          const rel=el=>{const r=el.getBoundingClientRect();return {top:Math.round(r.top-cr.top),left:Math.round(r.left-cr.left),w:Math.round(r.width),h:Math.round(r.height)};};
          const out={
            cardW: Math.round(cr.width),
            banner: {top: rel(bn).top, left: rel(bn).left, w: bn.offsetWidth, h: bn.offsetHeight},
            bgPos: cs.backgroundPosition,
            bgSize: cs.backgroundSize,
            opacity: cs.opacity,
            mask: cs.maskImage || cs.webkitMaskImage || '',
            name: rel(host.querySelector('.pname')),
            chips: rel(host.querySelector('.pchips')),
            cmpbox: rel(host.querySelector('.cmpbox')),
            profPadTop: cs.paddingTop
          };
          out.profPadTop = getComputedStyle(host.querySelector('.prof')).paddingTop;
          return out;
        }""")

    # ── PC 1440 ──────────────────────────────────────────────
    pg, errs = open_page(1440)
    pg.wait_for_timeout(1000)   # 배너 등장 애니메이션(pb-in 0.8s) 끝난 뒤 잰다
    m = card_metrics(pg)
    ok(not errs, "E PC 페이지 스크립트 오류 0 (%s)" % ("; ".join(errs[:2]) or "없음"))
    ok(950 <= m["cardW"] <= 1100, "A PC 카드 폭 %spx (넓은 화면)" % m["cardW"])
    pos = m["bgPos"].split()
    ok(len(pos) == 2 and pos[1] in ("0%", "top"), "A 배너 세로 기준이 맨 위 (%s)" % m["bgPos"])
    ok(pos[0] == "50%", "A 가로 기준은 가운데 그대로 (%s)" % m["bgPos"])
    ok(m["bgSize"] == "cover", "A background-size cover 그대로 (%s)" % m["bgSize"])
    ok(m["banner"]["h"] == BANNER_H, "C 배너 높이 %spx 그대로" % m["banner"]["h"])
    ok(abs(float(m["opacity"]) - 0.4) < 0.01, "C 배너 불투명도 %s 그대로" % m["opacity"])
    ok("linear-gradient" in m["mask"], "C 페이드 마스크 그대로 붙어 있음")
    ok(m["profPadTop"] == "178px", "C 닉네임 위 여백 178px 그대로 (%s)" % m["profPadTop"])
    ok(abs(m["name"]["top"] - 195) <= 1, "C 닉네임 위치 y=%spx 그대로(194~195)" % m["name"]["top"])
    ok(m["cmpbox"]["top"] > m["name"]["top"], "C 비교박스가 닉네임 아래 (y=%s)" % m["cmpbox"]["top"])

    # B 얼굴이 잘리지 않는가 — 그림이 상자에 어떻게 얹혔는지 계산
    scale = max(m["cardW"] / ART_W, BANNER_H / ART_H)
    artPxH = ART_H * scale                      # cover 로 커진 그림 높이
    overflow = artPxH - BANNER_H                # 상자보다 큰 만큼(세로로 잘려 나가는 총량)
    py = float(pos[1].replace("%", "")) if pos[1] not in ("top",) else 0.0
    cutTop = overflow * py / 100.0              # 그림 위에서 잘려 나간 px
    ok(abs(cutTop) < 0.5, "A 그림을 위에서 자르지 않는다 (잘림 %spx · 그림 높이 %spx / 상자 %spx)"
       % (round(cutTop, 1), round(artPxH), BANNER_H))
    bad = []
    for kor, f in FACE_TOP.items():
        y = f * artPxH - cutTop                 # 얼굴 top 이 배너 안에서 놓이는 y
        if y < 1:
            bad.append("%s(%.0fpx)" % (kor, y))
    ok(not bad, "B 얼굴 top 3~25%% 챔피언 모두 위에서 잘리지 않음 %s" % (bad or "(%d명)" % len(FACE_TOP)))
    # 예전 값(30%)이었다면 잘렸을 것 — 회귀 방지용 대조
    old_cut = overflow * 0.30
    cut_now = [kor for kor, f in FACE_TOP.items() if f * artPxH - old_cut < 1]
    ok(len(cut_now) >= 3, "A (대조) 예전 center 30%% 였다면 %d명이 잘렸다 — 지금은 0명" % len(cut_now))
    pg.close()

    # ── 모바일 360 ────────────────────────────────────────────
    pg, errs = open_page(360)
    pg.wait_for_timeout(1000)
    m = card_metrics(pg)
    ok(not errs, "E 모바일 페이지 스크립트 오류 0 (%s)" % ("; ".join(errs[:2]) or "없음"))
    ok(m["banner"]["h"] == BANNER_H, "D 모바일 배너 높이 %spx 그대로" % m["banner"]["h"])
    ok(m["profPadTop"] == "0px" and m["name"]["top"] < 40,
       "D 모바일은 이름이 배너 위쪽에 그대로 (위 여백 %s · y=%spx)" % (m["profPadTop"], m["name"]["top"]))
    ok(m["name"]["left"] < m["cardW"], "D 모바일 카드 안 (카드 폭 %s)" % m["cardW"])
    # 모바일은 cover 가 세로에 맞춰진다 → 세로 위치 값이 결과를 바꾸지 않는다
    ok(m["cardW"] / ART_W < BANNER_H / ART_H, "D 모바일은 세로 기준으로 맞춰짐(세로 위치 무관) 카드 %s" % m["cardW"])
    pg.close()
    b.close()

print()
if fails:
    print("FAIL %d건" % len(fails)); sys.exit(1)
print("ALL PASS")
