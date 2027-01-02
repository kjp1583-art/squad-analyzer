# -*- coding: utf-8 -*-
"""tooling/ahri_rank_sync.py 단위 테스트 — 대상 추출 · 예산/증분 수집 · 시크릿 미출력.

실행:  python3 tooling/ahri_rank_sync_test.py
"""
import io
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, os.path.join(ROOT, "desktop")):
    if p not in sys.path:
        sys.path.insert(0, p)
import ahri_rank as A          # noqa: E402
import ahri_rank_sync as S    # noqa: E402


class FakeResp:
    def __init__(self, status, payload=None):
        self.status_code = status
        self._payload = payload

    def json(self):
        return self._payload


CLASSIC_HEADER = ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "밴", "결과"]


def _classic(rows):
    return [CLASSIC_HEADER] + rows


# ──────────────────────────── 가짜 Riot API ────────────────────────────
class FakeRiot:
    """puuid 별 ids(최근/작년)와 상세를 돌려주는 가짜 get(url). 요청 수를 센다."""

    def __init__(self, accounts=None, ids=None, details=None, status=None, year_ids=None):
        self.accounts = accounts or {}      # ('닉', '태그') → puuid
        self.ids = ids or {}                # (puuid, queue) → [mid...]
        self.year_ids = year_ids or {}      # (puuid, queue, KST연도) → [mid...]  startTime 붙은 ids 조회
        self.details = details or {}        # mid → match json
        self.status = status or {}          # 부분문자열 → status code (401/403/429 등)
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        for pat, st in self.status.items():
            if pat in url:
                return FakeResp(st, {})
        if "/riot/account/v1/accounts/by-riot-id/" in url:
            gn, tl = url.rsplit("/", 2)[-2:]
            import urllib.parse
            key = (urllib.parse.unquote(gn), urllib.parse.unquote(tl))
            if key in self.accounts:
                return FakeResp(200, {"puuid": self.accounts[key]})
            return FakeResp(404, {})
        if "/lol/match/v5/matches/by-puuid/" in url and "/ids" in url:
            pu = url.split("/by-puuid/")[1].split("/ids")[0]
            q = int(url.split("queue=")[1].split("&")[0])
            if "startTime=" in url:
                st = int(url.split("startTime=")[1].split("&")[0])
                yr = time.gmtime(st + 9 * 3600).tm_year   # KST 연도
                return FakeResp(200, list(self.year_ids.get((pu, q, yr), [])))
            return FakeResp(200, list(self.ids.get((pu, q), [])))
        if "/lol/match/v5/matches/" in url:
            mid = url.rstrip("/").rsplit("/", 1)[-1]
            if mid in self.details:
                return FakeResp(200, self.details[mid])
            return FakeResp(404, {})
        return FakeResp(404, {})


def _detail(puuid, champ="Ahri", win=True, pos="MIDDLE", year=2026, ts_add=0):
    return {"info": {"gameCreation": (year - 1970) * 31557600000 // 1000 * 1000 + ts_add, "participants": [
        {"puuid": puuid, "championName": champ, "win": win, "teamPosition": pos}]}}


KST = timezone(timedelta(hours=9))


def _row(mid, year, champ="Ahri", win=True, pos="MIDDLE", n=0):
    """저장 행 [mid, champ, win, pos, year, ts] — ts 는 그 해 KST 1/1 09:00 + (500+n)초."""
    ts = (A.year_range_epoch(year)[0] + 9 * 3600 + 500 + n) * 1000
    return [mid, champ, 1 if win else 0, pos, int(year), ts]


def _years(rows):
    return sorted({A.row_year(r) for r in rows})


