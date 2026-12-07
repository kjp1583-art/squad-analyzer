# -*- coding: utf-8 -*-
"""🖼 초상화·챔프 목록 PC 저장 시험 (2026-12-07 사장님 「켤 때마다 초상화를 받는 것 같은데 미리 저장해 두면 안 돼?」)

확인:
  1) 저장 모듈 — 저장/읽기 · 깨진 데이터 거부 · 30일 지난 건 새로 받되 실패하면 옛 파일 · 원자적 저장
  2) 분석기 — '다시 켠 것'(메모리 캐시 비움)처럼 해도 인터넷을 안 탄다 · 세 경로(일반·밴픽·스펠)가 저장본 하나를 같이 쓴다
  3) 챔프 목록 — 같은 버전이면 champion.json 을 다시 안 받는다 · 새 버전이면 받아 저장하고 맵을 채운다

    python3 tests/champ_icon_cache_test.py
"""
import os
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DESKTOP = os.path.join(os.path.dirname(HERE), "desktop")
sys.path.insert(0, HERE)
sys.path.insert(0, DESKTOP)
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="appdata_")   # 분석기 CONFIG_DIR 을 임시 폴더로

import champ_icon_cache as C  # noqa: E402
from _analyzer_headless import load_analyzer  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
PNG2 = b"\x89PNG\r\n\x1a\n" + b"\x01" * 100


class T_Module(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="icons_")
        C.configure(self.d)

    def test_put_get(self):
        self.assertIsNone(C.get("Ahri"))
        self.assertTrue(C.put("Ahri", PNG))
        self.assertEqual(C.get("Ahri"), PNG)
        self.assertTrue(os.path.exists(os.path.join(self.d, "champ_icons", "Ahri.png")))
        self.assertFalse([f for f in os.listdir(os.path.join(self.d, "champ_icons")) if f.endswith(".tmp")], "임시 파일이 남으면 안 된다")

    def test_reject_garbage(self):
        self.assertFalse(C.put("Ahri", b"<html>error</html>" * 10), "HTML 오류 페이지를 그림으로 저장하면 안 된다")
        self.assertFalse(C.put("Ahri", b""))
        self.assertIsNone(C.get("Ahri"))

    def test_key_sanitized(self):
        self.assertTrue(C.put("../../evil", PNG))
        self.assertTrue(os.path.exists(os.path.join(self.d, "champ_icons", "evil.png")), "경로 문자는 지운다")
        self.assertFalse(C.put("", PNG))

    def test_fetch_disk_first(self):
        calls = []
        self.assertEqual(C.fetch("Zed", lambda: calls.append(1) or PNG), PNG)
        self.assertEqual(C.fetch("Zed", lambda: calls.append(1) or PNG2), PNG, "두 번째부턴 저장본")
        self.assertEqual(len(calls), 1)

    def test_stale_refresh_and_fallback(self):
        C.put("Zed", PNG)
        p = os.path.join(self.d, "champ_icons", "Zed.png")
        old = time.time() - C.ICON_MAX_AGE - 60
        os.utime(p, (old, old))
        self.assertIsNone(C.get("Zed"))
        self.assertEqual(C.fetch("Zed", lambda: None), PNG, "새로 받기 실패 → 옛 파일이라도")
        self.assertEqual(C.fetch("Zed", lambda: PNG2), PNG2, "새로 받으면 교체")
        self.assertEqual(C.get("Zed"), PNG2)

    def test_downloader_exception(self):
        def boom(): raise RuntimeError("net")
        self.assertIsNone(C.fetch("Lux", boom))

    def test_disabled(self):
        C.configure("")
        self.assertIsNone(C.get("Ahri"))
        self.assertFalse(C.put("Ahri", PNG))
        self.assertEqual(C.fetch("Ahri", lambda: PNG), PNG, "캐시가 꺼져도 받기는 된다")

    def test_meta(self):
        self.assertEqual(C.load_champ_meta(), (None, None))
        data = {"Ahri": {"name": "아리", "key": "103"}}
        self.assertTrue(C.save_champ_meta("15.1.1", data))
        self.assertEqual(C.load_champ_meta(), ("15.1.1", data))
        with open(os.path.join(self.d, "ddragon_champs.json"), "w") as f: f.write("{broken")
        self.assertEqual(C.load_champ_meta(), (None, None), "깨진 파일이면 처음 켤 때처럼")


class _Resp:
    def __init__(self, code=200, content=PNG, js=None):
        self.status_code, self.content, self._js = code, content, js

    def json(self):
        return self._js


class _Net:
    calls = []
    versions = ["99.1.1"]
    champs = {"Ahri": {"name": "아리", "key": "103"}, "TestNew": {"name": "새챔프", "key": "9999"},
              "Jade_Ahri": {"name": "아리", "key": "60103"}}

    @classmethod
    def get(cls, url, *a, **k):
        cls.calls.append(url)
        if url.endswith("versions.json"): return _Resp(js=cls.versions)
        if url.endswith("champion.json"): return _Resp(js={"data": cls.champs})
        return _Resp()


