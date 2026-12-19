# -*- coding: utf-8 -*-
"""아리 프리셋 전용 랭크 100판 수집 단위 테스트 (v84.38.05b)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ahri_rank as A


class FakeResp:
    def __init__(self, status, payload):
        self.status_code = status
        self._payload = payload

    def json(self):
        return self._payload


class AhriRankTest(unittest.TestCase):
    def test_parse_participant(self):
        m = {"info": {"participants": [
            {"puuid": "p1", "championName": "Ahri", "win": True},
            {"puuid": "p2", "championName": "LeeSin", "win": False}]}}
        self.assertEqual(A.parse_participant(m, "p1"), ("Ahri", True))
        self.assertIsNone(A.parse_participant(m, "없는사람"))
        self.assertIsNone(A.parse_participant(None, "p1"))

    def test_merge_recent_dedupe_and_cap(self):
        existing = [["m1", "Ahri", 1], ["m2", "Ahri", 0]]
        out = A.merge_recent(existing, ["m3", "m1", "m2"], {"m3": ("Lux", True)}, limit=2)
        self.assertEqual(out, [["m3", "Lux", 1], ["m1", "Ahri", 1]])

    def test_aggregate(self):
        recent = [["m1", "Ahri", 1], ["m2", "Ahri", 0], ["m3", "Lux", 1]]
        agg = A.aggregate(recent)
        self.assertEqual(agg[0], {"name": "Ahri", "count": 2, "wins": 1, "wr": 50.0})
        self.assertEqual(agg[1]["name"], "Lux")

    def test_encode_decode_roundtrip(self):
        rows = [A.HEADER, A.encode_row("우거", "pu", "2026-12-18 17:00",
                                       [["m1", "Ahri", 1]])]
        dec = A.decode_rows(rows)
        self.assertEqual(dec["우거"]["recent"], [["m1", "Ahri", 1]])
        self.assertEqual(dec["우거"]["puuid"], "pu")

    def test_fetch_incremental_skips_known(self):
        calls = []

        def get(url):
            calls.append(url)
            if "queue=420" in url:
                return FakeResp(200, ["new1", "old1"])
            if "queue=440" in url:
                return FakeResp(200, ["new2"])
            if url.endswith("/new1"):
                return FakeResp(200, {"info": {"participants": [
                    {"puuid": "p", "championName": "Ahri", "win": True}]}})
            if url.endswith("/new2"):
                return FakeResp(200, {"info": {"participants": [
                    {"puuid": "p", "championName": "Lux", "win": False}]}})
            if url.endswith("/old1"):
                return FakeResp(200, {"info": {"gameCreation": 1790000000000, "participants": [
                    {"puuid": "p", "championName": "Ahri", "win": False, "teamPosition": "MIDDLE"}]}})
            return FakeResp(404, {})

        # [v84.38.16b id 478] pos·year 가 저장된 5열 행은 아는 판 — 상세를 다시 받지 않는다
        detailed = [["old1", "Ahri", 0, "MIDDLE", 2026]]
        recent, used, stopped = A.fetch_recent(
            get, "p", detailed, budget=10)
        self.assertEqual(used, 2)          # 아는 판(old1)은 상세 조회 안 함
        self.assertFalse(stopped)
        self.assertEqual([r[0] for r in recent], ["new1", "new2", "old1"])

    def test_fetch_backfills_legacy_rows_with_pos_year(self):
        # [v84.38.16b id 478] 14b 이전 3열 행(pos·year 없음)은 같은 판을 다시 받아 5열로 채운다
        def get(url):
            if "queue=" in url:
                return FakeResp(200, ["old1"])
            if url.endswith("/old1"):
                return FakeResp(200, {"info": {"gameCreation": 1790000000000, "participants": [
                    {"puuid": "p", "championName": "Ahri", "win": True, "teamPosition": "MIDDLE"}]}})
            return FakeResp(404, {})

        legacy = [["old1", "Ahri", 0]]          # 예전 3열 행
        self.assertFalse(A.row_has_detail(legacy[0]))
        recent, used, stopped = A.fetch_recent(get, "p", legacy, budget=10)
        self.assertEqual(used, 1, "상세가 빠진 예전 행은 다시 받는다")
        row = recent[0]
        self.assertEqual(row[0], "old1")
        self.assertEqual(row[1], "Ahri")
        self.assertEqual(row[2], 1, "새로 받은 승패로 갱신")
        self.assertEqual(row[3], "MIDDLE", "포지션이 채워진다")
        self.assertTrue(A.row_has_detail(row), "연도·포지션까지 저장된 5열 행")
        # 이제는 아는 판이라 다시 받지 않는다
        recent2, used2, _ = A.fetch_recent(get, "p", recent, budget=10)
        self.assertEqual(used2, 0)
        self.assertEqual(len(recent2), 1)

    def test_fetch_429_stops_and_preserves(self):
        def get(url):
            return FakeResp(429, {})

        existing = [["old1", "Ahri", 1]]
        recent, used, stopped = A.fetch_recent(get, "p", existing, budget=10)
        self.assertTrue(stopped)
        self.assertEqual(recent, existing)

    def test_fetch_budget(self):
        def get(url):
            if "queue=" in url:
                return FakeResp(200, [f"m{i}" for i in range(10)])
            return FakeResp(200, {"info": {"participants": [
                {"puuid": "p", "championName": "Ahri", "win": True}]}})

        recent, used, stopped = A.fetch_recent(get, "p", [], budget=3)
        self.assertEqual(used, 3)
        self.assertTrue(stopped)
        self.assertEqual(len(recent), 3)


if __name__ == "__main__":
    unittest.main()
