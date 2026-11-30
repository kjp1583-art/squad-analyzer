# -*- coding: utf-8 -*-
"""🎯 [v83.91] MVP·ACE 포지션 Z-score 정규화 회귀 테스트.

재는 것
  ① 기준값 — ROLE_SCORE_PRIOR 가 실측(최근 3개월 1,416판) 포지션별 평균·표준편차와 같다.
  ② MVP — AI점수 원점수 1등이 아니라 '포지션 Z-score 1등'이 뽑힌다(원점수 1등과 실제로 갈리는 판으로 확인).
  ③ ACE — 진 팀에서 같은 규칙. MVP/ACE 가 각각 이긴 팀·진 팀에서만 나오는 것도 그대로.
  ④ 칼바람·역할 미상 — 기존 절대 AI점수 폴백(한 판에서 Z와 원점수를 섞어 비교하지 않는다).
  ⑤ 기록값 불변 — 리포트·시트에 남는 'AI점수'는 원점수 그대로(Z 로 바뀌지 않는다).
  ⑥ 역적 — 손대지 않은 원점수 '맞상대 격차' 산식 그대로.
  ⑦ 기준 동적 갱신 — 시트 최근 판이 충분하면 갱신, 표본이 모자라거나 오래된 판뿐이면 실측 상수 유지.

   python3 tests/mvp_ace_role_zscore_test.py        (창·네트워크 없이 실행)
"""
import copy
import os
import statistics
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from _analyzer_headless import load_analyzer  # noqa: E402

S = load_analyzer()
PRIOR = copy.deepcopy(S.ROLE_SCORE_STATS)


def _stats(**kw):
    base = dict(kills=0, deaths=0, assists=0, totalDamageDealtToChampions=0, totalDamageTaken=0,
                pentaKills=0, visionScore=0, champLevel=18, goldEarned=12000,
                totalHealOnTeammates=0, totalDamageShieldedOnTeammates=0, totalMinionsKilled=0,
                neutralMinionsKilled=0, turretKills=0, damageDealtToObjectives=0,
                visionWardsBoughtInGame=0, wardsPlaced=0, wardsKilled=0, dragonKills=0, baronKills=0)
    base.update(kw)
    return base


def build_match(blue, red, length=1800, drop_pos=()):
    """blue/red: [(포지션, 소환사명, stats)] → EOG 모양 match_data + 양 팀 로스터."""
    parts, idents, bp, rp = [], [], [], []
    for i, (role, name, st) in enumerate(blue):
        pu = f"pu-blue-{i}"
        p = {"participantId": i + 1, "teamId": 100,
             "championId": 100 + i, "stats": st}
        if role not in drop_pos: p["teamPosition"] = role
        parts.append(p)
        idents.append({"participantId": i + 1, "player": {"puuid": pu, "gameName": name}})
        bp.append({"puuid": pu, "name": name})
    for i, (role, name, st) in enumerate(red):
        pu = f"pu-red-{i}"
        p = {"participantId": i + 6, "teamId": 200,
             "championId": 200 + i, "stats": st}
        if role not in drop_pos: p["teamPosition"] = role
        parts.append(p)
        idents.append({"participantId": i + 6, "player": {"puuid": pu, "gameName": name}})
        rp.append({"puuid": pu, "name": name})
    md = {"gameLength": length,
          "teams": [{"teamId": 100, "isWinningTeam": True}, {"teamId": 200, "isWinningTeam": False}],
          "participants": parts, "participantIdentities": idents}
    return md, bp, rp


def roles_of(blue, red):
    """puuid → 포지션(영문) 맵."""
    out = {}
    for lst, side in ((blue, "blue"), (red, "red")):
        for i, (role, _n, _st) in enumerate(lst):
            out[f"pu-{side}-{i}"] = role
    return out