class TargetPickTest(unittest.TestCase):
    def test_build_rid_map_latest_and_tag_only(self):
        rows = _classic([
            ["g1", "2026-01-01", "우거#KR1", "pu1", "블루팀"],
            ["g2", "2026-03-01", "우거#KR2", "pu1", "블루팀"],
            ["g3", "2026-03-02", "태그없음", "pu2", "블루팀"],
        ])
        m = S.build_rid_map(rows)
        self.assertEqual(m, {"우거": ("2026-03-01", "우거#KR2")})

    def test_pick_targets_filters_by_clan_tiers(self):
        classic = _classic([
            ["g1", "2026-03-01", "우거#KR1", "pu1", "블루팀"],
            ["g2", "2026-03-01", "티어없음#KR1", "pu2", "블루팀"],
            ["g3", "2026-03-01", "태그없는사람", "pu3", "블루팀"],
            ["g4", "2026-03-01", "우거2#KR1", "pu4", "블루팀"],
        ])
        tiers = [["닉네임", "티어"], ["우거", "1下"], ["티어없음2", "2上"]]
        targets, rid_map = S.pick_targets(classic, tiers, None)
        self.assertEqual(targets, ["우거"])
        self.assertIn("우거", rid_map)

    def test_pick_targets_uses_latest_display_name_and_link_account(self):
        # 부계 '아기우거#KR1' 이 최신 판 → 표시 닉은 아기우거, 티어는 본계 '우거' 로 폴백
        classic = _classic([
            ["g1", "2026-01-01", "우거#KR1", "pu1", "블루팀"],
            ["g2", "2026-03-01", "아기우거#KR1", "pu2", "블루팀"],
        ])
        tiers = [["닉네임", "티어"], ["우거", "1下"]]
        links = [["본계정", "부계정 롤닉 (#태그 있어도 됨)"], ["우거#KR1", "아기우거#KR1"]]
        targets, _ = S.pick_targets(classic, tiers, links)
        self.assertEqual(targets, ["아기우거"])

    def test_pick_targets_alt_only_with_tier_on_main(self):
        # 부계가 CLASSIC_NORMAL 에만 있고 본계 이름은 전적에 없어도 본계 티어로 대상에 든다
        classic = _classic([["g1", "2026-03-01", "자운의 왕#ZAC", "pu9", "레드팀"]])
        tiers = [["닉네임", "티어"], ["조선제일하리보", "3上"]]
        links = [["본계정", "부계정 롤닉 (#태그 있어도 됨)"], ["조선제일하리보#개조심", "자운의 왕#ZAC"]]
        targets, _ = S.pick_targets(classic, tiers, links)
        self.assertEqual(targets, ["자운의 왕"])

    def test_pick_targets_empty_inputs(self):
        self.assertEqual(S.pick_targets([], [], None)[0], [])
        self.assertEqual(S.pick_targets(_classic([["g1", "2026-03-01", "우거#KR1", "pu", "블루팀"]]),
                                       [["닉네임", "티어"]], None)[0], [])

    def test_sort_targets_legacy_then_oldest(self):
        prev = {
            "새사람": {"updated": "2026-12-19 10:00", "recent": [["m1", "Ahri", 1, "MIDDLE", 2026, 1790000000000]]},
            "옛사람": {"updated": "2026-12-18 10:00", "recent": [["m1", "Ahri", 1]]},   # 3열(legacy)
            "중간": {"updated": "2026-12-19 09:00", "recent": [["m1", "Ahri", 1, "MIDDLE", 2026, 1790000000000]]},
            "미수집": {},
        }
        order = S.sort_targets(["새사람", "옛사람", "중간", "미수집"], prev)
        self.assertEqual(order[0], "옛사람")          # 예전 3열 행 되채우기 최우선
        self.assertEqual(order[1], "미수집")          # updated "" 가 가장 오래된 것
        self.assertEqual(order[2:], ["중간", "새사람"])
        # [v84.42.01b FixCode-0057] ts 없는 5열 행이 많은 사람도 백필 우선순위에 든다
        prev2 = {
            "완료": {"updated": "2026-12-18 10:00",
                     "recent": [["m1", "Ahri", 1, "MIDDLE", 2026, 1790000000000]]},
            "백필대상": {"updated": "2026-12-19 10:00",
                         "recent": [["m1", "Ahri", 1, "MIDDLE", 2026],
                                    ["m2", "Lux", 0, "UTILITY", 2026]]},
        }
        self.assertEqual(S.sort_targets(["완료", "백필대상"], prev2)[0], "백필대상")


class TargetsOptionTest(unittest.TestCase):
    def test_parse_targets_empty(self):
        self.assertEqual(S.parse_targets(None), [])
        self.assertEqual(S.parse_targets(""), [])
        self.assertEqual(S.parse_targets("  , \n \r\n "), [])

    def test_parse_targets_comma_newline_trim_and_dedupe(self):
        raw = "  우거#KR1 ,둘째\n  셋째 ,\r\n우거 , ,"
        self.assertEqual(S.parse_targets(raw), ["우거#KR1", "둘째", "셋째"])

    def test_filter_targets_empty_keeps_original_order(self):
        targets = ["새사람", "옛사람", "중간"]
        picked, unmatched = S.filter_targets(targets, "")
        self.assertEqual(picked, targets)
        self.assertEqual(unmatched, [])
        self.assertEqual(S.filter_targets(targets, "   ")[0], targets)

    def test_filter_targets_single_multiple_case_tag_and_spaces(self):
        targets = ["우거", "둘째", "Third", "Dragon King"]
        picked, unmatched = S.filter_targets(targets, " third #KR1 , 우거 , DRAGONKING ")
        self.assertEqual(picked, ["Third", "우거", "Dragon King"])
        self.assertEqual(unmatched, [])
        picked2, unmatched2 = S.filter_targets(targets, "우거#KR2")
        self.assertEqual(picked2, ["우거"])
        self.assertEqual(unmatched2, [])

    def test_filter_targets_unmatched_is_reported_not_fatal(self):
        targets = ["우거", "둘째"]
        picked, unmatched = S.filter_targets(targets, "우거,없는사람,둘째\n오타닉")
        self.assertEqual(picked, ["우거", "둘째"])
        self.assertEqual(unmatched, ["없는사람", "오타닉"])
        picked2, unmatched2 = S.filter_targets(targets, "없는사람")
        self.assertEqual(picked2, [])
        self.assertEqual(unmatched2, ["없는사람"])

    def test_filtered_targets_only_query_and_update_requested_player(self):
        import urllib.parse
        details = {}
        ids = []
        for i in range(2):
            mid = "KR_C%d" % i
            ids.append(mid)
            details[mid] = _detail("pu-2", year=2027, ts_add=i * 1000)
        riot = FakeRiot(
            accounts={("둘째", "KR1"): "pu-2"},
            year_ids={("pu-2", 420, 2027): ids, ("pu-2", 420, 2026): []},
            details=details,
        )
        rid_map = {
            "우거": ("2026-12-01", "우거#KR1"),
            "둘째": ("2026-12-01", "둘째#KR1"),
        }
        prev = {"우거": {"puuid": "pu-1", "updated": "2026-12-31 00:00", "recent": [], "last": []}}
        picked, unmatched = S.filter_targets(["우거", "둘째"], "둘째#KR1")
        self.assertEqual((picked, unmatched), (["둘째"], []))
        res = S.run_sync(targets=picked, rid_map=rid_map, prev=prev, get=riot, budget=50,
                         sleep=lambda s: None, out=lambda m: None,
                         time_str=lambda: "2027-01-05 12:00",
                         now=datetime(2027, 1, 5, 12, 0, tzinfo=KST))
        calls = "\n".join(riot.calls)
        self.assertIn(urllib.parse.quote("둘째"), calls)
        self.assertNotIn(urllib.parse.quote("우거"), calls)
        self.assertEqual(res["done"], 1)
        self.assertEqual(res["changed"], 1)
        self.assertEqual(res["out"]["우거"], prev["우거"])


