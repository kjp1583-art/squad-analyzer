#!/usr/bin/env python3
"""스쿼드 타워디펜스 효과음 만들기 (2026-12-14 사장님 「뿅뿅거리기만 하니까 임팩트 있는 소리로」).

재료: Kenney 효과음 팩(CC0 · 출처 표기 불필요 · 상업 이용 가능) — Impact Sounds / Interface Sounds / Music Jingles.
  https://kenney.nl/assets  (받은 곳: github.com/series-ai/jam-ready-assets 의 kenney-* 폴더 · LFS 원본은
  https://media.githubusercontent.com/media/series-ai/jam-ready-assets/main/<경로> 로 바로 받아진다)
재료를 그대로 쓰지 않고 겹치고(저음 쿵·바람 소리·반짝임) 음 높이를 바꿔 게임용 한 방 소리로 만든다.

쓰는 법:
  1) 재료 .ogg 를 한 폴더에 받는다(파일 이름은 팩 원본 그대로: impactPunch_heavy_000.ogg …)
  2) python3 tooling/towerdef_sfx.py <재료 폴더> godot/towerdef/assets/audio
     → sfx_<키>.wav (44.1kHz 모노 16bit) 를 덮어쓴다. ffmpeg·numpy 가 필요하다.
"""
import os
import subprocess
import sys
import wave

import numpy as np

SR = 44100
SRC = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = sys.argv[2] if len(sys.argv) > 2 else "."
rng = np.random.default_rng(7)
_cache = {}


def S(name):
    """재료 하나를 모노 float 로 읽는다."""
    if name not in _cache:
        p = os.path.join(SRC, name + ".ogg")
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                             check=True, capture_output=True).stdout
        a = np.frombuffer(raw, np.float32).astype(np.float64)
        _cache[name] = a / max(1e-9, np.abs(a).max())
    return _cache[name].copy()


def pitch(a, r):
    """r 배 빠르게(음 높이 r 배). r<1 이면 낮고 길어진다."""
    n = int(len(a) / r)
    return np.interp(np.arange(n) * r, np.arange(len(a)), a)


def trim(a, sec, fade=0.03):
    a = a[: int(sec * SR)].copy()
    f = min(len(a), int(fade * SR))
    if f > 0:
        a[-f:] *= np.linspace(1, 0, f) ** 2
    return a


def lp(a, hz):
    """한 극 저역 통과."""
    k = 1 - np.exp(-2 * np.pi * hz / SR)
    y = np.empty_like(a)
    s = 0.0
    for i, x in enumerate(a):
        s += k * (x - s)
        y[i] = s
    return y


def hp(a, hz):
    return a - lp(a, hz)


