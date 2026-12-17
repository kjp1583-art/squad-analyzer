"""🧠 스해분PRO 인게임 AI 브리핑(방안 2+3) 시험 — 2026-12-16

squad_analyzer.py 는 Windows 전용 import 가 많아 통째로 import 할 수 없다.
그래서 새 브리핑 관련 함수만 AST 로 떼어 가짜 환경(라이브 데이터·설정·요청)에서 돌린다.

확인 항목
  ① 스펠·내 라이브·맞라이너 추출 (점멸/점화/순간이동, 라이브 스펠 이름)
  ② payload — 내 챔프·포지션·스펠, 맞라이너, 양 팀 조합, 주라인 꼬임, 연승/연패, 갭/위협, 보이스 팩(겨울→gyeoul)
  ③ 권한 — 토큰 없으면 서버 호출·로컬 호출 모두 안 함(조용히 ""), 토큰 있으면 봇 서버 POST
  ④ 서버 403/오류 응답이면 조용히 "" (크래시·경고 없음)
  ⑤ 호스트 Claude 키만 있으면 로컬 Claude 경로(기존 호스트 권한 유지)
  ⑥ 오브젝트 타이머(5:00 드래곤·8:00 공허유충·15:00 전령·20:00 바론) 45초 전 감지·1회씩 중복 방지
  ⑦ 오브젝트 워커가 실제로 짧은 콜을 1회만 읽고, 두 번째엔 중복되지 않음
  ⑧ 권한 없으면 오브젝트 tick 이 스레드조차 안 띄움('off')
  ⑨ AI 코멘트(text)는 클립 재생 뒤 뉴럴 TTS 로 읽힌다
  ⑩ 소스 연결(폴링 루프에 오브젝트 tick) · 옛 명칭 제거 · 이름/설명 갱신

    python desktop/ingame_brief_pro_test.py
"""
import ast
import base64
import hashlib
import json
import os
import re
import sys
import threading
import time
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "squad_analyzer.py")
with open(SRC, encoding="utf-8") as _f:
    SRC_TEXT = _f.read()
TREE = ast.parse(SRC_TEXT)
_DEFS = {n.name: n for n in TREE.body if isinstance(n, ast.FunctionDef)}


def _const(name, default=None):
    for node in TREE.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == name for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except Exception:
                return default
    return default


def _tnorm(s):
    return "".join(str(s or "").split("#")[0].lower().split())


class FakeThreading:
    def __init__(self):
        self.started = []

    def Thread(self, target=None, args=(), kwargs=None, daemon=None):
        outer = self

        class _T:
            def __init__(self):
                self.target = target
                self.args = tuple(args or ())

            def start(self):
                outer.started.append(self)

        return _T()

    def Lock(self):
        return threading.Lock()


class FakeResp:
    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data if data is not None else {}
        self.content = json.dumps(self._data).encode("utf-8") if data is not None else b""

    def json(self):
        return self._data


class FakeRequests:
    def __init__(self):
        self.calls = []
        self.mode = "ok"
        self.audio_b64 = ""

    def post(self, url, json=None, timeout=None):
        self.calls.append({"url": url, "json": json, "timeout": timeout})
        if self.mode == "403":
            return FakeResp(403, {"ok": False, "code": "no_token"})
        if self.mode == "boom":
            raise OSError("network down")
        nxt = self.next_text or "상대 미드 제드가 점화라 2렙 킬각 조심하시고, 상대 원딜님은 주라인이 탑이라 라인이 꼬였어요."
        out = {"ok": True, "text": nxt, "source": "ai"}
        if self.audio_b64:
            out["audio_b64"] = self.audio_b64
            out["audio_mime"] = "audio/mpeg"
        return FakeResp(200, out)

    next_text = ""