class RunSyncTest(unittest.TestCase):
    NOW_POST = datetime(2027, 1, 5, 12, 0, tzinfo=KST)     # 2027 자동 전환 이후
    NOW_PRE = datetime(2026, 12, 30, 12, 0, tzinfo=KST)     # 2026 마지막 구간

    def _scenario(self, pu="pu-1", n_cur=5, n_prev=3, cur_year=2027, prev_year=2026):
        details = {}
        ids_cur, ids_prev = [], []
        for i in range(n_cur):
            mid = "KR_C%d" % i
            ids_cur.append(mid)
            details[mid] = _detail(pu, champ="Ahri" if i % 2 == 0 else "Lux", win=bool(i % 2),
                                   pos="MIDDLE", year=cur_year, ts_add=i * 1000)
        for i in range(n_prev):
            mid = "KR_P%d" % i
            ids_prev.append(mid)
            details[mid] = _detail(pu, champ="Orianna", win=True, pos="MIDDLE", year=prev_year,
                                   ts_add=i * 1000)
        riot = FakeRiot(accounts={("우거", "KR1"): pu},
                        year_ids={(pu, 420, cur_year): ids_cur, (pu, 420, prev_year): ids_prev},
                        details=details)
        return riot, pu

    def test_collects_recent_and_last_year_under_budget(self):
        riot, pu = self._scenario()
        targets = ["우거"]
        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        logs = []
        res = S.run_sync(targets=targets, rid_map=rid_map, prev={}, get=riot,
                         budget=50, sleep=lambda s: None, out=logs.append,
                         time_str=lambda: "2027-01-05 12:00", now=self.NOW_POST)
        self.assertEqual(res["done"], 1)
        self.assertEqual(res["used"], 8)                 # 5(2027) + 3(2026) 상세
        self.assertEqual(res["auth_status"], 0)
        row = res["out"]["우거"]
        self.assertEqual(row["puuid"], pu)
        self.assertEqual(len(row["recent"]), 5)
        self.assertEqual(len(row["last"]), 3)
        self.assertTrue(all(A.row_has_detail(r) for r in row["recent"]))
        self.assertTrue(all(A.row_has_ts(r) for r in row["recent"]),
                        "[FixCode-0057] 신규 수집분은 gameCreation 6열 저장")
        self.assertEqual(_years(row["recent"]), [2027])  # 최근100판 = 올해(2027) 슬롯
        self.assertEqual(_years(row["last"]), [2026])    # 작년JSON = 2026 슬롯
        rows = res["rows"]
        self.assertEqual(rows[0], A.HEADER)
        dec = A.decode_rows(rows)
        self.assertIn("우거", dec)
        self.assertEqual(len(dec["우거"]["recent"]), 5)
        self.assertEqual(len(dec["우거"]["last"]), 3)

    def test_incremental_second_run_skips_known_matches(self):
        riot, pu = self._scenario()
        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        first = S.run_sync(targets=["우거"], rid_map=rid_map, prev={}, get=riot,
                           budget=50, sleep=lambda s: None, out=lambda m: None,
                           time_str=lambda: "2027-01-05 12:00", now=self.NOW_POST)
        prev = first["out"]
        n_before = len(riot.calls)
        second = S.run_sync(targets=["우거"], rid_map=rid_map, prev=prev, get=riot,
                            budget=50, sleep=lambda s: None, out=lambda m: None,
                            time_str=lambda: "2027-01-05 18:00", now=self.NOW_POST)
        self.assertEqual(second["used"], 0, "이미 아는 판은 상세를 다시 받지 않는다")
        new_calls = riot.calls[n_before:]
        self.assertTrue(any("/ids" in u for u in new_calls))
        self.assertFalse(any("/matches/KR_" in u for u in new_calls))
        self.assertEqual(len(second["out"]["우거"]["recent"]), 5)
        # 새로 받은 판이 없으니 갱신 시각도 그대로 — 불필요한 시트 덮어쓰기 없음
        self.assertEqual(second["used"], 0)
        self.assertEqual(second["changed"], 0)
        self.assertEqual(second["migrated"], 0)
        self.assertEqual(second["out"]["우거"]["updated"], "2027-01-05 12:00")
        self.assertIsNone(second["rows"])

    def test_budget_caps_detail_calls(self):
        riot, pu = self._scenario()
        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        res = S.run_sync(targets=["우거"], rid_map=rid_map, prev={}, get=riot,
                         budget=3, sleep=lambda s: None, out=lambda m: None,
                         time_str=lambda: "2027-01-05 12:00", now=self.NOW_POST)
        self.assertEqual(res["used"], 3)
        self.assertEqual(res["done"], 1)
        # 예산 3건을 올해·작년에 균형 배분 — 올해 1건 + 작년 2건
        self.assertEqual(len(res["out"]["우거"]["recent"]), 1)
        self.assertEqual(len(res["out"]["우거"]["last"]), 2)
        # 상세 조회(/matches/{mid})는 정확히 3건만 — ids 목록 조회는 제외
        detail_calls = [u for u in riot.calls if "/lol/match/v5/matches/" in u and "/ids" not in u]
        self.assertEqual(len(detail_calls), 3)

    def test_multiple_people_continue_after_year_cap(self):
        # 상한(60)이 걸려도 예산이 남으면 다음 사람도 이어서 수집한다
        pu1, pu2 = "pu-1", "pu-2"
        details = {}
        ids1_cur, ids1_prev = [], []
        for i in range(70):
            mid = "KR_A%d" % i
            ids1_cur.append(mid)
            details[mid] = _detail(pu1, champ="Ahri", win=True, year=2027, ts_add=i * 1000)
        for i in range(65):
            mid = "KR_A26_%d" % i
            ids1_prev.append(mid)
            details[mid] = _detail(pu1, champ="Ahri", win=True, year=2026, ts_add=i * 1000)
        ids2_cur = ["KR_B0"]
        details["KR_B0"] = _detail(pu2, champ="Lux", win=False, year=2027)
        riot = FakeRiot(accounts={("우거", "KR1"): pu1, ("둘째", "KR1"): pu2},
                        year_ids={(pu1, 420, 2027): ids1_cur, (pu1, 420, 2026): ids1_prev,
                                  (pu2, 420, 2027): ids2_cur},
                        details=details)
        rid_map = {"우거": ("2026-12-01", "우거#KR1"), "둘째": ("2026-12-01", "둘째#KR1")}
        res = S.run_sync(targets=["우거", "둘째"], rid_map=rid_map, prev={}, get=riot,
                         budget=400, sleep=lambda s: None, out=lambda m: None,
                         time_str=lambda: "2027-01-05 12:00", now=self.NOW_POST)
        self.assertEqual(res["done"], 2)
        self.assertIn("둘째", res["out"])
        self.assertEqual(len(res["out"]["둘째"]["recent"]), 1)
        self.assertEqual(len(res["out"]["우거"]["recent"]), 60, "올해 슬롯 사람당 상한 60")
        self.assertEqual(len(res["out"]["우거"]["last"]), 60, "작년 슬롯 사람당 상한 60")
        self.assertEqual(res["used"], 60 + 60 + 1)

    def test_auth_403_stops_without_writing(self):
        def get(url):
            return FakeResp(403, {"status": {"message": "Forbidden"}})

        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        res = S.run_sync(targets=["우거"], rid_map=rid_map, prev={}, get=get,
                         budget=50, sleep=lambda s: None, out=lambda m: None, now=self.NOW_POST)
        self.assertEqual(res["auth_status"], 403)
        self.assertEqual(res["done"], 0)
        self.assertEqual(res["used"], 0, "인증 거절 뒤에는 상세 조회로 예산을 태우지 않는다")
        self.assertIsNone(res["rows"])
        self.assertEqual(res["out"], {})

    def test_429_stops_and_preserves_existing(self):
        existing = {"우거": {"puuid": "pu-1", "updated": "2026-12-19 00:00",
                             "recent": [["old", "Ahri", 1, "MIDDLE", 2026]], "last": []}}
        calls = []

        def get(url):
            calls.append(url)
            return FakeResp(429, {})

        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        res = S.run_sync(targets=["우거"], rid_map=rid_map, prev=existing, get=get,
                         budget=50, sleep=lambda s: None, out=lambda m: None, now=self.NOW_PRE)
        self.assertTrue(res["stopped_rate"])
        self.assertEqual(res["out"]["우거"]["recent"], existing["우거"]["recent"])
        self.assertEqual(res["out"]["우거"]["last"], [])
        self.assertEqual(res["used"], 0)
        self.assertIsNone(res["rows"], "429 로 아무것도 받지 못한 회차는 시트를 덮어쓰지 않는다")