# ── 픽스처: '역대급 서폿 판' + '평범하게 잘한 원딜 판' — 원점수 1등 ≠ Z 1등 ─────────────────
BLUE = [
    ("TOP", "탑님", _stats(kills=6, deaths=5, assists=8, totalDamageDealtToChampions=22000,
                           totalDamageTaken=40000, visionScore=25, totalMinionsKilled=210,
                           neutralMinionsKilled=10, turretKills=3, damageDealtToObjectives=8000)),
    ("JUNGLE", "정글님", _stats(kills=8, deaths=4, assists=12, totalDamageDealtToChampions=25000,
                                totalDamageTaken=45000, visionScore=35, totalMinionsKilled=150,
                                neutralMinionsKilled=45, turretKills=2, damageDealtToObjectives=12000)),
    ("MIDDLE", "미드님", _stats(kills=7, deaths=5, assists=9, totalDamageDealtToChampions=30000,
                                totalDamageTaken=30000, visionScore=28, totalMinionsKilled=245,
                                neutralMinionsKilled=8, turretKills=2)),
    ("BOTTOM", "원딜님", _stats(kills=10, deaths=4, assists=6, totalDamageDealtToChampions=34000,
                                totalDamageTaken=23000, visionScore=20, totalMinionsKilled=290,
                                neutralMinionsKilled=6, turretKills=5)),
    ("UTILITY", "서폿님", _stats(kills=1, deaths=4, assists=21, totalDamageDealtToChampions=11000,
                                 totalDamageTaken=26000, visionScore=82, totalHealOnTeammates=11000,
                                 totalDamageShieldedOnTeammates=4500, visionWardsBoughtInGame=8,
                                 wardsPlaced=28, totalMinionsKilled=40)),
]

# 진 팀: 원점수 1등은 정글(34.4)이지만 Z 1등은 탑(1.177) — 탑 평균이 낮아 상대적으로 더 잘한 판
RED = [
    ("TOP", "레드탑", _stats(kills=7, deaths=4, assists=6, totalDamageDealtToChampions=24000,
                             totalDamageTaken=48000, visionScore=30, totalMinionsKilled=225,
                             neutralMinionsKilled=8, turretKills=4, damageDealtToObjectives=9000)),
    ("JUNGLE", "레드정글", _stats(kills=9, deaths=5, assists=9, totalDamageDealtToChampions=26000,
                                  totalDamageTaken=46000, visionScore=34, totalMinionsKilled=160,
                                  neutralMinionsKilled=38, turretKills=3, damageDealtToObjectives=10000)),
    ("MIDDLE", "레드미드", _stats(kills=3, deaths=7, assists=6, totalDamageDealtToChampions=21000,
                                  totalDamageTaken=26000, visionScore=22, totalMinionsKilled=190,
                                  neutralMinionsKilled=4)),
    ("BOTTOM", "레드원딜", _stats(kills=4, deaths=8, assists=4, totalDamageDealtToChampions=22000,
                                  totalDamageTaken=21000, visionScore=18, totalMinionsKilled=230,
                                  neutralMinionsKilled=4)),
    ("UTILITY", "레드서폿", _stats(kills=0, deaths=9, assists=9, totalDamageDealtToChampions=9000,
                                  totalDamageTaken=24000, visionScore=48, totalHealOnTeammates=5000,
                                  visionWardsBoughtInGame=5, wardsPlaced=18, totalMinionsKilled=30)),
]

# 역적 확인용: 다들 잘한 판에 한 명만 전멸(포지션 격차 ≥ 38점)
RED_TROLL = [
    ("TOP", "레드탑", _stats(kills=7, deaths=4, assists=6, totalDamageDealtToChampions=24000,
                             totalDamageTaken=48000, visionScore=30, totalMinionsKilled=225,
                             neutralMinionsKilled=8, turretKills=4, damageDealtToObjectives=9000)),
    ("JUNGLE", "레드정글", _stats(kills=9, deaths=5, assists=9, totalDamageDealtToChampions=26000,
                                  totalDamageTaken=46000, visionScore=34, totalMinionsKilled=160,
                                  neutralMinionsKilled=38, turretKills=3, damageDealtToObjectives=10000)),
    ("MIDDLE", "레드미드", _stats(kills=8, deaths=5, assists=7, totalDamageDealtToChampions=29000,
                                  totalDamageTaken=28000, visionScore=26, totalMinionsKilled=240,
                                  neutralMinionsKilled=6, turretKills=1)),
    ("BOTTOM", "레드원딜", _stats(kills=9, deaths=5, assists=6, totalDamageDealtToChampions=31000,
                                  totalDamageTaken=22000, visionScore=20, totalMinionsKilled=280,
                                  neutralMinionsKilled=5, turretKills=3)),
    ("UTILITY", "레드서폿", _stats(kills=0, deaths=18, assists=2, totalDamageDealtToChampions=3000,
                                  totalDamageTaken=25000, visionScore=10, totalHealOnTeammates=500,
                                  visionWardsBoughtInGame=0, wardsPlaced=2, totalMinionsKilled=20)),
]


def parse(blue=BLUE, red=RED, is_aram=False, drop_pos=()):
    md, bp, rp = build_match(blue, red, drop_pos=drop_pos)
    out = S.parse_endgame_achievements(md, {}, {}, bp, rp, is_aram=is_aram)
    return {
        "achieves": out[0], "mvp": out[1], "ace": out[4], "troll": out[7],
        "mvp_tid": out[3], "ace_tid": out[6], "score": out[11],
        "roles": roles_of(blue, red),
    }


