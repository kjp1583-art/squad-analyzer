"""보이스 팩 VERSIONS 하트비트 시험 — [롤닉, 버전, 마지막 실행, 보이스팩, 재생횟수] (v84.03 → v84.09).

squad_analyzer.py 는 Windows 전용 import 가 많아 필요한 함수만 AST 로 떼어 가짜 환경에서 돌린다.
확인: _version_row_values 가 B~E열 순서·타입을 지키는지, 보이스 팩 라벨이 설정을 따르는지,
      재생횟수가 누적·'즉시' 내려쓰기 되는지(v84.09), _push_versions_row 가
      머리글 보강·upsert·쿨다운(60초)을 지키는지, 하트비트가 시트에 5열을 쓰는지(가짜 시트).
      python desktop/version_heartbeat_test.py
"""
import ast
import os
import sys
import threading
import time as _real_time
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "squad_analyzer.py")

with open(SRC, encoding="utf-8") as _f:
    TREE = ast.parse(_f.read())

_DEFS = {n.name: n for n in TREE.body if isinstance(n, ast.FunctionDef)}
_ASSIGN = {}
for _node in TREE.body:
    if isinstance(_node, ast.Assign):
        for _t in _node.targets:
            if getattr(_t, "id", "") in ("VERSIONS_HEAD", "_A1_COLS", "VERSIONS_PUSH_EVERY"):
                try:
                    _ASSIGN[_t.id] = ast.literal_eval(_node.value)
                except Exception:
                    pass
_VERSIONS_HEAD = _ASSIGN.get("VERSIONS_HEAD")


class FakeWs:
    def __init__(self, rows=None):
        self.rows = [list(r) for r in (rows or [])]
        self.updates = []
        self.appended = []

    def row_values(self, idx):
        return list(self.rows[idx - 1]) if len(self.rows) >= idx else []

    def col_values(self, idx):
        return [str((r[idx - 1] if len(r) >= idx else "") or "") for r in self.rows]

    def update(self, range_name, values, **kw):
        self.updates.append((range_name, values))

    def append_row(self, values, **kw):
        self.appended.append(list(values))
        self.rows.append(list(values))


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


CLOCK = [1000.0]


def make_ns(config=None, play_start=0, nm="우리팀장#KR1", sheet=None):
    cfg = dict(config or {})
    CLOCK[0] = 1000.0
    ns = {
        "os": os, "sys": types.SimpleNamespace(frozen=False, executable=sys.executable),
        "time": types.SimpleNamespace(strftime=lambda fmt: "2026-12-04 18:00", sleep=lambda s: None,
                                      time=lambda: CLOCK[0]),
        "threading": threading,
        "APP_CONFIG": cfg,
        "save_config": lambda c: ns.setdefault("_saved", []).append(dict(c)),
        "CURRENT_VERSION": "84.09",
        "VERSIONS_HEAD": _VERSIONS_HEAD,
        "VERSIONS_PUSH_EVERY": _ASSIGN.get("VERSIONS_PUSH_EVERY", 60),
        "_A1_COLS": _ASSIGN.get("_A1_COLS", "ABCDEFGH"),
        "MY_RIOT_NAME": [nm],
        "global_spreadsheet": sheet,
        "print": lambda *a, **k: None,
        "_VOICE_PLAY": [play_start],
        "_VOICE_PLAY_DIRTY": [False],
        "_VOICE_PLAY_LOCK": threading.RLock(),
        "_VERSIONS_PUSH_LOCK": threading.Lock(),
        "_VERSIONS_PUSH_LAST": [0.0],
        "_VERSIONS_PUSH_STATE": {"busy": False, "any": False, "force": False},
    }
    ns["_push_versions_async"] = lambda force=False: ns.setdefault("_push_reqs", []).append(bool(force))
    nodes = [_DEFS[n] for n in ("_voice_pack_key", "_voice_pack_label", "_voice_play_total",
                                "_voice_play_bump", "_voice_play_flush", "_version_row_values",
                                "_push_versions_row")]
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), SRC, "exec"), ns)
    return ns


