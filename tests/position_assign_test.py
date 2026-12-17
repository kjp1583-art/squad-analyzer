"""포지션 오기록 회귀 시험 — 5×5 점수표 120순열 전역 배정 (T8-S2 · 2026-12-17 회의 세션 15).

정답 기준: tests/fixtures/position_fix_samples.json = aichat-data design/position-fix-samples.json (피클 T8-S1,
실제 시트 14판·28팀·140명 수동 라벨). 시트 접속·네트워크 없이 돈다.

    python3 tests/position_assign_test.py          # 시험
    python3 tests/position_assign_test.py --report # 사람이 읽는 판별 표(판마다 기록→배정·확신·근거)

'모호' 규칙(샘플 문서 「UNKNOWN 규칙」): alternatives 가 있는 12명은 대안 쪽을 골라도 오답이 아니다. 같은 판에서
그 사람과 **자리를 맞바꾼** 상대도 같은 모호 쌍으로 본다(S02 블루 올라프↔오른 — 샘플 메모 「탑/미드 두 자리가 서로
뒤집힌 쌍」). 그 밖의 불일치는 전부 실패다.
"""
import json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "desktop"))
sys.path.insert(0, HERE)
import position_assign as PA  # noqa: E402
import tempfile
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="t8_")   # 분석기 로그·설정을 저장소 밖으로

FIX = os.path.join(HERE, "fixtures", "position_fix_samples.json")
CODE = {"TOP": "TOP", "JUNGLE": "JUNGLE", "MID": "MIDDLE", "ADC": "BOTTOM", "SUPPORT": "UTILITY", "UNKNOWN": ""}
SIG = PA.Signals.default()


def load():
    with open(FIX, encoding="utf-8") as f:
        return json.load(f)["samples"]


def feats(p):
    return {"champion": p["champion"], "spells": p["spells"]["raw"], "items": [i["id"] for i in p["items"]],
            "cs": p["metrics"].get("cs"), "minutes": p["metrics"].get("minutes"),
            "recorded": CODE.get(p["recorded_position"], "")}


def run_team(team):
    return PA.assign_team([feats(p) for p in team["players"]], SIG)