class Rollover2027Test(unittest.TestCase):
    """[2027-01-01 00:00 KST 자동 전환] 승인된 수집 계획 변경 핵심 동작 검증."""
    PU = "pu-1"
    RID = {"우거": ("2026-12-31", "우거#KR1")}

    def _state(self, recent, last, updated="2026-12-31 22:00"):
        return {"우거": {"puuid": self.PU, "updated": updated, "recent": recent, "last": last}}

    def _riot(self, ids_cur=(), ids_prev=()):
        details = {}
        for mid in ids_cur:
            details[mid] = _detail(self.PU, year=2027, ts_add=A.match_id_num(mid) * 1000)
        for mid in ids_prev:
            details[mid] = _detail(self.PU, year=2026, ts_add=A.match_id_num(mid) * 1000)
        return FakeRiot(accounts={("우거", "KR1"): self.PU},
                        year_ids={(self.PU, 420, 2027): list(ids_cur),
                                  (self.PU, 420, 2026): list(ids_prev)},
                        details=details)

    def test_kst_boundary_2026_vs_2027(self):
        before = A.slot_years(datetime(2026, 12, 31, 23, 59, 59, tzinfo=KST))
        after = A.slot_years(datetime(2027, 1, 1, 0, 0, 0, tzinfo=KST))
        self.assertEqual((before["cur_year"], before["prev_year"], before["rollover"]), (2026, 2025, False))
        self.assertEqual((after["cur_year"], after["prev_year"], after["rollover"]), (2027, 2026, True))
        # UTC 2026-12-31 15:00 == KST 2027-01-01 00:00
        self.assertTrue(A.slot_years(datetime(2026, 12, 31, 15, 0, tzinfo=timezone.utc))["rollover"])
        self.assertFalse(A.slot_years(datetime(2026, 12, 31, 14, 59, tzinfo=timezone.utc))["rollover"])
        self.assertTrue(A.slot_years(datetime(2027, 1, 1, 0, 0))["rollover"], "naive 는 KST 로 간주")

    def test_until_2026_12_31_23_59_kst_collects_only_2026_no_fetch_year_2025(self):
        prev = self._state(
            recent=[_row("KR_61", 2026, n=1), _row("KR_62", 2026, n=2), _row("KR_50", 2025, n=50)],
            last=[_row("KR_51", 2025, n=51)])
        riot = self._riot(ids_cur=[], ids_prev=["KR_61", "KR_63"])
        riot.year_ids[(self.PU, 420, 2025)] = ["KR_51", "KR_59"]   # 조회되면 안 된다
        riot.details["KR_59"] = _detail(self.PU, year=2025, ts_add=59000)
        with mock.patch.object(A, "fetch_year", wraps=A.fetch_year) as fy:
            res = S.run_sync(targets=["우거"], rid_map=self.RID, prev=prev, get=riot, budget=50,
                             sleep=lambda s: None, out=lambda m: None,
                             now=datetime(2026, 12, 31, 23, 59, 59, tzinfo=KST))
        self.assertEqual(fy.call_count, 0, "2026-12-31 23:59 KST 까지 fetch_year(2025) 호출 금지")
        a2025 = A.year_range_epoch(2025)[0]
        a2026 = A.year_range_epoch(2026)[0]
        self.assertFalse(any("startTime=%d" % a2025 in u for u in riot.calls))
        ids_calls = [u for u in riot.calls if "/ids" in u]
        self.assertTrue(ids_calls and all(("startTime=%d" % a2026) in u for u in ids_calls))
        row = res["out"]["우거"]
        self.assertEqual({r[0] for r in row["recent"]}, {"KR_61", "KR_62", "KR_63"})
        self.assertTrue(all(A.row_year(r) == 2026 for r in row["recent"]), "2026년 데이터만")
        self.assertEqual(row["last"], prev["우거"]["last"], "작년JSON(2025) 은 그대로 보존")
        self.assertEqual(res["used"], 1)
        self.assertEqual(res["migrated"], 0)

    def test_2027_01_01_first_run_migrates_2026_to_last_and_initializes_2027_slot(self):
        prev = self._state(
            recent=[_row("KR_61", 2026, n=1), _row("KR_62", 2026, n=2), _row("KR_50", 2025, n=50)],
            last=[_row("KR_51", 2025, n=51)])
        riot = self._riot(ids_cur=["KR_70"], ids_prev=["KR_61", "KR_62"])
        res = S.run_sync(targets=["우거"], rid_map=self.RID, prev=prev, get=riot, budget=50,
                         sleep=lambda s: None, out=lambda m: None,
                         now=datetime(2027, 1, 1, 0, 0, 0, tzinfo=KST))
        row = res["out"]["우거"]
        self.assertEqual(res["migrated"], 1)
        self.assertEqual({r[0] for r in row["last"]}, {"KR_61", "KR_62"}, "기존 2026 최근 기록 → 작년JSON 이관")
        self.assertTrue(all(A.row_year(r) == 2026 for r in row["last"]))
        self.assertNotIn("KR_51", {r[0] for r in row["last"]}, "2025 데이터는 작년 슬롯에서 빠진다")
        self.assertEqual([r[0] for r in row["recent"]], ["KR_70"], "최근100판JSON 은 2027 슬롯으로 초기화·수집")
        self.assertTrue(all(A.row_year(r) == 2027 for r in row["recent"]))
        self.assertIsNotNone(res["rows"], "이관된 행이 있으면 상세 조회가 0이어도 시트에 쓴다")
        # v84.46 클라이언트가 gviz CSV → json.loads() 로 그대로 읽는 5열 JSON 구조
        rows = res["rows"]
        self.assertEqual(rows[0], ["닉네임", "PUUID", "갱신", "최근100판JSON", "작년JSON"])
        self.assertTrue(all(len(r) == 5 for r in rows))
        for r in rows[1:]:
            self.assertIsInstance(json.loads(r[3]), list)
            self.assertIsInstance(json.loads(r[4]), list)
        dec = A.decode_rows(rows)
        self.assertEqual({x[0] for x in dec["우거"]["last"]}, {"KR_61", "KR_62"})
        self.assertEqual([x[0] for x in dec["우거"]["recent"]], ["KR_70"])

    def test_migration_only_round_still_writes_sheet(self):
        # 2027 첫 회차에 새로 받은 판이 0건이어도 이관된 행이 있으면 시트에 써야 한다
        prev = self._state(recent=[_row("KR_61", 2026, n=1), _row("KR_62", 2026, n=2)], last=[])
        riot = self._riot(ids_cur=[], ids_prev=["KR_61", "KR_62"])
        res = S.run_sync(targets=["우거"], rid_map=self.RID, prev=prev, get=riot, budget=50,
                         sleep=lambda s: None, out=lambda m: None,
                         now=datetime(2027, 1, 1, 0, 0, 0, tzinfo=KST))
        self.assertEqual((res["used"], res["changed"], res["migrated"]), (0, 0, 1))
        self.assertIsNotNone(res["rows"])
        dec = A.decode_rows(res["rows"])
        self.assertEqual(dec["우거"]["recent"], [])
        self.assertEqual({r[0] for r in dec["우거"]["last"]}, {"KR_61", "KR_62"})
        self.assertEqual(dec["우거"]["updated"], "2026-12-31 22:00", "상세 0건이면 갱신 시각은 그대로")

    def test_2027_second_run_keeps_migrated_last_and_does_not_overwrite_with_2027(self):
        prev = self._state(recent=[_row("KR_61", 2026, n=1), _row("KR_62", 2026, n=2)], last=[])
        riot = self._riot(ids_cur=["KR_70"], ids_prev=["KR_61", "KR_62"])
        first = S.run_sync(targets=["우거"], rid_map=self.RID, prev=prev, get=riot, budget=50,
                           sleep=lambda s: None, out=lambda m: None,
                           now=datetime(2027, 1, 1, 0, 0, 0, tzinfo=KST))
        self.assertEqual(first["migrated"], 1)
        riot2 = self._riot(ids_cur=["KR_71", "KR_70"], ids_prev=["KR_61", "KR_62"])
        second = S.run_sync(targets=["우거"], rid_map=self.RID, prev=first["out"], get=riot2, budget=50,
                            sleep=lambda s: None, out=lambda m: None,
                            now=datetime(2027, 1, 1, 1, 0, 0, tzinfo=KST))
        row1, row2 = first["out"]["우거"], second["out"]["우거"]
        self.assertEqual(second["migrated"], 0, "이미 전환된 행은 다시 이관하지 않는다")
        self.assertEqual(row2["last"], row1["last"], "작년JSON(2026) 불변 — 2027 데이터·빈 값으로 덮어쓰지 않는다")
        self.assertTrue(all(A.row_year(r) == 2026 for r in row2["last"]))
        self.assertEqual({r[0] for r in row2["recent"]}, {"KR_70", "KR_71"})
        self.assertTrue(all(A.row_year(r) == 2027 for r in row2["recent"]))

    def test_apply_rollover_is_idempotent(self):
        state = self._state(recent=[_row("KR_61", 2026, n=1), _row("KR_70", 2027, n=70)],
                            last=[_row("KR_51", 2025, n=51)])
        out1, ch1 = S.apply_rollover(state, 2027)
        self.assertEqual(ch1, 1)
        out2, ch2 = S.apply_rollover(out1, 2027)
        self.assertEqual(ch2, 0)
        self.assertEqual(out1, out2)
        self.assertEqual([r[0] for r in out1["우거"]["recent"]], ["KR_70"])
        self.assertEqual([r[0] for r in out1["우거"]["last"]], ["KR_61"])

    def test_after_2027_budget_is_split_between_2027_and_2026(self):
        ids_cur = ["KR_C%02d" % i for i in range(80)]
        ids_prev = ["KR_P%02d" % i for i in range(80)]
        riot = self._riot(ids_cur=ids_cur, ids_prev=ids_prev)
        res = S.run_sync(targets=["우거"], rid_map=self.RID, prev={}, get=riot, budget=100,
                         sleep=lambda s: None, out=lambda m: None,
                         now=datetime(2027, 1, 5, 12, 0, tzinfo=KST))
        row = res["out"]["우거"]
        self.assertEqual(res["used"], 100)
        self.assertEqual(len(row["recent"]), 50, "올해(2027) 슬롯 예산 절반")
        self.assertEqual(len(row["last"]), 50, "작년(2026) 슬롯 예산 절반")
        self.assertEqual(_years(row["recent"]), [2027])
        self.assertEqual(_years(row["last"]), [2026])

    def test_after_2027_full_prev_slot_skips_prev_year_and_uses_budget_for_cur(self):
        last = [_row("KR_P%03d" % i, 2026, n=i) for i in range(99, -1, -1)]
        prev = self._state(recent=[], last=last)
        ids_cur = ["KR_C%03d" % i for i in range(70)]
        riot = self._riot(ids_cur=ids_cur, ids_prev=["KR_P000"])
        res = S.run_sync(targets=["우거"], rid_map=self.RID, prev=prev, get=riot, budget=100,
                         sleep=lambda s: None, out=lambda m: None,
                         now=datetime(2027, 1, 5, 12, 0, tzinfo=KST))
        self.assertEqual(len(res["out"]["우거"]["recent"]), 60)
        self.assertEqual(res["out"]["우거"]["last"], last, "작년 슬롯(100판) 그대로")
        self.assertFalse(any(("startTime=%d" % A.year_range_epoch(2026)[0]) in u for u in riot.calls),
                         "작년 슬롯이 이미 100판이면 2026 ids 조회도 안 한다")


