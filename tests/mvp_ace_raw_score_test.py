# -*- coding: utf-8 -*-
"""🏆 [v83.93] MVP·ACE 가 원래 기준(AI점수 원점수 1등)인지 재는 회귀 시험.

v83.91 에서 포지션 Z-score 로 바꿨던 선정을 v83.93 에서 되돌렸다(사장님: "mvp ace 평가기준 패치했던거 롤백하자").
되돌린 뒤에도 선정 규칙이 흔들리지 않게 고정한다.

재는 것
  ① MVP — 이긴 팀의 **AI점수 원점수 최댓값**. (픽스처는 'Z로 뽑으면 서폿, 원점수로 뽑으면 원딜'로 갈리는 판)
  ② ACE — 진 팀의 **AI점수 원점수 최댓값**.
  ③ 팀 경계 — MVP 는 이긴 팀, ACE 는 진 팀에서만.
  ④ 칼바람·역할 미상 — 같은 규칙(원점수 1등).
  ⑤ 기록값 — 리포트에 남는 AI점수는 원점수 그대로.
  ⑥ 역적 — 손대지 않은 원점수 '맞상대 격차' 산식 그대로.
  ⑦ Z-score 장치가 남아 있지 않다(ROLE_SCORE_* · role_z_score · pick_award · refresh_role_score_stats).

합성 판(가짜 닉네임·PUUID)만 쓴다 — 실제 시트·닉네임은 저장소에 올리지 않는다.
  python3 tests/mvp_ace_raw_score_test.py        (창·네트워크 없이 실행)
"""
import os
import statistics
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from _analyzer_headless import load_analyzer  # noqa: E402

S = load_analyzer()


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
        p = {"participantId": i + 1, "teamId": 100, "championId": 100 + i, "stats": st}
        if role not in drop_pos: p["teamPosition"] = role
        parts.append(p)
        idents.append({"participantId": i + 1, "player": {"puuid": pu, "gameName": name}})
        bp.append({"puuid": pu, "name": name})
    for i, (role, name, st) in enumerate(red):
        pu = f"pu-red-{i}"
        p = {"participantId": i + 6, "teamId": 200, "championId": 200 + i, "stats": st}
        if role not in drop_pos: p["teamPosition"] = role
        parts.append(p)
        idents.append({"participantId": i + 6, "player": {"puuid": pu, "gameName": name}})
        rp.append({"puuid": pu, "name": name})
    md = {"gameLength": length,
          "teams": [{"teamId": 100, "isWinningTeam": True}, {"teamId": 200, "isWinningTeam": False}],
          "participants": parts, "participantIdentities": idents}
    return md, bp, rp


# ── 픽스처: 원점수 1등과 '포지션 Z 1등'이 갈리는 판 ─────────────────────────────────────
#   이긴 팀 — 원점수 1등은 원딜(점수 최고). Z 로 뽑으면 서폿이 뽑히던 모양(서폿 눈금이 낮아 상대적으로 높다).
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

# 진 팀 — 원점수 1등은 정글. Z 로 뽑으면 탑이 뽑히던 모양.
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

# 역적 확인용: 다들 잘한 판에 한 명만 전멸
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
        "achieves": out[0], "mvp": out[1], "mvp_tid": out[3], "ace": out[4], "ace_tid": out[6],
        "troll": out[7], "score": out[11],
    }


def raw_argmax(res, side):
    cands = [f"pu-{side}-{i}" for i in range(5)]
    return max(cands, key=lambda pu: res["score"][pu])


