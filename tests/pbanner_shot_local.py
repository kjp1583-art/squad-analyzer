# -*- coding: utf-8 -*-
"""개인전적 프로필 머리 카드(.card.hasbanner) 배너 검증 — 로컬 index.html 실제 렌더.

정적 서버 없이 page.route 로 저장소 파일을 그대로 내려 준다(외부 CDN 은 그대로 통과).

  LD_LIBRARY_PATH=/workspace/work/pwlibs/root/usr/lib/x86_64-linux-gnu \
  python3 tests/pbanner_shot_local.py [출력폴더] [라벨]
"""
import os, sys, json, urllib.parse, mimetypes
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/output/banner_split_fix/local"
LABEL = sys.argv[2] if len(sys.argv) > 2 else "cur"
os.makedirs(OUT, exist_ok=True)
BASE = "https://squad.local/"

PLAYERS = [
    ("맛동산장인 유미#Teana", "golden"),
    ("옴팡이#옴팡지게", "seraphine"),
]


def serve(route):
    url = route.request.url
    if not url.startswith(BASE):
        return route.continue_()
    rel = urllib.parse.unquote(url[len(BASE):].split("?")[0].split("#")[0])
    if rel in ("", "/"):
        rel = "index.html"
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path):
        return route.fulfill(status=404, body="not found")
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    if path.endswith(".json"):
        ctype = "application/json; charset=utf-8"
    if path.endswith(".html"):
        ctype = "text/html; charset=utf-8"
    return route.fulfill(status=200, path=path, content_type=ctype)


def probe(pg):
    return pg.evaluate("""() => {
      const card=document.querySelector('.card.hasbanner');
      const bn=card.querySelector('.pbanner');
      const r=card.getBoundingClientRect(), b=bn.getBoundingClientRect();
      const out={cardH:Math.round(r.height),cardW:Math.round(r.width),
                 bannerTop:Math.round(b.top-r.top),bannerH:Math.round(b.height),
                 bgSize:getComputedStyle(bn).backgroundSize,
                 bgPos:getComputedStyle(bn).backgroundPosition,
                 build:(typeof BUILD_ID!=='undefined'?BUILD_ID:'')};
      const fx=card.querySelector('.ge-fx,.kzp-fx');
      out.fx=fx?{cls:fx.className,h:Math.round(fx.getBoundingClientRect().height)}:null;
      const cb=card.querySelector('.cmpbox');
      out.cmpTop=cb?Math.round(cb.getBoundingClientRect().top-r.top):null;
      return out;
    }""")


res = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for vw, vh, tag in ((1440, 1100, "pc"), (360, 780, "mo")):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("**/*", serve)
        for name, slug in PLAYERS:
            url = BASE + "index.html#p/" + urllib.parse.quote(name, safe="")
            pg.goto(url)
            try:
                pg.wait_for_selector(".card.hasbanner", timeout=90000)
                pg.wait_for_function("""() => {
                  const b=document.querySelector('.card.hasbanner .pbanner');
                  return b && getComputedStyle(b).backgroundImage.includes('http')
                        && b.getAnimations().every(a=>a.playState==='finished');
                }""", timeout=60000)
            except Exception as e:
                print("wait fail", name, tag, e)
            pg.wait_for_timeout(1200)
            info = probe(pg)
            info.update({"player": name, "tag": tag, "vw": vw, "errs": errs[:3]})
            card = pg.locator(".card.hasbanner")
            path = os.path.join(OUT, "%s_%s_%s_card.png" % (LABEL, tag, slug))
            card.screenshot(path=path)
            info["shot_card"] = path
            if tag == "pc":
                full = os.path.join(OUT, "%s_%s_%s_top.png" % (LABEL, tag, slug))
                pg.screenshot(path=full)
                info["shot_view"] = full
            res.append(info)
            print(json.dumps(info, ensure_ascii=False))
        ctx.close()
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1))