class RowTest(unittest.TestCase):
    def test_head_is_five_columns(self):
        self.assertEqual(_VERSIONS_HEAD, ["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"])

    def test_row_order_and_types(self):
        ns = make_ns(config={"voice_pack": "default"}, play_start=7)
        row = ns["_version_row_values"]("2026-12-04 18:00")
        self.assertEqual(row, ["84.09", "2026-12-04 18:00", "기본", "7"])

    def test_pack_label_follows_config(self):
        self.assertEqual(make_ns(config={})["_voice_pack_label"](), "기본", "설정이 비면 기본")
        self.assertEqual(make_ns(config={"voice_pack": "ari"})["_voice_pack_label"](), "아리")
        self.assertEqual(make_ns(config={"voice_pack": "hee"})["_voice_pack_label"](), "Heeッ")
        self.assertEqual(make_ns(config={"voice_pack": "winter"})["_voice_pack_label"](), "겨울")
        self.assertEqual(make_ns(config={"voice_pack": "이상한값"})["_voice_pack_label"](), "기본")


class PlayCountTest(unittest.TestCase):
    """🎙 [v84.09] 재생 즉시 저장 — 60분 하트비트 전에 꺼도 누적이 0 으로 돌아가지 않는다."""

    def test_bump_persists_immediately(self):
        ns = make_ns(play_start=3)
        ns["_voice_play_bump"]()
        self.assertEqual(ns["APP_CONFIG"]["voice_play_total"], 4, "한 번 재생 = 즉시 파일에 4")
        self.assertEqual(len(ns["_saved"]), 1)
        self.assertEqual(ns["_VOICE_PLAY_DIRTY"][0], False)

    def test_each_bump_persists(self):
        ns = make_ns(play_start=0)
        ns["_voice_play_bump"](); ns["_voice_play_bump"](2)
        self.assertEqual(ns["_voice_play_total"](), 3)
        self.assertEqual(len(ns["_saved"]), 2, "재생마다 저장된다")
        self.assertEqual(ns["_saved"][-1]["voice_play_total"], 3)

    def test_flush_without_change_writes_nothing(self):
        ns = make_ns(play_start=5)
        ns["_voice_play_flush"]()
        self.assertEqual(ns.get("_saved", []), [])

    def test_bump_requests_sheet_push(self):
        ns = make_ns(play_start=1)
        ns["_voice_play_bump"]()
        self.assertEqual(ns.get("_push_reqs"), [False], "쿨다운을 지키는 일반 시트 갱신 요청")


class PushRowTest(unittest.TestCase):
    """🎙 [v84.09] VERSIONS 한 줄 upsert — 머리글 보강·쿨다운·force."""

    def test_creates_sheet_with_five_column_head(self):
        sheet = FakeSheet()
        ns = make_ns(sheet=sheet)
        self.assertTrue(ns["_push_versions_row"](force=True))
        ws = sheet.sheets["VERSIONS"]
        self.assertEqual(ws.updates[0], ("A1:E1", [_VERSIONS_HEAD]))
        self.assertEqual(ws.appended[0][0], "우리팀장#KR1")
        self.assertEqual(len(ws.appended[0]), 5, "롤닉 + 4열")

    def test_updates_existing_row(self):
        sheet = FakeSheet()
        sheet.sheets["VERSIONS"] = FakeWs([["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"],
                                          ["우리팀장#KR1", "84.08", "2026-12-03 09:00", "아리", "120"]])
        ns = make_ns(sheet=sheet)
        self.assertTrue(ns["_push_versions_row"](force=True))
        ws = sheet.sheets["VERSIONS"]
        self.assertEqual(ws.updates[-1][0], "B2:E2")
        self.assertEqual(ws.updates[-1][1], [["84.09", "2026-12-04 18:00", "기본", "0"]])
        self.assertEqual(ws.appended, [], "같은 롤닉은 덧붙이지 않는다")

    def test_backfills_empty_header_tail_only(self):
        """D1:E1 이 비어 있던 옛 시트 — 빠진 두 칸만 채우고 기존 머리글은 건드리지 않는다."""
        sheet = FakeSheet()
        sheet.sheets["VERSIONS"] = FakeWs([["롤닉", "버전", "마지막 실행"], ["우리팀장#KR1", "84.08", "", "", ""]])
        ns = make_ns(sheet=sheet)
        self.assertTrue(ns["_push_versions_row"](force=True))
        ws = sheet.sheets["VERSIONS"]
        self.assertEqual(ws.updates[0], ("D1:E1", [["보이스팩", "재생횟수"]]))
        self.assertEqual(ws.updates[-1][0], "B2:E2")

    def test_cooldown_blocks_second_write(self):
        sheet = FakeSheet()
        sheet.sheets["VERSIONS"] = FakeWs([["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"],
                                          ["우리팀장#KR1", "84.08", "", "", ""]])
        ns = make_ns(sheet=sheet)
        self.assertTrue(ns["_push_versions_row"]())
        self.assertFalse(ns["_push_versions_row"](), "60초 안에는 다시 쓰지 않는다(429 보호)")
        self.assertEqual(len(sheet.sheets["VERSIONS"].updates), 1)
        CLOCK[0] += 61
        self.assertTrue(ns["_push_versions_row"](), "쿨다운이 지나면 다시 쓴다")

    def test_force_ignores_cooldown(self):
        sheet = FakeSheet()
        sheet.sheets["VERSIONS"] = FakeWs([["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"],
                                          ["우리팀장#KR1", "84.08", "", "", ""]])
        ns = make_ns(sheet=sheet)
        ns["_push_versions_row"](force=True)
        self.assertTrue(ns["_push_versions_row"](force=True), "보이스팩 변경은 쿨다운을 무시")
        self.assertEqual(len(sheet.sheets["VERSIONS"].updates), 2)

    def test_no_riot_name_no_write(self):
        sheet = FakeSheet()
        ns = make_ns(nm="", sheet=sheet)
        self.assertFalse(ns["_push_versions_row"](force=True))
        self.assertEqual(sheet.sheets, {})

    def test_no_sheet_no_write(self):
        ns = make_ns(sheet=None)
        self.assertFalse(ns["_push_versions_row"](force=True))

    def test_push_flushes_play_count_to_file(self):
        sheet = FakeSheet()
        sheet.sheets["VERSIONS"] = FakeWs([["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"],
                                          ["우리팀장#KR1", "84.08", "", "", ""]])
        ns = make_ns(play_start=9, sheet=sheet)
        ns["_push_versions_row"](force=True)
        self.assertEqual(sheet.sheets["VERSIONS"].updates[-1][1][0][-1], "9", "시트 E열 = 재생횟수")


