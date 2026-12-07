# -*- coding: utf-8 -*-
"""🚦 [v83.96] 분석기 렉(메인 스레드 프리징·매초 위젯 재생성) 회귀 테스트.

사장님 제보: "분석기 렉이 너무심해 왜이래 대체"

원인 2개를 코드로 못 박고, 다시 들어오면 여기서 잡는다.

 ① 초상화 내려받기가 **Tk 메인 스레드**에서 돌았다
    → update_gui(1초 틱)가 슬롯마다·밴 추천마다 load_champion_image() 를 최대 100번 부르고,
      캐시에 없는 챔피언마다 requests.get(timeout=3) 을 기다렸다(장당 0.2~3초, 실패하면 매 초 재시도).
    지금: 백그라운드 1스레드가 챔피언당 1회(크기 무관)만 받고, GUI 스레드는 캐시된 bytes 로
      PhotoImage 만 만든다. 캐시에 없으면 즉시 None 을 돌려주고 다음 틱에 그린다.
 ② 슬롯의 모스트/고승률픽 줄(초상화 5장씩 × 2줄 × 10칸)과 밴 추천 아이콘을
    **매 초 destroy() → 새 Label → pack()** 으로 다시 만들었다
    → 매 초 100여 개 위젯 생성/파괴 + 전체 레이아웃 재계산. 게임 중 입력이 끊기는 직접 원인.
    지금: (초상화 이름들 + 그 초상화가 캐시에 있는지) 서명이 바뀔 때만 다시 그린다.

  python3 tests/analyzer_lag_test.py        (창·네트워크 없이 실행)
"""
import ast
import os
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from _analyzer_headless import load_analyzer  # noqa: E402

S = load_analyzer()
SRC_PATH = os.path.join(ROOT, "desktop", "squad_analyzer.py")
SRC = open(SRC_PATH, encoding="utf-8").read()
TREE = ast.parse(SRC)

# 실제로 쓰이는 1×1 PNG(초상화 대역 — Pillow 가 열 수 있는 진짜 PNG 여야 한다)
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d494844520000000200000002080600000072b60d240000001449444154789c"
    "63fccfc0f09f8181818189010a001f1702024f94cebe0000000049454e44ae426082"
)


def _func(name):
    """모듈 최상위 함수 소스(AST) — 중첩 함수도 찾는다."""
    for node in ast.walk(TREE):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError(f"{name} not found")


def _node_src(node):
    return "\n".join(SRC.splitlines()[node.lineno - 1: node.end_lineno])


class _Resp:
    def __init__(self, code=200, content=PNG_BYTES):
        self.status_code = code
        self.content = content


class _SlowRequests:
    """requests 대역 — get 한 번에 delay 초가 걸린다(느린 네트워크 재현)."""

    calls = 0
    delay = 0.5
    url_list = []

    @classmethod
    def get(cls, url, *a, **k):
        cls.calls += 1
        cls.url_list.append(url)
        time.sleep(cls.delay)
        return _Resp()


def _legacy_load_champion_image(champ_kor_name, size=32):
    """⛔ 수정 전 load_champion_image 를 그대로 복제한 것 — '전' 수치를 같은 조건에서 재기 위한 대조군."""
    if not champ_kor_name:
        return None
    eng = S.get_champ_eng_name(champ_kor_name)
    if not eng:
        return None
    urls = [u for u in S._champ_img_urls(champ_kor_name, eng)] or ["https://example.invalid/x.png"]
    for url in urls:
        res = _SlowRequests.get(url, timeout=3)
        if res.status_code == 200:
            return res.content
    return None


