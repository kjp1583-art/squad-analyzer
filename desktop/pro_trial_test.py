# 🎁 스해분PRO 7일 무료 체험 — 분석기 쪽 시험 (tkinter 없이 AST 로 함수만 떼어 가짜 환경에서 돌린다).
#   확인: 체험 시작 요청(내 PUUID/롤닉) · 토큰 자동 적용·저장 · 설정 카드 한 줄(체험 중/만료/구독) · 서버 없음/오류 시 조용한 처리
#         · 픽 추천 프록시의 trial_expired 안내 · 인게임 브리핑의 trial_expired(조용히 끄되 1회 알림)
#         · 소스 계약(설정 카드·MY_PUUID 갱신·coach.html 7일 체험 안내·패치노트)
#   사용: python3 desktop/pro_trial_test.py
import ast
import io
import os
import re
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "squad_analyzer.py")
SRC_TEXT = io.open(SRC, encoding="utf-8").read()
TREE = ast.parse(SRC_TEXT)
_DEFS = {n.name: n for n in TREE.body if isinstance(n, ast.FunctionDef)}


def _const(name, default=None):
    for node in TREE.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == name for t in node.targets):
            try: return ast.literal_eval(node.value)
            except Exception: return default
    return default


def load(names, ns):
    """지정한 최상위 함수만 떼어 가짜 네임스페이스에서 실행한다."""
    mod = ast.Module(body=[_DEFS[n] for n in names], type_ignores=[])
    exec(compile(mod, SRC, "exec"), ns)
    return ns


PRO_TRIAL_DAYS = _const("PRO_TRIAL_DAYS", None)
PRO_TRIAL_URL = _const("_PRO_TRIAL_URL", "")


class FakeResp:
    def __init__(self, payload, status=200):
        self._p = payload
        self.status_code = status
        self.content = b"1" if payload is not None else b""

    def json(self):
        if isinstance(self._p, Exception): raise self._p
        return self._p


class FakeRequests:
    def __init__(self, resp=None, boom=None):
        self.calls = []
        self.resp = resp
        self.boom = boom

    def post(self, url, json=None, timeout=None):
        self.calls.append({"url": url, "json": json, "timeout": timeout})
        if self.boom: raise self.boom
        return self.resp


def make_ns(reqs, app_config=None):
    APP = {} if app_config is None else app_config
    ns = {"requests": reqs, "time": time, "print": lambda *a, **k: None,
          "APP_CONFIG": APP, "MY_PUUID": [""], "MY_RIOT_NAME": [""],
          "_TRIAL_UI": {"notify": None}, "_TRIAL_STATE": {"expired": False, "last_notice": 0.0},
          "PRO_TRIAL_DAYS": PRO_TRIAL_DAYS, "_PRO_TRIAL_URL": PRO_TRIAL_URL,
          "save_config": lambda cfg: ns.setdefault("saved", []).append(dict(cfg))}
    return ns


NAMES = ["_pro_trial_identity", "_pro_trial_post", "_pro_trial_start", "_pro_trial_status",
         "_pro_trial_label", "_pro_trial_apply", "_trial_expired_notice"]


