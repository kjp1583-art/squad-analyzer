"""스펠체크 음성팩 시험 — 아리 보이스(voice_ari/spell) — Fish Audio 교체분(v83.99).
squad_analyzer.py 는 Windows 전용 import 가 많아 _spell_say 만 AST 로 떼어 가짜 환경에서 돌린다.
확인: 설정 'ari'(기본)/'tts'/'pickle'/'dub'(·키 없음) 에 따라 찾는 폴더·확장자 우선순위가 맞는지,
      아리 mp3 가 없거나 재생(MCI)이 실패하면 wav 기본 음성 → 비프음으로 내려가는지,
      desktop/voice_ari/spell 에 10개 mp3, voice_ari/brief 에 42개 mp3 가 다 있는지.
      python desktop/spell_voice_pack_test.py
"""
import ast
import os
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "squad_analyzer.py")
WAV = "탑_noflash.wav"
MP3 = "탑_noflash.mp3"

with open(SRC, encoding="utf-8") as _f:
    TREE = ast.parse(_f.read())


def load_spell_say():
    """_spell_say 함수 하나만 떼어 가짜 환경에서 돌릴 수 있게 만든다."""
    body = [n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name in ("_spell_say", "_voice_vol")]
    assert len(body) == 2, "_spell_say / _voice_vol 을 찾지 못했습니다"
    return body


class FakeWinsound(types.ModuleType):
    def __init__(self):
        super().__init__("winsound")
        self.played = []
        self.beeps = []

    def PlaySound(self, path, flags=0):
        self.played.append(path)

    def MessageBeep(self, kind=0):
        self.beeps.append(kind)


FakeWinsound.SND_FILENAME = 0x00020000
FakeWinsound.SND_ASYNC = 0x0001
FakeWinsound.SND_NODEFAULT = 0x0002


class PackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = os.path.join(self.tmp.name, "squad_analyzer.py")
        with open(self.app, "w", encoding="utf-8"):
            pass
        self.ws = FakeWinsound()
        self.config = {}
        self.mci = []          # mp3 로 재생을 시도한 경로
        self.mci_ok = True
        self.mci_vol = []      # [v84.17] 재생에 넘긴 볼륨
        def _fake_mci(path, vol=None):
            self.mci.append(path)
            self.mci_vol.append(vol)
            return self.mci_ok
        self.ns = {
            "os": os,
            "sys": types.SimpleNamespace(frozen=False, executable=sys.executable),
            "APP_CONFIG": self.config,
            "resource_path": lambda p: os.path.join(self.tmp.name, "_bundled", p),
            "winsound": self.ws,
            "_spell_mci_play": _fake_mci,
            "__file__": self.app,
        }
        # 네임스페이스에 import winsound 가 실제로 걸리도록 sys.modules 를 잠깐 바꿔 준다
        self._old_ws = sys.modules.get("winsound")
        sys.modules["winsound"] = self.ws
        exec(compile(ast.Module(body=load_spell_say(), type_ignores=[]), SRC, "exec"), self.ns)
        self.say = self.ns["_spell_say"]

    def tearDown(self):
        if self._old_ws is None:
            sys.modules.pop("winsound", None)
        else:
            sys.modules["winsound"] = self._old_ws
        self.tmp.cleanup()

    def put(self, folder, name=None):
        d = os.path.join(self.tmp.name, folder)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name or WAV), "wb") as f:
            f.write(b"RIFF")

    def last(self):
        self.assertTrue(self.ws.played, "아무 음성도 재생하지 않았습니다")
        return os.path.relpath(self.ws.played[-1], self.tmp.name).replace(os.sep, "/")

    # ── 기본값 = 아리 ────────────────────────────────────────────
    def test_default_is_ari(self):
        self.put("voice_ari/spell", MP3)
        self.put("voice")
        self.put("voice_pickle")
        self.say("탑", "noflash")
        self.assertEqual(self.ws.played, [], "기본 팩은 mp3(아리)라 winsound 를 쓰지 않는다")
        self.assertEqual(len(self.mci), 1)
        self.assertTrue(self.mci[0].endswith(os.path.join("voice_ari", "spell", MP3)),
                        "설정이 없으면(기본 ari) voice_ari/spell mp3")

    def test_ari_falls_back_to_voice_wav(self):
        self.put("voice")
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice/" + WAV, "아리 mp3 가 없으면 내장 AI wav")

    def test_ari_falls_back_when_mci_fails(self):
        self.put("voice_ari/spell", MP3)
        self.put("voice")
        self.mci_ok = False
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice/" + WAV, "mp3 재생 실패 → wav → 비프음 순서")

    def test_ari_beeps_when_nothing(self):
        self.mci_ok = False
        self.say("탑", "noflash")
        self.assertEqual(self.ws.beeps, [0x40])

    # ── [v84.00] Heeッ 보이스 팩 ─────────────────────────────────
    def test_hee_pack_uses_voice_hee(self):
        self.config["voice_pack"] = "hee"
        self.put("voice_hee/spell", MP3)
        self.put("voice_ari/spell", MP3)
        self.say("탑", "noflash")
        self.assertTrue(self.mci and self.mci[0].endswith(os.path.join("voice_hee", "spell", MP3)),
                        "보이스 팩 'Heeッ'면 voice_hee/spell mp3 부터")

    def test_winter_pack_uses_voice_winter(self):
        self.config["voice_pack"] = "winter"
        self.put("voice_winter/spell", MP3)
        self.put("voice_ari/spell", MP3)
        self.say("탑", "noflash")
        self.assertTrue(self.mci and self.mci[0].endswith(os.path.join("voice_winter", "spell", MP3)),
                        "보이스 팩 '겨울'이면 voice_winter/spell mp3 부터")

    def test_winter_spell_override(self):
        """[v84.20] 스펠 음성을 '겨울'로 따로 지정해도 겨울 mp3 (전에는 기본·Heeッ 지정이 내장 wav 로 떨어졌다)."""
        self.config["voice_pack"] = "ari"
        self.config["spell_voice_pack"] = "winter"
        self.put("voice_winter/spell", MP3)
        self.put("voice_ari/spell", MP3)
        self.say("탑", "noflash")
        self.assertTrue(self.mci and self.mci[0].endswith(os.path.join("voice_winter", "spell", MP3)))

    def test_winter_spell_ten_mp3_committed(self):
        d = os.path.join(HERE, "voice_winter", "spell")
        want = {f"{p}_{k}.mp3" for p in ("탑", "정글", "미드", "원딜", "서폿") for k in ("noflash", "flashon")}
        self.assertTrue(os.path.isdir(d), "desktop/voice_winter/spell 폴더가 없습니다")
        have = {f for f in os.listdir(d) if f.lower().endswith(".mp3")}
        self.assertEqual(have, want, "voice_winter/spell 에는 10개 mp3 가 정확히 있어야 합니다")

    def test_hee_pack_falls_back_to_ari(self):
        self.config["voice_pack"] = "hee"
        self.put("voice_ari/spell", MP3)
        self.say("탑", "noflash")
        self.assertTrue(self.mci and self.mci[0].endswith(os.path.join("voice_ari", "spell", MP3)),
                        "Heeッ 파일이 없으면 아리 mp3 로 대체")

    def test_hee_ignored_when_pack_is_ari(self):
        self.config["voice_pack"] = "ari"
        self.put("voice_hee/spell", MP3)
        self.put("voice_ari/spell", MP3)
        self.say("탑", "noflash")
        self.assertTrue(self.mci and self.mci[0].endswith(os.path.join("voice_ari", "spell", MP3)),
                        "기본(아리) 동작은 Heeッ 폴더를 보지 않는다")

    # ── 기존 팩 동작 유지 ────────────────────────────────────────
    def test_tts_ignores_other_packs(self):
        self.config["spell_voice_pack"] = "tts"
        for d in ("voice_pickle", "voice_dub", "voice_ari/spell"):
            self.put(d, MP3 if d.endswith("spell") else WAV)
        self.say("탑", "noflash")
        self.assertEqual(self.ws.beeps, [0x40], "tts 인데 voice 에 파일이 없으면 비프음")
        self.assertEqual(self.mci, [], "tts 팩은 mp3 를 아예 보지 않는다")

    def test_pickle_first(self):
        self.put("voice")
        self.put("voice_pickle")
        self.put("voice_dub")
        self.config["spell_voice_pack"] = "pickle"
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice_pickle/" + WAV, "pickle 은 voice_pickle 을 먼저")

    def test_pickle_falls_back_to_tts(self):
        self.put("voice")
        self.put("voice_dub")
        self.config["spell_voice_pack"] = "pickle"
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice/" + WAV, "피클 파일이 없으면 기본 음성으로 대체")

    def test_dub_first(self):
        self.put("voice")
        self.put("voice_pickle")
        self.put("voice_dub")
        self.config["spell_voice_pack"] = "dub"
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice_dub/" + WAV, "dub 은 voice_dub 을 먼저(기존 동작 유지)")

    def test_dub_falls_back_to_tts(self):
        self.put("voice")
        self.put("voice_pickle")
        self.config["spell_voice_pack"] = "dub"
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice/" + WAV, "더빙 파일이 없으면 기본 음성으로 대체")

    def test_pickle_kind_missing_uses_voice(self):
        self.put("voice_pickle")
        os.remove(os.path.join(self.tmp.name, "voice_pickle", WAV))
        self.put("voice")
        self.config["spell_voice_pack"] = "pickle"
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice/" + WAV, "그 포지션 파일만 없으면 그때만 기본 음성")

    def test_nothing_anywhere_beeps(self):
        self.config["spell_voice_pack"] = "pickle"
        self.say("탑", "noflash")
        self.assertEqual(self.ws.played, [])
        self.assertEqual(self.ws.beeps, [0x40], "어디에도 없으면 종전 비프음")

    # ── 커밋된 자산 ─────────────────────────────────────────────
    def test_all_ten_wavs_committed(self):
        d = os.path.join(HERE, "voice_pickle")
        want = {f"{p}_{k}.wav" for p in ("탑", "정글", "미드", "원딜", "서폿") for k in ("noflash", "flashon")}
        self.assertTrue(os.path.isdir(d), "desktop/voice_pickle 폴더가 없습니다")
        have = {f for f in os.listdir(d) if f.lower().endswith(".wav")}
        self.assertEqual(have, want, "voice_pickle 에는 10개 wav 가 정확히 있어야 합니다")
        for f in want:
            self.assertGreater(os.path.getsize(os.path.join(d, f)), 1000, f"{f} 가 비어 있습니다")

    def test_ari_spell_ten_mp3_committed(self):
        d = os.path.join(HERE, "voice_ari", "spell")
        want = {f"{p}_{k}.mp3" for p in ("탑", "정글", "미드", "원딜", "서폿") for k in ("noflash", "flashon")}
        self.assertTrue(os.path.isdir(d), "desktop/voice_ari/spell 폴더가 없습니다")
        have = {f for f in os.listdir(d) if f.lower().endswith(".mp3")}
        self.assertEqual(have, want, "voice_ari/spell 에는 10개 mp3 가 정확히 있어야 합니다")
        for f in want:
            self.assertGreater(os.path.getsize(os.path.join(d, f)), 5000, f"{f} 가 비어 있습니다")

    def test_hee_spell_ten_mp3_committed(self):
        d = os.path.join(HERE, "voice_hee", "spell")
        want = {f"{p}_{k}.mp3" for p in ("탑", "정글", "미드", "원딜", "서폿") for k in ("noflash", "flashon")}
        self.assertTrue(os.path.isdir(d), "desktop/voice_hee/spell 폴더가 없습니다")
        have = {f for f in os.listdir(d) if f.lower().endswith(".mp3")}
        self.assertEqual(have, want, "voice_hee/spell 에는 10개 mp3 가 정확히 있어야 합니다")
        for f in want:
            self.assertGreater(os.path.getsize(os.path.join(d, f)), 5000, f"{f} 가 비어 있습니다")

    def test_hee_brief_42_mp3_committed(self):
        d = os.path.join(HERE, "voice_hee", "brief")
        self.assertTrue(os.path.isdir(d), "desktop/voice_hee/brief 폴더가 없습니다")
        mp3 = sorted(f for f in os.listdir(d) if f.lower().endswith(".mp3"))
        self.assertEqual(len(mp3), 42, "voice_hee/brief 에는 42개 mp3 가 있어야 합니다")
        self.assertEqual([f[:2] for f in mp3], [f"{i:02d}" for i in range(1, 43)], "01~42 번호가 빠짐없이")

    def test_ari_brief_42_mp3_committed(self):
        d = os.path.join(HERE, "voice_ari", "brief")
        self.assertTrue(os.path.isdir(d), "desktop/voice_ari/brief 폴더가 없습니다")
        mp3 = sorted(f for f in os.listdir(d) if f.lower().endswith(".mp3"))
        self.assertEqual(len(mp3), 42, "voice_ari/brief 에는 42개 mp3 가 있어야 합니다")
        self.assertEqual([f[:2] for f in mp3], [f"{i:02d}" for i in range(1, 43)], "01~42 번호가 빠짐없이")
        for f in mp3:
            self.assertGreater(os.path.getsize(os.path.join(d, f)), 5000, f"{f} 가 비어 있습니다")


