# -*- coding: utf-8 -*-
"""Unit tests for tests/mock_lol_replay.py (stdlib only, no app launch).

Run: python3 tests/mock_lol_replay_test.py
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mock_lol_replay as m


class RouteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = m.MockState()
        cls.state.apply({"phase": "EndOfGame", "eog": True, "live_on": True,
                         "bans": [86, 122, 58, 24, 53, 89]})
        cls.lcu = m.MockServer(cls.state, m.lcu_routes(), "lcu").start()
        cls.live = m.MockServer(cls.state, m.live_routes(), "live").start()

    @classmethod
    def tearDownClass(cls):
        cls.lcu.stop(); cls.live.stop()

    def test_22_lcu_routes(self):
        self.assertEqual(len(m.lcu_routes()), 22)
        self.assertEqual(len(m.LCU_PROBE_PATHS), 22)
        for path in m.LCU_PROBE_PATHS:
            code, _ = m._http_get(self.lcu.base + path, auth=m.MOCK_PASSWORD)
            self.assertEqual(code, 200, path)

    def test_4_live_routes(self):
        for path in m.LIVE_PROBE_PATHS:
            code, _ = m._http_get(self.live.base + path)
            self.assertEqual(code, 200, path)
        code, name = m._http_get(self.live.base + "/liveclientdata/activeplayername")
        self.assertTrue(str(name).endswith("#MOCK"))

    def test_unknown_route_404(self):
        with self.assertRaises(Exception):
            m._http_get(self.lcu.base + "/lol-nope/v1/nope", auth=m.MOCK_PASSWORD)

    def test_lobby_5_plus_5(self):
        _, lobby = m._http_get(self.lcu.base + "/lol-lobby/v2/lobby",
                               auth=m.MOCK_PASSWORD)
        self.assertEqual(len(lobby["members"]), 10)
        self.assertEqual(len(lobby["gameConfig"]["customTeam100"]), 5)
        self.assertEqual(len(lobby["gameConfig"]["customTeam200"]), 5)

    def test_phase_roundtrip(self):
        self.state.apply({"phase": "ChampSelect"})
        _, phase = m._http_get(self.lcu.base + "/lol-gameflow/v1/gameflow-phase",
                               auth=m.MOCK_PASSWORD)
        self.assertEqual(phase, "ChampSelect")
        self.state.apply({"phase": "EndOfGame"})


class FakeIdentityTest(unittest.TestCase):
    def test_only_mock_identities(self):
        for p in m.MockState().players:
            self.assertTrue(p["riotId"].endswith("#MOCK"), p)
            self.assertTrue(p["puuid"].startswith("mock-puuid-"), p)

    def test_fixture_files_have_no_real_looking_puuid(self):
        for f in m.FIXTURE_DIR.glob("*.json"):
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("riot:", text.replace("mock", ""), f.name)


class HelperTest(unittest.TestCase):
    def test_lockfile_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = m.LockfileWriter(d, 54321).write()
            parsed = m.LockfileWriter.parse(path)
            self.assertEqual(parsed["port"], 54321)
            self.assertEqual(parsed["password"], m.MOCK_PASSWORD)
            self.assertEqual(parsed["protocol"], "https")

    def test_config_seeder(self):
        with tempfile.TemporaryDirectory() as d:
            path = m.ConfigSeeder(d, {"brief_preset": "ahri"}).write()
            cfg = json.loads(Path(path).read_text(encoding="utf-8"))
            self.assertEqual(cfg["brief_preset"], "ahri")
            self.assertFalse(cfg["lobby_intro"])

    def test_app_runner_env(self):
        env = m.AppRunner("/tmp/lockfile", "https://127.0.0.1:29990",
                          "/tmp/snaps", "/tmp/cfg",
                          lolps_base="http://127.0.0.1:9").env()
        self.assertEqual(env["SQUAD_LOL_LOCKFILE"], "/tmp/lockfile")
        self.assertEqual(env["SQUAD_LIVE_API_BASE"], "https://127.0.0.1:29990")
        self.assertEqual(env["SQUAD_TEST_SNAPSHOT_DIR"], "/tmp/snaps")
        self.assertEqual(env["SQUAD_LOLPS_BASE"], "http://127.0.0.1:9")

    def test_screen_grabber_skips_off_windows(self):
        if sys.platform == "win32":
            self.skipTest("windows capture path not exercised in unit test")
        with tempfile.TemporaryDirectory() as d:
            r = m.ScreenGrabber(d).capture("main_lobby.png")
            self.assertTrue(r["skipped"])

    def test_assertor(self):
        ctx = {"snapshot": {"blue": [1] * 5, "ghost": None, "bans": []},
               "state": {"phase": "Lobby"}, "log": "ok"}
        results = m.Assertor().check([
            {"type": "path_len", "path": "snapshot.blue", "value": 5},
            {"type": "path_falsy", "path": "snapshot.ghost"},
            {"type": "path_eq", "path": "state.phase", "value": "Lobby"},
            {"type": "no_traceback"},
            {"type": "path_len", "path": "snapshot.blue", "value": 4},
        ], ctx)
        self.assertEqual([r["ok"] for r in results],
                         [True, True, True, True, False])


class ObjectiveCallTest(unittest.TestCase):
    def _dragons(self, n=4):
        return [{"EventName": "DragonKill", "EventTime": 300.0 + i * 300,
                 "DragonType": "Fire", "KillerTeam": "ORDER"} for i in range(n)]

    def test_elder_spawn_soul_plus_360(self):
        spawn, team = m.elder_spawn(self._dragons())
        self.assertEqual(spawn, 1200.0 + 360.0)
        self.assertEqual(team, "ORDER")

    def test_no_soul_no_elder(self):
        spawn, _ = m.elder_spawn(self._dragons(3))
        self.assertIsNone(spawn)

    def test_leads_90_60_30_10(self):
        events = self._dragons()  # elder at 1560
        for lead, t in [(90, 1470), (60, 1500), (30, 1530), (10, 1550)]:
            calls = m.due_objective_calls(events, t)
            self.assertIn(lead, [c["lead"] for c in calls], (lead, calls))
        self.assertEqual(m.due_objective_calls(events, 1200), [])
        self.assertEqual(m.due_objective_calls(events, 1560), [])


class ScenarioTest(unittest.TestCase):
    def test_five_scenarios_load(self):
        scenarios = m.load_scenarios()
        self.assertEqual([s["name"] for s in scenarios],
                         ["01_lobby", "02_banpick", "03_ingame",
                          "04_elder_calls", "05_end_requeue"])

    def test_all_scenarios_pass_without_app(self):
        with tempfile.TemporaryDirectory() as d:
            for sc in m.load_scenarios():
                r = m.run_scenario(sc, d, run_app=False)
                self.assertTrue(r["ok"], (sc["name"], r["steps"]))

    def test_self_check_passes(self):
        r = m.self_check()
        self.assertTrue(r["ok"], r["checks"])
        self.assertEqual(r["lcu_routes"], 22)
        self.assertEqual(r["live_routes"], 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
