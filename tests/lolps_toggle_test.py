# -*- coding: utf-8 -*-
"""🖥 [v83.94] 챔피언 선택 후 lol.ps 템트리 카드 표시 설정(켜기/끄기) 회귀 테스트.

  python3 tests/lolps_toggle_test.py

[2026-12-01 사장님 지시] "챔피언선택하고나면 lol.ps템트리 오버레이뜨는거 끌수있는 설정옵션 추가해줘"
  - 기본값은 켬(ON) — 기존 사용자 동작이 바뀌지 않아야 한다.
  - 끄면 ① 새 카드를 요청하지 않고 ② 떠 있던 카드는 바로 내린다.
  - 설정은 config.json 에 저장되고 다시 읽힌다(APP_CONFIG["show_lolps_card"]).

이 환경에는 tkinter(디스플레이)가 없다 — 창은 만들지 않고 tracker 상태만 본다.
"""
import ast
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DESKTOP = os.path.join(ROOT, "desktop")
if DESKTOP not in sys.path:
    sys.path.insert(0, DESKTOP)

import lolps_build as L  # noqa: E402

SRC = os.path.join(DESKTOP, "squad_analyzer.py")


class FakeOverlay:
    """창 대신 '무엇을 했는지'만 기록."""

    def __init__(self):
        self.hidden = 0
        self.shown = []
        self.collapsed = False
        self.dock_fn = None

    def hide(self, dismiss=False):
        self.hidden += 1

    def show(self, image, key, collapsed=False):
        self.shown.append(key)
        return key


class FakeStore:
    """네트워크를 타지 않는 BuildStore 대역 — 요청만 기록."""

    def __init__(self):
        self.requests = []
        self.taken = []

    def request(self, champion_id, lane=None, fetch=None):
        self.requests.append((champion_id, lane))

    def take_result(self, champion_id, lane):
        return None

    def peek(self, champion_id, lane):
        return None, "none"


class T_OverlayToggle(unittest.TestCase):
    def setUp(self):
        self.t = L.BuildTracker()
        self.t.store = FakeStore()

    def test_default_is_on(self):
        self.assertTrue(self.t.is_enabled())
        self.assertTrue(L.BuildTracker().enabled)

    def test_off_hides_visible_card_and_clears_target(self):
        ov = FakeOverlay()
        self.t.overlay = ov
        self.t._shown_target = (64, None)
        self.t.target = (64, None)
        self.t.set_enabled(False)
        self.assertFalse(self.t.is_enabled())
        self.assertEqual(ov.hidden, 1)                 # 떠 있던 카드를 즉시 내린다
        self.assertIsNone(self.t._shown_target)
        self.assertEqual(self.t.target, (0, None))

    def test_off_blocks_feed(self):
        self.t.set_enabled(False)
        self.t.feed(64, "정글", "ChampSelect")
        self.assertEqual(self.t.target, (0, None))
        self.assertEqual(self.t.store.requests, [])    # 네트워크 요청도 안 한다

    def test_off_sync_keeps_overlay_hidden(self):
        ov = FakeOverlay()
        self.t.overlay = ov
        self.t.set_enabled(False)
        self.t.sync(None)
        self.assertGreaterEqual(ov.hidden, 1)          # 매 틱 내림 상태를 유지
        self.assertEqual(ov.shown, [])

    def test_off_sync_does_not_create_window(self):
        self.t.set_enabled(False)
        self.t.sync(object())                          # root 를 줘도 창을 만들지 않는다
        self.assertIsNone(self.t.overlay)

    def test_on_again_works(self):
        self.t.set_enabled(False)
        self.t.set_enabled(True)
        self.assertTrue(self.t.is_enabled())
        self.t.feed(64, "정글", "ChampSelect")
        self.assertEqual(self.t.target[0], 64)
        self.assertEqual(self.t.store.requests[0][0], 64)

    def test_module_wrappers(self):
        try:
            L.set_enabled(False)
            self.assertFalse(L.is_enabled())
        finally:
            L.set_enabled(True)
        self.assertTrue(L.is_enabled())


def _config_ns(tmpdir):
    """squad_analyzer.py 의 load_config/save_config 만 떼어 임시 폴더로 실행."""
    with io.open(SRC, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("load_config", "save_config")]
    assert len(body) == 2, "load_config/save_config 를 못 찾음"
    ns = {"os": os, "json": json,
          "CONFIG_DIR": tmpdir, "CONFIG_FILE": os.path.join(tmpdir, "config.json")}
    exec(compile(ast.Module(body=body, type_ignores=[]), SRC, "exec"), ns)
    return ns


class T_ConfigPersist(unittest.TestCase):
    """설정 저장/불러오기 — 기본 켬, 끈 값이 다음 실행에도 남는다."""

    def test_default_on(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = _config_ns(d)["load_config"]()
        self.assertIs(cfg.get("show_lolps_card"), True)

    def test_off_is_saved_and_reloaded(self):
        with tempfile.TemporaryDirectory() as d:
            ns = _config_ns(d)
            cfg = ns["load_config"]()
            cfg["show_lolps_card"] = False
            ns["save_config"](cfg)
            again = _config_ns(d)["load_config"]()
        self.assertIs(again.get("show_lolps_card"), False)

    def test_source_wires_setting_to_overlay(self):
        """소스 계약 — 설정 UI 변수·저장·즉시 적용·부팅 적용이 모두 이어져 있는지."""
        with io.open(SRC, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn('APP_CONFIG.get("show_lolps_card", True)', src)
        self.assertIn('APP_CONFIG["show_lolps_card"] = bool(self.var_lps.get())', src)
        self.assertIn("lolps_build.set_enabled(APP_CONFIG[\"show_lolps_card\"])", src)
        self.assertIn('lolps_build.set_enabled(bool(APP_CONFIG.get("show_lolps_card", True)))', src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
