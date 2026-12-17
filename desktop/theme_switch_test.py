"""테마 고르기 회귀 시험 (2026-12-16 사장님 지시 '설정에서 테마 색을 바꿀 수 있게' + '이미지 파일 배경 옵션').

   ① 모든 테마에서 글자 대비가 읽힌다(본문 7:1↑, 보조·흐린 글자·팀 글자 4.5:1↑).
   ② 옛 색→새 색 지도가 한 가지로만 정해진다(기본에서 같은 토큰은 같게, 다른 토큰은 다르게).
   ③ 테마를 바꿨다가 '기본'으로 돌아오면 토큰·버튼 색이 처음과 똑같다.
   ④ '내 이미지' — 그림 색으로 만든 팔레트도 ①·②를 지키고, 그림을 못 읽으면 기본 테마로 돌아간다.
   ⑤ 떠 있는 창: recolor_tree 가 위젯·캔버스 그림·Text 태그 색을 새 테마로 바꾼다.

   python3 desktop/theme_switch_test.py
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import theme  # noqa: E402

TEXT_MIN, SOFT_MIN = 7.0, 4.5


def _check_contrast(tc, name, pal):
    c = theme.contrast
    for surf in ("BG", "BG_BAR", "BG_CARD"):
        tc.assertGreaterEqual(c(pal["TEXT"], pal[surf]), TEXT_MIN, f"{name}: TEXT/{surf}")
        tc.assertGreaterEqual(c(pal["TEXT_SUB"], pal[surf]), SOFT_MIN, f"{name}: TEXT_SUB/{surf}")
    for surf in ("BG", "BG_CARD"):
        tc.assertGreaterEqual(c(pal["TEXT_MUT"], pal[surf]), SOFT_MIN, f"{name}: TEXT_MUT/{surf}")
    tc.assertGreaterEqual(c(pal["TEAM_BLUE_FG"], pal["TEAM_BLUE_BG"]), SOFT_MIN, f"{name}: 블루 팀 글자")
    tc.assertGreaterEqual(c(pal["TEAM_RED_FG"], pal["TEAM_RED_BG"]), SOFT_MIN, f"{name}: 레드 팀 글자")
    tc.assertGreaterEqual(c(pal["TEXT"], pal["TEAM_BLUE_SOFT"]), TEXT_MIN, f"{name}: 슬롯(블루) 글자")
    tc.assertGreaterEqual(c(pal["TEXT"], pal["TEAM_RED_SOFT"]), TEXT_MIN, f"{name}: 슬롯(레드) 글자")
    for k in ("ACCENT", "GOLD", "SUCCESS", "WARN", "INFO"):
        tc.assertGreaterEqual(c(pal[k], pal["BG_CARD"]), 3.0, f"{name}: {k} 강조색/카드")


def _check_mapping(tc, name, pal):
    base = {k: v.lower() for k, v in theme._BASE.items()}
    for a in base:
        for b in base:
            if a < b:
                tc.assertEqual(base[a] == base[b], pal[a].lower() == pal[b].lower(),
                               f"{name}: {a}·{b} 같음/다름이 기본과 달라 색 지도가 꼬인다")


class T_Palettes(unittest.TestCase):
    def tearDown(self):
        theme.apply_theme("default")

    def test_theme_list(self):
        self.assertEqual(list(theme.THEMES)[0], "default")
        self.assertIn("light", theme.THEMES)
        self.assertGreaterEqual(len(theme.THEMES), 5)
        self.assertTrue(all(v.get("label") for v in theme.THEMES.values()))

    def test_default_is_untouched(self):
        pal = theme.theme_palette("default")
        self.assertEqual(pal, theme._BASE)

    def test_contrast_every_theme(self):
        for k in theme.THEMES:
            if k == "default":
                continue      # 기본은 예전 그대로(기준점)
            _check_contrast(self, k, theme.theme_palette(k))

    def test_mapping_unambiguous(self):
        for k in theme.THEMES:
            _check_mapping(self, k, theme.theme_palette(k))

    def test_round_trip_back_to_default(self):
        before = theme.current_palette(); btn = dict(theme._BTN_KIND); colors = dict(theme.COLORS)
        for k in theme.THEMES:
            theme.apply_theme(k)
            self.assertEqual(theme.CURRENT[0], k)
            self.assertEqual(theme.BG, theme.THEMES[k].get("BG", before["BG"]))
        theme.apply_theme("default")
        self.assertEqual(theme.current_palette(), before)
        self.assertEqual(theme._BTN_KIND, btn)
        self.assertEqual(theme.COLORS, colors)

    def test_light_flags(self):
        theme.apply_theme("light")
        self.assertTrue(theme.IS_LIGHT[0])
        self.assertEqual(theme._BTN_KIND["primary"][1], "#ffffff", "밝은 테마의 진한 버튼 글자는 흰색")
        theme.apply_theme("ocean")
        self.assertFalse(theme.IS_LIGHT[0])

    def test_mapping_returned(self):
        _k, m = theme.apply_theme("ocean")
        self.assertEqual(m[theme._BASE["BG"].lower()], theme.THEMES["ocean"]["BG"].lower())
        _k, m2 = theme.apply_theme("ocean")
        self.assertEqual(m2, {}, "같은 테마를 다시 적용하면 바꿀 색이 없다")

    def test_unknown_key_is_default(self):
        k, _m = theme.apply_theme("없는테마")
        self.assertEqual(k, "default")


class T_Image(unittest.TestCase):
    def tearDown(self):
        theme.apply_theme("default")

    def _img(self, color_fn):
        from PIL import Image
        im = Image.new("RGB", (64, 40))
        for x in range(64):
            for y in range(40):
                im.putpixel((x, y), color_fn(x, y))
        p = os.path.join(tempfile.mkdtemp(), "bg.png"); im.save(p)
        return p

    def test_image_palette_readable(self):
        samples = {
            "노을": lambda x, y: (200 + x // 2, 80 + y, 60),
            "숲": lambda x, y: (30, 120 + x, 50 + y),
            "흰 종이": lambda x, y: (250, 250, 248),
            "검정": lambda x, y: (0, 0, 0),
            "알록달록": lambda x, y: ((x * 40) % 256, (y * 60) % 256, (x * y) % 256),
        }
        for name, fn in samples.items():
            pal = theme.palette_from_image(self._img(fn))
            self.assertIsNotNone(pal, name)
            _check_contrast(self, "이미지:" + name, pal)
            _check_mapping(self, "이미지:" + name, pal)

    def test_image_theme_applies(self):
        p = self._img(lambda x, y: (40, 60, 160))
        k, m = theme.apply_theme(theme.THEME_IMAGE, image_path=p, image_dim=55)
        self.assertEqual(k, theme.THEME_IMAGE)
        self.assertEqual(theme.IMAGE["path"], p)
        self.assertEqual(theme.IMAGE["dim"], 55)
        self.assertTrue(m)
        img = theme.backdrop_image(p, (300, 120), 55)
        self.assertEqual(img.size, (300, 120))

    def test_missing_or_broken_image_falls_back(self):
        k, _m = theme.apply_theme(theme.THEME_IMAGE, image_path="/없는/경로/bg.png")
        self.assertEqual(k, "default")
        self.assertIsNone(theme.IMAGE["path"])
        bad = os.path.join(tempfile.mkdtemp(), "bad.png")
        with open(bad, "wb") as f:
            f.write(b"not an image")
        k, _m = theme.apply_theme(theme.THEME_IMAGE, image_path=bad)
        self.assertEqual(k, "default")
        k, _m = theme.apply_theme(theme.THEME_IMAGE, image_path=None)
        self.assertEqual(k, "default")

    def test_dim_clamped(self):
        p = self._img(lambda x, y: (90, 90, 90))
        theme.apply_theme(theme.THEME_IMAGE, image_path=p, image_dim=500)
        self.assertEqual(theme.IMAGE["dim"], 90)


def _tk_ready():
    try:
        import tkinter as tk
        r = tk.Tk(); r.destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(_tk_ready(), "tkinter/화면 없음")
class T_Recolor(unittest.TestCase):
    def test_live_recolor(self):
        import tkinter as tk
        theme.apply_theme("default")
        root = tk.Tk(); root.withdraw()
        try:
            f = tk.Frame(root, bg=theme.BG_CARD, highlightbackground=theme.LINE, highlightthickness=1)
            lb = tk.Label(f, text="가", bg=theme.BG_CARD, fg=theme.TEXT_SUB)
            other = tk.Label(f, text="고정", bg="#123456", fg=theme.LOSE)     # 토큰 아닌 색·고정 색은 그대로
            cv = tk.Canvas(f, bg=theme.BG)
            r = cv.create_rectangle(0, 0, 5, 5, fill=theme.ACCENT, outline=theme.LINE)
            tx = tk.Text(f, bg=theme.BG_INPUT, fg=theme.TEXT); tx.tag_configure("g", foreground=theme.GOLD)
            top = tk.Toplevel(root, bg=theme.BG)
            btn = theme.make_button(top, "저장", "primary")
            calls = []
            theme.on_theme_change(lambda m: calls.append(len(m)))
            _k, m = theme.apply_theme("light")
            theme.apply_live(root, m)
            P = theme.THEMES["light"]
            self.assertEqual(f.cget("bg"), P["BG_CARD"]); self.assertEqual(f.cget("highlightbackground"), P["LINE"])
            self.assertEqual(lb.cget("fg"), P["TEXT_SUB"])
            self.assertEqual(other.cget("bg"), "#123456"); self.assertEqual(other.cget("fg"), theme.LOSE)
            self.assertEqual(cv.cget("bg"), P["BG"])
            self.assertEqual(cv.itemcget(r, "fill"), P["ACCENT"]); self.assertEqual(cv.itemcget(r, "outline"), P["LINE"])
            self.assertEqual(tx.cget("bg"), P["BG_BAR"]); self.assertEqual(tx.tag_cget("g", "foreground"), P["GOLD"])
            self.assertEqual(top.cget("bg"), P["BG"])
            self.assertEqual(btn.cget("bg"), P["ACCENT"])
            self.assertEqual(btn.cget("fg"), "#ffffff", "밝은 테마의 진한 버튼 글자는 흰색")
            self.assertTrue(calls and calls[-1] > 0)
            _k, m = theme.apply_theme("default"); theme.apply_live(root, m)
            self.assertEqual(f.cget("bg"), theme._BASE["BG_CARD"]); self.assertEqual(lb.cget("fg"), theme._BASE["TEXT_SUB"])
        finally:
            theme._LISTENERS.clear()
            theme.apply_theme("default")
            root.destroy()


class T_CardRender(unittest.TestCase):
    def test_gauges_take_theme_colors(self):
        import card_render as CR
        a = CR.winrate_gauge(152, 22, 55, bg="#e2ebff", text="#1b2232", track="#cfd8e8")
        b = CR.power_gauge(132, 22, 6.0, bg="#e2ebff", text="#1b2232", track="#dde3ee", label="전투력")
        self.assertEqual(a.size, (152, 22)); self.assertEqual(b.size, (132, 22))


if __name__ == "__main__":
    unittest.main(verbosity=2)