def z_of(res, pu):
    return S.role_z_score(res["score"][pu], res["roles"][pu])


def raw_argmax(res, side):
    cands = [f"pu-{side}-{i}" for i in range(5)]
    return max(cands, key=lambda pu: res["score"][pu])


def z_argmax(res, side):
    cands = [f"pu-{side}-{i}" for i in range(5)]
    return max(cands, key=lambda pu: z_of(res, pu))


class PriorTest(unittest.TestCase):
    """① 실측 기준값."""

    MEASURED = {"TOP": (22.27, 8.35), "JUNGLE": (26.03, 9.31), "MIDDLE": (22.92, 9.68),
                "BOTTOM": (25.20, 10.82), "UTILITY": (22.99, 7.87)}

    def setUp(self):
        self._snap = copy.deepcopy(S.ROLE_SCORE_STATS)
        with S._ROLE_SCORE_LOCK:
            S.ROLE_SCORE_STATS.clear()
            S.ROLE_SCORE_STATS.update({r: {"mu": m, "sd": s, "n": 0} for r, (m, s) in S.ROLE_SCORE_PRIOR.items()})

    def tearDown(self):
        with S._ROLE_SCORE_LOCK:
            S.ROLE_SCORE_STATS.clear()
            S.ROLE_SCORE_STATS.update(self._snap)

    def test_prior_is_the_measured_distribution(self):
        self.assertEqual(S.ROLE_SCORE_PRIOR, self.MEASURED, "실측 1,416판 포지션별 평균·표준편차와 달라졌다")

    def test_z_is_standardized_per_role(self):
        mu, sd = S.ROLE_SCORE_PRIOR["BOTTOM"]
        self.assertAlmostEqual(S.role_z_score(mu + sd, "BOTTOM"), 1.0, places=6)
        self.assertAlmostEqual(S.role_z_score(mu - 2 * sd, "BOTTOM"), -2.0, places=6)
        # 한글 포지션도 같은 기준(시트 포지션 폴백 경로)
        self.assertAlmostEqual(S.role_z_score(S.ROLE_SCORE_PRIOR["UTILITY"][0], "서폿"), 0.0, places=6)

    def test_same_score_ranks_differently_by_role(self):
        """같은 30점이라도 서폿은 잘한 판(+0.89σ), 원딜은 평범(+0.44σ) — 라인 눈금 차이를 없앤다."""
        self.assertGreater(S.role_z_score(30.0, "UTILITY"), S.role_z_score(30.0, "BOTTOM"))

    def test_unknown_role_has_no_z(self):
        for bad in (None, "", "NONE", "🏹", "선택안함"):
            self.assertIsNone(S.role_z_score(30.0, bad), f"역할 '{bad}' 은 Z 없이 원점수 폴백이어야 한다")


