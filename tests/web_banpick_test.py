# -*- coding: utf-8 -*-
"""🎮 밴픽 시뮬레이터(banpick.html) 시험 — `python3 tests/web_banpick_test.py`

  A 첫 화면 — DDragon 챔피언 173명 · 패치 칩 · UI 이모지 0 · 3열(블루·가운데·레드) 배치 · 1280 가로 넘침 0
  B 타이머 — 로드하면 30초부터 줄어든다 · 일시정지하면 멈춘다 · 리셋하면 0:30 · 끄고 켜기
  C 20턴 순서 — 1차 밴 B-R-B-R-B-R · 1차 픽 B-R-R-B-B-R · 2차 밴 R-B-R-B · 2차 픽 R-B-B-R
                + 현재 턴 슬롯 하이라이트 · 완료 시 결과 카드(요약·세트 기록) · 결과 텍스트 이모지 0
  D 되돌리기·초기화 — 되돌리면 마지막 픽이 빠지고 결과 카드가 닫힌다 · 초기화는 현재 세트를 비운다
  E 하드 피어리스 Bo3 — 세트 승리 기록 → 다음 세트에서 이전 세트 픽 10명 잠금(회색·재선택 불가) · 밴은 초기화
                        · 2세트 뒤 20명 잠금 · 2승이면 시리즈 종료
  F 공유 링크 — 해시에 상태를 압축해 담고, 그 주소를 새로 열면 모드·팀·스코어·세트·픽·잠금이 그대로 복원된다
  G 자유 배치 — 타이머 숨김 · 빈 칸을 고르고 챔피언을 클릭해 배치 · 채운 칸을 누르면 비워진다
  H 검색·라인 필터 — '아트'·초성 'ㅇㅌㄹㅅ' 로 아트록스 · 정글 필터 49명
  I DDragon 폴백 — 외부 요청을 막아도 내장 목록으로 173명 동작(콘솔 오류 0)
  J 모바일 390 — 첫 화면·진행 중·완료 모두 가로 넘침 0
  K 시네마틱 컷인 — BAN(아레나 석판 봉인: 대각선 베벨 와이프·스톤 모노톤·ARENA SEAL 리본·BANNED·금장 X자 균열 씰·1.3~1.6초 자동 닫힘·클릭 즉시 닫힘)
                · PICK(챔피언십 스포트라이트: 에너지 도어 셔터·풀컬러 줌인·골드 쉬머·골드 플레이트 리본·팀 색 테두리·역할군 칩)
                · 화려함 레이어 — CSS 3D 스프링 등장(perspective·rotateX/Y) + 화면 셰이크 + 방사형 빛줄기(conic) + Canvas 2D(충격파 링·파티클) + 대각선 슬래시·플래시 + 짧은 임팩트 합성음(사운드 ON·커스텀 슬롯 없을 때만) · 닫힘 시 rAF 취소·캔버스 clear
                · 연출 ON/OFF 토글(localStorage) · prefers-reduced-motion이면 Canvas·셰이크·컷인 생략 · 오디오 참조는 내장 BGM 2곡뿐
  L HUD — 턴 표시줄 캡션·강조색 · 20턴 타임라인(썸네일·현재 칸) · SELECTED CHAMPION 프리뷰·확정 버튼 · 밴 없음(건너뛰기·해시 보존)
  M 방 만들기(로비) — 규칙·Bo1/3/5·타이머 → 바로 시작 · #room 주소
  N 레이아웃 — 1280×800 · 1600×900 한 화면 · 390 컷인/로비 가로 넘침 0 · 이모지 0 · 콘솔 오류 0 · BGM 바 화면 안
  O BGM 플레이어 — 상단 HUD 내장(이전·재생/일시정지·다음·곡명·볼륨·음소거·인라인 SVG·이모지 0) · 기본 준비 상태
                · 재생/트랙/볼륨 localStorage 저장 · 곡 끝 → 다음 곡 루프 · PICK 2 진입 시 재생 중이면 Final Lock 자동 전환
                · 일시정지 상태면 방해 금지 · 새로고침 복원
  P 3인 중계석 — HUD '중계' 토글(인라인 SVG·이모지 0·sqgg_bp_cast 저장) · manifest 127개(범용 60·시그니처 6·마무리 13·역할군 24·부스 24)
                · 캐시버스터 CAST_VER '20270102_449' — manifest.json?v=·해설 mp3 ?v= 요청 (data: URL 은 그대로)
                · open/ban1/pick1/ban2/pick2/last/noban/urgent/fearless/done 상황 매칭 · 같은 멘트 연속 중복 0
                · 시그니처 콜(파도+르블랑·노을+아리·바람+리신/징크스) 우선 재생 · BGM 자동 덕킹 35% → 종료 후 원복
                · 효과음 교체 슬롯(HEAD 200 → mp3 재생 / 미설정·404 → 무음 폴백, 기본 요청 0건) · 1280·1600·390 레이아웃
  Q 기본값 ON — 저장값 없음 첫 접속에서 중계 ON·BGM ON · 명시적 "0" 저장 시 OFF 유지
                · 자동재생 차단(NotAllowedError) 시 토글 UI ON 유지 + 첫 pointerdown/keydown 제스처에서 unlock·재생
  R LCK 3단 마무리 중계 — done → Step1 캐스터 질문(ari) → Step2 해설자 조합 분석(hee/gyeoul) → Step3 세트 개시(ari)
                · 블루/레드 10픽 역할군·구도 태그 점수화(poke/engage/scale/early/teamfight/balance) · Step1 해설자 호명 = Step2 화자
                · 세트 번호별 close_start_s1~s5 · BGM 덕킹 35% → 복귀 · 실제 mp3 요청·재생
  S 봇 실시간 해설 프록시 — 20턴 완료(done)·중계 ON 이면 POST /banpick/commentary (JSON · 20초 타임아웃)
                · 페이로드(팀명·세트·analyst=closePlan 기준·픽·밴·mode:close) · 성공(template+fish·llm+fish) 시
                  data:audio/mpeg 로 ari → analyst → ari 3단 재생 + 완료 카드 자막(LIVE → 줄별 활성 → END) + BGM 35% 덕킹→복원
                · template_only·429·세그먼트 누락·타임아웃·지연 응답(되돌리기) → 조용히 로컬 0원 3단 마무리 폴백 (토스트·스크립트 오류 0)
  T 역할군별 LCK 해설 — 각 밴·픽 턴에 선택한 챔피언의 DDragon tags → 6역할(탱커·전사·암살자·메이지·원딜·서포터) 매칭
                · 픽 = pick_{role}_1~3 (직전 클립·연속 같은 화자 회피, 시그니처 콜 우선) · 밴 = ban_{role} (연속 동일 클립은 일반 밴 풀 폴백)
                · manifest kind role_pick 18·role_ban 6 · window.BANPICK.cast.lastRole/roleOf/rolePools 디버그 노출
                · '멸' + '망전' 문자열 0건 (banpick.html·manifest.json·이 테스트) · ari_open_02 = '오늘의 밴픽 무대...' 재생성
  U SQUAD.GG 오리지널 아트 시스템 — 해커 슬래시 라벨 0건(화면 글자·소스) · 구 네온/글리치 컷인 잔재 0건
                · 헥스텍 골드 × 사파이어 × 크림슨 팔레트 · 사선 챔퍼드 팀 플레이트 · 골드 이중 림 호버 리프트
                · 골드 프레임 결과 카드 + LIVE COMMENTARY 자막 카드
  V 5인 로스터 + 매 턴 실시간 해설(mode:turn) — 팀 헤더 '로스터 설정' → 골드 프레임 모달(블루·레드 × 탑·정글·미드·원딜·서폿)
                · data/auctions.json 파싱(닉네임·주포지션 자동완성 datalist) · 직접 입력 · 이름 입력 시 저장된 모스트/시그니처 자동 매핑
                · 수동 모스트 챔피언 선택 UI 없음 (.rmost 0개) — 내부 champs 데이터 자동 매핑만 유지
                · 보드 픽 슬롯 아래 선수명 · 진영 스왑 · 공유 링크(#b=) 직렬화 · fetch 실패 직접 입력 폴백 · 이모지 0
                · 밴/픽 확정마다 POST /banpick/commentary mode:turn (playerName·isSignature·remainingMost·mostRole·recentChampions·speaker)
                · 5인 전체 로스터 teamRoster·opponentRoster 배열 {slot,name,pos,champs,isSlotOwner} (해당 팀/상대 팀 · 픽 슬롯 주인 표시)
                · 조합 맥락 4배열 allyPicks·enemyPicks·allyBans·enemyBans (현재 챔피언 적용 직전 tiBefore 기준 · 최대 5개 · 팀별 분리)
                · 로컬 폴백 호명 — 픽 슬롯 주인 고정이 아니라 5인 중 해당 챔피언 champs 보유자(또는 주포지션 일치자) 우선
                · 연속 동일 화자 회피 · 1줄 LIVE COMMENTARY 티커(화자 배지+실제 멘트) · 4.5초 AbortController 타임아웃 → 로컬 127개 폴백
                · template_only·오류 폴백 · 중계 OFF 요청 0 · 20턴 완료 → close 3단 마무리 · 1600×900·1280×800 한 화면 · 390 가로 넘침 0
  W 최종 배치(스왑) 단계 — 10인 슬롯 탑·정글·미드·원딜·서폿 고정 + 선수 닉네임(미입력 시 빈 값 · 메인 텍스트에 포지션 텍스트 중복 없음)
                · 20턴 완료 후 스왑 단계(안내 배너·블루/레드 배치 완료·전체 배치 완료·최종 리포트는 확정 전 숨김)
                · 실제 드래그앤드롭 같은 팀 내 챔피언 교환(닉네임 고정·챔피언만 이동·투명도/골드 점선/플래시) · 타 팀 드래그 차단
                · 탭-탭 교환(모바일 390) · 팀별 완료/수정 토글 · 배치 확정 후 [블루 선수·챔프] vs [레드 챔프·선수] 최종 리포트
                · 복사 텍스트 라인 — 선수명: 챔피언 · 공유 링크 스왑·확정 상태 복원 · 1600×900·1280×800·390 넘침 0 · 이모지 0
  X 방송 부스 중계 — 무음 잡담(idle 9)·호버(hover 6)·페이즈 브리지(phase_* 3×3) 24클립 · manifest 127개 · CAST_VER '20270102_449'
                · 카테고리별 No-Repeat 링버퍼(최근 Math.min(5, len-1)개 재선택 금지 · 직전 화자와 다른 화자 우선) · 호버 14초 글로벌 쿨다운
                · 페이즈 전환 브리지(6→7·12→13·16→17) 캐스터 아리 선행 → 해설 받아침 순차 큐 · 무음 필러 7~11초 예약/발동 · pause·초기화·OFF·swap 진입 취소 · urgent 10초 구간 회피
                · 자막 화자 역할 배지 — 캐스터 · 아리(골드) / 해설 · 희(스카이) / 해설 · 겨울(민트) — turn 티커 + close 자막 · 이모지 0
  Y 사용자 커스텀 밴/픽 효과음 4종 — assets/banpick/sfx/{ban,pick,ban3,pick3}.mp3 (?v=CAST_VER 캐시버스터 · preload)
                · 1차 밴 ban×6 → 1차 픽 pick×6 → 2차 밴 ban3×4 → 2차 픽 pick3×4 (실제 20턴 재생 확인) · 볼륨 0.6
                · 사운드 토글 — 음소거 ON·BGM 일시정지면 재생 차단, ON 일 때만 재생 · Web Audio 합성 0건
  AA 확정 화면 LCK 결승 5단 스플래시 배너 — 확정 화면에서 LIVE COMMENTARY 표기 0건 · 팀명+밴 5장 미니 스트립
                · 블루 5단 | VS | 레드 5단 2열 × 5줄(배너 높이 110~135px) · 챔피언 풀-와이드 스플래시(splash/{ChampId}_0.jpg, cover 50% 20%)
                · 큰 선수 닉네임 + 작은 챔피언명 + 포지션 배지 · 스왑 후 확정 매치업 반영 · 스플래시 실패 시 초상화 폴백
                · 하단 텍스트 복사·공유 링크 복사·다시하기·배치 수정·닫기(다시 열기) · 중계 자막은 확정 화면에서 숨김
                · 모바일 390 — 블루 5단 → 레드 5단 세로 적층 · 가로 넘침 0
  AC 로비 가드 — 방 만들기 로비(방 생성 전)에서는 해설·부스 잡담(idle)·hover·BGM·타이머 재생 0건 (제스처·대기·직접 호출도 차단)
                · 혼자 연습 시작 순간부터 open 해설·BGM·타이머 가동 · 방 만들기로 돌아가면 즉시 정지(설정 저장값 유지) · 이어서 진행 시 재개
                · 온라인 방 — 방 만든 직후(로비)·방장 시작 전(started:false) 초대 화면은 조용, started:true 수신 뒤 양쪽 가동
  AD 진행 중인 밴픽 목록 — 로비 '진행 중인 밴픽' 섹션 · 빈 상태 안내('지금 진행 중인 밴픽이 없어요') · 새로고침 · 12초 폴링(로비·탭 보일 때만)
                · '라이브 방 목록에 공개' 토글 UI 없음(항상 공개 · public:true) · 방 생성 → 목록 자동 노출(대기 → LIVE · 팀명 vs · 단계)
                · 로비 정리 — 방 만들기 안내문구 삭제 · 디스코드 로그인 안내문구 삭제 · 최하단 버튼 2개 설명 없음 · 노밴룰 기본 ON
                · 다른 창에서 [관전하기] 1클릭 → ?room=CODE&role=watch 관전 진입(코드·링크 불필요 · 팀장 키 미노출 · 읽기 전용) · 로비 무음 유지 · 390 가로 넘침 0
  AF-8 노밴 컷인 연출·해설 — NO-BAN PROTECT 황금 방패 배지 컷인(세로 로딩 일러스트 308×560 얼굴 중심 · 상단 팀 배지 · 하단 컴팩트 방패 배지 · 1밴페이즈 밴 금지 · 2초 · 페이드아웃 · 황금 마법진 Canvas 2D + 3D 등장)
                · X = NO-BAN PASS · X / 노밴 미사용 미니 배너 · 연출 OFF 시 컷인 없이 즉시 진행
                · action:"noban" 해설 페이로드(mode:turn · champion · turnNumber 1/2 · team/opponent · 5인 로스터) · 봇 실패 시 로컬 폴백 멘트 순차 큐(1밴 해설이 끊지 않음)
                · 온라인 방 상대 공개도 1회만 재생(중복 방지 키) · 1600×900 스크린샷 눈 검증
"""
import base64
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGE = "/banpick.html"
TURN_SEC = 30

EXPECT_SEQ = [
    "blue:ban:0", "red:ban:0", "blue:ban:1", "red:ban:1", "blue:ban:2", "red:ban:2",
    "blue:pick:0", "red:pick:0", "red:pick:1", "blue:pick:1", "blue:pick:2", "red:pick:2",
    "red:ban:3", "blue:ban:3", "red:ban:4", "blue:ban:4",
    "red:pick:3", "blue:pick:3", "blue:pick:4", "red:pick:4",
]
EMO_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u2300-\u23FF\u2190-\u21FF\u2139]")

STATE_JS = """() => {
  const tiles = [...document.querySelectorAll('#champGrid .champ')];
  return {
    locked: tiles.filter(t => t.classList.contains('locked')).map(t => t.dataset.champ),
    used: tiles.filter(t => t.classList.contains('used')).map(t => t.dataset.champ),
    avail: tiles.filter(t => !t.classList.contains('locked') && !t.classList.contains('used') && !t.classList.contains('hide')).map(t => t.dataset.champ),
    active: [...document.querySelectorAll('.slot.active')].map(s => s.dataset.side + ':' + s.dataset.type + ':' + s.dataset.idx),
    phase: document.querySelector('#phaseLabel').textContent.trim(),
    turn: document.querySelector('#turnLabel').textContent.trim(),
    now: document.querySelector('#turnNow').textContent.trim(),
    resultHidden: document.querySelector('#resultCard').hidden,
    text: document.querySelector('#resultText').textContent,
    score: [document.querySelector('#blueScore').textContent, document.querySelector('#redScore').textContent],
    lockNote: document.querySelector('#blueLockNote').textContent,
    bansFilled: document.querySelectorAll('.slot.ban.filled').length,
    picksFilled: document.querySelectorAll('.slot.pick.filled').length,
    timerTxt: document.querySelector('#timerTxt').textContent,
    timerBoxHidden: document.querySelector('#timerBox').hidden,
    swapHidden: document.querySelector('#swapBar').hidden,
    swapBanner: document.querySelector('#swapBanner').textContent.trim(),
    swapPhase: BANPICK.placement.phase(),
    resTitle: document.querySelector('#resTitle').textContent,
  };
}"""

EMO_JS = """() => {
  const re = /[\\u{1F000}-\\u{1FAFF}\\u{2300}-\\u{23FF}\\u{2600}-\\u{27BF}\\u{2B00}-\\u{2BFF}\\u{FE0F}\\u{200D}\\u{2139}\\u{2190}-\\u{21FF}]/gu;
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; while (n = w.nextNode()) { if (n.parentElement && /SCRIPT|STYLE/.test(n.parentElement.tagName)) continue; const m = (n.nodeValue || '').match(re); if (m) out.push(n.nodeValue.trim().slice(0, 20)); }
  const t = (document.title || '').match(re); if (t) out.push('TITLE:' + document.title);
  return out;
}"""

fails = []
SHOT_DIR = os.environ.get("BANPICK_SHOT_DIR", "")


def shot(pg, name):
    if not SHOT_DIR:
        return
    try:
        os.makedirs(SHOT_DIR, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print("  (shot failed: %s)" % e)


def ok(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


class QuietHandler(SimpleHTTPRequestHandler):
    # 봇 실시간 해설 프록시(POST /banpick/commentary) 시험용 목 — 기본은 template_only(로컬 폴백)
    commentary_cfg = {"status": 200, "body": {"ok": True, "source": "template_only", "segments": []}, "delay": 0.0, "router": None}
    commentary_reqs = []

    def log_message(self, *a):
        pass

    # 밴픽 온라인 방 목 API(/__bp/banpick/* · /__bp/api/voice/channels) — 봇 서버 규칙을 그대로 흉내 낸다
    bp_api = {"rooms": {}, "voice": {"ok": True, "channels": []}, "calls": 0, "seq": 0, "listCalls": 0, "failList": False, "tiers": [], "positions": []}

    def _bp_send(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/__bp/api/voice/channels":
            QuietHandler.bp_api["calls"] += 1
            return self._bp_send(200, QuietHandler.bp_api["voice"])
        if path == "/__bp/tiers":
            # 봇 공개 내부티어 명단(/tiers) — 기본 빈 목록 · 시험에서 entries 를 채워 넣는다
            return self._bp_send(200, {"entries": QuietHandler.bp_api.get("tiers", [])})
        if path == "/__bp/positions":
            # 봇 공개 디스코드 기준 주포지션·부포지션 명단(/positions)
            return self._bp_send(200, {"entries": QuietHandler.bp_api.get("positions", [])})
        if path == "/__bp/banpick/rooms":
            # 봇 GET /banpick/rooms 규칙 — 공개 방만 · 화이트리스트 필드 · 토큰/해시/enc 없음 · 최신순
            QuietHandler.bp_api["listCalls"] = QuietHandler.bp_api.get("listCalls", 0) + 1
            if QuietHandler.bp_api.get("failList"):
                return self._bp_send(500, {"ok": False, "code": "error"})
            out = []
            for r in QuietHandler.bp_api["rooms"].values():
                if not r.get("isPublic", True):
                    continue
                p = r["pub"]
                out.append(r["listItem"]())
            out.sort(key=lambda x: -x["updatedAt"])
            return self._bp_send(200, {"ok": True, "rooms": out})
        if path.startswith("/__bp/banpick/room/"):
            code = path.rsplit("/", 1)[-1].upper()
            r = QuietHandler.bp_api["rooms"].get(code)
            if not r:
                return self._bp_send(404, {"ok": False, "code": "no_room"})
            return self._bp_send(200, dict(r["pub"]))
        return super().do_GET()

    def do_POST(self):
        ln = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(ln) if ln else b""
        path = self.path.split("?")[0]
        if path.startswith("/__bp/banpick/room"):
            try:
                b = json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                b = {}
            rooms = QuietHandler.bp_api["rooms"]
            if path == "/__bp/banpick/room":
                QuietHandler.bp_api["seq"] += 1
                code = "TST%03d" % QuietHandler.bp_api["seq"]
                now_ms = int(time.time() * 1000)
                room = {"code": code, "hostKey": "H" + code, "blueKey": "B" + code, "redKey": "R" + code,
                        "isPublic": not (b.get("public") is False or b.get("public") in (0, "false", "0")),
                        "blueName": str(b.get("blueName") or "")[:20], "redName": str(b.get("redName") or "")[:20], "title": str(b.get("title") or "")[:48],
                        "blueCaptain": str(b.get("blueCaptain") or "")[:20], "redCaptain": str(b.get("redCaptain") or "")[:20],
                        "pub": {"ok": True, "roomId": code, "ver": 0, "enc": b.get("enc", ""), "pending": b.get("pending", ""),
                                "ti": int(b.get("ti") or 0), "kind": b.get("kind", "ban"), "side": b.get("side", "blue"),
                                "started": False, "swapped": False, "blueReady": False, "redReady": False,
                                "blueName": str(b.get("blueName") or "")[:20], "redName": str(b.get("redName") or "")[:20],
                                "blueCaptain": str(b.get("blueCaptain") or "")[:20], "redCaptain": str(b.get("redCaptain") or "")[:20],
                                "updatedAt": now_ms, "createdAt": now_ms}}
                def _list_item(r=room):
                    p = r["pub"]
                    ti, kind, started = int(p.get("ti") or 0), p.get("kind") or "", bool(p.get("started"))
                    phase = ("end" if kind == "end" else "swap" if kind == "swap" else "waiting" if not started
                             else "ban1" if ti < 6 else "pick1" if ti < 12 else "ban2" if ti < 16 else "pick2" if ti < 20 else "end")
                    bc = r.get("blueCaptain") or r.get("blueName") or "블루팀"
                    rc = r.get("redCaptain") or r.get("redName") or "레드팀"
                    return {"code": r["code"], "title": r["title"] or (bc + " vs " + rc),
                            "blueName": r["blueName"], "redName": r["redName"], "blueCaptain": bc, "redCaptain": rc,
                            "swapped": bool(p.get("swapped")), "readyCount": (1 if p.get("blueReady") else 0) + (1 if p.get("redReady") else 0),
                            "started": started, "phase": phase,
                            "ti": ti, "kind": kind, "side": p.get("side", ""), "updatedAt": p.get("updatedAt", 0), "createdAt": p.get("createdAt", 0)}
                room["listItem"] = _list_item
                rooms[code] = room
                out = dict(room["pub"])
                out.update({"hostKey": room["hostKey"], "blueKey": room["blueKey"], "redKey": room["redKey"]})
                return self._bp_send(200, out)
            if path.endswith("/ready"):
                code = path.split("/")[-2].upper()
                r = rooms.get(code)
                if not r:
                    return self._bp_send(404, {"ok": False, "code": "no_room"})
                key = b.get("key") or ""
                role = "host" if key == r["hostKey"] else ("blue" if key == r["blueKey"] else ("red" if key == r["redKey"] else ""))
                if not role:
                    return self._bp_send(403, {"ok": False, "code": "bad_key"})
                pub = r["pub"]
                if b.get("reset"):
                    if role != "host":
                        return self._bp_send(403, {"ok": False, "code": "host_only"})
                    pub["blueReady"] = False; pub["redReady"] = False; pub["started"] = False
                    pub["ver"] += 1
                    out = dict(pub); out["role"] = role
                    return self._bp_send(200, out)
                if role not in ("blue", "red"):
                    return self._bp_send(403, {"ok": False, "code": "captain_only"})
                want = True if b.get("ready", True) is None else bool(b.get("ready"))
                if role == "blue":
                    pub["blueReady"] = want
                else:
                    pub["redReady"] = want
                pub["ver"] += 1
                if pub["blueReady"] and pub["redReady"]:
                    pub["started"] = True
                pub["updatedAt"] = int(time.time() * 1000)
                out = dict(pub); out["role"] = role; out["side"] = role
                return self._bp_send(200, out)
            if path.endswith("/swap"):
                code = path.split("/")[-2].upper()
                r = rooms.get(code)
                if not r:
                    return self._bp_send(404, {"ok": False, "code": "no_room"})
                key = b.get("key") or ""
                role = "host" if key == r["hostKey"] else ("blue" if key == r["blueKey"] else ("red" if key == r["redKey"] else ""))
                if not role:
                    return self._bp_send(403, {"ok": False, "code": "bad_key"})
                if role != "host":
                    return self._bp_send(403, {"ok": False, "code": "host_only"})
                r["blueKey"], r["redKey"] = r["redKey"], r["blueKey"]
                r["blueName"], r["redName"] = r["redName"], r["blueName"]
                r["blueCaptain"], r["redCaptain"] = r["redCaptain"], r["blueCaptain"]
                pub = r["pub"]
                pub["swapped"] = not pub.get("swapped", False)
                pub["blueReady"] = False; pub["redReady"] = False; pub["started"] = False
                pub["blueName"], pub["redName"] = r["blueName"], r["redName"]
                pub["blueCaptain"], pub["redCaptain"] = r["blueCaptain"], r["redCaptain"]
                pub["ver"] += 1
                pub["updatedAt"] = int(time.time() * 1000)
                out = dict(pub); out["role"] = role
                return self._bp_send(200, out)
            if path.endswith("/state"):
                code = path.split("/")[-2].upper()
                r = rooms.get(code)
                if not r:
                    return self._bp_send(404, {"ok": False, "code": "no_room"})
                key = b.get("key") or ""
                role = "host" if key == r["hostKey"] else ("blue" if key == r["blueKey"] else ("red" if key == r["redKey"] else ""))
                if not role:
                    return self._bp_send(403, {"ok": False, "code": "bad_key"})
                pub = r["pub"]
                ti = int(b.get("ti") or 0)
                if role in ("blue", "red"):
                    if ti < pub["ti"]:
                        return self._bp_send(409, {"ok": False, "code": "stale_turn", "state": dict(pub)})
                    if pub["kind"] in ("ban", "pick") and pub["side"] in ("blue", "red") and pub["side"] != role:
                        return self._bp_send(403, {"ok": False, "code": "not_your_turn", "state": dict(pub)})
                if not pub.get("started") and not (pub.get("blueReady") and pub.get("redReady")) and ti > 0:
                    return self._bp_send(409, {"ok": False, "code": "not_ready", "state": dict(pub)})
                pub.update({"enc": b.get("enc", ""), "pending": b.get("pending", ""), "ti": ti, "kind": b.get("kind", ""), "side": b.get("side", "")})
                for k in ("blueName", "redName", "blueCaptain", "redCaptain", "title"):
                    if k in b:
                        r[k] = str(b.get(k) or "")[: 48 if k == "title" else 20]
                        if k != "title":
                            pub[k] = r[k]
                if pub.get("blueReady") and pub.get("redReady"):
                    pub["started"] = True
                pub["ver"] += 1
                pub["updatedAt"] = int(time.time() * 1000)
                out = dict(pub)
                out["role"] = role
                return self._bp_send(200, out)
            return self._bp_send(404, {"ok": False, "code": "not_found"})
        if path != "/__bp_commentary":
            self.send_error(404)
            return
        QuietHandler.commentary_reqs.append({
            "raw": raw.decode("utf-8", "replace"),
            "content_type": self.headers.get("Content-Type", ""),
            "method": "POST",
        })
        cfg = QuietHandler.commentary_cfg
        if cfg.get("delay"):
            time.sleep(float(cfg["delay"]))
        body = cfg.get("body")
        status = int(cfg.get("status", 200))
        router = cfg.get("router")
        if callable(router):
            try:
                reqj = json.loads(raw.decode("utf-8", "replace") or "{}")
            except Exception:
                reqj = {}
            try:
                r = router(reqj)
            except Exception:
                r = None
            if r is not None:
                status, body = r
        data = json.dumps(body if body is not None else {"ok": False}).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception:
            pass

    def send_head(self):
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d+)-(\d*)", rng)
            path = self.translate_path(self.path)
            if m and os.path.isfile(path):
                size = os.path.getsize(path)
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
                end = min(end, size - 1)
                if start <= end:
                    f = open(path, "rb")
                    f.seek(start)
                    self.send_response(206)
                    self.send_header("Content-Type", self.guess_type(path))
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
                    self.send_header("Content-Length", str(end - start + 1))
                    self.end_headers()
                    self._range = (start, end)
                    return f
        return super().send_head()

    def copyfile(self, src, dst):
        rng = getattr(self, "_range", None)
        if rng:
            start, end = rng
            dst.write(src.read(end - start + 1))
            del self._range
            return
        super().copyfile(src, dst)


def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


COMMENTARY_INIT = "window.BANPICK_COMMENTARY_URL = '/__bp_commentary';"
DEFAULT_CFG = {"status": 200, "body": {"ok": True, "source": "template_only", "segments": []}, "delay": 0.0, "router": None}


def new_ctx(b, **kw):
    """모든 컨텍스트 공통 — 실시간 해설 프록시·밴픽 방 API 는 시험용 목으로 보낸다."""
    ctx = b.new_context(**kw)
    ctx.add_init_script(COMMENTARY_INIT + " window.BANPICK_API_URL = location.origin + '/__bp';")
    return ctx


def commentary_cfg(status=200, body=None, delay=0.0, router=None):
    QuietHandler.commentary_cfg = {"status": status, "body": body, "delay": delay, "router": router}


def commentary_reset():
    QuietHandler.commentary_cfg = dict(DEFAULT_CFG)
    del QuietHandler.commentary_reqs[:]


def turn_body(req, text=None, voice="hee_pick1_01.mp3"):
    """mode:turn 응답 목 — 요청의 speaker·champion·playerName 을 그대로 반영한 1세그먼트."""
    spk = req.get("speaker") or "hee"
    txt = text if text is not None else ("실시간 해설 — " + str(req.get("champion") or "") + (" · " + str(req.get("playerName")) if req.get("playerName") else ""))
    return 200, {"ok": True, "source": "llm+fish", "segments": [
        {"speaker": spk, "text": txt, "audio_b64": voice_b64(voice), "mime": "audio/mpeg"}]}


def turn_reqs():
    out = []
    for r in QuietHandler.commentary_reqs:
        try:
            j = json.loads(r["raw"])
        except Exception:
            j = {}
        if j.get("mode") == "turn":
            out.append(j)
    return out


def close_reqs():
    out = []
    for r in QuietHandler.commentary_reqs:
        try:
            j = json.loads(r["raw"])
        except Exception:
            j = {}
        if j.get("mode") == "close":
            out.append(j)
    return out


def voice_b64(name):
    with open(os.path.join(ROOT, "assets", "banpick", "voice", name), "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def fish_body(source, texts, analyst, files=("close_ask_hee.mp3", "close_comp_poke.mp3", "close_start_s1.mp3")):
    spk = ["ari", analyst, "ari"]
    return {"ok": True, "source": source, "segments": [
        {"speaker": spk[i], "text": texts[i], "audio_b64": voice_b64(files[i]), "mime": "audio/mpeg"} for i in range(3)
    ]}


SUBTITLE_JS = """() => {
  const box = document.querySelector('#resLive');
  const rows = [...document.querySelectorAll('#resLiveLines .rl-line')].map(r => ({
    cls: r.className, spk: r.dataset.spk, txt: r.querySelector('.rl-txt').textContent, name: r.querySelector('.rl-spk').textContent
  }));
  const r = box.getBoundingClientRect();
  return { hidden: box.hidden, cls: box.className, state: document.querySelector('#resLiveState').textContent,
    lines: rows, top: Math.round(r.top), bottom: Math.round(r.bottom), vh: window.innerHeight };
}"""


def ddragon_reachable():
    try:
        req = urllib.request.Request("https://ddragon.leagueoflegends.com/api/versions.json")
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def open_page(ctx, url):
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e))[:200])
    pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(url, wait_until="domcontentloaded", timeout=60000)
    pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
    pg.wait_for_timeout(400)
    return pg, errs


def select_champ(pg, cid):
    """1단계 — 챔피언 카드를 클릭해 대기(pending) 상태로 올린다 (확정 전)."""
    pg.eval_on_selector('#champGrid .champ[data-champ="%s"]' % cid, "el => el.click()")


def confirm_champ(pg):
    """2단계 — 하단 큰 확정 버튼을 누른다 (활성일 때만)."""
    pg.evaluate("() => { const b = document.querySelector('#confirmBtn'); if (b && !b.hidden && !b.disabled) b.click(); }")


def click_champ(pg, cid):
    """2단계 확정 플로우 — 챔피언 클릭 → 하단 확정 버튼 (자유 배치는 클릭만으로 즉시 배치)."""
    select_champ(pg, cid)
    confirm_champ(pg)


def state(pg):
    return pg.evaluate(STATE_JS)


def play_set(pg, n=20):
    seq = []
    for _ in range(n):
        st = state(pg)
        seq.append(st["active"][0] if st["active"] else None)
        click_champ(pg, st["avail"][0])
        pg.wait_for_timeout(15)
    return seq


def confirm_swap(pg):
    """20턴 종료 후 스왑(최종 배치) 단계를 '전체 배치 완료'로 확정한다."""
    if pg.evaluate("() => !document.querySelector('#swapBar').hidden"):
        pg.click("#swapDoneAll")
        pg.wait_for_timeout(160)


def cast_state(pg):
    return pg.evaluate("""() => { const c = BANPICK.cast; const a = BANPICK.bgm.audio(); return {
      on: c.enabled(), loaded: c.loaded(), count: c.count(), sig: c.sigCount(), pools: c.poolCounts(), rolePools: c.rolePools(), lastRole: c.lastRole(),
      playing: c.playing(), cur: c.current(), id: c.currentId(), last: c.lastId(), queue: c.queue(), duck: c.duck(),
      armed: c.armed(), blocked: c.blocked(),
      status: c.commentary().status,
      bgmV: a ? a.volume : null,
      flags: BANPICK.sfx.flags(), custom: ['ban','pick','ban3','pick3'].map(k => BANPICK.sfx.custom(k)),
      lastCustom: BANPICK.sfx.lastCustom(),
      pressed: document.querySelector('#castBtn').getAttribute('aria-pressed'),
      speaking: document.querySelector('#castBtn').classList.contains('speaking'),
      ls: localStorage.getItem('sqgg_bp_cast'),
    }; }""")


def cast_wait(pg, pred_js, timeout=3000):
    t0 = time.time()
    while time.time() - t0 < timeout / 1000.0:
        if pg.evaluate(pred_js):
            return True
        pg.wait_for_timeout(50)
    return False


def cast_finish(pg, wait_ms=480):
    """현재 해설 클립을 끝쪽으로 보내 ended 를 발생시킨다 (Range 지원 로컬 서버 전용).
       템포 적용(playbackRate 1.09 등) 뒤 헤드리스에서 꼬리 구간이 멈추는 경우가 있어,
       끝까지 안 끝나면 ended 를 직접 발생시켜 클립 종료를 재현한다."""
    t0 = time.time()
    cur0 = pg.evaluate("() => BANPICK.cast.currentId()")
    while time.time() - t0 < 2.0:
        st = pg.evaluate("() => { const c = BANPICK.cast, a = c.audio(); return { p: c.playing(), d: (a && isFinite(a.duration)) ? a.duration : null }; }")
        if st["d"]:
            pg.evaluate("() => { const a = BANPICK.cast.audio(); try { a.playbackRate = 1; } catch(e){} a.currentTime = Math.max(0, a.duration - 0.12); }")
            break
        if not st["p"]:
            return
        pg.wait_for_timeout(40)
    pg.wait_for_timeout(wait_ms)
    st2 = pg.evaluate("() => ({ p: BANPICK.cast.playing(), id: BANPICK.cast.currentId() })")
    if st2["p"] and st2["id"] == cur0:
        pg.evaluate("() => { const a = BANPICK.cast.audio(); try { a.pause(); } catch(e){} a.dispatchEvent(new Event('ended')); }")
        pg.wait_for_timeout(80)


def cast_place(pg, cid):
    click_champ(pg, cid)
    pg.wait_for_timeout(180)
    pg.evaluate("() => window.BANPICK.cutin.close()")


def rps_quick(pg_blue, pg_red, winner="blue", side=None, timeout=6000):
    """온라인 방 가위바위보를 빠르게 끝낸다 — 기본: 블루(바위) 승리 → 블루 진영 유지(스왑 없음)."""
    cast_wait(pg_blue, "() => BANPICK.rps.pending() && BANPICK.rps.state().phase === 'choose'", timeout)
    cast_wait(pg_red, "() => BANPICK.rps.pending() && BANPICK.rps.state().phase === 'choose'", timeout)
    if winner == "blue":
        pg_blue.evaluate("() => BANPICK.rps.choose('rock')")
        pg_red.evaluate("() => BANPICK.rps.choose('scissors')")
    else:
        pg_red.evaluate("() => BANPICK.rps.choose('rock')")
        pg_blue.evaluate("() => BANPICK.rps.choose('scissors')")
    win_pg = pg_blue if winner == "blue" else pg_red
    cast_wait(win_pg, "() => BANPICK.rps.state().phase === 'side'", timeout)
    win_pg.evaluate("(s) => BANPICK.rps.pickSide(s)", side or winner)
    cast_wait(pg_blue, "() => BANPICK.rps.done()", timeout + 5000)
    cast_wait(pg_red, "() => BANPICK.rps.done()", timeout + 5000)


def no_overflow(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")


TURN_JS = """() => {
  const t = BANPICK.cast.turn();
  const box = document.querySelector('#turnLive');
  const r = box.getBoundingClientRect();
  return { status: t.status, speaker: t.speaker, text: t.text, live: t.live, timeout: t.timeout, payload: t.payload,
    hidden: box.hidden, cls: box.className, spk: document.querySelector('#turnLiveSpk').textContent,
    txt: document.querySelector('#turnLiveTxt').textContent, state: document.querySelector('#turnLiveState').textContent,
    top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right),
    vw: window.innerWidth, vh: window.innerHeight,
    cur: (() => { const c = BANPICK.cast.current(); return c ? { id: c.id, cue: c.cue, speaker: c.speaker, text: c.text, proxy: c.proxy } : null; })() };
}"""


ROSTER_BOX_JS = """() => {
  const el = document.querySelector('#rosterModal .roster-inner');
  const r = el.getBoundingClientRect();
  return { top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right),
    vw: window.innerWidth, vh: window.innerHeight, sh: document.documentElement.scrollHeight,
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth };
}"""


def place_and_wait_turn(pg, cid, timeout=2500):
    """챔피언 선택 → 확정 버튼 → 컷인 닫기 → mode:turn 응답 도착(status playing)까지 기다린다."""
    click_champ(pg, cid)
    pg.wait_for_timeout(120)
    pg.evaluate("() => window.BANPICK.cutin.close()")
    cast_wait(pg, "() => BANPICK.cast.turn().status === 'playing'", timeout)
    return pg.evaluate(TURN_JS)


def main():
    srv, base = serve()
    url = base + PAGE + "?demo=1"     # 기본 진입은 방 만들기(로비) — 테스트는 로컬 보드로 바로 진입
    net = ddragon_reachable()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox"])
            ctx = new_ctx(b, viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])

            # ── A 첫 화면 ─────────────────────────────────────────────
            print("[A] 첫 화면")
            pg, errs = open_page(ctx, url)
            pg.wait_for_timeout(1600 if net else 600)
            a = pg.evaluate("""() => ({
              n: document.querySelectorAll('#champGrid .champ').length,
              patch: document.querySelector('#patchChip').textContent,
              boHidden: document.querySelector('#boWrap').hidden,
              soHidden: document.querySelector('#startOverBtn').hidden,
              bw: document.querySelector('#bluePanel').getBoundingClientRect().width,
              cw: document.querySelector('.center').getBoundingClientRect().width,
              rw: document.querySelector('#redPanel').getBoundingClientRect().width,
              cols: getComputedStyle(document.querySelector('#board')).gridTemplateColumns,
              blueR: document.querySelector('#bluePanel').getBoundingClientRect().right,
              cL: document.querySelector('.center').getBoundingClientRect().left,
              cR: document.querySelector('.center').getBoundingClientRect().right,
              redL: document.querySelector('#redPanel').getBoundingClientRect().left,
              h: document.documentElement.scrollHeight,
              imgOk: [...document.querySelectorAll('#champGrid .champ img')].slice(0, 30).filter(i => i.naturalWidth > 0).length,
            })""")
            ok(a["n"] == 173, "챔피언 173명이 그리드에 뜬다 (%d)" % a["n"])
            ok(re.match(r"^패치 \d+\.\d+\.\d+$", a["patch"]) is not None, "패치 칩: %s" % a["patch"])
            ok(a["boHidden"] and a["soHidden"], "일반 모드 첫 화면에는 시리즈 선택·시리즈 초기화가 숨는다")
            ok(abs(a["bw"] - 268) < 1 and abs(a["rw"] - 268) < 1 and a["cw"] > 500, "1280 3열: 블루 %.0f · 가운데 %.0f · 레드 %.0f (양옆 확장 · 가운데 축소)" % (a["bw"], a["cw"], a["rw"]))
            ok(a["blueR"] <= a["cL"] and a["cR"] <= a["redL"], "블루 → 챔피언 그리드 → 레드 순서로 나란히")
            ok(no_overflow(pg), "1280 가로 넘침 0")
            ok(a["h"] <= 920, "1280×900 한 화면에 들어온다 (높이 %d)" % a["h"])
            if net:
                ok(a["imgOk"] >= 25, "챔피언 초상화가 실제로 로드된다 (%d/30)" % a["imgOk"])
            emo = pg.evaluate(EMO_JS)
            ok(len(emo) == 0, "화면 글자·제목에 UI 이모지 0 %s" % (emo[:3] or ""))
            ok(len(errs) == 0, "첫 화면 콘솔 오류 0 %s" % errs[:2])

            # ── B 타이머 ──────────────────────────────────────────────
            print("[B] 30초 타이머")
            t0 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            pg.wait_for_timeout(1300)
            t1 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(t0 != t1, "타이머가 줄어든다 (%s → %s)" % (t0, t1))
            pg.click("#pauseBtn")
            pg.wait_for_timeout(150)
            tp = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            pg.wait_for_timeout(1100)
            tp2 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(tp == tp2, "일시정지하면 멈춘다 (%s)" % tp)
            pg.click("#pauseBtn")
            pg.wait_for_timeout(1100)
            tr = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(tr != tp, "재개하면 다시 줄어든다 (%s → %s)" % (tp, tr))
            pg.click("#timerResetBtn")
            pg.wait_for_timeout(120)
            tr2 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(tr2 in ("0:30", "0:29"), "리셋하면 0:30 으로 돌아간다 (%s)" % tr2)
            pg.click("#timerBtn")
            pg.wait_for_timeout(150)
            off = pg.evaluate("() => ({c: document.querySelector('#timerBtn').getAttribute('aria-checked'), t: document.querySelector('#timerTxt').textContent})")
            pg.wait_for_timeout(1100)
            off2 = pg.evaluate("() => document.querySelector('#timerTxt').textContent")
            ok(off["c"] == "false" and off["t"] == off2 and off2 == "0:30", "타이머를 끄면 0:30 에서 멈춘다")
            pg.click("#timerBtn")
            pg.wait_for_timeout(150)

            # ── C 20턴 순서 · 결과 ────────────────────────────────────
            print("[C] 20턴 순서와 결과")
            seq = play_set(pg)
            ok(seq == EXPECT_SEQ, "20턴 순서가 대회식 순서와 같다 (1차 밴 B-R-B-R-B-R / 1차 픽 B-R-R-B-B-R / 2차 밴 R-B-R-B / 2차 픽 R-B-B-R)")
            st = state(pg)
            ok(st["picksFilled"] == 10 and st["bansFilled"] == 10, "픽 10 · 밴 10 이 모두 채워진다")
            ok(st["active"] == [] and st["now"] == "챔피언을 선수 위치로 배치하세요" and st["turn"] == "20 / 20" and st["phase"] == "최종 배치" and st["swapPhase"] == "swap",
               "20턴이 끝나면 턴 하이라이트가 사라지고 '최종 배치' 스왑 단계로 전환")
            ok(st["swapHidden"] is False and st["swapBanner"] == "밴픽 종료 · 챔피언을 선수 위치로 드래그해 배치한 뒤 완료를 눌러 주세요" and st["resultHidden"],
               "밴픽 종료 직후 스왑 안내 배너 · 최종 리포트는 확정 전까지 숨김")
            pg.click("#swapDoneAll")
            pg.wait_for_timeout(180)
            st = state(pg)
            ok(st["swapPhase"] == "confirmed" and st["phase"] == "배치 확정" and not st["resultHidden"], "'전체 배치 완료' → 최종 확정 리포트가 뜬다")
            ok("밴픽 결과" in st["text"] and "밴:" in st["text"] and "픽:" in st["text"], "결과 텍스트에 밴·픽 요약이 담긴다")
            ok(EMO_RE.search(st["text"]) is None, "결과 텍스트에 이모지 0")
            # 턴 하이라이트가 그 턴에만 붙는지 (부분 진행 상태에서 확인)
            pg.click("#undoBtn")
            st2 = state(pg)
            ok(st2["active"] == ["red:pick:4"], "되돌리면 그 턴 슬롯(레드 픽 5)이 다시 하이라이트된다")
            click_champ(pg, seq[-1][1] if seq[-1][1] in st2["avail"] else st2["avail"][0])
            pg.wait_for_timeout(80)
            st2 = state(pg)
            ok(not st2["swapHidden"] and st2["resultHidden"], "다시 채우면 스왑 단계로 돌아온다")

            # ── D 되돌리기 · 초기화 ───────────────────────────────────
            print("[D] 되돌리기 · 초기화")
            pg.click("#undoBtn")
            pg.wait_for_timeout(80)
            st = state(pg)
            ok(st["picksFilled"] == 9 and st["resultHidden"] and st["turn"] == "20 / 20", "되돌리기: 마지막 픽이 빠지고 결과 카드가 닫힌다")
            pg.click("#resetBtn")
            pg.wait_for_timeout(120)
            st = state(pg)
            ok(st["picksFilled"] == 0 and st["bansFilled"] == 0 and st["turn"] == "1 / 20" and st["phase"] == "1차 밴", "초기화: 현재 세트의 픽·밴이 비고 1턴으로 돌아간다")
            ok(pg.is_disabled("#undoBtn"), "초기화 뒤에는 되돌리기가 없다")

            # ── E 하드 피어리스 Bo3 ───────────────────────────────────
            print("[E] 하드 피어리스 Bo3")
            pg.click('#modeSeg .segbtn[data-mode="fearless"]')
            pg.wait_for_timeout(150)
            pg.click('#boSeg .segbtn[data-bo="3"]')
            pg.wait_for_timeout(150)
            ok(no_overflow(pg), "시리즈 모드(피어리스 Bo3)에서도 1280 헤더 가로 넘침 0")
            ok(pg.evaluate("() => !document.querySelector('#boWrap').hidden && document.querySelector('#setChip').textContent.trim() === '세트 1 / 3'"), "하드 피어리스 Bo3 — 세트 표시 '세트 1 / 3'")
            pg.fill("#blueName", "T1")
            pg.press("#blueName", "Tab")
            pg.fill("#redName", "GEN")
            pg.press("#redName", "Tab")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => document.querySelector('#turnNow').textContent").find("T1") >= 0, "팀 이름을 바꾸면 턴 표시에도 반영된다")
            play_set(pg, 20)
            pg.wait_for_timeout(100)
            confirm_swap(pg)
            st = state(pg)
            ok(not st["resultHidden"] and not pg.is_hidden("#resWinner"), "1세트 완료 — 배치 확정 후 세트 승리 선택 버튼이 뜬다")
            ok(pg.is_disabled("#nextSetBtn") or pg.is_hidden("#nextSetBtn"), "승리 팀을 고르기 전에는 다음 세트 버튼이 잠겨 있다")
            pg.click("#winBlueBtn")
            pg.wait_for_timeout(120)
            st = state(pg)
            ok(st["score"] == ["1", "0"], "블루 승리 → 스코어 1 : 0")
            ok("세트 1" in pg.evaluate("() => document.querySelector('#resSets').textContent"), "세트 기록에 '세트 1' 이 남는다")
            s1 = pg.evaluate("() => { const st = BANPICK.state().sets[0]; return {picks: [...st.picks.blue, ...st.picks.red], bans: [...st.bans.blue, ...st.bans.red]}; }")
            pg.click("#nextSetBtn")
            pg.wait_for_timeout(200)
            st = state(pg)
            ok(len(st["locked"]) == 10, "다음 세트 시작 — 이전 세트에서 픽된 10명이 잠긴다 (%d)" % len(st["locked"]))
            ok(st["bansFilled"] == 0 and st["picksFilled"] == 0, "새 세트의 밴·픽은 비어 있다 (밴은 세트마다 초기화)")
            ok(st["phase"] == "1차 밴" and st["turn"] == "1 / 20", "새 세트는 1차 밴 1턴부터 시작한다")
            ok("10명 잠금" in st["lockNote"], "팀 패널에 '이전 세트 픽 10명 잠금' 안내")
            ok(set(st["locked"]) == set(s1["picks"]) and not (set(st["locked"]) & set(s1["bans"])), "잠금 = 1세트 픽 10명 · 1세트 밴은 잠기지 않는다 (밴 초기화)")
            locked_id = st["locked"][0]
            click_champ(pg, locked_id)
            pg.wait_for_timeout(100)
            st2 = state(pg)
            ok(st2["picksFilled"] == 0 and st2["bansFilled"] == 0, "잠긴 챔피언은 클릭해도 배치되지 않는다")
            ok("피어리스 잠금" in pg.evaluate("() => document.querySelector('#toast').textContent"), "잠긴 챔피언 클릭에는 안내 토스트")
            ok(pg.evaluate("(id) => document.querySelector('#champGrid .champ[data-champ=\"' + id + '\"]').getAttribute('aria-disabled') === 'true'", locked_id), "잠긴 챔피언 타일은 aria-disabled")
            # 2세트 진행 → 레드 승리 → 3세트 시작(20명 잠금)
            play_set(pg, 20)
            pg.wait_for_timeout(100)
            confirm_swap(pg)
            pg.click("#winRedBtn")
            pg.wait_for_timeout(120)
            st = state(pg)
            ok(st["score"] == ["1", "1"], "2세트 레드 승리 → 스코어 1 : 1")
            pg.click("#nextSetBtn")
            pg.wait_for_timeout(200)
            st = state(pg)
            ok(len(st["locked"]) == 20, "3세트 시작 — 누적 20명이 잠긴다 (%d)" % len(st["locked"]))
            # 3세트 마무리 → 블루 2승 → 시리즈 종료
            play_set(pg, 20)
            pg.wait_for_timeout(100)
            confirm_swap(pg)
            pg.click("#winBlueBtn")
            pg.wait_for_timeout(150)
            st = state(pg)
            ok(st["score"] == ["2", "1"], "3세트 블루 승리 → 스코어 2 : 1")
            ok(pg.is_hidden("#nextSetBtn") and pg.is_hidden("#resWinner"), "2승 달성 — 시리즈가 끝나 다음 세트·승리 선택이 사라진다")
            ok("시리즈 종료" in pg.evaluate("() => document.querySelector('#resTitle').textContent") and "T1" in pg.evaluate("() => document.querySelector('#resTitle').textContent"), "결과 제목: '시리즈 종료 — T1 승리'")
            ok(EMO_RE.search(pg.evaluate("() => document.querySelector('#resultText').textContent")) is None, "시리즈 결과 텍스트도 이모지 0")

            # ── F 공유 링크 ───────────────────────────────────────────
            print("[F] 공유 링크(URL 해시)")
            share = pg.evaluate("() => window.BANPICK.shareUrl()")
            ok("#b=" in share and len(share) < 1600, "공유 링크에 상태가 해시로 압축된다 (길이 %d)" % len(share))
            pg.click("#shareBtn")
            pg.wait_for_timeout(250)
            clip = pg.evaluate("() => navigator.clipboard.readText()")
            ok(clip == share, "공유 링크 복사 버튼이 같은 주소를 클립보드에 넣는다")
            pg2, errs2 = open_page(ctx, share)
            pg2.wait_for_timeout(300)
            r = pg2.evaluate("""() => ({
              cur: BANPICK.state().cur, mode: BANPICK.state().mode, bo: BANPICK.state().bo,
              names: [document.querySelector('#blueName').value, document.querySelector('#redName').value],
              score: [document.querySelector('#blueScore').textContent, document.querySelector('#redScore').textContent],
              text: document.querySelector('#resultText').textContent,
              lockedN: document.querySelectorAll('#champGrid .champ.locked').length,
              picks: document.querySelectorAll('.slot.pick.filled').length,
              title: document.querySelector('#resTitle').textContent,
            })""")
            ok(r["cur"] == 2 and r["mode"] == "fearless" and r["bo"] == 3, "새로 연 링크: 모드·Bo·세트(3) 복원")
            ok(r["names"] == ["T1", "GEN"] and r["score"] == ["2", "1"], "새로 연 링크: 팀 이름·스코어 복원")
            ok(r["lockedN"] == 20 and r["picks"] == 10, "새로 연 링크: 잠금 20명·픽 10칸 복원")
            ok(r["text"] == state(pg)["text"] and "시리즈 종료" in r["title"], "새로 연 링크: 결과 텍스트·제목이 같다")
            ok(len(errs2) == 0, "복원 페이지 콘솔 오류 0 %s" % errs2[:2])
            pg2.close()
            ok(len(errs) == 0, "본 화면 콘솔 오류 0 %s" % errs[:2])
            pg.close()

            # ── G 자유 배치 ───────────────────────────────────────────
            print("[G] 자유 배치 모드")
            pg, errs = open_page(ctx, url)
            pg.click("#freeBtn")
            pg.wait_for_timeout(150)
            st = state(pg)
            ok(st["timerBoxHidden"] and st["phase"] == "자유 배치", "자유 배치: 타이머가 숨고 '자유 배치' 표시")
            ok(st["active"] == [], "자유 배치: 턴 하이라이트 없음")
            # 빈 밴 칸을 고르고 챔피언 클릭
            pg.click('.slot.ban[data-side="blue"][data-idx="1"]')
            pg.wait_for_timeout(60)
            ok(pg.evaluate("() => document.querySelector('.slot.ban[data-side=\"blue\"][data-idx=\"1\"]').classList.contains('sel')"), "빈 칸을 누르면 선택 표시가 붙는다")
            click_champ(pg, "Aatrox")
            pg.wait_for_timeout(80)
            ok(pg.evaluate("() => BANPICK.state().sets[0].bans.blue[1]") == "Aatrox", "고른 칸에 챔피언이 들어간다")
            # 채운 칸을 누르면 비워진다
            pg.click('.slot.ban[data-side="blue"][data-idx="1"]')
            pg.wait_for_timeout(80)
            ok(pg.evaluate("() => BANPICK.state().sets[0].bans.blue[1]") is None, "채운 칸을 누르면 비워진다")
            # 고른 칸 없이 클릭 → 블루 픽 1 → 레드 픽 1 → …
            pg.click('.slot.ban[data-side="blue"][data-idx="0"]')
            pg.wait_for_timeout(50)
            pg.click('.slot.ban[data-side="blue"][data-idx="0"]')  # 선택 해제는 아니고 같은 빈 칸 다시 선택 → sel 유지
            click_champ(pg, "Ahri")
            pg.wait_for_timeout(80)
            pg.click('#undoBtn')
            pg.wait_for_timeout(80)
            for cid in ["Jinx", "Lulu", "Zed"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(60)
            picks = pg.evaluate("() => [BANPICK.state().sets[0].picks.blue, BANPICK.state().sets[0].picks.red]")
            ok(picks[0][0] == "Jinx" and picks[0][1] == "Lulu" and picks[0][2] == "Zed", "고른 칸이 없으면 블루 픽 1 → 2 → 3 순서로 채운다")
            # 자유 배치에서도 완료 결과
            for cid in state(pg)["avail"][:7]:
                click_champ(pg, cid)
                pg.wait_for_timeout(30)
            confirm_swap(pg)
            st = state(pg)
            ok(st["picksFilled"] == 10 and not st["resultHidden"], "자유 배치로 픽 10칸을 채우고 배치를 확정하면 결과 카드가 뜬다")
            ok(len(errs) == 0, "자유 배치 콘솔 오류 0 %s" % errs[:2])

            # ── H 검색 · 라인 필터 ────────────────────────────────────
            print("[H] 검색 · 라인 필터")
            pg.click("#freeBtn")        # 자유 배치 끄기(턴 모드)
            pg.wait_for_timeout(100)
            pg.click("#resetBtn")
            pg.wait_for_timeout(100)
            pg.fill("#q", "아트")
            pg.wait_for_timeout(150)
            vis = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.name)")
            ok(vis == ["아트록스"], "부분 검색 '아트' → 아트록스 (%s)" % vis)
            pg.fill("#q", "ㅇㅌㄹㅅ")
            pg.wait_for_timeout(150)
            vis = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.name)")
            ok(vis == ["아트록스"], "초성 검색 'ㅇㅌㄹㅅ' → 아트록스 (%s)" % vis)
            pg.click("#qClear")
            pg.wait_for_timeout(120)
            ok(pg.evaluate("() => document.querySelectorAll('#champGrid .champ:not(.hide)').length") == 173, "검색어를 지우면 173명 전체")
            pg.click('#roleChips .chip[data-role="1"]')
            pg.wait_for_timeout(150)
            jg = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.champ)")
            ok(len(jg) == 49 and "LeeSin" in jg and "Ahri" not in jg, "정글 필터 49명 (리 신 포함 · 아리 제외) (%d)" % len(jg))
            pg.click('#roleChips .chip[data-role="4"]')
            pg.wait_for_timeout(150)
            sup = pg.evaluate("() => [...document.querySelectorAll('#champGrid .champ')].filter(e => !e.classList.contains('hide')).map(e => e.dataset.champ)")
            ok(len(sup) > 30 and "Lulu" in sup, "서폿 필터에 룰루 포함 (%d명)" % len(sup))
            pg.click('#roleChips .chip[data-role="all"]')
            pg.wait_for_timeout(150)
            pg.close()

            # ── I DDragon 폴백 ────────────────────────────────────────
            print("[I] DDragon 폴백")
            ctxb = new_ctx(b, viewport={"width": 1280, "height": 900})
            ctxb.route("**/*", lambda route: route.abort() if "ddragon.leagueoflegends.com" in route.request.url else route.continue_())
            pg, errs = open_page(ctxb, url)
            pg.wait_for_timeout(400)
            f = pg.evaluate("""() => ({
              n: document.querySelectorAll('#champGrid .champ').length,
              patch: document.querySelector('#patchChip').textContent,
              hasAatrox: !!document.querySelector('#champGrid .champ[data-champ="Aatrox"]'),
              name: document.querySelector('#champGrid .champ[data-champ="Aatrox"] .cname').textContent,
            })""")
            ok(f["n"] == 173 and f["hasAatrox"] and f["name"] == "아트록스", "외부 요청이 막혀도 내장 폴백 목록으로 173명 (아트록스)")
            ok(f["patch"] == "패치 16.24.1", "폴백 버전은 16.24.1 (%s)" % f["patch"])
            perr = [e for e in errs if e.startswith("pageerror")]
            ok(len(perr) == 0, "폴백 화면 스크립트 오류 0 %s" % perr[:2])
            pg.close()
            ctxb.close()

            # ── J 모바일 390 ──────────────────────────────────────────
            print("[J] 모바일 390")
            ctxm = new_ctx(b, viewport={"width": 390, "height": 844})
            pg, errs = open_page(ctxm, url)
            pg.wait_for_timeout(600)
            ok(no_overflow(pg), "390 첫 화면 가로 넘침 0")
            play_set(pg, 10)
            pg.wait_for_timeout(150)
            ok(no_overflow(pg), "390 진행 중(10턴) 가로 넘침 0")
            play_set(pg, 10)
            pg.wait_for_timeout(400)
            confirm_swap(pg)
            ok(no_overflow(pg), "390 완료·결과 카드 가로 넘침 0")
            ok(pg.evaluate("() => !document.querySelector('#resultCard').hidden"), "390 에서도 배치 확정 후 결과 카드가 뜬다")
            ok(len(errs) == 0, "390 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxm.close()

            # ── K 시네마틱 밴/픽 컷인 ─────────────────────────────────
            print("[K] 시네마틱 밴/픽 컷인")
            ctxh = new_ctx(b, viewport={"width": 1600, "height": 900})
            pg, errs = open_page(ctxh, url)
            pg.wait_for_timeout(1200 if net else 600)
            shot(pg, "01_board_initial_1600x900.png")
            k0 = pg.evaluate("""() => ({
              fx: document.querySelector('#fxBtn').getAttribute('aria-pressed'),
              sfxGone: !document.querySelector('#sfxBtn') && !document.querySelector('#sfxVol'),
              cutHidden: document.querySelector('#cutin').hidden,
              audio: document.querySelectorAll('audio,video').length,
            })""")
            ok(k0["fx"] == "true", "연출 토글 기본 ON")
            ok(k0["sfxGone"], "상단 효과음 토글·슬라이더 없음 (효과음 제거 · 기본 무음)")
            ok(k0["cutHidden"] and k0["audio"] == 0, "첫 화면 컷인 숨김 · DOM 오디오 태그 0 (BGM 은 스크립트 Audio)")
            refs = pg.evaluate("() => { const m = document.documentElement.innerHTML.match(/[A-Za-z0-9_./-]+\\.(?:mp3|wav|ogg|m4a)/gi) || []; return [...new Set(m)].sort(); }")
            ok(refs == ["assets/banpick/bgm_01.mp3", "assets/banpick/bgm_02.mp3"], "오디오 파일 참조는 내장 BGM 2곡뿐 — 해설 팩은 manifest.json 경유 (%s)" % refs)

            click_champ(pg, "Darius")
            t_kclick = time.time()
            pg.wait_for_timeout(480)
            ci = pg.evaluate("""() => {
              const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard'), img = document.querySelector('#cutinImg');
              const r = card.getBoundingClientRect();
              return { hidden: el.hidden, kind: el.dataset.kind, side: el.dataset.side, w: Math.round(r.width), h: Math.round(r.height),
                src: img.getAttribute('src'),
                stamp: document.querySelector('#cutinStamp').textContent.replace(/\\s+/g, ' ').trim(),
                name: document.querySelector('#cutinName').textContent,
                cap: document.querySelector('#cutinCap').textContent,
                team: document.querySelector('#cutinTeam').textContent,
                roleEl: !!document.querySelector('#cutinRole'),
                cardText: document.querySelector('#cutinCard').textContent.replace(/\\s+/g, ' ').trim(),
                seal: getComputedStyle(document.querySelector('#cutinStamp')).display,
                banFilled: document.querySelectorAll('.slot.ban.filled').length,
                filter: getComputedStyle(img).filter,
                natural: img.naturalWidth };
            }""")
            ok(not ci["hidden"] and ci["kind"] == "ban" and ci["side"] == "blue", "밴 확정 → BAN 컷인 표시")
            ok(ci["banFilled"] == 1, "컷인 표시 중에도 슬롯은 즉시 반영")
            ok(ci["src"] == "https://ddragon.leagueoflegends.com/cdn/img/champion/loading/Darius_0.jpg", "세로 로딩 스플래시 URL 로드 (%s)" % ci["src"])
            ok(abs(ci["w"] - 300) <= 2 and abs(ci["h"] - 500) <= 2, "컷인 카드 300×500 (%dx%d)" % (ci["w"], ci["h"]))
            ok("ARENA SEAL" in ci["stamp"] and "BANNED" in ci["stamp"] and "LOCKED OUT" in ci["stamp"] and "블루팀" in ci["stamp"] and ci["seal"] != "none", "아레나 석판 봉인 리본 문구 · 봉인 표시 (%s)" % ci["stamp"])
            ok("grayscale" in ci["filter"], "밴 스플래시 스톤 모노톤 처리 (%s)" % ci["filter"])
            ok(ci["name"] == "다리우스" and ci["cap"] == "BAN 1" and ci["team"] == "블루팀" and not ci["roleEl"]
               and "전사" not in ci["cardText"] and "(" not in ci["cardText"] and "다리우스" in ci["cardText"],
               "BAN 컷인 하단 플레이트 — 팀·턴 라벨·이름만 (역할군 괄호/직군 텍스트 0건 · %s)" % ci["cardText"])
            if net:
                ok(ci["natural"] > 0, "밴 스플래시 이미지 실제 로드 (%dpx)" % ci["natural"])
            kfx = pg.evaluate("""() => { const el = document.querySelector('#cutin'), st = document.querySelector('#cutinStage'), card = document.querySelector('#cutinCard'), img = document.querySelector('#cutinImg');
              const cv = document.querySelector('#cutinFx');
              return { fx: BANPICK.cutin.fx.stats(), cls: el.className, persp: getComputedStyle(el).perspective, stage: getComputedStyle(st).transformStyle,
                anim: getComputedStyle(card).animationName, raysAnim: getComputedStyle(document.querySelector('#cutinRays')).animationName,
                flashAnim: getComputedStyle(document.querySelector('#cutinFlash')).animationName,
                slashA: getComputedStyle(document.querySelector('#cutinSlash .sl-a')).animationName, slashB: getComputedStyle(document.querySelector('#cutinSlash .sl-b')).display,
                objFit: getComputedStyle(img).objectFit, objPos: getComputedStyle(img).objectPosition, natH: img.naturalHeight,
                cvW: cv.width, cvH: cv.height, vw: window.innerWidth, vh: window.innerHeight };
            }""")
            ok("show" in kfx["cls"].split() and "shake" in kfx["cls"].split() and kfx["persp"] != "none" and kfx["stage"] == "preserve-3d" and "cutBanIn" in kfx["anim"],
               "밴 컷인 3D 스프링 등장(perspective %s · %s · %s) + 화면 셰이크" % (kfx["persp"], kfx["stage"], kfx["anim"]))
            ok(kfx["fx"]["active"] is True and kfx["fx"]["kind"] == "ban" and kfx["fx"]["frames"] > 0 and kfx["fx"]["pixels"] > 0 and kfx["fx"]["particles"] >= 60,
               "밴 Canvas 2D FX 가동 — 붉은 파편 %d개 · 프레임 %d · 픽셀 %d" % (kfx["fx"]["particles"], kfx["fx"]["frames"], kfx["fx"]["pixels"]))
            ok(kfx["slashA"] != "none" and kfx["slashB"] != "none" and kfx["raysAnim"] != "none" and kfx["flashAnim"] != "none",
               "밴 테마 — 대각선 X자 슬래시(2장) · 방사형 빛줄기 · 플래시 (%s / %s)" % (kfx["slashA"], kfx["raysAnim"]))
            ok(kfx["objFit"] == "cover" and kfx["objPos"] == "50% 16%" and kfx["natH"] == 560 and kfx["cvW"] >= kfx["vw"] and kfx["cvH"] >= kfx["vh"],
               "밴 세로 로딩 일러스트 308×560 얼굴 중심(50%% 16%%) · 캔버스가 화면 전체를 덮는다 (%dx%d)" % (kfx["cvW"], kfx["cvH"]))
            shot(pg, "04_cutin_ban_1600x900.png")
            tclose = time.time()
            pg.wait_for_function("() => document.querySelector('#cutin').hidden", timeout=3000)
            dt = time.time() - t_kclick
            ok(1.15 <= dt <= 1.75, "컷인 자동 닫힘 1.3~1.6초 (약 %.2f초)" % dt)
            kdone = pg.evaluate("() => ({ fx: BANPICK.cutin.fx.stats(), cls: document.querySelector('#cutin').className })")
            ok(kdone["fx"]["active"] is False and kdone["fx"]["particles"] == 0 and kdone["fx"]["pixels"] == 0 and "show" not in kdone["cls"].split() and "shake" not in kdone["cls"].split(),
               "컷인 자동 닫힘 → rAF 취소·파티클 정리·캔버스 clear (누수 0)")

            # 클릭 즉시 닫기 + 픽 컷인
            click_champ(pg, "Ahri")
            pg.wait_for_timeout(120)
            ok(pg.evaluate("() => !document.querySelector('#cutin').hidden && document.querySelector('#cutin').dataset.side === 'red'"), "레드 밴도 컷인 표시")
            pg.click("#cutinCard")
            pg.wait_for_timeout(80)
            ok(pg.evaluate("() => document.querySelector('#cutin').hidden"), "컷인 카드를 클릭하면 즉시 닫힌다")
            for cid in ["Jinx", "Lulu", "Zed", "LeeSin"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(40)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(60)
            ok(state(pg)["bansFilled"] == 6, "밴 6개 완료 → 픽 차례로 진입")
            click_champ(pg, "Viego")
            pg.wait_for_timeout(130)
            ci2 = pg.evaluate("""() => {
              const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard'), img = document.querySelector('#cutinImg');
              const r = card.getBoundingClientRect();
              return { hidden: el.hidden, kind: el.dataset.kind, side: el.dataset.side, w: Math.round(r.width), h: Math.round(r.height),
                src: img.getAttribute('src'), filter: getComputedStyle(img).filter,
                stamp: getComputedStyle(document.querySelector('#cutinStamp')).display,
                name: document.querySelector('#cutinName').textContent, cap: document.querySelector('#cutinCap').textContent,
                team: document.querySelector('#cutinTeam').textContent, roleEl: !!document.querySelector('#cutinRole'),
                cardText: document.querySelector('#cutinCard').textContent.replace(/\\s+/g, ' ').trim(),
                doors: document.querySelectorAll('.cutin-doors i').length,
                plate: getComputedStyle(document.querySelector('#cutinFoot')).clipPath,
                border: getComputedStyle(card).borderTopColor, shadow: getComputedStyle(card).boxShadow,
                footBg: getComputedStyle(document.querySelector('#cutinFoot')).backgroundImage,
                footLine: getComputedStyle(document.querySelector('#cutinFoot'), '::after').height,
                picksFilled: document.querySelectorAll('.slot.pick.filled').length };
            }""")
            ok(not ci2["hidden"] and ci2["kind"] == "pick" and ci2["side"] == "blue", "픽 확정 → PICK 컷인 표시")
            ok(ci2["src"].endswith("/img/champion/loading/Viego_0.jpg") and "grayscale" not in ci2["filter"], "픽 컷인은 풀컬러 로딩 스플래시 (%s)" % ci2["filter"])
            ok(ci2["stamp"] == "none" and ci2["name"] == "비에고" and ci2["cap"] == "PICK 1" and ci2["team"] == "블루팀" and not ci2["roleEl"]
               and "전사" not in ci2["cardText"] and "(" not in ci2["cardText"],
               "픽 스포트라이트 플레이트 — 팀·PICK 1·이름만 (역할군 괄호/직군 텍스트 0건 · %s)" % ci2["cardText"])
            ok(ci2["doors"] == 2 and ci2["plate"] == "none", "좌우 에너지 도어 셔터 2장 · 하단 명패는 사선 클립 대신 그라데이션 띠(클립패스 없음)")
            ok(ci2["border"] == "rgba(255, 255, 255, 0.18)" and "78, 161, 255" in ci2["shadow"],
               "블루 픽 컷인 카드 — 얇은 화이트 테두리 + 팀 컬러 글로우 (%s / %s)" % (ci2["border"], ci2["shadow"][:60]))
            ok("gradient" in (ci2["footBg"] or "") and ci2["footLine"] == "1px",
               "컷인 명패 — 아래에서 올라오는 어두운 그라데이션 띠 + 팀 컬러 1px 라인 (%s / %s)" % ((ci2["footBg"] or "")[:44], ci2["footLine"]))
            ok(ci2["picksFilled"] == 1, "픽 슬롯 즉시 반영")
            pg.wait_for_timeout(120)
            kpfx = pg.evaluate("""() => { const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard'), img = document.querySelector('#cutinImg');
              return { fx: BANPICK.cutin.fx.stats(), side: el.dataset.side, anim: getComputedStyle(card).animationName,
                raysAnim: getComputedStyle(document.querySelector('#cutinRays')).animationName, slashB: getComputedStyle(document.querySelector('#cutinSlash .sl-b')).display,
                slashA: getComputedStyle(document.querySelector('#cutinSlash .sl-a')).animationName, rayRaw: getComputedStyle(document.querySelector('#cutinRays')).backgroundImage,
                imgNat: img.naturalWidth + 'x' + img.naturalHeight, objPos: getComputedStyle(img).objectPosition };
            }""")
            ok(kpfx["fx"]["active"] is True and kpfx["fx"]["kind"] == "pick" and kpfx["fx"]["side"] == "blue" and kpfx["fx"]["frames"] > 0 and kpfx["fx"]["particles"] >= 60,
               "픽 Canvas 2D FX — 블루 팀색 에너지 스파크 %d개 · 프레임 %d · 픽셀 %d" % (kpfx["fx"]["particles"], kpfx["fx"]["frames"], kpfx["fx"]["pixels"]))
            ok("cutPickIn" in kpfx["anim"] and kpfx["raysAnim"] != "none" and kpfx["slashA"] != "none" and kpfx["slashB"] == "none",
               "픽 테마 — 팀색 3D 등장 · 방사형 빛줄기 · 단일 대각선 슬래시(붉은 X 없음)")
            ok("56, 189, 248" in (kpfx["rayRaw"] or ""), "픽 광선 색 — 블루 팀색 #38bdf8 (rgba(56, 189, 248, ...))")
            ok(kpfx["imgNat"] == "308x560" and kpfx["objPos"] == "50% 16%", "픽 세로 로딩 일러스트 308×560 · 얼굴 중심(%s)" % kpfx["objPos"])
            shot(pg, "05_cutin_pick_1600x900.png")
            pg.click("#cutinCard")
            pg.wait_for_timeout(60)

            # 연출 OFF → 건너뛰기 · localStorage 저장
            pg.click("#fxBtn")
            pg.wait_for_timeout(80)
            ok(pg.get_attribute("#fxBtn", "aria-pressed") == "false" and pg.evaluate("() => localStorage.getItem('sqgg_bp_fx')") == "0", "연출 OFF 토글 · localStorage 저장")
            click_champ(pg, "Nami")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => document.querySelector('#cutin').hidden") and state(pg)["picksFilled"] == 2, "연출 OFF — 컷인 없이 즉시 슬롯 반영")
            pg.reload(wait_until="domcontentloaded")
            pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pg.wait_for_timeout(500)
            ok(pg.get_attribute("#fxBtn", "aria-pressed") == "false", "새로고침 후에도 연출 OFF 유지")
            pg.click("#fxBtn")
            pg.wait_for_timeout(60)
            ok(pg.evaluate("() => localStorage.getItem('sqgg_bp_fx')") == "1", "연출 ON 복원 · 저장")
            # 임팩트 합성음 — 사운드 ON·커스텀 슬롯 비었을 때만 울리고(커스텀 슬롯이 있으면 그쪽이 우선), 음소거·BGM OFF 면 AudioContext 를 만들지도 않는다
            s0 = pg.evaluate("""() => ({
              noBtn: !document.querySelector('#sfxBtn'), noVol: !document.querySelector('#sfxVol'),
              synthRef: /AudioContext|webkitAudioContext/.test(document.documentElement.innerHTML),
              sound: BANPICK.cutin.sound(),
              flags: BANPICK.sfx.flags(), custom: ['ban','pick','ban3','pick3'].map(k => BANPICK.sfx.custom(k)),
              html: document.documentElement.innerHTML,
            })""")
            ok(s0["noBtn"] and s0["noVol"], "효과음 토글·슬라이더 제거됨")
            ok(s0["synthRef"] and s0["sound"]["hasCtx"] is False and s0["sound"]["plays"] == 0,
               "임팩트 합성음은 커스텀 슬롯이 없을 때만 — 커스텀 ban/pick 이 재생된 컷인에서는 AudioContext 0회 (plays=%d)" % s0["sound"]["plays"])
            # 커스텀 슬롯이 비어 있는 별도 컨텍스트 — 합성 임팩트 폴백 + 음소거·BGM OFF 차단
            ctxImp = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxImp.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','1'); localStorage.setItem('sqgg_bp_fx','1'); window.BANPICK_CUSTOM_SFX = { ban: null, pick: null, ban3: null, pick3: null };")
            pgImp, impErrs = open_page(ctxImp, url)
            pgImp.wait_for_timeout(500)
            imp0 = pgImp.evaluate("() => ({ on: BANPICK.sfx.soundOn(), s: BANPICK.cutin.sound() })")
            ok(imp0["on"] is True and imp0["s"]["hasCtx"] is False, "합성음 컨텍스트 — 사운드 ON 이지만 아직 컷인 전이라 AudioContext 미생성")
            pgImp.click("#bgmMute")
            pgImp.wait_for_timeout(80)
            impMute = pgImp.evaluate("() => ({ on: BANPICK.sfx.soundOn(), r: BANPICK.cutin.impact('ban'), s: BANPICK.cutin.sound() })")
            ok(impMute["on"] is False and impMute["r"] is False and impMute["s"]["plays"] == 0 and impMute["s"]["hasCtx"] is False,
               "음소거 ON — 임팩트 합성음 차단 (AudioContext 생성 0)")
            pgImp.click("#bgmMute")
            pgImp.wait_for_timeout(80)
            impMute2 = pgImp.evaluate("() => { BANPICK.bgm.pause(); const r = BANPICK.cutin.impact('pick'); const s = BANPICK.cutin.sound(); BANPICK.bgm.play(); return { on: BANPICK.sfx.soundOn(), r: r, plays: s.plays }; }")
            ok(impMute2["r"] is False and impMute2["plays"] == 0, "BGM OFF(일시정지) — 임팩트 합성음도 차단")
            click_champ(pgImp, "Darius")
            pgImp.wait_for_timeout(260)
            impOn = pgImp.evaluate("""() => ({ on: BANPICK.sfx.soundOn(), s: BANPICK.cutin.sound(), fx: BANPICK.cutin.fx.stats(), cut: BANPICK.cutin.current() })""")
            ok(impOn["on"] is True and impOn["s"]["hasCtx"] is True and impOn["s"]["plays"] >= 1 and impOn["s"]["last"] and impOn["s"]["last"]["theme"] == "ban",
               "커스텀 슬롯 없음 + 사운드 ON → 밴 컷인에서 짧은 합성 임팩트 1회 (plays=%d · theme=%s)" % (impOn["s"]["plays"], (impOn["s"]["last"] or {}).get("theme")))
            ok(impOn["fx"]["active"] is True and impOn["fx"]["kind"] == "ban" and impOn["fx"]["frames"] > 0 and impOn["fx"]["pixels"] > 0,
               "컷인과 함께 Canvas 2D FX 가동 (프레임 %d · 픽셀 %d)" % (impOn["fx"]["frames"], impOn["fx"]["pixels"]))
            pgImp.evaluate("() => BANPICK.cutin.close()")
            pgImp.wait_for_timeout(120)
            impClosed = pgImp.evaluate("() => ({ fx: BANPICK.cutin.fx.stats(), hidden: document.querySelector('#cutin').hidden })")
            ok(impClosed["hidden"] is True and impClosed["fx"]["active"] is False and impClosed["fx"]["particles"] == 0 and impClosed["fx"]["pixels"] == 0,
               "컷인 닫힘 직후 FX 정리 — rAF 중지 · 파티클 0 · 캔버스 픽셀 0")
            ok(len(impErrs) == 0, "임팩트 합성음 경로 콘솔 오류 0 %s" % impErrs[:2])
            pgImp.close(); ctxImp.close()
            want_sfx = {k: "assets/banpick/sfx/%s.mp3?v=20270102_449" % k for k in ("ban", "pick", "ban3", "pick3")}
            ok(s0["flags"] == want_sfx and s0["custom"] == [want_sfx[k] for k in ("ban", "pick", "ban3", "pick3")],
               "사용자 커스텀 효과음 4종 슬롯 연결 — ban·pick·ban3·pick3 (?v=20270102_449)")
            ok("sfx_ban.mp3" not in s0["html"] and "sfx_pick.mp3" not in s0["html"], "구 합성 효과음 파일명 하드코딩 없음")
            ok(len(errs) == 0, "컷인·토글 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxh.close()

            # prefers-reduced-motion 존중
            ctxr = new_ctx(b, viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
            pg, errs = open_page(ctxr, url)
            click_champ(pg, "Aatrox")
            pg.wait_for_timeout(150)
            ok(pg.evaluate("() => document.querySelector('#cutin').hidden") and state(pg)["bansFilled"] == 1, "prefers-reduced-motion — 컷인 건너뛰고 즉시 반영")
            ok(len(errs) == 0, "reduced-motion 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxr.close()

            # ── L HUD · 타임라인 · 프리뷰/확정 · 밴 없음 ─────────────────
            print("[L] HUD · 20턴 타임라인 · 선택 프리뷰")
            ctxl = new_ctx(b, viewport={"width": 1600, "height": 900})
            pg, errs = open_page(ctxl, url)
            pg.wait_for_timeout(800)
            l0 = pg.evaluate("""() => ({
              turn: document.querySelector('#app').dataset.turn,
              cap: document.querySelector('#turnCap').textContent,
              now: document.querySelector('#turnNow').textContent.trim(),
              badge: document.querySelector('#ruleBadge').textContent,
              cells: document.querySelectorAll('#tlTrack .tl-cell').length,
              groups: [...document.querySelectorAll('#tlTrack .tl-lbl')].map(e => e.textContent),
              cur: [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i),
              tlW: Math.round(document.querySelector('#timeline').getBoundingClientRect().width),
              vw: window.innerWidth,
              cols: getComputedStyle(document.querySelector('#champGrid')).gridTemplateColumns.split(' ').length,
              noBan: !document.querySelector('#noBanBtn').hidden,
              confirmDisabled: document.querySelector('#confirmBtn').disabled,
              topPreview: !!document.querySelector('#selBar'),
            })""")
            ok(l0["turn"] == "blue" and l0["cap"] == "BLUE TEAM · BAN 01" and "블루팀 1밴 차례" in l0["now"], "턴 표시줄 캡션·현재 턴 (%s / %s)" % (l0["cap"], l0["now"]))
            ok(l0["badge"] == "표준", "규칙 배지 표준")
            ok(l0["cells"] == 20 and l0["groups"] == ["BAN 1", "PICK 1", "BAN 2", "PICK 2"], "타임라인 20칸 · BAN 1/PICK 1/BAN 2/PICK 2 그룹")
            ok(l0["cur"] == ["0"] and l0["tlW"] >= l0["vw"] - 1, "첫 턴 칸 강조 · 타임라인 풀폭 (%dpx)" % l0["tlW"])
            ok(l0["cols"] == 7, "데스크톱 챔피언 그리드 7열 고정 (%d)" % l0["cols"])
            ok(l0["noBan"] and l0["confirmDisabled"] and not l0["topPreview"], "밴 턴: '밴 없음' 노출 · 확정 버튼 비활성 · 상단 SELECTED CHAMPION 프리뷰 배너 없음")

            # 호버는 카드 스타일 + 미리보기 리액션만 — 대기/확정 상태를 만들지 않는다
            pg.hover('#champGrid .champ[data-champ="Aatrox"]')
            pg.wait_for_timeout(120)
            lh = pg.evaluate("""() => ({ slotPend: document.querySelectorAll('.slot.pending').length,
              btn: document.querySelector('#confirmBtn').textContent, dis: document.querySelector('#confirmBtn').disabled,
              pending: BANPICK.state().pending,
              tr: getComputedStyle(document.querySelector('#champGrid .champ[data-champ="Aatrox"]')).transform,
              sh: getComputedStyle(document.querySelector('#champGrid .champ[data-champ="Aatrox"]')).boxShadow,
              rad: getComputedStyle(document.querySelector('#champGrid .champ[data-champ="Aatrox"] .cface')).borderTopLeftRadius })""")
            ok(lh["slotPend"] == 0 and lh["dis"] and lh["btn"] == "챔피언을 선택하세요" and lh["pending"] is None,
               "호버는 카드 강조만 — 호버로는 대기/확정되지 않는다 (확정 버튼 비활성 '%s')" % lh["btn"])
            ok(lh["tr"] != "none" and "242, 210, 122" in lh["sh"] and lh["rad"] == "7px", "챔피언 카드 호버 — 골드 이중 림 + 마이크로 리프트 + 둥근 카드 (%s / %s)" % (lh["tr"], lh["rad"]))

            # 1단계 — 챔피언 클릭 → pending (턴은 아직 넘어가지 않는다)
            select_champ(pg, "Aatrox")
            pg.wait_for_timeout(120)
            l1 = pg.evaluate("""() => { const s = document.querySelector('.slot.ban[data-side="blue"][data-idx="0"]'); return { btn: document.querySelector('#confirmBtn').textContent, dis: document.querySelector('#confirmBtn').disabled,
              pending: BANPICK.state().pending,
              bans: document.querySelectorAll('.slot.ban.filled').length, turn: document.querySelector('#app').dataset.turn,
              tilePending: !!document.querySelector('#champGrid .champ[data-champ="Aatrox"]').classList.contains('pending'),
              slotPend: s.classList.contains('pending'), slotSrc: (s.querySelector('img').getAttribute('src') || ''),
              anim: getComputedStyle(s).animationName, imgAnim: getComputedStyle(s.querySelector('img')).animationName,
              topPreview: !!document.querySelector('#selBar'),
              barKind: document.querySelector('#confirmBar').dataset.kind,
              cancelShown: !document.querySelector('#cancelSelBtn').hidden,
              cutHidden: document.querySelector('#cutin').hidden }; }""")
            ok(l1["btn"] == "아트록스 밴하기" and not l1["dis"] and l1["pending"] == "Aatrox"
               and l1["bans"] == 0 and l1["turn"] == "blue" and l1["tilePending"] and l1["barKind"] == "ban" and l1["cancelShown"] and l1["cutHidden"]
               and l1["slotPend"] and "Aatrox.png" in l1["slotSrc"] and not l1["topPreview"],
               "1단계 — 챔피언 클릭 → 블루 1밴 슬롯에 대기(pending) 초상화 표시 + '<챔피언> 밴하기' 활성 · 아직 밴 확정/턴 전환/컷인 없음 (%s)" % l1["btn"])
            ok(l1["anim"] != "none" and l1["imgAnim"] != "none", "대기 슬롯 깜빡임 애니메이션 — 밴 슬롯 %s · 초상화 %s" % (l1["anim"], l1["imgAnim"]))
            pg.click("#confirmBtn")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => BANPICK.state().sets[0].bans.blue[0]") == "Aatrox", "2단계 — 확정 버튼으로 밴 확정")
            pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(60)
            l2 = pg.evaluate("""() => ({ turn: document.querySelector('#app').dataset.turn,
              cap: document.querySelector('#turnCap').textContent,
              cellFilled: document.querySelector('#tlTrack .tl-cell[data-i="0"]').classList.contains('filled'),
              cellSrc: document.querySelector('#tlTrack .tl-cell[data-i="0"] img').getAttribute('src'),
              cur: [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i),
              slotSrc: document.querySelector('.slot.ban[data-side="blue"][data-idx="0"] img').getAttribute('src') })""")
            ok(l2["turn"] == "red" and l2["cap"] == "RED TEAM · BAN 01", "다음 턴 레드 — 강조색·캡션 전환 (%s)" % l2["cap"])
            ok(l2["cellFilled"] and "Aatrox.png" in l2["cellSrc"] and l2["cur"] == ["1"], "타임라인 진행 칸에 초상화 썸네일 · 현재 칸 이동")
            ok(l2["slotSrc"] and "Aatrox.png" in l2["slotSrc"], "팀 보드 밴 슬롯 초상화")

            # 밴 없음
            pg.click("#noBanBtn")
            pg.wait_for_timeout(100)
            l3 = pg.evaluate("""() => ({ sk: BANPICK.state().sets[0].skips.red[0], cell: document.querySelector('#tlTrack .tl-cell[data-i="1"]').classList.contains('skip'),
              cur: [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i),
              slot: document.querySelector('.slot.ban[data-side="red"][data-idx="0"]').classList.contains('skipped'),
              hash: BANPICK.decodeState(BANPICK.shareUrl().split('#b=')[1]).sets[0].skips.red[0] })""")
            ok(l3["sk"] and l3["cell"] and l3["slot"] and l3["cur"] == ["2"], "밴 없음 — 건너뛰기 슬롯/타임라인 표시 · 다음 턴 진행")
            ok(l3["hash"] is True, "밴 없음 상태도 공유 해시에 보존")
            pg.click("#undoBtn")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => BANPICK.state().sets[0].skips.red[0]") is False and pg.evaluate("() => [...document.querySelectorAll('#tlTrack .tl-cell.cur')].map(e => e.dataset.i)") == ["1"], "되돌리기로 밴 없음 취소")

            # 진행 중 화면 (밴 6개 후 픽 차례)
            for cid in ["Ahri", "Jinx", "Lulu", "Zed", "LeeSin"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(30)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(60)
            l4a = pg.evaluate("() => ({ btn: document.querySelector('#confirmBtn').textContent, dis: document.querySelector('#confirmBtn').disabled, barKind: document.querySelector('#confirmBar').dataset.kind })")
            ok(l4a["btn"] == "챔피언을 선택하세요" and l4a["dis"] and l4a["barKind"] == "pick", "픽 턴 미선택 — 하단 확정 버튼 '챔피언을 선택하세요' 비활성")
            select_champ(pg, "Darius")
            pg.wait_for_timeout(150)
            l4 = pg.evaluate("""() => ({
              cap: document.querySelector('#turnCap').textContent,
              now: document.querySelector('#turnNow').textContent.trim(),
              btn: document.querySelector('#confirmBtn').textContent,
              noBanHidden: document.querySelector('#noBanBtn').hidden,
              activePick: [...document.querySelectorAll('.slot.pick.active')].map(s => s.dataset.side + ':' + s.dataset.idx),
              pstat: document.querySelector('.slot.pick.active .pstat') ? document.querySelector('.slot.pick.active .pstat').textContent : '',
              anim: document.querySelector('.slot.pick.active') ? getComputedStyle(document.querySelector('.slot.pick.active')).animationName : '',
            })""")
            ok(l4["cap"] == "BLUE TEAM · PICK 01" and "블루팀 1픽 차례" in l4["now"], "픽 차례 캡션·턴 표시 (%s / %s)" % (l4["cap"], l4["now"]))
            ok(l4["btn"] == "다리우스 픽하기" and l4["noBanHidden"], "픽 턴 선택 후 — '다리우스 픽하기' 활성 · 밴 턴이 아니면 '밴 없음' 숨김")
            ok(l4["activePick"] == ["blue:0"] and l4["pstat"] == "선택 중...", "현재 픽 슬롯 '선택 중...' 표시 (%s)" % l4["activePick"])
            ok(l4["anim"] != "none", "현재 슬롯 펄스 애니메이션 (%s)" % l4["anim"])
            shot(pg, "03_inprogress_1600x900.png")
            ok(len(errs) == 0, "HUD·타임라인 콘솔 오류 0 %s" % errs[:2])

            # 방 만들기(로비)
            pg.click("#roomBtn")
            pg.wait_for_timeout(300)
            lb0 = pg.evaluate("""() => ({ open: BANPICK.lobby.isOpen(), create: document.querySelector('#lobby').textContent.indexOf('CREATE ROOM') >= 0,
              start: !!document.querySelector('#lobbyStart'), boDis: [...document.querySelectorAll('#lbBo .lb-opt')].every(b => b.disabled) })""")
            ok(lb0["open"] and lb0["create"] and lb0["start"], "방 만들기 로비 열림 · CREATE ROOM 카드")
            ok(lb0["boDis"], "표준 규칙에서는 시리즈 선택 잠금")
            ok(len(pg.evaluate(EMO_JS)) == 0, "로비 화면 UI 이모지 0")
            shot(pg, "02_lobby_1600x900.png")
            pg.click('#lbMode .lb-opt[data-lbmode="fearless"]')
            pg.click('#lbBo .lb-opt[data-lbbo="3"]')
            pg.click('#lbTimer .lb-opt[data-lbtimer="off"]')
            pg.click('#lbNoban .lb-opt[data-lbnoban="off"]')   # 이 절은 표준 밴픽 단계 검증 — 노밴룰 끄고 시작
            pg.wait_for_timeout(80)
            pg.click("#lobbyStart")
            pg.wait_for_timeout(200)
            lb1 = pg.evaluate("""() => ({ open: BANPICK.lobby.isOpen(), mode: BANPICK.state().mode, bo: BANPICK.state().bo,
              timer: document.querySelector('#timerBtn').getAttribute('aria-checked'), badge: document.querySelector('#ruleBadge').textContent,
              chip: document.querySelector('#setChip').textContent, boHidden: document.querySelector('#boWrap').hidden,
              cur: document.querySelector('#tlTrack .tl-cell.cur') ? document.querySelector('#tlTrack .tl-cell.cur').dataset.i : null })""")
            ok(not lb1["open"] and lb1["mode"] == "fearless" and lb1["bo"] == 3 and lb1["badge"] == "피어리스 Bo3", "바로 시작 — 하드 피어리스 Bo3 적용 (%s)" % lb1["badge"])
            ok(lb1["chip"] == "세트 1 / 3" and not lb1["boHidden"] and lb1["timer"] == "false" and lb1["cur"] == "0", "세트 표시·타이머 끄기·1턴부터 시작")
            pg.goto(url + "#room", wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pg.wait_for_timeout(400)
            ok(pg.evaluate("() => BANPICK.lobby.isOpen()"), "#room 주소로 로비 바로 열기")
            pg.click("#lobbyResume")
            pg.wait_for_timeout(100)
            ok(pg.evaluate("() => !BANPICK.lobby.isOpen()"), "이어서 진행 — 로비 닫힘")
            pg.close()
            ctxl.close()

            # ── M 레이아웃 — 1280×800 · 1600×900 · 390×844 ──────────────
            print("[M] 레이아웃 1280×800 / 1600×900 / 390×844")
            ctxa = new_ctx(b, viewport={"width": 1280, "height": 800})
            pg, errs = open_page(ctxa, url)
            pg.wait_for_timeout(900)
            m0 = pg.evaluate("""() => ({
              sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
              sh: document.documentElement.scrollHeight,
              cols: getComputedStyle(document.querySelector('#champGrid')).gridTemplateColumns.split(' ').length,
              bw: Math.round(document.querySelector('#bluePanel').getBoundingClientRect().width),
              ctrls: ['#bgmPrev','#bgmPlay','#bgmNext','#bgmMute','#castBtn','#fxBtn','#pauseBtn','#undoBtn','#resetBtn','#shareTopBtn'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom)]; }),
              bgm: (() => { const r = document.querySelector('#bgmBar').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom), getComputedStyle(document.querySelector('#bgmName')).display, getComputedStyle(document.querySelector('#bgmVol')).display]; })(),
            })""")
            ok(m0["sw"] <= m0["cw"] and m0["sh"] <= 802, "1280×800 한 화면 · 가로 넘침 0 (높이 %d)" % m0["sh"])
            ok(m0["cols"] == 7 and m0["bw"] == 268, "1280 그리드도 7열 고정 · 팀 패널 268 (%d열/%dpx)" % (m0["cols"], m0["bw"]))
            ok(all(0 <= c[0] and c[1] <= 1280 and c[3] <= 60 for c in m0["ctrls"]), "헤더 제어(BGM·중계·연출·일시정지·무르기·초기화·공유)가 화면 안에 노출")
            ok(m0["bgm"][0] >= 0 and m0["bgm"][1] <= 1280 and m0["bgm"][2] >= 0 and m0["bgm"][3] <= 46 and m0["bgm"][4] != "none" and m0["bgm"][5] != "none", "1280×800 BGM 바(곡명·볼륨 포함) 화면 안에 노출")
            shot(pg, "07_board_initial_1280x800.png")
            for cid in ["Aatrox", "Ahri", "Jinx", "Lulu", "Zed", "LeeSin", "Nami", "Jax"]:
                click_champ(pg, cid)
                pg.wait_for_timeout(30)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(120)
            pg.hover('#champGrid .champ[data-champ="Darius"]')
            pg.wait_for_timeout(150)
            ok(no_overflow(pg) and pg.evaluate("() => document.documentElement.scrollHeight <= 802"), "1280×800 진행 중에도 한 화면")
            shot(pg, "08_inprogress_1280x800.png")
            ok(len(errs) == 0, "1280 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxa.close()

            ctxb2 = new_ctx(b, viewport={"width": 1600, "height": 900})
            pg, errs = open_page(ctxb2, url)
            pg.wait_for_timeout(700)
            b16 = pg.evaluate("""() => { const r = document.querySelector('#bgmBar').getBoundingClientRect();
              return { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom),
                name: getComputedStyle(document.querySelector('#bgmName')).display, vol: getComputedStyle(document.querySelector('#bgmVol')).display }; }""")
            ok(no_overflow(pg) and pg.evaluate("() => document.documentElement.scrollHeight <= 902"), "1600×900 한 화면 · 가로 넘침 0")
            ok(b16["l"] >= 0 and b16["r"] <= 1600 and b16["t"] >= 0 and b16["b"] <= 46 and b16["name"] != "none" and b16["vol"] != "none", "1600×900 BGM 바 곡명·볼륨까지 화면 안에 노출")
            shot(pg, "11_board_initial_1600x900.png")
            pg.close()
            ctxb2.close()

            ctxm2 = new_ctx(b, viewport={"width": 390, "height": 844})
            pg, errs = open_page(ctxm2, url)
            pg.wait_for_timeout(600)
            ok(no_overflow(pg), "390 첫 화면 가로 넘침 0 (타임라인 가로 스크롤 포함)")
            bm = pg.evaluate("""() => { const r = document.querySelector('#bgmBar').getBoundingClientRect();
              const p = document.querySelector('#bgmPlay').getBoundingClientRect();
              const c = document.querySelector('#castBtn').getBoundingClientRect();
              return { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), pw: Math.round(p.width), ph: Math.round(p.height), vw: window.innerWidth,
                cl: Math.round(c.left), cr: Math.round(c.right), cw: Math.round(c.width), ch: Math.round(c.height) }; }""")
            ok(bm["l"] >= 0 and bm["r"] <= bm["vw"] and bm["pw"] >= 24 and bm["ph"] >= 24, "390 BGM 바 화면 안 · 재생 버튼 터치 크기 (%d~%d / %d×%d)" % (bm["l"], bm["r"], bm["pw"], bm["ph"]))
            ok(bm["cl"] >= 0 and bm["cr"] <= bm["vw"] and bm["cw"] >= 24 and bm["ch"] >= 24, "390 중계 토글 화면 안 · 터치 크기 (%d~%d / %d×%d)" % (bm["cl"], bm["cr"], bm["cw"], bm["ch"]))
            if pg.evaluate("() => BANPICK.bgm.playing()"):
                pg.click("#bgmPlay")  # 기본 ON → OFF
                pg.wait_for_timeout(150)
            pg.click("#bgmPlay")
            pg.wait_for_timeout(500)
            ok(pg.evaluate("() => BANPICK.bgm.playing() && !BANPICK.bgm.audio().paused"), "390 에서도 BGM 재생 버튼이 동작한다")
            pg.click("#bgmPlay")
            pg.wait_for_timeout(120)
            shot(pg, "09_mobile_initial_390x844.png")
            pg.click("#roomBtn")
            pg.wait_for_timeout(250)
            ok(no_overflow(pg) and pg.evaluate("() => BANPICK.lobby.isOpen()"), "390 로비 가로 넘침 0")
            pg.click("#lobbyClose")
            pg.wait_for_timeout(120)
            click_champ(pg, "Darius")
            pg.wait_for_timeout(150)
            cm = pg.evaluate("""() => { const r = document.querySelector('#cutinCard').getBoundingClientRect();
              return { w: Math.round(r.width), h: Math.round(r.height), vw: window.innerWidth, vh: window.innerHeight, sw: document.documentElement.scrollWidth }; }""")
            ok(cm["w"] < 300 and cm["h"] < 500 and cm["w"] <= cm["vw"] and cm["h"] <= cm["vh"] and cm["sw"] <= cm["vw"], "390 컷인 카드 축소·화면 안 (%dx%d)" % (cm["w"], cm["h"]))
            shot(pg, "10_mobile_cutin_ban_390x844.png")
            pg.click("#cutinCard")
            pg.wait_for_timeout(80)
            ok(no_overflow(pg), "390 컷인 후 가로 넘침 0")
            ok(len(pg.evaluate(EMO_JS)) == 0 and len(errs) == 0, "390 이모지 0 · 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxm2.close()

            # ── O BGM 플레이어 — 내장 2곡 · 트랙 전환 · 볼륨 저장 · PICK 2 자동 전환 ──
            print("[O] BGM 플레이어")
            ctxn = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxn.add_init_script("if (localStorage.getItem('sqgg_bp_cast') === null) localStorage.setItem('sqgg_bp_cast', '0');")
            pg, errs = open_page(ctxn, url)
            pg.wait_for_timeout(600)
            n0 = pg.evaluate("""() => {
              const bar = document.querySelector('#bgmBar'), cb = document.querySelector('#castBtn');
              const br = bar.getBoundingClientRect(), cr = cb.getBoundingClientRect();
              const btns = ['#bgmPrev','#bgmPlay','#bgmNext','#bgmMute'].map(s => document.querySelector(s));
              const a = BANPICK.bgm.audio();
              return {
                inHud: !!bar.closest('.hud-ctrls'),
                gap: Math.round(cr.left - br.right),
                sameRow: Math.abs(br.top - cr.top) < 2,
                svgBtns: btns.filter(b => b && b.querySelectorAll('svg').length > 0).length,
                imgs: bar.querySelectorAll('img').length,
                text: bar.textContent.replace(/\\s+/g, ' ').trim(),
                name: document.querySelector('#bgmName').textContent,
                vol: document.querySelector('#bgmVol').value,
                volType: document.querySelector('#bgmVol').type,
                mutePressed: document.querySelector('#bgmMute').getAttribute('aria-pressed'),
                playing: BANPICK.bgm.playing(),
                paused: a ? a.paused : null,
                blocked: BANPICK.bgm.blocked(),
                armed: BANPICK.bgm.armed(),
                barPlaying: bar.classList.contains('playing'),
                label: document.querySelector('#bgmPlay').getAttribute('aria-label'),
                ls: [localStorage.getItem('sqgg_bp_bgm'), localStorage.getItem('sqgg_bp_bgm_vol'), localStorage.getItem('sqgg_bp_bgm_track')],
                bgmLeft: Math.round(br.left), bgmRight: Math.round(br.right), vw: window.innerWidth,
                tracks: BANPICK.bgm.tracks.map(t => t.title),
              };
            }""")
            ok(n0["inHud"] and n0["sameRow"] and 0 <= n0["gap"] <= 16, "BGM 바가 상단 HUD 중계 토글 바로 옆 같은 줄 (%dpx 간격)" % n0["gap"])
            ok(n0["svgBtns"] == 4 and n0["imgs"] == 0, "이전·재생·다음·음소거 모두 인라인 SVG 아이콘 (이미지 0)")
            ok(n0["name"] == "01. Draft Protocol" and "01. Draft Protocol" in n0["text"] and n0["volType"] == "range" and n0["vol"] == "60", "곡명 01. Draft Protocol · 볼륨 슬라이더(기본 60)")
            ok(n0["mutePressed"] == "false" and n0["playing"] is True and n0["ls"] == [None, None, None], "BGM 기본값 ON — 저장값 없음 · ON 상태 유지")
            ok(n0["barPlaying"] and n0["label"] == "BGM 일시정지" and ((not n0["paused"]) or (n0["blocked"] and n0["armed"])), "기본 ON 표시(이퀄라이저·일시정지 라벨) · 자동재생 차단 시 ON 유지 + armed")
            ok(n0["tracks"] == ["01. Draft Protocol", "02. Final Lock"], "내장 트랙 2곡 (%s)" % n0["tracks"])
            ok(n0["bgmLeft"] >= 0 and n0["bgmRight"] <= n0["vw"], "1600 BGM 바 화면 안")
            ok(EMO_RE.search(n0["text"]) is None and len(pg.evaluate(EMO_JS)) == 0, "BGM 바·화면 UI 이모지 0")

            # 기본 ON → 재생/일시정지 버튼 한 번 누르면 OFF (명시적 0 저장)
            pg.click("#bgmPlay")
            pg.wait_for_timeout(180)
            off0 = pg.evaluate("() => ({ playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, ls: localStorage.getItem('sqgg_bp_bgm'), barPlaying: document.querySelector('#bgmBar').classList.contains('playing'), armed: BANPICK.bgm.armed() })")
            ok(not off0["playing"] and off0["paused"] and off0["ls"] == "0" and not off0["barPlaying"] and not off0["armed"], "기본 ON 에서 재생 버튼 클릭 → 일시정지(OFF) · sqgg_bp_bgm=0 저장")

            # 다시 재생 버튼 클릭 → 즉시 재생
            pg.click("#bgmPlay")
            pg.wait_for_timeout(700)
            p1 = pg.evaluate("""() => { const a = BANPICK.bgm.audio(); return { playing: BANPICK.bgm.playing(), paused: a.paused, ct: a.currentTime, dur: a.duration, src: a.currentSrc, ls: localStorage.getItem('sqgg_bp_bgm'), barPlaying: document.querySelector('#bgmBar').classList.contains('playing'), label: document.querySelector('#bgmPlay').getAttribute('aria-label') }; }""")
            ok(p1["playing"] and not p1["paused"] and p1["ct"] > 0.1, "재생 버튼 클릭 → 즉시 재생 (t=%.2fs / %.1fs곡)" % (p1["ct"], p1["dur"]))
            ok(p1["src"].endswith("/assets/banpick/bgm_01.mp3") and p1["ls"] == "1", "1번 곡(bgm_01.mp3) 재생 · sqgg_bp_bgm=1 저장")
            ok(p1["barPlaying"] and p1["label"] == "BGM 일시정지", "재생 중 표시(이퀄라이저·일시정지 라벨)")

            # 다음 · 이전 곡 전환
            pg.click("#bgmNext")
            pg.wait_for_timeout(500)
            p2 = pg.evaluate("""() => { const a = BANPICK.bgm.audio(); return { idx: BANPICK.bgm.trackIndex(), name: document.querySelector('#bgmName').textContent, ls: localStorage.getItem('sqgg_bp_bgm_track'), playing: BANPICK.bgm.playing(), paused: a.paused, src: a.currentSrc, ct: a.currentTime }; }""")
            ok(p2["idx"] == 1 and p2["name"] == "02. Final Lock" and p2["ls"] == "1", "다음 곡 → 02. Final Lock · sqgg_bp_bgm_track=1 저장")
            ok(p2["playing"] and not p2["paused"] and p2["src"].endswith("/assets/banpick/bgm_02.mp3") and p2["ct"] > 0.05, "트랙을 바꿔도 재생이 이어진다 (bgm_02.mp3)")
            pg.click("#bgmPrev")
            pg.wait_for_timeout(350)
            p3 = pg.evaluate("() => ({ idx: BANPICK.bgm.trackIndex(), name: document.querySelector('#bgmName').textContent, ls: localStorage.getItem('sqgg_bp_bgm_track'), playing: BANPICK.bgm.playing() })")
            ok(p3["idx"] == 0 and p3["name"] == "01. Draft Protocol" and p3["ls"] == "0" and p3["playing"], "이전 곡 → 01. Draft Protocol · sqgg_bp_bgm_track=0")

            # 일시정지 토글
            pg.click("#bgmPlay")
            pg.wait_for_timeout(150)
            p4 = pg.evaluate("() => ({ playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, ls: localStorage.getItem('sqgg_bp_bgm'), barPlaying: document.querySelector('#bgmBar').classList.contains('playing') })")
            ok(not p4["playing"] and p4["paused"] and p4["ls"] == "0" and not p4["barPlaying"], "다시 누르면 일시정지 · sqgg_bp_bgm=0 저장")
            pg.click("#bgmPlay")
            pg.wait_for_timeout(400)

            # 볼륨 · 음소거
            pg.eval_on_selector("#bgmVol", "el => { el.value = 35; el.dispatchEvent(new Event('input', {bubbles: true})); }")
            pg.wait_for_timeout(80)
            v1 = pg.evaluate("() => ({ ls: localStorage.getItem('sqgg_bp_bgm_vol'), av: BANPICK.bgm.audio().volume, api: BANPICK.bgm.volume() })")
            ok(v1["ls"] == "35" and abs(v1["av"] - 0.35) < 0.01 and abs(v1["api"] - 0.35) < 0.01, "BGM 볼륨 슬라이더 → 오디오 볼륨 0.35 · sqgg_bp_bgm_vol=35 저장")
            pg.click("#bgmMute")
            pg.wait_for_timeout(80)
            m1 = pg.evaluate("() => ({ m: BANPICK.bgm.muted(), am: BANPICK.bgm.audio().muted, pressed: document.querySelector('#bgmMute').getAttribute('aria-pressed') })")
            ok(m1["m"] and m1["am"] and m1["pressed"] == "true", "음소거 버튼 → 오디오 muted · aria-pressed=true")
            pg.click("#bgmMute")
            pg.wait_for_timeout(80)
            m2 = pg.evaluate("() => ({ m: BANPICK.bgm.muted(), am: BANPICK.bgm.audio().muted, pressed: document.querySelector('#bgmMute').getAttribute('aria-pressed') })")
            ok(not m2["m"] and not m2["am"] and m2["pressed"] == "false", "음소거 해제")

            # 곡이 끝나면 다음 곡으로 루프
            pg.evaluate("() => { const a = BANPICK.bgm.audio(); a.currentTime = Math.max(0, a.duration - 0.35); }")
            try:
                pg.wait_for_function("() => BANPICK.bgm.trackIndex() === 1 && BANPICK.bgm.playing()", timeout=5000)
                pg.wait_for_timeout(300)
                lp = pg.evaluate("() => ({ idx: BANPICK.bgm.trackIndex(), name: document.querySelector('#bgmName').textContent, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, ct: BANPICK.bgm.audio().currentTime, src: BANPICK.bgm.audio().currentSrc })")
                ok(lp["idx"] == 1 and lp["name"] == "02. Final Lock" and lp["playing"] and not lp["paused"] and lp["ct"] > 0.05 and lp["src"].endswith("/assets/banpick/bgm_02.mp3"), "곡이 끝나면 다음 곡으로 자동 루프 (02. Final Lock)")
            except Exception as ex:
                ok(False, "곡이 끝나면 다음 곡으로 자동 루프 (%s)" % str(ex)[:80])

            # PICK 2 진입 시 재생 중 → 2번 곡 자동 전환
            pg.click("#bgmPrev")
            pg.wait_for_timeout(250)
            pg.click("#resetBtn")
            pg.wait_for_timeout(150)
            ok(pg.evaluate("() => BANPICK.bgm.trackIndex() === 0 && BANPICK.bgm.playing()") and state(pg)["turn"] == "1 / 20", "준비: 1번 곡 재생 중 · 1턴으로 초기화")
            for _ in range(16):
                st = state(pg)
                click_champ(pg, st["avail"][0])
                pg.wait_for_timeout(15)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(350)
            sw = pg.evaluate("""() => ({ phase: document.querySelector('#phaseLabel').textContent, idx: BANPICK.bgm.trackIndex(),
              name: document.querySelector('#bgmName').textContent, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused,
              src: BANPICK.bgm.audio().currentSrc, ct: BANPICK.bgm.audio().currentTime, lsTrack: localStorage.getItem('sqgg_bp_bgm_track') })""")
            ok(sw["phase"] == "2차 픽" and sw["idx"] == 1 and sw["name"] == "02. Final Lock" and sw["playing"] and not sw["paused"] and sw["src"].endswith("/assets/banpick/bgm_02.mp3"), "PICK 2 진입 → 재생 중이면 02. Final Lock 으로 자동 전환")
            ok(sw["lsTrack"] == "1", "자동 전환 트랙도 sqgg_bp_bgm_track=1 저장")
            ok(len(errs) == 0, "BGM 재생·전환 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxn.close()

            # 일시정지 상태로 PICK 2 진입 — 방해 금지 + 새로고침 복원
            ctxn2 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxn2.add_init_script("if (localStorage.getItem('sqgg_bp_cast') === null) localStorage.setItem('sqgg_bp_cast', '0');")
            pg, errs = open_page(ctxn2, url)
            pg.wait_for_timeout(500)
            if pg.evaluate("() => BANPICK.bgm.playing()"):
                pg.click("#bgmPlay")  # 기본 ON → 명시적 일시정지(OFF)
                pg.wait_for_timeout(150)
            for _ in range(16):
                st = state(pg)
                click_champ(pg, st["avail"][0])
                pg.wait_for_timeout(15)
                pg.evaluate("() => window.BANPICK.cutin.close()")
            pg.wait_for_timeout(300)
            q = pg.evaluate("""() => ({ phase: document.querySelector('#phaseLabel').textContent, idx: BANPICK.bgm.trackIndex(),
              name: document.querySelector('#bgmName').textContent, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused,
              ls: localStorage.getItem('sqgg_bp_bgm'), lsTrack: localStorage.getItem('sqgg_bp_bgm_track') })""")
            ok(q["phase"] == "2차 픽" and q["idx"] == 0 and q["name"] == "01. Draft Protocol" and not q["playing"] and q["paused"] and q["ls"] == "0", "일시정지 상태로 PICK 2 진입 — 트랙 전환·재생 없음 (방해 금지)")

            # 저장값: 재생 1 · 볼륨 40 · 트랙 1 로 만들어 새로고침
            pg.eval_on_selector("#bgmVol", "el => { el.value = 40; el.dispatchEvent(new Event('input', {bubbles: true})); }")
            pg.click("#bgmNext")
            pg.wait_for_timeout(150)
            pg.click("#bgmPlay")
            pg.wait_for_timeout(350)
            pre = pg.evaluate("() => [localStorage.getItem('sqgg_bp_bgm'), localStorage.getItem('sqgg_bp_bgm_vol'), localStorage.getItem('sqgg_bp_bgm_track')]")
            ok(pre == ["1", "40", "1"], "저장 상태 — 재생 1 · 볼륨 40 · 트랙 1 (%s)" % pre)
            pg.reload(wait_until="domcontentloaded")
            pg.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pg.wait_for_timeout(500)
            pg.wait_for_timeout(400)
            rl = pg.evaluate("() => ({ name: document.querySelector('#bgmName').textContent, vol: document.querySelector('#bgmVol').value, playing: BANPICK.bgm.playing(), paused: BANPICK.bgm.audio().paused, blocked: BANPICK.bgm.blocked(), ls: localStorage.getItem('sqgg_bp_bgm'), idx: BANPICK.bgm.trackIndex() })")
            ok(rl["name"] == "02. Final Lock" and rl["vol"] == "40" and rl["idx"] == 1 and rl["playing"] and rl["ls"] == "1", "새로고침 — 트랙·볼륨 복원 · 저장된 ON 상태 유지")
            ok((not rl["paused"]) or rl["blocked"], "저장된 ON 상태 — 자동재생 성공 또는 차단 시 blocked")
            if rl["paused"]:
                pg.keyboard.press("Shift")  # 첫 keydown 제스처 → unlock
                pg.wait_for_timeout(500)
            rl2 = pg.evaluate("() => { const a = BANPICK.bgm.audio(); return { playing: BANPICK.bgm.playing(), paused: a.paused, src: a.currentSrc, ct: a.currentTime, vol: a.volume }; }")
            ok(rl2["playing"] and not rl2["paused"] and rl2["src"].endswith("/assets/banpick/bgm_02.mp3") and rl2["ct"] > 0.1 and abs(rl2["vol"] - 0.4) < 0.01, "복원된 2번 곡 재생 (볼륨 0.4)")
            ok(len(errs) == 0, "복원·재시작 콘솔 오류 0 %s" % errs[:2])
            pg.close()
            ctxn2.close()

            # ── P 3인 중계석·자동 덕킹·효과음 교체 슬롯 ──────────────────
            # 기존 상호작용 시험은 명시적 OFF(0) 저장 상태에서 시작 (기본값 ON 시험은 Q 에서)
            print("[P] 3인 중계석 · BGM 덕킹 · 효과음 슬롯")
            ctxp = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxp.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgp = ctxp.new_page()
            perrs = []
            preqs = []
            pcastreqs = []
            pgp.on("pageerror", lambda e: perrs.append("pageerror: " + str(e))[:200])
            pgp.on("console", lambda m: perrs.append("console: " + m.text) if m.type == "error" else None)
            pgp.on("request", lambda r: preqs.append(r.method + " " + r.url) if "sfx_" in r.url else None)
            pgp.on("request", lambda r: pcastreqs.append(r.url) if ("manifest.json" in r.url or "/assets/banpick/voice/" in r.url) else None)
            pgp.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgp.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgp.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgp.wait_for_timeout(300)
            p0 = pgp.evaluate("""() => {
              const b = document.querySelector('#castBtn'), bar = document.querySelector('#bgmBar');
              const br = b.getBoundingClientRect(), gr = bar.getBoundingClientRect();
              return {
                inHud: !!b.closest('.hud-ctrls'), svg: b.querySelectorAll('svg').length, img: b.querySelectorAll('img').length,
                text: b.textContent.replace(/\\s+/g, ' ').trim(),
                left: Math.round(br.left), right: Math.round(br.right), top: Math.round(br.top), bottom: Math.round(br.bottom),
                gap: Math.round(br.left - gr.right), sameRow: Math.abs(br.top - gr.top) < 2, vw: window.innerWidth,
              };
            }""")
            st0 = cast_state(pgp)
            ok(p0["inHud"] and p0["svg"] >= 1 and p0["img"] == 0 and "중계" in p0["text"], "상단 HUD BGM 바 옆 '중계' 토글 · 인라인 SVG (이미지 0)")
            ok(p0["sameRow"] and 0 <= p0["gap"] <= 16, "중계 토글이 BGM 바 바로 옆 같은 줄 (%dpx 간격)" % p0["gap"])
            ok(p0["left"] >= 0 and p0["right"] <= p0["vw"] and p0["top"] >= 0 and p0["bottom"] <= 46, "1600 중계 토글 화면 안 (%d~%d)" % (p0["left"], p0["right"]))
            ok(st0["loaded"] and st0["count"] == 127 and st0["sig"] == 6, "manifest 로드 — 해설 127개(범용 60 · 시그니처 6 · 마무리 13 · 역할군 24 · 부스 24)")
            ok(st0["rolePools"] == {"pick": {"tank": 3, "fighter": 3, "assassin": 3, "mage": 3, "marksman": 3, "support": 3}, "ban": {"tank": 1, "fighter": 1, "assassin": 1, "mage": 1, "marksman": 1, "support": 1}},
               "역할군 풀 — 픽 6역할×3 · 밴 6역할×1 (%s)" % st0["rolePools"])
            ok(st0["pools"] == {"open": 6, "ban1": 9, "pick1": 9, "ban2": 6, "pick2": 6, "last": 6, "noban": 3, "urgent": 3, "fearless": 6, "done": 6, "idle": 9, "hover": 6, "phase_to_pick1": 3, "phase_to_ban2": 3, "phase_to_pick2": 3},
               "상황별 풀 15종(기존 10 + 부스 5) 개수 일치 · 마무리 13개는 풀과 분리 (%s)" % st0["pools"])
            ok(st0["on"] is False and st0["pressed"] == "false" and st0["ls"] == "0" and st0["playing"] is False, "명시적 0 저장 시 OFF — 자동재생 없음")
            ok(st0["flags"] == want_sfx and st0["custom"] == [want_sfx[k] for k in ("ban", "pick", "ban3", "pick3")],
               "커스텀 효과음 4종 슬롯 — ?v=20270102_449 URL 4개 (사운드 OFF 라도 슬롯은 등록)")
            ok(len(preqs) == 0, "구 sfx_ 합성 효과음 요청 0건 (404 없음)")
            ok(len(pgp.evaluate(EMO_JS)) == 0, "중계 토글 포함 UI 이모지 0")
            ok(no_overflow(pgp), "1600×900 가로 넘침 0")
            shot(pgp, "12_cast_off_1600x900.png")

            # BGM 켜기 → 중계 ON → open 재생 + 덕킹 35%
            pgp.click("#bgmPlay")
            pgp.wait_for_timeout(500)
            ok(pgp.evaluate("() => BANPICK.bgm.playing() && Math.abs(BANPICK.bgm.audio().volume - 0.6) < 0.01"), "BGM 재생 준비 (볼륨 0.6)")
            pgp.click("#castBtn")
            ok(cast_wait(pgp, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2000), "중계 클릭 → 첫 클릭에 즉시 활성 · 해설 재생 시작")
            st1 = cast_state(pgp)
            ok(st1["on"] and st1["pressed"] == "true" and st1["ls"] == "1" and st1["speaking"], "중계 ON 상태 · sqgg_bp_cast=1 저장 · speaking 표시")
            ok(st1["cur"]["cue"] == "open" and re.match(r"^(ari|hee|gyeoul)_open_0[12]$", st1["id"]) is not None,
               "드래프트 시작 — open 멘트 재생 (%s)" % st1["id"])
            ok(st1["cur"]["url"] == "assets/banpick/voice/" + st1["cur"]["file"] + "?v=20270102_449", "해설 파일 경로 assets/banpick/voice/ + 캐시버스터 ?v=20270102_449 (%s)" % st1["cur"]["file"])
            man_q = [u for u in pcastreqs if "manifest.json" in u]
            ok(len(man_q) >= 1 and all(urllib.parse.parse_qs(urllib.parse.urlparse(u).query).get("v") == ["20270102_449"] for u in man_q),
               "manifest.json 요청에 ?v=20270102_449 캐시버스터 (%s)" % man_q[:1])
            mp3_q = [u for u in pcastreqs if "/assets/banpick/voice/" in u and ".mp3" in u]
            for _ in range(20):
                if mp3_q:
                    break
                pgp.wait_for_timeout(100)
                mp3_q = [u for u in pcastreqs if "/assets/banpick/voice/" in u and ".mp3" in u]
            ok(len(mp3_q) >= 1 and all(urllib.parse.parse_qs(urllib.parse.urlparse(u).query).get("v") == ["20270102_449"] for u in mp3_q),
               "해설 mp3 요청 전부 ?v=20270102_449 — 캐시 갱신 (%d건 · %s)" % (len(mp3_q), mp3_q[:2]))
            ok(cast_wait(pgp, "() => BANPICK.cast.duck() <= 0.36", 1500), "해설 시작 → BGM 덕킹 35%")
            du = cast_state(pgp)
            ok(abs(du["duck"] - 0.35) < 0.01 and abs(du["bgmV"] - 0.6 * 0.35) < 0.02, "덕킹 중 BGM 볼륨 = 0.6 × 0.35 = 0.21 (%.3f)" % du["bgmV"])
            shot(pgp, "13_cast_speaking_1600x900.png")
            cast_finish(pgp)
            ok(cast_wait(pgp, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000), "해설 종료 → 큐 소진 후 덕킹 해제")
            du2 = cast_state(pgp)
            ok(abs(du2["bgmV"] - 0.6) < 0.01 and du2["speaking"] is False, "BGM 볼륨 원래 0.6 으로 부드럽게 복귀")

            # 부드러운 페이드 확인 — 덕킹/복귀 중간값 샘플
            samples = pgp.evaluate("""() => new Promise(res => {
              const out = []; const t0 = performance.now();
              BANPICK.cast.trigger('ban1');
              const iv = setInterval(() => {
                out.push(+BANPICK.cast.duck().toFixed(3));
                if (performance.now() - t0 > 420 || out.length > 40){ clearInterval(iv); res(out); }
              }, 24);
            })""")
            ok(any(0.4 < v < 0.99 for v in samples) and abs(samples[-1] - 0.35) < 0.01, "덕킹은 즉시 점프가 아닌 페이드 (중간값 %s → %.2f)" % (samples[:4], samples[-1]))
            cast_finish(pgp)
            cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)

            # 같은 멘트 연속 중복 방지 — ban1 6회 · urgent 4회
            ids = []
            for _ in range(6):
                pgp.evaluate("() => BANPICK.cast.trigger('ban1')")
                pgp.wait_for_timeout(120)
                ids.append(pgp.evaluate("() => BANPICK.cast.currentId()"))
                cast_finish(pgp)
                cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)
            ok(all("_ban1_" in (x or "") for x in ids) and all(ids[i] != ids[i + 1] for i in range(len(ids) - 1)) and len(set(ids)) >= 3,
               "ban1 풀 6회 연속 재생 — 연속 중복 0 · 서로 다른 멘트 %d종 (%s)" % (len(set(ids)), ids))
            uids = []
            for _ in range(4):
                pgp.evaluate("() => BANPICK.cast.trigger('urgent')")
                pgp.wait_for_timeout(120)
                uids.append(pgp.evaluate("() => BANPICK.cast.currentId()"))
                cast_finish(pgp)
                cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)
            ok(all("_urgent_" in (x or "") for x in uids) and all(uids[i] != uids[i + 1] for i in range(len(uids) - 1)), "urgent 풀(3개) 연속 재생에도 같은 멘트 연속 중복 0 (%s)" % uids)

            # 재생 중 새 상황이 오면 대기 큐를 최신으로 교체
            pgp.evaluate("() => BANPICK.cast.trigger('pick1')")
            pgp.wait_for_timeout(120)
            pgp.evaluate("() => BANPICK.cast.trigger('pick2')")
            pgp.wait_for_timeout(100)
            q1 = cast_state(pgp)
            ok(q1["cur"]["cue"] == "pick1" and q1["queue"] == ["pick2"], "재생 중 새 상황 → 대기 큐를 최신(pick2)으로 교체")
            cast_finish(pgp)
            ok(cast_wait(pgp, "() => BANPICK.cast.current() && BANPICK.cast.current().cue === 'pick2'", 1500), "현재 멘트가 끝나면 대기 중 pick2 재생")
            cast_finish(pgp)
            cast_wait(pgp, "() => !BANPICK.cast.playing()", 1500)
            ok(len(perrs) == 0, "중계·덕킹 콘솔 오류 0 %s" % perrs[:2])
            pgp.close()
            ctxp.close()

            # ── P-2 20턴 전체 매칭 — 역할군별 밴·픽 해설 + 시그니처 우선(파도+르블랑) ────────────
            ctxq = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxq.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgq, qerrs = open_page(ctxq, url)
            pgq.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgq.click("#castBtn")
            pgq.wait_for_timeout(250)
            ok(cast_state(pgq)["cur"]["cue"] == "open", "세션 시작 — open")
            cast_finish(pgq)
            cast_wait(pgq, "() => !BANPICK.cast.playing()", 1500)
            pgq.fill("#blueName", "파도")
            pgq.press("#blueName", "Tab")
            pgq.fill("#redName", "T1")
            pgq.press("#redName", "Tab")
            pgq.wait_for_timeout(100)
            seq_cues = []
            last_role_box = {"v": None}
            def q_place(cid, expect_cue, expect_pat, role=None):
                cast_place(pgq, cid)
                c = cast_state(pgq)
                seq_cues.append((cid, c["cur"]["cue"] if c["cur"] else None, c["id"]))
                cond = c["cur"] is not None and c["cur"]["cue"] == expect_cue and re.search(expect_pat, c["id"] or "") is not None
                if role:
                    lr = c["lastRole"] or {}
                    cond = cond and c["cur"].get("role") == role and lr.get("role") == role and lr.get("id") == c["id"] and lr.get("kind") == expect_cue
                    last_role_box["v"] = lr
                ok(cond, "%s → %s · 역할 %s 멘트 (%s · 화자 %s)" % (cid, expect_cue, role or "-", c["id"], (c["cur"] or {}).get("speaker")))
                cast_finish(pgq)
                cast_wait(pgq, "() => !BANPICK.cast.playing()", 1500)
            q_place("Shen", "role_ban", r"^ban_tank$", "tank")
            pgq.click("#noBanBtn")
            pgq.wait_for_timeout(180)
            cb = cast_state(pgq)
            ok(cb["cur"] and cb["cur"]["cue"] == "noban" and "_noban_" in (cb["id"] or ""), "밴 없음 → noban 멘트 (%s)" % cb["id"])
            cast_finish(pgq)
            cast_wait(pgq, "() => !BANPICK.cast.playing()", 1500)
            q_place("Aatrox", "role_ban", r"^ban_fighter$", "fighter")
            q_place("Zed", "role_ban", r"^ban_assassin$", "assassin")
            q_place("Syndra", "role_ban", r"^ban_mage$", "mage")
            q_place("Jinx", "role_ban", r"^ban_marksman$", "marksman")
            # 1차 픽 — 블루 '파도' 팀이 르블랑 → 시그니처 우선(역할군보다 앞)
            q_place("Leblanc", "sig", r"^sig_.*pado_leblanc$")
            q_place("Gwen", "role_pick", r"^pick_fighter_\d$", "fighter")
            q_place("Akali", "role_pick", r"^pick_assassin_\d$", "assassin")
            q_place("Anivia", "role_pick", r"^pick_mage_\d$", "mage")
            q_place("Caitlyn", "role_pick", r"^pick_marksman_\d$", "marksman")
            q_place("Nami", "role_pick", r"^pick_support_\d$", "support")
            q_place("Rammus", "role_ban", r"^ban_tank$", "tank")
            q_place("Jax", "role_ban", r"^ban_fighter$", "fighter")
            q_place("Draven", "role_ban", r"^ban_marksman$", "marksman")
            q_place("Talon", "role_ban", r"^ban_assassin$", "assassin")
            q_place("Sejuani", "role_pick", r"^pick_tank_\d$", "tank")
            q_place("Kled", "role_pick", r"^pick_fighter_\d$", "fighter")
            q_place("Veigar", "role_pick", r"^pick_mage_\d$", "mage")
            # 마지막 20번째 픽 — 재생 중에 완료(done)가 걸려 3단 마무리 큐가 대기한다
            cast_place(pgq, "Sivir")
            cf = cast_state(pgq)
            lr4 = cf["lastRole"] or {}
            ok(cf["cur"] is not None and cf["cur"]["cue"] == "role_pick" and re.search(r"^pick_marksman_\d$", cf["id"] or "") is not None
               and cf["cur"].get("role") == "marksman" and lr4.get("id") == cf["id"] and lr4.get("role") == "marksman",
               "Sivir → role_pick · 역할 marksman 멘트 (%s · 화자 %s)" % (cf["id"], (cf["cur"] or {}).get("speaker")))
            seq_cues.append(("Sivir", cf["cur"]["cue"] if cf["cur"] else None, cf["id"]))
            cast_wait(pgq, "() => BANPICK.cast.commentary().status === 'fallback' && BANPICK.cast.queueIds().length === 3", 1500)
            planq = pgq.evaluate("() => BANPICK.cast.closePlan()")
            ok(cf["cur"]["cue"] == "role_pick" and re.search(r"^pick_marksman_\d$", cf["id"] or "") is not None and cf["queue"] == ["close_ask", "close_comp", "close_start"],
               "마지막 5픽 → 역할군(원딜) 픽 멘트 + 3단 마무리 큐 대기 (%s · %s)" % (cf["id"], cf["queue"]))
            placed_ids = [x[2] for x in seq_cues if x[2]]
            ok(all(placed_ids[i] != placed_ids[i + 1] for i in range(len(placed_ids) - 1)),
               "20턴 연속 재생 — 같은 클립 연속 중복 0 (%d개)" % len(placed_ids))
            ok(pgq.evaluate("() => BANPICK.cast.commentary().status") == "fallback" and pgq.evaluate("() => document.querySelector('#resLive').hidden"),
               "프록시 template_only(기본 목) → 조용한 로컬 폴백 · 자막 숨김")
            ok(pgq.evaluate("() => BANPICK.cast.queueIds()") == [planq["askId"], planq["compId"], planq["startId"]],
               "큐 = [캐스터 질문 → 해설자 분석 → 세트 개시] (%s)" % pgq.evaluate("() => BANPICK.cast.queueIds()"))
            ok(planq["askId"].endswith("_" + planq["analyst"]) and planq["compId"] == "close_comp_" + planq["comp"],
               "Step1 해설자 호명 = Step2 화자 (%s → %s)" % (planq["askId"], planq["compId"]))
            cast_finish(pgq)
            ok(cast_wait(pgq, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 1500), "밴픽 완료 → Step1 캐스터 질문 (%s)" % pgq.evaluate("() => BANPICK.cast.currentId()"))
            c1 = cast_state(pgq)
            ok(c1["id"] == planq["askId"] and c1["cur"]["speaker"] == "ari" and c1["duck"] <= 0.36, "Step1 화자 ari · 해설자 호명 일치 · BGM 덕킹 35%")
            cast_finish(pgq)
            ok(cast_wait(pgq, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_comp_') === 0", 1500), "Step2 해설자 조합 분석 (%s)" % pgq.evaluate("() => BANPICK.cast.currentId()"))
            c2 = cast_state(pgq)
            ok(c2["id"] == planq["compId"] and c2["cur"]["speaker"] == planq["analyst"] and c2["duck"] <= 0.36, "Step2 화자 = %s 해설 · 덕킹 유지" % planq["analyst"])
            cast_finish(pgq)
            ok(cast_wait(pgq, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_start_') === 0", 1500), "Step3 세트 개시 콜 (%s)" % pgq.evaluate("() => BANPICK.cast.currentId()"))
            c3 = cast_state(pgq)
            ok(c3["id"] == "close_start_s1" and c3["cur"]["speaker"] == "ari", "Step3 세트 1 개시 콜 · 화자 ari")
            cast_finish(pgq)
            cast_wait(pgq, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000)
            pgq.click("#swapDoneAll")
            pgq.wait_for_timeout(180)
            ok(not state(pgq)["resultHidden"], "20턴 완료 → 배치 확정 후 결과 카드 정상")
            ok(len(qerrs) == 0, "20턴 중계 콘솔 오류 0 %s" % qerrs[:2])
            pgq.close()
            ctxq.close()

            # ── P-3 시그니처 콜 — 선수+챔피언 매칭 (노을+아리 · 바람+리신/징크스), 미매칭은 범용 풀 ──
            ctxr2 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxr2.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgr, rerrs = open_page(ctxr2, url)
            pgr.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            for cid in ["Aatrox", "Darius", "Gwen", "Olaf", "Sett", "Shen"]:
                cast_place(pgr, cid)
            pgr.click("#castBtn")
            pgr.wait_for_timeout(250)
            cast_finish(pgr)
            cast_wait(pgr, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgr, "Ahri")
            cg = cast_state(pgr)
            ok(cg["cur"]["cue"] == "role_pick" and re.search(r"^pick_mage_\d$", cg["id"] or "") is not None and cg["cur"].get("role") == "mage",
               "기본 팀 이름 + 아리 → 시그니처 없이 역할군(메이지) 픽 (%s)" % cg["id"])
            cast_finish(pgr)
            cast_wait(pgr, "() => !BANPICK.cast.playing()", 1500)
            pgr.close()
            ctxr2.close()

            ctxs = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxs.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgs, serrs = open_page(ctxs, url)
            pgs.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgs.fill("#blueName", "노을")
            pgs.press("#blueName", "Tab")
            pgs.fill("#redName", "바람")
            pgs.press("#redName", "Tab")
            pgs.wait_for_timeout(100)
            for cid in ["Aatrox", "Darius", "Gwen", "Olaf", "Sett", "Shen"]:
                cast_place(pgs, cid)
            pgs.click("#castBtn")
            pgs.wait_for_timeout(250)
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "Ahri")
            s1 = cast_state(pgs)
            ok(s1["cur"]["cue"] == "sig" and re.search(r"^sig_.*noeul_ahri$", s1["id"] or "") is not None, "노을 + 아리 → 시그니처 콜 (%s)" % s1["id"])
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "LeeSin")
            s2 = cast_state(pgs)
            ok(s2["cur"]["cue"] == "sig" and re.search(r"^sig_.*baram_leesin$", s2["id"] or "") is not None, "바람 + 리 신 → 시그니처 콜 (%s)" % s2["id"])
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "Jinx")
            s3 = cast_state(pgs)
            ok(s3["cur"]["cue"] == "sig" and re.search(r"^sig_.*baram_jinx$", s3["id"] or "") is not None, "바람 + 징크스 → 시그니처 콜 (%s)" % s3["id"])
            cast_finish(pgs)
            cast_wait(pgs, "() => !BANPICK.cast.playing()", 1500)
            cast_place(pgs, "Viego")
            s4 = cast_state(pgs)
            ok(s4["cur"]["cue"] == "role_pick" and re.search(r"^pick_fighter_\d$", s4["id"] or "") is not None and s4["cur"].get("role") == "fighter",
               "선수·챔피언 미매칭 픽(비에고) → 역할군(전사) 픽 (%s)" % s4["id"])
            cast_finish(pgs)
            ok(len(serrs) == 0, "시그니처 콜 콘솔 오류 0 %s" % serrs[:2])
            pgs.close()
            ctxs.close()

            # ── P-4 타이머 5초 이하 → urgent 자동 매칭 (가상 시계) ──────────────
            ctxu = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxu.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgu = ctxu.new_page()
            uerrs = []
            pgu.on("pageerror", lambda e: uerrs.append("pageerror: " + str(e))[:200])
            pgu.on("console", lambda m: uerrs.append("console: " + m.text) if m.type == "error" else None)
            pgu.clock.install()
            pgu.goto(url, wait_until="domcontentloaded", timeout=60000)
            for _ in range(50):
                pgu.wait_for_timeout(120)
                if pgu.evaluate("() => document.querySelectorAll('#champGrid .champ').length > 100 && BANPICK.cast.loaded()"):
                    break
            pgu.click("#castBtn")
            ok(cast_wait(pgu, "() => BANPICK.cast.playing()", 1500), "가상 시계 환경 — 중계 ON · open 재생")
            cast_wait(pgu, "() => { const a = BANPICK.cast.audio(); return !!a && isFinite(a.duration) && a.duration > 0; }", 3000)
            pgu.evaluate("() => { const a = BANPICK.cast.audio(); a.currentTime = Math.max(0, a.duration - 0.1); }")
            ok(cast_wait(pgu, "() => !BANPICK.cast.playing()", 2000), "open 클립 종료 → 다음 타이머 이벤트 대기")
            pgu.clock.fast_forward(25500)
            pgu.wait_for_timeout(200)
            u1 = cast_state(pgu)
            ok(u1["cur"] and u1["cur"]["cue"] == "urgent" and "_urgent_" in (u1["id"] or ""), "타이머 5초 이하 → urgent 멘트 자동 재생 (%s · %s)" % (u1["id"], pgu.evaluate("() => document.querySelector('#timerTxt').textContent")))
            ok(pgu.evaluate("() => document.querySelector('#timerBox').classList.contains('danger') && document.querySelector('#timerOver').hidden"), "타이머 위험(danger) 표시 · 시간 초과 전")
            uid_before = u1["id"]
            pgu.clock.run_for(700)
            pgu.wait_for_timeout(100)
            ok(pgu.evaluate("() => BANPICK.cast.currentId()") == uid_before, "urgent 는 한 턴에 1회만 — 같은 턴에서 중복 재생 없음")
            ok(len([e for e in uerrs if e.startswith("pageerror")]) == 0, "urgent 경로 스크립트 오류 0 %s" % uerrs[:2])
            pgu.close()
            ctxu.close()

            # ── P-5 피어리스 다음 세트 → fearless ───────────────────────────────
            ctxv = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxv.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgv, verrs = open_page(ctxv, url)
            pgv.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgv.click('#modeSeg .segbtn[data-mode="fearless"]')
            pgv.wait_for_timeout(100)
            pgv.click('#boSeg .segbtn[data-bo="3"]')
            pgv.wait_for_timeout(100)
            play_set(pgv, 20)
            pgv.wait_for_timeout(120)
            pgv.click("#castBtn")
            cast_wait(pgv, "() => BANPICK.cast.current() && BANPICK.cast.currentId() === BANPICK.cast.closePlan().askId", 2000)
            pgv.wait_for_timeout(60)
            cdone = cast_state(pgv)
            planv = pgv.evaluate("() => BANPICK.cast.closePlan()")
            ok(cdone["cur"] and cdone["cur"]["cue"] == "close" and cdone["id"] == planv["askId"],
               "드래프트 완료 상태에서 중계 ON → 3단 마무리 시작 (%s)" % cdone["id"])
            ok(pgv.evaluate("() => BANPICK.cast.queueIds()") == [planv["compId"], planv["startId"]], "남은 큐 = Step2 → Step3")
            for _ in range(3):
                cast_finish(pgv)
                pgv.wait_for_timeout(120)
            cast_wait(pgv, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000)
            pgv.click("#swapDoneAll")
            pgv.wait_for_timeout(160)
            pgv.click("#winBlueBtn")
            pgv.wait_for_timeout(100)
            pgv.click("#nextSetBtn")
            pgv.wait_for_timeout(220)
            cfe = cast_state(pgv)
            ok(cfe["cur"] and cfe["cur"]["cue"] == "fearless" and "_fearless_" in (cfe["id"] or ""), "피어리스 다음 세트 → fearless 멘트 (%s)" % cfe["id"])
            ok(pgv.evaluate("() => document.querySelector('#setChip').textContent") == "세트 2 / 3", "세트 2 / 3 시작")
            cast_finish(pgv)
            ok(len(verrs) == 0, "피어리스 세트 전환 콘솔 오류 0 %s" % verrs[:2])
            pgv.close()
            ctxv.close()

            # ── P-6 중계 토글 localStorage — 기본 ON · 명시적 0 유지 · 새로고침 복원 ──────────
            ctxw = new_ctx(b, viewport={"width": 1600, "height": 900})
            pgw = ctxw.new_page()
            werrs = []
            wreqs = []
            pgw.on("pageerror", lambda e: werrs.append("pageerror: " + str(e))[:200])
            pgw.on("console", lambda m: werrs.append("console: " + m.text) if m.type == "error" else None)
            pgw.on("request", lambda r: wreqs.append(r.url) if "sfx_" in r.url else None)
            pgw.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgw.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgw.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgw.wait_for_timeout(400)
            w0 = cast_state(pgw)
            ok(w0["on"] and w0["pressed"] == "true" and w0["ls"] is None and w0["count"] == 127, "중계 기본값 ON — 저장값 없음 · aria-pressed=true")
            ok(w0["playing"] or (w0["blocked"] and w0["armed"]), "기본 ON 첫 멘트 시도 — 재생 시작 또는 차단 시 armed 대기")
            pgw.click("#castBtn")
            pgw.wait_for_timeout(150)
            woff = pgw.evaluate("() => ({ ls: localStorage.getItem('sqgg_bp_cast'), on: BANPICK.cast.enabled(), playing: BANPICK.cast.playing(), armed: BANPICK.cast.armed(), paused: BANPICK.cast.audio() ? BANPICK.cast.audio().paused : true })")
            ok(woff == {"ls": "0", "on": False, "playing": False, "armed": False, "paused": True}, "중계 OFF → sqgg_bp_cast=0 · 재생 정지")
            pgw.reload(wait_until="domcontentloaded")
            pgw.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgw.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgw.wait_for_timeout(300)
            wr0 = cast_state(pgw)
            ok(wr0["on"] is False and wr0["pressed"] == "false" and wr0["ls"] == "0" and wr0["playing"] is False and wr0["cur"] is None, "명시적 0 저장 후 새로고침 — 중계 OFF 유지 · 자동재생 없음")
            pgw.click("#castBtn")
            pgw.wait_for_timeout(400)
            won = pgw.evaluate("() => ({ ls: localStorage.getItem('sqgg_bp_cast'), on: BANPICK.cast.enabled(), playing: BANPICK.cast.playing(), cue: BANPICK.cast.current() ? BANPICK.cast.current().cue : null })")
            ok(won["ls"] == "1" and won["on"] and won["playing"] and won["cue"] == "open", "중계 ON → sqgg_bp_cast=1 저장 · open 재생")
            pgw.reload(wait_until="domcontentloaded")
            pgw.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgw.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgw.wait_for_timeout(400)
            wr = cast_state(pgw)
            ok(wr["on"] and wr["pressed"] == "true" and wr["ls"] == "1" and wr["count"] == 127, "새로고침 — 중계 ON 상태·버튼 복원")
            ok(wr["playing"] or (wr["blocked"] and wr["armed"]), "저장된 ON — 자동재생 시작 또는 차단 시 armed")
            ok(len(wreqs) == 0, "기본 상태 효과음 파일 요청 0건")
            ok(len(werrs) == 0, "복원 경로 콘솔 오류 0 %s" % werrs[:2])
            pgw.close()
            ctxw.close()

            # ── P-7 효과음 교체 슬롯 — HEAD 200 이면 mp3 재생 · 없으면 무음 폴백 ──────
            ctxs1 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxs1.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','1'); window.BANPICK_CUSTOM_SFX = { ban: 'assets/banpick/bgm_01.mp3', pick: 'assets/banpick/voice/ari_open_01.mp3' };");
            pgs1, s1errs = open_page(ctxs1, url)
            ok(cast_wait(pgs1, "() => BANPICK.sfx.custom('ban') === 'assets/banpick/bgm_01.mp3' && BANPICK.sfx.custom('pick') === 'assets/banpick/voice/ari_open_01.mp3'", 3000),
               "교체 슬롯 활성 — HEAD 200 확인 후 ban/pick mp3 등록")
            cast_place(pgs1, "Aatrox")
            pgs1.wait_for_timeout(450)
            lc = pgs1.evaluate("() => ({ last: BANPICK.sfx.lastCustom(), a: (() => { const a = BANPICK.sfx.customAudio('ban'); return a ? { paused: a.paused, t: a.currentTime, src: a.src } : null; })() })")
            ok(lc["last"] and lc["last"]["kind"] == "ban" and lc["last"]["url"] == "assets/banpick/bgm_01.mp3" and lc["a"] and not lc["a"]["paused"] and lc["a"]["t"] > 0.05,
               "밴 확정 → 교체 슬롯 mp3 우선 재생 (t=%.2f)" % (lc["a"]["t"] if lc["a"] else -1))
            pgs1.evaluate("() => BANPICK.sfx.trigger('pick')")
            pgs1.wait_for_timeout(350)
            lc2 = pgs1.evaluate("() => BANPICK.sfx.lastCustom()")
            ok(lc2 and lc2["kind"] == "pick" and lc2["url"] == "assets/banpick/voice/ari_open_01.mp3", "픽 확정 → 교체 슬롯 pick mp3 재생 (%s)" % (lc2 or {}).get("url"))
            # 사운드 토글 — 음소거·BGM OFF(일시정지)면 효과음 재생 안 함 · ON 이면 볼륨 0.6
            volv = pgs1.evaluate("() => { const a = BANPICK.sfx.customAudio('pick'); return a ? a.volume : null; }")
            ok(volv is not None and abs(volv - 0.6) < 0.001, "커스텀 효과음 볼륨 0.6 (해설·BGM 을 덮지 않는 선)")
            pgs1.click("#bgmMute")
            pgs1.wait_for_timeout(60)
            mg = pgs1.evaluate("() => ({ muted: BANPICK.bgm.muted(), on: BANPICK.sfx.soundOn(), r: BANPICK.sfx.trigger('ban'), last: BANPICK.sfx.lastCustom() })")
            ok(mg["muted"] and mg["on"] is False and mg["r"] is False and mg["last"]["kind"] == "pick", "음소거 ON — 효과음 재생 차단 (lastCustom 유지)")
            pgs1.click("#bgmMute")
            pgs1.wait_for_timeout(60)
            ok(pgs1.evaluate("() => BANPICK.bgm.muted() === false && BANPICK.sfx.soundOn() === true"), "음소거 해제 — 사운드 ON 복귀")
            pgs1.evaluate("() => BANPICK.bgm.pause()")
            pgs1.wait_for_timeout(60)
            pg_off = pgs1.evaluate("() => ({ on: BANPICK.sfx.soundOn(), r: BANPICK.sfx.trigger('pick'), last: BANPICK.sfx.lastCustom() })")
            ok(pg_off["on"] is False and pg_off["r"] is False and pg_off["last"]["kind"] == "pick", "BGM OFF(일시정지) — 효과음도 재생 차단")
            pgs1.evaluate("() => BANPICK.bgm.play()")
            pgs1.wait_for_timeout(80)
            pg_on = pgs1.evaluate("() => ({ on: BANPICK.sfx.soundOn(), r: BANPICK.sfx.trigger('pick'), last: BANPICK.sfx.lastCustom() })")
            ok(pg_on["on"] is True and pg_on["r"] is True and pg_on["last"]["kind"] == "pick", "사운드 ON — 효과음 재생 복귀")
            ok(len(s1errs) == 0, "교체 슬롯 활성 경로 콘솔 오류 0 %s" % s1errs[:2])
            pgs1.close()
            ctxs1.close()

            ctxs2 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxs2.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); window.BANPICK_CUSTOM_SFX = { ban: 'assets/banpick/voice/no_such_sfx.mp3', pick: null };")
            pgs2, s2errs = open_page(ctxs2, url)
            pgs2.wait_for_timeout(600)
            ok(pgs2.evaluate("() => BANPICK.sfx.custom('ban') === null && BANPICK.sfx.custom('pick') === null"), "교체 슬롯 파일 없음(HEAD 404) → 슬롯 비움")
            cast_place(pgs2, "Aatrox")
            pgs2.wait_for_timeout(300)
            ok(pgs2.evaluate("() => BANPICK.sfx.lastCustom() === null && !BANPICK.sfx.customAudio('ban')"), "파일 없으면 무음 유지 — 합성음 없음 · 오류 없음")
            ok(len([e for e in s2errs if e.startswith("pageerror")]) == 0, "폴백 경로 스크립트 오류 0 %s" % s2errs[:2])
            pgs2.close()
            ctxs2.close()

            # ── Q 기본값 ON · 명시적 0 OFF · 자동재생 차단(NotAllowedError) 첫 제스처 unlock ──
            print("[Q] 기본값 ON · 명시적 OFF · 자동재생 차단 unlock")
            ctxq0 = new_ctx(b, viewport={"width": 1600, "height": 900})
            pg, q0errs = open_page(ctxq0, url)
            pg.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pg.wait_for_timeout(500)
            Q0_JS = """() => {
              const ca = BANPICK.cast.audio(), ba = BANPICK.bgm.audio();
              return {
                castOn: BANPICK.cast.enabled(), castPressed: document.querySelector('#castBtn').getAttribute('aria-pressed'),
                castLs: localStorage.getItem('sqgg_bp_cast'),
                castPlaying: BANPICK.cast.playing(), castBlocked: BANPICK.cast.blocked(), castArmed: BANPICK.cast.armed(),
                castCue: BANPICK.cast.current() ? BANPICK.cast.current().cue : null,
                castSpeaker: BANPICK.cast.current() ? BANPICK.cast.current().speaker : null,
                castPaused: ca ? ca.paused : null,
                bgmOn: BANPICK.bgm.playing(), bgmPressed: document.querySelector('#bgmBar').classList.contains('playing'),
                bgmLs: localStorage.getItem('sqgg_bp_bgm'), bgmBlocked: BANPICK.bgm.blocked(), bgmArmed: BANPICK.bgm.armed(),
                bgmPaused: ba ? ba.paused : null, duck: BANPICK.cast.duck()
              };
            }"""
            q0 = pg.evaluate(Q0_JS)
            ok(q0["castOn"] and q0["castPressed"] == "true" and q0["castLs"] is None, "첫 접속(저장값 없음) 중계 기본 ON · aria-pressed=true")
            ok(q0["bgmOn"] and q0["bgmPressed"] and q0["bgmLs"] is None, "첫 접속(저장값 없음) BGM 기본 ON · sqgg_bp_bgm 저장값 없음")
            ok((q0["castPlaying"] and not q0["castPaused"] and q0["castCue"] == "open") or (q0["castBlocked"] and q0["castArmed"] and q0["castPaused"] and q0["castCue"] is None),
               "중계 첫 멘트(open) 자동 시도 — 재생 또는 차단 시 ON 유지 + armed")
            ok((not q0["bgmPaused"]) or (q0["bgmBlocked"] and q0["bgmArmed"]), "BGM 자동 시도 — 재생 또는 차단 시 ON 유지 + armed")
            ok(len(q0errs) == 0, "기본값 ON 경로 콘솔 오류 0 %s" % q0errs[:2])
            pg.close()
            ctxq0.close()

            ctxq1 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxq1.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pg, q1errs = open_page(ctxq1, url)
            pg.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pg.wait_for_timeout(400)
            pg.keyboard.press("a")  # 첫 제스처가 와도 명시적 OFF 유지
            pg.wait_for_timeout(300)
            q1 = pg.evaluate(Q0_JS)
            ok(not q1["castOn"] and q1["castPressed"] == "false" and not q1["castPlaying"] and not q1["castArmed"] and q1["castLs"] == "0" and q1["castCue"] is None,
               "명시적 0 저장 — 중계 OFF 유지 · 첫 제스처에도 자동 복귀 없음")
            ok(not q1["bgmOn"] and not q1["bgmPressed"] and q1["bgmPaused"] and not q1["bgmArmed"] and q1["bgmLs"] == "0", "명시적 0 저장 — BGM OFF 유지 · 첫 제스처에도 재생 안 함")
            ok(len(q1errs) == 0, "명시적 OFF 경로 콘솔 오류 0 %s" % q1errs[:2])
            pg.close()
            ctxq1.close()

            BLOCK_JS = ("window.__allowPlay = false; const __origPlay = HTMLMediaElement.prototype.play;"
                        " HTMLMediaElement.prototype.play = function(){ if (!window.__allowPlay) return Promise.reject(new DOMException('play blocked', 'NotAllowedError')); return __origPlay.apply(this, arguments); };")
            for umode in ("pointerdown", "keydown"):
                ctxq2 = new_ctx(b, viewport={"width": 1600, "height": 900})
                ctxq2.add_init_script(BLOCK_JS)
                pg, q2errs = open_page(ctxq2, url)
                pg.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
                pg.wait_for_timeout(600)
                b0 = pg.evaluate(Q0_JS)
                ok(b0["castOn"] and b0["castPressed"] == "true" and b0["castBlocked"] and b0["castArmed"] and not b0["castPlaying"] and b0["castPaused"] and b0["castCue"] is None,
                   "[%s] NotAllowedError — 중계 토글 ON 유지 · blocked/armed · 소리만 보류" % umode)
                ok(b0["bgmOn"] and b0["bgmPressed"] and b0["bgmBlocked"] and b0["bgmArmed"] and b0["bgmPaused"], "[%s] NotAllowedError — BGM 토글 ON 유지 · blocked/armed" % umode)
                ok(b0["duck"] >= 0.999, "[%s] 차단된 해설은 BGM 덕킹을 남기지 않는다 (duck %.2f)" % (umode, b0["duck"]))
                pg.evaluate("() => { window.__allowPlay = true; }")
                if umode == "pointerdown":
                    pg.mouse.click(4, 896)
                else:
                    pg.keyboard.press("a")
                pg.wait_for_timeout(700)
                b1 = pg.evaluate(Q0_JS)
                ok(b1["castPlaying"] and not b1["castPaused"] and b1["castArmed"] is False and b1["castCue"] == "open",
                   "[%s] 첫 제스처 → 중계 unlock · open 재생 (%s)" % (umode, b1["castSpeaker"]))
                ok(b1["bgmOn"] and not b1["bgmPaused"] and b1["bgmArmed"] is False, "[%s] 첫 제스처 → BGM unlock · 실제 재생" % umode)
                ok(b1["duck"] <= 0.36, "[%s] unlock 후 해설 덕킹 35%% (%.2f)" % (umode, b1["duck"]))
                ok(len(q2errs) == 0, "[%s] 차단·unlock 경로 콘솔 오류 0 %s" % (umode, q2errs[:2]))
                pg.close()
                ctxq2.close()

            # ── R LCK식 3단 마무리 중계 — Step1 질문 → Step2 조합 분석 → Step3 세트 개시 ──
            print("[R] LCK 3단 마무리 중계")
            vdir = os.path.join(ROOT, "assets", "banpick", "voice")
            man = json.load(open(os.path.join(vdir, "manifest.json"), encoding="utf-8"))
            close_items = [x for x in man["items"] if str(x.get("kind")) == "close"]
            ok(man["count"] == 127 and len(man["items"]) == 127, "manifest 127개 (기존 79 + 역할군 24 + 부스 24)")
            role_pick_items = [x for x in man["items"] if str(x.get("kind")) == "role_pick"]
            role_ban_items = [x for x in man["items"] if str(x.get("kind")) == "role_ban"]
            ok(len(role_pick_items) == 18 and len(role_ban_items) == 6 and man.get("role_pick_count") == 18 and man.get("role_ban_count") == 6,
               "역할군 해설 — 픽 role_pick 18 · 밴 role_ban 6")
            ok(len(close_items) == 13, "마무리 중계 13종 등록 (질문 2 · 분석 6 · 개시 5)")
            asks = sorted([x["id"] for x in close_items if x["id"].startswith("close_ask_")])
            comps = sorted([x["id"] for x in close_items if x["id"].startswith("close_comp_")])
            starts = sorted([x["id"] for x in close_items if x["id"].startswith("close_start_")])
            ok(asks == ["close_ask_gyeoul", "close_ask_hee"], "Step1 질문 2종 (%s)" % asks)
            ok(comps == ["close_comp_balance", "close_comp_early", "close_comp_engage", "close_comp_poke", "close_comp_scale", "close_comp_teamfight"], "Step2 조합 분석 6종")
            ok(starts == ["close_start_s%d" % i for i in range(1, 6)], "Step3 세트 개시 5종")
            spk = {x["id"]: x["speaker"] for x in close_items}
            ok(spk["close_ask_hee"] == "ari" and spk["close_ask_gyeoul"] == "ari"
               and spk["close_comp_teamfight"] == "hee" and spk["close_comp_engage"] == "hee" and spk["close_comp_early"] == "hee"
               and spk["close_comp_poke"] == "gyeoul" and spk["close_comp_scale"] == "gyeoul" and spk["close_comp_balance"] == "gyeoul"
               and all(spk["close_start_s%d" % i] == "ari" for i in range(1, 6)),
               "화자 배정 — 질문/개시 ari · 분석 hee(한타·진입·초반)/gyeoul(포킹·후반·밸런스)")
            ok(all(os.path.isfile(os.path.join(vdir, x["file"])) and os.path.getsize(os.path.join(vdir, x["file"])) == x["bytes"] and x["bytes"] > 20000 for x in close_items),
               "마무리 mp3 13개 파일 존재·용량 일치 (총 %.0fKB)" % (sum(x["bytes"] for x in close_items) / 1024.0))

            ctxr = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxr.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgr2, r2errs = open_page(ctxr, url)
            pgr2.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            COMP_CASES = [
                ("teamfight", ["Malphite", "Amumu", "Orianna", "MissFortune", "Leona"], ["Kennen", "Sejuani", "Rumble", "Seraphine", "Nautilus"]),
                ("poke", ["Jayce", "Nidalee", "Xerath", "Varus", "Karma"], ["Zoe", "Ziggs", "Caitlyn", "Lux", "Zyra"]),
                ("engage", ["Malphite", "Amumu", "Diana", "Yasuo", "Leona"], ["Rell", "JarvanIV", "Vi", "Galio", "Alistar"]),
                ("scale", ["Jinx", "KogMaw", "Kayle", "Kassadin", "Vayne"], ["Smolder", "Azir", "AurelionSol", "Zeri", "Sona"]),
                ("early", ["Renekton", "LeeSin", "Zed", "Draven", "Pantheon"], ["Darius", "Elise", "Talon", "Kalista", "XinZhao"]),
            ]
            for expect, blue, red in COMP_CASES:
                r = pgr2.evaluate("""([blue, red]) => {
                  const st = BANPICK.state().sets[0]; st.picks.blue = blue; st.picks.red = red;
                  const plan = BANPICK.cast.closePlan();
                  return { plan: plan, taskIds: BANPICK.cast.closeTasks() };
                }""", [blue, red])
                an = r["plan"]["analyst"]
                ok(r["plan"]["comp"] == expect and an == ("hee" if expect in ("teamfight", "engage", "early") else "gyeoul")
                   and r["taskIds"] == ["close_ask_" + an, "close_comp_" + expect, "close_start_s1"],
                   "%s 조합 → %s 해설 · Step1/2/3 매칭 (%s)" % (expect, an, " → ".join(r["taskIds"])))
            bal = pgr2.evaluate("""() => {
              const st = BANPICK.state().sets[0];
              st.picks.blue = ["Garen", "Warwick", "Ahri", "Janna", "Soraka"];
              st.picks.red = ["Shen", "Udyr", "Ryze", "Caitlyn", "Nami"];
              const plan = BANPICK.cast.closePlan();
              return { plan: plan, taskIds: BANPICK.cast.closeTasks() };
            }""")
            ok(bal["plan"]["comp"] == "balance" and bal["plan"]["analyst"] == "gyeoul" and bal["taskIds"] == ["close_ask_gyeoul", "close_comp_balance", "close_start_s1"],
               "고른 조합(최고 점수 낮음) → balance · gyeoul (%s)" % bal["taskIds"])
            tg = pgr2.evaluate("""() => ({ yc: BANPICK.cast.compTags('Jayce'), mp: BANPICK.cast.compTags('Malphite'), jx: BANPICK.cast.compTags('Jinx'), dr: BANPICK.cast.compTags('Draven'), or: BANPICK.cast.compTags('Orianna') })""")
            ok("poke" in tg["yc"] and "engage" in tg["mp"] and "tank" in tg["mp"] and "scale" in tg["jx"] and "marksman" in tg["jx"] and "early" in tg["dr"] and "teamfight" in tg["or"],
               "조합 태그 — 역할군(engage/tank/marksman) + 구도(poke/scale/early/teamfight)")
            ok(len(r2errs) == 0, "조합 분석 콘솔 오류 0 %s" % r2errs[:2])
            pgr2.close()
            ctxr.close()

            # R-2 실제 done 재생 — poke 조합 3단 릴레이 · BGM 덕킹 35% → 복원 · 요청 파일
            ctxt = new_ctx(b, viewport={"width": 1600, "height": 900})
            pgt = ctxt.new_page()
            terrs = []
            treqs = []
            pgt.on("pageerror", lambda e: terrs.append("pageerror: " + str(e))[:200])
            pgt.on("console", lambda m: terrs.append("console: " + m.text) if m.type == "error" else None)
            pgt.on("request", lambda r: treqs.append(r.url) if "close_" in r.url else None)
            pgt.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgt.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgt.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgt.wait_for_timeout(500)
            pgt.evaluate("() => BANPICK.cast.stop()")
            if pgt.evaluate("() => BANPICK.bgm.audio().paused"):
                pgt.keyboard.press("a")
                pgt.wait_for_timeout(500)
            bt0 = pgt.evaluate("() => { const a = BANPICK.bgm.audio(); return { p: BANPICK.bgm.playing(), paused: a.paused, vol: a.volume, base: BANPICK.bgm.volume(), duck: BANPICK.cast.duck() }; }")
            ok(bt0["p"] and not bt0["paused"] and abs(bt0["vol"] - bt0["base"]) < 0.01, "BGM 재생 준비 (기본 볼륨 %.2f)" % bt0["vol"])
            pgt.evaluate("""() => {
              const st = BANPICK.state().sets[0];
              st.picks.blue = ["Jayce", "Nidalee", "Xerath", "Varus", "Karma"];
              st.picks.red = ["Zoe", "Ziggs", "Caitlyn", "Lux", "Zyra"];
              BANPICK.cast.trigger('done');
            }""")
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 2000), "done → Step1 캐스터 질문 시작")
            r1 = cast_state(pgt)
            ok(r1["id"] == "close_ask_gyeoul" and r1["cur"]["speaker"] == "ari" and pgt.evaluate("() => BANPICK.cast.queueIds()") == ["close_comp_poke", "close_start_s1"],
               "Step1 ari → '겨울 해설' 질문 (%s) · 큐 [close_comp_poke, close_start_s1]" % r1["id"])
            ok(cast_wait(pgt, "() => BANPICK.cast.duck() <= 0.36", 1500), "마무리 중계 시작 → BGM 덕킹 35%")
            r1b = cast_state(pgt)
            ok(abs(r1b["duck"] - 0.35) < 0.01 and abs(r1b["bgmV"] - bt0["base"] * 0.35) < 0.02, "덕킹 중 BGM 볼륨 = %.2f × 0.35 = %.3f" % (bt0["base"], r1b["bgmV"]))
            cast_finish(pgt)
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_comp_') === 0", 1500), "Step2 해설자 조합 분석 (%s)" % pgt.evaluate("() => BANPICK.cast.currentId()"))
            r2 = cast_state(pgt)
            ok(r2["id"] == "close_comp_poke" and r2["cur"]["speaker"] == "gyeoul" and r2["duck"] <= 0.36, "Step2 화자 gyeoul · poke 구도 멘트 · 덕킹 유지")
            cast_finish(pgt)
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_start_') === 0", 1500), "Step3 세트 개시 콜 (%s)" % pgt.evaluate("() => BANPICK.cast.currentId()"))
            r3 = cast_state(pgt)
            ok(r3["id"] == "close_start_s1" and r3["cur"]["speaker"] == "ari" and r3["duck"] <= 0.36, "Step3 ari · Bo1 = 1세트 개시 · 덕킹 유지")
            cast_finish(pgt)
            ok(cast_wait(pgt, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000), "마무리 중계 종료 → 덕킹 해제")
            r4 = cast_state(pgt)
            ok(abs(r4["bgmV"] - bt0["base"]) < 0.01, "BGM 볼륨 원래 %.2f 로 100%% 복귀 (%.3f)" % (bt0["base"], r4["bgmV"]))
            got_close = sorted(set(urllib.parse.urlparse(u).path.split("/")[-1] for u in treqs if "/assets/banpick/voice/close_" in u))
            ok(got_close == ["close_ask_gyeoul.mp3", "close_comp_poke.mp3", "close_start_s1.mp3"], "3단 마무리 mp3 3개 실제 요청·재생 (%s)" % got_close)
            ok(all(urllib.parse.parse_qs(urllib.parse.urlparse(u).query).get("v") == ["20270102_449"] for u in treqs if "/assets/banpick/voice/close_" in u),
               "3단 마무리 mp3 요청에도 ?v=20270102_449 캐시버스터")

            # R-3 피어리스 세트 번호 — 2세트 early 조합 → Step3 close_start_s2
            pgt.evaluate("""() => {
              const S = BANPICK.state();
              S.mode = 'fearless'; S.bo = 3; S.cur = 1;
              S.sets.push({ picks:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, bans:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, skips:{ blue:[false,false,false,false,false], red:[false,false,false,false,false] }, winner:null });
              const st = S.sets[1];
              st.picks.blue = ['Renekton','LeeSin','Zed','Draven','Pantheon'];
              st.picks.red = ['Darius','Elise','Talon','Kalista','XinZhao'];
              BANPICK.cast.stop();
              BANPICK.cast.trigger('done');
            }""")
            ok(cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 2000), "2세트 done → Step1 시작")
            s2a = cast_state(pgt)
            ok(s2a["id"] == "close_ask_hee" and pgt.evaluate("() => BANPICK.cast.queueIds()") == ["close_comp_early", "close_start_s2"],
               "2세트 early 조합 → Step1 hee 질문 · 큐 [close_comp_early, close_start_s2]")
            cast_finish(pgt)
            cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_comp_') === 0", 1500)
            s2b = cast_state(pgt)
            ok(s2b["id"] == "close_comp_early" and s2b["cur"]["speaker"] == "hee", "Step2 hee · early 구도 멘트")
            cast_finish(pgt)
            cast_wait(pgt, "() => BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_start_') === 0", 1500)
            s2c = cast_state(pgt)
            ok(s2c["id"] == "close_start_s2" and s2c["cur"]["speaker"] == "ari", "Step3 — 현재 세트(2세트)에 맞는 개시 콜 (%s)" % s2c["id"])
            cast_finish(pgt)
            cast_wait(pgt, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000)
            sv = pgt.evaluate("""() => {
              const S = BANPICK.state();
              const out = {};
              S.bo = 5; S.sets = []; for (let i=0;i<5;i++) S.sets.push({ picks:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, bans:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, skips:{ blue:[false,false,false,false,false], red:[false,false,false,false,false] }, winner:null });
              [0,1,3,4].forEach(c => { S.cur = c; out['s' + (c+1)] = BANPICK.cast.closePlan().startId; });
              return out;
            }""")
            ok(sv == {"s1": "close_start_s1", "s2": "close_start_s2", "s4": "close_start_s4", "s5": "close_start_s5"}, "Bo5 세트 번호별 Step3 매칭 (%s)" % sv)
            ok(len(terrs) == 0, "3단 마무리 재생 콘솔 오류 0 %s" % terrs[:2])
            pgt.close()
            ctxt.close()

            # ── S 봇 실시간 해설 프록시 — 20턴 완료(done)·중계 ON → POST /banpick/commentary ──
            print("[S] 실시간 해설 프록시 연동")
            PAYLOAD_JS = """() => {
              const S = BANPICK.state(), st = S.sets[S.cur];
              const nm = id => { const t = document.querySelector('#champGrid .champ[data-champ="' + id + '"] .cname'); return t ? t.textContent : id; };
              const arr = a => a.filter(Boolean).map(nm);
              return { blueTeam: S.teams.blue.name, redTeam: S.teams.red.name, setNumber: S.cur + 1,
                bluePicks: arr(st.picks.blue), redPicks: arr(st.picks.red), blueBans: arr(st.bans.blue), redBans: arr(st.bans.red) };
            }"""
            S_TEXTS = [
                "자, 양 팀 밴픽 완료! 해설석, 이 구도 어떻게 보십니까?",
                "블루팀은 한타 조합, 레드팀은 포킹 조합입니다. 첫 교전이 승부처입니다.",
                "블루팀(파도)과 레드팀(노을)의 대결, 1세트 지금 시작하겠습니다!",
            ]
            commentary_reset()
            ctxS = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxS.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgs1, s1errs = open_page(ctxS, url)
            pgs1.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgs1.fill("#blueName", "블루팀(파도)")
            pgs1.press("#blueName", "Tab")
            pgs1.fill("#redName", "레드팀(노을)")
            pgs1.press("#redName", "Tab")
            pgs1.wait_for_timeout(100)
            play_set(pgs1, 20)
            pgs1.wait_for_timeout(200)
            confirm_swap(pgs1)
            planS = pgs1.evaluate("() => BANPICK.cast.closePlan()")
            expS = pgs1.evaluate(PAYLOAD_JS)
            ok(len(QuietHandler.commentary_reqs) == 0 and pgs1.evaluate("() => document.querySelector('#resLive').hidden"),
               "중계 OFF 상태로 20턴 완료 — 프록시 요청 0 · 자막 없음")
            ok(planS["analyst"] in ("hee", "gyeoul"), "Step 2 구도 분석 기준 analyst = %s (%s)" % (planS["comp"], planS["analyst"]))
            commentary_cfg(200, fish_body("template+fish", S_TEXTS, planS["analyst"], ("close_ask_hee.mp3", "close_comp_teamfight.mp3", "close_start_s1.mp3")))
            pgs1.click("#bgmPlay")
            pgs1.wait_for_timeout(500)
            ok(pgs1.evaluate("() => BANPICK.bgm.playing() && Math.abs(BANPICK.bgm.audio().volume - 0.6) < 0.01"), "BGM 재생 준비 (볼륨 0.6)")
            pgs1.click("#castBtn")   # 사용자 클릭 → 중계 ON → 완료 상태 → done → 프록시 요청
            ok(cast_wait(pgs1, "() => BANPICK.cast.current() && BANPICK.cast.currentId() === 'live_1' && BANPICK.cast.playing()", 3000),
               "중계 ON → 프록시 응답 즉시 ari → 해설자 → ari 재생 시작 (%s)" % pgs1.evaluate("() => BANPICK.cast.currentId()"))
            ok(len(QuietHandler.commentary_reqs) == 1, "POST /banpick/commentary 요청 1회")
            rq = QuietHandler.commentary_reqs[0]
            ok(rq["content_type"].startswith("application/json"), "Content-Type: application/json (%s)" % rq["content_type"])
            try:
                body = json.loads(rq["raw"])
            except Exception:
                body = {}
            want_keys = ["analyst", "blueBans", "bluePicks", "blueTeam", "mode", "redBans", "redPicks", "redTeam", "setNumber"]
            ok(sorted(body.keys()) == want_keys, "페이로드 키 9개 일치 (%s)" % sorted(body.keys()))
            ok(body.get("blueTeam") == expS["blueTeam"] == "블루팀(파도)" and body.get("redTeam") == expS["redTeam"] == "레드팀(노을)" and body.get("setNumber") == 1,
               "팀명·세트 번호 — %s vs %s · 세트 %s" % (body.get("blueTeam"), body.get("redTeam"), body.get("setNumber")))
            ok(body.get("analyst") == planS["analyst"] and body.get("mode") == "close", "analyst = closePlan 기준(%s) · mode=close" % body.get("analyst"))
            ok(body.get("bluePicks") == expS["bluePicks"] and body.get("redPicks") == expS["redPicks"]
               and len(body.get("bluePicks") or []) == 5 and len(body.get("redPicks") or []) == 5
               and body.get("blueBans") == expS["blueBans"] and body.get("redBans") == expS["redBans"],
               "10픽·밴 = 화면의 챔피언 이름 그대로 (%s / %s)" % (body.get("bluePicks"), body.get("redPicks")))
            c1s = cast_state(pgs1)
            ok(c1s["cur"]["cue"] == "live" and c1s["cur"]["proxy"] is True and c1s["cur"]["speaker"] == "ari" and c1s["cur"]["url"].startswith("data:audio/mpeg;base64,"),
               "Step1 — 아리 · data:audio/mpeg 로 변환 재생 (id=%s)" % c1s["id"])
            ok(pgs1.evaluate("() => BANPICK.cast.queueIds()") == ["live_2", "live_3"], "큐 = [해설자 → 아리] (live_2, live_3)")
            sub = pgs1.evaluate(SUBTITLE_JS)
            ok(not sub["hidden"] and sub["cls"] == "res-live live" and sub["state"] == "LIVE" and len(sub["lines"]) == 3 and [l["txt"] for l in sub["lines"]] == S_TEXTS,
               "완료 카드 자막 3줄 노출 · LIVE")
            spk_ko = {"hee": "해설 · 희", "gyeoul": "해설 · 겨울"}[planS["analyst"]]
            ok("on" in sub["lines"][0]["cls"] and sub["lines"][0]["spk"] == "ari" and sub["lines"][0]["name"] == "캐스터 · 아리"
               and "on" not in sub["lines"][1]["cls"] and sub["lines"][1]["spk"] == planS["analyst"] and sub["lines"][1]["name"] == spk_ko
               and "on" not in sub["lines"][2]["cls"] and sub["lines"][2]["spk"] == "ari",
               "자막 활성 줄 = 현재 재생 화자 (캐스터 · 아리 → %s → 캐스터 · 아리)" % spk_ko)
            ok(sub["top"] >= 0 and sub["bottom"] <= sub["vh"], "1600×900 자막 블록 화면 안 (%d~%d)" % (sub["top"], sub["bottom"]))
            ok(cast_wait(pgs1, "() => BANPICK.cast.duck() <= 0.36", 1500), "실시간 해설 시작 → BGM 덕킹 35%")
            d1 = cast_state(pgs1)
            ok(abs(d1["duck"] - 0.35) < 0.01 and abs(d1["bgmV"] - 0.6 * 0.35) < 0.02, "덕킹 중 BGM 볼륨 = 0.6 × 0.35 = 0.21 (%.3f)" % d1["bgmV"])
            shot(pgs1, "20_proxy_live_commentary_1600x900.png")
            cast_finish(pgs1)
            ok(cast_wait(pgs1, "() => BANPICK.cast.currentId() === 'live_2'", 1500), "Step2 — 해설자 조합 멘트 (live_2)")
            c2s = cast_state(pgs1)
            sub2 = pgs1.evaluate(SUBTITLE_JS)
            ok(c2s["cur"]["speaker"] == planS["analyst"] and c2s["duck"] <= 0.36 and "on" in sub2["lines"][1]["cls"] and "done" in sub2["lines"][0]["cls"],
               "Step2 화자 = %s · 자막 2줄째 활성 · 1줄째 완료 · 덕킹 유지" % planS["analyst"])
            cast_finish(pgs1)
            ok(cast_wait(pgs1, "() => BANPICK.cast.currentId() === 'live_3'", 1500), "Step3 — 아리 세트 개시 멘트 (live_3)")
            c3s = cast_state(pgs1)
            sub3 = pgs1.evaluate(SUBTITLE_JS)
            ok(c3s["cur"]["speaker"] == "ari" and "on" in sub3["lines"][2]["cls"], "Step3 화자 ari · 자막 3줄째 활성")
            cast_finish(pgs1)
            ok(cast_wait(pgs1, "() => !BANPICK.cast.playing() && BANPICK.cast.duck() >= 0.999", 2000), "실시간 해설 종료 → 덕킹 해제")
            c4s = cast_state(pgs1)
            sub4 = pgs1.evaluate(SUBTITLE_JS)
            ok(abs(c4s["bgmV"] - 0.6) < 0.01 and c4s["status"] == "done", "BGM 볼륨 0.6 으로 100% 복원 · 해설 상태 done")
            ok(not sub4["hidden"] and sub4["cls"] == "res-live ended" and sub4["state"] == "END" and len(sub4["lines"]) == 3
               and all("done" in l["cls"].split() and "on" not in l["cls"].split() for l in sub4["lines"]), "종료 후 자막 3줄 유지 · END 표시")
            ok(len(s1errs) == 0, "실시간 해설 성공 경로 콘솔 오류 0 %s" % s1errs[:2])
            pgs1.close()
            ctxS.close()

            # S-2 llm+fish — 피어리스 2세트(세트 번호 2) · LLM 대본 자막 · 중계 OFF → 자막 내림
            commentary_reset()
            ctxS2 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxS2.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgs2, s2errs = open_page(ctxS2, url)
            pgs2.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            planS2 = pgs2.evaluate("""() => {
              const S = BANPICK.state();
              S.mode = 'fearless'; S.bo = 3; S.cur = 1;
              while (S.sets.length < 2) S.sets.push({ picks:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, bans:{ blue:[null,null,null,null,null], red:[null,null,null,null,null] }, skips:{ blue:[false,false,false,false,false], red:[false,false,false,false,false] }, winner:null });
              const st = S.sets[1];
              st.picks.blue = ['Renekton','LeeSin','Zed','Draven','Pantheon'];
              st.picks.red = ['Darius','Elise','Talon','Kalista','XinZhao'];
              st.bans.blue = ['Aatrox','Gwen','Olaf',null,null];
              st.bans.red = ['Sett','Shen','Viego','Ahri','Jinx'];
              return BANPICK.cast.closePlan();
            }""")
            L_TEXTS = ["자, 양 팀 밴픽 완료! 해설석, 이 구도 어떻게 보십니까?", "초반 주도권은 블루, 후반 밸류는 레드가 챙깁니다. ", "블루팀과 레드팀의 대결, 2세트 지금 시작하겠습니다!"]
            commentary_cfg(200, fish_body("llm+fish", L_TEXTS, planS2["analyst"], ("close_ask_gyeoul.mp3", "close_comp_early.mp3", "close_start_s2.mp3")))
            pgs2.click("#castBtn")
            ok(cast_wait(pgs2, "() => BANPICK.cast.currentId() === 'live_1'", 3000), "llm+fish 응답도 성공 처리 (live_1)")
            try:
                body2 = json.loads(QuietHandler.commentary_reqs[0]["raw"])
            except Exception:
                body2 = {}
            ok(body2.get("setNumber") == 2 and body2.get("analyst") == planS2["analyst"] and body2.get("mode") == "close",
               "세트 번호 = S.cur+1 = 2 · analyst = %s" % body2.get("analyst"))
            ok(body2.get("blueBans") == ["아트록스", "그웬", "올라프"] and len(body2.get("redBans") or []) == 5,
               "건너뛴 밴(null)은 빼고 이름만 전송 (%s)" % body2.get("blueBans"))
            sub_llm = pgs2.evaluate(SUBTITLE_JS)
            ok(not sub_llm["hidden"] and [l["txt"] for l in sub_llm["lines"]] == [x.strip() for x in L_TEXTS], "LLM 대본 3줄이 자막으로 표시")
            pgs2.click("#castBtn")   # 중계 OFF
            pgs2.wait_for_timeout(120)
            ok(pgs2.evaluate("() => BANPICK.cast.commentary().status === 'idle' && !BANPICK.cast.playing() && document.querySelector('#resLive').hidden"),
               "중계 OFF → 실시간 해설 정지 · 자막 내림 · 상태 idle")
            ok(len(s2errs) == 0, "llm+fish 경로 콘솔 오류 0 %s" % s2errs[:2])
            pgs2.close()
            ctxS2.close()

            # S-3 폴백 — template_only · 429 · 세그먼트 누락 · 500 → 로컬 0원 3단 마무리로 조용히
            commentary_reset()
            ctxS3 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxS3.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgs3, s3errs = open_page(ctxS3, url)
            pgs3.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            play_set(pgs3, 20)
            pgs3.wait_for_timeout(150)
            planS3 = pgs3.evaluate("() => BANPICK.cast.closePlan()")
            t_only = {"ok": True, "source": "template_only", "segments": [
                {"speaker": "ari", "text": "자, 양 팀 밴픽 완료! 구도 보겠습니다.", "audio_b64": "", "mime": "audio/mpeg"},
                {"speaker": planS3["analyst"], "text": "조합은 팽팽합니다.", "audio_b64": "", "mime": "audio/mpeg"},
                {"speaker": "ari", "text": "1세트 시작합니다!", "audio_b64": "", "mime": "audio/mpeg"}]}
            partial = fish_body("llm+fish", ["가", "나", "다"], planS3["analyst"])
            partial["segments"][1]["audio_b64"] = ""
            CASES3 = [
                ("template_only", 200, t_only),
                ("429 레이트리밋", 429, {"ok": False, "code": "rate_limited"}),
                ("세그먼트 audio_b64 누락", 200, partial),
                ("500 서버 오류", 500, {"ok": False, "code": "error"}),
            ]
            for label, stcode, cbody in CASES3:
                commentary_cfg(stcode, cbody)
                n0 = len(QuietHandler.commentary_reqs)
                pgs3.click("#castBtn")   # 중계 ON → done → 프록시
                ok(cast_wait(pgs3, "() => BANPICK.cast.commentary().status === 'fallback' && !!BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 2500),
                   "[%s] 즉시 로컬 3단 마무리로 폴백 (%s)" % (label, pgs3.evaluate("() => BANPICK.cast.currentId()")))
                fb = pgs3.evaluate("() => ({ sub: document.querySelector('#resLive').hidden, q: BANPICK.cast.queueIds(), toast: document.querySelector('#toast').textContent })")
                ok(fb["sub"] and fb["q"] == [planS3["compId"], planS3["startId"]] and len(QuietHandler.commentary_reqs) == n0 + 1 and fb["toast"] == "3인 중계석 ON",
                   "[%s] 자막 없음 · 큐 [Step2, Step3] · 에러 토스트 없음 (%s / %s)" % (label, fb["q"], fb["toast"]))
                pgs3.click("#castBtn")   # 중계 OFF → 정지·상태 초기화
                pgs3.wait_for_timeout(100)
                ok(pgs3.evaluate("() => BANPICK.cast.commentary().status === 'idle' && !BANPICK.cast.playing() && document.querySelector('#resLive').hidden"),
                   "[%s] 중계 OFF → 상태 초기화" % label)
            perr3 = [e for e in s3errs if e.startswith("pageerror")]
            cerr3 = [e for e in s3errs if e.startswith("console") and "Failed to load resource" not in e]
            ok(len(perr3) == 0 and len(cerr3) == 0, "폴백 경로 스크립트 오류 0 · 앱 콘솔 오류 0 (브라우저 리소스 로그 %d건 제외) %s" % (len(s3errs) - len(perr3) - len(cerr3), (perr3 + cerr3)[:2]))
            pgs3.close()
            ctxS3.close()

            # S-4 타임아웃 — 350ms(시험값) 안에 응답이 없으면 로컬 폴백, 늦게 온 응답은 버린다
            commentary_reset()
            ctxS4 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxS4.add_init_script("window.BANPICK_COMMENTARY_TIMEOUT = 350; localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgs4, s4errs = open_page(ctxS4, url)
            pgs4.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            play_set(pgs4, 20)
            pgs4.wait_for_timeout(150)
            planS4 = pgs4.evaluate("() => BANPICK.cast.closePlan()")
            commentary_cfg(200, fish_body("template+fish", S_TEXTS, planS4["analyst"]), delay=1.2)
            pgs4.evaluate("() => window.BANPICK.cutin.close()")
            t0 = time.time()
            pgs4.click("#castBtn")
            ok(cast_wait(pgs4, "() => BANPICK.cast.commentary().status === 'fallback' && !!BANPICK.cast.current() && BANPICK.cast.currentId().indexOf('close_ask_') === 0", 1500),
               "타임아웃(기본 20초 · 시험 350ms) → 로컬 폴백 (%.2f초)" % (time.time() - t0))
            ok(time.time() - t0 < 1.1, "폴백은 늦은 응답(1.2초)을 기다리지 않고 먼저 끝난다 (%.2f초)" % (time.time() - t0))
            pgs4.wait_for_timeout(1300)   # 늦게 도착한 응답
            late = pgs4.evaluate("() => ({ st: BANPICK.cast.commentary().status, id: BANPICK.cast.currentId(), sub: document.querySelector('#resLive').hidden, lines: document.querySelectorAll('#resLiveLines .rl-line').length })")
            ok(late["st"] == "fallback" and late["sub"] and late["lines"] == 0 and str(late["id"] or "").startswith("close_ask_"),
               "늦게 온 프록시 응답은 무시 — 로컬 중계 유지 (%s · %s)" % (late["st"], late["id"]))
            ok(len([e for e in s4errs if e.startswith("pageerror")]) == 0, "타임아웃 경로 스크립트 오류 0 %s" % s4errs[:2])
            pgs4.close()
            ctxS4.close()

            # S-5 대기 중 되돌리기 — 늦게 온 응답은 재생·자막 없이 버린다
            commentary_reset()
            ctxS5 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxS5.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgs5, s5errs = open_page(ctxS5, url)
            pgs5.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            play_set(pgs5, 20)
            pgs5.wait_for_timeout(150)
            planS5 = pgs5.evaluate("() => BANPICK.cast.closePlan()")
            commentary_cfg(200, fish_body("template+fish", S_TEXTS, planS5["analyst"]), delay=0.9)
            pgs5.click("#castBtn")   # 요청 시작 (0.9초 지연 응답)
            ok(cast_wait(pgs5, "() => BANPICK.cast.commentary().status === 'loading'", 1000), "프록시 요청 대기 상태(loading)")
            pgs5.click("#undoBtn")   # 20번째 픽 되돌리기 → 완료 해제
            pgs5.wait_for_timeout(120)
            ok(pgs5.evaluate("() => BANPICK.cast.commentary().status === 'idle' && document.querySelector('#resLive').hidden"), "되돌리기 → 대기 요청 취소 · 상태 idle")
            pgs5.wait_for_timeout(1200)   # 늦게 도착한 응답
            st5 = pgs5.evaluate("() => ({ st: BANPICK.cast.commentary().status, playing: BANPICK.cast.playing(), cur: BANPICK.cast.currentId(), sub: document.querySelector('#resLive').hidden, lines: document.querySelectorAll('#resLiveLines .rl-line').length })")
            ok(st5["st"] == "idle" and st5["sub"] and st5["lines"] == 0 and st5["cur"] is None and st5["playing"] is False,
               "늦게 온 응답은 버림 — 재생·자막 없음 (%s)" % st5)
            ok(len([e for e in s5errs if e.startswith("pageerror")]) == 0, "되돌리기 경로 스크립트 오류 0 %s" % s5errs[:2])
            pgs5.close()
            ctxS5.close()

            # ── T 역할군별 LCK 해설 — 6역할 픽/밴 매칭 · 연속 중복 방지 · 미출현 금지어 0건 ──
            print("[T] 역할군별 LCK 해설 (6역할 픽/밴 매칭)")
            banned_word = "멸" + "망전"
            for rel in ("banpick.html", os.path.join("assets", "banpick", "voice", "manifest.json"), os.path.join("tests", "web_banpick_test.py")):
                src_txt = open(os.path.join(ROOT, rel), encoding="utf-8").read()
                ok(src_txt.count(banned_word) == 0, "%s — 금지어 0건" % rel)
            html_txt = open(os.path.join(ROOT, "banpick.html"), encoding="utf-8").read()
            ok("var CAST_VER = '20270102_449';" in html_txt
               and "var CAST_MANIFEST_URL = 'assets/banpick/voice/manifest.json?v=' + CAST_VER;" in html_txt
               and "CAST_SRC + raw.file + '?v=' + CAST_VER" in html_txt,
               "캐시버스터 상수 CAST_VER '20270102_449' — manifest.json?v= · 해설 mp3 ?v= 부착")
            ok(re.findall(r"assets/banpick/voice/[A-Za-z0-9_./-]+\.mp3", html_txt) == [],
               "banpick.html 안에 해설 mp3 하드코딩 URL 0건 (전부 manifest + CAST_VER 경유)")
            open02 = [x for x in man["items"] if x["id"] == "ari_open_02"][0]
            ok(open02["text"] == "오늘의 밴픽 무대, 열렸습니다! 블루팀부터 들어갑니다!" and open02["speaker"] == "ari",
               "ari_open_02 대본 갱신 — '오늘의 밴픽 무대, 열렸습니다! 블루팀부터 들어갑니다!'")
            ok(os.path.getsize(os.path.join(vdir, open02["file"])) == open02["bytes"] and open02["bytes"] > 20000,
               "ari_open_02.mp3 재생성 파일 존재·용량 일치 (%dB)" % open02["bytes"])
            role_ok = True
            for role in ["tank", "fighter", "assassin", "mage", "marksman", "support"]:
                pids = sorted([x["id"] for x in role_pick_items if x.get("role") == role])
                bids = sorted([x["id"] for x in role_ban_items if x.get("role") == role])
                if pids != ["pick_%s_%d" % (role, i) for i in (1, 2, 3)] or bids != ["ban_" + role]:
                    role_ok = False
            ok(role_ok, "6역할 — 픽 pick_{role}_1~3 · 밴 ban_{role} id/role 태그 일치")
            smap = {x["id"]: x["speaker"] for x in role_pick_items + role_ban_items}
            ok(all(smap["pick_%s_%d" % (r, i)] == sp for r in ["tank", "fighter", "assassin", "mage", "marksman", "support"] for i, sp in ((1, "hee"), (2, "gyeoul"), (3, "ari")))
               and smap["ban_tank"] == "gyeoul" and smap["ban_fighter"] == "hee" and smap["ban_assassin"] == "ari"
               and smap["ban_mage"] == "gyeoul" and smap["ban_marksman"] == "hee" and smap["ban_support"] == "gyeoul",
               "역할군 화자 배정 — 픽 1 희·2 겨울·3 아리 · 밴 탱커/메이지/서포터 겨울 · 전사/원딜 희 · 암살자 아리")
            ok(all(os.path.isfile(os.path.join(vdir, x["file"])) and os.path.getsize(os.path.join(vdir, x["file"])) == x["bytes"] and x["bytes"] > 20000 for x in role_pick_items + role_ban_items),
               "역할군 mp3 24개 파일 존재·용량 일치 (총 %.0fKB)" % (sum(x["bytes"] for x in role_pick_items + role_ban_items) / 1024.0))

            ctxt2 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxt2.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgt2, t2errs = open_page(ctxt2, url)
            pgt2.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            rp = pgt2.evaluate("() => BANPICK.cast.rolePools()")
            ok(rp["pick"] == {"tank": 3, "fighter": 3, "assassin": 3, "mage": 3, "marksman": 3, "support": 3}
               and rp["ban"] == {"tank": 1, "fighter": 1, "assassin": 1, "mage": 1, "marksman": 1, "support": 1},
               "rolePools — 픽 6역할×3 · 밴 6역할×1 로드 (%s)" % rp)
            rof = pgt2.evaluate("() => ({ ornn: BANPICK.cast.roleOf('Ornn'), aatrox: BANPICK.cast.roleOf('Aatrox'), zed: BANPICK.cast.roleOf('Zed'), syndra: BANPICK.cast.roleOf('Syndra'), jinx: BANPICK.cast.roleOf('Jinx'), rakan: BANPICK.cast.roleOf('Rakan'), alistar: BANPICK.cast.roleOf('Alistar'), ahri: BANPICK.cast.roleOf('Ahri'), lulu: BANPICK.cast.roleOf('Lulu'), nami: BANPICK.cast.roleOf('Nami'), viego: BANPICK.cast.roleOf('Viego') })")
            ok(rof == {"ornn": "tank", "aatrox": "fighter", "zed": "assassin", "syndra": "mage", "jinx": "marksman", "rakan": "support", "alistar": "tank", "ahri": "mage", "lulu": "support", "nami": "support", "viego": "fighter"},
               "DDragon tags → 6역할 매핑 (다중 태그는 첫 태그 우선) %s" % rof)
            pgt2.click("#castBtn")
            pgt2.wait_for_timeout(200)
            cast_finish(pgt2)
            cast_wait(pgt2, "() => !BANPICK.cast.playing()", 1500)

            BAN_CASES = [("tank", "Ornn"), ("fighter", "Aatrox"), ("assassin", "Zed"), ("mage", "Syndra"), ("marksman", "Jinx"), ("support", "Rakan")]
            for role, cid in BAN_CASES:
                pgt2.evaluate("(cid) => BANPICK.cast.trigger('ban1', { champId: cid })", cid)
                pgt2.wait_for_timeout(120)
                cb2 = cast_state(pgt2)
                lr2 = cb2["lastRole"] or {}
                ok(cb2["cur"] and cb2["id"] == "ban_" + role and cb2["cur"]["cue"] == "role_ban" and cb2["cur"].get("role") == role
                   and lr2.get("role") == role and lr2.get("id") == cb2["id"] and lr2.get("kind") == "role_ban",
                   "%s(밴) → ban_%s 역할군 밴 멘트 (화자 %s · lastRole %s)" % (cid, role, (cb2["cur"] or {}).get("speaker"), lr2.get("id")))
                cast_finish(pgt2)
                cast_wait(pgt2, "() => !BANPICK.cast.playing()", 1500)

            PICK_CASES = [("tank", "Ornn"), ("fighter", "Gwen"), ("assassin", "Akali"), ("mage", "Anivia"), ("marksman", "Caitlyn"), ("support", "Nami")]
            for role, cid in PICK_CASES:
                pgt2.evaluate("(cid) => BANPICK.cast.trigger('pick1', { champId: cid })", cid)
                pgt2.wait_for_timeout(120)
                cs2 = cast_state(pgt2)
                lr3 = cs2["lastRole"] or {}
                ok(cs2["cur"] and re.search(r"^pick_%s_\d$" % role, cs2["id"] or "") is not None and cs2["cur"]["cue"] == "role_pick"
                   and cs2["cur"].get("role") == role and lr3.get("role") == role and lr3.get("id") == cs2["id"] and lr3.get("kind") == "role_pick"
                   and cs2["cur"]["speaker"] in ("hee", "gyeoul", "ari"),
                   "%s(픽) → pick_%s_* 역할군 픽 멘트 (%s · 화자 %s)" % (cid, role, cs2["id"], (cs2["cur"] or {}).get("speaker")))
                cast_finish(pgt2)
                cast_wait(pgt2, "() => !BANPICK.cast.playing()", 1500)

            tank_ids, tank_spk = [], []
            for _ in range(6):
                pgt2.evaluate("() => BANPICK.cast.trigger('pick1', { champId: 'Ornn' })")
                pgt2.wait_for_timeout(120)
                cs3 = cast_state(pgt2)
                tank_ids.append(cs3["id"])
                tank_spk.append((cs3["cur"] or {}).get("speaker"))
                cast_finish(pgt2)
                cast_wait(pgt2, "() => !BANPICK.cast.playing()", 1500)
            ok(all(re.search(r"^pick_tank_\d$", x or "") for x in tank_ids) and all(tank_ids[i] != tank_ids[i + 1] for i in range(len(tank_ids) - 1))
               and all(tank_spk[i] != tank_spk[i + 1] for i in range(len(tank_spk) - 1)) and len(set(tank_ids)) == 3,
               "같은 역할(탱커) 6연속 픽 — 3종 모두 재생 · 직전 클립·연속 같은 화자 0 (%s / %s)" % (tank_ids, tank_spk))

            pgt2.evaluate("() => BANPICK.cast.trigger('ban1', { champId: 'Ornn' })")
            pgt2.wait_for_timeout(120)
            bt1 = cast_state(pgt2)
            cast_finish(pgt2)
            cast_wait(pgt2, "() => !BANPICK.cast.playing()", 1500)
            pgt2.evaluate("() => BANPICK.cast.trigger('ban1', { champId: 'Shen' })")
            pgt2.wait_for_timeout(120)
            bt2 = cast_state(pgt2)
            ok(bt1["id"] == "ban_tank" and bt2["id"] != "ban_tank" and "_ban1_" in (bt2["id"] or "") and bt2["cur"]["cue"] == "ban1",
               "같은 역할 밴 2연속 — 첫 번째 ban_tank → 두 번째는 일반 밴 풀 폴백으로 연속 중복 0 (%s → %s)" % (bt1["id"], bt2["id"]))
            cast_finish(pgt2)
            cast_wait(pgt2, "() => !BANPICK.cast.playing()", 1500)
            ok(len(t2errs) == 0, "역할군 해설 콘솔 오류 0 %s" % t2errs[:2])
            pgt2.close()
            ctxt2.close()

            # ── U SQUAD.GG 오리지널 아트 시스템 ──────────────────────
            print("[U] SQUAD.GG 오리지널 아트 시스템")
            html_src = open(os.path.join(ROOT, "banpick.html"), encoding="utf-8").read()
            for bad in ("// BLUE_SIDE", "// RED_SIDE", "// DRAFT_ROOM", "// SYSTEM_BAN", "// LIVE_COMMENTARY", "// SELECTED",
                        "// CREATE_ROOM", "// ROOM_INFO", "// DRAFT_REPORT", "// FREE_PLACEMENT", "// DRAFT_COMPLETE"):
                ok(bad not in html_src, "해커 슬래시 라벨 제거 — '%s' 0건" % bad)
            for old_cls in ("cutin-slices", "cutin-scan", "cutin-stamp", "border-left:2px solid; border-top:2px solid"):
                ok(old_cls not in html_src, "구 auc.gg풍 요소 제거 — '%s' 0건" % old_cls)
            for old_col in ("22d3ee", "f43f5e", "--cyan", "--rose"):
                ok(old_col not in html_src, "구 네온 색상 제거 — '%s' 0건" % old_col)
            for need in ("--gold:#d4af37", "--blue:#2a7be4", "--red:#d94646", "#6fb6ff", "#ff8a65",
                         "cutin-doors", "sealSlam", "plateUp", "banWipe", "pickZoom", "shimmerSweep",
                         "LIVE COMMENTARY", "BLUE TEAM", "RED TEAM"):
                ok(need in html_src, "SQUAD.GG 오리지널 아트 요소 존재 — '%s'" % need)

            ctxu = new_ctx(b, viewport={"width": 1600, "height": 900})
            ugu, uerrs = open_page(ctxu, url)
            ugu.wait_for_timeout(900)
            u0 = ugu.evaluate("""() => {
              const bg = getComputedStyle(document.querySelector('.bg-grid')).backgroundImage;
              const bgBefore = getComputedStyle(document.querySelector('.bg-grid'), '::before').backgroundImage;
              const bp = getComputedStyle(document.querySelector('#bluePanel'));
              const rp = getComputedStyle(document.querySelector('#redPanel'));
              const tl = document.querySelector('#timeline').getBoundingClientRect();
              const deck = document.querySelector('.dc-plate').getBoundingClientRect();
              const barL = document.querySelector('#timerBar').getBoundingClientRect();
              const barR = document.querySelector('#timerBarR').getBoundingClientRect();
              const g2 = document.querySelector('#tlTrack .tl-group:nth-child(2)');
              return {
                text: document.body.innerText,
                bg: bg, bgBefore: bgBefore, bpClip: bp.clipPath, rpClip: rp.clipPath,
                tlW: Math.round(tl.width), vw: window.innerWidth,
                deckW: Math.round(deck.width), deckH: Math.round(deck.height),
                bars: [Math.round(barL.width), Math.round(barR.width)],
                groups: [...document.querySelectorAll('#tlTrack .tl-lbl')].map(e => e.textContent),
                sep: g2 ? getComputedStyle(g2, '::before').width : '',
              };
            }""")
            ok("//" not in u0["text"], "화면 글자에 해커 슬래시 0건")
            ok("repeating-linear-gradient" in u0["bg"] and "conic-gradient" in u0["bgBefore"] and "34px" not in u0["bg"], "아레나 배경 — 사선 텍스처 + 상단 빔, 체커 그리드 제거")
            ok(u0["bpClip"] != "none" and u0["rpClip"] != "none" and u0["bpClip"] != u0["rpClip"], "블루/레드 사선 챔퍼드 플레이트")
            ok(u0["deckW"] >= 330 and 44 <= u0["deckH"] <= 60, "헥스텍 골드 스코어보드 리본 (%d×%d)" % (u0["deckW"], u0["deckH"]))
            ok(abs(u0["bars"][0] - u0["bars"][1]) <= 1 and u0["bars"][0] > 200, "좌우 대칭 듀얼 프로그레스 바 (%s)" % u0["bars"])
            ok(u0["groups"] == ["BAN 1", "PICK 1", "BAN 2", "PICK 2"] and u0["sep"] == "1px", "타임라인 골드 구분선 · 섹션 헤더")
            ok(u0["tlW"] >= u0["vw"] - 1, "타임라인 풀폭 (%dpx)" % u0["tlW"])
            ok(len(ugu.evaluate(EMO_JS)) == 0 and len(uerrs) == 0, "아트 시스템 화면 이모지 0 · 콘솔 오류 0 %s" % uerrs[:2])
            ugu.close()
            ctxu.close()

            # ── V 5인 로스터 + 매 턴 실시간 해설(mode:turn) ─────────────────────
            print("[V] 5인 로스터 선택 + 매 턴 실시간 해설(mode:turn)")
            html_v = open(os.path.join(ROOT, "banpick.html"), encoding="utf-8").read()
            ok("TURN_TIMEOUT_MS = 3800" in html_v and "mode: 'turn'" in html_v and "turnPayload" in html_v
               and "rosterMatch" in html_v and "rosterSyncInputs" in html_v and "data/auctions.json" in html_v
               and 'id="turnLive"' in html_v and 'id="rosterModal"' in html_v and "data-roster-open" in html_v,
               "정적 — mode:turn · 4.5초 타임아웃 · 로스터 모달·data/auctions.json fetch · 1줄 티커 존재")
            RAW_AUC = json.load(open(os.path.join(ROOT, "data", "auctions.json"), encoding="utf-8"))
            clan_expect = {}
            for au in (RAW_AUC.get("auctions") or []):
                for tm in (au.get("teams") or []):
                    for pl in (tm.get("players") or []):
                        nm = str(pl.get("name") or "").strip()
                        if nm:
                            clan_expect.setdefault(nm.lower().replace(" ", ""), nm)
            exp_clan_n = len(clan_expect)

            # V-1 로스터 모달 — data/auctions.json 자동완성 · 5슬롯 선택 · 직접 입력 · 모스트 자동 매핑 · 선수명 표시 · 해시
            commentary_reset()
            ctxV = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxV.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgv, verrs = open_page(ctxV, url)
            pgv.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgv.wait_for_function("() => BANPICK.roster.clan().loaded || BANPICK.roster.clan().error", timeout=5000)
            cl = pgv.evaluate("() => BANPICK.roster.clan()")
            ok(cl["loaded"] and cl["count"] == exp_clan_n, "data/auctions.json 파싱 — 클랜원 %d명(표기 중복 통합) (%s)" % (exp_clan_n, cl["count"]))
            ok(all(x["name"] and x["pos"] for x in cl["list"][:20]), "클랜원 명단에 닉네임·주포지션 자동 완성값 존재")
            dl_n = pgv.evaluate("() => document.querySelectorAll('#rosterClanList option').length")
            ok(dl_n == exp_clan_n, "자동완성 datalist 옵션 %d개 = 클랜원 수" % dl_n)
            pgv.eval_on_selector('[data-roster-open="blue"]', "el => el.click()")
            pgv.wait_for_timeout(200)
            rv = pgv.evaluate("""() => ({ open: BANPICK.roster.isOpen(),
              rows: document.querySelectorAll('#rosterModal .rrow').length,
              rmost: document.querySelectorAll('#rosterModal .rmost').length,
              champList: !!document.querySelector('#rosterChampList'),
              bpos: [...document.querySelectorAll('.rrow[data-side="blue"] .rpos')].map(e => e.textContent),
              rpos: [...document.querySelectorAll('.rrow[data-side="red"] .rpos')].map(e => e.textContent) })""")
            ok(rv["open"] and rv["rows"] == 10 and rv["bpos"] == ["탑", "정글", "미드", "원딜", "서폿"] and rv["rpos"] == ["탑", "정글", "미드", "원딜", "서폿"],
               "팀 헤더 '로스터 설정' → 골드 프레임 모달 · 블루 5 + 레드 5슬롯(탑·정글·미드·원딜·서폿)")
            ok(rv["rmost"] == 0 and not rv["champList"],
               "로스터 모달 — 수동 모스트 챔피언 선택 UI 삭제(.rmost 0개 · 챔피언 datalist 없음)")
            ok(len(pgv.evaluate(EMO_JS)) == 0, "로스터 모달 이모지 0건")
            box = pgv.evaluate(ROSTER_BOX_JS)
            ok(box["top"] >= 0 and box["bottom"] <= box["vh"] and box["left"] >= 0 and box["right"] <= box["vw"] and box["sh"] <= 902 and box["sw"] <= box["cw"],
               "1600×900 로스터 모달 화면 안 한 화면 (%d~%d)" % (box["top"], box["bottom"]))
            shot(pgv, "v_roster_modal_1600x900.png")
            mem0 = next(x for x in cl["list"] if x["pos"])
            pgv.fill('.rrow[data-side="blue"][data-idx="0"] .rname', mem0["name"])
            pgv.wait_for_timeout(120)
            m0 = pgv.evaluate("() => document.querySelector('.rrow[data-side=\"blue\"][data-idx=\"0\"] .rmeta').textContent")
            ok(mem0["pos"] in m0, "선수 선택 → 주포지션 자동 표시 ('%s' → '%s')" % (mem0["name"], m0))
            # 내부 champs 데이터(모스트·시그니처)는 유지 — 수동 입력 UI 없이 roster API·자동 매핑으로만 채워진다
            pgv.evaluate("() => BANPICK.roster.set('blue', 0, %s, ['아지르', '요네'])" % json.dumps(mem0["name"], ensure_ascii=False))
            pgv.fill('.rrow[data-side="blue"][data-idx="1"] .rname', "노을")
            pgv.wait_for_timeout(150)
            auto_n = pgv.evaluate("() => (BANPICK.roster.get().blue[1] || {}).champs || []")
            ok(auto_n == ["아리"], "선수 이름 입력 → 저장된 모스트/시그니처 자동 매핑 (노을 → %s)" % (auto_n,))
            pgv.fill('.rrow[data-side="red"][data-idx="4"] .rname', "목록에없는선수")
            pgv.wait_for_timeout(120)
            ro = pgv.evaluate("() => BANPICK.roster.get()")
            ok(ro["blue"][0] == {"name": mem0["name"], "champs": ["아지르", "요네"]} and ro["blue"][1] == {"name": "노을", "champs": ["아리"]}
               and ro["red"][4] == {"name": "목록에없는선수", "champs": []},
               "5슬롯 선택·직접 입력·저장된 모스트 자동 매핑이 S.roster 에 반영")
            meta_direct = pgv.evaluate("() => document.querySelector('.rrow[data-side=\"red\"][data-idx=\"4\"] .rmeta').textContent")
            ok(meta_direct == "직접 입력", "목록에 없는 선수는 직접 입력으로 동작 ('%s')" % meta_direct)
            cnt = pgv.evaluate("() => document.querySelector('#rosterCount_blue').textContent")
            ok(cnt == "2 / 5", "팀별 선택 카운터 (블루 %s)" % cnt)
            pgv.click('#rosterApply')
            pgv.wait_for_timeout(150)
            ok(not pgv.evaluate("() => BANPICK.roster.isOpen()"), "'적용' → 모달 닫힘")
            pl0 = pgv.evaluate("() => document.querySelector('.slot.pick[data-side=\"blue\"][data-idx=\"0\"] .pplayer').textContent")
            pl1 = pgv.evaluate("() => document.querySelector('.slot.pick[data-side=\"blue\"][data-idx=\"1\"] .pplayer').textContent")
            hide_cnt = pgv.evaluate("() => document.querySelectorAll('.slot.pick.has-player').length")
            ok(pl0 == mem0["name"] and pl1 == "노을" and hide_cnt == 3,
               "보드 픽 슬롯 아래 선수명 표시 — 선택된 슬롯만 (%s, %s · %d칸)" % (pl0, pl1, hide_cnt))
            pgv.click('#swapBtn')
            pgv.wait_for_timeout(150)
            ro_sw = pgv.evaluate("() => BANPICK.roster.get()")
            ok(ro_sw["blue"][4] and ro_sw["blue"][4]["name"] == "목록에없는선수" and ro_sw["red"][0] and ro_sw["red"][0]["name"] == mem0["name"],
               "진영 스왑 → 로스터도 블루/레드 교체")
            pgv.click('#swapBtn')
            pgv.wait_for_timeout(150)
            surl = pgv.evaluate("() => BANPICK.shareUrl()")
            ctxVH = new_ctx(b, viewport={"width": 1280, "height": 800})
            ctxVH.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgvh, vherrs = open_page(ctxVH, surl)
            pgvh.wait_for_timeout(250)
            roh = pgvh.evaluate("() => BANPICK.roster.get()")
            ok(roh["blue"][0] == {"name": mem0["name"], "champs": ["아지르", "요네"]} and roh["blue"][1] == {"name": "노을", "champs": ["아리"]}
               and roh["red"][4] and roh["red"][4]["name"] == "목록에없는선수",
               "공유 링크(#b=)에 로스터(선수·모스트)까지 안전 직렬화·복원")
            ok(pgvh.evaluate("() => document.querySelector('.slot.pick[data-side=\"blue\"][data-idx=\"0\"] .pplayer').textContent") == mem0["name"] and len(vherrs) == 0,
               "복원 후 보드에 선수명 표시 · 콘솔 오류 0 %s" % vherrs[:2])
            pgvh.evaluate("() => BANPICK.roster.open()")
            pgvh.wait_for_timeout(200)
            box2 = pgvh.evaluate(ROSTER_BOX_JS)
            ok(box2["top"] >= 0 and box2["bottom"] <= 800 and box2["sh"] <= 802 and box2["sw"] <= box2["cw"],
               "1280×800 로스터 모달 한 화면 (%d~%d)" % (box2["top"], box2["bottom"]))
            pgvh.close()
            ctxVH.close()
            # V-1b 로스터 모달 드래그앤드롭·두 번 클릭 교환 — 블루 ↔ 레드·다른 자리 이동
            pgv.evaluate("() => BANPICK.roster.open()"); pgv.wait_for_timeout(200)
            rh = pgv.evaluate("() => ({ handles: document.querySelectorAll('#rosterModal .rdrag').length, drag: document.querySelectorAll('#rosterModal .rdrag[draggable=\"true\"]').length })")
            ok(rh["handles"] == 10 and rh["drag"] == 10, "로스터 모달 — 10개 자리 드래그 핸들(draggable) 표시")
            pgv.click('.rrow[data-side="blue"][data-idx="0"] .rdrag'); pgv.wait_for_timeout(120)
            sel_js = pgv.evaluate("() => { const s = document.querySelector('#rosterModal .rrow.roster-sel'); return s ? s.dataset.side + ':' + s.dataset.idx : ''; }")
            pgv.click('.rrow[data-side="red"][data-idx="4"] .rdrag'); pgv.wait_for_timeout(200)
            sw1 = pgv.evaluate("() => ({ r: BANPICK.roster.get(), toast: document.querySelector('#toast').textContent })")
            ok(sel_js == "blue:0" and sw1["r"]["blue"][0] == {"name": "목록에없는선수", "champs": []} and sw1["r"]["red"][4] == {"name": mem0["name"], "champs": ["아지르", "요네"]} and "교환" in sw1["toast"],
               "두 번 클릭 교환 — 블루 탑 ↔ 레드 서폿 선수·champs 가 그대로 자리 이동 (%s)" % sw1["toast"])
            pgv.evaluate("""() => { const h = document.querySelector('.rrow[data-side="blue"][data-idx="1"] .rdrag');
              const tgt = document.querySelector('.rrow[data-side="red"][data-idx="0"]');
              const dt = new DataTransfer();
              h.dispatchEvent(new DragEvent('dragstart', { bubbles:true, cancelable:true, dataTransfer: dt }));
              tgt.dispatchEvent(new DragEvent('dragover', { bubbles:true, cancelable:true, dataTransfer: dt }));
              tgt.dispatchEvent(new DragEvent('drop', { bubbles:true, cancelable:true, dataTransfer: dt }));
              h.dispatchEvent(new DragEvent('dragend', { bubbles:true, cancelable:true, dataTransfer: dt })); }""")
            pgv.wait_for_timeout(200)
            sw2 = pgv.evaluate("() => ({ r: BANPICK.roster.get(), inputs: [...document.querySelectorAll('#rosterModal .rname')].map(e => e.value), sel: document.querySelectorAll('#rosterModal .rrow.roster-sel').length })")
            ok(sw2["r"]["blue"][1] is None and sw2["r"]["red"][0] == {"name": "노을", "champs": ["아리"]} and sw2["inputs"][1] == "" and sw2["inputs"][5] == "노을" and sw2["sel"] == 0,
               "드래그앤드롭 — 블루 정글 '노을'을 레드 탑 빈 자리로 이동 · 입력칸·champs 즉시 반영 (%s)" % sw2["inputs"])
            pgv.click('#rosterClose'); pgv.wait_for_timeout(120)
            ok(len([e for e in verrs if e.startswith("pageerror")]) == 0, "로스터 모달 스크립트 오류 0 %s" % verrs[:2])
            pgv.close()
            ctxV.close()

            # V-2 로스터 fetch 실패 → 직접 입력 모드 (1280×800)
            ctxVF = new_ctx(b, viewport={"width": 1280, "height": 800})
            ctxVF.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            ctxVF.route("**/data/auctions.json*", lambda route: route.abort())
            pgvf, vferrs = open_page(ctxVF, url)
            pgvf.wait_for_function("() => BANPICK.roster.clan().error || BANPICK.roster.clan().loaded", timeout=5000)
            pgvf.eval_on_selector('[data-roster-open="red"]', "el => el.click()")
            pgvf.wait_for_timeout(200)
            pgvf.fill('.rrow[data-side="red"][data-idx="0"] .rname', "폴백선수")
            pgvf.wait_for_timeout(120)
            st_f = pgvf.evaluate("() => ({ err: BANPICK.roster.clan().error, status: document.querySelector('#rosterStatus').textContent, r: BANPICK.roster.get().red[0] })")
            ok(st_f["err"] and "직접 입력" in st_f["status"] and st_f["r"] == {"name": "폴백선수", "champs": []},
               "data/auctions.json fetch 실패 → 직접 입력 모드로 정상 동작 ('%s')" % st_f["status"])
            ok(len([e for e in vferrs if e.startswith("pageerror")]) == 0, "fetch 실패 pageerror 0")
            pgvf.close()
            ctxVF.close()

            # V-3 390px — 로스터 모달·실시간 해설 티커 가로 넘침 0
            commentary_reset()
            commentary_cfg(200, None, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, {"ok": True, "source": "template_only", "segments": []})))
            ctxV390 = new_ctx(b, viewport={"width": 390, "height": 844})
            ctxV390.add_init_script("localStorage.setItem('sqgg_bp_bgm','0');")
            pg390, e390 = open_page(ctxV390, url)
            pg390.wait_for_function("() => BANPICK.cast.loaded() && BANPICK.roster.clan().loaded", timeout=5000)
            pg390.evaluate("() => { window.BANPICK.cast.setEnabled(false); window.BANPICK.roster.open(); }")
            pg390.wait_for_timeout(200)
            r390 = pg390.evaluate(ROSTER_BOX_JS)
            ok(no_overflow(pg390) and r390["left"] >= 0 and r390["right"] <= r390["vw"] and pg390.evaluate("() => document.querySelectorAll('#rosterModal .rrow').length") == 10,
               "390 로스터 모달 — 5+5슬롯 · 가로 넘침 0 (모달 %d~%d)" % (r390["left"], r390["right"]))
            pg390.evaluate("() => window.BANPICK.roster.close()")
            pg390.evaluate("() => window.BANPICK.cast.setEnabled(true)")
            pg390.wait_for_timeout(200)
            pg390.evaluate("() => { window.BANPICK.cast.stop(); window.BANPICK.cutin.close(); }")
            av390 = state(pg390)["avail"][0]
            click_champ(pg390, av390)
            pg390.wait_for_timeout(150)
            pg390.evaluate("() => window.BANPICK.cutin.close()")
            cast_wait(pg390, "() => BANPICK.cast.turn().status === 'playing'", 2500)
            t390 = pg390.evaluate(TURN_JS)
            ok(not t390["hidden"] and no_overflow(pg390) and t390["left"] >= 0 and t390["right"] <= t390["vw"],
               "390 실시간 해설 1줄 티커 — 가로 넘침 0 (티커 %d~%d / %d)" % (t390["left"], t390["right"], t390["vw"]))
            pg390.close()
            ctxV390.close()

            # V-4 매 턴 해설 페이로드 — 로스터 매칭(밴=상대·픽=자기 팀) · isSignature·remainingMost·mostRole · 연속 화자 회피 · 티커
            commentary_reset()
            commentary_cfg(200, None, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, {"ok": True, "source": "template_only", "segments": []})))
            ctxVT = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxVT.add_init_script("localStorage.setItem('sqgg_bp_bgm','0');")
            pgt, tverrs = open_page(ctxVT, url)
            pgt.wait_for_function("() => BANPICK.cast.loaded() && BANPICK.roster.clan().loaded", timeout=5000)
            ok(pgt.evaluate("() => BANPICK.cast.enabled() && BANPICK.cast.turn().timeout === 3800"), "중계 기본 ON · 턴 해설 타임아웃 3800ms")
            pgt.evaluate("""() => { const r = BANPICK.roster;
              r.set('blue', 2, '태희', ['아지르', '요네', '제이스']);
              r.set('red', 0, '우거', ['제드', '아칼리']); }""")
            cast_finish(pgt)
            cast_wait(pgt, "() => !BANPICK.cast.playing()", 1500)
            tv1 = place_and_wait_turn(pgt, "Zed")
            tr = turn_reqs()
            ok(len(tr) == 1, "1턴 밴 확정 → POST mode:turn 요청 1회")
            p1 = tr[0] if tr else {}
            want_turn_keys = sorted(["mode", "action", "champion", "role", "team", "opponent", "playerName", "isSignature",
                                     "remainingMost", "mostRole", "recentChampions", "turnNumber", "speaker",
                                     "allyPicks", "enemyPicks", "allyBans", "enemyBans",
                                     "teamRoster", "opponentRoster", "turnId", "seq"])
            ok(sorted(p1.keys()) == want_turn_keys, "mode:turn 페이로드 키 21개 일치 — 조합 맥락 4배열 + 5인 로스터 2배열 + 큐잉(turnId·seq) 포함 (%s)" % sorted(p1.keys()))
            ok(isinstance(p1.get("turnId"), str) and p1.get("turnId") and isinstance(p1.get("seq"), int) and p1.get("seq") >= 1,
               "큐잉 메타 요청값 — turnId=%s · seq=%s" % (p1.get("turnId"), p1.get("seq")))
            ok(p1.get("allyPicks") == [] and p1.get("enemyPicks") == [] and p1.get("allyBans") == [] and p1.get("enemyBans") == [],
               "1턴(첫 밴) — 조합 맥락 4배열 모두 빈 배열(현재 밴 대상 제외)")
            ok(p1.get("teamRoster") == [{"slot": 2, "name": "태희", "pos": "MID", "champs": ["아지르", "요네", "제이스"], "isSlotOwner": False}]
               and p1.get("opponentRoster") == [{"slot": 0, "name": "우거", "pos": "TOP", "champs": ["제드", "아칼리"], "isSlotOwner": True}],
               "5인 전체 로스터(밴 1턴) — teamRoster=블루 5인(슬롯주인 없음) · opponentRoster=레드 5인(제드 보유 우거 isSlotOwner=True) %s / %s" % (p1.get("teamRoster"), p1.get("opponentRoster")))
            ok("function turnContextList" in html_v and "allyPicks: turnContextList(side, 'pick', tiBefore)" in html_v
               and "enemyBans: turnContextList(opp, 'ban', tiBefore)" in html_v and "turnPayload" in html_v,
               "정적 — turnPayload 가 tiBefore 기준 팀별 픽·밴 목록(turnContextList)을 실어 보낸다")
            ok(p1.get("mode") == "turn" and p1.get("action") == "ban" and p1.get("champion") == "제드" and p1.get("role") == "assassin"
               and p1.get("team") == "블루팀" and p1.get("opponent") == "레드팀" and p1.get("turnNumber") == 1 and p1.get("recentChampions") == [],
               "밴 1턴 — 상대(레드) 로스터에서 제드 매칭 · action/champion/role/team/opponent/turnNumber")
            ok(p1.get("playerName") == "우거" and p1.get("isSignature") is True and p1.get("remainingMost") == 1 and p1.get("mostRole") == "암살자"
               and p1.get("speaker") in ("hee", "gyeoul", "ari"),
               "밴 시그니처 — playerName=우거 · isSignature=True · remainingMost=1 · mostRole=암살자 · speaker=%s" % p1.get("speaker"))
            ok(tv1["status"] == "playing" and tv1["cur"] and tv1["cur"]["cue"] == "turn" and tv1["cur"]["proxy"] is True
               and tv1["cur"]["speaker"] == p1.get("speaker") and tv1["cur"]["text"] == "실시간 해설 — 제드 · 우거",
               "응답 1세그먼트를 data:audio 로 즉시 재생 (%s)" % (tv1["cur"] or {}).get("cue"))
            ok(not tv1["hidden"] and "live" in tv1["cls"].split() and tv1["state"] == "LIVE" and tv1["txt"] == "실시간 해설 — 제드 · 우거"
               and tv1["spk"] == {"hee": "해설 · 희", "gyeoul": "해설 · 겨울", "ari": "캐스터 · 아리"}.get(p1.get("speaker")),
               "LIVE COMMENTARY 1줄 티커 — 화자 배지 + 실제 멘트 (%s)" % tv1["spk"])
            ok(tv1["top"] >= 0 and tv1["bottom"] <= tv1["vh"] and tv1["left"] >= 0 and tv1["right"] <= tv1["vw"],
               "티커 화면 안 (%d~%d)" % (tv1["top"], tv1["bottom"]))
            shot(pgt, "v_turn_live_1600x900.png")
            cast_finish(pgt)
            te = pgt.evaluate(TURN_JS)
            ok("live" not in te["cls"].split() and te["state"] == "END" and te["txt"] == "실시간 해설 — 제드 · 우거",
               "재생 종료 → 티커 END 표시 · 멘트 유지")
            cast_wait(pgt, "() => !BANPICK.cast.playing()", 1500)
            # 2턴 레드 밴 — 블루 '태희' 시그니처 아지르 → playerName 태희 · remainingMost 2 · mostRole 메이지 · 화자 교대
            tv2 = place_and_wait_turn(pgt, "Azir")
            p2 = turn_reqs()[-1]
            ok(p2.get("action") == "ban" and p2.get("champion") == "아지르" and p2.get("team") == "레드팀" and p2.get("opponent") == "블루팀"
               and p2.get("playerName") == "태희" and p2.get("isSignature") is True and p2.get("remainingMost") == 2 and p2.get("mostRole") == "메이지"
               and p2.get("recentChampions") == ["제드"] and p2.get("turnNumber") == 2,
               "밴 2턴 — 블루 태희 시그니처 아지르 매칭 · remainingMost=2 · mostRole=메이지 · recentChampions=[제드]")
            ok(p2.get("speaker") != p1.get("speaker") and tv2["cur"]["speaker"] == p2.get("speaker"), "연속 동일 화자 회피 (%s → %s)" % (p1.get("speaker"), p2.get("speaker")))
            ok(p2.get("allyBans") == [] and p2.get("enemyBans") == ["제드"] and p2.get("allyPicks") == [] and p2.get("enemyPicks") == [],
               "밴 2턴(레드) — allyBans=레드 밴(현재 아지르 제외)=[] · enemyBans=블루 밴=[제드] (시점 = 밴 적용 직전)")
            cast_finish(pgt)
            cast_wait(pgt, "() => !BANPICK.cast.playing()", 1500)
            # 3턴 블루 밴 — 로스터에 없는 아리 → playerName 없이도 챔피언 이름 해설
            tv3 = place_and_wait_turn(pgt, "Ahri")
            p3 = turn_reqs()[-1]
            ok(p3.get("action") == "ban" and p3.get("champion") == "아리" and p3.get("playerName") == "" and p3.get("isSignature") is False
               and p3.get("remainingMost") is None and p3.get("mostRole") == "" and p3.get("role") == "mage",
               "로스터 매칭 없음 — playerName 없이 action·champion·role·team·opponent·recentChampions·turnNumber·speaker 전송")
            ok(tv3["cur"]["text"] == "실시간 해설 — 아리" and tv3["txt"] == "실시간 해설 — 아리", "매칭 없어도 실제 챔피언 이름 호명 해설 (%s)" % tv3["txt"])
            ok(p3.get("speaker") != p2.get("speaker"), "3턴 화자도 직전과 다름 (%s → %s)" % (p2.get("speaker"), p3.get("speaker")))
            ok(p3.get("allyBans") == ["제드"] and p3.get("enemyBans") == ["아지르"] and p3.get("allyPicks") == [] and p3.get("enemyPicks") == [],
               "밴 3턴(블루) — allyBans=[제드] · enemyBans=[아지르] (현재 아리 제외 · 진영별 분리)")
            cast_finish(pgt)
            cast_wait(pgt, "() => !BANPICK.cast.playing()", 1500)
            seq_champs = ["제드", "아지르", "아리"]
            for _i in range(3):   # 4·5·6턴 밴
                av = pgt.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')].map(e => e.dataset.champ).filter(x => x !== 'Yone')[0]")
                place_and_wait_turn(pgt, av)
                seq_champs.append(turn_reqs()[-1]["champion"])
                cast_finish(pgt)
                cast_wait(pgt, "() => !BANPICK.cast.playing()", 1500)
            # 7턴 블루 1픽 — 요네(태희 모스트 2순위) → isSignature=False · remainingMost=1
            tv7 = place_and_wait_turn(pgt, "Yone")
            p7 = turn_reqs()[-1]
            yone_role = pgt.evaluate("() => BANPICK.cast.roleOf('Yone')")
            role_ko = {"tank": "탱커", "fighter": "브루저", "assassin": "암살자", "mage": "메이지", "marksman": "원딜", "support": "서포터"}[yone_role]
            ok(p7.get("action") == "pick" and p7.get("champion") == "요네" and p7.get("team") == "블루팀" and p7.get("opponent") == "레드팀"
               and p7.get("playerName") == "태희" and p7.get("isSignature") is False and p7.get("remainingMost") == 1 and p7.get("mostRole") == role_ko
               and p7.get("turnNumber") == 7,
               "픽 7턴 — 자기 팀(블루) 로스터에서 요네 매칭 · playerName=태희 · isSignature=False · remainingMost=1 · mostRole=%s" % role_ko)
            ok(p7.get("teamRoster") == [{"slot": 2, "name": "태희", "pos": "MID", "champs": ["아지르", "요네", "제이스"], "isSlotOwner": True}]
               and p7.get("opponentRoster") == [{"slot": 0, "name": "우거", "pos": "TOP", "champs": ["제드", "아칼리"], "isSlotOwner": False}],
               "5인 전체 로스터(픽 7턴) — 1픽 슬롯(탑) 주인은 비어 있지만 요네 보유 태희(미드)가 isSlotOwner=True · 상대 레드 우거는 False %s / %s" % (p7.get("teamRoster"), p7.get("opponentRoster")))
            ok(p7.get("recentChampions") == seq_champs[-5:], "recentChampions = 직전 5개 챔피언 시간순 (%s)" % p7.get("recentChampions"))
            ok(p7.get("allyPicks") == [] and p7.get("enemyPicks") == [], "픽 7턴(블루 1픽) — allyPicks=[] · enemyPicks=[] (현재 요네 제외 · 상대 픽 아직 0)")
            ok(p7.get("allyBans") == [seq_champs[0], seq_champs[2], seq_champs[4]] and p7.get("enemyBans") == [seq_champs[1], seq_champs[3], seq_champs[5]],
               "픽 7턴 — allyBans=블루 밴 3장 %s · enemyBans=레드 밴 3장 %s" % (p7.get("allyBans"), p7.get("enemyBans")))
            cast_finish(pgt)
            cast_wait(pgt, "() => !BANPICK.cast.playing()", 1500)
            # 8턴 레드 1픽 — 로스터 무관 챔프 (시비르)
            av8 = pgt.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')].map(e => e.dataset.champ).find(x => x === 'Sivir')")
            tv8 = place_and_wait_turn(pgt, "Sivir")
            p8 = turn_reqs()[-1]
            ok(p8.get("allyPicks") == [] and p8.get("enemyPicks") == ["요네"] and p8.get("allyBans") == [seq_champs[1], seq_champs[3], seq_champs[5]]
               and p8.get("enemyBans") == [seq_champs[0], seq_champs[2], seq_champs[4]],
               "픽 8턴(레드 1픽) — enemyPicks=[요네] · allyPicks=[] (현재 시비르 제외) · 양 팀 밴 3장씩 · 모두 최대 5개")
            ok(all(isinstance(x.get(k), list) and len(x.get(k)) <= 5 for x in turn_reqs() for k in ("allyPicks", "enemyPicks", "allyBans", "enemyBans"))
               and all(isinstance(y, str) and y for x in turn_reqs() for k in ("allyPicks", "enemyPicks", "allyBans", "enemyBans") for y in x.get(k, [])),
               "8턴 전부 — 조합 맥락 4배열은 항상 리스트 · 최대 5개 · 원소는 챔피언 한글명 문자열")
            ok(p8.get("action") == "pick" and p8.get("champion") == "시비르" and p8.get("playerName") == "우거" and p8.get("isSignature") is False
               and p8.get("remainingMost") == 1 and p8.get("mostRole") == "원딜" and p8.get("turnNumber") == 8 and tv8["txt"] == "실시간 해설 — 시비르 · 우거",
               "픽 8턴 — 모스트 밖 챔피언이어도 픽 슬롯의 로스터 선수(playerName=우거)를 보낸다 · 티커 표시 (%s)" % tv8["txt"])
            spks = [x.get("speaker") for x in turn_reqs()]
            ok(len(spks) == 8 and all(spks[i] != spks[i - 1] for i in range(1, len(spks))) and len(set(spks)) >= 2,
               "8턴 내내 연속 동일 화자 0 (%s)" % spks)
            ok(len([e for e in tverrs if e.startswith("pageerror")]) == 0, "턴 해설 성공 경로 스크립트 오류 0 %s" % tverrs[:2])
            pgt.close()
            ctxVT.close()

            # V-5 20턴 완료 — 턴 해설 19회 + close 3단 마무리 1회로 자연스럽게 연결
            CLOSE_BODY = {"ok": True, "source": "template+fish", "segments": [
                {"speaker": "ari", "text": "자, 양 팀 밴픽 완료! 해설석, 이 구도 어떻게 보십니까?", "audio_b64": voice_b64("close_ask_hee.mp3"), "mime": "audio/mpeg"},
                {"speaker": "hee", "text": "블루팀은 한타 조합, 레드팀은 포킹 조합입니다. 첫 교전이 승부처입니다.", "audio_b64": voice_b64("close_comp_poke.mp3"), "mime": "audio/mpeg"},
                {"speaker": "ari", "text": "1세트 지금 시작하겠습니다!", "audio_b64": voice_b64("close_start_s1.mp3"), "mime": "audio/mpeg"}]}
            commentary_reset()
            commentary_cfg(200, None, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, CLOSE_BODY)))
            ctxV20 = new_ctx(b, viewport={"width": 1280, "height": 800})
            ctxV20.add_init_script("localStorage.setItem('sqgg_bp_bgm','0');")
            pg20, e20 = open_page(ctxV20, url)
            pg20.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            cast_finish(pg20)
            cast_wait(pg20, "() => !BANPICK.cast.playing()", 1500)
            for _i in range(19):
                av = pg20.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')][0].dataset.champ")
                place_and_wait_turn(pg20, av)
                cast_finish(pg20)
                cast_wait(pg20, "() => !BANPICK.cast.playing()", 1500)
            av20 = pg20.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')][0].dataset.champ")
            click_champ(pg20, av20)
            pg20.wait_for_timeout(150)
            pg20.evaluate("() => window.BANPICK.cutin.close()")
            # 레드 5픽(20턴)도 먼저 '5픽 챔피언 평가'(mode:turn)를 요청하고 재생한다
            ok(cast_wait(pg20, "() => BANPICK.cast.turn().status === 'playing' && BANPICK.cast.currentId() === 'turn_live_20'", 2500),
               "레드 5픽(20턴) — 로컬 멘트로 건너뛰지 않고 5픽 챔피언 평가를 먼저 요청·재생 (current=%s)" % pg20.evaluate("() => BANPICK.cast.currentId()"))
            t20a = pg20.evaluate(TURN_JS)
            ok(len(turn_reqs()) == 20 and len(close_reqs()) == 1 and close_reqs()[0].get("mode") == "close" and t20a["cur"]["cue"] == "turn"
               and not t20a["hidden"] and "live" in t20a["cls"].split(),
               "20턴 완료 — 턴 해설 20회 + close 3단 마무리 1회 큐잉 · 5픽 평가 티커 LIVE (%d turn / %d close)" % (len(turn_reqs()), len(close_reqs())))
            # 5픽 평가가 끝나면 같은 큐 뒤에 이어 붙은 close 3단 마무리가 재생된다(끊김 없음)
            cast_finish(pg20)
            cast_wait(pg20, "() => BANPICK.cast.commentary().status === 'playing' && document.querySelectorAll('#resLiveLines .rl-line').length === 3", 2500)
            sub20 = pg20.evaluate(SUBTITLE_JS)
            t20 = pg20.evaluate(TURN_JS)
            ok(pg20.evaluate("() => BANPICK.cast.currentId()") == "live_1" and not sub20["hidden"] and sub20["state"] == "LIVE" and len(sub20["lines"]) == 3 and t20["hidden"],
               "5픽 평가 뒤 이어서 close live_1 — LIVE COMMENTARY 3줄 자막 · 턴 티커 정리")
            ok(no_overflow(pg20) and pg20.evaluate("() => document.documentElement.scrollHeight <= 802"), "1280×800 완료 화면 한 화면 · 가로 넘침 0")
            ok(len([e for e in e20 if e.startswith("pageerror")]) == 0, "20턴 완료 경로 스크립트 오류 0 %s" % e20[:2])
            pg20.close()
            ctxV20.close()

            # V-6 4.5초 타임아웃(시험 300ms) → 로컬 127개 폴백 · 늦은 응답 무시 · template_only 폴백 · 중계 OFF 요청 0
            commentary_reset()
            commentary_cfg(200, None, delay=0.9, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, {"ok": True, "source": "template_only", "segments": []})))
            ctxVX = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxVX.add_init_script("window.BANPICK_TURN_TIMEOUT = 300; localStorage.setItem('sqgg_bp_bgm','0');")
            pgx, xerrs = open_page(ctxVX, url)
            pgx.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            cast_finish(pgx)
            cast_wait(pgx, "() => !BANPICK.cast.playing()", 1500)
            pgx.evaluate("() => window.BANPICK.cutin.close()")
            t0 = time.time()
            click_champ(pgx, "Zed")
            pgx.evaluate("() => window.BANPICK.cutin.close()")
            got_fb = cast_wait(pgx, "() => BANPICK.cast.turn().status === 'fallback' && !!BANPICK.cast.current()", 1500)
            el = time.time() - t0
            fx = pgx.evaluate(TURN_JS)
            ok(got_fb and el < 0.85 and fx["timeout"] == 300 and fx["cur"]["cue"] in ("role_ban", "ban1")
               and str(fx["cur"]["id"]).startswith("ban_") and fx["hidden"] is True,
               "턴 해설 타임아웃(시험 300ms) → %.2f초 만에 기존 로컬 해설(%s)로 조용히 폴백 · 티커 숨김" % (el, fx["cur"]["id"]))
            ok("window.BANPICK_TURN_TIMEOUT" in html_v and "function turnTimeoutMs" in html_v, "시험용 타임아웃 슬롯 window.BANPICK_TURN_TIMEOUT — 실배포 기본 3800ms")
            late_reqs = len(turn_reqs())
            pgx.wait_for_timeout(1100)
            late = pgx.evaluate(TURN_JS)
            ok(late["status"] == "fallback" and late["cur"] and late["cur"]["cue"] in ("role_ban", "ban1")
               and str(late["cur"]["id"]).startswith("ban_") and late["hidden"] and len(turn_reqs()) == late_reqs,
               "늦게 온 턴 응답은 무시 — 로컬 해설 유지 (%s)" % (late["cur"] or {}).get("id"))
            cast_finish(pgx)
            cast_wait(pgx, "() => !BANPICK.cast.playing()", 1500)
            commentary_cfg(200, {"ok": True, "source": "template_only", "segments": [{"speaker": "hee", "text": "빈 응답", "audio_b64": "", "mime": "audio/mpeg"}]})
            n0 = len(turn_reqs())
            avx = pgx.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')][0].dataset.champ")
            click_champ(pgx, avx)
            pgx.wait_for_timeout(80)
            pgx.evaluate("() => window.BANPICK.cutin.close()")
            ok(cast_wait(pgx, "() => BANPICK.cast.turn().status === 'fallback' && !!BANPICK.cast.current()", 1200) and len(turn_reqs()) == n0 + 1,
               "template_only → 즉시 기존 127개 로컬 해설 팩으로 조용히 폴백")
            tb = pgx.evaluate(TURN_JS)
            ok(tb["hidden"] and str(tb["cur"]["id"]).startswith("ban_"), "폴백 시 티커 숨김 · 로컬 밴 해설 재생 (%s)" % tb["cur"]["id"])
            ok(len([e for e in xerrs if e.startswith("pageerror")]) == 0, "턴 해설 폴백 경로 스크립트 오류 0 %s" % xerrs[:2])
            pgx.click('#castBtn')
            pgx.wait_for_timeout(150)
            commentary_reset()
            avx2 = pgx.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')][0].dataset.champ")
            click_champ(pgx, avx2)
            pgx.wait_for_timeout(200)
            pgx.evaluate("() => window.BANPICK.cutin.close()")
            ok(len(QuietHandler.commentary_reqs) == 0, "중계 OFF → 턴 해설 요청 0건")
            pgx.close()
            ctxVX.close()

            # V-6b 로컬 폴백 호명 — 픽 슬롯 주인이 아니라 5인 중 해당 챔피언 champs 보유자(바람: 리신)를 우선 호명
            commentary_reset()   # 기본 목 = template_only → 로컬 폴백
            ctxVN = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxVN.add_init_script("localStorage.setItem('sqgg_bp_bgm','0');")
            pgvn, vnerrs = open_page(ctxVN, url)
            pgvn.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgvn.evaluate("""() => { const r = BANPICK.roster;
              r.set('blue', 0, '슬롯주인', ['제이스']);
              r.set('blue', 4, '바람', ['리신', '징크스']); }""")
            pgvn.evaluate("() => window.BANPICK.cast.stop()")
            for _i in range(6):   # 1~6턴 밴 완료
                avn = pgvn.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')].map(e => e.dataset.champ).filter(x => x !== 'LeeSin')[0]")
                click_champ(pgvn, avn)
                pgvn.wait_for_timeout(40)
                pgvn.evaluate("() => window.BANPICK.cutin.close()")
                pgvn.evaluate("() => window.BANPICK.cast.stop()")
                pgvn.wait_for_timeout(30)
            pgvn.evaluate("() => window.BANPICK.cast.stop()")
            pgvn.wait_for_timeout(100)
            # 7턴 = 블루 1픽(탑 슬롯 = 슬롯주인) — 리신 champs 보유자는 서폿 슬롯의 '바람'
            click_champ(pgvn, "LeeSin")
            pgvn.wait_for_timeout(120)
            pgvn.evaluate("() => window.BANPICK.cutin.close()")
            ok(cast_wait(pgvn, "() => BANPICK.cast.turn().status === 'fallback' && !!BANPICK.cast.current()", 1500),
               "V-6b 7턴(블루 1픽) 리신 픽 → 템플릿 응답 없음 → 로컬 폴백 재생")
            lp = pgvn.evaluate("() => { const c = BANPICK.cast.current(); return { id: c.id, cue: c.cue, text: c.text || '' }; }")
            ok(str(lp["id"]).startswith("sig_") and "바람" in lp["text"] and "리신" in lp["text"],
               "로컬 폴백 호명 — 픽 슬롯 주인(슬롯주인)이 아니라 리신 champs 보유자 '바람' 시그니처를 우선 호명 (%s · %s)" % (lp["id"], lp["text"]))
            ok(len([e for e in vnerrs if e.startswith("pageerror")]) == 0, "V-6b 로컬 폴백 호명 경로 스크립트 오류 0 %s" % vnerrs[:2])
            pgvn.close()
            ctxVN.close()

            # V-7 1600×900·1280×800 한 화면 유지 (티커·로스터 표시 상태)
            commentary_reset()
            commentary_cfg(200, None, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, {"ok": True, "source": "template_only", "segments": []})))
            for vw_, vh_ in ((1600, 900), (1280, 800)):
                ctxVL = new_ctx(b, viewport={"width": vw_, "height": vh_})
                ctxVL.add_init_script("localStorage.setItem('sqgg_bp_bgm','0');")
                pgL, eL = open_page(ctxVL, url)
                pgL.wait_for_function("() => BANPICK.cast.loaded() && BANPICK.roster.clan().loaded", timeout=5000)
                pgL.evaluate("() => BANPICK.roster.set('blue', 0, '태희', ['아지르']); BANPICK.roster.set('red', 0, '우거', ['제드']);")
                cast_finish(pgL)
                cast_wait(pgL, "() => !BANPICK.cast.playing()", 1500)
                avl = pgL.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')][0].dataset.champ")
                place_and_wait_turn(pgL, "Zed")
                tl = pgL.evaluate(TURN_JS)
                sh = pgL.evaluate("() => document.documentElement.scrollHeight")
                ok(not tl["hidden"] and sh <= vh_ + 2 and no_overflow(pgL) and tl["bottom"] <= vh_ and tl["top"] >= 0,
                   "%d×%d 티커·선수명 표시 상태 한 화면 (높이 %d · 티커 %d~%d)" % (vw_, vh_, sh, tl["top"], tl["bottom"]))
                pgL.evaluate("() => BANPICK.roster.open()")
                pgL.wait_for_timeout(150)
                bl = pgL.evaluate(ROSTER_BOX_JS)
                ok(bl["top"] >= 0 and bl["bottom"] <= vh_ and bl["sh"] <= vh_ + 2 and bl["sw"] <= bl["cw"],
                   "%d×%d 로스터 모달 한 화면 (%d~%d)" % (vw_, vh_, bl["top"], bl["bottom"]))
                ok(len([e for e in eL if e.startswith("pageerror")]) == 0, "%d×%d 스크립트 오류 0 %s" % (vw_, vh_, eL[:2]))
                pgL.close()
                ctxVL.close()

            # ── W 최종 배치(스왑) 단계 — 라인 슬롯 · 드래그·탭 교환 · 배치 완료 ─────────────────
            print("[W] 라인 슬롯 · 스왑 단계 · 드래그/탭 교환 · 최종 확정")
            html_w = open(os.path.join(ROOT, "banpick.html"), encoding="utf-8").read()
            ok("ROSTER_EN" in html_w and 'id="swapBar"' in html_w and 'id="swapDoneBlue"' in html_w and 'id="swapDoneRed"' in html_w
               and 'id="swapDoneAll"' in html_w and "dragstart" in html_w and "dragover" in html_w and "onSwapSlotClick" in html_w and "resLanesHTML" in html_w,
               "정적 — 라인 배지·스왑 바·배치 완료 버튼·HTML5 드래그 이벤트·탭 교환 핸들러·라인별 리포트")
            ctxW = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxW.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pgw, werrs = open_page(ctxW, url)
            pgw.wait_for_timeout(300)
            roles_w = ["탑", "정글", "미드", "원딜", "서폿"]
            ens_w = ["TOP", "JGL", "MID", "ADC", "SUP"]
            base_w = pgw.evaluate("""() => ({
              blue: [...document.querySelectorAll('#bluePanel .slot.pick')].map(s => ({idx: s.dataset.idx, role: s.dataset.role, hasPnum: !!s.querySelector('.pnum'), pl: s.querySelector('.pplayer').textContent, meta: s.querySelector('.pmeta').textContent, ph: s.querySelector('.pplayer').classList.contains('ph')})),
              red: [...document.querySelectorAll('#redPanel .slot.pick')].map(s => ({idx: s.dataset.idx, role: s.dataset.role, hasPnum: !!s.querySelector('.pnum'), pl: s.querySelector('.pplayer').textContent, meta: s.querySelector('.pmeta').textContent, ph: s.querySelector('.pplayer').classList.contains('ph')})),
            })""")
            ok([s["role"] for s in base_w["blue"]] == roles_w and [s["role"] for s in base_w["red"]] == roles_w
               and all(not s["hasPnum"] for s in base_w["blue"] + base_w["red"]),
               "10인 슬롯이 탑·정글·미드·원딜·서폿 고정 순서 · 왼쪽 포지션 배지(.pnum) 제거(블루·레드 10칸)")
            ok("pnum" not in html_w and "posBadge" not in html_w,
               "포지션 배지 마크업·전용 CSS 완전 삭제 — 블루·레드 대칭")
            ok(all(s["pl"] == "" for s in base_w["blue"] + base_w["red"])
               and all(not any(w in s["meta"] for w in roles_w) for s in base_w["blue"] + base_w["red"]),
               "회귀 — 닉네임 미입력 시 카드 메인 텍스트에 탑·정글·미드·원딜·서폿 중복 0건 (빈 값 · %s)" % [s["meta"] for s in base_w["blue"]])
            pgw.evaluate("() => BANPICK.roster.open()")
            pgw.wait_for_timeout(120)
            rpos_w = pgw.evaluate("() => [...document.querySelectorAll('#rosterModal .rteam.blue .rpos')].map(e => e.textContent)")
            ok(rpos_w == roles_w, "로스터 설정 모달 입력칸도 탑·정글·미드·원딜·서폿 라벨 순서")
            pgw.evaluate("() => BANPICK.roster.close()")
            pgw.wait_for_timeout(100)
            pgw.evaluate("""() => { const r = BANPICK.roster;
              r.set('blue', 0, '태희', ['아지르']); r.set('blue', 1, '노을', ['아리']); r.set('blue', 2, '바람', ['리신']); r.set('blue', 3, '파도', ['징크스']); r.set('blue', 4, '별', ['룰루']);
              r.set('red', 0, '우거', ['제드']); r.set('red', 1, '강철', ['비에고']); r.set('red', 2, '숲', ['신드라']); r.set('red', 3, '불꽃', ['케이틀린']); r.set('red', 4, '달', ['나미']);
            }""")
            pgw.wait_for_timeout(120)
            rw = pgw.evaluate("""() => ({
              blue: [...document.querySelectorAll('#bluePanel .slot.pick')].map(s => s.querySelector('.pplayer').textContent),
              red: [...document.querySelectorAll('#redPanel .slot.pick')].map(s => s.querySelector('.pplayer').textContent),
              hp: document.querySelectorAll('.slot.pick.has-player').length,
              fs: parseFloat(getComputedStyle(document.querySelector('#bluePanel .slot.pick .pplayer')).fontSize),
              ph: document.querySelectorAll('.slot.pick .pplayer.ph').length,
            })""")
            ok(rw["blue"] == ["태희", "노을", "바람", "파도", "별"] and rw["red"] == ["우거", "강철", "숲", "불꽃", "달"] and rw["hp"] == 10 and rw["ph"] == 0,
               "10인 카드에 선수 닉네임이 탑·정글·미드·원딜·서폿 순으로 표시 (%s / %s)" % (rw["blue"], rw["red"]))
            ok(all(not any(w in x for w in roles_w) for x in rw["blue"] + rw["red"]),
               "회귀 — 닉네임 입력 시 해당 포지션 카드 메인 텍스트에 닉네임만 표시 (포지션 텍스트 중복 0건)")
            ok(rw["fs"] >= 12.5, "슬롯 선수 닉네임이 큼직하게 표시 (%.1fpx)" % rw["fs"])
            shot(pgw, "w_01_roles_board_1600x900.png")
            # 픽 진행 중 턴 인디케이터 — 몇 번째 픽인지 + 어느 라인 자리인지
            play_set(pgw, 6)
            pgw.wait_for_timeout(120)
            mid_w = pgw.evaluate("() => ({now: document.querySelector('#turnNow').textContent.trim(), active: [...document.querySelectorAll('.slot.pick.active')].map(s => s.dataset.side + ':' + s.dataset.idx), cap: document.querySelector('#turnCap').textContent})")
            ok(mid_w["now"] == "블루팀 1픽 차례" and "자리" not in mid_w["now"] and mid_w["active"] == ["blue:0"] and mid_w["cap"] == "BLUE TEAM · PICK 01",
               "픽 진행 중 턴 표시 — '· OO 자리' 접미사 제거('블루팀 1픽 차례') + 해당 라인 슬롯 하이라이트 (%s / %s)" % (mid_w["now"], mid_w["active"]))
            play_set(pgw, 14)
            pgw.wait_for_timeout(250)
            sw = pgw.evaluate("""() => ({
              phase: BANPICK.placement.phase(), phLabel: document.querySelector('#phaseLabel').textContent,
              now: document.querySelector('#turnNow').textContent.trim(), swapHidden: document.querySelector('#swapBar').hidden,
              topPreview: !!document.querySelector('#selBar'), banner: BANPICK.placement.banner(), guideSteps: document.querySelectorAll('#swapBar .sw-steps li').length, guideTitle: (document.querySelector('#swapBar .sw-title') || {}).textContent || '',
              blueBtn: document.querySelector('#swapDoneBlue').textContent, redBtn: document.querySelector('#swapDoneRed').textContent,
              allBtn: document.querySelector('#swapDoneAll').textContent,
              resHidden: document.querySelector('#resultCard').hidden,
              drag: [...document.querySelectorAll('#bluePanel .slot.pick')].map(s => s.getAttribute('draggable')),
              blue: [...document.querySelectorAll('#bluePanel .slot.pick')].map(s => [s.querySelector('.pplayer').textContent, s.querySelector('.pname').textContent]),
              red: [...document.querySelectorAll('#redPanel .slot.pick')].map(s => [s.querySelector('.pplayer').textContent, s.querySelector('.pname').textContent]),
              laneB: BANPICK.placement.lane('blue'), laneR: BANPICK.placement.lane('red'),
              sh: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
            })""")
            ok(sw["phase"] == "swap" and sw["phLabel"] == "최종 배치" and sw["now"] == "챔피언을 선수 위치로 배치하세요" and not sw["swapHidden"] and not sw["topPreview"] and sw["resHidden"],
               "20턴 완료 후 스왑 단계 진입 — '최종 배치' · 스왑 안내 카드 표시 · 상단 프리뷰 없음 · 최종 리포트는 확정 전 숨김")
            ok(sw["guideTitle"] == "최종 포지션 배치 · 챔피언 스왑" and sw["guideSteps"] == 2,
               "스왑 단계 안내 카드 — 제목·2단계 안내 문구 표시 (%s / %d단계)" % (sw["guideTitle"], sw["guideSteps"]))
            ok(sw["banner"] == "밴픽 종료 · 챔피언을 선수 위치로 드래그해 배치한 뒤 완료를 눌러 주세요" and sw["blueBtn"] == "블루 배치 완료" and sw["redBtn"] == "레드 배치 완료" and sw["allBtn"] == "전체 배치 완료",
               "스왑 안내 배너 · 블루/레드 배치 완료 · 전체 배치 완료 버튼 문구")
            ok(sw["drag"] == ["true"] * 5 and sw["laneB"] == [0, 1, 2, 3, 4] and sw["laneR"] == [0, 1, 2, 3, 4],
               "스왑 단계에서 10개 픽 슬롯이 드래그 가능 (배치 초기값 = 픽 순서 그대로)")
            ok(sw["sh"] <= 902 and sw["sw"] <= sw["cw"], "1600×900 스왑 단계 한 화면 · 가로 넘침 0 (높이 %d)" % sw["sh"])
            shot(pgw, "w_02_swap_phase_1600x900.png")
            def wbox(side, idx):
                return pgw.locator('.slot.pick[data-side="%s"][data-idx="%d"]' % (side, idx)).bounding_box()
            # W-1 실제 드래그앤드롭 — 블루 탑(0) → 블루 정글(1)
            bb = wbox("blue", 0); bd = wbox("blue", 1)
            pgw.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
            pgw.mouse.down()
            pgw.mouse.move(bb["x"] + bb["width"] / 2 + 12, bb["y"] + bb["height"] / 2 + 6, steps=4)
            pgw.mouse.move(bd["x"] + bd["width"] / 2, bd["y"] + bd["height"] / 2, steps=12)
            pgw.wait_for_timeout(150)
            drag_mid = pgw.evaluate("""() => ({ dragging: document.querySelectorAll('.slot.pick.dragging').length,
              dropok: [...document.querySelectorAll('.slot.pick.dropok')].map(s => s.dataset.side + ':' + s.dataset.idx),
              opacity: (() => { const el = document.querySelector('.slot.pick.dragging'); return el ? parseFloat(getComputedStyle(el).opacity) : null; })(),
              border: (() => { const el = document.querySelector('.slot.pick.dropok'); return el ? getComputedStyle(el).borderTopStyle : ''; })() })""")
            ok(drag_mid["dragging"] == 1 and drag_mid["dropok"] == ["blue:1"] and drag_mid["opacity"] is not None and drag_mid["opacity"] < 0.6 and drag_mid["border"] == "dashed",
               "드래그 중 — 들어올린 카드 투명도 %.2f · 놓을 수 있는 슬롯 골드 점선 강조 (%s)" % (drag_mid["opacity"] if drag_mid["opacity"] is not None else -1, drag_mid["dropok"]))
            pgw.mouse.up()
            pgw.wait_for_timeout(120)
            d1 = pgw.evaluate("""() => ({
              laneB: BANPICK.placement.lane('blue'),
              blue: [...document.querySelectorAll('#bluePanel .slot.pick')].map(s => [s.querySelector('.pplayer').textContent, s.querySelector('.pname').textContent]),
              flash: document.querySelectorAll('.slot.pick.swap-flash').length,
              toast: document.querySelector('#toast').textContent,
            })""")
            bc = [x[1] for x in sw["blue"]]; rc = [x[1] for x in sw["red"]]
            ok(d1["laneB"] == [1, 0, 2, 3, 4] and d1["blue"][0] == ["태희", bc[1]] and d1["blue"][1] == ["노을", bc[0]],
               "실제 드래그앤드롭으로 같은 팀 두 챔피언 교환 — 선수 닉네임은 고정, 챔피언만 이동 (%s / %s)" % (d1["blue"][0], d1["blue"][1]))
            ok(d1["flash"] == 2, "교환된 두 슬롯에 짧은 골드 플래시 피드백 (%d칸)" % d1["flash"])
            pgw.wait_for_timeout(500)
            # W-2 타 팀 슬롯으로 드래그 → 드롭 강조 없음 · 교환 차단
            bb = wbox("blue", 2); bd = wbox("red", 2)
            pgw.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
            pgw.mouse.down()
            pgw.mouse.move(bb["x"] + bb["width"] / 2 + 12, bb["y"] + bb["height"] / 2 + 6, steps=4)
            pgw.mouse.move(bd["x"] + bd["width"] / 2, bd["y"] + bd["height"] / 2, steps=12)
            pgw.wait_for_timeout(150)
            xmid = pgw.evaluate("() => ({ dropok: [...document.querySelectorAll('.slot.pick.dropok')].map(s => s.dataset.side + ':' + s.dataset.idx), dragging: document.querySelectorAll('.slot.pick.dragging').length })")
            pgw.mouse.up()
            pgw.wait_for_timeout(300)
            xafter = pgw.evaluate("() => ({ lb: BANPICK.placement.lane('blue'), lr: BANPICK.placement.lane('red'), rb: [...document.querySelectorAll('#redPanel .slot.pick')].map(s => s.querySelector('.pname').textContent) })")
            ok(xmid["dropok"] == [] and xafter["lb"] == [1, 0, 2, 3, 4] and xafter["lr"] == [0, 1, 2, 3, 4] and xafter["rb"] == rc,
               "타 팀(레드) 슬롯 위로 드래그해도 드롭 강조 없음 · 놓아도 교환되지 않는다 (상대 팀 이동 차단)")
            # W-3 탭-탭 교환 — 블루 미드(2) 탭 → 블루 서폿(4) 탭
            pgw.click('.slot.pick[data-side="blue"][data-idx="2"]')
            pgw.wait_for_timeout(150)
            t1 = pgw.evaluate("() => ({ pending: BANPICK.placement.pending(), sel: [...document.querySelectorAll('.slot.pick.swap-sel')].map(s => s.dataset.side + ':' + s.dataset.idx) })")
            ok(t1["pending"] == {"side": "blue", "idx": 2} and t1["sel"] == ["blue:2"], "탭 교환 — 첫 슬롯을 누르면 골드 선택 표시")
            pgw.click('.slot.pick[data-side="blue"][data-idx="4"]')
            pgw.wait_for_timeout(300)
            t2 = pgw.evaluate("""() => ({ laneB: BANPICK.placement.lane('blue'), pending: BANPICK.placement.pending(),
              blue: [...document.querySelectorAll('#bluePanel .slot.pick')].map(s => [s.querySelector('.pplayer').textContent, s.querySelector('.pname').textContent]) })""")
            ok(t2["laneB"] == [1, 0, 4, 3, 2] and t2["pending"] is None and t2["blue"][2] == ["바람", bc[4]] and t2["blue"][4] == ["별", bc[2]],
               "탭-탭 교환 — 모바일에서도 같은 팀 두 챔피언 자리 교환 (닉네임 고정)")
            # W-4 팀별 배치 완료 토글 · 수정 · 잠금
            pgw.click("#swapDoneBlue")
            pgw.wait_for_timeout(200)
            c1 = pgw.evaluate("() => ({ ph: BANPICK.placement.phase(), btn: document.querySelector('#swapDoneBlue').textContent, redBtn: document.querySelector('#swapDoneRed').textContent, res: document.querySelector('#resultCard').hidden, lb: BANPICK.placement.editable('blue'), lr: BANPICK.placement.editable('red'), drag: [...document.querySelectorAll('#bluePanel .slot.pick')].map(s => s.getAttribute('draggable')) })")
            ok(c1["ph"] == "swap" and c1["btn"] == "블루 수정" and c1["redBtn"] == "레드 배치 완료" and c1["res"] is True and c1["lb"] is False and c1["lr"] is True and all(x != "true" for x in c1["drag"]),
               "'블루 배치 완료' → 블루만 잠금(드래그 불가)·버튼 '블루 수정' · 레드는 계속 편집 · 리포트는 아직 숨김")
            ok(pgw.evaluate("() => BANPICK.placement.swap('blue', 0, 1)") is False, "배치 완료된 팀은 챔피언 교환이 잠긴다")
            pgw.click("#swapDoneBlue")
            pgw.wait_for_timeout(160)
            c2 = pgw.evaluate("() => ({ ph: BANPICK.placement.phase(), btn: document.querySelector('#swapDoneBlue').textContent, lb: BANPICK.placement.editable('blue') })")
            ok(c2["ph"] == "swap" and c2["btn"] == "블루 배치 완료" and c2["lb"] is True, "상대 대기 중에는 '수정'으로 다시 편집할 수 있다")
            # W-5 전체 배치 완료 → 최종 확정 리포트
            pgw.click("#swapDoneAll")
            pgw.wait_for_timeout(300)
            fin = pgw.evaluate("""() => ({
              ph: BANPICK.placement.phase(), phLabel: document.querySelector('#phaseLabel').textContent,
              now: document.querySelector('#turnNow').textContent.trim(), resHidden: document.querySelector('#resultCard').hidden,
              swapHidden: document.querySelector('#swapBar').hidden,
              title: document.querySelector('#resTitle').textContent, sub: document.querySelector('#resSub').textContent,
              lanes: [...document.querySelectorAll('#resCols .rlane')].map(r => ({
                pos: r.querySelector('.rl-pos b').textContent,
                bp: r.querySelector('.rl-side.blue .rl-player').textContent, bc: r.querySelector('.rl-side.blue .rl-champ span').textContent,
                rc: r.querySelector('.rl-side.red .rl-champ span').textContent, rp: r.querySelector('.rl-side.red .rl-player').textContent })),
              text: document.querySelector('#resultText').textContent,
              sh: document.documentElement.scrollHeight,
            })""")
            exp_w = [("탑", "태희", bc[1], rc[0], "우거"), ("정글", "노을", bc[0], rc[1], "강철"), ("미드", "바람", bc[4], rc[2], "숲"), ("원딜", "파도", bc[3], rc[3], "불꽃"), ("서폿", "별", bc[2], rc[4], "달")]
            got_w = [(l["pos"], l["bp"], l["bc"], l["rc"], l["rp"]) for l in fin["lanes"]]
            ok(fin["ph"] == "confirmed" and fin["resHidden"] is False and fin["swapHidden"] is True and "최종 확정" in fin["title"]
               and fin["phLabel"] == "배치 확정" and fin["now"] == "최종 배치 확정 완료" and "최종 확정" in fin["sub"],
               "'전체 배치 완료' → 최종 확정 상태 · 최종 확정 리포트 표시")
            ok(got_w == exp_w, "최종 확정 리포트 — 탑·정글·미드·원딜·서폿 [블루 선수 · 챔프] vs [레드 챔프 · 선수] 스왑 반영 (%s)" % got_w)
            txt_w = all(("%s — %s: %s" % (p, pl, ch)) in fin["text"] for p, pl, ch in [("탑", "태희", bc[1]), ("정글", "노을", bc[0]), ("미드", "바람", bc[4]), ("원딜", "파도", bc[3]), ("서폿", "별", bc[2]), ("탑", "우거", rc[0]), ("서폿", "달", rc[4])])
            ok(txt_w, "복사용 결과 텍스트에도 라인 — 선수명: 챔피언 확정 결과 반영")
            ok(EMO_RE.search(fin["text"]) is None and len(pgw.evaluate(EMO_JS)) == 0, "결과 텍스트·확정 화면 UI 이모지 0")
            ok(fin["sh"] <= 902, "1600×900 확정 화면 한 화면 (높이 %d)" % fin["sh"])
            shot(pgw, "w_03_confirmed_1600x900.png")
            # W-6 배치 수정 → 스왑 단계 복귀 · 공유 링크에 스왑 배치·확정 상태 보존
            pgw.click("#resEditBtn")
            pgw.wait_for_timeout(200)
            ed = pgw.evaluate("() => ({ ph: BANPICK.placement.phase(), resHidden: document.querySelector('#resultCard').hidden, swapHidden: document.querySelector('#swapBar').hidden, lb: BANPICK.placement.editable('blue') })")
            ok(ed["ph"] == "swap" and ed["resHidden"] and not ed["swapHidden"] and ed["lb"], "'배치 수정' → 스왑 단계 복귀 · 리포트 닫힘")
            pgw.set_viewport_size({"width": 1280, "height": 800})
            pgw.wait_for_timeout(250)
            m1280 = pgw.evaluate("() => ({ sh: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, swapHidden: document.querySelector('#swapBar').hidden })")
            ok(not m1280["swapHidden"] and m1280["sh"] <= 802 and m1280["sw"] <= m1280["cw"], "1280×800 스왑 단계 한 화면 · 가로 넘침 0 (높이 %d)" % m1280["sh"])
            pgw.set_viewport_size({"width": 1600, "height": 900})
            pgw.wait_for_timeout(150)
            pgw.click("#swapDoneAll")
            pgw.wait_for_timeout(200)
            wurl = pgw.evaluate("() => BANPICK.shareUrl()")
            ok(len(wurl) < 1800 and "#b=" in wurl, "스왑 배치·확정 상태가 공유 링크에 압축된다 (길이 %d)" % len(wurl))
            ctxWH = new_ctx(b, viewport={"width": 1280, "height": 800})
            ctxWH.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pgwh, wherrs = open_page(ctxWH, wurl)
            pgwh.wait_for_timeout(300)
            wh = pgwh.evaluate("() => ({ ph: BANPICK.placement.phase(), lb: BANPICK.placement.lane('blue'), lr: BANPICK.placement.lane('red'), res: !document.querySelector('#resultCard').hidden, text: document.querySelector('#resultText').textContent })")
            ok(wh["ph"] == "confirmed" and wh["lb"] == [1, 0, 4, 3, 2] and wh["lr"] == [0, 1, 2, 3, 4] and wh["res"] and wh["text"] == fin["text"],
               "공유 링크(#b=)로 스왑 배치·확정 상태·결과 텍스트까지 그대로 복원")
            ok(len(wherrs) == 0, "스왑 복원 페이지 콘솔 오류 0 %s" % wherrs[:2])
            pgwh.close(); ctxWH.close()
            # W-7 390 모바일 — 스왑 단계 · 탭-탭 교환 · 가로 넘침 0
            ctxW390 = new_ctx(b, viewport={"width": 390, "height": 844})
            ctxW390.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pgm, merrs = open_page(ctxW390, url)
            pgm.wait_for_timeout(200)
            play_set(pgm, 20)
            pgm.wait_for_timeout(250)
            m0 = pgm.evaluate("() => ({ ph: BANPICK.placement.phase(), sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, swapHidden: document.querySelector('#swapBar').hidden, banner: BANPICK.placement.banner() })")
            ok(m0["ph"] == "swap" and not m0["swapHidden"] and m0["sw"] <= m0["cw"] and m0["banner"].startswith("밴픽 종료"), "390 모바일 — 스왑 단계 표시 · 가로 넘침 0")
            before_m = pgm.evaluate("() => [...document.querySelectorAll('#bluePanel .slot.pick .pname')].map(e => e.textContent)")
            pgm.click('.slot.pick[data-side="blue"][data-idx="0"]')
            pgm.wait_for_timeout(120)
            pgm.click('.slot.pick[data-side="blue"][data-idx="3"]')
            pgm.wait_for_timeout(250)
            m1 = pgm.evaluate("() => ({ lane: BANPICK.placement.lane('blue'), names: [...document.querySelectorAll('#bluePanel .slot.pick .pname')].map(e => e.textContent), pl: [...document.querySelectorAll('#bluePanel .slot.pick .pplayer')].map(e => e.textContent), sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
            ok(m1["lane"] == [3, 1, 2, 0, 4] and m1["names"][0] == before_m[3] and m1["names"][3] == before_m[0] and m1["pl"] == ["", "", "", "", ""] and m1["sw"] <= m1["cw"],
               "390 모바일 탭-탭 교환 — 챔피언만 이동, 포지션 자리 고정 · 가로 넘침 0 (%s)" % m1["names"])
            shot(pgm, "w_04_mobile_swap_390x844.png")
            ok(len(merrs) == 0, "390 스왑 콘솔 오류 0 %s" % merrs[:2])
            pgm.close(); ctxW390.close()
            ok(len(werrs) == 0, "스왑 시험 페이지 콘솔 오류 0 %s" % werrs[:2])
            pgw.close(); ctxW.close()

            # ── X 방송 부스 중계 — 무음 잡담(idle)·호버(hover)·페이즈 브리지(phase_*)·캐스터/해설 구분 ──
            print("[X] 방송 부스 중계 — 무음 잔담 · 호버 · 페이즈 브리지 · 캐스터/해설 자막 구분")
            commentary_reset()
            manX = json.load(open(os.path.join(vdir, "manifest.json"), encoding="utf-8"))
            html_x = open(os.path.join(ROOT, "banpick.html"), encoding="utf-8").read()
            bx = [x for x in manX["items"] if str(x.get("kind")) in ("idle", "hover", "phase_to_pick1", "phase_to_ban2", "phase_to_pick2")]
            by_kind = {}
            for x in bx:
                by_kind.setdefault(x["kind"], []).append(x)
            ok(len(bx) == 24 and manX.get("booth_count") == 24 and len(by_kind.get("idle", [])) == 9 and len(by_kind.get("hover", [])) == 6
               and all(len(by_kind.get(k, [])) == 3 for k in ("phase_to_pick1", "phase_to_ban2", "phase_to_pick2")),
               "manifest 신규 카테고리 5종 — idle 9 · hover 6 · phase_to_pick1/ban2/pick2 각 3 (총 24 · 전체 %d개)" % manX["count"])
            ok(manX.get("idle_count") == 9 and manX.get("hover_count") == 6 and manX.get("phase_count") == 9,
               "manifest 부스 카운트 필드 — idle 9 · hover 6 · phase 9")
            def bx_spk(items, sp):
                return [x for x in items if x["speaker"] == sp]
            ok(all(len(bx_spk(by_kind["idle"], s)) == 3 for s in ("ari", "hee", "gyeoul"))
               and all(len(bx_spk(by_kind["hover"], s)) == 2 for s in ("ari", "hee", "gyeoul"))
               and all(len(bx_spk(by_kind[k], "ari")) == 1 and len([x for x in by_kind[k] if x["speaker"] in ("hee", "gyeoul")]) == 2 for k in ("phase_to_pick1", "phase_to_ban2", "phase_to_pick2")),
               "화자 배분 — idle 3·3·3 · hover 2·2·2 · 페이즈 브리지마다 캐스터 ari 1 + 해설 2")
            ari_phase_tx = [x["text"] for k in ("phase_to_pick1", "phase_to_ban2", "phase_to_pick2") for x in bx_spk(by_kind[k], "ari")]
            hee_phase_tx = [x["text"] for k in ("phase_to_pick1", "phase_to_ban2", "phase_to_pick2") for x in bx_spk(by_kind[k], "hee")]
            gyeoul_phase_tx = [x["text"] for k in ("phase_to_pick1", "phase_to_ban2", "phase_to_pick2") for x in bx_spk(by_kind[k], "gyeoul")]
            ok(all(t.strip().endswith("?") or t.strip().endswith("!") for t in ari_phase_tx) and all(("습니다" in t or "까요" in t) for t in ari_phase_tx),
               "캐스터(ari) 브리지 대본 — 판을 정리하고 질문하는 진행 어조 ('%s')" % ari_phase_tx[0])
            ok(all("!" in t for t in hee_phase_tx) and all("!" not in t for t in gyeoul_phase_tx),
               "해설 어조 구분 — 희(하이텐션 '!') vs 겨울(차분한 서술) %s / %s" % (hee_phase_tx[0][:14], gyeoul_phase_tx[0][:14]))
            ok(all(os.path.isfile(os.path.join(vdir, x["file"])) and os.path.getsize(os.path.join(vdir, x["file"])) == x["bytes"] and x["bytes"] > 15000 for x in bx),
               "부스 mp3 24개 파일 존재·용량 일치 (총 %.0fKB)" % (sum(x["bytes"] for x in bx) / 1024.0))
            ok(banned_word not in json.dumps(bx, ensure_ascii=False) and banned_word not in html_x, "부스 24클립·banpick.html 금지어 0건")
            ok("캐스터 · 아리" in html_x and "해설 · 희" in html_x and "해설 · 겨울" in html_x and "#D4AF37" in html_x and "#F3D37A" in html_x
               and "#5EA8FF" in html_x and "#4FD1C5" in html_x,
               "자막 화자 라벨·역할 색상 상수 존재 — 캐스터·아리(골드) / 해설·희(스카이) / 해설·겨울(민트)")

            # X-2 링버퍼 쿨다운 · 호버 14초 쿨다운 · 페이즈 브리지 큐잉 (가상 시계)
            ctxX = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxX.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgx2 = ctxX.new_page()
            xerrs = []
            pgx2.on("pageerror", lambda e: xerrs.append("pageerror: " + str(e))[:200])
            pgx2.on("console", lambda m: xerrs.append("console: " + m.text) if m.type == "error" else None)
            pgx2.clock.install()
            pgx2.goto(url, wait_until="domcontentloaded", timeout=60000)
            for _ in range(60):
                pgx2.wait_for_timeout(120)
                if pgx2.evaluate("() => document.querySelectorAll('#champGrid .champ').length > 100 && BANPICK.cast.loaded()"):
                    break
            pgx2.click("#castBtn")
            ok(cast_wait(pgx2, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2000), "X — 중계 ON 첫 멘트(open) 재생")
            cast_finish(pgx2)
            cast_wait(pgx2, "() => !BANPICK.cast.playing()", 1500)
            xc = pgx2.evaluate("""() => ({ count: BANPICK.cast.count(), pools: BANPICK.cast.poolCounts(),
              win: { idle: BANPICK.cast.ringWindow('idle'), hover: BANPICK.cast.ringWindow('hover'), p1: BANPICK.cast.ringWindow('phase_to_pick1') },
              cues: BANPICK.cast.boothCues(), labels: ['ari','hee','gyeoul'].map(k => BANPICK.cast.speakerLabel(k)), roles: ['ari','hee','gyeoul'].map(k => BANPICK.cast.speakerRole(k)) })""")
            ok(xc["count"] == 127 and xc["pools"].get("idle") == 9 and xc["pools"].get("hover") == 6 and xc["pools"].get("phase_to_pick1") == 3 and xc["pools"].get("phase_to_ban2") == 3 and xc["pools"].get("phase_to_pick2") == 3,
               "브라우저 로드 — 부스 5풀(idle 9·hover 6·브리지 3×3) 분리 (%s)" % xc["pools"])
            ok(xc["win"] == {"idle": 8, "hover": 5, "p1": 2} and xc["labels"] == ["캐스터 · 아리", "해설 · 희", "해설 · 겨울"] and xc["roles"] == ["caster", "analyst", "analyst"],
               "링버퍼 윈도 Math.min(8, len-1) — idle 8 · hover 5 · 브리지 2 / 화자 라벨·역할 (%s)" % xc["labels"])
            rg = pgx2.evaluate("""() => ({ idle: BANPICK.cast.pickRing('idle', 15), hover: BANPICK.cast.pickRing('hover', 15),
              anal: [0,1,2,3].map(() => BANPICK.cast.bridgeTasks('phase_to_pick1').map(t => ({ id: t.id, sp: t.speaker, role: t.role }))) })""")
            def no_repeat_within(seq, win):
                return all(seq[i] not in seq[max(0, i - win):i] for i in range(len(seq)))
            ok(len(rg["idle"]) == 15 and all("_idle_" in x for x in rg["idle"]) and no_repeat_within(rg["idle"], 5) and len(set(rg["idle"][:5])) == 5,
               "idle No-Repeat 링버퍼 — 최근 5개 재선택 금지 (15회 연속 중복 0 · 첫 5회 모두 다른 클립) %s" % rg["idle"][:6])
            ok(len(rg["hover"]) == 15 and all("_hover_" in x for x in rg["hover"]) and no_repeat_within(rg["hover"], 5) and len(set(rg["hover"][:6])) == 6,
               "hover 링버퍼 — 풀 6개가 최근 5개 금지로 전부 돌아가며 재생 %s" % rg["hover"][:7])
            anal_ids = [b[1]["id"] for b in rg["anal"] if len(b) == 2]
            ok(all(len(b) == 2 and b[0]["role"] == "caster" and b[0]["sp"] == "ari" and b[1]["role"] == "analyst" and b[1]["sp"] in ("hee", "gyeoul") for b in rg["anal"])
               and len(anal_ids) == 4 and all(anal_ids[i] != anal_ids[i - 1] for i in range(1, 4)),
               "페이즈 브리지 호흡 — 캐스터(ari) → 해설(hee/gyeoul 교대) 2단 구성 %s" % anal_ids)

            # 마우스오버·포커스만으로는 해설이 반응하지 않는다 → 클릭해야 반응 (2.5초 쿨다운)
            pgx2.dispatch_event('#champGrid .champ[data-champ="Aatrox"]', 'mouseover')
            pgx2.dispatch_event('#champGrid .champ[data-champ="Aatrox"]', 'focusin')
            pgx2.wait_for_timeout(200)
            h0 = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), hs: BANPICK.cast.hoverState(), playing: BANPICK.cast.playing(), pending: BANPICK.state().pending })")
            ok(h0["cur"] is None and h0["playing"] is False and h0["hs"]["count"] == 0 and h0["pending"] is None,
               "mouseover·focusin만으로는 해설 반응 0 · 대기(pending)도 생기지 않는다 (%s / %s)" % (h0["hs"]["count"], h0["hs"]["cdMs"]))
            pgx2.eval_on_selector('#champGrid .champ[data-champ="Aatrox"]', "el => el.click()")
            pgx2.wait_for_timeout(200)
            h1 = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), hs: BANPICK.cast.hoverState(), playing: BANPICK.cast.playing(), pending: BANPICK.state().pending })")
            ok(h1["cur"] and h1["cur"]["cue"] == "hover" and "_hover_" in (h1["cur"]["id"] or "") and h1["hs"]["count"] == 1 and h1["pending"] == "Aatrox",
               "챔피언 카드 클릭 → 대기(pending) + click 리액션 1개 재생 (%s · 화자 %s)" % ((h1["cur"] or {}).get("id"), (h1["cur"] or {}).get("speaker")))
            ok(h1["hs"]["cdMs"] == 2500, "클릭 반응 쿨다운 2.5초 (%s)" % h1["hs"]["cdMs"])
            cast_finish(pgx2)
            cast_wait(pgx2, "() => !BANPICK.cast.playing()", 1500)
            pgx2.wait_for_timeout(80)
            pgx2.eval_on_selector('#champGrid .champ[data-champ="Darius"]', "el => el.click()")
            pgx2.wait_for_timeout(160)
            h2 = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), hs: BANPICK.cast.hoverState(), playing: BANPICK.cast.playing() })")
            ok(h2["cur"] is None and h2["playing"] is False and h2["hs"]["count"] == 1 and h2["hs"]["remaining"] > 1200,
               "2.5초 쿨다운 — 쿨다운 안 연속 클릭(다른 챔피언) 발동 0 (남은 %.1fs)" % (h2["hs"]["remaining"] / 1000.0))
            pgx2.clock.fast_forward(2600)
            pgx2.wait_for_timeout(120)
            pgx2.eval_on_selector('#champGrid .champ[data-champ="Garen"]', "el => el.click()")
            pgx2.wait_for_timeout(160)
            h3 = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), hs: BANPICK.cast.hoverState() })")
            ok(h3["cur"] and h3["cur"]["cue"] == "hover" and h3["hs"]["count"] == 2 and h3["hs"]["lastId"] != h1["cur"]["id"],
               "쿨다운 경과(2.6초) 뒤 다음 클릭 → 다른 click 리액션 클립 (%s → %s)" % (h1["cur"]["id"], (h3["cur"] or {}).get("id")))
            cast_finish(pgx2)
            cast_wait(pgx2, "() => !BANPICK.cast.playing()", 1500)
            # 선택 해제(같은 카드 다시 클릭)·잠긴/이미 쓴 카드 클릭은 반응하지 않는다
            pgx2.wait_for_timeout(2600); pgx2.clock.fast_forward(2600); pgx2.wait_for_timeout(100)
            pgx2.eval_on_selector('#champGrid .champ[data-champ="Garen"]', "el => el.click()")   # pending 해제
            pgx2.wait_for_timeout(160)
            h4 = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), pending: BANPICK.state().pending, hs: BANPICK.cast.hoverState() })")
            ok(h4["cur"] is None and h4["pending"] is None and h4["hs"]["count"] == 2,
               "대기 해제 클릭(같은 카드 다시 클릭)은 클릭 반응을 띄우지 않는다 (%s)" % (h4["pending"],))

            # X-3 20턴 진행 — 페이즈 전환 브리지(6→7·12→13·16→17) 큐잉 · swap 진입 필러 취소
            champs_x = ["Shen", "Aatrox", "Zed", "Syndra", "Jinx", "Leblanc", "Gwen", "Akali", "Anivia", "Caitlyn", "Nami", "Rammus", "Jax", "Draven", "Talon", "Sejuani", "Kled", "Veigar", "Sivir", "Yone"]
            bridge_cue_at = {6: "phase_to_pick1", 12: "phase_to_ban2", 16: "phase_to_pick2"}
            plain_ok, plain_n, bridge_speakers = True, 0, []
            swap_cancel = None
            for xi, cid in enumerate(champs_x):
                click_champ(pgx2, cid)
                pgx2.wait_for_timeout(90)
                pgx2.evaluate("() => window.BANPICK.cutin.close()")
                cast_wait(pgx2, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2500)
                xs = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), q: BANPICK.cast.queueIds(), bridge: BANPICK.cast.turn().bridge, idle: BANPICK.cast.idleState(), phase: BANPICK.placement.phase() })")
                if xi in bridge_cue_at:
                    cue = bridge_cue_at[xi]
                    ok(xs["bridge"] == cue and len(xs["q"]) == 2 and xs["q"][0] == "ari_" + cue and re.match(r"^(hee|gyeoul)_" + cue + "$", xs["q"][1] or "") is not None,
                       "%d턴 진입 — %s 브리지 큐 [캐스터 아리 → 해설] (%s)" % (xi + 1, cue, xs["q"]))
                    cast_finish(pgx2)
                    ok(cast_wait(pgx2, "() => BANPICK.cast.current() && BANPICK.cast.current().cue === '%s'" % cue, 2000),
                       "%s 브리지 1단 — 캐스터가 먼저 판을 정리 (%s)" % (cue, pgx2.evaluate("() => BANPICK.cast.currentId()")))
                    b1 = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), q: BANPICK.cast.queueIds() })")
                    ok(b1["cur"]["speaker"] == "ari" and b1["cur"]["id"] == "ari_" + cue and b1["q"] == [xs["q"][1]],
                       "%s 캐스터(ari) 선행 → 해설이 뒤를 받는 순차 큐 (%s → %s)" % (cue, b1["cur"]["id"], b1["q"]))
                    cast_finish(pgx2)
                    ok(cast_wait(pgx2, "() => BANPICK.cast.current() && BANPICK.cast.current().cue === '%s' && BANPICK.cast.current().speaker !== 'ari'" % cue, 2000),
                       "%s 브리지 2단 — 해설이 받아침" % cue)
                    b2 = pgx2.evaluate("() => ({ cur: BANPICK.cast.current(), q: BANPICK.cast.queueIds() })")
                    ok(b2["cur"]["id"] == xs["q"][1] and b2["cur"]["speaker"] in ("hee", "gyeoul") and b2["q"] == [],
                       "%s 브리지 2단 화자 — 해설(%s) · 큐 소진 (%s)" % (cue, b2["cur"]["speaker"], b2["cur"]["id"]))
                    bridge_speakers.append(b2["cur"]["speaker"])
                    cast_finish(pgx2)
                    cast_wait(pgx2, "() => !BANPICK.cast.playing()", 1500)
                else:
                    if xi != 19:
                        plain_n += 1
                        if not (xs["q"] == [] and xs["bridge"] == "" and xs["cur"] and xs["cur"]["cue"] not in ("idle", "hover")):
                            plain_ok = False
                    cast_finish(pgx2)
                    cast_wait(pgx2, "() => !BANPICK.cast.playing()", 1500)
                    if xi == 18:
                        # 19턴 종료 직후 — 20턴을 기다리며 무음 필러 예약됨
                        idle19 = pgx2.evaluate("() => BANPICK.cast.idleState()")
                        ok(idle19["scheduled"] is True and idle19["eligible"] is True, "19턴 종료(0 < turn 19 < 20) — 다음 턴 대기 중 무음 필러 예약")
                if xi == 19:
                    swap_cancel = xs
            ok(plain_ok and plain_n == 16, "브리지 없는 16개 일반 턴 — 큐 0 · bridge '' · 잡담/호버와 턴 멘트 혼선 0 (20번째 픽은 완료 마무리로 이어짐)")
            ok(len(bridge_speakers) == 3 and all(s in ("hee", "gyeoul") for s in bridge_speakers), "브리지 3회 — 해설 화자 %s" % bridge_speakers)
            ok(swap_cancel is not None and swap_cancel["phase"] == "swap" and swap_cancel["idle"]["scheduled"] is False,
               "20번째 픽 → swap 진입 시 예약된 무음 필러 타이머 즉시 취소")
            ok(len([e for e in xerrs if e.startswith("pageerror")]) == 0, "X-2/X-3 경로 스크립트 오류 0 %s" % xerrs[:2])
            pgx2.close(); ctxX.close()

            # X-4 무음 필러(idle) — 예약·발동·pause/초기화/중계 OFF 취소 · urgent 10초 구간 회피
            commentary_reset()
            ctxX2 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxX2.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgx3 = ctxX2.new_page()
            x3errs = []
            pgx3.on("pageerror", lambda e: x3errs.append("pageerror: " + str(e))[:200])
            pgx3.on("console", lambda m: x3errs.append("console: " + m.text) if m.type == "error" else None)
            pgx3.clock.install()
            pgx3.goto(url, wait_until="domcontentloaded", timeout=60000)
            for _ in range(60):
                pgx3.wait_for_timeout(120)
                if pgx3.evaluate("() => document.querySelectorAll('#champGrid .champ').length > 100 && BANPICK.cast.loaded()"):
                    break
            pgx3.click("#castBtn")
            ok(cast_wait(pgx3, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2000), "X-4 — 중계 ON open 재생")
            cast_finish(pgx3)
            cast_wait(pgx3, "() => !BANPICK.cast.playing()", 1500)
            i0 = pgx3.evaluate("() => BANPICK.cast.idleState()")
            ok(i0["scheduled"] is False and i0["eligible"] is False, "0턴(진행 전) — 무음 필러 예약 안 함 (0 < turn < 20)")
            click_champ(pgx3, "Aatrox")
            pgx3.wait_for_timeout(90)
            pgx3.evaluate("() => window.BANPICK.cutin.close()")
            cast_wait(pgx3, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2500)
            cast_finish(pgx3)
            cast_wait(pgx3, "() => !BANPICK.cast.playing()", 1500)
            i1 = pgx3.evaluate("() => BANPICK.cast.idleState()")
            ok(i1["scheduled"] and 6000 <= i1["delayMs"] <= 9000 and i1["eligible"] and i1["dueAt"] > 0,
               "1턴 종료 → 무음 필러 예약 (6~9초 무작위 · %dms 뒤)" % i1["delayMs"])
            pgx3.click("#pauseBtn")
            pgx3.wait_for_timeout(120)
            i_p = pgx3.evaluate("() => ({ idle: BANPICK.cast.idleState(), running: document.querySelector('#pauseBtn').classList.contains('paused') })")
            ok(i_p["idle"]["scheduled"] is False and i_p["running"] is True, "일시정지 → 예약된 필러 타이머 즉시 취소")
            pgx3.click("#pauseBtn")
            pgx3.wait_for_timeout(120)
            click_champ(pgx3, "Zed")
            pgx3.wait_for_timeout(90)
            pgx3.evaluate("() => window.BANPICK.cutin.close()")
            cast_wait(pgx3, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2500)
            cast_finish(pgx3)
            cast_wait(pgx3, "() => !BANPICK.cast.playing()", 1500)
            i2 = pgx3.evaluate("() => BANPICK.cast.idleState()")
            ok(i2["scheduled"] and 6000 <= i2["delayMs"] <= 9100, "2턴 종료 → 다시 필러 예약 (%dms)" % i2["delayMs"])
            pgx3.clock.fast_forward(11500)
            ok(cast_wait(pgx3, "() => BANPICK.cast.playing() && BANPICK.cast.current() && BANPICK.cast.current().cue === 'idle'", 2000),
               "무음 7~11초 경과 → idle 잡담 자동 재생 (%s · 화자 %s)" % (pgx3.evaluate("() => BANPICK.cast.currentId()"), pgx3.evaluate("() => (BANPICK.cast.current() || {}).speaker")))
            idlx = pgx3.evaluate("() => ({ cur: BANPICK.cast.current(), idle: BANPICK.cast.idleState(), label: BANPICK.cast.speakerLabel((BANPICK.cast.current() || {}).speaker || '') })")
            ok("_idle_" in (idlx["cur"]["id"] or "") and idlx["idle"]["fired"] == 1 and idlx["idle"]["lastId"] == idlx["cur"]["id"] and idlx["label"].startswith(("캐스터 · " if idlx["cur"]["speaker"] == "ari" else "해설 · ")),
               "idle 잡담 — 3인 화자 중 1인 · 자막 라벨 '%s' · fired=1" % idlx["label"])
            cast_finish(pgx3)
            cast_wait(pgx3, "() => !BANPICK.cast.playing()", 1500)
            pgx3.evaluate("() => BANPICK.cast.idleCancel()")
            pgx3.clock.fast_forward(10000)
            pgx3.wait_for_timeout(120)
            iu = pgx3.evaluate("() => ({ idle: BANPICK.cast.idleState(), cur: BANPICK.cast.current(), playing: BANPICK.cast.playing(), fire: BANPICK.cast.idleFire(), t: document.querySelector('#timerTxt').textContent })")
            ok(iu["idle"]["urgentBlock"] and iu["fire"] is False and iu["playing"] is False and iu["cur"] is None,
               "타이머 10초 이하(urgent 구간 · %s) — idle 필러 발동 차단 (남은 시간 충돌 0)" % iu["t"])
            pgx3.clock.fast_forward(3600)
            ok(cast_wait(pgx3, "() => BANPICK.cast.playing() && BANPICK.cast.current() && BANPICK.cast.current().cue === 'urgent'", 2000),
               "타이머 5초 이하 → 기존 urgent 멘트가 정상 재생 (idle 과 겹침 0)")
            cast_finish(pgx3)
            cast_wait(pgx3, "() => !BANPICK.cast.playing()", 1500)
            ok(pgx3.evaluate("() => BANPICK.cast.idleState().scheduled") is False, "urgent 재생 중·직후 — idle 재예약 안 함")
            pgx3.eval_on_selector("#timerResetBtn", "el => el.click()")
            pgx3.wait_for_timeout(120)
            click_champ(pgx3, "Syndra")
            pgx3.wait_for_timeout(90)
            pgx3.evaluate("() => window.BANPICK.cutin.close()")
            cast_wait(pgx3, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2500)
            cast_finish(pgx3)
            cast_wait(pgx3, "() => !BANPICK.cast.playing()", 1500)
            ok(pgx3.evaluate("() => BANPICK.cast.idleState().scheduled"), "3턴 종료 — 필러 재예약")
            pgx3.eval_on_selector("#resetBtn", "el => el.click()")
            pgx3.wait_for_timeout(150)
            ok(pgx3.evaluate("() => BANPICK.cast.idleState().scheduled") is False, "초기화 → 예약된 필러 타이머 즉시 취소")
            pgx3.evaluate("() => BANPICK.cast.stop()")
            pgx3.wait_for_timeout(80)
            click_champ(pgx3, "Aatrox")
            pgx3.wait_for_timeout(90)
            pgx3.evaluate("() => window.BANPICK.cutin.close()")
            cast_wait(pgx3, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2500)
            cast_finish(pgx3)
            cast_wait(pgx3, "() => !BANPICK.cast.playing()", 1500)
            ok(pgx3.evaluate("() => BANPICK.cast.idleState().scheduled"), "1턴 종료 — 필러 예약 (OFF 시험용)")
            pgx3.eval_on_selector("#castBtn", "el => el.click()")
            pgx3.wait_for_timeout(150)
            ok(pgx3.evaluate("() => ({ on: BANPICK.cast.enabled(), idle: BANPICK.cast.idleState() })") == {"on": False, "idle": {"scheduled": False, "dueAt": 0, "delayMs": 0, "fired": 1, "lastId": idlx["cur"]["id"], "eligible": False, "urgentBlock": False}},
               "중계 OFF → 예약된 필러 타이머 즉시 취소")
            ok(len([e for e in x3errs if e.startswith("pageerror")]) == 0, "X-4 경로 스크립트 오류 0 %s" % x3errs[:2])
            pgx3.close(); ctxX2.close()

            # X-5 자막 역할 배지 — 캐스터 · 아리(골드) / 해설 · 희(스카이) / 해설 · 겨울(민트) — turn 티커 + close 자막 양쪽
            def x_router(j):
                if j.get("mode") == "turn":
                    spk = {1: "ari", 2: "hee", 3: "gyeoul"}.get(j.get("turnNumber"), "hee")
                    return 200, {"ok": True, "source": "llm+fish", "segments": [
                        {"speaker": spk, "text": "실시간 해설 — " + str(j.get("champion") or ""), "audio_b64": voice_b64("hee_pick1_01.mp3"), "mime": "audio/mpeg"}]}
                return 200, fish_body("template+fish", ["자, 양 팀 밴픽 완료! 해설석, 어떻게 보십니까?", "블루팀은 한타 조합, 레드팀은 포킹 조합입니다.", "1세트 지금 시작하겠습니다!"], "hee")
            commentary_reset()
            commentary_cfg(200, None, router=x_router)
            ctxX3 = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxX3.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0');")
            pgx4 = ctxX3.new_page()
            x4errs = []
            pgx4.on("pageerror", lambda e: x4errs.append("pageerror: " + str(e))[:200])
            pgx4.on("console", lambda m: x4errs.append("console: " + m.text) if m.type == "error" else None)
            pgx4.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgx4.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100 && BANPICK.cast.loaded()", timeout=30000)
            pgx4.click("#castBtn")
            cast_wait(pgx4, "() => BANPICK.cast.playing()", 2000)
            cast_finish(pgx4)
            cast_wait(pgx4, "() => !BANPICK.cast.playing()", 1500)
            x5_js = """() => { const box = document.querySelector('#turnLive'); const sp = document.querySelector('#turnLiveSpk'); const cs = getComputedStyle(sp);
              return { spk: box.dataset.spk, role: box.dataset.role, txt: sp.textContent, cls: sp.className, border: cs.borderTopColor, live: box.classList.contains('live'), text: document.querySelector('#turnLiveTxt').textContent }; }"""
            want_turn = [("Shen", "ari", "caster", "캐스터 · 아리", "tl-spk-ari", "rgb(243, 211, 122)"),
                         ("Aatrox", "hee", "analyst", "해설 · 희", "tl-spk-hee", "rgb(94, 168, 255)"),
                         ("Zed", "gyeoul", "analyst", "해설 · 겨울", "tl-spk-gyeoul", "rgb(79, 209, 197)")]
            for cid, spk, role, label, cls, border in want_turn:
                click_champ(pgx4, cid)
                pgx4.wait_for_timeout(120)
                pgx4.evaluate("() => window.BANPICK.cutin.close()")
                cast_wait(pgx4, "() => BANPICK.cast.turn().status === 'playing'", 2500)
                tt = pgx4.evaluate(x5_js)
                ok(tt["live"] and tt["spk"] == spk and tt["txt"] == label and tt["role"] == role and cls in tt["cls"] and tt["border"] == border,
                   "turn 티커 화자 배지 — %s (%s · %s · %s)" % (label, spk, tt["role"], tt["border"]))
                cast_finish(pgx4)
                cast_wait(pgx4, "() => !BANPICK.cast.playing()", 1500)
            tt_end = pgx4.evaluate("() => { const box = document.querySelector('#turnLive'); return { hidden: box.hidden, live: box.classList.contains('live'), state: document.querySelector('#turnLiveState').textContent, role: box.dataset.role }; }")
            ok(not tt_end["hidden"] and not tt_end["live"] and tt_end["state"] == "END" and tt_end["role"] == "analyst",
               "turn 티커 종료 — END 표시 유지 · 해설 역할 속성 유지 (%s)" % tt_end)
            subx_js = """() => { const rows = [...document.querySelectorAll('#resLiveLines .rl-line')].map(r => { const sp = r.querySelector('.rl-spk'); const cs = getComputedStyle(sp);
              return { spk: r.dataset.spk, role: r.dataset.role, cls: sp.className, name: sp.textContent, txt: r.querySelector('.rl-txt').textContent, color: cs.color, border: cs.borderTopColor, on: r.classList.contains('on') }; });
              return { hidden: document.querySelector('#resLive').hidden, lines: rows }; }"""
            pgx4.evaluate("""() => { const st = BANPICK.state().sets[0]; st.picks.blue = ["Jayce","Nidalee","Xerath","Varus","Karma"]; st.picks.red = ["Zoe","Ziggs","Caitlyn","Lux","Zyra"]; BANPICK.cast.stop(); BANPICK.cast.trigger('done'); }""")
            ok(cast_wait(pgx4, "() => BANPICK.cast.currentId() === 'live_1'", 2500), "close 프록시 3단 — Step1 시작")
            sx1 = pgx4.evaluate(subx_js)
            ok(not sx1["hidden"] and [l["name"] for l in sx1["lines"]] == ["캐스터 · 아리", "해설 · 희", "캐스터 · 아리"]
               and [l["role"] for l in sx1["lines"]] == ["caster", "analyst", "caster"]
               and [l["cls"] for l in sx1["lines"]] == ["rl-spk rl-spk-ari", "rl-spk rl-spk-hee", "rl-spk rl-spk-ari"],
               "close 자막 화자 라벨 — 캐스터 · 아리 / 해설 · 희 / 캐스터 · 아리 (역할 클래스·data-role)")
            ok(sx1["lines"][0]["border"] == "rgb(243, 211, 122)" and sx1["lines"][1]["color"] == "rgb(94, 168, 255)" and sx1["lines"][1]["border"] != sx1["lines"][0]["border"],
               "close 자막 색상 — 캐스터 골드 테두리 %s vs 해설 희 스카이 %s" % (sx1["lines"][0]["border"], sx1["lines"][1]["color"]))
            for _ in range(3):
                cast_finish(pgx4)
                pgx4.wait_for_timeout(100)
            cast_wait(pgx4, "() => !BANPICK.cast.playing()", 1500)
            def x_router_g(j):
                if j.get("mode") == "turn":
                    return x_router(j)
                return 200, fish_body("template+fish", ["자, 양 팀 밴픽 완료! 해설석, 어떻게 보십니까?", "초반 주도권과 후반 밸류 사이에서 고민하는 구간입니다.", "1세트 지금 시작하겠습니다!"], "gyeoul")
            commentary_cfg(200, None, router=x_router_g)
            pgx4.evaluate("() => BANPICK.cast.trigger('done')")
            ok(cast_wait(pgx4, "() => BANPICK.cast.currentId() === 'live_1'", 2500), "close 프록시 3단 — 겨울 해설 재요청")
            sx2 = pgx4.evaluate(subx_js)
            ok([l["name"] for l in sx2["lines"]] == ["캐스터 · 아리", "해설 · 겨울", "캐스터 · 아리"] and sx2["lines"][1]["cls"] == "rl-spk rl-spk-gyeoul"
               and sx2["lines"][1]["color"] == "rgb(79, 209, 197)",
               "close 자막 색상 — 해설 겨울 민트 %s · 클래스 %s" % (sx2["lines"][1]["color"], sx2["lines"][1]["cls"]))
            cast_finish(pgx4); pgx4.wait_for_timeout(100); cast_finish(pgx4); pgx4.wait_for_timeout(100); cast_finish(pgx4)
            ok(len([e for e in x4errs if e.startswith("pageerror")]) == 0, "X-5 경로 스크립트 오류 0 %s" % x4errs[:2])
            ok(len(pgx4.evaluate(EMO_JS)) == 0, "부스 자막·티커 UI 이모지 0")
            pgx4.close(); ctxX3.close()
            commentary_reset()

            # ── Y 사용자 커스텀 밴/픽 효과음 4종 (ban·pick·ban3·pick3) ──────────
            print("[Y] 사용자 커스텀 효과음 4종 (ban·pick·ban3·pick3)")
            sfx_dir = os.path.join(ROOT, "assets", "banpick", "sfx")
            sfx_files = ["ban.mp3", "pick.mp3", "ban3.mp3", "pick3.mp3"]
            ok(sorted(os.listdir(sfx_dir)) == sorted(sfx_files), "assets/banpick/sfx/ — MP3 4개만 (WAV 없음) %s" % sorted(os.listdir(sfx_dir)))
            ok(all(os.path.getsize(os.path.join(sfx_dir, f)) > 20000 for f in sfx_files), "효과음 4개 파일 존재(각 20KB 이상) · 총 %dB" % sum(os.path.getsize(os.path.join(sfx_dir, f)) for f in sfx_files))
            ctxY = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxY.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','1');")
            pgy = ctxY.new_page()
            yerrs = []
            yreqs = []
            pgy.on("pageerror", lambda e: yerrs.append("pageerror: " + str(e))[:200])
            pgy.on("console", lambda m: yerrs.append("console: " + m.text) if m.type == "error" else None)
            pgy.on("request", lambda r: yreqs.append(r.method + " " + r.url) if "/assets/banpick/sfx/" in r.url else None)
            pgy.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgy.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgy.wait_for_timeout(400)
            ok(cast_wait(pgy, "() => ['ban','pick','ban3','pick3'].every(k => !!BANPICK.sfx.custom(k))", 3000),
               "HEAD 200 확인 후 커스텀 효과음 4종 슬롯 등록")
            y0 = pgy.evaluate("""() => ({
              flags: BANPICK.sfx.flags(), ready: BANPICK.sfx.ready(), kinds: BANPICK.sfx.kinds(), vol: BANPICK.sfx.volume(),
              soundOn: BANPICK.sfx.soundOn(),
              audio: ['ban','pick','ban3','pick3'].map(k => { const a = BANPICK.sfx.customAudio(k); return a ? { src: a.src, vol: a.volume, preload: a.preload } : null; }),
              map: BANPICK.SEQ.map((t, i) => BANPICK.sfx.kindFor(t.k, i)),
              synth: BANPICK.cutin.sound(),
            })""")
            ok(y0["flags"] == want_sfx and y0["ready"] == want_sfx, "슬롯 4종 URL — ban·pick·ban3·pick3 모두 ?v=20270102_449")
            ok(y0["kinds"] == ["ban", "pick", "ban3", "pick3"] and y0["vol"] == 0.6, "디버그 노출 — BANPICK.sfx.kinds 4종 · SFX_VOL 0.6")
            ok(all(a and a["src"].endswith(want_sfx[k]) and abs(a["vol"] - 0.6) < 0.001 and a["preload"] == "auto" for k, a in zip(["ban", "pick", "ban3", "pick3"], y0["audio"])),
               "Audio 프리로드(preload=auto) 4개 · src 에 캐시버스터 ?v=20270102_449")
            ok(y0["map"] == ["ban"]*6 + ["pick"]*6 + ["ban3"]*4 + ["pick3"]*4, "SEQ 20턴 매핑 — 1차 밴 ban×6 · 1차 픽 pick×6 · 2차 밴 ban3×4 · 2차 픽 pick3×4")
            ok(y0["synth"]["hasCtx"] is False and y0["synth"]["plays"] == 0 and y0["soundOn"] is True, "커스텀 슬롯 4종이 우선 — 합성 임팩트 미사용(AudioContext 생성 0) · 사운드 ON 상태(BGM 재생 중)")
            head_q = [r for r in yreqs if r.startswith("HEAD ")]
            ok(len([r for r in head_q if "?v=20270102_449" in r]) == 4, "효과음 4개 HEAD 요청에 ?v=20270102_449 캐시버스터 (%d건)" % len(head_q))
            seen = []
            for _ in range(20):
                stt = state(pgy)
                click_champ(pgy, stt["avail"][0])
                pgy.wait_for_timeout(25)
                lc = pgy.evaluate("() => BANPICK.sfx.lastCustom()")
                seen.append((lc or {}).get("kind"))
            ok(seen == ["ban"]*6 + ["pick"]*6 + ["ban3"]*4 + ["pick3"]*4,
               "20턴 확정마다 커스텀 효과음 — 1차 ban·pick → 2차 ban3·pick3 (%s)" % seen)
            ysynth = pgy.evaluate("() => BANPICK.cutin.sound()")
            ok(ysynth["hasCtx"] is False and ysynth["plays"] == 0, "20턴 내내 커스텀 슬롯이 먼저 재생 — 합성 폴백 0회 (plays=%d)" % ysynth["plays"])
            yl = pgy.evaluate("() => BANPICK.sfx.lastCustom()")
            ok(yl and yl["kind"] == "pick3" and yl["url"] == want_sfx["pick3"] and yl["vol"] == 0.6, "마지막 2차 픽 — pick3.mp3?v=20270102_449 · 볼륨 0.6")
            pgy.wait_for_timeout(150)
            pgy.evaluate("() => window.BANPICK.cutin.close()")
            pgy.click("#bgmMute")
            pgy.wait_for_timeout(60)
            ym = pgy.evaluate("() => ({ muted: BANPICK.bgm.muted(), on: BANPICK.sfx.soundOn(), r: BANPICK.sfx.trigger('ban'), last: BANPICK.sfx.lastCustom() })")
            ok(ym["muted"] and ym["on"] is False and ym["r"] is False and ym["last"]["kind"] == "pick3", "음소거 ON — 효과음 재생 차단 (lastCustom 유지)")
            pgy.click("#bgmMute")
            pgy.wait_for_timeout(60)
            pgy.evaluate("() => BANPICK.bgm.pause()")
            pgy.wait_for_timeout(60)
            yp = pgy.evaluate("() => ({ on: BANPICK.sfx.soundOn(), r: BANPICK.sfx.trigger('ban3'), last: BANPICK.sfx.lastCustom() })")
            ok(yp["on"] is False and yp["r"] is False and yp["last"]["kind"] == "pick3", "BGM OFF(일시정지) — 효과음 재생 차단")
            pgy.evaluate("() => BANPICK.bgm.play()")
            pgy.wait_for_timeout(80)
            yo = pgy.evaluate("() => ({ on: BANPICK.sfx.soundOn(), r: BANPICK.sfx.trigger('ban3'), last: BANPICK.sfx.lastCustom() })")
            ok(yo["on"] is True and yo["r"] is True and yo["last"]["kind"] == "ban3" and yo["last"]["url"] == want_sfx["ban3"], "사운드 ON — ban3 재생 복귀")
            ok(len(yerrs) == 0, "커스텀 효과음 경로 콘솔 오류 0 %s" % yerrs[:2])
            pgy.close(); ctxY.close()

            # ── Z 2단계 밴/픽 확정 (선택 → 하단 큰 확정 버튼) + 밴 컷인 이름만 ────────────
            print("[Z] 2단계 밴/픽 확정 · 밴 컷인 직군 괄호 제거")
            ctxZ = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxZ.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','1'); localStorage.setItem('sqgg_bp_fx','1');")
            pgz = ctxZ.new_page()
            zerrs = []
            pgz.on("pageerror", lambda e: zerrs.append("pageerror: " + str(e))[:200])
            pgz.on("console", lambda m: zerrs.append("console: " + m.text) if m.type == "error" else None)
            pgz.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgz.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgz.wait_for_timeout(500)
            cast_wait(pgz, "() => !!BANPICK.sfx.custom('ban') && BANPICK.sfx.soundOn()", 3000)
            z0 = pgz.evaluate("""() => { const bar = document.querySelector('#confirmBar'), btn = document.querySelector('#confirmBtn');
              const br = bar.getBoundingClientRect(), gr = document.querySelector('#gridwrap').getBoundingClientRect(), pr = document.querySelector('.pool').getBoundingClientRect();
              return { barHidden: bar.hidden, top: Math.round(br.top), bottom: Math.round(br.bottom), left: Math.round(br.left), right: Math.round(br.right),
                gridBottom: Math.round(gr.bottom), poolW: Math.round(pr.width), vw: window.innerWidth, vh: window.innerHeight,
                btnText: btn.textContent, btnDis: btn.disabled, btnH: Math.round(btn.getBoundingClientRect().height), btnW: Math.round(btn.getBoundingClientRect().width),
                topPreview: !!document.querySelector('#selBar'), slotPend: document.querySelectorAll('.slot.pending').length,
                cancelHidden: document.querySelector('#cancelSelBtn').hidden,
                pending: BANPICK.state().pending, cutHidden: document.querySelector('#cutin').hidden, sh: document.documentElement.scrollHeight }; }""")
            ok(not z0["barHidden"] and z0["top"] >= z0["gridBottom"] - 1 and z0["bottom"] <= z0["vh"] and z0["left"] >= 0 and z0["right"] <= z0["vw"] and z0["sh"] <= 902,
               "확정 바 — 챔피언 그리드 하단 고정 · 1600×900 한 화면 (%d~%d / 그리드 하단 %d)" % (z0["top"], z0["bottom"], z0["gridBottom"]))
            ok(z0["btnText"] == "챔피언을 선택하세요" and z0["btnDis"] and z0["btnH"] >= 44 and z0["btnW"] >= z0["poolW"] * 0.75 and not z0["topPreview"] and z0["slotPend"] == 0 and z0["cancelHidden"] and z0["pending"] is None,
               "미선택 — 하단 커다란 확정 버튼 비활성 '챔피언을 선택하세요' (%d×%dpx · 폭 %d/%d)" % (z0["btnW"], z0["btnH"], z0["btnW"], z0["poolW"]))

            # Z-1 챔피언 1회 클릭 — 아직 확정되지 않고 pending 초상화 + 활성 확정 버튼
            select_champ(pgz, "Gwen")
            pgz.wait_for_timeout(160)
            z1 = pgz.evaluate("""() => { const btn = document.querySelector('#confirmBtn'), bar = document.querySelector('#confirmBar');
              const cs = getComputedStyle(btn), sl = document.querySelector('.slot.ban[data-side="blue"][data-idx="0"]');
              return { pending: BANPICK.state().pending, bans: document.querySelectorAll('.slot.ban.filled').length, turn: document.querySelector('#app').dataset.turn,
                slotPend: sl.classList.contains('pending'), slotSrc: (sl.querySelector('img').getAttribute('src') || ''),
                slotAnim: getComputedStyle(sl).animationName, imgAnim: getComputedStyle(sl.querySelector('img')).animationName,
                btnText: btn.textContent, btnDis: btn.disabled, btnKind: btn.dataset.kind, barKind: bar.dataset.kind, bg: cs.backgroundImage,
                selKind: bar.dataset.kind, cancelShown: !document.querySelector('#cancelSelBtn').hidden,
                tilePending: [...document.querySelectorAll('#champGrid .champ.pending')].map(e => e.dataset.champ),
                cutHidden: document.querySelector('#cutin').hidden, lastSfx: BANPICK.sfx.lastCustom(), selCls: sl.className }; }""")
            ok(z1["pending"] == "Gwen" and z1["bans"] == 0 and z1["turn"] == "blue" and z1["cutHidden"] and z1["lastSfx"] is None,
               "1단계 — 챔피언 1회 클릭은 확정이 아니다 (턴 유지 · 밴 0 · 컷인 없음 · 효과음 0)")
            ok(z1["slotPend"] and "Gwen.png" in z1["slotSrc"] and z1["slotAnim"] != "none" and z1["imgAnim"] != "none" and z1["tilePending"] == ["Gwen"],
               "1단계 — 블루 1밴 슬롯에 그웬 초상화가 깜빡이며 대기(%s / %s / %s) · 카드 골드·크림슨 하이라이트" % (z1["slotAnim"], z1["imgAnim"], z1["tilePending"]))
            ok(not z1["btnDis"] and z1["btnText"] == "그웬 밴하기" and z1["btnKind"] == "ban" and z1["barKind"] == "ban" and z1["selKind"] == "ban"
               and "217, 70, 70" in z1["bg"] and z1["cancelShown"] and "pending" in z1["selCls"],
               "1단계 — 하단 확정 버튼 활성 '그웬 밴하기' · BAN 크림슨 톤 (%s · %s)" % (z1["btnText"], z1["bg"][:46]))
            shot(pgz, "pending_confirm_1600.png")

            # Z-2 다른 챔피언 클릭 → 미리보기 교체 (여전히 확정 전)
            select_champ(pgz, "Darius")
            pgz.wait_for_timeout(140)
            z2 = pgz.evaluate("""() => ({ pending: BANPICK.state().pending, bans: document.querySelectorAll('.slot.ban.filled').length,
              slotPend: document.querySelectorAll('.slot.pending').length, slotSrc: (document.querySelector('.slot.ban[data-side="blue"][data-idx="0"] img').getAttribute('src') || ''),
              btnText: document.querySelector('#confirmBtn').textContent,
              tilePending: [...document.querySelectorAll('#champGrid .champ.pending')].map(e => e.dataset.champ) })""")
            ok(z2["pending"] == "Darius" and z2["slotPend"] == 1 and "Darius.png" in z2["slotSrc"] and z2["btnText"] == "다리우스 밴하기" and z2["tilePending"] == ["Darius"] and z2["bans"] == 0,
               "다른 챔피언 클릭 → 미리보기·확정 버튼 문구가 새 챔피언으로 교체 (하이라이트 1칸만 · %s)" % z2["tilePending"])

            # Z-3 선택 취소 버튼 → 대기 해제
            pgz.click("#cancelSelBtn")
            pgz.wait_for_timeout(120)
            z3 = pgz.evaluate("""() => ({ pending: BANPICK.state().pending, slotPend: document.querySelectorAll('.slot.pending').length,
              slotSrc: (document.querySelector('.slot.ban[data-side="blue"][data-idx="0"] img').getAttribute('src') || ''),
              btnText: document.querySelector('#confirmBtn').textContent, dis: document.querySelector('#confirmBtn').disabled,
              pendingTiles: document.querySelectorAll('#champGrid .champ.pending').length, cancelHidden: document.querySelector('#cancelSelBtn').hidden })""")
            ok(z3["pending"] is None and z3["slotPend"] == 0 and z3["slotSrc"] == "" and z3["btnText"] == "챔피언을 선택하세요" and z3["dis"] and z3["pendingTiles"] == 0 and z3["cancelHidden"],
               "선택 취소 — 슬롯 대기 초상화 즉시 제거 · 확정 버튼 비활성 복귀")

            # Z-4 같은 챔피언 다시 클릭 = 선택 해제 토글
            select_champ(pgz, "Gwen")
            pgz.wait_for_timeout(100)
            select_champ(pgz, "Gwen")
            pgz.wait_for_timeout(100)
            z4 = pgz.evaluate("() => ({ pending: BANPICK.state().pending, bans: document.querySelectorAll('.slot.ban.filled').length })")
            ok(z4["pending"] is None and z4["bans"] == 0, "같은 챔피언 다시 클릭 → 선택 해제 (확정 안 됨)")

            # Z-5 Enter 키로 확정 (검색 input 포커스 중에는 확정하지 않음)
            select_champ(pgz, "Gwen")
            pgz.wait_for_timeout(100)
            pgz.focus("#q")
            pgz.keyboard.press("Enter")
            pgz.wait_for_timeout(100)
            ze1 = pgz.evaluate("() => ({ pending: BANPICK.state().pending, bans: document.querySelectorAll('.slot.ban.filled').length })")
            ok(ze1["pending"] == "Gwen" and ze1["bans"] == 0, "검색 입력칸 포커스 중 Enter — 확정되지 않는다")
            pgz.evaluate("() => document.activeElement && document.activeElement.blur()")
            pgz.keyboard.press("Enter")
            pgz.wait_for_timeout(140)
            ze2 = pgz.evaluate("""() => { const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard');
              return { ban0: BANPICK.state().sets[0].bans.blue[0], pending: BANPICK.state().pending, cutHidden: el.hidden, cutKind: el.dataset.kind,
                cutName: document.querySelector('#cutinName').textContent, roleEl: !!document.querySelector('#cutinRole'),
                cardText: card.textContent.replace(/\\s+/g, ' ').trim(), lastSfx: BANPICK.sfx.lastCustom(),
                cutCur: BANPICK.cutin.current() }; }""")
            ok(ze2["ban0"] == "Gwen" and ze2["pending"] is None and not ze2["cutHidden"] and ze2["cutKind"] == "ban",
               "Enter 키 — 선택된 챔피언이 밴으로 확정되고 컷인 표시 (턴 전환)")
            ok(ze2["lastSfx"] and ze2["lastSfx"].get("kind") == "ban", "확정 시 커스텀 밴 효과음 재생 (ban.mp3)")
            ok(ze2["cutName"] == "그웬" and not ze2["roleEl"] and "전사" not in ze2["cardText"] and "(" not in ze2["cardText"] and ")" not in ze2["cardText"]
               and ze2["cardText"].count("그웬") == 1,
               "밴 컷인 이미지 카드 — '그웬' 이름만 (직군 괄호/텍스트 0건 · '%s')" % ze2["cardText"])
            pgz.wait_for_timeout(600)  # 컷인 네임플레이트 등장 애니메이션 완료 뒤 캡처
            shot(pgz, "ban_cutin_clean.png")
            pgz.evaluate("() => window.BANPICK.cutin.close()")
            pgz.wait_for_timeout(100)

            # Z-6 하단 확정 버튼 클릭으로 실제 밴 확정 + 효과음·컷인
            select_champ(pgz, "Darius")
            pgz.wait_for_timeout(120)
            zb0 = pgz.evaluate("() => ({ pending: BANPICK.state().pending, cutHidden: document.querySelector('#cutin').hidden, bans: document.querySelectorAll('.slot.ban.filled').length, lastSfx: BANPICK.sfx.lastCustom() })")
            ok(zb0["pending"] == "Darius" and zb0["cutHidden"] and zb0["bans"] == 1 and zb0["lastSfx"]["kind"] == "ban",
               "2단계 전 — 확정 버튼 클릭 전까지 컷인·효과음·슬롯 변화 없음 (밴 %d개 유지)" % zb0["bans"])
            pgz.click("#confirmBtn")
            pgz.wait_for_timeout(140)
            zb1 = pgz.evaluate("""() => { const el = document.querySelector('#cutin'); const card = document.querySelector('#cutinCard');
              return { bans: document.querySelectorAll('.slot.ban.filled').length, ban1: BANPICK.state().sets[0].bans.red[0], turn: document.querySelector('#app').dataset.turn,
                cutHidden: el.hidden, cutKind: el.dataset.kind, cutSide: el.dataset.side, cutName: document.querySelector('#cutinName').textContent,
                cardText: card.textContent.replace(/\\s+/g, ' ').trim(), lastSfx: BANPICK.sfx.lastCustom(), pending: BANPICK.state().pending }; }""")
            ok(zb1["bans"] == 2 and zb1["ban1"] == "Darius" and zb1["turn"] == "blue" and not zb1["cutHidden"] and zb1["cutKind"] == "ban" and zb1["cutName"] == "다리우스"
               and zb1["lastSfx"]["kind"] == "ban" and zb1["pending"] is None and "전사" not in zb1["cardText"] and "(" not in zb1["cardText"],
               "하단 확정 버튼 클릭 — 그때야 밴 확정·컷인·효과음 재생 + 다음 턴(블루) 전환")
            pgz.evaluate("() => window.BANPICK.cutin.close()")
            pgz.wait_for_timeout(80)

            # Z-7 PICK 턴 — 팀 색 확정 버튼 + '<챔피언> 픽하기'
            for cid in ["Ahri", "Jinx", "Lulu", "Zed"]:
                click_champ(pgz, cid)
                pgz.wait_for_timeout(30)
                pgz.evaluate("() => window.BANPICK.cutin.close()")
            pgz.wait_for_timeout(80)
            zp0 = pgz.evaluate("() => ({ cap: document.querySelector('#turnCap').textContent, barKind: document.querySelector('#confirmBar').dataset.kind, barSide: document.querySelector('#confirmBar').dataset.side, btnText: document.querySelector('#confirmBtn').textContent, dis: document.querySelector('#confirmBtn').disabled })")
            ok(zp0["cap"] == "BLUE TEAM · PICK 01" and zp0["barKind"] == "pick" and zp0["barSide"] == "blue" and zp0["btnText"] == "챔피언을 선택하세요" and zp0["dis"],
               "PICK 턴 미선택 — 픽 확정 바 · 파란 팀 톤 · '챔피언을 선택하세요' 비활성 (%s)" % zp0["cap"])
            select_champ(pgz, "Viego")
            pgz.wait_for_timeout(140)
            zp1 = pgz.evaluate("""() => { const b = document.querySelector('#confirmBtn'), sl = document.querySelector('.slot.pick[data-side="blue"][data-idx="0"]'); return { pending: BANPICK.state().pending,
              slotPend: sl.classList.contains('pending'), slotSrc: (sl.querySelector('.pico img').getAttribute('src') || ''), splash: (sl.querySelector('.psplash img').getAttribute('src') || ''),
              splashAnim: getComputedStyle(sl.querySelector('.psplash img')).animationName, slotAnim: getComputedStyle(sl).animationName,
              btnText: b.textContent, dis: b.disabled, bg: getComputedStyle(b).backgroundImage, barKind: document.querySelector('#confirmBar').dataset.kind,
              selSide: document.querySelector('#confirmBar').dataset.side, selKind: document.querySelector('#confirmBar').dataset.kind, lastSfx: BANPICK.sfx.lastCustom() }; }""")
            ok(zp1["pending"] == "Viego" and zp1["slotPend"] and "Viego.png" in zp1["slotSrc"] and "splash/Viego_0.jpg" in zp1["splash"] and zp1["splashAnim"] != "none" and zp1["slotAnim"] != "none"
               and not zp1["dis"] and zp1["btnText"] == "비에고 픽하기"
               and zp1["barKind"] == "pick" and zp1["selKind"] == "pick" and zp1["selSide"] == "blue" and "42, 123, 228" in zp1["bg"]
               and zp1["lastSfx"]["kind"] == "ban",
               "PICK 턴 — 선택 후 '비에고 픽하기' 활성 · 팀 색(블루 사파이어) 톤 · 아직 확정 전 (%s)" % zp1["btnText"])
            pgz.click("#confirmBtn")
            pgz.wait_for_timeout(140)
            zp2 = pgz.evaluate("""() => { const el = document.querySelector('#cutin'); const card = document.querySelector('#cutinCard');
              return { pick0: BANPICK.state().sets[0].picks.blue[0], cutHidden: el.hidden, cutKind: el.dataset.kind, cutName: document.querySelector('#cutinName').textContent,
                cardText: card.textContent.replace(/\\s+/g, ' ').trim(), lastSfx: BANPICK.sfx.lastCustom(), pending: BANPICK.state().pending }; }""")
            ok(zp2["pick0"] == "Viego" and not zp2["cutHidden"] and zp2["cutKind"] == "pick" and zp2["cutName"] == "비에고"
               and zp2["lastSfx"]["kind"] == "pick" and zp2["pending"] is None and "전사" not in zp2["cardText"] and "(" not in zp2["cardText"],
               "PICK 확정 버튼 클릭 — 픽 확정 · 픽 컷인(이름만) · pick.mp3 효과음 재생 (%s)" % zp2["cardText"])
            pgz.evaluate("() => window.BANPICK.cutin.close()")
            pgz.wait_for_timeout(80)
            ok(len([e for e in zerrs if e.startswith("pageerror")]) == 0 and len(zerrs) == 0, "2단계 확정 경로 콘솔 오류 0 %s" % zerrs[:2])
            ok(len(pgz.evaluate(EMO_JS)) == 0, "2단계 확정 화면 UI 이모지 0")
            pgz.close(); ctxZ.close()

            # ── AA 확정 화면 — LCK 결승 5단 스플래시 배너 · LIVE COMMENTARY 미노출 ──────
            print("[AA] 확정 화면 — LCK 결승 5단 스플래시 배너 · LIVE COMMENTARY 미노출")
            html_aa = open(os.path.join(ROOT, "banpick.html"), encoding="utf-8").read()
            rc_a = html_aa.index('id="resultCard"')
            rc_b = html_aa.index('</section>', rc_a)
            rc_html = html_aa[rc_a:rc_b]
            ok("LIVE COMMENTARY" not in rc_html and "LIVE_COMMENTARY" not in rc_html and "res-live" not in rc_html and 'id="resLive"' not in rc_html,
               "정적 — 확정 화면(#resultCard) 마크업에 LIVE COMMENTARY·자막 상자 0건")
            ok("function champWideSplash" in html_aa and "/img/champion/splash/" in html_aa and "bb-splash" in html_aa
               and "bb-fallback" in html_aa and "resTeamHeadHTML" in html_aa and "resLaneBanner" in html_aa,
               "정적 — 와이드 스플래시(/img/champion/splash/{id}_0.jpg) · 초상화 폴백 · 팀 헤더 · 배너 렌더")
            ok(all(x in rc_html for x in ('id="resRetryBtn"', 'id="resCloseBtn"', 'id="resEditBtn"', 'id="shareBtn"', 'id="copyTextBtn"'))
               and "다시하기" in rc_html and "배치 수정" in rc_html and "닫기" in rc_html and "텍스트 복사" in rc_html and "공유 링크 복사" in rc_html,
               "정적 — 하단 버튼: 텍스트 복사 · 공유 링크 복사 · 다시하기 · 배치 수정 · 닫기")
            ok("#resultCard:not([hidden]) ~ #resLive{display:none}" in html_aa,
               "정적 — 확정 화면이 열려 있으면 해설 자막 상자(#resLive)를 숨김")

            commentary_reset()
            ctxAA = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxAA.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pga, aerrs = open_page(ctxAA, url)
            pga.wait_for_timeout(300)
            pga.fill("#blueName", "블루팀(건빡)")
            pga.press("#blueName", "Tab")
            pga.fill("#redName", "레드팀(태 웅)")
            pga.press("#redName", "Tab")
            pga.evaluate("""() => { const r = BANPICK.roster;
              r.set('blue', 0, '건빡', []); r.set('blue', 1, '상준', []); r.set('blue', 2, '노을', []); r.set('blue', 3, '파도', []); r.set('blue', 4, '별', []);
              r.set('red', 0, '태웅', []); r.set('red', 1, '강철', []); r.set('red', 2, '숲', []); r.set('red', 3, '불꽃', []); r.set('red', 4, '달', []);
            }""")
            pga.wait_for_timeout(120)
            play_set(pga, 20)
            pga.wait_for_timeout(200)
            # 스왑 후 확정 — 블루 탑↔정글 자리를 바꾼 최종 매치업이 배너에 반영되는지
            pga.evaluate("() => BANPICK.placement.swap('blue', 0, 1)")
            pga.wait_for_timeout(120)
            pga.click("#swapDoneAll")
            pga.wait_for_timeout(400)
            pga.wait_for_function("() => document.querySelectorAll('#resCols img.bb-splash').length === 10", timeout=4000)
            pga.wait_for_timeout(1500)

            AAB_JS = """() => {
              const card = document.querySelector('#resultCard');
              const lanes = [...document.querySelectorAll('#resCols .rlane')];
              const sides = [...document.querySelectorAll('#resCols .rl-side')];
              const S = BANPICK.state(), st = S.sets[S.cur];
              const nm = id => { const t = document.querySelector('#champGrid .champ[data-champ="' + id + '"] .cname'); return t ? t.textContent : id; };
              const sel = (el, side, i) => {
                const iEl = el.querySelector('img.bb-splash');
                const pl = el.querySelector('.rl-player'), ch = el.querySelector('.rl-champ');
                const r = el.getBoundingClientRect();
                const cid = BANPICK.placement.champAt(side, i);
                return { side, i,
                  pos: (el.querySelector('.rl-pos b') || {}).textContent || '',
                  posEn: (el.querySelector('.rl-pos i') || {}).textContent || '',
                  nick: pl ? pl.textContent : '', nickPh: pl ? pl.classList.contains('ph') : null,
                  nickFs: pl ? parseFloat(getComputedStyle(pl).fontSize) : 0,
                  champ: ch ? ch.textContent : '', champFs: ch ? parseFloat(getComputedStyle(ch).fontSize) : 0,
                  wantChamp: nm(cid), wantSrc: 'https://ddragon.leagueoflegends.com/cdn/img/champion/splash/' + cid + '_0.jpg',
                  src: iEl ? iEl.getAttribute('src') : '', srcFull: iEl ? iEl.src : '', loaded: iEl ? iEl.naturalWidth : 0,
                  fb: iEl ? iEl.classList.contains('bb-fallback') : false,
                  l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom),
                  w: Math.round(r.width), h: Math.round(r.height),
                  objFit: iEl ? getComputedStyle(iEl).objectFit : '', objPos: iEl ? getComputedStyle(iEl).objectPosition : '',
                  inlinePos: iEl ? iEl.style.objectPosition : '',
                  fx: iEl ? +iEl.getAttribute('data-fx') : 0, fy: iEl ? +iEl.getAttribute('data-fy') : 0,
                  k: iEl ? +iEl.getAttribute('data-k') : 0, mir: iEl ? iEl.getAttribute('data-mirror') : '',
                  tr: iEl ? iEl.style.transform : '',
                  inl: iEl ? [iEl.style.width, iEl.style.height, iEl.style.left, iEl.style.top].join('/') : '',
                  faceX: (iEl && iEl.getBoundingClientRect().width) ? Math.round((((iEl.getBoundingClientRect().left - r.left) + ((iEl.getAttribute('data-mirror') === '1' ? 1 - (+iEl.getAttribute('data-fx')) / 100 : (+iEl.getAttribute('data-fx')) / 100) * iEl.getBoundingClientRect().width)) / r.width) * 1000) / 1000 : -1,
                  faceY: (iEl && iEl.getBoundingClientRect().height) ? Math.round((((iEl.getBoundingClientRect().top - r.top) + ((+iEl.getAttribute('data-fy')) / 100) * iEl.getBoundingClientRect().height) / r.height) * 1000) / 1000 : -1,
                  txtL: (function(){ if (!pl) return -1; const rg = document.createRange(); rg.selectNodeContents(pl); const t = rg.getBoundingClientRect(); return t.width ? Math.round(((t.left - r.left) / r.width) * 1000) / 1000 : -1; })(),
                  txtR: (function(){ if (!pl) return -1; const rg = document.createRange(); rg.selectNodeContents(pl); const t = rg.getBoundingClientRect(); return t.width ? Math.round(((t.right - r.left) / r.width) * 1000) / 1000 : -1; })() };
              };
              const blue = [...document.querySelectorAll('#resCols .rl-side.blue')].map((el, i) => sel(el, 'blue', i));
              const red = [...document.querySelectorAll('#resCols .rl-side.red')].map((el, i) => sel(el, 'red', i));
              const visibleLive = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && /LIVE COMMENTARY/.test(e.textContent || '') && e.getClientRects().length > 0).length;
              const vsWord = [...document.querySelectorAll('#resCols .rl-vs .vs-word')].filter(e => getComputedStyle(e).display !== 'none').map(e => e.textContent.trim());
              const btns = ['copyTextBtn','shareBtn','resRetryBtn','resEditBtn','resCloseBtn'].map(id => { const e = document.querySelector('#' + id); const r = e.getBoundingClientRect(); return { id, t: e.textContent.trim(), vis: r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden', top: Math.round(r.top), bottom: Math.round(r.bottom) }; });
              return { lanes: lanes.length, sides: sides.length, blue, red, visibleLive, vsWord,
                cardHidden: card.hidden, cardText: card.innerText || '',
                liveHidden: document.querySelector('#resLive').hidden,
                liveDisplay: getComputedStyle(document.querySelector('#resLive')).display,
                teamHead: document.querySelector('#resTeamHead').innerText.replace(/\\s+/g, ' ').trim(),
                bansBlue: document.querySelectorAll('#resTeamHead .rth-side.blue .rban').length,
                bansRed: document.querySelectorAll('#resTeamHead .rth-side.red .rban').length,
                btns, sh: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                vh: window.innerHeight, cardScroll: card.scrollHeight, cardClient: card.clientHeight,
                laneB: BANPICK.placement.lane('blue'), laneR: BANPICK.placement.lane('red'),
                picksB: st.picks.blue.slice(), picksR: st.picks.red.slice(),
                emoji: null };
            }"""
            aa = pga.evaluate(AAB_JS)
            ok(aa["cardHidden"] is False and aa["lanes"] == 5 and aa["sides"] == 10 and len(aa["blue"]) == 5 and len(aa["red"]) == 5,
               "확정 화면 — 2열 × 5단 스플래시 배너 10장 (lane %d · side %d)" % (aa["lanes"], aa["sides"]))
            ok("블루팀(건빡)" in aa["teamHead"] and "레드팀(태 웅)" in aa["teamHead"] and aa["bansBlue"] == 5 and aa["bansRed"] == 5,
               "상단 팀명 블루팀(건빡) vs 레드팀(태 웅) · 팀당 밴 5장 미니 스트립 (%d/%d)" % (aa["bansBlue"], aa["bansRed"]))
            ok(all(b["champ"] == b["wantChamp"] for b in aa["blue"] + aa["red"]),
               "배너 챔피언명이 최종 매치업과 일치 — %s / %s" % ([b["champ"] for b in aa["blue"]], [b["champ"] for b in aa["red"]]))
            ok([b["nick"] for b in aa["blue"]] == ["건빡", "상준", "노을", "파도", "별"]
               and [b["nick"] for b in aa["red"]] == ["태웅", "강철", "숲", "불꽃", "달"] and not any(b["nickPh"] for b in aa["blue"] + aa["red"]),
               "큰 타이포 = 선수 닉네임 (블루 %s / 레드 %s)" % ([b["nick"] for b in aa["blue"]], [b["nick"] for b in aa["red"]]))
            ok([b["pos"] for b in aa["blue"]] == ["탑", "정글", "미드", "원딜", "서폿"] and [b["pos"] for b in aa["red"]] == ["탑", "정글", "미드", "원딜", "서폿"]
               and [b["posEn"] for b in aa["blue"]] == ["TOP", "JGL", "MID", "ADC", "SUP"],
               "구석 포지션 배지 TOP·JGL·MID·ADC·SUP + 탑·정글·미드·원딜·서폿 순서")
            ok(all(b["src"] == b["wantSrc"] for b in aa["blue"] + aa["red"])
               and all("/cdn/img/champion/splash/" in b["src"] and b["src"].endswith("_0.jpg") for b in aa["blue"] + aa["red"]),
               "배경 = 챔피언 풀-와이드 스플래시 URL 10장 (splash/{ChampId}_0.jpg)")
            _fok = all(b["objFit"] == "cover" and 0 < b["fx"] <= 100 and 0 < b["fy"] <= 100 and b["k"] >= 1 and b["tr"] in ("", "scaleX(-1)") and b["inl"] != "////" for b in aa["blue"] + aa["red"])
            ok(_fok,
               "스플래시 얼굴 초점 — 챔피언별 2D(가로·세로) 얼굴 맵(data-fx·data-fy)으로 확대 배치 (블루 %s · 레드 %s)" % ([(b["fx"], b["fy"]) for b in aa["blue"]], [(r["fx"], r["fy"]) for r in aa["red"]]))
            ok(all(0.18 <= b["faceX"] <= 0.42 and 0.30 <= b["faceY"] <= 0.70 for b in aa["blue"])
               and all(0.58 <= r["faceX"] <= 0.82 and 0.30 <= r["faceY"] <= 0.70 for r in aa["red"]),
               "얼굴 중심이 블루=왼쪽(닉네임 반대편) · 레드=오른쪽으로 온다 — 블루 %s / 레드 %s" % ([round(b["faceX"], 2) for b in aa["blue"]], [round(r["faceX"], 2) for r in aa["red"]]))
            ok(all(b["mir"] == ("1" if b["fx"] > 50 else "0") and b["tr"] == ("scaleX(-1)" if b["fx"] > 50 else "") for b in aa["blue"])
               and all(r["mir"] == ("1" if r["fx"] < 50 else "0") and r["tr"] == ("scaleX(-1)" if r["fx"] < 50 else "") for r in aa["red"]),
               "블루는 얼굴이 오른쪽(x>50%%)에 있는 아트를 좌우 반전 · 레드 반대 — 얼굴이 늘 바깥쪽(밝은 영역)에 (미러 블루 %s / 미러 레드 %s)"
               % ([b["mir"] for b in aa["blue"]], [r["mir"] for r in aa["red"]]))
            ok(all(b["faceX"] + 0.09 < b["txtL"] for b in aa["blue"]) and all(r["faceX"] - 0.09 > r["txtR"] for r in aa["red"]),
               "얼굴이 닉네임 글자 영역과 겹치지 않는다 (블루 얼굴+0.09 < 글자시작 %s · 레드 글자끝 %s)" % ([b["txtL"] for b in aa["blue"]], [r["txtR"] for r in aa["red"]]))
            ok(pga.evaluate("() => BANPICK.splash.count()") == 173,
               "173종 전체 챔피언 얼굴 초점 맵 보유 (%d종)" % pga.evaluate("() => BANPICK.splash.count()"))
            ok(all(b["nickFs"] >= 30 and b["nickFs"] >= b["champFs"] * 2.5 for b in aa["blue"] + aa["red"]),
               "닉네임 타이포가 챔피언명보다 압도적으로 큼 (닉네임 %.0fpx vs 챔피언 %.0fpx)" % (aa["blue"][0]["nickFs"], aa["blue"][0]["champFs"]))
            ok(all(110 <= b["h"] <= 135 for b in aa["blue"] + aa["red"]),
               "1600×900 배너 높이 110~135px (%d~%dpx)" % (min(b["h"] for b in aa["blue"] + aa["red"]), max(b["h"] for b in aa["blue"] + aa["red"])))
            ok(all(b["r"] <= r["l"] for b, r in zip(aa["blue"], aa["red"])) and all(aa["blue"][i]["b"] <= aa["blue"][i+1]["t"] for i in range(4))
               and all(aa["red"][i]["b"] <= aa["red"][i+1]["t"] for i in range(4)) and aa["vsWord"] == ["VS"],
               "블루 5단(좌) | 중앙 VS | 레드 5단(우) 2열 배치 · 중앙 VS 배지 1개")
            sw_ok = pga.evaluate("""() => {
              const S = BANPICK.state(), st = S.sets[S.cur], ln = BANPICK.placement.lane('blue');
              const ids = [...document.querySelectorAll('#resCols .rl-side.blue')].map(el => (el.querySelector('img.bb-splash') || {}).getAttribute('data-champ'));
              const nm = id => { const t = document.querySelector('#champGrid .champ[data-champ="' + id + '"] .cname'); return t ? t.textContent : id; };
              return { ln, ids, want: ln.map(i => st.picks.blue[i]), names: [...document.querySelectorAll('#resCols .rl-side.blue .rl-champ span')].map(e => e.textContent), wantNames: ln.map(i => nm(st.picks.blue[i])) };
            }""")
            ok(sw_ok["ln"] == [1, 0, 2, 3, 4] and sw_ok["ids"] == sw_ok["want"] and sw_ok["names"] == sw_ok["wantNames"],
               "스왑 후 확정 — 블루 탑↔정글 교환(%s)이 배너 챔피언·스플래시에 그대로 반영" % sw_ok["ln"])
            ok("LIVE COMMENTARY" not in aa["cardText"] and aa["visibleLive"] == 0,
               "확정 화면에 LIVE COMMENTARY 표기 0건 (보이는 요소 %d개)" % aa["visibleLive"])
            ok(all(x["vis"] for x in aa["btns"]) and [x["t"] for x in aa["btns"]] == ["텍스트 복사", "공유 링크 복사", "다시하기", "배치 수정", "닫기"]
               and all(x["bottom"] <= aa["vh"] for x in aa["btns"]),
               "하단 버튼 5종 — 텍스트 복사 · 공유 링크 복사 · 다시하기 · 배치 수정 · 닫기 (한 화면)")
            ok(aa["sh"] <= 902 and aa["sw"] <= aa["cw"] and aa["cardScroll"] <= aa["cardClient"] + 2,
               "1600×900 확정 화면 한 화면 (문서 높이 %d · 오버레이 %d/%d)" % (aa["sh"], aa["cardScroll"], aa["cardClient"]))
            ok(len(pga.evaluate(EMO_JS)) == 0, "확정 화면 UI 이모지 0")
            shot(pga, "aa_01_final_banner_1600x900.png")

            # AA-1b 사용자 신고 10챔프 — 확정 리포트 얼굴 크롭 회귀 (파이크·드레이븐·리산드라·렉사이·오른 / 이즈리얼·카르마·카시오페아·카직스·피오라)
            import base64 as _b64
            def _bp_hash(b_ids, r_ids, roster):
                pl = {"v": 1, "m": "normal", "bo": 1, "cur": 0, "free": 0, "t": [["블루팀", 0], ["레드팀", 0]],
                      "s": [{"p": [b_ids, r_ids], "b": [[""] * 5, [""] * 5], "w": "", "lk": [1, 1]}],
                      "r": [[{"n": n, "c": []} for n in roster[0]], [{"n": n, "c": []} for n in roster[1]]]}
                return _b64.urlsafe_b64encode(json.dumps(pl, ensure_ascii=False).encode("utf-8")).decode("ascii").rstrip("=")
            _p10_ids = ["Pyke", "Draven", "Lissandra", "RekSai", "Ornn", "Ezreal", "Karma", "Cassiopeia", "Khazix", "Fiora"]
            _p10_blue = _p10_ids[:5]; _p10_red = _p10_ids[5:]
            _p10_roster = (["레멍이", "SPYAIR", "망무새", "그냥해", "맛동산장인 유미"], ["흐접새우", "나 만", "일단즐겨", "배불배불", "김쫀랭"])
            _p10_hash = _bp_hash(_p10_blue, _p10_red, _p10_roster)
            ctxAAp = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxAAp.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pga1b = ctxAAp.new_page(); a1b_errs = []
            pga1b.on("pageerror", lambda e: a1b_errs.append("pageerror: " + str(e))[:200])
            pga1b.on("console", lambda m: a1b_errs.append("console: " + m.text) if m.type == "error" else None)
            pga1b.goto(url + "#b=" + _p10_hash, wait_until="domcontentloaded", timeout=60000)
            pga1b.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pga1b.wait_for_function("() => { const i = document.querySelectorAll('#resCols img.bb-splash'); return i.length === 10 && [...i].every(x => x.complete && x.naturalWidth > 0); }", timeout=8000)
            pga1b.wait_for_timeout(700)
            p10 = pga1b.evaluate(AAB_JS)
            ok(p10["cardHidden"] is False and len(p10["blue"]) == 5 and len(p10["red"]) == 5 and [b["src"] for b in p10["blue"] + p10["red"]].count("") == 0,
               "신고 10챔프 확정 리포트 렌더 — 블루 5 · 레드 5 스플래시 로드")
            ok(all(0.18 <= b["faceX"] <= 0.42 and 0.30 <= b["faceY"] <= 0.75 for b in p10["blue"])
               and all(0.58 <= r["faceX"] <= 0.82 and 0.30 <= r["faceY"] <= 0.75 for r in p10["red"]),
               "10명 전원 얼굴 중심이 바깥쪽 밝은 영역에 — 블루 %s / 레드 %s"
               % ([(b["fx"], b["fy"], b["faceX"], b["faceY"]) for b in p10["blue"]], [(r["fx"], r["fy"], r["faceX"], r["faceY"]) for r in p10["red"]]))
            ok(all(b["faceX"] + 0.09 < b["txtL"] for b in p10["blue"]) and all(r["faceX"] - 0.09 > r["txtR"] for r in p10["red"]),
               "10명 전원 얼굴이 닉네임 글자 영역과 겹치지 않는다 (가장 긴 '맛동산장인 유미' 글자 시작 %.2f · 얼굴 %.2f)" % (p10["blue"][4]["txtL"], p10["blue"][4]["faceX"]))
            _pd = dict(zip(_p10_ids, pga1b.evaluate("() => %s.map(id => BANPICK.splash.face(id))" % json.dumps(_p10_ids))))
            ok(_pd["Pyke"][1] >= 30 and _pd["RekSai"][1] >= 40 and _pd["Khazix"][1] >= 25 and _pd["Ornn"][1] >= 20
               and _pd["Draven"][0] >= 65 and _pd["Karma"][0] >= 65 and _pd["Ezreal"][0] >= 55 and _pd["Cassiopeia"][0] >= 55,
               "얼굴 맵 재실측 — 파이크·렉사이·카직스·오른(괴물·헬멧) 세로값 · 드레이븐·카르마·이즈리얼·카시오페아 가로값 (%s)" % _pd)
            ok(all(b["k"] >= 1.0 for b in p10["blue"] + p10["red"]) and any(b["mir"] == "1" for b in p10["blue"]) and any(r["mir"] == "0" for r in p10["red"]),
               "좌우 반전·확대(k≥1) 적용 — 블루 미러 %s · 레드 미러 %s · k %s" % ([b["mir"] for b in p10["blue"]], [r["mir"] for r in p10["red"]], [b["k"] for b in p10["blue"] + p10["red"]]))
            ok(len([e for e in a1b_errs if e]) == 0, "신고 10챔프 경로 콘솔 오류 0 %s" % a1b_errs[:2])
            shot(pga1b, "aa_02_photo10_face_1600x900.png")
            pga1b.close(); ctxAAp.close()
            # AA-1c 같은 10챔프 390 모바일 — 세로 적층 · 가로 넘침 0 · 얼굴 여전히 바깥쪽
            ctxAApm = new_ctx(b, viewport={"width": 390, "height": 844})
            ctxAApm.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pga1bm = ctxAApm.new_page(); a1bm_errs = []
            pga1bm.on("pageerror", lambda e: a1bm_errs.append("pageerror: " + str(e))[:200])
            pga1bm.goto(url + "#b=" + _p10_hash, wait_until="domcontentloaded", timeout=60000)
            pga1bm.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pga1bm.wait_for_function("() => { const i = document.querySelectorAll('#resCols img.bb-splash'); return i.length === 10 && [...i].every(x => x.complete && x.naturalWidth > 0); }", timeout=8000)
            pga1bm.wait_for_timeout(700)
            p10m = pga1bm.evaluate(AAB_JS)
            _ovf = pga1bm.evaluate("() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
            ok(all(0.18 <= b["faceX"] <= 0.42 for b in p10m["blue"]) and all(0.58 <= r["faceX"] <= 0.82 for r in p10m["red"]) and _ovf["sw"] <= _ovf["cw"],
               "390 모바일 — 10명 얼굴 바깥쪽 유지 · 가로 넘침 0 (sw %d / cw %d · 블루 %s)" % (_ovf["sw"], _ovf["cw"], [round(b["faceX"], 2) for b in p10m["blue"]]))
            ok(len([e for e in a1bm_errs if e]) == 0, "390 10챔프 경로 콘솔 오류 0 %s" % a1bm_errs[:2])
            shot(pga1bm, "aa_03_photo10_face_390x844.png")
            pga1bm.close(); ctxAApm.close()

            # AA-2 중계 ON + 완료 프록시 자막이 와도 확정 화면에는 LIVE COMMENTARY 자막이 보이지 않는다
            plan_aa = pga.evaluate("() => BANPICK.cast.closePlan()")
            S_AA = ["자, 양 팀 밴픽 완료! 해설석, 이 구도 어떻게 보십니까?", "블루팀은 한타 조합, 레드팀은 포킹 조합입니다. 첫 교전이 승부처입니다.", "1세트 지금 시작하겠습니다!"]
            commentary_cfg(200, fish_body("template+fish", S_AA, plan_aa["analyst"], ("close_ask_hee.mp3", "close_comp_poke.mp3", "close_start_s1.mp3")))
            pga.click("#castBtn")
            ok(cast_wait(pga, "() => BANPICK.cast.commentary().status === 'playing' && document.querySelectorAll('#resLiveLines .rl-line').length === 3", 3000),
               "중계 ON — 완료 3단 자막 생성(3줄)까지 도달")
            live_aa = pga.evaluate("""() => { const box = document.querySelector('#resLive'), card = document.querySelector('#resultCard'), r = box.getBoundingClientRect();
              const sp = getComputedStyle(box);
              return { hidden: box.hidden, display: sp.display, w: r.width, h: r.height, cls: box.className,
                cardLive: card.innerText.includes('LIVE COMMENTARY'),
                visText: [...document.querySelectorAll('#resultCard *')].filter(e => e.children.length === 0 && /LIVE COMMENTARY/.test(e.textContent || '') && e.getClientRects().length > 0).length }; }""")
            ok(live_aa["hidden"] is False and live_aa["display"] == "none" and live_aa["w"] == 0 and live_aa["h"] == 0,
               "확정 화면이 열려 있으면 해설 자막 오버레이 숨김 (속성 hidden=false · display=%s · 크기 %dx%d)" % (live_aa["display"], live_aa["w"], live_aa["h"]))
            ok(live_aa["cardLive"] is False and live_aa["visText"] == 0, "중계 재생 중에도 확정 화면 안 LIVE COMMENTARY 표기 0건")
            pga.click("#castBtn")
            pga.wait_for_timeout(200)
            ok(pga.evaluate("() => document.querySelector('#resLive').hidden") is True, "중계 OFF — 자막 상자 초기화")
            pga.wait_for_timeout(1500)

            # AA-3 닫기 → 다시 열기 → 배치 수정 → 재확정 → 다시하기
            pga.click("#resCloseBtn")
            pga.wait_for_timeout(200)
            cl = pga.evaluate("""() => ({ card: document.querySelector('#resultCard').hidden, reopen: !document.querySelector('#resReopenBtn').hidden,
              swap: !document.querySelector('#swapBar').hidden, phase: BANPICK.placement.phase() })""")
            ok(cl["card"] and cl["reopen"] and cl["phase"] == "confirmed", "닫기 → 확정 화면 닫힘 · '확정 리포트 보기' 버튼 표시 (확정 상태 유지)")
            pga.click("#resReopenBtn")
            pga.wait_for_timeout(200)
            ro = pga.evaluate("""() => ({ card: !document.querySelector('#resultCard').hidden, reopen: document.querySelector('#resReopenBtn').hidden,
              sides: document.querySelectorAll('#resCols .rl-side').length })""")
            ok(ro["card"] and ro["reopen"] and ro["sides"] == 10, "다시 열기 — 배너 10장 확정 화면 복원")
            pga.click("#resEditBtn")
            pga.wait_for_timeout(200)
            ed_aa = pga.evaluate("""() => ({ card: document.querySelector('#resultCard').hidden, swap: !document.querySelector('#swapBar').hidden, phase: BANPICK.placement.phase() })""")
            ok(ed_aa["card"] and ed_aa["swap"] and ed_aa["phase"] == "swap", "배치 수정 → 스왑 단계 복귀 · 확정 화면 닫힘")
            pga.click("#swapDoneAll")
            pga.wait_for_timeout(300)
            ok(pga.evaluate("() => !document.querySelector('#resultCard').hidden && document.querySelectorAll('#resCols .rl-side').length === 10"),
               "다시 확정 — 배너 확정 화면 재표시")
            pga.click("#resRetryBtn")
            pga.wait_for_timeout(250)
            rt = pga.evaluate("""() => ({ card: document.querySelector('#resultCard').hidden, phase: BANPICK.placement.phase(),
              picks: document.querySelectorAll('.slot.pick.filled').length, bans: document.querySelectorAll('.slot.ban.filled').length,
              turn: document.querySelector('#turnLabel').textContent.trim(), reopen: document.querySelector('#resReopenBtn').hidden })""")
            ok(rt["card"] and rt["reopen"] and rt["phase"] == "draft" and rt["picks"] == 0 and rt["bans"] == 0 and rt["turn"] == "1 / 20",
               "다시하기 → 현재 세트 초기화 (1턴 · 픽/밴 0) · 확정 화면 닫힘")
            ok(len(aerrs) == 0, "확정 배너 경로 콘솔 오류 0 %s" % aerrs[:2])
            pga.close()

            # AA-4 스플래시 로드 실패 → 기존 초상화(champImg) 폴백
            ctxAAf = new_ctx(b, viewport={"width": 1600, "height": 900})
            ctxAAf.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            ctxAAf.route("**/img/champion/splash/**", lambda route: route.abort())
            pgaf, aferrs = open_page(ctxAAf, url)
            pgaf.wait_for_timeout(200)
            play_set(pgaf, 20)
            pgaf.wait_for_timeout(200)
            pgaf.click("#swapDoneAll")
            ok(cast_wait(pgaf, "() => document.querySelectorAll('#resCols img.bb-splash.bb-fallback').length === 10", 6000),
               "스플래시 요청 차단 → 배너 10장 전부 초상화 폴백 클래스 적용")
            fb_aa = pgaf.evaluate("""() => {
              const S = BANPICK.state(), st = S.sets[S.cur];
              const imgs = [...document.querySelectorAll('#resCols img.bb-splash.bb-fallback')];
              const ln = BANPICK.placement.lane('blue'), rn = BANPICK.placement.lane('red');
              const blue = imgs.filter(i => i.closest('.rl-side').classList.contains('blue')).map(i => i.getAttribute('src'));
              const red = imgs.filter(i => i.closest('.rl-side').classList.contains('red')).map(i => i.getAttribute('src'));
              const idOf = u => String(u).split('/img/champion/')[1].replace('.png', '');
              return { n: imgs.length, blueIds: blue.map(idOf), redIds: red.map(idOf),
                wantB: ln.map(i => st.picks.blue[i]), wantR: rn.map(i => st.picks.red[i]),
                allPng: [...blue, ...red].every(u => String(u).indexOf('/img/champion/') >= 0 && String(u).endsWith('.png') && String(u).indexOf('splash') < 0) };
            }""")
            ok(fb_aa["n"] == 10 and fb_aa["allPng"] and fb_aa["blueIds"] == fb_aa["wantB"] and fb_aa["redIds"] == fb_aa["wantR"],
               "스플래시 실패 시 챔피언 초상화(champion/{id}.png)로 폴백 — 블루·레드 10장 모두 (%s / %s)" % (fb_aa["blueIds"], fb_aa["redIds"]))
            pgaf.close(); ctxAAf.close()

            # AA-5 모바일 390 — 블루 5단 → 레드 5단 세로 적층 · 가로 넘침 0
            ctxAAm = new_ctx(b, viewport={"width": 390, "height": 844})
            ctxAAm.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pgam, amerrs = open_page(ctxAAm, url)
            pgam.wait_for_timeout(200)
            pgam.evaluate("""() => { const r = BANPICK.roster;
              r.set('blue', 0, '건빡', []); r.set('blue', 1, '상준', []); r.set('blue', 2, '노을', []); r.set('blue', 3, '파도', []); r.set('blue', 4, '별', []);
              r.set('red', 0, '태웅', []); r.set('red', 1, '강철', []); r.set('red', 2, '숲', []); r.set('red', 3, '불꽃', []); r.set('red', 4, '달', []);
            }""")
            play_set(pgam, 20)
            pgam.wait_for_timeout(200)
            pgam.click("#swapDoneAll")
            pgam.wait_for_timeout(400)
            pgam.wait_for_function("() => document.querySelectorAll('#resCols img.bb-splash').length === 10", timeout=4000)
            pgam.wait_for_timeout(1500)
            am = pgam.evaluate("""() => {
              const blue = [...document.querySelectorAll('#resCols .rl-side.blue')].map(e => { const r = e.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), h: Math.round(r.height) }; });
              const red = [...document.querySelectorAll('#resCols .rl-side.red')].map(e => { const r = e.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), h: Math.round(r.height) }; });
              const card = document.querySelector('#resultCard');
              const pls = [...document.querySelectorAll('#resCols .rl-player')].map(e => parseFloat(getComputedStyle(e).fontSize));
              const close = document.querySelector('#resCloseBtn').getBoundingClientRect();
              return { blue, red, plMin: Math.min(...pls), sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                cardSw: card.scrollWidth, cardCw: card.clientWidth, cardSh: card.scrollHeight, cardCh: card.clientHeight,
                cardHidden: card.hidden, closeW: close.width, closeH: close.height,
                cwAll: [...document.querySelectorAll('#resCols .rl-side')].every(e => e.getBoundingClientRect().right <= document.documentElement.clientWidth + 0.5 && e.getBoundingClientRect().left >= -0.5) };
            }""")
            ok(am["cardHidden"] is False and len(am["blue"]) == 5 and len(am["red"]) == 5 and am["sw"] <= am["cw"] and am["cardSw"] <= am["cardCw"] and am["cwAll"],
               "390 모바일 — 확정 배너 10장 · 가로 넘침 0 (문서 %d/%d · 카드 %d/%d)" % (am["sw"], am["cw"], am["cardSw"], am["cardCw"]))
            ok(am["blue"][4]["b"] <= am["red"][0]["t"] and all(am["blue"][i]["b"] <= am["blue"][i+1]["t"] for i in range(4))
               and all(am["red"][i]["b"] <= am["red"][i+1]["t"] for i in range(4)),
               "390 모바일 — 블루 5단 → 레드 5단 세로 적층 (블루 %d~%d · 레드 %d~%d)" % (am["blue"][0]["t"], am["blue"][4]["b"], am["red"][0]["t"], am["red"][4]["b"]))
            ok(all(80 <= b["h"] <= 120 for b in am["blue"] + am["red"]) and am["plMin"] >= 20 and am["closeW"] > 0 and am["closeH"] > 0,
               "390 모바일 — 배너 높이 %d~%dpx · 닉네임 최소 %.0fpx · 닫기 버튼 표시" % (min(b["h"] for b in am["blue"] + am["red"]), max(b["h"] for b in am["blue"] + am["red"]), am["plMin"]))
            ok(len(pgam.evaluate(EMO_JS)) == 0 and len(amerrs) == 0, "390 모바일 — UI 이모지 0 · 콘솔 오류 0 %s" % amerrs[:2])
            shot(pgam, "aa_02_final_banner_mobile_390.png")
            pgam.close(); ctxAAm.close()
            ctxAA.close()

            # ── AB 신규: 로비 기본 진입 · 시간초과 자동 확정 · 스왑 안내 · 디스코드 로스터 · 온라인 방 동기화 ──
            print("[AB] 로비 기본 진입 · 타임오버 · 스왑 안내 · 디스코드 로스터 · 온라인 방 동기화")
            def nl_ctx(w=1600, h=900, extra=""):
                c2 = b.new_context(viewport={"width": w, "height": h})
                c2.add_init_script(COMMENTARY_INIT + "localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0'); window.BANPICK_API_URL = location.origin + '/__bp';" + extra)
                return c2

            # AB-1 기본 진입 → 방 만들기(로비) 먼저 · ?demo=1 은 보드 직행
            c_ab = nl_ctx()
            pgb0 = c_ab.new_page(); ab_errs = []
            pgb0.on("pageerror", lambda e: ab_errs.append(str(e)))
            pgb0.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgb0.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgb0.wait_for_timeout(300)
            ab0 = pgb0.evaluate("() => ({ lobbyOpen: !document.querySelector('#lobby').hidden, createBtn: !!document.querySelector('#onlineCreateBtn'), onlineTxt: document.querySelector('#onlineCreateBtn').textContent, localTxt: document.querySelector('#lobbyStart').textContent, demo: !!BANPICK.net.state().code, title: document.querySelector('.lb-card h3').textContent, caps: !!document.querySelector('#lbBlueCaptain') || !!document.querySelector('#lbRedCaptain'), dcBtn: !!document.querySelector('#dcLoginBtn'), afterTxt: document.querySelector('#lobbyStart').textContent })")
            ok(ab0["lobbyOpen"] and ab0["createBtn"] and "온라인 방 만들기" in ab0["onlineTxt"] and "싱글모드" in ab0["localTxt"] and "로컬" not in ab0["localTxt"] and "새 방 만들기" in ab0["title"],
               "기본 진입(파라미터 없음) — 밴픽 보드가 아니라 '방 만들기' 로비가 먼저 뜬다 (온라인 방 만들기 / 싱글모드 시작)")
            ok((not ab0["caps"]) and ab0["dcBtn"], "팀장 닉네임 수동 입력란 제거 — 디스코드 로그인 버튼·안내 표시")
            ok(len(ab_errs) == 0, "로비 첫 진입 콘솔 오류 0 %s" % ab_errs[:2])
            # 싱글모드 버튼 → 로비 닫힘
            pgb0.click("#lobbyStart")
            pgb0.wait_for_timeout(200)
            ok(pgb0.evaluate("() => document.querySelector('#lobby').hidden") and not pgb0.evaluate("() => document.querySelector('#selBar')"),
               "싱글모드 시작 — 로비 닫힘 · 보드 진입(상단 프리뷰 없음)")
            pgb0.close(); c_ab.close()

            # AB-2 타임오버 규칙 (로컬)
            c_to = nl_ctx()
            pgto = c_to.new_page(); to_errs = []
            pgto.on("pageerror", lambda e: to_errs.append(str(e)))
            pgto.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgto.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgto.wait_for_timeout(300)
            # ① pending 있는 밴 턴 → 강제 밴 확정
            select_champ(pgto, "Lissandra"); pgto.wait_for_timeout(120)
            pgto.evaluate("() => BANPICK.timer.expire()"); pgto.wait_for_timeout(450)
            t1 = pgto.evaluate("() => ({ ban0: BANPICK.state().sets[0].bans.blue[0], pending: BANPICK.state().pending, turn: document.querySelector('#app').dataset.turn, timer: BANPICK.timer.state() })")
            ok(t1["ban0"] == "Lissandra" and t1["pending"] is None and t1["turn"] == "red" and t1["timer"]["running"] and t1["timer"]["remain"] > 20,
               "타임오버① pending 있는 밴 턴 — 리산드라 강제 밴 확정 · 다음 턴(레드) 전환 · 타이머 리셋")
            pgto.evaluate("() => window.BANPICK.cutin.close()"); pgto.wait_for_timeout(80)
            # ② pending 없는 밴 턴 → 자동 '밴 없음'
            pgto.evaluate("() => BANPICK.timer.expire()"); pgto.wait_for_timeout(450)
            t2 = pgto.evaluate("() => ({ skip: BANPICK.state().sets[0].skips.red[0], turn: document.querySelector('#app').dataset.turn })")
            ok(t2["skip"] is True and t2["turn"] == "blue", "타임오버② pending 없는 밴 턴 — 자동 '밴 없음'으로 다음 턴 넘김")
            # 3~4번째 밴(블루2·레드2)도 자동 넘김 → 5·6번째 밴(블루3·레드3) 스킵 후 픽 턴 도달
            for _ in range(4):
                pgto.evaluate("() => BANPICK.timer.expire()"); pgto.wait_for_timeout(380)
            t3 = pgto.evaluate("() => ({ now: document.querySelector('#turnNow').textContent.trim(), cap: document.querySelector('#turnCap').textContent, bans: document.querySelectorAll('.slot.ban.skipped').length, ban0: BANPICK.state().sets[0].bans.blue[0] })")
            ok("블루팀 1픽 차례" in t3["now"] and t3["cap"] == "BLUE TEAM · PICK 01" and t3["bans"] == 5 and t3["ban0"] == "Lissandra",
               "타임오버② 반복 — 밴 턴 6개가 자동 '밴 없음'으로 넘어가 픽 턴 도달 (%s / 스킵 %d)" % (t3["now"], t3["bans"]))
            # ③ pending 없는 픽 턴 → 시간초과 시 남은 풀에서 랜덤 픽 자동 배정 + 랜덤픽 딱지 + 다음 턴(레드)
            pgto.evaluate("() => BANPICK.timer.expire()"); pgto.wait_for_timeout(450)
            t4 = pgto.evaluate("""() => { const s = document.querySelector('.slot.pick[data-side="blue"][data-idx="0"]'); const pr = s.querySelector('.prand');
              return { pick0: BANPICK.state().sets[0].picks.blue[0], rand: BANPICK.state().sets[0].rand.blue[0], filled: s.classList.contains('filled'),
                randCls: s.classList.contains('rand-pick'), badgeHidden: pr.hidden, badgeTxt: pr.textContent,
                badgeDisp: getComputedStyle(pr).display, timer: BANPICK.timer.state(), now: document.querySelector('#turnNow').textContent.trim(),
                turn: document.querySelector('#app').dataset.turn, bans: document.querySelectorAll('.slot.ban.skipped').length, pending: BANPICK.state().pending }; }""")
            ok(bool(t4["pick0"]) and t4["rand"] is True and t4["filled"] and t4["randCls"] and not t4["badgeHidden"] and t4["badgeTxt"] == "랜덤픽" and t4["badgeDisp"] != "none"
               and t4["turn"] == "red" and t4["pending"] is None and t4["timer"]["running"] and t4["timer"]["remain"] > 20 and "레드팀 1픽 차례" in t4["now"] and t4["bans"] == 5,
               "타임아웃③ pending 없는 픽 턴 — 랜덤 챔피언 자동 픽(%s) + '랜덤픽' 딱지 + 다음 턴(레드) 전환 · 타이머 리셋" % t4["pick0"])
            pgto.evaluate("() => window.BANPICK.cutin.close()"); pgto.wait_for_timeout(80)
            # ③-b 랜덤 픽은 되돌리기 가능 · 되돌리면 딱지도 사라진다
            pgto.click("#undoBtn"); pgto.wait_for_timeout(150)
            un4 = pgto.evaluate("() => ({ p0: BANPICK.state().sets[0].picks.blue[0], rand: BANPICK.state().sets[0].rand.blue[0], now: document.querySelector('#turnNow').textContent.trim() })")
            pgto.evaluate("() => BANPICK.timer.expire()"); pgto.wait_for_timeout(450)   # 다시 타임아웃 → 다시 랜덤 픽
            re4 = pgto.evaluate("() => ({ p0: BANPICK.state().sets[0].picks.blue[0], rand: BANPICK.state().sets[0].rand.blue[0], turn: document.querySelector('#app').dataset.turn })")
            ok(un4["p0"] is None and un4["rand"] is False and "블루팀 1픽 차례" in un4["now"] and bool(re4["p0"]) and re4["rand"] is True and re4["turn"] == "red",
               "랜덤 픽 되돌리기 → 슬롯 비움·딱지 해제·블루 1픽 차례로 복귀 (되돌린 뒤 다시 시간초과 → 다시 랜덤 픽 %s)" % re4["p0"])
            pgto.evaluate("() => window.BANPICK.cutin.close()"); pgto.wait_for_timeout(80)
            # ④ 레드 1픽 — 다리우스를 올린 채 타임아웃 → 그 챔피언으로 강제 픽 확정(랜덤 아님)
            select_champ(pgto, "Darius"); pgto.wait_for_timeout(250)
            pgto.evaluate("() => BANPICK.timer.expire()"); pgto.wait_for_timeout(450)
            pgto.evaluate("() => window.BANPICK.cutin.close()"); pgto.wait_for_timeout(80)
            t5 = pgto.evaluate("() => ({ pick: BANPICK.state().sets[0].picks.red[0], rand: BANPICK.state().sets[0].rand.red[0], pending: BANPICK.state().pending, turn: document.querySelector('#app').dataset.turn, filled: document.querySelector('.slot.pick[data-side=\"red\"][data-idx=\"0\"]').classList.contains('filled'), pend: document.querySelector('.slot.pick[data-side=\"red\"][data-idx=\"0\"]').classList.contains('pending'), randCls: document.querySelector('.slot.pick[data-side=\"red\"][data-idx=\"0\"]').classList.contains('rand-pick') })")
            ok(t5["pick"] == "Darius" and t5["rand"] is False and t5["pending"] is None and t5["turn"] == "red" and t5["filled"] and not t5["pend"] and not t5["randCls"],
               "타임아웃④ 대기 중 챔피언이 있는 픽 턴 — 다리우스로 강제 픽 확정(랜덤 아님 · 딱지 없음) · 다음 턴(레드 2픽) 전환 · 깜빡임 해제")
            ok(len([e for e in to_errs if e]) == 0, "타임오버 경로 콘솔 오류 0 %s" % to_errs[:2])
            pgto.close(); c_to.close()

            # ⑤ pending 있는 픽 턴 + 타이머 만료 → 그 챔피언으로 강제 픽 확정 · 픽 대기 카드(5단 스플래시 + 깜빡임)
            c_tp = nl_ctx()
            pgtp = c_tp.new_page()
            pgtp.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgtp.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgtp.wait_for_timeout(300)
            for _ in range(6):
                pgtp.click("#noBanBtn"); pgtp.wait_for_timeout(70)
            pgtp.wait_for_timeout(120)
            select_champ(pgtp, "Ahri"); pgtp.wait_for_timeout(1500)
            tp = pgtp.evaluate("() => { const s = document.querySelector('.slot.pick[data-side=\"blue\"][data-idx=\"0\"]'); return { now: document.querySelector('#turnNow').textContent.trim(), pend: s.classList.contains('pending'), splash: (s.querySelector('.psplash img').getAttribute('src') || ''), splashPos: (s.querySelector('.psplash img').style.objectPosition || ''), imgAnim: getComputedStyle(s.querySelector('.psplash img')).animationName, anim: getComputedStyle(s).animationName }; }")
            ok("블루팀 1픽 차례" in tp["now"] and tp["pend"] and "splash/Ahri_0.jpg" in tp["splash"] and tp["splashPos"].startswith("50% ") and tp["imgAnim"] != "none" and tp["anim"] != "none",
               "픽 대기 — 블루 탑 카드에 아리 5단 스플래시 배경이 깜빡이며 대기 (%s / %s / %s)" % (tp["anim"], tp["imgAnim"], tp["splashPos"]))
            pgtp.evaluate("() => BANPICK.timer.expire()"); pgtp.wait_for_timeout(450)
            pgtp.evaluate("() => window.BANPICK.cutin.close()"); pgtp.wait_for_timeout(80)
            tf = pgtp.evaluate("() => ({ pick0: BANPICK.state().sets[0].picks.blue[0], turn: document.querySelector('#app').dataset.turn, pend: document.querySelector('.slot.pick[data-side=\"blue\"][data-idx=\"0\"]').classList.contains('pending'), filled: document.querySelector('.slot.pick[data-side=\"blue\"][data-idx=\"0\"]').classList.contains('filled') })")
            ok(tf["pick0"] == "Ahri" and tf["turn"] == "red" and not tf["pend"] and tf["filled"],
               "타임오버⑤ pending 있는 픽 턴 — 아리 강제 픽 확정 · 다음 턴(레드) 전환 · 깜빡임 해제")
            pgtp.close(); c_tp.close()

            # AB-3 로스터 datalist(닉네임만) · 디스코드 음성채널 불러오기 · 3열 하단 정렬
            # 디스코드 기준 주포지션(/positions) · 내부티어(/tiers) 명단 — 주포지션 자동 우선배치 + 중복 포지션은 내부티어 우선
            QuietHandler.bp_api["positions"] = [
                {"name": "우 거", "main": "미드", "subs": "정글", "riot": "우 거#KR1"},
                {"name": "배불배불", "main": "원딜", "subs": "미드/서폿", "riot": ""},
                {"name": "악 진", "main": "원딜", "subs": "미드", "riot": ""},
                {"name": "김치찌개보이", "main": "원딜", "subs": "", "riot": ""},
                {"name": "그냥해", "main": "서폿", "subs": "탑", "riot": ""},
                {"name": "Siah K", "main": "미드", "subs": "", "riot": "Siah K#KR1"},
            ]
            QuietHandler.bp_api["tiers"] = [
                {"name": "악 진", "tier": "1上", "riot": ""}, {"tier": "1中", "name": "Siah K", "riot": ""},
                {"name": "김치찌개보이", "tier": "2中", "riot": ""}, {"name": "우 거", "tier": "2下", "riot": ""},
                {"name": "그냥해", "tier": "3中", "riot": ""}, {"name": "배불배불", "tier": "3下", "riot": ""},
            ]
            QuietHandler.bp_api["voice"] = {"ok": True, "channels": [
                {"id": "1", "name": "브론즈장인신지드/94's Channel", "memberCount": 7, "members": [
                    {"name": "우 거/98", "cleanName": "우 거"}, {"name": "배불배불/97", "cleanName": "배불배불"},
                    {"name": "악 진/93", "cleanName": "악 진"}, {"name": "김치찌개보이/00", "cleanName": "김치찌개보이"},
                    {"name": "그냥해/96", "cleanName": "그냥해"}, {"name": "Siah K/92", "cleanName": "Siah K"}]},
                {"id": "2", "name": "2인방", "memberCount": 2, "members": [{"name": "태희", "cleanName": "태희"}, {"name": "우거/99", "cleanName": "우거"}]}]}
            c_dc = nl_ctx()
            pgdc = c_dc.new_page(); dc_errs = []
            pgdc.on("pageerror", lambda e: dc_errs.append(str(e)))
            pgdc.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgdc.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgdc.wait_for_function("() => document.querySelectorAll('#rosterClanList option').length > 50", timeout=8000)
            dl_ab = pgdc.evaluate("() => { const os = [...document.querySelectorAll('#rosterClanList option')]; return { n: os.length, labels: os.filter(o => o.hasAttribute('label') && o.getAttribute('label')).length, sample: os[0].value, txt: os[0].textContent }; }")
            ok(dl_ab["n"] > 50 and dl_ab["labels"] == 0 and dl_ab["txt"] in ("", dl_ab["sample"]),
               "로스터 자동완성 — 두 번째 줄(티어·포지션 label) 제거 · 닉네임만 (%d명)" % dl_ab["n"])
            pgdc.click("[data-roster-open='blue']"); pgdc.wait_for_timeout(650)
            dc_auto = pgdc.evaluate("() => ({ panel: !document.querySelector('#dcPanel').hidden, chans: document.querySelectorAll('.dc-chan').length, pressed: document.querySelector('#rosterDcBtn').getAttribute('aria-pressed'), auto: BANPICK.roster.dcAuto(), dir: BANPICK.roster.dir(), msg: (document.querySelector('#dcMsg') || {}).textContent })")
            ok(dc_auto["panel"] and dc_auto["chans"] == 2 and dc_auto["pressed"] == "true" and dc_auto["auto"] and dc_auto["dir"]["ok"] and dc_auto["dir"]["tiers"] >= 6 and dc_auto["dir"]["mains"] >= 6,
               "디스코드 방 불러오기 기본값 ON — 로스터를 열면 버튼을 누르지 않아도 음성채널 패널·명단이 바로 뜬다 (%d채널 · %s)" % (dc_auto["chans"], dc_auto["dir"]))
            pgdc.click("#rosterDcBtn"); pgdc.wait_for_timeout(400)
            dc_ab = pgdc.evaluate("() => ({ panel: !document.querySelector('#dcPanel').hidden, chans: document.querySelectorAll('.dc-chan').length, first: (document.querySelector('.dc-chan-name') || {}).textContent, chips: [...document.querySelectorAll('.dc-chip')].map(e => e.textContent), btn: !!document.querySelector('#rosterDcBtn') })")
            ok(dc_ab["panel"] and dc_ab["chans"] == 2 and "브론즈장인신지드" in dc_ab["first"] and any("우 거" in c for c in dc_ab["chips"]) and not any("/98" in c for c in dc_ab["chips"]),
               "디스코드 방 불러오기(새로고침) — 음성채널 목록·인원 칩(cleanName) 표시 (%d채널 · %s)" % (dc_ab["chans"], dc_ab["chips"][:3]))
            pgdc.click("[data-dc-fill='both']"); pgdc.wait_for_timeout(350)
            filled_ab = pgdc.evaluate("() => ({ blue: BANPICK.state().roster.blue.map(x => x && x.name), red: BANPICK.state().roster.red.map(x => x && x.name), status: document.querySelector('#rosterStatus').textContent, inputs: [...document.querySelectorAll('#rosterModal .rname')].map(e => e.value) })")
            ok(filled_ab["blue"] == ["김치찌개보이", "배불배불", "우 거", "악 진", "그냥해"] and filled_ab["red"] == [None, None, "Siah K", None, None]
               and filled_ab["inputs"][:5] == filled_ab["blue"] and filled_ab["inputs"][5:8] == ["", "", "Siah K"],
               "양팀 순서대로 채우기 — 앞 5명 블루(주포지션 자동배치: 원딜 3명 중 내부티어 1위 악 진 우선 · 남은 인원은 빈 칸으로) · 다음 레드는 미드 자리 (블루 %s / 레드 %s)" % (filled_ab["blue"], filled_ab["red"]))
            pgdc.click("[data-dc-fill='red']"); pgdc.wait_for_timeout(250)
            rf_ab = pgdc.evaluate("() => BANPICK.state().roster.red.map(x => x && x.name)")
            ok(rf_ab == ["김치찌개보이", "우 거", "Siah K", "악 진", "그냥해"], "레드팀 채우기 — 6명 중 주포지션 배치(미드 우거·Siah K 중 내부티어 1中 Siah K 우선 → 우거는 부포지션 정글) 후 남은 인원 빈 칸 · 6번째는 자리 없음 (%s)" % rf_ab)
            # API 실패 시 안내
            QuietHandler.bp_api["voice"] = {"ok": False}
            pgdc.click("#dcRefreshBtn"); pgdc.wait_for_timeout(350)
            fail_ab = pgdc.evaluate("() => ({ msg: (document.querySelector('#dcMsg') || {}).textContent, chans: document.querySelectorAll('.dc-chan').length })")
            ok("불러오지 못했" in (fail_ab["msg"] or "") and fail_ab["chans"] == 0, "음성채널 API 실패 — 조용히 안내 문구 · 기존 수동 입력 무영향 (%s)" % (fail_ab["msg"] or ""))
            pgdc.click("#rosterClose"); pgdc.wait_for_timeout(150)
            heq = pgdc.evaluate("() => { const b1 = document.querySelector('#bluePanel').getBoundingClientRect(), c1 = document.querySelector('.center').getBoundingClientRect(), r1 = document.querySelector('#redPanel').getBoundingClientRect(); return { bh: Math.round(b1.height), ch: Math.round(c1.height), rh: Math.round(r1.height), bb: Math.round(b1.bottom), cb: Math.round(c1.bottom), rb: Math.round(r1.bottom) }; }")
            ok(abs(heq["bh"] - heq["ch"]) <= 1 and abs(heq["rh"] - heq["ch"]) <= 1 and abs(heq["bb"] - heq["cb"]) <= 1 and abs(heq["rb"] - heq["cb"]) <= 1,
               "데스크톱 3컬럼 세로 높이 일치 — 블루 %d · 가운데 %d · 레드 %d (하단 %d/%d/%d)" % (heq["bh"], heq["ch"], heq["rh"], heq["bb"], heq["cb"], heq["rb"]))
            ok(len([e for e in dc_errs if e]) == 0, "로스터·디스코드 경로 콘솔 오류 0 %s" % dc_errs[:2])
            pgdc.close(); c_dc.close()

            # AB-4 온라인 방 — 블루/레드/관전 3화면 실시간 동기화 (pending 깜빡임 · 권한 · 타임아웃 · 자동 클리어)
            # 디스코드 로그인 강제 — 팀장 화면은 로그인된 닉네임이 곧 팀장 이름
            DC_BLUE = "localStorage.setItem('sgg_dc', JSON.stringify({id:'u-blue', name:'건빡', token:'tok', exp:Date.now()+86400000}));"
            DC_RED = "localStorage.setItem('sgg_dc', JSON.stringify({id:'u-red', name:'태웅', token:'tok', exp:Date.now()+86400000}));"
            c_bl = nl_ctx(extra=DC_BLUE); c_rd = nl_ctx(extra=DC_RED); c_wt = nl_ctx()
            pbl = c_bl.new_page(); prd = c_rd.new_page(); pwt = c_wt.new_page()
            ob_errs, or_errs, ow_errs = [], [], []
            pbl.on("pageerror", lambda e: ob_errs.append(str(e)))
            prd.on("pageerror", lambda e: or_errs.append(str(e)))
            pwt.on("pageerror", lambda e: ow_errs.append(str(e)))
            pbl.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pbl.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pbl.wait_for_timeout(300)
            pbl.click('#lbNoban .lb-opt[data-lbnoban="off"]'); pbl.wait_for_timeout(100)   # 온라인 동기화 절은 표준 밴픽 단계 검증
            pbl.click("#onlineCreateBtn")
            pbl.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            links_ab = pbl.evaluate("() => ({ blue: document.querySelector('#linkBlue').value, red: document.querySelector('#linkRed').value, watch: document.querySelector('#linkWatch').value, code: (BANPICK.net.state().code || ''), head: document.querySelector('#onlineNote').textContent })")
            ok("room=" in links_ab["blue"] and "role=blue" in links_ab["blue"] and "key=" in links_ab["blue"]
               and "room=" in links_ab["red"] and "role=red" in links_ab["red"] and "key=" in links_ab["red"]
               and "role=watch" in links_ab["watch"] and "key=" not in links_ab["watch"],
               "온라인 방 만들기 — 블루·레드 팀장 링크(키 포함)와 관전 링크(키 없음)가 생성된다")
            code_ab = links_ab["blue"].split("room=")[1].split("&")[0]
            mk_ab = QuietHandler.bp_api["rooms"].get(code_ab) or {}
            ok(mk_ab.get("blueCaptain") == "건빡" and mk_ab.get("redCaptain") == "" and mk_ab["pub"].get("kind") == "" and mk_ab["pub"].get("side") == "",
               "방 생성 — 팀장 닉네임 수동 입력 없이 디스코드 로그인 닉네임(건빡)이 블루 팀장 · 시작 전 빈 kind/side (%s / %s)" % (mk_ab.get("blueCaptain"), mk_ab.get("redCaptain")))
            pbl.click("#onlineEnterBlue")
            pbl.wait_for_timeout(900)
            ok(pbl.evaluate("() => BANPICK.net.state().code") != "" and pbl.evaluate("() => BANPICK.net.state().role") == "blue",
               "이 화면에서 블루팀으로 시작 — 온라인 방 연결 (role=blue)")
            prd.goto(links_ab["red"], wait_until="domcontentloaded", timeout=60000)
            prd.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            prd.wait_for_timeout(600)
            pwt.goto(links_ab["watch"], wait_until="domcontentloaded", timeout=60000)
            pwt.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pwt.wait_for_timeout(600)
            ok(prd.evaluate("() => BANPICK.net.state().role") == "red" and pwt.evaluate("() => BANPICK.net.state().role") == "watch"
               and prd.evaluate("() => document.querySelector('#lobby').hidden") and pwt.evaluate("() => document.querySelector('#lobby').hidden"),
               "초대 링크로 입장 — 로비를 건너뛰고 레드 팀장·관전으로 바로 연결")
            ok(cast_wait(pbl, "() => BANPICK.net.state().redCaptain === '태웅'", 4500),
               "레드 팀장 입장 — 로그인 닉네임(태웅)이 레드 팀장 이름으로 자동 등록 (%s)" % pbl.evaluate("() => BANPICK.net.state().redCaptain"))
            # 준비(Ready) 게이트 — 양 팀 팀장이 모두 준비를 눌러야 시작
            pbl.wait_for_timeout(300)
            rg0 = pbl.evaluate("() => ({ gate: BANPICK.net.readyGateOpen(), st: BANPICK.net.state(), btn: !document.querySelector('#readyBtn').hidden, btnTxt: document.querySelector('#readyBtn').textContent, dis: document.querySelector('#readyStartBtn').disabled, bName: document.querySelector('#readyBlueName').textContent, rName: document.querySelector('#readyRedName').textContent })")
            ok(rg0["gate"] and rg0["st"]["started"] is False and rg0["btn"] and rg0["btnTxt"] == "준비" and rg0["dis"] and rg0["st"]["blueReady"] is False and rg0["st"]["redReady"] is False,
               "온라인 입장 직후 — 준비 게이트 표시 · 밴픽 시작 버튼 비활성 · 블루 팀장에 '준비' 버튼 (%s vs %s)" % (rg0["bName"], rg0["rName"]))
            ok(pwt.evaluate("() => !document.querySelector('#readyBtn').hidden") is False and pwt.evaluate("() => BANPICK.net.readyGateOpen()"),
               "관전 화면 — 준비 게이트는 보이지만 준비 버튼은 없다(읽기 전용)")
            prd.wait_for_timeout(900)
            ok(prd.evaluate("() => BANPICK.net.readyGateOpen() && !document.querySelector('#readyBtn').hidden"), "레드 팀장 화면에도 준비 게이트 · 자기 '준비' 버튼 표시")
            # 한쪽(블루)만 준비 → 시작 안 됨(서버가 409 not_ready 로 차단)
            pbl.click("#readyBtn"); pbl.wait_for_timeout(500)
            rg1 = pbl.evaluate("() => ({ st: BANPICK.net.state(), gate: BANPICK.net.readyGateOpen(), dis: document.querySelector('#readyStartBtn').disabled, blueSt: document.querySelector('#readyBlueSt').textContent, btnTxt: document.querySelector('#readyBtn').textContent })")
            prd.wait_for_timeout(900)
            rg1r = prd.evaluate("() => ({ st: BANPICK.net.state(), blueSt: document.querySelector('#readyBlueSt').textContent, redSt: document.querySelector('#readyRedSt').textContent, dis: document.querySelector('#readyStartBtn').disabled, gate: BANPICK.net.readyGateOpen() })")
            ok(rg1["st"]["blueReady"] is True and rg1["st"]["redReady"] is False and rg1["st"]["started"] is False and rg1["gate"] and rg1["dis"] and rg1["btnTxt"] == "준비 완료 · 취소" and rg1["blueSt"] == "준비 완료",
               "블루 팀장 준비 클릭 — blueReady true · 아직 시작 안 됨(레드 대기) · 버튼 '준비 완료 · 취소'")
            ok(rg1r["st"]["blueReady"] is True and rg1r["st"]["redReady"] is False and rg1r["st"]["started"] is False and rg1r["blueSt"] == "준비 완료" and rg1r["redSt"] == "대기 중" and rg1r["dis"] and rg1r["gate"],
               "레드 화면에도 '블루 준비 완료 · 레드 대기 중' 상태 배지 · 시작 버튼 여전히 비활성")
            # 한쪽만 준비됐을 때 첫 턴을 올리면 서버가 409 not_ready — 방장/팀장 클라이언트엔 진행이 반영되지 않는다
            nr = None
            try:
                req = urllib.request.Request(base + "/__bp/banpick/room/" + links_ab["blue"].split("room=")[-1].split("&")[0] + "/state", data=json.dumps({"key": (mk0 := QuietHandler.bp_api["rooms"][links_ab["blue"].split("room=")[-1].split("&")[0].upper()]["blueKey"]), "enc": "", "pending": "", "ti": 1, "kind": "ban", "side": "red"}).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(req)
            except urllib.error.HTTPError as he:
                nr = (he.code, json.loads(he.read().decode("utf-8")).get("code"))
            ok(nr == (409, "not_ready"), "한쪽만 준비된 상태에서 ti 1 상태 푸시 → 409 not_ready 차단 %s" % (nr,))
            # 레드도 준비 → 양 팀 완료 → started · 게이트 사라짐 · 밴픽 가동
            prd.click("#readyBtn")
            prd.wait_for_timeout(300)
            ok(cast_wait(pbl, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000), "레드 팀장 준비 클릭 — 양 팀 준비 완료 → started · 준비 게이트 닫힘(블루 화면)")
            ok(cast_wait(prd, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 3000), "레드 화면도 시작 반영 — 게이트 닫힘")
            rps_quick(pbl, prd)   # 양 팀장 입장 — 가위바위보(블루 승 → 블루 유지) 후 밴픽 시작
            pbl.wait_for_timeout(400); prd.wait_for_timeout(400); pwt.wait_for_timeout(400)
            # 블루가 리산드라 대기 → 레드·관전 화면에도 블루 1밴 슬롯에 깜빡임
            select_champ(pbl, "Lissandra"); pbl.wait_for_timeout(1300)
            for nm, ppx in (("레드", prd), ("관전", pwt)):
                seen = ppx.evaluate("() => { const s = document.querySelector('.slot.ban[data-side=\"blue\"][data-idx=\"0\"]'); return { pending: BANPICK.state().pending, pend: s.classList.contains('pending'), src: (s.querySelector('img').getAttribute('src') || ''), anim: getComputedStyle(s).animationName, imgAnim: getComputedStyle(s.querySelector('img')).animationName, noBtn: document.querySelector('#confirmBtn').disabled }; }")
                ok(seen["pending"] == "Lissandra" and seen["pend"] and "Lissandra.png" in seen["src"] and seen["anim"] != "none" and seen["imgAnim"] != "none" and seen["noBtn"],
                   "%s 화면에도 블루 1밴 대기 리산드라 얼굴이 같은 슬롯에서 깜빡임 (%s / %s)" % (nm, seen["anim"], seen["imgAnim"]))
            # 레드는 블루 턴에 선택 불가 · 관전도 불가
            select_champ(prd, "Ahri"); prd.wait_for_timeout(350)
            rblk = prd.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(rblk["pending"] == "Lissandra" and "건빡 팀 차례" in rblk["toast"], "레드 팀장은 블루(건빡 팀) 차례에 pending 변경 불가 (%s)" % rblk["toast"])
            select_champ(pwt, "Ahri"); pwt.wait_for_timeout(250)
            wblk = pwt.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(wblk["pending"] == "Lissandra" and "관전" in wblk["toast"], "관전 링크는 읽기 전용 — 선택 불가 (%s)" % wblk["toast"])
            # 블루 선택 취소 → 레드 화면 슬롯 깜빡임 즉시 제거
            pbl.click("#cancelSelBtn"); pbl.wait_for_timeout(1300)
            clr = prd.evaluate("() => ({ pending: BANPICK.state().pending, pend: document.querySelectorAll('.slot.pending').length })")
            ok(clr["pending"] is None and clr["pend"] == 0, "선택 취소 — 서버 pending 비우고 레드·관전 화면 대기 표시도 즉시 사라짐")
            # 블루 선택→확정 → 레드·관전 밴 반영 · 레드 차례
            select_champ(pbl, "Lissandra"); pbl.wait_for_timeout(500)
            pbl.click("#confirmBtn"); pbl.wait_for_timeout(1500)
            pbl.evaluate("() => window.BANPICK.cutin.close()")
            conf = prd.evaluate("() => ({ ban: BANPICK.state().sets[0].bans.blue[0], now: document.querySelector('#turnNow').textContent.trim(), pend: document.querySelectorAll('.slot.pending').length })")
            ok(conf["ban"] == "Lissandra" and "태웅 팀 1밴 차례" in conf["now"] and conf["pend"] == 0, "블루 확정 → 레드·관전 화면에 밴 반영 · 다음 턴(태웅 팀=레드) (%s)" % conf["now"])
            # 레드가 제드 대기 → 블루·관전 화면 레드 1밴 슬롯에 깜빡임
            select_champ(prd, "Zed"); prd.wait_for_timeout(1300)
            seen2 = pbl.evaluate("() => { const s = document.querySelector('.slot.ban[data-side=\"red\"][data-idx=\"0\"]'); return { pending: BANPICK.state().pending, pend: s.classList.contains('pending'), src: (s.querySelector('img').getAttribute('src') || ''), anim: getComputedStyle(s).animationName }; }")
            ok(seen2["pending"] == "Zed" and seen2["pend"] and "Zed.png" in seen2["src"] and seen2["anim"] != "none",
               "상대(블루) 화면 레드 1밴 슬롯에도 제드 얼굴이 슬그머니 깜빡임 (%s)" % seen2["anim"])
            # 관전/블루는 타임아웃 자동 확정을 발송하지 않는다 (레드만 발송) → 레드 타이머 만료 시 어느 화면에서나 확정 반영
            pbl.evaluate("() => BANPICK.timer.expire()"); pbl.wait_for_timeout(700)
            noact = pbl.evaluate("() => ({ stillPending: BANPICK.state().pending, ban: BANPICK.state().sets[0].bans.red[0] })")
            ok(noact["stillPending"] == "Zed" and not noact["ban"], "차례가 아닌 클라이언트(블루)의 타임아웃 만료는 자동 확정을 발송하지 않는다")
            prd.evaluate("() => BANPICK.timer.expire()"); prd.wait_for_timeout(1600)
            prd.evaluate("() => window.BANPICK.cutin && window.BANPICK.cutin.close()")
            tmo = pbl.evaluate("() => ({ ban: BANPICK.state().sets[0].bans.red[0], pending: BANPICK.state().pending, now: document.querySelector('#turnNow').textContent.trim() })")
            ok(tmo["ban"] == "Zed" and tmo["pending"] is None and "건빡 팀 2밴 차례" in tmo["now"], "레드 차례 타임아웃 — 대기 중이던 제드로 강제 밴 확정·다음 턴 전파 (%s)" % tmo["now"])
            ok(len([e for e in ob_errs if e]) == 0 and len([e for e in or_errs if e]) == 0 and len([e for e in ow_errs if e]) == 0,
               "온라인 방 3화면 콘솔 오류 0 %s %s %s" % (ob_errs[:1], or_errs[:1], ow_errs[:1]))
            pbl.close(); prd.close(); pwt.close()
            c_bl.close(); c_rd.close(); c_wt.close()

            # ── AC 로비 가드 — 방 만들기 전(로비)에는 해설·부스 잡담·BGM·타이머 0건 · 시작 후 가동 · 로비 복귀 시 정지 ──
            print("[AC] 로비 가드 — 방 만들기 전 해설·BGM·타이머 0 · 시작 후 가동 · 로비 복귀 시 정지")
            AC_INIT = ("window.__plays = []; (function(){ const __orig = HTMLMediaElement.prototype.play;"
                       " HTMLMediaElement.prototype.play = function(){ window.__plays.push(String(this.getAttribute('src') || this.src || '')); return __orig.apply(this, arguments); }; })();")
            AC_JS = """() => { const a = BANPICK.bgm.audio(), ca = BANPICK.cast.audio(); return {
              lobby: BANPICK.lobby.isOpen(), live: BANPICK.view.live(), started: BANPICK.view.started(), netStarted: BANPICK.view.netStarted(),
              castPlaying: BANPICK.cast.playing(), cur: BANPICK.cast.current(), curId: BANPICK.cast.currentId(),
              armed: BANPICK.cast.armed(), blocked: BANPICK.cast.blocked(), idle: BANPICK.cast.idleState(),
              bgmPlaying: BANPICK.bgm.playing(), bgmPaused: a ? a.paused : true, castPaused: ca ? ca.paused : true,
              timer: BANPICK.timer.state(), plays: window.__plays.slice(),
              turnLiveHidden: document.querySelector('#turnLive').hidden, resLiveHidden: document.querySelector('#resLive').hidden,
              lsBgm: localStorage.getItem('sqgg_bp_bgm'), lsCast: localStorage.getItem('sqgg_bp_cast'),
              castPressed: document.querySelector('#castBtn').getAttribute('aria-pressed'),
              bgmBarPlaying: document.querySelector('#bgmBar').classList.contains('playing')
            }; }"""

            # AC-1 기본 진입(방 만들기 로비) — 저장값 없음(중계·BGM 기본 ON) · 오디오 재생 시도 0건
            c_ac = new_ctx(b, viewport={"width": 1600, "height": 900})
            c_ac.add_init_script(AC_INIT)
            pgac = c_ac.new_page(); ac_errs = []
            pgac.on("pageerror", lambda e: ac_errs.append("pageerror: " + str(e))[:200])
            pgac.on("console", lambda m: ac_errs.append("console: " + m.text) if m.type == "error" else None)
            pgac.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgac.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgac.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgac.wait_for_timeout(400)
            a0 = pgac.evaluate(AC_JS)
            ok(a0["lobby"] and not a0["live"] and not a0["started"], "기본 진입 — 방 만들기 로비가 먼저 열리고 밴픽 화면 가동 전 (live=%s)" % a0["live"])
            ok(a0["plays"] == [] and not a0["castPlaying"] and a0["curId"] is None and not a0["armed"] and not a0["blocked"] and a0["castPaused"],
               "로비 진입 직후 — 해설 오디오 재생 시도 0건 · 재생/armed/blocked 없음 (%s)" % a0["plays"][:2])
            ok(not a0["bgmPlaying"] and a0["bgmPaused"] and not a0["bgmBarPlaying"], "로비 — BGM 자동 시작 0건 (재생 표시 꺼짐 · 기본 ON 설정은 유지)")
            ok(a0["idle"]["scheduled"] is False and a0["idle"]["eligible"] is False and a0["idle"]["fired"] == 0, "로비 — idle(부스 잡담) 예약 0 · 발동 0")
            ok(a0["timer"]["running"] is False and a0["timer"]["remain"] == 30, "로비 — 타이머 가동 0 (0:30 정지 상태)")
            ok(a0["turnLiveHidden"] and a0["resLiveHidden"], "로비 — 해설 자막 티커/완료 자막 0건 (숨김)")
            ok(a0["lsBgm"] is None and a0["lsCast"] is None and a0["castPressed"] == "true", "로비에서도 사용자 설정(중계 ON·BGM ON 기본값)은 그대로 · 저장값 임의 변경 0")
            # 로비 안에서 조작(제스처)해도 해설·BGM 이 깨어나지 않는다 — 예전 버그(첫 제스처 unlock → 로비에서 재생) 회귀 차단
            pgac.click('#lbMode .lb-opt[data-lbmode="fearless"]')
            pgac.wait_for_timeout(200)
            pgac.click('#lbTimer .lb-opt[data-lbtimer="on"]')
            pgac.keyboard.press("a")
            pgac.wait_for_timeout(600)
            a1 = pgac.evaluate(AC_JS)
            ok(a1["lobby"] and a1["plays"] == [] and not a1["castPlaying"] and not a1["armed"] and not a1["bgmPlaying"] and not a1["timer"]["running"] and a1["lsBgm"] is None,
               "로비에서 클릭·키 입력(제스처) 뒤에도 재생 0건 · BGM/중계 unlock 없음 · sqgg_bp_bgm 저장값 그대로 (%s)" % a1["plays"][:2])
            # 로비에 머무는 동안 대기해도 아무것도 시작되지 않는다 (idle 최소 간격 7초는 라이브 검증에서 10초 대기로 확인)
            pgac.wait_for_timeout(2000)
            a2 = pgac.evaluate(AC_JS)
            ok(a2["lobby"] and a2["plays"] == [] and not a2["castPlaying"] and a2["idle"]["scheduled"] is False and a2["idle"]["fired"] == 0 and a2["turnLiveHidden"] and a2["resLiveHidden"],
               "로비 대기 — 해설 자막 0 · 오디오 재생 0건 · idle 예약/발동 0 (%s)" % a2["plays"][:2])
            ac_direct = pgac.evaluate("() => ({ hover: BANPICK.cast.hover('Aatrox'), idle: BANPICK.cast.idleFire(), say: BANPICK.cast.trigger('open'), playing: BANPICK.cast.playing() })")
            ok(ac_direct == {"hover": False, "idle": False, "say": False, "playing": False}, "로비 — hover·idle·open 직접 호출도 모두 차단 (%s)" % ac_direct)
            # 혼자 연습 시작 → 그 시점부터 해설·BGM·타이머 정상 가동 (이 절은 노밴룰 아닌 표준 시작 검증)
            pgac.click('#lbNoban .lb-opt[data-lbnoban="off"]'); pgac.wait_for_timeout(100)
            pgac.click("#lobbyStart")
            ok(cast_wait(pgac, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2500), "혼자 연습 시작 → 해설 재생 시작")
            pgac.wait_for_timeout(200)
            a3 = pgac.evaluate(AC_JS)
            ok(not a3["lobby"] and a3["live"] and a3["castPlaying"] and a3["curId"] and re.match(r"^(ari|hee|gyeoul)_open_0[12]$", a3["curId"]) and not a3["castPaused"],
               "밴픽 시작 — 로비 닫힘 · open 멘트 재생 (%s)" % a3["curId"])
            ok(a3["bgmPlaying"] and not a3["bgmPaused"] and a3["bgmBarPlaying"], "밴픽 시작 — BGM 자동 재생 (기본 ON)")
            ok(a3["timer"]["running"] and a3["timer"]["remain"] > 20, "밴픽 시작 — 타이머 가동 (%.1fs)" % a3["timer"]["remain"])
            ok(len(a3["plays"]) >= 2 and any("bgm_" in u for u in a3["plays"]) and any("assets/banpick/voice/" in u for u in a3["plays"]),
               "밴픽 시작 — 실제 play() 호출 BGM 1 + 해설 1 (%s)" % [u.rsplit("/", 1)[-1] for u in a3["plays"]])
            ok(a3["lsBgm"] is None and a3["lsCast"] is None, "첫 시작 자동 재생은 기본값 유지 — 저장값 임의 기록 0")
            # 방 만들기(로비)로 돌아가면 즉시 정지 — 해설·BGM·타이머·idle 예약 모두
            pgac.click("#roomBtn")
            pgac.wait_for_timeout(350)
            a4 = pgac.evaluate(AC_JS)
            ok(a4["lobby"] and not a4["live"] and not a4["castPlaying"] and a4["curId"] is None and a4["castPaused"],
               "로비로 돌아감 — 재생 중이던 해설 즉시 정지 (%s)" % a4["curId"])
            ok(not a4["bgmPlaying"] and a4["bgmPaused"] and not a4["timer"]["running"] and a4["timer"]["remain"] < 30 and a4["idle"]["scheduled"] is False,
               "로비로 돌아감 — BGM 일시정지 · 타이머 정지(%.1fs) · idle 예약 취소 (%s)" % (a4["timer"]["remain"], a4["idle"]["scheduled"]))
            ok(a4["lsBgm"] is None and a4["lsCast"] is None, "로비 복귀 정지는 설정 변경 아님 — sqgg_bp_bgm/sqgg_bp_cast 저장값 그대로 (%s / %s)" % (a4["lsBgm"], a4["lsCast"]))
            n4 = len(a4["plays"])
            pgac.wait_for_timeout(600)
            a5 = pgac.evaluate(AC_JS)
            ok(len(a5["plays"]) == n4 and not a5["castPlaying"] and not a5["bgmPlaying"] and a5["idle"]["scheduled"] is False,
               "로비에 머무는 동안 추가 재생 0건 (%d→%d)" % (n4, len(a5["plays"])))
            # 이어서 진행 → 밴픽 재개 (해설·BGM·타이머 복귀)
            pgac.click("#lobbyResume")
            ok(cast_wait(pgac, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 2500), "이어서 진행 → 해설 재개")
            pgac.wait_for_timeout(150)
            a6 = pgac.evaluate(AC_JS)
            ok(not a6["lobby"] and a6["live"] and a6["castPlaying"] and a6["cur"] and a6["cur"]["cue"] in ("open", "ban1") and not a6["castPaused"],
               "이어서 진행 — 현재 턴 멘트로 해설 재개 (%s)" % (a6["cur"] or {}).get("id"))
            ok(a6["bgmPlaying"] and not a6["bgmPaused"] and a6["timer"]["running"], "이어서 진행 — BGM·타이머 복귀")
            ok(len([e for e in ac_errs if e]) == 0, "AC-1 로비 가드 경로 콘솔 오류 0 %s" % ac_errs[:2])
            pgac.close(); c_ac.close()

            # AC-2 온라인 방 — 방 생성 직후(로비)·방장 시작 전 초대 화면은 조용, started:true 뒤 가동
            API_INIT = AC_INIT + "window.BANPICK_API_URL = location.origin + '/__bp';"
            DC_H = "localStorage.setItem('sgg_dc', JSON.stringify({id:'u-h', name:'건빡', token:'tok', exp:Date.now()+86400000}));"
            DC_R = "localStorage.setItem('sgg_dc', JSON.stringify({id:'u-r', name:'태웅', token:'tok', exp:Date.now()+86400000}));"
            ac_h = new_ctx(b, viewport={"width": 1600, "height": 900}); ac_h.add_init_script(API_INIT + DC_H)
            ac_r = new_ctx(b, viewport={"width": 1600, "height": 900}); ac_r.add_init_script(API_INIT + DC_R)
            pgh = ac_h.new_page(); pgr = ac_r.new_page()
            oh_errs, or_errs = [], []
            pgh.on("pageerror", lambda e: oh_errs.append("pageerror: " + str(e))[:200])
            pgh.on("console", lambda m: oh_errs.append("console: " + m.text) if m.type == "error" else None)
            pgr.on("pageerror", lambda e: or_errs.append("pageerror: " + str(e))[:200])
            pgr.on("console", lambda m: or_errs.append("console: " + m.text) if m.type == "error" else None)
            pgh.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgh.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgh.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgh.wait_for_timeout(200)
            pgh.click('#lbNoban .lb-opt[data-lbnoban="off"]'); pgh.wait_for_timeout(100)   # AC-2 는 노밴 선언 단계가 아닌 표준 시작(open 해설·타이머) 검증
            pgh.click("#onlineCreateBtn")
            pgh.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            red_link = pgh.evaluate("() => document.querySelector('#linkRed').value")
            pgh.wait_for_timeout(500)
            h0 = pgh.evaluate(AC_JS)
            ok(h0["lobby"] and h0["plays"] == [] and not h0["castPlaying"] and not h0["bgmPlaying"] and not h0["timer"]["running"],
               "온라인 방 만들기 직후(아직 로비) — 해설·BGM·타이머 0건")
            pgr.goto(red_link, wait_until="domcontentloaded", timeout=60000)
            pgr.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgr.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgr.wait_for_timeout(900)     # 폴링 2회 가량 — started:false 응답
            r0 = pgr.evaluate(AC_JS)
            ok(not r0["lobby"] and not r0["live"] and not r0["netStarted"], "초대 링크 입장 — 방장 시작 전(started:false)에는 밴픽 화면 가동 전")
            ok(r0["plays"] == [] and not r0["castPlaying"] and not r0["bgmPlaying"] and not r0["timer"]["running"] and r0["idle"]["scheduled"] is False,
               "방 생성 직후(방장 시작 전) 초대 화면 — 해설·BGM·타이머·idle 재생 0건")
            pgr.keyboard.press("a"); pgr.wait_for_timeout(450)
            r1 = pgr.evaluate(AC_JS)
            ok(r1["plays"] == [] and not r1["castPlaying"] and not r1["bgmPlaying"] and not r1["timer"]["running"], "초대 화면 제스처 뒤에도 재생 0건 (방장 시작 전)")
            # 방장이 이 화면에서 블루팀으로 시작 → 준비 게이트(양 팀 준비 전에는 조용) → 양 팀 준비 완료 뒤 started:true → 양쪽 가동
            pgh.click("#onlineEnterBlue"); pgh.wait_for_timeout(700)
            pre_ready = pgh.evaluate(AC_JS)
            ok(pre_ready["plays"] == [] and not pre_ready["castPlaying"] and not pre_ready["live"] and pgh.evaluate("() => BANPICK.net.readyGateOpen() && document.querySelector('#readyBtn').hidden === false"),
               "블루 팀장으로 입장 — 준비 게이트가 뜨고 양 팀 준비 전에는 해설·BGM·타이머 0건 (%s)" % pre_ready["plays"][:1])
            pgh.click("#readyBtn"); pgh.wait_for_timeout(450)
            pgh_after = pgh.evaluate(AC_JS)
            ok(pgh_after["plays"] == [] and not pgh_after["castPlaying"] and not pgh_after["live"] and pgh.evaluate("() => BANPICK.net.state().blueReady && !BANPICK.net.state().started"),
               "블루만 준비 — 아직 시작 안 됨(레드 준비 대기) · 재생 0건")
            pgr.wait_for_timeout(900)
            cast_wait(pgh, "() => BANPICK.net.state().redCaptain === '태웅'", 4000)
            pgr.click("#readyBtn")
            pgr.wait_for_timeout(300)
            cast_wait(pgh, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            cast_wait(pgr, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            rps_quick(pgh, pgr)   # 양 팀장 입장 — 가위바위보(블루 승 → 블루 유지)
            ok(cast_wait(pgh, "() => BANPICK.cast.playing() && !!BANPICK.cast.current()", 4000), "양 팀 준비 완료 + 가위바위보 종료(레드 준비 클릭) → 방장 화면 해설 재생 시작")
            ok(cast_wait(pgr, "() => BANPICK.view.live() && (BANPICK.cast.playing() || BANPICK.cast.armed())", 4000), "초대 화면도 started:true 수신 → 밴픽 화면 가동")
            pgh.wait_for_timeout(250); pgr.wait_for_timeout(250)
            h1 = pgh.evaluate(AC_JS); r2 = pgr.evaluate(AC_JS)
            ok(h1["live"] and h1["castPlaying"] and not h1["castPaused"] and h1["bgmPlaying"] and not h1["bgmPaused"] and h1["timer"]["running"] and h1["curId"] and "_open_" in h1["curId"],
               "방장 화면 — open 해설 + BGM + 타이머 가동 (%s)" % h1["curId"])
            ok(r2["netStarted"] and r2["live"] and ((r2["castPlaying"] and not r2["castPaused"] and r2["curId"] and "_open_" in r2["curId"]) or (r2["armed"] and r2["blocked"])) and r2["timer"]["running"],
               "초대 화면 — started:true 뒤 open 해설·타이머 가동 (%s · armed %s)" % (r2["curId"], r2["armed"]))
            ok(len([e for e in oh_errs if e]) == 0 and len([e for e in or_errs if e and "403" not in e]) == 0,
               "AC-2 온라인 방 가드 콘솔 오류 0 — 차례 아닌 초대 화면의 상태 푸시 403 은 서버 규칙대로 거절 %s %s" % (oh_errs[:1], [e for e in or_errs if "403" not in e][:1]))
            pgh.close(); pgr.close(); ac_h.close(); ac_r.close()

            # ── AD 진행 중인 밴픽 목록 — 로비에서 코드/링크 없이 [관전하기] 1클릭 진입 ──
            print("[AD] 진행 중인 밴픽 목록 — 빈 상태 · 방 생성 자동 노출 · 1클릭 관전 · 로비 무음 · 390")
            QuietHandler.bp_api["rooms"].clear()
            QuietHandler.bp_api["seq"] = 0
            QuietHandler.bp_api["listCalls"] = 0
            QuietHandler.bp_api["failList"] = False
            LR_INIT = AC_INIT + " window.BANPICK_API_URL = location.origin + '/__bp';"
            LR_JS = """() => { const a = BANPICK.bgm.audio(), ca = BANPICK.cast.audio(); return {
              lobby: BANPICK.lobby.isOpen(), live: BANPICK.view.live(), netStarted: BANPICK.view.netStarted(),
              castPlaying: BANPICK.cast.playing(), bgmPlaying: BANPICK.bgm.playing(), timer: BANPICK.timer.state(),
              idle: BANPICK.cast.idleState(), plays: window.__plays.slice(), rooms: BANPICK.lobby.rooms() }; }"""

            # AD-1 빈 목록 — 기본 진입 로비 · 안내 문구 · 새로고침 버튼 · 폴링 · 무음
            c_lh = b.new_context(viewport={"width": 1600, "height": 900}); c_lh.add_init_script(LR_INIT + DC_H)
            pglh = c_lh.new_page(); lh_errs = []
            pglh.on("pageerror", lambda e: lh_errs.append("pageerror: " + str(e))[:200])
            pglh.on("console", lambda m: lh_errs.append("console: " + m.text) if m.type == "error" else None)
            pglh.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pglh.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pglh.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pglh.wait_for_function("() => BANPICK.lobby.rooms().loaded", timeout=6000)
            pglh.wait_for_timeout(300)
            ad0 = pglh.evaluate(LR_JS)
            ad0d = pglh.evaluate("""() => ({ empty: (document.querySelector('#liveRoomsEmpty') || {}).textContent || '', title: document.querySelector('#liveRoomsTitle').textContent,
              refresh: (document.querySelector('#liveRoomsRefresh') || {}).textContent || '', cards: document.querySelectorAll('.lr-card').length,
              pubBtn: !!document.querySelector('#lbPublicBtn'), pubTxt: (document.querySelector('#lbPublicBtn') || {}).textContent || '' })""")
            ok(ad0["lobby"] and ad0d["title"] == "진행 중인 밴픽" and ad0d["cards"] == 0 and ad0d["empty"].strip() == "지금 진행 중인 밴픽이 없어요" and ad0d["refresh"].strip() == "새로고침",
               "빈 목록 — '진행 중인 밴픽' 섹션 · '지금 진행 중인 밴픽이 없어요' 안내 · 새로고침 버튼")
            ok(ad0d["pubBtn"] is False, "방 만들기 — 공개/비공개 선택 UI(#lbPublicBtn) 삭제")
            ok(ad0["rooms"]["polling"] is True and ad0["rooms"]["pollMs"] == 12000 and QuietHandler.bp_api["listCalls"] >= 1,
               "로비에서만 목록 폴링 시작 — 12초 간격 · 열자마자 1회 조회 (%d회)" % QuietHandler.bp_api["listCalls"])
            ok(ad0["plays"] == [] and not ad0["castPlaying"] and not ad0["bgmPlaying"] and not ad0["timer"]["running"] and ad0["idle"]["scheduled"] is False,
               "로비 — 목록이 떠도 해설·BGM·타이머·idle 0건 (무음 유지)")
            pglh.click("#liveRoomsRefresh"); pglh.wait_for_timeout(500)
            ad0b = pglh.evaluate(LR_JS)
            ok(ad0b["plays"] == [] and not ad0b["castPlaying"] and not ad0b["bgmPlaying"] and not ad0b["timer"]["running"] and QuietHandler.bp_api["listCalls"] >= 2,
               "새로고침 클릭(제스처) — 목록 재조회 %d회 · 로비 무음 유지" % QuietHandler.bp_api["listCalls"])
            ok(no_overflow(pglh) and len([e for e in lh_errs if e]) == 0, "1600 로비 가로 넘침 0 · 콘솔 오류 0 %s" % lh_errs[:2])

            # AD-2 방 생성 → 목록 자동 노출 → 항상 공개 → 시작하면 LIVE
            adp = pglh.evaluate("() => ({ pub: !!document.querySelector('#lbPublicBtn'), api: BANPICK.lobby.publicOn() })")
            ok(adp == {"pub": False, "api": True}, "방 만들기 — 공개 토글 UI 없음 · 내부는 항상 공개(publicOn=true) %s" % adp)
            pglh.click('#lbNoban .lb-opt[data-lbnoban="off"]'); pglh.wait_for_timeout(100)   # 이 절은 노밴 공개 단계가 아닌 표준 밴픽 차례 표시 검증
            pglh.evaluate("() => { BANPICK.state().teams.blue.name = 'T1'; BANPICK.state().teams.red.name = 'GEN'; }")
            pglh.click("#onlineCreateBtn")
            pglh.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            pglh.wait_for_function("() => BANPICK.lobby.rooms().rooms.length === 1", timeout=6000)
            pglh.wait_for_timeout(200)
            LR_CARD_JS = """() => { const c = document.querySelector('.lr-card'); if (!c) return null; return { code: c.dataset.code,
              badge: c.querySelector('.lr-badge').textContent.trim(), blue: c.querySelector('.lr-teams .blue').textContent, red: c.querySelector('.lr-teams .red').textContent,
              phase: c.querySelector('.lr-phase').textContent, go: c.querySelector('[data-watch]').textContent } }"""
            lr1 = pglh.evaluate(LR_CARD_JS)
            ok(lr1 and lr1["badge"] == "대기" and lr1["blue"] == "건빡 팀" and lr1["red"] == "GEN 팀" and lr1["phase"].startswith("시작 대기") and "준비 0/2" in lr1["phase"] and lr1["go"] == "관전하기",
               "방 생성 → 로비 라이브 목록에 자동 노출 (대기 · 건빡 팀(디스코드 팀장명) VS GEN 팀 · 시작 대기 · 준비 0/2 · 관전하기 버튼) %s" % lr1)
            code1 = (lr1 or {}).get("code", "")
            mk = QuietHandler.bp_api["rooms"].get(code1) or {}
            ok(mk.get("isPublic") is True and mk.get("blueName") == "T1" and mk.get("redName") == "GEN", "생성 요청에 public:true · blueName:T1 · redName:GEN 포함")
            lr_api = json.loads(urllib.request.urlopen(base + "/__bp/banpick/rooms").read().decode("utf-8"))
            ok(len(lr_api.get("rooms") or []) == 1
               and all(set(z.keys()) == {"code", "title", "blueName", "redName", "blueCaptain", "redCaptain", "swapped", "readyCount", "started", "phase", "ti", "kind", "side", "updatedAt", "createdAt"} for z in lr_api["rooms"])
               and all(t not in json.dumps(lr_api) for t in (mk.get("hostKey") or "x", mk.get("blueKey") or "x", mk.get("redKey") or "x", "Key\"", "Hash\"", "\"enc\"")),
               "목록 API 응답 — 화이트리스트 필드만 · 팀장 키/해시/enc 미노출")
            # 공개 선택지 없음 — 두 번째 방도 항상 공개로 생성
            pglh.click("#onlineCreateBtn"); pglh.wait_for_timeout(900)
            all_rooms = list(QuietHandler.bp_api["rooms"].values())
            ok(len(all_rooms) == 2 and all(r.get("isPublic", True) for r in all_rooms),
               "방 2개 모두 public:true 로 생성 (비공개 토글 UI 없음 — 항상 공개)")
            live_code = pglh.evaluate("() => (document.querySelector('#linkWatch') || {}).value || ''").split("room=")[-1].split("&")[0]
            # 이 화면에서 블루팀으로 시작 → 준비 게이트 → 양 팀 준비 완료 → started:true → LIVE
            pglh.click("#onlineEnterBlue")
            pglh.wait_for_timeout(500)
            ok(pglh.evaluate("() => BANPICK.net.readyGateOpen() && !BANPICK.net.state().started"), "방장 블루 입장 — 준비 게이트 표시(아직 started 아님)")
            pglh.click("#readyBtn"); pglh.wait_for_timeout(400)
            ok(pglh.evaluate("() => BANPICK.net.state().blueReady && !BANPICK.net.state().started && BANPICK.net.readyGateOpen()"), "블루만 준비 — started 아님 · 게이트 유지")
            # 레드 팀장이 준비를 누른 것처럼 방 API 로 레드 ready 전송(이 창에는 레드 화면이 없음)
            _rroom = QuietHandler.bp_api["rooms"].get(live_code) or {}
            req_rd = urllib.request.Request(base + "/__bp/banpick/room/" + live_code + "/ready", data=json.dumps({"key": _rroom.get("redKey"), "ready": True}).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            rd_res = json.loads(urllib.request.urlopen(req_rd).read().decode("utf-8"))
            ok(rd_res.get("ok") and rd_res.get("redReady") is True and rd_res.get("started") is True, "레드 팀장 준비(API) → 양 팀 ready · started true")
            pglh.wait_for_function("() => BANPICK.view.netStarted()", timeout=6000)
            pglh.wait_for_timeout(350)   # 시작 직후 차례 메타 푸시(kind/side)가 방에 올라갈 때까지
            ok(pglh.evaluate("() => !BANPICK.lobby.isOpen() && !BANPICK.lobby.rooms().polling"), "방 시작(블루) — 로비 닫힘 · 목록 폴링 중지")
            pglh.click("#roomBtn")
            pglh.wait_for_function("() => BANPICK.lobby.isOpen() && BANPICK.lobby.rooms().rooms.length === 2", timeout=6000)
            pglh.wait_for_function("() => document.querySelectorAll('.lr-card.live').length === 1", timeout=5000)
            lr2 = pglh.evaluate("""() => { const c = document.querySelector('.lr-card.live'); return { code: c.dataset.code, badge: c.querySelector('.lr-badge').textContent.trim(),
              phase: c.querySelector('.lr-phase').textContent, wait: document.querySelectorAll('.lr-card:not(.live) .lr-badge.wait').length }; }""")
            ok(lr2["badge"] == "LIVE" and lr2["phase"] == "1페이즈 밴 · 블루 차례" and lr2["code"] == live_code and lr2["wait"] == 1,
               "시작된 방 — LIVE 배지 · 1페이즈 밴 · 블루 차례 %s / 시작 전 방은 대기 배지" % lr2)
            code1 = live_code

            # AD-3 다른 창(관전자) — 코드 입력 없이 [관전하기] 1클릭 진입 · 팀장 키 비노출 · 로비 무음
            c_lv = b.new_context(viewport={"width": 1600, "height": 900}); c_lv.add_init_script(LR_INIT)
            pglv = c_lv.new_page(); lv_errs = []
            pglv.on("pageerror", lambda e: lv_errs.append("pageerror: " + str(e))[:200])
            pglv.on("console", lambda m: lv_errs.append("console: " + m.text) if m.type == "error" else None)
            pglv.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pglv.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pglv.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pglv.wait_for_function("() => BANPICK.lobby.rooms().loaded", timeout=6000)
            pglv.wait_for_timeout(300)
            v0 = pglv.evaluate(LR_JS)
            lv1 = pglv.evaluate("""() => { const cs = [...document.querySelectorAll('.lr-card')]; const c = document.querySelector('.lr-card.live'); if (!c) return null; return { cards: cs.length,
              badge: c.querySelector('.lr-badge').textContent.trim(), blue: c.querySelector('.lr-teams .blue').textContent, red: c.querySelector('.lr-teams .red').textContent,
              phase: c.querySelector('.lr-phase').textContent, go: c.querySelector('[data-watch]').textContent, code: c.dataset.code }; }""")
            ok(v0["lobby"] and lv1 and lv1["cards"] == 2 and lv1["badge"] == "LIVE" and lv1["blue"] == "건빡 팀" and lv1["red"] == "GEN 팀" and lv1["phase"] == "1페이즈 밴 · 블루 차례" and lv1["go"] == "관전하기" and lv1["code"] == code1,
               "다른 창 로비 — 진행 중인 방이 LIVE 카드로 뜬다 (건빡 팀 VS GEN 팀 · 1페이즈 밴 · 블루 차례 · 관전하기) %s" % lv1)
            ok(v0["plays"] == [] and not v0["castPlaying"] and not v0["bgmPlaying"] and not v0["timer"]["running"] and v0["idle"]["scheduled"] is False,
               "관전자 로비 — 목록이 떠도 해설·BGM·타이머·idle 0건")
            pglv.click("#liveRoomsRefresh"); pglv.wait_for_timeout(500)
            v0b = pglv.evaluate(LR_JS)
            ok(v0b["plays"] == [] and not v0b["castPlaying"] and not v0b["bgmPlaying"] and not v0b["timer"]["running"], "목록 새로고침(제스처) 뒤에도 로비 무음 유지")
            pglv.click(".lr-card.live [data-watch]")
            pglv.wait_for_function("() => BANPICK.net.state().code === '%s'" % code1, timeout=6000)
            pglv.wait_for_function("() => BANPICK.view.live() && BANPICK.view.netStarted()", timeout=6000)
            pglv.wait_for_timeout(300)
            v1 = pglv.evaluate("""() => ({ lobby: BANPICK.lobby.isOpen(), net: BANPICK.net.state(), chip: document.querySelector('#netChip').textContent, url: location.href,
              poll: BANPICK.lobby.rooms().polling, live: BANPICK.view.live(), started: BANPICK.view.netStarted(),
              lobbyBtnVisible: !!document.querySelector('#onlineEnterBlue').offsetParent,
              blueName: BANPICK.state().teams.blue.name, redName: BANPICK.state().teams.red.name })""")
            page_text = pglv.evaluate("() => location.href + ' ' + document.documentElement.outerHTML")
            ok(all((mk.get(k) or "zz") not in page_text for k in ("hostKey", "blueKey", "redKey")), "관전 화면 — 주소·DOM 어디에도 팀장 키(host/blue/red) 없음")
            ok(v1["net"]["role"] == "watch" and v1["net"]["code"] == code1 and ("room=" + code1) in v1["url"] and "role=watch" in v1["url"] and "key=" not in v1["url"] and "관전" in v1["chip"],
               "관전하기 1클릭 — ?room=CODE&role=watch 관전 모드 진입 (코드 입력·팀장 키 없음 · %s)" % v1["chip"])
            ok(not v1["lobby"] and v1["poll"] is False and v1["live"] and v1["started"] and v1["blueName"] == "T1" and v1["redName"] == "GEN" and not v1["lobbyBtnVisible"],
               "관전 진입 — 로비 닫힘 · 폴링 중지 · 방 상태 동기화(T1/GEN) · 팀장 버튼 비노출")
            pglv.evaluate("() => window.BANPICK.cutin.close()")
            pglv.click("#champGrid .champ[data-champ='Ahri']")
            pglv.wait_for_timeout(300)
            v2 = pglv.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(v2["pending"] is None and "관전" in v2["toast"], "관전 모드 — 읽기 전용(챔피언 선택 불가 · '%s')" % v2["toast"])
            ok(len([e for e in lv_errs if e]) == 0, "관전 경로 콘솔 오류 0 %s" % lv_errs[:2])
            pglv.close(); c_lv.close()

            # AD-4 목록 API 실패 — 조용한 안내 · 새로고침으로 복귀 · 해설 재생 0
            pglh.click("#lobbyResume"); pglh.wait_for_timeout(250)
            ok(not pglh.evaluate("() => BANPICK.lobby.isOpen()") and not pglh.evaluate("() => BANPICK.lobby.rooms().polling"), "로비를 닫으면 목록 폴링 중지")
            pglh.click("#roomBtn"); pglh.wait_for_function("() => BANPICK.lobby.isOpen() && BANPICK.lobby.rooms().loaded", timeout=5000)
            QuietHandler.bp_api["failList"] = True
            pglh.click("#liveRoomsRefresh"); pglh.wait_for_timeout(500)
            err_txt = pglh.evaluate("() => (document.querySelector('#liveRoomsError') || document.querySelector('#liveRoomsEmpty') || {}).textContent || ''")
            ok("불러오지 못했" in err_txt and len([e for e in lh_errs if e and "500" not in e]) == 0, "목록 API 실패 — 조용한 안내 문구 · 기존 목록은 유지 (%s)" % err_txt)
            QuietHandler.bp_api["failList"] = False
            pglh.click("#liveRoomsRefresh"); pglh.wait_for_function("() => document.querySelectorAll('.lr-card').length === 2 && !document.querySelector('#liveRoomsError')", timeout=5000)
            ok(pglh.evaluate("() => document.querySelectorAll('.lr-card .lr-badge.live').length === 1"), "새로고침 — 목록 정상 복귀")
            pglh.close(); c_lh.close()

            # AD-5 모바일 390 — 라이브 목록 카드 가로 넘침 0
            c_lm = b.new_context(viewport={"width": 390, "height": 844}); c_lm.add_init_script(LR_INIT)
            pglm = c_lm.new_page(); lm_errs = []
            pglm.on("pageerror", lambda e: lm_errs.append("pageerror: " + str(e))[:200])
            pglm.on("console", lambda m: lm_errs.append("console: " + m.text) if m.type == "error" else None)
            pglm.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pglm.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pglm.wait_for_function("() => BANPICK.lobby.rooms().loaded && document.querySelectorAll('.lr-card.live').length === 1", timeout=6000)
            pglm.wait_for_timeout(300)
            ad_m = pglm.evaluate("""() => { const c = document.querySelector('.lr-card.live').getBoundingClientRect(), g = document.querySelector('.lr-card.live .lr-go').getBoundingClientRect();
              return { sw: document.documentElement.scrollWidth, iw: window.innerWidth, left: c.left, right: c.right, w: c.width, gh: g.height, gw: g.width, gy: g.top, badge: document.querySelector('.lr-card.live .lr-badge').textContent.trim(), n: document.querySelectorAll('.lr-card').length }; }""")
            ok(ad_m["sw"] <= ad_m["iw"] + 1 and ad_m["left"] >= 0 and ad_m["right"] <= ad_m["iw"] + 1 and ad_m["gh"] >= 30 and ad_m["gw"] >= 60 and ad_m["badge"] == "LIVE" and ad_m["n"] == 2,
               "390 라이브 목록 — 카드·관전하기 버튼 화면 안 · 가로 넘침 0 (SW %d / IW %d · 카드 %.0f~%.0f)" % (ad_m["sw"], ad_m["iw"], ad_m["left"], ad_m["right"]))
            shot(pglm, "ad_live_rooms_390.png")
            ok(len([e for e in lm_errs if e]) == 0, "390 콘솔 오류 0 %s" % lm_errs[:2])
            pglm.close(); c_lm.close()

            # ── AE 팀장 닉네임 · 온라인 진영 스왑(권한·픽 순서까지) · 준비 초기화 · 21:9/7열/명패/템포 회귀 ──
            print("[AE] 팀장 닉네임 · 온라인 진영 스왑 · 준비 초기화 · 21:9·7열·명패·템포 회귀")
            QuietHandler.bp_api["rooms"].clear()
            QuietHandler.bp_api["seq"] = 0
            QuietHandler.bp_api["listCalls"] = 0
            c_ae1 = nl_ctx(extra=DC_BLUE); pgae1 = c_ae1.new_page(); ae1_errs = []
            pgae1.on("pageerror", lambda e: ae1_errs.append("pageerror: " + str(e))[:200])
            pgae1.on("console", lambda m: ae1_errs.append("console: " + m.text) if m.type == "error" else None)
            pgae1.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgae1.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgae1.wait_for_function("() => BANPICK.lobby.rooms().loaded", timeout=6000)
            pgae1.wait_for_timeout(200)
            pgae1.click('#lbNoban .lb-opt[data-lbnoban="off"]'); pgae1.wait_for_timeout(100)   # AE 는 표준 밴픽 차례·권한·스왑 검증
            caps_ui = pgae1.evaluate("() => ({ b: !!document.querySelector('#lbBlueCaptain'), r: !!document.querySelector('#lbRedCaptain'), state: document.querySelector('#lbDcState').textContent, out: document.querySelector('#dcLogoutBtn').hidden })")
            ok((not caps_ui["b"]) and (not caps_ui["r"]) and "건빡" in caps_ui["state"] and caps_ui["out"] is False,
               "팀장 닉네임 수동 입력란 제거 — 디스코드 로그인 닉네임(건빡)이 로비에 표시되고 그대로 팀장 이름이 된다 (%s)" % caps_ui["state"])
            pgae1.click("#onlineCreateBtn")
            pgae1.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            pgae1.wait_for_function("() => BANPICK.lobby.rooms().rooms.length === 1", timeout=6000)
            pgae1.wait_for_timeout(250)
            code_ae = pgae1.evaluate("() => (document.querySelector('#linkWatch').value.split('room=')[1] || '').split('&')[0]")
            mk_ae = QuietHandler.bp_api["rooms"].get(code_ae) or {}
            ok(mk_ae.get("blueCaptain") == "건빡" and mk_ae.get("redCaptain") == "", "방 생성 요청에 로그인 닉네임 blueCaptain:건빡 포함 · 레드 팀장은 입장할 때 채워짐 (%s / %r)" % (mk_ae.get("blueCaptain"), mk_ae.get("redCaptain")))
            lr_ae = pgae1.evaluate("""() => { const c = document.querySelector('.lr-card'); if (!c) return null; return { blue: c.querySelector('.lr-teams .blue').textContent, red: c.querySelector('.lr-teams .red').textContent, phase: c.querySelector('.lr-phase').textContent, badge: c.querySelector('.lr-badge').textContent.trim() }; }""")
            ok(lr_ae and lr_ae["blue"] == "건빡 팀" and lr_ae["red"] == "레드팀" and " 준비 0/2" in lr_ae["phase"] and lr_ae["badge"] == "대기",
               "라이브 방 목록 카드 — 레드 입장 전: '건빡 팀 VS 레드팀' · 준비 0/2 표시 (%s)" % lr_ae)
            red_link_ae = pgae1.evaluate("() => document.querySelector('#linkRed').value")
            watch_link_ae = pgae1.evaluate("() => document.querySelector('#linkWatch').value")
            # 레드 팀장(디스코드 로그인 태웅)이 초대 링크로 입장하면 내 닉네임이 레드 팀장 이름으로 자동 등록된다
            c_ae2 = nl_ctx(extra=DC_RED); pgae2 = c_ae2.new_page(); ae2_errs = []
            pgae2.on("pageerror", lambda e: ae2_errs.append("pageerror: " + str(e))[:200])
            pgae2.on("console", lambda m: ae2_errs.append("console: " + m.text) if m.type == "error" else None)
            pgae1.click("#onlineEnterBlue"); pgae1.wait_for_timeout(600)
            pgae2.goto(red_link_ae, wait_until="domcontentloaded", timeout=60000)
            pgae2.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            ok(cast_wait(pgae1, "() => BANPICK.net.state().redCaptain === '태웅'", 5000), "레드 팀장 입장 — 링크를 연 화면의 디스코드 닉네임(태웅)이 레드 팀장 이름으로 자동 등록")
            pgae1.wait_for_timeout(250)
            mk_ae = QuietHandler.bp_api["rooms"].get(code_ae) or {}
            api_ae1 = json.loads(urllib.request.urlopen(base + "/__bp/banpick/rooms").read().decode("utf-8"))
            zn_ae = ([z for z in api_ae1.get("rooms") or [] if z["code"] == code_ae] or [{}])[0]
            ok(zn_ae.get("blueCaptain") == "건빡" and zn_ae.get("redCaptain") == "태웅" and zn_ae.get("title") == "건빡 vs 태웅",
               "레드 입장 뒤 목록 — 팀장 팀 이름 '건빡 vs 태웅' (%s)" % zn_ae.get("title"))
            ok(pgae1.evaluate("() => BANPICK.net.state().role") == "blue" and pgae2.evaluate("() => BANPICK.net.state().role") == "red"
               and pgae1.evaluate("() => BANPICK.net.readyGateOpen()") and pgae2.evaluate("() => BANPICK.net.readyGateOpen()"),
               "온라인 방 입장 — 양 팀장 모두 준비 게이트 표시(블루 role/blue · 레드 role/red)")
            api_ae = json.loads(urllib.request.urlopen(base + "/__bp/banpick/rooms").read().decode("utf-8"))
            zae = ([z for z in api_ae.get("rooms") or [] if z["code"] == code_ae] or [{}])[0]
            ok(set(zae.keys()) == {"code", "title", "blueName", "redName", "blueCaptain", "redCaptain", "swapped", "readyCount", "started", "phase", "ti", "kind", "side", "updatedAt", "createdAt"}
               and zae.get("blueCaptain") == "건빡" and zae.get("redCaptain") == "태웅" and zae.get("title") == "건빡 vs 태웅"
               and all(t not in json.dumps(api_ae) for t in (mk_ae.get("hostKey") or "x", mk_ae.get("blueKey") or "x", mk_ae.get("redKey") or "x", "Key\"", "Hash\"", "\"enc\"")),
               "목록 API — 팀장 닉네임·readyCount·swapped 포함 · 토큰/해시/enc 미노출 (%s)" % zae.get("title"))

            pgae1.click("#readyBtn"); pgae1.wait_for_timeout(350)
            pgae2.wait_for_timeout(800)
            ok(pgae1.evaluate("() => BANPICK.net.state().blueReady && !BANPICK.net.state().started") and pgae2.evaluate("() => BANPICK.net.state().blueReady && !BANPICK.net.state().started && BANPICK.net.readyGateOpen()"),
               "블루만 준비 — 양쪽 화면 모두 시작 전(레드 준비 대기) · 게이트 유지")
            pgae2.click("#readyBtn"); pgae2.wait_for_timeout(300)
            cast_wait(pgae1, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            cast_wait(pgae2, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            rps_quick(pgae1, pgae2)   # 양 팀장 입장 — 가위바위보(블루 승 → 블루 유지) 후 시작
            pgae1.wait_for_timeout(300)
            t_ae0 = pgae1.evaluate("() => ({ turn: document.querySelector('#app').dataset.turn, cap: document.querySelector('#turnCap').textContent, bn: BANPICK.state().teams.blue.name, rn: BANPICK.state().teams.red.name, bc: BANPICK.net.state().blueCaptain, rc: BANPICK.net.state().redCaptain })")
            ok(t_ae0["turn"] == "blue" and "BLUE" in t_ae0["cap"] and t_ae0["bn"] == "블루팀" and t_ae0["rn"] == "레드팀" and t_ae0["bc"] == "건빡" and t_ae0["rc"] == "태웅",
               "양 팀 준비 완료 → 시작 · 첫 턴은 블루(건빡) 1밴 차례 (%s / %s)" % (t_ae0["turn"], t_ae0["cap"]))

            tn_ae0 = pgae1.evaluate("""() => ({ bl: BANPICK.teams.label('blue'), rd: BANPICK.teams.label('red'), hl: document.querySelector('#blueName').value, hr: document.querySelector('#redName').value,
              now: document.querySelector('#turnNow').textContent.trim(), cp: BANPICK.teams.closePayload(), tp: BANPICK.teams.turn('blue', 'ban', 'Ahri'), tpR: BANPICK.teams.turn('red', 'pick', 'Zed'),
              rth: document.querySelector('#resTeamHead').textContent })""")
            ok(tn_ae0["bl"] == "건빡 팀" and tn_ae0["rd"] == "태웅 팀" and tn_ae0["hl"] == "건빡 팀" and tn_ae0["hr"] == "태웅 팀" and "건빡 팀 1밴 차례" in tn_ae0["now"]
               and tn_ae0["cp"]["blueTeam"] == "건빡 팀" and tn_ae0["cp"]["redTeam"] == "태웅 팀"
               and tn_ae0["tp"]["team"] == "건빡 팀" and tn_ae0["tp"]["opponent"] == "태웅 팀" and tn_ae0["tpR"]["team"] == "태웅 팀" and tn_ae0["tpR"]["opponent"] == "건빡 팀",
               "팀 이름 = 팀장 닉네임 — 보드 헤더·턴 안내·해설 페이로드(turn: team/opponent)·마무리 페이로드 모두 '건빡 팀'/'태웅 팀' (%s / %s / %s)" % (tn_ae0["bl"], tn_ae0["now"], tn_ae0["tp"]["team"]))

            # 진영 스왑 (방장 = 블루 토큰 보유자 화면에서 클릭) — 서버가 토큰 진영·팀명·팀장명을 통째로 맞바꾼다
            pgae1.click("#swapBtn")
            pgae1.wait_for_timeout(600)
            sw_a = pgae1.evaluate("() => ({ net: BANPICK.net.state(), bn: BANPICK.state().teams.blue.name, rn: BANPICK.state().teams.red.name, gate: BANPICK.net.readyGateOpen(), turn: document.querySelector('#app').dataset.turn })")
            ok(sw_a["net"]["swapped"] is True and sw_a["net"]["role"] == "red" and sw_a["net"]["tokenRole"] == "blue"
               and sw_a["net"]["blueCaptain"] == "태웅" and sw_a["net"]["redCaptain"] == "건빡"
               and sw_a["bn"] == "레드팀" and sw_a["rn"] == "블루팀"
               and sw_a["net"]["blueReady"] is False and sw_a["net"]["redReady"] is False and sw_a["net"]["started"] is False and sw_a["gate"],
               "진영 스왑 — 서버 토큰 진영까지 교체: 기존 블루 팀장 → role red · 팀명/팀장명 맞바뀜 · 준비 초기화 + 게이트 재표시 (%s / %s)" % (sw_a["net"]["tokenRole"], {k: sw_a[k] for k in ("bn", "rn", "gate", "turn")}))
            pgae2.wait_for_timeout(1300)
            sw_b = pgae2.evaluate("() => ({ net: BANPICK.net.state(), bn: BANPICK.state().teams.blue.name, rn: BANPICK.state().teams.red.name, gate: BANPICK.net.readyGateOpen() })")
            ok(sw_b["net"]["swapped"] is True and sw_b["net"]["role"] == "blue" and sw_b["net"]["tokenRole"] == "red"
               and sw_b["net"]["blueCaptain"] == "태웅" and sw_b["net"]["redCaptain"] == "건빡" and sw_b["bn"] == "레드팀" and sw_b["rn"] == "블루팀" and sw_b["gate"],
               "상대(레드) 화면도 스왑 반영 — 기존 레드 팀장이 새 블루(role blue) · 같은 팀명/팀장명 · 준비 게이트 재표시 (%s)" % ({k: sw_b["net"][k] for k in ("role", "tokenRole", "swapped", "blueCaptain", "redCaptain", "blueReady", "redReady", "started")},))
            tn_sw = pgae1.evaluate("""() => ({ bl: BANPICK.teams.label('blue'), rd: BANPICK.teams.label('red'), hl: document.querySelector('#blueName').value, hr: document.querySelector('#redName').value,
              capB: BANPICK.teams.captain('blue'), capR: BANPICK.teams.captain('red'), cp: BANPICK.teams.closePayload(), tp: BANPICK.teams.turn('blue', 'ban', 'Ahri'),
              gateB: document.querySelector('#readyBlueName').textContent, gateR: document.querySelector('#readyRedName').textContent })""")
            ok(tn_sw["bl"] == "태웅 팀" and tn_sw["rd"] == "건빡 팀" and tn_sw["hl"] == "태웅 팀" and tn_sw["hr"] == "건빡 팀" and tn_sw["capB"] == "태웅" and tn_sw["capR"] == "건빡"
               and tn_sw["cp"]["blueTeam"] == "태웅 팀" and tn_sw["cp"]["redTeam"] == "건빡 팀" and tn_sw["tp"]["team"] == "태웅 팀" and tn_sw["tp"]["opponent"] == "건빡 팀"
               and tn_sw["gateB"] == "태웅 팀" and tn_sw["gateR"] == "건빡 팀",
               "진영 스왑 뒤 팀 이름 — 왼쪽(BLUE 진영)='태웅 팀' · 오른쪽(RED 진영)='건빡 팀' (보드 헤더·준비 게이트·페이로드 모두) %s" % {k: tn_sw[k] for k in ("bl", "rd", "hl", "hr", "gateB", "gateR")})
            ok(pgae2.evaluate("() => [BANPICK.teams.label('blue'), BANPICK.teams.label('red')].join('|')") == "태웅 팀|건빡 팀",
               "상대(레드 토큰) 화면도 같은 팀 이름 — '태웅 팀' vs '건빡 팀'")
            # 스왑 직후 목록 API — 좌우·팀장명·준비 0/2 맞바뀜 (게이트가 화면을 덮고 있어 API 로 확인)
            api_sw = json.loads(urllib.request.urlopen(base + "/__bp/banpick/rooms").read().decode("utf-8"))
            zsw = ([z for z in api_sw.get("rooms") or [] if z["code"] == code_ae] or [{}])[0]
            ok(zsw.get("blueCaptain") == "태웅" and zsw.get("redCaptain") == "건빡" and zsw.get("title") == "태웅 vs 건빡" and zsw.get("readyCount") == 0 and zsw.get("swapped") is True and zsw.get("started") is False,
               "스왑 직후 라이브 목록 — 좌우·팀장 닉네임 맞바뀜 '태웅 vs 건빡' · 준비 0/2 · swapped true (%s)" % zsw)

            # 스왑 후 준비 재확인 — 한쪽만 준비되면 시작 불가, 양쪽 준비 뒤 새 블루(기존 레드 팀장)가 1밴
            pgae2.click("#readyBtn")      # 새 블루(태웅 측 토큰)
            cast_wait(pgae1, "() => BANPICK.net.state().blueReady === true && BANPICK.net.state().redReady === false", 2500)
            one_sw = pgae1.evaluate("() => ({ st: BANPICK.net.state(), gate: BANPICK.net.readyGateOpen(), dis: document.querySelector('#readyStartBtn').disabled })")
            ok(one_sw["st"]["blueReady"] is True and one_sw["st"]["redReady"] is False and one_sw["st"]["started"] is False and one_sw["gate"] and one_sw["dis"],
               "스왑 초기화 뒤 새 블루만 준비 — 아직 시작 안 됨 · 시작 버튼 비활성")
            pgae1.click("#readyBtn"); pgae1.wait_for_timeout(300)      # 새 레드(건빡 측 토큰)
            cast_wait(pgae1, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            cast_wait(pgae2, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            pgae2.wait_for_timeout(400)
            # 새 레드(기존 블루 팀장)는 블루 1밴 차례에 못 들어온다
            select_champ(pgae1, "Ahri"); pgae1.wait_for_timeout(400)
            blk_sw = pgae1.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(blk_sw["pending"] is None and "차례" in blk_sw["toast"], "스왑 후 기존 블루 팀장(새 레드)은 블루 1밴 차례에 선택 불가 — 실제 턴 권한이 함께 바뀜 (%s)" % blk_sw["toast"])
            # 새 블루(기존 레드 팀장)가 1밴 → 블루 밴 슬롯에 반영 · 다음 턴(레드)로
            select_champ(pgae2, "Lissandra"); pgae2.wait_for_timeout(500)
            pgae2.click("#confirmBtn"); pgae2.wait_for_timeout(1300)
            pgae2.evaluate("() => window.BANPICK.cutin.close()")
            pgae1.wait_for_timeout(900)
            ban_sw = pgae1.evaluate("() => ({ blue: BANPICK.state().sets[0].bans.blue[0], now: document.querySelector('#turnNow').textContent.trim(), turn: document.querySelector('#app').dataset.turn })")
            pgae2.evaluate("() => window.BANPICK.cutin.close()")
            ok(ban_sw["blue"] == "Lissandra" and ban_sw["turn"] == "red" and "1밴 차례" in ban_sw["now"] and "건빡 팀" in ban_sw["now"],
               "스왑 후 새 블루 팀장이 블루 1밴(리산드라)을 실제로 행사 → 밴 반영 · 다음 턴은 레드='건빡 팀' (%s)" % ban_sw["now"])
            # 시작 뒤 로비 목록 — 카드 좌우·팀장 닉네임이 스왑 반영 (게이트 닫힘 → 헤더 조작 가능)
            pgae1.click("#roomBtn"); pgae1.wait_for_function("() => BANPICK.lobby.isOpen() && document.querySelectorAll('.lr-card').length >= 1", timeout=6000)
            pgae1.wait_for_timeout(400)
            lr_sw = pgae1.evaluate("""() => { const c = [...document.querySelectorAll('.lr-card')].filter(x => x.dataset.code === '%s')[0]; if (!c) return null; return { blue: c.querySelector('.lr-teams .blue').textContent, red: c.querySelector('.lr-teams .red').textContent, phase: c.querySelector('.lr-phase').textContent, badge: c.querySelector('.lr-badge').textContent.trim() }; }""" % code_ae)
            ok(lr_sw and lr_sw["blue"] == "태웅 팀" and lr_sw["red"] == "건빡 팀" and lr_sw["badge"] == "LIVE" and "차례" in lr_sw["phase"] and "1페이즈 밴" in lr_sw["phase"],
               "스왑 뒤 라이브 목록 카드 — 좌우·팀장 팀 이름이 맞바뀐 '태웅 팀 VS 건빡 팀' · LIVE (%s)" % lr_sw)
            pgae1.click("#lobbyResume"); pgae1.wait_for_timeout(250)
            # AE-2b 확정 리포트(DRAFT REPORT) — 팀 이름이 팀장 팀 이름으로, 잘림 없이 표시
            pgae1.evaluate("""() => { const S = BANPICK.state(), st = S.sets[S.cur];
              st.picks.blue = ['Pyke', 'Draven', 'Lissandra', 'RekSai', 'Ornn'];
              st.picks.red = ['Ezreal', 'Karma', 'Cassiopeia', 'Khazix', 'Fiora'];
              BANPICK.placement.confirmAll();
            }""")
            pgae1.wait_for_timeout(500)
            drep = pgae1.evaluate("""() => { const th = document.querySelector('#resTeamHead'), sc = document.querySelector('#resScore');
              const ns = [...document.querySelectorAll('#resTeamHead .rth-name')].map(e => ({ t: e.textContent, clip: e.scrollWidth > e.clientWidth + 1, w: e.clientWidth }));
              return { head: th.innerText.replace(/\\s+/g, ' ').trim(), score: sc.innerText.replace(/\\s+/g, ' ').trim(), names: ns,
                resHidden: document.querySelector('#resultCard').hidden, txt: BANPICK.buildResultText(), sides: document.querySelectorAll('#resCols .rl-side').length,
                banners: document.querySelectorAll('#resCols img.bb-splash').length }; }""")
            ok(drep["resHidden"] is False and len(drep["names"]) == 2 and drep["names"][0]["t"] == "태웅 팀" and drep["names"][1]["t"] == "건빡 팀" and not drep["names"][0]["clip"] and not drep["names"][1]["clip"]
               and "태웅 팀" in drep["score"] and "건빡 팀" in drep["score"],
               "온라인 방 확정 리포트 — 팀 이름 '태웅 팀' vs '건빡 팀' (스왑 후 진영 기준) · 잘림 없음 %s" % drep["names"])
            ok(drep["sides"] == 10 and drep["banners"] == 10 and "태웅 팀" in drep["txt"] and "건빡 팀" in drep["txt"] and "블루팀" not in drep["txt"] and "레드팀" not in drep["txt"],
               "확정 리포트 배너 10장 · 복사용 텍스트도 '태웅 팀'/'건빡 팀' (블루팀·레드팀 표기 0건)")
            shot(pgae1, "ae_02_online_report_team_names_1600x900.png")
            pgae1.wait_for_timeout(200)
            # 컷인 연출이 원격(상대 팀) 화면에도 뜬다 — 리산드라 밴 컷인이 레드 화면에도 떴는지는 컷인 함수 호출로 확인
            ok(len([e for e in ae1_errs if e and "403" not in e]) == 0 and len([e for e in ae2_errs if e and "403" not in e]) == 0,
               "팀장·스왑 경로 콘솔 오류 0(차례 아닌 푸시 403 은 서버 규칙) %s %s" % ([e for e in ae1_errs if "403" not in e][:1], [e for e in ae2_errs if "403" not in e][:1]))
            pgae1.close(); pgae2.close(); c_ae1.close(); c_ae2.close()

            # AE-3 경기 화면 회귀 — 21:9 헤더·보드 정렬 · 7열 고정 · 컷인 명패 · 템포(playbackRate)
            c_ae3 = b.new_context(viewport={"width": 2560, "height": 1080})
            c_ae3.add_init_script("localStorage.setItem('sqgg_bp_cast','0'); localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0');")
            pgae3 = c_ae3.new_page(); ae3_errs = []
            pgae3.on("pageerror", lambda e: ae3_errs.append("pageerror: " + str(e))[:200])
            pgae3.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgae3.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgae3.wait_for_timeout(400)
            wide = pgae3.evaluate("""() => { const hi = document.querySelector('.hud-in').getBoundingClientRect(), di = document.querySelector('.deck-in').getBoundingClientRect(),
              ht = document.querySelector('.hud-top').getBoundingClientRect(), board = document.querySelector('#board').getBoundingClientRect();
              return { hiW: Math.round(hi.width), diW: Math.round(di.width), hiL: Math.round(hi.left), diL: Math.round(di.left), hiC: Math.round(hi.left + hi.width / 2), diC: Math.round(di.left + di.width / 2),
                htW: Math.round(ht.width), cols: getComputedStyle(document.querySelector('#champGrid')).gridTemplateColumns.split(' ').length, sw: document.documentElement.scrollWidth, iw: window.innerWidth, boardW: Math.round(board.width) }; }""")
            ok(wide["hiW"] == wide["diW"] and abs(wide["hiC"] - wide["diC"]) <= 1 and wide["hiW"] <= 1360 and wide["htW"] == wide["iw"] and wide["cols"] == 7 and wide["sw"] <= wide["iw"],
               "21:9(2560) — 헤더·서브바 내부가 같은 폭(%dpx)으로 중앙 정렬 · 배경/경계선은 전체 폭(%dpx) · 그리드 7열 고정 · 넘침 0" % (wide["hiW"], wide["htW"]))
            ok(len([e for e in ae3_errs if e]) == 0, "2560 경로 콘솔 오류 0 %s" % ae3_errs[:2])
            pgae3.close(); c_ae3.close()

            # AE-4 템포 — 로컬 팩 재생에 playbackRate·preservesPitch 적용 (봇 TTS 는 tempo 로 나눠 이중 가속 방지)
            c_ae4 = b.new_context(viewport={"width": 1600, "height": 900})
            c_ae4.add_init_script("localStorage.setItem('sqgg_bp_bgm','0'); localStorage.setItem('sqgg_bp_fx','0'); window.__playCalls = []; (function(){ const __p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function(){ window.__playCalls.push({ rate: this.playbackRate, pp: this.preservesPitch, src: String(this.getAttribute('src') || this.src || '').slice(-80) }); return __p.apply(this, arguments); }; })();")
            pgae4 = c_ae4.new_page(); ae4_errs = []
            pgae4.on("pageerror", lambda e: ae4_errs.append("pageerror: " + str(e))[:200])
            pgae4.goto(url, wait_until="domcontentloaded", timeout=60000)
            pgae4.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgae4.wait_for_function("() => BANPICK.cast.loaded()", timeout=6000)
            pgae4.wait_for_timeout(300)
            rt = pgae4.evaluate("() => ({ table: BANPICK.cast.rateTable ? BANPICK.cast.rateTable() : null, rate: BANPICK.cast.rate ? BANPICK.cast.rate() : null, tempo: BANPICK.cast.tempo ? BANPICK.cast.tempo() : null, calls: window.__playCalls.slice(0, 3) })")
            calls_rates = [c["rate"] for c in rt["calls"] if c.get("rate")]
            ok(rt["table"] and rt["table"]["local"] == 1.09 and rt["table"]["close"] == 1.06 and rt["table"]["turn"]["hee"] == 1.12 and rt["table"]["turn"]["gyeoul"] == 1.08 and rt["table"]["turn"]["ari"] == 1.08,
               "템포 표 — 로컬 팩 1.09 · close 1.06 · turn(희 1.12·겨울 1.08·아리 1.08) %s" % (rt["table"],))
            ok(any(abs(r - 1.09) < 1e-6 for r in calls_rates) and all(c["pp"] is True for c in rt["calls"] if c.get("rate")),
               "로컬 해설 재생에 playbackRate 1.09 · preservesPitch(음높이 유지) 적용 (호출 %s)" % [round(x, 3) for x in calls_rates])
            ok(len([e for e in ae4_errs if e]) == 0, "템포 경로 콘솔 오류 0 %s" % ae4_errs[:2])
            pgae4.close(); c_ae4.close()

            # ── AF 신규: 픽 슬롯 얼굴 위치 · 로비 개편 · 디스코드 로그인 강제 · 노밴룰 · 순차 해설 큐 ──
            print("[AF] 픽 슬롯 얼굴 · 로비 개편(버튼 2개·노밴룰·DC 기본 ON) · 디스코드 로그인 · 노밴룰 · 순차 큐")
            import base64 as _b64
            def _b64url(obj):
                return _b64.urlsafe_b64encode(json.dumps(obj, ensure_ascii=False).encode("utf-8")).decode().rstrip("=")

            # AF-1 픽 슬롯 배경 스플래시 — SPLASH_FACE 얼굴 초점이 슬롯 안 지정 위치에 놓인다(position:absolute + left/top 적용)
            af_blue = ["Nasus", "TwistedFate", "Poppy", "Kaisa", "Alistar"]
            af_red = ["Xerath", "Viktor", "Leona", "Garen", "Viego"]
            af_enc = _b64url({"v": 1, "m": "normal", "bo": 1, "cur": 0, "free": 0, "t": [["블루팀", 0], ["레드팀", 0]],
                              "s": [{"p": [af_blue, af_red], "b": [[""] * 5, [""] * 5], "w": ""}]})
            c_af1 = nl_ctx()
            pgaf1 = c_af1.new_page(); af1_errs = []
            pgaf1.on("pageerror", lambda e: af1_errs.append(str(e)))
            pgaf1.goto(base + PAGE + "#b=" + af_enc, wait_until="domcontentloaded", timeout=60000)
            pgaf1.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgaf1.wait_for_timeout(2200)
            sf = pgaf1.evaluate("""() => [...document.querySelectorAll('.slot.pick')].map(el => {
              const box = el.querySelector('.psplash'); const img = box ? box.querySelector('img') : null;
              if (!img) return { side: el.dataset.side, idx: el.dataset.idx, champ: null };
              const br = box.getBoundingClientRect(), ir = img.getBoundingClientRect(); const cs = getComputedStyle(img);
              const fx = parseFloat(img.getAttribute('data-fx') || '50'), fy = parseFloat(img.getAttribute('data-fy') || '50');
              const mir = img.getAttribute('data-mirror') === '1'; const fxe = mir ? (1 - fx / 100) : (fx / 100);
              const cx = ir.left + fxe * ir.width, cy = ir.top + (fy / 100) * ir.height;
              return { side: el.dataset.side, idx: el.dataset.idx, champ: img.getAttribute('data-champ'), pos: cs.position,
                inlineLeft: img.style.left, k: parseFloat(img.getAttribute('data-k') || '0'), mir: mir,
                fxr: +((cx - br.left) / br.width).toFixed(3), fyr: +((cy - br.top) / br.height).toFixed(3),
                cover: ir.left <= br.left + 1 && ir.right >= br.right - 1 && ir.top <= br.top + 1 && ir.bottom >= br.bottom - 1 }; })""")
            ok(len(sf) == 10 and all(x["champ"] for x in sf), "AF-1 픽 슬롯 10칸 모두 배경 스플래시 이미지 존재")
            ok(all(x["pos"] == "absolute" and x["inlineLeft"] not in ("", "auto") for x in sf),
               "픽 슬롯 스플래시 img position:absolute + 얼굴 초점 left/top 실제 적용 (이전: static 이라 left/top 무시)")
            ok(all(0.55 <= x["fxr"] <= 0.72 and 0.36 <= x["fyr"] <= 0.60 for x in sf),
               "10챔프 얼굴 초점이 모두 슬롯 안 같은 창(가로 55~72%% · 세로 36~60%%)에 놓인다 %s" % [(x["champ"], x["fxr"], x["fyr"]) for x in sf])
            ok(all(x["k"] >= 1.0 and x["cover"] for x in sf),
               "스플래시가 슬롯을 항상 덮고(cover) 가장자리 얼굴 챔프는 배율 k>1 로 확대 (최대 k=%.2f)" % max(x["k"] for x in sf))
            shot(pgaf1, "af_01_pick_slots_faces_1600x900.png")
            ok(len(af1_errs) == 0, "AF-1 콘솔 오류 0 %s" % af1_errs[:2])
            pgaf1.close(); c_af1.close()

            # AF-2 로비 개편 — 최하단 두 버튼 나란히 · 싱글모드 명칭 · 노밴룰 옵션 · 디스코드 로그인(미로그인 차단)
            c_af2 = nl_ctx()
            pgaf2 = c_af2.new_page(); af2_errs = []
            pgaf2.on("pageerror", lambda e: af2_errs.append(str(e)))
            pgaf2.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgaf2.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgaf2.wait_for_timeout(400)
            lay = pgaf2.evaluate("""() => { const card = document.querySelector('.lb-card').getBoundingClientRect();
              const a = document.querySelector('#onlineCreateBtn').getBoundingClientRect(), b = document.querySelector('#lobbyStart').getBoundingClientRect();
              const kids = [...document.querySelector('.lb-card').children].map(e => Math.round(e.getBoundingClientRect().bottom));
              const maxBottom = Math.max(...kids); const nb = document.querySelector('#lbNoban');
              return { aT: Math.round(a.top), bT: Math.round(b.top), aR: Math.round(a.right), bL: Math.round(b.left), aH: Math.round(a.height), bH: Math.round(b.height),
                cardB: Math.round(card.bottom), cardR: Math.round(card.right), maxBottom: maxBottom, aBottom: Math.round(a.bottom), bBottom: Math.round(b.bottom),
                aTxt: document.querySelector('#onlineCreateBtn').textContent, bTxt: document.querySelector('#lobbyStart').textContent,
                btnSmalls: document.querySelectorAll('.lb-actions small').length,
                nobanOpts: nb ? [...nb.querySelectorAll('.lb-opt')].map(e => ({ k: e.dataset.lbnoban, on: e.classList.contains('on'), t: e.textContent })) : null,
                pubBtn: !!document.querySelector('#lbPublicBtn'), dcNote: !!document.querySelector('#lbDcNote'),
                liveTitle: document.querySelector('#liveRoomsTitle').textContent,
                bodyTxt: document.body.innerText,
                dcState: document.querySelector('#lbDcState').textContent, loginHidden: document.querySelector('#dcLoginBtn').hidden, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }; }""")
            ok(abs(lay["aT"] - lay["bT"]) <= 2 and lay["aR"] <= lay["bL"] and abs(lay["aH"] - lay["bH"]) <= 2 and lay["aH"] >= 40,
               "방 만들기 최하단 — '온라인 방 만들기' 와 '싱글모드 시작' 두 버튼이 나란히 (top %d/%d · 높이 %d · 간격 %d)" % (lay["aT"], lay["bT"], lay["aH"], lay["bL"] - lay["aR"]))
            ok(lay["aBottom"] >= lay["maxBottom"] - 4 and lay["bBottom"] >= lay["maxBottom"] - 4 and "온라인 방 만들기" in lay["aTxt"] and "싱글모드 시작" in lay["bTxt"],
               "두 버튼이 카드의 가장 아래(최하단) — 버튼 아래끝 %d · 카드 항목 최대 아래끝 %d" % (min(lay["aBottom"], lay["bBottom"]), lay["maxBottom"]))
            ok("로컬" not in lay["bTxt"] and "싱글모드" in lay["bTxt"], "명칭 변경 — '로컬모드' → '싱글모드 시작'")
            ok(lay["btnSmalls"] == 0 and lay["aTxt"].strip() == "온라인 방 만들기" and lay["bTxt"].strip() == "싱글모드 시작",
               "최하단 버튼 2개 — 설명 텍스트 없이 라벨만 (%r / %r)" % (lay["aTxt"].strip(), lay["bTxt"].strip()))
            ok(lay["nobanOpts"] and len(lay["nobanOpts"]) == 2 and any(o["k"] == "on" and "노밴룰" in o["t"] and o["on"] for o in lay["nobanOpts"]) and all((o["k"] == "on") == o["on"] for o in lay["nobanOpts"]),
               "방 만들기 클랜 로컬규칙 '노밴룰' — 초기값이 '기본'이 아니라 '노밴룰' ON")
            ok(lay["pubBtn"] is False and lay["dcNote"] is False
               and "온라인 방을 만들면" not in lay["bodyTxt"] and "블루팀·레드팀 팀장 링크" not in lay["bodyTxt"]
               and "이 이름이 팀장 이름이 됩니다" not in lay["bodyTxt"] and "블루 팀장은 이 화면에서" not in lay["bodyTxt"],
               "방 만들기·디스코드 로그인 안내문구 삭제 · 공개/비공개 토글 없음")
            ok(lay["liveTitle"] == "진행 중인 밴픽", "섹션 제목 — '진행 중인 밴픽' (%s)" % lay["liveTitle"])
            ok("로그인" in lay["dcState"] and lay["loginHidden"] is False, "미로그인 — 디스코드 로그인 버튼·안내 표시 (%s)" % lay["dcState"])
            shot(pgaf2, "af_02_lobby_bottom_buttons_noban_dc_1600x900.png")
            n_before = len(QuietHandler.bp_api["rooms"])
            pgaf2.click("#onlineCreateBtn"); pgaf2.wait_for_timeout(500)
            no_login = pgaf2.evaluate("() => ({ toast: document.querySelector('#toast').textContent, note: document.querySelector('#onlineNote').textContent, code: BANPICK.net.state().code, linksHidden: document.querySelector('#onlineLinks').hidden })")
            ok(no_login["code"] == "" and no_login["linksHidden"] is True and len(QuietHandler.bp_api["rooms"]) == n_before and "디스코드 로그인" in no_login["toast"] and "로그인" in no_login["note"],
               "미로그인 상태로 온라인 방 만들기 → 차단 + 로그인 안내 (방 생성 0 · '%s')" % no_login["toast"])
            ok(no_overflow(pgaf2) and len(af2_errs) == 0, "AF-2 로비 가로 넘침 0 · 콘솔 오류 0 %s" % af2_errs[:2])
            pgaf2.close(); c_af2.close()

            # AF-3 디스코드 로그인 상태·초대 링크 로그인 게이트 — 미로그인 팀장 링크는 게이트, 관전은 로그인 없이
            QuietHandler.bp_api["rooms"].clear(); QuietHandler.bp_api["seq"] = 0
            c_af3h = nl_ctx(extra=DC_BLUE); pgaf3h = c_af3h.new_page()
            pgaf3h.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgaf3h.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgaf3h.wait_for_timeout(300)
            dc_log = pgaf3h.evaluate("() => ({ state: document.querySelector('#lbDcState').textContent, loginHidden: document.querySelector('#dcLoginBtn').hidden, outHidden: document.querySelector('#dcLogoutBtn').hidden })")
            ok("건빡" in dc_log["state"] and dc_log["loginHidden"] is True and dc_log["outHidden"] is False, "디스코드 로그인 상태 — 로비에 '로그인됨 · 건빡' 표시 · 로그아웃 버튼 (%s)" % dc_log["state"])
            pgaf3h.click("#onlineCreateBtn")
            pgaf3h.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            red3 = pgaf3h.evaluate("() => document.querySelector('#linkRed').value")
            c_af3 = nl_ctx(); pgaf3 = c_af3.new_page(); af3_errs = []
            pgaf3.on("pageerror", lambda e: af3_errs.append(str(e)))
            pgaf3.goto(red3, wait_until="domcontentloaded", timeout=60000)
            pgaf3.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgaf3.wait_for_timeout(700)
            gate = pgaf3.evaluate("() => ({ gate: !document.querySelector('#dcGate').hidden, code: BANPICK.net.state().code, role: BANPICK.net.state().role, pending: BANPICK.dc.gateOpen(), txt: document.querySelector('#dcGateNote').textContent, live: BANPICK.view.live(), lobby: BANPICK.lobby.isOpen() })")
            ok(gate["gate"] and gate["code"] == "" and gate["role"] == "" and gate["pending"] and "레드팀" in gate["txt"] and gate["live"] is False,
               "미로그인으로 레드 팀장 초대 링크 진입 → 입장 대신 디스코드 로그인 게이트 (방 연결 전 · 팀장 역할 표시)")
            shot(pgaf3, "af_03_dc_login_gate_1600x900.png")
            pgaf3.click("#dcGateWatch"); pgaf3.wait_for_timeout(1400)
            w3 = pgaf3.evaluate("() => ({ gate: !document.querySelector('#dcGate').hidden, code: BANPICK.net.state().code, role: BANPICK.net.state().role, readyGate: BANPICK.net.readyGateOpen(), chip: document.querySelector('#netChip').textContent })")
            ok(w3["gate"] is False and w3["code"] != "" and w3["role"] == "watch" and "관전" in w3["chip"], "게이트에서 '관전으로 보기' — 로그인 없이 관전으로 입장 (역할 watch · 읽기 전용) %s" % w3)
            ok(len(af3_errs) == 0, "AF-3 콘솔 오류 0 %s" % af3_errs[:2])
            pgaf3.close(); c_af3.close(); pgaf3h.close(); c_af3h.close()

            # AF-4 노밴룰(싱글모드) — 블루 가렌 공개 → 레드가 보고 갈리오 공개 → 1밴페이즈(턴 1~6) 정상 진행 + 가렌·갈리오 밴 차단 → 픽 가능 → 2밴페이즈 밴 가능
            c_af4 = nl_ctx()
            pgaf4 = c_af4.new_page(); af4_errs = []
            pgaf4.on("pageerror", lambda e: af4_errs.append(str(e)))
            pgaf4.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgaf4.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgaf4.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgaf4.wait_for_timeout(250)
            NL4_JS = "() => [...document.querySelectorAll('#lbNoban .lb-opt')].map(e => ({ k: e.dataset.lbnoban, on: e.classList.contains('on'), pressed: e.getAttribute('aria-pressed') }))"
            nl4a = pgaf4.evaluate(NL4_JS)
            ok(any(x["k"] == "on" and x["on"] and x["pressed"] == "true" for x in nl4a) and any(x["k"] == "off" and not x["on"] for x in nl4a),
               "방 만들기 초기 진입 — 클랜 규칙 기본값이 '노밴룰' ON")
            pgaf4.click('#lbNoban .lb-opt[data-lbnoban="off"]'); pgaf4.wait_for_timeout(120)
            nl4b = pgaf4.evaluate(NL4_JS)
            ok(any(x["k"] == "off" and x["on"] and x["pressed"] == "true" for x in nl4b) and any(x["k"] == "on" and not x["on"] for x in nl4b), "로비에서 '기본' 선택 → OFF 표시")
            pgaf4.click('#lbNoban .lb-opt[data-lbnoban="on"]'); pgaf4.wait_for_timeout(150)
            nl4 = pgaf4.evaluate(NL4_JS)
            ok(any(x["k"] == "on" and x["on"] and x["pressed"] == "true" for x in nl4) and any(x["k"] == "off" and not x["on"] for x in nl4), "로비에서 '노밴룰' 선택 → ON 표시")
            pgaf4.click("#lobbyStart"); pgaf4.wait_for_timeout(450)
            n0 = pgaf4.evaluate("""() => ({ rule: BANPICK.noban.rule(), pending: BANPICK.noban.pending(), side: BANPICK.noban.side(), decl: BANPICK.noban.decl(), bar: !document.querySelector('#nobanBar').hidden,
              pool: getComputedStyle(document.querySelector('.pool')).display, app: document.querySelector('#app').dataset.noban, cbar: document.querySelector('#confirmBar').hidden,
              now: document.querySelector('#turnNow').textContent.trim(), cap: document.querySelector('#turnCap').textContent, lbl: document.querySelector('#turnLabel').textContent,
              phase: document.querySelector('#phaseLabel').textContent, timer: BANPICK.timer.state(), badge: document.querySelector('#ruleBadge').textContent,
              hudNb: document.querySelector('#nobanBadge').textContent, hudNbHidden: document.querySelector('#nobanBadge').hidden,
              declBtn: document.querySelector('#nbDeclBtn').textContent, declDis: document.querySelector('#nbDeclBtn').disabled, noDis: document.querySelector('#nbNoBtn').disabled })""")
            ok(n0["rule"] and n0["pending"] and n0["side"] == "blue" and n0["decl"] == {"blue": None, "red": None} and n0["bar"] and n0["pool"] != "none" and n0["app"] == "declare" and n0["cbar"] is True,
               "노밴룰 시작 — '노밴 선언' 단계 표시 · 챔피언 그리드 보이게 유지(선택용) · 확정 버튼 숨김 · 규칙 배지 '%s'" % n0["badge"])
            ok("블루팀 노밴 선언 차례" in n0["now"] and n0["cap"] == "BLUE TEAM · NO-BAN" and n0["lbl"] == "1 / 2" and n0["phase"] == "노밴 선언" and n0["timer"]["running"] is False,
               "1단계 — 블루팀 먼저: %s (타이머 정지)" % n0["now"])
            ok(n0["declDis"] is True and n0["declBtn"] == "챔피언을 먼저 선택하세요" and n0["noDis"] is False and n0["hudNb"] == "노밴: 선언 중" and n0["hudNbHidden"] is False,
               "챔피언 선택 전에는 '노밴 공개' 버튼 비활성 · X 버튼은 활성 · 상단 배지 '%s'" % n0["hudNb"])
            select_champ(pgaf4, "Garen"); pgaf4.wait_for_timeout(180)
            sel4 = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, btn: document.querySelector('#nbDeclBtn').textContent, dis: document.querySelector('#nbDeclBtn').disabled, pendTile: document.querySelector('#champGrid .champ[data-champ=\"Garen\"]').classList.contains('pending') })")
            ok(sel4["pending"] == "Garen" and sel4["pendTile"] and sel4["dis"] is False and sel4["btn"] == "가렌 노밴 공개",
               "블루팀 — 그리드에서 가렌 선택 → '가렌 노밴 공개' 버튼 활성 (%s)" % sel4["btn"])
            pgaf4.click("#nbDeclBtn"); pgaf4.wait_for_timeout(250)
            b4 = pgaf4.evaluate("""() => ({ decl: BANPICK.noban.decl(), side: BANPICK.noban.side(), pending: BANPICK.noban.pending(), bar: !document.querySelector('#nobanBar').hidden,
              blue: document.querySelector('#nbCardBlue').dataset.state, blueTxt: document.querySelector('#nbBlueDecl').textContent, blueSub: document.querySelector('#nbBlueSub').textContent,
              red: document.querySelector('#nbCardRed').dataset.state, redTxt: document.querySelector('#nbRedDecl').textContent, redSub: document.querySelector('#nbRedSub').textContent,
              step: document.querySelector('#nbStep').textContent, noDis: document.querySelector('#nbNoBtn').disabled, hint: document.querySelector('#nbHint').textContent,
              toast: document.querySelector('#toast').textContent, hudNb: document.querySelector('#nobanBadge').textContent,
              prot: [...document.querySelectorAll('#champGrid .champ.noban-protected')].map(e => e.dataset.champ) })""")
            ok(b4["decl"] == {"blue": "Garen", "red": None} and b4["side"] == "red" and b4["pending"] and b4["bar"]
               and b4["blue"] == "used" and b4["blueTxt"] == "가렌" and "1밴페이즈 밴 금지" in b4["blueSub"]
               and b4["red"] == "wait" and b4["redTxt"] == "?" and "블루 공개 완료" in b4["redSub"],
               "블루 공개 — 카드에 '가렌 · 1밴페이즈 밴 금지' · 레드 카드는 아직 '?' (레드가 보고 나서 고른다)")
            ok("레드팀" in b4["step"] and b4["noDis"] is False and "블루 보호: 가렌" in b4["hint"] and "가렌" in b4["toast"]
               and b4["hudNb"] == "노밴: 가렌" and b4["prot"] == ["Garen"],
               "2단계 — 블루 공개를 본 레드팀 차례 · 가렌 타일 노밴 보호 표시 · 상단 배지 '%s'" % b4["hudNb"])
            shot(pgaf4, "af_04_noban_declare_blue_garen_red_turn_1600x900.png")
            select_champ(pgaf4, "Garen"); pgaf4.wait_for_timeout(180)
            dup4 = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(dup4["pending"] is None and "보호한 챔피언" in dup4["toast"], "레드는 블루가 보호한 가렌을 중복 선택할 수 없다 (%s)" % dup4["toast"])
            select_champ(pgaf4, "Galio"); pgaf4.wait_for_timeout(180)
            sel4b = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, btn: document.querySelector('#nbDeclBtn').textContent, dis: document.querySelector('#nbDeclBtn').disabled })")
            ok(sel4b["pending"] == "Galio" and sel4b["dis"] is False and sel4b["btn"] == "갈리오 노밴 공개", "레드팀 — 그리드에서 갈리오 선택 → '%s'" % sel4b["btn"])
            pgaf4.click("#nbDeclBtn"); pgaf4.wait_for_timeout(350)
            r4 = pgaf4.evaluate("""() => { const st = BANPICK.state().sets[0]; return { decl: BANPICK.noban.decl(), raw: st.noban, bar: !document.querySelector('#nobanBar').hidden, app: document.querySelector('#app').dataset.noban,
              skipsB: st.skips.blue.slice(), skipsR: st.skips.red.slice(), skippedSlots: document.querySelectorAll('.slot.ban.skipped').length, now: document.querySelector('#turnNow').textContent.trim(), cap: document.querySelector('#turnCap').textContent,
              timer: BANPICK.timer.state(), pool: getComputedStyle(document.querySelector('.pool')).display, toast: document.querySelector('#toast').textContent,
              hudNb: document.querySelector('#nobanBadge').textContent, hudNbHidden: document.querySelector('#nobanBadge').hidden,
              prot: [...document.querySelectorAll('#champGrid .champ.noban-protected')].map(e => e.dataset.champ),
              protTxt: [...document.querySelectorAll('#champGrid .champ.noban-protected .cst')].map(e => e.textContent) }; }""")
            ok(r4["decl"] == {"blue": "Garen", "red": "Galio"} and r4["raw"] == {"blue": "Garen", "red": "Galio"} and r4["bar"] is False and r4["app"] == "" and r4["pool"] != "none",
               "양 팀 공개 완료 — 선언 {blue:'Garen', red:'Galio'} · 선언 화면 닫힘")
            ok(not any(r4["skipsB"]) and not any(r4["skipsR"]) and r4["skippedSlots"] == 0 and r4["now"] == "블루팀 1밴 차례" and r4["cap"] == "BLUE TEAM · BAN 01" and r4["timer"]["running"] is True,
               "1밴페이즈(턴 1~6)가 스킵 없이 정상 시작 — 블루 1밴 차례 · 타이머 가동 · 스킵 칸 0")
            ok(r4["prot"] == ["Garen", "Galio"] and all(t == "노밴" for t in r4["protTxt"]) and r4["hudNb"] == "노밴: 가렌 · 갈리오" and r4["hudNbHidden"] is False
               and "밴할 수 없습니다" in r4["toast"],
               "1밴페이즈 — 가렌·갈리오 노밴 보호 배지 + 상단 '%s' · %s" % (r4["hudNb"], r4["toast"]))
            shot(pgaf4, "af_04b_noban_ban1_protected_1600x900.png")
            # 공유 링크(#b=)에 노밴 선언(챔피언 ID)이 보존되고 1밴페이즈 보호도 복원된다
            u4 = pgaf4.evaluate("() => BANPICK.shareUrl()")
            c_af4b = nl_ctx(); pgaf4b = c_af4b.new_page()
            pgaf4b.goto(u4, wait_until="domcontentloaded", timeout=60000)
            pgaf4b.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgaf4b.wait_for_timeout(500)
            sh4 = pgaf4b.evaluate("""() => ({ rule: BANPICK.noban.rule(), decl: BANPICK.noban.decl(), pending: BANPICK.noban.pending(), now: document.querySelector('#turnNow').textContent.trim(),
              blocksGaren: BANPICK.noban.blocksBan('Garen'), blocksGalio: BANPICK.noban.blocksBan('Galio'),
              prot: [...document.querySelectorAll('#champGrid .champ.noban-protected')].map(e => e.dataset.champ), hudNb: document.querySelector('#nobanBadge').textContent })""")
            ok(sh4["rule"] and sh4["decl"] == {"blue": "Garen", "red": "Galio"} and sh4["pending"] is False and sh4["now"] == "블루팀 1밴 차례"
               and sh4["blocksGaren"] and sh4["blocksGalio"] and sh4["prot"] == ["Garen", "Galio"] and sh4["hudNb"] == "노밴: 가렌 · 갈리오",
               "공유 링크(#b=)에도 노밴 선언 {blue:'Garen', red:'Galio'}·1밴페이즈 보호가 그대로 복원 (%s)" % sh4)
            pgaf4b.close(); c_af4b.close()
            # 1밴페이즈 — 양 팀 모두 가렌·갈리오 밴 클릭 차단
            select_champ(pgaf4, "Garen"); pgaf4.wait_for_timeout(180)
            blk4 = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(blk4["pending"] is None and blk4["toast"] == "1밴페이즈 노밴 보호 챔피언입니다", "블루 1밴 — 가렌 클릭 차단 (%s)" % blk4["toast"])
            select_champ(pgaf4, "Galio"); pgaf4.wait_for_timeout(180)
            blk4b = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(blk4b["pending"] is None and blk4b["toast"] == "1밴페이즈 노밴 보호 챔피언입니다", "블루 1밴 — 레드가 보호한 갈리오도 밴 차단 (%s)" % blk4b["toast"])
            select_champ(pgaf4, "Zed"); pgaf4.wait_for_timeout(150); pgaf4.click("#confirmBtn"); pgaf4.wait_for_timeout(300)
            pgaf4.evaluate("() => window.BANPICK.cutin.close()")
            r4b = pgaf4.evaluate("() => { const st = BANPICK.state().sets[0]; return { blueBan0: st.bans.blue[0], now: document.querySelector('#turnNow').textContent.trim() }; }")
            ok(r4b["blueBan0"] == "Zed" and r4b["now"] == "레드팀 1밴 차례", "블루 1밴 — 제드 정상 밴 확정 → 레드 1밴 차례 (%s)" % r4b["now"])
            select_champ(pgaf4, "Galio"); pgaf4.wait_for_timeout(180)
            blk4c = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(blk4c["pending"] is None and blk4c["toast"] == "1밴페이즈 노밴 보호 챔피언입니다", "레드 1밴 — 갈리오(자기 팀 노밴)도 밴 차단 (%s)" % blk4c["toast"])
            select_champ(pgaf4, "Garen"); pgaf4.wait_for_timeout(180)
            blk4d = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(blk4d["pending"] is None and blk4d["toast"] == "1밴페이즈 노밴 보호 챔피언입니다", "레드 1밴 — 가렌도 밴 차단 (%s)" % blk4d["toast"])
            # 남은 1밴페이즈(턴 2~6) 정상 진행 — 갈리오·가렌이 아닌 챔피언으로 4개 더 밴 (턴 2는 레드 차례라 그 전에 레드 1밴 확정)
            for cid4 in ["Lissandra", "Ahri", "Darius", "Lux", "Jinx"]:
                select_champ(pgaf4, cid4); pgaf4.wait_for_timeout(120); pgaf4.click("#confirmBtn"); pgaf4.wait_for_timeout(260)
                pgaf4.evaluate("() => window.BANPICK.cutin.close()")
                pgaf4.wait_for_timeout(80)
            r4c = pgaf4.evaluate("""() => { const st = BANPICK.state().sets[0]; return { bansB: st.bans.blue.filter(Boolean), bansR: st.bans.red.filter(Boolean),
              now: document.querySelector('#turnNow').textContent.trim(), phase: document.querySelector('#phaseLabel').textContent,
              garenProt: document.querySelector('#champGrid .champ[data-champ="Garen"]').classList.contains('noban-protected'),
              badgeHidden: document.querySelector('#nobanBadge').hidden, blocksGaren: BANPICK.noban.blocksBan('Garen'), blocksGalio: BANPICK.noban.blocksBan('Galio') }; }""")
            ok(len(r4c["bansB"]) == 3 and len(r4c["bansR"]) == 3 and r4c["now"] == "블루팀 1픽 차례" and r4c["phase"] == "1차 픽"
               and not r4c["garenProt"] and r4c["badgeHidden"] and not r4c["blocksGaren"] and not r4c["blocksGalio"],
               "1밴페이즈 6밴 모두 정상 완료 → 블루 1픽 차례 · 노밴 보호 배지 해제 (밴 %s / %s)" % (r4c["bansB"], r4c["bansR"]))
            # 1픽 — 노밴 챔피언(갈리오) 정상 픽 가능
            select_champ(pgaf4, "Galio"); pgaf4.wait_for_timeout(180)
            pick4 = pgaf4.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(pick4["pending"] == "Galio", "1픽 — 노밴 챔피언 갈리오 선택 가능 (%s)" % pick4["pending"])
            pgaf4.click("#confirmBtn"); pgaf4.wait_for_timeout(300); pgaf4.evaluate("() => window.BANPICK.cutin.close()")
            r4d = pgaf4.evaluate("() => ({ pick: BANPICK.state().sets[0].picks.blue[0], now: document.querySelector('#turnNow').textContent.trim() })")
            ok(r4d["pick"] == "Galio" and r4d["now"] == "레드팀 1픽 차례", "픽 턴 — 노밴 챔피언 갈리오 정상 픽 확정 (%s)" % r4d["now"])
            # 남은 1픽(턴 8~12) 진행 → 2밴페이즈(턴 13)에서 가렌 밴 가능
            for cid4b in ["Ashe", "Braum", "Caitlyn", "Diana", "Ekko"]:
                select_champ(pgaf4, cid4b); pgaf4.wait_for_timeout(120); pgaf4.click("#confirmBtn"); pgaf4.wait_for_timeout(260)
                pgaf4.evaluate("() => window.BANPICK.cutin.close()")
                pgaf4.wait_for_timeout(80)
            r4e = pgaf4.evaluate("() => ({ now: document.querySelector('#turnNow').textContent.trim(), phase: document.querySelector('#phaseLabel').textContent, blocksGaren: BANPICK.noban.blocksBan('Garen') })")
            ok(r4e["phase"] == "2차 밴" and r4e["blocksGaren"] is False, "2밴페이즈 진입 — 노밴 보호 해제 · 가렌 밴 가능 상태 (%s / %s)" % (r4e["phase"], r4e["now"]))
            select_champ(pgaf4, "Garen"); pgaf4.wait_for_timeout(150)
            pgaf4.click("#confirmBtn"); pgaf4.wait_for_timeout(300); pgaf4.evaluate("() => window.BANPICK.cutin.close()")
            r4f = pgaf4.evaluate("() => { const st = BANPICK.state().sets[0]; return { bansR: st.bans.red.slice(), now: document.querySelector('#turnNow').textContent.trim() }; }")
            ok("Garen" in r4f["bansR"], "2밴페이즈 — 1밴페이즈 보호 챔피언 가렌을 다시 밴 가능 (%s)" % (r4f["bansR"],))
            ok(len(af4_errs) == 0, "AF-4 콘솔 오류 0 %s" % af4_errs[:2])
            pgaf4.close(); c_af4.close()

            # AF-5 노밴룰 다전제 — 직전 세트에 노밴 챔피언을 선언한 팀은 다음 세트 노밴 사용 불가(자동 X) · 시리즈 초기화 시 리셋
            c_af5 = nl_ctx()
            pgaf5 = c_af5.new_page(); af5_errs = []
            pgaf5.on("pageerror", lambda e: af5_errs.append(str(e)))
            pgaf5.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pgaf5.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pgaf5.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgaf5.wait_for_timeout(250)
            pgaf5.click('#lbMode .lb-opt[data-lbmode="fearless"]'); pgaf5.wait_for_timeout(100)
            pgaf5.click('#lbBo .lb-opt[data-lbbo="3"]'); pgaf5.wait_for_timeout(100)
            pgaf5.click('#lbNoban .lb-opt[data-lbnoban="on"]'); pgaf5.wait_for_timeout(150)
            pgaf5.click("#lobbyStart"); pgaf5.wait_for_timeout(400)
            select_champ(pgaf5, "Garen"); pgaf5.wait_for_timeout(150); pgaf5.click("#nbDeclBtn"); pgaf5.wait_for_timeout(220)   # 1세트 블루 가렌 노밴
            pgaf5.click("#nbNoBtn"); pgaf5.wait_for_timeout(400)                                                               # 1세트 레드 노밴 X
            s5 = pgaf5.evaluate("""() => ({ mode: BANPICK.state().mode, bo: BANPICK.state().bo, decl: BANPICK.noban.decl(), skipsB: BANPICK.state().sets[0].skips.blue.slice(),
              skipsR: BANPICK.state().sets[0].skips.red.slice(), now: document.querySelector('#turnNow').textContent.trim(), prevB: BANPICK.noban.prevUsed('blue'), badge: document.querySelector('#ruleBadge').textContent,
              prot: BANPICK.noban.protectedIds() })""")
            ok(s5["mode"] == "fearless" and s5["bo"] == 3 and "노밴룰" in s5["badge"] and s5["decl"] == {"blue": "Garen", "red": False}
               and not any(s5["skipsB"]) and not any(s5["skipsR"]) and s5["prevB"] is False and s5["now"] == "블루팀 1밴 차례" and s5["prot"] == ["Garen"],
               "Bo3 하드 피어리스 + 노밴룰 1세트 — 블루 가렌 · 레드 X 선언 · 스킵 없음 · 블루 1밴 차례 (%s / %s)" % (s5["now"], s5["badge"]))
            # 1세트를 마무리(남은 픽·밴 채움) → 블루 승 → 다음 세트
            pgaf5.evaluate("""() => { const S = BANPICK.state(), st = S.sets[0]; const used = new Set();
              ['blue','red'].forEach(sd => { st.bans[sd].forEach(x => x && used.add(x)); st.picks[sd].forEach(x => x && used.add(x)); });
              const pool = [...document.querySelectorAll('#champGrid .champ')].map(e => e.dataset.champ).filter(c => c && !used.has(c));
              ['blue','red'].forEach(sd => { for (let i=0;i<5;i++){ if (!st.picks[sd][i]) st.picks[sd][i] = pool.shift(); } });
              BANPICK.placement.confirmAll(); }""")
            pgaf5.wait_for_timeout(500)
            pgaf5.evaluate("() => window.BANPICK.cutin && window.BANPICK.cutin.close()")
            pgaf5.click("#winBlueBtn"); pgaf5.wait_for_timeout(200)
            pgaf5.click("#nextSetBtn"); pgaf5.wait_for_timeout(500)
            n5 = pgaf5.evaluate("""() => ({ cur: BANPICK.state().cur, sets: BANPICK.state().sets.length, pending: BANPICK.noban.pending(), side: BANPICK.noban.side(), prevB: BANPICK.noban.prevUsed('blue'), prevR: BANPICK.noban.prevUsed('red'),
              blockedB: BANPICK.noban.blocked('blue'), blockedR: BANPICK.noban.blocked('red'),
              bar: !document.querySelector('#nobanBar').hidden, decl: BANPICK.noban.decl(), raw: BANPICK.state().sets[1].noban,
              blue: document.querySelector('#nbCardBlue').dataset.state, blueTxt: document.querySelector('#nbBlueDecl').textContent, blueSub: document.querySelector('#nbBlueSub').textContent,
              red: document.querySelector('#nbCardRed').dataset.state, redTxt: document.querySelector('#nbRedDecl').textContent,
              declDis: document.querySelector('#nbDeclBtn').disabled, noDis: document.querySelector('#nbNoBtn').disabled, hint: document.querySelector('#nbHint').textContent, now: document.querySelector('#turnNow').textContent.trim() })""")
            ok(n5["cur"] == 1 and n5["sets"] == 2 and n5["pending"] and n5["side"] == "red" and n5["prevB"] is True and n5["prevR"] is False and n5["blockedB"] is True and n5["blockedR"] is False,
               "2세트 — 직전 세트 노밴을 선언한 블루는 자동 X 처리되어 바로 레드 차례 (%s)" % n5["now"])
            ok(n5["bar"] and n5["decl"] == {"blue": False, "red": None} and n5["raw"] == {"blue": None, "red": None} and n5["blue"] == "no" and n5["blueTxt"] == "노밴 X" and "직전 세트 사용" in n5["blueSub"]
               and n5["red"] == "wait" and n5["redTxt"] == "?",
               "2세트 블루 카드 — '노밴 X · 직전 세트 사용 · 자동 X' (챔피언 선택 불가)")
            blk5 = pgaf5.evaluate("() => ({ r: BANPICK.noban.declare('blue', 'Garen'), toast: document.querySelector('#toast').textContent, decl: BANPICK.noban.decl() })")
            ok(blk5["r"] is False and blk5["decl"] == {"blue": False, "red": None}, "블루는 직전 세트 사용으로 노밴 선언이 막힌다 (자동 X 유지)")
            shot(pgaf5, "af_05_noban_next_set_blocked_1600x900.png")
            select_champ(pgaf5, "Yone"); pgaf5.wait_for_timeout(160)
            sel5 = pgaf5.evaluate("() => ({ pending: BANPICK.state().pending, btn: document.querySelector('#nbDeclBtn').textContent, dis: document.querySelector('#nbDeclBtn').disabled })")
            ok(sel5["pending"] == "Yone" and sel5["dis"] is False, "2세트 레드 — 직전 세트 미사용이라 요네 노밴 선택 가능 (%s)" % sel5["btn"])
            pgaf5.click("#nbDeclBtn"); pgaf5.wait_for_timeout(400)
            e5 = pgaf5.evaluate("""() => { const st = BANPICK.state().sets[1]; return { decl: BANPICK.noban.decl(), prot: BANPICK.noban.protectedIds(), blocksYone: BANPICK.noban.blocksBan('Yone'), blocksGaren: BANPICK.noban.blocksBan('Garen'),
              skipsB: st.skips.blue.slice(), skipsR: st.skips.red.slice(), now: document.querySelector('#turnNow').textContent.trim(), cap: document.querySelector('#turnCap').textContent, slots: document.querySelectorAll('.slot.ban.skipped').length }; }""")
            ok(e5["decl"] == {"blue": False, "red": "Yone"} and e5["prot"] == ["Yone"] and e5["blocksYone"] is True and e5["blocksGaren"] is False
               and not any(e5["skipsB"]) and not any(e5["skipsR"]) and e5["now"] == "블루팀 1밴 차례" and e5["cap"] == "BLUE TEAM · BAN 01" and e5["slots"] == 0,
               "2세트 — 레드 요네 보호 · 블루 1밴 차례부터 정상 시작 (스킵 0 · %s)" % e5["now"])
            pgaf5.evaluate("() => document.querySelector('#startOverBtn').click()"); pgaf5.wait_for_timeout(450)
            z5 = pgaf5.evaluate("""() => ({ cur: BANPICK.state().cur, sets: BANPICK.state().sets.length, rule: BANPICK.noban.rule(), pending: BANPICK.noban.pending(), side: BANPICK.noban.side(),
              prevB: BANPICK.noban.prevUsed('blue'), prevR: BANPICK.noban.prevUsed('red'), decl: BANPICK.noban.decl() })""")
            ok(z5["cur"] == 0 and z5["sets"] == 1 and z5["rule"] and z5["pending"] and z5["side"] == "blue" and (not z5["prevB"]) and (not z5["prevR"]) and z5["decl"] == {"blue": None, "red": None},
               "시리즈 초기화 — 세트 1로 리셋 · 연속 사용 제한도 풀려 블루 다시 노밴 선언 가능")
            select_champ(pgaf5, "Garen"); pgaf5.wait_for_timeout(160)
            z5b = pgaf5.evaluate("() => ({ pending: BANPICK.state().pending, btn: document.querySelector('#nbDeclBtn').textContent, dis: document.querySelector('#nbDeclBtn').disabled })")
            ok(z5b["pending"] == "Garen" and z5b["dis"] is False and z5b["btn"] == "가렌 노밴 공개", "시리즈 초기화 뒤 블루가 다시 가렌 노밴 선택 가능 (%s)" % z5b["btn"])
            ok(len(af5_errs) == 0, "AF-5 콘솔 오류 0 %s" % af5_errs[:2])
            pgaf5.close(); c_af5.close()

            # AF-6R 온라인 가위바위보 — 양 팀장 입장 후 비밀 선택 → 동시 공개 → 무승부 자동 재대결 → 승자 진영 선택(스왑) → 노밴 선언
            QuietHandler.bp_api["rooms"].clear(); QuietHandler.bp_api["seq"] = 0
            c_r1 = nl_ctx(extra=DC_BLUE); c_r2 = nl_ctx(extra=DC_RED)
            pr1 = c_r1.new_page(); pr2 = c_r2.new_page(); rps_errs = []
            for pp in (pr1, pr2):
                pp.on("pageerror", lambda e: rps_errs.append(str(e)))
            pr1.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pr1.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pr1.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pr1.wait_for_timeout(250)
            pr1.click('#lbNoban .lb-opt[data-lbnoban="on"]'); pr1.wait_for_timeout(120)
            pr1.click("#onlineCreateBtn")
            pr1.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            redr = pr1.evaluate("() => document.querySelector('#linkRed').value")
            pr1.click("#onlineEnterBlue"); pr1.wait_for_timeout(500)
            pr2.goto(redr, wait_until="domcontentloaded", timeout=60000)
            pr2.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            ok(cast_wait(pr1, "() => BANPICK.net.state().redCaptain === '태웅'", 5000), "AF-6R 가위바위보 방 — 양 팀장 입장(건빡 · 태웅)")
            pr1.click("#readyBtn"); pr1.wait_for_timeout(400); pr2.click("#readyBtn")
            cast_wait(pr1, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            cast_wait(pr2, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            ok(cast_wait(pr1, "() => BANPICK.rps.pending() && BANPICK.rps.state().phase === 'choose' && !document.querySelector('#rpsBar').hidden", 5000)
               and cast_wait(pr2, "() => BANPICK.rps.pending() && BANPICK.rps.state().phase === 'choose' && !document.querySelector('#rpsBar').hidden", 5000),
               "양 팀 팀장 입장 + 준비 완료 → 노밴 선언 직전 '가위바위보' 단계 진입 (양쪽 화면)")
            pr1.wait_for_timeout(200); pr2.wait_for_timeout(200)
            r0 = pr1.evaluate("""() => ({ now: document.querySelector('#turnNow').textContent.trim(), phase: document.querySelector('#phaseLabel').textContent, cap: document.querySelector('#turnCap').textContent,
              pool: getComputedStyle(document.querySelector('.pool')).display, nbbar: !document.querySelector('#nobanBar').hidden, gate: BANPICK.net.readyGateOpen(),
              dis: [...document.querySelectorAll('#rpsChoices .rps-btn')].map(e => e.disabled), step: document.querySelector('#rpsStep').textContent,
              bluePick: document.querySelector('#rpsBluePick').textContent, redPick: document.querySelector('#rpsRedPick').textContent })""")
            ok("가위바위보" in r0["now"] and r0["phase"] == "가위바위보" and r0["cap"] == "ROCK · PAPER · SCISSORS" and r0["pool"] == "none" and r0["nbbar"] is False and r0["gate"] is False and r0["dis"] == [False, False, False],
               "가위바위보 화면 — 가위·바위·보 버튼 활성 · 챔피언 풀/노밴 바 숨김 · 준비 게이트 닫힘 (%s)" % r0["now"])
            shot(pr1, "af_06r_rps_choose_1600x900.png")
            # 블루(건빡) 비밀 선택 — 레드 화면에는 공개 전 가림
            pr1.click("#rpsRock"); pr1.wait_for_timeout(250)
            mine1 = pr1.evaluate("() => ({ pick: document.querySelector('#rpsBluePick').textContent, dis: [...document.querySelectorAll('#rpsChoices .rps-btn')].map(e => e.disabled), hint: document.querySelector('#rpsHint').textContent })")
            ok(mine1["pick"] == "바위" and all(mine1["dis"]) and "상대 팀장" in mine1["hint"], "블루 선택 직후 — 내 선택만 보이고 버튼 잠금 · 상대 대기 (%s)" % mine1["hint"])
            ok(cast_wait(pr2, "() => BANPICK.rps.state().blue === 'rock'", 3000), "블루 선택이 레드 화면 상태로 전파")
            hide2 = pr2.evaluate("() => ({ bluePick: document.querySelector('#rpsBluePick').textContent, redPick: document.querySelector('#rpsRedPick').textContent, blueSub: document.querySelector('#rpsBlueSub').textContent, dis: [...document.querySelectorAll('#rpsChoices .rps-btn')].map(e => e.disabled) })")
            ok(hide2["bluePick"] == "선택 완료" and "바위" not in hide2["bluePick"] and hide2["redPick"] == "?" and all(not d for d in hide2["dis"]),
               "레드 화면 — 블루 선택은 공개 전 가림('선택 완료') · 레드는 아직 선택 가능")
            # 무승부 — 레드도 바위 → 동시 공개 후 자동 재대결
            pr2.click("#rpsRock")
            ok(cast_wait(pr1, "() => BANPICK.rps.state().phase === 'draw'", 3000), "레드도 바위 선택 → 블루 화면에 무승부 판정 전파")
            dr = pr1.evaluate("() => ({ phase: BANPICK.rps.state().phase, blue: document.querySelector('#rpsBluePick').textContent, red: document.querySelector('#rpsRedPick').textContent, step: document.querySelector('#rpsStep').textContent, draw: BANPICK.rps.state().draw })")
            ok(dr["phase"] == "draw" and dr["blue"] == "바위" and dr["red"] == "바위" and "무승부" in dr["step"] and dr["draw"] == 1,
               "무승부 — 양쪽 모두 '바위' 동시 공개 · 안내 후 자동 재대결 (%s)" % dr["step"])
            shot(pr1, "af_06r_rps_draw_1600x900.png")
            ok(cast_wait(pr1, "() => BANPICK.rps.state().phase === 'choose' && BANPICK.rps.state().blue === null && BANPICK.rps.state().red === null && document.querySelector('#rpsRock').disabled === false", 4000),
               "무승부 뒤 1.5초 만에 선택 초기화 — 자동 재대결 (버튼 다시 활성)")
            ok(cast_wait(pr2, "() => BANPICK.rps.state().phase === 'choose' && BANPICK.rps.state().red === null && document.querySelector('#rpsRock').disabled === false", 4000), "레드 화면도 재대결 상태 동기화")
            # 재대결 — 블루 가위, 레드 보 → 블루 승리 → 승자만 진영 선택 버튼
            pr1.click("#rpsScissors"); pr1.wait_for_timeout(200)
            pr2.click("#rpsPaper"); pr2.wait_for_timeout(600)
            win1 = pr1.evaluate("() => ({ phase: BANPICK.rps.state().phase, winner: BANPICK.rps.state().winner, sideHidden: document.querySelector('#rpsSideBtns').hidden, blue: document.querySelector('#rpsBluePick').textContent, red: document.querySelector('#rpsRedPick').textContent, step: document.querySelector('#rpsStep').textContent })")
            ok(cast_wait(pr2, "() => BANPICK.rps.state().phase === 'side' && BANPICK.rps.state().winner === 'blue'", 3000), "재대결 결과가 레드 화면에도 전파")
            win2 = pr2.evaluate("() => ({ sideHidden: document.querySelector('#rpsSideBtns').hidden, hint: document.querySelector('#rpsHint').textContent })")
            ok(win1["phase"] == "side" and win1["winner"] == "blue" and win1["sideHidden"] is False and win1["blue"] == "가위" and win1["red"] == "보" and "승리" in win1["step"] and win2["sideHidden"] is True and "건빡" in win2["hint"],
               "재대결 — 블루 가위 vs 레드 보 → 블루 승리 · 승자(블루)에게만 블루/레드 선택 버튼 · 레드는 대기 안내")
            shot(pr1, "af_06r_rps_winner_side_choice_1600x900.png")
            # 승리한 블루(건빡)가 '레드팀 선택' → 진영 스왑 + 자동 재준비 → 노밴 선언으로 진행
            pr1.click("#rpsSideRed")
            ok(cast_wait(pr1, "() => BANPICK.rps.done() && BANPICK.noban.pending() && BANPICK.noban.side() === 'blue'", 9000), "승자 진영 선택(레드) → 진영 스왑·자동 재준비 뒤 노밴 선언 단계로 진행 (블루 화면)")
            ok(cast_wait(pr2, "() => BANPICK.rps.done() && BANPICK.noban.pending() && BANPICK.noban.side() === 'blue'", 9000), "레드 화면도 진영 확정·노밴 선언 단계 동기화")
            pr1.wait_for_timeout(300); pr2.wait_for_timeout(300)
            sw1r = pr1.evaluate("""() => ({ rps: BANPICK.rps.state(), role: BANPICK.net.state().role, swapped: BANPICK.net.state().swapped, bc: BANPICK.net.state().blueCaptain, rc: BANPICK.net.state().redCaptain,
              bn: BANPICK.state().teams.blue.name, rn: BANPICK.state().teams.red.name, now: document.querySelector('#turnNow').textContent.trim(), gate: BANPICK.net.readyGateOpen(), started: BANPICK.net.state().started })""")
            sw2r = pr2.evaluate("() => ({ role: BANPICK.net.state().role, swapped: BANPICK.net.state().swapped, bc: BANPICK.net.state().blueCaptain, rc: BANPICK.net.state().redCaptain, side: BANPICK.noban.side() })")
            ok(sw1r["rps"]["phase"] == "done" and sw1r["rps"]["choice"] == "red" and sw1r["swapped"] is True and sw1r["role"] == "red" and sw2r["role"] == "blue"
               and sw1r["bc"] == "태웅" and sw1r["rc"] == "건빡" and sw2r["bc"] == "태웅" and sw2r["rc"] == "건빡"
               and sw1r["started"] is True and sw1r["gate"] is False and "태웅 팀 노밴 선언 차례" in sw1r["now"] and sw2r["side"] == "blue",
               "진영 선택 결과 — 블루=태웅 팀 · 레드=건빡 팀으로 스왑 · 새 블루(태웅)가 첫 노밴 선언 차례 (%s)" % sw1r["now"])
            shot(pr1, "af_06r_rps_after_side_choice_noban_1600x900.png")
            ok(len([e for e in rps_errs if e]) == 0, "AF-6R 가위바위보 경로 콘솔 오류 0 %s" % rps_errs[:2])
            pr1.close(); pr2.close(); c_r1.close(); c_r2.close()

            # AF-6 온라인 방 노밴룰 — 블루 가렌 공개가 레드 화면에 전파 → 레드가 보고 갈리오 공개 → 1밴페이즈 보호·차례 동기화
            QuietHandler.bp_api["rooms"].clear(); QuietHandler.bp_api["seq"] = 0
            c_o1 = nl_ctx(extra=DC_BLUE); c_o2 = nl_ctx(extra=DC_RED)
            po1 = c_o1.new_page(); po2 = c_o2.new_page(); afo_errs = []
            for pp in (po1, po2):
                pp.on("pageerror", lambda e: afo_errs.append(str(e)))
            po1.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            po1.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            po1.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            po1.wait_for_timeout(250)
            po1.click('#lbNoban .lb-opt[data-lbnoban="on"]'); po1.wait_for_timeout(120)
            po1.click("#onlineCreateBtn")
            po1.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            red6 = po1.evaluate("() => document.querySelector('#linkRed').value")
            po1.click("#onlineEnterBlue"); po1.wait_for_timeout(500)
            po2.goto(red6, wait_until="domcontentloaded", timeout=60000)
            po2.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            ok(cast_wait(po1, "() => BANPICK.net.state().redCaptain === '태웅'", 5000), "AF-6 온라인 방 — 노밴룰 켠 방 · 레드 입장(태웅) · 팀장명 자동 등록")
            po1.click("#readyBtn"); po1.wait_for_timeout(400); po2.click("#readyBtn")
            cast_wait(po1, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            cast_wait(po2, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            rps_quick(po1, po2)   # 양 팀장 입장 — 가위바위보(블루 승 → 블루 유지) 후 노밴 선언
            po1.wait_for_timeout(400); po2.wait_for_timeout(900)
            on0 = po1.evaluate("() => ({ rule: BANPICK.noban.rule(), pending: BANPICK.noban.pending(), side: BANPICK.noban.side(), bar: !document.querySelector('#nobanBar').hidden, declDis: document.querySelector('#nbDeclBtn').disabled, noDis: document.querySelector('#nbNoBtn').disabled, hint: document.querySelector('#nbHint').textContent, now: document.querySelector('#turnNow').textContent.trim() })")
            ok(cast_wait(po2, "() => BANPICK.noban.rule() && BANPICK.noban.pending() && BANPICK.noban.side() === 'blue' && !document.querySelector('#nobanBar').hidden", 4000), "레드 화면에도 방 규칙(노밴룰)·선언 단계가 동기화된다")
            on0r = po2.evaluate("() => ({ pending: BANPICK.noban.pending(), side: BANPICK.noban.side(), bar: !document.querySelector('#nobanBar').hidden, declDis: document.querySelector('#nbDeclBtn').disabled, noDis: document.querySelector('#nbNoBtn').disabled, hint: document.querySelector('#nbHint').textContent })")
            ok(on0["rule"] and on0["pending"] and on0["side"] == "blue" and on0["bar"] and on0["declDis"] is True and on0["noDis"] is False
               and on0r["pending"] and on0r["side"] == "blue" and on0r["bar"] and on0r["declDis"] is True and on0r["noDis"] is True and "블루팀" in on0r["hint"],
               "온라인 — 양쪽 화면 모두 노밴 선언 단계 · 블루(방장)만 선택 가능 · 레드 화면은 대기 안내 (%s)" % on0r["hint"])
            select_champ(po2, "Garen"); po2.wait_for_timeout(220)
            rblk6 = po2.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(rblk6["pending"] is None and "차례입니다" in rblk6["toast"], "레드 화면 — 블루 차례에는 노밴 선택 불가 (%s)" % rblk6["toast"])
            select_champ(po1, "Garen"); po1.wait_for_timeout(180)
            ok(cast_wait(po1, "() => BANPICK.state().pending === 'Garen' && document.querySelector('#nbDeclBtn').disabled === false && document.querySelector('#nbDeclBtn').textContent === '가렌 노밴 공개'", 2500),
               "블루 화면 — 그리드에서 가렌 선택 · '가렌 노밴 공개' 버튼 활성")
            shot(po1, "af_06_noban_online_declare_1600x900.png")
            po1.click("#nbDeclBtn")
            ok(cast_wait(po2, "() => BANPICK.noban.decl().blue === 'Garen' && BANPICK.noban.side() === 'red'", 5000), "블루 가렌 공개가 레드 화면에 전파 — 레드 카드에 '가렌' · 레드 차례")
            rdy = po2.evaluate("""() => ({ noDis: document.querySelector('#nbNoBtn').disabled, declDis: document.querySelector('#nbDeclBtn').disabled, blueTxt: document.querySelector('#nbBlueDecl').textContent,
              blue: document.querySelector('#nbCardBlue').dataset.state, step: document.querySelector('#nbStep').textContent, hint: document.querySelector('#nbHint').textContent,
              prot: [...document.querySelectorAll('#champGrid .champ.noban-protected')].map(e => e.dataset.champ) })""")
            ok(rdy["noDis"] is False and rdy["declDis"] is True and rdy["blueTxt"] == "가렌" and rdy["blue"] == "used" and "레드팀" in rdy["step"]
               and "블루 보호: 가렌" in rdy["hint"] and rdy["prot"] == ["Garen"],
               "레드 화면 — 블루 공개를 본 뒤에야 레드 선택 버튼 활성 · 가렌 보호 표시 ('보고 나서 공개')")
            select_champ(po2, "Garen"); po2.wait_for_timeout(200)
            dup6 = po2.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(dup6["pending"] is None and "보호한 챔피언" in dup6["toast"], "레드 화면 — 블루가 보호한 가렌 중복 선택 차단 (%s)" % dup6["toast"])
            select_champ(po2, "Galio"); po2.wait_for_timeout(180)
            ok(cast_wait(po2, "() => BANPICK.state().pending === 'Galio' && document.querySelector('#nbDeclBtn').disabled === false", 2500), "레드 화면 — 갈리오 선택 · 버튼 활성")
            po2.click("#nbDeclBtn")
            ok(cast_wait(po1, "() => BANPICK.noban.decl().blue === 'Garen' && BANPICK.noban.decl().red === 'Galio' && !BANPICK.noban.pending() && document.querySelector('#nobanBar').hidden", 5000),
               "레드 갈리오 공개 → 양쪽 선언 완료 · 선언 화면 닫힘(블루 화면)")
            po1.wait_for_timeout(700)
            st6 = po1.evaluate("""() => { const st = BANPICK.state().sets[0]; return { decl: st.noban, prot: BANPICK.noban.protectedIds(), blocksGaren: BANPICK.noban.blocksBan('Garen'), blocksGalio: BANPICK.noban.blocksBan('Galio'),
              now: document.querySelector('#turnNow').textContent.trim(), cap: document.querySelector('#turnCap').textContent, bar2: document.querySelector('#nobanBar').hidden,
              hudNb: document.querySelector('#nobanBadge').textContent, skipsB: st.skips.blue.slice(), skipsR: st.skips.red.slice(),
              protTiles: [...document.querySelectorAll('#champGrid .champ.noban-protected')].map(e => e.dataset.champ) }; }""")
            ok(st6["decl"] == {"blue": "Garen", "red": "Galio"} and st6["prot"] == ["Garen", "Galio"] and st6["blocksGaren"] and st6["blocksGalio"]
               and not any(st6["skipsB"]) and not any(st6["skipsR"]) and st6["bar2"] is True and "1밴 차례" in st6["now"] and "BAN 01" in st6["cap"]
               and st6["hudNb"] == "노밴: 가렌 · 갈리오" and st6["protTiles"] == ["Garen", "Galio"],
               "양쪽 선언 완료(블루 화면) — 1밴페이즈 정상 시작 · 가렌·갈리오 보호 배지 '%s' · %s" % (st6["hudNb"], st6["now"]))
            # 블루(건빡 팀) 1밴 — 가렌 차단 → 제드 정상 밴 → 레드 차례에 갈리오 차단
            select_champ(po1, "Garen"); po1.wait_for_timeout(180)
            b6 = po1.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent })")
            ok(b6["pending"] is None and b6["toast"] == "1밴페이즈 노밴 보호 챔피언입니다", "온라인 블루 1밴 — 가렌 클릭 차단 (%s)" % b6["toast"])
            select_champ(po1, "Zed"); po1.wait_for_timeout(180); po1.click("#confirmBtn"); po1.wait_for_timeout(500)
            po1.evaluate("() => window.BANPICK.cutin.close()")
            ok(cast_wait(po2, "() => BANPICK.state().sets[0].bans.blue[0] === 'Zed'", 5000), "블루 1밴(제드)이 레드 화면에도 반영")
            po2.wait_for_timeout(500)
            ok(cast_wait(po2, "() => BANPICK.noban.blocksBan('Garen') && BANPICK.noban.blocksBan('Galio')", 2500), "레드 화면 1밴페이즈 — 가렌·갈리오 보호 유지")
            select_champ(po2, "Galio"); po2.wait_for_timeout(200)
            b6r = po2.evaluate("() => ({ pending: BANPICK.state().pending, toast: document.querySelector('#toast').textContent, now: document.querySelector('#turnNow').textContent.trim() })")
            ok(b6r["pending"] is None and b6r["toast"] == "1밴페이즈 노밴 보호 챔피언입니다", "온라인 레드 1밴 — 갈리오 밴 차단 (%s · %s)" % (b6r["toast"], b6r["now"]))
            ok(len([e for e in afo_errs if e]) == 0, "AF-6 온라인 노밴 경로 콘솔 오류 0 %s" % afo_errs[:2])
            po1.close(); po2.close(); c_o1.close(); c_o2.close()

            # AF-7 순차 재생 큐 — 해설이 말하는 도중 다음 밴·픽이 와도 끊지 않고 뒤에 이어 붙여 재생
            commentary_reset()
            AF_CLOSE = {"ok": True, "source": "template+fish", "segments": [
                {"speaker": "ari", "text": "자, 양 팀 밴픽 완료! 해설석, 이 구도 어떻게 보십니까?", "audio_b64": voice_b64("close_ask_hee.mp3"), "mime": "audio/mpeg"},
                {"speaker": "hee", "text": "블루팀은 한타 조합, 레드팀은 포킹 조합입니다.", "audio_b64": voice_b64("close_comp_poke.mp3"), "mime": "audio/mpeg"},
                {"speaker": "ari", "text": "1세트 지금 시작하겠습니다!", "audio_b64": voice_b64("close_start_s1.mp3"), "mime": "audio/mpeg"}]}
            commentary_cfg(200, None, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, AF_CLOSE)))
            c_af7 = new_ctx(b, viewport={"width": 1600, "height": 900})
            c_af7.add_init_script("localStorage.setItem('sqgg_bp_bgm','0');")
            pgaf7, af7_errs = open_page(c_af7, url)
            pgaf7.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            cast_finish(pgaf7); cast_wait(pgaf7, "() => !BANPICK.cast.playing()", 1500)
            ok(pgaf7.evaluate("() => BANPICK.cast.queueMax().max") == 4, "순차 큐 대기 상한 = 4 (기본은 끊김 없음 · 아주 밀릴 때만 오래된 대기 턴을 건너뜀)")
            click_champ(pgaf7, "Zed"); pgaf7.wait_for_timeout(100); pgaf7.evaluate("() => window.BANPICK.cutin.close()")
            ok(cast_wait(pgaf7, "() => BANPICK.cast.currentId() === 'turn_live_1' && BANPICK.cast.playing()", 2500), "AF-7 1턴(제드) 실시간 해설 재생 시작")
            t7a = pgaf7.evaluate(TURN_JS)
            pgaf7.evaluate("() => document.querySelector('#champGrid .champ[data-champ=\"Ahri\"]').click()")
            pgaf7.wait_for_timeout(130)
            pgaf7.evaluate("() => { const b = document.querySelector('#confirmBtn'); if (b) b.click(); }")
            ok(cast_wait(pgaf7, "() => BANPICK.cast.queueFull().length >= 1", 2000), "아직 1턴이 말하는 중에 다음 밴(아리) 확정 — 재생 중인 해설은 두고 대기열에 추가")
            q7 = pgaf7.evaluate("() => ({ curId: BANPICK.cast.currentId(), playing: BANPICK.cast.playing(), queue: BANPICK.cast.queueFull(), turn: BANPICK.cast.turn() })")
            ok(q7["curId"] == "turn_live_1" and q7["playing"] and q7["turn"]["text"] == t7a["text"] and len(q7["queue"]) >= 1,
               "재생 중인 해설을 강제로 끊지 않는다 — 현재=%s 유지 · 대기열 %d개 (다음: %s) [playing=%s status=%s curText=%r]" % (q7["curId"], len(q7["queue"]), [(x["cue"], x["id"]) for x in q7["queue"]], q7["playing"], q7["turn"]["status"], q7["turn"]["text"]))
            ok(len(turn_reqs()) == 2, "다음 밴(아리) 해설 요청도 즉시 나간다 (%d회)" % len(turn_reqs()))
            pgaf7.evaluate("() => window.BANPICK.cutin.close()")
            cast_finish(pgaf7)
            ok(cast_wait(pgaf7, "() => BANPICK.cast.currentId() === 'turn_live_2' && BANPICK.cast.playing()", 2500), "1턴 종료 → 대기열에 있던 2턴(아리)이 끊김 없이 이어서 재생 (current=%s)" % pgaf7.evaluate("() => BANPICK.cast.currentId()"))
            t7b = pgaf7.evaluate(TURN_JS)
            ok("아리" in t7b["text"] and t7b["txt"] == t7b["text"] and "live" in t7b["cls"].split() and t7b["state"] == "LIVE",
               "2턴 재생과 동시에 1줄 티커도 2턴 멘트로 교체 · LIVE (%s)" % t7b["txt"])
            cast_finish(pgaf7); cast_wait(pgaf7, "() => !BANPICK.cast.playing()", 1500)
            pgaf7.evaluate("() => window.BANPICK.cutin.close()")
            # 느린 응답(0.35초)에서 6턴을 몰아 확정 — 재생 중인 해설은 유지하고 대기 자리표시는 상한 이하로만 쌓는다
            commentary_reset()
            commentary_cfg(200, None, delay=0.35, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, AF_CLOSE)))
            nprev7 = len(turn_reqs())
            avs7 = pgaf7.evaluate("() => [...document.querySelectorAll('#champGrid .champ:not(.used):not(.locked):not(.hide)')].map(e => e.dataset.champ).slice(0, 6)")
            for cid7 in avs7:
                pgaf7.evaluate("(c) => document.querySelector('#champGrid .champ[data-champ=\"' + c + '\"]').click()", cid7)
                pgaf7.wait_for_timeout(70)
                pgaf7.evaluate("() => { const b = document.querySelector('#confirmBtn'); if (b) b.click(); }")
                pgaf7.wait_for_timeout(90)
            pgaf7.evaluate("() => window.BANPICK.cutin.close()")
            pgaf7.wait_for_timeout(250)
            b7 = pgaf7.evaluate("() => ({ curId: BANPICK.cast.currentId(), playing: BANPICK.cast.playing(), pending: BANPICK.cast.pendingCount(), qlen: BANPICK.cast.queueFull().length, max: BANPICK.cast.queueMax(), status: BANPICK.cast.turn().status, q: BANPICK.cast.queueFull().map(x => [x.cue, x.id, x.pending]) })")
            ok(len(turn_reqs()) == nprev7 + 6, "몰아 확정한 6턴 모두 해설 요청 (%d회)" % (len(turn_reqs()) - nprev7))
            ok(b7["playing"] and str(b7["curId"]).startswith("turn_live_") and b7["pending"] <= b7["max"]["max"] and b7["qlen"] <= b7["max"]["max"] + 1,
               "느린 응답에서 6턴을 몰아 확정해도 재생 중인 해설은 끊기지 않고, 대기 자리표시·대기열은 상한 이하로만 유지된다 (current=%s · pending %d · queue %d / max %d · %s)" % (b7["curId"], b7["pending"], b7["qlen"], b7["max"]["max"], b7.get("q")))
            for _ in range(16):
                if not pgaf7.evaluate("() => BANPICK.cast.playing() || BANPICK.cast.pendingCount() > 0"):
                    break
                cast_finish(pgaf7, wait_ms=140); pgaf7.wait_for_timeout(260)
            pgaf7.wait_for_timeout(500)
            e7 = pgaf7.evaluate("() => ({ playing: BANPICK.cast.playing(), pending: BANPICK.cast.pendingCount(), qlen: BANPICK.cast.queueFull().length, status: BANPICK.cast.turn().status, cur: BANPICK.cast.currentId() })")
            ok(not e7["playing"] and e7["pending"] == 0, "밀린 대기열을 끝까지 재생하면 큐가 비고 멈춘다 (playing=%s · pending=%s · queue=%s · status=%s)" % (e7["playing"], e7["pending"], e7["qlen"], e7["status"]))
            ok(len([e for e in af7_errs if e.startswith("pageerror")]) == 0, "AF-7 콘솔 오류 0 %s" % af7_errs[:2])
            pgaf7.close(); c_af7.close()
            commentary_reset()

            # ── AF-8 노밴 컷인 연출·해설 연동 ───────────────────────────
            # 노밴 챔피언 공개 → 황금 방패 NO-BAN PROTECT 컷인(스플래시 얼굴 중심 · 팀 배지 · 큰 챔피언명 · 1밴페이즈 밴 금지 · 약 2초)
            #   · X(노밴 사용 안 함) → 미니 배너 NO-BAN PASS · X / 노밴 미사용
            #   · action:"noban" 해설 페이로드(5인 로스터) + 봇 응답 실패 시 로컬 폴백 멘트를 순차 큐에 넣어 1밴 해설이 노밴 해설을 끊지 않는다
            #   · 연출 OFF → 컷인 없이 즉시 다음 상태 · 온라인 방에서는 상대 화면에도 1회만 재생(중복 방지)
            print("[AF-8] 노밴 컷인 연출·해설 연동")
            commentary_reset()
            commentary_cfg(200, None, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, {"ok": True, "source": "template_only", "segments": []})))
            CAST_FX_ON = "localStorage.setItem('sqgg_bp_cast','1'); localStorage.setItem('sqgg_bp_fx','1');"
            c_af8 = nl_ctx(extra=CAST_FX_ON)
            pgaf8, af8_errs = open_page(c_af8, base + PAGE)
            pgaf8.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgaf8.wait_for_timeout(250)
            pgaf8.click("#lobbyStart"); pgaf8.wait_for_timeout(450)
            pgaf8.evaluate("""() => {
              ['건빡','태웅','하윤','무빙','준'].forEach((n, i) => BANPICK.roster.set('blue', i, n, []));
              ['루나','아리','루시','노아','유미'].forEach((n, i) => BANPICK.roster.set('red', i, n, []));
            }""")
            pgaf8.wait_for_timeout(120)
            select_champ(pgaf8, "Garen"); pgaf8.wait_for_timeout(180)
            t8_click = time.time()
            pgaf8.click("#nbDeclBtn")
            ok(cast_wait(pgaf8, "() => BANPICK.cutin.visible() && BANPICK.cutin.current() && BANPICK.cutin.current().kind === 'noban'", 2000), "노밴 챔피언 공개 → NO-BAN 컷인 표시")
            pgaf8.wait_for_timeout(560)
            n8 = pgaf8.evaluate("""() => { const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard'), img = document.querySelector('#cutinImg');
              const r = card.getBoundingClientRect(), sh = document.querySelector('#cutinShield').getBoundingClientRect(), nm = document.querySelector('#cutinName').getBoundingClientRect(), bd = document.querySelector('#cutinNoBadge').getBoundingClientRect();
              return { hidden: el.hidden, kind: el.dataset.kind, side: el.dataset.side, cur: BANPICK.cutin.current(),
                w: Math.round(r.width), h: Math.round(r.height), name: document.querySelector('#cutinName').textContent,
                badge: document.querySelector('#cutinNoBadge').textContent, badgeDisp: getComputedStyle(document.querySelector('#cutinNoBadge')).display,
                cap: document.querySelector('#cutinCap').textContent, team: document.querySelector('#cutinTeam').textContent,
                label: document.querySelector('#cutinNoLabel').textContent, labelDisp: getComputedStyle(document.querySelector('#cutinNoLabel')).display,
                shieldDisp: getComputedStyle(document.querySelector('#cutinShield')).display, shieldTxt: document.querySelector('#cutinShield').textContent.trim(),
                src: img.getAttribute('src'), nat: img.naturalWidth, natH: img.naturalHeight, objFit: getComputedStyle(img).objectFit, objectPos: getComputedStyle(img).objectPosition,
                imgStyle: img.getAttribute('style') || '',
                cardShadow: getComputedStyle(card).boxShadow, dur: BANPICK.cutin.nobanDuration, passDur: BANPICK.cutin.passDuration,
                shieldRelTop: (sh.top - r.top) / r.height, shieldRelBot: (sh.bottom - r.top) / r.height, shieldCx: Math.round(sh.left + sh.width / 2), cardCx: Math.round(r.left + r.width / 2), shieldW: Math.round(sh.width), shieldH: Math.round(sh.height), shieldBottom: Math.round(sh.bottom),
                nameTop: Math.round(nm.top), badgeRelBot: (bd.bottom - r.top) / r.height, badgeRelTop: (bd.top - r.top) / r.height,
                fx: BANPICK.cutin.fx.stats(), cls: el.className, persp: getComputedStyle(el).perspective, stage: getComputedStyle(document.querySelector('#cutinStage')).transformStyle,
                anim: getComputedStyle(card).animationName, raysAnim: getComputedStyle(document.querySelector('#cutinRays')).animationName,
                slashDisp: getComputedStyle(document.querySelector('#cutinSlash')).display,
                decl: BANPICK.noban.decl(), pending: BANPICK.noban.side(), nbfx: BANPICK.noban.fxCount(), toast: document.querySelector('#toast').textContent };
            }""")
            ok(not n8["hidden"] and n8["kind"] == "noban" and n8["side"] == "blue" and n8["cur"].get("kind") == "noban" and n8["cur"].get("id") == "Garen",
               "블루 가렌 노밴 공개 → NO-BAN 컷인(kind=noban · side=blue · Garen) 표시")
            ok(n8["name"] == "가렌" and n8["badge"] == "BLUE TEAM · NO-BAN" and n8["badgeDisp"] != "none" and n8["cap"] == "NO-BAN" and n8["team"] == "블루팀",
               "컷인 상단 팀 배지 '%s' · 하단 '%s / NO-BAN / %s'" % (n8["badge"], n8["team"], n8["name"]))
            ok(n8["label"] == "1밴페이즈 밴 금지" and n8["labelDisp"] != "none" and n8["shieldDisp"] != "none" and "NO-BAN PROTECT" in n8["shieldTxt"],
               "황금 방패 배지(NO-BAN PROTECT) · '1밴페이즈 밴 금지' 라벨 표시")
            ok(n8["src"] == "https://ddragon.leagueoflegends.com/cdn/img/champion/loading/Garen_0.jpg" and n8["nat"] == 308 and n8["natH"] == 560 and n8["objFit"] == "cover" and n8["objectPos"] == "50% 16%" and n8["imgStyle"] == "",
               "노밴도 밴/픽과 같은 세로 로딩 일러스트(308×560) — 카드 3:5 에 cover · 얼굴 중심 object-position 50%% 16%% (%s · nat=%dx%d)" % (n8["objectPos"], n8["nat"], n8["natH"]))
            ok(n8["shieldRelTop"] >= 0.62 and n8["shieldRelBot"] <= 0.86 and abs(n8["shieldCx"] - n8["cardCx"]) <= 2 and n8["shieldW"] <= 170 and n8["shieldH"] <= 40,
               "황금 방패 배지 — 얼굴 영역(상단~중앙)을 피해 하단 %.0f%%~%.0f%% 에 컴팩트 가로 배지(%dx%d)로 중앙 정렬" % (n8["shieldRelTop"] * 100, n8["shieldRelBot"] * 100, n8["shieldW"], n8["shieldH"]))
            ok(n8["shieldBottom"] <= n8["nameTop"] - 4, "방패 배지(하단 %d)는 챔피언 이름(%d)보다 위에 — 이름 플레이트를 가리지 않는다" % (n8["shieldBottom"], n8["nameTop"]))
            ok(n8["badgeRelTop"] <= 0.05 and n8["badgeRelBot"] <= 0.12, "팀 배지 — 상단 %.0f%%~%.0f%% (얼굴과 분리)" % (n8["badgeRelTop"] * 100, n8["badgeRelBot"] * 100))
            ok(abs(n8["w"] - 300) <= 2 and abs(n8["h"] - 500) <= 2 and "242, 210, 122" in n8["cardShadow"], "컷인 카드 300×500 · 황금 방패 테마 글로우")
            ok(n8["dur"] == 2000 and n8["passDur"] == 1500, "노밴 컷인 길이 2.0초(약 s) · X 미니 배너 1.5초 → 약 1.8~2.2초 요구 충족")
            ok("show" in n8["cls"].split() and "shake" in n8["cls"].split() and n8["persp"] != "none" and n8["stage"] == "preserve-3d" and "cutNobanIn" in n8["anim"],
               "노밴 3D 스프링 등장(perspective %s · %s · %s) + 화면 셰이크" % (n8["persp"], n8["stage"], n8["anim"]))
            ok(n8["fx"]["active"] is True and n8["fx"]["kind"] == "noban" and n8["fx"]["frames"] > 0 and n8["fx"]["pixels"] > 0 and n8["fx"]["particles"] >= 60 and n8["raysAnim"] != "none",
               "노밴 황금 결계 FX — 회전 마법진 Canvas(파티클 %d · 프레임 %d · 픽셀 %d) + 방사형 빛줄기" % (n8["fx"]["particles"], n8["fx"]["frames"], n8["fx"]["pixels"]))
            ok(n8["decl"] == {"blue": "Garen", "red": None} and n8["pending"] == "red" and "1밴페이즈 동안 양 팀 밴 금지" in n8["toast"],
               "컷인 연출 중에도 상태는 즉시 반영 — 블루 가렌 공개 · 레드 차례 대기")
            shot(pgaf8, "ae_01_noban_cutin_blue_garen_1600x900.png")
            pgaf8.wait_for_function("() => !BANPICK.cutin.visible()", timeout=4000)
            t8_auto = time.time() - t8_click
            ok(1.75 <= t8_auto <= 2.45, "노밴 컷인 자동 닫힘 약 2초 (%.2f초 · 입장 0.36초 + 유지 + 0.24초 페이드아웃)" % t8_auto)
            n8d = pgaf8.evaluate("() => ({ fx: BANPICK.cutin.fx.stats(), cls: document.querySelector('#cutin').className })")
            ok(n8d["fx"]["active"] is False and n8d["fx"]["particles"] == 0 and n8d["fx"]["pixels"] == 0 and "show" not in n8d["cls"].split() and "shake" not in n8d["cls"].split(),
               "노밴 컷인 자동 닫힘 → rAF 취소·파티클 정리·캔버스 clear (누수 0)")
            # 해설 호출 페이로드 — mode:turn · action:noban · champion · turnNumber 1 · team/opponent · 5인 로스터 전체
            ok(cast_wait(pgaf8, "() => String(BANPICK.cast.currentId() || '').indexOf('noban_live_') === 0 && BANPICK.cast.playing()", 2500), "노밴 해설 봇 응답 재생 (%s)" % pgaf8.evaluate("() => BANPICK.cast.currentId()"))
            nb8 = [r for r in turn_reqs() if r.get("action") == "noban"]
            ok(len(nb8) == 1, "노밴 공개 1회당 해설 요청 1회 (%d회)" % len(nb8))
            p8 = nb8[0] if nb8 else {}
            ok(p8.get("mode") == "turn" and p8.get("action") == "noban" and p8.get("champion") == "가렌" and p8.get("turnNumber") == 1
               and p8.get("team") == "블루팀" and p8.get("opponent") == "레드팀" and p8.get("nobanUsed") is True,
               "action:noban 페이로드 — mode:turn · champion=가렌 · turnNumber=1 · team/opponent (%s vs %s)" % (p8.get("team"), p8.get("opponent")))
            ok([x.get("name") for x in (p8.get("teamRoster") or [])] == ["건빡", "태웅", "하윤", "무빙", "준"]
               and [x.get("name") for x in (p8.get("opponentRoster") or [])] == ["루나", "아리", "루시", "노아", "유미"],
               "5인 로스터 전체 전송 — teamRoster(%d명) · opponentRoster(%d명)" % (len(p8.get("teamRoster") or []), len(p8.get("opponentRoster") or [])))
            t8s = pgaf8.evaluate(TURN_JS)
            ok("가렌" in t8s["text"] and t8s["txt"] == t8s["text"] and t8s["live"] is True,
               "봇 응답 멘트가 1줄 LIVE COMMENTARY 티커에 표시 (%r)" % t8s["text"][:40])
            pgaf8.evaluate("() => BANPICK.cast.advance()")
            cast_wait(pgaf8, "() => !BANPICK.cast.playing()", 1500)
            # X(노밴 사용 안 함) → 미니 배너 + 로컬 폴백 멘트를 순차 큐로 · 1밴 해설이 노밴 해설을 끊지 않음
            commentary_reset()
            ok(pgaf8.evaluate("() => BANPICK.noban.fallbackText('blue', 'Garen')") == "블루팀이 가렌을 노밴으로 묶어 둡니다! 1밴페이즈 동안 양 팀 모두 밴할 수 없습니다.",
               "로컬 폴백 멘트(챔피언) — '%s'" % pgaf8.evaluate("() => BANPICK.noban.fallbackText('blue', 'Garen')"))
            ok(pgaf8.evaluate("() => BANPICK.noban.fallbackText('red', false)") == "레드팀이 노밴을 사용하지 않고 X를 선언합니다.",
               "로컬 폴백 멘트(X) — '%s'" % pgaf8.evaluate("() => BANPICK.noban.fallbackText('red', false)"))
            pgaf8.click("#nbNoBtn")
            ok(cast_wait(pgaf8, "() => BANPICK.cutin.visible() && BANPICK.cutin.current() && BANPICK.cutin.current().kind === 'nobanx'", 2000), "레드 노밴 X 공개 → NO-BAN PASS 미니 컷인 표시")
            pgaf8.wait_for_timeout(260)
            x8 = pgaf8.evaluate("""() => { const el = document.querySelector('#cutin'), card = document.querySelector('#cutinCard'); const r = card.getBoundingClientRect();
              return { y: window.innerHeight, w: Math.round(r.width), h: Math.round(r.height), kind: el.dataset.kind, side: el.dataset.side, cur: BANPICK.cutin.current(),
                title: document.querySelector('#cutinPass .cp-title').textContent, sub: document.querySelector('#cutinPass .cp-sub').textContent,
                team: document.querySelector('#cutinPassTeam').textContent, passDisp: getComputedStyle(document.querySelector('#cutinPass')).display,
                footDisp: getComputedStyle(document.querySelector('#cutinFoot')).display, decl: BANPICK.noban.decl(), now: document.querySelector('#turnNow').textContent.trim(),
                fx: BANPICK.cutin.fx.stats(), cls: el.className, raysDisp: getComputedStyle(document.querySelector('#cutinRays')).display, slashDisp: getComputedStyle(document.querySelector('#cutinSlash')).display };
            }""")
            ok(x8["kind"] == "nobanx" and x8["side"] == "red" and x8["cur"].get("decl") is False and x8["title"] == "NO-BAN PASS · X" and x8["sub"] == "노밴 미사용" and x8["team"] == "RED TEAM · NO-BAN" and x8["passDisp"] != "none" and x8["footDisp"] == "none",
               "X 미니 배너 — 'NO-BAN PASS · X' · '노밴 미사용' · '%s'" % x8["team"])
            ok(x8["w"] <= 520 and x8["h"] <= 220 and x8["decl"] == {"blue": "Garen", "red": False} and "1밴 차례" in x8["now"],
               "X 배너는 작은 카드(%dx%d) · 양 팀 공개 완료 즉시 1밴페이즈 시작 (%s)" % (x8["w"], x8["h"], x8["now"]))
            ok(x8["fx"]["active"] is False and x8["raysDisp"] == "none" and x8["slashDisp"] == "none" and "shake" not in x8["cls"].split(),
               "X 미니 배너는 깔끔한 플래시만 — Canvas·빛줄기·슬래시·셰이크 생략")
            shot(pgaf8, "ae_02_noban_x_pass_red_1600x900.png")
            ok(cast_wait(pgaf8, "() => String(BANPICK.cast.currentId() || '').indexOf('noban_fb_') === 0 && BANPICK.cast.playing()", 2500), "봇 응답 실패/대기 → 로컬 폴백 멘트가 순차 큐에서 재생 (noban_fb)")
            fb8 = pgaf8.evaluate(TURN_JS)
            ok(fb8["text"] == "레드팀이 노밴을 사용하지 않고 X를 선언합니다." and fb8["txt"] == fb8["text"] and fb8["state"] == "LIVE",
               "X 로컬 폴백 멘트가 티커에 LIVE 로 표시 (%r)" % fb8["text"])
            nb8b = [r for r in turn_reqs() if r.get("action") == "noban"]
            ok(len(nb8b) == 1 and nb8b[0].get("champion") == "" and nb8b[0].get("turnNumber") == 2 and nb8b[0].get("team") == "레드팀" and nb8b[0].get("opponent") == "블루팀" and nb8b[0].get("nobanUsed") is False,
               "action:noban X 페이로드 — champion='' · turnNumber=2 · team=레드팀 · nobanUsed=false")
            fb_id8 = pgaf8.evaluate("() => BANPICK.cast.currentId()")
            # 노밴 폴백이 말하는 도중 1밴(제드) 확정 → 노밴 해설은 절대 끊기지 않고 1밴 해설·open 이 뒤에 붙는다
            pgaf8.evaluate("() => window.BANPICK.cutin.close()")
            select_champ(pgaf8, "Zed"); pgaf8.wait_for_timeout(150); pgaf8.click("#confirmBtn"); pgaf8.wait_for_timeout(180)
            cut8 = pgaf8.evaluate("() => ({ curId: BANPICK.cast.currentId(), playing: BANPICK.cast.playing(), txt: BANPICK.cast.turn().text, q: BANPICK.cast.queueFull().map(x => [x.cue, x.id, x.pending]), bansB: BANPICK.state().sets[0].bans.blue.slice() })")
            ok(cut8["curId"] == fb_id8 and cut8["playing"] is True and cut8["txt"] == "레드팀이 노밴을 사용하지 않고 X를 선언합니다." and cut8["bansB"][0] == "Zed",
               "1밴(제드) 확정 순간에도 재생 중인 노밴 폴백 해설을 끊지 않는다 (current=%s 유지 · %s)" % (cut8["curId"], cut8["txt"][:24]))
            ok(len(cut8["q"]) >= 1 and any(x[0] == "open" for x in cut8["q"]), "노밴 해설 뒤에 밴픽 시작(open)·1밴 해설이 순차 큐로 이어진다 (%s)" % cut8["q"])
            # 노밴 컷인 눈 검증용 추가 컷 — 갈리오·아리도 얼굴이 황금 결계에 가리지 않고 상단~중앙에 선명하게 나오는지
            pgaf8.evaluate("() => window.BANPICK.cutin.close()")
            pgaf8.wait_for_timeout(80)
            for cid, fnm in (("Galio", "ae_01b_noban_cutin_blue_galio_1600x900.png"), ("Ahri", "ae_01c_noban_cutin_blue_ahri_1600x900.png")):
                pgaf8.evaluate("(c) => BANPICK.cutin.showNoban('blue', c)", cid)
                pgaf8.wait_for_timeout(560)
                shot(pgaf8, fnm)
                pgaf8.evaluate("() => window.BANPICK.cutin.close()")
                pgaf8.wait_for_timeout(100)
            ok(len([e for e in af8_errs if e]) == 0, "AF-8 콘솔 오류 0 %s" % af8_errs[:2])
            pgaf8.close(); c_af8.close()

            # AF-9 노밴 컷인 — 연출 OFF 면 컷인 없이 즉시 진행 · ON 이면 챔피언 폴백 멘트도 순차 큐로 재생
            commentary_reset()   # 기본 목 template_only → 로컬 폴백
            c_af9 = nl_ctx(extra=CAST_FX_ON)
            pgaf9, af9_errs = open_page(c_af9, base + PAGE)
            pgaf9.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgaf9.wait_for_timeout(250)
            pgaf9.click("#lobbyStart"); pgaf9.wait_for_timeout(400)
            pgaf9.click("#fxBtn"); pgaf9.wait_for_timeout(120)
            ok(pgaf9.get_attribute("#fxBtn", "aria-pressed") == "false" and pgaf9.evaluate("() => localStorage.getItem('sqgg_bp_fx')") == "0" and pgaf9.evaluate("() => BANPICK.fx.on()") is False,
               "AF-9 연출 OFF 토글")
            select_champ(pgaf9, "Garen"); pgaf9.wait_for_timeout(160); pgaf9.click("#nbDeclBtn"); pgaf9.wait_for_timeout(260)
            off9 = pgaf9.evaluate("() => ({ hidden: document.querySelector('#cutin').hidden, vis: BANPICK.cutin.visible(), cur: BANPICK.cutin.current(), decl: BANPICK.noban.decl(), side: BANPICK.noban.side(), fx: BANPICK.noban.fxCount() })")
            ok(off9["hidden"] is True and off9["vis"] is False and off9["cur"] is None and off9["decl"] == {"blue": "Garen", "red": None} and off9["side"] == "red",
               "연출 OFF — 블루 가렌 노밴 공개 시 컷인 없이 즉시 다음 상태(레드 차례)로 진행")
            pgaf9.click("#nbNoBtn"); pgaf9.wait_for_timeout(260)
            off9b = pgaf9.evaluate("() => ({ hidden: document.querySelector('#cutin').hidden, vis: BANPICK.cutin.visible(), decl: BANPICK.noban.decl(), now: document.querySelector('#turnNow').textContent.trim() })")
            ok(off9b["hidden"] is True and off9b["vis"] is False and off9b["decl"] == {"blue": "Garen", "red": False} and "1밴 차례" in off9b["now"],
               "연출 OFF — 레드 X 공개도 미니 배너 없이 즉시 1밴페이즈 시작 (%s)" % off9b["now"])
            ok(len([e for e in af9_errs if e]) == 0, "AF-9 콘솔 오류 0 %s" % af9_errs[:2])
            pgaf9.close(); c_af9.close()

            # AF-10 노밴 컷인 ON + template_only → 챔피언 로컬 폴백 멘트 순차 큐 재생
            commentary_reset()
            c_af10 = nl_ctx(extra=CAST_FX_ON)
            pgaf10, af10_errs = open_page(c_af10, base + PAGE)
            pgaf10.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pgaf10.wait_for_timeout(250)
            pgaf10.click("#lobbyStart"); pgaf10.wait_for_timeout(400)
            select_champ(pgaf10, "Garen"); pgaf10.wait_for_timeout(160); pgaf10.click("#nbDeclBtn")
            fb10 = "블루팀이 가렌을 노밴으로 묶어 둡니다! 1밴페이즈 동안 양 팀 모두 밴할 수 없습니다."
            ok(cast_wait(pgaf10, "() => String(BANPICK.cast.currentId() || '').indexOf('noban_fb_') === 0 && BANPICK.cast.playing()", 2500), "AF-10 봇 응답 실패(template_only) → 챔피언 로컬 폴백 멘트 재생")
            f10 = pgaf10.evaluate(TURN_JS)
            ok(f10["text"] == fb10 and f10["txt"] == fb10 and f10["state"] == "LIVE" and f10["live"] is True, "챔피언 폴백 멘트 — %r" % f10["text"])
            ok(pgaf10.evaluate("() => BANPICK.cutin.visible() && BANPICK.cutin.current().kind === 'noban'"), "AF-10 컷인과 폴백 해설이 함께 재생")
            shot(pgaf10, "ae_04_noban_fallback_playing_1600x900.png")
            ok(len([e for e in af10_errs if e]) == 0, "AF-10 콘솔 오류 0 %s" % af10_errs[:2])
            pgaf10.close(); c_af10.close()

            # AF-11 온라인 방 노밴 컷인 동기화 — 상대 공개도 내 화면에 1회만 재생(중복 방지) · 양 팀 공개 후 1밴페이즈
            QuietHandler.bp_api["rooms"].clear(); QuietHandler.bp_api["seq"] = 0
            commentary_reset()
            commentary_cfg(200, None, router=lambda j: (turn_body(j) if j.get("mode") == "turn" else (200, {"ok": True, "source": "template_only", "segments": []})))
            DC_B8 = "localStorage.setItem('sgg_dc', JSON.stringify({id:'u-blue', name:'건빡', token:'tok', exp:Date.now()+86400000}));"
            DC_R8 = "localStorage.setItem('sgg_dc', JSON.stringify({id:'u-red', name:'태웅', token:'tok', exp:Date.now()+86400000}));"
            c_n1 = nl_ctx(extra=DC_B8 + CAST_FX_ON); c_n2 = nl_ctx(extra=DC_R8 + CAST_FX_ON)
            pn1 = c_n1.new_page(); pn2 = c_n2.new_page(); af11_errs = []
            for pp in (pn1, pn2):
                pp.on("pageerror", lambda e: af11_errs.append(str(e)))
            pn1.goto(base + PAGE, wait_until="domcontentloaded", timeout=60000)
            pn1.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            pn1.wait_for_function("() => BANPICK.cast.loaded()", timeout=5000)
            pn1.wait_for_timeout(250)
            pn1.click("#onlineCreateBtn")
            pn1.wait_for_function("() => document.querySelector('#linkRed').value.indexOf('role=red') > 0", timeout=6000)
            red11 = pn1.evaluate("() => document.querySelector('#linkRed').value")
            pn1.click("#onlineEnterBlue"); pn1.wait_for_timeout(500)
            pn2.goto(red11, wait_until="domcontentloaded", timeout=60000)
            pn2.wait_for_function("() => document.querySelectorAll('#champGrid .champ').length > 100", timeout=30000)
            cast_wait(pn1, "() => BANPICK.net.state().redCaptain === '태웅'", 5000)
            pn1.click("#readyBtn"); pn1.wait_for_timeout(400); pn2.click("#readyBtn")
            cast_wait(pn1, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            cast_wait(pn2, "() => BANPICK.net.state().started && !BANPICK.net.readyGateOpen()", 5000)
            rps_quick(pn1, pn2)
            cast_wait(pn1, "() => BANPICK.noban.pending() && BANPICK.noban.side() === 'blue'", 5000)
            cast_wait(pn2, "() => BANPICK.noban.pending() && BANPICK.noban.side() === 'blue'", 5000)
            pn1.wait_for_timeout(250); pn2.wait_for_timeout(250)
            select_champ(pn1, "Garen"); pn1.wait_for_timeout(180); pn1.click("#nbDeclBtn")
            ok(cast_wait(pn1, "() => BANPICK.cutin.visible() && BANPICK.cutin.current() && BANPICK.cutin.current().kind === 'noban' && BANPICK.cutin.current().side === 'blue'", 2500),
               "AF-11 온라인 — 블루(건빡) 가렌 공개 → 블루 화면 컷인 재생")
            ok(cast_wait(pn2, "() => BANPICK.cutin.visible() && BANPICK.cutin.current() && BANPICK.cutin.current().kind === 'noban' && BANPICK.cutin.current().side === 'blue' && BANPICK.cutin.current().id === 'Garen'", 5000),
               "블루 가렌 공개 → 레드 화면에서도 같은 NO-BAN 컷인 1회 재생")
            pn2.wait_for_timeout(430)
            r11 = pn2.evaluate("() => ({ badge: document.querySelector('#cutinNoBadge').textContent, name: document.querySelector('#cutinName').textContent, label: document.querySelector('#cutinNoLabel').textContent })")
            ok(r11["badge"] == "BLUE TEAM · NO-BAN" and r11["name"] == "가렌" and r11["label"] == "1밴페이즈 밴 금지", "레드 화면 컷인 내용 — '%s' · %s · '%s'" % (r11["badge"], r11["name"], r11["label"]))
            shot(pn2, "ae_03_online_red_sees_blue_noban_cutin_1600x900.png")
            pn1.wait_for_timeout(250)
            ok(pn1.evaluate("() => BANPICK.noban.fxCount()") == 1 and pn2.evaluate("() => BANPICK.noban.fxCount()") == 1, "양쪽 화면 모두 노밴 컷인·해설 1회씩만 재생 (fxCount 블루=%d 레드=%d)" % (pn1.evaluate("() => BANPICK.noban.fxCount()"), pn2.evaluate("() => BANPICK.noban.fxCount()")))
            pn1.wait_for_function("() => !BANPICK.cutin.visible()", timeout=4000)
            pn2.wait_for_function("() => !BANPICK.cutin.visible()", timeout=4000)
            pn1.wait_for_timeout(1700); pn2.wait_for_timeout(1700)
            nb11a = [r for r in turn_reqs() if r.get("action") == "noban"]
            ok(pn1.evaluate("() => !BANPICK.cutin.visible() && BANPICK.noban.fxCount() === 1") and pn2.evaluate("() => !BANPICK.cutin.visible() && BANPICK.noban.fxCount() === 1") and len(nb11a) == 2,
               "폴링이 이어져도 같은 선언은 다시 재생되지 않는다 (컷인 닫힘 유지 · fxCount 1 · action:noban 요청 %d회 = 화면당 1회)" % len(nb11a))
            select_champ(pn2, "Galio"); pn2.wait_for_timeout(180); pn2.click("#nbDeclBtn")
            ok(cast_wait(pn2, "() => BANPICK.cutin.visible() && BANPICK.cutin.current() && BANPICK.cutin.current().kind === 'noban' && BANPICK.cutin.current().side === 'red' && BANPICK.cutin.current().id === 'Galio'", 2500),
               "AF-11 온라인 — 레드(태웅) 갈리오 공개 → 레드 화면 컷인 재생")
            ok(cast_wait(pn1, "() => BANPICK.cutin.visible() && BANPICK.cutin.current() && BANPICK.cutin.current().kind === 'noban' && BANPICK.cutin.current().side === 'red' && BANPICK.cutin.current().id === 'Galio'", 5000),
               "레드 갈리오 공개 → 블루 화면에서도 컷인 재생 후 1밴페이즈 시작")
            pn1.wait_for_timeout(450)
            shot(pn1, "ae_03b_online_blue_sees_red_noban_cutin_1600x900.png")
            pn1.wait_for_timeout(350)
            nb11b = [r for r in turn_reqs() if r.get("action") == "noban"]
            ok(len(nb11b) == 4 and pn1.evaluate("() => BANPICK.noban.fxCount()") == 2 and pn2.evaluate("() => BANPICK.noban.fxCount()") == 2,
               "레드 공개도 양쪽 화면에서 1회씩만 (fxCount 2·2 · action:noban 요청 총 %d회)" % len(nb11b))
            red11p = [r for r in nb11b if r.get("turnNumber") == 2 and r.get("champion") == "갈리오"]
            ok(len(red11p) == 2 and all(r.get("team") == "태웅 팀" and r.get("opponent") == "건빡 팀" and r.get("nobanUsed") is True for r in red11p),
               "레드 노밴 페이로드 — turnNumber=2 · champion=갈리오 · team=태웅 팀 · opponent=건빡 팀")
            pn1.wait_for_function("() => !BANPICK.cutin.visible()", timeout=4000)
            pn2.wait_for_function("() => !BANPICK.cutin.visible()", timeout=4000)
            pn1.wait_for_timeout(1700); pn2.wait_for_timeout(1700)
            st11 = pn1.evaluate("() => ({ decl: BANPICK.noban.decl(), pending: BANPICK.noban.pending(), now: document.querySelector('#turnNow').textContent.trim(), vis: BANPICK.cutin.visible(), fx: BANPICK.noban.fxCount() })")
            ok(st11["decl"] == {"blue": "Garen", "red": "Galio"} and st11["pending"] is False and "1밴 차례" in st11["now"] and st11["vis"] is False and st11["fx"] == 2 and len([r for r in turn_reqs() if r.get("action") == "noban"]) == 4,
               "양 팀 공개 완료 → 컷인 1회씩 재생 후 1밴페이즈 시작 · 중복 재생 0 (%s)" % st11["now"])
            ok(len([e for e in af11_errs if e]) == 0, "AF-11 콘솔 오류 0 %s" % af11_errs[:2])
            pn1.close(); pn2.close(); c_n1.close(); c_n2.close()
            commentary_reset()

            ctx.close()
            b.close()
    finally:
        srv.shutdown()

    print("ALL PASS" if not fails else "FAIL %d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
