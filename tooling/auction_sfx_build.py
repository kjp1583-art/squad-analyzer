# -*- coding: utf-8 -*-
"""경매 효과음 3종(입찰·낙찰·유찰) 오리지널 합성 — assets/auction/sfx/{bid,sold,pass}.mp3

  사용: python3 tooling/auction_sfx_build.py
  · 외부 샘플·저작물 없이 numpy 로 파형을 직접 합성하고 ffmpeg(libmp3lame)로 96kbps MP3 로 인코딩한다.
  · bid  ~0.32s : 짧고 또렷한 2음 핑(클릭 + 상승 사인 벨)
  · sold ~1.05s : 아르페지오 차임 + 브라스 히트 + 낮은 쿵(임팩트)
  · pass ~0.72s : 내려가는 두 음(부드러운 톤 · 짧게 꺼짐)
"""
import math
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "auction", "sfx")


def _t(dur):
    return np.arange(int(round(SR * dur))) / SR


def _env(n, a=0.006, gate=None, decay=0.12, hold_until=None):
    """어택 → (게이트 유지) → 지수 감쇠.  n 샘플 길이."""
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(a, 1e-5))
    if hold_until is not None:
        fall = np.clip(t - hold_until, 0, None)
        e = e * np.exp(-fall / max(decay, 1e-5))
        return e
    return e * np.exp(-t / max(decay, 1e-5))


def _sine(freq, dur, phase=0.0):
    t = _t(dur)
    return np.sin(2 * math.pi * freq * t + phase)


def _glide(f0, f1, dur, curve=1.0):
    """f0 → f1 로 지수적으로 미끄러지는 위상 연속 사인."""
    t = _t(dur)
    k = (t / max(dur, 1e-5)) ** curve
    f = f0 * (f1 / f0) ** k
    phase = 2 * math.pi * np.cumsum(f) / SR
    return np.sin(phase)


def _tri(freq, dur):
    t = _t(dur)
    x = 2 * math.pi * freq * t
    return (2 / math.pi) * np.arcsin(np.sin(x))


def _place(buf, sig, at_sec, gain=1.0):
    i = int(round(at_sec * SR))
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += sig[:n] * gain
    return buf


def _normalize(buf, peak=0.92):
    m = float(np.max(np.abs(buf))) or 1.0
    return buf * (peak / m)


def _fade_out(buf, sec=0.02):
    n = min(len(buf), int(SR * sec))
    if n > 0:
        buf[-n:] *= np.linspace(1.0, 0.0, n) ** 1.5
    return buf


def make_bid():
    n = int(SR * 0.32)
    buf = np.zeros(n)
    # 1) 아주 짧은 클릭(노이즈 버스트) — 또렷한 어택
    rng = np.random.default_rng(11)
    click = rng.standard_normal(int(SR * 0.012)) * np.exp(-np.arange(int(SR * 0.012)) / (SR * 0.0028))
    click = click - np.convolve(click, np.ones(8) / 8, mode="same")    # 살짝 밝게
    _place(buf, click, 0.0, 0.30)
    # 2) 상승 2음 핑 — E6(1318.5) → B6(1975.5)
    s1 = _sine(1318.5, 0.30) * _env(int(SR * 0.30), a=0.004, decay=0.085) + 0.35 * _sine(2637.0, 0.30) * _env(int(SR * 0.30), a=0.003, decay=0.05)
    s2 = _sine(1975.5, 0.24) * _env(int(SR * 0.24), a=0.004, decay=0.075) + 0.30 * _sine(3951.0, 0.24) * _env(int(SR * 0.24), a=0.003, decay=0.045)
    _place(buf, s1, 0.004, 0.55)
    _place(buf, s2, 0.072, 0.62)
    # 3) 살짝 따뜻한 바디
    _place(buf, _tri(659.25, 0.16) * _env(int(SR * 0.16), a=0.005, decay=0.06), 0.072, 0.16)
    return _fade_out(_normalize(buf, 0.9), 0.015)


