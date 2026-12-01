# -*- coding: utf-8 -*-
"""던전앤파이터풍 칭호 명판 렌더러 (SQUAD.GG assets/titles).

Pillow 만으로 그린다 — 투명 PNG, 금속 그라데이션, 양옆 날개/문장, 발광 오라,
2중 외곽선 + 금속 질감 한글 텍스트.
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "BlackHanSans-Regular.ttf")
PX = 12.0          # 1 디자인 단위 = 12px 로 그린 뒤 마지막에 줄인다(안티에일리어싱)
OUT_K = 3.14       # 최종 1 단위 = 3.14px (높이 56u → 176px)
H = 56.0           # 디자인 높이


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vgrad(size, stops):
    """stops: [(pos0..1, '#rrggbb'), ...] 세로 그라데이션 RGB 이미지"""
    w, h = size
    img = Image.new("RGB", (1, h))
    px = img.load()
    st = [(p, rgb(c)) for p, c in stops]
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(st) - 1):
            p0, c0 = st[i]; p1, c1 = st[i + 1]
            if p0 <= t <= p1 or i == len(st) - 2:
                k = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                px[0, y] = lerp(c0, c1, max(0.0, min(1.0, k)))
                break
    return img.resize((w, h), Image.NEAREST)


def hgrad(size, stops):
    w, h = size
    img = vgrad((h, w), stops).rotate(-90, expand=True) if False else None
    st = [(p, rgb(c)) for p, c in stops]
    g = Image.new("RGB", (w, 1)); p = g.load()
    for x in range(w):
        t = x / max(1, w - 1)
        for i in range(len(st) - 1):
            p0, c0 = st[i]; p1, c1 = st[i + 1]
            if p0 <= t <= p1 or i == len(st) - 2:
                k = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                p[x, 0] = lerp(c0, c1, max(0.0, min(1.0, k))); break
    return g.resize((w, h), Image.NEAREST)


def paste_mask(dst, grad, mask, alpha=255):
    """grad 이미지를 mask 모양으로 dst 위에 합성"""
    if alpha < 255:
        mask = mask.point(lambda v: v * alpha // 255)
    dst.paste(grad, (0, 0), mask)


def dilate(mask, r):
    if r <= 0:
        return mask.copy()
    return mask.filter(ImageFilter.MaxFilter(2 * int(r) + 1))


def shift(img, dx, dy):
    out = Image.new("L", img.size, 0)
    out.paste(img, (int(dx), int(dy)))
    return out


def blob(size, cx, cy, rx, ry, color, alpha=255):
    """부드러운 타원 광원 마스크 (L)"""
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=alpha)
    return m


def hexagon(cx, cy, r, rot=math.radians(30)):
    return [(cx + r * math.cos(rot + i * math.pi / 3), cy + r * math.sin(rot + i * math.pi / 3)) for i in range(6)]


def bez(p0, p1, p2, t):
    x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
    y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
    return x, y


def feather(anchor, tip_ctrl, tip, w0, w1, n=14):
    """곡선 깃털: 베지어 척추를 따라 두께가 w0→w1 로 줄어드는 다각형"""
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        x, y = bez(anchor, tip_ctrl, tip, t)
        x2, y2 = bez(anchor, tip_ctrl, tip, min(1.0, t + 0.02))
        dx, dy = x2 - x, y2 - y
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = (w0 + (w1 - w0) * t) / 2
        # 끝으로 갈수록 뾰족하게
        w *= (1 - t) ** 0.55 if t > 0.75 else 1
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left + right[::-1]


class Theme:
    def __init__(self, key, metal, text, glow, plate, edge, accent, gem,
                 hue=32, sat_mul=1.0, val_mul=1.0, plate_tint=(40, 24, 8), plate_alpha=50):
        self.hue = hue
        self.sat_mul = sat_mul
        self.val_mul = val_mul
        self.plate_tint = plate_tint
        self.plate_alpha = plate_alpha
        self.key = key
        self.metal = metal      # 금속 테두리 stops
        self.text = text        # 글자 stops
        self.glow = rgb(glow)   # 오라
        self.plate = plate      # 명판 안쪽 stops
        self.edge = rgb(edge)   # 명판 외곽 어두운 선
        self.accent = rgb(accent)
        self.gem = gem          # 보석 stops
        self.line = edge and rgb('#140a03')   # 글자 외곽선 색(테마별로 덮어쓴다)


GOLD = Theme(
    "gold",
    [(0.00, "#2c1a05"), (0.10, "#8a5a12"), (0.22, "#f0c257"), (0.33, "#fff6c4"),
     (0.46, "#e8a72b"), (0.58, "#7d4a0c"), (0.72, "#f7d67c"), (0.86, "#b8801f"), (1.00, "#3a2208")],
    [(0.00, "#fffbe0"), (0.28, "#ffe98a"), (0.52, "#ffcf3f"), (0.70, "#d98d0c"), (0.86, "#ffdf7a"), (1.00, "#8a4c05")],
    "#ffb43c",
    [(0.00, "#231407"), (0.35, "#3b220c"), (0.55, "#1a0f06"), (1.00, "#0b0603")],
    "#1a0d02",
    "#ffe9a8",
    [(0.0, "#4a0d08"), (0.3, "#e0332a"), (0.5, "#ff8a6a"), (0.7, "#b81c14"), (1.0, "#4a0d08")],
)
SILVER = Theme(
    "silver",
    [(0.00, "#171d26"), (0.10, "#5d6c80"), (0.22, "#cfdaea"), (0.33, "#ffffff"),
     (0.46, "#a9b8cc"), (0.58, "#414d5e"), (0.72, "#dbe6f5"), (0.86, "#7f8ea3"), (1.00, "#202834")],
    [(0.00, "#ffffff"), (0.28, "#e6f0ff"), (0.52, "#bcd2ee"), (0.70, "#7e97b8"), (0.86, "#dbe9ff"), (1.00, "#5a6b82")],
    "#a8d4ff",
    [(0.00, "#10141c"), (0.35, "#232b38"), (0.55, "#0d1117"), (1.00, "#05070a")],
    "#0a0d12",
    "#eaf4ff",
    [(0.0, "#12212e"), (0.3, "#5fb6e0"), (0.5, "#d8f6ff"), (0.7, "#2a87b8"), (1.0, "#0c1a24")],
)
VIOLET = Theme(
    "violet",
    [(0.00, "#1a0a2c"), (0.10, "#5b2a8a"), (0.22, "#c79bf0"), (0.33, "#f4e6ff"),
     (0.46, "#a262dd"), (0.58, "#3d1466"), (0.72, "#d9b6ff"), (0.86, "#6f39a8"), (1.00, "#210c38")],
    [(0.00, "#ffffff"), (0.28, "#f0d9ff"), (0.52, "#cd8dff"), (0.70, "#8a3fd0"), (0.86, "#e7c7ff"), (1.00, "#4a1a78")],
    "#b46cff",
    [(0.00, "#170a26"), (0.35, "#2a1240"), (0.55, "#120822"), (1.00, "#07030d")],
    "#12061f",
    "#f0dfff",
    [(0.0, "#22093a"), (0.3, "#9b3fe0"), (0.5, "#efd0ff"), (0.7, "#6a22a8"), (1.0, "#1c0730")],
)
BLUE = Theme(
    "blue",
    [(0.00, "#071726"), (0.10, "#1c4f80"), (0.22, "#8fd0f5"), (0.33, "#eafaff"),
     (0.46, "#4aa6dd"), (0.58, "#123a5c"), (0.72, "#a9e2ff"), (0.86, "#2f6f9e"), (1.00, "#06131f")],
    [(0.00, "#ffffff"), (0.28, "#d8f4ff"), (0.52, "#7fd0ff"), (0.70, "#2b8ac2"), (0.86, "#cdefff"), (1.00, "#12557f")],
    "#57c8ff",
    [(0.00, "#08151f"), (0.35, "#12303f"), (0.55, "#061018"), (1.00, "#020608")],
    "#05121a",
    "#d6f4ff",
    [(0.0, "#07202e"), (0.3, "#1f9ad0"), (0.5, "#c9f4ff"), (0.7, "#0f6c96"), (1.0, "#051823")],
)
CRIMSON = Theme(
    "crimson",
    [(0.00, "#220403"), (0.10, "#7c1a10"), (0.22, "#f08a4a"), (0.33, "#fff0c4"),
     (0.46, "#e0552a"), (0.58, "#611108"), (0.72, "#ffb066"), (0.86, "#a0301a"), (1.00, "#260604")],
    [(0.00, "#fffdf0"), (0.28, "#ffe9a8"), (0.52, "#ffb04a"), (0.70, "#d0520c"), (0.86, "#ffd88a"), (1.00, "#8a2a05")],
    "#ff7a3c",
    [(0.00, "#26090a"), (0.35, "#451310"), (0.55, "#1c0707"), (1.00, "#0a0303")],
    "#1d0505",
    "#ffe0b0",
    [(0.0, "#4a0704"), (0.3, "#e8401f"), (0.5, "#ffb08a"), (0.7, "#a81a08"), (1.0, "#3d0603")],
)
EMERALD = Theme(
    "emerald",
    [(0.00, "#04160c"), (0.10, "#1d5c34"), (0.22, "#8fe0a8"), (0.33, "#eaffef"),
     (0.46, "#45b06a"), (0.58, "#0e3a22"), (0.72, "#a9f0c0"), (0.86, "#2b7a4a"), (1.00, "#051a0e")],
    [(0.00, "#ffffff"), (0.28, "#dcffe6"), (0.52, "#8bf0a8"), (0.70, "#2e9a58"), (0.86, "#d4ffe0"), (1.00, "#156237")],
    "#5ef09a",
    [(0.00, "#06160d"), (0.35, "#123722"), (0.55, "#051009"), (1.00, "#020604")],
    "#04120a",
    "#e0ffe8",
    [(0.0, "#07200f"), (0.3, "#26b060"), (0.5, "#d0ffe0"), (0.7, "#117a3f"), (1.0, "#051a0c")],
)


# ── 염색 파라미터 (banner.tint) ──
for _k, _v in {
    "gold":    dict(hue=32,  sat_mul=1.00, val_mul=1.00, plate_tint=(44, 26, 8), plate_alpha=42),
    "silver":  dict(hue=150, sat_mul=0.13, val_mul=1.02, plate_tint=(22, 32, 46), plate_alpha=60),
    "violet":  dict(hue=200, sat_mul=0.95, val_mul=1.00, plate_tint=(40, 14, 62), plate_alpha=78),
    "blue":    dict(hue=149, sat_mul=0.95, val_mul=1.00, plate_tint=(8, 28, 48), plate_alpha=78),
    "crimson": dict(hue=8,   sat_mul=1.00, val_mul=1.00, plate_tint=(58, 10, 6), plate_alpha=85),
    "emerald": dict(hue=100, sat_mul=0.95, val_mul=1.00, plate_tint=(8, 40, 24), plate_alpha=78),
}.items():
    _t = globals()[_k.upper()]
    for _a, _b in _v.items():
        setattr(_t, _a, _b)

for _k, _v in {"gold": "#201003", "silver": "#0a1018", "violet": "#170a26",
               "blue": "#04121d", "crimson": "#260705", "emerald": "#04130b"}.items():
    globals()[_k.upper()].line = rgb(_v)


# ── 테마 플래그 ──
GOLD.no_tint = True         # 원본이 이미 금색 — 염색하지 않는다
VIOLET_M = Theme("mythic", VIOLET.metal, [(0.00, "#ffffff"), (0.28, "#ecd6ff"), (0.50, "#c78bff"), (0.68, "#8a3fd0"), (0.84, "#e2c4ff"), (1.00, "#521d84")],
                 "#c07bff", VIOLET.plate, "#12061f", "#f0dfff", [(0.0, "#3a0f5a"), (0.3, "#b96cf0"), (0.5, "#ffffff"), (0.7, "#7b34b8"), (1.0, "#2a0a44")])
VIOLET_M.no_tint = True
VIOLET_M.line = rgb("#140722")
FLAME = Theme("flame", GOLD.metal, [(0.00, "#fffdf0"), (0.26, "#ffeaa4"), (0.48, "#ffc247"), (0.66, "#c9550c"), (0.82, "#ffdc8a"), (1.00, "#7d2a04")],
              "#ff7a3c", [(0.00, "#26090a"), (0.5, "#1a0706"), (1.00, "#0a0303")], "#1d0505", "#ffe0b0", CRIMSON.gem)
FLAME.no_tint = True
FLAME.line = rgb("#2a0805")
BRONZE = Theme("bronze", GOLD.metal, [(0.00, "#fff0d8"), (0.26, "#ffc98f"), (0.50, "#e08a4a"), (0.68, "#a44f1c"), (0.84, "#ffbe8a"), (1.00, "#6a2a08")],
               "#ff9a55", GOLD.plate, "#1d0d02", "#ffd9b0", CRIMSON.gem,
               hue=18, sat_mul=0.85, val_mul=0.95, plate_tint=(48, 20, 8), plate_alpha=70)
BRONZE.sat_mul = 2.4
BRONZE.mult = (1.04, 0.93, 0.82)
BRONZE.val_mul = 1.0


# ── 글자색은 전 테마 공통 '금빛' (던파 칭호의 금장 글씨) ──
TEXT_GOLD = [(0.00, "#fffdf4"), (0.24, "#fff0b8"), (0.46, "#ffd75e"), (0.64, "#e29a1e"),
             (0.80, "#ffe6a8"), (1.00, "#a8600c")]
TEXT_SILVER = [(0.00, "#ffffff"), (0.28, "#f4faff"), (0.50, "#c9dcf0"), (0.66, "#8fa6bd"),
               (0.82, "#e8f4ff"), (1.00, "#6d8298")]
for _t in (GOLD, SILVER, VIOLET, BLUE, CRIMSON, EMERALD, VIOLET_M, FLAME, BRONZE):
    _t.text = TEXT_SILVER if _t is SILVER else TEXT_GOLD
for _n in ("GOLD_T", "CRIMSON_T", "BLUE_T", "EMERALD_T", "SILVER_T"):
    _t = globals().get(_n)
    if _t is not None:
        _t.text = TEXT_SILVER if _n == "SILVER_T" else TEXT_GOLD