def judge(team, res):
    """선수별 'ok' | 'amb'(모호 쌍) | 'bad'."""
    ps = team["players"]
    got = res["final"]
    lab = [CODE[p["label"]] for p in ps]
    alts = [{CODE[a] for a in p["alternatives"]} for p in ps]
    out = []
    for i in range(5):
        if got[i] == lab[i]: out.append("ok"); continue
        if got[i] in alts[i]: out.append("amb"); continue
        # 맞바꾼 상대가 대안 보유자면 같은 모호 쌍
        j = next((j for j in range(5) if j != i and got[j] == lab[i] and lab[j] == got[i]), None)
        out.append("amb" if j is not None and got[j] in alts[j] else "bad")
    return out


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = load()
        cls.R = {(s["sample_id"], tn): run_team(t) for s in cls.S for tn, t in s["teams"].items()}

    def test_shape(self):
        self.assertEqual(len(self.S), 14)
        self.assertEqual(sum(len(t["players"]) for s in self.S for t in s["teams"].values()), 140)

    def test_invariant_five_distinct(self):
        """① 28팀 전부 5명이 겹치지 않게 5개 라인 — 1위 배치도, 시트에 쓸 값도."""
        for k, r in self.R.items():
            self.assertTrue(r["ok"], k)
            self.assertEqual(sorted(r["roles"]), sorted(PA.ROLES), k)
            self.assertEqual(sorted(r["final"]), sorted(PA.ROLES), k)

    def test_labels(self):
        """③ high 라벨 전부 일치(모호 쌍 제외) · 그 밖의 오답 0."""
        tally = {"ok": 0, "amb": 0, "bad": 0}
        for s in self.S:
            for tn, t in s["teams"].items():
                for p, v in zip(t["players"], judge(t, self.R[(s["sample_id"], tn)])):
                    tally[v] += 1
                    self.assertNotEqual(v, "bad", f"{s['sample_id']} {tn} {p['champion']} 정답 {p['label']}")
        self.assertGreaterEqual(tally["ok"], 136, tally)
        self.assertLessEqual(tally["amb"], 12, tally)

    def test_fix_count(self):
        """② 판마다 expected_fix_count — 모호 쌍은 정답 쪽으로 읽었을 때 일치해야 한다(원값도 ±1 안)."""
        for s in self.S:
            raw = res_fix = 0
            for tn, t in s["teams"].items():
                r = self.R[(s["sample_id"], tn)]
                j = judge(t, r)
                for i, p in enumerate(t["players"]):
                    rec = CODE.get(p["recorded_position"]) or "?"
                    raw += r["final"][i] != rec
                    res_fix += (CODE[p["label"]] if j[i] == "amb" else r["final"][i]) != rec
            self.assertEqual(res_fix, s["expected_fix_count"], s["sample_id"])
            self.assertLessEqual(abs(raw - s["expected_fix_count"]), 1, s["sample_id"])

    def test_s10_minutes_corrupt_not_short_game(self):
        """④ S10 — 지표 m 손상(분당CS 33)을 조기 종료로 읽지 않는다: 손상 감지 + 서폿을 CS 비율로 잡는다."""
        s = next(x for x in self.S if x["sample_id"] == "S10")
        for tn, t in s["teams"].items():
            r = self.R[("S10", tn)]
            self.assertTrue(r["cs_bad"], tn)
            self.assertEqual(r["final"], [CODE[p["label"]] for p in t["players"]], tn)
            sup = r["final"].index("UTILITY")
            self.assertIn("CS비율", r["why"][sup])

    def test_s05_numeric_spells_not_forced_high(self):
        """④ S05 — 스펠 열이 숫자 id 뿐인 판: 강타를 해독은 하되 확신은 medium 이하로 묶는다."""
        for tn in ("블루팀", "레드팀"):
            r = self.R[("S05", tn)]
            self.assertNotIn("high", r["conf"], tn)

    def test_owner_report_alistar(self):
        """S01 사장님 제보 — 알리스타(맛동산장인 유미) '탑' → 서폿, 같은 판 8명 정정."""
        s = self.S[0]
        t = s["teams"]["블루팀"]
        i = next(i for i, p in enumerate(t["players"]) if p["champion"] == "알리스타")
        self.assertEqual(self.R[("S01", "블루팀")]["final"][i], "UTILITY")

    def test_no_signal_team_untouched(self):
        ps = [{"champion": "", "recorded": r} for r in ("TOP", "TOP", "MIDDLE", "", "")]
        self.assertFalse(PA.assign_team(ps, PA.Signals())["ok"])

    def test_low_confidence_swap_held(self):
        """기록이 이미 5라인을 다 갖춘 팀에서 바뀌는 사람이 전부 '모호'면 손대지 않는다."""
        sig = PA.Signals(champ_pos={"가": [10, 0, 10, 0, 0], "나": [10, 0, 10, 0, 0]})
        base = [{"champion": "강타", "spells": "SummonerSmite|SummonerFlash", "cs": 180, "minutes": 30, "recorded": "JUNGLE"},
                {"champion": "원딜", "spells": "SummonerBarrier|SummonerFlash", "cs": 260, "minutes": 30, "recorded": "BOTTOM"},
                {"champion": "서폿", "spells": "SummonerHeal|SummonerFlash", "items": [3869], "cs": 30, "minutes": 30, "recorded": "UTILITY"},
                {"champion": "가", "spells": "SummonerTeleport|SummonerFlash", "cs": 200, "minutes": 30, "recorded": "MIDDLE", "team_pos": "TOP"},
                {"champion": "나", "spells": "SummonerTeleport|SummonerFlash", "cs": 200, "minutes": 30, "recorded": "TOP"}]
        r = PA.assign_team(base, sig)
        self.assertTrue(r["ok"])
        self.assertEqual(sorted(r["final"]), sorted(PA.ROLES))
        if r["roles"] != r["final"]:
            self.assertTrue(r["hold"])

    def test_duplicate_labels_resolved(self):
        """중복 포지션 판(S04·S05·S07) — 기록은 겹쳤어도 배정은 겹치지 않는다."""
        for sid in ("S04", "S05", "S07"):
            for tn in ("블루팀", "레드팀"):
                self.assertEqual(len(set(self.R[(sid, tn)]["final"])), 5, (sid, tn))