class SelectionTest(unittest.TestCase):
    """②③④⑤ MVP·ACE 선정 규칙."""

    @classmethod
    def setUpClass(cls):
        cls.res = parse()

    def test_mvp_is_position_z_max_not_raw_max(self):
        self.assertEqual(self.res["mvp"], "pu-blue-4", "MVP 는 포지션 Z 1등(서폿)이어야 한다")
        # 픽스처가 실제로 갈리는 판인지(원점수 1등 = 원딜) 확인 — 안 갈리면 이 시험은 아무것도 재지 못한다
        self.assertEqual(raw_argmax(self.res, "blue"), "pu-blue-3")
        self.assertNotEqual(self.res["mvp"], raw_argmax(self.res, "blue"))
        self.assertLess(self.res["score"]["pu-blue-4"], self.res["score"]["pu-blue-3"])
        self.assertAlmostEqual(z_of(self.res, self.res["mvp"]), z_of(self.res, z_argmax(self.res, "blue")), places=9)

    def test_ace_is_position_z_max_of_losing_team(self):
        self.assertEqual(self.res["ace"], "pu-red-0", "ACE 는 진 팀의 포지션 Z 1등(탑)이어야 한다")
        self.assertEqual(raw_argmax(self.res, "red"), "pu-red-1", "원점수 1등은 정글 — 규칙이 바뀌었음을 확인")
        self.assertNotEqual(self.res["ace"], raw_argmax(self.res, "red"))

    def test_mvp_from_winner_ace_from_loser(self):
        self.assertEqual(self.res["mvp_tid"], 100)
        self.assertEqual(self.res["ace_tid"], 200)
        self.assertIn("[MVP] 서폿님", self.res["achieves"][0])
        self.assertIn("[ACE] 레드탑", self.res["achieves"][0])

    def test_report_keeps_raw_ai_score(self):
        """⑤ 리포트·시트에 남는 AI점수는 원점수 그대로 — Z 로 갈아치우지 않는다."""
        line = [ln for ln in self.res["achieves"][0].splitlines() if "[MVP]" in ln][0]
        self.assertIn(f"AI점수 {self.res['score']['pu-blue-4']:.1f}점", line)
        # 원점수가 30점대(기존 눈금)이고 Z(−3~3)가 아니다
        self.assertGreater(self.res["score"]["pu-blue-4"], 20.0)
        self.assertLess(self.res["score"]["pu-blue-4"], 45.0)

    def test_aram_uses_absolute_score(self):
        res = parse(is_aram=True)
        self.assertEqual(res["mvp"], raw_argmax(res, "blue"), "칼바람은 포지션 개념이 없어 원점수 1등")
        self.assertEqual(res["ace"], raw_argmax(res, "red"))

    def test_all_unknown_roles_use_absolute_score(self):
        res = parse(drop_pos=("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"))
        self.assertEqual(res["mvp"], raw_argmax(res, "blue"), "역할을 모르면 원점수 1등(구 동작 그대로)")
        self.assertEqual(res["ace"], raw_argmax(res, "red"))

    def test_one_unknown_role_falls_back_for_the_whole_pool(self):
        """Z 와 원점수를 한 판에서 섞어 비교하면 원점수가 무조건 이긴다 — 섞이면 팀 전체를 원점수로."""
        res = parse(drop_pos=("JUNGLE",))
        self.assertEqual(res["mvp"], raw_argmax(res, "blue"))
        self.assertEqual(res["ace"], raw_argmax(res, "red"))


class TrollRuleTest(unittest.TestCase):
    """⑥ 역적은 손대지 않은 원점수 맞상대 격차 산식."""

    @classmethod
    def setUpClass(cls):
        cls.res = parse(red=RED_TROLL)

    def test_troll_is_raw_role_deficit(self):
        res = self.res
        self.assertEqual(res["troll"], "pu-red-4", "역적은 18데스로 말아먹은 진 팀 서폿")
        self.assertIn("[역적] 레드서폿", res["achieves"][0])
        # 같은 산식을 독립적으로 다시 계산 — 진 팀에서 '맞상대(Z 아님, 원점수) 격차' 최대
        sc = res["score"]
        pool = [f"pu-blue-{i}" for i in range(5)] + [f"pu-red-{i}" for i in range(5)]
        avg = sum(sc[p] for p in pool) / len(pool)
        best, gap = None, None
        for i in range(5):
            pu, role = f"pu-red-{i}", res["roles"][f"pu-red-{i}"]
            if pu in (res["mvp"], res["ace"]): continue
            opp = [sc[f"pu-blue-{j}"] for j in range(5) if res["roles"][f"pu-blue-{j}"] == role]
            if not opp: continue
            g = min(max(opp), avg) - sc[pu]
            if gap is None or g > gap: best, gap = pu, g
        self.assertEqual(best, res["troll"], "역적은 원점수 맞상대 격차 1등")
        # 폴백 분기(평균−max(18,1.5σ))도 같은 사람을 가리킨다 — 두 분기가 엇갈리면 픽이 흔들린다
        sd = statistics.pstdev([sc[p] for p in pool])
        worst = min((p for p in pool if p not in (res["mvp"], res["ace"])), key=lambda p: sc[p])
        self.assertLess(sc[worst], avg - max(18.0, 1.5 * sd))
        self.assertEqual(worst, res["troll"])

    def test_troll_fixture_mvp_ace_also_follow_z(self):
        res = self.res
        self.assertEqual(res["mvp"], z_argmax(res, "blue"))
        self.assertEqual(res["ace"], z_argmax(res, "red"))


def _rows(n_per_role, mean_score, day_ago, sd=6.0, pos=("탑", "정글", "미드", "원딜", "서폿")):
    import datetime as _dt
    day = (_dt.datetime(2026, 11, 30) - _dt.timedelta(days=day_ago)).strftime("%Y-%m-%d")
    rows = [["게임ID", "포지션", "점수", "날짜"]]
    for i in range(n_per_role):
        for k, p in enumerate(pos):
            jitter = ((i * 7 + k * 13) % 21 - 10) / 10.0 * sd      # 결정적 분포(±sd)
            rows.append([f"KR_{i}_{k}", p, f"{mean_score + jitter:.1f}", f"{day} 21:{i % 60:02d}"])
    return rows


