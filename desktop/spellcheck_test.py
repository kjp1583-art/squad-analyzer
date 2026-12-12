# -*- coding: utf-8 -*-
"""스펠체크 단독 프로그램(spellcheck.py) 시험 — 윈도가 아니어도 돈다.
확인: 타이머·클립보드 문구·새 게임 초기화·UP 알림 1회·상대 챔피언 찾기·음성 파일 우선순위·
      설정 저장/복구·음성 팩 파일이 저장소에 다 있는지·spec 이 그 폴더를 번들하는지,
      그리고 tkinter·화면이 있으면(예: xvfb-run) 설정 창과 오버레이를 실제로 띄워 본다.
      python desktop/spellcheck_test.py
"""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spellcheck as sc  # noqa: E402

PL = [
    {"riotId": "나#KR1", "summonerName": "나", "team": "ORDER", "position": "MIDDLE",
     "championName": "아리", "rawChampionName": "game_character_displayname_Ahri"},
    {"riotId": "상대탑#KR1", "team": "CHAOS", "position": "TOP",
     "championName": "가렌", "rawChampionName": "game_character_displayname_Garen"},
    {"riotId": "상대정글#KR1", "team": "CHAOS", "position": "JUNGLE",
     "championName": "리 신", "rawChampionName": "game_character_displayname_LeeSin"},
    {"riotId": "우리탑#KR1", "team": "ORDER", "position": "TOP",
     "championName": "다리우스", "rawChampionName": "game_character_displayname_Darius"},
]


class FakeLive:
    def __init__(self, t=600):
        self.t = t

    def game_time(self):
        return self.t

    def me(self):
        return "나#KR1"

    def enemy(self, pos_key):
        return sc.enemy_champ(PL, "나#KR1", pos_key)


class FakeVoice:
    def __init__(self):
        self.said, self.beeps = [], 0

    def say(self, pos_kor, kind, vol=None, pack=None):
        self.said.append((pos_kor, kind))

    def beep(self):
        self.beeps += 1


class FakePortraits:
    def __init__(self):
        self.asked = []

    def prefetch(self, key):
        self.asked.append(key)

    def photo(self, key, size):
        return None


class CoreTest(unittest.TestCase):
    def test_mmss(self):
        self.assertEqual(sc.mmss(905), "15:05")
        self.assertEqual(sc.mmss(-3), "0:00")

    def test_enemy_champ(self):
        self.assertEqual(sc.enemy_champ(PL, "나#KR1", "TOP"), ("가렌", "Garen"))
        self.assertEqual(sc.enemy_champ(PL, "나#KR1", "JUNGLE"), ("리신", "LeeSin"))   # 공백 제거
        self.assertEqual(sc.enemy_champ(PL, "나#KR1", "UTILITY"), (None, None))
        self.assertEqual(sc.enemy_champ(PL, "모르는사람", "TOP"), (None, None))
        self.assertEqual(sc.enemy_champ(None, "나#KR1", "TOP"), (None, None))

    def test_clip_sorted_and_pruned(self):
        t = sc.SpellTracker()
        t.mark("JUNGLE", "리신", "LeeSin", 700, 300, 0)
        t.mark("TOP", "가렌", "Garen", 600, 300, 0)
        self.assertEqual(t.clip_text(650), "가렌 15:00 리신 16:40")
        self.assertEqual(t.clip_text(950), "리신 16:40")      # 가렌은 끝났으니 빠진다
        self.assertEqual(t.clip_text(1100), "")

    def test_new_game_resets(self):
        t = sc.SpellTracker()
        t.note_game_time(1500)
        t.mark("TOP", "가렌", None, 1500, 300, 0)
        t.note_game_time(1480)                              # 조금 되돌아간 건 같은 게임
        self.assertTrue(t.timers)
        t.note_game_time(30)                                # 크게 되돌아감 = 새 게임
        self.assertEqual(t.timers, {})
        self.assertEqual(t.ovl, {})

    def test_rows_up_once(self):
        t = sc.SpellTracker()
        t.mark("MIDDLE", "아리", "Ahri", 0, 300, 1000.0)
        rows, up = t.rows(1100.0)
        self.assertEqual([r[2] for r in rows], ["idle", "idle", "run", "idle", "idle"])
        self.assertEqual(rows[2][5], 200)
        self.assertEqual(up, [])
        rows, up = t.rows(1301.0)
        self.assertEqual(rows[2][2], "up"); self.assertEqual(up, ["미드"])
        rows, up = t.rows(1305.0)
        self.assertEqual(up, [])                            # 플온 음성은 한 번만
        rows, up = t.rows(1300.0 + sc.UP_HOLD + 1)
        self.assertEqual(rows[2][2], "idle")
        self.assertNotIn("MIDDLE", t.ovl)


