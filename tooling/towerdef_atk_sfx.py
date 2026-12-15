#!/usr/bin/env python3
"""스쿼드 타워디펜스 — 타워별 공격 소리 만들기 (2026-12-15 사장님 「타워의 공격사운드 전부 제각각으로 분리」).

재료 파일 없이 숫자로 합성한다(사인·톱니·네모파 + 잡음 + 음 높이 미끄럼). 같은 입력이면 늘 같은 소리가 나온다.
능력(AB 키)마다 하나씩: godot/towerdef/assets/audio/sfx_atk_<키>.wav (44.1kHz 모노 16bit, 0.06~0.32초)

쓰는 법:  python3 tooling/towerdef_atk_sfx.py godot/towerdef/assets/audio
그 뒤 Godot 가 .import 를 만들도록 한 번 `godot --headless --path godot/towerdef --import` 를 돌린다.
"""
import os
import sys
import wave

import numpy as np

SR = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def T(sec):
    return np.arange(int(sec * SR)) / SR


def env(n, a=0.004, d=8.0):
    """빠른 어택 + 지수 감쇠."""
    t = np.arange(n) / SR
    e = np.exp(-t * d)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def osc(f0, f1, sec, wave_="sine", curve=1.0):
    """f0 → f1 로 미끄러지는 발진기."""
    t = T(sec)
    x = (t / sec) ** curve
    f = f0 + (f1 - f0) * x
    ph = 2 * np.pi * np.cumsum(f) / SR
    if wave_ == "sine":
        return np.sin(ph)
    if wave_ == "tri":
        return 2 / np.pi * np.arcsin(np.sin(ph))
    if wave_ == "saw":
        return 2 * ((ph / (2 * np.pi)) % 1.0) - 1
    if wave_ == "sq":
        return np.sign(np.sin(ph)) * 0.7
    raise ValueError(wave_)


def noise(sec, seed):
    return np.random.default_rng(seed).uniform(-1, 1, int(sec * SR))


def lp(a, hz):
    k = 1 - np.exp(-2 * np.pi * hz / SR)
    y = np.empty_like(a)
    s = 0.0
    for i, v in enumerate(a):
        s += k * (v - s)
        y[i] = s
    return y


def hp(a, hz):
    return a - lp(a, hz)


def bp(a, lo, hi):
    return lp(hp(a, lo), hi)


def mix(*parts):
    n = max(len(p) for p in parts)
    y = np.zeros(n)
    for p in parts:
        y[: len(p)] += p
    return y


def delay(a, sec, g):
    d = int(sec * SR)
    y = np.concatenate([a, np.zeros(d)])
    y[d:] += a * g
    return y


def fin(a, rms=0.13, peak=0.8, tail=0.012):
    """소리 크기를 기존 타격음(RMS 0.13~0.15)에 맞춘다 — 봉우리는 peak 를 넘지 않게."""
    a = a.copy()
    f = min(len(a), int(tail * SR))
    if f:
        a[-f:] *= np.linspace(1, 0, f)
    g = rms / max(np.sqrt((a ** 2).mean()), 1e-9)
    g = min(g, peak / max(np.abs(a).max(), 1e-9))
    return a * g


# ── 소리 조각 ──
def pew(f0, f1, sec, w="sq", d=18, seed=1):
    a = osc(f0, f1, sec, w, 0.6) * env(int(sec * SR), 0.002, d)
    return mix(a, bp(noise(0.02, seed), 2000, 7000) * env(int(0.02 * SR), 0.001, 120) * 0.5)


def thud(f0, f1, sec, d=14):
    return osc(f0, f1, sec, "sine", 0.4) * env(int(sec * SR), 0.002, d)


def burst(sec, lo, hi, d, seed):
    return bp(noise(sec, seed), lo, hi) * env(int(sec * SR), 0.002, d)


def bell(f, sec, d=10, ratio=2.76):
    t = T(sec)
    e = env(len(t), 0.002, d)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t * d * 2)) * e


def zap(f0, f1, sec, seed):
    a = osc(f0, f1, sec, "saw", 0.5)
    jit = np.sign(noise(sec, seed)) * (np.random.default_rng(seed).uniform(0, 1, int(sec * SR)) > 0.85)
    return lp(a * 0.7 + jit * 0.5, 6000) * env(int(sec * SR), 0.002, 14)


