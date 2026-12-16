"""디자인 리뉴얼(1~4) + 2026-11-27 상단 개편 회귀 테스트.
   - desktop/theme.py: 토큰·make_button/apply_ttk_theme 동작 + DWM 다크 타이틀바 헬퍼(apply_dark_titlebar).
   - desktop/squad_analyzer.py: lol.ps 스타일 텍스트 메뉴 계약(8칸·config 동기화·헤더 108~116px·
     제거된 5개 버튼 미노출·핵심 함수 시그니처 보존)을 검증한다.

   이 환경에는 tkinter(디스플레이)가 없으므로 위젯을 실제로 만들지 않는다.
   - theme.py 는 tkinter 를 함수 안에서만 import → 모듈째 import 해서 값/동작을 본다.
   - make_button/apply_ttk_theme 는 가짜 tkinter 모듈을 sys.modules 에 꽂아 넘어가는 인자를 본다.
     apply_dark_titlebar 는 가짜 ctypes(진짜 ctypes + 가짜 windll)로 DWM 호출을 들여다본다.
   - squad_analyzer.py 는 Windows 전용 import 가 많아 AST 로 구조·토큰 사용을 검증한다.

   python3 desktop/theme_ui_test.py
"""
import ast
import importlib.util
import os
import re
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
THEME_PATH = os.path.join(HERE, "theme.py")
SRC_PATH = os.path.join(HERE, "squad_analyzer.py")

HEX6 = re.compile(r"^#[0-9a-fA-F]{6}$")

# 헤더 텍스트 메뉴 8칸 — 아이콘 없이 글자만, 이 순서·이 이름이 사용자가 보는 메뉴다(계약).
#   [v83.71] '팀초대·팀뽑선정'을 맨 왼쪽 두 칸으로(로비에서 먼저 쓰는 순서).
#   [v83.78] '호출자초대', [v83.79] '내전진행' 이 로비 묶음에 붙었다.
#   [v84.08] '설정'은 글자 메뉴에서 빠졌다 — 팀초대 위 톱니바퀴 아이콘(gear_icon)이 그 자리다.
#   [2026-12-13] '기록올리기'는 상단 메뉴가 아니라 내전진행 창 안 버튼이다.
#   [2026-12-16] 'AUC.GG' 링크 버튼 삭제(사장님 지시) — 8칸.
NAV_LABELS = ["팀초대", "호출자초대", "내전진행", "팀뽑선정", "모의밴픽",
              "SQUAD.GG", "포지션별", "후원하기"]
# 2026-11-27 개편으로 메뉴에서 뺑 5개 — UI 버튼만 사라지고 기능 정의는 남아야 한다.
REMOVED_LABELS = ["사용안내", "명예전당", "내부티어", "티어관리", "로그"]

# 기능·로직 보존 확인용 — UI 만 건드렸는데 실수로 지워지면 잡는다.
CORE_SIGNATURES = {
    "_live_poll_skip": ["active_id", "last_gid", "recorded", "last_t", "now", "gap"],
    "coach_map_ok": ["is_custom"],
    "_draft_coach_tick": ["s_json", "headers", "base_url"],
    "_team_split": ["entries", "cidx", "avoid_key"],
    "_captain_pick": ["entries", "exclude_tnorms", "cidx"],
    "_pos_recommend": ["A", "B", "idx"],
    "_ban_candidates": ["pool_rows", "ally_champs", "dead", "limit", "quiz", "bp", "threat", "weak",
                          "noban", "noban_syn"],   # 🚫 v83.94: 노밴 챔프 제외·노밴 시너지 가중
    "_clan_index": ["force"],
    "save_clan_tier": ["name", "tier"],
    "update_hof_stats": ["force"],
    "_spell_overlay_tick": ["root"],
    "_spellcheck_hotkey_loop": [],
    "ad_banner_engine": [],
    "update_gui": [],
}


