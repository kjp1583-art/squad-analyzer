# -*- coding: utf-8 -*-
"""🧪 테스트 빌드 자동 업데이트 차단 가드 시험 (update_guard).

무엇을 지키는가
---------------
1. 표식 파일(testbuild.txt / .testbuild / TEST_BUILD)이 **exe 옆 또는 `_internal` 안**에 있으면 자동 업데이트 OFF.
2. 표식이 없으면(정식 릴리스) **자동 업데이트 ON 그대로** — 이 기능이 정식 배포를 막으면 안 된다.
3. `--no-update` 인자와 `SQUAD_NO_UPDATE=1` 도 OFF.
4. squad_analyzer.py 가 그 판단을 **버전 확인·킬스위치(_OUTDATED)보다 먼저** 한다(무한 재시작 루프 차단).
5. CURRENT_VERSION 과 version.txt 가 같다(빌드가 스스로를 구버전으로 보지 않는다).
6. 빌드 spec 에 이 모듈이 번들된다.

    python3 desktop/update_guard_test.py
"""
import ast
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "squad_analyzer.py")
SPEC = os.path.join(HERE, "squad_analyzer.spec")
VERSION_TXT = os.path.join(HERE, "..", "version.txt")

sys.path.insert(0, HERE)
import update_guard as G   # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class DirsTest(unittest.TestCase):
    def test_frozen_dirs_include_exe_and_internal(self):
        root = os.path.join(tempfile.gettempdir(), "sqa_app")
        dirs = G.candidate_dirs(exe=os.path.join(root, "squad_analyzer.exe"),
                                bundle=os.path.join(root, "_internal"), frozen=True)
        self.assertEqual(dirs[0], os.path.abspath(root))
        self.assertIn(os.path.join(os.path.abspath(root), "_internal"), dirs)

    def test_frozen_bundle_duplicate_removed(self):
        root = os.path.join(tempfile.gettempdir(), "sqa_app")
        dirs = G.candidate_dirs(exe=os.path.join(root, "squad_analyzer.exe"),
                                bundle=os.path.join(root, "_internal"), frozen=True)
        self.assertEqual(len(dirs), len(set(dirs)))

    def test_source_dirs_when_not_frozen(self):
        root = os.path.join(tempfile.gettempdir(), "sqa_src", "desktop")
        dirs = G.candidate_dirs(script=os.path.join(root, "squad_analyzer.py"), frozen=False)
        self.assertEqual(dirs[0], os.path.abspath(root))
        self.assertIn(os.path.join(os.path.abspath(root), "_internal"), dirs)


class MarkerTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name
        self.inner = os.path.join(self.dir, "_internal")
        os.makedirs(self.inner, exist_ok=True)

    def tearDown(self):
        self._tmp.cleanup()

    def touch(self, base, name):
        p = os.path.join(base, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write("test build\n")
        return p

    def test_marker_next_to_exe(self):
        p = self.touch(self.dir, "testbuild.txt")
        self.assertEqual(G.marker_path([self.dir, self.inner]), p)
        self.assertIsNotNone(G.reason(argv=[], env={}, dirs=[self.dir, self.inner]))

    def test_marker_inside_internal(self):
        p = self.touch(self.inner, ".testbuild")
        self.assertEqual(G.marker_path([self.dir, self.inner]), p)

    def test_all_marker_names(self):
        for name in ("testbuild.txt", ".testbuild", "TEST_BUILD"):
            with self.subTest(name=name):
                d = tempfile.mkdtemp(dir=self.dir)
                self.touch(d, name)
                self.assertIsNotNone(G.marker_path([d]), name)

    def test_directory_named_like_marker_is_ignored(self):
        os.makedirs(os.path.join(self.dir, "testbuild.txt"), exist_ok=True)
        self.assertIsNone(G.marker_path([self.dir, self.inner]))

    def test_no_marker_means_update_stays_on(self):
        self.assertIsNone(G.marker_path([self.dir, self.inner]))
        self.assertIsNone(G.reason(argv=[], env={}, dirs=[self.dir, self.inner]))
        self.assertFalse(G.disabled(argv=[], env={}, dirs=[self.dir, self.inner]))


class FlagTest(unittest.TestCase):
    def test_no_update_argument(self):
        for arg in ("--no-update", "--NO-UPDATE", " --noupdate "):
            with self.subTest(arg=arg):
                r = G.reason(argv=[arg], env={}, dirs=[])
                self.assertIsNotNone(r, arg)
                self.assertIn("실행 인자", r)

    def test_other_arguments_do_not_disable(self):
        self.assertIsNone(G.reason(argv=["--stealth", "--web"], env={}, dirs=[]))

    def test_env_switch(self):
        self.assertIsNotNone(G.reason(argv=[], env={"SQUAD_NO_UPDATE": "1"}, dirs=[]))
        self.assertIsNotNone(G.reason(argv=[], env={"SQUAD_NO_UPDATE": "true"}, dirs=[]))
        self.assertIsNone(G.reason(argv=[], env={"SQUAD_NO_UPDATE": "0"}, dirs=[]))
        self.assertIsNone(G.reason(argv=[], env={}, dirs=[]))

    def test_disabled_is_boolean_of_reason(self):
        self.assertTrue(G.disabled(argv=["--no-update"], env={}, dirs=[]))
        self.assertFalse(G.disabled(argv=[], env={}, dirs=[]))


class RepoNotDisabledTest(unittest.TestCase):
    """정식 릴리스 zip 에는 표식이 없다 — 저장소에 표식이 커밋돼 있으면 전원 업데이트가 멈춘다."""

    def test_no_marker_committed_in_desktop(self):
        for name in G.MARKER_NAMES:
            self.assertFalse(os.path.exists(os.path.join(HERE, name)), name)
            self.assertFalse(os.path.exists(os.path.join(HERE, "_internal", name)), name)


class SourceContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = read(SRC)
        cls.tree = ast.parse(cls.src)

    def test_version_matches_version_txt(self):
        ver = read(VERSION_TXT).strip()
        m = __import__("re").search(r'(?m)^CURRENT_VERSION\s*=\s*"([^"]+)"', self.src)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), ver)

    def test_guard_module_imported(self):
        self.assertIn("import update_guard", self.src)
        self.assertIn("update_guard = None", self.src)   # 실패해도 앱은 뜬다

    def test_auto_update_once_checks_guard_before_version(self):
        body = self._fn("_auto_update_once")
        self.assertIn("_auto_update_off_reason()", body)
        self.assertLess(body.index("_auto_update_off_reason()"), body.index("VERSION_URL"),
                        "가드가 버전 확인보다 먼저여야 한다")
        self.assertLess(body.index("_auto_update_off_reason()"), body.index("_OUTDATED = True"),
                        "가드가 킬스위치보다 먼저여야 한다")

    def test_engine_checks_guard_before_loop(self):
        body = self._fn("auto_updater_engine")
        self.assertIn("_auto_update_off_reason()", body)
        self.assertLess(body.index("_auto_update_off_reason()"), body.index("while True"),
                        "가드가 10분 주기 감시 루프보다 먼저여야 한다")

    def test_kill_switch_only_set_inside_updater(self):
        """_OUTDATED 를 바꾸는 곳은 업데이터 함수 안뿐 — 다른 길로 킬스위치가 켜지면 안 된다.
           (맨 바깥 `_OUTDATED = False` 초기화는 예외)"""
        fn = next(n for n in self.tree.body
                  if isinstance(n, ast.FunctionDef) and n.name == "_auto_update_once")
        lo = fn.lineno
        hi = max([getattr(n, "lineno", lo) for n in ast.walk(fn)] + [lo])
        for fn_node in [n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef)]:
            for node in ast.walk(fn_node):
                if not isinstance(node, ast.Assign):
                    continue
                for t in node.targets:
                    if getattr(t, "id", "") == "_OUTDATED":
                        self.assertTrue(lo <= node.lineno <= hi,
                                        f"_OUTDATED 를 {node.lineno}행에서 바꿉니다")

    def test_spec_bundles_update_guard(self):
        self.assertIn("'update_guard'", read(SPEC))

    # ── helpers ────────────────────────────────────────────────────────
    def _fn(self, name):
        node = next((n for n in self.tree.body
                     if isinstance(n, ast.FunctionDef) and n.name == name), None)
        self.assertIsNotNone(node, name)
        return ast.get_source_segment(self.src, node) or ""


if __name__ == "__main__":
    unittest.main(verbosity=2)