class MigrateTest(unittest.TestCase):
    """🎙 v84.03 — 표식 없는 옛 config 는 한 번만 '기본'(하윤)으로 옮기고, 이후엔 고른 값을 존중한다."""

    def _fn(self):
        return _DEFS["migrate_voice_pack"]

    def test_old_ari_moves_to_default_once(self):
        ns = {"print": lambda *a, **k: None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[self._fn()], type_ignores=[])), SRC, "exec"), ns)
        cfg = {"voice_pack": "ari"}
        self.assertTrue(ns["migrate_voice_pack"](cfg))
        self.assertEqual(cfg["voice_pack"], "default")
        self.assertEqual(cfg["voice_pack_v"], 5)
        cfg["voice_pack"] = "ari"          # 사용자가 다시 아리를 고른 뒤
        self.assertFalse(ns["migrate_voice_pack"](cfg), "두 번째 실행은 아무것도 바꾸지 않는다")
        self.assertEqual(cfg["voice_pack"], "ari")

    def test_old_spell_keys_are_removed(self):
        """스펠체크 기능과 함께 없어진 설정 키는 남아 있으면 지운다(다른 값은 그대로)."""
        ns = {"print": lambda *a, **k: None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[self._fn()], type_ignores=[])), SRC, "exec"), ns)
        cfg = {"voice_pack": "ari", "voice_pack_v": 5, "spell_voice_pack": "tts", "spell_volume": 40}
        self.assertTrue(ns["migrate_voice_pack"](cfg))
        self.assertNotIn("spell_voice_pack", cfg)
        self.assertNotIn("spell_volume", cfg)
        self.assertEqual(cfg["voice_pack"], "ari")
        self.assertFalse(ns["migrate_voice_pack"](cfg), "한 번 지우면 다음 실행은 아무것도 바꾸지 않는다")

    def test_hee_choice_survives_first_migration(self):
        ns = {"print": lambda *a, **k: None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[self._fn()], type_ignores=[])), SRC, "exec"), ns)
        cfg = {}
        ns["migrate_voice_pack"](cfg)
        cfg["voice_pack"] = "hee"
        self.assertFalse(ns["migrate_voice_pack"](cfg))
        self.assertEqual(cfg["voice_pack"], "hee")


    def test_v5_removed_voice_options_follow_pack(self):
        """2026-12-16 — 브리핑 뉴럴 TTS 칸을 없앴다 → 남은 값을 보이스 팩(ingame_brief_ari=True)으로 1회."""
        ns = {"print": lambda *a, **k: None}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[self._fn()], type_ignores=[])), SRC, "exec"), ns)
        cfg = {"voice_pack": "winter", "voice_pack_v": 4, "spell_voice_pack": "pickle", "ingame_brief_ari": False}
        self.assertTrue(ns["migrate_voice_pack"](cfg))
        self.assertEqual((cfg.get("spell_voice_pack"), cfg["ingame_brief_ari"], cfg["voice_pack"], cfg["voice_pack_v"]),
                         (None, True, "winter", 5))
        self.assertFalse(ns["migrate_voice_pack"](cfg))


