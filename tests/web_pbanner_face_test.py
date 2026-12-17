# -*- coding: utf-8 -*-
"""🖼 개인전적 PC 배너(.pbanner) 회귀 테스트

2026-11-30 사장님 「세라핀 머리 잘림」 → 세로 기준 맨 위(center top)
2026-11-30 사장님 「챔피언 초상화 밑으로 다 짤려 어색」 → 배너가 히어로 카드 전체를 채우고
   지표 그리드는 별도 카드(.pstats)로 분리 — 카드 중간 절단선이 없어야 한다.

실제 index.html 을 열어 계산된 스타일·배치로 확인한다.

  A 세로 기준 — 배너는 카드를 위에서 자르지 않는다 (background-position 세로 0% · cover)
  B 표시 구간 계산 — 얼굴 top 이 그림 높이의 3~25% 인 챔피언들이 배너 안에 들어온다
  C 히어로 카드 = 배너 높이 (배너가 카드 끝까지 채운다) · 불투명도 0.4 · 페이드 마스크 · PC 압축판에서 카드 높이 240~300px
  D 배너·카드 끝 — 지표 그리드(.cmpbox)는 히어로 카드 밖 별도 카드(.pstats)에 있고,
    히어로 카드 안쪽 어디에도 가로로 뚝 자르는 효과 상자(height:300px 고정)가 없다
  E 모바일 360 — 머리 카드 높이만큼 배너가 차고, 이름이 카드 위쪽에 그대로
  F 페이지 스크립트 오류 0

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
ART_W, ART_H = 1215, 717

PROBE = """() => {
  let host=document.getElementById('probeHost');
  if(!host){host=document.createElement('div');host.id='probeHost';document.body.appendChild(host);}
  // 실제 renderPlayer 결과와 같은 뼈대: 히어로 카드(배너 + 프로필) + 별도 지표 카드(.pstats)
  host.innerHTML = `<div class="wrap">
    <div class="card hasbanner" style="margin-top:10px;position:relative">
      <div class="pbanner" style="background-image:url('data:image/gif;base64,R0lGODlhAQABAAAAACw=')"></div>
      <div class="ge-fx"><div class="ge-halo"></div><div class="ge-rays"></div><i></i></div>
      <div class="prof"><div class="profmain">
        <div class="pname"><button class="favbtn">★</button>테스트 <span class="ptag">#KR1</span></div>
        <div class="pchips pc-st"><span class="tier">마스터</span></div>
      </div>
      <div class="prof-bot"><button class="st-cta"><b>플레이스타일 자세히보기</b><small>세부 지표</small></button>
      <div class="sidecol"><div class="radarbox" style="height:220px">레이더</div><div class="ring" style="--p:50"><div class="inner"><b>50%</b><span>승률</span></div></div></div></div>
      </div>
    </div>
    <div class="card pstats"><div class="cmpbox"><div class="cmpbox-h"><b>클랜 상위 29%</b></div><div class="cmpgrid"><div class="cmp"><b class="cmp-v">1</b></div></div></div></div>
  </div>`;
  const card=host.querySelector('.card.hasbanner'), bn=host.querySelector('.pbanner');
  bn.getAnimations().forEach(a=>{ try{a.finish();}catch(e){} });   // 등장 애니메이션(pb-in) 끝값으로
  const cs=getComputedStyle(bn), cr=card.getBoundingClientRect();
  const rel=el=>{const r=el.getBoundingClientRect();return {top:Math.round(r.top-cr.top),left:Math.round(r.left-cr.left),w:Math.round(r.width),h:Math.round(r.height)};};
  const fx=card.querySelector('.ge-fx'), fcs=fx?getComputedStyle(fx):null;
  const out={
    cardW: Math.round(cr.width), cardH: Math.round(cr.height),
    banner: {top: rel(bn).top, left: rel(bn).left, w: bn.offsetWidth, h: bn.offsetHeight},
    bgPos: cs.backgroundPosition,
    bgSize: cs.backgroundSize,
    opacity: cs.opacity,
    mask: cs.maskImage || cs.webkitMaskImage || '',
    name: rel(host.querySelector('.pname')),
    chips: rel(host.querySelector('.pchips')),
    cta: rel(host.querySelector('.st-cta')),
    cmpInHero: !!card.querySelector('.cmpbox'),
    statsCard: !!host.querySelector('.card.pstats .cmpbox'),
    fx: fx?{h: Math.round(fx.getBoundingClientRect().height), inline: fx.style.height||'', mask:(fcs.maskImage||fcs.webkitMaskImage||'').includes('linear-gradient')}:null,
    profPadTop: getComputedStyle(host.querySelector('.prof')).paddingTop
  };
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()

    def open_page(width):
        pg = b.new_page(viewport={"width": width, "height": 1100})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(PAGE)
        pg.wait_for_function("typeof renderPlayer==='function'", timeout=30000)
        pg.wait_for_timeout(1000)   # 배너 등장 애니메이션(pb-in 0.8s) 끝난 뒤 잰다
        return pg, errs

    # ── PC 1440 ──────────────────────────────────────────────
    pg, errs = open_page(1440)
    m = pg.evaluate(PROBE)
    ok(not errs, "F PC 페이지 스크립트 오류 0 (%s)" % ("; ".join(errs[:2]) or "없음"))
    ok(950 <= m["cardW"] <= 1100, "A PC 카드 폭 %spx (넓은 화면)" % m["cardW"])
    pos = m["bgPos"].split()
    ok(len(pos) == 2 and pos[1] in ("0%", "top"), "A 배너 세로 기준이 맨 위 (%s)" % m["bgPos"])
    ok(pos[0] == "50%", "A 가로 기준은 가운데 그대로 (%s)" % m["bgPos"])
    ok(m["bgSize"] == "cover", "A background-size cover 그대로 (%s)" % m["bgSize"])
    ok(abs(m["banner"]["h"] - m["cardH"]) <= 3,
       "C 배너가 히어로 카드 전체를 채운다 (배너 %spx / 카드 %spx)" % (m["banner"]["h"], m["cardH"]))
    ok(abs(float(m["opacity"]) - 0.4) < 0.01, "C 배너 불투명도 %s 그대로" % m["opacity"])
    ok("linear-gradient" in m["mask"], "C 배너 페이드 마스크 붙어 있음")
    # 🧱 [2026-12-01 사장님 「쓸데없이 챔피언 이미지만 대문짝만하다」] PC 히어로를 압축 — 위 여백 178 → 80px,
    #    오른쪽 레이더·도넛을 가로로 세워 카드 높이를 240~300px 대로. 배너는 여전히 카드 전체를 채운다.
    ok(m["profPadTop"] == "80px", "C 닉네임 위 여백이 압축판(80px)이다 (%s)" % m["profPadTop"])
    ok(m["name"]["top"] >= 80 and m["name"]["top"] < m["cardH"] - 100,
       "C 닉네임은 위 여백(80px) 아래·카드 하단부에 얹힌다 (y=%spx / 카드 %s)" % (m["name"]["top"], m["cardH"]))
    # 📐 [2026-12-18 사장님 시안 C] 레이더·도넛이 아트 띠에 겹치지 않고 맨 아래 줄(.prof-bot)로 내려가 카드가 그만큼 길어졌다(의도) — 상한만 지킨다
    ok(360 <= m["cardH"] <= 460, "C 히어로 카드 높이 (카드 %spx · 시안 C: 아트 띠 + 이름·칩 + 버튼·레이더·도넛 한 줄)" % m["cardH"])
    ok(m["banner"]["top"] <= 2 and m["banner"]["left"] <= 2 and abs(m["banner"]["w"] - m["cardW"]) <= 4,
       "C 배너가 카드 안쪽 모서리(테두리 1px)를 덮는다 (%s / 카드 폭 %s)" % (m["banner"], m["cardW"]))
    ok(m["chips"]["top"] > m["name"]["top"], "C 칩 줄은 닉네임 아래 (y=%spx)" % m["chips"]["top"])
    ok(m["cta"]["top"] > m["name"]["top"] and m["cta"]["top"] < m["cardH"],
       "C 자세히보기 버튼이 히어로 카드 안 (y=%s / 카드 %s)" % (m["cta"]["top"], m["cardH"]))
    ok(m["fx"] and abs(m["fx"]["h"] - m["cardH"]) <= 3,
       "D 연출 상자(.ge-fx)도 카드 높이만큼 (h=%s / 카드 %s) — 300px 고정이면 가로 절단선" % (m["fx"] and m["fx"]["h"], m["cardH"]))
    ok(m["fx"] and m["fx"]["mask"], "D 연출 상자 아래쪽이 페이드 마스크로 끝난다")
    ok(not m["cmpInHero"], "D 지표 그리드(.cmpbox)가 히어로 카드 안에 없다")
    ok(m["statsCard"], "D 지표 그리드는 별도 카드(.card.pstats)에 있다")

    # B 얼굴이 잘리지 않는가 — 그림이 상자에 어떻게 얹혔는지 계산
    scale = max(m["cardW"] / ART_W, m["banner"]["h"] / ART_H)
    artPxH = ART_H * scale                      # cover 로 커진 그림 높이
    py = float(pos[1].replace("%", "")) if pos[1] not in ("top",) else 0.0
    cutTop = (artPxH - m["banner"]["h"]) * py / 100.0   # 그림 위에서 잘려 나간 px
    ok(abs(cutTop) < 0.5, "A 그림을 위에서 자르지 않는다 (잘림 %spx · 그림 높이 %spx / 상자 %spx)"
       % (round(cutTop, 1), round(artPxH), m["banner"]["h"]))
    bad = ["%s(%.0fpx)" % (kor, f * artPxH - cutTop) for kor, f in FACE_TOP.items() if f * artPxH - cutTop < 1]
    ok(not bad, "B 얼굴 top 3~25%% 챔피언 모두 위에서 잘리지 않음 %s" % (bad or "(%d명)" % len(FACE_TOP)))
    # 예전 값(center 30% + 상자 270px)이었다면 잘렸을 것 — 회귀 방지용 대조
    old_art = ART_H * max(m["cardW"] / ART_W, 270 / ART_H)
    old_cut = (old_art - 270) * 0.30
    cut_old = [kor for kor, f in FACE_TOP.items() if f * old_art - old_cut < 1]
    ok(len(cut_old) >= 3, "A (대조) 예전 center 30%% 였다면 %d명이 잘렸다 — 지금은 0명" % len(cut_old))
    pg.close()

    # ── 모바일 360 ────────────────────────────────────────────
    pg, errs = open_page(360)
    m = pg.evaluate(PROBE)
    ok(not errs, "F 모바일 페이지 스크립트 오류 0 (%s)" % ("; ".join(errs[:2]) or "없음"))
    ok(abs(m["banner"]["h"] - m["cardH"]) <= 3,
       "E 모바일도 머리 카드 높이만큼 배너 (배너 %spx / 카드 %spx)" % (m["banner"]["h"], m["cardH"]))
    ok(m["profPadTop"] == "0px" and m["name"]["top"] < 40,
       "E 모바일은 이름이 배너 위쪽에 그대로 (위 여백 %s · y=%spx)" % (m["profPadTop"], m["name"]["top"]))
    ok(m["name"]["left"] < m["cardW"], "E 모바일 카드 안 (카드 폭 %s)" % m["cardW"])
    ok(m["fx"] and abs(m["fx"]["h"] - m["cardH"]) <= 3,
       "E 모바일 연출 상자도 카드 높이 (h=%s / 카드 %s)" % (m["fx"] and m["fx"]["h"], m["cardH"]))
    pg.close()
    b.close()

print()
if fails:
    print("FAIL %d건" % len(fails)); sys.exit(1)
print("ALL PASS")
