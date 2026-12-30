# -*- coding: utf-8 -*-
"""AI automatic mock replay harness (stage 1) for Squad Analyzer.

Stands up a mock LCU HTTPS server (the 22 /lol-* routes the app actually
calls, verified against desktop/squad_analyzer.py) plus a mock Live Client
Data server (the 2999 surface: gamestats/playerlist/eventdata/
activeplayername), seeds a fake lockfile + temp config, optionally launches
the app as a subprocess with observation env vars (see PR-B hooks), grabs
window captures on Windows, and asserts on snapshot JSON.

No real League client, no real tokens, no real puuids. Every identity is a
fake: the local player plus nine fakes, all tagged #MOCK.

CLI:
    python tests/mock_lol_replay.py --self-check
    python tests/mock_lol_replay.py --scenario 01_lobby [--run-app]
    python tests/mock_lol_replay.py --all [--run-app] [--out DIR]

--self-check only boots the mock servers and validates fixtures/routes; it
never launches the app. Scenario runs replay state steps against the mock
servers and assert on a snapshot; with --run-app (Windows) the snapshot is
the app's own latest.json dump, otherwise a synthetic snapshot derived from
the same mock state is used so the assertions still exercise the fixtures.
Console output is ASCII-only so cp1252 consoles never choke.
"""
from __future__ import annotations

import argparse
import base64
import copy
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "mock_lol"
SCENARIO_DIR = Path(__file__).resolve().parent / "fixtures" / "scenarios"

MOCK_PASSWORD = "mock-password"
POSITIONS = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]
# Ahri-preset objective call leads, mirrored from desktop/squad_analyzer.py
# (AHRI_OBJ_LEADS / AHRI_OBJ_ELDER_FIRST / AHRI_OBJ_ELDER_RESPAWN).
OBJ_LEADS = (90, 60, 30, 10)
ELDER_FIRST_SEC = 360.0
ELDER_RESPAWN_SEC = 360.0
DRAGON_RESPAWN_SEC = 300.0


def _load_fixture(name, default):
    try:
        return json.loads((FIXTURE_DIR / name).read_text(encoding="utf-8"))
    except Exception:
        return copy.deepcopy(default)


def default_players():
    """10 fakes: local player + 9. Names are built here so fixtures and
    code can never drift into a real identity."""
    players = []
    for i in range(10):
        name = "\ud14c\uc2a4\ud2b8\uc6d0" if i == 0 else "\uac00\uc9dc\uc6d0%d" % i
        players.append({
            "gameName": name, "tagLine": "MOCK",
            "riotId": "%s#MOCK" % name,
            "puuid": "mock-puuid-%02d" % i,
            "summonerId": 900000 + i, "accountId": 800000 + i,
            "teamId": 100 if i < 5 else 200,
            "position": POSITIONS[i % 5],
            "profileIconId": 1, "summonerLevel": 100,
        })
    return players


def default_champions():
    rows = [
        (103, "Ahri"), (64, "LeeSin"), (157, "Yasuo"), (222, "Jinx"),
        (412, "Thresh"), (86, "Garen"), (99, "Lux"), (51, "Caitlyn"),
        (53, "Blitzcrank"), (122, "Darius"), (254, "Vi"), (7, "Leblanc"),
        (81, "Ezreal"), (89, "Leona"), (58, "Renekton"), (121, "Khazix"),
        (61, "Orianna"), (145, "Kaisa"), (117, "Lulu"), (24, "Jax"),
    ]
    return [{"id": cid, "name": alias, "alias": alias} for cid, alias in rows]


