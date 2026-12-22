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
        # [v84.42.01b FixCode-0057] 6열(gameCreation) roundtrip + 헤더 5열 유지
        self.assertEqual(len(A.HEADER), 5)
        rows6 = [A.HEADER, A.encode_row("우거", "pu", "2026-12-22 17:00",
                                        [["KR_9", "Ahri", 1, "MIDDLE", 2026, 1790000000000],
                                         ["KR_8", "Lux", 0, "UTILITY", 2026]])]
        dec6 = A.decode_rows(rows6)
        self.assertEqual(dec6["우거"]["recent"][0],
                         ["KR_9", "Ahri", 1, "MIDDLE", 2026, 1790000000000])
        self.assertEqual(A.row_ts(dec6["우거"]["recent"][0]), 1790000000000)
        self.assertTrue(A.row_has_ts(dec6["우거"]["recent"][0]))
        self.assertEqual(A.row_ts(dec6["우거"]["recent"][1]), 0)   # 5열 레거시
        self.assertFalse(A.row_has_ts(dec6["우거"]["recent"][1]))
        self.assertEqual(A.row_ts(["m", "Ahri", 1]), 0)            # 3열 레거시
        self.assertEqual(A.row_ts(None), 0)

    def test_fetch_incremental_skips_known(self):
        calls = []

        def get(url):
            calls.append(url)
            if "queue=420" in url:
                return FakeResp(200, ["new1", "old1"])
            if "queue=440" in url:
                return FakeResp(200, ["new2"])
            if url.endswith("/new1"):
                return FakeResp(200, {"info": {"gameCreation": 1790000003000, "participants": [
                    {"puuid": "p", "championName": "Ahri", "win": True, "teamPosition": "MIDDLE"}]}})
            if url.endswith("/new2"):
                return FakeResp(200, {"info": {"gameCreation": 1790000002000, "participants": [
                    {"puuid": "p", "championName": "Lux", "win": False, "teamPosition": "UTILITY"}]}})
            if url.endswith("/old1"):
                return FakeResp(200, {"info": {"gameCreation": 1790000000000, "participants": [
                    {"puuid": "p", "championName": "Ahri", "win": False, "teamPosition": "MIDDLE"}]}})
            return FakeResp(404, {})

        # [v84.42.01b FixCode-0057] pos·year·ts 까지 저장된 6열 행은 아는 판 — 재조회 없음
        detailed = [["old1", "Ahri", 0, "MIDDLE", 2026, 1790000000000]]
        recent, used, stopped = A.fetch_recent(
            get, "p", detailed, budget=10)
        self.assertEqual(used, 2)          # 아는 판(old1)은 상세 조회 안 함
        self.assertFalse(stopped)
        self.assertEqual([r[0] for r in recent], ["new1", "new2", "old1"],
                         "gameCreation 내림차순 시간순 정렬")
        self.assertEqual(recent[0][5], 1790000003000, "신규 판 ts 6번째 칸 저장")
        # ts 없는 5열 행은 소급 백필 대상이라 old1 도 다시 받는다
        legacy5 = [["old1", "Ahri", 0, "MIDDLE", 2026]]
        recent5, used5, _ = A.fetch_recent(get, "p", legacy5, budget=10)
        self.assertEqual(used5, 3, "ts 결손 5열 행은 백필 재조회")
        old_row = [r for r in recent5 if r[0] == "old1"][0]
        self.assertEqual(old_row, ["old1", "Ahri", 0, "MIDDLE", 2026, 1790000000000])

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
        self.assertTrue(A.row_has_detail(row), "연도·포지션까지 저장된 행")
        self.assertEqual(row[5], 1790000000000, "[FixCode-0057] gameCreation 6번째 칸")
        self.assertTrue(A.row_has_ts(row))
        # 이제는 아는 판이라 다시 받지 않는다
        recent2, used2, _ = A.fetch_recent(get, "p", recent, budget=10)
        self.assertEqual(used2, 0)
        self.assertEqual(len(recent2), 1)

    def test_sorted_recent_ts_then_legacy_match_id(self):
        # [v84.42.01b FixCode-0057] ts>0 내림차순 → ts 없는 레거시는 KR_ 숫자 내림차순,
        # 숫자 파싱 불가 행은 원래 순서 유지(뒤쪽)
        rows = [["KR_100", "Lux", 0, "UTILITY", 2026],
                ["KR_300", "Ahri", 1, "MIDDLE", 2026, 1790000001000],
                ["KR_200", "Jinx", 1, "BOTTOM", 2026],
                ["KR_50", "Karma", 0, "UTILITY", 2026, 1790000009000],
                ["bad", "Yuumi", 1],
                ["also-bad", "Orianna", 0]]
        out = A.sorted_recent(rows)
        self.assertEqual([r[0] for r in out],
                         ["KR_50", "KR_300", "KR_200", "KR_100", "bad", "also-bad"])
        self.assertEqual([r[0] for r in A.sorted_recent(rows, 2)], ["KR_50", "KR_300"])
        self.assertEqual(A.match_id_num("KR_12345"), 12345)
        self.assertEqual(A.match_id_num("nope"), 0)
        # merge_recent 도 같은 정렬로 저장한다
        merged = A.merge_recent(rows, ["KR_100", "KR_300", "KR_200", "KR_50"], {}, limit=4)
        self.assertEqual([r[0] for r in merged], ["KR_50", "KR_300", "KR_200", "KR_100"])

    def test_fetch_429_during_backfill_preserves_existing(self):
        # [v84.42.01b FixCode-0057] 백필 상세 조회에서 429 → 그 회차 즉시 중단·기존 행 보존
        def get(url):
            if "queue=" in url:
                return FakeResp(200, ["old1"])
            return FakeResp(429, {})

        existing = [["old1", "Ahri", 1, "MIDDLE", 2026]]   # ts 없는 5열(백필 대상)
        recent, used, stopped = A.fetch_recent(get, "p", existing, budget=10)
        self.assertTrue(stopped)
        self.assertEqual(used, 1)
        self.assertEqual(recent, existing, "429 회차는 기존 행 그대로(다음 회차 이어서)")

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
