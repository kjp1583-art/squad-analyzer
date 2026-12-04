"""보이스 팩 VERSIONS 하트비트 시험 — [롤닉, 버전, 마지막 실행, 보이스팩, 재생횟수] (v84.03).

squad_analyzer.py 는 Windows 전용 import 가 많아 필요한 함수만 AST 로 떼어 가짜 환경에서 돌린다.
확인: _version_row_values 가 B~E열 순서·타입을 지키는지, 보이스 팩 라벨이 설정을 따르는지,
      재생횟수가 누적·내려쓰기(flush) 되는지, 하트비트가 시트에 5열을 쓰는지(가짜 시트).
      python desktop/version_heartbeat_test.py
"""
import ast
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "squad_analyzer.py")

with open(SRC, encoding="utf-8") as _f:
    TREE = ast.parse(_f.read())

_DEFS = {n.name: n for n in TREE.body if isinstance(n, ast.FunctionDef)}
_VERSIONS_HEAD = None
for _node in TREE.body:
    if isinstance(_node, ast.Assign) and any(getattr(t, "id", "") == "VERSIONS_HEAD" for t in _node.targets):
        _VERSIONS_HEAD = ast.literal_eval(_node.value)


class FakeWs:
    def __init__(self, rows=None):
        self.rows = [list(r) for r in (rows or [])]
        self.updates = []
        self.appended = []

    def col_values(self, idx):
        return [str((r[idx - 1] if len(r) >= idx else "") or "") for r in self.rows]

    def update(self, range_name, values, **kw):
        self.updates.append((range_name, values))

    def append_row(self, values, **kw):
        self.appended.append(list(values))


class FakeSheet:
    def __init__(self):
        self.sheets = {}

    def worksheet(self, title):
        if title not in self.sheets:
            raise RuntimeError("no such sheet")
        return self.sheets[title]

    def add_worksheet(self, title, rows="100", cols="10"):
        self.sheets[title] = FakeWs([])
        return self.sheets[title]


def make_ns(config=None, play_start=0, nm="우리팀장#KR1", sheet=None):
    cfg = dict(config or {})
    ns = {
        "os": os, "sys": types.SimpleNamespace(frozen=False, executable=sys.executable),
        "time": types.SimpleNamespace(strftime=lambda fmt: "2026-12-04 18:00", sleep=lambda s: None),
        "APP_CONFIG": cfg,
        "save_config": lambda c: ns.setdefault("_saved", []).append(dict(c)),
        "CURRENT_VERSION": "84.03",
        "VERSIONS_HEAD": _VERSIONS_HEAD,
        "MY_RIOT_NAME": [nm],
        "global_spreadsheet": sheet,
        "print": lambda *a, **k: None,
        "_VOICE_PLAY": [play_start],
        "_VOICE_PLAY_DIRTY": [False],
    }
    nodes = [_DEFS[n] for n in ("_voice_pack_key", "_voice_pack_label", "_voice_play_total",
                                "_voice_play_bump", "_voice_play_flush", "_version_row_values")]
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), SRC, "exec"), ns)
    return ns


class RowTest(unittest.TestCase):
    def test_head_is_five_columns(self):
        self.assertEqual(_VERSIONS_HEAD, ["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"])

    def test_row_order_and_types(self):
        ns = make_ns(config={"voice_pack": "default"}, play_start=7)
        row = ns["_version_row_values"]("2026-12-04 18:00")
        self.assertEqual(row, ["84.03", "2026-12-04 18:00", "기본", "7"])

    def test_pack_label_follows_config(self):
        self.assertEqual(make_ns(config={})["_voice_pack_label"](), "기본", "설정이 비면 기본")
        self.assertEqual(make_ns(config={"voice_pack": "ari"})["_voice_pack_label"](), "아리")
        self.assertEqual(make_ns(config={"voice_pack": "hee"})["_voice_pack_label"](), "Heeッ")
        self.assertEqual(make_ns(config={"voice_pack": "이상한값"})["_voice_pack_label"](), "기본")

    def test_play_count_accumulates_and_flushes(self):
        ns = make_ns(play_start=3)
        ns["_voice_play_bump"](); ns["_voice_play_bump"](2)
        self.assertEqual(ns["_voice_play_total"](), 6)
        ns["_voice_play_flush"]()
        self.assertEqual(ns["APP_CONFIG"]["voice_play_total"], 6)
        self.assertEqual(ns["_VOICE_PLAY_DIRTY"][0], False, "내려쓴 뒤에는 dirty 가 꺼진다")
        ns["_voice_play_flush"]()
        self.assertEqual(len(ns["_saved"]), 1, "바뀐 게 없으면 다시 쓰지 않는다")



