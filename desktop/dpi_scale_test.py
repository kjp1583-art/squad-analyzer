"""윈도우 디스플레이 배율과 상관없이 분석기를 100% 크기로 고정하는지 확인(2026-12-15 사장님 요청).

   - create_graphic_ui 가 창을 만들기 '전에' DPI 인식을 선언하고, Tk() 를 만든 '바로 뒤'(다른 위젯·폰트보다 먼저)
     tk scaling 을 96/72 로 고정하는지 AST 로 본다.
   - 도우미 두 개(_dpi_aware_process / _lock_tk_scaling_100)를 소스에서 떼어 가짜 ctypes·가짜 root 로 실행해 본다.
   - tkinter 가 있는 환경(Windows 등)이면 실제 Tk 로 125%·150% 값을 넣어 두고 고정 후 1.333 으로 돌아오는지 본다.

   python3 desktop/dpi_scale_test.py
"""
import ast
import os
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_PATH = os.path.join(HERE, "squad_analyzer.py")

with open(SRC_PATH, encoding="utf-8") as _f:
    SRC = _f.read()
TREE = ast.parse(SRC)


def _func(name):
    for n in TREE.body:
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(f"{name} 없음")


def _call_name(node):
    f = node.func
    if isinstance(f, ast.Name): return f.id
    if isinstance(f, ast.Attribute):
        base = f.value.id if isinstance(f.value, ast.Name) else "?"
        return f"{base}.{f.attr}"
    return "?"


def _load_helpers(fake_ctypes):
    """도우미 함수·상수만 떼어 실행한다(squad_analyzer 전체 import 는 Windows 전용이라 불가)."""
    want = {"UI_TK_SCALING_100", "_dpi_aware_process", "_lock_tk_scaling_100"}
    body = []
    for n in TREE.body:
        if isinstance(n, ast.FunctionDef) and n.name in want: body.append(n)
        elif isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in want for t in n.targets): body.append(n)
    mod = ast.Module(body=body, type_ignores=[])
    ns = {"ctypes": fake_ctypes}
    exec(compile(mod, SRC_PATH, "exec"), ns)
    return ns


class FakeRoot:
    def __init__(self, windowingsystem="win32"):
        self.calls = []
        self.windowingsystem = windowingsystem
        self.tk = types.SimpleNamespace(call=self._call)

    def _call(self, *a):
        if tuple(a) == ("tk", "windowingsystem"):
            return self.windowingsystem
        self.calls.append(a)


class DpiScaleTest(unittest.TestCase):
    def test_constant_is_100_percent(self):
        ns = _load_helpers(types.SimpleNamespace())
        self.assertAlmostEqual(ns["UI_TK_SCALING_100"], 96 / 72)

    def test_order_in_create_graphic_ui(self):
        fn = _func("create_graphic_ui")
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
        calls.sort(key=lambda n: (n.lineno, n.col_offset))
        names = [_call_name(c) for c in calls]
        self.assertIn("tk.Tk", names)
        i_tk = names.index("tk.Tk")
        self.assertIn("_dpi_aware_process", names[:i_tk], "DPI 인식 선언은 Tk() 보다 먼저")
        self.assertEqual(names[i_tk + 1], "_lock_tk_scaling_100", "Tk() 바로 다음에 배율 고정(폰트·위젯보다 먼저)")
        # 함수 안에서 tk scaling 을 다른 값으로 다시 바꾸지 않는다
        self.assertNotIn('"scaling"', ast.get_source_segment(SRC, fn).replace("'scaling'", '"scaling"'))

    def test_no_other_scaling_override(self):
        # 앱 어디에서도 tk scaling 을 따로 바꾸지 않는다(고정값은 도우미 한 곳에서만)
        # — 'scaling' 이라는 문자열을 인자로 받는 모든 호출(데이터 dict.get("scaling") 등)이 아니라
        #   tk.call("tk", "scaling", …) 만 센다.
        hits = []
        for n in ast.walk(TREE):
            if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "call"):
                continue
            vals = [a.value for a in n.args if isinstance(a, ast.Constant)]
            if vals[:2] == ["tk", "scaling"]:
                hits.append(n)
        self.assertEqual(len(hits), 1)

    def test_lock_helper_sets_scaling(self):
        ns = _load_helpers(types.SimpleNamespace())
        r = FakeRoot()
        ns["_lock_tk_scaling_100"](r)
        self.assertEqual(r.calls, [("tk", "scaling", 96 / 72)])

    def test_lock_helper_skips_mac_aqua(self):
        # [PR1 mac] macOS aqua 에서는 tk scaling 을 건드리지 않는다(글자가 작아진다)
        ns = _load_helpers(types.SimpleNamespace())
        r = FakeRoot(windowingsystem="aqua")
        ns["_lock_tk_scaling_100"](r)
        self.assertEqual(r.calls, [])

    def test_lock_helper_never_raises(self):
        ns = _load_helpers(types.SimpleNamespace())
        bad = types.SimpleNamespace(tk=types.SimpleNamespace(call=lambda *a: 1 / 0))
        ns["_lock_tk_scaling_100"](bad)

    def test_dpi_aware_prefers_shcore_then_falls_back(self):
        seen = []
        shcore = types.SimpleNamespace(SetProcessDpiAwareness=lambda v: seen.append(("shcore", v)))
        user32 = types.SimpleNamespace(SetProcessDPIAware=lambda: seen.append(("user32",)))
        ns = _load_helpers(types.SimpleNamespace(windll=types.SimpleNamespace(shcore=shcore, user32=user32)))
        ns["_dpi_aware_process"]()
        self.assertEqual(seen, [("shcore", 1)])

        seen.clear()
        def _no_shcore(v): raise OSError("no shcore")
        shcore2 = types.SimpleNamespace(SetProcessDpiAwareness=_no_shcore)
        ns = _load_helpers(types.SimpleNamespace(windll=types.SimpleNamespace(shcore=shcore2, user32=user32)))
        ns["_dpi_aware_process"]()
        self.assertEqual(seen, [("user32",)])

        ns = _load_helpers(types.SimpleNamespace())   # windll 없는 OS — 조용히 넘어간다
        ns["_dpi_aware_process"]()

    def test_real_tk_if_available(self):
        try:
            import tkinter as tk
            import tkinter.font as tkfont
            root = tk.Tk()
        except Exception:
            self.skipTest("tkinter/디스플레이 없음")
        try:
            ns = _load_helpers(types.SimpleNamespace())
            try:
                ws = str(root.tk.call("tk", "windowingsystem")).lower()
            except Exception:
                ws = ""
            px100 = None
            for dpi in (96, 120, 144):                         # 100% · 125% · 150% 에서 Tk 가 잡는 값
                root.tk.call("tk", "scaling", dpi / 72)
                ns["_lock_tk_scaling_100"](root)
                got = float(root.tk.call("tk", "scaling"))
                if ws == "win32":
                    self.assertAlmostEqual(got, 96 / 72, places=2)   # X11 은 화면 mm 반올림으로 1.332 가 나온다
                else:
                    # [PR1 mac] aqua 는 고정하지 않는다 — 배율 값을 그대로 둔다
                    self.assertAlmostEqual(got, dpi / 72, places=2)
                    continue
                f = tkfont.Font(root=root, family="Malgun Gothic", size=11)
                px = f.metrics("linespace")
                px100 = px if px100 is None else px100
                self.assertEqual(px, px100, f"{dpi}dpi 에서 글자 높이가 100% 와 다름")
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