class SecretHandlingTest(unittest.TestCase):
    def test_read_secret_attr_extracts_only_named_value(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "app_secrets.py")
            with open(p, "w", encoding="utf-8") as f:
                f.write('DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/SHOULD_NOT_READ"\n'
                        'RIOT_API_KEY = "RGAPI-test-key-123"\n'
                        'raise RuntimeError("이 코드는 실행되면 안 된다")\n')
            self.assertEqual(S.read_secret_attr(p, "RIOT_API_KEY"), "RGAPI-test-key-123")
            self.assertEqual(S.read_secret_attr(p, "NOT_THERE"), "")
            self.assertFalse(os.path.exists(os.path.join(td, "__pycache__")))

    def test_candidate_keys_order_and_no_duplicates(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "app_secrets.py")
            with open(p, "w", encoding="utf-8") as f:
                f.write('RIOT_API_KEY = "RGAPI-from-app-secrets"\n')
            keys = S.candidate_keys(p, env={"RIOT_API_KEY": "RGAPI-from-env"})
            self.assertEqual(keys, ["RGAPI-from-app-secrets", "RGAPI-from-env"])
            keys2 = S.candidate_keys(p, env={"RIOT_API_KEY": "RGAPI-from-app-secrets"})
            self.assertEqual(keys2, ["RGAPI-from-app-secrets"])
            self.assertEqual(S.candidate_keys(None, env={}), [])
            self.assertEqual(S.candidate_keys(os.path.join(td, "missing.py"), env={"RIOT_API_KEY": " k "}),
                             ["k"])

    def test_redact_masks_registered_secret(self):
        S._SECRET_VALUES.clear()
        S._register_secret("RGAPI-super-secret-value")
        out = S._redact("요청 실패 key=RGAPI-super-secret-value status=403")
        self.assertNotIn("RGAPI-super-secret-value", out)
        self.assertIn("***", out)
        S._SECRET_VALUES.clear()

    def test_run_sync_never_logs_key_or_secret(self):
        # run_sync 자체는 키를 모른다 — make_get 의 헤더에만 키가 있다. 로그·반환값 어디에도 없어야 한다
        secret_key = "RGAPI-SHOULD-NEVER-APPEAR"
        seen_headers = []

        def getter(url, headers):
            seen_headers.append(headers.get("X-Riot-Token"))
            return FakeResp(200, []) if "/ids" in url else FakeResp(404, {})

        logs = []
        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        prev = {"우거": {"puuid": "pu-1", "updated": "x", "recent": [], "last": []}}
        get = S.make_get(secret_key, sleep=lambda s: None, getter=getter)
        res = S.run_sync(targets=["우거"], rid_map=rid_map, prev=prev, get=get, budget=10,
                         sleep=lambda s: None, out=logs.append)
        self.assertTrue(seen_headers and all(h == secret_key for h in seen_headers),
                        "키는 X-Riot-Token 헤더로만 전달된다")
        blob = "\n".join(logs) + repr(res)
        self.assertNotIn(secret_key, blob)

    def test_cleanup_temp_paths_removes_files(self):
        with tempfile.TemporaryDirectory() as td:
            p1 = os.path.join(td, "creds.json")
            p2 = os.path.join(td, "app_secrets.py")
            with open(p1, "w") as f:
                f.write("{}")
            with open(p2, "w") as f:
                f.write("X=1")
            self.assertTrue(S.cleanup_temp_paths([p1, p2]))
            self.assertFalse(os.path.exists(p1))
            self.assertFalse(os.path.exists(p2))
            self.assertTrue(S.cleanup_temp_paths([p1, p2]), "이미 없어도 정상")

    def test_resolve_budget(self):
        self.assertEqual(S.resolve_budget("400"), 400)
        self.assertEqual(S.resolve_budget(None), 400)
        self.assertEqual(S.resolve_budget("abc"), 400)
        self.assertEqual(S.resolve_budget("-5"), 400)
        self.assertEqual(S.resolve_budget("999999"), S.MAX_BUDGET)