class T_ChampionImage(unittest.TestCase):
    """① 초상화 로딩이 메인 스레드를 막지 않는가."""

    def setUp(self):
        self._old_req = S.requests
        self._old_tk_photo = S.ImageTk.PhotoImage
        S.requests = _SlowRequests
        _SlowRequests.calls = 0
        _SlowRequests.url_list = []
        S.CHAMP_KOR_TO_ENG["렉테스트"] = "LagTest"
        S._CHAMP_ENG_MEMO.pop("렉테스트", None)
        with S._CHAMP_IMG_LOCK:
            S._CHAMP_IMG_BYTES.pop("LagTest", None)
            S._CHAMP_IMG_PENDING.discard("LagTest")
            S._CHAMP_IMG_FAIL.pop("LagTest", None)
        S.champion_image_cache.clear()
        if S._ICON_DISK:   # 🖼 PC 저장본은 시험마다 빈 폴더로(앞 시험이 저장한 그림이 '받기'를 건너뛰게 하지 않게)
            import tempfile
            S._ICON_DISK.configure(tempfile.mkdtemp(prefix="icon_lag_"))

    def tearDown(self):
        S.requests = self._old_req
        S.ImageTk.PhotoImage = self._old_tk_photo
        S.CHAMP_KOR_TO_ENG.pop("렉테스트", None)

    def test_load_never_waits_on_network(self):
        t0 = time.perf_counter()
        got = S.load_champion_image("렉테스트")
        dt = time.perf_counter() - t0
        self.assertIsNone(got, "아직 안 받았으면 None(다음 틱에 그린다)")
        self.assertLess(dt, 0.05, f"메인 스레드가 {dt * 1000:.0f}ms 멈췄다 — 네트워크를 기다리면 안 된다")

    def test_background_fetch_then_cached_photoimage(self):
        made = []

        class _Ph:
            def __init__(self, *a, **k):
                made.append(1)

        S.ImageTk.PhotoImage = _Ph
        self.assertIsNone(S.load_champion_image("렉테스트"))
        deadline = time.time() + 5
        while time.time() < deadline:
            with S._CHAMP_IMG_LOCK:
                if "LagTest" in S._CHAMP_IMG_BYTES:
                    break
            time.sleep(0.02)
        with S._CHAMP_IMG_LOCK:
            self.assertIn("LagTest", S._CHAMP_IMG_BYTES, "백그라운드가 bytes 를 받아 두지 못했다")
        self.assertEqual(_SlowRequests.calls, 1, "챔피언 한 명은 한 번만 받는다(크기 무관)")

        # 첫 호출은 Pillow 코덱 초기화 비용이 한 번 붙는다(프로세스당 1회) — 두 번째 챔피언으로 steady state 를 잰다.
        t0 = time.perf_counter()
        self.assertIsNotNone(S.load_champion_image("렉테스트"))
        first_dt = time.perf_counter() - t0
        S.CHAMP_KOR_TO_ENG["렉테스트2"] = "LagTest2"
        self.assertIsNone(S.load_champion_image("렉테스트2"))
        deadline = time.time() + 5
        while time.time() < deadline:
            with S._CHAMP_IMG_LOCK:
                if "LagTest2" in S._CHAMP_IMG_BYTES:
                    break
            time.sleep(0.02)
        t0 = time.perf_counter()
        img = S.load_champion_image("렉테스트2")
        dt = time.perf_counter() - t0
        S.CHAMP_KOR_TO_ENG.pop("렉테스트2", None)
        self.assertIsNotNone(img)
        self.assertLess(dt, 0.03, f"캐시된 다음 틱도 {dt * 1000:.0f}ms — 네트워크를 타면 안 된다")
        print(f"\n  [초상화] 캐시 hit 1장 그리기 {dt * 1000:.1f}ms (첫 1장은 Pillow 초기화 포함 {first_dt * 1000:.0f}ms)")
        self.assertEqual(len(made), 2)
        # 같은 요청을 다시 해도 네트워크를 다시 타지 않는다(초당 재요청 금지)
        n_before = _SlowRequests.calls
        for _ in range(5):
            S.load_champion_image("렉테스트")
        self.assertEqual(_SlowRequests.calls, n_before)

    def test_before_after_main_thread_block(self):
        """전/후 수치 — 같은 느린 스텁(0.5초/URL)에서 메인 스레드가 멈춘 시간."""
        S.ImageTk.PhotoImage = lambda *a, **k: object()
        t0 = time.perf_counter()
        _legacy_load_champion_image("렉테스트")
        before = time.perf_counter() - t0
        with S._CHAMP_IMG_LOCK:
            S._CHAMP_IMG_BYTES.pop("LagTest", None)
            S._CHAMP_IMG_PENDING.discard("LagTest")
        S.champion_image_cache.clear()
        S._CHAMP_IMG_FAIL.pop("LagTest", None)
        t0 = time.perf_counter()
        S.load_champion_image("렉테스트")
        after = time.perf_counter() - t0
        print(f"\n  [초상화] 수정 전 메인스레드 정지 {before * 1000:.0f}ms → 수정 후 {after * 1000:.1f}ms")
        self.assertGreater(before, 0.4)
        self.assertLess(after, 0.05)

    def test_failed_champion_is_not_retried_every_tick(self):
        class _Dead(_SlowRequests):
            @classmethod
            def get(cls, url, *a, **k):
                cls.calls += 1
                time.sleep(0.01)
                return _Resp(404, b"")

        S.requests = _Dead
        _Dead.calls = 0
        S.load_champion_image("렉테스트")
        deadline = time.time() + 5
        while time.time() < deadline and "LagTest" not in S._CHAMP_IMG_FAIL:
            time.sleep(0.02)
        self.assertIn("LagTest", S._CHAMP_IMG_FAIL, "실패는 기억해 둬야 매 초 다시 두드리지 않는다")
        n = _Dead.calls
        for _ in range(5):        # 5초 틱 흉내
            self.assertIsNone(S.load_champion_image("렉테스트"))
        self.assertEqual(_Dead.calls, n, "실패한 챔피언을 매 틱 다시 받으러 가면 안 된다")


