# -*- coding: utf-8 -*-
"""tooling/ahri_rank_sync.py 단위 테스트 — 대상 추출 · 예산/증분 수집 · 시크릿 미출력.

실행:  python3 tooling/ahri_rank_sync_test.py
"""
import io
import os
import sys
import tempfile
import unittest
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

    def __init__(self, accounts=None, ids=None, details=None, status=None):
        self.accounts = accounts or {}      # ('닉', '태그') → puuid
        self.ids = ids or {}                # (puuid, queue) → [mid...]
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
            return FakeResp(200, list(self.ids.get((pu, q), [])))
        if "/lol/match/v5/matches/" in url:
            mid = url.rstrip("/").rsplit("/", 1)[-1]
            if mid in self.details:
                return FakeResp(200, self.details[mid])
            return FakeResp(404, {})
        return FakeResp(404, {})


def _detail(puuid, champ="Ahri", win=True, pos="MIDDLE", year=2026):
    return {"info": {"gameCreation": (year - 1970) * 31557600000 // 1000 * 1000, "participants": [
        {"puuid": puuid, "championName": champ, "win": win, "teamPosition": pos}]}}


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


class RunSyncTest(unittest.TestCase):
    def _scenario(self):
        pu = "pu-1"
        details = {}
        ids420, ids440, ids422 = [], [], []
        for i in range(5):
            mid = "KR_%d" % i
            ids420.append(mid)
            details[mid] = _detail(pu, champ="Ahri" if i % 2 == 0 else "Lux", win=bool(i % 2),
                                   pos="MIDDLE", year=2026)
        for i in range(3):
            mid = "KR_L%d" % i
            ids422.append(mid)
            details[mid] = _detail(pu, champ="Orianna", win=True, pos="MIDDLE", year=2025)
        riot = FakeRiot(accounts={("우거", "KR1"): pu},
                        ids={(pu, 420): ids420, (pu, 440): ids440},
                        details=details)
        # fetch_year 는 startTime/endTime 붙은 ids 조회 — 같은 라우트를 쓰므로 별도 처리
        orig_call = riot.__call__

        def call(url):
            if "startTime=" in url and "/ids" in url:
                riot.calls.append(url)
                q = int(url.split("queue=")[1].split("&")[0])
                return FakeResp(200, list(ids422 if q == 420 else []))
            return orig_call(url)
        riot.call = call
        return riot, pu

    def test_collects_recent_and_last_year_under_budget(self):
        riot, pu = self._scenario()
        targets = ["우거"]
        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        logs = []
        res = S.run_sync(targets=targets, rid_map=rid_map, prev={}, get=riot.call,
                         budget=50, sleep=lambda s: None, out=logs.append,
                         time_str=lambda: "2026-12-20 02:00")
        self.assertEqual(res["done"], 1)
        self.assertEqual(res["used"], 8)                 # 5 + 3 상세
        self.assertEqual(res["auth_status"], 0)
        row = res["out"]["우거"]
        self.assertEqual(row["puuid"], pu)
        self.assertEqual(len(row["recent"]), 5)
        self.assertEqual(len(row["last"]), 3)
        self.assertTrue(all(A.row_has_detail(r) for r in row["recent"]))
        self.assertTrue(all(A.row_has_ts(r) for r in row["recent"]),
                        "[FixCode-0057] 신규 수집분은 gameCreation 6열 저장")
        self.assertEqual(row["last"][0][4], 2025)        # 작년 연도
        rows = res["rows"]
        self.assertEqual(rows[0], A.HEADER)
        dec = A.decode_rows(rows)
        self.assertIn("우거", dec)
        self.assertEqual(len(dec["우거"]["recent"]), 5)

    def test_incremental_second_run_skips_known_matches(self):
        riot, pu = self._scenario()
        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        first = S.run_sync(targets=["우거"], rid_map=rid_map, prev={}, get=riot.call,
                           budget=50, sleep=lambda s: None, out=lambda m: None,
                           time_str=lambda: "2026-12-20 02:00")
        prev = first["out"]
        n_before = len(riot.calls)
        second = S.run_sync(targets=["우거"], rid_map=rid_map, prev=prev, get=riot.call,
                            budget=50, sleep=lambda s: None, out=lambda m: None,
                            time_str=lambda: "2026-12-20 08:00")
        self.assertEqual(second["used"], 0, "이미 아는 판은 상세를 다시 받지 않는다")
        new_calls = riot.calls[n_before:]
        self.assertTrue(any("/ids" in u for u in new_calls))
        self.assertFalse(any("/matches/KR_" in u for u in new_calls))
        self.assertEqual(len(second["out"]["우거"]["recent"]), 5)
        # 새로 받은 판이 없으니 갱신 시각도 그대로 — 불필요한 시트 덮어쓰기 없음
        self.assertEqual(second["used"], 0)
        self.assertEqual(second["changed"], 0)
        self.assertEqual(second["out"]["우거"]["updated"], "2026-12-20 02:00")
        self.assertIsNone(second["rows"])

    def test_budget_caps_detail_calls(self):
        riot, pu = self._scenario()
        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        res = S.run_sync(targets=["우거"], rid_map=rid_map, prev={}, get=riot.call,
                         budget=3, sleep=lambda s: None, out=lambda m: None,
                         time_str=lambda: "2026-12-20 02:00")
        self.assertEqual(res["used"], 3)
        self.assertEqual(res["done"], 1)
        self.assertEqual(len(res["out"]["우거"]["recent"]), 3)
        # 상세 조회(/matches/{mid})는 정확히 3건만 — ids 목록 조회는 제외
        detail_calls = [u for u in riot.calls if "/lol/match/v5/matches/" in u and "/ids" not in u]
        self.assertEqual(len(detail_calls), 3)

    def test_multiple_people_continue_after_year_cap(self):
        # 작년 판이 상한(60)보다 많은 사람이 있어도 예산이 남으면 다음 사람도 수집한다
        pu1, pu2 = "pu-1", "pu-2"
        details = {}
        ids1, ids1_2025 = [], []
        for i in range(70):
            mid = "KR_A%d" % i
            ids1.append(mid)
            details[mid] = _detail(pu1, champ="Ahri", win=True, year=2026)
        for i in range(65):
            mid = "KR_A25_%d" % i
            ids1_2025.append(mid)
            details[mid] = _detail(pu1, champ="Ahri", win=True, year=2025)
        ids2 = ["KR_B0"]
        details["KR_B0"] = _detail(pu2, champ="Lux", win=False, year=2026)
        riot = FakeRiot(accounts={("우거", "KR1"): pu1, ("둘째", "KR1"): pu2},
                        ids={(pu1, 420): ids1, (pu1, 440): [], (pu2, 420): ids2, (pu2, 440): []},
                        details=details)
        orig_call = riot.__call__

        def call(url):
            if "startTime=" in url and "/ids" in url:
                riot.calls.append(url)
                pu = url.split("/by-puuid/")[1].split("/ids")[0]
                q = int(url.split("queue=")[1].split("&")[0])
                return FakeResp(200, list(ids1_2025 if (pu == pu1 and q == 420) else []))
            return orig_call(url)
        riot.call = call
        rid_map = {"우거": ("2026-12-01", "우거#KR1"), "둘째": ("2026-12-01", "둘째#KR1")}
        res = S.run_sync(targets=["우거", "둘째"], rid_map=rid_map, prev={}, get=riot.call,
                         budget=400, sleep=lambda s: None, out=lambda m: None,
                         time_str=lambda: "2026-12-20 02:00")
        self.assertEqual(res["done"], 2)
        self.assertIn("둘째", res["out"])
        self.assertEqual(len(res["out"]["둘째"]["recent"]), 1)
        self.assertEqual(res["used"], 70 + 60 + 1)

    def test_auth_403_stops_without_writing(self):
        def get(url):
            return FakeResp(403, {"status": {"message": "Forbidden"}})

        rid_map = {"우거": ("2026-12-01", "우거#KR1")}
        res = S.run_sync(targets=["우거"], rid_map=rid_map, prev={}, get=get,
                         budget=50, sleep=lambda s: None, out=lambda m: None)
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
                         budget=50, sleep=lambda s: None, out=lambda m: None)
        self.assertTrue(res["stopped_rate"])
        self.assertEqual(res["out"]["우거"]["recent"], existing["우거"]["recent"])
        self.assertEqual(res["used"], 0)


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


if __name__ == "__main__":
    unittest.main()