class Env:
    """가짜 전역 + AST 함수 로더."""

    def __init__(self, voice_pack="winter"):
        self.token = ["tok-abc"]
        self.host_key = [None]
        self.requests = FakeRequests()
        self.threading = FakeThreading()
        self.spoken = []
        self.mci = []
        self.mci_files = []
        self.mci_bytes = []
        self.host_ai_calls = []
        self.live_data = {}
        self.comp = {"ally": {"ad": 2, "ap": 1, "tank": 1, "engage": 2, "hardcc": 2, "poke": 1,
                               "ranged": 2, "scaling": 0, "enchanter": 0, "assassin": 0, "split": 0},
                     "enemy": {"ad": 2, "ap": 2, "tank": 1, "engage": 0, "hardcc": 1, "poke": 2,
                               "ranged": 3, "scaling": 1, "enchanter": 0, "assassin": 0, "split": 0},
                     "gaps": ["AP 딜 없음"], "threats": ["상대 포킹 강함"]}
        self.gui = {"blue": [], "red": [], "blue_win_rate": 55, "red_win_rate": 45}
        self.ns = {
            "re": re, "os": os, "json": json, "time": time, "hashlib": hashlib,
            "base64": base64, "tempfile": tempfile,
            "threading": self.threading, "print": lambda *a, **k: None,
            "tnorm": _tnorm,
            "__file__": SRC,
            "_BRIEF_POS_KO": _const("_BRIEF_POS_KO"),
            "_BRIEF_SIDE_KO": _const("_BRIEF_SIDE_KO"),
            "_CHAMP_KR_SHORT": _const("_CHAMP_KR_SHORT"),
            "_BRIEF_KR_TYPO": _const("_BRIEF_KR_TYPO"),
            "_BRIEF_KR_RULE": _const("_BRIEF_KR_RULE"),
            "_PRO_BRIEF_SPELL_KEYS": _const("_PRO_BRIEF_SPELL_KEYS"),
            "_PRO_BRIEF_SPELL_DISPLAY": _const("_PRO_BRIEF_SPELL_DISPLAY"),
            "_LCU_BF_SPELL": _const("_LCU_BF_SPELL"),
            "_brief_champ_by_id": lambda cid: {1: "아리", 238: "제드"}.get(int(cid or 0), ""),
            "_BRIEF_VOICE_STYLE_LOCAL": _const("_BRIEF_VOICE_STYLE_LOCAL"),
            "INGAME_BRIEF_AI_MAX_CHARS": _const("INGAME_BRIEF_AI_MAX_CHARS"),
            "INGAME_OBJ_CALL_MAX_CHARS": _const("INGAME_OBJ_CALL_MAX_CHARS"),
            "INGAME_OBJ_LEAD_SEC": _const("INGAME_OBJ_LEAD_SEC"),
            "INGAME_OBJ_TIMERS": _const("INGAME_OBJ_TIMERS"),
            "_PRO_BRIEF_URL": _const("_PRO_BRIEF_URL"),
            "_PRO_BRIEF_TIMEOUT": _const("_PRO_BRIEF_TIMEOUT"),
            "_PRO_BRIEF_TIMEOUT_AUDIO": _const("_PRO_BRIEF_TIMEOUT_AUDIO"),
            "_PRO_BRIEF_AUDIO_MAX_BYTES": 2 * 1024 * 1024,
            "_BRIEF_AUDIO": {},
            "_BRIEF_AUDIO_MAX": _const("_BRIEF_AUDIO_MAX"),
            "_BRIEF_CTX": {},
            "_OBJ_SAID": set(),
            "_OBJ_STATE": {"pending": False, "last_try": 0.0},
            "APP_CONFIG": {"ingame_tts_briefing": True, "voice_pack": voice_pack, "brief_volume": 100},
            "gui_data": self.gui,
            "gui_lock": threading.Lock(),
            "MY_RIOT_NAME": [""],
            "requests": self.requests,
            "load_claude_key": lambda: self.host_key[0],
            "_coach_token": lambda: self.token[0],
            "_voice_pack_key": lambda: self.ns["APP_CONFIG"]["voice_pack"],
            "_voice_vol": lambda k, v=None: 100,
            # [21차 id 269] 라이브 읽기에 timeout 인자·프리셋 게이트가 생겼다 — 대역도 같은 계약으로
            "_brief_live_json": lambda path, timeout=None: self.live_data.get(path),
            "_brief_my_side": lambda live, timeout=None: "blue",
            "BRIEF_PRESETS": ("normal", "ahri"),
            "_brief_preset": lambda: str(self.ns["APP_CONFIG"].get("brief_preset") or "normal"),
            "_brief_preset_off": lambda: str(self.ns["APP_CONFIG"].get("brief_preset") or "normal") == "ahri",
            "_brief_champ_kor": lambda x: {"Ahri": "아리", "Zed": "제드", "LeeSin": "리 신",
                                            "Lux": "럭스", "Zeri": "제리", "Vi": "바이"}.get(x, x or ""),
            "_comp_report": lambda a, e: self.comp,
            "_brief_game_key": lambda gid, blue, red, seq=0: f"id:{gid}",
            "_brief_clip_file": lambda n: f"/fake/clip{n}.mp3",
            # [21차] _speak_brief_line 이 '아리 프리셋 전용 클립'을 먼저 본다 — 이 시험은 그 경로를 쓰지 않는다
            "_ari_preset_clip_path": lambda txt: "",
            "_brief_mci_play": lambda p: (self.mci.append(p), True)[1],
            "_speak_neural_tts": lambda t: (self.spoken.append(t), True)[1],
            "_brief_host_ai": lambda sy, usr, mt=240, cap=160: (self.host_ai_calls.append((sy, usr, cap)), "호스트 전략 문장.")[1],
        }
        self.ns["_OBJ_GUARD"] = threading.Lock()
        for name in ("_brief_base_name", "_brief_sv", "_brief_pos_norm", "_brief_live_pos", "_brief_main_pos",
                     "_brief_match_live", "_brief_live_spells", "_brief_my_live", "_brief_pro_payload",
                     "_brief_champ_short", "_brief_kr_fix",
                     "_brief_clean_ai", "_brief_host_prompt", "_pro_ingame_brief_request", "_brief_has_ai_access",
                     "_brief_pro_ai_comment", "_brief_objective_call", "_brief_objective_due", "_brief_obj_claim",
                     "_ingame_objective_worker", "_ingame_objective_tick", "_brief_ai_comment", "_brief_play_clip_plan",
                     "_brief_pseudo_live", "_brief_audio_key", "_brief_audio_put", "_brief_audio_get",
                     "_brief_audio_decode", "_speak_brief_line",
                     "_brief_side_of", "_brief_lane_slot", "_brief_bot_lane", "_brief_item_value",
                     "_brief_team_gold", "_brief_comp_traits", "_brief_comp_summary"):
            node = _DEFS.get(name)
            assert node is not None, f"{name} 를 squad_analyzer.py 에서 찾지 못했습니다"
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), SRC, "exec"), self.ns)

    def __getitem__(self, k):
        return self.ns[k]


def spell(*raw):
    return {"summonerSpellOne": {"rawDisplayName": raw[0]} if raw else {},
            "summonerSpellTwo": {"rawDisplayName": raw[1]} if len(raw) > 1 else {}}


def make_live():
    live = [
        {"puuid": "p1", "riotIdGameName": "우리미드", "team": "ORDER", "position": "MIDDLE",
         "championName": "Ahri", "summonerSpells": spell("GeneratedTip_SummonerSpell_SummonerFlash", "SummonerDot")},
        {"puuid": "e1", "riotIdGameName": "제드장인", "team": "CHAOS", "position": "MIDDLE",
         "championName": "Zed", "summonerSpells": spell("SummonerFlash", "SummonerTeleport")},
        {"puuid": "e2", "riotIdGameName": "상대원딜", "team": "CHAOS", "position": "BOTTOM",
         "championName": "Zeri", "summonerSpells": spell("SummonerFlash", "SummonerBarrier")},
        # [v84.32] 바텀 2:2 네 챔피언 — 아군 원딜·서폿 / 상대 원딜·서폿
        {"puuid": "p3", "riotIdGameName": "우리원딜", "team": "ORDER", "position": "BOTTOM",
         "championName": "케이틀린", "summonerSpells": spell("SummonerFlash", "SummonerHeal")},
        {"puuid": "p4", "riotIdGameName": "우리서폿", "team": "ORDER", "position": "UTILITY",
         "championName": "룩스", "summonerSpells": spell("SummonerFlash", "SummonerDot")},
        {"puuid": "e3", "riotIdGameName": "적원딜", "team": "CHAOS", "position": "BOTTOM",
         "championName": "이즈리얼", "summonerSpells": spell("SummonerFlash", "SummonerBarrier")},
        {"puuid": "e4", "riotIdGameName": "적서폿", "team": "CHAOS", "position": "UTILITY",
         "championName": "레오나", "summonerSpells": spell("SummonerFlash", "SummonerDot")},
    ]
    for i in range(7):
        live.append({"puuid": f"x{i}", "riotIdGameName": f"플레이어{i}", "team": "ORDER" if i % 2 else "CHAOS",
                     "position": "TOP", "championName": "Lux", "summonerSpells": spell("SummonerFlash")})
    return live