def load_theme():
    spec = importlib.util.spec_from_file_location("theme_under_test", THEME_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_gear(raises=False):
    """gear_icon.py — 순수 Pillow 모듈(창 없이 그려볼 수 있다)."""
    spec = importlib.util.spec_from_file_location("gear_icon_under_test",
                                                  os.path.join(HERE, "gear_icon.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _lum(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(fg, bg):
    a, b = _lum(fg), _lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _is_emoji(ch):
    o = ord(ch)
    return (0x1F000 <= o <= 0x1FAFF) or (0x2600 <= o <= 0x27BF) or (0x2B00 <= o <= 0x2BFF) or o == 0xFE0F


# ── 가짜 tkinter ──────────────────────────────────────────────────────
class FakeWidget:
    def __init__(self, parent=None, **kw):
        self.parent, self.kw = parent, dict(kw)


class FakeStyle:
    records, maps, used = {}, {}, None

    def __init__(self, master=None):
        self.master = master

    def theme_names(self):
        return ("clam", "default")

    def theme_use(self, name):
        FakeStyle.used = name

    def configure(self, style, **kw):
        FakeStyle.records.setdefault(style, {}).update(kw)

    def map(self, style, **kw):
        FakeStyle.maps.setdefault(style, {}).update(kw)


class FakeRoot:
    def __init__(self):
        self.options = {}

    def option_add(self, pattern, value):
        self.options[pattern] = value


def install_fake_tkinter():
    tk = types.ModuleType("tkinter")
    tk.Button = type("Button", (FakeWidget,), {})
    ttk = types.ModuleType("tkinter.ttk")
    ttk.Style = FakeStyle
    tk.ttk = ttk
    saved = {k: sys.modules.get(k) for k in ("tkinter", "tkinter.ttk")}
    sys.modules["tkinter"] = tk
    sys.modules["tkinter.ttk"] = ttk
    return saved


def restore_modules(saved):
    for k, v in saved.items():
        if v is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = v


class ThemeTokens(unittest.TestCase):
    def setUp(self):
        self.t = load_theme()

    def test_roles_are_hex(self):
        names = ["BG", "BG_BAR", "BG_INPUT", "BG_CARD", "BG_RAISED", "SCRIM",
                 "TEXT", "TEXT_SUB", "TEXT_MUT", "TEXT_ON", "LINE", "LINE_STRONG",
                 "ACCENT", "ACCENT_H", "WIN", "TEAM_BLUE", "TEAM_BLUE_BG", "TEAM_BLUE_FG",
                 "TEAM_BLUE_SOFT", "LOSE", "TEAM_RED", "TEAM_RED_BG", "TEAM_RED_FG", "TEAM_RED_SOFT",
                 "GOLD", "SUCCESS", "SUCCESS_SOFT", "WARN", "INFO", "PURPLE",
                 "POS_TOP", "POS_JG", "POS_MID", "POS_ADC", "POS_SUP",
                 "TILE_GUIDE", "TILE_INVITE", "TILE_SETTINGS", "TILE_LOG", "TILE_DONATE", "TILE_OFF",
                 "CHROMA_KEY"]
        for n in names:
            v = getattr(self.t, n, None)
            self.assertIsInstance(v, str, n)
            self.assertRegex(v, HEX6, n)
        self.assertEqual(len(self.t.BURN_COLORS), 8)

    def test_semantic_aliases_stay_identical(self):
        t = self.t
        self.assertEqual(t.TEAM_BLUE, t.WIN)      # 웹 --win == --blue
        self.assertEqual(t.TEAM_RED, t.LOSE)      # 웹 --lose == --red
        self.assertEqual(t.POS_MID, t.WIN)
        self.assertEqual(t.POS_SUP, t.PURPLE)
        self.assertEqual(t.BG_BAR, t.BG_INPUT)    # surface-1 공유

    def test_contrast_aa(self):
        t = self.t
        self.assertGreaterEqual(contrast(t.TEXT, t.BG_CARD), 7.0)        # 본문 AAA
        self.assertGreaterEqual(contrast(t.TEXT_SUB, t.BG_CARD), 4.5)    # 보조 AA
        self.assertGreaterEqual(contrast(t.TEXT_MUT, t.BG_CARD), 4.5)    # 흐린 글자 AA (2026-11-26 웹 상향분)
        self.assertGreaterEqual(contrast(t.TEXT_ON, t.GOLD), 4.5)        # 골드 채움 위 글자

    def test_text_mut_matches_web(self):
        self.assertEqual(self.t.TEXT_MUT.lower(), "#7d869c")

    def test_colors_dict_covers_roles(self):
        for k in ("BG", "BG_CARD", "LINE", "TEXT", "ACCENT", "GOLD", "TILE_INVITE"):
            self.assertEqual(self.t.COLORS[k], getattr(self.t, k))

    def test_spacing_scale(self):
        t = self.t
        self.assertEqual((t.SP_1, t.SP_2, t.SP_3, t.SP_4, t.SP_6, t.SP_8), (4, 8, 12, 16, 24, 32))
        self.assertEqual(t.SPACING, {"XS": 4, "S": 8, "M": 12, "L": 16, "XL": 24, "XXL": 32})

    def test_fonts(self):
        f = self.t.FONTS
        for k in ("TITLE", "H1", "H2", "BODY", "SMALL", "MICRO", "NUM"):
            self.assertIn(len(f[k]), (2, 3), k)          # (family, size[, weight])
            self.assertIsInstance(f[k][0], str, k)
            self.assertIsInstance(f[k][1], int, k)
        self.assertEqual(f["NUM"][0], "Consolas")
        self.assertEqual(f["BODY"][0], "Malgun Gothic")

    def test_hairline_helper(self):
        h = self.t.hairline(self.t.BG_CARD)
        self.assertEqual(h["bg"], self.t.BG_CARD)
        self.assertEqual(h["highlightthickness"], 1)
        self.assertEqual(h["highlightbackground"], self.t.LINE)
        self.assertEqual(h["bd"], 0)
        self.assertEqual(h["relief"], "flat")
        self.assertEqual(h["highlightcolor"], self.t.ACCENT)   # 기본 포커스 링
        self.assertNotIn("bg", self.t.hairline())             # bg 생략 가능(위젯 기본색 유지)
        self.assertEqual(self.t.hairline(focus=self.t.LINE)["highlightcolor"], self.t.LINE)


class MakeButton(unittest.TestCase):
    def setUp(self):
        self.saved = install_fake_tkinter()
        self.t = load_theme()

    def tearDown(self):
        restore_modules(self.saved)

    def test_primary(self):
        b = self.t.make_button("parent", "저장", "primary")
        self.assertIsInstance(b, FakeWidget)
        self.assertEqual(b.parent, "parent")
        self.assertEqual(b.kw["text"], "저장")
        self.assertEqual(b.kw["bg"], self.t.ACCENT)
        self.assertEqual(b.kw["fg"], self.t.TEXT)
        self.assertEqual(b.kw["activebackground"], self.t.ACCENT_H)
        self.assertEqual(b.kw["bd"], 0)
        self.assertEqual(b.kw["relief"], "flat")
        self.assertEqual(b.kw["cursor"], "hand2")
        self.assertEqual(b.kw["padx"], self.t.SP_3)
        self.assertEqual(b.kw["pady"], self.t.SP_1)
        self.assertEqual(b.kw["font"], self.t.FONTS["BODY"])

    def test_every_kind_has_activebackground(self):
        for kind in ("neutral", "primary", "danger", "gold", "success", "warn", "info", "purple", "win"):
            b = self.t.make_button("p", "x", kind)
            self.assertTrue(b.kw["activebackground"], kind)
            self.assertEqual((b.kw["bg"], b.kw["fg"]), self.t._BTN_KIND[kind][:2], kind)

    def test_unknown_kind_falls_back_to_neutral(self):
        b = self.t.make_button("p", "x", "nope")
        self.assertEqual(b.kw["bg"], self.t.BG_RAISED)
        self.assertEqual(b.kw["fg"], self.t.TEXT_SUB)

    def test_kwargs_override(self):
        b = self.t.make_button("p", "x", "gold", width=20, pady=self.t.SP_3, command=len)
        self.assertEqual(b.kw["width"], 20)
        self.assertEqual(b.kw["pady"], self.t.SP_3)
        self.assertEqual(b.kw["command"], len)


class ApplyTtkTheme(unittest.TestCase):
    def setUp(self):
        FakeStyle.records.clear(); FakeStyle.maps.clear(); FakeStyle.used = None
        self.saved = install_fake_tkinter()
        self.t = load_theme()
        self.root = FakeRoot()

    def tearDown(self):
        restore_modules(self.saved)

    def test_uses_clam_and_darkens_every_widget_class(self):
        st = self.t.apply_ttk_theme(self.root)
        self.assertIsNotNone(st)
        self.assertEqual(FakeStyle.used, "clam")        # Windows 기본 회색 위젯 방지
        rec = FakeStyle.records
        for cls in ("TCombobox", "Vertical.TScrollbar", "Horizontal.TScrollbar",
                    "TCheckbutton", "TNotebook", "TNotebook.Tab", "Treeview", "Treeview.Heading",
                    "TFrame", "TLabel"):
            self.assertIn(cls, rec, cls)

        self.assertEqual(rec["TCombobox"]["fieldbackground"], self.t.BG_INPUT)
        self.assertEqual(rec["TCombobox"]["foreground"], self.t.TEXT)
        self.assertEqual(rec["TCombobox"]["arrowcolor"], self.t.TEXT_SUB)
        self.assertEqual(rec["Vertical.TScrollbar"]["troughcolor"], self.t.BG_INPUT)
        self.assertEqual(rec["Vertical.TScrollbar"]["background"], self.t.BG_RAISED)
        self.assertEqual(rec["Horizontal.TScrollbar"]["background"], self.t.BG_RAISED)
        self.assertEqual(rec["TNotebook"]["background"], self.t.BG)
        self.assertEqual(rec["Treeview"]["fieldbackground"], self.t.BG_CARD)
        self.assertEqual(rec["Treeview.Heading"]["background"], self.t.BG_RAISED)

    def test_combobox_popdown_listbox_is_dark(self):
        self.t.apply_ttk_theme(self.root)
        self.assertEqual(self.root.options["*TCombobox*Listbox.background"], self.t.BG_INPUT)
        self.assertEqual(self.root.options["*TCombobox*Listbox.foreground"], self.t.TEXT)

    def test_font_passthrough(self):
        self.t.apply_ttk_theme(self.root, font=("Malgun Gothic", 10))
        self.assertEqual(FakeStyle.records["TCheckbutton"]["font"], ("Malgun Gothic", 10))

    def test_never_raises_without_root(self):
        self.assertIsNotNone(self.t.apply_ttk_theme())

    def test_never_raises_when_ttk_is_broken(self):
        def boom(*a, **k):
            raise RuntimeError("no ttk here")
        sys.modules["tkinter.ttk"].Style = boom
        self.assertIsNone(self.t.apply_ttk_theme(self.root))   # 조용히 폴백(앱은 그대로 뜬다)


# ── 가짜 ctypes (DWM 호출 수집) ──────────────────────────────────────
import ctypes as _real_ctypes


class FakeDwm:
    def __init__(self, fail_attrs=(), error_attrs=()):
        self.calls = []
        self.fail = set(fail_attrs)
        self.error = set(error_attrs)   # 예외 대신 HRESULT 에러 코드를 돌려주는 속성(구형 Windows)

    def DwmSetWindowAttribute(self, hwnd, attr, ptr, size):
        a = int(getattr(attr, "value", attr))
        if a in self.fail:
            raise OSError("attribute not supported")
        h = int(getattr(hwnd, "value", hwnd))
        val = _real_ctypes.cast(ptr, _real_ctypes.POINTER(_real_ctypes.c_int)).contents.value
        self.calls.append((h, a, val))
        return 0x80070057 if a in self.error else 0


class FakeUser32:
    def __init__(self, parent=4242):
        self.parent = parent

    def GetParent(self, hwnd):
        return self.parent


class FakeWindll:
    def __init__(self, dwm=None, parent=4242):
        self.dwmapi = dwm or FakeDwm()
        self.user32 = FakeUser32(parent)


class FakeWin:
    def __init__(self, winfo_id=11):
        self._id = winfo_id
        self.binds, self.idle = [], 0

    def update_idletasks(self):
        self.idle += 1

    def winfo_id(self):
        return self._id

    def bind(self, seq, fn, add=None):
        self.binds.append(seq)


def install_fake_ctypes(windll):
    """진짜 ctypes 의 타입 헬퍼(c_int/byref/sizeof…)는 그대로 쓰고 windll 만 가짜로 바꿔치웁니다."""
    fake = types.ModuleType("ctypes")
    for name in dir(_real_ctypes):
        try: setattr(fake, name, getattr(_real_ctypes, name))
        except Exception: pass
    fake.windll = windll
    saved = sys.modules.get("ctypes")
    sys.modules["ctypes"] = fake
    return saved


class DarkTitlebar(unittest.TestCase):
    def setUp(self):
        self.t = load_theme()

    def tearDown(self):
        sys.modules.pop("ctypes", None)
        if _real_ctypes is not None:
            sys.modules["ctypes"] = _real_ctypes

    def test_helper_exists_with_contract(self):
        import inspect
        f = getattr(self.t, "apply_dark_titlebar", None)
        self.assertTrue(callable(f), "theme.apply_dark_titlebar 헬퍼가 필요하다")
        params = list(inspect.signature(f).parameters)
        self.assertEqual(params[:3], ["win", "bg_hex", "text_hex"], params)

    def test_dwm_attribute_numbers(self):
        self.assertEqual(self.t.DWMWA_USE_IMMERSIVE_DARK_MODE, 20)
        self.assertEqual(self.t.DWMWA_USE_IMMERSIVE_DARK_MODE_OLD, 19)
        self.assertEqual(self.t.DWMWA_CAPTION_COLOR, 35)
        self.assertEqual(self.t.DWMWA_TEXT_COLOR, 36)

    def test_hex_to_colorref_is_0x00bbggrr(self):
        c = self.t.hex_to_colorref
        self.assertEqual(c("#0f1117"), 0x0017110f)   # R=0f G=11 B=17 → 0x00BBGGRR
        self.assertEqual(c("#eef1f7"), 0x00f7f1ee)
        self.assertEqual(c("#5b8cff"), 0x00ff8c5b)
        self.assertEqual(c(self.t.BG), self.t.hex_to_colorref(self.t.BG))
        with self.assertRaises(ValueError):
            c("nope")

    def test_silently_passes_without_windows(self):
        w = FakeWin()
        self.assertFalse(self.t.apply_dark_titlebar(w))   # ctypes.windll 없음 → False, 예외 없음
        self.assertFalse(self.t.apply_dark_titlebar(w, bg_hex="#0f1117"))

    def test_sets_dark_mode_and_caption_colors(self):
        dwm = FakeDwm()
        saved = install_fake_ctypes(FakeWindll(dwm))
        try:
            win = FakeWin(winfo_id=11)
            self.assertTrue(self.t.apply_dark_titlebar(win, bg_hex="#0f1117", text_hex="#eef1f7"))
        finally:
            sys.modules["ctypes"] = saved
        self.assertEqual(win.idle, 1, "update_idletasks 뒤에 적용")
        self.assertIn("<Map>", win.binds, "매핑 시점 재적용(일부 빌드는 매핑 전 값을 버린다)")
        got = {(a, v) for (_h, a, v) in dwm.calls}
        self.assertIn((20, 1), got, "DWMWA_USE_IMMERSIVE_DARK_MODE(20)=1")
        self.assertIn((35, 0x0017110f), got, "DWMWA_CAPTION_COLOR(35)=COLORREF")
        self.assertIn((36, 0x00f7f1ee), got, "DWMWA_TEXT_COLOR(36)=COLORREF")
        self.assertTrue(all(h == 4242 for (h, _a, _v) in dwm.calls), "최상위 창 HWND(GetParent)에 걸어야 함")

    def test_falls_back_to_old_dark_mode_attribute(self):
        dwm = FakeDwm(fail_attrs=(20,))
        saved = install_fake_ctypes(FakeWindll(dwm))
        try:
            self.assertTrue(self.t.apply_dark_titlebar(FakeWin()))
        finally:
            sys.modules["ctypes"] = saved
        attrs = {a for (_h, a, _v) in dwm.calls}
        self.assertIn(19, attrs, "구형 Windows(1809~1909)는 19")
        self.assertIn(35, attrs)
        self.assertIn(36, attrs)

    def test_falls_back_when_new_attribute_returns_error_code(self):
        """구형 빌드는 지원하지 않는 속성에 예외가 아니라 HRESULT 에러를 돌려준다 — 19 로 내려가야 한다."""
        dwm = FakeDwm(error_attrs=(20,))
        saved = install_fake_ctypes(FakeWindll(dwm))
        try:
            self.t.apply_dark_titlebar(FakeWin())
        finally:
            sys.modules["ctypes"] = saved
        self.assertIn((19, 1), {(a, v) for (_h, a, v) in dwm.calls})

    def test_defaults_follow_theme_tokens(self):
        dwm = FakeDwm()
        saved = install_fake_ctypes(FakeWindll(dwm))
        try:
            self.t.apply_dark_titlebar(FakeWin())
        finally:
            sys.modules["ctypes"] = saved
        got = {(a, v) for (_h, a, v) in dwm.calls}
        self.assertIn((35, self.t.hex_to_colorref(self.t.BG)), got)
        self.assertIn((36, self.t.hex_to_colorref(self.t.TEXT)), got)


class FakeTKWidget:
    """AnalyzerUiContract 의 _TextNavBtn 동작 테스트용 최소 위젯(configure/bind/pack 만)."""
    def __init__(self, parent=None, **kw):
        self.parent = parent
        self.kw = dict(kw)
        self.binds, self.packed = {}, None

    def pack(self, *a, **k):
        self.packed = (a, k)

    def bind(self, seq, fn, add=None):
        self.binds[seq] = fn

    def configure(self, **kw):
        self.kw.update(kw)

    config = configure

    def cget(self, k):
        return self.kw.get(k)

    def winfo_children(self):
        return []


class AnalyzerUiContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = open(SRC_PATH, encoding="utf-8").read()
        cls.tree = ast.parse(cls.src)
        cls.theme_mod = load_theme()
        cls.fake_tk = types.SimpleNamespace(Frame=FakeTKWidget, Label=FakeTKWidget)
        cls.doc_calls = {  # docstring 은 제외한 '전체 노드'
            n for n in ast.walk(cls.tree)
        }

    # ── helpers ──
    def find_func(self, name, cls=None):
        for n in ast.walk(self.tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name:
                return n
        return None

    def find_class(self, name):
        for n in ast.walk(self.tree):
            if isinstance(n, ast.ClassDef) and n.name == name:
                return n
        return None

    def calls_in(self, node):
        return [n for n in ast.walk(node) if isinstance(n, ast.Call)]

    def attr_calls(self, node, obj, attr):
        out = []
        for c in self.calls_in(node):
            f = c.func
            if isinstance(f, ast.Attribute) and f.attr == attr and \
                    isinstance(f.value, ast.Name) and f.value.id == obj:
                out.append(c)
        return out

    def kw(self, call, name):
        for k in call.keywords:
            if k.arg == name:
                return k.value
        return None

    # ── 0. 기본 ──
    def test_theme_is_imported_and_no_hex_literals_left(self):
        self.assertIn("import theme", self.src)
        pattern = re.compile(r"^#[0-9a-fA-F]{3,8}$")
        left = [(n.lineno, n.value) for n in ast.walk(self.tree)
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and pattern.match(n.value)]
        self.assertEqual(left, [], f"UI 코드에 남은 hex 리터럴: {left[:10]}")

    def test_gui_entry_and_key_renderers_exist(self):
        for name in ("create_graphic_ui", "update_gui", "_spell_overlay_tick", "_draft_overlay_sync"):
            self.assertIsNotNone(self.find_func(name), name)
        self.assertIsNotNone(self.find_class("_TextNavBtn"), "헤더 메뉴는 텍스트 버튼(_TextNavBtn)")
        self.assertIsNone(self.find_class("_HTile"), "아이콘 타일(_HTile)은 상단에서 사라져야 함")

    def test_core_logic_signatures_untouched(self):
        seen = {}
        for n in ast.walk(self.tree):
            if isinstance(n, ast.FunctionDef) and n.name in CORE_SIGNATURES:
                seen[n.name] = [a.arg for a in n.args.args]
        for name, args in CORE_SIGNATURES.items():
            self.assertEqual(seen.get(name), args, name)

    # ── 1. ttk 테마 ──
    def test_ttk_theme_applied_at_startup_and_in_settings(self):
        ui = self.find_func("create_graphic_ui")
        self.assertGreaterEqual(len(self.attr_calls(ui, "theme", "apply_ttk_theme")), 1)
        settings = self.find_class("ClanSettingsWindow")
        self.assertEqual(len(self.attr_calls(settings, "theme", "apply_ttk_theme")), 1)

    # ── 2. 상단 텍스트 메뉴 바 (lol.ps 스타일) ──
    def nav_calls(self):
        ui = self.find_func("create_graphic_ui")
        return [c for c in self.calls_in(ui)
                if isinstance(c.func, ast.Name) and c.func.id == "_TextNavBtn"]

    def test_text_menu_buttons_in_one_row(self):
        navs = self.nav_calls()
        self.assertEqual(len(navs), len(NAV_LABELS), "상단 메뉴는 텍스트 한 줄 계약")
        labels = []
        for c in navs:
            lab = c.args[0]
            if isinstance(lab, ast.IfExp):        # 포지션 토글: 켜짐/꺼짐 문구
                lab = lab.body
            self.assertIsInstance(lab, ast.Constant, ast.dump(lab))
            self.assertIsInstance(lab.value, str)
            labels.append(lab.value)
        self.assertEqual(labels, NAV_LABELS)

        # 2줄로 깨지지 않게: 두 줄짜리 btn_row1/btn_row2 배치가 남아 있으면 실패
        ui_src = ast.unparse(self.find_func("create_graphic_ui"))
        self.assertNotIn("btn_row2", ui_src)

    def test_options_button_is_gear_icon_above_team_invite(self):
        """[v84.08] 옵션(설정) = 팀초대 위 톱니바퀴 아이콘 — 배경색에 알파로 합성, hover 시 또렷해짐."""
        ui = self.find_func("create_graphic_ui")
        self.assertIsNotNone(ui)
        src = ast.unparse(ui)
        self.assertIn("import gear_icon", self.src)          # 손으로 그린 톱니(이모지·특수문자 아님)
        self.assertIn("GEAR.gear_image", src)
        self.assertIn("bg=theme.BG_BAR", src)               # 알파를 헤더 배경색에 미리 합성 → 이음새 없음
        self.assertIn("ClanSettingsWindow(root)", src)      # 클릭 = 기존 설정 창 그대로
        self.assertIn("hand2", src)
        # 메뉴 묶음(nav_wrap) 안에서 nav_bar(팀초대 줄) 앞에 붙는다 = 팀초대 위
        self.assertIn("nav_wrap", src)
        self.assertLess(src.index("gear_row = "), src.index("nav_bar = "), "톱니는 메뉴 줄보다 위")
        self.assertLess(src.index("GEAR_ALPHA"), src.index("nav_bar = "), "알파값은 아이콘 쪽에서 정한다")
        self.assertIn("<Enter>", src)
        self.assertIn("<Leave>", src)
        # _ui_do(창 크기 변경)에서 아이콘도 배율을 따라간다
        self.assertIn("_gear_scale()", ast.unparse(self.find_func("_ui_do")))

    def test_no_icons_left_in_header_menu(self):
        nav_src = ast.unparse(self.find_class("_TextNavBtn"))
        self.assertNotIn("Segoe UI Emoji", nav_src, "메뉴는 아이콘 없는 텍스트 전용")
        for c in self.nav_calls():
            lab = c.args[0].body if isinstance(c.args[0], ast.IfExp) else c.args[0]
            self.assertFalse(any(_is_emoji(ch) for ch in lab.value), lab.value)

    def test_removed_buttons_are_not_in_menu_but_features_survive(self):
        ui = self.find_func("create_graphic_ui")
        ui_src = ast.unparse(ui)
        for gone in REMOVED_LABELS:
            self.assertNotIn('"%s"' % gone, ui_src, gone)
        for c in self.nav_calls():
            lab = c.args[0].body if isinstance(c.args[0], ast.IfExp) else c.args[0]
            self.assertNotIn(lab.value, REMOVED_LABELS)
        self.assertNotIn("_HTile(", ui_src)

        # 기능은 살아 있어야 한다 — 정의·창 클래스를 지우면 회귀
        for cls_name in ("GuideWindow", "ClanRankingWindow", "TierAssessmentWindow", "TierAdminWindow"):
            self.assertIsNotNone(self.find_class(cls_name), cls_name)
        for fn_name in ("open_hof_window", "open_tier_window", "open_tieradmin_window", "_open_log"):
            self.assertIsNotNone(self.find_func(fn_name), fn_name)

    def test_text_nav_style_and_hover(self):
        nav = self.find_class("_TextNavBtn")
        src = ast.unparse(nav)
        self.assertIn("theme.TEXT", src)          # 활성·hover 글자
        self.assertIn("theme.TEXT_SUB", src)      # 기본 글자
        self.assertIn("theme.BG_RAISED", src)     # hover 미세 배경
        self.assertIn("theme.GOLD", src)          # 기본 밑줄(액센트)
        self.assertIn("height=2", src, "활성 밑줄은 2px")
        names = [n.name for n in nav.body if isinstance(n, ast.FunctionDef)]
        for m in ("_paint", "_hover", "_hit", "config"):
            self.assertIn(m, names)
        pad = next(n for n in nav.body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "PAD_X" for t in n.targets))
        self.assertGreaterEqual(pad.value.value, 10, "lol.ps 스타일 좌우 여백 10~12px")
        self.assertLessEqual(pad.value.value, 12)
        self.assertTrue(any(isinstance(n, ast.Assign) and isinstance(n.value, ast.Name) and n.value.id == "config"
                            for n in nav.body), "configure = config 별칭 유지")

    def test_header_height_slim(self):
        ui = self.find_func("create_graphic_ui")
        assigns = {}
        for n in ast.walk(ui):
            if isinstance(n, ast.Assign):
                for tgt in n.targets:
                    if isinstance(tgt, ast.Name):
                        assigns[tgt.id] = n.value
        header_h = assigns["HEADER_H"]
        self.assertIsInstance(header_h, ast.Constant)
        self.assertGreaterEqual(header_h.value, 108)
        self.assertLessEqual(header_h.value, 116, "1줄 메뉴바로 136 → 108~116 슬림화")

        # 광고 프레임 높이 = HEADER_H - 8, 배너 이미지는 그 높이에 맞춘다(AD_BANNER_H)
        frames = [c for c in self.calls_in(ui) if isinstance(c.func, ast.Attribute) and c.func.attr == "Frame"]
        ad_h = [self.kw(c, "height") for c in frames
                if isinstance(c.func.value, ast.Name) and c.func.value.id == "tk"]
        self.assertTrue(any(isinstance(v, ast.BinOp) and isinstance(v.op, ast.Sub) for v in ad_h if v is not None))
        ad_consts = {}
        for n in ast.parse(self.src).body:
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Tuple) and len(n.value.elts) == 2:
                if isinstance(n.targets[0], ast.Tuple):
                    for el_t, el_v in zip(n.targets[0].elts, n.value.elts):
                        if isinstance(el_t, ast.Name):
                            ad_consts[el_t.id] = el_v
        self.assertEqual(ad_consts["AD_BANNER_H"].value, header_h.value - 8,
                         "배너 높이 = 헤더 높이 - 위아래 pady(4+4)")
        self.assertGreaterEqual(ad_consts["AD_BANNER_W"].value, 300)

    def test_nav_fit_keeps_menu_on_one_line_at_1280(self):
        """1280(컴팩트)에서도 메뉴가 잘리거나 겹치지 않게 폭을 지키는 장치가 있다.
           [2026-12-05] 줄이기만 하던 것을 '매번 원래 크기부터 다시 재기'로 바꾸고, 끝까지 넘치면 2줄로 내린다."""
        fit = self.find_func("_nav_fit")
        self.assertIsNotNone(fit, "_nav_fit 폭 보정 필요")
        src = ast.unparse(fit)
        self.assertIn("winfo_width", src)
        self.assertIn("pack_forget", src)
        self.assertGreaterEqual(src.count("credit_row"), 2)
        self.assertIn("_nav_levels_fit()", src)
        self.assertIn("_header_fit()", src, "메뉴가 2줄이 되거나 글자가 커지면 헤더도 같이 늘어난다")
        lv = ast.unparse(self.find_func("_nav_levels_fit"))
        self.assertIn("_nav_split(None)", lv, "매번 1줄 원래 상태부터 다시 잰다(되돌림)")
        self.assertIn("nav_bar.winfo_reqwidth", lv)
        self.assertIn("update_idletasks", lv, "글자 배율이 바뀐 직후 옛 폭으로 판단하지 않는다")
        self.assertIn("for lv in range(len(NAV_LEVELS))", lv, "0단계(원래 크기)부터 차례로")
        ap = ast.unparse(self.find_func("_nav_apply"))
        self.assertIn("padx", ap); self.assertIn("_nav_fonts", ap)
        ui_src = ast.unparse(self.find_func("create_graphic_ui"))
        self.assertIn("NAV_CREDIT_MIN_W", ui_src)
        self.assertIn("NAV_LEVELS = ((1.0, 0), (0.6, 0), (0.4, 0), (0.4, 1), (0.4, 2))", ui_src)
        self.assertIn("_nav_fit()", ui_src, "창 크기 변경(_ui_do)에서 폭 보정 호출")
        self.assertIn("root.minsize(", ui_src, "최소 창 크기")

    def test_resize_defers_heavy_work_until_drag_ends(self):
        """[2026-12-05 '창을 키웠다 줄였다 하면 렉'] 드래그 중엔 글자 배율·카드 그림을 다시 계산하지 않는다."""
        ui_src = ast.unparse(self.find_func("create_graphic_ui"))
        self.assertIn("_RESIZE_AT[0] = time.time()", ui_src, "크기가 바뀐 시각 기록(이동은 제외)")
        self.assertIn("if sz == _ui_size[0]:", ui_src, "창 이동만으로는 아무것도 안 한다")
        self.assertGreaterEqual(ui_src.count("if _resize_busy():"), 3, "글자 배율·카드·팀 밴드 모두 드래그 중엔 미룬다")
        self.assertNotIn("root.after(140, _ui_do)", ui_src)
        # [v84.11] 끝 멈춤 줄이기 — 메뉴 폭은 계산으로, 카드는 줄에 넣어 나눠 그리고, 루트 크기 이벤트만 받는다
        self.assertIn(".measure(", ast.unparse(self.find_func("_nav_content_w")))
        self.assertIn("PAINT_BUDGET_S", ui_src)
        self.assertGreaterEqual(ui_src.count("_paint_enqueue(parent, _draw)"), 2, "슬롯 카드·팀 밴드 모두 줄로")
        self.assertIn('bind_class(\'SquadRootResize\', \'<Configure>\'', ui_src)
        self.assertNotIn("root.bind('<Configure>'", ui_src, "'.' 태그에 걸면 모든 위젯 이벤트가 올라온다")
        self.assertIn("_gear_prewarm", ui_src)
        # [v84.12] 마우스로 끄는 동안 본문 고정 — 놓을 때 한 번만 맞춘다
        self.assertIn("_body_freeze()", ui_src)
        self.assertIn("body.place(x=bx, y=by, width=bw, height=bh)", ui_src)
        self.assertIn("body.place_forget()", ui_src, "놓을 때 숨긴 채 배율·메뉴를 맞춘 뒤 다시 pack")
        md = ast.unparse(self.find_func("_mouse_down"))
        self.assertIn("GetAsyncKeyState", md); self.assertIn("GetSystemMetrics(23)", md, "왼손잡이(버튼 바꿈) 설정")
        self.assertIn("_DRAG_HOLD[0]", ast.unparse(self.find_func("_resize_busy")))
        # 배율 단계화 — ui_scale_apply 를 실제로 실행해 0.05 단위로만 바뀌는지 본다
        fn = self.find_func("ui_scale_apply")
        ns = {"_UI_SCALE": [1.0], "_UI_FONTS": {}, "UI_SCALE_STEP": 0.05}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<ui_scale>", "exec"), ns)
        ns["ui_scale_apply"](0.99); self.assertEqual(ns["_UI_SCALE"][0], 1.0, "1% 변화는 무시")
        ns["ui_scale_apply"](0.93); self.assertEqual(ns["_UI_SCALE"][0], 0.95)
        ns["ui_scale_apply"](0.94); self.assertEqual(ns["_UI_SCALE"][0], 0.95, "같은 단계 안에서는 그대로")
        ns["ui_scale_apply"](0.40); self.assertEqual(ns["_UI_SCALE"][0], 0.55, "하한")

    def test_dwm_applied_to_root_and_modals(self):
        ui = self.find_func("create_graphic_ui")
        root_calls = self.attr_calls(ui, "theme", "apply_dark_titlebar")
        self.assertGreaterEqual(len(root_calls), 1, "메인 창 상단 다크 타이틀바")
        self.assertIsNotNone(self.kw(root_calls[0], "bg_hex"), "메인 창은 앱 배경색을 넘긴다")
        for cls_name in ("ClanSettingsWindow", "ClanRankingWindow", "TierAssessmentWindow",
                         "GuideWindow", "TierAdminWindow", "PatchNoteWindow", "OnlineUsersWindow"):
            node = self.find_class(cls_name)
            self.assertGreaterEqual(len(self.attr_calls(node, "theme", "apply_dark_titlebar")), 1, cls_name)

    # ── 2.5 포지션 토글 동기화 계약 ──
    def test_posview_config_contract_preserved(self):
        """_posview_btn_sync / 설정 창이 쓰는 config(text=, bg=) 계약."""
        nav = self.find_class("_TextNavBtn")
        cfg = next(n for n in nav.body if isinstance(n, ast.FunctionDef) and n.name == "config")
        self.assertEqual([a.arg for a in cfg.args.args][:3], ["self", "text", "bg"])
        src = ast.unparse(cfg)
        self.assertIn("현재포지션", src)      # '모스트: 현재포지션' → '포지션별' 축약 유지
        self.assertIn("_active", src)         # bg 색 → 활성 밑줄 토글

        sync = self.find_func("_posview_btn_sync")
        self.assertIsNotNone(sync)
        src = ast.unparse(sync)
        self.assertIn("_POSVIEW_BTN", src)
        self.assertIn("b.config(text=", src)     # 문구 동기화
        self.assertIn("bg=", src)               # 색 동기화(SUCCESS/BG_RAISED)

        ui = self.find_func("create_graphic_ui")
        self.assertTrue(any(isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == "_POSVIEW_BTN"
                            and isinstance(n.slice, ast.Constant) and n.slice.value == 0 for n in ast.walk(ui)),
                        "_POSVIEW_BTN[0] = btn_posview 등록 유지")
        self.assertTrue(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "config"
                            and isinstance(n.func.value, ast.Name) and n.func.value.id == "btn_posview"
                            for n in ast.walk(ui)), "토글 상태를 밑줄로 반영(config(bg=))하는 초기 호출")

    # ── 3. 팀 슬롯 카드 ──
    # ── 2.6 텍스트 메뉴 버튼 동작(가짜 tkinter 로 실제 실행) ──
    def _load_text_nav_class(self):
        nav = self.find_class("_TextNavBtn")
        src = ast.get_source_segment(self.src, nav)
        self.assertIsNotNone(src)
        box = FakeTKWidget()
        ns = {"tk": self.fake_tk, "theme": self.theme_mod,
              "UF": lambda *a, **k: ("Malgun Gothic", 11), "nav_bar": box,
              "nav_row1": box, "_NAV_BTNS": []}
        exec(compile(src, "<nav>", "exec"), ns)   # 테스트에서만 클래스 소스를 그대로 실행
        return ns["_TextNavBtn"], box

    def test_text_nav_behaviour(self):
        cls, box = self._load_text_nav_class()
        hits = []
        b = cls("포지션별", lambda: hits.append(1))
        t = self.theme_mod
        self.assertEqual(b.tx.kw["text"], "포지션별")
        self.assertEqual(b.tx.kw["fg"], t.TEXT_SUB)     # 기본: 흐린 글자
        self.assertEqual(b.bar.kw["bg"], t.BG_BAR)     # 꺼짐: 밑줄 안 보임
        b._hover(True)
        self.assertEqual(b.tx.kw["fg"], t.TEXT)         # hover: 글자 밝아짐
        self.assertEqual(b.tx.kw["bg"], t.BG_RAISED)    # hover: 미세 배경
        b._hover(False)
        self.assertEqual(b.tx.kw["fg"], t.TEXT_SUB)
        self.assertEqual(b.tx.kw["bg"], t.BG_BAR)
        # 켜짐 — _posview_btn_sync 와 같은 호출(bg=SUCCESS) → 밑줄이 SUCCESS 로 산다
        b.config(text="모스트: 현재포지션", bg=t.SUCCESS)
        self.assertEqual(b.tx.kw["text"], "포지션별")
        self.assertEqual(b.bar.kw["bg"], t.SUCCESS)
        self.assertEqual(b.tx.kw["fg"], t.TEXT)
        # 다시 꺼짐 — bg=BG_RAISED → 밑줄·강조 해제
        b.config(text="모스트: 전체라인", bg=t.BG_RAISED)
        self.assertEqual(b.tx.kw["text"], "전체라인")
        self.assertEqual(b.bar.kw["bg"], t.BG_BAR)
        self.assertEqual(b.tx.kw["fg"], t.TEXT_SUB)
        # 클릭 → 명령 실행
        b._hit()
        self.assertEqual(hits, [1])
        # hover 는 밑줄 상태를 건드리지 않는다(켜짐은 켜짐대로)
        b.config(bg=t.SUCCESS)
        b._hover(True)
        self.assertEqual(b.bar.kw["bg"], t.SUCCESS)

    def test_slot_tuples_keep_fourteen_fields(self):
        ui = self.find_func("create_graphic_ui")
        appends = [c for c in self.calls_in(ui)
                   if isinstance(c.func, ast.Attribute) and c.func.attr == "append"
                   and isinstance(c.func.value, ast.Name) and c.func.value.id in ("blue_slots", "red_slots")]
        self.assertEqual(len(appends), 2)
        for c in appends:
            self.assertIsInstance(c.args[0], ast.Tuple)
            self.assertEqual(len(c.args[0].elts), 14, "슬롯 튜플 인덱스([12]=칸 프레임,[13]=엠블럼) 계약")

    def test_slot_hairline_and_team_accent_bar(self):
        ui = self.find_func("create_graphic_ui")
        frames = [c for c in self.calls_in(ui) if isinstance(c.func, ast.Attribute) and c.func.attr == "Frame"]
        hair = [c for c in frames
                if isinstance(self.kw(c, "highlightbackground"), ast.Attribute)
                and self.kw(c, "highlightbackground").attr == "LINE"]
        helper = self.attr_calls(ui, "theme", "hairline")
        self.assertGreaterEqual(len(hair) + len(helper), 8,
                                f"카드/슬롯/패널 헤어라인 부족: {len(hair)} + {len(helper)}")
        self.assertGreaterEqual(len(hair), 2, "슬롯 카드(블루/레드)는 직접 1px 헤어라인")
        bars = []
        for c in frames:
            w = self.kw(c, "width")
            bg = self.kw(c, "bg")
            if isinstance(w, ast.Constant) and w.value == 3 and isinstance(bg, ast.Attribute) \
                    and bg.attr in ("TEAM_BLUE", "TEAM_RED"):
                bars.append(bg.attr)
        self.assertEqual(sorted(bars), ["TEAM_BLUE", "TEAM_RED"], "슬롯 좌측 3px 팀 컬러 바")

    def test_numeric_labels_use_tabular_font(self):
        ui = self.find_func("create_graphic_ui")
        assign = [n for n in ast.walk(ui) if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "FONT_SLOT_NUM" for t in n.targets)]
        self.assertEqual(len(assign), 1)
        src = ast.unparse(assign[0].value)
        self.assertIn("FONTS['NUM']", src)
        self.assertIn("UF(", src)          # 이름 있는 폰트 → 창 크기 배율 유지

        used = [c for c in self.calls_in(ui) if isinstance(c.func, ast.Attribute) and c.func.attr == "Label"
                and isinstance(self.kw(c, "font"), ast.Name) and self.kw(c, "font").id == "FONT_SLOT_NUM"]
        self.assertGreaterEqual(len(used), 2)   # 블루/레드 티어·전투력 라벨

    def test_cosmetic_reset_restores_hairline(self):
        reset = None
        for n in ast.walk(self.tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "config":
                k = {kw.arg for kw in n.keywords}
                if {"highlightthickness", "highlightbackground", "bg"} <= k and \
                        isinstance(self.kw(n, "highlightthickness"), ast.Constant) and \
                        self.kw(n, "highlightthickness").value == 1:
                    reset = n
        self.assertIsNotNone(reset, "꾸미기 해제 시 1px 헤어라인 복원")

    # ── 4. 토큰 정리 / 모달 ──
    def test_modals_use_spacing_tokens_and_button_factory(self):
        for cls_name in ("ClanRankingWindow", "TierAssessmentWindow", "ClanSettingsWindow", "GuideWindow"):
            node = self.find_class(cls_name)
            self.assertIsNotNone(node, cls_name)
            self.assertGreaterEqual(ast.unparse(node).count("theme.SP_"), 3, cls_name)
        for cls_name in ("ClanRankingWindow", "TierAssessmentWindow", "ClanSettingsWindow"):
            node = self.find_class(cls_name)
            self.assertGreaterEqual(len(self.attr_calls(node, "theme", "make_button")), 1, cls_name)

    def test_modal_headers_and_bodies_use_surface_tokens(self):
        for cls_name in ("ClanRankingWindow", "TierAssessmentWindow", "ClanSettingsWindow", "GuideWindow"):
            node = self.find_class(cls_name)
            src = ast.unparse(node)
            self.assertIn("theme.BG", src, cls_name)
            self.assertFalse(re.search(r"#[0-9a-fA-F]{6}", src), cls_name)

    def test_raw_scrollbars_are_dark(self):
        """기본 tk.Scrollbar(Windows 회색)는 남기지 않는다."""
        left = [n.lineno for n in ast.walk(self.tree)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr == "Scrollbar" and isinstance(n.func.value, ast.Name) and n.func.value.id == "tk"]
        self.assertEqual(left, [], f"tk.Scrollbar 남음: {left}")


class LobbyLayoutV8371(unittest.TestCase):
    """v83.71 사장님 지시 4건의 회귀 테스트 — 슬롯 4줄 · 메뉴 순서 · 토글 알약 · 스크롤바 숨김.
       (tkinter 가 없는 환경이라 위젯을 만들지 않고 AST 로 구조를 본다.)"""

    @classmethod
    def setUpClass(cls):
        cls.src = open(SRC_PATH, encoding="utf-8").read()
        cls.tree = ast.parse(cls.src)
        cls.ui = next(n for n in ast.walk(cls.tree)
                      if isinstance(n, ast.FunctionDef) and n.name == "create_graphic_ui")
        cls.assigns = {}
        for n in ast.walk(cls.ui):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        cls.assigns[t.id] = n.value

    # ── helpers ──
    def calls(self, pred):
        return [c for c in ast.walk(self.ui) if isinstance(c, ast.Call) and pred(c)]

    def slot_tuple(self, var):
        got = self.calls(lambda c: isinstance(c.func, ast.Attribute) and c.func.attr == "append"
                         and isinstance(c.func.value, ast.Name) and c.func.value.id == var)
        self.assertEqual(len(got), 1, var)
        self.assertIsInstance(got[0].args[0], ast.Tuple)
        return [e.id for e in got[0].args[0].elts if isinstance(e, ast.Name)]

    def test_slot_rows_are_four_separate_lines(self):
        """①아이디 ② 전적 ③모스트 ④고승률픽 — 세 줄이 각자 프레임을 가진다(모스트 잘림 방지)."""
        for var in ("blue_slots", "red_slots"):
            names = self.slot_tuple(var)
            self.assertEqual(len(names), 14, var)
            rows = [names[5], names[7], names[9]]              # 전적줄 · 모스트줄 · 고승률픽줄
            self.assertEqual(len(set(rows)), 3, f"{var}: 세 줄이 같은 프레임이면 다시 한 줄로 붙는다")
            for lbl_i, row_i in ((1, 5), (8, 7), (10, 9)):      # 라벨은 자기 줄 안에 있다
                call = self.assigns.get(names[lbl_i])
                self.assertIsInstance(call, ast.Call, names[lbl_i])
                self.assertEqual(getattr(call.func, "attr", ""), "Label", names[lbl_i])
                self.assertIsInstance(call.args[0], ast.Name, names[lbl_i])
                self.assertEqual(call.args[0].id, names[row_i],
                                 f"{var}: {names[lbl_i]} 는 {names[row_i]} 줄에 있어야 한다")
            # 세로 순서 = 전적 → 모스트 → 고승률픽 (pack(fill=x) 는 만든 순서대로 위에서 아래로 쌓인다)
            y = [self.assigns[r].lineno for r in rows]
            self.assertLess(y[0], y[1], f"{var}: 모스트 줄은 전적 줄 아래")
            self.assertLess(y[1], y[2], f"{var}: 고승률픽 줄은 모스트 줄 아래")
            for r in rows:
                self.assertEqual(getattr(self.assigns[r].func, "attr", ""), "Frame", r)

    def test_jeok_line_has_no_most_text(self):
        """전적 줄에 모스트를 다시 붙이면 모스트 아이콘이 우측에서 잘린다."""
        mixed = [n.value for n in ast.walk(self.ui)
                 if isinstance(n, ast.Constant) and isinstance(n.value, str)
                 and "전적" in n.value and "모스트" in n.value]
        self.assertEqual(mixed, [], "전적 한 줄에 모스트를 같이 쓰면 안 된다")
        labels = [n.value for n in ast.walk(self.ui) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        self.assertIn(" 전적: ", labels)
        self.assertIn(" 모스트", labels, "모스트는 자기 줄 라벨")
        self.assertIn(" 고승률픽", labels, "고승률픽도 자기 줄 라벨")

    def test_fatal_ban_line_removed_from_slots(self):
        """'밴 당할 시 승률 하락' 줄은 슬롯에서 내렸다 — 함수·데이터는 재사용을 위해 보존."""
        uses = [c.lineno for c in ast.walk(self.tree) if isinstance(c, ast.Call)
                and isinstance(c.func, ast.Name) and c.func.id == "_fatal_ban_text"]
        self.assertEqual(uses, [], f"슬롯에서 _fatal_ban_text 호출이 남음: {uses}")
        self.assertTrue(any(isinstance(n, ast.FunctionDef) and n.name == "_fatal_ban_text"
                            for n in ast.walk(self.tree)), "함수 정의는 보존(다시 붙일 때 사용)")
        self.assertNotIn("밴 당할 시 승률", ast.unparse(self.ui))

    def test_multisearch_button_packed_before_title(self):
        """멀티서치 버튼을 먼저 오른쪽에 고정해야 '티서치'로 잘리지 않는다."""
        def pack_call(name):
            got = self.calls(lambda c: isinstance(c.func, ast.Attribute) and c.func.attr == "pack"
                             and isinstance(c.func.value, ast.Name) and c.func.value.id == name)
            self.assertEqual(len(got), 1, name)
            return got[0]
        for btn, title in (("btn_b_multi", "b_title_frame"), ("btn_r_multi", "r_title_frame")):
            b = pack_call(btn)
            side = next((k.value.value for k in b.keywords if k.arg == "side"), None)
            self.assertEqual(side, "right", f"{btn} 는 오른쪽 고정")
            self.assertLess(b.lineno, pack_call(title).lineno,
                            f"{btn} 를 {title} 보다 먼저 pack 해야 남는 폭을 확보한다")

    def test_position_menu_is_a_toggle_pill(self):
        """포지션별/전체라인 = 일반 메뉴와 구분되는 토글 알약(⇄ + 테두리 + 상태 채움)."""
        call = self.assigns.get("btn_posview")
        self.assertIsInstance(call, ast.Call)
        self.assertEqual(getattr(call.func, "id", ""), "_TextNavBtn")
        kws = {k.arg: k.value for k in call.keywords}
        self.assertIsInstance(kws.get("toggle"), ast.Constant)
        self.assertTrue(kws["toggle"].value, "toggle=True 로 알약 스타일")

        nav = next(n for n in ast.walk(self.tree) if isinstance(n, ast.ClassDef) and n.name == "_TextNavBtn")
        nav_src = ast.unparse(nav)
        self.assertIn("TOGGLE_GLYPH", nav_src, "⇄ 글리프로 두 모드를 오간다는 걸 표시")
        self.assertIn("highlightthickness=1", nav_src, "알약 테두리")
        self.assertIn("theme.LINE_STRONG", nav_src)
        self.assertIn("theme.TEXT_ON", nav_src, "켜짐 = 액센트 채움 위 어두운 글자")
        self.assertIn("self.toggle", nav_src, "config(text=, bg=) 계약이 알약에도 먹어야 한다")
        init = next(n for n in nav.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
        self.assertIn("toggle", [a.arg for a in init.args.args], "기존 8개 메뉴 호출은 그대로 동작(기본값 False)")

    def test_right_panel_scrollbars_hidden(self):
        """우측 3칸(고승률 시너지·역시너지·인간상성)의 세로 스크롤바를 숨긴다 — 휠 스크롤은 유지."""
        helper = next((n for n in ast.walk(self.ui)
                       if isinstance(n, ast.FunctionDef) and n.name == "_hide_vbar"), None)
        self.assertIsNotNone(helper, "_hide_vbar 헬퍼 필요")
        helper_src = ast.unparse(helper)
        self.assertIn("vbar", helper_src)
        self.assertIn("pack_forget", helper_src)
        wrapped = self.calls(lambda c: isinstance(c.func, ast.Name) and c.func.id == "_hide_vbar")
        self.assertEqual(len(wrapped), 3, "시너지·역시너지·인간상성 3칸 모두")
        for c in wrapped:
            self.assertEqual(getattr(c.args[0].func, "attr", ""), "ScrolledText", "ScrolledText 를 감싼다")
        # 스크롤바만 숨기고 휠·키 스크롤은 막지 않는다(Text 기본 바인딩 유지) — 내용도 그대로 넣는다.
        self.assertNotIn("unbind\", \"<MouseWheel>", self.src)
        self.assertIn("pos_box = _hide_vbar(", ast.unparse(self.ui))
        # [v83.96] 내용 삽입은 _set_ro_text(pos_box, …) 로 위임한다(같은 글자면 다시 쓰지 않는 dirty-check).
        #   계약은 그대로 — 세 칸 모두 tick 마다 지금 값으로 채워진다.
        self.assertIn("_set_ro_text(pos_box", ast.unparse(self.ui), "내용 삽입은 그대로")
        self.assertIn("_set_ro_text(nemesis_box", ast.unparse(self.ui), "내용 삽입은 그대로")
        ro = ast.unparse(next(n for n in ast.walk(self.tree)
                              if isinstance(n, ast.FunctionDef) and n.name == "_set_ro_text"))
        self.assertIn("insert", ro, "_set_ro_text 가 실제로 Text 에 넣는다")


class GearIconRenderer(unittest.TestCase):
    """⚙ 톱니바퀴 옵션 아이콘 — 순수 Pillow 라 창 없이(테스트·CI) 그려 확인할 수 있다."""

    def setUp(self):
        self.g = load_gear()
        if not getattr(self.g, "PIL_OK", False):
            self.skipTest("Pillow 없음 — 아이콘 렌더 테스트 건너뜀")
        self.bg = load_theme().BG_BAR          # 분석기가 넘기는 헤더 배경색 그대로
        self.fg = load_theme().TEXT_SUB        # 아이콘 색도 같은 테마 토큰

    def test_shape_hole_teeth_and_gaps(self):
        import math
        m = self.g.gear_mask(160)
        self.assertEqual(m.mode, "L")
        w, h = m.size
        self.assertEqual(m.getpixel((w // 2, h // 2)), 0, "가운데 구멍은 뚫려 있다")
        self.assertEqual(m.getpixel((w // 2, int(h * 0.06))), 255, "위쪽 이빨 끝은 찼다")
        self.assertEqual(m.getpixel((w // 2, int(h * 0.5 - h * 0.30))), 255, "구멍과 이빨 사이 허브도 찼다")
        # 이빨 사이 골: 이빨 간격(45°=8개)의 한가운데 방향, 허브 바깥 반지름이면 비어 있다
        ang = math.radians(22.5)
        gx = int(w / 2 + math.cos(ang) * (w / 2) * 0.86)
        gy = int(h / 2 + math.sin(ang) * (h / 2) * 0.86)
        self.assertEqual(m.getpixel((gx, gy)), 0, "이빨 사이 골은 파여 있다")

    def test_eight_teeth_evenly_spaced(self):
        """이빨 8개가 45° 간격 — 이빨 끝은 차고, 그 사이 골은 파여 있다(대칭 확인)."""
        import math
        m = self.g.gear_mask(160)
        w, h = m.size

        def at(ang_deg, k):
            a = math.radians(ang_deg)
            return m.getpixel((int(w / 2 + math.cos(a) * (w / 2) * k),
                               int(h / 2 - math.sin(a) * (h / 2) * k)))

        for i in range(8):
            self.assertEqual(at(90 + 45 * i, 0.90), 255, f"{90 + 45 * i}° 이빨 끝")
            gap = (90 + 45 * i + 22.5) % 360
            self.assertEqual(at(gap, 0.90), 0, f"{gap}° 골")

    def test_left_right_symmetry(self):
        m = self.g.gear_mask(160)
        w, h = m.size
        flip = m.transpose(self.g.Image.FLIP_LEFT_RIGHT)
        diff = sum(1 for a, b in zip(m.tobytes(), flip.tobytes()) if abs(a - b) > 24)
        # 회전 보간 때문에 가장자리 1px 이 좌우로 살짝 다르다 — 눈에 보일 정도면 실패(2%)
        self.assertLess(diff, w * h * 0.02, "좌우 대칭이어야 한다")

    def test_alpha_blended_on_header_bg(self):
        bg = self.g._rgb(self.bg)
        im = self.g.gear_image(20, self.fg, 0.60, bg=self.bg)
        self.assertEqual((im.size, im.mode), ((20, 20), "RGB"))
        hole = im.getpixel((10, 10))
        self.assertLessEqual(max(abs(c - b) for c, b in zip(hole, bg)), 6,
                             "구멍은 거의 배경색 → 라벨에 얹어도 이음새가 없다")
        body = im.getpixel((10, 6))
        self.assertGreater(sum(body) - sum(bg), 100, "허브는 아이콘 색이 섞여 있다")
        bold = self.g.gear_image(20, self.fg, 1.0, bg=self.bg)
        self.assertGreater(sum(bold.getpixel((10, 6))), sum(body), "hover 는 기본(60%)보다 밝다")

    def test_downscale_is_antialiased(self):
        im = self.g.gear_image(24, self.fg, 1.0)      # bg 없음 → RGBA
        self.assertEqual(im.mode, "RGBA")
        alphas = set(im.getchannel("A").tobytes())
        self.assertGreater(len(alphas), 3, "가장자리는 슈퍼샘플링으로 안티앨리어싱된다")
        self.assertEqual(im.getpixel((12, 12))[3], 0, "구멍은 투명")


if __name__ == "__main__":
    unittest.main(verbosity=2)
