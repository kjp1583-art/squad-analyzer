# -*- coding: utf-8 -*-
"""⚙ 톱니바퀴(옵션) 아이콘 렌더러 — 순수 Pillow.

분석기 헤더의 옵션(설정) 버튼은 글자 대신 이 톱니바퀴를 쓴다([v84.08] 사장님 지시).
카드 렌더러(card_render)와 같은 규칙으로 tkinter 를 import 하지 않는다 — 창 없이(테스트·CI)
그려 PNG 로 눈으로 확인할 수 있고, 분석기 본체는 ImageTk.PhotoImage 로 바꿔 쓰기만 한다.

그리는 방식(작은 크기에서도 톱니가 읽히게):
  1) 뿌리 원판(둥근 사각 이빨의 바닥) + 2) 같은 둥근 사각 이빨 8개를 45°씩 회전해 합집합
     — 이빨 끝이 둥글고 이빨 사이 골이 또렷한, 흔히 보는 '설정 톱니' 형태.
  3) 가운데 구멍을 뚫고, 8배 해상도로 그린 것을 LANCZOS 로 줄여 안티앨리어싱.

왜 배경색 위에 미리 합성하나:
  Tkinter 라벨은 알파 PNG 를 그대로 못 얹는다(투명 픽셀이 부모 배경색으로 칠해지거나 가장자리에
  어두운 테두리가 남는다). 그래서 알파를 실제 배경색과 미리 곱해 RGB 로 굽는다 — 화면에서는
  배경과 완전히 같은 색이 되어 테두리 없이 녹아든다(은은한 기본 상태 ~58% / hover ~96%).
"""

import math

try:
    from PIL import Image, ImageDraw, ImageChops
    PIL_OK = True
except Exception:      # Pillow 없이도 분석기는 떠야 한다 — 호출부가 글자 폴백으로 넘어간다
    Image = ImageDraw = ImageChops = None
    PIL_OK = False

__all__ = ["PIL_OK", "GEAR_TEETH", "gear_mask", "gear_image"]

GEAR_TEETH = 8      # 이빨 수 — 20px 안에서 형체가 읽히는 최대치(10개부터는 뭉갠다)
SS = 8              # 슈퍼샘플링 배율(그린 뒤 LANCZOS 로 줄인다)


def _rgb(color):
    """'#RRGGBB' | '#RGB' | (r, g, b) → (r, g, b)."""
    if isinstance(color, (tuple, list)):
        return tuple(int(max(0, min(255, c))) for c in color[:3])
    h = str(color).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError("color must be #RRGGBB or (r, g, b): " + str(color))
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def gear_mask(size, teeth=GEAR_TEETH, r_out=0.945, r_root=0.770, r_hole=0.280,
              tip_w=0.480, corner=0.360, spin=0.0):
    """톱니바퀴 실루엣 마스크(L) — 흰색=아이콘, 검정=투명(가운데 구멍 포함).

    반지름은 모두 이미지 반폭(=size/2) 기준 비율. supersample 한 크기로 부를 것.
      r_out  : 이빨 끝 반지름        r_root : 원판(이빨 뿌리) 반지름
      r_hole : 가운데 구멍 반지름    tip_w  : 이빨 폭(이빨 간격 대비 0~1)
      corner : 이빨 끝 모서리 둥글기(이빨 폭 대비 0~0.5)   spin: 첫 이빨 회전(도)
    """
    if not PIL_OK:
        raise RuntimeError("Pillow is not installed")
    size = max(12, int(size))
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    cx = cy = size / 2.0
    R = size / 2.0
    rr = R * r_root
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=255)        # 원판
    tw = 2.0 * R * math.sin(math.radians(360.0 / teeth) * (tip_w / 2.0))   # 이빨 폭(px)
    layer = Image.new("L", (size, size), 0)
    dl = ImageDraw.Draw(layer)
    dl.rounded_rectangle((cx - tw / 2.0, cy - R * r_out, cx + tw / 2.0, cy - rr * 0.55),
                         radius=max(1, int(round(tw * corner))), fill=255)
    for i in range(teeth):                                           # 45°씩 돌려 합집합
        rot = layer.rotate(-(360.0 / teeth) * i - spin,
                           resample=Image.Resampling.BICUBIC, center=(cx, cy))
        m = ImageChops.lighter(m, rot)
    hr = R * r_hole
    d = ImageDraw.Draw(m)
    d.ellipse((cx - hr, cy - hr, cx + hr, cy + hr), fill=0)          # 가운데 구멍
    return m


def gear_image(size, color, alpha=0.58, bg=None, teeth=GEAR_TEETH, ss=SS, **shape):
    """톱니바퀴 아이콘을 size×size 로 그린다.

    color : 아이콘 색(테마 토큰 문자열 또는 RGB 튜플)
    alpha : 0~1 불투명도
    bg    : 배경색을 주면 그 위에 알파를 미리 합성한 RGB 이미지를 돌려준다(Tkinter 라벨용 — 권장).
            None 이면 알파가 살아 있는 RGBA(미리보기·직접 합성용).
    shape : gear_mask 의 모양 인자(r_out·r_root·r_hole·tip_w·corner·spin) 덮어쓰기
    """
    if not PIL_OK:
        raise RuntimeError("Pillow is not installed")
    size = max(12, int(round(size)))
    ss = max(1, int(ss))
    mask = gear_mask(size * ss, teeth=teeth, **shape)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)        # 안티앨리어싱
    a = int(round(255 * max(0.0, min(1.0, float(alpha)))))
    rgba = Image.new("RGBA", (size, size), _rgb(color) + (0,))
    rgba.putalpha(mask.point(lambda v: (v * a) // 255))
    if bg is None:
        return rgba
    base = Image.new("RGBA", (size, size), _rgb(bg) + (255,))
    return Image.alpha_composite(base, rgba).convert("RGB")