class HeartbeatTest(unittest.TestCase):
    def _run_once(self, sheet):
        """하트비트 몸통 1회 — sleep 을 예외로 끊어 while 을 한 바퀴만 돌린다."""
        ns = make_ns(sheet=sheet)
        calls = []
        def _sleep(sec):
            calls.append(sec)
            if len(calls) >= 2:            # 첫 sleep(90)은 통과, 주기 sleep(3600)에서 끊는다
                raise StopIteration
        ns["time"] = types.SimpleNamespace(strftime=lambda fmt: "2026-12-04 18:00", sleep=_sleep,
                                           time=lambda: CLOCK[0])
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
        self.assertEqual(ws.updates[-1][1], [["84.09", "2026-12-04 18:00", "기본", "0"]])

    def test_heartbeat_forces_past_cooldown(self):
        """하트비트는 60분 주기라 쿨다운과 무관하게 '지금' 상태를 한 번 더 남긴다."""
        sheet = FakeSheet()
        sheet.sheets["VERSIONS"] = FakeWs([["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"],
                                           ["우리팀장#KR1", "84.08", "", "", ""]])
        ns = make_ns(sheet=sheet)
        ns["_push_versions_row"]()          # 방금 재생으로 이미 한 번 씀
        self._run_once(sheet)
        self.assertEqual(len(sheet.sheets["VERSIONS"].updates), 2)


class AsyncPushTest(unittest.TestCase):
    """🎙 [v84.09] 시트 갱신은 백그라운드 1스레드 — 겹쳐 부르면 하나로 합친다."""

    def _ns(self):
        ns = make_ns()
        calls = []
        def _row(force=False):
            calls.append(bool(force))
            _real_time.sleep(0.05)
            return True
        ns["_push_versions_row"] = _row
        body = ast.parse(ast.unparse(_DEFS["_push_versions_async"])).body[0]
        exec(compile(ast.fix_missing_locations(ast.Module(body=[body], type_ignores=[])), SRC, "exec"), ns)
        return ns, calls

    def test_runs_in_background_and_coalesces(self):
        ns, calls = self._ns()
        ns["_push_versions_async"]()
        ns["_push_versions_async"]()
        ns["_push_versions_async"](force=True)
        deadline = _real_time.time() + 2.0
        while ns["_VERSIONS_PUSH_STATE"]["busy"] and _real_time.time() < deadline:
            _real_time.sleep(0.02)
        self.assertEqual(len(calls), 2, "도는 동안 들어온 요청은 한 번으로 합쳐진다")
        self.assertIn(True, calls, "force 요청은 유지된다")
        self.assertFalse(ns["_VERSIONS_PUSH_STATE"]["busy"], "끝나면 busy 가 풀린다")

    def test_no_pending_no_thread(self):
        ns, calls = self._ns()
        ns["_push_versions_async"]()
        deadline = _real_time.time() + 2.0
        while ns["_VERSIONS_PUSH_STATE"]["busy"] and _real_time.time() < deadline:
            _real_time.sleep(0.02)
        self.assertEqual(calls, [False])

    def test_retries_once_after_cooldown(self):
        """쿨다운에 막힌 재생 갱신은 쿨다운이 끝나면 한 번 더 시도한다(판의 마지막 재생도 1분 안에 반영)."""
        ns, _ = self._ns()
        ns["VERSIONS_PUSH_EVERY"] = 0.1
        ns["_VERSIONS_PUSH_LAST"] = [_real_time.time()]
        seen = []
        def _row(force=False):
            seen.append(bool(force))
            return len(seen) > 1          # 첫 시도는 쿨다운에 막힌 것처럼 False
        ns["_push_versions_row"] = _row
        ns["_push_versions_async"]()
        deadline = _real_time.time() + 3.0
        while ns["_VERSIONS_PUSH_STATE"]["busy"] and _real_time.time() < deadline:
            _real_time.sleep(0.02)
        self.assertEqual(seen, [False, False], "쿨다운이 지난 뒤 한 번 더 시도하고 끝난다")


if __name__ == "__main__":
    unittest.main(verbosity=2)