def make_live_gold():
    """정확히 5:5 — 팀 아이템 가치·킬·CS 가 계산되는 라이브 목록(블루 8,500 / 레드 11,900)."""
    blue_items = [1300, 2100, 1500, 2800, 800]
    red_items = [2500, 3000, 2000, 3200, 1200]
    blue_kills = [1, 2, 3, 1, 0]
    red_kills = [2, 3, 2, 4, 1]
    blue_cs = [80, 65, 90, 75, 15]
    red_cs = [85, 80, 95, 85, 20]
    out = []
    for i in range(5):
        out.append({"puuid": f"b{i}", "riotIdGameName": f"블루{i}", "team": "ORDER", "position": "TOP",
                    "championName": "Lux", "summonerSpells": spell("SummonerFlash"),
                    "items": [{"itemID": 1000 + i, "price": blue_items[i], "count": 1}],
                    "scores": {"kills": blue_kills[i], "deaths": 1, "assists": 1, "creepScore": blue_cs[i]}})
        out.append({"puuid": f"r{i}", "riotIdGameName": f"레드{i}", "team": "CHAOS", "position": "TOP",
                    "championName": "Lux", "summonerSpells": spell("SummonerFlash"),
                    "items": [{"itemID": 2000 + i, "price": red_items[i], "count": 1}],
                    "scores": {"kills": red_kills[i], "deaths": 1, "assists": 1, "creepScore": red_cs[i]}})
    return out


def bottom_ctx(env):
    """바텀 원딜(p3) 시점 ctx — 상대 원딜 e3, 서폿 e4."""
    return {
        "my_side": "blue", "my_puuid": "p3", "blue": [(P("우리원딜#KR1", "p3", "BOTTOM"), S(0)),
                                                       (P("우리서폿#KR1", "p4", "UTILITY"), S(0))],
        "red": [(P("적원딜#KR1", "e3", "BOTTOM"), S(0)), (P("적서폿#KR1", "e4", "UTILITY"), S(0))],
        "live": [lp for lp in make_live() if lp.get("puuid") != "e2"],   # 상대 바텀은 e3·e4 뿐
        "blue_wr": 52, "game_time": 20,
        "champs": {"blue": ["케이틀린", "룩스", "아리", "리 신", "가렌"],
                   "red": ["이즈리얼", "레오나", "제드", "바이", "노틸러스"]},
        "cidx": {"by_pu": {}, "nm2pu": {}},
    }


P = lambda name, puuid, pos="TOP": {"name": name, "puuid": puuid, "chosen_pos_icon": pos}
S = lambda sv=0: {"streak_val": sv, "games": 20, "overall_wr": 0.5}
MP3 = b"ID3\x04\x00\x00\x00\x00\x00\x00" + b"\xff\xfb\x90\x64" + b"\x00" * 200


def ctx_for(env):
    live = make_live()
    return {
        "my_side": "blue", "my_puuid": "p1", "blue": [(P("우리미드#KR1", "p1", "MIDDLE"), S(3)),
                                                       (P("우리탑#KR1", "p2"), S(0))],
        "red": [(P("제드장인#KR1", "e1", "MIDDLE"), S(4)), (P("상대원딜#KR1", "e2", "BOTTOM"), S(0))],
        "live": live, "blue_wr": 57, "game_time": 15,
        "champs": {"blue": ["아리", "리 신", "제리", "럭스", "바이"], "red": ["제드", "제리", "럭스", "바이", "아리"]},
        "cidx": {"by_pu": {"e2": {"name": "상대원딜#KR1", "pos": {"TOP": 8, "BOTTOM": 2}}}, "nm2pu": {}},
    }


