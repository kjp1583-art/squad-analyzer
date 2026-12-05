# -*- coding: utf-8 -*-
"""📏 분석기 창 크기 조절 렉 측정기 (2026-12-05) — 실제 창을 띄워 '드래그'를 흉내 내고 멈춤 시간을 잰다.

    python tests/resize_lag_probe.py [desktop 폴더 경로] [--runs 3] [--profile]

- 분석기 GUI(create_graphic_ui)를 진짜로 띄운다. LCU 감시(stealth_monitor)는 끄고, 네트워크 스레드는 원래대로.
- 드래그: 8px씩 160걸음(16ms 간격, 20걸음마다 0.18초 멈춤) → 마지막에 다른 크기로 놓고 1.5초 지켜본다.
- 재는 값
    drag_step_*  : 한 걸음(geometry 변경 + 그 처리)에 걸린 시간
    freeze_max   : 놓은 뒤 메인루프가 2ms 타이머를 못 돌린 최장 간격 = 화면이 실제로 멈춘 시간
    cards/scale  : 그 동안 카드 그림 재생성 수 / 글자 배율 변경 수
- Windows 에선 진짜 tkinter·DPI 로 돈다. Linux 는 xvfb-run 으로(TKSCALE=1.67 로 125% 흉내).
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
args = [a for a in sys.argv[1:] if not a.startswith("--")]
RUNS = 1
for i, a in enumerate(sys.argv):
    if a == "--runs" and i + 1 < len(sys.argv):
        RUNS = int(sys.argv[i + 1])
PROFILE = "--profile" in sys.argv
if args and os.path.isdir(args[0]):
    DESKTOP = os.path.abspath(args[0])
else:
    DESKTOP = os.path.join(os.path.dirname(HERE), "desktop")

import _analyzer_headless as H  # noqa: E402
H.DESKTOP = DESKTOP
import tkinter as tk  # noqa: E402

RES = {}
HOLD = [False]


def driver(root, S, cnt):
    def pump(sec):
        end = time.time() + sec
        while time.time() < end:
            root.update()
            time.sleep(0.005)

    pump(float(os.environ.get("WARM", "6")))
    w, h = 1560, 1045
    root.geometry(f"{w}x{h}")
    pump(1.5)
    cnt["card"] = 0
    cnt["scale"] = 0
    HOLD[0] = True          # 마우스 버튼을 누른 채 끄는 중(v84.12 이상은 이걸 보고 본문을 고정한다)
    drag = []
    for i in range(160):
        d = 8 if (i // 40) % 2 == 0 else -8
        w += d
        h += d // 2
        t = time.perf_counter()
        root.geometry(f"{w}x{h}")
        root.update()
        drag.append((time.perf_counter() - t) * 1000)
        time.sleep(0.016)
        if i % 20 == 19:
            tt = time.time()
            while time.time() - tt < 0.18:
                t = time.perf_counter()
                root.update()
                drag.append((time.perf_counter() - t) * 1000)
                time.sleep(0.005)
    # 놓기 — 시작과 다른 크기에서 끝낸다(글자 배율이 실제로 바뀌는 경우)
    root.geometry(f"{w + 60}x{h + 40}")
    root.update()
    HOLD[0] = False         # 버튼을 뗀다
    ts = [time.perf_counter()]

    def probe():
        ts.append(time.perf_counter())
        root.after(2, probe)

    prof = None
    if PROFILE:
        import cProfile
        prof = cProfile.Profile()
        prof.enable()
    root.after(2, probe)
    end = time.time() + 1.5
    while time.time() < end:
        root.tk.dooneevent(0)
    if prof:
        prof.disable()
        import pstats
        pstats.Stats(prof).sort_stats("cumulative").print_stats(30)
    gaps = [(ts[i] - ts[i - 1]) * 1000 for i in range(1, len(ts))]
    drag.sort()
    RES.update({
        "drag_step_p50": round(drag[len(drag) // 2], 1),
        "drag_step_p90": round(drag[int(len(drag) * 0.9)], 1),
        "drag_step_max": round(drag[-1], 1),
        "freeze_max": round(max(gaps), 1),
        "freeze_over_16ms": sum(1 for g in gaps if g > 16),
        "cards": cnt["card"], "scale": cnt["scale"],
        "tk_scaling": round(float(root.tk.call("tk", "scaling")), 2),
        "screen": f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}",
    })
    root.destroy()


def main():
    _oi = tk.Tk.__init__

    def _ni(self, *a, **k):
        _oi(self, *a, **k)
        sc = os.environ.get("TKSCALE")
        if sc:
            self.tk.call("tk", "scaling", float(sc))
    tk.Tk.__init__ = _ni
    S = H.load_analyzer()
    S.stealth_monitor = lambda *a, **k: None      # LCU 감시·게임 기록은 끈다(측정만)
    if hasattr(S, "_mouse_down"):
        S._mouse_down = lambda: HOLD[0]           # 실제 마우스 대신 측정기가 '누름/뗌'을 흉내 낸다
    cnt = {"card": 0, "scale": 0}
    _sc = S.CARD.slot_card if getattr(S, "CARD", None) else None
    if _sc:
        def _c(*a, **k):
            cnt["card"] += 1
            return _sc(*a, **k)
        S.CARD.slot_card = _c
    _us = S.ui_scale_apply

    def _u(x):
        b = S._UI_SCALE[0]
        _us(x)
        if S._UI_SCALE[0] != b:
            cnt["scale"] += 1
    S.ui_scale_apply = _u
    tk.Tk.mainloop = lambda self, n=0: driver(self, S, cnt)
    S.create_graphic_ui()
    print("RESULT " + json.dumps(dict(RES, version=getattr(S, "CURRENT_VERSION", "?")), ensure_ascii=False), flush=True)
    os._exit(0)


if __name__ == "__main__":
    if RUNS > 1:
        import subprocess
        for _ in range(RUNS):
            subprocess.run([sys.executable] + [a for a in sys.argv if a not in ("--runs", str(RUNS))])
    else:
        main()
