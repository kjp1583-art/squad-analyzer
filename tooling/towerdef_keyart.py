#!/usr/bin/env python3
"""🎴 스쿼드 타워디펜스 키아트(첫 화면 그림) 조립 — 게임에 이미 들어 있는 일러스트(OpenAI 이미지로 뽑은 것)와 실제 게임 화면을 겹쳐 만든다.
사용: python3 tooling/towerdef_keyart.py <게임 화면 png(1920x1080)> towerdef_godot/keyart/ka.webp
  게임 화면은: godot --path godot/towerdef --rendering-driver opengl3 --resolution 1920x1080 -- --auto --fast --seed=3 --diff=0 --shot=40:/tmp/play.png (xvfb-run)
2026-12-14: 이 세션은 OpenAI 이미지 API 에 못 닿아서 새 그림 대신 조립본으로 만들었다 — API 가 되면 이 그림을 새 일러스트로 바꿔도 된다."""
import sys, os, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'godot', 'towerdef', 'assets', 'img')
FONT = os.path.join(ROOT, 'godot', 'towerdef', 'assets', 'font', 'Pretendard-Bold.subset.woff2')
W, H = 2160, 1214

def sp(name, size, flip=False, glow=None):
    im = Image.open(os.path.join(IMG, name + '.webp')).convert('RGBA')
    im = im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    pad = size // 4   # 빛·그림자가 그림 틀에서 잘려 네모로 보이지 않게 둘레를 비운다
    o = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2)); o.alpha_composite(im, (pad, pad))
    return o

def shadow(canvas, im, x, y, r=18, a=170, col=(0, 0, 0)):
    m = im.split()[3].filter(ImageFilter.GaussianBlur(r))
    sh = Image.new('RGBA', im.size, col + (0,)); sh.putalpha(m.point(lambda v: v * a // 255))
    canvas.alpha_composite(sh, (x + 8, y + 14))

def put(canvas, name, size, cx, by, flip=False, glow=None):
    im = sp(name, size, flip)
    x, y = int(cx - im.width / 2), int(by - im.height + size // 4)
    if glow:
        m = im.split()[3].filter(ImageFilter.GaussianBlur(size // 10))
        g = Image.new('RGBA', im.size, glow + (0,)); g.putalpha(m.point(lambda v: min(255, v * 2)))
        canvas.alpha_composite(g, (x, y))
    shadow(canvas, im, x, y)
    canvas.alpha_composite(im, (x, y))

def main(play, out):
    bg = Image.open(play).convert('RGB').crop((0, 0, 1310, 1080))   # 지도 부분만
    s = max(W / bg.width, H / bg.height); bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    bg = bg.filter(ImageFilter.GaussianBlur(7)); bg = ImageEnhance.Brightness(bg).enhance(.55); bg = ImageEnhance.Color(bg).enhance(1.25)
    c = bg.convert('RGBA')
    # 노을빛(왼쪽 위 = 적이 오는 쪽) + 아래쪽 어둡게
    ov = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(ov)
    for i in range(H):
        t = i / H; d.line([(0, i), (W, i)], fill=(255, 110, 30, int(110 * (1 - t) ** 2)))
    c.alpha_composite(ov)
    ov = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(ov)
    for k in range(60):
        r = 1500 - k * 20; d.ellipse((-r // 2 - 200, -r // 2 - 200, r // 2 + 200, r // 2 - 100), fill=(255, 150, 60, 3))
    c.alpha_composite(ov.filter(ImageFilter.GaussianBlur(40)))
    vg = Image.new('L', (W, H), 0); dv = ImageDraw.Draw(vg)
    for k in range(40):
        dv.rectangle((k * 14, k * 9, W - k * 14, H - k * 9), outline=int(200 * (1 - k / 40)), width=14)
    dark = Image.new('RGBA', (W, H), (8, 6, 14, 255)); dark.putalpha(vg.filter(ImageFilter.GaussianBlur(30)))
    c.alpha_composite(dark)
    # 적: 보스(뒤) + 졸개 행렬(왼쪽)
    put(c, 'boss_sr', 620, 470, 900, glow=(200, 40, 60))
    put(c, 'mob_golem', 330, 250, 1130)
    put(c, 'mob_mage', 260, 620, 1060)
    put(c, 'mob_goblin', 300, 470, 1180)
    put(c, 'mob_slime', 230, 140, 1200)
    put(c, 'mob_slime', 190, 770, 1190)
    # 가운데 번개 — 맞붙는 선
    lt = Image.new('RGBA', (W, H)); dl = ImageDraw.Draw(lt)
    pts = [(1050, 220), (1000, 470), (1090, 520), (1020, 820), (1110, 860), (1060, 1214)]
    dl.ellipse((880, 520, 1220, 1260), fill=(255, 190, 80, 150))
    c.alpha_composite(lt.filter(ImageFilter.GaussianBlur(90)))
    # 우리 편: 5 포지션 + 가운데 브장신
    for nm, sz, cx, by in [('pos_sup', 290, 2010, 840), ('pos_mid', 300, 1700, 800), ('pos_jg', 300, 1380, 840),
                           ('pos_ad', 330, 1880, 1190), ('pos_top', 360, 1300, 1200)]:
        put(c, nm, sz, cx, by, flip=nm in ('pos_ad',), glow=(255, 210, 90))
    put(c, 'hero_brj', 400, 1600, 1214, glow=(255, 230, 120))
    # 제목
    f = ImageFont.truetype(FONT, 250); f2 = ImageFont.truetype(FONT, 82)
    title = '스쿼드 타워디펜스'; sub = 'SQUAD TOWER DEFENSE'
    tl = Image.new('RGBA', (W, H)); dt = ImageDraw.Draw(tl)
    fs = 250
    while dt.textlength(title, font=f) > W - 160 and fs > 120:   # 긴 이름은 글자를 줄여 가로에 맞춘다
        fs -= 6; f = ImageFont.truetype(FONT, fs)
    tw = dt.textlength(title, font=f); tx, ty = (W - tw) / 2, 40 + (250 - fs) // 2
    for k, col in [(36, (90, 20, 0, 255)), (20, (255, 120, 20, 255))]:
        dt.text((tx, ty + 14), title, font=f, fill=col, stroke_width=k, stroke_fill=col)
    gl = tl.filter(ImageFilter.GaussianBlur(26)); c.alpha_composite(gl); c.alpha_composite(tl)
    tl = Image.new('RGBA', (W, H)); dt = ImageDraw.Draw(tl)
    dt.text((tx, ty), title, font=f, fill=(255, 238, 150, 255), stroke_width=12, stroke_fill=(70, 18, 0, 255))
    gr = Image.new('RGBA', (W, H)); dg = ImageDraw.Draw(gr)
    for i in range(330):
        t = i / 330; dg.line([(0, ty + i), (W, ty + i)], fill=(255, int(250 - 120 * t), int(170 - 150 * t), 255))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text((tx, ty), title, font=f, fill=255)
    c.alpha_composite(tl); gr.putalpha(m); c.alpha_composite(gr)
    sw = dt.textlength(sub, font=f2)
    ImageDraw.Draw(c).text(((W - sw) / 2, ty + 300), sub, font=f2, fill=(255, 245, 220, 255), stroke_width=8, stroke_fill=(50, 14, 0, 255))
    c = c.convert('RGB').resize((1080, 607), Image.LANCZOS)
    c.save(out, quality=86, method=6); print(out, os.path.getsize(out))

if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