def thump(f0, f1, sec, decay=8.0):
    """내려가는 사인 — 가슴을 치는 저음 쿵."""
    f1 = max(f1, 50)
    t = np.arange(int(sec * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t * decay) * np.minimum(1, t / 0.002)
    # 폰·노트북 스피커는 80Hz 아래를 못 낸다 → 배음을 섞어 '쿵'이 작은 스피커에서도 들리게
    return 0.6 * (np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * env


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def whoosh(sec, hz0=300, hz1=4000):
    """올라가는 바람 소리(소환 직전 빨려 드는 느낌)."""
    n = noise(sec)
    t = np.linspace(0, 1, len(n))
    lo = lp(n, hz0)
    hi = lp(n, hz1)
    y = lo * (1 - t) + hi * t
    return y * t ** 2 / max(1e-9, np.abs(y).max())


def rumble(sec, hz=90):
    n = lp(lp(noise(sec), hz), hz)
    n /= np.abs(n).max()
    t = np.arange(len(n)) / SR
    return n * np.minimum(1, t / 0.15) * np.exp(-t * 1.6)


def mix(parts, total=None):
    """parts: [(소리, 시작초, 크기)]"""
    end = max(int(o * SR) + len(a) for a, o, g in parts)
    y = np.zeros(max(end, int((total or 0) * SR)))
    for a, o, g in parts:
        i = int(o * SR)
        y[i:i + len(a)] += a * g
    return y


def a_loud(y, win=0.1):
    """귀에 들리는 크기(A 가중 dB) — 가장 센 0.1초 구간. 저음은 크게 재도 귀엔 작게 들린다."""
    n = int(win * SR)
    f2 = np.fft.rfftfreq(n, 1 / SR) ** 2
    ra = (12194 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2)) / 0.794
    yy = np.concatenate([y, np.zeros(n)])
    best = -120.0
    for i in range(0, max(1, len(y) - n // 2), n // 4):
        sp = np.abs(np.fft.rfft(yy[i:i + n])) ** 2
        best = max(best, 10 * np.log10((sp * ra ** 2).sum() / n ** 2 * 2 + 1e-12))
    return best


def finish(y, loud=-20.0, peak_db=-1.0, fade=0.04, max_drive=3.5):
    """tanh 로 눌러 두껍게 만들면서, 귀에 들리는 크기가 loud 에 닿을 때까지 조금씩 더 누른다 → 꼬리 정리."""
    f = min(len(y), int(fade * SR))
    y = y / max(1e-9, np.abs(y).max())
    best = None
    for drive in np.arange(1.0, max_drive + 0.01, 0.1):
        z = np.tanh(y * drive)
        z[-f:] *= np.linspace(1, 0, f) ** 2
        z = z / np.abs(z).max() * 10 ** (peak_db / 20)
        best = z
        if a_loud(z) >= loud:
            break
    over = a_loud(best) - loud
    if over > 0:  # 이미 크면 줄인다(자주 나는 소리가 귀를 때리지 않게)
        best = best * 10 ** (-over / 20)
    nz = np.nonzero(np.abs(best) > 1e-4)[0]
    return best[: nz[-1] + 1] if len(nz) else best


def save(key, y):
    p = os.path.join(OUT, "sfx_%s.wav" % key)
    d = (np.clip(y, -1, 1) * 32767).astype("<i2")
    with wave.open(p, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(d.tobytes())
    print("%-8s %.2fs  %s" % (key, len(y) / SR, p))


def build():
    out = {}
    # 버튼: 짧고 단단한 '딱' — 자주 나니까 작고 가볍게
    out["click"] = finish(mix([(trim(S("select_001"), 0.05, 0.01), 0, 1.0),
                               (thump(260, 140, 0.05, 60), 0, 0.5)]), loud=-21, fade=0.01)
    # 타격(아주 자주): 주먹 한 대 — 짧게 끊어 귀가 피곤하지 않게. 세 가지 중 무작위
    for i, (src, r) in enumerate([("impactPunch_medium_000", 1.15), ("impactPunch_medium_003", 1.05), ("impactPunch_medium_001", 1.2)]):
        a = trim(pitch(S(src), r), 0.16, 0.06)
        out["hit" if i == 0 else "hit%d" % (i + 1)] = finish(mix([(a, 0, 1.0), (thump(180, 90, 0.1, 30), 0, 0.35)]), loud=-24)
    # 처치: 묵직한 한 방 + 저음 쿵 + 부서지는 소리
    out["kill"] = finish(mix([(trim(pitch(S("impactPunch_heavy_002"), 0.95), 0.4), 0, 1.0),
                              (thump(120, 45, 0.3, 11), 0, 0.55),
                              (trim(pitch(S("impactWood_heavy_002"), 1.3), 0.18), 0.01, 0.35)]), loud=-18)
    # 소환: 빨려 드는 바람 → 쾅(나무+저음) → 반짝
    w = whoosh(0.24)
    out["summon"] = finish(mix([(w, 0, 0.55),
                                (S("impactWood_heavy_000"), 0.22, 0.9), (trim(S("impactPunch_medium_002"), 0.3), 0.22, 0.8),
                                (thump(110, 38, 0.55, 6), 0.22, 1.0),
                                (trim(pitch(S("impactGlass_light_002"), 1.4), 0.25), 0.26, 0.3)]), loud=-15)
    # 합성: 쇠붙이 두 개가 부딪혀 하나가 되는 소리 + 큰 저음 + 맑은 여운
    out["merge"] = finish(mix([(S("impactMetal_heavy_001"), 0, 1.0), (S("impactMetal_medium_000"), 0.02, 0.6),
                               (S("impactPunch_heavy_000"), 0.0, 0.8),
                               (thump(95, 34, 0.7, 5), 0, 1.0),
                               (pitch(S("impactBell_heavy_004"), 1.5), 0.05, 0.35),
                               (trim(pitch(S("impactGlass_light_000"), 1.8), 0.2), 0.12, 0.25)]), loud=-14)
    # 강화: 대장간 망치 '깡' 두 번(두 번째가 더 높게) + 종소리
    out["upgrade"] = finish(mix([(trim(pitch(S("impactMetal_heavy_003"), 0.9), 0.2), 0, 0.9),
                                 (trim(pitch(S("impactMetal_heavy_003"), 1.2), 0.2), 0.13, 0.9),
                                 (thump(150, 70, 0.2, 14), 0.13, 0.6),
                                 (trim(pitch(S("impactBell_heavy_003"), 1.25), 0.55, 0.25), 0.13, 0.55)]), loud=-16)
    # 보스 등장: 북 세 번(점점 세게) + 땅울림 + 낮은 종
    drum = pitch(S("impactSoft_heavy_000"), 0.7)
    crack = trim(pitch(S("impactPunch_heavy_001"), 0.9), 0.35)
    out["boss"] = finish(mix([(drum, 0, 0.5), (crack, 0, 0.9), (thump(70, 32, 0.5, 6), 0, 0.3),
                              (drum, 0.3, 0.6), (crack, 0.3, 1.1), (thump(70, 32, 0.5, 6), 0.3, 0.4),
                              (pitch(S("impactSoft_heavy_002"), 0.6), 0.6, 1.0), (pitch(S("impactPunch_heavy_003"), 0.8), 0.6, 1.3), (trim(pitch(S("impactMetal_heavy_001"), 0.7), 0.4), 0.6, 0.6),
                              (thump(60, 28, 0.9, 3.5), 0.6, 0.5),
                              (rumble(1.3), 0.0, 0.3),
                              (trim(pitch(S("impactBell_heavy_000"), 0.55), 1.4, 0.5), 0.6, 0.45)]), loud=-13, fade=0.3)
    # 웨이브 시작: 출정 북 두 번
    out["wave"] = finish(mix([(pitch(S("impactSoft_heavy_001"), 0.85), 0, 0.8), (thump(90, 40, 0.3, 9), 0, 0.45),
                              (trim(pitch(S("impactPunch_medium_004"), 0.9), 0.3), 0, 0.7),
                              (pitch(S("impactPunch_heavy_004"), 0.8), 0.17, 0.9), (thump(80, 36, 0.45, 7), 0.17, 0.55)]),
                         loud=-15)
    # 진영 피해(적이 빠져나감): 철판에 '쾅' + 짧은 경고 저음
    out["leak"] = finish(mix([(trim(S("impactPlate_heavy_001"), 0.3), 0, 0.9),
                              (thump(140, 55, 0.3, 9), 0, 0.9),
                              (hp(noise(0.08), 2000) * np.linspace(1, 0, int(0.08 * SR)), 0, 0.15)]), loud=-17)
    # 승리: 올라가는 스틸드럼 가락 + 시작 쾅 + 반짝 종
    out["win"] = finish(mix([(thump(100, 40, 0.6, 5), 0, 0.9), (S("impactPunch_heavy_000"), 0, 0.6),
                             (S("jingles-steel_00"), 0.05, 0.9),
                             (pitch(S("impactBell_heavy_002"), 1.5), 0.85, 0.35)]), loud=-13, fade=0.15)
    # 패배: 내려가는 가락을 낮게 + 무너지는 쿵
    out["lose"] = finish(mix([(pitch(S("jingles-steel_15"), 0.8), 0.0, 0.9),
                              (pitch(S("impactSoft_heavy_003"), 0.55), 0.0, 0.9), (thump(70, 25, 1.0, 3), 0, 0.8),
                              (rumble(1.4, 70), 0.0, 0.4)]), loud=-16, fade=0.2)
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k, y in build().items():
        save(k, y)
