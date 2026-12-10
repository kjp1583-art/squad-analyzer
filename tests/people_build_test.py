# -*- coding: utf-8 -*-
"""공용 신원표(tooling/people_build.py) 합성 시험 — 가짜 닉네임·PUUID 만 쓴다.

  python3 tests/people_build_test.py

닉변·계정 이전·동명이인에서 실제로 났던 사고를 하나씩 재현한다(CLAUDE.md 「십이귀월」·#287 천쇄참월 등).
"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tooling"))
import people_build as pb  # noqa: E402

H = ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언"]


def pu(n): return f"{n:08x}-0000-4000-8000-000000000000"


def g(d, name, p, champ="가렌"): return ["#1", d, name, p, "블루팀", "탑", champ]


def doc(classic=(), kiwi=(), link=(), online=(), acc=()):
    t = {"CLASSIC_NORMAL": (H, [list(r) for r in classic]), "KIWI_KIWI": (H, [list(r) for r in kiwi]),
         "LINK_ACCOUNT": (["본계정", "부계정", "메모"], [list(r) + [""] for r in link])}
    if online: t["ONLINE_USERS"] = (["닉네임", "PUUID", "마지막접속시간"], [list(r) for r in online])
    if acc: t["ACCOUNT_LINKS"] = (["디스코드ID", "PUUID", "닉네임", "처음확인", "마지막확인"], [list(r) for r in acc])
    return pb.build(t)


class T(unittest.TestCase):
    def test_rename_by_puuid(self):
        d = doc([g("2026-11-01", "천사#A1", pu(1)), g("2026-12-01 20:00", "악마#B2", pu(1))])
        for q in ("천사", "천사#A1", "악마", "악 마#b2"):
            self.assertEqual(pb.current_name(d, q), "악마#B2", q)
        self.assertEqual(len(d["people"]), 1)

    def test_same_day_later_row_wins(self):
        d = doc([g("2026-11-01", "옛닉#1", pu(1)), g("2026-11-01", "새닉#1", pu(1))])
        self.assertEqual(pb.current_name(d, "옛닉"), "새닉#1")

    def test_cross_tab_latest(self):
        # 웹은 탭마다 따로 계산해 협곡/칼바람 대표닉이 달랐다 — 여기선 모든 탭에서 가장 최근
        d = doc([g("2026-10-01", "협곡닉#1", pu(1))], kiwi=[g("2026-11-01", "칼바람닉#1", pu(1))])
        self.assertEqual(pb.current_name(d, "협곡닉"), "칼바람닉#1")

    def test_analyzer_seen_before_first_game(self):
        # 닉변 후 아직 판을 안 뛰었지만 분석기를 켰다 → 새 닉이 잡힌다
        d = doc([g("2026-10-01", "옛닉#1", pu(1))], online=[["새닉#1", pu(1), "2026-12-09 21:00:00"]])
        self.assertEqual(pb.current_name(d, "옛닉"), "새닉#1")
        d = doc([g("2026-10-01", "옛닉#1", pu(1))], acc=[["1" * 18, pu(1), "새닉#1", "2026-12-01", "2026-12-09 21:00:00"]])
        self.assertEqual(pb.current_name(d, "옛닉"), "새닉#1")

    def test_online_epoch_seconds(self):
        d = doc([g("2026-10-01", "옛닉#1", pu(1))], online=[["새닉#1", pu(1), 1796000000.0]])   # 2026-12 의 유닉스 초
        self.assertEqual(pb.current_name(d, "옛닉"), "새닉#1")

    def test_link_alt_to_main_current(self):
        # 부계 → 본계, 본계는 그 뒤 닉변 — 부계 이름으로 물어도 본계의 지금 이름
        d = doc([g("2026-10-01", "본계옛닉#1", pu(1)), g("2026-12-01", "본계새닉#1", pu(1)), g("2026-11-01", "부계#9", pu(2))],
                link=[["본계옛닉#1", "부계#9"]])
        self.assertEqual(pb.current_name(d, "부계"), "본계새닉#1")
        self.assertEqual(len(d["people"]), 1)

    def test_link_chain(self):
        # 계정 이전 + 닉변 3단 사슬(귤갓입니다 → 귤 갓 → 카무사리 꼴)
        d = doc([g("2026-07-01", "첫계정#1", pu(1)), g("2026-08-01", "둘째#1", pu(2)), g("2026-10-01", "셋째#1", pu(2))],
                link=[["둘째#1", "첫계정#1"], ["셋째#1", "둘째#1"]])
        for q in ("첫계정", "둘째", "셋째"):
            self.assertEqual(pb.current_name(d, q), "셋째#1", q)

    def test_link_main_without_games_not_shown(self):
        # LINK 본계가 판이 하나도 없는 이름이면 지금 이름을 알 수 없다 → 실제로 뛰는 계정의 지금 이름
        d = doc([g("2026-10-01", "부계옛#1", pu(2)), g("2026-11-01", "부계새#1", pu(2))], link=[["유령본계", "부계옛"]])
        self.assertEqual(pb.current_name(d, "유령본계"), "부계새#1")

    def test_bot_fallback_not_merged(self):
        # 자리표시자 PUUID 를 남남이 공유 — 합치면 안 된다
        d = doc([g("2026-10-01", "갑#1", "BOT_FALLBACK_아트록스"), g("2026-11-01", "을#1", "BOT_FALLBACK_아트록스")])
        self.assertEqual(pb.current_name(d, "갑#1"), "갑#1")
        self.assertEqual(pb.current_name(d, "을#1"), "을#1")

    def test_champion_row_ignored(self):
        # 소환사명 칸에 챔피언이 들어간 버그 행은 증거가 아니다. 단 베이스닉이 챔피언과 같은 진짜 사람(아 리#마법사가 아리를 픽)은 살린다
        d = doc([g("2026-10-01", "사람#1", pu(1)), g("2026-12-01", "가렌", pu(1), "가렌")])
        self.assertEqual(pb.current_name(d, "사람"), "사람#1")
        d = doc([g("2026-12-01", "아 리#마법사", pu(3), "아리")])
        self.assertEqual(pb.current_name(d, "아리"), "아 리#마법사")

    def test_namesake_goes_to_current_owner(self):
        # 파 랑#66666(→하리도리 닉변) 과 파랑#갓파랑 — 태그 없는 '파랑' 은 지금 이름이 파랑인 사람 것
        d = doc([g("2026-07-01", "파 랑#66666", pu(1)), g("2026-09-01", "하리도리#1", pu(1)), g("2026-09-01", "파랑#갓파랑", pu(2))])
        self.assertEqual(pb.current_name(d, "파랑"), "파랑#갓파랑")
        self.assertEqual(pb.current_name(d, "파 랑#66666"), "하리도리#1")

    def test_namesake_unresolvable_left_alone(self):
        # 두 사람 다 옛 닉으로만 '쌍둥이' 를 썼다 — 누구 것인지 모르면 아무에게도 안 준다
        d = doc([g("2026-07-01", "쌍둥이#1", pu(1)), g("2026-09-01", "형#1", pu(1)),
                 g("2026-07-01", "쌍둥이#2", pu(2)), g("2026-09-01", "동생#2", pu(2))])
        self.assertEqual(pb.current_name(d, "쌍둥이"), "쌍둥이")
        self.assertEqual(pb.current_name(d, "쌍둥이#2"), "동생#2")

    def test_tagless_human_table_name(self):
        # 사람이 쓴 표(CLAN_TIERS 등)의 태그 없는 옛 닉 — 천쇄참월 → Nightroad (#287)
        d = doc([g("2026-10-01", "천쇄 참월#X", pu(1)), g("2026-12-01", "밤길#X", pu(1))])
        self.assertEqual(pb.current_name(d, "천쇄참월"), "밤길#X")

    def test_unknown_name_unchanged(self):
        d = doc([g("2026-10-01", "누구#1", pu(1))])
        self.assertEqual(pb.current_name(d, "처음보는사람"), "처음보는사람")
        self.assertEqual(pb.current_name(d, ""), "")

    def test_numeric_nick_from_xlsx(self):
        self.assertEqual(pb._cell(1562.0), "1562")
        self.assertEqual(pb._cell(1796000000.0), 1796000000.0)    # 유닉스 초는 그대로(_when 이 날짜로 읽는다)

    def test_shape(self):
        d = doc([g("2026-10-01", "옛#1", pu(1)), g("2026-11-01", "새#1", pu(1))])
        self.assertEqual(d["v"], 1)
        p = d["people"][0]
        self.assertEqual(p["name"], "새#1"); self.assertEqual(p["names"][0], "새#1")
        self.assertIn("옛#1", p["names"]); self.assertEqual(p["pu"], [pu(1)]); self.assertEqual(p["last"], "2026-11-01")
        self.assertEqual(d["full"][pb.norm("옛#1")], 0); self.assertEqual(d["base"]["옛"], 0)


class Riot(unittest.TestCase):
    """Riot 현재 닉 — 시트 PUUID(LCU) 는 API 에 못 쓰므로 이름으로 한 번 묶고, 그 뒤엔 API PUUID 로 지금 이름을 묻는다."""
    NOW = __import__("datetime").datetime(2026, 12, 10, 12, 0)

    def fake(self, world):
        calls = []
        def http(url, key):
            calls.append(url)
            if "/by-riot-id/" in url:
                import urllib.parse as up
                gn, tl = [up.unquote(x) for x in url.split("/by-riot-id/")[1].split("/")]
                for api, (n, t) in world.items():
                    if (n, t) == (gn, tl): return 200, {"puuid": api, "gameName": n, "tagLine": t}, {}
                return 404, None, {}
            api = __import__("urllib.parse").parse.unquote(url.split("/by-puuid/")[1])
            if api in world: return 200, {"puuid": api, "gameName": world[api][0], "tagLine": world[api][1]}, {}
            return 404, None, {}
        return http, calls

    def run_(self, acct, cache, world, **kw):
        http, calls = self.fake(world)
        return pb.riot_refresh(acct, cache, "k", self.NOW, http=http, sleep=lambda s: None, **kw), calls

    def test_bind_then_follow_rename(self):
        acct = {pu(1): ["옛닉#1", "2026-12-01"]}
        c, _ = self.run_(acct, {}, {"API1": ("옛닉", "1")})
        self.assertEqual(c["a"][pu(1)]["api"], "API1")
        # 사람이 닉을 바꿨다 — 시트는 아직 옛닉만 안다
        c["a"][pu(1)]["t"] = "2026-12-09 00:00:00"
        c, calls = self.run_(acct, c, {"API1": ("새닉", "9")})
        self.assertIn("/by-puuid/", calls[0])
        d = pb.build({"CLASSIC_NORMAL": (H, [g("2026-12-01", "옛닉#1", pu(1))])}, riot=c)
        self.assertEqual(pb.current_name(d, "옛닉"), "새닉#9")

    def test_newer_game_beats_older_riot(self):
        c = {"a": {pu(1): {"api": "API1", "n": "중간#1", "t": "2026-12-01 00:00:00"}}}
        d = pb.build({"CLASSIC_NORMAL": (H, [g("2026-11-01", "옛#1", pu(1)), g("2026-12-05 20:00", "최신#1", pu(1))])}, riot=c)
        self.assertEqual(pb.current_name(d, "옛"), "최신#1")

    def test_stale_name_not_bound(self):
        # 60일 넘게 안 보인 이름은 남이 가져갔을 수 있어 묶지 않는다
        c, calls = self.run_({pu(1): ["오래된#1", "2026-08-01"]}, {}, {"X": ("오래된", "1")})
        self.assertEqual(calls, []); self.assertNotIn(pu(1), c["a"])

    def test_404_backoff(self):
        acct = {pu(1): ["없는닉#1", "2026-12-01"]}
        c, calls = self.run_(acct, {}, {})
        self.assertEqual(len(calls), 1); self.assertIsNone(c["a"][pu(1)].get("api"))
        c, calls = self.run_(acct, c, {})
        self.assertEqual(calls, [])                      # 7일 안엔 다시 안 부른다

    def test_duplicate_binding_released(self):
        c = {"a": {pu(1): {"api": "SAME", "n": "a#1", "t": "2026-12-01 00:00:00"},
                   pu(2): {"api": "SAME", "n": "a#1", "t": "2026-12-01 00:00:00"}}}
        c, _ = self.run_({pu(1): ["a#1", "2026-12-01"], pu(2): ["b#2", "2026-12-01"]}, c, {"SAME": ("a", "1")}, budget=0)
        self.assertIsNone(c["a"][pu(1)]["api"]); self.assertIsNone(c["a"][pu(2)]["api"])

    def test_key_error_stops(self):
        calls = []
        def http(url, key): calls.append(url); return 403, None, {}
        acct = {pu(i): [f"n{i}#1", "2026-12-01"] for i in range(5)}
        pb.riot_refresh(acct, {}, "k", self.NOW, http=http, sleep=lambda s: None)
        self.assertEqual(len(calls), 1)

    def test_budget(self):
        acct = {pu(i): [f"n{i}#1", "2026-12-01"] for i in range(10)}
        _, calls = self.run_(acct, {}, {}, budget=3)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main(verbosity=1)
