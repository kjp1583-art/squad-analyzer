# -*- coding: utf-8 -*-
"""실시간 경매(auction.html) 시험 — `python3 tests/web_auction_test.py`

  S 정적 — 이모지 0 · 외부 스크립트/CDN 0 · 기본 API 베이스(봇 공개 베이스) · ?api=/?demo= · index.html 바로가기 링크
  A 첫 화면(방 만들기) — 필수 입력·예시 채우기·빈 제출 오류·1280 넘침 0·콘솔 오류 0
  B 방 생성 → 로컬 데모 폴백 — 진행자 화면·방 코드·초대 링크(관전/진행자/팀장별)·안내 배너
  C 실시간 입찰 — 진행자 시작 → 팀장 +10 입찰 → 스나이핑 연장 → 최소 호가 거부 → 예산 초과 거부
                   → 연속 입찰 방지 → 다른 팀 입찰 → 관전 화면 동기화
  D 마감·유찰·되돌리기 — 낙찰(예산 차감·로스터) → 유찰 → 되돌리기 → 일시정지/재개
  E 종료 — 결과 화면·결과 텍스트(이모지 0)·data/auctions.json 스키마 호환 JSON 다운로드 검증
  F 1280 한 화면(현재 매물·입찰·팀 로스터) · 390 모바일 가로 넘침 0 (첫 화면·진행 중·완료)
  L 봇 API 계약 모드 — PR #171 `/auction/*` 계약을 같은 모양·코드로 흔내 내는 스텁으로 방 생성·시작·입찰·서버 에러 매핑·마감·undo·pause·finish·export·없는 방 확인
  T 12팀 방송급 경매장 데모 — 12팀·30명 생성 → 1600×900/1280×800 한 화면에 12팀 · 스포트라이트(챔프 아이콘·한마디)
                   · 팀장 입찰→최고 팀 카드 오렌지 하이라이트→입찰 내역/피드 · 낙찰·유찰 · 참가자/유찰/가성비 탭
                   · 모바일 390 넘침 0 · 이모지 0 · 콘솔 오류 0
  V 경매 중계(해설 음성 30개) — 헤더 '중계' 토글(기본 ON·클릭 즉시 OFF·sqgg_auc_cast 저장·새로고침 유지)
                   · 새 매물 오프닝(아리·희·겨울 순환 · 가명 '노을' 시그니처) · 포인트 호명 100/200/300/500/1000
                   · '파도'+500P 시그니처 우선 · 비포인트 입찰 멘트 순환 · 카운트다운 매물당 1회
                   · 낙찰(꿀매물 hee_steal/과열 hee_over/기본 sold) · 유찰 pass · 반복 렌더·폴링 중복 0
                   · 음성 30개 전부 HTTP 200 · 404 0 · 콘솔 오류 0 · 390 넘침 0
  W BGM 2곡 · 해설 자동 덕킹(35%) · 후보 소개 보이스 15줄
                   · 헤더 BGM 미니 플레이어(기본 ON · 클릭 즉시 일시정지 · 01/02 트랙 전환 · 볼륨/음소거)
                   · localStorage sqgg_auc_bgm / sqgg_auc_bgm_track / sqgg_auc_bgm_vol 저장·새로고침 복원 · 루프
                   · 해설 재생 중 BGM 0.35배 부드러운 덕킹 → ended 후 100% 복원 · window.AUCTION_BGM 핸들
                   · 낙찰/유찰 뒤 다음 후보 공개 시 소개 멘트(포지션 또는 범용 순환 + 티어) 1회 재생 · 중복 0 · 오프닝 preempt
                   · 1600×900 / 1280×800 헤더 50px 이하 · 스크롤 0 · 390 넘침 0 · 4xx/5xx 0 · 콘솔 오류 0
  S6 정적 — 브장신 디시콘 12종 WebP(assets/auction/emotes) · 사진 첨부(480px · 32KB) · 내 닉네임 바 · 기존 이모지 버튼 제거
  X 실시간 채팅(로컬 데모) — 우측 패널 채팅/피드 탭(기본 채팅 · 피드 로그 유지) · 진행자/팀장/관전 배지·닉네임·시각(HH:MM)·말풍선
                   · 입력창 위 내 닉네임·역할 바(관전은 클릭해서 수정 · localStorage) · Enter 전송 · 300자 제한 · 빈 메시지 무시 · HTML 이스케이프
                   · 브장신 이모티콘 12종 트레이(4×3 · 호버 확대 · 캡션 툴팁 · 클릭 즉시 스티커 전송 104px) · 사진 첨부(파일·Ctrl+V · WebP 압축 · 미리보기 칩 · × 취소 · 15장 상한)
                   · 관전 닉네임(localStorage sqgg_auc_chat_nick) · 같은 브라우저 탭끼리 동기화
  Y 차등 예산 · 재경매 로그 · 효과음 3종 · [Space] · 모바일 헤더 — 팀 목록 세 번째 칸/팀별 예산 입력칸 → 팀별 초기 예산
                   · 입찰 한도(팀 잔여 예산) · 낙찰 차감 · export teams[].budget · 로컬 유찰 재경매 '유찰 재경매 시작 · 이름'
                   · 효과음 bid/sold/pass (HTTP 200 · BGM 볼륨·음소거 연동 · 중계/BGM 둘 다 끄면 무음)
                   · 진행자 [Space] 일시정지/재개(입력칸 포커스·모달 열림·팀장/관전은 무시) · 버튼 라벨 [Space] 힌트
                   · 390×844 헤더 2줄 이하 · 가로 넘침 0
  Z 봇 API 계약 모드 확장 — 채팅 POST /auction/room/{id}/chat(역할·관전 닉네임·429 매핑 · 스티커 · 사진 dataURL) · 팀별 initialBudget 입찰 한도
  G 2-in-1 대회 참가 신청 모달 · 신청 명단 원클릭 불러오기 (봇 /tourney/* 단일 명단)
                   · 상단 '대회 참가 신청' → 모달(닉네임·주포지션·부포지션·티어·모스트 3챔프·한마디) · '신청 / 수정' · '신청 취소'
                   · 실시간 신청 현황(인원·포지션·티어·모스트·한마디·DISCORD/WEB 출처 배지) · 새로고침
                   · 신청 → created 메시지(디스코드 자동 등록 / 단일 명단 공유) · 같은 닉네임 재신청 → 수정(upsert) 안내 · 취소
                   · 진행자 '신청 명단 불러오기' 원클릭 → 선수 명단 자동 적재 + 'N명 불러오기 완료 (웹 X · 디스코드 Y)' 배지
                   · 수동 편집·삭제·수동 줄 보존 100% 호환 · 방 생성 후 스포트라이트(모스트 3챔프·한마디·부포지션)
                   · 오류/오프라인 안내 · 이모지 0 · 신규 코드 '멸망전' 0 · 1600×900/1280×800/390 레이아웃
  P 선수 프로필 오버레이 · 내부티어 · 자신있는 챔피언 3 · 다음 매물 즉시 공개 — 스포트라이트 주/부 포지션·공식/내부 티어,
                   모스트 1 챔프 초상화(이니셜 제거)·모스트 3 전용 칸(미등록 안내), 프로필 오버레이(버튼·이름 클릭·ESC·X·바깥 클릭),
                   경매 이력(data/auctions.json), 시작 전 '입찰 대기' 즉시 공개·드롭다운 변경 연동·해설 일치, [Space] 버튼 여유
  P2 API 모드 — /tiers 내부티어 · /positions 부포지션 자동 매칭 · 관전 미리보기/프로필 열람
  P3 참가 신청 모스트 3 챔피언 피커 — 한글·초성·영문 검색 + 아이콘 그리드 클릭 선택(최대 3)·해제·mostChamps 전송
"""
import json
import os
import re
import sys
import threading
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGE = "/auction.html"
API_BASE = "https://hth3thmujs.apps.bot-hosting.cloud"
POS_OK = ("탑", "정글", "미드", "원딜", "서폿", "")

EMO_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u2300-\u23FF\u2190-\u21FF\u2139]")
EMO_JS = """() => {
  const re = /[\\u{1F000}-\\u{1FAFF}\\u{2300}-\\u{23FF}\\u{2600}-\\u{27BF}\\u{2B00}-\\u{2BFF}\\u{FE0F}\\u{200D}\\u{2139}\\u{2190}-\\u{21FF}]/gu;
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; while (n = w.nextNode()) { if (n.parentElement && /SCRIPT|STYLE/.test(n.parentElement.tagName)) continue; const m = (n.nodeValue || '').match(re); if (m) out.push(n.nodeValue.trim().slice(0, 20)); }
  const t = (document.title || '').match(re); if (t) out.push('TITLE:' + document.title);
  return out;
}"""

fails = []


def ok(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def no_overflow(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def emoji_hits(pg):
    return pg.evaluate(EMO_JS)


def wait_state(pg, js, timeout=5000):
    """AUCTION.state() 기준 조건이 참이 될 때까지 기다린다."""
    pg.wait_for_function("() => { const s = AUCTION.state(); return !!(s && (" + js + ")); }", timeout=timeout)


def fake_unready_api(ctx):
    """봇 /auction/* 가 아직 배포되지 않았던 상태를 흉내 낸다 — 200 text/plain 'squad-bot ok' (JSON 아님) → 로컬 데모 폴백."""
    def handler(route):
        req = route.request
        if "bot-hosting.cloud" in req.url:
            route.fulfill(status=200, content_type="text/plain; charset=utf-8", body="squad-bot ok",
                          headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*",
                                   "Access-Control-Allow-Methods": "GET,POST,OPTIONS"})
        else:
            route.continue_()
    ctx.route("**/*", handler)


CORS_HDR = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS"}
FAKE_STICKERS = ("brj_gaza", "brj_mollu", "brj_bargain", "brj_flex", "brj_chaos", "brj_ok",
                 "brj_overpay", "brj_pass", "brj_steal", "brj_poor", "brj_snipe", "brj_nice")
FAKE_IMG_RE = re.compile(r"^data:image/(webp|jpeg|png);base64,[A-Za-z0-9+/]{16,}={0,2}$")


class FakeAuctionApi:
    """봇 PR #171 `/auction/*` 계약(bot.py)을 같은 응답 모양·코드로 흔내 내는 라우트 스텁."""

    def __init__(self):
        self.rooms = {}
        self.n = 0
        self.chat_429 = False
        self.last_chat_body = None
        self.tiers = []       # /tiers entries: [{tier, name, riot}] — 클랜 내부티어 명단
        self.positions = []   # /positions entries: [{name, main, subs, riot}] — 부포지션 명단

    @staticmethod
    def _now():
        return int(time.time() * 1000)

    @staticmethod
    def _iso_utc(ms):
        return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(ms / 1000.0))

    @staticmethod
    def _pub(p):
        return {"id": p.get("id", ""), "name": p.get("name", ""), "pos": p.get("pos", ""), "tier": p.get("tier", "")}

    def _snap(self, r):
        now = self._now()
        cur = r["current"]
        current = None
        ends_at = None
        if cur:
            ends_at = cur["endsAt"]
            current = {"player": self._pub(cur["player"]), "startedAt": cur["startedAt"], "endsAt": ends_at,
                       "bidCount": cur["bidCount"], "extensions": cur["extensions"]}
        if r["status"] == "paused":
            remain = int(r["pausedRemainMs"] or 0)
        elif r["status"] == "live" and ends_at is not None:
            remain = max(0, int(ends_at) - now)
        else:
            remain = 0
        teams = []
        hcap = None
        for t in r["teams"]:
            if r["highestBid"] is not None and t["id"] == r["highestTeam"]:
                hcap = t["captain"]
            tb = int(t.get("budget") or r["budget"])
            teams.append({"id": t["id"], "captain": t["captain"], "name": t["name"],
                          "budget": tb - t["spent"], "initialBudget": tb, "spent": t["spent"],
                          "players": [{"name": p["name"], "pos": p["pos"], "tier": p["tier"], "price": p["price"]} for p in t["players"]]})
        return {
            "ok": True, "roomId": r["id"], "name": r["name"], "status": r["status"], "seq": r["seq"],
            "budget": r["budget"], "bidStep": r["bidStep"], "timerSec": r["timerSec"], "extendSec": r["extendSec"],
            "current": current,
            "highestBid": r["highestBid"] if current else None,
            "highestCaptain": hcap if current else None,
            "highestTeamId": (r["highestTeam"] if (current and r["highestBid"] is not None) else None),
            "endsAt": ends_at, "remainingMs": remain,
            "pausedRemainMs": (int(r["pausedRemainMs"] or 0) if r["status"] == "paused" else None),
            "teams": teams,
            "remaining": [self._pub(p) for p in r["remaining"]],
            "passed": [self._pub(p) for p in r["passed"]],
            "history": list(r["history"])[::-1],
            "chat": list(r.get("chat") or [])[-120:], "chatSeq": r.get("chatSeq", 0),
            "createdAt": r["createdAt"], "updatedAt": r["updatedAt"], "finishedAt": r["finishedAt"],
        }

    def _entry(self, r):
        teams = []
        for t in r["teams"]:
            ps = sorted(t["players"], key=lambda p: -(p["price"] or 0))
            teams.append({"captain": t["captain"], "name": t["name"] or t["captain"], "budget": int(t.get("budget") or r["budget"]),
                          "players": [{"name": p["name"], "pos": p["pos"], "tier": p["tier"], "price": p["price"], "pick": p.get("pick")} for p in ps]})
        return {"id": r["id"], "sourceId": None, "name": r["name"], "mode": "AUCTION",
                "finishedAt": r["finishedAt"] or "", "budget": r["budget"], "teams": teams}

    def _close_current(self, r, now):
        cur = r["current"] or {}
        p = cur.get("player") or {}
        hb = r["highestBid"]
        if hb is not None:
            team = next((t for t in r["teams"] if t["id"] == r["highestTeam"]), None)
            if team is not None:
                team["spent"] += int(hb)
                team["players"].append({"name": p["name"], "pos": p["pos"], "tier": p["tier"], "price": int(hb), "pick": None})
                r["history"].append({"type": "sold", "at": now, "player": self._pub(p), "teamId": team["id"],
                                     "captain": team["captain"], "team": team["name"], "amount": int(hb)})
                res = {"result": "sold", "teamId": team["id"], "captain": team["captain"], "team": team["name"], "player": p["name"], "amount": int(hb)}
            else:
                res = {"result": "failed"}
        else:
            r["passed"].append(p)
            r["history"].append({"type": "passed", "at": now, "player": self._pub(p), "amount": None})
            res = {"result": "passed", "player": p["name"], "amount": None}
        r["current"] = None; r["highestBid"] = None; r["highestTeam"] = None
        return res

    def _push_undo(self, r):
        keys = ("status", "current", "highestBid", "highestTeam", "remaining", "passed", "teams", "history", "pausedRemainMs")
        r["undo"].append(json.loads(json.dumps({k: r[k] for k in keys})))
        if len(r["undo"]) > 50:
            r["undo"] = r["undo"][-50:]

    def _team_by_token(self, r, tok):
        for t in r["teams"]:
            if tok and tok == t.get("captainToken"):
                return t
        return None

    @staticmethod
    def _chat_clean(v):
        s = "".join(" " if (ord(c) < 32 or ord(c) == 127) else c for c in str(v or ""))
        s = " ".join(s.split())
        return s.replace("<", "\uff1c").replace(">", "\uff1e").strip()

    def handle(self, method, path, b):
        now = self._now()
        if method == "GET" and path == "/tiers":
            return 200, {"entries": list(self.tiers)}
        if method == "GET" and path == "/positions":
            return 200, {"entries": list(self.positions)}
        if method == "POST" and path == "/auction/room":
            name = str(b.get("name") or "").strip()
            if not name:
                return 400, {"ok": False, "code": "bad_name"}
            caps = b.get("captains") or []
            pls = b.get("players") or []
            if not (isinstance(caps, list) and 2 <= len(caps) <= 24):
                return 400, {"ok": False, "code": "bad_captains"}
            if not (isinstance(pls, list) and 1 <= len(pls) <= 150):
                return 400, {"ok": False, "code": "bad_players"}
            self.n += 1
            rid = ("FAKE000%d" % self.n)[-8:]
            teams = []
            base_b = int(b.get("budget") or 1500)
            for i, c in enumerate(caps):
                tb = c.get("budget")
                teams.append({"id": i, "captain": c["name"], "name": c.get("team") or c["name"], "spent": 0, "players": [],
                              "budget": int(tb) if (tb is not None and tb != "") else base_b,
                              "captainToken": "CAPTOK%d_%s" % (i, rid)})
            players = [{"id": "p%d" % (i + 1), "name": p["name"], "pos": p.get("pos", ""), "tier": p.get("tier", "")}
                       for i, p in enumerate(pls)]
            r = {"id": rid, "name": name, "budget": int(b.get("budget") or 1500), "bidStep": int(b.get("bidStep") or 10),
                 "timerSec": int(b.get("timerSec") or 15), "extendSec": int(b.get("extendSec") if b.get("extendSec") is not None else 5),
                 "status": "lobby", "seq": 1, "hostToken": "HOSTTOK_" + rid, "teams": teams, "remaining": players, "passed": [],
                 "current": None, "highestBid": None, "highestTeam": None, "history": [], "undo": [], "chat": [], "chatSeq": 0,
                 "createdAt": now, "updatedAt": now, "finishedAt": None, "pausedRemainMs": None}
            self.rooms[rid] = r
            resp_caps = [{"id": t["id"], "captain": t["captain"], "team": t["name"], "captainToken": t["captainToken"]} for t in teams]
            return 200, {"ok": True, "roomId": rid, "hostToken": r["hostToken"], "captains": resp_caps, "snapshot": self._snap(r)}
        if not path.startswith("/auction/room/"):
            return 404, {"ok": False, "code": "not_found"}
        rest = path[len("/auction/room/"):].split("/")
        rid = rest[0].upper()
        act = rest[1] if len(rest) > 1 else ""
        if len(rest) > 2:
            return 404, {"ok": False, "code": "not_found"}
        r = self.rooms.get(rid)
        if not r:
            return 404, {"ok": False, "code": "no_room"}
        if method == "GET" and act == "":
            return 200, self._snap(r)
        if method == "GET" and act == "export":
            return 200, {"schemaVersion": 1, "name": "SQUAD.GG 경매 방 아카이브", "updatedAt": "2026-12-31T00:00:00+09:00",
                         "budgetBasis": "경매 방 생성 시 설정한 팀당 초기 포인트", "auctions": [self._entry(r)]}
        if method != "POST":
            return 404, {"ok": False, "code": "not_found"}
        if act == "bid":
            team = self._team_by_token(r, b.get("captainToken"))
            if team is None:
                return 401, {"ok": False, "code": "bad_token"}
            if r["status"] == "finished":
                return 409, {"ok": False, "code": "finished"}
            if r["status"] == "paused":
                return 409, {"ok": False, "code": "paused"}
            if r["status"] != "live":
                return 409, {"ok": False, "code": "not_live"}
            cur = r["current"]
            if not cur:
                return 409, {"ok": False, "code": "no_current"}
            ends = int(cur["endsAt"])
            if now >= ends:
                return 409, {"ok": False, "code": "ended", "endsAt": ends}
            amt = b.get("amount")
            if not isinstance(amt, int):
                return 400, {"ok": False, "code": "bad_amount"}
            hb = r["highestBid"]
            min_bid = 0 if hb is None else hb + r["bidStep"]
            if amt < min_bid:
                return 409, {"ok": False, "code": "too_low", "minBid": min_bid}
            remain_budget = int(team.get("budget") or r["budget"]) - team["spent"]
            if amt > remain_budget:
                return 409, {"ok": False, "code": "over_budget", "budget": remain_budget}
            if hb is not None and r["highestTeam"] == team["id"]:
                return 409, {"ok": False, "code": "same_bidder"}
            self._push_undo(r)
            r["highestBid"] = amt; r["highestTeam"] = team["id"]; cur["bidCount"] += 1
            ext = False
            if r["extendSec"] > 0 and (ends - now) < r["extendSec"] * 1000:
                cur["endsAt"] = now + r["extendSec"] * 1000; cur["extensions"] += 1; ext = True
            r["history"].append({"type": "bid", "at": now, "player": self._pub(cur["player"]), "teamId": team["id"],
                                 "captain": team["captain"], "team": team["name"], "amount": amt, "extended": ext})
            r["seq"] += 1; r["updatedAt"] = now
            snap = self._snap(r); snap["extended"] = ext
            return 200, snap
        if act == "chat":
            self.last_chat_body = b
            if self.chat_429:
                return 429, {"ok": False, "code": "rate_limited", "retryAfterMs": 500}
            raw = b.get("text")
            sticker = b.get("sticker")
            image = b.get("image")
            if raw is not None and not isinstance(raw, str):
                return 400, {"ok": False, "code": "bad_text"}
            if raw is None and sticker is None and image is None:
                return 400, {"ok": False, "code": "bad_text"}
            text = self._chat_clean(raw or "")
            if len(text) > 300:
                return 400, {"ok": False, "code": "too_long"}
            if sticker is not None and (not isinstance(sticker, str) or sticker not in FAKE_STICKERS):
                return 400, {"ok": False, "code": "bad_sticker"}
            if image is not None and not (isinstance(image, str) and len(image) <= 48000 and FAKE_IMG_RE.match(image)):
                return 400, {"ok": False, "code": "bad_image"}
            if not text and not sticker and not image:
                return 400, {"ok": False, "code": "empty_text"}
            role, name, team, team_id = "spectator", "관전자", "", None
            if b.get("hostToken") == r["hostToken"]:
                role, name = "host", "진행자"
            else:
                tm = self._team_by_token(r, b.get("captainToken"))
                if tm is not None:
                    role, name, team, team_id = "player", tm["captain"], tm["name"], tm["id"]
                else:
                    nm = self._chat_clean(b.get("name") or "")
                    if len(nm) > 16:
                        return 400, {"ok": False, "code": "bad_name"}
                    if nm:
                        name = nm
            r["chatSeq"] = int(r.get("chatSeq") or 0) + 1
            item = {"id": r["chatSeq"], "at": now, "role": role, "name": name, "text": text}
            if team:
                item["team"] = team
            if team_id is not None:
                item["teamId"] = team_id
            if sticker:
                item["sticker"] = sticker
            if image:
                item["image"] = image
            r["chat"].append(item)
            if len(r["chat"]) > 120:
                r["chat"] = r["chat"][-120:]
            if image:
                keep = 15
                for cc in reversed(r["chat"]):
                    if not cc.get("image"):
                        continue
                    if keep > 0:
                        keep -= 1; continue
                    cc.pop("image", None); cc["imgExp"] = True
            r["updatedAt"] = now
            return 200, self._snap(r)
        if b.get("hostToken") != r["hostToken"]:
            return 401, {"ok": False, "code": "bad_token"}
        st = r["status"]
        if act == "start":
            if st == "finished":
                return 409, {"ok": False, "code": "finished"}
            if st == "paused":
                return 409, {"ok": False, "code": "paused"}
            if r["current"]:
                return 409, {"ok": False, "code": "current_open"}
            pid = b.get("playerId") or ""; pname = b.get("player") or ""
            p_obj = None; reauction = False
            for i, p in enumerate(r["remaining"]):
                if (pid and p["id"] == pid) or (pname and p["name"].casefold() == str(pname).casefold()):
                    p_obj = r["remaining"].pop(i); break
            if p_obj is None and (pid or pname):
                for i, p in enumerate(r["passed"]):
                    if (pid and p["id"] == pid) or (pname and p["name"].casefold() == str(pname).casefold()):
                        p_obj = r["passed"].pop(i); reauction = True; break
            if p_obj is None:
                if pid or pname:
                    return 404, {"ok": False, "code": "player_not_found"}
                if not r["remaining"]:
                    return 409, {"ok": False, "code": "no_players"}
                p_obj = r["remaining"].pop(0)
            self._push_undo(r)
            r["status"] = "live"; r["pausedRemainMs"] = None; r["highestBid"] = None; r["highestTeam"] = None
            r["current"] = {"player": p_obj, "startedAt": now, "endsAt": now + r["timerSec"] * 1000, "bidCount": 0, "extensions": 0}
            r["history"].append({"type": "start", "at": now, "player": self._pub(p_obj), "reauction": reauction})
            r["seq"] += 1; r["updatedAt"] = now
            snap = self._snap(r); snap["reauction"] = reauction
            return 200, snap
        if act == "close":
            if st == "finished":
                return 409, {"ok": False, "code": "finished"}
            if st == "paused":
                return 409, {"ok": False, "code": "paused"}
            if st != "live":
                return 409, {"ok": False, "code": "not_live"}
            if not r["current"]:
                return 409, {"ok": False, "code": "no_current"}
            self._push_undo(r)
            res = self._close_current(r, now)
            r["seq"] += 1; r["updatedAt"] = now
            snap = self._snap(r); snap["closed"] = res
            return 200, snap
        if act == "undo":
            if st == "finished":
                return 409, {"ok": False, "code": "finished"}
            if not r["undo"]:
                return 409, {"ok": False, "code": "nothing_to_undo"}
            prev = r["undo"].pop()
            for k in ("status", "current", "highestBid", "highestTeam", "remaining", "passed", "teams", "history", "pausedRemainMs"):
                if k in prev:
                    r[k] = prev[k]
            r["seq"] += 1; r["updatedAt"] = now
            snap = self._snap(r); snap["undone"] = True
            return 200, snap
        if act == "pause":
            if st == "finished":
                return 409, {"ok": False, "code": "finished"}
            if st not in ("live", "paused"):
                return 409, {"ok": False, "code": "not_live"}
            want = b.get("paused")
            if want is None:
                want = (st == "live")
            cur = r["current"]
            if want and st == "live":
                rem = max(0, int(cur["endsAt"]) - now) if cur else 0
                r["pausedRemainMs"] = rem; r["status"] = "paused"
                if cur:
                    cur["endsAt"] = now + rem
                r["seq"] += 1; r["updatedAt"] = now
            elif (not want) and st == "paused":
                rem = int(r["pausedRemainMs"] or 0)
                if cur:
                    cur["endsAt"] = now + rem
                r["pausedRemainMs"] = None; r["status"] = "live"
                r["seq"] += 1; r["updatedAt"] = now
            return 200, self._snap(r)
        if act == "finish":
            if st == "finished":
                return 200, dict({"ok": True}, **self._entry(r))
            if r["current"]:
                self._close_current(r, now)
            r["status"] = "finished"; r["finishedAt"] = self._iso_utc(now); r["pausedRemainMs"] = None; r["undo"] = []
            r["seq"] += 1; r["updatedAt"] = now
            return 200, dict({"ok": True}, **self._entry(r))
        return 404, {"ok": False, "code": "not_found"}


def fake_contract_api(ctx, fake):
    def handler(route):
        req = route.request
        if "bot-hosting.cloud" not in req.url:
            route.continue_()
            return
        if req.method == "OPTIONS":
            route.fulfill(status=204, headers=CORS_HDR)
            return
        path = urlparse(req.url).path.rstrip("/")
        b = {}
        if req.method == "POST":
            try:
                b = json.loads(req.post_data or "{}")
            except Exception:
                b = {}
        status, obj = fake.handle(req.method, path, b)
        route.fulfill(status=status, content_type="application/json; charset=utf-8", headers=CORS_HDR,
                      body=json.dumps(obj, ensure_ascii=False))
    ctx.route("**/*", handler)


class FakeTourneyApi:
    """봇 PR #175 `/tourney/*` 계약(단일 명단 · 웹/디스코드 공유)을 같은 응답 모양·코드로 흉내 내는 스텁."""

    def __init__(self):
        self.open = True
        self.discord_posted = False
        self.title = "SQUAD 내전 참가 신청"
        self.deadline = None
        self.entries = {}
        self.seq = 0
        self.calls = []

    @staticmethod
    def _now_iso():
        return time.strftime("%Y-%m-%dT%H:%M:%S+09:00", time.localtime())

    @staticmethod
    def _key(nick):
        return re.sub(r"\s+", "", str(nick or "")).lower()

    @staticmethod
    def _pub(e):
        return {"nickname": e["nickname"], "mainPos": e["mainPos"], "subPos": e.get("subPos", ""),
                "tier": e.get("tier", ""), "mostChamps": list(e.get("mostChamps") or []),
                "comment": e.get("comment", ""), "source": e.get("source", "web"),
                "createdAt": e["createdAt"], "updatedAt": e["updatedAt"]}

    def seed(self, **kw):
        self.seq += 1
        ts = "2026-12-31T09:%02d:00+09:00" % self.seq
        e = {"nickname": kw["nickname"], "mainPos": kw["mainPos"], "subPos": kw.get("subPos", ""),
             "tier": kw.get("tier", ""), "mostChamps": list(kw.get("mostChamps") or []),
             "comment": kw.get("comment", ""), "source": kw.get("source", "web"),
             "createdAt": ts, "updatedAt": ts}
        self.entries[self._key(e["nickname"])] = e
        return e

    def _info(self):
        return {"id": "current", "title": self.title, "open": self.open, "deadline": self.deadline,
                "deadlinePassed": False, "updatedAt": self._now_iso(), "count": len(self.entries)}

    def handle(self, method, path, query, b):
        if method == "GET" and path == "/tourney/signups":
            tid = (query.get("id") or ["current"])[0] or "current"
            if tid != "current":
                return 404, {"ok": False, "code": "no_tourney", "message": "그 대회를 찾을 수 없어요"}
            ents = sorted(self.entries.values(), key=lambda e: (e["createdAt"], self._key(e["nickname"])))
            out = {"ok": True}
            out.update(self._info())
            out["entries"] = [self._pub(e) for e in ents]
            out["channelConfigured"] = False
            return 200, out
        if method == "POST" and path == "/tourney/signup":
            self.calls.append(("signup", dict(b)))
            nick = str(b.get("nickname") or "").strip()
            if not nick:
                return 400, {"ok": False, "code": "bad_nickname", "message": "닉네임은 1~24자로 입력해 주세요"}
            if b.get("mainPos") not in ("탑", "정글", "미드", "원딜", "서폿"):
                return 400, {"ok": False, "code": "bad_position", "message": "포지션은 탑·정글·미드·원딜·서폿 중에서 골라 주세요"}
            if not self.open:
                return 409, {"ok": False, "code": "closed", "message": "지금은 참가 신청을 받지 않아요"}
            key = self._key(nick)
            old = self.entries.get(key)
            created = old is None
            ts = self._now_iso()
            e = dict(old) if old else {"nickname": nick, "mainPos": b["mainPos"], "subPos": "", "tier": "",
                                       "mostChamps": [], "comment": "", "source": "web", "createdAt": ts, "updatedAt": ts}
            e["nickname"] = nick
            e["mainPos"] = b["mainPos"]
            if b.get("subPos") is not None:
                e["subPos"] = str(b.get("subPos") or "")
            if b.get("tier") is not None:
                e["tier"] = str(b.get("tier") or "")
            if b.get("mostChamps") is not None:
                mc = b.get("mostChamps")
                if isinstance(mc, str):
                    mc = [x.strip() for x in re.split(r"[,，]", mc) if x.strip()]
                e["mostChamps"] = [str(x).strip() for x in mc if str(x).strip()][:3]
            if b.get("comment") is not None:
                e["comment"] = str(b.get("comment") or "")
            e["source"] = "web"
            e["updatedAt"] = ts
            self.entries[key] = e
            return 200, {"ok": True, "created": created, "updated": not created, "entry": self._pub(e),
                         "count": len(self.entries), "open": self.open, "deadline": self.deadline,
                         "tourney": self._info(), "message": ("참가 신청 완료" if created else "참가 신청 수정 완료"),
                         "discordPosted": bool(self.discord_posted),
                         "discordReason": "" if self.discord_posted else "channel_not_configured"}
        if method == "POST" and path == "/tourney/signup/cancel":
            self.calls.append(("cancel", dict(b)))
            old = self.entries.pop(self._key(b.get("nickname")), None)
            if old is None:
                return 404, {"ok": False, "code": "not_found", "message": "신청 내역이 없어요"}
            return 200, {"ok": True, "removed": True, "nickname": old["nickname"], "entry": self._pub(old),
                         "count": len(self.entries), "open": self.open, "deadline": self.deadline,
                         "tourney": self._info(), "message": "참가 취소 완료",
                         "discordPosted": bool(self.discord_posted),
                         "discordReason": "" if self.discord_posted else "channel_not_configured"}
        return 404, {"ok": False, "code": "not_found", "message": "없는 주소예요"}