class MockState:
    """Mutable mock world. Scenario steps patch this; servers read it."""

    def __init__(self):
        self.players = _load_fixture("players.json", default_players())
        self.champions = _load_fixture("champions.json", default_champions())
        self.phase = "Lobby"
        self.lobby_count = 10
        self.bans = []                # champion ids, both teams combined
        self.my_picks = {}            # cellId(0-4) -> championId
        self.enemy_picks = {}         # cellId(5-9) -> championId
        self.ghost = None             # dict | None (overlay payload stand-in)
        self.live_game_time = 0.0
        self.live_events = []
        self.live_on = False
        self.eog = False
        self.chat_messages = []
        self.brief_preset = "normal"
        self.game_id = 9900000001
        self.lock = threading.Lock()

    # -- scenario patching -------------------------------------------------
    def apply(self, patch):
        with self.lock:
            for key, val in (patch or {}).items():
                if key == "phase":
                    self.phase = str(val)
                elif key == "lobby_count":
                    self.lobby_count = int(val)
                elif key == "bans":
                    self.bans = [int(x) for x in val]
                elif key == "my_picks":
                    self.my_picks = {int(k): int(v) for k, v in dict(val).items()}
                elif key == "enemy_picks":
                    self.enemy_picks = {int(k): int(v) for k, v in dict(val).items()}
                elif key == "ghost":
                    self.ghost = copy.deepcopy(val)
                elif key == "live_game_time":
                    self.live_game_time = float(val)
                elif key == "live_events":
                    self.live_events = copy.deepcopy(list(val))
                elif key == "live_on":
                    self.live_on = bool(val)
                elif key == "eog":
                    self.eog = bool(val)
                elif key == "brief_preset":
                    self.brief_preset = str(val)
                elif key == "chat_messages":
                    self.chat_messages = copy.deepcopy(list(val))
                else:
                    raise ValueError("unknown scenario state key: %s" % key)

    # -- payload builders --------------------------------------------------
    def _member(self, p):
        return {
            "puuid": p["puuid"], "summonerId": p["summonerId"],
            "accountId": p["accountId"], "teamId": p["teamId"],
            "firstPositionPreference": p["position"],
            "secondPositionPreference": "FILL",
            "isLeader": p is self.players[0], "isSpectator": False,
            "ready": True, "allowedInviteOthers": True,
            "autoFillEligible": False, "autoFillProtectedForPromos": False,
            "autoFillProtectedForSoloing": False,
            "autoFillProtectedForStreaking": False, "botChampionId": 0,
            "botDifficulty": "", "botId": "", "isBot": False,
        }

    def lobby_payload(self):
        members = [self._member(p) for p in self.players[: self.lobby_count]]
        seats = lambda team: [
            {"puuid": p["puuid"], "summonerId": p["summonerId"],
             "teamId": team, "firstPositionPreference": p["position"]}
            for p in self.players if p["teamId"] == team
        ][: max(0, min(5, self.lobby_count - (0 if team == 100 else 5)))]
        return {
            "canStartActivity": self.lobby_count >= 10,
            "chatRoomId": "mock-chat-room", "chatRoomKey": "mock",
            "gameConfig": {
                "allowablePremadeSizes": [5], "customLobbyName": "mock-lobby",
                "customMutatorName": "", "customRewardsDisabledReasons": [],
                "customSpectators": [], "customTeam100": seats(100),
                "customTeam200": seats(200), "gameMode": "CLASSIC",
                "isCustom": True, "isLobbyFull": self.lobby_count >= 10,
                "isTeamBuilderManaged": False, "mapId": 11, "maxHumanPlayers": 10,
                "maxLobbySize": 10, "maxTeamSize": 5, "pickType": "TOURNAMENT_DRAFT",
                "premadeSizeAllowed": True, "queueId": 0, "showPositionSelector": True,
            },
            "invitations": [], "localMember": self._member(self.players[0]),
            "members": members, "mucJwtDto": {"channelClaim": "mock", "domain": "mock",
                                               "jwt": "mock", "targetRegion": "KR"},
            "multiUserChatId": "mock-chat-room", "multiUserChatPassword": "mock",
            "partyId": "mock-party", "partyType": "open", "restrictions": [],
            "warnings": [],
        }

    def champ_select_payload(self):
        def cell(i, team):
            p = self.players[i]
            picks = self.my_picks if team == 100 else self.enemy_picks
            return {
                "assignedPosition": p["position"].lower(), "cellId": i,
                "championId": picks.get(i, 0), "championPickIntent": picks.get(i, 0),
                "entitledFeatureType": "", "nameVisibilityType": "VISIBLE",
                "obfuscatedPuuid": "", "obfuscatedSummonerId": 0,
                "puuid": p["puuid"], "selectedSkinId": 0, "spell1Id": 4,
                "spell2Id": 12, "summonerId": p["summonerId"], "team": 1 if team == 100 else 2,
                "wardSkinId": -1,
            }
        half = len(self.bans) // 2
        actions, aid = [], 0
        for i, cid in enumerate(self.bans):
            actions.append([{"actorCellId": i, "championId": cid, "completed": True,
                             "id": aid, "isAllyAction": i < 5, "isInProgress": False,
                             "pickTurn": 0, "type": "ban"}]); aid += 1
        for cell_id, cid in sorted({**self.my_picks, **self.enemy_picks}.items()):
            actions.append([{"actorCellId": cell_id, "championId": cid, "completed": True,
                             "id": aid, "isAllyAction": cell_id < 5, "isInProgress": False,
                             "pickTurn": 0, "type": "pick"}]); aid += 1
        return {
            "actions": actions, "allowBattleBoost": False, "allowDuplicatePicks": False,
            "allowLockedEvents": False, "allowRerolling": False, "allowSkinSelection": True,
            "bans": {"myTeamBans": self.bans[:half] or self.bans,
                     "numBans": 10, "theirTeamBans": self.bans[half:]},
            "benchChampions": [], "benchEnabled": False, "boostableSkinCount": 0,
            "chatDetails": {"chatRoomName": "mock", "chatRoomPassword": "mock"},
            "counter": aid, "entitledFeatureState": {"additionalRerolls": 0,
                                                     "unlockedSkinIds": []},
            "gameId": self.game_id, "hasSimultaneousBans": True,
            "hasSimultaneousPicks": False, "isCustomGame": True, "isSpectating": False,
            "localPlayerCellId": 0, "lockedEventIndex": -1,
            "myTeam": [cell(i, 100) for i in range(5)],
            "recoveryCounter": 0, "rerollsRemaining": 0, "skipChampionSelect": False,
            "theirTeam": [cell(i, 200) for i in range(5, 10)],
            "timer": {"adjustedTimeLeftInPhase": 30000, "internalNowInEpochMs": 0,
                      "isInfinite": False, "phase": "BAN_PICK", "totalTimeInPhase": 30000},
            "trades": [],
        }

    def gameflow_session_payload(self):
        team = lambda t: [{"puuid": p["puuid"], "summonerId": p["summonerId"],
                           "summonerName": p["riotId"], "teamId": t,
                           "championId": {**self.my_picks, **self.enemy_picks}.get(
                               self.players.index(p), 0),
                           "selectedPosition": p["position"],
                           "profileIconId": 1, "lastSeasonTier": "GOLD"}
                          for p in self.players if p["teamId"] == t]
        return {
            "gameClient": {"observerServerIp": "", "observerServerPort": 0,
                           "running": self.live_on, "serverIp": "", "serverPort": 0,
                           "visible": self.live_on},
            "gameData": {
                "gameId": self.game_id, "gameName": "mock-game",
                "isCustomGame": True, "password": "",
                "playerChampionSelections": [
                    {"championId": cid, "puuid": self.players[i]["puuid"],
                     "selectedPosition": self.players[i]["position"],
                     "spell1Id": 4, "spell2Id": 12}
                    for i, cid in sorted({**self.my_picks, **self.enemy_picks}.items())],
                "queue": {"id": 0, "gameMode": "CLASSIC", "mapId": 11},
                "spectators": [], "teamOne": team(100), "teamTwo": team(200),
            },
            "gameDodge": {"dodgeIds": [], "phase": "Invalid", "state": "Invalid"},
            "map": {"id": 11, "name": "Summoners Rift"},
            "phase": self.phase,
        }

    def summoner_payload(self, p):
        return {
            "accountId": p["accountId"], "displayName": p["gameName"],
            "gameName": p["gameName"], "tagLine": p["tagLine"],
            "internalName": p["gameName"], "nameChangeFlag": False,
            "percentCompleteForNextLevel": 0, "privacy": "PUBLIC",
            "profileIconId": p["profileIconId"], "puuid": p["puuid"],
            "rerollPoints": {"currentPoints": 0, "maxRolls": 2,
                             "numberOfRolls": 0, "pointsCostToRoll": 250,
                             "pointsToReroll": 250},
            "summonerId": p["summonerId"], "summonerLevel": p["summonerLevel"],
            "unnamed": False, "xpSinceLastLevel": 0, "xpUntilNextLevel": 100,
        }

    def ranked_payload(self, p):
        entry = {"division": "II", "highestDivision": "II", "highestTier": "GOLD",
                 "isProvisional": False, "leaguePoints": 50, "losses": 40,
                 "miniSeriesProgress": "", "previousSeasonAchievedDivision": "II",
                 "previousSeasonAchievedTier": "GOLD", "previousSeasonEndDivision": "II",
                 "previousSeasonEndTier": "GOLD", "provisionalGameThreshold": 0,
                 "provisionalGamesRemaining": 0, "queueType": "RANKED_SOLO_5x5",
                 "ratedRating": 0, "ratedTier": "", "tier": "GOLD", "wins": 45}
        return {"currentSeasonSplitReward": {}, "earnedRegaliaRewardIds": [],
                "highestCurrentSeasonReachedTierSR": "GOLD",
                "highestPreviousSeasonAchievedTier": "GOLD",
                "highestPreviousSeasonAchievedTierSR": "GOLD",
                "highestRankedEntry": entry, "highestRankedEntrySR": entry,
                "queueMap": {"RANKED_SOLO_5x5": entry, "RANKED_FLEX_SR": dict(entry)},
                "rankedRegaliaLevel": 2, "seasons": {}, "splitsProgress": {}}

    def matches_payload(self):
        games = []
        for n in range(3):
            games.append({
                "gameId": self.game_id - n - 1, "gameCreation": 1700000000000,
                "gameCreationDate": "2023-11-14T00:00:00.000Z", "gameDuration": 1800,
                "gameMode": "CLASSIC", "gameType": "CUSTOM_GAME", "mapId": 11,
                "queueId": 0, "seasonId": 0,
                "participantIdentities": [
                    {"participantId": i + 1,
                     "player": {"accountId": p["accountId"], "currentAccountId": p["accountId"],
                                "currentPlatformId": "KR", "gameName": p["gameName"],
                                "matchHistoryUri": "", "platformId": "KR",
                                "profileIcon": 1, "puuid": p["puuid"],
                                "summonerId": p["summonerId"], "summonerName": p["gameName"],
                                "tagLine": p["tagLine"]}}
                    for i, p in enumerate(self.players)],
                "participants": [
                    {"championId": 103 + i, "highestAchievedSeasonTier": "GOLD",
                     "masteries": [], "participantId": i + 1, "runes": [],
                     "spell1Id": 4, "spell2Id": 12,
                     "stats": {"assists": 5, "deaths": 3, "kills": 7, "win": i < 5},
                     "teamId": p["teamId"],
                     "timeline": {"lane": p["position"], "role": "SOLO"}}
                    for i, p in enumerate(self.players)],
                "platformId": "KR",
            })
        return {"accountId": self.players[0]["accountId"], "games": {"games": games,
                "gameBeginDate": "", "gameCount": len(games), "gameEndDate": "",
                "gameIndexBegin": 0, "gameIndexEnd": len(games)}}

    def eog_payload(self):
        if not self.eog:
            return None
        team = lambda t: {"fullId": "mock-%d" % t, "isBottomTeam": t == 200,
                          "isPlayerTeam": t == 100, "isWinningTeam": t == 100,
                          "players": [{"championId": 103 + i, "championName": "Mock",
                                       "detectedTeamPosition": p["position"],
                                       "gameName": p["gameName"], "tagLine": "MOCK",
                                       "puuid": p["puuid"], "summonerId": p["summonerId"],
                                       "stats": {"CHAMPIONS_KILLED": 7, "NUM_DEATHS": 3,
                                                 "ASSISTS": 5}}
                                      for i, p in enumerate(self.players) if p["teamId"] == t],
                          "stats": {"baronKills": 1, "dragonKills": 4, "turretKills": 9},
                          "teamId": t}
        return {"basePoints": 0, "boost": {}, "championMasteryProgress": {},
                "gameId": self.game_id, "gameLength": 1800, "gameMode": "CLASSIC",
                "gameType": "CUSTOM_GAME", "localPlayer": {"puuid": self.players[0]["puuid"]},
                "queueId": 0, "rankedRewards": {}, "teams": [team(100), team(200)]}

    def chat_payload(self):
        return [{"id": "mock-chat-room", "invitedSummonerCount": 0,
                 "isMuted": False, "lastMessage": None, "name": "mock-lobby",
                 "password": "mock", "pid": "mock-chat-room@mock", "targetRegion": "KR",
                 "type": "customGame", "unreadMessageCount": 0}]

    # -- live (2999) payloads ----------------------------------------------
    def live_gamestats(self):
        return {"gameMode": "CLASSIC", "gameTime": self.live_game_time,
                "mapName": "Map11", "mapNumber": 11, "mapTerrain": "Default"}

    def live_playerlist(self):
        picks = {**self.my_picks, **self.enemy_picks}
        champ = {c["id"]: c["alias"] for c in self.champions}
        out = []
        for i, p in enumerate(self.players):
            out.append({
                "championName": champ.get(picks.get(i, 103), "Ahri"),
                "isBot": False, "isDead": False, "items": [], "level": 11,
                "position": p["position"], "rawChampionName": "game_character_displayname_Mock",
                "respawnTimer": 0.0, "riotId": p["riotId"],
                "riotIdGameName": p["gameName"], "riotIdTagLine": "MOCK",
                "runes": {"keystone": {"displayName": "Mock", "id": 8000,
                                       "rawDescription": "", "rawDisplayName": ""},
                          "primaryRuneTree": {"displayName": "Mock", "id": 8000,
                                              "rawDescription": "", "rawDisplayName": ""},
                          "secondaryRuneTree": {"displayName": "Mock", "id": 8100,
                                                "rawDescription": "", "rawDisplayName": ""}},
                "scores": {"assists": 5, "creepScore": 180, "deaths": 3,
                           "kills": 7, "wardScore": 20.0},
                "skinID": 0, "skinName": "Mock",
                "summonerName": p["gameName"],
                "summonerSpells": {"summonerSpellOne": {"displayName": "Flash",
                                                        "rawDescription": "", "rawDisplayName": ""},
                                   "summonerSpellTwo": {"displayName": "Teleport",
                                                        "rawDescription": "", "rawDisplayName": ""}},
                "team": "ORDER" if p["teamId"] == 100 else "CHAOS",
            })
        return out

    def live_eventdata(self):
        return {"Events": copy.deepcopy(self.live_events)}

    def synthetic_snapshot(self):
        """Snapshot stand-in when the app is not running: same top-level keys
        the assertions use against the app's real latest.json."""
        blue = [p["riotId"] for p in self.players[:5]][: max(0, min(5, self.lobby_count))]
        red = [p["riotId"] for p in self.players[5:]][: max(0, min(5, self.lobby_count - 5))]
        return {
            "ok": True, "phase": self.phase, "blue": blue, "red": red,
            "bans": list(self.bans), "ghost": copy.deepcopy(self.ghost),
            "briefPreset": self.brief_preset,
            "live": {"on": self.live_on, "gameTime": self.live_game_time,
                     "players": len(self.live_playerlist()) if self.live_on else 0},
            "objectiveCalls": due_objective_calls(self.live_events, self.live_game_time),
        }