class _FakeWidget:
    created = []

    def __init__(self, parent=None, *a, **k):
        self.children = []
        self.packed = []
        self._parent = parent
        if parent is not None and hasattr(parent, "children"):
            parent.children.append(self)
        _FakeWidget.created.append(k.get("text") or ("img" if "image" in k else ""))

    def pack(self, **k):
        self.packed.append(k)

    def grid(self, **k):
        self.packed.append(k)

    def destroy(self):
        self.children = []
        p = getattr(self, "_parent", None)
        if p is not None and hasattr(p, "children") and self in p.children:
            p.children.remove(self)

    def winfo_children(self):
        return list(self.children)

    def config(self, **k):
        pass

    def configure(self, **k):
        pass


class _FakeTk:
    Label = _FakeWidget


class T_RowDirtyCheck(unittest.TestCase):
    """② 내용이 그대로면 슬롯 줄 위젯을 다시 만들지 않는가."""

    def setUp(self):
        self._old_tk = S.tk
        self._old_img = S.load_champion_image
        self._old_ready = S._champ_img_ready
        S.tk = _FakeTk
        S.load_champion_image = lambda name, size=32: ("img", name, size)
        S._champ_img_ready = lambda name, size=32: True
        _FakeWidget.created = []

    def tearDown(self):
        S.tk = self._old_tk
        S.load_champion_image = self._old_img
        S._champ_img_ready = self._old_ready

    def test_same_roster_left_untouched(self):
        parent = _FakeWidget()
        head = _FakeWidget(parent)
        _FakeWidget.created = []
        champs = [{"name": "가렌"}, {"name": "럭스"}, {"name": "애니"}]
        S._render_champ_row(parent, head, champs, "#123456")
        first = len(_FakeWidget.created)
        self.assertEqual(first, 3, "처음엔 초상화 3장을 만든다")
        for _ in range(10):       # 10초 틱 — 로스터 그대로
            S._render_champ_row(parent, head, champs, "#123456")
        self.assertEqual(len(_FakeWidget.created), first, "내용이 같으면 위젯을 새로 만들지 않는다")

    def test_changed_roster_redraws(self):
        parent = _FakeWidget()
        head = _FakeWidget(parent)
        _FakeWidget.created = []
        S._render_champ_row(parent, head, [{"name": "가렌"}], "#123456")
        n1 = len(_FakeWidget.created)
        S._render_champ_row(parent, head, [{"name": "가렌"}, {"name": "럭스"}], "#123456")
        self.assertGreater(len(_FakeWidget.created), n1, "목록이 바뀌면 다시 그린다")

    def test_empty_slot_clears_once(self):
        parent = _FakeWidget()
        head = _FakeWidget(parent)
        _FakeWidget.created = []
        S._render_champ_row(parent, head, [{"name": "가렌"}], "#123456")
        S._render_champ_row(parent, head, [], "#123456")
        self.assertEqual([w for w in parent.children if w is not head], [], "빈 칸이면 자식을 지운다")
        n = len(_FakeWidget.created)
        S._render_champ_row(parent, head, [], "#123456")
        self.assertEqual(len(_FakeWidget.created), n, "빈 칸을 매 초 다시 지우지 않는다")

    def test_ban_advice_same_list_left_untouched(self):
        frame = _FakeWidget()
        _FakeWidget.created = []
        adv = ["아리", "가렌", "럭스"]
        S._render_ban_advice(frame, adv, "#b00", "#fff")
        first = len(_FakeWidget.created)
        self.assertEqual(first, 3)
        for _ in range(10):
            S._render_ban_advice(frame, adv, "#b00", "#fff")
        self.assertEqual(len(_FakeWidget.created), first, "밴 추천이 그대로면 위젯을 다시 만들지 않는다")

    def test_before_after_widget_churn_per_tick(self):
        """전/후 실측 — 10칸 × 2줄 × 5장을 1초 틱 10번 동안 다시 만든 위젯 수."""
        champs = [{"name": f"챔프{i}"} for i in range(5)]

        def _legacy_tick(parent, head):
            """⛔ 수정 전 update_gui 의 그 부분(자식 destroy → Label 5개 재생성) 복제 — 대조군."""
            for w in parent.winfo_children():
                if w is not head:
                    w.destroy()
            for _c in champs:
                _FakeWidget(parent, image="img")

        # 10칸 × 모스트/고승률픽 2줄 = 20줄(줄마다 자기 프레임), 10초 틱
        frames = []
        for _ in range(20):
            _p = _FakeWidget()
            frames.append((_p, _FakeWidget(_p)))
        _FakeWidget.created = []
        for _ in range(10):
            for _p, _h in frames:
                _legacy_tick(_p, _h)
        before = len(_FakeWidget.created)

        frames = []
        for _ in range(20):
            _p = _FakeWidget()
            frames.append((_p, _FakeWidget(_p)))
        _FakeWidget.created = []
        for _ in range(10):
            for _p, _h in frames:
                S._render_champ_row(_p, _h, champs, "#123456")
        after = len(_FakeWidget.created)

        print(f"\n  [슬롯 줄] 10초간 위젯 생성 {before}개 → {after}개 "
              f"(매 초 {before // 10}개씩 → 첫 틱 {after}개, 이후 0개)")
        self.assertEqual(before, 1000, "수정 전: 매 초 100개(10칸×2줄×5장)")
        self.assertEqual(after, 100, "수정 후: 첫 틱에만 100개, 그 뒤 0개")

    def test_synergy_text_not_rewritten(self):
        class _Box:
            writes = 0
            _ro_text = None

            def configure(self, **k):
                pass

            def delete(self, *a):
                _Box.writes += 1

            def insert(self, *a):
                pass

        box = _Box()
        self.assertTrue(S._set_ro_text(box, "탑+정글 시너지"))
        n = _Box.writes
        for _ in range(10):
            self.assertFalse(S._set_ro_text(box, "탑+정글 시너지"))
        self.assertEqual(_Box.writes, n, "같은 글이면 Text 를 다시 쓰지 않는다")
        self.assertTrue(S._set_ro_text(box, "다른 글"))