def make_sold():
    n = int(SR * 1.05)
    buf = np.zeros(n)
    # 1) 브라스 히트(낮은 쿵 + 중역 소스)
    thump = _glide(150.0, 58.0, 0.30, curve=0.55) * _env(int(SR * 0.30), a=0.004, decay=0.11)
    _place(buf, thump, 0.0, 0.75)
    # 2) 아르페지오 차임 (C5 - E5 - G5 - C6) — 방송 낙찰 차임
    notes = [(523.25, 0.0, 0.50), (659.25, 0.065, 0.50), (783.99, 0.130, 0.52), (1046.50, 0.195, 0.62)]
    for f, at, g in notes:
        d = 0.95 - at
        m = int(SR * d)
        bell = (_sine(f, d) * _env(m, a=0.004, decay=0.30)
                + 0.42 * _sine(f * 2.0, d) * _env(m, a=0.003, decay=0.17)
                + 0.24 * _sine(f * 3.01, d) * _env(m, a=0.003, decay=0.09)
                + 0.12 * _tri(f * 0.5, d) * _env(m, a=0.006, decay=0.34))
        _place(buf, bell, at, g)
    # 3) 고역 심머(짧은 반짝임)
    rng = np.random.default_rng(29)
    sh = rng.standard_normal(int(SR * 0.22))
    sh = sh - np.convolve(sh, np.ones(4) / 4, mode="same")
    sh *= np.exp(-np.arange(len(sh)) / (SR * 0.055))
    hp = np.diff(sh, prepend=0.0)
    _place(buf, hp, 0.195, 0.10)
    return _fade_out(_normalize(buf, 0.94), 0.04)


def make_pass():
    n = int(SR * 0.72)
    buf = np.zeros(n)
    # 내려가는 두 음(유찰) — E5 → A4 → E4 로 살짝 부드럽게
    segs = [(659.25, 0.0, 0.20, 0.52), (440.00, 0.16, 0.24, 0.56), (329.63, 0.38, 0.34, 0.62)]
    for f, at, d, g in segs:
        m = int(SR * d)
        tone = (_glide(f * 1.02, f * 0.985, d, curve=0.8) * _env(m, a=0.012, hold_until=0.5 * d, decay=0.11)
                + 0.30 * _tri(f * 2.0, d)[:m] * _env(m, a=0.010, hold_until=0.45 * d, decay=0.07))
        _place(buf, tone, at, g)
    # 아주 살짝 낮은 배음(쉿)
    rng = np.random.default_rng(41)
    air = rng.standard_normal(int(SR * 0.5))
    air = np.convolve(air, np.ones(24) / 24, mode="same") * np.exp(-np.arange(len(air)) / (SR * 0.16))
    _place(buf, air, 0.10, 0.05)
    return _fade_out(_normalize(buf, 0.86), 0.03)


def write_mp3(name, samples, bitrate="96k"):
    os.makedirs(OUT_DIR, exist_ok=True)
    pcm = np.int16(np.clip(samples, -1.0, 1.0) * 32767.0)
    tmp_dir = tempfile.mkdtemp(prefix="aucsfx_")
    wav_path = os.path.join(tmp_dir, name + ".wav")
    out_path = os.path.join(OUT_DIR, name + ".mp3")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", wav_path,
           "-codec:a", "libmp3lame", "-b:a", bitrate, "-ar", str(SR), "-ac", "1",
           "-metadata", "title=SQUAD.GG Auction SFX " + name, "-metadata", "artist=SQUAD.GG Original", out_path]
    subprocess.run(cmd, check=True)
    try:
        os.remove(wav_path)
        os.rmdir(tmp_dir)
    except OSError:
        pass
    return out_path, os.path.getsize(out_path), len(samples) / float(SR)


def main():
    made = []
    for name, fn in (("bid", make_bid), ("sold", make_sold), ("pass", make_pass)):
        path, size, dur = write_mp3(name, fn())
        made.append((name, size, dur))
        print("%-5s %7d bytes  %.2fs  %s" % (name, size, dur, os.path.relpath(path, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