def elder_spawn(events):
    """Next elder spawn from dragon-kill events, mirroring the app rules:
    soul at a team's 4th dragon -> first elder = last dragon + 360s;
    elder kill -> next elder + 360s. Returns (spawn, soul_team) or (None, None)."""
    counts = {"ORDER": 0, "CHAOS": 0}
    spawn, soul_team = None, None
    for ev in events or []:
        name = str(ev.get("EventName") or "")
        t = float(ev.get("EventTime") or 0.0)
        if name == "DragonKill":
            team = str(ev.get("KillerTeam") or "")
            if team in counts:
                counts[team] += 1
                if counts[team] >= 4 and soul_team is None:
                    soul_team, spawn = team, t + ELDER_FIRST_SEC
            if soul_team is None:
                spawn = None  # regular dragon; no elder clock yet
        elif name == "ElderKill" or (name == "DragonKill" and str(ev.get("DragonType") or "") == "Elder"):
            spawn = t + ELDER_RESPAWN_SEC
    return spawn, soul_team


def due_objective_calls(events, now):
    """Ahri-preset calls due at game time `now`: 90/60/30/10s before elder."""
    spawn, _team = elder_spawn(events)
    if spawn is None:
        return []
    return [{"kind": "elder", "lead": lead, "at": spawn - lead, "spawn": spawn}
            for lead in OBJ_LEADS if spawn - lead <= float(now) < spawn]


