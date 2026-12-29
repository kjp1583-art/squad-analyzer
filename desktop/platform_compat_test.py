# -*- coding: utf-8 -*-
"""🍎 OS 어댑터(platform_compat) 단위 시험.

- Windows·macOS 양쪽 경로·lockfile 후보·Discord IPC 경로를 가짜 platform/env/home 으로 검증한다.
- process_running / single_instance / play_audio_wait / clipboard_copy / open_path / 폰트 / 화면은
  subprocess·winmm·AppKit 을 가짜로 주입해 실제 OS 없이 양쪽 동작을 확인한다.
- `python3 desktop/squad_analyzer.py --self-check OUT` 이 GUI 없이(리눅스 컨테이너에서도) 결과 파일을
  쓰고 조기 종료하는지 확인한다.

    python3 desktop/platform_compat_test.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import platform_compat as PC  # noqa: E402


class PlatformDetectTest(unittest.TestCase):
    def test_is_windows_is_macos(self):
        self.assertTrue(PC.is_windows("win32"))
        self.assertTrue(PC.is_windows("win-amd64"))
        self.assertFalse(PC.is_windows("darwin"))
        self.assertFalse(PC.is_windows("linux"))
        self.assertTrue(PC.is_macos("darwin"))
        self.assertFalse(PC.is_macos("win32"))
        self.assertIsInstance(PC.IS_WIN, bool)
        self.assertIsInstance(PC.IS_MAC, bool)


class PathTest(unittest.TestCase):
    def test_app_support_dir_windows_same_as_before(self):
        env = {"APPDATA": r"C:\Users\me\AppData\Roaming"}
        self.assertEqual(PC.app_support_dir("win32", env), r"C:\Users\me\AppData\Roaming\SquadAnalyzer")
        # APPDATA 가 없으면 기존과 같이 상대경로 'SquadAnalyzer' (맥은 여기로 오지 않는다)
        self.assertEqual(PC.app_support_dir("win32", {}), "SquadAnalyzer")

    def test_app_support_dir_macos(self):
        self.assertEqual(PC.app_support_dir("darwin", {"HOME": "/Users/me"}),
                         "/Users/me/Library/Application Support/SquadAnalyzer")
        self.assertEqual(PC.app_support_dir("darwin", env={}, home="/Users/tester"),
                         "/Users/tester/Library/Application Support/SquadAnalyzer")

    def test_log_file_path_windows_frozen_and_script(self):
        self.assertEqual(
            PC.log_file_path(frozen=True, exe=r"C:\Apps\SquadAnalyzer\squad_analyzer.exe", platform="win32"),
            r"C:\Apps\SquadAnalyzer\analyzer_log.txt")
        self.assertEqual(
            PC.log_file_path(frozen=False, script=r"C:\repo\desktop\squad_analyzer.py", platform="win32"),
            r"C:\repo\desktop\analyzer_log.txt")

    def test_log_file_path_macos(self):
        self.assertEqual(
            PC.log_file_path(frozen=True, exe="/Applications/SquadAnalyzer.app/Contents/MacOS/squad_analyzer",
                             platform="darwin", env={"HOME": "/Users/me"}),
            "/Users/me/Library/Logs/SquadAnalyzer/squad_analyzer.log")

    def test_cache_dir(self):
        self.assertEqual(PC.cache_dir("win32", {"LOCALAPPDATA": r"D:\Local"}),
                         r"D:\Local\SquadAnalyzer")
        self.assertEqual(PC.cache_dir("win32", {}, home=r"C:\Users\me"),
                         r"C:\Users\me\SquadAnalyzer")
        self.assertEqual(PC.cache_dir("darwin", {"HOME": "/Users/me"}),
                         "/Users/me/Library/Caches/SquadAnalyzer")

    def test_app_bundle_path(self):
        self.assertEqual(
            PC.app_bundle_path("darwin", executable="/Applications/SquadAnalyzer.app/Contents/MacOS/squad_analyzer"),
            "/Applications/SquadAnalyzer.app")
        self.assertEqual(PC.app_bundle_path("darwin", executable="/Applications/SquadAnalyzer.app"),
                         "/Applications/SquadAnalyzer.app")
        self.assertIsNone(PC.app_bundle_path("darwin", executable="/usr/local/bin/python3"))
        self.assertIsNone(PC.app_bundle_path("win32", executable=r"C:\Apps\squad_analyzer.exe"))


class LolLockfileTest(unittest.TestCase):
    def test_macos_finds_app_bundle_lockfile(self):
        target = "/Applications/League of Legends.app/Contents/LoL/lockfile"
        self.assertEqual(
            PC.find_lol_lockfile("darwin", env={"HOME": "/Users/me"}, exists=lambda p: p == target),
            target)

    def test_macos_meta_associated_client(self):
        meta = "/Users/Shared/Riot Games/RiotClientInstalls.json"
        raw = json.dumps({"associated_client": {"/Volumes/Games/League of Legends.app": {"x": 1}}})

        def read_text(p):
            return raw if p == meta else None

        target = "/Volumes/Games/League of Legends.app/Contents/LoL/lockfile"
        self.assertEqual(
            PC.find_lol_lockfile("darwin", env={"HOME": "/Users/me"}, exists=lambda p: p == target,
                                 read_text=read_text),
            target)
        cands = PC.lol_lockfile_candidates("darwin", env={"HOME": "/Users/me"}, read_text=read_text)
        self.assertEqual(cands[0], "/Volumes/Games/League of Legends.app")
        self.assertIn("/Applications/League of Legends.app/Contents/LoL", cands)
        self.assertIn("/Users/me/Applications/League of Legends.app/Contents/LoL", cands)

    def test_windows_meta_and_drive_fallback(self):
        meta = r"C:\ProgramData\Riot Games\RiotClientInstalls.json"
        raw = json.dumps({"associated_client": {r"D:\Riot Games\League of Legends": {}}})

        def read_text(p):
            return raw if p == meta else None

        target = r"D:\Riot Games\League of Legends\lockfile"
        self.assertEqual(
            PC.find_lol_lockfile("win32", env={"ProgramData": r"C:\ProgramData"}, exists=lambda p: p == target,
                                 read_text=read_text),
            target)
        cands = PC.lol_lockfile_candidates("win32", env={"ProgramData": r"C:\ProgramData"}, read_text=read_text)
        self.assertEqual(cands[0], r"D:\Riot Games\League of Legends")
        self.assertIn(r"C:\Riot Games\League of Legends", cands)
        self.assertIn(r"G:\Riot Games\League of Legends", cands)

    def test_none_when_missing(self):
        self.assertIsNone(PC.find_lol_lockfile("darwin", env={"HOME": "/Users/me"}, exists=lambda p: False))
        self.assertIsNone(PC.find_lol_lockfile("win32", env={}, exists=lambda p: False, read_text=lambda p: None))


class DiscordIpcPathsTest(unittest.TestCase):
    def test_windows_pipes(self):
        paths = PC.discord_ipc_paths("win32")
        self.assertEqual(len(paths), 10)
        self.assertEqual(paths[0], r"\\.\pipe\discord-ipc-0")
        self.assertEqual(paths[-1], r"\\.\pipe\discord-ipc-9")

    def test_macos_unix_sockets_tmpdir_and_tmp(self):
        paths = PC.discord_ipc_paths("darwin", {"TMPDIR": "/var/folders/ab/T/"})
        self.assertEqual(paths[0], "/var/folders/ab/T/discord-ipc-0")
        self.assertIn("/tmp/discord-ipc-0", paths)
        self.assertIn("/tmp/discord-ipc-9", paths)
        self.assertEqual(len(paths), len(set(paths)))
        # TMPDIR 이 /tmp 와 같으면 중복 없이 10개
        self.assertEqual(len(PC.discord_ipc_paths("darwin", {"TMPDIR": "/tmp"})), 10)


class ProcessRunningTest(unittest.TestCase):
    def _runner(self, rc, seen):
        def _run(cmd, **kw):
            seen.append(cmd)
            return types.SimpleNamespace(returncode=rc)
        return _run

    def test_mac_pgrep_maps_leagueclient_exe(self):
        seen = []
        self.assertIs(PC.process_running("LeagueClient.exe", platform="darwin", runner=self._runner(0, seen)), True)
        self.assertEqual(seen[0], ["/usr/bin/pgrep", "-x", "LeagueClient"])
        self.assertIs(PC.process_running("LeagueClient.exe", platform="darwin", runner=self._runner(1, seen)), False)
        self.assertIsNone(PC.process_running("LeagueClient.exe", platform="darwin", runner=self._runner(2, seen)))

    def test_mac_process_name_mapping(self):
        self.assertEqual(PC._mac_process_name("squad_analyzer.exe"), "squad_analyzer")
        self.assertEqual(PC._mac_process_name("LeagueClientUx.exe"), "LeagueClientUx")
        self.assertEqual(PC._mac_process_name("Riot Client"), "Riot Client")

    def test_runner_exception_is_none(self):
        def boom(*a, **k):
            raise OSError("no pgrep")
        self.assertIsNone(PC.process_running("LeagueClient.exe", platform="darwin", runner=boom))

    def test_other_os_none(self):
        self.assertIsNone(PC.process_running("LeagueClient.exe", platform="linux"))


class SingleInstanceMacTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        PC.release_single_instance()

    def tearDown(self):
        PC.release_single_instance()
        self.tmp.cleanup()

    def test_acquire_second_signals_show_and_exits(self):
        self.assertTrue(PC.single_instance_acquire(lock_dir=self.tmp.name, platform="darwin"))
        exits = []
        second = PC.single_instance_acquire(lock_dir=self.tmp.name, platform="darwin", exit_fn=exits.append)
        self.assertFalse(second)
        self.assertEqual(exits, [0])
        got = False
        for _ in range(40):
            if PC.take_show_request():
                got = True
                break
            time.sleep(0.05)
        self.assertTrue(got, "두 번째 실행의 'show' 신호가 첫 인스턴스에 도착해야 한다")
        self.assertFalse(PC.take_show_request())   # 한 번 소비하면 꺼진다

    def test_stealth_duplicate_exits_without_show(self):
        self.assertTrue(PC.single_instance_acquire(lock_dir=self.tmp.name, platform="darwin"))
        exits = []
        self.assertFalse(PC.single_instance_acquire(lock_dir=self.tmp.name, platform="darwin",
                                                    stealth=True, exit_fn=exits.append))
        self.assertEqual(exits, [0])
        time.sleep(0.2)
        self.assertFalse(PC.take_show_request())

    def test_release_allows_next_acquire(self):
        self.assertTrue(PC.single_instance_acquire(lock_dir=self.tmp.name, platform="darwin"))
        PC.release_single_instance()
        self.assertTrue(PC.single_instance_acquire(lock_dir=self.tmp.name, platform="darwin"))


class FakeWinMM:
    def __init__(self, fail_open=False):
        self.cmds = []
        self.fail_open = fail_open

        def _call(text, *a):
            self.cmds.append(text)
            if self.fail_open and text.startswith("open"):
                return 1
            return 0

        self.mciSendStringW = _call
        self.mciSendStringW.argtypes = None
        self.mciSendStringW.restype = None


class PlayAudioTest(unittest.TestCase):
    def test_mac_afplay_args_and_return_code(self):
        calls = []

        def run(cmd, **kw):
            calls.append((cmd, kw))
            return types.SimpleNamespace(returncode=0)

        ok = PC.play_audio_wait("/tmp/a.mp3", 0.5, platform="darwin", run=run)
        self.assertTrue(ok)
        self.assertEqual(calls[0][0], ["/usr/bin/afplay", "-v", "0.50", "/tmp/a.mp3"])
        self.assertEqual(calls[0][1]["timeout"], 120)

        def fail(cmd, **kw):
            return types.SimpleNamespace(returncode=1)

        self.assertFalse(PC.play_audio_wait("/tmp/a.mp3", 1.0, platform="darwin", run=fail))

    def test_volume_zero_returns_true_without_playing(self):
        def never(*a, **k):
            raise AssertionError("volume 0 은 재생하지 않는다")
        self.assertTrue(PC.play_audio_wait("/tmp/a.mp3", 0.0, platform="darwin", run=never))
        self.assertTrue(PC.play_audio_wait("/tmp/a.mp3", 0.0, platform="win32", winmm=never))

    def test_win_mci_commands_and_volume(self):
        mm = FakeWinMM()
        self.assertTrue(PC.play_audio_wait(r"C:\a.mp3", 0.5, platform="win32", winmm=mm))
        self.assertTrue(mm.cmds[0].startswith('open "C:\\a.mp3" type mpegvideo alias '))
        self.assertIn("volume to 50", mm.cmds[1])
        self.assertTrue(mm.cmds[2].startswith("play "))
        self.assertTrue(mm.cmds[2].endswith(" wait"))
        self.assertTrue(mm.cmds[3].startswith("close "))
        # 100% 는 볼륨 명령을 생략한다(기존과 동일)
        mm2 = FakeWinMM()
        self.assertTrue(PC.play_audio_wait(r"C:\a.mp3", 1.0, platform="win32", winmm=mm2))
        self.assertFalse(any("setaudio" in c for c in mm2.cmds))
        # open 실패 → False (type mpegvideo 실패 후 확장자로 한 번 더)
        mm3 = FakeWinMM(fail_open=True)
        self.assertFalse(PC.play_audio_wait(r"C:\a.mp3", 1.0, platform="win32", winmm=mm3))
        self.assertEqual(len(mm3.cmds), 2)

    def test_other_os_false(self):
        self.assertFalse(PC.play_audio_wait("/tmp/a.mp3", 1.0, platform="linux"))


class ClipboardAndOpenTest(unittest.TestCase):
    def test_mac_pbcopy(self):
        seen = []

        def run(cmd, **kw):
            seen.append((cmd, kw))
            return types.SimpleNamespace(returncode=0)

        self.assertTrue(PC.clipboard_copy("안녕", platform="darwin", run=run))
        self.assertEqual(seen[0][0], ["/usr/bin/pbcopy"])
        self.assertEqual(seen[0][1]["input"], "안녕".encode("utf-8"))

    def test_win_clip_utf16(self):
        seen = {}

        class P:
            def __init__(self, cmd, **kw):
                seen["cmd"] = cmd
            def communicate(self, data):
                seen["data"] = data
            returncode = 0

        self.assertTrue(PC.clipboard_copy("hi", platform="win32", popen=P))
        self.assertEqual(seen["cmd"], ["clip"])
        self.assertEqual(seen["data"], "hi".encode("utf-16-le"))

    def test_open_path_mac_and_win(self):
        seen = []
        ok = PC.open_path("/tmp/log.txt", platform="darwin", popen=lambda cmd, **kw: seen.append(cmd))
        self.assertTrue(ok)
        self.assertEqual(seen[0], ["/usr/bin/open", "/tmp/log.txt"])
        opened = []
        self.assertTrue(PC.open_path("/tmp/log.txt", platform="win32", startfile=opened.append))
        self.assertEqual(opened, ["/tmp/log.txt"])


class FontAndScreenTest(unittest.TestCase):
    def test_resolve_font_family(self):
        self.assertEqual(PC.resolve_font_family("Malgun Gothic", "darwin"), "Apple SD Gothic Neo")
        self.assertEqual(PC.resolve_font_family("Consolas", "darwin"), "Menlo")
        self.assertEqual(PC.resolve_font_family("Malgun Gothic", "win32"), "Malgun Gothic")
        self.assertEqual(PC.resolve_font_family("Arial", "darwin"), "Arial")

    def test_mac_screen_size_with_fake_appkit(self):
        f = types.SimpleNamespace(size=types.SimpleNamespace(width=1512, height=982))
        ak = types.SimpleNamespace(NSScreen=types.SimpleNamespace(
            mainScreen=lambda: types.SimpleNamespace(frame=lambda: f)))
        self.assertEqual(PC.screen_size("darwin", appkit=ak), (1512, 982))

    def test_mac_virtual_screen_union(self):
        def frame(x, y, w, h):
            return types.SimpleNamespace(origin=types.SimpleNamespace(x=x, y=y),
                                         size=types.SimpleNamespace(width=w, height=h))
        screens = [types.SimpleNamespace(frame=lambda: frame(0, 0, 1440, 900)),
                   types.SimpleNamespace(frame=lambda: frame(-1920, 0, 1920, 900))]
        ak = types.SimpleNamespace(NSScreen=types.SimpleNamespace(screens=lambda: screens))
        self.assertEqual(PC.virtual_screen_rect(platform="darwin", appkit=ak), (-1920, 0, 3360, 900))

    def test_fallback_uses_widget(self):
        class W:
            def winfo_screenwidth(self): return 2560
            def winfo_screenheight(self): return 1440
        self.assertEqual(PC.virtual_screen_rect(W(), platform="linux"), (0, 0, 2560, 1440))


class SelfCheckTest(unittest.TestCase):
    def test_parse_argv(self):
        self.assertIs(PC.parse_self_check_argv(["app.py"]), PC._NOT_FLAG)
        self.assertIsNone(PC.parse_self_check_argv(["app.py", "--self-check"]))
        self.assertEqual(PC.parse_self_check_argv(["app.py", "--self-check", "out.txt"]), "out.txt")
        self.assertEqual(PC.parse_self_check_argv(["app.py", "--self-check=out.txt"]), "out.txt")
        self.assertEqual(PC.parse_self_check_argv(["app.py", "--self-check", "--low"]), None)

    def test_self_check_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "sub", "sc.txt")
            res = PC.self_check(version="84.46", out_path=out, platform="darwin",
                                env={"HOME": "/Users/tester", "TMPDIR": "/tmp"})
            with open(out, encoding="utf-8") as f:
                text = f.read()
            kv = dict(line.split("=", 1) for line in text.strip().splitlines() if "=" in line)
            self.assertEqual(kv["self_check"], "1")
            self.assertEqual(kv["version"], "84.46")
            self.assertEqual(kv["platform"], "darwin")
            self.assertEqual(kv["app_support_dir"], "/Users/tester/Library/Application Support/SquadAnalyzer")
            self.assertEqual(kv["log_path"], "/Users/tester/Library/Logs/SquadAnalyzer/squad_analyzer.log")
            self.assertEqual(kv["cache_dir"], "/Users/tester/Library/Caches/SquadAnalyzer")
            self.assertIn(kv["ok"], ("0", "1"))
            self.assertEqual(res["ok"], kv["ok"] == "1")

    def test_run_self_check_from_argv_calls_exit(self):
        codes = []
        rc = PC.run_self_check_from_argv(["app.py", "--self-check"], platform="darwin",
                                         env={"HOME": "/Users/tester"}, exit_fn=codes.append)
        self.assertEqual(codes, [rc])

    def test_squad_analyzer_self_check_flag_exits_early_without_gui(self):
        """리눅스 컨테이너처럼 tkinter 가 없어도 --self-check 는 GUI import 전에 끝나고 OUT 파일을 쓴다."""
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "sc.txt")
            cp = subprocess.run([sys.executable, os.path.join(HERE, "squad_analyzer.py"),
                                 "--self-check", out], cwd=HERE, capture_output=True, text=True, timeout=60)
            self.assertIn(cp.returncode, (0, 1), cp.stderr[-500:])
            self.assertTrue(os.path.isfile(out), "self-check 결과 파일이 없다: %s" % cp.stdout[-300:])
            with open(out, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("self_check=1", text)
            self.assertIn("ok=", text)
            self.assertIn("app_support_dir=", text)
            self.assertIn("mod_tkinter=", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
