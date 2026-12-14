#!/usr/bin/env python3
"""🏰 스쿼드 타워디펜스 홍보 그림 — 사이트 우측 레일 세로 배너(320x1200 자리)와 첫 접속 팝업(760x570) 조립.
사용: python3 tooling/towerdef_promo.py   → img/towerdef_promo_tall.webp · img/towerdef_promo.webp
게임에 이미 들어 있는 일러스트(godot/towerdef/assets/img)와 키아트(towerdef_godot/keyart/ka.webp)를 겹쳐 만든다.
2026-12-14 사장님 「웹 메인화면 우측 브장신키우기 배너 제거하고 그 자리에 스쿼드타워디펜스 광고배너 · 웹 접속 시 팝업창도 초기 1회」"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'godot', 'towerdef', 'assets', 'img')
FONT = os.path.join(ROOT, 'godot', 'towerdef', 'assets', 'font', 'Pretendard-Bold.subset.woff2')
KA = os.path.join(ROOT, 'towerdef_godot', 'keyart', 'ka.webp')


def font(sz): return ImageFont.truetype(FONT, sz)


def sp(name, size, flip=False):
    im = Image.open(os.path.join(IMG, name + '.webp')).convert('RGBA')
    im = im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    pad = size // 4
    o = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2)); o.alpha_composite(im, (pad, pad))
    return o


def put(c, name, size, cx, by, flip=False, glow=None):
    im = sp(name, size, flip)
    x, y = int(cx - im.width / 2), int(by - im.height + size // 4)
    a = im.split()[3]
    if glow:
        g = Image.new('RGBA', im.size, glow + (0,)); g.putalpha(a.filter(ImageFilter.GaussianBlur(size // 10)).point(lambda v: min(255, v * 2)))
        c.alpha_composite(g, (x, y))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 170 // 255))
    c.alpha_composite(sh, (x + 6, y + 12)); c.alpha_composite(im, (x, y))


def bg_from_keyart(W, H, box):
    """키아트 가운데(지도 부분)를 흐리게 깔고 노을빛 + 어두운 테두리."""
    ka = Image.open(KA).convert('RGB').crop(box)
    s = max(W / ka.width, H / ka.height); ka = ka.resize((int(ka.width * s) + 1, int(ka.height * s) + 1), Image.LANCZOS)
    ka = ka.crop(((ka.width - W) // 2, (ka.height - H) // 2, (ka.width - W) // 2 + W, (ka.height - H) // 2 + H))
    ka = ka.filter(ImageFilter.GaussianBlur(10)); ka = ImageEnhance.Brightness(ka).enhance(.42)
    c = ka.convert('RGBA')
    ov = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(ov)
    for i in range(H):
        t = i / H; d.line([(0, i), (W, i)], fill=(255, 105, 25, int(120 * max(0, 1 - t * 1.6) ** 2)))
    c.alpha_composite(ov)
    vg = Image.new('L', (W, H), 0); dv = ImageDraw.Draw(vg)
    n = 30
    for k in range(n):
        dv.rectangle((k * W // 90, k * H // 90, W - k * W // 90, H - k * H // 90), outline=int(210 * (1 - k / n)), width=max(2, W // 90))
    dark = Image.new('RGBA', (W, H), (10, 6, 16, 255)); dark.putalpha(vg.filter(ImageFilter.GaussianBlur(W // 30)))
    c.alpha_composite(dark)
    return c


def title(c, lines, fs, top, cx=None, gap=0.98):
    """키아트와 같은 주황 글씨(어두운 외곽 + 노란→주황 그라데이션)."""
    W, H = c.size; f = font(fs)
    tl = Image.new('RGBA', (W, H)); dt = ImageDraw.Draw(tl)
    m = Image.new('L', (W, H), 0); dm = ImageDraw.Draw(m)
    pos = []
    for i, s in enumerate(lines):
        tw = dt.textlength(s, font=f); x = (W - tw) / 2 if cx is None else cx - tw / 2; y = top + i * fs * gap
        pos.append((x, y, s))
    for x, y, s in pos:
        for k, col in [(fs // 7, (90, 20, 0, 255)), (fs // 12, (255, 120, 20, 255))]:
            dt.text((x, y + fs // 18), s, font=f, fill=col, stroke_width=k, stroke_fill=col)
    c.alpha_composite(tl.filter(ImageFilter.GaussianBlur(fs // 10))); c.alpha_composite(tl)
    tl = Image.new('RGBA', (W, H)); dt = ImageDraw.Draw(tl)
    for x, y, s in pos:
        dt.text((x, y), s, font=f, fill=(255, 238, 150, 255), stroke_width=fs // 20, stroke_fill=(70, 18, 0, 255))
        dm.text((x, y), s, font=f, fill=255)
    gr = Image.new('RGBA', (W, H)); dg = ImageDraw.Draw(gr)
    for x, y, s in pos:
        for i in range(int(fs * 1.25)):
            t = i / (fs * 1.25); dg.line([(0, y + i), (W, y + i)], fill=(255, int(250 - 120 * t), int(170 - 150 * t), 255))
    c.alpha_composite(tl); gr.putalpha(m); c.alpha_composite(gr)
    return top + len(lines) * fs * gap


def ctext(c, s, fs, y, fill=(255, 245, 225), stroke=(30, 10, 0), sw=None, cx=None):
    d = ImageDraw.Draw(c); f = font(fs); tw = d.textlength(s, font=f)
    x = (c.width - tw) / 2 if cx is None else cx - tw / 2
    d.text((x, y), s, font=f, fill=fill, stroke_width=fs // 9 if sw is None else sw, stroke_fill=stroke)


def pill(c, s, fs, y, bg=(255, 96, 70), fg=(255, 255, 255), cx=None):
    d = ImageDraw.Draw(c); f = font(fs); tw = d.textlength(s, font=f)
    pw, ph = tw + fs * 1.6, fs * 1.75; x = (c.width - pw) / 2 if cx is None else cx - pw / 2
    sh = Image.new('RGBA', c.size); ImageDraw.Draw(sh).rounded_rectangle((x, y + 6, x + pw, y + ph + 6), ph / 2, fill=(0, 0, 0, 120))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d.rounded_rectangle((x, y, x + pw, y + ph), ph / 2, fill=bg)
    d.text((x + fs * .8, y + (ph - fs * 1.18) / 2), s, font=f, fill=fg)


def cta(c, s, fs, box):
    x0, y0, x1, y1 = box; d = ImageDraw.Draw(c)
    sh = Image.new('RGBA', c.size); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 10, x1, y1 + 10), 18, fill=(0, 0, 0, 150))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d.rounded_rectangle((x0, y0 + 8, x1, y1 + 8), 18, fill=(170, 80, 0))
    gr = Image.new('RGBA', c.size); dg = ImageDraw.Draw(gr)
    for i in range(int(y1 - y0)):
        t = i / (y1 - y0); dg.line([(x0, y0 + i), (x1, y0 + i)], fill=(255, int(214 - 50 * t), int(60 - 30 * t), 255))
    m = Image.new('L', c.size, 0); ImageDraw.Draw(m).rounded_rectangle(box, 18, fill=255); gr.putalpha(m); c.alpha_composite(gr)
    f = font(fs); tw = d.textlength(s, font=f)
    d.text(((x0 + x1 - tw) / 2, (y0 + y1) / 2 - fs * .62), s, font=f, fill=(50, 22, 0))


def panel(c, box, lines, fs, colors):
    x0, y0, x1, y1 = box
    p = Image.new('RGBA', c.size); dp = ImageDraw.Draw(p)
    dp.rounded_rectangle(box, 22, fill=(22, 18, 40, 225), outline=(255, 170, 80, 140), width=3)
    c.alpha_composite(p)
    lh = (y1 - y0) / (len(lines) + .4)
    for i, (s, col) in enumerate(zip(lines, colors)):
        ctext(c, s, fs, y0 + lh * (i + .35), fill=col, stroke=(10, 6, 20), sw=2)


def tall(out):
    W, H = 640, 2400   # 320x1200 자리에 두 배 해상도(아리카페 배너와 같은 방식)
    c = bg_from_keyart(W, H, (300, 250, 820, 607))
    pill(c, 'WEB GAME · 타워디펜스', 30, 56)
    y = title(c, ['스쿼드', '타워디펜스'], 118, 150, gap=1.1)
    ctext(c, '클랜원을 소환해', 44, y + 34, fill=(255, 214, 120))
    ctext(c, '길목을 지켜라!', 44, y + 92, fill=(255, 214, 120))
    fy = y + 190
    for i, s in enumerate(['100웨이브 · 10웨이브마다 관문 보스', '같은 클랜원끼리 합쳐 강화', '난이도 5단계 · 순위표 경쟁']):
        ctext(c, s, 29, fy + i * 50, fill=(240, 236, 255), sw=3)
    # 관문 보스(뒤, 붉은 빛) + 졸개
    gl = Image.new('RGBA', (W, H)); ImageDraw.Draw(gl).ellipse((20, 860, 620, 1480), fill=(220, 40, 60, 150))
    c.alpha_composite(gl.filter(ImageFilter.GaussianBlur(90)))
    put(c, 'boss_sr', 520, 320, 1450, glow=(200, 40, 60))
    put(c, 'mob_slime', 170, 100, 1520)
    put(c, 'mob_golem', 190, 540, 1530)
    # 우리 편 — 앞줄
    lt = Image.new('RGBA', (W, H)); ImageDraw.Draw(lt).ellipse((20, 1560, 620, 2060), fill=(255, 200, 90, 120))
    c.alpha_composite(lt.filter(ImageFilter.GaussianBlur(80)))
    put(c, 'pos_jg', 200, 120, 1810, glow=(255, 210, 90))
    put(c, 'pos_mid', 200, 520, 1800, glow=(255, 210, 90))
    put(c, 'pos_top', 240, 150, 1990, glow=(255, 210, 90))
    put(c, 'pos_ad', 230, 500, 1990, flip=True, glow=(255, 210, 90))
    put(c, 'hero_brj', 280, 320, 1980, glow=(255, 230, 120))
    panel(c, (44, 2010, 596, 2196), ['PC · 모바일 웹 즉시 플레이', '로그인 없이 바로 시작', '디스코드 로그인하면 순위표 등록'], 27,
          [(120, 230, 150), (240, 236, 255), (240, 236, 255)])
    cta(c, '지금 플레이 →', 40, (44, 2222, 596, 2320))
    ctext(c, 'SQUAD.GG', 24, 2352, fill=(210, 200, 230), sw=2)
    c = c.convert('RGB')
    c.save(out, quality=84, method=6); print(out, c.size, os.path.getsize(out))


def popup(out):
    W, H = 1520, 1140   # 760x570 자리 두 배
    c = bg_from_keyart(W, H, (0, 230, 1080, 607))
    pill(c, '🆕 새 웹 미니게임'.replace('🆕 ', 'NEW · '), 34, 52, cx=W / 2)
    y = title(c, ['스쿼드 타워디펜스'], 150, 128)
    ctext(c, '클랜원을 소환해 길목에 세우고, 같은 사람끼리 합쳐 키워라!', 46, y + 40, fill=(255, 220, 130))
    gl = Image.new('RGBA', (W, H)); ImageDraw.Draw(gl).ellipse((60, 520, 700, 1160), fill=(220, 40, 60, 150))
    c.alpha_composite(gl.filter(ImageFilter.GaussianBlur(100)))
    put(c, 'boss_sr', 470, 330, 1110, glow=(200, 40, 60))
    put(c, 'mob_golem', 230, 110, 1150)
    put(c, 'mob_slime', 170, 560, 1160)
    lt = Image.new('RGBA', (W, H)); ImageDraw.Draw(lt).ellipse((820, 560, 1520, 1200), fill=(255, 200, 90, 120))
    c.alpha_composite(lt.filter(ImageFilter.GaussianBlur(90)))
    put(c, 'pos_sup', 210, 1400, 960, glow=(255, 210, 90))
    put(c, 'pos_mid', 220, 1180, 940, glow=(255, 210, 90))
    put(c, 'pos_jg', 220, 940, 970, glow=(255, 210, 90))
    put(c, 'pos_top', 260, 960, 1160, glow=(255, 210, 90))
    put(c, 'pos_ad', 250, 1410, 1160, flip=True, glow=(255, 210, 90))
    put(c, 'hero_brj', 300, 1190, 1150, glow=(255, 230, 120))
    # 가운데 특징 줄
    fx = W / 2 + 10
    for i, s in enumerate(['100웨이브', '관문 보스', '난이도 5단계', '순위표']):
        pill(c, s, 34, 520 + i * 92, bg=(28, 22, 48), fg=(255, 236, 200), cx=fx + 10)
    c = c.convert('RGB').resize((760, 570), Image.LANCZOS)
    c.save(out, quality=86, method=6); print(out, c.size, os.path.getsize(out))


if __name__ == '__main__':
    tall(os.path.join(ROOT, 'img', 'towerdef_promo_tall.webp'))
    popup(os.path.join(ROOT, 'img', 'towerdef_promo.webp'))