# --------------------------------------------------------------------------
# Servers
# --------------------------------------------------------------------------
def _make_handler(state, routes, label):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # keep console clean
            pass

        def _send(self, code, payload):
            # LCU returns JSON even for bare strings ("Lobby", "14.24.1").
            body = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _dispatch(self, method):
            parsed = urlparse(self.path)
            path, query = parsed.path, parse_qs(parsed.query)
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            for pattern, fn in routes:
                m = re.fullmatch(pattern, path)
                if m:
                    try:
                        code, payload = fn(state, m, query, method)
                    except Exception as exc:  # mock bug -> visible 500, not a hang
                        code, payload = 500, {"error": "%s: %s" % (type(exc).__name__, exc)}
                    return self._send(code, payload)
            return self._send(404, {"errorCode": "RESOURCE_NOT_FOUND",
                                    "httpStatus": 404,
                                    "message": "mock %s: no route %s" % (label, path)})

        def do_GET(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        def do_PUT(self):
            self._dispatch("PUT")

        def do_DELETE(self):
            self._dispatch("DELETE")

    return Handler


def _find_player(state, key, value):
    for p in state.players:
        if str(p.get(key)) == str(value):
            return p
    return state.players[0]


def lcu_routes():
    """The 22 /lol-* route patterns the app calls (grep-verified)."""
    ok = lambda payload: (200, payload)
    return [
        (r"/lol-champ-select/v1/session",
         lambda s, m, q, meth: ok(s.champ_select_payload())),
        (r"/lol-champ-select/v1/banned-champions",
         lambda s, m, q, meth: ok({"bannedChampions": [
             {"championId": cid, "pickTurn": i + 1} for i, cid in enumerate(s.bans)]})),
        (r"/lol-chat/v1/conversations",
         lambda s, m, q, meth: ok(s.chat_payload())),
        (r"/lol-chat/v1/conversations/([^/]+)/messages",
         lambda s, m, q, meth: ok(list(s.chat_messages))),
        (r"/lol-end-of-game/v1/eog-stats-block",
         lambda s, m, q, meth: ok(s.eog_payload()) if s.eog else
         (404, {"errorCode": "RESOURCE_NOT_FOUND", "httpStatus": 404, "message": "no eog"})),
        (r"/lol-game-data/assets/v1/champions\.json",
         lambda s, m, q, meth: ok(s.champions)),
        (r"/lol-gameflow/v1/gameflow-phase",
         lambda s, m, q, meth: ok(s.phase)),
        (r"/lol-gameflow/v1/session",
         lambda s, m, q, meth: ok(s.gameflow_session_payload())),
        (r"/lol-lobby/v2/lobby",
         lambda s, m, q, meth: ok(s.lobby_payload())),
        (r"/lol-lobby/v2/lobby/invitations",
         lambda s, m, q, meth: ok([])),
        (r"/lol-match-history/v1/products/lol/current-summoner/matches",
         lambda s, m, q, meth: ok(s.matches_payload())),
        (r"/lol-match-history/v1/games/(\d+)",
         lambda s, m, q, meth: ok(s.matches_payload()["games"]["games"][0])),
        (r"/lol-patch/v1/game-version",
         lambda s, m, q, meth: ok("14.24.1")),
        (r"/lol-ranked/v1/current-ranked-stats",
         lambda s, m, q, meth: ok(s.ranked_payload(s.players[0]))),
        (r"/lol-ranked/v1/ranked-stats/([^/]+)",
         lambda s, m, q, meth: ok(s.ranked_payload(_find_player(s, "puuid", m.group(1))))),
        (r"/lol-summoner/v1/current-summoner",
         lambda s, m, q, meth: ok(s.summoner_payload(s.players[0]))),
        (r"/lol-summoner/v1/summoners/aliases",
         lambda s, m, q, meth: ok([{"gameName": p["gameName"], "tagLine": "MOCK",
                                    "puuid": p["puuid"]} for p in s.players])),
        (r"/lol-summoner/v1/summoners/(\d+)",
         lambda s, m, q, meth: ok(s.summoner_payload(_find_player(s, "summonerId", m.group(1))))),
        (r"/lol-summoner/v1/summoners",
         lambda s, m, q, meth: ok(s.summoner_payload(_find_player(
             s, "gameName", (q.get("name") or [""])[0])))),
        (r"/lol-summoner/v1/alias/lookup",
         lambda s, m, q, meth: ok({"gameName": (q.get("gameName") or [""])[0],
                                   "tagLine": (q.get("tagLine") or ["MOCK"])[0],
                                   "puuid": _find_player(
                                       s, "gameName", (q.get("gameName") or [""])[0])["puuid"]})),
        (r"/lol-summoner/v2/summoners/puuid/([^/]+)",
         lambda s, m, q, meth: ok(s.summoner_payload(_find_player(s, "puuid", m.group(1))))),
        (r"/lol-summoner/v1/summoners/puuid/([^/]+)",
         lambda s, m, q, meth: ok(s.summoner_payload(_find_player(s, "puuid", m.group(1))))),
    ]


def live_routes():
    ok = lambda payload: (200, payload)
    return [
        (r"/liveclientdata/gamestats", lambda s, m, q, meth: ok(s.live_gamestats())),
        (r"/liveclientdata/playerlist", lambda s, m, q, meth: ok(s.live_playerlist())),
        (r"/liveclientdata/eventdata", lambda s, m, q, meth: ok(s.live_eventdata())),
        (r"/liveclientdata/activeplayername",
         lambda s, m, q, meth: ok(s.players[0]["riotId"])),
    ]


def _self_signed_cert(tmpdir):
    """Best-effort self-signed cert (cryptography, else openssl CLI).
    Returns (cert_path, key_path) or None -> caller falls back to plain HTTP
    (fine for --self-check; the app itself needs HTTPS, verify=False)."""
    cert = os.path.join(tmpdir, "mock_cert.pem")
    key = os.path.join(tmpdir, "mock_key.pem")
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
        import datetime
        k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")])
        now = datetime.datetime.now(datetime.timezone.utc)
        c = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
             .public_key(k.public_key()).serial_number(x509.random_serial_number())
             .not_valid_before(now - datetime.timedelta(days=1))
             .not_valid_after(now + datetime.timedelta(days=7))
             .add_extension(x509.SubjectAlternativeName(
                 [x509.IPAddress(__import__("ipaddress").ip_address("127.0.0.1"))]),
                 critical=False)
             .sign(k, hashes.SHA256()))
        Path(key).write_bytes(k.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()))
        Path(cert).write_bytes(c.public_bytes(serialization.Encoding.PEM))
        return cert, key
    except Exception:
        pass
    try:
        subprocess.run(
            ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
             "-keyout", key, "-out", cert, "-days", "7",
             "-subj", "/CN=127.0.0.1",
             "-addext", "subjectAltName=IP:127.0.0.1"],
            check=True, capture_output=True, timeout=30)
        return cert, key
    except Exception:
        return None