class EngineTest(unittest.TestCase):
    def make(self, t=600, clip_ok=True):
        self.clips, self.diags = [], []
        self.voice, self.port = FakeVoice(), FakePortraits()
        self.tr = sc.SpellTracker()
        self.live = FakeLive(t)
        def clip(txt):
            self.clips.append(txt); return clip_ok
        return sc.Engine(self.tr, self.live, self.voice, self.port, clip=clip, diag=self.diags.append)

    def test_flash_marks_copies_and_speaks(self):
        e = self.make()
        e.press("TOP")
        self.assertEqual(self.clips, ["가렌 15:00"])
        self.assertEqual(self.voice.said, [("탑", "noflash")])
        self.assertEqual(self.port.asked, ["Garen"])
        self.assertEqual(self.voice.beeps, 0)                # 위치키는 비프 없음
        self.assertEqual(self.tr.seq, 1)

    def test_shift_is_cosmic(self):
        e = self.make()
        e.press("JUNGLE", shift=True)
        self.assertEqual(self.clips, [f"리신 {sc.mmss(600 + 272)}"])

    def test_unknown_enemy_falls_back(self):
        e = self.make()
        e.press("UTILITY")
        self.assertEqual(self.clips, ["sup 15:00"])

    def test_recopy_beeps(self):
        e = self.make()
        e.press("TOP"); e.press(recopy=True)
        self.assertEqual(self.clips, ["가렌 15:00", "가렌 15:00"])
        self.assertEqual(self.voice.beeps, 1)

    def test_not_in_game(self):
        e = self.make(t=None)
        e.press("TOP")
        self.assertEqual(self.clips, [])
        self.assertIn("게임 중이 아니에요", self.diags[-1])

    def test_nothing_to_copy(self):
        e = self.make()
        e.press(recopy=True)
        self.assertEqual(self.clips, [])
        self.assertIn("없어요", self.diags[-1])

    def test_clip_fail_reported(self):
        e = self.make(clip_ok=False)
        e.press("TOP")
        self.assertIn("실패", self.diags[-1])


class RevealAndNumpadTest(unittest.TestCase):
    """2026-12-12 클랜원 건의: 우클릭 숨김이 게임 중 복구 안 됨 · Shift+숫자패드로 우통."""

    def make(self, t=600):
        self.tr = sc.SpellTracker()
        self.live = FakeLive(t)
        return sc.Engine(self.tr, self.live, FakeVoice(), FakePortraits(), clip=lambda x: True, diag=lambda m: None)

    def test_recopy_reveals_even_out_of_game(self):
        e = self.make(t=None)
        e.press(recopy=True)
        self.assertEqual(self.tr.seq, 1)                    # 숨긴 오버레이를 꺼내는 신호

    def test_new_game_reveals(self):
        e = self.make(t=None)
        st = {"gt": None}
        self.assertFalse(e.poll_new_game(st))               # 게임 밖
        self.live.t = 5
        self.assertTrue(e.poll_new_game(st))                # 게임 시작
        self.live.t = 10
        self.assertFalse(e.poll_new_game(st))               # 같은 판은 다시 안 꺼낸다(우클릭 숨김 유지)
        self.live.t = 1500; e.poll_new_game(st); self.live.t = 3
        self.assertTrue(e.poll_new_game(st))                # 시각 역행 = 새 판
        self.assertEqual(self.tr.seq, 2)

    def test_tracker_new_game_bumps_seq(self):
        t = sc.SpellTracker()
        t.note_game_time(1200); t.note_game_time(30)
        self.assertEqual(t.seq, 1)

    def test_numpad_nav_mapping(self):
        f = sc.numpad_nav
        # NumLock 켜짐 + Shift+숫자패드1 → 윈도가 End(확장키 아님)로 보냄 → 탑 우통
        self.assertEqual(f(0x23, 0, True, False), ("TOP", True, False))
        self.assertEqual(f(0x28, 0, True, False), ("JUNGLE", True, False))
        self.assertEqual(f(0x22, 0, True, False), ("MIDDLE", True, False))
        self.assertEqual(f(0x25, 0, True, False), ("BOTTOM", True, False))
        self.assertEqual(f(0x0C, 0, True, False), ("UTILITY", True, False))
        self.assertEqual(f(0x2D, 0, True, False), (None, False, True))     # Shift+숫자패드0 = 다시 복사
        # 방향키 블록의 End·↓·Insert(확장키)는 무시
        for vk in (0x23, 0x28, 0x22, 0x25, 0x2D):
            self.assertIsNone(f(vk, sc.LLKHF_EXTENDED, True, True))
        # NumLock 꺼짐: 숫자패드1 = End — Shift 를 실제로 본다
        self.assertEqual(f(0x23, 0, False, False), ("TOP", False, False))
        self.assertEqual(f(0x23, 0, False, True), ("TOP", True, False))
        # 숫자패드 숫자 그 자체(0x61…)·다른 키는 훅이 안 받는다(폴링이 받음 — 이중 처리 방지)
        self.assertIsNone(f(0x61, 0, True, True))
        self.assertIsNone(f(0x41, 0, True, True))


class AllowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cache = os.path.join(self.tmp, "allow_cache.json")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def al(self, fetch):
        return sc.Allowlist(fetch=fetch, cache_path=self.cache)

    def test_name_match_ignores_tag_space_case(self):
        a = self.al(lambda: '{"allow": ["맛동산 장인유미", "Daype#KR1"]}')
        self.assertTrue(a.refresh())
        self.assertTrue(a.check("맛동산장인유미#KR1")[0])
        self.assertTrue(a.check("daype")[0])
        ok, why = a.check("모르는사람#KR1")
        self.assertFalse(ok)
        self.assertIn("모르는사람 계정은 허용 목록에 없어요", why)

    def test_blocked_until_list_arrives(self):
        def boom():
            raise OSError("offline")
        a = self.al(boom)
        self.assertFalse(a.refresh())
        ok, why = a.check("맛동산장인유미")
        self.assertFalse(ok)
        self.assertIn("허용 목록을 아직 못 받았어요", why)

    def test_cache_used_when_offline(self):
        self.assertTrue(self.al(lambda: '{"allow": ["여니"]}').refresh())
        def boom():
            raise OSError("offline")
        a = self.al(boom)
        self.assertTrue(a.refresh())
        self.assertEqual(a.source, "cache")
        self.assertTrue(a.check("여니#KR1")[0])

    def test_broken_list_keeps_last_good(self):
        a = self.al(lambda: '{"allow": ["여니"]}')
        a.refresh()
        a.fetch = lambda: "<html>404</html>"
        a.refresh()
        self.assertTrue(a.check("여니")[0])
        self.assertIsNone(sc.parse_allow('{"allow": "여니"}'))

    def test_engine_refuses_when_not_allowed(self):
        a = self.al(lambda: '{"allow": ["다른사람"]}')
        a.refresh()
        a.refresh_bg = lambda force=False: None
        clips, diags, voice = [], [], FakeVoice()
        tr = sc.SpellTracker()
        e = sc.Engine(tr, FakeLive(600), voice, FakePortraits(), clip=lambda t: clips.append(t) or True,
                      diag=diags.append, allow=a)
        e.press("TOP")
        self.assertEqual((clips, voice.said, tr.seq), ([], [], 0))
        self.assertIn("허용 목록에 없어요", diags[-1])
        a.names = {"나"}
        e.press("TOP")
        self.assertEqual(clips, ["가렌 15:00"])


class VoiceFilesTest(unittest.TestCase):
    def test_pack_order(self):
        self.assertEqual(sc.voice_dirs("hee"),
                         [("voice_hee/spell", ".mp3"), ("voice_ari/spell", ".mp3"), ("voice", ".wav")])
        self.assertEqual(sc.voice_dirs("tts"), [("voice_ari/spell", ".mp3"), ("voice", ".wav")])
        self.assertEqual(sc.voice_dirs("없는팩"), sc.voice_dirs("ari"))

    def test_candidates_fall_through(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "voice"))
            open(os.path.join(d, "voice", "탑_noflash.wav"), "w").close()
            self.assertEqual(sc.voice_candidates("winter", "탑", "noflash", [d]),
                             [os.path.join(d, "voice", "탑_noflash.wav")])
            os.makedirs(os.path.join(d, "voice_winter", "spell"))
            open(os.path.join(d, "voice_winter", "spell", "탑_noflash.mp3"), "w").close()
            self.assertEqual(sc.voice_candidates("winter", "탑", "noflash", [d])[0],
                             os.path.join(d, "voice_winter", "spell", "탑_noflash.mp3"))

    def test_repo_has_every_clip(self):
        """저장소의 음성 폴더마다 포지션 5 × 노플/플온 10개가 다 있어야 한다."""
        for pack, (_name, dirs) in sc.VOICE_PACKS.items():
            for d, ext in dirs + sc._FALLBACK_DIRS:
                for _pk, kor in sc.POSITIONS:
                    for kind in ("noflash", "flashon"):
                        p = os.path.join(HERE, d, f"{kor}_{kind}{ext}")
                        self.assertTrue(os.path.exists(p), f"{pack}: {p} 없음")

    def test_spec_bundles_voice_dirs(self):
        with open(os.path.join(HERE, "spellcheck.spec"), encoding="utf-8") as f:
            spec = f.read()
        for _pack, (_name, dirs) in sc.VOICE_PACKS.items():
            for d, ext in dirs + sc._FALLBACK_DIRS:
                self.assertIn(f"'{d}/*{ext}'", spec, f"spec 에 {d} 번들 누락")
        self.assertIn("'spellcheck.py'", spec)
        self.assertIn("'theme'", spec)