class T_UpdateGuiSource(unittest.TestCase):
    """update_gui 본문이 '매 초 다시 그리기 + 네트워크'로 되돌아가지 않았는가(AST)."""

    @classmethod
    def setUpClass(cls):
        cls.upd = _func("update_gui")
        cls.src = _node_src(cls.upd)

    def test_no_network_in_tick(self):
        for bad in ("requests.get(", "requests.post(", "urlopen(", "gspread"):
            self.assertNotIn(bad, self.src, f"update_gui(메인 스레드) 안에서 {bad} 를 부르면 안 된다")

    def test_rows_go_through_dirty_checked_helper(self):
        self.assertEqual(self.src.count("_render_champ_row("), 8,
                         "슬롯 10칸 × 모스트/고승률픽 2줄 + 빈 칸 2줄 경로가 헬퍼를 거쳐야 한다")
        self.assertEqual(self.src.count("_render_ban_advice("), 2)
        self.assertNotIn('load_champion_image(champ_info["name"])', self.src)

    def test_no_children_destroy_loop_in_tick(self):
        """슬롯 줄/밴 추천은 헬퍼가 서명으로 판단한다 — 틱에서 무조건 destroy 하지 않는다."""
        self.assertNotIn("blue_ban_frame.winfo_children(): widget.destroy()", self.src)
        self.assertNotIn("red_ban_frame.winfo_children(): widget.destroy()", self.src)
        self.assertNotIn("blue_slots[i][7].winfo_children()", self.src)
        self.assertNotIn("red_slots[i][9].winfo_children()", self.src)

    def test_synergy_boxes_use_dirty_check(self):
        self.assertEqual(self.src.count("_set_ro_text("), 3)


