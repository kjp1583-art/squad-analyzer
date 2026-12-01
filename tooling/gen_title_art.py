# -*- coding: utf-8 -*-
"""SQUAD.GG 칭호 이미지 생성기 — assets/titles/*.png

  python3 tooling/gen_title_art.py            # 전부 생성
  python3 tooling/gen_title_art.py --only gt_gacha,sprout
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "title_art"))

import render as T
import slicer
from slicer import Base

FONT = os.path.join(HERE, "title_art", "BlackHanSans-subset.ttf")
OUT = os.path.join(ROOT, "assets", "titles")
BASE_DIR = os.path.join(HERE, "title_art")

# 원본은 60%% 크기로 줄여 보관한다(용량) — 안쪽 명판 좌표도 그 비율.
FAMILIES = {
    "classic": (tuple(int(v * 0.6) for v in (425, 1320, 85, 395)), "base_classic.png"),
    "medal":   (tuple(int(v * 0.6) for v in (400, 1225, 150, 415)), "base_medal.png"),
    "mythic":  (tuple(int(v * 0.6) for v in (290, 1440, 205, 440)), "base_mythic.png"),
    "dragon":  (tuple(int(v * 0.6) for v in (370, 1340, 190, 450)), "base_dragon.png"),
    "flame":   (tuple(int(v * 0.6) for v in (290, 1410, 245, 520)), "base_flame.png"),
}

# 칭호 이름 -> (파일 키, 원본, 테마)
SHOP = [
    ("협곡 새싹", "sprout", "classic", "EMERALD"),
    ("성실한 출석러", "attend", "classic", "BLUE"),
    ("CS 머신", "farmer", "classic", "BLUE"),
    ("시야의 화신", "vision", "classic", "BLUE"),
    ("한타의 신", "teamfight", "classic", "CRIMSON"),
    ("클러치 장인", "clutch", "classic", "VIOLET"),
    ("캐리 머신", "carry", "classic", "GOLD"),
    ("도박왕", "gambler", "classic", "GOLD"),
    ("불사조", "phoenix", "classic", "CRIMSON"),
    ("협곡의 지배자", "ruler", "classic", "GOLD"),
]
GACHA = [
    ("가챠의 신", "gt_gacha", "mythic", "VIOLET_M"),
    ("럭키 777", "gt_lucky777", "mythic", "GOLD_T"),
    ("10연차의 지배자", "gt_ten", "mythic", "CRIMSON_T"),
    ("별을 뽑는 자", "gt_star", "mythic", "BLUE_T"),
    ("내전 중독자", "gt_addict", "mythic", "CRIMSON_T"),
    ("오늘의 광대", "gt_clown", "mythic", "EMERALD_T"),
    ("행운의 주인공", "gt_pickme", "mythic", "EMERALD_T"),
    ("파산 직전", "gt_broke", "mythic", "SILVER_T"),
]
UNIQUE = [
    ("브장신의 고추바사삭", "uniq_chili", "flame", "FLAME"),
    ("브장신의 엄", "uniq_eom", "classic", "EMERALD"),
]
COIN = [("스쿼드코인 No.%d" % n, "coin%d" % n, "dragon", "GOLD") for n in range(1, 11)]
SEASON = []
for s in (1, 2, 3):
    for mode, mk in (("일반", "normal"), ("하드", "hard"), ("베리하드", "veryhard")):
        for rank, rk, theme in (("챔피언", 1, "GOLD"), ("준우승", 2, "SILVER"), ("3위", 3, "BRONZE")):
            SEASON.append(("흐접새우 시즌%d %s %s" % (s, mode, rank), "season%d_%s_%d" % (s, mk, rk), "medal", theme))

TITLES = SHOP + GACHA + UNIQUE + COIN + SEASON


def theme_of(name):
    return getattr(T, name)


def build_themes():
    # 뽑기 칭호용 — 신화 원본(보라+금)을 다른 색으로 돌린 변형
    def variant(base, key, hue, sat=0.9, val=1.0, mult=None):
        t = T.Theme(key, base.metal, base.text, "#%02x%02x%02x" % base.glow, base.plate, "#12061f", "#f0dfff", base.gem,
                    hue=hue, sat_mul=sat, val_mul=val, plate_tint=base.plate_tint, plate_alpha=base.plate_alpha)
        t.line = base.line
        if mult:
            t.mult = mult
        return t
    T.GOLD_T = variant(T.GOLD, "gold_t", 32, 1.0, 1.02)
    T.CRIMSON_T = variant(T.CRIMSON, "crimson_t", 8, 1.0, 1.0)
    T.BLUE_T = variant(T.BLUE, "blue_t", 149, 1.0, 1.0)
    T.EMERALD_T = variant(T.EMERALD, "emerald_t", 100, 1.0, 1.0)
    T.SILVER_T = variant(T.SILVER, "silver_t", 150, 0.16, 1.02)
    for k in ("GOLD_T", "CRIMSON_T", "BLUE_T", "EMERALD_T", "SILVER_T"):
        getattr(T, k).line = getattr(T, k).line


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    only = set(x for x in args.only.split(",") if x)
    os.makedirs(args.out, exist_ok=True)
    build_themes()
    bases = {name: Base(name, os.path.join(BASE_DIR, fn), iv) for name, (iv, fn) in FAMILIES.items()}
    manifest = {}
    for title, key, fam, th in TITLES:
        if only and key not in only:
            continue
        img = slicer.build(title, key, theme_of(th), bases[fam], FONT)
        path = os.path.join(args.out, key + ".webp")
        img.save(path, "WEBP", quality=90, method=6)
        manifest[key] = dict(title=title, family=fam, w=img.width, h=img.height)
        print("%-28s %-30s %s %dx%d" % (key, title, fam, img.width, img.height))
    mp = os.path.join(args.out, "manifest.json")
    old = {}
    if os.path.exists(mp):
        old = json.load(open(mp, encoding="utf-8"))
    old.update(manifest)
    json.dump(dict(sorted(old.items())), open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("총 %d개" % len(old))


if __name__ == "__main__":
    main()