class MainCleanupTest(unittest.TestCase):
    def test_main_removes_temp_secret_files_and_never_prints_secrets(self):
        import base64
        import json
        with tempfile.TemporaryDirectory() as td:
            creds = base64.b64encode(json.dumps({"type": "service_account", "client_email": "bot@example"}).encode()).decode()
            apps = base64.b64encode(
                b'DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/TOP-SECRET-WEBHOOK"\n'
                b'RIOT_API_KEY = "RGAPI-MAIN-SECRET-KEY"\n').decode()
            env = {"CREDENTIALS_JSON_B64": creds, "APP_SECRETS_B64": apps}
            buf = io.StringIO()
            with mock.patch.object(S, "ROOT", td), mock.patch.dict(os.environ, env):
                os.environ.pop("RIOT_API_KEY", None)
                S._SECRET_VALUES.clear()
                with mock.patch.object(S, "_open_sheet", side_effect=RuntimeError("boom")), \
                        mock.patch("sys.stdout", buf):
                    rc = S.main([])
            self.assertEqual(rc, 1)
            self.assertFalse(os.path.exists(os.path.join(td, "creds.json")), "creds.json 은 반드시 삭제")
            self.assertFalse(os.path.exists(os.path.join(td, "app_secrets.py")), "app_secrets.py 는 반드시 삭제")
            out = buf.getvalue()
            self.assertIn("시작", out)
            self.assertNotIn("RGAPI-MAIN-SECRET-KEY", out)
            self.assertNotIn("TOP-SECRET-WEBHOOK", out)
            self.assertNotIn("client_email", out)
            S._SECRET_VALUES.clear()

    def test_main_reports_missing_credentials_without_leaking(self):
        with tempfile.TemporaryDirectory() as td:
            buf = io.StringIO()
            with mock.patch.object(S, "ROOT", td), mock.patch.dict(os.environ, {}, clear=True):
                S._SECRET_VALUES.clear()
                with mock.patch("sys.stdout", buf):
                    rc = S.main([])
            self.assertEqual(rc, 1)
            self.assertIn("CREDENTIALS_JSON_B64", buf.getvalue())

    def test_main_reports_missing_riot_key(self):
        import base64
        import json
        with tempfile.TemporaryDirectory() as td:
            creds = base64.b64encode(json.dumps({"type": "service_account"}).encode()).decode()
            buf = io.StringIO()
            env = {"CREDENTIALS_JSON_B64": creds}
            with mock.patch.object(S, "ROOT", td), mock.patch.dict(os.environ, env, clear=True):
                S._SECRET_VALUES.clear()
                with mock.patch("sys.stdout", buf):
                    rc = S.main([])
            self.assertEqual(rc, 1)
            self.assertIn("Riot API 키", buf.getvalue())
            self.assertFalse(os.path.exists(os.path.join(td, "creds.json")))