class Analyzer(unittest.TestCase):
    """분석기 마감 경로(parse_endgame_achievements) 실경로 — EOG teamPosition 이 기록 그대로 틀린 판을 넣는다."""

    @classmethod
    def setUpClass(cls):
        try:
            from _analyzer_headless import load_analyzer
            cls.SA = load_analyzer()
        except Exception as e:      # gspread 등이 없는 환경
            raise unittest.SkipTest(f"분석기 로드 불가: {e}")

    def _match(self, s, with_tp=True):
        SA = self.SA
        parts, idents, cid = [], [], 9000
        rv = {"TOP": "TOP", "JUNGLE": "JUNGLE", "MID": "MIDDLE", "ADC": "BOTTOM", "SUPPORT": "UTILITY"}
        for tn, t in s["teams"].items():
            tid = 100 if tn == "블루팀" else 200
            for p in t["players"]:
                cid += 1
                SA.global_champ_map[cid] = {"kor": p["champion"], "eng": p["champion"]}
                sp = PA.parse_spells(p["spells"]["raw"])[0] or set()
                ids = {v: k for k, v in PA.SPELL_ID.items()}
                sl = sorted(ids.get(x, 0) for x in sp)
                st = {"kills": 1, "deaths": 1, "assists": 1, "totalMinionsKilled": int(p["metrics"].get("cs") or 0),
                      "neutralMinionsKilled": 0, "totalDamageDealtToChampions": 10000, "goldEarned": 9000,
                      **{f"item{i}": it["id"] for i, it in enumerate(p["items"][:7])}}
                parts.append({"participantId": len(parts) + 1, "teamId": tid, "championId": cid,
                              "teamPosition": rv.get(p["recorded_position"], "") if with_tp else "",
                              "spell1Id": sl[0] if sl else 0, "spell2Id": sl[1] if len(sl) > 1 else 0, "stats": st})
                idents.append({"participantId": len(parts), "player": {"puuid": p["puuid"], "gameName": p["name"]}})
        dur = (s.get("duration_min") or 30) * 60
        return {"gameId": int(s["match_id"]), "gameDuration": dur, "teams": [{"teamId": 100, "win": "Win"}, {"teamId": 200, "win": "Fail"}],
                "participants": parts, "participantIdentities": idents}

    def test_owner_report_game_end_to_end(self):
        s = load()[0]
        out = self.SA.parse_endgame_achievements(self._match(s), {}, {}, [], [])
        pos = out[-1]
        rv = {"TOP": "탑", "JUNGLE": "정글", "MID": "미드", "ADC": "원딜", "SUPPORT": "서폿"}
        for t in s["teams"].values():      # EOG teamPosition(틀린 기록 그대로)이 +25 를 얹어도 정답 또는 대안 안
            for p in t["players"]:
                self.assertIn(pos.get(p["puuid"]), {rv[p["label"]]} | {rv[a] for a in p["alternatives"]}, p["champion"])

    def test_all_samples_unique_per_team(self):
        for s in load():
            pos = self.SA.parse_endgame_achievements(self._match(s, with_tp=(s["sample_id"] != "S06")), {}, {}, [], [])[-1]
            for tn, t in s["teams"].items():
                got = [pos.get(p["puuid"]) for p in t["players"]]
                self.assertEqual(len(set(got)), 5, (s["sample_id"], tn, got))


def report():
    S = load()
    tally = {"ok": 0, "amb": 0, "bad": 0}
    print("| 판 | 팀 | 챔피언 | 기록 | 정답 | 배정 | 확신(차) | 판정 | 근거 |\n|---|---|---|---|---|---|---|---|---|")
    for s in S:
        for tn, t in s["teams"].items():
            r = run_team(t)
            for i, (p, v) in enumerate(zip(t["players"], judge(t, r))):
                tally[v] += 1
                print(f"| {s['sample_id']} | {tn[:2]} | {p['champion']} | {p['recorded_position']} | {p['label']}"
                      f"{'/' + ','.join(p['alternatives']) if p['alternatives'] else ''} | {r['final'][i]} | "
                      f"{r['conf'][i]}({r['margin'][i]:.0f}) | {v} | {r['why'][i]} |")
    print(f"\n합계 {tally}")


if __name__ == "__main__":
    if "--report" in sys.argv:
        report()
    else:
        unittest.main(verbosity=1)