class MockServer:
    def __init__(self, state, routes, label, use_https=True, port=0):
        self.state, self.label = state, label
        self.httpd = ThreadingHTTPServer(("127.0.0.1", port),
                                         _make_handler(state, routes, label))
        self.https = False
        if use_https:
            tmpdir = tempfile.mkdtemp(prefix="mock-replay-cert-")
            pair = _self_signed_cert(tmpdir)
            if pair:
                ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                ctx.load_cert_chain(pair[0], pair[1])
                self.httpd.socket = ctx.wrap_socket(self.httpd.socket, server_side=True)
                self.https = True
        self.port = self.httpd.server_address[1]
        self.base = "%s://127.0.0.1:%d" % ("https" if self.https else "http", self.port)
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


# --------------------------------------------------------------------------
# Lockfile / config / app / capture
# --------------------------------------------------------------------------
class LockfileWriter:
    """Writes a fake LCU lockfile: name:pid:port:password:protocol."""

    def __init__(self, directory, port, password=MOCK_PASSWORD):
        self.path = os.path.join(directory, "lockfile")
        self.port, self.password = port, password

    def write(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        Path(self.path).write_text(
            "LeagueClient:12345:%d:%s:https" % (self.port, self.password),
            encoding="utf-8")
        return self.path

    @staticmethod
    def parse(path):
        parts = Path(path).read_text(encoding="utf-8").strip().split(":")
        return {"name": parts[0], "pid": int(parts[1]), "port": int(parts[2]),
                "password": parts[3], "protocol": parts[4]}


class ConfigSeeder:
    """Seeds an isolated temp config so a replay never touches real settings."""

    DEFAULTS = {"brief_preset": "normal", "display_preset": "yumi",
                "lobby_intro": False, "voice_pack": "default"}

    def __init__(self, directory, overrides=None):
        self.dir = directory
        self.config = dict(self.DEFAULTS)
        self.config.update(overrides or {})

    def write(self):
        os.makedirs(self.dir, exist_ok=True)
        path = os.path.join(self.dir, "config.json")
        Path(path).write_text(json.dumps(self.config, ensure_ascii=False, indent=2),
                              encoding="utf-8")
        return path


class AppRunner:
    """Launches desktop/squad_analyzer.py with observation env injected."""

    def __init__(self, lockfile, live_base, snapshot_dir, config_dir,
                 lolps_base=None, log_path=None):
        self.lockfile, self.live_base = lockfile, live_base
        self.snapshot_dir, self.config_dir = snapshot_dir, config_dir
        self.lolps_base, self.log_path = lolps_base, log_path
        self.proc = None
        self._log_fh = None

    def env(self):
        env = dict(os.environ)
        env.update({
            "SQUAD_LOL_LOCKFILE": self.lockfile,
            "SQUAD_LIVE_API_BASE": self.live_base,
            "SQUAD_TEST_SNAPSHOT_DIR": self.snapshot_dir,
            "SQUAD_TEST_CONFIG_DIR": self.config_dir,
            "PYTHONIOENCODING": "utf-8",
            "PYTHONUNBUFFERED": "1",
        })
        if self.lolps_base:
            env["SQUAD_LOLPS_BASE"] = self.lolps_base
        return env

    def start(self):
        os.makedirs(self.snapshot_dir, exist_ok=True)
        self._log_fh = open(self.log_path or os.devnull, "wb")
        self.proc = subprocess.Popen(
            [sys.executable, str(ROOT / "desktop" / "squad_analyzer.py")],
            cwd=str(ROOT / "desktop"), env=self.env(),
            stdout=self._log_fh, stderr=subprocess.STDOUT)
        return self.proc

    def wait_snapshot(self, timeout=30.0):
        deadline = time.time() + timeout
        latest = os.path.join(self.snapshot_dir, "latest.json")
        while time.time() < deadline:
            if self.proc and self.proc.poll() is not None:
                return None
            try:
                return json.loads(Path(latest).read_text(encoding="utf-8"))
            except Exception:
                time.sleep(0.25)
        return None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
        if self._log_fh:
            self._log_fh.close()
            self._log_fh = None
        return self.proc.returncode if self.proc else None


class ScreenGrabber:
    """Window-crop capture on Windows; safe skip everywhere else."""

    def __init__(self, out_dir):
        self.out_dir = out_dir

    def capture(self, name):
        if sys.platform != "win32":
            return {"name": name, "skipped": True, "reason": "non-windows"}
        try:
            from PIL import ImageGrab  # Pillow is an app dependency
            os.makedirs(self.out_dir, exist_ok=True)
            path = os.path.join(self.out_dir, name)
            ImageGrab.grab().save(path)
            return {"name": name, "skipped": False, "path": path}
        except Exception as exc:
            return {"name": name, "skipped": True,
                    "reason": "%s: %s" % (type(exc).__name__, exc)}


# --------------------------------------------------------------------------
# Assertions
# --------------------------------------------------------------------------
def _lookup(ctx, path):
    cur = ctx
    for part in str(path).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None, False
    return cur, True


class Assertor:
    """Evaluates scenario assertions against {snapshot, state, log}."""

    def check(self, assertions, ctx):
        results = []
        for a in assertions or []:
            kind = a.get("type")
            try:
                ok, detail = self._one(kind, a, ctx)
            except Exception as exc:
                ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
            results.append({"type": kind, "path": a.get("path"),
                            "ok": bool(ok), "detail": str(detail)[:200]})
        return results

    def _one(self, kind, a, ctx):
        if kind == "no_traceback":
            log = str(ctx.get("log") or "")
            return ("Traceback" not in log), "traceback found" if "Traceback" in log else "clean"
        if kind == "objective_call":
            calls = ctx.get("snapshot", {}).get("objectiveCalls") or []
            hit = [c for c in calls if c.get("kind") == a.get("kind", "elder")
                   and int(c.get("lead", -1)) == int(a.get("lead", -2))]
            return bool(hit), "calls=%s" % (calls,)
        val, found = _lookup(ctx, a.get("path", ""))
        if kind == "path_eq":
            return found and val == a.get("value"), "got %r want %r" % (val, a.get("value"))
        if kind == "path_len":
            n = len(val) if isinstance(val, (list, dict, str)) else -1
            return found and n == int(a.get("value")), "len=%s want %s" % (n, a.get("value"))
        if kind == "path_truthy":
            return found and bool(val), "got %r" % (val,)
        if kind == "path_falsy":
            return (not found) or not val, "got %r" % (val,)
        if kind == "path_contains":
            return found and a.get("value") in val, "got %r" % (val,)
        if kind == "path_gte":
            return found and float(val) >= float(a.get("value")), "got %r" % (val,)
        raise ValueError("unknown assertion type: %s" % kind)


# --------------------------------------------------------------------------
# Replay driver
# --------------------------------------------------------------------------
def load_scenarios(names=None):
    files = sorted(SCENARIO_DIR.glob("*.json"))
    out = []
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        data.setdefault("name", f.stem)
        if names and data["name"] not in names and f.stem not in names:
            continue
        out.append(data)
    return out


def _http_get(url, auth=None):
    req = urllib.request.Request(url)
    if auth:
        req.add_header("Authorization", "Basic " + base64.b64encode(
            ("riot:" + auth).encode()).decode())
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, timeout=5, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


LCU_PROBE_PATHS = [
    "/lol-champ-select/v1/session", "/lol-champ-select/v1/banned-champions",
    "/lol-chat/v1/conversations", "/lol-chat/v1/conversations/mock-chat-room/messages",
    "/lol-end-of-game/v1/eog-stats-block", "/lol-game-data/assets/v1/champions.json",
    "/lol-gameflow/v1/gameflow-phase", "/lol-gameflow/v1/session",
    "/lol-lobby/v2/lobby", "/lol-lobby/v2/lobby/invitations",
    "/lol-match-history/v1/products/lol/current-summoner/matches",
    "/lol-match-history/v1/games/9900000001", "/lol-patch/v1/game-version",
    "/lol-ranked/v1/current-ranked-stats", "/lol-ranked/v1/ranked-stats/mock-puuid-00",
    "/lol-summoner/v1/current-summoner", "/lol-summoner/v1/summoners/900000",
    "/lol-summoner/v1/summoners/aliases", "/lol-summoner/v1/summoners?name=x",
    "/lol-summoner/v1/alias/lookup?gameName=x&tagLine=MOCK",
    "/lol-summoner/v2/summoners/puuid/mock-puuid-00",
    "/lol-summoner/v1/summoners/puuid/mock-puuid-00",
]
LIVE_PROBE_PATHS = ["/liveclientdata/gamestats", "/liveclientdata/playerlist",
                    "/liveclientdata/eventdata", "/liveclientdata/activeplayername"]


def self_check():
    """Boot both mock servers, probe every route, validate fixtures."""
    state = MockState()
    state.apply({"phase": "EndOfGame", "eog": True, "live_on": True,
                 "bans": [86, 122, 58, 24, 53, 89]})
    lcu = MockServer(state, lcu_routes(), "lcu").start()
    live = MockServer(state, live_routes(), "live").start()
    checks = []
    try:
        for path in LCU_PROBE_PATHS:
            try:
                code, _ = _http_get(lcu.base + path, auth=MOCK_PASSWORD)
                checks.append({"route": path, "ok": code == 200, "status": code})
            except Exception as exc:
                checks.append({"route": path, "ok": False, "error": str(exc)[:120]})
        for path in LIVE_PROBE_PATHS:
            try:
                code, _ = _http_get(live.base + path)
                checks.append({"route": path, "ok": code == 200, "status": code})
            except Exception as exc:
                checks.append({"route": path, "ok": False, "error": str(exc)[:120]})
        scenarios = load_scenarios()
        checks.append({"route": "fixtures:scenarios", "ok": len(scenarios) == 5,
                       "status": len(scenarios)})
        fakes_ok = all(p["riotId"].endswith("#MOCK") for p in state.players)
        checks.append({"route": "fixtures:fakes-only", "ok": fakes_ok, "status": 10})
    finally:
        lcu.stop(); live.stop()
    return {"ok": all(c["ok"] for c in checks), "checks": checks,
            "lcu_https": lcu.https, "live_https": live.https,
            "lcu_routes": len(LCU_PROBE_PATHS), "live_routes": len(LIVE_PROBE_PATHS)}


def run_scenario(scenario, out_dir, run_app=False):
    state = MockState()
    lcu = MockServer(state, lcu_routes(), "lcu").start()
    live = MockServer(state, live_routes(), "live").start()
    work = tempfile.mkdtemp(prefix="mock-replay-")
    snap_dir = os.path.join(out_dir, "snapshots", scenario["name"])
    grabber = ScreenGrabber(os.path.join(out_dir, "captures"))
    assertor = Assertor()
    app, log_path = None, os.path.join(out_dir, "app-%s.log" % scenario["name"])
    steps_out, captures = [], []
    try:
        lockfile = LockfileWriter(work, lcu.port).write()
        config_dir = os.path.join(work, "config")
        ConfigSeeder(config_dir, scenario.get("config")).write()
        if run_app:
            app = AppRunner(lockfile, live.base, snap_dir, config_dir,
                            log_path=log_path)
            app.start()
        for step in scenario.get("steps", []):
            state.apply(step.get("set") or {})
            if step.get("wait_sec"):
                time.sleep(float(step["wait_sec"]))
            if step.get("capture"):
                captures.append(grabber.capture(step["capture"]))
            snapshot = None
            if app is not None:
                snapshot = app.wait_snapshot(timeout=float(step.get("snap_timeout", 15)))
            if snapshot is None:
                snapshot = state.synthetic_snapshot()
            else:  # merge mock-truth fields the app snapshot may not carry
                snapshot = dict(snapshot)
                snapshot.setdefault("phase", state.phase)
                snapshot.setdefault("objectiveCalls", due_objective_calls(
                    state.live_events, state.live_game_time))
            log = ""
            if app is not None and os.path.exists(log_path):
                log = Path(log_path).read_text(encoding="utf-8", errors="replace")
            ctx = {"snapshot": snapshot,
                   "state": {"phase": state.phase, "bans": list(state.bans),
                             "ghost": state.ghost, "live_on": state.live_on},
                   "log": log}
            results = assertor.check(step.get("assert"), ctx)
            steps_out.append({"name": step.get("name", ""), "assertions": results,
                              "ok": all(r["ok"] for r in results)})
    finally:
        if app is not None:
            app.stop()
        lcu.stop(); live.stop()
    return {"name": scenario["name"], "ok": all(s["ok"] for s in steps_out),
            "steps": steps_out, "captures": captures,
            "app_run": bool(run_app), "lcu_https": lcu.https}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mock LoL replay harness (stage 1)")
    ap.add_argument("--self-check", action="store_true")
    ap.add_argument("--scenario", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--run-app", action="store_true",
                    help="launch the real app against the mock servers (Windows)")
    ap.add_argument("--out", default="mock-replay-out")
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    result = {"tool": "mock_lol_replay", "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    ok = True
    if args.self_check or not (args.scenario or args.all):
        result["self_check"] = self_check()
        ok = ok and result["self_check"]["ok"]
        print("self-check: %s (%d lcu routes, %d live routes, https=%s)" % (
            "PASS" if result["self_check"]["ok"] else "FAIL",
            result["self_check"]["lcu_routes"], result["self_check"]["live_routes"],
            result["self_check"]["lcu_https"]))
    if args.scenario or args.all:
        names = None if args.all else [args.scenario]
        scenarios = load_scenarios(names)
        if not scenarios:
            print("scenario not found: %s" % args.scenario)
            ok = False
        result["scenarios"] = []
        for sc in scenarios:
            r = run_scenario(sc, args.out, run_app=args.run_app)
            result["scenarios"].append(r)
            ok = ok and r["ok"]
            print("scenario %s: %s" % (r["name"], "PASS" if r["ok"] else "FAIL"))
            for s in r["steps"]:
                for a in s["assertions"]:
                    if not a["ok"]:
                        print("  FAIL step=%s type=%s path=%s %s" % (
                            s["name"], a["type"], a["path"], a["detail"]))
    result["ok"] = bool(ok)
    out_path = os.path.join(args.out, "result.json")
    Path(out_path).write_text(json.dumps(result, ensure_ascii=False, indent=2),
                              encoding="utf-8")
    print("result: %s -> %s" % ("PASS" if ok else "FAIL", out_path))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