def fake_tourney_api(ctx, fake):
    """`/tourney/*` 는 FakeTourneyApi 로 응답하고, `/auction/*` 은 미배포(text/plain)로 흉내 내 로컬 데모 폴백을 유지한다."""
    def handler(route):
        req = route.request
        if "bot-hosting.cloud" not in req.url:
            route.continue_()
            return
        if req.method == "OPTIONS":
            route.fulfill(status=204, headers=CORS_HDR)
            return
        u = urlparse(req.url)
        path = u.path.rstrip("/")
        if not path.startswith("/tourney/"):
            route.fulfill(status=200, content_type="text/plain; charset=utf-8", body="squad-bot ok", headers=CORS_HDR)
            return
        b = {}
        if req.method == "POST":
            try:
                b = json.loads(req.post_data or "{}")
            except Exception:
                b = {}
        status, obj = fake.handle(req.method, path, parse_qs(u.query), b)
        route.fulfill(status=status, content_type="application/json; charset=utf-8", headers=CORS_HDR,
                      body=json.dumps(obj, ensure_ascii=False))
    ctx.route("**/*", handler)


def main():
    # ── S 정적 검사 ──────────────────────────────────────────────
    print("[S] 정적 검사")
    html_path = os.path.join(ROOT, "auction.html")
    html = open(html_path, encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    stats = open(os.path.join(ROOT, "auction-stats.html"), encoding="utf-8").read()
    ok(EMO_RE.search(html) is None, "auction.html 이모지 0건")
    ok("<script src=" not in html and '<link rel="stylesheet"' not in html, "외부 스크립트·CDN 없음")
    ok(API_BASE in html and "/auction/room" in html, "기본 API 베이스 = 봇 공개 베이스 + /auction/* 경로")
    for contract in ("/export", "captains", "captainToken", "hostToken", "remainingMs", "pausedRemainMs", "highestCaptain", "highestTeamId", "playerId", "paused:", "code"):
        ok(contract in html, "봇 API 계약 필드 사용: " + contract)
    ok("X-Auction-Token" not in html, "CORS 불허 커스텀 헤더 없음 (토큰은 본문으로만)")
    ok('Q.get("api")' in html and 'Q.get("demo")' in html, "?api= 오버라이드 · ?demo=1 로컬 강제")
    ok("로컬 데모" in html and "데모" in html, "로컬 데모 안내 문구")
    ok("function auctionExport(" in html and "sourceId: null" in html and 'mode: "AUCTION"' in html, "auctions.json 호환 export 함수")
    ok("data/auctions.json" in html or "auctions.json" in html, "auctions.json 호환 안내")
    ok("topUp" not in html and "auc-gg.up.railway.app" not in html, "AUC.GG 코드·엔드포인트 없음")
    ok('class="mx-links"' in idx and 'class="ftr-links"' in idx, "index.html 바로가기 영역(멸망전 mx-links · 푸터 ftr-links)")
    for href in ('href="banpick.html"', 'href="auction-stats.html"', 'href="auction.html"'):
        ok(idx.count(href) >= 2, "index.html 링크 2곳 이상: " + href)
    for label in ("밴픽 시뮬레이터", "경매 분석", "실시간 경매"):
        ok(label in idx, "index.html 링크 문구: " + label)
    ok('href="auction.html"' in stats, "auction-stats.html → 실시간 경매 링크")

    # ── S2 정적 검사: 경매 해설 음성 팩 (해설 30 + 후보 소개 15 = 45) ────
    print("[S2] 해설 음성 팩 정적 검사 (45)")
    voice_dir = os.path.join(ROOT, "assets", "auction", "voice")
    vfiles = sorted(os.listdir(voice_dir)) if os.path.isdir(voice_dir) else []
    vmp3 = [f for f in vfiles if f.endswith(".mp3")]
    vman = {}
    if "manifest.json" in vfiles:
        vman = json.load(open(os.path.join(voice_dir, "manifest.json"), encoding="utf-8"))
    vitems = vman.get("items", [])
    INTRO_IDS = ("auc_intro_pos_top", "auc_intro_pos_jg", "auc_intro_pos_mid", "auc_intro_pos_adc", "auc_intro_pos_sup",
                 "auc_intro_tier_chall", "auc_intro_tier_master", "auc_intro_tier_dia", "auc_intro_tier_eme", "auc_intro_tier_std",
                 "auc_intro_gen_01", "auc_intro_gen_02", "auc_intro_gen_03", "auc_intro_gen_04", "auc_intro_gen_05")
    ok(len(vmp3) == 45, "assets/auction/voice mp3 45개 (%d)" % len(vmp3))
    ok(vman.get("count") == 45 and len(vitems) == 45, "manifest.json count 45 · items 45")
    ok(all(i.get("file") in vfiles for i in vitems), "manifest 의 45개 파일 모두 존재")
    ok(all(os.path.getsize(os.path.join(voice_dir, f)) > 1000 for f in vmp3), "mp3 45개 모두 비어 있지 않음")
    vtotal = sum(os.path.getsize(os.path.join(voice_dir, f)) for f in vmp3)
    ok(1.15 * 1024 * 1024 <= vtotal <= 1.30 * 1024 * 1024, "해설+소개 팩 용량 약 1.21MB (%d bytes)" % vtotal)
    vids = set(i.get("id", "") for i in vitems)
    vrefs = set(re.findall(r"(?<!sqgg_)auc_[a-z]+_[a-z0-9_]+", html))
    ok(len(vrefs) > 0 and vrefs <= vids, "HTML 이 참조하는 해설 음성 id %d개 모두 manifest 에 있음" % len(vrefs))
    ok(all(i in vids for i in INTRO_IDS), "후보 소개 15개 id 모두 manifest 에 있음")
    ok(all(i in vrefs for i in INTRO_IDS), "HTML 이 후보 소개 15개 id 를 모두 참조")
    ok(sum(1 for f in vmp3 if f.startswith("auc_intro_")) == 15, "auc_intro_*.mp3 15개 (%d)" % sum(1 for f in vmp3 if f.startswith("auc_intro_")))
    ok("sqgg_auc_cast" in html and "window.AUCTION_CUSTOM_SFX" in html and '"assets/auction/voice/"' in html, "중계 저장키 sqgg_auc_cast · 효과음 슬롯 · 음성 상대경로")
    cb = html.split('id="castToggle"')[1].split("</button>")[0] if 'id="castToggle"' in html else ""
    ok('<svg' in cb and "중계" in cb and "onclick=\"toggleCast()\"" in cb, "헤더 중계 토글 버튼 · 인라인 SVG 마이크· '중계' 문구")
    ok("localStorage.getItem(CAST_LS_KEY)" in html and "localStorage.setItem(CAST_LS_KEY" in html, "localStorage sqgg_auc_cast 읽기·쓰기")

    # ── S3 정적 검사: 경매 BGM 2곡 · 미니 플레이어 · 자동 덕킹 ─────────
    print("[S3] BGM 2곡 정적 검사")
    bgm1 = os.path.join(ROOT, "assets", "auction", "bgm_01.mp3")
    bgm2 = os.path.join(ROOT, "assets", "auction", "bgm_02.mp3")
    b1 = os.path.getsize(bgm1) if os.path.isfile(bgm1) else 0
    b2 = os.path.getsize(bgm2) if os.path.isfile(bgm2) else 0
    ok(os.path.isfile(bgm1) and os.path.isfile(bgm2), "assets/auction/bgm_01.mp3 · bgm_02.mp3 존재")
    ok(1.0 * 1024 * 1024 <= b1 <= 1.1 * 1024 * 1024 and 1.0 * 1024 * 1024 <= b2 <= 1.1 * 1024 * 1024,
       "BGM 2곡 웹 최적화 용량 약 1.0~1.1MB/곡 (%d · %d bytes)" % (b1, b2))
    for key in ("sqgg_auc_bgm", "sqgg_auc_bgm_track", "sqgg_auc_bgm_vol"):
        ok('"%s"' % key in html, "localStorage 저장키 %s" % key)
    ok("window.AUCTION_BGM" in html and "BGM_DUCK_RATIO = 0.35" in html, "테스트 핸들 window.AUCTION_BGM · 덕킹 비율 35%")
    ok("assets/auction/bgm_01.mp3" in html and "assets/auction/bgm_02.mp3" in html and ".loop = true" in html, "BGM 2곡 상대경로 · 루프 재생")
    hb = html.split('id="bgmBar"')[1].split('<span class="role-tag"')[0] if 'id="bgmBar"' in html else ""
    ok(all(x in hb for x in ('id="bgmToggle"', 'id="bgmTrk1"', 'id="bgmTrk2"', 'id="bgmVol"', 'id="bgmMute"')), "헤더 BGM 미니 플레이어: 재생 토글 · 01/02 트랙 · 볼륨 · 음소거")
    ok(hb.count("<svg") == 4 and ">01<" in hb and ">02<" in hb and 'onclick="bgmToggle()"' in hb and 'onclick="bgmSetTrack(1)"' in hb and 'onclick="bgmSetTrack(2)"' in hb and 'onclick="bgmToggleMute()"' in hb,
       "BGM 컨트롤 인라인 SVG 4개 · 01/02 라벨 · onclick 핸들러")
    ctd = html.split('id="castToggle"')[1].split('</button>')[1] if 'id="castToggle"' in html else ""
    ok('id="bgmBar"' in ctd.split('<span class="role-tag"')[0], "BGM 바는 '중계' 토글 바로 옆에 배치")

    # ── S4 정적 검사: 2-in-1 대회 참가 신청 모달 · 신청 명단 불러오기 ────
    print("[S4] 2-in-1 대회 참가 신청 정적 검사")
    for token in ("/tourney/signups?id=", '"/tourney/signup"', "/tourney/signup/cancel", "대회 참가 신청", "신청 명단 불러오기",
                  "신청 / 수정", "신청 취소", "DISCORD", "WEB", "디스코드 채널에도 자동 등록됐어요!",
                  "명단 등록 완료! (디스코드와 단일 명단 공유 — 이중 신청 불필요)", "불러오기 완료 (웹 ", "window.AUCTION_SIGNUP"):
        ok(token in html, "2-in-1 대회 신청 계약/문구: " + token)
    sg_a = html.find("/* ---------- 2-in-1 대회 참가 신청")
    sg_b = html.find("/* ---------- 화면 조각: 방 만들기 ---------- */", sg_a + 1)
    sg_blk = html[sg_a:sg_b] if (sg_a >= 0 and sg_b > sg_a) else ""
    ok(len(sg_blk) > 5000, "2-in-1 신청 신규 JS 블록 존재 (%d자)" % len(sg_blk))
    ok(len(sg_blk) > 0 and EMO_RE.search(sg_blk) is None, "2-in-1 신청 신규 JS 이모지 0건")
    ok(len(sg_blk) > 0 and "멸망전" not in sg_blk, "2-in-1 신청 신규 JS '멸망전' 0건")
    sg_modal = html.split('id="signupModal"')[1].split('<div class="toast"')[0] if 'id="signupModal"' in html else ""
    ok(len(sg_modal) > 300 and EMO_RE.search(sg_modal) is None and "멸망전" not in sg_modal, "신청 모달 HTML 이모지 0 · '멸망전' 0")
    ok(all(('id="%s"' % fid) in sg_modal for fid in ("sgNick", "sgMainPos", "sgSubPos", "sgTier", "sgChamps", "sgComment", "sgSubmitBtn", "sgCancelBtn", "sgList", "sgCount", "sgRefreshBtn", "sgCloseBtn")),
       "신청 모달 입력 6종 · 버튼 · 실시간 현황 리스트")
    ok(all(('value="%s"' % p) in sg_modal for p in ("탑", "정글", "미드", "원딜", "서폿")), "주포지션·부포지션 5개 옵션 (탑/정글/미드/원딜/서폿)")
    ok('id="rosterLoadBtn"' in html and 'id="rosterBadge"' in html and 'id="signupOpenBtn"' in html, "'대회 참가 신청' · '신청 명단 불러오기' 버튼 · 완료 배지")

    # ── S5 정적 검사: 실시간 채팅 · 팀별 초기 예산 · 효과음 3종 · [Space] · 문구 ──
    print("[S5] 채팅 · 차등 예산 · 효과음 · [Space] 정적 검사")
    sfx_dir = os.path.join(ROOT, "assets", "auction", "sfx")
    sfx_files = {n: os.path.join(sfx_dir, n + ".mp3") for n in ("bid", "sold", "pass")}
    ok(all(os.path.isfile(fp) for fp in sfx_files.values()), "assets/auction/sfx/{bid,sold,pass}.mp3 3종 존재")
    sfx_sizes = {n: (os.path.getsize(fp) if os.path.isfile(fp) else 0) for n, fp in sfx_files.items()}
    ok(all(2000 <= sz <= 120000 for sz in sfx_sizes.values()), "효과음 3종 용량 2KB~120KB (%s)" % sfx_sizes)
    ok("assets/auction/sfx/bid.mp3" in html and "assets/auction/sfx/sold.mp3" in html and "assets/auction/sfx/pass.mp3" in html,
       "효과음 3종 상대경로를 HTML 이 참조")
    ok("window.AUCTION_CUSTOM_SFX" in html and "window.AUCTION_SFX" in html and "function sfxPlay(" in html,
       "효과음 슬롯 AUCTION_CUSTOM_SFX · 재생 sfxPlay · 테스트 핸들 AUCTION_SFX")
    ok("function sfxEnabled(" in html and "BGM.muted" in html and "SFX_VOL" in html, "효과음이 BGM 음소거·볼륨 설정과 연동")
    for token in ("id=\"chatList\"", "id=\"chatInput\"", "id=\"chatForm\"", "id=\"chatPane\"", "id=\"chatNick\"",
                  "maxlength=\"300\"", "function sendChat(", "function chatClean(", "function setChatTab(",
                  "data-ctab=\"chat\"", "data-ctab=\"feed\"", "id=\"logList\"", "CHAT_STICKERS", "sqgg_auc_chat_nick"):
        ok(token in html, "채팅 구현 토큰: " + token)
    ok(all(x in html for x in (".chat-badge.host", ".chat-badge.player", ".chat-badge.spectator", ".chat-team", ".chat-bubble")), "채팅 배지 host/player/spectator 스타일 · 팀명/색 · 말풍선 요소")
    ok("\\uff1c" in html and ".replace(/</g" in html, "채팅 XSS 무해화 — < > 전각 치환 + esc() 렌더")
    ok("function teamBudget(" in html and "function syncTeamBudgets(" in html and "teamBudgetInput(" in html and "initialBudget" in html,
       "팀별 초기 예산 계산·편집기·API initialBudget 반영")
    ok("팀별 초기 예산" in html and "팀명,팀장[,초기 예산]" in html, "방 만들기 화면 팀별 초기 예산 입력 안내")
    ok("function onHostSpace(" in html and 'e.code !== "Space"' in html and "function isTypingTarget(" in html and "function modalOpen(" in html,
       "[Space] 일시정지/재개 핸들러 · 입력칸/모달 무시 가드")
    ok('[Space]' in html and 'id="pauseBtn"' in html and 'class="kbd-hint"' in html, "진행자 일시정지 버튼 [Space] 힌트")
    ok("유찰 재경매 시작 · " in html and "reauction: true" in html, "로컬 데모 재경매 로그 '유찰 재경매 시작 · 이름' + reauction 플래그")
    ok("12팀 경매장" not in html, "로비 고정 문구 '12팀 경매장' 제거")
    ok("최대 24팀 경매장" in html, "로비 가변 문구 '최대 24팀 경매장'")
    ok("기본 OFF" not in html, "auction.html 에 '기본 OFF' 없음(중계·BGM 기본 ON)")
    ok("포지션 슬롯" not in html and "pos-slot" not in html and "빈 슬롯" in html, "팀 카드 포지션 슬롯 표기 미포함 — 기존 '빈 슬롯' 구조 유지")
    ok(html.count('<li class="tc-slot empty">빈 슬롯</li>') == 1 and "tc-slot" in html, "팀 카드 슬롯은 기존 균일 빈 슬롯 그대로")

    # ── S6 정적 검사: 브장신 디시콘 12종 · 사진 첨부 · 내 닉네임 바 ──
    print("[S6] 브장신 디시콘 12종 · 사진 첨부 · 내 닉네임 바 정적 검사")
    emo_dir = os.path.join(ROOT, "assets", "auction", "emotes")
    emo_ids = ["brj_gaza", "brj_mollu", "brj_bargain", "brj_flex", "brj_chaos", "brj_ok",
               "brj_overpay", "brj_pass", "brj_steal", "brj_poor", "brj_snipe", "brj_nice"]
    emo_labels = ["가즈아!", "몰?루", "꿀매물!", "플렉스!", "와장창~", "오케이!", "호구!", "유찰~", "날먹!", "파산..", "스나이핑!", "나이스!"]
    emo_bad, emo_total = [], 0
    for eid in emo_ids:
        fp = os.path.join(emo_dir, eid + ".webp")
        if not os.path.isfile(fp):
            emo_bad.append(eid + ":missing"); continue
        raw = open(fp, "rb").read()
        emo_total += len(raw)
        if not (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP" and 5000 <= len(raw) <= 20000):
            emo_bad.append(eid + ":hdr")
    ok(not emo_bad, "assets/auction/emotes/brj_*.webp 12종 — 진짜 WebP · 각 5~20KB (합계 %d bytes, %s)" % (emo_total, emo_bad[:3]))
    ok(sorted(os.listdir(emo_dir)) == sorted(e + ".webp" for e in emo_ids), "emotes 폴더 정확히 12개 파일")
    ok(all(('id: "%s"' % e) in html for e in emo_ids), "auction.html CHAT_STICKERS 에 12종 id 모두 등록")
    ok(all(('label: "%s"' % l) in html for l in emo_labels), "브장신 12종 캡션 라벨 모두 존재")
    ok("assets/auction/emotes/" in html and '".webp"' in html and "CHAT_STICKER_IDS" in html, "이모티콘 상대경로 assets/auction/emotes/*.webp + 화이트리스트 맵")
    ok("CHAT_QUICK" not in html and ".cq-btn" not in html and "chatQuick(" not in html, "기존 유니코드 이모지 빠른 버튼 5종 제거")
    ok("function chatSendSticker(" in html and "function chatTrayToggle(" in html and "function chatTrayHtml(" in html and 'id="chatStickerBtn"' in html and 'id="chatStickerTray"' in html,
       "브장신 토글 버튼 → 12종 트레이 → 클릭 즉시 스티커 전송")
    ok(".chat-tray-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))" in html and ".stk-btn:hover" in html and "transform:scale(1.12)" in html,
       "트레이 4×3 그리드 · 호버 확대(1.12배)")
    ok('class="chat-sticker"' in html and 'width="104" height="104"' in html and ".chat-sticker{display:block;width:104px;height:104px" in html,
       "스티커 말풍선 렌더 104px · 투명 WebP")
    ok('id="chatPhotoInput"' in html and 'accept="image/png,image/jpeg,image/webp,image/gif"' in html and 'id="chatPhotoBtn"' in html,
       "사진 버튼 + file input(png/jpeg/webp/gif)")
    ok("function chatOnPaste(" in html and 'document.addEventListener("paste"' in html and "getAsFile" in html, "Ctrl+V 이미지 붙여넣기(paste) 지원")
    ok("function chatPhotoFile(" in html and "CHAT_PHOTO_SIDE = 480" in html and "CHAT_PHOTO_MAX = 32768" in html and "[0.72, 0.55, 0.40, 0.30, 0.22, 0.15]" in html,
       "캔버스 리사이즈 최대 변 480px · 품질 사다리 0.72→0.15 · dataURL ≤ 32KB")
    ok('toDataURL("image/webp"' in html and 'toDataURL("image/jpeg"' in html and 'fillStyle = "#ffffff"' in html, "WebP 우선 → 용량 초과·미지원 시 JPEG(흰 배경) 폴백")
    ok('id="chatAttach"' in html and "function chatPhotoClear(" in html and 'id="chatPhotoClearBtn"' in html, "전송 전 미리보기 칩 + × 취소")
    ok("function chatMeBarHtml(" in html and 'id="chatMe"' in html and 'class="chat-badge ${info.role}"' in html and 'badge: "팀장" + (tn ? "(" + tn + ")" : "")' in html,
       "입력창 위 내 역할·닉네임 바 — 진행자 · 팀장(팀명) · 관전")
    ok("function chatNickStart(" in html and "function chatNickDone(" in html and 'id="chatNickBtn"' in html and 'id="chatNick"' in html,
       "관전 닉네임 영역 클릭 → 인라인 수정(Enter·blur 확정) · localStorage sqgg_auc_chat_nick 유지")
    ok("CHAT_STICKER_IDS[c.sticker]" in html and "chatImgOk(c.image)" in html and "data:image\\/(webp|jpeg|png)" in html,
       "서버 스냅샷도 스티커 화이트리스트 · 이미지 dataURL 검증 후만 렌더")
    ok("CHAT_PHOTO_KEEP = 15" in html and "function chatTrimImages(" in html and "imgExp = true" in html, "로컬 데모도 방당 사진 15장 상한 · 오래된 사진 imgExp")

    srv, base = serve()
    url = base + PAGE

    def http_get(path):
        try:
            with urllib.request.urlopen(base + path, timeout=5) as r:
                return r.status, len(r.read())
        except Exception as e:
            return 0, 0
    for f, n in (("assets/auction/bgm_01.mp3", b1), ("assets/auction/bgm_02.mp3", b2)):
        st, ln = http_get("/" + f)
        ok(st == 200 and ln == n and ln > 1000000, "BGM HTTP 200 %s (%d bytes)" % (f, ln))
    for nm in ("bid", "sold", "pass"):
        st, ln = http_get("/assets/auction/sfx/" + nm + ".mp3")
        ok(st == 200 and ln == sfx_sizes[nm] and ln > 2000, "효과음 HTTP 200 assets/auction/sfx/%s.mp3 (%d bytes)" % (nm, ln))
    intro_http = [(f, http_get("/assets/auction/voice/" + f)[0]) for f in vmp3 if f.startswith("auc_intro_")]
    ok(len(intro_http) == 15 and all(s == 200 for _, s in intro_http), "후보 소개 mp3 15개 전부 HTTP 200")
    emo_http = [(e, http_get("/assets/auction/emotes/" + e + ".webp")) for e in emo_ids]
    ok(len(emo_http) == 12 and all(s == 200 and ln_ > 5000 for _, (s, ln_) in emo_http), "브장신 스티커 webp 12종 전부 HTTP 200")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            ctx = b.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
            fake_unready_api(ctx)
            errs = []

            def wire(pg):
                pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)

            # ── A 첫 화면 ─────────────────────────────────────────────
            print("[A] 첫 화면 (방 만들기)")
            pg = ctx.new_page()
            wire(pg)
            pg.goto(url, wait_until="domcontentloaded")
            pg.wait_for_timeout(300)
            a = pg.evaluate("""() => ({
              h1: document.querySelector('.hero h1').textContent,
              role: document.getElementById('app').dataset.role,
              fields: ['roomName','budget','bidStep','timerSec','extendSec','teamList','playerList','createBtn','joinCode','joinBtn'].filter(id => !!document.getElementById(id)).length,
              bannerHidden: document.getElementById('demoBanner').hidden,
              chipHidden: document.getElementById('modeChip').hidden,
              overflow: document.documentElement.scrollWidth <= document.documentElement.clientWidth,
            })""")
            ok(a["h1"] == "실시간 경매" and a["role"] == "entry", "첫 화면: 실시간 경매 · 방 만들기(entry)")
            ok(a["fields"] == 10, "방 만들기 입력 필드 10개 존재 (%d)" % a["fields"])
            ok(a["bannerHidden"] and a["chipHidden"], "입장 화면에서는 로컬 데모 배너·모드 칩 숨김")
            ok(a["overflow"], "1280 첫 화면 가로 넘침 0")
            ok(len(emoji_hits(pg)) == 0, "첫 화면 UI 이모지 0")
            # 빈 폼 제출 → 오류
            pg.click("#createBtn")
            pg.wait_for_timeout(150)
            ok("대회명" in pg.evaluate("() => document.getElementById('formErr').textContent"), "빈 폼 제출 시 대회명 오류 표시")
            # 예시 채우기
            pg.click("#sampleBtn")
            pg.wait_for_timeout(120)
            sv = pg.evaluate("() => ({name: document.getElementById('roomName').value, teams: document.getElementById('teamList').value.split('\\n').length, players: document.getElementById('playerList').value.split('\\n').length})")
            ok(sv["name"] and sv["teams"] == 3 and sv["players"] == 10, "예시 채우기: 팀 3 · 선수 10")
            ok(len(errs) == 0, "첫 화면 콘솔 오류 0 %s" % errs[:2])

            # ── B 방 생성 → 로컬 데모 폴백 ────────────────────────────
            print("[B] 방 만들기 → 로컬 데모 폴백")
            pg.fill("#roomName", "제11회 멸망전 테스트")
            pg.fill("#budget", "1500")
            pg.select_option("#bidStep", "5")
            pg.fill("#timerSec", "5")
            pg.fill("#extendSec", "3")
            pg.click("#createBtn")
            pg.wait_for_url("**room=**", timeout=12000)
            pg.wait_for_timeout(500)
            bstate = pg.evaluate("""() => ({
              role: document.getElementById('app').dataset.role,
              url: location.href,
              code: document.getElementById('roomCode').textContent,
              chip: document.getElementById('modeChip').textContent,
              banner: document.getElementById('demoBanner').hidden ? '' : document.getElementById('demoBanner').textContent,
              status: document.getElementById('statusChip').textContent,
              teams: document.querySelectorAll('#teamBoard .team-card').length,
              remain: document.getElementById('remainCount').textContent,
              inv: document.querySelectorAll('#inviteBox .link-row').length,
              mode: AUCTION.app().mode,
              apibase: AUCTION.app().apiBase,
            })""")
            ok(bstate["role"] == "host" and bstate["mode"] == "local", "방 생성 폴백 → 진행자 화면 · 로컬 데모")
            ok(re.fullmatch(r"[A-Z0-9]{6,8}", bstate["code"]) is not None, "방 코드 발급: %s" % bstate["code"])
            ok("host=" in bstate["url"] and "demo=1" in bstate["url"], "진행자 링크에 host 토큰·demo=1")
            ok(bstate["chip"] == "로컬 데모" and "이 브라우저 안에서만" in bstate["banner"], "로컬 데모 안내 배너·모드 칩")
            ok(bstate["status"] == "대기" and bstate["teams"] == 3 and bstate["remain"] == "10", "대기 상태 · 팀 3 · 남은 매물 10")
            ok(bstate["inv"] == 5, "초대 링크 5개 (관전 · 진행자 · 팀장 3)")
            ok(bstate["apibase"] == API_BASE, "기본 API 베이스 확인: %s" % bstate["apibase"])
            room_id = bstate["code"]
            # 초대 링크 내용
            inv = pg.evaluate("""() => { const is = [...document.querySelectorAll('#inviteBox .link-inp')]; return is.map(i => i.value); }""")
            ok(any("room=" in u and "host=" not in u and "team=" not in u and "demo=1" in u for u in inv), "관전 링크: room + demo")
            ok(any("host=" in u for u in inv), "진행자 링크: host 토큰")
            cap_links = [u for u in inv if "team=" in u and "cap=" in u]
            ok(len(cap_links) == 3, "팀장별 입찰 링크 3개 (team+cap)")
            cap_url = {u.split("team=")[1].split("&")[0]: u for u in cap_links}
            spec_url = [u for u in inv if "host=" not in u and "team=" not in u][0]

            # ── C 실시간 입찰 ─────────────────────────────────────────
            print("[C] 실시간 입찰 · 동기화")
            cap1 = ctx.new_page(); wire(cap1)
            cap1.goto(cap_url["t1"], wait_until="domcontentloaded"); cap1.wait_for_timeout(400)
            cap2 = ctx.new_page(); wire(cap2)
            cap2.goto(cap_url["t2"], wait_until="domcontentloaded"); cap2.wait_for_timeout(400)
            spec = ctx.new_page(); wire(spec)
            spec.goto(spec_url, wait_until="domcontentloaded"); spec.wait_for_timeout(400)
            ok(cap1.evaluate("() => document.getElementById('app').dataset.role") == "captain", "팀장 링크 → 팀장 입찰 화면")
            ok(cap1.evaluate("() => document.querySelectorAll('#teamBoard .team-card.mine').length") == 1, "내 팀 카드 강조")
            ok(spec.evaluate("() => document.getElementById('app').dataset.role") == "spectator" and spec.evaluate("() => !document.getElementById('bidBox') && !document.getElementById('hostBox')"), "관전 링크 → 읽기 전용 관전 화면")
            ok(cap1.evaluate("() => document.getElementById('bidBtn').disabled") is True, "경매 시작 전에는 입찰 버튼 잠김")

            # 진행자: 경매 시작
            pg.click("#startBtn")
            wait_state(pg, "s.status === 'live' && s.current && s.current.name === '선수1'")
            pg.wait_for_timeout(250)
            ends1 = pg.evaluate("() => AUCTION.state().endsAt")
            ok(pg.evaluate("() => document.getElementById('curName').textContent") == "선수1", "진행자 시작 → 현재 매물 '선수1'")
            ok(pg.evaluate("() => document.getElementById('statusChip').textContent") == "진행 중", "상태 칩 '진행 중'")
            ok(cap1.evaluate("() => document.getElementById('curName').textContent") == "선수1", "팀장 화면에 같은 매물 표시(동기화)")
            ok(spec.evaluate("() => document.getElementById('curName').textContent") == "선수1", "관전 화면에 같은 매물 표시(동기화)")
            cd1 = cap1.evaluate("() => document.getElementById('cdSec').textContent")
            cap1.wait_for_timeout(500)
            cd2 = cap1.evaluate("() => document.getElementById('cdSec').textContent")
            ok(cd1 != cd2, "카운트다운이 줄어든다 (%s → %s)" % (cd1, cd2))

            # 팀장1: 스나이핑 연장 확인을 위해 마감 3초 미만까지 기다린 뒤 +10 입찰
            pg.wait_for_timeout(1900)
            cap1.click('.btn.quick[data-delta="10"]')
            wait_state(pg, "s.highestBid === 10 && s.highestTeamId === 't1'")
            ends2 = pg.evaluate("() => AUCTION.state().endsAt")
            ok(ends2 > ends1, "스나이핑 방지 연장: 마감 3초 미만 입찰로 endsAt 연장 (%d → %d)" % (ends1, ends2))
            pg.wait_for_timeout(350)
            ok(pg.evaluate("() => document.getElementById('hiBid').textContent") == "10P" and pg.evaluate("() => document.getElementById('hiTeam').textContent") == "팀A", "진행자 화면 최고 입찰 10P · 팀A (실시간)")
            ok(spec.evaluate("() => document.getElementById('hiBid').textContent") == "10P", "관전 화면 최고 입찰 10P (실시간)")
            ok(cap1.evaluate("() => document.querySelectorAll('#teamBoard .team-card.hi').length") == 1, "최고 입찰 팀 카드 강조")
            ok(len(pg.evaluate("() => AUCTION.state().history.filter(h => h.type === 'extend')")) == 1, "연장 로그 1건")

            # 팀장1 연속 입찰 방지(현재 최고 입찰자)
            cap1.evaluate("() => doBid(20)")
            cap1.wait_for_timeout(120)
            ok("이미 최고 입찰자" in cap1.evaluate("() => document.getElementById('bidMsg').textContent"), "연속 본인 입찰 거부 문구")
            ok(cap1.evaluate("() => [...document.querySelectorAll('.btn.quick')].every(b => b.disabled)"), "최고 입찰자일 때 빠른 호가 버튼 비활성")

            # 팀장2: 최소 호가 미만 → 거부, 예산 초과 → 거부, 정상 105P → 입찰
            cap2.fill("#bidInput", "12")
            cap2.click("#bidBtn")
            cap2.wait_for_timeout(120)
            ok("최소 호가 15P" in cap2.evaluate("() => document.getElementById('bidMsg').textContent"), "최소 호가 미만 거부 (12 < 15P)")
            cap2.fill("#bidInput", "5000")
            cap2.click("#bidBtn")
            cap2.wait_for_timeout(120)
            ok("잔여 예산 1,500P" in cap2.evaluate("() => document.getElementById('bidMsg').textContent"), "팀 잔여 예산 초과 거부 (5,000 > 1,500P)")
            cap2.fill("#bidInput", "105")
            cap2.click("#bidBtn")
            wait_state(pg, "s.highestBid === 105 && s.highestTeamId === 't2'")
            cap2.wait_for_timeout(200)
            ok(pg.evaluate("() => document.getElementById('hiBid').textContent") == "105P" and pg.evaluate("() => document.getElementById('hiTeam').textContent") == "팀B", "팀장2 105P 입찰 → 진행자 화면 반영")
            ok(cap2.evaluate("() => document.getElementById('bidInput').value") == "", "입찰 성공 후 직접 입력칸 비움")

            # 팀장1: +50 → 155P
            cap1.click('.btn.quick[data-delta="50"]')
            wait_state(pg, "s.highestBid === 155 && s.highestTeamId === 't1'")
            pg.wait_for_timeout(250)
            ok(spec.evaluate("() => document.getElementById('hiTeam').textContent") == "팀A", "팀장1 +50 → 155P · 관전 화면 반영")

            # ── D 마감 · 유찰 · 되돌리기 · 일시정지 ───────────────────
            print("[D] 마감 · 유찰 · 되돌리기 · 일시정지")
            pg.click("#closeBtn")
            wait_state(pg, "s.current === null && s.highestBid === null")
            dstate = pg.evaluate("""() => { const s = AUCTION.state(); return {
              p: s.teams[0].players, remain: s.players.length, passed: s.passed.length,
              log: [...document.querySelectorAll('#logList .log-t')].map(e => e.textContent).slice(0, 4),
              tc: document.querySelector('#teamBoard .team-card[data-team="t1"] .tc-rem').textContent,
            }; }""")
            ok(len(dstate["p"]) == 1 and dstate["p"][0]["name"] == "선수1" and dstate["p"][0]["price"] == 155, "낙찰: 팀A 로스터에 선수1 155P")
            ok(dstate["remain"] == 9, "남은 매물 10 → 9")
            ok(any("낙찰" in t and "팀A" in t for t in dstate["log"]), "낙찰 로그 표시")
            ok(dstate["tc"] == "1,345P", "팀A 잔여 예산 1,500 → 1,345P (차감)")
            ok(pg.evaluate("() => document.getElementById('statusChip').textContent") == "진행 중", "마감 후 다음 매물 대기 (진행 중 유지)")

            # 다음 매물(선수2) 시작 → 입찰 없이 마감 → 유찰
            pg.click("#startBtn")
            wait_state(pg, "s.current && s.current.name === '선수2'")
            pg.wait_for_timeout(150)
            pg.click("#closeBtn")
            wait_state(pg, "s.current === null && s.passed.length === 1")
            ok(pg.evaluate("() => document.getElementById('passCount').textContent") == "1" and pg.evaluate("() => document.getElementById('remainCount').textContent") == "8", "유찰 1 · 남은 매물 8")

            # 되돌리기 → 선수2 유찰 취소(현재 매물로 복원)
            pg.click("#undoBtn")
            wait_state(pg, "s.current && s.current.name === '선수2' && s.passed.length === 0")
            ok(pg.evaluate("() => document.getElementById('curName').textContent") == "선수2", "되돌리기 → 선수2 매물 복원 · 유찰 0")
            # 다시 마감 → 유찰 확정, 다음 매물(선수3) 시작
            pg.click("#closeBtn")
            wait_state(pg, "s.current === null && s.passed.length === 1")
            pg.click("#startBtn")
            wait_state(pg, "s.current && s.current.name === '선수3'")
            pg.wait_for_timeout(200)

            # 일시정지 → 카운트다운 정지 → 재개
            pg.click("#pauseBtn")
            wait_state(pg, "s.status === 'paused'")
            pg.wait_for_timeout(250)
            ok(pg.evaluate("() => document.getElementById('statusChip').textContent") == "일시정지", "일시정지 상태 칩")
            cdP1 = pg.evaluate("() => document.getElementById('cdSec').textContent")
            pg.wait_for_timeout(700)
            cdP2 = pg.evaluate("() => document.getElementById('cdSec').textContent")
            ok(cdP1 == cdP2, "일시정지 중 카운트다운 정지 (%s)" % cdP1)
            ok(cap1.evaluate("() => document.getElementById('bidBtn').disabled") is True, "일시정지 중 입찰 버튼 잠김")
            pg.click("#pauseBtn")
            wait_state(pg, "s.status === 'live'")
            pg.wait_for_timeout(500)
            cdR = pg.evaluate("() => document.getElementById('cdSec').textContent")
            ok(cdR != cdP2, "재개하면 카운트다운 다시 흐름 (%s → %s)" % (cdP2, cdR))

            # ── F 1280 한 화면 · 390 모바일 ───────────────────────────
            print("[F] 1280 한 화면 · 390 모바일")
            fit = pg.evaluate("""() => {
              const r = el => el ? el.getBoundingClientRect() : null;
              const st = r(document.getElementById('stage')), tb = r(document.getElementById('teamBoard')), lg = r(document.getElementById('logList'));
              return { sh: document.documentElement.scrollHeight, ih: innerHeight,
                stageBottom: Math.round(st.bottom), teamBottom: Math.round(tb.bottom), logBottom: Math.round(lg.bottom),
                cols: getComputedStyle(document.querySelector('.live-grid')).gridTemplateColumns };
            }""")
            ok(fit["sh"] <= fit["ih"] + 2, "1280×900 진행 중 화면이 한 화면에 (높이 %d)" % fit["sh"])
            ok(fit["stageBottom"] <= fit["ih"] and fit["teamBottom"] <= fit["ih"] and fit["logBottom"] <= fit["ih"],
               "1280 한 화면에 매물·입찰(%d) · 팀 로스터(%d) · 로그(%d) 보임" % (fit["stageBottom"], fit["teamBottom"], fit["logBottom"]))
            ok(len(fit["cols"].split(" ")) == 3, "1280 3열 배치: %s" % fit["cols"])

            # 390 첫 화면 (새 컨텍스트)
            ctxm = b.new_context(viewport={"width": 390, "height": 844})
            fake_unready_api(ctxm)
            m_entry = ctxm.new_page()
            merrs = []
            m_entry.on("pageerror", lambda e: merrs.append("pageerror: " + str(e)))
            m_entry.goto(url, wait_until="domcontentloaded")
            m_entry.wait_for_timeout(300)
            ok(no_overflow(m_entry), "390 첫 화면 가로 넘침 0")
            ok(len(emoji_hits(m_entry)) == 0, "390 첫 화면 UI 이모지 0")
            m_entry.close()
            ctxm.close()

            # 같은 방 화면(진행자·팀장·관전)을 390 으로 줄여 확인
            for name, page in (("진행자", pg), ("팀장", cap1), ("관전", spec)):
                page.set_viewport_size({"width": 390, "height": 844})
                page.wait_for_timeout(250)
                sw = page.evaluate("() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                ok(sw[0] <= sw[1], "390 진행 중 %s 가로 넘침 0 (%d/%d)" % (name, sw[0], sw[1]))
            for name, page in (("진행자", pg), ("팀장", cap1), ("관전", spec)):
                page.set_viewport_size({"width": 1280, "height": 900})
                page.wait_for_timeout(150)

            # ── E 종료 · 결과 · JSON 내보내기 ─────────────────────────
            print("[E] 경매 종료 · 결과 · JSON 내보내기")
            pg.click("#finishBtn")
            wait_state(pg, "s.status === 'finished'")
            pg.wait_for_timeout(250)
            ok(pg.evaluate("() => !!document.getElementById('resultPanel') && document.getElementById('statusChip').textContent === '종료'"), "종료 → 결과 화면 · 상태 '종료'")
            rtext = pg.evaluate("() => document.getElementById('resultText').textContent")
            ok("[실시간 경매 결과]" in rtext and "팀A" in rtext and "선수1" in rtext, "결과 텍스트에 시상 요약")
            ok(EMO_RE.search(rtext) is None, "결과 텍스트 이모지 0")
            ok(len(emoji_hits(pg)) == 0, "결과 화면 UI 이모지 0")

            # 결과 텍스트 복사
            pg.click("#copyTextBtn")
            pg.wait_for_timeout(250)
            clip = pg.evaluate("() => navigator.clipboard.readText()")
            ok(clip == rtext, "결과 텍스트 복사 = 화면 결과 텍스트")
            ok(EMO_RE.search(clip) is None, "복사된 텍스트도 이모지 0")

            # JSON 다운로드
            with pg.expect_download(timeout=5000) as dl:
                pg.click("#exportBtn")
            path = dl.value.path()
            fname = dl.value.suggested_filename
            raw = open(path, encoding="utf-8").read()
            arch_file = json.loads(raw)
            ok(fname.startswith("squad-gg-auction-") and fname.endswith(".json"), "다운로드 파일명: %s" % fname)
            ok(EMO_RE.search(raw) is None, "내보낸 JSON 이모지 0")
            ok(arch_file.get("schemaVersion") == 1 and isinstance(arch_file.get("auctions"), list) and len(arch_file["auctions"]) == 1, "JSON 아카이브: schemaVersion 1 · auctions 1회차")
            ok(isinstance(arch_file.get("budgetBasis"), str) and str(arch_file.get("updatedAt", "")).endswith("Z"), "JSON 아카이브: budgetBasis·updatedAt")
            exp = arch_file["auctions"][0]
            ok(exp.get("id") == room_id and exp.get("sourceId") is None and exp.get("name") == "제11회 멸망전 테스트", "JSON: id·sourceId·name")
            ok(exp.get("mode") == "AUCTION" and isinstance(exp.get("budget"), int) and exp.get("budget") == 1500, "JSON: mode=AUCTION · budget=1500")
            ok(isinstance(exp.get("finishedAt"), str) and exp["finishedAt"].endswith("Z"), "JSON: finishedAt ISO(UTC)")
            ok(isinstance(exp.get("note"), str) and "유찰" in exp["note"], "JSON: note 에 유찰 수")
            tms = exp.get("teams", [])
            ok(len(tms) == 3 and all(set(("captain", "name", "players")) <= set(t.keys()) for t in tms), "JSON: teams 3 · captain/name/players")
            pa = tms[0]
            ok(pa["name"] == "팀A" and pa["captain"] == "팀장A" and len(pa["players"]) == 1, "JSON: 팀A 선수 1명")
            pl = pa["players"][0]
            ok(set(("name", "pos", "tier", "price", "pick")) <= set(pl.keys()), "JSON: 선수 필드 name/pos/tier/price/pick")
            ok(pl["name"] == "선수1" and pl["pos"] == "탑" and pl["tier"] == "플레티넘" and pl["price"] == 155 and pl["pick"] is None, "JSON: 선수1 탑 플레티넘 155P pick null")
            bad_pos = [p["pos"] for t in tms for p in t["players"] if p["pos"] not in POS_OK]
            bad_price = [p["price"] for t in tms for p in t["players"] if not isinstance(p["price"], int)]
            ok(not bad_pos and not bad_price, "JSON: pos 한글 5포지션 · price 정수")
            ok(all(sum(p["price"] for p in t["players"]) <= exp["budget"] for t in tms), "JSON: 팀별 사용액 <= budget")
            # data/auctions.json 아카이브 형식과 같은 모양인지 (배열에 추가 가능한 회차 1개)
            arch = json.load(open(os.path.join(ROOT, "data", "auctions.json"), encoding="utf-8"))
            req_keys = set(arch["auctions"][0].keys()) - {"prices"}
            ok(req_keys <= set(exp.keys()), "data/auctions.json 회차와 같은 필드 (%s)" % ",".join(sorted(req_keys)))
            ok(arch.get("schemaVersion") == 1, "data/auctions.json 스키마 버전 1 유지")

            # 관전 화면도 종료 결과를 본다
            spec.wait_for_function("() => !!document.getElementById('resultPanel')", timeout=4000)
            ok(spec.evaluate("() => document.getElementById('resultText').textContent").startswith("[실시간 경매 결과]"), "관전 화면에도 종료 결과 표시")

            # 종료 되돌리기 → 다시 진행 중 → 다시 종료
            pg.click("#reopenBtn")
            wait_state(pg, "s.status === 'live'")
            ok(pg.evaluate("() => !!document.getElementById('stage') && !document.getElementById('resultPanel')"), "종료 되돌리기 → 진행 화면 복귀")
            pg.click("#finishBtn")
            wait_state(pg, "s.status === 'finished'")

            # 콘솔 오류 0 (전 페이지)
            ok(len(errs) == 0, "전체 흐름 콘솔 오류 0 %s" % errs[:3])
            ok(len(merrs) == 0, "390 첫 화면 스크립트 오류 0 %s" % merrs[:2])

            pg.close(); cap1.close(); cap2.close(); spec.close()
            ctx.close()

            # ── L 봇 API 계약 모드 (bot PR #171 `/auction/*` 계약 스텁) ─────
            print("[L] 봇 API 계약 모드")
            fake = FakeAuctionApi()
            ctx2 = b.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
            fake_contract_api(ctx2, fake)
            lerrs = []

            def lwire(pg):
                pg.on("pageerror", lambda e: lerrs.append("pageerror: " + str(e)))
                # 일부러 넣은 잘못된 입찰(409 too_low/over_budget/same_bidder 등)의 네트워크 409 로그는 제외한다
                pg.on("console", lambda m: lerrs.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)

            lpg = ctx2.new_page(); lwire(lpg)
            lpg.goto(url, wait_until="domcontentloaded"); lpg.wait_for_timeout(250)
            lpg.click("#sampleBtn")
            lpg.evaluate("() => { const el = document.getElementById('playerList'); el.value = el.value.replace('선수1,탑,플레티넘', '선수1,탑,플레티넘,아리,미드 주도권'); }")
            lpg.fill("#roomName", "API 계약 테스트")
            lpg.fill("#timerSec", "8")
            lpg.fill("#extendSec", "3")
            lpg.click("#createBtn")
            lpg.wait_for_url("**room=**", timeout=10000); lpg.wait_for_timeout(900)
            lst = lpg.evaluate("""() => ({ role: document.getElementById('app').dataset.role, mode: AUCTION.app().mode,
                url: location.href, chip: document.getElementById('modeChip').textContent,
                bannerHidden: document.getElementById('demoBanner').hidden,
                code: document.getElementById('roomCode').textContent,
                teams: document.querySelectorAll('#teamBoard .team-card').length,
                remain: document.getElementById('remainCount').textContent,
                inv: [...document.querySelectorAll('#inviteBox .link-inp')].map(i => i.value) })""")
            ok(lst["mode"] == "api" and lst["role"] == "host", "방 만들기 → 봇 API 모드(진행자)")
            ok("demo=1" not in lst["url"] and "host=" in lst["url"], "API 방 링크: demo=1 없음 · host 토큰 포함")
            ok(lst["chip"] == "실시간 연결" and lst["bannerHidden"], "모드 칩 '실시간 연결' · 로컬 데모 배너 숨김")
            ok(lst["teams"] == 3 and lst["remain"] == "10", "API 스냅샷 반영: 팀 3 · 남은 매물 10")
            cap_api = {u.split("team=")[1].split("&")[0]: u for u in lst["inv"] if "team=" in u and "cap=" in u}
            ok(set(cap_api.keys()) == {"0", "1", "2"} and "CAPTOK0_" in cap_api["0"], "팀장 링크: captains[].id · captainToken")

            # 진행자: 되돌릴 게 없을 때 서버 409 nothing_to_undo → 문구 매핑
            lpg.click("#undoBtn"); lpg.wait_for_timeout(500)
            ok("되돌릴 내용이 없어요" in lpg.evaluate("() => document.getElementById('toast').textContent"), "API: nothing_to_undo → 오류 문구 매핑")

            lcap0 = ctx2.new_page(); lwire(lcap0)
            lcap0.goto(cap_api["0"], wait_until="domcontentloaded"); lcap0.wait_for_timeout(600)
            lcap1 = ctx2.new_page(); lwire(lcap1)
            lcap1.goto(cap_api["1"], wait_until="domcontentloaded"); lcap1.wait_for_timeout(600)
            ok(lcap0.evaluate("() => document.getElementById('app').dataset.role") == "captain", "API 팀장 링크 → 팀장 화면")
            ok(lcap0.evaluate("() => document.querySelectorAll('#teamBoard .team-card.mine').length") == 1, "API 팀장: 내 팀 카드 강조")

            # 진행자: 시작 (start {hostToken, playerId})
            lpg.click("#startBtn")
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.status === 'live' && s.current && s.current.name === '선수1'; }", timeout=5000)
            lcap0.wait_for_timeout(1300)
            ok(lcap0.evaluate("() => document.getElementById('curName').textContent") == "선수1", "API: 진행자 시작 → 팀장 화면에 선수1(폴링)")
            lspot = lpg.evaluate("""() => ({champ: (document.querySelector('#stage .spot-champ') || {}).textContent || '',
                quote: (document.querySelector('#stage .spot-quote') || {}).textContent || ''})""")
            ok("아리" in lspot["champ"] and "미드 주도권" in lspot["quote"], "API: 스냅샷에 없는 모스트 챔프·한마디를 생성 브라우저 메타로 보충")
            ok(lcap0.evaluate("() => document.getElementById('bidBtn').disabled") is False, "API: 경매 시작 후 팀장 입찰 버튼 활성")

            # 팀장0: +10 입찰 (bid {captainToken, amount})
            lcap0.click('.btn.quick[data-delta="10"]')
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.highestBid === 10 && s.highestTeamId === '0'; }", timeout=5000)
            ok(lpg.evaluate("() => document.getElementById('hiTeam').textContent") == "팀A", "API: 팀장0 10P → 진행자 화면 팀A 10P")
            ok("팀A 10P 입찰" in lpg.evaluate("() => AUCTION.state().history[AUCTION.state().history.length - 1].text"), "API: history 최신순 → 시간순 복원 · 입찰 로그")
            ok(lpg.evaluate("() => document.getElementById('hiBid').textContent") == "10P", "API: 최고 입찰 10P 표시")

            # 팀장1: 최소 호가 미만은 클라이언트가 먼저 막고, 서버 too_low 응답도 같은 문구로 매핑한다
            lcap1.wait_for_timeout(1300)
            lcap1.fill("#bidInput", "12"); lcap1.click("#bidBtn"); lcap1.wait_for_timeout(300)
            ok("최소 호가 15P" in lcap1.evaluate("() => document.getElementById('bidMsg').textContent"), "API: 최소 호가 미만 거부 (12 < 15P)")
            lcap1.evaluate("() => { APP.bidMsg = ''; apiAction('/auction/room/' + APP.roomId + '/bid', {captainToken: APP.capToken, amount: 12}); }")
            lcap1.wait_for_timeout(500)
            ok("최소 호가 15P" in lcap1.evaluate("() => document.getElementById('bidMsg').textContent"), "API: 서버 too_low(minBid 15) → 문구 매핑")
            lcap1.evaluate("() => { APP.bidMsg = ''; apiAction('/auction/room/' + APP.roomId + '/bid', {captainToken: APP.capToken, amount: 5000}); }")
            lcap1.wait_for_timeout(500)
            ok("잔여 예산 1,500P" in lcap1.evaluate("() => document.getElementById('bidMsg').textContent"), "API: 서버 over_budget(budget 1,500) → 문구 매핑")
            lcap1.fill("#bidInput", "105"); lcap1.click("#bidBtn")
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.highestBid === 105 && s.highestTeamId === '1'; }", timeout=5000)
            ok(lpg.evaluate("() => document.getElementById('hiTeam').textContent") == "팀B", "API: 팀장1 105P 입찰 → 팀B")
            lcap1.wait_for_timeout(400)
            lcap1.evaluate("() => doBid(300)"); lcap1.wait_for_timeout(500)
            ok("이미 최고 입찰자" in lcap1.evaluate("() => document.getElementById('bidMsg').textContent"), "API: same_bidder 문구")

            # 진행자: 마감 → 낙찰
            lpg.click("#closeBtn")
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.current === null && s.teams[1].players.length === 1; }", timeout=5000)
            ok(lpg.evaluate("() => AUCTION.state().teams[1].players[0].price") == 105, "API: 낙찰 → 팀B 선수1 105P")
            ok(lpg.evaluate("() => document.querySelector('#teamBoard .team-card[data-team=\"1\"] .tc-rem').textContent") == "1,395P", "API: 팀B 잔여 1,500 → 1,395P")
            # 되돌리기 → 매물 복원
            lpg.click("#undoBtn")
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.current && s.current.name === '선수1' && s.teams[1].players.length === 0; }", timeout=5000)
            ok(True, "API: undo → 선수1 매물 복원 · 로스터 원복")
            # 일시정지 → 재개 (pause {hostToken, paused})
            lpg.click("#pauseBtn")
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.status === 'paused'; }", timeout=5000)
            cdA = lpg.evaluate("() => document.getElementById('cdSec').textContent")
            lpg.wait_for_timeout(900)
            ok(cdA == lpg.evaluate("() => document.getElementById('cdSec').textContent"), "API: 일시정지 중 카운트다운 정지 (%s)" % cdA)
            lpg.click("#pauseBtn")
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.status === 'live'; }", timeout=5000)
            ok(True, "API: 재개 → live")
            # 종료 → 결과 · export
            lpg.click("#finishBtn")
            lpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.status === 'finished'; }", timeout=5000)
            lpg.wait_for_timeout(300)
            ok(lpg.evaluate("() => !!document.getElementById('resultPanel')"), "API: finish(회차 응답) → 스냅샷 재조회 후 결과 화면")
            ok("선수1" in lpg.evaluate("() => document.getElementById('resultText').textContent"), "API: 결과 텍스트에 낙찰 선수")
            ok(len(emoji_hits(lpg)) == 0, "API: 결과 화면 UI 이모지 0")
            with lpg.expect_download(timeout=5000) as dl2:
                lpg.click("#exportBtn")
            exp2 = json.loads(open(dl2.value.path(), encoding="utf-8").read())
            ok(exp2.get("schemaVersion") == 1 and len(exp2.get("auctions", [])) == 1 and exp2["auctions"][0]["id"] == lst["code"], "API: export 엔드포인트 JSON 다운로드 (data/auctions.json 아카이브 호환)")
            ok(exp2["auctions"][0]["teams"][1]["players"][0]["price"] == 105, "API: export 회차에 팀B 105P 낙찰 포함")
            # 없는 방 → 안내 화면
            lpg2 = ctx2.new_page()
            lpg2.goto(base + "/auction.html?room=NOPE0000", wait_until="domcontentloaded"); lpg2.wait_for_timeout(1000)
            ok(lpg2.evaluate("() => document.getElementById('app').dataset.role") == "notfound" and "방을 찾을 수 없어요" in lpg2.evaluate("() => document.getElementById('app').textContent"), "API: 없는 방(404 no_room) → 안내 화면")
            lpg2.close()
            ok(len(lerrs) == 0, "API 계약 모드 콘솔 오류 0 %s" % lerrs[:3])
            lcap0.close(); lcap1.close(); lpg.close(); ctx2.close()

            # ── T 12팀 방송급 경매장 데모 시나리오 ───────────────────
            print("[T] 12팀 데모 시나리오 (방송급 보드)")
            ctx3 = b.new_context(viewport={"width": 1600, "height": 900})
            fake_unready_api(ctx3)
            terrs = []

            def twire(pg):
                pg.on("pageerror", lambda e: terrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: terrs.append("console: " + m.text) if m.type == "error" else None)

            tpg = ctx3.new_page(); twire(tpg)
            tpg.goto(url, wait_until="domcontentloaded"); tpg.wait_for_timeout(250)
            tpg.click("#sample12Btn"); tpg.wait_for_timeout(150)
            tfill = tpg.evaluate("""() => ({teams: document.getElementById('teamList').value.split('\\n').length,
                players: document.getElementById('playerList').value.split('\\n').length})""")
            ok(tfill["teams"] == 12 and tfill["players"] == 30, "12팀 데모 채우기: 팀 12 · 선수 30")
            tpg.fill("#roomName", "제12회 멸망전 12팀 테스트")
            tpg.fill("#timerSec", "60")
            tpg.click("#createBtn")
            tpg.wait_for_url("**room=**", timeout=12000); tpg.wait_for_timeout(600)
            t12 = tpg.evaluate("""() => ({
                role: document.getElementById('app').dataset.role, mode: AUCTION.app().mode,
                cards: document.querySelectorAll('#teamBoard .team-card').length,
                code: document.getElementById('roomCode').textContent,
                title: document.getElementById('hdTitle').textContent,
                status: document.getElementById('statusChip').textContent,
                roleTag: document.getElementById('roleTag').textContent,
                remain: document.getElementById('remainCount').textContent,
                passed: document.getElementById('passCount').textContent,
                cols: getComputedStyle(document.querySelector('#teamBoard')).gridTemplateColumns.split(' ').length,
                sh: document.documentElement.scrollHeight, ih: innerHeight,
                gsh: document.getElementById('teamBoard').scrollHeight, gch: document.getElementById('teamBoard').clientHeight,
            })""")
            ok(t12["role"] == "host" and t12["mode"] == "local" and t12["cards"] == 12, "12팀 방 생성 → 팀 카드 12장")
            ok(t12["title"] == "제12회 멸망전 12팀 테스트" and t12["status"] == "대기" and t12["roleTag"] == "진행자", "슬림 헤더: 대회명 · 상태 · 역할")
            ok(t12["remain"] == "30" and t12["passed"] == "0", "참가자 30 · 유찰 0")
            ok(t12["cols"] >= 4, "1600 데스크톱 팀 그리드 %d열" % t12["cols"])
            ok(t12["sh"] <= t12["ih"] + 2 and t12["gsh"] <= t12["gch"] + 2, "1600×900 한 화면에 12팀 전부 (스크롤 0)")
            room12 = t12["code"]
            # 가성비 분석 빈 상태 안내 → 팀 현황으로 복귀
            tpg.click('[data-tab="value"]'); tpg.wait_for_timeout(150)
            ok("낙찰 완료 선수가 아직 없어요" in tpg.evaluate("() => document.querySelector('#board .tab-empty').textContent"), "가성비 분석: 낙찰 전 안내")
            tpg.click('[data-tab="teams"]'); tpg.wait_for_timeout(150)
            toks = tpg.evaluate("(rid) => (JSON.parse(localStorage.getItem('sgg_auction_room_v1_' + rid)) || {}).captainTokens || {}", room12)
            t2url = base + "/auction.html?room=" + room12 + "&demo=1&team=t2&cap=" + toks["t2"]
            t3url = base + "/auction.html?room=" + room12 + "&demo=1&team=t3&cap=" + toks["t3"]
            tc2 = ctx3.new_page(); twire(tc2); tc2.goto(t2url, wait_until="domcontentloaded"); tc2.wait_for_timeout(400)
            tc3 = ctx3.new_page(); twire(tc3); tc3.goto(t3url, wait_until="domcontentloaded"); tc3.wait_for_timeout(400)
            ok(tc2.evaluate("() => document.getElementById('app').dataset.role") == "captain", "12팀 팀장 링크 → 팀장 화면")

            def round_start(name):
                tpg.click("#startBtn")
                wait_state(tpg, "s.status === 'live' && s.current && s.current.name === '%s'" % name)

            # R1 한강검객(탑·마스터) — 스포트라이트 → 입찰 3회 → 160P 낙찰
            round_start("한강검객")
            wait_state(tc2, "s.status === 'live' && s.current && s.current.name === '한강검객'")
            spot = tpg.evaluate("""() => ({
                pos: document.querySelector('#stage .spot-tags .pos').textContent,
                champ: (document.querySelector('#stage .spot-champ') || {}).textContent || '',
                img: !!document.querySelector('#stage .spot-champ img'),
                quote: (document.querySelector('#stage .spot-quote') || {}).textContent || '',
                name: document.getElementById('curName').textContent,
            })""")
            ok(spot["name"] == "한강검객" and spot["pos"] == "주 탑" and "아트록스" in spot["champ"] and spot["img"] and "탑은 내가 접수한다" in spot["quote"],
               "스포트라이트: 선수·주 포지션·모스트 1 챔프 초상화·자신있는 챔피언·한마디")
            tc2.click('.btn.quick[data-delta="10"]')
            wait_state(tpg, "s.highestBid === 10 && s.highestTeamId === 't2'")
            wait_state(tc3, "s.highestBid === 10")
            tc3.click('.btn.quick[data-delta="50"]')
            wait_state(tpg, "s.highestBid === 60 && s.highestTeamId === 't3'")
            wait_state(tc2, "s.highestBid === 60")
            tc2.click('.btn.quick[data-delta="100"]')
            wait_state(tpg, "s.highestBid === 160 && s.highestTeamId === 't2'")
            tpg.wait_for_timeout(200)
            r1 = tpg.evaluate("""() => ({
                hiBid: document.getElementById('hiBid').textContent,
                hiTeam: document.getElementById('hiTeam').textContent,
                hiCards: [...document.querySelectorAll('#teamBoard .team-card.hi')].map(c => c.getAttribute('data-team')),
                rows: [...document.querySelectorAll('#bidList .bid-row')].map(r => r.textContent.replace(/\\s+/g, ' ').trim()),
                top: (document.querySelector('#bidList .bid-row.top') || {}).textContent || '',
                feed: [...document.querySelectorAll('#logList .log-i.bid .log-t')].map(e => e.textContent).slice(0, 3),
                minNext: document.getElementById('minNext').textContent,
            })""")
            ok(r1["hiBid"] == "160P" and r1["hiTeam"] == "새벽감자", "최고 입찰가 160P · 새벽감자")
            ok(r1["hiCards"] == ["t2"], "최고 입찰 팀 카드 하나에만 오렌지 하이라이트 (t2)")
            ok(len(r1["rows"]) == 3 and "160P" in r1["rows"][0] and "새벽감자" in r1["rows"][0] and "160P" in r1["top"], "입찰 내역 3건 최신순 · 최고 행 하이라이트")
            ok(any("160P" in f and "새벽감자" in f for f in r1["feed"]), "실시간 피드에 입찰 이벤트")
            ok(r1["minNext"] == "165P", "다음 최소 호가 165P")
            tpg.click("#closeBtn")
            wait_state(tpg, "s.current === null && s.teams[1].players.length === 1")
            tpg.wait_for_timeout(150)
            d1 = tpg.evaluate("""() => ({
                rem: document.querySelector('#teamBoard .team-card[data-team=\"t2\"] .tc-rem').textContent,
                filled: document.querySelectorAll('#teamBoard .team-card[data-team=\"t2\"] .tc-slot:not(.empty)').length,
                foot: document.querySelector('#teamBoard .team-card[data-team=\"t2\"] .tc-foot').textContent.replace(/\\s+/g, ' ').trim(),
                remainCount: document.getElementById('remainCount').textContent,
            })""")
            ok(d1["rem"] == "1,340P" and d1["filled"] == 1 and "1/4" in d1["foot"], "낙찰 → 새벽감자 잔여 1,340P · 1/4 팀원 슬롯")
            ok(d1["remainCount"] == "29", "참가자 리스트 29명")

            # R2 정글왕자(정글·다이아) — 110P 낙찰 (t3)
            round_start("정글왕자")
            wait_state(tc2, "s.current && s.current.name === '정글왕자'")
            tc2.click('.btn.quick[data-delta="100"]')
            wait_state(tpg, "s.highestBid === 100 && s.highestTeamId === 't2'")
            wait_state(tc3, "s.highestBid === 100")
            tc3.click('.btn.quick[data-delta="10"]')
            wait_state(tpg, "s.highestBid === 110 && s.highestTeamId === 't3'")
            tpg.click("#closeBtn")
            wait_state(tpg, "s.current === null && s.teams[2].players.length === 1")

            # R3 미드여왕(미드·그랜드마스터) — 100P 낙찰 (t2)
            round_start("미드여왕")
            wait_state(tc2, "s.current && s.current.name === '미드여왕'")
            tc2.click('.btn.quick[data-delta="100"]')
            wait_state(tpg, "s.highestBid === 100 && s.highestTeamId === 't2'")
            tpg.click("#closeBtn")
            wait_state(tpg, "s.current === null && s.teams[1].players.length === 2")

            # R4 번개궁수(원딜·다이아) — 160P 낙찰 (t3)
            round_start("번개궁수")
            wait_state(tc3, "s.current && s.current.name === '번개궁수'")
            tc3.click('.btn.quick[data-delta="50"]')
            wait_state(tpg, "s.highestBid === 50 && s.highestTeamId === 't3'")
            wait_state(tc2, "s.highestBid === 50")
            tc2.click('.btn.quick[data-delta="10"]')
            wait_state(tpg, "s.highestBid === 60 && s.highestTeamId === 't2'")
            wait_state(tc3, "s.highestBid === 60")
            tc3.click('.btn.quick[data-delta="100"]')
            wait_state(tpg, "s.highestBid === 160 && s.highestTeamId === 't3'")
            tpg.click("#closeBtn")
            wait_state(tpg, "s.current === null && s.teams[2].players.length === 2")
            ok(tpg.evaluate("() => document.querySelector('#teamBoard .team-card[data-team=\"t3\"] .tc-rem').textContent") == "1,230P", "번개호랑이 잔여 1,500 → 1,230P")

            # R5 철벽수호자 — 입찰 없이 마감 → 유찰
            round_start("철벽수호자")
            tpg.click("#closeBtn")
            wait_state(tpg, "s.current === null && s.passed.length === 1")
            tpg.wait_for_timeout(150)

            # 1280×800 한 화면에 12팀 (스크롤 0) · 3열
            tpg.set_viewport_size({"width": 1280, "height": 800}); tpg.wait_for_timeout(350)
            fit12 = tpg.evaluate("""() => ({
                sh: document.documentElement.scrollHeight, ih: innerHeight,
                gsh: document.getElementById('teamBoard').scrollHeight, gch: document.getElementById('teamBoard').clientHeight,
                live: getComputedStyle(document.querySelector('.live-grid')).gridTemplateColumns.split(' ').length,
                cols: getComputedStyle(document.getElementById('teamBoard')).gridTemplateColumns.split(' ').length,
                sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
            })""")
            ok(fit12["sh"] <= fit12["ih"] + 2 and fit12["gsh"] <= fit12["gch"] + 2, "1280×800 한 화면에 12팀 전부 (스크롤 0)")
            ok(fit12["live"] == 3 and fit12["cols"] == 4, "1280 3열 보드 · 팀 그리드 4열")
            ok(fit12["sw"] <= fit12["cw"], "1280 가로 넘침 0")
            tpg.set_viewport_size({"width": 1600, "height": 900}); tpg.wait_for_timeout(250)
            # 중계 토글(기본 ON)이 켜진 상태에서 1600×900 한 화면·헤더 46px 유지
            if not tpg.evaluate("() => AUCTION_CAST.state().on"):
                tpg.click("#castToggle"); tpg.wait_for_timeout(150)
            tcast = tpg.evaluate("""() => ({on: AUCTION_CAST.state().on, hd: Math.round(document.querySelector('header.site-hd').getBoundingClientRect().height),
                sh: document.documentElement.scrollHeight, ih: innerHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
            ok(tcast["on"] and tcast["hd"] <= 50 and tcast["sh"] <= tcast["ih"] + 2 and tcast["sw"] <= tcast["cw"],
               "중계 토글 ON 1600×900 한 화면 유지 (헤더 %dpx)" % tcast["hd"])

            # 참가자 리스트 탭
            tpg.click('[data-tab="players"]'); tpg.wait_for_timeout(200)
            pl = tpg.evaluate("""() => ({rows: document.querySelectorAll('#playerListBox .prow').length,
                remain: document.getElementById('remainCount').textContent,
                first: (document.querySelector('#playerListBox .prow') || {}).textContent || ''})""")
            ok(pl["rows"] == 25 and pl["remain"] == "25" and "붉은도끼" in pl["first"], "참가자 리스트 탭: 25명 · 다음 순서 붉은도끼")
            # 유찰 인원 탭
            tpg.click('[data-tab="passed"]'); tpg.wait_for_timeout(200)
            ps = tpg.evaluate("""() => ({rows: document.querySelectorAll('#passedListBox .prow').length,
                pass: document.getElementById('passCount').textContent,
                txt: document.getElementById('passedListBox').textContent,
                reauction: !!document.querySelector('#passedListBox .mini-btn')})""")
            ok(ps["rows"] == 1 and ps["pass"] == "1" and "철벽수호자" in ps["txt"] and ps["reauction"], "유찰 인원 탭: 1명 · 재경매 버튼")
            # 가성비 분석 탭
            tpg.click('[data-tab="value"]'); tpg.wait_for_timeout(200)
            va = tpg.evaluate("""() => ({
                rows: [...document.querySelectorAll('#valuePane .val-row')].map(r => r.textContent.replace(/\\s+/g, ' ').trim()),
                good: document.querySelectorAll('#valuePane .val-eff.good').length,
                bad: document.querySelectorAll('#valuePane .val-eff.bad').length,
                bars: document.querySelectorAll('#valuePane .posbar').length,
                txt: document.getElementById('valuePane').textContent,
            })""")
            ok(len(va["rows"]) == 4, "가성비 분석: 낙찰 4명 행")
            ok(va["good"] == 1 and va["bad"] == 1 and "+23%" in va["txt"] and "-16%" in va["txt"], "가성비 분석: 티어·포지션 평균 대비 효율 (+23% / -16%)")
            ok(va["bars"] == 4 and "정글" in va["txt"] and "135P" in va["txt"], "가성비 분석: 포지션 평균 4개 (정글 평균 135P)")
            ok(any("정글왕자" in r and "+23%" in r for r in va["rows"]), "가성비 1위 정글왕자 +23%")
            ok(len(emoji_hits(tpg)) == 0, "12팀 보드 UI 이모지 0")
            # 390 모바일 (가성비 탭 · 팀 현황 탭)
            tpg.set_viewport_size({"width": 390, "height": 844}); tpg.wait_for_timeout(300)
            ok(no_overflow(tpg), "390 12팀 가성비 탭 가로 넘침 0")
            tpg.click('[data-tab="teams"]'); tpg.wait_for_timeout(250)
            ok(no_overflow(tpg), "390 12팀 팀 현황 가로 넘침 0")
            tpg.set_viewport_size({"width": 1600, "height": 900}); tpg.wait_for_timeout(250)

            # 종료 → 12팀 결과
            tpg.click("#finishBtn")
            wait_state(tpg, "s.status === 'finished'")
            tpg.wait_for_timeout(250)
            res12 = tpg.evaluate("""() => ({teams: document.querySelectorAll('#resultPanel .res-team').length,
                txt: document.getElementById('resultText').textContent,
                status: document.getElementById('statusChip').textContent})""")
            ok(res12["teams"] == 12 and res12["status"] == "종료", "12팀 종료 결과 화면 · 팀 12개")
            ok("새벽감자 (팀장 감자) - 260P" in res12["txt"] and "번개호랑이 (팀장 호랑) - 270P" in res12["txt"] and "유찰 1명" in res12["txt"], "결과 텍스트: 팀별 사용액 · 유찰")
            ok(EMO_RE.search(res12["txt"]) is None and len(emoji_hits(tpg)) == 0, "12팀 결과 이모지 0")
            ok(len(terrs) == 0, "12팀 시나리오 콘솔 오류 0 %s" % terrs[:3])
            tc2.close(); tc3.close(); tpg.close(); ctx3.close()

            # ── V 경매 중계(해설 음성 30개) ──────────────────────────
            print("[V] 경매 중계 해설 음성 (토글 · 큐 · 자동 해설)")
            ctx4 = b.new_context(viewport={"width": 1280, "height": 800})
            fake_unready_api(ctx4)
            verrs, vreqs, vbad = [], [], []

            def vwire(pg):
                pg.on("pageerror", lambda e: verrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: verrs.append("console: " + m.text) if m.type == "error" else None)
                pg.on("response", lambda r: vreqs.append((r.status, r.url.rsplit("/", 1)[-1])) if "/assets/auction/voice/" in r.url else None)
                pg.on("response", lambda r: vbad.append((r.status, r.url)) if r.status >= 400 else None)

            vpg = ctx4.new_page(); vwire(vpg)
            vpg.goto(url, wait_until="domcontentloaded"); vpg.wait_for_timeout(250)
            tgl0 = vpg.evaluate("""() => { const b = document.getElementById('castToggle');
                return { pressed: b.getAttribute('aria-pressed'), on: b.classList.contains('on'), label: b.textContent.trim(),
                  svg: !!b.querySelector('svg'), hd: Math.round(document.querySelector('header.site-hd').getBoundingClientRect().height),
                  ls: localStorage.getItem('sqgg_auc_cast'), sfx: window.AUCTION_CUSTOM_SFX, cast: !!window.AUCTION_CAST && AUCTION_CAST.state().on }; }""")
            ok(tgl0["pressed"] == "true" and tgl0["on"] is True and tgl0["cast"] is True, "중계 토글 기본 ON (저장값 없음)")
            ok(tgl0["label"] == "중계" and tgl0["svg"] and tgl0["hd"] <= 50, "헤더 '중계' 토글 · 인라인 SVG 마이크 · 헤더 %dpx" % tgl0["hd"])
            ok(tgl0["ls"] is None, "localStorage sqgg_auc_cast 초기에는 비어 있음 (기본 ON 은 코드)")
            ok(isinstance(tgl0["sfx"], dict) and tgl0["sfx"] == {"bid": "assets/auction/sfx/bid.mp3", "sold": "assets/auction/sfx/sold.mp3", "pass": "assets/auction/sfx/pass.mp3"},
               "효과음 슬롯 AUCTION_CUSTOM_SFX = 오리지널 bid/sold/pass mp3 3종 연결")
            ok(len(emoji_hits(vpg)) == 0, "중계 토글 포함 첫 화면 이모지 0")
            ok(not vbad, "첫 화면 4xx/5xx 요청 0")
            # 클릭 → OFF + 명시적 저장
            vpg.click("#castToggle"); vpg.wait_for_timeout(120)
            tgl1 = vpg.evaluate("() => ({ pressed: castToggle.getAttribute('aria-pressed'), on: castToggle.classList.contains('on'), ls: localStorage.getItem('sqgg_auc_cast'), cast: AUCTION_CAST.state().on })")
            ok(tgl1["pressed"] == "false" and tgl1["on"] is False and tgl1["ls"] == "0" and tgl1["cast"] is False, "중계 클릭 → OFF · aria-pressed=false · localStorage=0")
            # 새로고침 후에도 명시적 OFF 유지
            vpg.reload(wait_until="domcontentloaded"); vpg.wait_for_timeout(250)
            ok(vpg.evaluate("() => !castToggle.classList.contains('on') && !AUCTION_CAST.state().on && localStorage.getItem('sqgg_auc_cast') === '0'"), "새로고침 후에도 명시적 OFF 유지 (localStorage=0)")
            # 다시 클릭 → ON · 저장 → 새로고침 유지
            vpg.click("#castToggle"); vpg.wait_for_timeout(120)
            ok(vpg.evaluate("() => castToggle.classList.contains('on') && AUCTION_CAST.state().on && localStorage.getItem('sqgg_auc_cast') === '1'"), "중계 다시 클릭 → ON · localStorage=1")
            vpg.reload(wait_until="domcontentloaded"); vpg.wait_for_timeout(250)
            ok(vpg.evaluate("() => castToggle.classList.contains('on') && AUCTION_CAST.state().on && localStorage.getItem('sqgg_auc_cast') === '1'"), "새로고침 후에도 중계 ON 유지")

            # 방 만들기: 4명(파도 · 노을 · 선수4 · 선수3) · timer 12초 · 연장 0
            vpg.fill("#roomName", "중계 해설 테스트")
            vpg.fill("#budget", "1500")
            vpg.select_option("#bidStep", "5")
            vpg.fill("#timerSec", "12")
            vpg.fill("#extendSec", "0")
            vpg.fill("#teamList", "팀A,팀장A\n팀B,팀장B\n팀C,팀장C")
            vpg.fill("#playerList", "파도,탑,마스터\n노을,미드,다이아몬드\n선수4,원딜,에메랄드\n선수3,정글,플래티넘")
            vpg.click("#createBtn")
            vpg.wait_for_url("**room=**", timeout=12000); vpg.wait_for_timeout(600)
            vroom = vpg.evaluate("() => AUCTION.state().roomId")
            vtoks = vpg.evaluate("(rid) => (JSON.parse(localStorage.getItem('sgg_auction_room_v1_' + rid)) || {}).captainTokens || {}", vroom)
            vc1 = ctx4.new_page(); vwire(vc1)
            vc1.goto(base + "/auction.html?room=" + vroom + "&demo=1&team=t1&cap=" + vtoks["t1"], wait_until="domcontentloaded"); vc1.wait_for_timeout(350)
            vc2 = ctx4.new_page(); vwire(vc2)
            vc2.goto(base + "/auction.html?room=" + vroom + "&demo=1&team=t2&cap=" + vtoks["t2"], wait_until="domcontentloaded"); vc2.wait_for_timeout(350)
            ok(vpg.evaluate("() => AUCTION_CAST.state().log.length") == 0, "방 입장 직후 과거 기록은 다시 읊지 않음")

            BID_POOL_IDS = ("auc_ari_bid_01", "auc_gyeoul_bid_01", "auc_hee_bid_01", "auc_ari_bid_02", "auc_gyeoul_bid_02", "auc_hee_bid_02", "auc_ari_bid_03")

            def vlog():
                return vpg.evaluate("() => AUCTION_CAST.state().log")

            def vwait(js, timeout=6000):
                vpg.wait_for_function("() => { const s = window.AUCTION_CAST && AUCTION_CAST.state(); return !!(s && (" + js + ")); }", timeout=timeout)

            def vwait_bid(bid, team):
                wait_state(vpg, "s.highestBid === %d && s.highestTeamId === '%s'" % (bid, team), timeout=6000)

            # R1 파도 — 오프닝 → 100(포인트) → 105(멘트) → 200(포인트) → 205(멘트) → 300(포인트) → 500(파도 시그니처)
            #            → 505(멘트) → 1000(포인트) → 1000P 낙찰(과열 hee_over)
            vpg.click("#startBtn")
            vwait("s.log.some(e => e.kind === 'open' && e.id === 'auc_ari_open_01')")
            r1_open = vpg.evaluate("() => ({cur: AUCTION_CAST.state().current, kind: AUCTION_CAST.state().currentKind})")
            ok(r1_open["cur"] == "auc_ari_open_01" and r1_open["kind"] == "open", "새 매물 시작 → 오프닝 auc_ari_open_01 즉시 재생")
            vc1.fill("#bidInput", "100"); vc1.click("#bidBtn"); vwait_bid(100, "t1")
            vwait("s.current === 'auc_ari_pt_100'")
            r1_p1 = vpg.evaluate("() => ({ st: AUCTION_CAST.state(), open: AUCTION_CAST.state().log.find(e => e.id === 'auc_ari_open_01') })")
            ok(r1_p1["st"]["current"] == "auc_ari_pt_100" and r1_p1["st"]["currentKind"] == "pt", "100P 정확 입찰 → auc_ari_pt_100 호명 (오프닝을 부드럽게 끊고 전환)")
            ok(r1_p1["open"] and r1_p1["open"]["end"] == "preempt", "새 포인트 호명이 이전 오프닝 멘트를 preempt 로 정리")
            vc2.fill("#bidInput", "105"); vc2.click("#bidBtn"); vwait_bid(105, "t2")
            vwait("s.log.filter(e => e.kind === 'bid').length === 1")
            ok(vlog()[-1]["id"] == "auc_ari_bid_01" and vlog()[-1]["kind"] == "bid", "105P(비포인트) → 입찰 멘트 순환 1번 auc_ari_bid_01")
            vc1.fill("#bidInput", "200"); vc1.click("#bidBtn"); vwait_bid(200, "t1")
            vwait("s.log.some(e => e.id === 'auc_ari_pt_200')")
            ok(True, "200P 정확 입찰 → auc_ari_pt_200 호명")
            vc2.fill("#bidInput", "205"); vc2.click("#bidBtn"); vwait_bid(205, "t2")
            vwait("s.log.filter(e => e.kind === 'bid').length === 2")
            ok(vlog()[-1]["id"] == "auc_gyeoul_bid_01", "205P → 입찰 멘트 순환 2번 auc_gyeoul_bid_01")
            vc1.fill("#bidInput", "300"); vc1.click("#bidBtn"); vwait_bid(300, "t1")
            vwait("s.log.some(e => e.id === 'auc_ari_pt_300')")
            ok(True, "300P 정확 입찰 → auc_ari_pt_300 호명")
            vc2.fill("#bidInput", "500"); vc2.click("#bidBtn"); vwait_bid(500, "t2")
            vwait("s.log.some(e => e.id === 'auc_sig_ari_pado_500')")
            ok(vlog()[-1]["id"] == "auc_sig_ari_pado_500" and vlog()[-1]["kind"] == "sig", "'파도' 500P → auc_ari_pt_500 대신 시그니처 auc_sig_ari_pado_500 우선")
            vc1.fill("#bidInput", "505"); vc1.click("#bidBtn"); vwait_bid(505, "t1")
            vwait("s.log.filter(e => e.kind === 'bid').length === 3")
            ok(vlog()[-1]["id"] == "auc_hee_bid_01" and vlog()[-1]["id"] not in (vlog()[0]["id"],), "505P → 입찰 멘트 순환 3번 auc_hee_bid_01")
            vc2.fill("#bidInput", "1000"); vc2.click("#bidBtn"); vwait_bid(1000, "t2")
            vwait("s.log.some(e => e.id === 'auc_ari_pt_1000')")
            ok(True, "1000P 정확 입찰 → auc_ari_pt_1000 호명")
            bid_ids = [e["id"] for e in vlog() if e["kind"] == "bid"]
            ok(bid_ids == ["auc_ari_bid_01", "auc_gyeoul_bid_01", "auc_hee_bid_01"] and all(i in BID_POOL_IDS for i in bid_ids), "입찰 멘트 3연속 중복 없이 순환 (%s)" % ", ".join(bid_ids))
            # 대기열은 짧게 유지(연속 입찰 겹침 방지) — 현재는 하나, 대기 최대 1건
            q1 = vpg.evaluate("() => ({cur: AUCTION_CAST.state().current, pending: AUCTION_CAST.state().pending.length})")
            ok(q1["cur"] is not None and q1["pending"] <= 1, "재생 중 멘트 1건 · 대기열 최대 1건 (겹침 0)")
            vpg.click("#closeBtn")
            wait_state(vpg, "s.current === null && s.teams[1].players.length === 1")
            vwait("s.log.some(e => e.id === 'auc_hee_over_01')")
            sold1 = [e for e in vlog() if e["kind"] == "sold"]
            ok(len(sold1) == 1 and sold1[-1]["id"] == "auc_hee_over_01", "1000P/1500P(67%) 낙찰 → 고가 멘트 auc_hee_over_01")

            # R2 노을 — 가명 '노을' 오프닝 시그니처 → 100P 낙찰(6.7% 꿀매물 hee_steal)
            vpg.click("#startBtn")
            vwait("s.log.some(e => e.id === 'auc_sig_hee_noeul_val')")
            ok(vlog()[-1]["id"] == "auc_sig_hee_noeul_val" and vlog()[-1]["kind"] == "sig", "'노을' 매물 시작 → auc_sig_hee_noeul_val 오프닝 시그니처")
            vc1.fill("#bidInput", "100"); vc1.click("#bidBtn"); vwait_bid(100, "t1")
            vwait("s.log.filter(e => e.id === 'auc_ari_pt_100').length === 2")
            vpg.click("#closeBtn")
            wait_state(vpg, "s.current === null && s.teams[0].players.length === 1")
            vwait("s.log.filter(e => e.kind === 'sold').length === 2")
            sold2 = [e for e in vlog() if e["kind"] == "sold"]
            ok(sold2[-1]["id"] == "auc_hee_steal_01", "100P/1500P(6.7%) 낙찰 → 꿀매물 멘트 auc_hee_steal_01")

            # R3 선수4 — 오프닝 순환(희) → 500P 호명(가명 아님 → pt_500) → 500P 낙찰(기본 sold 순환)
            vpg.click("#startBtn")
            vwait("s.log.some(e => e.id === 'auc_hee_open_01')")
            ok(vlog()[-1]["id"] == "auc_hee_open_01", "오프닝 순환 2번 auc_hee_open_01 (희 하이텐션)")
            vc1.fill("#bidInput", "500"); vc1.click("#bidBtn"); vwait_bid(500, "t1")
            vwait("s.log.some(e => e.id === 'auc_ari_pt_500')")
            ok(vlog()[-1]["id"] == "auc_ari_pt_500", "일반 선수 500P → auc_ari_pt_500 호명")
            vpg.click("#closeBtn")
            wait_state(vpg, "s.current === null && s.teams[0].players.length === 2")
            vwait("s.log.filter(e => e.kind === 'sold').length === 3")
            sold3 = [e for e in vlog() if e["kind"] == "sold"]
            ok(sold3[-1]["id"] == "auc_ari_sold_01", "500P/1500P(33%) 낙찰 → 기본 낙찰 멘트 auc_ari_sold_01")

            # R4 선수3 — 오프닝 순환(아리 02) → 카운트다운(5초 이하 1회) → 반복 렌더 중복 0 → 유찰 pass
            vpg.click("#startBtn")
            vwait("s.log.some(e => e.id === 'auc_ari_open_02')")
            ok(vlog()[-1]["id"] == "auc_ari_open_02", "오프닝 순환 3번 auc_ari_open_02")
            cd_before = vpg.evaluate("() => AUCTION_CAST.state().log.filter(e => e.kind === 'cd').length")
            ok(cd_before == 0, "시작 직후(12초) 카운트다운 멘트는 아직 없음")
            vwait("s.log.some(e => e.kind === 'cd')", timeout=11000)
            cd1 = [e for e in vlog() if e["kind"] == "cd"]
            ok(len(cd1) == 1 and cd1[0]["id"] == "auc_ari_cd_01", "남은 시간 5초 이하 → auc_ari_cd_01 카운트다운 (매물당 1회)")
            # 같은 상태 반복 렌더·스냅샷 재관찰 → 새 멘트 0 (중복 방지)
            n_before = vpg.evaluate("() => AUCTION_CAST.state().log.length")
            vpg.evaluate("() => { const snap = JSON.parse(JSON.stringify(AUCTION.state())); for (let i = 0; i < 6; i++) { castObserve(snap); render(); } }")
            vpg.wait_for_timeout(250)
            n_after = vpg.evaluate("() => AUCTION_CAST.state().log.length")
            cd_after = vpg.evaluate("() => AUCTION_CAST.state().log.filter(e => e.kind === 'cd').length")
            ok(n_before == n_after and cd_after == 1, "같은 상태 반복 렌더·폴링에도 중계 멘트 중복 0 (log %d → %d · cd %d회)" % (n_before, n_after, cd_after))
            vpg.click("#closeBtn")
            wait_state(vpg, "s.current === null && s.passed.length === 1")
            vwait("s.log.some(e => e.kind === 'pass')")
            passl = [e for e in vlog() if e["kind"] == "pass"]
            ok(len(passl) == 1 and passl[0]["id"] == "auc_ari_pass_01", "입찰 없이 마감 → 유찰 멘트 auc_ari_pass_01")

            # 음성 요청: 전부 HTTP 200 · 404 0 · 대표 멘트가 실제로 요청됨
            vpg.wait_for_timeout(350)
            ok(len(vbad) == 0, "중계 페이지 전체 4xx/5xx 요청 0 %s" % vbad[:2])
            ok(len(vreqs) > 0 and all(s == 200 for s, _ in vreqs), "해설 mp3 요청 %d건 전부 HTTP 200" % len(vreqs))
            vnames = set(f for _, f in vreqs)
            want_names = {"auc_ari_open_01.mp3", "auc_hee_open_01.mp3", "auc_ari_open_02.mp3", "auc_ari_pt_100.mp3", "auc_ari_pt_200.mp3",
                          "auc_ari_pt_300.mp3", "auc_ari_pt_500.mp3", "auc_ari_pt_1000.mp3", "auc_sig_ari_pado_500.mp3", "auc_sig_hee_noeul_val.mp3",
                          "auc_hee_over_01.mp3", "auc_hee_steal_01.mp3", "auc_ari_sold_01.mp3", "auc_ari_cd_01.mp3", "auc_ari_pass_01.mp3",
                          "auc_ari_bid_01.mp3", "auc_gyeoul_bid_01.mp3", "auc_hee_bid_01.mp3"}
            ok(want_names <= vnames, "대표 멘트 18종이 실제 재생 요청됨 (누락: %s)" % sorted(want_names - vnames))
            ok(len(emoji_hits(vpg)) == 0, "중계 켜진 진행 화면 이모지 0")
            # 390 모바일 (중계 토글 포함) 넘침 0
            vpg.set_viewport_size({"width": 390, "height": 844}); vpg.wait_for_timeout(280)
            ok(no_overflow(vpg), "390 진행 화면 · 중계 토글 포함 가로 넘침 0")
            vpg.set_viewport_size({"width": 1280, "height": 800}); vpg.wait_for_timeout(200)
            ok(len(verrs) == 0, "중계 시나리오 콘솔 오류 0 %s" % verrs[:3])
            vc1.close(); vc2.close(); vpg.close(); ctx4.close()

            # ── W 경매 BGM 2곡 · 미니 플레이어 · 자동 덕킹 · 후보 소개 보이스 ──
            print("[W] BGM 2곡 · 자동 덕킹(35%) · 후보 소개 보이스 15")
            ctx5 = b.new_context(viewport={"width": 1280, "height": 800})
            fake_unready_api(ctx5)
            werrs, wbad, wbgm, wvoice = [], [], [], []

            def wwire(pg):
                pg.on("pageerror", lambda e: werrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: werrs.append("console: " + m.text) if m.type == "error" else None)
                pg.on("response", lambda r: wbgm.append((r.status, r.url.rsplit("/", 1)[-1])) if "/assets/auction/bgm_" in r.url else None)
                pg.on("response", lambda r: wvoice.append((r.status, r.url.rsplit("/", 1)[-1])) if "/assets/auction/voice/" in r.url else None)
                pg.on("response", lambda r: wbad.append((r.status, r.url)) if r.status >= 400 else None)

            wpg = ctx5.new_page(); wwire(wpg)
            wpg.goto(url, wait_until="domcontentloaded"); wpg.wait_for_timeout(450)
            wb0 = wpg.evaluate("""() => { const bar = document.getElementById('bgmBar'), tg = document.getElementById('bgmToggle');
                return { bar: !!bar, on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, armed: AUCTION_BGM.armed, track: AUCTION_BGM.track, base: AUCTION_BGM.baseVol, cur: AUCTION_BGM.currentVol, ducked: AUCTION_BGM.ducked,
                  ls: [localStorage.getItem('sqgg_auc_bgm'), localStorage.getItem('sqgg_auc_bgm_track'), localStorage.getItem('sqgg_auc_bgm_vol')],
                  svg: bar ? bar.querySelectorAll('svg').length : 0, hd: Math.round(document.querySelector('header.site-hd').getBoundingClientRect().height),
                  pressed: tg.getAttribute('aria-pressed'), label: tg.getAttribute('aria-label'), vol: document.getElementById('bgmVol').value,
                  next: !!document.getElementById('castToggle') && document.getElementById('castToggle').nextElementSibling === bar }; }""")
            ok(wb0["bar"] and wb0["on"] is True and wb0["playing"] is True and wb0["pressed"] == "true", "BGM 기본 ON (저장값 없음 → 바로 재생 · 재생 가능한 브라우저)")
            ok(wb0["track"] == "01" and abs(wb0["base"] - 0.6) < 1e-6 and wb0["ls"] == [None, None, None], "기본 트랙 01 · 볼륨 60% · 저장키 초기 비어 있음")
            ok(wb0["svg"] == 4 and "일시정지" in wb0["label"] and wb0["next"], "재생 중 토글(인라인 SVG) · '중계' 토글 바로 옆 배치")
            ok(wb0["hd"] <= 50 and abs(wb0["cur"] - 0.6) < 0.01, "BGM 바 포함 헤더 %dpx · 기본 재생 볼륨 100%% (%.2f)" % (wb0["hd"], wb0["cur"]))
            ok(len(emoji_hits(wpg)) == 0, "BGM 바 포함 첫 화면 이모지 0")
            ok(any(s == 200 and f == "bgm_01.mp3" for s, f in wbgm), "기본 ON 이라 첫 화면에서 bgm_01.mp3 HTTP 200 재생")
            # 클릭 → 일시정지 OFF + 명시적 저장
            wpg.click("#bgmToggle"); wpg.wait_for_timeout(200)
            wb1 = wpg.evaluate("() => ({ on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, ls: localStorage.getItem('sqgg_auc_bgm'), cls: bgmBar.className, pressed: document.getElementById('bgmToggle').getAttribute('aria-pressed') })")
            ok(wb1["on"] is False and wb1["playing"] is False and wb1["ls"] == "0" and wb1["pressed"] == "false" and "playing" not in wb1["cls"], "BGM 클릭 → 일시정지 · sqgg_auc_bgm=0 저장")
            # 다시 클릭 → ON + 저장
            wpg.click("#bgmToggle"); wpg.wait_for_timeout(420)
            wb1b = wpg.evaluate("() => ({ on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, cur: AUCTION_BGM.currentVol, ls: localStorage.getItem('sqgg_auc_bgm'), cls: bgmBar.className })")
            ok(wb1b["on"] and wb1b["playing"] and wb1b["ls"] == "1" and "playing" in wb1b["cls"], "BGM 다시 클릭 → 즉시 재생 · sqgg_auc_bgm=1")
            ok(abs(wb1b["cur"] - 0.6) < 0.01, "재생 중 볼륨 100%% 설정값 (currentVol %.2f)" % wb1b["cur"])
            # 트랙 전환 01 ↔ 02
            wpg.click("#bgmTrk2"); wpg.wait_for_timeout(420)
            wb2 = wpg.evaluate("() => ({ on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, track: AUCTION_BGM.track, ls: localStorage.getItem('sqgg_auc_bgm_track'), trk: bgmBar.getAttribute('data-track') })")
            ok(wb2["on"] and wb2["playing"] and wb2["track"] == "02" and wb2["ls"] == "02" and wb2["trk"] == "02", "트랙 전환 01 → 02 (재생 유지 · sqgg_auc_bgm_track=02)")
            ok(any(s == 200 and f == "bgm_02.mp3" for s, f in wbgm), "BGM 02. Final Gavel HTTP 200")
            wpg.click("#bgmTrk1"); wpg.wait_for_timeout(300)
            ok(wpg.evaluate("() => AUCTION_BGM.track === '01' && localStorage.getItem('sqgg_auc_bgm_track') === '01'"), "트랙 전환 02 → 01")
            wpg.click("#bgmTrk2"); wpg.wait_for_timeout(300)
            # 볼륨 슬라이더 · 음소거
            wpg.evaluate("() => { const v = document.getElementById('bgmVol'); v.value = '40'; v.dispatchEvent(new Event('input', { bubbles: true })); }")
            wpg.wait_for_timeout(200)
            wb3 = wpg.evaluate("() => ({ base: AUCTION_BGM.baseVol, cur: AUCTION_BGM.currentVol, ls: localStorage.getItem('sqgg_auc_bgm_vol') })")
            ok(abs(wb3["base"] - 0.4) < 1e-6 and abs(wb3["cur"] - 0.4) < 0.01 and wb3["ls"] == "40", "볼륨 슬라이더 40% → baseVol 0.40 · sqgg_auc_bgm_vol=40")
            wpg.click("#bgmMute"); wpg.wait_for_timeout(120)
            ok(wpg.evaluate("() => AUCTION_BGM.muted && bgmMute.getAttribute('aria-pressed') === 'true'"), "음소거 토글 ON")
            wpg.click("#bgmMute"); wpg.wait_for_timeout(120)
            ok(wpg.evaluate("() => !AUCTION_BGM.muted && bgmMute.getAttribute('aria-pressed') === 'false'"), "음소거 토글 OFF")
            # 새로고침 → 저장값 복원
            wpg.reload(wait_until="domcontentloaded"); wpg.wait_for_timeout(520)
            wb4 = wpg.evaluate("() => ({ on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, track: AUCTION_BGM.track, base: AUCTION_BGM.baseVol, cur: AUCTION_BGM.currentVol, vol: bgmVol.value, ls: localStorage.getItem('sqgg_auc_bgm') })")
            ok(wb4["on"] and wb4["playing"] and wb4["track"] == "02" and abs(wb4["base"] - 0.4) < 1e-6 and wb4["vol"] == "40" and wb4["ls"] == "1", "새로고침 후 BGM ON · 트랙 02 · 볼륨 40% 복원")
            # 일시정지 → 다시 재생
            wpg.click("#bgmToggle"); wpg.wait_for_timeout(150)
            ok(wpg.evaluate("() => !AUCTION_BGM.on && localStorage.getItem('sqgg_auc_bgm') === '0'"), "BGM 일시정지 → sqgg_auc_bgm=0")
            wpg.click("#bgmToggle"); wpg.wait_for_timeout(350)
            ok(wpg.evaluate("() => AUCTION_BGM.on && AUCTION_BGM.playing && localStorage.getItem('sqgg_auc_bgm') === '1'"), "다시 클릭 → 재생 재개")

            # 방 만들기 (중계·BGM 기본 ON · 볼륨 40%) — A(탑·마스터) B(무포지션·챌린저) C(서폿·에메랄드) D(무포지션·골드) · 60초
            ok(wpg.evaluate("() => AUCTION_CAST.state().on === true && localStorage.getItem('sqgg_auc_cast') === null"), "중계도 저장값 없이 기본 ON")
            wpg.fill("#roomName", "BGM 덕킹 테스트")
            wpg.fill("#budget", "1500")
            wpg.select_option("#bidStep", "5")
            wpg.fill("#timerSec", "60")
            wpg.fill("#extendSec", "0")
            wpg.fill("#teamList", "팀A,팀장A\n팀B,팀장B")
            wpg.fill("#playerList", "A선수,탑,마스터\nB선수,,챌린저\nC선수,서폿,에메랄드\nD선수,,골드")
            wpg.click("#createBtn")
            wpg.wait_for_url("**room=**", timeout=12000); wpg.wait_for_timeout(700)
            wrid = wpg.evaluate("() => AUCTION.state().roomId")
            wtoks = wpg.evaluate("(rid) => (JSON.parse(localStorage.getItem('sgg_auction_room_v1_' + rid)) || {}).captainTokens || {}", wrid)
            wc1 = ctx5.new_page(); wwire(wc1)
            wc1.goto(base + "/auction.html?room=" + wrid + "&demo=1&team=t1&cap=" + wtoks["t1"], wait_until="domcontentloaded"); wc1.wait_for_timeout(420)

            def wbgm_state():
                return wpg.evaluate("() => ({ on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, cur: AUCTION_BGM.currentVol, base: AUCTION_BGM.baseVol, ducked: AUCTION_BGM.ducked, cls: bgmBar.className })")

            def wcast():
                return wpg.evaluate("() => AUCTION_CAST.state()")

            wroom = wpg.evaluate("() => ({ on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, track: AUCTION_BGM.track, base: AUCTION_BGM.baseVol, cur: AUCTION_BGM.currentVol, log: AUCTION_CAST.state().log.length, castOn: AUCTION_CAST.state().on, ducked: AUCTION_BGM.ducked, hd: Math.round(document.querySelector('header.site-hd').getBoundingClientRect().height) })")
            ok(wroom["on"] and wroom["playing"] and wroom["track"] == "02" and abs(wroom["base"] - 0.4) < 1e-6 and wroom["castOn"], "방 화면에서도 BGM ON · 트랙 02 · 볼륨 40% · 중계 ON 유지")
            ok(wroom["log"] == 0 and wroom["ducked"] is False, "방 입장 직후(입찰 전 대기) 후보 소개 자동 재생 없음 · 덕킹 없음")
            ok(wroom["hd"] <= 50, "방 화면 헤더 1280에서 %dpx (46px 슬림 유지)" % wroom["hd"])

            # 1) 경매 시작 → 오프닝 해설 재생 중 BGM 35% 덕킹 → ended 후 100% 복원
            wpg.click("#startBtn")
            wpg.wait_for_function("() => AUCTION_CAST.state().currentKind === 'open'", timeout=5000)
            wpg.wait_for_timeout(420)
            wd1 = wbgm_state()
            ok(wd1["ducked"] is True and abs(wd1["cur"] - 0.4 * 0.35) < 0.01 and "ducked" in wd1["cls"], "해설 재생 중 BGM 볼륨 35%% 덕킹 (currentVol %.3f ≈ %.3f)" % (wd1["cur"], 0.4 * 0.35))
            wpg.wait_for_function("() => AUCTION_CAST.state().current === null && AUCTION_CAST.state().log.some(e => e.kind === 'open' && e.end === 'ended')", timeout=9000)
            wpg.wait_for_timeout(420)
            wd2 = wbgm_state()
            ok(wd2["ducked"] is False and abs(wd2["cur"] - 0.4) < 0.01, "오프닝 해설 ended → BGM 100%% 복원 (currentVol %.2f · ducked %s)" % (wd2["cur"], wd2["ducked"]))

            # 2) 입찰 → 마감(낙찰) → 낙찰 멘트 뒤 다음 후보(B선수: 무포지션·챌린저) 소개가 이어 재생
            wc1.fill("#bidInput", "100"); wc1.click("#bidBtn")
            wait_state(wpg, "s.highestBid === 100 && s.highestTeamId === 't1'")
            wpg.wait_for_function("() => AUCTION_CAST.state().currentKind === 'pt'", timeout=4000)
            wpg.click("#closeBtn")
            wpg.wait_for_function("() => AUCTION_CAST.state().currentKind === 'sold'", timeout=5000)
            sold_st = wcast()
            ok(sold_st["pending"] == ["auc_intro_gen_01", "auc_intro_tier_chall"], "낙찰 멘트 뒤 다음 후보(B선수) 소개 큐잉: 범용 auc_intro_gen_01 → 티어 auc_intro_tier_chall %s" % sold_st["pending"])
            wpg.wait_for_function("() => AUCTION_CAST.state().current === 'auc_intro_gen_01'", timeout=9000)
            wpg.wait_for_timeout(400)
            wd3 = wbgm_state()
            ok(wd3["ducked"] is True and abs(wd3["cur"] - 0.14) < 0.01, "후보 소개 재생 중에도 BGM 35%% 덕킹 (currentVol %.3f)" % wd3["cur"])
            wpg.wait_for_function("() => AUCTION_CAST.state().current === 'auc_intro_tier_chall'", timeout=9000)
            ok(wcast()["pending"] == [], "소개 2번째 줄(티어)이 1번째 줄 ended 뒤 이어 재생")
            n_intro_before = wpg.evaluate("() => AUCTION_CAST.state().log.filter(e => e.kind === 'intro').length")
            wpg.evaluate("() => { const snap = JSON.parse(JSON.stringify(AUCTION.state())); for (let i = 0; i < 5; i++) { castObserve(snap); render(); } }")
            wpg.wait_for_timeout(250)
            n_intro_after = wpg.evaluate("() => AUCTION_CAST.state().log.filter(e => e.kind === 'intro').length")
            ok(n_intro_before == 2 and n_intro_after == 2, "같은 후보 반복 렌더·관찰에도 소개 멘트 중복 0 (%d → %d)" % (n_intro_before, n_intro_after))

            # 3) 경매 시작 버튼 → 오프닝이 소개를 preempt 하고 정상 재생
            wpg.click("#startBtn")
            wpg.wait_for_function("() => AUCTION_CAST.state().currentKind === 'open' && AUCTION_CAST.state().current === 'auc_hee_open_01'", timeout=5000)
            st3 = wcast()
            intro_tier_end = [e for e in st3["log"] if e["id"] == "auc_intro_tier_chall"][0]["end"]
            ok(intro_tier_end == "preempt" and st3["pending"] == [], "경매 시작 → 기존 오프닝 auc_hee_open_01 이 소개 멘트를 preempt 하고 재생")

            # 4) B선수 유찰 → C선수(서폿·에메랄드) 소개 = 포지션 + 티어
            wpg.click("#closeBtn")
            wpg.wait_for_function("() => AUCTION_CAST.state().currentKind === 'pass'", timeout=5000)
            st4 = wcast()
            ok(st4["pending"] == ["auc_intro_pos_sup", "auc_intro_tier_eme"], "유찰 멘트 뒤 C선수(서폿·에메랄드) 소개 큐잉: 포지션 auc_intro_pos_sup → 티어 auc_intro_tier_eme %s" % st4["pending"])
            wpg.wait_for_function("() => AUCTION_CAST.state().current === 'auc_intro_pos_sup'", timeout=9000)
            ok(True, "포지션 매칭 후보 소개 auc_intro_pos_sup 재생")
            wpg.click("#startBtn")
            wpg.wait_for_function("() => AUCTION_CAST.state().currentKind === 'open' && AUCTION_CAST.state().current === 'auc_ari_open_02'", timeout=5000)
            ok(wcast()["pending"] == [], "경매 시작 → 오프닝 auc_ari_open_02 preempt · 대기 중이던 티어 소개 정리")

            # 5) C선수 유찰 → D선수(무포지션·골드) 소개 = 범용 순환 2번째(gen_02) + std
            wpg.click("#closeBtn")
            wpg.wait_for_function("() => AUCTION_CAST.state().current === 'auc_intro_gen_02'", timeout=12000)
            st5 = wcast()
            ok(st5["pending"] == ["auc_intro_tier_std"], "범용 공개 멘트 순환 2번째 auc_intro_gen_02 → 티어 std 대기 (D선수) %s" % st5["pending"])

            # 요청 상태 · 레이아웃
            wpg.wait_for_timeout(300)
            wnames = set(f for _, f in wvoice)
            want_intro = {"auc_intro_gen_01.mp3", "auc_intro_tier_chall.mp3", "auc_intro_pos_sup.mp3", "auc_intro_gen_02.mp3"}
            ok(want_intro <= wnames, "후보 소개 4종 실제 재생 요청됨 (누락: %s)" % sorted(want_intro - wnames))
            ok(len(wvoice) > 0 and all(s == 200 for s, _ in wvoice), "BGM·해설 요청 %d건 전부 HTTP 200" % len(wvoice))
            ok(len(wbgm) > 0 and all(s == 200 for s, _ in wbgm), "BGM mp3 요청 %d건 전부 HTTP 200" % len(wbgm))
            ok(len(wbad) == 0, "BGM·소개 시나리오 4xx/5xx 요청 0 %s" % wbad[:2])
            ok(len(emoji_hits(wpg)) == 0, "BGM·소개 진행 화면 이모지 0")
            for vw, vh, label in ((1600, 900, "1600×900"), (1280, 800, "1280×800")):
                wpg.set_viewport_size({"width": vw, "height": vh}); wpg.wait_for_timeout(280)
                fitw = wpg.evaluate("() => ({ hd: Math.round(document.querySelector('header.site-hd').getBoundingClientRect().height), sh: document.documentElement.scrollHeight, ih: innerHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
                ok(fitw["hd"] <= 50 and fitw["sh"] <= fitw["ih"] + 2 and fitw["sw"] <= fitw["cw"], "%s BGM 바 포함 헤더 %dpx · 한 화면 · 스크롤 0" % (label, fitw["hd"]))
            wpg.set_viewport_size({"width": 390, "height": 844}); wpg.wait_for_timeout(300)
            ok(no_overflow(wpg), "390 BGM 바 포함 가로 넘침 0")
            wpg.set_viewport_size({"width": 1280, "height": 800}); wpg.wait_for_timeout(200)
            ok(len(werrs) == 0, "BGM·소개 시나리오 콘솔 오류 0 %s" % werrs[:3])
            wc1.close(); wpg.close(); ctx5.close()

            # ── W2 자동재생 차단(NotAllowedError) — 기본 ON(대기) 유지 · 첫 제스처 unlock ──
            print("[W2] 자동재생 차단 시 ON(대기) · 첫 pointerdown/keydown 제스처 unlock")
            ctx6 = b.new_context(viewport={"width": 1280, "height": 800})
            # 헤드리스는 자동재생 정책을 강제하지 않으므로, 제스처 전에는 play() 가 NotAllowedError 로 거부되는 브라우저를 흔내 낸다
            ctx6.add_init_script("""
              (function(){
                window.__gateOpen = false;
                window.addEventListener('pointerdown', function(){ window.__gateOpen = true; }, true);
                window.addEventListener('keydown', function(){ window.__gateOpen = true; }, true);
                var orig = HTMLMediaElement.prototype.play;
                HTMLMediaElement.prototype.play = function(){
                  if (!window.__gateOpen) {
                    return Promise.reject(new DOMException("play() failed because the user didn't interact with the document first.", "NotAllowedError"));
                  }
                  return orig.apply(this, arguments);
                };
              })();
            """)
            fake_unready_api(ctx6)
            w6errs, w6bgm, w6bad = [], [], []
            w6 = ctx6.new_page()
            w6.on("pageerror", lambda e: w6errs.append("pageerror: " + str(e)))
            w6.on("console", lambda m: w6errs.append("console: " + m.text) if m.type == "error" else None)
            w6.on("response", lambda r: w6bgm.append((r.status, r.url.rsplit("/", 1)[-1])) if "/assets/auction/bgm_" in r.url else None)
            w6.on("response", lambda r: w6bad.append((r.status, r.url)) if r.status >= 400 else None)
            w6.goto(url, wait_until="domcontentloaded"); w6.wait_for_timeout(500)
            g0 = w6.evaluate("""() => ({ bgmOn: AUCTION_BGM.on, bgmPlaying: AUCTION_BGM.playing, bgmArmed: AUCTION_BGM.armed, bgmCur: AUCTION_BGM.currentVol,
                castOn: AUCTION_CAST.state().on, castArmed: AUCTION_CAST.state().armed,
                bgmPressed: document.getElementById('bgmToggle').getAttribute('aria-pressed'), castPressed: castToggle.getAttribute('aria-pressed'),
                bgmOnCls: bgmBar.classList.contains('on'), bgmArmedCls: bgmBar.classList.contains('armed'), bgmPlayingCls: bgmBar.classList.contains('playing'),
                castOnCls: castToggle.classList.contains('on'), bgmTitle: document.getElementById('bgmToggle').title,
                ls: [localStorage.getItem('sqgg_auc_bgm'), localStorage.getItem('sqgg_auc_cast')] })""")
            ok(g0["bgmOn"] is True and g0["bgmPressed"] == "true" and g0["bgmOnCls"] is True, "자동재생 차단 시 BGM 토글은 ON 유지 (aria-pressed=true)")
            ok(g0["bgmPlaying"] is False and g0["bgmArmed"] is True and g0["bgmArmedCls"] is True and g0["bgmPlayingCls"] is False, "차단 중에는 ON(대기) 표시 — 아직 재생 안 됨 (armed)")
            ok(g0["castOn"] is True and g0["castPressed"] == "true" and g0["castOnCls"] is True, "중계 토글도 저장값 없이 기본 ON")
            ok(g0["ls"] == [None, None], "차단 상태에서도 저장값은 비어 있음 (명시적 0 을 쓰지 않음)")
            # 첫 pointerdown 제스처(컨트롤 밖) → BGM 자동 unlock·재생
            w6.mouse.click(5, 500); w6.wait_for_timeout(450)
            g1 = w6.evaluate("() => ({ on: AUCTION_BGM.on, playing: AUCTION_BGM.playing, armed: AUCTION_BGM.armed, cur: AUCTION_BGM.currentVol, base: AUCTION_BGM.baseVol, ls: localStorage.getItem('sqgg_auc_bgm') })")
            ok(g1["on"] and g1["playing"] and not g1["armed"] and abs(g1["cur"] - g1["base"]) < 0.01, "첫 pointerdown 제스처 → BGM 자동 unlock·재생 (볼륨 %.2f)" % g1["cur"])
            ok(any(s == 200 and f == "bgm_01.mp3" for s, f in w6bgm), "unlock 후 bgm_01.mp3 HTTP 200")
            ok(g1["ls"] is None, "자동 unlock 은 사용자의 명시적 OFF/ON 저장을 건드리지 않음")
            # 새 페이지(관전 시나리오): 제스처 없이 해설 이벤트가 오면 재생이 차단됨
            w6b = ctx6.new_page()
            w6b.on("pageerror", lambda e: w6errs.append("pageerror: " + str(e)))
            w6b.on("console", lambda m: w6errs.append("console: " + m.text) if m.type == "error" else None)
            w6b.goto(url, wait_until="domcontentloaded"); w6b.wait_for_timeout(400)
            w6b.evaluate("() => { castEnqueue('open', 'auc_ari_open_01'); }")
            w6b.wait_for_timeout(400)
            c0 = w6b.evaluate("""() => ({ st: AUCTION_CAST.state(), btnOn: castToggle.classList.contains('on'), btnArmed: castToggle.classList.contains('armed'),
                pressed: castToggle.getAttribute('aria-pressed'), bgmArmed: AUCTION_BGM.armed, bgmPlaying: AUCTION_BGM.playing }) """)
            last0 = c0["st"]["log"][-1] if c0["st"]["log"] else {}
            ok(c0["st"]["on"] is True and c0["pressed"] == "true" and c0["btnOn"] is True and c0["btnArmed"] is True, "제스처 없는 해설 이벤트: 중계 ON(대기) 유지 · armed 표시")
            ok(c0["st"]["armed"] is True and c0["st"]["resume"] == "auc_ari_open_01" and c0["st"]["current"] is None and last0.get("end") == "blocked", "자동재생 차단 → 재생 대기(resume=auc_ari_open_01) · 덕킹 없음")
            ok(c0["bgmArmed"] is True and c0["bgmPlaying"] is False, "같은 페이지 BGM 도 ON(대기)")
            # 첫 pointerdown 제스처 → 막혔던 해설 자동 unlock·재생 + BGM 35% 덕킹
            w6b.mouse.click(5, 500); w6b.wait_for_timeout(450)
            c1 = w6b.evaluate("() => ({ st: AUCTION_CAST.state(), bgm: { playing: AUCTION_BGM.playing, ducked: AUCTION_BGM.ducked, cur: AUCTION_BGM.currentVol, base: AUCTION_BGM.baseVol } })")
            log1 = c1["st"]["log"]
            ok(c1["st"]["current"] == "auc_ari_open_01" and c1["st"]["armed"] is False and len(log1) == 2 and log1[-1]["id"] == "auc_ari_open_01", "첫 제스처 → 차단됐던 해설 auc_ari_open_01 자동 unlock·재생 (log %d건)" % len(log1))
            ok(c1["bgm"]["playing"] is True, "같은 제스처로 BGM 도 재생 시작")
            w6b.wait_for_timeout(450)
            c2 = w6b.evaluate("() => ({ ducked: AUCTION_BGM.ducked, cur: AUCTION_BGM.currentVol, base: AUCTION_BGM.baseVol })")
            ok(c2["ducked"] is True and abs(c2["cur"] - c2["base"] * 0.35) < 0.01, "unlock 후 해설 재생 중 BGM 35%% 덕킹 (%.2f)" % c2["cur"])
            # keydown 제스처로도 unlock (새 페이지에서 중계 대기 상태)
            w6c = ctx6.new_page()
            w6c.goto(url, wait_until="domcontentloaded"); w6c.wait_for_timeout(400)
            w6c.evaluate("() => { castEnqueue('open', 'auc_hee_open_01'); }"); w6c.wait_for_timeout(350)
            ck0 = w6c.evaluate("() => AUCTION_CAST.state().armed && AUCTION_BGM.armed")
            w6c.keyboard.press("Tab"); w6c.wait_for_timeout(450)
            ck1 = w6c.evaluate("() => ({ playing: AUCTION_BGM.playing, cur: AUCTION_CAST.state().current, armed: AUCTION_CAST.state().armed })")
            ok(ck0 and ck1["playing"] is True and ck1["cur"] == "auc_hee_open_01" and ck1["armed"] is False, "첫 keydown 제스처로도 BGM·해설 unlock·재생")
            w6c.wait_for_timeout(200)
            ok(len(w6bad) == 0, "차단·unlock 시나리오 4xx/5xx 요청 0 %s" % w6bad[:2])
            ok(len(w6errs) == 0, "차단·unlock 시나리오 콘솔 오류 0 %s" % w6errs[:3])
            w6.close(); w6b.close(); w6c.close(); ctx6.close()

            # ── G 2-in-1 대회 참가 신청 모달 · 신청 명단 원클릭 불러오기 ──
            print("[G] 2-in-1 대회 참가 신청 모달 · 신청 명단 원클릭 불러오기")
            ctx7 = b.new_context(viewport={"width": 1600, "height": 900})
            ft = FakeTourneyApi()
            ft.seed(nickname="디코신청자", mainPos="정글", subPos="탑", tier="다이아몬드", mostChamps=["리신", "카직스"], comment="갱킹 각 봅니다", source="discord")
            ft.seed(nickname="웹신청자", mainPos="원딜", tier="에메랄드", mostChamps=["카이사"], source="web")
            fake_tourney_api(ctx7, ft)
            gerrs = []

            def gwire(pg):
                pg.on("pageerror", lambda e: gerrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: gerrs.append("console: " + m.text) if m.type == "error" else None)

            gpg = ctx7.new_page(); gwire(gpg)
            gpg.goto(url, wait_until="domcontentloaded"); gpg.wait_for_timeout(300)
            g0 = gpg.evaluate("""() => ({
                hero: !!document.querySelector('.hero-links #signupOpenBtn'), heroLabel: (document.getElementById('signupOpenBtn') || {}).textContent || '',
                roster: !!document.getElementById('rosterLoadBtn'), rosterLabel: (document.getElementById('rosterLoadBtn') || {}).textContent || '',
                modalHidden: document.getElementById('signupModal').hidden,
            })""")
            ok(g0["hero"] and g0["heroLabel"] == "대회 참가 신청" and g0["roster"] and g0["rosterLabel"] == "신청 명단 불러오기" and g0["modalHidden"],
               "첫 화면: '대회 참가 신청' 버튼 · '신청 명단 불러오기' 버튼 · 모달 숨김")

            # 모달 열기 → 실시간 신청 현황 조회 (DISCORD / WEB 배지)
            gpg.click("#signupOpenBtn")
            gpg.wait_for_function("() => { const s = AUCTION_SIGNUP.state(); return s.open && s.data && s.data.entries.length === 2; }", timeout=5000)
            gpg.wait_for_timeout(200)
            m0 = gpg.evaluate("""() => {
                const card = document.querySelector('.modal-card').getBoundingClientRect();
                const rows = [...document.querySelectorAll('#sgList .sg-row')];
                return {
                  hidden: document.getElementById('signupModal').hidden, bodyOpen: document.body.classList.contains('modal-open'),
                  fields: ['sgNick','sgMainPos','sgSubPos','sgTier','sgChamps','sgComment'].filter(id => !!document.getElementById(id)).length,
                  mainOpts: [...document.querySelectorAll('#sgMainPos option')].map(o => o.value).filter(Boolean),
                  subOpts: [...document.querySelectorAll('#sgSubPos option')].map(o => o.value).filter(Boolean),
                  btnLabels: [document.getElementById('sgSubmitBtn').textContent, document.getElementById('sgCancelBtn').textContent],
                  rows: rows.length, count: document.getElementById('sgCount').textContent, meta: document.getElementById('sgMeta').textContent,
                  srcs: rows.map(r => r.getAttribute('data-source')), badges: rows.map(r => (r.querySelector('.sg-src') || {}).textContent || ''),
                  txt: document.getElementById('sgList').textContent.replace(/\\s+/g, ' ').trim(),
                  card: {top: Math.round(card.top), bottom: Math.round(card.bottom), left: Math.round(card.left), right: Math.round(card.right)},
                  ih: innerHeight, iw: innerWidth, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                };
            }""")
            ok(not m0["hidden"] and m0["bodyOpen"] and m0["fields"] == 6, "'대회 참가 신청' 모달 열림 · 입력 6종(닉네임·주포지션·부포지션·티어·모스트 3챔프·한마디)")
            ok(m0["mainOpts"] == ["탑", "정글", "미드", "원딜", "서폿"] and m0["subOpts"] == ["탑", "정글", "미드", "원딜", "서폿"], "주포지션·부포지션 선택지 탑/정글/미드/원딜/서폿")
            ok(m0["btnLabels"] == ["신청 / 수정", "신청 취소"], "모달 버튼: '신청 / 수정' · '신청 취소'")
            ok(m0["rows"] == 2 and m0["count"] == "2명" and "웹 1 · 디스코드 1" in m0["meta"], "실시간 신청 현황: 2명 · 웹 1 · 디스코드 1")
            ok(m0["srcs"] == ["discord", "web"] and m0["badges"] == ["DISCORD", "WEB"], "출처 배지 DISCORD / WEB")
            ok(all(x in m0["txt"] for x in ("정글", "디코신청자", "다이아몬드", "리신 · 카직스", "갱킹 각 봅니다", "원딜", "에메랄드", "카이사")), "현황 리스트: 포지션·티어·모스트·한마디 표시")
            ok(m0["card"]["top"] >= 0 and m0["card"]["bottom"] <= m0["ih"] and m0["card"]["left"] >= 0 and m0["card"]["right"] <= m0["iw"] and m0["sw"] <= m0["cw"],
               "1600×900 모달이 한 화면 안에 (%d..%d) · 가로 넘침 0" % (m0["card"]["top"], m0["card"]["bottom"]))
            ok(len(emoji_hits(gpg)) == 0, "신청 모달 UI 이모지 0")

            # 빈 닉네임 검증
            gpg.click("#sgSubmitBtn"); gpg.wait_for_timeout(150)
            ok("닉네임을 입력해 주세요." in gpg.evaluate("() => sgErr.textContent") and len(ft.calls) == 0, "빈 닉네임 제출 → 안내 · 요청 안 보냄")

            # 신규 신청 → created · discordPosted false 메시지
            gpg.fill("#sgNick", "테스트신청자"); gpg.select_option("#sgMainPos", "미드"); gpg.select_option("#sgSubPos", "서폿")
            gpg.fill("#sgTier", "마스터"); gpg.fill("#sgChamps", "아리, 리신, 이즈리얼"); gpg.fill("#sgComment", "미드 주도권 확보")
            gpg.click("#sgSubmitBtn")
            gpg.wait_for_function("() => { const s = AUCTION_SIGNUP.state(); return s.data && s.data.entries.length === 3; }", timeout=5000)
            gpg.wait_for_timeout(150)
            g1 = gpg.evaluate("""() => {
                const row = [...document.querySelectorAll('#sgList .sg-row')].find(r => r.textContent.indexOf('테스트신청자') >= 0);
                return { msg: sgMsg.textContent, err: sgErr.textContent, count: sgCount.textContent, rows: document.querySelectorAll('#sgList .sg-row').length,
                  mine: document.querySelectorAll('#sgList .sg-row.mine').length,
                  rowTxt: row ? row.textContent.replace(/\\s+/g, ' ').trim() : '', rowSrc: row ? row.getAttribute('data-source') : '',
                  badge: row ? (row.querySelector('.sg-src') || {}).textContent : '' };
            }""")
            s_body = [c[1] for c in ft.calls if c[0] == "signup"][-1]
            ok(s_body == {"id": "current", "nickname": "테스트신청자", "mainPos": "미드", "subPos": "서폿", "tier": "마스터",
                          "mostChamps": ["아리", "리신", "이즈리얼"], "comment": "미드 주도권 확보"},
               "POST /tourney/signup 본문: id·nickname·mainPos·subPos·tier·mostChamps[3]·comment")
            ok(g1["msg"] == "명단 등록 완료! (디스코드와 단일 명단 공유 — 이중 신청 불필요)" and g1["err"] == "", "신청 성공 메시지(디스코드 공유 단일 명단)")
            ok(g1["rows"] == 3 and g1["count"] == "3명" and g1["rowTxt"].find("테스트신청자") >= 0 and "WEB" in g1["rowTxt"] and g1["rowSrc"] == "web" and g1["badge"] == "WEB" and g1["mine"] == 1,
               "신청 후 현황 3명 · 새 행 WEB 배지 · 내 닉네임 강조")
            ok(all(x in g1["rowTxt"] for x in ("미드", "마스터", "아리 · 리신 · 이즈리얼", "미드 주도권 확보")), "새 신청 행에 포지션·티어·모스트·한마디")

            # 같은 닉네임 재신청 → 수정(upsert) 안내 · 인원 유지 · 티어 갱신
            gpg.fill("#sgTier", "그랜드마스터"); gpg.click("#sgSubmitBtn")
            gpg.wait_for_function("() => { const s = AUCTION_SIGNUP.state(); return s.msg && s.msg.indexOf('이미 등록된 닉네임') >= 0; }", timeout=5000)
            gpg.wait_for_timeout(150)
            g2 = gpg.evaluate("""() => ({ msg: sgMsg.textContent, count: sgCount.textContent, rows: document.querySelectorAll('#sgList .sg-row').length,
                txt: sgList.textContent.replace(/\\s+/g, ' ') }) """)
            ok("이미 등록된 닉네임" in g2["msg"] and "수정" in g2["msg"] and "명단 등록 완료!" in g2["msg"], "같은 닉네임 재신청 → 수정(upsert) 안내: %s" % g2["msg"])
            ok(g2["rows"] == 3 and g2["count"] == "3명" and "그랜드마스터" in g2["txt"], "수정 시 인원 유지(3명) · 티어 갱신")
            s_body2 = [c[1] for c in ft.calls if c[0] == "signup"][-1]
            ok(s_body2["nickname"] == "테스트신청자" and s_body2["tier"] == "그랜드마스터", "수정 요청도 같은 /tourney/signup upsert")

            # discordPosted true → 디스코드 자동 등록 메시지
            ft.discord_posted = True
            gpg.fill("#sgNick", "디코연동신청"); gpg.fill("#sgTier", "플래티넘"); gpg.fill("#sgChamps", "아리"); gpg.fill("#sgComment", "미드 주도권 확보")
            gpg.click("#sgSubmitBtn")
            gpg.wait_for_function("() => { const s = AUCTION_SIGNUP.state(); return s.data && s.data.entries.length === 4; }", timeout=5000)
            gpg.wait_for_timeout(150)
            ok("디스코드 채널에도 자동 등록됐어요!" in gpg.evaluate("() => sgMsg.textContent") and gpg.evaluate("() => sgCount.textContent") == "4명",
               "discordPosted true → '디스코드 채널에도 자동 등록됐어요!' · 4명")
            ft.discord_posted = False

            # 검증: 모스트 챔프 4개 → 요청 안 보냄
            n_call = len([c for c in ft.calls if c[0] == "signup"])
            gpg.fill("#sgNick", "검증용닉"); gpg.fill("#sgChamps", "아리, 리신, 이즈리얼, 리븐"); gpg.click("#sgSubmitBtn"); gpg.wait_for_timeout(150)
            ok("모스트 챔프는 최대 3개" in gpg.evaluate("() => sgErr.textContent") and len([c for c in ft.calls if c[0] == "signup"]) == n_call, "모스트 챔프 4개 → 최대 3개 안내 · 요청 안 보냄")

            # 신청 취소 → 명단에서 제거 · 취소 요청 본문 확인
            gpg.fill("#sgNick", "테스트신청자"); gpg.fill("#sgChamps", "아리"); gpg.click("#sgCancelBtn")
            gpg.wait_for_function("() => { const s = AUCTION_SIGNUP.state(); return s.data && s.data.entries.length === 3; }", timeout=5000)
            gpg.wait_for_timeout(150)
            g3 = gpg.evaluate("""() => ({ msg: sgMsg.textContent, err: sgErr.textContent, count: sgCount.textContent, rows: document.querySelectorAll('#sgList .sg-row').length,
                txt: sgList.textContent, del: [...document.querySelectorAll('#sgList .sg-row')].filter(r => r.textContent.indexOf('테스트신청자') >= 0).length }) """)
            c_body = [c[1] for c in ft.calls if c[0] == "cancel"][-1]
            ok(c_body == {"id": "current", "nickname": "테스트신청자"}, "POST /tourney/signup/cancel 본문: id·nickname")
            ok("신청을 취소했어요." in g3["msg"] and g3["err"] == "" and g3["rows"] == 3 and g3["count"] == "3명" and g3["del"] == 0, "신청 취소 → 현황 3명 · 해당 행 제거")

            # 없는 닉네임 취소 → 서버 오류 안내
            gpg.fill("#sgNick", "없는사람"); gpg.click("#sgCancelBtn"); gpg.wait_for_timeout(350)
            ok("신청 내역이 없어요" in gpg.evaluate("() => sgErr.textContent"), "등록 안 된 닉네임 취소 → 오류 안내")

            # 마감(closed) 오류 안내
            ft.open = False
            gpg.fill("#sgNick", "마감테스트"); gpg.select_option("#sgMainPos", "탑"); gpg.click("#sgSubmitBtn"); gpg.wait_for_timeout(350)
            ok("참가 신청을 받지 않아요" in gpg.evaluate("() => sgErr.textContent"), "마감된 대회 신청 → closed 오류 안내")
            ft.open = True; gpg.click("#sgRefreshBtn"); gpg.wait_for_timeout(300)

            # 모달 반응형: 1280×800 · 390×844
            for vw, vh, label in ((1280, 800, "1280×800"), (390, 844, "390×844")):
                gpg.set_viewport_size({"width": vw, "height": vh}); gpg.wait_for_timeout(250)
                mf = gpg.evaluate("""() => { const card = document.querySelector('.modal-card').getBoundingClientRect();
                    return { top: Math.round(card.top), bottom: Math.round(card.bottom), left: Math.round(card.left), right: Math.round(card.right),
                      ih: innerHeight, iw: innerWidth, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }; }""")
                ok(mf["top"] >= 0 and mf["bottom"] <= mf["ih"] and mf["left"] >= 0 and mf["right"] <= mf["iw"] and mf["sw"] <= mf["cw"],
                   "%s 모달이 화면 안에 · 가로 넘침 0" % label)
            ok(len(emoji_hits(gpg)) == 0, "390 모달 UI 이모지 0")
            gpg.set_viewport_size({"width": 1600, "height": 900}); gpg.wait_for_timeout(200)
            gpg.click("#sgCloseBtn"); gpg.wait_for_timeout(200)
            ok(gpg.evaluate("() => signupModal.hidden && !document.body.classList.contains('modal-open')"), "닫기 버튼 → 모달 닫힘 · 스크롤 잠금 해제")

            # 진행자 '신청 명단 불러오기' 원클릭 → 선수 명단 자동 적재 + 완료 배지
            gpg.click("#rosterLoadBtn")
            gpg.wait_for_function("() => document.getElementById('rosterBadge').textContent.indexOf('불러오기 완료') >= 0", timeout=5000)
            gpg.wait_for_timeout(200)
            r1 = gpg.evaluate("""() => ({ badge: rosterBadge.textContent, hidden: rosterBadge.hidden, cls: rosterBadge.className,
                value: playerList.value, lines: playerList.value.split('\\n').filter(Boolean),
                parsed: parsePlayers(playerList.value), roster: AUCTION_SIGNUP.state().roster }) """)
            ok(r1["badge"] == "3명 불러오기 완료 (웹 2 · 디스코드 1)" and r1["hidden"] is False and "roster-badge" in r1["cls"],
               "배지: '3명 불러오기 완료 (웹 2 · 디스코드 1)'")
            ok(r1["lines"][0] == "디코신청자,정글,다이아몬드,리신/카직스,갱킹 각 봅니다,탑" and r1["lines"][1] == "웹신청자,원딜,에메랄드,카이사",
               "불러온 선수 명단 줄: 닉네임,포지션,티어,모스트/챔프,한마디,부포지션")
            p0 = r1["parsed"][0] if r1["parsed"] else {}
            p2 = r1["parsed"][2] if len(r1["parsed"]) > 2 else {}
            ok(len(r1["parsed"]) == 3 and p0.get("name") == "디코신청자" and p0.get("pos") == "정글" and p0.get("subPos") == "탑" and p0.get("tier") == "다이아몬드"
               and p0.get("champ") == "리신/카직스" and p0.get("comment") == "갱킹 각 봅니다", "적재된 매물: mainPos·subPos·tier·mostChamps·comment")
            ok(p2.get("name") == "디코연동신청" and p2.get("pos") == "미드" and p2.get("subPos") == "서폿" and p2.get("tier") == "플래티넘" and p2.get("champ") == "아리" and p2.get("comment") == "미드 주도권 확보",
               "웹 신청자 줄도 pos/subPos/tier/champ/comment 보존")
            ok(r1["roster"] == {"count": 3, "web": 2, "discord": 1, "total": 3}, "로스터 상태: count 3 · web 2 · discord 1")

            # 수동 편집 호환: 한 줄 삭제 + 수동 한 줄 추가 후 다시 불러오기 → 신청 명단 재적재 · 수동 줄 보존 · 중복 0
            gpg.evaluate("""() => {
                const lines = playerList.value.split('\\n').filter(Boolean).filter(l => l.indexOf('웹신청자') !== 0);
                lines.push('수동추가,탑,플래티넘,아트록스,한줄');
                playerList.value = lines.join('\\n');
            }""")
            gpg.click("#rosterLoadBtn")
            gpg.wait_for_function("() => playerList.value.split('\\n').filter(Boolean).length === 4 && playerList.value.indexOf('웹신청자') >= 0", timeout=5000)
            gpg.wait_for_timeout(150)
            r2 = gpg.evaluate("""() => ({ lines: playerList.value.split('\\n').filter(Boolean), badge: rosterBadge.textContent }) """)
            ok(len(r2["lines"]) == 4 and r2["lines"][3] == "수동추가,탑,플래티넘,아트록스,한줄" and len([l for l in r2["lines"] if l.startswith("웹신청자")]) == 1,
               "수동 삭제한 신청자는 다시 적재 · 수동 추가 줄은 보존 · 중복 0 (4줄)")
            ok(r2["badge"].startswith("3명 불러오기 완료"), "다시 불러오기 배지 유지")

            # 불러온 선수 명단으로 방 생성 (로컬 데모 폴백) → 매물 스포트라이트에 3챔프·한마디·부포지션
            gpg.fill("#roomName", "2-in-1 신청 테스트"); gpg.fill("#timerSec", "60"); gpg.fill("#teamList", "팀A,팀장A\n팀B,팀장B")
            gpg.click("#createBtn")
            gpg.wait_for_url("**room=**", timeout=12000); gpg.wait_for_timeout(600)
            gr = gpg.evaluate("""() => { const s = AUCTION.state(); return { role: AUCTION.app().role, mode: AUCTION.app().mode,
                players: s.players.map(p => ({name: p.name, pos: p.pos, tier: p.tier, champ: p.champ || '', comment: p.comment || '', subPos: p.subPos || ''})),
                remain: document.getElementById('remainCount').textContent, cards: document.querySelectorAll('#teamBoard .team-card').length }; }""")
            ok(gr["role"] == "host" and gr["mode"] == "local" and len(gr["players"]) == 4 and gr["remain"] == "4" and gr["cards"] == 2, "불러온 명단 그대로 방 생성 → 매물 4명(신청 3 + 수동 1)")
            gp0 = gr["players"][0]
            ok(gp0["name"] == "디코신청자" and gp0["pos"] == "정글" and gp0["subPos"] == "탑" and gp0["tier"] == "다이아몬드" and gp0["champ"] == "리신/카직스" and gp0["comment"] == "갱킹 각 봅니다", "방 매물에 pos·subPos·tier·mostChamps·comment 적재")
            gpg.click("#startBtn")
            wait_state(gpg, "s.status === 'live' && s.current && s.current.name === '디코신청자'")
            gpg.wait_for_timeout(300)
            sp = gpg.evaluate("""() => ({ name: document.getElementById('curName').textContent,
                tags: document.querySelector('#stage .spot-tags').textContent.replace(/\\s+/g, ' ').trim(),
                champs: [...document.querySelectorAll('#stage .spot-champ')].map(e => e.textContent.trim()),
                imgs: document.querySelectorAll('#stage .spot-champ img').length,
                quote: (document.querySelector('#stage .spot-quote') || {}).textContent || '' })""")
            ok(sp["name"] == "디코신청자" and "정글" in sp["tags"] and "부 탑" in sp["tags"] and len(sp["champs"]) == 2 and sp["imgs"] == 2
               and any("리신" in c for c in sp["champs"]) and any("카직스" in c for c in sp["champs"]) and "갱킹 각 봅니다" in sp["quote"],
               "스포트라이트: 포지션·티어·부포지션·모스트 3챔프 아이콘 2개·한마디")
            # 레이아웃: 1600×900 · 1280×800 한 화면 스크롤 0 · 390 가로 넘침 0
            for vw, vh, label in ((1600, 900, "1600×900"), (1280, 800, "1280×800")):
                gpg.set_viewport_size({"width": vw, "height": vh}); gpg.wait_for_timeout(280)
                lf = gpg.evaluate("() => ({ sh: document.documentElement.scrollHeight, ih: innerHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
                ok(lf["sh"] <= lf["ih"] + 2 and lf["sw"] <= lf["cw"], "%s 불러온 명단 방 화면 한 화면 · 스크롤 0" % label)
            gpg.set_viewport_size({"width": 390, "height": 844}); gpg.wait_for_timeout(280)
            ok(no_overflow(gpg), "390 불러온 명단 방 화면 가로 넘침 0")
            ok(len(emoji_hits(gpg)) == 0, "불러온 명단 방 화면 이모지 0")
            gpg.set_viewport_size({"width": 1600, "height": 900}); gpg.wait_for_timeout(200)
            unexpected = [e for e in gerrs if "status of 404" not in e and "status of 409" not in e]
            net4 = [e for e in gerrs if "status of 404" in e or "status of 409" in e]
            ok(len(unexpected) == 0 and len(net4) == 2, "2-in-1 신청 시나리오 콘솔 오류 0 (의도한 404·409 응답 로그 2건만) %s" % gerrs[:4])
            gpg.close(); ctx7.close()
            # ── G2 오프라인/미연결 안내 (봇 API 가 text/plain 만 줄 때) ──
            print("[G2] 오프라인/오류 안내")
            ctx8 = b.new_context(viewport={"width": 1280, "height": 800})
            fake_unready_api(ctx8)
            g8errs = []
            g8 = ctx8.new_page()
            g8.on("pageerror", lambda e: g8errs.append("pageerror: " + str(e)))
            g8.on("console", lambda m: g8errs.append("console: " + m.text) if m.type == "error" else None)
            g8.goto(url, wait_until="domcontentloaded"); g8.wait_for_timeout(300)
            g8.click("#signupOpenBtn"); g8.wait_for_timeout(400)
            o1 = g8.evaluate("() => ({ list: sgList.textContent, count: sgCount.textContent, err: AUCTION_SIGNUP.state().err })")
            ok("봇 API에 연결할 수 없어요" in o1["list"] and o1["count"] == "0명", "모달 현황 조회 오류 → 오프라인 안내")
            g8.fill("#sgNick", "오프라인신청"); g8.select_option("#sgMainPos", "탑"); g8.click("#sgSubmitBtn"); g8.wait_for_timeout(400)
            ok("봇 API에 연결할 수 없어요" in g8.evaluate("() => sgErr.textContent"), "오프라인 신청 → 연결 불가 안내 · 콘솔 오류 없음")
            g8.click("#sgCloseBtn"); g8.wait_for_timeout(200)
            g8.click("#rosterLoadBtn"); g8.wait_for_timeout(400)
            ok("불러오지 못했어요" in g8.evaluate("() => rosterBadge.textContent") and g8.evaluate("() => !rosterBadge.hidden"), "오프라인 '신청 명단 불러오기' → 실패 배지 안내")
            ok(len(g8errs) == 0, "오프라인 시나리오 콘솔 오류 0 %s" % g8errs[:3])
            g8.close(); ctx8.close()

            # ── X 실시간 채팅 (로컬 데모) ──────────────────────────────
            print("[X] 실시간 채팅 (로컬 데모) — 배지·말풍선·시각·XSS·내 닉네임 바·브장신 스티커 12종·사진 첨부")
            ctx9 = b.new_context(viewport={"width": 1280, "height": 900})
            fake_unready_api(ctx9)
            xerrs = []

            def xwire(pg):
                pg.on("pageerror", lambda e: xerrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: xerrs.append("console: " + m.text) if m.type == "error" else None)

            xpg = ctx9.new_page(); xwire(xpg)
            xpg.goto(url, wait_until="domcontentloaded"); xpg.wait_for_timeout(300)
            xpg.fill("#roomName", "채팅 테스트 방")
            xpg.fill("#budget", "1500")
            xpg.select_option("#bidStep", "5")
            xpg.fill("#timerSec", "60")
            xpg.fill("#extendSec", "0")
            xpg.fill("#teamList", "팀A,팀장A\n팀B,팀장B\n팀C,팀장C")
            xpg.fill("#playerList", "선수1,탑,플레티넘\n선수2,정글,다이아몬드\n선수3,미드,마스터")
            xpg.click("#createBtn")
            xpg.wait_for_url("**room=**", timeout=12000); xpg.wait_for_timeout(600)
            xroom = xpg.evaluate("() => AUCTION.state().roomId")
            xtoks = xpg.evaluate("(rid) => (JSON.parse(localStorage.getItem('sgg_auction_room_v1_' + rid)) || {}).captainTokens || {}", xroom)
            xcap = ctx9.new_page(); xwire(xcap)
            xcap.goto(base + "/auction.html?room=" + xroom + "&demo=1&team=t1&cap=" + xtoks["t1"], wait_until="domcontentloaded"); xcap.wait_for_timeout(400)
            xspec = ctx9.new_page(); xwire(xspec)
            xspec.goto(base + "/auction.html?room=" + xroom + "&demo=1", wait_until="domcontentloaded"); xspec.wait_for_timeout(400)
            x0 = xpg.evaluate("""() => ({
                chatTab: AUCTION.app().chatTab,
                ftabs: [...document.querySelectorAll('#feed .ftab')].map(b => b.dataset.ctab),
                onTab: document.querySelector('#feed .ftab.on').dataset.ctab,
                chatVisible: !!document.getElementById('chatPane') && document.getElementById('chatPane').offsetParent !== null,
                feedHidden: document.getElementById('logList').hidden,
                maxlen: document.getElementById('chatInput').maxLength,
                send: document.getElementById('chatSendBtn').textContent,
                me: document.getElementById('chatMe') ? document.getElementById('chatMe').textContent : '',
                meRole: document.getElementById('chatMe') ? document.getElementById('chatMe').dataset.role : '',
                meBadge: (document.querySelector('#chatMe .chat-badge') || {}).textContent || '',
                meName: (document.querySelector('#chatMe #chatMeName') || {}).textContent || '',
                meVisible: !!document.getElementById('chatMe') && document.getElementById('chatMe').offsetParent !== null,
                oldQuick: document.querySelectorAll('.cq-btn, .chat-quick').length,
                stkBtn: (document.getElementById('chatStickerBtn') || {}).textContent ? document.getElementById('chatStickerBtn').textContent.trim() : '',
                trayHidden: document.getElementById('chatStickerTray') ? document.getElementById('chatStickerTray').hidden : null,
                stkCount: document.querySelectorAll('#chatStickerTray .stk-btn').length,
                photoBtn: document.getElementById('chatPhotoBtn') ? document.getElementById('chatPhotoBtn').textContent.trim() : '',
                photoAccept: document.getElementById('chatPhotoInput') ? document.getElementById('chatPhotoInput').getAttribute('accept') : '',
                noNick: !document.getElementById('chatNick'),
                empty: (document.querySelector('#chatList .chat-empty') || {}).textContent || '',
            })""")
            ok(x0["chatTab"] == "chat" and x0["ftabs"] == ["chat", "feed"] and x0["onTab"] == "chat", "우측 패널 기본 탭 = 채팅 · 채팅/피드 탭 버튼 2개")
            ok(x0["chatVisible"] and x0["feedHidden"], "기본 화면: 채팅 말풍선 영역 표시 · 기존 실시간 피드(#logList)는 숨김으로 DOM 유지")
            ok(x0["maxlen"] == 300 and x0["send"] == "전송" and x0["noNick"], "텍스트 입력(300자 제한)·전송 버튼 · 진행자 화면엔 관전 닉네임칸 없음")
            ok(x0["meVisible"] and x0["meRole"] == "host" and x0["meBadge"] == "진행자" and x0["meName"] == "진행자" and x0["me"] == "진행자·진행자브장신",
               "입력창 위 내 역할·닉네임 바 — '진행자 · 진행자' 항상 표시 (%s)" % x0["me"])
            ok(x0["oldQuick"] == 0 and x0["stkBtn"] == "브장신" and x0["trayHidden"] is True and x0["stkCount"] == 12,
               "기존 유니코드 이모지 버튼 5종 제거 → '브장신' 토글 · 닫힌 트레이 12종")
            ok(x0["photoBtn"] == "사진" and x0["photoAccept"] == "image/png,image/jpeg,image/webp,image/gif", "입력창 왼쪽 [사진] 버튼 · file input(png/jpeg/webp/gif)")
            ok("첫" in x0["empty"] or "아직 채팅" in x0["empty"], "빈 채팅 안내 문구")
            ok(len(emoji_hits(xpg)) == 0, "채팅 패널 포함 진행 화면 UI 이모지 0")

            # 진행자 Enter 전송
            xpg.fill("#chatInput", "안녕하세요 진행자입니다")
            xpg.press("#chatInput", "Enter")
            wait_state(xpg, "s.chat && s.chat.length === 1 && s.chat[0].role === 'host'")
            xpg.wait_for_timeout(150)
            h1 = xpg.evaluate("""() => {
                const li = document.querySelector('#chatList .chat-i');
                return { n: document.querySelectorAll('#chatList .chat-i').length,
                  badge: (li.querySelector('.chat-badge') || {}).textContent || '',
                  name: (li.querySelector('.chat-name') || {}).textContent || '',
                  bubble: (li.querySelector('.chat-bubble') || {}).textContent || '',
                  time: (li.querySelector('time') || {}).textContent || '',
                  count: document.getElementById('chatCount').textContent,
                  inputVal: document.getElementById('chatInput').value,
                  item: li.className };
            }""")
            ok(h1["n"] == 1 and h1["badge"] == "진행자" and h1["name"] == "진행자" and h1["bubble"] == "안녕하세요 진행자입니다", "진행자 Enter 전송 → 진행자 배지 · 닉네임 · 말풍선")
            ok(re.fullmatch(r"\d{2}:\d{2}", h1["time"]) is not None, "말풍선 시각 HH:MM (%s)" % h1["time"])
            ok(h1["count"] == "1" and h1["inputVal"] == "" and "mine" in h1["item"], "채팅 수 1 · 전송 후 입력칸 비움 · 내 말풍선 강조")

            # 팀장 전송 → 진행자 화면 동기화
            xcap.fill("#chatInput", "팀A 팀장입니다")
            xcap.press("#chatInput", "Enter")
            wait_state(xcap, "s.chat && s.chat.length === 2")
            xpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 2; }", timeout=5000)
            xpg.wait_for_timeout(150)
            h2 = xpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const tm = li.querySelector('.chat-team');
                return { badge: li.querySelector('.chat-badge').textContent, team: tm ? tm.textContent : '', teamStyle: tm ? tm.getAttribute('style') : '',
                  name: li.querySelector('.chat-name').textContent, bubble: li.querySelector('.chat-bubble').textContent, role: li.dataset.chatRole }; }""")
            ok(h2["badge"] == "팀장" and h2["role"] == "player" and h2["team"] == "팀A" and "color:" in h2["teamStyle"], "팀장 메시지 → 팀장 배지 + 팀명/팀 색")
            ok(h2["name"] == "팀장A" and h2["bubble"] == "팀A 팀장입니다", "팀장 메시지 → 팀장 닉네임 · 말풍선이 진행자 화면에 동기화")
            ok(xcap.evaluate("() => document.querySelectorAll('#chatList .chat-i.mine').length") == 1, "팀장 화면: 내 말풍선 강조 1건")
            xme = xcap.evaluate("() => ({ badge: document.querySelector('#chatMe .chat-badge').textContent, name: document.querySelector('#chatMe .chat-me-name').textContent, txt: document.getElementById('chatMe').textContent })")
            ok(xme["badge"] == "팀장(팀A)" and xme["name"] == "팀장A", "팀장 화면 내 닉네임 바 — '팀장(팀A) · 팀장A' (%s)" % xme["txt"])

            # 관전 — 닉네임 영역 클릭 → 인라인 수정(Enter 확정 · localStorage)
            sp0 = xspec.evaluate("() => ({ role: document.getElementById('chatMe').dataset.role, badge: document.querySelector('#chatMe .chat-badge').textContent, btn: !!document.getElementById('chatNickBtn'), name: document.getElementById('chatNickBtn') ? document.getElementById('chatNickBtn').textContent : '', noInput: !document.getElementById('chatNick') })")
            ok(sp0["role"] == "spectator" and sp0["badge"] == "관전" and sp0["btn"] and sp0["noInput"] and "관전자" in sp0["name"], "관전 화면 내 닉네임 바 — '관전 · 관전자(수정)' 클릭 가능 버튼 (평소엔 입력칸 숨김)")
            xspec.click("#chatNickBtn"); xspec.wait_for_timeout(200)
            ed0 = xspec.evaluate("() => ({ has: !!document.getElementById('chatNick'), focus: document.activeElement && document.activeElement.id, maxlen: document.getElementById('chatNick') ? document.getElementById('chatNick').maxLength : 0 })")
            ok(ed0["has"] and ed0["focus"] == "chatNick" and ed0["maxlen"] == 16, "닉네임 영역 클릭 → 인라인 입력칸 등장 · 자동 포커스 · 16자 제한")
            xspec.fill("#chatNick", "관전왕")
            xspec.press("#chatNick", "Enter"); xspec.wait_for_timeout(250)
            ed1 = xspec.evaluate("() => ({ btn: document.getElementById('chatNickBtn') ? document.getElementById('chatNickBtn').textContent : '', ls: localStorage.getItem('sqgg_auc_chat_nick'), noInput: !document.getElementById('chatNick') })")
            ok("관전왕" in ed1["btn"] and ed1["ls"] == "관전왕" and ed1["noInput"], "관전 닉네임 Enter 확정 → 바 '관전왕' 갱신 · localStorage 저장 · 입력칸 닫힘")
            xspec.fill("#chatInput", "와 대박")
            xspec.press("#chatInput", "Enter")
            wait_state(xspec, "s.chat && s.chat.length === 3")
            xpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 3; }", timeout=5000)
            xpg.wait_for_timeout(150)
            h3 = xpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); return {
                badge: li.querySelector('.chat-badge').textContent, name: li.querySelector('.chat-name').textContent,
                bubble: li.querySelector('.chat-bubble').textContent, role: li.dataset.chatRole }; }""")
            ok(h3["badge"] == "관전" and h3["role"] == "spectator" and h3["name"] == "관전왕" and h3["bubble"] == "와 대박", "관전 메시지 → 관전 배지 · 닉네임 · 말풍선")
            ok(xspec.evaluate("() => localStorage.getItem('sqgg_auc_chat_nick')") == "관전왕" and xspec.evaluate("() => document.querySelectorAll('#chatList .chat-i.mine').length") == 1,
               "관전 닉네임 저장(sqgg_auc_chat_nick) · 관전 화면 내 말풍선 강조")

            # ── 브장신 디시콘 12종 트레이 ──
            xpg.click("#chatStickerBtn"); xpg.wait_for_timeout(250)
            t0 = xpg.evaluate("""() => ({
                open: !document.getElementById('chatStickerTray').hidden,
                on: document.getElementById('chatStickerBtn').classList.contains('on'),
                exp: document.getElementById('chatStickerBtn').getAttribute('aria-expanded'),
                n: document.querySelectorAll('#chatStickerTray .stk-btn').length,
                ids: [...document.querySelectorAll('#chatStickerTray .stk-btn')].map(b => b.dataset.sticker),
                caps: [...document.querySelectorAll('#chatStickerTray .stk-cap')].map(e => e.textContent),
                srcs: [...document.querySelectorAll('#chatStickerTray .stk-btn img')].map(i => i.getAttribute('src')),
                loaded: [...document.querySelectorAll('#chatStickerTray .stk-btn img')].filter(i => i.complete && i.naturalWidth === 192 && i.naturalHeight === 192).length,
                cols: getComputedStyle(document.querySelector('#chatStickerTray .chat-tray-grid')).gridTemplateColumns.split(' ').length,
                overflow: document.documentElement.scrollWidth <= document.documentElement.clientWidth,
            })""")
            ok(t0["open"] and t0["on"] and t0["exp"] == "true" and t0["n"] == 12, "브장신 토글 → 트레이 열림 · 12종 버튼")
            ok(t0["ids"] == ["brj_gaza", "brj_mollu", "brj_bargain", "brj_flex", "brj_chaos", "brj_ok", "brj_overpay", "brj_pass", "brj_steal", "brj_poor", "brj_snipe", "brj_nice"],
               "트레이 12종 순서 — 가즈아·몰?루·꿀매물·플렉스·와장창·오케이·호구·유찰·날먹·파산·스나이핑·나이스")
            ok(all(s == "assets/auction/emotes/" + i + ".webp" for s, i in zip(t0["srcs"], t0["ids"])) and t0["loaded"] == 12, "12종 모두 assets/auction/emotes/brj_*.webp 로드(192×192 투명 WebP)")
            ok(t0["caps"] == ["가즈아!", "몰?루", "꿀매물!", "플렉스!", "와장창~", "오케이!", "호구!", "유찰~", "날먹!", "파산..", "스나이핑!", "나이스!"], "12종 캡션 라벨")
            ok(t0["cols"] == 4 and t0["overflow"], "트레이 4열 그리드(4×3) · 가로 넘침 0")
            b0 = xpg.evaluate("""() => { const b = document.querySelector('#chatStickerTray .stk-btn[data-sticker="brj_gaza"]'); const cap = b.querySelector('.stk-cap'); return { title: b.title, cap: cap.textContent, capVis: cap.offsetParent !== null }; }""")
            ok(b0["title"] == "가즈아!" and b0["cap"] == "가즈아!" and b0["capVis"], "스티커 캡션 툴팁(title) · 캡션 라벨 표시")
            xpg.hover('#chatStickerTray .stk-btn[data-sticker="brj_gaza"]'); xpg.wait_for_timeout(300)
            hv = xpg.evaluate("""() => { const b = document.querySelector('#chatStickerTray .stk-btn[data-sticker="brj_gaza"]'); const r = b.getBoundingClientRect(); const img = b.querySelector('img').getBoundingClientRect(); return { tr: getComputedStyle(b).transform, bw: Math.round(r.width), iw: Math.round(img.width) }; }""")
            ok(hv["tr"] != "none" and hv["tr"] != "matrix(1, 0, 0, 1, 0, 0)" and float(re.findall(r"-?\d+\.?\d*", hv["tr"])[0]) > 1.05, "스티커 호버 → 확대 (%s · 버튼 %dpx)" % (hv["tr"], hv["bw"]))
            xpg.click('#chatStickerTray .stk-btn[data-sticker="brj_gaza"]')
            wait_state(xpg, "s.chat && s.chat.length === 4 && s.chat[3].sticker === 'brj_gaza'")
            xpg.wait_for_timeout(200)
            s1 = xpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const im = li.querySelector('.chat-bubble .chat-sticker'); const st = AUCTION.state().chat.slice(-1)[0]; return {
                n: AUCTION.state().chat.length, sticker: st.sticker, text: st.text,
                hasImg: !!im, src: im ? im.getAttribute('src') : '', alt: im ? im.getAttribute('alt') : '', w: im ? Math.round(im.getBoundingClientRect().width) : 0,
                h: im ? Math.round(im.getBoundingClientRect().height) : 0, loaded: im ? (im.complete && im.naturalWidth === 192) : false,
                bubbleCls: li.querySelector('.chat-bubble').className, mine: li.classList.contains('mine'), badge: li.querySelector('.chat-badge').textContent }; }""")
            ok(s1["n"] == 4 and s1["sticker"] == "brj_gaza" and s1["text"] == "", "스티커 클릭 → 즉시 전송(sticker: brj_gaza · 빈 텍스트)")
            ok(s1["hasImg"] and s1["src"] == "assets/auction/emotes/brj_gaza.webp" and s1["alt"] == "가즈아!" and s1["loaded"] and 96 <= s1["w"] <= 112 and 96 <= s1["h"] <= 112,
               "말풍선 안 큼직한 투명 스티커 %d×%dpx · alt '가즈아!'" % (s1["w"], s1["h"]))
            ok("media" in s1["bubbleCls"] and s1["mine"] and s1["badge"] == "진행자", "스티커 말풍선은 배경 없는 미디어 말풍선 · 내 말풍선 강조")
            xspec.click("#chatStickerBtn"); xspec.wait_for_timeout(150)
            xspec.click('#chatStickerTray .stk-btn[data-sticker="brj_snipe"]')
            xpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 5; }", timeout=5000)
            xpg.wait_for_timeout(200)
            s2 = xpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const im = li.querySelector('.chat-sticker'); const st = AUCTION.state().chat.slice(-1)[0]; return { sticker: st.sticker, name: li.querySelector('.chat-name').textContent, badge: li.querySelector('.chat-badge').textContent, src: im ? im.getAttribute('src') : '', alt: im ? im.getAttribute('alt') : '' }; }""")
            ok(s2["sticker"] == "brj_snipe" and s2["name"] == "관전왕" and s2["badge"] == "관전" and s2["src"].endswith("brj_snipe.webp") and s2["alt"] == "스나이핑!",
               "관전 스티커(brj_snipe · 스나이핑!) → 진행자 화면에 관전왕 이름으로 동기화")
            xspec.click("#chatStickerBtn"); xspec.wait_for_timeout(120)
            xpg.click("#chatStickerBtn"); xpg.wait_for_timeout(150)
            ok(xpg.evaluate("() => document.getElementById('chatStickerTray').hidden && !document.getElementById('chatStickerBtn').classList.contains('on')"), "브장신 토글 다시 클릭 → 트레이 닫힘")

            # ── 사진 첨부 — 파일 선택(큰 PNG 1400×1050 → 480×360 WebP ≤ 32KB) ──
            pbig = xpg.evaluate("""async () => {
                const c = document.createElement('canvas'); c.width = 1400; c.height = 1050;
                const g = c.getContext('2d');
                for (let i = 0; i < 6000; i++) { g.fillStyle = 'rgb(' + (i * 37 % 255) + ',' + (i * 91 % 255) + ',' + (i * 13 % 255) + ')'; g.fillRect((i * 53) % 1400, (i * 29) % 1050, 28, 28); }
                g.fillStyle = '#ffd84a'; g.beginPath(); g.arc(700, 525, 240, 0, 6.3); g.fill();
                const blob = await new Promise(res => c.toBlob(res, 'image/png'));
                const dt = new DataTransfer(); dt.items.add(new File([blob], '스크린샷.png', { type: 'image/png' }));
                const inp = document.getElementById('chatPhotoInput'); inp.files = dt.files; inp.dispatchEvent(new Event('change', { bubbles: true }));
                return blob.size;
            }""")
            xpg.wait_for_function("() => !!document.getElementById('chatAttach') && !!(APP.chatPhoto || '').length", timeout=8000)
            xpg.wait_for_timeout(150)
            ph = xpg.evaluate("""async () => { const a = document.getElementById('chatAttach'); const img = a.querySelector('img'); const u = APP.chatPhoto || ''; const dim = await new Promise(res => { const im = new Image(); im.onload = () => res([im.naturalWidth, im.naturalHeight]); im.src = u; }); return {
                chip: a.textContent, src: img ? img.getAttribute('src').slice(0, 23) : '', info: (a.querySelector('small') || {}).textContent || '',
                len: u.length, prefix: u.slice(0, 16), hasX: !!document.getElementById('chatPhotoClearBtn'), dim: dim }; }""")
            ok(ph["len"] > 1000 and ph["len"] <= 32768 and ph["prefix"].startswith("data:image/webp"), "PNG %d bytes 첨부 → dataURL %d자(≤32,768) WebP 압축" % (pbig, ph["len"]))
            ok(ph["dim"] == [480, 360], "캔버스 리사이즈 최대 변 480px → 실제 해상도 %s" % (ph["dim"],))
            ok(ph["src"] == "data:image/webp;base64," and "사진 첨부됨" in ph["chip"] and ph["hasX"] and "×" in ph["chip"], "전송 전 미리보기 칩 + × 취소 버튼")
            ok(re.search(r"480×360 · \d+KB", ph["info"]) is not None, "미리보기 크기·용량 안내 (%s)" % ph["info"])
            # × 취소 → 첨부 해제
            xpg.click("#chatPhotoClearBtn"); xpg.wait_for_timeout(150)
            ok(xpg.evaluate("() => !document.getElementById('chatAttach') && !APP.chatPhoto"), "미리보기 칩 × → 첨부 취소")
            # 다시 첨부 → 텍스트와 함께 전송
            xpg.evaluate("""async () => {
                const c = document.createElement('canvas'); c.width = 1400; c.height = 1050;
                const g = c.getContext('2d');
                for (let i = 0; i < 6000; i++) { g.fillStyle = 'rgb(' + (i * 37 % 255) + ',' + (i * 91 % 255) + ',' + (i * 13 % 255) + ')'; g.fillRect((i * 53) % 1400, (i * 29) % 1050, 28, 28); }
                g.fillStyle = '#ffd84a'; g.beginPath(); g.arc(700, 525, 240, 0, 6.3); g.fill();
                const blob = await new Promise(res => c.toBlob(res, 'image/png'));
                const dt = new DataTransfer(); dt.items.add(new File([blob], 'shot.png', { type: 'image/png' }));
                const inp = document.getElementById('chatPhotoInput'); inp.files = dt.files; inp.dispatchEvent(new Event('change', { bubbles: true }));
            }""")
            xpg.wait_for_function("() => !!document.getElementById('chatAttach') && !!(APP.chatPhoto || '').length", timeout=8000)
            xpg.fill("#chatInput", "이 사진 봐라")
            xpg.click("#chatSendBtn")
            wait_state(xpg, "s.chat && s.chat.length === 6 && !!s.chat[5].image")
            xpg.wait_for_timeout(200)
            p1 = xpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const im = li.querySelector('.chat-photo'); const st = AUCTION.state().chat.slice(-1)[0]; return {
                len: (st.image || '').length, text: st.text, src: im ? im.getAttribute('src').slice(0, 23) : '', alt: im ? im.getAttribute('alt') : '', w: im ? Math.round(im.getBoundingClientRect().width) : 0,
                h: im ? Math.round(im.getBoundingClientRect().height) : 0, chipGone: !document.getElementById('chatAttach'), cleared: !APP.chatPhoto, inputVal: document.getElementById('chatInput').value, txt: (li.querySelector('.chat-text') || {}).textContent || '' }; }""")
            ok(p1["len"] > 1000 and p1["src"] == "data:image/webp;base64," and p1["text"] == "이 사진 봐라" and p1["txt"] == "이 사진 봐라", "사진 + 텍스트 함께 전송 → 말풍선에 사진 · 텍스트")
            ok(p1["chipGone"] and p1["cleared"] and p1["inputVal"] == "", "전송 후 미리보기 칩 제거 · 첨부 상태 초기화 · 입력칸 비움")
            ok(p1["w"] > 100 and p1["h"] > 80 and p1["alt"] == "첨부 사진", "사진 말풍선 렌더 %d×%dpx · alt '%s'" % (p1["w"], p1["h"], p1["alt"]))

            # ── Ctrl+V 이미지 붙여넣기 (관전) → 텍스트 없이 사진만 전송 ──
            xspec.evaluate("""async () => {
                const c = document.createElement('canvas'); c.width = 640; c.height = 640;
                const g = c.getContext('2d'); g.fillStyle = '#2b6cff'; g.fillRect(0, 0, 640, 640); g.fillStyle = '#fff'; g.font = 'bold 90px sans-serif'; g.fillText('DRIP', 180, 360);
                const blob = await new Promise(res => c.toBlob(res, 'image/png'));
                const dt = new DataTransfer(); dt.items.add(new File([blob], 'clip.png', { type: 'image/png' }));
                document.getElementById('chatInput').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
            }""")
            xspec.wait_for_function("() => !!document.getElementById('chatAttach') && !!(APP.chatPhoto || '').length", timeout=8000)
            xspec.wait_for_timeout(120)
            ps = xspec.evaluate("() => ({ len: (APP.chatPhoto || '').length, prefix: (APP.chatPhoto || '').slice(0, 16), chip: (document.getElementById('chatAttach') || {}).textContent || '', val: document.getElementById('chatInput').value })")
            ok(ps["len"] > 500 and ps["len"] <= 32768 and ps["prefix"].startswith("data:image/webp") and "사진 첨부됨" in ps["chip"], "Ctrl+V 이미지 붙여넣기 → 미리보기 칩 (%d자)" % ps["len"])
            ok(ps["val"] == "", "이미지 붙여넣기는 입력칸에 글자로 들어가지 않음")
            xspec.click("#chatSendBtn")
            xpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 7 && !!(s.chat[6] && s.chat[6].image); }", timeout=5000)
            xpg.wait_for_timeout(200)
            p2 = xpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const st = AUCTION.state().chat.slice(-1)[0]; const im = li.querySelector('.chat-photo'); return { text: st.text, hasImg: !!st.image, role: st.role, name: st.name, img: !!im, bubbleCls: li.querySelector('.chat-bubble').className }; }""")
            ok(p2["hasImg"] and p2["text"] == "" and p2["img"] and p2["role"] == "spectator" and p2["name"] == "관전왕", "텍스트 없이 사진만 보내기 허용 · 관전왕 사진이 진행자 화면에 동기화")
            ok("media" in p2["bubbleCls"], "사진 단독 말풍선은 배경 없는 미디어 말풍선")

            # 관전 닉네임 비움 → 기본 '관전자'
            xspec.click("#chatNickBtn"); xspec.wait_for_timeout(150)
            xspec.fill("#chatNick", "")
            xspec.press("#chatNick", "Enter"); xspec.wait_for_timeout(200)
            ok(xspec.evaluate("() => document.getElementById('chatNickBtn').textContent") == "관전자수정", "관전 닉네임 비우고 확정 → 바 '관전자'")
            xspec.fill("#chatInput", "닉네임 없이")
            xspec.press("#chatInput", "Enter")
            xpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 8; }", timeout=5000)
            ok(xpg.evaluate("() => [...document.querySelectorAll('#chatList .chat-name')].pop().textContent") == "관전자", "관전 닉네임 비우면 기본 '관전자'")

            # XSS — HTML 이스케이프 / 전각 치환
            xcap.fill("#chatInput", '<img src=x onerror="window.__xssHack=1"><script>window.__xssHack=2</script>')
            xcap.press("#chatInput", "Enter")
            wait_state(xcap, "s.chat && s.chat.length === 9")
            xpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 9; }", timeout=5000)
            xpg.wait_for_timeout(200)
            xss = xpg.evaluate("""() => ({
                hack: window.__xssHack || 0,
                lastBubble: [...document.querySelectorAll('#chatList .chat-bubble')].pop().textContent,
                html: document.getElementById('chatList').innerHTML,
                tags: document.querySelectorAll('#chatList img:not(.chat-sticker):not(.chat-photo), #chatList script').length,
                stored: AUCTION.state().chat.slice(-1)[0].text,
            })""")
            ok(xss["hack"] == 0 and xss["tags"] == 0 and "<img src=x" not in xss["html"] and "<script" not in xss["html"], "XSS 차단: <img>/<script> 가 DOM 에 태그로 들어가지 않음")
            ok("＜img" in xss["lastBubble"] and "＜script" in xss["lastBubble"] and "<" not in xss["stored"], "XSS 무해화: < > 전각 치환 후 말풍선에 글자로만 표시")

            # 빈 메시지 무시 (사진·스티커 없이 공백만)
            xpg.fill("#chatInput", "   ")
            xpg.press("#chatInput", "Enter")
            xpg.wait_for_timeout(150)
            e0 = xpg.evaluate("() => ({ n: AUCTION.state().chat.length, msg: document.getElementById('chatMsg').textContent })")
            ok(e0["n"] == 9 and "메시지를 입력" in e0["msg"], "빈 메시지(공백만) 무시 + 안내 문구")
            xpg.fill("#chatInput", "")

            # 300자 제한
            xpg.fill("#chatInput", "가" * 300)
            xpg.press("#chatInput", "Enter")
            wait_state(xpg, "s.chat && s.chat.length === 10")
            ok(len(xpg.evaluate("() => AUCTION.state().chat.slice(-1)[0].text")) == 300, "300자 정확히 전송 성공")
            xpg.evaluate("() => { const el = document.getElementById('chatInput'); el.value = '가'.repeat(301); APP.chatDraft = el.value; }")
            xpg.press("#chatInput", "Enter")
            xpg.wait_for_timeout(150)
            l1 = xpg.evaluate("() => ({ n: AUCTION.state().chat.length, msg: document.getElementById('chatMsg').textContent })")
            ok(l1["n"] == 10 and "300자" in l1["msg"], "300자 초과 거부 (maxlength 우회 입력도 차단)")

            # 로컬 데모도 사진 15장 상한 — 오래된 사진은 제거 + imgExp
            cap15 = xpg.evaluate("""() => { const arr = []; for (let i = 0; i < 17; i++) arr.push({ id: i + 1, at: Date.now(), role: 'spectator', name: 'x', text: 'p' + i, image: 'data:image/webp;base64,AAAA' }); chatTrimImages(arr); return { withImg: arr.filter(c => c.image).length, exp: arr.filter(c => c.imgExp).length, keptLast: !!arr[16].image, expFirst: !!arr[0].imgExp, noImage: !arr[0].image }; }""")
            ok(cap15["withImg"] == 15 and cap15["exp"] == 2 and cap15["keptLast"] and cap15["expFirst"] and cap15["noImage"], "로컬 데모도 방당 사진 15장 상한 — 오래된 사진은 imgExp 표시")

            # 채팅 ↔ 피드 탭 전환
            xpg.click('#feed .ftab[data-ctab="feed"]')
            xpg.wait_for_timeout(150)
            t1s = xpg.evaluate("""() => ({ tab: AUCTION.app().chatTab, feedVisible: document.getElementById('logList').offsetParent !== null,
                chatHidden: document.getElementById('chatPane').hidden, onTab: document.querySelector('#feed .ftab.on').dataset.ctab,
                logs: document.querySelectorAll('#logList .log-t').length, first: (document.querySelector('#logList .log-t') || {}).textContent || '' })""")
            ok(t1s["tab"] == "feed" and t1s["feedVisible"] and t1s["chatHidden"] and t1s["onTab"] == "feed" and t1s["logs"] >= 1, "피드 탭 전환 → 기존 시스템 로그(#logList) 표시 · 채팅 숨김 (첫 로그 '%s')" % t1s["first"])
            xpg.click('#feed .ftab[data-ctab="chat"]')
            xpg.wait_for_timeout(150)
            t2s = xpg.evaluate("""() => ({ tab: AUCTION.app().chatTab, chatVisible: !document.getElementById('chatPane').hidden,
                feedHidden: document.getElementById('logList').hidden, items: document.querySelectorAll('#chatList .chat-i').length,
                stickers: document.querySelectorAll('#chatList .chat-sticker').length, photos: document.querySelectorAll('#chatList .chat-photo').length,
                feedCount: document.getElementById('feedCount').textContent })""")
            ok(t2s["tab"] == "chat" and t2s["chatVisible"] and t2s["feedHidden"] and t2s["items"] == 10 and t2s["stickers"] == 2 and t2s["photos"] == 2,
               "채팅 탭 복귀 → 말풍선 10건 그대로(스티커 2 · 사진 2) · 피드 로그는 숨김으로 유지(건수 %s)" % t2s["feedCount"])
            ok(len(xerrs) == 0, "채팅 시나리오 콘솔 오류 0 %s" % xerrs[:3])
            xspec.close(); xcap.close(); xpg.close(); ctx9.close()

            # ── Y 차등 예산 · 재경매 로그 · 효과음 3종 · [Space] · 모바일 헤더 ──
            print("[Y] 차등 예산 · 재경매 로그 · 효과음 3종 · [Space] · 모바일 헤더")
            ctx10 = b.new_context(viewport={"width": 1280, "height": 900})
            fake_unready_api(ctx10)
            yerrs, ysfx = [], []

            def ywire(pg):
                pg.on("pageerror", lambda e: yerrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: yerrs.append("console: " + m.text) if m.type == "error" else None)
                pg.on("response", lambda r: ysfx.append((r.status, r.url.rsplit("/", 1)[-1])) if "/assets/auction/sfx/" in r.url else None)

            ypg = ctx10.new_page(); ywire(ypg)
            ypg.goto(url, wait_until="domcontentloaded"); ypg.wait_for_timeout(300)
            ypg.fill("#teamList", "팀A,팀장A,2000\n팀B,팀장B,1200\n팀C,팀장C")
            ypg.wait_for_timeout(150)
            tb0 = ypg.evaluate("""() => ({ rows: document.querySelectorAll('#teamBudgetBox .tb-row').length,
                vals: [...document.querySelectorAll('#teamBudgetBox .tb-budget')].map(i => i.value),
                phs: [...document.querySelectorAll('#teamBudgetBox .tb-budget')].map(i => i.placeholder),
                teams: [...document.querySelectorAll('#teamBudgetBox .tb-team')].map(i => i.textContent) })""")
            ok(tb0["rows"] == 3 and tb0["vals"] == ["2000", "1200", ""] and tb0["teams"] == ["팀A", "팀B", "팀C"], "방 만들기 팀별 예산 입력칸 3개 — 팀A 2000 · 팀B 1200 · 팀C 비움")
            ok(tb0["phs"] == ["1500", "1500", "1500"], "비운 팀은 공통 예산(1,500)을 placeholder 로 안내")
            ypg.fill('#teamBudgetBox .tb-budget[data-i="1"]', "1300"); ypg.wait_for_timeout(120)
            ok(ypg.evaluate("() => document.getElementById('teamList').value.split('\\n')[1]") == "팀B,팀장B,1300", "팀별 예산 입력칸 수정 → 팀 목록 세 번째 칸에 반영")
            ypg.fill('#teamBudgetBox .tb-budget[data-i="1"]', "1200"); ypg.wait_for_timeout(100)
            # 잘못된 팀 예산 → 생성 거부
            ypg.fill("#teamList", "팀A,팀장A,50\n팀B,팀장B")
            ypg.fill("#roomName", "차등 예산 테스트")
            ypg.fill("#budget", "1500")
            ypg.fill("#playerList", "선수1,탑,플래티넘\n선수2,정글,다이아몬드\n선수3,미드,마스터\n선수4,원딜,에메랄드")
            ypg.wait_for_timeout(120)
            ypg.click("#createBtn"); ypg.wait_for_timeout(150)
            ok("팀별 초기 예산" in ypg.evaluate("() => document.getElementById('formErr').textContent") and "demo=1" not in ypg.url,
               "팀 예산 50P(100 미만) → 생성 거부 + 안내")
            ypg.fill("#teamList", "팀A,팀장A,abc\n팀B,팀장B"); ypg.wait_for_timeout(120)
            ypg.click("#createBtn"); ypg.wait_for_timeout(150)
            ok("팀별 초기 예산" in ypg.evaluate("() => document.getElementById('formErr').textContent") and "demo=1" not in ypg.url,
               "팀 예산 숫자 아님 → 생성 거부 + 안내")
            ypg.fill("#teamList", "팀A,팀장A,2000\n팀B,팀장B,1200\n팀C,팀장C"); ypg.wait_for_timeout(120)
            ypg.select_option("#bidStep", "5"); ypg.fill("#timerSec", "60"); ypg.fill("#extendSec", "0")
            ypg.click("#createBtn")
            ypg.wait_for_url("**room=**", timeout=12000); ypg.wait_for_timeout(600)
            yroom = ypg.evaluate("() => AUCTION.state().roomId")
            ytoks = ypg.evaluate("(rid) => (JSON.parse(localStorage.getItem('sgg_auction_room_v1_' + rid)) || {}).captainTokens || {}", yroom)
            yst0 = ypg.evaluate("""() => ({
                teams: AUCTION.state().teams.map(t => [t.name, t.budget]),
                cards: [...document.querySelectorAll('#teamBoard .team-card')].map(c => ({ small: c.querySelector('.tc-money small').textContent, rem: c.querySelector('.tc-rem').textContent })),
                status: AUCTION.state().status })""")
            ok(yst0["status"] == "lobby" and yst0["teams"] == [["팀A", 2000], ["팀B", 1200], ["팀C", 1500]], "방 생성 → 팀별 초기 예산 2000·1200·1500 (팀C 는 공통 기본값)")
            ok([c["small"] for c in yst0["cards"]] == ["잔여 / 2,000P", "잔여 / 1,200P", "잔여 / 1,500P"], "팀 카드마다 '잔여 / 팀 초기 예산' 표시")
            ok([c["rem"] for c in yst0["cards"]] == ["2,000P", "1,200P", "1,500P"], "팀 카드 잔여 = 팀별 초기 예산")
            ycap = ctx10.new_page(); ywire(ycap)
            ycap.goto(base + "/auction.html?room=" + yroom + "&demo=1&team=t2&cap=" + ytoks["t2"], wait_until="domcontentloaded"); ycap.wait_for_timeout(400)

            # [Space] — 대기 상태 무시
            ypg.keyboard.press("Space"); ypg.wait_for_timeout(150)
            ok(ypg.evaluate("() => AUCTION.state().status") == "lobby", "[Space] 대기(lobby) 상태 → 무시")
            ypg.click("#startBtn")
            wait_state(ypg, "s.status === 'live' && s.current && s.current.name === '선수1'"); ypg.wait_for_timeout(200)
            ylbl = ypg.evaluate("() => document.getElementById('pauseBtn').textContent")
            ok("[Space]" in ylbl and "일시정지" in ylbl, "진행자 일시정지 버튼 라벨 [Space] 힌트 (%s)" % ylbl)
            ypg.keyboard.press("Space"); wait_state(ypg, "s.status === 'paused'"); ypg.wait_for_timeout(150)
            ok(ypg.evaluate("() => document.getElementById('statusChip').textContent") == "일시정지" and "재개" in ypg.evaluate("() => document.getElementById('pauseBtn').textContent"),
               "진행자 [Space] → 즉시 일시정지 · 버튼 '재개 [Space]'")
            ypg.keyboard.press("Space"); wait_state(ypg, "s.status === 'live'"); ypg.wait_for_timeout(150)
            ok(ypg.evaluate("() => AUCTION.state().status") == "live", "[Space] 다시 → 즉시 재개")
            # 채팅 입력칸 포커스 중 [Space] 무시
            ypg.click("#chatInput")
            ypg.keyboard.press("Space"); ypg.wait_for_timeout(150)
            yf = ypg.evaluate("() => ({ st: AUCTION.state().status, val: document.getElementById('chatInput').value })")
            ok(yf["st"] == "live" and yf["val"] == " ", "채팅 입력칸 포커스 중 [Space] → 일시정지 무시 (입력칸에 공백만 입력)")
            ypg.fill("#chatInput", "")
            # 모달 열림 중 [Space] 무시
            ypg.evaluate("() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); AUCTION_SIGNUP.open(); }")
            ypg.wait_for_timeout(250)
            ypg.keyboard.press("Space"); ypg.wait_for_timeout(200)
            ym = ypg.evaluate("() => ({ modal: !document.getElementById('signupModal').hidden, st: AUCTION.state().status })")
            ok(ym["modal"] and ym["st"] == "live", "모달 열림 중 [Space] → 일시정지 무시")
            ypg.evaluate("() => AUCTION_SIGNUP.close()"); ypg.wait_for_timeout(150)
            # 팀장 화면 [Space] 무시
            ycap.evaluate("() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); }")
            ycap.keyboard.press("Space"); ycap.wait_for_timeout(400)
            ok(ypg.evaluate("() => AUCTION.state().status") == "live", "팀장 화면 [Space] → 진행자만 쓸 수 있어 무시")

            # 차등 예산 입찰 한도 — 팀B(1,200P) 1,300P 거부 → 1,200P 낙찰 → 잔여 0P
            ycap.fill("#bidInput", "1300"); ycap.click("#bidBtn"); ycap.wait_for_timeout(150)
            ok("팀 잔여 예산 1,200P" in ycap.evaluate("() => document.getElementById('bidMsg').textContent"), "팀B(1,200P) 1,300P 입찰 거부 — 팀 잔여 예산 1,200P")
            ycap.fill("#bidInput", "1200"); ycap.click("#bidBtn")
            wait_state(ypg, "s.highestBid === 1200 && s.highestTeamId === 't2'"); ypg.wait_for_timeout(250)
            sf1 = ypg.evaluate("() => AUCTION_SFX.state()")
            ok(sf1["last"] == "bid" and sf1["log"][-1]["url"] == "assets/auction/sfx/bid.mp3" and sf1["log"][-1]["played"] is True and abs(sf1["log"][-1]["gain"] - 0.54) < 0.001,
               "입찰 → bid.mp3 효과음 재생 (gain 0.54 = BGM 볼륨 60%)")
            ypg.click("#closeBtn")
            wait_state(ypg, "s.current === null && s.teams[1].players.length === 1"); ypg.wait_for_timeout(250)
            y1 = ypg.evaluate("""() => ({ rem: document.querySelector('#teamBoard .team-card[data-team="t2"] .tc-rem').textContent,
                small: document.querySelector('#teamBoard .team-card[data-team="t2"] .tc-money small').textContent,
                sfx: AUCTION_SFX.state() })""")
            ok(y1["rem"] == "0P" and y1["small"] == "잔여 / 1,200P", "팀B 1,200P 낙찰 → 잔여 0P / 1,200P")
            ok(y1["sfx"]["last"] == "sold" and y1["sfx"]["log"][-1]["url"] == "assets/auction/sfx/sold.mp3", "낙찰 → sold.mp3 효과음 재생")

            # 유찰 → pass.mp3 · 로컬 재경매 로그 문구
            ypg.click("#startBtn")
            wait_state(ypg, "s.current && s.current.name === '선수2'"); ypg.wait_for_timeout(150)
            ypg.click("#closeBtn")
            wait_state(ypg, "s.current === null && s.passed.length === 1"); ypg.wait_for_timeout(250)
            y2 = ypg.evaluate("() => AUCTION_SFX.state()")
            ok(y2["last"] == "pass" and y2["log"][-1]["url"] == "assets/auction/sfx/pass.mp3", "유찰 → pass.mp3 효과음 재생")
            ypg.click('[data-tab="passed"]'); ypg.wait_for_timeout(150)
            ypg.click('#passedListBox .mini-btn')
            wait_state(ypg, "s.current && s.current.name === '선수2'"); ypg.wait_for_timeout(250)
            y3 = ypg.evaluate("""() => ({ hist: AUCTION.state().history.slice(-1)[0],
                logs: [...document.querySelectorAll('#logList .log-i.start .log-t')].map(e => e.textContent) })""")
            ok(y3["hist"]["type"] == "start" and y3["hist"]["reauction"] is True and y3["hist"]["text"] == "유찰 재경매 시작 · 선수2",
               "로컬 재경매 로그: reauction 플래그 + '유찰 재경매 시작 · 선수2'")
            ok(any(t == "유찰 재경매 시작 · 선수2" for t in y3["logs"]), "실시간 피드 목록에도 '유찰 재경매 시작 · 선수2' 표시")

            # 효과음 ↔ BGM 볼륨·음소거·중계 토글 연동
            ypg.evaluate("() => AUCTION_BGM.setVol(50)"); ypg.wait_for_timeout(100)
            ok(abs(ypg.evaluate("() => AUCTION_SFX.state().gain") - 0.45) < 0.001, "BGM 볼륨 50% → 효과음 gain 0.45 (볼륨 연동)")
            ypg.click("#bgmMute"); ypg.wait_for_timeout(120)
            ms = ypg.evaluate("() => { const r = AUCTION_SFX.play('bid'); const s = AUCTION_SFX.state(); return { r: r, gain: s.gain, muted: s.muted, lastPlayed: s.log.slice(-1)[0].played }; }")
            ok(ms["muted"] is True and ms["gain"] == 0 and ms["r"] is False and ms["lastPlayed"] is False, "BGM 음소거 → 효과음 gain 0 · 재생하지 않음")
            ypg.click("#bgmMute"); ypg.wait_for_timeout(100)
            ypg.evaluate("() => { AUCTION_CAST.off(); AUCTION_BGM.pause(); }"); ypg.wait_for_timeout(120)
            offs = ypg.evaluate("() => AUCTION_SFX.state()")
            ok(offs["enabled"] is False and offs["gain"] == 0, "중계·BGM 둘 다 끄면 효과음도 무음(enabled false)")
            ypg.evaluate("() => { AUCTION_CAST.on(); AUCTION_BGM.toggle(); AUCTION_BGM.setVol(60); }"); ypg.wait_for_timeout(150)

            # export JSON — 팀별 초기 예산
            yexp = ypg.evaluate("() => AUCTION.exportJson()")
            ok([t.get("budget") for t in yexp["teams"]] == [2000, 1200, 1500] and yexp["budget"] == 1500, "export JSON: teams[].budget 팀별 초기 예산(2000·1200·1500) · 방 budget 1500")

            # 모바일 390×844 헤더 정리 · 가로 넘침 0
            ypg.set_viewport_size({"width": 390, "height": 844}); ypg.wait_for_timeout(320)
            mob = ypg.evaluate("""() => {
                const hd = document.querySelector('.hd');
                const kids = [...hd.children].filter(el => el.offsetParent !== null && el.getBoundingClientRect().width > 0);
                const centers = kids.map(el => { const r = el.getBoundingClientRect(); return Math.round((r.top + r.height / 2) / 10); });
                const rows = [...new Set(centers)].sort((a, b) => a - b).length;
                return { hdH: Math.round(document.querySelector('header.site-hd').getBoundingClientRect().height), rows: rows,
                  sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                  copyHidden: document.getElementById('hdCopy').offsetParent === null,
                  titleShown: document.getElementById('hdTitle').offsetParent !== null && document.getElementById('hdTitle').textContent.length > 0,
                  chatW: Math.round(document.getElementById('chatInput').getBoundingClientRect().width),
                  chatFormRight: Math.round(document.querySelector('.chat-form').getBoundingClientRect().right),
                  visible: kids.map(el => (el.id || String(el.className)).slice(0, 16)) };
            }""")
            ok(mob["rows"] <= 2, "390×844 헤더 %d줄 (높이 %dpx · %s)" % (mob["rows"], mob["hdH"], ",".join(mob["visible"])))
            ok(mob["sw"] <= mob["cw"] and no_overflow(ypg), "390×844 가로 넘침 0 (%d/%d) · 채팅 입력칸 %dpx" % (mob["sw"], mob["cw"], mob["chatW"]))
            ok(mob["copyHidden"] and mob["titleShown"], "모바일 헤더: 대회명 유지 · 링크 복사 버튼은 헤더에서 숨김(초대 링크 영역)")
            ok(mob["chatW"] > 150 and mob["chatFormRight"] <= 390, "모바일 채팅 입력칸·전송 버튼이 화면 안에 들어옴 (입력칸 %dpx · 폼 우단 %d)" % (mob["chatW"], mob["chatFormRight"]))

            # 종료 → 결과 텍스트도 팀별 초기 예산 기준
            ypg.set_viewport_size({"width": 1280, "height": 900}); ypg.wait_for_timeout(200)
            ypg.click("#finishBtn"); wait_state(ypg, "s.status === 'finished'"); ypg.wait_for_timeout(250)
            yrt = ypg.evaluate("() => document.getElementById('resultText').textContent")
            ok("/ 2,000P" in yrt and "/ 1,200P" in yrt and "/ 1,500P" in yrt, "결과 텍스트: 팀별 초기 예산 기준 (2,000P · 1,200P · 1,500P)")
            ok(len(ysfx) >= 3 and all(st == 200 for st, _ in ysfx) and any(f == "bid.mp3" for _, f in ysfx)
               and any(f == "sold.mp3" for _, f in ysfx) and any(f == "pass.mp3" for _, f in ysfx),
               "효과음 3종 실제 요청 전부 HTTP 200 (%s)" % sorted(set(f for _, f in ysfx)))
            ok(len(yerrs) == 0, "Y 시나리오 콘솔 오류 0 %s" % yerrs[:3])
            ycap.close(); ypg.close(); ctx10.close()

            # ── Z 봇 API 계약 모드 — 채팅 · 팀별 초기 예산 ───────────────
            print("[Z] 봇 API 계약 모드 — 채팅·팀별 initialBudget")
            fake2 = FakeAuctionApi()
            ctx11 = b.new_context(viewport={"width": 1280, "height": 900})
            fake_contract_api(ctx11, fake2)
            zerrs = []

            def zwire(pg):
                pg.on("pageerror", lambda e: zerrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: zerrs.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)

            zpg = ctx11.new_page(); zwire(zpg)
            zpg.goto(url, wait_until="domcontentloaded"); zpg.wait_for_timeout(300)
            zpg.fill("#roomName", "API 채팅·예산 테스트")
            zpg.fill("#budget", "1500")
            zpg.select_option("#bidStep", "10")
            zpg.fill("#timerSec", "60"); zpg.fill("#extendSec", "0")
            zpg.fill("#teamList", "팀A,팀장A,2000\n팀B,팀장B,1200\n팀C,팀장C")
            zpg.fill("#playerList", "선수1,탑,플래티넘\n선수2,정글,다이아몬드")
            zpg.wait_for_timeout(150)
            zpg.click("#createBtn")
            zpg.wait_for_url("**room=**", timeout=10000); zpg.wait_for_timeout(900)
            zinv = zpg.evaluate("() => [...document.querySelectorAll('#inviteBox .link-inp')].map(i => i.value)")
            zcaps = {u.split("team=")[1].split("&")[0]: u for u in zinv if "team=" in u and "cap=" in u}
            zspec_url = [u for u in zinv if "host=" not in u and "team=" not in u][0]
            z0 = zpg.evaluate("""() => ({ mode: AUCTION.app().mode, teams: AUCTION.state().teams.map(t => [t.name, t.budget]),
                cards: [...document.querySelectorAll('#teamBoard .team-card .tc-money small')].map(e => e.textContent) })""")
            ok(z0["mode"] == "api" and z0["teams"] == [["팀A", 2000], ["팀B", 1200], ["팀C", 1500]], "API 스냅샷 initialBudget → 팀별 2000·1200·1500 반영")
            ok(z0["cards"] == ["잔여 / 2,000P", "잔여 / 1,200P", "잔여 / 1,500P"], "API 모드 팀 카드 '잔여 / 팀 초기 예산' 표시")
            zcap = ctx11.new_page(); zwire(zcap); zcap.goto(zcaps["1"], wait_until="domcontentloaded"); zcap.wait_for_timeout(700)
            zspec = ctx11.new_page(); zwire(zspec); zspec.goto(zspec_url, wait_until="domcontentloaded"); zspec.wait_for_timeout(700)

            zpg.fill("#chatInput", "진행자 API 채팅"); zpg.press("#chatInput", "Enter")
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 1 && s.chat[0].role === 'host'; }", timeout=5000)
            zpg.wait_for_timeout(200)
            za = zpg.evaluate("""() => { const li = document.querySelector('#chatList .chat-i'); return { badge: li.querySelector('.chat-badge').textContent,
                bubble: li.querySelector('.chat-bubble').textContent, name: li.querySelector('.chat-name').textContent }; }""")
            ok(za["badge"] == "진행자" and za["name"] == "진행자" and za["bubble"] == "진행자 API 채팅", "API 채팅: 진행자(hostToken) 전송 → 말풍선")
            zcap.fill("#chatInput", "팀B 팀장 API"); zcap.press("#chatInput", "Enter")
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 2; }", timeout=6000)
            zpg.wait_for_timeout(150)
            zb = zpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const tm = li.querySelector('.chat-team');
                return { badge: li.querySelector('.chat-badge').textContent, team: tm ? tm.textContent : '', name: li.querySelector('.chat-name').textContent, bubble: li.querySelector('.chat-bubble').textContent }; }""")
            ok(zb["badge"] == "팀장" and zb["team"] == "팀B" and zb["name"] == "팀장B" and zb["bubble"] == "팀B 팀장 API", "API 채팅: 팀장(captainToken) → 팀명·팀장 배지가 진행자 화면에 동기화")
            zspec.click("#chatNickBtn"); zspec.wait_for_timeout(150); zspec.fill("#chatNick", "관전API"); zspec.press("#chatNick", "Enter"); zspec.wait_for_timeout(200)
            zspec.fill("#chatInput", "관전 API"); zspec.press("#chatInput", "Enter")
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 3; }", timeout=6000)
            zpg.wait_for_timeout(150)
            zc = zpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); return { badge: li.querySelector('.chat-badge').textContent, name: li.querySelector('.chat-name').textContent, bubble: li.querySelector('.chat-bubble').textContent }; }""")
            ok(zc["badge"] == "관전" and zc["name"] == "관전API" and zc["bubble"] == "관전 API", "API 채팅: 관전(닉네임) → 관전 배지·닉네임")
            zspec.fill("#chatInput", "<img src=x onerror=alert(1)>"); zspec.press("#chatInput", "Enter")
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 4; }", timeout=6000)
            zpg.wait_for_timeout(150)
            zx = zpg.evaluate("() => ({ imgs: document.querySelectorAll('#chatList img').length, bubble: [...document.querySelectorAll('#chatList .chat-bubble')].pop().textContent })")
            ok(zx["imgs"] == 0 and "＜img" in zx["bubble"], "API 채팅: 서버가 무해화한 XSS 문자열 → 태그가 아닌 글자")
            fake2.chat_429 = True
            zpg.fill("#chatInput", "빠른 연타"); zpg.press("#chatInput", "Enter"); zpg.wait_for_timeout(500)
            zr = zpg.evaluate("() => ({ msg: document.getElementById('chatMsg').textContent, val: document.getElementById('chatInput').value, n: AUCTION.state().chat.length })")
            ok("너무 빠르게" in zr["msg"] and zr["val"] == "빠른 연타" and zr["n"] == 4, "API 채팅: 429 rate_limited → 안내 문구 · 입력값 복원")
            fake2.chat_429 = False
            zpg.fill("#chatInput", ""); 

            # API 채팅 — 브장신 스티커(화이트리스트 id) · 사진(dataURL ≤ 32KB · WebP) 전송
            zpg.click("#chatStickerBtn"); zpg.wait_for_timeout(200)
            zpg.click('#chatStickerTray .stk-btn[data-sticker="brj_flex"]')
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 5 && s.chat[4].sticker === 'brj_flex'; }", timeout=6000)
            zpg.wait_for_timeout(150)
            zs = zpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const im = li.querySelector('.chat-sticker'); const st = AUCTION.state().chat.slice(-1)[0]; return { sticker: st.sticker, text: st.text, src: im ? im.getAttribute('src') : '', alt: im ? im.getAttribute('alt') : '', w: im ? Math.round(im.getBoundingClientRect().width) : 0 }; }""")
            ok(zs["sticker"] == "brj_flex" and zs["text"] == "" and zs["src"] == "assets/auction/emotes/brj_flex.webp" and zs["alt"] == "플렉스!" and 96 <= zs["w"] <= 112,
               "API 채팅: 스티커 클릭 → POST {sticker: brj_flex} → 말풍선 스티커 %dpx · alt '플렉스!'" % zs["w"])
            ok((fake2.last_chat_body or {}).get("sticker") == "brj_flex" and "hostToken" in (fake2.last_chat_body or {}) and "image" not in (fake2.last_chat_body or {}),
               "API 스티커 요청 본문 = {text: '', sticker: 'brj_flex', hostToken} · 이미지 없음")
            zspec.evaluate("""async () => {
                const c = document.createElement('canvas'); c.width = 900; c.height = 600;
                const g = c.getContext('2d'); g.fillStyle = '#1e293b'; g.fillRect(0, 0, 900, 600); g.fillStyle = '#f59e0b'; g.fillRect(120, 90, 660, 420);
                const blob = await new Promise(res => c.toBlob(res, 'image/png'));
                const dt = new DataTransfer(); dt.items.add(new File([blob], 'p.png', { type: 'image/png' }));
                const inp = document.getElementById('chatPhotoInput'); inp.files = dt.files; inp.dispatchEvent(new Event('change', { bubbles: true }));
            }""")
            zspec.wait_for_function("() => !!document.getElementById('chatAttach') && !!(APP.chatPhoto || '').length", timeout=8000)
            zspec.fill("#chatInput", "사진 첨부"); zspec.click("#chatSendBtn")
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.chat && s.chat.length === 6 && !!(s.chat[5] && s.chat[5].image); }", timeout=6000)
            zpg.wait_for_timeout(150)
            zp = zpg.evaluate("""() => { const li = [...document.querySelectorAll('#chatList .chat-i')].pop(); const im = li.querySelector('.chat-photo'); const st = AUCTION.state().chat.slice(-1)[0]; return { len: (st.image || '').length, prefix: (st.image || '').slice(0, 16), text: st.text, name: st.name, badge: li.querySelector('.chat-badge').textContent, img: !!im, w: im ? Math.round(im.getBoundingClientRect().width) : 0, txt: (li.querySelector('.chat-text') || {}).textContent || '' }; }""")
            ok(zp["len"] > 1000 and zp["len"] <= 32768 and zp["prefix"].startswith("data:image/webp") and (zp["len"] == len((fake2.last_chat_body or {}).get("image") or "")),
               "API 채팅: 관전 사진 압축(dataURL %d자 ≤ 32,768 · WebP) → POST {text, image, name}" % zp["len"])
            ok(zp["img"] and zp["text"] == "사진 첨부" and zp["txt"] == "사진 첨부" and zp["name"] == "관전API" and zp["badge"] == "관전", "API 사진 메시지 → 진행자 화면에 관전API · 사진 · 텍스트 동기화")
            # 서버 스냅샷에 허용 밖 스티커·SVG 이미지가 섞여도 클라이언트가 무시
            fake2.rooms[zpg.evaluate("() => AUCTION.state().roomId")]["chat"][-1]["sticker"] = "brj_evil"; zpg.wait_for_timeout(1400)
            bad_render = zpg.evaluate("""() => [...document.querySelectorAll('#chatList .chat-i')].pop().querySelectorAll('.chat-sticker, svg, script').length""")
            ok(bad_render == 0, "API 스냅샷의 화이트리스트 밖 sticker(brj_evil)는 렌더하지 않음")
            fake2.rooms[zpg.evaluate("() => AUCTION.state().roomId")]["chat"][-1].pop("sticker", None); zpg.wait_for_timeout(100)
            zpg.click("#chatStickerBtn"); zpg.wait_for_timeout(100)

            zpg.click("#startBtn")
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.status === 'live' && s.current; }", timeout=5000)
            zcap.wait_for_timeout(1200)
            zcap.fill("#bidInput", "1210"); zcap.click("#bidBtn"); zcap.wait_for_timeout(600)
            ok("팀 잔여 예산 1,200P" in zcap.evaluate("() => document.getElementById('bidMsg').textContent"), "API 차등 예산: 팀B 1,210P → 409 over_budget(budget 1200) 문구 매핑")
            zcap.fill("#bidInput", "1200"); zcap.click("#bidBtn")
            zpg.wait_for_function("() => { const s = AUCTION.state(); return s && s.highestBid === 1200 && s.highestTeamId === '1'; }", timeout=5000)
            ok(zpg.evaluate("() => document.getElementById('hiBid').textContent") == "1,200P", "API 차등 예산: 팀B 1,200P 입찰 허용")
            ok(len(zerrs) == 0, "Z API 시나리오 콘솔 오류 0 %s" % zerrs[:3])
            zspec.close(); zcap.close(); zpg.close(); ctx11.close()

            # ── P 선수 프로필 카드 · 내부티어 · 자신있는 챔피언 · 다음 매물 즉시 공개 ──
            print("[P] 선수 프로필 카드·내부티어·자신있는 챔피언·다음 매물 즉시 공개")
            pctx = b.new_context(viewport={"width": 1600, "height": 900})
            fake_unready_api(pctx)
            perrs = []

            def pwire(pg):
                pg.on("pageerror", lambda e: perrs.append("pageerror: " + str(e)))
                pg.on("console", lambda m: perrs.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)

            ppg = pctx.new_page(); pwire(ppg)
            ppg.goto(url, wait_until="domcontentloaded"); ppg.wait_for_timeout(250)
            ppg.fill("#roomName", "프로필 테스트"); ppg.fill("#timerSec", "60"); ppg.fill("#extendSec", "0")
            ppg.fill("#teamList", "팀A,팀장A\n팀B,팀장B")
            ppg.fill("#playerList", "\n".join([
                "본명계,미드,마스터,아지르/아리/신드라,미드 주도권 확실,원딜,1上",
                "철벽수호자,탑,다이아몬드,노틸러스,,",
                "번개궁수,원딜,다이아몬드,케이틀린/이즈리얼,후반 캐리,미드",
            ]))
            ppg.click("#createBtn")
            ppg.wait_for_url("**room=**", timeout=10000); ppg.wait_for_timeout(700)
            p0 = ppg.evaluate("""() => {
                const av = document.querySelector('#stage .spot-avatar');
                const img = av ? av.querySelector('img') : null;
                return {
                  name: (document.getElementById('curName') || {}).textContent || '',
                  mode: AUCTION.app().mode, role: AUCTION.app().role,
                  bodyTxt: document.body.textContent,
                  waitChip: (document.getElementById('waitChip') || {}).textContent || '',
                  timerNote: (document.getElementById('timerNote') || {}).textContent || '',
                  hiBid: (document.getElementById('hiBid') || {}).textContent || '',
                  cd: (document.getElementById('cdSec') || {}).textContent || '',
                  tags: (document.querySelector('#stage .spot-tags') || {}).textContent || '',
                  avatarImg: img ? img.getAttribute('src') : '', avatarAlt: img ? img.getAttribute('alt') : '',
                  avatarText: av ? av.textContent.trim() : '',
                  mostsTxt: (document.getElementById('spotMosts') || {}).textContent.replace(/\\s+/g, ' ').trim(),
                  mostN: document.querySelectorAll('#spotMosts .spot-champ').length,
                  tagChamps: document.querySelectorAll('#stage .spot-tags .spot-champ').length,
                  mostNames: [...document.querySelectorAll('#spotMosts .spot-champ')].map(e => e.textContent.trim()),
                  opts: [...document.querySelectorAll('#playerSel option')].map(o => o.value),
                };
            }""")
            ok(p0["mode"] == "local" and p0["role"] == "host", "프로필 시험 방 생성(로컬 데모 진행자)")
            ok(p0["name"] == "본명계" and "다음 매물 대기 중" not in p0["bodyTxt"], "경매 시작 전인데도 다음 매물(본명계) 바로 공개 · '다음 매물 대기 중' 없음")
            ok(p0["waitChip"] == "입찰 대기" and p0["timerNote"] == "입찰 대기" and p0["hiBid"] == "—" and p0["cd"] == "--", "미리보기 상태 칩 '입찰 대기' · 최고 입찰가 — · 타이머 --")
            ok("주 미드" in p0["tags"] and "부 원딜" in p0["tags"] and "마스터" in p0["tags"] and "내부 1上" in p0["tags"], "스포트라이트 배지: 주 미드 · 부 원딜 · 공식 티어 · 내부 1上")
            ok(p0["avatarImg"].endswith("/Azir.png") and p0["avatarAlt"] == "아지르" and p0["avatarText"] == "", "아바타: [본] 이니셜 대신 모스트 1 챔피언(아지르) 초상화 · alt=아지르")
            ok("자신있는 챔피언" in p0["mostsTxt"] and p0["mostN"] == 3 and all(c in p0["mostsTxt"] for c in ("아지르", "아리", "신드라")), "'자신있는 챔피언' 전용 칸: 모스트 3챔프 아이콘+이름")
            ok(p0["tagChamps"] == 0, "배지행의 단일 챔피언 칩 제거 (전용 칸으로 이동)")
            # 드롭다운으로 다른 선수 선택 → 스포트라이트 미리보기·해설 후보가 그 선수로
            ppg.select_option("#playerSel", "1"); ppg.wait_for_timeout(300)
            p1 = ppg.evaluate("""() => ({
                name: (document.getElementById('curName') || {}).textContent || '',
                tags: (document.querySelector('#stage .spot-tags') || {}).textContent || '',
                avatarImg: ((document.querySelector('#stage .spot-avatar img') || {}).getAttribute ? document.querySelector('#stage .spot-avatar img').getAttribute('src') : ''),
                mostsTxt: (document.getElementById('spotMosts') || {}).textContent.replace(/\\s+/g, ' ').trim(),
                mostN: document.querySelectorAll('#spotMosts .spot-champ').length,
                introKey: AUCTION_CAST.state().introKey || '',
            })""")
            ok(p1["name"] == "철벽수호자" and "주 탑" in p1["tags"] and "내부 " not in p1["tags"] and p1["avatarImg"].endswith("/Nautilus.png"), "드롭다운 변경 → 미리보기 철벽수호자 · 주 탑 · 내부티어 없음 · 모스트1 노틸러스 초상화")
            ok(p1["mostN"] == 1 and "노틸러스" in p1["mostsTxt"] and "미등록" not in p1["mostsTxt"], "자신있는 챔피언 1개 등록분만 표시")
            ok("철벽수호자" in p1["introKey"], "해설 후보 소개 키가 화면의 그 선수(철벽수호자)와 일치")
            ppg.select_option("#playerSel", "2"); ppg.wait_for_timeout(300)
            p2 = ppg.evaluate("""() => ({ name: (document.getElementById('curName') || {}).textContent || '',
                tags: (document.querySelector('#stage .spot-tags') || {}).textContent || '',
                mostN: document.querySelectorAll('#spotMosts .spot-champ').length,
                introKey: AUCTION_CAST.state().introKey || '' })""")
            ok(p2["name"] == "번개궁수" and "부 미드" in p2["tags"] and p2["mostN"] == 2 and "번개궁수" in p2["introKey"], "드롭다운 변경 → 번개궁수 · 부 미드 · 자신있는 챔피언 2개 · 해설 일치")
            # 철벽수호자(챔프 없음) → 미등록 안내 확인용으로 본명계로 복귀
            ppg.select_option("#playerSel", "0"); ppg.wait_for_timeout(300)
            # 프로필 카드 오버레이 — 버튼으로 열기
            ppg.click("#profileBtn"); ppg.wait_for_timeout(250)
            pf0 = ppg.evaluate("""() => {
                const m = document.getElementById('profileModal');
                const av = document.querySelector('#profileCard .pf-av');
                const img = av ? av.querySelector('img') : null;
                return { hidden: m.hidden, name: (document.getElementById('pfName') || {}).textContent || '',
                  tags: (document.getElementById('pfTags') || {}).textContent || '',
                  quote: (document.getElementById('pfQuote') || {}).textContent || '',
                  mosts: [...document.querySelectorAll('#pfMosts .pf-champ')].map(e => e.textContent.trim()),
                  mostImgs: document.querySelectorAll('#pfMosts .pf-champ img').length,
                  avatarImg: img ? img.getAttribute('src') : '', avatarText: av ? av.textContent.trim() : '' };
            }""")
            ok(not pf0["hidden"] and pf0["name"] == "본명계" and "주 미드" in pf0["tags"] and "부 원딜" in pf0["tags"] and "마스터" in pf0["tags"] and "내부 1上" in pf0["tags"], "프로필 오버레이: 닉네임·주/부 포지션·공식 티어·내부 티어")
            ok(len(pf0["mosts"]) == 3 and pf0["mostImgs"] == 3 and all(any(c in s for s in pf0["mosts"]) for c in ("아지르", "아리", "신드라")), "프로필: 자신있는 챔피언 3개 아이콘+이름")
            ok("미드 주도권 확실" in pf0["quote"] and pf0["avatarImg"].endswith("/Azir.png") and pf0["avatarText"] == "", "프로필: 한마디 · 모스트 1 챔피언 초상화(이니셜 없음)")
            # 과거 경매 이력 (data/auctions.json — 본명계 제10회 낙찰 기록)
            ppg.wait_for_function("() => document.querySelectorAll('#pfHist li').length > 0", timeout=5000)
            pfh = ppg.evaluate("() => (document.getElementById('pfHist') || {}).textContent || ''")
            ok("제10회 멸망전" in pfh and "낙찰" in pfh and "P" in pfh, "프로필 경매 이력: data/auctions.json 과거 낙찰 기록 표시")
            # 닫기: ESC · X 버튼 · 바깥 클릭
            ppg.keyboard.press("Escape"); ppg.wait_for_timeout(150)
            ok(ppg.evaluate("() => document.getElementById('profileModal').hidden") is True, "프로필 오버레이 ESC 닫기")
            ppg.click("#stage .spot-player.clickable"); ppg.wait_for_timeout(200)
            ok(ppg.evaluate("() => document.getElementById('profileModal').hidden") is False, "선수 이름/아바타 영역 클릭으로 프로필 열기")
            ppg.click("#profileCloseBtn"); ppg.wait_for_timeout(150)
            ok(ppg.evaluate("() => document.getElementById('profileModal').hidden") is True, "프로필 오버레이 X 버튼 닫기")
            ppg.click("#profileBtn"); ppg.wait_for_timeout(200)
            ppg.click("#profileModal", position={"x": 6, "y": 6}); ppg.wait_for_timeout(150)
            ok(ppg.evaluate("() => document.getElementById('profileModal').hidden") is True, "프로필 오버레이 바깥 클릭 닫기")
            # 팀 카드 포지션 슬롯 미포함 규칙 유지 (빈 슬롯 4줄)
            pcards = ppg.evaluate("""() => [...document.querySelectorAll('#teamBoard .team-card')].map(c =>
                ({ empty: c.querySelectorAll('.tc-slot.empty').length, filled: c.querySelectorAll('.tc-slot:not(.empty)').length }))""")
            ok(len(pcards) == 2 and all(c["empty"] == 4 and c["filled"] == 0 for c in pcards), "팀 카드: 포지션 슬롯 없이 빈 슬롯 4줄 유지")
            # 경매 시작 → 타이머 출발 · 진행 중 · 일시정지 [Space] 버튼 여유
            ppg.click("#startBtn")
            wait_state(ppg, "s.status === 'live' && s.current && s.current.name === '본명계'")
            ppg.wait_for_timeout(250)
            live = ppg.evaluate("""() => {
                const b = document.getElementById('pauseBtn');
                const av = document.querySelector('#stage .spot-avatar');
                const img = av ? av.querySelector('img') : null;
                return { curName: document.getElementById('curName').textContent, chip: document.getElementById('statusChip').textContent,
                  note: document.getElementById('timerNote').textContent, waitChip: !!document.getElementById('waitChip'),
                  tags: document.querySelector('#stage .spot-tags').textContent,
                  avatarImg: img ? img.getAttribute('src') : '',
                  mostN: document.querySelectorAll('#spotMosts .spot-champ').length,
                  pauseFit: b ? (b.scrollWidth <= b.clientWidth + 1) : false, pauseH: b ? Math.round(b.getBoundingClientRect().height) : 0,
                  pauseTxt: b ? b.textContent.replace(/\\s+/g, ' ').trim() : '' };
            }""")
            ok(live["curName"] == "본명계" and live["chip"] == "진행 중" and "카운트다운" in live["note"] and not live["waitChip"], "경매 시작 → 진행 중 · 카운트다운 · 입찰 대기 칩 사라짐")
            ok("주 미드" in live["tags"] and "부 원딜" in live["tags"] and "내부 1上" in live["tags"] and live["avatarImg"].endswith("/Azir.png") and live["mostN"] == 3, "진행 중 스포트라이트: 주/부·내부티어·모스트1 초상화·자신있는 챔피언 유지")
            ok(live["pauseFit"] and "일시정지" in live["pauseTxt"] and "[Space]" in live["pauseTxt"] and live["pauseH"] <= 36, "일시정지 [Space] 버튼 1줄에 여유 있게 들어맞음 (넘침 0)")
            # 마감 → 다음 매물 즉시 공개(미리보기 복귀)
            ppg.click("#closeBtn")
            wait_state(ppg, "s.current === null && s.passed.length === 1")
            ppg.wait_for_timeout(200)
            nx = ppg.evaluate("""() => ({ name: document.getElementById('curName').textContent,
                waitChip: (document.getElementById('waitChip') || {}).textContent || '',
                waitChip2: !!document.getElementById('waitChip'),
                timerNote: document.getElementById('timerNote').textContent }) """)
            ok(nx["name"] == "철벽수호자" and nx["waitChip"] == "입찰 대기" and "다음 매물 대기" not in nx["name"], "유찰 마감 뒤 다음 선수(철벽수호자) 바로 공개 · 입찰 대기")
            ok(len([e for e in perrs if "status of 4" not in e]) == 0, "P 프로필 시나리오 콘솔 오류 0 %s" % perrs[:3])
            ok(len(emoji_hits(ppg)) == 0, "P 프로필 화면 이모지 0")
            ppg.close(); pctx.close()

            # ── P2 API 모드 — /tiers 내부티어 · /positions 부포지션 자동 매칭 · 관전 열람 ──
            print("[P2] API 모드 내부티어·부포지션 자동 매칭 · 관전 미리보기/프로필")
            fakeP = FakeAuctionApi()
            fakeP.tiers = [{"tier": "1上", "name": "선수1", "riot": "선수1#KR1"}, {"tier": "2下", "name": "디코닉", "riot": "디코닉#KR2"}]
            fakeP.positions = [{"name": "선수1", "main": "미드", "subs": "정글", "riot": "선수1#KR1"}]
            ctxP2 = b.new_context(viewport={"width": 1280, "height": 900})
            fake_contract_api(ctxP2, fakeP)
            perrs2 = []

            def p2wire(pg):
                pg.on("pageerror", lambda e: perrs2.append("pageerror: " + str(e)))
                pg.on("console", lambda m: perrs2.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)

            apg = ctxP2.new_page(); p2wire(apg)
            apg.goto(url, wait_until="domcontentloaded"); apg.wait_for_timeout(250)
            apg.fill("#roomName", "API 프로필 테스트"); apg.fill("#timerSec", "60"); apg.fill("#extendSec", "0")
            apg.fill("#teamList", "팀A,팀장A\n팀B,팀장B")
            apg.fill("#playerList", "선수1,미드,마스터\n디코닉,서폿,플래티넘")
            apg.click("#createBtn")
            apg.wait_for_url("**room=**", timeout=10000); apg.wait_for_timeout(1200)
            apg.wait_for_function("() => { const el = document.querySelector('#stage .spot-tags .tier.itier'); return !!el; }", timeout=6000)
            pa = apg.evaluate("""() => ({ mode: AUCTION.app().mode, name: document.getElementById('curName').textContent,
                tags: document.querySelector('#stage .spot-tags').textContent,
                waitChip: (document.getElementById('waitChip') || {}).textContent || '', hiBid: document.getElementById('hiBid').textContent }) """)
            ok(pa["mode"] == "api" and pa["name"] == "선수1" and pa["waitChip"] == "입찰 대기" and pa["hiBid"] == "—", "API: 시작 전에도 다음 매물(선수1) 바로 공개 · 입찰 대기")
            ok("주 미드" in pa["tags"] and "부 정글" in pa["tags"] and "내부 1上" in pa["tags"], "API: /tiers 내부티어 1上 · /positions 부포지션 정글 자동 매칭")
            pinv = apg.evaluate("() => [...document.querySelectorAll('#inviteBox .link-inp')].map(i => i.value)")
            pspec_url = [u for u in pinv if "host=" not in u and "team=" not in u][0]
            pspec = ctxP2.new_page(); p2wire(pspec)
            pspec.goto(pspec_url, wait_until="domcontentloaded"); pspec.wait_for_timeout(900)
            ps = pspec.evaluate("""() => ({ role: AUCTION.app().role, name: document.getElementById('curName').textContent,
                waitChip: (document.getElementById('waitChip') || {}).textContent || '',
                tags: document.querySelector('#stage .spot-tags').textContent,
                pfBtn: !!document.getElementById('profileBtn') }) """)
            ok(ps["role"] == "spectator" and ps["name"] == "선수1" and ps["waitChip"] == "입찰 대기" and "내부 1上" in ps["tags"] and "부 정글" in ps["tags"] and ps["pfBtn"], "API 관전 화면: 같은 선수 미리보기 · 내부티어/부포지션 · 프로필 버튼")
            pspec.click("#profileBtn"); pspec.wait_for_timeout(200)
            psv = pspec.evaluate("""() => ({ hidden: document.getElementById('profileModal').hidden, name: (document.getElementById('pfName') || {}).textContent || '',
                tags: (document.getElementById('pfTags') || {}).textContent || '', mosts: document.getElementById('pfMosts').textContent,
                hist: document.querySelectorAll('#pfHist li').length }) """)
            ok(not psv["hidden"] and psv["name"] == "선수1" and "내부 1上" in psv["tags"] and "부 정글" in psv["tags"] and "미등록" in psv["mosts"], "관전 역할도 프로필 오버레이 열람 (챔프 미등록 → 미등록 안내)")
            pspec.keyboard.press("Escape"); pspec.wait_for_timeout(120)
            ok(pspec.evaluate("() => document.getElementById('profileModal').hidden") is True, "관전 프로필 ESC 닫기")
            ok(len(perrs2) == 0, "P2 API 프로필 시나리오 콘솔 오류 0 %s" % perrs2[:3])
            pspec.close(); apg.close(); ctxP2.close()

            # ── P3 대회 참가 신청 — 모스트 3 챔피언 피커 (검색·초성·영문 · 최대 3개 · 해제) ──
            print("[P3] 참가 신청 모스트 3 챔피언 피커")
            ctxP3 = b.new_context(viewport={"width": 1600, "height": 900})
            ft3 = FakeTourneyApi()
            fake_tourney_api(ctxP3, ft3)
            perrs3 = []
            kpg = ctxP3.new_page()
            kpg.on("pageerror", lambda e: perrs3.append("pageerror: " + str(e)))
            kpg.on("console", lambda m: perrs3.append("console: " + m.text) if m.type == "error" else None)
            kpg.goto(url, wait_until="domcontentloaded"); kpg.wait_for_timeout(300)
            kpg.click("#signupOpenBtn"); kpg.wait_for_timeout(700)
            k0 = kpg.evaluate("""() => ({ search: !!document.getElementById('sgChamps'), grid: !!document.getElementById('sgChampGrid'),
                items: document.querySelectorAll('#sgChampGrid .cp-item').length, sel: document.getElementById('sgChampSel').textContent,
                hint: document.getElementById('sgChampHint').textContent }) """)
            ok(k0["search"] and k0["grid"] and k0["items"] >= 60 and "아직 선택한 챔피언" in k0["sel"], "신청 모달: 챔피언 검색 + 아이콘 그리드 피커 (%d종)" % k0["items"])
            kpg.fill("#sgChamps", "ㅇㄹ"); kpg.wait_for_timeout(150)
            k1 = kpg.evaluate("() => [...document.querySelectorAll('#sgChampGrid .cp-item')].map(e => e.getAttribute('data-champ'))")
            ok("아리" in k1, "초성 검색 'ㅇㄹ' → 아리 포함")
            kpg.fill("#sgChamps", "ahri"); kpg.wait_for_timeout(150)
            k2 = kpg.evaluate("() => [...document.querySelectorAll('#sgChampGrid .cp-item')].map(e => e.getAttribute('data-champ'))")
            ok("아리" in k2, "영문 검색 'ahri' → 아리")
            kpg.click('#sgChampGrid .cp-item[data-champ="아리"]'); kpg.wait_for_timeout(150)
            kpg.fill("#sgChamps", "리신"); kpg.wait_for_timeout(150)
            kpg.click('#sgChampGrid .cp-item[data-champ="리 신"]'); kpg.wait_for_timeout(150)
            kpg.fill("#sgChamps", "아지르"); kpg.wait_for_timeout(150)
            kpg.click('#sgChampGrid .cp-item[data-champ="아지르"]'); kpg.wait_for_timeout(150)
            k3 = kpg.evaluate("() => ({ chips: [...document.querySelectorAll('#sgChampSel .cp-chip')].map(e => e.getAttribute('data-champ')), cnt: (document.querySelector('#sgChampSel .cp-count') || {}).textContent || '' })")
            ok(k3["chips"] == ["아리", "리 신", "아지르"] and k3["cnt"] == "3/3", "클릭 선택 3개 칩 표시 (3/3)")
            kpg.fill("#sgChamps", "가렌"); kpg.wait_for_timeout(150)
            kpg.click('#sgChampGrid .cp-item[data-champ="가렌"]'); kpg.wait_for_timeout(150)
            k4 = kpg.evaluate("() => ({ chips: document.querySelectorAll('#sgChampSel .cp-chip').length, hint: document.getElementById('sgChampHint').textContent })")
            ok(k4["chips"] == 3 and "최대 3개" in k4["hint"], "4번째 선택은 막힘 · 최대 3개 안내")
            kpg.click('#sgChampSel .cp-chip[data-champ="아지르"] .cp-x'); kpg.wait_for_timeout(150)
            k5 = kpg.evaluate("() => [...document.querySelectorAll('#sgChampSel .cp-chip')].map(e => e.getAttribute('data-champ'))")
            ok(k5 == ["아리", "리 신"], "선택한 칩의 해제(×) 버튼 동작")
            kpg.fill("#sgNick", "피커신청자"); kpg.select_option("#sgMainPos", "미드")
            kpg.fill("#sgChamps", "아지르"); kpg.wait_for_timeout(120)
            kpg.click('#sgChampGrid .cp-item[data-champ="아지르"]'); kpg.wait_for_timeout(150)
            kpg.click("#sgSubmitBtn")
            kpg.wait_for_function("() => { const s = AUCTION_SIGNUP.state(); return s.data && s.data.entries.length === 1 && s.msg; }", timeout=5000)
            kpg.wait_for_timeout(200)
            ent = kpg.evaluate("() => AUCTION_SIGNUP.state().data.entries[0]")
            ok(ent.get("nickname") == "피커신청자" and ent.get("mostChamps") == ["아리", "리 신", "아지르"], "피커로 고른 3개가 mostChamps 배열로 참가 신청 전송")
            ok(len(perrs3) == 0 and len(emoji_hits(kpg)) == 0, "P3 피커 시나리오 콘솔 오류 0 · 이모지 0 %s" % perrs3[:3])
            kpg.close(); ctxP3.close()

            b.close()
    finally:
        srv.shutdown()

    print("ALL PASS" if not fails else "FAIL %d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