class T_Analyzer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = load_analyzer()

    def setUp(self):
        S = self.S
        self.assertIsNotNone(S._ICON_DISK, "분석기가 저장 모듈을 불러와야 한다")
        S._ICON_DISK.configure(tempfile.mkdtemp(prefix="icons_a_"))
        self._req = S.requests
        S.requests = _Net
        _Net.calls = []
        S.CHAMP_KOR_TO_ENG["시험챔"] = "TestChamp"
        S.global_champ_map[99901] = {"kor": "시험챔", "eng": "TestChamp"}
        with S._CHAMP_IMG_LOCK:
            S._CHAMP_IMG_BYTES.pop("TestChamp", None); S._CHAMP_IMG_FAIL.pop("TestChamp", None); S._CHAMP_IMG_PENDING.discard("TestChamp")
        S._SPELL_IMG_RAW.pop("시험챔", None)
        S.champion_image_cache.clear()
        self._lcu = S.get_lcu_credentials
        S.get_lcu_credentials = lambda: (None, None)   # 롤 클라이언트 없음

    def tearDown(self):
        S = self.S
        S.requests = self._req
        S.get_lcu_credentials = self._lcu
        S.CHAMP_KOR_TO_ENG.pop("시험챔", None); S.global_champ_map.pop(99901, None)

    def _wait_bytes(self, eng):
        S = self.S
        t = time.time() + 5
        while time.time() < t:
            with S._CHAMP_IMG_LOCK:
                if eng in S._CHAMP_IMG_BYTES or eng in S._CHAMP_IMG_FAIL: return
            time.sleep(0.02)

    def test_relaunch_no_network(self):
        S = self.S
        S._champ_img_request("시험챔", "TestChamp"); self._wait_bytes("TestChamp")
        self.assertEqual(len(_Net.calls), 1, "첫 실행은 한 번 받는다")
        # ── 분석기를 끄고 다시 켠 것처럼: 메모리 캐시를 비운다
        with S._CHAMP_IMG_LOCK: S._CHAMP_IMG_BYTES.clear(); S._CHAMP_IMG_FAIL.clear()
        S._champ_img_request("시험챔", "TestChamp"); self._wait_bytes("TestChamp")
        with S._CHAMP_IMG_LOCK: self.assertEqual(S._CHAMP_IMG_BYTES.get("TestChamp"), PNG)
        self.assertEqual(len(_Net.calls), 1, "다시 켜도 인터넷을 안 탄다")

    def test_three_paths_share_disk(self):
        S = self.S
        S._champ_img_request("시험챔", "TestChamp"); self._wait_bytes("TestChamp")
        n = len(_Net.calls)
        self.assertEqual(S._draft_fetch_icon("시험챔"), PNG, "밴픽 카드도 저장본을 쓴다")
        S._spell_prefetch_img("시험챔")
        self.assertEqual(S._SPELL_IMG_RAW.get("시험챔"), PNG, "스펠 타이머도 저장본을 쓴다")
        self.assertEqual(len(_Net.calls), n, "같은 챔프를 다시 받지 않는다")

    def test_draft_path_saves(self):
        S = self.S
        self.assertEqual(S._draft_fetch_icon("시험챔"), PNG)
        self.assertEqual(S._ICON_DISK.get("TestChamp"), PNG, "밴픽에서 받은 것도 저장")

    def test_failure_not_saved(self):
        S = self.S

        class _Bad(_Net):
            @classmethod
            def get(cls, url, *a, **k):
                cls.calls.append(url); return _Resp(code=404, content=b"")
        S.requests = _Bad
        self.assertIsNone(S._draft_fetch_icon("시험챔"))
        self.assertIsNone(S._ICON_DISK.get("TestChamp", allow_stale=True))

    def test_ddragon_refresh(self):
        S = self.S
        old_ver = S.DDRAGON_VERSION
        try:
            S._ddragon_refresh("99.1.1")
            self.assertEqual([u for u in _Net.calls if u.endswith("champion.json")], [], "같은 버전이면 목록을 다시 안 받는다")
            S._ddragon_refresh("98.1.1")
            self.assertEqual(S.DDRAGON_VERSION, "99.1.1")
            self.assertEqual(S.PATCH_VERSION_SHORT, "99.1")
            self.assertEqual(S.CHAMP_KOR_TO_ENG.get("새챔프"), "TestNew", "새 챔프가 맵에 들어온다")
            self.assertEqual(S.CHAMP_KOR_TO_ENG.get("아리"), "Ahri", "롤 클래식(Jade_) 항목이 덮어쓰지 않는다")
            ver, data = S._ICON_DISK.load_champ_meta()
            self.assertEqual(ver, "99.1.1"); self.assertIn("TestNew", data)
        finally:
            S._apply_ddragon_version(old_ver)
            S.CHAMP_KOR_TO_ENG.pop("새챔프", None); S.global_champ_map.pop(9999, None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
