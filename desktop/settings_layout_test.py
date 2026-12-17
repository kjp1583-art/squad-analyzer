"""환경 설정 창 2열 카드 배치 회귀 시험 (2026-12-16 사장님 지시 '가로 두 줄로 이쁘게 정리, 설명 간결하게').

   ① 소스 계약(AST, tkinter 없이): 2열 · 카드 헬퍼 사용 · 설명 한 줄 길이 · 저장(apply_settings)이 읽는
      변수가 모두 만들어진다 · 옛 세로 배치(wraplength=430 줄)가 다시 생기지 않는다.
   ② tkinter 와 화면이 있으면(Xvfb 등) 창을 실제로 만들어 카드 두 칸 배치·카드 클릭 토글·저장 값을 본다.

   python3 desktop/settings_layout_test.py
"""
import ast
import io
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "squad_analyzer.py")
SRC_TEXT = io.open(SRC, encoding="utf-8").read()
TREE = ast.parse(SRC_TEXT)

DESC_MAX = 45   # 카드 설명은 한두 줄 — 옛 설명은 100자를 넘었다


def _cls():
    return next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "ClanSettingsWindow")


def _method(name):
    return next(n for n in _cls().body if isinstance(n, ast.FunctionDef) and n.name == name)


def _card_calls():
    out = []
    for n in ast.walk(_method("create_widgets")):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "_card":
            out.append(n)
    return out


class T_SourceContract(unittest.TestCase):
    def test_two_columns(self):
        vals = {t.id: n.value.value for n in _cls().body if isinstance(n, ast.Assign)
                for t in n.targets if isinstance(t, ast.Name) and isinstance(n.value, ast.Constant)}
        self.assertEqual(vals.get("SET_COLS"), 2)
        self.assertGreaterEqual(vals.get("SET_W", 0), 860, "두 칸이 들어갈 너비")

    def test_cards_and_sections(self):
        cards = _card_calls()
        self.assertGreaterEqual(len(cards), 12)
        secs = [n for n in ast.walk(_method("create_widgets"))
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "_section"]
        self.assertEqual([s.args[1].value for s in secs], ["실행 · 창", "테마", "화면 표시", "로비 · 밴픽", "음성"])

    def test_descriptions_are_short(self):
        for c in _card_calls():
            if len(c.args) >= 3 and isinstance(c.args[2], ast.Constant):
                d = c.args[2].value
                self.assertLessEqual(len(d), DESC_MAX, d)
                self.assertNotIn("저장 즉시 적용", d, "같은 말 반복은 뺐다")

    def test_every_saved_var_is_created(self):
        """apply_settings 가 읽는 self.var_* 가 create_widgets 에서 전부 만들어진다(_is_owner 와 무관하게)."""
        used = set(re.findall(r"self\.(var_\w+)\.get\(\)", ast.get_source_segment(SRC_TEXT, _method("apply_settings"))))
        made = set()
        body = _method("create_widgets")
        for n in list(ast.walk(body)) + list(ast.walk(_method("_build_theme_card"))):   # 🎨 테마 카드는 도우미에서 만든다
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                        made.add(t.attr)
        self.assertTrue(used, "apply_settings 를 못 읽음")
        self.assertEqual(used - made, set())
        # var_voice 는 apply_settings 가 늘 읽으므로 owner 조건문 밖에서 만들어야 한다
        for n in ast.walk(body):
            if isinstance(n, ast.If):
                inner = {t.attr for m in ast.walk(n) if isinstance(m, ast.Assign) for t in m.targets
                         if isinstance(t, ast.Attribute)}
                self.assertNotIn("var_voice", inner)
                self.assertNotIn("var_coach", inner)

    def test_voice_only_four_packs(self):
        """2026-12-16 — 음성은 기본(하윤)·아리·Heeッ·겨울 4개만. 스펠 음성 따로 고르기·뉴럴 TTS 전환 칸 없음."""
        seg = ast.get_source_segment(SRC_TEXT, _method("create_widgets"))
        radios = [n for n in ast.walk(_method("create_widgets"))
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "_radios"]
        self.assertEqual(len(radios), 1)
        self.assertEqual([e.elts[1].value for e in radios[0].args[2].elts], ["default", "ari", "hee", "winter"])
        for gone in ("피클", "기본(AI)", "보이스 팩 따름", "var_bari", "var_voice"):
            self.assertNotIn(gone, seg)
        ap = ast.get_source_segment(SRC_TEXT, _method("apply_settings"))
        self.assertIn('APP_CONFIG["spell_voice_pack"] = "ari"', ap)
        self.assertIn('APP_CONFIG["ingame_brief_ari"] = True', ap)

    def test_old_vertical_layout_gone(self):
        seg = ast.get_source_segment(SRC_TEXT, _cls())
        self.assertNotIn("wraplength=430", seg)
        self.assertNotIn('self.geometry("560x720")', seg)
        self.assertIn("self._fit_to_content()", seg)

    def test_keeps_save_bar_before_body(self):
        """2026-08-12 사고 방지 — 저장 줄을 본문보다 먼저 pack(아래 고정) + 본문 스크롤."""
        seg = ast.get_source_segment(SRC_TEXT, _method("create_widgets"))
        self.assertLess(seg.index("bot_bar.pack("), seg.index("_scroll_wrap.pack("))
        self.assertIn("ttk.Scrollbar", seg)


