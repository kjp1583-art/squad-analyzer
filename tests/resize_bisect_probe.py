# -*- coding: utf-8 -*-
"""🔪 분석기 창 크기 조절 — 어느 부분이 무거운지 가르는 측정기 (2026-12-05).

    python tests/resize_bisect_probe.py [desktop 폴더]

창을 띄운 뒤 '한 걸음(8px) 크기 변경 + 처리' 시간을 10번 재고(중앙값), 화면 조각을 하나씩 숨기며 다시 잰다.
조각별 위젯 수(실제 Windows 창 핸들 수)도 같이 적는다. 글자 배율·카드 다시 그리기는 막아 두고 '배치'만 잰다.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
args = [a for a in sys.argv[1:] if not a.startswith("--")]
DESKTOP = os.path.abspath(args[0]) if args and os.path.isdir(args[0]) else os.path.join(os.path.dirname(HERE), "desktop")
import _analyzer_headless as H  # noqa: E402
H.DESKTOP = DESKTOP
import tkinter as tk  # noqa: E402

OUT = []


def count(w):
    n = 1
    for c in w.winfo_children():
        n += count(c)
    return n


def driver(root, S):
    def pump(sec):
        end = time.time() + sec
        while time.time() < end:
            root.update()
            time.sleep(0.005)

    pump(float(os.environ.get("WARM", "6")))
    S._RESIZE_AT[0] = time.time() + 3600          # '드래그 중'으로 고정 → 배율·카드 재계산은 안 돈다(배치만 잰다)
    w, h = 1560, 1045
    root.geometry(f"{w}x{h}")
    pump(1.0)

    def step_ms(n=10):
        nonlocal w
        ts = []
        for i in range(n):
            w += 8 if i % 2 == 0 else -8
            t = time.perf_counter()
            root.geometry(f"{w}x{h}")
            root.update()
            ts.append((time.perf_counter() - t) * 1000)
            S._RESIZE_AT[0] = time.time() + 3600
        ts.sort()
        return round(ts[len(ts) // 2], 1)

    OUT.append({"stage": "전체", "widgets": count(root), "step_ms": step_ms()})
    # 그림(PhotoImage)을 얹은 라벨 수 — Windows Tk 는 그림을 매번 다시 그리는 비용이 크다(특히 알파 채널)
    def walk(x):
        yield x
        for c in x.winfo_children():
            yield from walk(c)
    imgs = []
    for x in walk(root):
        try:
            if x.winfo_class() == "Label" and str(x.cget("image")):
                imgs.append(x)
        except Exception:
            pass
    OUT.append({"image_labels": len(imgs)})
    saved = [(x, x.cget("image")) for x in imgs]
    for x, _ in saved:
        try: x.configure(image="")
        except Exception: pass
    OUT.append({"stage": "그림 전부 뗌", "widgets": count(root), "step_ms": step_ms()})
    for x, im in saved:
        try: x.configure(image=im)
        except Exception: pass
    OUT.append({"stage": "그림 다시 붙임", "widgets": count(root), "step_ms": step_ms()})
    # 조각을 큰 순서대로 하나씩 숨긴다(pack/grid_forget). 숨긴 건 다시 안 붙인다(누적).
    kids = [c for c in root.winfo_children() if c.winfo_ismapped()]
    tops = sorted(kids, key=count, reverse=True)
    detail = []
    for c in tops:
        detail.append({"widget": str(c), "class": c.winfo_class(), "widgets": count(c),
                       "w": c.winfo_width(), "h": c.winfo_height()})
    OUT.append({"top_level_parts": detail})
    # 본문(body) 안쪽 3칸도 따로
    body = max(tops, key=count) if tops else None
    if body is not None:
        inner = sorted([c for c in body.winfo_children() if c.winfo_ismapped()], key=count, reverse=True)
        OUT.append({"body_parts": [{"widget": str(c), "widgets": count(c)} for c in inner]})
        for c in inner:
            mgr = c.winfo_manager()
            n = count(c)
            try:
                (c.grid_remove if mgr == "grid" else c.pack_forget)()
            except Exception:
                pass
            OUT.append({"stage": f"body 조각 숨김 {c} ({n}개)", "widgets": count(root), "step_ms": step_ms()})
    for c in tops:
        if c is body or not c.winfo_ismapped():
            continue
        n = count(c)
        try:
            c.pack_forget()
        except Exception:
            pass
        OUT.append({"stage": f"상위 조각 숨김 {c} ({n}개)", "widgets": count(root), "step_ms": step_ms()})
    root.destroy()


def main():
    S = H.load_analyzer()
    S.stealth_monitor = lambda *a, **k: None
    tk.Tk.mainloop = lambda self, n=0: driver(self, S)
    S.create_graphic_ui()
    for o in OUT:
        print("BISECT " + json.dumps(o, ensure_ascii=False), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
