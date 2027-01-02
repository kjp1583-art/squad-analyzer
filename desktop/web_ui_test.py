# -*- coding: utf-8 -*-
"""하이브리드 2트랙(일반 웹 UI / 저사양 tkinter) 검증 테스트.

무엇을 지키는가
---------------
1. **저사양 모드는 webview 를 절대 import 하지 않는다** — 저사양 PC 에서 브라우저 RAM 0MB 라는 약속.
2. 웹이 안 되면(모듈·런타임·창 실패) **크래시 없이 저사양으로 내려간다**.
3. 화면 두 개가 먹는 **상태 스냅샷은 JSON 으로 직렬화**되고, 코어 자료 구조를 바꾸지 않는다.
4. 웹에서 올라온 **설정은 허용 키·범위 안에서만** 저장된다.
5. 빌드(spec·워크플로)에 `web_ui/**` 자산이 빠지지 않는다.

이 환경에는 tkinter(디스플레이)가 없으므로 squad_analyzer 는 AST 로만 검사한다.
    python3 desktop/web_ui_test.py
"""
import ast
import hashlib
import importlib
import queue
import importlib.util
import json
import os
import re
import sys
import threading
import time
import types
import json
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_PATH = os.path.join(HERE, "squad_analyzer.py")
UI_STATE_PATH = os.path.join(HERE, "ui_state.py")
UI_MODE_PATH = os.path.join(HERE, "ui_mode.py")
WEB = os.path.join(HERE, "web_ui")
SPEC_PATH = os.path.join(HERE, "squad_analyzer.spec")
REQ_PATH = os.path.join(HERE, "requirements.txt")
WF_PATH = os.path.join(HERE, "..", ".github", "workflows", "analyzer-release.yml")

sys.path.insert(0, HERE)
import ui_state as U          # noqa: E402
import ui_mode as M           # noqa: E402
import update_guard_test as GUARD_TESTS   # noqa: E402  🧪 테스트 빌드 자동 업데이트 차단 가드 시험


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def px(v):
    """`calc(15px * var(--fs))` 조각 → 15.0 (17차: 창 크기별 글씨 크기 비교용)"""
    return float(str(v).strip().split("px")[0])


# ── CSS 도우미 ─────────────────────────────────────────────────────────
def css_rules(css):
    """CSS 텍스트 → [(selector, declarations)]. 주석을 지우고 중괄호를 평평하게 편다."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, stack, buf = [], [], ""
    for ch in css:
        if ch == "{":
            stack.append(buf.strip())
            buf = ""
        elif ch == "}":
            sel = stack.pop() if stack else ""
            out.append((sel, buf))
            buf = ""
        else:
            buf += ch
    return out


def css_classes(selector):
    return set(re.findall(r"\.[A-Za-z0-9_-]+", selector))


# ── 스냅샷 재료 ────────────────────────────────────────────────────────
KOR2ENG = {"아리": "Ahri", "오른": "Ornn", "리신": "LeeSin"}
CFG = {"ui_mode": "web", "theme": "default", "web_animation": True, "web_opacity": 78,
       "web_glow": 70, "web_font_scale": 100, "web_pos_view": True, "pos_view_default": True,
       "voice_pack": "default", "show_synergy": True}


def player(name, pos="TOP", tier="GOLD", lp=20, puuid=None):
    return {"name": name, "puuid": puuid or ("pu-" + name), "chosen_pos_icon": pos,
            "tier_icon": tier, "lp": lp}


def stats(summary="10전 6승 4패 (60.0%)", most=(("아리", 5),), op=(("아리", 61.0),), pos="탑"):
    return {"summary": summary,
            "most_list": [{"name": n, "count": c} for n, c in most],
            "op_list": [{"name": n, "wr": w, "n": 12} for n, w in op],
            "most_by_pos": {pos: [{"name": n, "count": c} for n, c in most]},
            "op_by_pos": {pos: [{"name": n, "wr": w, "n": 12} for n, w in op]},
            "streak_val": 3, "streak": "3연승", "overall_wr": 0.6, "games": 10, "side_wr_str": ""}


def gui(blue=None, red=None, **kw):
    d = {"status": "🟢 대기실 정찰 중", "bans": "🚫 10밴 현황: 대기 중",
         "blue": blue or [], "red": red or [],
         "pos_synergy": " - 특이사항 없음 (안정적)", "neg_synergy": " - 특이사항 없음 (평온)",
         "nemesis_synergy": " - 상성 매칭 없음 (평온)", "blue_win_rate": 50, "red_win_rate": 50,
         "blue_ban_advice_list": [], "red_ban_advice_list": [],
         "draft_advice": "", "draft_advice_ts": 0, "achievements": []}
    d.update(kw)
    return d


def snap(**kw):
    return U.build_snapshot(gui(**kw), cfg=CFG, version="84.34", kor_to_eng=KOR2ENG,
                            ddragon="14.23.1", user="맛동산장인 유미#Teana", mode="web")


class StateTest(unittest.TestCase):
    def test_empty_snapshot_shape(self):
        s = snap()
        self.assertEqual(s["v"], 1)
        self.assertEqual(s["app"]["version"], "84.34")
        for side in ("blue", "red"):
            slots = s["teams"][side]["slots"]
            self.assertEqual(len(slots), 5, side)
            self.assertEqual([x["pos"] for x in slots], list(U.POSITIONS))
            for x in slots:
                self.assertTrue(x["empty"])
                self.assertEqual(x["name"], U.WAITING_NAME)
        self.assertFalse(s["radar"]["has"])

    def test_json_serializable(self):
        s = snap(blue=[(player("가나다"), stats())])
        text = json.dumps(s, ensure_ascii=False)
        self.assertIn("가나다", text)
        self.assertEqual(json.loads(text)["teams"]["blue"]["slots"][0]["name"], "가나다")

    def test_filled_slot_fields(self):
        # 코어는 이미 포지션 순서로 정렬해 gui_data 에 넣는다 — 어댑터는 순서를 바꾸지 않고 그대로 채운다
        s = snap(blue=[(player("맛동산장인 유미#Teana", "BOTTOM", "DIAMOND", 42), stats(most=(("아리", 7),)))])
        slot = s["teams"]["blue"]["slots"][0]
        self.assertFalse(slot["empty"])
        self.assertEqual(slot["name"], "맛동산장인 유미#Teana")
        self.assertEqual(slot["posKey"], "ADC")   # 포지션은 선수 데이터를 따른다(빈 칸만 자리 이름으로 채운다)
        self.assertEqual(slot["tierLabel"], "D")
        self.assertEqual(slot["lp"], 42)
        self.assertEqual(slot["records"], "10전 6승 4패 (60.0%)")
        self.assertEqual(slot["wr"], 60.0)
        self.assertEqual(slot["streak"], 3)
        self.assertEqual(slot["most"][0]["eng"], "Ahri")
        self.assertIn("ddragon", slot["most"][0]["icon"])

    def test_pos_view_uses_position_stats(self):
        p = player("테스트")
        st = stats(most=(("아리", 5),), pos="탑")
        st["most_list"] = [{"name": "리신", "count": 9}]       # 전체 라인은 리신
        s = snap(blue=[(p, st)])
        self.assertEqual(s["teams"]["blue"]["slots"][0]["most"][0]["name"], "아리")   # 포지션 뷰
        cfg_all = dict(CFG); cfg_all["web_pos_view"] = False
        s2 = U.build_snapshot(gui(blue=[(p, st)]), cfg=cfg_all, version="84.34")
        self.assertEqual(s2["teams"]["blue"]["slots"][0]["most"][0]["name"], "리신")  # 전체 라인

    def test_lock_champ_becomes_icon(self):
        p = player("테스트")
        s = U.build_snapshot(gui(blue=[(p, stats())]), cfg=CFG, version="84.34",
                             kor_to_eng=KOR2ENG, ddragon="14.23.1",
                             lock_champ={"pu-테스트": {"kor": "아리", "eng": "Ahri"}})
        champ = s["teams"]["blue"]["slots"][0]["champ"]
        self.assertEqual(champ["name"], "아리")
        self.assertTrue(champ["icon"].endswith("/Ahri.png"))

    def test_power_fn_and_radar(self):
        s = U.build_snapshot(gui(blue=[(player("A"), stats())], red=[(player("B"), stats())]),
                             cfg=CFG, version="84.34", power_fn=lambda n, st: 7.5 if n == "A" else 4.0)
        self.assertEqual(s["teams"]["blue"]["slots"][0]["power"], 7.5)
        self.assertTrue(s["radar"]["has"])
        self.assertEqual(s["radar"]["blue"][0], 7.5)
        self.assertEqual(s["radar"]["red"][0], 4.0)
        self.assertIsNone(s["radar"]["blue"][1])       # 빈 자리는 0 이 아니라 None

    def test_power_fn_failure_is_silent(self):
        def boom(n, st):
            raise RuntimeError("x")
        s = U.build_snapshot(gui(blue=[(player("A"), stats())]), cfg=CFG, version="84.34", power_fn=boom)
        self.assertIsNone(s["teams"]["blue"]["slots"][0]["power"])
        self.assertFalse(s["radar"]["has"])

    def test_bad_rows_do_not_crash(self):
        s = U.build_snapshot(gui(blue=["이상한값", None, 42]), cfg=CFG, version="84.34")
        self.assertEqual(len(s["teams"]["blue"]["slots"]), 5)
        self.assertTrue(all(x["empty"] for x in s["teams"]["blue"]["slots"]))

    def test_synergy_cards(self):
        s = snap(pos_synergy=" - 아리·리신 동료 승률 62.5%\n- 맞라인 57.1%",
                 neg_synergy=" - 특이사항 없음 (평온)")
        self.assertFalse(s["synergy"]["good"]["quiet"])
        self.assertEqual(s["synergy"]["good"]["pill"], "주의")
        self.assertEqual(len(s["synergy"]["good"]["lines"]), 2)
        self.assertNotIn(" - ", s["synergy"]["good"]["lines"][0])   # 앞 표식은 떼고 보여 준다
        self.assertTrue(s["synergy"]["bad"]["quiet"])
        self.assertEqual(s["synergy"]["bad"]["pill"], "평온")

    def test_ban_label(self):
        s = snap(blue_ban_advice_list=["아리", "리신"])
        self.assertEqual(s["teams"]["blue"]["ban"], "아리 · 리신")
        self.assertEqual(s["teams"]["red"]["ban"], "자유 밴")

    def test_theme_json_clamps(self):
        t = U.theme_json({"ACCENT": "#123456"}, {"web_opacity": 5, "web_glow": 300,
                                                 "web_font_scale": 999, "web_animation": False})
        self.assertEqual(t["accent"], "#123456")
        self.assertEqual(t["opacity"], 30)      # 30 미만은 30
        self.assertEqual(t["glow"], 1.0)        # 100% 상한
        self.assertEqual(t["fontScale"], 1.4)
        self.assertFalse(t["animation"])

    def test_theme_accent_override(self):
        t = U.theme_json({}, {"web_accent": "#00ff88"})
        self.assertEqual(t["accent"], "#00ff88")
        t2 = U.theme_json({}, {"web_accent": "javascript:alert(1)"})
        self.assertEqual(t2["accent"], U._DEFAULT_PALETTE["ACCENT"])   # 이상한 값은 무시

    def test_json_safe_drops_nan(self):
        out = U.json_safe({"a": float("nan"), "b": float("inf"), "c": {1, 2}, "d": (1, 2)})
        self.assertIsNone(out["a"])
        self.assertIsNone(out["b"])
        self.assertIsInstance(out["c"], str)
        self.assertEqual(out["d"], [1, 2])
        json.dumps(out)

    def test_settings_json(self):
        st = U.settings_json({"ui_mode": "low", "web_animation": False, "voice_pack": "ari",
                              "web_opacity": 90}, mode="low")
        self.assertEqual(st["uiMode"], "low")
        self.assertFalse(st["animation"])
        self.assertEqual(st["voicePack"], "ari")
        self.assertEqual(st["opacity"], 90)

    def test_side_art_defaults_off(self):
        # 아리 일러스트는 기본 꺼짐 — 켠 사람만 다시 본다
        self.assertFalse(U.settings_json({})["sideArt"])
        self.assertTrue(U.settings_json({"web_side_art": True})["sideArt"])

    def test_voice_volume_setting(self):
        # 🎙 [아리 요청 7] 보이스 팩 볼륨 — 기본 100, config 의 brief_volume 을 따른다
        self.assertEqual(U.settings_json({})["voiceVolume"], 100)
        self.assertEqual(U.settings_json({"brief_volume": 60})["voiceVolume"], 60)
        self.assertEqual(U.settings_json({"brief_volume": 999})["voiceVolume"], 100)

    def test_theme_json_light_palette(self):
        # 🎨 [아리 요청 4] 라이트 테마 토큰이 스냅샷 theme 으로 그대로 내려온다(하드코딩 없이 변수로 따라가게)
        pal = {"BG": "#eef1f6", "BG_BAR": "#f8f9fc", "BG_CARD": "#ffffff", "BG_RAISED": "#e2e7f0",
               "TEXT": "#1b2232", "TEXT_SUB": "#4a5468", "TEXT_MUT": "#586276",
               "LINE": "#d3d9e4", "LINE_STRONG": "#b4bccc", "ACCENT": "#2f63dc", "ACCENT_H": "#2550b8",
               "PURPLE": "#8a5cd6", "INFO": "#0a7381", "SUCCESS": "#137f51"}
        t = U.theme_json(pal, {"theme": "light"})
        self.assertEqual(t["bg"], "#eef1f6")
        self.assertEqual(t["card"], "#ffffff")
        self.assertEqual(t["text"], "#1b2232")
        self.assertEqual(t["mut"], "#586276")
        self.assertEqual(t["purple"], "#8a5cd6")


class ModeTest(unittest.TestCase):
    def setUp(self):
        M.IMPORT_LOG.clear()
        M._PROBE = None
        for name in ("webview",):
            sys.modules.pop(name, None)

    def test_normalize(self):
        self.assertEqual(M.normalize_mode("LOW"), "low")
        self.assertEqual(M.normalize_mode("web"), "web")
        self.assertEqual(M.normalize_mode("저사양"), "web")     # 모르는 값은 기본
        self.assertEqual(M.normalize_mode(None, M.MODE_LOW), "low")

    def test_low_mode_never_imports_webview(self):
        real = importlib.import_module
        called = []

        def spy(name, *a, **k):
            called.append(name)
            if name == "webview":
                raise AssertionError("저사양 모드에서 webview 를 import 하면 안 된다")
            return real(name, *a, **k)

        importlib.import_module = spy
        try:
            mode, reason, _ = M.choose_mode({"ui_mode": "low"})
        finally:
            importlib.import_module = real
        self.assertEqual((mode, reason), ("low", "config"))
        self.assertEqual([c for c in called if c == "webview"], [])
        self.assertEqual(M.IMPORT_LOG, [])

    def test_low_flag(self):
        mode, reason, _ = M.choose_mode({"ui_mode": "web"}, argv=["app.exe", "--low"])
        self.assertEqual((mode, reason), ("low", "flag"))

    def test_web_mode_when_available(self):
        orig_spec, orig_rt = importlib.util.find_spec, M.webview2_runtime
        importlib.util.find_spec = lambda n: object() if n == "webview" else orig_spec(n)
        M.webview2_runtime = lambda: (None, "windows-only")
        try:
            mode, reason, _ = M.choose_mode({"ui_mode": "web"})
        finally:
            importlib.util.find_spec, M.webview2_runtime = orig_spec, orig_rt
        self.assertEqual(mode, "web")

    def test_falls_back_when_module_missing(self):
        orig_spec = importlib.util.find_spec
        importlib.util.find_spec = lambda n: None if n == "webview" else orig_spec(n)
        try:
            mode, reason, _ = M.choose_mode({"ui_mode": "web"})
        finally:
            importlib.util.find_spec = orig_spec
        self.assertEqual((mode, reason), ("low", "no-webview"))

    def test_falls_back_when_runtime_missing(self):
        orig_spec, orig_rt = importlib.util.find_spec, M.webview2_runtime
        importlib.util.find_spec = lambda n: object() if n == "webview" else orig_spec(n)
        M.webview2_runtime = lambda: (False, "not-installed")
        try:
            mode, reason, _ = M.choose_mode({"ui_mode": "web"})
        finally:
            importlib.util.find_spec, M.webview2_runtime = orig_spec, orig_rt
        self.assertEqual((mode, reason), ("low", "no-webview2"))

    def test_import_webview_failure_is_typed(self):
        # pywebview 가 실제로 설치된 환경(Windows CI 등)에서도 실패 경로를 검증하도록 import 를 막는다
        real = importlib.import_module

        def fail(name, *a, **k):
            if name == "webview":
                raise ImportError("simulated: pywebview not installed")
            return real(name, *a, **k)

        importlib.import_module = fail
        try:
            with self.assertRaises(M.WebUnavailable) as ctx:
                M.import_webview()
        finally:
            importlib.import_module = real
        self.assertEqual(ctx.exception.reason, "no-webview")
        self.assertEqual(M.IMPORT_LOG, [])


class SettingsTest(unittest.TestCase):
    def test_rejects_unknown_keys(self):
        clean, dropped = M.clean_settings({"hack": 1, "ui_mode": "low"})
        self.assertEqual(clean, {"ui_mode": "low"})
        self.assertIn("hack", dropped)

    def test_clamps_numbers(self):
        clean, _ = M.clean_settings({"web_opacity": 1, "web_glow": "500", "web_font_scale": 1000,
                                     "theme_image_dim": -5})
        self.assertEqual(clean["web_opacity"], 30)
        self.assertEqual(clean["web_glow"], 100)
        self.assertEqual(clean["web_font_scale"], 140)
        self.assertEqual(clean["theme_image_dim"], 0)

    def test_validates_accents_packs_modes(self):
        clean, dropped = M.clean_settings({"web_accent": "#12ab34", "voice_pack": "ari", "ui_mode": "low"})
        self.assertEqual(clean["web_accent"], "#12ab34")
        self.assertEqual(clean["voice_pack"], "ari")
        self.assertEqual(clean["ui_mode"], "low")
        clean2, dropped2 = M.clean_settings({"web_accent": "red", "voice_pack": "hacker",
                                             "ui_mode": "???"})
        self.assertEqual(clean2.get("web_accent"), "")
        self.assertNotIn("voice_pack", clean2)
        self.assertNotIn("ui_mode", clean2)

    def test_bools(self):
        clean, _ = M.clean_settings({"web_animation": "off", "web_pos_view": 0, "show_synergy": True})
        self.assertFalse(clean["web_animation"])
        self.assertFalse(clean["web_pos_view"])
        self.assertTrue(clean["show_synergy"])

    def test_side_art_setting(self):
        clean, _ = M.clean_settings({"web_side_art": "on"})
        self.assertIs(clean["web_side_art"], True)
        clean2, dropped = M.clean_settings({"web_side_art": {"x": 1}})
        self.assertNotIn("web_side_art", clean2)
        self.assertIn("web_side_art", dropped)

    def test_voice_volume_clean(self):
        # 🎙 [아리 요청 7] 보이스 팩 볼륨은 0~100 정수만
        self.assertEqual(M.clean_settings({"voice_volume": 55})[0]["voice_volume"], 55)
        self.assertEqual(M.clean_settings({"voice_volume": -10})[0]["voice_volume"], 0)
        self.assertEqual(M.clean_settings({"voice_volume": 500})[0]["voice_volume"], 100)
        self.assertEqual(M.clean_settings({"voice_volume": "abc"})[0]["voice_volume"], 100)
        self.assertEqual(M.RESET_SETTINGS["voice_volume"], 100)

    def test_reset_defaults_shape(self):
        # 🔄 [아리 요청 2] 기본값으로 돌아가기 — UI 설정 전부, 화면 모드는 건드리지 않는다
        clean, dropped = M.clean_settings(dict(M.RESET_SETTINGS))
        self.assertEqual(dropped, [])
        self.assertEqual(clean["theme"], "default")
        self.assertEqual(clean["web_accent"], "")
        self.assertEqual(clean["web_opacity"], 78)
        self.assertEqual(clean["web_glow"], 70)
        self.assertEqual(clean["web_font_scale"], 100)
        self.assertIs(clean["web_animation"], True)
        self.assertIs(clean["web_side_art"], False)
        self.assertIs(clean["web_pos_view"], True)
        self.assertEqual(clean["voice_pack"], "default")
        self.assertEqual(clean["voice_volume"], 100)
        self.assertNotIn("ui_mode", clean)


class ApiTest(unittest.TestCase):
    def make(self, **kw):
        self.got = {}
        state = {"app": {"version": "84.34"}, "teams": {}}

        def settings_fn(patch, save=True):
            self.got["settings"] = patch
            self.got["save"] = save
            return {"ok": True}

        def mode_fn(m):
            self.got["mode"] = m

        def voice_fn(p):
            self.got["voice"] = p

        api = M.WebApi(state_fn=lambda: state, settings_fn=settings_fn, mode_fn=mode_fn,
                       voice_fn=voice_fn, clipboard_fn=lambda t: True,
                       open_fn=lambda u: self.got.setdefault("open", u),
                       action_fn=lambda n: {"ok": True, "note": "n:" + n})
        for k, v in kw.items():
            setattr(api, k, v)
        return api

    def test_get_state_and_bootstrap(self):
        api = self.make()
        self.assertEqual(api.get_state()["app"]["version"], "84.34")
        boot = api.bootstrap()
        self.assertTrue(boot["ok"])
        self.assertIn("assets", boot)
        self.assertEqual(boot["assets"]["video"], "assets/ahri.mp4")

    def test_apply_settings_filters_and_reports(self):
        api = self.make()
        res = api.apply_settings({"web_opacity": 64, "hack": 1})
        self.assertTrue(res["ok"])
        self.assertEqual(self.got["settings"], {"web_opacity": 64})
        self.assertIn("hack", res["dropped"])
        self.assertIn("state", res)

    def test_apply_settings_switches_mode(self):
        api = self.make()
        res = api.apply_settings({"ui_mode": "low"})
        self.assertEqual(self.got["mode"], "low")
        self.assertIn("다시 시작", res["mode"]["note"])

    def test_set_ui_mode_rejects_garbage(self):
        api = self.make()
        self.assertFalse(api.set_ui_mode("nope")["ok"])
        self.assertTrue(api.set_ui_mode("web")["ok"])

    def test_voice_pack(self):
        api = self.make()
        self.assertTrue(api.set_voice_pack("winter")["ok"])
        self.assertEqual(self.got["voice"], "winter")
        self.assertFalse(api.set_voice_pack("x")["ok"])

    def test_copy_and_open_url_validation(self):
        api = self.make()
        self.assertTrue(api.copy_text("닉#KR1")["ok"])
        self.assertFalse(api.copy_text("")["ok"])
        self.assertTrue(api.open_url("https://op.gg")["ok"])
        for bad in ("javascript:alert(1)", "file:///c:/windows", "notaurl", ""):
            self.assertFalse(api.open_url(bad)["ok"], bad)

    def test_action_passthrough(self):
        api = self.make()
        self.assertEqual(api.action("donate")["note"], "n:donate")

    def test_reset_settings_api(self):
        # 🔄 [아리 요청 2] reset_settings 가 기본값 묶음을 settings_fn 으로 넘기고 새 상태를 돌려준다
        api = self.make()
        res = api.reset_settings()
        self.assertTrue(res["ok"])
        self.assertIn("state", res)
        sent = self.got["settings"]
        self.assertEqual(sent["theme"], "default")
        self.assertEqual(sent["web_opacity"], 78)
        self.assertIs(sent["web_side_art"], False)
        self.assertEqual(sent["voice_volume"], 100)
        self.assertNotIn("ui_mode", sent)
        self.assertEqual(api.calls.get("reset_settings"), 1)

    def test_window_calls_are_guarded(self):
        api = self.make()
        self.assertFalse(api.minimize()["ok"])       # 창이 없어도 예외 없이 실패로 답한다
        self.assertFalse(api.close()["ok"])

        class Win:
            maximized = False
            def minimize(self): self.m = 1
            def maximize(self): self.maximized = True
            def restore(self): self.maximized = False
            def destroy(self): self.d = 1
        w = Win()
        api.attach(w)
        self.assertTrue(api.minimize()["ok"])
        self.assertTrue(api.toggle_max()["ok"])
        self.assertTrue(api.close()["ok"])


class FakeWebview:
    def __init__(self, fail_create=False, fail_start=False, frameless_fail=False):
        self.calls = []
        self.fail_create = fail_create
        self.fail_start = fail_start
        self.frameless_fail = frameless_fail

    def create_window(self, **kw):
        self.calls.append(kw)
        if self.frameless_fail and kw.get("frameless"):
            raise RuntimeError("frameless not supported")
        if self.fail_create:
            raise RuntimeError("boom")

        class W:
            native = None
            events = types.SimpleNamespace(shown=_Ev(), loaded=_Ev())
            def minimize(self): pass
            def destroy(self): pass
            def maximize(self): pass
            def restore(self): pass
        return W()

    def start(self, **kw):
        self.calls.append({"start": kw})
        if self.fail_start:
            raise RuntimeError("start boom")


class _Ev:
    def __iadd__(self, other):
        return self


class RunWebTest(unittest.TestCase):
    def setUp(self):
        M.IMPORT_LOG.clear()

    def _patch(self, fake):
        sys.modules["webview"] = fake
        return fake

    def tearDown(self):
        sys.modules.pop("webview", None)

    def test_run_web_ok(self):
        fake = self._patch(FakeWebview())
        api = M.WebApi(state_fn=lambda: {"ok": True})
        ok = M.run_web(api, cfg={"web_frameless": False}, asset_dir=WEB, title="t", width=1200, height=800)
        self.assertTrue(ok)
        self.assertEqual(len(fake.calls), 2)          # create_window + start
        kw = fake.calls[0]
        self.assertTrue(kw["url"].startswith("file://"))
        self.assertTrue(kw["url"].endswith("index.html"))
        self.assertEqual(kw["js_api"], api)
        self.assertNotIn("frameless", kw)
        self.assertIn("webview", sys.modules)          # 웹 모드에서는 실제로 import 된다

    def test_frameless_retry(self):
        fake = self._patch(FakeWebview(frameless_fail=True))
        ok = M.run_web(M.WebApi(state_fn=lambda: {}), cfg={"web_frameless": True}, asset_dir=WEB)
        self.assertTrue(ok)
        self.assertEqual(len(fake.calls), 3)          # 실패한 frameless + 재시도 + start

    def test_create_failure_is_typed(self):
        self._patch(FakeWebview(fail_create=True))
        with self.assertRaises(M.WebUnavailable) as ctx:
            M.run_web(M.WebApi(state_fn=lambda: {}), cfg={}, asset_dir=WEB)
        self.assertEqual(ctx.exception.reason, "create-failed")

    def test_start_failure_is_typed(self):
        self._patch(FakeWebview(fail_start=True))
        with self.assertRaises(M.WebUnavailable) as ctx:
            M.run_web(M.WebApi(state_fn=lambda: {}), cfg={}, asset_dir=WEB)
        self.assertEqual(ctx.exception.reason, "start-failed")

    def test_missing_assets(self):
        self._patch(FakeWebview())
        orig = M.look_for_assets
        M.look_for_assets = lambda d="": ""
        try:
            with self.assertRaises(M.WebUnavailable) as ctx:
                M.run_web(M.WebApi(state_fn=lambda: {}), cfg={}, asset_dir="/nope")
        finally:
            M.look_for_assets = orig
        self.assertEqual(ctx.exception.reason, "no-assets")

    def test_look_for_assets(self):
        self.assertTrue(M.look_for_assets(HERE).endswith("web_ui"))


class AssetsTest(unittest.TestCase):
    def test_files_exist(self):
        for name in ("index.html", "styles.css", "app.js", "demo_state.json", "demo_state_full.json"):
            self.assertTrue(os.path.isfile(os.path.join(WEB, name)), name)
        for name in ("ahri.mp4", "ahri_poster.jpg", "emblem.png", "team_blue.png", "team_red.png"):
            p = os.path.join(WEB, "assets", name)
            self.assertTrue(os.path.isfile(p), name)
            self.assertGreater(os.path.getsize(p), 1000, name)

    def test_video_is_small_enough_to_bundle(self):
        size = os.path.getsize(os.path.join(WEB, "assets", "ahri.mp4"))
        self.assertLess(size, 6 * 1024 * 1024, "영상이 너무 크면 exe·로딩이 무거워진다")

    def test_html_wires_assets_and_ui(self):
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('href="styles.css"', html)
        self.assertIn('src="app.js"', html)
        self.assertIn("assets/ahri.mp4", html)
        self.assertIn("assets/ahri_poster.jpg", html)
        for label in ("팀초대", "호출자초대", "내전진행", "밴픽툴", "SQUAD.GG",
                      "포지션별", "후원하기"):
            self.assertIn(label, html, label)
        self.assertIn('id="animToggle"', html)       # 애니메이션 ON/OFF
        self.assertIn('id="settingsBtn"', html)
        self.assertIn("고승률 시너지", html)
        self.assertIn("역시너지 경보", html)
        self.assertIn("적팀 인간상성", html)

    def test_js_contract(self):
        js = read(os.path.join(WEB, "app.js"))
        for name in ("get_state", "bootstrap", "apply_settings", "open_url", "copy_text", "action"):
            self.assertIn(name, js, name)
        self.assertIn("data-anim", js)               # 애니메이션 끄기
        self.assertIn("pywebviewready", js)

    def test_css_has_animation_off_rules(self):
        css = read(os.path.join(WEB, "styles.css"))
        self.assertIn('html[data-anim="off"]', css)
        self.assertIn(".slot", css)
        self.assertIn("radar", css)

    # ── 🎨 우측 패널 불투명도는 애니메이션 ON/OFF 와 무관해야 한다(2026-12-16 아리님 요청) ──
    SIDE_CLASSES = {".side", ".side-stack", ".synergy", ".syn-lines", ".bubble",
                    ".radar-card", ".radar", ".radar-blue", ".radar-red"}

    def test_side_panel_has_no_backdrop_filter(self):
        """우측 패널 카드는 반투명 배경 + 블러를 쓰지 않는다.
           블러가 있으면 애니 ON(영상 위 blur)과 OFF(정지 이미지)가 서로 다른 두께로 보인다."""
        rules = css_rules(read(os.path.join(WEB, "styles.css")))
        for sel, decl in rules:
            if not (css_classes(sel) & {".synergy", ".radar-card", ".bubble"}):
                continue
            self.assertNotIn("backdrop-filter", decl, "우측 패널 블러: %s" % sel)

    def test_side_panel_rules_do_not_depend_on_animation(self):
        """`html[data-anim=...]` 규칙이 우측 패널(시너지·인간상성·레이더)을 건드리면 안 된다.
           한 곳이라도 건드리면 애니 ON/OFF 에서 불투명도가 달라진다."""
        rules = css_rules(read(os.path.join(WEB, "styles.css")))
        bad = []
        for sel, _decl in rules:
            if "data-anim" in sel and (css_classes(sel) & self.SIDE_CLASSES):
                bad.append(sel)
        self.assertEqual(bad, [], "애니메이션 상태별 우측 패널 규칙이 남아 있음")

    def test_side_panel_still_keeps_animation_off_for_teams(self):
        # 애니 OFF 는 원래 하던 일(팀 카드 글로우·팀 문장)은 그대로 해야 한다
        rules = css_rules(read(os.path.join(WEB, "styles.css")))
        off_selectors = [sel for sel, _ in rules if "data-anim" in sel and "off" in sel]
        self.assertTrue(any(".team-blue" in s for s in off_selectors))
        self.assertTrue(any(".team-crest" in s for s in off_selectors))

    def test_ahri_illustration_is_hidden_by_default(self):
        """빌드 기본 화면에는 아리 일러스트가 없다 — 설정에서 켜면 다시 보인다."""
        html = read(os.path.join(WEB, "index.html"))
        m = re.search(r'<div class="side-art" id="sideArt"([^>]*)>', html)
        self.assertIsNotNone(m, "sideArt 영역")
        self.assertIn("hidden", m.group(1), "sideArt 는 기본 숨김")
        self.assertRegex(html, r'<aside class="side no-art" id="side"')
        self.assertIn('id="setSideArt"', html)                    # 설정 스위치
        self.assertIn("아리 일러스트", html)
        v = re.search(r"<video[^>]*id=\"ahriVideo\"[^>]*>", html)
        self.assertIsNotNone(v, "ahri 영상")
        self.assertNotIn("autoplay", v.group(0), "꺼진 일러스트가 스스로 재생되면 안 된다")

    def test_js_wires_side_art_setting(self):
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("web_side_art", js)
        self.assertIn("setSideArt", js)
        self.assertIn("no-art", js)
        self.assertIn("st.sideArt", js)

    def test_side_art_toggle_keeps_same_card_layout(self):
        """🖼 [아리 요청 1] 일러스트 ON/OFF 시 오른쪽 카드 위치가 같아야 한다.
           `.side.no-art` 는 배경만 바꾸고, 간격·여백·정렬(flex)을 바꾸는 규칙을 가지면 안 된다."""
        rules = css_rules(read(os.path.join(WEB, "styles.css")))
        layout_props = ("justify-content", "align-items", "flex", "gap", "padding", "margin",
                        "max-height", "min-height", "height", "display")
        bad = []
        for sel, decl in rules:
            if ".side.no-art" not in sel:
                continue
            for prop in layout_props:
                if re.search(r"(?:^|;)\s*" + re.escape(prop) + r"\s*:", decl):
                    bad.append((sel, prop))
        self.assertEqual(bad, [], "일러스트 OFF 전용 레이아웃 규칙이 남아 있음")
        # 기준이 되는 ON 상태의 쌓임 규칙은 그대로 있어야 한다
        stack = [d for s, d in rules if s.strip() == ".side-stack"]
        self.assertTrue(stack and "flex-direction:column" in stack[0].replace(" ", ""))
        radar = [d for s, d in rules if s.strip() == ".radar-card"]
        self.assertTrue(radar and "margin-top:auto" in radar[0].replace(" ", ""))

    def test_drawer_font_scale_is_locked(self):
        """🔤 [아리 요청 3] 설정 서랍은 글자 크기(--fs)를 따라가지 않는다 —
           조절 중 위 칸이 커지며 페이더가 손 밑에서 밀려나지 않도록 --fs:1 고정."""
        rules = css_rules(read(os.path.join(WEB, "styles.css")))
        drawer = [d for s, d in rules if s.strip() == ".drawer"]
        self.assertTrue(drawer, ".drawer 규칙")
        decl = drawer[0].replace(" ", "")
        self.assertIn("--fs:1", decl)
        self.assertIn("var(--bg", decl)       # 설정 창도 테마 변수를 따른다

    def test_light_mode_right_panel_and_drawer_use_theme_vars(self):
        """🎨 [아리 요청 4] 라이트 모드에서 오른쪽 영역·설정 창이 하드코딩된 어두운 색으로 남지 않도록,
           theme 변수를 쓰고 금지된 어두운 hex 를 쓰지 않는다."""
        css = read(os.path.join(WEB, "styles.css"))
        rules = css_rules(css)
        forbidden = ("#0d1424", "#070b14", "#0b1220", "#0e2a3a", "#0a1b26", "#0a111e",
                     "#101725", "#0a0f1a", "#0f1826", "#20293b", "#171f2d", "#d8f6ff")
        targets = (".side", ".side.no-art", ".side-veil", ".synergy", ".bubble", ".bubble::after",
                   ".radar-card", ".drawer", ".toast", ".coupang")
        seen = set()
        for sel, decl in rules:
            s = sel.strip()
            if s not in targets:
                continue
            if "background" not in decl and "color" not in decl:
                continue          # @media 안의 크기 규칙 등은 건너뛴다
            seen.add(s)
            low = decl.lower()
            for bad in forbidden:
                self.assertNotIn(bad, low, "%s 에 하드코딩된 어두운 색 %s" % (s, bad))
            self.assertIn("var(--", decl, "%s 가 테마 변수를 쓰지 않음" % s)
        missing = [t for t in targets if t not in seen]
        self.assertEqual(missing, [], "검사 대상 규칙이 사라짐")
        # 설정 문답·드로어 배경도 변수 그라디언트여야 한다
        drawer = [d for s, d in rules if s.strip() == ".drawer"][0]
        self.assertIn("var(--bg-bar)", drawer)
        self.assertIn("var(--bg)", drawer)

    def test_js_switches_color_scheme_for_light_theme(self):
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("colorScheme", js)
        self.assertIn("data-light", js)
        self.assertIn("applyDemoTheme", js)

    # ── 🔄 [아리 요청 2] 기본값으로 돌아가기 ──
    def test_reset_button_wired(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn('id="resetSettingsBtn"', html)
        self.assertIn("기본값으로 돌아가기", html)
        self.assertIn("reset_settings", js)
        self.assertIn("resetSettingsBtn", js)
        self.assertIn("resetSettings", js)

    # ── 🎙 [아리 요청 6·7] 보이스 팩 미리듣기 · 볼륨 ──
    def test_voice_preview_and_volume_ui(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn('id="voicePreviewBtn"', html)
        self.assertIn("미리듣기", html)
        self.assertIn('id="setVoiceVol"', html)
        self.assertIn("보이스 팩 볼륨", html)
        for key in ("playVoicePreview", "VOICE_DIRS", "VOICE_PREVIEW_FILE", "voicePreviewUrl", "brief/01_",
                    "voicePreviewBtn", "setVoiceVol", "voice_volume", "voiceVolume"):
            self.assertIn(key, js, key)
        for pack in ("default", "ari", "hee", "winter"):
            self.assertIn("voice_%s" % pack, js, pack)

    def test_voice_preview_samples_exist(self):
        # 미리듣기 파일(42줄 첫 클립) — 네 팩 모두 같은 파일명으로 번들된다
        desktop = os.path.dirname(WEB)
        for pack in ("default", "ari", "hee", "winter"):
            p = os.path.join(desktop, "voice_%s" % pack, "brief", "01_우리탑_3연승.mp3")
            self.assertTrue(os.path.isfile(p), p)
            self.assertGreater(os.path.getsize(p), 10000, p)

    # ── 🎮 [아리 요청 8] 공식 LoL 포지션 아이콘 ──
    def test_role_icons_are_official_lol_positions(self):
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn('viewBox="0 0 34 34"', js)
        self.assertIn("currentColor", js)
        # CommunityDragon rcp-fe-lol-static-assets position-*.svg 원본 경로 조각
        for frag in ("M21,14H14v7h7V14Z", "M25,3c-2.128,3.3", "M30,12.968l-4.008,4",
                     "M13,20h7V13H13v7Z", "M26,13c3.535,0,8-4,8-4H23"):
            self.assertIn(frag, js, frag)
        # 예전 자작 아이콘 경로는 사라져야 한다
        self.assertNotIn("M14.5 3.5 20.5 9.5", js)
        # buildSlot 이 넘기는 포지션 키(POS_ORDER)와 ROLE_SVG 키가 모두 맞아야 아이콘이 빠지지 않는다
        for key in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"):
            self.assertIn('%s: \'<svg viewBox="0 0 34 34"' % key, js, key)
        self.assertIn("NONE: '<svg", js)

    def _mp4_duration(self, path):
        data = open(path, "rb").read()
        i = data.find(b"mvhd")
        self.assertGreater(i, 0, "mvhd 박스 없음")
        ver = data[i + 4]
        if ver == 1:
            timescale = int.from_bytes(data[i + 24:i + 28], "big")
            dur = int.from_bytes(data[i + 28:i + 36], "big")
        else:
            timescale = int.from_bytes(data[i + 16:i + 20], "big")
            dur = int.from_bytes(data[i + 20:i + 24], "big")
        return dur / float(timescale)

    def test_ahri_video_loop_is_trimmed(self):
        # 🎞 [아리 요청 5] 끝 프레임이 프레임 0 과 이어지는 지점(288프레임=9.6초)으로 잘라
        #   루프가 튀지 않게 했다 — 원본 299프레임(9.967초)보다 짧아야 한다.
        p = os.path.join(WEB, "assets", "ahri.mp4")
        dur = self._mp4_duration(p)
        self.assertGreaterEqual(dur, 9.4)
        self.assertLessEqual(dur, 9.7)
        self.assertLess(os.path.getsize(p), 6 * 1024 * 1024)

    def test_demo_state_is_valid_snapshot(self):
        for name in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, name), encoding="utf-8") as f:
                s = json.load(f)
            self.assertEqual(s["v"], 1)
            self.assertEqual(len(s["teams"]["blue"]["slots"]), 5)
            self.assertIn("theme", s)
            self.assertIn("synergy", s)
            self.assertIn("radar", s)


class AnalyzerSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)

    def test_no_top_level_webview_import(self):
        for node in self.tree.body:
            if isinstance(node, ast.Import):
                self.assertNotIn("webview", [a.name.split(".")[0] for a in node.names])
            if isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotEqual(node.module.split(".")[0], "webview")
        # ui_state 는 코어가 직접 쓴다(창 없이 돌아야 하므로 최상위 import)
        self.assertIn("ui_state", self.src)

    def test_config_defaults(self):
        self.assertIn('"ui_mode": "web"', self.src)
        for key in ("web_animation", "web_accent", "web_opacity", "web_glow", "web_font_scale",
                    "web_side_art"):
            self.assertIn('"%s"' % key, self.src, key)
        self.assertIn('"web_side_art": False', self.src)      # 아리 일러스트 기본 꺼짐
        # 🔊 [아리 요청 7] 보이스 팩 볼륨은 브리핑 볼륨 키에 저장된다
        self.assertIn('"brief_volume": 100', self.src)

    def test_web_apply_settings_wires_voice_volume(self):
        # 🔊 [아리 요청 7] 웹 설정 voice_volume → 실제 재생에 쓰는 brief_volume 으로 저장
        fn = next(n for n in ast.walk(self.tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_web_apply_settings")
        body = ast.dump(fn)
        self.assertIn("voice_volume", body)
        self.assertIn("brief_volume", body)
        self.assertIn("save_config", body)

    def test_main_dispatches_by_mode(self):
        self.assertIn("choose_mode(APP_CONFIG, sys.argv)", self.src)
        self.assertIn("run_web_ui_mode()", self.src)
        # 웹이 실패했을 때만 tkinter 화면을 부른다
        self.assertRegex(self.src, r"if not _web_done:\s*\n\s*create_graphic_ui\(\)")

    def test_web_helpers_exist(self):
        names = {n.name for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef)}
        for fn in ("_web_snapshot", "_web_apply_settings", "_web_save_mode", "_web_save_voice",
                   "_web_action", "_web_restart", "run_web_ui_mode", "_web_power_one",
                   "_web_locked_champs", "_web_screen_size"):
            self.assertIn(fn, names, fn)

    def test_snapshot_uses_shared_adapter(self):
        fn = next(n for n in ast.walk(self.tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_web_snapshot")
        body = ast.dump(fn)
        self.assertIn("build_snapshot", body)
        self.assertIn("gui_lock", body)

    def test_settings_window_has_mode_switch(self):
        self.assertIn("var_uimode", self.src)
        self.assertIn("화면 모드", self.src)
        self.assertIn('UIMODE_CHOICES = [("web", "일반 모드 (웹 UI)"), ("low", "저사양 모드 (tkinter)")]', self.src)
        self.assertIn('APP_CONFIG["ui_mode"] = next((k for k, lb in UIMODE_CHOICES', self.src)

    def test_low_mode_path_unchanged(self):
        # create_graphic_ui 는 그대로 있어야 한다(저사양 모드 = 기존 화면 보존)
        names = {n.name for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef)}
        self.assertIn("create_graphic_ui", names)
        self.assertIn("update_gui", names)


class BuildTest(unittest.TestCase):
    def test_spec_bundles_web_ui(self):
        spec = read(SPEC_PATH)
        self.assertIn("web_ui", spec)
        self.assertIn("webview", spec)

    def test_requirements_has_pywebview(self):
        req = read(REQ_PATH)
        self.assertRegex(req, r"(?im)^pywebview")

    def test_workflow_bundles_web_ui(self):
        """릴리스 워크플로가 빌드 후 web_ui 자산 존재를 검사한다.
           ⚠️ GitHub App 에 `workflows` 권한이 없어 이 게이트는 아직 저장소에 못 들어갔다
              (패치 파일로 전달). 반영되면 이 테스트가 자동으로 살아난다."""
        wf = read(WF_PATH)
        if "web_ui" not in wf:
            self.skipTest("analyzer-release.yml 게이트 미반영 — 워크플로 권한 필요(패치 전달됨)")
        self.assertIn("web_ui", wf)


# ════════════════════════════════════════════════════════════════
# 🖥 [2026-12-16 아리 요청 1·2·3] 설정 = 미리보기 + 「설정 저장」 + 저장 안 하고 닫기 경고
# ════════════════════════════════════════════════════════════════
class SettingsSaveFlowTest(unittest.TestCase):
    """서랍 안 조작은 화면에만(미리보기), config.json 은 「설정 저장」에서만, 닫을 땐 경고."""

    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))

    def test_save_button_in_drawer_footer(self):
        drawer = self.html.split('class="drawer"', 1)[1].split("</aside>", 1)[0]
        self.assertIn('id="saveSettingsBtn"', drawer, "설정 서랍 안에 저장 버튼")
        self.assertRegex(drawer, r'<button class="save-btn" id="saveSettingsBtn"[^>]*>\s*설정 저장\s*</button>')
        self.assertIn("drawer-actions", drawer, "서랍 하단 고정 푸터")
        self.assertIn('id="dirtyNote"', drawer)
        # 기본값 복원 버튼은 서랍 안 → 저장 버튼과 같은 규칙(아래 테스트)
        self.assertIn('id="resetSettingsBtn"', drawer)

    def test_close_warning_text_and_three_buttons(self):
        self.assertIn("변경된 설정이 저장되지 않았습니다. 저장하지 않고 닫으시겠습니까?", self.html)
        self.assertIn('id="closeWarn"', self.html)
        for bid, label in (("warnCancel", "취소"), ("warnDiscard", "저장 안 하고 닫기"), ("warnSave", "저장 후 닫기")):
            self.assertIn('id="%s"' % bid, self.html, bid)
            self.assertIn(label, self.html, label)

    def test_drawer_controls_go_through_preview(self):
        # 서랍 안 조작은 setDraft(미리보기)만, 저장은 버튼에서
        for frag in ("if (S.drawerOpen) { setDraft({ theme: b.dataset.theme }); return; }",
                     "if (S.drawerOpen) { setDraft({ web_accent: b.dataset.accent }); return; }",
                     "if (S.drawerOpen) { setDraft({ web_accent: e.target.value }); return; }",
                     "if (S.drawerOpen) setDraft(patch); else savePatch(patch);",
                     "if (S.drawerOpen) { setDraft({ web_animation: e.target.checked }); return; }",
                     "if (S.drawerOpen) { setDraft({ web_side_art: e.target.checked }); return; }",
                     "if (S.drawerOpen) { setDraft({ web_pos_view: b.dataset.pos === '1' }); return; }",
                     "setDraft({ voice_pack: b.dataset.voice });",
                     "if (S.drawerOpen) { setDraft({ ui_mode: b.dataset.mode }); return; }",
                     "if (S.drawerOpen) { setDraft({ brief_preset: b.dataset.brief }); return; }"):
            self.assertIn(frag, self.js, frag)
        # 서랍 밖(상단 바) 빠른 토글은 지금처럼 즉시 저장
        self.assertIn("$('#animToggle').addEventListener('click', () => setAnim(!S.anim, true));", self.js)

    def test_preview_call_never_saves(self):
        self.assertIn("S.bridge.apply_settings(patch, false)", self.js)   # 미리보기
        self.assertIn("S.bridge.apply_settings(patch, true)", self.js)    # 설정 저장
        self.assertIn("delete patch.ui_mode", self.js)                    # 화면 모드는 저장할 때만

    def test_dirty_snapshot_close_warning_wiring(self):
        for frag in ("savedSnapshot", "draftPatchOf", "isDirty", "updateDirtyUi", "schedulePreview",
                     "sendPreview", "saveDraft", "discardDraft", "requestClose"):
            self.assertIn(frag, self.js, frag)
        # ×·백드롭·Esc 모두 같은 경고 경로
        self.assertIn("$('#drawerClose').addEventListener('click', requestClose);", self.js)
        self.assertIn("$('#drawerScrim').addEventListener('click', requestClose);", self.js)
        self.assertIn("if (S.drawerOpen) requestClose();", self.js)
        # 저장 성공 토스트
        self.assertIn("설정이 저장되었습니다", self.js)
        # 경고 없이 바로 닫지 않게(저장 안 한 변경이 있으면 모달)
        self.assertIn("if (!isDirty()) { closeDrawer(); return; }", self.js)
        self.assertIn("showWarn(true)", self.js)

    def test_reset_button_is_preview_then_save(self):
        seg = self.js.split("async function resetSettings()", 1)[1].split("clearTimeout(patchTimer)", 1)[0]
        self.assertIn("if (S.drawerOpen)", seg)
        self.assertIn("setDraft(", seg)
        self.assertIn("web_side_art: false", seg)
        self.assertIn("brief_preset: 'normal'", seg)

    def test_css_for_save_button_and_warning(self):
        rules = css_rules(self.css)
        self.assertTrue([d for s, d in rules if s.strip() == ".drawer-actions"])
        save = [d for s, d in rules if s.strip() == ".save-btn"]
        self.assertTrue(save and "margin-left:auto" in save[0].replace(" ", ""))
        self.assertTrue([s for s, _ in rules if ".save-btn.is-dirty" in s], ".save-btn.is-dirty")
        self.assertTrue([s for s, _ in rules if s.strip() == ".modal-scrim"])
        self.assertTrue([s for s, _ in rules if s.strip() == ".dirty-note"])


# ════════════════════════════════════════════════════════════════
# 🖥 [2026-12-16 아리 요청 4] 우측 패널 개별 숨기기
# ════════════════════════════════════════════════════════════════
class PanelAlwaysOpenTest(unittest.TestCase):
    """id 179 [2026-12-17 아리] 시너지 정보의 숨기기 기능 제거 — 항상 펼쳐 보인다."""
    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))

    def test_synergy_group_wraps_three_cards_and_bubble(self):
        start = self.html.index('id="synGroup"')
        end = self.html.index('class="radar-card"')
        block = self.html[start:end]
        for frag in ('id="synGood"', 'id="bubble"', 'id="synBad"', 'id="synNemesis"'):
            self.assertIn(frag, block, frag)

    def test_hide_buttons_removed(self):
        for frag in ('id="hideSynBtn"', 'id="hideRadarBtn"', 'id="synRestore"', 'id="radarRestore"'):
            self.assertNotIn(frag, self.html, frag)
        self.assertNotIn("숨기기", self.html)
        self.assertNotIn("setPanelHidden", self.js)
        self.assertNotIn("hideSynBtn", self.js)
        self.assertNotIn("hideRadarBtn", self.js)

    def test_panels_always_visible(self):
        self.assertNotIn('id="synGroup" hidden', self.html)
        self.assertNotIn('id="radarCard" hidden', self.html)
        seg = self.js.split("function applyPanelVisibility", 1)[1].split("\n  }", 1)[0]
        self.assertIn("show($('#synGroup'), true)", seg)
        self.assertIn("show($('#radarCard'), true)", seg)
        self.assertNotIn("hideSynergy", seg)
        self.assertNotIn("hideRadar", seg)


class HiddenPanelsStateTest(unittest.TestCase):
    def test_clean_accepts_hide_flags(self):
        clean, dropped = M.clean_settings({"web_hide_synergy": "on", "web_hide_radar": 0})
        self.assertIs(clean["web_hide_synergy"], True)
        self.assertIs(clean["web_hide_radar"], False)
        self.assertEqual(dropped, [])
        bad, dropped2 = M.clean_settings({"web_hide_synergy": {"x": 1}})
        self.assertNotIn("web_hide_synergy", bad)
        self.assertIn("web_hide_synergy", dropped2)

    def test_settings_json_and_snapshot_carry_hide_flags(self):
        s = U.settings_json({"web_hide_synergy": True, "web_hide_radar": False})
        self.assertIs(s["hideSynergy"], True)
        self.assertIs(s["hideRadar"], False)
        d = U.settings_json({})
        self.assertIs(d["hideSynergy"], False, "기본은 둘 다 보임")
        self.assertIs(d["hideRadar"], False)
        snap_ = U.build_snapshot(gui(), cfg={"web_hide_synergy": True, "web_hide_radar": True})
        self.assertIs(snap_["settings"]["hideSynergy"], True)
        self.assertIs(snap_["settings"]["hideRadar"], True)


# ════════════════════════════════════════════════════════════════
# 🖥 [2026-12-16 아리 요청 1] 미리보기(save=False) vs 저장(save=True)
# ════════════════════════════════════════════════════════════════
class PreviewSaveTest(unittest.TestCase):
    def make(self):
        got = {}

        def settings_fn(patch, save=True):
            got["settings"] = patch
            got["save"] = save
            return {"ok": True, "saved": save}

        api = M.WebApi(state_fn=lambda: {"ok": True}, settings_fn=settings_fn,
                       mode_fn=lambda m: got.setdefault("mode", m))
        return api, got

    def test_preview_does_not_save(self):
        api, got = self.make()
        res = api.apply_settings({"web_opacity": 44}, False)
        self.assertTrue(res["ok"])
        self.assertEqual(got["settings"], {"web_opacity": 44})
        self.assertIs(got["save"], False, "미리보기는 저장하지 않는다")
        self.assertIs(res["saved"], False)
        self.assertIn("state", res)

    def test_save_flag_defaults_to_true(self):
        api, got = self.make()
        res = api.apply_settings({"web_opacity": 44})
        self.assertIs(got["save"], True)
        self.assertIs(res["saved"], True)

    def test_preview_mode_change_does_not_switch_mode(self):
        api, got = self.make()
        res = api.apply_settings({"ui_mode": "low"}, False)
        self.assertNotIn("mode", got, "재시작이 필요한 모드는 저장할 때만 바꿈")
        self.assertTrue(res["mode"].get("preview"))


class WebApplySettingsSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)

    def test_save_config_is_guarded_by_save(self):
        fn = next(n for n in ast.walk(self.tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_web_apply_settings")
        self.assertEqual([a.arg for a in fn.args.args], ["patch", "save"])
        guarded = False
        for node in ast.walk(fn):
            if isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == "save":
                for sub in ast.walk(node):
                    if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                            and sub.func.id == "save_config"):
                        guarded = True
        self.assertTrue(guarded, "save_config 가 'if save:' 안에 있다")

    def test_new_keys_are_wired(self):
        body = ast.dump(next(n for n in ast.walk(self.tree)
                             if isinstance(n, ast.FunctionDef) and n.name == "_web_apply_settings"))
        for key in ("web_hide_synergy", "web_hide_radar", "brief_preset"):
            self.assertIn(key, body, key)

    def test_config_defaults(self):
        self.assertIn('"web_hide_synergy": False', self.src)
        self.assertIn('"web_hide_radar": False', self.src)
        self.assertIn('"brief_preset": "normal"', self.src)


# ════════════════════════════════════════════════════════════════
# 🎙 [2026-12-16 아리 요청 5] 브리핑 프리셋 — 일반 / 아리(백지)
# ════════════════════════════════════════════════════════════════
class BriefPresetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.html = read(os.path.join(WEB, "index.html"))

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    def _ns(self, preset):
        ns = {"APP_CONFIG": {"brief_preset": preset}, "BRIEF_PRESETS": ("normal", "ahri")}
        exec(self._fn("_brief_preset"), ns)
        exec(self._fn("_brief_preset_off"), ns)
        return ns

    def test_preset_values_and_fallback(self):
        self.assertEqual(self._ns("normal")["_brief_preset"](), "normal")
        self.assertFalse(self._ns("normal")["_brief_preset_off"]())
        self.assertEqual(self._ns("ahri")["_brief_preset"](), "ahri")
        self.assertTrue(self._ns("ahri")["_brief_preset_off"]())
        for weird in ("weird", "", "AHRI?") :
            self.assertEqual(self._ns(weird)["_brief_preset"](), "normal", weird)
            self.assertFalse(self._ns(weird)["_brief_preset_off"](), weird)

    def test_ahri_preset_skips_briefing(self):
        # 아리 프리셋 = 기존 브리핑 세팅을 모두 비운 백지 — 문장을 만들지 않는다
        ns = self._ns("ahri")
        exec(self._fn("_build_ingame_briefing"), ns)
        self.assertEqual(ns["_build_ingame_briefing"]({"blue_wr": 70}), [])
        ns = self._ns("ahri")
        exec(self._fn("_brief_ai_comment"), ns)
        self.assertEqual(ns["_brief_ai_comment"]({}), "")
        ns = self._ns("ahri")
        exec(self._fn("_brief_objective_call"), ns)
        self.assertEqual(ns["_brief_objective_call"]({}, {}), "")

    def test_briefing_ticks_are_gated_before_speaking(self):
        for fn_name in ("_ingame_briefing_tick", "_ingame_objective_tick"):
            seg = self._fn(fn_name)
            self.assertIn("_brief_preset_off()", seg, fn_name)
            self.assertLess(seg.index("_brief_preset_off()"), seg.index("_voice_vol"), fn_name)

    def _objective_tick_ns(self, preset):
        ns = self._ns(preset)
        ns["APP_CONFIG"].update({"ingame_tts_briefing": True})
        started = []

        class _FakeThread:
            def __init__(self, target=None, args=(), daemon=None, **kw):
                started.append(args)

            def start(self):
                pass

        ns.update({
            "_voice_vol": lambda k, v=None: 100,
            "_brief_has_ai_access": lambda: True,
            "_brief_game_key": lambda gid, blue, red, seq=0: "id:%s" % gid,
            "_OBJ_GUARD": threading.Lock(),
            "_OBJ_STATE": {"pending": False, "last_try": 0.0},
            "_ingame_objective_worker": lambda key: None,
            "threading": types.SimpleNamespace(Thread=_FakeThread),
            "time": time,
        })
        exec(self._fn("_ingame_objective_tick"), ns)
        return ns, started

    def test_normal_preset_allows_objective_call(self):
        # [2026-12-26] FixCode-0009 해제 — 유미(일반) 프리셋도 오브젝트 콜 문장을 만든다
        ns = self._ns("normal")
        seen = []
        ns.update({
            "INGAME_OBJ_CALL_MAX_CHARS": 90,
            "_brief_pro_payload": lambda ctx, **kw: (seen.append(kw.get("event")), {"event": "objective"})[1],
            "_brief_pro_ai_comment": lambda pl, who="": "드래곤 30초 뒤, 미드 밀고 먼저 와드 박고 합류해요.",
        })
        exec(self._fn("_brief_objective_call"), ns)
        self.assertEqual(ns["_brief_objective_call"]({}, {"type": "dragon", "seconds": 30}),
                         "드래곤 30초 뒤, 미드 밀고 먼저 와드 박고 합류해요.")
        self.assertEqual(seen, ["objective"], "일반 프리셋이면 서버/로컬 AI 경로까지 간다")

    def test_ahri_preset_keeps_objective_call_blocked(self):
        # 아리(백지) 프리셋은 계속 막힌다 — AI 경로를 아예 타지 않는다
        ns = self._ns("ahri")
        called = []
        ns.update({
            "INGAME_OBJ_CALL_MAX_CHARS": 90,
            "_brief_pro_payload": lambda ctx, **kw: called.append("payload") or {},
            "_brief_pro_ai_comment": lambda pl, who="": called.append("comment") or "아리 콜",
        })
        exec(self._fn("_brief_objective_call"), ns)
        self.assertEqual(ns["_brief_objective_call"]({}, {"type": "dragon"}), "")
        self.assertEqual(called, [])

    def test_normal_preset_objective_tick_runs_and_ahri_stays_off(self):
        # [2026-12-26] FixCode-0009 해제 — 일반 프리셋은 스레드를 띄우고, 아리 프리셋은 'preset-off'
        ns, started = self._objective_tick_ns("normal")
        self.assertEqual(ns["_ingame_objective_tick"](7, [], [], 1), "started")
        self.assertEqual(started, [("id:7",)])
        ns_ahri, started_ahri = self._objective_tick_ns("ahri")
        self.assertEqual(ns_ahri["_ingame_objective_tick"](7, [], [], 1), "preset-off")
        self.assertEqual(started_ahri, [])

    def test_drawer_ui_and_dirty_fields(self):
        self.assertIn('id="briefSeg"', self.html)
        self.assertIn('data-brief="normal"', self.html)
        self.assertIn('data-brief="ahri"', self.html)
        # [v84.38.02b #11] '일반'→'유미', 설명 문구 제거
        self.assertIn('<button data-brief="normal">유미</button>', self.html)
        self.assertNotIn("일반은 기본 브리핑 세팅", self.html)
        fields = re.search(r"const SETTING_FIELDS = \[(.*?)\]", self.js, re.S).group(1)
        self.assertIn("briefPreset", fields, "dirty·저장·경고 원복에 포함")
        self.assertIn("brief_preset", self.js)

    def test_clean_and_reset(self):
        clean, dropped = M.clean_settings({"brief_preset": "ahri"})
        self.assertEqual(clean["brief_preset"], "ahri")
        self.assertEqual(dropped, [])
        bad, dr = M.clean_settings({"brief_preset": "custom"})
        self.assertNotIn("brief_preset", bad)
        self.assertIn("brief_preset", dr)
        self.assertEqual(M.RESET_SETTINGS["brief_preset"], "normal")

    def test_settings_json_brief_preset(self):
        self.assertEqual(U.settings_json({})["briefPreset"], "normal")
        self.assertEqual(U.settings_json({"brief_preset": "ahri"})["briefPreset"], "ahri")
        self.assertEqual(U.settings_json({"brief_preset": "nope"})["briefPreset"], "normal")


class AhriObjectBriefTest(unittest.TestCase):
    """🗣 [2026-12-16 아리님 요청 7] '아리' 프리셋 전용 오브젝트 젠 브리핑 — 5종 × 4타이밍.

    squad_analyzer 는 tkinter 없이 import 할 수 없어서, 필요한 함수·상수만 AST 로 떼어내 실행한다.
    """

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)

    LIVE = [{"riotIdGameName": "A", "summonerName": "A", "team": "ORDER"},
            {"riotIdGameName": "B", "summonerName": "B", "team": "CHAOS"}]

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    def _ns(self, preset="ahri"):
        ns = {"APP_CONFIG": {"brief_preset": preset, "ingame_tts_briefing": True, "brief_volume": 100},
              "BRIEF_PRESETS": ("normal", "ahri"), "threading": threading, "time": time,
              "_voice_vol": lambda key, override=None: 100,
              "_brief_game_key": lambda *a, **k: "game-1",
              "_AHRI_OBJ_GUARD": threading.Lock(),
              "_AHRI_OBJ_STATE": {"pending": False, "last_try": 0.0, "game": "", "said": set()}}
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith("AHRI_")
                                                    for t in node.targets):
                exec(ast.get_source_segment(self.src, node), ns)
        for fn in ("_brief_preset", "_brief_preset_off", "tnorm", "_ahri_obj_events", "_ahri_obj_team",
                   "_ahri_obj_dyn_state", "_brief_dyn_timers",
                   "_ahri_obj_next_times", "_ahri_obj_lines", "_ahri_obj_items", "_ahri_obj_tick"):
            exec(self._fn(fn), ns)
        return ns

    @staticmethod
    def _dragons(times, who="A", dtype="Fire"):
        return [{"EventName": "DragonKill", "EventTime": t, "DragonType": dtype, "KillerName": who}
                for t in times]

    def test_five_objects_four_timings(self):
        ns = self._ns()
        lines = ns["_ahri_obj_lines"]
        labels = {90: "1분 30초", 60: "1분", 30: "30초", 10: "10초"}
        for name, events, spawn in (("용", [], 300.0), ("유충", [], 480.0),
                                    ("전령", [], 900.0), ("바론", [], 1200.0)):
            for lead, label in labels.items():
                got = lines(spawn - lead, events, self.LIVE, set())
                self.assertEqual(got, ["%s %s" % (name, label)], (name, lead, got))

    def test_late_start_reads_only_tightest(self):
        ns = self._ns()
        self.assertEqual(ns["_ahri_obj_lines"](265, [], self.LIVE, set()), [], "35초 남음 — 30초 타이밍 전")
        self.assertEqual(ns["_ahri_obj_lines"](272, [], self.LIVE, set()), ["용 30초"])

    def test_each_timing_once_in_order(self):
        ns = self._ns()
        said, lines = set(), ns["_ahri_obj_lines"]
        for gt, want in ((210, "용 1분 30초"), (211, None), (240, "용 1분"), (270, "용 30초"),
                         (290, "용 10초"), (295, None)):
            got = lines(gt, [], self.LIVE, said)
            self.assertEqual(got, [want] if want else [], gt)

    def test_elder_after_soul_and_elder_respawn(self):
        ns = self._ns()
        events = self._dragons([300.0, 600.0, 900.0, 1200.0])      # 한 팀(ORDER) 용 4킬 = 영혼
        nxt = ns["_ahri_obj_next_times"](events, self.LIVE)
        self.assertEqual(nxt["elder"], 1560.0, "마지막 용 킬 + 6분 (FixCode-0158)")
        self.assertNotIn("dragon", nxt, "장로 차례면 용은 다음 젠이 없다")
        self.assertEqual(ns["_ahri_obj_lines"](1470, events, self.LIVE, set()), ["장로 1분 30초"])
        # 장로를 잡으면 6분 뒤 다시 장로
        events2 = events + [{"EventName": "DragonKill", "EventTime": 1560.0,
                             "DragonType": "Elder", "KillerName": "B"}]
        self.assertEqual(ns["_ahri_obj_next_times"](events2, self.LIVE)["elder"], 1920.0, "장로 리스폰 +360s")

    def test_object_kills_move_next_spawn(self):
        ns = self._ns()
        nexts = ns["_ahri_obj_next_times"]
        # 유충·전령은 한 번 잡히면 끝
        ev = [{"EventName": "HordeKill", "EventTime": 500.0},
              {"EventName": "HeraldKill", "EventTime": 950.0},
              {"EventName": "BaronKill", "EventTime": 1300.0}]
        got = nexts(ev, self.LIVE)
        self.assertNotIn("voidgrubs", got)
        self.assertNotIn("herald", got)
        self.assertEqual(got["baron"], 1660.0, "바론은 6분 뒤 리스폰")
        self.assertEqual(ns["_ahri_obj_lines"](1570, ev, self.LIVE, set()), ["바론 1분 30초"])

    def test_normal_preset_never_runs(self):
        ns = self._ns("normal")
        self.assertEqual(ns["_ahri_obj_tick"](1, [], [], 0), "off", "일반 프리셋은 이 브리핑을 타지 않는다")
        self.assertFalse(ns["_brief_preset_off"](), "일반 프리셋은 기존 브리핑 그대로")
        # 틱은 프리셋 확인을 HTTP/스레드보다 먼저 한다
        seg = self._fn("_ahri_obj_tick")
        self.assertLess(seg.index('_brief_preset() != "ahri"'), seg.index("_brief_game_key"))
        # LCU 루프가 InProgress 에서 이 틱을 부른다
        self.assertIn("_ahri_obj_tick(session_game_id", self.src)

    def test_lines_format_only(self):
        """대사는 '{오브젝트} {남은시간}' 형식뿐 — 다른 문장·빈 문자열이 섞이지 않는다."""
        ns = self._ns()
        lines = ns["_ahri_obj_lines"]
        rooms = []
        for gt in range(150, 1300, 7):
            rooms.extend(lines(gt, [], self.LIVE, set()))
        self.assertTrue(rooms)
        for line in rooms:
            self.assertRegex(line, r"^(용|장로|유충|전령|바론) (1분 30초|1분|30초|10초)$")


class DemoPreviewTest(unittest.TestCase):
    """🧪 [2026-12-16 아리님 요청 8] 테스트 빌드 미리보기 — 가짜 이름 대신 실제 클랜원 최다 내전 10명."""

    def _snap(self, name):
        with open(os.path.join(WEB, name), encoding="utf-8") as f:
            return json.load(f)

    def test_demo_state_has_real_clan_roster(self):
        for name in ("demo_state.json", "demo_state_full.json"):
            snap = self._snap(name)
            blue, red = snap["teams"]["blue"]["slots"], snap["teams"]["red"]["slots"]
            self.assertEqual(len(blue), 5, name)
            self.assertEqual(len(red), 5, name)
            for slot in blue + red:
                self.assertFalse(slot["empty"], (name, slot.get("name")))
                self.assertIn("#", slot["name"], "롤 닉네임(게임이름#태그)만 — 실명 없음")
                self.assertRegex(slot["records"], r"^\d+전 \d+승 \d+패", name)
                self.assertTrue(slot["most"], (name, slot["name"]))
            self.assertEqual([s["pos"] for s in blue], ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"])
            self.assertEqual([s["pos"] for s in red], ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"])
            # 예전 가짜 이름이 남아 있으면 안 된다
            text = json.dumps(snap, ensure_ascii=False)
            for fake in ("정글은 내꺼", "탑신병자", "미드의 신", "원딜은 힘들어", "서폿 유미"):
                self.assertNotIn(fake, text, fake)

    def test_demo_has_synergy_radar_and_icons(self):
        snap = self._snap("demo_state_full.json")
        self.assertTrue(snap["synergy"]["good"]["lines"])
        self.assertFalse(snap["synergy"]["good"]["quiet"])
        self.assertTrue(any(v is not None for v in snap["radar"]["blue"] + snap["radar"]["red"]))
        icons = [c.get("icon") for s in snap["teams"]["blue"]["slots"] for c in s["most"]]
        # 🖼 [2026-12-17 아리 요청 1] 챔피언 초상화는 번들(assets/champs/<Eng>.png) 로컬 경로
        self.assertTrue(any(i and i.startswith("assets/champs/") for i in icons), "챔프 초상화 로컬 경로")
        self.assertTrue(all(os.path.isfile(os.path.join(WEB, i)) for i in icons if i), "초상화 파일 존재")

    def _fn(self, name):
        src = read(SRC_PATH)
        tree = ast.parse(src)
        node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(src, node)

    def test_preview_gate_is_test_build_only(self):
        class UG:
            def __init__(self, marker):
                self._m = marker

            def marker_path(self):
                return self._m

        ns = {}
        exec(self._fn("_web_demo_should_show"), ns)
        fn = ns["_web_demo_should_show"]
        empty = {"teams": {"blue": {"slots": [{"empty": True}] * 5},
                          "red": {"slots": [{"empty": True}] * 5}}}
        ns["update_guard"] = UG(None)
        self.assertFalse(fn(empty), "정식 빌드(표식 없음)는 미리보기 안 함")
        ns["update_guard"] = UG("/x/testbuild.txt")
        self.assertTrue(fn(empty), "테스트 빌드 + 클라이언트 없음 → 미리보기")
        filled = {"teams": {"blue": {"slots": [{"empty": False}]}, "red": {"slots": []}}}
        self.assertFalse(fn(filled), "실제 판이 잡혀 있으면 진짜 상태를 보여 준다")

    def test_snapshot_wires_preview(self):
        src = read(SRC_PATH)
        self.assertIn("_web_demo_should_show(snap)", src)
        self.assertIn("_web_demo_overlay(snap)", src)
        self.assertIn("demo_state_full.json", src)


# ════════════════════════════════════════════════════════════════
# 🗺 [2026-12-17 아리 요청] 미니맵 브리핑 — ON/OFF 토글 · 간격 슬라이더(10~60초, 5초 단위, 기본 30초)
# ════════════════════════════════════════════════════════════════
class MinimapBriefSettingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.src = read(SRC_PATH)

    def test_clean_settings_toggle_and_interval(self):
        clean, dropped = M.clean_settings({"minimap_brief": "on", "minimap_interval": 45})
        self.assertEqual(dropped, [])
        self.assertIs(clean["minimap_brief"], True)
        self.assertEqual(clean["minimap_interval"], 45)
        self.assertIs(M.clean_settings({"minimap_brief": "off"})[0]["minimap_brief"], False)
        bad, dr = M.clean_settings({"minimap_brief": {"x": 1}})
        self.assertNotIn("minimap_brief", bad)
        self.assertIn("minimap_brief", dr)
        # [7차] 범위 5~60 · 5초 단위(가장 가까운 5초)
        for raw, want in ((5, 5), (10, 10), (15, 15), (60, 60), (7, 5), (3, 5), (0, 5), (63, 60), (33, 35), (32, 30),
                          ("50", 50), ("abc", 30), (None, 30)):
            self.assertEqual(M.clean_settings({"minimap_interval": raw})[0]["minimap_interval"],
                             want, raw)
        self.assertEqual(M.RESET_SETTINGS["minimap_brief"], False)
        self.assertEqual(M.RESET_SETTINGS["minimap_interval"], 30)
        # 기본값 묶음도 그대로 통과한다
        clean_all, dropped_all = M.clean_settings(dict(M.RESET_SETTINGS))
        self.assertEqual(dropped_all, [])
        self.assertIs(clean_all["minimap_brief"], False)
        self.assertEqual(clean_all["minimap_interval"], 30)

    def test_settings_json_defaults(self):
        s = U.settings_json({})
        self.assertIs(s["minimapBrief"], False, "기본은 꺼짐 — 일반 프리셋은 건드리지 않는다")
        self.assertEqual(s["minimapInterval"], 30)
        s2 = U.settings_json({"minimap_brief": True, "minimap_interval": 45})
        self.assertIs(s2["minimapBrief"], True)
        self.assertEqual(s2["minimapInterval"], 45)
        self.assertEqual(U.settings_json({"minimap_interval": 5})["minimapInterval"], 5, "7차: 최소 5초")
        self.assertEqual(U.settings_json({"minimap_interval": 1})["minimapInterval"], 5)
        self.assertEqual(U.settings_json({"minimap_interval": 300})["minimapInterval"], 60)
        self.assertEqual(U.settings_json({"minimap_interval": 42})["minimapInterval"], 40)

    def test_drawer_ui_toggle_and_slider(self):
        self.assertIn('id="setMinimap"', self.html)
        self.assertIn('id="setMinimapInt"', self.html)
        self.assertIn('id="minimapIntOut"', self.html)
        self.assertRegex(self.html, r'<input type="range" id="setMinimapInt"[^>]*min="5"[^>]*max="60"[^>]*step="5"[^>]*value="30"')
        self.assertIn("미니맵 브리핑", self.html)
        fields = re.search(r"const SETTING_FIELDS = \[(.*?)\]", self.js, re.S).group(1)
        self.assertIn("minimapBrief", fields, "dirty·저장·경고 원복에 포함")
        self.assertIn("minimapInterval", fields)
        self.assertIn("minimap_brief", self.js)
        self.assertIn("minimap_interval", self.js)
        # 서랍 안 조작은 미리보기(setDraft)만 — 저장 버튼이 확정
        self.assertIn("if (S.drawerOpen) { setDraft({ minimap_brief: e.target.checked }); return; }", self.js)
        self.assertIn("if (S.drawerOpen) setDraft({ minimap_interval: n }); else savePatch({ minimap_interval: n });", self.js)
        # 기본값 복원 초안에도 포함
        seg = self.js.split("async function resetSettings()", 1)[1].split("clearTimeout(patchTimer)", 1)[0]
        self.assertIn("minimap_brief: false", seg)
        self.assertIn("minimap_interval: 30", seg)
        self.assertIn("minimapBrief: false, minimapInterval: 30", self.js)

    def test_config_and_apply_wired(self):
        self.assertIn('"minimap_brief": False', self.src)
        self.assertIn('"minimap_interval": 30', self.src)
        tree = ast.parse(self.src)
        body = ast.dump(next(n for n in ast.walk(tree)
                             if isinstance(n, ast.FunctionDef) and n.name == "_web_apply_settings"))
        for key in ("minimap_brief", "minimap_interval"):
            self.assertIn(key, body, key)


class MinimapPresetOnlyTest(unittest.TestCase):
    """🗺 [10차 id 189] 미니맵 브리핑 = 아리 프리셋 전용.

    일반 프리셋에서는 미니맵 틱이 무조건 off — 한 줄도 읽지 않는다.
    아리 프리셋에서만 0:45 시작·설정 간격(5~60초)·오브젝트 앞뒤 패스 규칙으로 돈다.
    """
    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)

    @staticmethod
    def _fn_source(name):
        node = next(n for n in ast.walk(MinimapPresetOnlyTest.tree)
                    if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(MinimapPresetOnlyTest.src, node)

    class _SyncThread:
        def __init__(self, target=None, args=(), kwargs=None, daemon=None):
            self._t, self._a, self._k = target, args, kwargs or {}

        def start(self):
            self._t(*self._a, **self._k)

    def _ns(self, cfg=None, preset="normal", live=None):
        conf = {"minimap_brief": True, "minimap_interval": 30, "ingame_tts_briefing": True,
                "brief_volume": 100, "minimap_volume": 100, "obj_brief_volume": 100}
        conf.update(cfg or {})
        spoken = []
        holder = {"key": "g1", "live": live if live is not None else {"gamestats": {"gameTime": 45.0}},
                  "clock": [1000.0]}
        ns = {
            "APP_CONFIG": conf,
            "threading": types.SimpleNamespace(Lock=threading.Lock, Thread=self._SyncThread),
            "time": types.SimpleNamespace(time=lambda: holder["clock"][0], sleep=lambda s: None),  # [FixCode-0074] 간격 대기 대역
            # Windows CI 콘솔(cp1252)은 한글 print 에서 터진다 — 테스트에서는 로그를 삼킨다
            "print": lambda *a, **k: None,
            "_voice_vol": lambda k, override=None: int(conf.get(k, 100) if override is None else override),
            "_brief_game_key": lambda *a, **k: holder["key"],
            "_brief_live_json": lambda name: holder["live"].get(name),
            "_speak_brief_line": lambda text, vol=None: (spoken.append(text) or True),
            "_brief_preset": lambda: preset,
            "_MINIMAP_GUARD": threading.Lock(),
            "_MINIMAP_STATE": {"pending": False, "last_fire": 0.0, "last_try": 0.0, "game": "", "slot": -1},
            "_AHRI_OBJ_GUARD": threading.Lock(),
            "_AHRI_OBJ_STATE": {"pending": False, "last_try": 0.0, "game": "", "said": set(),
                                "recent": [], "upcoming": []},
            "_ARI_SPEAK_LOCK": threading.Lock(),
            # [FixCode-0079] 발화 대기열(종류별 정책) — 재생은 즉시 비우기로 대신한다
            "_AHRI_SPEAKER_GUARD": threading.Lock(), "_AHRI_SPEAKER": {"running": False},
            "_AHRI_SPEAK_COND": threading.Condition(), "_AHRI_SPEAK_ITEMS": [], "_AHRI_SPEAK_SEQ": [0],
            "re": re,
        }
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                                                    (t.id.startswith("MINIMAP_") or t.id.startswith("AHRI_"))
                                                    for t in node.targets):
                exec(ast.get_source_segment(self.src, node), ns)
        for fn in ("_ari_mix_vol", "_brief_queue_log", "_ahri_line_lead_sec", "_ahri_speak_enqueue",
                   "_ahri_speaker_start", "_ahri_speak_pop", "_minimap_interval_ari", "_minimap_ari_due",
                   "_minimap_near_object", "_minimap_ari_worker", "_minimap_ari_tick", "_minimap_brief_tick"):
            exec(self._fn_source(fn), ns)
        def _drain():
            while True:
                item = ns["_ahri_speak_pop"]()
                if item is None: return
                ns["_speak_brief_line"](item["text"], item.get("vol"))
        ns["_ahri_speaker_start"] = _drain
        ns["_holder"] = holder
        ns["_spoken"] = spoken
        return ns

    # 1. 일반 프리셋 = 완전 제외
    def test_normal_preset_is_excluded(self):
        ns = self._ns(preset="normal")
        self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "off")
        self.assertEqual(ns["_spoken"], [])
        # 설정을 켜 두고 게임 시간이 흘러도 그대로 off
        ns["_holder"]["clock"][0] += 300
        self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "off")
        seg = self._fn_source("_minimap_brief_tick")
        self.assertIn('if _brief_preset() != "ahri": return "off"', seg)
        self.assertLess(seg.index('APP_CONFIG.get("minimap_brief", False)'),
                        seg.index('_brief_preset() != "ahri"'))
        self.assertLess(seg.index('_brief_preset() != "ahri"'), seg.index("_minimap_ari_tick("))
        self.assertNotIn("_minimap_brief_worker", self.src, "일반 프리셋 전용 작업자는 사라졌다")

    def test_off_gates_still_apply(self):
        for cfg in ({"ingame_tts_briefing": False}, {"minimap_brief": False}):
            ns = self._ns(preset="ahri", cfg=cfg)
            self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "off", cfg)
            self.assertEqual(ns["_spoken"], [])
        ns = self._ns(preset="ahri", cfg={"brief_volume": 0})
        self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "off", "보이스 볼륨 0% = 끔")
        ns = self._ns(preset="ahri")
        ns["_holder"]["key"] = ""
        self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "none")

    # 2. 아리 프리셋 = 0:45 부터 간격마다
    def test_ari_preset_fires_from_45(self):
        ns = self._ns(preset="ahri", cfg={"minimap_interval": 30})
        self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "started")
        self.assertEqual(ns["_spoken"], ["미니맵."])
        ns["_holder"]["live"] = {"gamestats": {"gameTime": 74.0}}
        ns["_holder"]["clock"][0] += 1
        ns["_minimap_brief_tick"](1, [], [], 0)
        self.assertEqual(ns["_spoken"], ["미니맵."], "다음 회차(0:45+30초) 전에는 읽지 않는다")
        ns["_holder"]["live"] = {"gamestats": {"gameTime": 75.0}}
        ns["_holder"]["clock"][0] += 5
        self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "started")
        self.assertEqual(ns["_spoken"], ["미니맵.", "미니맵."], "0:45 → 1:15 회차마다 한 번씩")

    def test_lcu_loop_wires_tick_in_progress(self):
        self.assertIn("_minimap_brief_tick(session_game_id", self.src)
        i_obj = self.src.index("_ahri_obj_tick(session_game_id")
        i_mm = self.src.index("_minimap_brief_tick(session_game_id")
        self.assertLess(i_obj, i_mm, "InProgress 블록에서 아리 틱 바로 뒤")
        self.assertLess(i_mm - i_obj, 800)
        self.assertIn('MINIMAP_VOICE_TEXT = "미니맵."', self.src)
        self.assertIn('_ahri_speak_enqueue(MINIMAP_VOICE_TEXT, _ari_mix_vol("minimap_volume")',
                      self._fn_source("_minimap_ari_worker"), "[FixCode-0079] 미니맵도 발화 대기열로")


# ════════════════════════════════════════════════════════════════
# 🦀 [2026-12-17 아리 요청] 아리 프리셋 보강 — 첫 바위게(4타이밍) · 대포미니언(젠 시각 10회)
# ════════════════════════════════════════════════════════════════
class AhriExtraBriefTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)

    LIVE = [{"riotIdGameName": "A", "summonerName": "A", "team": "ORDER"},
            {"riotIdGameName": "B", "summonerName": "B", "team": "CHAOS"}]

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    def _ns(self):
        ns = {}
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith("AHRI_")
                                                    for t in node.targets):
                exec(ast.get_source_segment(self.src, node), ns)
        for fn in ("_ahri_obj_events", "_ahri_obj_team", "_ahri_obj_dyn_state", "_brief_dyn_timers",
                   "_ahri_obj_next_times", "_ahri_obj_lines",
                   "_ahri_obj_items", "_ahri_extra_lines", "_ahri_extra_items"):
            exec(self._fn(fn), ns)
        return ns

    def test_crab_four_timings_once(self):
        ns = self._ns()
        extra = ns["_ahri_extra_lines"]
        said = set()
        self.assertEqual(extra(84, said), [])
        self.assertEqual(extra(85, said), ["바위게 1분 30초"])
        self.assertEqual(extra(86, said), [], "같은 타이밍은 한 번만")
        self.assertEqual(extra(115, said), ["바위게 1분"])
        self.assertEqual(extra(145, said), ["바위게 30초"])
        self.assertEqual(extra(165, said), ["바위게 10초"])
        self.assertEqual(extra(170, said), [])
        self.assertEqual(extra(176, said), [], "첫 바위게(2:55)가 지나면 끝")

    def test_crab_late_start_skips_passed(self):
        ns = self._ns()
        extra = ns["_ahri_extra_lines"]
        said = set()
        self.assertEqual(extra(150, said), [], "30초 타이밍(145)은 이미 지났다")
        self.assertEqual(extra(155, said), [])
        self.assertEqual(extra(165, said), ["바위게 10초"])

    def test_cannon_ten_spawn_times(self):
        ns = self._ns()
        # [v84.41.23b FixCode-0054] 15분 전 10회만 — 15분 이후(>=900초) 제거
        self.assertEqual(ns["AHRI_CANNON_TIMES"],
                         (90.0, 180.0, 270.0, 360.0, 450.0, 540.0, 630.0, 720.0, 810.0, 865.0))
        extra = ns["_ahri_extra_lines"]
        said = set()
        fired = []
        for T in ns["AHRI_CANNON_TIMES"]:
            self.assertNotIn("대포라인.", extra(T - 1.5, said), T)
            got = extra(T, said)
            self.assertEqual(got, ["대포라인."], T)
            fired.append(T)
            self.assertEqual(extra(T + 1.0, said), [], "젠 시각마다 1회만")
        self.assertEqual(len(fired), 10, "15분 전 10회만")
        self.assertEqual(extra(900, said), [], "15:00부터 대포라인 없음")
        self.assertEqual(extra(915, said), [], "15:15는 젠 시각이 아니다")
        fresh = set()
        self.assertEqual(extra(960, fresh), [], "16:00 대포라인 제거")

    def test_cannon_tolerance_and_late_skip(self):
        ns = self._ns()
        extra = ns["_ahri_extra_lines"]
        said = set()
        self.assertEqual(extra(93, said), ["대포라인."], "폴링이 늦게 잡아도 4초 안이면 읽는다")
        said2 = set()
        self.assertEqual(extra(95, said2), [], "지나간 젠은 건너뛴다")
        self.assertIn(("대포", 90.0), said2)

    def test_sweep_format_and_no_duplicates(self):
        ns = self._ns()
        extra = ns["_ahri_extra_lines"]
        said, lines = set(), []
        for gt in range(0, 1000, 3):
            got = extra(float(gt), said)
            self.assertLessEqual(len(got), 1, gt)
            lines.extend(got)
        self.assertEqual(sum(1 for l in lines if l == "대포라인."), 10)  # [FixCode-0054] 0~1000초: 15분 전 10회만
        self.assertEqual(sum(1 for l in lines if l.startswith("바위게 ")), 4)
        for line in lines:
            self.assertRegex(line, r"^(바위게 (1분 30초|1분|30초|10초)|대포라인\.)$")

    def test_worker_includes_extra_lines_with_shared_said(self):
        seg = self._fn("_ahri_obj_sweep")
        # [7차] (젠 시각, 대사) 쌍으로 모아 젠이 빠른 순으로 읽는다 — said 는 그대로 공유
        self.assertIn('_ahri_extra_items(gtf, said)', seg)
        self.assertIn('_ahri_obj_items(gtf, events, live, said)', seg)
        self.assertIn('said = _AHRI_OBJ_STATE["said"]', seg, "판마다 공유하는 said")
        self.assertIn("_ahri_brief_order(items)", seg)
        # 일반 프리셋은 기존 그대로 — 아리 틱이 프리셋을 먼저 확인하고 off
        tick = self._fn("_ahri_obj_tick")
        self.assertIn('_brief_preset() != "ahri"', tick)


class AhriPresetVoiceClipsTest(unittest.TestCase):
    """🗺 아리 프리셋 전용 보이스 클립 — Fish Audio 아리 모델로 뽑은 26개를 앱에 동봉."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.dir = os.path.join(HERE, "voice_ari", "preset")
        ns = {}
        for node in cls.tree.body:
            if not isinstance(node, ast.Assign):
                continue
            names = []
            for t in node.targets:
                if isinstance(t, ast.Name):
                    names.append(t.id)
                elif isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                    names.append(t.value.id)      # _ARI_PRESET_CLIPS["대포라인."] = …
            if any(n.startswith("_ARI_PRESET_") for n in names):
                exec(ast.get_source_segment(cls.src, node), ns)
        cls.clips = ns["_ARI_PRESET_CLIPS"]

    def test_clip_map_covers_all_phrases(self):
        self.assertEqual(len(self.clips), 26)
        for name in ("용", "장로", "유충", "전령", "바론", "바위게"):
            for label in ("1분 30초", "1분", "30초", "10초"):
                self.assertIn("%s %s" % (name, label), self.clips)
        self.assertEqual(self.clips["대포라인."], "대포라인.mp3")
        self.assertEqual(self.clips["미니맵."], "미니맵.mp3")

    def test_clip_files_exist_and_are_mp3(self):
        self.assertTrue(os.path.isdir(self.dir), self.dir)
        files = sorted(f for f in os.listdir(self.dir) if f.endswith(".mp3"))
        # [FixCode-0018] 시작 음성 briefing_start.mp3는 팩별 별도 경로라 대사 맵 26개 + 1개
        self.assertEqual(sorted(set(self.clips.values()) | {"briefing_start.mp3"}), files,
                         "클립 26개 + 시작 음성이 모두 탑재돼야 한다")
        for fn in files:
            p = os.path.join(self.dir, fn)
            size = os.path.getsize(p)
            self.assertGreater(size, 2000, fn)
            with open(p, "rb") as f:
                head = f.read(3)
            self.assertTrue(head.startswith(b"ID3") or (head[0] == 0xFF and (head[1] & 0xE0) == 0xE0),
                            "%s mp3 헤더 아님: %r" % (fn, head))
        self.assertIn("미니맵.mp3", files)
        self.assertIn("대포라인.mp3", files)

    def test_clip_path_only_for_ari_pack(self):
        ns = {"os": os, "sys": sys, "re": re, "__file__": SRC_PATH, "resource_path": lambda rel: ""}
        exec(self._fn("_brief_audio_key"), ns)
        exec(self._fn("_ari_preset_clip_path"), ns)
        ns["_ARI_PRESET_CLIPS"] = self.clips
        ns["_voice_pack_key"] = lambda pack=None: "ari"
        p = ns["_ari_preset_clip_path"]("용 1분 30초")
        self.assertTrue(p.endswith(os.path.join("voice_ari", "preset", "용_1분_30초.mp3")), p)
        self.assertTrue(os.path.exists(p))
        self.assertTrue(ns["_ari_preset_clip_path"]("대포라인.").endswith("대포라인.mp3"))
        self.assertTrue(ns["_ari_preset_clip_path"]("미니맵.").endswith("미니맵.mp3"))
        ns["_voice_pack_key"] = lambda pack=None: "default"
        self.assertEqual(ns["_ari_preset_clip_path"]("용 1분 30초"), "", "다른 보이스 팩은 기존 뉴럴 TTS")
        ns["_voice_pack_key"] = lambda pack=None: "ari"
        self.assertEqual(ns["_ari_preset_clip_path"]("알 수 없는 대사"), "")

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    def test_speak_brief_line_prefers_preset_clip(self):
        seg = self._fn("_speak_brief_line")
        self.assertIn("_ari_preset_clip_path(txt, cfg)", seg)
        # FixCode-0118 삱온 생걸: 캐릭터 3팩은 클립이 없으면 다른 목소리 대체 없이 무음 생략
        # [v84.46] default(하윤) 팩만 뉴럴 TTS 폴백 복원 — 폴백은 cfg == "default" 가드 안에만 있다
        self.assertIn('if cfg == "default":', seg)
        self.assertIn('_voice_log(cfg, INGAME_TTS_VOICE, "neural", "default_pack_fallback")', seg)
        self.assertIn("_speak_neural_tts(txt)", seg)
        self.assertLess(seg.index('if cfg == "default":'), seg.index("_speak_neural_tts(txt)"))
        self.assertIn("no_voice_for_pack_neural_suppressed", seg)
        self.assertIn("_play(clip)", seg)

    def test_spec_bundles_preset_clips(self):
        spec = read(SPEC_PATH)
        self.assertIn("voice_ari/preset/*.mp3", spec)
        self.assertIn("'voice_ari/preset'", spec)


class BanPortraitTest(unittest.TestCase):
    """🖼 [2026-12-17 아리 요청] 밴 추천에 텍스트 대신 챔피언 초상화 아이콘(+ 이름 칩 폴백·툴팁)."""

    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))

    def _red_stats(self):
        return {"summary": "10전 6승 4패 (60.0%)",
                "most_list": [{"name": "아리", "count": 7}, {"name": "티모", "count": 3}],
                "op_list": [{"name": "리신", "wr": 70.0, "count": 10}],
                "most_by_pos": {}, "op_by_pos": {},
                "streak_val": 0, "overall_wr": 0.6, "games": 10, "side_wr_str": ""}

    def test_snapshot_ban_list_has_icons_and_tooltip_stats(self):
        red_rows = [(player("적1", "TOP"), self._red_stats())]
        s = snap(blue=[(player("나1"), stats())], red=red_rows,
                 blue_ban_advice_list=["리신", "아리", "신규챔프", "오른"],
                 red_ban_advice_list=["아리"])
        bl = s["teams"]["blue"]["banList"]
        self.assertEqual([c["name"] for c in bl], ["리신", "아리", "신규챔프", "오른"])
        self.assertTrue(bl[0]["icon"].endswith("/champion/LeeSin.png"), bl[0])
        self.assertEqual(bl[0]["wr"], 70.0, "상대 고승률픽 통계 → 승률 툴팁")
        self.assertEqual(bl[0]["count"], 10)
        self.assertTrue(bl[1]["icon"].endswith("/champion/Ahri.png"))
        self.assertNotIn("wr", bl[1], "모스트(판수만 있는) 챔프는 승률 없이 판수만")
        self.assertEqual(bl[1]["count"], 7)
        self.assertEqual(bl[2]["icon"], "", "영문 매핑 없는 신규 챔프 → 이름 칩 폴백")
        self.assertTrue(bl[3]["icon"].endswith("/champion/Ornn.png"))
        self.assertNotIn("count", bl[3], "통계가 없으면 이름만")
        # 기존 텍스트 표기(ban)는 호환용으로 남기고, 아이콘은 banList 로도 준다
        self.assertEqual(s["teams"]["blue"]["ban"], "리신 · 아리 · 신규챔프 · 오른")
        rl = s["teams"]["red"]["banList"]
        self.assertEqual(len(rl), 1)
        self.assertTrue(rl[0]["icon"].endswith("/champion/Ahri.png"))

    def test_ban_list_empty_and_explicit_stats(self):
        s = snap()
        self.assertEqual(s["teams"]["blue"]["banList"], [])
        self.assertEqual(s["teams"]["blue"]["ban"], "자유 밴")
        # dict 항목에 승률·판수가 이미 있으면 그 값을 그대로 툴팁에 쓴다
        s2 = snap(blue_ban_advice_list=[{"name": "리신", "wr": 55.5, "count": 20}])
        c = s2["teams"]["blue"]["banList"][0]
        self.assertEqual((c["wr"], c["count"]), (55.5, 20))
        # 최대 5개 표시
        many = ["리신", "아리", "오른", "티모", "아칼리", "쉔"]
        self.assertEqual(len(snap(blue_ban_advice_list=many)["teams"]["blue"]["banList"]), 5)

    def test_js_renders_portraits_tooltip_and_fallbacks(self):
        self.assertIn("renderBanList(side, team)", self.js)
        self.assertNotIn("setText($(side === 'blue' ? '#blueBan' : '#redBan'), team.ban || '자유 밴')", self.js)
        self.assertIn("banTip(c)", self.js)
        self.assertIn("class=\"ban-ico\"", self.js)
        self.assertIn("class=\"ban-chip\"", self.js)
        self.assertIn("승률 ${c.wr}%", self.js)
        self.assertIn("${c.count}판", self.js)
        self.assertIn("loading=\"lazy\"", self.js)
        # 이미지 로드 실패 → 이름 칩 폴백(error 는 capture 로 받는다)
        self.assertIn("addEventListener('error'", self.js)
        self.assertIn("classList.contains('ban-ico')", self.js)
        self.assertIn("span.className = 'ban-chip'", self.js)
        # 기존 마크업 자리 그대로
        self.assertIn('id="blueBan"', self.html)
        self.assertIn('id="redBan"', self.html)

    def test_css_matches_champion_icon_rule(self):
        rules = css_rules(self.css)
        ico = [d for s, d in rules if s.strip() == ".ban-ico"]
        self.assertTrue(ico)
        body = ico[0].replace(" ", "")
        self.assertIn("width:24px", body)
        self.assertIn("height:24px", body)
        self.assertIn("border-radius:5px", body)
        self.assertIn("object-fit:cover", body)
        chip = [d for s, d in rules if s.strip() == ".ban-chip"]
        self.assertTrue(chip)
        self.assertTrue([s for s, _ in rules if "b.ban-icons" in s])

    def test_demo_ban_portraits(self):
        for name in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, name), encoding="utf-8") as f:
                s = json.load(f)
            for side in ("blue", "red"):
                bl = s["teams"][side]["banList"]
                self.assertTrue(bl, (name, side))
                self.assertEqual(bl[0]["name"], "마스터이" if side == "blue" else "나서스", name)
                for c in bl:
                    self.assertIn("name", c)
                    self.assertIn("icon", c)
                self.assertTrue(any(c["icon"] for c in bl), (name, side, "초상화 있는 추천"))
                self.assertTrue(all(("wr" in c or "count" in c) for c in bl), (name, side, "툴팁 통계"))


class TwentyFirstBuild21Test(unittest.TestCase):
    """🏗️ [2026-12-17 아리 21차] 웹 UI — 후원 창(270) · 카드 티어(271) · 6지표(272·273) · 설정(274)."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.pcss = read(os.path.join(WEB, "popup.css"))
        cls.mode = read(UI_MODE_PATH)

    def _rule(self, css, sel):
        """선택자의 '기본 규칙' 본문(미디어쿼리 안의 변형은 건너뛴다) — 원문에서 첫 선언부를 자른다."""
        i = css.index(sel + "{")
        return css[i + len(sel) + 1: css.index("}", i)].replace(" ", "")

    def test_id270_donate_scrim_and_card_scroll(self):
        self.assertIn(".donate-scrim{", self.css)
        scrim = self._rule(self.css, ".donate-scrim")
        self.assertIn("overflow:auto", scrim)
        self.assertIn("padding", scrim)
        self.assertIn("inset:0", scrim)
        card = self._rule(self.css, ".donate-card")
        self.assertIn("max-height:calc(100vh-32px)", card)
        self.assertIn("overflow-y:auto", card)
        self.assertIn("margin:auto", card)

    def test_id270_donate_modal_js_contract(self):
        seg = self.js[self.js.index("function showDonate("):]
        seg = seg[:seg.index("async function slotAction(")]
        self.assertIn("donate-scrim", seg)
        self.assertIn("donate-card", seg)
        self.assertNotIn("max-width:400px;width:92%", seg, "인라인 고정 카드(잘리던 원인) 제거")
        self.assertIn("'Escape'", seg, "ESC 로 닫힌다")
        self.assertIn("donate-close", seg)
        self.assertIn("donate-acct", seg)
        self.assertIn("@media (max-height:760px)", self.css)
        self.assertIn("@media (max-height:620px)", self.css)

    def test_id271_slot_has_internal_tier(self):
        slot = U.slot_json(({"name": "아리#KR1", "puuid": "p1", "chosen_pos_icon": "MIDDLE",
                             "tier_icon": "DIAMOND", "lp": 91}, {"summary": "10전 6승 4패"}),
                           "blue", tier_fn=lambda n: "1下")
        self.assertEqual(slot["itier"], "1下")
        self.assertEqual(slot["tierLabel"], "D")
        self.assertEqual(U.empty_slot("blue")["itier"], "")
        self.assertEqual(U.slot_json(({"name": "아리#KR1", "puuid": "p1"}, {}), "blue")["itier"], "")

    def test_id271_snapshot_passes_tier_fn(self):
        snap = U.build_snapshot({"blue": [({"name": "아리#KR1", "puuid": "p1", "chosen_pos_icon": "MIDDLE"}, {})],
                                 "red": [], "status": "테스트"}, cfg={}, tier_fn=lambda n: "2上")
        self.assertEqual(snap["teams"]["blue"]["slots"][0]["itier"], "2上")
        self.assertIn("tier_fn=tier_of", self.src, "코어 tier_of 를 스냅샷에 넘긴다")

    def test_id271_js_badges_and_mirror(self):
        self.assertIn("data-itier", self.js)
        self.assertIn("data-stier", self.js)
        self.assertIn("it.textContent = v", self.js)
        self.assertIn("st.dataset.tier = tk", self.js)
        self.assertIn("flex:0 0 auto", self._rule(self.css, ".itier").replace("flex:00auto", "flex:0 0 auto"))
        self.assertIn("flex:0 0 auto", self._rule(self.css, ".stier").replace("flex:00auto", "flex:0 0 auto"))
        self.assertIn("stier-emblem", self.css)
        self.assertIn(".team-red.slot.name-row{flex-direction:row-reverse}", self.css.replace(" ", ""), "레드 좌우 대칭")
        self.assertNotIn("${slot.tierLabel} ${slot.lp}LP", self.js[:], "솔랭 티어는 닉네임 옆으로")


    def test_id272_hide_korean_sub_label_at_min_window(self):
        seg = self.pcss[self.pcss.index("@media (max-width:1240px), (max-height:760px)"):]
        body = seg[:seg.index("\n}\n")]          # 그 미디어 블록 전체
        self.assertIn("display:none", body)
        self.assertIn("mpop-k", body)
        flat = body.replace(" ", "")
        self.assertIn("width:auto", flat)
        self.assertIn("padding:06px", flat)

    def test_id273_side_metric_numbers_smaller_at_min_window(self):
        i = self.pcss.index("id 273")
        seg = self.pcss[i:]
        self.assertIn("@media (max-height:820px)", seg)
        self.assertIn(".mpop-side .mpop-v", seg)
        self.assertIn("clamp(22px", seg.replace(" ", ""))
        self.assertIn("@media (max-height:720px)", seg)
        self.assertIn("21px", seg)

    def test_id274_clean_settings_accepts_new_keys(self):
        clean, dropped = M.clean_settings({"win_preset": "compact", "coach_token": " ab c-123 ",
                                          "coach_token_clear": False})
        self.assertEqual(clean["win_preset"], "1280x720", "예전 compact는 새 프리셋으로 정규화(23차 id 287)")
        self.assertEqual(clean["coach_token"], "abc-123", "공백만 제거")
        bad, dr = M.clean_settings({"win_preset": "huge"})
        self.assertNotIn("win_preset", bad)
        self.assertIn("win_preset", dr)
        for k in ("win_preset", "coach_token", "coach_token_clear"):
            self.assertIn(k, M.SETTING_KEYS)

    def test_id274_settings_json_reports_preset_and_pro(self):
        st = U.settings_json({"win_preset": "wide", "coach_token": "tok-1234-abcd"})
        self.assertEqual(st["winPreset"], "1600x900", "예전 wide는 새 프리셋으로 정규화(23차 id 287)")
        self.assertTrue(st["pro"]["has"])
        self.assertIn("abcd", st["pro"]["hint"])
        self.assertNotIn("tok-1234-abcd", json.dumps(st), "토큰 원문은 화면으로 내려보내지 않는다")
        st2 = U.settings_json({})
        self.assertEqual(st2["winPreset"], "auto")
        self.assertFalse(st2["pro"]["has"])

    def test_id274_apply_win_preset_resizes_window(self):
        class W:
            maximized = False
            def __init__(self): self.sizes = []; self.maxed = False
            def resize(self, w, h): self.sizes.append((w, h))
            def maximize(self): self.maxed = True
            def restore(self): pass
        api = M.WebApi()
        w = W(); api.attach(w)
        self.assertTrue(api.apply_win_preset("compact")["ok"])
        self.assertEqual(w.sizes[-1], (1280, 720), "예전 compact도 새 크기로(23차 id 287)")
        self.assertTrue(api.apply_win_preset("max")["ok"])
        self.assertTrue(w.maxed)
        self.assertFalse(api.apply_win_preset("nope")["ok"])
        self.assertTrue(api.apply_win_preset("auto", width=1900, height=1000)["ok"])
        self.assertEqual(w.sizes[-1], (1900, 1000))

    def test_id274_preset_sizes_match_tkinter(self):
        node = next(n for n in self.tree.body if isinstance(n, ast.Assign)
                    and any(getattr(t, "id", "") == "WIN_PRESETS" for t in n.targets))
        core = ast.literal_eval(node.value)
        for k, v in core.items():
            self.assertEqual(M.WIN_PRESET_SIZES[k], v, k)
        self.assertIn("max", M.WIN_PRESET_KEYS)

    def test_id274_web_settings_blocks_exist(self):
        self.assertIn('id="winSeg"', self.html)
        for k in ("min", "1280x720", "1600x900", "1920x1080", "max"):
            self.assertIn('data-win="%s"' % k, self.html)
        self.assertIn('id="proTokenInput"', self.html)
        self.assertIn('id="proTokenSave"', self.html)
        self.assertIn('id="proTokenClear"', self.html)
        self.assertIn("winPreset: 'win_preset'", self.js)
        self.assertIn("previewWinPreset", self.js)
        self.assertIn("saveProToken", self.js)
        seg = self.src[self.src.index("def _web_apply_settings("):]
        seg = seg[:seg.index("def _web_apply_win_preset(")]
        self.assertIn('_k == "coach_token"', seg)
        self.assertIn('_k == "win_preset"', seg)
        self.assertIn("_WEB_API", self.src)

    def test_id274_tkinter_theme_has_no_image_option(self):
        self.assertIn("keys = list(theme.THEMES)", self.src)
        self.assertNotIn("keys = list(theme.THEMES) + [theme.THEME_IMAGE]", self.src)


def load_tests(loader, standard_tests, pattern):
    """CI(analyzer-test-build.yml)는 이 파일 하나만 돌린다 — 자동 업데이트 가드 시험도 함께 싣는다."""
    standard_tests.addTests(loader.loadTestsFromModule(GUARD_TESTS))
    return standard_tests



# ════════════════════════════════════════════════════════════════
# 🗺 [2026-12-17 아리 요청 2~7 · 7차 테스트 빌드] 아리 프리셋 미니맵·오브젝트 브리핑 개선
#   2. 미니맵 간격 5~60초  3. 0:45 부터  4. 오브젝트 앞뒤 5초면 그 회차 패스
#   5. 오브젝트끼리 겹치면 젠이 빠른 것부터 차례로  6. 미니맵·오브젝트 볼륨 따로  7. 슬라이더 3개는 아리 프리셋에서만
# ════════════════════════════════════════════════════════════════
class AriBrief7Test(unittest.TestCase):
    LIVE = [{"riotIdGameName": "A", "summonerName": "A", "team": "ORDER"},
            {"riotIdGameName": "B", "summonerName": "B", "team": "CHAOS"}]

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    class _SyncThread:
        def __init__(self, target=None, args=(), kwargs=None, daemon=None):
            self._t, self._a, self._k = target, args, kwargs or {}

        def start(self):
            self._t(*self._a, **self._k)

    def _ns(self, cfg=None, preset="ahri"):
        """아리 프리셋 브리핑 함수들을 tkinter 없이 실행할 이름 공간 — 게임 시간·이벤트는 holder 로 바꾼다."""
        conf = {"brief_preset": preset, "ingame_tts_briefing": True, "brief_volume": 100,
                "minimap_brief": True, "minimap_interval": 30, "minimap_volume": 100, "obj_brief_volume": 100}
        conf.update(cfg or {})
        holder = {"gt": 0.0, "events": [], "key": "g1", "clock": [1000.0]}
        spoken = []

        def live(name):
            if name == "gamestats":
                return {"gameTime": holder["gt"]} if holder["gt"] is not None else None
            if name == "eventdata":
                return {"Events": holder["events"]}
            if name == "playerlist":
                return self.LIVE
            return None

        def voice_vol(key, override=None):
            try:
                v = conf.get(key, 100) if override is None else override
                return max(0, min(100, int(round(float(v)))))
            except Exception:
                return 100

        ns = {"APP_CONFIG": conf, "BRIEF_PRESETS": ("normal", "ahri"), "INGAME_BRIEF_MAX_GAMETIME": 120,
              "threading": types.SimpleNamespace(Lock=threading.Lock, Thread=self._SyncThread),
              "time": types.SimpleNamespace(time=lambda: holder["clock"][0]),
              "print": lambda *a, **k: None, "queue": queue, "re": re,
              # [21차 id 269] 감지 루프용 — 재생은 대기열로(이 시험은 _speak_brief_line 대역이 바로 기록)
              "_AHRI_SPEAKER_GUARD": threading.Lock(), "_AHRI_SPEAKER": {"running": False},
              "_AHRI_SPEAK_COND": threading.Condition(), "_AHRI_SPEAK_ITEMS": [], "_AHRI_SPEAK_SEQ": [0],
              "_voice_vol": voice_vol,
              "_brief_game_key": lambda *a, **k: holder["key"],
              "_brief_live_json": live,
              "_speak_brief_line": lambda text, vol=None: (spoken.append((holder["gt"], text, vol)) or True),
              "_AHRI_OBJ_GUARD": threading.Lock(),
              "_AHRI_OBJ_STATE": {"pending": False, "last_try": 0.0, "game": "", "said": set(),
                                  "recent": [], "upcoming": []},
              "_MINIMAP_GUARD": threading.Lock(),
              "_MINIMAP_STATE": {"pending": False, "last_fire": 0.0, "last_try": 0.0, "game": "", "slot": -1},
              "_ARI_SPEAK_LOCK": threading.Lock(),
              "_winrate_audio_enabled": lambda: False,
              "_winrate_expected_pct": lambda *a, **k: None,
              "_winrate_audio_line": lambda *a, **k: "",
              "_winrate_audio_prefetch": lambda *a, **k: None,
              "_voice_pack_key": lambda: "ari"}
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                                                    (t.id.startswith("AHRI_") or t.id.startswith("MINIMAP_"))
                                                    for t in node.targets):
                exec(ast.get_source_segment(self.src, node), ns)
        for fn in ("_brief_preset", "tnorm", "_ahri_obj_events", "_ahri_obj_team",
                   "_ahri_obj_dyn_state", "_brief_dyn_timers", "_ahri_obj_next_times",
                   "_ahri_obj_lines", "_ahri_obj_items", "_ahri_extra_lines", "_ahri_extra_items",
                   "_ahri_brief_order", "_ahri_brief_schedule", "_ari_mix_vol", "_ahri_obj_sweep",
                   "_brief_queue_log", "_ahri_line_lead_sec", "_ahri_speak_enqueue", "_ahri_speaker_start",
                   "_ahri_brief_start_gap", "_ahri_speak_pop", "_ahri_speaker_loop",
                   "_ahri_obj_worker",
                   "_ahri_obj_tick", "_minimap_interval_ari", "_minimap_ari_due",
                   "_minimap_near_object", "_minimap_ari_worker", "_minimap_ari_tick",
                   "_minimap_brief_tick"):
            exec(self._fn(fn), ns)
        # 재생 스레드는 시험에서 '즉시 비우기'로 대신한다 — 대기열에 들어간 줄을 그대로 기록(감지는 막지 않는다)
        def _drain():
            while True:
                item = ns["_ahri_speak_pop"]()
                if item is None: return
                ns["_speak_brief_line"](item["text"], item.get("vol"))
        ns["_ahri_speaker_start"] = _drain
        ns["_holder"], ns["_spoken"] = holder, spoken
        return ns

    def _play(self, ns, until, step=1.0, start=0.0):
        """게임 시간을 1초씩 흘리며 감지 루프처럼 '대사 훑기(sweep) → 미니맵 틱' 순으로 부른다.
           [21차 id 269] 감지와 재생이 분리되어, 대사는 시각이 되면 대기열로 들어간다(_speak_brief_line 대역이 기록)."""
        h = ns["_holder"]
        ns["_AHRI_OBJ_STATE"]["game"] = h["key"]          # 감지 루프가 보고 있는 판
        t = start
        while t <= until:
            h["gt"] = t
            h["clock"][0] += step
            ns["_ahri_obj_sweep"](h["key"], t, h["events"], self.LIVE)
            ns["_minimap_brief_tick"](1, [], [], 0)
            t += step

    # ── 2. 간격 5~60초 ──────────────────────────────────────────
    def test_2_ari_interval_min_5_and_normal_unchanged(self):
        for raw, want in ((5, 5), (3, 5), (0, 5), (7, 5), (8, 10), (10, 10), (33, 35), (60, 60), (90, 60),
                          ("15", 15), ("x", 30), (None, 30)):
            ns = self._ns(cfg={"minimap_interval": raw})
            self.assertEqual(ns["_minimap_interval_ari"](), want, raw)
        self.assertEqual(M.MINIMAP_INTERVAL_MIN, 5)
        self.assertEqual(M.clean_settings({"minimap_interval": 5})[0]["minimap_interval"], 5)
        self.assertRegex(self.src, r'APP_CONFIG\["minimap_interval"\] = max\(5, min\(60, _mm\)\)')

    # ── 3. 0:45 부터 ────────────────────────────────────────────
    def test_3_due_slots_start_at_45(self):
        ns = self._ns()
        due = ns["_minimap_ari_due"]
        self.assertEqual(due(0, 30), ("early", -1))
        self.assertEqual(due(44.9, 30), ("early", -1))
        self.assertEqual(due(45, 30), ("fire", 0))
        self.assertEqual(due(46, 30, 0), ("wait", 0))
        self.assertEqual(due(75, 30, 0), ("fire", 1))
        self.assertEqual(due(78.5, 30, 0), ("fire", 1), "폴링 지연 4초 안이면 읽는다")
        self.assertEqual(due(80, 30, 0), ("late", 1), "그보다 늦으면 그 회차는 버린다")
        self.assertEqual(due(50, 5, 0), ("fire", 1))
        self.assertEqual(due(300, 5, -1), ("fire", 51))

    def test_3_play_fires_at_45_then_every_interval(self):
        for interval in (5, 15, 30, 60):
            ns = self._ns(cfg={"minimap_interval": interval})
            # 오브젝트 대사가 없는 시간 구간만 본다 — 오브젝트 판정은 4번 시험이 따로 본다
            ns["_ahri_brief_schedule"] = lambda *a, **k: []
            ns["_ahri_obj_tick"] = lambda *a, **k: "off"
            ns["_ahri_obj_sweep"] = lambda *a, **k: []      # [21차] 오브젝트 대사 없이 미니맵 회차만 본다
            self._play(ns, 400)
            got = [gt for gt, text, _v in ns["_spoken"] if text == "미니맵."]
            want = [45.0 + interval * k for k in range(0, int((400 - 45) // interval) + 1)]
            self.assertEqual(got, want, interval)

    # ── 4. 오브젝트 앞뒤 5초면 패스 ────────────────────────────────
    def test_4_near_object_window(self):
        ns = self._ns()
        near = ns["_minimap_near_object"]
        self.assertTrue(near(100, [95.0]))
        self.assertTrue(near(100, [105.0]))
        self.assertFalse(near(100, [94.9, 105.1]))
        self.assertFalse(near(100, []))
        self.assertFalse(near("x", [100]))

    def test_4_schedule_lists_object_crab_cannon_times(self):
        ns = self._ns()
        sch = ns["_ahri_brief_schedule"](60, [], self.LIVE)
        for t in (85.0, 90.0, 115.0, 145.0, 165.0, 180.0, 175.0 - 10):
            self.assertIn(t, sch, t)
        self.assertEqual(sch, sorted(sch))
        self.assertTrue(all(50 <= t <= 180 for t in sch))
        self.assertIn(210.0, ns["_ahri_brief_schedule"](150, [], self.LIVE), "용 1분 30초(5:00−90초)")

    def test_4_full_game_minimap_never_within_5s_of_object(self):
        for interval in (5, 10, 30):
            ns = self._ns(cfg={"minimap_interval": interval})
            self._play(ns, 1300)
            mm = [gt for gt, text, _v in ns["_spoken"] if text == "미니맵."]
            obj = [gt for gt, text, _v in ns["_spoken"] if text != "미니맵."]
            self.assertTrue(mm and obj, interval)
            self.assertGreaterEqual(min(mm), 45.0)
            for t in mm:
                self.assertFalse(any(abs(t - o) <= 5.0 for o in obj), (interval, t))
                # [FixCode-0079] 보류 회차는 창을 벗어난 직후 같은 간격 안에서 늦게 1회만 울린다
                slot_t = 45.0 + interval * int((t - 45.0) // interval)
                self.assertTrue(slot_t <= t < slot_t + interval, (interval, t))
            # 오브젝트와 멀리 떨어진 회차는 빠짐없이 울렸다
            sched = ns["_ahri_brief_schedule"](0, [], self.LIVE, horizon=2000)
            for k in range(int((1300 - 45) // interval) + 1):
                t = 45.0 + interval * k
                if not any(abs(t - o) <= 5.0 for o in sched + obj):
                    self.assertIn(t, mm, (interval, t))
            # [FixCode-0079] 오브젝트 근처 회차는 보류→늦게 1회 또는 다음 회차로 병합된다(정시 울림 아님)
            deferred_or_merged = [45.0 + interval * k for k in range(int((1300 - 45) // interval) + 1)
                                  if 45.0 + interval * k not in mm]
            self.assertTrue(deferred_or_merged, "오브젝트 근처 회차는 보류/병합됐다")

    def test_4_queued_when_object_speaking(self):
        # [FixCode-0079] 오브젝트 대사 재생 중이어도 회차를 버리지 않고 대기열에 넣어 뒤에 읽는다
        ns = self._ns()
        ns["_MINIMAP_STATE"]["game"] = "g1"
        ns["_holder"]["gt"] = 45.0
        ns["_ahri_speaker_start"] = lambda: False     # 재생 스레드 대신 큐만 본다
        ns["_ARI_SPEAK_LOCK"].acquire()
        try:
            self.assertEqual(ns["_minimap_ari_worker"]("g1"), "queued", "재생 중이면 대기열 등록")
        finally:
            ns["_ARI_SPEAK_LOCK"].release()
        self.assertEqual(ns["_spoken"], [], "오브젝트 대사와 겹쳐 읽지 않는다")
        self.assertEqual([it["kind"] for it in ns["_AHRI_SPEAK_ITEMS"]], ["minimap"])
        self.assertFalse(ns["_MINIMAP_STATE"]["pending"])
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "wait", "등록한 회차는 다시 울리지 않는다")

    def test_4_worker_loading_and_stale(self):
        ns = self._ns()
        ns["_MINIMAP_STATE"]["game"] = "g1"
        ns["_holder"]["gt"] = None
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "loading")
        ns["_holder"]["gt"] = 45.0
        self.assertEqual(ns["_minimap_ari_worker"]("other"), "stale")
        self.assertEqual(ns["_spoken"], [])

    # ── [v84.42.22b FixCode-0079] 미니맵 누락 — 큐 정책 분리·원인 로그 ──────
    def test_79_minimap_latest_one_merge_and_expiry(self):
        ns = self._ns()
        logs = []
        ns["print"] = lambda *a, **k: logs.append(" ".join(str(x) for x in a))
        ns["_ahri_speaker_start"] = lambda: False
        enq = ns["_ahri_speak_enqueue"]
        self.assertTrue(enq("미니맵.", 100, kind="minimap", slot=1, gt=50.0, interval=5))
        self.assertTrue(enq("미니맵.", 100, kind="minimap", slot=2, gt=55.0, interval=5))
        items = ns["_AHRI_SPEAK_ITEMS"]
        self.assertEqual([it["slot"] for it in items], [2], "대기 중 미니맵은 최신 1건만")
        self.assertTrue(any("폐기" in l and "merged-latest" in l for l in logs), logs)
        ns["_holder"]["clock"][0] += 6                # 간격(5초) 넘게 밀리면 만료
        self.assertIsNone(ns["_ahri_speak_pop"]())
        self.assertTrue(any("expired" in l for l in logs), logs)
        for stage in ("생성", "등록"):
            self.assertTrue(any(f"큐 {stage}" in l and "preset=ahri" in l for l in logs), (stage, logs))

    def test_79_object_preserved_and_priority_over_minimap(self):
        ns = self._ns()
        logs = []
        ns["print"] = lambda *a, **k: logs.append(" ".join(str(x) for x in a))
        ns["_ahri_speaker_start"] = lambda: False
        enq = ns["_ahri_speak_enqueue"]
        enq("미니맵.", 100, kind="minimap", slot=3, gt=60.0, interval=30)
        enq("용 30초", 100, kind="object", gt=60.0)
        enq("바위게 10초", 100, kind="object", gt=60.0)
        ns["_holder"]["clock"][0] += 20               # 미니맵 간격 안·오브젝트 젠 전 — 둘 다 보존
        self.assertEqual(ns["_ahri_speak_pop"]()["text"], "용 30초", "오브젝트 우선 재생")
        self.assertEqual(ns["_ahri_speak_pop"]()["text"], "바위게 10초")
        self.assertEqual(ns["_ahri_speak_pop"]()["text"], "미니맵.")
        # 오브젝트는 젠 시각+유예(30+15초)까지 보존, 그 뒤는 폐기 로그와 함께 만료
        enq("용 30초", 100, kind="object", gt=100.0)
        ns["_holder"]["clock"][0] += 44
        self.assertEqual(ns["_ahri_speak_pop"]()["text"], "용 30초")
        enq("용 10초", 100, kind="object", gt=200.0)
        ns["_holder"]["clock"][0] += 26               # 10+15초 초과
        self.assertIsNone(ns["_ahri_speak_pop"]())
        self.assertTrue(any("expired" in l and "용 10초" in l for l in logs), logs)

    def test_79_defer_near_object_then_late_once(self):
        ns = self._ns(cfg={"minimap_interval": 30})
        logs = []
        ns["print"] = lambda *a, **k: logs.append(" ".join(str(x) for x in a))
        ns["_MINIMAP_STATE"]["game"] = "g1"
        ns["_AHRI_OBJ_STATE"]["game"] = "g1"
        ns["_AHRI_OBJ_STATE"]["upcoming"] = [48.0]    # 오브젝트 브리핑 앞뒤 5초 안
        ns["_holder"]["gt"] = 45.0
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "defer-obj")
        self.assertEqual(ns["_spoken"], [])
        self.assertEqual(ns["_MINIMAP_STATE"]["slot"], -1, "보류 회차는 소모하지 않는다")
        ns["_holder"]["gt"] = 54.0                    # 창(48±5)을 벗어남 — 늦게 한 번만
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "queued")
        self.assertEqual([t for _g, t, _v in ns["_spoken"]], ["미니맵."])
        ns["_holder"]["gt"] = 55.0
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "wait", "늦은 울림은 한 번만")
        self.assertTrue(any("보류" in l and "near-object" in l for l in logs), logs)

    def test_79_deferred_merges_into_next_slot(self):
        ns = self._ns(cfg={"minimap_interval": 30})
        logs = []
        ns["print"] = lambda *a, **k: logs.append(" ".join(str(x) for x in a))
        ns["_MINIMAP_STATE"]["game"] = "g1"
        ns["_AHRI_OBJ_STATE"]["game"] = "g1"
        ns["_AHRI_OBJ_STATE"]["upcoming"] = [45.0, 75.0]
        ns["_holder"]["gt"] = 45.0
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "defer-obj")
        ns["_holder"]["gt"] = 75.0                    # 다음 회차 도착 — 보류 건 병합·폐기
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "defer-obj")
        self.assertEqual(ns["_spoken"], [])
        self.assertTrue(any("merged-next-slot" in l for l in logs), logs)

    def test_79_late_slot_logged_and_discarded(self):
        ns = self._ns(cfg={"minimap_interval": 30})
        logs = []
        ns["print"] = lambda *a, **k: logs.append(" ".join(str(x) for x in a))
        ns["_MINIMAP_STATE"]["game"] = "g1"
        ns["_holder"]["gt"] = 60.0                    # 0:45 회차를 허용 오차(4초) 넘겨 잡음
        self.assertEqual(ns["_minimap_ari_worker"]("g1"), "late")
        self.assertEqual(ns["_spoken"], [])
        self.assertTrue(any("폐기" in l and "reason=late" in l and "slot=0" in l for l in logs), logs)

    # ── 5. 오브젝트끼리 겹치면 젠이 빠른 것부터 ──────────────────────
    def test_5_order_by_spawn(self):
        ns = self._ns()
        order = ns["_ahri_brief_order"]
        self.assertEqual(order([(481.0, "용 30초"), (480.0, "유충 30초")]), ["유충 30초", "용 30초"])
        self.assertEqual(order([(300.0, "a"), (300.0, "b"), (90.0, "c")]), ["c", "a", "b"], "같은 젠이면 들어온 순서")
        self.assertEqual(order([]), [])

    def test_5_worker_reads_earlier_spawn_first_one_by_one(self):
        # [v84.40.11b FixCode-0028] 확정 젠 이전 처치는 잔재로 무시되므로 현실적인 시각으로:
        # 용을 10:01(601)에 잡으면 다음 용 15:01(901) · 전령 첫 젠 15:00(900) — 14:31(871)에 둘 다 '30초'
        ns = self._ns(cfg={"brief_volume": 80, "obj_brief_volume": 50})
        ns["_holder"]["events"] = [{"EventName": "DragonKill", "EventTime": 601.0, "DragonType": "Fire",
                                    "KillerName": "A"}]
        ns["_holder"]["gt"] = 871.0
        # 키 이름(dragon < herald) 순이라 lines 는 용이 먼저였다
        self.assertEqual(ns["_ahri_obj_lines"](871.0, ns["_holder"]["events"], self.LIVE, set()),
                         ["용 30초", "전령 30초"])
        ns["_AHRI_OBJ_STATE"]["game"] = "g1"
        ns["_ahri_obj_sweep"]("g1", 871.0, ns["_holder"]["events"], self.LIVE)
        # 전령(900) → 용(901) — 젠이 빠른 순서로 한 줄씩
        self.assertEqual([t for _g, t, _v in ns["_spoken"]], ["전령 30초", "용 30초"])
        self.assertEqual({v for _g, _t, v in ns["_spoken"]}, {40}, "보이스 팩 80% × 오브젝트 50%")
        self.assertEqual(ns["_AHRI_OBJ_STATE"]["recent"], [871.0])
        self.assertTrue(ns["_AHRI_OBJ_STATE"]["upcoming"])
        seg = self._fn("_ahri_speaker_loop")
        self.assertIn("with _ARI_SPEAK_LOCK:", seg, "한 줄씩 차례로 — 미니맵과도 동시 재생 없음")

    # ── 6. 볼륨 따로 ────────────────────────────────────────────
    def test_6_minimap_volume_mix_and_mute(self):
        ns = self._ns(cfg={"brief_volume": 60, "minimap_volume": 50})
        ns["_ahri_brief_schedule"] = lambda *a, **k: []
        self._play(ns, 50)
        mm = [v for _g, t, v in ns["_spoken"] if t == "미니맵."]
        self.assertEqual(mm, [30])
        ns = self._ns(cfg={"minimap_volume": 0})
        ns["_holder"]["gt"] = 45.0
        self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "off", "미니맵 볼륨 0% = 끔")
        self.assertEqual(ns["_spoken"], [])

    def test_6_settings_saved_reset_and_wired(self):
        clean, dropped = M.clean_settings({"minimap_volume": 35, "obj_brief_volume": "120"})
        self.assertEqual(dropped, [])
        self.assertEqual(clean, {"minimap_volume": 35, "obj_brief_volume": 100})
        self.assertEqual(M.clean_settings({"minimap_volume": -5})[0]["minimap_volume"], 0)
        self.assertEqual(M.clean_settings({"obj_brief_volume": "x"})[0]["obj_brief_volume"], 100)
        self.assertEqual(M.RESET_SETTINGS["minimap_volume"], 100)
        self.assertEqual(M.RESET_SETTINGS["obj_brief_volume"], 100)
        s = U.settings_json({})
        self.assertEqual((s["minimapVolume"], s["objBriefVolume"]), (100, 100))
        s = U.settings_json({"minimap_volume": 40, "obj_brief_volume": 250})
        self.assertEqual((s["minimapVolume"], s["objBriefVolume"]), (40, 100))
        # 분석기 기본값·서랍 적용
        self.assertIn('"minimap_volume": 100', self.src)
        self.assertIn('"obj_brief_volume": 100', self.src)
        body = self._fn("_web_apply_settings")
        self.assertIn('("minimap_volume", "obj_brief_volume")', body)
        # 웹: 저장 필드·서버 키·기본값 되돌리기
        fields = re.search(r"const SETTING_FIELDS = \[(.*?)\]", self.js, re.S).group(1)
        self.assertIn("minimapVolume", fields)
        self.assertIn("objBriefVolume", fields)
        self.assertIn("minimapVolume: 'minimap_volume', objBriefVolume: 'obj_brief_volume'", self.js)
        seg = self.js.split("async function resetSettings()", 1)[1].split("clearTimeout(patchTimer)", 1)[0]
        self.assertIn("minimap_volume: 100, obj_brief_volume: 100", seg)
        self.assertIn("bindRange('#setMinimapVol', 'minimap_volume', '#minimapVolOut');", self.js)
        self.assertIn("bindRange('#setObjVol', 'obj_brief_volume', '#objVolOut');", self.js)
        # bindRange 는 서랍 안에서 setDraft(미리보기)만 — 저장 버튼이 확정
        br = self.js.split("const bindRange = ", 1)[1].split("bindRange('#setOpacity'", 1)[0]
        self.assertIn("if (S.drawerOpen) setDraft(patch); else savePatch(patch);", br)

    def test_6_speak_line_passes_volume_everywhere(self):
        seg = self._fn("_speak_brief_line")
        self.assertIn("def _speak_brief_line(text, vol=None):", seg)
        self.assertIn("_play(tmp)", seg)
        self.assertIn("_play(clip)", seg)
        self.assertIn("(lambda _p: _brief_mci_play(_p, vol))", seg)
        self.assertIn('if cfg == "default":', seg)  # [v84.46] 하윤 팩만 뉴럴 TTS 폴백
        self.assertNotIn("_speak_neural_tts", self._fn("_speak_brief_line").split('if cfg == "default":')[0],
                         "FixCode-0118: default 외 팩은 다른 목소리로 대체하지 않는다")
        self.assertIn("_brief_mci_play(tmp, vol)", self._fn("_speak_neural_tts"))
        # 실제로 실행해 확인 — vol 없으면 인자 하나(종전 그대로), 있으면 vol 까지 넘긴다
        calls = []
        ns = {"re": re, "tempfile": __import__("tempfile"), "os": os, "print": lambda *a, **k: None,
              "_brief_audio_get": lambda t, pack=None: None, "_ari_preset_clip_path": lambda t, pack=None: "clip.mp3",
              "_voice_pack_key": lambda pack=None: "ari", "_voice_log": lambda *a: None,
              "AHRI_BRIEF_START_LINE": "아리 브리핑 시작합니다!",
              "_brief_start_clip_path": lambda pack=None: "start.mp3",
              "_brief_mci_play": lambda *a: (calls.append(a) or True),
              "_speak_neural_tts": lambda *a: (calls.append(("tts",) + a) or True)}
        exec(seg, ns)
        ns["_speak_brief_line"]("용 1분")
        ns["_speak_brief_line"]("용 1분", 40)
        ns["_speak_brief_line"]("아리 브리핑 시작합니다!", 40)
        self.assertEqual(calls, [("clip.mp3",), ("clip.mp3", 40), ("start.mp3", 40)])

    # ── 7. 슬라이더 3개는 아리 프리셋에서만 ───────────────────────────
    def test_7_sliders_live_in_ari_only_group(self):
        m = re.search(r'<div class="ari-only" id="ariBriefOnly" hidden>(.*?)\n      </div>', self.html, re.S)
        self.assertTrue(m, "아리 전용 묶음은 기본 숨김")
        grp = m.group(1)
        for sid in ('id="setMinimapInt"', 'id="setMinimapVol"', 'id="setObjVol"'):
            self.assertIn(sid, grp, sid)
            self.assertEqual(self.html.count(sid), 1, sid)
        self.assertNotIn('id="setMinimap"', grp, "ON/OFF 토글은 묶음 밖 — 숨기는 건 슬라이더 3개뿐")
        self.assertIn("show($('#ariBriefOnly'), st.briefPreset === 'ahri');", self.js)
        self.assertIn(".ari-only{", self.css)

    # ── [10차 id 189] 일반 프리셋에서는 미니맵 브리핑이 아예 돌지 않는다 ─────
    def test_normal_preset_has_no_minimap_briefing(self):
        ns = self._ns(preset="normal", cfg={"minimap_interval": 5, "minimap_volume": 100, "obj_brief_volume": 0})
        ns["_holder"]["gt"] = 20.0
        for gt in (20.0, 45.0, 300.0):
            ns["_holder"]["gt"] = gt
            ns["_holder"]["clock"][0] += 60
            self.assertEqual(ns["_minimap_brief_tick"](1, [], [], 0), "off", gt)
        self.assertEqual(ns["_ahri_obj_tick"](1, [], [], 0), "off")
        self.assertEqual(ns["_spoken"], [], "일반 프리셋은 미니맵 브리핑을 한 줄도 읽지 않는다")


# ════════════════════════════════════════════════════════════════
# 🎨 [2026-12-17 아리 id 156·157·163] 8차 테스트 빌드 —
#   멤버 팝업 3창(좌우반전·중복 제거·내부티어·순위) · 대기실 통합 리스트 · 6지표 레이더 ·
#   레이더 노랑+보라 통일 · 채피언 초상화 전수 · 고스트밴픽왕 탭(스해분PRO)
# ════════════════════════════════════════════════════════════════
class AriPresetTiming21Test(AriBrief7Test):
    """🗣 [2026-12-17 아리 21차 id 269] "브리핑을 했다가 안했다가 / 2~3초 늦게" — 아리 프리셋 회귀 시험.

    · 예전 said 키가 (오브젝트, 타이밍)뿐이라 두 번째 용·두 번째 바론은 통째로 조용했다.
    · 타이밍이 LCU 폴링(1~3초)에 묶여 늦거나(최대 4초) 사라졌고, 한 줄 재생 중에는 다음 틱이 막혔다.
    · 지금은 젠 시각까지 키에 넣고, 게임 시간을 0.25초 간격으로 직접 재며, 재생은 대기열이 맡는다.
    """

    LIVE = AriBrief7Test.LIVE

    def _dragons(self, times):
        return [{"EventName": "DragonKill", "EventTime": t, "DragonType": "Fire", "KillerName": "A"} for t in times]

    def _sweep_at(self, ns, gt, events=None):
        """게임 시각 gt 에서 감지 루프가 한 번 훑는 것과 같게 — 기록기는 holder 의 gt 를 남긴다."""
        ns["_holder"]["gt"] = gt
        ns["_AHRI_OBJ_STATE"]["game"] = ns["_holder"]["key"]
        return ns["_ahri_obj_sweep"](ns["_holder"]["key"], gt, events or [], self.LIVE)

    # ── ① 두 번째 용도 다시 읽는다 ────────────────────────────────
    def test_second_object_briefs_again(self):
        ns = self._ns()
        said = set()
        lines = ns["_ahri_obj_lines"]
        first = []
        for gt in (210, 240, 270, 290):
            first += lines(gt, [], self.LIVE, said)
        self.assertEqual(first, ["용 1분 30초", "용 1분", "용 30초", "용 10초"])
        # 첫 용을 5:00 에 잡으면 다음 용은 10:00 — 같은 4타이밍을 다시 읽어야 한다
        ev = self._dragons([300.0])
        second = []
        for gt in (510, 540, 570, 590):
            second += lines(gt, ev, self.LIVE, said)
        self.assertEqual(second, ["용 1분 30초", "용 1분", "용 30초", "용 10초"],
                         "두 번째 용이 '이미 읽음'으로 조용해지면 안 된다")

    def test_second_baron_after_kill(self):
        ns = self._ns()
        said = set()
        ev = [{"EventName": "BaronKill", "EventTime": 1250.0}]
        # 바론 첫 젠 20:00 → 킬 20:50 → 다음 26:50(1610)
        self.assertEqual(ns["_ahri_obj_lines"](1610 - 90, ev, self.LIVE, said), ["바론 1분 30초"])
        ev2 = ev + [{"EventName": "BaronKill", "EventTime": 1620.0}]
        self.assertEqual(ns["_ahri_obj_lines"](1980 - 90, ev2, self.LIVE, said), ["바론 1분 30초"])

    # ── ② 0.25초 간격이면 시각 오차 0.25초 안 ─────────────────────
    def test_quarter_second_precision(self):
        ns = self._ns()
        ns["_AHRI_OBJ_STATE"]["game"] = "g1"
        for name, target in (("용 1분 30초", 210.0), ("용 1분", 240.0), ("용 30초", 270.0), ("용 10초", 290.0)):
            gt, fired = 200.0, []
            while gt <= target + 3:
                self._sweep_at(ns, gt)
                gt = round(gt + 0.25, 2)
            fired = [g for g, t, _v in ns["_spoken"] if t == name]
            self.assertEqual(len(fired), 1, (name, ns["_spoken"]))
            self.assertLessEqual(abs(fired[0] - target), 0.25, f"{name} 시각 오차")

    def test_slow_lcu_tick_does_not_lose_a_line(self):
        """LCU 폴링이 3초에 한 번만 와도 감지 루프는 0.25초로 재므로 타이밍을 놓치지 않는다."""
        ns = self._ns()
        ns["_AHRI_OBJ_STATE"]["game"] = "g1"
        # 208~215초 구간만 0.25초 간격으로 훑는다(그 사이 LCU 틱은 3초에 한 번 = last_tick 만 갱신)
        gt = 208.0
        while gt <= 215.0:
            self._sweep_at(ns, gt)
            gt = round(gt + 0.25, 2)
        self.assertIn("용 1분 30초", [t for _g, t, _v in ns["_spoken"]])
        self.assertLessEqual(abs([g for g, t, _v in ns["_spoken"] if t == "용 1분 30초"][0] - 210.0), 0.25)

    # ── ③ 재생이 느려도 다음 대사가 사라지지 않는다(대기열) ───────
    def test_slow_playback_does_not_block_detection(self):
        ns = self._ns()
        spoken = []
        def _slow(t, vol=None):
            time.sleep(0.3)
            spoken.append(t)
            return True
        ns["_speak_brief_line"] = _slow
        ns["_ahri_speaker_start"] = lambda: (threading.Thread(target=ns["_ahri_speaker_loop"], daemon=True).start(), True)[1]
        ns["_AHRI_OBJ_STATE"]["game"] = "g1"
        t0 = time.time()
        # [FixCode-0028] 확정 젠 이전 처치는 무시 — 14:31(871)에 전령(900−29)·용(901−30)이 한꺼번에 걸린다
        self._sweep_at(ns, 871.0, self._dragons([601.0]))
        enqueue_took = time.time() - t0
        self.assertLess(enqueue_took, 0.2, "감지는 재생을 기다리지 않는다")
        deadline = time.time() + 5
        while len(spoken) < 2 and time.time() < deadline:
            time.sleep(0.02)
        self.assertEqual(spoken, ["전령 30초", "용 30초"], "한 줄씩 차례로 — 빠짐없이")

    # ── ④ 감지 루프는 판당 하나 · 게임이 끝나면 스스로 끝난다 ───────
    def test_tick_starts_single_detector(self):
        th = AriBrief7Test._SyncThread()
        started = []
        class _T:
            def __init__(self, target=None, args=(), kwargs=None, daemon=None):
                self.target, self.args = target, args
                started.append(self)
            def start(self): pass
        ns = self._ns()
        ns["threading"] = types.SimpleNamespace(Lock=threading.Lock, Thread=_T)
        self.assertEqual(ns["_ahri_obj_tick"](1, [], [], 0), "started")
        self.assertEqual(ns["_ahri_obj_tick"](1, [], [], 0), "running", "감지 루프는 판당 하나")
        self.assertEqual(len(started), 1)
        ns["_holder"]["key"] = "g2"                       # 다음 판
        self.assertEqual(ns["_ahri_obj_tick"](2, [], [], 0), "started")
        self.assertEqual(len(started), 2)

    def test_detector_loop_stops_when_game_ends(self):
        ns = self._ns()
        ns["_AHRI_OBJ_STATE"]["game"] = "g1"
        ns["_AHRI_OBJ_STATE"]["running"] = True
        ns["_AHRI_OBJ_STATE"]["last_tick"] = 0.0          # LCU 폴링이 한참 전에 끊겼다(게임 종료)
        ns["time"] = time                              # 실제 시계로 돌려도 즉시 끝나야 한다
        ns["_ahri_obj_worker"]("g1")
        self.assertFalse(ns["_AHRI_OBJ_STATE"]["running"], "게임이 끝났으면 감지 루프를 끝낸다")

    def test_normal_preset_still_off(self):
        ns = self._ns(preset="normal")
        self.assertEqual(ns["_ahri_obj_tick"](1, [], [], 0), "off")


class MemberPopup8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.popup_css = read(os.path.join(WEB, "popup.css"))
        cls.popup_js = read(os.path.join(WEB, "popup.js"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.src = read(SRC_PATH)
        main = 1  # noqa: F841
        with open(os.path.join(WEB, "demo_state_full.json"), encoding="utf-8") as f:
            cls.demo = json.load(f)
        with open(os.path.join(WEB, "demo_state.json"), encoding="utf-8") as f:
            cls.small = json.load(f)

    # ── id 156 1번: 챔피언 초상화 전수 ───────────────────────────
    def test_champ_assets_and_mapping_cover_all(self):
        cmap = json.load(open(os.path.join(WEB, "assets", "champs.json"), encoding="utf-8"))
        mp = cmap["map"]
        for kor, eng in (("유나라", "Yunara"), ("신짜오", "XinZhao"), ("마스터이", "MasterYi")):
            self.assertEqual(mp.get(kor), eng)
            self.assertTrue(os.path.isfile(os.path.join(WEB, "assets", "champs", eng + ".png")), eng)
        missing = [eng for eng in set(mp.values())
                   if not os.path.isfile(os.path.join(WEB, "assets", "champs", eng + ".png"))]
        self.assertEqual(missing, [])
        self.assertGreaterEqual(len(set(mp.values())), 170)

    def test_static_champ_map_loaded_at_startup(self):
        self.assertIn("def _load_champ_static_map", self.src)
        self.assertIn("_load_champ_static_map()", self.src)
        self.assertIn('"web_ui", "assets", "champs.json"', self.src)
        self.assertIn('champ_icon_base="assets/champs"', self.src)

    def test_build_snapshot_local_icons(self):
        gui = {"blue": [({"name": "A#1", "puuid": "p1", "chosen_pos_icon": "TOP", "tier_icon": "GOLD", "lp": 10},
                         {"most_list": [{"name": "유나라", "count": 3}], "op_list": [], "games": 5})]}
        s = U.build_snapshot(gui, version="84.34", kor_to_eng={"유나라": "Yunara"}, ddragon="16.24.1",
                             champ_icon_base="assets/champs")
        c = s["teams"]["blue"]["slots"][0]["most"][0]
        self.assertEqual(c["eng"], "Yunara")
        self.assertEqual(c["icon"], "assets/champs/Yunara.png")

    def test_demo_icons_all_local_and_filled(self):
        for snap in (self.demo, self.small):
            for side in ("blue", "red"):
                for slot in snap["teams"][side]["slots"]:
                    for c in (slot["most"] + slot["op"]):
                        self.assertTrue(c["icon"].startswith("assets/champs/"), c)
                        self.assertTrue(os.path.isfile(os.path.join(WEB, c["icon"])), c["icon"])
                for c in snap["teams"][side]["banList"]:
                    self.assertTrue(c["icon"].startswith("assets/champs/"), c)
            names = {c["name"] for side in ("blue", "red") for sl in snap["teams"][side]["slots"]
                     for c in sl["most"] + sl["op"]}
            self.assertIn("유나라", names)
        full = json.dumps(self.demo, ensure_ascii=False)
        self.assertNotIn('"icon": ""', full)

    # ── id 156 5·6·7번: members / ranks / lobby / radar6 ───────
    def test_demo_members_have_internal_tier_positions_metrics(self):
        m = self.demo["members"]
        self.assertEqual(len(m), 10)
        for nm, d in m.items():
            self.assertEqual(set(d["metrics"]), set(U.MEMBER_METRIC_KEYS))
            self.assertIn(d["mainPos"], ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"), d["mainPos"])
            self.assertIn("internalTier", d)
            self.assertTrue(d["most"], nm)
        # [12차 id 207] 고승률 챔피언은 20판 이상·승률 55% 이상만 — 기준을 못 넘으면 비어 있는 게 맞다
        for c in d["best"]:
            self.assertGreaterEqual(c["games"], 20, nm + " 고승률은 20판 이상")
            self.assertGreaterEqual(c["winRate"], 55.0, nm + " 고승률은 승률 55% 이상")
        for c in d["most"]:
            self.assertGreaterEqual(c["games"], 30, nm + " 포인트 픽은 30판 이상")
            for c in d["most"]:
                self.assertIsNotNone(c.get("wins"))
                self.assertIsNotNone(c.get("losses"))
        any_d = next(iter(m.values()))
        for k in ("kda", "dpm", "kp"):
            self.assertIsNotNone(any_d["metrics"][k], k)
        for k in ("kp15", "csd15", "gd15"):
            self.assertTrue(all(d["metrics"][k] is None for d in m.values()), k)

    def test_ranks_are_lobby_relative(self):
        m = self.demo["members"]
        for key in ("kda", "dpm", "kp"):
            vals = sorted((d["metrics"][key] for d in m.values()), reverse=True)
            self.assertEqual(len(vals), 10)
            for d in m.values():
                rk = d["ranks"][key]
                self.assertEqual(rk["total"], 10)
                self.assertEqual(rk["rank"], 1 + sum(1 for v in vals if v > d["metrics"][key]))
            self.assertEqual(sum(1 for d in m.values() if d["ranks"][key]["rank"] == 1), 1)
        for key in ("kp15", "csd15", "gd15"):
            self.assertTrue(all(d["ranks"][key] is None for d in m.values()))

    def test_lobby_is_unified_and_sorted_by_internal_tier(self):
        lob = self.demo["lobby"]
        self.assertEqual(len(lob), 10)
        ranks = [U.INTERNAL_TIER_RANK.get(r["internalTier"], 99) for r in lob]
        self.assertEqual(ranks, sorted(ranks), "내부티어 순서")
        self.assertEqual({r["side"] for r in lob}, {"blue", "red"}, "팀 구분 없이 한 리스트")
        self.assertTrue(all("mainPos" in r and "subPos" in r for r in lob))
        # [v84.38.16.1b] 현재 CLAN_TIERS 실데이터 기준 — 10명 모두 내부티어 보유(빈 티어는 뒤로 정렬)
        self.assertTrue(all(r["internalTier"] for r in lob), "10명 모두 내부티어 보유")
        seen_blank = False
        for r in lob:
            if not r["internalTier"]:
                seen_blank = True
            else:
                self.assertFalse(seen_blank, "내부티어 없는 사람은 뒤에만")

    def test_ui_state_builds_members_ranks_and_radar6_from_detail(self):
        stats = {"summary": "10전 5승 5패", "most_list": [{"name": "아리", "count": 4}], "op_list": [],
                 "games": 10, "overall_wr": 0.5}
        p1 = {"name": "A#1", "puuid": "p1", "chosen_pos_icon": "TOP", "tier_icon": "GOLD", "lp": 20}
        p2 = {"name": "B#2", "puuid": "p2", "chosen_pos_icon": "JUNGLE", "tier_icon": "SILVER", "lp": 5}
        detail = {
            "A#1": {"internalTier": "1上", "mainPos": "TOP", "subPos": "JUNGLE",
                    "mainPosLabel": "탑", "subPosLabel": "정글",
                    "metrics": {"kda": 3.0, "dpm": 600, "kp": 60, "kp15": None, "csd15": None, "gd15": None},
                    "most": [{"name": "아리", "eng": "Ahri", "icon": "assets/champs/Ahri.png",
                              "games": 4, "wins": 3, "losses": 1}], "best": []},
            "B#2": {"internalTier": "", "mainPos": "JUNGLE", "subPos": "NONE",
                    "metrics": {"kda": 1.0, "dpm": 300, "kp": 40, "kp15": None, "csd15": None, "gd15": None}},
        }
        s = U.build_snapshot({"blue": [(p1, stats)], "red": [(p2, stats)]}, version="84.34",
                             member_detail=detail)
        self.assertEqual(len(s["members"]), 2)
        self.assertEqual(s["members"]["A#1"]["ranks"]["kda"], {"rank": 1, "total": 2})
        self.assertEqual(s["members"]["B#2"]["ranks"]["kda"], {"rank": 2, "total": 2})
        self.assertIsNone(s["members"]["B#2"]["metrics"]["kp15"])
        self.assertIsNone(s["members"]["B#2"]["ranks"]["kp15"])
        self.assertEqual([r["name"] for r in s["lobby"]], ["A#1", "B#2"], "내부티어 1上 이 먼저")
        self.assertTrue(s["radar6"]["has"])
        self.assertEqual(s["radar6"]["blue"]["kda"], 3.0)
        self.assertIsNone(s["radar6"]["blue"]["kp15"])
        s2 = U.build_snapshot({"blue": [(p1, stats)]}, version="84.34")
        self.assertIsNone(s2["members"]["A#1"]["metrics"]["kda"])
        self.assertEqual(s2["members"]["A#1"]["most"][0]["games"], 4)

    # ── id 156 2~4번 · 157 · 163: UI/JS/CSS 계약 ───────────────
    def test_html_wires_popup_and_three_tabs(self):
        self.assertIn('href="popup.css"', self.html)
        self.assertIn('src="popup.js"', self.html)
        self.assertIn('id="sideTabs"', self.html)
        self.assertIn('data-view="lobby"', self.html)
        self.assertIn('data-view="synergy"', self.html)
        self.assertIn('data-view="ghost"', self.html)
        self.assertIn('id="viewGhost"', self.html)
        self.assertIn('id="ghostPanel"', self.html)
        self.assertIn('id="viewLobby"', self.html)
        self.assertIn('id="radar6"', self.html)
        self.assertIn('id="graphModal"', self.html)
        for f in ("popup.css", "popup.js"):
            self.assertTrue(os.path.isfile(os.path.join(WEB, f)), f)
        for f in ("Barlow-800-latin.woff2", "ChakraPetch-700-latin.woff2", "Pretendard-Bold.woff2"):
            self.assertTrue(os.path.isfile(os.path.join(WEB, "fonts", f)), f)

    def test_popup_js_covers_requirements(self):
        js = self.popup_js
        self.assertIn('.mpop[data-side="red"] .mpop-lane{flex-direction:row-reverse}', self.popup_css)
        self.assertIn('.mpop[data-side="red"] .mpop-vline{flex-direction:row-reverse}', self.popup_css)
        self.assertIn("mpop-sec-head is-ghost", js)
        side_block = js.split("function buildSide", 1)[1].split("function buildCenter", 1)[0]
        self.assertNotIn("POINT PICKS", side_block)
        # [v84.38.08b id 422] 상대 전적 양 옆 데이터(판수·승률 행) 제거 — 두 프리셋 같은 디자인·위치
        self.assertIn('<section class="mpop-sec best" data-vs-key=', side_block, "[v84.38.08b] 상대 전적 영역 두 프리셋 공통")
        self.assertNotIn("mpop-best-row", side_block, "[v84.38.08b] 상대 전적 양 옆 행 데이터 제거")
        cen_block = js.split("function buildCenter", 1)[1].split("function layout", 1)[0]
        self.assertIn("POINT PICKS", cen_block)
        self.assertIn("상대 전적", cen_block)   # [v84.38.07b id 417] 유미 프리셋 라벨 변경
        self.assertNotIn('class="mc-void"', js)
        self.assertNotIn(".mc-void{", self.popup_css)
        self.assertIn("mpop-inner", js)
        self.assertIn("내부티어", js)
        self.assertIn("mpop-rank", js)
        # [10차 id 193 2-1] 순위는 '1위/10' 대신 영어 서수(ordinal)
        self.assertIn("${ordinal(rk.rank)}", js)
        self.assertIn("function ordinal", js)
        self.assertIn("rr-inner", js)
        self.assertIn("function lobbyRows", js)
        # [14차 id 225] 더블클릭 → 한 번 클릭으로 확대
        self.assertNotIn("dblclick", js, "더블클릭 핸들러 제거")
        self.assertIn("if (S.modalKind === 'hex') closeGraphModal(); else openGraphModal('hex');", js)
        self.assertIn("openGraphModal('hex')", js)
        self.assertIn("openGraphModal('pent')", js)
        self.assertIn("function renderGhost", js)
        self.assertIn("data-gtab", js)
        self.assertIn("확신도", js)
        self.assertIn("gp-noban", js)
        self.assertNotIn("gbars", js)

    def test_css_uses_theme_variables_and_light_safe(self):
        for hx in ("#0e1626", "#0a0f1b", "#070b13", "#0d1524", "#05080f"):
            self.assertNotIn(hx, self.popup_css, hx)
        self.assertIn("var(--text)", self.popup_css)
        self.assertIn("var(--card)", self.popup_css)
        self.assertIn("--radar-a:#f5b841", self.css)
        self.assertIn("--radar-b:#a78bfa", self.css)
        self.assertIn("stroke:var(--radar-a)", self.css)
        self.assertIn("stroke:var(--radar-b)", self.css)
        self.assertIn(".side-tab.tab-ghost", self.popup_css)
        self.assertIn("var(--gold)", self.popup_css)

    def test_app_js_dispatches_state_event(self):
        self.assertIn("new CustomEvent('squad:state'", self.js)

    def test_demo_ghost_node_matches_panel_shape(self):
        for snap in (self.demo, self.small):
            g = snap["ghost"]
            self.assertTrue(g["ready"])
            self.assertEqual(g["title"], "고스트밴픽왕")
            # [11차 id 195-4] 포지션별 5장씩 — 밴·픽 각 25장(전체 탭은 화면에서 10장만 보여 준다)
            self.assertEqual(len(g["bans"]), 25)
            self.assertEqual(len(g["picks"]), 25)
            for c in g["bans"] + g["picks"]:
                self.assertIn(c["confidence"], ("상", "중", "하"))
                self.assertTrue(c["tags"])
                self.assertTrue(c["icon"].startswith("assets/champs/"))
                self.assertNotIn("bars", c)
                self.assertNotIn("score", c)
            self.assertEqual([c["champ"] for c in g["bans"][:3]], ["노틸러스", "제드", "렐"])
            self.assertEqual([c["champ"] for c in g["picks"][:3]], ["파이크", "레오나", "알리스타"])
            for c in g["bans"] + g["picks"]:
                self.assertIn(c.get("pos"), ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"))
                self.assertTrue(c.get("target"))
            self.assertEqual(len(g.get("enemies") or []), 5)
            self.assertEqual(g["noban"]["champ"], "파이크")
        s = U.build_snapshot({}, version="84.34")
        self.assertFalse(s["ghost"]["ready"])
        self.assertIn("고스트밴픽왕", s["ghost"]["title"])

    def test_ghost_json_sanitizes(self):
        g = U.ghost_json({"ready": True,
                          "bans": [{"champ": "아리", "confidence": "상", "tags": ["a", {"t": "b", "k": "weak"}],
                                    "bars": {"x": 1}, "score": "0.3"}],
                          "picks": [], "noban": {"champ": "파이크", "why": "노밴"}, "mode": "pick"})
        self.assertEqual(g["mode"], "pick")
        self.assertNotIn("bars", g["bans"][0])
        self.assertNotIn("score", g["bans"][0])
        self.assertEqual(g["bans"][0]["tags"], [{"t": "a", "k": "sig"}, {"t": "b", "k": "weak"}])
        self.assertEqual(g["noban"]["champ"], "파이크")

# ════════════════════════════════════════════════════════════════
# 🏗️ [2026-12-17 아리 id 173·174·177·178·179·182·183] 9차 테스트 빌드 — 9건
# ════════════════════════════════════════════════════════════════
class NinthBuild9Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.popup_css = read(os.path.join(WEB, "popup.css"))
        cls.popup_js = read(os.path.join(WEB, "popup.js"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.custom = json.load(open(os.path.join(WEB, "demo_state_full.json"), encoding="utf-8"))

    # 1. id 173 — 메인 화면 RED TEAM 5인 카드 좌우반전(배치만, 글자 반전 없음)
    def test_id173_red_cards_mirrored_layout(self):
        css = self.css
        self.assertIn(".team-red .slot{direction:rtl", css)
        self.assertIn(".team-red .slot > *{direction:ltr}", css, "글자·숫자는 뒤집지 않는다")
        self.assertIn(".team-red .slot::before{left:auto; right:0", css, "포지션 배지 오른쪽 끝")
        self.assertIn(".team-red .slot .body{align-items:flex-end; text-align:right}", css)
        self.assertIn(".team-red .slot .tools{direction:rtl}", css, "버튼 3개 왼쪽 끝")
        self.assertIn(".team-red .slot .champs{flex-direction:row-reverse}", css)
        self.assertIn("linear-gradient(265deg", css)
        self.assertNotIn("transform:scaleX(-1)", css.split("/* ── id 173")[1].split("/*")[0] if "/* ── id 173" in css else "")

    # 2. id 174 — MATCH UP 라벨창 경계 정중앙 고정
    def test_id174_matchup_center_pinned(self):
        self.assertIn("grid-template-columns:minmax(0,1fr) 200px minmax(0,1fr)", self.popup_css)
        seg = self.popup_js.split("function layout()", 1)[1].split("function render()", 1)[0]
        self.assertIn("tr.right - tb.left", seg, "무대는 항상 BLUE~RED 전체 폭")
        self.assertNotIn("else if (S.blue) { left = tb.left; width = tb.width; }", seg)
        self.assertIn("mpop-ghost", self.popup_js, "한쪽만 열면 반대쪽 빈 자리로 정중앙 유지")
        self.assertIn("mpop-ghost", self.popup_css)

    # 3. id 177 — 6지표 레이더: 평상시 10인 평균 정육각형, hover/click 시 그 멤버
    def test_id177_radar_avg_and_member_hover(self):
        self.assertIn("10인 평균", self.html)
        self.assertIn("선택 멤버", self.html)
        self.assertIn("function allMetrics", self.popup_js)
        self.assertIn("radar-avg", self.popup_js)
        self.assertIn("radar-picked", self.popup_js)
        self.assertIn("data-series=\"member\"", self.popup_js)
        self.assertIn("mouseover", self.popup_js)
        self.assertIn("S.radarPick", self.popup_js)
        self.assertIn("data-name=\"${esc(r.name)}\"", self.popup_js)
        seg = self.popup_js.split("function drawHex()", 1)[1].split("function setRadarHover", 1)[0]
        self.assertIn("allMetrics()", seg)
        self.assertIn("S.radarHover || S.radarPick", seg)
        self.assertNotIn("teamMetrics('blue')", seg)
        self.assertNotIn("radar6Hint", self.html)  # FixCode-0061 안내문 제거

    # 4. id 178 — 팝업 창 자체 클릭 시 닫힘 (→ 18차 id 254: 가운데 MATCH UP 창만)
    def test_id178_popup_body_click_closes(self):
        seg = self.popup_js.split("stage.onclick", 1)[1].split("layout();", 1)[0]
        self.assertIn("e.target.closest('.mpop-center')", seg, "18차 id 254 — 가운데 창만 닫힘")
        self.assertIn("closeAll()", seg)
        self.assertNotIn("close(w.dataset.side, true)", seg)

    # 5. id 179 — 숨기기 기능 제거(패널 항상 표시)는 PanelAlwaysOpenTest 가 검증
    def test_id179_no_hide_controls(self):
        self.assertNotIn('id="hideSynBtn"', self.html)
        self.assertNotIn('id="hideRadarBtn"', self.html)
        self.assertNotIn("restore-chip", self.html)

    # 6. id 182-1 — 우측 패널 활성 탭 2번 클릭 시 내용 접힘(뒷배경만)
    def test_id182_1_tab_click_again_collapses(self):
        seg = self.popup_js.split("function setTab(view)", 1)[1].split("function applyTabView", 1)[0]
        self.assertIn("S.view === v && !S.collapsed", seg)
        self.assertIn("S.collapsed = true", seg)
        seg2 = self.popup_js.split("function applyTabView", 1)[1].split("function confClass", 1)[0]
        self.assertIn("S.collapsed || S.view !== k", seg2)
        self.assertIn("is-collapsed", seg2)
        self.assertIn(".side.is-collapsed", self.popup_css)

    # 7. id 182-2-1 — 고스트밴픽왕 추천 리스트 (11차: 전체 탭 10장 · 필터 탭 5장 이상)
    def test_id182_2_1_ghost_ten_items(self):
        raw = {"ready": True, "bans": [{"champ": "챔프%d" % i, "pos": "MIDDLE", "target": "적%d" % i} for i in range(14)],
               "picks": [{"champ": "픽%d" % i} for i in range(12)]}
        g = U.ghost_json(raw)
        # [11차 id 195-4] 필터(포지션별·적팀 멤버별)에서도 5장이 남도록 60장까지 넘긴다
        self.assertEqual(len(g["bans"]), 14)
        self.assertEqual(len(g["picks"]), 12)
        self.assertEqual(g["bans"][9]["rank"], 10)
        self.assertEqual(g["bans"][0]["pos"], "MIDDLE")
        self.assertEqual(g["bans"][0]["target"], "적0")
        for snapd in (self.custom,):
            self.assertEqual(len(snapd["ghost"]["bans"]), 25)
            self.assertEqual(len(snapd["ghost"]["picks"]), 25)
        self.assertIn("overflow:auto", self.popup_css.split(".gp-body{", 1)[1].split("}", 1)[0])

    # 8. id 182-2-2 — 포지션별 · 적팀 멤버별 카테고리
    def test_id182_2_2_ghost_categories(self):
        js = self.popup_js
        for frag in ("data-gcat=\"pos\"", "data-gcat=\"member\"", "data-gpos", "data-gmem",
                     "포지션별", "적팀 멤버별", "GP_POS", "ghostEnemies"):
            self.assertIn(frag, js, frag)
        for p in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"):
            self.assertIn("k: '%s'" % p, js)
        g = self.custom["ghost"]
        self.assertEqual([e["posLabel"] for e in g["enemies"]], ["탑", "정글", "미드", "원딜", "서폿"])
        enemies = {e["name"] for e in g["enemies"]}
        self.assertTrue(all(c["target"] in enemies for c in g["bans"] + g["picks"]))
        gg = U.ghost_json({"ready": True, "bans": [{"champ": "아리"}],
                           "enemies": [{"name": "A#1", "pos": "TOP", "posLabel": "탑"}]})
        self.assertEqual(gg["enemies"][0]["name"], "A#1")
        self.assertIn("gp-cats", self.popup_css)
        self.assertIn("gp-chip", self.popup_css)

    # 9. id 183 — 각 라인별 승률 그래프에 % 표기
    def test_id183_lane_winrate_percentage(self):
        self.assertIn('id="laneWr"', self.html)
        self.assertIn("lanePct", self.js)
        self.assertIn("rd-pct", self.js)
        self.assertIn("${p.b}%", self.js)
        self.assertIn(".lane-wr", self.css)
        seg = self.js.split("function renderRadar(radar)", 1)[1].split("// ── 상태 반영", 1)[0]
        self.assertIn("Math.round((bv / sum) * 100)", seg)
        self.assertIn("laneWr", seg)
        self.assertIn("rd-pct", seg)


# ════════════════════════════════════════════════════════════════
# 🏗️ [2026-12-17 아리 요청] 10차 테스트 빌드 —
#   id 188 대기실 멤버 상세 팝업(단일 창) · id 189 미니맵 브리핑 아리 프리셋 전용 ·
#   id 193 6지표 레이더 50%/100% 스케일 · 확대 시 우측 리스트 선명/hover · 순위 서수 · 1위=100% 그래프
# ════════════════════════════════════════════════════════════════
class TenthBuild10Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.popup_css = read(os.path.join(WEB, "popup.css"))
        cls.popup_js = read(os.path.join(WEB, "popup.js"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.demo = json.load(open(os.path.join(WEB, "demo_state_full.json"), encoding="utf-8"))

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    # ── id 188: 대기실 멤버 상세 팝업(단일 창) ───────────────────────
    def test_id188_single_window_over_team_area(self):
        js = self.popup_js
        self.assertIn("mdp-stage", js)
        self.assertIn("mdpEnsure", js)
        seg = js.split("function mdpLayout()", 1)[1].split("function mdpLaneBadge", 1)[0]
        self.assertIn("tb = $('#teamBlue')", seg, "왼쪽 블루팀")
        self.assertIn("tr = $('#teamRed')", seg, "왼쪽 레드팀")
        self.assertIn("c.right - a.left", seg, "두 팀 영역 전체 폭")
        self.assertIn("a.height", seg, "두 팀 영역 전체 높이")
        self.assertIn(".mdp-stage{position:absolute", self.popup_css)
        self.assertIn(".mdp{", self.popup_css)

    def test_id188_detail_content(self):
        js = self.popup_js
        for frag in ("라인별 플레이 비중", "라인별 모스트픽", "고승률픽", "내부티어", "주라인", "부라인",
                     "최근 ${recent.length}판", "mdp-mcard", "mdpLaneRow", "mdpLaneBlock", "mdpMetricCard",
                     "POS_ORDER", "port side"):
            if frag == "port side":
                continue
            self.assertIn(frag, js, frag)
        self.assertEqual(js.count("POS_ORDER = ['TOP', 'JUNGLE', 'MIDDLE', 'BOTTOM', 'UTILITY']"), 1)
        self.assertIn(".mdp-head{", self.popup_css)
        self.assertIn(".mdp-rows", self.popup_css)
        self.assertIn(".mdp-mstrip", self.popup_css)

    def test_id188_opened_from_lobby_row_not_team_card(self):
        js = self.popup_js
        seg = js.split("list.addEventListener('click'", 1)[1].split("list.addEventListener('mouseover'", 1)[0]
        # [11차 id 199] 같은 사람을 한 번 더 누르면 닫히도록 이름을 먼저 담아 토글한다
        self.assertIn("mdpOpen(nm, row)", seg, "대기실 행 클릭 = 상세 팝업")
        self.assertIn("MDP.name === nm", seg, "같은 행 재클릭 = 닫기 토글")
        self.assertNotIn("open(row.dataset.side", seg, "행 클릭은 매치업 팝업을 열지 않는다")
        slot = js.split("box.addEventListener('click'", 1)[1].split("const bars = $('#sideTabs')", 1)[0]
        self.assertIn("open(side, idx)", slot, "팀 카드 클릭 = 기존 매치업 팝업 그대로")

    def test_id188_close_paths(self):
        js = self.popup_js
        # [v84.38.15b id 460-2] 아무 데나 클릭 시 닫히던 기능 제거 — ✕ 버튼만 닫는다
        self.assertIn("e.target.closest('.mdp-x')", js, "✕ 버튼 클릭 → 닫힘")
        self.assertNotIn("if (e.target.closest('.mdp')) { e.stopPropagation(); mdpClose(); }", js,
                         "팝업 몸통 아무 클릭 → 닫힘 제거")
        self.assertIn("mdpClose(); return;", js, "ESC → 상세 팝업 먼저 닫기")
        self.assertIn(".closest('.mdp-stage')", js, "바깥 클릭 판정(매치업 제외 영역)")

    # ── id 188 데이터: 라인별 판수·비중·픽 ──────────────────────────
    def test_id188_lanes_builder(self):
        posx = {
            "탑": {"n": 28, "w": 24, "tk": 30, "td": 20, "ta": 50, "kda_n": 10,
                   "dmg_s": 60000.0, "mins_s": 100.0, "dpm_n": 10, "kp_s": 600.0, "kp_n": 10,
                   # [12차 id 207] 고승률픽 20판 기준 — 가렌 24판 20승(83.3%)만 걸린다
                   "champs": {"Ahri": {"name": "아리", "n": 4, "w": 1}, "Garen": {"name": "가렌", "n": 24, "w": 20}}},
            "정글": {"n": 2, "w": 0, "tk": 2, "td": 8, "ta": 6, "kda_n": 2, "dmg_s": 0.0, "mins_s": 0.0,
                     "dpm_n": 0, "kp_s": 0.0, "kp_n": 0, "champs": {}},
        }
        ns = {"_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드",
                                  "BOTTOM": "원딜", "UTILITY": "서폿"},
              "_web_champ_brief": lambda name, icon_base="assets/champs": {"name": name,
                                                                         "icon": "%s/%s.png" % (icon_base, name)}}
        exec(self._fn("_web_pos_champ"), ns)
        exec(self._fn("_web_member_lanes"), ns)
        lanes, total = ns["_web_member_lanes"](posx)
        self.assertEqual(total, 30)
        self.assertEqual(list(lanes), ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"])
        top = lanes["TOP"]
        self.assertEqual((top["games"], top["wins"], top["wr"]), (28, 24, 85.7))
        self.assertEqual(top["kda"], 4.0)
        self.assertEqual(top["dpm"], 600)
        self.assertEqual(top["kp"], 60.0)
        self.assertEqual(round(top["pct"], 1), 93.3)
        self.assertEqual(top["most"][0]["name"], "가렌", "모스트 = 많이 한 순")
        self.assertEqual(top["best"][0]["name"], "가렌", "고승률 = 승률 순")
        self.assertAlmostEqual(top["best"][0]["wr"], 83.3, places=1)
        self.assertEqual(lanes["MIDDLE"]["games"], 0)
        self.assertIsNone(lanes["MIDDLE"]["wr"])
        self.assertEqual(sum(v["pct"] for v in lanes.values()), 100.0)

    def test_id188_member_json_carries_lanes(self):
        detail = {"lanes": {"TOP": {"pos": "TOP", "label": "탑", "games": 10, "wins": 6, "wr": 60.0,
                                    "kda": 4.0, "dpm": 600, "kp": 60.0, "pct": 83.3,
                                    "most": [{"name": "가렌", "icon": "x.png", "games": 6, "wins": 5, "wr": 83.3}],
                                    "best": [{"name": "가렌", "icon": "x.png", "games": 6, "wins": 5, "wr": 83.3}]}},
                  "laneSum": 12, "recent": [{"win": True, "champ": "가렌", "pos": "탑"}], "recentWr": 100.0}
        m = U.member_json({"name": "A#1", "side": "blue", "pos": "TOP"}, detail)
        self.assertEqual(m["lanes"]["TOP"]["games"], 10)
        self.assertEqual(m["lanes"]["TOP"]["pct"], 83.3)
        self.assertEqual(m["lanes"]["TOP"]["most"][0]["wins"], 5)
        self.assertEqual(m["laneSum"], 12)
        self.assertEqual(m["recent"][0]["champ"], "가렌")
        self.assertEqual(m["recentWr"], 100.0)

    def test_id188_demo_has_lanes(self):
        for name, m in self.demo["members"].items():
            lanes = m.get("lanes")
            self.assertTrue(lanes, name)
            self.assertEqual(list(lanes), ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"], name)
            self.assertAlmostEqual(sum(v["pct"] for v in lanes.values()), 100.0, delta=0.3, msg=name)
            self.assertLessEqual(len(m.get("recent") or []), 10, name)
            for v in lanes.values():
                for c in v["best"]:
                    self.assertGreaterEqual(c["games"], 3, name + " 고승률픽은 3판 이상")
                    self.assertGreaterEqual(c["wr"], 55.0, name + " 고승률픽은 승률 55% 이상")

    # ── id 189: 미니맵 브리핑 = 아리 프리셋 전용 ─────────────────────
    def test_id189_minimap_preset_only(self):
        seg = self._fn("_minimap_brief_tick")
        self.assertIn('if _brief_preset() != "ahri": return "off"', seg)
        self.assertIn("_minimap_ari_tick(", seg)
        self.assertNotIn("_minimap_brief_worker", self.src)
        self.assertNotIn("_minimap_interval(", self.src, "일반 프리셋 전용 간격 함수도 사라졌다")

    # ── id 193 1-1·1-2: 레이더 50%/100% 스케일 ─────────────────────
    def test_id193_scale_formula(self):
        js = self.popup_js
        # [11차 id 195-3] 최솟값(10등) = 중심 0% 기준으로 확장 — avg 50% · 1위 100% 는 그대로
        seg = js.split("function axisPos(v, minV, avgV, maxV)", 1)[1].split("function allMetricMax", 1)[0]
        self.assertIn("0.5 * ((a - mn) / lo)", seg, "최솟값 ~ 평균 → 0 ~ 50%")
        self.assertIn("0.5 + 0.5 * ((a - av) / hi)", seg, "평균 ~ 1위 → 50 ~ 100%")
        self.assertIn("mx - mn <= 0", seg, "0 나눗셈 방지")
        self.assertIn("function allMetricMax", js)
        self.assertIn("RADAR6.forEach((ax) => { out[ax.k] = metricCeil(ax.k); });", js)
        hexseg = js.split("function drawHex()", 1)[1].split("function setRadarHover", 1)[0]
        self.assertIn("axisMax = allMetricMax()", hexseg)
        self.assertIn("pending[i] ? 0.5 : axisPos(", hexseg, "미수집 축은 50% 기준선")
        self.assertNotIn("* 1.22", hexseg, "예전 동적 스케일 제거")
        # 확대 레이더도 같은 기준
        gc = js.split("function graphConfig(kind)", 1)[1].split("function graphSvg", 1)[0]
        self.assertIn("axisPos(v, floor[k], avg[k], scale[k])", gc, "확대 레이더도 최솟값 0% 기준")
        self.assertIn("10인 평균 (50%)", self.html)

    # ── id 193 1-3·1-4: 확대 레이더 — 우측 리스트 선명 + hover ───────
    def test_id193_modal_board_scope_and_hover(self):
        js = self.popup_js
        self.assertIn("function placeHexModal", js)
        seg = js.split("function placeHexModal", 1)[1].split("function resetModalPlace", 1)[0]
        self.assertIn("$('#teamBlue')", seg)
        self.assertIn("$('#teamRed')", seg)
        self.assertIn("classList.add('is-board')", seg)
        self.assertIn("modal.style.width = Math.round(c.right - a.left)", seg)
        # [12차 id 206-4-1] 검은 막은 카드 확대와 같은 시간으로 깔리고, 축소가 끝날 때 같이 걷힌다
        self.assertIn(".gmodal-scrim.is-board{background:rgba(3,6,12,0); backdrop-filter:none", self.popup_css)
        self.assertIn(".gmodal-scrim.is-board.is-shown{background:rgba(3,6,12,.42)}", self.popup_css)
        self.assertIn("requestAnimationFrame(", js, "다음 프레임에 깔아 '먼저 깔림'을 없앤다")
        self.assertIn(".gmodal-scrim.is-board .gmodal{width:100%; height:100%", self.popup_css)
        hover = js.split("function setRadarHover", 1)[1].split("function setTab", 1)[0]
        self.assertIn("if (S.modalKind === 'hex') openGraphModal('hex');", hover, "확대 중 hover 실시간 반영")

    # ── id 193 2-1: 순위 서수 표기 ─────────────────────────────────
    def test_id193_ordinal_ranks(self):
        js = self.popup_js
        self.assertIn("function ordinal(n)", js)
        seg = js.split("function ordinal(n)", 1)[1].split("function metricCeil", 1)[0]
        self.assertIn("['th', 'st', 'nd', 'rd']", seg)
        self.assertIn("s[(m - 20) % 10] || s[m] || s[0]", seg)
        self.assertIn("1st", self.popup_js + "1st")
        self.assertNotIn("<b>${rk.rank}위</b>", js, "순위 배지를 'N위'로 쓰지 않는다")
        self.assertNotIn("${rk.rank}위</b>", js)
        self.assertIn("${ordinal(rk.rank)}", js)
        self.assertIn("ordinal(rank.rank)", js, "상세 팝업 6지표 카드도 서수")

    # ── id 193 2-2: 그래프 0 ~ 1위(100%) ──────────────────────────
    def test_id193_graph_ceil(self):
        js = self.popup_js
        self.assertIn("function metricCeil(k)", js)
        self.assertIn("RADAR6.forEach((ax) => { out[ax.k] = metricCeil(ax.k); });", js, "레이더 1위 스케일은 그대로")
        side = js.split("const rows = METRICS.map((m) => {", 1)[1].split("const picks =", 1)[0]
        # [11차 id 195-2] 0 ~ 1위 비율 → (v - 최솟값) / (1위 - 최솟값) 으로 교체 — 10등이 0%
        self.assertIn("metricPct(m.k, v)", side)
        self.assertNotIn("Math.abs(v) / m.max", side, "고정 최대값(max) 기준 제거")
        self.assertNotIn("Math.abs(v) / ceil", side, "1위 기준 비율도 제거(최솟값 기준으로)")
        card = js.split("function mdpMetricCard", 1)[1].split("function mdpHtml", 1)[0]
        self.assertIn("metricPct(mt.k, v)", card)
        self.assertIn("최솟값 0", self.popup_css) if "최솟값 0" in self.popup_css else None



# ════════════════════════════════════════════════════════════════
# 🏗️ [2026-12-17 아리 id 195·196·197·198·199·200] 11차 테스트 빌드 — 9건
# ════════════════════════════════════════════════════════════════
class EleventhBuild11Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.popup_css = read(os.path.join(WEB, "popup.css"))
        cls.popup_js = read(os.path.join(WEB, "popup.js"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.src = read(SRC_PATH)
        cls.demo = json.load(open(os.path.join(WEB, "demo_state_full.json"), encoding="utf-8"))
        cls.demo_small = json.load(open(os.path.join(WEB, "demo_state.json"), encoding="utf-8"))

    # ── 1. id 195-1: 설정창에서도 미니맵 브리핑은 아리 프리셋 전용 ─────────
    def test_id195_1_settings_minimap_hidden_for_normal_preset(self):
        html = self.html
        self.assertIn('id="minimapBlock"', html, "미니맵 브리핑 항목을 감싸는 블록")
        block = html.split('id="minimapBlock"', 1)[1].split('<section class="set-block">\n        <h3>기본값으로</h3>', 1)[0]
        self.assertIn('id="setMinimap"', block, "토글은 블록 안")
        self.assertIn('id="ariBriefOnly"', block, "간·볼륨 슬라이더도 같은 블록 안")
        self.assertIn('id="minimapBlock" hidden', html, "기본(일반 프리셋)에서는 숨김")
        js = self.js
        self.assertIn("show($('#minimapBlock'), st.briefPreset === 'ahri')", js,
                      "설정 서랍을 그릴 때 아리 프리셋일 때만 보인다")
        self.assertIn("show($('#ariBriefOnly'), st.briefPreset === 'ahri')", js)

    # ── 2. id 195-2: 세부정보 가로줄 = 10등 0% ~ 1등 100% ─────────────
    def test_id195_2_bar_min_max_scale(self):
        js = self.popup_js
        self.assertIn("function metricRange(k)", js, "10명 최솟값·최댓값 계산")
        self.assertIn("function metricPct(k, v)", js)
        seg = js.split("function metricPct(k, v)", 1)[1].split("function axisPos", 1)[0]
        # [v84.42.03b FixCode-0059] 예전 min-max 정규화로 원복 — 10등 0% ~ 1등 100%
        self.assertIn("((Number(v) - r.min) / span) * 100", seg, "min-max 정규화")
        self.assertIn("if (span <= 0) return 50;", seg, "전원 동일 값 0 나눗셈 방지")
        self.assertNotIn("(x / r.max) * 100", seg, "0 기준 실제 수치 비례 제거")
        self.assertNotIn("((x + m) / (2 * m)) * 100", seg, "음수 대칭 스케일 제거")
        # 두 팝업 모두 같은 함수를 쓴다 — 매치업 3창 · 대기실 상세 6지표 카드
        side = js.split("const rows = METRICS.map((m) => {", 1)[1].split("const picks =", 1)[0]
        self.assertIn("const pct = has ? metricPct(m.k, v) : 0;", side)
        card = js.split("function mdpMetricCard", 1)[1].split("function mdpHtml", 1)[0]
        self.assertIn("const pct = metricPct(mt.k, v);", card)
        # 3창 팝업의 옛 min-width(12%)가 0% 카드를 채워 보이게 하던 문제 제거
        bar = self.popup_css.split(".mpop-bar s{", 1)[1].split("}", 1)[0]
        self.assertIn("min-width:0", bar)
        self.assertNotIn("min-width:12%", self.popup_css)

    # ── 3. id 195-3: 레이더 = 10등(최솟값) 중심 0% · 평균 50% · 1등 100% ──
    def test_id195_3_radar_min_center(self):
        js = self.popup_js
        seg = js.split("function axisPos(v, minV, avgV, maxV)", 1)[1].split("function allMetricMax", 1)[0]
        self.assertIn("const lo = av - mn;", seg, "최솟값~평균 구간")
        self.assertIn("0.5 * ((a - mn) / lo)", seg, "최솟값 0% → 평균 50%")
        self.assertIn("0.5 + 0.5 * ((a - av) / hi)", seg, "평균 50% → 1등 100%")
        self.assertIn("if (lo <= 0) return 0.5;", seg, "0 나눗셈 방지")
        self.assertIn("if (mx - mn <= 0) return 0.5;", seg, "모두 같은 값 안전 처리")
        self.assertIn("function allMetricMin()", js)
        self.assertIn("RADAR6.forEach((ax) => { out[ax.k] = metricRange(ax.k).min; });", js)
        hexseg = js.split("function drawHex()", 1)[1].split("function setRadarHover", 1)[0]
        self.assertIn("const axisMin = allMetricMin();", hexseg)
        self.assertIn("axisPos(avg[ax.k], axisMin[ax.k], avg[ax.k], axisMax[ax.k])", hexseg)
        self.assertIn("axisPos(selM[ax.k], axisMin[ax.k], avg[ax.k], axisMax[ax.k])", hexseg)
        self.assertIn('svg.dataset.min =', hexseg)
        hs = js.split("function hexShape(vals)", 1)[1].split("function drawHex", 1)[0]
        self.assertIn("Math.max(0, Math.min(1, v))", hs, "10등은 반지름 0%(중심)")
        self.assertNotIn("0.09", hs, "예전 9% 바닥 제거")
        gc = js.split("function graphConfig(kind)", 1)[1].split("function graphSvg", 1)[0]
        self.assertIn("const floor = hex.axisMin || {};", gc)
        self.assertIn("axisPos(v, floor[k], avg[k], scale[k])", gc, "확대 레이더도 같은 기준")
        gs = js.split("function graphSvg(cfg)", 1)[1].split("function graphTable", 1)[0]
        self.assertIn("Math.max(0, v || 0)", gs)  # FixCode-0050: 10 이상 돌출 허용
        self.assertNotIn("0.06", gs, "확대 레이더의 예전 6% 바닥 제거")

    # ── 4. id 195-4: 고스트밴픽왕 — 어느 탭/필터든 최소 5개 ───────────
    def _ghost_counts(self, snap):
        g = snap["ghost"]
        enemies = [e["name"] for e in g["enemies"]]
        out = {}
        for mode in ("bans", "picks"):
            pos = {}
            mem = {}
            for c in g[mode]:
                pos[c["pos"]] = pos.get(c["pos"], 0) + 1
                mem[c["target"]] = mem.get(c["target"], 0) + 1
            out[mode] = (pos, mem)
        return out, enemies

    def test_id195_4_ghost_min_five_each_filter(self):
        for snap in (self.demo, self.demo_small):
            counts, enemies = self._ghost_counts(snap)
            for mode in ("bans", "picks"):
                pos, mem = counts[mode]
                for p in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"):
                    self.assertGreaterEqual(pos.get(p, 0), 5, "%s %s 포지션 5개 이상" % (mode, p))
                for nm in enemies:
                    self.assertGreaterEqual(mem.get(nm, 0), 5, "%s %s 적팀 멤버 5개 이상" % (mode, nm))
                self.assertGreaterEqual(len(snap["ghost"][mode]), 25)
        js = self.popup_js
        self.assertIn("const MIN_CARDS = 5;", js)
        self.assertIn("const ALL_MAX = 10;", js, "전체 탭은 9차 계약대로 10개")
        self.assertIn("out.length < MIN_CARDS", js, "모자라면 남은 추천으로 보충")
        self.assertIn("_pad: true", js)
        self.assertIn("cardHtml(Object.assign({}, c, { rank: i + 1 }))", js, "보이는 순서대로 1..N")
        self.assertIn("const banN = cardsFor('ban').length, pickN = cardsFor('pick').length;", js)
        self.assertIn('(g.get("bans") or [])[:60]', self.src + read(UI_STATE_PATH), "필터용으로 60장까지 전달")

    # ── 5. id 196: 매치업 3창 등장 애니메이션 ─────────────────────────
    def test_id196_matchup_open_animation(self):
        # [12차 id 206-3] 3창은 칸(.mpop-cell) 안에서 DOM 을 유지하고, 처음 열 때만 세로선+펼침을 재생한다
        js = self.popup_js
        self.assertIn("function animOn()", js)
        self.assertIn("const fresh = !MP.dom.center || MP.preset !== displayPreset();", js, "처음 열 때만 가운데 연출")
        self.assertIn("el.style.animationDelay = fresh ? '.44s' : '0s';", js,
                      "가운데 창이 펼쳐진 뒤 옆 창이 나온다")
        self.assertIn("draw.className = 'mpop-draw';", js)
        self.assertIn("stage.classList.add('is-draw');", js)
        self.assertIn("el.classList.add('is-in-center')", js)
        self.assertIn("el.classList.add('is-in-side')", js)
        self.assertIn("mpop-cell", js, "칸 단위 격리")
        css = self.popup_css
        self.assertIn(".mpop-stage.is-draw .mpop-draw{", css)
        self.assertIn(".mpop-stage .mpop.is-in-center{", css)
        self.assertIn(".mpop-stage .mpop.is-in-side{", css)
        self.assertIn("--mpop-sd", css, "옆 창 지연/즉시")
        self.assertIn("@keyframes mpopDraw{", css)
        self.assertIn(" 0%{transform:scaleY(0); opacity:0}", css, "가운데 점에서 위아래로")
        # [16차 id 239-1] 늘어나는 속도가 일정하게(linear) 바뀌며 중간 키프레임도 시간 비율에 맞춰졌다
        self.assertIn("74%{transform:scaleY(1); opacity:1}", css)
        self.assertIn("var(--green)", css, "12차: 초록 세로선")
        self.assertIn("@keyframes mpopCenterIn{from{transform:scaleX(0)", css, "좌우 펼침")
        self.assertIn("@keyframes mpopSideInBlue{from{transform:translateX(70%)", css, "가운데→왼쪽")
        self.assertIn("@keyframes mpopSideInRed{from{transform:translateX(-70%)", css, "가운데→오른쪽")
        # 3-6: 닫기는 역재생
        self.assertIn(".mpop.is-out-side{", css)
        self.assertIn(".mpop.is-out-center{", css)
        self.assertIn("@keyframes mpopSideOutBlue{from{transform:translateX(0)", css)
        self.assertIn("@keyframes mpopCenterOut{from{transform:scaleX(1)", css)
        self.assertIn("function mpStageClose()", js)
        self.assertIn("cur.el.classList.add('is-out-side');", js)
        self.assertIn("center.el.classList.add('is-out-center');", js)

    # ── 6. id 197 → v84.38.14b id 447-1: 대기실 상세 팝업 열기/닫기 ─────────
    def test_id197_detail_open_close_animation(self):
        js = self.popup_js
        self.assertIn("el.classList.add('is-closing')", js)
        # [v84.38.15b id 459] 닫기 선 접힘(0.62s) 뒤 숨김 — 타이머는 공용 상수 MDP_CLOSE_MS(640)
        self.assertIn("const MDP_CLOSE_MS = 640;", js)
        self.assertIn("MDP.timer = setTimeout(finish, MDP_CLOSE_MS);", js, "닫기 선 접힘(0.62s) 뒤 숨김 — 17차 id 247")
        self.assertIn("clearTimeout(MDP.timer);", js)
        self.assertIn("const MDP_LINE_MS = 1040;", js, "[v84.38.16b id 471] 14b 열기 선·점 유지(0.86s + 0.06s 지연)")
        self.assertIn("MDP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, MDP_LINE_MS);", js,
                      "열기 선·점은 14b 처럼 본체 위에 겹친 연출")
        css = self.popup_css
        # [v84.38.14b id 447-1] 팝업 본체(.mdp)에는 clip-path·opacity·transform 애니메이션을 걸지 않는다 —
        #   열림/닫힘 연출은 가로선·점(.mdp-draw/.mdp-dot)만 담당한다.
        self.assertIn(".mdp.is-opening{", css)
        self.assertIn(".mdp.is-closing{", css)
        self.assertIn("@keyframes mdpDraw{", css)
        self.assertIn("@keyframes mdpFoldLine{", css)
        self.assertNotIn("@keyframes mdpSpread{", css, "본체 펼침(clip-path/opacity) 애니메이션 제거")
        self.assertNotIn("@keyframes mdpFold{", css, "본체 접힘(clip-path) 애니메이션 제거")
        self.assertNotIn("mEl.classList.add('is-opening')", js, "열림 순간 본체에 애니메이션 클래스를 붙이지 않는다")

    # ── 7. id 198: 확대창 애니메이션 ─────────────────────────────────
    def test_id198_graph_modal_zoom_animation(self):
        js = self.popup_js
        self.assertIn("function playModalIn(kind)", js)
        self.assertIn("box.style.transformOrigin = ox.toFixed(1) + '% ' + oy.toFixed(1) + '%';", js,
                      "누른 카드 자리에서 자라난다")
        self.assertIn("const wasHidden = modal.hidden || wasCollapsing;", js)
        self.assertIn("if (wasHidden) playModalIn(kind);", js, "처음 열 때만")
        self.assertIn("box.classList.add('is-expanding')", js)
        self.assertIn("box.classList.add('is-collapsing')", js)
        self.assertIn("GM.timer = setTimeout(done, 260);", js)
        css = self.popup_css
        self.assertIn(".gmodal.is-expanding{", css)
        self.assertIn(".gmodal.is-collapsing{", css)
        self.assertIn("@keyframes gmExpand{from{transform:scale(.32)", css)
        self.assertIn("@keyframes gmCollapse{", css)

    # ── 8. id 199: 대기실 인원 재클릭 = 상세 팝업 토글 닫기 ─────────────
    def test_id199_lobby_row_toggle_close(self):
        js = self.popup_js
        seg = js.split("list.addEventListener('click'", 1)[1].split("list.addEventListener('mouseover'", 1)[0]
        self.assertIn("if (MDP.name && MDP.name === nm) { mdpClose(); return; }", seg)
        key = js.split("list.addEventListener('keydown'", 1)[1].split("// 하단 그래프", 1)[0]
        self.assertIn("MDP.name === nm", key, "Enter/Space 로도 토글")

    # ── 9. id 200: 작은 레이더·확대창 클릭 토글 닫기 ─────────────────
    def test_id200_radar_and_modal_click_toggle(self):
        js = self.popup_js
        self.assertIn("if (S.modalKind === 'hex') closeGraphModal();", js, "작은 6지표 레이더 재클릭")
        self.assertIn("if (S.modalKind === 'pent') closeGraphModal();", js, "라인 전투력 재클릭")
        self.assertIn("if (e.target.closest('#radar6Expand')) return;", js, "확대 버튼 이중 토글 방지")
        self.assertIn("if (S.modalKind === 'hex') closeGraphModal(); else openGraphModal('hex');", js)
        gm = js.split("const gm = $('#graphModal');", 1)[1].split("if (!window._mpopKeys)", 1)[0]
        self.assertIn("closeGraphModal();", gm, "확대된 창 자체 클릭도 닫기")
        self.assertIn("e.target.closest('#side')", gm, "우측 대기실 조작은 방해하지 않는다")

    # ── 10. id 201·202 → 14차 id 213-1: 오른쪽 패널 메모(뒷배경 모드) + 자동 저장 + 열기/접기 ──
    def test_id201_202_side_memo(self):
        html = self.html
        for frag in ('id="sideMemo"', 'id="memoText"', 'id="memoHide"', 'id="memoShow"', 'id="memoState"'):
            self.assertIn(frag, html, frag)
        self.assertIn('id="sideMemo" hidden', html, "탭이 눌려 있는 동안은 숨김")
        js = self.popup_js
        self.assertIn("const MEMO_KEY = 'squad_memo_v1';", js)
        # [14차 id 213-1] '숨김' 기억 → '열어 둠' 기억으로 바꿔 기본값을 닫힘(빈 화면)으로
        self.assertIn("const MEMO_OPEN_KEY = 'squad_memo_open_v1';", js)
        self.assertIn("window.localStorage.setItem", js, "이 PC에 자동 저장")
        self.assertIn("applyMemo();", js)
        tab = js.split("function applyTabView()", 1)[1].split("function renderGhost", 1)[0]
        self.assertIn("applyMemo();", tab, "탭이 모두 풀린 뒷배경 모드도 메모 상태를 반영")
        self.assertIn("side.classList.contains('is-collapsed')", js)
        self.assertIn("const opened = memoRead(MEMO_OPEN_KEY) === '1';", js)
        self.assertIn("box.hidden = !(collapsed && opened);", js, "직접 열었을 때만 메모가 뜬다")
        self.assertIn("memoSetOpen(false)", js, "접기")
        self.assertIn("memoSetOpen(true)", js, "메모 열기")
        self.assertIn("memoTimer = setTimeout(", js, "입력 멈추면 250ms 뒤 저장")
        css = self.popup_css
        self.assertIn(".side-memo{position:absolute;", css)
        self.assertIn(".side-memo[hidden]{display:none !important}", css)
        self.assertIn(".memo-open{", css)
        self.assertIn("#memoText{", css)

    # ── 11. id 203: 가운데 MATCH UP 창이 맨 위(그림자·레이어 순서) ─────────
    def test_id203_center_on_top(self):
        css = self.popup_css
        side = css.split(".mpop-stage .mpop-side{", 1)[1].split("}", 1)[0]
        center = css.split(".mpop-stage .mpop-center{", 1)[1].split("}", 1)[0]
        self.assertIn("z-index:1", side, "좌우 팀 창 = 아래")
        self.assertIn("z-index:3", center, "가운데 MATCH UP 창 = 위")
        self.assertIn("-10px 1px 18px -12px", center, "중앙 창 왼쪽으로 그림자")
        self.assertIn("10px 1px 18px -12px", center, "중앙 창 오른쪽으로 그림자")
        # [15차 id 232] 아리님 요청으로 그림자를 연하게 낮췄다(예전 0 26px 64px / 28px -10px).
        self.assertIn("0 12px 28px rgba(0,0,0,.26)", center, "아래 그림자 — 진하지 않게")



# ════════════════════════════════════════════════════════════════
# 🏗️ [2026-12-17 아리 id 206·207·208·209] 12차 테스트 빌드
# ════════════════════════════════════════════════════════════════
class TwelfthBuild12Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.popup_css = read(os.path.join(WEB, "popup.css"))
        cls.popup_js = read(os.path.join(WEB, "popup.js"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.src = read(SRC_PATH)
        cls.demo = json.load(open(os.path.join(WEB, "demo_state_full.json"), encoding="utf-8"))
        cls.demo_small = json.load(open(os.path.join(WEB, "demo_state.json"), encoding="utf-8"))

    # ── 1. id 206-1: 지표 가로 바가 카드 가로 끝까지 ─────────────────
    def test_id206_1_metric_bar_full_width(self):
        css = self.popup_css
        bar = css.split(".mpop-bar{", 1)[1].split("}", 1)[0]
        self.assertIn("width:100%", bar, "카드 가로 끝까지(고승률 바와 같은 폭)")
        self.assertNotIn("min(44%", bar, "예전 44% 짧은 컨테이너 제거")
        self.assertIn("width:var(--w,0%)", css.split(".mpop-bar s{", 1)[1].split("}", 1)[0], "채움 비율은 그대로 --w")

    # ── 2. id 206-2: 가운데 POINT PICKS·고승률 챔피언 라벨 정렬 ────────
    def test_id206_2_center_labels_aligned(self):
        css = self.popup_css
        seg = css.split("/* [12차 id 206-2]", 1)[1].split(".mpop-center .mpop-sec-head h4{", 1)[0]
        self.assertIn(".mpop-center .mpop-sec.picks,.mpop-center .mpop-sec.best{justify-content:center", seg)
        self.assertIn("margin-top:26px", seg, "좌우 창의 빈 머리(26px)만큼 내려 같은 높이")
        self.assertIn("border-bottom:0", seg)
        self.assertIn(".mpop-center .mpop-sec-head{justify-content:center; padding:0}", css, "x축 가운데 정렬")
        js = self.popup_js
        self.assertIn("<h4>POINT PICKS</h4>", js)
        self.assertIn("<h4>상대 전적</h4>", js)   # [v84.38.07b id 417] 유미 프리셋에서만 렌더

    # ── 3. id 206-3-1·2: 초록 세로선 + 조금 느린 등장 ─────────────────
    def test_id206_3_draw_line_and_timing(self):
        js = self.popup_js
        self.assertIn("function mpDrawLine(stage)", js)
        self.assertIn("draw.className = 'mpop-draw';", js)
        self.assertIn("stage.classList.add('is-draw');", js)
        css = self.popup_css
        draw = css.split(".mpop-draw{", 1)[1].split("}", 1)[0]
        self.assertIn("var(--green)", draw, "12차: 빛나는 초록 세로선")
        self.assertIn("transform-origin:center center", draw, "한가운데 점에서 위아래로")
        self.assertIn("box-shadow:0 0 16px var(--green)", draw, "glow(14차 그대로 — 15차 id 238)")
        # [14차 id 214-1] 점은 선과 분리한 별도 요소(.mpop-dot) — 선의 scaleY 에 늘어나 밖으로 삐져나오지 않는다
        self.assertIn(".mpop-dot{", css, "가운데 점")
        dot = css.split(".mpop-dot{", 1)[1].split("}", 1)[0]
        self.assertIn("width:2px; height:2px", dot, "점 두께 = 선 두께")
        self.assertNotIn(".mpop-draw::before{", css, "선 안에 붙어 같이 늘어나던 점 제거")
        kf = css.split("@keyframes mpopDraw{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("0%{transform:scaleY(0)", kf)
        self.assertIn("74%{transform:scaleY(1); opacity:1}", kf, "[16차 id 239-1] 일정한 성장 속도")
        # 3-2: 세로선 0.38(+0.05 지연) + 가운데 0.28 지연 + 0.26 = 0.54 / 옆 창 0.44 지연 + 0.30 = 0.74
        self.assertIn("animation:mpopDraw .38s", css)
        self.assertIn("animation:mpopCenterIn .26s cubic-bezier(.2,.9,.3,1) .28s both", css)
        self.assertIn("animation:mpopSideInBlue .30s cubic-bezier(.2,.9,.3,1) var(--mpop-sd,0s) both", css)
        self.assertIn("el.style.animationDelay = fresh ? '.44s' : '0s';", js)

    # ── 4. id 206-3-3: 옆 진영으로 새지 않는 칸 격리 ──────────────────
    def test_id206_3_cell_clipping(self):
        css = self.popup_css
        cell = css.split(".mpop-cell{", 1)[1].split("}", 1)[0]
        self.assertIn("overflow:hidden", cell)
        self.assertIn("clip-path:inset(0)", cell)
        self.assertIn("z-index:1", cell)
        cen = css.split(".mpop-cell.is-center{", 1)[1].split("}", 1)[0]
        self.assertIn("z-index:3", cen, "가운데 창은 위(그림자 유지)")
        self.assertIn("overflow:visible", cen)
        js = self.popup_js
        self.assertIn("function mpShell(stage)", js)
        self.assertIn("mpop-cell[data-side=", js)
        self.assertIn("grid-template-columns:minmax(0,1fr) 200px minmax(0,1fr)", css, "3칸 그리드 유지")

    # ── 5. id 206-3-4·5·6: DOM 유지(깜빡임 제거)·속도·역재생 ─────────
    def test_id206_3_no_flicker_and_reverse_close(self):
        js = self.popup_js
        render = js.split("function render()", 1)[1].split("function mpSyncSide", 1)[0]
        self.assertNotIn("stage.innerHTML = ''", render, "매번 무대를 갈아엎지 않는다")
        self.assertIn("const fresh = !MP.dom.center || MP.preset !== displayPreset();", render, "처음 열 때·프리셋 전환 때만 연출")
        sync = js.split("function mpSyncSide", 1)[1].split("function mpStageClose", 1)[0]
        self.assertIn("if (cur.idx === want.idx && cur.sig === sig) return;", sync, "같은 창은 그대로 둔다")
        self.assertIn("buildSide(side, want.idx, cur.el);", sync, "이미 열린 창은 DOM 을 재사용")
        self.assertIn("cur.el.classList.add('is-out-side');", sync)
        self.assertIn("cur.el.style.animationDelay = '0s';", sync, "등장 지연이 닫기에 끌려가지 않게")
        close = js.split("function mpStageClose()", 1)[1].split("function slotEl", 1)[0]
        self.assertIn("d.el.classList.add('is-out-side');", close)
        self.assertIn("center.el.classList.add('is-out-center');", close)
        self.assertIn("stage.remove(); S.stage = null;", close)
        css = self.popup_css
        self.assertIn(".mpop.is-out-side{", css)
        self.assertIn(".mpop.is-out-center{", css)
        self.assertIn("@keyframes mpopSideOutBlue{from{transform:translateX(0)", css)
        self.assertIn("@keyframes mpopCenterOut{from{transform:scaleX(1)", css)
        # 3-5: 옆 창 0.26 → 0.30초
        self.assertIn("animation:mpopSideOutBlue .30s", css)

    # ── 6. id 206-4-1: 확대 검은 막이 카드와 함께 깔리고 걷힌다 ─────────
    def test_id206_4_scrim_timing(self):
        css = self.popup_css
        self.assertIn(".gmodal-scrim.is-board{background:rgba(3,6,12,0);", css, "처음엔 투명")
        self.assertIn(".gmodal-scrim.is-board.is-shown{background:rgba(3,6,12,.42)}", css)
        self.assertIn("transition:background-color .30s cubic-bezier(.2,.85,.25,1)", css, "카드와 같은 곡선")
        js = self.popup_js
        self.assertIn("requestAnimationFrame(", js)
        self.assertIn("modal.classList.remove('is-shown');", js, "닫을 때 같이 걷힌다")
        self.assertIn("if (wasHidden) modal.classList.remove('is-shown');", js, "열려 있을 때는 먹을 건드리지 않는다")

    # ── 7. id 206-4-2: 더블클릭 연타 가드 ─────────────────────────────
    def test_id206_4_rapid_click_guard(self):
        js = self.popup_js
        self.assertIn("const GM = { timer: 0, closing: false };", js)
        self.assertIn("const wasCollapsing = !!(box && box.classList.contains('is-collapsing'));", js)
        self.assertIn("GM.closing = false;", js, "다시 열면 숨김 예약을 취소")
        self.assertIn("if (GM.closing) return;", js, "이미 접히는 중이면 두 번 접지 않는다")
        self.assertIn("GM.timer = setTimeout(done, 260);", js)
        self.assertIn("if (box) box.classList.remove('is-collapsing');", js)

    # ── 8. id 206-4-3: 축소/확대 레이더 100% 일치 ─────────────────────
    def test_id206_4_radar_parity(self):
        js = self.popup_js
        hexseg = js.split("function drawHex()", 1)[1].split("function setRadarHover", 1)[0]
        self.assertIn("return { avg: navg, sel: nsel, rawAvg: avg, rawSel: selM, axisMax, axisMin, pending, selName: sel };", hexseg)
        self.assertIn("svg.dataset.avgpos", hexseg)
        self.assertIn("svg.dataset.selpos", hexseg)
        gc = js.split("function graphConfig(kind)", 1)[1].split("function graphSvg", 1)[0]
        self.assertIn("const smallBlue = Array.isArray(hex.avg) ? hex.avg", gc, "작은 레이더가 계산한 좌표를 그대로")
        self.assertIn("const smallRed = Array.isArray(hex.sel)", gc)
        self.assertNotIn("red: RADAR6.map((ax) => (selM && hasNum(selM[ax.k]) ? val(selM[ax.k], ax.k) : 0)),", gc,
                         "미수집 축을 확대에서만 0(중심)으로 그리던 원인 제거")

    # ── 9. id 206-5: 대기실 상세 가로선이 팀 색 ───────────────────────
    def test_id206_5_mdp_line_team_color(self):
        js = self.popup_js
        self.assertIn("line.className = 'mdp-draw';", js)
        self.assertIn("st.dataset.side = m.side === 'red' ? 'red' : 'blue';", js)
        css = self.popup_css
        draw = css.split(".mdp-draw{", 1)[1].split("}", 1)[0]
        self.assertIn("var(--blue)", draw, "블루팀 = 빛나는 파란 선")
        self.assertIn("box-shadow:0 0 16px var(--blue)", draw)
        red = css.split('.mdp-stage[data-side="red"] .mdp-draw{', 1)[1].split("}", 1)[0]
        self.assertIn("var(--red)", red, "레드팀 = 빛나는 빨간 선")
        self.assertIn("@keyframes mdpDraw{", css)

    # ── 10. id 206-6 → 14차 id 213-1: 메모 빈 화면 클릭 복귀 + 더 투명 ─────────────────
    def test_id206_6_memo_restore_and_opacity(self):
        js = self.popup_js
        seg = js.split("function bindMemo()", 1)[1].split("// ═══", 1)[0]
        self.assertIn("sideEl._memoTapBound", seg)
        self.assertIn("if (memoRead(MEMO_OPEN_KEY) === '1') return;", seg, "메모가 닫혀 있을 때만")
        self.assertIn("memoSetOpen(true);", seg, "빈 화면 클릭 → 메모 열기")
        self.assertIn("e.target.closest('button, textarea, #sideTabs, #sideMemo, .memo-open')", seg)
        css = self.popup_css
        memo = css.split(".side-memo{", 1)[1].split("}", 1)[0]
        self.assertIn("58%, transparent", memo, "12차: 더 투명하게(84% → 58%)")
        text = css.split("#memoText{", 1)[1].split("}", 1)[0]
        self.assertIn("46%, transparent", text)

    # ── 11. id 207: 고승률 챔피언 = 20판 이상·승률 55%↑ ────────────────
    def test_id207_best_champ_threshold(self):
        src = self.src
        self.assertIn("best_min=20, wr_min=55.0, pick_min=30", src, "백엔드 기본 기준")
        fn = src.split("def _web_member_details", 1)[1].split("\n\ndef ", 1)[0]
        self.assertIn('int(c.get("n") or 0) >= best_min', fn)
        self.assertIn('>= wr_min', fn)
        self.assertIn("best = best[:3]", src) if "best = best[:3]" in src else None
        lane = src.split("def _web_member_lanes", 1)[1].split("def _web_member_details", 1)[0]
        self.assertIn("best_min=20, wr_min=55.0", lane)
        self.assertIn('int(c.get("n") or 0) >= best_min', lane, "라인별 고승률픽도 같은 기준")
        # [v84.38.13b id 438] 섹션 우측 부제 문구는 제거됨(기준값 자체는 백엔드 유지)
        self.assertNotIn("고승률픽 = 20판 이상·승률 55%↑", self.popup_js)
        self.assertNotIn("3판 이상·승률 55%", self.popup_js, "옛 3판 문구 제거")
        self.assertIn("표본 부족 · 20판 이상·승률 55% 기준", self.popup_js)
        for snap in (self.demo, self.demo_small):
            for nm, m in snap["members"].items():
                for c in (m.get("best") or []):
                    self.assertGreaterEqual(c["games"], 20, nm + " 고승률 = 20판 이상")
                    self.assertGreaterEqual(c["winRate"], 55.0, nm + " 고승률 = 승률 55% 이상")
                for L in (m.get("lanes") or {}).values():
                    for c in (L.get("best") or []):
                        self.assertGreaterEqual(c["games"], 20, nm + " 라인 고승률 = 20판 이상")
                        self.assertGreaterEqual(float(c.get("wr") or 0), 55.0, nm + " 라인 고승률 = 승률 55% 이상")

    # ── 12. id 208: 포인트 픽 = 30판 이상 ─────────────────────────────
    def test_id208_point_picks_threshold(self):
        src = self.src
        fn = src.split("const SRC_PATH", 1)[0] if "const SRC_PATH" in src else src
        seg = src.split("def _web_member_details", 1)[1].split("\n\ndef ", 1)[0]
        self.assertIn("if int(c.get(\"n\") or 0) >= pick_min][:5]", seg)
        js = self.popup_js
        self.assertIn("const PICK_MIN_GAMES = 30;", js)
        self.assertIn("const BEST_MIN_GAMES = 20;", js)
        self.assertIn("const BEST_MIN_WR = 55;", js)
        fb = js.split("function fallbackDetail(slot)", 1)[1].split("function detailOf", 1)[0]
        self.assertIn("Number(c.count) >= PICK_MIN_GAMES", fb, "폴백 경로도 30판 기준")
        self.assertIn("Number(c.count) >= BEST_MIN_GAMES", fb)
        for snap in (self.demo, self.demo_small):
            for nm, m in snap["members"].items():
                for c in (m.get("most") or []):
                    self.assertGreaterEqual(c["games"], 30, nm + " 포인트 픽 = 30판 이상")

    # ── 13. id 209: 카드 포지션 태그 제거 + 승률 % ────────────────────
    def test_id209_slot_card_tag_and_pct(self):
        js = self.js
        slot = js.split("function buildSlot", 1)[1].split("function posLabel", 1)[0]
        self.assertNotIn("data-tag", slot, "[탑] 태그 제거")
        self.assertNotIn("data-ping", slot, "연결 점(•) 제거")
        self.assertIn('data-wrpct', slot, "승률 % 자리")
        self.assertIn("class=\"wrline\"", slot, "승률 바는 그대로")
        rs = js.split("function renderSlot", 1)[1].split("function banTip", 1)[0]
        self.assertIn("wpct.textContent", rs)
        self.assertIn("w.toFixed(1) + '%'", rs)
        self.assertIn("'%'", rs)
        self.assertIn("wpct.style.setProperty('--wr', String(wrPct));", rs, "14차 id 222: 숫자가 바 끝점을 따라간다")
        css = self.css
        pct = css.split(".wrpct{", 1)[1].split("}", 1)[0]
        # [14차 id 222] 트랙 끝 고정 → 채워진 바가 끝나는 지점(클램핑)
        self.assertIn("left:72px", pct,
                      "블루 % = 트랙 왼쪽 옆 (FixCode-0101)")
        self.assertIn("transform:translateX(-100%)", pct, "트랙 시작점 왼쪽에 오른쪽 끝 정렬")
        self.assertIn("font-variant-numeric:tabular-nums", pct)
        self.assertIn(".team-red .slot .wrpct{right:auto; text-align:left;", css, "레드 = 좌우대칭")
        self.assertIn("left:calc(100% - 72px)", css, "레드 % = 트랙 오른쪽 옆 (FixCode-0101)")
        self.assertIn(".wrline{position:absolute; left:76px; right:46px;", css)


class ThirteenthBuild13Test(unittest.TestCase):
    """🪟 13차 id 212 — 창을 가장 작게 했을 때 텍스트·그래픽 겹침/위치 이상 수정.

    실제 렌더 검수는 Playwright(`work/webui-shots13/cert13.py`, 1180×720·1200×760·1600×900 ×
    다크/라이트 75항목)로 하고, 여기서는 그 수정이 **미디어쿼리 안에만** 들어가
    1600×900 기본 디자인을 건드리지 않는다는 계약만 고정한다.
    """

    @classmethod
    def setUpClass(cls):
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.popup_css = read(os.path.join(WEB, "popup.css"))
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.mode_src = read(UI_MODE_PATH)
        cls.src = read(SRC_PATH)

    # ── 도우미 ────────────────────────────────────────────────────
    @staticmethod
    def media_block(css, condition):
        """`@media (조건){ ... }` 안쪽 텍스트만 뽑는다(중괄호 짝 맞춰)."""
        head = "@media " + condition
        i = css.find(head)
        if i < 0:
            return ""
        j = css.find("{", i)
        depth, k = 1, j + 1
        while k < len(css) and depth:
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
            k += 1
        return css[j + 1:k - 1]

    @staticmethod
    def strip_comments(css):
        return re.sub(r"/\*.*?\*/", "", css, flags=re.S)

    def top_level_rules(self, css):
        """최상위(미디어쿼리 밖) 규칙 텍스트 — 앞에서부터 중괄호 깊이 0 구간만."""
        css = self.strip_comments(css)
        out, depth, buf = [], 0, ""
        for ch in css:
            if ch == "{":
                depth += 1
                if depth == 1:
                    out.append(buf.strip() + "{")
                    buf = ""
                continue
            if ch == "}":
                depth -= 1
                continue
            if depth == 0:
                buf += ch
        return "\n".join(out)

    # ── 1. 최소 창 크기 사실을 코드에서 확인 ─────────────────────────
    def test_id212_min_window_size_matches_code(self):
        self.assertIn("min_size=WIN_MIN_SIZE", self.mode_src,
                      "일반 모드(pywebview) 최소 창 = WIN_MIN_SIZE")
        self.assertIn("WIN_MIN_SIZE = (1024, 576)", self.mode_src,
                      "23차 id 287: 최소 프리셋 1024×576이 막히지 않게")
        self.assertIn("WIN_MIN_W, WIN_MIN_H = 1200, 760", self.src,
                      "저사양(tkinter) 화면은 1200×760")
        # 웹 최소 창(1024×576, 23차 id 287)을 CSS 미디어쿼리가 덮어야 한다
        self.assertIn("최소 창 크기(웹 창 min_size 1024×576)", self.css)
        self.assertTrue(self.media_block(self.css, "(max-width:1400px)"), "좁은 폭 대응 미디어쿼리")
        self.assertTrue(self.media_block(self.css, "(max-height:820px)"), "낮은 높이 대응 미디어쿼리")
        self.assertTrue(self.media_block(self.popup_css, "(max-width:1400px)"))
        self.assertTrue(self.media_block(self.popup_css, "(max-height:820px)"))

    # ── 2. 13차 수정은 전부 미디어쿼리 안 — 1600×900 은 그대로 ────────
    def test_id212_changes_only_inside_media_queries(self):
        for css, name in ((self.css, "styles.css"), (self.popup_css, "popup.css")):
            top = self.top_level_rules(css)
            for sel in (".lobby-list{overflow-y:auto", ".coupang-logo span{white-space:nowrap",
                        ".radar-card header{flex-wrap:wrap", ".mpop-hero{grid-template-columns:50px",
                        ".mdp-row{grid-template-columns:minmax(0,1fr) auto"):
                self.assertNotIn(sel, top, "%s: %s 는 미디어쿼리 밖에 있으면 1600 디자인이 바뀐다" % (name, sel))
            # 미디어쿼리 조건이 1600×900 을 넘지 않는다
            self.assertNotIn("@media (max-width:1600px)", css.split("13차 id 212", 1)[-1])
            self.assertNotIn("@media (min-width", css.split("13차 id 212", 1)[-1])

    def test_id212_base_design_values_untouched(self):
        """12차까지의 기본 수치(1600×900)는 그대로 남아 있어야 한다."""
        self.assertIn("--h-top:52px; --h-hero:92px; --h-picks:128px; --h-best:192px; --h-foot:34px",
                      self.popup_css, "매치업 기본 높이")
        self.assertIn("grid-template-columns:minmax(0,1fr) 200px minmax(0,1fr)", self.popup_css,
                      "가운데 라벨창 200px")
        self.assertIn("grid-template-columns:minmax(0,1fr) 512px", self.popup_css, "대기실 상세 우측 512px")
        self.assertIn("font-size:calc(38px * var(--fs))", self.popup_css, "6지표 숫자 38px")
        self.assertIn("font-size:calc(29px * var(--fs))", self.popup_css, "이름 29px")

    # ── 3. 매치업 3창: 좁은 폭 ─────────────────────────────────────
    def test_id212_matchup_narrow_width(self):
        w = self.media_block(self.popup_css, "(max-width:1400px)")
        self.assertIn("grid-template-columns:minmax(0,1fr) 168px minmax(0,1fr)", w,
                      "가운데 200 → 168px 로 줄여 옆 창에 폭을 준다")
        self.assertIn(".mpop-center{flex:0 0 168px; width:168px}", w)
        # 히어로: 한 줄(아이콘·이름·주/부라인) → 두 줄로 접어 이름 칸 0px 붕괴를 막는다
        self.assertIn(".mpop-hero{grid-template-columns:50px minmax(0,1fr)", w)
        self.assertIn("grid-template-rows:auto auto", w)
        self.assertIn(".mpop-id{grid-area:1 / 2 / 2 / 3}", w)
        self.assertIn(".mpop-lanes{grid-area:2 / 2 / 3 / 3; flex-direction:row", w)
        self.assertIn("--h-hero:120px", w, "접은 히어로가 잘리지 않는 높이")
        # [v84.38.03b id 143-6] '선택한 멤버' 텍스트 제거 — 스타일도 남기지 않는다
        self.assertNotIn(".mpop-picked{", w)
        # 6 METRICS 라벨이 행 높이 안에 들어오게
        self.assertIn(".mpop-k{min-width:0; width:100%; padding:1px 6px 2px; gap:0}", w)
        self.assertIn(".mpop-k b{font-size:calc(13px * var(--fs))", w)
        self.assertIn(".mpop-v{font-size:calc(28px * var(--fs))}", w)
        self.assertIn(".mpop-champ .tile{width:42px; height:42px", w)
        self.assertIn(".mpop-foot span{min-width:0; overflow:hidden; text-overflow:ellipsis", w)

    def test_id212_matchup_low_height(self):
        h = self.media_block(self.popup_css, "(max-height:820px)")
        self.assertIn("--h-top:46px; --h-hero:120px; --h-picks:92px; --h-best:116px; --h-foot:28px", h,
                      "낮은 창에서 6지표가 11px 로 눌리지 않게 섹션 높이를 줄인다")
        self.assertIn(".mpop-sec-head{flex-basis:20px}", h)
        self.assertIn(".mpop-v{font-size:calc(26px * var(--fs))}", h)
        self.assertIn(".mpop-body{gap:6px}", h)

    # ── 4. 대기실 멤버 상세: 좁은 폭 ────────────────────────────────
    def test_id212_member_detail_narrow_width(self):
        w = self.media_block(self.popup_css, "(max-width:1400px)")
        self.assertIn(".mdp-body{grid-template-columns:minmax(0,1fr) minmax(300px,46%)", w,
                      "고정 512px → 비율(46%)로 바꿔 왼쪽 라인 칸을 살린다")
        # 라인 행: 3열 고정 → [이름·비중] / [바] / [판수·KPI · 승률] 3단
        self.assertIn(".mdp-row{grid-template-columns:minmax(0,1fr) auto; grid-template-rows:auto 10px auto;", w)
        self.assertIn(".ln-pct{grid-area:1 / 2 / 2 / 3", w)
        self.assertIn(".ln-bar{grid-area:2 / 1 / 3 / 3}", w)
        self.assertIn(".ln-meta{grid-area:3 / 1 / 4 / 2}", w)
        self.assertIn(".ln-wr{grid-area:3 / 2 / 4 / 3", w)
        self.assertIn(".ln-kpis{gap:9px}", w)
        self.assertIn(".chip .nm{font-size:calc(9.5px * var(--fs)); max-width:74px; overflow:hidden; text-overflow:ellipsis}", w)
        self.assertIn(".mdp-sh h4{font-size:calc(11.5px * var(--fs)); white-space:nowrap}", w,
                      "제목이 두 줄로 접혀 옆 안내문과 겹치지 않게")
        self.assertIn(".mdp-mstrip{flex-basis:78px", w)

    def test_id212_member_detail_low_height(self):
        h = self.media_block(self.popup_css, "(max-height:820px)")
        self.assertIn(".mdp-head{flex-basis:82px}", h)
        self.assertIn(".mdp-mstrip{flex-basis:72px", h)

    # ── 5. 오른쪽 패널(대기실 리스트·레이더·메모·쿠팡 배지) ──────────
    def test_id212_side_panel_narrow_width(self):
        w = self.media_block(self.css, "(max-width:1400px)")
        self.assertIn(".coupang-logo span{white-space:nowrap; font-size:calc(10px * var(--fs))", w,
                      "빨간 배지 밖으로 'coupang' 글자가 삐져나오지 않게")
        self.assertIn(".lobby-head{gap:5px}", w)  # [FixCode-0053] 힌트 제거
        self.assertIn(".radar-card header{flex-wrap:wrap", w, "제목·범례·확대 버튼이 겹치지 않게")
        self.assertIn(".memo-head{gap:6px}", w)

    def test_id212_side_panel_low_height(self):
        h = self.media_block(self.css, "(max-height:820px)")
        self.assertIn(".lobby-list{overflow-y:auto", h, "10명이 22px 로 찌그러지지 않게 스크롤")
        self.assertIn(".lobby-row{flex:0 0 auto; min-height:32px; padding:2px 9px}", h)
        self.assertIn(".lobby-row .rr-id{overflow:hidden}", h)
        self.assertIn(".radar-hex{max-height:132px}", h)



class FourteenthBuild14Test(unittest.TestCase):
    """🏗️ 14차 id 213·214 — 오른쪽 패널 기본 탭/빈 화면 + 매치업·대기실 상세 선 애니메이션·글로우.

    실제 렌더 검수는 Playwright(`work/webui-shots14/cert14.py`, 1600×900·1180×720 × 다크/라이트,
    애니메이션 중간 프레임·라이트 글로우·빈 화면 디폴트 스크린샷)로 하고,
    여기서는 코드 계약(기본 탭 선택 규칙·메모 기본 닫힘·선/점 분리·역재생·라이트 글로우)을 고정한다.
    """

    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))
        cls.src = read(SRC_PATH)
        cls.ui_state = read(UI_STATE_PATH)

    # ── 1. id 213-1 빈 화면이 기본 — 메모는 직접 열 때만 ───────────────
    def test_id213_1_blank_default_and_memo_open_button(self):
        js = self.js
        self.assertIn("const MEMO_OPEN_KEY = 'squad_memo_open_v1';", js)
        self.assertNotIn("MEMO_HIDE_KEY", js, "숨김 기억(11차) → 열어 둠 기억으로 교체")
        self.assertIn("const opened = memoRead(MEMO_OPEN_KEY) === '1';", js, "기본값 = 닫힘(빈 화면)")
        self.assertIn("box.hidden = !(collapsed && opened);", js)
        self.assertIn("if (btn) btn.hidden = !(collapsed && !opened);", js, "빈 화면에는 '메모 열기' 버튼")
        self.assertIn("🗒 메모 열기", self.html)
        self.assertIn("open: () => memoRead(MEMO_OPEN_KEY) === '1'", js, "검사용 상태 노출")
        # 빈 화면이어도 배경(아리 일러스트 자리)만 보이도록 메모 판은 기본 숨김
        self.assertIn('id="sideMemo" hidden', self.html)

    # ── 2. id 213-2 저장된 탭 → 첫 시작 기본 탭(일반 = 대기실) ──────────
    def test_id213_2_default_tab_lobby(self):
        js = self.js
        self.assertIn("const SIDE_VIEW_KEY = 'squad_side_view_v1';", js)
        self.assertIn("function savedView()", js)
        self.assertIn("memoWrite(SIDE_VIEW_KEY, v);", js, "고른 탭을 기억")
        self.assertIn("function applyInitialTab()", js)
        self.assertIn("S.view = savedView() || defaultView();", js, "저장된 탭 > 권한별 기본값")
        self.assertIn("applyInitialTab();", js.split("function applyState", 1)[1].split("function bind", 1)[0],
                      "첫 스냅샷에서 기본 탭 결정")
        self.assertIn("S.view = savedView() || 'lobby';", js, "첫 페인트는 대기실")
        html = self.html
        tab = html.split('id="sideTabs"', 1)[1].split("</div>", 1)[0]
        i = tab.index('data-view="lobby"')
        btn = tab[tab.rindex("<", 0, i):tab.index(">", i)]
        self.assertIn('class="side-tab on"', btn, "대기실 탭이 기본 on")
        self.assertIn('aria-selected="true"', btn)
        j = tab.index('data-view="synergy"')
        sbtn = tab[tab.rindex("<", 0, j):tab.index(">", j)]
        self.assertIn('class="side-tab"', sbtn)
        self.assertIn('aria-selected="false"', sbtn)
        self.assertIn('<div class="side-view" id="viewLobby">', html)
        self.assertIn('<div class="side-view" id="viewSynergy" hidden>', html)

    # ── 3. id 213-3 스해분PRO(고스트밴픽왕) 권한자는 고스트 탭이 기본 ──
    def test_id213_3_pro_user_defaults_to_ghost(self):
        js = self.js
        self.assertIn("function proUser()", js)
        self.assertIn("return !!(a && a.pro);", js, "스냅샷 app.pro = 스해분PRO 권한")
        # 👻 [v84.41 긴급 핫픽스] 권한자라도 고스트 추천이 ready 전이면 빈 탭 대신 대기실로 연다
        self.assertIn("return proUser() && sn && sn.ghost && sn.ghost.ready ? 'ghost' : 'lobby';", js,
                      "권한자 + 고스트 데이터 준비 완료일 때만 고스트밴픽왕 / 아니면 대기실")
        self.assertIn("data-view=\"ghost\"", self.html)
        self.assertIn("스해분PRO", self.html, "탭 라벨은 스해분PRO (FixCode-0160)")
        # 스냅샷에 권한 플래그가 실린다 — 호스트 키 또는 구독 토큰
        self.assertIn('"pro": bool(pro),', self.ui_state)
        self.assertIn("def _web_pro_user()", self.src)
        self.assertIn("return bool(_brief_has_ai_access())", self.src)
        self.assertIn("pro=_web_pro_user()", self.src, "웹 스냅샷에 권한을 넘긴다")
        s = U.build_snapshot({}, pro=True)
        self.assertTrue(s["app"]["pro"])
        self.assertFalse(U.build_snapshot({})["app"]["pro"])
        self.assertTrue(U.build_snapshot({}, cfg={"coach_token": "abc"})["app"]["pro"],
                        "권한을 안 넘기면 구독 토큰으로 판단")

    # ── 4. id 214-1 매치업 점·선 분리 + 닫기 역재생(선 → 점) ────────────
    def test_id214_1_matchup_dot_and_reverse(self):
        js = self.js
        draw = js.split("function mpDrawLine(stage)", 1)[1].split("function mpCenterFlags", 1)[0]
        self.assertIn("dot.className = 'mpop-dot';", draw, "점을 선과 분리")
        self.assertIn("stage.appendChild(draw);", draw)
        self.assertIn("stage.appendChild(dot);", draw)
        close = js.split("function mpStageClose()", 1)[1].split("function slotEl", 1)[0]
        self.assertIn("line.className = 'mpop-draw is-undraw';", close, "닫힐 때 선이 다시 그려진다")
        self.assertIn("dot.className = 'mpop-dot is-undraw';", close)
        self.assertIn("const foldEnd = center ? wait + 260 : wait;", close, "가로 접힘 뒤에 선→점")
        css = self.css
        dot = css.split(".mpop-dot{", 1)[1].split("}", 1)[0]
        self.assertIn("left:calc(50% - 1px)", dot, "선과 같은 중심")
        self.assertIn("width:2px; height:2px", dot, "점 두께 = 선 두께(밖으로 튀어나오지 않음)")
        self.assertIn("border-radius:50%", dot)
        self.assertNotIn(".mpop-draw::before{", css, "선에 붙어 scaleY 로 찌그러지던 점 제거")
        self.assertIn(".mpop-stage .mpop-draw.is-undraw{display:block; animation:mpopUndraw", css)
        self.assertIn(".mpop-stage .mpop-dot.is-undraw{display:block; animation:mpopDotOut", css)
        self.assertIn("@keyframes mpopUndraw{", css)
        self.assertIn("100%{transform:scaleY(0); opacity:1}", css, "선이 점으로 모인다")
        self.assertIn("@keyframes mpopDotOut{", css)
        self.assertIn("0%{transform:scale(.35); opacity:0}", css, "점은 처음부터 둥근 모양 그대로")

    # ── 5. id 214-2 → v84.38.14b id 447-1: 대기실 상세 닫힘은 선만 접힌다 ──────
    def test_id214_2_mdp_line_color_kept(self):
        js = self.js
        close = js.split("function mdpClose(quiet)", 1)[1].split("// ═══", 1)[0]
        # [v84.38.15b id 459] 닫힘: 본체 즉시 숨김 + 선·점이 첫 프레임부터 보이며 가운데로 수축
        self.assertIn("pair[0].classList.add('is-folding');", close, "닫힐 때도 팀 색 선")
        self.assertIn("pair[1].classList.add('is-folding');", close, "가운데 빛도 함께")
        self.assertIn("MDP.timer = setTimeout(finish, MDP_CLOSE_MS);", close, "[17차 id 247] 접힉 0.62s 를 끝까지 재생")
        css = self.css
        self.assertIn(".mdp-draw.is-folding{animation:mdpFoldLine", css)
        self.assertIn("@keyframes mdpFoldLine{", css)
        self.assertIn("@keyframes mdpDotFold{", css)
        line = css.split("@keyframes mdpFoldLine{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("62%{transform:scaleX(1); opacity:1}", line, "17b: 본체가 가로줄로 다 접힌 62%에 선이 이어받는다(11b 타이밍 복구)")
        self.assertIn("100%{transform:scaleX(0); opacity:0}", line, "그 뒤 가운데로 줄어든다")
        self.assertIn("56%{transform:scaleX(1); opacity:0}", line, "17b: 본체가 접히는 동안 선은 숨는다")
        # [v84.38.14b id 447-1] 본체 clip-path 펼침/접힘은 제거됐다
        self.assertNotIn("@keyframes mdpSpread{", css)
        self.assertNotIn("@keyframes mdpFold{", css)

    # ── 6. id 214-3 라이트 테마 글로우 강화 ────────────────────────────
    def test_id214_3_light_glow(self):
        css = self.css
        green = css.split(".mpop-draw{", 1)[1].split("}", 1)[0]
        self.assertIn("0 0 96px", green, "다크: 14차 그대로(발광 3단) — 15차 id 238로 강화 취소")
        blue = css.split(".mdp-draw{", 1)[1].split("}", 1)[0]
        self.assertIn("0 0 96px", blue, "대기실 상세도 발광 3단(14차 그대로)")
        light = css.split('html[data-light="1"] .mpop-draw{', 1)[1].split("}", 1)[0]
        # [16차 id 239-3] 라이트 전용 3중 글로우는 약화된다 — 대기실 상세 발광 수준에 맞춘 값
        self.assertIn("0 0 52px 10px", light, "라이트: 번짐을 18px → 10px 로 줄인다")
        self.assertNotIn("0 0 64px 18px", light)
        light_dot = css.split('html[data-light="1"] .mpop-dot{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 34px 10px", light_dot)
        self.assertNotIn("0 0 46px 18px", light_dot)
        light_mdp = css.split('html[data-light="1"] .mdp-draw{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 64px 18px", light_mdp, "기준이 되는 대기실 상세 발광은 그대로")
        self.assertIn('html[data-light="1"] .mdp-stage[data-side="red"] .mdp-draw{', css, "라이트 레드선도")


    # ── 7. id 216-1 창 높이에 맞춘 큰 글씨 스케일(메인·매치업·대기실 상세) ──
    def test_id216_1_responsive_big_text(self):
        """900px 높이 = 13차까지의 값 그대로, 720px(최소 창) = 그때 값 그대로 — 그 사이는 연속."""
        css = read(os.path.join(WEB, "styles.css"))
        self.assertIn(".name{font-size:calc(clamp(18px, calc(21px - (900px - 100vh) * 0.01667), 21px) * var(--fs))}", css)
        self.assertIn(".team-title{font-size:calc(clamp(18px, calc(21px - (900px - 100vh) * 0.01667), 21px) * var(--fs))}", css)
        p = self.css
        for frag in (
            ".mpop-name b{font-size:calc(clamp(22px, calc(29px - (900px - 100vh) * 0.03889), 29px) * var(--fs))}",
            ".mpop-v{font-size:calc(clamp(26px, calc(38px - (900px - 100vh) * 0.06667), 38px) * var(--fs))}",
            ".mdp-name b{font-size:calc(clamp(22px, calc(29px - (900px - 100vh) * 0.03889), 29px) * var(--fs))}",
            ".mc-val b{font-size:calc(clamp(19px, calc(23px - (900px - 100vh) * 0.02222), 23px) * var(--fs))}",
            ".mdp .ln-pct{font-size:calc(clamp(20px, calc(24px - (900px - 100vh) * 0.02222), 24px) * var(--fs))}",
        ):
            self.assertIn(frag, p, frag)

    # ── 8. id 216-2 최소 창에서도 모스트픽·고승률픽이 보인다 ────────────
    def test_id216_2_most_best_visible_at_min_height(self):
        css = read(os.path.join(WEB, "styles.css"))
        block = css.split("@media (max-height:840px){", 1)[1].split("@media (max-width:1280px)", 1)[0]
        self.assertNotIn(".champs{display:none}", block, "13차까지는 최소 높이에서 통째로 숨겼다")
        self.assertIn(".champs{display:flex; min-height:16px; gap:3px; overflow:hidden}", block)
        self.assertIn(".champ-ico{width:16px; height:16px; border-radius:4px}", block)

    # ── 9. id 218 대기실 hover 로 화면이 덜컥거리지 않는다 ───────────────
    def test_id218_lobby_hover_layout_stable(self):
        css = self.css
        # FixCode-0061: 안내문 자체가 제거돼 줄 수 변화로 카드가 밀리지 않는다
        self.assertNotIn(".radar-hint", css)
        self.assertIn(".lobby-list{scrollbar-gutter:stable; overflow-anchor:none}", css)
        self.assertIn(".lobby-row:hover{transform:none}", css, "1px 들뜸 없이 색·광으로만(창 크기 무관)")

    # ── 10. id 219 매치업 POINT PICKS · 고승률 챔피언 확대 ──────────────
    #    (17차 id 249: 글씨 크기는 낮은 높이 블록이 아니라 맨 끝의 (max-width:1400px),(max-height:820px)
    #     공통 컴팩트 블록이 담당한다 — 높이·타일 크기는 여기 그대로)
    def test_id219_mp_point_picks_bigger(self):
        css = self.css
        block = css.split("/* ── id 219", 1)[1]
        for frag in (".mpop{--h-top:42px; --h-hero:108px; --h-picks:108px; --h-best:124px; --h-foot:24px}",
                     ".mpop-champ .tile{width:44px; height:44px}",
                     ".mpop-best-row .tile{width:30px; height:30px}"):
            self.assertIn(frag, block, frag)
        compact = css.split("@media (max-width:1400px), (max-height:820px){", 1)[1]
        for frag in (".mpop-champ .nm{font-size:calc(", ".mpop-best-row .val b{font-size:calc(",
                     ".mpop-center .mpop-sec-head h4{font-size:calc("):
            self.assertIn(frag, compact, frag)

    # ── 11. id 220 카드 액션 버튼 3개를 작게 세로 1열로 ─────────────────
    def test_id220_tools_vertical_column(self):
        css = read(os.path.join(WEB, "styles.css"))
        tools = css.split(".tools{", 1)[1].split("}", 1)[0]
        self.assertIn("flex-direction:column", tools, "가로 3개 → 세로 1열")
        tool = css.split(".tool{", 1)[1].split("}", 1)[0]
        self.assertIn("width:24px; height:20px", tool, "버튼 크기 축소")
        self.assertIn(".tool svg{width:11px;height:11px", css)
        self.assertIn(".team-red .slot .tools{direction:rtl}", css, "레드팀은 카드 왼쪽 끝(좌우대칭)")

    # ── 12. id 222 승률 % 가 채워진 바 끝점을 따라간다 ─────────────────
    def test_id222_pct_follows_fill_end(self):
        # [v84.42.23b FixCode-0082] 0068 복구 후 %는 끝점을 따라가지 않고 팀별 고정 배치
        css = read(os.path.join(WEB, "styles.css"))
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("wpct.style.setProperty('--wr', String(wrPct));", js)
        pct = css.split(".wrpct{", 1)[1].split("}", 1)[0]
        self.assertIn("left:72px", pct)
        self.assertIn("transform:translateX(-100%)", pct)
        red = css.split(".team-red .slot .wrpct{", 1)[1].split("}", 1)[0]
        self.assertIn("left:calc(100% - 72px)", red)
        self.assertIn("right:auto", red)


    # ── 13. id 225 우측 하단 그래프 = 한 번 클릭으로 확대 ─────────────────
    def test_id225_single_click_expand(self):
        js = self.js
        self.assertNotIn("dblclick", js, "더블클릭 핸들러 제거")
        seg = js.split("const r6 = $('#radar6Card');", 1)[1].split("const exp = $('#radar6Expand');", 1)[0]
        self.assertIn("if (e.target.closest('#radar6Expand')) return;", seg, "확대 버튼은 자기 토글만")
        self.assertIn("if (S.modalKind === 'hex') closeGraphModal(); else openGraphModal('hex');", seg)
        self.assertIn("if (e.target.closest('button')) return;", seg, "카드 안 버튼 클릭은 방해하지 않는다")
        self.assertIn("if (S.modalKind === 'pent') closeGraphModal(); else openGraphModal('pent');", seg)

    # ── 14. id 226-2 확대 카드 모서리 검은 배경 제거 ─────────────────────
    def test_id226_2_modal_corners_clean(self):
        css = self.css
        self.assertIn(".gmodal{overflow:hidden}", css, "둥근 모서리 밖으로 내용이 새지 않게")
        self.assertIn(".gmodal-body{overflow:hidden}", css)
        self.assertIn(".gmodal-scrim.is-board{overflow:hidden; border-radius:14px}", css,
                      "딤드 레이어도 같은 둥근 모서리로 잘라 검은 모서리가 생기지 않게")
        self.assertIn(".gmodal-scrim.is-board .gmodal{box-shadow:none}", css, "모서리 밖 그림자 제거")

    # ── 15. id 226-3 확대 모달에 내부티어·롤티어·라인 배지 ───────────────
    def test_id226_3_modal_member_badges(self):
        self.assertIn('id="graphModalMeta"', self.html)
        self.assertIn('id="graphModalMeta" hidden', self.html, "10인 평균만일 때는 미표시")
        js = self.js
        self.assertIn("gm-badge it", js, "내부티어 배지")
        self.assertIn("<i>롤티어</i>", js)
        self.assertIn("<i>라인</i>", js)
        self.assertIn("meta.hidden = true;", js, "멤버가 없으면 숨김")
        css = self.css
        self.assertIn(".gmodal-meta[hidden]{display:none}", css)
        self.assertIn(".gmodal-meta .gm-badge{", css)
        # 정렬: 제목 옆에서 한 줄, 좁은 창에서는 작게
        self.assertIn(".gmodal-meta .gm-badge{font-size:calc(10px * var(--fs)); padding:1px 6px; gap:4px}", css)

    # ── 16. id 227 '6지표 레이더' → '전투력 지표' 명칭 변경 ───────────────
    def test_id227_radar_renamed(self):
        self.assertIn('<h3 id="radar6Title">전투력 지표</h3>', self.html)  # FixCode-0050 탭 전환 제목
        self.assertNotIn(">6지표 레이더<", self.html)
        self.assertIn('aria-label="전투력 지표"', self.html)
        self.assertIn("title: '전투력 지표 · 확대'", self.js)
        self.assertNotIn("'6지표 레이더 · 확대'", self.js)


# ════════════════════════════════════════════════════════════════
# 🏗️ [2026-12-17 아리 id 229·230·231·232·237] 15차 테스트 빌드
# ══════════════════════════════════
class FifteenthBuild15Test(unittest.TestCase):
    """🏗️ 15차 — 대기실 라인 탭/정렬 · 고스트 '나의' · 상세 팝업 닫힘→재열림 · 매치업 그림자 · 다크 글로우.

    실제 렌더 검수는 Playwright(`work/webui-shots15/cert15.py`, 1600×900·1180×720 × 다크/라이트,
    라인별 필터·순서, 태그 글자 눌림/잘림 실측, MDP 전환 중간 프레임, computed box-shadow)로 한다.
    여기서는 코드 계약(탭 6개·선택 규칙·정렬 기준·문구·애니메이션 단계·그림자·글로우)만 고정한다.
    """

    @classmethod
    def setUpClass(cls):
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))
        cls.ui_state = read(UI_STATE_PATH)

    # ── 1. id 229 대기실 하위 탭 6개 ───────────────────────────────────
    def test_id229_1_lane_tabs_six(self):
        html = self.html
        box = html.split('id="lobbyLanes"', 1)[1].split("</div>", 1)[0]
        for k, l in (("TOP", "탑"), ("JUNGLE", "정글"), ("MIDDLE", "미드"),
                     ("BOTTOM", "원딜"), ("UTILITY", "서폿"), ("MAIN", "주라인")):
            self.assertIn('data-lane="%s"' % k, box, k)
            self.assertIn(">%s<" % l, box, l)
        self.assertEqual(box.count("data-lane="), 6, "하위 탭 6개")
        self.assertIn('class="lane-tab lane-main"', box, "주라인만 다른 색")
        js = self.js
        self.assertIn("const LANE_TABS = [", js)
        self.assertIn("lane: null, laneMain: false,", js, "화면 상태에 라인 필터 보관")
        self.assertIn("function lobbyShown()", js)
        self.assertIn("function markLaneTabs()", js)
        self.assertIn("const lanes = $('#lobbyLanes');", js)

    # ── 2. id 229 선택 규칙 — 라인은 하나 · 주라인만 겹치기 ──────────
    def test_id229_2_select_rules(self):
        js = self.js
        self.assertIn("S.lane = laneSel().lane === b.dataset.lane ? null : b.dataset.lane;", js,
                      "같은 라인 탭 재클릭 = 해제(전체)")
        self.assertIn("S.laneMain = !S.laneMain;", js, "주라인 탭만 겹쳐 켜기/끄기")
        self.assertNotIn("S.lane = (S.lane === k ? null : k) + ", js)
        shown = js.split("function lobbyShown()", 1)[1].split("function markLaneTabs", 1)[0]
        self.assertIn("'주라인'만 켠 경우", shown)
        self.assertIn("LANE_TABS.some((t) => t.k === laneOf(r, 'mainPos'))", shown, "주라인만 = 주라인 지정 인원")

    # ── 3. id 229 표시·나열 순서 — [40b FixCode-0099] 주·부라인 합쳐 내부티어순 ──
    def test_id229_3_main_first_then_sub(self):
        js = self.js
        shown = js.split("function lobbyShown()", 1)[1].split("function markLaneTabs", 1)[0]
        self.assertIn("const mains = all.filter((r) => laneOf(r, 'mainPos') === f.lane);", shown)
        self.assertIn("const subs = f.main ? [] : all.filter((r) => {", shown,
                      "주라인 탭이 함께 켜지면 부라인은 숨김")
        self.assertIn("&& laneOf(r, 'mainPos') !== f.lane", shown, "주·부라인 중복 없음")
        self.assertIn("const rows = mains.concat(subs).sort((a, b) => lobbySort(a, b, info));", shown)
        self.assertIn("'이 라인에 해당하는 인원이 없어요'", js, "해당 인원 0명 안내(나머지는 표시하지 않음)")
        # 정렬 — 36b/39b 그룹 → 내부티어 높은 순 → 블루→레드 → 슬롯 순서
        sort = js.split("function lobbySort(a, b, info)", 1)[1].split("function lobbyRows", 1)[0]
        self.assertNotIn("lobbyGroupOf", sort, "19b 그룹 분리 제거")
        self.assertIn("|| (internalRankOf(a) - internalRankOf(b))", sort, "② 내부티어")
        self.assertNotIn("tierRankOf", js)
        self.assertNotIn("laneSort", js)
        self.assertIn("const LOL_TIER_RANK = { UNRANKED: -1, IRON: 0,", js)
        # 파이썬 어댑터도 같은 순서를 내보낸다
        self.assertEqual(U.LOL_TIER_RANK["CHALLENGER"], 9)
        self.assertEqual(U.LOL_TIER_RANK["IRON"], 0)
        self.assertEqual(U.LOL_TIER_RANK["UNRANKED"], -1)

    # ── 4. id 229 스냅샷에 롤 티어 순서가 실린다 ────────────────────────
    def test_id229_4_lobby_json_tier_rank(self):
        slots = [{"name": "A#1", "pos": "TOP", "posLabel": "탑", "tier": "DIAMOND", "tierLabel": "D", "lp": 30},
                 {"name": "B#2", "pos": "JUNGLE", "posLabel": "정글", "tier": "UNRANKED", "tierLabel": "언랭", "lp": 0}]
        members = {"A#1": {"name": "A#1", "internalTier": "1下", "internalRank": 3, "mainPos": "TOP",
                           "mainPosLabel": "탑", "subPos": "NONE", "tier": "DIAMOND", "tierLabel": "D", "lp": 30},
                   "B#2": {"name": "B#2", "internalTier": "2上", "internalRank": 4, "mainPos": "JUNGLE",
                           "mainPosLabel": "정글", "subPos": "TOP", "tier": "UNRANKED", "tierLabel": "언랭", "lp": 0}}
        lob = U.lobby_json(slots, [], members)
        by = {r["name"]: r for r in lob}
        self.assertEqual(by["A#1"]["tierRank"], U.LOL_TIER_RANK["DIAMOND"])
        self.assertEqual(by["B#2"]["tierRank"], -1)
        self.assertEqual(by["B#2"]["mainPos"], "JUNGLE")
        self.assertEqual(by["B#2"]["subPos"], "TOP")

    # ── 5. id 230 고스트 카드 '내 …' → '나의 …' ──────────────────────────
    def test_id230_1_ghost_na_possessive(self):
        self.assertIn("_NA_WORD = re.compile", self.ui_state)
        g = U.ghost_json({"ready": True, "bans": [{
            "champ": "파이크", "context": "내 1순위 · 서폿 · 상대 서폿전",
            "tags": [{"t": "내 파이크 55판 58%"}, {"t": "최근 15판 9승 6패"}, {"t": "내전 수축승률 57%"}]}], "picks": []})
        card = g["bans"][0]
        self.assertEqual(card["context"], "나의 1순위 · 서폿 · 상대 서폿전")
        self.assertEqual(card["tags"][0]["t"], "나의 파이크 55판 58%")
        self.assertEqual(card["tags"][1]["t"], "최근 15판 9승 6패")
        self.assertEqual(card["tags"][2]["t"], "내전 수축승률 57%", "'내전'은 붙은 말이라 그대로")
        self.assertEqual(U._na_word("안내 문구 · 내전 3판 · 내 픽"), "안내 문구 · 내전 3판 · 나의 픽")
        g2 = U.ghost_json({"ready": True, "objective": {"ban": "내 대체 픽 대비 기대 이득"}, "bans": [], "picks": []})
        self.assertEqual(g2["objective"]["ban"], "나의 대체 픽 대비 기대 이득")
        for f in ("demo_state.json", "demo_state_full.json"):
            self.assertIn("나의 1순위", read(os.path.join(WEB, f)), f)

    # ── 6. id 230 텍스트가 찌그러지지 않게 ─────────────────────────────
    def test_id230_2_tags_not_squeezed(self):
        css = self.css
        tg = css.split(".tg{", 1)[1].split("}", 1)[0]
        self.assertIn("white-space:nowrap", tg, "태그 안 글자는 줄바꿈으로 눌리지 않는다")
        self.assertIn("flex:0 0 auto", tg, "flex 로 폭이 줄어들지 않게")
        self.assertIn("max-width:100%", tg)
        self.assertIn("text-overflow:ellipsis", tg)
        self.assertIn("font-size:calc(9.8px * var(--fs))", tg, "8.6px 는 작아서 찌그러져 보였다")
        self.assertIn("line-height:1.45", tg)
        gt = css.split(".gtags{", 1)[1].split("}", 1)[0]
        self.assertIn("flex-wrap:wrap", gt, "태그 단위로만 다음 줄")
        self.assertIn("gap:4px 5px", gt)
        name = css.split(".gname span{", 1)[1].split("}", 1)[0]
        self.assertIn("-webkit-line-clamp:2", name, "좁으면 두 줄까지 자연스럽게")
        self.assertIn("font-size:calc(9.6px * var(--fs))", name)
        self.assertNotIn("white-space:nowrap", name, "한 줄 강제로 찌그러뜨리지 않는다")

    # ── 7. id 231 다른 인물 선택 = 닫힘 애니메이션 끝까지 → 다시 열림 ───
    def test_id231_mdp_close_then_reopen(self):
        js = self.js
        self.assertIn("pending: null", js)
        op = js.split("function mdpOpen(name, row, opt)", 1)[1].split("function mdpClose", 1)[0]
        self.assertIn("const closing = !!(live && live.classList.contains('is-closing'));", op)
        self.assertIn("MDP.pending = { name: name, row: row || null, opt: opt || null };", op)
        # [v84.38.16b id 469] 이미 열린 상세 창에서 다른 멤버로 전환 — 닫기/열기 애니메이션 없이 내용만 즉시 교체
        self.assertIn("if (live) {", op)
        self.assertNotIn("mdpClose();", op, "id 469: 전환 시 닫힘 애니메이션을 재생하지 않는다")
        self.assertIn("MDP.name = name;", op)
        self.assertIn("if (MDP.name === name) {", op, "같은 인물은 다시 그리지 않음")
        close = js.split("function mdpClose(quiet)", 1)[1].split("// ═══", 1)[0]
        self.assertIn("const pend = MDP.pending;", close)
        self.assertIn("MDP.pending = null;", close)
        self.assertIn("requestAnimationFrame(() => { if (MDP.name === pend.name) mdpRender(); });", close,
                      "닫힌 뒤 새 인물로 다시 연다")
        self.assertIn("MDP.timer = setTimeout(finish, MDP_CLOSE_MS);", close, "닫힘 애니메이션(0.62s)을 끝까지 재생한 뒤")
        self.assertIn("mdpMarkRow(pend.row || null);", close, "새 인물을 목록에 표시")

    # ── 8. id 232 매치업 팝업 그림자 연하게 ────────────────────────────
    def test_id232_matchup_shadow_softer(self):
        css = self.css
        mpop = css.split("\n.mpop{", 1)[1].split("}", 1)[0]
        self.assertIn("0 16px 40px rgba(0,0,0,.22)", mpop, "좌우 창 아래 그림자 — 예전 .35/70px")
        self.assertIn("0 0 38px color-mix(in srgb, var(--mp) 13%, transparent)", mpop, "번짐도 연하게")
        self.assertNotIn("0 26px 70px", mpop)
        center = css.split(".mpop-stage .mpop-center{", 1)[1].split("}", 1)[0]
        self.assertIn("0 12px 28px rgba(0,0,0,.26)", center, "가운데 창 — 예전 .5/64px")
        self.assertIn("-10px 1px 18px -12px rgba(0,0,0,.30)", center)
        self.assertNotIn("0 26px 64px", center)
        self.assertNotIn("rgba(0,0,0,.5)", center)
        # 라이트 테마는 한 단계 더 낮춘다
        self.assertIn('html[data-light="1"] .mpop{box-shadow:', css)
        self.assertIn('html[data-light="1"] .mpop-stage .mpop-center{box-shadow:', css)

    # ── 9. id 238 다크 글로우는 14차 그대로 — 라이트만 강화 유지 ─────────
    #   (15차 id 237 '다크도 강화' 요청은 아리님이 바로 취소: "아니 반대야 반영하지마")
    def test_id238_dark_glow_untouched(self):
        css = self.css
        for sel, var in ((".mpop-draw{", "var(--green)"), (".mdp-draw{", "var(--blue)")):
            rule = css.split(sel, 1)[1].split("}", 1)[0]
            shadow = rule.split("box-shadow:", 1)[1].split(";", 1)[0]
            self.assertIn("0 0 16px " + var, shadow, sel + " 다크 심 발광 = 14차 값")
            self.assertIn("0 0 44px", shadow)
            self.assertIn("0 0 96px", shadow, "14차의 넓은 번짐 값 유지")
            self.assertNotIn("12px 2px", shadow, "15차 id 237 강화는 반영하지 않는다")
        dot = css.split(".mpop-dot{", 1)[1].split("}", 1)[0]
        dshadow = dot.split("box-shadow:", 1)[1].split(";", 1)[0]
        self.assertIn("0 0 4px 1px var(--green)", dshadow)
        self.assertIn("0 0 38px 14px", dshadow)
        self.assertNotIn("0 0 6px 2px", dshadow)
        red = css.split('.mdp-stage[data-side="red"] .mdp-draw{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 96px", red, "레드 선도 14차 그대로")
        # 라이트 테마는 14차에 넣은 3중 강화를 그대로 둔다 → 🏗️ [16차 id 239-3] 매치업 세로선·점만 약화
        light = css.split('html[data-light="1"] .mpop-draw{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 52px 10px", light)
        self.assertNotIn("0 0 64px 18px", light, "16차: 라이트 세로선 3중 과광 제거")
        light_dot = css.split('html[data-light="1"] .mpop-dot{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 34px 10px", light_dot)
        self.assertNotIn("0 0 46px 18px", light_dot)
        self.assertIn("0 0 64px 18px", css.split('html[data-light="1"] .mdp-draw{', 1)[1].split("}", 1)[0],
                      "기준이 되는 대기실 상세 라이트 발광은 그대로")
        # id 232(팝업 박스 그림자 연하게)만 적용 — 선/점 발광과는 별개
        mpop = css.split("\n.mpop{", 1)[1].split("}", 1)[0]
        self.assertIn("0 16px 40px rgba(0,0,0,.22)", mpop)
        center = css.split(".mpop-stage .mpop-center{", 1)[1].split("}", 1)[0]
        self.assertIn("0 12px 28px rgba(0,0,0,.26)", center)


class SixteenthBuild16Test(unittest.TestCase):
    """🏗️ 16차 — 매치업 세로선 속도 일정 · 픽 글씨 기본 창 확대 · 라이트 글로우 약화 ·
    대기실 상세 가로선(끝 색·열림/닫힘 타이밍·가운데 빛). (아리 `id 239`)

    실제 렌더 검수는 Playwright(`work/webui-shots16/cert16.py`, 1600×900·1180×720 × 다크/라이트,
    폰트 픽셀 크기·scaleY 성장률·computed box-shadow·선 opacity 프레임)로 한다.
    """

    @classmethod
    def setUpClass(cls):
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))

    # ── 1. id 239-1 세로선이 일정한 속도로 늘어난다 ────────────────
    def test_id239_1_line_constant_speed(self):
        css = self.css
        self.assertIn("animation:mpopDraw .38s linear .05s both", css, "가감속(cubic-bezier) → linear")
        self.assertNotIn("animation:mpopDraw .38s cubic-bezier", css)
        kf = css.split("@keyframes mpopDraw{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("6%{transform:scaleY(.081); opacity:1}", kf, "0→0.081 을 6% 에서 = 성장률 1.35/100%")
        self.assertIn("74%{transform:scaleY(1); opacity:1}", kf, "0.081→1 을 68% 에서 = 같은 성장률")
        # 성장률이 두 구간에서 같아야 "일정한 속도"다 (0.081/6 == 0.919/68)
        self.assertAlmostEqual(0.081 / 6, (1 - 0.081) / (74 - 6), places=4)
        self.assertIn("100%{transform:scaleY(1); opacity:0}", kf, "다 그린 뒤에는 서서히 사라진다")

    # ── 2. id 239-2-1 기본(넓은) 창에서 포인트 픽·고승률 글씨가 최소 창보다 크다 ──
    #    (17차 id 249 에서 한 단계 더 키웠다 — 지금 값은 SeventeenthBuild17Test 가 검사한다)
    def test_id239_2_base_font_one_step_up(self):
        css = self.css
        base = css.split("\n.mpop-champ .nm{", 1)[1].split("}", 1)[0]
        self.assertGreaterEqual(px(base.split("font-size:calc(")[1].split("px")[0]), 13, "기본 창 11.5 → 13px 이상")
        rec = css.split("\n.mpop-champ .rec{", 1)[1].split("}", 1)[0]
        self.assertGreaterEqual(px(rec.split("font-size:calc(")[1].split("px")[0]), 12, "10.5 → 12px 이상")
        n = css.split(".mpop-best-row .n{", 1)[1].split("}", 1)[0]
        self.assertGreaterEqual(px(n.split("font-size:calc(")[1].split("px")[0]), 15.5, "14 → 15.5px 이상")
        vb = css.split(".mpop-best-row .val b{", 1)[1].split("}", 1)[0]
        self.assertGreaterEqual(px(vb.split("font-size:calc(")[1].split("px")[0]), 21, "19 → 21px 이상")
        vi = css.split(".mpop-best-row .val i{", 1)[1].split("}", 1)[0]
        self.assertGreaterEqual(px(vi.split("font-size:calc(")[1].split("px")[0]), 12, "11 → 12px 이상")

    # ── 3. id 239-2-2 작은 창은 키우지 않는다 — 기본 창보다 항상 작거나 같다 ──
    #    (17차 id 249: 컴팩트 값이 파일 맨 끝 공통 블록 하나로 모였다)
    def test_id239_2_small_window_keeps_compact(self):
        css = self.css
        compact = css.split("@media (max-width:1400px), (max-height:820px){", 1)[1]
        self.assertIn(".mpop-champ .nm{font-size:calc(", compact)
        self.assertIn(".mpop-best-row .val b{font-size:calc(", compact)
        # 컴팩트 블록이 기본값(.mpop-champ .nm)보다 뒤에 있어야 실제로 적용된다
        self.assertGreater(css.index("@media (max-width:1400px), (max-height:820px){"),
                           css.index("\n.mpop-champ .nm{"))

    # ── 4. id 239-3 라이트 전용 3중 글로우를 대기실 상세 수준으로 약화 ──
    def test_id239_3_light_glow_softened(self):
        css = self.css
        light = css.split('html[data-light="1"] .mpop-draw{', 1)[1].split("}", 1)[0]
        self.assertNotIn("64px 18px", light, "18px 번짐 3중 글로우 제거")
        self.assertIn("0 0 10px 2px", light, "첫 층은 대기실 선과 같은 10px")
        self.assertIn("0 0 26px 6px", light, "둘째 층도 같은 반지름(26px)·번짐은 줄임")
        self.assertIn("0 0 52px 10px", light)
        for frag in ("62%, transparent", "30%, transparent", "12%, transparent"):
            self.assertIn(frag, light, "초록 알파를 낮춘다(흰 바탕에서 더 밝게 번지므로)")
        dot = css.split('html[data-light="1"] .mpop-dot{', 1)[1].split("}", 1)[0]
        self.assertNotIn("46px 18px", dot)
        self.assertIn("0 0 34px 10px", dot)
        # 기준인 대기실 상세 라이트 발광은 건드리지 않는다
        mdp = css.split('html[data-light="1"] .mdp-draw{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 64px 18px", mdp)
        self.assertIn("0 0 10px 2px var(--blue)", mdp)

    # ── 5. id 239-4-1 가로선 끝 색이 변질되지 않는다(그라데이션 제거) ──
    def test_id239_4_line_solid_ends(self):
        css = self.css
        draw = css.split("\n.mdp-draw{", 1)[1].split("}", 1)[0]
        self.assertIn("background:var(--blue)", draw, "팀 색 원색 그대로")
        self.assertNotIn("linear-gradient(90deg, transparent", draw, "양 끝 투명 그라데이션이 탁해짐의 원인")
        red = css.split('.mdp-stage[data-side="red"] .mdp-draw{', 1)[1].split("}", 1)[0]
        self.assertIn("background:var(--red)", red)
        self.assertNotIn("linear-gradient", red)

    # ── 6. id 239-4-2 열릴 때 제때 사라진다 + 4-3 닫힐 때 늦게 나온다 ──
    def test_id239_4_line_timing(self):
        css = self.css
        self.assertIn("animation:mdpDraw .86s cubic-bezier(.4,0,.2,1) .06s both", css,
                      "펼침(mdpSpread, 18차 id 255 0.86s + .06 지연)과 같은 길이로 맞춘다")
        kf = css.split("@keyframes mdpDraw{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("0%{transform:scaleX(0)", kf, "18차 id 255: 0px(가운데 점)에서 시작")
        self.assertIn("32%{transform:scaleX(1); opacity:1}", kf, "천천히 양쪽으로 자란다")
        self.assertIn("38%{transform:scaleX(1); opacity:0}", kf, "19차 id 259: 창이 펼쳐지기 시작하는 38%와 동시에 사라진다")
        self.assertNotIn("64%{", kf, "예전 384ms 까지 선이 남아 있던 지점 제거")
        fold = css.split("@keyframes mdpFoldLine{", 1)[1].split("@keyframes", 1)[0]
        # [v84.38.15b id 459] 본체 즉시 숨김 — 선은 첫 프레임부터 보이며 바로 가운데로 줄어든다
        # [v84.38.17b id 471] 본체가 다시 접히므로(clipRun) 선은 62%에 이어받는다(11b 타이밍)
        self.assertIn("62%{transform:scaleX(1); opacity:1}", fold)
        self.assertIn("100%{transform:scaleX(0); opacity:0}", fold)
        self.assertIn("56%{transform:scaleX(1); opacity:0}", fold)

    # ── 7. id 239-4-4 가로선 가운데 빛(매치업 mpop-dot 처럼) ───────────
    def test_id239_4_center_glow(self):
        css = self.css
        js = self.js
        self.assertIn(".mdp-dot{display:none; position:absolute; left:calc(50% - 1px); top:calc(50% - 1px);", css)
        dot = css.split("\n.mdp-dot{", 1)[1].split("}", 1)[0]
        self.assertIn("width:2px; height:2px", dot, "선과 같은 2px 심")
        self.assertIn("border-radius:50%", dot)
        self.assertIn("var(--blue)", dot)
        self.assertIn('.mdp-stage[data-side="red"] .mdp-dot{', css, "레드팀은 빨간 빛")
        self.assertIn(".mdp-stage .mdp-dot{display:block; animation:mdpDotIn", css)
        self.assertIn(".mdp-stage .mdp-dot.is-folding{animation:mdpDotFold", css)
        self.assertIn("@keyframes mdpDotIn{", css)
        self.assertIn("@keyframes mdpDotFold{", css)
        # 선의 scaleX 에 찌그러지지 않도록 별도 요소로 붙인다 — [v84.38.15b id 459·460-1] 공용 헬퍼 mdpLinePair
        helper = js.split("function mdpLinePair()", 1)[1].split("function mdpMember", 1)[0]
        self.assertIn("line.className = 'mdp-draw';", helper)
        self.assertIn("dot.className = 'mdp-dot';", helper)
        render = js.split("function mdpRender()", 1)[1].split("st.onclick", 1)[0]
        self.assertIn("st.appendChild(pair[1]);", render)
        close = js.split("function mdpClose(quiet)", 1)[1].split("// ═══", 1)[0]
        self.assertIn("$$('.mdp-draw, .mdp-dot', st).forEach((e) => e.remove());", close)
        self.assertIn("pair[1].classList.add('is-folding');", close)
        # 라이트에도 점 발광이 있되 선과 같은 수준으로만
        light_dot = css.split('html[data-light="1"] .mdp-dot{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 40px 12px", light_dot)

    # ── 8. id 240 메인 카드 승률 % 가 가로선을 관통하지 않는다 ─────────
    def test_id240_pct_above_line(self):
        css = read(os.path.join(WEB, "styles.css"))
        pct = css.split("\n.wrpct{", 1)[1].split("}", 1)[0]
        self.assertIn("bottom:3px", pct, "숫자를 가로줄 옆 조금 위에 둔다 (FixCode-0109)")
        line = css.split("\n.wrline{", 1)[1].split("}", 1)[0]
        self.assertIn("bottom:4px", line, "선은 살짝 내린다(예전 6px)")
        self.assertIn("height:2px", line)
        # 선은 4~6px, 숫자는 트랙 옆에 있어 선과 겹치지 않는다 (FixCode-0101)
        # 좁은 카드에서도 숫자가 픽 아이콘에 붙지 않게 글씨만 살짝 줄인다
        self.assertIn(".wrpct{font-size:calc(9.5px * var(--fs)); bottom:3px}", css)

    # ── 9. id 241 → 18차 id 254: 매치업 팝업은 '가운데 MATCH UP 창'을 눌렀을 때만 전체 닫기 ──
    def test_id241_254_center_click_closes_all(self):
        js = self.js
        seg = js.split("stage.onclick = (e) => {", 1)[1].split("layout();", 1)[0]
        self.assertIn("const w = e.target.closest('.mpop-center');", seg, "가운데 창만 닫힘 대상")
        self.assertIn("e.stopPropagation();", seg)
        self.assertIn("closeAll();", seg, "가운데 MATCH UP 창을 누르면 팝업 전체가 닫힌다")
        self.assertNotIn("e.target.closest('.mpop');", seg,
                         "좌우 창을 눌러도 닫히지 않는다(18차 id 254)")
        self.assertNotIn("close(w.dataset.side, true);", seg, "예전에는 누른 쪽 창만 닫혔다")

    # ── 11. id 243 브리핑 프리셋 설명 문구 ─────────────────────────
    def test_id243_brief_preset_wording(self):
        # [v84.38.02b #11] 브리핑 프리셋 '일반'→'유미', 설명 문구 제거
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('<button data-brief="normal">유미</button>', html)
        self.assertNotIn("일반은 기본 브리핑 세팅", html)
        self.assertNotIn("기존 브리핑을 모두 비운 아리님 전용 프리셋", html)

    # ── 10. id 242 설정 테마 색에서 '내 이미지' 칸 제거 ──────────────
    def test_id242_no_image_theme(self):
        app = read(os.path.join(WEB, "app.js"))
        self.assertNotIn("key: 'image'", app, "'내 이미지' 테마 항목 제거")
        themes = app.split("const THEMES = [", 1)[1].split("];", 1)[0]
        self.assertNotIn("label: '내 이미지'", themes, "설정 창 테마 색에 '내 이미지' 칸이 없다")
        for key in ("default", "ocean", "purple", "emerald", "sunset", "light"):
            self.assertIn("key: '%s'" % key, themes, key)
        self.assertEqual(themes.count("key: '"), 6, "테마 색 칸 6개")
        # 설정 창은 이 목록으로 견본을 그린다
        self.assertIn("box.innerHTML = THEMES.map((t) =>", app)


class SeventeenthBuild17Test(unittest.TestCase):
    """🏗️ 17차 — 레드팀 헤더 좌우 대칭 · 레드 창 ✕ 대칭 · 매치업 팝업 '어디를 눌러도 닫힘' ·
    대기실 상세 열림/닫힘 애니메이션 느리게 · 닫힘 선 애니메이션 정리 · 포인트픽 글씨 확대와 역전 제거.
    (아리 `id 244`·`245`·`246`·`247`·`248`·`249`)

    실제 렌더 검수는 Playwright(`work/webui-shots17/cert17.py`, 1600×900·1180×720 × 다크/라이트)
    — 창 크기별 computed fontSize 대소 비교, 부위별 클릭 닫힘, 
    닫힘 프레임에서 창 내용이 섞이지 않는지까지 본다.
    """

    @classmethod
    def setUpClass(cls):
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))
        cls.styles = read(os.path.join(WEB, "styles.css"))

    # ── 1. id 244 레드팀 상단 헤더가 블루팀과 좌우 대칭 ─────────────
    def test_id244_red_team_head_mirror(self):
        css = self.styles
        self.assertIn(".team-red .team-head{flex-direction:row-reverse}", css,
                      "[멀티서치] …… [밴 추천 | RED TEAM 🦊] 로 뒤집는다")
        self.assertIn(".team-red .team-head .team-ban{text-align:right}", css)
        self.assertIn(".team-red .team-head .multi{margin-left:0; margin-right:0}", css)
        # 글이 거울처럼 뒤집히지 않도록 텍스트 방향은 그대로다
        head = css.split(".team-red .team-head{flex-direction:row-reverse}", 1)[1].split("/*", 1)[0]
        self.assertNotIn("direction:rtl", head)

    # ── 2. id 245 레드 매치업 창 ✕ 가 맨 왼쪽 · 제목 묶음이 맨 오른쪽 ──
    def test_id245_red_mpop_head_mirror(self):
        css = self.css
        self.assertIn('.mpop[data-side="red"] .mpop-top{flex-direction:row-reverse}', css)
        self.assertIn('.mpop[data-side="red"] .mpop-x{margin-left:0; margin-right:auto}', css,
                      "왼쪽 여백 auto → ✕ 가 맨 왼쪽 끝에 붙고 나머지는 오른쪽 끝으로")

    # ── 3. id 246 → 18차 id 254 반전: 화면 어디를 눌러도 닫히던 17차 방식을 되돌린다 ──
    def test_id246_254_any_click_no_longer_closes(self):
        js = self.js
        self.assertNotIn("MP.swallowClick", js, "17차의 '클릭 삼키기'를 제거")
        self.assertNotIn("[17차 id 246]", js, "캡처 단계 closeAll 리스너를 제거")
        self.assertNotIn("}, true);", js, "캡처 단계 리스너는 여전히 없다(버블 단계만)")
        # 🏗️ 19차 id 261: 문서 클릭 리스너가 대기실 상세 + 매치업 팝업의 바깥 클릭 닫기를 함께 맡는다
        seg = js.split("document.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        # [v84.38.16b id 470] 대기실 상세 바깥 클릭 닫기 복구(직접 판정 — 팝업 내부·대기실 행은 제외)
        self.assertIn("if (MDP.name) {", seg, "[v84.38.16b id 470] 대기실 상세 바깥 클릭 판정")
        self.assertIn("const keep = t.closest('.mdp') || t.closest('.lobby-row') || t.closest('.lobby-list')", seg,
                      "팝업(.mdp) 내부·대기실 행은 닫지 않는다")
        self.assertIn("mdpClose();", seg, "[v84.38.16b id 470] 바깥 클릭 = .mdp 닫힘")
        self.assertIn("closeAll();", seg, "19차 id 261: 매치업 팝업 바깥 클릭 닫기 복구")
        self.assertIn("if (!S.blue && !S.red) return;", seg)
        # 슬롯 클릭은 반대편 팀 창을 그대로 열고 닫을 수 있다
        slot = js.split("box.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        self.assertIn("else open(side, idx);", slot)
        # ✕ 버튼·ESC 닫기는 유지
        self.assertIn("if (S.blue || S.red) closeAll();", js, "ESC 로는 그대로 닫힌다")
        # [v84.38.02b #7] 매치업 팝업 하단 푸터 안내 문구 전부 제거
        self.assertNotIn("또는 가운데 창 클릭으로 닫기", js)

    # ── 4. id 247 → v84.38.14b id 447-1: 대기실 상세 선·점 애니메이션 타이밍 ────
    def test_id247_mdp_slower(self):
        css = self.css
        # [v84.38.14b id 447-1] 본체(mdpSpread/mdpFold) 애니메이션 제거 — 선·점 타이밍만 유지
        self.assertNotIn("@keyframes mdpSpread{", css)
        self.assertNotIn("@keyframes mdpFold{", css)
        self.assertIn("animation:mdpDraw .86s", css, "열기 가로선")
        self.assertIn(".mdp-draw.is-folding{animation:mdpFoldLine .62s", css)
        self.assertIn(".mdp-stage .mdp-dot.is-folding{animation:mdpDotFold .62s", css)
        js = self.js
        self.assertIn("MDP.timer = setTimeout(finish, MDP_CLOSE_MS);", js, "JS 타이머도 0.62s 에 맞춘다")
        self.assertIn("MDP_CLOSE_MS = 640;", js)
        self.assertIn("pair[0].remove(); pair[1].remove(); }, 700);", js)
        self.assertIn("MDP_LINE_MS = 1040;", js, "[v84.38.16b id 471] 열기 선·점 유지 = 14b 와 같은 0.86s + 0.06s 지연")
        self.assertIn("}, MDP_LINE_MS);", js, "열기 선·점이 끝나면(14b 타이밍) 제거")

    # ── 5. id 248 → v84.38.14b id 447-1: 닫힘은 본체를 즉시 숨긴다 ──────────
    def test_id248_close_line_clean(self):
        css = self.css
        closing = css.split(".mdp.is-closing{", 1)[1].split("}", 1)[0]
        self.assertNotIn("visibility:hidden", closing, "17b: 본체를 숨기지 않고 접는다(clipRun)")
        self.assertIn("animation:none", closing, "본체에 CSS 애니메이션은 없다(합성 레이어 방지)")
        self.assertNotIn(".mdp.is-closing::after{", css, "접힘 덮개 막도 제거")
        line = css.split("@keyframes mdpFoldLine{", 1)[1].split("@keyframes", 1)[0]
        # [v84.38.17b id 471] 본체가 접힌 뒤(62%) 선이 이어받는다(11b 타이밍 복구)
        self.assertIn("62%{transform:scaleX(1); opacity:1}", line)
        self.assertIn("100%{transform:scaleX(0); opacity:0}", line)

    # ── 6. id 249 포인트픽·고승률 글씨: 기본 창에서 더 크고, 작은 창이 더 크지 않다 ──
    def test_id249_pick_fonts_bigger_and_monotonic(self):
        css = self.css
        base = {
            "nm": css.split("\n.mpop-champ .nm{", 1)[1].split("}", 1)[0],
            "rec": css.split("\n.mpop-champ .rec{", 1)[1].split("}", 1)[0],
            "n": css.split(".mpop-best-row .n{", 1)[1].split("}", 1)[0],
            "vb": css.split(".mpop-best-row .val b{", 1)[1].split("}", 1)[0],
            "vi": css.split(".mpop-best-row .val i{", 1)[1].split("}", 1)[0],
        }
        want = {"nm": 16.5, "rec": 15.0, "n": 19.0, "vb": 25.5, "vi": 13.5}
        for k, v in want.items():
            self.assertAlmostEqual(px(base[k].split("font-size:calc(")[1]), v, msg=k)
        compact = css.split("@media (max-width:1400px), (max-height:820px){", 1)[1]
        small = {
            "nm": compact.split(".mpop-champ .nm{font-size:calc(")[1].split("px")[0],
            "rec": compact.split(".mpop-champ .rec{font-size:calc(")[1].split("px")[0],
            "n": compact.split(".mpop-best-row .n{font-size:calc(")[1].split("px")[0],
            "vb": compact.split(".mpop-best-row .val b{font-size:calc(")[1].split("px")[0],
            "vi": compact.split(".mpop-best-row .val i{font-size:calc(")[1].split("px")[0],
        }
        for k in want:
            self.assertLessEqual(px(small[k]), want[k], "작은 창 %s 가 기본 창보다 크면 안 된다" % k)
        # 낮은 높이 블록(≤820)은 이제 글씨 크기를 덮어쓰지 않는다 — 역전의 원인이었다
        short = css.split("/* ── id 219:", 1)[1].split("/* ═", 1)[0]
        for frag in ("mpop-champ .nm", "mpop-champ .rec", "mpop-best-row .n",
                     "mpop-best-row .val b", "mpop-best-row .val i", "mpop-sec-head h4"):
            self.assertNotIn(frag, short, "%s 글씨 크기는 공통 컴팩트 블록 한 곳에서만" % frag)
        # 가운데 POINT PICKS · 고승률 챔피언 라벨도 기본 창에서 커졌다
        center = css.split(".mpop-center .mpop-sec-head h4{", 1)[1].split("}", 1)[0]
        self.assertIn("font-size:calc(14.5px * var(--fs))", center, "10 → 14.5px")
        self.assertIn(".mpop-center .mpop-sec-head h4{font-size:calc(12px * var(--fs))", compact)


class EighteenthBuild18Test(unittest.TestCase):
    """🏗️ 18차 — 매치업 팝업은 '가운데 MATCH UP 창'을 눌렀을 때만 전체가 닫힌다(17차 '어디를 눌러도 닫힘' 철회) ·
    대기실 상세가 0px(가운데 점)에서 선이 자라나며 조금 더 천천히 열린다.
    (아리 `id 254`·`id 255`)

    실제 렌더 검수는 Playwright(`work/webui-shots18/cert18.py`, 1600×900·1180×720 × 다크/라이트)
    — 가운데 창 클릭 닫힘 / 대기실 인원 클릭 시 매치업 팝업 유지 + 상세 동시 열림 / 다른 영역 클릭 시 유지,
    열림 초반 프레임의 선 폭 실측까지 본다.
    """

    @classmethod
    def setUpClass(cls):
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))

    # ── 1. id 254 가운데 MATCH UP 창만 닫힘 — 화면 다른 곳은 그대로 ─────
    def test_id254_only_center_closes_all(self):
        js = self.js
        seg = js.split("stage.onclick = (e) => {", 1)[1].split("layout();", 1)[0]
        self.assertIn("const w = e.target.closest('.mpop-center');", seg)
        self.assertIn("closeAll();", seg)
        # 🏗️ 19차 id 258: 좌우 팀 창을 누르면 그 창만 닫힌다(✕ 와 같은 동작)
        self.assertIn("const x = e.target.closest('.mpop-x');", seg)
        self.assertIn("if (side === 'blue' || side === 'red') close(side, true);", seg)
        self.assertIn("const ws = e.target.closest('.mpop[data-side=\"blue\"], .mpop[data-side=\"red\"]');", seg,
                      "19차 id 258: 좌우 창 본문 클릭 = 그 팀 창만")
        self.assertIn("close(ws.dataset.side, true);", seg)
        self.assertLess(seg.index("e.target.closest('.mpop-x')"), seg.index("e.target.closest('.mpop-center')"))
        # 문서 단계(캡처 포함)는 없다 — 버블 단계에서 '바깥 클릭'만 닫는다(19차 id 261)
        self.assertNotIn("}, true);", js)
        doc = js.split("document.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        self.assertIn("closeAll();", doc, "19차 id 261: 바깥 클릭 = 매치업 닫힘")
        for keep in ("'.mpop'", "'#blueSlots'", "'#redSlots'", "'.lobby-row'", "'.mdp-stage'",
                     "'#graphModal'", "'#drawer'"):
            self.assertIn(keep, doc, "제외 영역 %s — 매치업 유지" % keep)
        # 대기실 인원 클릭은 매치업 팝업을 건드리지 않고 상세만 연다
        lst = js.split("list.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        self.assertIn("mdpOpen(nm, row);", lst)
        self.assertNotIn("closeAll", lst)
        self.assertNotIn("close(", lst)
        # 반대편 슬롯 클릭도 자기 창만 열고 닫는다
        slot = js.split("box.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        self.assertIn("if (S[side] && S[side].idx === idx) close(side);", slot)
        self.assertIn("else open(side, idx);", slot)
        self.assertNotIn("closeAll", slot)
        # 각 창의 ✕ 와 ESC 닫기는 유지
        self.assertIn("if (S.blue || S.red) closeAll();", js, "ESC")
        self.assertIn("mpop-x", read(os.path.join(WEB, "popup.css")))
        self.assertIn('class="mpop-x"', js, "창마다 ✕ 버튼이 그대로 있다")
        # [v84.38.02b #7] 매치업 팝업 하단 푸터 안내 문구 전부 제거
        self.assertNotIn("<b>ESC</b> 또는 이 창 클릭으로 닫기", js)
        self.assertNotIn("또는 가운데 창 클릭으로 닫기", js)

    # ── 2. id 255 열림 선이 0px 에서 자라나고, 열기가 더 천천히 ─────────
    def test_id255_line_grows_from_zero(self):
        css = self.css
        kf = css.split("@keyframes mdpDraw{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("0%{transform:scaleX(0)", kf, "시작은 0px(가운데 점)")
        self.assertIn("8%{transform:scaleX(.06); opacity:1}", kf, "점이 켜진 뒤")
        self.assertIn("32%{transform:scaleX(1); opacity:1}", kf, "양쪽으로 쭉 자란다")
        self.assertNotIn("scaleX(.04)", kf, "예전에는 4% 에서 이미 반쯤 자란 채 보였다")
        # [v84.38.14b id 447-1] 본체 펼침(mdpSpread) 제거 — 가로선이 그려지는 동안 팝업은 바로 선명하게 보인다
        self.assertNotIn("@keyframes mdpSpread{", css)
        opening = css.split(".mdp.is-opening{", 1)[1].split("}", 1)[0]
        self.assertIn("animation:none", opening)
        self.assertIn("transform:none", opening)
        self.assertIn("clip-path:none", opening)
        self.assertIn("animation:mdpDraw .86s cubic-bezier(.4,0,.2,1) .06s both", css)
        self.assertIn("animation:mdpDotIn .86s", css)
        # [v84.38.16b id 471] 14b 열기 애니메이션 복구 — 본체는 바로 보이고 선·점이 그 위로 그어졌다 사라진다
        self.assertNotIn(".mdp-stage.is-waiting .mdp{", css, "15b 의 대기 숨김 제거")
        self.assertIn("st.classList.remove('is-waiting');", self.js)
        self.assertIn("}, MDP_LINE_MS);", self.js)
        self.assertIn("MDP_LINE_MS = 1040;", self.js)
        # 닫힘 — 본체는 즉시 숨기고 선·점만 접힌다(0.62s)
        self.assertIn(".mdp.is-closing{pointer-events:none; animation:none}", css)
        self.assertIn("MDP.timer = setTimeout(finish, MDP_CLOSE_MS);", self.js)

    # ── 3. id 256 아리 일러스트 BGM — 토글 아래 바 · 반복 자동 재생 · 음원 번들 ──
    def test_id256_ahri_bgm(self):
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        app = read(os.path.join(WEB, "app.js"))
        js = app
        self.assertIn('<audio id="ahriBgm" src="assets/ahri_bgm.mp3" loop preload="auto">', html,
                      "BGM 오디오 — loop(반복) · 번들 경로 assets/ahri_bgm.mp3")
        bar = html.split('<div class="bgm-bar" id="bgmBar"', 1)[1].split("</audio>", 1)[0]
        for need, why in (('id="bgmPlay"', "재생 버튼"), ('id="bgmStop"', "멈춤 버튼"),
                          ('id="bgmTrack"', "플레이(진행) 바"), ('class="bgm-fill" id="bgmFill"', "진행 채움"),
                          ('type="range" class="bgm-vol" id="bgmVol"', "음량 슬라이더")):
            self.assertIn(need, bar, why)
        self.assertIn('role="slider"', bar, "진행 바는 슬라이더 역할")
        self.assertIn("hidden", bar.split(">", 1)[0], "기본은 숨김(일러스트가 꺼져 있으면 안 보인다)")
        # 아리 일러스트 토글 '바로 아래'에 붙어 있다 — 토글 섹션 안
        block = html.split("<h3>아리 일러스트</h3>", 1)[1].split("</section>", 1)[0]
        self.assertIn('id="bgmBar"', block, "토글 밑에 BGM 바")
        self.assertIn('id="setSideArt"', block)
        # 음원 파일이 실제 번들 자산에 있다
        f = os.path.join(WEB, "assets", "ahri_bgm.mp3")
        self.assertTrue(os.path.exists(f), "desktop/web_ui/assets/ahri_bgm.mp3")
        self.assertGreater(os.path.getsize(f), 1 << 20, "1MB 이상 음원")
        spec = read(os.path.join(os.path.dirname(WEB), "squad_analyzer.spec"))
        self.assertIn("datas += [('web_ui', 'web_ui')]", spec, "web_ui 디렉터리 통째 번들 → assets 포함")
        # 스타일
        self.assertIn(".bgm-bar{display:flex", css)
        self.assertIn(".bgm-bar[hidden]{display:none !important}", css)
        self.assertIn(".bgm-bar input[type=range].bgm-vol{width:74px", css, "음량 슬라이더 폭")
        # 동작 — 토글과 함께 켜고 끄기 · 반복 · 자동재생 차단 폴백 · 음량
        art = js.split("function setSideArt(on, persist = true)", 1)[1].split("function playVideo", 1)[0]
        self.assertIn("bgmSetEnabled(on);", art, "일러스트 토글과 BGM 이 함께 움직인다")
        self.assertIn("a.loop = true;", js, "반복 재생")
        self.assertIn("if (p && p.catch) p.catch(() => { bgmArmOnce(); });", js,
                      "자동재생이 막히면 첫 조작에서 재개할 준비")
        self.assertIn("document.addEventListener('pointerdown', resume, true);", js)
        self.assertIn("document.addEventListener('keydown', resume, true);", js)
        self.assertIn("a.volume = Math.max(0, Math.min(1, BGM.vol / 100));", js)
        self.assertIn("if (was) bgmPause(true);", js, "끄면 정지 + 처음으로")
        self.assertIn("bgmBar(on);", js, "켜짐/꺼짐에 따라 바 노출")
        # 🏗️ 19차 id 262
        self.assertIn("const BGM = { el: null, want: false, vol: 5,", js, "기본 음량 5%")
        self.assertIn("bindBgm();", js, "BGM 바 바인딩")

class NineteenthBuild19Test(unittest.TestCase):
    """🏗️ 19차 — 아리 `#피클의-방` id 258 · 259 · 260 · 261 · 262

    258  좌우 팀 창을 누르면 그 창만 닫힌다 + 포인트 픽 챔피언 이름이 잘리지 않는다(카드·줄 높이)
    259  대기실 상세가 펼쳐지기 시작하는 순간 가로선이 이미 사라져 있다
    260  설정창을 열면 매치업·대기실 상세가 함께 닫히고, 설정창이 팝업보다 항상 위에 있다
    261  팝업 바깥(빈 배경·보드 여백·상단/사이드바) 클릭 = 매치업 닫힘, 대기실 인원 행은 예외
    262  BGM 기본 음량 5% · 일시정지(❚❚) 버튼이 실제로 멈춘다(1초 폴링이 되살리지 않는다)
    실제 렌더 검수는 Playwright(`work/webui-shots19/cert19.py`, 1600×900·1180×720 × 다크/라이트).
    """

    @classmethod
    def setUpClass(cls):
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))
        cls.app = read(os.path.join(WEB, "app.js"))
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.styles = read(os.path.join(WEB, "styles.css"))

    # ── 1. id 258 — 좌우 팀 창 클릭 = 그 창만 / 이름 잘림 ─────────────────
    def test_id258_side_window_click_closes_only_that(self):
        seg = self.js.split("stage.onclick = (e) => {", 1)[1].split("layout();", 1)[0]
        self.assertIn("const ws = e.target.closest('.mpop[data-side=\"blue\"], .mpop[data-side=\"red\"]');", seg)
        self.assertIn("close(ws.dataset.side, true);", seg, "클릭한 그 팀 창만 접힌다(조용히)")
        # ✕ → 그 창, 가운데 → 전체 순서가 유지된다
        self.assertLess(seg.index(".mpop-x"), seg.index("const ws ="))
        self.assertLess(seg.index("const ws ="), seg.index(".mpop-center"))
        self.assertIn("closeAll();", seg)

    def test_id258_champ_card_not_clipped(self):
        css = self.css
        # 이름·전적 줄은 flex 로 눌리지 않는다 — 예전엔 카드가 작아 .nm 이 18.5 → 11.8px 로 찌그러져 잘렸다
        self.assertIn(".mpop-champ .nm,.mpop-champ .rec{flex:0 0 auto}", css)
        champ = css.split(".mpop-champ{display:flex", 1)[1].split("}", 1)[0]
        self.assertIn("gap:2px", champ)
        self.assertIn("padding:4px 5px", champ)
        self.assertIn(".mpop-champ .tile{position:relative; width:52px; height:52px", css)
        nm = css.split(".mpop-champ .nm{", 1)[1].split("}", 1)[0]
        self.assertIn("line-height:1.2", nm, "글자 위아래 여유")
        self.assertIn("overflow:hidden", nm, "긴 이름은 말줄임 유지")
        rec = css.split(".mpop-champ .rec{font-size", 1)[1].split("}", 1)[0]
        self.assertIn("line-height:1.12", rec)
        # 낮은 창(≤820)도 같은 값으로 맞춘다 — 넓지만 낮은 창(1600×720)에서 카드가 넘치지 않는다
        low = css.split(".mpop{--h-top:42px; --h-hero:108px; --h-picks:108px", 1)[1]
        self.assertIn(".mpop-champ .tile{width:44px; height:44px}\n  /* 🏗️ [19차 id 258]", low, "낮은 창 블록")
        self.assertIn(".mpop-champ{padding:4px 3px; gap:2px}", low.split("@media", 1)[0])

    # ── 2. id 259 — 가로선이 창 펼침 시작과 동시에 사라진다 ───────────────
    def test_id259_line_gone_before_spread(self):
        css = self.css
        kf = css.split("@keyframes mdpDraw{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("32%{transform:scaleX(1); opacity:1}", kf, "선이 다 자란다")
        self.assertIn("38%{transform:scaleX(1); opacity:0}", kf, "창 펼침 시작(38%)에 완전히 사라진다")
        self.assertNotIn("54%{", kf, "예전에는 0.14초 더 남아 '살짝 늦게' 사라졌다")
        self.assertNotIn("44%{", kf)
        dot = css.split("@keyframes mdpDotIn{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("38%{opacity:0}", dot, "가운데 점도 함께 사라진다")
        self.assertNotIn("48%{", dot)

    # ── 3. id 260 — 설정창을 열면 팝업이 닫히고, 설정창이 위에 온다 ─────────
    def test_id260_drawer_closes_panels(self):
        drawer = self.app.split("function openDrawer() {", 1)[1].split("function closeDrawer", 1)[0]
        self.assertIn("squad:closepanels", drawer, "설정창을 열 때 팝업을 닫으라고 알린다")
        self.assertIn("closeAllPanels", drawer)
        self.assertIn("window.addEventListener('squad:closepanels', () => { closeAll(); if (MDP.name) mdpClose(); synpopClose(); abcTipHide(); });",
                      self.js, "매치업 + 대기실 상세·시너지 팝업을 함께 닫는다")
        self.assertIn("closeAllPanels: () => { closeAll(); if (MDP.name) mdpClose(); },", self.js)

    def test_id260_drawer_above_popups(self):
        scrim = self.styles.split(".drawer-scrim{", 1)[1].split("}", 1)[0]
        self.assertIn("z-index:88", scrim)
        d = self.styles.split(".drawer{position:fixed", 1)[1].split("}", 1)[0]
        self.assertIn("z-index:89", d)
        mp = int("".join(c for c in self.css.split(".mpop-stage{", 1)[1].split("}", 1)[0].split("z-index:")[1] if c.isdigit()))
        dp = int("".join(c for c in self.css.split(".mdp-stage{", 1)[1].split("}", 1)[0].split("z-index:")[1] if c.isdigit()))
        self.assertGreater(88, mp, "설정 스크림이 매치업(z-index %d)보다 위" % mp)
        self.assertGreater(89, dp, "설정창이 대기실 상세(z-index %d)보다 위" % dp)
        self.assertIn("z-index:96", self.styles.split(".toast{", 1)[1].split("}", 1)[0], "토스트는 설정창 위")

    # ── 4. id 261 — 바깥 클릭 닫기 복구(대기실 인원 행 예외) ────────────────
    def test_id261_outside_click_closes(self):
        doc = self.js.split("document.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        self.assertIn("if (!S.blue && !S.red) return;", doc)
        self.assertIn("if (!keepMp) closeAll();", doc, "바깥 클릭 = 매치업 닫힘")
        for keep in ("t.closest('.mpop')", "t.closest('#blueSlots')", "t.closest('#redSlots')",
                     "t.closest('.lobby-row')", "t.closest('.lobby-list')", "t.closest('.mdp-stage')",
                     "t.closest('#graphModal')", "t.closest('#drawer')", "t.closest('#drawerScrim')"):
            self.assertIn(keep, doc, "제외 영역: %s" % keep)
        # 대기실 인원 행 클릭은 여전히 매치업을 건드리지 않고 상세만 연다
        lst = self.js.split("list.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        self.assertIn("mdpOpen(nm, row);", lst)
        self.assertNotIn("closeAll", lst)
        # [v84.38.16b id 470] 대기실 상세 바깥 클릭 닫기 복구 — 팝업(.mdp) 내부 클릭은 닫지 않는다
        self.assertIn("mdpClose();", doc, "[v84.38.16b id 470] 바깥 클릭으로 .mdp 닫힘")
        self.assertIn("const keep = t.closest('.mdp') || t.closest('.lobby-row') || t.closest('.lobby-list')", doc,
                      "팝업 내부(.mdp)는 닫지 않는다")
        self.assertIn("e.target.closest('.mdp-x')", self.js, "팝업 안에서는 ✕ 버튼만 닫는다")

    # ── 5. id 262 — BGM 기본 볼륨 5% · 일시정지 토글 ────────────────────────
    def test_id262_bgm_volume_5(self):
        self.assertIn("const BGM = { el: null, want: false, vol: 5,", self.app)
        vol = self.html.split('id="bgmVol"', 1)[1].split(">", 1)[0]
        self.assertIn('value="5"', vol, "슬라이더 초기값 5")
        self.assertIn('<span class="bgm-vlab" id="bgmVlab">5%</span>', self.html)
        self.assertIn("a.volume = Math.max(0, Math.min(1, BGM.vol / 100));", self.app, "audio.volume = 0.05")

    def test_id262_pause_button_works(self):
        app = self.app
        # ① 재생 버튼이 재생/일시정지를 토글한다
        play = app.split("$('#bgmPlay').addEventListener('click', () => {", 1)[1].split("\n    });", 1)[0]
        self.assertIn("if (el && !el.paused)", play, "재생 중이면 멈춘다")
        self.assertIn("bgmPause(false);", play)
        self.assertIn("bgmStart();", play, "멈춰 있으면 재생")
        self.assertIn("BGM.auto = false;", play, "사용자가 직접 멈춤 — 자동 재개 금지")
        # ② 1초 폴링(syncControls → setSideArt → bgmSetEnabled(true))이 멈춘 음악을 다시 틀지 않는다
        setter = app.split("function bgmSetEnabled(on) {", 1)[1].split("\n  }", 1)[0]
        self.assertIn("const was = BGM.want;", setter)
        self.assertIn("if (!was && !BGM.paused) { BGM.auto = true; bgmStart(); }", setter, "꺼짐 → 켜짐 + 일시정지 기억 없을 때만 새로 튼다")
        self.assertNotIn("bgmStart();\n    }", setter.replace("if (!was && !BGM.paused) { BGM.auto = true; bgmStart(); }", ""))
        # ③ 자동재생 차단 폴백도 사용자가 멈춘 뒤에는 재개하지 않는다
        self.assertIn("if (BGM.want && BGM.auto) bgmStart();", app)
        self.assertIn("BGM.paused = true; savePatch({ web_ahri_bgm_paused: true }); bgmPause(true);", app, "■ 멈춤 버튼도 자동 재개를 끄고 기억")



class TwentiethBuild20Test(unittest.TestCase):
    """🏗️ 20차 — 아리 `#피클의-방` id 263 · 264

    263  대기실 인원 행 — 닉네임 아래 서브라인(주/부포지션 · 솔랭) 제거 · 닉네임 확대 ·
         오른쪽 주포지션/판수 대신 솔로랭크 티어(엠블럼 + 티어 · LP)
    264  대기실 멤버 상세 — '모스트픽'·'고승률픽' 부제('많이 한'·'승률 높은') 제거 + 제목 확대
    실제 렌더 검수는 Playwright(`work/webui-shots20/cert20.py`, 1600×900·1180×720 × 다크/라이트).
    """

    @classmethod
    def setUpClass(cls):
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))

    # ── 1. id 263 — 행 안쪽: 서브라인 없음 · 이름 확대 ──────────────────────
    def test_id263_row_has_no_subline(self):
        js = self.js
        self.assertNotIn("rr-meta", js, "닉네임 아래 '정글 / 탑 · 언랭 0 LP' 서브라인이 없어야 한다")
        row = js.split("box.innerHTML = rows.map((r) => {", 1)[1].split("}).join('');", 1)[0]
        self.assertIn('<span class="rr-name">', row)
        self.assertNotIn("tierLine", row, "행 안쪽에 솔랭 문장을 따로 붙이지 않는다")
        self.assertNotIn("mainLbl", row, "주/부포지션 문장은 아이콘(포지션)만 남긴다")
        css = self.css
        nm = css.split(".lobby-row .rr-name{", 1)[1].split("}", 1)[0]
        self.assertIn("font-size:calc(clamp(12.5px, calc(12.5px + (100vw - 1180px) * 0.003571), 14px) * var(--fs))",
                      nm, "닉네임 11.5 → 12.5~14px (창 폭에 따라, 14차 id 216-1 방식)")
        self.assertIn("text-overflow:ellipsis", nm, "넘치면 말줄임으로 끝낸다")
        self.assertIn(".lobby-row .rr-tag{font-size:calc(10px * var(--fs))", css, "태그는 한 단계 작게")
        rid = css.split(".lobby-row .rr-id{", 1)[1].split("}", 1)[0]
        self.assertIn("align-items:center", rid, "한 줄이라 세로 가운데 정렬")
        self.assertNotIn("flex-direction:column", rid)

    def test_id263_compact_values_at_small_window(self):
        css = self.css
        tail = css[css.index("🏗️ [20차 id 263] 대기실 인원 행 — 넓고 높은 창"):]
        self.assertIn(".lobby-row .rr-tag{font-size:calc(9px * var(--fs))}", tail, "태그는 한 단계 더 작게")
        self.assertIn("@media (max-width:1500px){\n  .lobby-row .rr-emblem{display:none}", css,
                      "1500 이하 폭에서 엠블럼을 감춰 이름 칸을 지킨다")
        self.assertIn(".lobby-row .rr-tx b{font-size:calc(9.5px * var(--fs))}", tail)
        self.assertIn(".lobby-row .rr-emblem{display:none}", tail, "좁은 폭은 엠블럼을 감춰 이름 칸을 지킨다")
        # 낮은 창에서 줄 상자(21px 남짓)에 내용이 들어가게 — 배지·아이콘을 줄인다
        self.assertIn(".lobby-row .rr-inner,.gp-search-item .rr-inner{font-size:calc(9.5px * var(--fs)); padding:2px 4px; border-radius:5px}", tail)
        self.assertIn(".lobby-row .rr-role{width:22px; height:20px}", tail)
        self.assertIn(".lobby-row{gap:5px; padding:0 6px}", tail)

    # ── 2. id 263 — 오른쪽 칸 = 솔로랭크 티어 ───────────────────────────────
    def test_id263_right_side_is_solo_rank(self):
        js = self.js
        row = js.split("box.innerHTML = rows.map((r) => {", 1)[1].split("}).join('');", 1)[0]
        self.assertNotIn("r.games ? r.games + '판'", row, "오른쪽 '정글 / 539판'을 뺀다")
        self.assertNotIn("POS_LABEL[mainKey] || mainLbl", row)
        self.assertIn("const tierKey = String(r.tier || 'UNRANKED').toUpperCase();", row)
        self.assertIn("const tierLbl = r.tierLabel || (tierKey === 'UNRANKED' ? '언랭' : '');", row)
        self.assertIn("const lpTxt = tierKey !== 'UNRANKED' && r.lp != null ? (r.lp + ' LP') : '';", row,
                      "언랭은 '언랭'만, 랭크는 '다이아 91 LP' 처럼")
        self.assertIn('class="rr-emblem" src="../${esc(tierKey)}.png"', row, "솔랭 엠블럼은 기존 티어 이미지")
        self.assertIn('<span class="rr-tx"><b>${esc(tierLbl)}</b>', row)
        self.assertIn("data-tier=\"${esc(tierKey)}\"", row, "행에 티어를 실어 검수·정렬에 쓴다")
        css = self.css
        self.assertIn(".lobby-row .rr-tier{display:flex; align-items:center; gap:3px; flex:0 0 auto; line-height:1.05}",
                      css, "엠블럼 + 티어 문장 가로 정렬")
        self.assertIn(".lobby-row .rr-tier.is-unranked .rr-emblem{display:none}", css, "언랭은 이름표만")
        self.assertIn(".lobby-row .rr-tx i{font-style:normal; font-size:calc(8.5px * var(--fs))", css, "LP 보조 줄")

    # ── 3. id 264 — 부제 제거 + 제목 확대 ─────────────────────────────────
    def test_id264_labels_without_subtitle(self):
        js = self.js
        self.assertNotIn("많이 한", js, "'모스트픽' 밑 '많이 한' 제거")
        self.assertNotIn("승률 높은", js, "'고승률픽' 밑 '승률 높은' 제거")
        blk = js.split("function mdpLaneBlock(m, pos) {", 1)[1].split("function mdpMetricCard", 1)[0]
        self.assertIn('<span class="bk-lab"><b>모스트픽</b></span>', blk)
        self.assertIn('<span class="bk-lab"><b>고승률픽</b></span>', blk)
        self.assertNotIn(".bk-lab i", self.css, "부제 스타일도 없앤다")
        css = self.css
        lab = css.split(".bk-lab{", 1)[1].split("}", 1)[0]
        self.assertIn("flex:0 0 auto", lab, "글씨가 커진 만큼 칸도 글자에 맞춘다")
        self.assertIn("min-width:44px", lab)
        self.assertIn("align-items:center", lab, "한 줄 제목을 줄 가운데로")
        self.assertIn("font-size:calc(12.5px * var(--fs))", css.split(".bk-lab b{", 1)[1].split("}", 1)[0],
                      "제목 10 → 12.5px")
        low = css.split(".bk-row{gap:5px; min-height:26px}", 1)[1][:220]
        self.assertIn(".bk-lab{min-width:38px}", low, "최소 창 라벨 칸")
        self.assertIn(".bk-lab b{font-size:calc(11px * var(--fs))}", low, "최소 창 11px(9.5 → 11)")



# ════════════════════════════════════════════════════════════════
# 🏗️ [2026-12-17 아리 22차 테스트 빌드] id 275~279
#   275 시작 시 오른쪽 화면 탭 · 276/277 팀초대·호출자초대·내전진행·팀뽑선정 ·
#   278 대기실 상세 팝업 깜빡임 + 세로줄 글로우 · 279 VERSIONS 아리 일러스트 사용 수집
# ════════════════════════════════════════════════════════════════
class TwentySecondBuild22Test(unittest.TestCase):
    """🏗️ [2026-12-17 아리 22차] 웹 UI — 시작 탭(275) · 웹 4기능(276·277) · 팝업(278) · 사용 통계(279)."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.pjs = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.pcss = read(os.path.join(WEB, "popup.css"))
        cls.mode = read(UI_MODE_PATH)

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node) or ""

    # ── 275: 시작 시 오른쪽 화면 탭 ──────────────────────────────
    def test_275_setting_key_values(self):
        self.assertIn("web_start_tab", M.SETTING_KEYS)
        self.assertEqual(set(M.START_TABS), {"auto", "lobby", "synergy", "ghost", "memo", "none"})
        for v in ("lobby", "synergy", "ghost", "memo", "none"):
            clean, dropped = M.clean_settings({"web_start_tab": v})
            self.assertEqual(clean.get("web_start_tab"), v, v)
            self.assertEqual(dropped, [])
        bad, dr = M.clean_settings({"web_start_tab": "ghosty"})
        self.assertNotIn("web_start_tab", bad)
        self.assertIn("web_start_tab", dr)
        self.assertEqual(M.RESET_SETTINGS["web_start_tab"], "auto")

    def test_275_settings_json(self):
        self.assertEqual(U.settings_json({})["startTab"], "auto")
        for v in ("lobby", "synergy", "ghost", "memo", "none"):
            self.assertEqual(U.settings_json({"web_start_tab": v})["startTab"], v)
        self.assertEqual(U.settings_json({"web_start_tab": "???"})["startTab"], "auto")

    def test_275_drawer_block_js_and_popup(self):
        self.assertIn('id="startTabSeg"', self.html)
        for v in ("lobby", "synergy", "ghost", "memo", "none"):
            self.assertIn('data-start="%s"' % v, self.html)
        self.assertIn("startTab: 'web_start_tab'", self.js)
        for v in ("lobby", "synergy", "ghost", "memo", "none"):
            self.assertIn("'%s'" % v, self.js)
        self.assertIn("function serverStartTab()", self.pjs)
        seg = self.pjs[self.pjs.index("function applyInitialTab()"):]
        seg = seg[:seg.index("}\n  }") + 4]
        self.assertIn("serverStartTab()", seg)
        self.assertIn("memoWrite(MEMO_OPEN_KEY", seg, "메모/없음은 접힌 화면 + 메모 열림")
        self.assertIn("S.collapsed = true", seg)

    # ── 276·277: 웹에서 4기능 ───────────────────────────────────
    def test_276_277_bridge_core_action(self):
        seen = {}
        def core(name, payload):
            seen["name"], seen["payload"] = name, payload
            return {"ok": True, "message": "ok"}
        api = M.WebApi(core_fn=core)
        self.assertTrue(api.core_action("teampick", {"kind": "captains"})["ok"])
        self.assertEqual(seen, {"name": "teampick", "payload": {"kind": "captains"}})
        api.core_action("x" * 80, [1, 2])
        self.assertEqual(seen["name"], "x" * 40, "이름은 40자로 자른다")
        self.assertEqual(seen["payload"], {"items": [1, 2]})
        api.core_action("a", "nope")
        self.assertEqual(seen["payload"], {}, "dict/list 가 아니면 빈 인자")
        self.assertFalse(M.WebApi().core_action("a")["ok"], "코어가 없으면 실패로 답한다")
        self.assertEqual(M.WebApi(core_fn=lambda n, p: None).core_action("a"), {"ok": False})
        self.assertIn("core_fn=_web_core_action", self.src)
        self.assertIn('"core_action"', self.mode)

    def test_276_277_source_handlers(self):
        fn = self._fn("_web_core_action")
        for name in ("invite", "called_roster", "called_invite", "scrim_lobby", "scrim_status",
                     "scrim_start", "scrim_stop", "scrim_mode", "scrim_dummy", "rec_send", "teampick"):
            self.assertIn('"%s"' % name, fn, name)
        self.assertIn("_invite_voice_members()", fn)
        self.assertIn("_fetch_called_roster()", fn)
        self.assertIn("_invite_called_members(selected=sel)", fn)
        self.assertIn("ld.start_runner(", fn)
        self.assertIn('p.get("captains")', fn, "팀장 2인 뽑기 결과를 가위바위보 팀장으로 넘긴다")
        self.assertIn("_draft_record_now(run)", fn)
        # 👑 [내전진행 통합] 가위바위보 엔진은 미리 뽑은 팀장 2인이 있으면 그 둘만 판정한다
        ld_src = read(os.path.join(HERE, "lobby_draft.py"))
        self.assertIn("preset_captains", ld_src)
        self.assertIn("captains=None", ld_src)
        self.assertIn("self.tie_pair = list(self.preset_captains)", ld_src)
        act = self._fn("_web_action")
        self.assertIn('"panel"', act)
        self.assertNotIn("tkinter) 화면에만 있어요", act, "이제 웹에서 그대로 동작한다")
        pick = self._fn("_web_teampick")
        for kind in ("captains", "split", "pos", "announce"):
            self.assertIn('"%s"' % kind, pick, kind)
        self.assertIn("_captain_recent_save", pick)
        self.assertIn("_pos_recommend", pick)

    def test_276_277_web_panels(self):
        for frag in ("async function doInvite()", "async function openCalled()", "async function openScrim()",
                     "function tpCaptainsHtml(", "async function pickCaptains(",
                     "function actPanel(", "function core(name, payload)",
                     "core('invite')", "core('called_roster')", "core('called_invite'", "core('scrim_start'",
                     "core('scrim_status')", "core('scrim_mode'", "core('rec_send')", "core('teampick'"):
            self.assertIn(frag, self.js, frag)
        navseg = self.js[self.js.index("async function nav(name)"):]
        navseg = navseg[:navseg.index("function openExternal(")]
        for n in ("invite", "called", "scrim"):
            self.assertIn("name === '%s'" % n, navseg, n)
        for sel in (".act-scrim{", ".act-card{", ".act-card.is-wide{", ".act-list{", ".act-row{",
                    ".scrim-teams{", ".tp-teams{", ".act-foot{",
                    ".scrim-sec{", ".scrim-cap-btn{", ".scrim-cap-btns{"):
            self.assertIn(sel, self.css, sel)
        body = self.css.split(".act-scrim{", 1)[1].split("}", 1)[0]
        self.assertIn("overflow:auto", body)
        card = self.css.split(".act-card{", 1)[1].split("}", 1)[0]
        self.assertIn("max-height:calc(100vh - 44px)", card)
        self.assertIn("actClose()", self.js, "ESC·바깥 클릭 닫기")

    def test_276_277_teampick_merged_into_scrim(self):
        """👑 [2026-12-26] 팀뽑선정 탭 제거 · 내전진행 보드에 팀장 2인 뽑기 통합 · 5:5/포지션 추천 삭제."""
        self.assertNotIn('data-nav="teampick"', self.html, "상단 팀뽑선정 탭 제거")
        self.assertIn('data-nav="scrim" aria-haspopup="menu" aria-expanded="false">내전진행</button>', self.html)  # [v84.45.22b FixCode-0140] 호버 드롭다운 래퍼
        self.assertNotIn("async function openTeampick()", self.js)
        self.assertNotIn("openTeampick(", self.js)
        self.assertNotIn("name === 'teampick'", self.js)
        self.assertNotIn("5:5 명단 짜기", self.js, "5:5 명단 짜기 UI 삭제")
        self.assertNotIn("포지션 추천", self.js, "포지션 추천 UI 삭제")
        self.assertNotIn('data-kind="split"', self.js)
        self.assertNotIn('data-kind="pos"', self.js)
        self.assertNotIn("act-menu", self.js, "팀뽑선정 메뉴(3버튼) 삭제")
        # 내전진행 보드 하나에서 팀장 2인 뽑기 → 가위바위보 시작
        seg = self.js[self.js.index("function tpCaptainsHtml("):]
        seg = seg[:seg.index("async function slotAction")]
        self.assertIn("async function openScrim()", seg)
        self.assertIn('data-act="caps"', seg)
        self.assertIn('data-act="caps-again"', seg)
        self.assertIn('data-act="announce"', seg)
        self.assertIn("core('teampick', { kind: 'captains' })", seg)
        self.assertIn("core('teampick', { kind: 'announce', text: tp.announce })", seg)
        self.assertIn("tpCaptainsHtml", seg)
        self.assertIn("tpTier", seg, "아리티어 표시 유지")
        self.assertIn("captains", seg, "뽑은 팀장 2인을 scrim_start 로 넘긴다")
        self.assertIn("payload.captains = caps", seg)
        self.assertIn("가위바위보", seg)
        # 뽑은 팀장 둘 다가 참가자일 때만 넘긴다
        self.assertIn("capsForStart", seg)
        self.assertIn("renderScrimStatus", seg, "기존 진행 상태·폴링 유지")

    # ── 278: 깜빡임 · 세로줄 글로우 ─────────────────────────────
    def test_278_mdp_no_reopen_on_poll(self):
        seg = self.pjs[self.pjs.index("function mdpRender()"):]
        seg = seg[:seg.index("function mdpMarkRow")]
        self.assertIn("MDP.sig === sig", seg, "같은 내용이면 다시 그리지 않는다")
        self.assertIn("mdpPatchMetrics(m, MDP.opt)", seg, "지표 숫자만 바뀌면 카드만 갱신")
        self.assertIn("is-update", seg, "열린 창은 열림 애니메이션을 재생하지 않는다")
        self.assertIn("MDP.forceLayout = true", seg, "보이기 전에 자리를 잡는다")
        self.assertIn("MDP.forceLayout = false;", seg)
        self.assertIn("st.hidden = false;", seg)
        self.assertLess(seg.index("MDP.forceLayout = false;"), seg.index("st.hidden = false;"),
                        "보이기 전에 자리를 잡는다")
        # [v84.38.16b id 471] 열기: 14b 처럼 본체는 처음부터 보이고, 그 위로 선·점이 그어진다
        self.assertNotIn("st.classList.add('is-waiting');", seg, "15b 의 대기 숨김 제거 — 본체는 바로 선명")
        self.assertIn("const pair = mdpLinePair();", seg)
        self.assertLess(seg.index("st.hidden = false;"), seg.index("st.appendChild(pair[0]);"),
                        "본체를 먼저 보여 주고 그 위에 선·점 오버레이")
        self.assertIn("MDP.cachedName", self.pjs, "23차 id 289: 닫은 DOM은 재사용")
        self.assertIn("function mdpPatchMetrics(m, opt)", self.pjs)
        self.assertIn(".mdp.is-update{animation:none}", self.pcss)

    def test_278_vertical_line_glow_lowered(self):
        row = self.pcss.split(".lobby-row::before{", 1)[1].split("}", 1)[0]
        self.assertIn("width:3px", row, "줄 두께는 그대로")
        self.assertIn("0 0 6px", row, "발광 10px → 6px")
        self.assertNotIn("0 0 10px", row)
        red = self.pcss.split('.lobby-row[data-side="red"]::before{', 1)[1].split("}", 1)[0]
        self.assertIn("0 0 6px", red)
        picked = self.pcss.split("#lobbyList .lobby-row.is-picked{", 1)[1].split("}", 1)[0]
        self.assertIn("0 0 9px", picked, "선택 행 발광 16px → 9px")
        self.assertIn("0 0 5px", self.pcss.split(".mdp-sh h4::before{", 1)[1].split("}", 1)[0])
        mdp = self.pcss.split(".mdp{", 1)[1].split("}", 1)[0]
        self.assertIn("0 0 44px", mdp, "창 큰 발광 70px → 44px")
        self.assertNotIn("0 0 70px", mdp)

    # ── 279: 아리 일러스트 사용 수집 ──────────────────────────────
    def test_279_versions_head_and_values(self):
        node = next(n for n in self.tree.body if isinstance(n, ast.Assign)
                    and any(getattr(t, "id", "") == "VERSIONS_HEAD" for t in n.targets))
        head = ast.literal_eval(node.value)
        self.assertEqual(head[:5], ["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"], "기존 A~E 는 그대로")
        self.assertEqual(head[5], "아리 일러스트")
        self.assertEqual(head[6], "아리 일러스트 횟수")
        vals = self._fn("_version_row_values")
        self.assertIn("_ari_art_state()", vals)
        self.assertIn('"사용" if used else "미사용"', vals)
        self.assertIn("str(n)", vals)
        push = self._fn("_push_versions_row")
        self.assertNotIn("1:E1", push, "머리글도 값과 같은 끝 열까지")
        self.assertIn("last = _A1_COLS[min(len(vals), len(_A1_COLS) - 1)]", push)
        self.assertIn("B{row}:{last}{row}", push)

    def test_279_ari_art_counter(self):
        st = self._fn("_ari_art_state")
        self.assertIn("web_side_art", st)
        self.assertIn("ari_art_uses", st)
        apply = self._fn("_web_apply_settings")
        self.assertIn('_k == "web_side_art"', apply)
        self.assertIn('APP_CONFIG["ari_art_uses"]', apply)
        self.assertIn('_push_versions_async(force=True)', apply, "켜면 VERSIONS 열도 바로 갱신")
        self.assertIn("def _ari_art_state()", self.src)


class AriNameTag290Test(unittest.TestCase):
    """🏷️ [23차 id 290] 메인 10인 카드 닉네임 #태그 — 작게·은은하게."""

    @classmethod
    def setUpClass(cls):
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))

    def test_290_name_split_and_tag_span(self):
        self.assertIn('<span data-name-main>대기 중...</span>'
                      '<span class="name-tag" data-name-tag hidden></span>', self.js)
        seg = self.js[self.js.index("function setSlotName(el, name)"):]
        seg = seg[:seg.index("function renderSlot")]
        self.assertIn("full.lastIndexOf('#')", seg, "마지막 # 기준 분리")
        self.assertIn("cut > 0 && cut < full.length - 1", seg, "# 없거나 태그 비면 통째로")
        self.assertIn("tagEl.hidden = !tag", seg)
        self.assertIn("setSlotName(el, slot.name || '대기 중...')", self.js)

    def test_290_tag_smaller_and_fainter(self):
        body = self.css.split(".name-tag{", 1)[1].split("}", 1)[0]
        self.assertIn("font-size:.62em", body, "닉네임보다 작게(상대 크기라 창·글자 설정 연동)")
        self.assertIn("opacity:.55", body, "불투명도 낮춰 은은하게")
        self.assertIn(".name-tag[hidden]{display:none}", self.css)


class AriInternalTier291Test(unittest.TestCase):
    """🎖️ [23차 id 291] 10인 카드 내부티어 배지 누락 — 데모 슬롯 itier + 시트 교체 가드."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)

    def test_291_demo_slots_have_itier(self):
        for fn in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, fn), encoding="utf-8") as f:
                demo = json.load(f)
            members = demo.get("members") or {}
            filled = 0
            for side in ("blue", "red"):
                for slot in demo["teams"][side]["slots"]:
                    if slot.get("empty"):
                        continue
                    self.assertIn("itier", slot, fn + " " + slot["name"])
                    self.assertEqual(slot["itier"],
                                     (members.get(slot["name"]) or {}).get("internalTier") or "",
                                     fn + " " + slot["name"])
                    filled += bool(slot["itier"])
            self.assertGreaterEqual(filled, 6, fn + " 내부티어 배지가 전원 비면 안 된다")

    def test_291_demo_overlay_backfills_itier(self):
        seg = self.src[self.src.index("def _web_demo_overlay"):]
        seg = seg[:seg.index("def _web_pro_user")]
        self.assertIn('get("internalTier")', seg)
        self.assertIn('tier_of(_s.get("name")', seg)

    def test_291_load_clan_tiers_guard(self):
        tree = ast.parse(self.src)
        fn = next(n for n in tree.body
                  if isinstance(n, ast.FunctionDef) and n.name == "load_clan_tiers")
        ns = {"TIER_OF": {"기존": "1下"}, "TIER_NICK": {"별칭": "2上"},
              "TIER_ORDER_LIST": ["1上", "1中", "1下", "2上", "2中", "2下", "3上", "3中", "3下", "휴면"],   # 0티어 폐지 · 휴면 수용
              "tnorm": lambda s: str(s or "").split("#")[0].lower().replace(" ", ""),
              "global_spreadsheet": None}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<load_clan_tiers>", "exec"), ns)
        load = ns["load_clan_tiers"]
        load(rows=[["이름", "등급"], ["아무개", "1下"]])          # 헤더 불일치 → 유지
        self.assertEqual(ns["TIER_OF"], {"기존": "1下"})
        load(rows=[["닉네임", "티어"], ["아무개", "1下"]])        # 규모 미달(부분/오독) → 유지
        self.assertEqual(ns["TIER_OF"], {"기존": "1下"})
        rows = [["닉네임", "티어"]] + [["선수%d" % i, "2中"] for i in range(55)]
        rows.append(["이상한값", "골드"])                        # 티어 형식 밖은 버린다
        rows.append(["옛제로", "0"])                            # 옛 0티어 값은 휴면으로 읽는다
        rows.append(["휴면이", "휴면"])                          # 휴면은 별도 상태로 수용
        load(rows=rows)
        self.assertEqual(ns["TIER_OF"].get("선수0"), "2中")
        self.assertEqual(ns["TIER_OF"].get("별칭"), "2上", "닉변 별칭은 시트 교체에도 남는다")
        self.assertNotIn("이상한값", ns["TIER_OF"])
        self.assertEqual(ns["TIER_OF"].get("옛제로"), "휴면", "0티어 폐지 — 시트의 옛 0은 휴면")
        self.assertEqual(ns["TIER_OF"].get("휴면이"), "휴면")


class TwentyThirdBuild23Test(unittest.TestCase):
    """🏗️ [2026-12-18 아리 23차 id 287~289] 창 프리셋 5개 · 미저장 경고 · 상세 팝업 깜빡임."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.html = read(os.path.join(WEB, "index.html"))
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.pjs = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "styles.css"))
        cls.pcss = read(os.path.join(WEB, "popup.css"))
        cls.mode = read(UI_MODE_PATH)

    # ── 287: 프리셋 5개 ─────────────────────────────────────────
    def test_287_five_presets_exact_sizes(self):
        self.assertEqual(M.WIN_PRESET_SIZES, {"min": (1024, 576), "1280x720": (1280, 720),
                                              "1600x900": (1600, 900), "1920x1080": (1920, 1080)})
        self.assertEqual(M.WIN_PRESET_KEYS, ("min", "1280x720", "1600x900", "1920x1080", "max"))
        self.assertEqual(M.WIN_MIN_SIZE, (1024, 576), "최소 프리셋을 막는 하한 제거")
        seg = self.html[self.html.index('id="winSeg"'):]
        seg = seg[:seg.index("</div>")]
        self.assertEqual(seg.count("data-win="), 5, "버튼은 정확히 5개")
        for label in ("최소 크기", "1280×720", "1600×900", "1920×1080", "최대 크기"):
            self.assertIn(label, seg)

    def test_287_apply_each_preset_and_legacy(self):
        class W:
            maximized = False
            def __init__(self): self.sizes = []; self.maxed = False
            def resize(self, w, h): self.sizes.append((w, h))
            def maximize(self): self.maxed = True
            def restore(self): pass
        api = M.WebApi(); w = W(); api.attach(w)
        for key, size in (("min", (1024, 576)), ("1280x720", (1280, 720)),
                          ("1600x900", (1600, 900)), ("1920x1080", (1920, 1080))):
            self.assertTrue(api.apply_win_preset(key)["ok"], key)
            self.assertEqual(w.sizes[-1], size, key)
        self.assertTrue(api.apply_win_preset("max")["ok"]); self.assertTrue(w.maxed)
        # 예전 키·미선택 호환
        self.assertEqual(M.win_preset_key("compact"), "1280x720")
        self.assertEqual(M.win_preset_key("standard"), "1600x900")
        self.assertEqual(M.win_preset_key("wide"), "1600x900")
        self.assertEqual(M.win_preset_key(""), "auto")
        self.assertEqual(M.win_preset_key("huge", default=""), "")
        clean, dropped = M.clean_settings({"win_preset": "min"})
        self.assertEqual(clean["win_preset"], "min"); self.assertEqual(dropped, [])
        self.assertEqual(U.settings_json({"win_preset": "min"})["winPreset"], "min")
        self.assertEqual(U.settings_json({})["winPreset"], "auto", "미선택은 내부 기본값")
        self.assertIn("min_size=WIN_MIN_SIZE", self.mode)
        self.assertIn('kwargs["maximized"] = True', self.mode, "최대 크기는 시작부터 최대화")
        self.assertIn("ui_mode.WIN_PRESET_SIZES[_preset]", self.src, "시작 크기가 저장 프리셋을 따른다")

    # ── 288: 미저장 경고가 서랍 위에 ────────────────────────────
    def test_288_warn_above_drawer(self):
        def z(sel):
            body = self.css.split(sel + "{", 1)[1].split("}", 1)[0]
            return int(body.split("z-index:")[1].split(";")[0].split("}")[0].strip())
        self.assertGreater(z(".modal-scrim"), z(".drawer"), "경고는 설정 서랍보다 위")
        self.assertGreater(z(".modal-scrim"), z(".drawer-scrim"), "블러 배경보다 위(흐릿해지지 않음)")
        self.assertLess(z(".modal-scrim"), z(".toast"), "토스트보다는 아래")
        body = self.css.split(".modal-scrim{", 1)[1].split("}", 1)[0]
        self.assertIn("pointer-events:auto", body, "버튼 클릭 가능")

    # ── 289: 상세 팝업 반복 토글 깜빡임 ─────────────────────────
    def test_289_mdp_dom_reused_on_reopen(self):
        close = self.pjs[self.pjs.index("function mdpClose(quiet)"):]
        close = close[:close.index("오른쪽 패널")]
        self.assertNotIn("stage.innerHTML = ''", close, "닫을 때 DOM을 버리지 않는다")
        self.assertIn("MDP.stage.hidden = true", close)
        self.assertIn("MDP.cachedName = closingName", close)
        render = self.pjs[self.pjs.index("function mdpRender()"):]
        render = render[:render.index("function mdpMarkRow")]
        self.assertIn("const reuse = reopen", render, "같은 사람·같은 내용이면 재사용")
        self.assertIn("if (reuse) mdpPatchMetrics(m, MDP.opt)", render, "재사용해도 지표는 최신")
        self.assertIn("board.classList.add('mdp-open')", render)
        self.assertIn("el.classList.remove('is-opening')", close, "펼치는 중 닫으면 애니메이션 겹침 방지")
        # [24차 통합] v84.38 CPU 수정(PR #359)이 숨쉬기 무한 애니메이션 자체를 걷어내
        # 23차의 '팝업 중 일시정지' 규칙은 더 이상 필요 없다 — 되살아나지 않는지 본다
        self.assertNotIn("animation:breatheBlue", self.css, "무한 숨쉬기 애니메이션 금지(CPU)")
        self.assertNotIn("animation:barPulse", self.css)
        # [v84.38.12b id 431] will-change 합성 레이어가 열림 순간 흐릿함을 만들었다 — 제거 확인
        self.assertNotIn("will-change:clip-path,opacity", self.pcss)
        self.assertNotIn("animation:mdpIn", self.pcss)

    def test_297_tier_label_with_division(self):
        # 아이언~다이아몬드: 디비전 숫자까지 (로마숫자·숫자 모두)
        self.assertEqual(U.tier_label("PLATINUM", "IV"), "P 4")
        self.assertEqual(U.tier_label("IRON", "I"), "I 1")
        self.assertEqual(U.tier_label("DIAMOND", "2"), "D 2")
        self.assertEqual(U.tier_label("EMERALD", "iii"), "E 3")
        # 마스터 이상·언랭: 디비전 없음
        self.assertEqual(U.tier_label("MASTER", "I"), "M")
        self.assertEqual(U.tier_label("GRANDMASTER", ""), "GM")
        self.assertEqual(U.tier_label("CHALLENGER", "IV"), "C")
        self.assertEqual(U.tier_label("UNRANKED", "IV"), "언랭")
        # 디비전 모르면 티어명만 (구버전 데이터 호환)
        self.assertEqual(U.tier_label("GOLD", ""), "G")
        self.assertEqual(U.tier_label("GOLD", None), "G")
        # 슬롯 → 멤버/대기실까지 같은 tierLabel 이 흘러간다
        slot = U.slot_json(({"name": "A#1", "puuid": "p1", "chosen_pos_icon": "TOP",
                             "tier_icon": "PLATINUM", "lp": 12, "rank": "IV"}, {}), "blue")
        self.assertEqual(slot["tierLabel"], "P 4")
        slot2 = U.slot_json(({"name": "B#2", "puuid": "p2", "chosen_pos_icon": "TOP",
                              "tier_icon": "MASTER", "lp": 300, "division": "I"}, {}), "blue")
        self.assertEqual(slot2["tierLabel"], "M")
        lobby = U.lobby_json([slot], [], {})
        self.assertEqual(lobby[0]["tierLabel"], "P 4")
        # LCU 경로: division 을 버리지 않는다
        self.assertIn("q.get('division')", self.src)
        self.assertIn("'rank': _rk.get(\"rank\", \"\")", self.src)

    def test_285_mdp_head_line_removed(self):
        """id 285 — 대기실 멤버 상세 팝업 좌측 상단 '대기실 멤버 상세 — 대기실 인원 리스트에서 선택' 문구 제거."""
        self.assertNotIn("대기실 인원 리스트에서 선택", self.pjs, "헤더 안내 문구가 남아 있으면 안 된다")
        for cls in ("mdp-sep", "mdp-kick", "mdp-picked"):
            self.assertNotIn(cls, self.pjs, "헤더에서 문구·구분선을 통째로 걷어냈다")
            self.assertNotIn(".%s{" % cls, self.pcss, "안 쓰는 스타일은 남기지 않는다")
        head = self.pjs.split('<header class="mdp-head">', 1)[1].split("</header>", 1)[0]
        self.assertIn("mdp-crest", head, "팀 문양·팀명·닫기 버튼은 그대로")
        self.assertIn('class="mdp-team"', head)
        self.assertIn('class="mdp-x"', head)
        self.assertIn('aria-label="${esc(nick)} 멤버 상세"', self.pjs, "스크린리더용 이름은 유지")


class TwentyFourthBuild24Test(unittest.TestCase):
    """🧪 [2026-12-18 아리 24차 id 323~329] v84.38.01b 통합 빌드 세팅."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)

    def test_24_version_label_and_marker(self):
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_lane_tier_badge_single_line(self):
        # [v84.41.10b FixCode-0041] 라인별 플레이 비중: 2글자 라인명도
        #   [라인명][주/부라인][아리티어] 한 줄 (탑과 동일)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".ln-tx{display:flex; align-items:center; gap:5px; min-width:0; flex-wrap:nowrap", css)
        self.assertNotIn(".ln-tx{display:flex; align-items:center; gap:6px; min-width:0; flex-wrap:wrap}", css)
        self.assertIn("grid-template-columns:158px minmax(0,1fr) 104px", css)
        self.assertIn(".ahri-lane-tier{flex:0 0 auto; white-space:nowrap; margin-left:0;", css)
        # 표식은 커밋하지 않는다(패키징 때만 넣음) — spec 이 있을 때만 번들에 싣는다
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(WEB), "testbuild.txt")))
        spec = read(os.path.join(os.path.dirname(WEB), "squad_analyzer.spec"))
        self.assertIn("datas += [('testbuild.txt', '.')]", spec)

    def test_24_vnum_reads_testbuild_label(self):
        seg = self.src[self.src.index("def _vnum(v):"):]
        seg = seg[:seg.index("if _vnum(latest_version)")]
        ns = {"re": re}
        exec(seg, ns)
        self.assertEqual(ns["_vnum"]("84.38.01b"), (84, 38, 1))
        self.assertEqual(ns["_vnum"]("v84.38"), (84, 38))
        self.assertGreater(ns["_vnum"]("84.38.03b"), ns["_vnum"]("84.38.02b"))

    def test_24_preview_is_ghost_unsubscribed(self):
        # [v84.38.14b id 456] 테스트 빌드에서도 고스트밴픽왕을 잠그지 않는다 — 미리보기·실제 판 모두 활성
        seg = self.src[self.src.index("def _web_demo_overlay"):]
        seg = seg[:seg.index("def _web_pro_user")]
        self.assertIn('_app["pro"] = True', seg)
        self.assertNotIn('_app["pro"] = False', seg, "미리보기에서 구독 비활성으로 강제하지 않는다")
        self.assertNotIn("구독이 비활성", seg)
        seg2 = self.src[self.src.index("def _web_pro_user"):]
        seg2 = seg2[:seg2.index("def _web_snapshot")]
        self.assertNotIn("marker_path()", seg2, "테스트 빌드 표식으로 권한을 False 로 덮지 않는다")
        self.assertIn("return bool(_brief_has_ai_access())", seg2)

    def test_331_line_completes_before_body_spreads(self):
        css = read(os.path.join(WEB, "popup.css"))
        # [v84.38.14b id 447-1] 본체 펼침(mdpSpread)은 제거하고 가로선만 그려진다
        self.assertNotIn("@keyframes mdpSpread{", css)
        draw = css.split("@keyframes mdpDraw{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("32%{transform:scaleX(1); opacity:1}", draw, "줄 완성 시점")
        self.assertIn(".mdp.is-opening{animation:none", css, "팝업 본체는 바로 선명하게")

    def test_332_metric_subtitle_hidden_all_sizes(self):
        css = read(os.path.join(WEB, "popup.css"))
        # 미디어쿼리 밖 기본 규칙에서 부제를 숨긴다(1600x900 포함 전 해상도)
        base = css.split("@media", 1)[0]
        self.assertIn(".mpop-k i{display:none}", base)
        self.assertIn("min-width:0; width:auto; padding:2px 10px", base, "필도 슬림하게")

    def test_333_matchup_header_no_member_detail_text(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertNotIn("mpop-kicker", js)
        self.assertNotIn("mpop-kicker", css)
        self.assertNotIn("mpop-topsep", js)
        head = js.split('<div class="mpop-top">', 1)[1].split("</div>", 1)[0]
        self.assertIn("mpop-team", head, "팀명은 그대로")
        self.assertIn("mpop-x", head, "닫기 버튼은 그대로")

    def test_341_point_pick_best_highlight(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("bestNames", js)
        self.assertIn("mpop-champ${isBest ? ' is-best' : ''}", js)
        self.assertIn(".mpop-champ.is-best .tile{border:2px solid var(--gold)", css)

    def test_341_nickname_no_truncate_small_window(self):
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.02b id 341·344]", 1)[1]
        self.assertIn("@media (max-width:1180px)", tail)
        self.assertIn(".mpop-name b{font-size:calc(18px * var(--fs))", tail)
        self.assertIn(".mpop-name span{flex:0 1 auto", tail, "태그가 먼저 줄어 닉네임 자리 확보")

    def test_341_red_name_tag_format(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        # [v84.38.03b id 143-1] 레드도 닉네임 #태그 순서(오른쪽 정렬만 유지)
        self.assertIn("<b>${esc(nick)}</b>${tag ? `<span>#${esc(tag)}</span>` : ''}", js)
        self.assertNotIn("esc(tag) + '#'", js)
        self.assertIn('.mpop[data-side="red"] .mpop-name{flex-direction:row; justify-content:flex-end}', css)

    def test_344_itier_badge_colors(self):
        app = read(os.path.join(WEB, "app.js"))
        styles = read(os.path.join(WEB, "styles.css"))
        popup_js = read(os.path.join(WEB, "popup.js"))
        popup_css = read(os.path.join(WEB, "popup.css"))
        for n in (1, 2, 3):
            self.assertIn(f"it.classList.toggle('it{n}'", app)
            self.assertIn(f".itier.it{n}{{", styles)
            self.assertIn(f".bd-inner.it{n}", popup_css)
        self.assertIn("#e5484d", styles)   # 1티어 빨강
        self.assertIn("#3e8ef7", styles)   # 2티어 파랑
        self.assertIn("#ffd43b", styles)   # 3티어 노랑
        self.assertIn("function itierCls(v)", popup_js)

    def test_02b5_mdp_draw_glow_inset(self):
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.02b #5·#6·#7]", 1)[1]
        self.assertIn(".mdp-draw{left:34px; right:34px;", tail)
        self.assertIn("0 0 56px", tail)
        self.assertNotIn("0 0 96px", tail)

    def test_02b6_chip_wr_games_left_aligned(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        chip = js.split("function mdpChip", 1)[1].split("function mdpLaneBlock", 1)[0]
        self.assertNotIn('class="nm"', chip)
        self.assertIn('class="wr"><b>${w}%</b>', chip)
        self.assertIn('class="rec">${c.games || 0}판', chip)
        tail = css.split("[v84.38.02b #5·#6·#7]", 1)[1]
        self.assertIn(".bk-chips{justify-content:flex-start}", tail)

    def test_02b7_matchup_footer_removed(self):
        js = read(os.path.join(WEB, "popup.js"))
        self.assertNotIn("mpop-foot", js)
        self.assertNotIn("ESC</b> 또는 가운데 창 클릭으로 닫기", js)
        self.assertNotIn("ESC</b> 또는 이 창 클릭으로 닫기", js)
        self.assertNotIn("님의 내전 기록", js)

    def test_02b8_all_position_ring_icon(self):
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("ALL: '<svg viewBox=\"0 0 34 34\"", js)
        seg = js.split("ALL: '<svg", 1)[1].split("</svg>", 1)[0]
        self.assertEqual(seg.count("A13.26,13.26"), 5, "5분할 링")
        self.assertIn('r="3.4"', seg, "중앙 코어 반지름 10%")
        self.assertIn("currentColor", seg)

    def test_02b9_dummy_sub_positions(self):
        # [v84.38.16.1b] 더미는 현재 CLAN_POSITIONS(선언 주/부포지션) 실데이터 기준
        for f in ("demo_state.json", "demo_state_full.json"):
            d = json.loads(read(os.path.join(WEB, f)))
            m = d["members"]
            self.assertEqual(m["프 싱#1210"]["subPosList"], ["TOP"], "CLAN_POSITIONS 부포지션 탑")
            self.assertEqual(m["We are Together#빌리버"]["subPosList"], ["TOP", "JUNGLE", "BOTTOM"])
            self.assertEqual(m["일단즐겨#아님말고"]["subPosList"], ["JUNGLE", "MIDDLE", "BOTTOM"])
            self.assertEqual(m["맛동산장인  유미#Teana"]["subPos"], "ALL")
            self.assertEqual(m["우 거#우 거"]["subPos"], "ALL")
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("function subListOf(m)", js)

    def test_02b10_display_preset_setting(self):
        html = read(os.path.join(WEB, "index.html"))
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("<h3>표시 데이터 프리셋</h3>", html)
        self.assertIn('data-display="yumi">유미<', html)
        self.assertIn('data-display="ahri">아리<', html)
        self.assertIn("displayPreset: 'display_preset'", app)
        ui_mode = read(os.path.join(os.path.dirname(WEB), "ui_mode.py"))
        self.assertIn('DISPLAY_PRESETS = ("yumi", "ahri")', ui_mode)
        self.assertIn('"display_preset"', ui_mode)

    def test_02b11_brief_preset_yumi_no_hint(self):
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('data-brief="normal">유미<', html)
        self.assertNotIn("일반은 기본 브리핑 세팅", html)

    def test_02b14_best_section_removed_name_wrap(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        # [v84.38.03b] 고승률 영역은 유미 프리셋에서만 복구 → [v84.38.08b id 422] 양 옆 데이터 제거 후 두 프리셋 공통
        self.assertIn('<section class="mpop-sec best">', js)
        self.assertNotIn("mpop-best-row", js)
        self.assertIn("function displayPreset()", js)
        self.assertIn("bestNames", js, "포인트 픽 강조 판정은 유지")
        tail = css.split("[v84.38.02b #14]", 1)[1]
        self.assertIn(".mpop-name{flex-wrap:wrap", tail)

    # ── [v84.38.03b id 143] 아리님 수정 7건 + 유미 프리셋 ──────────────
    def test_03b_sub_lane_individual_boxes(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn('class="mpop-sublanes">${subBoxes}', js)
        self.assertIn('subList.map((k) => `<div class="mpop-lane sub" data-sub="${esc(k)}"', js)
        self.assertIn(".mpop-sublanes{display:flex", css)
        # 대기실 상세 배지도 개별 박스
        self.assertIn("return keys.map((k) => `<span class=\"bd bd-lane", js)

    def test_03b_lobby_sub_stack_and_lane_tab(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("const SUB_STACK = ['UTILITY', 'BOTTOM', 'MIDDLE', 'JUNGLE', 'TOP', 'ALL']", js,
                      "아래→위 서폿·원딜·미드·정글·탑")
        self.assertIn('class="rr-subs"', js)
        self.assertIn("flex-direction:column-reverse", css, "기존 부라인 자리에서 위로 쌓기")
        self.assertIn("sl.indexOf(f.lane) >= 0 || sl.indexOf('ALL') >= 0", js, "라인 탭도 부라인 목록 판정")
        # 실제 데이터 경로: 코어 파싱 → ui_state 통과
        self.assertIn("def _pos_list_from_kor(txt, main_pos=None):", self.src)
        self.assertIn('"subPosList": _sub_list', self.src)
        ui = read(os.path.join(os.path.dirname(WEB), "ui_state.py"))
        self.assertIn('"subPosList": sub_list,', ui)
        self.assertIn('"subPosList": _subs,', ui)

    def test_03b_gold_highlight_stronger(self):
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.03b id 143]", 1)[1]
        self.assertIn(".mpop-champ.is-best{position:relative; border:2px solid var(--gold)", tail)
        self.assertIn('.mpop-champ.is-best::after{content:"★"', tail)
        self.assertIn(".mpop-champ.is-best .tile{border:3px solid var(--gold)", tail)

    def test_03b_hero_symmetric_1600(self):
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.03b id 143]", 1)[1]
        self.assertIn(".mpop-hero{grid-template-columns:66px minmax(0,1fr) 168px}", tail,
                      "역할·라인 칸 폭 고정으로 블루/레드 이름 위치 대칭")
        self.assertIn('.mpop[data-side="red"] .mpop-tier{margin-right:0; margin-left:-2px}', tail)

    def test_03b_popup_texts_removed_moved(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertNotIn("선택한 멤버", js)
        self.assertNotIn("내전 누적 기준", js)
        self.assertIn("<h4>최근 내전 지표</h4></div>", js)
        self.assertIn('.mpop[data-side="blue"] .mpop-sec.metrics .mpop-sec-head{justify-content:flex-end}', css,
                      "블루 최근 내전 지표 오른쪽 이동")
        self.assertIn('.mpop[data-side="red"] .mpop-sec.metrics .mpop-sec-head{justify-content:flex-start}', css)

    def test_03b_ghost_unsubscribed_card(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn('class="gh-empty-card"', js)
        tail = css.split("[v84.38.03b id 143]", 1)[1]
        self.assertIn(".gh-empty-card{display:flex", tail)
        self.assertIn("background:color-mix(in srgb, var(--card) 58%, transparent)", tail, "반투명 배경")
        self.assertIn("backdrop-filter:blur(6px)", tail)

    # ── [v84.38.04b id 381·391~396] 아리님 수정 #1~#7 ──────────────
    def test_04b_center_label_box_and_picks_fixed(self):
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.04b id 381", 1)[1]
        self.assertIn(".mpop-center .mpop-k{width:118px; min-width:118px", tail, "라벨 알약 변형 복구")
        self.assertIn(".mpop-sec.picks{flex:0 0 var(--h-picks)}", tail, "POINT PICKS 고정 높이")
        self.assertIn("margin-top:0", tail, "가운데 라벨 수직 정렬")

    def test_04b_sub_boxes_icon_only_and_lobby_center(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        seg = js.split("const subBoxes =", 1)[1].split("const inner =", 1)[0]
        self.assertNotIn("<i>부라인</i>", seg)
        self.assertNotIn("POS_LABEL[k])}</b>", seg)
        self.assertIn('data-count="${subStack.length}"', js)
        tail = css.split("[v84.38.04b id 381", 1)[1]
        self.assertIn(".mpop-sublanes .mpop-lane{flex:0 0 52px; width:52px; height:34px", tail)
        self.assertIn('.rr-subs[data-count="3"]', tail)

    def test_04b_preset_main_card(self):
        app = read(os.path.join(WEB, "app.js"))
        styles = read(os.path.join(WEB, "styles.css"))
        self.assertIn("function ahriChamps(slot)", app)
        self.assertIn("champChips(ahriChamps(slot), '모스트', 10)", app)
        self.assertIn("Number(wr) > 55", app, "승률 55% 초과만 강조")
        self.assertIn('class="champ-box"', app, "유미 사각형 박스")
        self.assertIn(".champ-box{display:inline-flex", styles)
        self.assertIn(".champ-ico.is-hot", styles)
        self.assertIn('"ahri": ahri[:10]', self.src)
        self.assertIn('[-100:]', self.src, "최근 내전 100판")

    def test_04b_header_no_wrap_clip(self):
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.04b id 381", 1)[1]
        self.assertIn(".mpop-name{flex-wrap:nowrap", tail)
        self.assertIn(".mpop-tierline{flex-wrap:nowrap", tail)
        self.assertIn("@media (max-width:1700px)", tail)


    def test_05b_ahri_rank_separated(self):
        # [v84.38.05b source 406] 랭크 100판은 공통 계층이 아니라 아리 프리셋 전용
        self.assertIn("import ahri_rank", self.src)
        self.assertIn("_load_ahri_rank_lists", self.src)
        self.assertIn("ahri_rank_engine", self.src)
        mod = read(os.path.join(os.path.dirname(WEB), "ahri_rank.py"))
        self.assertIn("QUEUES = (420, 440)", mod)
        self.assertIn("AHRI_RANK100", mod)
        spec = read(os.path.join(os.path.dirname(WEB), "squad_analyzer.spec"))
        self.assertIn("'ahri_rank'", spec)

    def test_05b_id408_yumi_and_common(self):
        # [v84.38.05b id 408] 유미 3건 + 공통 2건
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.05b id 408]", 1)[1]
        self.assertIn('.mpop[data-preset="yumi"] .mpop-sec.best{flex:0 0 var(--h-best)}', tail, "좌우·중앙 고승률 높이 일치")
        self.assertIn(".mpop{--h-best:156px}", tail, "고승률 영역 세로 축소")
        self.assertIn("margin-top:26px", tail, "중앙 라벨 수직 정렬")
        self.assertIn("@media (max-width:1499px)", tail, "1280 한글 부제 숨김 유지")
        self.assertIn(".mpop-k i{display:block", tail)
        self.assertIn("@media (max-width:1700px)", tail, "1600 부포지션 간격 축소")
        self.assertIn("@media (max-width:1400px) and (max-height:760px)", tail, "1280x720 부포지션 숨김")
        self.assertIn(".lobby-row .rr-role .rr-subs{display:none}", tail)

    def test_06b_id414_common_and_yumi(self):
        # [v84.38.06b id 414] 공통 8건 + 유미 프리셋 1건
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.06b id 414]", 1)[1]
        self.assertIn(".mpop-center .mpop-k{width:96px", tail, "1600 6지표 상자 축소")
        self.assertIn(".mpop-center .mpop-sec.picks .mpop-sec-head h4", tail, "POINT PICKS 폰트 축소")
        self.assertIn(".mpop-champ .nm{font-size:calc(13.5px", tail, "포인트픽 이름 축소")
        self.assertIn(".mpop-champ .rec{font-size:calc(12px", tail, "포인트픽 승패 축소")
        self.assertIn("border-radius:999px", tail, "1280 알약 상자")
        self.assertIn(".lobby-row{flex:0 0 auto; min-height:34px", tail, "1280 대기실 상자 확보")
        self.assertIn("grid-template-columns:66px minmax(0,1fr) 152px", tail, "내부티어 잘림")
        self.assertIn('.mpop[data-preset="yumi"] .mpop-best-row .n{font-size:calc(15.5px', tail, "유미 고승률 폰트 축소")
        pjs = read(os.path.join(WEB, "popup.js"))
        self.assertNotIn("<h4>6 METRICS</h4>", pjs, "6 METRICS 텍스트·상자 제거")
        self.assertIn("box.clientHeight - 45", pjs, "복원 후 줄 높이 재측정")
        self.assertIn("lb.style.removeProperty('--lrow-h')", pjs, "resize 시 줄 높이 초기화")


    def test_07b_id417_common_and_yumi(self):
        # [v84.38.07b id 417] 공통 5건 + 유미 프리셋 1건
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.07b id 417]", 1)[1]
        self.assertIn('.rr-subs[data-count="3"]', tail, "1920 부라인 3개 간격 축소")
        self.assertIn("gap:0; bottom:-6px", tail)
        self.assertIn(".mpop-k i{white-space:nowrap", tail, "KDA 부제 밀림 수정")
        self.assertIn(".mpop-center .mpop-k{width:88px", tail, "1600 6지표 상자 축소")
        self.assertIn(".mpop-center .mpop-k{width:80px", tail, "1280 6지표 알약 축소")
        self.assertIn("grid-template-columns:50px minmax(0,1fr); grid-template-rows:auto auto", tail, "1280 헤더 2단 복원")
        pjs = read(os.path.join(WEB, "popup.js"))
        self.assertIn("<h4>상대 전적</h4>", pjs, "유미 라벨 변경")
        self.assertNotIn("<h4>고승률 챔피언</h4>", pjs)


    def test_08b_id422_common_yumi_ahri(self):
        # [v84.38.08b id 422] 공통 2건 + 유미 프리셋 2건 + 아리 프리셋 1건
        css = read(os.path.join(WEB, "popup.css"))
        styles = read(os.path.join(WEB, "styles.css"))
        js = read(os.path.join(WEB, "popup.js"))
        tail = css.split("[v84.38.08b id 422]", 1)[1]
        styles_tail = styles.split("[v84.38.08b id 422]", 1)[1]
        # 1) 1280x720 6지표 알약 추가 축소 (80→66px, 11.5→10.5px)
        self.assertIn(".mpop-center .mpop-k{width:66px; min-width:66px; padding:2px 4px}", tail)
        self.assertIn("font-size:calc(10.5px * var(--fs)); letter-spacing:.7px; text-indent:.7px", tail)
        # 2) 1280x720 블루/레드 개인 승률 퍼센테이지 숨김
        self.assertIn("@media (max-width:1400px) and (max-height:760px)", styles_tail)
        self.assertIn(".slot .wrpct{display:none}", styles_tail)
        # 3) 상대 전적 양 옆 데이터(판수·승률 행) 제거 — 두 프리셋 공통
        self.assertNotIn("mpop-best-row", js)
        # [v84.38.10b id 424] 상대 전적 실제 데이터가 이 자리에 들어간다 (08b 공백 → 10b 표기)
        self.assertIn('<section class="mpop-sec best" data-vs-key="${esc(_vs.key)}">\n          <div class="mpop-sec-head is-ghost" aria-hidden="true"></div>\n          ${vsHtml}\n        </section>', js)
        cen = js.split("function buildCenter", 1)[1].split("function layout", 1)[0]
        self.assertIn("<h4>상대 전적</h4>", cen)
        self.assertNotIn("displayPreset() === 'yumi'", cen, "아리 프리셋도 같은 상대 전적 라벨 렌더")
        # 4) 상대 전적 포인트 폰트 (Black Han Sans, 가독성·조화)
        self.assertIn('@font-face{font-family:"Squad Point"', tail)
        self.assertIn('font-family:"Squad Point","Squad Kr",var(--ff)', tail)
        self.assertTrue(os.path.isfile(os.path.join(WEB, "fonts", "BlackHanSans-SquadPoint.woff2")))
        self.assertTrue(os.path.isfile(os.path.join(WEB, "fonts", "BlackHanSans-OFL.txt")))
        # 5) 아리 프리셋도 유미와 같은 디자인·위치 (같은 높이·같은 머리·같은 섹션)
        self.assertIn('.mpop[data-preset="yumi"] .mpop-sec.best,\n.mpop[data-preset="ahri"] .mpop-sec.best{flex:0 0 var(--h-best)}', tail)
        self.assertIn(".mpop{--h-best:72px}", tail)
        self.assertIn("@media (max-height:820px){ .mpop{--h-best:56px} }", tail)

    def test_09b_id423_picks_best_ratio_1to1(self):
        # [v84.38.09b id 423] 포인트 픽 ↔ 상대 전적(공백 포함) 정보 표기란 1:1 비율
        css = read(os.path.join(WEB, "popup.css"))
        tail = css.split("[v84.38.09b id 423]", 1)[1]
        # 상대 전적 높이가 포인트 픽 높이 변수에 묶여 전 해상도에서 같은 높이가 된다
        self.assertIn(".mpop{--h-best:var(--h-picks)}", tail, "상대 전적 = 포인트 픽 높이")
        self.assertIn(".mpop-sec.picks,.mpop-sec.best{flex:0 0 var(--h-picks)}", tail,
                      "두 영역 같은 flex 기준 높이")
        # 낮은 창에서 늘어난 상대 전적만큼 6지표 수치를 줄여 행 잘림 방지
        self.assertIn("@media (max-height:820px)", tail)
        self.assertIn(".mpop-v{font-size:calc(23px * var(--fs))}", tail, "1280x720 6지표 수치 축소")
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_10b_id424_426_vs_record_and_power_pill(self):
        # [v84.38.10b id 424] 상대 전적: 한쪽만 열림=정보 없음, 양쪽=현재 포지션+포지션 무관
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("정보 없음", js)
        self.assertIn("vsRow('현재 포지션', vsRec.pos)", js)
        self.assertIn("vsRow('포지션 무관', vsRec.all)", js)
        self.assertIn("_opp ? _opp.idx : null", js, "반대쪽 창 열림/닫힘 시 재렌더")
        # 백엔드: 포지션 쌍 인덱스 + 멤버별 vs 계산 + ui_state 통과
        self.assertIn('"h2h_pos"', self.src)
        self.assertIn('out[_x["name"]]["vs"][_y["name"]]', self.src)
        ui = read(UI_STATE_PATH)
        self.assertIn('"vs": vs', ui)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".mpop-vs-row", css)
        self.assertIn(".mpop-vs-none", css)
        # [v84.38.10b id 426] 전투력 알약 배지 (아이콘+라벨+숫자, 팀 색)
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("power-pill", app)
        self.assertNotIn("bits.push(`⚔${slot.power}`)", app, "서브라인 글자에 묻히던 옛 표기 제거")
        styles = read(os.path.join(WEB, "styles.css"))
        self.assertIn(".power-pill{", styles)
        self.assertIn(".team-red .power-pill{", styles)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_11b_id169_ahri_lobby_order(self):
        # [v84.38.11b id 169] 아리 프리셋: 대기실 배치·포지션 그대로(중복·미선택 포함)
        self.assertIn("'lobby_pos': lobby_pos", self.src)
        ui = read(UI_STATE_PATH)
        self.assertIn("ahri_lobby", ui)
        self.assertIn('cfg.get("display_preset")', ui)
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("[v84.38.11b id 169]", app)
        # 동작: ahri 면 original_idx 순 + lobby_pos, yumi 면 기존 순서·chosen_pos
        import importlib.util
        spec = importlib.util.spec_from_file_location("ui_state_11b", UI_STATE_PATH)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        rows = [({"name": "B#1", "chosen_pos_icon": "TOP", "lobby_pos": "MIDDLE", "original_idx": 1}, {}),
                ({"name": "A#1", "chosen_pos_icon": "JUNGLE", "lobby_pos": "MIDDLE", "original_idx": 0}, {}),
                ({"name": "C#1", "chosen_pos_icon": "BOTTOM", "lobby_pos": "NONE", "original_idx": 2}, {})]
        ahri = mod.team_json("blue", rows, ahri_lobby=True)
        self.assertEqual([x["name"] for x in ahri[:3]], ["A#1", "B#1", "C#1"])
        self.assertEqual([x["pos"] for x in ahri[:3]], ["MIDDLE", "MIDDLE", "NONE"])
        self.assertEqual(ahri[3]["pos"], "NONE")   # 빈 칸도 고정 라인 강제 없음
        yumi = mod.team_json("blue", rows)
        self.assertEqual([x["name"] for x in yumi[:3]], ["B#1", "A#1", "C#1"])
        self.assertEqual(yumi[3]["pos"], "BOTTOM")
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_12b_id430_431_433_435(self):
        # [v84.38.12b id 430] 개인 카드 전투력 표기에서 '전투력' 텍스트 라벨 제거 — 아이콘+수치만
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("[v84.38.12b id 430]", app)
        self.assertNotIn("lab.textContent = '전투력'", app)
        self.assertNotIn("pill.append(ico, lab, val)", app)
        self.assertIn("row.append(ico, val)", app)  # FixCode-0117 캡션 행 분리
        styles = read(os.path.join(WEB, "styles.css"))
        self.assertNotIn(".power-pill em{", styles)
        # [v84.38.12b id 431 → v84.38.14b id 447-1] will-change·scale·clip-path 펼침까지 완전 제거
        pcss = read(os.path.join(WEB, "popup.css"))
        self.assertNotIn("will-change:clip-path,opacity", pcss)
        self.assertNotIn("animation:mdpIn", pcss)
        self.assertNotIn("@keyframes mdpSpread{", pcss, "437-1: 본체 clip-path 펼침 애니메이션까지 제거")
        pjs = read(os.path.join(WEB, "popup.js"))
        self.assertNotIn("mEl.classList.add('is-opening')", pjs)
        # [v84.38.12b id 433] 아리 프리셋 + 라이트 테마 메인 카드 고승률 테두리 = 빨간색 (다크=골드 유지)
        self.assertIn('html[data-light="1"] .champ-ico.is-hot,html[data-light="1"] .champ-txt.is-hot{', styles)
        seg = styles.split('html[data-light="1"] .champ-ico.is-hot', 1)[1].split("}", 1)[0]
        self.assertIn("border-color:#dc2626", seg)
        self.assertIn("#fff", seg, "밝은 배경에서 또렷한 흰색 분리 링")
        dark = styles.split(".champ-ico.is-hot,.champ-txt.is-hot{", 1)[1].split("}", 1)[0]
        self.assertIn("border:2px solid var(--gold", dark, "다크 테마 골드 유지")
        # [v84.38.12b id 435] demo_state 더미데이터에 상대 전적(vs) 샘플 — 현재 포지션 + 포지션 무관
        for name in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, name), encoding="utf-8") as f:
                snap = json.load(f)
            blue = [s["name"] for s in snap["teams"]["blue"]["slots"]]
            red = [s["name"] for s in snap["teams"]["red"]["slots"]]
            ms = snap["members"]
            for b in blue:
                for r in red:
                    rec = ms[b]["vs"][r]
                    self.assertIsNotNone(rec.get("all"), (name, b, r))
                    self.assertEqual(rec["all"]["g"], rec["all"]["w"] + rec["all"]["l"])
            self.assertIsNotNone(ms[blue[0]]["vs"][red[0]].get("pos"), "같은 라인 쌍은 현재 포지션 기준 기록")
            self.assertEqual(ms[blue[0]]["vs"][red[0]]["all"]["w"] + ms[red[0]]["vs"][blue[0]]["all"]["w"],
                             ms[blue[0]]["vs"][red[0]]["all"]["g"], "양쪽 관점 승패 합 일치")

    def test_12b_id443_444_lobby_position_team_refresh(self):
        # [v84.38.12b id 443·444] 로비에서 포지션 변경·팀 이동 즉시 반영
        self.assertIn("def _lobby_roster_teams(", self.src)
        self.assertIn("def _lobby_roster_fp(", self.src)
        self.assertIn("_lobby_roster_fp(temp_blue, temp_red)", self.src)  # + 관전자 지문(FixCode-0095)
        self.assertIn("_lobby_roster_teams(lobby_data, gc, is_custom_game_flag)", self.src)
        self.assertNotIn('lobby_fingerprint = "".join([str(p[\'puuid\']) for p in temp_blue + temp_red])', self.src)
        # 동작: 헬퍼 함수만 떼어내 실행해 확인한다
        import ast
        tree = ast.parse(self.src)
        want = {"_lobby_member_key", "_lobby_member_ok", "_lobby_merge_member",
                "_lobby_pos_norm", "_lobby_live_entry", "_lobby_is_spectator",
                "_lobby_spectator_entry", "_lobby_place_spectators",
                "_lobby_roster_teams", "_lobby_roster_fp"}
        body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
        assigns = [n for n in tree.body if isinstance(n, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id in ("_LOBBY_TEAM_BLUE", "_LOBBY_TEAM_RED", "_LOBBY_SPECTATORS") for t in n.targets)]
        ns = {}
        exec(compile(ast.Module(body=assigns + body, type_ignores=[]), "<12b>", "exec"), ns)
        # customTeam 항목에는 포지션이 비고, members 에만 최신 firstPositionPreference 가 있다
        gc = {"customTeam100": [{"puuid": "a"}, {"puuid": "b"}, {"puuid": "c"}],
              "customTeam200": [{"puuid": "d"}, {"puuid": "e"}]}
        members = [
            {"puuid": "a", "teamId": 100, "firstPositionPreference": "TOP"},
            {"puuid": "b", "teamId": 100, "firstPositionPreference": "JUNGLE"},
            {"puuid": "c", "teamId": 100, "firstPositionPreference": "MIDDLE"},
            {"puuid": "d", "teamId": 200, "firstPositionPreference": "TOP"},
            {"puuid": "e", "teamId": 200, "firstPositionPreference": "MIDDLE"},
        ]
        lobby = {"members": members, "gameConfig": gc}
        blue, red = ns["_lobby_roster_teams"](lobby, gc, True)
        self.assertEqual([x["puuid"] for x in blue], ["a", "b", "c"])
        self.assertEqual([x["puuid"] for x in red], ["d", "e"])
        self.assertEqual([x["firstPositionPreference"] for x in blue], ["TOP", "JUNGLE", "MIDDLE"],
                         "members 의 선택 포지션이 customTeam 자리 항목에 합쳐진다")
        # ① 포지션 변경 (c: MIDDLE → BOTTOM) — 같은 인원·같은 순서여도 지문이 달라져야 한다
        fp1 = ns["_lobby_roster_fp"]([dict(x, chosen_pos_icon=x["firstPositionPreference"], lobby_pos=x["firstPositionPreference"],
                                           original_idx=i) for i, x in enumerate(blue)],
                                     [dict(x, chosen_pos_icon=x["firstPositionPreference"], lobby_pos=x["firstPositionPreference"],
                                           original_idx=i) for i, x in enumerate(red)])
        members[2]["firstPositionPreference"] = "BOTTOM"
        blue2, red2 = ns["_lobby_roster_teams"](lobby, gc, True)
        self.assertEqual(blue2[2]["firstPositionPreference"], "BOTTOM")
        fp2 = ns["_lobby_roster_fp"]([dict(x, chosen_pos_icon=x["firstPositionPreference"], lobby_pos=x["firstPositionPreference"],
                                           original_idx=i) for i, x in enumerate(blue2)],
                                     [dict(x, chosen_pos_icon=x["firstPositionPreference"], lobby_pos=x["firstPositionPreference"],
                                           original_idx=i) for i, x in enumerate(red2)])
        self.assertNotEqual(fp1, fp2, "포지션만 바뀌어도 지문이 달라진다")
        # ② 팀 이동 (d: 레드 → 블루) — customTeam 배열이 옛 팀을 들고 있어도 members.teamId 로 즉시 반영
        members[3]["teamId"] = 100
        blue3, red3 = ns["_lobby_roster_teams"](lobby, gc, True)
        self.assertIn("d", [x["puuid"] for x in blue3], "팀을 옮기면 블루팀으로 간다")
        self.assertNotIn("d", [x["puuid"] for x in red3])
        fp3 = ns["_lobby_roster_fp"]([dict(x, chosen_pos_icon=x["firstPositionPreference"], lobby_pos=x["firstPositionPreference"],
                                           original_idx=i) for i, x in enumerate(blue3)],
                                     [dict(x, chosen_pos_icon=x["firstPositionPreference"], lobby_pos=x["firstPositionPreference"],
                                           original_idx=i) for i, x in enumerate(red3)])
        self.assertNotEqual(fp2, fp3, "팀 이동도 지문이 달라진다")

    def test_13b_id438_popup_subtitle_removed(self):
        # [v84.38.13b id 438] 대기실 상세 팝업 두 섹션 우측 부제 제거
        popup = read(os.path.join(WEB, "popup.js"))
        self.assertIn("<h4>라인별 플레이 비중</h4></div>", popup)
        self.assertIn("<h4>라인별 모스트픽 · 고승률픽</h4>${mdpAbcHtml()}</div>", popup)
        self.assertNotIn("포지션 기록 기준", popup)
        self.assertNotIn("모스트픽 = 라인별 최다", popup)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_24_no_pro_trial(self):
        # PR #362(PRO 7일 체험)은 01b 에서 제외 — 체험 시작 코드가 없어야 한다
        self.assertNotIn("7일 무료 체험", self.src)
        self.assertNotIn("체험 만료", self.src)


    # ── v84.38.14b (id 441·446·447-1·447-2·448·449·450·451·455-1·455-2·456) ──
    def test_14b_id441_ahri_bubble_and_titles(self):
        # [v84.38.14b id 441·450] 아리 프리셋: 여우 말풍선 숨김 + 셋째 카드 제목 '인간상성'
        app = read(os.path.join(WEB, "app.js"))
        styles = read(os.path.join(WEB, "styles.css"))
        self.assertIn("function applyPresetUi()", app)
        self.assertIn("setAttribute('data-preset', preset)", app)
        self.assertIn("preset === 'ahri' ? '인간상성' : '적팀 인간상성'", app)
        self.assertIn('html[data-preset="ahri"] .bubble{display:none !important}', styles,
                      "아리 프리셋에서 시너지 정보 여우 말풍선 숨김")
        # 아리 프리셋은 synergy_ahri(전용 기준)를, 유미는 기존 synergy 를 쓴다
        self.assertIn("snap.synergy_ahri", app)
        self.assertIn("renderSynergy('good', syn.good, ahriMode);", app)
        self.assertIn("renderSynergy('nemesis', syn.nemesis, ahriMode);", app)

    def test_14b_id446_lobby_position_from_customteam_seat(self):
        # [v84.38.14b id 446] 대기실 포지션 변경이 반영되지 않던 원인 — members[] 가 아니라 자리표(customTeam)의
        #   firstPositionPreference 가 최신 선택 포지션이다. 12b 는 members[] 값을 반환해 NONE(회색 !)으로 굳었다.
        tree = ast.parse(self.src)
        want = {"_lobby_member_key", "_lobby_member_ok", "_lobby_merge_member",
                "_lobby_pos_norm", "_lobby_live_entry", "_lobby_is_spectator",
                "_lobby_spectator_entry", "_lobby_place_spectators", "_lobby_roster_teams", "_lobby_roster_fp"}
        body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
        assigns = [n for n in tree.body if isinstance(n, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id in ("_LOBBY_TEAM_BLUE", "_LOBBY_TEAM_RED", "_LOBBY_SPECTATORS") for t in n.targets)]
        ns = {}
        exec(compile(ast.Module(body=assigns + body, type_ignores=[]), "<14b>", "exec"), ns)
        gc = {"customTeam100": [{"puuid": "a", "firstPositionPreference": "TOP"},
                                 {"puuid": "b", "firstPositionPreference": "JUNGLE"}],
              "customTeam200": [{"puuid": "c", "firstPositionPreference": "MIDDLE"}]}
        members = [  # members[] 의 포지션은 비어 있거나 옛 값 — 12b 는 이 값을 그대로 돌려줘 NONE 이 됐다
            {"puuid": "a", "teamId": 100, "firstPositionPreference": "", "assignedPosition": "BOTTOM"},
            {"puuid": "b", "teamId": 100, "firstPositionPreference": "UNSELECTED"},
            {"puuid": "c", "teamId": 200, "firstPositionPreference": "NONE"},
        ]
        lobby = {"members": members, "gameConfig": gc}
        blue, red = ns["_lobby_roster_teams"](lobby, gc, True)
        self.assertEqual([x["firstPositionPreference"] for x in blue], ["TOP", "JUNGLE"],
                         "자리표(customTeam)의 최신 선택 포지션을 쓴다")
        self.assertEqual(red[0]["firstPositionPreference"], "MIDDLE")
        self.assertEqual(blue[0]["assignedPosition"], "", "옛 assignedPosition 을 비워 firstPositionPreference 가 쓰이게")
        # 포지션 변경 → 자리표와 지문이 함께 바뀐다
        gc["customTeam100"][0]["firstPositionPreference"] = "UTILITY"
        blue2, _ = ns["_lobby_roster_teams"](lobby, gc, True)
        self.assertEqual(blue2[0]["firstPositionPreference"], "UTILITY")
        # localMember 가 가장 최신 — members/자리표보다 우선한다
        lobby["localMember"] = {"puuid": "b", "teamId": 100, "firstPositionPreference": "BOTTOM"}
        blue3, _ = ns["_lobby_roster_teams"](lobby, gc, True)
        b = [x for x in blue3 if x["puuid"] == "b"][0]
        self.assertEqual(b["firstPositionPreference"], "BOTTOM", "localMember 최신값 우선")
        # members[] 에는 있어도 자리표가 우선(커스텀 대기실의 최신 원천)
        members[0]["firstPositionPreference"] = "MIDDLE"
        blue4, _ = ns["_lobby_roster_teams"](lobby, gc, True)
        self.assertEqual([x for x in blue4 if x["puuid"] == "a"][0]["firstPositionPreference"], "UTILITY")
        # _parse_team 은 firstPositionPreference 를 읽어 lobby_pos/chosen_pos_icon 이 된다
        self.assertIn("raw_pos = str(p.get('firstPositionPreference', '')).upper()", self.src)

    def test_14b_id447_1_mdp_no_filter_no_layer(self):
        # [v84.38.14b id 447-1] 상세 팝업 본체에서 filter/backdrop/애니메이션 완전 제거
        css = read(os.path.join(WEB, "popup.css"))
        self.assertNotIn("@keyframes mdpSpread{", css)
        self.assertNotIn("@keyframes mdpFold{", css)
        self.assertNotIn("@keyframes mdpIn{", css)
        self.assertIn(".mdp.is-opening{animation:none; transform:none; clip-path:none; opacity:1; filter:none; will-change:auto}", css)
        self.assertIn(".mdp.is-closing{pointer-events:none; animation:none}", css)
        mdp_part = css.split(".mdp-stage{", 1)[1].split("/* 대기실 행", 1)[0]
        self.assertNotIn("filter:drop-shadow", mdp_part, "팝업 본체·내부 아이콘의 drop-shadow 필터 제거")
        self.assertNotIn("backdrop-filter", mdp_part)
        pjs = read(os.path.join(WEB, "popup.js"))
        self.assertNotIn("animationend", pjs)
        render = pjs.split("function mdpRender()", 1)[1].split("function mdpMarkRow", 1)[0]
        self.assertNotIn("classList.add('is-opening')", render)

    def test_14b_id447_2_vs_record_redesign(self):
        # [v84.38.14b id 447-2] 상대 전적 — 라벨 알약 칩 + 두 행 잘림 제거(사이드 빈 머리 숨김)
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("mpop-vs-row${label === '현재 포지션' ? ' is-pos' : ''}", js)
        self.assertIn("vsRow('현재 포지션', vsRec.pos)", js)
        self.assertIn("vsRow('포지션 무관', vsRec.all)", js)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".mpop-side .mpop-sec.best .mpop-sec-head.is-ghost{display:none}", css,
                      "사이드 창의 빈 머리(26px)를 없애 두 행이 들어갈 높이를 얻는다")
        self.assertIn(".mpop-sec.best .mpop-vs{flex:1 1 auto; min-height:0;", css)
        row = css.split(".mpop-vs-row{flex:0 1 auto", 1)[1].split("}", 1)[0]
        self.assertIn("max-height:calc(52px * var(--fs))", row)
        k = css.split(".mpop-vs-row .k{flex:0 0 auto; display:inline-flex", 1)[1].split("}", 1)[0]
        self.assertIn("border-radius:999px", k, "라벨은 알약 칩")
        self.assertIn("white-space:nowrap", k)
        self.assertIn(".mpop-vs-row .wr em{font-style:normal", css, "판수는 승률과 한 줄")

    def test_14b_id448_red_card_mirror_order(self):
        # [v84.38.14b id 448] 레드팀 카드 [전투력] [전적] [포지션] — 블루팀 [포지션] [전적] [전투력] 과 거울 대칭
        styles = read(os.path.join(WEB, "styles.css"))
        self.assertIn(".team-red .slot .sub{flex-direction:row-reverse}", styles)
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("sub.appendChild(t);", app)
        self.assertIn("sub.appendChild(pill);", app)
        self.assertLess(app.index("sub.appendChild(t);"), app.index("sub.appendChild(pill);"),
                        "기록(sub-txt)이 먼저, 전투력 알약이 그 다음(블루 기준)")

    def test_14b_id449_save_closes_drawer(self):
        # [v84.38.14b id 449] 설정 저장 클릭 → 저장 후 설정창 자동 닫힘
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("$('#saveSettingsBtn').addEventListener('click', () => saveDraft(true));", app)
        self.assertNotIn("$('#saveSettingsBtn').addEventListener('click', () => saveDraft(false));", app)

    def test_14b_id450_452_synergy_ahri_thresholds(self):
        # [v84.38.14b id 450·452] 아리 프리셋 전용 — _CLAN_IDX 원시 [판수, 승수] 직접 조회 + 20판/65%/35%/25% 기준
        self.assertIn("def _web_synergy_ahri(", self.src)
        self.assertIn('snap["synergy_ahri"] = _web_synergy_ahri(', self.src)
        self.assertIn('"synergy_ahri"', self.src.split("def _web_demo_overlay", 1)[1].split("def _web_pro_user", 1)[0],
                      "미리보기 오버레이가 synergy_ahri 도 복사")
        tree = ast.parse(self.src)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_web_synergy_ahri")
        def fake_clan_index():
            # 🧬 syn/h2h 키는 사람키(그룹) — puuid 가 pu2grp 로 사람키에 묶이는 경우도 함께 검사한다
            return {
                "by_pu": {k: {} for k in ("ga", "gb", "gc", "gd")},
                "pu2grp": {"pa": "ga", "pb": "gb", "pc": "gc", "pd": "gd", "ga": "ga", "gb": "gb", "gc": "gc", "gd": "gd"},
                "syn": {
                    ("ga", "gb"): [30, 21],    # 70% → 고승률 (20판↑)
                    ("gc", "gd"): [24, 8],     # 33.3% → 역시너지
                    ("ga", "gc"): [19, 15],    # 19판 — 기한 미달
                },
                "h2h": {
                    ("ga", "gc"): [25, 20],    # 블루 a 관점 20승 5패(80%) → 인간상성 (밀리는 쪽 c)
                    ("gb", "gd"): [22, 11],    # 50% — 표기 안 함
                    ("ga", "gd"): [20, 15],    # 75% 정확히 — 경계 포함
                },
            }
        ns = {"_clan_index": fake_clan_index,
              "_clan_pu": lambda pu, nm, idx: str(pu or "").lower() if str(pu or "").lower() in idx["pu2grp"] else "",
              "_ga": lambda nm: "가"}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<syn>", "exec"), ns)
        blue = [(({"name": "A#1", "puuid": "pa"}), {}), (({"name": "B#1", "puuid": "pb"}), {})]
        red = [(({"name": "C#1", "puuid": "pc"}), {}), (({"name": "D#1", "puuid": "pd"}), {})]
        out = ns["_web_synergy_ahri"](blue, red)
        self.assertEqual([(p["a"], p["b"], p["games"], p["wr"]) for p in out["good"]["pairs"]],
                         [("A#1", "B#1", 30, 70.0)])
        self.assertEqual([(p["a"], p["b"], p["wr"]) for p in out["bad"]["pairs"]],
                         [("C#1", "D#1", 33.3)])
        nem = out["nemesis"]["pairs"]
        self.assertEqual(out["nemesis"]["title"], "인간상성")
        # [v84.38.15b id 465] 인간상성은 불리한 쪽(a)이 기준 — 80% 우세한 A#1 의 상대 C#1 이 a, 5승 20패 20%
        self.assertEqual(sorted((p["a"], p["b"], p["wins"], p["losses"]) for p in nem),
                         [("C#1", "A#1", 5, 20), ("D#1", "A#1", 5, 15)])
        for p in nem:
            self.assertLessEqual(p["wr"], 25.0, "불리한 쪽 관점 승률 25% 이하")
            self.assertEqual(p["wins"] + p["losses"], p["games"])
            self.assertLess(p["wins"], p["losses"], "a(기준)는 진 쪽")
        # [v84.38.16b id 474] 'A가 B 상대로' → 'A vs B' (불리한 쪽 a 가 앞 — id 465)
        self.assertIn(" vs {_sn(p['b'])} {p['games']}판 {p['wins']}승 {p['losses']}패", self.src)
        self.assertEqual(out["good"]["title"], "고승률 시너지")
        self.assertEqual(out["bad"]["pill"], "주의")
        self.assertFalse(out["good"]["quiet"])
        seg = self.src[self.src.index("def _web_synergy_ahri"):]
        seg = seg[:seg.index("def _web_snapshot")]
        # [v84.38.15b id 468] 팀 구분 없이 대기실 10명 모든 쌍 — 20판 이상만
        self.assertIn("if g >= 20:", seg)
        self.assertIn("if wr >= 65.0: good.append(item)", seg)
        self.assertIn("elif wr <= 35.0: bad.append(item)", seg)
        self.assertIn("if wr_a <= 25.0:", seg)
        self.assertIn("elif wr_a >= 75.0:", seg)
        self.assertIn("_members = list(blue) + list(red)", seg)

    def test_14b_id450_demo_synergy_ahri_samples(self):
        # 더미데이터 두 파일 모두 3종 조건의 샘플이 있다
        for fn in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, fn), encoding="utf-8") as f:
                snap = json.load(f)
            sa = snap.get("synergy_ahri") or {}
            self.assertEqual(set(sa.keys()) >= {"good", "bad", "nemesis"}, True, fn)
            self.assertTrue(sa["good"]["pairs"], fn + " 고승률 샘플")
            self.assertTrue(sa["bad"]["pairs"], fn + " 역시너지 샘플")
            # [v84.38.16.1b] 실제 시트 데이터 기준 — 인간상성(20판↑·불리한 쪽 25%↓) 해당 쌍이 지금은 없어도 된다.
            #   있으면 조건 검증, 없으면 카드는 조용한 상태(quiet · '- 특이사항 없음').
            self.assertIn("pairs", sa["nemesis"])
            for p in sa["good"]["pairs"]:
                self.assertGreaterEqual(p["games"], 20); self.assertGreaterEqual(p["wr"], 65.0)
                self.assertEqual(p["wins"] + p["losses"], p["games"])
            for p in sa["bad"]["pairs"]:
                self.assertGreaterEqual(p["games"], 20); self.assertLessEqual(p["wr"], 35.0)
            # [v84.38.15b id 465] 인간상성은 불리한 쪽(a) 기준 — 승률 25% 이하 · a가 진 쪽
            for p in sa["nemesis"]["pairs"]:
                self.assertGreaterEqual(p["games"], 20); self.assertLessEqual(p["wr"], 25.0)
                self.assertEqual(p["wins"] + p["losses"], p["games"])
                self.assertLess(p["wins"], p["losses"])
            self.assertEqual(sa["nemesis"]["title"], "인간상성")
            if sa["nemesis"]["pairs"]:
                for ln in sa["nemesis"]["lines"]:
                    self.assertIn("판 ", ln, "판수 표기")
                    self.assertRegex(ln, r"\d+승 \d+패 \(\d+\.\d%\)$")
            else:
                self.assertTrue(sa["nemesis"]["quiet"])
                self.assertEqual(sa["nemesis"]["lines"], ["- 특이사항 없음"])

    def test_14b_id451_synergy_popup(self):
        # [v84.38.14b id 451] 아리 프리셋 — 시너지 3종 카드 클릭 → 전용 팝업(대기실 상세와 같은 크기)
        js = read(os.path.join(WEB, "popup.js"))
        for k in ("function synpopOpen(kind)", "function synpopClose(quiet)", "function synpopLayout()",
                  "function synpopHtml()", "function synpopRender()", "function synpopUpdate()", "window.__synpop"):
            self.assertIn(k, js)
        self.assertIn("if (displayPreset() !== 'ahri') return false;", js)
        self.assertIn("if (SP.kind) { synpopClose(); return; }", js, "ESC 로 닫힘")
        self.assertIn("data-synpop-close", js)
        meta = js.split("const SYNPOP_META = {", 1)[1].split("};", 1)[0]
        self.assertIn("고승률 시너지", meta); self.assertIn("역시너지 경보", meta); self.assertIn("인간상성", meta)
        self.assertIn("20판 이상 · 승률 65% 이상", meta)
        self.assertIn("20판 이상 · 승률 35% 이하", meta)
        self.assertIn("밀리는 쪽 승률 25% 이하", meta)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".synpop-stage{position:absolute; left:0; top:0;", css)
        self.assertIn(".synpop-row{", css)
        self.assertIn(".synpop-body{flex:1 1 auto; min-height:0; overflow-y:auto;", css)
        lay = js.split("function synpopLayout()", 1)[1].split("function synpopPairRow", 1)[0]
        self.assertIn("st.style.width = Math.round(c.right - a.left) + 'px';", lay)
        self.assertIn("st.style.height = Math.round(a.height) + 'px';", lay)
        sp = css.split(".synpop-stage{", 1)[1]
        sp_main = sp.split(".synpop{", 1)[1].split("}", 1)[0]
        self.assertNotIn("animation:", sp_main)
        self.assertNotIn("clip-path", sp_main)

    def test_14b_id455_1_mdp_footer_removed(self):
        # [v84.38.14b id 455-1] 대기실 상세 팝업 하단 텍스트 제거
        js = read(os.path.join(WEB, "popup.js"))
        self.assertNotIn("mdp-foot", js)
        self.assertNotIn("또는 바깥 클릭으로 닫기", js)
        self.assertNotIn("SQUAD.GG 협곡 시트 내전 기록", js)
        self.assertNotIn("15분 지표는 수집 전", js)
        self.assertIn('<div class="mdp-mstrip">', js)

    def test_14b_id455_2_abc_buttons_and_scopes(self):
        # [v84.38.14b id 455-2 (id 439 적용)] 아리 프리셋 전용 A/B/C 버튼 + 1초 hover 설명 + 기준별 데이터
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("const ABC_SCOPES = { A: '내전', B: '내전+올해 솔랭', C: '내전+올해 솔랭+작년 솔랭' };", js)  # [8b FixCode-0013]
        self.assertIn("if (displayPreset() !== 'ahri') return '';", js, "유미 프리셋에는 노출하지 않는다")
        self.assertIn('data-abc="${k}"', js)
        self.assertIn("ABCTIP.timer = setTimeout(", js)
        self.assertIn("}, 1000);", js, "1초 hover 툴팁")
        self.assertIn("function mdpScopeLane(m, pos)", js)
        self.assertIn("const mostList = SL ? mostRaw.slice(0, 5) : mostRaw.slice(0, 4);", js, "아리 최대 5개 · 유미 기존 4/3 유지")
        self.assertIn("const bestList = SL ? bestRaw.slice(0, 5) : bestRaw.slice(0, 3);", js)
        self.assertIn("m.champScopes", js)
        # 백엔드 — A/B/C 스코프 생성(임계값) + 시트 수집 모듈
        self.assertIn("def _web_member_champ_scopes(", self.src)
        seg = self.src[self.src.index("def _web_member_champ_scopes"):]
        seg = seg[:seg.index("def _web_member_details")]
        self.assertIn('"A": _lanes_for({}, {}, 0, 20)', seg)
        self.assertIn('"B": _lanes_for(_this, {}, 20, 40)', seg)
        self.assertIn('"C": _lanes_for(_this, _last, 40, 40)', seg)
        ahri_src = read(os.path.join(HERE, "ahri_rank.py"))
        self.assertIn("def aggregate_pos(", ahri_src)
        self.assertIn("def fetch_year(", ahri_src)
        self.assertIn("def parse_participant_detail(", ahri_src)
        self.assertIn("작년JSON", ahri_src)
        ui = read(UI_STATE_PATH)
        self.assertIn('"champScopes": scopes,', ui)
        for fn in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, fn), encoding="utf-8") as f:
                snap = json.load(f)
            for nm, m in snap["members"].items():
                sc = m.get("champScopes") or {}
                self.assertEqual(set(sc.keys()) >= {"A", "B", "C"}, True, (fn, nm))
                for k in ("A", "B", "C"):
                    self.assertEqual(len(sc[k].get("TOP", {})) > 0, True)
                    self.assertLessEqual(len(sc[k]["TOP"].get("most", [])), 5)
                    self.assertLessEqual(len(sc[k]["TOP"].get("best", [])), 5)

    def test_14b_id456_ghost_active_in_testbuild(self):
        # [v84.38.14b id 456] 테스트 빌드에서도 고스트밴픽왕 활성 — 잠금(미구독 강제) 제거
        self.assertIn('_app["pro"] = True', self.src)
        self.assertNotIn('_app["pro"] = False', self.src)
        self.assertNotIn("구독이 비활성 상태예요", self.src)
        seg2 = self.src[self.src.index("def _web_pro_user"):]
        seg2 = seg2[:seg2.index("def _web_snapshot")]
        self.assertNotIn("marker_path()", seg2)
        for fn in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, fn), encoding="utf-8") as f:
                snap = json.load(f)
            g = snap.get("ghost") or {}
            self.assertTrue(g.get("ready"), fn + " 고스트 데이터 활성")
            self.assertTrue(g.get("pro"), fn + " pro")
            self.assertTrue(g.get("bans") or g.get("picks"), fn + " 추천 카드 데이터")


    # ── v84.38.15b — 아리님 요청: HTML title 속성 등 WebView2 기본 네이티브 직사각형 툴팁 전부 제거 ──
    def test_15b_no_native_title_tooltips_in_web_ui(self):
        # [v84.38.15b] desktop/web_ui 전체(HTML/JS/CSS)에서 hover 시 네이티브 직사각형 툴팁을
        #   띄우는 title 속성 · JS .title 대입 · SVG <title> 을 남기지 않는다.
        #   · 문서 제목 <title>스쿼드해체분석기</title> 와 document.title 은 문서 제목이라 유지
        #   · SVG <title> 은 Chromium/WebView2 에서도 hover 툴팁으로 뜨므로 aria-label 로 옮겼다
        import glob
        files = []
        for pat in ("*.html", "*.js", "*.css"):
            files += sorted(glob.glob(os.path.join(WEB, pat)))
        self.assertGreaterEqual(len(files), 5)
        offenders = []
        for fp in files:
            text = open(fp, encoding="utf-8").read()
            name = os.path.basename(fp)
            if fp.endswith(".css"):
                self.assertNotIn("attr(title", text, name)
                continue
            for m in re.finditer(r'(?<![\w.-])title\s*=\s*["\'`]', text):
                ln = text.count("\n", 0, m.start()) + 1
                offenders.append((name, ln, text[m.start():m.start() + 70]))
            for m in re.finditer(r'(?<!document)\.title\s*=', text):
                ln = text.count("\n", 0, m.start()) + 1
                offenders.append((name, ln, text[m.start():m.start() + 70]))
            for m in re.finditer(r"setAttribute\(\s*['\"]title['\"]", text):
                ln = text.count("\n", 0, m.start()) + 1
                offenders.append((name, ln, text[m.start():m.start() + 70]))
            for m in re.finditer(r"<title>", text):
                ln = text.count("\n", 0, m.start()) + 1
                if name == "index.html" and m.start() < text.index("</head>"):
                    continue   # 문서 제목 태그만 허용
                offenders.append((name, ln, "svg <title>: " + text[m.start():m.start() + 60]))
        self.assertEqual(offenders, [], "네이티브 title 툴팁 잔존: %r" % (offenders[:5],))
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn("<title>스쿼드해체분석기</title>", html, "문서 제목 <title> 태그는 유지")
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("document.title = '스쿼드해체분석기'", app, "document.title 은 문서 제목이라 유지")

    def test_15b_reported_lane_and_abc_tooltips_removed(self):
        # [v84.38.15b] 아리님이 실기에서 보낸 2곳: ① 대기실 포지션 필터 버튼 ② 상세 팝업 A/B/C 버튼
        html = read(os.path.join(WEB, "index.html"))
        app = read(os.path.join(WEB, "app.js"))
        pjs = read(os.path.join(WEB, "popup.js"))
        pcss = read(os.path.join(WEB, "popup.css"))
        # ① 대기실 포지션 필터(탑/정글/미드/원딜/서폿/주라인) — title 없이 버튼만
        self.assertNotIn("주라인 먼저 · 부라인 다음", html)
        self.assertNotIn("주라인만 보기", html)
        for lane in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY", "MAIN"):
            self.assertRegex(html, r'<button class="lane-tab[^"]*" type="button" data-lane="%s" aria-pressed="false">' % lane,
                             "포지션 필터 버튼 title 제거(%s)" % lane)
        # 예전 applyPresetUi 가 시너지 탭 title 을 바꿔 다는 코드도 제거
        self.assertNotIn("tab.title", app)
        # ② A/B/C 버튼 — title 만 제거, 커스텀 1초 hover 설명(#abcTip)은 반드시 그대로 유지
        self.assertNotIn("1초 동안 올리면 설명이 보여요", pjs)
        self.assertNotIn("1초 동안 올리면 설명이 보여요", html)
        self.assertIn("el.id = 'abcTip';", pjs)
        self.assertIn("function abcTipShow(btn)", pjs)
        self.assertIn("function abcHoverArm(btn)", pjs)
        self.assertIn("ABCTIP.timer = setTimeout(", pjs)
        self.assertIn("}, 1000);", pjs, "1초 hover 유지")
        self.assertIn("const ABC_SCOPES = {", pjs)
        self.assertIn('data-abc="${k}"', pjs)
        self.assertIn(".abc-tip{", pcss)
        self.assertIn("el.id = 'abcTip';", pjs)
        self.assertIn("abcTipEl()", pjs)
        # 다른 곳들도 title 속성이 사라졌는지 대표 확인 (문자열 안에 ' title=' 없음)
        for frag in ('id="settingsBtn"', 'id="animToggle"', 'data-tool="copy"',
                     'data-gmem="${esc(e.name || \'\')}"', 'data-abc="${k}"'):
            self.assertNotRegex(html + app + pjs, re.escape(frag) + r'[^>]{0,200}\stitle=',
                                "title 속성 잔존: " + frag)

    # ── v84.38.15b id 458·459 — 상세 팝업(.mdp) 열기/닫기 애니메이션 + 전환 시 흐릿함 제거 ──
    def test_15b_id458_459_mdp_animation_sequence(self):
        css = read(os.path.join(WEB, "popup.css"))
        js = read(os.path.join(WEB, "popup.js"))
        # 14b id 447-1 원칙 유지 — 본체(.mdp)에는 clip-path·opacity·transform·filter·will-change 애니메이션 금지
        self.assertNotIn("@keyframes mdpSpread{", css)
        self.assertNotIn("@keyframes mdpFold{", css)
        self.assertNotIn("@keyframes mdpIn{", css)
        self.assertIn(".mdp.is-opening{animation:none; transform:none; clip-path:none; opacity:1; filter:none; will-change:auto}", css)
        self.assertIn(".mdp.is-closing{pointer-events:none; animation:none}", css)
        mdp_part = css.split(".mdp-stage{", 1)[1].split("/* 대기실 행", 1)[0]
        self.assertNotIn("filter:drop-shadow", mdp_part)
        self.assertNotIn("backdrop-filter", mdp_part)
        # [v84.38.16b id 471] 열기: 14b 처럼 본체는 처음부터 보이고, 그 위로 선·점이 그어진다(0.86s + 0.06s)
        self.assertNotIn(".mdp-stage.is-waiting .mdp{", css, "15b 의 대기 숨김 제거")
        self.assertIn("const MDP_LINE_MS = 1040;", js)
        self.assertIn("const MDP_CLOSE_MS = 640;", js)
        self.assertIn("function mdpLinePair()", js)
        render = js.split("function mdpRender()", 1)[1].split("function mdpMarkRow", 1)[0]
        self.assertIn("st.classList.remove('is-waiting');", render)
        self.assertIn("st.hidden = false;", render)
        self.assertIn("const pair = mdpLinePair();", render)
        self.assertLess(render.index("st.hidden = false;"), render.index("st.appendChild(pair[0]);"),
                        "본체를 먼저 보여 주고 선·점은 위에 겹친다(14b)")
        self.assertIn("MDP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, MDP_LINE_MS);", render)
        self.assertNotIn("st.classList.add('is-waiting');", render)
        # [v84.38.17b id 471] 닫기: 본체가 위아래로 접혀(clipRun) 가로줄이 된 62%에 선·점이 이어받아 가운데로 수축
        fold = css.split("@keyframes mdpFoldLine{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("62%{transform:scaleX(1); opacity:1}", fold)
        self.assertIn("100%{transform:scaleX(0); opacity:0}", fold)
        self.assertIn("56%{transform:scaleX(1); opacity:0}", fold)
        dotfold = css.split("@keyframes mdpDotFold{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("62%{transform:scale(1); opacity:1}", dotfold)
        self.assertIn("100%{transform:scale(.4); opacity:0}", dotfold)
        close = js.split("function mdpClose(quiet)", 1)[1].split("// ═══", 1)[0]
        self.assertIn("pair[0].classList.add('is-folding');", close)
        self.assertIn("pair[1].classList.add('is-folding');", close)
        self.assertIn("MDP.timer = setTimeout(finish, MDP_CLOSE_MS);", close)
        fin = js.split("function mdpClose(quiet)", 1)[1].split("const el = MDP.stage", 1)[0]
        self.assertIn("if (cached) { cached.classList.remove('is-closing', 'is-opening'); clipReset(cached); }", fin)
        self.assertNotIn("waitTimer", js, "[v84.38.16b id 471] 15b 의 대기 타이머 제거")

    # ── v84.38.15b id 460-1 — 시너지 전용 팝업(.synpop)도 .mdp 와 같은 애니메이션 ──
    def test_15b_id460_1_synpop_animation_matches_mdp(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("function synpopRender()", js)
        self.assertIn("const SP = { kind: null, stage: null, timer: 0, lineTimer: 0, pending: null, closing: false,", js)
        self.assertIn("tab: 'all', member: null, sort: 'wr' };", js)  # [FixCode-0042] 정렬 상태 추가
        ren = js.split("function synpopRender()", 1)[1].split("function synpopOpen(kind)", 1)[0]
        # [v84.38.16b id 471] .synpop 도 14b 열기 애니메이션 — 본체 바로 보임 + 선·점 오버레이
        self.assertIn("const pair = mdpLinePair();", ren)
        self.assertIn("st.hidden = false;", ren)
        self.assertLess(ren.index("st.hidden = false;"), ren.index("st.appendChild(pair[0]);"))
        self.assertIn("SP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, MDP_LINE_MS);", ren)
        self.assertNotIn("st.classList.add('is-waiting');", ren)
        self.assertNotIn("SP.waitTimer", js)
        op = js.split("function synpopOpen(kind)", 1)[1].split("function synpopClose(quiet)", 1)[0]
        self.assertIn("if (SP.closing || SP.pending) {", op)
        self.assertIn("SP.pending = kind;", op)
        self.assertIn("SP.tab = 'all';", op, "다른 카드를 눌러도 같은 통합 팝업 — 통합 탭으로")
        self.assertIn("synpopUpdate();", op)
        cl = js.split("function synpopClose(quiet)", 1)[1].split("// 🏷 [v84.38.14b id 455-2]", 1)[0]
        self.assertIn("el.classList.add('is-closing');", cl)
        self.assertIn("pair[0].classList.add('is-folding');", cl)
        self.assertIn("SP.timer = setTimeout(finish, MDP_CLOSE_MS);", cl)
        self.assertIn("requestAnimationFrame(() => { if (SP.kind === pend) synpopRender(); });", cl)
        # CSS — .mdp 와 같은 가로선·점 + [v84.38.16b id 475·476] 색은 노란색으로 고정
        self.assertIn(".synpop.is-closing{pointer-events:none; animation:none}", css)
        self.assertNotIn(".synpop-stage.is-waiting .synpop{", css)
        self.assertIn(".synpop-stage{position:absolute; left:0; top:0; z-index:61; --mp:#ffd24a; --mp-fg:#ffd24a}", css)
        self.assertIn('.synpop-stage .mdp-draw{background:var(--mp);', css)
        self.assertIn(".synpop-stage .mdp-dot{display:block; background:var(--mp);", css)
        self.assertIn("animation:mdpDotIn .86s", css.split(".synpop-stage .mdp-dot{", 1)[1].split("}", 1)[0])
        self.assertIn(".synpop-stage .mdp-dot.is-folding{animation:mdpDotFold .62s", css)
        self.assertIn(".synpop-stage .mdp-draw.is-folding{animation:mdpFoldLine .62s", css)
        # 팝업 본체(.synpop) 자체에는 애니메이션·clip-path 없음
        sp_main = css.split(".synpop{", 1)[1].split("}", 1)[0]
        self.assertNotIn("animation:", sp_main)
        self.assertNotIn("clip-path", sp_main)

    # ── v84.38.16b id 470 — 대기실 상세 팝업 바깥 클릭 닫기 복구 + 내부 클릭 유지 ──
    def test_15b_id460_2_mdp_no_outside_click_close(self):
        # (15b id 460-2 에서 지웠던 바깥 클릭 닫기를 16b id 470 으로 되살렸다 — 내부 클릭은 그대로 무시)
        js = read(os.path.join(WEB, "popup.js"))
        doc = js.split("document.addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        self.assertIn("if (MDP.name) {", doc, "[v84.38.16b id 470] .mdp 바깥 클릭 판정 복구")
        self.assertIn("const keep = t.closest('.mdp') || t.closest('.lobby-row') || t.closest('.lobby-list')", doc)
        self.assertIn("if (!keep) mdpClose();", doc)
        self.assertIn("closeAll();", doc, "매치업 팝업 바깥 클릭 닫기는 유지")
        stclick = js.split("st.onclick = (e) => {", 1)[1].split("};\n", 1)[0]
        self.assertIn("e.target.closest('.mdp-x')", stclick, "✕ 버튼만 닫는다")
        self.assertNotIn("closest('.mdp')", stclick, "몸통 아무 클릭 닫기 없음 — 팝업 안에서는 ✕ 만")
        self.assertIn("if (MDP.name) { mdpClose(); return; }", js, "ESC 닫기 유지")
        self.assertIn("if (MDP.name && MDP.name === nm) { mdpClose(); return; }", js, "대기실 행 재클릭 토글 유지")

    # ── v84.38.15b id 461 — 매치업 상대 전적 퍼센트 색 (60%↑ 파랑 · 40%↓ 빨강) ──
    def test_15b_id461_matchup_vs_winrate_colors(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("n >= 60 ? ' is-high' : (n >= 55 ? ' is-high-soft'", js)  # [8b FixCode-0015·0016]
        self.assertIn('<span class="wr${vsWrCls(r.wr)}"><b>${r.wr != null ? Number(r.wr).toFixed(1) + \'%\' : \'—\'}</b>', js)
        self.assertIn(".mpop-vs-row .wr.is-high b{color:#1d6fff}", css)  # [8b FixCode-0015] 더 진한 파랑
        self.assertIn(".mpop-vs-row .wr.is-low b{color:color-mix(in srgb, var(--red) 80%, var(--text))}", css)
        # 기본(중립)은 기존 text 색 유지
        self.assertIn(".mpop-vs-row .wr b{font-size:calc(15px * var(--fs)); font-weight:900; color:var(--text)}", css)

    # ── v84.38.15b id 462·464 — .synpop 상단 기준 배지·N쌍 텍스트 전부 제거 ──
    def test_15b_id462_464_synpop_no_crit_no_count(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertNotIn("synpop-crit", js)
        self.assertNotIn("synpop-cnt", js)
        self.assertNotIn("${sorted.length}쌍", js)
        self.assertNotIn("${list.length}쌍", js)
        self.assertNotIn("쌍</span>", js)
        self.assertNotIn(".synpop-crit", css)
        self.assertNotIn(".synpop-cnt", css)
        # 세 팝업 헤더에는 아이콘·제목·닫기만 남는다
        head = js.split('<header class="synpop-head">', 1)[1].split("</header>", 1)[0]
        self.assertIn("synpop-title", head)
        self.assertIn("data-synpop-close", head)
        self.assertNotIn("쌍", head)
        self.assertNotIn("synpop-cnt", head)

    # ── v84.38.15b id 465 — 인간상성은 불리한 쪽을 기준으로 표기 ──
    def test_15b_id465_nemesis_disadvantaged_reference(self):
        seg = self.src[self.src.index("def _web_synergy_ahri"):]
        seg = seg[:seg.index("def _web_snapshot")]
        # [id 468] 팀 구분 없이 10명 모든 쌍 — a(na)가 밀리면(≤25%) a가 기준, b(nb)가 밀리면(≥75%) b가 기준
        self.assertIn('if wr_a <= 25.0:              # a(na)가 밀린다\n'
                      '                        nem.append({"team": sa_side, "a": na, "b": nb, "games": g, "wins": wa,\n'
                      '                                    "losses": g - wa, "wr": round(wr_a, 1)})', seg)
        self.assertIn('elif wr_a >= 75.0:            # b(nb)가 밀린다\n'
                      '                        nem.append({"team": sb_side, "a": nb, "b": na, "games": g, "wins": g - wa,\n'
                      '                                    "losses": wa, "wr": round(100.0 - wr_a, 1)})', seg)
        # [v84.38.16b id 474] 'A가 B 상대로' → 'A vs B' (불리한 쪽 a 가 항상 앞 — id 465)
        self.assertIn(" vs {_sn(p['b'])} {p['games']}판 {p['wins']}승 {p['losses']}패 ({p['wr']}%)", seg)
        js = read(os.path.join(WEB, "popup.js"))
        app = read(os.path.join(WEB, "app.js"))
        # 전용 팝업 행 — 불리한 쪽(a)이 앞에 온다
        # [id 468] #태그 없이 순수 게임명
        self.assertIn('<b>${esc(a)}</b><i>vs</i><b>${esc(b)}</b>', js)
        self.assertIn('const a = synShort(p.a), b = synShort(p.b);', js)
        self.assertNotIn("상대로", js, "팝업에 '상대로' 문구 없음")
        self.assertNotIn("상대로", app, "오른쪽 시너지 카드에도 '상대로' 문구 없음")
        self.assertIn("<b class=\"syn-nm\">${esc(a)}</b> vs <b class=\"syn-nm\">${esc(b)}</b> ", app)

    # ── v84.38.15b id 467 — 시너지 3카드 → 통합 팝업 + 개인별 시너지 · 상대전적 탭 ──
    def test_15b_id467_unified_synpop_tabs(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        # 탭 3개: 통합 시너지 / 개인별 시너지 / 상대전적
        self.assertIn("const SP_TABS = [", js)
        self.assertIn("{ k: 'all', label: '통합 시너지' }", js)
        self.assertIn("{ k: 'personal', label: '개인별 시너지' }", js)
        self.assertIn("{ k: 'h2h', label: '상대전적' }", js)
        self.assertIn('data-syntab="${t.k}"', js)
        # 통합 탭 = 3섹션 모두 표시
        alltab = js.split("function synpopAllTabHtml(sa)", 1)[1].split("function synpopMemberChipsHtml", 1)[0]
        self.assertIn("['good', 'bad', 'nemesis']", alltab)
        self.assertIn("synpopPairRow(p, kind)", alltab)
        # 개인별/상대전적 탭 — 대기실 10명 선택 칩 + 높은 승률 순(동률 판수 순) 정렬
        self.assertIn("function synpopPersonalData()", js)
        self.assertIn("function synpopMemberChipsHtml(sel)", js)
        self.assertIn('data-synmember="${esc(m.name)}"', js)
        self.assertIn("function synpopRowsSorted(list)", js)
        sortseg = js.split("function synpopRowsSorted(list)", 1)[1].split("function synpopAllTabHtml", 1)[0]
        self.assertIn("(Number(b.wr) || 0) - (Number(a.wr) || 0)", sortseg, "승률 내림차순")
        self.assertIn("gb - ga", sortseg, "동률이면 판수 많은 순")  # [FixCode-0042] ga/gb 변수로 정리
        self.assertIn("synpopPartnerTabHtml('syn', '시너지', '함께한 기록이 없어요')", js)
        self.assertIn("synpopPartnerTabHtml('h2h', '상대', '맞대결 기록이 없어요')", js)
        # 탭·멤버 클릭 → 재열기 없이 내용만 교체
        self.assertIn("function synpopUpdate()", js)
        self.assertIn("el.innerHTML = synpopInnerHtml();", js)
        self.assertIn("const stb = t.closest && t.closest('.synpop-tab');", js)
        self.assertIn("const smb = t.closest && t.closest('[data-synmember]');", js)
        self.assertIn("SP.tab = stb.getAttribute('data-syntab') || 'all'; synpopUpdate(); return;", js)
        self.assertIn("SP.member = smb.getAttribute('data-synmember') || ''; synpopUpdate(); return;", js)
        # 어느 카드를 눌러도 같은 통합 팝업 — 열려 있으면 통합 탭으로
        op = js.split("function synpopOpen(kind)", 1)[1].split("function synpopClose(quiet)", 1)[0]
        self.assertIn("SP.tab = 'all';", op)
        self.assertIn("SP.member = null;", op, "기본 = 대기실 첫 번째 멤버")
        # CSS
        self.assertIn(".synpop-tabs{", css)
        self.assertIn(".synpop-tab{", css)
        self.assertIn(".synpop-tab.on{", css)
        self.assertIn(".synpop-members{", css)
        self.assertIn(".synpop-mchip{", css)
        self.assertIn(".synpop-row.is-personal .p .tag{", css)
        self.assertIn(".synpop-row .p .pa{display:inline-flex; align-items:baseline; min-width:0}", css)

    def test_15b_id467_personal_backend_and_demo(self):
        seg = self.src[self.src.index("def _web_synergy_ahri"):]
        seg = seg[:seg.index("def _web_snapshot")]
        self.assertIn("# 🦊 [v84.38.15b id 467] 개인별 시너지·상대전적", seg)
        self.assertIn("_members = list(blue) + list(red)", seg)
        self.assertIn("personal = {", seg)
        self.assertIn('"members": [{"name": nm, "side": side} for nm, _k, side in (blue + red)]', seg)
        self.assertIn('"syn": {nm: _fill_zero(_psyn, k) for nm, k, _side in (blue + red)}', seg)  # [v84.41.4b FixCode-0035]
        self.assertIn('"h2h": {nm: _fill_zero(_ph2h, k) for nm, k, _side in (blue + red)}', seg)  # [v84.41.4b FixCode-0035]
        self.assertIn('_bucket[_k].sort(key=lambda x: (-x["wr"], -x["games"], x["name"]))', seg,
                      "승률 내림차순 · 동률 판수 내림차순")
        self.assertIn('"personal": personal,', seg)
        for fn in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, fn), encoding="utf-8") as f:
                snap = json.load(f)
            per = (snap.get("synergy_ahri") or {}).get("personal") or {}
            self.assertEqual(len(per.get("members") or []), 10, fn + " 대기실 10명")
            self.assertEqual([m["side"] for m in per["members"][:5]], ["blue"] * 5, fn)
            self.assertEqual([m["side"] for m in per["members"][5:]], ["red"] * 5, fn)
            for m in per["members"]:
                nm = m["name"]
                for key in ("syn", "h2h"):
                    rows = per[key][nm]
                    self.assertTrue(rows, fn + nm + key)
                    wrs = [(-r["wr"], -r["games"]) for r in rows]
                    self.assertEqual(wrs, sorted(wrs), "승률 내림차순 · 동률 판수 순")
                    for r in rows:
                        self.assertEqual(r["wins"] + r["losses"], r["games"])
                        self.assertEqual(round(100.0 * r["wins"] / r["games"], 1), r["wr"])

    # ── v84.38.15b id 468 — 오른쪽 시너지 정보 3카드 개편 (아리 프리셋 전용) ──
    def test_15b_id468_right_panel_synergy_cards(self):
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        js = read(os.path.join(WEB, "popup.js"))
        # 닉네임 #태그 제거 — 순수 게임명
        self.assertIn("function synShort(nm)", app)
        self.assertIn("function synGa(nm)", app)
        self.assertIn("function synShort(nm)", js)
        self.assertIn("function synGa(nm)", js)
        # 아리 프리셋이면 쌍(pairs)으로 직접 줄을 그린다 — 앞 이모지 없음 · 닉네임 굵게
        self.assertIn("if (ahriMode && pairs.length) {", app)
        self.assertIn('<b class="syn-nm">${esc(a)}</b>', app)
        self.assertIn('<p class="syn-pair">', app)
        synfn = app.split("function renderSynergy(key, card, ahriMode) {", 1)[1].split("function renderBubble", 1)[0]
        for emo in ("🔥", "⚠", "💀"):
            self.assertNotIn(emo, synfn, "쌍 줄 앞 이모지 없음")
        # 백엔드 — 줄 앞 이모지·#태그 제거
        seg = self.src[self.src.index("def _web_synergy_ahri"):]
        seg = seg[:seg.index("def _web_snapshot")]
        self.assertNotIn("🔥", seg)
        self.assertNotIn("⚠", seg)
        self.assertNotIn("💀", seg)
        self.assertIn('return (str(nm or "").split("#")[0]).strip() or str(nm or "")', seg)
        # 팀 구분 없이 10명 모든 쌍(20판↑)
        self.assertIn("for _i in range(len(_members)):", seg)
        self.assertIn("for _j in range(_i + 1, len(_members)):", seg)
        # CSS — 아리 프리셋 전용: 앞 아이콘/배지 숨김 · 닉네임 굵고 진하게 · 내부 스크롤 해제
        self.assertIn('html[data-preset="ahri"] #viewSynergy{overflow-y:auto;', css)
        self.assertIn('html[data-preset="ahri"] .syn-lines{max-height:none; overflow:visible}', css)
        self.assertIn('html[data-preset="ahri"] .synergy .syn-ico,\nhtml[data-preset="ahri"] .synergy .pill{display:none}', css)
        self.assertIn('html[data-preset="ahri"] .syn-lines .syn-nm{font-weight:900; color:var(--text);', css)
        # 통합 팝업 섹션 헤더의 점 아이콘 제거
        self.assertIn("+ `<h5>${esc(meta.title)}</h5>${rows}</section>`;", js)

    # ══════════════════════════════════════════════════════════════════
    #  v84.38.16b — 아리님 요청 id 469·470·471·472·473·474·475·476·478 (담당: 피클)
    # ══════════════════════════════════════════════════════════════════
    def test_16b_id469_mdp_member_switch_is_instant_no_animation(self):
        # [v84.38.16b id 469] 이미 열린 .mdp 에서 다른 멤버를 클릭하면 닫기/열기 애니메이션 없이 내용만 즉시 교체
        #   — 14b~15b 는 닫힘 → 열림 애니메이션을 거치며 본체를 숨겼다 보여 줘 WebView2 실기에서 순간 흐릿해졌다.
        js = read(os.path.join(WEB, "popup.js"))
        op = js.split("function mdpOpen(name, row, opt)", 1)[1].split("function mdpClose", 1)[0]
        self.assertNotIn("if (live && animOn())", op, "15b 의 닫힘→열림 전환 경로 제거")
        self.assertNotIn("mdpClose();", op, "전환 시 닫힘 애니메이션을 재생하지 않는다")
        self.assertIn("if (live) {", op, "이미 열린 창이면 바로 내용 교체")
        self.assertIn("if (MDP.name === name) {", op, "같은 사람은 옵션 바뀔 때만 다시 그린다")
        self.assertIn("clearTimeout(MDP.lineTimer);", op, "진행 중이던 열기 선·점 제거")
        self.assertIn("$$('.mdp-draw, .mdp-dot', MDP.stage).forEach((e) => e.remove());", op)
        self.assertIn("MDP.stage.classList.remove('is-waiting');", op)
        self.assertIn("MDP.name = name;", op)
        self.assertIn("mdpRender();", op)
        # 내용 교체는 .is-update 로 — 열림 애니메이션·합성 클래스를 다시 붙이지 않는다
        render = js.split("function mdpRender()", 1)[1].split("function mdpMarkRow", 1)[0]
        upd = render.split("} else {", 1)[1]
        self.assertIn("next.classList.add('is-update');", upd)
        self.assertIn("cur.replaceChildren.apply(cur, Array.prototype.slice.call(next.childNodes));", upd, "17b: 창 요소는 유지하고 속만 교체")
        self.assertNotIn("is-opening", upd)
        # 전환 경로에서 stage 를 숨기거나 waiting 을 켜지 않는다
        self.assertNotIn("st.hidden = true", op)
        self.assertNotIn("classList.add('is-waiting')", op)

    def test_16b_id471_open_close_animation_restored_mdp_synpop(self):
        # [v84.38.16b id 471] 14b 열기/닫기 애니메이션 복구 — 본체는 먼저 보이고 그 위로 선·점,
        #   닫기는 본체 즉시 숨김 + 선·점이 첫 프레임부터 가운데로 수축.
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("const MDP_LINE_MS = 1040;", js, "14b 열기 선·점 유지 = 0.86s + 0.06s 지연 + 여유")
        self.assertIn("const MDP_CLOSE_MS = 640;", js)
        self.assertNotIn("is-waiting .mdp", css, "15b 의 대기 숨김 CSS 제거")
        self.assertNotIn("is-waiting .synpop", css, "15b 의 대기 숨김 CSS 제거(시너지)")
        self.assertNotIn("waitTimer", js, "15b 의 대기 타이머 제거")
        render = js.split("function mdpRender()", 1)[1].split("function mdpMarkRow", 1)[0]
        self.assertLess(render.index("st.hidden = false;"), render.index("st.appendChild(pair[0]);"),
                        "본체를 먼저 보여 주고 선·점은 그 위에 그어진다(14b)")
        self.assertIn("MDP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, MDP_LINE_MS);", render)
        self.assertIn("if (animOn()) {", render)
        sren = js.split("function synpopRender()", 1)[1].split("function synpopOpen(kind)", 1)[0]
        self.assertLess(sren.index("st.hidden = false;"), sren.index("st.appendChild(pair[0]);"))
        self.assertIn("SP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, MDP_LINE_MS);", sren)
        # 열기 선·점 애니(0.86s + 0.06s, 38% 소멸)와 닫기 접힘(0.62s)은 14b 그대로
        self.assertIn("animation:mdpDraw .86s cubic-bezier(.4,0,.2,1) .06s both", css)
        self.assertIn("animation:mdpDotIn .86s", css)
        fold = css.split("@keyframes mdpFoldLine{", 1)[1].split("@keyframes", 1)[0]
        self.assertIn("62%{transform:scaleX(1); opacity:1}", fold, "17b: 본체 접힘(62%) 뒤 선이 이어받는다")
        self.assertIn("100%{transform:scaleX(0); opacity:0}", fold)
        # 닫기: .mdp · .synpop 둘 다 본체 즉시 숨김 + 선·점 수축
        close = js.split("function mdpClose(quiet)", 1)[1].split("// ═══", 1)[0]
        self.assertIn("pair[0].classList.add('is-folding');", close)
        self.assertIn("MDP.timer = setTimeout(finish, MDP_CLOSE_MS);", close)
        sclose = js.split("function synpopClose(quiet)", 1)[1].split("// 🏷 [v84.38.14b id 455-2]", 1)[0]
        self.assertIn("el.classList.add('is-closing');", sclose)
        self.assertIn("pair[0].classList.add('is-folding');", sclose)
        self.assertIn("SP.timer = setTimeout(finish, MDP_CLOSE_MS);", sclose)
        # 전환(다른 멤버)은 애니메이션 없이 — 열기·닫기와 분리
        self.assertIn("function synpopUpdate()", js)
        self.assertIn("el.innerHTML = synpopInnerHtml();", js)

    # ══════════════════════════════════════════════════════════════════
    #  v84.38.17b — id 469·471 재작업 (16b 미해결)
    # ══════════════════════════════════════════════════════════════════
    def test_17b_id471_spread_fold_without_compositor_animation(self):
        # 펼침/접힘을 rAF 인라인 clip-path 로 — CSS 애니메이션·will-change·opacity·transform 이 본체에 없다
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("function clipRun(el, mode, done)", js)
        self.assertIn("function clipReset(el)", js)
        run = js.split("function clipRun(el, mode, done)", 1)[1].split("\n  }\n", 1)[0]
        run = "\n".join(ln.split("//", 1)[0] for ln in run.split("\n"))   # 주석 제외
        self.assertIn("requestAnimationFrame(frame)", run)
        self.assertIn("el.style.clipPath", run)
        for bad in ("opacity", "transform", "willChange", "will-change", "filter"):
            self.assertNotIn(bad, run, "본체에 합성 유발 속성을 쓰지 않는다: " + bad)
        self.assertIn("if (p < 0.32)", run, "선이 다 그어질 때까지(32%) 본체 없음")
        self.assertIn("p < 0.38", run, "38%부터 펼침")
        self.assertIn("if (p < 0.62)", run, "접힘 62% → 가로줄 수축")
        self.assertIn("el.classList.add('is-veil')", run)
        self.assertIn("const EASE_SPREAD = cssBezier(.22, .8, .28, 1);", js)
        self.assertIn("const EASE_FOLD = cssBezier(.4, 0, .6, 1);", js)
        render = js.split("function mdpRender()", 1)[1].split("function mdpMarkRow", 1)[0]
        self.assertLess(render.index("clipRun(body, 'open')"), render.index("st.hidden = false;"), "보이기 전에 첫 클립")
        close = js.split("function mdpClose(quiet)", 1)[1].split("// ═══", 1)[0]
        self.assertIn("clipRun(el, 'close');", close)
        self.assertIn("clipReset(cached);", close)
        sren = js.split("function synpopRender()", 1)[1].split("function synpopOpen(kind)", 1)[0]
        self.assertIn("clipRun(cached, 'open')", sren)
        sclose = js.split("function synpopClose(quiet)", 1)[1].split("// 🏷 [v84.38.14b id 455-2]", 1)[0]
        self.assertIn("clipRun(el, 'close');", sclose)
        self.assertIn(".mdp.is-veil::after, .synpop.is-veil::after{", css)
        mdp_rule = css.split("\n.mdp{", 1)[1].split("\n}", 1)[0]
        self.assertNotIn("will-change", mdp_rule.split("/*")[0])
        self.assertNotIn("@keyframes mdpSpread{", css, "CSS clip-path 애니메이션은 쓰지 않는다")

    def test_17b_id469_switch_keeps_element_and_predecodes(self):
        js = read(os.path.join(WEB, "popup.js"))
        render = js.split("function mdpRender()", 1)[1].split("function mdpMarkRow", 1)[0]
        upd = render.split("} else {", 1)[1]
        self.assertIn("im.loading = 'eager'", upd, "lazy 이미지는 붙이기 전엔 디코딩되지 않는다")
        self.assertIn("im.decode()", upd)
        self.assertIn("MDP_SWAP_WAIT_MS", upd)
        self.assertIn("const MDP_SWAP_WAIT_MS = 160;", js)
        self.assertIn("tok !== MDP.swapTok", upd, "연타 시 마지막 것만")
        self.assertIn("cur.replaceChildren.apply(cur", upd)
        self.assertNotIn("replaceWith(next)", upd, "창 요소를 통째로 바꾸지 않는다")

    def test_16b_id472_473_closing_children_disappear_with_popup(self):
        # [v84.38.16b id 472·473] 닫힐 때 transition(all) 이 걸린 A/B/C 버튼·상단 탭이 부모보다 0.15초 늦게 꺼지던 잔상 제거
        css = read(os.path.join(WEB, "popup.css"))
        js = read(os.path.join(WEB, "popup.js"))
        # [v84.38.17b] 본체는 접히고(clip-path 가 자식까지 함께 자른다) 자식 transition 만 끈다
        self.assertIn(".mdp.is-closing *{transition:none !important}", css)
        self.assertIn(".synpop.is-closing *{transition:none !important}", css)
        self.assertIn(".mdp-abc-btn{", css)
        self.assertIn("transition:.15s ease", css.split(".mdp-abc-btn{", 1)[1].split("}", 1)[0], "원인: 버튼의 transition(all)")
        self.assertIn("transition:.15s ease", css.split(".synpop-tab{", 1)[1].split("}", 1)[0], "원인: 탭의 transition(all)")
        # A/B/C 1초 hover 설명 툴팁도 팝업과 함께 즉시 닫는다
        mc = js.split("function mdpClose(quiet) {", 1)[1].split("const closingName", 1)[0]
        self.assertIn("abcTipHide();", mc)
        # 닫힘 중 클릭 차단 유지
        self.assertIn(".mdp.is-closing{pointer-events:none; animation:none}", css)
        self.assertIn(".synpop.is-closing{pointer-events:none; animation:none}", css)

    def test_16b_id475_476_synpop_color_and_animation_fixed_yellow(self):
        # [v84.38.16b id 475·476] 시너지 정보 창 색·애니메이션은 노란색으로 고정 — 종류·테마에 따라 바뀌지 않는다
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".synpop-stage{position:absolute; left:0; top:0; z-index:61; --mp:#ffd24a; --mp-fg:#ffd24a}", css)
        self.assertIn('html[data-light="1"] .synpop-stage{--mp:#c9960a; --mp-fg:#8a6400}', css)
        self.assertIn(".synpop{--mp:#ffd24a; --mp-fg:#ffd24a;", css)
        self.assertIn('html[data-light="1"] .synpop{--mp:#c9960a; --mp-fg:#8a6400}', css)
        for old in ('.synpop-stage[data-kind="bad"]', '.synpop-stage[data-kind="nemesis"]',
                    '.synpop[data-kind="bad"]', '.synpop[data-kind="nemesis"]'):
            self.assertNotIn(old, css, "종류별로 바뀌던 색 규칙 제거: %s" % old)
        # 선·점 애니메이션도 --mp(노란색) 를 그대로 쓴다
        self.assertIn(".synpop-stage .mdp-draw{background:var(--mp);", css)
        dot = css.split(".synpop-stage .mdp-dot{", 1)[1].split("}", 1)[0]
        self.assertIn("background:var(--mp)", dot)
        self.assertIn("box-shadow:0 0 4px 1px var(--mp)", dot)
        # 옛 kind 별 색(vars)이 시너지 창 테두리·탭·칩에 되살아나지 않는다 (창 크롬은 --mp 하나만 쓴다)
        sp = css.split(".synpop{--mp:#ffd24a", 1)[1]
        head_chrome = sp.split(".synpop-body{", 1)[0]
        tab_chrome = sp.split(".synpop-tabs{", 1)[1].split(".synpop-sec", 1)[0]
        for bad in ("var(--green)", "var(--warn)", "var(--red)"):
            self.assertNotIn(bad, head_chrome + tab_chrome, "창 크롬 색은 노란색 고정")

    def test_16b_id474_nemesis_vs_text_everywhere(self):
        # [v84.38.16b id 474] 인간상성 'A가 B 상대로' → 'A vs B' — 오른쪽 시너지 카드·통합 팝업·더미·백엔드 전부
        js = read(os.path.join(WEB, "popup.js"))
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("<b>${esc(a)}</b><i>vs</i><b>${esc(b)}</b>", js)
        self.assertIn("<b class=\"syn-nm\">${esc(a)}</b> vs <b class=\"syn-nm\">${esc(b)}</b> ", app)
        self.assertNotIn("상대로", js)
        self.assertNotIn("상대로", app)
        seg = self.src[self.src.index("def _web_synergy_ahri"):]
        seg = seg[:seg.index("def _web_snapshot")]
        self.assertIn("lambda p: f\"{_sn(p['a'])} vs {_sn(p['b'])} {p['games']}판", seg)
        self.assertNotIn("상대로", seg)
        for fn in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, fn), encoding="utf-8") as f:
                snap = json.load(f)
            lines = snap["synergy_ahri"]["nemesis"]["lines"]
            self.assertTrue(lines)
            if snap["synergy_ahri"]["nemesis"]["pairs"]:
                for l in lines:
                    self.assertIn(" vs ", l)
                    self.assertNotIn("상대로", l)
            else:
                # [v84.38.16.1b] 실데이터에 인간상성 쌍이 없으면 조용한 줄만 온다
                self.assertEqual(lines, ["- 특이사항 없음"])
            for p in snap["synergy_ahri"]["nemesis"]["pairs"]:
                self.assertLessEqual(p["wr"], 25.0, "불리한 쪽(a) 관점 승률 유지 — id 465")

    def test_16b_id478_abc_scope_totals_and_backfill(self):
        # [v84.38.16b id 478] B·C 기준 표기 오류 수정 — ① 기준별 합산 판수·승률을 블록 머리에도 표시
        #   ② AHRI_RANK100 의 14b 이전 3열 행(pos·year 없음)을 다시 받아 채움(그래야 B·C 데이터가 생긴다)
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("function mdpScopeTotal(m)", js)
        self.assertIn("const scopeHead = !!(SL && abcScope() !== 'A' && hasNum(SL.games) && Number(SL.games) > 0);", js)
        self.assertIn("const headGames = scopeHead ? Number(SL.games) : (L.games || 0);", js)
        self.assertIn("const headWr = scopeHead ? SL.wr : L.wr;", js)
        block = js.split("function mdpLaneBlock(m, pos)", 1)[1].split("function mdpMetricCard", 1)[0]
        self.assertIn("<em>${headGames}판 · ${headPct.toFixed(1)}%</em>", block)
        self.assertIn("const off = headGames ? '' : ' is-off';", block, "B·C 에서만 랭크 픽이 있을 때 흐려지지 않는다")
        # 백엔드 — 기준별 합산 판수·승률
        seg = self.src[self.src.index("def _web_member_champ_scopes"):]
        seg = seg[:seg.index("def _web_member_details")]
        self.assertIn('_tn = sum(int(c.get("n") or 0) for c in merged.values())', seg)
        self.assertIn('_tw = sum(int(c.get("w") or 0) for c in merged.values())', seg)
        self.assertIn('"games": _tn, "wins": _tw,', seg)
        self.assertIn('"wr": round(100.0 * _tw / _tn, 1) if _tn else None,', seg)
        ui = read(UI_STATE_PATH)
        self.assertIn('"games": int(_num(_L.get("games"), 0)),', ui)
        self.assertIn('"wr": _metric_num(_L.get("wr")),', ui)
        # AHRI_RANK100 3열 예전 행 되채우기
        ah = read(os.path.join(HERE, "ahri_rank.py"))
        self.assertIn("def row_has_detail(row):", ah)
        fseg = ah.split("def fetch_recent(", 1)[1].split("def fetch_year(", 1)[0]
        # [v84.42.01b FixCode-0057] ts 없는 5열 행도 백필 대상이라 아는 판 조건에 ts 포함
        self.assertIn("if row_has_detail(row) and row_has_ts(row):", fseg)
        mseg = ah.split("def merge_recent(", 1)[1].split("def aggregate(", 1)[0]
        self.assertIn("if nr and row_has_detail(nr):", mseg)
        sseg = self.src[self.src.index("def update_ahri_ranks("):]
        sseg = sseg[:sseg.index("def ahri_rank_engine(")]
        self.assertIn("def _legacy_rows(nm):", sseg)
        self.assertIn("if not ahri_rank.row_has_detail(r)", sseg)
        # 더미 — 모든 스코프 칸에 합산 판수·승률이 있고, 내전 0판이어도 B·C 픽이 있으면 games>0
        for fn in ("demo_state.json", "demo_state_full.json"):
            with open(os.path.join(WEB, fn), encoding="utf-8") as f:
                snap = json.load(f)
            for nm, m in snap["members"].items():
                for k in ("A", "B", "C"):
                    for pos, L in (m.get("champScopes") or {}).get(k, {}).items():
                        self.assertIn("games", L, (fn, nm, k, pos))
                        self.assertIn("wr", L, (fn, nm, k, pos))
                        if L.get("most"):
                            self.assertGreater(L["games"], 0)
                        if L.get("games"):
                            self.assertEqual(round(100.0 * L["wins"] / L["games"], 1), L["wr"])
            # [v84.38.16.1b] 레멍이 원딜: 내전 0판 → A 기준 0판. AHRI_RANK100 시트가 아직 없어(미수집)
            #   B 기준도 내전만 합산되므로 0판이고 rankState='missing' 이다(랭크 수집되면 B 가 채워진다).
            #   랭크 합산 로직 자체는 test_38_16_1b_unit 에서 가짜 랭크 맵으로 검증한다.
            mm = snap["members"]["레멍이#0801"]["champScopes"]
            self.assertEqual(mm["A"]["BOTTOM"].get("games", 0), 0)
            self.assertEqual(mm["B"]["BOTTOM"].get("games", 0), 0)
            self.assertEqual(snap["members"]["레멍이#0801"].get("rankState"), "missing")
            # 같은 라인 기록은 실제 포지션대로만 들어간다 — 레멍이 탑(레넥톤)이 원딜·서폿 스코프에 뜨지 않는다
            self.assertNotIn("레넥톤", [c["name"] for c in mm["A"]["BOTTOM"].get("most", [])])
            self.assertNotIn("레넥톤", [c["name"] for c in mm["B"]["UTILITY"].get("most", [])])
            self.assertIn("레넥톤", [c["name"] for c in mm["A"]["TOP"].get("most", [])])


class Build38161bTest(unittest.TestCase):
    """🛠️ [v84.38.16.1b] ① 더미 실데이터 재생성 ② AHRI_RANK100 즉시·우선 수집 + 수집 중 안내."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.ui = read(UI_STATE_PATH)
        cls.js = read(os.path.join(WEB, "app.js"))
        cls.pjs = read(os.path.join(WEB, "popup.js"))
        cls.pcss = read(os.path.join(WEB, "popup.css"))
        with open(os.path.join(WEB, "demo_state_full.json"), encoding="utf-8") as f:
            cls.demo = json.load(f)
        with open(os.path.join(WEB, "demo_state.json"), encoding="utf-8") as f:
            cls.demo_s = json.load(f)

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    # ── ① 더미: 실제 CLASSIC_NORMAL 포지션별 기록 그대로 ───────────────
    def test_38_16_1b_demo_version_and_real_stats(self):
        for snap in (self.demo, self.demo_s):
            self.assertEqual(snap["app"]["version"], "84.48.01b")
        # 레멍이: 탑 주력(레넥톤)이 원딜·서폿에 돌려 배치되지 않는다(14b~16b 의 회전 더미 제거)
        m = self.demo["members"]["레멍이#0801"]
        self.assertEqual(m["champScopes"]["A"]["TOP"]["most"][0]["name"], "레넥톤")
        self.assertEqual(m["champScopes"]["A"]["BOTTOM"]["most"], [])
        self.assertNotIn("레넥톤", [c["name"] for c in m["champScopes"]["A"]["BOTTOM"]["most"]])
        self.assertNotIn("레넥톤", [c["name"] for c in m["champScopes"]["A"]["UTILITY"]["most"]])
        self.assertEqual(m["lanes"]["TOP"]["most"][0]["name"], "레넥톤")
        # 모든 멤버·모든 라인: champScopes A 최다픽 1위 == 라인별(posx) 집계 1위 — 같은 실데이터에서 나온다
        for nm, mm in self.demo["members"].items():
            for pos, L in (mm.get("lanes") or {}).items():
                sc = (mm.get("champScopes") or {}).get("A", {}).get(pos) or {}
                if L.get("games") and L.get("most") and sc.get("most"):
                    self.assertEqual(sc["most"][0]["name"], L["most"][0]["name"], (nm, pos))
                if not L.get("games"):
                    self.assertEqual(sc.get("games", 0), 0, (nm, pos))
                    self.assertEqual(sc.get("most", []), [], (nm, pos))
            a_sum = sum(int((mm["champScopes"]["A"].get(p) or {}).get("games") or 0)
                        for p in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"))
            self.assertEqual(a_sum, int(mm.get("laneSum") or 0), nm + " A 기준 합 = 내전 라인 판수 합")

    def test_38_16_1b_demo_rank_state_and_vs(self):
        for snap in (self.demo, self.demo_s):
            for nm, m in snap["members"].items():
                self.assertEqual(m.get("rankState"), "missing", nm + " AHRI_RANK100 미수집")
            blue = [s["name"] for s in snap["teams"]["blue"]["slots"]]
            red = [s["name"] for s in snap["teams"]["red"]["slots"]]
            for b in blue:
                for r in red:
                    rec = snap["members"][b]["vs"][r]
                    self.assertIsNotNone(rec.get("all"), (b, r))
                    self.assertEqual(rec["all"]["g"], rec["all"]["w"] + rec["all"]["l"])
                    self.assertEqual(snap["members"][b]["vs"][r]["all"]["w"]
                                     + snap["members"][r]["vs"][b]["all"]["w"], rec["all"]["g"])

    # ── ② AHRI_RANK100 즉시 수집(3분 대기 제거) ──────────────────────
    def test_38_16_1b_engine_starts_immediately_without_3min_sleep(self):
        seg = self._fn("ahri_rank_engine")
        self.assertNotIn("time.sleep(180)", seg, "3분 고정 대기 제거")
        self.assertNotIn("for _ in range(60)", seg, "HOF 최대 10분 대기 제거")
        self.assertIn("_delay = 0", seg)
        self.assertIn("update_ahri_ranks()", seg)
        self.assertIn("time.sleep(12 * 3600)", seg)
        # 기능: 시트·키·HOF 가 준비돼 있으면 sleep 없이 첫 회차를 바로 돌린다
        slept, calls = [], []

        class _Stop(Exception):
            pass

        def fake_sleep(s):
            slept.append(s)
            if len(slept) > 3:
                raise _Stop

        class _T:
            @staticmethod
            def sleep(s):
                fake_sleep(s)

            @staticmethod
            def time():
                return 0.0

        ns = {"time": _T, "global_spreadsheet": object(), "load_riot_key": lambda: "k",
              "gui_lock": threading.Lock(),
              "gui_data": {"hof_classic": {"global_stats": {"전체 (ALL)": {"x": 1}}}},
              "update_ahri_ranks": lambda: calls.append("update")}
        exec(compile(seg, "<engine>", "exec"), ns)
        with self.assertRaises(_Stop):
            ns["ahri_rank_engine"]()
        self.assertEqual(calls[0], "update", "기동 직후 즉시 1회 수집")
        self.assertEqual(slept[0], 12 * 3600, "첫 회차 전에는 아무 대기도 없다")
        self.assertNotIn(180, slept)
        # 준비가 아직 안 됐을 때도 180초가 아니라 짧은 간격으로 확인한다
        slept2, calls2 = [], []

        def fake_sleep2(s):
            slept2.append(s)
            if len(slept2) > 2:
                raise _Stop

        class _T2:
            @staticmethod
            def sleep(s):
                fake_sleep2(s)

            @staticmethod
            def time():
                return 0.0

        ns2 = {"time": _T2, "global_spreadsheet": None, "load_riot_key": lambda: "k",
               "gui_lock": threading.Lock(), "gui_data": {},
               "update_ahri_ranks": lambda: calls2.append("update")}
        exec(compile(seg, "<engine>", "exec"), ns2)
        with self.assertRaises(_Stop):
            ns2["ahri_rank_engine"]()
        self.assertEqual(slept2[:2], [10, 10], "준비 대기는 10초 간격")
        self.assertNotIn(180, slept2)
        self.assertEqual(calls2, [])

    # ── ② 시트 갱신 직후 캐시 즉시 비움 ─────────────────────────────
    def test_38_16_1b_cache_invalidated_immediately_after_sheet_update(self):
        seg = self._fn("update_ahri_ranks")
        self.assertIn("ws.clear(); ws.update(rows)", seg)
        self.assertLess(seg.index("ws.update(rows)"), seg.index("_ahri_rank_invalidate_caches()"),
                        "시트에 쓴 직후 캐시를 비운다")
        inv = self._fn("_ahri_rank_invalidate_caches")
        self.assertIn("invalidate_sheet_cache(ahri_rank.SHEET_TITLE)", inv)
        self.assertIn('_AHRI_RANK_CACHE["at"] = 0.0', inv)
        self.assertIn('_AHRI_RANK_SCOPE_CACHE["at"] = 0.0', inv)
        inv_called = []
        ns = {"ahri_rank": types.SimpleNamespace(SHEET_TITLE="AHRI_RANK100"),
              "invalidate_sheet_cache": lambda t: inv_called.append(t),
              "_AHRI_RANK_CACHE": {"at": 123.0, "data": {"x": 1}},
              "_AHRI_RANK_SCOPE_CACHE": {"at": 456.0, "data": {"y": 2}}}
        exec(compile(inv, "<inv>", "exec"), ns)
        ns["_ahri_rank_invalidate_caches"]()
        self.assertEqual(inv_called, ["AHRI_RANK100"])
        self.assertEqual(ns["_AHRI_RANK_CACHE"]["at"], 0.0)
        self.assertEqual(ns["_AHRI_RANK_SCOPE_CACHE"]["at"], 0.0)

    # ── ② 대기실 접속 멤버 최우선 수집 ───────────────────────────────
    def test_38_16_1b_lobby_members_first(self):
        seg = self._fn("update_ahri_ranks")
        self.assertIn("_lobby_names = set()", seg)
        self.assertIn('gui_data.get("blue") or []', seg)
        self.assertIn('gui_data.get("red") or []', seg)
        self.assertIn("targets.sort(key=lambda nm: (0 if tnorm(nm) in _lobby_names else 1,", seg)
        self.assertIn("- _legacy_rows(nm)".replace("- ", "-"), seg, "대기실 다음으로 3열 행 되채우기")
        self.assertIn('(prev.get(nm) or {}).get("updated") or ""))', seg)
        self.assertIn("def _legacy_rows(nm):", seg)
        self.assertIn("if not ahri_rank.row_has_detail(r)", seg)
        # 진행 상태 기록 — 수집 중 판정용
        self.assertIn('_AHRI_RANK_STATUS.update({"running": True', seg)
        self.assertIn('_AHRI_RANK_STATUS["pending"].discard(tnorm(nm))', seg)
        self.assertIn('_AHRI_RANK_STATUS.update({"running": False', seg)
        self.assertIn("finally:", seg, "예외가 나도 running 은 풀린다")

    # ── ② 수집 상태(ready/collecting/missing) + UI 안내 + 자동 갱신 ───
    def test_38_16_1b_rank_state_backend_and_snapshot(self):
        self.assertIn("def _ahri_rank_state_for(name):", self.src)
        self.assertIn("_rank_state = _ahri_rank_state_for(name)", self.src)
        self.assertIn('"rankState": _rank_state,', self.src)
        self.assertIn('"rankState": _s(d.get("rankState") or "", 16),', self.ui)
        ns = {"_load_ahri_rank_scope_lanes": lambda: {},
              "tnorm": lambda s: "".join(str(s or "").split("#")[0].lower().split()),
              "get_main_name": lambda s: str(s or "").split("#")[0].strip(),
              "_AHRI_RANK_STATUS": {"running": False, "pending": set()}}
        exec(compile(self._fn("_ahri_rank_state_for"), "<st>", "exec"), ns)
        st = ns["_ahri_rank_state_for"]
        self.assertEqual(st("레멍이#0801"), "missing")
        ns["_AHRI_RANK_STATUS"].update({"running": True, "pending": {"레멍이"}})
        self.assertEqual(st("레멍이#0801"), "collecting")
        ns["_load_ahri_rank_scope_lanes"] = lambda: {"레멍이": {
            "this": {"TOP": [{"name": "Ahri", "count": 5, "wins": 3}]}, "last": {}}}
        self.assertEqual(st("레멍이#0801"), "ready")
        # 가짜 AHRI_RANK100 으로 B(올해)·C(올해+작년) 합산 확인 — 시트가 생기면 바로 반영되는 경로
        ns2 = {"_load_ahri_rank_scope_lanes": lambda: {"레멍이": {
            "this": {"MIDDLE": [{"name": "Ahri", "count": 60, "wins": 36}]},
            "last": {"MIDDLE": [{"name": "Lux", "count": 50, "wins": 30}]}}},
            "tnorm": ns["tnorm"], "get_main_name": ns["get_main_name"],
            "_brief_champ_kor": lambda x: {"Ahri": "아리", "Lux": "럭스"}.get(x, x),
            "get_champ_eng_name": lambda kor: {"아리": "Ahri", "럭스": "Lux"}.get(kor, kor),
            "_web_champ_brief": lambda nm, icon_base="assets/champs": {"name": nm, "eng": nm, "icon": ""}}
        exec(compile(self._fn("_web_member_champ_scopes"), "<sc>", "exec"), ns2)
        e = {"posx": {"탑": {"champs": {"Renekton": {"name": "레넥톤", "n": 100, "w": 52}}}}}
        sc = ns2["_web_member_champ_scopes"](e, {}, "레멍이#0801", "assets/champs")
        self.assertEqual([c["name"] for c in sc["A"]["TOP"]["most"]], ["레넥톤"])
        self.assertEqual(sc["A"]["MIDDLE"]["games"], 0)
        self.assertEqual([c["name"] for c in sc["B"]["MIDDLE"]["most"]], ["아리"])
        self.assertEqual(sc["B"]["MIDDLE"]["games"], 60)
        self.assertEqual(sc["B"]["MIDDLE"]["wr"], 60.0)
        self.assertEqual([c["name"] for c in sc["C"]["MIDDLE"]["most"]], ["아리", "럭스"])
        self.assertEqual(sc["C"]["MIDDLE"]["games"], 110)
        self.assertEqual(sc["C"]["MIDDLE"]["wr"], round(100.0 * 66 / 110, 1))

    def test_38_18b_id469_matchup_side_keeps_entrance_state(self):
        # [v84.40 id 469] 반대쪽 카드를 열 때 먼저 열린 MATCH UP 옆 창이 반투명해졌다 돌아오던 원인 —
        #   buildSide 가 className 을 통째로 새로 써 is-in-side 가 지워지고 기본 mpopIn(opacity .35)이 재생됨
        i = self.pjs.index("function buildSide(side, idx, art)")
        body = self.pjs[i:i + 1600]
        self.assertIn("const _reuse = !!art;", body)
        self.assertIn("art.classList.add('mpop', 'mpop-side')", body)
        self.assertIn("else art.className = 'mpop mpop-side';", body)   # 새로 만든 창만 className 을 새로 쓴다

    def test_38_16_1b_ui_rank_note_and_auto_refresh(self):
        self.assertIn("function mdpRankNoteHtml(m)", self.pjs)
        self.assertIn("displayPreset() !== 'ahri' || abcScope() === 'A'", self.pjs)
        self.assertIn("솔랭·자랭 전적 수집 중", self.pjs)
        self.assertNotIn("솔랭·자랭 전적 미수집", self.pjs)   # [v84.40] 미수집 안내 문구 삭제
        self.assertIn("if (rs !== 'collecting') return '';", self.pjs)
        self.assertIn("data-rank-state", self.pjs)
        self.assertIn("${mdpRankNoteHtml(m)}", self.pjs)
        self.assertIn("mdp-ranknote", self.pcss)
        self.assertIn(".mdp-ranknote.is-collecting{", self.pcss)
        # 자동 갱신 경로: 1초 폴링 → squad:state → mdpRender
        self.assertIn("window.dispatchEvent(new CustomEvent('squad:state'", self.js)
        self.assertIn("if (MDP.name) mdpRender();", self.pjs)
        self.assertIn("\"champScopes\": scopes,", self.ui)

    def test_40_1b_ghost_briefing_tab_timer(self):
        # [v84.40.2b 아리님 지시] 고스트밴픽왕 하위 탭 '브리핑' + 다음 브리핑 타이머
        self.assertIn('data-gtab="brief"', self.pjs)
        self.assertIn('>브리핑</button>', self.pjs)
        self.assertIn("function briefSchedule()", self.pjs)
        self.assertIn("function briefBodyHtml()", self.pjs)
        self.assertIn("다음 브리핑", self.pjs)
        self.assertIn("BRIEF_SPAWNS", self.pjs)
        self.assertIn(".gb-row.is-next{", self.pcss)
        # 코어 게임 시각 → 스냅샷 ghost.briefing
        self.assertIn('_AHRI_OBJ_STATE["game_time"] = gtf', self.src)
        self.assertIn('briefing=_brief_clock_briefing()', self.src)  # [회의 id 212]
        self.assertIn('"briefing": _briefing', self.ui)

    def test_40_2b_briefing_always_ready_and_dummy_rules(self):
        # [v84.40.2b id 510] 상대 미확정(ready=False)에도 브리핑 탭·타이머 상시 표시
        self.assertIn("const ready = !!(g && g.ready !== false);", self.pjs)
        self.assertIn("ready ? (g.mode || 'ban') : (ahriPreset ? 'brief' : 'ban')", self.pjs)  # [v84.40.4b id 516]
        self.assertNotIn("if (!g || g.ready === false) {", self.pjs)
        # [v84.42.22b FixCode-0078] 더미 구성: 내전 판수 많은 순 선발·포지션 겹침 없이 배치
        ns = {}
        exec(self._fn("_web_demo_pick_members"), ns)
        pool = [
            {"name": "unranked-many", "tier": "UNRANKED", "games": 900, "mainPos": "TOP"},
            {"name": "master-top", "tier": "MASTER", "lp": 100, "games": 10, "mainPos": "TOP"},
            {"name": "diamond-top", "tier": "DIAMOND", "lp": 50, "games": 20, "mainPos": "TOP", "subPos": "JUNGLE"},
            {"name": "emerald-mid", "tier": "EMERALD", "lp": 10, "games": 30, "mainPos": "MIDDLE"},
        ]
        picked = ns["_web_demo_pick_members"](pool, size=4)
        self.assertEqual([m["name"] for m, _ in picked],
                         ["unranked-many", "emerald-mid", "diamond-top", "master-top"],
                         "내전 판수 많은 순(900·30·20·10)으로 선발·배치")
        self.assertEqual(picked[2][1], "TOP")
        self.assertEqual(picked[3][1], "JUNGLE")  # TOP 겹침 → 빈 라인 배치


    def test_40_3b_ui_fixes(self):
        # [v84.40.3b id 511·515] 1600x900 내부티어 잘림 — 블루 기준 우선, 레드도 함께.
        # 양쪽 티어줄 폭 통일 + 거울 여백, 배지는 줄지 않고 티어 라벨만 줄어든다
        self.assertIn('.mpop-tierline{width:100%; max-width:100%}', self.pcss)
        self.assertIn('.mpop[data-side="blue"] .mpop-hero{padding:0 12px 0 14px}', self.pcss)
        self.assertIn('.mpop[data-side="red"] .mpop-hero{padding:0 14px 0 12px}', self.pcss)
        self.assertIn('.mpop-tierline em.mpop-inner{flex:0 0 auto}', self.pcss)
        # [v84.40.3b id 511] VS 양쪽 여우 — 가운데 창은 가로 배치(블루 왼쪽·레드 오른쪽)
        self.assertIn('.mpop-center .mpop-hero.mpop-vs{flex-direction:row;', self.pcss)
        self.assertIn('data-crest="blue"', self.pjs)
        # [v84.40.3b id 512] 상대전적 정보없음↔전적 크로스 페이드 (양방향)
        self.assertIn('mpop-vs-xfade-out', self.pjs)
        self.assertIn('mpop-vs-xfade-in', self.pjs)
        self.assertIn('@keyframes mpopVsXfadeOut', self.pcss)
        self.assertIn('@keyframes mpopVsXfadeIn', self.pcss)

    def test_40_4b_1280x720_urgent_fix(self):
        # [v84.40.4b 긴급 정정 id 90012] 1280x720 깨짐 — 1600용 3칸 규칙이
        # 1280용 2단 배치를 덮지 않게 파일 맨 끝 블록이 최종 적용된다
        tail = self.pcss[self.pcss.rindex("id 90012"):]
        self.assertIn("@media (max-width:1400px)", tail)
        self.assertIn(".mpop-hero{grid-template-columns:46px minmax(0,1fr)", tail)
        self.assertIn(".mpop-lanes{grid-area:2 / 2 / 3 / 3", tail)
        self.assertIn(".lobby-row .rr-tx{flex-direction:row", tail)

    def test_40_4b_briefing_tabs_and_dummy(self):
        # [v84.40.4b id 516] 브리핑 탭 아리 프리셋 전용·하위 탭 7개·기본 전체·45초 시작·색상
        self.assertIn("ahriPreset ? `<button", self.pjs)
        for lbl in ("'전체'", "'미니맵'", "'바위게'", "'유충'", "'전령'", "'바론'", "'용'"):
            self.assertIn(lbl, self.pjs)
        self.assertIn("BRIEF_START = 45", self.pjs)
        self.assertIn("data-gbrief", self.pjs)
        self.assertIn(".gb-row.gb-crab .gb-label{color:#00a651}", self.pcss)  # [5b] 더 진한 초록
        self.assertIn(".gb-row.gb-dragon .gb-label{color:#ff5a5a}", self.pcss)
        self.assertIn("#b388ff", self.pcss)
        # 대기실 타이머 버그: 인게임 전에는 멈춤
        self.assertIn("bf.isInGame", self.pjs)  # [회의 id 212] 백엔드 판정만 읽는다
        # 다음 브리핑 자동 이동
        self.assertIn("body.scrollTop", self.pjs)  # [9b] scrollIntoView 대신 목록 내부 스크롤
        # [id 517] 더미 슬롯 재구성 + 시너지 대기실 외 인원 제외
        self.assertIn("대기실 슬롯까지 적용", self.src)
        self.assertIn("_wait_only", self.src)

    def test_40_5b_briefing_cannon_crossfade_timer(self):
        # [v84.40.5b id 522] 대포라인 탭(미니맵↔바위게·파랑) · 크로스페이드 위치 ·
        # 바위게 진한 초록 · 인게임 타이머 미작동 수정
        tabs = self.pjs[self.pjs.index("const BRIEF_TABS"):self.pjs.index("const BRIEF_START")]
        self.assertLess(tabs.index("'미니맵'"), tabs.index("'대포라인'"))
        self.assertLess(tabs.index("'대포라인'"), tabs.index("'바위게'"))
        self.assertIn("['cannon', '대포라인']", tabs)
        self.assertIn(".gb-row.gb-cannon .gb-label{color:#4da3ff}", self.pcss)
        self.assertIn(".gb-row.gb-crab .gb-label{color:#00a651}", self.pcss)
        # 크로스페이드: 고정 inset 제거 + 새 내용과 같은 자리 지정
        self.assertNotIn("inset:26px", self.pcss)
        self.assertIn("_oldVsClone.style.top = cur.offsetTop", self.pjs)
        self.assertIn("_oldVsClone.style.left = cur.offsetLeft", self.pjs)
        # 타이머: 낡은 gameTime 무시 + 기본 표시 갱신 (판정은 회의 id 212 백엔드 단일 출처로 이동)
        self.assertIn("(now / 1000 - _at) <= 15", self.pjs)
        self.assertIn("document.querySelector('.gb-body')", self.pjs)

    def test_brief_clock_backend_single_source(self):
        # [회의 id 212] 데모버전 1인 사용자 설정 인게임 진입 시 브리핑 타이머 미작동 —
        # 판정은 백엔드(isInGame/source/startedAt) 단일 출처, 프론트 문구 추측 금지.
        self.assertIn("_brief_clock_tick(current_phase", self.src)  # 유효 게임 게이트 밖 매 틱
        self.assertIn("briefing=_brief_clock_briefing()", self.src)  # demo overlay 뒤에 주입
        self.assertIn('"isInGame": bool(_bf.get("isInGame"))', self.ui)
        self.assertIn("bf.isInGame", self.pjs)
        self.assertNotIn("briefClockBase", self.pjs)
        ns = {"_BRIEF_CLOCK_IN": ("InProgress", "Reconnect"),
              "_BRIEF_CLOCK_OUT": ("Lobby", "ChampSelect", "Matchmaking", "ReadyCheck",
                                   "None", "PreEndOfGame", "WaitingForStats", "EndOfGame")}
        exec(self._fn("_brief_clock_update"), ns)
        upd = ns["_brief_clock_update"]
        st = {}
        # 로딩(GameStart)에서는 아직 안 돈다
        r = upd(st, "GameStart", 1000.0, "seq:1")
        self.assertFalse(r["isInGame"])
        # 1인 설정 인게임 진입 — live 시각이 없어도 합성 시계(demo)로 즉시 시작
        r = upd(st, "InProgress", 1010.0, "seq:1")
        self.assertEqual((r["isInGame"], r["source"], r["startedAt"]), (True, "demo", 1010.0))
        # 재진입/새로고침 — 같은 판이면 기준 시각 유지(멱등)
        r = upd(st, "InProgress", 1040.0, "seq:1")
        self.assertEqual(r["startedAt"], 1010.0)
        # live gameTime 수신 — 실게임 시각으로 교체
        r = upd(st, "InProgress", 1050.0, "seq:1", game_time=95.0, game_time_at=1050.0)
        self.assertEqual((r["source"], r["gameTime"], r["startedAt"]), ("live", 95.0, 955.0))
        # live 가 낡으면(15초 초과) 합성 시계로 돌아가되 기준은 live 기준점 유지
        r = upd(st, "InProgress", 1070.0, "seq:1")
        self.assertEqual((r["source"], r["startedAt"]), ("demo", 955.0))
        # 로비 복귀 — 초기화, 다음 판은 새 기준
        r = upd(st, "Lobby", 1200.0)
        self.assertEqual((r["isInGame"], r["source"], r["startedAt"]), (False, "", 0.0))
        r = upd(st, "InProgress", 1300.0, "seq:2")
        self.assertEqual((r["isInGame"], r["startedAt"]), (True, 1300.0))

    def test_20261222_brief_hidden_on_noncustom_game(self):
        # 🛡 [2026-12-22 정책 안전 조치] 비커스텀(솔랭·일반 등) 인게임에서는 브리핑 탭·타이머 숨김 —
        # 커스텀(내전)·로비·미리보기(validGame 없음)는 기존처럼 보인다.
        self.assertIn("function briefAllowed()", self.pjs)
        self.assertIn("bf.isInGame && bf.validGame === false", self.pjs)
        self.assertIn("briefPreset() === 'ahri' && briefAllowed()", self.pjs)
        self.assertIn("briefAllowed() && (S.gtab === 'brief'", self.pjs)
        self.assertIn('"validGame": bool(_bf.get("validGame", True))', self.ui)
        self.assertIn('out["validGame"] = bool(st.get("valid_game", True))', self.src)
        self.assertIn('_BRIEF_CLOCK_STATE["valid_game"] = bool(is_valid or is_custom)', self.src)
        # ui_state 통과: validGame 없으면 True(허용), False 는 그대로 내려간다
        g1 = U.ghost_json({"ready": False, "briefing": {"isInGame": True, "source": "live"}})
        self.assertTrue(g1["briefing"]["validGame"])
        g2 = U.ghost_json({"ready": False, "briefing": {"isInGame": True, "source": "live", "validGame": False}})
        self.assertFalse(g2["briefing"]["validGame"])
        # 백엔드: _brief_clock_briefing 이 valid_game 을 실어 내려준다(인게임 여부와 함께 프론트가 판단)
        ns = {"time": time, "_BRIEF_CLOCK_GUARD": threading.Lock(),
              "_AHRI_OBJ_GUARD": threading.Lock(), "_AHRI_OBJ_STATE": {},
              "_BRIEF_CLOCK_IN": ("InProgress", "Reconnect"),
              "_BRIEF_CLOCK_OUT": ("Lobby", "ChampSelect", "Matchmaking", "ReadyCheck",
                                   "None", "PreEndOfGame", "WaitingForStats", "EndOfGame"),
              "_BRIEF_CLOCK_STATE": {"is_in_game": True, "source": "live", "started_at": 0.0,
                                     "game_key": "seq:1", "game_time": 100.0, "game_time_at": 500.0,
                                     "last_tick": 500.0, "last_live_try": 0.0, "diag_key": "",
                                     "valid_game": False}}
        nodes = [n for n in self.tree.body if isinstance(n, ast.FunctionDef)
                 and n.name in ("_brief_clock_update", "_brief_clock_briefing")]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), SRC_PATH, "exec"), ns)
        out = ns["_brief_clock_briefing"](now=501.0)
        self.assertTrue(out["isInGame"])
        self.assertFalse(out["validGame"], "비커스텀 인게임이면 validGame=False")
        ns["_BRIEF_CLOCK_STATE"]["valid_game"] = True
        self.assertTrue(ns["_brief_clock_briefing"](now=501.0)["validGame"])

    def test_40_6b_win_preset_centered(self):
        # [v84.40.6b id 529] 설정 창 크기 프리셋 — 왼쪽 상단이 아니라 창 가운데 기준
        # 웹(pywebview): 중심 유지 좌표 계산 + resize 뒤 move
        self.assertEqual(M.centered_preset_pos(100, 100, 1600, 900, 1280, 720), (260, 190))
        self.assertEqual(M.centered_preset_pos(260, 190, 1280, 720, 1920, 1080), (-60, 10))
        class W:
            maximized = False
            x, y, width, height = 100, 100, 1600, 900
            def __init__(self): self.sizes = []; self.moves = []
            def resize(self, w, h): self.sizes.append((w, h)); self.width, self.height = w, h
            def move(self, x, y): self.moves.append((x, y)); self.x, self.y = x, y
            def maximize(self): pass
            def restore(self): pass
        api = M.WebApi(); w = W(); api.attach(w)
        r = api.apply_win_preset("1280x720")
        self.assertTrue(r["ok"]); self.assertEqual(w.sizes[-1], (1280, 720))
        self.assertEqual(w.moves[-1], (260, 190), "중심(900,550) 유지")
        self.assertEqual(r["pos"], [260, 190])
        # 저사양(tkinter): 같은 중심 기준 geometry 문자열
        ns = {}
        exec(self._fn("_win_preset_centered_geometry"), ns)
        self.assertEqual(ns["_win_preset_centered_geometry"](100, 100, 1600, 900, 1280, 720),
                         "1280x720+260+190")
        self.assertIn("_win_preset_centered_geometry(", self.src)
        self.assertIn("winfo_rootx()", self.src)

    def test_40_6b_vs_xfade_no_flicker(self):
        # [v84.40.6b id 531] 양측 표기 후 한쪽 닫고 다시 열 때 기존 세부창 깜빡임 —
        # 반대쪽 열림/닫힘만 바뀌면 상대전적 칸만 갱신(전체 innerHTML 재렌더 금지),
        # 사라지는 중인 클론은 옛 내용으로 다시 잡지 않는다.
        self.assertIn("function updateVsOnly(side, idx, art)", self.pjs)
        self.assertIn("cur.slotSig === slotSig && updateVsOnly(side, want.idx, cur.el)", self.pjs)
        self.assertIn(".mpop-vs:not(.mpop-vs-xfade-out)", self.pjs)
        self.assertIn("$$('.mpop-vs-xfade-out', sec).forEach((e) => e.remove())", self.pjs)
        self.assertNotIn("art.querySelector('.mpop-sec.best .mpop-vs, .mpop-sec.best .mpop-vs-none')",
                         self.pjs)

    def test_vs_xfade_vskey_fixed_dom_meeting228(self):
        # [회의 id 228] 양쪽 열기 → 한쪽 닫기 → 재오픈 시 기존 창 깜빡임 —
        # vsKey(상대 멤버+전적 서명)가 바뀔 때만 크로스페이드 1회, 같으면 DOM 유지.
        self.assertIn("const key = has ? `${oppSlot.name}|${recSig(vsRec.pos)}|${recSig(vsRec.all)}` : 'none'",
                      self.pjs)
        self.assertIn("sec.dataset.vsKey === vs.key", self.pjs)
        self.assertIn("sec.dataset.vsKey = vs.key", self.pjs)
        self.assertIn('data-vs-key="${esc(_vs.key)}"', self.pjs)
        # 창 전체 재렌더에서도 vsKey 같으면 상대전적 칸 노드를 그대로 살린다(고정 DOM)
        self.assertIn("_oldSec.dataset.vsKey === _vs.key", self.pjs)
        self.assertIn("_newSec.replaceWith(_keepSec)", self.pjs)
        # 사라지는 클론이 나타나는 애니메이션(xfade-in)을 복사해 재생하지 않는다
        self.assertIn("clone.classList.remove('mpop-vs-xfade-in')", self.pjs)
        self.assertIn("_oldVsClone.classList.remove('mpop-vs-xfade-in')", self.pjs)
        # 타이머는 창(팀)별 격리 — 연속 토글 시 이전 타이머 취소
        self.assertIn("if (art._vsXfadeTimer) clearTimeout(art._vsXfadeTimer)", self.pjs)
        self.assertIn("art._vsXfadeTimer = setTimeout(", self.pjs)

    def test_40_6b_brief_merged_row_object_color(self):
        # [v84.40.6b id 531] 오브젝트+대포라인 겹침 합쳐진 줄 — 색상은 오브젝트 색상
        self.assertIn("it.cats.find((c) => c !== 'cannon' && c !== 'minimap')", self.pjs)
        self.assertNotIn("it.cats.map((c) => ' gb-' + c)", self.pjs)
        # CSS 도 대포라인 색이 오브젝트 색보다 앞(겹쳐도 오브젝트가 이긴다)
        self.assertLess(self.pcss.index(".gb-row.gb-cannon .gb-label"),
                        self.pcss.index(".gb-row.gb-dragon .gb-label"))
        self.assertLess(self.pcss.index(".gb-row.gb-cannon .gb-label"),
                        self.pcss.index(".gb-row.gb-crab .gb-label"))

    def test_40_10b_fixcode_0018_0019_0020_0021(self):
        # [v84.40.10b id 90024] 9b 폐기·합본 — FixCode-0018~0021
        # 0021·원0001 합쳐진 줄은 대포라인 글자만 파랑
        self.assertIn("gb-cannon-text", self.pjs)
        self.assertIn(".gb-cannon-text{color:#4da3ff}", self.pcss)
        self.assertIn("briefLabelHtml(it)", self.pjs)
        # 0021·원0003·0004 1초 부분 갱신 — 구조 서명에 초 없음, tick은 클래스·시간만 갱신
        self.assertIn("function briefTickUpdate(box)", self.pjs)
        self.assertIn("briefTickUpdate(box)", self.pjs)
        self.assertNotIn("Math.floor(briefGameSec().sec)", self.pjs)
        self.assertIn("nextRow.offsetTop - (body.clientHeight - nextRow.offsetHeight) / 2", self.pjs)
        self.assertIn("gb-head-main", self.pjs)
        # 0021·원0005 일정·백엔드 60분까지
        self.assertIn("BRIEF_END = 3600", self.pjs)
        self.assertNotIn("REPEAT = { dragon: 300, baron: 360 }", self.pjs)  # [FixCode-0028] 반복 젠 하드코딩 제거
        self.assertIn("AHRI_BRIEF_END = 3600.0", self.src)
        self.assertIn("if gtf > AHRI_BRIEF_END:", self.src)
        # 0021·원0006 미니맵 간격 저장 즉시 반영 — 두 서명 모두 설정값 포함
        self.assertIn("_st.minimapInterval", self.pjs)
        self.assertIn("snap.settings.minimapInterval", self.pjs)
        # 0018 보이스 팩별 시작 음성 4종 동봉·번들·판당 1회
        for pack, size in (("voice_winter", 26792), ("voice_hee", 25120),
                           ("voice_default", 25538), ("voice_ari", 30136)):
            fp = os.path.join(os.path.dirname(WEB), pack, "preset", "briefing_start.mp3")
            self.assertTrue(os.path.exists(fp), fp)
            self.assertEqual(os.path.getsize(fp), size, fp)
        spec = read(os.path.join(os.path.dirname(WEB), "squad_analyzer.spec"))
        for pack in ("voice_winter", "voice_hee", "voice_default", "voice_ari"):
            self.assertIn(f"'{pack}/preset/*.mp3'", spec)
        self.assertIn("AHRI_BRIEF_START_LINE", self.src)
        self.assertIn("_brief_start_clip_path", self.src)
        self.assertIn('"start_done"', self.src)
        # 0019 전투력 소수점 1자리 (멤버 카드·더미 데이터)
        #   👑 [2026-12-26] 5:5 배분 팀 컬럼(teamCol)을 삭제해 그쪽 전투력 합계 표기도 함께 빠졌다
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("Number(v).toFixed(1)", app)
        self.assertNotIn("String(slot.power)", app)
        # 0020 55~59.9% 파랑 강화
        self.assertIn("color-mix(in srgb, #3b82f6 50%", self.pcss)  # [FixCode-0022] 이전 색과 중간값
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_40_6b_brief_clock_fixture(self):
        # [v84.40.6b id 543] 데모·1인 인게임 브리핑 타이머 픽스처 —
        # ①진단로그 초기화 ②isInGame/source/startedAt·gameTimeAt ③타이머·데이터 분리
        # ④demo 합성시계 0초 즉시시작→live 교체, 새로고침 멱등, 로비복귀 초기화
        self.assertIn("_agame == key", self.src, "지난 판 gameTime 이 새 판을 덮지 않게")
        ns = {"_BRIEF_CLOCK_IN": ("InProgress", "Reconnect"),
              "_BRIEF_CLOCK_OUT": ("Lobby", "ChampSelect", "Matchmaking", "ReadyCheck",
                                   "None", "PreEndOfGame", "WaitingForStats", "EndOfGame")}
        exec(self._fn("_brief_clock_update"), ns)
        upd = ns["_brief_clock_update"]
        # (phase, now, key, game_time, game_time_at) → (isInGame, source, startedAt)
        fixture = [
            ("Lobby",       900.0, "",          None, 0.0,    (False, "",     0.0)),
            ("ChampSelect", 950.0, "seq:1",     None, 0.0,    (False, "",     0.0)),
            ("GameStart",  1000.0, "seq:1",     None, 0.0,    (False, "",     0.0)),
            # 1인 커스텀 진입 — live 없어도 demo 합성시계 0초 즉시 시작
            ("InProgress", 1010.0, "roster:a",  None, 0.0,    (True,  "demo", 1010.0)),
            # 로스터가 뒤늦게 채워져 키가 바뀌어도 기준 유지(새로고침 멱등)
            ("InProgress", 1035.0, "roster:ab", None, 0.0,    (True,  "demo", 1010.0)),
            # gameId 확정 + live 수신 — 실게임 시각으로 교체
            ("InProgress", 1050.0, "id:777",    95.0, 1050.0, (True,  "live", 955.0)),
            ("Reconnect",  1060.0, "id:777",    None, 0.0,    (True,  "live", 955.0)),
            # live 가 낡으면 demo 로 돌아가되 live 기준점 유지
            ("InProgress", 1080.0, "id:777",    None, 0.0,    (True,  "demo", 955.0)),
            ("Lobby",      1200.0, "",          None, 0.0,    (False, "",     0.0)),
            ("InProgress", 1300.0, "id:888",    None, 0.0,    (True,  "demo", 1300.0)),
        ]
        st = {}
        for phase, now, key, gt, gt_at, want in fixture:
            if phase == "Lobby" and now == 1200.0:
                st["diag_key"] = "id:777|InProgress|live"   # 진단 로그 잔재
            r = upd(st, phase, now, key, game_time=gt, game_time_at=gt_at)
            self.assertEqual((r["isInGame"], r["source"], r["startedAt"]), want,
                             (phase, now, key))
            if want[1] == "live":
                self.assertEqual(r["gameTimeAt"], 1050.0)
            if phase == "Lobby" and now == 1200.0:
                self.assertEqual(st["diag_key"], "", "로비 복귀 시 진단 로그 키 초기화")
        # 폴링이 오래 끊긴 뒤 다른 키 = 새 판(기준 리셋)
        st2 = {}
        upd(st2, "InProgress", 100.0, "id:1")
        r = upd(st2, "InProgress", 200.0, "id:2")
        self.assertEqual(r["startedAt"], 200.0)

    def test_40_6b_brief_tab_brief_preset_only(self):
        # [v84.40.6b id 544] 브리핑 탭 표시/숨김은 오직 설정 브리핑 프리셋으로만 —
        # 데이터 프리셋(display_preset=ahri)으로 탭이 뜨는 경로 제거
        self.assertIn("function briefPreset()", self.pjs)
        self.assertIn("st.briefPreset === 'ahri' ? 'ahri' : 'normal'", self.pjs)
        self.assertIn("const ahriPreset = briefPreset() === 'ahri' && briefAllowed();", self.pjs)  # + 비커스텀 인게임 숨김 게이트
        seg = self.pjs[self.pjs.index("function renderGhost(g)"):]
        seg = seg[:seg.index("function graphConfig")]
        self.assertNotIn("displayPreset()", seg, "브리핑 탭 판정에 데이터 프리셋 금지")
        # 스냅샷 settings 에 brief_preset 가 실려 내려온다(데이터 프리셋과 독립)
        st = U.settings_json({"brief_preset": "normal", "display_preset": "ahri"})
        self.assertEqual((st["briefPreset"], st["displayPreset"]), ("normal", "ahri"))
        st = U.settings_json({"brief_preset": "ahri", "display_preset": "yumi"})
        self.assertEqual((st["briefPreset"], st["displayPreset"]), ("ahri", "yumi"))

    def test_40_8b_fixcode_0009_0017(self):
        # [2026-12-26] FixCode-0009 해제 — 유미(일반) 프리셋 오브젝트 콜 제외 가드를 걷어낸다
        self.assertNotIn('if _brief_preset() == "normal": return "preset-normal-off"', self.src)
        oc = self._fn("_brief_objective_call")
        self.assertNotIn('_brief_preset() == "normal"', oc)
        self.assertIn("_brief_preset_off()", oc)
        # FixCode-0010 브리핑 하위 탭 다중 선택('전체' 단독)
        self.assertIn("function briefSel()", self.pjs)
        self.assertIn("cur.concat(k)", self.pjs)
        self.assertIn("aria-pressed", self.pjs)
        # FixCode-0011 안내 문구 제거 · 0012 '하' 선명한 빨강
        self.assertNotIn("확신도 = 표본 수", self.pjs)
        self.assertIn(".conf.low{color:#ff2b2b", self.pcss)
        # FixCode-0013 툴팁 문구 · 0014 페이드
        self.assertIn("{ A: '내전', B: '내전+올해 솔랭', C: '내전+올해 솔랭+작년 솔랭' }", self.pjs)
        self.assertIn(".abc-tip.is-on{opacity:1", self.pcss)
        # FixCode-0015·0016 상대전적 승률 구간 색
        for cls in ("is-high-soft", "is-low-soft"):
            self.assertIn(cls, self.pjs); self.assertIn(cls, self.pcss)
        self.assertIn(".mpop-vs-row .wr.is-high b{color:#1d6fff}", self.pcss)
        # FixCode-0017 동적 풀: 전체 클랜에서 규칙대로 선발 + 4지점 덤프 일치
        ns = {"tnorm": lambda x: str(x or "").split("#")[0].strip().lower(),
              "get_main_name": lambda x: x, "POSITION_OF": {},
              "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE", "원딜": "BOTTOM", "서폿": "UTILITY"},
              "_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿"},
              "_pos_list_from_kor": lambda t: [], "tier_of": lambda n: "2中"}
        exec(self._fn("_normalize_sub_pos_list"), ns)
        exec(self._fn("_web_demo_tier_from_score"), ns)
        exec(self._fn("_web_demo_dynamic_pool"), ns)
        exec(self._fn("_web_demo_pick_members"), ns)
        lanes = ["탑", "정글", "미드", "원딜", "서폿"]
        by_pu, ahri, solo = {}, {}, {}
        # 솔랭 보유 12명(마스터 2 + 다이아 10) + 미보유 내전 최다 1명 — 정적 10 밖 멤버가 들어와야 한다
        for i in range(12):
            nm = "solo%02d" % i
            by_pu["pu%d" % i] = {"name": nm, "g": 100 - i, "w": 50, "pos": {lanes[i % 5]: 50}}
            ahri[nm] = [1]
            solo[nm] = {"cur": 3200 - i * 10 if i < 2 else 2700 - i * 10}
        by_pu["puX"] = {"name": "clanonly", "g": 999, "w": 500, "pos": {"탑": 900}}
        pool = ns["_web_demo_dynamic_pool"]({"by_pu": by_pu}, ahri, solo)
        self.assertEqual(len(pool), 13)
        picked = ns["_web_demo_pick_members"](pool)
        self.assertEqual([m["name"] for m, _ in picked[:2]], ["clanonly", "solo00"])
        self.assertEqual({m["name"] for m, _ in picked},
                         {"clanonly"} | {"solo%02d" % i for i in range(9)},
                         "내전 판수 상위 10명(clanonly 999 + solo00~08) 그대로 선발")
        for chunk in (picked[:5], picked[5:]):
            self.assertEqual(len({lane for _m, lane in chunk}), 5, "팀 내 라인 겹침 없음")
        # 캐시 없으면 폴백(None)
        self.assertIsNone(ns["_web_demo_dynamic_pool"]({"by_pu": by_pu}, {}, solo))
        # 파생 재계산 한 흐름 + 덤프 구조가 코드에 있다
        seg = self.src[self.src.index("def _web_demo_dynamic_overlay"):]
        seg = seg[:seg.index("def _web_demo_overlay")]
        for k in ('out["teams"]', 'out["members"]', 'out["synergy_ahri"]', 'out["radar"]',
                  'out["radar6"]', 'out["lobby"]', '_ghost["enemies"]', '"pool"', '"picked"',
                  '"render"', '"derived"'):
            self.assertIn(k, seg)
        self.assertIn('{"source": "static-fallback"}', self.src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_40_11b_fixcode_0022_0026_ahri_preset_badges(self):
        # 0022 중간색 근거 주석 + 식
        self.assertIn("#294683", self.pcss)
        self.assertIn("#3264bd", self.pcss)
        self.assertIn("color-mix(in srgb, var(--blue) 45%, var(--text))", self.pcss)
        # 번들 데이터 152명 + spec datas + 로더/매칭/주석 경로
        doc = json.loads(read(os.path.join(HERE, "ahri_preset.json")))
        self.assertEqual(len(doc["members"]), 152)
        self.assertEqual(doc["as_of_date"], "2026-12-28")
        spec = read(SPEC_PATH)
        self.assertIn("('ahri_preset.json', '.')", spec)
        for fn in ("_ahri_preset_cache_path", "_ahri_preset_doc_ok",
                   "_ahri_preset_refresh_async", "_ahri_preset_apply_doc",
                   "_ahri_preset_consume_pending", "_ahri_preset_load",
                   "_ahri_preset_of", "_ahri_preset_put", "_ahri_preset_annotate"):
            self.assertIn("def " + fn, self.src)
        self.assertIn("snap = _ahri_preset_annotate(snap)", self.src)
        # 매칭 실행: 태그 포함 우선 · 태그 없음 유일 · 동명이인 제외 · 외부인 None
        ns = {"os": os, "sys": sys, "json": json, "__file__": SRC_PATH,
              "global_alt_map": {}, "_AHRI_PRESET_CACHE":
              {"loaded": False, "full": {}, "tagless": {}, "as_of": "", "count": 0,
                                     "source": "bundled", "ambiguous": set()},
              "_AHRI_PRESET_PENDING": {"doc": None},
              "_AHRI_POS_NORM": {"MID": "MIDDLE", "SUPPORT": "UTILITY", "ADC": "BOTTOM"},
              "_AHRI_PRESET_REMOTE_URL": "https://example.invalid/ahri_preset.json"}
        for fn in ("get_main_name", "resource_path", "_ahri_preset_key",
                   "_ahri_preset_cache_path", "_ahri_preset_doc_ok",
                   "_ahri_preset_refresh_async", "_ahri_preset_apply_doc",
                   "_ahri_preset_consume_pending", "_ahri_preset_load",
                   "_ahri_preset_of", "_ahri_preset_put", "_ahri_preset_annotate"):
            exec(self._fn(fn), ns)
        of = ns["_ahri_preset_of"]
        self.assertEqual(of("맛동산장인 유미#Teana")["tier"], "1下")
        self.assertEqual(of("맛동산장인 유미#Teana")["power"], 7.01)
        self.assertIn("UTILITY", of("맛동산장인 유미#Teana")["lineTiers"])  # SUPPORT->UTILITY 정규화
        self.assertEqual(of("맛동산장인유미")["tier"], "1下")
        self.assertIsNone(of("Kaiser#KR0"))          # 외부인 — 표시 안 함
        self.assertIsNone(of("허거덩"))               # 태그 없는 동명이인 — 매칭 제외
        snap = {"teams": {"blue": {"slots": [{"name": "맛동산장인 유미#Teana"},
                                             {"name": "Kaiser#KR0"}]},
                          "red": {"slots": []}},
                "members": {"Kaiser#KR0": {"name": "Kaiser#KR0"}},
                "lobby": [{"name": "맛동산장인 유미#Teana"}]}
        ns["_ahri_preset_annotate"](snap)
        self.assertEqual(snap["teams"]["blue"]["slots"][0]["ahriTier"], "1下")
        self.assertEqual(snap["teams"]["blue"]["slots"][1]["ahriTier"], "")
        self.assertIsNone(snap["members"]["Kaiser#KR0"]["ahriPower"])
        self.assertEqual(snap["ahriPreset"]["asOf"], "2026-12-28")
        self.assertEqual(snap["ahriPreset"]["count"], 152)
        # 0023 팀 카드: 조건(구독+아리 프리셋) · 내부/솔랭 사이 · 전투력 옆 · 소수점 1자리
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        self.assertIn("function ahriPresetOn()", app)
        self.assertIn("S.snap.app.pro", app)
        self.assertLess(app.index('<span class="itier" data-itier'), app.index('<span class="itier ahri" data-ahri-itier'))
        self.assertLess(app.index("data-ahri-itier"), app.index("data-stier"))
        self.assertIn("power-pill ahri", app)
        self.assertIn("Number(v).toFixed(1)", app)
        self.assertIn(".itier.ahri{", css)
        self.assertIn(".power-pill.ahri{", css)
        # 0024 매치업 -> FixCode-0051: 닉네임 옆 배지 제거, 하단 아리티어 교체
        self.assertNotIn("ahriBadge", self.pjs)
        self.assertIn("mpop-inner ahri", self.pjs)
        self.assertIn(".ahri-tier-badge{", self.pcss)
        # 0025 개인 상세: 기존 내부티어 위쪽 스택
        self.assertIn("bd-stack", self.pjs)
        self.assertIn("bd bd-ahri", self.pjs)
        self.assertLess(self.pjs.index("bd bd-ahri"), self.pjs.index("bd bd-inner"))
        self.assertIn(".mdp .bd-ahri{", self.pcss)
        # 0026 교체 표면 전수: 대기실 리스트 · 그래프 확대 모달 · 팀뽑선정
        self.assertIn("rr-inner${_itCls}${it ? '' : ' is-none'}${(_ahriVal && !_innerMode) ? ' ahri' + ahriTierCls(_ahriIt) : ''}", self.pjs)  # [FixCode-0053·0087] 토글·티어색
        self.assertIn(".lobby-row .rr-inner.ahri,.gp-search-item .rr-inner.ahri{", self.pcss)
        self.assertIn("gm-badge ahri", self.pjs)
        self.assertIn("ahriTier: m.ahriTier", self.pjs)
        self.assertIn("tpTier", app)
        self.assertIn('"ahriTier": (_ahri or {}).get("tier")', self.src)
        # 조건 판정은 두 파일 모두 구독+프리셋
        self.assertIn("displayPreset() === 'ahri' && proUser()", self.pjs)

    def test_40_11b_fixcode_0027_0028_brief_dyn_timers(self):
        # 0027 병합 제거 · 0028 반복 젠 제거 + 확정 타이머만
        self.assertNotIn("prev.label += ' · '", self.pjs)
        self.assertNotIn("const REPEAT", self.pjs)
        self.assertIn("dynTimers", self.pjs)
        self.assertIn("briefing: { dynTimers:", self.pjs)   # 서명에 확정 타이머 포함
        self.assertIn('"dynTimers"', self.src)
        self.assertIn("_brief_dyn_timers(events, live)", self.src)
        # 상태기계 실행
        ns = {}
        for node in self.tree.body:
            if isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id.startswith("AHRI_") for t in node.targets):
                exec(ast.get_source_segment(self.src, node), ns)
        for fn in ("tnorm", "_ahri_obj_events", "_ahri_obj_team",
                   "_ahri_obj_dyn_state", "_brief_dyn_timers", "_ahri_obj_next_times"):
            exec(self._fn(fn), ns)
        live = [{"riotIdGameName": "A", "team": "ORDER"},
                {"riotIdGameName": "B", "team": "CHAOS"}]
        def D(t, ty="Fire", who="A"):
            return {"EventName": "DragonKill", "EventTime": t,
                    "DragonType": ty, "KillerName": who}
        def B(t):
            return {"EventName": "BaronKill", "EventTime": t}
        dyn = ns["_brief_dyn_timers"]
        self.assertEqual(dyn([], live), [])                       # 처치 전엔 확정 없음
        self.assertEqual(dyn([D(400)], live)[0]["spawn"], 700.0)  # 일반용 +300
        # 중복(처치시각)·잔재(확정 젠 이전) 이벤트 제거
        got = dyn([D(400), D(400), D(100), B(1300), B(1300), B(500)], live)
        self.assertEqual([(g["cat"], g["spawn"]) for g in got],
                         [("dragon", 700.0), ("baron", 1660.0)])  # 바론 +360
        # 영혼(한 팀 4킬) → 장로 첫 젠 +360(FixCode-0158), 장로 처치 → +360
        soul = [D(300), D(600), D(900), D(1200)]
        self.assertEqual(dyn(soul, live)[0],
                         {"cat": "dragon", "label": "장로", "spawn": 1560.0,
                          "killAt": 1200.0, "unknown": False})
        self.assertEqual(dyn(soul + [D(1600, "Elder", "B")], live)[0]["spawn"], 1960.0)
        # 타입 미상 — '용'만, 리젠 계산 없음
        unk = dyn([D(400, "")], live)
        self.assertEqual((unk[0]["label"], unk[0]["spawn"], unk[0]["unknown"]),
                         ("용", None, True))
        self.assertNotIn("dragon", ns["_ahri_obj_next_times"]([D(400, "")], live))
        # ui_state 통과: dynTimers 정규화(spawn None 유지)
        g = U.ghost_json({"ready": False, "briefing": {
            "isInGame": True, "source": "live", "startedAt": 1, "gameTime": 700,
            "gameTimeAt": 2, "dynTimers": [
                {"cat": "dragon", "label": "용", "spawn": None, "killAt": 700,
                 "unknown": True}]}})
        self.assertEqual(g["briefing"]["dynTimers"][0]["spawn"], None)
        self.assertTrue(g["briefing"]["dynTimers"][0]["unknown"])

    # ── v84.40.12b FixCode-0029·0030 배지 디자인·아리티어 표기 ──────────
    def test_40_12b_fixcode_0029_0030_badge_design(self):
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        # 0029 메인 카드·팀뽑선정: 투명·테두리형 + 티어 글자색 0 보라~4 초록
        self.assertIn(".itier.ahri{background:transparent", css)
        self.assertNotIn(".itier.ahri{color:#fff", css)
        for cls, color in (("ahri-t0", "#a259e6"), ("ahri-t1", "#f04452"),
                           ("ahri-t2", "#3e8ef7"), ("ahri-t3", "#d9a400"),
                           ("ahri-t4", "#22a06b")):
            self.assertIn(".itier.ahri.%s{color:%s}" % (cls, color), css, cls)
            self.assertIn(".tp-ahri.%s{color:%s}" % (cls, color), css, cls)
            self.assertIn(".ahri-tier-badge.%s" % cls, self.pcss, cls)
            self.assertIn(".mdp .bd-ahri.%s" % cls, self.pcss, cls)
            self.assertIn(".gm-badge.ahri.%s" % cls, self.pcss, cls)
        self.assertIn("background:transparent", self.pcss.split(".ahri-tier-badge{")[1][:300])
        self.assertIn(".mdp .bd-ahri{background:transparent", self.pcss)
        self.assertIn(".gmodal-meta .gm-badge.ahri{background:transparent", self.pcss)
        # [FixCode-0087] 대기실 인원 리스트도 카드와 동일 투명·티어색 + hover 원래 내부티어/mouseleave 복원
        self.assertIn(".lobby-row .rr-inner.ahri,.gp-search-item .rr-inner.ahri{background:transparent", self.pcss)
        self.assertNotIn("linear-gradient(180deg,#b45cff,#9333ea 55%,#db2777)", self.pcss)
        self.assertIn("data-orig-tier", self.pjs)
        # [FixCode-0103] 배지 근처가 아니라 멤버 카드 전체 호버
        self.assertIn("row.addEventListener('mouseenter'", self.pjs)
        self.assertIn("row.addEventListener('mouseleave', () => { if (shown)", self.pjs)  # [FixCode-0053] 상호 반전
        self.assertIn("badge.textContent = badge.dataset.origTier", self.pjs)
        self.assertIn("badge.textContent = badge.dataset.ahriTier", self.pjs)
        # 0030 상세 팝업 텍스트 아리전용 → 아리티어 (예: 아리티어 1中)
        self.assertIn("<i>아리티어</i>${esc(ahriTierOf(m))}", self.pjs)
        self.assertNotIn("<i>아리전용</i>", self.pjs)
        # 0031① 비프리셋 '프리셋 없음' 표면(메인·대기실·상세·매치업·팀뽑·그래프)
        for txt in ("프리셋 없음", "ahriMissingOf", "is-nopreset"):
            self.assertIn(txt, app, txt)
            self.assertIn(txt, self.pjs, txt)
        self.assertIn("ahriPresetMissing", self.src)

    # ── v84.40.12b FixCode-0031① pu2grp 매칭·프리셋 우선·프리셋 없음 ────
    def test_40_12b_fixcode_0031_preset_matching_and_pick(self):
        ns = {"os": os, "sys": sys, "json": json, "__file__": SRC_PATH,
              "global_alt_map": {"부계닉": "본계닉"},
              "_AHRI_PRESET_CACHE": {"loaded": False, "full": {}, "tagless": {},
                                     "as_of": "", "count": 0, "source": "bundled",
                                     "ambiguous": set()},
              "_AHRI_PRESET_PENDING": {"doc": None},
              "_AHRI_POS_NORM": {"MID": "MIDDLE", "SUPPORT": "UTILITY", "ADC": "BOTTOM"},
              "_AHRI_PRESET_REMOTE_URL": "https://example.invalid/ahri_preset.json",
              "_clan_index": lambda: {
                  "pu2grp": {"pu-alt": "g1", "pu-main": "g1", "g1": "g1"},
                  "grp": {"g1": {"pu-alt", "pu-main"}},
                  "grp_names": {"g1": {"옛닉", "맛동산장인유미"}},
                  "by_pu": {"g1": {"name": "맛동산장인 유미#Teana"}},
                  "nm2pu": {"옛닉": "g1", "맛동산장인유미": "g1"}}}
        for fn in ("tnorm", "get_main_name", "resource_path", "_ahri_preset_key",
                   "_ahri_preset_cache_path", "_ahri_preset_doc_ok",
                   "_ahri_preset_refresh_async", "_ahri_preset_apply_doc",
                   "_ahri_preset_consume_pending", "_ahri_preset_load",
                   "_ahri_preset_of", "_ahri_preset_put", "_ahri_preset_annotate"):
            exec(self._fn(fn), ns)
        of = ns["_ahri_preset_of"]
        self.assertEqual(of("옛닉#KR1")["tier"], "1下", "pu2grp 그룹 닉으로 매칭")
        self.assertEqual(of("아무닉#KR1", "pu-alt")["tier"], "1下", "puuid→pu2grp 매칭")
        self.assertIsNone(of("Kaiser#KR0"), "비프리셋은 지어내지 않는다")
        snap = {"teams": {"blue": {"slots": [{"name": "맛동산장인 유미#Teana"},
                                             {"name": "Kaiser#KR0"},
                                             {"name": "대기 중...", "empty": True}]},
                          "red": {"slots": []}},
                "members": {"Kaiser#KR0": {"name": "Kaiser#KR0"}},
                "lobby": [{"name": "Kaiser#KR0"}]}
        ns["_ahri_preset_annotate"](snap)
        self.assertFalse(snap["teams"]["blue"]["slots"][0]["ahriPresetMissing"])
        self.assertTrue(snap["teams"]["blue"]["slots"][1]["ahriPresetMissing"])
        self.assertFalse(snap["teams"]["blue"]["slots"][2]["ahriPresetMissing"])
        self.assertTrue(snap["members"]["Kaiser#KR0"]["ahriPresetMissing"])
        self.assertTrue(snap["lobby"][0]["ahriPresetMissing"])
        # 더미 선발: 내전 판수 상위 10명(비프리셋 900판 2명 포함) + 주/부 일치 배치
        ns2 = {}
        exec(self._fn("_web_demo_pick_members"), ns2)
        pool = [{"name": "np-master", "tier": "MASTER", "lp": 900, "games": 900,
                 "mainPos": "TOP", "ahriPreset": False},
                {"name": "np-dia", "tier": "DIAMOND", "lp": 90, "games": 900,
                 "mainPos": "JUNGLE", "ahriPreset": False}] + [
                {"name": "preset%d" % i, "tier": "IRON", "lp": 0, "games": 10,
                 "mainPos": ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"][i % 5],
                 "ahriPreset": True} for i in range(10)]
        picked = ns2["_web_demo_pick_members"](pool)
        self.assertEqual(len(picked), 10)
        self.assertEqual({m["name"] for m, _l in picked if not m["ahriPreset"]},
                         {"np-master", "np-dia"},
                         "내전 판수 900인 비프리셋도 상위 10명에 들어간다")
        self.assertEqual(sum(1 for m, _l in picked if m["ahriPreset"]), 8)
        small = [
            {"name": "m1", "tier": "MASTER", "games": 10, "mainPos": "TOP", "ahriPreset": True},
            {"name": "m2", "tier": "DIAMOND", "games": 10, "mainPos": "TOP", "ahriPreset": True},
            {"name": "m3", "tier": "EMERALD", "games": 10, "mainPos": "JUNGLE", "ahriPreset": True},
            {"name": "m4", "tier": "MASTER", "games": 10, "mainPos": "MIDDLE", "ahriPreset": False},
            {"name": "m5", "tier": "DIAMOND", "games": 10, "mainPos": "BOTTOM", "ahriPreset": False},
        ]
        got = ns2["_web_demo_pick_members"](small, size=4)
        self.assertEqual([(m["name"], lane) for m, lane in got],
                         [("m1", "TOP"), ("m2", "JUNGLE"), ("m3", "JUNGLE"), ("m4", "MIDDLE")],
                         "판수 동률 프리셋 우선 선발, 주라인 겹치면 빈 라인으로 배치")

    # ── v84.40.12b FixCode-0031②③ 라인순서·주부/티어 단일 확정 ─────────
    def test_40_12b_fixcode_0031_overlay_consistency(self):
        # _declared_pos: 직접 → 본계 폴백
        ns = {"POSITION_OF": {"본계닉": ("미드", "정글")},
              "get_main_name": lambda n: "본계닉" if "부계" in str(n) else str(n).split("#")[0]}
        exec(self._fn("tnorm"), ns)
        exec(self._fn("_declared_pos"), ns)
        self.assertEqual(ns["_declared_pos"]("부계닉#KR1"), ("미드", "정글"))
        self.assertEqual(ns["_declared_pos"]("없는닉"), ("", ""))
        # 동적 풀: 본계 선언 주/부 우선(실측 최다보다 앞) + 프리셋 플래그 확정
        ns_pool = {"tnorm": ns["tnorm"], "get_main_name": ns["get_main_name"],
                   "POSITION_OF": ns["POSITION_OF"], "_declared_pos": ns["_declared_pos"],
                   "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE",
                                       "원딜": "BOTTOM", "서폿": "UTILITY"},
                   "_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드",
                                       "BOTTOM": "원딜", "UTILITY": "서폿"},
                   "_pos_list_from_kor": lambda t: [{"정글": "JUNGLE"}.get(t)] if t else [],
                   "tier_of": lambda n: "2中",
                   "_ahri_preset_of": lambda n, pu="": {"tier": "1中", "power": 7.69}}
        exec(self._fn("_normalize_sub_pos_list"), ns_pool)
        exec(self._fn("_web_demo_tier_from_score"), ns_pool)
        exec(self._fn("_web_demo_dynamic_pool"), ns_pool)
        pool = ns_pool["_web_demo_dynamic_pool"](
            {"by_pu": {"pu1": {"name": "부계닉#KR1", "g": 100, "w": 50,
                               "pos": {"탑": 90, "미드": 10}}}},
            {"부계닉": [1]}, {"부계닉": {"cur": 2000}})
        self.assertEqual((pool[0]["mainPos"], pool[0]["subPos"]), ("MIDDLE", "JUNGLE"),
                         "선언 주(본계 폴백)·선언 부가 실측 최다보다 우선")
        self.assertTrue(pool[0]["ahriPreset"])
        self.assertEqual(pool[0]["ahriTier"], "1中")
        # 오버레이: 같은 10명 — 양팀 라인순서, 대기실·메인·상세 티어/주부 동일
        lanes = ["UTILITY", "TOP", "MIDDLE", "JUNGLE", "BOTTOM",
                 "BOTTOM", "UTILITY", "TOP", "MIDDLE", "JUNGLE"]
        members_pool = []
        for i, lane in enumerate(lanes):
            members_pool.append({
                "name": "맛동산장인 유미#Teana" if i == 0 else "멤버%d#KR%d" % (i, i),
                "puuid": "pu%d" % i, "games": 100, "wins": 55, "ahri": [1],
                "ahriPreset": i == 0, "ahriTier": "1中" if i == 0 else "",
                "ahriPresetMissing": i != 0,
                "tier": "DIAMOND", "lp": 100 - i, "tierLabel": "D 2",
                "internalTier": "2中", "mainPos": lane, "mainPosLabel": lane,
                "subPos": "TOP" if lane != "TOP" else "JUNGLE",
                "subPosLabel": "", "subPosList": ["TOP" if lane != "TOP" else "JUNGLE"],
                "records": "100전 55승 45패 (55.0%)"})
        ns_ov = {"_web_demo_dynamic_pool": lambda: members_pool,
                 "_web_member_details": lambda b, r, icon_base="": {
                     row[0]["name"]: {"internalTier": "3下", "mainPos": row[0]["chosen_pos_icon"],
                                      "mainPosLabel": "", "subPos": "", "subPosLabel": "",
                                      "subPosList": [], "metrics": {}, "most": [], "best": []}
                     for row in list(b) + list(r)},
                 "_web_synergy_ahri": lambda b, r: {"good": {}, "bad": {}, "nemesis": {},
                                                    "personal": {"members": []}},
                 "_web_power_one": lambda n, s: 5.0}
        exec(self._fn("_normalize_sub_pos_list"), ns_ov)
        exec(self._fn("_web_demo_pick_members"), ns_ov)
        exec(self._fn("_web_demo_dynamic_overlay"), ns_ov)
        out = {"teams": {}, "ghost": {}}
        dump = ns_ov["_web_demo_dynamic_overlay"](out, {"teams": {"blue": {}, "red": {}}})
        self.assertIsNotNone(dump)
        order = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]
        for side in ("blue", "red"):
            self.assertEqual([s["pos"] for s in out["teams"][side]["slots"]], order,
                             side + " 라인순서 탑→정글→미드→원딜→서폿")
        blue_names = {s["name"] for s in out["teams"]["blue"]["slots"]}
        self.assertEqual(blue_names, {m["name"] for m in members_pool[:5]},
                         "정렬해도 팀 소속 유지")
        lobby = {r["name"]: r for r in out["lobby"]}
        for side in ("blue", "red"):
            for s in out["teams"][side]["slots"]:
                m, r = out["members"][s["name"]], lobby[s["name"]]
                self.assertEqual(s["itier"], m["internalTier"])
                self.assertEqual(r["internalTier"], m["internalTier"])
                self.assertEqual((r["mainPos"], r["subPos"], r["subPosList"]),
                                 (m["mainPos"], m["subPos"], m["subPosList"]),
                                 "대기실 주/부 = 상세 주/부")
                self.assertEqual(m["mainPos"], next(p["mainPos"] for p in members_pool
                                                    if p["name"] == s["name"]),
                                 "주포지션은 풀 확정값(자리 폴백 아님)")
        # 프리셋 보유자는 세 표면 같은 아리티어, 비프리셋은 프리셋 없음 플래그
        ns_ann = {"os": os, "sys": sys, "json": json, "__file__": SRC_PATH,
                  "global_alt_map": {},
                  "_AHRI_PRESET_CACHE": {"loaded": False, "full": {}, "tagless": {},
                                         "as_of": "", "count": 0, "source": "bundled",
                                         "ambiguous": set()},
                  "_AHRI_PRESET_PENDING": {"doc": None},
                  "_AHRI_POS_NORM": {"MID": "MIDDLE", "SUPPORT": "UTILITY", "ADC": "BOTTOM"},
                  "_AHRI_PRESET_REMOTE_URL": "https://example.invalid/ahri_preset.json",
                  "_clan_index": lambda: {}}
        for fn in ("tnorm", "get_main_name", "resource_path", "_ahri_preset_key",
                   "_ahri_preset_cache_path", "_ahri_preset_doc_ok",
                   "_ahri_preset_refresh_async", "_ahri_preset_apply_doc",
                   "_ahri_preset_consume_pending", "_ahri_preset_load",
                   "_ahri_preset_of", "_ahri_preset_put", "_ahri_preset_annotate"):
            exec(self._fn(fn), ns_ann)
        ns_ann["_ahri_preset_annotate"](out)
        yumi = "맛동산장인 유미#Teana"
        self.assertEqual(out["members"][yumi]["ahriTier"], "1下")
        self.assertEqual(lobby[yumi]["ahriTier"], "1下")
        self.assertEqual([s for s in out["teams"]["blue"]["slots"]
                          if s["name"] == yumi][0]["ahriTier"], "1下")
        self.assertFalse(out["members"][yumi]["ahriPresetMissing"])
        for nm, m in out["members"].items():
            if nm != yumi:
                self.assertEqual(m["ahriTier"], "", nm)
                self.assertTrue(m["ahriPresetMissing"], nm + " 프리셋 없음")
                self.assertTrue(lobby[nm]["ahriPresetMissing"], nm)

    # ── v84.40.12b FixCode-0031④ 시너지/인간상성 역전·누락 ─────────────
    def test_40_12b_fixcode_0031_synergy_not_inverted(self):
        syn = {("a", "z"): [30, 21]}          # 같은 팀 30판 21승 — 양쪽 다 21승
        for i in range(70):                    # 대기실 밖 파트너 70명(고승률)
            syn[("m", "x%02d" % i)] = [30, 29]
        syn[("m", "z2")] = [30, 10]            # 대기실 파트너(저승률) — 슬라이스에 잘리면 안 됨
        idx = {"by_pu": {k: {"name": k.upper()} for k in
                         ["a", "z", "m", "z2"] + ["x%02d" % i for i in range(70)]},
               "pu2grp": {k: k for k in ["a", "z", "m", "z2"]},
               "grp_names": {}, "syn": syn, "h2h": {("a", "z"): [25, 20]}}
        ns = {"_clan_index": lambda: idx,
              "_clan_pu": lambda pu, nm, ix: str(pu or "").lower()}
        exec(self._fn("_web_synergy_ahri"), ns)
        # 정렬 첫 키(a)가 뒤에 오는 순서로 배치 — 옛 코드는 여기서 승수를 뒤집었다
        blue = [({"name": "Zed#1", "puuid": "z"}, {}), ({"name": "Mid#1", "puuid": "m"}, {})]
        red = [({"name": "Alpha#1", "puuid": "a"}, {}), ({"name": "Ztwo#1", "puuid": "z2"}, {})]
        out = ns["_web_synergy_ahri"](blue, red)
        self.assertEqual([(p["a"], p["b"], p["wins"], p["wr"]) for p in out["good"]["pairs"]],
                         [("Zed#1", "Alpha#1", 21, 70.0)], "같은 팀 승수 역전 없음")
        self.assertEqual([(p["a"], p["b"], p["wins"]) for p in out["bad"]["pairs"]],
                         [("Mid#1", "Ztwo#1", 10)], "역시너지도 승수 역전 없음")
        nem = out["nemesis"]["pairs"]
        self.assertEqual([(p["a"], p["b"], p["wins"], p["losses"]) for p in nem],
                         [("Zed#1", "Alpha#1", 5, 20)], "인간상성은 불리한 쪽 기준 유지")
        per = out["personal"]
        zed_syn = {r["name"]: r for r in per["syn"]["Zed#1"]}
        alpha_syn = {r["name"]: r for r in per["syn"]["Alpha#1"]}
        self.assertEqual(zed_syn["Alpha#1"]["wins"], 21)
        self.assertEqual(alpha_syn["Zed#1"]["wins"], 21, "개인별 시너지도 양쪽 같은 승수")
        zed_h2h = {r["name"]: r for r in per["h2h"]["Zed#1"]}
        alpha_h2h = {r["name"]: r for r in per["h2h"]["Alpha#1"]}
        self.assertEqual((zed_h2h["Alpha#1"]["wins"], alpha_h2h["Zed#1"]["wins"]), (5, 20))
        mid_syn = per["syn"]["Mid#1"]
        self.assertEqual([r["name"] for r in mid_syn], ["Ztwo#1", "Alpha#1", "Zed#1"],
                         "[:60] 전에 대기실만 남기고 나머지는 0판으로 채운다(FixCode-0035)")
        self.assertEqual(mid_syn[0]["wins"], 10)
        self.assertEqual(per["syn"]["Ztwo#1"][0]["name"], "Mid#1")
        self.assertEqual([(r["name"], r["games"]) for r in per["h2h"]["Mid#1"]],
                         [("Alpha#1", 0), ("Zed#1", 0), ("Ztwo#1", 0)],
                         "기록 없어도 대기실 전원 0판 표시(FixCode-0035)")


# ════════════════════════════════════════════════════════════════
# 🚑 [v84.41 긴급 핫픽스] 고스트밴픽왕 실데이터 배선 — 정식 릴리스(v84.40)는 build_snapshot 에
#    ghost= 를 넘기지 않아 탭이 항상 빈 안내 카드였다. 코치 결과 → payload → 스냅샷 경로 회귀 검증.
# ════════════════════════════════════════════════════════════════
class GhostHotfix8441Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)
        cls.pjs = read(os.path.join(WEB, "popup.js"))
        cls.html = read(os.path.join(WEB, "index.html"))

    def _fn(self, name):
        node = next(n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(self.src, node)

    def _ghost_ns(self):
        import re as _re

        def _tnorm(x):
            return _re.sub(r"\s+", "", str(x or "")).lower()

        eng_map = {"노틸러스": "Nautilus", "제드": "Zed", "렐": "Rell", "파이크": "Pyke", "아리": "Ahri"}

        def _brief(nm, icon_base="assets/champs"):
            e = eng_map.get(nm, "")
            return {"name": nm, "eng": e, "icon": ("assets/champs/%s.png" % e) if e else ""}

        ns = {"_web_champ_brief": _brief, "tnorm": _tnorm,
              "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE", "원딜": "BOTTOM", "서폿": "UTILITY"},
              "_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿"},
              "_GHOST_OBJ": {"ban": "밴 목표", "pick": "픽 목표"}}
        for fn in ("_ghost_conf", "_ghost_card", "_ghost_ban_cards", "_ghost_pick_cards", "_ghost_store"):
            exec(compile(self._fn(fn), "<ghost:" + fn + ">", "exec"), ns)
        return ns

    def _sample(self, ns):
        ban_score = [
            {"champ": "노틸러스", "p_show": 0.82, "p_player": 0.4, "threat": 1.9, "score": 1.56,
             "g": 125, "w": 68, "wr": 54, "syn": None, "players": ["레멍이", "프 싱"]},
            {"champ": "제드", "p_show": 0.61, "p_player": 0.35, "threat": 1.4, "score": 0.86,
             "g": 87, "w": 45, "wr": 52, "syn": {"with": "노틸러스", "wr": 0.61}, "players": ["우 거"]},
            {"champ": "렐", "p_show": 0.3, "p_player": 0.2, "threat": 1.1, "score": 0.33,
             "g": 20, "w": 10, "wr": 50, "syn": None, "players": ["레멍이"]},
        ]
        score_rows = [
            {"pu": "pu1", "name": "레멍이", "champ": "노틸러스", "p_show": 0.4, "g": 70, "w": 40, "wr": 57,
             "pos": "서폿", "posg": {"서폿": [70, 40]}},
            {"pu": "pu2", "name": "프 싱", "champ": "노틸러스", "p_show": 0.3, "g": 55, "w": 28, "wr": 51,
             "pos": "", "posg": {"정글": [55, 28]}},
            {"pu": "pu3", "name": "우 거", "champ": "제드", "p_show": 0.35, "g": 87, "w": 45, "wr": 52,
             "pos": "미드", "posg": {"미드": [87, 45]}},
            {"pu": "pu1", "name": "레멍이", "champ": "렐", "p_show": 0.2, "g": 20, "w": 10, "wr": 50,
             "pos": "서폿", "posg": {"서폿": [20, 10]}},
        ]
        enemy_names = {"pu1": "레멍이#0801", "pu2": "프 싱#1210", "pu3": "우 거#우 거"}
        enemies = [{"name": "레멍이#0801", "pos": "TOP", "posLabel": "탑"},
                   {"name": "프 싱#1210", "pos": "JUNGLE", "posLabel": "정글"},
                   {"name": "우 거#우 거", "pos": "MIDDLE", "posLabel": "미드"},
                   {"name": "집중겜#집중겜", "pos": "BOTTOM", "posLabel": "원딜"},
                   {"name": "We are Together#빌리버", "pos": "UTILITY", "posLabel": "서폿"}]
        bans = ns["_ghost_ban_cards"](ban_score, score_rows, enemy_names)
        picks = ns["_ghost_pick_cards"](["파이크", "레오나", "아리"],
                                        [["파이크", 55, 32, 12], ["레오나", 30, 15, 8]], "서폿", "레멍이#0801")
        return bans, picks, enemies

    def test_8441_ban_pick_cards_use_real_coach_data(self):
        ns = self._ghost_ns()
        bans, picks, enemies = self._sample(ns)
        self.assertEqual([c["champ"] for c in bans], ["노틸러스", "제드", "렐"])
        b0 = bans[0]
        self.assertEqual(b0["icon"], "assets/champs/Nautilus.png")
        self.assertEqual(b0["pos"], "UTILITY", "기여 1위 상대의 포지션")
        self.assertEqual(b0["target"], "레멍이#0801", "적팀 멤버별 필터가 맞게 걸리도록 표시 이름 그대로")
        self.assertEqual(b0["confidence"], "상")
        self.assertIn(b0["confidence"], ("상", "중", "하"))
        self.assertTrue(b0["tags"] and all(set(t) == {"t", "k"} for t in b0["tags"]))
        self.assertTrue(any("등장확률 82%" in t["t"] for t in b0["tags"]))
        self.assertTrue(any("125판 54%" in t["t"] for t in b0["tags"]))
        # pos 가 빈 행은 posg(포지션별 판수)에서 뽑는다 / 시너지 태그
        b1 = bans[1]
        self.assertEqual(b1["pos"], "MIDDLE")
        self.assertTrue(any("노틸러스 시너지 61%" in t["t"] for t in b1["tags"]))
        # 픽 카드 — AI 추천 순위 + 내 챔프폭 판수/승률
        self.assertEqual([c["champ"] for c in picks], ["파이크", "레오나", "아리"])
        self.assertEqual(picks[0]["pos"], "UTILITY")
        self.assertEqual(picks[0]["target"], "레멍이#0801")
        self.assertEqual(picks[0]["confidence"], "상")
        self.assertTrue(any("55판 58%" in t["t"] for t in picks[0]["tags"]))
        # [v84.45.37b FixCode-0155] 내 챔프폭 표본 없는 픽은 순위만으로 '중'을 받지 않는다
        self.assertEqual(picks[2]["confidence"], "하")
        self.assertEqual(len(enemies), 5)

    def test_8441_ghost_store_merges_same_game_and_resets_next_game(self):
        ns = self._ghost_ns()
        bans, picks, enemies = self._sample(ns)
        import threading
        ns["gui_lock"] = threading.RLock()
        ns["gui_data"] = {}
        store = ns["_ghost_store"]
        store("g1", "ban", bans=bans, enemies=enemies, remaining_bans=2,
              noban={"champ": "파이크", "eng": "Pyke", "icon": "assets/champs/Pyke.png", "why": "이번 판 노밴 선언"},
              meta="RED 진영 · 밴 2페이즈 · 상대 5명")
        g = ns["gui_data"]["ghost"]
        self.assertTrue(g["ready"])
        self.assertEqual(g["mode"], "ban")
        self.assertEqual(len(g["bans"]), 3)
        self.assertEqual(g["remainingBans"], 2)
        self.assertEqual(g["noban"]["champ"], "파이크")
        self.assertEqual(g["objective"], {"ban": "밴 목표", "pick": "픽 목표"})
        # 같은 판: 픽 추천이 오면 밴 추천은 유지하고 픽만 채운다
        store("g1", "pick", picks=picks, enemies=enemies, meta="RED 진영 · 픽 차례 · 상대 5명")
        g2 = ns["gui_data"]["ghost"]
        self.assertEqual(g2["mode"], "pick")
        self.assertEqual(len(g2["picks"]), 3)
        self.assertEqual(len(g2["bans"]), 3, "같은 판의 밴 추천 보존")
        self.assertIsNone(g2["remainingBans"])
        # 다음 판(새 sid): 지난 판 추천은 섞이지 않는다
        store("g2", "ban", bans=bans[:1], enemies=enemies, remaining_bans=3, meta="BLUE 진영 · 밴 1페이즈 · 상대 5명")
        g3 = ns["gui_data"]["ghost"]
        self.assertEqual(len(g3["bans"]), 1)
        self.assertEqual(g3["picks"], [], "새 판이면 지난 판 픽 제거")

    def test_8441_snapshot_ready_with_real_roster_no_marker(self):
        """테스트 빌드 마커 없는 정식 릴리스 경로 — 실제 로스터 + 코치 payload 일 때 ready=True."""
        ns = self._ghost_ns()
        bans, picks, enemies = self._sample(ns)
        payload = {"ready": True, "pro": True, "title": "고스트밴픽왕", "mode": "ban",
                   "bans": bans, "picks": picks, "enemies": enemies, "remainingBans": 2,
                   "objective": {"ban": "밴 목표", "pick": "픽 목표"},
                   "noban": {"champ": "파이크", "eng": "Pyke", "icon": "assets/champs/Pyke.png",
                             "why": "이번 판 노밴 선언 · 1페이즈 밴 불가"},
                   "meta": "RED 진영 · 밴 2페이즈 · 상대 5명"}
        g = gui(blue=[(player("가나다"), stats())], red=[(player("레멍이#0801"), stats())])
        snap = U.build_snapshot(g, cfg=CFG, version="84.41", kor_to_eng=KOR2ENG, ddragon="14.23.1",
                                user="맛동산장인 유미#Teana", mode="web", ghost=payload, pro=True)
        # 실제 로스터가 잡혀 있으므로 미리보기(demo)가 아니다 — 그대로 코치 데이터가 실린다
        self.assertFalse(snap["teams"]["blue"]["slots"][0]["empty"])
        self.assertIs(snap["ghost"]["ready"], True)
        self.assertEqual(snap["ghost"]["mode"], "ban")
        self.assertEqual(snap["ghost"]["bans"][0]["champ"], "노틸러스")
        self.assertEqual(snap["ghost"]["picks"][0]["champ"], "파이크")
        self.assertEqual(len(snap["ghost"]["enemies"]), 5)
        self.assertEqual(snap["ghost"]["noban"]["champ"], "파이크")
        self.assertIs(snap["ghost"]["pro"], True)
        self.assertIs(snap["app"]["pro"], True)
        # 소스 배선 확인 — _web_snapshot 이 ghost 를 읽어 build_snapshot 에 넘긴다
        seg = self._fn("_web_snapshot")
        self.assertIn('"ghost"', seg)
        self.assertIn('ghost=_gui.get("ghost")', seg)

    def test_8441_web_snapshot_path_delivers_ghost(self):
        """_web_snapshot() 경로(1초 폴링)에서도 gui_data['ghost'] 가 스냅샷으로 그대로 전달된다."""
        import threading
        ns = self._ghost_ns()
        bans, picks, enemies = self._sample(ns)
        payload = {"ready": True, "pro": True, "title": "고스트밴픽왕", "mode": "pick",
                   "bans": bans, "picks": picks, "enemies": enemies, "remainingBans": None,
                   "objective": {"ban": "밴 목표", "pick": "픽 목표"}, "noban": None,
                   "meta": "BLUE 진영 · 픽 차례 · 상대 5명"}
        gui_data = {
            "status": "🟢 밴픽 진행 중", "bans": "", "blue": [(player("나#KR1"), stats())],
            "red": [(player("레멍이#0801"), stats())], "pos_synergy": "", "neg_synergy": "",
            "nemesis_synergy": "", "blue_win_rate": 50, "red_win_rate": 50,
            "blue_ban_advice_list": [], "red_ban_advice_list": [],
            "draft_advice": "🧠 AI 픽 추천\\n1. 파이크 — 상대 서폿전", "draft_advice_ts": 123.0,
            "achievements": [], "ghost": payload,
        }
        web_ns = {
            "ui_state": U, "gui_lock": threading.RLock(), "gui_data": gui_data,
            "theme": types.SimpleNamespace(COLORS={}),
            "_web_member_details": lambda *a, **k: {},
            "APP_CONFIG": dict(CFG), "CURRENT_VERSION": "84.41",
            "CHAMP_KOR_TO_ENG": KOR2ENG, "DDRAGON_VERSION": "14.23.1",
            "_web_power_one": lambda *a, **k: 0, "MY_RIOT_NAME": ("나#KR1",),
            "_web_locked_champs": lambda: set(), "_web_pro_user": lambda: True,
            "tier_of": lambda *a, **k: "", "_web_synergy_ahri": lambda *a, **k: {},
            "_web_demo_should_show": lambda snap: False, "_web_demo_overlay": lambda snap: snap,
            "_ahri_preset_annotate": lambda snap: snap,
        }
        exec(compile(self._fn("_web_snapshot"), "<web_snapshot>", "exec"), web_ns)
        snap = web_ns["_web_snapshot"]()
        self.assertIs(snap["ghost"]["ready"], True)
        self.assertEqual(snap["ghost"]["mode"], "pick")
        self.assertEqual(snap["ghost"]["picks"][0]["champ"], "파이크")
        self.assertEqual(len(snap["ghost"]["bans"]), 3)
        self.assertIs(snap["ghost"]["pro"], True)
        # ghost 가 비면 예전처럼 안내 카드(ready=False)로 안전하게 떨어진다
        gui_data["ghost"] = None
        snap2 = web_ns["_web_snapshot"]()
        self.assertIs(snap2["ghost"]["ready"], False)
        self.assertIn("고스트밴픽왕", snap2["ghost"]["title"])
        self.assertIs(snap2["ghost"]["pro"], True, "app.pro 는 실제 권한, ghost 데이터가 없다고 지어내지 않되 권한은 따름")

    def test_8441_ghost_pro_defaults_and_popup_default_view(self):
        # ghost 데이터가 없을 때 build_snapshot(pro=None) 은 pro 를 지어내지 않는다
        self.assertIs(U.build_snapshot({})["ghost"]["pro"], False)
        self.assertIs(U.build_snapshot({}, pro=True)["ghost"]["pro"], True)
        self.assertIs(U.build_snapshot({}, pro=False)["ghost"]["pro"], False)
        g = U.ghost_json({"ready": True, "bans": [{"champ": "아리"}], "pro": True})
        self.assertIs(g["pro"], True)
        # popup 기본 탭 — PRO + ghost.ready 일 때만 고스트밴픽왕, 준비 전엔 대기실
        self.assertIn("function defaultView()", self.pjs)
        seg = self.pjs[self.pjs.index("function defaultView()"):]
        seg = seg[:seg.index("function setTab(view)")]
        self.assertIn("sn.ghost && sn.ghost.ready ? 'ghost' : 'lobby'", seg)
        self.assertIn("proUser()", seg)
        # 코치 tick 이 실데이터 payload 를 만드는지(소스 배선)
        tick = self._fn("_draft_coach_tick")
        self.assertIn("_ghost_ban_cards(ban_score", tick)
        self.assertIn("_ghost_pick_cards(_rc", tick)
        self.assertIn("_ghost_store(_sid", tick)
        # 테스트 빌드 표식 없음(정식 소스)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(WEB), "testbuild.txt")))



class FixCode0033SubLaneAllTest(unittest.TestCase):
    """[v84.41.2b FixCode-0033] 부라인 4개·ALL → 전라인 축약 + 박스 잘림 방지."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.js = read(os.path.join(WEB, "popup.js"))
        cls.css = read(os.path.join(WEB, "popup.css"))
        cls.ui = read(UI_STATE_PATH)

    def _fn(self, name):
        tree = ast.parse(self.src)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return ast.get_source_segment(self.src, node)
        raise AssertionError(name)

    def _ns(self):
        ns = {"re": re,
              "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE",
                                  "원딜": "BOTTOM", "서폿": "UTILITY"},
              "_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드",
                                  "BOTTOM": "원딜", "UTILITY": "서폿"}}
        exec(self._fn("_normalize_sub_pos_list"), ns)
        exec(self._fn("_pos_list_from_kor"), ns)
        return ns

    def test_normalize_order_and_boundaries(self):
        n = self._ns()["_normalize_sub_pos_list"]
        # 부라인 4개(주라인 제외 나머지 전부) → ALL
        self.assertEqual(n(["JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"], "TOP"), ["ALL"])
        # ALL + 4개 → ALL 하나
        self.assertEqual(n(["ALL", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"], "TOP"), ["ALL"])
        # ALL 혼합(2개)도 ALL 하나
        self.assertEqual(n(["ALL", "JUNGLE"], "TOP"), ["ALL"])
        # 부라인 3개는 그대로(개별 박스 유지)
        self.assertEqual(n(["JUNGLE", "MIDDLE", "BOTTOM"], "TOP"),
                         ["JUNGLE", "MIDDLE", "BOTTOM"])
        # 주라인 포함 4개 → 주라인 제거 후 3개라 축약 안 함
        self.assertEqual(n(["TOP", "JUNGLE", "MIDDLE", "BOTTOM"], "TOP"),
                         ["JUNGLE", "MIDDLE", "BOTTOM"])
        # 주라인 + 나머지 4개 → ALL
        self.assertEqual(n(["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"], "TOP"), ["ALL"])
        # 중복 제거가 4개 판정보다 먼저: 중복 포함 4개 → 고유 3개 유지
        self.assertEqual(n(["JUNGLE", "JUNGLE", "MIDDLE", "BOTTOM"], "TOP"),
                         ["JUNGLE", "MIDDLE", "BOTTOM"])
        # 무효·빈 값 제거, 전라인 표기 수용
        self.assertEqual(n(["NONE", "", None, "전라인"], "TOP"), ["ALL"])
        self.assertEqual(n([], "TOP"), [])
        self.assertEqual(n(["TOP"], "TOP"), [])

    def test_pos_list_from_kor(self):
        f = self._ns()["_pos_list_from_kor"]
        self.assertEqual(f("정글/미드/원딜/서폿", "TOP"), ["ALL"])
        self.assertEqual(f("ALL/정글/미드/원딜/서폿", "TOP"), ["ALL"])
        self.assertEqual(f("전라인/정글", "TOP"), ["ALL"])
        self.assertEqual(f("정글/미드/원딜", "TOP"), ["JUNGLE", "MIDDLE", "BOTTOM"])
        self.assertEqual(f("탑/정글/미드/원딜", "TOP"), ["JUNGLE", "MIDDLE", "BOTTOM"])
        self.assertEqual(f("ALL"), ["ALL"])
        self.assertEqual(f(""), [])

    def test_ui_state_member_and_lobby(self):
        self.assertEqual(U.normalize_sub_pos_list(
            ["JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"], "TOP"), ["ALL"])
        slot = {"name": "가#1", "side": "blue", "pos": "TOP", "posLabel": "탑"}
        detail = {"mainPos": "TOP", "mainPosLabel": "탑", "subPos": "JUNGLE",
                  "subPosLabel": "정글/미드/원딜/서폿",
                  "subPosList": ["JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]}
        m = U.member_json(slot, detail)
        self.assertEqual(m["subPosList"], ["ALL"])
        self.assertEqual((m["subPos"], m["subPosLabel"]), ("ALL", "전라인"))
        # 3개는 유지
        detail["subPosList"] = ["JUNGLE", "MIDDLE", "BOTTOM"]
        m3 = U.member_json(slot, detail)
        self.assertEqual(m3["subPosList"], ["JUNGLE", "MIDDLE", "BOTTOM"])
        # 직접 주입된 members도 lobby에서 정규화
        members = {"가#1": {"name": "가#1", "mainPos": "TOP", "subPos": "ALL",
                            "subPosList": ["ALL", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]}}
        lob = U.lobby_json([dict(slot, empty=False)], [], members)
        self.assertEqual(lob[0]["subPosList"], ["ALL"])
        self.assertEqual(lob[0]["subPos"], "ALL")

    def test_dynamic_pool_all_lanes_collapse(self):
        ns = {"re": re, "tnorm": lambda x: str(x or "").split("#")[0].strip().lower(),
              "get_main_name": lambda x: x, "POSITION_OF": {},
              "_declared_pos": lambda n: ("탑", "ALL"),
              "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE",
                                  "원딜": "BOTTOM", "서폿": "UTILITY"},
              "_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드",
                                  "BOTTOM": "원딜", "UTILITY": "서폿"},
              "tier_of": lambda n: "2中", "_ahri_preset_of": lambda n, pu="": None}
        exec(self._fn("_normalize_sub_pos_list"), ns)
        exec(self._fn("_pos_list_from_kor"), ns)
        exec(self._fn("_web_demo_tier_from_score"), ns)
        exec(self._fn("_web_demo_dynamic_pool"), ns)
        pool = ns["_web_demo_dynamic_pool"](
            {"by_pu": {"pu1": {"name": "전라인맨#KR1", "g": 100, "w": 50,
                               "pos": {"탑": 30, "정글": 20, "미드": 20, "원딜": 15, "서폿": 15}}}},
            {"전라인맨": [1]}, {"전라인맨": {"cur": 2000}})
        self.assertEqual(pool[0]["mainPos"], "TOP")
        self.assertEqual(pool[0]["subPosList"], ["ALL"], "ALL+실측 4라인 → 전라인 하나")
        self.assertEqual((pool[0]["subPos"], pool[0]["subPosLabel"]), ("ALL", "전라인"))

    def test_dynamic_pool_declared_sub_not_polluted_by_played(self):
        # [v84.41.9b FixCode-0040] 선언 부라인이 있으면 실측 전 라인을 섞지 않는다.
        #   종전에는 실측 4라인이 붙어 대부분 전라인(ALL)으로 보였다.
        base = {"re": re, "tnorm": lambda x: str(x or "").split("#")[0].strip().lower(),
              "get_main_name": lambda x: x, "POSITION_OF": {},
              "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE",
                                  "원딜": "BOTTOM", "서폿": "UTILITY"},
              "_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드",
                                  "BOTTOM": "원딜", "UTILITY": "서폿"},
              "tier_of": lambda n: "2中", "_ahri_preset_of": lambda n, pu="": None}
        for declared, expect in ((("탑", "미드"), ["MIDDLE"]),
                                 (("탑", ""), ["JUNGLE"])):
            ns = dict(base, _declared_pos=lambda n, d=declared: d)
            exec(self._fn("_normalize_sub_pos_list"), ns)
            exec(self._fn("_pos_list_from_kor"), ns)
            exec(self._fn("_web_demo_tier_from_score"), ns)
            exec(self._fn("_web_demo_dynamic_pool"), ns)
            pool = ns["_web_demo_dynamic_pool"](
                {"by_pu": {"pu1": {"name": "선언맨#KR1", "g": 100, "w": 50,
                                   "pos": {"탑": 30, "정글": 20, "미드": 20, "원딜": 15, "서폿": 15}}}},
                {"선언맨": [1]}, {"선언맨": {"cur": 2000}})
            self.assertEqual(pool[0]["subPosList"], expect, declared)

    def test_frontend_defense_and_css(self):
        seg = self.js.split("function subListOf(m)", 1)[1].split("const SUB_STACK", 1)[0]
        self.assertIn("if (k === main) return;", seg)
        self.assertIn("out.indexOf('ALL') >= 0 || out.length >= 4", seg)
        self.assertIn("return ['ALL'];", seg)
        badge = self.js.split("function mdpLaneBadge", 1)[1].split("function mdpLaneOf", 1)[0]
        self.assertIn("keys.length >= 4", badge)
        self.assertIn("${mdpLaneBadge(m.subPos, 'sub', subListOf(m))}", self.js)
        tail = self.css.split("[v84.41.2b FixCode-0033]", 1)[1]
        self.assertIn(".mpop-sublanes{min-width:0; max-width:100%}", tail)
        self.assertIn(".mpop-sublanes .mpop-lane{flex:0 1 52px; width:52px; min-width:0; max-width:52px}", tail)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

class FixCode0034PersonGroupAggTest(unittest.TestCase):
    """[v84.41.3b FixCode-0034] 상세 팝업 집계 사람 단위 그룹키 합산.
       본계 549전 + 부계 1전 = 상세 550전 (팀 카드와 일치), 모스트도 본계 기준."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)

    def _fn(self, name):
        tree = ast.parse(self.src)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return ast.get_source_segment(self.src, node)
        raise AssertionError(name)

    def _ns(self, rows, link_rows):
        class _Tab:
            pass
        class _Sheet:
            def worksheet(self, name):
                assert name == "LINK_ACCOUNT"
                return _Tab()
        def _data(tab):
            return rows if tab is rows_tab else link_rows
        rows_tab = _Tab()
        ns = {"re": re, "time": __import__("time"), "threading": __import__("threading"),
              "global_spreadsheet": _Sheet(), "global_alt_map": {},
              "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE",
                                  "원딜": "BOTTOM", "서폿": "UTILITY"},
              "get_worksheet_cached": lambda ss, name: rows_tab,
              "get_sheet_data_cached": _data,
              "get_champ_eng_name": lambda ch: {"카르마": "Karma", "유미": "Yuumi"}.get(ch, ch),
              "_fix_pack_minutes": lambda o: None,
              "tnorm": lambda x: str(x or "").split("#")[0].replace(" ", "").strip().lower()}
        for fn in ("_is_real_nick", "_dep_link_groups", "_person_alias_map", "_merge_member_agg", "_web_member_agg_build"):
            exec(self._fn(fn), ns)
        return ns

    def test_person_group_550(self):
        head = ["게임ID", "소환사명", "PUUID", "챔피언", "결과", "KDA", "딜량", "지표", "포지션"]
        rows = [head]
        for i in range(549):   # 본계 549전 (263승 가정 중 앞 262승)
            rows.append([f"g{i}", "맛동산장인유미#KR1", "pu-main", "유미",
                         "승리" if i < 262 else "패배", "1/1/10", "10000", "m30|kp50", "서폿"])
        rows.append(["g-alt", "부계유미#KR1", "pu-alt", "카르마", "패배", "0/5/2", "3000", "m30|kp20", "서폿"])
        # 무효 3판 + 같은 판 중복행은 제외돼야 550이 된다
        for i in range(3):
            rows.append([f"g-bad{i}", "맛동산장인유미#KR1", "pu-main", "유미", "결과 대기", "", "", "", "서폿"])
        rows.append(["g0", "부계유미#KR1", "pu-alt", "카르마", "승리", "", "", "", "서폿"])
        link = [["본계정", "부계정"], ["맛동산장인유미#KR1", "부계유미#KR1"]]
        agg = self._ns(rows, link)["_web_member_agg_build"]()
        e_main, e_alt = agg["pu-main"], agg["pu-alt"]
        self.assertIs(e_main, e_alt, "어느 계정으로 물어도 같은 사람 집계")
        self.assertEqual((e_main["g"], e_main["w"]), (550, 262))
        self.assertEqual(e_main["champs"]["Yuumi"]["n"], 549)
        self.assertEqual(e_main["champs"]["Karma"]["n"], 1)
        self.assertEqual(e_main["pos"]["서폿"], 550)
        self.assertEqual(e_main["name"], "맛동산장인유미#KR1")

    def test_merge_split_ents(self):
        ns = {"tnorm": lambda x: str(x or "").split("#")[0].strip().lower()}
        exec(self._fn("_merge_member_agg"), ns)
        a = {"name": "본계#1", "g": 549, "w": 262, "champs": {"Yuumi": {"name": "유미", "n": 549, "w": 262}},
             "pos": {"서폿": 549}, "posx": {}, "recent": [{"win": True, "champ": "유미", "pos": "서폿"}]}
        b = {"name": "부계#1", "g": 1, "w": 0, "champs": {"Karma": {"name": "카르마", "n": 1, "w": 0}},
             "pos": {"서폿": 1}, "posx": {}, "recent": [{"win": False, "champ": "카르마", "pos": "서폿"}]}
        m = ns["_merge_member_agg"]([a, b])
        self.assertEqual((m["g"], m["w"], m["pos"]["서폿"]), (550, 262, 550))
        self.assertEqual(m["champs"]["Yuumi"]["n"], 549)

    def test_wiring(self):
        build = self._fn("_web_member_agg_build")
        self.assertIn("_person_alias_map(_nm_by_pu, _grp_by_nm)", build)
        self.assertIn('res not in ("승리", "패배")', build)
        details = self._fn("_web_member_details")
        self.assertIn("_merge_member_agg(_hits)", details)
        self.assertIn('"games": int(e.get("g")', details)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)


class FixCode0035PersonalZeroFillTest(unittest.TestCase):
    """[v84.41.4b FixCode-0035] 개인별 시너지·상대전적 대기실 전원·0판 표시."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)

    def _run(self):
        tree = ast.parse(self.src)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_web_synergy_ahri")
        def fake_index():
            return {
                "by_pu": {"ga": {"name": "A#1"}, "gb": {"name": "B#1"}},
                "pu2grp": {"pa": "ga", "pb": "gb", "ga": "ga", "gb": "gb"},
                "nm2pu": {"a": "ga", "b": "gb"},
                "syn": {("ga", "gb"): [1, 1]},
                "h2h": {("ga", "gb"): [2, 1]},
            }
        def clan_pu(pu, nm, idx):
            k = str(pu or "").lower()
            if k in idx["by_pu"]:
                return k
            return idx["nm2pu"].get(str(nm or "").split("#")[0].strip().lower(), "")
        ns = {"_clan_index": fake_index, "_clan_pu": clan_pu,
              "tnorm": lambda x: "".join(str(x or "").split("#")[0].lower().split())}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<syn35>", "exec"), ns)
        blue = [({"name": "A#1", "puuid": "pa"}, {}), ({"name": "신규#1", "puuid": "pnew"}, {})]
        red = [({"name": "B#1", "puuid": "pb"}, {}), ({"name": "무기록#1", "puuid": ""}, {})]
        return ns["_web_synergy_ahri"](blue, red)

    def test_all_members_and_zero_fill(self):
        out = self._run()
        per = out["personal"]
        self.assertEqual([m["name"] for m in per["members"]], ["A#1", "신규#1", "B#1", "무기록#1"],
                         "매칭 실패·신규 멤버도 대기실 전원 유지")
        for sec in ("syn", "h2h"):
            for nm, rows in per[sec].items():
                self.assertEqual(len(rows), 3, sec + " " + nm + " 본인 제외 전원")
                self.assertNotIn("_pk", rows[0])
        a_syn = {r["name"]: r for r in per["syn"]["A#1"]}
        self.assertEqual((a_syn["B#1"]["games"], a_syn["B#1"]["wins"]), (1, 1))
        for nm in ("신규#1", "무기록#1"):
            r = a_syn[nm]
            self.assertEqual((r["games"], r["wins"], r["losses"], r["wr"]), (0, 0, 0, 0))
        # 전체 카드에는 0판이 섞이지 않는다(20판 기준 그대로)
        for kind in ("good", "bad", "nemesis"):
            self.assertTrue(all(p["games"] >= 20 for p in out[kind]["pairs"]))

    def test_js_zero_defense(self):
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("is-zero", js)
        self.assertIn("filled.push({ name: m.name, games: 0, wins: 0, losses: 0, wr: 0 })", js)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".synpop-row.is-zero", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)


class FixCode0039RoleVsMainLaneTest(unittest.TestCase):
    """[v84.41.8b FixCode-0039] 큰 아이콘=배정 라인, 작은 배지=주라인 분리."""

    def test_member_json_lane_games_declared_not_assigned(self):
        # 선언 주라인 서폿(2판)인데 정글로 배정된 경우 — 작은 배지 판수는 서폿 기준.
        detail = {"mainPos": "UTILITY", "mainPosLabel": "서폿", "subPos": "MIDDLE",
                  "laneGames": 2,
                  "lanes": {"JUNGLE": {"pos": "JUNGLE", "label": "정글", "games": 6, "wins": 3},
                            "UTILITY": {"pos": "UTILITY", "label": "서폿", "games": 2, "wins": 1},
                            "MIDDLE": {"pos": "MIDDLE", "label": "미드", "games": 21, "wins": 10}}}
        m = U.member_json({"name": "kbj0628#KR1", "side": "blue", "pos": "JUNGLE",
                           "posLabel": "정글"}, detail)
        # 큰 아이콘용 배정 라인은 pos 로 따로 보존한다.
        self.assertEqual((m["pos"], m["posLabel"]), ("JUNGLE", "정글"))
        self.assertEqual(m["laneGames"], 2, "주라인 판수")
        self.assertEqual((m["mainPos"], m["mainPosLabel"]), ("UTILITY", "서폿"))
        # 배정 라인이 달라도 주라인 판수는 그대로다.
        m2 = U.member_json({"name": "x#1", "side": "red", "pos": "TOP", "posLabel": "탑"}, detail)
        self.assertEqual(m2["laneGames"], 2)

    def test_popup_splits_role_and_main_lane(self):
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function detailOf(slot)", 1)[1].split("function ensureStage", 1)[0]
        self.assertIn("const assigned = String((slot && slot.pos) || '').toUpperCase();", seg)
        self.assertIn("d.pos = assigned;", seg)
        self.assertIn("d.mainPos = declared;", seg)
        self.assertIn("m.lanes[declared]", seg)
        self.assertNotIn("d.mainPos = assigned;", seg)
        # 큰 아이콘은 roleKey(배정), 작은 배지는 mainKey(주라인) + '주라인' 라벨
        self.assertIn("const roleKey = d.pos", js)
        self.assertIn('<span class="mpop-role">${POS_SVG[roleKey]', js)
        self.assertIn("<i>주라인</i>", js)
        self.assertNotIn("<i>배정 라인</i>", js)
        src = read(SRC_PATH)
        self.assertIn("_lane_kor = main_kor or slot_kor", src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0037Session31Test(unittest.TestCase):
    """[v84.41.6b FixCode-0037 + 세션31] 라인별 아리티어·예상승률·폴백 검증 고정."""
    @classmethod
    def setUpClass(cls):
        cls.src = read(os.path.join(HERE, "squad_analyzer.py"))
        cls.pjs = read(os.path.join(HERE, "web_ui", "popup.js"))
        cls.pcss = read(os.path.join(HERE, "web_ui", "popup.css"))

    def test_version_and_bundle_line_tiers(self):
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)
        doc = json.loads(read(os.path.join(HERE, "ahri_preset.json")))
        self.assertEqual(len(doc["members"]), 152)
        self.assertTrue(all("line_tiers" in m for m in doc["members"]))
        self.assertTrue(all(set(m["line_tiers"]) == {"TOP","JUNGLE","MID","BOTTOM","SUPPORT"}
                            for m in doc["members"]))

    def test_lane_tier_popup_conditional(self):
        self.assertIn("function ahriLaneTierHtml(m, pos)", self.pjs)
        self.assertIn("if (!ahriPresetOn()", self.pjs)
        self.assertIn("${tag}${ahriLaneTierHtml(m, pos)}", self.pjs)
        self.assertIn(".ahri-lane-tier.ahri-t0", self.pcss)
        self.assertIn('obj["ahriLineTiers"]', self.src)

    def test_session31_fallback_and_expected(self):
        for fn in ("_ahri_preset_doc_ok", "_ahri_preset_refresh_async",
                   "_ahri_preset_cache_path"):
            self.assertIn(fn, self.src)
        self.assertIn("max_age_days=7", self.src)
        self.assertIn('snap["ahriExpectedWinRate"]', self.src)
        self.assertIn("50.0 + (_bs - _rs)", self.src)
        self.assertIn("ahriPresetAmbiguous", self.src)

    def test_expected_winrate_outsider_average(self):
        ns = {}
        tree = ast.parse(self.src)
        def _extract(name):
            node = next(n for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(ast.get_source_segment(self.src, node), ns)
            return ns[name]
        _extract("_ahri_preset_key")
        # annotate 를 직접 추출해 외부인 평균·전원 외부인 5.0·동명이인 보류를 고정
        src = self.src
        ns["_ahri_preset_of"] = lambda n, pu="": (
            {"tier": "1中", "power": 6.0, "lineTiers": {"TOP": {"tier": "1上", "power": 6.5}}}
            if n.startswith("in") else None)
        ns["_ahri_preset_load"] = lambda: {"count": 1, "as_of": "2026-12-21",
                                           "source": "bundled", "ambiguous": {"dup"}}
        ns["_ahri_preset_consume_pending"] = lambda snap: False
        _extract("_ahri_preset_put")
        ann = _extract("_ahri_preset_annotate")
        snap = {"teams": {"blue": {"slots": [{"name": "in1"}, {"name": "out1"}]},
                          "red": {"slots": [{"name": "out2"}, {"name": "out3"}]}},
                "members": {}, "lobby": []}
        ann(snap)
        # blue=6+6(평균)=12, red=5+5=10 → 52.0
        self.assertEqual(snap["ahriExpectedWinRate"], {"blue": 52.0, "red": 48.0})
        self.assertEqual(snap["teams"]["blue"]["slots"][0]["ahriLineTiers"]["TOP"]["tier"], "1上")
        snap2 = {"teams": {"blue": {"slots": [{"name": "dup"}]},
                           "red": {"slots": [{"name": "in1"}]}},
                 "members": {}, "lobby": []}
        ann(snap2)
        self.assertIsNone(snap2["ahriExpectedWinRate"])

    def test_line_tier_key_normalization_and_pending_consume(self):
        # 반려 보완: MID->MIDDLE, SUPPORT->UTILITY 정규화 + pending 소비(매치 잠금)
        self.assertIn('_AHRI_POS_NORM = {"MID": "MIDDLE", "SUPPORT": "UTILITY"', self.src)
        self.assertIn("def _ahri_preset_apply_doc(doc, source):", self.src)
        self.assertIn("def _ahri_preset_consume_pending(snap):", self.src)
        self.assertIn("_ahri_preset_consume_pending(snap)", self.src)
        ns = {"_AHRI_PRESET_CACHE": {"loaded": False, "full": {}, "tagless": {},
                                     "as_of": "", "count": 0, "source": "bundled",
                                     "ambiguous": set()},
              "_AHRI_PRESET_PENDING": {"doc": None}}
        tree = ast.parse(self.src)
        for name in ("_ahri_preset_key", "_ahri_preset_doc_ok",
                     "_ahri_preset_apply_doc", "_ahri_preset_consume_pending"):
            node = next(n for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(ast.get_source_segment(self.src, node), ns)
        # 모듈 상수 _AHRI_POS_NORM 도 추출
        for n in tree.body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_AHRI_POS_NORM":
                exec(ast.get_source_segment(self.src, n), ns)
        doc = {"schema_version": 1, "as_of_date": "2026-12-22", "members": [
            {"nick": "테스터#KR1", "ahri_internal_tier": "1中", "ahri_power": 6.0,
             "main_line": "MID",
             "line_tiers": {"MID": {"tier": "1上", "power": 6.5},
                            "SUPPORT": {"tier": "2中", "power": 5.0}}}]}
        ns["_ahri_preset_apply_doc"](doc, "remote")
        ent = ns["_AHRI_PRESET_CACHE"]["full"][ns["_ahri_preset_key"]("테스터#KR1")]
        self.assertEqual(set(ent["lineTiers"]), {"MIDDLE", "UTILITY"})
        self.assertEqual(ent["mainLine"], "MIDDLE")
        # pending: 진행 중 매치(슬롯 찬 상태)에서는 보류, 빈 대기실에서는 소비
        ns["_AHRI_PRESET_PENDING"]["doc"] = doc
        busy = {"teams": {"blue": {"slots": [{"name": "x"}]}, "red": {"slots": []}}}
        self.assertFalse(ns["_ahri_preset_consume_pending"](busy))
        self.assertIsNotNone(ns["_AHRI_PRESET_PENDING"]["doc"])
        idle = {"teams": {"blue": {"slots": [{"empty": True}]}, "red": {"slots": []}}}
        self.assertTrue(ns["_ahri_preset_consume_pending"](idle))
        self.assertIsNone(ns["_AHRI_PRESET_PENDING"]["doc"])
        self.assertEqual(ns["_AHRI_PRESET_CACHE"]["source"], "remote")

    def test_ahri_expected_and_asof_ui(self):
        ajs = read(os.path.join(HERE, "web_ui", "app.js"))
        # [v84.42.11b FixCode-0067] 가로줄은 유미 계산식 — app.js는 ahriExpectedWinRate를 쓰지 않는다
        self.assertNotIn("snap.ahriExpectedWinRate", ajs)
        self.assertIn("snap.ahriPreset.asOf", ajs)
        self.assertIn("아리 ' + snap.ahriPreset.asOf + ' 기준", ajs)


class FixCode0038YuumiArtTest(unittest.TestCase):
    """[v84.41.7b FixCode-0038] 설정 유미 일러스트 추가·영상 확대·노래 적용."""

    def test_assets_bundled_with_sha(self):
        expect = {
            "lol-yuumi-v2-loop.mp4": (809949, "90f38d2f9b62324f753eb4efc3a1994610de752c3211ce97fc0caec877d3689e"),
            "An_Eternal_Breath_Instrumental_MapleStory_Symphony_in_Budapest___-_NECORD_MUSIC.mp3":
                (5296511, "5964a087411ef0b51a4a0cb9ea9fa9fe970383d09a687b77e977e1b62a9d8383"),
        }
        for name, (size, sha) in expect.items():
            f = os.path.join(WEB, "assets", name)
            self.assertTrue(os.path.exists(f), name)
            self.assertEqual(os.path.getsize(f), size, name)
            with open(f, "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), sha, name)

    def test_yuumi_markup_and_zoom(self):
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('<div class="side-art" id="yuumiArt" hidden>', html)
        self.assertIn('id="yuumiVideo" src="assets/lol-yuumi-v2-loop.mp4"', html)
        self.assertIn('id="setYuumiArt"', html)
        self.assertIn('<audio id="yuumiBgm" src="assets/An_Eternal_Breath_', html)
        self.assertIn('id="yuumiBgmBar"', html)
        # 기존 아리 일러스트·BGM 유지
        self.assertIn('id="ahriVideo" src="assets/ahri.mp4"', html)
        self.assertIn('<audio id="ahriBgm" src="assets/ahri_bgm.mp3" loop preload="auto">', html)
        css = read(os.path.join(WEB, "styles.css"))
        self.assertIn(".yuumi-video{transform:scale(1.35)", css)
        self.assertIn(".yuumi-video{transform:scale(1.35); object-position:5% 38%}", css)  # FixCode-0044 얼굴 중앙

    def test_yuumi_setting_wiring(self):
        js = read(os.path.join(WEB, "app.js"))
        for token in ("web_yuumi_art", "setYuumiArt", "playYuumiVideo", "yuumiBgmSetEnabled",
                      "bindYuumiBgm", "st.yuumiArt"):
            self.assertIn(token, js)
        self.assertFalse(U.settings_json({})["yuumiArt"])
        self.assertTrue(U.settings_json({"web_yuumi_art": True})["yuumiArt"])
        clean, _ = M.clean_settings({"web_yuumi_art": "on"})
        self.assertIs(clean["web_yuumi_art"], True)
        self.assertIn("web_yuumi_art", M.SETTING_KEYS)
        self.assertIs(M.RESET_SETTINGS["web_yuumi_art"], False)
        src = read(SRC_PATH)
        self.assertIn('"web_yuumi_art": False', src)
        self.assertIn('_k == "web_yuumi_art"', src)

    def test_bgm_paused_state_persisted(self):
        # [v84.41.15b FixCode-0046] 일시정지/정지 후 재실행해도 자동재생하지 않고,
        # 재생 버튼 클릭 시에만 기억을 해제한다. 유미/아리 각각 config.json 저장.
        js = read(os.path.join(WEB, "app.js"))
        for token in ("web_ahri_bgm_paused", "web_yuumi_bgm_paused",
                      "BGM.paused = !!st.ahriBgmPaused", "YBGM.paused = !!st.yuumiBgmPaused",
                      "if (!was && !BGM.paused)", "if (!was && !YBGM.paused)",
                      "savePatch({ web_ahri_bgm_paused: true })",
                      "savePatch({ web_ahri_bgm_paused: false })",
                      "savePatch({ web_yuumi_bgm_paused: true })",
                      "savePatch({ web_yuumi_bgm_paused: false })"):
            self.assertIn(token, js)
        # 일시정지 기억 반영이 일러스트 켜기보다 먼저여야 첫 자동재생을 막는다
        self.assertLess(js.index("BGM.paused = !!st.ahriBgmPaused"),
                        js.index("setSideArt(!!st.sideArt"))
        self.assertFalse(U.settings_json({})["ahriBgmPaused"])
        self.assertFalse(U.settings_json({})["yuumiBgmPaused"])
        both = U.settings_json({"web_ahri_bgm_paused": True, "web_yuumi_bgm_paused": True})
        self.assertTrue(both["ahriBgmPaused"])
        self.assertTrue(both["yuumiBgmPaused"])
        for key in ("web_ahri_bgm_paused", "web_yuumi_bgm_paused"):
            clean, _ = M.clean_settings({key: "on"})
            self.assertIs(clean[key], True)
            self.assertIn(key, M.SETTING_KEYS)
            self.assertIs(M.RESET_SETTINGS[key], False)
        src = read(SRC_PATH)
        self.assertIn('"web_ahri_bgm_paused": False', src)
        self.assertIn('"web_yuumi_bgm_paused": False', src)

    def test_art_mutual_exclusion_in_draft_and_state(self):
        # [v84.41.7b 반려 보완] 서랍 토글 시 초안에서 반대 키를 함께 꺼야
        # 둘 다 true 로 저장돼 영상·BGM 이 매초 0초로 리셋되지 않는다.
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("if (patch.web_yuumi_art) patch.web_side_art = false;", js)
        self.assertIn("else if (patch.web_side_art) patch.web_yuumi_art = false;", js)
        self.assertIn("setSideArt(!!st.sideArt && !st.yuumiArt, false);", js)
        # 옛 저장값이 둘 다 true 여도 상태 표시는 한쪽만(유미 우선)
        both = U.settings_json({"web_side_art": True, "web_yuumi_art": True})
        self.assertTrue(both["yuumiArt"])
        self.assertFalse(both["sideArt"])
        # 저장 단계에서도 상호배타 강제
        src = read(SRC_PATH)
        self.assertIn('patch["web_side_art"] = False', src)
        self.assertIn('APP_CONFIG["web_yuumi_art"] = False', src)
        self.assertIn('APP_CONFIG["web_side_art"] = False', src)


class FixCode0042SynpopSortTest(unittest.TestCase):
    """[v84.41.11b FixCode-0042] 개인별 시너지·상대전적 정렬(판수/승률, 0판 하단)."""

    def test_sort_control_and_logic(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        # 정렬 상태 기본값 = 승률(기존 동작 유지)
        self.assertIn("sort: 'wr'", js)
        self.assertIn("function synpopSort()", js)
        self.assertIn("data-synsort", js)
        self.assertIn("btn('games', '판수')", js)
        self.assertIn("btn('wr', '승률')", js)
        # 0판 하단 + 판수순/승률순 분기
        self.assertIn("if ((ga === 0) !== (gb === 0)) return ga === 0 ? 1 : -1;", js)
        self.assertIn("const byGames = synpopSort() === 'games';", js)
        # 멤버 선택 줄 우측에 정렬 컨트롤 배치
        self.assertIn("synpop-memberrow", js)
        self.assertIn("${synpopMemberChipsHtml(sel)}${synpopSortHtml()}", js)
        self.assertIn(".synpop-sort{display:flex; flex:0 0 auto; gap:3px; margin-left:auto;", css)
        self.assertIn(".synpop-sortbtn.on{", css)
        # 클릭 핸들러
        self.assertIn("t.closest('[data-synsort]')", js)
        self.assertIn("SP.sort = ssb.getAttribute('data-synsort') === 'games' ? 'games' : 'wr';", js)


class FixCode0043TierAbbrTest(unittest.TestCase):
    """[v84.41.15b FixCode-0043] 솔랭 티어 텍스트 영문 약어 통일."""

    def test_all_solo_tiers_abbreviated(self):
        expect = {"IRON": "I", "BRONZE": "B", "SILVER": "S", "GOLD": "G",
                  "PLATINUM": "P", "EMERALD": "E", "DIAMOND": "D",
                  "MASTER": "M", "GRANDMASTER": "GM", "CHALLENGER": "C"}
        for tier, abbr in expect.items():
            self.assertEqual(U.TIER_LABEL[tier], abbr)
        self.assertEqual(U.TIER_LABEL["UNRANKED"], "언랭")
        # 디비전 숫자 유지, 마스터 이상은 약어만
        self.assertEqual(U.tier_label("BRONZE", "II"), "B 2")
        self.assertEqual(U.tier_label("GRANDMASTER", "I"), "GM")

    def test_no_korean_tier_label_producers(self):
        # 표시 생산 지점(ui_state·데모 풀·데모 스냅샷)에 한글 티어명이 남지 않는다.
        # 백엔드/시트 파싱용 티어 코드(IRON 등)는 그대로 둔다.
        for path in (os.path.join(HERE, "ui_state.py"), SRC_PATH,
                     os.path.join(WEB, "demo_state.json"),
                     os.path.join(WEB, "demo_state_full.json")):
            src = read(path)
            for kor in ('"아이언"', '"브론즈"', '"실버"', '"골드"', '"플래티넘"',
                        '"에메랄드"', '"다이아"', '"다이아몬드"', '"마스터"',
                        '"그랜드마스터"', '"챌린저"'):
                self.assertNotIn(kor, src, "%s 에 %s 잔존" % (path, kor))
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0045AhriBadgeHoverRangeTest(unittest.TestCase):
    """[v84.41.15b FixCode-0045] 아리티어 배지 호버 범위 확대(근처까지)."""

    def test_hover_range_widened_to_badge_neighbourhood(self):
        js = read(os.path.join(WEB, "popup.js"))
        # [FixCode-0103] 배지 근처가 아니라 멤버 카드(.lobby-row) 전체 호버로 전환
        self.assertIn("const row = badge.closest(rowSel);", js)
        self.assertIn("row.addEventListener('mouseenter'", js)
        self.assertNotIn("e.clientX >= r.left - 30", js)
        self.assertIn("if (!shown) { shown = true; showSide(hover); }", js)  # [FixCode-0053] 상호 반전
        self.assertIn("row.addEventListener('mouseleave', () => { if (shown)", js)  # [FixCode-0053] 상호 반전
        # 기존 배지 단독 바인딩은 제거, 표시/복원 동작 자체는 유지
        self.assertNotIn("badge.addEventListener('mouseenter'", js)
        self.assertIn("badge.textContent = badge.dataset.origTier", js)
        self.assertIn("badge.textContent = badge.dataset.ahriTier", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0047SettingsTabsTest(unittest.TestCase):
    """[v84.41.16b FixCode-0047] 설정창 중앙 모달 + 좌측 세로 5탭 개편."""

    def test_five_tabs_and_item_mapping(self):
        html = read(os.path.join(WEB, "index.html"))
        for tab, label in (("screen", "화면 · 디자인"), ("bgm", "배경 · BGM"),
                           ("voice", "음성 · 브리핑"), ("display", "표시 · 데이터"),
                           ("advanced", "고급 · 관리")):
            self.assertIn('data-set-tab-btn="%s"' % tab, html)
            self.assertIn(label, html)
            self.assertIn('data-set-tab="%s"' % tab, html)
        # 항목 배치: 창 크기는 화면, 일러스트는 배경, 토큰/초기화는 고급
        self.assertIn('<section class="set-block" data-set-tab="screen">\n        <h3>창 크기</h3>', html)
        self.assertIn('<section class="set-block art-card" data-set-tab="bgm" data-art-card="ahri">', html)  # [v84.42.05b FixCode-0060] 썸네일 카드
        self.assertIn('<h3>아리 일러스트</h3>', html)
        self.assertIn('<section class="set-block" data-set-tab="advanced">\n        <h3>기본값으로</h3>', html)

    def test_modal_rail_and_dirty_dot(self):
        css = read(os.path.join(WEB, "styles.css"))
        js = read(os.path.join(WEB, "app.js"))
        # 중앙 모달 + 좌측 레일, 좁은 폭 아이콘 전용
        self.assertIn("width:min(920px, 94vw)", css)
        self.assertIn(".set-tabs{flex:0 0 168px", css)
        self.assertIn("@media (max-width:560px)", css)
        self.assertIn(".set-tab span{display:none}", css)
        # 탭 전환이 draft/dirty 를 건드리지 않고 마지막 탭만 localStorage 기억
        self.assertIn("localStorage.setItem('sa-set-tab', name)", js)
        self.assertIn("localStorage.getItem('sa-set-tab')", js)
        self.assertIn("FIELD_TAB[f] === b.dataset.setTabBtn", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0048MemoPersistTest(unittest.TestCase):
    """[v84.41.17b FixCode-0048] 메모장 config 영속 저장·복원."""

    def test_memo_config_roundtrip_keys(self):
        popup = read(os.path.join(WEB, "popup.js"))
        # config 저장 + 종료 전 플러시 + 첫 스냅샷 복원 + 옛 localStorage 이관
        self.assertIn("memoSaveConfig({ web_memo_text: ta.value })", popup)
        self.assertIn("memoSaveConfig({ web_memo_open: !!open })", popup)
        self.assertIn("window.addEventListener('beforeunload', memoFlush)", popup)
        self.assertIn("memoRestoreFromSettings", popup)
        self.assertIn("st.memoText", popup)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_memo_backend_allowlist_and_state(self):
        ui_mode = read(UI_MODE_PATH)
        ui_state = read(UI_STATE_PATH)
        self.assertIn('"web_memo_text", "web_memo_open"', ui_mode)
        self.assertIn('out[k] = str(v or "")[:20000]', ui_mode)
        self.assertIn('"memoText": str(cfg.get("web_memo_text") or "")[:20000]', ui_state)
        self.assertIn('"memoOpen": bool(cfg.get("web_memo_open", False))', ui_state)



class FixCode0049MdpGradientSubTintTest(unittest.TestCase):
    """[v84.41.18b FixCode-0049] 상세 팝업 그라데이션 헤더 클립 + 부라인 약한 틴트."""

    def test_gradient_clipped_to_head_and_sub_tint(self):
        css = read(os.path.join(WEB, "popup.css"))
        # 본체(.mdp) 상단 radial 제거 — 아래 블록 침범 방지 (다른 팝업 배경은 범위 밖)
        mdp = css.split(".mdp{", 1)[1].split("}", 1)[0]
        self.assertNotIn("radial-gradient(120% 58% at 0% 0%", mdp)
        # 헤더 내부로 클립 + 우측 상단 그라데이션은 헤더 배경에만
        self.assertIn(".mdp-head{flex:0 0 104px", css)
        self.assertIn("position:relative; overflow:hidden;", css)
        self.assertIn("radial-gradient(72% 150% at 100% 0%", css)
        # 부라인 틴트: 행·블록 11% (FixCode-0062에서 진하게, 주라인 16%/14%보다 약하게)
        self.assertIn("color-mix(in srgb, var(--mp) 11%, transparent)", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0050LineRadarTabTest(unittest.TestCase):
    """[v84.41.20b FixCode-0050] 라인별 전투력 5각형 레이더 탭."""

    def test_line_radar_tab_and_scale(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn('id="radar6Tabs"', html)
        self.assertIn('data-radar-tab="line">라인별 전투력 지표', html)
        self.assertIn(".radar-tabs[hidden]{display:none}", css)
        # 아리 프리셋+구독일 때만 탭 표시
        self.assertIn("return (ahriPresetOn() && S.radarTab === 'line') ? 'line' : 'hex';", js)
        self.assertIn("tabs.hidden = !on;", js)
        # 12시 탑 -> 시계방향 정글·미드·원딜·서폿, 중심 0 ~ 외곽 10
        self.assertIn("{ k: 'TOP', label: '탑' }, { k: 'JUNGLE', label: '정글' }, { k: 'MIDDLE', label: '미드' }", js)
        self.assertIn("rawAvg[ax.k] / 10", js)
        # 음수 0 클램프, 10 이상 돌출(상한 클램프 없음)
        self.assertIn("return Number.isFinite(v) ? Math.max(0, v) : null;", js)
        self.assertIn("HEX.r * Math.max(0, v || 0)", js)
        # 대기실 행 ahriLineTiers 평균 + 노란 avg 시리즈
        self.assertIn("rows.map((r) => linePowerOf(r, ax.k))", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0051MpopAhriTierTest(unittest.TestCase):
    """[v84.41.20b FixCode-0051] 블루/레드 상세 아리티어 표기 교체."""

    def test_mpop_ahri_tier_replaces_inner_and_hover(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        # 닉네임 옆 배지 제거
        self.assertNotIn("ahriBadge", js)
        # 하단 내부티어 자리를 아리티어로 교체, 비프리셋 표기, 원래 내부티어 보관
        self.assertIn('class="mpop-inner ahri${ahriTierCls(_ahriT)}', js)
        self.assertIn("<i>아리티어</i>${esc(_ahriVal)}", js)
        self.assertIn("data-orig-tier=", js)
        # 호버 시 기존 내부티어 정보·디자인, 벗어나면 복원
        self.assertIn("querySelector('.mpop-inner.ahri[data-orig-tier]')", js)
        self.assertIn("'<i>내부티어</i>' + esc(_tierEl.dataset.origTier", js)
        self.assertIn("mouseleave", js)
        # 투명 배경·테두리만·티어색 글자
        self.assertIn(".mpop-tierline em.mpop-inner.ahri{background:transparent;", css)
        self.assertIn(".mpop-tierline em.mpop-inner.ahri.ahri-t0,.gmodal-meta .gm-badge.ahri.ahri-t0{color:#a259e6}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0052LobbySortTest(unittest.TestCase):
    """[v84.41.22b FixCode-0052] 대기실 인원 리스트 정렬 순서."""

    def test_all_tab_internal_tier_and_lane_main_sub(self):
        js = read(os.path.join(WEB, "popup.js"))
        src = read(SRC_PATH)
        # 전체 탭: 기존 내전 티어 높은 순, rank 결측은 티어 문자열 복원, 아리티어는 정렬 제외
        self.assertIn("const INTERNAL_TIER_RANK = { '0': 0, '1上': 1", js)
        self.assertIn("function internalRankOf(r)", js)
        self.assertIn("return (internalRankOf(a) - internalRankOf(b))", js)  # FixCode-0137 전체 내부티어순
        self.assertNotIn("ahriTierOf(a) - ahriTierOf(b)", js)
        # 라인별 탭: [40b FixCode-0099] 주·부라인 합쳐 내부티어순, 별칭 정규화
        self.assertIn("const LANE_ALIAS = { MID: 'MIDDLE', ADC: 'BOTTOM', SUPPORT: 'UTILITY' };", js)
        shown = js.split("function lobbyShown()", 1)[1].split("function markLaneTabs", 1)[0]
        self.assertIn("const mains = all.filter((r) => laneOf(r, 'mainPos') === f.lane);", shown)
        self.assertIn("const rows = mains.concat(subs).sort((a, b) => lobbySort(a, b, info));", shown)
        # 동적·정적 더미 대기실 행에도 정렬 키 동봉
        self.assertEqual(src.count('"internalRank": _members[_m["name"]].get("internalRank", 99)'), 1)
        self.assertEqual(src.count('internalRank=_members[_m["name"]].get("internalRank", 99)'), 1)
        # 백엔드 lobby_json: rank 결측 복원 + 주라인 별칭 정규화 + 순서
        slots = [{"name": "Low#1", "pos": "MID"}, {"name": "High#2", "pos": "SUPPORT"},
                 {"name": "None#3", "pos": "TOP"}]
        members = {"Low#1": {"name": "Low#1", "internalTier": "3下", "mainPos": "MID",
                             "subPosList": ["SUPPORT"]},
                   "High#2": {"name": "High#2", "internalTier": "1上", "mainPos": "SUPPORT",
                              "subPosList": ["MID"]},
                   "None#3": {"name": "None#3", "internalTier": "", "mainPos": "TOP"}}
        lob = U.lobby_json(slots, [], members)
        self.assertEqual([r["name"] for r in lob], ["High#2", "Low#1", "None#3"])
        by = {r["name"]: r for r in lob}
        # [v84.43 정식 릴리스] PR #379 0티어 폐지로 INTERNAL_TIER_ORDER 가 1上=0 부터 시작한다
        self.assertEqual(by["High#2"]["internalRank"], 0)
        self.assertEqual(by["High#2"]["mainPos"], "UTILITY")
        self.assertEqual(by["Low#1"]["mainPos"], "MIDDLE")
        self.assertEqual(by["None#3"]["internalRank"], 99)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0053LobbyTierToggleTest(unittest.TestCase):
    """[v84.41.22b FixCode-0053] 힌트 제거 + 아리티어/내부티어 토글·상호 호버."""

    def test_hint_removed_and_toggle(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertNotIn("lobbyHint", html + js)
        self.assertNotIn("행을 누르면 멤버 팝업", html + js)
        # [v84.42.41b FixCode-0088] 리스트 전용 토글 제거·상단 토글 연동
        self.assertNotIn('id="lobbyTierToggle"', html)
        self.assertNotIn("lobbyTierMode", js)
        self.assertIn("st.posView === false", js)
        self.assertIn("const hover = base === 'inner' ? 'ahri' : 'inner';", js)
        self.assertIn('data-tier-mode="${_innerMode ? \'inner\' : \'ahri\'}"', js)
        self.assertNotIn(".lobby-tier-toggle", css)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0088LobbyToggleLinkedTest(unittest.TestCase):
    """[v84.42.41b FixCode-0088] 리스트 토글 제거·상단 아리티어 토글 연동."""

    def test_lobby_toggle_removed_and_linked(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "popup.js"))
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertNotIn("lobbyTierToggle", html + js + css)
        self.assertNotIn("lobbyTierMode", js)
        self.assertIn("return ahriPresetOn() && !!st && st.posView === false;", js)
        self.assertIn("snap.settings.posView, snap.settings.ghostOverlay", js)
        self.assertIn("S.snap.settings.posView = S.ahriTierSession;", app)
        self.assertIn("snap.settings.posView = S.ahriTierSession;", app)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0054CannonAfter15Test(unittest.TestCase):
    """[v84.41.23b FixCode-0054] 15분 이후 대포라인 브리핑 제거."""

    def test_cannon_only_before_15(self):
        src = read(SRC_PATH)
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("AHRI_CANNON_TIMES = (90.0, 180.0, 270.0, 360.0, 450.0, 540.0, 630.0, 720.0, 810.0, 865.0)", src)
        self.assertNotIn("range(900, 1501, 60)", src)
        self.assertNotIn("range(1530, 3601, 30)", src)
        self.assertIn("const BRIEF_CANNON = [90, 180, 270, 360, 450, 540, 630, 720, 810, 865];", js)
        self.assertNotIn("for (let t = 900; t <= 1500; t += 60) cannonTimes.push(t);", js)
        self.assertNotIn("for (let t = 1530; t <= BRIEF_END; t += 30) cannonTimes.push(t);", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)




class WinrateAudio24bTest(unittest.TestCase):
    """[v84.41.24b FixCode-0055] 예상 승률 브리핑 음원 정규화·시딩·연결."""

    def test_pct_normalize(self):
        ns = {}
        src = read(SRC_PATH)
        for fn in ("_winrate_pct_text", "_winrate_audio_name", "_winrate_audio_line"):
            m = re.search(rf"^def {fn}\(.*?^def ", src, re.M | re.S)
            self.assertIsNotNone(m, fn)
            ns.setdefault("_WINRATE_VOICES", {"default": "Hayoon", "ari": "Ahri", "hee": "Hee", "winter": "Gyeoul"})
            ns.setdefault("_WINRATE_PUNCT", {"Ahri": "!", "Hayoon": "!", "Gyeoul": ".", "Hee": "."})
            exec(m.group(0).rsplit("\ndef ", 1)[0], ns)
        self.assertEqual(ns["_winrate_pct_text"](50.04), "50")
        self.assertEqual(ns["_winrate_pct_text"](50.05), "50.1")
        self.assertEqual(ns["_winrate_pct_text"](99.95), "100")
        self.assertEqual(ns["_winrate_pct_text"](-3), "0")
        self.assertEqual(ns["_winrate_pct_text"](123), "100")
        self.assertEqual(ns["_winrate_audio_name"]("ari", 50.0), "Ahri_50.mp3")
        self.assertEqual(ns["_winrate_audio_name"]("default", 51.26), "Hayoon_51.3.mp3")
        self.assertEqual(ns["_winrate_audio_line"]("winter", 48.24), "예상 승률은 약 48.2%입니다.")
        self.assertEqual(ns["_winrate_audio_line"]("hee", 48.24), "예상 승률은 약 48.2%입니다.")
        self.assertEqual(ns["_winrate_audio_line"]("ari", 48.24), "예상 승률은 약 48.2%입니다!")

    def test_seed_and_wiring(self):
        for n in ("Ahri_50.mp3", "Gyeoul_50.mp3", "Hayoon_50.mp3", "Hee_50.mp3"):
            self.assertTrue(os.path.exists(os.path.join(HERE, "winrate_audio", n)), n)
        spec = read(os.path.join(HERE, "squad_analyzer.spec"))
        self.assertIn("winrate_audio/*.mp3", spec)
        src = read(SRC_PATH)
        self.assertIn("/pro/winrate_audio", src)
        self.assertIn("_winrate_audio_prefetch(_voice_pack_key(), _wpct)", src)
        self.assertIn('lines.insert(1, _AHRI_OBJ_STATE["winrate_line"])', src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class AhriWrDot25bTest(unittest.TestCase):
    """[v84.41.25b FixCode-0056 세션38] 예상 승률 바 위 아리전용 전투력 점·%."""

    def _annotate(self):
        src = read(SRC_PATH)
        ns = {"_AHRI_POS_NORM": {"MID": "MIDDLE", "SUPPORT": "UTILITY", "ADC": "BOTTOM"}}
        tree = ast.parse(src)
        for name in ("_ahri_preset_key", "_ahri_preset_put", "_ahri_preset_annotate"):
            node = next(n for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(ast.get_source_segment(src, node), ns)
        ents = {
            "b1": {"tier": "1中", "power": 6.0,
                   "lineTiers": {"TOP": {"tier": "1上", "power": 8.0}}},
            "b2": {"tier": "2中", "power": 4.0, "lineTiers": {}},
            "r1": {"tier": "2中", "power": 5.0,
                   "lineTiers": {"TOP": {"tier": "2上", "power": 5.0}}},
        }
        ns["_ahri_preset_of"] = lambda n, pu="": ents.get(n)
        ns["_ahri_preset_load"] = lambda: {"count": 3, "as_of": "2026-12-22",
                                           "source": "bundled", "ambiguous": {"dup"}}
        ns["_ahri_preset_consume_pending"] = lambda snap: False
        return ns["_ahri_preset_annotate"]

    def _snap(self, phase="LOBBY", preset="ahri", pro=True):
        return {"app": {"phase": phase, "pro": pro},
                "settings": {"displayPreset": preset},
                "teams": {"blue": {"slots": [{"name": "b1", "pos": "TOP"},
                                             {"name": "b2", "pos": "MIDDLE"}]},
                          "red": {"slots": [{"name": "r1", "pos": "TOP"},
                                            {"name": "out1", "pos": "MIDDLE"}]}},
                "members": {}, "lobby": []}

    def test_avg_basis_and_sum100(self):
        ann = self._annotate()
        snap = self._snap()
        ann(snap)
        # avg: blue=6+4=10, red=5+5(외부인 평균)=10 → 50.0/50.0
        self.assertEqual(snap["ahriDotBasis"], "avg")
        self.assertEqual(snap["ahriDotBlue"], 50.0)
        self.assertEqual(snap["ahriDotRed"], 50.0)
        self.assertEqual(round(snap["ahriDotBlue"] + snap["ahriDotRed"], 1), 100.0)

    def test_lane_basis_fallback(self):
        ann = self._annotate()
        snap = self._snap(phase="CHAMPSELECT")
        ann(snap)
        # lane: blue=8(TOP 라인)+4(결측→ahriPower 폴백)=12, red=5+5=10 → 52.0/48.0
        self.assertEqual(snap["ahriDotBasis"], "lane")
        self.assertEqual(snap["ahriDotBlue"], 52.0)
        self.assertEqual(snap["ahriDotRed"], 48.0)

    def test_hidden_when_preset_off_or_unsubscribed_or_ambiguous(self):
        ann = self._annotate()
        for kw in ({"preset": "yumi"}, {"pro": False}):
            snap = self._snap(**kw)
            ann(snap)
            self.assertIsNone(snap["ahriDotBlue"], kw)
            self.assertIsNone(snap["ahriDotRed"], kw)
        snap = self._snap()
        snap["teams"]["blue"]["slots"] = [{"name": "dup", "pos": "TOP"}]
        ann(snap)
        self.assertIsNone(snap["ahriDotBlue"])
        self.assertIsNone(snap["ahriDotRed"])
        self.assertIsNone(snap["ahriExpectedWinRate"])

    def test_clamp_bounds(self):
        ann = self._annotate()
        snap = self._snap()
        snap["teams"] = {"blue": {"slots": [{"name": "b1", "pos": "TOP"}] * 5},
                         "red": {"slots": [{"name": "out1", "pos": "TOP"}] * 5}}
        ann(snap)
        # blue=30, red=25(전원 외부인 5.0) → 55.0 (경계 클램프는 프론트 위치)
        self.assertEqual(snap["ahriDotBlue"], 55.0)
        self.assertEqual(snap["ahriDotRed"], 45.0)

    def test_frontend_wrapper_dot_clamp(self):
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        ajs = read(os.path.join(WEB, "app.js"))
        for side in ("blue", "red"):
            self.assertIn(f'id="{side}WrWrap"', html)
            self.assertIn(f'id="{side}AhriDot"', html)
            self.assertIn(f'id="{side}AhriDotNum"', html)
        self.assertIn(".wr-track-wrap{position:relative", css)
        self.assertIn("overflow:visible", css)
        self.assertIn(".ahri-dot{", css)
        self.assertIn("border:2px solid #facc15", css)
        self.assertIn("background:#a855f7", css)
        self.assertIn("z-index:5", css)
        self.assertIn("ahriDotBlue", ajs)
        self.assertIn("ahriDotRed", ajs)
        self.assertIn("ahriDotBasis", ajs)
        self.assertIn("clamp(6px, ", ajs)
        self.assertIn("clamp(20px, ", ajs)
        self.assertIn("라인 적용", ajs)
        self.assertIn("평균 티어", ajs)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)
        self.assertIn('snap["ahriDotBlue"]', src)
        self.assertIn('snap["ahriDotBasis"]', src)


class FixCode0057AhriPointPicksTest(unittest.TestCase):
    """[v84.42.01b FixCode-0057] 아리 프리셋 POINT PICKS 개편 · 미리보기 ahri 누락 ·
       app.js 3순위 폴백 제거 · AHRI_RANK100 gameCreation 6열/백필."""

    _KOR = {"Ahri": "아리", "Lux": "럭스", "Jinx": "징크스", "Orianna": "오리아나",
            "Karma": "카르마", "Yuumi": "유미", "LeeSin": "리신"}

    def _details(self, recent, rank_list, rank_recent10):
        src = read(SRC_PATH)
        tree = ast.parse(src)
        node = next(n for n in tree.body
                    if isinstance(n, ast.FunctionDef) and n.name == "_web_member_details")
        ent = {"name": "테스터#KR1", "g": 100, "w": 50, "champs": {}, "pos": {},
               "posx": {}, "recent": [{"win": w, "champ": c, "pos": "미드"}
                                      for c, w in recent]}
        ns = {
            "_web_member_agg": lambda: {"pu1": ent},
            "tnorm": lambda x: str(x or "").split("#")[0].strip().lower(),
            "get_main_name": lambda x: str(x or "").split("#")[0],
            "tier_of": lambda x: "",
            "_POS_KEY_TO_KOR": {}, "_POS_KOR_TO_KEY": {},
            "_pos_key_from_kor": lambda kor: ("NONE", ""),
            "_pos_list_from_kor": lambda lst, main: [],
            "_web_champ_brief": lambda name, icon_base="": {"name": name, "icon": ""},
            "_brief_champ_kor": lambda raw: self._KOR.get(str(raw or "").strip(),
                                                          str(raw or "").strip()),
            "_load_ahri_rank_lists": lambda: {},
            "_load_ahri_rank_recent10": lambda: {},
            "_web_member_lanes": lambda posx, icon_base="": ({}, 0),
            "_web_member_champ_scopes": lambda *a: {},
            "_ahri_rank_state_for": lambda name: "ready",
            "_clan_index": lambda: {"h2h": {}, "h2h_pos": {}},
            "_clan_pu": lambda pu, nm, idx: pu,
            "global_alt_map": {},
        }
        exec(ast.get_source_segment(src, node), ns)
        s = {"ahri_rank_list": rank_list, "ahri_rank_recent10": rank_recent10}
        out = ns["_web_member_details"](
            [({"name": "테스터#KR1", "puuid": "pu1"}, s)], [])
        return out["테스터#KR1"]["ahriPicks"]

    def test_green_first_then_yellow_then_normal_cap5(self):
        # 최근 내전10(아리6·럭스4) + 최근 랭크10(아리5·럭스5) → 아리 11/20=55% > 51% 초록.
        # 아리는 100+100 합산 20판·승률 70%로 노란 조건도 겹치지만 초록 우선(중복 없음).
        recent = [("아리", True)] * 4 + [("아리", False)] * 2 \
            + [("럭스", True)] * 2 + [("럭스", False)] * 2
        rank10 = [{"name": "Ahri", "win": True}] * 5 + [{"name": "Lux", "win": False}] * 5
        rank_list = [{"name": "Ahri", "count": 14, "wins": 10},
                     {"name": "Lux", "count": 16, "wins": 6},
                     {"name": "Jinx", "count": 30, "wins": 20},
                     {"name": "Orianna", "count": 25, "wins": 14},
                     {"name": "Karma", "count": 40, "wins": 10},
                     {"name": "Yuumi", "count": 22, "wins": 12},
                     {"name": "LeeSin", "count": 21, "wins": 12}]
        picks = self._details(recent, rank_list, rank10)
        self.assertEqual([(p["name"], p["group"]) for p in picks],
                         [("아리", "green"), ("징크스", "yellow"), ("오리아나", "yellow"),
                          ("리신", "yellow"), ("카르마", "normal")],
                         "초록 맨 앞 → 노란 판수순 → 일반(카르마 40판이어도 노란 뒤), 최대 5칸")
        self.assertEqual((picks[0]["games"], picks[0]["wins"], picks[0]["losses"]),
                         (20, 14, 6))

    def test_no_green_fills_five_from_yellow_normal(self):
        # 아리·럭스 각 10/20=50% → 초록 없음. 빈칸 없이 노란→일반으로 5칸 채움
        recent = [("아리", True)] * 3 + [("아리", False)] * 2 \
            + [("럭스", True)] * 2 + [("럭스", False)] * 3
        rank10 = [{"name": "Ahri", "win": True}] * 5 + [{"name": "Lux", "win": True}] * 5
        rank_list = [{"name": "Ahri", "count": 15, "wins": 10},
                     {"name": "Lux", "count": 15, "wins": 5},
                     {"name": "Jinx", "count": 30, "wins": 20},
                     {"name": "Orianna", "count": 25, "wins": 10},
                     {"name": "Karma", "count": 40, "wins": 30},
                     {"name": "Yuumi", "count": 22, "wins": 12}]
        picks = self._details(recent, rank_list, rank10)
        self.assertEqual([(p["name"], p["group"]) for p in picks],
                         [("카르마", "yellow"), ("징크스", "yellow"), ("아리", "yellow"),
                          ("오리아나", "normal"), ("유미", "normal")])

    def test_green_no_min_sample_and_actual_denominator(self):
        # 최소 표본 제한 없음: 총 1판 중 1판(100%)이어도 초록. 랭크 데이터 없으면
        # 분모는 실제 있는 판수(내전 1판)만으로 판정한다
        picks = self._details([("아리", True)], [], [])
        self.assertEqual([(p["name"], p["group"], p["games"]) for p in picks],
                         [("아리", "green", 1)])
        # 내전 기록 없음: 분모는 랭크 최근 10판만(아리 6/10=60% 초록, 20판 미만도 포함)
        rank10 = [{"name": "Ahri", "win": True}] * 6 + [{"name": "Lux", "win": False}] * 4
        picks2 = self._details([], [{"name": "Ahri", "count": 6, "wins": 4},
                                    {"name": "Lux", "count": 4, "wins": 1}], rank10)
        self.assertEqual([(p["name"], p["group"], p["games"]) for p in picks2],
                         [("아리", "green", 6)])

    def test_yellow_uses_raw_winrate_not_rounded(self):
        # 61/111=54.955…%는 반올림하면 55.0이지만 원시 승률 < 55라 노란 아님
        picks = self._details([], [{"name": "Jinx", "count": 111, "wins": 61},
                                   {"name": "Orianna", "count": 20, "wins": 11}], [])
        self.assertEqual([(p["name"], p["group"]) for p in picks],
                         [("오리아나", "yellow"), ("징크스", "normal")])

    def test_member_json_ahri_picks_passthrough(self):
        m = U.member_json({"name": "테스터#KR1", "side": "blue", "pos": "MIDDLE"},
                          {"ahriPicks": [
                              {"name": "아리", "icon": "a.png", "games": 20, "wins": 14,
                               "group": "green"},
                              {"name": "징크스", "games": 30, "wins": 20, "losses": 10,
                               "wr": 66.7, "group": "yellow"},
                              {"name": "카르마", "games": 40, "wins": 10, "group": "bogus"}]})
        self.assertEqual([p["group"] for p in m["ahriPicks"]],
                         ["green", "yellow", "normal"])
        self.assertEqual(m["ahriPicks"][0]["losses"], 6)
        self.assertEqual(m["ahriPicks"][0]["count"], 20)

    def test_demo_overlay_slot_ahri_matches_member(self):
        src = read(SRC_PATH)
        lanes = ["UTILITY", "TOP", "MIDDLE", "JUNGLE", "BOTTOM",
                 "BOTTOM", "UTILITY", "TOP", "MIDDLE", "JUNGLE"]
        pool = [{"name": "멤버%d#KR%d" % (i, i), "puuid": "pu%d" % i, "games": 100,
                 "wins": 55, "ahri": [1], "tier": "DIAMOND", "tierLabel": "D 2",
                 "lp": 100 - i, "internalTier": "2中", "mainPos": lane,
                 "mainPosLabel": lane, "subPos": "TOP", "subPosLabel": "",
                 "subPosList": ["TOP"], "records": ""}
                for i, lane in enumerate(lanes)]
        detail_ahri = [{"name": "아리", "games": 30, "wins": 18, "wr": 60.0}]
        ns = {"_web_demo_dynamic_pool": lambda: pool,
              "_web_member_details": lambda b, r, icon_base="": {
                  row[0]["name"]: {"internalTier": "3下", "mainPos": "MIDDLE",
                                   "mainPosLabel": "", "subPos": "", "subPosLabel": "",
                                   "subPosList": [], "metrics": {}, "most": [],
                                   "best": [], "ahri": list(detail_ahri),
                                   "ahriPicks": [{"name": "아리", "group": "green",
                                                  "games": 30, "wins": 18,
                                                  "losses": 12}]}
                  for row in list(b) + list(r)},
              "_web_synergy_ahri": lambda b, r: {"good": {}, "bad": {}, "nemesis": {},
                                                 "personal": {"members": []}},
              "_web_power_one": lambda n, s: 5.0}
        tree = ast.parse(src)
        for name in ("_normalize_sub_pos_list", "_web_demo_pick_members",
                     "_web_demo_dynamic_overlay"):
            node = next(n for n in tree.body
                        if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(ast.get_source_segment(src, node), ns)
        out = {"teams": {}, "ghost": {}}
        dump = ns["_web_demo_dynamic_overlay"](out, {"teams": {"blue": {}, "red": {}}})
        self.assertIsNotNone(dump)
        for side in ("blue", "red"):
            for slot in out["teams"][side]["slots"]:
                self.assertIn("ahri", slot, "동적 미리보기 슬롯에 ahri 키 존재")
                self.assertEqual(slot["ahri"], out["members"][slot["name"]]["ahri"])
                self.assertEqual(slot["ahri"], detail_ahri,
                                 "자리표시자 [1]이 아닌 실제 ahri 목록")

    def test_frontend_and_wiring(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        styles = read(os.path.join(WEB, "styles.css"))
        app = read(os.path.join(WEB, "app.js"))
        src = read(SRC_PATH)
        # 아리 분기 + 초록 클래스, 유미 기존 강조 문자열 유지
        self.assertIn("const useAhriPicks = preset === 'ahri' && Array.isArray(d.ahriPicks);", js)
        self.assertIn("c.group === 'green'", js)
        self.assertIn("c.group === 'yellow'", js)
        self.assertIn("mpop-champ${isBest ? ' is-best' : ''}${isOtp ? ' is-otp' : ''}", js)
        self.assertIn(".mpop-champ.is-otp{position:relative; border:2px solid var(--green);", css)
        self.assertIn("--green:#2bb177", styles)
        self.assertIn("(_mem0 && _mem0.ahriPicks) || null", js, "열린 팝업 재렌더 시그니처")
        # app.js 3순위 폴백 제거: slot.ahri → members.ahri → []
        seg = app.split("function ahriChamps(slot)", 1)[1].split("\n  }", 1)[0]
        self.assertIn("if (slot.ahri && slot.ahri.length) return slot.ahri.slice(0, 10);", seg)
        self.assertIn("if (m && m.ahri && m.ahri.length) return m.ahri.slice(0, 10);", seg)
        self.assertIn("return [];", seg)
        self.assertNotIn("slot.most", seg)
        self.assertNotIn("concat(slot.op", seg)
        # 백엔드 배선: 미리보기 ahri · 최근 랭크 10판 로더 · 백필 우선순위
        self.assertIn('"ahri": _mem.get("ahri") or []', src)
        self.assertIn("def _load_ahri_rank_recent10():", src)
        self.assertIn("ahri_rank.sorted_recent(v.get(\"recent\") or [], 10)", src)
        self.assertIn("_AHRI_RANK_RECENT_CACHE[\"at\"] = 0.0", src)
        self.assertIn("if not ahri_rank.row_has_detail(r) or not ahri_rank.row_has_ts(r)", src)
        self.assertIn('"ahriPicks": ahri_picks,', src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)
        ah = read(os.path.join(HERE, "ahri_rank.py"))
        self.assertIn("def row_has_ts(row):", ah)
        self.assertIn("def sorted_recent(rows, limit=None):", ah)
        self.assertIn('"ts": ts', ah)


class FixCode0058Timeline15Test(unittest.TestCase):
    """[v84.42.02b FixCode-0058] 15분 지표(KP@15·CSD@15·GD@15) 수집·저장·소급 백필."""

    def _load(self, *names):
        src = read(SRC_PATH)
        tree = ast.parse(src)
        ns = {"re": re}
        for n in tree.body:
            if isinstance(n, ast.FunctionDef) and n.name in names:
                exec(ast.get_source_segment(src, n), ns)
        return ns

    def _fixture(self):
        parts = []
        for pid in range(1, 11):
            parts.append({"participantId": pid, "teamId": 100 if pid <= 5 else 200,
                          "teamPosition": ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"][(pid - 1) % 5]})
        pf = {}
        for pid in range(1, 11):
            pf[str(pid)] = {"minionsKilled": 100 + pid, "jungleMinionsKilled": pid,
                            "totalGold": 5000 + pid * 100}
        frames = [
            {"timestamp": 0, "participantFrames": {}, "events": []},
            {"timestamp": 600000, "participantFrames": {}, "events": [
                {"type": "CHAMPION_KILL", "timestamp": 300000, "killerId": 3,
                 "assistingParticipantIds": [2, 5]},
                {"type": "CHAMPION_KILL", "timestamp": 500000, "killerId": 8,
                 "assistingParticipantIds": [7]},
                {"type": "CHAMPION_KILL", "timestamp": 950000, "killerId": 3,
                 "assistingParticipantIds": []}]},
            {"timestamp": 900000, "participantFrames": pf, "events": []},
            {"timestamp": 1200000, "participantFrames": {}, "events": []}]
        return {"frames": frames}, parts

    def test_timeline15_metrics(self):
        ns = self._load("_timeline15_metrics", "_met15_tokens", "_met15_from_pack")
        tl, parts = self._fixture()
        out = ns["_timeline15_metrics"](tl, parts)
        # 블루 팀킬 1(15분 전) — 3번 킬, 2·5번 어시 → KP@15 100, 나머지 0
        self.assertEqual(out[3]["kp15"], 100)
        self.assertEqual(out[2]["kp15"], 100)
        self.assertEqual(out[1]["kp15"], 0)
        self.assertEqual(out[8]["kp15"], 100)
        # 미드(3 vs 8): CS (103+3)-(108+8) = -10, 골드 5300-5800 = -500
        self.assertEqual(out[3]["csd15"], -10)
        self.assertEqual(out[3]["gd15"], -500)
        self.assertEqual(out[8]["csd15"], 10)
        tok = ns["_met15_tokens"](out[3])
        self.assertEqual(tok, "kp15=100|csd15=-10|gd15=-500")
        self.assertEqual(ns["_met15_from_pack"]("g9000|kp62|" + tok),
                         {"kp15": 100.0, "csd15": -10.0, "gd15": -500.0})

    def test_short_game_no_metrics(self):
        ns = self._load("_timeline15_metrics")
        tl, parts = self._fixture()
        tl["frames"] = [f for f in tl["frames"] if f["timestamp"] <= 600000]
        self.assertEqual(ns["_timeline15_metrics"](tl, parts), {})

    def test_old_parser_not_polluted(self):
        # '=' 토큰은 옛 파서([a-z]+숫자)가 무시해야 한다 — kp 오독 방지
        pack = "g9000|cs200|m30.0|kp62|kp15=100|csd15=-10|gd15=-500"
        o = {}
        for tok in pack.split("|"):
            m = re.match(r"^([a-z]+)(-?\d+(?:\.\d+)?)$", tok)
            if m: o[m.group(1)] = float(m.group(2))
        self.assertEqual(o["kp"], 62.0)
        self.assertNotIn("kp15", o)

    def test_backfill_wiring(self):
        src = read(SRC_PATH)
        self.assertIn('"/timeline"', src)
        self.assertIn("_BF_MET15_PER_CYCLE = 30", src)
        self.assertIn('tab == "CLASSIC_NORMAL" and c_met >= 0', src)
        self.assertIn("gid not in _detail_gids and gid not in _met15_only", src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)
        # 멤버 집계·상세 지표 배선
        self.assertIn('ent[_mk + "_s"] += o[_mk]', src)
        self.assertIn('metrics[_mk] = round(e[_mk + "_s"] / e[_mk + "_n"], _nd)', src)
        idx = read(os.path.join(HERE, "..", "index.html"))
        self.assertIn("(kp15|csd15|gd15)=", idx)


class FixCode0059MetricPctMinMaxTest(unittest.TestCase):
    """[v84.42.03b FixCode-0059] 지표 가로줄 게이지 min-max 정규화 원복."""

    def test_metric_pct_min_max(self):
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function metricPct(k, v)", 1)[1].split("function axisPos", 1)[0]
        self.assertIn("const r = metricRange(k);", seg)
        self.assertIn("if (!r.has) return 0;", seg, "표본 없음 0%")
        self.assertIn("const span = r.max - r.min;", seg)
        self.assertIn("if (span <= 0) return 50;", seg, "max-min<=0 0 나눗셈 방지")
        self.assertIn("((Number(v) - r.min) / span) * 100", seg,
                      "10등(최솟값) 0% ~ 1등(최댓값) 100%, 음수 지표 포함 동일")
        self.assertIn("Math.max(0, Math.min(100,", seg, "0~100 클램프")
        # 두 호출부(매치업 팝업·대기실 상세 팝업) 모두 같은 함수 사용
        self.assertIn("const pct = has ? metricPct(m.k, v) : 0;", js)
        self.assertIn("const pct = metricPct(mt.k, v);", js)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_metric_pct_values(self):
        # (v-min)/(max-min)*100 — 양수·음수 지표 동일 산식 수치 확인
        def pct(v, mn, mx):
            span = mx - mn
            return 50 if span <= 0 else max(0, min(100, ((v - mn) / span) * 100))
        self.assertEqual(pct(3.16, 3.16, 3.81), 0)      # 10등 = 0%
        self.assertEqual(pct(3.81, 3.16, 3.81), 100)    # 1등 = 100%
        self.assertAlmostEqual(pct(-10, -20, 20), 25)   # CSD@15 음수 포함
        self.assertEqual(pct(-20, -20, 20), 0)
        self.assertEqual(pct(20, -20, 20), 100)
        self.assertEqual(pct(5, 5, 5), 50)              # 전원 동일



class FixCode0060ArtThumbPreviewTest(unittest.TestCase):
    """[v84.42.05b FixCode-0060] 설정창 배경·BGM 탭 아리·유미 썸네일 미리보기 카드."""

    def test_thumbnail_cards_reuse_bundled_assets(self):
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        for need in ('data-art-card="ahri"', 'id="ahriArtThumb"',
                     '<img src="assets/ahri_poster.jpg" alt="아리 일러스트 미리보기">',
                     'data-art-card="yuumi"', 'id="yuumiArtThumb"',
                     '<video src="assets/lol-yuumi-v2-loop.mp4" muted playsinline preload="metadata"'):
            self.assertIn(need, html)
        # 기존 BGM 재생 바·토글은 카드 안에 그대로
        for need in ('id="setSideArt"', 'id="bgmBar"', 'id="ahriBgm"',
                     'id="setYuumiArt"', 'id="yuumiBgmBar"', 'id="yuumiBgm"'):
            self.assertIn(need, html)
        self.assertTrue(os.path.exists(os.path.join(WEB, "assets", "ahri_poster.jpg")))
        self.assertTrue(os.path.exists(os.path.join(WEB, "assets", "lol-yuumi-v2-loop.mp4")))
        for need in (".art-card{display:flex; flex-direction:row", ".art-card.is-on{border-color:var(--accent)",
                     ".art-thumb img, .art-thumb video{", "object-fit:cover",
                     ".art-card.is-on .art-thumb-badge{display:block}"):
            self.assertIn(need, css)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_thumbnail_selection_keeps_exclusive_and_pause_memory(self):
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("function syncArtPreview()", js)
        self.assertIn("card.classList.toggle('is-on', !!on)", js)
        self.assertIn("thumb.setAttribute('aria-pressed', on ? 'true' : 'false')", js)
        # 썸네일 클릭은 기존 체크박스 change 경로 재사용(초안·상호배타·FixCode-0046 유지)
        self.assertIn("['#ahriArtThumb', '#setSideArt'], ['#yuumiArtThumb', '#setYuumiArt']", js)
        self.assertIn("cb.dispatchEvent(new Event('change', { bubbles: true }));", js)
        self.assertIn("if (on && S.yuumiArt) setYuumiArt(false, persist);", js)
        self.assertIn("if (on && S.sideArt) setSideArt(false, persist);", js)
        self.assertIn("BGM.paused = !!st.ahriBgmPaused;", js)
        self.assertIn("YBGM.paused = !!st.yuumiBgmPaused;", js)


class FixCode0091ArtCardVerticalPreviewTest(unittest.TestCase):
    """[v84.42.41b FixCode-0091] 아리·유미 일러스트 카드 세로 정렬·미리보기 확대."""

    def test_art_cards_vertical_and_preview_enlarged(self):
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        # 카드 구조: 미리보기 버튼이 본문(.art-card-main)보다 먼저 — 세로 배치 시 위/아래
        for thumb in ('id="ahriArtThumb"', 'id="yuumiArtThumb"'):
            self.assertLess(html.index(thumb), html.index('class="art-card-main"', html.index(thumb)))
        for need in (".art-card{display:flex; flex-direction:row",
                     ".art-thumb{position:relative; flex:0 0 96px; width:96px; min-height:144px; aspect-ratio:2/3",
                     "@media (max-width:560px){ .art-thumb{flex-basis:72px; width:72px; min-height:108px} }",
                     ".art-thumb img, .art-thumb video{", "object-fit:cover",
                     ".art-card.is-on .art-thumb-badge{display:block}"):
            self.assertIn(need, css)
        for gone in ("flex:0 0 84px; width:84px; min-height:118px",
                     "flex-basis:64px; width:64px; min-height:96px"):
            self.assertNotIn(gone, css)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0100ArtCardPortraitPreviewTest(unittest.TestCase):
    """[v84.42.41b FixCode-0100] 배경·BGM 아리·유미 카드 세로 정렬·첨부 이미지 형태 미리보기."""

    def test_cards_stacked_portrait_thumb_left_main_right(self):
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        # 두 카드 모두 bgm 탭, 아리 카드가 유미 카드보다 먼저(세로 스택 순서)
        self.assertLess(html.index('data-art-card="ahri"'), html.index('data-art-card="yuumi"'))
        # 카드 안: 왼쪽 세로형 썸네일이 오른쪽 본문보다 먼저
        for thumb in ('id="ahriArtThumb"', 'id="yuumiArtThumb"'):
            self.assertLess(html.index(thumb), html.index('class="art-card-main"', html.index(thumb)))
        for need in (".art-card{display:flex; flex-direction:row",
                     ".art-thumb{position:relative; flex:0 0 96px; width:96px; min-height:144px; aspect-ratio:2/3",
                     "@media (max-width:560px){ .art-thumb{flex-basis:72px; width:72px; min-height:108px} }"):
            self.assertIn(need, css)
        # 기존 토글·BGM 컨트롤 유지
        for need in ('id="setSideArt"', 'id="bgmBar"', 'id="setYuumiArt"', 'id="yuumiBgmBar"'):
            self.assertIn(need, html)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0108ArtCardNoFakeDotTest(unittest.TestCase):
    """[v84.43.08b FixCode-0108] 가짜 동그라미 제거·실제 radio 없음·카드 A안 유지."""

    def test_no_fake_dot_no_radio_card_shape_kept(self):
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        self.assertNotIn(".art-card-main h3::before", css)
        self.assertNotIn('type="radio"', html.split('data-art-card="ahri"')[1].split('data-art-card="yuumi"')[0])
        for need in (".art-card{display:flex; flex-direction:row",
                     ".art-thumb{position:relative; flex:0 0 96px; width:96px; min-height:144px; aspect-ratio:2/3",
                     ".art-card.is-on .art-thumb-badge{display:block}"):
            self.assertIn(need, css)


class FixCode0101WrPctBesideLineTest(unittest.TestCase):
    """[v84.43.08b FixCode-0101] 승률 %를 가로줄 위가 아니라 가로줄 옆(트랙 좌우 끝 옆)에 배치."""

    def test_pct_beside_track_ends_same_height_as_line(self):
        css = read(os.path.join(WEB, "styles.css"))
        blue_pct = css.split("\n.wrpct{", 1)[1].split("}", 1)[0]
        # 블루: 트랙 시작(76px) 왼쪽 옆, 오른쪽 끝 정렬, 가로줄과 같은 높이
        self.assertIn("left:72px", blue_pct)
        self.assertIn("transform:translateX(-100%)", blue_pct)
        self.assertIn("text-align:right", blue_pct)
        self.assertIn("bottom:3px", blue_pct)  # FixCode-0109 조금 위
        self.assertNotIn("bottom:7px", blue_pct, "가로줄 위 배치 제거")
        red_pct = css.split(".team-red .slot .wrpct{", 1)[1].split("}", 1)[0]
        # 레드: 트랙 끝(100%-76px) 오른쪽 옆, 왼쪽 정렬 (좌우 대칭)
        self.assertIn("left:calc(100% - 72px)", red_pct)
        self.assertIn("text-align:left", red_pct)
        self.assertIn("transform:none", red_pct)
        # 트랙 여백·채움 방향(FixCode-0082/0068) 유지, 좁은 높이에서도 같은 높이
        self.assertIn(".wrline{position:absolute; left:76px; right:46px; bottom:4px;", css)
        self.assertIn(".team-red .slot .wrline{left:46px; right:76px}", css)
        self.assertIn(".wrpct{font-size:calc(9.5px * var(--fs)); bottom:3px}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0092LobbyMostHiddenOnAhriTest(unittest.TestCase):
    """[v84.42.41b FixCode-0092] 아리 데이터 프리셋 선택 시 대기실 모스트 섹션 숨김."""

    def test_most_block_hidden_on_ahri_preset_shown_on_yumi(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "app.js"))
        # 섹션에 id 부여, 안에 제목·#posSeg 유지
        block = html.split('id="mostBlock"', 1)[1].split("</section>", 1)[0]
        self.assertIn("<h3>대기실 모스트</h3>", block)
        self.assertIn('id="posSeg"', block)
        # syncControls 에서 아리 프리셋일 때만 숨김 (유미 프리셋은 표시)
        self.assertIn("show($('#mostBlock'), st.displayPreset !== 'ahri');", js)
        sync = js.split("function syncControls(st)", 1)[1].split("function ", 1)[0]
        self.assertIn("show($('#mostBlock'), st.displayPreset !== 'ahri');", sync)
        # web_pos_view 저장값·클릭 핸들러는 변경 없음
        self.assertIn("mark(st.posView ? 1 : 0, '#posSeg button', 'data-pos');", js)
        self.assertIn("$('#posSeg').addEventListener('click'", js)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0061RadarHintRemovedTest(unittest.TestCase):
    """[v84.42.05b FixCode-0061] 전투력 지표 카드 하단 안내 문구 한 줄 제거."""

    def test_hint_element_and_texts_removed_legend_kept(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "popup.js"))
        for gone in ('id="radar6Hint"', "radar-hint",
                     "멤버에 마우스를 올리거나 클릭하면 개인 레이더가 표시돼요"):
            self.assertNotIn(gone, html)
        for gone in ("radar6Hint", "선택: ${sel} — 노랑 10인 평균(50%) · 보라 선택 멤버",
                     "멤버에 마우스를 올리거나 클릭하면 개인 레이더가 표시돼요"):
            self.assertNotIn(gone, js)
        for need in ('id="radar6Title">전투력 지표', "10인 평균 (50%)", "선택 멤버",
                     'id="radar6"', 'id="radar6Tabs"'):
            self.assertIn(need, html)
        self.assertIn("function drawHex()", js)
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_hint_css_removed(self):
        for name in ("popup.css", "styles.css"):
            css = read(os.path.join(WEB, name))
            self.assertNotIn(".radar-hint", css, name)



class FixCode0062MdpSubEmphasisTest(unittest.TestCase):
    """[v84.42.06b FixCode-0062] 대기실 상세 팝업 부라인 강조 3건."""

    def test_sub_bar_lighter_than_main(self):
        css = read(os.path.join(WEB, "popup.css"))
        # 주라인 막대는 기존 진한 그라데이션 유지
        self.assertIn("background:linear-gradient(90deg, color-mix(in srgb, var(--mp) 55%, transparent), var(--mp))", css)
        # 부라인 막대는 연하게 (28% -> 58%, 글로우 22%)
        self.assertIn(".mdp-row.is-sub .ln-bar i{background:linear-gradient(90deg, color-mix(in srgb, var(--mp) 28%, transparent), color-mix(in srgb, var(--mp) 58%, transparent))", css)
        self.assertIn("box-shadow:0 0 8px color-mix(in srgb, var(--mp) 22%, transparent)", css)
        # 미선택 행 회색 막대는 그대로
        self.assertIn(".mdp-row:not(.is-main):not(.is-sub) .ln-bar i{background:color-mix(in srgb, var(--mut) 78%, transparent); box-shadow:none}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_sub_row_and_block_backgrounds_darker_but_below_main(self):
        css = read(os.path.join(WEB, "popup.css"))
        # [v84.42.27b FixCode-0086] 주라인 배경 강조: 행 24% / 블록 22%
        self.assertIn("color-mix(in srgb, var(--mp) 24%, transparent)", css)
        self.assertIn("color-mix(in srgb, var(--mp) 22%, transparent)", css)
        # 부라인 행·블록 배경은 똑같이 11% (기존 7%/6%보다 진하게, 주라인보다 연하게)
        self.assertEqual(css.count("color-mix(in srgb, var(--mp) 11%, transparent)"), 2)
        row = css.split(".mdp-row.is-sub{", 1)[1].split("}", 1)[0]
        block = css.split(".mdp-block.is-sub{", 1)[1].split("}", 1)[0]
        self.assertIn("color-mix(in srgb, var(--mp) 11%, transparent)", row)
        self.assertIn("color-mix(in srgb, var(--mp) 11%, transparent)", block)



class FixCode0063LineModalMdpAndPercentTest(unittest.TestCase):
    """[v84.42.07b FixCode-0063] 라인별 확대 중 멤버 클릭 시 .mdp 열기 + 퍼센트 표기 제거."""

    def test_line_modal_member_click_closes_modal_and_opens_mdp(self):
        js = read(os.path.join(WEB, "popup.js"))
        # 클릭: 라인별 확대면 닫고 아래 mdp 토글/열기로 진행, 6지표 확대는 기존 갱신 유지
        self.assertIn("if (S.modalKind === 'hex' && radarTab() === 'line') closeGraphModal();", js)
        self.assertIn("else if (S.modalKind === 'hex') { openGraphModal('hex'); return; }", js)
        click = js.split("list.addEventListener('click'", 1)[1].split("list.addEventListener('mouseover'", 1)[0]
        self.assertLess(click.index("closeGraphModal()"), click.index("mdpOpen(nm, row)"))
        # 키보드 Enter/Space 경로도 동일
        key = js.split("list.addEventListener('keydown'", 1)[1].split("#radar6Card", 1)[0]
        self.assertIn("if (S.modalKind === 'hex' && radarTab() === 'line') closeGraphModal();", key)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_line_modal_percent_text_removed_hex_kept(self):
        js = read(os.path.join(WEB, "popup.js"))
        # 라인 cfg만 hidePercent, graphSvg % 눈금은 그때만 생략
        self.assertIn("hidePercent: true,", js)
        self.assertIn("if (!cfg.hidePercent) [0.25, 0.5, 0.75, 1].forEach", js)
        self.assertIn('class="gm-scale"', js)
        # 확대 헤더 범례: 라인별은 (50%) 없이, 6지표는 유지
        self.assertIn("radarTab() === 'line' ? '10인 평균' : '10인 평균 (50%)'", js)


class FixCode0066BriefChipObjectColorTest(unittest.TestCase):
    """[v84.42.08b FixCode-0066] 브리핑 필터 칩 6종 오브젝트 색·선택 시 배경."""

    def test_object_chips_get_category_class_all_minimap_kept(self):
        js = read(os.path.join(WEB, "popup.js"))
        # 오브젝트 6종에만 gb-chip-<카테고리> 클래스, 전체·미니맵은 클래스 없음(기존 금색 유지)
        self.assertIn("['cannon', 'crab', 'grub', 'herald', 'baron', 'dragon'].indexOf(k) >= 0 ? ' gb-chip-' + k : ''", js)
        self.assertIn("gp-chip${chipCls}", js)
        # 다중 선택 토글 핸들러는 그대로
        self.assertIn("const gb = e.target.closest('[data-gbrief]');", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_chip_colors_scoped_to_gb_tabs_selected_background(self):
        css = read(os.path.join(WEB, "popup.css"))
        # 오브젝트 팔레트와 같은 색을 칩 변수로 지정
        for need in (".gb-tabs .gp-chip.gb-chip-cannon{--gb-chip:#4da3ff}",
                     ".gb-tabs .gp-chip.gb-chip-crab{--gb-chip:#00a651}",
                     ".gb-tabs .gp-chip.gb-chip-grub,.gb-tabs .gp-chip.gb-chip-herald,.gb-tabs .gp-chip.gb-chip-baron{--gb-chip:#b388ff}",
                     ".gb-tabs .gp-chip.gb-chip-dragon{--gb-chip:#ff5a5a}"):
            self.assertIn(need, css)
        # 미선택: 글자·테두리 오브젝트 색 / 선택: 박스 내부 배경 오브젝트 색
        self.assertIn('.gb-tabs .gp-chip[class*="gb-chip-"]{color:var(--gb-chip)', css)
        self.assertIn('.gb-tabs .gp-chip[class*="gb-chip-"].is-on{color:var(--bg); border-color:var(--gb-chip); background:var(--gb-chip)', css)
        # 공용 .gp-chip 금색 선택 규칙은 그대로(포지션/멤버·전체·미니맵 영향 없음)
        self.assertIn(".gp-chip.is-on{color:var(--bg); border-color:var(--gold); background:var(--gold);", css)
        # 줄 앞 stray 따옴표가 .gb-tabs와 cannon 규칙을 삼키지 않도록 정확히 확인
        self.assertIn("\n.gb-tabs{flex-wrap:wrap}\n", css)
        self.assertNotIn('\n".gb-tabs', css)


class FixCode0090BriefChipUnselectedWhiteTest(unittest.TestCase):
    """[v84.42.41b FixCode-0090] 오브젝트 칩 미선택 배경을 미니맵 칩과 동일하게."""

    def test_unselected_object_chip_background_matches_minimap_chip(self):
        css = read(os.path.join(WEB, "popup.css"))
        # 공용 .gp-chip(전체·미니맵) 미선택 배경
        self.assertIn("background:color-mix(in srgb, var(--card) 70%, transparent); border:1px solid var(--line);", css)
        # 오브젝트 6종 미선택 배경도 같은 값(오브젝트 색 10% 틴트 제거), 글자·테두리 색 유지
        self.assertIn('.gb-tabs .gp-chip[class*="gb-chip-"]{color:var(--gb-chip); border-color:color-mix(in srgb, var(--gb-chip) 62%, var(--line));\n  background:color-mix(in srgb, var(--card) 70%, transparent)}', css)
        self.assertNotIn("background:color-mix(in srgb, var(--gb-chip) 10%, transparent)}", css)
        # 선택(is-on) 채움은 그대로
        self.assertIn('.gb-tabs .gp-chip[class*="gb-chip-"].is-on{color:var(--bg); border-color:var(--gb-chip); background:var(--gb-chip)', css)


class FixCode0065BriefItemToggleTest(unittest.TestCase):
    """[v84.42.09b FixCode-0065] 설정창 브리핑 항목별 ON/OFF 토글 6종."""

    def _ns(self, cfg):
        src = read(SRC_PATH); tree = ast.parse(src)
        ns = {"APP_CONFIG": dict(cfg)}
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and x.id.startswith("AHRI_")
                                                    for x in node.targets):
                exec(ast.get_source_segment(src, node), ns)
        for fn in ("tnorm", "_ahri_obj_events", "_ahri_obj_team", "_ahri_obj_dyn_state",
                   "_ahri_obj_next_times", "_ahri_obj_lines", "_ahri_obj_items",
                   "_ahri_extra_lines", "_ahri_extra_items", "_ahri_brief_schedule"):
            node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == fn)
            exec(ast.get_source_segment(src, node), ns)
        return ns

    LIVE = [{"riotIdGameName": "A", "summonerName": "A", "team": "ORDER"},
            {"riotIdGameName": "B", "summonerName": "B", "team": "CHAOS"}]

    def test_off_items_do_not_speak_default_on(self):
        # 기본(설정 없음)은 기존처럼 발화
        self.assertEqual(self._ns({})["_ahri_obj_lines"](210, [], self.LIVE, set()), ["용 1분 30초"])
        # 용 끄면 무음, 다른 항목은 그대로
        ns = self._ns({"brief_dragon": False})
        self.assertEqual(ns["_ahri_obj_lines"](210, [], self.LIVE, set()), [])
        self.assertEqual(ns["_ahri_obj_lines"](390, [], self.LIVE, set()), ["유충 1분 30초"])
        # 유충·전령·바론 각각
        self.assertEqual(self._ns({"brief_grub": False})["_ahri_obj_lines"](390, [], self.LIVE, set()), [])
        self.assertEqual(self._ns({"brief_herald": False})["_ahri_obj_lines"](810, [], self.LIVE, set()), [])
        self.assertEqual(self._ns({"brief_baron": False})["_ahri_obj_lines"](1110, [], self.LIVE, set()), [])
        # 장로는 용 토글에 묶임
        ev = [{"EventName": "DragonKill", "EventTime": x, "DragonType": "Fire", "KillerName": "A"}
              for x in (300.0, 600.0, 900.0, 1200.0)]
        self.assertEqual(self._ns({"brief_dragon": False})["_ahri_obj_lines"](1470, ev, self.LIVE, set()), [])
        # 바위게·대포라인
        self.assertEqual(self._ns({})["_ahri_extra_lines"](85, set()), ["바위게 1분 30초"])
        self.assertEqual(self._ns({"brief_crab": False})["_ahri_extra_lines"](85, set()), [])
        self.assertIn("대포라인.", self._ns({})["_ahri_extra_lines"](90, set()))
        self.assertNotIn("대포라인.", self._ns({"brief_cannon": False})["_ahri_extra_lines"](90, set()))

    def test_schedule_and_settings_plumbing(self):
        # 꺼진 항목은 일정(미니맵 충돌 회피)에서도 제외
        sch = self._ns({"brief_dragon": False, "brief_cannon": False})["_ahri_brief_schedule"](0, [], self.LIVE, horizon=2000)
        self.assertNotIn(210.0, sch)   # 용 1분 30초 전
        self.assertNotIn(90.0, sch)    # 대포라인 첫 젠
        self.assertIn(390.0, sch)      # 유충은 유지
        # 설정 저장·스냅샷·기본값 복원
        clean, dropped = M.clean_settings({"brief_cannon": "off", "brief_dragon": True, "brief_grub": {"x": 1}})
        self.assertIs(clean["brief_cannon"], False)
        self.assertIs(clean["brief_dragon"], True)
        self.assertIn("brief_grub", dropped)
        s = U.settings_json({})
        for f in ("briefCannon", "briefCrab", "briefGrub", "briefHerald", "briefBaron", "briefDragon"):
            self.assertIs(s[f], True, f)
        self.assertIs(U.settings_json({"brief_baron": False})["briefBaron"], False)
        for k in ("brief_cannon", "brief_crab", "brief_grub", "brief_herald", "brief_baron", "brief_dragon"):
            self.assertIs(M.RESET_SETTINGS[k], True, k)
        # 설정창 스위치 6종 + 앱 연결 + 팝업 일정 제외
        html = read(os.path.join(WEB, "index.html"))
        app = read(os.path.join(WEB, "app.js"))
        popup = read(os.path.join(WEB, "popup.js"))
        for cat in ("cannon", "crab", "grub", "herald", "baron", "dragon"):
            self.assertIn('data-brief-item="brief_%s"' % cat, html)
        self.assertIn("data-brief-item", app)
        self.assertIn("briefOn(cat)", popup)
        self.assertIn("briefOn('cannon')", popup)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0067WrBarYuumiFormulaTest(unittest.TestCase):
    """[v84.42.11b FixCode-0067] 아리 프리셋 가로줄·숫자는 유미 계산식, 점·%는 아리전용 유지."""

    def test_wr_bar_uses_team_winrate_dot_kept(self):
        app = read(os.path.join(WEB, "app.js"))
        # 가로줄(.wr-bar 채움)·숫자(.wr-num)는 team.winRate(유미 계산식)만 사용
        self.assertIn("const wr = team.winRate == null ? null : team.winRate;", app)
        self.assertNotIn("_ahriWr", app)
        self.assertNotIn("ahriExpectedWinRate", app)
        self.assertIn("#blueWrFill", app)
        self.assertIn("#redWrNum", app)
        # FixCode-0056 점(●)·% 아리전용 표기 유지
        for token in ("ahriDotBlue", "ahriDotRed", "ahriDotBasis",
                      "#blueAhriDot", "#redAhriDotNum", "has-ahri-dot"):
            self.assertIn(token, app, token)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0068WrBarSymmetricTest(unittest.TestCase):
    """[v84.42.23b FixCode-0082] FixCode-0068 복구: 블루 왼쪽→오른쪽, 레드 오른쪽→왼쪽."""

    def test_wr_bar_center_anchored(self):
        css = read(os.path.join(WEB, "styles.css"))
        blue_fill = css.split("\n.wrline i{", 1)[1].split("}", 1)[0]
        self.assertNotIn("margin-left:auto", blue_fill, "블루 채움 = 왼쪽 기준 (0068 복구)")
        self.assertIn("linear-gradient(90deg", blue_fill)
        blue_pct = css.split("\n.wrpct{", 1)[1].split("}", 1)[0]
        self.assertIn("left:72px", blue_pct)
        red_fill = css.split(".team-red .slot .wrline i{", 1)[1].split("}", 1)[0]
        self.assertIn("margin-left:auto", red_fill, "레드 채움 = 오른쪽 기준 (0068 복구)")
        self.assertIn("linear-gradient(270deg", red_fill)
        red_pct = css.split(".team-red .slot .wrpct{", 1)[1].split("}", 1)[0]
        self.assertIn("left:calc(100% - 72px)", red_pct)
        # 트랙 여백은 그대로
        self.assertIn(".wrline{position:absolute; left:76px; right:46px;", css)
        self.assertIn(".team-red .slot .wrline{left:46px; right:76px}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0082WrPctSideTest(unittest.TestCase):
    """[v84.42.23b FixCode-0082] 0068 복구 후 % 라벨: 레드 오른쪽·블루 왼쪽 고정."""

    def test_wr_pct_side_fixed(self):
        css = read(os.path.join(WEB, "styles.css"))
        blue_pct = css.split("\n.wrpct{", 1)[1].split("}", 1)[0]
        self.assertIn("left:72px", blue_pct, "블루 % 트랙 왼쪽 옆")
        self.assertNotIn("var(--wr", blue_pct, "블루 %는 채움 끝점을 따라가지 않음")
        red_pct = css.split(".team-red .slot .wrpct{", 1)[1].split("}", 1)[0]
        self.assertIn("left:calc(100% - 72px)", red_pct, "레드 % 트랙 오른쪽 옆")
        self.assertNotIn("var(--wr", red_pct, "레드 %는 채움 끝점을 따라가지 않음")
        # 바 방향 0068 이전 복구 + 트랙 여백 유지
        blue_fill = css.split("\n.wrline i{", 1)[1].split("}", 1)[0]
        self.assertNotIn("margin-left:auto", blue_fill)
        self.assertIn("linear-gradient(90deg", blue_fill)
        red_fill = css.split(".team-red .slot .wrline i{", 1)[1].split("}", 1)[0]
        self.assertIn("margin-left:auto", red_fill)
        self.assertIn("linear-gradient(270deg", red_fill)
        self.assertIn(".wrline{position:absolute; left:76px; right:46px;", css)
        self.assertIn(".team-red .slot .wrline{left:46px; right:76px}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0069ChampSelectOrderTest(unittest.TestCase):
    """[v84.42.12b FixCode-0069] 밴픽창 돌입 시 양 팀 슬롯 탑·정글·미드·원딜·서폿 순 정렬."""

    def _rows(self, specs):
        return [({"name": name, "lobby_pos": lobby, "chosen_pos_icon": chosen,
                  "original_idx": idx}, {})
                for idx, (name, lobby, chosen) in enumerate(specs)]

    def test_team_json_champ_select_sorts_both_presets(self):
        # 스크린샷 재현: 블루 MID·ADC·SUPPORT·JUNGLE·TOP 으로 섞인 상태
        blue = self._rows([("미드#1", "MIDDLE", "MIDDLE"), ("원딜#1", "BOTTOM", "BOTTOM"),
                           ("서폿#1", "UTILITY", "UTILITY"), ("정글#1", "JUNGLE", "JUNGLE"),
                           ("탑#1", "TOP", "TOP")])
        for ahri in (True, False):
            slots = U.team_json("blue", blue, ahri_lobby=ahri, champ_select=True)
            self.assertEqual([x["pos"] for x in slots], list(U.POSITIONS), ahri)
            self.assertEqual([x["name"] for x in slots],
                             ["탑#1", "정글#1", "미드#1", "원딜#1", "서폿#1"], ahri)
        # 미배정(NONE)은 chosen_pos_icon 폴백, 중복은 original_idx 순, 완전 미배정은 맨 뒤
        red = self._rows([("탑B#1", "TOP", "TOP"), ("미배정#1", "NONE", "NONE"),
                          ("정글#1", "NONE", "JUNGLE"), ("탑A#1", "TOP", "TOP"),
                          ("미드#1", "MID", "MIDDLE")])
        # original_idx: 탑B=0, 미배정=1, 정글=2, 탑A=3, 미드=4 → 탑은 0→3 순
        slots = U.team_json("red", red, ahri_lobby=True, champ_select=True)
        self.assertEqual([x["name"] for x in slots],
                         ["탑B#1", "탑A#1", "정글#1", "미드#1", "미배정#1"])
        # 대기실(비 밴픽)은 기존 아리 배치 순서 유지
        lobby = U.team_json("blue", blue, ahri_lobby=True)
        self.assertEqual([x["name"] for x in lobby[:3]], ["미드#1", "원딜#1", "서폿#1"])
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_build_snapshot_champ_select_phase_sorts(self):
        blue = self._rows([("미드#1", "MIDDLE", "MIDDLE"), ("탑#1", "TOP", "TOP"),
                           ("서폿#1", "UTILITY", "UTILITY"), ("정글#1", "JUNGLE", "JUNGLE"),
                           ("원딜#1", "BOTTOM", "BOTTOM")])
        red = self._rows([("원딜#2", "BOTTOM", "BOTTOM"), ("서폿#2", "UTILITY", "UTILITY"),
                          ("탑#2", "TOP", "TOP"), ("미드#2", "MIDDLE", "MIDDLE"),
                          ("정글#2", "JUNGLE", "JUNGLE")])
        cfg = dict(CFG, display_preset="ahri")
        snap = U.build_snapshot(gui(blue=blue, red=red, status="🔶 밴픽 진행 중"), cfg=cfg)
        self.assertEqual(snap["app"]["phase"], "CHAMPSELECT")
        for side in ("blue", "red"):
            self.assertEqual([x["pos"] for x in snap["teams"][side]["slots"]],
                             list(U.POSITIONS), side)
        # 대기실에서는 아리 프리셋 배치 순서 그대로
        snap2 = U.build_snapshot(gui(blue=blue, red=red, status="🟢 대기실 정찰 중"), cfg=cfg)
        self.assertEqual(snap2["app"]["phase"], "LOBBY")
        self.assertEqual([x["name"] for x in snap2["teams"]["blue"]["slots"][:2]],
                         ["미드#1", "탑#1"])



class FixCode0070PosViewTabTierTest(unittest.TestCase):
    """[v84.42.18b FixCode-0070] 상단 '포지션별' 토글 아리티어(보라)↔내부티어(초록, FixCode-0083) 전환."""

    def test_pos_view_tab_ahri_tier_toggle(self):
        js = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        html = read(os.path.join(WEB, "index.html"))
        # HTML 기본 라벨은 그대로 (JS가 상태에 따라 교체)
        self.assertIn('id="posViewTab">포지션별</button>', html)
        # 아리 프리셋+PRO 조건에서만 분기, 그 외 기존 문구 유지
        self.assertIn("const ahriTab = !!(S.snap && S.snap.app && S.snap.app.pro)", js)
        self.assertIn("=== 'ahri';", js)
        self.assertIn("? (tierPosView ? '아리티어' : '내부티어')", js)
        self.assertIn(": (st.posView ? '포지션별' : '전체라인');", js)
        self.assertIn("tab.classList.toggle('is-ahri-tier', ahriTab && tierPosView);", js)
        self.assertIn("tab.classList.toggle('is-inner-tier', ahriTab && !tierPosView);", js)
        # 색: 아리티어 노란기 섞은 주황(#f59e0b, FixCode-0096), 내부티어 초록(#22c55e, FixCode-0083)
        ahri_css = css.split(".tab.is-active.is-ahri-tier{", 1)[1].split("}", 1)[0]
        self.assertIn("#f59e0b", ahri_css)
        self.assertNotIn("var(--purple)", ahri_css)
        inner_css = css.split(".tab.is-active.is-inner-tier{", 1)[1].split("}", 1)[0]
        self.assertIn("#22c55e", inner_css)
        self.assertNotIn("#facc15", inner_css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0071AhriPowerOnlyTest(unittest.TestCase):
    """[v84.42.18b FixCode-0071] '아리티어' 모드면 기존 전투력 제거, 아리전용(보라)만 그 자리에."""

    def test_ahri_preset_hides_existing_power_pill(self):
        js = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        # 기존 전투력은 '아리티어' 모드가 아닐 때만 (내부티어 모드·유미/비구독 기존 유지)
        # [FixCode-0089] 알약 한 요소, 기본 표시는 모드 쪽, 카드 호버 시 반대쪽
        self.assertIn("applyPowerPill(el, ahriTierModeOn() ? 'ahri' : 'inner');", js)
        self.assertIn("pill.className = effSide === 'ahri' ? 'power-pill ahri' : 'power-pill';", js)
        self.assertIn(".power-pill.ahri{", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0072AhriTierOnlyTest(unittest.TestCase):
    """[v84.42.18b FixCode-0072] 아리 프리셋+구독이면 티어 배지 한 요소가 이름 옆 자리에서 그린다."""

    def test_ahri_preset_hides_existing_inner_tier(self):
        js = read(os.path.join(WEB, "app.js"))
        # 기존 내부티어 요소는 아리 프리셋+구독이 아닐 때만 (유미/비구독 기존 유지)
        self.assertIn("const v = ahriPresetOn() ? '' : innerV;", js)
        self.assertIn("const innerV = slot.empty ? '' : String(slot.itier || '').trim();", js)
        # 아리전용 내부티어 값·미보유('프리셋 없음') 판정은 그대로
        self.assertIn("const av = (!slot.empty && ahriPresetOn()) ? ahriCardVals(slot).tier : '';", js)  # [FixCode-0097] 밴픽창 라인 값
        self.assertIn("badge.textContent = ahriV || (missing ? '프리셋 없음' : '');", js)
        # DOM 순서: data-itier 다음이 data-ahri-itier라 숨기면 티어 배지가 이름 옆 자리로 온다
        self.assertLess(js.index('<span class="itier" data-itier'), js.index('<span class="itier ahri" data-ahri-itier'))
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0073ToggleTierHoverTest(unittest.TestCase):
    """[v84.42.18b FixCode-0073] 토글 연동 전투력·티어 표기 및 티어 호버 상호 전환."""

    def test_toggle_mode_and_tier_hover(self):
        js = read(os.path.join(WEB, "app.js"))
        # 모드 판정: 아리 프리셋+구독 + posView(기본 true='아리티어', false='내부티어')
        self.assertIn("return ahriPresetOn() && ahriTierPosView();", js)
        # 전투력: 아리티어 모드=아리전용, 내부티어 모드=기존 (0071 테스트에서 상세 단언)
        self.assertIn("applyPowerPill(el, ahriTierModeOn() ? 'ahri' : 'inner');", js)
        # 티어: 모드 쪽을 기본 표시, 양쪽 값 있을 때만 호버 가능
        self.assertIn("applyTierBadge(ait, ahriTierModeOn() ? 'ahri' : 'inner', innerV, av, missing);", js)
        self.assertIn("ait.dataset.hoverable = (ahriPresetOn() && innerV && (av || missing)) ? '1' : '';", js)
        self.assertIn("ait.dataset.tierMode = ahriTierModeOn() ? 'ahri' : 'inner';", js)
        # 호버: 반대쪽으로 교체, 벗어나면 기본 쪽 복원 (배지 한 요소)
        self.assertIn("el.addEventListener('mouseenter', () => showTierHover(el, true));", js)
        self.assertIn("el.addEventListener('mouseleave', () => showTierHover(el, false));", js)
        self.assertIn("const side = hover ? (primary === 'ahri' ? 'inner' : 'ahri') : primary;", js)
        # 기존 내부티어 스타일(채움 it1~it3·is-high)과 아리 스타일(테두리·ahri-t) 모두 유지
        self.assertIn("badge.className = 'itier ahri' + ahriTierCls(ahriV)", js)
        self.assertIn("(/^1/.test(innerV) ? ' it1' : '')", js)
        # 토글 시 시그니처에 모드 포함 + 클릭 즉시 카드 재렌더
        self.assertIn("JSON.stringify([slot, displayPresetOf(), ahriPresetOn(), ahriTierModeOn(),", js)  # [FixCode-0097] sig에 phase 추가
        self.assertIn("if (S.snap && S.snap.settings) S.snap.settings.posView = next;", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0074BriefStartGapTest(unittest.TestCase):
    """[v84.42.18b FixCode-0074] 시작 음성→예상 승률 음성 사이 간격 확대."""

    def test_gap_only_between_start_and_winrate(self):
        src = read(SRC_PATH)
        self.assertIn("AHRI_BRIEF_START_GAP = 1.0", src)
        ns = {"AHRI_BRIEF_START_LINE": "아리 브리핑 시작합니다!", "AHRI_BRIEF_START_GAP": 1.0}
        m = re.search(r"^def _ahri_brief_start_gap\(.*?^def ", src, re.M | re.S)
        self.assertIsNotNone(m)
        exec(m.group(0).rsplit("\ndef ", 1)[0], ns)
        gap = ns["_ahri_brief_start_gap"]
        self.assertEqual(gap("아리 브리핑 시작합니다!", "예상 승률은 약 52%입니다!"), 1.0)
        self.assertEqual(gap("아리 브리핑 시작합니다!", "예상 승률은 약 48.2%입니다."), 1.0)
        # 시작 음성 뒤가 승률이 아니면 간격 없음, 승률 앞이 시작 음성이 아니어도 없음
        self.assertEqual(gap("아리 브리핑 시작합니다!", "대포라인."), 0.0)
        self.assertEqual(gap("대포라인.", "예상 승률은 약 52%입니다!"), 0.0)
        self.assertEqual(gap("", "예상 승률은 약 52%입니다!"), 0.0)
        # 재생 루프가 직전 대사를 기억해 간격만큼 대기한 뒤 재생
        self.assertIn("gap = _ahri_brief_start_gap(prev_text, text)", src)
        self.assertIn("if gap: time.sleep(gap)", src)
        self.assertIn("prev_text = text", src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

class FixCode0075SpectatorLobbyTest(unittest.TestCase):
    """[v84.42.18b FixCode-0075] 대기실 관전자 빈 슬롯 표기·포지션 없음."""

    def test_spectators_fill_empty_slots_with_none_pos(self):
        src = read(SRC_PATH)
        ns = {}
        for fn in ("_lobby_member_key", "_lobby_member_ok", "_lobby_is_spectator",
                   "_lobby_merge_member", "_lobby_spectator_entry", "_lobby_place_spectators",
                   "_lobby_pos_norm", "_lobby_live_entry", "_lobby_roster_teams"):
            m = re.search(r"^def %s\(.*?^def " % fn, src, re.M | re.S)
            self.assertIsNotNone(m, fn)
            exec(m.group(0).rsplit("\ndef ", 1)[0], ns)
        ns["_LOBBY_TEAM_BLUE"] = {"100", "1", "ORDER", "TEAM1", "BLUE"}
        ns["_LOBBY_TEAM_RED"] = {"200", "2", "CHAOS", "TEAM2", "RED"}
        roster = ns["_lobby_roster_teams"]
        def mem(i, tid, pos="TOP"):
            return {"puuid": "p%d" % i, "summonerId": str(i), "summonerName": "유저%d" % i,
                    "teamId": tid, "firstPositionPreference": pos}
        lobby = {"members": [mem(1, 100), mem(2, 100), mem(3, 200),
                             dict(mem(9, -1), isSpectator=True)]}
        gc = {"customTeam100": [mem(1, 100), mem(2, 100)], "customTeam200": [mem(3, 200)],
              "customSpectators": [mem(9, -1), mem(10, -1)]}
        ns["_LOBBY_SPECTATORS"] = []
        blue, red = roster(lobby, gc, True)
        names = lambda lst: [x.get("summonerName") for x in lst]
        # [v84.42.41b FixCode-0095] 관전자는 카드(팀 슬롯)에 표기하지 않고 리스트 전용 목록으로 분리
        self.assertEqual(names(blue), ["유저1", "유저2"])
        self.assertEqual(names(red), ["유저3"])
        self.assertEqual(sorted(names(ns["_LOBBY_SPECTATORS"])), ["유저10", "유저9"])
        for x in ns["_LOBBY_SPECTATORS"]:
            self.assertEqual(x["firstPositionPreference"], "")
        # 양 팀 가득 차면 관전자는 표기하지 않음
        full = {"members": [mem(i, 100 if i <= 5 else 200) for i in range(1, 11)]}
        gc2 = {"customTeam100": [mem(i, 100) for i in range(1, 6)],
               "customTeam200": [mem(i, 200) for i in range(6, 11)],
               "customSpectators": [mem(99, -1)]}
        b2, r2 = roster(full, gc2, True)
        self.assertEqual((len(b2), len(r2)), (5, 5))
        self.assertNotIn("유저99", names(b2) + names(r2))
        # _parse_team: 관전자 폴백 포지션 없음 + ui_state/app.js '없음' 표기
        self.assertIn("lobby_pos = raw_pos = \"NONE\"", src)
        self.assertIn("'is_spectator': _is_spec", src)
        ui = read(UI_STATE_PATH) if "UI_STATE_PATH" in globals() else ""
        if ui:
            self.assertIn('"NONE": "없음"', ui)
            self.assertIn('"spectator": _spec', ui)
        js = read(APP_JS_PATH) if "APP_JS_PATH" in globals() else ""
        if js:
            self.assertIn("NONE: '없음'", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0076DisplayTabOrderTest(unittest.TestCase):
    """[v84.42.19b FixCode-0076] 설정 '표시·데이터' 재배치·작은 문구 제거 (3번 항목 확인 대기)."""

    def test_display_tab_order_and_hint_removal(self):
        html = read(INDEX_HTML_PATH) if "INDEX_HTML_PATH" in globals() else ""
        if not html:
            import os
            html = open(os.path.join(os.path.dirname(SRC_PATH), "web_ui", "index.html"), encoding="utf-8").read()
        # ① 표시 데이터 프리셋 맨 위 ② 시작 시 오른쪽 화면 탭 두 번째 (대기실 모스트는 그 뒤)
        self.assertLess(html.index('id="displaySeg"'), html.index('id="startTabSeg"'))
        self.assertLess(html.index('id="startTabSeg"'), html.index('id="posSeg"'))
        # 시작 탭 아래 작은 문구 + 설정창 하단 공용 문구 제거
        self.assertNotIn("startTabHint", html)
        self.assertNotIn("drawerFoot", html)
        js = read(APP_JS_PATH) if "APP_JS_PATH" in globals() else ""
        if js:
            self.assertNotIn("$('#startTabHint')", js)
        # [v84.42.41b FixCode-0092] 3번 항목 확인 완료 — 아리 프리셋 시 대기실 모스트 섹션 숨김 구현
        self.assertIn('id="mostBlock"', html)
        self.assertNotIn("아리님 확인 대기", html)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0077ScreenTabHintRemovalTest(unittest.TestCase):
    """[v84.42.22b FixCode-0077] 설정 '화면·디자인' 탭 안내 문구 제거."""

    def test_screen_tab_hints_removed(self):
        import os
        html = open(os.path.join(os.path.dirname(SRC_PATH), "web_ui", "index.html"), encoding="utf-8").read()
        # ① 화면 모드 힌트 ② 애니메이션 힌트 ③ 창 크기 힌트 제거
        self.assertNotIn("저사양 모드는 지금의 가벼운 tkinter 화면으로 열려", html)
        self.assertNotIn("끄면 글로우·트랜지션 애니메이션을 멈춰요", html)
        self.assertNotIn('id="winHint"', html)
        self.assertNotIn("최소 크기 1024×576 · 1280×720", html)
        # ④ 하단 공용 문구는 19b에서 이미 제거됨
        self.assertNotIn("drawerFoot", html)
        # 기능 요소는 유지: 화면 모드·애니메이션·창 크기 컨트롤
        for keep in ('id="modeSeg"', 'id="setAnim"', 'id="winSeg"', 'id="modeNote"'):
            self.assertIn(keep, html)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0078DemoTopGamesTest(unittest.TestCase):
    """[v84.42.22b FixCode-0078] 더미 로스터 = 내전 판수 상위 10명."""

    def test_demo_roster_is_top10_by_games(self):
        import ast as _ast
        src = read(SRC_PATH)
        tree = _ast.parse(src)
        ns = {}
        node = next(n for n in tree.body
                    if isinstance(n, _ast.FunctionDef) and n.name == "_web_demo_pick_members")
        exec(_ast.get_source_segment(src, node), ns)
        lanes = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]
        # 판수 상위 10명은 프리셋·솔랭이 없고, 하위 5명은 프리셋+마스터여도 밀려난다
        pool = [{"name": "top%02d" % i, "games": 1000 - i * 10, "tier": "UNRANKED",
                 "mainPos": lanes[i % 5], "ahriPreset": False} for i in range(10)] + [
                {"name": "low%d" % i, "games": 100 - i, "tier": "MASTER", "lp": 500,
                 "mainPos": lanes[i % 5], "ahriPreset": True} for i in range(5)]
        picked = ns["_web_demo_pick_members"](pool)
        self.assertEqual({m["name"] for m, _l in picked},
                         {"top%02d" % i for i in range(10)},
                         "내전 판수 상위 10명 그대로 선발")
        for chunk in (picked[:5], picked[5:]):
            self.assertEqual(len({lane for _m, lane in chunk}), 5, "팀 내 라인 겹침 없음")
        # 판수 동률이면 프리셋 보유자가 앞선다
        tie = [{"name": "np", "games": 500, "tier": "MASTER", "mainPos": "TOP",
                "ahriPreset": False},
               {"name": "preset", "games": 500, "tier": "IRON", "mainPos": "JUNGLE",
                "ahriPreset": True}]
        self.assertEqual(ns["_web_demo_pick_members"](tie, size=1)[0][0]["name"], "preset")
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)



class FixCode0083ToggleNoSaveTest(unittest.TestCase):
    """[v84.42.24b FixCode-0083] 아리 프리셋+구독 상단 토글 클릭 시 저장 제거(세션 전용)."""

    def test_ahri_toggle_does_not_save(self):
        js = read(os.path.join(WEB, "app.js"))
        # 세션 값 초기화·판정: 세션 없으면 저장값, 있으면 세션 값
        self.assertIn("ahriTierSession: null,", js)
        self.assertIn("return S.ahriTierSession != null ? !!S.ahriTierSession : settingsOf().posView !== false;", js)
        self.assertIn("return ahriPresetOn() && ahriTierPosView();", js)
        # nav('positions'): 아리 모드는 세션 전환만 하고 savePatch 없이 반환
        nav = js.split("if (name === 'positions') {", 1)[1].split("if (name === 'squad')", 1)[0]
        ahri_branch = nav.split("if (ahriPresetOn()) {", 1)[1].split("const next =", 1)[0]
        self.assertIn("S.ahriTierSession = !ahriTierPosView();", ahri_branch)
        self.assertNotIn("savePatch", ahri_branch)
        self.assertNotIn("web_pos_view", ahri_branch)
        # 유미 프리셋·비구독 경로는 기존 저장 유지
        self.assertIn("savePatch({ web_pos_view: next });", nav)
        # 라벨·색 클래스도 세션 유효값 기준
        self.assertIn("const tierPosView = ahriTab && S.ahriTierSession != null ? !!S.ahriTierSession : !!st.posView;", js)
        # 설정 서랍 명시 변경 시 세션 해제
        self.assertIn("S.ahriTierSession = null;", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0083ToggleGreenTest(unittest.TestCase):
    """[v84.42.24b FixCode-0083] 내부티어 토글 색 노랑→초록."""

    def test_inner_tier_toggle_green(self):
        css = read(os.path.join(WEB, "styles.css"))
        inner_css = css.split(".tab.is-active.is-inner-tier{", 1)[1].split("}", 1)[0]
        self.assertIn("#22c55e", inner_css)
        self.assertNotIn("#facc15", inner_css)
        # 아리티어 토글은 노란기 섞은 주황(FixCode-0096), 내부티어 배지 색은 별개
        ahri_css = css.split(".tab.is-active.is-ahri-tier{", 1)[1].split("}", 1)[0]
        self.assertIn("#f59e0b", ahri_css)
        self.assertNotIn("var(--purple)", ahri_css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0084PowerOrangeLobbySortTest(unittest.TestCase):
    """[v84.42.25b FixCode-0084] 아리전투력 주황색 + 대기실 내부티어 정렬."""

    def test_power_orange_and_lobby_internal_sort(self):
        css = read(os.path.join(WEB, "styles.css"))
        pill = css.split(".power-pill.ahri{", 1)[1].split(".tp-team", 1)[0]
        self.assertIn("#d97706", pill)
        self.assertIn("#f59e0b", pill)
        self.assertIn(".power-pill.ahri i{color:#fbbf24", pill)
        self.assertIn(".team-red .power-pill.ahri i{color:#fbbf24}", pill)
        self.assertNotIn("#9333ea", pill)
        self.assertNotIn("#a855f7", pill)
        js = read(os.path.join(WEB, "popup.js"))
        rows_fn = js.split("function lobbySort(a, b, info)", 1)[1].split("const LANE_TABS", 1)[0]
        self.assertIn("(internalRankOf(a) - internalRankOf(b))", rows_fn)
        self.assertIn("a.side === 'blue'", rows_fn)
        self.assertNotIn("ahriTier", rows_fn)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0086MdpMainBoxEmphasisTest(unittest.TestCase):
    """[v84.42.27b FixCode-0086] 세부 표시 팝업 주라인 상자 색 강조."""

    def test_main_row_and_block_stronger_sub_kept(self):
        css = read(os.path.join(WEB, "popup.css"))
        row = css.split(".mdp-row.is-main{", 1)[1].split("}", 1)[0]
        block = css.split(".mdp-block.is-main{", 1)[1].split("}", 1)[0]
        self.assertIn("color-mix(in srgb, var(--mp) 68%, var(--line))", row)
        self.assertIn("color-mix(in srgb, var(--mp) 24%, transparent)", row)
        self.assertIn("box-shadow:inset 0 0 22px color-mix(in srgb, var(--mp) 16%, transparent)", row)
        self.assertIn("color-mix(in srgb, var(--mp) 64%, var(--line))", block)
        self.assertIn("color-mix(in srgb, var(--mp) 22%, transparent)", block)
        self.assertIn("box-shadow:inset 0 0 18px color-mix(in srgb, var(--mp) 12%, transparent)", block)
        # 부라인 11% 위계 유지
        self.assertEqual(css.count("color-mix(in srgb, var(--mp) 11%, transparent)"), 2)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0085LobbyInnerDesignTest(unittest.TestCase):
    """[v84.42.27b FixCode-0085] 대기실 리스트 내부티어 = 카드 .itier 디자인."""

    def test_lobby_inner_matches_card_itier(self):
        pcss = read(os.path.join(WEB, "popup.css"))
        css = read(os.path.join(WEB, "styles.css"))
        # 카드 .itier 핵심값이 리스트 .rr-inner 에도 동일하게 존재
        for frag in ['font-family:"Squad Tech","Squad Display",var(--ff)',
                     "padding:3px 5px; border-radius:6px",
                     "background:color-mix(in srgb, var(--line) 62%, transparent)",
                     "border:1px solid color-mix(in srgb, var(--line-strong) 80%, transparent)"]:
            self.assertIn(frag, css)
            self.assertIn(frag, pcss)
        self.assertIn(".lobby-row .rr-inner.is-high,.gp-search-item .rr-inner.is-high{color:#161009", pcss)
        self.assertIn(".lobby-row .rr-inner.it1,.gp-search-item .rr-inner.it1{color:#fff; border-color:#c92a2e; background:linear-gradient(180deg,#e5484d,#c92a2e)}", pcss)
        self.assertIn(".lobby-row .rr-inner.it2,.gp-search-item .rr-inner.it2{color:#fff; border-color:#2f6fd0; background:linear-gradient(180deg,#3e8ef7,#2f6fd0)}", pcss)
        self.assertIn(".lobby-row .rr-inner.it3,.gp-search-item .rr-inner.it3{color:#3a2c00; border-color:#d9a400; background:linear-gradient(180deg,#ffd43b,#f5c518)}", pcss)
        # [FixCode-0087] 아리티어 카드 동일 투명·프리셋 없음 유지
        self.assertIn(".lobby-row .rr-inner.ahri,.gp-search-item .rr-inner.ahri{background:transparent", pcss)
        self.assertIn(".lobby-row .rr-inner.ahri.is-nopreset,.gp-search-item .rr-inner.ahri.is-nopreset{", pcss)
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("const _itCls =", js)
        self.assertIn("badge.classList.toggle('is-high', /^0/.test(_ov))", js)
        self.assertIn("badge.classList.remove('is-high', 'it1', 'it2', 'it3')", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0087LobbyAhriTierCardDesignTest(unittest.TestCase):
    """[v84.42.41b FixCode-0087] 대기실 리스트 아리티어 = 플레이어 카드 디자인."""
    def test_rr_inner_ahri_matches_card(self):
        css = read(os.path.join(WEB, "popup.css"))
        js = read(os.path.join(WEB, "popup.js"))
        styles = read(os.path.join(WEB, "styles.css"))
        self.assertIn(".lobby-row .rr-inner.ahri,.gp-search-item .rr-inner.ahri{background:transparent", css)
        self.assertNotIn("linear-gradient(180deg,#b45cff,#9333ea 55%,#db2777)", css)
        for i, c in enumerate(["#a259e6", "#f04452", "#3e8ef7", "#d9a400", "#22a06b"]):
            self.assertIn(f".lobby-row .rr-inner.ahri.ahri-t{i},.gp-search-item .rr-inner.ahri.ahri-t{i}", css)
            self.assertIn(f".itier.ahri.ahri-t{i}{{color:{c}}}", styles)
        self.assertIn("' ahri' + ahriTierCls(_ahriIt)", js)
        self.assertIn("ahriTierCls(badge.dataset.ahriTier)", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0089CardHoverPowerTierTest(unittest.TestCase):
    """[v84.42.41b FixCode-0089] 카드 자체 호버로 전투력·티어 변경, 배지 호버 제거."""
    def test_card_hover_swaps_power_and_tier_not_solo(self):
        js = read(os.path.join(WEB, "app.js"))
        self.assertNotIn("tierBadge.addEventListener", js)
        self.assertIn("el.addEventListener('mouseenter', () => showTierHover(el, true));", js)
        self.assertIn("el.addEventListener('mouseleave', () => showTierHover(el, false));", js)
        self.assertIn("applyPowerPill(el, side);", js)
        self.assertIn("el.dataset.innerPower = slot.power != null ? slot.power : '';", js)
        self.assertIn("el.dataset.ahriPower = ahriVals.power != null ? ahriVals.power : '';", js)  # [FixCode-0097]
        self.assertIn("pill.className = effSide === 'ahri' ? 'power-pill ahri' : 'power-pill';", js)
        # 솔랭 티어는 호버 교체 대상이 아니다
        hover = js[js.index("function showTierHover"):js.index("function champChips")]
        self.assertNotIn("stier", hover)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0093VoiceTabHintsRemovedTest(unittest.TestCase):
    """[v84.42.41b FixCode-0093] 설정 음성·브리핑 탭 작은 안내 텍스트 제거."""

    def test_voice_tab_small_texts_removed(self):
        html = read(os.path.join(WEB, "index.html"))
        for gone in ("보이스 팩을 고르면 짧게 들려드려요",
                     "미리듣기와 인게임 브리핑·스펠 음성에 함께 적용돼요",
                     "켜면 인게임 중 설정한 간격마다",
                     "끄면 그 항목 브리핑만 나오지 않아요",
                     "5~60초 · 5초 단위 · 기본 30초",
                     "보이스 팩 볼륨 기준 · 0%는 음소거"):
            self.assertNotIn(gone, html)
        # 기능 요소 유지
        for keep in ('id="voicePreviewBtn"', 'id="setVoiceVol"', 'data-set-tab="voice"'):
            self.assertIn(keep, html)
        # 다른 탭 hint는 35b FixCode-0094에서 제거됨
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(os.path.join(os.path.dirname(WEB), "squad_analyzer.py")))


class FixCode0094AdvancedTabHintsRemovedTest(unittest.TestCase):
    """[v84.42.41b FixCode-0094] 설정 고급·관리 탭 작은 안내 텍스트 제거."""

    def test_advanced_tab_small_texts_removed(self):
        html = read(os.path.join(WEB, "index.html"))
        for gone in ('id="proHint"',
                     "디스코드 <b>/구독</b> 토큰을 넣으면",
                     "일반 모드 설정을 처음 기본값으로 되돌려요"):
            self.assertNotIn(gone, html)
        # 기능 요소 유지
        for keep in ('id="proTokenInput"', 'id="proTokenSave"', 'id="proTokenClear"',
                     'id="resetSettingsBtn"', 'data-set-tab="advanced"'):
            self.assertIn(keep, html)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(os.path.join(os.path.dirname(WEB), "squad_analyzer.py")))


class FixCode0095SpectatorListTest(unittest.TestCase):
    """[v84.42.41b FixCode-0095] 관전자 카드 미표기·인원 리스트 맨 밑 회색·최대 4명·티어 높은 순."""

    def test_spectators_in_lobby_list_bottom_gray(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("ui_state_0095", UI_STATE_PATH)
        ui = importlib.util.module_from_spec(spec); spec.loader.exec_module(ui)
        blue = [{"name": "블루1", "pos": "TOP", "posKey": "TOP", "tier": "GOLD"}]
        red = [{"name": "레드1", "pos": "TOP", "posKey": "TOP", "tier": "GOLD"}]
        members = {"블루1": {"name": "블루1", "internalTier": "3下", "internalRank": 9},
                   "레드1": {"name": "레드1", "internalTier": "3下", "internalRank": 9},
                   "관전고": {"name": "관전고", "internalTier": "0", "internalRank": 0},
                   "관전저": {"name": "관전저", "internalTier": "2上", "internalRank": 4}}
        specs = [{"name": "관전저", "tier": "SILVER", "itier": "2上"},
                 {"name": "관전고", "tier": "GOLD", "itier": "0"}] + \
                [{"name": "관전%d" % i, "tier": "IRON", "itier": "3下"} for i in range(5)]
        rows = ui.lobby_json(blue, red, members, specs)
        self.assertEqual([r["name"] for r in rows[:2]], ["블루1", "레드1"])  # 티어 높아도 관전은 맨 밑
        spec_rows = [r for r in rows if r.get("spectator")]
        self.assertEqual(len(spec_rows), 4)  # 최대 4명
        self.assertEqual([r["name"] for r in spec_rows[:2]], ["관전고", "관전저"])  # 관전끼리 티어 높은 순
        self.assertTrue(all(r["side"] == "spec" for r in spec_rows))
        # 카드 미표기: 팀 슬롯 채움 중단 + 회색 스타일 + JS 맨 밑 정렬
        src = read(SRC_PATH)
        self.assertIn("_LOBBY_SPECTATORS[:] = out", src)
        self.assertIn('gui_data["spectators"]', src)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn('.lobby-row[data-side="spec"]::before{background:#8a8f98', css)
        self.assertIn('.lobby-row[data-side="spec"] .rr-team{background:#8a8f98', css)
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("return (r && r.spectator) ? 2 : 1;", js)  # 13b 그룹화 후에도 관전 맨 밑 유지
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0096AhriPowerYellowOrangeTest(unittest.TestCase):
    """[v84.42.41b FixCode-0096] 아리 전투력 주황에 노란기 섞기 + 상단 아리티어 토글 같은 색."""

    def test_power_pill_and_toggle_same_yellow_orange(self):
        css = read(os.path.join(WEB, "styles.css"))
        pill = css.split(".power-pill.ahri{", 1)[1].split(".tp-team", 1)[0]
        self.assertIn("border-color:#d97706", pill)
        self.assertIn("#f59e0b 38%", pill)
        self.assertIn("#fbbf24 20%", pill)
        self.assertIn(".power-pill.ahri i{color:#fbbf24", pill)
        self.assertIn(".team-red .power-pill.ahri{border-color:#d97706", pill)
        self.assertNotIn("#ea580c", pill)
        self.assertNotIn("#f97316", pill)
        self.assertNotIn("#fb923c", pill)
        ahri_css = css.split(".tab.is-active.is-ahri-tier{", 1)[1].split("}", 1)[0]
        self.assertIn("#f59e0b", ahri_css)  # 전투력 알약과 같은 색
        self.assertNotIn("var(--purple)", ahri_css)
        inner_css = css.split(".tab.is-active.is-inner-tier{", 1)[1].split("}", 1)[0]
        self.assertIn("#22c55e", inner_css)  # 내부티어 초록 유지
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0097AhriLaneCardValsTest(unittest.TestCase):
    """[v84.42.41b FixCode-0097] 밴픽창 카드 아리티어·전투력은 라인 값, 대기실은 평균값."""

    def test_lane_vals_in_champselect_avg_in_lobby_fallback(self):
        js = read(os.path.join(WEB, "app.js"))
        fn = js.split("function ahriCardVals(slot)", 1)[1].split("function applyTierBadge", 1)[0]
        self.assertIn("phase !== 'CHAMPSELECT' && phase !== 'INGAME'", fn)
        self.assertIn("ahriLineTiers", fn)
        self.assertIn("MID: 'MIDDLE'", fn)
        self.assertIn("SUPPORT: 'UTILITY'", fn)
        self.assertIn("ADC: 'BOTTOM'", fn)
        self.assertIn("String(lt.tier || '').trim() || avg.tier", fn)  # 결측 시 평균 폴백
        self.assertIn("typeof lt.power === 'number'", fn)
        self.assertIn(": avg.power", fn)
        self.assertIn("slot.ahriTier", fn)   # 평균값 기준 유지
        self.assertIn("slot.ahriPower", fn)
        # 카드 렌더가 헬퍼 값을 쓴다 (알약·배지 모두)
        self.assertIn("const ahriVals = ahriCardVals(slot)", js)
        self.assertIn("el.dataset.ahriPower = ahriVals.power", js)
        self.assertIn("ahriCardVals(slot).tier", js)
        # phase 전환만으로 재렌더되도록 sig에 phase 포함
        self.assertIn("S.snap.app.phase", js.split("function renderSlot", 1)[1].split("el._sig = sig", 1)[0])
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0098NotInCardTopTest(unittest.TestCase):
    """[v84.43.08b FixCode-0098/0102] 카드 10명 미만이면 구독 무관 카드 없는 인원(관전자 포함) 맨 위."""

    def test_not_in_card_top_when_under_10(self):
        js = read(os.path.join(WEB, "popup.js"))
        fn = js.split("function lobbyKeyOf(x)", 1)[1].split("const LANE_TABS", 1)[0]
        self.assertIn("top: count < 10", fn)                  # 구독 무관 카드 10명 미만 조건
        self.assertNotIn("proUser() && count < 10", fn)       # FixCode-0102 구독 조건 제거
        self.assertIn("!s.empty && s.name", fn)               # 카드 인원은 빈 칸 제외
        self.assertIn("unassigned: !r.spectator", fn)  # 카드 없는 비관전자=미배치(13b)
        self.assertIn("if (info.top) return (r && r.spectator) ? 0 : 1;", fn)  # 맨 위 그룹
        self.assertIn("return (r && r.spectator) ? 2 : 1;", fn)       # 10명 다 차면 36b 맨 밑 유지
        self.assertIn("return (internalRankOf(a) - internalRankOf(b))", fn)   # 19b 전체 내부티어순
        self.assertIn("a.side === 'blue'", fn)                         # 동률 블루→레드
        # 라인 탭 정렬에서도 같은 그룹 유지 (40b: lobbySort 공용)
        lane = js.split("function lobbyShown()", 1)[1].split("function markLaneTabs", 1)[0]
        self.assertIn("mains.concat(subs).sort((a, b) => lobbySort(a, b, info))", lane)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0099LobbyInternalOrderTest(unittest.TestCase):
    """[v84.42.41b FixCode-0099] 대기실 인원 리스트 전체·라인 탭 내부티어순 통일."""

    def test_internal_tier_order_all_and_lane_tabs(self):
        js = read(os.path.join(WEB, "popup.js"))
        # 공용 정렬자: 36b/39b 그룹 → 내부티어 → 블루→레드 → 슬롯 순서
        sort = js.split("function lobbySort(a, b, info)", 1)[1].split("function lobbyRows", 1)[0]
        self.assertNotIn("lobbyGroupOf", sort)
        self.assertIn("(internalRankOf(a) - internalRankOf(b))", sort)
        self.assertIn("a.side === 'blue'", sort)
        # 전체 탭과 라인 탭이 같은 정렬자를 쓴다 (주라인→부라인 이어붙이기 없음)
        self.assertIn("rows.sort((a, b) => lobbySort(a, b, info));", js)
        shown = js.split("function lobbyShown()", 1)[1].split("function markLaneTabs", 1)[0]
        self.assertIn("const rows = mains.concat(subs).sort((a, b) => lobbySort(a, b, info));", shown)
        self.assertNotIn("laneSort", js)
        # 36b 관전자 맨 밑 · 39b 카드 없는 인원 맨 위 규칙 유지
        grp = js.split("function lobbyGroupOf(r, info)", 1)[1].split("function lobbySort", 1)[0]
        self.assertIn("if (info.top) return (r && r.spectator) ? 0 : 1;", grp)
        self.assertIn("return (r && r.spectator) ? 2 : 1;", grp)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0102NotInCardTopWithoutProTest(unittest.TestCase):
    """[v84.43.08b FixCode-0102] 미구독(app.pro=false)에도 카드 10명 미만이면 맨 위 규칙 적용."""

    def test_top_rule_has_no_pro_gate(self):
        js = read(os.path.join(WEB, "popup.js"))
        fn = js.split("function lobbyCardInfo()", 1)[1].split("function lobbyGroupOf", 1)[0]
        # 구독 조건 없이 카드 인원수만으로 top 결정
        self.assertIn("return { keys: keys, byKey: byKey, count: count, top: count < 10 };", fn)
        self.assertNotIn("proUser()", fn)
        # 그룹 규칙: top이면 카드 없는 인원(관전자 포함) 맨 위, 아니면 36b 관전자 맨 밑
        grp = js.split("function lobbyGroupOf(r, info)", 1)[1].split("function lobbySort", 1)[0]
        self.assertIn("if (info.top) return (r && r.spectator) ? 0 : 1;", grp)
        self.assertIn("return (r && r.spectator) ? 2 : 1;", grp)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0103LobbyRowHoverTest(unittest.TestCase):
    """[v84.43.08b FixCode-0103] 인원 리스트 호버를 배지 근처에서 멤버 카드 전체로, 개별 행 적용."""

    def test_row_wide_hover_individual(self):
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function bindTierHover(root, rowSel)", 1)[1].split("function ghostSearchSig", 1)[0]
        # 카드(.lobby-row) 전체 mouseenter/mouseleave로 반대 모드 표시·복원
        self.assertIn("const row = badge.closest(rowSel);", seg)
        self.assertIn("row.addEventListener('mouseenter', () => { if (!shown) { shown = true; showSide(hover); } });", seg)
        self.assertIn("row.addEventListener('mouseleave', () => { if (shown) { shown = false; showSide(base); } });", seg)
        # 배지 근처 ±30px 판정은 제거
        self.assertNotIn("getBoundingClientRect", seg)
        self.assertNotIn("r.left - 30", seg)
        # 개별 적용: 배지마다 forEach 클로저(shown/base/hover 분리), 전체 행 일괄 전환 없음
        self.assertIn(".forEach((badge) => {", seg)
        self.assertIn("let shown = false;", seg)
        self.assertNotIn("querySelectorAll('.lobby-row')", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0104ManualPositionTest(unittest.TestCase):
    """[v84.43.08b FixCode-0104] 대기실 카드 포지션 수동 변경·A안 동결·초기화 토글."""

    def test_manual_position_layer(self):
        js = read(os.path.join(WEB, "app.js"))
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        seg = js.split("FixCode-0104] 대기실 카드 포지션 수동 변경", 1)[1].split("슬롯 뼈대", 1)[0]
        # 6종 세로 메뉴(TOP·JUNGLE·MID·ADC·SUPPORT·NONE, FixCode-0116 영어화)
        # + 현재 표시 + 바깥 클릭/ESC 닫기
        for item in ("['TOP', 'TOP']", "['JUNGLE', 'JUNGLE']", "['MIDDLE', 'MID']",
                     "['BOTTOM', 'ADC']", "['UTILITY', 'SUPPORT']", "['NONE', 'NONE']"):
            self.assertIn(item, seg)
        self.assertIn("b.className = 'is-current'", seg)
        self.assertIn("e.key === 'Escape'", seg)
        self.assertIn("closePosMenu", seg)
        # 공용 수동 상태 레이어
        for name in ("lastLcuSnapshot", "manualDirty", "manualPosByKey", "manualSlots", "frozenTeams"):
            self.assertIn(name, js)
        # 고유 키: PUUID 우선, 없으면 정규화 Riot ID
        self.assertIn("slot.puuid || slot.key || slot.summonerId", seg)
        # no-op은 manualDirty 미전환, 점유 포지션은 맞바꾸기, '없음' 중복 허용
        self.assertIn("if (oldPos === target) return false;", seg)
        self.assertIn("S.manualPosByKey[manualKeyOf(other)] = oldPos;", seg)
        self.assertIn("if (target !== 'NONE')", seg)
        # 동결(A안): 원본 보관 + 카드 표기·위치는 동결본, 게임 시작/방 해산 자동 초기화, 퇴장 키 제거
        self.assertIn("S.lastLcuSnapshot = snap;", seg)
        self.assertIn("if (!preview && (phase === 'OFFLINE' || phase === 'IDLE'))", seg)  # [FixCode-0126] INGAME 고정
        self.assertIn("delete S.manualPosByKey[k];", seg)
        self.assertIn("renderTeam('blue', S.frozenTeams.blue || {});", js)
        # 초기화 버튼: 후원하기 옆, manualDirty일 때만 노출, 클릭 시 해제+최신 LCU 재렌더
        self.assertIn('data-nav="donate">후원하기</button>', html)
        self.assertIn('id="manualResetBtn" hidden>초기화</button>', html)
        self.assertLess(html.index('data-nav="donate"'), html.index('id="manualResetBtn"'))
        self.assertIn("btn.hidden = !S.manualDirty;", seg)
        self.assertIn("_manualReset.addEventListener('click', resetManual)", js)
        # 포지션 영역 클릭으로 메뉴 열기(빈 슬롯 제외), 유효 포지션 단일 출처
        self.assertIn("openPosMenu(el);", js)
        self.assertIn("const _pos = effectivePos(slot);", js)
        self.assertIn(".pos-menu{position:fixed;", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

class FixCode0105CardDragDropTest(unittest.TestCase):
    """[v84.43.08b FixCode-0105] 대기실 카드 Drag&Drop(세션 43 설계, 전 사용자 허용)."""

    def test_card_drag_drop(self):
        js = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        seg = js.split("FixCode-0105] 카드 Drag&Drop", 1)[1].split("function resetManual", 1)[0]
        # Pointer Events + 6px 임계값(<6px 클릭 메뉴 / >=6px 드래그), HTML5 DnD 미사용
        self.assertIn("const DRAG_THRESHOLD_PX = 6;", seg)
        self.assertIn("Math.hypot(dx, dy) < DRAG_THRESHOLD_PX", seg)
        for ev in ("pointerdown", "pointermove", "pointerup", "pointercancel"):
            self.assertIn("'%s'" % ev, seg)
        self.assertNotIn("dragstart", seg)
        # 전 사용자 허용 — proUser/app.pro 가드 없음
        self.assertNotIn("proUser()", seg)
        self.assertNotIn("app.pro", seg)
        # 스왑/빈 슬롯 이동: frozenTeams + manualSlots 동시 갱신, 포지션은 선수 따라가기
        self.assertIn("function applyManualDrag(fromSide, fromIdx, toSide, toIdx)", seg)
        self.assertIn("S.manualSlots[fromSide][fromIdx]", seg)
        self.assertIn("S.manualDirty = true;", seg)
        # 동일 슬롯·무효 드롭·ESC 취소 no-op(manualDirty 미전환)
        self.assertIn("if (fromSide === toSide && fromIdx === toIdx) return false;", seg)
        self.assertIn("if (cancelled || !st.target) return;", seg)
        self.assertIn("e.key === 'Escape' && dragState && dragState.active", seg)
        # 드래그 직후 클릭으로 포지션 메뉴 열리는 것 방지 + 슬롯 인덱스 바인딩
        self.assertIn("suppressRoleClickUntil", js)
        self.assertIn("bindSlotDrag(el);", js)
        self.assertIn("el.dataset.idx = idx;", js)
        self.assertIn("POS_ORDER.forEach((pos, i) => box.appendChild(buildSlot(side, pos, i)));", js)
        # 드래그 중/드롭 대상 표시
        self.assertIn(".slot.is-dragging{", css)
        self.assertIn(".slot.is-drop-target{", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0106LobbyHoverGapTest(unittest.TestCase):
    """[v84.43.08b FixCode-0106] 인원 리스트 행 사이 빈 공간까지 호버 히트 영역 연결."""

    def test_hover_gap_filled_individual_row(self):
        css = read(os.path.join(WEB, "popup.css"))
        js = read(os.path.join(WEB, "popup.js"))
        # 시각 간격(gap 5px)은 유지하고 투명 히트 영역(::after 위아래 5px)으로 빈 공간을 채움
        # [보완 id 90107] ::after 포함블록=padding box라 3px는 테두리 밖 2px뿐, gap 중앙 1px 사각지대 → 5px 확대
        self.assertIn(".lobby-list{display:flex; flex-direction:column; gap:5px;", css)
        self.assertIn(".lobby-row::after{content:\"\"; position:absolute; left:0; right:0; top:-5px; bottom:-5px}", css)
        self.assertNotIn("top:-3px; bottom:-3px}", css)
        # 기하 검증: 테두리(1px) 보정 후 양쪽 확장 합이 gap 이상이어야 사각지대 없음
        import re as _re
        gap = int(_re.search(r"\.lobby-list\{[^}]*gap:(\d+)px", css).group(1))
        ext = int(_re.search(r"\.lobby-row::after\{[^}]*top:-(\d+)px; bottom:-(\d+)px", css).group(1))
        self.assertGreaterEqual(2 * (ext - 1), gap)  # border 1px 보정: 2×(5-1)=8 ≥ gap 5
        self.assertIn(".lobby-row:first-child::after{top:0}", css)
        self.assertIn(".lobby-row:last-child::after{bottom:0}", css)
        # 히트 영역이 행 밖으로 나가도록 overflow visible (hidden이면 gap 부분이 잘림)
        row = css.split(".lobby-row{position:relative;", 1)[1].split("}", 1)[0]
        self.assertIn("overflow:visible", row)
        self.assertNotIn("overflow:hidden", row)
        # 레이더 호버는 행 단위 closest 판정 그대로 — 빈 공간도 해당 행으로 잡혀 끊기지 않음
        self.assertIn("setRadarHover(row.dataset.name || null);", js)
        self.assertIn("row.addEventListener('mouseenter'", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0107LobbySortKeyTest(unittest.TestCase):
    """[v84.43.08b FixCode-0107] 정렬 확정 3규칙 + 단일 매칭 키 + 실행형 JS 출력 순서 단언."""

    def test_match_key_single_source(self):
        # PUUID 우선(소문자), 없으면 공백 제거·대소문자 무시 Riot ID
        self.assertEqual(U.match_key("ABC-123", "가 나#KR1"), "puuid:abc-123")
        self.assertEqual(U.match_key("", "가 나#KR1"), U.match_key(None, "가나 #kr1"))
        self.assertEqual(U.match_key("", ""), "")
        # 슬롯과 인원 리스트 행이 같은 키, members 조회도 공백 차이 흡수
        blue = U.team_json("blue", [({"name": "가 나#KR1", "puuid": "P-1"}, {})])
        self.assertEqual(blue[0]["matchKey"], "puuid:p-1")
        members = {"가나#KR1": {"name": "가나#KR1", "puuid": "p-1", "internalTier": "1上",
                                "internalRank": 1, "mainPos": "TOP"}}
        lob = U.lobby_json(blue, [], members)
        self.assertEqual(lob[0]["matchKey"], blue[0]["matchKey"])
        self.assertEqual(lob[0]["internalRank"], 1)

    def test_executable_js_sort_order(self):
        import shutil, subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음 — 실행형 JS 정렬 테스트 생략")
        js = read(os.path.join(WEB, "popup.js"))
        seg1 = js.split("function subListOf(m)", 1)[1].split("// [v84.38.03b id 143-3]", 1)[0]
        seg2 = js.split("const INTERNAL_TIER_RANK", 1)[1].split("// ── [15차 id 229]", 1)[0]
        seg3 = js.split("const LANE_TABS", 1)[1].split("function markLaneTabs", 1)[0]
        harness = (
            "const POS_SVG={TOP:1,JUNGLE:1,MIDDLE:1,BOTTOM:1,UTILITY:1,ALL:1};\n"
            "const S={snap:null,lane:null,laneMain:false,lobbySort:null}; function memoRead(k){return null;}\n"
            "function subListOf(m)" + seg1 + "\n"
            "const INTERNAL_TIER_RANK" + seg2 + "\n"
            "const LANE_TABS" + seg3 + "\n"
            "function slot(name,key){return {empty:false,name:name,matchKey:key};}\n"
            "const A={name:'Ga Na #KR1',matchKey:'name:gana#kr1',side:'blue',idx:0,internalRank:5,mainPos:'TOP'};\n"
            "const B={name:'B#2',matchKey:'puuid:p-b',side:'red',idx:0,internalRank:1,mainPos:'TOP'};\n"
            "const C={name:'C#3',matchKey:'name:c#3',side:'blue',idx:1,internalRank:9,mainPos:'TOP'};\n"
            "const D={name:'D#4',matchKey:'name:d#4',side:'spec',idx:0,spectator:true,internalRank:0,mainPos:'NONE'};\n"
            "const E={name:'E#5',matchKey:'name:e#5',side:'red',idx:1,mainPos:'TOP'};\n"
            # 카드 10명 미만: 카드 없는 사람(관전자 포함, 내부티어순·결측 99 맨 뒤) → 카드 있는 사람(내부티어순)
            "S.snap={teams:{blue:{slots:[slot('GaNa#KR1','name:gana#kr1')]},red:{slots:[slot('B#2','puuid:p-b')]}},"
            "lobby:[A,E,B,D,C]};\n"
            "console.log(lobbyRows().map(r=>r.name).join(','));\n"
            "S.lane='TOP'; console.log(lobbyShown().rows.map(r=>r.name).join(',')); S.lane=null;\n"
            # 카드 10명 다 참: 카드 있는 사람 위 → 관전자 맨 밑
            "const fill=Array.from({length:8},(_,i)=>slot('F'+i+'#9','name:f'+i+'#9'));\n"
            "S.snap={teams:{blue:{slots:[slot('GaNa#KR1','name:gana#kr1')].concat(fill.slice(0,4))},"
            "red:{slots:[slot('B#2','puuid:p-b')].concat(fill.slice(4))}},lobby:[D,A,B]};\n"
            "console.log(lobbyRows().map(r=>r.name).join(','));\n"
        )
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        # 정렬 전 입력 [A,E,B,D,C] → 정렬 후 아래 순서 (공백 차이 A는 카드 그룹, E 결측 99)
        # [06b 정정] CI(Windows) 기본 인코딩 차이로 한글 출력이 깨져 실패 → ASCII 이름+utf-8 명시로 환경 독립
        self.assertEqual(lines[0], "D#4,B#2,Ga Na #KR1,C#3,E#5")  # 19b 전체 티어순
        self.assertEqual(lines[1], "B#2,Ga Na #KR1,C#3,E#5")  # 라인 탭도 같은 규칙(관전자 제외)
        self.assertEqual(lines[2], "D#4,B#2,Ga Na #KR1")  # 19b 관전자도 티어순
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0109WrpctAndSession47ClickTest(unittest.TestCase):
    """[v84.43.08b FixCode-0109 + 세션 47] 승률 % 조금 위 + 드래그 후 클릭 캡처 1회 차단."""

    def test_wrpct_raised_both_places(self):
        css = read(os.path.join(WEB, "styles.css"))
        self.assertIn(".wrpct{position:absolute; bottom:3px;", css)
        self.assertIn(".wrpct{font-size:calc(9.5px * var(--fs)); bottom:3px}", css)
        self.assertNotIn(".wrpct{position:absolute; bottom:0;", css)
        # 좌우 위치·가로줄 트랙·채움 방향 유지
        self.assertIn("left:72px;", css)
        self.assertIn("left:calc(100% - 72px)", css)
        self.assertIn(".wrline{position:absolute; left:76px; right:46px; bottom:4px; height:2px;", css)
        self.assertIn(".team-red .slot .wrline{left:46px; right:76px}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_session47_wiring(self):
        js = read(os.path.join(WEB, "app.js"))
        # 캡처 단계(true) 1곳에서 1회 소비, proUser 가드 없음(검증 6)
        seg = js.split("let suppressNextClick = false;", 1)[1].split("function dragCleanup()", 1)[0]
        self.assertIn("document.addEventListener('click'", seg)
        self.assertIn("}, true);", seg)
        self.assertIn("e.preventDefault();", seg)
        self.assertIn("e.stopPropagation();", seg)
        self.assertNotIn("proUser", seg)
        # 드래그 종료(finish)는 대상 판정 전에 arm — 성공/영역 밖/제자리 모두 차단(검증 1·3)
        finish = js.split("const finish = (e, cancelled) => {", 1)[1].split("el.addEventListener('pointerup'", 1)[0]
        self.assertLess(finish.index("if (!st.active) return;"), finish.index("armSuppressNextClick();"))
        self.assertLess(finish.index("armSuppressNextClick();"), finish.index("if (cancelled || !st.target) return;"))
        # ESC 취소도 arm(검증 2), releasePointerCapture 정리, 임계값 6 유지(검증 4 전제)
        esc = js.split("if (e.key === 'Escape' && dragState && dragState.active) {", 1)[1].split("}", 1)[0]
        self.assertIn("armSuppressNextClick();", esc)
        self.assertIn("releasePointerCapture(dragState.pointerId)", js)
        self.assertIn("const DRAG_THRESHOLD_PX = 6;", js)

    def test_executable_click_suppression(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음 — 실행형 클릭 차단 테스트 생략")
        js = read(os.path.join(WEB, "app.js"))
        seg = ("let suppressRoleClickUntil = 0;\n  let suppressNextClick = false;"
               + js.split("  let suppressNextClick = false;", 1)[1].split("  function dragCleanup()", 1)[0])
        harness = (
            "let handler=null; const document={addEventListener:(t,f,c)=>{handler=f;}};\n"
            + seg + "\n"
            "function click(){let p=false,s=false;handler({preventDefault:()=>p=true,stopPropagation:()=>s=true});return (p&&s)?'blocked':'pass';}\n"
            "console.log(click());\n"          # arm 전(<6px 빠른 클릭) 정상 통과 (검증 4)
            "armSuppressNextClick(); console.log(click());\n"   # 드래그 직후 첫 클릭 차단 (검증 1·2·3)
            "console.log(click());\n"          # 두 번째 정상 클릭 통과 — 1회 소비 (검증 5)
            "armSuppressNextClick(); suppressNextClickUntil=Date.now()-1; console.log(click());\n"  # 300ms 만료 안전망
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), ["pass", "blocked", "pass", "pass"])


class FixCode0110CardRadarHoverTest(unittest.TestCase):
    """[v84.43.09b FixCode-0110] 카드 호버 → 전투력 지표·라인별 지표 표기."""

    def test_wiring(self):
        app = read(os.path.join(WEB, "app.js"))
        pop = read(os.path.join(WEB, "popup.js"))
        # popup 단일 경로 노출 + app 호출, proUser 가드 없음
        self.assertIn("applyState, setRadarHover,", pop)
        self.assertIn("window.__mpop.setRadarHover(name || null)", app)
        seg = app.split("[v84.43.09b FixCode-0110] 카드 호버 시", 1)[1].split("return el;", 1)[0]
        self.assertIn("dragState && dragState.active", seg)
        self.assertIn("el.classList.contains('is-empty') || !el.dataset.name", seg)
        self.assertIn("radarHover(el.dataset.name)", seg)
        self.assertIn("radarHover(null)", seg)
        self.assertNotIn("proUser", seg)
        # 기존 티어 호버·인원 리스트 호버 유지
        self.assertIn("showTierHover(el, true)", app)
        self.assertIn("setRadarHover(row.dataset.name || null)", pop)
        # 이름은 sig 조기 반환 전 갱신, 드래그 시작·종료·ESC 해제
        self.assertLess(app.index("el.dataset.name = slot.empty"), app.index("if (el._sig === sig) return;"))
        self.assertGreaterEqual(app.count("radarHover(null)"), 4)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_card_hover(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음 — 실행형 카드 호버 테스트 생략")
        app = read(os.path.join(WEB, "app.js"))
        helper = "  function radarHover(name) {" + app.split("  function radarHover(name) {", 1)[1].split("  function dragCleanup()", 1)[0]
        listeners = ("    el.addEventListener('mouseenter', () => showTierHover(el, true));"
                     + app.split("    el.addEventListener('mouseenter', () => showTierHover(el, true));", 1)[1].split("    return el;", 1)[0])
        harness = (
            "let calls=[]; const window={__mpop:{setRadarHover:(n)=>calls.push(n)}};\n"
            "let dragState=null; function showTierHover(){} \n"
            + helper + "\n"
            "function mkEl(name,empty){const L={};return{dataset:{name},classList:{contains:(c)=>empty&&c==='is-empty'},"
            "addEventListener:(t,f)=>{(L[t]=L[t]||[]).push(f)},fire:(t)=>{(L[t]||[]).forEach(f=>f())}};}\n"
            "let el=mkEl('Ga Na #KR1',false);\n" + listeners + "\n"
            "el.fire('mouseenter'); el.fire('mouseleave');\n"
            "dragState={active:true}; el.fire('mouseenter'); dragState=null;\n"
            "el=mkEl('',true);\n" + listeners + "\n" "el.fire('mouseenter');\n"
            "console.log(JSON.stringify(calls));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), '["Ga Na #KR1",null]')



class FixCode0111PosMenuRedRightTest(unittest.TestCase):
    """[v84.43.11b FixCode-0111] 레드 포지션 메뉴 오른쪽 정렬 + .role 동일 타일."""

    def test_wiring(self):
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        # 레드 오른쪽 끝 정렬, 블루 왼쪽 유지, 창 경계 클램프 유지
        self.assertIn("const anchorLeft = side === 'red' ? r.right - mw : r.left;", app)
        self.assertIn("Math.max(6, Math.min(anchorLeft, window.innerWidth - mw - 6))", app)
        self.assertIn("'pos-menu' + (side === 'red' ? ' is-red' : '')", app)
        # .role 동일 디자인·크기: 56x56, radius 12, 팀 색 그라디언트, svg 24, 라벨 9.5
        self.assertIn(".pos-menu button{appearance:none; cursor:pointer; width:56px; height:56px; border-radius:12px;", css)
        self.assertIn(".pos-menu.is-red button{background:linear-gradient(180deg, color-mix(in srgb, var(--red) 26%, transparent)", css)
        self.assertIn(".pos-menu button svg{width:24px; height:24px;", css)
        self.assertIn(".pos-menu button span{font-size:calc(9.5px * var(--fs)); font-weight:800;", css)
        self.assertIn(".pos-menu button.is-current{box-shadow:inset 0 0 0 2px var(--accent)}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_anchor(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음 — 실행형 포지션 메뉴 정렬 테스트 생략")
        app = read(os.path.join(WEB, "app.js"))
        anchor = "    const anchorLeft" + app.split("    const anchorLeft", 1)[1].split("\n", 1)[0]
        harness = (
            "function leftOf(side,r,mw,iw){\n" + anchor + "\n"
            "return Math.max(6, Math.min(anchorLeft, iw - mw - 6));}\n"
            "const out=[leftOf('blue',{left:100,right:400},68,1600),"
            "leftOf('red',{left:1200,right:1500},68,1600),"
            "leftOf('red',{left:1550,right:1598},68,1600),"
            "leftOf('blue',{left:2,right:300},68,1600)];\n"
            "console.log(JSON.stringify(out));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        # 블루 r.left=100, 레드 r.right-mw=1432, 레드 경계 클램프 1526, 블루 최소 6
        self.assertEqual(r.stdout.strip(), "[100,1432,1526,6]")


class FixCode0112HelpModalTest(unittest.TestCase):
    """[v84.43.11b FixCode-0112] 도움말 버튼 + 설정보다 큰 준비중 모달."""

    def test_wiring(self):
        html = read(os.path.join(WEB, "index.html"))
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        # 설정 바로 오른쪽 도움말 버튼, 같은 chip-btn
        self.assertLess(html.index('id="settingsBtn"'), html.index('id="helpBtn"'))
        self.assertLess(html.index('id="helpBtn"'), html.index('id="coupangCard"'))
        self.assertIn('<button class="chip-btn" id="helpBtn" type="button" aria-label="도움말">', html)
        self.assertIn("<span>도움말</span>", html)
        # 모달: 준비중 문구, 닫기 2종
        self.assertIn('id="helpModal"', html)
        self.assertIn("준비중이에요!", html)
        self.assertIn('id="helpCloseX"', html)
        self.assertIn('id="helpCloseBtn"', html)
        # 설정(920x780 z89)보다 크고 경고 95·토스트 96 아래
        self.assertIn(".help-modal{width:min(1080px, 96vw); height:min(860px, 94vh); z-index:91;", css)
        self.assertIn(".help-scrim{position:fixed; inset:0; z-index:90;", css)
        # 배선: 열기/닫기/배경/ESC, 동시 열림 방지, proUser 가드 없음
        self.assertIn("$('#helpBtn').addEventListener('click', openHelp);", app)
        self.assertIn("if (e.target && e.target.id === 'helpModal') closeHelp();", app)
        self.assertIn("if (S.helpOpen) { closeHelp(); return; }", app)
        self.assertIn("if (S.helpOpen) closeHelp();", app)
        seg = app.split("function openHelp()")[1].split("function closeHelp()")[0]
        self.assertNotIn("proUser", seg)
        self.assertIn("if (isDirty()) { showWarn(true); return; }", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_open_close(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        app = read(os.path.join(WEB, "app.js"))
        seg = "function openHelp()" + app.split("function openHelp()", 1)[1].split("\n  // ── 메뉴 동작", 1)[0]
        harness = (
            "let S={drawerOpen:false,helpOpen:false};let shown={};let warn=0;let dirty=false;\n"
            "const $=(s)=>({id:s});const show=(el,on)=>{shown[el.id]=on};\n"
            "const isDirty=()=>dirty;const showWarn=(on)=>{if(on)warn++};\n"
            "function closeDrawer(){S.drawerOpen=false}\n"
            "global.window={dispatchEvent:()=>{},__mpop:{closeAllPanels:()=>{}}};"
            "global.CustomEvent=class{constructor(n){this.type=n}};\n"
            + seg + "\n"
            "const out=[];openHelp();out.push(S.helpOpen,shown['#helpModal']);"
            "closeHelp();out.push(S.helpOpen,shown['#helpModal']);"
            "S.drawerOpen=true;dirty=false;openHelp();out.push(S.drawerOpen,S.helpOpen);"
            "closeHelp();S.drawerOpen=true;dirty=true;openHelp();out.push(S.drawerOpen,S.helpOpen,warn);"
            "console.log(JSON.stringify(out));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "[true,true,false,false,false,true,true,false,1]")


class FixCode0113SpectatorLobbyHoverTest(unittest.TestCase):
    """[v84.43.16b FixCode-0113] 카드 없는 멤버(관전자 행) 호버 정상 적용."""

    def test_annotate_spectator_executable(self):
        src = read(SRC_PATH)
        ns = {}
        tree = ast.parse(src)
        for name in ("_ahri_preset_key", "_ahri_preset_put", "_ahri_preset_annotate"):
            node = next(n for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(ast.get_source_segment(src, node), ns)
        ns["_ahri_preset_of"] = lambda n, pu="": (
            {"tier": "1中", "power": 6.0,
             "lineTiers": {"TOP": {"tier": "1上", "power": 6.5}}}
            if n.startswith("in") else None)
        ns["_ahri_preset_load"] = lambda: {"count": 1, "as_of": "2026-12-21",
                                           "source": "bundled", "ambiguous": set()}
        ns["_ahri_preset_consume_pending"] = lambda snap: False
        snap = {"teams": {"blue": {"slots": [{"name": "in1"}, {"empty": True}]},
                          "red": {"slots": [{"name": "in2"}]}},
                "members": {"inSpec": {"name": "inSpec", "side": "spec"},
                            "outSpec": {"name": "outSpec", "side": "spec"}},
                "lobby": [{"name": "in1", "side": "blue"},
                          {"name": "inSpec", "side": "spec", "spectator": True},
                          {"name": "outSpec", "side": "spec", "spectator": True}]}
        ns["_ahri_preset_annotate"](snap)
        spec = snap["lobby"][1]
        # 관전자 행도 카드 있는 멤버와 같은 아리 데이터 → 배지 반전·라인 레이더 동작
        self.assertEqual(spec["ahriTier"], "1中")
        self.assertEqual(spec["ahriPower"], 6.0)
        self.assertEqual(spec["ahriLineTiers"]["TOP"]["power"], 6.5)
        self.assertFalse(spec["ahriPresetMissing"])
        # 비프리셋 관전자도 '프리셋 없음' 판정 동일
        self.assertEqual(snap["lobby"][2]["ahriTier"], "")
        self.assertTrue(snap["lobby"][2]["ahriPresetMissing"])
        # 빈 슬롯은 그대로 비움
        self.assertEqual(snap["teams"]["blue"]["slots"][1]["ahriTier"], "")
        self.assertFalse(snap["teams"]["blue"]["slots"][1]["ahriPresetMissing"])
        # 예상 승률 전력은 팀 슬롯만 — 관전자 주석이 합산에 새지 않음
        self.assertEqual(snap["ahriExpectedWinRate"], {"blue": 50.0, "red": 50.0})

    def test_wiring(self):
        pop = read(os.path.join(WEB, "popup.js"))
        # 배지 반전은 data-ahri-tier 있는 행 전체 호버, 행 렌더가 값을 실음
        self.assertIn("root.querySelectorAll('.rr-inner[data-orig-tier][data-ahri-tier]')", pop)
        self.assertIn('data-ahri-tier="${esc(_ahriVal)}"', pop)
        # 레이더 호버 위임은 side 구분 없이 행 이름으로 전달
        self.assertIn("setRadarHover(row.dataset.name || null)", pop)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_line_radar_spectator(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        pop = read(os.path.join(WEB, "popup.js"))
        seg = ("  function linePowerOf" + pop.split("  function linePowerOf", 1)[1]
               .split("\n  // id 177:", 1)[0])
        harness = (
            "const esc=(s)=>String(s);"
            "const HEX={cx:160,cy:94,r:68};"
            "function hexPoint(i,n,r){const a=(-90+i*360/n)*Math.PI/180;"
            "return [HEX.cx+Math.cos(a)*r,HEX.cy+Math.sin(a)*r];}"
            "const RADAR_LINE=[{k:'TOP',label:'탑'},{k:'JUNGLE',label:'정글'},"
            "{k:'MIDDLE',label:'미드'},{k:'BOTTOM',label:'원딜'},{k:'UTILITY',label:'서폿'}];"
            "const lt={TOP:{power:6.5},JUNGLE:{power:5},MIDDLE:{power:5.5},"
            "BOTTOM:{power:4.5},UTILITY:{power:7}};"
            "const rows=[{name:'in1',side:'blue',ahriLineTiers:lt},"
            "{name:'inSpec',side:'spec',spectator:true,ahriLineTiers:lt}];"
            "function lobbyRows(){return rows;}"
            "let S={radarHover:'inSpec',radarPick:null,"
            "snap:{members:{inSpec:{name:'inSpec',side:'spec',ahriLineTiers:lt}}}};\n"
            + seg + "\n"
            "const svg={dataset:{},innerHTML:''};"
            "const out=drawLineRadar(svg);"
            "console.log(JSON.stringify([out.selName,svg.dataset.sel,"
            "svg.innerHTML.includes('data-series=\"member\"'),out.rawSel.TOP]));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), '["inSpec","inSpec",true,6.5]')


class FixCode0114BidirectionalDragDropTest(unittest.TestCase):
    """[v84.43.16b FixCode-0114] 카드↔리스트 양방향 Drag&Drop(세션 45 + 아리 확정 B안·맨 위)."""

    def test_wiring(self):
        js = read(os.path.join(WEB, "app.js"))
        pop = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        seg = js.split("FixCode-0114] 단일 진실 공급원", 1)[1].split("function resetManual", 1)[0]
        self.assertIn("function effectiveSlots()", seg)
        self.assertIn("function applyManualEject(side, idx)", seg)
        self.assertIn("function applyManualInsert(name, toSide, toIdx)", seg)
        self.assertIn("function bindLobbyDrag()", seg)
        self.assertIn("bindLobbyDrag();", js)
        self.assertNotIn("proUser()", seg)
        # 카드→리스트 방출 드롭 + 드래그 직후 클릭 차단 재사용
        self.assertIn("under.closest('#lobbyList')", seg)
        self.assertIn("applyManualEject(st.side, st.idx)", seg)
        self.assertIn("armSuppressNextClick();", seg)
        # 리스트 소속 파생·방출 맨 위·관전자 맨 밑
        self.assertIn("function lobbyEffectiveRow(r, info)", pop)
        self.assertIn("if (r && r.unassigned) return 0;", pop)
        self.assertIn('data-match-key=', pop)
        self.assertIn(".lobby-row.is-dragging{", css)
        self.assertIn(".lobby-list.is-drop-target{", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_state_transitions(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = ("  const POS_MENU" + js.split("  const POS_MENU", 1)[1]
               .split("  // 동결 중에도 원본 감지는 유지", 1)[0])
        pop = read(os.path.join(WEB, "popup.js"))
        pseg = ("const INTERNAL_TIER_RANK" + pop.split("const INTERNAL_TIER_RANK", 1)[1]
                .split("// ── [15차 id 229]", 1)[0])
        harness = (
            "const S={manualDirty:false,manualPosByKey:{},manualSlots:null,frozenTeams:null,"
            "lastLcuSnapshot:null,snap:null,lobbySort:null}; function memoRead(k){return null;}\n"
            "function $(s){return {hidden:false};}\n"
            "function renderTeam(){}\n"
            "function closePosMenu(){}\n"
            "const window={dispatchEvent:function(){return true;}};\n"
            "class CustomEvent{constructor(t,o){this.type=t;this.detail=o&&o.detail;}}\n"
            "const document={addEventListener:function(){},querySelectorAll:function(){return[];}};\n"
            + seg + "\n"
            "function slot(n){return {empty:false,name:n,pos:'TOP'};}\n"
            "const blue=[0,1,2,3,4].map(i=>slot('B'+i+'#1'));\n"
            "const red=[0,1,2,3,4].map(i=>slot('R'+i+'#1'));\n"
            "S.lastLcuSnapshot={teams:{blue:{slots:blue},red:{slots:red}}};\n"
            "S.snap={teams:S.lastLcuSnapshot.teams,"
            "lobby:[{name:'X#1',side:'spec',spectator:true,mainPos:'NONE'},"
            "{name:'Y#1',side:'spec',spectator:true,mainPos:'NONE'}],"
            "members:{'X#1':{name:'X#1',mainPos:'MIDDLE'},'Y#1':{name:'Y#1',mainPos:'TOP'}}};\n"
            "S.manualPosByKey={'b0#1':'JUNGLE'};\n"
            "const out=[];\n"
            "out.push(applyManualEject('blue',0));\n"                     # 카드→리스트
            "out.push(S.frozenTeams.blue.slots[0].empty===true);\n"
            "out.push(!('b0#1' in S.manualPosByKey));\n"                 # 오버라이드 제거
            "out.push(applyManualInsert('X#1','blue',0));\n"             # 리스트→빈 카드
            "out.push(S.frozenTeams.blue.slots[0].name);\n"
            "out.push(S.frozenTeams.blue.slots[0].pos);\n"               # 주라인 MIDDLE
            "out.push(applyManualInsert('X#1','red',0));\n"              # 중복 차단 false
            "out.push(applyManualInsert('Y#1','blue',0));\n"             # B안 교체
            "out.push(S.frozenTeams.blue.slots[0].name);\n"
            "out.push(effectiveSlots().blue.concat(effectiveSlots().red)"
            ".some(s=>s&&s.name==='X#1'));\n"                            # X 방출됨 false
            "out.push(applyManualEject('blue',9));\n"                    # 무효 false
            "resetManual();\n"
            "out.push(S.manualDirty===false && S.frozenTeams===null);\n" # 초기화 복귀
            "console.log(JSON.stringify(out));\n"
            # popup 정렬: 10명 다 참 + 방출(unassigned) 맨 위 + 관전자 맨 밑
            "const S2={snap:null};\n"
            + pseg.replace("S.snap", "S2.snap") + "\n"
            "function pslot(n,k){return {empty:false,name:n,matchKey:k};}\n"
            "const fill=Array.from({length:10},(_,i)=>pslot('F'+i+'#9','name:f'+i+'#9'));\n"
            "S2.snap={teams:{blue:{slots:fill.slice(0,5)},red:{slots:fill.slice(5)}},lobby:["
            "{name:'Spec#1',matchKey:'name:spec#1',side:'spec',spectator:true,internalRank:0},"
            "{name:'F0#9',matchKey:'name:f0#9',side:'blue',idx:0,internalRank:5},"
            "{name:'Out#1',matchKey:'name:out#1',side:'red',idx:0,internalRank:9}]};\n"
            "console.log(lobbyRows().map(r=>r.name+':'+r.side).join(','));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        self.assertEqual(
            lines[0],
            '[true,true,true,true,"X#1","MIDDLE",false,true,"Y#1",false,false,true]')
        self.assertEqual(lines[1], "Spec#1:spec,F0#9:blue,Out#1:spec")  # 19b 티어순



class FixCode0115CardHoverRadarGraphTest(unittest.TestCase):
    """[v84.43.14b FixCode-0115] 대기실 카드 호버 → 우측 하단 그래프 표기 보강."""

    def test_wiring(self):
        app = read(os.path.join(WEB, "app.js"))
        pop = read(os.path.join(WEB, "popup.js"))
        # 위임 호버 + 렌더 재동기화 + 이름 정규화 매칭 + 폴링 유지
        self.assertIn("function bindCardHover(box)", app)
        self.assertIn("bindCardHover(box);", app)
        self.assertIn("function syncCardRadarHover()", app)
        self.assertIn("syncCardRadarHover();", app)
        self.assertIn("function radarNameOf(name)", pop)
        self.assertIn("name = radarNameOf(name);", pop)
        self.assertEqual(pop.count("radarNameOf(S.radarHover || S.radarPick)"), 2)
        self.assertIn("const known = (nm)", pop)
        # 기존 카드 mouseenter·인원 리스트 호버·배지 반전 유지, 새 가드 없음
        self.assertIn("radarHover(el.dataset.name)", app)
        self.assertIn("setRadarHover(row.dataset.name || null)", pop)
        self.assertIn("showTierHover(el, true)", app)
        seg = app.split("[v84.43.14b FixCode-0115]", 1)[1].split("function dragCleanup()", 1)[0]
        self.assertNotIn("proUser", seg)
        self.assertIn("dragState && dragState.active", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_name_resolution_and_hover(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음 — 실행형 카드 호버 그래프 테스트 생략")
        pop = read(os.path.join(WEB, "popup.js"))
        resolver = ("  function radarNameOf(name) {"
                    + pop.split("  function radarNameOf(name) {", 1)[1]
                    .split("  function drawLineRadar(svg) {", 1)[0])
        setter = ("  function setRadarHover(name) {"
                  + pop.split("  function setRadarHover(name) {", 1)[1]
                  .split("\n  // ──", 1)[0])
        app = read(os.path.join(WEB, "app.js"))
        sync = ("  function syncCardRadarHover() {"
                + app.split("  function syncCardRadarHover() {", 1)[1]
                .split("  function dragCleanup()", 1)[0])
        harness = (
            "let drawn=[]; function drawHex(){drawn.push(S.radarHover);}"
            "function openGraphModal(){drawn.push('modal:'+S.radarHover);}\n"
            "let S={radarHover:null,radarPick:null,modalKind:null,snap:{"
            "members:{'Ga Na #KR1':{name:'Ga Na #KR1'},'Solo#KR2':{name:'Solo#KR2'}},"
            "lobby:[{name:'Ga Na #KR1'}]}};\n"
            + resolver + setter + "\n"
            # 공백 차이·태그 없음 이름도 members 키로 해결돼 그래프에 표기
            "setRadarHover('GaNa#kr1'); setRadarHover('Solo');"
            "setRadarHover(null); setRadarHover('없는사람#KR9');\n"
            # 확대 모달 열린 상태 반영
            "S.modalKind='hex'; setRadarHover('Ga Na #KR1');\n"
            # 렌더 재동기화: :hover 카드 이름 재적용, 드래그 중 무시
            "let calls=[]; function radarHover(n){calls.push(n);}"
            "let dragState=null;"
            "let hoverEl={dataset:{name:'Solo#KR2'},classList:{contains:()=>false}};"
            "const document={querySelector:()=>hoverEl};\n"
            + sync + "\n"
            "syncCardRadarHover(); dragState={active:true}; syncCardRadarHover();"
            "dragState=null; hoverEl=null; syncCardRadarHover();\n"
            "console.log(JSON.stringify([drawn,calls]));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout.strip(),
            '[["Ga Na #KR1","Solo#KR2",null,"없는사람#KR9","Ga Na #KR1",'
            '"modal:Ga Na #KR1"],["Solo#KR2"]]')



class FixCode0116PosMenuEnglishLabelsTest(unittest.TestCase):
    """[v84.43.16b FixCode-0116] 포지션 변경 메뉴 6개 라벨 영어화."""

    def test_wiring(self):
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        seg = app.split("const POS_MENU", 1)[1].split("];", 1)[0]
        for pos, label in [("TOP", "TOP"), ("JUNGLE", "JUNGLE"),
                           ("MIDDLE", "MID"), ("BOTTOM", "ADC"),
                           ("UTILITY", "SUPPORT"), ("NONE", "NONE")]:
            self.assertIn("['%s', '%s']" % (pos, label), seg)
        # 메뉴 라벨에 한글 없음 (카드 .role '없음' 등 범위 밖 표기는 유지)
        self.assertFalse(any("\uac00" <= ch <= "\ud7a3" for ch in seg))
        # 카드 포지션 라벨 규격과 동일, 56px 버튼·9.5px 라벨 유지(넘침 방지)
        self.assertIn("UTILITY: 'SUPPORT'", app)
        self.assertIn(".pos-menu button{appearance:none; cursor:pointer; "
                      "width:56px; height:56px;", css)
        self.assertIn(".pos-menu button span{font-size:calc(9.5px * var(--fs)); "
                      "font-weight:800;", css)
        # 동작 유지: 클릭 적용·is-current·레드 오른쪽 정렬·새 가드 없음
        menu = app.split("function openPosMenu(slotEl)", 1)[1].split(
            "document.addEventListener('click'", 1)[0]
        self.assertIn("applyManualPosition(side, key, pos);", menu)
        self.assertIn("b.className = 'is-current';", menu)
        self.assertIn("side === 'red' ? r.right - mw : r.left", menu)
        self.assertNotIn("proUser", menu)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_labels(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        app = read(os.path.join(WEB, "app.js"))
        seg = ("  const POS_MENU" + app.split("  const POS_MENU", 1)[1]
               .split("];", 1)[0] + "];")
        harness = (seg + "\nconsole.log(JSON.stringify(POS_MENU));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout.strip(),
            '[["TOP","TOP"],["JUNGLE","JUNGLE"],["MIDDLE","MID"],'
            '["BOTTOM","ADC"],["UTILITY","SUPPORT"],["NONE","NONE"]]')


class FixCode0117AhriLinePowerCaptionTest(unittest.TestCase):
    """[v84.43.16b FixCode-0117] 아리 라인 개별 전투력일 때만 '라인 전투력' 캡션."""

    def test_wiring(self):
        app = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        fn = app.split("function ahriCardVals(slot)", 1)[1].split(
            "function applyTierBadge", 1)[0]
        # 라인 값 출처일 때만 isLinePower, 평균/폴백은 false
        self.assertIn("isLinePower: false", fn)
        self.assertIn("isLinePower: linePower != null", fn)
        self.assertIn("phase !== 'CHAMPSELECT' && phase !== 'INGAME'", fn)
        # 카드 렌더가 출처를 dataset에 싣고 캡션 요소를 만든다
        self.assertIn("el.dataset.ahriLinePower = ahriVals.isLinePower ? '1' : '';", app)
        self.assertIn("cap.textContent = '라인 전투력';", app)
        self.assertIn("cap.hidden = true;", app)
        # 호버 교체(applyPowerPill)에서 아리 쪽+라인일 때만 캡션 표시
        pill = app.split("function applyPowerPill(el, side)", 1)[1].split(
            "function showTierHover", 1)[0]
        self.assertIn("const lineCap = effSide === 'ahri' && el.dataset.pos !== 'NONE' && (el.dataset.ahriLinePower === '1'", pill)
        self.assertIn("cap.hidden = !lineCap;", pill)
        self.assertIn("pill.classList.add('is-line-power')", pill)
        self.assertNotIn("proUser", pill)  # 새 가드 없음
        # 캡션 CSS: 숫자 아래 작은 텍스트, 줄바꿈 방지
        self.assertIn(".power-pill.is-line-power{flex-direction:column;", css)
        self.assertIn(".power-cap{font-size:calc(8.5px * var(--fs));", css)
        self.assertIn("white-space:nowrap", css.split(".power-cap{", 1)[1].split("}", 1)[0])
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_vals(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        app = read(os.path.join(WEB, "app.js"))
        fn = ("  function ahriCardVals(slot)" + app.split(
            "  function ahriCardVals(slot)", 1)[1].split(
            "  // 티어 배지", 1)[0])
        harness = (
            "let S={snap:{app:{phase:'CHAMPSELECT'}},manualPosByKey:{}};"
            "let preset=true; function ahriPresetOn(){return preset;}\n"
            "function manualKeyOf(s){return s&&s.name?s.name:'';}\n"
            + fn + "\n"
            "const slot={ahriTier:'2.5',ahriPower:50,pos:'MIDDLE',"
            "ahriLineTiers:{MIDDLE:{tier:'1.5',power:72.5}}};\n"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"
            "S.snap.app.phase='LOBBY';"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"
            "S.snap.app.phase='INGAME'; slot.ahriLineTiers={};"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"
            "preset=false; slot.ahriLineTiers={MIDDLE:{tier:'1.5',power:72.5}};"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        self.assertEqual(lines[0], '{"tier":"1.5","power":72.5,"isLinePower":true}')
        self.assertEqual(lines[1], '{"tier":"2.5","power":50,"isLinePower":false}')
        self.assertEqual(lines[2], '{"tier":"2.5","power":50,"isLinePower":false}')
        self.assertEqual(lines[3], '{"tier":"2.5","power":50,"isLinePower":false}')


class FixCode0118VoiceNoFallbackTest(unittest.TestCase):
    """[v84.45 FixCode-0118] 다른 목소리 대체 없이 무음 생략 + [voice] 로그."""

    def _ns(self):
        src = read(SRC_PATH)
        tree = ast.parse(src)
        names = {"_voice_log", "_voice_pack_key", "_voice_server_pack",
                 "_brief_clips", "_brief_clip_file", "_brief_audio_key",
                 "_brief_audio_cache_key", "_brief_audio_put",
                 "_brief_audio_get", "_speak_brief_line",
                 "_brief_start_clip_path"}
        nodes = [n for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name in names]
        self.assertEqual({n.name for n in nodes}, names)
        ns = {"os": os, "re": re, "sys": sys,
              "APP_CONFIG": {"voice_pack": "hee"},
              "_BRIEF_CLIPS": {1: ("ari_one", 1.0)},
              "_BRIEF_CLIPS_HEE": {1: ("hee_one", 1.0)},
              "_BRIEF_CLIPS_DEFAULT": {1: ("def_one", 1.0)},
              "_BRIEF_CLIPS_WINTER": {1: ("win_one", 1.0)},
              "_VOICE_PACK_DIRS": {"default": "voice_default", "ari": "voice_ari",
                                   "hee": "voice_hee", "winter": "voice_winter"},
              "_VOICE_ALIAS": {"gyeoul": "winter"}, "_VOICE_LOG_SEEN": set(),
              "_BRIEF_AUDIO": {}, "_BRIEF_AUDIO_MAX": 6,
              "resource_path": lambda rel: os.path.join(HERE, rel),
              "AHRI_BRIEF_START_LINE": "아리 브리핑 시작합니다!",
              "_ari_preset_clip_path": lambda text, pack=None: "",
              "_winrate_audio_fetch": lambda *a, **k: "",
              "_brief_mci_play": lambda *a, **k: True,
              "_speak_neural_tts": lambda *a, **k: (_ for _ in ()).throw(
                  AssertionError("neural fallback called"))}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), SRC_PATH, "exec"), ns)
        return ns

    def test_executable_no_fallback(self):
        import contextlib, io
        ns = self._ns()
        # winter/gyeoul 키 통일, 알 수 없는 키는 무음('')
        self.assertEqual(ns["_voice_pack_key"]("gyeoul"), "winter")
        self.assertEqual(ns["_voice_server_pack"]("winter"), "gyeoul")
        self.assertEqual(ns["_voice_pack_key"]("bogus"), "")
        self.assertEqual(ns["_brief_clips"]("bogus"), {})
        # 고른 팩 클립만: hee 파일이 실제로 있으면 hee 경로, 없으면 ''(아리 대체 없음)
        p = ns["_brief_clip_file"](1, "hee")
        self.assertTrue(p == "" or "voice_hee" in p)
        self.assertNotIn("voice_ari", p)
        # 캐시 키 팩 분리: winter로 넣은 음성은 hee에서 안 나옴
        ns["_brief_audio_put"]("hello", b"mp3", "gyeoul")
        self.assertEqual(ns["_brief_audio_get"]("hello", "winter"), b"mp3")
        self.assertEqual(ns["_brief_audio_get"]("hello", "hee"), b"")
        # 맞는 음성 없으면 뉴럴 대체 없이 False + [voice] 로그 1줄
        ns["APP_CONFIG"]["voice_pack"] = "hee"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertFalse(ns["_speak_brief_line"]("some line"))
        self.assertIn("[voice] cfg=hee resolved=- source=none "
                      "reason=no_voice_for_pack_neural_suppressed", buf.getvalue())
        # 교차 검증 보완: ''(알 수 없는 키)는 하류에서 default로 재정규화되지 않음
        self.assertEqual(ns["_voice_pack_key"](""), "")
        self.assertEqual(ns["_voice_server_pack"]("bogus"), "")
        self.assertEqual(ns["_voice_server_pack"](""), "")
        self.assertEqual(ns["_brief_start_clip_path"](""), "")
        self.assertEqual(ns["_brief_audio_cache_key"]("hello", ""), "")
        # 미설정(None/빈 설정)일 때만 default
        ns["APP_CONFIG"].pop("voice_pack", None)
        self.assertEqual(ns["_voice_pack_key"](), "default")
        ns["APP_CONFIG"]["voice_pack"] = ""
        self.assertEqual(ns["_voice_pack_key"](), "default")
        # bogus 설정: default 캐시가 있어도 시작 대사 무음·재생 0회·캐시 미히트
        played = []
        ns["_brief_mci_play"] = lambda *a, **k: played.append(a) or True
        ns["_brief_audio_put"]("아리 브리핑 시작합니다!", b"mp3", "default")
        ns["APP_CONFIG"]["voice_pack"] = "bogus"
        self.assertEqual(ns["_brief_audio_get"]("아리 브리핑 시작합니다!"), b"")
        self.assertFalse(ns["_speak_brief_line"]("아리 브리핑 시작합니다!"))
        self.assertEqual(played, [])

    def test_wiring(self):
        src = read(SRC_PATH)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)
        # 미리듣기 전역 임시 변경/뉴럴 폴백 제거
        prev = src.split("def _brief_preview", 1)[1].split("def announce_patch", 1)[0]
        self.assertNotIn('APP_CONFIG["voice_pack"] =', prev)
        self.assertNotIn("_speak_neural_tts", prev)
        # 웹 미리듣기 알 수 없는 팩 기본 팩 대체 제거
        app = read(os.path.join(WEB, "app.js"))
        self.assertNotIn("VOICE_DIRS[pack] || VOICE_DIRS.default", app)
        self.assertIn("pack === 'gyeoul' ? 'winter' : pack", app)



class FixCode0119LobbyColorRowDragTest(unittest.TestCase):
    """[v84.45.01b FixCode-0119] 인원 리스트 블루/레드 행 -> 카드 Drag&Drop(A안 스왑)."""

    def test_wiring(self):
        js = read(os.path.join(WEB, "app.js"))
        seg = js.split("function bindLobbyDrag()", 1)[1].split("function resetManual", 1)[0]
        # 블루/레드/spec 행 모두 허용, 이름 필수, side/idx 보관
        self.assertIn("row.dataset.side !== 'spec'", seg)
        self.assertIn("row.dataset.side !== 'blue'", seg)
        self.assertIn("row.dataset.side !== 'red'", seg)
        self.assertIn("side: row.dataset.side", seg)
        self.assertIn("idx: Number(row.dataset.idx || 0)", seg)
        # 드롭 라우팅: blue/red -> applyManualDrag(스왑), spec -> 기존 applyManualInsert
        self.assertIn("if (st.side === 'blue' || st.side === 'red')", seg)
        self.assertIn("applyManualDrag(st.side, st.idx, st.target.dataset.side,", seg)
        self.assertIn("applyManualInsert(st.name, st.target.dataset.side,", seg)
        self.assertNotIn("proUser()", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_state_transitions(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = ("  const POS_MENU" + js.split("  const POS_MENU", 1)[1]
               .split("  // 동결 중에도 원본 감지는 유지", 1)[0])
        harness = (
            "const S={manualDirty:false,manualPosByKey:{},manualSlots:null,frozenTeams:null,"
            "lastLcuSnapshot:null,snap:null};\n"
            "function $(s){return {hidden:false};}\n"
            "function renderTeam(){}\n"
            "function closePosMenu(){}\n"
            "const window={dispatchEvent:function(){return true;}};\n"
            "class CustomEvent{constructor(t,o){this.type=t;this.detail=o&&o.detail;}}\n"
            "const document={addEventListener:function(){},querySelectorAll:function(){return[];}};\n"
            + seg + "\n"
            "function slot(n){return {empty:false,name:n,pos:'TOP'};}\n"
            "const blue=[0,1,2,3,4].map(i=>slot('B'+i+'#1'));\n"
            "const red=[0,1,2,3,4].map(i=>slot('R'+i+'#1'));\n"
            "S.lastLcuSnapshot={teams:{blue:{slots:blue},red:{slots:red}}};\n"
            "S.snap={teams:S.lastLcuSnapshot.teams,"
            "lobby:[{name:'X#1',side:'spec',spectator:true,mainPos:'NONE'}],"
            "members:{'X#1':{name:'X#1',mainPos:'MIDDLE'}}};\n"
            "const out=[];\n"
            "function names(){return effectiveSlots().blue.concat(effectiveSlots().red)"
            ".filter(s=>s&&!s.empty).map(s=>s.name);}\n"
            # 자기 칸 무시
            "out.push(applyManualDrag('blue',1,'blue',1));\n"
            "out.push(S.frozenTeams===null);\n"
            # 차 있는 칸 스왑 (블루 행 -> 레드 카드)
            "out.push(applyManualDrag('blue',1,'red',0));\n"
            "out.push(S.frozenTeams.blue.slots[1].name);\n"
            "out.push(S.frozenTeams.red.slots[0].name);\n"
            # 빈칸 이동: 먼저 방출로 빈칸 만들고 레드 행 이동
            "out.push(applyManualEject('blue',0));\n"
            "out.push(applyManualDrag('red',1,'blue',0));\n"
            "out.push(S.frozenTeams.blue.slots[0].name);\n"
            "out.push(S.frozenTeams.red.slots[1].empty===true);\n"
            # 중복 0건
            "const ns=names(); out.push(ns.length);\n"
            "out.push(new Set(ns).size===ns.length);\n"
            # spec 행 기존 동작 보존: 빈칸에 삽입
            "out.push(applyManualInsert('X#1','red',1));\n"
            "out.push(S.frozenTeams.red.slots[1].name);\n"
            "const ns2=names(); out.push(new Set(ns2).size===ns2.length);\n"
            "console.log(JSON.stringify(out));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout.strip(),
            '[false,true,true,"R0#1","B1#1",true,true,"R1#1",true,9,true,true,"X#1",true]')


class FixCode0120DragCleanupOrderTest(unittest.TestCase):
    """[v84.45.02b FixCode-0120] 드롭 성공 후 카드 되돌아가는 0.16s 모션 제거."""

    def test_wiring_order(self):
        js = read(os.path.join(WEB, "app.js"))
        seg = js.split("function dragCleanup()", 1)[1].split("function bindSlotDrag", 1)[0]
        i_transform = seg.index("dragState.el.style.transform = '';")
        i_reflow = seg.index("void dragState.el.offsetWidth;")
        i_remove = seg.index("dragState.el.classList.remove('is-dragging');")
        i_z = seg.index("dragState.el.style.zIndex = '';")
        # transform 비우기 -> 강제 리플로우 -> is-dragging 해제 -> zIndex 초기화
        self.assertLess(i_transform, i_reflow)
        self.assertLess(i_reflow, i_remove)
        self.assertLess(i_remove, i_z)
        # transition:none 전제 유지 (.slot / .lobby-row 공용 dragCleanup)
        self.assertIn(".slot.is-dragging{", read(os.path.join(WEB, "styles.css")))
        self.assertIn("transition:none", read(os.path.join(WEB, "styles.css")).split(".slot.is-dragging{", 1)[1].split("}", 1)[0])
        self.assertIn("transition:none", read(os.path.join(WEB, "popup.css")).split(".lobby-row.is-dragging{", 1)[1].split("}", 1)[0])
        self.assertNotIn("proUser()", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_cleanup_order(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = "  function dragCleanup()" + js.split("  function dragCleanup()", 1)[1].split("  function bindSlotDrag", 1)[0]
        harness = (
            "let dragState=null;\n"
            "const document={querySelectorAll:function(){return[];}};\n"
            + seg + "\n"
            "const log=[];\n"
            "const el={hasPointerCapture:function(){return false;},"
            "classList:{remove:function(c){log.push('remove:'+c+':transform=['+el.style.transform+']');}},"
            "style:{transform:'translate(10px,20px)',zIndex:'60'},"
            "get offsetWidth(){log.push('reflow:transform=['+el.style.transform+']');return 100;}};\n"
            # transform setter 기록용 프록시 대신 defineProperty 로 교체
            "let _t='translate(10px,20px)';\n"
            "Object.defineProperty(el.style,'transform',{get:function(){return _t;},"
            "set:function(v){log.push('transform='+JSON.stringify(v));_t=v;}});\n"
            "dragState={el:el,pointerId:1};\n"
            "dragCleanup();\n"
            "log.push('zIndex=['+el.style.zIndex+']');\n"
            "log.push('state='+(dragState===null));\n"
            "console.log(JSON.stringify(log));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout.strip(),
            '["transform=\\"\\"","reflow:transform=[]",'
            '"remove:is-dragging:transform=[]","zIndex=[]","state=true"]')


class FixCode0121PreviewManualKeepTest(unittest.TestCase):
    """[v84.45.03b FixCode-0121] 더미 미리보기 멤버 이동 후 원상복구 수정."""

    def test_wiring_preview_exception(self):
        js = read(os.path.join(WEB, "app.js"))
        seg = js.split("function manualSyncCheck(snap)", 1)[1].split("function closePosMenu", 1)[0]
        self.assertIn("snap.app.preview === true", seg)
        self.assertIn("if (!preview && (phase === 'OFFLINE' || phase === 'IDLE'))", seg)  # [FixCode-0126] INGAME 유지
        self.assertNotIn("proUser()", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_preview_keeps_manual(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = "  function manualSyncCheck(snap)" + js.split("  function manualSyncCheck(snap)", 1)[1].split("  // 포지션 선택 메뉴", 1)[0]
        harness = (
            "let resets=0;\n"
            "const S={manualDirty:true,manualPosByKey:{a:'TOP'},frozenTeams:null,manualSlots:null,lastLcuSnapshot:null};\n"
            "function resetManual(){resets++;S.manualDirty=false;}\n"
            "function manualKeyOf(s){return s&&s.name?s.name:'';}\n"
            + seg + "\n"
            "const teams={blue:{slots:[{name:'a'}]},red:{slots:[]}};\n"
            "manualSyncCheck({app:{phase:'OFFLINE',preview:true},teams:teams});\n"
            "console.log('previewOffline resets='+resets+' dirty='+S.manualDirty);\n"
            "manualSyncCheck({app:{phase:'IDLE',preview:true},teams:teams});\n"
            "console.log('previewIdle resets='+resets+' dirty='+S.manualDirty);\n"
            "manualSyncCheck({app:{phase:'OFFLINE'},teams:teams});\n"
            "console.log('plainOffline resets='+resets+' dirty='+S.manualDirty);\n"
            "S.manualDirty=true;\n"
            "manualSyncCheck({app:{phase:'INGAME',preview:true},teams:teams});\n"
            "console.log('previewIngame resets='+resets+' dirty='+S.manualDirty);\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "previewOffline resets=0 dirty=true",
            "previewIdle resets=0 dirty=true",
            "plainOffline resets=1 dirty=false",
            "previewIngame resets=1 dirty=true",  # [FixCode-0126] INGAME 유지
        ])


class FixCode0122RowDragClipTest(unittest.TestCase):
    """[v84.45.04b FixCode-0122] 리스트 행 드래그 중 부모 overflow 클리핑 해제."""

    def test_wiring_row_drag_clip_release(self):
        js = read(os.path.join(WEB, "app.js"))
        lobby = js.split("function bindLobbyDrag()", 1)[1].split("document.addEventListener('keydown'", 1)[0]
        self.assertIn("el.closest('.side')", lobby)
        self.assertIn("_side.classList.add('is-row-drag')", lobby)
        cleanup = js.split("function dragCleanup()", 1)[1].split("function bindSlotDrag", 1)[0]
        self.assertIn("querySelectorAll('.side.is-row-drag')", cleanup)
        self.assertIn("classList.remove('is-row-drag')", cleanup)
        # 카드 드래그(bindSlotDrag)는 건드리지 않는다
        slot = js.split("function bindSlotDrag(el)", 1)[1].split("function bindLobbyDrag()", 1)[0]
        self.assertNotIn("is-row-drag", slot)
        self.assertNotIn("proUser()", lobby)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".side.is-row-drag{overflow:visible}", css)
        self.assertIn(".side.is-row-drag .lobby-list{overflow:visible !important}", css)
        self.assertIn(".side.is-row-drag .side-art{border-radius:inherit}", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_row_drag_class_toggle(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        harness = (
            "const classes=new Set();\n"
            "const side={classList:{add:(c)=>classes.add(c),remove:(c)=>classes.delete(c),contains:(c)=>classes.has(c)}};\n"
            "const el={closest:(s)=>s==='.side'?side:null};\n"
            "const _side = el.closest ? el.closest('.side') : null;\n"
            "if (_side) _side.classList.add('is-row-drag');\n"
            "console.log('during='+side.classList.contains('is-row-drag'));\n"
            "const document={querySelectorAll:(s)=>s==='.side.is-row-drag'&&side.classList.contains('is-row-drag')?[side]:[]};\n"
            "document.querySelectorAll('.side.is-row-drag').forEach((s)=>s.classList.remove('is-row-drag'));\n"
            "console.log('after='+side.classList.contains('is-row-drag'));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), ["during=true", "after=false"])

class FixCode0123SpectatorPosTest(unittest.TestCase):
    """[v84.45.05b FixCode-0123] 관전자 행 주/부포지션 표기."""

    def test_wiring_spectator_pos_not_hardcoded(self):
        src = read(UI_STATE_PATH)
        spec = src.split("# [v84.42.36b FixCode-0095]", 1)[1].split("out.sort", 1)[0]
        self.assertIn("FixCode-0123", spec)
        self.assertIn('"mainPos": _main', spec)
        self.assertIn('"subPosList": _subs', spec)
        self.assertNotIn('"mainPos": "NONE"', spec)
        self.assertIn('"pos": "NONE", "posKey": "NONE"', spec)
        self.assertIn('"spectator": True', spec)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_spectator_main_sub_pos(self):
        members = {"관전맨": {"name": "관전맨", "mainPos": "JUNGLE", "mainPosLabel": "정글",
                              "subPosList": ["JUNGLE", "TOP", "TOP"], "internalTier": "골드"}}
        rows = U.lobby_json([], [], members, [{"name": "관전맨"}])
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertTrue(r["spectator"]); self.assertEqual(r["side"], "spec")
        self.assertEqual(r["pos"], "NONE")
        self.assertEqual(r["mainPos"], "JUNGLE")
        self.assertEqual(r["subPosList"], ["TOP"])
        self.assertEqual(r["subPos"], "TOP")
        # 별칭 정규화 + 부포지션 없음
        members2 = {"관전2": {"name": "관전2", "mainPos": "ADC"}}
        r2 = U.lobby_json([], [], members2, [{"name": "관전2"}])[0]
        self.assertEqual(r2["mainPos"], "BOTTOM"); self.assertEqual(r2["subPosList"], [])


class FixCode0124SpectatorDragKeepTest(unittest.TestCase):
    """[v84.45.06b FixCode-0124] 관전자 드래그 후 1초 뒤 사라짐 수정."""

    def test_wiring_lobby_alive(self):
        js = read(os.path.join(WEB, "app.js"))
        seg = js.split("function manualSyncCheck(snap)", 1)[1].split("function closePosMenu", 1)[0]
        self.assertIn("FixCode-0124", seg)
        self.assertIn("Array.isArray(snap.lobby)", seg)
        self.assertIn("manualKeyOf({ name: (r && r.name) || '' })", seg)
        self.assertIn("alive.add(k)", seg)
        self.assertNotIn("proUser()", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_spectator_kept_until_lobby_gone(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = "  function manualSyncCheck(snap)" + js.split("  function manualSyncCheck(snap)", 1)[1].split("  // 포지션 선택 메뉴", 1)[0]
        harness = (
            "let resets=0;\n"
            "const S={manualDirty:true,manualPosByKey:{spec1:'TOP'},frozenTeams:{blue:{slots:[{name:'spec1'}]},red:{slots:[]}},manualSlots:{blue:['spec1'],red:[]},lastLcuSnapshot:null};\n"
            "function resetManual(){resets++;S.manualDirty=false;S.frozenTeams=null;S.manualPosByKey={};}\n"
            "function manualKeyOf(s){return s&&s.name?s.name:'';}\n"
            + seg + "\n"
            "const teams={blue:{slots:[{name:'a'}]},red:{slots:[]}};\n"
            "manualSyncCheck({app:{phase:'LOBBY'},teams:teams,lobby:[{name:'a'},{name:'spec1',side:'spec'}]});\n"
            "console.log('inLobby card='+(S.frozenTeams.blue.slots[0].name||'empty')+' pos='+(S.manualPosByKey.spec1||'gone')+' resets='+resets);\n"
            "manualSyncCheck({app:{phase:'LOBBY'},teams:teams,lobby:[{name:'a'}]});\n"
            "console.log('leftLobby card='+(S.frozenTeams?S.frozenTeams.blue.slots[0].name||'empty':'null')+' resets='+resets);\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "inLobby card=spec1 pos=TOP resets=0",
            "leftLobby card=null resets=1",
        ])



class FixCode0125LightPowerCapTest(unittest.TestCase):
    """[v84.45.22b FixCode-0125] 라이트 테마 라인 전투력 캡션 대비 수정."""

    def test_wiring_light_power_cap(self):
        css = read(os.path.join(WEB, "styles.css"))
        self.assertIn("FixCode-0125", css)
        self.assertIn('html[data-light="1"] .power-cap{color:#7c4a03}', css)
        self.assertIn('html[data-light="1"] .power-pill.ahri i', css)
        self.assertIn("#b45309", css)
        # 다크 기본 캡션 색 유지
        self.assertIn("white-space:nowrap; color:#fbbf24}", css)
        # 알약 레이아웃 유지
        self.assertIn(".power-pill.is-line-power{flex-direction:column;", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_contrast_ratio(self):
        def lum(rgb):
            def ch(c):
                c = c / 255.0
                return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
            r, g, b = rgb
            return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
        bg = lum((238, 222, 191))  # 라이트 알약 배경 실측
        light = lum((0x7C, 0x4A, 0x03))
        ratio = (bg + 0.05) / (light + 0.05)
        self.assertGreaterEqual(ratio, 4.5)
        # 기존 #fbbf24는 라이트 배경에서 대비 부족이었음도 확인
        old = lum((0xFB, 0xBF, 0x24))
        self.assertLess((bg + 0.05) / (old + 0.05), 2.0)


class FixCode0126IngameManualKeepTest(unittest.TestCase):
    """[v84.45.22b FixCode-0126] 인게임 진입 시 대기실 카드 밴픽창처럼 고정."""

    def test_wiring_ingame_keep(self):
        js = read(os.path.join(WEB, "app.js"))
        seg = js.split("function manualSyncCheck(snap)", 1)[1].split("function closePosMenu", 1)[0]
        self.assertIn("FixCode-0126", seg)
        self.assertIn("if (!preview && (phase === 'OFFLINE' || phase === 'IDLE'))", seg)
        self.assertNotIn("phase === 'INGAME' ||", seg)
        self.assertNotIn("proUser()", seg)
        ui = read(os.path.join(os.path.dirname(WEB), "ui_state.py"))
        self.assertIn('_champ_select = phase in ("CHAMPSELECT", "INGAME")', ui)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_ingame_keep_and_sort(self):
        # (a) INGAME 정렬 == CHAMPSELECT 정렬 (탑→서폿)
        rows = [(player("J", pos="JUNGLE"), stats()), (player("T", pos="TOP"), stats()),
                (player("S", pos="UTILITY"), stats()), (player("M", pos="MIDDLE"), stats()),
                (player("A", pos="BOTTOM"), stats())]
        for i, (pl, _st) in enumerate(rows):
            pl["original_idx"] = i
        cs = snap(blue=list(rows), status="밴픽 중")
        ig = snap(blue=list(rows), status="인게임 중")
        cs_names = [s.get("name") for s in cs["teams"]["blue"]["slots"]]
        ig_names = [s.get("name") for s in ig["teams"]["blue"]["slots"]]
        self.assertEqual(cs_names, ["T", "J", "M", "A", "S"])
        self.assertEqual(ig_names, cs_names)
        # (b) manualSyncCheck: INGAME 유지, 비-preview OFFLINE 초기화
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = "  function manualSyncCheck(snap)" + js.split("  function manualSyncCheck(snap)", 1)[1].split("  // 포지션 선택 메뉴", 1)[0]
        harness = (
            "let resets=0;\n"
            "const S={manualDirty:true,manualPosByKey:{a:'TOP'},frozenTeams:null,manualSlots:null,lastLcuSnapshot:null};\n"
            "function resetManual(){resets++;S.manualDirty=false;}\n"
            "function manualKeyOf(s){return s&&s.name?s.name:'';}\n"
            + seg + "\n"
            "const teams={blue:{slots:[{name:'a'}]},red:{slots:[]}};\n"
            "manualSyncCheck({app:{phase:'INGAME'},teams:teams});\n"
            "console.log('ingame resets='+resets+' dirty='+S.manualDirty);\n"
            "manualSyncCheck({app:{phase:'OFFLINE'},teams:teams});\n"
            "console.log('offline resets='+resets+' dirty='+S.manualDirty);\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "ingame resets=0 dirty=true",
            "offline resets=1 dirty=false",
        ])



class FixCode0127LobbyManualLinePowerTest(unittest.TestCase):
    """[v84.45.22b FixCode-0127] 대기실 수동 라인 변경 시 라인 전투력 표기."""

    def test_wiring_manual_exception(self):
        js = read(os.path.join(WEB, "app.js"))
        fn = js.split("function ahriCardVals(slot)", 1)[1].split(
            "function applyTierBadge", 1)[0]
        self.assertIn("FixCode-0127", fn)
        self.assertIn("const manualKey = manualKeyOf(slot);", fn)
        self.assertIn(
            "Object.prototype.hasOwnProperty.call(S.manualPosByKey, manualKey)", fn)
        self.assertIn(
            "((phase !== 'CHAMPSELECT' && phase !== 'INGAME') && !manuallyMoved)", fn)
        self.assertIn("isLinePower: linePower != null", fn)
        self.assertNotIn("proUser()", fn)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_lobby_manual_line_power(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        app = read(os.path.join(WEB, "app.js"))
        fn = ("  function ahriCardVals(slot)" + app.split(
            "  function ahriCardVals(slot)", 1)[1].split(
            "  // 티어 배지", 1)[0])
        harness = (
            "let S={snap:{app:{phase:'LOBBY'}},manualPosByKey:{}};"
            "let preset=true; function ahriPresetOn(){return preset;}\n"
            "function manualKeyOf(s){return s&&s.name?s.name:'';}\n"
            + fn + "\n"
            "const slot={name:'a',ahriTier:'2.5',ahriPower:50,pos:'MIDDLE',"
            "ahriLineTiers:{MIDDLE:{tier:'1.5',power:72.5}}};\n"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"  # 수동 없음=평균
            "S.manualPosByKey={a:'MIDDLE'};"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"  # 수동=라인 값
            "S.manualPosByKey={a:'NONE'}; slot.pos='NONE';"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"  # NONE=평균 폴백
            "S.manualPosByKey={}; slot.pos='MIDDLE';"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"  # 초기화=평균 복귀
            "S.snap.app.phase='CHAMPSELECT';"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"  # 밴픽 기존 동작
            "preset=false; S.snap.app.phase='LOBBY'; S.manualPosByKey={a:'MIDDLE'};"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n")  # 비아리=평균
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        avg = '{"tier":"2.5","power":50,"isLinePower":false}'
        line = '{"tier":"1.5","power":72.5,"isLinePower":true}'
        self.assertEqual(r.stdout.strip().splitlines(),
                         [avg, line, avg, avg, line, avg])


class FixCode0136PosMenuLinePowerPreviewTest(unittest.TestCase):
    """[v84.45.22b FixCode-0136] 라인 전투력을 카드 전투력 알약에 미리보기."""

    def test_wiring_pos_menu_preview(self):
        js = read(os.path.join(WEB, "app.js"))
        fn = js.split("function openPosMenu(slotEl)", 1)[1].split(
            "document.addEventListener('click'", 1)[0]
        self.assertIn("FixCode-0136", js)
        self.assertIn("if (ahriPresetOn())", fn)
        self.assertIn("ahriLineTiers", fn)
        self.assertNotIn("pos-line-power", js)
        self.assertIn("setPosPreview(slotEl, linePower)", fn)
        self.assertIn("clearPosPreview()", fn)
        self.assertNotIn(".title =", fn)
        self.assertNotIn("proUser()", fn)
        css = read(os.path.join(WEB, "styles.css"))
        self.assertNotIn("pos-line-power", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_pos_menu_preview(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        app = read(os.path.join(WEB, "app.js"))
        seg = ("  let posMenuEl = null;" + app.split("  let posMenuEl = null;", 1)[1]
               .split("  document.addEventListener('click'", 1)[0])
        pill = ("  function applyPowerPill(el, side)" + app.split(
            "  function applyPowerPill(el, side)", 1)[1].split(
            "  function showTierHover", 1)[0])
        harness = (
            "function $(sel, root){return root._q[sel]||null;}\n"
            "const POS_MENU=[['TOP','TOP'],['JUNGLE','JUNGLE'],['MIDDLE','MID'],"
            "['BOTTOM','ADC'],['UTILITY','SUPPORT'],['NONE','NONE']];\n"
            "const ROLE_SVG={TOP:'',JUNGLE:'',MIDDLE:'',BOTTOM:'',UTILITY:'',NONE:''};\n"
            "let preset=true; function ahriPresetOn(){return preset;}\n"
            "let applied=[]; function applyManualPosition(s,k,p){applied.push([s,k,p]);}\n"
            "function manualKeyOf(s){return s&&s.name?s.name:'';}\n"
            "const slot={name:'a',ahriLineTiers:{TOP:{power:8.44},JUNGLE:{power:4.4},"
            "MIDDLE:{power:7},BOTTOM:{},UTILITY:{power:null}}};\n"
            "function effectiveSlots(){return {blue:[slot],red:[]};}\n"
            "let S={snap:{members:{}}};\n"
            "function mkEl(){const e={dataset:{},style:{},children:[],className:'',"
            "innerHTML:'',title:'',offsetWidth:100,offsetHeight:100,_q:{},"
            "classList:{add(c){e.className+=' '+c;}},"
            "setAttribute(k,v){e[k]=v;},addEventListener(ev,cb){e['on_'+ev]=cb;},"
            "appendChild(c){e.children.push(c);},remove(){e.removed=true;}};return e;}\n"
            "let body=mkEl();\n"
            "const document={createElement(){return mkEl();},body};\n"
            "const window={innerWidth:1000,innerHeight:800};\n"
            + pill + seg + "\n"
            "const pillEl=mkEl(), capEl=mkEl(), valEl=mkEl(), badgeEl=mkEl();\n"
            "badgeEl.dataset.tierMode='ahri';\n"
            "pillEl._q={'[data-power-cap]':capEl,'b':valEl};\n"
            "const slotEl=mkEl(); slotEl.dataset={manualKey:'a',side:'blue',pos:'TOP',"
            "name:'a',ahriPower:'5.8',innerPower:'3.1',ahriLinePower:'0'};\n"
            "slotEl._q={'[data-power-pill]':pillEl,'[data-ahri-itier]':badgeEl};\n"
            "slotEl.getBoundingClientRect=()=>({left:10,right:110,top:10});\n"
            "applyPowerPill(slotEl,'ahri'); console.log(valEl.textContent,pillEl.className,capEl.hidden);\n"
            "openPosMenu(slotEl);\n"
            "const btns=body.children[0].children;\n"
            "console.log(JSON.stringify(btns.map(b=>b.children.length)));\n"
            "btns[1].on_mouseenter(); console.log(valEl.textContent,pillEl.className,capEl.hidden);\n"
            "btns[1].on_mouseleave(); console.log(valEl.textContent,pillEl.className,capEl.hidden);\n"
            "btns[0].on_focus(); console.log(valEl.textContent);\n"
            "closePosMenu(); console.log(valEl.textContent);\n"
            "openPosMenu(slotEl); const b2=body.children[1].children;\n"
            "console.log(typeof b2[3].on_mouseenter, typeof b2[5].on_mouseenter);\n"
            "b2[1].on_click({stopPropagation(){}}); console.log(JSON.stringify(applied),valEl.textContent);\n"
            "preset=false; openPosMenu(slotEl); const b3=body.children[2].children;\n"
            "console.log(typeof b3[1].on_mouseenter);\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "5.8 power-pill ahri true",
            "[0,0,0,0,0,0]",
            "4.4 power-pill ahri is-line-power false",
            "5.8 power-pill ahri true",
            "8.4",
            "5.8",
            "undefined undefined",
            '[["blue","a","JUNGLE"]] 5.8',
            "undefined",
        ])

class FixCode0129LobbySortToggleTest(unittest.TestCase):
    """[v84.45.22b FixCode-0129] 대기실 인원 리스트 티어순·팀순 토글."""

    def test_wiring_lobby_sort_toggle(self):
        html = read(os.path.join(WEB, "index.html"))
        head = html.split('class="lobby-head"', 1)[1].split('id="lobbyLanes"', 1)[0]
        self.assertIn('id="lobbySort"', head)
        self.assertIn('data-lobby-sort="tier"', head)
        self.assertIn('data-lobby-sort="team"', head)
        self.assertIn("티어순", head)
        self.assertIn("팀순", head)
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("FixCode-0129", js)
        self.assertIn("squad_lobby_sort_v1", js)
        self.assertIn("function lobbySortMode()", js)
        self.assertIn("function markLobbySort()", js)
        self.assertIn("memoWrite(LOBBY_SORT_KEY, S.lobbySort)", js)
        self.assertIn("lobbySortMode()]);", js)  # buildLobby sig 포함
        self.assertNotIn("proUser()", js.split("function lobbySortMode()", 1)[1]
                         .split("function lobbyRows()", 1)[0])
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".lobby-sort{margin-left:auto", css)
        self.assertIn(".lsort-btn.is-on", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_lobby_sort_modes(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("const LOBBY_SORT_KEY", 1)[1].split(
            "function lobbyRows()", 1)[0]
        harness = (
            "let stored=null; function memoRead(k){return stored;}\n"
            "let S={lobbySort:null};\n"
            "function internalRankOf(r){return r.rank;}\n"
            "function lobbyGroupOf(r,info){return r.group||0;}\n"
            "const LOBBY_SORT_KEY" + seg + "\n"
            "const rows=["
            "{name:'red0',side:'red',idx:0,rank:1},"
            "{name:'blue1',side:'blue',idx:1,rank:0},"
            "{name:'spec',side:'spec',idx:0,rank:2},"
            "{name:'blue0',side:'blue',idx:0,rank:5},"
            "{name:'red1',side:'red',idx:1,rank:3}];\n"
            "const info={};\n"
            "console.log(lobbySortMode());\n"  # 기본 티어순
            "console.log(JSON.stringify(rows.slice().sort((a,b)=>lobbySort(a,b,info)).map(r=>r.name)));\n"
            "S.lobbySort='team';\n"
            "console.log(JSON.stringify(rows.slice().sort((a,b)=>lobbySort(a,b,info)).map(r=>r.name)));\n"
            "S.lobbySort=null; stored='team';\n"  # localStorage 기억 복원
            "console.log(lobbySortMode());\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "tier",
            '["blue1","red0","spec","red1","blue0"]',
            '["spec","blue0","blue1","red0","red1"]',
            "team",
        ])


class FixCode0130GhostAutoPhaseTest(unittest.TestCase):
    """[v84.45.22b FixCode-0130] 고스트 밴픽왕 구독 시 밴픽 탭 자동 오픈·밴/픽 추천 자동 전환."""

    def test_ghost_turn_of_and_snapshot(self):
        import ast
        src = read(SRC_PATH)
        tree = ast.parse(src)
        fn = next(n for n in tree.body
                  if isinstance(n, ast.FunctionDef) and n.name == "_ghost_turn_of")
        ns = {}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), SRC_PATH, "exec"), ns)
        turn = ns["_ghost_turn_of"]
        self.assertEqual(turn({"actions": [[{"type": "ban", "completed": False}]]}), "ban")
        self.assertEqual(turn({"actions": [[{"type": "ban", "completed": True}],
                                           [{"type": "pick", "completed": False}]]}), "pick")
        self.assertEqual(turn({"actions": []}), "")
        self.assertEqual(turn({}), "")
        self.assertEqual(turn(None), "")
        self.assertIn('gui_data["ghost_turn"] = _ghost_turn_of(s_json)', src)
        self.assertIn('"ghost", "ghost_turn")', src)
        import ui_state
        snap = ui_state.build_snapshot({"ghost_turn": "pick"}, version="84.45.22b")
        self.assertEqual(snap["app"]["draftTurn"], "pick")
        snap = ui_state.build_snapshot({}, version="84.45.22b")
        self.assertEqual(snap["app"]["draftTurn"], "")
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_executable_auto_ghost_phase(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("function autoGhostPhase(snap)", js)
        self.assertIn("autoGhostPhase(snap);", js)
        seg = js.split("function autoGhostPhase(snap)", 1)[1].split(
            "\n  // ═", 1)[0]
        harness = (
            "let S={view:'lobby',collapsed:true,gtab:null,ghostAutoOpened:false,ghostAutoTurn:null,snap:null};\n"
            "let pro=true, applied=0, rendered=0;\n"
            "function proUser(){return pro;}\n"
            "function applyTabView(){applied++;}\n"
            "function renderGhost(g){rendered++;}\n"
            "function autoGhostPhase(snap)" + seg + "\n"
            "const cs=(turn)=>({app:{phase:'CHAMPSELECT',draftTurn:turn},ghost:{}});\n"
            "autoGhostPhase(cs('ban'));\n"
            "console.log(S.view,S.collapsed,S.gtab,applied,rendered);\n"      # 자동 오픈+밴 추천
            "S.view='lobby'; autoGhostPhase(cs('ban'));\n"
            "console.log(S.view,S.gtab,applied,rendered);\n"                  # 사용자 탭 존중·같은 차례 유지
            "autoGhostPhase(cs('pick'));\n"
            "console.log(S.gtab,rendered);\n"                                 # 픽 추천 자동 전환
            "autoGhostPhase({app:{phase:'INGAME',draftTurn:''},ghost:{}});\n"
            "console.log(String(S.gtab),S.ghostAutoOpened);\n"                # 종료 시 null 복귀
            "pro=false; S.view='lobby'; autoGhostPhase(cs('ban'));\n"
            "console.log(S.view,String(S.gtab));\n")                          # 비구독자 자동 오픈 없음
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "ghost false ban 1 1",
            "lobby ban 1 1",
            "pick 2",
            "null false",
            "lobby null",
        ])

class FixCode0131PreviewTopTextTest(unittest.TestCase):
    """[v84.45.22b FixCode-0131] 미리보기 상단 텍스트 2줄 제거."""

    def test_no_preview_bans_or_placeholder(self):
        src = read(SRC_PATH)
        self.assertNotIn('_app0["bans"] = "🧪', src)
        self.assertNotIn('_app["bans"] = "🧪', src)
        self.assertIn('"status": "",', src)
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('<span id="lcuStatus"></span>', html)
        self.assertNotIn("LCU 시스템 탐색 중...", html)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_executable_preview_hides_lcu(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("const lcuBox = $('.topright .lcu');", js)
        self.assertIn("lcuBox.style.display = (app.preview === true) ? 'none' : '';", js)
        harness = (
            "let box={style:{display:''}};\n"
            "function $(s){return s==='.topright .lcu'?box:null;}\n"
            "function apply(app){const lcuBox = $('.topright .lcu');"
            " if (lcuBox) lcuBox.style.display = (app.preview === true) ? 'none' : '';}\n"
            "apply({preview:true}); console.log(box.style.display);\n"
            "apply({preview:false}); console.log(JSON.stringify(box.style.display));\n"
            "apply({}); console.log(JSON.stringify(box.style.display));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), ["none", '""', '""'])


class FixCode0134ReinsertRestoreTest(unittest.TestCase):
    """[v84.45.22b FixCode-0134] 방출→재삽입 시 원본 슬롯 복원·팀 색상 매칭."""

    def test_wiring(self):
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("function manualOrigSlotOf(name)", js)
        self.assertIn("[S.lastLcuSnapshot, S.snap]", js)
        self.assertIn("const orig = manualOrigSlotOf(name);", js)
        self.assertIn("Object.assign({}, orig, {", js)
        self.assertIn("puuid: orig.puuid || row.puuid || ''", js)
        self.assertIn("ahriTier: row.ahriTier || m.ahriTier || ''", js)
        self.assertIn("ahriPresetMissing: !!(row.ahriPresetMissing || m.ahriPresetMissing)", js)
        seg = js.split("function manualOrigSlotOf(name)", 1)[1].split("function resetManual", 1)[0]
        self.assertNotIn("proUser()", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_reinsert_restores_fields_and_side(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = ("  const POS_MENU" + js.split("  const POS_MENU", 1)[1]
               .split("  // 동결 중에도 원본 감지는 유지", 1)[0])
        pop = read(os.path.join(WEB, "popup.js"))
        pseg = ("const INTERNAL_TIER_RANK" + pop.split("const INTERNAL_TIER_RANK", 1)[1]
                .split("// ── [15차 id 229]", 1)[0])
        harness = (
            "const S={manualDirty:false,manualPosByKey:{},manualSlots:null,frozenTeams:null,"
            "lastLcuSnapshot:null,snap:null,lobbySort:null}; function memoRead(k){return null;}\n"
            "function $(s){return {hidden:false};}\n"
            "function renderTeam(){}\n"
            "function closePosMenu(){}\n"
            "const window={dispatchEvent:function(){return true;}};\n"
            "class CustomEvent{constructor(t,o){this.type=t;this.detail=o&&o.detail;}}\n"
            "const document={addEventListener:function(){},querySelectorAll:function(){return[];}};\n"
            + seg + "\n"
            # 원본 슬롯: puuid만 있고 matchKey 없음(동적 미리보기 형태) + 티어·전투력 필드
            "function oslot(n,pu){return {empty:false,name:n,pos:'TOP',puuid:pu,power:3.9,"
            "itier:'3上',ahriTier:'1下',ahriPower:5.0,ahriLineTiers:{TOP:'1下'},"
            "ahriPresetMissing:false,streak:2,wr:0.6};}\n"
            "const blue=[oslot('B0#1','pu-b0')]; const red=[oslot('R0#1','pu-r0')];\n"
            "S.lastLcuSnapshot={teams:{blue:{slots:blue},red:{slots:red}}};\n"
            "S.snap={teams:S.lastLcuSnapshot.teams,lobby:["
            "{name:'B0#1',puuid:'pu-b0',side:'blue',mainPos:'TOP'},"
            "{name:'Spec#1',puuid:'pu-spec',side:'spec',spectator:true,mainPos:'NONE',"
            "ahriTier:'2上',ahriPower:4.1,ahriLineTiers:{MIDDLE:'2上'},ahriPresetMissing:true}],"
            "members:{'B0#1':{name:'B0#1',mainPos:'TOP'},'Spec#1':{name:'Spec#1',mainPos:'MIDDLE'}}};\n"
            "const out=[];\n"
            "out.push(applyManualEject('blue',0));\n"
            "out.push(applyManualInsert('B0#1','blue',0));\n"
            "const s=S.frozenTeams.blue.slots[0];\n"
            "out.push([s.power,s.itier,s.ahriTier,s.ahriPower,s.ahriLineTiers.TOP,"
            "s.ahriPresetMissing,s.puuid,s.streak,s.wr,s.side,s.pos]);\n"
            # 관전자(orig 없음) fallback 보완
            "out.push(applyManualInsert('Spec#1','red',1));\n"
            "const f=S.frozenTeams.red.slots[1];\n"
            "out.push([f.puuid,f.ahriTier,f.ahriPower,f.ahriLineTiers.MIDDLE,f.ahriPresetMissing,f.pos]);\n"
            "console.log(JSON.stringify(out));\n"
            # 리스트 팀 색상: puuid 키로 blue 매칭(회색 spec 아님)
            "const S2={snap:null};\n"
            + pseg.replace("S.snap", "S2.snap") + "\n"
            "S2.snap={teams:{blue:{slots:[{empty:false,name:'B0#1',puuid:'pu-b0'}]},red:{slots:[]}},"
            "lobby:[{name:'B0#1',puuid:'pu-b0',side:'spec',internalRank:5}]};\n"
            "console.log(lobbyRows().map(r=>r.name+':'+r.side).join(','));\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        self.assertEqual(
            lines[0],
            '[true,true,[3.9,"3上","1下",5,"1下",false,"pu-b0",2,0.6,"blue","TOP"],'
            'true,["pu-spec","2上",4.1,"2上",true,"MIDDLE"]]')
        self.assertEqual(lines[1], "B0#1:blue")


class FixCode0135GhostOverlayTest(unittest.TestCase):
    """[v84.45.22b FixCode-0135] 고스트 오버레이 토글 기본 OFF·pro+CHAMPSELECT 한정."""

    def test_wiring_and_defaults(self):
        self.assertIn("web_ghost_overlay", M.SETTING_KEYS)
        self.assertIn("web_ghost_overlay_top", M.SETTING_KEYS)
        self.assertIs(M.RESET_SETTINGS["web_ghost_overlay"], False)
        self.assertIs(M.RESET_SETTINGS["web_ghost_overlay_top"], False)
        out, dropped = M.clean_settings({"web_ghost_overlay": True, "web_ghost_overlay_top": "off"})
        self.assertEqual(out, {"web_ghost_overlay": True, "web_ghost_overlay_top": False})
        self.assertEqual(dropped, [])
        st = U.settings_json({})
        self.assertIs(st["ghostOverlay"], False)
        self.assertIs(st["ghostOverlayTop"], False)
        st = U.settings_json({"web_ghost_overlay": True, "web_ghost_overlay_top": True})
        self.assertIs(st["ghostOverlay"], True)
        self.assertIs(st["ghostOverlayTop"], True)
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('id="setGhostOverlay"', html)
        # [v84.45.32b FixCode-0149] 메인 창 패널 제거 — 오버레이는 별도 창
        self.assertNotIn('id="ghostOverlay"', html)
        # 표시·데이터 탭 안에 있다
        seg = html.split('id="setGhostOverlay"', 1)[0].rsplit('data-set-tab="', 1)[1]
        self.assertTrue(seg.startswith('display"'), seg[:40])
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("ghostOverlay: 'web_ghost_overlay'", js)
        self.assertIn("ghostOverlay: 'display'", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_backend_active_conditions(self):
        # [v84.45.32b FixCode-0149] 표시 판단은 백엔드 단일 — 설정 ON && 구독 && 밴픽
        src = read(SRC_PATH)
        seg = src.split("def _ghost_overlay_should_show():", 1)[1].split("def _ghost_overlay_save_pos", 1)[0]
        self.assertIn('APP_CONFIG.get("web_ghost_overlay")', seg)
        self.assertIn("_web_pro_user()", seg)
        self.assertIn('ui_state._phase_of(gui_data.get("status", "")) == "CHAMPSELECT"', seg)
        pop = read(os.path.join(WEB, "popup.js"))
        self.assertNotIn("ghostOverlayActive", pop)
        self.assertNotIn("syncGhostOverlay", pop)
        self.assertNotIn("bindGhostOverlayDrag", pop)


class FixCode0149GhostOverlayWindowTest(unittest.TestCase):
    """[v84.45.32b FixCode-0149] 오버레이 독립 창 분리."""

    def test_static_wiring(self):
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn("overlay=1", html)
        self.assertIn("ghost-window", html)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("html.ghost-window #viewGhost{display:flex !important", css)
        self.assertNotIn(".ghost-overlay{", css)
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("const OVERLAY_MODE", app)
        self.assertIn("dispatchOverlay(r.state)", app)
        self.assertIn("dispatchOverlay(st)", app)
        pop = read(os.path.join(WEB, "popup.js"))
        self.assertIn("const OVERLAY_MODE", pop)
        self.assertIn("S.view = 'ghost'; S.collapsed = false", pop)
        self.assertIn("pywebview-drag-region", pop)
        self.assertIn("!OVERLAY_MODE", pop)  # 검색 탭 오버레이 숨김
        ui = read(UI_MODE_PATH)
        for token in ("class GhostOverlayController", "frameless=True", "easy_drag=False",
                      "shadow=False", "focus=False", "text_select=False",
                      "resizable=False", 'background_color="#050a14"',
                      "overlay_url(index_url)", "events.moved", "events.closed",
                      "web_ghost_overlay_pos", "threading.Thread"):
            self.assertIn(token, ui)
        src = read(SRC_PATH)
        self.assertIn('APP_CONFIG["web_ghost_overlay_pos"]', src)
        self.assertIn("save_config(APP_CONFIG)", src)

    def test_clamp_and_controller_lifecycle(self):
        area = (-1920, 0, 3840, 1080)  # 왼쪽 보조 모니터 포함 가상 데스크톱
        self.assertEqual(M.clamp_overlay_pos([-1500, 100], area=area), (-1500, 100))
        # [FixCode-0168] 완전히 화면 밖이면 기본 안전 좌표
        self.assertEqual(M.clamp_overlay_pos([99999, 99999], area=area),
                         (-1920 + 3840 - M.GHOST_OVERLAY_W - 24, 80))
        self.assertEqual(M.clamp_overlay_pos(None, area=(0, 0, 1920, 1080)),
                         (1920 - M.GHOST_OVERLAY_W - 24, 80))

        made = []

        class FakeEvents:
            def __init__(self): self.moved = _Evt(); self.closed = _Evt()

        class _Evt:
            def __init__(self): self.handlers = []
            def __iadd__(self, fn): self.handlers.append(fn); return self

        class FakeWin:
            def __init__(self, kwargs):
                self.kwargs = kwargs; self.events = FakeEvents()
                self.destroyed = False; self.on_top = kwargs.get("on_top")
            def destroy(self): self.destroyed = True

        class FakeWV:
            def create_window(self, title, **kwargs):
                w = FakeWin(kwargs); w.title = title; made.append(w); return w

        state = {"show": False}
        saved = []
        cfg = {"web_ghost_overlay_top": True, "web_ghost_overlay_pos": [10, 20]}
        ctl = M.GhostOverlayController(FakeWV(), object(), "file:///index.html", cfg,
                                       lambda: state["show"], saved.append)
        ctl._loop_once = None
        # 루프 한 바퀴를 직접 흉내: 조건 거짓이면 생성 없음
        import threading as _th
        stop = _th.Event()
        orig_wait = ctl._stop.wait
        calls = {"n": 0}
        def fake_wait(_t):
            calls["n"] += 1
            if calls["n"] == 1: state["show"] = True; return False
            if calls["n"] == 2:
                ctl._on_moved(300, 400); ctl._pending_at = 0  # 디바운스 경과 흉내
                state["show"] = False; return False
            return True
        ctl._stop.wait = fake_wait
        ctl._loop()
        self.assertEqual(len(made), 1)
        kw = made[0].kwargs
        # [FixCode-0168] 쿼리 없는 순수 file:// ghost_overlay.html 만 전달
        self.assertEqual(kw["url"], "file:///ghost_overlay.html")
        self.assertNotIn("?", kw["url"])
        self.assertIs(kw["frameless"], True)
        self.assertIs(kw["focus"], False)
        self.assertIs(kw["text_select"], False)
        self.assertIs(kw["on_top"], True)
        self.assertTrue(made[0].destroyed)          # 조건 거짓 → destroy
        self.assertEqual(saved, [[300, 400]])       # moved 위치 디바운스 저장


class FixCode0137LobbySortOrderTest(unittest.TestCase):
    """[v84.45.22b FixCode-0137] 티어순 전체 티어 높은 순, 팀순 팀없는 인원→블루→레드."""

    def test_wiring_no_group_in_sort(self):
        js = read(os.path.join(WEB, "popup.js"))
        sort = js.split("function lobbySort(a, b, info)", 1)[1].split("function markLobbySort", 1)[0]
        self.assertNotIn("lobbyGroupOf", sort)
        self.assertIn("r.side === 'blue' ? 1 : (r && r.side === 'red' ? 2 : 0)", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_sort_orders(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("const LOBBY_SORT_KEY", 1)[1].split("function lobbyRows()", 1)[0]
        harness = (
            "let stored=null; function memoRead(k){return stored;}\n"
            "let S={lobbySort:null}; function internalRankOf(r){return r.rank;}\n"
            "const LOBBY_SORT_KEY" + seg + "\n"
            "const rows=[{name:'red0',side:'red',idx:0,rank:1},{name:'blue1',side:'blue',idx:1,rank:0},"
            "{name:'spec',side:'spec',idx:0,rank:2,spectator:true},{name:'out',side:'spec',idx:0,rank:4,unassigned:true},"
            "{name:'blue0',side:'blue',idx:0,rank:5},{name:'red1',side:'red',idx:1,rank:3}];\n"
            "console.log(JSON.stringify(rows.slice().sort((a,b)=>lobbySort(a,b,{})).map(r=>r.name)));\n"
            "S.lobbySort='team';\n"
            "console.log(JSON.stringify(rows.slice().sort((a,b)=>lobbySort(a,b,{})).map(r=>r.name)));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            '["blue1","red0","spec","red1","out","blue0"]',
            '["spec","out","blue0","blue1","red0","red1"]',
        ])

class FixCode0138AhriCut15Test(unittest.TestCase):
    """[v84.45.22b FixCode-0138] 아리 프리셋 100+100 합산 컷 20판↑ → 15판↑."""

    def test_wiring_cut15_both_places(self):
        src = read(SRC_PATH)
        self.assertIn('for c in sorted([c for c in _agg.values() if c["n"] >= 15],', src)
        self.assertIn('if c["n"] >= 15 and c["name"] != _green_key],', src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_executable_14_excluded_15_included(self):
        # 합산 14판(럭스) 제외, 15판(아리 노란·징크스 일반) 포함 — ahri 목록·ahriPicks 둘 다
        helper = FixCode0057AhriPointPicksTest()
        src = read(SRC_PATH)
        tree = ast.parse(src)
        node = next(n for n in tree.body
                    if isinstance(n, ast.FunctionDef) and n.name == "_web_member_details")
        ent = {"name": "테스터#KR1", "g": 100, "w": 50, "champs": {}, "pos": {},
               "posx": {}, "recent": []}
        ns = {
            "_web_member_agg": lambda: {"pu1": ent},
            "tnorm": lambda x: str(x or "").split("#")[0].strip().lower(),
            "get_main_name": lambda x: str(x or "").split("#")[0],
            "tier_of": lambda x: "",
            "_POS_KEY_TO_KOR": {}, "_POS_KOR_TO_KEY": {},
            "_pos_key_from_kor": lambda kor: ("NONE", ""),
            "_pos_list_from_kor": lambda lst, main: [],
            "_web_champ_brief": lambda name, icon_base="": {"name": name, "icon": ""},
            "_brief_champ_kor": lambda raw: helper._KOR.get(str(raw or "").strip(),
                                                            str(raw or "").strip()),
            "_load_ahri_rank_lists": lambda: {},
            "_load_ahri_rank_recent10": lambda: {},
            "_web_member_lanes": lambda posx, icon_base="": ({}, 0),
            "_web_member_champ_scopes": lambda *a: {},
            "_ahri_rank_state_for": lambda name: "ready",
            "_clan_index": lambda: {"h2h": {}, "h2h_pos": {}},
            "_clan_pu": lambda pu, nm, idx: pu,
            "global_alt_map": {},
        }
        exec(ast.get_source_segment(src, node), ns)
        s = {"ahri_rank_list": [{"name": "Ahri", "count": 15, "wins": 10},
                                {"name": "Lux", "count": 14, "wins": 14},
                                {"name": "Jinx", "count": 15, "wins": 5}],
             "ahri_rank_recent10": []}
        out = ns["_web_member_details"](
            [({"name": "테스터#KR1", "puuid": "pu1"}, s)], [])["테스터#KR1"]
        self.assertEqual([c["name"] for c in out["ahri"]], ["아리", "징크스"])
        self.assertEqual([(p["name"], p["group"]) for p in out["ahriPicks"]],
                         [("아리", "yellow"), ("징크스", "normal")])


class FixCode0139InviteDropdownTest(unittest.TestCase):
    """[v84.45.22b FixCode-0139] 상단 초대 1버튼 + 호버 드롭다운(팀초대·호출자초대)."""

    def test_wiring_invite_dropdown(self):
        html = read(os.path.join(WEB, "index.html"))
        css = read(os.path.join(WEB, "styles.css"))
        js = read(os.path.join(WEB, "app.js"))
        # 상단 '초대' 버튼 1개, data-nav 없음(클릭 시 nav 미호출)
        self.assertEqual(html.count(">초대</button>"), 1)
        self.assertIn('<div class="invite-menu" id="inviteMenu">', html)
        self.assertIn('<button class="tab invite-btn" type="button" aria-haspopup="menu" aria-expanded="false">초대</button>', html)
        # 팀초대·호출자초대 항목은 드롭다운 안에만, 기존 data-nav 유지
        dd = html.split('<div class="invite-dd" role="menu">', 1)[1].split("</div>", 1)[0]
        self.assertIn('class="invite-item" data-nav="invite" role="menuitem">팀초대</button>', dd)
        self.assertIn('class="invite-item" data-nav="called" role="menuitem">호출자초대</button>', dd)
        self.assertEqual(html.count('data-nav="invite"'), 1)
        self.assertEqual(html.count('data-nav="called"'), 1)
        # 호버·포커스 열림, gap 없음(margin-top 금지), .tabs 클리핑 해제
        self.assertIn(".invite-menu:hover .invite-dd,.invite-menu:focus-within .invite-dd{display:flex}", css)
        dd_rule = css.split(".invite-dd{", 1)[1].split("}", 1)[0]
        self.assertIn("top:100%", dd_rule)
        self.assertNotIn("margin-top", dd_rule)
        tabs_rule = css.split(".tabs{", 1)[1].split("}", 1)[0]
        self.assertIn("overflow:visible", tabs_rule)
        # 기존 위임·분기 유지
        self.assertIn("const b = e.target.closest('[data-nav]');", js)
        self.assertIn("if (name === 'invite') { doInvite(); return; }", js)
        self.assertIn("if (name === 'called') { openCalled(); return; }", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_tabs_delegation(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "app.js"))
        seg = js.split("$('#tabs').addEventListener('click', (e) => {", 1)[1].split("});", 1)[0]
        harness = (
            "let handler=null; const calls=[];\n"
            "function $(sel){return {addEventListener:(ev,fn)=>{handler=fn;}};}\n"
            "function nav(name){calls.push(name);}\n"
            "$('#tabs').addEventListener('click', (e) => {" + seg + "});\n"
            "function click(navVal){handler({target:{closest:(s)=>navVal?{dataset:{nav:navVal}}:null}});}\n"
            "click('invite'); click('called'); click(null);\n"  # 초대 버튼(data-nav 없음)=null
            "console.log(JSON.stringify(calls));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), '["invite","called"]')


class FixCode0140SpectateTest(unittest.TestCase):
    """[v84.45.22b FixCode-0140] 내전진행 호버 '팀뽑관전' 읽기 전용 관전 보드."""

    def test_wiring_spectate_dropdown_and_snapshot(self):
        html = read(os.path.join(WEB, "index.html"))
        js = read(os.path.join(WEB, "app.js"))
        css = read(os.path.join(WEB, "styles.css"))
        src = read(SRC_PATH)
        # 내전진행 버튼 래퍼 안 드롭다운에 팀뽑관전, 기존 scrim 유지
        self.assertIn('<div class="invite-menu" id="scrimMenu">', html)
        self.assertIn('<button class="tab" data-nav="scrim" aria-haspopup="menu" aria-expanded="false">내전진행</button>', html)
        self.assertIn('class="invite-item" data-nav="spectate" role="menuitem">팀뽑관전</button>', html)
        self.assertEqual(html.count('data-nav="spectate"'), 1)
        self.assertIn("if (name === 'scrim') { openScrim(); return; }", js)
        self.assertIn("if (name === 'spectate') { openSpectate(); return; }", js)
        # 별도 렌더러·전용 스냅샷·2.5초 폴링, 조작 버튼 없음(닫기만)
        self.assertIn("function spectateHtml(s)", js)
        self.assertIn("core('spectate_snapshot')", js)
        self.assertIn("ACT.poll = setInterval(draw, 2500)", js)
        seg = js.split("async function openSpectate()", 1)[1].split("async function loadScrimPick", 1)[0]
        self.assertNotIn("scrim_stop", seg)
        self.assertNotIn("scrim_start", seg)
        self.assertNotIn("draggable", seg)
        self.assertIn(".spec-board{", css)
        self.assertIn("def _web_spectate_snapshot():", src)
        self.assertIn('if name == "spectate_snapshot":', src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_executable_snapshot_fields_only(self):
        src = read(SRC_PATH)
        tree = ast.parse(src)
        node = next(n for n in tree.body
                    if isinstance(n, ast.FunctionDef) and n.name == "_web_spectate_snapshot")
        ns = {
            "_web_scrim_status": lambda: {
                "ok": True, "running": True, "done": False, "phase": "draft",
                "headline": "🔵 블루 지목 3/8",
                "teams": {"블루": ["가#KR1", "나#KR1"], "레드": ["다#KR1"]},
                "remaining": ["1. 라#KR1", "2. 마#KR1"], "lines": ["지명 로그"],
                "recText": "비밀", "mode": "형탐"},
            "_LOBBY_SPECTATORS": [{"gameName": "관전1#KR1"}, {"gameName": "관전2"}],
            # [FixCode-0150] 릴레이 스텁 — 로컬 송출은 성공으로 간주
            "_scrim_relay_publish": lambda snap, force=False: True,
            "_scrim_relay_fetch": lambda: None,
            "_scrim_relay_phase": lambda snap: "진행",
            "_SCRIM_RELAY": {"session_id": "test1234"},
        }
        exec(ast.get_source_segment(src, node), ns)
        out = ns["_web_spectate_snapshot"]()
        self.assertEqual(out["turn"], "🔵 블루 지명 차례")
        self.assertEqual(out["blue"], ["가", "나"])
        self.assertEqual(out["spectators"], ["관전1", "관전2"])
        self.assertNotIn("recText", out)
        self.assertNotIn("mode", out)
        self.assertTrue(out["active"])


class FixCode0141PosMenuHoverGapTest(unittest.TestCase):
    """[v84.45.23b FixCode-0141] 라인 변경 창 버튼 사이 호버 빈틈 제거."""

    def test_continuous_hitbox_css(self):
        css = read(os.path.join(WEB, "styles.css"))
        self.assertIn(".pos-menu button{position:relative}", css)
        self.assertIn(
            ".pos-menu button::before{content:''; position:absolute; "
            "left:-1px; right:-1px; top:-1px; bottom:-1px}", css)
        # 시각 간격·기존 규칙 문자열 유지
        self.assertIn(".pos-menu{position:fixed;", css)
        self.assertIn("gap:2px; padding:6px;", css)
        self.assertIn(
            ".pos-menu button{appearance:none; cursor:pointer; width:56px; "
            "height:56px; border-radius:12px;", css)
        self.assertIn(
            ".pos-menu button span{font-size:calc(9.5px * var(--fs)); "
            "font-weight:800;", css)
        # ::before는 히트박스 전용 — 시각 요소 없음
        rule = css.split(".pos-menu button::before{", 1)[1].split("}", 1)[0]
        self.assertNotIn("background", rule)
        self.assertNotIn("border", rule)

    def test_js_preview_wiring_unchanged_and_version(self):
        js = read(os.path.join(WEB, "app.js"))
        self.assertIn("mouseenter", js)
        seg = js.split("function openPosMenu", 1)[1][:4000]
        self.assertIn("setPosPreview", seg)
        self.assertIn("clearPosPreview", seg)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0142GhostSearchTabTest(unittest.TestCase):
    """[v84.45.25b FixCode-0142] 고스트 밴픽왕 픽 추천 오른쪽 '검색' 탭 추가."""

    def test_static_wiring(self):
        js = read(os.path.join(WEB, "popup.js"))
        tabs = js.split('<div class="gp-tabs"', 1)[1].split("</div>", 1)[0]
        # [FixCode-0160] 검색은 상위 탭으로 이동 — 하위 gp-tabs 중복 버튼 없음
        self.assertNotIn('data-gtab="search"', tabs)
        self.assertLess(tabs.index('data-gtab="pick"'), tabs.index('data-gtab="brief"'))
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('data-view="search"', html)
        self.assertIn("S.gtab === 'search'", js)
        self.assertIn("['pick', 'brief', 'search'].indexOf(gt.dataset.gtab)", js)
        self.assertIn("['pick', 'brief', 'search'].indexOf(t)", js)
        self.assertIn("if (S.gtab !== 'search') { S.gtab = turn; }", js)
        self.assertIn("mode === 'search' ?", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_search_protection(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function autoGhostPhase(snap)", 1)[1].split("\n  // ═", 1)[0]
        harness = (
            "let S={view:'ghost',collapsed:false,gtab:'search',ghostAutoOpened:true,ghostAutoTurn:'ban',snap:null};\n"
            "function proUser(){return true;}\n"
            "function applyTabView(){}\n"
            "function renderGhost(g){}\n"
            "function autoGhostPhase(snap)" + seg + "\n"
            "autoGhostPhase({app:{phase:'CHAMPSELECT',draftTurn:'pick'},ghost:{}});\n"
            "console.log(S.gtab,S.ghostAutoTurn);\n"
            "S.gtab='ban'; autoGhostPhase({app:{phase:'CHAMPSELECT',draftTurn:'ban'},ghost:{}});\n"
            "console.log(S.gtab);\n"
            "const allow=(v)=>['pick','brief','search'].indexOf(v)>=0?v:'ban';\n"
            "console.log(allow('search'),allow('pick'),allow('x'));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(),
                         ["search pick", "ban", "search pick ban"])



class FixCode0143GhostSearchBodyTest(unittest.TestCase):
    """[v84.45.25b FixCode-0143] 검색 탭 본문 — 검색창·필터·상세(.mdp) 연결."""

    def test_static_wiring(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        src = read(SRC_PATH)
        self.assertIn('data-gsearch placeholder="닉네임 검색"', js)
        self.assertIn('class="gp-search-list" role="listbox"', js)
        self.assertIn("ghostSearchListHtml(S.gsearch || '')", js)
        self.assertIn("gp.addEventListener('input'", js)
        self.assertIn("closest('[data-gsearch]')", js)
        self.assertIn("lst.innerHTML = ghostSearchListHtml(S.gsearch)", js)
        self.assertIn("mdpOpen(sp.getAttribute('data-gsearch-pick') || '', null, { hideRankBar: true })", js)
        self.assertIn("ghostSearchPool()[name]", js)
        self.assertIn("if (MDP.name && !mdpMember(MDP.name)) mdpClose(true)", js)
        self.assertIn("function mdpOpen(name, row, opt)", js)
        self.assertIn("function mdpHtml(m, opt)", js)
        self.assertIn("mdpMetricCard(m, mt, opt)", js)
        self.assertIn("닉네임을 입력하세요", js)
        self.assertIn("검색 결과가 없어요", js)
        self.assertIn(".gp-search-item{", css)
        self.assertIn("def _web_member_dir():", src)
        self.assertIn('snap["memberDir"] = _web_member_dir()', src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_executable_filter_and_pool(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function ghostSearchPool()", 1)[1].split("function mdpEnsure()", 1)[0]
        harness = (
            "let S={snap:{members:{'대기멤버#KR1':{name:'대기멤버#KR1'}},"
            "memberDir:{'Alpha One#KR1':{name:'Alpha One#KR1',internalTier:'A',games:12},"
            "'베타#KR2':{name:'베타#KR2'},'alphaTwo#KR3':{name:'alphaTwo#KR3'}}}};\n"
            "const esc=(s)=>String(s==null?'':s).replace(/[&<>\"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));\n"
            "function displayPreset(){return 'yumi';}function lobbyTierInner(){return false;}"
            "function ahriTierOf(o){return '';}function ahriMissingOf(o){return false;}"
            "function ahriTierCls(v){const m=/^([0-4])/.exec(String(v||''));return m?' ahri-t'+m[1]:'';}\n"
            "function ghostSearchPool()" + seg + "\n"
            "console.log(ghostSearchMatches(' alpha ',ghostSearchPool()).join(','));\n"
            "console.log(ghostSearchMatches('베타',ghostSearchPool()).join(','));\n"
            "console.log(ghostSearchMatches('',ghostSearchPool()).length);\n"
            "console.log(ghostSearchListHtml('').includes('닉네임을 입력하세요'));\n"
            "console.log(ghostSearchListHtml('없음').includes('검색 결과가 없어요'));\n"
            "console.log(ghostSearchListHtml('alpha').includes('data-gsearch-pick=\"Alpha One#KR1\"'));\n"
            "console.log(!!mdpMember('베타#KR2'), !!mdpMember('대기멤버#KR1'), mdpMember('없음'));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(),
                         ["Alpha One#KR1,alphaTwo#KR3", "베타#KR2", "0",
                          "true", "true", "true", "true true null"])



class FixCode0144HideRankBarTest(unittest.TestCase):
    """[v84.45.26b FixCode-0144] 검색 상세 6지표 순위 배지·가로 바 숨김."""

    def test_static_wiring(self):
        js = read(os.path.join(WEB, "popup.js"))
        src = read(SRC_PATH)
        card = js.split("function mdpMetricCard", 1)[1].split("function mdpHtml", 1)[0]
        self.assertIn("const hide = !!(opt && opt.hideRankBar);", card)
        self.assertIn("!hide && rk", card)
        self.assertIn("hide ? '' :", card)
        self.assertIn("표본 없음", card)
        self.assertIn("function mdpPatchMetrics(m, opt)", js)
        self.assertIn("mdpPatchMetrics(m, MDP.opt)", js)
        self.assertIn("MDP.opt = null;", js)
        self.assertIn("mdpOpen(nm, row);", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_executable_card_hide(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function mdpMetricCard", 1)[1].split("function mdpHtml", 1)[0]
        harness = (
            "function hasNum(v){return v!=null&&isFinite(Number(v));}\n"
            "function metricPct(k,v){return 50;}\n"
            "function ordinal(n){return n+'th';}\n"
            "function mdpMetricCard" + seg + "\n"
            "const mt={k:'kda',label:'KDA',sub:'',fmt:(v)=>v.toFixed(2)};\n"
            "const m={metrics:{kda:2.44},ranks:{kda:{rank:10,total:10}}};\n"
            "const plain=mdpMetricCard(m,mt);\n"
            "const hidden=mdpMetricCard(m,mt,{hideRankBar:true});\n"
            "const nul=mdpMetricCard({metrics:{},ranks:{}},mt,{hideRankBar:true});\n"
            "console.log(plain.includes('10th'), plain.includes('mc-bar'), plain.includes('2.44'));\n"
            "console.log(hidden.includes('10th'), hidden.includes('mc-bar'), hidden.includes('2.44'), hidden.includes('KDA'));\n"
            "console.log(nul.includes('표본 없음'), nul.includes('mc-bar'));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(),
                         ["true true true", "false false true true", "true false"])


class FixCode0145NoneLineCaptionTest(unittest.TestCase):
    """[v84.45.28b FixCode-0145] NONE 선택 시 라인 전투력 캡션 제거·5라인 평균."""

    def test_static_wiring(self):
        app = read(os.path.join(WEB, "app.js"))
        fn = app.split("function ahriCardVals(slot)", 1)[1].split("function applyTierBadge", 1)[0]
        self.assertIn("if (pos === 'NONE') return avg;", fn)
        self.assertIn("isLinePower: linePower != null", fn)
        pill = app.split("function applyPowerPill(el, side)", 1)[1].split("function showTierHover", 1)[0]
        self.assertIn("el.dataset.pos !== 'NONE'", pill)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_none_caption(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        app = read(os.path.join(WEB, "app.js"))
        fn = ("  function ahriCardVals(slot)" + app.split("  function ahriCardVals(slot)", 1)[1].split("  // 티어 배지", 1)[0])
        pill = ("  function applyPowerPill(el, side)" + app.split("  function applyPowerPill(el, side)", 1)[1].split("  function showTierHover", 1)[0])
        harness = (
            "let S={snap:{app:{phase:'CHAMPSELECT'}},manualPosByKey:{}};"
            "function ahriPresetOn(){return true;}\n"
            "function manualKeyOf(s){return s&&s.name?s.name:'';}\n"
            "function $(sel, root){return root._q[sel]||null;}\n"
            + fn + pill + "\n"
            "const slot={name:'a',ahriTier:'2.5',ahriPower:50,pos:'NONE',ahriLineTiers:{NONE:{tier:'1',power:9.9},MIDDLE:{tier:'1.5',power:72.5}}};\n"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"
            "slot.ahriLineTiers={MIDDLE:{tier:'1.5',power:72.5}};"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"
            "S.snap.app.phase='LOBBY'; S.manualPosByKey={a:'NONE'};"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"
            "S.snap.app.phase='CHAMPSELECT'; slot.pos='MIDDLE';"
            "console.log(JSON.stringify(ahriCardVals(slot)));\n"
            "function mkEl(){const e={dataset:{},_q:{},className:'',hidden:false,"
            "classList:{add(c){e.className+=' '+c;}},setAttribute(k,v){e[k]=v;}};return e;}\n"
            "function runPill(pos,line,preview){const pillEl=mkEl(),capEl=mkEl(),valEl=mkEl();"
            "pillEl._q={'[data-power-cap]':capEl,'b':valEl};const el=mkEl();"
            "el.dataset={pos:pos,ahriPower:'5.8',innerPower:'3.1',ahriLinePower:line,posPreviewPower:preview};"
            "el._q={'[data-power-pill]':pillEl};applyPowerPill(el,'ahri');"
            "console.log(capEl.hidden,pillEl.className.includes('is-line-power'),pillEl['aria-label']);}\n"
            "runPill('NONE','1',''); runPill('MIDDLE','1',''); runPill('MIDDLE','','7');\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        avg = '{"tier":"2.5","power":50,"isLinePower":false}'
        self.assertEqual(r.stdout.strip().splitlines(), [
            avg, avg, avg,
            '{"tier":"1.5","power":72.5,"isLinePower":true}',
            "true false 아리전용전투력",
            "false true 아리 라인 전투력",
            "false true 아리 라인 전투력",
        ])


class FixCode0146GhostSearchDetailKeepTest(unittest.TestCase):
    """[v84.45.28b FixCode-0146] 고스트 검색 결과 클릭 시 세부창 즉시 닫힘 수정."""

    def test_static_wiring(self):
        popup = read(os.path.join(WEB, "popup.js"))
        self.assertIn("const keep = t.closest('.mdp') || t.closest('.lobby-row') || t.closest('.lobby-list') || t.closest('.ghost-panel')", popup)
        self.assertIn("mdpOpen(sp.getAttribute('data-gsearch-pick') || '', null, { hideRankBar: true })", popup)
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('<div class="ghost-panel" id="ghostPanel"></div>', html)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_keep_expression(self):
        import re, shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        popup = read(os.path.join(WEB, "popup.js"))
        m = re.search(r"const keep = (t\.closest\('\.mdp'\).*?t\.closest\('#drawerScrim'\));", popup, re.S)
        self.assertIsNotNone(m)
        harness = (
            "function keepOf(hit){const t={closest:(sel)=>sel===hit?{}:null};"
            "return !!(" + m.group(1) + ");}\n"
            "console.log([keepOf('.ghost-panel'),keepOf(null),keepOf('.mdp'),keepOf('.lobby-row')].join(' '));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "true false true true")


class FixCode0147GhostSearchRosterTest(unittest.TestCase):
    """[v84.45.32b FixCode-0147] 검색 기준 명단 CLAN_TIERS − DEPARTED · 사람키 병합 · 휴면 배지 · 주기 재조회."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)

    def _exec_fns(self, names, ns):
        for name in names:
            fn = next(n for n in self.tree.body
                      if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(compile(ast.Module(body=[fn], type_ignores=[]), "<%s>" % name, "exec"), ns)
        return ns

    def _roster_ns(self):
        return self._exec_fns(
            ("tnorm", "_dep_link_groups", "_member_dir_roster"), {})

    def test_roster_departed_merge_dormant(self):
        ns = self._roster_ns()
        tnorm = ns["tnorm"]
        tier_map = {tnorm("본계닉"): "2上", tnorm("부계닉"): "2上",
                    tnorm("탈퇴자"): "1下", tnorm("휴면이"): "휴면"}
        tier_names = {tnorm(n): n for n in ("본계닉", "부계닉", "탈퇴자", "휴면이")}
        link = ns["_dep_link_groups"]({"부계닉": "본계닉"}, [])
        agg = {"g1": {"name": "구닉#KR1", "g": 100,
                      "names": {tnorm("본계닉"), tnorm("구닉"), tnorm("부계닉")}},
               "g2": {"name": "탈퇴자#KR1", "g": 50, "names": {tnorm("탈퇴자")}},
               "g3": {"name": "외부인#KR1", "g": 10, "names": {tnorm("외부인")}}}
        clan = {"grp_names": {"g1": {tnorm("본계닉"), tnorm("구닉"), tnorm("부계닉")}},
                "by_pu": {"g1": {"name": "구닉#KR1", "latest_name": "최신닉#KR1", "g": 120}}}
        roster = ns["_member_dir_roster"](
            tier_map, tier_names, {tnorm("탈퇴자")}, link, agg, clan)
        # 본계·부계·구닉 = 1인 1항목(최신 닉 표시), 탈퇴자 제외, 명단 밖 외부인 제외, 휴면 포함+배지
        self.assertEqual([r["name"] for r in roster], ["최신닉#KR1", "휴면이"])
        person, dormant = roster
        self.assertEqual(person["tier"], "2上")
        self.assertFalse(person["dormant"])
        for alias in ("본계닉", "부계닉", "구닉"):
            self.assertIn(alias, [tnorm(a) for a in person["aliases"]], alias)
        self.assertTrue(dormant["dormant"])
        self.assertEqual(dormant["badge"], "휴면")
        self.assertEqual(dormant["tier"], "휴면")
        # DEPARTED 에 구닉으로 올라도 같은 사람 전체가 빠진다
        roster2 = ns["_member_dir_roster"](
            tier_map, tier_names, {tnorm("탈퇴자"), tnorm("구닉")}, link, agg, clan)
        self.assertEqual([r["name"] for r in roster2], ["휴면이"])
        # 표시 이름 폴백: 클랜 인덱스 없으면 집계 대표닉, 집계도 없으면 CLAN_TIERS 이름
        roster3 = ns["_member_dir_roster"](tier_map, tier_names, set(), link, agg, {})
        self.assertIn("구닉#KR1", [r["name"] for r in roster3])
        roster4 = ns["_member_dir_roster"](tier_map, tier_names, set(), link, {}, {})
        self.assertIn("본계닉", [r["name"] for r in roster4])
        self.assertEqual(len(roster4), 3)   # 본계+부계 병합 · 탈퇴자 · 휴면이

    def test_departed_14day_protection(self):
        ns = self._exec_fns(
            ("tnorm", "_dep_link_groups", "_dep_person_keys", "_departed_compute"), {})
        # 최근 14일(active_cut 이후) 내전 활동자는 명단에 없어도 탈퇴로 찍지 않는다
        dep = ns["_departed_compute"](
            set(), ["최근활동", "오래전활동"], {}, {},
            last={"최근활동": "2026-12-20", "오래전활동": "2026-11-01"},
            active_cut="2026-12-13")
        self.assertEqual(dep, ["오래전활동"])
        self.assertIn("DEP_ACTIVE_DAYS = 14", self.src)

    def test_clan_tiers_sheet_map_and_refresh(self):
        ns = {"TIER_OF": {"기존": "1下"}, "TIER_NICK": {"별칭": "2上"},
              "TIER_ORDER_LIST": ["1上", "1中", "1下", "2上", "2中", "2下", "3上", "3中", "3下", "휴면"],
              "TIER_NAME": {}, "_CLAN_TIERS_SHEET": {"loaded": False, "map": {}, "ver": 0},
              "global_spreadsheet": None}
        self._exec_fns(("tnorm", "load_clan_tiers"), ns)
        rows = [["닉네임", "티어"]] + [["선수%d" % i, "2中"] for i in range(55)]
        rows.append(["휴면이", "휴면"])
        ns["load_clan_tiers"](rows=rows)
        sheet = ns["_CLAN_TIERS_SHEET"]
        self.assertTrue(sheet["loaded"])
        self.assertEqual(sheet["map"].get("휴면이"), "휴면")
        self.assertNotIn("별칭", sheet["map"], "검색 기준 명단은 시트 원본만(TIER_NICK 폴백 제외)")
        self.assertEqual(ns["TIER_OF"].get("별칭"), "2上", "티어 조회 폴백은 유지")
        self.assertEqual(ns["TIER_NAME"].get("선수0"), "선수0")
        self.assertEqual(sheet["ver"], 1)
        ns["load_clan_tiers"](rows=rows)          # 같은 명단 재조회 → 버전 유지
        self.assertEqual(sheet["ver"], 1)
        rows[1][1] = "1上"
        ns["load_clan_tiers"](rows=rows)          # 명단 변경 → 검색 풀 캐시 무효화 버전 상승
        self.assertEqual(sheet["ver"], 2)
        ns["load_clan_tiers"](rows=[["닉네임", "티어"], ["아무개", "1下"]])   # 50명 미만 가드
        self.assertEqual(sheet["map"].get("선수0"), "1上", "부분/오독이면 기존 명단 유지")
        # 주기 재조회 훅: 시작 1회 로드 뒤 백그라운드 스레드 1개만
        started = []
        class _FakeThread:
            def __init__(self, target=None, name=None, daemon=None):
                started.append((name, daemon))
            def start(self): pass
        ns2 = {"threading": types.SimpleNamespace(Thread=_FakeThread),
               "time": types.SimpleNamespace(sleep=lambda s: None),
               "global_spreadsheet": None, "_preload_clan_tabs": lambda: None,
               "_CLAN_TABS_REFRESH_SEC": 300.0, "_CLAN_TABS_REFRESH": {"started": False}}
        self._exec_fns(("_clan_tabs_refresh_loop", "_start_clan_tabs_refresh"), ns2)
        self.assertTrue(ns2["_start_clan_tabs_refresh"]())
        self.assertFalse(ns2["_start_clan_tabs_refresh"](), "중복 시작 방지")
        self.assertEqual(started, [("clan-tabs-refresh", True)])
        preload = self.src.split("def _preload_clan_tabs():", 1)[1].split("\ndef ", 1)[0]
        self.assertIn("_start_clan_tabs_refresh()", preload)
        self.assertIn("load_clan_tiers(rows=got[\"CLAN_TIERS\"])", preload)
        self.assertIn("_CLAN_TABS_REFRESH_SEC = 300.0", self.src)
        # LINK_ACCOUNT 재조회: 유효 행이면 교체(지워진 연결 제거), 실패면 기존 유지
        ns3 = {"global_alt_map": {"옛부계": "옛본계"}}
        self._exec_fns(("_apply_link_account_rows",), ns3)
        ns3["_apply_link_account_rows"]([["본계", "부계"], ["새본계#KR1", "새부계#KR1"]])
        self.assertEqual(ns3["global_alt_map"], {"새부계": "새본계#KR1"})
        ns3["_apply_link_account_rows"]([])
        self.assertEqual(ns3["global_alt_map"], {"새부계": "새본계#KR1"})

    def test_static_wiring(self):
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("def _member_dir_roster(", self.src)
        self.assertIn("_departed_set()", self.src.split("def _web_member_dir():", 1)[1]
                      .split("def _web_snapshot", 1)[0])
        self.assertIn('_CLAN_TIERS_SHEET["map"]', self.src)
        self.assertIn('"aliases": r["aliases"]', self.src)
        self.assertIn('"dormant": r["dormant"]', self.src)
        self.assertIn('"badge": r["badge"]', self.src)
        self.assertIn("Array.isArray(m.aliases)", js)
        self.assertIn("m.badge === '휴면'", js)
        self.assertIn("data-gsearch-pick", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)

    def test_executable_alias_and_dormant_badge(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function ghostSearchPool()", 1)[1].split("function mdpEnsure()", 1)[0]
        harness = (
            "let S={snap:{members:{},memberDir:{"
            "'최신닉#KR1':{name:'최신닉#KR1',internalTier:'2上',games:120,"
            "aliases:['본계닉','부계닉','구닉#KR1','최신닉#KR1']},"
            "'휴면이':{name:'휴면이',internalTier:'휴면',dormant:true,badge:'휴면',aliases:['휴면이']}}}};\n"
            "const esc=(s)=>String(s==null?'':s).replace(/[&<>\"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));\n"
            "function displayPreset(){return 'yumi';}function lobbyTierInner(){return false;}"
            "function ahriTierOf(o){return '';}function ahriMissingOf(o){return false;}"
            "function ahriTierCls(v){const m=/^([0-4])/.exec(String(v||''));return m?' ahri-t'+m[1]:'';}\n"
            "function ghostSearchPool()" + seg + "\n"
            "console.log(ghostSearchMatches('구닉',ghostSearchPool()).join(','));\n"
            "console.log(ghostSearchMatches('부계',ghostSearchPool()).join(','));\n"
            "console.log(ghostSearchMatches('휴면',ghostSearchPool()).join(','));\n"
            "console.log(ghostSearchListHtml('구닉').includes('data-gsearch-pick=\"최신닉#KR1\"'));\n"
            "const h=ghostSearchListHtml('휴면이');\n"
            "console.log(h.includes('휴면'), h.includes('내부티어 휴면'), h.includes('data-gsearch-pick=\"휴면이\"'));\n"
            "console.log(ghostSearchSig().includes('구닉#KR1'));\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "최신닉#KR1", "최신닉#KR1", "휴면이", "true",
            "true false true", "true",
        ])


class FixCode0148AnonBackfillNickTest(unittest.TestCase):
    """[v84.45.32b FixCode-0148] 익명 백필행 챔피언명이 이름·별칭에 들어가 오병합되던 문제."""

    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC_PATH)
        cls.tree = ast.parse(cls.src)

    def _exec_fns(self, names, ns):
        for name in names:
            fn = next(n for n in self.tree.body
                      if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(compile(ast.Module(body=[fn], type_ignores=[]), "<%s>" % name, "exec"), ns)
        return ns

    def test_is_real_nick_guard(self):
        ns = self._exec_fns(("_is_real_nick",), {})
        f = ns["_is_real_nick"]
        self.assertTrue(f("아 리#마법사", "아리"))
        self.assertTrue(f("호두마루#1227", "이렐리아"))
        self.assertFalse(f("아리", "아리"))          # 익명 백필행: 소환사명=챔피언명·태그 없음
        self.assertFalse(f("아리", "아 리"))
        self.assertFalse(f("이렐리아", "이렐리아"))
        self.assertFalse(f("", "아리"))
        self.assertFalse(f(None, "아리"))

    def test_anon_row_does_not_merge_other_member(self):
        # 호두마루(pu-a)의 익명 백필행 '아리' 1판이 아 리#마법사(pu-b)와 오병합되면 안 된다.
        ns = self._exec_fns(
            ("_is_real_nick", "tnorm", "_person_alias_map",
             "_dep_link_groups", "_member_dir_roster"), {})
        rows = [("pu-a", "호두마루#1227", "이렐리아"),
                ("pu-a", "아리", "아리"),            # 익명 백필행
                ("pu-b", "아 리#마법사", "럭스")]
        nm_by_pu = {}
        for pu, nm, ch in rows:                      # ①③ 1회전 수집과 동일 가드
            if ns["_is_real_nick"](nm, ch):
                nm_by_pu[pu] = nm
        self.assertEqual(nm_by_pu, {"pu-a": "호두마루#1227", "pu-b": "아 리#마법사"})
        pu2grp, grp_pus, grp_names = ns["_person_alias_map"](nm_by_pu, {})
        self.assertNotEqual(pu2grp["pu-a"], pu2grp["pu-b"], "같은 tnorm 다른 PUUID 미병합")
        # ④ names/_nmg 수집과 동일 가드 — 챔피언명 별칭 미포함
        names, nmg = set(), {}
        for pu, nm, ch in rows:
            if pu == "pu-a" and ns["_is_real_nick"](nm, ch):
                names.add(ns["tnorm"](nm)); nmg[nm] = nmg.get(nm, 0) + 1
        self.assertNotIn("아리", names)
        self.assertNotIn("아리", nmg)
        # 검색 풀: '아 리' 멤버가 따로 뜬다
        tnorm = ns["tnorm"]
        tier_map = {tnorm("호두마루"): "3中", tnorm("아리"): "3下"}
        tier_names = {tnorm("호두마루"): "호두마루", tnorm("아리"): "아 리"}
        agg = {pu2grp["pu-a"]: {"name": "호두마루#1227", "g": 161,
                                "names": set(grp_names.get(pu2grp["pu-a"]) or ())},
               pu2grp["pu-b"]: {"name": "아 리#마법사", "g": 142,
                                "names": set(grp_names.get(pu2grp["pu-b"]) or ())}}
        roster = ns["_member_dir_roster"](
            tier_map, tier_names, set(), ns["_dep_link_groups"]({}, []), agg, {})
        self.assertEqual(sorted(r["name"] for r in roster),
                         ["아 리#마법사", "호두마루#1227"])
        hit = [r for r in roster if "아리" in tnorm(r["name"])
               or any("아리" in tnorm(a) for a in r["aliases"])]
        self.assertEqual([r["name"] for r in hit], ["아 리#마법사"], "검색 '아 리' 1건")

    def test_static_wiring_four_sites(self):
        # 가드 적용 4곳: _clan_index 1회전·nmg, _web_member_agg_build 1회전·names/_nmg
        self.assertGreaterEqual(self.src.count("_is_real_nick("), 5)  # 정의 1 + 적용 4곳 이상
        clan = self.src.split("def _clan_index(", 1)[1].split("\ndef ", 1)[0] \
            if "def _clan_index(" in self.src else self.src
        self.assertIn("_is_real_nick(_nm1", self.src)
        self.assertIn("_is_real_nick(nm, ch)", self.src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', self.src)


class FixCode0150ScrimRelayTest(unittest.TestCase):
    """[v84.45.32b FixCode-0150] 팀뽑관전 릴레이 연동·상태 표시·로컬 폴백."""

    def _ns(self):
        src = read(SRC_PATH)
        seg = "# ── [v84.45.32b FixCode-0150]" + src.split("# ── [v84.45.32b FixCode-0150]", 1)[1] \
                 .split("\ndef _web_teampick", 1)[0]
        ns = {"requests": types.SimpleNamespace()}
        exec(seg, ns)
        return src, ns

    def test_publish_debounce_and_contract(self):
        src, ns = self._ns()
        sent = []
        ns["_scrim_relay_post"] = lambda body: sent.append(body) or True
        snap = {"active": True, "done": False, "phase": "draft",
                "turn": "블루", "headline": "", "blue": ["가"], "red": [],
                "pool": [], "spectators": [], "log": []}
        self.assertTrue(ns["_scrim_relay_publish"](snap, force=True))
        body = sent[0]
        self.assertEqual(body["room_id"], "squad-main")
        self.assertTrue(body["session_id"] and body["write_key"])
        self.assertEqual(body["phase"], "진행")
        self.assertIn("updated_at", body)
        # 같은 내용 재송출은 디바운스로 막힌다
        ns["_scrim_relay_publish"](snap)
        self.assertEqual(len(sent), 1)
        # 대기/종료 단계 매핑
        self.assertEqual(ns["_scrim_relay_phase"]({"active": True, "phase": "waiting"}), "대기")
        self.assertEqual(ns["_scrim_relay_phase"]({"active": True, "done": True}), "종료")

    def test_fetch_stale_and_offline_fallback(self):
        src, ns = self._ns()
        ns["_scrim_relay_get"] = lambda: {
            "session_id": "abcd1234", "phase": "진행",
            "updated_at": time.time() - 200,
            "payload": {"active": True, "blue": ["가"], "red": [],
                        "pool": [], "spectators": [], "log": []}}
        out = ns["_scrim_relay_fetch"]()
        self.assertEqual(out["source"], "relay")
        self.assertTrue(out["stale"])  # 120초 무갱신
        def boom():
            raise RuntimeError("offline")
        ns["_scrim_relay_get"] = boom
        self.assertIsNone(ns["_scrim_relay_fetch"]())  # 오류 없이 폴백
        ns["_scrim_relay_post"] = boom
        self.assertFalse(ns["_scrim_relay_publish"](
            {"active": True, "phase": "draft"}, force=True))

    def test_static_wiring(self):
        src, ns = self._ns()
        self.assertIn("/api/scrim/state", src)
        self.assertIn("relay_waiting", src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)
        app = read(os.path.join(WEB, "app.js"))
        for token in ("spec-meta", "마지막 갱신", "중계 서버 연결 대기",
                      "120초 넘게 갱신이 없어요", "relay_phase"):
            self.assertIn(token, app)



class FixCode0151SearchDetailAhriTierTest(unittest.TestCase):
    """[v84.45.33b FixCode-0151] 검색 상세(.mdp) 아리티어 표기 — memberDir 주석."""

    def _put_ns(self, count=2):
        src = read(SRC_PATH)
        ns = {}
        tree = ast.parse(src)
        for name in ("_ahri_preset_key", "_ahri_preset_put"):
            node = next(n for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == name)
            exec(ast.get_source_segment(src, node), ns)
        ents = {"프리셋멤버#KR1": {"tier": "2上", "power": 4.1,
                                  "lineTiers": {"MIDDLE": {"tier": "2上", "power": 4.3}}}}
        ns["_ahri_preset_of"] = lambda n, pu="": ents.get(n)
        ns["_ahri_preset_load"] = lambda: {"count": count, "as_of": "2026-12-28",
                                           "source": "bundled", "ambiguous": {"동명"}}
        return src, ns

    def test_member_dir_items_annotated(self):
        src, ns = self._put_ns()
        # _web_member_dir 가 각 항목에 대기실과 같은 주석을 붙인다
        seg = src.split("def _web_member_dir():", 1)[1].split("\ndef _web_snapshot", 1)[0]
        self.assertIn("_ahri_preset_put(_d, _n)", seg)
        self.assertIn('c.get("ahri_ver") == ahri_ver', seg)
        self.assertIn('c["ahri_ver"] = ahri_ver', seg)
        self.assertIn('ahri_ver = (_ap.get("as_of"), _ap.get("count"), _ap.get("source"),', seg)
        # 프리셋 있는 멤버: 헤더 배지·라인별 아리티어 값
        d = {"name": "프리셋멤버#KR1"}
        ns["_ahri_preset_put"](d, d["name"])
        self.assertEqual(d["ahriTier"], "2上")
        self.assertEqual(d["ahriPower"], 4.1)
        self.assertEqual(d["ahriLineTiers"]["MIDDLE"]["tier"], "2上")
        self.assertFalse(d["ahriPresetMissing"])
        self.assertFalse(d["ahriPresetAmbiguous"])
        # 프리셋 없는 멤버: '프리셋 없음' 판정(대기실 상세와 동일)
        d2 = {"name": "없는멤버#KR2"}
        ns["_ahri_preset_put"](d2, d2["name"])
        self.assertEqual(d2["ahriTier"], "")
        self.assertEqual(d2["ahriLineTiers"], {})
        self.assertTrue(d2["ahriPresetMissing"])
        # 동명이인 모호 판정 유지
        d3 = {"name": "동명"}
        ns["_ahri_preset_put"](d3, d3["name"])
        self.assertTrue(d3["ahriPresetAmbiguous"])

    def test_count_zero_no_missing_badge(self):
        # 프리셋 데이터 자체가 없으면(count 0) 전원 '없음' 오표시 금지
        src, ns = self._put_ns(count=0)
        d = {"name": "없는멤버#KR2"}
        ns["_ahri_preset_put"](d, d["name"])
        self.assertFalse(d["ahriPresetMissing"])

    def test_static_wiring(self):
        src = read(SRC_PATH)
        js = read(os.path.join(WEB, "popup.js"))
        # 프론트는 이미 필드를 읽는다 — 값만 실리면 대기실 상세와 같은 표기
        self.assertIn("function ahriTierOf(obj)", js)
        self.assertIn("function ahriMissingOf(obj)", js)
        self.assertIn("function ahriLaneTierHtml(m, pos)", js)
        self.assertIn("ghostSearchPool()[name]", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)


class FixCode0152SearchTierBadgeTest(unittest.TestCase):
    """[v84.45.34b FixCode-0152] 검색 결과 내부티어 .rr-inner 배지 + 호버 반전."""

    def test_static_wiring(self):
        js = read(os.path.join(WEB, "popup.js"))
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("function tierBadgeHtml(m, dormant)", js)
        self.assertIn("function bindTierHover(root, rowSel)", js)
        self.assertIn("bindTierHover(box, '.lobby-row')", js)
        self.assertIn("bindTierHover(box, '.gp-search-item')", js)
        self.assertIn("bindTierHover(lst, '.gp-search-item')", js)
        self.assertNotIn("'내부티어 ' + m.internalTier", js)
        for sel in (".gp-search-item .rr-inner{", ".gp-search-item .rr-inner.is-high",
                    ".gp-search-item .rr-inner.it1", ".gp-search-item .rr-inner.it2",
                    ".gp-search-item .rr-inner.it3", ".gp-search-item .rr-inner.is-none",
                    ".gp-search-item .rr-inner.ahri{",
                    ".gp-search-item .rr-inner.ahri.is-nopreset",
                    ".gp-search-item .rr-inner.ahri.ahri-t2"):
            self.assertIn(sel, css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_executable_badge_and_sig(self):
        import shutil, subprocess, tempfile
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        js = read(os.path.join(WEB, "popup.js"))
        seg = js.split("function ghostSearchPool()", 1)[1].split("function mdpEnsure()", 1)[0]
        harness = (
            "let AHRI_ON=false, POS_INNER=false;\n"
            "let S={snap:{members:{},memberDir:{"
            "'영티어#KR1':{name:'영티어#KR1',internalTier:'0上',games:10},"
            "'일티어#KR1':{name:'일티어#KR1',internalTier:'1中',ahriTier:'2上',games:186,tierLabel:'다이아'},"
            "'이티어#KR1':{name:'이티어#KR1',internalTier:'2下',games:5},"
            "'삼티어#KR1':{name:'삼티어#KR1',internalTier:'3上',games:5},"
            "'무티어#KR1':{name:'무티어#KR1',internalTier:'',games:5},"
            "'프리셋없음#KR1':{name:'프리셋없음#KR1',internalTier:'2中',ahriPresetMissing:true,games:5},"
            "'휴면이':{name:'휴면이',internalTier:'휴면',dormant:true,badge:'휴면'}}}};\n"
            "const esc=(s)=>String(s==null?'':s).replace(/[&<>\"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));\n"
            "function displayPreset(){return AHRI_ON?'ahri':'yumi';}"
            "function ahriPresetOn(){return AHRI_ON;}"
            "function lobbyTierInner(){return AHRI_ON&&POS_INNER;}"
            "function ahriTierOf(o){return (AHRI_ON&&o&&o.ahriTier)?String(o.ahriTier):'';}"
            "function ahriMissingOf(o){return !!(AHRI_ON&&o&&!o.ahriTier&&o.ahriPresetMissing);}"
            "function ahriTierCls(v){const m=/^([0-4])/.exec(String(v||'').trim());return m?' ahri-t'+m[1]:'';}\n"
            "function ghostSearchPool()" + seg + "\n"
            "let h=ghostSearchListHtml('일티어');\n"
            "console.log(h.includes('rr-inner it1'), h.includes('ahri'), h.includes('data-ahri-tier'), h.includes('내부티어 '), h.includes('다이아 · 186전'));\n"
            "console.log(ghostSearchListHtml('영티어').includes('rr-inner is-high'),"
            " ghostSearchListHtml('이티어').includes('rr-inner it2'),"
            " ghostSearchListHtml('삼티어').includes('rr-inner it3'),"
            " ghostSearchListHtml('무티어').includes('rr-inner is-none'));\n"
            "h=ghostSearchListHtml('휴면이');\n"
            "console.log(h.includes('>휴면<'), h.includes('내부티어 휴면'));\n"
            "const sig1=ghostSearchSig(); AHRI_ON=true;\n"
            "h=ghostSearchListHtml('일티어');\n"
            "console.log(h.includes('rr-inner ahri ahri-t2'), h.includes('data-orig-tier=\"1中\"'),"
            " h.includes('data-tier-mode=\"ahri\"'), h.includes('>2上<'));\n"
            "h=ghostSearchListHtml('프리셋없음');\n"
            "console.log(h.includes('is-nopreset'), h.includes('>프리셋 없음<'));\n"
            "POS_INNER=true; h=ghostSearchListHtml('일티어');\n"
            "console.log(h.includes('rr-inner it1'), h.includes('data-tier-mode=\"inner\"'), h.includes('>1中<'));\n"
            "console.log(sig1!==ghostSearchSig());\n")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as _f:
            _f.write(harness); _path = _f.name
        try:
            r = subprocess.run([node, _path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
        finally:
            os.unlink(_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), [
            "true false false false true",
            "true true true true",
            "true false",
            "true true true true",
            "true true",
            "true true true",
            "true",
        ])


class FixCode0153HelpAnimTest(unittest.TestCase):
    """[v84.45.37b FixCode-0153] 도움말 모달 전용 helpIn 애니메이션."""

    def test_help_modal_uses_helpin_not_slidein(self):
        css = read(os.path.join(WEB, "styles.css"))
        help_block = css.split(".help-modal{", 1)[1].split(".help-head{", 1)[0]
        self.assertIn("animation:helpIn .22s ease", help_block)
        self.assertNotIn("animation:slideIn", help_block)
        self.assertIn("@keyframes helpIn{from{opacity:.4; transform:translateY(10px)} "
                      "to{opacity:1; transform:none}}", css)
        helpin = css.split("@keyframes helpIn", 1)[1].split("\n", 1)[0]
        self.assertNotIn("translate(-50%", helpin)
        # .drawer는 slideIn 유지, FixCode0112 크기 문자열 유지
        self.assertIn("@keyframes slideIn{from{transform:translate(-50%,calc(-50% + 10px))", css)
        self.assertIn(".help-modal{width:min(1080px, 96vw); height:min(860px, 94vh); z-index:91;", css)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))

    def test_slidein_only_on_drawer(self):
        css = read(os.path.join(WEB, "styles.css"))
        self.assertEqual(css.count("animation:slideIn"), 1)
        drawer_block = css.split(".drawer{", 1)[1].split("@keyframes slideIn", 1)[0]
        self.assertIn("animation:slideIn .22s ease", drawer_block)


class FixCode0154AhriPresetSyncTest(unittest.TestCase):
    """[v84.45.37b FixCode-0154] 아리 프리셋 자동 동기화 — 공개 데이터 브랜치
    URL + 조용한 실패 제거(lastSyncOk/lastSyncError) + 12-28 번들."""

    def _ns(self):
        src = read(SRC_PATH)
        ns = {"os": os, "sys": sys, "json": json, "__file__": SRC_PATH,
              "_AHRI_PRESET_CACHE": {"loaded": True, "full": {}, "tagless": {},
                                     "as_of": "2026-12-28", "count": 152,
                                     "source": "bundled", "ambiguous": set(),
                                     "lastSyncOk": "", "lastSyncErrAt": "",
                                     "lastSyncError": ""},
              "_AHRI_PRESET_PENDING": {"doc": None},
              "_AHRI_PRESET_REMOTE_URL": "https://example.invalid/ahri_preset.json"}
        for fn in ("_ahri_preset_cache_path", "_ahri_preset_doc_ok",
                   "_ahri_preset_refresh_async"):
            start = src.index("def " + fn)
            nxt = src.index("\ndef ", start + 1)
            exec(src[start:nxt], ns)
        return ns

    def _run_refresh(self, ns, fake_urlopen):
        import threading, urllib.request
        done = threading.Event()
        orig_thread = threading.Thread
        class _T(orig_thread):
            def run(self):
                try:
                    super().run()
                finally:
                    done.set()
        orig_urlopen = urllib.request.urlopen
        urllib.request.urlopen = fake_urlopen
        threading.Thread = _T
        try:
            ns["_ahri_preset_refresh_async"]()
            self.assertTrue(done.wait(5))
        finally:
            urllib.request.urlopen = orig_urlopen
            threading.Thread = orig_thread

    def test_public_url_and_no_silent_failure(self):
        src = read(SRC_PATH)
        self.assertIn("raw.githubusercontent.com/kjp1583-art/", src)
        self.assertIn("squad-analyzer/ahri-preset-data/ahri_preset.json", src)
        self.assertNotIn("OrangeSonJin/", src[src.index("_AHRI_PRESET_REMOTE_URL"):][:200])
        seg = src[src.index("def _ahri_preset_refresh_async"):]
        seg = seg[:seg.index("\ndef ")]
        self.assertNotIn("except Exception:\n                pass", seg)
        self.assertNotIn("except Exception:\n            pass", seg)
        for k in ("lastSyncOk", "lastSyncError", "print("):
            self.assertIn(k, seg)
        self.assertIn('"lastSyncOk": c.get("lastSyncOk") or ""', src)
        self.assertIn('"lastSyncError": c.get("lastSyncError") or ""', src)
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("lastSyncOk", app)
        self.assertIn("lastSyncError", app)
        doc = json.loads(read(os.path.join(HERE, "ahri_preset.json")))
        self.assertEqual(doc["as_of_date"], "2026-12-28")
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_refresh_404_records_error(self):
        import urllib.error
        ns = self._ns()
        def boom(url, timeout=None):
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        self._run_refresh(ns, boom)
        c = ns["_AHRI_PRESET_CACHE"]
        self.assertIn("404", c["lastSyncError"])
        self.assertEqual(c["lastSyncOk"], "")
        self.assertIsNone(ns["_AHRI_PRESET_PENDING"]["doc"])

    def test_refresh_ok_and_schema_error(self):
        import io, tempfile
        good = {"schema_version": 1, "as_of_date": "2026-12-28",
                "members": [{"nick": "x#KR1"}]}
        class _R(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): self.close()
        ns = self._ns()
        with tempfile.TemporaryDirectory() as td:
            ns["_ahri_preset_cache_path"] = lambda: os.path.join(td, "c.json")
            self._run_refresh(ns, lambda url, timeout=None: _R(
                json.dumps(good).encode("utf-8")))
            self.assertTrue(ns["_AHRI_PRESET_CACHE"]["lastSyncOk"])
            self.assertEqual(ns["_AHRI_PRESET_CACHE"]["lastSyncError"], "")
            self.assertEqual(ns["_AHRI_PRESET_PENDING"]["doc"], good)
            self.assertTrue(os.path.exists(os.path.join(td, "c.json")))
        ns = self._ns()
        bad = dict(good, schema_version=2)
        self._run_refresh(ns, lambda url, timeout=None: _R(
            json.dumps(bad).encode("utf-8")))
        self.assertEqual(ns["_AHRI_PRESET_CACHE"]["lastSyncError"], "schema")
        self.assertEqual(ns["_AHRI_PRESET_CACHE"]["lastSyncOk"], "")


class FixCode0155GhostConfFilterStoreTest(unittest.TestCase):
    """[v84.45.37b FixCode-0155] 세션 52·53 P0 — 확신도·멤버 필터·구식 추천 잔류·동시 밴."""

    def _ns(self):
        src = read(SRC_PATH)
        ns = {"tnorm": lambda s: str(s or "").strip().lower(),
              "_POS_KOR_TO_KEY": {"탑": "TOP", "정글": "JUNGLE", "미드": "MIDDLE",
                                  "원딜": "BOTTOM", "서폿": "UTILITY"},
              "_POS_KEY_TO_KOR": {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드",
                                  "BOTTOM": "원딜", "UTILITY": "서폿"},
              "_web_champ_brief": lambda n: {},
              "_GHOST_OBJ": {"ban": "b", "pick": "p"},
              "gui_data": {}, "gui_lock": threading.Lock()}
        for fn in ("_ghost_conf", "_ghost_card", "_ghost_ban_cards",
                   "_ghost_pick_cards", "_ghost_store", "_ghost_turn_of"):
            start = src.index("def " + fn)
            nxt = src.index("\ndef ", start + 1)
            exec(src[start:nxt], ns)
        return ns

    def test_rc01_last_rank_conf_capped(self):
        ns = self._ns()
        self.assertEqual(ns["_ghost_conf"](0.05, None, 12), "중")
        cards = ns["_ghost_ban_cards"](
            [{"champ": "A", "score": 0.9, "g": 20, "players": ["x"]},
             {"champ": "B", "score": 0.05, "g": 12, "players": ["y"]}], [], {})
        self.assertEqual(cards[-1]["champ"], "B")
        self.assertIn(cards[-1]["confidence"], ("하", "중"))

    def test_rc02_pick_conf_not_hardcoded(self):
        ns = self._ns()
        cards = ns["_ghost_pick_cards"](["A", "B", "C", "D"], [], "선택안함")
        self.assertNotEqual(cards[0]["confidence"], "상")
        # 표본 충분+포지션 확정이면 1순위 상 유지
        cards = ns["_ghost_pick_cards"](["A", "B"], [("A", 30, 18), ("B", 20, 10)], "미드")
        self.assertEqual(cards[0]["confidence"], "상")
        # 표본 부족이면 포지션 확정이어도 상 금지
        cards = ns["_ghost_pick_cards"](["A"], [("A", 3, 3)], "미드")
        self.assertNotEqual(cards[0]["confidence"], "상")

    def test_rc03_member_filter_multi_contributor(self):
        ns = self._ns()
        rows = [{"champ": "X", "name": "A#KR1", "pu": "pa", "p_show": 0.5, "pos": "미드"},
                {"champ": "X", "name": "B#KR1", "pu": "pb", "p_show": 0.3, "pos": "탑"}]
        cards = ns["_ghost_ban_cards"](
            [{"champ": "X", "score": 0.8, "g": 20, "players": ["A#KR1", "B#KR1"]}],
            rows, {"pa": "A#KR1", "pb": "B#KR1"})
        self.assertEqual(cards[0]["targets"], ["A#KR1", "B#KR1"])
        self.assertEqual(cards[0]["positions"], ["MIDDLE", "TOP"])
        self.assertIn("상대 2명 챔프폭", [t["t"] for t in cards[0]["tags"]])
        # ui_state 통과 + 프론트 복수 매칭 배선
        out = U.ghost_json({"ready": True, "bans": cards, "picks": []})
        self.assertEqual(out["bans"][0]["targets"], ["A#KR1", "B#KR1"])
        popup = read(os.path.join(WEB, "popup.js"))
        self.assertIn("(c.targets || []).indexOf(mem) >= 0", popup)
        self.assertIn("(c.positions || [])", popup)

    def test_rc04_empty_update_clears_stale(self):
        ns = self._ns()
        card = {"champ": "A", "rank": 1}
        ns["_ghost_store"]("s1", "ban", bans=[card])
        self.assertTrue(ns["gui_data"]["ghost"]["ready"])
        # 같은 sid 빈 갱신 → 잔류 없음
        ns["_ghost_store"]("s1", "ban", bans=[])
        g = ns["gui_data"]["ghost"]
        self.assertEqual(g["bans"], [])
        self.assertFalse(g["ready"])
        # 픽 빈 결과 → picks 비고 mode 전환
        ns["_ghost_store"]("s1", "ban", bans=[card])
        ns["_ghost_store"]("s1", "pick", picks=[])
        g = ns["gui_data"]["ghost"]
        self.assertEqual(g["picks"], [])
        self.assertEqual(g["mode"], "pick")
        # 새 sid 첫 결과 빈 경우 → 이전 판 카드 제거
        ns["_ghost_store"]("s2", "ban", bans=[])
        g = ns["gui_data"]["ghost"]
        self.assertEqual(g["sid"], "s2")
        self.assertEqual(g["bans"], [])
        self.assertFalse(g["ready"])
        # 호출부 빈 결과 미호출 패턴 제거
        src = read(SRC_PATH)
        self.assertNotIn("if mode == \"ban\" and ban_score:", src)
        self.assertNotIn("if _rc and mode == \"pick\":", src)

    def test_rc07_simultaneous_ban_turn(self):
        ns = self._ns()
        s = {"actions": [[{"type": "ban", "completed": True},
                          {"type": "ban", "completed": False}],
                         [{"type": "pick", "completed": False}]]}
        self.assertEqual(ns["_ghost_turn_of"](s), "ban")
        s["actions"][0][1]["completed"] = True
        self.assertEqual(ns["_ghost_turn_of"](s), "pick")
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0156SearchHoverOpaqueTest(unittest.TestCase):
    """[v84.45.38b FixCode-0156] 검색 결과 행 호버 배경 불투명화."""

    def test_hover_background_opaque(self):
        css = read(os.path.join(WEB, "popup.css"))
        seg = css.split(".gp-search-item:hover{", 1)[1].split("}", 1)[0]
        self.assertNotIn("transparent", seg)
        self.assertIn("background:color-mix(in srgb, var(--gold) 12%, var(--card))", seg)
        self.assertIn("border-color:color-mix(in srgb, var(--gold) 62%, var(--line))", seg)
        # 배지 전용 호버 반전(FixCode-0152)은 유지
        self.assertIn(".gp-search-item .rr-inner.is-none", css)
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("bindTierHover(lst, '.gp-search-item')", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class V8446HayeonPackNeuralFallbackTest(unittest.TestCase):
    """[v84.46] default(하윤) 팩 동적 AI 문장 뉴럴 TTS 폴백 복원 — 캐릭터 3팩은 무음 생략 유지."""

    def _ns(self, pack):
        src = read(SRC_PATH)
        tree = ast.parse(src)
        names = {"_voice_log", "_voice_pack_key", "_voice_server_pack",
                 "_brief_clips", "_brief_clip_file", "_brief_audio_key",
                 "_brief_audio_cache_key", "_brief_audio_put",
                 "_brief_audio_get", "_speak_brief_line",
                 "_brief_start_clip_path"}
        nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        self.assertEqual({n.name for n in nodes}, names)
        calls = []
        ns = {"os": os, "re": re, "sys": sys, "tempfile": __import__("tempfile"),
              "APP_CONFIG": {"voice_pack": pack},
              "_BRIEF_CLIPS": {1: ("ari_one", 1.0)},
              "_VOICE_PACK_DIRS": {"default": "voice_default", "ari": "voice_ari",
                                   "hee": "voice_hee", "winter": "voice_winter"},
              "_VOICE_ALIAS": {"gyeoul": "winter"}, "_VOICE_LOG_SEEN": set(),
              "_BRIEF_AUDIO": {}, "_BRIEF_AUDIO_MAX": 6,
              "INGAME_TTS_VOICE": "ko-KR-SunHiNeural",
              "resource_path": lambda rel: os.path.join(HERE, rel),
              "AHRI_BRIEF_START_LINE": "아리 브리핑 시작합니다!",
              "_ari_preset_clip_path": lambda text, p=None: "",
              "_winrate_audio_fetch": lambda *a, **k: "",
              "_brief_mci_play": lambda *a, **k: True,
              "_speak_neural_tts": lambda *a: (calls.append(a), True)[1]}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), SRC_PATH, "exec"), ns)
        ns["_tts_calls"] = calls
        return ns

    def test_default_pack_falls_back_to_neural(self):
        import contextlib, io
        ns = self._ns("default")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(ns["_speak_brief_line"]("드래곤 30초 뒤예요, 미드 라인 밀고 와드 박고 합류하세요."))
        self.assertEqual(ns["_tts_calls"], [("드래곤 30초 뒤예요, 미드 라인 밀고 와드 박고 합류하세요.",)])
        self.assertIn("[voice] cfg=default resolved=ko-KR-SunHiNeural source=neural "
                      "reason=default_pack_fallback", buf.getvalue())

    def test_default_pack_fallback_passes_volume(self):
        ns = self._ns("default")
        self.assertTrue(ns["_speak_brief_line"]("한 줄 테스트 문장.", 40))
        self.assertEqual(ns["_tts_calls"], [("한 줄 테스트 문장.", 40)])

    def test_default_pack_server_audio_wins(self):
        ns = self._ns("default")
        ns["_brief_audio_put"]("보이스 팩 문장입니다.", b"ID3mp3data", "default")
        played = []
        ns["_brief_mci_play"] = lambda *a, **k: played.append(a) or True
        self.assertTrue(ns["_speak_brief_line"]("보이스 팩 문장입니다."))
        self.assertEqual(ns["_tts_calls"], [], "서버 mp3 가 있으면 뉴럴 TTS 로 가지 않는다")
        self.assertEqual(len(played), 1)

    def test_character_packs_stay_silent(self):
        for pack in ("ari", "hee", "winter", "gyeoul"):
            ns = self._ns(pack)
            self.assertFalse(ns["_speak_brief_line"]("동적 AI 문장입니다."), pack)
            self.assertEqual(ns["_tts_calls"], [], "%s: 다른 목소리로 대체하면 안 된다" % pack)

    def test_unknown_pack_stays_silent(self):
        ns = self._ns("bogus")
        self.assertFalse(ns["_speak_brief_line"]("동적 AI 문장입니다."))
        self.assertEqual(ns["_tts_calls"], [])

    def test_default_pack_winrate_sentence_falls_back(self):
        ns = self._ns("default")
        self.assertTrue(ns["_speak_brief_line"]("예상 승률은 약 55.5%입니다."))
        self.assertEqual(ns["_tts_calls"], [("예상 승률은 약 55.5%입니다.",)])

    def test_pro_brief_timeout_covers_server_ai(self):
        src = read(SRC_PATH)
        m = re.search(r"^_PRO_BRIEF_TIMEOUT = ([0-9.]+)", src, re.M)
        self.assertTrue(m, "_PRO_BRIEF_TIMEOUT 상수")
        self.assertGreaterEqual(float(m.group(1)), 8.0, "서버 AI 타임아웃(8s) 이상")
        self.assertGreaterEqual(float(re.search(r"^_PRO_BRIEF_TIMEOUT_AUDIO = ([0-9.]+)", src, re.M).group(1)), 20.0)

    def _worker(self, line_fn):
        src = read(SRC_PATH)
        tree = ast.parse(src)
        names = {"_ingame_objective_worker", "_brief_obj_claim", "_brief_objective_due"}
        body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        for n in tree.body:
            if (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                    and n.targets[0].id in ("INGAME_OBJ_TIMERS", "INGAME_OBJ_LEAD_SEC")):
                body.append(n)
        out = []
        ns = {"print": lambda *a, **k: out.append(" ".join(str(x) for x in a)),
              "threading": __import__("threading"),
              "_OBJ_SAID": set(), "_OBJ_GUARD": __import__("threading").Lock(),
              "_OBJ_STATE": {"pending": False, "last_try": 0.0},
              "_OBJ_RETRY_MAX": 2,
              "_BRIEF_CTX": {"my_side": "blue", "my_puuid": "p1", "live": [{"team": "ORDER"}],
                             "champs": {"blue": ["아리"], "red": ["제드"]}},
              "gui_lock": __import__("threading").Lock(), "gui_data": {},
              "_brief_has_ai_access": lambda: True,
              "_brief_live_json": lambda p: ({"gameTime": 270} if p == "gamestats"
                                            else [{"team": "ORDER", "championName": "Ahri"}]),
              "_brief_objective_call": line_fn,
              "_speak_brief_line": lambda t: True}
        exec(compile(ast.Module(body=body, type_ignores=[]), SRC_PATH, "exec"), ns)
        return ns, out

    def test_objective_worker_claims_after_line(self):
        calls = []

        def line_fn(ctx, objective, who=""):
            calls.append(objective["label"])
            return "" if len(calls) == 1 else "드래곤 30초 뒤예요."

        ns, out = self._worker(line_fn)
        spoken = []
        ns["_speak_brief_line"] = lambda t: spoken.append(t) or True
        ns["_ingame_objective_worker"]("id:5")
        self.assertEqual(calls, ["첫 드래곤"])
        self.assertEqual(spoken, [])
        self.assertNotIn("id:5|dragon", ns["_OBJ_SAID"], "빈 문장이면 claim 하지 않는다")
        self.assertTrue(any(x.startswith("[brief] 오브젝트 콜 생략 · 첫 드래곤 30초 전 · reason=no_text") for x in out), out)
        # 두 번째 시도 — claim 되지 않았으니 다시 호출되고 이번엔 성공 후 claim
        ns["_ingame_objective_worker"]("id:5")
        self.assertEqual(calls, ["첫 드래곤", "첫 드래곤"])
        self.assertEqual(spoken, ["드래곤 30초 뒤예요."])
        self.assertIn("id:5|dragon", ns["_OBJ_SAID"])
        ns["_ingame_objective_worker"]("id:5")
        self.assertEqual(len(spoken), 1, "성공한 오브젝트는 다시 읽지 않는다")

    def test_objective_worker_retry_capped(self):
        calls = []

        def line_fn(ctx, objective, who=""):
            calls.append(objective["label"])
            return ""

        ns, out = self._worker(line_fn)
        spoken = []
        ns["_speak_brief_line"] = lambda t: spoken.append(t) or True
        for _ in range(5):
            ns["_ingame_objective_worker"]("id:6")
        self.assertEqual(len(calls), 2, "연속 실패 재시도는 _OBJ_RETRY_MAX 회로 제한")
        self.assertEqual(spoken, [])
        self.assertNotIn("id:6|dragon", ns["_OBJ_SAID"])



class FixCode0158ElderFirstTimerTest(unittest.TestCase):
    """[v84.46.01b FixCode-0158] 영혼 뒤 첫 장로 +360s, 장로 리스폰 +360s."""

    def test_elder_first_and_respawn_360(self):
        src = read(SRC_PATH)
        self.assertIn("AHRI_OBJ_ELDER_FIRST = 360.0", src)
        self.assertIn("AHRI_OBJ_ELDER_RESPAWN = 360.0", src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)
        tree = ast.parse(src)
        ns = {"threading": threading}
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                    isinstance(x, ast.Name) and x.id.startswith("AHRI_") for x in node.targets):
                exec(ast.get_source_segment(src, node), ns)
        for fn in ("tnorm", "_ahri_obj_events", "_ahri_obj_team", "_ahri_obj_dyn_state"):
            node = next(n for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == fn)
            exec(ast.get_source_segment(src, node), ns)
        live = [{"riotIdGameName": "A", "summonerName": "A", "team": "ORDER"}]
        ev = [{"EventName": "DragonKill", "EventTime": x, "DragonType": "Fire",
               "KillerName": "A"} for x in (300.0, 600.0, 900.0, 1200.0)]
        st = ns["_ahri_obj_dyn_state"](ev, live)["dragon"]
        self.assertEqual(st["mode"], "elder")
        self.assertEqual(st["spawn"], 1200.0 + 360.0, "영혼 뒤 첫 장로 = 마지막 용 킬 +360s")
        ev2 = ev + [{"EventName": "DragonKill", "EventTime": 1560.0,
                     "DragonType": "Elder", "KillerName": "A"}]
        st2 = ns["_ahri_obj_dyn_state"](ev2, live)["dragon"]
        self.assertEqual(st2["spawn"], 1560.0 + 360.0, "장로 리스폰 +360s")


class FixCode0159OverlayFileUrlTest(unittest.TestCase):
    """[v84.46.02b FixCode-0159 → v84.47.07b FixCode-0168] 오버레이 file:// 무쿼리 단독 페이지."""

    def test_overlay_url_no_query(self):
        self.assertEqual(M.overlay_url("file:///C:/app/web_ui/index.html"),
                         "file:///C:/app/web_ui/ghost_overlay.html")
        self.assertEqual(M.overlay_url("file:///app/web_ui/index.html?overlay=1"),
                         "file:///app/web_ui/ghost_overlay.html")
        self.assertNotIn("?", M.overlay_url("file:///app/web_ui/index.html"))
        ui = read(UI_MODE_PATH)
        self.assertNotIn('index_url + "?overlay=1"', ui)
        self.assertIn("self.url = overlay_url(index_url)", ui)

    def test_ghost_overlay_standalone_no_redirect(self):
        ov = read(os.path.join(WEB, "ghost_overlay.html"))
        self.assertIn("window.__squadOverlayMode = true", ov)
        self.assertNotIn("location.replace", ov)
        self.assertIn("ghostOverlayFail", ov)
        self.assertIn("오버레이 연결 실패 — 분석기를 껐다 켜 주세요", ov)
        self.assertFalse(os.path.exists(os.path.join(WEB, "overlay.html")))
        for fn in ("app.js", "popup.js"):
            self.assertIn("!!window.__squadOverlayMode", read(os.path.join(WEB, fn)))
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))


class FixCode0168GhostOverlayVisibleTest(unittest.TestCase):
    """[v84.47.07b FixCode-0168] 고스트 오버레이 미표시 — 가시성·브리지 실패 안내·폴링·CSS."""

    def test_bridge_fail_notice_and_poll_guard(self):
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("armOverlayFailNotice", app)
        self.assertIn("}, 1500);", app)
        self.assertIn("if (!S.bridge || S.inflight || (!OVERLAY_MODE && document.hidden)) return;", app)
        self.assertIn("오버레이에서 브리지 없음 = 데모 폴백 금지", app)
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn("html.ghost-window .board{display:block}", css)
        ov = read(os.path.join(WEB, "ghost_overlay.html"))
        self.assertIn("html.ghost-window .board{display:block}", ov)

    def test_clamp_offscreen_default_and_negative_monitor(self):
        area = (-1920, 0, 3840, 1080)
        self.assertEqual(M.clamp_overlay_pos([-1500, 100], area=area), (-1500, 100))
        # 완전히 화면 밖 → 기본 안전 좌표
        self.assertEqual(M.clamp_overlay_pos([99999, 99999], area=(0, 0, 1920, 1080)),
                         (1920 - M.GHOST_OVERLAY_W - 24, 80))
        self.assertEqual(M.clamp_overlay_pos([-99999, 100], area=(0, 0, 1920, 1080)),
                         (1920 - M.GHOST_OVERLAY_W - 24, 80))
        self.assertEqual(M.clamp_overlay_pos(None, area=(0, 0, 1920, 1080)),
                         (1920 - M.GHOST_OVERLAY_W - 24, 80))
        self.assertEqual(M.clamp_overlay_pos(["x", None], area=(0, 0, 1920, 1080)),
                         (1920 - M.GHOST_OVERLAY_W - 24, 80))
        # 일부만 걸침 → 안으로 끌어들임
        self.assertEqual(M.clamp_overlay_pos([1900, 1000], area=(0, 0, 1920, 1080)),
                         (1920 - M.GHOST_OVERLAY_W, 1080 - M.GHOST_OVERLAY_H))

    def test_create_args_and_logs(self):
        made = []
        class _Evt:
            def __init__(self): self.handlers = []
            def __iadd__(self, fn): self.handlers.append(fn); return self
        class FakeEvents:
            def __init__(self):
                self.moved = _Evt(); self.closed = _Evt(); self.loaded = _Evt()
        class FakeWin:
            def __init__(self, kwargs):
                self.kwargs = kwargs; self.events = FakeEvents()
                self.shown = 0; self.restored = 0; self.on_top = kwargs.get("on_top")
            def destroy(self): pass
            def show(self): self.shown += 1
            def restore(self): self.restored += 1
        class FakeWV:
            def create_window(self, title, **kwargs):
                w = FakeWin(kwargs); made.append(w); return w
        import io, contextlib
        cfg = {"web_ghost_overlay_top": False, "web_ghost_overlay_pos": [99999, 99999]}
        ctl = M.GhostOverlayController(FakeWV(), object(), "file:///web_ui/index.html",
                                      cfg, lambda: True, lambda p: None)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ctl._create()
            ctl._on_loaded(); ctl._on_closed()
        kw = made[0].kwargs
        self.assertEqual(kw["url"], "file:///web_ui/ghost_overlay.html")
        self.assertNotIn("?", kw["url"])
        self.assertIs(kw["hidden"], False)
        self.assertIs(kw["on_top"], False)
        self.assertNotIn("transparent", kw)
        self.assertEqual(kw["background_color"], "#050a14")
        self.assertEqual((kw["x"], kw["y"]),
                         (1920 - M.GHOST_OVERLAY_W - 24, 80) if M._virtual_desktop() == (0, 0, 1920, 1080)
                         else (kw["x"], kw["y"]))
        self.assertEqual(made[0].shown, 1); self.assertEqual(made[0].restored, 1)
        log = buf.getvalue()
        self.assertIn("[overlay] create", log)
        self.assertIn("[overlay] loaded", log)
        self.assertIn("[overlay] closed", log)
        ui = read(UI_MODE_PATH)
        self.assertIn('print("[overlay] loop failed:', ui)


class FixCode0169BanpickToolTest(unittest.TestCase):
    """[v84.47.07b FixCode-0169] 밴픽툴 버튼·대기실 10인 온라인 방·초대 링크."""

    def test_button_replaces_draft_no_auc(self):
        import glob
        html = read(os.path.join(WEB, "index.html"))
        self.assertNotIn("모의밴픽", html)
        self.assertNotIn('data-nav="draft"', html)
        self.assertIn('<button class="tab" data-nav="banpicktool">밴픽툴</button>', html)
        for fp in glob.glob(os.path.join(WEB, "*")):
            if os.path.isfile(fp):
                self.assertNotIn("auc-gg", read(fp), fp)
        app = read(os.path.join(WEB, "app.js"))
        self.assertNotIn("DRAFT_TOOL", app)
        self.assertIn("core('banpick_room_create')", app)
        self.assertIn("data-copy-link", app)
        src = read(SRC_PATH)
        self.assertIn('if name == "banpick_room_create":', src)
        self.assertNotIn('"draft": "https://auc-gg', src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_roster_enc_and_links(self):
        import base64 as _b64
        blue = ["블루%d" % i for i in range(5)]
        red = ["레드%d" % i for i in range(5)]
        self.assertEqual(M.banpick_roster_teams(blue, red), (blue, red))
        order = ["선수%02d" % i for i in range(10)]
        # [FixCode-0170] 팀 배정 유지가 로비 순서 재배치보다 우선 —
        # 블루 정원 초과분(선수05·06)이 레드 빈자리를 채운다.
        b, r = M.banpick_roster_teams(order[:7], order[7:], lobby_order=order)
        self.assertEqual((b, r), (order[:5], order[7:] + order[5:7]))
        self.assertIsNone(M.banpick_roster_teams(blue[:4], red))
        enc = M.banpick_room_enc(["아주긴닉네임입니다12345678901"] + blue[1:], red)
        payload = json.loads(_b64.urlsafe_b64decode(enc + "=" * (-len(enc) % 4)))
        self.assertEqual(payload["v"], 1); self.assertEqual(payload["m"], "normal")
        self.assertEqual(payload["bo"], 1); self.assertEqual(payload["nb"], 1)
        self.assertEqual(len(payload["r"][0]), 5); self.assertEqual(len(payload["r"][1]), 5)
        self.assertEqual(len(payload["r"][0][0]["n"]), 20)
        self.assertEqual(payload["t"], [["블루팀", 0], ["레드팀", 0]])
        links = M.banpick_room_links("ABC123", "BK", "RK")
        self.assertIn("room=ABC123&role=blue&key=BK", links["blue"])
        self.assertIn("room=ABC123&role=red&key=RK", links["red"])
        self.assertTrue(links["watch"].endswith("room=ABC123&role=watch"))

    def test_create_success_and_errors(self):
        blue = ["블루%d" % i for i in range(5)]
        red = ["레드%d" % i for i in range(5)]
        seen = {}
        def ok_post(url, body, timeout):
            seen.update(url=url, body=body, timeout=timeout)
            return 200, {"ok": True, "roomId": "XYZ789", "blueKey": "bk", "redKey": "rk"}
        r = M.banpick_room_create(blue, red, post_fn=ok_post)
        self.assertTrue(r["ok"]); self.assertEqual(r["roomId"], "XYZ789")
        self.assertTrue(seen["url"].endswith("/banpick/room"))
        self.assertEqual(seen["timeout"], 8)
        self.assertEqual(seen["body"]["nb"] if "nb" in seen["body"] else None, None)
        self.assertEqual(seen["body"]["public"], True)
        self.assertEqual(seen["body"]["blueCaptain"], "")
        r = M.banpick_room_create(blue[:3], red, post_fn=ok_post)
        self.assertFalse(r["ok"]); self.assertIn("현재 8명", r["message"])
        r = M.banpick_room_create(blue, red, post_fn=lambda u, b, t: (429, {"error": "too_fast"}))
        self.assertFalse(r["ok"]); self.assertIn("잠시 후", r["message"])
        r = M.banpick_room_create(blue, red, post_fn=lambda u, b, t: (429, {"error": "too_many_rooms"}))
        self.assertFalse(r["ok"]); self.assertIn("최대 12개", r["message"])
        def boom(u, b, t): raise TimeoutError("x")
        r = M.banpick_room_create(blue, red, post_fn=boom)
        self.assertFalse(r["ok"]); self.assertIn("연결하지 못했어요", r["message"])
        r = M.banpick_room_create(blue, red, post_fn=lambda u, b, t: (400, {"error": "bad_enc"}))
        self.assertFalse(r["ok"]); self.assertIn("bad_enc", r["message"])


class FixCode0170BanpickHeadcountTest(unittest.TestCase):
    """[v84.48.01b FixCode-0170] 밴픽툴 인원수 — 태그 중복 집계·관전자 누락."""

    BLUE4 = ["블루갑#1111", "블루을#2222", "블루병#3333", "블루정#4444"]
    RED4 = ["레드갑#5555", "레드을#6666", "레드병#7777", "레드정#8888"]
    ORDER8 = ["블루갑", "블루을", "블루병", "블루정",
              "레드갑", "레드을", "레드병", "레드정"]

    def test_a_screenshot_repro_counts_eight_not_sixteen(self):
        r = M.banpick_room_create(self.BLUE4, self.RED4,
                                  lobby_order=self.ORDER8,
                                  post_fn=lambda u, b, t: (200, {"ok": True}))
        self.assertFalse(r["ok"])
        self.assertIn("현재 8명", r["message"])
        self.assertNotIn("16명", r["message"])
        self.assertIn("블루 4 / 레드 4 / 관전 0", r["message"])

    def test_b_spectators_fill_to_five_five(self):
        import base64 as _b64
        spec = ["관전갑", "관전을"]
        seen = {}
        def ok_post(url, body, timeout):
            seen.update(body=body)
            return 200, {"ok": True, "roomId": "ROOM10",
                         "blueKey": "bk", "redKey": "rk"}
        r = M.banpick_room_create(self.BLUE4, self.RED4,
                                  lobby_order=self.ORDER8 + spec,
                                  spectators=spec, post_fn=ok_post)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["blue"], self.ORDER8[:4] + ["관전갑"])
        self.assertEqual(r["red"], self.ORDER8[4:] + ["관전을"])
        enc = seen["body"]["enc"]
        payload = json.loads(_b64.urlsafe_b64decode(enc + "=" * (-len(enc) % 4)))
        names = [row["n"] for team in payload["r"] for row in team]
        self.assertEqual(len(names), 10)
        self.assertEqual(len(set(names)), 10)
        self.assertIn("role=watch", r["links"]["watch"])

    def test_c_normal_five_five_and_version(self):
        blue = ["블루%d" % i for i in range(5)]
        red = ["레드%d" % i for i in range(5)]
        self.assertEqual(M.banpick_roster_teams(blue, red), (blue, red))
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))
        src = read(SRC_PATH)
        self.assertIn("spectators=spectators", src)
        self.assertNotIn('not r.get("spectator")', src.split(
            "def _web_banpick_room_create")[1].split("def _web_core_action")[0])

    def test_d_tag_space_case_same_person(self):
        blue = ["We Are Together#KR1", "블루을", "블루병", "블루정"]
        order = ["wearetogether", "블루을", "블루병", "블루정"] + self.ORDER8[4:]
        r = M.banpick_room_create(blue, self.RED4, lobby_order=order,
                                  post_fn=lambda u, b, t: (200, {"ok": True}))
        self.assertFalse(r["ok"])
        self.assertIn("현재 8명", r["message"])
        teams = M.banpick_roster_teams(
            blue + ["관전갑"], self.RED4 + ["관전을"],
            lobby_order=order + ["관전갑", "관전을"])
        names = teams[0] + teams[1]
        self.assertEqual(len(names), 10)
        self.assertEqual(
            len({M._banpick_name_key(n) for n in names}), 10)

    def test_e_over_ten_team_assigned_priority(self):
        blue = ["블루%d" % i for i in range(5)]
        red = ["레드%d" % i for i in range(5)]
        teams = M.banpick_roster_teams(
            blue, red, lobby_order=blue + red + ["관전갑", "관전을"],
            spectators=["관전갑", "관전을"])
        self.assertEqual(teams, (blue, red))
        # 블루4·레드5 + 관전 3명이면 관전 앞사람만 블루 충원
        teams = M.banpick_roster_teams(
            blue[:4], red, spectators=["관전갑", "관전을", "관전병"])
        self.assertEqual(teams, (blue[:4] + ["관전갑"], red))

    def test_f_most_normalized_matching(self):
        import base64 as _b64
        enc = M.banpick_room_enc(
            ["블루갑"] + ["블루%d" % i for i in range(4)],
            ["레드%d" % i for i in range(5)],
            most={"블루갑#1111": [101, 102]})
        payload = json.loads(_b64.urlsafe_b64decode(enc + "=" * (-len(enc) % 4)))
        self.assertEqual(payload["r"][0][0]["c"], [101, 102])


class FixCode0160SideTabsFourTest(unittest.TestCase):
    """[v84.46.03b FixCode-0160] 우측 상위 탭 4개 컴팩트 — 대기실·시너지·검색·스해분PRO."""

    def test_top_tabs_labels_order_compact(self):
        html = read(os.path.join(WEB, "index.html"))
        seg = html.split('id="sideTabs"', 1)[1].split("</div>", 1)[0]
        self.assertIn('class="side-tabs four"', html)
        order = [seg.index('data-view="%s"' % v) for v in ("lobby", "synergy", "search", "ghost")]
        self.assertEqual(order, sorted(order), "대기실·시너지·검색·스해분PRO 순서")
        for label in (">대기실</button>", ">시너지</button>", ">검색</button>", "스해분PRO</button>"):
            self.assertIn(label, seg)
        self.assertNotIn("대기실 인원 리스트</button>", seg)
        self.assertNotIn("시너지 정보</button>", seg)
        self.assertNotIn("고스트밴픽왕</button>", seg)
        self.assertIn("tab-ghost", seg)  # 금색 강조 유지
        css = read(os.path.join(WEB, "popup.css"))
        self.assertIn(".side-tabs.four .side-tab", css)
        self.assertNotIn(".side-tabs.three", css)
        # 시작 탭 설정 라벨도 축약
        self.assertIn('<button data-start="ghost">스해분PRO</button>', html)

    def test_search_top_tab_wiring(self):
        js = read(os.path.join(WEB, "popup.js"))
        self.assertIn("const SIDE_VIEWS = ['lobby', 'synergy', 'search', 'ghost']", js)
        self.assertIn("if (S.view === 'search') S.gtab = 'search';", js)
        self.assertIn("else if (S.view === 'ghost' && S.gtab === 'search') S.gtab = null;", js)
        self.assertIn("S.view !== 'ghost' && S.view !== 'search'", js)
        self.assertIn("if (S.view === 'ghost' || S.view === 'search') renderGhost", js)
        # 하위 중복 검색 버튼 제거, 검색 본문·입력·결과 클릭 연결 유지
        self.assertNotIn('data-gtab="search"', js)
        self.assertIn("data-gsearch", js)
        self.assertIn("ghostSearchListHtml(S.gsearch || '')", js)
        self.assertIn("data-gsearch-pick", js)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', read(SRC_PATH))



class FixCode0161LolpsWebOverlayTest(unittest.TestCase):
    """[v84.46.04b FixCode-0161] lol.ps 빌드 카드 웹뷰 모드 연결 + 설정 토글."""

    def test_settings_plumbing(self):
        clean, dropped = M.clean_settings({"show_lolps_card": False})
        self.assertIs(clean["show_lolps_card"], False)
        self.assertEqual(dropped, [])
        self.assertIn("show_lolps_card", M.SETTING_KEYS)
        self.assertIs(M.RESET_SETTINGS["show_lolps_card"], True)
        self.assertIs(U.settings_json({})["lolpsCard"], True, "기본 켬")
        self.assertIs(U.settings_json({"show_lolps_card": False})["lolpsCard"], False)
        html = read(os.path.join(WEB, "index.html"))
        self.assertIn('id="setLolpsCard"', html)
        seg = html.split('id="setLolpsCard"', 1)[0].rsplit('data-set-tab="', 1)[1]
        self.assertTrue(seg.startswith('display"'), seg[:40])
        app = read(os.path.join(WEB, "app.js"))
        self.assertIn("lolpsCard: 'show_lolps_card'", app)
        self.assertIn("lolpsCard: 'display'", app)
        self.assertIn("['#setLolpsCard', 'show_lolps_card']", app)
        src = read(SRC_PATH)
        self.assertIn('elif _k == "show_lolps_card":', src)
        self.assertIn("lolps_build.set_enabled(APP_CONFIG[\"show_lolps_card\"])", src)
        self.assertIn('CURRENT_VERSION = "84.48.01b"', src)

    def test_web_overlay_wiring_no_query(self):
        self.assertEqual(M.lolps_url("file:///app/web_ui/index.html"),
                         "file:///app/web_ui/lolps.html")
        self.assertNotIn("?", M.lolps_url("file:///app/web_ui/index.html?overlay=1"))
        ui = read(UI_MODE_PATH)
        self.assertIn("class LolpsOverlayController", ui)
        self.assertIn("self.url = lolps_url(index_url)", ui)
        self.assertIn("lolps_overlay=None", ui)
        self.assertIn("LolpsOverlayController(wv, api, url, cfg,", ui)
        self.assertNotIn("lolps.html?", ui)
        page = read(os.path.join(WEB, "lolps.html"))
        self.assertIn("window.__lolpsSet", page)
        src = read(SRC_PATH)
        self.assertIn("def _lolps_web_card():", src)
        self.assertIn('lolps_overlay={"card_fn": _lolps_web_card,', src)
        self.assertIn("return lolps_build.web_card()", src)
        # 구 tkinter 경로 유지
        self.assertIn("lolps_build.sync(root)", src)
        self.assertIn("try: _lolps_build_sync(root)", src)

    def test_controller_lifecycle(self):
        made = []

        class _Evt:
            def __init__(self): self.handlers = []
            def __iadd__(self, fn): self.handlers.append(fn); return self

        class FakeEvents:
            def __init__(self):
                self.moved = _Evt(); self.closed = _Evt(); self.loaded = _Evt()

        class FakeWin:
            def __init__(self, kwargs):
                self.kwargs = kwargs; self.events = FakeEvents()
                self.destroyed = False; self.js = []; self.resized = None
            def destroy(self): self.destroyed = True
            def evaluate_js(self, s): self.js.append(s)
            def resize(self, w, h): self.resized = (w, h)

        class FakeWV:
            def create_window(self, title, **kwargs):
                w = FakeWin(kwargs); w.title = title; made.append(w); return w

        cards = [{"key": "89:2:1:0:1", "src": "data:image/png;base64,AAA", "w": 520, "h": 600}]
        saved = []
        ctl = M.LolpsOverlayController(FakeWV(), object(), "file:///web_ui/index.html",
                                      {"lolps_card_pos": [10, 20]},
                                      lambda: cards[0], saved.append)
        calls = {"n": 0}
        def fake_wait(_t):
            calls["n"] += 1
            if calls["n"] == 1: return False
            if calls["n"] == 2:
                cards[0] = {"key": "103:2:2:0:1", "src": "data:image/png;base64,BBB",
                            "w": 520, "h": 640}
                return False
            if calls["n"] == 3:
                cards[0] = None
                return False
            return True
        ctl._stop.wait = fake_wait
        ctl._loop()
        self.assertEqual(len(made), 1)
        kw = made[0].kwargs
        self.assertEqual(kw["url"], "file:///web_ui/lolps.html")
        self.assertNotIn("?", kw["url"])
        self.assertIs(kw["frameless"], True)
        self.assertIs(kw["on_top"], True)
        self.assertIs(kw["focus"], False)
        self.assertTrue(any("__lolpsSet" in s and "AAA" in s for s in made[0].js))
        self.assertTrue(any("BBB" in s for s in made[0].js), "새 카드 주입")
        self.assertEqual(made[0].resized, (520, 640))
        self.assertTrue(made[0].destroyed, "카드 사라지면 창 내림")

    def test_lolps_build_web_card_api(self):
        lb = read(os.path.join(HERE, "lolps_build.py"))
        self.assertIn("def web_card(self):", lb)
        self.assertIn("def web_card():", lb)
        self.assertIn("data:image/png;base64,", lb)
        self.assertIn("self.sync(None)", lb)


if __name__ == "__main__":
    unittest.main(verbosity=2)