def _tk_ready():
    try:
        import tkinter as tk
        r = tk.Tk(); r.destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(_tk_ready(), "tkinter/화면 없음")
class T_RealWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tkinter as tk
        from tkinter import ttk, messagebox, filedialog
        import tempfile
        from PIL import ImageTk
        import tkinter.font as tkfont
        import threading
        import webbrowser
        sys.path.insert(0, HERE)
        import theme
        want = {"UF", "_voice_vol_row", "ClanSettingsWindow"}
        consts = {"WIN_PRESET_CHOICES", "WIN_PRESETS", "SITE_URL", "SITE_SHORT", "_SPELL_OWNERS"}
        cls.saved = {}
        ns = dict(tk=tk, ttk=ttk, tkfont=tkfont, messagebox=messagebox, webbrowser=webbrowser, theme=theme,
                  _UI_FONTS={}, _UI_SCALE=[1.0], APP_CONFIG={},
                  _voice_vol=lambda k, v=None: 75 if v is None else v, _voice_pack_key=lambda: "default",
                  MY_RIOT_NAME=["맛동산장인 유미#KR1"], startup_registered=lambda: "a", startup_cmdline=lambda: "a",
                  _brief_preview=lambda *a: None, _spell_say=lambda *a: None,
                  save_config=lambda c: cls.saved.update(c), toggle_windows_startup=lambda v: (True, ""),
                  _SYNERGY_SYNC=[None], lolps_build=None, gui_lock=threading.Lock(), gui_data={},
                  _posview_btn_sync=lambda v: None, _push_versions_async=lambda **k: None,
                  os=os, filedialog=filedialog, ImageTk=ImageTk,
                  THEME_IMAGE_FILE=os.path.join(tempfile.mkdtemp(), "theme_bg.png"),
                  save_theme_image=lambda p: False, apply_saved_theme=lambda cfg=None: ("default", {}))
        cls.warned = []
        for n in TREE.body:
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in consts for t in n.targets):
                exec(ast.get_source_segment(SRC_TEXT, n), ns)
        for n in TREE.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in want:
                exec(ast.get_source_segment(SRC_TEXT, n), ns)
        messagebox.showinfo = lambda *a, **k: None
        messagebox.showwarning = lambda *a, **k: cls.warned.append(a)
        cls.root = tk.Tk(); cls.root.tk.call("tk", "scaling", 96 / 72); cls.root.withdraw()
        cls.w = ns["ClanSettingsWindow"](cls.root)
        cls.w.update()

    @classmethod
    def tearDownClass(cls):
        try: cls.root.destroy()
        except Exception: pass

    def _find(self, widget, text):
        for c in widget.winfo_children():
            try:
                if c.cget("text") == text: return c
            except Exception: pass
            r = self._find(c, text)
            if r is not None: return r
        return None

    def test_cards_sit_in_two_columns(self):
        cols = set()
        for g in self.w._set_body.winfo_children():
            for card in g.winfo_children():
                if card.winfo_manager() == "grid":
                    info = card.grid_info()
                    cols.add(int(info["column"]))
        self.assertEqual(cols, {0, 1})

    def test_window_fits_screen(self):
        self.assertLessEqual(self.w.winfo_height(), int(self.w.winfo_screenheight() * 0.9) + 2)
        self.assertGreaterEqual(self.w.winfo_width(), 860)

    def test_theme_chips(self):
        """🎨 테마 견본 7칸(기본·오션·퍼플·에메랄드·선셋·라이트·내 이미지) — 누르면 고른 값이 바뀐다."""
        import theme
        self.assertEqual(list(self.w._theme_chips), list(theme.THEMES) + [theme.THEME_IMAGE])
        self.assertEqual(self.w.var_theme.get(), "default")
        self.w._theme_chips["ocean"].event_generate("<Button-1>", x=3, y=3); self.w.update()
        self.assertEqual(self.w.var_theme.get(), "ocean")
        self.assertFalse(self.w._theme_img_row.winfo_ismapped(), "이미지 줄은 '내 이미지'일 때만")

    def test_y_image_without_file_keeps_window(self):
        """'내 이미지'인데 고른 그림이 없으면 저장하지 않고 창을 그대로 둔다."""
        import theme
        self.w.var_theme.set(theme.THEME_IMAGE)
        n = len(self.warned)
        self.w.apply_settings()
        self.assertTrue(self.w.winfo_exists())
        self.assertEqual(len(self.warned), n + 1)
        self.assertNotIn("theme", self.saved)
        self.w.var_theme.set("ocean")

    def test_z_card_click_toggles_and_saves(self):   # 마지막(저장하면 창이 닫힌다)
        before = self.w.var_lps.get()
        lbl = self._find(self.w._set_body, "lol.ps 템트리 카드")
        self.assertIsNotNone(lbl)
        lbl.event_generate("<Button-1>", x=3, y=3); self.w.update()
        self.assertEqual(self.w.var_lps.get(), not before)
        self.w.var_coach.set(" abc ")
        self.w.apply_settings()
        self.assertIs(self.saved["show_lolps_card"], not before)
        self.assertEqual(self.saved["coach_token"], "abc")
        self.assertEqual(self.saved["theme"], "ocean")


if __name__ == "__main__":
    unittest.main(verbosity=2)
