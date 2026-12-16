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
import importlib
import importlib.util
import json
import os
import re
import sys
import types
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
        self.assertEqual(slot["tierLabel"], "다이아")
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

        def settings_fn(patch):
            self.got["settings"] = patch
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
        for label in ("팀초대", "호출자초대", "내전진행", "팀뽑선정", "모의밴픽", "SQUAD.GG",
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
        # 🔊 [아리 요청 7] 보이스 팩 볼륨은 기존 브리핑·스펠 볼륨 키에 저장된다
        self.assertIn('"brief_volume": 100', self.src)
        self.assertIn('"spell_volume": 100', self.src)

    def test_web_apply_settings_wires_voice_volume(self):
        # 🔊 [아리 요청 7] 웹 설정 voice_volume → 실제 재생에 쓰는 brief_volume·spell_volume 으로 저장
        fn = next(n for n in ast.walk(self.tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_web_apply_settings")
        body = ast.dump(fn)
        self.assertIn("voice_volume", body)
        self.assertIn("brief_volume", body)
        self.assertIn("spell_volume", body)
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


def load_tests(loader, standard_tests, pattern):
    """CI(analyzer-test-build.yml)는 이 파일 하나만 돌린다 — 자동 업데이트 가드 시험도 함께 싣는다."""
    standard_tests.addTests(loader.loadTestsFromModule(GUARD_TESTS))
    return standard_tests


if __name__ == "__main__":
    unittest.main(verbosity=2)