class T_TrialCore(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(PRO_TRIAL_DAYS, 7, "체험은 7일(168시간)")
        self.assertTrue(PRO_TRIAL_URL.endswith("/pro/trial"))

    def test_identity_prefers_puuid(self):
        ns = load(NAMES, make_ns(FakeRequests(FakeResp({}))))
        ns["MY_PUUID"][0] = "PU-1"
        ns["MY_RIOT_NAME"][0] = "맛동산#KR1"
        self.assertEqual(ns["_pro_trial_identity"](), {"who": "pu-1"})

    def test_identity_falls_back_to_riot(self):
        ns = load(NAMES, make_ns(FakeRequests(FakeResp({}))))
        ns["MY_RIOT_NAME"][0] = "맛동산#KR1"
        self.assertEqual(ns["_pro_trial_identity"](), {"riot": "맛동산#KR1"})

    def test_identity_empty(self):
        ns = load(NAMES, make_ns(FakeRequests(FakeResp({}))))
        self.assertEqual(ns["_pro_trial_identity"](), {})

    def test_start_posts_identity(self):
        reqs = FakeRequests(FakeResp({"ok": True, "code": "ok", "token": "tok-9",
                                      "expiry": 1.0, "left_text": "7일 0시간", "days": 7}))
        ns = load(NAMES, make_ns(reqs))
        ns["MY_PUUID"][0] = "PU-1"
        res = ns["_pro_trial_start"]()
        self.assertTrue(res["ok"])
        self.assertEqual(res["token"], "tok-9")
        self.assertEqual(reqs.calls[0]["json"], {"act": "start", "who": "pu-1"})
        self.assertEqual(reqs.calls[0]["url"], PRO_TRIAL_URL)

    def test_start_without_account_does_not_call(self):
        reqs = FakeRequests(FakeResp({}))
        ns = load(NAMES, make_ns(reqs))
        res = ns["_pro_trial_start"]()
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "no_account")
        self.assertEqual(reqs.calls, [])

    def test_offline_is_quiet(self):
        ns = load(NAMES, make_ns(FakeRequests(boom=RuntimeError("no net"))))
        ns["MY_PUUID"][0] = "pu"
        res = ns["_pro_trial_start"]()
        self.assertFalse(res["ok"])
        self.assertEqual(res["code"], "offline")
        self.assertIn("연결", res["error"])

    def test_status(self):
        reqs = FakeRequests(FakeResp({"ok": True, "kind": "trial", "active": True,
                                      "left_text": "6일 23시간", "days": 7}))
        ns = load(NAMES, make_ns(reqs, {"coach_token": " t1 "}))
        st = ns["_pro_trial_status"]()
        self.assertEqual(reqs.calls[0]["json"], {"act": "status", "token": "t1"})
        self.assertEqual(st["kind"], "trial")
        reqs2 = FakeRequests(FakeResp({}))
        ns2 = load(NAMES, make_ns(reqs2, {}))
        self.assertEqual(ns2["_pro_trial_status"]()["kind"], "none")
        self.assertEqual(reqs2.calls, [], "토큰이 없으면 서버를 부르지 않는다")

    def test_labels(self):
        ns = load(NAMES, make_ns(FakeRequests(FakeResp({}))))
        lab = ns["_pro_trial_label"]
        self.assertIn("체험 중", lab({"ok": True, "kind": "trial", "active": True, "left_text": "3일 2시간"}))
        self.assertIn("7일 체험 중", lab({"ok": True, "kind": "trial", "active": True, "left_text": "3일 2시간"}))
        self.assertIn("구독 중", lab({"ok": True, "kind": "sub", "active": True}))
        self.assertIn("끝났어요", lab({"ok": True, "kind": "trial", "active": False}))
        self.assertIn("만료", lab({"ok": True, "kind": "sub", "active": False}))
        self.assertIn("토큰이 없어요", lab({"ok": False, "kind": "none"}))

    def test_apply_saves(self):
        ns = load(NAMES, make_ns(FakeRequests(FakeResp({}))))
        self.assertTrue(ns["_pro_trial_apply"]({"token": "tok-new"}))
        self.assertEqual(ns["APP_CONFIG"]["coach_token"], "tok-new")
        self.assertEqual(ns["saved"][-1]["coach_token"], "tok-new")
        self.assertFalse(ns["_pro_trial_apply"]({"code": "used"}))
        self.assertEqual(ns["APP_CONFIG"]["coach_token"], "tok-new", "발급 실패는 기존 토큰을 건드리지 않는다")

    def test_expired_notice_once(self):
        ns = load(NAMES, make_ns(FakeRequests(FakeResp({}))))
        got = []
        ns["_TRIAL_UI"]["notify"] = got.append
        self.assertTrue(ns["_trial_expired_notice"]("brief"))
        self.assertFalse(ns["_trial_expired_notice"]("pick"), "6시간 안에는 다시 알리지 않는다")
        self.assertEqual(len(got), 1)
        self.assertIn("7일 체험판", got[0])
        self.assertTrue(ns["_TRIAL_STATE"]["expired"])


