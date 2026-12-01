# -*- coding: utf-8 -*-
"""명판 원본 → 9-slice + 테마 염색 + 한글 텍스트 합성.

원본마다 '안쪽 명판' 의 세로 높이가 달라서, 안쪽 높이를 INTERIOR_OUT px 로 맞춘다
(글자 크기가 모든 칭호에서 같아진다). 이미지 전체 높이는 원본 비율을 따라간다.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
from render import Theme, rgb, vgrad, paste_mask, dilate

HERE = os.path.dirname(os.path.abspath(__file__))
INTERIOR_OUT = 116.0     # 모든 명판의 '안쪽 높이' 목표(px) — 화면 표시 크기는 CSS 가 정한다
FONT_SIZE = 78
MAX_W = 1600


class Base:
    def __init__(self, name, path, interior, center_w=380, strip_w=120):
        self.name = name
        self.img = Image.open(path).convert("RGBA")
        self.w, self.h = self.img.size
        self.ix0, self.ix1, self.iy0, self.iy1 = interior   # 안쪽 명판(눈으로 확인한 값)
        self.ih = self.iy1 - self.iy0
        self.out_h = int(round(INTERIOR_OUT * self.h / self.ih))
        self.k = self.out_h / self.h
        self.cap_w = int(round((self.w - self.ix1) * self.k))
        cw = min(center_w, int((self.ix1 - self.ix0) * 0.42))
        self.center_w = int(round(cw * self.k))
        mx = (self.ix0 + self.ix1) // 2 - cw // 2
        # 늘릴 표본은 '평평한' 구역에서 뜬다 — 명판 안쪽 가장자리에서 8~20% 지점
        iw = self.ix1 - self.ix0
        sw = max(60, int(iw * 0.12))
        sx = self.ix0 + int(iw * 0.08)
        self.strip_w = int(round(sw * self.k))
        self.cap = self.img.crop((self.ix1, 0, self.w, self.h))
        self.center = self.img.crop((mx, 0, mx + cw, self.h))
        self.strip_l = self.img.crop((sx, 0, sx + sw, self.h))
        self.strip_r = self.img.crop((self.ix1 - int(iw * 0.20), 0, self.ix1 - int(iw * 0.08), self.h))

    def scaled(self):
        H = self.out_h
        f = lambda im, w: im.resize((max(1, int(round(w))), H), Image.LANCZOS)
        return dict(
            cap=f(self.cap, self.cap_w),
            center=f(self.center, self.center_w),
            strip_l=f(self.strip_l, self.strip_w),
            strip_r=f(self.strip_r, self.strip_w),
            H=H,
        )


def tint(img, theme):
    a = np.asarray(img).astype(np.float32)
    rgbp = a[:, :, :3]
    alpha = a[:, :, 3:4]
    hsv = np.asarray(Image.fromarray(rgbp.astype(np.uint8), "RGB").convert("HSV")).astype(np.float32)
    Hh, Ss, Vv = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    newH = (theme.hue + (Hh - 32.0) * 0.18) % 255.0
    newS = np.clip(Ss * theme.sat_mul, 0, 255)
    newV = np.clip(Vv * theme.val_mul, 0, 255)
    keep = (Ss < 40) | ((Hh > 108) & (Hh < 196) & (Ss > 80) & (Vv > 70))   # 흰 하이라이트 · 보석은 그대로
    newH = np.where(keep, Hh, newH)
    newS = np.where(keep, Ss, newS)
    newV = np.where(keep, Vv, newV)
    arr = np.dstack([newH, newS, newV]).astype(np.uint8)
    out = Image.fromarray(arr, "HSV").convert("RGB").convert("RGBA")
    mult = getattr(theme, "mult", None)
    if mult:
        m = np.asarray(out).astype(np.float32)
        for i in range(3):
            m[:, :, i] = np.clip(m[:, :, i] * mult[i], 0, 255)
        out = Image.fromarray(m.astype(np.uint8), "RGBA")
        out.putalpha(img.getchannel("A"))
    out.putalpha(img.getchannel("A"))
    dark = (Vv < 100) & (alpha[:, :, 0] > 190)
    if dark.any():
        m = Image.fromarray((dark * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.4))
        ov = Image.new("RGBA", img.size, theme.plate_tint + (255,))
        ov.putalpha(m.point(lambda v: v * theme.plate_alpha // 255))
        out = Image.alpha_composite(out, ov)
    return out


def halo(img, theme, alpha=20, blur=7):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255)
    pad = 26
    layer = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    am = Image.new("L", layer.size, 0); am.paste(a, (pad, pad))
    g = Image.new("RGBA", layer.size, theme.glow + (255,)); g.putalpha(am)
    layer.alpha_composite(g)
    layer.alpha_composite(img, (pad, pad))
    return layer


def draw_text(img, title, cx, cy, font, theme, stroke=6):
    size = img.size
    tw = font.getlength(title)
    bb = font.getbbox(title)
    tx = cx - tw / 2 - bb[0]
    ty = cy - (bb[1] + bb[3]) / 2
    tm = Image.new("L", size, 0)
    ImageDraw.Draw(tm).text((tx, ty), title, font=font, fill=255)
    # 후광
    gl = Image.new("RGBA", size, theme.glow + (255,))
    gl.putalpha(tm.filter(ImageFilter.GaussianBlur(9)).point(lambda v: v * 120 // 255))
    img.alpha_composite(gl)
    # 그림자
    sh = Image.new("RGBA", size, (0, 0, 0, 0))
    sh.putalpha(ImageChops.offset(tm.filter(ImageFilter.GaussianBlur(3)), 0, 4).point(lambda v: v * 205 // 255))
    img.alpha_composite(sh)
    # 어두운 외곽선 (테마 색을 섞은 검정)
    o = dilate(tm, int(stroke))
    ring = ImageChops.subtract(o, tm).point(lambda v: min(255, v * 3))
    ol = Image.new("RGBA", size, theme.line + (255,)); ol.putalpha(ring)
    img.alpha_composite(ol)
    # 얇은 금속 테
    o2 = dilate(tm, max(1, int(stroke * 0.5)))
    ring2 = ImageChops.subtract(o2, tm).point(lambda v: min(255, v * 3))
    og = Image.new("RGBA", size, (0, 0, 0, 0))
    paste_mask(og, vgrad(size, [(0.0, "#2a1604"), (0.32, "#8a5714"), (0.58, "#241002"), (1.0, "#6a4210")]), ring2)
    img.alpha_composite(og)
    # 금속 채움
    fg = Image.new("RGBA", size, (0, 0, 0, 0)); paste_mask(fg, vgrad(size, theme.text), tm)
    img.alpha_composite(fg)
    # 위 광택 · 아래 반사 · 베벨
    hi = ImageChops.multiply(tm, vgrad(size, [(0, "#ffffff"), (0.30, "#ffffff"), (0.38, "#000000"), (1, "#000000")]).convert("L"))
    a = Image.new("RGBA", size, (255, 255, 255, 0)); a.putalpha(hi.point(lambda v: v * 100 // 255))
    img.alpha_composite(a)
    lo = ImageChops.multiply(tm, vgrad(size, [(0, "#000000"), (0.68, "#000000"), (0.82, "#ffffff"), (1, "#ffffff")]).convert("L"))
    b = Image.new("RGBA", size, (0, 0, 0, 0)); b.putalpha(lo.point(lambda v: v * 90 // 255))
    img.alpha_composite(b)
    band = ImageChops.subtract(tm, ImageChops.offset(tm, 2, 2))
    bh = Image.new("RGBA", size, (255, 250, 225, 0)); bh.putalpha(band.point(lambda v: v * 75 // 255))
    img.alpha_composite(bh)


def build(title, key, theme, base, font_path, pad=1.15):
    parts = base.scaled()
    font = ImageFont.truetype(font_path, FONT_SIZE)
    tw = font.getlength(title)
    cap, center, H = parts["cap"], parts["center"], parts["H"]
    side = int(round(base.ih * base.k * 0.58))      # 명판 안쪽 여백
    interior = int(math.ceil(tw + side * 2))
    grow = max(0, (interior - center.width)) / 2.0
    w = cap.width * 2 + center.width + int(round(grow)) * 2
    if w > MAX_W:
        # 너무 길면 글자를 줄인다
        size = FONT_SIZE
        while w > MAX_W and size > 52:
            size -= 2
            font = ImageFont.truetype(font_path, size)
            tw = font.getlength(title)
            interior = int(math.ceil(tw + side * 2))
            grow = max(0, (interior - center.width)) / 2.0
            w = cap.width * 2 + center.width + int(round(grow)) * 2
    img = Image.new("RGBA", (w, H), (0, 0, 0, 0))
    img.alpha_composite(cap.transpose(Image.FLIP_LEFT_RIGHT), (0, 0))
    x = cap.width
    sl = parts["strip_l"].resize((int(round(grow)), H), Image.LANCZOS) if grow > 0 else None
    sr = parts["strip_r"].resize((int(round(grow)), H), Image.LANCZOS) if grow > 0 else None
    if sl:
        img.alpha_composite(sl, (x, 0))
    x += int(round(grow))
    img.alpha_composite(center, (x, 0))
    x += center.width
    if sr:
        img.alpha_composite(sr, (x, 0))
    x += int(round(grow))
    img.alpha_composite(cap, (x, 0))
    if not getattr(theme, "no_tint", False):
        img = tint(img, theme)
    icy = (base.iy0 + base.iy1) / 2.0 * base.k   # 명판 안쪽의 세로 중심 (캔버스 중심이 아니다)
    draw_text(img, title, img.width / 2, icy, font, theme)
    # 날개 끝이 잘리지 않게 여백
    pad_x = 8
    out = Image.new("RGBA", (img.width + pad_x * 2, img.height), (0, 0, 0, 0))
    out.alpha_composite(img, (pad_x, 0))
    return out
