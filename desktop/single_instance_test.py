"""분석기가 '백그라운드에만 남고 창이 안 뜨는' 문제(2026-12-16 사장님 제보) 재발 방지 시험.

   - 두 번째 실행이 더 이상 아무 말 없이 꺼지지 않는지(예전 sys.exit(0) 블록이 사라졌는지)
   - 판단 함수 _si_plan 이 경우마다 맞게 고르는지(부팅 중복·응답함·개발실행·보이는 창·막 켜지는 중·숨김/멈춤 정리)
   - 화면 스레드가 '창 띄워' 신호를 받아 창을 앞으로 띄우는 폴링이 mainloop 전에 걸려 있는지
   - 정리 대상이 분석기 exe 이름으로 도는 프로세스로만 한정되는지(같은 제목 브라우저 탭 보호)
   - 시작 실패·화면 종료 때 프로세스를 확실히 끝내는지

   python3 desktop/single_instance_test.py
"""
import ast
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_PATH = os.path.join(HERE, "squad_analyzer.py")
with open(SRC_PATH, encoding="utf-8") as _f:
    SRC = _f.read()
TREE = ast.parse(SRC)


def _func(name):
    for n in TREE.body:
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(f"{name} 없음")


def _main_block():
    for n in TREE.body:
        if isinstance(n, ast.If) and "__main__" in ast.get_source_segment(SRC, n.test):
            return n
    raise AssertionError("__main__ 블록 없음")


def _load_plan():
    want = {"SI_YOUNG_S", "_si_plan"}
    body = [n for n in TREE.body if (isinstance(n, ast.FunctionDef) and n.name in want) or
            (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in want for t in n.targets))]
    ns = {}
    exec(compile(ast.Module(body=body, type_ignores=[]), SRC_PATH, "exec"), ns)
    return ns["_si_plan"]


class SingleInstanceTest(unittest.TestCase):
    def setUp(self):
        self.plan = _load_plan()

    def test_boot_duplicate_stays_silent(self):
        self.assertEqual(self.plan(False, True, True, [{"pid": 5, "age": 999, "win": "hung"}]), ("exit", "boot-dup"))

    def test_acked_exits(self):
        self.assertEqual(self.plan(True, True, False, []), ("exit", "acked"))

    def test_dev_run_never_kills(self):
        self.assertEqual(self.plan(False, False, False, [{"pid": 5, "age": 999, "win": "hung"}]), ("exit", "dev"))

    def test_no_holder_exits(self):
        self.assertEqual(self.plan(False, True, False, []), ("exit", "no-holder"))

    def test_visible_window_brought_front(self):
        o = [{"pid": 7, "age": 5, "win": "visible"}, {"pid": 8, "age": 999, "win": "hung"}]
        self.assertEqual(self.plan(False, True, False, o), ("front", 7))

    def test_young_instance_left_alone(self):
        self.assertEqual(self.plan(False, True, False, [{"pid": 9, "age": 20, "win": None}]), ("exit", "starting"))

    def test_hidden_old_instance_replaced(self):
        # 부팅 자동실행(--stealth)으로 숨은 옛 버전 — 신호를 못 알아들으니 정리하고 이어받는다
        self.assertEqual(self.plan(False, True, False, [{"pid": 3, "age": 3600, "win": "hidden"}]), ("kill", [3]))

    def test_hung_instance_replaced(self):
        o = [{"pid": 3, "age": 3600, "win": "hung"}, {"pid": 4, "age": None, "win": None}]
        self.assertEqual(self.plan(False, True, False, o), ("kill", [3, 4]))

    def test_main_no_longer_exits_silently(self):
        main_src = ast.get_source_segment(SRC, _main_block())
        self.assertNotIn("sys.exit(0)", main_src)
        self.assertIn("_single_instance_acquire()", main_src)
        # 잠금 확인은 백그라운드 작업(자동 업데이트 등)보다 먼저
        self.assertLess(main_src.index("_single_instance_acquire()"), main_src.index("auto_updater_engine"))
        self.assertLess(main_src.index("_start_file_log()"), main_src.index("_single_instance_acquire()"))

    def test_main_ends_process_after_ui(self):
        main_src = ast.get_source_segment(SRC, _main_block())
        tail = main_src[main_src.index("create_graphic_ui()"):]
        self.assertIn("os._exit(1)", tail)   # 화면 생성 실패
        self.assertIn("os._exit(0)", tail)   # 화면 종료 후 남은 프로세스 없게

    def test_show_poll_before_mainloop(self):
        fn_src = ast.get_source_segment(SRC, _func("create_graphic_ui"))
        self.assertIn("_si_take_show_request()", fn_src)
        self.assertIn("_show_root_front(root)", fn_src)
        self.assertLess(fn_src.index("root.after(200, _poll_show_request)"), fn_src.rindex("root.mainloop()"))

    def test_kill_candidates_are_analyzer_exe_only(self):
        fn_src = ast.get_source_segment(SRC, _func("_single_instance_acquire"))
        self.assertIn("pids = _si_pids_by_exe(", fn_src)
        self.assertIn("if w[1] in pids", fn_src)

    def test_mutex_name_unchanged(self):
        # 옛 버전과 같은 잠금 이름이어야 옛 버전이 떠 있을 때도 알아본다
        self.assertIn('SI_MUTEX_NAME = "Global\\\\SquadAnalyzer_SingleInstance"', SRC)


if __name__ == "__main__":
    unittest.main(verbosity=2)