class T_ProPaths(unittest.TestCase):
    """체험 만료가 픽 추천·브리핑에서 어떻게 보이는가 — 두 함수만 떼어 본다."""

    def test_pick_proxy_trial_expired(self):
        reqs = FakeRequests(FakeResp({"error": "체험판이 끝났어요", "code": "trial_expired", "days": 7}))
        notes = []
        ns = {"requests": reqs, "time": time, "print": lambda *a, **k: None,
              "DRAFT_MODEL": "model-x", "_COACH_PROXY_URL": "https://x/draft-coach",
              "_trial_expired_notice": notes.append, "PRO_TRIAL_DAYS": PRO_TRIAL_DAYS}
        load(["_draft_advise_via_proxy"], ns)
        msg = ns["_draft_advise_via_proxy"]("tok", "sys", "user", "pu")
        self.assertIn("체험판이 끝났어요", msg)
        self.assertIn("7일", msg)
        self.assertEqual(notes, ["pick"])

    def test_pick_proxy_paid_expired_unchanged(self):
        reqs = FakeRequests(FakeResp({"error": "구독이 만료됐어요", "code": "expired"}))
        notes = []
        ns = {"requests": reqs, "time": time, "print": lambda *a, **k: None,
              "DRAFT_MODEL": "model-x", "_COACH_PROXY_URL": "https://x/draft-coach",
              "_trial_expired_notice": notes.append, "PRO_TRIAL_DAYS": PRO_TRIAL_DAYS}
        load(["_draft_advise_via_proxy"], ns)
        msg = ns["_draft_advise_via_proxy"]("tok", "sys", "user", "pu")
        self.assertIn("구독이 만료됐거나", msg)
        self.assertEqual(notes, [], "유료 만료는 체험 알림을 띄우지 않는다")

    def test_brief_trial_expired(self):
        reqs = FakeRequests(FakeResp({"ok": False, "code": "trial_expired", "days": 7}, status=403))
        notes = []
        ns = {"requests": reqs, "time": time, "print": lambda *a, **k: None,
              "_coach_token": lambda: "tok", "_PRO_BRIEF_URL": "https://x/pro/ingame_brief",
              "_PRO_BRIEF_TIMEOUT": 5, "_PRO_BRIEF_TIMEOUT_AUDIO": 9,
              "_brief_audio_decode": lambda b: b"",
              "_trial_expired_notice": notes.append}
        load(["_pro_ingame_brief_request"], ns)
        got = ns["_pro_ingame_brief_request"]({"event": "start"}, who="pu")
        self.assertEqual(got["text"], "", "브리핑은 조용히 비활성")
        self.assertEqual(notes, ["brief"])

    def test_brief_ok_returns_text(self):
        reqs = FakeRequests(FakeResp({"ok": True, "text": "브리핑 문장", "audio_b64": ""}))
        notes = []
        ns = {"requests": reqs, "time": time, "print": lambda *a, **k: None,
              "_coach_token": lambda: "tok", "_PRO_BRIEF_URL": "https://x/pro/ingame_brief",
              "_PRO_BRIEF_TIMEOUT": 5, "_PRO_BRIEF_TIMEOUT_AUDIO": 9,
              "_brief_audio_decode": lambda b: b"",
              "_trial_expired_notice": notes.append}
        load(["_pro_ingame_brief_request"], ns)
        got = ns["_pro_ingame_brief_request"]({"event": "start"}, who="pu")
        self.assertEqual(got["text"], "브리핑 문장")
        self.assertEqual(notes, [])


class T_SourceContract(unittest.TestCase):
    def test_settings_card(self):
        cls = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "ClanSettingsWindow")
        body = ast.get_source_segment(SRC_TEXT, next(n for n in cls.body if isinstance(n, ast.FunctionDef)
                                                    and n.name == "create_widgets"))
        self.assertIn("7일 무료 체험", body)
        self.assertIn("_start_trial", body)
        self.assertIn("_trial_refresh_status", body)

    def test_trial_methods_exist(self):
        cls = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "ClanSettingsWindow")
        names = {n.name for n in cls.body if isinstance(n, ast.FunctionDef)}
        for m in ("_start_trial", "_trial_done", "_trial_set_label", "_trial_refresh_status"):
            self.assertIn(m, names)

    def test_my_puuid_updated(self):
        self.assertIn("MY_PUUID[0] = global_my_puuid", SRC_TEXT)

    def test_coach_html_trial(self):
        html = io.open(os.path.join(ROOT, "coach.html"), encoding="utf-8").read()
        self.assertIn("7일", html)
        self.assertIn("/체험", html)

    def test_patch_note(self):
        import json
        notes = json.load(io.open(os.path.join(ROOT, "data", "patch_notes.json"), encoding="utf-8")).get("notes") or []
        hit = [n for n in notes if "체험" in str(n.get("title", ""))]
        self.assertTrue(hit, "클랜원 눈에 보이는 기능 — 패치노트에 항목이 있어야 한다")
        self.assertEqual(hit[0].get("area"), "squad")


if __name__ == "__main__":
    unittest.main(verbosity=2)