class RiotGet429Test(unittest.TestCase):
    @staticmethod
    def _resp(status, retry_after=None):
        class R:
            def __init__(self):
                self.status_code = status
                self.headers = {} if retry_after is None else {"Retry-After": str(retry_after)}

            def json(self):
                return {}
        return R()

    def test_429_waits_retry_after_then_succeeds(self):
        seq = [self._resp(429, 12), self._resp(429, 12), self._resp(200)]
        sleeps = []
        with mock.patch("requests.get", side_effect=seq) as m:
            r = S.riot_get("https://x", {}, sleep=sleeps.append)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(m.call_count, 3)
        self.assertEqual(sleeps, [12.5, 12.5], "Retry-After 만큼 기다렸다 다시 보낸다")

    def test_429_gives_up_returning_429_after_max_retries(self):
        seq = [self._resp(429, 5) for _ in range(5)]
        sleeps = []
        with mock.patch("requests.get", side_effect=seq):
            r = S.riot_get("https://x", {}, sleep=sleeps.append, max_429=2)
        self.assertEqual(r.status_code, 429)
        self.assertEqual(len(sleeps), 2)

    def test_round_wait_budget_exhausted_returns_429(self):
        st = {"left": 5.0, "count": 0}
        with mock.patch("requests.get", return_value=self._resp(429, 20)):
            r = S.riot_get("https://x", {}, sleep=lambda s: None, wait_state=st)
        self.assertEqual(r.status_code, 429)
        self.assertEqual(st["count"], 0, "회차 대기 한도를 넘기면 기다리지 않고 429 를 돌려준다")

    def test_make_get_retries_through_429_and_keeps_key_in_header_only(self):
        seq = [self._resp(429, 2), self._resp(200)]
        with mock.patch("requests.get", side_effect=seq) as m:
            get = S.make_get("RGAPI-header-only", sleep=lambda s: None)
            r = get("https://x")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(m.call_count, 2)
        for c in m.call_args_list:
            self.assertEqual(c.kwargs["headers"], {"X-Riot-Token": "RGAPI-header-only"})
            self.assertNotIn("RGAPI-header-only", c.args[0])


