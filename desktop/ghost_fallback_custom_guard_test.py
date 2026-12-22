"""🛡️ 고스트 밴픽왕 동결 로비 로스터 폴백 — 사설 내전(isCustom) 전용 가드 단위 테스트.

squad_analyzer.py 는 Windows 전용 import(winreg 등)가 많아 통째로 import 할 수 없다.
그래서 _draft_coach_tick 안의 동결 로비 로스터 폴백 블록만 글자 그대로 떼어
가짜 gui_data · 가짜 챔프선택 세션으로 실행한다(외부 접속·실제 롤 클라이언트 없음).

확인 항목
  ① 사설 내전(isCustomGame=True) → 폴백 실행, enemy_pus · _ep_by_pu · lane_enemy_pu · _pending_pool 채워짐
  ② 비내전(isCustomGame=False) → 폴백 차단(enemy_pus 비어 있음) + 차단 로그 1줄
  ③ isCustomGame 누락·None·문자열·숫자(불명/비불리언) → 전부 fail-closed 로 차단
  ④ 같은 판에서 차단 로그는 매 폴링마다 반복 출력하지 않는다

    python desktop/ghost_fallback_custom_guard_test.py
"""
import ast
import io
import os
import threading
import textwrap
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "squad_analyzer.py")
TEXT = open(SRC, encoding="utf-8").read()
TREE = ast.parse(TEXT)

GUARD_MARK = "        # 🛡️ [라이엇 정책] 사설 내전 로비 한정 허용"
NEXT_MARK = "        # 🧬 [2026-11-27 지시 2️⃣]"


def _fn_src(name):
    for n in TREE.body:
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return ast.get_source_segment(TEXT, n)
    raise AssertionError(name)


def _fallback_block():
    fn = _fn_src("_draft_coach_tick")
    assert fn.count(GUARD_MARK) == 1, "가드 블록이 _draft_coach_tick 안에 한 곳이어야 한다"
    start = fn.index(GUARD_MARK)
    end = fn.index(NEXT_MARK, start)
    return fn[start:end]


BLOCK = _fallback_block()
POS = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿"}


def _p(pu, pos):
    return {"puuid": pu, "name": pu + "#KR1", "chosen_pos_icon": pos}


BLUE = [(_p("me_pu", "TOP"), None), (_p("ally1", "JUNGLE"), None)]
RED = [(_p("red_top", "TOP"), None), (_p("red_jungle", "JUNGLE"), None),
       (_p("red_mid", "MIDDLE"), None), (_p("red_bot", "BOTTOM"), None),
       (_p("red_sup", "UTILITY"), None)]


def run_block(flag="__missing__", game_id=778899, mode="ban"):
    s_json = {"gameId": game_id}
    if flag != "__missing__":
        s_json["isCustomGame"] = flag
    ns = {
        "gui_lock": threading.Lock(),
        "gui_data": {"blue": BLUE, "red": RED},
        "POSITION_TRANSLATE_KOR": POS,
        "_GHOST_FB_SKIP_LAST": [""],
        "s_json": s_json,
        "enemy_pus": [],
        "my_pu": "me_pu",
        "my_pos": "정글",
        "mode": mode,
        "_ep_by_pu": {},
        "lane_enemy_pu": "",
        "_pending_pool": [],
        "print": print,
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        exec(compile(textwrap.dedent(BLOCK), "<ghost-fallback-block>", "exec"), ns)
    return ns, buf.getvalue()


class GhostFallbackCustomGuardTest(unittest.TestCase):
    def test_custom_game_fallback_runs_and_populates(self):
        ns, out = run_block(True)
        self.assertEqual(ns["enemy_pus"], ["red_top", "red_jungle", "red_mid", "red_bot", "red_sup"])
        self.assertEqual(ns["_ep_by_pu"], {
            "red_top": "탑", "red_jungle": "정글", "red_mid": "미드",
            "red_bot": "원딜", "red_sup": "서폿",
        })
        self.assertEqual(ns["lane_enemy_pu"], "red_jungle")     # my_pos=정글 ↔ 상대 정글
        self.assertEqual(ns["_pending_pool"], [
            ("red_top", "탑"), ("red_jungle", "정글"), ("red_mid", "미드"),
            ("red_bot", "원딜"), ("red_sup", "서폿"),
        ])
        self.assertIn("[ghost] 세션 상대정보 없음 → 동결 로비 로스터 폴백(5명)", out)

    def test_custom_false_blocks_fallback(self):
        ns, out = run_block(False)
        self.assertEqual(ns["enemy_pus"], [])
        self.assertEqual(ns["_ep_by_pu"], {})
        self.assertEqual(ns["lane_enemy_pu"], "")
        self.assertEqual(ns["_pending_pool"], [])
        self.assertIn("[ghost] 비내전(isCustomGame=False) → 동결 로비 로스터 폴백 차단", out)
        self.assertNotIn("세션 상대정보 없음", out)

    def test_missing_and_non_boolean_flags_fail_closed(self):
        for flag in ("__missing__", None, "true", "True", 1, 0, {}, []):
            with self.subTest(flag=flag):
                ns, out = run_block(flag)
                self.assertEqual(ns["enemy_pus"], [])
                self.assertEqual(ns["_ep_by_pu"], {})
                self.assertEqual(ns["lane_enemy_pu"], "")
                self.assertEqual(ns["_pending_pool"], [])
                self.assertIn("동결 로비 로스터 폴백 차단", out)

    def test_block_log_once_per_game(self):
        ns = {
            "gui_lock": threading.Lock(),
            "gui_data": {"blue": BLUE, "red": RED},
            "POSITION_TRANSLATE_KOR": POS,
            "_GHOST_FB_SKIP_LAST": [""],
            "s_json": {"gameId": 1234, "isCustomGame": False},
            "enemy_pus": [], "my_pu": "me_pu", "my_pos": "정글", "mode": "ban",
            "_ep_by_pu": {}, "lane_enemy_pu": "", "_pending_pool": [],
        }
        buf = io.StringIO()
        code = compile(textwrap.dedent(BLOCK), "<ghost-fallback-block>", "exec")
        with redirect_stdout(buf):
            for _ in range(5):
                exec(code, ns)
        self.assertEqual(buf.getvalue().count("[ghost] 비내전"), 1, buf.getvalue())
        self.assertEqual(ns["enemy_pus"], [])

    def test_guard_uses_champ_select_session_flag(self):
        self.assertIn('s_json.get("isCustomGame") is True', BLOCK)
        self.assertEqual(TEXT.count('s_json.get("isCustomGame") is True'), 1)
        self.assertTrue(any(isinstance(n, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "_GHOST_FB_SKIP_LAST" for t in n.targets)
            for n in TREE.body), "차단 로그 상태 전역이 없다")


if __name__ == "__main__":
    unittest.main(verbosity=2)