class ConfigTest(unittest.TestCase):
    def test_roundtrip_and_sanitize(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "sub", "config.json")
            self.assertEqual(sc.load_config(p), sc.DEFAULT_CONFIG)          # 파일 없음 → 기본값
            cfg = sc.load_config(p); cfg.update(voice_pack="winter", volume=40, ovl_pos=[10, 20])
            self.assertTrue(sc.save_config(cfg, p))
            self.assertEqual(sc.load_config(p)["voice_pack"], "winter")
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"voice_pack": "이상함", "volume": "999", "ovl_scale": "x", "잡음": 1}, f)
            c = sc.load_config(p)
            self.assertEqual((c["voice_pack"], c["volume"], c["ovl_scale"]), ("ari", 100, 1.0))
            self.assertNotIn("잡음", c)
            with open(p, "w", encoding="utf-8") as f:
                f.write("{깨진 json")
            self.assertEqual(sc.load_config(p), sc.DEFAULT_CONFIG)


def _gui_available():
    try:
        import tkinter
        r = tkinter.Tk(); r.destroy()
        return True
    except Exception:
        return False


@unittest.skipUnless(_gui_available(), "tkinter/화면 없음 — xvfb-run 으로 돌리면 이 시험도 돈다")
class GuiSmokeTest(unittest.TestCase):
    def test_window_and_overlay(self):
        import tkinter as tk
        with tempfile.TemporaryDirectory() as d:
            cfgp = os.path.join(d, "config.json")
            root = tk.Tk()
            try:
                cfg = sc.load_config(cfgp)
                tr = sc.SpellTracker()
                voice = FakeVoice()
                app = sc.App(root, cfg, tr, sc.Engine(tr, FakeLive(), voice, FakePortraits(),
                                                      clip=lambda t: True), voice, FakePortraits(), cfg_path=cfgp)
                app.engine.press("TOP")
                app.tick(); root.update()
                rows = app.ovl["rows"]
                self.assertTrue(rows["TOP"].cget("text").startswith("탑 가렌 "), rows["TOP"].cget("text"))
                self.assertEqual(rows["MIDDLE"].cget("text"), "미드  —")
                self.assertIn("복사됨: 가렌 15:00", app.lb_diag.cget("text"))
                # 우클릭 숨김 → 새 단축키에 다시 나온다
                app.ovl["hidden"] = True; app.tick(); root.update()
                self.assertFalse(app.ovl["vis"])
                app.engine.press("JUNGLE"); app.tick(); root.update()
                self.assertTrue(app.ovl["vis"])
                # 쿨이 다 돌면 UP! + 플온 음성 1회
                with tr.lock:
                    tr.ovl["TOP"]["until"] = time.time() - 1
                app.tick(); root.update()
                self.assertTrue(rows["TOP"].cget("text").endswith("UP!"))
                self.assertIn(("탑", "flashon"), voice.said)
                # 설정 저장(볼륨·팩) — 디바운스 기다린 뒤 파일 확인
                app.var_pack.set("hee"); app.var_vol.set(35); app._save()
                root.after(700, root.quit); root.mainloop()
                self.assertEqual(sc.load_config(cfgp)["voice_pack"], "hee")
                self.assertEqual(sc.load_config(cfgp)["volume"], 35)
                # 위치 초기화 → 오버레이 새로 만들어짐
                app._reset_overlay(); app.tick(); root.update()
                self.assertIsNotNone(app.ovl["win"])
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