class MigrateTest(unittest.TestCase):
    """🎙 v84.03 — 표식 없는 옛 config 는 한 번만 '기본'(하윤)으로 옮기고, 이후엔 고른 값을 존중한다."""

    def _fn(self):
        return _DEFS["migrate_voice_pack"]

    def test_old_ari_moves_to_default_once(self):
        ns = {"print": lambda *a, **k: None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[self._fn()], type_ignores=[])), SRC, "exec"), ns)
        cfg = {"voice_pack": "ari", "spell_voice_pack": "ari"}
        self.assertTrue(ns["migrate_voice_pack"](cfg))
        self.assertEqual(cfg["voice_pack"], "default")
        self.assertEqual(cfg["voice_pack_v"], 4)
        cfg["voice_pack"] = "ari"          # 사용자가 다시 아리를 고른 뒤
        self.assertFalse(ns["migrate_voice_pack"](cfg), "두 번째 실행은 아무것도 바꾸지 않는다")
        self.assertEqual(cfg["voice_pack"], "ari")

    def test_old_spell_tts_moves_to_ari_link(self):
        ns = {"print": lambda *a, **k: None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[self._fn()], type_ignores=[])), SRC, "exec"), ns)
        cfg = {"voice_pack": "ari", "voice_pack_v": 3, "spell_voice_pack": "tts"}
        self.assertTrue(ns["migrate_voice_pack"](cfg))
        self.assertEqual(cfg["spell_voice_pack"], "ari")
        self.assertEqual(cfg["voice_pack"], "ari")
        self.assertEqual(cfg["voice_pack_v"], 4)

    def test_hee_choice_survives_first_migration(self):
        ns = {"print": lambda *a, **k: None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[self._fn()], type_ignores=[])), SRC, "exec"), ns)
        cfg = {}
        ns["migrate_voice_pack"](cfg)
        cfg["voice_pack"] = "hee"
        self.assertFalse(ns["migrate_voice_pack"](cfg))
        self.assertEqual(cfg["voice_pack"], "hee")

class HeartbeatTest(unittest.TestCase):
    def _run_once(self, sheet, ns_rows=None):
        """하트비트 몸통 1회 — sleep 을 예외로 끊어 while 을 한 바퀴만 돌린다."""
        ns = make_ns(sheet=sheet)
        calls = []
        def _sleep(sec):
            calls.append(sec)
            if len(calls) >= 2:            # 첫 sleep(90)은 통과, 주기 sleep(3600)에서 끊는다
                raise StopIteration
        ns["time"] = types.SimpleNamespace(strftime=lambda fmt: "2026-12-04 18:00", sleep=_sleep)
        node = _DEFS["_version_heartbeat_loop"]
        body = ast.parse(ast.unparse(node)).body[0]
        exec(compile(ast.fix_missing_locations(ast.Module(body=[body], type_ignores=[])), SRC, "exec"), ns)
        try:
            ns["_version_heartbeat_loop"]()
        except StopIteration:
            pass
        return ns

    def test_creates_sheet_with_five_column_head(self):
        sheet = FakeSheet()
        self._run_once(sheet)
        ws = sheet.sheets["VERSIONS"]
        self.assertEqual(ws.updates[0], ("A1:E1", [_VERSIONS_HEAD]))
        self.assertEqual(ws.appended[0][0], "우리팀장#KR1")
        self.assertEqual(len(ws.appended[0]), 5, "롤닉 + 4열")

    def test_updates_existing_row(self):
        sheet = FakeSheet()
        sheet.sheets["VERSIONS"] = FakeWs([["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"],
                                           ["우리팀장#KR1", "84.02", "2026-12-03 09:00", "아리", "120"]])
        self._run_once(sheet)
        ws = sheet.sheets["VERSIONS"]
        self.assertEqual(ws.updates[-1][0], "B2:E2")
        self.assertEqual(ws.updates[-1][1], [["84.03", "2026-12-04 18:00", "기본", "0"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
