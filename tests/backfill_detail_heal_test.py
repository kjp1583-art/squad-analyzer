# -*- coding: utf-8 -*-
"""🩹 [2026-12-02] 전적 상세(아이템·룬·스펠·지표) 누락 자가복구 회귀 테스트.

재는 것
  ① 상세 누락 판 감지 — 아이템/주룬/보조룬/스펠/지표가 빈 행을 잡고, 다 찬 행은 건너뛴다.
     (14칸짜리 옛 행처럼 열 자체가 없는 행도 '누락'으로 잡힌다.)
  ② 날짜 파싱 — '2026-12-01 21:32' 과 시각 없는 '2026-12-01' 둘 다 받는다(시각 없는 판이
     예전엔 통째로 건너뛰어져 백필이 안 됐다).
  ③ 지표 팩 — 라이브 EOG 와 같은 순서·키(g·cs·m·kp·vs·cw·wp·wk·op·tk·dt·hs·dr·br)로 만든다.
  ④ 상세를 메울 때 결과·평가·KDA 같은 '이미 정해진 값'을 덮지 않는 흐름인지(코드 계약 검사).

    python3 tests/backfill_detail_heal_test.py      (창·네트워크 없이 실행)
"""
import os
import re
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from _analyzer_headless import load_analyzer  # noqa: E402

S = load_analyzer()

HEAD = ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "밴", "결과",
        "매치평가", "패치버전", "KDA", "점수", "딜량", "아이템", "주룬", "보조룬", "스펠", "지표"]
I = {c: i for i, c in enumerate(HEAD)}
DETAIL = [I["아이템"], I["주룬"], I["보조룬"], I["스펠"], I["지표"]]


def _row(**kw):
    r = [""] * len(HEAD)
    for k, v in kw.items():
        r[I[k]] = v
    return r


class DetailGapTest(unittest.TestCase):
    def test_full_row_has_no_gap(self):
        r = _row(아이템="3031|3006|6676", 주룬="8008|8000", 보조룬="8200", 스펠="4|14", 지표="g12000|cs200")
        self.assertEqual(S._bf_detail_gaps(r, DETAIL), [])

    def test_empty_detail_columns_are_reported(self):
        r = _row(게임ID="#8481265550", 날짜="2026-12-01 21:32", 결과="승리", 아이템="", 주룬="", 보조룬="",
                 스펠="", 지표="")
        self.assertEqual(S._bf_detail_gaps(r, DETAIL), DETAIL)

    def test_partial_gap_only_reports_missing(self):
        r = _row(아이템="3031|3006", 주룬="8008|8000", 보조룬="8200", 스펠="", 지표="g1|cs2")
        self.assertEqual(S._bf_detail_gaps(r, DETAIL), [I["스펠"]])

    def test_short_legacy_row_counts_every_missing_column(self):
        # 14칸짜리 옛 행 — 아이템/주룬/보조룬/스펠/지표 칸 자체가 없다
        r = ["#8481265550", "2026-12-01", "일단즐겨#아님말고", "pu", "블루팀", "미드", "녹턴", "아리",
             "승리", "평가 없음", "v16.23", "7/9/9", "10.5", "22930"]
        self.assertEqual(S._bf_detail_gaps(r, DETAIL), DETAIL)


class StampTest(unittest.TestCase):
    def test_with_time(self):
        ep = S._bf_parse_stamp("2026-12-01 21:32")
        self.assertEqual(time.strftime("%Y-%m-%d %H:%M", time.localtime(ep)), "2026-12-01 21:32")

    def test_date_only(self):
        ep = S._bf_parse_stamp("2026-12-01")
        self.assertEqual(time.strftime("%Y-%m-%d", time.localtime(ep)), "2026-12-01")

    def test_garbage(self):
        self.assertIsNone(S._bf_parse_stamp(""))
        self.assertIsNone(S._bf_parse_stamp("기록 대기"))

    def test_date_only_flag(self):
        self.assertTrue(S._bf_date_only("2026-12-01"))
        self.assertFalse(S._bf_date_only("2026-12-01 21:32"))
        self.assertFalse(S._bf_date_only(""))


class MetricsPackTest(unittest.TestCase):
    P = {"kills": 7, "deaths": 9, "assists": 9, "goldEarned": 10555, "totalMinionsKilled": 190,
         "neutralMinionsKilled": 16, "visionScore": 17, "visionWardsBoughtInGame": 2,
         "wardsPlaced": 8, "wardsKilled": 5, "turretKills": 1, "totalDamageTaken": 19142,
         "totalHealOnTeammates": 0, "totalDamageShieldedOnTeammates": 0,
         "dragonKills": 3, "baronKills": 1}

    def test_pack_matches_live_format(self):
        got = S._bf_metrics_pack(self.P, team_kills=25, team_obj=4, mins=25.6)
        self.assertEqual(got, "g10555|cs206|m25.6|kp64|vs17|cw2|wp8|wk5|op100|tk1|dt19142|hs0|dr3|br1")

    def test_key_order_is_the_live_one(self):
        keys = [re.match(r"[a-z]+", p).group(0) for p in S._bf_metrics_pack(
            self.P, team_kills=25, team_obj=4, mins=25.6).split("|")]
        self.assertEqual(keys, ["g", "cs", "m", "kp", "vs", "cw", "wp", "wk", "op", "tk", "dt", "hs", "dr", "br"])

    def test_no_division_by_zero(self):
        got = S._bf_metrics_pack(self.P, team_kills=0, team_obj=0, mins=0.0)
        self.assertIn("|kp0|", got)
        self.assertNotIn("|op", got)   # 팀 오브젝트 수를 모르면 op 는 넣지 않는다
        self.assertNotIn("|m", got)    # 게임 길이를 모르면 m 은 넣지 않는다


class ContractTest(unittest.TestCase):
    """코드 계약 — 같은 사고가 다시 코드에서 만들어지지 않는지."""

    def setUp(self):
        with open(os.path.join(ROOT, "desktop", "squad_analyzer.py"), encoding="utf-8") as f:
            self.src = f.read()

    def test_fallback_header_covers_detail_columns(self):
        m = re.search(r'headers_row = list\(sheet_data_fresh\[0\]\) if sheet_data_fresh else \[([^\]]+)\]', self.src)
        self.assertIsNotNone(m, "시작 기록의 헤더 폴백을 찾지 못함")
        cols = [c.strip().strip('"') for c in m.group(1).split(",")]
        for need in ("게임ID", "날짜", "아이템", "주룬", "보조룬", "스펠", "지표"):
            self.assertIn(need, cols, f"헤더 폴백에 '{need}' 가 없다 — 상세 칸이 없는 행이 다시 만들어진다")

    def test_finalize_does_not_blank_detail(self):
        # 아이템·지표를 빈 값으로 덮어쓰면 부분 EOG 판에서 상세가 지워진다
        self.assertNotIn('value=_iv if _iv else ""', self.src)
        self.assertNotIn("value=_mv)\n", self.src)

    def test_detail_sweeper_reads_date_only_rows(self):
        self.assertIn("_bf_parse_stamp", self.src)
        self.assertIn("BF_DETAIL_DAYS", self.src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