class SelectionTest(unittest.TestCase):
    """①②③④⑤ MVP·ACE 는 원점수 1등."""

    @classmethod
    def setUpClass(cls):
        cls.res = parse()

    def test_mvp_is_raw_max_of_winning_team(self):
        self.assertEqual(self.res["mvp"], raw_argmax(self.res, "blue"), "MVP 는 이긴 팀 AI점수 1등")
        self.assertEqual(self.res["mvp"], "pu-blue-3")                 # 원딜
        self.assertEqual(self.res["score"]["pu-blue-3"], max(self.res["score"][f"pu-blue-{i}"] for i in range(5)))

    def test_ace_is_raw_max_of_losing_team(self):
        self.assertEqual(self.res["ace"], raw_argmax(self.res, "red"), "ACE 는 진 팀 AI점수 1등")
        self.assertEqual(self.res["ace"], "pu-red-1")                  # 정글

    def test_fixture_actually_separates_old_z_rule(self):
        """픽스처가 '서폿·탑이 뽑히던 판'이라는 걸 확인 — 안 갈리면 이 시험이 아무것도 재지 못한다."""
        self.assertLess(self.res["score"]["pu-blue-4"], self.res["score"]["pu-blue-3"])   # 서폿 < 원딜
        self.assertLess(self.res["score"]["pu-red-0"], self.res["score"]["pu-red-1"])     # 탑 < 정글
        self.assertNotEqual(self.res["mvp"], "pu-blue-4")
        self.assertNotEqual(self.res["ace"], "pu-red-0")

    def test_mvp_from_winner_ace_from_loser(self):
        self.assertEqual(self.res["mvp_tid"], 100)
        self.assertEqual(self.res["ace_tid"], 200)
        self.assertIn("[MVP] 원딜님", self.res["achieves"][0])
        self.assertIn("[ACE] 레드정글", self.res["achieves"][0])

    def test_report_keeps_raw_ai_score(self):
        line = [ln for ln in self.res["achieves"][0].splitlines() if "[MVP]" in ln][0]
        self.assertIn(f"AI점수 {self.res['score']['pu-blue-3']:.1f}점", line)
        self.assertGreater(self.res["score"]["pu-blue-3"], 20.0)
        self.assertLess(self.res["score"]["pu-blue-3"], 45.0)

    def test_aram_uses_the_same_rule(self):
        res = parse(is_aram=True)
        self.assertEqual(res["mvp"], raw_argmax(res, "blue"))
        self.assertEqual(res["ace"], raw_argmax(res, "red"))

    def test_unknown_positions_use_the_same_rule(self):
        res = parse(drop_pos=("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"))
        self.assertEqual(res["mvp"], raw_argmax(res, "blue"))
        self.assertEqual(res["ace"], raw_argmax(res, "red"))

    def test_one_unknown_position_changes_nothing(self):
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
        sc = res["score"]
        pool = [f"pu-blue-{i}" for i in range(5)] + [f"pu-red-{i}" for i in range(5)]
        avg = sum(sc[p] for p in pool) / len(pool)
        best, gap = None, None
        for i in range(5):
            pu = f"pu-red-{i}"
            opp = [sc[f"pu-blue-{i}"]]        # 맞상대 — 두 팀 모두 탑·정글·미드·원딜·서폿 순서
            g = min(max(opp), avg) - sc[pu]
            if gap is None or g > gap: best, gap = pu, g
        self.assertEqual(best, res["troll"], "역적은 원점수 맞상대 격차 1등")
        sd = statistics.pstdev([sc[p] for p in pool])
        worst = min((p for p in pool if p not in (res["mvp"], res["ace"])), key=lambda p: sc[p])
        self.assertLess(sc[worst], avg - max(18.0, 1.5 * sd))
        self.assertEqual(worst, res["troll"])

    def test_mvp_ace_still_raw_max(self):
        self.assertEqual(self.res["mvp"], raw_argmax(self.res, "blue"))
        self.assertEqual(self.res["ace"], raw_argmax(self.res, "red"))


class RolledBackMachineryTest(unittest.TestCase):
    """⑦ v83.91 의 Z-score 장치가 남아 있지 않다."""

    def test_zscore_helpers_are_gone(self):
        for name in ("ROLE_SCORE_PRIOR", "ROLE_SCORE_STATS", "role_z_score", "pick_award",
                     "refresh_role_score_stats", "_ROLE_SCORE_LOCK"):
            self.assertFalse(hasattr(S, name), f"{name} 이 아직 남아 있다 — 롤백이 덜 됐다")

    def test_version_is_at_least_83_93(self):
        """롤백(v83.93) 이후 버전이 유지되는지만 본다 — 릴리스마다 올라가므로 고정값 비교는 하지 않는다."""
        self.assertGreaterEqual(tuple(int(x) for x in S.CURRENT_VERSION.split(".")), (83, 93))


if __name__ == "__main__":
    unittest.main(verbosity=2)
