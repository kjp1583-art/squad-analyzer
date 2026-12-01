"""🚫 고스트밴픽왕 노밴 처리(v83.94) 단위 테스트 — ① 노밴 챔프 밴 추천 제외 ② 노밴 시너지 위협 가중.

[2026-12-01 사장님 제보] "노밴을 인지하고 게임시작해서 고스트밴픽왕도 노밴을 인지하고 있는데도
밴추천에 노밴이 뜨는 문제" — 원인은 금지 문장이 프롬프트에만 있었던 것(사전 스코어링 보드에는 그대로).

squad_analyzer.py 는 Windows 전용 import 가 많아 필요한 함수만 AST 로 떼어 실행한다
(draft_person_test.py · clan_line_ep_test.py 와 같은 방식). 외부 접속·실제 시트 없음.
   python3 desktop/coach_noban_test.py
"""
import ast
import os
import re
import time
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "squad_analyzer.py")
TEXT = open(SRC, encoding="utf-8").read()
TREE = ast.parse(TEXT)

FUNCS = ("tnorm", "_noban_set", "_noban_syn_rank", "_noban_syn_bonus_map", "_noban_syn_lines", "_josa",
         "_ban_candidates", "_ban_board_lines", "_cut_ban_lines", "_split_reason")
CONSTS = ("_BAN_LIMIT", "_NOBAN_SYN_MIN_N", "_NOBAN_SYN_MIN_WR", "_NOBAN_SYN_CAP",
          "_NOBAN_SYN_LIMIT", "_NOBAN_SYN_PRO_N")


def load_env():
    body = [n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name in FUNCS]
    missing = set(FUNCS) - {n.name for n in body}
    assert not missing, f"squad_analyzer.py 에서 함수를 못 찾음: {sorted(missing)}"
    consts = {}
    for n in TREE.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            if n.targets[0].id in CONSTS:
                consts[n.targets[0].id] = ast.literal_eval(n.value)
    ns = dict(consts)
    ns.update({"time": time, "re": re})
    exec(compile(ast.Module(body=body, type_ignores=[]), SRC, "exec"), ns)
    return ns


class T_NobanSet(unittest.TestCase):
    """표기차 흡수 — '미스 포츈'/'미스포츈', 앞뒤 공백."""

    def test_normalizes_spacing(self):
        N = load_env()["_noban_set"]
        self.assertEqual(N(["미스 포츈", " 파이크 ", ""]), {"미스포츈", "파이크"})
        self.assertEqual(N(None), set())


class T_BanExclude(unittest.TestCase):
    """① 노밴 챔프는 후보·보드에서 아예 빠진다(프롬프트만으로는 샜다)."""

    def _rows(self):
        return [
            {"champ": "파이크", "name": "상대1", "p_show": 0.90, "g": 30, "w": 21},   # 노밴인데 1등감
            {"champ": "레나타글라스크", "name": "상대2", "p_show": 0.60, "g": 20, "w": 13},
            {"champ": "미스 포츈", "name": "상대3", "p_show": 0.50, "g": 20, "w": 12},
        ]

    def test_without_noban_top_is_noban_champ(self):
        B = load_env()["_ban_candidates"]
        out = B(self._rows(), limit=10)
        self.assertEqual(out[0]["champ"], "파이크")      # 대조군 — 노밴 정보가 없으면 1등이다

    def test_noban_champ_removed_from_candidates(self):
        B = load_env()["_ban_candidates"]
        out = B(self._rows(), limit=10, noban=["파이크"])
        names = [c["champ"] for c in out]
        self.assertNotIn("파이크", names)
        self.assertEqual(names[0], "레나타글라스크")

    def test_noban_spacing_variant_removed(self):
        B = load_env()["_ban_candidates"]
        for declared in ("미스 포츈", "미스포츈", " 미스 포츈 "):
            out = B(self._rows(), limit=10, noban=[declared])
            self.assertNotIn("미스 포츈", [c["champ"] for c in out], declared)

    def test_board_lines_have_no_noban(self):
        ns = load_env()
        out = ns["_ban_candidates"](self._rows(), limit=10, noban=["파이크"])
        lines = ns["_ban_board_lines"](out)
        self.assertFalse(any("파이크" in x for x in lines), lines)

    def test_noban_and_dead_both_excluded(self):
        B = load_env()["_ban_candidates"]
        out = B(self._rows(), limit=10, noban=["파이크"], dead=["미스 포츈"])
        self.assertEqual([c["champ"] for c in out], ["레나타글라스크"])