class VolumeTest(PackTest):
    """[v84.17] 스펠체크 볼륨 — 0=무음(비프도 없음) · mp3 는 볼륨을 넘김 · 100 미만 wav 는 MCI 로 · 잘못된 값은 100."""
    def test_mute_plays_nothing(self):
        self.config["spell_volume"] = 0
        self.put("voice_ari/spell", MP3); self.put("voice")
        self.say("탑", "noflash")
        self.assertEqual((self.mci, self.ws.played, self.ws.beeps), ([], [], []))

    def test_mp3_gets_volume(self):
        self.config["spell_volume"] = 40
        self.put("voice_ari/spell", MP3)
        self.say("탑", "noflash")
        self.assertEqual(self.mci_vol, [40])

    def test_override_beats_config(self):
        self.config["spell_volume"] = 40
        self.put("voice_ari/spell", MP3)
        self.say("탑", "noflash", 70)
        self.assertEqual(self.mci_vol, [70])

    def test_quiet_wav_goes_through_mci(self):
        self.config["spell_volume"] = 30
        self.put("voice")
        self.say("탑", "noflash")
        self.assertEqual(self.ws.played, [], "볼륨<100 wav 는 winsound(볼륨 불가) 대신 MCI")
        self.assertTrue(self.mci and self.mci[0].endswith(os.path.join("voice", WAV)))

    def test_full_wav_keeps_winsound(self):
        self.config["spell_volume"] = 100
        self.put("voice")
        self.say("탑", "noflash")
        self.assertEqual(self.last(), "voice/" + WAV)

    def test_bad_value_is_full(self):
        vv = self.ns["_voice_vol"]
        for raw, want in (("abc", 100), (None, 100), (-5, 0), (250, 100), ("55", 55), (42.6, 43)):
            self.config["spell_volume"] = raw
            self.assertEqual(vv("spell_volume"), want, raw)


if __name__ == "__main__":
    unittest.main()