def crackle(sec, seed, dens=0.02):
    r = np.random.default_rng(seed)
    a = np.zeros(int(sec * SR))
    idx = r.choice(len(a), int(len(a) * dens), replace=False)
    a[idx] = r.uniform(-1, 1, len(idx))
    return lp(a, 5000) * 3


SOUNDS = {
    # 원딜 — 짧고 높은 총소리 계열
    "rapid": lambda: pew(1500, 700, 0.07, "sq", 30, 11),
    "pierce": lambda: mix(burst(0.16, 1500, 6000, 14, 12) * 0.8, osc(900, 300, 0.16, "saw", 0.5) * env(int(0.16 * SR), 0.004, 16) * 0.5),
    "snipe": lambda: mix(burst(0.05, 800, 9000, 60, 13) * 1.4, thud(220, 60, 0.28, 11), delay(burst(0.06, 600, 3000, 40, 14), 0.09, 0.35) * 0.4),
    # 미드 — 마법
    "blast": lambda: mix(thud(140, 40, 0.3, 9), burst(0.3, 80, 1800, 10, 15) * 0.9),
    "chain": lambda: zap(1400, 500, 0.16, 16),
    "burn": lambda: mix(crackle(0.26, 17, 0.03), burst(0.26, 300, 2500, 8, 18) * 0.5, thud(180, 90, 0.12, 20) * 0.5),
    # 정글 — 근접 베기·찌르기
    "execute": lambda: mix(burst(0.12, 2500, 9000, 22, 19), osc(2400, 900, 0.12, "saw", 0.3) * env(int(0.12 * SR), 0.002, 25) * 0.4, thud(110, 50, 0.14, 18) * 0.7),
    "bleed": lambda: mix(burst(0.1, 1800, 7000, 30, 20), osc(1700, 1100, 0.09, "tri", 1) * env(int(0.09 * SR), 0.002, 35) * 0.35),
    "smash": lambda: mix(thud(95, 38, 0.24, 11), burst(0.08, 200, 2400, 40, 21) * 0.8),
    # 탑 — 둔탁한 타격
    "knock": lambda: mix(thud(160, 55, 0.18, 15), burst(0.05, 300, 3000, 50, 22) * 0.6, osc(400, 900, 0.1, "sine", 1) * env(int(0.1 * SR), 0.01, 25) * 0.3),
    "stun": lambda: mix(thud(330, 180, 0.12, 22), bell(1300, 0.22, 14) * 0.35),
    "quake": lambda: mix(thud(70, 32, 0.32, 7), lp(noise(0.32, 23), 400) * env(int(0.32 * SR), 0.01, 8) * 0.8),
    # 서폿 — 맑고 가벼운
    "slow": lambda: mix(bell(1760, 0.24, 11, 2.4) * 0.8, burst(0.18, 4000, 12000, 18, 24) * 0.35),
    "cheer": lambda: mix(bell(1046, 0.14, 18) * 0.7, bell(1318, 0.14, 18) * 0.5),
    "rally": lambda: mix(bell(784, 0.18, 14) * 0.6, delay(bell(1175, 0.14, 16) * 0.6, 0.05, 1.0)),
    "melt": lambda: mix(osc(500, 180, 0.2, "sine", 0.7) * env(int(0.2 * SR), 0.004, 12), burst(0.2, 600, 3000, 12, 25) * 0.4),
    "allow": lambda: mix(bell(2093, 0.12, 22) * 0.7, delay(bell(2637, 0.1, 25) * 0.6, 0.04, 1.0)),
    # 고유 능력
    "card": lambda: mix(burst(0.06, 2500, 9000, 45, 26), osc(1200, 1500, 0.06, "tri", 1) * env(int(0.06 * SR), 0.002, 40) * 0.3, delay(burst(0.04, 3000, 9000, 60, 27), 0.035, 0.6)),
    "focus": lambda: mix(osc(2600, 3200, 0.05, "sine", 1) * env(int(0.05 * SR), 0.002, 30) * 0.4, delay(mix(burst(0.05, 900, 9000, 60, 28) * 1.3, thud(260, 70, 0.26, 12)), 0.035, 1.0)),
    "doom": lambda: mix(thud(110, 30, 0.34, 7), burst(0.34, 60, 1200, 8, 29), osc(300, 120, 0.3, "saw", 0.6) * env(int(0.3 * SR), 0.01, 10) * 0.25),
    "wall": lambda: mix(thud(80, 35, 0.26, 10), burst(0.07, 150, 1500, 45, 30)),
    "burger": lambda: mix(zap(900, 1600, 0.14, 31) * 0.8, osc(300, 600, 0.1, "sq", 1) * env(int(0.1 * SR), 0.002, 30) * 0.25),
    "swap": lambda: mix(osc(500, 1200, 0.1, "tri", 1) * env(int(0.1 * SR), 0.004, 20), thud(200, 90, 0.1, 25) * 0.6),
    "loner": lambda: pew(1150, 520, 0.065, "saw", 34, 32),
    "roulette": lambda: mix(*[delay(bell(f, 0.06, 40) * 0.6, i * 0.03, 1.0) for i, f in enumerate([1200, 1600, 1350, 1900])]),
    "salute": lambda: mix(burst(0.04, 700, 6000, 70, 33), thud(180, 80, 0.07, 30) * 0.8),
    "charm": lambda: mix(osc(880, 1320, 0.16, "sine", 0.5) * env(int(0.16 * SR), 0.01, 12) * 0.8, osc(1320, 1760, 0.12, "sine", 0.5) * env(int(0.12 * SR), 0.01, 16) * 0.4),
    "hair": lambda: mix(burst(0.07, 3000, 11000, 40, 34), osc(3000, 2000, 0.07, "saw", 1) * env(int(0.07 * SR), 0.002, 45) * 0.3),
    "dating": lambda: mix(bell(1568, 0.16, 15) * 0.6, delay(bell(2093, 0.12, 18) * 0.5, 0.06, 1.0), zap(1600, 1000, 0.08, 35) * 0.3),
    "picky": lambda: mix(thud(240, 120, 0.12, 22), osc(800, 1000, 0.08, "sq", 1) * env(int(0.08 * SR), 0.002, 30) * 0.3),
    "rob": lambda: mix(burst(0.06, 1500, 6000, 45, 36) * 0.6, bell(2349, 0.1, 25) * 0.5),
    "steal": lambda: mix(osc(1800, 600, 0.09, "tri", 0.4) * env(int(0.09 * SR), 0.002, 25) * 0.6, burst(0.05, 2000, 8000, 50, 37) * 0.5),
    "huh": lambda: mix(thud(130, 60, 0.22, 11), osc(220, 330, 0.18, "saw", 1) * env(int(0.18 * SR), 0.01, 12) * 0.3),
    "dragon": lambda: mix(burst(0.3, 100, 2200, 7, 38), crackle(0.3, 39, 0.04) * 0.8, osc(150, 70, 0.3, "saw", 0.5) * env(int(0.3 * SR), 0.02, 8) * 0.3),
    "snack": lambda: mix(bell(659, 0.16, 15) * 0.6, bell(988, 0.16, 15) * 0.5, delay(bell(1318, 0.12, 18) * 0.5, 0.05, 1.0)),
    "jjip": lambda: mix(burst(0.05, 1200, 7000, 55, 40), thud(150, 70, 0.08, 28) * 0.7),
    "belt": lambda: mix(thud(90, 40, 0.3, 9), osc(600, 600, 0.2, "sq", 1) * env(int(0.2 * SR), 0.004, 14) * 0.25, burst(0.1, 200, 2000, 30, 41) * 0.6),
    "joker": lambda: mix(osc(600, 900, 0.1, "tri", 1) * env(int(0.1 * SR), 0.003, 22), burst(0.04, 1500, 6000, 60, 42) * 0.5),
}


def save(path, a):
    s = np.clip(a * 32767, -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(s.tobytes())


def main():
    os.makedirs(OUT, exist_ok=True)
    for k, fn in SOUNDS.items():
        a = fin(fn())
        save(os.path.join(OUT, "sfx_atk_%s.wav" % k), a)
        print(k, round(len(a) / SR, 3))


if __name__ == "__main__":
    main()