class ProBriefTest(unittest.TestCase):
    # ── ① 스펠 추출 ───────────────────────────────────────────────
    def test_live_spells_korean_names(self):
        env = Env()
        self.assertEqual(env["_brief_live_spells"](make_live()[0]), ["점멸", "점화"])
        self.assertEqual(env["_brief_live_spells"]({"summonerSpells": spell("SummonerTeleport")}), ["순간이동"])
        self.assertEqual(env["_brief_live_spells"]({"summonerSpells": {
            "summonerSpellOne": {"displayName": "Barrier"}, "summonerSpellTwo": {}}}), ["보호막"])
        self.assertEqual(env["_brief_live_spells"]({}), [])

    # ── ② payload ────────────────────────────────────────────────
    def test_payload_has_me_lane_champs_twist_streaks(self):
        env = Env(voice_pack="winter")
        pl = env["_brief_pro_payload"](ctx_for(env), event="start")
        self.assertEqual(pl["event"], "start")
        self.assertEqual(pl["voice_pack"], "gyeoul", "겨울 팩은 서버 규격 gyeoul 로 보낸다")
        self.assertEqual(pl["me"]["champion"], "아리")
        self.assertEqual(pl["me"]["position"], "미드")
        self.assertEqual(pl["me"]["spells"], ["점멸", "점화"])
        self.assertEqual(pl["me"]["lane_enemy"]["champion"], "제드")
        self.assertEqual(pl["me"]["lane_enemy"]["position"], "미드")
        self.assertEqual(pl["me"]["lane_enemy"]["spells"], ["점멸", "순간이동"])
        self.assertEqual(pl["ally_champs"], ["아리", "리신", "제리", "럭스", "바이"])
        self.assertEqual(pl["enemy_champs"], ["제드", "제리", "럭스", "바이", "아리"])
        self.assertEqual(pl["enemy_twist"], {"name": "상대원딜", "role": "원딜", "main": "탑"})
        self.assertTrue(any(s["side"] == "enemy" and s["name"] == "제드장인" and s["n"] == 4 and s["kind"] == "win"
                            for s in pl["streaks"]))
        self.assertIn("AP 딜 없음", pl["gaps"])
        self.assertIn("상대 포킹 강함", pl["threats"])
        self.assertFalse(any(k == "token" for k in pl.keys()), "토큰은 요청 직전에만 붙인다")
        self.assertTrue(env["_PRO_BRIEF_URL"].endswith("/pro/ingame_brief"))

    # ── ②b [v84.32] 바텀 2:2 네 챔피언 ──────────────────────────
    def test_bottom_lane_payload_has_four_champions(self):
        env = Env(voice_pack="ari")
        pl = env["_brief_pro_payload"](bottom_ctx(env), event="start")
        self.assertEqual(pl["me"]["champion"], "케틀", "한국 서버 줄임말로 보낸다")
        self.assertEqual(pl["me"]["position"], "원딜")
        self.assertEqual(pl["me"]["spells"], ["점멸", "회복"])
        self.assertEqual(pl["me"]["lane_enemy"]["champion"], "이즈")
        self.assertEqual(pl["me"]["lane_enemy"]["spells"], ["점멸", "보호막"])
        bl = pl.get("bot_lane") or {}
        self.assertEqual([(s["position"], s["champion"]) for s in bl.get("ally") or []],
                         [("원딜", "케틀"), ("서폿", "럭스")])
        self.assertEqual([(s["position"], s["champion"]) for s in bl.get("enemy") or []],
                         [("원딜", "이즈"), ("서폿", "레오나")])
        self.assertEqual(bl["ally"][0]["spells"], ["점멸", "회복"])
        self.assertEqual(bl["enemy"][1]["spells"], ["점멸", "점화"])
        self.assertEqual(bl["enemy"][0]["position"], "원딜")

    def test_non_bottom_has_no_bot_lane(self):
        env = Env()
        pl = env["_brief_pro_payload"](ctx_for(env), event="start")
        self.assertNotIn("bot_lane", pl)

    # ── ②c [v84.32] 글로벌 골드·조합 특성 ────────────────────────
    def test_item_value_and_team_gold(self):
        env = Env()
        live = make_live_gold()
        self.assertEqual(env["_brief_item_value"](live[0]), 1300)
        self.assertEqual(env["_brief_item_value"]({"items": [{"price": 500, "count": 2}, {"price": 0, "count": 1}]}), 1000)
        g = env["_brief_team_gold"](live, "blue")
        self.assertEqual(g["item_ally"], 8500)
        self.assertEqual(g["item_enemy"], 11900)
        self.assertEqual(g["item_diff"], -3400)
        self.assertEqual(g["kill_diff"], -5)
        self.assertEqual(g["cs_diff"], -40)
        self.assertEqual(g["est_diff"], -5700)      # -3400 - 1500 - 800
        self.assertEqual(g["leader"], "enemy")
        self.assertEqual(g["lead"], 5700)
        gr = env["_brief_team_gold"](live, "red")
        self.assertEqual(gr["est_diff"], 5700)
        self.assertEqual(gr["leader"], "ally")
        self.assertEqual(env["_brief_team_gold"]([], "blue"), {})
        self.assertEqual(env["_brief_team_gold"](live, ""), {})

    def test_comp_traits_labels(self):
        env = Env()
        checks = [("한타·이니시형", {"engage": 2}), ("한타·이니시형", {"engage": 1, "tank": 1, "hardcc": 1}),
                  ("포킹·대치형", {"poke": 2}), ("암살·픽형", {"assassin": 2}),
                  ("스플릿·사이드형", {"split": 2}), ("후반 스케일링형", {"scaling": 2})]
        for want, counts in checks:
            self.assertIn(want, env["_brief_comp_traits"](counts))
        self.assertIn("보호·힐 조합", env["_brief_comp_traits"]({"enchanter": 1}))
        self.assertEqual(env["_brief_comp_traits"]({}), [])

    def test_payload_has_gold_and_comp_for_objective(self):
        env = Env()
        ctx = ctx_for(env)
        ctx["live"] = make_live_gold()
        pl = env["_brief_pro_payload"](ctx, event="objective",
                                       objective={"type": "dragon", "label": "첫 드래곤", "seconds": 32})
        self.assertEqual(pl["gold"]["est_diff"], -5700)
        self.assertEqual(pl["gold"]["leader"], "enemy")
        self.assertEqual(pl["comp"]["ally"]["engage"], 2)
        self.assertEqual(pl["comp"]["enemy"]["poke"], 2)
        self.assertIn("한타·이니시형", pl["comp"]["ally_traits"])
        self.assertIn("포킹·대치형", pl["comp"]["enemy_traits"])

    def test_host_prompts_new_directions(self):
        env = Env(voice_pack="ari")
        pl = env["_brief_pro_payload"](bottom_ctx(env), event="start")
        sy, usr = env["_brief_host_prompt"](pl)
        self.assertIn("라인전 상성", sy)
        self.assertIn("4개 챔피언", sy)
        self.assertIn("2:2", sy)
        self.assertIn("2렙 킬각", sy)          # 금지 문구로 들어간다
        self.assertIn("[바텀 2:2]", usr)
        for c in ("케틀", "럭스", "이즈", "레오나"):
            self.assertIn(c, usr)
        for c in ("케이틀린", "룩스", "이즈리얼"):
            self.assertNotIn(c, usr, "긴 정식 이름·'룩스' 오타가 프롬프트에 남으면 안 된다")
        self.assertIn("한국 서버 줄임말", sy)
        self.assertIn("룩스", sy, "'럭스'를 '룩스'로 쓰지 말라는 규칙")
        self.assertIn("케틀", sy)
        obj = env["_brief_pro_payload"](ctx_for(env), event="objective",
                                         objective={"type": "dragon", "label": "첫 드래곤", "seconds": 32})
        obj["gold"] = {"item_ally": 31000, "item_enemy": 27500, "item_diff": 3500, "est_diff": 4400,
                       "kill_diff": 3, "cs_diff": 20, "leader": "ally"}
        obj["comp"] = {"ally": {"engage": 2, "tank": 2, "hardcc": 2}, "enemy": {"poke": 2, "ranged": 3},
                       "ally_traits": ["한타·이니시형"], "enemy_traits": ["포킹·대치형"]}
        sy2, usr2 = env["_brief_host_prompt"](obj)
        self.assertIn("글로벌 골드", sy2)
        self.assertIn("조합 특성", sy2)
        self.assertIn("선점", sy2)
        self.assertIn("[팀 골드]", usr2)
        self.assertIn("31,000", usr2)
        self.assertIn("4,400", usr2)
        self.assertIn("한타·이니시형", usr2)
        self.assertIn("포킹·대치형", usr2)

    def test_objective_worker_refreshes_live_for_gold(self):
        env = Env()
        env["_BRIEF_CTX"].update(ctx_for(env))          # 시작 때 live(아이템 없음)가 캐시돼 있어도
        env.live_data = {"gamestats": {"gameTime": 270}, "playerlist": make_live_gold()}
        env["_ingame_objective_worker"]("id:91")
        req = env.requests.calls[-1]["json"]
        self.assertEqual(req["gold"]["est_diff"], -5700)    # 그 시점 live 로 새로 계산
        self.assertEqual(req["gold"]["leader"], "enemy")
        self.assertIn("comp", req)

    def test_payload_voice_pack_mapping(self):
        for pack, want in (("ari", "ari"), ("hee", "hee"), ("winter", "gyeoul"), ("default", "default"), ("weird", "default")):
            env = Env(voice_pack=pack)
            self.assertEqual(env["_brief_pro_payload"](ctx_for(env), event="start")["voice_pack"], want)

    # ── ③④ 서버 호출·권한 ────────────────────────────────────────
    def test_no_token_silently_disabled(self):
        env = Env()
        env.token[0] = None
        env.host_key[0] = None
        out = env["_brief_ai_comment"](ctx_for(env))
        self.assertEqual(out, "")
        self.assertEqual(env.requests.calls, [], "권한 없으면 서버도 호출하지 않는다")
        self.assertEqual(env.host_ai_calls, [], "권한 없으면 로컬 Claude 도 호출하지 않는다")

    def test_token_calls_server_and_returns_text(self):
        env = Env()
        out = env["_brief_ai_comment"](ctx_for(env))
        self.assertIn("제드", out)
        self.assertEqual(len(env.requests.calls), 1)
        call = env.requests.calls[0]
        self.assertEqual(call["url"], env["_PRO_BRIEF_URL"])
        self.assertEqual(call["json"]["token"], "tok-abc")
        self.assertEqual(call["json"]["who"], "p1")
        self.assertEqual(call["json"]["me"]["champion"], "아리")

    def test_server_403_or_error_is_silent(self):
        env = Env()
        env.requests.mode = "403"
        self.assertEqual(env["_brief_ai_comment"](ctx_for(env)), "")
        env.requests.mode = "boom"
        self.assertEqual(env["_brief_ai_comment"](ctx_for(env)), "")

    def test_server_text_is_cleaned_and_capped(self):
        env = Env()
        env.requests.next_text = "**" + ("가" * 200) + "**"
        out = env["_brief_pro_ai_comment"]({"event": "start"}, who="p1")
        self.assertLessEqual(len(out), 160)
        self.assertNotIn("*", out)
        env.requests.next_text = "짧은 문장입니다."
        self.assertEqual(env["_brief_pro_ai_comment"]({"event": "objective"}, who="p1"), "짧은 문장입니다.")

    # ── ⑤ 호스트 경로 ────────────────────────────────────────────
    def test_host_key_only_uses_local_claude(self):
        env = Env()
        env.token[0] = None
        env.host_key[0] = "sk-host"
        out = env["_brief_ai_comment"](ctx_for(env))
        self.assertEqual(out, "호스트 전략 문장.")
        self.assertEqual(env.requests.calls, [], "호스트 모드는 서버를 부르지 않는다")
        self.assertEqual(len(env.host_ai_calls), 1)
        sy, usr, cap = env.host_ai_calls[0]
        self.assertEqual(cap, 160)
        self.assertIn("160자", sy)
        self.assertIn("아리", usr)       # 내 챔프
        self.assertIn("제드", usr)       # 맞라이너
        self.assertIn("점화", usr)       # 맞라이너 스펠
        self.assertIn("상대 라인 꼬임", usr)
        self.assertIn("겨울 보이스", sy)   # winter → gyeoul 말투

    def test_host_objective_prompt_is_short_call(self):
        env = Env()
        pl = env["_brief_pro_payload"](ctx_for(env), event="objective",
                                       objective={"type": "dragon", "label": "첫 드래곤", "seconds": 32})
        sy, usr = env["_brief_host_prompt"](pl)
        self.assertIn("90자", sy)
        self.assertIn("첫 드래곤", usr)
        self.assertIn("32초", usr)

    # ── ⑥ 오브젝트 타이머 ────────────────────────────────────────
    def test_objective_due_windows(self):
        env = Env()
        due = env["_brief_objective_due"](270)       # 드래곤 300-270=30
        self.assertEqual([d["key"] for d in due], ["dragon"])
        self.assertEqual(due[0]["seconds"], 30)
        self.assertEqual(env["_brief_objective_due"](300), [])          # 이미 스폰 시각
        self.assertEqual([d["key"] for d in env["_brief_objective_due"](440)], ["voidgrubs"])   # 480-440=40
        self.assertEqual([d["key"] for d in env["_brief_objective_due"](860)], ["herald"])      # 900-860=40
        self.assertEqual([d["key"] for d in env["_brief_objective_due"](1160)], ["baron"])      # 1200-1160=40
        self.assertEqual(env["_brief_objective_due"](100), [])
        self.assertEqual(env["_brief_objective_due"](270, {"dragon"}), [])   # 이미 콜한 건 제외
        self.assertEqual(env["_brief_objective_due"](None), [])

    def test_objective_claim_once_per_game(self):
        env = Env()
        self.assertTrue(env["_brief_obj_claim"]("id:1", "dragon"))
        self.assertFalse(env["_brief_obj_claim"]("id:1", "dragon"))
        self.assertTrue(env["_brief_obj_claim"]("id:1", "voidgrubs"))
        self.assertTrue(env["_brief_obj_claim"]("id:2", "dragon"))

    # ── ⑦⑧ 오브젝트 워커·tick ────────────────────────────────────
    def test_objective_worker_speaks_once(self):
        env = Env()
        env["_BRIEF_CTX"].update(ctx_for(env))
        env.live_data = {"gamestats": {"gameTime": 270}, "playerlist": make_live()}
        env.requests.next_text = "드래곤 30초 뒤예요, 미드 라인 밀고 먼저 와드 박고 합류하세요."
        env["_ingame_objective_worker"]("id:77")
        self.assertEqual(env.spoken, ["드래곤 30초 뒤예요, 미드 라인 밀고 먼저 와드 박고 합류하세요."])
        req = env.requests.calls[-1]["json"]
        self.assertEqual(req["event"], "objective")
        self.assertEqual(req["objective"]["type"], "dragon")
        self.assertEqual(req["objective"]["seconds"], 30)
        env["_ingame_objective_worker"]("id:77")      # 두 번째 — 같은 오브젝트는 다시 안 읽는다
        self.assertEqual(len(env.spoken), 1)

    def test_objective_worker_needs_permission(self):
        env = Env()
        env.token[0] = None
        env.host_key[0] = None
        env.live_data = {"gamestats": {"gameTime": 270}, "playerlist": make_live()}
        env["_ingame_objective_worker"]("id:78")
        self.assertEqual(env.spoken, [])
        self.assertEqual(env.requests.calls, [])

    def test_objective_worker_next_objective_still_works(self):
        env = Env()
        env["_BRIEF_CTX"].update(ctx_for(env))
        env.live_data = {"gamestats": {"gameTime": 270}}
        env["_ingame_objective_worker"]("id:79")
        self.assertEqual(len(env.spoken), 1)
        env.live_data = {"gamestats": {"gameTime": 440}}      # 같은 판, 공허유충 차례
        env["_ingame_objective_worker"]("id:79")
        self.assertEqual(len(env.spoken), 2)

    def test_objective_tick_off_without_permission(self):
        env = Env()
        env.token[0] = None
        env.host_key[0] = None
        self.assertEqual(env["_ingame_objective_tick"](7, [], [], 1), "off")
        self.assertEqual(env.threading.started, [], "권한 없으면 스레드도 안 띄운다")

    def test_objective_tick_starts_thread_with_token(self):
        env = Env()
        self.assertEqual(env["_ingame_objective_tick"](7, [], [], 1), "started")
        self.assertEqual(len(env.threading.started), 1)
        self.assertEqual(env["_ingame_objective_tick"](7, [], [], 1), "busy")
        env["_OBJ_STATE"]["pending"] = False
        env["_OBJ_STATE"]["last_try"] = time.time() - 10
        self.assertEqual(env["_ingame_objective_tick"](7, [], [], 1), "started")
        self.assertEqual(len(env.threading.started), 2)

    # ── ⑨ text 는 뉴럴 TTS ───────────────────────────────────────
    def test_play_clip_plan_speaks_text_after_clips(self):
        env = Env()
        self.assertTrue(env["_brief_play_clip_plan"]([("clip", 1), ("text", "맞춤 전략 문장.")]))
        self.assertEqual(env.mci, ["/fake/clip1.mp3"])
        self.assertEqual(env.spoken, ["맞춤 전략 문장."])

    # ── ⑨b 로딩창(GameStart) 브리핑에도 스펠이 들어간다 ───────────
    def test_pseudo_live_gets_lcu_spells_at_loading(self):
        env = Env()
        blue = [P("우리미드#KR1", "p1", "MIDDLE"), P("우리탑#KR1", "p2", "TOP")]
        red = [P("제드장인#KR1", "e1", "MIDDLE")]
        ps = env["_brief_pseudo_live"](blue, red, {"p1": 1, "e1": 238},
                                       {"p1": {"spell1Id": 4, "spell2Id": 14},
                                        "e1": {"spell1Id": 4, "spell2Id": 12}})
        self.assertEqual(env["_brief_live_spells"](ps[0]), ["점멸", "점화"])
        self.assertEqual(env["_brief_live_spells"](ps[2]), ["점멸", "순간이동"])
        self.assertEqual(ps[0]["championName"], "아리")
        self.assertEqual(ps[2]["championName"], "제드")
        # (s1, s2) 튜플 형태와 로스터의 spell1Id 필드도 받는다
        ps2 = env["_brief_pseudo_live"]([dict(P("우리미드#KR1", "p1", "MIDDLE"), spell1Id=6, spell2Id=7)], [],
                                        {"p1": 1}, None)
        self.assertEqual(env["_brief_live_spells"](ps2[0]), ["유체화", "회복"])
        ps3 = env["_brief_pseudo_live"](blue, red, {"p1": 1}, {"p1": (4, 14)})
        self.assertEqual(env["_brief_live_spells"](ps3[0]), ["점멸", "점화"])
        self.assertEqual(env["_brief_live_spells"](ps3[1]), [])       # 스펠 정보 없으면 빈 값

    def test_loading_payload_has_lane_spells(self):
        env = Env()
        live = env["_brief_pseudo_live"]([P("우리미드#KR1", "p1", "MIDDLE")], [P("제드장인#KR1", "e1", "MIDDLE")],
                                         {"p1": 1, "e1": 238},
                                         {"p1": {"spell1Id": 4, "spell2Id": 14},
                                          "e1": {"spell1Id": 4, "spell2Id": 12}})
        ctx = {"my_side": "blue", "my_puuid": "p1", "blue": [], "red": [], "live": live, "game_time": 0}
        pl = env["_brief_pro_payload"](ctx, event="start")
        self.assertEqual(pl["me"]["champion"], "아리")
        self.assertEqual(pl["me"]["spells"], ["점멸", "점화"])       # 소환사 주문까지 (점멸·점화 순)
        self.assertEqual(pl["me"]["lane_enemy"]["champion"], "제드")
        self.assertEqual(pl["me"]["lane_enemy"]["spells"], ["점멸", "순간이동"])

    # ── ⑨c 보이스 팩 음성(Fish mp3 · audio_b64) ──────────────────
    def test_server_audio_is_kept_for_the_sentence(self):
        env = Env()
        env.requests.next_text = "상대 제드가 점화예요, 2렙 킬각만 조심해요."
        env.requests.audio_b64 = base64.b64encode(MP3).decode("ascii")
        out = env["_brief_pro_ai_comment"]({"event": "start", "voice_pack": "ari"}, who="p1")
        self.assertEqual(out, env.requests.next_text)
        self.assertEqual(env["_brief_audio_get"](out), MP3)

    def test_request_timeout_is_longer_for_voice_packs(self):
        env = Env()
        env["_brief_pro_ai_comment"]({"event": "start", "voice_pack": "ari"}, who="p1")
        self.assertEqual(env.requests.calls[-1]["timeout"], env["_PRO_BRIEF_TIMEOUT_AUDIO"])
        env["_brief_pro_ai_comment"]({"event": "start", "voice_pack": "default"}, who="p1")
        self.assertEqual(env.requests.calls[-1]["timeout"], env["_PRO_BRIEF_TIMEOUT"])

    def test_speak_brief_line_plays_pack_audio(self):
        env = Env()
        played = []

        def fake_mci(path):
            with open(path, "rb") as f:
                played.append((path, f.read()))
            return True

        env.ns["_brief_mci_play"] = fake_mci
        env["_brief_audio_put"]("보이스 팩 문장입니다.", MP3)
        self.assertTrue(env["_speak_brief_line"]("보이스 팩 문장입니다."))
        self.assertEqual(len(played), 1)
        self.assertEqual(played[0][1], MP3)
        self.assertTrue(played[0][0].endswith(".mp3"))
        self.assertEqual(env.spoken, [], "보이스 팩 음성이 있으면 뉴럴 TTS 로 읽지 않는다")
        self.assertFalse(os.path.exists(played[0][0]), "임시 mp3 는 재생 뒤 지운다")

    def test_speak_brief_line_falls_back_to_neural(self):
        env = Env()
        self.assertTrue(env["_speak_brief_line"]("음성 없는 문장입니다."))
        self.assertEqual(env.spoken, ["음성 없는 문장입니다."])
        self.assertEqual(env.mci, [])

    def test_speak_brief_line_falls_back_when_play_fails(self):
        env = Env()
        env.ns["_brief_mci_play"] = lambda p: False
        env["_brief_audio_put"]("재생 실패 문장입니다.", MP3)
        self.assertTrue(env["_speak_brief_line"]("재생 실패 문장입니다."))
        self.assertEqual(env.spoken, ["재생 실패 문장입니다."])

    def test_bad_or_huge_audio_is_ignored(self):
        env = Env()
        env.requests.next_text = "깨진 음성 문장입니다."
        env.requests.audio_b64 = "!!!not-base64!!!"
        out = env["_brief_pro_ai_comment"]({"event": "start", "voice_pack": "ari"}, who="p1")
        self.assertEqual(env["_brief_audio_get"](out), b"")
        self.assertEqual(env["_brief_audio_decode"](base64.b64encode(b"x" * (env["_PRO_BRIEF_AUDIO_MAX_BYTES"] + 10)).decode()), b"")
        self.assertEqual(env["_brief_audio_decode"](""), b"")

    def test_audio_cache_keeps_only_recent_lines(self):
        env = Env()
        for i in range(env["_BRIEF_AUDIO_MAX"] + 3):
            env["_brief_audio_put"](f"문장 {i}", MP3)
        self.assertEqual(len(env["_BRIEF_AUDIO"]), env["_BRIEF_AUDIO_MAX"])
        self.assertEqual(env["_brief_audio_get"]("문장 0"), b"")

    def test_play_clip_plan_uses_pack_audio_for_text(self):
        env = Env()
        env["_brief_audio_put"]("맞춤 전략 문장.", MP3)
        self.assertTrue(env["_brief_play_clip_plan"]([("clip", 1), ("text", "맞춤 전략 문장.")]))
        self.assertEqual(len(env.mci), 2)          # 클립 1 + 보이스 팩 음성 1
        self.assertEqual(env.spoken, [], "보이스 팩 음성이면 뉴럴 TTS 로 읽지 않는다")

    def test_objective_worker_uses_pack_audio(self):
        env = Env()
        env["_BRIEF_CTX"].update(ctx_for(env))
        env.live_data = {"gamestats": {"gameTime": 270}, "playerlist": make_live()}
        env.requests.next_text = "드래곤 30초 뒤예요, 미드 밀고 와드 박고 합류하세요."
        env.requests.audio_b64 = base64.b64encode(MP3).decode("ascii")
        env["_ingame_objective_worker"]("id:88")
        self.assertEqual(env.spoken, [])
        self.assertEqual(len(env.mci), 1)

    # ── ⑩ 소스 연결·명칭 ─────────────────────────────────────────
    # ── ⑩b [v84.33] 한국 서버 챔피언 줄임말 · 룩스→럭스 교정 ────────
    def test_champ_kr_short_mapping(self):
        env = Env()
        short = env["_brief_champ_short"]
        for long_name, want in (("케이틀린", "케틀"), ("이즈리얼", "이즈"), ("블리츠크랭크", "블츠"),
                                ("말파이트", "말파"), ("트위스티드 페이트", "트페"), ("미스 포츈", "미포"),
                                ("아우렐리온 솔", "아우솔"), ("누누와 윌럼프", "누누"),
                                ("레나타 글라스크", "레나타"), ("마스터 이", "마이"), ("자르반 4세", "자르반"),
                                ("트린다미어", "트린"), ("블라디미르", "블라디"), ("하이머딩거", "하딩"),
                                ("볼리베어", "볼베"), ("피들스틱", "피들"), ("모데카이저", "모데"),
                                ("카시오페아", "카시"), ("아펠리오스", "아펠"), ("레넥톤", "레넥"),
                                ("그라가스", "글가"), ("카타리나", "카타"), ("트리스타나", "트타"),
                                ("알리스타", "알리"), ("노틸러스", "노틸"), ("마오카이", "마오"),
                                ("리 신", "리신"), ("신 짜오", "신짜오"), ("탐 켄치", "탐켄치")):
            self.assertEqual(short(long_name), want, long_name)
        self.assertEqual(short("룩스"), "럭스", "'룩스' 오타는 '럭스'로")
        self.assertEqual(short("트위스티드페이트"), "트페", "공백 없는 표기도 변환")
        self.assertEqual(short("미스포츈"), "미포")
        self.assertEqual(short("자르반4세"), "자르반")

    def test_kr_fix_postprocesses_ai_text(self):
        env = Env()
        fixed = env["_brief_kr_fix"]("우리 케이틀린·룩스가 상대 이즈리얼·블리츠크랭크·말파이트를 상대로 좋아요.")
        for x in ("케틀", "럭스", "이즈", "블츠", "말파"):
            self.assertIn(x, fixed)
        for x in ("케이틀린", "룩스", "이즈리얼", "블리츠크랭크", "말파이트"):
            self.assertNotIn(x, fixed)
        env.requests.next_text = "바텀 2대2는 우리 케이틀린·룩스가 사거리 우위예요! 상대 이즈리얼·레오나가 들어오면 룩스 속박으로 받아치면서 먼저 밀어요!"
        out = env["_brief_pro_ai_comment"]({"event": "start", "voice_pack": "ari"}, who="p1")
        for x in ("케틀", "럭스", "이즈"):
            self.assertIn(x, out, "서버 응답도 분석기 후처리로 줄임말·럭스 보정")
        for x in ("케이틀린", "룩스", "이즈리얼"):
            self.assertNotIn(x, out)

    def test_objective_host_prompt_has_kr_rule(self):
        env = Env(voice_pack="gyeoul")
        pl = env["_brief_pro_payload"](ctx_for(env), event="objective",
                                        objective={"type": "dragon", "label": "첫 드래곤", "seconds": 32})
        sy, _usr = env["_brief_host_prompt"](pl)
        self.assertIn("한국 서버 줄임말", sy)
        self.assertIn("룩스", sy)

    def test_source_wiring_and_rename(self):
        self.assertIn("_ingame_objective_tick(session_game_id, temp_blue, temp_red, game_seq,", SRC_TEXT)
        self.assertIn("lock_spells=_brief_spells", SRC_TEXT)
        self.assertIn('spell1Id") or 0', SRC_TEXT)
        self.assertIn("_brief_pseudo_live(blue, red, lock, lspells)", SRC_TEXT)
        self.assertIn("if current_phase == \"InProgress\":", SRC_TEXT)
        self.assertIn("_ingame_objective_worker", SRC_TEXT)
        self.assertIn("INGAME_BRIEF_MAX_CHARS = 160", SRC_TEXT)
        self.assertIn("/pro/ingame_brief", SRC_TEXT)
        self.assertNotIn("고스트밴픽왕", SRC_TEXT)
        self.assertIn("스해분PRO", SRC_TEXT)
        # 기본값: ingame_brief_ari 등 기존 설정은 그대로 유지
        self.assertIn('"ingame_tts_briefing": True', SRC_TEXT)