class T_BackgroundLoops(unittest.TestCase):
    """다른 주기 작업이 프로세스를 새로 띄우거나 매 틱 창 Z순서를 건드리지 않는가."""

    def test_stealth_monitor_does_not_spawn_tasklist(self):
        ui = _node_src(_func("create_graphic_ui"))
        self.assertNotIn("tasklist", ui, "3초마다 tasklist 프로세스를 띄우면 저사양 PC 가 계속 바쁘다")
        self.assertIn("_process_running(", ui)
        self.assertIn("_process_running", S.__dict__)

    def test_spell_overlay_topmost_only_on_change(self):
        src = _node_src(_func("_spell_overlay_tick"))
        self.assertIn('U.get("vis")', src, "매 틱 deiconify/topmost 를 다시 걸면 안 된다")
        self.assertNotIn('try: w.deiconify(); w.attributes("-topmost", True)', src)

    def test_champ_eng_name_is_memoized(self):
        class _NoIter(dict):
            def items(self):
                raise AssertionError("메모가 있으면 전역 맵을 다시 훑지 않는다")

        S.CHAMP_KOR_TO_ENG["메모테스트"] = "MemoTest"
        S._CHAMP_ENG_MEMO.pop("메모테스트", None)
        self.assertEqual(S.get_champ_eng_name("메모테스트"), "MemoTest")
        S._CHAMP_ENG_MEMO["메모테스트"] = "MemoTest"
        old = S.global_champ_map
        S.global_champ_map = _NoIter()
        try:
            self.assertEqual(S.get_champ_eng_name("메모테스트"), "MemoTest")
        finally:
            S.global_champ_map = old
            S.CHAMP_KOR_TO_ENG.pop("메모테스트", None)
            S._CHAMP_ENG_MEMO.pop("메모테스트", None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