class T_NobanSyn(unittest.TestCase):
    """② 노밴 챔프와 '같이 나오면 이기는' 시너지 챔프 → 위협도 가산."""

    def test_partner_of_noban_found(self):
        R = load_env()["_noban_syn_rank"]
        out = R(["파이크"], {("파이크", "레나타글라스크"): (0.68, 12, "내전"),
                             ("파이크", "진"): (0.52, 30, "내전"),          # 승률 미달
                             ("아리", "신드라"): (0.70, 30, "내전")})        # 노밴과 무관
        self.assertEqual([d["champ"] for d in out], ["레나타글라스크"])
        self.assertEqual(out[0]["with"], "파이크")
        self.assertAlmostEqual(out[0]["wr"], 0.68, places=3)
        self.assertGreater(out[0]["bonus"], 0)

    def test_reverse_pair_and_spacing(self):
        R = load_env()["_noban_syn_rank"]
        out = R(["미스 포츈"], {("루루", "미스포츈"): (0.62, 20, "내전")})
        self.assertEqual(out[0]["champ"], "루루")

    def test_noban_champs_are_not_offered_as_partner(self):
        """노밴 챔프가 둘이면 서로를 시너지 후보로 올리지 않는다(둘 다 밴 금지)."""
        R = load_env()["_noban_syn_rank"]
        out = R(["파이크", "레나타글라스크"], {("파이크", "레나타글라스크"): (0.75, 30, "내전")})
        self.assertEqual(out, [])

    def test_small_sample_trust_shrink(self):
        R = load_env()["_noban_syn_rank"]
        out = R(["파이크"], {("파이크", "케인"): (0.83, 6, "내전"),     # 6판 — 신뢰도 0.3
                             ("파이크", "레나타글라스크"): (0.65, 40, "내전")})   # 40판 — 신뢰도 1.0
        self.assertEqual([d["champ"] for d in out], ["레나타글라스크", "케인"])

    def test_bonus_capped(self):
        R = load_env()["_noban_syn_rank"]
        env = load_env()
        out = R(["파이크"], {("파이크", "케인"): (1.0, 60, "내전")})
        self.assertLessEqual(out[0]["bonus"], env["_NOBAN_SYN_CAP"])

    def test_bonus_map_and_lines(self):
        ns = load_env()
        ranked = ns["_noban_syn_rank"](["파이크"], {("파이크", "레나타글라스크"): (0.68, 12, "내전")})
        m = ns["_noban_syn_bonus_map"](ranked)
        self.assertIn("레나타글라스크", m)
        lines = ns["_noban_syn_lines"](ranked, {"파이크": "파이크", "레나타글라스크": "레나타 글라스크"})
        self.assertIn("레나타 글라스크", lines[0])
        self.assertIn("파이크", lines[0])
        self.assertIn("12판", lines[0])
        self.assertIn("파이크와 함께", lines[0])      # '크'는 받침 없음 → '와'

    def test_josa_picks_particle(self):
        J = load_env()["_josa"]
        self.assertEqual(J("리신", "과", "와"), "과")
        self.assertEqual(J("아리", "과", "와"), "와")
        self.assertEqual(J("", "과", "와"), "와")


class T_ScoreWithSynergy(unittest.TestCase):
    """시너지 챔프가 같은 등장확률의 다른 후보를 실제로 앞지르는지."""

    def _rows(self):
        return [
            {"champ": "파이크", "name": "상대1", "p_show": 0.80, "g": 30, "w": 21},
            {"champ": "레나타글라스크", "name": "상대2", "p_show": 0.45, "g": 20, "w": 11},
            {"champ": "진", "name": "상대3", "p_show": 0.45, "g": 20, "w": 13},   # 동률이면 이쪽이 위
        ]

    def test_synergy_partner_rises(self):
        ns = load_env()
        base = ns["_ban_candidates"](self._rows(), limit=10, noban=["파이크"])
        ranked = ns["_noban_syn_rank"](["파이크"], {("파이크", "레나타글라스크"): (0.70, 30, "내전")})
        with_syn = ns["_ban_candidates"](self._rows(), limit=10, noban=["파이크"],
                                         noban_syn=ns["_noban_syn_bonus_map"](ranked))
        self.assertEqual(base[0]["champ"], "진")                 # 노밴 시너지 정보가 없으면 진이 1등
        self.assertEqual(with_syn[0]["champ"], "레나타글라스크")   # 시너지 가산으로 1등
        self.assertGreater(with_syn[0]["threat"], base[0]["threat"])
        self.assertEqual(with_syn[0]["syn"]["with"], "파이크")

    def test_board_shows_synergy_reason(self):
        ns = load_env()
        ranked = ns["_noban_syn_rank"](["파이크"], {("파이크", "레나타글라스크"): (0.70, 30, "내전")})
        cands = ns["_ban_candidates"](self._rows(), limit=10, noban=["파이크"],
                                      noban_syn=ns["_noban_syn_bonus_map"](ranked))
        lines = ns["_ban_board_lines"](cands)
        hit = [x for x in lines if "레나타글라스크" in x]
        self.assertTrue(hit and "시너지" in hit[0], lines)


class T_CutLines(unittest.TestCase):
    """응답 후처리 — 모델이 그래도 노밴 챔프를 적어 냈으면 그 줄을 자르고 번호를 다시 매긴다."""

    def test_cuts_noban_and_dead(self):
        ns = load_env()
        txt = "1. 파이크 — 30판 70%\n2. 아리 — 20판 55%\n3. 진 — 18판 50%"
        keep, cut = ns["_cut_ban_lines"](txt.split("\n"), dead=["진"], noban=["파이크"])
        self.assertEqual(cut, ["파이크", "진"])
        self.assertEqual(keep, ["1. 아리 — 20판 55%"])   # 번호 재정렬

    def test_spacing_variant_cut(self):
        ns = load_env()
        keep, cut = ns["_cut_ban_lines"](["1. 미스포츈 — 12판 60%"], noban=["미스 포츈"])
        self.assertEqual(cut, ["미스포츈"])
        self.assertEqual(keep, [])

    def test_untouched_when_no_block(self):
        ns = load_env()
        lines = ["1. 아리 — 20판 55%", "2. 진 — 18판 50%"]
        keep, cut = ns["_cut_ban_lines"](lines, dead=["파이크"])
        self.assertEqual(keep, lines)
        self.assertEqual(cut, [])

    def test_keeps_non_numbered_lines(self):
        ns = load_env()
        lines = ["🆚 아리 / 진  🎯 초반 주도", "1. 아리 — 20판 55%"]
        keep, cut = ns["_cut_ban_lines"](lines, noban=["파이크"])
        self.assertEqual(keep, lines)


if __name__ == "__main__":
    unittest.main(verbosity=2)