class RefreshTest(unittest.TestCase):
    """⑦ 시트 최근 판으로 기준 갱신 — 표본 부족·오래된 판이면 실측 상수 유지."""

    NOW = None

    def setUp(self):
        import datetime
        self._snap = copy.deepcopy(S.ROLE_SCORE_STATS)
        self.now = datetime.datetime(2026, 11, 30, 12, 0, 0)
        with S._ROLE_SCORE_LOCK:
            S.ROLE_SCORE_STATS.clear()
            S.ROLE_SCORE_STATS.update({r: {"mu": m, "sd": s, "n": 0} for r, (m, s) in S.ROLE_SCORE_PRIOR.items()})

    def tearDown(self):
        with S._ROLE_SCORE_LOCK:
            S.ROLE_SCORE_STATS.clear()
            S.ROLE_SCORE_STATS.update(self._snap)

    def test_small_sample_keeps_prior(self):
        rows = _rows(20, 32.0, 1)                      # 포지션당 20판 < 최소 200
        out = S.refresh_role_score_stats(rows, now=self.now)
        for role, (mu, sd, n) in out.items():
            self.assertEqual(n, 0, f"{role}: 표본 부족이면 갱신하지 않는다")
            self.assertEqual((mu, sd), S.ROLE_SCORE_PRIOR[role])

    def test_recent_sample_shifts_prior_toward_observed(self):
        rows = _rows(600, 32.0, 1)                     # 포지션당 600판, 최근
        out = S.refresh_role_score_stats(rows, now=self.now)
        mu, sd, n = out["BOTTOM"]
        self.assertEqual(n, 600)
        p_mu, p_sd = S.ROLE_SCORE_PRIOR["BOTTOM"]
        self.assertGreater(mu, p_mu, "최근 판이 더 높으면 기준선도 올라간다")
        self.assertLess(mu, 32.0, "실측 상수 쪽으로 수축한다(표본 600 · 사전 400 → 관측 60%만 반영)")
        obs = [float(r[2]) for r in rows[1:] if r[1] == "원딜"]
        self.assertAlmostEqual(mu, 0.6 * statistics.fmean(obs) + 0.4 * p_mu, places=1)
        self.assertGreater(sd, 0.0)
        # 이후 선정에도 새 기준이 쓰인다
        self.assertAlmostEqual(S.role_z_score(mu, "BOTTOM"), 0.0, places=6)

    def test_old_rows_are_ignored(self):
        rows = _rows(600, 32.0, 200)                   # 200일 전 판 → 최근 90일 밖
        out = S.refresh_role_score_stats(rows, now=self.now)
        for role, (mu, sd, n) in out.items():
            self.assertEqual(n, 0)
            self.assertEqual((mu, sd), S.ROLE_SCORE_PRIOR[role])

    def test_missing_columns_change_nothing(self):
        before = copy.deepcopy(S.ROLE_SCORE_STATS)
        out = S.refresh_role_score_stats([["게임ID", "소환사명"], ["KR_1", "누구"]], now=self.now)
        self.assertEqual(S.ROLE_SCORE_STATS, before)
        self.assertEqual(out["TOP"][0], S.ROLE_SCORE_PRIOR["TOP"][0])

    def test_broken_scores_and_unknown_positions_are_skipped(self):
        rows = [["게임ID", "포지션", "점수", "날짜"]]
        for i in range(900):
            rows.append([f"KR_{i}", "탑", "" if i % 3 == 0 else ("메롱" if i % 3 == 1 else "25"),
                         "2026-11-29 21:00"])
            rows.append([f"KR_{i}b", "선택안함", "40", "2026-11-29 21:00"])
        out = S.refresh_role_score_stats(rows, now=self.now)
        self.assertEqual(out["TOP"][2], 300, "숫자인 최근 행만 센다(900행 중 300행)")
        self.assertEqual(out["UTILITY"][2], 0, "포지션이 비었거나 이상하면 세지 않는다")

    def test_off_scale_score_column_keeps_prior(self):
        """'점수' 열이 다른 눈금(0~100 점수 칩 등)으로 들어와도 순위 기준을 오염시키지 않는다."""
        rows = _rows(600, 75.0, 1)                     # 실측 기준(22~26)과 12점 넘게 다름
        out = S.refresh_role_score_stats(rows, now=self.now)
        for role, (mu, sd, n) in out.items():
            self.assertEqual(n, 0, f"{role}: 눈금이 다르면 갱신하지 않는다")
            self.assertEqual((mu, sd), S.ROLE_SCORE_PRIOR[role])


if __name__ == "__main__":
    unittest.main(verbosity=2)
