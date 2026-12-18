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
            return FakeResp(404, {})

        recent, used, stopped = A.fetch_recent(
            get, "p", [["old1", "Ahri", 0]], budget=10)
        self.assertEqual(used, 2)          # 아는 판(old1)은 상세 조회 안 함
        self.assertFalse(stopped)
        self.assertEqual([r[0] for r in recent], ["new1", "new2", "old1"])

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