class WorkflowSpecTest(unittest.TestCase):
    WF = os.path.join(ROOT, ".github", "workflows", "ahri-rank-sync.yml")

    def _src(self):
        with open(self.WF, "r", encoding="utf-8") as f:
            return f.read()

    def test_schedule_and_manual_dispatch(self):
        s = self._src()
        self.assertIn("cron: '0 * * * *'", s)
        self.assertIn("workflow_dispatch:", s)
        self.assertIn("default: '400'", s)

    def test_secrets_used_and_temp_files_cleaned(self):
        s = self._src()
        self.assertIn("secrets.CREDENTIALS_JSON_B64", s)
        self.assertIn("secrets.APP_SECRETS_B64", s)
        self.assertIn("python3 tooling/ahri_rank_sync.py", s)
        self.assertIn("if: always()", s)
        self.assertIn("rm -f creds.json app_secrets.py", s)

    def test_targets_input_passed_safely_via_env(self):
        s = self._src()
        self.assertIn("targets:", s)
        self.assertIn("required: false", s)
        self.assertIn("default: ''", s)
        self.assertIn("TARGETS: ${{ github.event.inputs.targets }}", s)
        self.assertIn('if [ -n "$TARGETS" ]; then', s)
        self.assertIn('python3 tooling/ahri_rank_sync.py --targets "$TARGETS"', s)
        self.assertIn("else\n            python3 tooling/ahri_rank_sync.py\n", s)
        self.assertNotIn('--targets "${{', s)

    def test_workflow_yaml_parses_with_targets_input(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML 없음")
        with open(self.WF, "r", encoding="utf-8") as f:
            doc = yaml.safe_load(f)
        on = doc.get("on", doc.get(True))   # PyYAML 1.1 은 on 을 True 로 읽는다
        self.assertIsInstance(on, dict)
        inputs = on["workflow_dispatch"]["inputs"]
        self.assertIn("targets", inputs)
        self.assertEqual(inputs["targets"]["required"], False)
        self.assertEqual(inputs["targets"]["default"], "")
        sync = [st for st in doc["jobs"]["sync"]["steps"] if st.get("name") == "Sync AHRI_RANK100"][0]
        self.assertEqual(sync["env"]["TARGETS"], "${{ github.event.inputs.targets }}")
        self.assertIn('--targets "$TARGETS"', sync["run"])
        self.assertNotIn("${{ github.event.inputs.targets }}", sync["run"])


if __name__ == "__main__":
    unittest.main()