class WebCopyTest(unittest.TestCase):
    def _read(self, name):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            return f.read()

    def test_web_pages_renamed(self):
        for fn in ("index.html", "coach.html", "analyzer.html"):
            t = self._read(fn)
            self.assertNotIn("고스트밴픽왕", t, fn)
            self.assertIn("스해분PRO", t, fn)

    def test_coach_page_describes_new_ai_briefing(self):
        """coach.html(2026-12-16 다이어트판) — AI 브리핑·오브젝트 콜·보이스 팩 안내가 남아 있는지."""
        t = self._read("coach.html")
        self.assertIn("<title>스해분PRO — SQUAD.GG</title>", t)
        for k in ("인게임 AI 전략 브리핑", "오브젝트 콜", "드래곤", "전령", "바론",
                  "맞라이너", "라인전 상성", "보이스 팩", "기본(하윤)", "아리", "Heeッ", "겨울",
                  "스해분PRO 구독 토큰", "AI 브리핑 예시 음성"):
            self.assertIn(k, t, f"coach.html 에 '{k}' 설명이 있어야 한다")
        self.assertNotIn("고스트밴픽왕", t)
        # [v84.32] 설명 문구·예시 음성 3종 — 시작=라인전 상성(바텀 2:2) / 오브젝트=골드·조합 전술
        for k in ("라인전 상성", "2:2", "글로벌 골드", "조합 특성", "sample_ari_briefing.mp3",
                  "sample_hee_objective.mp3", "sample_gyeoul_objective.mp3", "케틀", "럭스", "이즈", "포킹"):
            self.assertIn(k, t, f"coach.html 에 '{k}' 설명이 있어야 한다")
        for k in ("룩스", "케이틀린", "이즈리얼"):
            self.assertNotIn(k, t, f"coach.html 에 긴 이름·오타 '{k}' 가 남으면 안 된다")
        self.assertNotIn("2렙 킬각", t)
        self.assertNotIn("sample_gyeoul_briefing.mp3", t)
        for fn in ("sample_ari_briefing.mp3", "sample_hee_objective.mp3", "sample_gyeoul_objective.mp3"):
            pth = os.path.join(ROOT, "audio", "coach", fn)
            self.assertTrue(os.path.exists(pth) and os.path.getsize(pth) > 50000, fn)

    def test_index_and_analyzer_point_to_new_features(self):
        idx = self._read("index.html")
        self.assertIn('href="coach.html"', idx)
        self.assertIn("스해분PRO — 밴·픽 AI 추천부터 인게임 AI 브리핑·오브젝트 콜까지", idx)
        an = self._read("analyzer.html")
        self.assertIn("인게임 AI 브리핑", an)
        self.assertIn("오브젝트 콜", an)


if __name__ == "__main__":
    unittest.main(verbosity=2)
