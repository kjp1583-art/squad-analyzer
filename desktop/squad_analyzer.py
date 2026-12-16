import os
import sys
import base64
import math
import time
import requests
import urllib3
import urllib.parse
import itertools
import concurrent.futures   # 🚀 [v83.87] 로비 인원·집계 탭 병렬 조회
import gspread
import threading
import subprocess
import tempfile
import winreg
import webbrowser
import re
import json
import queue          # [v83.96] 초상화 다운로드 큐(백그라운드 1스레드)
import random
import hashlib
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import tkinter.font as tkfont   # 창 크기에 맞춘 UI 폰트 스케일(UF/_UI_FONTS)
from oauth2client.service_account import ServiceAccountCredentials
from io import BytesIO
import ctypes
import theme  # [디자인 토큰] 웹 :root와 동일 팔레트 (DESIGN.md)
# 🛡️ [2026-11-27 사장님 지시] 밴픽창 내 챔피언 lol.ps 빌드 카드(아이템·룬·스펠).
#   모듈이 없거나 로드에 실패해도 분석기 본체는 그대로 뜬다(카드만 안 나온다).
try:
    import lolps_build
except Exception:
    lolps_build = None

try:
    from PIL import Image, ImageTk, ImageOps
    PILLOW_INSTALLED = True
except ImportError:
    PILLOW_INSTALLED = False

# 🎨 [v83.75] 슬롯 카드·게이지·뱃지 렌더러(2배 해상도 안티앨리어싱). tkinter 를 import 하지 않는 순수 Pillow 모듈 —
#   창 없이(테스트·CI) 그려 볼 수 있고, 여기서는 ImageTk.PhotoImage 로만 바꿔 쓴다.
try:
    import card_render as CARD
    CARD_UI = bool(PILLOW_INSTALLED)
except Exception:
    CARD = None
    CARD_UI = False

# ⚙️ [v84.08 사장님 지시] 헤더 옵션 버튼 = 손으로 그린 톱니바퀴 아이콘.
#   card_render 와 같은 규칙의 순수 Pillow 모듈(tkinter 없음) — 창 없이 그려 PNG 로 검증할 수 있고,
#   여기서는 배경색까지 합성된 이미지를 ImageTk.PhotoImage 로 바꿔 라벨에 얹기만 한다.
#   모듈이 없거나 렌더가 실패하면 헤더 버튼은 글자 '⚙' 로 조용히 폴백한다(앱은 그대로 뜬다).
try:
    import gear_icon as GEAR
    GEAR_UI = bool(PILLOW_INSTALLED)
except Exception:
    GEAR = None
    GEAR_UI = False

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# =========================================================================
# 📡 [스쿼드 해체 분석기 V80.9 마스터 빌드 - AI 밸런스 패치 및 버전 오류 수정]
# =========================================================================
CURRENT_VERSION = "84.29"
VERSION_URL = "https://raw.githubusercontent.com/kjp1583-art/squad-analyzer/refs/heads/main/version.txt"
EXE_URL = "https://github.com/kjp1583-art/squad-analyzer/releases/latest/download/squad_analyzer.exe"
ZIP_URL = "https://github.com/kjp1583-art/squad-analyzer/releases/latest/download/squad_analyzer.zip"  # [V81.28] onedir 폴더 zip

# === 비밀값 외부화 (공개 git에 webhook/IPC id를 넣지 않음) =====================
# 우선순위: app_secrets.py(로컬·CI 빌드 시 생성, .gitignore) → 환경변수 → "".
# app_secrets 부재/오류는 전부 흡수(앱이 죽지 않음). 빈 값이면 기존 가드가 발송만 건너뜀.
try:
    import app_secrets as _secrets
except Exception:
    _secrets = None
def _secret(name, default=""):
    val = getattr(_secrets, name, None) if _secrets is not None else None
    return val if val else os.environ.get(name, default)
DISCORD_WEBHOOK_URL   = _secret("DISCORD_WEBHOOK_URL")     # [레거시] 원래 내전기록 메인 채널. 현재 직접 발송 없음(십이귀월→RESULT 이전, 게임시작→GAME_START). CALL/RESULT 미설정 시 폴백용으로만 잔존.
PATCH_WEBHOOK_URL     = _secret("PATCH_WEBHOOK_URL")       # 패치노트 전용 채널
# 2026-07-04 채널 분리: 인원호출/멘션 vs 경기종료/매치결과. 미설정 시 기존 채널로 폴백.
CALL_WEBHOOK_URL      = _secret("CALL_WEBHOOK_URL")   or DISCORD_WEBHOOK_URL   # 인원호출/멘션(호출자 @멘션)
RESULT_WEBHOOK_URL    = _secret("RESULT_WEBHOOK_URL") or DISCORD_WEBHOOK_URL   # 경기종료 알림·매치결과 리포트
# 2026-07-05 채널 분리: 게임시작 알림 전용 채널(미설정 시 CALL 채널로 폴백).
GAME_START_WEBHOOK_URL = _secret("GAME_START_WEBHOOK_URL") or CALL_WEBHOOK_URL # 내전 게임시작 알림 전용
# [v81.63 사장님 지시] 🎯DATA(봇 스코어보드용 구조화 로스터) 전용 채널(#스해분데이터처리소) —
#   설정되면 사람용 #자동내전기록에서 데이터줄 완전 제거, 미설정 시 기존 스포일러 방식 폴백.
DATA_WEBHOOK_URL = _secret("DATA_WEBHOOK_URL")
HOST_NOTICE_WEBHOOK_URL = _secret("HOST_NOTICE_WEBHOOK_URL")   # 사장님 관리 공지(PEAK_SEASONS 누락 명단 등)
DISCORD_IPC_CLIENT_ID = _secret("DISCORD_IPC_CLIENT_ID")   # 로컬 디스코드 IPC 핸드셰이크용
# ===========================================================================
global_discord_id = None                         # 내 디스코드ID (IPC로 1회 획득 후 캐시)

# ===== 출석체크(호스트 전용, Discord REST) =====
DISCORD_API = "https://discord.com/api/v10"
ATTENDANCE_CHANNEL_ID = "1521085084885712916"    # 실클랜 본채널(서버 1095659611777937458)
EMOJI_CHECK = "%E2%9C%85"                         # ✅ URL 인코딩 (참가/출석)
EMOJI_MAKTAN = "%F0%9F%94%9A"                     # 🔚 URL 인코딩 (막판)
BOT_TOKEN = None                                 # 호스트 PC의 token.txt에서만 로드(배포 EXE엔 미포함)
global_bot_user_id = None
ATTENDANCE_CAP = 10                              # 참가 정원
attendance_active = False
attendance_msg_id = None
attend_order = []                                # ✅ 리액션 순서 discord_id 리스트 (참가/대기 순번)
maktan_set = set()                               # 🔚 누른 discord_id (막판)
attend_names = {}                                # discord_id -> 표시명
called_pinged_games = set()                      # 게임당 호출자 멘션 1회
attendance_roster = {}                           # (구) 호환용 — len 표시에 사용
attend_lock = threading.Lock()                   # 큐 상태(order/maktan) 일관 스냅샷용 — 폴링↔게임시작핑 경합 방지

def get_discord_user_id():
    """로컬 디스코드 클라이언트(IPC)에서 현재 로그인 유저의 디스코드ID를 읽음. 실패 시 None.
       (디스코드 켜져있으면 팝업/로그인 없이 바로 ID 획득 — 롤닉↔디스코드 자동매핑용)"""
    import struct, json as _json
    for i in range(10):
        path = r'\\.\pipe\discord-ipc-' + str(i)
        try:
            f = open(path, 'r+b', 0)
        except Exception:
            continue
        try:
            payload = _json.dumps({"v": 1, "client_id": DISCORD_IPC_CLIENT_ID}).encode('utf-8')
            f.write(struct.pack('<II', 0, len(payload)) + payload); f.flush()
            head = f.read(8)
            if len(head) < 8:
                f.close(); continue
            _op, length = struct.unpack('<II', head)
            data = f.read(length); f.close()
            resp = _json.loads(data.decode('utf-8'))
            user = (resp.get("data", {}) or {}).get("user")
            if user and user.get("id"):
                return str(user["id"])
        except Exception:
            try: f.close()
            except Exception: pass
    return None
DOCUMENT_ID = '10j2QBdXiyL0_UGKLMDcndieXD7jeMGxVHqH3nj6gJnU'
LOL_PATH = r"C:\Riot Games\League of Legends"          # 폴백 기본값(자동탐지 실패 시에만 사용)
LOCKFILE_PATH = os.path.join(LOL_PATH, "lockfile")

_LOL_LOCKFILE_CACHE = None
def _find_lol_lockfile():
    """롤 설치 드라이브가 C:가 아니어도(D:, E: 등) lockfile을 찾는다.
    1순위: RiotClientInstalls.json(%ProgramData%) — 실제 설치경로가 담긴 공식 메타파일.
    2순위: 흔한 드라이브 문자 폴백. 한번 찾으면 캐시(설치경로가 세션 중 바뀌지 않으므로)."""
    global _LOL_LOCKFILE_CACHE
    if _LOL_LOCKFILE_CACHE and os.path.exists(_LOL_LOCKFILE_CACHE):
        return _LOL_LOCKFILE_CACHE
    candidates = []
    try:
        meta_path = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), "Riot Games", "RiotClientInstalls.json")
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            for k in (meta.get("associated_client") or {}).keys():
                candidates.append(os.path.normpath(k))
    except Exception: pass
    candidates.append(LOL_PATH)
    for drive in "CDEFG":
        candidates.append(f"{drive}:\\Riot Games\\League of Legends")
    seen = set()
    for base in candidates:
        if base in seen: continue
        seen.add(base)
        lf = os.path.join(base, "lockfile")
        if os.path.exists(lf):
            _LOL_LOCKFILE_CACHE = lf
            return lf
    return None

CONFIG_DIR = os.path.join(os.environ.get('APPDATA', ''), 'SquadAnalyzer')
CONFIG_FILE = os.path.join(CONFIG_DIR, 'config.json')

gui_lock = threading.Lock()
sheet_cache_lock = threading.Lock()

global_sheet_cache = {}
global_cache_time = {}
CACHE_TTL = 240   # [429완화] 60→240초: 시트 읽기 빈도↓ (분당 할당량 60회 공유 압박 완화)

# 🪶 [v83.75 경량화] 원본 행 캐시가 '영구 보관'이었다 — TTL 은 재조회 간격만 봤고, 한 번 읽은 탭의
#   전체 행(협곡 27,376행·약 47MB)이 프로그램이 꺼질 때까지 메모리에 남았다. 탭이 25개라 실제로는
#   수만~수십만 행이 상주했다(클랜원들이 '분석기가 무겁다'고 느끼는 주된 몫).
#   ① 저장 전 _slim_rows: 같은 값 문자열 객체를 공유(intern)해 RSS 를 크게 줄인다 — 행 구조·호출부 계약은 그대로.
#   ② 예산/유휴 정리: 오래 안 읽힌 탭의 원본 행은 내린다(다음 읽기 때 gviz 재조회 — 서비스계정 읽기 할당량 0).
#   ③ 이미 만든 요약 인덱스(_CLAN_IDX)는 그대로 두고, 정작 무거운 '원본 행'만 정리한다.
SHEET_CACHE_SLIM = True          # 저장 시 문자열 공유(경량화) — 끄면 수정 전 동작
SHEET_CACHE_BUDGET_ROWS = 60000  # 캐시가 들고 있는 총 행수 상한(넘으면 오래된 탭부터 내린다)
SHEET_CACHE_IDLE_SEC = 900       # 이 시간 동안 재조회가 없던 탭 원본행은 메모리에서 내린다(CACHE_TTL 240보다 훨씬 길게)
# 협곡 탭은 코치·시너지·전적·리포트가 모두 읽는 공용 원본이다 — 예산이 빡빡해도 이 탭은 마지막에 내린다.
SHEET_CACHE_HOT = ("CLASSIC_NORMAL",)
_SHEET_CACHE_LAST = {}           # title -> 마지막으로 캐시를 읽거나 쓴 시각(유휴 정리 기준)
_SHEET_CACHE_HITS = {}           # title -> 캐시 적중 횟수(자주 읽히는 탭일수록 나중에 내린다)


def _slim_rows(rows, col_limit=4096):
    """🪶 [v83.75] 캐시 저장 전 행 경량화 — 같은 값 문자열 객체를 한 개로 공유한다(in-place).

    시트 행은 대부분 반복값이다(포지션 5종·결과 2종·날짜·챔피언·소환사명·PUUID…). 파이썬은
    CSV 를 읽을 때 셀마다 새 str 객체를 만들므로 같은 글자도 수십만 개가 따로 존재한다.
    열 단위로 '이미 만든 그 문자열'을 재사용하면 값은 100% 동일하고 메모리만 줄어든다.

    · 반환/저장 구조는 list[list[str]] 그대로다 — rows[i][j]·len(rows)·복사·수정 전부 종전과 같다.
    · 유니크 값이 많은 열(게임ID 등)은 풀링을 포기한다(공유 이득 없이 dict 만 커지는 역효과 방지).
    """
    if not SHEET_CACHE_SLIM or not rows:
        return rows
    try:
        nc = 0
        for r in rows:
            n = len(r)
            if n > nc: nc = n
        pools = [dict() for _ in range(nc)]
        dead = [False] * nc
        for r in rows:
            for j, v in enumerate(r):
                if type(v) is not str or dead[j]:
                    continue
                p = pools[j]
                got = p.get(v)
                if got is not None:
                    r[j] = got
                elif len(p) < col_limit:
                    p[v] = v
                else:
                    dead[j] = True      # 이 열은 유니크가 너무 많다 — 지금까지 모은 풀도 버린다
                    pools[j] = {}
    except Exception:
        return rows                      # 경량화 실패는 기능 문제가 아니다 — 원본 그대로 쓴다
    return rows


def _sheet_cache_release(title):
    """제목 하나의 원본 행을 캐시에서 내린다(다음 읽기 = gviz 재조회). 반환: 내렸으면 True."""
    with sheet_cache_lock:
        had = global_sheet_cache.pop(title, None) is not None
        global_cache_time.pop(title, None)
        _SHEET_CACHE_LAST.pop(title, None)
        _SHEET_CACHE_HITS.pop(title, None)
    return had


def _sheet_cache_trim(keep=None, budget=None, idle=None, now=None):
    """🪶 캐시 정리 — (1) 유휴 탭 원본행 제거 (2) 총 행수가 예산을 넘으면 가장 오래 안 쓴 탭부터 제거.
       반환: 내린 탭 목록(테스트·로그용).  keep=방금 저장한 탭은 (1)(2) 어느 쪽도 건드리지 않는다.
       락은 '무엇을 내릴지' 고르는 동안만 잡고, 실제 제거는 그 목록으로 짧게 한다(다른 스레드 읽기 방해 금지)."""
    now = time.time() if now is None else now
    budget = SHEET_CACHE_BUDGET_ROWS if budget is None else budget
    idle = SHEET_CACHE_IDLE_SEC if idle is None else idle
    drop = []
    with sheet_cache_lock:
        if idle and idle > 0:
            for t in list(global_sheet_cache.keys()):
                if t == keep: continue
                if now - _SHEET_CACHE_LAST.get(t, global_cache_time.get(t, 0) or 0) >= idle:
                    drop.append(t)
        if budget and budget > 0:
            total = sum(len(v or ()) for k, v in global_sheet_cache.items() if k not in drop)
            if total > budget:
                # 오래 안 쓴 순서로 내리되, 방금 저장한 탭(keep)과 뜨거운 탭(협곡)은 마지막까지 남긴다
                order = sorted((k for k in global_sheet_cache if k not in drop and k != keep),
                               key=lambda k: (k in SHEET_CACHE_HOT, _SHEET_CACHE_HITS.get(k, 0),
                                              _SHEET_CACHE_LAST.get(k, 0)))
                for t in order:
                    if total <= budget: break
                    total -= len(global_sheet_cache.get(t) or ())
                    drop.append(t)
        for t in drop:
            global_sheet_cache.pop(t, None)
            global_cache_time.pop(t, None)
            _SHEET_CACHE_LAST.pop(t, None)
            _SHEET_CACHE_HITS.pop(t, None)
    if drop:
        print(f"[cache] 원본 행 정리 {len(drop)}탭: {', '.join(drop[:6])}" + (" …" if len(drop) > 6 else ""), flush=True)
    return drop


def _sheet_cache_stats():
    """캐시 현황(행수·탭수) — 로그·테스트용."""
    with sheet_cache_lock:
        return {"tabs": len(global_sheet_cache),
                "rows": sum(len(v or ()) for v in global_sheet_cache.values())}

def _gviz_rows_by_gid(gid, timeout=8):
    """공개 gviz CSV(gid+headers=1)로 시트 전체(헤더 포함)를 get_all_values()와 동일 구조·동일 행순서로 반환. 실패 None.
       [V81.47 사장님 지시: 시트 API 폭주 근본차단] gviz는 서비스계정 '읽기' 할당량(분당 60회 공유)과 무관 →
       게임 시작/종료 순간 전 인스턴스 동시 읽기가 여기로 빠져 429 폭주를 원천 제거. 쓰기만 서비스계정.
       ⚠️ gid 필수(sheet=탭이름은 이름 불일치 시 gviz가 '첫 시트(CLASSIC_NORMAL)'로 조용히 폴백해 엉뚱한 데이터
          반환 — 실측 확증. sheet_obj.id(정확한 워크시트 gid)로 고정해 오시트 반환 차단.)
       ⚠️ headers=1 필수(미지정 시 문자열컬럼을 다중행헤더로 오감지해 헤더/행수 붕괴 — 실측)."""
    if gid is None: return None
    try:
        import csv as _csv, io as _io
        txt = _fetch_public_csv(DOCUMENT_ID, gid=gid, headers=1, timeout=timeout)
        rows = list(_csv.reader(_io.StringIO(txt)))
        return rows if rows else None
    except Exception:
        return None

def _svc_get_all_values(sheet_obj, retries=3):
    """서비스계정 직독(gviz 우회) — 최신성/정확성이 꼭 필요한 폴백 경로. 429면 백오프 재시도, 실패 시 None."""
    for _att in range(retries):
        try:
            return sheet_obj.get_all_values()
        except Exception as e:
            if "429" in str(e) and _att < retries - 1:
                time.sleep(1.5 * (_att + 1)); continue
            return None
    return None

def get_sheet_data_cached(sheet_obj, force=False, prefer_service=False):
    """읽기 우선순위: (1)메모리캐시 (2)공개 gviz(할당량0, gid고정) (3)서비스계정 폴백.
       prefer_service=True면 gviz를 건너뛰고 서비스계정 직독(행번호 정확성이 중요한 finalize 쓰기 전용).
       [V81.47 리뷰반영] 네트워크 fetch는 락 밖에서 수행(다른 스레드 읽기 블로킹 방지). 동시 fetch는 gviz 할당량0라 무해."""
    now = time.time()
    title = sheet_obj.title
    # 1) 신선 캐시면 즉시 반환(락 짧게 유지)
    with sheet_cache_lock:
        cached = global_sheet_cache.get(title)
        if not force and cached is not None and (now - global_cache_time.get(title, 0) <= CACHE_TTL):
            _SHEET_CACHE_LAST[title] = now      # 🪶 유휴 정리 기준 = '마지막으로 실제로 쓴' 시각
            _SHEET_CACHE_HITS[title] = _SHEET_CACHE_HITS.get(title, 0) + 1
            return cached
        prev_len = len(cached) if cached else 0
    # 2) 실제 fetch는 락 밖에서(gviz 8s+폴백 동안 타 스레드 블록 방지)
    result = None
    if not prefer_service:
        g = _gviz_rows_by_gid(getattr(sheet_obj, "id", None))
        # 잘림/부분응답 방어: 직전 캐시의 절반 미만이면 의심 → 서비스계정 폴백.
        #   직전 기준이라 정당한 행 감소(SOLO_RANK clear+재작성/시즌리셋)에도 1회 폴백 후 자연 회복(역대max로 고정 안 됨).
        if g is not None and (prev_len == 0 or len(g) >= max(1, int(prev_len * 0.5))):
            result = g
    if result is None:
        result = _svc_get_all_values(sheet_obj)
    if result is not None:
        result = _slim_rows(result)     # 🪶 [v83.75] 저장 전 문자열 공유 — 행 구조는 그대로
    # 3) 저장(락 짧게)
    with sheet_cache_lock:
        if result is not None:
            global_sheet_cache[title] = result
            global_cache_time[title] = now
            _SHEET_CACHE_LAST[title] = now
            _SHEET_CACHE_HITS.setdefault(title, 0)
        else:
            # 서비스까지 실패: prefer_service(행번호 정확성 필요)면 stale 대신 []→호출부 재시도 유도(엉뚱한 행 쓰기 방지)
            if prefer_service:
                return []
            return global_sheet_cache.get(title, [])
    if result is not None:
        # 🪶 [v83.75] 새로 담았으면 예산·유휴 기준으로 정리(방금 담은 탭은 보호) — 무한 상주 방지
        try: _sheet_cache_trim(keep=title)
        except Exception: pass
        return result
    return global_sheet_cache.get(title, [])

def invalidate_sheet_cache(title):
    with sheet_cache_lock:
        global_cache_time[title] = 0

def load_config():
    # [2026-09-27 사장님 지시] 부팅 숨김 대기(windows_startup) 기본 켜짐 — 이게 켜져 있어야 롤을 켤 때(lol_auto_show) 분석기가 같이 뜬다.
    #   설정에서 직접 끈 사람은 config.json 에 false 가 남아 그대로 유지된다.
    default_cfg = {"windows_startup": True, "lol_auto_show": True, "minimize_to_tray": False,
                   "pos_view_default": True,   # [v82.37] 대기실 모스트 표시 기본값(True=현재포지션)
                   "show_synergy": True,       # 🧩 우측 시너지 3칸(고승률·역시너지·천적) 표시
                   "show_lolps_card": True,    # 🖥 [v83.94] 챔피언 선택 후 lol.ps 템트리 카드(기본 켬 = 기존 동작)
                   "ingame_tts_briefing": True,   # 🎙 [2026-11-27] 인게임 AI 브리핑(판당 1회 음성, 기본 켬)
                   "ingame_brief_ari": True,   # 🎙 [v83.98] 브리핑을 아리 음성 42종으로(끄면 뉴럴 TTS)
                   "voice_pack": "default",    # 🎙 [v84.03] 보이스 팩: 'default'=기본(하윤) / 'ari'=아리 / 'hee'=Heeッ / 'winter'=겨울(브리핑+스펠 동시 적용)
                   "spell_voice_pack": "ari",   # 🔊 [v83.98] 스펠 음성 기본 = 아리 보이스
                   "brief_volume": 100,        # 🔊 [v84.17] 브리핑 음성 볼륨 0~100(0=음소거)
                   "spell_volume": 100}        # 🔊 [v84.17] 스펠체크 음성 볼륨 0~100(0=음소거)
    # [v82.30] lol_auto_show 기본값을 설정 UI(True)와 일치시킴
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                default_cfg.update(json.load(f))
    except Exception: pass
    return default_cfg

# 🔒 [v84.09] config.json 은 GUI·재생·하트비트 스레드가 같이 쓴다 — 락으로 겹쳐 쓰기를 막고,
#   임시 파일에 다 쓴 뒤 교체한다(저장 도중 종료돼도 반쯤 쓰인 JSON 이 남지 않게).
_CONFIG_LOCK = threading.RLock()

def save_config(cfg):
    try:
        with _CONFIG_LOCK:
            if not os.path.exists(CONFIG_DIR): os.makedirs(CONFIG_DIR)
            try:
                tmp = CONFIG_FILE + ".tmp"
                snap = dict(cfg)   # 다른 스레드가 동시에 고쳐도 dump 도중에 dict 가 바뀌지 않게
                with open(tmp, 'w', encoding='utf-8') as f:
                    json.dump(snap, f)
                os.replace(tmp, CONFIG_FILE)
            except Exception:
                # 교체가 막히는 환경(백신·잠금) — 종전처럼 직접 쓰기로 폴백
                with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                    json.dump(dict(cfg), f)
    except Exception: pass

APP_CONFIG = load_config()

def migrate_voice_pack(cfg):
    """🎙 [v84.03/v84.05] 보이스 팩 1회 마이그레이션.
       - v3: 표식(voice_pack_v)이 없는 config 는 'default'(하윤)로 1회 전환.
       - v4: 옛날 '스펠 타이머 음성=tts(내장 wav)'가 남아 있으면 상단 '보이스 팩'과 연동되도록 'ari'로 1회 전환.
       - v5 [2026-12-16 사장님 지시 '음성은 기본(하윤)/아리/Heeッ/겨울 4개만 남기고 다른 설정은 제거']:
         스펠 타이머 음성 따로 고르기·브리핑 뉴럴 TTS 전환 칸을 없앴으므로, 남아 있던 값을
         '보이스 팩 따름'(spell_voice_pack='ari') · '브리핑도 보이스 팩'(ingame_brief_ari=True)으로 1회 맞춘다."""
    try:
        v = int(cfg.get("voice_pack_v") or 0)
        changed = False
        if "voice_pack_v" not in cfg:
            cfg["voice_pack"] = "default"
            changed = True
        if v < 4:
            if (cfg.get("spell_voice_pack") or "").strip().lower() in ("", "tts"):
                cfg["spell_voice_pack"] = "ari"
            cfg["voice_pack_v"] = 4
            changed = True
        if int(cfg.get("voice_pack_v") or 0) < 5:
            cfg["spell_voice_pack"] = "ari"
            cfg["ingame_brief_ari"] = True
            cfg["voice_pack_v"] = 5
            changed = True
        return changed
    except Exception:
        return False

if migrate_voice_pack(APP_CONFIG):
    save_config(APP_CONFIG)

global_champ_map = {}

# 🎨 [v81.93] '내 꾸미기' — 분석기 로컬 전환(내 화면·내 칸에만 적용, 봇/공유 무관). config.json에 저장.
#   T1 세트(엠블럼 PNG는 번들). 변형: 없음/레드/골드/블랙. 순환 버튼으로 전환.
# 🎨 [v82.2] T1_set의 프레임 시안(t1_red_black_frame/t1_black_frame/t1_white_frame.png) 재현:
#    베젤(테두리+슬롯 바탕) + 화이트 패널 + 우측 T1 로고. (Tk 위젯이라 이미지 원본 대신 스타일로 재현)
# 🅣 [v82.18 사장님 지시] 프레임 꾸미기 전면 폐기 → '엠블럼' 시스템으로 전환.
#    봇 /상점 구매·장착(서버 검증) → /cosmetics "frame" 값(variant) → 그 유저 칸 '맨 우측 하단'에 엠블럼 로고만 표시.
# [v82.23] LCK 팀 엠블렘 확장 — 사장님 제공 teamlogo 이미지(160x63 알파). variant 키 = 봇 FRAME_ITEMS와 1:1.
T1_EMBLEM_FILES = {
    "t1_red": "T1_red_emblem.png",
    "geng": "geng.png", "hle": "hle.png", "dk": "DK.png", "kt": "klt.png", "drx": "drx.png",
    "ns": "nongsim.png", "dn": "DN.png", "bnk": "BNK.png", "brion": "brion.png",
}
T1_FRAME_PAD = (13, 2, 4)    # 슬롯 안쪽 여백(좌우, 상, 하) — 프레임 폐기로 하단 로고 밴드 여백 불필요(세로 공간 회수)
# ⚔ [v83.75] 팀 전투력 게이지 스케일 상한 — 1인분 전력은 0~12(내부티어 점수 0~11 + 수축승률 0~10 의 평균),
#    5인 합은 이론상 60 이다. 게이지는 '60 만점에 어디준인가'를 보여준다.
CARD_POWER_MAX = 60.0

# 🖥 [v82.17] 창 크기 프리셋(설정에서 선택, config.json `win_preset` 저장). auto=화면 맞춤(기존 동작), max=최대화.
WIN_PRESETS = {"compact": (1280, 950), "standard": (1420, 1045), "wide": (1560, 1150)}
WIN_MIN_W, WIN_MIN_H = 1200, 760   # 📐 [2026-12-05] 이보다 작게 줄이면 글자가 겹치고 잘린다
WIN_PRESET_CHOICES = [("auto", "자동 (화면 맞춤)"), ("compact", "컴팩트 1280×950"), ("standard", "표준 1420×1045"),
                      ("wide", "와이드 1560×1150"), ("max", "최대화 (전체 화면)")]
# 📰 [2026-11-27] 헤더 슬림화(136→116)에 맞춘 스폰서 배너 크기 — 헤더 높이 - 8(위아래 pady 4씩).
#    광고 원본 비율은 ImageOps.fit 으로 가운데 크롭해 유지한다(찌그러뜨리지 않음).
AD_BANNER_W, AD_BANNER_H = 345, 108

# 🔥 [V80.9] 패치 버전 동기화 최적화
CS_REFRESH_SEC = 8      # 🧭 밴픽 진입 후 이 시간 동안은 로비를 더 읽어 포지션을 정정(관전→플레이어 이동 대응)
DDRAGON_VERSION = "14.23.1"
PATCH_VERSION_SHORT = "14.23"

POSITION_TRANSLATE_KOR = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿", "NONE": "선택안함"}
TIERS = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER", "UNRANKED"]
CHAMP_KOR_TO_ENG = {}
_CHAMP_ENG_MEMO = {}      # [v83.96] 한글명 → 영문명 메모(전역 맵 선형 탐색 반복 제거)
GLOBAL_NUMERIC_CHAMP_MAP = {}

# 🖼 [2026-12-07 사장님 「켤 때마다 초상화를 받는 것 같은데 미리 저장해 두면 안 돼?」] 챔프 목록·초상화를 PC에 저장한다.
#   예전엔 켤 때마다 versions.json·champion.json 을 3초씩 기다리며 받았다(인터넷이 느리면 시작이 최대 약 6초 멈춤).
#   이제 저장해 둔 목록으로 바로 채우고, 최신 버전 확인은 백그라운드에서 한다. 처음 켤 때(저장본 없음)만 예전처럼 기다린다.
try:
    import champ_icon_cache as _ICON_DISK
    _ICON_DISK.configure(CONFIG_DIR)
except Exception:
    _ICON_DISK = None

def _apply_ddragon_version(ver):
    global DDRAGON_VERSION, PATCH_VERSION_SHORT
    if not ver: return
    DDRAGON_VERSION = ver
    match = re.search(r'^(\d+\.\d+)', ver)
    if match:
        PATCH_VERSION_SHORT = match.group(1)
    else:
        PATCH_VERSION_SHORT = ".".join(ver.split(".")[:2]) if "." in ver else ver

def _apply_champ_data(c_data):
    """champion.json 의 data 로 한글↔영문↔숫자ID 맵을 채운다(덮어쓰기만 — 비우지 않아 다른 스레드가 읽는 중에도 안전)."""
    for eng_name, c_info in (c_data or {}).items():
        kor_name = c_info.get("name", "")
        c_id = c_info.get("key", "")
        # 🚫 [2026-08-01 사장님 제보] '롤 클래식' 항목 제외 — 초상화가 2009년 그림으로 뜨던 원인.
        #   라이엇이 클래식 모드를 내며 Jade_* (key 60000번대) 항목을 추가했는데 한글명이
        #   정규 챔피언과 같아서, 한글명이 키인 맵을 뒤에 오는 Jade 쪽이 덮어썼다.
        if str(eng_name).startswith("Jade_") or (str(c_id).isdigit() and int(c_id) >= 60000):
            continue
        if kor_name and eng_name:
            CHAMP_KOR_TO_ENG[kor_name] = eng_name
            CHAMP_KOR_TO_ENG[kor_name.replace(" ", "")] = eng_name
        if c_id.isdigit() and kor_name:
            global_champ_map[int(c_id)] = {"kor": kor_name, "eng": eng_name}
            GLOBAL_NUMERIC_CHAMP_MAP[int(c_id)] = kor_name.replace(" ", "")

def _ddragon_refresh(cached_ver=None, timeout=3):
    """최신 버전 확인 → 저장본과 다르면 champion.json 을 받아 맵·저장본을 갱신."""
    try:
        ver_req = requests.get("https://ddragon.leagueoflegends.com/api/versions.json", timeout=timeout)
        if ver_req.status_code != 200: return
        ver = ver_req.json()[0]
        if ver and ver == cached_ver: return
        if not cached_ver: _apply_ddragon_version(ver)   # 저장본 없음 → 목록을 못 받아도 주소용 버전은 최신으로(예전 동작)
        c_req = requests.get(f"https://ddragon.leagueoflegends.com/cdn/{ver}/data/ko_KR/champion.json", timeout=timeout)
        if c_req.status_code == 200:
            c_data = c_req.json().get("data", {})
            if c_data:
                _apply_champ_data(c_data)
                _apply_ddragon_version(ver)
                if _ICON_DISK: _ICON_DISK.save_champ_meta(ver, c_data)
    except Exception: pass

try:
    _cached_ver, _cached_data = _ICON_DISK.load_champ_meta() if _ICON_DISK else (None, None)
    if _cached_data:
        _apply_champ_data(_cached_data)
        _apply_ddragon_version(_cached_ver)
        threading.Thread(target=_ddragon_refresh, args=(_cached_ver, 8), name="ddragon-refresh", daemon=True).start()
    else:
        _ddragon_refresh()
except Exception: pass

gui_data = {
    "status": "📡 LCU 시스템 탐색 중...",
    "bans": "🚫 10밴 현황: 대기 중",
    "blue": [], "red": [],
    "pos_synergy": " - 특이사항 없음 (안정적)",
    "neg_synergy": " - 특이사항 없음 (평온)",
    "nemesis_synergy": " - 상성 매칭 없음 (평온)",
    "achievements": [],
    "blue_win_rate": 50, "red_win_rate": 50,
    "blue_ban_advice_list": [], "red_ban_advice_list": [],
    "hof_classic": {"global_stats": {}, "patches": ["전체 (ALL)"]},
    "hof_aram": {"global_stats": {}, "patches": ["전체 (ALL)"]}, 
    "ad_image_obj": None, 
    "ad_link": "https://link.coupang.com/a/epBR4G2abY",
    "ad_text": "✨ 스폰서 배너 로딩 중... ✨",
    "ad_list": [], "ad_index": 0, "last_ad_time": 0,
    "is_hidden": False
}

global_captured_bans = []
global_user_ban_map = {}
frozen_user_bans = {}
global_pick_order_map = {}   # 🥇 [v82.26] 픽순서(1~10) — puuid → 완료된 pick 액션 등장 순서(드래프트 모드만)
frozen_pick_order = {}
# 🎭 [v82.30] 밴픽 확정 챔피언 — puuid → championId. 라이브 playerlist는 '니코 변신' 시 변신 대상을 반환하므로
#   (니코는 패시브로 레벨1부터 변신 가능) 기록 소스로 쓰면 챔프가 틀리고, 같은 팀 동일 챔프 충돌까지 유발.
global_lock_champ_map = {}
frozen_lock_champ = {}
# 🎭 [v82.30] 인게임 '변신 형태' 표시명 → 원래 챔피언. 밴픽 확정 데이터가 없을 때(게임 도중 분석기 실행 등)의 2차 방어선.
#   실제 사고: 나르가 메가나르 상태로 종료 → '메가나르'로 기록돼 나르 전적과 분리됨.
_TRANSFORM_NAME_FIX = {
    "메가나르": "나르", "megagnar": "Gnar", "gnarbig": "Gnar",
    "에그니비아": "애니비아", "eggnivia": "Anivia", "aniviaegg": "Anivia", "알니비아": "애니비아",
}
def _fix_transform_name(n):
    """변신 표시명이면 원래 챔피언명으로 되돌린다(대소문자·공백 무시). 아니면 그대로."""
    if not n: return n
    return _TRANSFORM_NAME_FIX.get(str(n).strip(), _TRANSFORM_NAME_FIX.get(str(n).replace(" ", "").lower(), n))
champion_image_cache = {}
global_spreadsheet = None
global_alt_map = {}
frozen_bans_str = ""
global_ingame_names = {}
global_puuid_fallback_map = {}
has_logged_execution = False   # 🔥 실행횟수: 프로세스당 1회만 증가(모듈 전역 → 스레드 재시작에도 유지)

def get_main_name(name):
    if not name: return ""
    clean_name = str(name).split('#')[0].strip().lower()
    return global_alt_map.get(clean_name, str(name).split('#')[0].strip())

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
        path = os.path.join(base_path, relative_path)
        if os.path.exists(path): return path
    except Exception: pass
    base_path = os.path.dirname(os.path.abspath(sys.argv[0]))
    return os.path.join(base_path, relative_path)

def copy_id_to_clipboard(window_root, button_widget, full_name):
    if not full_name or full_name in ["Wait...", "대기 중...", "알 수 없는 유저"]: return
    clean_name = full_name.replace("🤖 ", "").replace(" 봇", "").strip()
    window_root.clipboard_clear()
    window_root.clipboard_append(clean_name)
    button_widget.config(text="✅", fg=theme.SUCCESS)
    window_root.after(1000, lambda: button_widget.config(text="📋", fg=theme.TEXT))

def open_opgg_profile(full_name):
    if not full_name or full_name in ["Wait...", "대기 중...", "알 수 없는 유저"]: return
    clean_name = full_name.replace("🤖 ", "").replace(" 봇", "").strip()
    if "#" in clean_name:
        name_part, tag_part = clean_name.split("#", 1)
        riot_id = name_part.strip() + "-" + tag_part.strip()
    else:
        riot_id = clean_name
    # deeplol.gg 로 검색 (예: /summoner/KR/맛동산장인  유미-Teana, URL 인코딩)
    url = "https://www.deeplol.gg/summoner/KR/" + urllib.parse.quote(riot_id)
    webbrowser.open(url)

def open_multisearch(team_data):
    if not team_data: return
    names = []
    for p, _ in team_data:
        n = p.get('name', '')
        if n and not n.startswith("Wait") and not n.startswith("대기 중") and not n.startswith("알 수") and "봇" not in n:
            names.append(n.replace("🤖 ", "").split('#')[0].strip())
    if names:
        url = "https://www.op.gg/multisearch/kr?summoners=" + urllib.parse.quote(",".join(names))
        webbrowser.open(url)

def _rotation_label(seq):
    # 1경기 형탐 · 2경기 동탐 · 3경기 조율 (3판 로테이션 반복)
    return ("형탐", "동탐", "조율")[(int(seq) - 1) % 3]

_NB_TEAMS = {"blue": [], "red": []}   # 🚫 [v82.46] 노밴 진영 판정용 — 리포트 발송 직전 루프가 팀 로스터를 복사해 둠

def sheet_report_block(sheet_rows, this_gid, mine=None):
    """[2026-09-25] 이미 마감된 게임의 MVP/ACE/역적 블록을 시트 값으로 만든다.
       다른 분석기가 먼저 마감한 판은 그쪽 판정이 시트·웹훅에 나간 '정답'이다. 내 파스(mine={"MVP","ACE","역적": puuid})와
       사람이 같으면 ""(내 리포트 그대로 써도 됨), 다르거나 비교가 안 되면 시트 기준 블록을 돌려준다. 시트에 MVP가 없으면 ""."""
    try:
        if not sheet_rows or len(sheet_rows) < 2: return ""
        H = sheet_rows[0]
        ci = lambda n: H.index(n) if n in H else -1
        c_gid, c_name, c_ev = ci("게임ID"), ci("소환사명"), ci("매치평가")
        c_pu, c_ch, c_sc = ci("PUUID"), ci("챔피언"), ci("점수")
        if min(c_gid, c_name, c_ev) < 0: return ""
        got = {}
        for r in sheet_rows[1:]:
            if len(r) > max(c_gid, c_ev) and str(r[c_gid]).strip() == str(this_gid).strip():
                ev = str(r[c_ev]).strip()
                if ev in ("MVP", "ACE", "역적") and ev not in got: got[ev] = r
        if "MVP" not in got: return ""
        cell = lambda r, c: str(r[c]).strip() if c >= 0 and len(r) > c else ""
        if mine is not None and c_pu >= 0:
            a = {k: cell(v, c_pu).lower() for k, v in got.items()}
            b = {k: str(v or "").strip().lower() for k, v in mine.items() if str(v or "").strip()}
            if a == b: return ""
        def _ln(icon, tag, r):
            s = f"{icon} [{tag}] {cell(r, c_name).split('#')[0].strip()}"
            if cell(r, c_ch): s += f" ({cell(r, c_ch)})"
            try: s += f" (AI점수 {float(cell(r, c_sc)):.1f}점)"
            except Exception: pass
            return s
        lines = [_ln("🏆", "MVP", got["MVP"])]
        if "ACE" in got: lines.append(_ln("🔥", "ACE", got["ACE"]))
        if "역적" in got: lines.append(_ln("💀", "역적", got["역적"]))
        else: lines.append("✨ 이번 경기는 역적 없이 다들 제 몫을 했어요!")
        return "\n".join(lines) + "\n"
    except Exception as _e:
        print(f"[report] 시트 기준 리포트 생략: {type(_e).__name__}", flush=True)
        return ""

# 🏅 [v82.48 사장님 지시] 시트 전체 기록 기반 '게임 간' 타이틀 자동판정 —
#   한 게임 데이터만으로는 못 잡던 것들(하루 판수·연승·당일 전 라인 승리·연속 맞라이너 전승)을
#   결과 리포트 직전에 시트에서 계산해 덧붙인다. 판정 실패는 무해(빈 리스트 반환).
#   ※ '복수자'는 미토 3판2선승 구조상 매 시리즈 자연발생이라 자동판정 제외(2026-07-28 사장님 판단).
def cross_game_titles(sheet_rows, this_gid):
    out = []
    try:
        if not sheet_rows or len(sheet_rows) < 2: return out
        H = sheet_rows[0]
        ci = lambda n: H.index(n) if n in H else -1
        c_gid, c_date, c_name, c_pu = ci("게임ID"), ci("날짜"), ci("소환사명"), ci("PUUID")
        c_pos, c_res, c_side = ci("포지션"), ci("결과"), ci("진영")
        if min(c_gid, c_date, c_name, c_res) < 0: return out
        rows = [r for r in sheet_rows[1:] if len(r) > max(c_gid, c_date, c_name, c_res, c_pos, c_side)]
        key = lambda r: (str(r[c_pu]).strip().lower() if c_pu >= 0 and str(r[c_pu]).strip() else str(r[c_name]).strip())
        disp = lambda r: str(r[c_name]).split("#")[0].strip()

        # 이 게임 참가자 · 게임 순서(시트 기록 순 = 시간순)
        gids, _gs = [], set()   # [2026-09-25] 같은 판이 두 덩어리로 갈려 있어도(늦은 중복 append) 한 판으로 센다
        for r in rows:
            g = str(r[c_gid]).strip()
            if g and g not in _gs: _gs.add(g); gids.append(g)
        try: gi_now = gids.index(str(this_gid).strip())
        except ValueError: gi_now = len(gids) - 1
        cur, _ck = [], set()
        for r in rows:   # 중복행이 있어도 사람당 한 줄(타이틀 두 번 출력 방지)
            if str(r[c_gid]).strip() == str(this_gid).strip() and key(r) not in _ck:
                _ck.add(key(r)); cur.append(r)
        if not cur: return out
        today = str(cur[0][c_date])[:10]

        by_player_today = {}
        for r in rows:
            if str(r[c_date])[:10] != today: continue
            by_player_today.setdefault(key(r), []).append(r)

        for r in cur:
            k, nm = key(r), disp(r)
            mine = by_player_today.get(k, [])
            played, _pg = [], set()
            for x in mine:   # 판(게임ID)당 한 번
                if str(x[c_res]) in ("승리", "패배") and str(x[c_gid]).strip() not in _pg:
                    _pg.add(str(x[c_gid]).strip()); played.append(x)
            # ① 하루 종일 할 수 있어 — 당일 내전 20판 달성(달성 판에서 1회)
            if len(played) == 20 and str(r[c_res]) in ("승리", "패배"):
                out.append(f"🕛 [하루 종일 할 수 있어] 하루 내전 20판 달성 ({nm})")
            # ② 다재다능 — 당일 5개 라인 각각 1승 이상
            #    [2026-09-25] 완성시킨 그 판에서 한 번만(이후 승리마다 반복되지 않게 — ①③과 같은 '달성 판 1회')
            if c_pos >= 0 and str(r[c_res]) == "승리":
                _lanes = {"탑", "정글", "미드", "원딜", "서폿"}
                _gnow = str(r[c_gid]).strip()
                wins_pos = {str(x[c_pos]).strip() for x in played if str(x[c_res]) == "승리"}
                wins_before = {str(x[c_pos]).strip() for x in played if str(x[c_res]) == "승리" and str(x[c_gid]).strip() != _gnow}
                if _lanes <= wins_pos and not (_lanes <= wins_before):
                    out.append(f"🎭 [다재다능] 하루 안에 모든 라인에서 1승씩 달성 ({nm})")
            # ③ 모두가 내 발아래 — 10연승(이번 판 포함, 시트 전체 기준)
            if str(r[c_res]) == "승리":
                streak = 0
                for g in reversed(gids[:gi_now + 1]):
                    row = next((x for x in rows if str(x[c_gid]).strip() == g and key(x) == k
                                and str(x[c_res]) in ("승리", "패배")), None)
                    if row is None: continue
                    if str(row[c_res]) == "승리": streak += 1
                    else: break
                if streak == 10:
                    out.append(f"👑 [모두가 내 발아래] 내전 10연승 달성 ({nm})")
            # ④ 스토커 — 최근 3게임 연속 같은 맞라이너와 붙어 전승
            #    [2026-09-25] 실제 라인(탑~서폿)끼리만 맞라이너 — 칼바람·'선택안함' 행은 아무 상대나 잡혀 이긴 팀 5명이 다 받았다.
            #    연속 4·5판째엔 다시 주지 않는다(딱 3판째 1회).
            def _vs(g):
                me = next((x for x in rows if str(x[c_gid]).strip() == g and key(x) == k), None)
                if me is None or str(me[c_res]) != "승리": return None
                if str(me[c_pos]).strip() not in {"탑", "정글", "미드", "원딜", "서폿"}: return None
                o = next((x for x in rows if str(x[c_gid]).strip() == g
                          and str(x[c_pos]).strip() == str(me[c_pos]).strip()
                          and str(x[c_side]).strip() != str(me[c_side]).strip()), None)
                return key(o) if o is not None else None
            if c_pos >= 0 and c_side >= 0 and str(r[c_res]) == "승리" and gi_now >= 2:
                opps = [_vs(g) for g in gids[gi_now - 2: gi_now + 1]]
                ok = all(opps) and len(set(opps)) == 1
                if ok and gi_now >= 3 and _vs(gids[gi_now - 3]) == opps[0]: ok = False   # 이미 3연속을 넘긴 흐름
                if ok and len(opps) == 3:
                    o_nm = next((disp(x) for x in rows if key(x) == opps[0]), "상대")
                    out.append(f"🕵 [스토커] 3판 연속 같은 맞라이너({o_nm})와 만나 전부 승리 ({nm})")
    except Exception as _e:
        print(f"[titles] 게임간 타이틀 판정 생략: {type(_e).__name__}", flush=True)
    return out

def broadcast_to_discord_webhook(content_text):
    if not RESULT_WEBHOOK_URL or RESULT_WEBHOOK_URL.startswith("여기에"): return
    if _OUTDATED: return   # 🛑 킬스위치: 신버전 감지된 구버전은 발송 금지
    def txt_thread():
        try:
            makpan = ""
            try:   # 🔚 [v82.41] 막판 선언 감지분을 결과에 부착
                if _MAKPAN.get("decls"):
                    makpan = chr(10) + f"🔚 막판 선언: {', '.join(_MAKPAN['decls'])} ({len(_MAKPAN['decls'])}명)"
            except Exception: pass
            block = "```md" + chr(10) + str(content_text) + chr(10) + "```" + makpan   # 봇용 풀포맷(기존 구조 유지)
            # ① [2026-08-07 사장님 지시 — 메시지 2개→1개] 같은 인스턴스가 보낸 최근 '경기 종료' 메시지가 있으면
            #    그 메시지를 '편집'해 리포트를 이어붙인다 → 사람 채널은 한 박스. (편집은 봇 on_message 미발화라
            #    봇 신호는 아래 ②로 별도 보전. 다른 인스턴스가 마감한 판은 id가 없어 기존처럼 새 메시지 = 안전 강하)
            merged = False
            try:
                if _END_MSG.get("id") and time.time() - float(_END_MSG.get("at", 0)) < 1800:
                    _base = RESULT_WEBHOOK_URL.split("?")[0]
                    _one = ("```md" + chr(10) + _END_MSG.get("content", "") + chr(10)
                            + str(content_text) + makpan + chr(10) + "```")
                    pr = requests.patch(f"{_base}/messages/{_END_MSG['id']}", json={"content": _one}, timeout=8)
                    merged = pr.status_code < 400
            except Exception: pass
            # ② 봇 신호(종료 2차 트리거·타이틀 자동부여·버전서명 파싱)는 풀포맷 그대로 —
            #    병합 성공 시 DATA 채널로(봇은 채널 무관 마커 감지), 실패·DATA 미설정 시 기존처럼 결과 채널로.
            full = (f"🏆 **[스쿼드 내전 매치 결과 리포트]** 🏆 v{CURRENT_VERSION}" + chr(10) + block)
            _has_data = DATA_WEBHOOK_URL and not DATA_WEBHOOK_URL.startswith("여기에")
            _bot_url = DATA_WEBHOOK_URL if (merged and _has_data) else (RESULT_WEBHOOK_URL if not merged else None)
            if _bot_url:
                r = requests.post(_bot_url, json={"content": full}, timeout=5)
                if r.status_code >= 400: print(f"[웹훅 실패] 매치결과 {r.status_code}: {r.text[:150]}", flush=True)
            elif merged:
                print("[웹훅] 매치결과 — 종료 메시지에 병합(한 박스) · DATA 채널 미설정이라 봇 신호 생략 불가 상황 아님", flush=True)
        except Exception as e: print(f"[웹훅 예외] 매치결과: {e}", flush=True)
    threading.Thread(target=txt_thread, daemon=True).start()

def broadcast_game_start_webhook(content_text, data_text=None):
    # 🎬 로딩 진입(InProgress) 시 발송. 봇이 'on_message'로 "내전 게임 시작" 마커를 감지해 호출자 멘션.
    # 2026-07-05: 게임시작 전용 채널(GAME_START_WEBHOOK_URL)로 발송. 봇은 채널 무관·내용마커로 감지하므로 안전.
    # [v81.63] data_text가 있으면 DATA 전용 채널(#스해분데이터처리소)로 별도 발송 — 사람용 기록엔 데이터줄 없음.
    #   봇은 두 메시지 모두 '내전 게임 시작' 마커로 처리(디바운스로 1회만 시작처리, 로스터 파싱은 디바운스 앞이라 어느 쪽이든 반영).
    _url = GAME_START_WEBHOOK_URL
    if not _url or _url.startswith("여기에"): return
    if _OUTDATED: return   # 🛑 킬스위치: 신버전 감지된 구버전은 발송 금지
    # 🚫🔚 [2026-07-25 사장님 지시] 노밴·막판 부착은 시작기록이 아니라 매치 결과 리포트(broadcast_to_discord_webhook)에서.
    def txt_thread():
        # [v81.62] 발송 재시도 3회(3~7s 백오프) — 시작 기록은 발송자가 append 승자 1명뿐이라 일시 네트워크 오류=기록 유실이던 단일발송 취약점 보강.
        # [v81.64 사장님 지시] 자동내전기록은 사람용 3줄(경기번호·블루·레드)만 — 🎬헤더·버전인증 줄 제거.
        #   봇의 시작신호 마커('내전 게임 시작')·버전서명이 담긴 풀 포맷은 DATA 채널로만 발송(봇은 채널 무관 감지라 안전).
        #   ⚠️ DATA 웹훅 미설정 폴백에서는 자동내전기록이 유일한 신호 경로 → 기존 풀 포맷 유지(마커 제거 금지).
        def _framed(_body):
            return ("🎬 **[스쿼드 내전 게임 시작]** 🎬  ⏰ " + time.strftime("%H:%M") + chr(10)
                    + str(_body) + chr(10) + f"*정찰 시스템 V{CURRENT_VERSION} 자동 인증*")
        if data_text and DATA_WEBHOOK_URL and not DATA_WEBHOOK_URL.startswith("여기에"):
            targets = [(_url, str(content_text)),               # 사람용: 본문만(3줄)
                       (DATA_WEBHOOK_URL, _framed(data_text))]  # 봇용: 마커+본문+DATA+버전
        else:
            targets = [(_url, _framed(content_text))]           # 폴백: 기존 5줄(+스포일러 DATA)
        for _u, _c in targets:
            for _wtry in range(3):
                try:
                    r = requests.post(_u, json={"content": _c}, timeout=8)
                    if r.status_code < 400: break
                except Exception: pass
                time.sleep(3 + random.uniform(0, 4))
    threading.Thread(target=txt_thread, daemon=True).start()

def _noban_of_side(players):
    """[2026-07-29 사장님 지시] 이 진영이 실제로 픽한 노밴 챔피언 목록.
       경기 종료 로스터에 팀별로 붙인다 — 선언이 없으면 'X'."""
    picked = []
    try:
        for c in (_NOBAN.get("decls") or []):
            for _pl in (players or []):
                _pu = str(_pl.get("puuid") or "").strip().lower() if isinstance(_pl, dict) else ""
                try: _cid = int(_pl.get("championId") or 0) or int(global_lock_champ_map.get(_pu) or 0)
                except Exception: _cid = 0
                _kor = (global_champ_map.get(_cid) or {}).get("kor") or GLOBAL_NUMERIC_CHAMP_MAP.get(_cid, "")
                if _cid and _kor == c and c not in picked:
                    picked.append(c)
    except Exception: pass
    return ", ".join(picked) if picked else "X"


def broadcast_game_end_webhook(roster_text):
    # 🏁 [2026-07-07] 종료 감지(eog) 즉시 발송 — finalize 성공/_is_appender와 독립.
    #   봇이 '경기 종료' 마커로 종료 트리거(막판 제거·호출→시작대기). 여러 인스턴스가 보내도 봇이 팀 epoch 가드로 게임당 1회만 처리.
    #   [v81.62 사장님 지시] 발송처를 게임시작 채널(#자동내전기록)에서 결과 채널(#내전결과리포트)로 이전 —
    #   자동내전기록엔 '게임 시작' 기록만, 경기결과(종료·리포트)는 내전결과리포트로 모음. 봇은 채널 무관·내용마커 감지라 안전.
    _url = RESULT_WEBHOOK_URL
    if not _url or _url.startswith("여기에"): return
    if _OUTDATED: return   # 🛑 킬스위치: 신버전 감지된 구버전은 발송 금지
    def txt_thread():
        # [v81.62] 발송 재시도 3회 — 종료신호도 발송자 1명(append 승자)이라 동일 보강.
        # [2026-08-07 사장님 지시] 버전은 헤더 시간 옆에 V표기만(하단 '자동 인증' 줄 제거 — 봇 _VER_SIG_RE가
        #   이 헤더 형식도 인식하도록 봇과 동시 패치). ?wait=true 로 메시지 id를 받아 두면
        #   매치 결과 리포트가 이 메시지를 '편집'으로 이어붙여 사람 채널이 한 박스가 된다.
        # [2026-08-07 사장님 지시] 메시지 전체를 ```md 코드박스 하나로 — 편집 병합 때도 같은 박스 안에 이어붙인다
        _body = ("🏁 **[스쿼드 내전 경기 종료]** 🏁  ⏰ " + time.strftime("%H:%M")
                 + f" · V{CURRENT_VERSION}" + chr(10) + str(roster_text))
        msg = "```md" + chr(10) + _body + chr(10) + "```"
        _wu = _url + ("&wait=true" if "?" in _url else "?wait=true")
        for _wtry in range(3):
            try:
                r = requests.post(_wu, json={"content": msg}, timeout=8)
                if r.status_code < 400:
                    try:
                        _END_MSG.update({"id": str((r.json() or {}).get("id") or ""), "at": time.time(), "content": _body})
                    except Exception: pass
                    return
            except Exception: pass
            time.sleep(3 + random.uniform(0, 4))
    threading.Thread(target=txt_thread, daemon=True).start()

_END_MSG = {"id": "", "at": 0.0, "content": ""}   # 최근 '경기 종료' 웹훅 메시지(리포트 편집 병합용)

def broadcast_plain_webhook(content_text):
    # 래퍼 없이 한 줄 그대로 발송 (간결한 종료 알림용)
    if not RESULT_WEBHOOK_URL or RESULT_WEBHOOK_URL.startswith("여기에"): return
    if _OUTDATED: return   # 🛑 킬스위치: 신버전 감지된 구버전은 발송 금지
    def txt_thread():
        try:
            r = requests.post(RESULT_WEBHOOK_URL, json={"content": str(content_text)}, timeout=5)
            if r.status_code >= 400: print(f"[웹훅 실패] 종료알림 {r.status_code}: {r.text[:150]}", flush=True)
        except Exception as e: print(f"[웹훅 예외] 종료알림: {e}", flush=True)
    threading.Thread(target=txt_thread, daemon=True).start()

# ===== 출석체크: Discord REST (호스트 전용) =====
def load_bot_token():
    """token.txt(호스트 PC 로컬 파일)에서 봇 토큰 로드. 없으면 None(=호스트 아님 → 출석 기능 비활성)."""
    global BOT_TOKEN
    if BOT_TOKEN: return BOT_TOKEN
    base = os.path.dirname(os.path.abspath(sys.argv[0]))
    for p in [resource_path("token.txt"),
              os.path.join(base, "token.txt"),
              os.path.join(base, "..", "SquadBot", "token.txt"),
              r"C:\SquadBot\token.txt"]:
        try:
            if p and os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    t = f.read().strip()
                if t: BOT_TOKEN = t; return BOT_TOKEN
        except Exception: pass
    return None

def _discord_headers():
    return {"Authorization": f"Bot {BOT_TOKEN}", "Content-Type": "application/json"}

def discord_get_bot_user_id():
    global global_bot_user_id
    if global_bot_user_id: return global_bot_user_id
    try:
        r = requests.get(f"{DISCORD_API}/users/@me", headers=_discord_headers(), timeout=8)
        if r.status_code == 200: global_bot_user_id = str(r.json().get("id", ""))
    except Exception: pass
    return global_bot_user_id

def discord_post_message(content):
    try:
        r = requests.post(f"{DISCORD_API}/channels/{ATTENDANCE_CHANNEL_ID}/messages",
                          headers=_discord_headers(), json={"content": content}, timeout=8)
        if r.status_code == 200: return r.json().get("id")
    except Exception: pass
    return None

def discord_add_reaction(mid, emoji_q=EMOJI_CHECK):
    try:
        requests.put(f"{DISCORD_API}/channels/{ATTENDANCE_CHANNEL_ID}/messages/{mid}/reactions/{emoji_q}/@me",
                     headers=_discord_headers(), timeout=8)
    except Exception: pass

def discord_get_reactors(mid, emoji_q=EMOJI_CHECK):
    out = []
    try:
        r = requests.get(f"{DISCORD_API}/channels/{ATTENDANCE_CHANNEL_ID}/messages/{mid}/reactions/{emoji_q}?limit=100",
                         headers=_discord_headers(), timeout=8)
        if r.status_code == 200:
            for u in r.json(): out.append((str(u.get("id")), u.get("username", "")))
    except Exception: pass
    return out

def discord_edit_message(mid, content):
    try:
        requests.patch(f"{DISCORD_API}/channels/{ATTENDANCE_CHANNEL_ID}/messages/{mid}",
                       headers=_discord_headers(), json={"content": content}, timeout=8)
    except Exception: pass

def load_discord_nick_map():
    """ONLINE_USERS에서 {discord_id: 롤닉} (큐 표시용). 실패 시 빈 dict → username 폴백."""
    out = {}
    try:
        if not global_spreadsheet: return out
        ws = global_spreadsheet.worksheet("ONLINE_USERS")
        rows = get_sheet_data_cached(ws, force=False)
        if not rows: return out
        h = rows[0]
        ni = h.index("닉네임") if "닉네임" in h else 0
        di = h.index("디스코드ID") if "디스코드ID" in h else 4
        for r in rows[1:]:
            if len(r) > max(ni, di):
                did = str(r[di]).strip(); nm = str(r[ni]).strip().split('#')[0]
                if did.isdigit() and nm: out[did] = nm
    except Exception: pass
    return out

def compute_queue():
    """attend_order(✅순서)+maktan_set(🔚)+정원 → (참가, 막판, 호출, 대기) discord_id 리스트."""
    with attend_lock:                            # order·maktan을 한 번에 스냅샷(분리대입 경합 방지)
        order = list(attend_order)
        mset = set(maktan_set)
    cap = ATTENDANCE_CAP
    chamga = order[:cap]
    overflow = order[cap:]
    maktan = [d for d in chamga if d in mset]
    hochul = overflow[:len(maktan)]              # 막판 1명당 대기 1명을 호출로 승격
    daegi = overflow[len(maktan):]
    return chamga, maktan, hochul, daegi

def queue_display_text():
    chamga, maktan, hochul, daegi = compute_queue()
    nick = load_discord_nick_map()
    def nm(d): return nick.get(d) or attend_names.get(d) or ("유저" + d[-4:] if d else "?")
    def names(lst): return ", ".join(nm(d) for d in lst) if lst else "-"
    L = []
    L.append("🎮 **내전 큐** (정원 " + str(ATTENDANCE_CAP) + ")")
    L.append("참가하려면 ✅ · 막판(이번 판 후 나감)이면 🔚")
    L.append("")
    L.append("🟢 **참가** (" + str(len(chamga)) + "/" + str(ATTENDANCE_CAP) + "): " + names(chamga))
    if maktan: L.append("🔚 **막판** (" + str(len(maktan)) + "): " + names(maktan))
    if hochul: L.append("📣 **호출** (" + str(len(hochul)) + "): " + names(hochul) + "  ← 다음 판 대기!")
    if daegi: L.append("⏳ **대기** (" + str(len(daegi)) + "): " + names(daegi))
    return "\n".join(L)

def _attendance_poll_loop():
    global attend_order, maktan_set, attend_names, attendance_roster
    while attendance_active and attendance_msg_id:
        try:
            bot_id = discord_get_bot_user_id()
            order, names = [], {}
            for uid, uname in discord_get_reactors(attendance_msg_id, EMOJI_CHECK):
                if bot_id and uid == bot_id: continue   # 봇 자신 제외
                if uid not in names: order.append(uid)
                names[uid] = uname or names.get(uid, "")
            mset = set()
            for uid, uname in discord_get_reactors(attendance_msg_id, EMOJI_MAKTAN):
                if bot_id and uid == bot_id: continue
                mset.add(uid)
                if uid not in names: names[uid] = uname or ""
            with attend_lock:                       # order·maktan 동시 공개(compute_queue가 중간 상태 못 보게)
                attend_order = order
                maktan_set = mset
                attend_names = names
                attendance_roster = {d: names.get(d, "") for d in order}   # 호환(len 표시)
            discord_edit_message(attendance_msg_id, queue_display_text())   # 메시지 라이브 갱신(락 밖)
        except Exception: pass
        for _ in range(12):
            if not attendance_active: break
            time.sleep(1)

def start_attendance():
    """내전 큐 메시지 게시 + ✅·🔚 부착 + 폴링 시작. (성공여부, 메시지) 반환."""
    global attendance_active, attendance_msg_id, attend_order, maktan_set, attend_names, called_pinged_games, attendance_roster
    if not load_bot_token():
        return False, "token.txt가 없어 출석 기능을 쓸 수 없습니다 (호스트 전용)."
    attend_order = []; maktan_set = set(); attend_names = {}; called_pinged_games = set(); attendance_roster = {}
    mid = discord_post_message(queue_display_text())
    if not mid:
        return False, "메시지 게시 실패 — 봇이 채널에 있고 권한이 있는지 확인하세요."
    discord_add_reaction(mid, EMOJI_CHECK)
    discord_add_reaction(mid, EMOJI_MAKTAN)
    attendance_msg_id = mid
    attendance_active = True
    threading.Thread(target=_attendance_poll_loop, daemon=True).start()
    return True, "내전 큐 시작됨"

def stop_attendance():
    global attendance_active
    attendance_active = False

# ===== 🎮 롤 로비 자동초대 폴러 (2026-07-06) =====
# 봇 /invites(팀초대 버튼 요청) 폴링 → '내 LCU 현재소환사 == 요청자'(=내가 로비 호스트)면
# 같은 조 나머지 9명을 LCU(/lol-lobby/v2/lobby/invitations)로 실제 초대. (요청자 아니면 조용히 무시)
INVITE_BRIDGE_URL = "https://hth3thmujs.apps.bot-hosting.cloud/invites"   # 봇 공개엔드포인트(노드 이전 시 변경)
VOICE_BRIDGE_URL = "https://hth3thmujs.apps.bot-hosting.cloud/voice"      # 봇: 요청자가 들어가 있는 음성방 인원
CALLED_BRIDGE_URL = "https://hth3thmujs.apps.bot-hosting.cloud/called"    # 봇: #인원호출에서 방금 부른 사람들의 롤닉
_processed_invites = {}   # invite_id -> 처리시각(180s 보관, 봇 TTL 120s보다 길게 → 재발동 방지)

def _inv_norm(s):
    return (s or "").replace(" ", "").strip().lower()

def _inv_lcu_creds():
    lf = _find_lol_lockfile()
    if not lf: return None
    try:
        parts = open(lf).read().split(":")   # name:pid:port:password:protocol
        port, pw = parts[2], parts[3]
    except Exception:
        return None
    tok = base64.b64encode(("riot:" + pw).encode()).decode()
    return (f"https://127.0.0.1:{port}",
            {"Authorization": "Basic " + tok, "Accept": "application/json", "Content-Type": "application/json"})

def _inv_current_riot_id(base, h):
    try:
        j = requests.get(base + "/lol-summoner/v1/current-summoner", headers=h, verify=False, timeout=3).json()
        gn = j.get("gameName") or j.get("displayName"); tl = j.get("tagLine")
        return f"{gn}#{tl}" if tl else gn
    except Exception:
        return None

def _inv_resolve_summoner_id(base, h, riot_id):
    """롤닉#태그 → summonerId (LCU 여러 경로 순차 시도). 실패 None. (테스터로 검증된 경로 그대로)"""
    gn, tl = (riot_id.rsplit("#", 1) + [None])[:2] if "#" in (riot_id or "") else (riot_id, None)
    if tl:   # A) alias/lookup → puuid → summoner
        try:
            r = requests.get(base + f"/lol-summoner/v1/alias/lookup?gameName={gn}&tagLine={tl}", headers=h, verify=False, timeout=3)
            if r.ok and r.json().get("puuid"):
                s = requests.get(base + f"/lol-summoner/v2/summoners/puuid/{r.json()['puuid']}", headers=h, verify=False, timeout=3)
                if s.ok and s.json().get("summonerId"): return s.json()["summonerId"]
        except Exception: pass
        try:   # B) aliases POST
            r = requests.post(base + "/lol-summoner/v1/summoners/aliases", headers=h,
                              data=json.dumps([{"gameName": gn, "tagLine": tl}]), verify=False, timeout=3)
            if r.ok and isinstance(r.json(), list) and r.json() and r.json()[0].get("summonerId"):
                return r.json()[0]["summonerId"]
        except Exception: pass
    try:   # C) 구형 name 조회
        r = requests.get(base + f"/lol-summoner/v1/summoners?name={gn}", headers=h, verify=False, timeout=3)
        if r.ok and isinstance(r.json(), dict) and r.json().get("summonerId"):
            return r.json()["summonerId"]
    except Exception: pass
    return None

def _lobby_invite_poll_loop():
    while True:
        try:
            try:
                invites = requests.get(INVITE_BRIDGE_URL, timeout=6).json().get("invites", [])
            except Exception:
                invites = []
            now = time.time()
            for k in [k for k, v in list(_processed_invites.items()) if now - v > 180]:
                _processed_invites.pop(k, None)                       # 오래된 처리기록 정리
            fresh = [iv for iv in invites if iv.get("id") and iv["id"] not in _processed_invites]
            if fresh:
                L = _inv_lcu_creds()
                if L:
                    base, h = L
                    me = _inv_current_riot_id(base, h)
                    if me:
                        for iv in fresh:
                            if _inv_norm(iv.get("requester")) != _inv_norm(me):
                                continue                              # 내 요청 아님 → 무시(마킹 안 함)
                            _processed_invites[iv["id"]] = now
                            sids = []
                            for rid in iv.get("invitees", []):
                                sid = _inv_resolve_summoner_id(base, h, rid)
                                print(f"[invite] {rid} -> summonerId={sid}", flush=True)
                                if sid: sids.append(sid)
                            body = [{"toSummonerId": s} for s in sids]
                            if body:
                                try:
                                    r = requests.post(base + "/lol-lobby/v2/lobby/invitations", headers=h,
                                                      data=json.dumps(body), verify=False, timeout=5)
                                    print(f"[invite] {iv.get('team')}팀 {len(body)}명 초대 → HTTP {r.status_code}", flush=True)
                                except Exception as e:
                                    print(f"[invite] 초대 실패: {e}", flush=True)
                            else:
                                print(f"[invite] {iv.get('team')}팀 — 해석된 소환사 0명(초대 스킵)", flush=True)
        except Exception as e:
            print(f"[invite] loop err: {e}", flush=True)
        time.sleep(5)

def _invite_voice_members():
    """🎮 [2026-08-13] '음성방 초대' 버튼 — 디스코드로 알트탭하지 않고 분석기에서 바로 초대.
       봇 /voice 가 '요청자가 지금 들어가 있는 음성방'만 돌려주므로 대상 선정 규칙은 /팀초대와 같다
       (봇 제외·본인 제외). 초대 실행부는 기존 폴러와 동일한 LCU 경로를 그대로 쓴다.
       반환: (성공여부, 사용자에게 보여줄 메시지)"""
    L = _inv_lcu_creds()
    if not L:
        return False, "League 클라이언트를 찾지 못했어요.\n롤을 켜고 로그인한 뒤 다시 눌러주세요."
    base, h = L
    me = _inv_current_riot_id(base, h)
    if not me:
        return False, "현재 소환사를 읽지 못했어요.\n롤 클라이언트가 완전히 켜졌는지 확인해주세요."
    try:
        from urllib.parse import quote
        j = requests.get(f"{VOICE_BRIDGE_URL}?requester={quote(me)}", timeout=8).json() or {}
    except Exception as e:
        return False, f"봇 조회에 실패했어요: {e}"
    ch = j.get("channel") or "음성방"
    invitees = [x for x in (j.get("invitees") or []) if x]
    if not invitees:
        return False, (f"'{me}' 가 들어가 있는 음성방을 찾지 못했어요.\n"
                       "디스코드 음성방에 먼저 들어가 주시고, 봇에 /연동 이 돼 있는지도 확인해주세요.")
    sids = []
    for rid in invitees:
        sid = _inv_resolve_summoner_id(base, h, rid)
        print(f"[voice-invite] {rid} -> summonerId={sid}", flush=True)
        if sid: sids.append(sid)
    if not sids:
        return False, f"'{ch}' 인원 {len(invitees)}명 중 롤 계정을 해석한 사람이 없어요.\n(미연동자만 있는 방일 수 있어요)"
    try:
        r = requests.post(base + "/lol-lobby/v2/lobby/invitations", headers=h,
                          data=json.dumps([{"toSummonerId": s} for s in sids]), verify=False, timeout=6)
    except Exception as e:
        return False, f"초대 전송에 실패했어요: {e}"
    if r.status_code >= 300:
        return False, (f"롤이 초대를 거부했어요 (HTTP {r.status_code}).\n"
                       "사용자 지정 게임 로비를 먼저 만들어 두셨는지 확인해주세요.")
    miss = len(invitees) - len(sids)
    print(f"[voice-invite] {ch} {len(sids)}명 초대 → HTTP {r.status_code}", flush=True)
    return True, (f"🎮 '{ch}' 음성방 {len(sids)}명에게 초대를 보냈어요!"
                  + (f"\n(계정을 못 찾은 {miss}명은 빠졌어요 — 그 분들은 /연동 이 필요해요)" if miss else ""))

def _invite_called_members():
    """📣 [2026-11-27 사장님 지시] '호출자초대' — #인원호출에서 방금 부른 사람들을 지금 로비로 바로 초대.
       봇 /called 가 '최근 90분 호출자(열외 제외)'의 롤닉#태그를 돌려준다. 초대 실행부는 팀초대와 동일한
       LCU 경로(/lol-lobby/v2/lobby/invitations)를 그대로 쓴다. 반환: (성공여부, 사용자에게 보여줄 메시지)"""
    L = _inv_lcu_creds()
    if not L:
        return False, "League 클라이언트를 찾지 못했어요.\n롤을 켜고 로그인한 뒤 다시 눌러주세요."
    base, h = L
    me = _inv_current_riot_id(base, h)
    if not me:
        return False, "현재 소환사를 읽지 못했어요.\n롤 클라이언트가 완전히 켜졌는지 확인해주세요."
    try:
        j = requests.get(CALLED_BRIDGE_URL, timeout=8).json() or {}
    except Exception as e:
        return False, f"봇 조회에 실패했어요: {e}"
    called = [x for x in (j.get("called") or []) if isinstance(x, dict)]
    ids = [str(x.get("riot") or "").strip() for x in called]
    invitees = [r for r in dict.fromkeys(ids) if r and _inv_norm(r) != _inv_norm(me)]
    if not invitees:
        return False, ("지금 부를 사람이 없어요.\n"
                       "#인원호출 에서 먼저 📣 호출을 한 뒤 눌러주세요.\n(호출 후 90분이 지난 사람은 빠집니다)")
    sids, miss = [], []
    for rid in invitees:
        sid = _inv_resolve_summoner_id(base, h, rid)
        print(f"[called-invite] {rid} -> summonerId={sid}", flush=True)
        if sid: sids.append(sid)
        else: miss.append(rid)
    if not sids:
        return False, (f"호출자 {len(invitees)}명 중 롤 계정을 찾지 못했어요.\n"
                       f"(미연동·미발견: {', '.join(miss[:5])}{' 외' if len(miss) > 5 else ''})")
    try:
        r = requests.post(base + "/lol-lobby/v2/lobby/invitations", headers=h,
                          data=json.dumps([{"toSummonerId": x} for x in sids]), verify=False, timeout=6)
    except Exception as e:
        return False, f"초대 전송에 실패했어요: {e}"
    if r.status_code >= 300:
        return False, (f"롤이 초대를 거부했어요 (HTTP {r.status_code}).\n"
                       "사용자 지정 게임 로비를 먼저 만들어 두셨는지 확인해주세요.")
    print(f"[called-invite] 호출자 {len(sids)}명 초대 → HTTP {r.status_code}", flush=True)
    return True, (f"📣 호출자 {len(sids)}명에게 로비 초대를 보냈어요!"
                  + (f"\n(계정을 못 찾은 {len(miss)}명: {', '.join(miss[:5])}{' 외' if len(miss) > 5 else ''})" if miss else ""))


def ping_called_at_gamestart(game_id):
    """게임 시작 시 호출자(승격된 대기자)를 웹훅으로 @멘션. 게임당 1회. (호스트만)"""
    try:
        if not attendance_active: return
        if game_id in called_pinged_games: return
        chamga, maktan, hochul, daegi = compute_queue()
        if not hochul: return                        # 호출자 없으면 마킹도 안 함 → 나중에 막판 생겨도 멘션 가능
        called_pinged_games.add(game_id)             # 실제 멘션하는 게임만 1회 기록
        mentions = " ".join(f"<@{d}>" for d in hochul)
        content = "🎬 **게임 시작!** 호출된 분들 다음 판 준비해주세요 👉 " + mentions
        def _t():
            try:
                requests.post(CALL_WEBHOOK_URL,
                              json={"content": content, "allowed_mentions": {"parse": ["users"]}}, timeout=5)
            except Exception: pass
        threading.Thread(target=_t, daemon=True).start()
    except Exception: pass

# 🗒️ [2026-07-29] 콘솔 없는 창 모드로 빌드돼 print 기록이 통째로 버려지고 있었다.
#    문제 추적이 불가능해서(사장님이 로그를 볼 방법이 없었음) 실행 폴더의 파일로 남긴다.
LOG_PATH = os.path.join(
    os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)),
    "analyzer_log.txt")


class _TeeLog:
    """화면(있으면)과 파일에 동시에 쓴다. 파일 쓰기가 실패해도 프로그램은 계속 돈다."""
    def __init__(self, stream, fh): self._s, self._f = stream, fh
    def write(self, msg):
        try:
            if self._s: self._s.write(msg)
        except Exception: pass
        try:
            self._f.write(msg); self._f.flush()
        except Exception: pass
        return len(msg or "")
    def flush(self):
        for _t in (self._s, self._f):
            try:
                if _t: _t.flush()
            except Exception: pass


_BOOT_T0 = [time.time()]
_LOG_FH = [None]   # 로그 파일 핸들 — 멈춤 감시(faulthandler)가 스레드 위치를 여기에 쓴다


def _start_file_log():
    try:
        if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > 5 * 1024 * 1024:
            os.replace(LOG_PATH, LOG_PATH + ".old")     # 5MB 넘으면 한 세대만 보관
        fh = open(LOG_PATH, "a", encoding="utf-8", errors="replace")
        fh.write(f"\n===== 시작 {time.strftime('%Y-%m-%d %H:%M:%S')} v{CURRENT_VERSION} =====\n")
        fh.flush()
        _LOG_FH[0] = fh
        sys.stdout = _TeeLog(sys.stdout, fh)
        sys.stderr = _TeeLog(sys.stderr, fh)
    except Exception: pass


_STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

def startup_registered():
    """부팅 자동실행에 실제로 등록돼 있는 명령줄. 없으면 None.
       [2026-08-12 사장님 제보 '체크해둬도 작동을 안 한다'] 지금까지 등록 성공/실패를 확인할
       방법이 없었다 — 실패해도 except 로 삼키고 체크박스만 켜진 채로 남았다."""
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _STARTUP_KEY, 0, winreg.KEY_READ)
        try: v, _t = winreg.QueryValueEx(k, "SquadAnalyzer"); return v
        finally: winreg.CloseKey(k)
    except Exception:
        return None

def startup_cmdline():
    exe = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(sys.argv[0])
    return f'"{exe}" --stealth'

def toggle_windows_startup(enabled):
    """부팅 시 자동실행 등록/해제. 반환 (성공, 설명) — 실패를 더 이상 조용히 삼키지 않는다."""
    want = startup_cmdline() if enabled else None
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _STARTUP_KEY, 0, winreg.KEY_SET_VALUE)
        try:
            if enabled:
                winreg.SetValueEx(key, "SquadAnalyzer", 0, winreg.REG_SZ, want)
            else:
                try: winreg.DeleteValue(key, "SquadAnalyzer")
                except FileNotFoundError: pass
        finally:
            winreg.CloseKey(key)
    except Exception as e:
        msg = f"레지스트리 쓰기 실패: {type(e).__name__} {e}"
        print(f"[startup] {msg}", flush=True); return False, msg
    got = startup_registered()                       # ✅ 쓴 값을 되읽어 확인한다
    if enabled and got != want:
        msg = f"등록했는데 되읽으니 값이 다릅니다(보안 프로그램이 되돌렸을 수 있어요) — 현재값: {got}"
        print(f"[startup] {msg}", flush=True); return False, msg
    if (not enabled) and got:
        msg = f"해제했는데 값이 남아 있습니다 — 현재값: {got}"
        print(f"[startup] {msg}", flush=True); return False, msg
    print(f"[startup] {'등록' if enabled else '해제'} 완료 — {got or '(없음)'}", flush=True)
    return True, (got or "")

UPDATER_BAT_TEMPLATE = r'''@echo off
set /a w=0
:waitpid
tasklist /FI "PID eq __PID__" 2>nul | find "__PID__" >nul
if errorlevel 1 goto gone
set /a w+=1
if %w% GEQ 60 goto gone
ping -n 2 127.0.0.1 >nul
goto waitpid
:gone
set /a w=0
:waitothers
tasklist /FI "IMAGENAME eq __EXE__" 2>nul | find /I "__EXE__" >nul
if errorlevel 1 goto gone2
set /a w+=1
if %w% GEQ 30 goto gone2
ping -n 2 127.0.0.1 >nul
goto waitothers
:gone2
set /a b=0
:bkexe
if not exist "__APP__\__EXE__" goto bkint
move /y "__APP__\__EXE__" "__APP__\_sqa_old_exe" >nul 2>&1
if not exist "__APP__\__EXE__" goto bkint
set /a b+=1
if %b% GEQ 20 goto safe_relaunch
ping -n 2 127.0.0.1 >nul
goto bkexe
:bkint
set /a b=0
:bkintloop
if not exist "__APP__\_internal" goto putnew
if exist "__APP__\_sqa_old_internal" rmdir /s /q "__APP__\_sqa_old_internal" >nul 2>&1
move /y "__APP__\_internal" "__APP__\_sqa_old_internal" >nul 2>&1
if not exist "__APP__\_internal" goto putnew
set /a b+=1
if %b% GEQ 20 goto restore_exe
ping -n 2 127.0.0.1 >nul
goto bkintloop
:restore_exe
if not exist "__APP__\__EXE__" if exist "__APP__\_sqa_old_exe" move /y "__APP__\_sqa_old_exe" "__APP__\__EXE__" >nul 2>&1
goto safe_relaunch
:putnew
move /y "__NEW__\__EXE__" "__APP__\__EXE__" >nul 2>&1
move /y "__NEW__\_internal" "__APP__\_internal" >nul 2>&1
if not exist "__APP__\__EXE__" goto rollback
if not exist "__APP__\_internal" goto rollback
if exist "__APP__\_sqa_old_exe" del /f /q "__APP__\_sqa_old_exe" >nul 2>&1
if exist "__APP__\_sqa_old_internal" rmdir /s /q "__APP__\_sqa_old_internal" >nul 2>&1
rmdir /s /q "__STAGE__" >nul 2>&1
start "" "__APP__\__EXE__"
del "%~f0" >nul 2>&1
goto :eof
:rollback
if not exist "__APP__\_sqa_old_exe" goto rb_int
if exist "__APP__\__EXE__" del /f /q "__APP__\__EXE__" >nul 2>&1
:rb_int
if not exist "__APP__\_sqa_old_internal" goto rb_exe
if exist "__APP__\_internal" rmdir /s /q "__APP__\_internal" >nul 2>&1
:rb_exe
if exist "__APP__\_sqa_old_exe" move /y "__APP__\_sqa_old_exe" "__APP__\__EXE__" >nul 2>&1
if exist "__APP__\_sqa_old_internal" move /y "__APP__\_sqa_old_internal" "__APP__\_internal" >nul 2>&1
:safe_relaunch
if exist "__APP__\__EXE__" start "" "__APP__\__EXE__"
del "%~f0" >nul 2>&1
'''

def _make_updater_bat(pid, app_dir, new_root, exe_name, stage):
    b = (UPDATER_BAT_TEMPLATE
         .replace("__PID__", str(pid)).replace("__APP__", app_dir)
         .replace("__NEW__", new_root).replace("__EXE__", exe_name)
         .replace("__STAGE__", stage))
    return b.replace("\r\n", "\n").replace("\n", "\r\n")   # 확실히 CRLF

_UPDATE_EXIT_REQUESTED = False   # 🔄 업데이터가 교체 준비 완료 → GUI가 '업데이트 중' 안내 후 종료하도록 신호
_OUTDATED = False   # 🛑 [v81.65 원격 킬스위치] 신버전 감지 시 True → 모든 웹훅 발송 즉시 중단(구버전 마비).
                    #    자동 업데이트 성공 시 재시작으로 해소, 다운로드 실패해도 발송 중단은 유지(10분 주기 재시도).
_VER_POLL = [0.0]          # 🧯 [2026-11-21 인게임 렉 완화] 패치 버전 조회 마지막 시각 — 거의 안 바뀌므로 5분에 한 번만
_LIVE_POLL = [0.0, ""]     # 🧯 인게임 playerlist(2999)·세션 조회 — [마지막 조회 시각, 마지막으로 본 게임ID]. 기록이 끝난 판은 15초에 한 번만
def _live_poll_skip(active_id, last_gid, recorded, last_t, now, gap=15.0):
    """🧯 인게임 playerlist·세션 조회를 이번 반복에서 건너뛸까? 기록이 끝난 판(기록 확정됐거나 이미 기록한 게임ID)만 gap 초에 한 번으로 줄이고,
       기록 전·처음 본 판은 매초 조회한다(기록 시작이 늦어지지 않게)."""
    done = bool(active_id) or bool(last_gid and last_gid in recorded)
    return bool(done and (now - last_t) < gap)

# ===== 🚀 [v83.87] 로비 인원 체크 — LCU 병렬 조회 + 소환사·랭크 TTL 캐시 =====
#   제보(2026-11-29): "사람 차있는 방에서 분석기 키면 인원체크하는데 한참걸리네"
#   원인: parse_team 이 10명의 이름·랭크를 **한 명씩 직렬**로 물었고(최대 20~30회 TLS 연결),
#         방에 차 있는 동안 매 폴링(1.2초)마다 똑같은 10명을 처음부터 다시 물었다.
#   해결: ① 스레드풀로 2라운드 병렬 조회 ② puuid·summonerId 기준 TTL 캐시(닉 10분·솔랭 5분)
#         ③ 스레드별 requests.Session(한 스레드가 여러 번 물을 때 TLS 핸드셰이크를 되풀이하지 않게)
#   ⚠️ 로비·포지션 판정 규칙(폴백 포지션·정렬·봇 표시)은 건드리지 않는다 — 속도만 바꾼다.
_LCU_TTL_NAME = 600.0        # 닉네임 10분 — 방에 앉아 있는 동안 이름은 그대로다
_LCU_TTL_RANK = 300.0        # 솔랭 티어·LP 5분 — 랭겜 한 판으로 바뀐 걸 로비에서 늦게라도 반영
_LCU_CACHE_MAX = 600         # 캐시 상한(장시간 켜 둔 PC 메모리 보호 · 넘으면 오래된 절반 정리)
_LCU_CACHE = {}
_LCU_CACHE_LOCK = threading.Lock()
_LCU_TL = threading.local()  # 스레드별 세션(ThreadPoolExecutor 작업 스레드가 재사용)
_LCU_POS_FALLBACK = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]


def _lcu_session(base_url):
    """스레드별 requests.Session — 같은 스레드가 여러 LCU 엔드포인트를 이어 물을 때 연결(TLS)을 다시 맺지 않는다.
       LCU 포트·비번은 클라 재시작마다 바뀌므로 base_url 이 달라지면 세션을 새로 만든다."""
    try:
        if getattr(_LCU_TL, "base", None) == base_url and getattr(_LCU_TL, "sess", None) is not None:
            return _LCU_TL.sess
        _LCU_TL.sess, _LCU_TL.base = requests.Session(), base_url
        return _LCU_TL.sess
    except Exception:
        return None


def _lcu_get(base_url, path, headers, timeout=2):
    """LCU GET 한 번 — 세션 재사용, 예외면 다음 호출에서 세션을 새로 만든다(죽은 연결 방어)."""
    url = str(base_url) + str(path)
    s = _lcu_session(base_url)
    try:
        if s is not None:
            return s.get(url, headers=headers, verify=False, timeout=timeout)
        return requests.get(url, headers=headers, verify=False, timeout=timeout)
    except Exception:
        try: _LCU_TL.sess = None
        except Exception: pass
        raise


def _lcu_get_many(base_url, headers, paths, timeout=2):
    """여러 LCU path 를 **병렬**로 GET → {path: json}. 200 이 아니거나 실패한 path 는 결과에 없다."""
    out = {}
    if not paths: return out
    paths = list(dict.fromkeys(str(p) for p in paths))    # 같은 사람이 두 번 들어와도 요청은 한 번
    lock = threading.Lock()
    def _one(path):
        try:
            r = _lcu_get(base_url, path, headers, timeout)
            if r is not None and getattr(r, "status_code", 0) == 200:
                j = r.json()
                if isinstance(j, dict):
                    with lock: out[path] = j
        except Exception:
            pass
    if len(paths) == 1:
        _one(paths[0]); return out
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(10, len(paths))) as _ex:
            list(_ex.map(_one, paths))
    except Exception:
        for _p in paths:                       # 풀을 못 만들면 직렬로라도 채운다(결과는 같다)
            if _p not in out: _one(_p)
    return out


def _lcu_cache_get(key):
    """TTL 캐시 조회 — 없거나 만료면 None. 만료 시각은 저장할 때(_lcu_cache_put 의 ttl) 정해진다."""
    if not key: return None
    with _LCU_CACHE_LOCK:
        e = _LCU_CACHE.get(key)
    if not e: return None
    if e[1] and time.time() > e[1]: return None
    return e[2]


def _lcu_cache_put(key, val, ttl):
    """TTL 캐시 저장 — 상한을 넘으면 오래된 절반을 버린다."""
    if not key: return
    now = time.time()
    with _LCU_CACHE_LOCK:
        _LCU_CACHE[key] = (now, (now + ttl) if ttl else 0.0, val)
        if len(_LCU_CACHE) > _LCU_CACHE_MAX:
            for _k, _ in sorted(_LCU_CACHE.items(), key=lambda kv: kv[1][0])[: len(_LCU_CACHE) // 2]:
                _LCU_CACHE.pop(_k, None)


def _lcu_riot_id(data):
    """소환사 응답 → '게임이름#태그'(태그 없으면 게임이름만) — 예전 parse_team 과 같은 문자열 규칙."""
    data = data or {}
    g_name = str(data.get('gameName', ''))
    tag = str(data.get('tagLine', ''))
    return f"{g_name}#{tag}" if tag else g_name


def _lcu_rank_of(data):
    """ranked-stats 응답 → (솔로 티어, LP). 솔로 큐가 없으면 ('UNRANKED', 0) — 예전 규칙 그대로."""
    tier, lp = "UNRANKED", 0
    for q in (data or {}).get('queues') or []:
        if isinstance(q, dict) and q.get('queueType') == 'RANKED_SOLO_5x5':
            tier = str(q.get('tier', 'UNRANKED')).upper(); lp = q.get('leaguePoints', 0); break
    return tier, lp


def _parse_team(raw_list, base_url, headers, champ_map=None):
    """로비 raw 로스터(gameflow session myTeam/theirTeam) → 화면 표시용 인원 목록.
       [v83.87] 이름·랭크 LCU 조회를 2라운드 병렬 + TTL 캐시로 바꿨다(위 블록 설명).
       반환 항목·폴백 포지션·정렬 규칙은 예전 parse_team 과 동일하다."""
    parsed = []
    if not raw_list or not isinstance(raw_list, list): return parsed
    fallback_pos = _LCU_POS_FALLBACK
    champ_map = champ_map or {}

    ents = []
    for idx, p in enumerate(raw_list):
        if not isinstance(p, dict): continue
        s_name, g_name = p.get('summonerName', ''), p.get('gameName', '')
        puuid = p.get('puuid', '')
        ents.append({"idx": idx, "p": p, "s_id": p.get('summonerId', 0),
                     "name": s_name if s_name else g_name if g_name else "",
                     "puuid": puuid, "bot": str(puuid).startswith("BOT_"),
                     "rank": None, "sid": None})

    # ── 1라운드: summonerId→이름(닉 없는 사람) + 솔랭(이미 puuid 를 아는 사람) 을 한꺼번에 ──
    sid_jobs, rank_jobs = [], []                 # [(path, ent)] — 같은 path 여럿이어도 _lcu_get_many 가 한 번만 묻는다
    for e in ents:
        if e["bot"]: continue
        uid = str(e["puuid"] or "")
        if e["s_id"] and not e["name"]:
            e["sid"] = _lcu_cache_get("name:sid:%s" % e["s_id"])
            if e["sid"] is None: sid_jobs.append(("/lol-summoner/v1/summoners/" + str(e["s_id"]), e))
        if uid and not uid.startswith(("BOT_", "TEMP")):
            e["rank"] = _lcu_cache_get("rank:%s" % uid.lower())
            if e["rank"] is None: rank_jobs.append(("/lol-ranked/v1/ranked-stats/" + uid, e))
    if sid_jobs or rank_jobs:
        got = _lcu_get_many(base_url, headers, [p for p, _e in sid_jobs] + [p for p, _e in rank_jobs])
        for path, e in sid_jobs:
            data = got.get(path)
            if not data: continue                       # 실패는 캐시하지 않는다(다음 폴링에 다시 시도)
            e["sid"] = {"name": _lcu_riot_id(data), "puuid": data.get("puuid", "")}
            if e["sid"]["name"]:
                _lcu_cache_put("name:sid:%s" % e["s_id"], e["sid"], _LCU_TTL_NAME)
        for path, e in rank_jobs:
            data = got.get(path)
            if not data: continue
            e["rank"] = dict(zip(("tier", "lp"), _lcu_rank_of(data)))
            _lcu_cache_put("rank:%s" % str(e["puuid"]).lower(), e["rank"], _LCU_TTL_RANK)
    for e in ents:
        if e["bot"] or not e["sid"]: continue
        if e["sid"].get("name"): e["name"] = e["sid"]["name"]
        if not e["puuid"]: e["puuid"] = e["sid"].get("puuid", "") or e["puuid"]      # 🛟 [v82.2]

    # ── 2라운드: 그래도 이름이 없는 사람(puuid 로) + 1라운드에서 puuid 가 새로 생긴 사람의 랭크 ──
    name_jobs, rank2_jobs = [], []
    for e in ents:
        if e["bot"]: continue
        uid = str(e["puuid"] or "")
        if not uid or uid.startswith(("BOT_", "TEMP")): continue
        if not e["name"]:
            hit = _lcu_cache_get("name:puuid:%s" % uid.lower())
            if hit is not None: e["name"] = hit.get("name") or ""
            else: name_jobs.append(("/lol-summoner/v2/summoners/puuid/" + uid, e))
        if e["rank"] is None:
            e["rank"] = _lcu_cache_get("rank:%s" % uid.lower())
            if e["rank"] is None: rank2_jobs.append(("/lol-ranked/v1/ranked-stats/" + uid, e))
    if name_jobs or rank2_jobs:
        got2 = _lcu_get_many(base_url, headers, [p for p, _e in name_jobs] + [p for p, _e in rank2_jobs])
        for path, e in name_jobs:
            data = got2.get(path)
            if not data: continue
            nm = _lcu_riot_id(data)
            if nm:
                e["name"] = nm
                _lcu_cache_put("name:puuid:%s" % str(e["puuid"]).lower(), {"name": nm}, _LCU_TTL_NAME)
        for path, e in rank2_jobs:
            data = got2.get(path)
            if not data: continue
            e["rank"] = dict(zip(("tier", "lp"), _lcu_rank_of(data)))
            _lcu_cache_put("rank:%s" % str(e["puuid"]).lower(), e["rank"], _LCU_TTL_RANK)

    # ── 조립: 봇 표시·이름 폴백·포지션 폴백·정렬 — 예전 규칙 그대로 ──
    for e in ents:
        p, idx = e["p"], e["idx"]
        name, puuid = e["name"], e["puuid"]
        if e["bot"]:
            bot_champ_id = p.get('botChampionId', 0)
            bot_kor_name = champ_map.get(bot_champ_id, {}).get('kor', '') if champ_map else ''
            if not bot_kor_name: bot_kor_name = GLOBAL_NUMERIC_CHAMP_MAP.get(bot_champ_id, '봇')
            name = f"🤖 {bot_kor_name} 봇"
            puuid = f"BOT_{bot_champ_id}"
        else:
            if not name: name = "알 수 없는 유저"
            if not puuid: puuid = f"TEMP_ID_{e['s_id']}_{name}"

        raw_pos = str(p.get('assignedPosition', '')).upper()
        if not raw_pos or raw_pos in ['NONE', 'UNSELECTED', '']: raw_pos = str(p.get('firstPositionPreference', '')).upper()
        if not raw_pos or raw_pos in ['NONE', 'UNSELECTED', '']: raw_pos = str(p.get('position', '')).upper()
        if not raw_pos or raw_pos in ['NONE', 'UNSELECTED', '']: raw_pos = str(p.get('role', '')).upper()
        if raw_pos not in fallback_pos:
            raw_pos = fallback_pos[idx] if idx < 5 else "NONE"

        _rk = e.get("rank") or {}
        parsed.append({'name': name, 'puuid': puuid, 'chosen_pos_icon': raw_pos,
                       'tier_icon': _rk.get("tier", "UNRANKED"), 'lp': _rk.get("lp", 0),
                       'original_idx': idx})

    pw = {"TOP": 0, "JUNGLE": 1, "MIDDLE": 2, "BOTTOM": 3, "UTILITY": 4, "NONE": 5}
    parsed.sort(key=lambda x: (pw.get(x['chosen_pos_icon'], 5), x.get('original_idx', 99)))
    return parsed


_CRUNCH_RETRY_SEC = 4.0      # 전적 계산 실패(429 등) 뒤 재시도 간격 — 매 폴링(1.2초)마다 전체 읽기로 물리치지 않게


def _lobby_stat_decision(lobby_fp, last_fp, need_crunch, sheet_target, retry_at, now):
    """이번 폴링에서 로비 전적을 (다시) 계산할지 판단.
       [v83.87] 예전 버그: 시트 연결 전(sheet_target None)에도 fingerprint 를 찍어 버려서, 백그라운드 연결이 끝나도
       다시 계산하지 않아 로비 10명 전적이 빈 채로 굳었다(v83.86 에서 시트 연결을 백그라운드로 뺀 뒤 생긴 구멍).
       반환: 'calc' 계산한다 / 'no-sheet' 시트가 아직 없다(이번엔 못 채움 — fingerprint 를 찍지 않아 연결 즉시 재계산)
             / 'retry-later' 직전 실패 직후(잠시 뒤 재시도) / 'skip' 이번엔 할 일 없음"""
    if not need_crunch: return "skip"
    if lobby_fp == last_fp: return "skip"
    if not sheet_target: return "no-sheet"
    if now < (retry_at or 0): return "retry-later"
    return "calc"

_LIVE_GAME = [False]   # 🛡️ [v81.67] 폴링 루프가 매 주기 갱신 — 게임(챔슬렉~종료)·기록 중 여부.
_LIVE_SINCE = [0.0]    # 🕒 [2026-09-18] 라이브 상태가 시작된 시각 — 걸린 상태(4시간↑) 판정용
_LIVE_STUCK_LOGGED = [False]
LIVE_GATE_MAX_SEC = 4 * 3600
def _live_gate_blocking():
    """게임·기록 중이라 업데이트(버전 확인·재시작)를 미뤄야 하나.
       🐛 [2026-09-18 사장님 PC] 호스트가 83.41 로 21시간을 버텼다 — 두 릴리스를 못 받았다. 롤 클라가 게임 중에 죽거나
       기록이 끝맺지 못하면 _LIVE_GAME 이 참인 채 굳고, 이 게이트가 버전 확인 자체를 영원히 건너뛴다.
       내전 한 판 + 기록은 길어도 두 시간이다. 4시간 넘게 이어진 '라이브' 는 걸린 것으로 보고 막지 않는다."""
    if not _LIVE_GAME[0]: return False
    if _LIVE_SINCE[0] and time.time() - _LIVE_SINCE[0] > LIVE_GATE_MAX_SEC:
        if not _LIVE_STUCK_LOGGED[0]:
            print(f"[update] 게임/기록 상태가 {int((time.time() - _LIVE_SINCE[0]) // 3600)}시간 이어짐 — 걸린 것으로 보고 업데이트 게이트를 연다", flush=True)
            _LIVE_STUCK_LOGGED[0] = True
        return False
    return True
_HDR_MIG_DONE = set()  # 🧱 [v81.72] 시트별 헤더 자동생성 시도 1회 제한 — 실패 반복이 쓰기쿼터 소진하던 사고 방지.
                       #    라이브 중 신버전이 릴리스돼도 업데이터가 재시작을 연기(게임 중 재시작=종료신호 유실 방지).

def _auto_update_once():
    # [V81.28] onedir 자동 업데이트: 새 버전 zip 다운로드 → 압축해제 → 폴더(exe+_internal) 교체(백업+롤백).
    #   구 onefile(단일 exe) 업데이터는 이 함수로 대체됨. 온디렉토리는 임시추출이 없어 'python DLL 로드실패' 원천 제거.
    global _OUTDATED
    if _live_gate_blocking() and not _OUTDATED:
        return   # 🛡️ [v81.67] 게임·기록 중엔 버전 확인/킬스위치/재시작 전부 연기(종료신호 유실 방지) — 게임 끝나면 다음 주기에 진행
    try:
        v_res = requests.get(VERSION_URL, timeout=5)
        if v_res.status_code != 200: return
        latest_version = v_res.text.strip()
        def _vnum(v):
            try: return tuple(int(x) for x in str(v).strip().lstrip('vV').split('.'))
            except Exception: return (0,)
        if _vnum(latest_version) <= _vnum(CURRENT_VERSION): return
        if not _OUTDATED:
            _OUTDATED = True   # 다운로드 성공 여부와 무관하게 이 시점부터 웹훅 발송 전면 중단(봇에 구버전 신호 안 보냄)
            print(f"[update] 신버전 v{latest_version} 감지 — 웹훅 발송 중단(킬스위치) 후 자동 업데이트 시도", flush=True)
            try:
                with gui_lock: gui_data["status"] = "🛑 신버전 감지 — 자동 업데이트 대기 중"
            except Exception: pass

        zr = requests.get(ZIP_URL, timeout=180)
        if zr.status_code != 200: return
        data = zr.content
        if len(data) < 1_000_000 or data[:2] != b'PK': return   # 진짜 zip(PK)인지 — 깨진/HTML 응답이면 중단

        import zipfile, io, shutil, tempfile
        cur_exe  = sys.executable
        cur_name = os.path.basename(cur_exe)
        app_dir  = os.path.dirname(cur_exe)                       # 현재 앱 폴더(exe+_internal 위치)
        tmp      = tempfile.gettempdir()
        stage    = os.path.join(tmp, "_sqa_update_stage")
        bat_path = os.path.join(tmp, "sqa_updater.bat")
        try:
            if os.path.isdir(stage): shutil.rmtree(stage, ignore_errors=True)
        except Exception: pass
        os.makedirs(stage, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(data)) as zf: zf.extractall(stage)

        # 스테이징에서 새 앱 루트(exe + _internal 보유) 탐색
        new_root = None
        for r_, _d, files in os.walk(stage):
            if cur_name in files and os.path.isdir(os.path.join(r_, "_internal")): new_root = r_; break
        if not new_root: return
        try:                                                      # 무결성 게이트: python3xx.dll 있는지
            if not any(fn.lower().startswith("python3") and fn.lower().endswith(".dll")
                       for fn in os.listdir(os.path.join(new_root, "_internal"))): return
        except Exception: return

        if _live_gate_blocking():   # 🛡️ [v81.67] 다운로드 중 게임이 시작된 경우 — 게임 끝날 때까지 교체·재시작 연기.
            _OUTDATED = False       #    연기 동안은 발송 재개(이번 게임 종료신호 보전 — 어차피 직후 신버전으로 재시작).
            while _live_gate_blocking():   # 걸린 라이브(4시간↑)면 여기서도 빠져나온다
                time.sleep(30)
            _OUTDATED = True
        with open(bat_path, "w", encoding="cp949") as f:
            f.write(_make_updater_bat(os.getpid(), app_dir, new_root, cur_name, stage))
        subprocess.Popen(["cmd", "/c", bat_path], shell=False,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        # 무음 종료 방지: GUI에 '업데이트 중' 안내를 띄우게 신호 → GUI가 안내 후 종료. (업데이터 bat은 프로세스 종료를 대기)
        global _UPDATE_EXIT_REQUESTED
        _UPDATE_EXIT_REQUESTED = True
        time.sleep(9)          # 폴백: GUI 미기동 등으로 처리 못하면 여기서 직접 종료
        os._exit(0)
    except Exception: pass

def auto_updater_engine():
    # [v81.65] 기동 시 1회 → 10분 주기 상시 감시로 확장(원격 킬스위치) — 켜둔 채 방치된 인스턴스도
    #   패치 릴리스 즉시 발송 중단(_OUTDATED)되고 자동 업데이트·재시작됨. 실패 시 10분마다 재시도.
    if not getattr(sys, 'frozen', False): return
    while True:
        try: _auto_update_once()
        except Exception: pass
        time.sleep(600)

PRED_BRIDGE_URL = INVITE_BRIDGE_URL.rsplit("/", 1)[0] + "/predictions"   # 🎲 봇 승부예측 누적전적 엔드포인트(초대브릿지와 동일 호스트)
_pred_mirror_last = [None]
def _prediction_mirror_loop():
    """[2026-07-08] 봇 /predictions(누적 승부예측 전적) 폴링 → PREDICTIONS 시트탭 미러(호스트만·5분).
       웹이 gviz로 읽어 '승부의신/롤알못' 타이틀 표시. clear+update 멱등 덮어쓰기라 다중 인스턴스 무해하나 쓰기 절약 위해 호스트 1대만."""
    time.sleep(45)   # 시작 지터
    while True:
        try:
            if load_bot_token() and global_spreadsheet is not None:   # 호스트(token 보유) 1대만
                try: tally = requests.get(PRED_BRIDGE_URL, timeout=6).json().get("tally", {})
                except Exception: tally = None
                if isinstance(tally, dict) and tally and tally != _pred_mirror_last[0]:
                    now_s = time.strftime("%Y-%m-%d %H:%M")
                    rows = [["디스코드ID", "이름", "적중", "총예측", "적중률", "갱신"]]
                    for uid, rec in tally.items():
                        try: h = int(rec.get("hits", 0)); tt = int(rec.get("total", 0))
                        except Exception: continue
                        if tt <= 0: continue
                        rows.append([str(uid), str(rec.get("name", "")), h, tt, round(h / tt * 100, 1), now_s])
                    try:
                        try: ws = global_spreadsheet.worksheet("PREDICTIONS")
                        except Exception: ws = global_spreadsheet.add_worksheet(title="PREDICTIONS", rows="500", cols="6")
                        ws.clear(); ws.update(rows)
                        _pred_mirror_last[0] = tally
                        print(f"[pred] PREDICTIONS 미러 {len(rows)-1}명", flush=True)
                    except Exception as e:
                        print(f"[pred] 시트 미러 실패: {e}", flush=True)
        except Exception: pass
        time.sleep(300)

CAREER_BRIDGE_URL = INVITE_BRIDGE_URL.rsplit("/", 1)[0] + "/careers"   # 🏆 봇 커리어(우승 기록) 엔드포인트
_career_mirror_last = [None]
def _career_mirror_loop():
    """[2026-07-12 사장님 지시] 봇 /careers(대회 우승 누적 기록 — '우승자' 역할 스캔) 폴링 → CAREER 시트탭 미러(호스트만·10분).
       웹이 gviz로 읽어 명예의전당 커리어 섹션·개인 전적창 우승 표시. clear+update 멱등 덮어쓰기."""
    time.sleep(60)   # 시작 지터
    while True:
        try:
            if load_bot_token() and global_spreadsheet is not None:   # 호스트(token 보유) 1대만
                try: car = requests.get(CAREER_BRIDGE_URL, timeout=6).json()
                except Exception: car = None
                recs = (car or {}).get("records") or []
                if recs and car != _career_mirror_last[0]:
                    # 대회별 최신 기록(=현재 보유팀) 판정: 같은 title 중 마지막 record
                    latest = {}
                    for i, r in enumerate(recs): latest[r.get("title", "")] = i
                    rows = [["대회명", "이름", "롤닉", "획득일", "현재"]]
                    for i, r in enumerate(recs):
                        t = str(r.get("title", "")).strip()
                        if not t: continue
                        names = r.get("names") or []; riots = r.get("riot") or []
                        for j, nm in enumerate(names):
                            rt = riots[j] if j < len(riots) else ""
                            rows.append([t, str(nm), str(rt or ""), str(r.get("date", "")), 1 if latest.get(t) == i else 0])
                    try:
                        try: ws = global_spreadsheet.worksheet("CAREER")
                        except Exception: ws = global_spreadsheet.add_worksheet(title="CAREER", rows="1000", cols="6")
                        ws.clear(); ws.update(rows)
                        _career_mirror_last[0] = car
                        print(f"[career] CAREER 미러 {len(rows)-1}행", flush=True)
                    except Exception as e:
                        print(f"[career] 시트 미러 실패: {e}", flush=True)
        except Exception: pass
        time.sleep(600)

# ===== 🖼️ 상점 꾸미기(포인트 상품) — 봇 /cosmetics 폴링 → 밴픽 화면 '내 칸' 장식 =====
# [2026-07-15 사장님 지시] 디스코드 진행판뿐 아니라 분석기에서 각자가 차지하는 칸도 꾸밀 수 있게.
#   호스트 전용이 아니라 '모든 PC'에서 돌아야 한다(각자 화면에 모두의 장식이 보여야 하므로).
COSMETIC_BRIDGE_URL = INVITE_BRIDGE_URL.rsplit("/", 1)[0] + "/cosmetics"
COSMETICS = {}          # {tnorm(롤닉): {"deco":{"pre","suf"}, "cell":{"border","fg","bg","badge"}}}

def _cos_of(name):
    """롤닉 → 장식 정보(없으면 {}). 태그(#KR1) 제거·공백무시 정규화로 매칭."""
    try: return COSMETICS.get(tnorm(name)) or {}
    except Exception: return {}

def _cosmetics_loop():
    """봇 /cosmetics 60초 폴링. 실패해도 조용히 이전 값 유지(장식은 없어도 게임엔 지장 없음)."""
    global COSMETICS
    while True:
        try:
            d = (requests.get(COSMETIC_BRIDGE_URL, timeout=6).json() or {}).get("players") or {}
            COSMETICS = {tnorm(k): v for k, v in d.items() if k}
        except Exception:
            pass
        time.sleep(60)

# ===== 🌱 [2026-09-24 사장님 지시] 뉴비 새싹 — "클랜 가입한 지 일주일까지 아이디 옆에 새싹, 뉴비인 걸 알아보게" =====
#   가입일은 두 가지로 본다(사장님: "디스코드 서버 가입일이 떠오르고, 분석기에 최초로 기록되는 것도 될 수 있을 것 같고").
#   ① 디스코드 클랜 서버 가입 시각(봇 /joined · 10분 폴링) — 1순위.
#   ② 디스코드에서 못 찾은 사람만: 첫 내전 기록일(STAT_PLAYER '첫기록' = 협곡·칼바람 중 이른 날짜).
#      단 **클랜원(내부티어 등록, 부계면 본계)** 일 때만 — 외부 스크림 상대·게스트도 협곡 시트에 기록되므로(2026-09-24 리뷰).
#   재가입 가드: 디스코드 가입은 최근이어도 30일보다 오래된 내전 기록이 있으면 새싹을 달지 않는다(돌아온 고참).
#   디스코드엔 오래 있었는데 첫 기록만 최근(새 롤 계정·늦게 첫 내전)이면 ①이 이겨 새싹 없음.
JOINED_BRIDGE_URL = INVITE_BRIDGE_URL.rsplit("/", 1)[0] + "/joined"
NEWBIE_DAYS = 7
NEWBIE_REJOIN_DAYS = 30
JOINED = {}             # {tnorm(롤닉·표시명): 클랜 서버 가입 unix 시각}

def _joined_loop():
    """봇 /joined 10분 폴링(모든 PC). 실패하면 이전 값 유지 — 새싹은 없어도 게임엔 지장 없다."""
    global JOINED
    while True:
        try:
            d = (requests.get(JOINED_BRIDGE_URL, timeout=8).json() or {}).get("players") or {}
            if len(d) >= 50: JOINED = {tnorm(k): int(v) for k, v in d.items() if k and v}
        except Exception:
            pass
        time.sleep(600 if JOINED else 60)   # 봇이 막 재시작해 아직 비어 있으면 1분 뒤 다시

def _date_ts(s):
    """'2026-09-20' / '2026-09-20 21:08' → 그날 00:00 로컬 unix 시각. 못 읽으면 None."""
    try:
        y, m, d = (int(x) for x in str(s or "").strip()[:10].split("-"))
        return time.mktime((y, m, d, 0, 0, 0, 0, 0, -1))
    except Exception: return None

def _is_newbie(name, first_date=None, now=None, joined=None):
    """🌱 뉴비 판정 — 위 주석의 규칙. name 은 LCU 롤닉(태그 있어도 됨), first_date 는 첫 내전 기록일(없으면 None)."""
    now = time.time() if now is None else now
    jm = JOINED if joined is None else joined
    keys = {tnorm(name)}
    try: keys.add(tnorm(get_main_name(name)))           # 부계 → 본계 이름(LINK_ACCOUNT)으로도 찾는다
    except Exception: pass
    js = [jm[k] for k in keys if k and k in jm]
    f = _date_ts(first_date)
    f_age = (now - f) / 86400.0 if f else None
    if js:
        d_age = (now - min(js)) / 86400.0                  # 동명이인은 고참 쪽(봇이 이미 최솟값을 준다)
        return d_age <= NEWBIE_DAYS and (f_age is None or f_age <= NEWBIE_REJOIN_DAYS)
    return f_age is not None and f_age <= NEWBIE_DAYS and bool(tier_of(name))

TIER_BRIDGE_URL = INVITE_BRIDGE_URL.rsplit("/", 1)[0] + "/tiers"   # 🎖 봇 내부티어 역할 엔드포인트
def _tier_role_sync_loop():
    """🎖 [2026-07-13 사장님 지시] 디스코드 내부티어 역할 → CLAN_TIERS '신규 인원만' 추가(호스트·15분).
       기존 인원의 티어는 마스터 티어차트가 권위(sync_master_tier_chart) — 여기선 절대 덮어쓰지 않음.
       읽기=공개 gviz CSV(서비스 읽기 0), 쓰기=save_clan_tier(신규 1행 append)."""
    time.sleep(150)
    while True:
        try:
            if load_bot_token() and global_spreadsheet is not None:
                try: ent = (requests.get(TIER_BRIDGE_URL, timeout=6).json() or {}).get("entries") or []
                except Exception: ent = []
                if ent:
                    import csv as _csv, io as _io
                    cur = None
                    try:
                        rows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, CLAN_TIERS_GID))))
                        if rows and (rows[0][0] if rows[0] else "").strip() == "닉네임":
                            cur = {tnorm(r[0]) for r in rows[1:] if r and r[0].strip()}
                    except Exception: cur = None
                    if cur:   # 현황을 못 읽으면 중복 위험 → 이번 주기 스킵
                        added = 0
                        for e in ent:
                            nm = (str(e.get("riot") or "").split("#")[0] or str(e.get("name") or "")).strip()
                            t = str(e.get("tier") or "").strip()
                            if not nm or not t: continue
                            k1 = tnorm(nm); k2 = tnorm(str(e.get("name") or ""))
                            if (k1 and k1 in cur) or (k2 and k2 in cur): continue   # 이미 등재 → 마스터 차트 권위 유지
                            if save_clan_tier(nm, t):
                                cur.add(k1); added += 1
                        if added: print(f"[tier] 디스코드 티어역할 → CLAN_TIERS 신규 {added}명 추가", flush=True)
        except Exception: pass
        time.sleep(900)

# 👥 [2026-08-19 사장님 지시] 디스코드 탈퇴 = 클랜 탈퇴 간주 — 봇 /roster 폴링 → CLAN_TIERS 대조 →
#    DEPARTED 탭 전량 재작성(호스트·30분). 마스터 티어표·CLAN_TIERS는 절대 수정하지 않고,
#    평균을 내는 소비처(웹 동티어 평균·멸망전 적정가)가 이 목록을 빼고 계산한다.
ROSTER_BRIDGE_URL = INVITE_BRIDGE_URL.rsplit("/", 1)[0] + "/roster"
_DEP_SIG = [None]
# 👥 [2026-09-17 사장님 제보 "웹은 칼바람 상현1인데 웹훅은 2(카무사리, 귤갓 닉변)"] 탈퇴 판정이 **이름 한 개**만 대조했다.
#    CLAN_TIERS 의 옛 닉 '귤 갓' 은 디스코드 명단(이미 '카무사리')에 없으니 탈퇴로 찍혔고, 같은 사람의 다른 닉은
#    보지도 않았다(get_main_name 은 부계→본계 한 방향 · 공백 표기 차이로 LINK 도 못 탐). 게다가 40% 절대 상한에
#    막혀 DEPARTED 탭은 9/3 이후 한 번도 다시 쓰이지 않았다(보류 분기에 로그도 없었다).
#    이제 한 행 = 한 사람: LINK_ACCOUNT 그룹(양방향·사슬) ∪ 같은 PUUID 로 기록된 닉 전부 중 **하나라도** 명단에
#    있으면 재직. 애매하면 재직 쪽 — 재직자를 탈퇴로 찍는 쪽이 십이귀월 타이틀을 빼앗는 눈에 보이는 피해다.
DEP_CAP_SHARE = 0.60       # 절대 상한 — 이 비율 넘게 탈퇴 판정이면 명단 스캔 오작동으로 보고 보류
DEP_CAP_DELTA = 10         # 직전 탭 대비 한 번에 늘어날 수 있는 신규 탈퇴(절대) …
DEP_CAP_DELTA_PCT = 0.10   # … 또는 비율. 둘 중 큰 값
DEP_STALE_DAYS = 3         # 직전 탭이 이보다 오래됐으면 증가 상한을 안 건다(동결 뒤 따라잡기)
DEP_ROSTER_DROP = 0.85     # roster n 이 직전 기록 대비 이 비율 아래면 봇 캐시 미적재로 보고 보류
DEP_ACTIVE_DAYS = 14       # 최근 2주 안에 클랜 내전을 뛴 사람은 이름이 하나도 안 맞아도 탈퇴로 찍지 않는다
                           #   (디스코드 표시명 ≠ 롤닉 · LINK 미등록인 재직자 방어. 진짜 탈퇴자는 최대 2주 늦게 잡힌다)

def _dep_link_groups(alt_map, link_rows=()):
    """LINK_ACCOUNT → {tnorm(닉): 그룹 전체(tnorm 집합)}. 본계↔부계 양방향, 사슬(A←B, B←C)도 한 그룹.
       메모리의 global_alt_map(부팅 때 1회) 과 방금 읽은 공개 CSV 행을 둘 다 흡수한다."""
    parent = {}
    def _find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def _union(a, b):
        if a and b: parent[_find(a)] = _find(b)
    for alt, main in (alt_map or {}).items(): _union(tnorm(alt), tnorm(main))
    for r in link_rows or ():
        if len(r) >= 2 and str(r[0]).strip() and str(r[1]).strip(): _union(tnorm(r[0]), tnorm(r[1]))
    groups = {}
    for k in list(parent): groups.setdefault(_find(k), set()).add(k)
    return {k: groups[_find(k)] for k in parent}

def _dep_puuid_names():
    """HOF 집계(협곡+칼바람)에서 같은 PUUID(그룹) 로 기록된 닉 집합 — ({tnorm(닉): {tnorm(닉)…}}, {tnorm(닉): 마지막 기록일}).
       집계 전이면 None."""
    out, last, ready = {}, {}, False
    with gui_lock:
        hs = [dict(gui_data.get("hof_classic") or {}), dict(gui_data.get("hof_aram") or {})]
    for h in hs:
        gs = (h.get("global_stats") or {}).get("전체 (ALL)") or {}
        al = h.get("aliases") or {}
        if gs: ready = True
        for pk, st in gs.items():
            names = {tnorm(st.get("name", ""))} | {tnorm(a) for a in al.get(pk, ())}
            names.discard("")
            ld = str((st.get("ALL") or {}).get("last") or "")
            for nm in names:
                out.setdefault(nm, set()).update(names)
                if ld > last.get(nm, ""): last[nm] = ld
    return (out, last) if ready else None

def _dep_person_keys(nm, link_groups, puuid_names):
    """CLAN_TIERS 한 행 → 그 사람일 수 있는 닉 전부(tnorm). LINK 그룹 → PUUID 별칭 → 다시 LINK 로 사슬을 닫는다.
       동명이인(태그만 다른 두 PUUID)은 합집합으로 — 후하게 본다."""
    keys = {tnorm(nm)}
    for _ in range(2):
        for x in list(keys): keys |= link_groups.get(x, set())
        for x in list(keys): keys |= puuid_names.get(x, set())
    keys.discard("")
    return keys

def _departed_compute(keys, tier_names, link_groups, puuid_names, last=None, active_cut=""):
    """roster 키에 그 사람의 어떤 닉도 없고, 최근(active_cut 이후) 클랜 내전 기록도 없을 때만 탈퇴."""
    dep = []
    for nm in tier_names:
        pk = _dep_person_keys(nm, link_groups, puuid_names)
        if pk & keys: continue
        if active_cut and last and max((last.get(x, "") for x in pk), default="") >= active_cut: continue
        dep.append(nm)
    return dep

def _departed_guard(dep, tier_names, n, prev_rows, cfg):
    """기록해도 되나 → (ok, 사유). 절대 상한 · roster 급감 · 신규 탈퇴 급증(직전 탭이 신선할 때만)."""
    if len(dep) > int(len(tier_names) * DEP_CAP_SHARE):
        return False, f"절대 상한 초과 {len(dep)}/{len(tier_names)}"
    prev_n = int(cfg.get("departed_roster_n") or 0)
    if prev_n and n < prev_n * DEP_ROSTER_DROP:
        return False, f"roster 급감 {prev_n}→{n}"
    prev = {tnorm(r[0]) for r in prev_rows if r and str(r[0]).strip()}
    ts = max((str(r[1]).strip() for r in prev_rows if len(r) > 1 and str(r[1]).strip()), default="")
    stale = True
    if ts:
        try: stale = (time.time() - time.mktime(time.strptime(ts[:16], "%Y-%m-%d %H:%M"))) > DEP_STALE_DAYS * 86400
        except Exception: stale = True
    if prev and not stale:
        added = [x for x in dep if tnorm(x) not in prev]
        if len(added) > max(DEP_CAP_DELTA, int(len(prev) * DEP_CAP_DELTA_PCT)):
            return False, f"신규 탈퇴 급증 +{len(added)} (직전 {len(prev)}): {', '.join(added[:8])}"
    return True, ""
def _write_departed(names):
    try:
        try: ws = global_spreadsheet.worksheet("DEPARTED")
        except Exception: ws = global_spreadsheet.add_worksheet(title="DEPARTED", rows=300, cols=2)
        now = time.strftime("%Y-%m-%d %H:%M")
        ws.clear()
        ws.update("A1", [["닉네임", "갱신시각"]] + [[n, now] for n in names], value_input_option="RAW")
        print(f"[departed] 디스코드 탈퇴 간주 {len(names)}명 기록", flush=True)
        return True
    except Exception as e:
        print(f"[departed] 시트 기록 실패: {e}", flush=True); return False

def _departed_sync_loop():
    time.sleep(300)
    while True:
        wait = 1800
        try:
            if load_bot_token() and global_spreadsheet is not None:
                try: j = requests.get(ROSTER_BRIDGE_URL, timeout=8).json() or {}
                except Exception: j = {}
                keys = set(j.get("keys") or [])
                n = int(j.get("n") or 0)
                if n >= 50 and keys:                          # 안전판: 봇 캐시 미적재로 인원 급감 시 보류
                    import csv as _csv, io as _io
                    tier_names, link_rows = [], []
                    try:
                        rows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, CLAN_TIERS_GID))))
                        if rows and (rows[0][0] if rows[0] else "").strip() == "닉네임":
                            tier_names = [r[0].strip() for r in rows[1:] if r and r[0].strip()]
                    except Exception: tier_names = []
                    try: link_rows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, sheet="LINK_ACCOUNT", headers=1))))[1:]
                    except Exception: link_rows = []       # 못 읽으면 부팅 때의 global_alt_map 만으로
                    _pn = _dep_puuid_names()
                    puuid_names, last_seen = (_pn if _pn else (None, {}))
                    if tier_names and puuid_names is None:
                        print("[departed] HOF 집계 전 — 5분 뒤 재시도(PUUID 별칭 없이 판정하면 닉변자가 탈퇴로 찍힌다)", flush=True)
                        wait = 300
                    elif tier_names:
                        link_groups = _dep_link_groups(global_alt_map, link_rows)
                        _cut = time.strftime("%Y-%m-%d", time.localtime(time.time() - DEP_ACTIVE_DAYS * 86400))
                        dep = _departed_compute(keys, tier_names, link_groups, puuid_names, last_seen, _cut)
                        try: prev_rows = global_spreadsheet.worksheet("DEPARTED").get_all_values()[1:]
                        except Exception: prev_rows = []
                        cfg = APP_CONFIG                                  # 메모리 설정을 그대로 갱신(다른 스레드의 미저장 변경을 덮어쓰지 않게)
                        ok, why = _departed_guard(dep, tier_names, n, prev_rows, cfg)
                        if not ok:
                            print(f"[departed] 기록 보류 — {why} (roster n={n} keys={len(keys)} · 티어표 {len(tier_names)}행)", flush=True)
                        else:
                            sig = "|".join(sorted(tnorm(x) for x in dep))
                            prev = {tnorm(r[0]) for r in prev_rows if r and str(r[0]).strip()}
                            cur = {tnorm(x) for x in dep}
                            if sig == cfg.get("departed_sig") and prev == cur:
                                pass                                              # 그대로 — 쓰지 않는다
                            elif _write_departed(sorted(dep)):
                                _DEP_SIG[0] = sig
                                added = sorted(x for x in dep if tnorm(x) not in prev)
                                gone = sorted(str(r[0]).strip() for r in prev_rows if r and str(r[0]).strip() and tnorm(r[0]) not in cur)   # 원문 표기로
                                print(f"[departed] {len(dep)}명 기록 (+{len(added)} −{len(gone)}) · 신규 {', '.join(added[:8])}{' …' if len(added) > 8 else ''}"
                                      f" · 복귀/구제 {', '.join(gone[:8])}{' …' if len(gone) > 8 else ''}", flush=True)
                            cfg["departed_sig"] = sig; cfg["departed_roster_n"] = n; save_config(cfg)
                else:
                    print(f"[departed] 기록 보류 — roster 응답 부족(n={n}, keys={len(keys)})", flush=True)
        except Exception as e:
            print(f"[departed] 루프 예외: {type(e).__name__} {e}", flush=True)
        time.sleep(wait)

# 🎯 [2026-07-16 사장님 지시] 클랜포지션 자동화 — 봇 /positions 폴링 → CLAN_POSITIONS 전량 재작성(호스트·1h).
#   (기존 sync_positions.py 예약작업이 7/5 이후 멈춤 → 봇 상시 스캔+분석기 폴링으로 대체, 티어와 동일 파이프라인)
POSITION_BRIDGE_URL = INVITE_BRIDGE_URL.rsplit("/", 1)[0] + "/positions"
_POS_LAST_SIG = [None]
def _write_clan_positions(entries):
    """CLAN_POSITIONS 전량 재작성(서비스계정 clear→put). Discord 역할이 권위 — 역할 삭제도 반영."""
    now = time.strftime("%Y-%m-%d %H:%M")
    rows = [["닉네임", "디스코드ID", "주포지션", "부포지션", "갱신시각"]]
    for e in entries:
        nm = str(e.get("name") or "").strip()
        if not nm: continue
        rows.append([nm, str(e.get("did") or ""), str(e.get("main") or ""), str(e.get("subs") or ""), now])
    if len(rows) < 51: return False                # 안전판: 스캔 실패로 인원 급감 시 덮어쓰기 금지
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/spreadsheets",
             "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(resource_path('credentials.json.json'), scope)
    tok = creds.get_access_token().access_token
    H = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}
    base = "https://sheets.googleapis.com/v4/spreadsheets/" + DOCUMENT_ID + "/values/CLAN_POSITIONS"
    requests.post(base + "!A1:E1000:clear", headers=H, timeout=30)   # 트레일링 잔여행 제거(인원 감소 반영)
    r = requests.put(base + "!A1?valueInputOption=RAW", headers=H, data=json.dumps({"values": rows}), timeout=40)
    return r.status_code == 200

def _position_sync_loop():
    """봇 /positions → CLAN_POSITIONS 재작성(호스트·1h). 변화 없으면 쓰기 생략(쿼터 절약)."""
    time.sleep(200)
    while True:
        try:
            if load_bot_token() and global_spreadsheet is not None:
                ent = (requests.get(POSITION_BRIDGE_URL, timeout=6).json() or {}).get("entries") or []
                if ent and len(ent) >= 50:
                    sig = tuple(sorted((str(e.get("name","")), str(e.get("main","")), str(e.get("subs",""))) for e in ent))
                    if sig != _POS_LAST_SIG[0]:            # 변동 있을 때만 쓰기
                        if _write_clan_positions(ent):
                            _POS_LAST_SIG[0] = sig
                            print(f"[pos] 포지션 역할 → CLAN_POSITIONS {len(ent)}명 재작성", flush=True)
        except Exception as e:
            print(f"[pos] 동기화 실패(무시): {e}", flush=True)
        time.sleep(3600)

MY_RIOT_NAME = [""]   # 🩺 LCU 로그인 계정 롤닉#태그(폴링 루프가 채움)

# 🎙 [v84.03/v84.09] 보이스 팩 재생횟수 — 브리핑 클립·스펠 안내가 실제로 재생된 횟수.
#    [v84.09] 센 즉시 config(voice_play_total)에 내려 쓴다. 예전엔 60분 하트비트에서만 저장해서
#    그 전에 분석기를 끄면 누적이 통째로 날아가 0 으로 보였다. 시트(VERSIONS)도 60분을 기다리지 않고 반영한다.
_VOICE_PLAY = [0]
try: _VOICE_PLAY[0] = max(0, int(APP_CONFIG.get("voice_play_total", 0) or 0))
except Exception: _VOICE_PLAY[0] = 0
_VOICE_PLAY_DIRTY = [False]
_VOICE_PLAY_LOCK = threading.RLock()   # 브리핑·스펠 재생 스레드와 하트비트가 같이 만진다

def _voice_play_total():
    return int(_VOICE_PLAY[0] or 0)

def _voice_play_bump(n=1):
    """보이스 팩이 실제로 재생됐을 때만 부른다(파일은 있지만 재생 실패한 경우는 안 센다).
       [v84.09] 센 즉시 파일에 내려 쓰고, 쿨다운이 지났으면 시트 한 줄도 비동기로 갱신한다."""
    try:
        with _VOICE_PLAY_LOCK:
            _VOICE_PLAY[0] = int(_VOICE_PLAY[0] or 0) + int(n)
            _VOICE_PLAY_DIRTY[0] = True
    except Exception:
        return
    _voice_play_flush()
    try: _push_versions_async()
    except Exception: pass

def _voice_play_flush():
    """누적 재생횟수를 config 파일에 내려 쓴다(바뀐 게 없으면 아무것도 안 쓴다).
       [v84.09] 하트비트 전용이 아니라 재생 즉시 불린다 — 남은 dirty 는 하트비트가 마저 내린다."""
    try:
        with _VOICE_PLAY_LOCK:
            if not _VOICE_PLAY_DIRTY[0]: return
            APP_CONFIG["voice_play_total"] = _voice_play_total()
            _VOICE_PLAY_DIRTY[0] = False
        save_config(APP_CONFIG)
    except Exception: pass

# 🎙 [v84.03] VERSIONS 시트 머리글 — [롤닉, 버전, 마지막 실행, 보이스팩, 재생횟수]
VERSIONS_HEAD = ["롤닉", "버전", "마지막 실행", "보이스팩", "재생횟수"]
_A1_COLS = "ABCDEFGH"           # VERSIONS 는 A~E 만 쓴다
VERSIONS_PUSH_EVERY = 60        # 초 — 한 인스턴스가 시트에 쓰는 최소 간격(429 쿼터 보호)

_VERSIONS_PUSH_LOCK = threading.Lock()
_VERSIONS_PUSH_LAST = [0.0]     # 마지막으로 시트에 쓴 시각(time.time 기준)
_VERSIONS_PUSH_STATE = {"busy": False, "any": False, "force": False}

def _version_row_values(now_s=None):
    """한 인스턴스가 VERSIONS 에 남길 값(롤닉 제외) — B~E열."""
    return [CURRENT_VERSION, now_s or time.strftime("%Y-%m-%d %H:%M"), _voice_pack_label(), str(_voice_play_total())]

def _push_versions_row(force=False):
    """🩺 [v84.09] 내 한 줄(롤닉·버전·마지막 실행·보이스팩·재생횟수)을 VERSIONS 에 upsert — 쿨다운 60초.
       하트비트(60분)·보이스팩 변경·재생횟수 증가가 모두 이 함수 하나만 쓴다(429 경쟁 최소화: col A 읽기 + 셀 update 1회).
       D·E 머리글이 비어 있는 옛 시트는 '빠진 열만' 머리글로 채운다(이미 있는 머리글은 건드리지 않는다).
       반환: 실제로 썼으면 True(쿨다운 중·롤닉 없음·시트 없음·실패면 False)."""
    with _VERSIONS_PUSH_LOCK:
        now = time.time()
        if not force and (now - float(_VERSIONS_PUSH_LAST[0] or 0.0)) < VERSIONS_PUSH_EVERY:
            return False
        nm = MY_RIOT_NAME[0]
        if not nm or global_spreadsheet is None:
            return False
        try:
            try: ws = global_spreadsheet.worksheet("VERSIONS")
            except Exception: ws = global_spreadsheet.add_worksheet(title="VERSIONS", rows="300", cols="5")
            head = [str(x) for x in (ws.row_values(1) or [])]
            while head and not head[-1].strip(): head.pop()
            if len(head) < len(VERSIONS_HEAD):
                start = len(head) + 1
                ws.update(f"{_A1_COLS[start - 1]}1:E1", [VERSIONS_HEAD[start - 1:]], value_input_option="RAW")
            col = ws.col_values(1)
            if not col: col = ["롤닉"]
            vals = _version_row_values(time.strftime("%Y-%m-%d %H:%M"))
            row = None
            for i, v in enumerate(col[1:], 2):
                if str(v).strip() == nm: row = i; break
            if row: ws.update(f"B{row}:E{row}", [vals], value_input_option="USER_ENTERED")
            else: ws.append_row([nm] + vals, value_input_option="USER_ENTERED")
            _VERSIONS_PUSH_LAST[0] = time.time()
        except Exception:
            return False
        _voice_play_flush()      # 시트에 쓴 재생횟수와 같은 값으로 파일에도 남긴다
        return True

def _push_versions_async(force=False):
    """_push_versions_row 를 백그라운드 1스레드로 — GUI·음성 재생 스레드를 시트 I/O 로 막지 않는다.
       도는 동안 들어온 요청은 하나로 합치고(force 는 유지), 끝나고 한 번 더 돌린다.
       [v84.09] 쿨다운 때문에 못 쓴 일반 요청(재생)은 쿨다운이 끝나는 시점에 한 번 더 시도한다 —
                판의 마지막 재생도 1분 안에 시트에 반영되게(하트비트를 기다리지 않게)."""
    st = _VERSIONS_PUSH_STATE
    st["any"] = True
    if force: st["force"] = True
    if st["busy"]: return
    st["busy"] = True
    def _run():
        try:
            while st["any"]:
                _f = bool(st["force"])
                st["any"] = False; st["force"] = False
                try: _ok = _push_versions_row(force=_f)
                except Exception: _ok = False
                if _ok: continue
                if _f or st["any"]: continue          # 강제인데 실패(시트 없음 등) / 그새 새 요청 — 바로 다시
                _wait = VERSIONS_PUSH_EVERY - (time.time() - float(_VERSIONS_PUSH_LAST[0] or 0.0))
                if _wait <= 0: continue
                time.sleep(_wait + 0.5)
                st["any"] = True
        finally:
            st["busy"] = False
    try: threading.Thread(target=_run, daemon=True).start()
    except Exception: st["busy"] = False

def _version_heartbeat_loop():
    """🩺 [2026-07-13 사장님 지시] 실행 인스턴스별 [롤닉, 버전, 마지막 실행]을 VERSIONS 탭에 기록 —
       누가 구버전/미갱신인지 시트에서 바로 확인(구버전 접속자 색출). 시작 90초 후 1회 + 이후 60분 주기.
       🎙 [v84.03] D·E열에 보이스 팩 / 재생횟수를 같이 남긴다 — 어느 팩이 실제로 쓰이는지 시트에서 바로 보인다.
       🎙 [v84.09] 쓰기는 _push_versions_row 하나로 모았다 — 보이스팩 변경·재생때 이미 갱신됐어도
                  이 주기가 한 번 더 확인하고, 옛 시트의 빈 머리글도 여기서 보강된다."""
    time.sleep(90)
    while True:
        try: _push_versions_row(force=True)
        except Exception: pass
        time.sleep(3600)


# 🔗 [2026-12-04 사장님 지시 「그거 릴리스하자」] 디스코드ID ↔ 롤 계정(PUUID) 조합 누적 기록 — ACCOUNT_LINKS 탭.
#   ONLINE_USERS 는 계정당 한 줄이고 디스코드ID를 마지막 값으로 덮어써서, 한 디스코드로 여러 롤 계정을
#   돌린 흔적(부캐 후보)이 남지 않았다. 여기는 (디스코드ID, PUUID) 조합마다 한 줄을 지우지 않고 쌓는다.
#   새로 모으는 값은 없다(둘 다 ONLINE_USERS 에 이미 있는 값). 같은 조합은 6시간에 한 번만 쓴다(쿼터 절약).
#   웹 프로필 「닉네임 변경 로그」가 이 탭을 읽어 같은 디스코드로 확인된 다른 계정을 부계정으로 표기한다.
ACCT_LINK_TAB = "ACCOUNT_LINKS"
ACCT_LINK_HEAD = ["디스코드ID", "PUUID", "닉네임", "처음확인", "마지막확인", "확인횟수"]
ACCT_LINK_EVERY = 6 * 3600
_ACCT_LINK_LAST = {}   # (디스코드ID, puuid) -> 마지막으로 시트에 쓴 time.time()

def _acct_link_plan(records, did, puuid, name, now_s):
    """순수 로직 — 시트 행(records, 머리줄 포함)을 보고 할 일을 정한다.
       반환: None(쓸 것 없음) · ("append", 행) · ("update", 행번호(1부터), 행)."""
    did = str(did or "").strip(); puuid = str(puuid or "").strip().lower()
    if not did.isdigit() or not puuid: return None
    for idx, r in enumerate(records[1:] if records else [], 2):
        if len(r) > 1 and str(r[0]).strip() == did and str(r[1]).strip().lower() == puuid:
            first = str(r[3]).strip() if len(r) > 3 and str(r[3]).strip() else now_s
            try: cnt = int(str(r[5]).strip()) if len(r) > 5 else 0
            except ValueError: cnt = 0
            return ("update", idx, [did, puuid, name or (r[2] if len(r) > 2 else ""), first, now_s, str(cnt + 1)])
    return ("append", [did, puuid, name or "", now_s, now_s, "1"])

def _acct_link_record(did, puuid, name):
    """ONLINE_USERS 갱신 직후 같은 스레드에서 부른다. 실패는 조용히 넘긴다(접속 기록을 막지 않는다)."""
    try:
        if global_spreadsheet is None or not did or not puuid: return
        key = (str(did), str(puuid).lower())
        if time.time() - _ACCT_LINK_LAST.get(key, 0) < ACCT_LINK_EVERY: return
        try: ws = global_spreadsheet.worksheet(ACCT_LINK_TAB)
        except Exception:
            ws = global_spreadsheet.add_worksheet(title=ACCT_LINK_TAB, rows="500", cols=str(len(ACCT_LINK_HEAD)))
            ws.update(range_name="A1:F1", values=[ACCT_LINK_HEAD], value_input_option="RAW")
            invalidate_sheet_cache(ACCT_LINK_TAB)
        records = get_sheet_data_cached(ws, force=True, prefer_service=True)   # 행번호로 쓰므로 정확한 직독
        if not records: return   # 읽기 실패 — 모르는 채로 덧붙이면 같은 조합이 두 줄이 된다. 다음 주기에 다시
        plan = _acct_link_plan(records, did, puuid, name, time.strftime("%Y-%m-%d %H:%M:%S"))
        if not plan: return
        if plan[0] == "update": ws.update(range_name=f"A{plan[1]}:F{plan[1]}", values=[plan[2]], value_input_option="RAW")
        else: ws.append_row(plan[1], value_input_option="RAW")   # RAW: 18자리 디스코드ID가 숫자로 뭉개지지 않게
        invalidate_sheet_cache(ACCT_LINK_TAB)
        _ACCT_LINK_LAST[key] = time.time()
    except Exception as e:
        print(f"[acct-link] 기록 실패(무시): {e}", flush=True)


# ─────────────────────────────────────────────────────────────
# 🕵️ [2026-08-07 사장님 전용 · 비공개 기능 — 패치노트에도 싣지 않는다] 스펠체크 헬퍼
#   상대 점멸을 보고 Ctrl+F2~F6(탑/정글/미드/원딜/서폿)을 누르면 라이엇 공식 로컬 API(2999)에서
#   인게임 시각을 읽어 [상대 챔피언명 +5:00]을 계산, '아직 안 지난' 타이머 전부를
#   "가렌 17:00 리신 18:00" 형태로 클립보드에 갱신한다. Ctrl+F7=재복사, Shift 추가=우주적통찰(272초).
#   채팅 입력은 사람이 직접(Ctrl+V) — 게임에 키 입력을 주입하지 않으므로 자동화 아님.
#   사장님 계정(MY_RIOT_NAME)이 아닐 땐 스레드가 아무것도 하지 않는다.
_SPELL_OWNERS = {"맛동산장인유미"}

# 🔊 [v84.17 사장님 지시 "ai브리핑,스펠체크 보이스의 볼륨을 조절할수있게 옵션에"] 음성 볼륨 0~100.
#   MCI(mpegvideo) 'setaudio … volume to 0~1000' 으로 그 재생에만 적용 — 윈도 전체 볼륨은 건드리지 않는다.
def _voice_vol(key, override=None):
    """설정 볼륨(0~100 정수). 잘못된 값은 100(종전 동작)."""
    try:
        v = APP_CONFIG.get(key, 100) if override is None else override
        return max(0, min(100, int(round(float(v)))))
    except Exception:
        return 100

def _mci_set_volume(cmd, alias, pct):
    """열린 MCI 별칭에 볼륨 적용(100=원음이면 명령 생략). 실패해도 원음으로 재생된다."""
    try:
        pct = max(0, min(100, int(pct)))
        if pct < 100:
            cmd(f"setaudio {alias} volume to {pct * 10}")
    except Exception:
        pass
_SPELL_TIMERS = {}   # 표기명 -> 만료 인게임초
# 🕒 [2026-08-18 사장님 지시] 클립보드 붙여넣기가 게임에서 막히는 환경 대비 — 화면 위 상시 오버레이.
#   포지션별 벽시계 만료를 따로 들고, GUI 쪽 오버레이 틱이 이걸 읽어 카운트다운을 그린다.
_SPELL_OVL = {}      # pos_key("TOP"...) -> {"label": 챔프명, "until": 벽시계 만료}
_SPELL_OVL_ORDER = (("TOP", "탑"), ("JUNGLE", "정글"), ("MIDDLE", "미드"),
                    ("BOTTOM", "원딜"), ("UTILITY", "서폿"))
_SPELL_OVL_UI = {"win": None, "rows": None, "hidden": False}
_SPELL_POSKOR = dict(_SPELL_OVL_ORDER)          # "TOP"→"탑" …
_SPELL_IMG_RAW = {}   # 챔프 한글명 → png bytes (핫키 스레드가 미리 받아둠 — GUI 블로킹 방지)
_SPELL_IMG_TK = {}    # 챔프 한글명 → PhotoImage (GUI 스레드에서만 생성)
_SPELL_MCI = {"alias": "", "tag": 0}   # 🔊 [v83.98] 아리 스펠 음성 mp3 재생용 MCI 별칭

def _spell_mci_play(path, vol=None):
    """🔊 [v83.98/v84.05] MCI 로 mp3 재생 — 핫키 스레드를 막지 않으면서 단일 워커 스레드에서 open→play wait→close 수행.
       [v84.17] vol(0~100, 없으면 설정 spell_volume) 적용."""
    try:
        if os.name != "nt":
            return False
        _pct = _voice_vol("spell_volume", vol)
        def _worker():
            alias = None
            try:
                winmm = ctypes.windll.winmm
                winmm.mciSendStringW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
                winmm.mciSendStringW.restype = ctypes.c_uint
                def cmd(t): return winmm.mciSendStringW(t, None, 0, None)
                prev = _SPELL_MCI.get("alias") or ""
                if prev: cmd(f"close {prev}")
                _SPELL_MCI["tag"] = int(_SPELL_MCI.get("tag") or 0) + 1
                alias = f"sv{_SPELL_MCI['tag'] % 10000}"
                if cmd(f'open "{path}" type mpegvideo alias {alias}'):
                    if cmd(f'open "{path}" alias {alias}'):
                        return
                _SPELL_MCI["alias"] = alias
                _mci_set_volume(cmd, alias, _pct)
                if cmd(f"play {alias} wait"):
                    return
                try: _voice_play_bump()
                except Exception: pass
            except Exception:
                pass
            finally:
                if alias:
                    try:
                        ctypes.windll.winmm.mciSendStringW(f"close {alias}", None, 0, None)
                    except Exception:
                        pass
                    if (_SPELL_MCI.get("alias") or "") == alias:
                        _SPELL_MCI["alias"] = ""
        threading.Thread(target=_worker, daemon=True).start()
        return True
    except Exception:
        return False

def _spell_mci_release(alias, wait=4.0):
    """재생이 끝나면 MCI 핸들을 닫는다(열린 채로 두면 다음에 다시 열 때 노는 자원)."""
    try:
        time.sleep(wait)
        if (_SPELL_MCI.get("alias") or "") == alias:
            ctypes.windll.winmm.mciSendStringW(f"close {alias}", None, 0, None)
            _SPELL_MCI["alias"] = ""
    except Exception:
        pass

def _spell_say(pos_kor, kind, vol=None):
    """🔊 [2026-08-18 사장님 지시] 비프음 대신 음성 — kind: 'noflash'(점멸 사용) / 'flashon'(쿨 회복).
       [v83.98] 기본 팩 'ari' = 아리 목소리 mp3(voice_ari/spell, 10종) → 없으면 내장 AI wav → 비프음.
       클랜원 더빙 교체용 voice/·voice_pickle·voice_dub 는 종전대로 쓸 수 있다."""
    try:
        _vol = _voice_vol("spell_volume", vol)
        if _vol <= 0: return                 # 🔊 [v84.17] 볼륨 0 = 음소거(비프음도 내지 않는다)
        import winsound
        _appdir = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
        # 🎙 팩 선택(환경 설정): 'ari'=아리 보이스(mp3), 'pickle'=피클 보이스팩, 'dub'=성우 더빙판, 'tts'=내장 AI
        _pack = APP_CONFIG.get("spell_voice_pack", "ari")
        _pack_dir = {"default": "voice_default", "hee": "voice_hee", "winter": "voice_winter"}
        if _pack in _pack_dir:
            # 🎙 [v84.20] 스펠 음성을 팩 하나로 따로 지정(기본·Heeッ·겨울) → 그 팩 mp3 → 아리 → 내장 wav.
            _dirs = ((_pack_dir[_pack] + "/spell", ".mp3"), ("voice_ari/spell", ".mp3"), ("voice", ".wav"))
        elif _pack == "ari":
            # 🎙 [v84.00] 보이스 팩이 'Heeッ'면 Heeッ 스펠 mp3 먼저 → 없으면 아리 → 내장 wav 순으로 떨어진다.
            # 🎙 [v84.03] 보이스 팩 'default'=하윤 스펠 mp3 먼저 → 없으면 아리 → 내장 wav.
            try: _pk = _voice_pack_key()
            except Exception: _pk = str(APP_CONFIG.get("voice_pack", "default") or "default").strip().lower()
            if _pk == "hee":
                _dirs = (("voice_hee/spell", ".mp3"), ("voice_ari/spell", ".mp3"), ("voice", ".wav"))
            elif _pk == "winter":   # 🎙 [v84.20] 겨울 보이스 팩
                _dirs = (("voice_winter/spell", ".mp3"), ("voice_ari/spell", ".mp3"), ("voice", ".wav"))
            elif _pk == "default":
                _dirs = (("voice_default/spell", ".mp3"), ("voice_ari/spell", ".mp3"), ("voice", ".wav"))
            else:
                _dirs = (("voice_ari/spell", ".mp3"), ("voice", ".wav"))
        elif _pack == "pickle":
            _dirs = (("voice_pickle", ".wav"), ("voice", ".wav"))
        elif _pack == "dub":
            _dirs = (("voice_dub", ".wav"), ("voice", ".wav"))
        else:
            _dirs = (("voice", ".wav"),)
        for _d, _ext in _dirs:
            fn = f"{pos_kor}_{kind}{_ext}"
            for p in (os.path.join(_appdir, _d, fn), resource_path(os.path.join(_d, fn))):
                if not (p and os.path.exists(p)): continue
                if _ext == ".mp3":
                    if _spell_mci_play(p, _vol): return
                    continue                       # mp3 재생 실패 → 다음 팩(wav)·비프음으로
                if _vol < 100 and _spell_mci_play(p, _vol): return   # 🔊 [v84.17] wav 도 볼륨을 먹이려면 MCI 로
                winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                return
        winsound.MessageBeep(0x40)
    except Exception:
        pass

def _voice_vol_row(parent, title, var, on_preview, bg=None, length=220, title_w=14):
    """🔊 [v84.17] 설정창 볼륨 한 줄 — [제목] [━━●━━] [75%] [▶]. 글은 최소, 슬라이더가 뜻을 전한다.
       [2026-12-16] 2열 카드 안에 넣을 때는 title="" (카드 제목이 대신한다) · bg=카드색."""
    bg = bg or theme.BG
    row = tk.Frame(parent, bg=bg); row.pack(fill="x", pady=(2, 8) if title else (theme.SP_1, 0))
    if title:
        tk.Label(row, text=title, bg=bg, fg=theme.TEXT, font=UF(11, "bold"), width=title_w, anchor="w").pack(side="left")
    pct = tk.Label(row, text=f"{int(var.get())}%", bg=bg, fg=theme.TEXT_SUB, font=UF(10), width=5, anchor="e")
    def _show(_v=None):
        try:
            n = int(round(float(var.get())))
            pct.config(text=("🔇" if n <= 0 else f"{n}%"))
        except Exception: pass
    btn = tk.Button(row, text="▶", command=lambda: on_preview(int(round(float(var.get())))),
                    bg=theme.BG_RAISED, fg=theme.TEXT, activebackground=theme.ACCENT, activeforeground=theme.TEXT,
                    relief="flat", bd=0, font=UF(10), width=3, cursor="hand2")
    btn.pack(side="right", padx=(6, 6))
    pct.pack(side="right")
    sc = tk.Scale(row, from_=0, to=100, orient="horizontal", resolution=5, variable=var, showvalue=False,
                  command=_show, bg=bg, fg=theme.TEXT, troughcolor=theme.BG_RAISED,
                  activebackground=theme.ACCENT, highlightthickness=0, bd=0, sliderlength=18, length=length)
    sc.pack(side="right", fill="x", expand=True, padx=(8 if title else 0, 4))
    _show()
    return sc

def _brief_preview(vol, pack=None):
    """🔊 [v84.17] 설정창 ▶ — 고른 보이스 팩(pack, 저장 전 라디오 값)의 브리핑 첫 클립을 그 볼륨으로(없으면 뉴럴 TTS 한 줄)."""
    p = ""
    _old = APP_CONFIG.get("voice_pack", "default")
    try:
        if pack: APP_CONFIG["voice_pack"] = pack
        for n in sorted(_brief_clips().keys()):
            p = _brief_clip_file(n)
            if p: break
    except Exception: p = ""
    finally:
        APP_CONFIG["voice_pack"] = _old
    def _run():
        try:
            if p: _brief_mci_play(p, vol)
            elif vol > 0: _speak_neural_tts("인게임 브리핑 볼륨 확인")
        except Exception as e:
            print(f"[brief] 미리듣기 실패(무시): {type(e).__name__} {e}", flush=True)
    threading.Thread(target=_run, daemon=True).start()

def _spell_prefetch_img(kor):
    """챔프 초상화 bytes 를 백그라운드에서 받아둔다(핫키 스레드) — PhotoImage 는 GUI 틱이 만든다."""
    if not kor or kor in _SPELL_IMG_RAW: return
    def _dl():
        urls = []
        _cid = _champ_id_of(kor)
        if _cid:
            urls.append("https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/"
                        f"default/v1/champion-icons/{_cid}.png")
        _eng = get_champ_eng_name(kor)
        if _eng:
            urls.append(f"https://ddragon.leagueoflegends.com/cdn/{DDRAGON_VERSION}/img/champion/{_eng}.png")
        for u in urls:
            try:
                r = requests.get(u, timeout=3)
                if r.status_code == 200 and r.content: return r.content
            except Exception: pass
        return None
    try:
        _SPELL_IMG_RAW[kor] = _icon_disk_fetch(kor, _dl)   # None = 실패 기록 — 재시도 폭주 방지
    except Exception:
        pass
def _spell_set_clipboard(text):
    """[2026-08-12 사장님 제보 '아무리 눌러도 아무 텍스트도 복사가 안돼'] 64비트 핸들 절단 버그 수정.
       ctypes 의 기본 restype 은 c_int(32비트)라, GlobalAlloc 이 돌려주는 64비트 HGLOBAL 이 잘려서
       들어왔다. 잘린 핸들로 GlobalLock 을 부르면 NULL 이 나오고 memmove(NULL,...) 에서 접근 위반이
       터지는데, 그 예외를 호출부 루프의 except 가 통째로 삼켜 아무 일도 없는 것처럼 보였다.
       restype/argtypes 를 명시해 절단을 없애고, 실패하면 조용히 넘기지 말고 원인을 찍는다."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32; k = ctypes.windll.kernel32
    u.OpenClipboard.argtypes = [wintypes.HWND]; u.OpenClipboard.restype = wintypes.BOOL
    u.EmptyClipboard.restype = wintypes.BOOL
    u.CloseClipboard.restype = wintypes.BOOL
    u.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    u.SetClipboardData.restype = wintypes.HANDLE
    k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]; k.GlobalAlloc.restype = wintypes.HGLOBAL
    k.GlobalLock.argtypes = [wintypes.HGLOBAL]; k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    k.GlobalFree.argtypes = [wintypes.HGLOBAL]; k.GlobalFree.restype = wintypes.HGLOBAL
    opened = False
    for _ in range(10):        # 다른 앱이 클립보드를 쥐고 있으면 잠깐 뒤 재시도
        if u.OpenClipboard(None): opened = True; break
        time.sleep(0.05)
    if not opened:
        print("[spell] 클립보드를 다른 프로그램이 점유 중 — 복사 실패", flush=True); return False
    h = None
    try:
        u.EmptyClipboard()
        data = text.encode("utf-16-le") + b"\x00\x00"
        h = k.GlobalAlloc(0x2002, len(data))          # GMEM_DDESHARE|GMEM_MOVEABLE
        if not h:
            print("[spell] GlobalAlloc 실패 — 복사 실패", flush=True); return False
        ptr = k.GlobalLock(h)
        if not ptr:
            print("[spell] GlobalLock 실패 — 복사 실패", flush=True); return False
        ctypes.memmove(ptr, data, len(data)); k.GlobalUnlock(h)
        if not u.SetClipboardData(13, h):             # CF_UNICODETEXT
            print(f"[spell] SetClipboardData 실패 (err {ctypes.get_last_error()})", flush=True); return False
        h = None                                      # 성공 시 소유권은 OS로 넘어간다 — 우리가 free 하면 안 됨
        return True
    except Exception as e:
        print(f"[spell] 클립보드 쓰기 예외: {type(e).__name__} {e}", flush=True); return False
    finally:
        if h: k.GlobalFree(h)                         # 실패 경로에서만 회수(누수 방지)
        u.CloseClipboard()
def _spell_live(path):
    r = requests.get("https://127.0.0.1:2999/liveclientdata/" + path, verify=False, timeout=1.5)
    return r.json() if r.status_code == 200 else None
def _spell_enemy_champ(pos_key):
    try:
        me = str(_spell_live("activeplayername") or "").strip()
        pl = _spell_live("playerlist") or []
        my_team = next((p.get("team") for p in pl
                        if str(p.get("riotId") or p.get("summonerName") or "") == me), None)
        if not my_team: return None
        for p in pl:
            if p.get("team") != my_team and str(p.get("position") or "").upper() == pos_key:
                return str(p.get("championName") or "").replace(" ", "") or None
    except Exception: pass
    return None
def _spellcheck_hotkey_loop():
    """[2026-08-12 사장님 재제보 '전혀 안 되더라, 이 방법으론 안 되나봐']

    원인을 못 짚은 채 같은 구조를 고치는 건 세 번째다. 이번엔 구조에서 의심스러운 것을 걷어내고,
    무엇보다 **어디서 막혔는지 눈에 보이게** 만든다.

    ① 조합키(Ctrl)를 뺀 새 기본키 — F6~F10. F2~F5 는 롤에서 '아군 시점 전환'이라 조합키를 붙일
       수밖에 없었는데, 조합키가 끼면 롤이 먼저 먹거나 사용자가 Ctrl 을 놓친다.
       롤 기본 키설정은 F1~F5(자신·아군 시점)까지만 쓰고 F6 이상은 비어 있어 단독으로 잡을 수 있다.
       (처음엔 숫자패드로 잡았는데 사장님 키보드가 텐키리스라 못 쓴다 — 2026-08-12 제보)
    ② 키가 눌린 건 잡았는데 뒤 관문에서 걸러진 경우를 전부 로그로 남긴다 — 소유자 불일치·인게임
       미연결·클립보드 실패가 지금까지 조용히 넘어갔다.
    ③ 상태를 gui_data['spell_diag'] 에 실어 분석기 화면에서 바로 확인할 수 있게 한다.
    """
    import ctypes, winsound
    u = ctypes.windll.user32
    u.GetAsyncKeyState.argtypes = [ctypes.c_int]; u.GetAsyncKeyState.restype = ctypes.c_short
    # F6~F10(단독) — 롤은 F1~F5(자신·아군 시점)까지만 쓰고 그 위는 비어 있다
    SOLO = {0x75: ("TOP", "top"), 0x76: ("JUNGLE", "jg"), 0x77: ("MIDDLE", "mid"),
            0x78: ("BOTTOM", "bot"), 0x79: ("UTILITY", "sup")}          # F6 F7 F8 F9 F10
    VK_RECOPY = 0x7A                                                     # F11 — 다시 복사
    # 숫자패드 1~5 도 그대로 받는다(텐키 있는 PC에서 더 편한 사람용)
    NUMPAD = {0x61: ("TOP", "top"), 0x62: ("JUNGLE", "jg"), 0x63: ("MIDDLE", "mid"),
              0x64: ("BOTTOM", "bot"), 0x65: ("UTILITY", "sup")}
    VK_SHIFT, VK_CTRL, VK_NUM0 = 0x10, 0x11, 0x60
    # 🔑 [2026-08-12] 눌림 판정을 최하위 비트(&1)에서 '직접 추적하는 눌림→뗌 전환'으로 교체.
    #   MSDN 명시: &1('마지막 조회 이후 눌림')은 다른 프로세스가 먼저 GetAsyncKeyState 를 부르면
    #   그쪽이 가져가 버린다. 롤 클라이언트처럼 입력을 상시 폴링하는 프로그램과 같이 돌면 키가 씹힌다.
    #   최상위 비트(0x8000, 현재 눌림 상태)는 공유 자원이 아니므로 우리가 에지를 만들면 안 씹힌다.
    _down = {}
    def _pressed(vk):
        cur = bool(u.GetAsyncKeyState(vk) & 0x8000)
        was = _down.get(vk, False)
        _down[vk] = cur
        return cur and not was
    def owner_ok():
        nm = (MY_RIOT_NAME[0] or "").split("#")[0].replace(" ", "").lower()
        return nm in {o.lower() for o in _SPELL_OWNERS}
    def game_time():
        gs = _spell_live("gamestats") or {}
        t = gs.get("gameTime")
        return int(float(t)) if t is not None else None
    def push_clip(now, diag=None, beep=True):
        live = sorted(((n, x) for n, x in _SPELL_TIMERS.items() if x > now), key=lambda e: e[1])
        for n in [n for n, x in _SPELL_TIMERS.items() if x <= now]: _SPELL_TIMERS.pop(n, None)
        if not live:
            if diag: diag("복사할 타이머가 없어요(전부 만료)")
            return
        txt = " ".join(f"{n} {x//60}:{x%60:02d}" for n, x in live)
        ok = _spell_set_clipboard(txt)
        if diag: diag(("복사됨: " + txt) if ok else ("클립보드 쓰기 실패 — " + txt))
        if ok and beep: winsound.MessageBeep(0x40)   # 🔊 위치키는 음성이 대신 — 재복사(F11)만 비프
    def _diag(msg):
        try:
            with gui_lock:
                gui_data["spell_diag"] = msg; gui_data["spell_diag_at"] = time.time()
        except Exception: pass
        print(f"[spell] {msg}", flush=True)
    print("[spell] 헬퍼 시작 — F6/F7/F8/F9/F10 = 탑/정글/미드/원딜/서폿 · F11 = 다시 복사 "
          "(Shift 함께 누르면 신발 272초) · 숫자패드 1~5,0 도 동일", flush=True)
    last_gt = [0]
    while True:
        time.sleep(0.05)
        try:
            hit = None; recopy = False
            for vk in SOLO:                         # F6~F10 — 조합키 없이 바로
                if _pressed(vk): hit = SOLO[vk]
            for vk in NUMPAD:                       # 숫자패드도 동일하게 받는다
                if _pressed(vk): hit = NUMPAD[vk]
            if _pressed(VK_RECOPY) or _pressed(VK_NUM0): recopy = True
            if not (hit or recopy): continue
            if not owner_ok():
                _diag(f"전용 계정이 아니라 무시 — 현재 계정 '{MY_RIOT_NAME[0] or '미확인'}'"); continue
            now = game_time()
            if now is None:
                _diag("인게임 시각을 못 읽음(포트 2999 무응답) — 게임 중에만 동작"); continue
            if now < last_gt[0] - 60: _SPELL_TIMERS.clear(); _SPELL_OVL.clear()   # 새 게임(시각 역행) — 이전 판 타이머 파기
            last_gt[0] = now
            if hit:
                pos_key, fallback = hit
                cd = 272 if (u.GetAsyncKeyState(VK_SHIFT) & 0x8000) else 300
                label = _spell_enemy_champ(pos_key) or fallback
                _SPELL_TIMERS[label] = now + cd
                _SPELL_OVL[pos_key] = {"label": label, "until": time.time() + cd}   # 🕒 오버레이 갱신
                _SPELL_OVL_UI["hidden"] = False                                     # 숨겨놨어도 다시 표시
                _spell_say(_SPELL_POSKOR.get(pos_key, ""), "noflash")               # 🔊 "탑 노플!"
                _spell_prefetch_img(label)                                          # 🖼 초상화 미리 받기
            push_clip(now, _diag, beep=(hit is None))
        except Exception:
            time.sleep(1)

def _spell_overlay_tick(root):
    """🕒 [2026-08-18 사장님 지시] 스펠체크 오버레이 — 탑/정글/미드/원딜/서폿 5줄 상시 표시.
       단축키(F6~F10·숫자패드 1~5)를 누르면 해당 줄의 점멸 타이머가 돌기 시작한다.
       게임 화면 위 '별도 최상위 창'일 뿐 게임 프로세스에는 손대지 않는다(입력 주입·메모리 접근 없음).
       전용 계정(_SPELL_OWNERS)에서만 나타난다. 드래그로 이동(위치 저장) · 우클릭 = 숨김(다음 단축키에 복귀) · 휠 = 크기조절(배율 저장)."""
    try:
        nm = (MY_RIOT_NAME[0] or "").split("#")[0].replace(" ", "").lower()
        U = _SPELL_OVL_UI
        if nm not in {o.lower() for o in _SPELL_OWNERS} or U["hidden"]:
            if U["win"] is not None and U.get("vis"):
                try: U["win"].withdraw()
                except Exception: pass
                U["vis"] = False     # ⚡ [v83.96] 숨김 상태에서 매 틱 withdraw 를 다시 부르지 않는다
            return
        if U["win"] is None:
            w = tk.Toplevel(root)
            w.overrideredirect(True); w.attributes("-topmost", True)
            try: w.attributes("-alpha", 0.85)
            except Exception: pass
            w.configure(bg=theme.BG)
            frame = tk.Frame(w, padx=7, pady=5, **theme.hairline(theme.BG)); frame.pack()
            rows = {}
            for _pk, _kor in _SPELL_OVL_ORDER:
                r = tk.Label(frame, text=f"{_kor}  —", bg=theme.BG, fg=theme.TEXT_MUT, anchor="w")
                r.pack(fill="x", pady=1); rows[_pk] = r
            def _apply_scale(sc):
                # ⚠️ 이미지가 붙은 Label 은 width 단위가 '글자 수'가 아니라 '픽셀'로 바뀐다(v83.20 아이콘 기둥 버그).
                #    항상 투명 자리끼(blank)를 깔아 단위를 픽셀로 고정하고, 폭은 폰트 실측으로 잡는다.
                try: sc = float(sc or 1.0)
                except Exception: sc = 1.0        # config 값 오염 시 1.0 — 여기서 죽으면 틱마다 창 껍데기가 쌓인다
                U["scale"] = min(2.2, max(0.6, sc))
                fs = max(7, int(round(11 * U["scale"])))
                U["isz"] = max(12, int(round(18 * U["scale"])))
                if U.get("font") is None:
                    # UF() 공용 폰트는 메인 창 배율(ui_scale_apply)이 건드려 픽셀 고정폭과 어긋난다 — 전용 폰트 사용
                    try: U["font"] = tkfont.Font(family="Malgun Gothic", size=fs, weight="bold")
                    except Exception: U["font"] = UF(fs, "bold")
                else:
                    try: U["font"].configure(size=fs)
                    except Exception: pass
                _SPELL_IMG_TK.clear()                                   # 초상화는 새 크기로 재생성
                U["blank"] = tk.PhotoImage(width=U["isz"], height=U["isz"])
                try: _tw = U["font"].measure(" 원딜 가나다라마바 00:00 ")   # 초상화 실패 폴백 = 이름 6자 — 최악 폭 기준
                except Exception: _tw = int(190 * U["scale"])
                U["wpx"] = _tw + U["isz"] + 8
                for _lb in rows.values():
                    _lb.config(font=U["font"], width=U["wpx"], image=U["blank"], compound="left")
            drag = {"x": 0, "y": 0}
            def _dn(e): drag["x"], drag["y"] = e.x_root - w.winfo_x(), e.y_root - w.winfo_y()
            def _mv(e): w.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}")
            def _up(e):
                APP_CONFIG["spell_ovl_pos"] = [w.winfo_x(), w.winfo_y()]; save_config(APP_CONFIG)
            def _hide(e): U["hidden"] = True
            def _whl(e):                                                # 🖱 Ctrl+휠 = 크기조절(한 노치 10%)
                # Ctrl 없는 맨 휠은 무시 — Win10/11 호버 스크롤이 게임 카메라 줌 휠을 여기로 라우팅해 오발동한다.
                # Ctrl 판정은 포커스와 무관한 GetAsyncKeyState 우선(게임이 포커스를 쥐면 e.state 가 굳는다).
                try:
                    import ctypes as _ct
                    _ctrl = bool(_ct.windll.user32.GetAsyncKeyState(0x11) & 0x8000)
                except Exception:
                    _ctrl = bool(getattr(e, "state", 0) & 0x4)
                if not _ctrl or (getattr(e, "state", 0) & 0x1): return  # Shift 는 가로휠 표식 — 제외
                _sig = (getattr(e, "serial", 0), getattr(e, "time", 0))
                if U.get("_wser") == _sig: return                       # bindtags 중복 전달 방지(같은 이벤트 2회 발동)
                U["_wser"] = _sig
                _d = getattr(e, "delta", 0)
                _stp = max(1, abs(int(_d)) // 120)                      # 빠른 연사는 한 이벤트에 240/360 으로 합쳐 온다
                s1 = round(min(2.2, max(0.6, U.get("scale", 1.0) * ((1.1 if _d > 0 else 1 / 1.1) ** _stp))), 2)
                if abs(s1 - U.get("scale", 1.0)) < 0.005: return
                _apply_scale(s1)
                APP_CONFIG["spell_ovl_scale"] = U["scale"]
                try:                                                    # 저장은 700ms 디바운스 — 노치마다 디스크 쓰기 방지
                    if U.get("_wsav"): w.after_cancel(U["_wsav"])
                    U["_wsav"] = w.after(700, lambda: (U.__setitem__("_wsav", None), save_config(APP_CONFIG)))
                except Exception:
                    save_config(APP_CONFIG)
            for wd in (w, frame, *rows.values()):
                wd.bind("<ButtonPress-1>", _dn); wd.bind("<B1-Motion>", _mv)
                wd.bind("<ButtonRelease-1>", _up); wd.bind("<Button-3>", _hide)
            w.bind("<MouseWheel>", _whl)   # 휠은 톱레벨 한 곳만 — 자식 이벤트는 bindtags 로 올라온다(중복 발동 방지)
            U["_wser"] = U["_wsav"] = None  # 이전 창의 이벤트 서명·저장 예약 잔재 무효화
            _apply_scale(APP_CONFIG.get("spell_ovl_scale"))
            p = APP_CONFIG.get("spell_ovl_pos")
            try: w.geometry(f"+{int(p[0])}+{int(p[1])}")
            except Exception: w.geometry(f"+12+{max(0, w.winfo_screenheight() // 2 - 90)}")
            U["win"], U["rows"] = w, rows
        w, rows = U["win"], U["rows"]
        # ⚡ [v83.96] 예전엔 500ms 틱마다 deiconify + topmost(SetWindowPos) 를 걸었다 — 창이 이미 떠 있는데도
        #    매번 Z순서를 다시 잡아 게임 화면 위에서 깜박임·입력 지연을 만들었다. 상태가 바뀔 때만 하고,
        #    다른 창이 순서를 바꿔먹는 경우를 대비해 5초에 한 번만 다시 확인한다.
        _vis_now = time.time()
        if (not U.get("vis")) or (_vis_now - float(U.get("vis_ts") or 0) > 5.0):
            try:
                if not U.get("vis"): w.deiconify()
                w.attributes("-topmost", True)
                U["vis"] = True; U["vis_ts"] = _vis_now
            except Exception: pass
        _now = time.time()
        for _pk, _kor in _SPELL_OVL_ORDER:
            t = _SPELL_OVL.get(_pk); lb = rows[_pk]
            if not t:
                lb.config(text=f"{_kor}  —", fg=theme.TEXT_MUT, image=U["blank"]); continue
            left = int(t["until"] - _now)
            name = str(t.get("label") or "")[:6]
            # 🖼 챔프 초상화 — 프리페치된 bytes 로 GUI 스레드에서만 PhotoImage 생성(이름 텍스트 대체)
            _img = _SPELL_IMG_TK.get(t.get("label"))
            if _img is None and _SPELL_IMG_RAW.get(t.get("label")) and PILLOW_INSTALLED:
                try:
                    _im = Image.open(BytesIO(_SPELL_IMG_RAW[t["label"]])).convert("RGBA").resize((U["isz"], U["isz"]), Image.Resampling.LANCZOS)
                    _img = ImageTk.PhotoImage(_im); _SPELL_IMG_TK[t["label"]] = _img
                except Exception: _SPELL_IMG_TK[t["label"]] = None; _img = None
            _shown = "" if _img else f" {name}"
            lb.config(image=(_img if _img is not None else U["blank"]))
            if left > 0:
                lb.config(text=f"{_kor}{_shown} {left // 60}:{left % 60:02d}",
                          fg=(theme.LOSE if left <= 30 else theme.GOLD))
            elif left > -12:                                    # 만료 직후 12초 'UP!' 강조
                if not t.get("said_up"):
                    t["said_up"] = True
                    _spell_say(_kor, "flashon")                  # 🔊 "탑 플 온!"
                lb.config(text=f"{_kor}{_shown} UP!", fg=theme.SUCCESS_SOFT)
            else:
                _SPELL_OVL.pop(_pk, None)
                lb.config(text=f"{_kor}  —", fg=theme.TEXT_MUT, image=U["blank"])
    except Exception:
        pass
    finally:
        try: root.after(500, lambda: _spell_overlay_tick(root))
        except Exception: pass


def announce_patch_if_updated():
    """신버전으로 업데이트된 뒤 첫 실행 시, 릴리스 노트를 웹훅으로 1회 알림.
       호스트(token.txt 보유)만 발송 → 배포본 다수가 중복 도배하는 것 방지.

       [v82.51 사장님 지시] 패치노트는 분석기·웹·봇을 묶어 CI(patch-note 워크플로)에서 발송한다.
       분석기가 따로 또 보내면 같은 내용이 두 번 올라가므로 기본 비활성 —
       CI를 못 쓰는 상황에서만 환경변수 PATCH_NOTE_SELF=1 로 되살린다."""
    if os.environ.get("PATCH_NOTE_SELF") != "1":
        try:                                            # 버전 기록만 갱신(다음에 켜도 과거분 도배 방지)
            cfg = load_config()
            if cfg.get("last_patch_version") != CURRENT_VERSION:
                cfg["last_patch_version"] = CURRENT_VERSION; save_config(cfg)
        except Exception: pass
        return
    try:
        if not load_bot_token(): return                 # 호스트 1대만
        cfg = load_config()
        if cfg.get("last_patch_version") == CURRENT_VERSION: return   # 같은 버전 재시작은 무시
        note = ""
        try:
            r = requests.get("https://api.github.com/repos/kjp1583-art/squad-analyzer/releases/latest", timeout=6)
            if r.status_code == 200:
                note = (r.json().get("body") or "").strip()
                for _m in ("\n---", "🔐"):        # '---' 이하(다운로드 안내·SHA256 등 기술 푸터)는 디스코드 패치노트에 노출 안 함
                    note = note.split(_m)[0]
                # [2026-07-21 사장님 지시] SHA256 등 기술 줄은 위치 불문 제거(구분선 없이 본문에 섞여도 필터)
                note = "\n".join(l for l in note.splitlines()
                                 if not l.strip().lower().startswith(("sha256", "sha-256", "checksum")))
                note = note.strip()[:500]
        except Exception: pass
        cfg["last_patch_version"] = CURRENT_VERSION
        save_config(cfg)
        msg = f"🔔 **스쿼드해체분석기 v{CURRENT_VERSION} 업데이트 적용됨**"
        if note: msg += chr(10) + note
        msg += chr(10) + "⚠️ **구버전 사용 중이신 분은 분석기를 껐다 켜면 자동 업데이트됩니다!**"
        try:                                            # 패치노트 전용 웹훅으로 발송(내전기록 채널과 분리)
            requests.post(PATCH_WEBHOOK_URL, json={"content": msg}, timeout=5)
        except Exception: pass
    except Exception: pass

# =========================================================================
# 🎖 내부티어 (클랜 자체 평가표) — squad.gg 웹과 동일하게 유지 (클랜원 정보)
# =========================================================================
TIER_DATA = {
    "1上": ["새벽문앙","여니","나는빌레","승수","KBJ0628"],
    "1中": ["Daype","나눙강운","태웅","난오눅만살아","삼겹살맛있더라","야릇한언니돌","빨디즈장군이","은화","베볼배볼","용죤전사","默言","vaundy","두우쿠우","수직낙하하는중","최강У도깨비","꿩79","무새","앵섭","겨울"],
    "1下": ["지르","별구름비","뭉탱이","조금늙음","SiahK","예니야","앙꼬없","파랑","순애","지옥의왕","프싱","반가","뎁뚜처럼","태희","수화은연","새우깡","Gyuse0k","apmidplzz","불전마사지소환사","맛동산장인유미","그냥해","weiha","가보자","시원"],
    "2上": ["하오","아기설탕이","격품","덕현하콩만돌","오리고기(꼬눈)","Planb","Widersehen","piacerdamor","촛파","영유아기달달핀","오뎅이","아기빠급이","아이스아메리카노","가리비","쭌생","신정수","꽃을피우니","BeakYerin","나야","지율게없다구","고구마","SOOP거북00","재첩국","팀원과쌔우지말자","아기언지니","쌉처바"],
    "2中": ["민병이","한입","타나","즐거워하부하루","maru","맨헤라공원펜티도둑","사랑두리공이","loaa","dacapo","새찡","김쪼랭","섬광","한별","러버덕","무빙","derek","힝구리","누누","개구리","간절한영에소환사","별빛하민","정글위치생각해요"],
    "2下": ["집중겜","피파하고싶다으아","아라","브론즈장인신지드","풋뼛풍커리","4단강등고승현","건백","건빡","모근이","아기선도부","옴팡이","지노","hee츠","배고배고","태양","텍스","밍구","아기레명이","오함마","아리"],
    "3上": ["윤가","JESTER","pontior","나르아빠","chihuahua","봇치","조선제일하리보","칼든인간백정","que사디아","모득희","체소초보다","용수없어도이겨","나쁜마음고처먹기","흐접부어","먹찌","젠이즈","9DYeok","태민교육","감자피덕","니퍼펜치골라"],
    "3中": ["튀긴사이다","hehehi","과자테두리","鐵뱅꽂皇","上대탑노물갱즙","용감한앰스터","TheCarterIII","춘식이","치아요청","요트","천고래인저"],
    "3下": ["탱크보이","탱크보이 이우경","주옥망겜","발목에모기물림","뇌룡오공","へいちょうねこ","단무지싫어","선생짓못해먹겠네"],
}
# 닉변 반영 (구닉이 표에 있던 사람의 현재 닉 → 같은 티어)
TIER_NICK = {
    "언진":"2上","RayB":"2上","현타온덕현하콩":"2上","설탕":"2上","十代":"2上","사슬":"2上",
    "레멍이":"2下","앙앵모르딱":"1中","망무새":"1中","뽀뽀":"1下",
    "윤슬":"3中","윤카":"3上","주옥갓겜":"3下","병장고양이":"3下","김야웅":"2中",
    "우거":"1下","카페":"3中","나만":"3中","ascass":"2上","커리크랩칠리크림":"2上",
    "레알티슈도둑":"2中","듀우쿠우":"2中","새벽문앞":"1上","맨헤라공원팬티도둑":"2中","뵤뵤":"1下",
}
TIER_ORDER_LIST = ["0","1上","1中","1下","2上","2中","2下","3上","3中","3下"]  # "0"=0티어(최상위, 上/中/下 없음)
def tnorm(s):
    memo = getattr(tnorm, "_memo", None)      # 함수 자기 사본 — 이 함수만 떼어 쓰는 테스트·백테스트에서도 동작
    if memo is None:
        memo = tnorm._memo = {}
    try:
        return memo[s]
    except (KeyError, TypeError):
        pass
    v = "".join(str(s or "").split("#")[0].lower().split())
    try:
        if len(memo) >= 8192: memo.clear()   # 무한 증가 방지
        memo[s] = v
    except TypeError: pass
    return v
TIER_OF = {}
for _t, _names in TIER_DATA.items():
    for _nm in _names: TIER_OF[tnorm(_nm)] = _t
for _nm, _t in TIER_NICK.items(): TIER_OF[tnorm(_nm)] = _t
def tier_of(name):
    t = TIER_OF.get(tnorm(name))
    if t: return t
    # 🔗 [v82.50] 부계정 이름으로 조회된 경우 본계정 티어로 폴백(웹 tierOf와 동일 규칙).
    #    CLAN_TIERS에서 부계정 행을 지워도 과거 기록(부계정 닉으로 남은 행)이 티어 미보유로 떨어지지 않게 한다.
    try:
        mn = get_main_name(name)
        if mn and tnorm(mn) != tnorm(name): return TIER_OF.get(tnorm(mn))
    except Exception: pass
    return None

# ⚖️ 분석기·웹 공용 우열 기준 (2026-08-18 사장님 지시: "실력+내부티어 모든걸 고려한 같은 우열판단기준")
#    squad.gg '내전 밸런스 사후 평가'와 같은 산식 — 1인분 전력 = (내부티어 점수 + 내전 통산승률 수축×10)/2,
#    팀 예상승률 = 50 + 전력차×4 (15~85). 솔랭 아이콘·연승 가중은 제거(웹이 볼 수 없는 값이라 기준이 갈린다).
_UT_RK = {"上": 0, "中": 1, "下": 2}
def _unified_tier_score(tv):
    """내부티어 → 점수(웹 tierScore와 동일: 0티어 11 · 1上 9 … 3下 1). 미보유는 6(중립)."""
    tv = str(tv or "").strip()
    if not tv or not tv[0].isdigit(): return 6
    return 12 - (int(tv[0]) * 3 + _UT_RK.get(tv[1] if len(tv) > 1 else "", 1))

def _unified_power_one(name, s_data):
    """1인분 전력 — 내부티어 절반 + 내전 통산승률(K=8 수축) 절반. 전력차 1 = 예상승률 4%p."""
    s_data = s_data or {}
    g = s_data.get('games', 0); raw = s_data.get('overall_wr', 0.5)
    K = 8
    shrunk = (raw * g + 0.5 * K) / (g + K)
    return (_unified_tier_score(tier_of(name or '')) + shrunk * 10) / 2

# ===== 내부티어 SSOT (CLAN_TIERS 시트) =====
def load_clan_tiers(rows=None):
    """CLAN_TIERS 시트에서 {tnorm(닉네임): 티어} 읽어 TIER_OF 재구성. 실패/빈 시트면 하드코딩 유지.
       rows 를 주면 이미 당겨온 행을 그대로 쓴다([v83.86] connect_sheet 의 gviz 병렬 프리로드 결과)."""
    try:
        if rows is None:
            if not global_spreadsheet: return
            ws = global_spreadsheet.worksheet("CLAN_TIERS")
            rows = ws.get_all_values()
        if not rows or len(rows) < 2: return
        h = rows[0]
        ni = h.index("닉네임") if "닉네임" in h else 0
        ti = h.index("티어") if "티어" in h else 1
        new_map = {}
        for r in rows[1:]:
            if len(r) > max(ni, ti):
                nm = str(r[ni]).strip(); t = str(r[ti]).strip()
                if nm and t: new_map[tnorm(nm)] = t
        if new_map:
            TIER_OF.clear(); TIER_OF.update(new_map)
    except Exception: pass

# ===== 선언 포지션(디스코드 역할 탑(주)/정글(부)… → CLAN_POSITIONS 시트, sync_positions.py가 매일 갱신) =====
POSITION_OF = {}   # tnorm(닉네임) -> (주포지션, 부포지션문자열)  예: ("탑", "정글/미드") / 부포 "ALL"=전포지션
def load_clan_positions(rows=None):
    """CLAN_POSITIONS 시트에서 선언 주/부 포지션 로드(내부티어표 표시용).
       rows 를 주면 이미 당겨온 행을 그대로 쓴다([v83.86] connect_sheet 의 gviz 병렬 프리로드 결과)."""
    try:
        if rows is None:
            if not global_spreadsheet: return
            rows = global_spreadsheet.worksheet("CLAN_POSITIONS").get_all_values()
        if not rows or len(rows) < 2: return
        h = rows[0]
        ni = h.index("닉네임") if "닉네임" in h else 0
        mi = h.index("주포지션") if "주포지션" in h else 2
        si = h.index("부포지션") if "부포지션" in h else 3
        new_map = {}
        for r in rows[1:]:
            if len(r) > max(ni, mi, si) and str(r[ni]).strip():
                new_map[tnorm(r[ni])] = (str(r[mi]).strip(), str(r[si]).strip())
        if new_map:
            POSITION_OF.clear(); POSITION_OF.update(new_map)
    except Exception: pass

def position_label(name):
    """'탑(주)·정글/미드(부)' 형태 라벨. 선언 포지션 없으면 빈 문자열."""
    mp, sp = POSITION_OF.get(tnorm(name), ("", ""))
    parts = []
    if mp: parts.append(f"{mp}(주)")
    if sp: parts.append(("전라인" if sp == "ALL" else sp) + "(부)")
    return "·".join(parts)

def _clan_tiers_ws():
    if not global_spreadsheet: return None
    try:
        return global_spreadsheet.worksheet("CLAN_TIERS")
    except Exception:
        try:
            ws = global_spreadsheet.add_worksheet(title="CLAN_TIERS", rows="600", cols="4")
            ws.append_row(["닉네임", "티어"])
            return ws
        except Exception: return None

def save_clan_tier(name, tier):
    """CLAN_TIERS upsert: 닉(tnorm) 있으면 티어 변경, 없으면 추가."""
    try:
        ws = _clan_tiers_ws()
        if not ws: return False
        rows = ws.get_all_values()
        h = rows[0] if rows else ["닉네임", "티어"]
        ni = h.index("닉네임") if "닉네임" in h else 0
        ti = h.index("티어") if "티어" in h else 1
        key = tnorm(name)
        for idx, r in enumerate(rows[1:], start=2):
            if len(r) > ni and tnorm(r[ni]) == key:
                ws.update_cell(idx, ti + 1, tier); load_clan_tiers(); return True
        new = [""] * max(len(h), 2); new[ni] = name; new[ti] = tier
        ws.append_row(new); load_clan_tiers(); return True
    except Exception:
        return False

def delete_clan_tier(name):
    try:
        ws = _clan_tiers_ws()
        if not ws: return False
        rows = ws.get_all_values()
        h = rows[0]; ni = h.index("닉네임") if "닉네임" in h else 0
        key = tnorm(name)
        for idx, r in enumerate(rows[1:], start=2):
            if len(r) > ni and tnorm(r[ni]) == key:
                ws.delete_rows(idx); load_clan_tiers(); return True
        return False
    except Exception:
        return False

def list_clan_tiers():
    """현재 CLAN_TIERS 전체 [(닉,티어)] (관리 UI용)."""
    try:
        ws = _clan_tiers_ws()
        if ws:
            rows = ws.get_all_values()
            if rows and len(rows) >= 2:
                h = rows[0]
                ni = h.index("닉네임") if "닉네임" in h else 0
                ti = h.index("티어") if "티어" in h else 1
                return [(r[ni].strip(), r[ti].strip()) for r in rows[1:]
                        if len(r) > max(ni, ti) and r[ni].strip()]
    except Exception: pass
    return []

# ===== 마스터 내부티어표 자동 동기화(2026-07-03 사장님 지시: "항상 무조건 연동유지") =====
# 사장님이 직접 편집하는 시각적 티어 차트(별도 시트) → CLAN_TIERS(SSOT) 를 호스트가 15분 주기 upsert(추가·변경만, 삭제 없음).
# 읽기는 전부 공개 gviz CSV(서비스계정 읽기 할당량 0), 쓰기만 서비스계정(별개 할당량) — 429 상황에도 안전.
MASTER_TIER_SHEET_ID = "1UFuAYsXZGMquChIZY-HGsEbE5fmzk4apgWEwthvpQ44"
CLAN_TIERS_GID = 354094721

def _fetch_public_csv(doc_id, gid=None, sheet=None, headers=None, timeout=20):
    import urllib.request, urllib.parse
    q = ("gid=" + str(gid)) if gid is not None else ("sheet=" + urllib.parse.quote(str(sheet)))
    if headers is not None: q += "&headers=" + str(headers)   # 데이터 시트는 headers=1 권장(다중행 헤더 오감지 방지)
    url = "https://docs.google.com/spreadsheets/d/" + doc_id + "/gviz/tq?tqx=out:csv&" + q
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")

def _parse_master_tier_chart(csv_text):
    """시각적 격자 차트 → [(닉,티어)]. 등급행(上/中/下) 기준 열 동적 매핑(열 이동에도 안전). 실패·규모미달 시 None."""
    import csv as _csv, io as _io
    rows = list(_csv.reader(_io.StringIO(csv_text)))
    gr = -1
    for i, r in enumerate(rows):
        vals = [x.strip() for x in r]
        if "上등급" in vals and "下등급" in vals:
            gr = i; break
    if gr < 1: return None
    grp_row = rows[gr - 1]                       # 바로 윗행 = 그룹(0티어/I/II/III)
    GRP = {"0티어": "0", "I티어": "1", "II티어": "2", "III티어": "3"}
    col_tier = {}; cur = None
    width = max(len(grp_row), len(rows[gr]))
    for c in range(width):
        g_raw = (grp_row[c] if c < len(grp_row) else "").replace(" ", "").strip()
        if g_raw in GRP: cur = GRP[g_raw]
        if g_raw == "0티어":
            col_tier[c] = "0"; continue
        gd = (rows[gr][c] if c < len(rows[gr]) else "").strip()
        if cur and cur != "0" and gd[:1] in ("上", "中", "下"):
            col_tier[c] = cur + gd[0]
    if len(col_tier) < 7: return None            # 열 매핑 절반 미만=구조 변경 → 스킵
    out = []
    for r in rows[gr + 2:]:                      # gr+1=닉네임 헤더행 → 그 다음부터
        c1 = (r[1] if len(r) > 1 else "").strip()
        if re.match(r"^\d?티어", c1): break      # 하단 legend('0티어'/'1티어 상'…) 도달 시 중단
        for c, tier in col_tier.items():
            nm = (r[c] if len(r) > c else "").strip()
            if not nm or nm == "-": continue
            if ("티어" in nm) or ("등급" in nm) or nm == "닉네임": continue
            out.append((nm, tier))
    return out if len(out) >= 80 else None       # 규모 미달=편집 중일 가능성 → 이번 주기 스킵

def sync_master_tier_chart():
    """마스터 차트 → CLAN_TIERS upsert(추가·변경만, 삭제 없음). 변동 있을 때만 1회 전체쓰기. 호스트에서만 호출."""
    try:
        master = _parse_master_tier_chart(_fetch_public_csv(MASTER_TIER_SHEET_ID, 0))
        if not master: return False
        import csv as _csv, io as _io
        cur_rows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, CLAN_TIERS_GID))))
        if not cur_rows or (cur_rows[0][0] if cur_rows[0] else "").strip() != "닉네임": return False
        cur_data = [[r[0].strip(), (r[1].strip() if len(r) > 1 else "")] for r in cur_rows[1:] if r and r[0].strip()]
        if len(cur_data) < 150: return False     # gviz 잘림 등 이상 → 전체쓰기 금지(안전판)
        m_map = {}; m_order = []
        for nm, t in master:
            k = tnorm(nm)
            if k not in m_map: m_order.append(k)
            m_map[k] = (nm, t)
        changed = 0; matched = set(); out_rows = []; hist = []   # hist: 🎖 티어 변동 이력(TIER_HISTORY)
        for nk, tier in cur_data:
            k = tnorm(nk)
            if k in m_map:
                matched.add(k)
                if m_map[k][1] != tier:
                    changed += 1
                    hist.append([nk, tier, m_map[k][1]])         # [닉, 이전티어, 새티어]
                out_rows.append([nk, m_map[k][1]])
            else:
                out_rows.append([nk, tier])      # 표에 없는 기존 인원은 유지(삭제 없음)
        appends = [m_map[k] for k in m_order if k not in matched]
        for nm, t in appends: hist.append([nm, "", t])           # 신규 부여(이전티어 없음)
        if changed == 0 and not appends: return True   # 이미 일치 → 쓰기 생략
        full = [["닉네임", "티어"]] + out_rows + [[nm, t] for nm, t in appends]
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/spreadsheets",
                 "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(resource_path('credentials.json.json'), scope)
        tok = creds.get_access_token().access_token
        url = ("https://sheets.googleapis.com/v4/spreadsheets/" + DOCUMENT_ID +
               "/values/CLAN_TIERS!A1?valueInputOption=RAW")
        resp = requests.put(url, headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
                            data=json.dumps({"values": full}), timeout=30)
        if resp.status_code == 200:
            _append_tier_history(hist, tok)      # 🎖 티어 변동 이력 적재(웹 '내부티어 기록' 카드)
            try: load_clan_tiers()               # 앱 메모리 즉시 갱신
            except Exception: pass
            return True
        return False
    except Exception:
        return False

def _append_tier_history(hist, tok):
    """🎖 [2026-07-15 사장님 지시] 티어 변동을 TIER_HISTORY 시트에 append (op.gg 과거티어 스타일 기록).
       CLAN_TIERS는 현재값만 덮어쓰므로 변동 기록이 남지 않던 문제를 보완. 변동이 있을 때만, 1회만 시도(쿼터 안전)."""
    if not hist: return
    try:
        today = time.strftime("%Y-%m-%d")        # 호스트 PC 로컬시간(KST)
        rows = [[nk, prev, new, today] for nk, prev, new in hist]
        url = ("https://sheets.googleapis.com/v4/spreadsheets/" + DOCUMENT_ID +
               "/values/TIER_HISTORY!A1:D1:append?valueInputOption=RAW&insertDataOption=INSERT_ROWS")
        r = requests.post(url, headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
                          data=json.dumps({"values": rows}), timeout=30)
        if r.status_code == 200:
            print(f"[tier] 티어 변동 {len(rows)}건 → TIER_HISTORY 기록", flush=True)
        else:
            print(f"[tier] TIER_HISTORY 기록 실패({r.status_code}) — 이번 변동은 미기록", flush=True)
    except Exception as e:
        print(f"[tier] TIER_HISTORY 기록 예외: {e}", flush=True)   # 실패해도 본 동기화는 계속

# ===== 솔로랭크 조회(Riot API) — 내부티어 평가의 객관 앵커. riot_key.txt 있을 때만 작동 =====
def load_riot_key():
    """riot_key.txt(호스트 로컬)에서 Riot API 키 로드. 없으면 None → 솔랭 기능 비활성."""
    base = os.path.dirname(os.path.abspath(sys.argv[0]))
    for p in [resource_path("riot_key.txt"), os.path.join(base, "riot_key.txt"),
              r"C:\SquadAnalyzer\riot_key.txt", os.path.join(base, "..", "SquadBot", "riot_key.txt")]:
        try:
            if p and os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f: k = f.read().strip()
                if k: return k
        except Exception: pass
    return None

# ===== 🧠 [v81.74 사장님 지시] 밴픽 실시간 코칭 — claude_key.txt 있는 PC에서만 작동(없으면 완전 비활성) =====
#   설계: 내 픽 차례에만 1회 호출(밴픽 30초 제한 → 저지연 우선). 컨텍스트는 '현재 밴픽판 + 내 챔프풀'만(작음).
#   비용: 시스템 프롬프트(코칭 규칙+클랜 챔프 메타)는 프롬프트 캐싱 → 2번째 호출부터 그 부분 1/10 가격.
def load_claude_key():
    """claude_key.txt에서 Anthropic API 키 로드. 없으면 None → 스해분PRO 비활성(타 클랜원 무해).
       [v81.75] 메모장이 붙이는 '.txt.txt', 대소문자, 흔한 설치 경로까지 폭넓게 탐색(사장님 '키 넣었는데 안 됨' 대응)."""
    base = os.path.dirname(os.path.abspath(sys.argv[0]))
    names = ["claude_key.txt", "claude_key.txt.txt", "claude_key", "CLAUDE_KEY.txt"]
    dirs = [base, os.path.join(base, ".."), r"C:\SquadAnalyzer", os.path.expanduser("~\\Desktop"),
            os.path.expanduser("~"), os.getcwd()]
    cands = [resource_path("claude_key.txt")]
    for d in dirs:
        for n in names:
            try: cands.append(os.path.join(d, n))
            except Exception: pass
    for p in cands:
        try:
            if p and os.path.exists(p):
                with open(p, "r", encoding="utf-8-sig") as f: k = f.read().strip().strip('"').strip("'")
                if k and k.startswith("sk-"):
                    return k
                if k:   # 파일은 있는데 내용이 키 형식이 아님 → 화면에 알림(조용한 실패 방지)
                    with gui_lock:
                        gui_data["draft_advice"] = f"⚠️ 스해분PRO: 키 파일 내용이 이상해요\n({os.path.basename(p)} — 'sk-'로 시작해야 합니다)"
                        gui_data["draft_advice_ts"] = time.time()
        except Exception: pass
    return None

# ── 📈 [2026-08-23 사장님 지시] 조합 승률 통계(lol-draft-game.com · 프로경기 79,778판 2019~2026) ──
#    정적 meta.json(챔프 base 승률·포지션별 카운터·시너지·밴 위협도)을 받아 로컬 계산 후
#    밴픽 프롬프트에 '고승률픽/위협도 표'로 주입한다. 절대 지표가 아니라 참고 신호(AUC 0.61).
# 🏠 클랜 내전판 조합 통계(clan_meta.json, ai-eval-data) — 프로 통계와 같은 개념을 우리 데이터로.
#    소표본이라 전 지표 수축 승률([승률, 판수] 쌍). tooling/mk_clan_meta.py 가 생성한다.
_CLANSTAT_URL = "https://raw.githubusercontent.com/kjp1583-art/squad-analyzer/ai-eval-data/clan_meta.json"
_CLANSTAT = {"meta": None, "tried": 0.0}

def _clanstat_meta():
    now = time.time()
    if _CLANSTAT["meta"] is not None: return _CLANSTAT["meta"]
    if now - _CLANSTAT["tried"] < 600: return None
    _CLANSTAT["tried"] = now
    fp = os.path.join(CONFIG_DIR, "clan_meta.json")
    try:
        if os.path.exists(fp) and now - os.path.getmtime(fp) < 86400:
            with open(fp, encoding="utf-8") as f: _CLANSTAT["meta"] = json.load(f)
            return _CLANSTAT["meta"]
    except Exception: pass
    try:
        r = requests.get(_CLANSTAT_URL, timeout=5)
        if r.status_code == 200:
            m = r.json()
            if m.get("champions"):
                _CLANSTAT["meta"] = m
                try:
                    with open(fp, "w", encoding="utf-8") as f: json.dump(m, f, ensure_ascii=False)
                except Exception: pass
                print(f"[clanstat] 내전 조합 통계 로드 — {m.get('n_games')}게임", flush=True)
                return m
    except Exception as e:
        print(f"[clanstat] 로드 실패(무시): {e}", flush=True)
    return None

def _clanstat_nc(s2): return str(s2 or "").replace(" ", "").strip()

def _clanstat_pick_lines(my_pos, lane_enemy, ally_champs):
    """픽: 이 맞라인 상대를 실제로 이겨 본 클랜 내전 픽 + 아군 확정픽과 같이 이긴 조합."""
    M = _clanstat_meta()
    pos = str(my_pos or "").strip()
    if not M or pos not in ("탑", "정글", "미드", "원딜", "서폿"): return []
    out = []
    le = _clanstat_nc(lane_enemy)
    if le:
        rows = []
        for a, mm in (M.get("counter") or {}).get(pos, {}).items():
            v = mm.get(le)
            if v: rows.append((v[0], v[1], a))
        rows.sort(key=lambda x: (-x[0], -x[1]))
        for wr, n, a in rows[:5]:
            out.append(f"{a} vs {lane_enemy} — 내전 {n}판 수축승률 {wr*100:.0f}%")
    syn = M.get("synergy") or {}
    srows = []
    for al in (ally_champs or []):
        ak = _clanstat_nc(al)
        for k2, v in syn.items():
            p1, p2 = k2.split("|")
            if ak == p1: srows.append((v[0], v[1], p2, al))
            elif ak == p2: srows.append((v[0], v[1], p1, al))
    srows.sort(key=lambda x: (-x[0], -x[1]))
    for wr, n, c2, al in srows[:4]:
        if wr >= 0.53: out.append(f"{c2} + 아군 {al} — 내전 {n}판 수축승률 {wr*100:.0f}%")
    return out

def _clanstat_ban_lines(enemy_pool_champs):
    """밴: 상대 후보 챔프가 내전에서 잡혔을 때의 실측 승률(높으면 위협)."""
    M = _clanstat_meta()
    if not M: return []
    CH = {c["name"]: c for c in M.get("champions") or []}
    rows = []
    for kor in enemy_pool_champs or []:
        c = CH.get(_clanstat_nc(kor))
        if c and c.get("wr", 0.5) >= 0.53:
            rows.append((c["wr"], c["n"], kor))
    rows.sort(key=lambda x: -x[0])
    return [f"{kor} — 내전 {n}판 수축승률 {wr*100:.0f}%" for wr, n, kor in rows[:6]]

_LDG_URL = "https://lol-draft-game.com/data/meta.json"
_LDG = {"meta": None, "ts": 0.0, "tried": 0.0}
_LDG_POS = {"탑": "top", "정글": "jng", "미드": "mid", "원딜": "bot", "서폿": "sup"}

def _ldg_meta():
    """7일 파일 캐시 → 메모리. 실패하면 None(기능 통째 무시 — 밴픽왕은 기존대로 동작)."""
    now = time.time()
    if _LDG["meta"] is not None: return _LDG["meta"]
    if now - _LDG["tried"] < 600: return None      # 실패 직후 10분간 재시도 안 함
    _LDG["tried"] = now
    fp = os.path.join(CONFIG_DIR, "ldg_meta.json")
    try:
        if os.path.exists(fp) and now - os.path.getmtime(fp) < 7 * 86400:
            with open(fp, encoding="utf-8") as f: _LDG["meta"] = json.load(f)
            return _LDG["meta"]
    except Exception: pass
    try:
        r = requests.get(_LDG_URL, timeout=5)
        if r.status_code == 200:
            m = r.json()
            if m.get("champions") and m.get("model"):
                _LDG["meta"] = m
                try:
                    with open(fp, "w", encoding="utf-8") as f: json.dump(m, f)
                except Exception: pass
                print(f"[ldg] 조합승률 통계 로드 — 챔프 {len(m['champions'])}", flush=True)
                return m
    except Exception as e:
        print(f"[ldg] 통계 로드 실패(무시): {e}", flush=True)
    return None

_LDG_ALIAS = {"monkeyking": "wukong", "nunu": "nunuwillump", "renata": "renataglasc"}   # ddragon id ↔ 통계 key 표기차
def _ldg_key(kor):
    try:
        e = get_champ_eng_name(kor)
        if not e: return None
        k = e.lower()
        return _LDG_ALIAS.get(k, k)
    except Exception: return None

def _ldg_pick_lines(my_pos, lane_enemy, ally_champs):
    """픽 모드: 내 포지션 기준 '프로경기 고승률픽' 상위 — 상대 카운터·아군 시너지·표본승률."""
    M = _ldg_meta()
    pos = _LDG_POS.get(str(my_pos or "").strip())
    if not M or not pos: return []
    import math as _m
    CH = {c["key"]: c for c in M["champions"]}
    KOR = {}          # key → 한글명(분석기 매핑 역이용)
    try:
        for _cid, _d in global_champ_map.items():
            k = str(_d.get("eng") or "").lower()
            if k and k not in KOR: KOR[k] = _d.get("kor") or _d.get("eng")
    except Exception: pass
    le = _ldg_key(str(lane_enemy or "").strip())
    allies = [k for k in (_ldg_key(a) for a in (ally_champs or [])) if k]
    ctab = (M.get("counter") or {}).get(pos) or {}
    syn = M.get("synergy") or {}
    _lg = lambda p2: _m.log(max(0.02, min(0.98, p2)) / (1 - max(0.02, min(0.98, p2))))
    rows = []
    for k, c in CH.items():
        if (c.get("position_share") or {}).get(pos, 0) < 0.05: continue
        if c.get("n_pick", 0) < 300: continue
        cw = ((ctab.get(k) or {}).get(le)) if le else None
        sv = [syn.get("|".join(sorted([k, a]))) for a in allies]
        sv = [x for x in sv if x is not None]
        sm = (sum(sv) / len(sv)) if sv else None
        score = (_lg(cw) if cw is not None else 0) * 1.2 + ((sm - 0.5) * 4 if sm is not None else 0) + _lg(c.get("base_wr", 0.5))
        rows.append((score, k, cw, sm, c.get("base_wr")))
    rows.sort(key=lambda x: -x[0])
    out = []
    for _sc, k, cw, sm, bw in rows[:8]:
        nm = KOR.get(k, k)
        seg = [f"{nm}"]
        if cw is not None: seg.append(f"vs {lane_enemy} 승률 {cw*100:.1f}%")
        if sm is not None: seg.append(f"아군시너지 {('+' if sm >= 0.5 else '')}{(sm-0.5)*100:.1f}%p")
        seg.append(f"표본승률 {bw*100:.1f}%")
        out.append(" · ".join(seg))
    return out

def _ldg_ban_lines(enemy_pool_champs, ally_champs):
    """밴 모드: 상대 챔프폭 후보의 프로경기 밴 위협도 + 아군 확정픽 상대 카운터."""
    M = _ldg_meta()
    if not M: return []
    ban = M.get("ban") or {}
    CH = {c["key"]: c for c in M["champions"]}
    rows = []
    for kor in enemy_pool_champs or []:
        k = _ldg_key(kor)
        if not k or k not in CH: continue
        th = (ban.get(k) or {}).get("threat", 0)
        rows.append((th, kor, CH[k].get("base_wr", 0.5)))
    rows.sort(key=lambda x: -x[0])
    return [f"{kor} — 위협도 {th*1000:.1f} · 표본승률 {bw*100:.1f}%" for th, kor, bw in rows[:8] if th > 0]

DRAFT_MODEL = "claude-haiku-4-5"    # [8/23 사장님] 밴픽 추천이 느리다 → 최저지연 모델(TTFT·출력속도 최상, 비용 1/3). 품질 아쉬우면 claude-sonnet-5 복귀
# ⚙️ Haiku 4.5 는 thinking·output_config(effort) 파라미터를 받지 않는다(400) — Sonnet 계열로 되돌릴 때만 붙는다.
_DRAFT_XTRA = {} if DRAFT_MODEL.startswith("claude-haiku") else {
    "thinking": {"type": "disabled"},          # 밴픽 30초 제한 → 저지연 최우선
    "output_config": {"effort": "medium"},     # [v81.77] 상성 판단 품질 ↑ (low는 매치업을 대충 봄)
}
_DRAFT_SEEN = set()                 # 같은 밴픽 상황 중복 호출 방지(상태 해시)
_DRAFT_BUSY = [False]
_DRAFT_POOL_CACHE = {}              # {내이름: [(챔프, 판수, 승)]} — 밴픽당 1회 계산

# ===== 🧬 [2026-11-27 사장님 지시] 스해분PRO 성능향상 ①②③ — 사람 단위(LINK)·최근성·포지션 확률·사전 스코어링 =====
#   "스해분PRO 성능향상안 1~5번 전체를 단계별로 테스트 포함해서 구현하고 머지해 줘."
#   ⚠️ 이 블록은 **추천 엔진의 자료 집계·점수 계산**만 맡는다 — 로비·포지션 감지(lol_lobby_scout / LCU 파싱)는
#      손대지 않는다. 시트에서 읽은 사실을 어떻게 '한 사람'으로 묶고 어떤 숫자로 바꾸는지가 여기 전부다.
_ROLES5 = ("탑", "정글", "미드", "원딜", "서폿")

# ── ① 최근성 가중치 ────────────────────────────────────────────────────────────
#   [2026-11-27] 90일 단순 컷오프는 '3개월 전 20판 vs 어제 3판'을 구분하지 못했다(주간감사 지적: 옛날 잡픽이
#   후보로 올라와 밴 적중률을 떨어뜨림). 1판 = 1.0 을 기준으로 최근일수록 큰 값을 주고 합을 '최근성 가중 판수'로 쓴다.
_REC_W = ((14, 3.0), (30, 2.0), (90, 1.25))
_REC_OLD_W = 0.35


def _sheet_date(s):
    """시트 '날짜' 셀 → 에폭 초. '2026-11-01' · '2026-11-01 21:33' · '2026. 11. 1.' · '2026/11/01' 모두. 실패 시 None.
       🪶 [v83.75] 같은 날짜 문자열을 행마다 다시 파싱하지 않도록 메모(문자열→에폭은 고정값이라 안전).
       메모는 함수 자기 속성(_sheet_date._memo) — 이 함수만 떼어 쓰는 테스트·백테스트에서도 그대로 동작한다."""
    t = str(s or "").strip()
    if not t:
        return None
    memo = getattr(_sheet_date, "_memo", None)
    if memo is None:
        memo = _sheet_date._memo = {}
    try:
        return memo[t]
    except (KeyError, TypeError):
        t = t if isinstance(t, str) else str(t)
    v = None
    m = re.match(r"^(\d{4})[-./]\s*(\d{1,2})[-./]\s*(\d{1,2})", t)
    if m:
        y, mo, d = m.group(1), m.group(2), m.group(3)
    else:
        m = re.match(r"^(\d{1,2})[-./](\d{1,2})[-./](\d{4})", t)   # 11/01/2026
        if not m:
            y = mo = d = None
        else:
            y, mo, d = m.group(3), m.group(1), m.group(2)
    if y is not None:
        try:
            v = time.mktime((int(y), int(mo), int(d), 12, 0, 0, 0, 0, -1))
        except Exception:
            v = None
    try:
        if len(memo) >= 8192: memo.clear()
        memo[t] = v
    except (TypeError, KeyError):
        pass
    return v


def _recency_w(days_ago):
    """며칠 전 판인가 → 가중치(1판=1.0 기준). 최근일수록 크다."""
    try:
        d = float(days_ago)
    except Exception:
        return _REC_OLD_W
    if d < 0:
        d = 0.0
    for _lim, _w in _REC_W:
        if d <= _lim:
            return _w
    return _REC_OLD_W


def _recency_score(dates, now=None):
    """[(날짜문자열 or '', 판수)] → (가중합, 최근90일 판수, 최근14일 판수). 날짜를 못 읽는 행은 옛 판(0.35)."""
    now = time.time() if now is None else now
    wsum = 0.0
    n90 = 0
    n14 = 0
    for ds, n in (dates or ()):
        try:
            n = int(n)
        except Exception:
            continue
        e = _sheet_date(ds) if ds else None
        if e is None:
            wsum += _REC_OLD_W * n
            continue
        d = max(0.0, (now - e) / 86400.0)
        wsum += _recency_w(d) * n
        if d <= 90:
            n90 += n
        if d <= 14:
            n14 += n
    return wsum, n90, n14


def _recency_w_cell(ds, now=None):
    """'날짜' 셀 하나 → 1판 최근성 가중치(행마다 _recency_score 를 만드는 것과 같은 값).
       🪶 [v83.75] _clan_index 안에서 27,000행마다 불린다 — 리스트·튜플 생성 없이 바로 계산한다."""
    e = _sheet_date(ds) if ds else None
    if e is None:
        return _REC_OLD_W
    now = time.time() if now is None else now
    return _recency_w(max(0.0, (now - e) / 86400.0))


# ── ② 사람 단위(LINK_ACCOUNT) 통합 ───────────────────────────────────────────
#   CLAUDE.md 규약: LINK_ACCOUNT 는 **연결 요소 전체**가 한 사람(본계↔부계·닉변 사슬). 한 단계만 푸는
#   코드를 새로 만들지 않고 기존 `_dep_link_groups`(연결 요소)를 그대로 쓴다.
def _person_alias_map(nm_by_pu, grp_by_nm):
    """{puuid: 소환사명} + LINK 그룹({tnorm닉: {tnorm닉…}}) → ({puuid: 사람키}, {사람키: {puuid}}, {사람키: {tnorm닉}}).
       사람키 = 그 사람 PUUID 중 사전순 최소(없으면 'n:닉') — 같은 시트에서 늘 같은 값이 나온다.
       닉이 같고 PUUID 가 다른 행(계정 이전)은 **전체 닉(태그 포함)이 같을 때만** 잇는다 — 태그만 다른 동명이인을
       합치면 남의 챔프폭이 섞인다(합치면 밴 후보가 통째로 틀어진다)."""
    parent = {}

    def _find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def _union(a, b):
        if a and b:
            parent[_find(a)] = _find(b)

    tn2full = {}
    for pu, nm in (nm_by_pu or {}).items():
        pu = str(pu or "").strip().lower()
        if not pu:
            continue
        f = str(nm or "").strip().lower()
        if f:
            _union("u:" + pu, "n:" + f)
            tn2full.setdefault(tnorm(nm), []).append("n:" + f)
        else:
            parent.setdefault("u:" + pu, "u:" + pu)
    for _tn, members in (grp_by_nm or {}).items():
        for _tn2 in list(members or ()) + [_tn]:
            a_keys = tn2full.get(_tn2, [])
            if not a_keys:
                continue
            for _a in a_keys:
                for _b in tn2full.get(_tn, []) or a_keys:
                    _union(_a, _b)
    comp = {}
    for k in list(parent):
        comp.setdefault(_find(k), []).append(k)
    pu2, grp, names = {}, {}, {}
    for _root, keys in comp.items():
        pus = sorted(k[2:] for k in keys if k.startswith("u:"))
        _full = sorted({k[2:] for k in keys if k.startswith("n:") and len(k) > 2})
        nms = sorted({tnorm(x) for x in _full})   # 그룹 닉은 tnorm 표기 — _my_champ_pool 이 그 표기로 찾는다
        if not pus and not nms:
            continue
        gid = pus[0] if pus else "n:" + nms[0]
        for p in pus:
            pu2[p] = gid
        grp[gid] = set(pus)
        names[gid] = set(nms)
    return pu2, grp, names


def _idx_pu(idx, pu):
    """LCU 가 준 puuid(부계·옛 계정) → 인덱스의 사람키. 별칭맵이 없으면(옛 인덱스·시험) 받은 값 그대로."""
    k = str(pu or "").strip().lower()
    if not k:
        return ""
    return ((idx or {}).get("pu2grp") or {}).get(k, k)


def _idx_ent(idx, pu):
    """puuid → 그 사람(그룹) 인덱스 항목. 못 찾으면 {}."""
    by = (idx or {}).get("by_pu") or {}
    k = _idx_pu(idx, pu)
    e = by.get(k)
    if e:
        return e
    raw = str(pu or "").strip().lower()
    return by.get(raw) or {} if raw != k else {}


def _clan_members(idx, pu):
    """puuid → (사람키, 그 사람의 puuid 집합). 인덱스에 없으면 (puuid, {puuid})."""
    k = _idx_pu(idx, pu)
    if not k:
        return "", set()
    return k, set(((idx or {}).get("grp") or {}).get(k) or {k})


# ── ③ 미확정 포지션 확률 추론 ─────────────────────────────────────────────────
def _pos_prob(open_pos, dists, iters=8):
    """포지션 미확정 상대들의 pos 판수 분포 + 남은 빈자리 → {사람키: {자리: 확률}}.
       '한 자리는 한 사람' 제약을 행·열 정규화 반복(축소판 Sinkhorn)으로 반영한다.
       전적이 0인 자리도 완만한 사전확률로 남겨 둔다(배제가 아니라 감점)."""
    ops = [p for p in (open_pos or []) if p in _ROLES5]
    rows = [(k, d or {}) for k, d in (dists or [])]
    if not ops or not rows:
        return {}
    S = []
    for _k, d in rows:
        tot = sum(float(d.get(p, 0) or 0) for p in ops) or 1.0
        S.append([float(d.get(p, 0) or 0) / tot + 0.15 / len(ops) for p in ops])
    for _ in range(max(1, int(iters))):
        for i in range(len(S)):                       # 행: 이 사람은 자리 하나를 갖는다
            s = sum(S[i]) or 1.0
            S[i] = [v / s for v in S[i]]
        for j in range(len(ops)):                     # 열: 그 자리는 한 명만 차지한다
            c = sum(S[i][j] for i in range(len(S))) or 1.0
            if c <= 1.0:
                continue
            for i in range(len(S)):
                S[i][j] = S[i][j] / c
    out = {}
    _few = len(rows) <= len(ops)      # 사람 수 ≤ 자리 수 → 각 사람은 자리 하나를 갖는다(행 정규화)
    for i, (k, _d) in enumerate(rows):
        if _few:
            s = sum(S[i]) or 1.0
            pr = {ops[j]: S[i][j] / s for j in range(len(ops))}
        else:
            pr = {ops[j]: S[i][j] for j in range(len(ops))}   # 자리가 남지 않는 사람은 합이 1 미만
        out[k] = dict(sorted(((p, round(v, 3)) for p, v in pr.items() if v > 0.02), key=lambda x: -x[1]))
    return out


def _pos_label(probs, top=3):
    """{자리: 확률} → '미드 62%·탑 21%' (확률 높은 순)."""
    it = sorted((probs or {}).items(), key=lambda x: -x[1])[:top]
    return "·".join(f"{p} {round(v * 100)}%" for p, v in it if v > 0)


# ── 🚫 노밴 챔프 × 시너지 위협 (v83.94) ────────────────────────────────────────
#   [2026-12-01 사장님 제보] "노밴을 인식하고 게임시작해서 스해분PRO도 노밴을 인지하고 있는데도
#   밴추천에 노밴이 뜨는 문제" — 원인은 금지 문장이 **프롬프트에만** 있었던 것이다. 사전 스코어링 보드에는
#   노밴 챔프가 그대로 올라가 있었고, 보드는 "이 순서가 곧 답"이라고 지시하므로 모델은 보드를 따랐다.
#   → ① 후보 스코어링 단계에서 아예 빼고 ② 응답 후처리에서 한 번 더 자른다.
#   → 노밴 챔프는 밴으로 막을 수 없으니, 그 챔프와 '같이 나오면 이기는' 시너지 챔프를 대신 올린다.
_NOBAN_SYN_MIN_N = 6        # 내전 시너지 최소 표본(판) — 5판 미만 승률은 우연(기존 관례와 동일)
_NOBAN_SYN_MIN_WR = 0.55    # 이 이상 함께 이겼으면 '위협 시너지'
_NOBAN_SYN_CAP = 0.45       # 위협도 가산 상한 — 등장확률을 뒤집지 않을 만큼만
_NOBAN_SYN_LIMIT = 5        # 프롬프트에 싣는 줄 수
_NOBAN_SYN_PRO_N = 200      # 프로 통계는 판수를 안 준다 — 신뢰도 1.0 으로 두는 표본 자리값


def _noban_set(noban):
    """노밴 선언 챔피언 → 정규화 이름 집합(tnorm). '미스 포츈'/'미스포츈'·영문 표기차를 흡수한다."""
    return {tnorm(c) for c in (noban or ()) if str(c or "").strip()}


def _noban_ban_excluded(noban, ban_phase):
    """이번 밴 페이즈에서 후보·후처리에서 뺄 노밴 챔프 집합 — `_NOBAN_BAN_PHASES`(1페이즈)에만 걸린다.

    [v83.95 2026-12-02 사장님] "1페이즈까지만 밴해" — 2페이즈는 밴 가능이므로 빈 집합을 돌려준다.
    후보 스코어링(_ban_candidates noban=) · 응답 후처리(_cut_ban_lines noban=) · 프롬프트가 모두 이 값을 쓴다.
    """
    try:
        _ph = int(ban_phase or 0)
    except Exception:
        _ph = 0
    return _noban_set(noban) if _ph in _NOBAN_BAN_PHASES else set()


def _noban_syn_rank(noban, pairs, min_n=_NOBAN_SYN_MIN_N, min_wr=_NOBAN_SYN_MIN_WR,
                    limit=_NOBAN_SYN_LIMIT):
    """노밴 챔프와 '같은 편으로 나왔을 때 이긴' 상대 챔프를 위협도 가산치로 바꾼다.

    pairs: {(챔프A, 챔프B): (승률 0~1, 판수, 출처)} — 이름은 tnorm 정규화 값(띄어쓰기 무관).
           출처는 '내전'(클랜 실측) 또는 '프로'(lol-draft-game 조합 승률).
    반환: [{'champ','with','wr','n','src','bonus'}] — 강한 순. 노밴 챔프 자신·다른 노밴 챔프는 후보가 아니다.

    bonus 는 '노밴 챔프와 함께 나오면 위협적'이라는 신호를 위협도에 더하는 값이다. 표본이 적을수록 깎아
    '6판 100%'가 '40판 65%'를 이기지 않게 한다(내전 표본은 작아서 이 보정이 없으면 잡음이 이긴다).
    """
    nbn = _noban_set(noban)
    if not nbn or not pairs:
        return []
    best = {}
    for key, v in pairs.items():
        try:
            a, b = key
            wr = float(v[0])
            n = int(v[1] or 0)
            src = str(v[2]) if len(v) > 2 else "내전"
        except Exception:
            continue
        a, b = tnorm(a), tnorm(b)
        if n < min_n or wr < min_wr:
            continue
        for x, y in ((a, b), (b, a)):
            if x not in nbn or not y or y in nbn:
                continue
            trust = min(1.0, n / 20.0)
            bonus = min(_NOBAN_SYN_CAP, (wr - 0.5) * 2.0 * trust)
            if bonus <= 0:
                continue
            cur = best.get(y)
            if cur is None or bonus > cur["bonus"]:
                best[y] = {"champ": y, "with": x, "wr": round(wr, 3), "n": n, "src": src,
                           "bonus": round(bonus, 3)}
    return sorted(best.values(), key=lambda d: (-d["bonus"], -d["n"], d["champ"]))[:limit]


def _noban_syn_bonus_map(ranked):
    """_noban_syn_rank 결과 → {정규화 챔프: 항목} — _ban_candidates 에 바로 넣는 형태."""
    return {tnorm(d.get("champ")): d for d in (ranked or []) if d.get("champ")}


def _noban_syn_lines(ranked, disp=None):
    """프롬프트용 줄 — '1. 레나타글라스크 — 파이크와 함께 내전 12판 68% (위협 +0.34)'."""
    disp = disp or {}
    out = []
    for i, d in enumerate(ranked or (), 1):
        nm = disp.get(d["champ"]) or d["champ"]
        wth = disp.get(d["with"]) or d["with"]
        if d.get("src") == "프로":
            sample = "프로 조합"
        else:
            sample = f"내전 {d['n']}판"
        out.append(f"{i}. {nm} — {wth}{_josa(wth, '과', '와')} 함께 {sample} {d['wr'] * 100:.0f}% (위협 +{d['bonus']:.2f})")
    return out


def _josa(word, with_batchim, without_batchim):
    """받침 유무에 맞는 조사 — '리신'→'과', '아리'→'와'. 한글이 아니면 기본(받침 없음) 쪽."""
    w = str(word or "").strip()
    if not w:
        return without_batchim
    o = ord(w[-1]) - 0xAC00
    if 0 <= o < 11172:
        return with_batchim if (o % 28) else without_batchim
    return without_batchim


def _champ_disp_map():
    """정규화 이름 → 화면 표기(한글 정식명). 이미 받아 둔 Data Dragon 맵만 쓴다(네트워크 없음)."""
    out = {}
    try:
        for _d in (global_champ_map or {}).values():
            if not isinstance(_d, dict):
                continue
            _kor = str(_d.get("kor") or "").strip()
            if _kor and tnorm(_kor) not in out:
                out[tnorm(_kor)] = _kor
    except Exception:
        pass
    return out


def _noban_syn_meta(noban):
    """노밴 챔프와 함께 나오면 위협적인 시너지 챔프 — 클랜 내전 실측 우선, 프로 조합 통계 보조.

    반환 (ranked, disp). 데이터가 없거나 실패하면 ([], {}) — 밴픽왕은 기존대로 동작한다.
    """
    pairs = {}
    try:
        _M = _clanstat_meta() or {}
        for _k, _v in (_M.get("synergy") or {}).items():
            try:
                _a, _b = str(_k).split("|")
                _wr, _n = float(_v[0]), int(_v[1])
            except Exception:
                continue
            pairs[tuple(sorted((tnorm(_a), tnorm(_b))))] = (_wr, _n, "내전")
    except Exception:
        pass
    try:
        _PM = _ldg_meta() or {}
        _eng2kor = {}
        try:
            for _d in (global_champ_map or {}).values():
                if isinstance(_d, dict):
                    _e = str(_d.get("eng") or "").lower().strip()
                    _kor = str(_d.get("kor") or "").strip()
                    if _e and _kor and _e not in _eng2kor:
                        _eng2kor[_e] = _kor
        except Exception:
            pass
        for _k, _v in (_PM.get("synergy") or {}).items():
            try:
                _a, _b = str(_k).split("|")
                _wr = float(_v)
            except Exception:
                continue
            _ka, _kb = _eng2kor.get(_a) or _a, _eng2kor.get(_b) or _b
            # 내전 실측이 이미 있는 짝은 덮지 않는다(우리 클랜 데이터가 항상 우선).
            pairs.setdefault(tuple(sorted((tnorm(_ka), tnorm(_kb)))), (_wr, _NOBAN_SYN_PRO_N, "프로"))
    except Exception:
        pass
    return _noban_syn_rank(noban, pairs), _champ_disp_map()


# ── ④ 밴 후보 사전 스코어링 (등장확률 × 위협도) ───────────────────────────────
_BAN_LIMIT = 10


def _ban_candidates(pool_rows, ally_champs=(), dead=(), limit=_BAN_LIMIT,
                    quiz=None, bp=None, threat=None, weak=None,
                    noban=(), noban_syn=None):
    """밴 후보 사전 랭킹 — 파이썬에서 정량 계산해 모델에는 'Top N + 수치 근거'만 넘긴다.

    pool_rows: [{'pu','name','champ','p_show'(0~1),'g','w','pos'}] — 상대 전원의 후보 행(그룹·최근성·포지션 확률 반영).
    quiz: {챔프: 표수} · bp: {챔프: +%p(견제압력)} · threat: {챔프: 0~1}(프로 밴 위협도·내전 수축승률) · weak: {챔프: 0~1}
    noban: 노밴 선언 챔프(이름 아무 표기) — 밴할 수 없는 챔프라 후보에서 통째로 뺀다(1페이즈만 — 호출부가 _noban_ban_excluded 로 페이즈에 맞게 넘긴다).
    noban_syn: {정규화 챔프: {'bonus','wr','n','with','src'}} — 노밴 챔프와 함께 나오면 위협적인 시너지(위협도 가산).

    등장확률 = 1 - Π(1-p_show) — 여러 상대가 같은 챔프를 쓰면 '누군가는 꺼낸다'로 합산.
    위협도   = 1 + 수축승률편차 + 숙련(판수) + 견제압력 + 퀴즈 + 외부 위협(프로·내전) + 우리 팀 취약도 + 노밴 시너지.
    점수     = 등장확률 × 위협도. 아군 챔프·이미 밴·픽된 챔프(dead)·노밴 챔프는 처음부터 후보가 아니다.
    """
    def _n(c):
        return tnorm(c)

    q = {_n(c): v for c, v in (quiz or {}).items() if v}
    bpm = {_n(c): v for c, v in (bp or {}).items() if v}
    th = {_n(c): v for c, v in (threat or {}).items() if v is not None}
    wk = {_n(c): v for c, v in (weak or {}).items() if v}
    deadn = {_n(c) for c in (dead or ())} | {_n(c) for c, _p in (ally_champs or ())}
    nbn = _noban_set(noban)                     # 🚫 노밴 챔프 — 밴 추천 후보에서 원천 제외
    syn = {_n(c): d for c, d in (noban_syn or {}).items() if d}
    agg = {}
    for r in pool_rows or ():
        ch = str((r or {}).get("champ") or "").strip()
        if not ch or _n(ch) in deadn or _n(ch) in nbn:
            continue
        try:
            p = max(0.0, min(0.98, float((r or {}).get("p_show") or 0)))
        except Exception:
            p = 0.0
        if p <= 0:
            continue
        try:
            g = int((r or {}).get("g") or 0)
            w = int((r or {}).get("w") or 0)
        except Exception:
            g, w = 0, 0
        wr = (w + 2.5) / (g + 5.0)                       # 수축 승률 — '4판 100%' 같은 우연을 깎는다
        t = 1.0
        t += max(-0.25, min(0.45, (wr - 0.5) * 1.6))
        t += min(0.30, 0.30 * (g / 40.0))
        t += min(0.40, (bpm.get(_n(ch)) or 0) / 100.0 * 0.8)
        t += min(0.25, (q.get(_n(ch)) or 0) / 10.0 * 0.25)
        if _n(ch) in th:
            t += max(-0.15, min(0.30, (th[_n(ch)] - 0.5) * 0.6))
        t += min(0.25, (wk.get(_n(ch)) or 0) * 0.25)
        _sy = syn.get(_n(ch))                   # 🤝 노밴 챔프와 함께 나오면 위협적인 시너지
        if _sy:
            t += float(_sy.get("bonus") or 0)
        e = agg.get(ch)
        if e is None:
            agg[ch] = {"champ": ch, "p": [p], "threat": t, "g": g, "w": w, "syn": _sy,
                       "players": [(r or {}).get("name") or ""]}
        else:
            e["p"].append(p)
            e["players"].append((r or {}).get("name") or "")
            if t > e["threat"]:
                e["threat"] = t
                e["syn"] = _sy
            e["g"] += g
            e["w"] += w
    out = []
    for ch, e in agg.items():
        miss = 1.0
        for p in e["p"]:
            miss *= (1.0 - p)
        p_any = 1.0 - miss
        out.append({"champ": ch, "p_show": round(p_any, 3), "p_player": round(max(e["p"]), 3),
                    "threat": round(e["threat"], 2), "score": round(p_any * e["threat"], 3),
                    "g": e["g"], "w": e["w"], "wr": round(e["w"] / e["g"] * 100) if e["g"] else 0,
                    "syn": e.get("syn"), "players": [x for x in e["players"] if x]})
    out.sort(key=lambda x: (-x["score"], -x["p_show"], -x["g"], x["champ"]))
    return out[:limit]


def _ban_board_lines(cands, quiz=None, bp=None, limit=_BAN_LIMIT):
    """_ban_candidates 결과 → 모델에 넘길 줄. 순서·수치가 곧 '왜 이 밴인가'의 근거다."""
    lines = []
    for i, c in enumerate((cands or [])[:limit], 1):
        bits = [f"등장 {c['p_show'] * 100:.0f}% × 위협 {c['threat']:.2f} = {c['score']:.2f}"]
        if c.get("g"):
            bits.append(f"{c['g']}판 {c['wr']}%")
        _bpv = (bp or {}).get(c["champ"])
        if _bpv:
            bits.append(f"견제 +{int(_bpv)}%p")
        _qv = (quiz or {}).get(c["champ"])
        if _qv:
            bits.append(f"퀴즈 {_qv}표")
        _sy = c.get("syn")
        if _sy:   # 🤝 노밴 챔프와 함께 나오면 위협적 — 왜 이 후보가 올라왔는지 숫자로 남긴다
            bits.append(f"{_sy.get('with')} 시너지 {float(_sy.get('wr') or 0) * 100:.0f}%·위협+{float(_sy.get('bonus') or 0):.2f}")
        who = (c.get("players") or [""])[0]
        lines.append(f"{i}. {c['champ']}" + (f" ← {who}" if who else "") + " — " + " · ".join(bits))
    return lines

# ── ④ 조합 결핍 정량화 (챔프 역할·특성 태그) ───────────────────────────────────
#   [2026-11-27 지시 4️⃣] "AP 딜 부재·하드CC 부족·앞라인 부재"를 모델의 눈대중이 아니라 파이썬이 세어 준다.
#   표에 없는 챔프는 **중립**(빈 집합) 처리 — 모르는 챔프를 '없음'으로 단정해 결핍을 지어내지 않는다.
#   태그: ad/ap(주 피해) · tank(앞라인) · engage(이니시) · hardcc(하드CC) · poke(포킹/견제) ·
#         ranged(원거리) · scaling(후반) · enchanter(힐·보호) · assassin(암살) · split(스플릿)
_CHAMP_TAGS = {
    "가렌": "ad tank split", "갈리오": "ap tank engage hardcc", "갱플랭크": "ad poke scaling split",
    "그라가스": "ap tank engage hardcc", "그레이브즈": "ad ranged", "그웬": "ap split",
    "나르": "ad tank split", "나서스": "ad tank scaling split", "나피리": "ad assassin",
    "노틸러스": "tank engage hardcc", "녹턴": "ad assassin engage", "누누와윌럼프": "ap tank engage",
    "다리우스": "ad tank split", "다이애나": "ap assassin engage", "닐라": "ad",
    "드레이븐": "ad ranged", "라이즈": "ap scaling", "라칸": "ap engage hardcc",
    "람머스": "tank engage hardcc", "럭스": "ap poke ranged hardcc", "레나타글라스크": "ap enchanter",
    "레넥톤": "ad tank", "레오나": "tank engage hardcc", "렐": "tank engage hardcc",
    "렉사이": "ad tank", "렝가": "ad assassin", "루시안": "ad ranged",
    "룰루": "ap enchanter poke ranged", "르블랑": "ap assassin poke", "리산드라": "ap engage hardcc",
    "릴리아": "ap engage", "리븐": "ad split engage", "리신": "ad tank engage",
    "마스터이": "ad scaling split", "마오카이": "ap tank engage hardcc", "말자하": "ap hardcc poke",
    "말파이트": "ad tank engage hardcc", "모르가나": "ap hardcc poke enchanter",
    "문도박사": "ad tank", "미스포츈": "ad ranged", "밀리오": "ap enchanter",
    "바드": "ap enchanter engage", "바이": "ad tank engage", "바루스": "ad ap poke ranged",
    "베이가": "ap hardcc scaling", "베인": "ad scaling", "벨베스": "ad scaling",
    "벨코즈": "ap poke ranged", "볼리베어": "ap tank engage", "브라이어": "ad engage",
    "브랜드": "ap poke", "블라디미르": "ap scaling", "블리츠크랭크": "tank engage hardcc",
    "비에고": "ad scaling", "빅토르": "ap poke scaling", "뽀삐": "tank engage hardcc",
    "사미라": "ad scaling", "사일러스": "ap engage", "샤코": "ad assassin",
    "세나": "ad ranged scaling", "세라핀": "ap enchanter poke", "세트": "ad tank engage hardcc",
    "세주아니": "tank engage hardcc", "소나": "ap enchanter", "쉔": "tank ad split",
    "쉬바나": "ap tank scaling", "스카너": "tank engage hardcc", "스웨인": "ap tank hardcc",
    "스몰더": "ad scaling", "시비르": "ad ranged", "신드라": "ap hardcc poke",
    "신짜오": "ad engage tank", "신지드": "ap tank split", "쓰레쉬": "tank engage hardcc",
    "아리": "ap assassin poke", "아무무": "ap tank engage hardcc", "아이번": "ap enchanter",
    "아칼리": "ap assassin", "아트록스": "ad tank split", "아펠리오스": "ad ranged scaling",
    "아우솔": "ap poke scaling", "아지르": "ap scaling hardcc", "아크샨": "ad engage",
    "알리스타": "tank engage hardcc", "애니": "ap hardcc", "애니비아": "ap hardcc poke",
    "애쉬": "ad ranged poke hardcc", "야스오": "ad scaling", "에코": "ap assassin",
    "엘리스": "ap assassin engage", "오공": "ad tank engage", "오른": "tank engage hardcc",
    "오리아나": "ap hardcc poke", "올라프": "ad tank", "요네": "ad assassin scaling",
    "요릭": "ad split", "우디르": "ap tank engage", "우르곳": "ad tank",
    "워윅": "ad tank engage", "유나라": "ad ranged", "유미": "ap enchanter",
    "이렐리아": "ad split", "이블린": "ap assassin", "이즈리얼": "ad poke ranged scaling",
    "일라오이": "ad tank split", "자르반4세": "ad tank engage hardcc", "자야": "ad ranged",
    "자이라": "ap poke", "잔나": "ap enchanter", "잭스": "ad split tank",
    "제드": "ad assassin", "제라스": "ap poke ranged", "제리": "ad scaling ranged",
    "제이스": "ad poke ranged", "직스": "ap poke ranged", "진": "ad ranged poke",
    "질리언": "ap enchanter hardcc", "초가스": "ap tank hardcc", "카르마": "ap enchanter poke",
    "카밀": "ad split engage", "카사딘": "ap scaling assassin", "카서스": "ap scaling poke",
    "카이사": "ad scaling ranged", "카직스": "ad assassin", "카타리나": "ap assassin",
    "칼리스타": "ad ranged engage", "케넨": "ap engage hardcc ranged", "케이틀린": "ad ranged poke",
    "케일": "ad ap scaling", "케인": "ad assassin", "코그모": "ap poke ranged scaling",
    "코르키": "ad ap poke ranged", "퀸": "ad ranged split", "크산테": "tank ad engage hardcc",
    "클레드": "ad tank engage", "킨드레드": "ad scaling", "탈론": "ad assassin",
    "탈리야": "ap poke engage", "탐켄치": "tank engage hardcc", "트런들": "ad tank split",
    "트리스타나": "ad scaling ranged", "트위스티드페이트": "ap hardcc poke",
    "트위치": "ad ranged scaling", "티모": "ap poke ranged", "파이크": "ad assassin engage hardcc",
    "판테온": "ad engage hardcc", "피오라": "ad split", "피들스틱": "ap engage hardcc",
    "피즈": "ap assassin", "하이머딩거": "ap poke", "헤카림": "ad tank engage",
    "흐웨이": "ap poke scaling", "벡스": "ap hardcc poke", "니코": "ap engage hardcc",
    "카시오페아": "ap scaling",
}
_TAG_ORDER = ("ad", "ap", "tank", "engage", "hardcc", "poke", "ranged", "scaling", "enchanter", "assassin", "split")
_TAG_KO = {"ad": "AD딜", "ap": "AP딜", "tank": "앞라인", "engage": "이니시", "hardcc": "하드CC",
           "poke": "포킹", "ranged": "원거리", "scaling": "스케일링", "enchanter": "보호/힐",
           "assassin": "암살", "split": "스플릿"}


def _champ_tags(name):
    """챔프 한글명 → 특성 태그 집합. 표에 없으면 빈 집합(중립) — 모르는 챔프를 '없음'으로 단정하지 않는다."""
    k = re.sub(r"\s+", "", str(name or ""))
    if not k:
        return set()
    t = _CHAMP_TAGS.get(k)
    return set(t.split()) if t else set()


def _comp_report(ally_champs, enemy_champs):
    """양 팀 확정 픽의 태그 집계 → 우리 결핍·상대 위협. (미등록 챔프는 집계에서 빼고 따로 알린다)"""
    def _agg(champs):
        n = {k: 0 for k in _TAG_ORDER}
        unknown = []
        for c in champs or ():
            if not str(c or "").strip(): continue
            t = _champ_tags(c)
            if not t:
                unknown.append(str(c)); continue
            for k in t:
                if k in n: n[k] += 1
        return n, unknown

    a, au = _agg(ally_champs)
    e, eu = _agg(enemy_champs)
    na = len([c for c in (ally_champs or ()) if str(c or "").strip()])
    gaps = []
    if na >= 2:
        if a["ap"] == 0: gaps.append("AP 딜 없음")
        if a["ad"] == 0: gaps.append("AD 딜 없음")
        if a["tank"] == 0: gaps.append("앞라인(탱커) 없음")
        if a["hardcc"] == 0: gaps.append("하드CC 없음")
        if a["engage"] == 0 and a["poke"] == 0: gaps.append("이니시·포킹 둘 다 없음")
    threats = []
    if e["poke"] >= 2: threats.append("포킹 2+ — 우리 이니시가 부족하면 사이드 압박에 말린다")
    if e["engage"] >= 2: threats.append("이니시 2+ — 앞라인·CC로 받아쳐야 한다")
    if e["assassin"] >= 2: threats.append("암살자 2+ — 내 라인이 물리면 캐리가 죽는다")
    if e["tank"] >= 2: threats.append("앞라인 2+ — 뚫는 데 시간이 걸린다(포킹·스플릿이 답)")
    if e["scaling"] >= 2: threats.append("스케일링 2+ — 30분 뒤를 주지 마라(초반 압박)")
    return {"ally": a, "enemy": e, "gaps": gaps, "threats": threats,
            "unknown": sorted(set(au) | set(eu)), "n_ally": na}


def _comp_lines(ally_champs, enemy_champs):
    """프롬프트에 넣을 조합 결핍 블록(2~5줄). 챔프 이름 나열이 아니라 '무엇이 없는가'만 말한다."""
    r = _comp_report(ally_champs, enemy_champs)

    def _fmt(n):
        return " · ".join(f"{_TAG_KO[k]} {n[k]}" for k in _TAG_ORDER if n.get(k))

    out = []
    if r["n_ally"]:
        out.append("우리 확정 조합: " + (_fmt(r["ally"]) or "(특성 미상)"))
    if r["gaps"]:
        out.append("★결핍: " + " / ".join(r["gaps"]) + " — 내가 메울 수 있으면 그쪽을 우선하라")
    if any(r["enemy"].values()):
        out.append("상대 확정 조합: " + _fmt(r["enemy"]))
    if r["threats"]:
        out.append("상대 위협: " + " · ".join(r["threats"]))
    if r["unknown"]:
        out.append("(특성 미등록 — 중립 처리: " + ", ".join(r["unknown"][:8]) + ")")
    return out

# ===== 🧠 [v82.29 사장님 지시] 내전 특화 컨텍스트 — "일반 LoL 지식"이 모르는 클랜 고유 데이터 =====
#   설계 근거(2026-07-21 실측): 협곡 485게임 기준 (플레이어,챔프) 5판↑ 230쌍 = 챔프폭 신호는 쓸 만함.
#   반면 (챔프A vs 챔프B) 라인 매치업은 3판↑이 199종뿐 = 학습 불가 → 상성 판단은 LLM 지식에 맡기고
#   우리는 '누가 뭘 잘하나 / 누가 누구를 이겨왔나'만 사실로 제공하는 역할 분담.
#   ⚠️ 시트는 1회만 스캔해 인덱스로 캐시(10분) — 10명 각각 스캔하면 밴픽 30초 안에 못 끝냄.
_CLAN_IDX = {"ts": 0.0, "by_pu": {}, "h2h": {}, "syn": {}, "nm2pu": {},
              "pu2grp": {}, "grp": {}, "grp_names": {}}   # 🧬 사람 단위(LINK) 별칭맵 — _person_alias_map

def _clan_index(force=False):
    """내전 전적 1회 스캔 → {puuid: 챔프폭·주포지션}, 맞대결(h2h), 동료(syn) 인덱스. gviz 캐시라 할당량 0."""
    now = time.time()
    if not force and _CLAN_IDX["ts"] and (now - _CLAN_IDX["ts"]) < 600: return _CLAN_IDX
    by_pu, h2h, syn = {}, {}, {}
    pu2grp, grp, grp_names, _grp_by_nm = {}, {}, {}, {}   # 🧬 사람 단위(LINK) 별칭맵
    mu1, mu2, mu3 = {}, {}, {}   # ⚔️ [v82.35] 라인 매치업: (내챔,상대챔) / (선수,내챔,상대챔) / (선수,상대챔)
    _lo_recs = []                # 📊 [v82.40] 저티어 오프롤 성과픽용 원자료 (pu, 포지션, 챔프, 승) — 협곡만·시간순
    _bp_ban, _bp_side = {}, {}   # [v82.32] 견제압력용: {gid:{진영:set(밴)}}, {gid:{puuid:진영}} — 협곡만
    try:
        if not global_spreadsheet: return _CLAN_IDX
        # [2026-07-30 사장님 지시] AI 코치는 협곡만 — 칼바람은 챔프 선택 성격이 달라 장인 판단을 왜곡한다.
        for _tab in ("CLASSIC_NORMAL",):
            try: tab = global_spreadsheet.worksheet(_tab)
            except Exception: continue
            rows = get_sheet_data_cached(tab)
            if not rows or len(rows) < 2: continue
            h = rows[0]
            ci = lambda n: h.index(n) if n in h else -1
            c_g, c_pu, c_ch, c_rs = ci("게임ID"), ci("PUUID"), ci("챔피언"), ci("결과")
            c_nm, c_ps, c_tm = ci("소환사명"), ci("포지션"), ci("진영")
            c_bn = ci("밴")
            c_mv, c_kd, c_gp = ci("매치평가"), ci("KDA"), ci("지표")   # 🕸 [v82.86] 육각형 축 원자료
            c_dt = ci("날짜")   # 🧬 [2026-11-27] 포지션 추론을 **최근성 가중**으로 (예전 자리 기록이 지금 자리를 이기지 않게)
            c_sc = ci("점수")   # 🎯 [2026-08-18] 포지션 추천용 — 포지션별 AI 평균 재료
            c_pt = ci("패치버전")
            # 🕸 [검증 지적] 웹 육각형 비교군은 '최신 패치' 화면 기준 — rad 집계도 최신 패치 행만
            #   🪶 [v83.75] 패치 수집을 아래 'puuid·닉 수집' 1회전에 합쳤다(전에는 27,000행을 한 번 더 돌았다).
            _pset = set()
            def _pnum(pp):
                try:
                    aa = pp.split(".")
                    return int(aa[0]) * 1000 + int(aa[1])
                except Exception: return -1
            if min(c_g, c_pu, c_ch, c_rs) < 0: continue
            # 🧬 [2026-11-27] 사람 단위 통합 1단계 — (puuid, 닉)만 먼저 훑어 LINK_ACCOUNT **연결 요소**로 사람키를 만든다.
            #   본계↔부계·닉변 사슬 전체가 한 사람이어야 챔프폭·견제압력·맞대결이 '사람' 기준이 된다.
            _nm_by_pu = {}
            for _r1 in rows[1:]:
                if 0 <= c_pt < len(_r1):
                    _pv0 = str(_r1[c_pt] or "").strip().lstrip("vV")
                    if _pv0: _pset.add(_pv0)
                if len(_r1) <= max(c_pu, c_nm): continue
                _pu1 = str(_r1[c_pu]).strip().lower()
                _nm1 = str(_r1[c_nm]).strip() if c_nm >= 0 else ""
                if _pu1 and _nm1: _nm_by_pu[_pu1] = _nm1   # 같은 puuid 행의 최신 닉
            _latest_patch = max(_pset, key=_pnum) if _pset else ""
            try:
                _link_rows = []
                try:
                    _ltab = global_spreadsheet.worksheet("LINK_ACCOUNT")
                    _lrows = get_sheet_data_cached(_ltab) or []
                    _link_rows = _lrows[1:]
                except Exception: pass
                _grp_by_nm = _dep_link_groups(global_alt_map, _link_rows)
            except Exception:
                _grp_by_nm = {}
            pu2grp, grp, grp_names = _person_alias_map(_nm_by_pu, _grp_by_nm)
            per_game = {}
            _NOW_TS = time.time()   # 🪶 행마다 time.time() 을 부르지 않는다(최근성 가중 기준 시각)
            for r in rows[1:]:
                if len(r) <= max(c_g, c_pu, c_ch, c_rs): continue
                res = str(r[c_rs]).strip()
                if res not in ("승리", "패배"): continue
                pu = str(r[c_pu]).strip().lower()
                if not pu: continue
                _pk = pu2grp.get(pu, pu)   # 🧬 부계·옛 계정 → 같은 사람 키 (LINK 연결 요소)
                gid = str(r[c_g]).strip()
                if gid in per_game and _pk in per_game[gid]: continue   # 중복행 방어(같은 사람이 한 판에 두 행이면 1회만)
                ch = str(r[c_ch]).strip()
                nm = str(r[c_nm]).strip() if 0 <= c_nm < len(r) else ""
                ps = str(r[c_ps]).strip() if 0 <= c_ps < len(r) else ""
                tm = str(r[c_tm]).strip() if 0 <= c_tm < len(r) else ""
                e = by_pu.setdefault(_pk, {"name": nm, "champs": {}, "pos": {}, "g": 0, "w": 0})
                # 🎭 [2026-08-10] 익명화 백필 행(소환사명=챔피언명·태그 없음)은 대표닉 갱신에서 제외
                if nm and "#" in nm and nm.replace(" ", "") != ch.replace(" ", ""): e["name"] = nm
                if nm:
                    _nmg0 = e.setdefault("nmg", {})
                    _nmg0[nm] = _nmg0.get(nm, 0) + 1   # 🧬 그룹 대표닉 = 가장 많이 뛴 닉
                e["g"] += 1; e["w"] += (res == "승리")
                # 🕸 [v82.86] 웹 육각형과 동일한 6축 원자료(포지션별) — 캐리·성장·시야·생존·교전·챔프폭
                _pv = str(r[c_pt] or "").strip().lstrip("vV") if 0 <= c_pt < len(r) else ""
                if ps and ps != "선택안함" and _latest_patch and _pv == _latest_patch:
                    rd = e.setdefault("rad", {}).setdefault(ps, {"g": 0, "mvp": 0, "csS": 0.0, "csN": 0,
                                                                 "vsS": 0.0, "vsN": 0, "dS": 0, "kaS": 0, "kn": 0, "ch": set()})
                    rd["g"] += 1
                    if 0 <= c_mv < len(r) and str(r[c_mv]).strip() == "MVP": rd["mvp"] += 1
                    if ch: rd["ch"].add(re.sub(r"\s+", "", ch))   # 표기 변형('자르반 4세'/'자르반4세') 1챔프로
                    if 0 <= c_kd < len(r):
                        try:
                            _k, _d, _a = [int(x) for x in str(r[c_kd]).split("/")]
                            rd["dS"] += _d; rd["kaS"] += _k + _a; rd["kn"] += 1
                        except Exception: pass
                    if 0 <= c_gp < len(r):
                        _o = {}
                        for _t in str(r[c_gp] or "").split("|"):
                            _m = re.match(r"^([a-z]+)(-?\d+(?:\.\d+)?)$", _t.strip())
                            if _m: _o[_m.group(1)] = float(_m.group(2))
                        _fix_pack_minutes(_o)   # 🩹 m 이 분당 CS 로 들어간 행 되돌림(2026-10-10) — 0 이면 아래 if 가 건너뛴다
                        if _o.get("m"):
                            if _o.get("cs") is not None: rd["csS"] += _o["cs"] / _o["m"]; rd["csN"] += 1
                            if _o.get("vs") is not None: rd["vsS"] += _o["vs"]; rd["vsN"] += 1
                if ch:
                    cw = e["champs"].setdefault(ch, [0, 0]); cw[0] += 1; cw[1] += (res == "승리")
                    if ps and ps != "선택안함":   # [v82.40] 챔프별 '어느 라인에서 쌓은 기록인지' — 교차라인 숙련 과신 방지
                        _cp = e.setdefault("chpos", {}).setdefault(ch, {}); _cp[ps] = _cp.get(ps, 0) + 1
                if ps and ps != "선택안함":
                    e["pos"][ps] = e["pos"].get(ps, 0) + 1
                    # 🧬 [2026-11-27] 최근성 가중 포지션 판수 — 1년 전 다른 라인 기록이 지금 라인을 이기면 안 된다
                    try:
                        _wt1 = _recency_w_cell(str(r[c_dt]).strip() if 0 <= c_dt < len(r) else "", _NOW_TS)
                    except Exception:
                        _wt1 = 1.0
                    _pr1 = e.setdefault("posr", {}); _pr1[ps] = _pr1.get(ps, 0.0) + _wt1
                    _pw2 = e.setdefault("posw", {}); _pw2[ps] = _pw2.get(ps, 0) + (res == "승리")   # 🎯 포지션 추천용
                    if 0 <= c_sc < len(r):
                        try:
                            _ai2 = float(str(r[c_sc]).replace(",", ""))
                            _pa2 = e.setdefault("pos_ai", {}).setdefault(ps, [0.0, 0]); _pa2[0] += _ai2; _pa2[1] += 1
                        except Exception: pass
                per_game.setdefault(gid, {})[_pk] = (tm, res, ch, ps)   # [v82.35] 매치업용 챔프·포지션 동반
                if _tab == "CLASSIC_NORMAL":
                    _lo_recs.append((_pk, ps, ch, res == "승리"))   # 📊 저티어 오프롤 통계용
                if _tab == "CLASSIC_NORMAL":   # [v82.32] 견제압력 원자료(협곡만 — 칼바람은 밴 없음)
                    _bp_side.setdefault(gid, {})[_pk] = tm
                    _b = str(r[c_bn]).strip() if 0 <= c_bn < len(r) else ""
                    if _b and _b not in ("밴 없음", "밴 안함", "기록 대기", "결과 대기", "평가 대기", "알수없음"):
                        _bp_ban.setdefault(gid, {}).setdefault(tm, set()).add(_b)
            # 🧬 [2026-11-27] 그룹 대표닉 — 그룹에서 가장 많이 뛴 닉, 내부티어가 있는 닉을 우선(솔랭 사슬과 같은 규약).
            for _pk1, _e1 in by_pu.items():
                _nmg = _e1.pop("nmg", None) or {}
                if not _nmg: continue
                _cand1 = sorted(_nmg.items(), key=lambda x: (-x[1], x[0]))
                _best = None
                for _nm1, _n1 in _cand1:
                    try: _tv1 = tier_of(_nm1)
                    except Exception: _tv1 = None
                    if _tv1 not in (None, ""): _best = _nm1; break
                _e1["name"] = _best or _cand1[0][0]
            for gid, mem in per_game.items():
                items = list(mem.items())
                # ⚖️ [v82.35] 그 판의 '팀 평균 내부티어차' — 매치업 승률의 최대 교란요인(실측 1티어당 ±15%p).
                #    0티어가 최상위이므로, (내 팀 평균 − 상대 평균)이 양수면 우리 팀이 더 약했다는 뜻.
                _tsum, _tcnt = {}, {}
                for _p, (_t, _r, _c, _s) in mem.items():
                    _tv = tier_of((by_pu.get(_p) or {}).get("name") or "")
                    try: _tv = int(str(_tv)[0]) if _tv not in (None, "") else None
                    except Exception: _tv = None
                    if _tv is not None and _t:
                        _tsum[_t] = _tsum.get(_t, 0) + _tv; _tcnt[_t] = _tcnt.get(_t, 0) + 1
                _tavg = {k: _tsum[k] / _tcnt[k] for k in _tsum if _tcnt.get(k, 0) >= 4}
                for i in range(len(items)):
                    for j in range(i + 1, len(items)):
                        a, (ta, ra, ca, pa) = items[i]; b, (tb, rb, cb, pb) = items[j]
                        if not ta or not tb: continue
                        k = (a, b) if a < b else (b, a)
                        first_res = ra if k[0] == a else rb
                        d = (syn if ta == tb else h2h).setdefault(k, [0, 0])
                        d[0] += 1; d[1] += (first_res == "승리")
                        # ⚔️ [v82.35] 라인 매치업 — 같은 포지션·다른 진영일 때만 '맞라인'으로 인정
                        if ta != tb and ca and cb and pa and pa == pb and pa != "선택안함":
                            for _me, _op, _mt, _ot in (((a, ca, ra), (b, cb), ta, tb),
                                                       ((b, cb, rb), (a, ca), tb, ta)):
                                _pu2, _mc, _rs2 = _me; _oc = _op[1]
                                _w2 = 1 if _rs2 == "승리" else 0
                                # 팀 전력차(양수 = 우리 팀이 더 약했음). 티어 정보 부족하면 0으로 둔다.
                                _td = 0.0
                                if _mt in _tavg and _ot in _tavg: _td = _tavg[_mt] - _tavg[_ot]
                                for _d, _k in ((mu1, (_mc, _oc)), (mu2, (_pu2, _mc, _oc)), (mu3, (_pu2, _oc))):
                                    _e2 = _d.setdefault(_k, [0, 0, 0.0])
                                    _e2[0] += 1; _e2[1] += _w2; _e2[2] += _td
    except Exception: pass
    # 이름(태그·공백 무시) → puuid 폴백맵: 토너먼트 드래프트 등에서 상대 puuid가 빈 경우 대비
    nm2pu = {}
    try:
        for _gid0, _names0 in (grp_names or {}).items():   # 🧬 부계·옛 닉으로 불러도 같은 사람으로 찾는다
            for _tn0 in _names0: nm2pu[_tn0] = _gid0
        for _pu, _e in by_pu.items():
            _k = tnorm(_e.get("name") or "")
            if _k and (_k not in nm2pu or _e["g"] > by_pu[nm2pu[_k]]["g"]): nm2pu.setdefault(_k, _pu)
    except Exception: pass
    # 🎯 [v82.32] 견제 압력 — 웹(computeBanPressure)과 동일 산식. {puuid: [{champ,targeted,z}...]}
    #   🪶 [v83.75] 산식은 그대로, 루프만 뒤집었다. 예전에는 선수 155명 × 주챔프 6개 × 판 2,700 을 돌며
    #   매번 `any(_c in s for s in 밴들.values())` 로 진영 밴 목록을 다시 풀었다 → _clan_index 시간의 절반 이상.
    #   같은 숫자를 '게임·챔프 중심'으로 한 번 집계(상대별 밴 횟수·밴된 게임 집합)해 두고 꺼내 쓴다.
    bp = {}
    try:
        _gs = [g for g in _bp_ban if len(_bp_side.get(g, {})) >= 8]
        if _gs:
            _games_of, _banned_games, _tgt = {}, {}, {}
            for _g in _gs:
                _side = _bp_side.get(_g) or {}
                for _p in _side:
                    _games_of.setdefault(_p, []).append(_g)
                _bans_d = _bp_ban.get(_g) or {}
                _flat = set()
                for _sd, _bs in _bans_d.items():
                    if not _bs: continue
                    _flat |= _bs
                    for _p, _ps2 in _side.items():
                        if _ps2 == _sd: continue          # 같은 진영은 상대가 아니다
                        for _c in _bs:
                            _k2 = (_p, _c); _tgt[_k2] = _tgt.get(_k2, 0) + 1
                for _c in _flat:
                    _banned_games.setdefault(_c, set()).add(_g)
            for _pu, _e in by_pu.items():
                _mains = sorted(((_c, g) for _c, (g, w) in _e["champs"].items() if g >= 4), key=lambda x: -x[1])[:6]
                if not _mains: continue
                _pres = _games_of.get(_pu) or []
                _n_pres = len(_pres)
                _n_abs = len(_gs) - _n_pres
                if _n_pres < 8 or _n_abs < 20: continue
                _pres_set = set(_pres)
                _out = []
                for _c, _n in _mains:
                    _ino = _tgt.get((_pu, _c), 0)          # 상대가 그 챔프를 밴한 판(내가 있던 판 중)
                    _outo = 0.5 * len(_banned_games.get(_c, set()) - _pres_set)   # 내가 없던 판에서 밴된 수
                    _a, _b = _ino / _n_pres, _outo / _n_abs
                    _se = math.sqrt(max(_a * (1 - _a), 1e-6) / _n_pres + max(_b * (1 - _b), 1e-6) / _n_abs)
                    _z = (_a - _b) / _se if _se > 0 else 0.0
                    if _z > 1.5 and _a > _b:
                        _out.append({"champ": _c, "targeted": int(round((_a - _b) * 100)), "z": round(_z, 1)})
                if _out:
                    _out.sort(key=lambda x: -x["targeted"])
                    bp[_pu] = _out
    except Exception as _e:
        print(f"[banpressure] 코치용 계산 실패(무시): {_e}", flush=True)
    # 🎯 [v82.40] 선픽 안전도 — (선수,챔프)가 '여러 상대를 만나고도 카운터당한 매치업이 없는가'.
    #   safe[(pu,champ)] = [총판, 총승, 상대종류수, 카운터매치업수(3판↑ 승률40%↓)]. mu2에서 요약.
    safe = {}
    try:
        for (_pu2, _mc2, _oc2), _v2 in mu2.items():
            _n2, _w2 = _v2[0], _v2[1]
            _s = safe.setdefault((_pu2, _mc2), [0, 0, 0, 0])
            _s[0] += _n2; _s[1] += _w2; _s[2] += 1
            if _n2 >= 3 and _w2 / _n2 < 0.4: _s[3] += 1
    except Exception: pass
    # 📊 [v82.40] 저티어(2·3) 오프롤 성과픽 — 실측+반분 재현성 통과분만(우연 필터). 하드코딩 금지 원칙에 따라 매번 계산.
    loff_good_txt, loff_bad_txt = "", ""
    try:
        _mp2 = {p2: max(e2["pos"].items(), key=lambda x: x[1])[0]
                for p2, e2 in by_pu.items() if e2.get("pos") and sum(e2["pos"].values()) >= 8}
        _stat = {}
        _half = len(_lo_recs) // 2
        for _i4, (_pu4, _ps4, _ch4, _w4) in enumerate(_lo_recs):
            if not _ch4 or _pu4 not in _mp2 or _mp2[_pu4] == _ps4: continue
            _tv4 = str(tier_of((by_pu.get(_pu4) or {}).get("name") or "") or "")
            if not _tv4 or _tv4[0] not in ("2", "3"): continue
            _e4 = _stat.setdefault(_ch4, [0, 0, 0, 0, 0, 0])   # n,w, 전반n,전반w, 후반n,후반w
            _e4[0] += 1; _e4[1] += _w4
            if _i4 < _half: _e4[2] += 1; _e4[3] += _w4
            else: _e4[4] += 1; _e4[5] += _w4
        _good, _bad = [], []
        for _ch4, (_n4, _w4b, _n1, _w1, _n2, _w2b) in _stat.items():
            _wr4 = _w4b / _n4 * 100
            if (_n4 >= 8 and _wr4 >= 60 and _n1 >= 3 and _n2 >= 3
                    and _w1 / _n1 >= 0.5 and _w2b / _n2 >= 0.5):   # 반분 양쪽 다 50%↑ = 우연 필터
                _good.append((round(_wr4), _ch4, _n4))
            elif _n4 >= 10 and _wr4 <= 35:
                _bad.append((round(_wr4), _ch4, _n4))
        _good.sort(reverse=True); _bad.sort()
        loff_good_txt = " · ".join(f"{c} {n}판{w}%" for w, c, n in _good[:6])
        loff_bad_txt = " · ".join(f"{c} {n}판{w}%" for w, c, n in _bad[:5])
    except Exception: pass
    # 🛟 [2026-07-31] 실패 결과를 캐시에 굳히지 않는다.
    #   시트 읽기가 한 번 막히면(429 등) by_pu 가 빈 채로 ts 가 찍혀, 10분 동안 "클랜 데이터 없음"이
    #   그 판과 다음 판까지 이어졌다. 빈 결과는 캐시하지 말고 다음 호출에서 곧바로 다시 시도한다.
    #   (직전에 성공한 인덱스가 있으면 그걸 그대로 유지 — 빈 값으로 덮어쓰지 않는다.)
    if not by_pu:
        if _CLAN_IDX.get("by_pu"):
            print("[draft] 클랜 인덱스 갱신 실패 — 직전 인덱스 유지(재시도 예정)", flush=True)
        else:
            print("[draft] 클랜 인덱스가 비었습니다 — 다음 호출에서 재시도", flush=True)
        return _CLAN_IDX
    _CLAN_IDX.update({"ts": now, "by_pu": by_pu, "h2h": h2h, "syn": syn, "nm2pu": nm2pu, "bp": bp,
                      "mu1": mu1, "mu2": mu2, "mu3": mu3, "safe": safe,
                      "pu2grp": pu2grp, "grp": grp, "grp_names": grp_names,   # 🧬 사람 단위 별칭맵
                      "loff_good_txt": loff_good_txt, "loff_bad_txt": loff_bad_txt})
    return _CLAN_IDX

def _clan_pu(pu, nm, idx):
    """puuid 우선, 없으면 소환사명으로 해석 → 인덱스 키(puuid). 못 찾으면 ''."""
    k = str(pu or "").strip().lower()
    if k and k in (idx.get("by_pu") or {}): return k
    k2 = tnorm(nm or "")
    return (idx.get("nm2pu") or {}).get(k2, "") if k2 else ""

def _clan_line(pu, idx, limit=4, min_g=3, ep="", champs=True):
    """puuid → '- 이름(주포지션) [내전 N판]: 챔프 N판 X% · …' 한 줄. 표본 없으면 빈 문자열.

    ep(이번 판 포지션)을 주면 — 2026-11-01 사장님 제보(스해분PRO가 정글 Donk 를 「미드 로크 21판」이라 말함):
    상대 줄에 주포지션 「(미드)」 와 전 포지션 합친 챔프폭을 그대로 실었더니, 이번 판 미드인 허거덩의 로크 21판이
    주포지션이 미드인 Donk 의 것으로 읽혔다(허거덩의 주포지션은 원딜이라 줄이 갈라졌다).
    ep 가 있으면 주포지션 표기를 빼고 「[이번 판 포지션:ep]」 만 쓰며, 챔프폭은 **그 포지션에서 쓴 판수만** 싣는다.

    champs=False — 밴 모드용. 상대 챔프폭은 `_enemy_ban_pool` 이 점유율·포지션까지 붙여 따로 싣으므로
    같은 목록을 두 번 넣으면 모델이 '중복 주입'으로 읽는다(2026-11-27 지시 1️⃣). 여기선 '누가 어느 자리인가'만 남긴다.
    """
    _k = str(pu or "").strip().lower()
    _k = ((idx.get("pu2grp") or {}).get(_k, _k))   # 🧬 부계·옛 계정 → 사람키(별칭맵 없으면 그대로)
    e = (idx.get("by_pu") or {}).get(_k) or {}
    if not e: return ""
    nm = str(e.get("name") or "클랜원").split("#")[0].strip() or "클랜원"
    _tv = tier_of(e.get("name") or "")
    _wr = round(e["w"] / e["g"] * 100) if e.get("g") else 0
    _posd = e.get("posr") or e.get("pos") or {}   # 🧬 최근성 가중 포지션(없으면 원판수)
    _mp = max(_posd.items(), key=lambda x: x[1])[0] if _posd else ""
    if not champs:
        _bits = [f"- {nm}" + (f"[{_tv}티어]" if _tv not in (None, "") else "")]
        _bits.append(f"[내전 {e.get('g', 0)}판 {_wr}%]")
        if ep and ep != "선택안함":
            _bits.append(f"[이번 판 포지션:{ep}]")
        elif _mp:
            _bits.append(f"(주:{_mp})")
        if e.get("pos"):
            _ord = e.get("posr") or e["pos"]   # 🧬 순서는 최근성 가중, 숫자는 원판수(읽기용)
            _bits.append("포지션 " + " ".join(f"{p}{e['pos'][p]}" for p in
                                              sorted(e["pos"], key=lambda x: -(_ord.get(x, 0)))[:3]))
        return " ".join(_bits)
    if ep and ep != "선택안함":
        _cp = e.get("chpos") or {}
        rows = sorted(([c, d.get(ep, 0)] for c, d in _cp.items() if d.get(ep, 0) >= 2), key=lambda x: -x[1])[:limit]
        head = f"- {nm}[이번 판 포지션:{ep}]{f'[{_tv}티어]' if _tv not in (None, '') else ''}"
        if not rows:
            return head + f": ※ {ep} 전적 없음(2판 미만) — 이 사람의 주력 챔프는 이번 판 {ep}에서 쓴 적이 없어 저격 근거로 쓰지 마라"
        return head + f" [{ep} 내전]: " + " · ".join(f"{c} {n}판" for c, n in rows) + f" (전부 {nm} 본인이 {ep}에서 쓴 판수)"
    ch = sorted(([c, g, w] for c, (g, w) in e["champs"].items() if g >= min_g), key=lambda x: -x[1])[:limit]
    if not ch: return ""
    return (f"- {nm}{f'({_mp})' if _mp else ''}{f'[{_tv}티어]' if _tv not in (None, '') else ''} [내전 {e['g']}판 {_wr}%]: "
            + " · ".join(f"{c} {g}판 {round(w/g*100) if g else 0}%" for c, g, w in ch))

def _safe_pick_txt(my_pu, my_pool, idx, opp_champs, my_pos=""):
    """🎯 [v82.40] 선픽 안전 추천.
       A(일반): 내 챔프 중 '여러 상대(3종↑)를 8판↑ 겪고도 카운터당한 매치업 0'인 것.
       B(이 상대): 그 챔프가 '지금 이 적팀이 뽑을 법한 챔프'를 상대로 강했는지/약했는지 표본 3판↑만.
       각 챔프에 '어느 라인에서 쌓은 기록인지'를 붙인다 — 미드 숙련을 탑 배정 판에 그대로 신뢰하는 오류 방지.
       반환 (일반문구, 이상대문구). 표본 없으면 빈 문자열."""
    safe = idx.get("safe") or {}
    mu2 = idx.get("mu2") or {}
    pu = _idx_pu(idx, my_pu)
    if not pu: return "", ""
    _chpos = (_idx_ent(idx, pu) or {}).get("chpos") or {}
    def _postag(_c):
        _d = _chpos.get(_c) or {}
        if not _d: return ""
        _tp, _tn = max(_d.items(), key=lambda x: x[1])
        _tag = f" [{_tp} {_tn}판]"
        if my_pos and my_pos != "선택안함" and _tp != my_pos and _d.get(my_pos, 0) < 3:
            _tag += f" ⚠️지금 배정({my_pos})과 다른 라인 숙련"
        return _tag
    gen, opp = [], []
    _oc_set = set(x for x in (opp_champs or []) if x)
    for _row in (my_pool or [])[:14]:
        _c = _row[0]; _g = _row[1]; _w = _row[2]   # 🧬 [2026-11-27] 최근성 가중치 열이 붙어도 읽히게(4열 이상 허용)
        e = safe.get((pu, _c))
        if e and e[0] >= 8 and e[2] >= 3:
            _n, _wn, _kinds, _bad = e
            _wr = round(_wn / _n * 100)
            if _bad == 0 and _wr >= 52:
                gen.append(f"- {_c}: 상대 {_kinds}종 {_n}판 {_wr}% · 카운터당한 판 없음{_postag(_c)}")
        for _oc in _oc_set:
            v = mu2.get((pu, _c, _oc))
            if v and v[0] >= 3:
                _wr2 = round(v[1] / v[0] * 100)
                if _wr2 >= 60: opp.append(f"- {_c}(으)로 {_oc} 상대 {v[0]}판 {_wr2}% → 이번 상대에 강함")
                elif _wr2 <= 35: opp.append(f"- ⚠️{_c}(으)로 {_oc} 상대 {v[0]}판 {_wr2}% → 이번 상대엔 위험")
    return "\n".join(gen[:6]), "\n".join(opp[:6])

def _mu_lookup(pu, my_champ, opp_champ, idx, min_n=4):
    """⚔️ [v82.35] 라인 매치업 전적 — 구체적인 것부터 찾고, 표본이 모자라면 한 단계씩 물러선다.
       ① 이 선수가 이 챔프로 그 챔프 상대  ② 이 선수가 그 챔프 상대(내 챔프 무관)  ③ 클랜 전체 챔프 대 챔프
       ⚠️ 실측상 ①은 1.9%에서만 잡히고 ①②③ 합쳐도 약 39% → 없으면 조용히 생략(억지로 만들지 않음).
       반환 (근거라벨, 판수, 승수) 또는 (None,0,0)."""
    if not my_champ or not opp_champ: return None, 0, 0, 0.0
    pu = _idx_pu(idx, pu)
    for lab, key, src in (("이 선수 이 챔프", (pu, my_champ, opp_champ), "mu2"),
                          ("이 선수",         (pu, opp_champ),            "mu3"),
                          ("클랜 전체",       (my_champ, opp_champ),      "mu1")):
        try:
            rec = (idx.get(src) or {}).get(key)
            if not rec: continue
            n, w = rec[0], rec[1]
            td = (rec[2] / n) if len(rec) > 2 and n else 0.0   # 그 판들의 평균 팀 전력차
            if n >= min_n: return lab, n, w, td
        except Exception: pass
    return None, 0, 0, 0.0

def _mu_txt(pu, my_champ, opp_champ, idx, min_n=4):
    """'7판 2승 29% (이 선수) · 팀 전력 0.4티어 불리' 형태. 표본 없으면 빈 문자열.
       ⚖️ 팀 전력차를 함께 적는 이유: 이 승률은 라인전이 아니라 '팀의 승패'라, 전력이 기울었던
          판이 섞여 있으면 매치업 자체의 유불리로 오해하게 된다(실측 1티어당 ±15%p)."""
    lab, n, w, td = _mu_lookup(pu, my_champ, opp_champ, idx, min_n)
    if not lab: return ""
    s = f"{n}판 {w}승 {round(w / n * 100)}% ({lab})"
    if abs(td) >= 0.3:   # 0.3티어 미만은 노이즈 → 굳이 붙이지 않음
        s += f" · 그 판들 팀 전력 {abs(td):.1f}티어 " + ("불리" if td > 0 else "유리")
    return s

def _pair_txt(my_pu, other_pu, idx, kind, min_g):
    """맞대결(h2h)/동료(syn) 전적 문구. 표본 min_g 미만이면 빈 문자열(노이즈 차단)."""
    a, b = _idx_pu(idx, my_pu), _idx_pu(idx, other_pu)
    if not a or not b or a == b: return ""
    k = (a, b) if a < b else (b, a)
    d = (idx.get(kind) or {}).get(k)
    if not d or d[0] < min_g: return ""
    my_w = d[1] if k[0] == a else d[0] - d[1]
    return f"{d[0]}판 {my_w}승 {d[0]-my_w}패 ({round(my_w/d[0]*100)}%)"

_POOLROWS_CACHE = {"ts": {}, "data": {}}   # {(사람키|포지션): (ts, rows)} — 한 밴픽에서 상대 5명 × 2회 호출을 1회로
_BU_PU_CACHE = {}   # (시트제목, 캐시시각, PUUID열) → {puuid: [그 사람 행…]} — 27,000행 재스캔 방지


def _rows_by_puuid(title, rows, c_pu):
    """시트 행을 PUUID 별로 한 번 묶어 둔다 — `_pool_rows` 가 사람마다 27,000행을 다시 훑던 것을 줄인다.

    ⚠️ 시트 캐시가 갈리면(제목·캐시시각이 바뀌면) 그 키는 다시 쓰지 않는다 — 인덱스는 행 객체를 '참조'만 하므로
       원본이 교체되면 저절로 같이 버려진다(복사본을 들고 있지 않다).
    """
    try:
        key = (str(title), round(float(global_cache_time.get(title, 0)), 3), int(c_pu))
    except Exception:
        return None
    hit = _BU_PU_CACHE.get(key)
    if hit is not None:
        return hit
    m = {}
    for r in rows[1:]:
        if len(r) <= c_pu: continue
        _pu = str(r[c_pu]).strip().lower()
        if _pu:
            m.setdefault(_pu, []).append(r)
    if len(_BU_PU_CACHE) > 4: _BU_PU_CACHE.clear()      # 시트가 자주 갈려도 메모리가 늘지 않게
    _BU_PU_CACHE[key] = m
    return m


def _pool_rows(puuid, pos="", limit=0):
    """그 사람(**LINK 그룹 전체**)의 협곡 챔프 기록 → [{champ,g,w,wscore,n90,n14,last,posg}] 최근성 가중 내림차순.

    pos 를 주면 그 포지션에서 쓴 행만. posg = {포지션: [판수, 승수]}.
    [2026-11-27] 밴·픽이 같은 집계를 쓰도록 한 곳에 모았다 — 예전엔 `_pool_by_puuid` 안에만 있었고 90일 컷오프뿐이었다.
    """
    key = str(puuid or "").strip().lower()
    if not key or not global_spreadsheet: return []
    pos = "" if str(pos or "").strip() in ("", "선택안함") else str(pos).strip()
    _ck = key + "|" + pos
    _now0 = time.time()
    _hit = _POOLROWS_CACHE["data"].get(_ck)
    if _hit is not None and _now0 - _POOLROWS_CACHE["ts"].get(_ck, 0) < 300:
        rows0 = [dict(x) for x in _hit]
        return rows0[:limit] if limit else rows0
    try: _idx = _clan_index()
    except Exception: _idx = {}
    _gid, members = _clan_members(_idx, key)
    members = members or {key}
    try:
        tab = global_spreadsheet.worksheet("CLASSIC_NORMAL")
        rows = get_sheet_data_cached(tab)
    except Exception:
        return []
    if not rows or len(rows) < 2: return []
    h = rows[0]
    ci = lambda n: h.index(n) if n in h else -1
    c_pu, c_ch, c_rs = ci("PUUID"), ci("챔피언"), ci("결과")
    c_ps, c_dt = ci("포지션"), ci("날짜")
    if min(c_pu, c_ch) < 0: return []
    now = time.time()
    agg = {}
    # 🪶 [v83.75] 사람 단위로 묶은 행만 돌린다 — 예전엔 사람(키) 마다 27,000행을 통째로 훑었다(밴픽 1회 = 최대 10회).
    _by = _rows_by_puuid("CLASSIC_NORMAL", rows, c_pu)
    if _by is not None:
        cand = []
        for _m in members:
            cand.extend(_by.get(str(_m).strip().lower(), ()))
        _scan, _filter = cand, False
    else:
        _scan, _filter = rows[1:], True
    for r in _scan:
        if len(r) <= max(c_pu, c_ch): continue
        if _filter and str(r[c_pu]).strip().lower() not in members: continue
        ps = str(r[c_ps]).strip() if 0 <= c_ps < len(r) else ""
        if pos and ps != pos: continue
        ch = str(r[c_ch]).strip()
        if not ch: continue
        win = 1 if (0 <= c_rs < len(r) and str(r[c_rs]).strip() == "승리") else 0
        ds = str(r[c_dt]).strip() if 0 <= c_dt < len(r) else ""
        e = agg.get(ch)
        if e is None:
            e = agg[ch] = {"champ": ch, "g": 0, "w": 0, "wscore": 0.0, "n90": 0, "n14": 0, "last": "",
                           "posg": {}, "posw": {}}
        e["g"] += 1; e["w"] += win
        w1, n90, n14 = _recency_score([(ds, 1)], now)
        e["wscore"] += w1; e["n90"] += n90; e["n14"] += n14
        if ds > e["last"]: e["last"] = ds
        if ps and ps != "선택안함":
            _p = e["posg"].setdefault(ps, [0, 0]); _p[0] += 1; _p[1] += win
            e.setdefault("posw", {})[ps] = e["posw"].get(ps, 0.0) + w1   # 🧬 최근성 가중 포지션 판수
    out = sorted(agg.values(), key=lambda x: (-x["wscore"], -x["g"], x["champ"]))
    _POOLROWS_CACHE["ts"][_ck] = _now0
    _POOLROWS_CACHE["data"][_ck] = [dict(x) for x in out]
    if len(_POOLROWS_CACHE["data"]) > 400:
        _POOLROWS_CACHE["ts"].clear(); _POOLROWS_CACHE["data"].clear()
    return out[:limit] if limit else out


def _pool_by_puuid(puuid, limit=6, pos=""):
    """[v81.77] PUUID(사람)로 그 사람의 챔피언별 (판수, 승) 상위 N — 밴 추천의 '상대 장인' 판단용.

    pos 를 주면 **그 포지션에서 실제로 쓴 전적만** 집계한다.
    [2026-08-03 사장님 제보] 정글 브라이어 원챔장인이 탑에 갔는데 브라이어 밴을 추천하던 문제.
      포지션 병기(v82.45)와 프롬프트 규칙(★장인 저격 밴은 포지션이 맞을 때만)만으로는 안 막혔다 —
      후보 목록 자체에서 빼야 한다. 쉬바나/녹턴 건과 같은 처방(데이터 레이어에서 차단).
    [2026-11-27 지시 2️⃣] ① LINK 그룹 전체를 한 사람으로 ② 정렬을 판수 → **최근성 가중 판수**로.
      90일 단순 컷오프만으로는 '3개월 전 20판'이 '어제 3판'을 이겼다 — 최근 핫픽이 위로 오게 한다.
    반환 원소 = [챔프, 총판, 승, 닉, 최근90일판, 점유%(최근성가중), 가중판수, 최근14일판]
    """
    key = str(puuid or "").strip().lower()
    if not key: return []
    rows = _pool_rows(key, pos=pos)
    if not rows: return []
    try: _idx = _clan_index()
    except Exception: _idx = {}
    nm = str((_idx_ent(_idx, key) or {}).get("name") or "").split("#")[0].strip()
    tot = sum(r["wscore"] for r in rows) or 0.0
    out = [[r["champ"], r["g"], r["w"], nm, r["n90"],
            round(r["wscore"] / tot * 100) if tot else 0, round(r["wscore"], 2), r["n14"]] for r in rows]
    out.sort(key=lambda x: (-x[6], -x[1]))
    return out[:limit]


def _pool_p_show(rows, ep="", probs=None, limit=12):
    """_pool_rows 결과 + (이번 판 포지션 | 포지션 확률) → 등장확률 가중 후보 목록(구조화).

    ep    : 이번 판 포지션(확정) → 그 자리 전적만 쓰고 점유율도 그 자리 안에서 잰다.
    probs : 포지션 미확정일 때 {자리: 확률} → 등장확률 = Σ(자리확률 × 그 자리에서 이 챔프 점유율).
    [2026-11-27] 밴 스코어링·상대 챔프폭 표시·오프라인 백테스트가 **같은 식**을 쓰도록 따로 뗐다 —
       백테스트가 다른 공식을 재면 개선 수치가 의미를 잃는다.
    """
    ep = "" if str(ep or "").strip() in ("", "선택안함") else str(ep).strip()
    probs = {p: float(v) for p, v in (probs or {}).items() if v and float(v) > 0}
    out = []
    if ep:
        tot = sum(float((r.get("posw") or {}).get(ep, r["posg"].get(ep, [0, 0])[0])) for r in rows) or 0
        if not tot: return []
        for r in rows:
            g, w = r["posg"].get(ep, [0, 0])
            if not g: continue
            _ww = (r.get("posw") or {}).get(ep)          # 🧬 최근성 가중 점유(없으면 원판수)
            share = (_ww / tot) if (_ww is not None and tot) else (g / tot)
            out.append({"champ": r["champ"], "g": g, "w": w, "share": share * 100, "p_show": share,
                        "recent": r["n90"], "posg": {ep: [g, w]}, "pos": ep})
    elif probs:
        totp = {}
        for r in rows:
            # 🧬 [2026-11-27] 점유율을 **최근성 가중 판수**로 잰다 — '어제 5판'이 '1년 전 30판'보다 무겁다.
            #   (예전엔 원판수라 최근 핫픽이 등장확률에서 눌렸다. 실측 백테스트에서 이 차이가 드러났다.)
            for p, _gw in (r["posg"] or {}).items():
                totp[p] = totp.get(p, 0) + float((r.get("posw") or {}).get(p, _gw[0]))
        for r in rows:
            ps = 0.0
            for p, pr in probs.items():
                t = totp.get(p, 0)
                if not t: continue
                _own = float((r.get("posw") or {}).get(p, (r["posg"].get(p, [0, 0])[0])))
                if _own: ps += pr * (_own / t)
            if ps <= 0.002: continue
            out.append({"champ": r["champ"], "g": r["g"], "w": r["w"], "share": ps * 100, "p_show": ps,
                        "recent": r["n90"], "posg": r["posg"], "pos": ""})
    else:
        tot = sum(r["wscore"] for r in rows) or 0.0
        for r in rows:
            out.append({"champ": r["champ"], "g": r["g"], "w": r["w"],
                        "share": (r["wscore"] / tot * 100) if tot else 0,
                        "p_show": (r["wscore"] / tot) if tot else 0,
                        "recent": r["n90"], "posg": r["posg"], "pos": ""})
    out.sort(key=lambda x: (-x["p_show"], -x["g"]))
    return out[:limit] if limit else out


def _enemy_rows(pu, ep="", probs=None, limit=12):
    """상대 1명의 '이번 판에 실제로 나올 수 있는' 픽 후보(구조화) — 시트 읽기 + `_pool_p_show`.

    반환 (사람이름, [{'champ','g','w','share','p_show','recent','posg','pos'}]) — 표본 없으면 (이름, []).
    """
    key = str(pu or "").strip().lower()
    if not key: return "", []
    rows = _pool_rows(key, limit=0)
    if not rows: return "", []
    try: _idx = _clan_index()
    except Exception: _idx = {}
    nm = str((_idx_ent(_idx, key) or {}).get("name") or "").split("#")[0].strip() or "상대"
    return nm, _pool_p_show(rows, ep=ep, probs=probs, limit=limit)


def _enemy_ban_pool(pu, ep, cidx, limit=6, probs=None):
    """밴 모드에서 상대 1명의 '이번 판에 실제로 나올 수 있는' 챔프폭 블록 → (머리말, [챔프표기…]).

    이번 판 포지션(ep)을 알면 그 자리 전적만 싣는다. 그 자리 전적이 아예 없으면 챔프를 싣지 않고
    '저격 밴 가치 없음'을 명시한다 — 다른 자리 주력은 이번 판에 나올 수 없으므로 후보가 아니다.
    [2026-11-27 지시 2️⃣] 포지션 미확정이면 `probs`(포지션 확률 추론)로 등장확률을 가중한다.
    """
    key = str(pu or "").strip().lower()
    if not key: return None
    nm, rows = _enemy_rows(key, ep=ep, probs=probs, limit=max(limit, 6))
    if not rows:
        if not nm: return None
        lst = _pool_rows(key, limit=3)
        off = ", ".join(f"{r['champ']}({r['g']}판)" for r in lst)
        if ep:
            return (f"{nm} [이번 판 포지션: {ep}]",
                    [f"※ {ep} 전적 0판 — 이 사람 저격 밴은 값이 없다"
                     + (f" (다른 자리 주력 {off} 은 이번 판에 못 씀)" if off else " (내전 전적 자체가 없음)")])
        return None
    _lab = _pos_label(probs) if (probs and not ep) else ""
    hdr = nm + (f" [이번 판 포지션: {ep}]" if ep else (f" [예상 포지션: {_lab}]" if _lab else ""))

    def _live(rows_):
        """🎯 [2026-08-11 주간감사 실측 반영] '이번 판에 나올 픽'만 남긴다.
           과거 밴 로그 202건을 그 자리 점유율로 나눠 재보니 —
             점유 0%(그 자리 전적 없음) 64건 → 적중 0 / 1~9% 48건 → 적중 2(4%) / 10%↑ 90건 → 적중 27(30%).
           즉 점유 10% 미만 추천의 96%가 그 판에 등장조차 안 했다. 임계 10%가 최적점이었다
           (후보 55% 감축, 실제 적중은 29건 중 27건 유지, 정밀도 14%→30%).
           15%로 올리면 적중의 3분의 1을 잃어 과했다.
           [2026-11-27] 점유는 이제 '등장확률'(최근성 가중·포지션 확률 반영)이다 — 10% 기준은 그대로 둔다."""
        keep = [t for t in rows_ if (t.get("p_show") or 0) >= 0.10 and (t.get("g") or 0) >= 2]
        return keep or rows_[:2]      # 전부 걸러지면 최소한 주력 2개는 남긴다

    def _fmt(rows_, with_pos):
        out = []
        for t in rows_:
            g3, w3 = t["g"], t["w"]
            s = f"{t['champ']}({g3}판 {round(w3 / g3 * 100) if g3 else 0}%"
            s += f"·최근90일 {t['recent']}판·점유 {round(t['share'])}%"
            if with_pos:
                _d = t.get("posg") or {}
                if _d:
                    _mp = max(_d.items(), key=lambda x: x[1][0])[0]
                    s += f"·{_mp}전적"
            out.append(s + ")")
        return out

    return hdr, _fmt(_live(rows), not ep)

def _my_champ_pool(my_name, limit=12, pos=""):
    """시트 전적에서 '내' 챔피언별 상위 N개. 라이브 중 서비스계정 호출 없이 gviz 캐시만 사용.

       [2026-09-09 사장님 제보 '정글 갔는데 서폿 챔프를 추천'] pos 를 주면 [챔프, 판수, 승, 그 포지션 판수]
       4열로 돌려주고, 그 포지션 전적이 있는 챔프를 먼저(그 포지션 판수순) 싼다 — 전적이 한 라인에 몰린
       사람이 다른 라인을 갔을 때 챔프풀 전체가 그 라인으로 읽히는 것을 데이터에서부터 막는다.
       [2026-11-27 지시 4️⃣] ① 부계·옛 닉으로 남은 내 기록도 LINK 그룹으로 합산 ② 정렬은 **최근성 가중**
        — '요즘 쓰는 픽'이 위로 온다(30~60일 가중). pos 없이 부를 때 4번째 열 = 가중판수.
    """
    key = tnorm(my_name or "")
    if not key: return []
    pos = str(pos or "")
    if pos == "선택안함": pos = ""
    ck = key + ("|" + pos if pos else "")
    if ck in _DRAFT_POOL_CACHE: return _DRAFT_POOL_CACHE[ck]
    agg = {}; posg = {}; wsc = {}
    try:
        if not global_spreadsheet: return []
        try: _idx = _clan_index()
        except Exception: _idx = {}
        _ns = {key}   # 🧬 나와 같은 사람(LINK 그룹)의 닉 전부
        _gid = ((_idx or {}).get("nm2pu") or {}).get(key) or ""
        if _gid:
            _ns |= set(((_idx or {}).get("grp_names") or {}).get(_gid) or set())
        now = time.time()
        # [2026-07-30 사장님 지시] AI 코치는 협곡만 — 칼바람 숙련을 협곡 챔프폭으로 세면 안 된다.
        for _tab_name in ("CLASSIC_NORMAL",):
            try: tab = global_spreadsheet.worksheet(_tab_name)
            except Exception: continue
            rows = get_sheet_data_cached(tab)   # gviz 캐시(읽기 할당량 0) — 라이브 중 서비스계정 미사용
            if not rows: continue
            h = rows[0]
            ci = lambda n: h.index(n) if n in h else -1
            c_nm, c_ch, c_rs, c_ps = ci("소환사명"), ci("챔피언"), ci("결과"), ci("포지션")
            c_dt = ci("날짜")
            if min(c_nm, c_ch) < 0: continue
            for r in rows[1:]:
                if len(r) <= max(c_nm, c_ch, c_rs): continue
                if tnorm(r[c_nm]) not in _ns: continue
                ch = str(r[c_ch]).strip()
                if not ch: continue
                g, w = agg.get(ch, (0, 0))
                agg[ch] = (g + 1, w + (1 if (c_rs >= 0 and str(r[c_rs]).strip() == "승리") else 0))
                _w1, _n90, _n14 = _recency_score([(str(r[c_dt]).strip() if 0 <= c_dt < len(r) else "", 1)], now)
                wsc[ch] = wsc.get(ch, 0.0) + _w1
                if pos and c_ps >= 0 and c_ps < len(r) and str(r[c_ps]).strip() == pos:
                    posg[ch] = posg.get(ch, 0) + 1
    except Exception: pass
    if not pos:
        out = sorted(([c, g, w, round(wsc.get(c, 0.0), 2)] for c, (g, w) in agg.items()),
                     key=lambda x: (-x[3], -x[1]))[:limit]
    else:
        # 그 포지션 전적 있는 챔프 전부(포지션 판수순) + 나머지 상위(최근성 가중순)로 limit 채움
        _in = sorted(([c, g, w, posg[c]] for c, (g, w) in agg.items() if posg.get(c)),
                     key=lambda x: (-x[3], -wsc.get(x[0], 0.0)))
        _out = sorted(([c, g, w, 0] for c, (g, w) in agg.items() if not posg.get(c)),
                      key=lambda x: (-wsc.get(x[0], 0.0), -x[1]))
        out = _in[:limit] + _out[:max(0, limit - len(_in[:limit])) + 4]
    _DRAFT_POOL_CACHE[ck] = out
    return out

def _clan_meta_lines(limit=25):
    """클랜 챔피언 메타 요약(판수순 상위) — 시스템 프롬프트에 넣어 캐싱되는 '고정' 파트.

    [2026-07-31 수정] 예전엔 전당(HOF) 집계를 읽었는데, HOF 프리로드는 호스트 PC에서만 돌아
    구독자 PC에서는 이 값이 **항상** 비었다. 그 결과 밴 추천이 "클랜 내전 챔피언 메타도 표본 없음
    → 밴 근거 데이터 전무"로 나갔다(비호스트 전원 상시 발생). 코치가 이미 쓰는 _clan_index 로 바꿔
    호스트/구독자 구분 없이 같은 자료를 보게 한다. HOF 가 이미 있으면 그걸 먼저 쓴다(집계 재사용)."""
    rows = []
    try:
        gs = dict(gui_data.get("hof_classic", {}).get("global_stats", {}).get("전체 (ALL)", {}))
    except Exception:
        gs = {}
    for ch, st in (gs or {}).items():
        try:
            g = int(st.get("games", st.get("판수", 0)) or 0)
            w = int(st.get("wins", st.get("승", 0)) or 0)
            if g >= 4: rows.append((ch, g, round(w / g * 100)))
        except Exception: continue
    if not rows:                      # 구독자 PC(=HOF 없음) → 시트 인덱스에서 직접 집계
        try:
            agg = {}
            for _e in ((_clan_index() or {}).get("by_pu") or {}).values():
                for _ch, _gw in (_e.get("champs") or {}).items():
                    a = agg.setdefault(_ch, [0, 0]); a[0] += _gw[0]; a[1] += _gw[1]
            for _ch, (g, w) in agg.items():
                if g >= 4: rows.append((_ch, g, round(w / g * 100)))
        except Exception: pass
    rows.sort(key=lambda x: -x[1])
    return "\n".join(f"- {c}: {g}판 {wr}%" for c, g, wr in rows[:limit]) or "(클랜 표본 없음)"

# 📈 [v82.21] 현 패치 티어리스트 스크래퍼 — op.gg 챔피언 페이지(__next_f 스트림)에서 포지션별 랭킹 추출.
#   스해분PRO 시스템 프롬프트에 주입(모델이 '요즘 OP'를 모름 → 현 메타 지식 보강). 12시간 캐시(+파일 영속).
_PATCH_META = {"ts": 0.0, "text": "", "patch": "", "fetching": False}
_PATCH_META_FILE = "patch_meta_cache.json"

def _fetch_patch_meta():
    """op.gg 에메랄드+ 티어리스트 → 포지션별 상위 8 + 고밴률 목록 텍스트. 실패 시 None."""
    import urllib.request as _u, gzip as _gz
    url = "https://op.gg/ko/lol/champions?region=kr&tier=emerald_plus"
    req = _u.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko", "Accept-Encoding": "gzip"})
    with _u.urlopen(req, timeout=15) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip": raw = _gz.decompress(raw)
        html = raw.decode("utf-8", "replace")
    pat = re.compile(
        r'\\"key\\":\\"[a-z0-9]+\\",\\"name\\":\\"([^"\\]+)\\",[^{]*?'
        r'\\"positionName\\":\\"(\w+)\\",\\"positionWinRate\\":([\d.]+),\\"positionPickRate\\":([\d.]+),'
        r'\\"positionBanRate\\":([\d.]+),[^{]*?\\"positionTierData\\":\{\\"tier\\":(\d+),\\"rank\\":(\d+)')
    pos_kor = {"TOP": "탑", "JUNGLE": "정글", "MID": "미드", "ADC": "원딜", "SUPPORT": "서폿"}
    by_pos = {}
    bans = []
    for m in pat.finditer(html):
        nm, pos, wr, pr, br, tier, rank = m.group(1), m.group(2).upper(), float(m.group(3)), float(m.group(4)), float(m.group(5)), int(m.group(6)), int(m.group(7))
        by_pos.setdefault(pos, []).append((rank, nm, tier, wr))
        if br >= 20: bans.append((br, nm, pos))
    if sum(len(v) for v in by_pos.values()) < 60: return None   # 파싱 실패/구조 변경 감지
    pm = re.search(r"/lol/([\d.]+)/champion/", html)
    patch = pm.group(1) if pm else ""
    lines = []
    for pos in ("TOP", "JUNGLE", "MID", "ADC", "SUPPORT"):
        rows = sorted(by_pos.get(pos, []))[:8]
        if rows:
            lines.append(f"- {pos_kor[pos]}: " + ", ".join(f"{nm}({wr:.0f}%)" for _r, nm, _t, wr in rows))   # [2026-07-25 사장님 지시] T0·T1 코드 표기 제거(랭킹순 나열로 충분)
    _ban_max = {}
    for br, nm, _p in bans: _ban_max[nm] = max(_ban_max.get(nm, 0), br)   # 포지션별 중복 행 → 챔프당 1개
    top_bans = sorted(_ban_max.items(), key=lambda x: -x[1])[:8]
    if top_bans:
        lines.append("- 고밴률(OP 지표): " + ", ".join(f"{nm}({br:.0f}%)" for nm, br in top_bans))
    return {"patch": patch, "text": "\n".join(lines)}

def _patch_meta_text():
    """캐시된 티어리스트 텍스트 반환(+오래되면 백그라운드 갱신). 없으면 ''."""
    now = time.time()
    if not _PATCH_META["text"]:
        try:   # 파일 캐시 복원(재시작 직후)
            with open(_PATCH_META_FILE, encoding="utf-8") as f:   # 실행 폴더(config.json과 동일 위치)
                d = json.load(f)
            _PATCH_META.update({"ts": float(d.get("ts", 0)), "text": d.get("text", ""), "patch": d.get("patch", "")})
        except Exception: pass
    if (now - _PATCH_META["ts"] > 12 * 3600) and not _PATCH_META["fetching"]:
        _PATCH_META["fetching"] = True
        def _bg():
            try:
                r = _fetch_patch_meta()
                if r:
                    _PATCH_META.update({"ts": time.time(), "text": r["text"], "patch": r["patch"]})
                    try:
                        with open(_PATCH_META_FILE, "w", encoding="utf-8") as f:
                            json.dump({"ts": _PATCH_META["ts"], "text": r["text"], "patch": r["patch"]}, f, ensure_ascii=False)
                    except Exception: pass
                    print(f"[draft] 패치 메타 갱신 — {r['patch']} ({len(r['text'])}자)", flush=True)
            except Exception as e:
                print(f"[draft] 패치 메타 갱신 실패(무시): {e}", flush=True)
            finally:
                _PATCH_META["fetching"] = False
        threading.Thread(target=_bg, daemon=True).start()
    return _PATCH_META["text"]

# [v81.77] 픽 추천 품질 개선 — '사일러스 상대인데 알리스타 추천' 같은 매치업 무시 사례 대응.
#   핵심: 라인 매치업(내 상대 라이너)을 최우선으로 명시하고, 카운터당하는 픽은 아예 배제하도록 규칙화.
# [v82.21 전면 개편] 명장(양대인·김정수·씨맥류) 드래프트 이론 이식 — 윈컨디션 설계·픽순서·밸런스 점검.
# [2026-11-27 지시 5️⃣] 프롬프트 정리 — 파이썬 사전 스코어링·조합 결핍과 중복되거나 서로 모순되는 장황한 규칙을 걷어냈다.
#   원칙: **판단은 데이터가 하고, 모델은 고르고 설명한다.** 데이터로 이미 계산되는 것(점유율·포지션·태그·순위)을
#   문장으로 다시 설명하던 부분을 지우고, 모델만 할 수 있는 것(윈컨디션·상성·후보 분기·이유)만 남겼다.
#   (haiku 저지연·스트리밍은 그대로 — 길이를 줄여 TTFT·정확도를 같이 잡는다.)
_DRAFT_RULES = (
    "너는 LCK 우승팀 감독급 밴픽 전략가다. 지금 사용자의 **픽 차례** — 결론부터, 작은 창에 20초 안에 읽히게.\n"
    "【맛장유 5원칙】\n"
    "P1 라인전 최소 반반 — 지는 라인전을 전제로 한 픽 금지.\n"
    "P2 상대가 고밸류·탄탄하면 저밸류 픽 금지(실수해도 일어날 힘이 없어진다).\n"
    "P3 고티어(0·1티어)에 고밸류 캐리픽 — 캐리할 사람이 캐리를 못 하게 만들지 마라.\n"
    "P4 저티어가 고티어를 쉽게 위협하는 '라인전만 넘기면 되는' 견제픽은 가산.\n"
    "P5 팀 CC 총량이 많을수록 쉽다 — 동급이면 CC 있는 쪽.\n"
    "【사고 순서】\n"
    "1) 윈컨디션 한 문장(한타 궁연계 / 포킹·공성 / 돌진 다이브 / 스플릿 / 하이퍼캐리 보호). 내전은 5명이 컨셉을 맞추는 판이 3%뿐 — 컨셉을 맞추려 티어·상성·챔프폭을 희생하지 마라.\n"
    "2) 라인 매치업 — 상대 라이너에게 카운터당하는 픽 금지. [내 라인 상대]가 없으면 픽 옆 '← 이름(주:라인)'으로 특정하고, 그것도 없으면 '상대 라이너 미확정'으로 두고 블라인드 안전픽. [내 라인 상대 후보]가 있으면 **후보별 분기**로 답하라(공통 안전픽이 있으면 먼저).\n"
    "3) 픽 순서 — 상대 미확정이면 내가 선픽이다. 카운터 여지가 적은 안전픽을 골라라. [내 챔프 숙련도]의 '카운터당한 판 없음'은 숙련도 근거일 뿐 선픽 안전이 아니다 — 라인전 특성(사거리·안전한 파밍)으로 판단하라.\n"
    "4) 조합 — [🧩 조합 결핍] 블록이 있으면 그 결핍(AP/AD·앞라인·하드CC·이니시)을 메우는 픽을 우선하라. 내가 여러 스타일을 소화하면 그게 가장 값진 픽이다.\n"
    "5) 내 챔프풀 — 다뤄본 챔프 우선. 이론상 최적이어도 숙련 없는 픽은 후순위. 동급이면 클랜 내전 성적(5판↑)으로 가른다.\n"
    "6) 내전 특화 — [상대/우리 팀원 내전 챔프폭]이 있으면 활용: 아직 안 뽑은 상대는 자기 챔프폭에서 뽑는다. 표본 5판 미만 승률은 우연이니 근거로 쓰지 마라. [맞대결]·[동료와의 합]은 '이 조합이 좋다'의 근거가 아니다(팀은 매판 랜덤).\n"
    "7) 스킬 지식 주의 — 리워크·패치로 스킬이 바뀐 챔프가 있다(예: 스카너 궁은 스킬샷형). 메커니즘이 확실치 않으면 그것으로 단정하지 말고 판수·승률을 우선하라. [클랜 픽 퀴즈]는 동급 후보의 순서만 가른다(2표 미만 무시).\n"
    "【절대 규칙】\n"
    "- 이미 밴·픽된 챔프, 내 라인이 아닌 포지션의 챔프는 추천 금지. 내 전적이 다른 라인에 몰려 있어도 지금 자리 챔프로 골라라.\n"
    "- 포지션을 지어내지 마라. 5명이 다 나오기 전엔 확정이 아니다 — '미드 유저가 고른 럭스'처럼 근거를 밝혀라. 한 답변에서 같은 픽을 다른 포지션으로 말하면 안 된다.\n"
    "- 솔랭 메타·티어리스트·패치 OP는 근거로 쓰지 마라. 판단은 클랜 내전 데이터로만 하고, 추천마다 클랜 숫자를 하나 붙여라(없으면 '(클랜 데이터 없음)').\n"
    "【출력 — 한국어·최대한 짧게】\n"
    "🆚 (상대 챔프 / '미확정')  🎯 (윈컨 5단어 이내)\n"
    "1. 챔피언명 — 이유(20자 이내, 판수%가 있으면 그것만)\n"
    "2. …\n"
    "3. …\n"
    "서술·접속사·중복 근거·'무난함' 금지. T0·T1 코드 금지. 이미 밴된 챔프 목록 재나열 금지. 예: '1. 제라스 — 17판 76%·선픽안전'\n"
    "★요약 뒤 구분줄 '=====근거=====' 아래 6줄 이내로 핵심 논리·수치를 적어라(요약과 모순 금지)."
)

def _noban_ban_block(decls, excluded, syn_lines=()):
    """노밴 선언 프롬프트 블록 — **이번 밴 페이즈에서 노밴 챔프를 뺐는지**(excluded)에 따라 말이 달라진다.

    [v83.95 2026-12-02 사장님] "1페이즈까지만 밴해" — 클랜 룰은 1페이즈 밴만 참는 약속이다.
      excluded=True  (1페이즈): 노밴 챔프는 밴 금지 — 대신 '함께 나오면 위협적인 시너지'를 밴한다.
      excluded=False (2페이즈): 노밴 챔프도 밴할 수 있다 — 후보에 정상 포함돼 있으니 가치가 높으면 밴한다.
    """
    ds = [str(c) for c in (decls or []) if str(c or "").strip()]
    if not ds:
        return ""
    _who = "\n".join(f"- {c}" for c in ds)
    if excluded:
        blk = ("\n\n[🚫 노밴 선언 — 클랜 룰로 **1페이즈에서만** 밴할 수 없는 챔피언(로비 채팅 감지)]\n"
               + _who
               + "\n※ **이 챔피언들은 이번(1페이즈) 밴 추천 목록에 절대 넣지 마라.** 밴해서 막을 수 없고, 넣으면 그 줄이 통째로 빈칸이 된다.\n"
                 "   사전 스코어링 보드에도 이미 빠져 있다 — 없는 챔프를 기억으로 되살려 올리지 마라.\n"
                 "   대신 노밴 챔프는 실제로 나올 확률이 높다 — 밴 가치는 '그 챔프와 함께 나오면 위협적인 챔프'로 돌려라.")
        _tail = ("\n※ 위 챔프들은 노밴 챔프와 같은 편으로 나왔을 때 실제로 이긴 조합의 상대다.\n"
                 "   사전 스코어링에서 위협도가 이미 올라가 있다 — 노밴 챔프 자체를 밴하지 말고,\n"
                 "   이 시너지 상대를 밴해 '함께 나오는 구도'를 깨라. 근거에는 '○○와 시너지 N판 M%'를 붙여라.")
    else:
        blk = ("\n\n[🚫 노밴 선언 — 클랜 룰은 **1페이즈 밴만** 참는 약속이다. 이번은 2페이즈라 밴할 수 있다(로비 채팅 감지)]\n"
               + _who
               + "\n※ 2페이즈에는 노밴 챔프도 밴 추천 후보에 **정상 포함**돼 있다 — 1페이즈에 못 자른 만큼\n"
                 "   상대가 실제로 꺼낼 확률이 높은 픽이다. 밴 가치가 높으면 그대로 밴하라.")
        _tail = ("\n※ 위 챔프들은 노밴 챔프와 같은 편으로 나왔을 때 실제로 이긴 조합의 상대다.\n"
                 "   사전 스코어링에서 위협도가 이미 올라가 있다 — 2페이즈에는 노밴 챔프 본인도 밴할 수 있으니\n"
                 "   본인과 시너지 상대 중 밴 가치가 큰 쪽을 골라라. 근거에는 '○○와 시너지 N판 M%'를 붙여라.")
    if syn_lines:
        blk += ("\n\n[🤝 노밴 챔프와 함께 나오면 위협적인 시너지 — 파이썬 계산(내전 실측·프로 보조)]\n"
                + "\n".join(syn_lines) + _tail)
    return blk


# 🚫 [v81.77 사장님 지시] 밴 차례에도 AI 추천(5개) — 기존 통계 추천과 별개로 '구도'를 읽는 밴.
_DRAFT_BAN_RULES = (
    "너는 LCK 우승팀 감독급 밴픽 전략가다. 지금 사용자의 **밴 차례** — 밴 5개를 우선순위대로.\n"
    "【★사전 스코어링 블록이 있으면 그 순서가 곧 답이다】\n"
    "등장확률×위협도로 이미 계산돼 있다. 순서를 뒤집지 말고 이유만 20자로 붙여라. 데이터와 정면으로 어긋날 때만 5번째 줄까지 바꿀 수 있고, 그때도 이유를 한 단어로 밝혀라.\n"
    "【밴의 원칙】\n"
    "P1 밴의 가치 = 등장확률 × 위력. 이번 판에 안 나올 픽(점유 낮음·이미 찬 자리·이미 픽 끝난 선수)은 밴하지 마라.\n"
    "P2 1페이즈(확정 픽 0~2): '사람'을 자른다 — 상대 밥줄(판수 많고 승률 높음)·견제압력(클랜이 실제로 밴해온 픽).\n"
    "P3 2페이즈(확정 픽 3↑): '조합'을 자른다 — 우리 윈컨을 깨는 카운터, 상대 조합의 마지막 퍼즐(빈 앞라인·이니시·AP).\n"
    "   상대 확정 픽이 AD 쏠림이면 남은 상대는 자기 챔프폭의 AP 대안을 고른다(실측 25%↑) — 최다판이 아니라 그 대안을 밴하라.\n"
    "P4 아군(나·팀원) 챔프 밴 금지. 이미 밴·픽된 챔프 금지. 실존 챔프의 정식 한글 이름만.\n"
    "P4b 노밴으로 선언된 챔프는 **1페이즈에서만** 밴 금지 — 1페이즈에는 넣지 말고, 그 챔프와 함께 나오면 위협적인 시너지 챔프를 밴하라(아래 시너지 표). **2페이즈에는 밴할 수 있으니** 노밴 챔프도 정상 후보로 올려라.\n"
    "P5 선수 근거는 그 줄에 적힌 한 사람 것만. [이번 판 포지션]·[예상 포지션 %]와 다른 자리의 챔프를 그 사람 것으로 말하지 마라. 이미 픽을 마친 선수는 챔프폭 목록에 없다 — 기억으로 되살려 밴하지 마라.\n"
    "P6 표본 5판 미만 승률, 솔랭 메타·티어리스트·패치 OP는 근거로 쓰지 마라.\n"
    "P7 사전 스코어링이 비었을 때만: 견제압력 > 퀴즈 표(3표↑) > 챔프폭·승률 순으로 무게를 두고, [프로경기 통계]는 동급 후보의 순서만 가른다.\n"
    "【출력 — 한국어·극도로 짧게】'1. 챔프 — 이유(20자 이내)' 5줄. 숫자(판수%·등장%·+%p) 하나씩.\n"
    "서술·접속사·배경·밴 목록 재나열 금지. 픽 방향을 요구받으면 밴 아래 '→' 한 줄(챔프 — 20자 근거).\n"
    "★요약 뒤 구분선 '=====근거=====' 아래 6줄 이내로 핵심 논리·수치를 적어라."
)

def _draft_advise(ctx, my_pool):
    """Claude 호출 → 추천 텍스트. 실패하면 None(무해하게 조용히 스킵).
       [v82.33] 호스트(claude_key.txt) = 로컬 직접 호출(무료·캐시). 구독자(구독 토큰) = 봇 프록시(사장님 키)."""
    key = load_claude_key()
    tok = _coach_token()
    if not key and not tok: return None
    is_ban = ctx.get("mode") == "ban"
    _pk = ctx.get("pos") if ctx.get("pos_known") else ""
    if _pk and my_pool and len(my_pool[0]) >= 4:
        # [2026-09-09] 포지션 확정 → '이 포지션 전적' / '다른 라인 전적'을 갈라 싼다(서폿 장인이 정글 간 판 방지)
        _pin = [x for x in my_pool if x[3] > 0]; _pout = [x for x in my_pool if x[3] <= 0]
        pool_txt = (f"(★{_pk} 전적 — 지금 자리와 같은 라인. 여기서 우선 고른다)\n"
                    + ("\n".join(f"- {c}: {_pk} {pg}판 · 통산 {g}판 {round(w/g*100) if g else 0}%" for c, g, w, pg in _pin)
                       or f"- (내전 {_pk} 기록 없음 — 프로 통계·일반 지식으로 {_pk} 챔프를 추천하라)")
                    + (f"\n(다른 라인 전적 — {_pk}(으)로도 실제 통용되는 챔프일 때만 참고, 아니면 추천 금지)\n"
                       + "\n".join(f"- {c}: {g}판 {round(w/g*100) if g else 0}% [{_pk} 0판]" for c, g, w, pg in _pout[:8])
                       if _pout else ""))
    else:
        pool_txt = "\n".join(f"- {c}: {g}판 {round(w/g*100) if g else 0}%" for c, g, w, *_x in my_pool) or "(내전 기록 없음)"
    if not is_ban and not ctx.get("pos_known"):
        pool_txt += ("\n★내 포지션이 미확정이다. **내 전적이 어느 라인에 몰려 있는지로 내 포지션을 추측하지 마라**"
                     " — 라인별로 후보를 나눠 제시하거나, 미확정임을 첫 줄에 밝혀라.")
    # [v81.77] 라인 매치업을 최상단에 명시 — '사일러스 상대 알리스타' 같은 상성 무시 방지의 핵심
    _lane = ctx.get("lane_enemy") or ""
    # [v82.34] 픽은 '누가 골랐는지'까지 붙여 제시 — 포지션 환각(예: 근거 없이 '서폿 럭스' 단정) 방지
    _ed = [x for x in (ctx.get("enemy_desc") or []) if x]
    _ad = [x for x in (ctx.get("ally_desc") or []) if x]
    _enemy_txt = ("\n" + "\n".join(f"  · {x}" for x in _ed)) if _ed else "아직 없음"
    _ally_txt = ("\n" + "\n".join(f"  · {x}" for x in _ad)) if _ad else "아직 없음"
    _n_e, _n_a = len(_ed), len(_ad) + 1   # 우리 팀은 나 포함
    _phase_txt = (f"\n[밴픽 진행도] 상대 확정 {_n_e}/5명 · 우리 확정 {_n_a}/5명"
                  + ("  ※ 아직 5명이 다 안 나왔다 — 어떤 픽의 포지션도 단정하지 마라."
                     if (_n_e < 5 or _n_a < 5) else ""))
    # 🧠 [v82.29] 내전 특화 블록 — 이 클랜에서만 참인 사실(일반 LoL 지식으로는 절대 알 수 없음)
    _ca = "\n".join(ctx.get("clan_ally") or [])
    _ce = "\n".join(ctx.get("clan_enemy") or [])
    _syn = "\n".join(ctx.get("syn") or [])
    _h2h = ctx.get("h2h") or ""
    clan_blk = ""
    if _ce: clan_blk += f"\n\n[★상대 팀원들의 내전 챔프폭 — 이들이 실제로 뽑을 확률이 높은 챔프]\n{_ce}"
    if _ca: clan_blk += f"\n\n[우리 팀원들의 내전 챔프폭 — 함께 굴러갈 조합 판단용]\n{_ca}"
    if _h2h: clan_blk += f"\n\n[내 라인 상대와의 통산 맞대결] {_h2h}"
    if _syn: clan_blk += f"\n\n[동료와의 통산 합(참고용·표본 작음)]\n{_syn}"
    # 🚫 [v82.44 사장님 제보] 밴 모드 전용 클랜 블록 — **아군 챔프폭 제외**.
    #   상대 식별이 안 된 판에서 아군 챔프폭이 유일한 데이터가 되면 모델이 '장인 저격'을
    #   아군 풀에 적용해 우리 픽(뽀삐·렐)을 밴하라고 하던 실사고(7/24 22:51) 차단.
    clan_blk_ban = ""
    if _ce:
        # 🧬 [2026-11-27] 밴 모드의 이 줄은 챔프 목록이 아니라 '누가 어느 자리인가'만 담는다 — 챔프폭은 위에서
        #   점유·포지션까지 붙여 한 번만 싣는다(같은 목록 두 번 주입 금지).
        clan_blk_ban += f"\n\n[★상대 팀원 현황 — 이번 판 포지션·내전 표본(챔프폭은 위 '상대 팀 선수들이 잘 다루는 챔피언')]\n{_ce}"
    # 🎯 [v82.32] 견제 압력 — 승률·판수가 못 잡는 신호. 클랜이 "그 사람이 있을 때만" 밴해온 픽 = 집단이 검증한 위협.
    _bp = ctx.get("bp") or []
    _bp_blk = ""
    if _bp:
        _bp_blk = ("\n\n[★★견제 압력 — 클랜이 실제로 밴해온 챔프(가장 강력한 근거)]\n"
                   + "\n".join(_bp)
                   + "\n※ +N%p = 그 선수가 있을 때 상대팀이 이 챔프를 밴한 비율이 평소보다 N%p 높다는 뜻(집단 검증 신호).")
    # 🎯 [2026-11-27 지시 1️⃣] 사전 스코어링 보드 — 등장확률×위협도를 파이썬이 이미 계산했다. 모델은 이유만 붙인다.
    _board = ctx.get("ban_board") or []
    _board_blk = ""
    if is_ban and _board:
        _board_blk = ("\n\n[🎯 사전 스코어링 — 등장확률×위협도 상위(파이썬 계산). **이 순서가 곧 답이다**]\n"
                      + "\n".join(_board)
                      + "\n※ 등장 = 이번 판에 그 챔프가 나올 확률(최근성 가중 점유율 · 미확정 포지션 확률 반영)."
                      "\n   위협 = 승률(수축)·숙련(판수)·견제압력·퀴즈·우리 팀이 약했던 정도를 합친 값."
                      "\n★여기 없는 챔프를 새로 만들지 말고, 순서를 임의로 바꾸지 마라. 데이터와 정면으로 어긋날 때만"
                      "\n  5번째 줄까지 바꿔 쓸 수 있고, 그때도 이유를 한 단어로 밝혀라.")
    # 🧩 [2026-11-27 지시 4️⃣] 조합 결핍 블록 — 픽 모드에서만(밴은 상대 조합을 자르는 판단이라 별개)
    _cb = ctx.get("comp") or []
    _comp_blk = ""
    if not is_ban and _cb:
        _comp_blk = ("\n\n[🧩 조합 결핍 — 확정 픽 태그를 파이썬이 세서 계산(AD/AP·앞라인·하드CC·이니시·포킹)]\n"
                     + "\n".join(_cb)
                     + "\n※ 같은 값의 후보면 **우리 결핍을 메우는 쪽**을 올려라. 미등록 챔프는 중립(없음으로 단정 금지).")
    # 🚫 [v82.41 → v83.95] 노밴 선언 — 로비 채팅에서 감지된 '밴 금지 약속' 챔피언
    #   [2026-12-01 사장님 제보] "노밴을 인지하고 있는데도 밴추천에 노밴이 뜬다" — 금지 문장이 프롬프트에만
    #   있었고 사전 스코어링 보드에는 그대로 올라가 있었다(보드가 '이 순서가 곧 답'이라 모델이 보드를 따름).
    #   이제 후보 스코어링에서 아예 빠지고(_nb_excluded), 대신 노밴 챔프와 함께 나오면 위협적인 시너지 챔프가 올라온다.
    #   ⚠️ [v83.95 2026-12-02 사장님] "1페이즈까지만 밴해" — 1페이즈만 빠지고, 2페이즈는 밴 가능이라 정상 후보로 올린다.
    _nb = ctx.get("noban") or []
    _nb_ex = bool(ctx.get("noban_excluded"))      # 이번 밴 페이즈에서 노밴 챔프를 후보에서 뺐나(1페이즈만)
    _nb_syn = ctx.get("noban_syn") or []          # 🤝 노밴 챔프와 같이 나오면 위협적인 시너지 챔프
    _nb_blk = ""
    if _nb and is_ban:
        _nb_blk = _noban_ban_block(_nb, _nb_ex, _nb_syn)
    elif _nb:
        _nb_blk = ("\n\n[🚫 노밴 선언 — 클랜 룰로 1페이즈 밴을 참은 챔피언(로비 채팅 감지)]\n"
                   + "\n".join(f"- {c}" for c in _nb)
                   + "\n※ 이 챔피언은 밴으로 막을 수 없다 — 상대가 실제로 꺼낼 확률이 높은 픽이다. 상성·조합 예측에 반영하라.\n"
                     "   선언했다고 반드시 플레이하는 건 아니다(안 하는 경우도 많음) — 조합 예측을 이 픽 하나에 걸지 마라.")
    # 🎯 [v82.40] 선픽 안전 블록 — 상대 무관 안정성(A) + 이 상대 특정(B)
    _sg = ctx.get("safe_gen") or ""
    _so = ctx.get("safe_opp") or ""
    _safe_blk = ""
    if _sg or _so:
        _safe_blk = "\n\n[🎯 내 챔프 숙련도 — '이 사람이 이 챔프로 실제로 잘했는가'(카운터당한 판 유무)]"
        if _sg: _safe_blk += ("\n(A) 여러 상대를 겪고도 유독 진 매치업이 없던 내 챔프\n" + _sg)
        if _so: _safe_blk += ("\n(B) 이번 상대가 뽑을 법한 챔프 상대 내 실적\n" + _so)
        _safe_blk += ("\n※★'숙련도'일 뿐 '선픽 안전'이 아니다 — 선픽 여부는 라인전 특성(사거리·안전한 파밍·하드카운터 유무)으로\n"
                      "   판단하고, [라인 N판]이 지금 내 포지션과 다르면(⚠️) 그 숙련을 그대로 믿지 마라.")
    # 📊 [v82.40] 저티어 오프롤 성과픽(P4 실측 근거) — 내가 2·3티어일 때만 주입(그 외엔 무관한 정보)
    _loff_blk = ""
    _mt3 = str(ctx.get("my_tier") or "")
    if _mt3[:1] in ("2", "3"):
        _lg = ctx.get("loff_good") or ""; _lb = ctx.get("loff_bad") or ""
        if _lg or _lb:
            _loff_blk = "\n\n[📊 클랜 실측 — 저티어가 오프롤로도 성과 낸 픽(P4 근거·반분검증 통과분)]"
            if _lg: _loff_blk += "\n성과: " + _lg
            if _lb: _loff_blk += "\n함정: " + _lb
            _loff_blk += "\n※ 내가 저티어로 오프롤/애매한 배정일 때 참고 가중. 표본 8~30판이라 단독 근거 금지."
    # ⚔️ [v82.35] 라인 매치업 실적 — 표본이 작으니 '동점일 때 가르는 근거'로만 쓰라고 못박는다.
    _mu = ctx.get("mu") or []
    _wk = ctx.get("weak") or []
    _mu_blk = ""
    if _mu:
        _mu_blk = ("\n\n[⚔️ 내 챔프폭 × 이 라인 상대 — 클랜 내전 실적]\n" + "\n".join(_mu)
                   + "\n※ 4~10판 표본이고 '팀의 승패'다(팀 티어차가 승률을 크게 흔든다) — 동급 후보를 가를 때만, 판수와 함께 써라.")
    _wk_blk = ""
    if _wk:
        _wk_blk = ("\n\n[⚔️ 우리 팀이 실제로 약했던 상대 픽 — 유력 밴 후보]\n" + "\n".join(_wk)
                   + "\n※ 표본 4~10판이고 '팀의 승패'다 — 상대가 실제로 뽑을 픽일 때만, 판수와 함께 쓰라.")
    # 📈 조합 승률 통계 블록(프로경기, lol-draft-game.com) — 미로드·실패 시 빈 문자열(기능 무시)
    _ldg_blk = ""
    try:
        _ally_ch8 = [str(_c8) for _c8, _x8 in (ctx.get("ally") or [])]
        if is_ban:
            _ep_ch = []
            for _h8, _cs8 in (ctx.get("enemy_pools") or []):
                for _s8 in (_cs8 or [])[:6]:
                    _ep_ch.append(str(_s8).split("(")[0].strip())
            _ll = _ldg_ban_lines(_ep_ch, _ally_ch8)
            if _ll:
                _ldg_blk = ("\n\n[프로경기 통계(2019~26, 약 8만 판) — 상대 후보 챔프의 밴 위협도. 참고 신호로만]\n"
                            + "\n".join(_ll))
            _cl = _clanstat_ban_lines(_ep_ch)
            if _cl:
                _ldg_blk += ("\n\n[클랜 내전 실측(약 1,100판) — 상대 후보 챔프가 잡혔을 때 우리 내전 승률(수축 보정). 팀 승패 기반이라 참고만]\n"
                             + "\n".join(_cl))
        else:
            # [v83.32] lane_enemy는 "챔프 (포지션)" 형식 — 챔프명만 넘겨야 프로/내전 매치업 표가 매칭된다.
            _lane_c = (_lane or "").split(" (")[0].strip()
            _ll = _ldg_pick_lines(ctx.get("pos"), _lane_c, _ally_ch8)
            if _ll:
                _ldg_blk = ("\n\n[프로경기 통계(2019~26, 약 8만 판) — 이 매치업 고승률픽 상위. 아래 '내가 다뤄본 챔피언'과 교차해 참고]\n"
                            + "\n".join(_ll))
            _cl = _clanstat_pick_lines(ctx.get("pos"), _lane_c, _ally_ch8)
            if _cl:
                _ldg_blk += ("\n\n[클랜 내전 실측(약 1,100판) — 같은 매치업·조합이 실제로 이긴 기록(수축 보정). 팀 승패 기반이라 단정 금지, 교차 참고]\n"
                             + "\n".join(_cl))
            # 💡 [v83.32 사장님 지시] 맞라이너 미확정 → 후보별 분기 추천. 상대의 미배정 픽(예: 룰루·뽀삐·
            #   모르가나)은 전부 내 라인으로 올 수 있으므로, 후보마다 매치업 표를 따로 실어
            #   "룰루면 →○ / 뽀삐면 →○ / 모르가나면 →○" 형태의 분기 답을 강제한다.
            _cands = ctx.get("lane_cands") or []
            if not _lane_c and _cands:
                _pos_k = ctx.get("pos") or ""
                _cand_blk = ("\n\n[★★내 라인 상대 후보 — 포지션 미확정: 절대 하나로 단정 금지]\n"
                             + f"상대 픽 중 {'·'.join(c for c, _ in _cands)} 는 전부 내 라인({_pos_k})으로 올 수 있다.\n"
                             + "\n".join(f"  · {c} — {w}" for c, w in _cands))
                _rest = ctx.get("lane_cands_rest") or []
                if _rest: _cand_blk += f"\n  · (그 외 {', '.join(_rest)} 도 배제 불가)"
                _cand_blk += ("\n→ ★최종 요약은 반드시 후보별 분기로 써라: "
                              + " / ".join(f"\"{c}가 맞라인이면 → (픽)\"" for c, _ in _cands) + ".\n"
                              "   모든 후보에게 두루 무난한 픽이 있으면 그것을 첫 줄에 '공통 안전픽'으로 먼저 올려라.\n"
                              "   특정 후보를 '얘가 맞라인일 것'이라고 단정한 추천은 그 판 전체를 무의미하게 만든다.")
                for _c0, _w0 in _cands:
                    _l0 = _ldg_pick_lines(_pos_k, _c0, _ally_ch8)[:5]
                    if _l0: _cand_blk += f"\n▸ {_c0}가 맞라인일 때 프로 고승률픽:\n" + "\n".join("  " + x for x in _l0)
                    _c0l = _clanstat_pick_lines(_pos_k, _c0, [])[:4]
                    if _c0l: _cand_blk += f"\n▸ {_c0} 상대 내전 실측:\n" + "\n".join("  " + x for x in _c0l)
                _ldg_blk += _cand_blk
    except Exception as _le:
        print(f"[ldg] 블록 생성 실패(무시): {_le}", flush=True)
    if is_ban:
        # 밴 모드 [v82.39 설계B]: '내 밴'이 아니라 '우리 팀이 밴할 것'을 페이즈별로 통째 추천(5명이 상의해 밴).
        _bphase = int(ctx.get("ban_phase") or 1)
        _opp = ctx.get("enemy_pools") or []
        if not any(champs for _n, champs in _opp):     # [2026-07-29] 왜 '상대 전적 없음'이 됐는지 로그로 구분
            print(f"[ghost] 상대 전적 없음으로 추천 — 상대 {len(_opp)}명 인식, 내전 기록 붙은 인원 0", flush=True)
        opp_txt = "\n".join(
            f"- {nm or '상대'}: " + ", ".join(champs)   # [v82.45] champs = 포지션 병기된 문자열 목록
            for nm, champs in _opp if champs) or ("(상대 전적 정보 없음 — ★저격 밴이 불가능하다.\n"
                                                  " 이 경우 [클랜 내전 챔피언 메타]와 우리 팀 데이터만으로 추천하고,\n"
                                                  " 맨 앞줄에 '상대 데이터 없음 — 클랜 내전 통계만으로 판단'이라고 반드시 밝혀라.\n"
                                                  " 솔랭 메타·티어리스트를 근거로 지어내지 마라)")
        # 🗳️ 상대별 밴픽 퀴즈 표는 ctx["quiz"](아래 블록)로만 넣는다 — [2026-09-08] 같은 표를 두 번 넣던 중복 제거.
        _ef = ctx.get("enemy_filled_pos") or []
        _eo = ctx.get("enemy_open_pos") or []
        if _ef:
            opp_txt += ("\n\n[상대 자리 현황] 이미 채워짐: " + ", ".join(_ef)
                        + " / 아직 빈 자리: " + (", ".join(_eo) if _eo else "없음")
                        + "\n★★밴 후보는 **빈 자리에 나올 픽**만 올려라. 이미 채워진 자리(예: 상대 서폿 확정)의\n"
                          "  챔프를 밴하는 것은 아무것도 막지 못하는 낭비다 — 절대 추천하지 마라.\n"
                          "★그 자리에 누가 갈지는 [상대 팀원들의 내전 챔프폭]의 '[이번 판 포지션]' 표기로 확정하라.\n"
                          "  포지션이 남은 사람의, 그 포지션 전적이 있는 챔프만 저격 대상이다.\n"
                          "★이미 챔피언을 확정한 상대 선수는 [상대 팀원들의 내전 챔프폭]에서 아예 빠져 있다.\n"
                          "  거기 없는 사람의 장인챔을 기억으로 되살려 밴 후보에 올리지 마라 — 그 사람은 이미 픽이 끝났다.")
        if _bphase == 1:
            _task = ("★**1페이즈 밴**. ① 우리 팀 밴 후보 **5개** 우선순위로(챔피언 자체가 위험한 것: 현 패치 OP·상대\n"
                     "장인·견제압력). ② 픽 방향 **딱 한 줄**(단정 금지). 전체 출력 극도로 짧게 — 근거는 판수%·핵심 단어만.")
        else:
            _picked = ctx.get("already_picked")
            _task = ("★**2페이즈 밴**. ① 우리 팀 밴 후보 **5개** 우선순위로(우리 윈컨을 깨는 카운터·상대 조합 마지막 퍼즐).\n"
                     + ("② 나는 이미 픽함 — 밴만."
                        if _picked else
                        "② 나는 후픽 — 이 밴과 동시에 내 픽 후보 **1~2개, 각 한 줄**(챔프 — 20자 근거).")
                     + " 전체 출력 극도로 짧게.")
        user_txt = (
            f"{_task}\n\n"
            f"[내 포지션] {ctx['pos']}\n"
            f"[우리 팀 확정 픽] {_ally_txt}\n"
            f"[상대 팀 확정 픽] {_enemy_txt}\n"
            f"[이미 밴된 챔피언] {', '.join(ctx['bans']) or '없음'}"
            f"{_phase_txt}\n"
            + (f"\n[내가 다뤄본 챔피언(내전 기록)]\n{pool_txt}\n" + _safe_blk + "\n" if _bphase == 2 and not ctx.get('already_picked') else "")
            + f"\n[상대 팀 선수들이 잘 다루는 챔피언(클랜 내전 전적)]\n{opp_txt}"
            + _nb_blk
            + _board_blk    # 🎯 [2026-11-27] 사전 스코어링(등장확률×위협도) — 밴 답의 뼈대
            + _bp_blk
            + _wk_blk
            + clan_blk_ban   # [v82.44] 밴 모드엔 아군 챔프폭 미주입(아군 픽 밴 추천 사고 방지)
            + ((chr(10) + chr(10) + "[🗳️ 클랜 밴픽퀴즈 표 — 클랜원들이 '이 상대에게 밴할 챔프'로 직접 적어낸 집단 판단]" + chr(10)
                + chr(10).join(ctx.get("quiz") or [])
                + chr(10) + "★같은 상대를 두고 여러 명이 적어낸 답이다. 동급 후보면 표 많은 쪽을 우선하고 이유에 '퀴즈 N표'를 밝혀라."
                + chr(10) + "  적중 = 그 답이 실제로 상대가 꺼낸 픽이었던 횟수. 표 3개 미만은 참고만. 따옴표 안은 적어낸 이유다.") if ctx.get("quiz") else "")
            + _ldg_blk
        )
    else:
        _mt2 = ctx.get("my_tier")
        user_txt = (
            f"[내 포지션] {ctx['pos']}" + (" (★확정 — 이 포지션의 챔프만 추천)" if ctx.get("pos_known") else " (미확정)")
            + (f" · 내 내부티어 {_mt2}티어(0=최상위)" if _mt2 not in (None, "") else "") + "\n"
            f"[★내 라인 상대] {_lane or '아직 확정 안 됨'}\n"
            f"[우리 팀 확정 픽] {_ally_txt}\n"
            f"[상대 팀 확정 픽] {_enemy_txt}\n"
            f"[이미 밴된 챔피언] {', '.join(ctx['bans']) or '없음'}"
            f"{_phase_txt}\n\n"
            f"[내가 다뤄본 챔피언(내전 기록)]\n{pool_txt}"
            + _comp_blk
            + _nb_blk
            + _safe_blk
            + _loff_blk
            + _mu_blk
            + clan_blk
            + _quiz_pick_blk(ctx.get("pos"))   # 🗳️ [2026-09-08] 이 자리에서 클랜원들이 뽑겠다고 적어낸 챔프(픽 퀴즈)
            + _ldg_blk
        )
    # 시스템 프롬프트(코칭 규칙 + 현 패치 메타 + 클랜 메타) — 호스트·구독자 공통
    # [2026-07-29 사장님 지시] 솔랭 티어리스트(메타 챔프) 주입 제거 — 판단 근거를 클랜 데이터로만 좁힌다.
    #   일반론은 클랜원 누구나 아는 얘기라 조언의 값이 없었고, 근거 없는 단정의 출처이기도 했다.
    system_text = ((_DRAFT_BAN_RULES if is_ban else _DRAFT_RULES)
                   + "\n\n[클랜 내전 챔피언 메타(판수순)]\n" + _clan_meta_lines())
    if is_ban:
        # 🗳️ [2026-09-08 사장님 지시 '쌓인 데이터 갱신'] 상대 무관 챔피언 단위 퀴즈 집계(QUIZ_CHAMP) — 하루 3번 바뀌는
        #    정도라 고정 파트(캐시)에 둔다. 상대 데이터가 없는 판(실측 다수)에서 '클랜 데이터 없음' 대신 쓸 근거.
        _qc = _quiz_champ_lines()
        if _qc: system_text += "\n\n[🗳️ 클랜 밴픽퀴즈 집계 — 상대 무관, 클랜원들이 '자르겠다'고 적어낸 챔프(표 많은 순)]\n" + _qc
    # 🌐 [v82.33] 구독자(로컬 키 없음) → 봇 프록시로 호출(사장님 키는 서버에만, 유출 방지)
    if not key:
        return _draft_advise_via_proxy(tok, system_text, user_txt, ctx.get("me"))
    # 🏠 호스트(claude_key.txt) → 로컬 직접 호출(무료·프롬프트 캐시)
    try:
        import anthropic
    except Exception:
        print("[draft] anthropic 패키지 없음 — 스해분PRO 비활성", flush=True)
        return "⚠️ 스해분PRO: 프로그램 구성요소 누락(재설치 필요)"
    try:
        cl = anthropic.Anthropic(api_key=key, timeout=14.0, max_retries=1)
        # ⚡ [2026-08-12 사장님 제보 '추천 뜨는 게 너무 느리다'] 스트리밍으로 바꾼다.
        #   예전엔 550토큰을 다 만든 뒤에야 화면에 떴다. 출력의 뒷부분은 접혀 있는 '근거' 6줄이라
        #   정작 급한 요약 3줄까지 그것을 기다렸다. 이제 도착하는 대로 뿌리고, 요약이 끝나는
        #   구분줄(=====근거=====)이 오면 그 시점에 이미 볼 것은 다 보인다.
        _hdr = ("🚫 %s페이즈 밴 추천" % ctx.get("ban_phase") if is_ban else "🧠 AI 픽 추천")
        buf = []
        with cl.messages.stream(
                model=DRAFT_MODEL,
                max_tokens=550,   # [v82.40] 요약(짧게) + 접힌 근거 6줄 — 시인성과 신뢰도 동시 확보
                **_DRAFT_XTRA,
                system=[{"type": "text", "text": system_text,
                         "cache_control": {"type": "ephemeral"}}],   # 고정 파트 → 캐시(2회차부터 1/10 가격)
                messages=[{"role": "user", "content": user_txt}],
        ) as st:
            _last = 0.0
            for piece in st.text_stream:
                buf.append(piece)
                _now = time.time()
                if _now - _last < 0.12: continue     # 매 토큰마다 다시 그리면 GUI 가 버벅인다
                _last = _now
                _partial = "".join(buf)
                _sum = _partial.split(_REASON_SEP)[0].rstrip()
                if not _sum: continue
                with gui_lock:
                    gui_data["draft_advice"] = f"{_hdr}\n{_sum}"
                    gui_data["draft_advice_ts"] = time.time()
            resp = st.get_final_message()
        if getattr(resp, "stop_reason", "") == "refusal": return None
        txt = "".join(b.text for b in resp.content if b.type == "text").strip()
        try:
            u = resp.usage
            print(f"[draft] 추천 완료 (in={u.input_tokens} cache_read={getattr(u,'cache_read_input_tokens',0)} out={u.output_tokens})", flush=True)
        except Exception: pass
        return txt or None
    except Exception as e:
        # [v81.75] 조용한 실패 금지 — 원인을 오버레이에 그대로 띄워 사장님이 바로 진단하게
        _m = str(e); _t = type(e).__name__
        print(f"[draft] 호출 실패: {_t} {_m[:200]}", flush=True)
        if "authentication" in _m.lower() or "401" in _m or "invalid x-api-key" in _m.lower():
            return "⚠️ 스해분PRO: API 키가 잘못됐어요\n(키를 다시 발급받아 claude_key.txt에 붙여넣어 주세요)"
        if "credit" in _m.lower() or "billing" in _m.lower() or "quota" in _m.lower():
            return "⚠️ 스해분PRO: 크레딧이 부족해요\n(console.anthropic.com → Billing에서 충전해 주세요)"
        if "timeout" in _m.lower() or "timed out" in _m.lower():
            return "⚠️ 스해분PRO: 응답이 늦어 이번 픽은 건너뛰었어요"
        return f"⚠️ 스해분PRO 오류: {_t}\n{_m[:120]}"

_COACH_PROXY_URL = "https://hth3thmujs.apps.bot-hosting.cloud/draft-coach"   # 봇 프록시(INVITE_BRIDGE와 동일 노드)
def _coach_token():
    """구독자 토큰 — config.json에 저장(설정 UI에서 입력). 없으면 None."""
    try:
        t = str(APP_CONFIG.get("coach_token", "") or "").strip()
        return t or None
    except Exception:
        return None

def _draft_advise_via_proxy(token, system_text, user_txt, who=""):
    """구독자용 — 봇 프록시에 밴픽 컨텍스트 전송(사장님 키로 대신 호출). 키는 이 PC에 절대 안 옴.
       who = 내 라이엇 계정 식별자 → 서버가 토큰-계정 결속(토큰 공유 차단)에 사용."""
    try:
        r = requests.post(_COACH_PROXY_URL, json={
            "token": token, "model": DRAFT_MODEL, "max_tokens": 550,
            "who": str(who or ""), "system": system_text, "user": user_txt}, timeout=20)
        j = r.json() if r.content else {}
        if j.get("text"): return str(j["text"]).strip() or None
        code = str(j.get("code") or "")
        if code == "empty":   # [2026-07-31] 서버가 빈 응답을 받은 경우 — 재시도하면 대개 나온다
            return "⚠️ 스해분PRO: 잠시 후 다시 시도해 주세요"
        if code == "quota":   # [v82.34] 사용량 한도 — 서버가 보낸 안내를 그대로 표시
            return "⏳ 스해분PRO\n" + str(j.get("error") or "사용량 한도에 도달했어요")
        if code == "shared":  # [v82.34] 토큰이 다른 계정에서 사용 중
            return "🔐 스해분PRO\n" + str(j.get("error") or "이 토큰은 다른 계정에서 쓰이고 있어요")
        if code in ("no_token", "expired"):
            return "⚠️ 스해분PRO 구독이 만료됐거나 토큰이 올바르지 않아요\n디스코드에서 /구독 으로 확인해 주세요"
        if code == "no_key":
            return "⚠️ 스해분PRO: 서버 설정이 아직 안 됐어요(맛장유 문의)"
        return "⚠️ 스해분PRO: 잠시 후 다시 시도해 주세요"
    except Exception as e:
        print(f"[draft] 프록시 호출 실패: {e}", flush=True)
        return "⚠️ 스해분PRO: 서버 연결 실패(인터넷 확인)"

_BANS_SHOWN = [None]   # 🚫 [v81.77] 10밴 아이콘 재렌더 캐시(매초 이미지 재생성 방지)
_DRAFT_OVL = {"win": None, "lbl": None, "shown": "", "expanded": False, "btn_more": None, "dock_rect": None,
              "gid": "", "pos": ""}
# 🧭 [2026-09-09 사장님 제보] 이 판 내 포지션 수동 지정 — {"gid": 게임식별자, "pos": "정글"}. 카드의 포지션 칩으로 설정.
_COACH_POS = {"gid": "", "pos": ""}
_COACH_POS_LIST = ("탑", "정글", "미드", "원딜", "서폿")
_LOLPS_POS_GID = [""]     # 🛡️ 마지막으로 본 밴픽 세션 식별자 — 수동 포지션을 판 단위로 유지


def _coach_manual_pos(s_json=None):
    """사람이 포지션 칩으로 직접 찍은 **이번 밴픽**의 포지션('미드' 등). 없으면 ''.

    라인 자동 인식이 비는 내전에서도 빌드 카드가 엉망인 주 라인을 보여주지 않게, 수동 지정을 먼저 쓴다.
    단, 지난 판에 찍은 포지션이 다음 판까지 따라오지 않게 세션(gameId)이 바뀌면 버린다.
    """
    try:
        gid = str((s_json or {}).get("gameId") or "") or f"t{int(time.time() // 600)}"
    except Exception:
        gid = ""
    try:
        if gid and _LOLPS_POS_GID[0] != gid:
            _LOLPS_POS_GID[0] = gid
            _COACH_POS["pos"] = ""
            _COACH_POS["gid"] = ""
    except Exception:
        pass
    try:
        return str(_COACH_POS.get("pos") or "")
    except Exception:
        return ""


def _coach_set_pos(pos):
    """카드 포지션 칩 클릭 → 이 판의 내 포지션 확정. 픽 서명(포지션 포함)을 풀어 다음 폴링에서 재추천."""
    try:
        _COACH_POS["gid"] = str(_DRAFT_OVL.get("gid") or ""); _COACH_POS["pos"] = pos
        _DRAFT_OVL["pos"] = pos
        for _k in [k for k in list(_DRAFT_SEEN) if "|pick|" in k]:
            _DRAFT_SEEN.discard(_k); _DRAFT_TRY_TS.pop(_k, None)
        _DRAFT_POOL_CACHE.clear()
        print(f"[coach] 내 포지션 수동 지정 → {pos} (게임 {_COACH_POS['gid'] or '?'})", flush=True)
        _r = _DRAFT_OVL.get("_render")
        if _r: _r()
    except Exception as e:
        print(f"[coach] 포지션 지정 실패: {type(e).__name__} {e}", flush=True)

def _lol_client_rect():
    """🧲 롤 클라이언트(LeagueClientUx, 클래스 RCLIENT) 창 좌표. 없거나 최소화면 None."""
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        hwnd = u.FindWindowW("RCLIENT", None) or u.FindWindowW(None, "League of Legends")
        if not hwnd or not u.IsWindowVisible(hwnd) or u.IsIconic(hwnd): return None
        r = wintypes.RECT()
        if not u.GetWindowRect(hwnd, ctypes.byref(r)): return None
        if (r.right - r.left) < 400 or (r.bottom - r.top) < 300: return None
        return (int(r.left), int(r.top), int(r.right), int(r.bottom))
    except Exception:
        return None

def _virtual_screen(w):
    """모든 모니터를 합친 가상 데스크톱 영역 (x, y, 폭, 높이).
       winfo_screenwidth() 는 **주 모니터**만 알려준다 — 롤을 보조 모니터에 띄워 두면
       클라 좌표(가상 데스크톱 기준, 음수일 수도 있다)와 어긋나 오버레이가 엉뚱한 데로 끌려간다."""
    try:
        import ctypes
        g = ctypes.windll.user32.GetSystemMetrics
        vx, vy, vw, vh = g(76), g(77), g(78), g(79)      # SM_(XY|CXCY)VIRTUALSCREEN
        if vw > 0 and vh > 0: return (int(vx), int(vy), int(vw), int(vh))
    except Exception: pass
    return (0, 0, w.winfo_screenwidth(), w.winfo_screenheight())

def _ovl_clamp(w, x, y):
    """창이 화면 밖으로 완전히 나가지 않게 가상 데스크톱 안으로 물린다."""
    vx, vy, vw, vh = _virtual_screen(w)
    ow = max(w.winfo_width(), DRAFT_OVL_WRAP + 60)
    oh = max(w.winfo_height(), 200)
    return (max(vx, min(int(x), vx + vw - ow - 5)),
            max(vy, min(int(y), vy + vh - oh - 5)))

def _dock_overlay(w):
    """🧲 [2026-07-25 사장님 지시] 오버레이를 롤 클라 우측에 자석처럼 부착.

    🐛 [2026-09-16 사장님 제보 "이상한 위치로 고정되어 있고 옮겨지지가 않는다"]
       손으로 끌면 dock_rect 에 "manual" 을 적어 뒀지만, 바로 다음 tick 의
       `rect == dock_rect` 비교에 "manual" 은 당연히 걸리지 않아 그 자리에서
       다시 도킹 좌표로 되돌려 놨다. 끄는 동안 창이 사용자와 싸우는 셈이라
       사실상 못 옮겼다. 이제 **한 번이라도 손으로 옮기면 그 뒤로는 건드리지 않는다.**
    """
    try:
        if _DRAFT_OVL.get("manual"): return               # 사람이 정한 자리가 언제나 이긴다
        rect = _lol_client_rect()
        if rect is None:
            if _DRAFT_OVL.get("dock_rect") is None:       # 최초 1회만 기본 위치
                _DRAFT_OVL["dock_rect"] = "fallback"
                vx, vy, vw, vh = _virtual_screen(w)
                w.geometry("+%d+%d" % _ovl_clamp(w, vx + vw - (DRAFT_OVL_WRAP + 130), vy + 90))
            return
        if rect == _DRAFT_OVL.get("dock_rect"): return     # 클라 안 움직임 → 그대로
        _DRAFT_OVL["dock_rect"] = rect
        vx, vy, vw, vh = _virtual_screen(w)
        ow = max(w.winfo_width(), DRAFT_OVL_WRAP + 60)
        x = rect[2] + 6                                    # 클라 오른쪽 모서리 +6px
        if x + ow > vx + vw: x = rect[0] - ow - 6          # 안 들어가면 클라 왼쪽에 붙인다
        w.geometry("+%d+%d" % _ovl_clamp(w, x, rect[1] + 60))   # 양쪽 다 안 되면 화면 끝에 겹친다
    except Exception: pass
# 💝 후원 계좌 — squad.gg 스해분PRO 소개 페이지(coach.html)에 이미 공개된 것과 같은 계좌.
#   바뀌면 여기 세 줄만 고치면 된다(설정 파일로 덮어쓸 수도 있게 load_config 값을 우선한다).
DONATE_BANK, DONATE_ACCT, DONATE_NAME = "토스뱅크", "1000-2535-5662", "박상준"
# 🔆 오버레이 시인성 — 테두리 두께·색, 글자 줄바꿈 폭
DRAFT_OVL_BORDER = 3
DRAFT_OVL_EDGE = theme.GOLD       # 평소 테두리(금색)
DRAFT_OVL_FLASH = theme.LOSE      # 새 추천이 뜰 때 깜빡이는 색
DRAFT_OVL_WRAP = 520             # 380 → 520 (글자도 11 → 14pt)

_REASON_SEP = "=====근거====="   # [v82.40] AI 출력의 요약/근거 구분자 — 기본은 요약만 표시, 버튼으로 근거 펼침

def _cut_ban_lines(lines, dead=(), noban=()):
    """모델 응답 요약부의 'N. 챔프 — 이유' 줄에서 **밴할 수 없는 챔프**를 잘라낸다 — 파일 마지막 방어선.

    [v83.94 → v83.95] 사유가 늘었다: 이미 밴·픽된 챔프·아군 챔프(dead)에 더해 **노밴 챔프**(noban)도 밴 금지다.
    프롬프트·사전 스코어링·후처리 세 겹으로 막는다 — 어느 하나만 있으면 새는 경우가 있었다.
    ⚠️ 노밴 챔프는 1페이즈에만 걸린다 — 호출부가 2페이즈에는 noban=set()을 넘긴다(_noban_ban_excluded).
    표기차 흡수를 위해 이름은 tnorm 으로 비교한다('미스 포츈' = '미스포츈').
    반환 (남은 줄 목록, 잘린 챔프 목록). 줄 번호는 남은 줄에 1부터 다시 매긴다.
    """
    deadn = {tnorm(c) for c in (dead or ())}
    nbn = _noban_set(noban)
    keep, cut, n = [], [], 0
    for ln in (lines or []):
        m = re.match(r"\s*\d+\s*[.)]\s*(.+)", str(ln).strip())
        if m:
            nm = re.split(r"[—–\-:]", m.group(1), 1)[0].replace("*", "").replace("`", "").strip()
            if tnorm(nm) in deadn or tnorm(nm) in nbn:
                cut.append(nm)
                continue
            n += 1
            ln = re.sub(r"^(\s*)\d+(\s*[.)])", lambda mm: f"{mm.group(1)}{n}{mm.group(2)}", ln)
        keep.append(ln)
    return keep, cut


def _split_reason(txt):
    """AI 출력 → (요약, 근거). 구분자 없으면 전부 요약."""
    t = str(txt or "")
    if _REASON_SEP in t:
        a, b = t.split(_REASON_SEP, 1)
        return a.strip(), b.strip()
    return t.strip(), ""

def _draft_overlay_sync(root):
    """gui_data['draft_advice']를 항상-위 카드 오버레이에 반영. 추천 없으면 숨김. (GUI 스레드 전용)

    🎨 [2026-08-12 사장님 지시 '상업 프로그램급으로'] 회색 상자에 글자를 통째로 붓던 것을
       카드 UI 로 다시 만들었다. 구조를 살려서 그리면 같은 내용도 훨씬 빨리 읽힌다.
         · 프레임리스 + 둥근 모서리(투명색 트릭) · 모드별 강조색(밴=적, 픽=청)
         · 추천 줄을 파싱해 [순위 배지][챔피언 굵게][근거 흐리게] 3단으로 분리
         · 픽 방향(→)은 강조 박스, 경고(⚠️)는 호박색 줄로 따로
         · 제목줄을 잡고 끌어 옮길 수 있음(프레임리스라 OS 타이틀바가 없다)
    """
    with gui_lock:
        txt = str(gui_data.get("draft_advice", "") or "")
        ts = float(gui_data.get("draft_advice_ts", 0) or 0)
    if txt and ts and time.time() - ts > 90:   # 90초 지나면 자동 소멸(다음 밴픽 대비)
        txt = ""
        with gui_lock: gui_data["draft_advice"] = ""
    w = _DRAFT_OVL["win"]
    if not txt:
        if w is not None:
            try: w.withdraw()
            except Exception: pass
        _DRAFT_OVL["shown"] = ""
        return
    if w is None or not w.winfo_exists():
        _draft_build_card(root)
        w = _DRAFT_OVL["win"]
        try: _dock_overlay(w)
        except Exception: pass
    if _DRAFT_OVL["shown"] != txt:
        try:
            # ⚡ 스트리밍 중에는 같은 추천의 글자가 늘어나는 것뿐이다. 그때마다 창을 다시 끌어올리면
            #    초당 여러 번 깜빡이며 인게임 포커스를 흔든다 — 첫 줄(제목)이 바뀔 때만 '새 추천'으로 본다.
            _key = str(txt).split("\n", 1)[0]
            _fresh = (_key != _DRAFT_OVL.get("hdr"))
            _DRAFT_OVL["shown"] = txt
            if _fresh:
                _DRAFT_OVL["hdr"] = _key
                _DRAFT_OVL["expanded"] = False   # 새 추천은 항상 요약부터
            _DRAFT_OVL["_render"]()
            if _fresh:
                w.deiconify(); w.attributes("-topmost", True); w.lift()
                _draft_flash(w)                  # 🔆 강조색 링으로 시선 유도
        except Exception: pass
    try: _dock_overlay(w)   # 🧲 클라가 움직였으면 따라붙기(표시 중일 때만)
    except Exception: pass


# 🎨 카드 팔레트 — 다크 글래스 + 모드별 강조색
_OVC = {"magic": theme.CHROMA_KEY,        # 투명 처리용(둥근 모서리 바깥)
        "card": theme.BG, "surface": theme.BG_INPUT, "line": theme.LINE,
        "text": theme.TEXT, "sub": theme.TEXT_SUB, "dim": theme.TEXT_MUT,
        "ban": theme.LOSE, "pick": theme.ACCENT, "gold": theme.GOLD, "warn": theme.WARN}

def _rrect(cv, x1, y1, x2, y2, r, **kw):
    """캔버스 둥근 사각형 — Tk 에 기본 도형이 없어 직접 그린다."""
    pts = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2, x2-r, y2,
           x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return cv.create_polygon(pts, smooth=True, splinesteps=24, **kw)

_DRAFT_LINE_RE = re.compile(r"^\s*(\d+)\s*[.)]\s*(.+?)\s*(?:[—–]|(?<=\s)-)\s*(.*)$")


# 🖼 [2026-11-16 사장님 지시 「스해분PRO 팝업창에 챔피언 이름 대신 초상화로」] 추천 카드의 챔피언 이름 자리를 초상화로 그린다.
#   초상화 bytes 는 스펠 오버레이와 같은 캐시(_SPELL_IMG_RAW)·같은 내려받기(_spell_prefetch_img)를 쓴다. 아직 못 받았거나 못 받으면 예전처럼 이름 글자로 폴백.
_DRAFT_PORT_SZ = 46
_DRAFT_PORT_TK = {}          # 챔프 한글명 → PhotoImage (GUI 스레드에서만 생성)
_DRAFT_PORT_FETCHING = set()

def _draft_champ_key(name):
    """카드에 적힌 이름('아리', '*리 신*', '아리 (미드)') → 초상화 조회용 챔프 한글명."""
    t = re.sub(r"[*_`]", "", str(name or "")).strip()
    t = re.split(r"\s*[(\[（]", t, 1)[0].strip()
    return t

_DRAFT_PORT_FAIL = {}        # 챔프 한글명 → [실패 횟수, 마지막 실패 시각] — 한 번 못 받았다고 영영 글자로 두지 않는다
_DRAFT_PORT_RETRY_SEC = 20   # 실패 뒤 이만큼 지나면 다시 받아 본다
_DRAFT_PORT_MAX_TRY = 6      # 판 하나(밴픽 몇 분) 안에 충분히 다시 시도하되 무한 반복은 안 한다

def _draft_fetch_icon(kor):
    """PC 저장본 먼저(🖼 2026-12-07), 없으면 _draft_fetch_icon_net 으로 받아 저장한다."""
    return _icon_disk_fetch(kor, lambda: _draft_fetch_icon_net(kor))

def _draft_fetch_icon_net(kor):
    """초상화 bytes — ① 롤 클라이언트 로컬 에셋(인터넷 불필요·밴픽 중에도 빠름) ② Community Dragon ③ Data Dragon. 못 받으면 None.
       🐛 [2026-11-22 사장님 「비공개 선택에선 되는데 내전에서 99% 쓰는 토너먼트 드래프트에선 초상화가 안 나온다」] 예전엔 인터넷 두 주소를 3초씩만 두드리고
          한 번 실패하면 그 챔프는 프로그램을 끌 때까지 이름 글자로 고정이었다. 토너먼트 드래프트는 밴만 5~10개를 한꺼번에 띄우고 클라이언트가 가장 바쁜 때라
          3초 안에 못 받는 일이 잦았다 — 로컬 에셋을 먼저 쓰고, 실패는 시간이 지나면 다시 시도한다."""
    cid = _champ_id_of(kor)
    if cid:
        try:
            _port, _pw = get_lcu_credentials()
            if _port and _pw:
                _tok = base64.b64encode(("riot:" + str(_pw)).encode("utf-8")).decode("utf-8")
                r = requests.get(f"https://127.0.0.1:{_port}/lol-game-data/assets/v1/champion-icons/{cid}.png",
                                 headers={"Authorization": "Basic " + _tok}, verify=False, timeout=2)
                if r.status_code == 200 and r.content[:4] == b"\x89PNG": return r.content
        except Exception: pass
    urls = []
    if cid: urls.append(f"https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/v1/champion-icons/{cid}.png")
    _eng = get_champ_eng_name(kor)
    if _eng: urls.append(f"https://ddragon.leagueoflegends.com/cdn/{DDRAGON_VERSION}/img/champion/{_eng}.png")
    for u in urls:
        try:
            r = requests.get(u, timeout=6)
            if r.status_code == 200 and r.content: return r.content
        except Exception: pass
    return None

def _draft_portrait(kor):
    """초상화 PhotoImage 또는 None(없으면 이름 글자 폴백). 못 받았으면 백그라운드로 받아 두고 받으면 카드를 다시 그리게 한다. GUI 스레드 전용."""
    kor = _draft_champ_key(kor)
    if not kor or not PILLOW_INSTALLED: return None
    if kor in _DRAFT_PORT_TK and _DRAFT_PORT_TK[kor] is not None: return _DRAFT_PORT_TK[kor]
    raw = _SPELL_IMG_RAW.get(kor)
    if raw:
        try:
            _im = Image.open(BytesIO(raw)).convert("RGBA").resize((_DRAFT_PORT_SZ, _DRAFT_PORT_SZ), Image.Resampling.LANCZOS)
            _DRAFT_PORT_TK[kor] = ImageTk.PhotoImage(_im)
        except Exception:
            _DRAFT_PORT_TK[kor] = None
            _SPELL_IMG_RAW.pop(kor, None)
        return _DRAFT_PORT_TK[kor]
    if kor in _DRAFT_PORT_FETCHING: return None                    # 이미 받는 중
    _f = _DRAFT_PORT_FAIL.get(kor)
    if _f and (_f[0] >= _DRAFT_PORT_MAX_TRY or time.time() - _f[1] < _DRAFT_PORT_RETRY_SEC): return None   # 실패 직후엔 쉰다(다시 그릴 때마다 두드리지 않게)
    _SPELL_IMG_RAW.pop(kor, None)                                  # 예전 실패 기록(None)이 있으면 지우고 다시
    _DRAFT_PORT_FETCHING.add(kor)
    def _bg():
        try:
            _b = _draft_fetch_icon(kor)
            if _b: _SPELL_IMG_RAW[kor] = _b; _DRAFT_PORT_FAIL.pop(kor, None)
            else:
                _n = (_DRAFT_PORT_FAIL.get(kor) or [0, 0])[0] + 1
                _DRAFT_PORT_FAIL[kor] = [_n, time.time()]
                print(f"[draft] 초상화 받기 실패({_n}회) — {kor} · 이름 글자로 표시", flush=True)
        except Exception: pass
        finally:
            _DRAFT_PORT_FETCHING.discard(kor)
            if _SPELL_IMG_RAW.get(kor): _DRAFT_OVL["shown"] = ""      # 받았다 → 다음 GUI 틱이 카드를 다시 그린다(새 추천 깜빡임 아님)
            elif (_DRAFT_PORT_FAIL.get(kor) or [0])[0] < _DRAFT_PORT_MAX_TRY:
                try: threading.Timer(_DRAFT_PORT_RETRY_SEC + 1, lambda: _DRAFT_OVL.__setitem__("shown", "")).start()   # 쉬었다가 다시 그려 재시도
                except Exception: pass
    try: threading.Thread(target=_bg, daemon=True).start()
    except Exception: _DRAFT_PORT_FETCHING.discard(kor)
    return None

def _draft_prefetch_all(txt):
    """추천 텍스트의 챔프 초상화를 카드가 뜨기 전에 미리 받는다(백그라운드) — 첫 그림에 바로 초상화가 나오게."""
    try:
        for _n in _parse_rec_champs(_split_reason(txt)[0]):
            _k = _draft_champ_key(_n)
            if _k and _k not in _SPELL_IMG_RAW and _k not in _DRAFT_PORT_FETCHING and not _DRAFT_PORT_FAIL.get(_k):
                _DRAFT_PORT_FETCHING.add(_k)
                def _one(k=_k):
                    try:
                        b = _draft_fetch_icon(k)
                        if b: _SPELL_IMG_RAW[k] = b
                        else: _DRAFT_PORT_FAIL[k] = [1, time.time()]
                    except Exception: pass
                    finally: _DRAFT_PORT_FETCHING.discard(k)
                threading.Thread(target=_one, daemon=True).start()
    except Exception: pass

_CIRCLED = {c: str(i + 1) for i, c in enumerate("①②③④⑤⑥⑦⑧⑨⑩")}

def _draft_norm_line(t):
    """모델이 줄 앞에 붙이는 장식을 걷어 내 '1. 챔프 — 이유' 꼴로 맞춘다 — '**1. 레넥톤 — …**'(줄 전체 굵게) · '- 1. …' · '🚫 1. …' · '① 레넥톤' · '1위 레넥톤' · 전각 숫자.
       🐛 [2026-11-22 사장님 「픽 추천엔 초상화가 나오는데 밴 추천은 안 나온다」] 밴 답변은 줄이 굵게/기호로 감싸여 오는 일이 있어 번호 줄로 못 읽고 글자 한 줄로 떨어졌다."""
    x = str(t or "").strip()
    x = re.sub(r"^[\s*_`>#\-•·▪▶▷■□●○◆◇★☆🚫🧠🔥✅❌⚠️]+", "", x)         # 앞 장식
    if x and x[0] in _CIRCLED: x = _CIRCLED[x[0]] + ". " + x[1:].lstrip()
    x = re.sub(r"^([0-9０-９]+)\s*위\s*[:：.)\-]?\s*", lambda m: m.group(1).translate(str.maketrans("０１２３４５６７８９", "0123456789")) + ". ", x)
    x = x.translate(str.maketrans("０１２３４５６７８９．）", "0123456789.)"))
    x = re.sub(r"[*_`]+\s*$", "", x)                                          # 줄 끝에 남은 굵게 표시
    return x.strip()

def _draft_loose_row(t):
    """_DRAFT_LINE_RE 가 못 읽는 모양('1. 아리: 이유' · '1. 아리' · '1) 아리 (미드)')도 앞이 실제 챔프 이름이면 추천 줄로 읽는다 → (순위, (이름, 이유)) 또는 None."""
    try:
        m = re.match(r"^\s*(\d+)\s*[.)]\s*([^—–:：\-\n]{1,16}?)\s*(?:[—–:：\-]\s*(.*))?$", str(t or ""))
        if not m: return None
        nm = m.group(2).replace("*", "").replace("`", "").strip()
        k = _draft_champ_key(nm)
        if not k or not (_champ_id_of(k) or get_champ_eng_name(k)): return None
        return (m.group(1), (nm, (m.group(3) or "").strip()))
    except Exception: return None

def _draft_build_card(root):
    """카드 창을 만든다. 내용은 _render() 가 채운다."""
    C = _OVC
    w = tk.Toplevel(root)
    w.title("스해분PRO")
    w.overrideredirect(True)                     # 프레임리스 — OS 타이틀바 제거
    w.attributes("-topmost", True)
    rounded = True
    try:
        w.configure(bg=C["magic"]); w.attributes("-transparentcolor", C["magic"])
    except Exception:
        rounded = False; w.configure(bg=C["card"])
    try: w.attributes("-alpha", 0.98)
    except Exception: pass

    cv = tk.Canvas(w, bg=(C["magic"] if rounded else C["card"]), highlightthickness=0, bd=0)
    cv.pack(fill="both", expand=True)
    body = tk.Frame(cv, bg=C["card"])
    win_id = cv.create_window(10, 8, window=body, anchor="nw")

    # ── 헤더 ──
    hd = tk.Frame(body, bg=C["card"]); hd.pack(fill="x", padx=16, pady=(13, 0))
    badge = tk.Label(hd, text=" 밴 ", bg=C["ban"], fg=theme.BG,
                     font=UF(10, "bold"), padx=7, pady=2)
    badge.pack(side="left")
    title_lb = tk.Label(hd, text="스해분PRO", bg=C["card"], fg=C["text"],
                        font=UF(13, "bold"))
    title_lb.pack(side="left", padx=(9, 0))
    sub = tk.Label(hd, text="", bg=C["card"], fg=C["dim"], font=UF(9))
    sub.pack(side="left", padx=(8, 0))
    close = tk.Label(hd, text="✕", bg=C["card"], fg=C["dim"], font=UF(12), cursor="hand2")
    close.pack(side="right")
    close.bind("<Button-1>", lambda e: (_DRAFT_OVL.update({"shown": "", "hdr": None}), w.withdraw()))
    close.bind("<Enter>", lambda e: close.config(fg=C["ban"]))
    close.bind("<Leave>", lambda e: close.config(fg=C["dim"]))

    rule = tk.Frame(body, bg=C["ban"], height=2)
    rule.pack(fill="x", padx=16, pady=(9, 0))

    # 🧭 [2026-09-09] 내 포지션 칩 — 내전은 배정이 없어 자동 인식이 비거나 틀린다. 눌러서 이 판 포지션 확정.
    posf = tk.Frame(body, bg=C["card"]); posf.pack(fill="x", padx=16, pady=(8, 0))
    tk.Label(posf, text="내 포지션", bg=C["card"], fg=C["dim"], font=UF(9)).pack(side="left", padx=(0, 6))
    pos_chips = {}
    for _pn in _COACH_POS_LIST:
        _cl = tk.Label(posf, text=_pn, bg=C["surface"], fg=C["sub"], font=UF(10, "bold"),
                       padx=8, pady=2, cursor="hand2")
        _cl.pack(side="left", padx=(0, 4))
        _cl.bind("<Button-1>", lambda e, _p=_pn: _coach_set_pos(_p))
        pos_chips[_pn] = _cl
    pos_hint = tk.Label(posf, text="", bg=C["card"], fg=C["warn"], font=UF(9))
    pos_hint.pack(side="left", padx=(6, 0))
    def _paint_pos():
        _cur = str(_DRAFT_OVL.get("pos") or "")
        _man = (_COACH_POS.get("pos") and _COACH_POS.get("gid") == str(_DRAFT_OVL.get("gid") or ""))
        for _pn, _cl in pos_chips.items():
            if _pn == _cur: _cl.config(bg=_DRAFT_OVL.get("accent") or C["gold"], fg=theme.BG)
            else: _cl.config(bg=C["surface"], fg=C["sub"])
        pos_hint.config(text=("직접 지정" if _man else ("자동 인식" if _cur and _cur != "선택안함" else "← 눌러서 지정")))

    rows = tk.Frame(body, bg=C["card"]); rows.pack(fill="x", padx=16, pady=(10, 0))

    # ── 푸터 ──
    ft = tk.Frame(body, bg=C["card"]); ft.pack(fill="x", padx=16, pady=(10, 13))
    more = tk.Label(ft, text="근거 보기 ▼", bg=C["surface"], fg=C["sub"],
                    font=UF(10), padx=11, pady=4, cursor="hand2")
    more.pack(side="left")
    more.bind("<Enter>", lambda e: more.config(fg=C["text"]))
    more.bind("<Leave>", lambda e: more.config(fg=C["sub"]))
    tk.Label(ft, text="⠿ 아무 데나 끌어서 이동 · 제목 더블클릭=자동 위치", bg=C["card"], fg=C["dim"],
             font=UF(9)).pack(side="right")

    # ── 창을 잡고 이동(프레임리스라 OS 가 안 해준다) ──
    #   🐛 [2026-09-16] 예전엔 (hd, body, rows) 세 **프레임**에만 걸었다. Tk 는 자식 위젯이 먹은
    #      클릭을 부모 프레임으로 올려 주지 않으므로, 제목 글자·추천 줄·여백 아닌 곳은 전부
    #      눌리지 않았다 — 아래에 "⠿ 끌어서 이동" 이라 써 놓고 잡을 데가 사실상 없었던 것.
    #      Toplevel 은 모든 자손의 bindtag 에 들어 있으니 여기 한 번만 걸면 카드 전체가 손잡이가 된다.
    drag = {"x": 0, "y": 0}
    def _dn(e): drag["x"], drag["y"] = e.x_root, e.y_root
    def _mv(e):
        try:
            _x, _y = _ovl_clamp(w, w.winfo_x() + e.x_root - drag["x"], w.winfo_y() + e.y_root - drag["y"])
            w.geometry("+%d+%d" % (_x, _y))
            drag["x"], drag["y"] = e.x_root, e.y_root
            _DRAFT_OVL["manual"] = True             # 손으로 옮겼으면 자동 도킹이 다시는 되돌리지 않는다
        except Exception: pass
    def _up(_e=None):
        try:
            if not _DRAFT_OVL.get("manual"): return
            APP_CONFIG["coach_ovl_pos"] = [w.winfo_x(), w.winfo_y()]   # 다음에 켜도 그 자리
            save_config(APP_CONFIG)
        except Exception: pass
    w.bind("<Button-1>", _dn, add="+")
    w.bind("<B1-Motion>", _mv, add="+")
    w.bind("<ButtonRelease-1>", _up, add="+")

    def _reset_pos(_e=None):
        """제목줄 더블클릭 — 자동 도킹으로 되돌린다(창을 화면 밖으로 보냈을 때의 탈출구)."""
        _DRAFT_OVL["manual"] = False
        _DRAFT_OVL["dock_rect"] = None
        APP_CONFIG.pop("coach_ovl_pos", None); save_config(APP_CONFIG)
        _dock_overlay(w)
    for _wg in (hd, title_lb):
        _wg.bind("<Double-Button-1>", _reset_pos, add="+")

    def _row(parent, kind, a, b=""):
        """추천 한 줄 — kind: num(순위) / ctx(대치·윈컨) / dir(픽 방향) / warn(경고) / plain"""
        f = tk.Frame(parent, bg=C["card"]); f.pack(fill="x", pady=2)
        if kind == "num":
            tk.Label(f, text=a, bg=_DRAFT_OVL["accent"], fg=theme.BG, width=2,
                     font=UF(10, "bold")).pack(side="left", pady=1)
            tx = tk.Frame(f, bg=C["card"]); tx.pack(side="left", fill="x", expand=True, padx=(9, 0))
            _pimg = None
            try: _pimg = _draft_portrait(b[0])
            except Exception: _pimg = None
            if _pimg is not None:      # 🖼 이름 대신 초상화(이름은 글자로 남기지 않는다)
                _pl = tk.Label(tx, image=_pimg, bg=C["card"], bd=0); _pl.image = _pimg; _pl.pack(anchor="w")
            else:                      # 폴백 — 못 받았거나 Pillow 없음: 예전처럼 이름 글자
                tk.Label(tx, text=b[0], bg=C["card"], fg=C["text"], anchor="w",
                         font=UF(14, "bold")).pack(anchor="w")
            if b[1]:
                tk.Label(tx, text=b[1], bg=C["card"], fg=C["sub"], anchor="w", justify="left",
                         wraplength=DRAFT_OVL_WRAP - 40, font=UF(10)).pack(anchor="w")
        elif kind == "dir":
            box = tk.Frame(f, bg=C["surface"]); box.pack(fill="x")
            tk.Frame(box, bg=_DRAFT_OVL["accent"], width=3).pack(side="left", fill="y")
            tk.Label(box, text=a, bg=C["surface"], fg=C["text"], anchor="w", justify="left",
                     wraplength=DRAFT_OVL_WRAP - 30, font=UF(12, "bold"),
                     padx=10, pady=7).pack(side="left", fill="x", expand=True)
        elif kind == "warn":
            tk.Label(f, text=a, bg=C["card"], fg=C["warn"], anchor="w", justify="left",
                     wraplength=DRAFT_OVL_WRAP, font=UF(11)).pack(anchor="w")
        elif kind == "ctx":
            tk.Label(f, text=a, bg=C["surface"], fg=C["sub"], anchor="w", justify="left",
                     wraplength=DRAFT_OVL_WRAP - 20, font=UF(11),
                     padx=9, pady=5).pack(anchor="w", fill="x")
        else:
            tk.Label(f, text=a, bg=C["card"], fg=C["text"], anchor="w", justify="left",
                     wraplength=DRAFT_OVL_WRAP, font=UF(12)).pack(anchor="w")

    def _render():
        try:
            raw = str(_DRAFT_OVL.get("shown") or "")
            lines = raw.split("\n")
            head = lines[0] if lines else ""
            is_ban = "밴" in head
            _DRAFT_OVL["accent"] = C["ban"] if is_ban else C["pick"]
            badge.config(text=(" 밴 " if is_ban else " 픽 "), bg=_DRAFT_OVL["accent"])
            rule.config(bg=_DRAFT_OVL["accent"])
            sub.config(text=head.replace("🚫", "").replace("🧠", "").strip())
            try: _paint_pos()
            except Exception: pass
            summ, reason = _split_reason("\n".join(lines[1:]))
            for ch in rows.winfo_children(): ch.destroy()
            for ln in [x for x in summ.split("\n") if x.strip()]:
                t = ln.strip()
                _tn = _draft_norm_line(t)
                if _tn and re.match(r"^\d+\s*[.)]", _tn): t = _tn      # 번호 줄이면 장식을 걷은 모양으로 읽는다(다른 줄은 원문 그대로)
                m = _DRAFT_LINE_RE.match(t)
                if m: _row(rows, "num", m.group(1), (m.group(2).replace("*", "").strip(), m.group(3).strip()))
                elif _draft_loose_row(t): _row(rows, "num", *_draft_loose_row(t))
                elif t.startswith("→"): _row(rows, "dir", t.lstrip("→ ").strip())
                elif t.startswith("⚠"): _row(rows, "warn", t)
                elif t.startswith(("🆚", "🎯")): _row(rows, "ctx", t)
                else: _row(rows, "plain", t)
            if reason and _DRAFT_OVL.get("expanded"):
                tk.Frame(rows, bg=C["line"], height=1).pack(fill="x", pady=(9, 6))
                tk.Label(rows, text="📎 판단 근거", bg=C["card"], fg=C["dim"],
                         font=UF(9, "bold")).pack(anchor="w")
                tk.Label(rows, text=reason.strip(), bg=C["card"], fg=C["sub"], anchor="w", justify="left",
                         wraplength=DRAFT_OVL_WRAP, font=UF(10)).pack(anchor="w", pady=(2, 0))
            if reason:
                more.config(text=("근거 접기 ▲" if _DRAFT_OVL.get("expanded") else "근거 보기 ▼"))
                more.pack(side="left")
            else:
                more.pack_forget()
            _draft_fit()
        except Exception as e:
            print(f"[draft] 오버레이 렌더 실패: {type(e).__name__} {e}", flush=True)

    def _draft_fit():
        """내용 크기에 맞춰 창·배경을 다시 그린다(그림자 여백 포함)."""
        body.update_idletasks()
        bw, bh = body.winfo_reqwidth(), body.winfo_reqheight()
        # 폭을 내용에 맡기면 스트리밍 중 글자가 늘 때마다 창이 좌우로 출렁인다 — 최소폭으로 고정한다.
        bw = max(bw, DRAFT_OVL_WRAP - 40)
        W, H = bw + 20, bh + 18
        w.geometry("%dx%d" % (W, H))
        cv.configure(width=W, height=H)
        cv.coords(win_id, 10, 8)
        cv.delete("bgart")
        _rrect(cv, 4, 4, W - 4, H - 4, 16, fill=theme.SCRIM, outline="", tags="bgart")      # 그림자
        _rrect(cv, 2, 2, W - 6, H - 6, 16, fill=C["card"],
               outline=_DRAFT_OVL.get("ring") or _DRAFT_OVL.get("accent") or C["gold"],
               width=2, tags="bgart")
        cv.tag_lower("bgart")
    _DRAFT_OVL["_fit"] = _draft_fit

    def _toggle(_e=None):
        _DRAFT_OVL["expanded"] = not _DRAFT_OVL.get("expanded"); _render()
    more.bind("<Button-1>", _toggle)

    # 창을 새로 만들었으면 도킹 기록도 비운다 — 안 비우면 이전 창 때의 rect 와 같다는 이유로
    # _dock_overlay 가 곧장 return 해 새 창이 Tk 기본 위치(화면 좌상단)에 그대로 굳는다.
    _DRAFT_OVL.update({"win": w, "lbl": None, "btn_more": more, "_render": _render,
                       "accent": C["ban"], "ring": None, "cv": cv,
                       "dock_rect": None, "manual": False})
    try:                                             # 🧷 지난번에 손으로 잡아 둔 자리 복원
        _sv = APP_CONFIG.get("coach_ovl_pos")
        if isinstance(_sv, (list, tuple)) and len(_sv) == 2:
            w.update_idletasks()
            w.geometry("+%d+%d" % _ovl_clamp(w, int(_sv[0]), int(_sv[1])))
            _DRAFT_OVL["manual"] = True
    except Exception: pass


# 🛡️ [2026-11-27 사장님 지시] 밴픽창 내 챔피언 lol.ps 빌드 카드 — GUI 1초 틱
#   스해분PRO 카드와 다른 점: API 키·구독과 무관하게, 밴픽 중이면 항상 내 챔피언 빌드를 보여준다.
#   자리도 클라 **왼쪽**을 기본으로 잡아 스해분PRO 카드(오른쪽)와 겹치지 않는다.
_LOLPS_BOOT = [False]


def _lolps_champ_name(cid):
    """숫자 챔피언 ID → 한글명(이미 받아 둔 Data Dragon 맵 재사용, 네트워크 없음).

    ⚠️ [v83.89 사장님 제보] `champ_map` 은 LCU 폴링 루프(lcu_core_backend_loop)의 지역 변수라
    모듈 전역에는 없다. 여기서 그 이름을 읽으면 NameError 로 이 함수가 통째로 죽고, 카드는
    이름 없이 '챔피언 555' 로 그려졌다(파이크). 전역 맵(global_champ_map·GLOBAL_NUMERIC_CHAMP_MAP)
    만 안전하게 조회하고, 둘 다 비어 있으면 빈 문자열을 준다(카드 쪽이 lol.ps 이름으로 폴백).
    """
    try:
        _i = int(cid)
    except Exception:
        return ""
    if _i <= 0:
        return ""
    try:
        _e = global_champ_map.get(_i)
    except Exception:
        _e = None
    if isinstance(_e, dict):
        _kor = str(_e.get("kor") or "").strip()
        if _kor:
            return _kor
    elif isinstance(_e, str) and _e.strip():
        return _e.strip()
    try:
        return str(GLOBAL_NUMERIC_CHAMP_MAP.get(_i) or "").strip()
    except Exception:
        return ""


def _lolps_dock_rect():
    """카드 기본 자리용 롤 클라 사각형 (x, y, w, h). 못 찾으면 None."""
    try:
        r = _lol_client_rect()
        if not r:
            return None
        return (r[0], r[1], r[2] - r[0], r[3] - r[1])
    except Exception:
        return None


def _lolps_build_sync(root):
    """GUI 스레드 1초 틱 — 준비된 빌드 카드가 있으면 올린다(없으면 내린다)."""
    if lolps_build is None:
        return
    if not _LOLPS_BOOT[0]:
        _LOLPS_BOOT[0] = True
        try:
            lolps_build.configure(DDRAGON_VERSION, _lolps_champ_name, cache_dir=CONFIG_DIR)
            lolps_build.tracker.pos_store = APP_CONFIG      # 손으로 옮긴 자리를 config.json 에 기억
            lolps_build.set_dock_provider(_lolps_dock_rect)
            # 🖥 [v83.94 사장님 지시] 챔피언 선택 후 lol.ps 템트리 카드 — 설정에서 끌 수 있다(기본 켬)
            lolps_build.set_enabled(bool(APP_CONFIG.get("show_lolps_card", True)))
        except Exception: pass
    lolps_build.sync(root)


def _draft_flash(w, n=6):
    """새 추천이 떴을 때 카드 테두리를 몇 번 깜빡인다. 소리는 내지 않는다(인게임 방해)."""
    def _step(i):
        try:
            if not w.winfo_exists(): return
            _DRAFT_OVL["ring"] = theme.TEXT if i % 2 == 0 else None
            fit = _DRAFT_OVL.get("_fit")
            if fit: fit()
            if i < n: w.after(130, _step, i + 1)
            else:
                _DRAFT_OVL["ring"] = None
                if fit: fit()
        except Exception: pass
    try: _step(0)
    except Exception: pass


# ===== 📊 [v82.34] 추천 적중 기록 — '추천대로 했을 때 실제로 이겼는가'를 나중에 검증하기 위한 원자료 =====
#   설계: 추천이 뜨면 추천 챔프 목록을 보관 → 내가 실제로 밴/픽을 확정하는 순간 대조 → 봇에 1건 전송.
#   게임ID는 밴픽 중엔 모르므로 나중에 시트(CLASSIC_NORMAL)와 시각·닉으로 조인해 승패를 붙인다.
#   ⚠️ 절대 코치 동작을 방해하지 않는다(전부 예외 무시).
_COACH_TRIG_LAST = [""]   # [v83.13] 트리거 판단 로그 — 상태 변화 감지용
_FB_LOG_LAST = [""]       # [2026-08-18] 챔프선택 폴백 로스터 진단 — 매초 반복 출력이던 것을 상태 변화 시 1줄로
_DRAFT_TRY_TS = {}        # [v83.13] sig -> 마지막 시도 시각 — 죽은 시도 부활 판정용
_COACH_LOG_URL = "https://hth3thmujs.apps.bot-hosting.cloud/coach-log"
_COACH_LAST = {}     # mode -> {"rec":[챔프...], "ts":epoch, "sent":False}

def _parse_rec_champs(txt):
    """추천 텍스트("1. 챔피언명 — 이유") → 순서대로 챔프명 리스트."""
    out = []
    try:
        for line in str(txt or "").split("\n"):
            m = re.match(r"\s*(\d+)\s*[.)]\s*(.+)", _draft_norm_line(line))
            if not m: continue
            nm = re.split(r"[—–\-:]", m.group(2), 1)[0]
            nm = nm.replace("*", "").replace("`", "").strip()
            if nm and len(nm) <= 12 and nm not in out: out.append(nm)
    except Exception: pass
    return out[:10]

def _coach_log_send(mode, rec, actual, who):
    """추천 vs 실제 선택 1건 전송(비동기·조용히 실패)."""
    def _w():
        try:
            rank = (rec.index(actual) + 1) if actual in rec else 0
            requests.post(_COACH_LOG_URL, json={
                "token": _coach_token() or "", "who": str(who or ""), "mode": mode,
                "rec": rec, "actual": actual, "rank": rank}, timeout=8)
            print(f"[coachlog] {mode} 추천{len(rec)}개 · 실제 {actual} · 따름순위 {rank}", flush=True)
        except Exception: pass
    try: threading.Thread(target=_w, daemon=True).start()
    except Exception: pass

def _coach_outcome_tick(s_json, my_cell, kor):
    """내가 밴/픽을 '확정'했는지 감지 → 보관된 추천과 대조해 1회 전송."""
    try:
        for act_list in s_json.get("actions", []) or []:
            for act in (act_list if isinstance(act_list, list) else []):
                if not (isinstance(act, dict) and act.get("actorCellId") == my_cell
                        and act.get("completed") and act.get("type") in ("pick", "ban")):
                    continue
                m = act.get("type")
                st = _COACH_LAST.get(m)
                if not st or st.get("sent"): continue
                ch = kor(act.get("championId"))
                if not ch: continue
                st["sent"] = True
                _coach_log_send(m, st.get("rec") or [], ch, st.get("who") or "")
    except Exception: pass

# 🗺️ [2026-10-09 사장님 지시 "스해분PRO가 소환사의협곡이 아닌 다른 맵에서 발동되지않도록"]
#    스해분PRO는 「커스텀 게임 + 소환사의 협곡(mapId 11)」에서만 작동한다. 종전엔 칼바람(12)만 막아서
#    칼바람 변형(14)·아레나(30) 등의 사설 게임에서도 추천 카드가 떴다.
#    맵 번호: 11 소환사의 협곡 · 12 칼바람 나락 · 14 푸주한의 다리 · 21 넥서스 블리츠 · 22 TFT · 30 아레나
#    (Riot 정적 데이터 https://static.developer.riotgames.com/docs/lol/maps.json 으로 확인. 스웜은 번호를 확인 못 함)
#    LCU 스키마상 지도는 gameflow 세션 **최상위 map**(id) 에 있고 gameData 안에는 map 이 없다(gameData.queue.mapId 는 있음).
#    그래서 맵 소스는 ① 세션 최상위 map.id ② gameData.map.id(옛 형태, 보험) ③ gameData.queue.mapId ④ 로비 gameConfig.mapId(마지막 값).
#    규칙: 소스가 하나라도 11 이 아닌 값을 보고하면 막는다. **0 이하·숫자 아님은 「모름」(침묵)** — 정수 필드의 0 은 값이 없다는 뜻일 수 있어
#    협곡 내전이 조용히 꺼지지 않게 한다. 소스가 모두 침묵이면 11 로 본다(종전 동작 유지).
#    (위험: 맵 정보가 아예 안 오는 비-협곡 방에서는 계속 뜬다. 그런 응답은 관측된 적 없음 — 실기기 확인 못 함.
#     실제 값은 [coach-map] 로그 한 줄(통과·차단 모두)로 남으니 릴리스 뒤 첫 협곡·칼바람 내전 로그로 확인한다)
COACH_MAP_ID = 11
_COACH_MAP_GATE = [None]    # 마지막 판정 상태 — 바뀔 때만 로그/카드 정리(폴링마다 반복 출력 금지). 챔프셀렉트를 벗어나면 초기화

def _coach_map_int(v):
    try:
        if v is None or isinstance(v, bool): return None
        n = int(v)
        return n if n > 0 else None      # 0 이하는 「모름」
    except Exception:
        return None

def coach_map_ok(is_custom, *map_ids):
    """스해분PRO 작동 조건(순수 함수): 커스텀 게임이고 맵이 소환사의 협곡(11)일 때만 True.
       map_ids 는 LCU 가 준 원값들(없으면 None). 읽을 수 없는 값·0 이하는 '침묵'으로 본다."""
    if not is_custom: return False
    seen = [m for m in (_coach_map_int(x) for x in map_ids) if m is not None]
    if not seen: return True            # 전부 침묵 → 종전 기본값(11)
    return all(m == COACH_MAP_ID for m in seen)

def _coach_map_gate(is_custom, top_map=None, gd_map=None, queue_map=None, lobby_map=None):
    """coach_map_ok + 부수 동작(판정 상태가 바뀔 때 한 번만): 로그 1줄(통과·차단), 막히면 남은 추천 카드 정리."""
    ok = coach_map_ok(is_custom, top_map, gd_map, queue_map, lobby_map)
    seen = tuple(_coach_map_int(x) for x in (top_map, gd_map, queue_map, lobby_map))
    state = (("pass" if ok else "skip"),) + seen if is_custom else None
    if state != _COACH_MAP_GATE[0]:
        _COACH_MAP_GATE[0] = state
        if state is not None:
            print(f"[coach-map] {'통과 — 협곡 내전' if ok else '소환사의 협곡이 아니라 건너뜀'} — "
                  f"session.map={seen[0]} gameData.map={seen[1]} queue.mapId={seen[2]} lobby.mapId={seen[3]}", flush=True)
            if not ok:
                try:
                    with gui_lock:
                        gui_data["draft_advice"] = ""; gui_data["draft_advice_ts"] = 0
                except Exception: pass
    return ok

def _draft_coach_tick(s_json, headers, base_url):
    """밴픽 세션에서 '내 차례'(픽 또는 밴)를 감지 → 비동기로 코칭 요청. 폴링 루프에서 매 주기 호출(가벼움).
       [v81.77] 밴 차례도 지원 + 라인 매치업/상대 장인 컨텍스트 추가(추천 품질 개선)."""
    if _DRAFT_BUSY[0] or not (load_claude_key() or _coach_token()): return   # [v82.33] 호스트 키 또는 구독 토큰
    try:
        my_cell = s_json.get("localPlayerCellId")
        if my_cell is None: return
        def _kor(cid):
            try:
                cid = int(cid or 0)
                if cid <= 0: return ""
                _e = global_champ_map.get(cid)     # ⚠️ champ_map은 폴링루프 지역변수 — 전역 맵을 써야 함
                if isinstance(_e, dict) and _e.get('kor'): return _e['kor']
                return GLOBAL_NUMERIC_CHAMP_MAP.get(cid, "")
            except Exception: return ""
        _coach_outcome_tick(s_json, my_cell, _kor)   # 📊 내가 확정한 밴/픽 ↔ 추천 대조 기록
        # ① 트리거 판정 [v82.39 설계B → v83.8 선제화, 사장님 지시] — 밴은 '팀 밴'을 통째로(내 차례 무관).
        #    표준 드래프트: 1페이즈 밴 6개(양팀) → 픽6 → 2페이즈 밴 4개 → 픽4. 우리 팀 기준 3밴+2밴.
        #    [v83.8] 종전엔 밴 액션이 isInProgress 가 돼야(=첫 밴 타이머 시작) 분석을 시작했다.
        #    선언(PLANNING) 단계와 픽6→밴 전환 사이의 시간을 통째로 버렸고, AI 응답이 20~30초라
        #    추천이 밴 중반에야 떴다. 이제 ①1페이즈: 밴픽 세션이 보이는 즉시 ②2페이즈: 1라운드
        #    픽 6개가 완료되는 순간 선제 분석한다. 페이즈당 1회 서명(_DRAFT_SEEN)은 그대로라
        #    앞당겨질 뿐 중복 호출은 없다. 밴 없는 방(밴 액션 0개)에선 종전대로 침묵.
        mode = None; ban_phase = 0; my_already_picked = False
        _ban_inprog = False; _bans_done = 0; _bans_total = 0; _picks_done = 0; _my_pick_turn = False
        for act_list in s_json.get("actions", []) or []:
            for act in (act_list if isinstance(act_list, list) else []):
                if not isinstance(act, dict): continue
                _t = act.get("type")
                if _t == "ban":
                    _bans_total += 1
                    if act.get("completed"): _bans_done += 1
                    if act.get("isInProgress") and not act.get("completed"): _ban_inprog = True
                elif _t == "pick":
                    if act.get("completed"): _picks_done += 1
                    if act.get("actorCellId") == my_cell:
                        if act.get("completed"): my_already_picked = True
                        if act.get("isInProgress") and not act.get("completed"): _my_pick_turn = True
        if _ban_inprog \
           or (_bans_total > 0 and _bans_done < 6 and _picks_done == 0) \
           or (_bans_done >= 6 and _bans_total > _bans_done and _picks_done >= 6):
            mode = "ban"; ban_phase = 1 if _bans_done < 6 else 2   # 1페이즈 밴 6개 완료 전=phase1
        elif _my_pick_turn:
            mode = "pick"
        # 🔎 [v83.13 사장님 제보 '밴 추천이 하나도 안 뜬다'] 트리거가 왜 그 판단을 했는지 로그로 남긴다.
        #    상태가 바뀔 때 한 줄씩만 — 이 로그가 있어야 다음 판에서 원인을 짚을 수 있다.
        _trig_st = (f"밴 {_bans_done}/{_bans_total} 진행중={int(_ban_inprog)} 픽완료={_picks_done} "
                    f"→ {mode or '대기'}{ban_phase if mode == 'ban' else ''}")
        if _trig_st != _COACH_TRIG_LAST[0]:
            _COACH_TRIG_LAST[0] = _trig_st
            print(f"[coach-trig] {_trig_st}", flush=True)
        # 🔬 [v83.14] 밴픽당 1회 — LCU 액션 '원형'을 로그에 박제한다. 밴 추천이 8/6부터 죽어 있는데
        #    (COACH_LOG: 픽은 흐르고 밴만 0건) 원격 재현이 불가능하다. 실제 type/isInProgress/completed
        #    조합이 어떻게 생겼는지가 다음 판 로그 한 장으로 확정된다.
        try:
            _dk = "__dump__" + str(s_json.get("gameId") or int(time.time() // 600))
            if _dk not in _DRAFT_TRY_TS:
                _DRAFT_TRY_TS[_dk] = time.time()
                _rows = []
                for _al in s_json.get("actions", []) or []:
                    for _ac in (_al if isinstance(_al, list) else []):
                        if isinstance(_ac, dict):
                            _rows.append(f"{_ac.get('type')}/c{_ac.get('actorCellId')}"
                                         f"{'P' if _ac.get('isInProgress') else ''}{'C' if _ac.get('completed') else ''}")
                print(f"[coach-trig] 액션원형 my_cell={my_cell} timer={((s_json.get('timer') or {}).get('phase'))} "
                      f"gameId={s_json.get('gameId')} [{' '.join(_rows) or '비어있음'}]", flush=True)
        except Exception: pass
        # 🚑 [2026-08-19 사장님 지시] 밴 추천을 LCU 액션 모양에 의존하지 않는다 — 8/6부터 밴 액션이
        #    기대 형태로 안 잡혀 밴 추천만 통째로 죽었다(픽은 정상 → 액션 기반 밴 감지가 사인).
        #    시점 기반 트리거 보강: ① 챔프선택 진입 직후(확정 챔프 0) = 1페이즈 밴 — "게임 시작하자마자"
        #    ② 확정 챔프 6~7개(1페이즈 픽 종료) = 2페이즈 밴. 서명(banphase1/2)이 같아 액션 기반
        #    경로가 살아 있어도 중복 발동하지 않는다.
        if mode is None:
            try:
                _locked = sum(1 for _p9 in (list(s_json.get("myTeam") or []) + list(s_json.get("theirTeam") or []))
                              if isinstance(_p9, dict) and _p9.get("championId"))
                _sid0 = str(s_json.get("gameId") or "") or f"t{int(time.time() // 600)}"
                if 6 <= _locked <= 7 and f"{_sid0}|banphase2" not in _DRAFT_SEEN:
                    mode, ban_phase = "ban", 2
                    print("[coach-trig] 시점 기반 발동 — 픽 6 확정 → 2페이즈 밴 추천", flush=True)
                elif (_locked == 0 and _picks_done == 0 and _bans_done < 6
                      and len(s_json.get("theirTeam") or []) >= 5          # 상대 로스터가 보이는 판(내전)만 — 솔랭은 상대 비공개
                      and f"{_sid0}|banphase1" not in _DRAFT_SEEN):
                    mode, ban_phase = "ban", 1
                    print("[coach-trig] 시점 기반 발동 — 챔프선택 진입 → 1페이즈 밴 추천", flush=True)
            except Exception: pass
        if mode is None:
            return
        # ② 현재 밴픽판 수집
        def _pos(p):
            return POSITION_TRANSLATE_KOR.get(str(p.get("assignedPosition") or "").upper(), "")
        ally, enemy, my_pos, lane_enemy = [], [], "선택안함", ""
        my_champ = ""   # 내 확정 픽(2페이즈 밴 때 존재) — 추천 금지 목록에 포함
        my_pu, ally_pus, enemy_pus, lane_enemy_pu = "", [], [], ""
        _cidx = None
        try: _cidx = _clan_index()
        except Exception: pass
        def _rpu(p):   # puuid 없으면 소환사명으로 해석(토너먼트 드래프트 대비)
            _v = str(p.get("puuid") or "").strip().lower()
            if _cidx:
                _r = _clan_pu(_v, p.get("summonerName") or p.get("gameName") or "", _cidx)
                if _r: return _r
            return _v
        # 🧭 [v82.34] 픽을 '누가 골랐는지'에 귀속 — 포지션 환각 방지의 핵심.
        #   내전은 assignedPosition이 비어 포지션을 알 수 없음(v82.31 확인) → AI가 '서폿 럭스' 식으로 지어내고
        #   다음 문장에서 실제 서폿 유저 챔프폭과 모순을 냈음. 픽한 사람의 주포지션·그 챔프 전적을 함께 줘서
        #   '누구의 픽인지'로 추론하게 만든다. 포지션이 확정 안 됐으면 확정된 척하지 않는다.
        def _pick_desc(champ, pu, confirmed_pos=""):
            if not champ: return ""
            _e = _idx_ent(_cidx, pu) if pu else None   # 🧬 부계·옛 계정 puuid → 같은 사람 항목
            _bits = []
            if confirmed_pos: _bits.append(f"포지션 확정:{confirmed_pos}")
            if _e:
                _nm = str(_e.get("name", "")).split("#")[0].strip() or "?"
                _mp = max((_e.get("posr") or _e.get("pos") or {}).items(), key=lambda x: x[1])[0] if (_e.get("posr") or _e.get("pos")) else ""   # 🧬 최근성 가중 주포지션
                _cg, _cw = (_e.get("champs") or {}).get(champ, [0, 0])
                _tv = tier_of(_e.get("name") or "")   # [v82.40] 내부티어 — P3·P4(티어별 밸류픽 배분) 판단용
                _t = _nm + (f"(주:{_mp})" if _mp else "") + (f"[{_tv}티어]" if _tv not in (None, "") else "")
                _t += f" · 이 챔프 {_cg}판" + (f" {round(_cw/_cg*100)}%" if _cg else " (전적 없음)")
                _bits.append(_t)
            if not _bits: return champ
            return f"{champ} ← " + " / ".join(_bits)
        ally_desc, enemy_desc = [], []   # [v82.34] 픽 귀속 문장(누가 골랐는지)
        # 🧭 [2026-08-08 사장님 제보: "오함마가 서폿인 걸 알면서 왜 유력이라고 하나"]
        #   내전 커스텀은 assignedPosition이 비지만, 자동매칭 배정 포지션은 UI가 로비 로스터
        #   (gui_data blue/red: chosen_pos_icon)로 이미 알고 있다 — 세션 값이 비면 이걸로 폴백해
        #   ep·my_pos·lane_enemy 판정에 실제 배정 포지션을 쓴다(AI가 서폿 후보를 추리할 필요 제거).
        _gpos = {}
        try:
            with gui_lock:
                for _sd0 in ("blue", "red"):
                    for _p0, _s0 in (gui_data.get(_sd0) or []):
                        _pu0 = str(_p0.get("puuid") or "").strip().lower()
                        _k0 = POSITION_TRANSLATE_KOR.get(str(_p0.get("chosen_pos_icon") or "").upper(), "")
                        if _pu0 and _k0 and _k0 != "선택안함": _gpos[_pu0] = _k0
        except Exception: pass
        _pos_raw = _pos
        def _pos(p):
            _v = _pos_raw(p)
            if _v and _v != "선택안함": return _v
            return _gpos.get(str(_rpu(p) or "").strip().lower(), _v)
        _sid_now = str(s_json.get("gameId") or "") or f"t{int(time.time() // 600)}"
        for p in s_json.get("myTeam", []) or []:
            _pu = _rpu(p)
            if p.get("cellId") == my_cell:
                my_pos = _pos(p) or "선택안함"
                # 🧭 [2026-09-09 사장님 제보] 내전은 포지션 배정이 없어 자동 인식이 틀리거나 빈다 →
                #    오버레이 카드의 포지션 칩으로 이 판의 내 포지션을 직접 지정(게임 단위, 최우선)
                if _COACH_POS.get("gid") == _sid_now and _COACH_POS.get("pos"):
                    my_pos = _COACH_POS["pos"]
                my_pu = _pu
            c = _kor(p.get("championId"))
            if p.get("cellId") == my_cell and c: my_champ = c
            if p.get("cellId") != my_cell:
                if c:
                    ally.append((c, _pos(p)))
                    ally_desc.append(_pick_desc(c, _pu, _pos(p)))
                if _pu: ally_pus.append(_pu)
        enemy_pools = []
        _pending_pool = []       # 🧬 [2026-11-27] 밴 모드 — 포지션 확률 추론 뒤에 챔프폭을 만든다(미리 만들면 미확정 자리를 못 쓴다)
        _ep_by_pu = {}           # 상대 puuid → 이번 판 포지션 (상대 내전 챔프폭 줄에 주포지션 대신 이 값을 쓴다)
        _enemy_unassigned = []   # 💡 [v83.32] 포지션 미확정 상대 픽 — 맞라이너 후보 계산 재료
        for p in s_json.get("theirTeam", []) or []:
            c = _kor(p.get("championId")); ep = _pos(p)
            _pu = _rpu(p)
            if c:
                enemy.append((c, ep))
                enemy_desc.append(_pick_desc(c, _pu, ep))
                if not ep or ep == "선택안함": _enemy_unassigned.append((c, _pu))
            if _pu: enemy_pus.append(_pu)
            if _pu and ep and ep != "선택안함": _ep_by_pu[str(_pu).strip().lower()] = ep
            # ★ 내 라인 상대(같은 포지션의 상대 챔프) — 픽 추천에서 상성 판단의 핵심
            if ep and my_pos != "선택안함" and ep == my_pos:
                if c: lane_enemy = f"{c} ({ep})"
                if _pu: lane_enemy_pu = _pu
            # 🎯 [2026-08-02 사장님 제보] 이미 픽을 확정한 상대는 다른 챔프를 꺼낼 수 없다.
            #    (1페이즈에 쉬바나를 픽한 사람의 챔프폭에 있던 녹턴이 2페이즈 밴 후보로 올라오던 문제)
            #    프롬프트 규칙만으로는 안 막힌다 — 데이터에서 아예 빼야 한다.
            if mode == "ban" and c:
                continue
            if mode == "ban":   # 밴 모드: 상대 선수별 '장인 챔프' — 포지션 확률 추론 뒤에 만든다(아래)
                if _pu: _pending_pool.append((_pu, ep))
        # 🛟 [v82.47 사장님 지시] 토너먼트 드래프트: 챔프선택 세션 theirTeam이 익명(퍼uid 없음)이라
        #    상대 명단이 통째로 비어 "상대 전적 없음" 티어리스트 밴만 나가던 문제 — UI가 동결해 둔
        #    로비 로스터(gui_data blue/red: 퍼uid + 이번 판 포지션)로 폴백. RayB 정글인데 서폿 밴 추천
        #    같은 포지션 무시 추천도 같은 뿌리(포지션 미전달)라 여기서 함께 해결된다.
        if not enemy_pus and my_pu:
            try:
                with gui_lock:
                    _fb_b = [dict(p) for p, _s in (gui_data.get("blue") or [])]
                    _fb_r = [dict(p) for p, _s in (gui_data.get("red") or [])]
                _pus_b = [str(p.get("puuid") or "").strip().lower() for p in _fb_b]
                _pus_r = [str(p.get("puuid") or "").strip().lower() for p in _fb_r]
                _en_fb = _fb_r if my_pu in _pus_b else _fb_b if my_pu in _pus_r else []
                for _p5 in _en_fb:
                    _pu = str(_p5.get("puuid") or "").strip().lower()
                    if not _pu or _pu.startswith(("bot_", "temp")): continue
                    _ep5 = POSITION_TRANSLATE_KOR.get(str(_p5.get("chosen_pos_icon") or "").upper(), "")
                    enemy_pus.append(_pu)
                    if _ep5 and _ep5 != "선택안함": _ep_by_pu[_pu] = _ep5
                    if _ep5 and my_pos != "선택안함" and _ep5 == my_pos and not lane_enemy_pu:
                        lane_enemy_pu = _pu
                    if mode == "ban":
                        _pending_pool.append((_pu, _ep5))
                if enemy_pus:
                    print(f"[ghost] 세션 상대정보 없음 → 동결 로비 로스터 폴백({len(enemy_pus)}명)", flush=True)
                else:
                    print(f"[ghost] 상대 판별 실패 — 로비 로스터도 비었음(blue {len(_fb_b)} / red {len(_fb_r)}, 내 puuid 매칭 실패)", flush=True)
            except Exception: pass
        # 🧬 [2026-11-27 지시 2️⃣] 미확정 포지션 확률 추론 — 이미 채워진 자리(_e_filled)를 뺀 빈자리(_e_open)와
        #   미확정 상대들의 pos 판수 분포를 맞춰 '누가 어느 자리일 확률'을 계산한다. 그 확률을 챔프폭·밴 스코어링에
        #   넣으면, 아직 자리가 안 정해진 판에서도 '이번 판에 나올 픽'만 후보로 남는다(예전엔 5명 전부의 전 챔프폭이
        #   같은 무게로 올라와 이미 찬 자리의 챔프가 밴 후보가 됐다).
        _e_filled = sorted({str(_p) for _ct, _p in enemy if _p and _p in _ROLES5}, key=_ROLES5.index)
        _e_open = [r for r in _ROLES5 if r not in _e_filled]
        _ep_probs = {}
        try:
            _unk, _seen8 = [], set()
            for _pu8, _ep8 in _pending_pool:
                _k8 = str(_pu8 or "").strip().lower()
                if not _k8 or _k8 in _seen8: continue
                if str(_ep8 or "").strip() not in ("", "선택안함"): continue   # 이미 자리가 정해진 상대는 뺀다
                _seen8.add(_k8)
                _e8 = _idx_ent(_cidx, _k8)
                _unk.append((_k8, dict((_e8 or {}).get("posr") or (_e8 or {}).get("pos") or {})))
            _ep_probs = _pos_prob(_e_open, _unk)
            if _ep_probs:
                print(f"[draft] 포지션 확률 추론 — 빈자리 {','.join(_e_open)} / "
                      + " · ".join(f"{((_idx_ent(_cidx, k) or {}).get('name') or k).split('#')[0]}:{_pos_label(v, 2)}"
                                   for k, v in _ep_probs.items()), flush=True)
        except Exception as _pe:
            print(f"[draft] 포지션 확률 추론 실패(무시): {_pe}", flush=True)
        _score_rows = []      # 🎯 밴 사전 스코어링 재료(상대 전원의 후보 행)
        for _pu8, _ep8 in _pending_pool:
            try:
                _k8 = str(_pu8 or "").strip().lower()
                _ep8c = "" if str(_ep8 or "").strip() in ("", "선택안함") else str(_ep8).strip()
                _pr8 = _ep_probs.get(_k8) if not _ep8c else None
                _blk = _enemy_ban_pool(_pu8, _ep8c, _cidx, probs=_pr8)
                if _blk: enemy_pools.append(_blk)
                _nm8, _rows8 = _enemy_rows(_pu8, _ep8c, probs=_pr8)
                for _r8 in (_rows8 or []):
                    _r8 = dict(_r8); _r8["pu"] = _k8; _r8["name"] = _nm8
                    _score_rows.append(_r8)
            except Exception as _pe2:
                print(f"[draft] 상대 챔프폭 계산 실패(무시): {_pe2}", flush=True)
        # 💡 [v83.32 사장님 지시] 맞라이너 미확정이면 '후보'를 계산해 후보별 분기 추천 재료로 넘긴다.
        #   상대가 룰루·뽀삐·모르가나를 골라둔 상태면 셋 다 내 라인으로 올 수 있다 — 하나로 단정하는
        #   순간 그 판의 추천이 통째로 무의미해진다는 제보. 단정을 프롬프트가 아니라 데이터에서부터 막는다.
        #   모든 미배정 픽이 후보다(배제 불가가 원칙) — 근거(픽한 사람 주포지션·프로 점유·내전 기록)는
        #   순서 결정과 표기에만 쓰고, 상위 3개만 분기 대상으로 준다(그 외는 '배제 불가'로만 언급).
        lane_cands, lane_cands_rest = [], []
        if my_pos != "선택안함" and not lane_enemy and _enemy_unassigned:
            try:
                _pk9 = _LDG_POS.get(my_pos)
                _sh9 = {}
                try:
                    for _c9d in ((_ldg_meta() or {}).get("champions") or []):
                        _sh9[_c9d["key"]] = (_c9d.get("position_share") or {}).get(_pk9, 0)
                except Exception: pass
                _copp9 = set()
                try:
                    for _mm9 in (((_clanstat_meta() or {}).get("counter") or {}).get(my_pos) or {}).values():
                        _copp9.update(_mm9.keys())
                except Exception: pass
                _scored9 = []
                for _c9, _pu9 in _enemy_unassigned:
                    _why9 = []
                    _e9 = _idx_ent(_cidx, _pu9) if _pu9 else None   # 🧬 사람 단위(부계 포함)
                    _mp9 = max(_e9["pos"].items(), key=lambda x: x[1])[0] if (_e9 and _e9.get("pos")) else ""
                    if _mp9 == my_pos: _why9.append(f"픽한 사람의 주포지션이 {my_pos}")
                    _k9 = _ldg_key(_c9)
                    _s9 = _sh9.get(_k9, 0) if _k9 else 0
                    if _s9 >= 0.05: _why9.append(f"프로 {my_pos} 점유 {_s9*100:.0f}%")
                    if _clanstat_nc(_c9) in _copp9: _why9.append(f"내전에서 {my_pos}로 잡힌 기록 있음")
                    _scored9.append(((1 if _mp9 == my_pos else 0), _s9, _c9, " · ".join(_why9) or "가능성 배제 불가"))
                _scored9.sort(key=lambda x: (-x[0], -x[1]))
                lane_cands = [(c9, w9) for _a9, _b9, c9, w9 in _scored9[:3]]
                lane_cands_rest = [c9 for _a9, _b9, c9, _w9 in _scored9[3:]]
            except Exception as _ce9:
                print(f"[ghost] 맞라이너 후보 계산 실패(무시): {_ce9}", flush=True)
        # 🧠 [v82.29] 내전 특화 컨텍스트 — 양팀 전원의 클랜 챔프폭 + 나와의 맞대결/합 전적
        clan_ally, clan_enemy, h2h_txt, syn_lines = [], [], "", []
        bp_lines = []   # [v82.32] 견제 압력 — 클랜이 실제로 밴해온 '진짜 무서운 픽'
        mu_lines, weak_lines = [], []   # ⚔️ [v82.35] 라인 매치업 실적 / 우리 팀이 취약한 상대 픽
        _bp_v, _weak_ch = {}, {}        # 🎯 [2026-11-27] 사전 스코어링 재료(견제압력 %p · 우리 팀 취약도)
        try:
            _idx = _cidx or _clan_index()
            if mode == "ban":
                _bpm = _idx.get("bp") or {}
                for _pu in enemy_pus:
                    _bl = _bpm.get(_idx_pu(_idx, _pu))   # 🧬 견제압력도 사람 단위 키로 저장된다
                    if not _bl: continue
                    _e2 = _idx_ent(_idx, _pu)
                    _nm2 = str(_e2.get("name", "")).split("#")[0] or "상대"
                    bp_lines.append(f"- {_nm2}: " + " · ".join(
                        f"{x['champ']} +{x['targeted']}%p(z{x['z']})" for x in _bl[:3]))
                    for _x2 in _bl[:3]:
                        _bp_v[_x2["champ"]] = max(_bp_v.get(_x2["champ"], 0), int(_x2.get("targeted") or 0))
            for _pu in ally_pus:
                _l = _clan_line(_pu, _idx)
                if _l: clan_ally.append(_l)
                _s = _pair_txt(my_pu, _pu, _idx, "syn", 10)     # 동료: 10판↑만(랜덤 배정이라 노이즈 큼)
                if _s:
                    _e = _idx_ent(_idx, _pu)
                    syn_lines.append(f"- {str(_e.get('name','')).split('#')[0] or '동료'}와 함께: {_s}")
            for _pu in enemy_pus:
                # 🧬 [2026-11-27 지시 1️⃣] 밴 모드는 챔프 목록을 싣지 않는다 — 아래 [상대 팀 선수들이 잘 다루는 챔피언]과
                #   같은 목록을 두 번 넣으면 모델이 중복으로 읽고 근거가 흐려진다(밴 모드만 champs=False).
                _l = _clan_line(_pu, _idx, ep=_ep_by_pu.get(str(_pu).strip().lower(), ""), champs=(mode != "ban"))
                if _l: clan_enemy.append(_l)
            if lane_enemy_pu:
                _h = _pair_txt(my_pu, lane_enemy_pu, _idx, "h2h", 5)   # 맞대결: 5판↑만
                if _h:
                    _e = _idx_ent(_idx, lane_enemy_pu)
                    h2h_txt = f"{str(_e.get('name','')).split('#')[0] or '상대'} 상대 통산 {_h}"
            # ⚔️ [v82.35] 픽 차례 — 내 챔프폭 각각이 '이 라인 상대 챔프'에게 어땠는지
            if mode != "ban":
                _lc = (lane_enemy or "").split(" (")[0].strip()
                if _lc:
                    for _row_m in (_my_champ_pool(MY_RIOT_NAME[0]) or [])[:12]:
                        _c = _row_m[0]   # 🧬 최근성 가중치 열이 붙어도 읽히게(3·4열 모두 허용)
                        _t = _mu_txt(my_pu, _c, _lc, _idx)
                        if _t: mu_lines.append(f"- {_c}(으)로 {_lc} 상대: {_t}")
                    mu_lines.sort()
            # ⚔️ [v82.35] 밴 차례 — 우리 팀 확정 픽이 '어떤 상대 픽에 약한지'(그게 곧 밴 후보)
            else:
                _mu1 = _idx.get("mu1") or {}; _mu2 = _idx.get("mu2") or {}
                _seen_w = set()
                for _pu_a, (_ca, _pa) in zip(ally_pus, ally) if len(ally_pus) == len(ally) else []:
                    _e3 = _idx_ent(_idx, _pu_a)
                    _nm3 = str(_e3.get("name", "")).split("#")[0] or "팀원"
                    _cand = {}
                    for _k4, _v4 in _mu2.items():
                        _p4, _mc4, _oc4 = _k4
                        if _p4 == _pu_a and _mc4 == _ca and _v4[0] >= 4:
                            _cand[_oc4] = (_v4[0], _v4[1], (_v4[2] / _v4[0]) if len(_v4) > 2 else 0.0, "이 선수 이 챔프")
                    for _k5, _v5 in _mu1.items():
                        _mc5, _oc5 = _k5
                        if _mc5 == _ca and _v5[0] >= 5 and _oc5 not in _cand:
                            _cand[_oc5] = (_v5[0], _v5[1], (_v5[2] / _v5[0]) if len(_v5) > 2 else 0.0, "클랜 전체")
                    for _oc, (_n, _w, _td, _lab) in sorted(_cand.items(), key=lambda x: x[1][1] / max(1, x[1][0]))[:2]:
                        _wr = round(_w / _n * 100)
                        if _wr <= 40 and (_nm3, _oc) not in _seen_w:
                            _seen_w.add((_nm3, _oc))
                            _weak_ch[_oc] = max(_weak_ch.get(_oc, 0.0), 1.0 - _w / max(1, _n))   # 🎯 밴 가치 가중
                            _ex = ""
                            if abs(_td) >= 0.3:
                                _ex = f" · 그 판들 팀 전력 {abs(_td):.1f}티어 " + ("불리(승률이 낮은 이유가 이쪽일 수 있음)" if _td > 0 else "유리")
                            weak_lines.append(f"- {_nm3}({_ca})는 {_oc} 상대로 {_n}판 {_w}승 {_wr}% ({_lab}){_ex}")
        except Exception: pass
        # 🎯 [v82.40] 선픽 안전 추천 — 상대 예상 챔프 = 잠긴 상대 픽 + 상대 유저별 주력 2개
        safe_gen, safe_opp = "", ""
        try:
            _idx2 = _cidx or _clan_index()
            _opp_champs = set(c for c, _p in enemy)
            for _pu in enemy_pus:
                _e = _idx_ent(_idx2, _pu)
                for _ch, _cw in sorted((_e.get("champs") or {}).items(), key=lambda x: -x[1][0])[:2]:
                    if _cw[0] >= 3: _opp_champs.add(_ch)
            safe_gen, safe_opp = _safe_pick_txt(my_pu, _my_champ_pool(MY_RIOT_NAME[0]), _idx2, _opp_champs, my_pos)
        except Exception: pass
        bans = []
        for act_list in s_json.get("actions", []) or []:
            for act in (act_list if isinstance(act_list, list) else []):
                if isinstance(act, dict) and act.get("type") == "ban" and act.get("completed"):
                    c = _kor(act.get("championId"))
                    if c and c not in bans: bans.append(c)
        # 🎯 [2026-07-30 사장님 지적] 상대 서폿이 이미 확정인데 서폿 챔프를 밴 추천하던 오류.
        #    이미 채워진 자리의 챔프는 나올 수 없으니 밴 후보에서 빠져야 한다.
        #    (_e_filled·_e_open 은 위에서 포지션 확률 추론 때 이미 계산했다 — 여기서 다시 만들지 않는다)
        # 🎯 [2026-08-02] 토너먼트 드래프트(상대 익명 → 로비 로스터 폴백)에서는 '누가 픽했는지'를 못 맞춘다.
        #    대신 이미 채워진 자리의 사람은 어차피 끝났으므로, 그 포지션표가 붙은 챔프폭을 통째로 뺀다.
        if mode == "ban" and _e_filled:
            _keep = []
            for _nm6, _cs6 in enemy_pools:
                _m6 = re.search(r"\[이번 판 포지션:\s*([^\]]+)\]", str(_nm6))
                if _m6 and _m6.group(1).strip() in _e_filled: continue
                _keep.append((_nm6, _cs6))
            if len(_keep) != len(enemy_pools):
                print(f"[draft] 이미 픽 끝난 자리 {len(enemy_pools)-len(_keep)}명 챔프폭 제외 (채워짐: {','.join(_e_filled)})", flush=True)
            enemy_pools = _keep
        # 🚫 [2026-08-06 사장님 제보] 1페이즈에 밴한 챔프가 2페이즈 밴 추천에 또 나옴 — 픽과 같은 교훈:
        #    프롬프트 금지 규칙만으로는 안 막힌다. 이미 밴된 챔프를 후보 데이터(상대 챔프폭)에서 아예 뺀다.
        _dead_ch = set(bans) | {c for c, _ in ally} | {c for c, _ in enemy} | ({my_champ} if my_champ else set())
        if mode == "ban" and _dead_ch:
            enemy_pools = [(_h7, [_s7 for _s7 in _cs7 if _s7.split("(")[0].strip() not in _dead_ch])
                           for _h7, _cs7 in enemy_pools]
        # 🚫 [v83.94 → v83.95] 노밴 선언 챔프 — 밴할 수 없는 **1페이즈에서만** 밴 추천 후보에서 통째로 뺐다.
        #    [v82.41]에는 프롬프트 금지 문장만 있었고 사전 스코어링 보드에는 그대로 올라가서 추천에 떴다.
        #    노밴 챔프는 '상대가 실제로 꺼낼 확률이 높은 픽'이므로, 대신 그 챔프와 함께 나오면 위협적인
        #    시너지 챔프를 위협도 가산으로 올린다(내전 실측 우선 · 프로 조합 통계 보조).
        #    ⚠️ [2026-12-02 사장님] "1페이즈까지만 밴해" — 2페이즈는 밴 가능이라 노밴 챔프도 후보에 그대로 둔다.
        #    밴 페이즈 범위는 _NOBAN_BAN_PHASES 하나로 바뀐다 — 룰이 바뀌면 그 줄만 고치면 된다.
        _nb_list = [str(_c) for _c in (list(_NOBAN.get("decls") or []) if mode == "ban" else []) if str(_c or "").strip()]
        _nb_hard = _noban_ban_excluded(_nb_list, ban_phase)
        _nb_syn_map, _nb_syn_lines = {}, []
        if mode == "ban" and _nb_list:
            try:
                _nb_rank, _nb_disp = _noban_syn_meta(_nb_list)
                _nb_syn_map = _noban_syn_bonus_map(_nb_rank)
                _nb_syn_lines = _noban_syn_lines(_nb_rank, _nb_disp)
                if _nb_syn_lines:
                    print("[draft] 노밴 시너지 위협 — " + " / ".join(
                        f"{_nb_disp.get(d['champ']) or d['champ']}(+{d['bonus']:.2f})" for d in _nb_rank[:5]), flush=True)
            except Exception as _nse:
                print(f"[draft] 노밴 시너지 계산 실패(무시): {_nse}", flush=True)
        # 🔨 [2026-08-07 사장님 지시] 밴픽 퀴즈 표(클랜 집단 학습) — 이번 판 상대에게 찍힌 밴 표를 근거로 첨부
        quiz_lines = []
        _quiz_v = {}
        if mode == "ban":
            try:
                _qm = _quiz_pref_map()
                _enames = {str(_n9).split('[')[0].strip() for _n9, _cs9 in (enemy_pools or [])}
                for _pu9 in enemy_pus:
                    _e9 = _idx_ent(_cidx, _pu9)
                    if _e9.get("name"): _enames.add(str(_e9["name"]).split('#')[0].strip())
                for _nm9 in sorted(_enames):
                    for _c9, _v9, _h9, _r9, _w9 in _qm.get(tnorm(_nm9), [])[:3]:
                        if _v9 > 0: _quiz_v[_c9] = _quiz_v.get(_c9, 0) + int(_v9)   # 🎯 스코어링용 표 합계
                        if _c9 in _dead_ch or _v9 <= 0: continue
                        quiz_lines.append(f"{_nm9} ← {_c9} {_v9}표" + (f"·적중{_h9}" if _h9 else "")
                                          + (f"·최근30일 {_r9}표" if _r9 else "") + (f' — "{_w9}"' if _w9 else ""))
            except Exception: pass
        # 🎯 [2026-11-27 지시 1️⃣] 밴 후보 **사전 스코어링** — 등장확률(최근성·포지션 확률) × 위협도(승률·숙련·견제압력·
        #   퀴즈·우리 팀 취약매치업)를 파이썬에서 계산해 Top 8~10 + 핵심 수치를 넘긴다. 모델은 이 순서를 뒤집지 않고
        #   이유만 붙인다 — '왜 이 순서인가'가 프롬프트 문장이 아니라 숫자로 남는다(백테스트도 같은 함수로 잰다).
        ban_board, ban_score = [], []
        if mode == "ban" and _score_rows:
            try:
                _th_v = {}
                try:
                    _cm = {_clanstat_nc(_x.get("name")): _x for _x in ((_clanstat_meta() or {}).get("champions") or [])}
                    for _c in {r["champ"] for r in _score_rows}:
                        _x = _cm.get(_clanstat_nc(_c))
                        if _x and int(_x.get("n") or 0) >= 20: _th_v[_c] = float(_x.get("wr") or 0.5)
                except Exception: pass
                ban_score = _ban_candidates(_score_rows, ally_champs=[c for c, _p in ally], dead=_dead_ch,
                                            limit=_BAN_LIMIT, quiz=_quiz_v, bp=_bp_v, threat=_th_v, weak=_weak_ch,
                                            noban=[c for c in _nb_list if tnorm(c) in _nb_hard], noban_syn=_nb_syn_map)
                ban_board = _ban_board_lines(ban_score, quiz=_quiz_v, bp=_bp_v)
                if ban_board: print("[draft] 사전 스코어링 Top — " + " / ".join(
                    f"{c['champ']} {c['p_show']*100:.0f}%×{c['threat']:.2f}" for c in ban_score[:5]), flush=True)
            except Exception as _bse:
                print(f"[draft] 사전 스코어링 실패(무시): {_bse}", flush=True)

        # 🧩 [2026-11-27 지시 4️⃣] 조합 결핍 — 확정 픽 태그를 세서 '무엇이 없는가'를 숫자로 넘긴다(모델 눈대중 금지).
        _comp = []
        try: _comp = _comp_lines([c for c, _p in ally], [c for c, _p in enemy])
        except Exception as _ce: print(f"[draft] 조합 결핍 계산 실패(무시): {_ce}", flush=True)
        ctx = {"mode": mode, "pos": my_pos, "ally": ally, "enemy": enemy, "bans": bans,
               "enemy_filled_pos": _e_filled, "enemy_open_pos": _e_open,
               "enemy_names": [_n for _n, _cs in (enemy_pools or [])],   # 🗳️ 퀴즈 표 조회용
               "lane_enemy": lane_enemy, "enemy_pools": enemy_pools,
               "lane_cands": lane_cands, "lane_cands_rest": lane_cands_rest,   # 💡 [v83.32] 맞라이너 후보 분기
               "clan_ally": clan_ally, "clan_enemy": clan_enemy, "h2h": h2h_txt, "syn": syn_lines,
               "me": (my_pu or MY_RIOT_NAME[0] or ""),   # 🔐 [v82.34] 토큰-계정 결속용 식별자(공유 차단)
               "bp": bp_lines, "ally_desc": ally_desc, "enemy_desc": enemy_desc,
               "mu": mu_lines, "weak": weak_lines,   # ⚔️ [v82.35] 라인 매치업 / 우리 팀 취약 구도
               "ban_phase": ban_phase, "already_picked": my_already_picked,   # [v82.39] 설계B
               "safe_gen": safe_gen, "safe_opp": safe_opp,   # 🎯 [v82.40] 선픽 안전(일반/이 상대)
               "my_tier": tier_of(MY_RIOT_NAME[0]),   # P3·P4 — 내 내부티어에 맞는 밸류픽 배분
               "loff_good": ((_cidx or {}).get("loff_good_txt") or ""),   # 📊 저티어 오프롤 성과/함정픽(실측)
               "loff_bad": ((_cidx or {}).get("loff_bad_txt") or ""),
               "quiz": quiz_lines,   # 🔨 밴픽퀴즈 표(클랜 집단 학습, 밴 모드만)
               "ban_board": ban_board, "ban_score": ban_score,   # 🎯 [2026-11-27] 사전 스코어링 Top N + 수치
               "ep_probs": _ep_probs,   # 🧬 포지션 미확정 상대의 예상 포지션 확률
               "comp": _comp,   # 🧩 조합 결핍(픽 모드)
               "noban": list(_NOBAN.get("decls") or []),   # 🚫 이 판 노밴 선언(로비 채팅 감지)
               "noban_excluded": bool(_nb_hard),   # 🚫 이번 밴 페이즈에서 노밴 챔프를 후보에서 뺐나(1페이즈만)
               "noban_syn": _nb_syn_lines,        # 🤝 노밴 챔프와 함께 나오면 위협적인 시너지
               "pos_known": bool(my_pos and my_pos != "선택안함")}
        # 밴은 페이즈당 1회만(팀 밴 통째 추천) / 픽은 판 상태 바뀌면 갱신
        # [2026-07-25 사장님 제보 수정] 서명에 게임 식별자 포함 — 닷지·다음 게임에서 같은 서명("banphase1")으로
        #   오인돼 추천이 안 뜨던 문제 해결(gameId 없으면 10분 창 폴백으로라도 게임 간 구분).
        _sid = _sid_now
        _DRAFT_OVL["gid"] = _sid; _DRAFT_OVL["pos"] = my_pos   # 오버레이 포지션 칩 표시·클릭용
        if mode == "ban":
            sig = f"{_sid}|banphase{ban_phase}"
        else:
            sig = f"{_sid}|pick|{my_pos}|{','.join(c for c,_ in ally)}|{','.join(c for c,_ in enemy)}|{','.join(sorted(bans))}"
        if sig in _DRAFT_SEEN:                 # 같은 상황 재호출 금지(폴링이 초당 여러 번 도니 필수)
            # 🧟 [v83.13] 죽은 시도 부활 — 서명은 소비됐는데 20초가 지나도록 화면에 아무 추천도 없다면
            #    그 시도는 어딘가에서 죽은 것이다(예외·무응답). 서명을 풀어 이번 폴링에서 다시 간다.
            #    '밴 추천이 한 판 내내 하나도 안 뜨는' 상태가 구조적으로 불가능해진다.
            with gui_lock: _adv_now = str(gui_data.get("draft_advice") or "").strip()
            if (mode == "ban" and not _DRAFT_BUSY[0] and not _adv_now
                    and time.time() - _DRAFT_TRY_TS.get(sig, 0) > 20):
                _DRAFT_SEEN.discard(sig)
                print(f"[coach-trig] 죽은 시도 부활 — {sig} 재시도", flush=True)
            else:
                return
        _DRAFT_SEEN.add(sig); _DRAFT_TRY_TS[sig] = time.time()
        if len(_DRAFT_SEEN) > 200: _DRAFT_SEEN.clear(); _DRAFT_TRY_TS.clear()

        def _work():
            _DRAFT_BUSY[0] = True
            try:
                with gui_lock:
                    gui_data["draft_advice"] = "🚫 밴 분석 중…" if mode == "ban" else "🧠 픽 분석 중…"
                    gui_data["draft_advice_ts"] = time.time()
                txt = _draft_advise(ctx, _my_champ_pool(MY_RIOT_NAME[0], pos=(ctx.get("pos") if ctx.get("pos_known") else "")))
                # 🧭 [2026-09-09] 픽 추천인데 내 포지션을 못 잡았으면 카드 첫 줄에 안내(칩을 눌러 지정)
                try:
                    if mode == "pick" and txt and not ctx.get("pos_known") and not str(txt).lstrip().startswith(("⚠️", "⏳", "🔐", "✅")):
                        _l0, _r0 = (str(txt).split("\n", 1) + [""])[:2]
                        txt = _l0 + "\n⚠️ 내 포지션 미확정 — 카드 위 포지션 버튼을 눌러 주세요\n" + _r0
                except Exception: pass
                # 🚫 [2026-08-06 사장님 제보] 데이터에서 빼도 모델이 일반 지식으로 죽은 챔프(이미 밴·픽)를
                #    추천할 수 있다 — 응답에서 해당 줄을 잘라내는 최종 방어. 요약부의 "N. 챔프 — 이유" 줄만 손댄다.
                try:
                    if mode == "ban" and txt and not str(txt).lstrip().startswith(("⚠️", "⏳", "🔐", "✅")):
                        _sum8, _rea8 = _split_reason(txt)
                        _keep8, _cut8 = _cut_ban_lines(_sum8.split("\n"), dead=_dead_ch, noban=_nb_hard)
                        if _cut8:
                            print(f"[coach] 밴 불가·죽은 챔프 추천 {len(_cut8)}건 제거: {', '.join(_cut8)}", flush=True)
                            txt = "\n".join(_keep8) + ((f"\n{_REASON_SEP}\n" + _rea8) if _rea8 else "")
                except Exception: pass
                # 🗒️ [2026-07-30] 코치가 실제로 뭐라고 답했는지 로그에 남긴다.
                #    화면은 잠깐 뜨고 사라져 사후 검증이 불가능했다 — 규칙을 고치려면 실제 답을 봐야 한다.
                try:
                    _opp_n = sum(1 for _n, _cs in (ctx.get("enemy_pools") or []) if _cs)
                    print(f"[coach] {mode}{ban_phase if mode == 'ban' else ''} "
                          f"내포지션={ctx.get('pos')} 상대확정={ctx.get('enemy_filled_pos')} "
                          f"빈자리={ctx.get('enemy_open_pos')} 상대전적붙은인원={_opp_n}\n"
                          f"{str(txt or '(빈 응답)')}\n[coach] ----", flush=True)
                except Exception: pass
                # 📊 [v82.34] 추천 챔프 보관 — 내가 실제로 확정하는 순간 대조해 기록(경고문구는 제외)
                try:
                    if txt and not str(txt).lstrip().startswith(("⚠️", "⏳", "🔐", "✅")):
                        _rc = _parse_rec_champs(_split_reason(txt)[0])   # 근거 줄의 번호를 챔프로 오인하지 않게 요약부만
                        if _rc: _COACH_LAST[mode] = {"rec": _rc, "ts": time.time(),
                                                     "sent": False, "who": ctx.get("me") or ""}
                except Exception: pass
                # 🔁 [2026-07-31] '잠시 후 다시 시도' 문구도 정상 답변으로 취급해 서명을 안 지우던 탓에
                #    그 판은 끝까지 재시도가 안 됐다(2페이즈 밴 무응답의 체감 증상).
                #    만료·한도·토큰공유(⏳🔐/구독)는 재시도해도 소용없으니 제외한다.
                _transient = (not txt) or str(txt).lstrip().startswith(
                    ("⚠️ 스해분PRO: 잠시 후", "⚠️ 스해분PRO: 서버 연결", "⚠️ 스해분PRO: 응답이 늦어"))
                try:
                    if txt and not _transient and not str(txt).lstrip().startswith(("⚠️", "⏳", "🔐", "✅")): _draft_prefetch_all(txt)
                except Exception: pass
                with gui_lock:
                    if txt and not _transient:
                        _hdr = (f"🚫 {ban_phase}페이즈 밴 추천" if mode == "ban" else "🧠 AI 픽 추천")
                        gui_data["draft_advice"] = f"{_hdr}\n{txt}"
                    elif _transient:
                        gui_data["draft_advice"] = ("⚠️ 추천 생성 실패 — 잠시 후 자동 재시도합니다"
                                                     if (load_claude_key() or _coach_token()) else "")
                        _DRAFT_SEEN.discard(sig)   # 서명 철회 → 다음 폴링에서 실제로 재시도
                    gui_data["draft_advice_ts"] = time.time()
            except Exception: pass
            finally: _DRAFT_BUSY[0] = False
        threading.Thread(target=_work, daemon=True).start()
    except Exception:
        # [v83.13] 이 함수 안 예외는 그동안 소리 없이 사라졌다 — 원인 추적이 불가능했다. 30초에 한 번만 남긴다.
        try:
            import traceback as _tb
            if time.time() - _DRAFT_TRY_TS.get("__err__", 0) > 30:
                _DRAFT_TRY_TS["__err__"] = time.time()
                print("[coach-trig] tick 예외:\n" + _tb.format_exc(), flush=True)
        except Exception: pass

_TIER_BASE = {"IRON":0,"BRONZE":400,"SILVER":800,"GOLD":1200,"PLATINUM":1600,"EMERALD":2000,
              "DIAMOND":2400,"MASTER":2800,"GRANDMASTER":2800,"CHALLENGER":2800}
_DIV = {"IV":0,"III":1,"II":2,"I":3}
def _rank_score(tier, rank, lp):
    """티어+디비전+LP → MMR 대용 사다리 점수(실력순서 단조)."""
    base = _TIER_BASE.get((tier or "").upper())
    if base is None: return None
    if (tier or "").upper() in ("MASTER","GRANDMASTER","CHALLENGER"): return base + int(lp or 0)
    return base + _DIV.get((rank or "").upper(), 0) * 100 + min(int(lp or 0), 99)

_PREV_SEASON_CACHE = {}   # {tnorm(name): (name, tier_str, score)} — 이번 세션 LCU에서 캡처한 직전시즌
def _prev_season_from_ranked(rj):
    """LCU ranked-stats json → 솔로랭크 직전 1시즌(마감) '티어문자열, 점수'. 없으면 (None,None).
    ⚠️ 최상위 highestPreviousSeasonEndTier 등은 플렉스 등 다른 큐 데이터가 섞여 들어올 수 있어
    반드시 queueMap.RANKED_SOLO_5x5 안쪽 값만 사용(실제 클라 응답으로 검증됨, 2026-07-01)."""
    if not isinstance(rj, dict): return None, None
    solo = ((rj.get("queueMap") or {}).get("RANKED_SOLO_5x5")) or {}
    for tk, dk in (("previousSeasonEndTier", "previousSeasonEndDivision"),
                   ("previousSeasonHighestTier", "previousSeasonHighestDivision")):
        t = str(solo.get(tk) or "").upper().strip()
        d = str(solo.get(dk) or "").upper().strip()
        if t and t not in ("NONE", "UNRANKED", ""):
            sc = _rank_score(t, d, 0)
            if sc is not None: return (f"{t} {d}".strip(), sc)
    return None, None

def _fetch_summoner_profile(base, puuid, headers):
    """summoner-v4 by-puuid → dict(profileIconId·summonerLevel·id) 또는 None. 429 면 Retry-After(최대 10초) 1회 재시도."""
    for _att in range(2):
        try:
            sr = requests.get(f"{base}/lol/summoner/v4/summoners/by-puuid/{puuid}", headers=headers, timeout=8)
        except Exception:
            return None
        if sr.status_code == 200:
            try: return sr.json() or None
            except Exception: return None
        if sr.status_code == 429 and _att == 0:
            try: _ra = float(sr.headers.get("Retry-After", 5))
            except Exception: _ra = 5
            time.sleep(min(max(_ra, 1), 10)); continue
        return None
    return None

def _riot_get(url, headers, timeout=8):
    """Riot API GET — 429 는 Retry-After(기본 3초, 2~10초로 자름)만큼 기다려 최대 2회,
       타임아웃·연결실패·5xx 는 1회만 짧게 재시도한다.
       🔁 [v83.77 사장님 제보 '천쇄참월 솔랭이 언랭'] 예전엔 429 한 번에 바로 None 이 돼 그 사람 행이
          시트에서 통째로 빠졌다. 404(없는 롤닉) 등 확정 응답은 재시도 없이 그대로 돌려주고,
          끝내 실패하면 None(호출부가 '조회 실패'로 판단)."""
    _n429 = _ntmp = 0
    while True:
        try:
            r = requests.get(url, headers=headers, timeout=timeout)
        except Exception:
            if _ntmp >= 1: return None
            _ntmp += 1
            time.sleep(1.0); continue
        if r.status_code == 429 and _n429 < 2:
            _n429 += 1
            try: _ra = float(r.headers.get("Retry-After", 3))
            except Exception: _ra = 3.0
            time.sleep(min(max(_ra, 2.0), 10.0)); continue
        if 500 <= r.status_code < 600 and _ntmp < 1:
            _ntmp += 1
            time.sleep(1.5); continue
        return r

def fetch_solo_rank_by_riotid(riot_id, key, region="kr", routing="asia"):
    """롤닉#태그 → account-v1로 진짜 PUUID 해석 → 솔랭. (시트 PUUID는 LCU형식이라 직접 못 씀)
       실패(429·타임아웃·키 만료 등)는 None, 정상 200 응답에 솔랭 전적이 없을 때만 UNRANKED."""
    try:
        if "#" not in str(riot_id): return None
        import urllib.parse
        gn, tl = str(riot_id).rsplit("#", 1)
        h = {"X-Riot-Token": key}
        ar = _riot_get(f"https://{routing}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/"
                       f"{urllib.parse.quote(gn.strip())}/{urllib.parse.quote(tl.strip())}", h, timeout=8)
        if ar is None or ar.status_code != 200: return None
        puuid = ar.json().get("puuid")
        if not puuid: return None
        b = f"https://{region}.api.riotgames.com"
        # 🖼 [P-5] 프로필 아이콘·롤 레벨 — 같은 PUUID 로 summoner-v4 1회(실패해도 솔랭은 그대로 진행)
        prof = {}
        sj = _fetch_summoner_profile(b, puuid, h)
        if sj: prof = {"icon": sj.get("profileIconId"), "level": sj.get("summonerLevel")}
        r = _riot_get(f"{b}/lol/league/v4/entries/by-puuid/{puuid}", h, timeout=8)
        if r is None or r.status_code != 200:   # 폴백: summoner-v4 → by-summoner
            if not sj or not sj.get("id"): return None
            r = _riot_get(f"{b}/lol/league/v4/entries/by-summoner/{sj.get('id')}", h, timeout=8)
            if r is None or r.status_code != 200: return None
        for e in r.json():
            if e.get("queueType") == "RANKED_SOLO_5x5":
                t, rk, lp = e.get("tier"), e.get("rank"), e.get("leaguePoints", 0)
                w, l = e.get("wins", 0), e.get("losses", 0)
                return {"tier": t, "rank": rk, "lp": lp, "wins": w, "losses": l, "score": _rank_score(t, rk, lp), **prof}
        return {"tier": "UNRANKED", "score": None, **prof}
    except Exception: return None

def _carry_profile_icons(out, prev_rows):
    """🖼 [P-5] out(헤더 포함)의 아이콘·레벨 칸이 비었으면 이전 SOLO_RANK 의 같은 닉 값으로 채운다(제자리 수정)."""
    try:
        if not prev_rows: return
        ph = prev_rows[0]
        if "아이콘" not in ph: return
        ii = ph.index("아이콘"); li = ph.index("레벨") if "레벨" in ph else -1
        prev = {}
        for r in prev_rows[1:]:
            if r and len(r) > ii and str(r[ii]).strip():
                prev[tnorm(r[0])] = (r[ii], r[li] if 0 <= li < len(r) else "")
        for row in out[1:]:
            if len(row) >= 9 and str(row[7]).strip() == "":
                p = prev.get(tnorm(row[0]))
                if p: row[7] = p[0]; row[8] = row[8] if str(row[8]).strip() else p[1]
    except Exception:
        pass

def update_solo_ranks():
    """내부티어 보유 클랜원 솔랭을 롤닉으로 조회해 SOLO_RANK 시트에 저장.
       매칭 키 = tnorm(닉네임). (LCU PUUID는 녹화 세션마다 불안정해 못 씀 — 티어와 동일하게 이름 기반)."""
    key = load_riot_key()
    if not key or not global_spreadsheet: return
    # 시트에서 {tnorm(게임닉): 롤닉#태그} 맵 (소환사명 = 풀 롤닉#태그)
    # 🧭 [2026-09-09 사장님 제보 '카무사리 솔랭이 한 달째 그대로'] 예전엔 닉별 '첫 등장' 롤닉#태그를 잡고
    #    현재 닉이 없으면 별칭(옛 닉)으로 폴백했다 — 닉변한 사람은 옛 롤닉(귤갓입니다#KR1)으로 계속 조회돼
    #    옛 기록(에메랄드)에 멈춰 있었다(현재 카무사리#귤갓 마스터). 이제 닉마다 '가장 최근 판'의 롤닉#태그와
    #    그 날짜를 들고, 현재 닉·별칭 후보를 최근 판 순으로 정렬해 조회한다(실패하면 다음 후보).
    rid_map = {}      # tnorm(닉) -> (마지막 등장 날짜, 롤닉#태그)
    try:
        rows0 = get_sheet_data_cached(global_spreadsheet.worksheet("CLASSIC_NORMAL"), force=True)
        h0 = rows0[0]; ni = h0.index("소환사명"); di = h0.index("날짜") if "날짜" in h0 else -1
        for r in rows0[1:]:
            if len(r) > ni:
                rid = str(r[ni]).strip()
                if "#" in rid:
                    k = tnorm(rid)
                    dt = str(r[di]).strip() if 0 <= di < len(r) else ""
                    if k and (k not in rid_map or dt >= rid_map[k][0]): rid_map[k] = (dt, rid)
    except Exception: pass
    with gui_lock:
        gstats = dict(gui_data.get("hof_classic", {}).get("global_stats", {}).get("전체 (ALL)", {}))
        aliases = dict(gui_data.get("hof_classic", {}).get("aliases", {}))
    out = [["닉네임","티어","LP","솔랭승","솔랭패","점수","갱신","아이콘","레벨"]]   # 🖼 [P-5] 아이콘·레벨은 맨 뒤(기존 열 순서 불변)
    # 🔗 LINK_ACCOUNT(부계·계정 이전·닉변 통합) 그룹 — PUUID 별칭만으론 못 잇는 케이스(닉변 직후 PUUID 가 바뀐
    #    카무사리#귤 갓 ← 귤갓입니다#KR1 ← 귤 갓#Gyul)를 같은 사람으로 묶어 후보에 넣는다.
    _grp = {}
    try:
        for _sub, _main in (global_alt_map or {}).items():
            _g = _grp.setdefault(tnorm(_main), {tnorm(_main)}); _g.add(tnorm(_sub)); _grp[tnorm(_sub)] = _g
    except Exception: pass
    # 🛡️ [v83.77 사장님 제보 '천쇄참월#天鎖斬月1 이 언랭'] — 시트를 지우기 전에 기존 SOLO_RANK 스냅샷을 먼저 떠 둔다.
    #    예전엔 이걸 루프가 끝난 뒤(=조회 다 실패한 뒤)에 읽어서, 429·타임아웃으로 None 이 된 사람은
    #    out 에 아무 행도 못 들어가고 clear+update 로 시트에서 통째로 사라졌다(카드엔 '언랭').
    #    이제 그런 사람은 이 스냅샷의 유효한(점수 있는) 이전 행을 그대로 살린다.
    try:
        try: ws = global_spreadsheet.worksheet("SOLO_RANK")
        except Exception: ws = global_spreadsheet.add_worksheet(title="SOLO_RANK", rows="400", cols="9")
    except Exception as _we:
        print(f"[solo] SOLO_RANK 접근 실패: {type(_we).__name__}", flush=True)
        return
    try:
        _prev_rows = get_sheet_data_cached(ws, force=True) or []
        _prev_n = max(0, len([r for r in _prev_rows[1:] if r and str(r[0]).strip() and len(r) > 5 and str(r[5]).strip()]))
    except Exception:
        _prev_rows, _prev_n = [], 0
    _prev_keep = {}     # tnorm(닉) -> 이전 행(9열로 맞춤). 점수 없는 행(진짜 언랭)은 보존 대상 아님
    try:
        for _r in _prev_rows[1:]:
            if not _r or len(_r) <= 5 or not str(_r[0]).strip() or not str(_r[5]).strip(): continue
            _row9 = [str(c) if c is not None else "" for c in list(_r)[:9]]
            _row9 += [""] * (9 - len(_row9))
            _prev_keep[tnorm(_r[0])] = _row9
    except Exception: _prev_keep = {}
    _kept = []
    _renamed = []
    for _pk, s in gstats.items():
        nm = s.get("name", "")
        if not tier_of(nm): continue
        _names = [nm] + list(aliases.get(_pk, ()))            # 현재 닉 + 과거 닉(PUUID 별칭)
        for _n in list(_names):
            for _m in _grp.get(tnorm(_n), ()):                  # + LINK_ACCOUNT 그룹 멤버
                if _m not in [tnorm(x) for x in _names]: _names.append(_m)
        _cands = []
        for _n in _names:                                       # 최근 판 순으로 조회
            _e = rid_map.get(tnorm(_n))
            if _e and _e[1] not in [c[1] for c in _cands]: _cands.append(_e)
        _cands.sort(key=lambda x: x[0], reverse=True)
        if not _cands: continue
        rk, rid = None, ""
        for _dt, rid in _cands:
            rk = fetch_solo_rank_by_riotid(rid, key)
            if rk: break
            time.sleep(1.3)
        if rk is None:
            # 🔁 조회 실패(429·타임아웃·키 만료·네트워크) — 이전 유효 행이 있으면 그대로 보존한다.
            #    (실제 200 UNRANKED 응답은 rk 가 dict 로 오므로 여기로 오지 않는다.)
            _pr = _prev_keep.get(tnorm(nm))
            if _pr:
                out.append(list(_pr)); _kept.append(nm)
            time.sleep(1.3)
            continue
        if len(_cands) > 1 and tnorm(rid) != tnorm(nm): _renamed.append(f"{nm}→{rid}")
        _ic = rk.get("icon")
        _lv = rk.get("level")
        if rk and rk.get("score") is not None:
            out.append([nm, f"{rk['tier']} {rk.get('rank','')}".strip(), rk.get("lp",0),
                        rk.get("wins",0), rk.get("losses",0), rk["score"],
                        time.strftime("%Y-%m-%d %H:%M"),
                        "" if _ic is None else _ic, "" if _lv is None else _lv])
        else:
            # 🖼 [P-5] 언랭도 아이콘·레벨은 남긴다 — 점수 칸이 비어 있어 솔랭 소비처(웹·분석기·툴링)는 모두 이 행을 건너뛴다
            #    [v83.77] 실제 UNRANKED 응답이면 아이콘을 못 받았어도 행은 남긴다(이전 티어를 살리면 거짓이 된다).
            out.append([nm, "UNRANKED", "", "", "", "", time.strftime("%Y-%m-%d %H:%M"), "" if _ic is None else _ic, "" if _lv is None else _lv])
        time.sleep(1.3)   # rate limit
    # 🛡️ [v82.48 사장님 제보 — 시트 전멸 사고 방지] 예전엔 조회 결과와 무관하게 clear+덮어쓰기라,
    #    Riot API 키 만료·네트워크 실패로 전건 조회가 실패하면 SOLO_RANK가 헤더만 남고 통째로 비워졌다.
    #    ① 수집 0건이면 아예 쓰지 않음 ② 기존 대비 절반 미만으로 급감해도 보류(부분 실패 보호).
    try:
        _new_n = len([r for r in out[1:] if str(r[5]).strip() != ""])   # 솔랭 점수 있는 행만(언랭 아이콘 행 제외)
        if _new_n <= 0:
            print("[solo] 수집 0건 — 기존 SOLO_RANK 보존(덮어쓰기 취소). Riot API 키 만료 여부 확인 필요", flush=True)
            return
        _carry_profile_icons(out, _prev_rows)   # 🖼 [P-5] 이번에 못 받은 아이콘·레벨은 이전 값 유지
        if _prev_n >= 10 and _new_n < _prev_n * 0.5:
            print(f"[solo] 수집 급감({_prev_n}→{_new_n}) — 부분 실패로 보고 덮어쓰기 보류", flush=True)
            return
        try:   # 🖼 [P-5] 기존 탭은 7열 — 9열 쓰기 전에 격자 확장(모자라면 update 가 grid limits 로 실패)
            if getattr(ws, "col_count", 9) < 9: ws.add_cols(9 - ws.col_count)
            if getattr(ws, "row_count", len(out)) < len(out): ws.add_rows(len(out) - ws.row_count + 20)
        except Exception as _ge:
            print(f"[solo] SOLO_RANK 격자 확장 실패: {type(_ge).__name__}", flush=True)
        ws.clear(); ws.update(out)
        invalidate_sheet_cache("SOLO_RANK")
        print(f"[solo] SOLO_RANK 갱신 {_new_n}명"
              + (f" · 조회 실패로 이전 값 유지 {len(_kept)}명: {', '.join(_kept[:8])}" if _kept else "")
              + (f" · 최근 롤닉으로 조회 {len(_renamed)}명: {', '.join(_renamed[:8])}" if _renamed else ""), flush=True)
    except Exception as _se:
        print(f"[solo] SOLO_RANK 기록 실패: {type(_se).__name__}", flush=True)

def solo_rank_engine():
    """시작 90초 후 + 12시간마다 솔랭 갱신(키 없으면 no-op).
       🛡️ [v82.48] 갱신 대상은 gui_data['hof_classic'] 집계에서 뽑는데, 시작 직후엔 아직 비어 있을 수 있다.
          예전엔 그 상태로 돌면 대상 0명 → 시트를 헤더만 남기고 비우는 사고가 났다(위 가드로 이중 방어).
          여기서는 집계가 준비될 때까지 최대 10분 대기 후 시작한다."""
    time.sleep(90)
    for _ in range(60):
        try:
            with gui_lock:
                _ready = bool(gui_data.get("hof_classic", {}).get("global_stats", {}).get("전체 (ALL)"))
            if _ready: break
        except Exception: pass
        time.sleep(10)
    while True:
        try:
            if load_riot_key() and global_spreadsheet: update_solo_ranks()
        except Exception: pass
        time.sleep(12 * 3600)

# ===== 📋 PEAK_SEASONS 누락 알림(반자동, 호스트 전용) — [2026-07-16 사장님 지시] =====
#   과거 3시즌 최고티어(PEAK_SEASONS)는 op.gg를 보고 사람이 직접 입력하는 수동 스냅샷(자동 측정 소스 없음).
#   새 클랜원이 들어오면 그 사람만 아직 PEAK_SEASONS에 없으므로, '누구를 측정해야 하는지' 목록을 뽑아
#   HOST_NOTICE 채널로 알린다. (측정 자체는 사장님이 op.gg 보고 입력 → 이미 있는 사람은 재측정 불필요)
_PEAK_NOTIFIED = None    # tnorm(닉네임) 집합 — 이미 파악/알린 사람. None=미로딩. 파일 없으면 '첫 실행=기준선'.
_PEAK_NOTIFIED_FILE = os.path.join(CONFIG_DIR, 'peak_notified.json')

def _load_peak_notified():
    """[2026-07-16 사장님 지시=선택지2] 기준선 방식 — 파일 존재하면 True(기준선 있음), 없으면 False(첫 실행)."""
    global _PEAK_NOTIFIED
    if _PEAK_NOTIFIED is not None: return True
    try:
        with open(_PEAK_NOTIFIED_FILE, encoding='utf-8') as f:
            _PEAK_NOTIFIED = set(json.load(f))
        return True                                  # 파일 있음 = 기준선 이미 설정됨
    except Exception:
        _PEAK_NOTIFIED = set()
        return False                                 # 파일 없음 = 최초 실행(현 미측정자를 기준선으로 시드)

def _save_peak_notified():
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(_PEAK_NOTIFIED_FILE, 'w', encoding='utf-8') as f:
            json.dump(sorted(_PEAK_NOTIFIED), f, ensure_ascii=False)
    except Exception: pass

def _fow_scrape_peak(riot_id, top_n=3):
    """[2026-07-16 사장님 지시] fow.lol에서 최근 top_n 시즌 '솔로랭크 최고기록(LP포함)' 중 최고점 스크랩.
       → {tier_str,season,score,detail}. 실패(404·솔로없음·네트워크) 시 None. op.gg 수동측정의 2800 눌림 해결."""
    import re as _re, urllib.parse as _up, urllib.request as _ur
    if "#" not in str(riot_id): return None
    nm, tg = str(riot_id).rsplit("#", 1)
    u = "https://www.fow.lol/find/kr/" + _up.quote(nm.strip() + "-" + tg.strip())
    html = None
    for _a in range(2):                                   # 503/타임아웃 1회 재시도
        try:
            html = _ur.urlopen(_ur.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}),
                               timeout=12).read().decode("utf-8", "ignore"); break
        except Exception: time.sleep(4)
    if not html: return None
    badges = _re.findall(r"tipsy_live'\s+tipsy='([^']*)'>(S[^<]*)</DIV>", html)   # 시즌 뱃지(최신순)
    seasons = []
    for tip, label in badges:
        if "솔로랭크" not in tip: continue
        m = _re.search(r"최고 기록:\s*([A-Z]+)\s+([IV]+)\s*-\s*(\d+)", tip.split("<HR>")[0])   # 솔로 섹션(첫 HR 전)
        if not m: continue
        t, d, lp = m.group(1), m.group(2), int(m.group(3))
        seasons.append((label.split(":")[0].strip().replace(" ", ""), t, d, lp, _rank_score(t, d, lp)))
    if not seasons: return None
    recent = seasons[:top_n]
    best = max(recent, key=lambda x: x[4] or 0)
    _dn = {"I": "1", "II": "2", "III": "3", "IV": "4"}
    return {"tier_str": (best[1].lower() + " " + _dn.get(best[2], "")).strip(), "season": best[0], "score": best[4],
            "detail": " / ".join(f"{s[0]}:{s[1].lower()} {_dn.get(s[2],'')}({s[4]})" for s in recent)}

def _peak_append_rows(rows):
    """PEAK_SEASONS 끝에 행 추가(서비스계정). rows=[[닉네임,차트닉,최고티어,최고시즌,점수,상세,측정일],...]."""
    if not rows: return True
    try:
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/spreadsheets",
                 "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(resource_path('credentials.json.json'), scope)
        tok = creds.get_access_token().access_token
        u = ("https://sheets.googleapis.com/v4/spreadsheets/" + DOCUMENT_ID +
             "/values/PEAK_SEASONS!A1:G1:append?valueInputOption=RAW&insertDataOption=INSERT_ROWS")
        r = requests.post(u, headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
                          data=json.dumps({"values": rows}), timeout=30)
        return r.status_code == 200
    except Exception as e:
        print(f"[peak] PEAK 추가 실패: {e}", flush=True); return False

def _peak_missing_check():
    """CLAN_TIERS(로스터) − PEAK_SEASONS(측정완료) = 미측정 신규 인원 → fow.lol 자동 스크랩→PEAK 추가.
       연동없음·fow미확인은 HOST_NOTICE로 '수동 필요' 안내. 읽기는 공개 gviz(할당량0). 호스트 1대만."""
    import csv as _csv, io as _io, urllib.parse
    if not load_bot_token(): return                       # 호스트 1대만
    # [2026-07-21 사장님 지시] 과거티어 자동측정 결과는 설명서 채널(HOST_NOTICE) → 데이터처리소(DATA)로 이동. DATA 미설정 시 기존 채널 폴백.
    url = DATA_WEBHOOK_URL if (DATA_WEBHOOK_URL and not DATA_WEBHOOK_URL.startswith("여기에")) else HOST_NOTICE_WEBHOOK_URL
    if not url or url.startswith("여기에"): return          # 웹훅 미설정이면 조용히 skip
    # ① 측정 완료 집합(PEAK_SEASONS)
    try:
        prows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, sheet="PEAK_SEASONS", headers=1, timeout=8))))
    except Exception: return
    if not prows or "닉네임" not in prows[0]: return         # 시트 못 읽으면(일시 오류) 이번 주기 skip — 오탐 방지
    pni = prows[0].index("닉네임")
    have = {tnorm(r[pni]) for r in prows[1:] if len(r) > pni and r[pni].strip()}
    if not have: return                                   # 빈 시트로 읽히면(잘림 등) 전원 오탐 위험 → skip
    # ② 클랜 로스터(CLAN_TIERS) — 내부티어 보유자 = 측정 대상
    try:
        crows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, gid=CLAN_TIERS_GID, timeout=8))))
    except Exception: return
    if not crows or (crows[0][0] if crows[0] else "").strip() != "닉네임": return
    roster = [r[0].strip() for r in crows[1:] if r and r[0].strip()]
    if len(roster) < 100: return                          # gviz 잘림 등 이상 → 전체쓰기 사고 방지(1회 원칙)
    # ③ 롤닉#태그 맵(fow 조회용) — 기존 PEAK 닉네임(태그포함) + CLASSIC_NORMAL·KIWI_KIWI 소환사명(공개 csv)
    rid = {}
    for r in prows[1:]:                                   # 기존 PEAK 닉네임에 태그가 있으면 우선 활용
        if len(r) > pni and "#" in str(r[pni]):
            k = tnorm(r[pni])
            if k and k not in rid: rid[k] = str(r[pni]).strip()
    for _sh in ("CLASSIC_NORMAL", "KIWI_KIWI"):
        try:
            rows0 = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, sheet=_sh, headers=1, timeout=8))))
            if rows0 and "소환사명" in rows0[0]:
                si = rows0[0].index("소환사명")
                for r in rows0[1:]:
                    if len(r) > si and "#" in str(r[si]):
                        k = tnorm(r[si])
                        if k and k not in rid: rid[k] = str(r[si]).strip()
        except Exception: pass
    # ④ 미측정 = 로스터에 있지만 PEAK에 없음.
    missing = [nm for nm in roster if tnorm(nm) not in have]
    # [선택지2=기준선] 최초 실행(파일 없음)이면 '현재 미측정 전원'을 조용히 기준선으로 시드 → 알림 X.
    #   이후부터 새로 생긴 미측정자(=신규 인원)만 알린다. 유효한 읽기(위 가드 통과) 뒤에만 시드해 오탐 방지.
    if not _load_peak_notified():
        for nm in missing: _PEAK_NOTIFIED.add(tnorm(nm))
        _save_peak_notified()
        print(f"[peak] 기준선 설정 — 현재 미측정 {len(missing)}명 조용히 시드(이후 신규 인원만 알림)", flush=True)
        return
    fresh = [nm for nm in missing if tnorm(nm) not in _PEAK_NOTIFIED]
    if not fresh: return
    batch = fresh[:8]                                     # 이번 주기 처리량 제한(fow 부하·쿼터 안전)
    today = time.strftime("%Y-%m-%d %H:%M") + " (fow)"
    auto_rows = []; auto_done = []; manual = []
    for nm in batch:
        r_id = rid.get(tnorm(nm))
        if not r_id:
            manual.append((nm, None)); continue          # 연동 없음 → 수동
        res = _fow_scrape_peak(r_id)
        time.sleep(3)                                     # fow 예의상 간격
        if res and res.get("score") and 500 <= int(res["score"]) <= 4000:
            auto_rows.append([r_id, nm, res["tier_str"], res["season"], str(res["score"]), res["detail"], today])
            auto_done.append((nm, res))
        else:
            manual.append((nm, r_id))                     # 404·솔로기록없음 → 수동
    wrote = _peak_append_rows(auto_rows)
    if wrote:                                             # 시트 반영 성공 시에만 처리완료 마킹(실패 시 다음 주기 재시도)
        for nm in batch: _PEAK_NOTIFIED.add(tnorm(nm))
        _save_peak_notified()
    # ⑤ 결과 알림(HOST_NOTICE)
    lines = ["📋 **[과거티어 자동 측정]** 신규 인원 처리 결과 (fow.lol · 최근 3시즌 솔로 최고)"]
    if auto_done:
        lines.append(f"✅ **{len(auto_done)}명 자동 측정 완료** — PEAK_SEASONS에 바로 반영됐어요:")
        for nm, res in auto_done: lines.append(f"• {nm} — **{res['tier_str'].upper()}** ({res['score']}점)")
    if manual:
        lines.append(f"✍️ **{len(manual)}명 수동 필요** (fow 미확인·연동 없음) — op.gg/fow 확인 후 시트 입력:")
        for nm, r_id in manual[:20]: lines.append(f"• {nm}" + (f"  (`{r_id}`)" if r_id else "  (연동 없음)"))
    lines.append("-# 새 인원당 1회 처리 · 자동 측정 실패분만 수동으로 채워주시면 돼요")
    try: requests.post(url, json={"content": "\n".join(lines)[:1990]}, timeout=8)
    except Exception: pass
    print(f"[peak] 자동측정 {len(auto_done)} · 수동필요 {len(manual)} · 시트반영 {wrote}", flush=True)

def peak_missing_engine():
    """시작 4분 후 + 6시간마다 PEAK_SEASONS 누락 점검(호스트 전용·공개 읽기)."""
    time.sleep(240)
    while True:
        try: _peak_missing_check()
        except Exception: pass
        time.sleep(6 * 3600)

# ===== 🛠️ '결과 대기' 백필 데몬(호스트, Riot Match-V5) — [v81.62 사장님 지시: 결과대기 근본 해결] =====
# 경위: finalize는 '게임 당시 그 게임을 기록하던 인스턴스'만 수행 가능(인메모리 active_recording_id) →
#   전원 조기종료·전광판 스킵(eog 캡처 실패)·429 쓰기예산 소진·로비 이탈 게이트 등 어느 하나로도 승자 기입이
#   유실되면 소급 수단이 전혀 없어 시트에 '결과 대기'가 영구 잔존(반복 재발). LCU/웹훅 경로와 완전히 독립인
#   사후 회복 루프: 시트의 '#<게임ID>'를 Match-V5(KR_<게임ID>, asia)로 조회해 결과(+KDA·평가 마감)를 채움.
# 설계: 호스트 전용(riot_key.txt 보유 시)·15분 주기 → 어떤 실패 모드든 최대 1주기 내 자동 마감.
#   읽기=gviz(get_sheet_data_cached, 읽기 할당량 0) 스캔 + 쓰기 직전 서비스계정 재독(행번호 정확성),
#   쓰기=게임당 update_cells 1회. 404(리엇 미보관·CUSTOM_ 폴백ID)는 스킵셋으로 무한 재시도 방지.
_BF_POS_KOR = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿"}
_bf_skip_gids = set()    # 영구 조회불가 게임ID(세션 한정) — 매 주기 재시도 방지
_bf_404_counts = {}      # gid -> 404 횟수. [적대적리뷰 반영] 장기게임(40~60분)·리엇 색인 지연 중 404를 즉시 영구스킵하면
                         # 그 게임 백필이 세션 내내 무력화 → 6주기(약 90분) 유예 후에만 영구 스킵.


# ═══════ 🎭 [2026-11-27 사장님 「상현·하현·귀살대 카드에 스킨 일러스트로」] 마지막 사용 스킨 — LAST_SKIN 탭 ═══════
#   인게임 playerlist 의 skinID 만 챙겨 (puuid, 챔피언)별 '마지막으로 쓴 스킨'을 별도 탭에 가볍게 남긴다.
#   · CLASSIC_NORMAL(게임 기록)은 한 칸도 건드리지 않는다 — 웹이 이 탭만 따로 읽어 스플래시를 고른다.
#   · 수집은 이미 매초 받고 있는 playerlist 응답에서 값만 꺼낸다(추가 요청 0).
#   · 기록은 게임 기록 확정(finalize) 때 그 판 10명분만 upsert. 실패해도 본 기록은 절대 깨지 않는다.
#   · 1인당 '챔피언 수'만큼 행이 늘 뿐이라 데이터량이 극소 — 그래도 탭이 커지면 오래된 행부터 정리한다.
LAST_SKIN_TAB = "LAST_SKIN"
LAST_SKIN_HEADERS = ["puuid", "name", "champion", "skin_id", "updated_at"]
LAST_SKIN_MAX_ROWS = 2500      # 이보다 커지면 정리 시작(웹이 탭을 통째로 읽는다 — 가볍게 유지)
LAST_SKIN_KEEP_ROWS = 1500     # 정리 뒤 남길 최근 행 수
LIVE_SKIN_MAX_AGE = 7 * 24 * 3600.0   # 이보다 오래된 수집값은 쓰지 않는다(지난 판 잔재 방지)
_LIVE_SKINS = {}               # puuid → {"name": str, "skin_id": int, "at": epoch}
_LAST_SKIN_GIDS = set()        # 이 실행에서 이미 스킨을 남긴 게임ID(재시도 루프 중복 쓰기 방지)


def _skin_int(v):
    """skinID 후보 → int. 0(기본 스킨)도 유효한 값이다 — 음수·비숫자만 버린다."""
    try:
        if v is None or isinstance(v, bool): return None
        n = int(str(v).strip())
        return n if n >= 0 else None
    except Exception:
        return None


def collect_live_skins(players, out=None):
    """playerlist(리스트) → {puuid: {name, skin_id, at}}. 네트워크·시트를 건드리지 않는 순수 수집.
       puuid 가 없거나 skinID 가 숫자가 아니면 그 항목만 건너뛴다(봇·관전자 등)."""
    tgt = _LIVE_SKINS if out is None else out
    now = time.time()
    for p in players or []:
        if not isinstance(p, dict): continue
        pu = str(p.get("puuid") or "").strip().lower()
        if not pu: continue
        sid = _skin_int(p.get("skinID"))
        if sid is None: continue
        nm = str(p.get("riotIdGameName") or p.get("summonerName") or "").strip()
        tgt[pu] = {"name": nm, "skin_id": sid, "at": now}
    return tgt


def last_skin_entries_for_game(rows, headers, game_id, skins=None, now=None):
    """게임 기록 사본(rows·headers)에서 그 판 참가자의 (puuid, 챔피언)을 뽑아 skinID 를 붙인다.
       챔피언 이름은 시트에 적힌 값(한글)을 그대로 쓴다 — 라이브 playerlist 는 니코 변신 등으로 어긋날 수 있다.
       반환: [{"puuid", "name", "champion", "skin_id"}] (없으면 빈 리스트)"""
    if not rows or not headers or not game_id: return []
    src = _LIVE_SKINS if skins is None else skins
    if not src: return []
    now = time.time() if now is None else now
    try:
        i_gid = headers.index("게임ID"); i_pu = headers.index("PUUID")
        i_ch = headers.index("챔피언"); i_nm = headers.index("소환사명") if "소환사명" in headers else -1
    except ValueError:
        return []
    out, seen = [], set()
    for r in rows[1:]:
        if len(r) <= max(i_gid, i_pu, i_ch): continue
        if str(r[i_gid]).strip() != str(game_id).strip(): continue
        pu = str(r[i_pu]).strip().lower()
        ch = str(r[i_ch]).replace(" ", "").strip()
        if not pu or not ch or (pu, ch) in seen: continue
        s = src.get(pu)
        if not s: continue
        if now - float(s.get("at") or 0) > LIVE_SKIN_MAX_AGE: continue
        sid = _skin_int(s.get("skin_id"))
        if sid is None: continue
        seen.add((pu, ch))
        out.append({"puuid": pu, "name": str(s.get("name") or (r[i_nm] if i_nm >= 0 else "")),
                    "champion": ch, "skin_id": sid})
    return out


def last_skin_ws():
    """LAST_SKIN 탭 — 없으면 헤더와 함께 만든다. 만들 수 없으면 None(조용히 포기)."""
    if global_spreadsheet is None: return None
    try:
        return global_spreadsheet.worksheet(LAST_SKIN_TAB)
    except Exception:
        pass
    try:
        ws = global_spreadsheet.add_worksheet(title=LAST_SKIN_TAB, rows=400, cols=len(LAST_SKIN_HEADERS))
        ws.append_row(LAST_SKIN_HEADERS)
        print("[LAST_SKIN] 탭 신설 — 헤더 " + ",".join(LAST_SKIN_HEADERS), flush=True)
        return ws
    except Exception as e:
        print(f"[LAST_SKIN] 탭 생성 실패: {type(e).__name__}", flush=True)
        return None


def _last_skin_prune(ws, rows):
    """탭이 커지면 오래된 행부터 지운다. 지우기 실패는 무시(다음 판에 다시 시도)."""
    n = len(rows)
    if n > LAST_SKIN_MAX_ROWS:
        body = [(i, str(r[4]) if len(r) > 4 else "") for i, r in enumerate(rows[1:], start=2)]
        body.sort(key=lambda x: x[1])            # updated_at 오래된 순
        drop = sorted([i for i, _ in body[:max(0, n - LAST_SKIN_KEEP_ROWS)]], reverse=True)
        for i in drop:
            try: ws.delete_rows(i)
            except Exception: return
        print(f"[LAST_SKIN] 오래된 행 {len(drop)}개 정리 → {n - len(drop)}행", flush=True)


def upsert_last_skins(entries, ws=None):
    """(puuid, 챔피언) 기준 upsert — 같은 조합은 최신 skinID·시각으로 덮어쓰고, 새 조합만 append.
       반환: {"updated": n, "added": n, "skipped": n} (테스트·로그용). 실패는 조용히 0으로."""
    res = {"updated": 0, "added": 0, "skipped": 0}
    ents = [e for e in (entries or []) if isinstance(e, dict)]
    if not ents: return res
    try:
        ws = ws or last_skin_ws()
        if ws is None: res["skipped"] = len(ents); return res
        rows = ws.get_all_values()
        if rows and [str(x).strip().lower() for x in rows[0][:3]] != LAST_SKIN_HEADERS[:3]:
            # 헤더가 다르다 = 엉뚱한 탭(gviz 첫 시트 폴백 같은 사고) → 손대지 않는다
            res["skipped"] = len(ents); return res
        if not rows:
            ws.append_row(LAST_SKIN_HEADERS); rows = [list(LAST_SKIN_HEADERS)]
        idx = {}
        for r_i, r in enumerate(rows[1:], start=2):
            if len(r) < 3: continue
            pu = str(r[0]).strip().lower(); ch = str(r[2]).replace(" ", "").strip()
            if pu and ch: idx[(pu, ch)] = r_i
        now_s = time.strftime("%Y-%m-%d %H:%M")
        cells, new = [], []
        for e in ents:
            pu = str(e.get("puuid") or "").strip().lower()
            ch = str(e.get("champion") or "").replace(" ", "").strip()
            sid = _skin_int(e.get("skin_id"))
            nm = str(e.get("name") or "").strip()
            if not pu or not ch or sid is None: res["skipped"] += 1; continue
            r_i = idx.get((pu, ch))
            if (pu, ch) in idx and not r_i:
                res["skipped"] += 1; continue          # 이번 판에서 이미 append 한 조합
            if r_i:
                old = rows[r_i - 1] if len(rows) >= r_i else []
                row_cells = []
                if _skin_int(old[3] if len(old) > 3 else "") != sid:
                    row_cells.append(gspread.Cell(row=r_i, col=4, value=sid))
                if nm and (len(old) < 2 or str(old[1]) != nm):
                    row_cells.append(gspread.Cell(row=r_i, col=2, value=nm))
                if row_cells:
                    row_cells.append(gspread.Cell(row=r_i, col=5, value=now_s))
                    cells.extend(row_cells); res["updated"] += 1
            else:
                new.append([pu, nm, ch, sid, now_s]); res["added"] += 1
                idx[(pu, ch)] = 0            # 같은 판에 중복 항목이 와도 한 번만 append
        if cells: ws.update_cells(cells)
        if new:
            try:
                need = len(rows) + len(new)
                if need > ws.row_count: ws.add_rows(need - ws.row_count)
            except Exception: pass
            ws.append_rows(new, value_input_option="RAW")
        if cells or new: _last_skin_prune(ws, rows + new)
    except Exception as e:
        print(f"[LAST_SKIN] 기록 실패(무시): {type(e).__name__}", flush=True)
        res["skipped"] = len(ents)
    return res


def record_last_skins(rows, headers, game_id, skins=None, claim=True):
    """finalize 지점에서 부르는 한 줄짜리 진입점 — 그 판 스킨만 남기고, 오래된 수집값은 버린다.
       claim=False: 부르는 쪽이 이미 '이 게임은 처리 중'이라고 표시했다(스레드로 넘길 때)."""
    try:
        if not game_id: return {"updated": 0, "added": 0, "skipped": 0}
        if claim:
            if game_id in _LAST_SKIN_GIDS: return {"updated": 0, "added": 0, "skipped": 0}
            _LAST_SKIN_GIDS.add(game_id)
        ents = last_skin_entries_for_game(rows, headers, game_id, skins=skins)
        if not ents: return {"updated": 0, "added": 0, "skipped": 0}
        res = upsert_last_skins(ents)
        if len(_LAST_SKIN_GIDS) > 200: _LAST_SKIN_GIDS.clear(); _LAST_SKIN_GIDS.add(game_id)
        try:      # 이 판 참가자의 수집값은 이제 필요 없다 — 오래된 것만 정리(다음 판이 다시 채운다)
            _cut = time.time() - LIVE_SKIN_MAX_AGE
            for _k in [k for k, v in _LIVE_SKINS.items() if (v.get("at") or 0) < _cut]:
                _LIVE_SKINS.pop(_k, None)
        except Exception: pass
        return res
    except Exception as e:
        print(f"[LAST_SKIN] {game_id} 기록 건너뜀: {type(e).__name__}", flush=True)
        return {"updated": 0, "added": 0, "skipped": 0}


# ═══════ 🕰️ [2026-08-18 사장님 지시 · v83.16] LCU 전적 백필 — 분석기 없이 치른 커스텀 판 자동 회수 ═══════
#   deeplol엔 커스텀 칼바람이 안 나오고, Riot 매치목록 API(by-puuid)도 커스텀을 아예 돌려주지 않는다
#   (2026-08-18 실측 — 커스텀은 게임ID 직접 조회만 가능). 유일한 원천은 참가자 롤 클라이언트의 전적(LCU).
#   참가자 중 한 명이 분석기를 켜면: 최근 7일의 커스텀(협곡11/칼바람12) 중 시트에 없는 판을 10명 전원 행으로 append.
#   점수·매치평가는 비운다(실시간 채점 원본이 없음 — 봇 deeplol 백필과 같은 규칙). 밴 미상은 "".
#   비용: 20분마다 LCU GET 1회, 후보가 있을 때만 시트 왕복 — 평시 부하 사실상 0.
_LCU_BF_DONE = set()          # gameId — 이 실행에서 처리/스킵 확정
_LCU_BF_SPELL = {1: "SummonerBoost", 3: "SummonerExhaust", 4: "SummonerFlash", 6: "SummonerHaste",
                 7: "SummonerHeal", 11: "SummonerSmite", 12: "SummonerTeleport", 13: "SummonerMana",
                 14: "SummonerDot", 21: "SummonerBarrier", 30: "SummonerPoroRecall", 31: "SummonerPoroThrow",
                 32: "SummonerSnowball"}
_LCU_LANE_KOR = {("TOP", ""): "탑", ("JUNGLE", ""): "정글", ("MIDDLE", ""): "미드",
                 ("BOTTOM", "DUO_CARRY"): "원딜", ("BOTTOM", "DUO_SUPPORT"): "서폿"}

def _lcu_backfill_once():
    L = _inv_lcu_creds()
    if not L or global_spreadsheet is None: return
    base, h = L
    try:
        j = requests.get(base + "/lol-match-history/v1/products/lol/current-summoner/matches?begIndex=0&endIndex=40",
                         headers=h, verify=False, timeout=8).json()
        games = ((j.get("games") or {}).get("games")) or []
    except Exception:
        return
    now_ms = time.time() * 1000
    cand = []
    for g in games:
        gid = str(g.get("gameId") or "")
        if not gid or gid in _LCU_BF_DONE: continue
        if str(g.get("gameType")) != "CUSTOM_GAME": continue
        if g.get("mapId") not in (11, 12): continue
        if now_ms - float(g.get("gameCreation") or 0) > 7 * 86400 * 1000: continue
        cand.append(gid)
    if not cand: return
    tabs, names = {}, set()          # 탭별(워크시트, 헤더, 게임ID집합) + 클랜원 대조용 이름 집합
    for tn in ("CLASSIC_NORMAL", "KIWI_KIWI"):
        try:
            ws = global_spreadsheet.worksheet(tn)
            hd = ws.row_values(1)
            gi = hd.index("게임ID") + 1 if "게임ID" in hd else 1
            ni = hd.index("소환사명") + 1 if "소환사명" in hd else 3
            gids = {str(x).strip() for x in ws.col_values(gi)}
            for x in ws.col_values(ni):
                k = tnorm(x)
                if k: names.add(k)
            tabs[tn] = (ws, hd, gids)
        except Exception:
            return                    # 시트가 안 열리면 이번 주기 통째 보류(다음 주기 재시도)
    done_n = 0
    for gid in cand:
        if done_n >= 3: break         # 주기당 3판 상한 — 시트 API 부담 억제
        try:
            full = requests.get(base + f"/lol-match-history/v1/games/{gid}", headers=h, verify=False, timeout=10).json()
        except Exception:
            continue
        parts = full.get("participants") or []
        idents = {p.get("participantId"): (p.get("player") or {}) for p in (full.get("participantIdentities") or [])}
        if len(parts) < 10 or len(idents) < 10:
            _LCU_BF_DONE.add(gid); continue           # 봇전·인원미달 커스텀 — 회수 대상 아님
        # 🔁 [v83.31] 다시하기(리메이크) 판은 회수하지 않는다 — 승리팀 없음 또는 5분 미만 종료(백필 스위퍼와 같은 판정).
        #   회수하면 전원 '패배'로 들어가 스위퍼의 무효 마감과 청소↔부활 루프가 생긴다.
        try: _ld = float(full.get("gameDuration") or 0)
        except Exception: _ld = 0.0
        _lteams = full.get("teams") or []
        _lw = any((t.get("win") in ("Win", True)) or t.get("isWinningTeam") is True for t in _lteams) if _lteams else True
        if (not _lw) or (0 < _ld < 300):
            _LCU_BF_DONE.add(gid)
            print(f"[lcu백필] #{gid} 스킵 — 다시하기(리메이크) 판({int(_ld)}s)", flush=True)
            continue
        tab = "KIWI_KIWI" if full.get("mapId") == 12 else "CLASSIC_NORMAL"
        ws, hd, gids = tabs[tab]
        if ("#" + gid) in gids:
            _LCU_BF_DONE.add(gid); continue
        pn = []
        for p in parts:
            pl = idents.get(p.get("participantId")) or {}
            nm = f'{pl.get("gameName") or pl.get("summonerName") or ""}#{pl.get("tagLine") or ""}'.rstrip("#")
            pn.append((p, pl, nm))
        hit = sum(1 for _p, _pl, nm in pn if tnorm(nm) in names)
        if hit < 4:                   # 🚧 남의 커스텀 방지 — 시트에 등장한 적 있는 이름 4명 이상일 때만
            _LCU_BF_DONE.add(gid)
            print(f"[lcu백필] #{gid} 스킵 — 클랜원 매칭 {hit}명(남의 커스텀으로 판단)", flush=True)
            continue
        # 🧮 [v83.17 사장님 지시 '경기결과만으로 평가 못 하나?'] 회수 판도 라이브와 같은 산식으로 점수·매치평가.
        #   LCU v4(중첩 stats)를 Match-V5 모양(평평한 참가자 + puuid + teamPosition)으로 펴서
        #   parse_endgame_achievements 를 그대로 재사용한다(기존 사후 회복 루프 _bf_compute_evals 와 같은 원리).
        _LANE_EN = {("TOP", ""): "TOP", ("JUNGLE", ""): "JUNGLE", ("MIDDLE", ""): "MIDDLE",
                    ("BOTTOM", "DUO_CARRY"): "BOTTOM", ("BOTTOM", "DUO_SUPPORT"): "UTILITY"}
        merged = []
        for p, pl, nm in pn:
            q = dict(p.get("stats") or {})
            tl = p.get("timeline") or {}
            q["teamId"] = p.get("teamId"); q["participantId"] = p.get("participantId")
            q["championId"] = p.get("championId"); q["puuid"] = str(pl.get("puuid") or "")
            q["teamPosition"] = _LANE_EN.get((str(tl.get("lane") or ""), str(tl.get("role") or "")),
                                _LANE_EN.get((str(tl.get("lane") or ""), ""), ""))
            merged.append(q)
        ev_by_pu, sc_map = {}, {}
        try:
            md = {"gameDuration": full.get("gameDuration") or 0,
                  "teams": [{"teamId": t_.get("teamId"), "win": (t_.get("win") is True or str(t_.get("win")) == "Win")}
                            for t_ in (full.get("teams") or [])],
                  "participants": merged}
            _r = parse_endgame_achievements(md, {}, {}, [], [], is_aram=(tab == "KIWI_KIWI"))
            for _pu, _lb in ((_r[1], "MVP"), (_r[4], "ACE"), (_r[7], "역적")):
                _k = str(_pu or "").strip().lower()
                if _k: ev_by_pu[_k] = _lb
            sc_map = _r[11] or {}
        except Exception as _e:
            print(f"[lcu백필] 채점 생략(평가·점수 공란 폴백): {type(_e).__name__}", flush=True)
        dt = time.strftime("%Y-%m-%d %H:%M", time.localtime(float(full.get("gameCreation") or 0) / 1000))
        ver = ".".join(str(full.get("gameVersion") or "").split(".")[:2])
        mins = max(0.1, float(full.get("gameDuration") or 0) / 60.0)
        tkill = {100: 0, 200: 0}
        for p in parts:
            st = p.get("stats") or {}
            tkill[100 if p.get("teamId") == 100 else 200] += int(st.get("kills") or 0)
        rows = []
        for p, pl, nm in pn:
            st = p.get("stats") or {}
            tl = p.get("timeline") or {}
            team = "블루팀" if p.get("teamId") == 100 else "레드팀"
            pos = "선택안함" if tab == "KIWI_KIWI" else _LCU_LANE_KOR.get(
                (str(tl.get("lane") or ""), str(tl.get("role") or "")),
                _LCU_LANE_KOR.get((str(tl.get("lane") or ""), ""), "선택안함"))
            cid = int(p.get("championId") or 0)
            kor = (global_champ_map.get(cid) or {}).get("kor") or str(cid)
            k, d, a = int(st.get("kills") or 0), int(st.get("deaths") or 0), int(st.get("assists") or 0)
            items = "|".join(str(st.get(f"item{i}")) for i in range(7) if st.get(f"item{i}"))
            sp = "|".join(x for x in (_LCU_BF_SPELL.get(int(p.get("spell1Id") or 0), ""),
                                      _LCU_BF_SPELL.get(int(p.get("spell2Id") or 0), "")) if x)
            _tk = tkill[100 if p.get("teamId") == 100 else 200]
            kp = round((k + a) / _tk * 100) if _tk else 0
            met = (f"g{int(st.get('goldEarned') or 0)}"
                   f"|cs{int(st.get('totalMinionsKilled') or 0) + int(st.get('neutralMinionsKilled') or 0)}"
                   f"|m{mins:.1f}|kp{kp}|vs{int(st.get('visionScore') or 0)}"
                   f"|cw{int(st.get('visionWardsBoughtInGame') or 0)}|wp{int(st.get('wardsPlaced') or 0)}"
                   f"|wk{int(st.get('wardsKilled') or 0)}|dt{int(st.get('totalDamageTaken') or 0)}")
            _pk = str(pl.get("puuid") or "").strip().lower()
            _sc = sc_map.get(_pk)
            try: _sc = round(float(_sc), 1)
            except Exception: _sc = ""
            # ⚠️ [2026-08-19 사장님 제보] 두 탭의 열 순서가 반대다 — CLASSIC: …매치평가·패치버전·KDA…,
            #    KIWI: …매치평가·KDA·패치버전…. 종전 코드는 CLASSIC 순서 고정이라 칼바람 행만 뒤바뀌어
            #    웹 칼바람 탭 패치 칩에 KDA가 섞여 나왔다(30행 오염 → seq13으로 수리).
            _pv = ("v" + ver) if ver else ""
            _kda = f"{k}/{d}/{a}"
            _mid = [_kda, _pv] if tab == "KIWI_KIWI" else [_pv, _kda]
            rows.append(["#" + gid, dt, nm, str(pl.get("puuid") or ""), team, pos, kor, "",
                         "승리" if st.get("win") else "패배", ev_by_pu.get(_pk, "평가 없음"),
                         _mid[0], _mid[1],
                         _sc, int(st.get("totalDamageDealtToChampions") or 0),
                         items, f"{st.get('perk0') or ''}|{st.get('perkPrimaryStyle') or ''}",
                         str(st.get("perkSubStyle") or ""), sp, met])
        # ⏳ 동시기록 경쟁 완화 — 참가자 여럿이 같이 켜도 한 명만 성공하게: 내 puuid 지터 후 재확인
        try:
            _me = str(requests.get(base + "/lol-summoner/v1/current-summoner", headers=h,
                                   verify=False, timeout=5).json().get("puuid") or "")
        except Exception:
            _me = ""
        time.sleep(3 + (abs(hash(_me + gid)) % 20) + random.uniform(0, 3))   # [A-43] 같은 시각 재시작한 분석기끼리 시차가 겹치지 않게 랜덤 가산
        try:
            gi = hd.index("게임ID") + 1 if "게임ID" in hd else 1
            if ("#" + gid) in {str(x).strip() for x in ws.col_values(gi)}:
                _LCU_BF_DONE.add(gid); continue
            _cl, _why = _claim_game(global_spreadsheet, str(getattr(ws, "title", tab)), "#" + gid, _claim_who(_me))      # 🔒 [A-43 세 번째] 쓰기 전 선점
            if _cl is not True:
                print(f"[lcu백필] #{gid} 선점 {'못 함' if _cl is False else '확인 실패'}({_why}) — 이번엔 건너뜀(다음 주기에 다시 확인)", flush=True); continue
            _bf_resp = ws.append_rows(rows)      # gspread 기본 RAW — 문자열 그대로(KDA 날짜 오염 재발 방지)
            _LCU_BF_DONE.add(gid)
            # 🧹 [2026-11-04 A-43] 동시 회수 경합 사후 정리 — 위 재확인과 append 사이엔 잠금이 없어, 같은 시각에 이 루프를 돌던 분석기 둘이
            #    둘 다 「없음」을 보고 각자 10줄을 쓰면 한 판이 20줄이 된다(#8444351937·#8444436344, 롤아웃으로 여러 대가 동시에 재시작한 날).
            #    실시간 기록 경로와 같은 사후 정리(앞선 완전한 블록이 있으면 내 블록만 삭제)를 여기에도 건다.
            _bf_dc = 'none'
            try:
                _bf_nm = hd.index("소환사명") + 1 if "소환사명" in hd else 0
                if _bf_nm:
                    _bf_dc = _dup_cleanup_after_append(ws, gi, _bf_nm, "#" + gid, [r[_bf_nm - 1] for r in rows], _bf_resp)
                else:
                    print(f"[lcu백필] #{gid} 중복정리 보류 — 소환사명 열 없음", flush=True)
            except Exception as _e_bfdc:
                print(f"[lcu백필] #{gid} 중복정리 예외 {type(_e_bfdc).__name__}: {_e_bfdc}", flush=True)
            try:
                if _bf_nm: _dup_cleanup_later(ws, gi, _bf_nm, "#" + gid, [r[_bf_nm - 1] for r in rows], _bf_resp, _bf_dc)
            except Exception: pass
            if _bf_dc == 'deleted':
                print(f"[lcu백필] #{gid} {tab} 동시 회수 감지 — 내 블록 {len(rows)}행은 지우고 앞선 사본을 남김", flush=True)
                continue
            done_n += 1
            print(f"[lcu백필] #{gid} {tab} {len(rows)}행 회수 (클랜원 {hit}명 · {dt})", flush=True)
        except Exception as e:
            print(f"[lcu백필] #{gid} 기입 실패: {e}", flush=True)

def _lcu_backfill_loop():
    time.sleep(90)                    # 시작 직후 LCU·시트 연결 안정 대기 후 1회차
    while True:
        if _LIVE_GAME[0]:                 # 🧯 [2026-11-21 인게임 렉 완화] 게임·챔프선택 중엔 시트 열 전체 읽기를 미룬다
            time.sleep(60); continue
        try: _lcu_backfill_once()
        except Exception as e: print(f"[lcu백필] 오류: {e}", flush=True)
        time.sleep(1200)


# ===== 🩹 [2026-12-02] 전적 상세(아이템·룬·스펠·지표) 누락 자가복구 — Match-V5 =====
# 경위: 전적 카드에 템트리·스펠이 빈 판이 생겼다(2026-12-01 제보). 원인은 시트에 그 행들이
#   **상세 열 없이** 들어간 것 — 시작 기록이 옛 14열 헤더로 짧려 아이템·주룬·보조룬·스펠·지표
#   칸이 아예 만들어지지 않았고, 뒤 마감 패스도 그 열을 몰라 영원히 빈 채로 남았다.
#   그래서 ① 그런 행이 다시 생기지 않게(19열 고정 + 빈 값 덮어쓰기 금지) 막고,
#   ② 이미 그렇게 된 최근 판은 여기서 리엇 공식 기록(Match-V5)으로 조용히 메운다.
BF_DETAIL_DAYS = 14      # 상세 누락 자가복구 대상 — 최근 2주만(그 이전은 열이 없던 시절이다)
_bf_detail_done = set()  # 한 번 채워 본 게임ID — 같은 실행에서 매 주기 재조회 방지


def _bf_parse_stamp(s):
    """'2026-12-01 21:32' · '2026-12-01' 둘 다 epoch 로. 모르면 None."""
    v = str(s or "").strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try: return time.mktime(time.strptime(v[:len(time.strftime(fmt))], fmt))
        except Exception: continue
    return None


def _bf_date_only(s):
    """시각이 없는(날짜만 적힌) 칸인가."""
    v = str(s or "").strip()
    return len(v) <= 10 and bool(re.match(r"^\d{4}-\d{2}-\d{2}$", v))


def _bf_metrics_pack(p, team_kills=0, team_obj=0, mins=0.0):
    """Match-V5 참가자 → 시트 '지표' 팩(라이브 EOG 와 같은 형식). 없는 키는 빼고 만든다."""
    def _i(v):
        try: return int(float(v or 0))
        except Exception: return 0
    m = float(mins or 0.0)
    k, a = _i(p.get("kills")), _i(p.get("assists"))
    cs = _i(p.get("totalMinionsKilled")) + _i(p.get("neutralMinionsKilled"))
    kp = round(min(1.0, (k + a) / team_kills) * 100) if team_kills else 0
    parts = [f"g{_i(p.get('goldEarned'))}", f"cs{cs}"]
    if m >= 1.0: parts.append(f"m{m:.1f}")
    parts += [f"kp{kp}", f"vs{_i(p.get('visionScore'))}", f"cw{_i(p.get('visionWardsBoughtInGame'))}",
              f"wp{_i(p.get('wardsPlaced'))}", f"wk{_i(p.get('wardsKilled'))}"]
    _dr, _br = _i(p.get("dragonKills")), _i(p.get("baronKills"))
    if team_obj: parts.append(f"op{round(min(1.0, (_dr + _br) / team_obj) * 100)}")
    parts += [f"tk{_i(p.get('turretKills'))}", f"dt{_i(p.get('totalDamageTaken'))}",
              f"hs{_i(p.get('totalHealOnTeammates')) + _i(p.get('totalDamageShieldedOnTeammates'))}",
              f"dr{_dr}", f"br{_br}"]
    return "|".join(parts)


def _bf_detail_gaps(row, cols):
    """이 행에서 비어 있는 상세 열 번호 목록(아이템·주룬·보조룬·스펠·지표)."""
    out = []
    for c in cols:
        if c is None or c < 0: continue
        if len(row) <= c or not str(row[c]).strip(): out.append(c)
    return out


def backfill_pending_results():
    key = load_riot_key()
    if not key or not global_spreadsheet: return
    hdrs = {"X-Riot-Token": key}
    now = time.time()
    for tab in ("CLASSIC_NORMAL", "KIWI_KIWI"):
        try:
            ws = global_spreadsheet.worksheet(tab)
            rows = get_sheet_data_cached(ws, force=True)   # gviz — 읽기 할당량 0
        except Exception:
            continue
        if not rows or len(rows) < 2: continue
        hd = rows[0]
        def _ci(name): return hd.index(name) if name in hd else -1
        c_gid, c_res, c_date = _ci("게임ID"), _ci("결과"), _ci("날짜")
        c_side, c_pos, c_name = _ci("진영"), _ci("포지션"), _ci("소환사명")
        c_kda, c_eval = _ci("KDA"), _ci("매치평가")
        c_item, c_rune1, c_rune2 = _ci("아이템"), _ci("주룬"), _ci("보조룬")   # 🛒 [v81.70] 백필에도 소급
        c_spell = _ci("스펠")   # 🔮 [v81.73] 스펠 소급
        c_met = _ci("지표")     # 📊 [2026-12-02] 상세지표 팩도 소급 대상
        c_puuid = _ci("PUUID")   # 🔄 [2026-11-20] 진영 라벨 뒤바뀜 감지용
        _detail_cols = [c_item, c_rune1, c_rune2, c_spell, c_met]
        if c_gid < 0 or c_res < 0 or c_side < 0: continue
        # ① '결과 대기' + '#숫자' 게임ID 수집(CUSTOM_ 폴백ID는 리엇 역추적 불가 → 제외)
        #   🏅 [v82.48 사장님 지시] 여기에 '결과는 있는데 매치평가가 「평가 없음」인 게임'도 포함 —
        #      과거 백필로 마감돼 평가가 비어 있던 게임들을 Match-V5로 소급 계산해 채운다.
        #      (조회 가능한 범위만 자연 처리되고, 다 채워지면 대상이 사라져 스스로 멈춘다)
        # 게임당 평가는 MVP·ACE·역적 3명뿐 → 나머지 7명의 '평가 없음'은 정상값이다.
        # 게임ID 단위로 '평가가 하나라도 기록된 게임'을 소급 완료로 보고 재조회 대상에서 제외(무한 재조회 방지).
        _eval_done_gids = set()
        if c_eval >= 0:
            for r in rows[1:]:
                try:
                    if len(r) <= max(c_gid, c_eval): continue
                    if str(r[c_eval]).strip() in ("MVP", "ACE", "역적"):
                        _eval_done_gids.add(str(r[c_gid]).strip())
                except Exception: continue
        pend = []
        _detail_gids = set()   # 🩹 [2026-12-02] 상세 칸만 비어 있는 게임 — 결과는 그대로 두고 상세만 메운다
        _pend_meta = {}   # gid -> (가장 이른 날짜문자열, [시트행번호…]) — 오래된 미보관 판 마감용
        _res_by_gid = {}; _gid_date = {}; _rmk_suspects = set()   # 🔁 [v83.31] 전원 패배 게임 = 리메이크 의심 재검용
        for _ri, r in enumerate(rows[1:], start=2):
            try:
                if len(r) <= max(c_gid, c_res): continue
                _res_v = str(r[c_res]).strip()
                _g0 = str(r[c_gid]).strip()
                if _g0 and _res_v: _res_by_gid.setdefault(_g0, set()).add(_res_v)
                if _g0 and _g0 not in _gid_date and c_date >= 0 and len(r) > c_date:
                    _gid_date[_g0] = str(r[c_date]).strip()
                _eval_v = str(r[c_eval]).strip() if (c_eval >= 0 and len(r) > c_eval) else ""
                gid = str(r[c_gid]).strip()
                if not re.fullmatch(r"#\d+", gid) or gid in _bf_skip_gids: continue
                _need_eval = ((_res_v in ("승리", "패배")) and (_eval_v == "평가 없음")
                              and gid not in _eval_done_gids)
                # 🩹 [2026-12-02] 결과는 이미 있는데 상세(아이템·룬·스펠·지표)가 빈 판 — 자가복구 대상
                _need_detail = ((_res_v in ("승리", "패배")) and gid not in _bf_detail_done
                                and bool(_bf_detail_gaps(r, _detail_cols)))
                if _res_v != "결과 대기" and not _need_eval and not _need_detail: continue
                _stamp = _bf_parse_stamp(r[c_date] if (c_date >= 0 and len(r) > c_date) else "")
                if _need_detail:
                    # 상세 자가복구는 최근 판만 — 그 이전은 아이템/스펠 열이 없던 시절이라 채울 의미가 없다
                    if _stamp is None or (now - _stamp) > BF_DETAIL_DAYS * 86400: continue
                # 진행중/방금 끝난 게임의 라이브 finalize와 경합 방지: 시작 30분 경과 행만(날짜 파싱 불가 시 안전하게 보류)
                if _stamp is None or (now - _stamp) < 1800: continue
                if _need_detail: _detail_gids.add(gid)
                if gid not in pend: pend.append(gid)
                _m = _pend_meta.setdefault(gid, [str(r[c_date]).strip(), []])
                if _res_v == "결과 대기": _m[1].append(_ri)
            except Exception: continue
        # 🔁 [v83.31] '전원 패배' 게임 = 리메이크 의심 — 정상 판은 승리 진영이 반드시 있다. 구버전 인스턴스가
        #   리메이크를 양팀 패배로 마감해 둔 판(예: 8/23 #8352648286 유형)을 리엇 기록으로 재검해 자가치유.
        #   MVP가 배정돼 _eval_done_gids로 재큐잉이 막힌 판도 이 규칙으로는 잡힌다. 승리팀이 확인되면
        #   _bf_skip_gids에 넣어 재조회 반복을 막는다(위 fetch 루프의 _rmk_suspects 분기).
        for _sg, _rv in _res_by_gid.items():
            try:
                if _rv != {"패배"} or _sg in pend or _sg in _bf_skip_gids: continue
                if not re.fullmatch(r"#\d+", _sg): continue
                _sd = _gid_date.get(_sg, "")
                try: _st = time.mktime(time.strptime(_sd, "%Y-%m-%d %H:%M"))
                except ValueError: _st = time.mktime(time.strptime(_sd, "%Y-%m-%d"))   # 2026-07-06 이전 '날짜만' 행 폴백
                if now - _st < 1800: continue
                pend.append(_sg); _rmk_suspects.add(_sg)
            except Exception: continue
        for gid in pend:
            try:
                resp = requests.get("https://asia.api.riotgames.com/lol/match/v5/matches/KR_" + gid.lstrip("#"),
                                    headers=hdrs, timeout=10)
                if resp.status_code == 404:
                    _bf_404_counts[gid] = _bf_404_counts.get(gid, 0) + 1
                    if _bf_404_counts[gid] >= 6:   # 6주기(약 90분) 연속 404 = 진행중 게임이 아니라 진짜 미보관
                        _bf_skip_gids.add(gid)
                        print(f"[backfill] {gid} 리엇 미보관(404×{_bf_404_counts[gid]}) → 영구 스킵", flush=True)
                        # 🧹 [2026-08-11 주간감사 반영] 7일 넘게 '결과 대기'로 남은 미보관 판은 영영 못 채운다.
                        #    그대로 두면 시트에 유령 행이 쌓이고 매주 감사에 같은 항목이 계속 뜬다 → '무효'로 마감.
                        try:
                            _md, _mrows = _pend_meta.get(gid, ["", []])
                            if _mrows and _md:   # 전원 패배 의심(suspects) 경유 gid는 _pend_meta가 비어 조용히 건너뜀
                                _age = now - time.mktime(time.strptime(_md, "%Y-%m-%d %H:%M"))
                                if _age > 7 * 86400:
                                    # [v83.31] 스냅샷(gviz) 행번호로 쓰던 것을 쓰기 직전 서비스계정 재독으로 통일 —
                                    #   gviz는 빈 행을 드롭해 행번호가 어긋날 수 있어, 다른 게임 행에 '무효'가 박힐 위험.
                                    _lv2 = ws.get_all_values()
                                    _cells2 = [gspread.Cell(row=i + 1, col=c_res + 1, value="무효")
                                               for i in range(1, len(_lv2))
                                               if len(_lv2[i]) > max(c_gid, c_res) and str(_lv2[i][c_gid]).strip() == gid
                                               and str(_lv2[i][c_res]).strip() == "결과 대기"]
                                    if _cells2: ws.update_cells(_cells2)
                                    print(f"[backfill] 🧹 {gid} 7일 초과 미보관 — {len(_cells2)}행 '무효' 마감", flush=True)
                        except Exception as _ce:
                            print(f"[backfill] 마감 실패(무시): {type(_ce).__name__}", flush=True)
                    continue
                if resp.status_code == 429:
                    try: time.sleep(min(int(resp.headers.get("Retry-After", "10") or 10), 120))
                    except Exception: time.sleep(10)
                    return   # [적대적리뷰 반영] 탭 break가 아니라 주기 전체 중단(다음 탭 재요청으로 Retry-After 위반 방지)
                if resp.status_code != 200: continue
                info = (resp.json() or {}).get("info") or {}
                win_by_team = {tm.get("teamId"): bool(tm.get("win")) for tm in info.get("teams", [])}
                if 100 not in win_by_team and 200 not in win_by_team: continue
                # 🔁 [v83.31] 다시하기(리메이크) 무효판 가드 — 승리팀이 없거나(양팀 win=false) 5분 미만 종료.
                #   8/23 #8352648286: 전원 KDA 0/0/0 리메이크가 양팀 '패배'로 백필돼 스크림 전적이 오염됐다(사장님 제보).
                #   리엇 공식 기록 기준이라 오탐 없음 — 정상 판은 승리팀이 반드시 있고, 최단 조기항복(3:30)도 리메이크 판정이다.
                try: _gdur = float(info.get("gameDuration") or 0)
                except Exception: _gdur = 0.0
                if (not any(win_by_team.values())) or (0 < _gdur < 300):
                    # ⚠️ 행을 지우거나 비우지 않고 '무효' 마감(7일 미보관 마감과 같은 관례) — 삭제·비우기는
                    #   ①빈 행을 gviz가 통째로 드롭해 행번호가 어긋나고(실측 확인) ②게임ID가 시트에서 사라져
                    #   LCU 백필이 이 판을 '미기록'으로 보고 되살리며(청소↔부활 루프) ③append가 빈 구간에
                    #   착지해 행순서=시간순 가정을 깰 수 있다. '무효'는 웹·통계·백필 전부가 승패 아님으로 무시.
                    #   멱등(이미 무효인 행은 건너뜀)·행번호 불변이라 다중 인스턴스가 겹쳐도 무해.
                    try:
                        _lv = ws.get_all_values()          # 서비스계정 재독 — 행번호 정확성(쓰기는 절대 gviz 기준 금지)
                        _h0 = _lv[0] if _lv else []
                        _gc = _h0.index("게임ID") if "게임ID" in _h0 else c_gid
                        _rc = _h0.index("결과") if "결과" in _h0 else c_res
                        _cells = [gspread.Cell(row=i + 1, col=_rc + 1, value="무효")
                                  for i in range(1, len(_lv))
                                  if len(_lv[i]) > max(_gc, _rc) and str(_lv[i][_gc]).strip() == gid
                                  and str(_lv[i][_rc]).strip() != "무효"]
                        if _cells: ws.update_cells(_cells)
                        invalidate_sheet_cache(ws.title)
                        _bf_skip_gids.add(gid)
                        print(f"[backfill] 🔁 {gid} 다시하기(리메이크) 판 — {len(_cells)}행 '무효' 마감(승리팀 없음, {int(_gdur)}s)", flush=True)
                        if _cells:
                            try: broadcast_plain_webhook(f"🔁 {gid} 판은 다시하기(리메이크)로 무효 — 전적에서 제외했어요 (리엇 공식 기록 기준)")
                            except Exception: pass
                    except Exception as _de:
                        print(f"[backfill] 리메이크 무효 마감 실패(다음 주기 재시도): {type(_de).__name__} {str(_de)[:80]}", flush=True)
                    continue
                if gid in _rmk_suspects:
                    _bf_skip_gids.add(gid)   # 전원 패배로 의심했지만 리엇 기록엔 승리팀 존재(이례) → 재조회 반복 방지
                    continue                 # 기입 경로로 흘리지 않는다 — _eval_done_gids 우회 평가 중복·오보 리포트 방지
                # 참가자 KDA 매칭 맵: ①소환사명(롤닉#태그, tnorm) ②(진영, 포지션) 폴백
                kda_by_name, kda_by_pos = {}, {}
                ext_by_name, ext_by_pos = {}, {}   # 🛒 (아이템, 주룬, 보조룬)
                met_by_name, met_by_pos = {}, {}   # 📊 [2026-12-02] 상세지표 팩(지표 칸)
                _tk_team, _obj_team = {100: 0, 200: 0}, {100: 0, 200: 0}   # kp·op 분모
                for p in info.get("participants", []):
                    _tt = 100 if p.get("teamId") == 100 else 200
                    try:
                        _tk_team[_tt] += int(p.get("kills") or 0)
                        _obj_team[_tt] += int(p.get("dragonKills") or 0) + int(p.get("baronKills") or 0)
                    except Exception: pass
                try: _bf_mins = float(info.get("gameDuration") or 0) / 60.0
                except Exception: _bf_mins = 0.0
                for p in info.get("participants", []):
                    _k = "{}/{}/{}".format(p.get("kills", 0), p.get("deaths", 0), p.get("assists", 0))
                    _it = "|".join(str(p.get(f"item{_n}") or "") for _n in range(7) if p.get(f"item{_n}"))
                    try:
                        _sty = (p.get("perks") or {}).get("styles") or []
                        _ks = ((_sty[0].get("selections") or [{}])[0].get("perk")) if _sty else None
                        _p1 = _sty[0].get("style") if _sty else None
                        _p2 = _sty[1].get("style") if len(_sty) > 1 else None
                    except Exception: _ks = _p1 = _p2 = None
                    _s1 = p.get("summoner1Id"); _s2 = p.get("summoner2Id")   # 🔮 [v81.73] 스펠 숫자ID(4=점멸 등) → 웹이 ddragon key로 매핑
                    _sp = f"{_s1}|{_s2}" if (_s1 and _s2) else ""
                    _ext = (_it, f"{_ks}|{_p1}" if (_ks and _p1) else "", str(_p2) if _p2 else "", _sp)
                    _rn = str(p.get("riotIdGameName") or "").strip()
                    _rt = str(p.get("riotIdTagline") or "").strip()
                    _tt = 100 if p.get("teamId") == 100 else 200
                    _met = _bf_metrics_pack(p, _tk_team.get(_tt, 0), _obj_team.get(_tt, 0), _bf_mins)
                    if _rn:
                        kda_by_name[tnorm(_rn + ("#" + _rt if _rt else ""))] = _k
                        ext_by_name[tnorm(_rn + ("#" + _rt if _rt else ""))] = _ext
                        met_by_name[tnorm(_rn + ("#" + _rt if _rt else ""))] = _met
                    _sd = "블루팀" if p.get("teamId") == 100 else "레드팀"
                    _ps = _BF_POS_KOR.get(str(p.get("teamPosition") or "").upper())
                    if _ps:
                        kda_by_pos[(_sd, _ps)] = _k
                        ext_by_pos[(_sd, _ps)] = _ext
                        met_by_pos[(_sd, _ps)] = _met
                # 🏅 [v82.48] 매치평가(MVP/ACE/역적) 소급 계산 — 실패해도 무해(빈 dict)
                _bf_evals = _bf_compute_evals(info, is_aram=(tab == "KIWI_KIWI"))
                # ② 쓰기 직전 서비스계정 재독(행번호 정확성 — gviz 스캔 뒤 행 추가/수동편집 대비)
                live = ws.get_all_values()
                cells = []
                _sw_bf = False       # 🔄 시트 진영 라벨이 리엇 실제 팀과 반대로 적힌 판이면 승패·진영을 실제 쪽으로(#8464934822)
                try:
                    if c_puuid >= 0:
                        _sw_bf = _sides_swapped([(lr[c_side], lr[c_puuid]) for lr in live[1:]
                                                 if len(lr) > max(c_gid, c_side, c_puuid) and str(lr[c_gid]).strip() == gid],
                                                _eog_puuid_team(info))
                        if _sw_bf: print(f"[backfill] 🔄 {gid} 시트 진영이 실제 팀과 반대 — 승패·진영을 실제 팀 기준으로 기입", flush=True)
                except Exception: _sw_bf = False
                for r_i, lr in enumerate(live[1:], start=2):
                    if len(lr) <= max(c_gid, c_res, c_side): continue
                    if str(lr[c_gid]).strip() != gid: continue
                    _lres = str(lr[c_res]).strip()
                    _leval = str(lr[c_eval]).strip() if (c_eval >= 0 and len(lr) > c_eval) else ""
                    _res_final = _lres in ("승리", "패배")
                    _eval_only = _res_final and (_leval == "평가 없음")   # 🏅 평가만 소급하는 행
                    _detail_row = _res_final and (gid in _detail_gids)   # 🩹 상세만 메우는 행 — 결과·평가는 그대로 둔다
                    if _lres != "결과 대기" and not _eval_only and not _detail_row: continue
                    side = str(lr[c_side]).strip()
                    tid = 100 if side == "블루팀" else (200 if side == "레드팀" else None)
                    if tid is None: continue
                    if _sw_bf:                                            # 🔄 라벨 뒤바뀐 판 — 실제 팀으로 되돌리고 진영 칸도 바로잡는다
                        tid = 300 - tid; side = "블루팀" if tid == 100 else "레드팀"
                        cells.append(gspread.Cell(row=r_i, col=c_side + 1, value=side))
                    if not _eval_only and not _detail_row:
                        cells.append(gspread.Cell(row=r_i, col=c_res + 1, value="승리" if win_by_team.get(tid) else "패배"))
                    if c_kda >= 0 and len(lr) > c_kda and str(lr[c_kda]).strip() == "기록 대기":
                        _k = kda_by_name.get(tnorm(str(lr[c_name]).strip())) if (c_name >= 0 and len(lr) > c_name) else None
                        if not _k and c_pos >= 0 and len(lr) > c_pos:
                            _k = kda_by_pos.get((side, str(lr[c_pos]).strip()))
                        if _k: cells.append(gspread.Cell(row=r_i, col=c_kda + 1, value=_k))
                    if c_eval >= 0 and len(lr) > c_eval and str(lr[c_eval]).strip() in ("평가 대기", "평가 없음") \
                            and (not _res_final or _eval_only):   # 🩹 상세만 메우는 행은 평가를 다시 쓰지 않는다
                        # 🏅 [v82.48 사장님 지시] 매치평가 소급 — Match-V5 participants는 EOG와 필드 호환이라
                        #    (kills/deaths/assists·딜·받은딜·힐·시야·CS·포탑·오브젝트딜·teamPosition 전부 존재)
                        #    동일한 parse_endgame_achievements 산식으로 MVP/ACE/역적을 그대로 계산할 수 있다.
                        #    (예전 '소급 불가' 주석은 사실과 달랐음.) 계산 실패 시에만 기존대로 '평가 없음'.
                        _ev = _bf_eval_for_row(_bf_evals, side, str(lr[c_pos]).strip() if (c_pos >= 0 and len(lr) > c_pos) else "",
                                               str(lr[c_name]).strip() if (c_name >= 0 and len(lr) > c_name) else "")
                        if _ev or not _eval_only:   # 평가만 소급하는 행은 계산 성공했을 때만 기록(불필요한 재기록 방지)
                            cells.append(gspread.Cell(row=r_i, col=c_eval + 1, value=_ev or "평가 없음"))
                    # 🛒 [v81.70] 아이템·룬 소급(열이 있고 미기록일 때만)
                    _ex = (ext_by_name.get(tnorm(str(lr[c_name]).strip())) if (c_name >= 0 and len(lr) > c_name) else None) \
                          or (ext_by_pos.get((side, str(lr[c_pos]).strip())) if (c_pos >= 0 and len(lr) > c_pos) else None)
                    if _ex:
                        if c_item >= 0 and (len(lr) <= c_item or str(lr[c_item]).strip() in ("", "기록 대기")):
                            cells.append(gspread.Cell(row=r_i, col=c_item + 1, value=_ex[0]))
                        if c_rune1 >= 0 and _ex[1] and (len(lr) <= c_rune1 or not str(lr[c_rune1]).strip()):
                            cells.append(gspread.Cell(row=r_i, col=c_rune1 + 1, value=_ex[1]))
                        if c_rune2 >= 0 and _ex[2] and (len(lr) <= c_rune2 or not str(lr[c_rune2]).strip()):
                            cells.append(gspread.Cell(row=r_i, col=c_rune2 + 1, value=_ex[2]))
                        if c_spell >= 0 and len(_ex) > 3 and _ex[3] and (len(lr) <= c_spell or not str(lr[c_spell]).strip()):
                            cells.append(gspread.Cell(row=r_i, col=c_spell + 1, value=_ex[3]))
                        # 📊 [2026-12-02] 지표 팩도 비어 있으면 메운다(라이브와 같은 형식 · Match-V5 값)
                        if c_met >= 0 and (len(lr) <= c_met or not str(lr[c_met]).strip()):
                            _mp = (met_by_name.get(tnorm(str(lr[c_name]).strip())) if (c_name >= 0 and len(lr) > c_name) else None) \
                                  or (met_by_pos.get((side, str(lr[c_pos]).strip())) if (c_pos >= 0 and len(lr) > c_pos) else None)
                            if _mp: cells.append(gspread.Cell(row=r_i, col=c_met + 1, value=_mp))
                    # 🕒 [2026-12-02] 날짜만 적힌 행(시각 없음)은 리엇 기록의 시작시각으로 메운다
                    if c_date >= 0 and _bf_date_only(lr[c_date] if len(lr) > c_date else ""):
                        _start_ms = info.get("gameStartTimestamp") or info.get("gameCreation")
                        if _start_ms:
                            try:
                                cells.append(gspread.Cell(row=r_i, col=c_date + 1, value=time.strftime(
                                    "%Y-%m-%d %H:%M", time.localtime(float(_start_ms) / 1000.0))))
                            except Exception: pass
                if cells:
                    ws.update_cells(cells)
                    print(f"[backfill] ✅ {tab} {gid} 결과 백필 완료({len(cells)}셀)", flush=True)
                    # 🏆 [v81.67 사장님 지시] 백필 시 디스코드 결과 리포트도 발송 — 종료신호 유실 게임이 시트만 조용히
                    #    마감되고 #내전결과리포트에 아무것도 안 남던 구멍 보완. ⚠️ 봇 종료 트리거 어구('경기 종료',
                    #    '매치 결과 리포트')는 금지 — 다음 판이 이미 진행 중일 때 뒷북 종료처리로 진행판이 꼬임.
                    #    🩹 [2026-12-02] 상세만 메운 판(gid in _detail_gids)은 "종료신호 유실 복구"가 아니므로 보내지 않는다.
                    try:
                        if gid not in _detail_gids:
                            _bw = win_by_team.get(100)
                            _bl, _rl, _dt = [], [], ""
                            for lr in live[1:]:
                                if len(lr) <= max(c_gid, c_side) or str(lr[c_gid]).strip() != gid: continue
                                if not _dt and c_date >= 0 and len(lr) > c_date: _dt = str(lr[c_date]).strip()
                                _nm = str(lr[c_name]).strip().split("#")[0] if (c_name >= 0 and len(lr) > c_name) else "?"
                                _kv = str(lr[c_kda]).strip() if (c_kda >= 0 and len(lr) > c_kda) else ""
                                _cell = _nm + (f" ({_kv})" if _kv and "대기" not in _kv else "")
                                (_bl if str(lr[c_side]).strip() == "블루팀" else _rl).append(_cell)
                            _msg = ("🏆 **[스쿼드 내전 결과 — 자동 복구]** 🏆  " + (f"🕐 {_dt} 판" if _dt else "") + chr(10)
                                    + ("🟦 **블루 승리!**" if _bw else "🟥 **레드 승리!**") + chr(10)
                                    + "🟦 " + ", ".join(_bl) + chr(10)
                                    + "🟥 " + ", ".join(_rl) + chr(10)
                                    + "-# 종료 신호가 유실된 게임을 리엇 공식 기록으로 자동 복구했어요 (매치평가 없음)")
                            broadcast_plain_webhook(_msg)
                    except Exception as _re:
                        print(f"[backfill] 리포트 발송 실패(무시): {_re}", flush=True)
                if gid in _detail_gids:
                    _bf_detail_done.add(gid)
                    print(f"[backfill] 🩹 {tab} {gid} 전적 상세 자가복구 — {len(cells) if cells else 0}셀 기록", flush=True)
            except Exception as _be:
                print(f"[backfill] {gid} 실패(다음 주기 재시도): {type(_be).__name__} {str(_be)[:100]}", flush=True)
            time.sleep(1.3)   # rate limit(개인키 여유)


def _bf_compute_evals(info, is_aram=False):
    """[v82.48] Match-V5 info → {"puuid": "MVP"/"ACE"/"역적", ("진영","포지션"): ...} 평가 맵.
       종료신호 유실 게임(백필)도 라이브와 동일한 산식으로 매치평가를 채우기 위해
       parse_endgame_achievements를 그대로 재사용한다(EOG와 필드 호환)."""
    out = {}
    try:
        md = {"gameDuration": info.get("gameDuration", 0),
              "teams": [{"teamId": t.get("teamId"), "win": bool(t.get("win"))} for t in (info.get("teams") or [])],
              "participants": list(info.get("participants") or [])}
        if not md["participants"]: return out
        _, mvp_pu, mvp_cid, mvp_tid, ace_pu, ace_cid, ace_tid, tr_pu, tr_cid, tr_tid, *_rest = \
            parse_endgame_achievements(md, {}, {}, [], [], is_aram=is_aram)
        _sd = lambda t: "블루팀" if t == 100 else ("레드팀" if t == 200 else "")
        for pu, cid, tid, label in ((mvp_pu, mvp_cid, mvp_tid, "MVP"),
                                    (ace_pu, ace_cid, ace_tid, "ACE"),
                                    (tr_pu, tr_cid, tr_tid, "역적")):
            if not label: continue
            _p = str(pu or "").strip().lower()
            if _p and not _p.startswith(("bot_", "temp")): out[_p] = label
            _pos = None
            for q in md["participants"]:
                if str(q.get("puuid", "")).strip().lower() == _p:
                    _pos = _BF_POS_KOR.get(str(q.get("teamPosition") or "").upper()); break
            if _pos and _sd(tid): out[(_sd(tid), _pos)] = label
    except Exception as _e:
        print(f"[backfill] 매치평가 소급 생략: {type(_e).__name__}", flush=True)
    return out

def _bf_eval_for_row(evals, side, pos, name):
    """행(진영·포지션·소환사명) → 평가 라벨. 매칭 실패 시 None(호출부가 '평가 없음' 폴백)."""
    if not evals: return None
    try:
        if side and pos and (side, pos) in evals: return evals[(side, pos)]
    except Exception: pass
    return None

# 🏟 [2026-08-02 사장님 지시] 미니토너먼트 전적 분리
#   미토도 일반 내전도 deeplol.gg 제휴 토너먼트코드로 방을 판다(코드 유무로는 구분 불가).
#   그래서 여기서는 게임ID → 코드 매핑만 MITO_GAMES 탭에 적재하고, "어떤 코드가 미토인지"는
#   웹이 MITO_CODES 탭(사장님이 회차별로 등록)과 대조해 가른다.
#   · 코드를 못 얻은 게임도 빈 값으로 기록한다 → 매 주기 재조회하는 무한루프 방지.
#   · 한 주기 40게임으로 제한(레이트리밋 여유). 과거분은 몇 시간에 걸쳐 저절로 다 채워진다.
_MITO_SCAN_PER_CYCLE = 40

def sync_mito_games():
    """CLASSIC_NORMAL·KIWI_KIWI 의 게임ID를 Match-V5로 조회해 토너먼트코드를 MITO_GAMES 탭에 적재."""
    key = load_riot_key()
    if not key or not global_spreadsheet: return
    hdrs = {"X-Riot-Token": key}
    try:
        try:
            ws = global_spreadsheet.worksheet("MITO_GAMES")
        except Exception:
            ws = global_spreadsheet.add_worksheet(title="MITO_GAMES", rows="4000", cols="3")
            ws.append_row(["게임ID", "날짜", "토너먼트코드"])
        known = set()
        try:
            for r in (get_sheet_data_cached(ws, force=True) or [])[1:]:
                if r and str(r[0]).strip(): known.add(str(r[0]).strip())
        except Exception: pass
    except Exception as _e:
        print(f"[mito] MITO_GAMES 준비 실패: {type(_e).__name__}", flush=True); return

    # 아직 조회 안 한 게임ID를 최신순으로 수집(오늘 미토가 가장 먼저 채워지도록)
    todo = {}
    for tab in ("CLASSIC_NORMAL", "KIWI_KIWI"):
        try:
            rows = get_sheet_data_cached(global_spreadsheet.worksheet(tab), force=True)
        except Exception: continue
        if not rows or len(rows) < 2: continue
        hd = rows[0]
        if "게임ID" not in hd or "날짜" not in hd: continue
        cg, cd = hd.index("게임ID"), hd.index("날짜")
        for r in rows[1:]:
            try:
                gid = str(r[cg]).strip()
                if not re.fullmatch(r"#\d+", gid) or gid in known or gid in _bf_skip_gids: continue
                todo[gid] = str(r[cd]).strip()
            except Exception: continue
    if not todo: return
    picks = sorted(todo.items(), key=lambda kv: kv[1], reverse=True)[:_MITO_SCAN_PER_CYCLE]

    # 🏟 [2026-08-10 사장님 제보: 미토 웹 표기 이상] 게임 종료 직후엔 Match-V5가 아직 색인 전이라
    #    404가 나는데, 이를 '영구 미보관'으로 오판해 빈 코드로 봉인 → 어제 미토가 통째로 누락됐다.
    #    24시간 안 된 게임은 404/빈코드를 기록하지 않고 다음 주기에 재조회한다.
    def _fresh(date_s):
        try:
            return (time.time() - time.mktime(time.strptime(str(date_s)[:16], "%Y-%m-%d %H:%M"))) < 24 * 3600
        except Exception:
            return False
    new_rows, found = [], 0
    for gid, date_s in picks:
        try:
            resp = requests.get("https://asia.api.riotgames.com/lol/match/v5/matches/KR_" + gid.lstrip("#"),
                                headers=hdrs, timeout=10)
            if resp.status_code == 429:
                try: time.sleep(min(int(resp.headers.get("Retry-After", "10") or 10), 120))
                except Exception: time.sleep(10)
                break                      # 이번 주기는 여기까지 — 다음 주기에 이어서
            if resp.status_code == 404:
                if _fresh(date_s): continue          # 색인 전일 수 있음 — 다음 주기 재조회
                new_rows.append([gid, date_s, ""])   # 하루 지나도 404 = 진짜 미보관 → 영구 제외
                continue
            if resp.status_code != 200: continue
            code = str(((resp.json() or {}).get("info") or {}).get("tournamentCode") or "").strip()
            if not code and _fresh(date_s): continue   # 갓 끝난 판의 빈 코드도 보류(색인 지연 의심)
            new_rows.append([gid, date_s, code])
            if code:
                found += 1
                print(f"[mito] 토너먼트 게임 발견: {gid} {date_s} {code}", flush=True)
        except Exception:
            continue
        time.sleep(0.15)                   # 레이트리밋 여유
    if new_rows:
        try:
            ws.append_rows(new_rows)
            print(f"[mito] {len(new_rows)}게임 기록(토너먼트 {found}건) · 남은 미조회 {len(todo)-len(new_rows)}", flush=True)
        except Exception as _e:
            print(f"[mito] 기록 실패: {type(_e).__name__}", flush=True)

def backfill_result_engine():
    """시작 3분 후 + 15분마다 '결과 대기' 백필(키/시트 없으면 no-op) — 실질 호스트 1대만 가동, 쓰기 멱등이라 중복 무해."""
    time.sleep(180)
    while True:
        if _LIVE_GAME[0]:                 # 🧯 [2026-11-21 인게임 렉 완화] 게임·챔프선택 중엔 시트 전체 읽기·집계를 미룬다
            time.sleep(60); continue
        try:
            if load_riot_key() and global_spreadsheet: backfill_pending_results()
        except Exception as _e:
            print(f"[backfill] 주기 실패(무시): {type(_e).__name__} {str(_e)[:120]}", flush=True)
        try:
            sync_mito_games()
        except Exception as _e:
            print(f"[mito] 주기 실패(무시): {type(_e).__name__} {str(_e)[:120]}", flush=True)
        time.sleep(900)

_PEAK_SEASONS_CACHE = None   # {tnorm(닉네임): peak점수} — 세션 1회 로드(시즌 중 불변)

def _load_solo_ranks():
    """SOLO_RANK 시트 → {tnorm(닉네임): {score, wins, losses, wr, cur}}. score=(현시즌+과거3시즌최고)/2 블렌드."""
    out = {}
    ok = False
    try:
        if not global_spreadsheet: return out
        ws = global_spreadsheet.worksheet("SOLO_RANK")
        rows = ws.get_all_values()
        if not rows or len(rows) < 2: return out
        h = rows[0]
        ni = h.index("닉네임") if "닉네임" in h else 0
        si = h.index("점수") if "점수" in h else -1
        wi = h.index("솔랭승") if "솔랭승" in h else -1
        li = h.index("솔랭패") if "솔랭패" in h else -1
        for r in rows[1:]:
            if si < 0 or len(r) <= si: continue
            nmk = tnorm(r[ni])
            try: sc = float(r[si])
            except Exception: continue
            try: w, l = int(r[wi]), int(r[li])
            except Exception: w = l = 0
            if nmk: out[nmk] = {"score": sc, "wins": w, "losses": l, "wr": (w/(w+l)*100) if (w+l) else None}
        # 🛡️ [v82.49 사장님 제보] '헤더 + 빈 행만 남은 시트'는 len(rows)>=2라 예전엔 정상 읽기로 통과했다.
        #    그 결과 solo 점수가 PEAK_SEASONS 있는 사람에게만 생겨, 십이귀월이 반쪽 명단으로 재편되고
        #    (PEAK 없는 신규 클랜원이 통째로 누락) 웹과 결과가 어긋났다. 유효 행 0건 = 실패로 간주.
        ok = bool(out)
        if not out:
            print("[solo] SOLO_RANK 유효 데이터 0건 — 십이귀월/티어평가 계산 보류(시트 복구 대기)", flush=True)
    except Exception: pass
    # ★ (v81.40) 과거 3시즌 최고티어 블렌드 — 솔랭점수 = (최근3시즌 최고 + 현시즌)/2 (2026-07-03 사장님 지시)
    #    ⚠️ SOLO_RANK 읽기 성공 시에만 블렌드 — 429 등 일시 실패 사이클에 peak-only로 점수가 널뛰어
    #    십이귀월 거짓 재편 웹훅이 발사되는 것을 방지(리뷰 확인 결함). 실패 시 {}=이전과 동일한 안전 동작.
    if not ok: return {}
    global _PEAK_SEASONS_CACHE
    try:
        if _PEAK_SEASONS_CACHE is None:   # 시즌 중 불변 데이터 → 세션 1회만 조회(UI 프리징 최소화, 실패 시 다음 호출 재시도)
            import csv as _csv, io as _io
            prows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, sheet="PEAK_SEASONS", headers=1, timeout=8))))
            cache = {}
            if prows and "닉네임" in prows[0]:
                hh = prows[0]; ni2 = hh.index("닉네임"); pi = hh.index("점수") if "점수" in hh else -1
                if pi >= 0:
                    for r in prows[1:]:
                        if len(r) <= max(ni2, pi) or not r[ni2].strip(): continue
                        try: pk = float(r[pi])
                        except Exception: continue
                        k = tnorm(r[ni2])
                        if k not in cache: cache[k] = pk   # 중복행은 첫 값만(이중 평균 방지)
            _PEAK_SEASONS_CACHE = cache
        # 🔗 [2026-09-10 사장님 지시 '그룹 최고 피크'] 자기 닉으로 PEAK 행이 없으면(닉변·계정 이전) LINK_ACCOUNT 그룹의
        #    최고 피크로 블렌드 — 카무사리(현시즌 3423, 피크 없음)가 귤갓입니다(3127)·귤 갓(2938) 중 3127 을 받아 3275.
        #    [2026-10-09 사장님 제보 "카무사리 웹에서 언랭으로 뜨는 이유"] 그룹 = LINK 쌍의 연결 요소(union-find) — 쌍마다 새 그룹을 덮어써서
        #    사슬(A←B←C)이 끊기던 것을 고쳤다. 웹 linkComponents · 툴링 sibguiwol.py link_components 와 같은 규칙.
        try: _grp = _dep_link_groups(global_alt_map)
        except Exception: _grp = {}
        def _peak_of(k):
            if k in _PEAK_SEASONS_CACHE: return _PEAK_SEASONS_CACHE[k]
            _c = [_PEAK_SEASONS_CACHE[m] for m in _grp.get(k, ()) if m in _PEAK_SEASONS_CACHE]
            return max(_c) if _c else None
        for k in list(out.keys()):
            pk = _peak_of(k)
            if pk is not None:
                cur = out[k]["score"]
                out[k]["score"] = (cur + pk) / 2.0
                out[k]["cur"] = cur                       # 현시즌 원값 보존(뱃지 등 현시즌 판단용)
        for k, pk in _PEAK_SEASONS_CACHE.items():
            if k not in out:
                out[k] = {"score": pk, "wins": 0, "losses": 0, "wr": None, "cur": None}   # 과거만 보유(솔랭 쉬는 클랜원)
    except Exception: pass
    # 🔗 [v82.50 사장님 제보 — 귤갓 십이귀월 누락] 부계정 통합(LINK_ACCOUNT) 반영.
    #    웹(index.html)은 SOLO_RANK 조회 시 LINK_ACCOUNT 별칭 후보까지 훑어 본계·부계 중 데이터가 있는 쪽을 쓰는데,
    #    분석기는 PUUID 닉변 별칭만 봐서 '계정 이전 통합' 케이스(예: 귤 갓 ← 귤갓입니다)의 솔랭·PEAK를 못 찾았다.
    #    → 웹과 같은 판단이 되도록, 통합 그룹 안에서 현시즌 데이터가 있는 엔트리를 그룹 전원에게 공유한다.
    # 🔗 [2026-10-09 사장님 제보 "카무사리 웹에서 언랭으로 뜨는 이유"] 그룹 = 연결 요소(사슬 A←B←C 포함) · 순서에 기대지 않는다.
    #    예전엔 {본계: {본계, 부계…}} 를 쌍마다 만들어(사슬을 합치지 못함) global_alt_map 삽입 순서 덕에 우연히 풀렸다 —
    #    제보된 그룹이 {맨 옛 닉, 중간 닉} 다음에 {지금 닉, 중간 닉} 순으로 돌 때만 마스터 기록이 닿았다. 웹 blendSoloRanks·툴링 share_best 와 같은 규칙.
    try:
        _seen_g = set()
        for _members in _dep_link_groups(global_alt_map).values():
            if id(_members) in _seen_g: continue
            _seen_g.add(id(_members))
            keys = sorted(_members)                     # 동점은 닉 순서 — 집합 순회 순서(해시)에 기대지 않는다
            cands = [out[k] for k in keys if k in out]
            if not cands: continue
            # 현시즌 전적(승+패)이 있는 엔트리 우선 → 없으면 점수 최고값
            best = max(cands, key=lambda d: ((d.get("wins", 0) + d.get("losses", 0)) > 0, d.get("score") if d.get("score") is not None else -1e9))
            for k in keys:
                if out.get(k) is not best: out[k] = dict(best)
    except Exception: pass
    return out

def save_prev_seasons():
    """이번 세션 캡처한 직전시즌을 PREV_SEASON 시트에 upsert(이름 기준, 더 높은 점수만 유지). clear 안 해서 누적됨."""
    if not global_spreadsheet or not _PREV_SEASON_CACHE: return
    try:
        try: ws = global_spreadsheet.worksheet("PREV_SEASON")
        except Exception:
            ws = global_spreadsheet.add_worksheet(title="PREV_SEASON", rows="400", cols="4")
            ws.update([["닉네임", "직전티어", "점수", "갱신"]])
        rows = ws.get_all_values()
        existing = {}
        for i, r in enumerate(rows[1:], start=2):
            if r and r[0]: existing[tnorm(r[0])] = (i, r)
        cells, appends = [], []
        stamp = time.strftime("%Y-%m-%d %H:%M")
        for k, (nm, pt, sc) in list(_PREV_SEASON_CACHE.items()):
            if k in existing:
                ri, r = existing[k]
                try: old = float(str(r[2]).strip()) if len(r) > 2 and str(r[2]).strip() else -1
                except Exception: old = -1
                if sc > old:
                    cells += [gspread.Cell(ri, 2, pt), gspread.Cell(ri, 3, sc), gspread.Cell(ri, 4, stamp)]
            else:
                appends.append([nm, pt, sc, stamp])
        if cells: ws.update_cells(cells)
        for a in appends: ws.append_row(a)
    except Exception: pass

def _load_prev_seasons():
    """PREV_SEASON 시트 → {tnorm(닉네임): score}. 없으면 {}."""
    out = {}
    try:
        if not global_spreadsheet: return out
        ws = global_spreadsheet.worksheet("PREV_SEASON")
        rows = ws.get_all_values()
        if not rows or len(rows) < 2: return out
        h = rows[0]
        ni = h.index("닉네임") if "닉네임" in h else 0
        si = h.index("점수") if "점수" in h else 2
        for r in rows[1:]:
            if len(r) > max(ni, si) and r[ni]:
                try: out[tnorm(r[ni])] = float(str(r[si]).strip())
                except Exception: pass
    except Exception: pass
    return out

# 🎯 [2026-12-10] MVP·ACE 선정용 포지션 눈금 — 협곡 시트 최근 90일(2026-09-09~12-10) 실제 AI점수의 포지션별 평균·표준편차.
#   AI점수는 포지션마다 절대 스케일이 달라 원점수로 뽑으면 원딜이 MVP 36%·서폿 7%를 가져갔다.
#   값은 고정(시트를 다시 읽지 않는다) — 산식 가중치를 바꾸면 이 표도 다시 잰다.
ROLE_SCORE_STATS = {
    "TOP": (22.30, 8.48), "JUNGLE": (26.07, 9.38), "MIDDLE": (22.84, 9.78),
    "BOTTOM": (25.12, 10.88), "UTILITY": (23.01, 7.97),
}
ROLE_SCORE_ALL = (23.87, 9.38)   # 칼바람·포지션 미상 — 전 포지션 합친 눈금(순서는 원점수와 같다)


def role_z_score(score, role, is_aram=False):
    """MVP·ACE 비교용 점수: 같은 포지션 평균 대비 Z. 칼바람·미상은 전체 눈금."""
    m, sd = ROLE_SCORE_ALL if is_aram else ROLE_SCORE_STATS.get(str(role or "").upper(), ROLE_SCORE_ALL)
    return (float(score) - m) / sd


# 평가 기준 (웹 squad.gg와 동일) — 신뢰도 강화: 베이지안 shrinkage + leave-one-out + z표준화 + AI점수 평균 + 솔랭
TIER_MIN_GAMES = 10            # 평가 최소 표본
TIER_MIN_EVAL = 5             # MVP/역적율 인정 최소 평가판
SHRINK_WR = 10               # 승률 shrinkage 강도(판수 등가) — 표본 적으면 평균으로 끌어당김
SHRINK_AI = 10               # AI점수 shrinkage 강도
SHRINK_EVAL = 5              # MVP/역적율 shrinkage 강도
ASSESS_Z = 0.85              # 고/저평가 임계(동티어 대비 z-합성점수)
# 합성 가중치 — 솔랭(객관 외부 실력) 최대, AI점수(내부 퍼포먼스) 다음. 솔랭 데이터 없으면 자동 재정규화.
W_SOLO, W_AI, W_WR, W_SOLOWR, W_MVP, W_TROLL = 0.35, 0.20, 0.15, 0.10, 0.10, 0.10  # [V81.26] 역적이 드물어진 만큼 역적율 가중 0.05→0.10(MVP와 동급)
SHRINK_SOLOWR = 20           # 솔랭 승률 shrinkage(솔랭은 판수 많아 강하게 안 당겨도 됨)

def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None
def _std(xs, mu):
    xs = [x for x in xs if x is not None]
    if len(xs) < 2 or mu is None: return None
    return (sum((x - mu) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5

def _player_metrics_from_stat(s):
    a = s.get("ALL", {})
    g = a.get("total", 0); w = a.get("wins", 0)
    et = a.get("eval_total", 0); mvp = a.get("mvp", 0); troll = a.get("troll", 0); ace = a.get("ace", 0)
    ai_sum = a.get("ai_sum", 0.0); ai_n = a.get("ai_n", 0)
    return {
        "games": g, "wins": w, "eval": et, "mvp": mvp, "troll": troll, "ace": ace, "ai_sum": ai_sum, "ai_n": ai_n,
        "wr": (w / g * 100) if g else None,
        "mvpRate": ((mvp + 0.5 * ace) / et * 100) if et else None,   # ACE는 MVP의 절반 가중으로 긍정 반영
        "trollRate": (troll / et * 100) if et else None,
        "aceRate": (ace / (g - w) * 100) if (g - w) > 0 else None,    # ACE획득률 = ACE ÷ 패배수(진 판에서만 %)
        "avgAI": (ai_sum / ai_n) if ai_n else None,
        "recent30": a.get("recent30", 0),   # [v82.27] 최근 30일 판수(십이귀월 활동 조건)
        "last": a.get("last", ""),          # 👻 마지막 기록일(YYYY-MM-DD) — 90일 유령 판정
    }

# 👥👻 십이귀월 분모 — 웹 index.html computeAssessments 의 elig 와 같은 규칙
#   · DEPARTED 탭(디스코드 탈퇴 간주)에 오른 사람 제외          [2026-08-19 웹 반영 · 분석기 누락]
#   · 데이터 마지막 기록일 기준 90일 무기록(유령) 제외            [2026-08-18 웹 반영 · 분석기 누락]
#   🐛 [2026-09-17 사장님 제보 "웹은 칼바람 상현1인데 웹훅은 2"] 분석기는 이 둘을 안 빼서 탈퇴자(귤 갓)가
#      후보에 남아 사장님 바로 아래 0.02 차이로 붙어 있었다. 산식을 아무리 맞춰도 분모가 다르면 명단이 갈린다.
SIBGUI_GHOST_DAYS = 90
_DEPARTED_CACHE = {"t": 0.0, "set": set()}
def _departed_set():
    """DEPARTED 탭 → {tnorm(닉)}. 30분 캐시. 실패하면 마지막 값(없으면 빈 집합 — 제외 없이 진행)."""
    if time.time() - _DEPARTED_CACHE["t"] < 1800: return _DEPARTED_CACHE["set"]
    try:
        import csv as _csv, io as _io
        rows = list(_csv.reader(_io.StringIO(_fetch_public_csv(DOCUMENT_ID, sheet="DEPARTED", headers=1, timeout=8))))
        if rows and rows[0] and str(rows[0][0]).strip() == "닉네임":
            _DEPARTED_CACHE["set"] = {tnorm(r[0]) for r in rows[1:] if r and str(r[0]).strip()}
            _DEPARTED_CACHE["t"] = time.time()
    except Exception as e:
        print(f"[sibguiwol] DEPARTED 읽기 실패(이전 값 유지): {type(e).__name__} {e}", flush=True)
        _DEPARTED_CACHE["t"] = time.time() - 1800 + 300      # 5분 뒤 재시도
    return _DEPARTED_CACHE["set"]

def _sibgui_ghost_cut(metrics_list):
    """유령 기준일 — '오늘'이 아니라 데이터의 마지막 기록일에서 90일 전(수집이 멈춰도 전원 유령화 방지, 웹과 동일)."""
    mx = max((str(m.get("last") or "") for m in metrics_list), default="")
    if not mx: return ""
    try:
        import datetime as _dt
        d = _dt.date.fromisoformat(mx) - _dt.timedelta(days=SIBGUI_GHOST_DAYS)
        return d.isoformat()
    except Exception: return ""

def _sibgui_excluded(nm, m, aliases, ghost_cut, departed):
    """십이귀월 분모에서 빼야 하나 — 탈퇴자(현재닉·과거닉 모두 대조) 또는 유령."""
    if departed and (tnorm(nm) in departed or any(tnorm(a) in departed for a in (aliases or ()))): return True
    if ghost_cut and str(m.get("last") or "") < ghost_cut: return True
    return False

def compute_tier_assessment():
    """동티어 평균 대비 고/저평가 판정 — 신뢰도 강화판.
    (1)베이지안 shrinkage로 소표본 노이즈 억제 (2)본인 제외 leave-one-out 평균
    (3)지표별 z-표준화로 스케일 통일 (4)AI 종합점수 평균 도입(가장 조밀한 신호).
    반환: (assessments[list], tier_avg[dict])"""
    with gui_lock:
        _hofc = gui_data.get("hof_classic", {})
        gstats = _hofc.get("global_stats", {}).get("전체 (ALL)", {})
        aliases = _hofc.get("aliases", {})
    solo = _load_solo_ranks()                    # {puuid: {score, wins, losses, wr}} (없으면 {})
    # [v81.31 보류] 직전시즌 블렌드 중단 — 현재시즌 점수만 사용(v81.28 이전과 동일). 사유는 위 캡처부 주석 참고.
    members = []  # (tier, name, metrics)
    for _pk, s in gstats.items():
        nm = s.get("name", "")
        t = tier_of(nm)
        if not t:
            for _al in aliases.get(_pk, ()):     # 닉변 시 과거 닉으로 티어 복원
                t = tier_of(_al)
                if t: break
        if not t: continue
        m = _player_metrics_from_stat(s)
        # 닉변 대응: 현재닉+과거닉 후보 중 '현시즌 데이터 보유'(wr 있음) 엔트리 우선
        # (peak-only 엔트리가 현재닉에 걸려 과거닉의 실제 현시즌 기록을 가리는 것 방지 — 리뷰 확인 결함)
        _cands = [solo.get(tnorm(nm))] + [solo.get(tnorm(_al)) for _al in aliases.get(_pk, ())]
        _cands = [c for c in _cands if c]
        sr = next((c for c in _cands if c.get("wr") is not None), _cands[0] if _cands else None)
        m["soloScore"] = sr.get("score") if sr else None
        m["soloWR"] = sr.get("wr") if sr else None
        m["soloW"] = sr.get("wins", 0) if sr else 0
        m["soloL"] = sr.get("losses", 0) if sr else 0
        m["_aliases"] = list(aliases.get(_pk, ()))
        members.append((t, nm, m))

    # 👥👻 분모(elig) = 10판↑ 이고 탈퇴자·유령이 아닌 사람 — 웹 computeAssessments 와 동일. 카드(out)는 전원 나온다.
    _dep = _departed_set(); _gcut = _sibgui_ghost_cut([m for _, _, m in members])
    elig = [(t, nm, m) for (t, nm, m) in members
            if m["games"] >= TIER_MIN_GAMES and not _sibgui_excluded(nm, m, m.get("_aliases"), _gcut, _dep)]
    # 전체 사전평균(shrinkage prior)
    g_wr  = _mean([m["wr"] for _, _, m in elig]) or 50.0
    g_ai  = _mean([m["avgAI"] for _, _, m in elig if m["avgAI"] is not None]) or 0.0
    g_mvp = _mean([m["mvpRate"] for _, _, m in elig if m["eval"] >= TIER_MIN_EVAL]) or 10.0
    g_tr  = _mean([m["trollRate"] for _, _, m in elig if m["eval"] >= TIER_MIN_EVAL]) or 10.0
    g_solowr = _mean([m["soloWR"] for _, _, m in elig if m["soloWR"] is not None]) or 50.0

    def shrunk(m):
        wr = (m["wins"] + SHRINK_WR * (g_wr / 100.0)) / (m["games"] + SHRINK_WR) * 100.0
        ai = ((m["ai_sum"] + SHRINK_AI * g_ai) / (m["ai_n"] + SHRINK_AI)) if m["ai_n"] > 0 else None
        if m["eval"] >= TIER_MIN_EVAL:
            mvp = (m["mvp"] + 0.5 * m.get("ace", 0) + SHRINK_EVAL * (g_mvp / 100.0)) / (m["eval"] + SHRINK_EVAL) * 100.0   # [2026-09-10] ACE 0.5 — 웹·툴링과 동일
            tr  = (m["troll"] + SHRINK_EVAL * (g_tr / 100.0)) / (m["eval"] + SHRINK_EVAL) * 100.0
        else:
            mvp = tr = None
        ss = m["soloScore"]                       # 솔랭 점수는 많은 판수 기반 안정값 → 원값 사용
        if m["soloWR"] is not None:
            swr = (m["soloW"] + SHRINK_SOLOWR * (g_solowr / 100.0)) / (m["soloW"] + m["soloL"] + SHRINK_SOLOWR) * 100.0
        else:
            swr = None
        return {"wr": wr, "ai": ai, "mvp": mvp, "tr": tr, "solo": ss, "solowr": swr}

    # ⚠️ sh 는 '카드가 나올 모든 인원'(10판↑)에 계산 — elig 에서 빠진 탈퇴자·유령 카드가 KeyError 로 죽지 않게(웹 2026-08-19 장애와 같은 함정)
    sh = {id(m): shrunk(m) for _, _, m in members if m["games"] >= TIER_MIN_GAMES}
    by_tier = {}
    for t, nm, m in elig:
        by_tier.setdefault(t, []).append(m)
    # 티어 표본 부족 시 폴백용 global std
    def _col(k): return [sh[id(m)][k] for _, _, m in elig]
    G_STD = {k: (_std(_col(k), _mean(_col(k))) or 1.0) for k in ("wr", "ai", "mvp", "tr", "solo", "solowr")}

    tier_avg = {}
    for t, ms in by_tier.items():
        tier_avg[t] = {
            "wr": _mean([sh[id(m)]["wr"] for m in ms]),
            "ai": _mean([sh[id(m)]["ai"] for m in ms]),
            "mvp": _mean([sh[id(m)]["mvp"] for m in ms]),
            "troll": _mean([sh[id(m)]["tr"] for m in ms]),
            "solo": _mean([sh[id(m)]["solo"] for m in ms]),
            "solowr": _mean([sh[id(m)]["solowr"] for m in ms]),
            "n": len(ms),
        }

    out = []
    for t, nm, m in members:
        if m["games"] < TIER_MIN_GAMES:
            out.append({"name": nm, "tier": t, "label": "표본부족", "games": m["games"], "detail": None}); continue
        peers = [x for x in by_tier.get(t, []) if x is not m]    # leave-one-out
        s_me = sh[id(m)]
        def z(metric, gkey):
            me = s_me[metric]
            if me is None: return None
            vals = [sh[id(x)][metric] for x in peers if sh[id(x)][metric] is not None]
            mu = _mean(vals)
            if mu is None: return 0.0                # 동티어 비교군 없음 → 중립
            sd = _std(vals, mu) or 0.0
            sd = max(sd, 0.6 * G_STD[gkey])           # 소티어(표본 2~3명) std가 작아 z 폭주하는 것 방지(전체분포 하한)
            return (me - mu) / sd
        z_wr, z_ai, z_mvp, z_tr = z("wr","wr"), z("ai","ai"), z("mvp","mvp"), z("tr","tr")
        z_solo, z_solowr = z("solo","solo"), z("solowr","solowr")
        terms = []
        if z_solo   is not None: terms.append((W_SOLO, z_solo))     # 솔랭 점수(객관 외부 실력) = 최대 가중
        if z_ai     is not None: terms.append((W_AI, z_ai))
        if z_wr     is not None: terms.append((W_WR, z_wr))
        if z_solowr is not None: terms.append((W_SOLOWR, z_solowr))
        if z_mvp    is not None: terms.append((W_MVP, z_mvp))
        if z_tr     is not None: terms.append((W_TROLL, -z_tr))     # 역적율↑ = 나쁨 → 부호 반전
        wsum = sum(w for w, _ in terms) or 1.0
        composite = sum(w * zz for w, zz in terms) / wsum          # 가중치 재정규화된 z-합성
        if composite >= ASSESS_Z: label = "저평가"
        elif composite <= -ASSESS_Z: label = "고평가"
        else: label = "적절"
        avg = tier_avg.get(t, {})
        out.append({"name": nm, "tier": t, "label": label, "games": m["games"], "detail": {
            "wr": round(m["wr"]) if m["wr"] is not None else None, "wrAvg": round(avg["wr"]) if avg.get("wr") is not None else None,
            "ai": round(m["avgAI"], 1) if m["avgAI"] is not None else None, "aiAvg": round(avg["ai"], 1) if avg.get("ai") is not None else None,
            "mvp": round(m["mvpRate"]) if m["mvpRate"] is not None else None, "mvpAvg": round(avg["mvp"]) if avg.get("mvp") is not None else None,
            "troll": round(m["trollRate"]) if m["trollRate"] is not None else None, "trollAvg": round(avg["troll"]) if avg.get("troll") is not None else None,
            "ace": round(m["aceRate"]) if m.get("aceRate") is not None else None,
            "solo": round(m["soloScore"]) if m["soloScore"] is not None else None, "soloAvg": round(avg["solo"]) if avg.get("solo") is not None else None,
            "soloWR": round(m["soloWR"]) if m["soloWR"] is not None else None,
            "score": round(composite, 2),
        }})

    # 🗡 상현 파워랭킹: 솔로랭크 보유 + 내전 10판↑(elig) 중 종합 파워점수(전체평균 z, 기존 가중치) top3
    _GM = {k: _mean(_col(k)) for k in ("wr", "ai", "mvp", "tr", "solo", "solowr")}
    def _zg(s_, k):
        v = s_[k]
        if v is None or _GM.get(k) is None: return None
        return (v - _GM[k]) / (G_STD[k] or 1.0)
    _powered = []
    for _t, _nm, _m in elig:
        s_ = sh[id(_m)]
        if s_["solo"] is None: continue
        if _m.get("recent30", 0) < 5: continue   # [v82.27 사장님 지시] 최근 30일 5판↑만 십이귀월 편성(유령 방지)
        _tm = []
        for _w, _zk, _neg in ((W_SOLO,"solo",1),(W_AI,"ai",1),(W_WR,"wr",1),(W_SOLOWR,"solowr",1),(W_MVP,"mvp",1),(W_TROLL,"tr",-1)):
            _z = _zg(s_, _zk)
            if _z is not None: _tm.append((_w, _neg * _z))
        _ws = sum(w for w, _ in _tm) or 1.0
        _powered.append((sum(w * zz for w, zz in _tm) / _ws, (s_["solo"] if s_["solo"] is not None else -1e9), _nm, _t))
    # 파워 내림차순, 동점 시 솔랭↑, 그래도 같으면 이름순(웹과 동일 규칙 → 웹·앱 순위 일관)
    _powered.sort(key=lambda x: (-x[0], -x[1], x[2]))
    # [2026-08-07 사장님 지시 — 동서 구분 삭제] 상현 6 = 0·1티어 리그 상위 6(구 서부 상현),
    # 하현 6 = 2·3티어 리그 상위 6(구 동부 상현 승격). 나머지 하현 폐지 — 웹 index.html과 동일 규칙.
    def _league_of(t): return "서부" if str(t)[:1] in ("0", "1") else "동부"
    _title_by_name = {}
    _west = [x for x in _powered if _league_of(x[3]) == "서부"]
    _east = [x for x in _powered if _league_of(x[3]) == "동부"]
    for _i, (_p, _s, _nm, _t4) in enumerate(_west[:6]): _title_by_name[_nm] = "상현 " + str(_i + 1)
    for _i, (_p, _s, _nm, _t4) in enumerate(_east[:6]): _title_by_name[_nm] = "하현 " + str(_i + 1)
    for o in out:
        _t = _title_by_name.get(o["name"])
        if _t: o["title"] = _t

    # 🎯 평가로직 = 클랜 전체 기준 재배치(웹 index.html과 동일). elig 전원을 전체평균 z 절대파워로 세운 뒤
    # 실제 티어 분포와 같은 칸 수(_slots)에 성적순 재배치 → 추정 티어가 현 티어보다 위=저평가/아래=고평가/같음=적절.
    # (전체를 한 통에 넣되 슬롯 수를 실제 분포에 맞춰 '상위티어=전원저평가' 붕괴 방지 = 사장님 '전체 한 그룹' 관점)
    _TORD = ['0','1上','1中','1下','2上','2中','2下','3上','3中','3下']
    _torder = [t for t in _TORD if t in by_tier] + [t for t in by_tier if t not in _TORD]
    _slots = []
    for _t in _torder:
        for _ in range(len(by_tier[_t])): _slots.append(_t)
    def _tidx(t): return _TORD.index(t) if t in _TORD else 99
    _pa = []
    for _t, _nm, _m in elig:
        s_ = sh[id(_m)]
        _tm = []
        for _w, _zk, _neg in ((W_SOLO,"solo",1),(W_AI,"ai",1),(W_WR,"wr",1),(W_SOLOWR,"solowr",1),(W_MVP,"mvp",1),(W_TROLL,"tr",-1)):
            _z = _zg(s_, _zk)
            if _z is not None: _tm.append((_w, _neg * _z))
        _ws = sum(w for w, _ in _tm) or 1.0
        _pa.append((sum(w * zz for w, zz in _tm) / _ws, _nm, _t))
    _pa.sort(key=lambda x: (-x[0], x[1]))
    _N = len(_pa) or 1
    _impl = {}
    for _i, (_p, _nm, _t) in enumerate(_pa):
        _it = _slots[_i] if _i < len(_slots) else _t
        _di = _tidx(_t) - _tidx(_it)
        # ±1등급(약 0.5티어) 이내 = 적절, 2등급 이상 벌어질 때만 저/고평가
        _lab = "저평가" if _di >= 2 else ("고평가" if _di <= -2 else "적절")
        _impl[_nm] = (_it, max(1, round((_i + 1) / _N * 100.0)), _lab)
    for o in out:
        _info = _impl.get(o["name"])
        if _info and o.get("detail") is not None:
            o["implTier"], o["implPct"], o["label"] = _info[0], _info[1], _info[2]

    return out, tier_avg

# ===== 🩸 십이귀월(상현/하현) 로스터 계산 (디스코드 발송은 2026-10-11 제거 — 웹으로만 본다) =====
#   [2026-09-14 사장님 지시 "변동 실시간 알림 말고 하루에 한 번 — 협곡도 칼바람도"]
#   원인: 15분마다 HOF 를 갱신하며 명단이 '순서만' 바뀌어도 발송(2026-07-29 규칙)했는데, 칼바람은 표본이 얇아
#   판 한두 개로 12인 순위가 계속 뒤집혀 활동 많은 날엔 갱신 주기마다 웹훅이 나갔다. 이제는 하루 1회(09시 이후
#   첫 HOF 갱신 때) '오늘의 십이귀월' 로 협곡·칼바람 각 1장만 — 어제 명단과의 변동을 같은 카드에 적는다.
def _sibguiwol_roster(league=""):
    """[v82.26] league='서부'/'동부' — 해당 리그 상현1~6·하현1~6 순서 리스트(12개, 빈칸 가능). 없으면 None."""
    try:
        assessments, _ = compute_tier_assessment()
    except Exception:
        return None
    by_title = {}
    for a in assessments:
        _t = a.get("title")
        if _t: by_title[_t] = str(a.get("name", ""))
    _pre = (league + " ") if league else ""
    seq = [by_title.get(f"{_pre}상현 {i}", "") for i in range(1, 7)] + [by_title.get(f"{_pre}하현 {i}", "") for i in range(1, 7)]
    return seq if any(seq) else None

def _sibguiwol_aram_roster():
    """칼바람(KIWI) 파워랭킹 top12 — 웹 index.html 칼바람 내부티어와 동일 산식(2026-07-20 사장님 결정:
    '솔랭 고티어의 체급도 영향이 분명 존재'). 후보=내부티어 보유+솔랭 보유+칼바람 10판↑,
    지표=칼바람 성적(wr/ai/mvp/tr) + 솔랭점수/솔랭승률, 가중치·타이브레이커 전부 협곡 _powered와 동일."""
    try:
        with gui_lock:
            _hofa = gui_data.get("hof_aram", {})
            gstats = _hofa.get("global_stats", {}).get("전체 (ALL)", {})
            aliases = _hofa.get("aliases", {})
        if not gstats: return None
        solo = _load_solo_ranks()
        ms = []
        for _pk, s in gstats.items():
            nm = s.get("name", "")
            t = tier_of(nm)
            if not t:
                for _al in aliases.get(_pk, ()):
                    t = tier_of(_al)
                    if t: break
            if not t: continue                       # 웹과 동일: 내부티어 보유자만
            m = _player_metrics_from_stat(s)
            if m["games"] < TIER_MIN_GAMES: continue
            _cands = [solo.get(tnorm(nm))] + [solo.get(tnorm(_al)) for _al in aliases.get(_pk, ())]
            _cands = [c for c in _cands if c]
            sr = next((c for c in _cands if c.get("wr") is not None), _cands[0] if _cands else None)
            m["soloScore"] = sr.get("score") if sr else None
            m["soloWR"] = sr.get("wr") if sr else None
            m["soloW"] = sr.get("wins", 0) if sr else 0
            m["soloL"] = sr.get("losses", 0) if sr else 0
            m["_aliases"] = list(aliases.get(_pk, ()))
            ms.append((nm, m))
        # 👥👻 분모 = 탈퇴자·유령 제외(웹 elig 와 동일) — 이 필터가 없어 탈퇴자가 명단에 끼어 웹과 어긋났다(2026-09-17)
        _dep = _departed_set(); _gcut = _sibgui_ghost_cut([m for _, m in ms])
        ms = [(nm, m) for nm, m in ms if not _sibgui_excluded(nm, m, m.get("_aliases"), _gcut, _dep)]
        if len(ms) < 2: return None
        g_wr  = _mean([m["wr"] for _, m in ms]) or 50.0
        g_ai  = _mean([m["avgAI"] for _, m in ms if m["avgAI"] is not None]) or 0.0
        g_mvp = _mean([m["mvpRate"] for _, m in ms if m["eval"] >= TIER_MIN_EVAL]) or 10.0
        g_tr  = _mean([m["trollRate"] for _, m in ms if m["eval"] >= TIER_MIN_EVAL]) or 10.0
        g_solowr = _mean([m["soloWR"] for _, m in ms if m["soloWR"] is not None]) or 50.0
        sh = {}
        for nm, m in ms:
            wr = (m["wins"] + SHRINK_WR * (g_wr / 100.0)) / (m["games"] + SHRINK_WR) * 100.0
            ai = ((m["ai_sum"] + SHRINK_AI * g_ai) / (m["ai_n"] + SHRINK_AI)) if m["ai_n"] > 0 else None
            if m["eval"] >= TIER_MIN_EVAL:
                mvp = (m["mvp"] + 0.5 * m.get("ace", 0) + SHRINK_EVAL * (g_mvp / 100.0)) / (m["eval"] + SHRINK_EVAL) * 100.0   # [2026-09-10] ACE 0.5 — 웹·툴링과 동일
                tr  = (m["troll"] + SHRINK_EVAL * (g_tr / 100.0)) / (m["eval"] + SHRINK_EVAL) * 100.0
            else:
                mvp = tr = None
            if m["soloWR"] is not None:
                swr = (m["soloW"] + SHRINK_SOLOWR * (g_solowr / 100.0)) / (m["soloW"] + m["soloL"] + SHRINK_SOLOWR) * 100.0
            else:
                swr = None
            sh[nm] = {"wr": wr, "ai": ai, "mvp": mvp, "tr": tr, "solo": m["soloScore"], "solowr": swr}
        def _col(k): return [sh[nm][k] for nm, _ in ms]
        GM  = {k: _mean(_col(k)) for k in ("wr", "ai", "mvp", "tr", "solo", "solowr")}
        GSD = {k: (_std(_col(k), GM[k]) or 1.0) for k in ("wr", "ai", "mvp", "tr", "solo", "solowr")}
        ranked = []
        for nm, m in ms:
            if sh[nm]["solo"] is None: continue      # 웹과 동일: 솔랭 보유자만 후보
            # ⚔️ [2026-08-19 웹 반영 '칼바람은 통산 기준'] 최근 30일 게이트 없음 — 칼바람은 몰아서 하는 모드라
            #    통산 65판인 사람도 최근 0판이 되어 12자리가 비었다. 유령 방지는 위의 90일 필터가 맡는다.
            tm = []
            for w, k, neg in ((W_SOLO, "solo", 1), (W_AI, "ai", 1), (W_WR, "wr", 1),
                              (W_SOLOWR, "solowr", 1), (W_MVP, "mvp", 1), (W_TROLL, "tr", -1)):
                v = sh[nm][k]
                if v is None or GM[k] is None: continue
                tm.append((w, neg * (v - GM[k]) / GSD[k]))
            ws = sum(w for w, _ in tm) or 1.0
            ranked.append((sum(w * zz for w, zz in tm) / ws, (sh[nm]["solo"] if sh[nm]["solo"] is not None else -1e9), nm))
        ranked.sort(key=lambda x: (-x[0], -x[1], x[2]))
        seq = [nm for _, _, nm in ranked[:12]]
        seq += [""] * (12 - len(seq))
        return seq if any(seq) else None
    except Exception:
        return None

# 🔕 [2026-10-11 사장님 지시 "십이귀월 디스코드 웹훅 보내주는거 제거해줘 웹으로만 보게 하자"]
#    십이귀월 디스코드 발송(오늘의 십이귀월 · 재편 공지)은 없앴다 — 명단은 웹(내부티어)에서만 본다.
#    위의 명단 계산(_sibguiwol_roster · _sibguiwol_aram_roster)은 웹·툴링과 일치 검증(parity.py)에 쓰이므로 남긴다.


# ===== 📊 [v81.96] 사전집계 재계산(호스트) — 원본 전량스캔을 '호스트 1대·주기당 1회'로 이동 =====
#   Phase2a: additive(집계 탭 STAT_CHAMP/STAT_PLAYER만 씀, 어떤 읽기경로도 안 바꿈). 소비자 전환은 Phase2b(crunch)·3(웹).
_STAT_LAST_REBUILD = [0.0]
def rebuild_stat_aggregate():
    """CLASSIC_NORMAL(gviz) → STAT_CHAMP(키|소환사명|챔피언|포지션|판수|승) + STAT_PLAYER(종합) 재작성(서비스계정 REST clear+put).
       호스트만(호출부 load_bot_token 게이트=단일 writer). 실패/급감 시 조용히 스킵(집계 없으면 소비자가 원본 폴백)."""
    import urllib.request as _u, csv as _csv, io as _io
    from collections import defaultdict as _dd
    try:
        _url = f"https://docs.google.com/spreadsheets/d/{DOCUMENT_ID}/gviz/tq?tqx=out:csv&gid=1926038351&headers=1"  # CLASSIC_NORMAL
        _rows = list(_csv.reader(_io.StringIO(_u.urlopen(_u.Request(_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read().decode("utf-8"))))
        if not _rows or len(_rows) < 2: return
        _h = _rows[0]; _ci = {c: i for i, c in enumerate(_h)}
        _need = ["게임ID", "소환사명", "PUUID", "진영", "포지션", "챔피언", "결과", "매치평가", "점수"]
        if any(c not in _ci for c in _need): return
        G, NM, PU, SD, PO, CH, RS, EV, SC = [_ci[c] for c in _need]
        BN = _ci.get("밴", -1)   # 약점발견(STAT_BAN)용, 없으면 스킵
        DT = _ci.get("날짜", -1)  # 🌱 첫기록(뉴비 새싹 폴백)용, 없으면 빈칸
        _first = {}
        SKIP_BAN = {"밴 없음", "밴 안함", "기록 대기", "결과 대기", "평가 대기", "알수없음", ""}
        _seen = set(); _champ = _dd(lambda: [0, 0]); _disp = {}
        _pl = _dd(lambda: [0, 0, 0, 0, 0, 0.0, 0, 0, 0, 0, 0])   # g,w,mvp,tr,ace,ssum,sn,bg,bw,rg,rw
        _gban = _dd(set)                                        # gid -> {밴 챔프}
        _roster = _dd(lambda: {"블루팀": set(), "레드팀": set(), "win": None})  # gid -> 진영별 pk + 승리진영
        _seq = _dd(list); _seqseen = set()                     # pk -> 결과열(게임dedup, 연승용)
        _pchamps = _dd(set); _pgames = _dd(dict)               # pk -> 챔프풀 / {gid:win} (약점용)
        # 🎯 [v83.4] 포지션별 약점 — 그 사람이 '그 포지션으로 뛴 판'에서만 센다.
        #   STAT_BAN 에 포지션 열을 더하면 안 된다: 읽는 쪽이 BAN[(키,챔프)] = ... 로 '대입'이라
        #   행이 포지션만큼 쪼개지는 순간 마지막 포지션 값만 남아 구버전 클라이언트가 조용히 틀린다.
        #   그래서 별도 탭(STAT_BAN_POS)으로 낸다 — 구버전은 읽지 않으므로 영향이 없다.
        _pchamps_pos = _dd(set); _pgpos = _dd(dict)            # (pk,포지션) -> 챔프풀 / pk -> {gid: 포지션}
        # [v82.5] PUUID 누락 행을 crunch와 동일하게 이름→PUUID 폴백으로 본계 키에 합산(키 분리로 판수 어긋나던 것 수정)
        _name_fb = {}
        for r in _rows[1:]:
            if len(r) <= max(PU, NM): continue
            _pu = str(r[PU]).strip().lower()
            _mn = get_main_name(str(r[NM]).strip())
            if _pu and _mn: _name_fb[_mn] = _pu
        for r in _rows[1:]:
            if len(r) <= max(G, NM, PU, SD, CH, RS): continue
            gid = str(r[G]).strip()
            pk = str(r[PU]).strip().lower() or _name_fb.get(get_main_name(str(r[NM]).strip()), tnorm(r[NM]))
            if not pk: continue
            if BN != -1 and BN < len(r):                       # 게임별 밴 집합(행 반복 무관, set 누적)
                for _b in str(r[BN]).split(","):
                    _b = _b.strip()
                    if _b and _b not in SKIP_BAN: _gban[gid].add(_b)
            pos = str(r[PO]).strip() if PO < len(r) else ""
            sd = str(r[SD]).strip()
            res = str(r[RS]).strip(); win = 1 if res == "승리" else 0; dec = res in ("승리", "패배"); cc = str(r[CH]).strip()
            if not dec: continue                                  # [v82.5] crunch와 동일: 결과 미확정 행 제외
            k = (gid, pk)                                         # [v82.5] crunch와 동일: 게임당 1레코드(첫 행 채택)
            if k in _seen: continue
            _seen.add(k); _disp[pk] = str(r[NM]).strip()
            if cc:
                e = _champ[(pk, cc, pos)]; e[0] += 1; e[1] += win; _pchamps[pk].add(cc)
                if pos: _pchamps_pos[(pk, pos)].add(cc)
            p = _pl[pk]
            p[0] += 1; p[1] += win
            _d10 = str(r[DT]).strip()[:10] if 0 <= DT < len(r) else ""
            if len(_d10) == 10 and _d10[4] == "-" and (pk not in _first or _d10 < _first[pk]): _first[pk] = _d10
            ev = str(r[EV]).strip() if EV < len(r) else ""
            if ev == "MVP": p[2] += 1
            elif ev == "역적": p[3] += 1
            elif ev == "ACE": p[4] += 1
            try:
                if SC < len(r) and str(r[SC]).strip(): p[5] += float(r[SC]); p[6] += 1
            except Exception: pass
            if sd == "블루팀": p[7] += 1; p[8] += win
            elif sd == "레드팀": p[9] += 1; p[10] += win
            _side = "블루팀" if sd == "블루팀" else "레드팀"   # [v82.5] crunch games_dict와 동일: 빈 진영도 레드로(동일 quirk 유지)
            _roster[gid][_side].add(pk)
            if win: _roster[gid]["win"] = _side
            if dec and (gid, pk) not in _seqseen:              # 연승 시퀀스(게임 dedup, append순=시간순)
                _seqseen.add((gid, pk)); _seq[pk].append(res); _pgames[pk][gid] = win
                _pgpos[pk][gid] = pos
        def _streak(pk):
            s = _seq.get(pk, [])
            if not s: return 0
            cur = s[-1]; c = 0
            for x in reversed(s):
                if x == cur: c += 1
                else: break
            return c if cur == "승리" else (-c if cur == "패배" else 0)
        # 같은팀 시너지(진영별 분리 — crunch가 '현재 배정 진영의 동반 게임만' 계산하므로) / 맞상대 상성
        _syn = _dd(lambda: [0, 0]); _nem = _dd(lambda: [0, 0])
        for gid, rr in _roster.items():
            w = rr["win"]
            if w is None: continue
            for side in ("블루팀", "레드팀"):
                mem = sorted(rr[side])
                for i in range(len(mem)):
                    for j in range(i + 1, len(mem)):
                        se = _syn[(mem[i], mem[j], side)]; se[0] += 1; se[1] += (1 if side == w else 0)
            for b in rr["블루팀"]:
                for rd in rr["레드팀"]:
                    a1, a2 = sorted([b, rd]); ne = _nem[(a1, a2)]; ne[0] += 1
                    ne[1] += (1 if w == ("블루팀" if a1 == b else "레드팀") else 0)
        # 약점(선수 챔프가 그 선수 게임에서 밴된 판수)
        _ban = _dd(lambda: [0, 0]); _banp = _dd(lambda: [0, 0])
        for pk, gw in _pgames.items():
            _gp = _pgpos.get(pk, {})
            for gid, win in gw.items():
                _po = _gp.get(gid, "")
                for bc in _gban.get(gid, ()):
                    if bc in _pchamps[pk]:
                        be = _ban[(pk, bc)]; be[0] += 1; be[1] += win
                    if _po and bc in _pchamps_pos.get((pk, _po), ()):
                        bp = _banp[(pk, bc, _po)]; bp[0] += 1; bp[1] += win
        champ_vals = [["키", "소환사명", "챔피언", "포지션", "판수", "승"]]
        for (pk, c, pos), e in _champ.items():
            if e[0] > 0: champ_vals.append([pk, _disp.get(pk, ""), c, pos, e[0], e[1]])
        # 🌱 칼바람(KIWI_KIWI)에서 먼저 뛴 사람도 있다 — 첫기록은 두 모드 중 이른 날짜(협곡 선수 키에만 얹는다)
        try:
            _ku = f"https://docs.google.com/spreadsheets/d/{DOCUMENT_ID}/gviz/tq?tqx=out:csv&sheet=KIWI_KIWI&headers=1"
            _kr = list(_csv.reader(_io.StringIO(_u.urlopen(_u.Request(_ku, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read().decode("utf-8"))))
            _kc = {c: i for i, c in enumerate(_kr[0])} if _kr else {}
            if {"날짜", "소환사명", "결과"} <= set(_kc):
                _kd, _kn, _kres, _kp = _kc["날짜"], _kc["소환사명"], _kc["결과"], _kc.get("PUUID", -1)
                for r in _kr[1:]:
                    if len(r) <= max(_kd, _kn, _kres) or str(r[_kres]).strip() not in ("승리", "패배"): continue
                    _kpk = (str(r[_kp]).strip().lower() if 0 <= _kp < len(r) else "") or _name_fb.get(get_main_name(str(r[_kn]).strip()), "")
                    _d10 = str(r[_kd]).strip()[:10]
                    if _kpk in _pl and len(_d10) == 10 and _d10[4] == "-" and (_kpk not in _first or _d10 < _first[_kpk]): _first[_kpk] = _d10
        except Exception as _ke:
            print(f"[stat_agg] 칼바람 첫기록 합산 건너뜀: {type(_ke).__name__}", flush=True)
        # 🌱 '첫기록' 은 맨 끝 열 — 읽는 쪽이 전부 열 이름으로 찾으므로 구버전 클라이언트는 그냥 무시한다
        player_vals = [["키", "소환사명", "총판수", "총승", "MVP", "역적", "ACE", "점수합", "점수판수", "블루판", "블루승", "레드판", "레드승", "연승", "첫기록"]]
        for pk, p in _pl.items():
            player_vals.append([pk, _disp.get(pk, ""), p[0], p[1], p[2], p[3], p[4], round(p[5], 1), p[6], p[7], p[8], p[9], p[10], _streak(pk), _first.get(pk, "")])
        syn_vals = [["키A", "키B", "진영", "판수", "같은팀승"]] + [[a, b, sd_, e[0], e[1]] for (a, b, sd_), e in _syn.items() if e[0] >= 5]
        nem_vals = [["키A", "키B", "판수", "A측승"]] + [[a, b, e[0], e[1]] for (a, b), e in _nem.items() if e[0] >= 5]
        ban_vals = [["키", "챔피언", "밴판수", "밴판승"]] + [[pk, c, e[0], e[1]] for (pk, c), e in _ban.items() if e[0] >= 3]
        banpos_vals = ([["키", "챔피언", "포지션", "밴판수", "밴판승"]]
                       + [[pk, c, po, e[0], e[1]] for (pk, c, po), e in _banp.items() if e[0] >= 3])
        if len(player_vals) < 20 or len(champ_vals) < 50: return   # 안전판: 읽기 실패/급감 시 덮어쓰기 금지
        scope = ["https://www.googleapis.com/auth/spreadsheets"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(resource_path('credentials.json.json'), scope)
        tok = creds.get_access_token().access_token
        H = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}
        _tabs = (("STAT_CHAMP", champ_vals), ("STAT_PLAYER", player_vals),
                 ("STAT_SYNERGY", syn_vals), ("STAT_NEMESIS", nem_vals), ("STAT_BAN", ban_vals),
                 ("STAT_BAN_POS", banpos_vals))
        try:   # 신규 집계탭 없으면 생성(호스트 최초 1회)
            _ws = {ws.title: ws for ws in global_spreadsheet.worksheets()} if global_spreadsheet else {}
            for _t in ("STAT_SYNERGY", "STAT_NEMESIS", "STAT_BAN", "STAT_BAN_POS"):
                if _t not in _ws:
                    try: global_spreadsheet.add_worksheet(title=_t, rows=20000, cols=8)
                    except Exception: pass
            # ⚠️ 값 쓰기(values.update)는 격자를 자동으로 늘려주지 않는다 — 행이 넘치면 통째로 실패한다.
            #   STAT_BAN 은 2000행짜리 탭에 이미 1860행이라 곧 벽에 닿는다(2026-08-13 실측).
            #   내용이 탭보다 커졌으면 먼저 늘려 둔다.
            for _t, _v in _tabs:
                w = _ws.get(_t)
                if w is not None and getattr(w, "row_count", 0) and len(_v) + 20 > w.row_count:
                    try:
                        w.resize(rows=len(_v) + 5000)
                        print(f"[stat_agg] {_t} 탭 행 확장 → {len(_v)+5000}", flush=True)
                    except Exception: pass
                #   🌱 [2026-09-24] 열도 같다 — STAT_PLAYER 는 14열 탭인데 '첫기록'(15번째)을 더했다. 모자라면 먼저 늘린다.
                _wd = max((len(r) for r in _v), default=0)
                if w is not None and getattr(w, "col_count", 0) and w.col_count < _wd:
                    try:
                        w.add_cols(_wd - w.col_count)
                        print(f"[stat_agg] {_t} 탭 열 확장 → {_wd}", flush=True)
                    except Exception as _ce: print(f"[stat_agg] {_t} 열 확장 실패: {type(_ce).__name__}", flush=True)
        except Exception: pass
        for tab, vals in _tabs:
            base = f"https://sheets.googleapis.com/v4/spreadsheets/{DOCUMENT_ID}/values/{tab}"
            try:
                #   쓰고 나서 남는 아래 행만 지운다 — 예전엔 먼저 지우고 썼는데, 쓰기가 실패하면(격자 초과 등) 탭이 빈 채로 남아
                #   모든 PC 가 무거운 원본 경로로 떨어졌다. 이제 쓰기가 실패하면 옛 값이 그대로 남는다.
                _pr = requests.put(base + "!A1?valueInputOption=RAW", headers=H, data=json.dumps({"values": vals}), timeout=60)
                if getattr(_pr, "status_code", 200) != 200:
                    print(f"[stat_agg] {tab} 쓰기 거부 HTTP {_pr.status_code} — 옛 값 유지: {str(getattr(_pr, 'text', ''))[:160]}", flush=True); continue
                requests.post(base + f"!A{len(vals) + 1}:Z1000000:clear", headers=H, timeout=30)
            except Exception as _we:
                print(f"[stat_agg] {tab} 쓰기 실패: {type(_we).__name__}", flush=True)
        print(f"[stat_agg] 사전집계 갱신 — CHAMP {len(champ_vals)-1} · PLAYER {len(player_vals)-1} · SYN {len(syn_vals)-1} · NEM {len(nem_vals)-1} · BAN {len(ban_vals)-1} · BANPOS {len(banpos_vals)-1}", flush=True)
    except Exception as e:
        print(f"[stat_agg] 재계산 실패(무시): {type(e).__name__}: {e}", flush=True)

def _fix_pack_minutes(o):
    """🩹 [2026-10-10 사장님 제보 「일단즐겨 서포터 웹 명예의 전당 DPM 이 이상하다」] '지표' 팩의 m 이 게임 시간(분)이 아니라 분당 CS 로 들어간 행을 되돌린다.
    2026-09-19·09-22 다섯 판(#8387155519 #8387222960 #8387316403 #8390902575 #8391010034, 50행)이 그랬다 — 선수마다 m 이 0.86·6.6·9.45 로 달랐고 cs÷m 은 판마다
    같은 값(26.67 …)이 진짜 게임 시간이다. 분당 CS 는 12.4 를 넘을 수 없으니(정상 행 14,947개 중 최대) **값으로** 가린다: cs÷m > 14 면 m = cs÷m
    (되돌린 값이 8~90분이 아니면 m=0 으로 버린다). 서식(vs 없음 등)으로 고르면 안 된다 — 9/8 에 그렇게 골라 멀쩡한 140행을 망가뜨렸다.
    웹 index.html parseMetrics 와 같은 규칙 — 한쪽만 고치지 말 것. o: {키: float} — 제자리에서 고쳐 같은 dict 를 돌려준다."""
    try:
        cs, m = o.get("cs"), o.get("m")
        if cs and m and cs > 0 and m > 0 and cs / m > 14:
            fx = cs / m
            o["m"] = fx if 8 <= fx <= 90 else 0.0
    except Exception:
        pass
    return o


def update_hof_stats(force=False):
    global gui_data, global_spreadsheet
    if not global_spreadsheet: return
    try:
        all_ws = global_spreadsheet.worksheets()
        # 🚀 [v83.86] 협곡(2.7만행)·칼바람 두 탭을 **병렬**로 프리로드 — 전에는 루프에서 한 탭씩 gviz 직렬 다운로드라
        #    걸린 시간이 '합'이었다. gviz 읽기는 할당량 0이라 동시에 일어도 무해하고, 아래 루프의
        #    get_sheet_data_cached 는 방금 받은 캐시(240s) 히트로 즉시 지나간다(이중 다운로드 없음).
        _prefetched = {}
        try:
            _hots = [w for w in all_ws if getattr(w, "title", "") in ("CLASSIC_NORMAL", "KIWI_KIWI")]
            if len(_hots) > 1:
                _t0 = time.time()
                _ths = [threading.Thread(target=get_sheet_data_cached, args=(w,), kwargs={"force": force}, daemon=True)
                        for w in _hots]
                for _t in _ths: _t.start()
                _dl = time.time() + 90
                for _t in _ths: _t.join(max(0.5, _dl - time.time()))
                # 실제로 새로 받았을 때만 '프리로드됨'으로 친다 — 실패해서 옛 캐시인 탭은 루프에서 force 로 다시 당긴다.
                for _w in _hots:
                    if global_cache_time.get(_w.title, 0) >= _t0: _prefetched[_w.title] = True
        except Exception: pass
        c_g_data, a_g_data = {"전체 (ALL)": {}}, {"전체 (ALL)": {}}
        def _hof_parse_met(s):
            """📊 '지표' 팩("g8566|cs26|m25.9|kp82|...") → {키: float}. 실패 시 {}."""
            out = {}
            try:
                for tok in str(s or "").split("|"):
                    m2 = re.match(r"([a-z]+)(-?[\d.]+)$", tok.strip())
                    if m2: out[m2.group(1)] = float(m2.group(2))
            except Exception: return {}
            return _fix_pack_minutes(out)   # 🩹 m 이 분당 CS 로 들어간 행 되돌림(2026-10-10)
        c_rec, a_rec = {}, {}   # 🏅 [v82.22] 기록실 — p_key별 킬/데스/어시/딜량/AI점수 기록(단일게임 최고 + 누적)
        c_patches, a_patches = set(), set()
        c_aliases, a_aliases = {}, {}   # p_key(PUUID) -> {그 사람의 모든 닉} : 닉변 시 티어 복원용
        
        for ws in all_ws:
            title = ws.title
            if title not in ["CLASSIC_NORMAL", "KIWI_KIWI"]: continue
            is_classic = (title == "CLASSIC_NORMAL")
            
            rows = get_sheet_data_cached(ws, force=(force and title not in _prefetched))
            if len(rows) <= 1: continue
            
            headers = rows[0]
            col_gid = headers.index("게임ID") if "게임ID" in headers else -1
            col_name = headers.index("소환사명") if "소환사명" in headers else -1
            col_puuid = headers.index("PUUID") if "PUUID" in headers else -1
            col_pos = headers.index("포지션") if "포지션" in headers else -1
            col_res = headers.index("결과") if "결과" in headers else -1
            col_eval = headers.index("매치평가") if "매치평가" in headers else -1
            col_patch = headers.index("패치버전") if "패치버전" in headers else -1
            col_score = headers.index("점수") if "점수" in headers else -1   # AI 종합점수(티어평가 신뢰도용)
            col_kda = headers.index("KDA") if "KDA" in headers else -1        # [v82.22] 기록실용
            col_dmg = headers.index("딜량") if "딜량" in headers else -1
            col_date = headers.index("날짜") if "날짜" in headers else -1
            col_champ = headers.index("챔피언") if "챔피언" in headers else -1
            col_met = headers.index("지표") if "지표" in headers else -1   # 📊 [v82.41] 기록실 상세지표(웹 동일)
            target_rec = c_rec if is_classic else a_rec
            
            if col_res == -1: continue
            
            eval_gids = set()
            if col_eval != -1 and col_gid != -1:
                for r in rows[1:]:
                    if len(r) > col_eval and r[col_eval] in ["MVP", "역적", "ACE"]:
                        g_id = r[col_gid] if col_gid != -1 and col_gid < len(r) else ""
                        if g_id: eval_gids.add(g_id)
            
            target_data = c_g_data if is_classic else a_g_data
            target_patches = c_patches if is_classic else a_patches
            target_aliases = c_aliases if is_classic else a_aliases
            processed_records = set()
            
            puuid_to_latest_name = {}
            name_to_puuid_fallback = {}
            for r in rows[1:]:
                puuid = str(r[col_puuid]).strip().lower() if col_puuid != -1 and col_puuid < len(r) else ""
                name = r[col_name].strip() if col_name != -1 and col_name < len(r) else ""
                main_name = get_main_name(name)
                if puuid and main_name:
                    puuid_to_latest_name[puuid] = name 
                    name_to_puuid_fallback[main_name] = puuid
            
            # 🔗 [2026-09-10 사장님 지시] 집계 엔티티를 LINK_ACCOUNT 로 정규화 — 본계·부계·닉변 뒤 새 PUUID 를 한 사람으로.
            #    (웹 canonOfRow/resolveAlt · 툴링 build_identity 와 같은 규칙.) 전엔 raw PUUID 로만 묶어 귤갓입니다(7판)가
            #    카무사리와 별개로 남았고, 그 7판 차이로 십이귀월 순위가 웹과 어긋났다. 대표 PUUID = 그룹에서 가장 최근 판의 PUUID.
            _pu_date, _pu_key, _grp_best = {}, {}, {}
            for r in rows[1:]:
                _pu9 = str(r[col_puuid]).strip().lower() if col_puuid != -1 and col_puuid < len(r) else ""
                if not _pu9: continue
                _d9 = str(r[col_date])[:16] if 0 <= col_date < len(r) else ""
                if _d9 >= _pu_date.get(_pu9, ""): _pu_date[_pu9] = _d9
            for _pu9, _nm9 in puuid_to_latest_name.items():
                _k9 = tnorm(get_main_name(_nm9))
                if not _k9: continue
                _pu_key[_pu9] = _k9
                if _k9 not in _grp_best or _pu_date.get(_pu9, "") >= _pu_date.get(_grp_best[_k9], ""): _grp_best[_k9] = _pu9
            puuid_canon = {_pu9: _grp_best[_k9] for _pu9, _k9 in _pu_key.items()}
            for _mn9, _pu9 in list(name_to_puuid_fallback.items()): name_to_puuid_fallback[_mn9] = puuid_canon.get(_pu9, _pu9)

            for r in rows[1:]:
                g_id = r[col_gid] if col_gid != -1 and col_gid < len(r) else ""
                raw_name = r[col_name].strip() if col_name != -1 and col_name < len(r) else ""
                main_name = get_main_name(raw_name)
                
                raw_puuid = str(r[col_puuid]).strip().lower() if col_puuid != -1 and col_puuid < len(r) else ""
                p_key = puuid_canon.get(raw_puuid, raw_puuid) if raw_puuid else name_to_puuid_fallback.get(main_name, main_name)
                if p_key and main_name:
                    target_aliases.setdefault(p_key, set()).add(main_name)
                    if "#" in raw_name: target_aliases[p_key].add(raw_name)   # 원문 닉도(태그 있는 진짜 롤닉만 — 익명화 백필 행의 챔피언명은 제외) — 웹·툴링 별칭 집합과 맞춤

                res = r[col_res] if col_res != -1 and col_res < len(r) else ""
                
                raw_pos_kor = r[col_pos] if col_pos != -1 and col_pos < len(r) else "선택안함"
                pos_eng = "NONE"
                for k, v in POSITION_TRANSLATE_KOR.items():
                    if v == raw_pos_kor: pos_eng = k
                
                evl = r[col_eval] if col_eval != -1 and col_eval < len(r) else ""
                patch_ver = r[col_patch].strip() if col_patch != -1 and col_patch < len(r) and r[col_patch].strip() else "과거버전"
                patch_ver = patch_ver.replace("'", "") 
                
                if not p_key or res not in ["승리", "패배"]: continue
                
                record_key = f"{g_id}_{p_key}"
                if record_key in processed_records: continue
                processed_records.add(record_key)
                
                target_patches.add(patch_ver)

                display_name = puuid_to_latest_name.get(p_key, main_name) if raw_puuid else main_name

                # 🏅 [v82.22] 기록실 집계 — 게임당 1레코드(위 dedup 통과분), 패치 무관 전체 누적
                try:
                    _rc = target_rec.setdefault(p_key, {"name": display_name, "g": 0, "tk": 0, "td": 0, "ta": 0,
                                                        "dmg_sum": 0, "dmg_n": 0, "mx_k": (-1, "", ""), "mx_d": (-1, "", ""),
                                                        "mx_a": (-1, "", ""), "mx_dmg": (-1, "", ""), "mx_sc": (-1.0, "", "")})
                    _rc["name"] = display_name; _rc["g"] += 1
                    _rch = r[col_champ] if 0 <= col_champ < len(r) else ""
                    _rdt = str(r[col_date])[5:10] if 0 <= col_date < len(r) else ""   # 'MM-DD'
                    _rkda = str(r[col_kda]).strip() if 0 <= col_kda < len(r) else ""
                    _rm = re.fullmatch(r"(\d+)/(\d+)/(\d+)", _rkda)
                    if _rm:
                        _k, _d, _a = int(_rm.group(1)), int(_rm.group(2)), int(_rm.group(3))
                        _rc["tk"] += _k; _rc["td"] += _d; _rc["ta"] += _a
                        if _k > _rc["mx_k"][0]: _rc["mx_k"] = (_k, _rch, _rdt)
                        if _d > _rc["mx_d"][0]: _rc["mx_d"] = (_d, _rch, _rdt)
                        if _a > _rc["mx_a"][0]: _rc["mx_a"] = (_a, _rch, _rdt)
                    _rdv = str(r[col_dmg]).replace(",", "").strip() if 0 <= col_dmg < len(r) else ""
                    if _rdv.isdigit():
                        _rdi = int(_rdv)
                        _rc["dmg_sum"] += _rdi; _rc["dmg_n"] += 1
                        if _rdi > _rc["mx_dmg"][0]: _rc["mx_dmg"] = (_rdi, _rch, _rdt)
                    _rsv2 = None
                    if 0 <= col_score < len(r):
                        try:
                            _rsv2 = float(str(r[col_score]).strip())
                            if _rsv2 > _rc["mx_sc"][0]: _rc["mx_sc"] = (_rsv2, _rch, _rdt)
                        except Exception: _rsv2 = None
                    # 📊 [v82.41] 웹 기록실 확장 지표 미러 — 평균 AI점수·무데스/두자릿킬·상세지표 팩·포지션별 버킷
                    if _rm:
                        _rc["kda_n"] = _rc.get("kda_n", 0) + 1
                        if _d == 0: _rc["nd_n"] = _rc.get("nd_n", 0) + 1
                        if _k >= 10: _rc["dk_n"] = _rc.get("dk_n", 0) + 1
                    if _rsv2 is not None:
                        _rc["sc_sum"] = _rc.get("sc_sum", 0.0) + _rsv2; _rc["sc_n"] = _rc.get("sc_n", 0) + 1
                    _pp = None
                    if pos_eng in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"):
                        _pp = _rc.setdefault("pp", {}).setdefault(pos_eng,
                              {"met_n": 0, "dpm": 0.0, "gpm": 0.0, "cspm": 0.0, "dmg_sum": 0, "dmg_n": 0, "sc_sum": 0.0, "sc_n": 0})
                        if _rdv.isdigit(): _pp["dmg_sum"] += int(_rdv); _pp["dmg_n"] += 1
                        if _rsv2 is not None: _pp["sc_sum"] += _rsv2; _pp["sc_n"] += 1
                    _mt = _hof_parse_met(r[col_met] if 0 <= col_met < len(r) else "")
                    _mmin = _mt.get("m", 0)
                    if _mmin >= 1:
                        _rc["met_n"] = _rc.get("met_n", 0) + 1
                        _dpm1 = (int(_rdv) if _rdv.isdigit() else 0) / _mmin
                        _rc["dpm_sum"] = _rc.get("dpm_sum", 0.0) + _dpm1
                        if "g" in _mt: _rc["gpm_sum"] = _rc.get("gpm_sum", 0.0) + _mt["g"] / _mmin
                        if "cs" in _mt: _rc["cspm_sum"] = _rc.get("cspm_sum", 0.0) + _mt["cs"] / _mmin
                        if "kp" in _mt: _rc["kp_sum"] = _rc.get("kp_sum", 0.0) + _mt["kp"]
                        if "vs" in _mt: _rc["vs_sum"] = _rc.get("vs_sum", 0.0) + _mt["vs"]
                        if "cw" in _mt: _rc["cw_sum"] = _rc.get("cw_sum", 0) + int(_mt["cw"])
                        if "wp" in _mt: _rc["wp_sum"] = _rc.get("wp_sum", 0) + int(_mt["wp"])
                        if "wk" in _mt: _rc["wk_sum"] = _rc.get("wk_sum", 0) + int(_mt["wk"])
                        if "sk" in _mt: _rc["sk_sum"] = _rc.get("sk_sum", 0) + int(_mt["sk"])
                        if "hs" in _mt: _rc["hs_sum"] = _rc.get("hs_sum", 0) + int(_mt["hs"])
                        if "dr" in _mt: _rc["dr_sum"] = _rc.get("dr_sum", 0) + int(_mt["dr"])
                        if "br" in _mt: _rc["br_sum"] = _rc.get("br_sum", 0) + int(_mt["br"])
                        if "tk" in _mt: _rc["tur_sum"] = _rc.get("tur_sum", 0) + int(_mt["tk"])
                        if "dt" in _mt:
                            _rc["dtpm_sum"] = _rc.get("dtpm_sum", 0.0) + _mt["dt"] / _mmin
                            if _mt["dt"] > _rc.get("mx_dt", (-1, "", ""))[0]: _rc["mx_dt"] = (int(_mt["dt"]), _rch, _rdt)
                        if _pp is not None:
                            _pp["met_n"] += 1; _pp["dpm"] += _dpm1
                            if "g" in _mt: _pp["gpm"] += _mt["g"] / _mmin
                            if "cs" in _mt: _pp["cspm"] += _mt["cs"] / _mmin
                except Exception: pass

                for p_ver in ["전체 (ALL)", patch_ver]:
                    if p_ver not in target_data: target_data[p_ver] = {}
                    if p_key not in target_data[p_ver]:
                        target_data[p_ver][p_key] = {
                            "name": display_name,
                            "main_pos": {},
                            "ALL": {"total": 0, "wins": 0, "mvp": 0, "ace": 0, "troll": 0, "eval_total": 0, "ai_sum": 0.0, "ai_n": 0, "recent30": 0},
                            "TOP": {"total": 0, "wins": 0, "mvp": 0, "ace": 0, "troll": 0, "eval_total": 0},
                            "JUNGLE": {"total": 0, "wins": 0, "mvp": 0, "ace": 0, "troll": 0, "eval_total": 0},
                            "MIDDLE": {"total": 0, "wins": 0, "mvp": 0, "ace": 0, "troll": 0, "eval_total": 0},
                            "BOTTOM": {"total": 0, "wins": 0, "mvp": 0, "ace": 0, "troll": 0, "eval_total": 0},
                            "UTILITY": {"total": 0, "wins": 0, "mvp": 0, "ace": 0, "troll": 0, "eval_total": 0}
                        }
                    else:
                        target_data[p_ver][p_key]["name"] = display_name
                    
                    target_data[p_ver][p_key]["ALL"]["total"] += 1
                    if pos_eng != "NONE": target_data[p_ver][p_key]["main_pos"][pos_eng] = target_data[p_ver][p_key]["main_pos"].get(pos_eng, 0) + 1
                    if res == "승리": target_data[p_ver][p_key]["ALL"]["wins"] += 1
                    # [v82.27 사장님 지시] 십이귀월 활동 조건용 — 최근 30일 내 판수
                    try:
                        _dm = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", str(r[col_date]) if 0 <= col_date < len(r) else "")
                        if _dm and time.mktime((int(_dm.group(1)), int(_dm.group(2)), int(_dm.group(3)), 0, 0, 0, 0, 0, -1)) >= time.time() - 30 * 86400:
                            target_data[p_ver][p_key]["ALL"]["recent30"] = target_data[p_ver][p_key]["ALL"].get("recent30", 0) + 1
                        if _dm:   # 👻 마지막 기록일 — 십이귀월 유령(90일 무기록) 판정용(웹 computeAssessments 의 _lastOf 와 동일)
                            _ds = "%04d-%02d-%02d" % (int(_dm.group(1)), int(_dm.group(2)), int(_dm.group(3)))
                            if _ds > target_data[p_ver][p_key]["ALL"].get("last", ""): target_data[p_ver][p_key]["ALL"]["last"] = _ds
                    except Exception: pass
                    
                    if g_id in eval_gids:
                        target_data[p_ver][p_key]["ALL"]["eval_total"] += 1
                        if evl == "MVP": target_data[p_ver][p_key]["ALL"]["mvp"] += 1
                        if evl == "ACE": target_data[p_ver][p_key]["ALL"]["ace"] += 1
                        if evl == "역적": target_data[p_ver][p_key]["ALL"]["troll"] += 1
                        # AI 종합점수 평균용 누적 (점수 컬럼이 숫자일 때만)
                        if col_score != -1 and col_score < len(r):
                            try:
                                _sv = float(str(r[col_score]).strip())
                                target_data[p_ver][p_key]["ALL"]["ai_sum"] += _sv
                                target_data[p_ver][p_key]["ALL"]["ai_n"] += 1
                            except Exception: pass
                    
                    if pos_eng in target_data[p_ver][p_key] and pos_eng != "NONE":
                        target_data[p_ver][p_key][pos_eng]["total"] += 1
                        if res == "승리": target_data[p_ver][p_key][pos_eng]["wins"] += 1
                        if g_id in eval_gids:
                            target_data[p_ver][p_key][pos_eng]["eval_total"] += 1
                            if evl == "MVP": target_data[p_ver][p_key][pos_eng]["mvp"] += 1
                            if evl == "ACE": target_data[p_ver][p_key][pos_eng]["ace"] += 1
                            if evl == "역적": target_data[p_ver][p_key][pos_eng]["troll"] += 1
                            
        with gui_lock:
            gui_data["hof_classic"] = {"global_stats": c_g_data, "patches": ["전체 (ALL)"] + sorted(list(c_patches), reverse=True), "aliases": {k: list(v) for k, v in c_aliases.items()}}
            gui_data["hof_aram"] = {"global_stats": a_g_data, "patches": ["전체 (ALL)"] + sorted(list(a_patches), reverse=True), "aliases": {k: list(v) for k, v in a_aliases.items()}}
            gui_data["hof_records"] = {"classic": c_rec, "aram": a_rec}   # 🏅 [v82.22] 기록실
    except Exception: pass
    try:
        if load_bot_token(): sync_master_tier_chart()   # 🎖 마스터 티어표→CLAN_TIERS 자동 동기화(호스트만, 15분 주기)
    except Exception: pass

def get_champ_eng_name(kor_name):
    if not kor_name: return None
    clean_name = kor_name.strip()
    if clean_name in CHAMP_KOR_TO_ENG: return CHAMP_KOR_TO_ENG[clean_name]
    # ⚡ [v83.96] 결과 메모 — 전역 맵을 매번 선형 탐색하던 것을 1회로(1초 틱에서 최대 100회 불린다).
    #    성공값만 저장한다(맵이 나중에 차는 경우 실패를 캐시하면 영영 못 찾는다).
    hit = _CHAMP_ENG_MEMO.get(clean_name)
    if hit: return hit
    for champ_id, data in global_champ_map.items():
        if data.get('kor') == clean_name:
            _eng = data.get('eng')
            if _eng: _CHAMP_ENG_MEMO[clean_name] = _eng
            return _eng
    return None

def _dedupe_champ_entries(entries):
    """[2026-07-29 사장님 제보] 같은 챔피언 초상화가 두 번 나오던 문제.
       시트에 한글명 표기가 갈린 기록(리메이크·표기 변경 등)이 서로 다른 키로 집계돼
       모스트/고승률픽에 같은 챔프가 중복으로 실렸다. 영문 키로 합쳐서 하나로 만든다."""
    out, seen = [], {}
    for e in entries or []:
        k = get_champ_eng_name(e.get("name")) or str(e.get("name") or "")
        if not k: continue
        if k in seen:
            seen[k]["count"] = int(seen[k].get("count", 0)) + int(e.get("count", 0))
            continue
        seen[k] = dict(e); out.append(seen[k])
    return out


def _champ_id_of(kor_name):
    """한글 챔피언명 → 숫자 ID(초상화 주소용). 공백 유무 차이는 무시."""
    _k = str(kor_name or "").replace(" ", "")
    for _cid, _d in global_champ_map.items():
        if str(_d.get("kor") or "").replace(" ", "") == _k: return _cid
    return 0


def _icon_disk_fetch(kor_name, downloader, eng_name=None):
    """🖼 [2026-12-07] 초상화 세 경로(밴픽 카드·스펠 타이머·일반 초상화)가 같이 쓰는 PC 저장본.
       디스크에 있으면 인터넷을 안 탄다 · 없으면 downloader() 로 받아 저장 · 받기 실패면 30일 지난 옛 파일이라도 쓴다."""
    _eng = eng_name or get_champ_eng_name(kor_name) or (str(_champ_id_of(kor_name) or "") and "id%s" % _champ_id_of(kor_name))
    if not (_ICON_DISK and _eng):
        try: return downloader()
        except Exception: return None
    return _ICON_DISK.fetch(_eng, downloader)


# ══════════════════════════════════════════════════════════════════════════
# 🖼 [v83.96 성능] 챔피언 초상화 — 다운로드는 백그라운드, PhotoImage 생성만 GUI 스레드
#   랙 제보("분석기 렉이 너무심해")의 직접 원인 ①: 예전 load_champion_image 는 **호출한 스레드에서**
#   requests.get(timeout=3) 을 돌렸다. 이 함수는 update_gui(1초 틱)에서 슬롯마다·밴 추천마다
#   최대 100번 불리므로, 로비에 새 챔피언이 뜨면 Tk 메인 스레드가 초상화 40~50장을 받는 동안
#   통째로 멈췄다(장당 0.2~3초, 실패하면 매 초 다시). 이제:
#     · 챔피언당 **1회**만(크기 무관) 백그라운드 1스레드가 PNG bytes 를 받아 캐시한다
#     · load_champion_image 는 캐시된 bytes 로 PhotoImage 를 만드는 일만 하고, 없으면 즉시 None
#     · 실패한 챔피언은 10분간 다시 두드리지 않는다(매 초 재시도로 렉이 되살아나던 것 차단)
_CHAMP_IMG_BYTES = {}        # 영문 챔프명 -> PNG bytes (크기 무관 1회 다운로드)
_CHAMP_IMG_PENDING = set()   # 지금 받는 중인 영문명
_CHAMP_IMG_FAIL = {}         # 영문명 -> 이 시각까지는 다시 시도하지 않는다
_CHAMP_IMG_RETRY_SEC = 600
_CHAMP_IMG_THREADS = []    # 백그라운드 받기 스레드(최대 3개) — 초상화 40장이 1초에 떠도 순차 대기하지 않게
_CHAMP_IMG_Q = queue.Queue()
_CHAMP_IMG_LOCK = threading.Lock()


def _champ_img_urls(kor_name, eng_name):
    """초상화 PNG 후보 주소 — Community Dragon(실제 클라 아트) 우선, 실패 시 Data Dragon."""
    urls = []
    _cid = _champ_id_of(kor_name)
    if _cid:
        urls.append("https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/"
                    f"default/v1/champion-icons/{_cid}.png")
    if eng_name:
        urls.append(f"https://ddragon.leagueoflegends.com/cdn/{DDRAGON_VERSION}/img/champion/{eng_name}.png")
    return urls


def _champ_img_worker():
    """백그라운드 스레드 — 요청 큐를 하나씩 처리(같은 챔피언을 두 번 받지 않는다)."""
    while True:
        try:
            kor_name, eng_name = _CHAMP_IMG_Q.get(timeout=5.0)
        except queue.Empty:
            return
        def _dl():
            for url in _champ_img_urls(kor_name, eng_name):
                try:
                    res = requests.get(url, timeout=6)
                    if getattr(res, "status_code", 0) == 200 and getattr(res, "content", b""):
                        return res.content
                except Exception:
                    pass
            return None
        try:
            raw = _icon_disk_fetch(kor_name, _dl, eng_name=eng_name)   # 🖼 PC 저장본 먼저
        except Exception:
            raw = None
        with _CHAMP_IMG_LOCK:
            _CHAMP_IMG_PENDING.discard(eng_name)
            if raw:
                _CHAMP_IMG_BYTES[eng_name] = raw
                _CHAMP_IMG_FAIL.pop(eng_name, None)
            else:
                _CHAMP_IMG_FAIL[eng_name] = time.time() + _CHAMP_IMG_RETRY_SEC


def _champ_img_ensure_workers(n=3):
    """받기 스레드를 n개까지 살려 둔다(네트워크 지연이 큰 초상화를 병렬로 — 메인 스레드는 안 기다린다)."""
    _CHAMP_IMG_THREADS[:] = [t for t in _CHAMP_IMG_THREADS if t.is_alive()]
    while len(_CHAMP_IMG_THREADS) < n:
        t = threading.Thread(target=_champ_img_worker, name="champ-icon", daemon=True)
        t.start()
        _CHAMP_IMG_THREADS.append(t)


def _champ_img_request(kor_name, eng_name):
    """캐시에 없으면 백그라운드로 한 번 요청(중복 요청·실패 폭주 방지). 절대 기다리지 않는다."""
    if not eng_name:
        return
    now = time.time()
    with _CHAMP_IMG_LOCK:
        if eng_name in _CHAMP_IMG_BYTES or eng_name in _CHAMP_IMG_PENDING:
            return
        fail_at = _CHAMP_IMG_FAIL.get(eng_name)
        if fail_at and now < fail_at:
            return
        _CHAMP_IMG_PENDING.add(eng_name)
        try:
            _CHAMP_IMG_Q.put_nowait((kor_name, eng_name))
        except Exception:
            _CHAMP_IMG_PENDING.discard(eng_name)
            return
    _champ_img_ensure_workers()


def load_champion_image(champ_kor_name, size=32):
    """[2026-07-29 사장님 제보] 초상화가 옛날 그림으로 바뀐 문제.
       Data Dragon 최신 버전이 구 아트를 주는 구간이 있어, 실제 클라이언트와 같은 아트를 쓰는
       Community Dragon(라이브 클라이언트 에셋 미러)을 먼저 받고, 실패할 때만 종전 경로로 떨어진다.

       ⚡ [v83.96] **절대 네트워크를 기다리지 않는다**(위 캐시 설명 참고). 아직 안 받았으면 None 을
       돌려주고 다음 틱(1초)에 다시 부르면 그때는 캐시에서 즉시 만들어진다 — UI 는 멈추지 않는다."""
    if not PILLOW_INSTALLED or not champ_kor_name: return None
    champ_eng_name = get_champ_eng_name(champ_kor_name)
    if not champ_eng_name: return None

    cache_key = f"{champ_eng_name}_{size}"
    photo_img = champion_image_cache.get(cache_key)
    if photo_img is not None: return photo_img

    with _CHAMP_IMG_LOCK:
        raw = _CHAMP_IMG_BYTES.get(champ_eng_name)
    if raw is None:
        _champ_img_request(champ_kor_name, champ_eng_name)   # 다음 틱에 도착
        return None
    try:
        img_data = Image.open(BytesIO(raw)).convert("RGBA")
        img_resized = img_data.resize((size, size), Image.Resampling.LANCZOS)
        photo_img = ImageTk.PhotoImage(img_resized)
    except Exception:
        return None
    if len(champion_image_cache) > 600:   # 크기(22·24·32…)×챔피언 — 상한을 두고 비우면 다시 만들 뿐 손해가 없다
        champion_image_cache.clear()
    champion_image_cache[cache_key] = photo_img
    return photo_img


def _champ_img_ready(champ_kor_name, size=32):
    """그 초상화가 **지금** 캐시에 있나(PhotoImage 또는 백그라운드 다운로드 완료 bytes) — 네트워크를 타지 않는다."""
    eng = get_champ_eng_name(champ_kor_name) if champ_kor_name else None
    if not eng: return False
    if f"{eng}_{size}" in champion_image_cache:
        return True
    with _CHAMP_IMG_LOCK:
        return eng in _CHAMP_IMG_BYTES

# 🎯 [v83.4 사장님 지시] "밴 당할 시 승률 N% 하락" 을 현재포지션 기준으로도 낸다.
#   기존 줄은 그 사람의 **전체 라인** 승률을 기준으로 계산한다 — 원딜만 하는 사람에겐 맞지만,
#   정글·서폿을 오가는 사람에겐 "그래서 지금 이 자리에서 얼마나 아픈가"를 못 알려준다.
#   문턱은 전체 기준과 **똑같이** 둔다(밴된 판 5판↑·하락 10%p↑). 포지션이라고 기준을 낮추면
#   표본 3판짜리 −40%p 같은 숫자가 튀어나와 경고가 싸구려가 된다.
#   다만 기준선(그 포지션 승률) 자체가 흔들리면 안 되므로, 그 포지션 10판 이상일 때만 계산한다.
#   실측(2026-08-13 CLASSIC_NORMAL): 채점 가능한 (사람,포지션) 222쌍 중 73쌍(33%)에 경고가 뜬다.
FB_MIN_BAN_GAMES = 5     # 그 챔프가 밴된 판이 이만큼은 돼야 비율을 말한다(전체 기준과 동일)
FB_MIN_DROP = 0.10       # 하락폭 문턱(전체 기준과 동일)
FB_POS_MIN_GAMES = 10    # 그 포지션 기준 승률이 흔들리지 않을 최소 표본
FB_POS_ROLES = ("탑", "정글", "미드", "원딜", "서폿")


def _ga(nm):
    """이름 뒤 주격 조사 — 받침 있으면 '이', 없으면 '가'. 한글이 아니면 '가'(wei ha가)."""
    c = str(nm or "").strip()[-1:] if str(nm or "").strip() else ""
    if "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28: return "이"
    return "가"


def _fatal_bans_pos_entry(pos_games, pos_wins, cand):
    """한 포지션의 약점 목록. cand = [(챔프, 밴판수, 밴판승), ...]. 없으면 []."""
    if pos_games < FB_POS_MIN_GAMES: return []
    pwr = pos_wins / pos_games
    out = []
    for c, bg_, bw_ in cand:
        if bg_ < FB_MIN_BAN_GAMES: continue
        b_wr = bw_ / bg_
        drop = pwr - b_wr
        if drop >= FB_MIN_DROP:
            out.append({"champ": c, "drop": int(drop * 100), "b_wr": int(b_wr * 100),
                        "b_games": bg_, "pos_games": pos_games})
    out.sort(key=lambda x: -x["drop"])
    return out


def _compute_pos_champ_lists(p_matches):
    """[2026-07-08] 포지션별(한글 탑/정글/미드/원딜/서폿) 모스트5 + 고승률픽 계산 → (most_by_pos, op_by_pos).
       [v82.36 사장님 지시] 고승률픽 기준을 **전체라인과 동일하게 통일**: 5판↑ + 승률 60%↑.
         (이전엔 3판↑·50%↑로 완화돼 있어, 같은 사람인데 전체라인 뷰와 포지션 뷰의 고승률픽이 달랐음.
          50%대 챔프가 '고승률픽'으로 뜨는 것도 이름과 안 맞았다.)
       ※ 후보 스캔은 상위 8개 유지 — 문턱은 같게 하되, 포지션 표본이 작아 6~8위에 걸린
         '5판 60%' 챔프까지 놓치지 않기 위함(스캔 범위는 표시 기준이 아니라 탐색 범위).
       m['pos']는 시트 '포지션' 컬럼값(한글)."""
    most_by_pos, op_by_pos = {}, {}
    for _pk in ("탑", "정글", "미드", "원딜", "서폿"):
        _pm = [m for m in p_matches if m.get('pos') == _pk]
        if not _pm: continue
        _pc = {}
        for _m in _pm:
            _c = _m.get('champ')
            if _c: _pc[_c] = _pc.get(_c, 0) + 1
        if not _pc: continue
        _sc = sorted(_pc.items(), key=lambda x: (-x[1], x[0]))   # [v82.5] 동률은 이름순(결정적) — 집계 경로와 동일 규칙
        most_by_pos[_pk] = _dedupe_champ_entries([{"name": c, "count": v} for c, v in _sc[:8]])[:5]
        _ops = []
        for c, v in _sc[:8]:
            _cw = sum(1 for _m in _pm if _m.get('champ') == c and _m.get('result') == '승리')
            _wr = (_cw / v) * 100
            if v >= 5 and _wr >= 60.0:   # [v82.36] 전체라인과 동일 기준
                _ops.append({"name": c, "wr": _wr, "count": v})
        _ops.sort(key=lambda x: (-x["wr"], -x["count"]))
        op_by_pos[_pk] = _dedupe_champ_entries(_ops)
    return most_by_pos, op_by_pos

# 🎯 [v82.37] 대기실 모스트 표시 기본값 — 설정(config.json `pos_view_default`)에서 사용자가 지정.
#   세션 중 버튼으로 바꾼 값(gui_data["pos_view_mode"])이 있으면 그게 우선, 없으면 이 기본값을 쓴다.
# 🔠 [2026-08-13 사장님 제보 '창을 줄이면 글자가 그대로라 못 읽겠다'] 창 크기에 따라 같이 변하는 폰트.
#   튜플 폰트(UF(11))는 위젯에 박히는 순간 크기가 굳는다 — 창을 줄여도 글자는 그대로라
#   좁은 화면에서 글자끼리 겹치고 잘린다. Tk 는 '이름 있는 폰트'를 쓰면 그 폰트의 size 만 바꿔도
#   그 폰트를 쓰는 모든 위젯이 한 번에 다시 그려진다 → 앱 전체 글자를 한 줄로 확대·축소할 수 있다.
_UI_FONTS = {}          # (family, 기준크기, weight) -> tkfont.Font
_UI_SCALE = [1.0]
UI_BASE_W, UI_BASE_H = 1560, 1045    # 이 크기일 때 배율 1.0 ('표준' 프리셋 기준)
UI_SCALE_STEP = 0.05                 # 글자 배율 단위(이보다 작은 변화는 무시)
# 📐 [2026-12-05] 마지막으로 창 크기가 바뀐 시각 — 드래그 중엔 카드 그림·글자 배율 같은 무거운 일을 미룬다.
_RESIZE_AT = [0.0]
UI_RESIZE_SETTLE = 0.25              # 크기 변화가 이만큼(초) 멈춰야 '드래그 끝'으로 본다

# 🖱 [2026-12-05 v84.12] 창 끝을 잡고 끄는 중인가 — 사장님 PC 실측: Windows 는 위젯 1개 재배치에 약 1ms 라
#    크기가 8px 바뀔 때마다 274개 전부 다시 배치하느라 한 걸음 200~300ms 가 걸렸다. 그래서 마우스를 누르고 있는
#    동안엔 본문(팀 칸)을 그 크기로 고정해 두고, 놓을 때 한 번만 맞춘다. 시간으로 '드래그 끝'을 짐작하던 방식은
#    한 걸음이 0.25초를 넘는 PC 에서 드래그 중에도 끝났다고 잘못 판단했다(드래그 한 번에 글자 배율 12~13번 변경).
_DRAG_HOLD = [False]

def _mouse_down():
    """마우스 주 버튼이 눌려 있나(Windows). 왼손잡이 설정(버튼 바꿈)이면 오른쪽 버튼이 주 버튼이다. 그 밖의 OS 는 False."""
    try:
        u32 = ctypes.windll.user32
        vk = 0x02 if u32.GetSystemMetrics(23) else 0x01      # SM_SWAPBUTTON → VK_RBUTTON / VK_LBUTTON
        return bool(u32.GetAsyncKeyState(vk) & 0x8000)
    except Exception:
        return False

def _resize_busy():
    """창 크기를 바꾸는 중인가 — 마우스로 끄는 중이거나, 마지막 크기 변화 후 UI_RESIZE_SETTLE 초가 안 지났거나."""
    return _DRAG_HOLD[0] or (time.time() - _RESIZE_AT[0]) < UI_RESIZE_SETTLE

def _resize_wait_ms(base_ms):
    """무거운 다시 그리기를 미룰 시간(ms) — 드래그 중이면 끝날 때까지, 아니면 base_ms."""
    left = UI_RESIZE_SETTLE - (time.time() - _RESIZE_AT[0])
    return max(int(base_ms), int(left * 1000) + 20) if left > 0 else int(base_ms)

def UF(size, weight="normal", family="Malgun Gothic"):
    """이름 있는 폰트를 돌려준다(같은 조합은 재사용). 배율이 바뀌면 여기 등록된 폰트가 전부 따라간다."""
    key = (family, int(size), weight)
    f = _UI_FONTS.get(key)
    if f is None:
        try:
            f = tkfont.Font(family=family, size=max(6, int(round(size * _UI_SCALE[0]))), weight=weight)
        except Exception:
            return (family, int(size), weight)      # 루트가 아직 없으면 옛 방식으로 폴백
        _UI_FONTS[key] = f
    return f

def ui_scale_apply(scale):
    """앱 전체 글자 배율 변경. 너무 잦은 재계산을 막으려 2% 미만 변화는 무시한다."""
    #  아래로 0.55 까지 열어 둔다 — 사장님이 창을 아주 작게 쓰실 때 글자가 안 줄면 서로 겹친다.
    #  위로는 1.30 까지만 — 큰 화면에서 무한정 커지면 정작 정보가 덜 들어간다.
    scale = max(0.55, min(1.30, float(scale)))
    # 📐 [2026-12-05 '창을 키웠다 줄였다 하면 렉'] 배율을 0.05 단위로 끊는다 — 예전엔 2%만 달라도 앱 전체 폰트를
    #    다시 잡아(= 창 전체 재배치 + 카드 그림 재생성) 드래그 한 번에 수십 번 무거운 작업이 돌았다.
    scale = round(round(scale / UI_SCALE_STEP) * UI_SCALE_STEP, 2)
    if abs(scale - _UI_SCALE[0]) < 0.005: return
    _UI_SCALE[0] = scale
    for (fam, base, wt), f in list(_UI_FONTS.items()):
        # ⚡ [2026-12-05 v84.11] 크기가 그대로인 폰트는 건드리지 않는다 — configure 만 해도 그 폰트를 쓰는
        #    위젯이 전부 다시 재고 배치돼 끝 멈춤이 길어진다.
        _sz = max(6, int(round(base * scale)))
        try:
            if int(f.cget("size")) == _sz: continue
            f.configure(size=_sz)
        except Exception: pass

_POSVIEW_BTN = [None]   # 설정 저장 시 버튼 문구·색을 즉시 맞추기 위한 참조
_SYNERGY_SYNC = [None]  # 🧩 우측 시너지 3칸 표시/숨김을 설정 창에서 즉시 적용하기 위한 콜백
# 🕹 [v83.71] 포지션별 ↔ 전체라인 토글 앞머리 글리프 — 두 모드를 오간다는 걸 글자만으로도 알린다.
TOGGLE_GLYPH = "⇄"

def _posview_default():
    try: return bool(APP_CONFIG.get("pos_view_default", True))
    except Exception: return True

def _posview_btn_sync(on):
    """토글 버튼 문구·색을 상태에 맞춤(설정 변경·토글 양쪽에서 호출)."""
    try:
        b = _POSVIEW_BTN[0]
        if b is not None:
            b.config(text=("모스트: 현재포지션" if on else "모스트: 전체라인"),
                     bg=(theme.SUCCESS if on else theme.BG_RAISED))
    except Exception: pass

def _fatal_ban_text(p, s, pos_view):
    """대기실 약점 한 줄. 현재포지션 뷰면 그 포지션 기준, 없으면 전체 기준으로 폴백.
       [v83.4 사장님 지시] 전체 기준만 보여주면 정글·서폿을 오가는 사람에게
       '지금 이 자리에서 얼마나 아픈가'를 못 알려준다. 모스트/고승률픽이 이미 포지션을 따라가므로
       같은 줄에서 약점만 전체 기준으로 남아 있으면 오히려 어긋나 보인다.
       그 포지션 표본이 얇으면(FB_POS_MIN_GAMES 미만) 억지로 만들지 않고 전체 기준으로 돌아간다.
       ⏸ [v83.71] 사장님 지시로 대기실 슬롯에서는 이 줄을 당분간 내렸다(4줄 레이아웃 정리).
          계산·데이터(fatal_bans)는 그대로 두었고, 다시 붙일 때 이 함수만 호출하면 된다."""
    if pos_view:
        pkor = POSITION_TRANSLATE_KOR.get(str(p.get("chosen_pos_icon", "NONE")), "선택안함")
        fbp = (s.get("fatal_bans_by_pos") or {}).get(pkor) or []
        if fbp:
            fb = fbp[0]
            return f"[{pkor}] {fb['champ']} 밴 당할 시 승률 {fb['drop']}% 하락"
    fbs = s.get("fatal_bans") or []
    if not fbs: return ""
    fb = fbs[0]
    # 포지션 뷰인데 그 자리 표본이 모자라 전체로 돌아왔다면, 무엇 기준인지 밝힌다.
    return (("[전체] " if pos_view else "") + f"{fb['champ']} 밴 당할 시 승률 {fb['drop']}% 하락")


def _render_ban_advice(frame, champs, bg, fg, size=24):
    """밴 추천 초상화(5개씩 2줄) — 추천 목록이 그대로면 위젯을 다시 만들지 않는다.
       예전엔 1초 틱마다 프레임 자식을 전부 destroy 하고 아이콘 10개를 다시 grid 했다(v83.96 렉 수정)."""
    names = [str(c) for c in (champs or []) if str(c)]
    avail = tuple(_champ_img_ready(nm, size) for nm in names)
    sig = (tuple(names), avail, str(bg))
    if getattr(frame, "_adv_sig", None) == sig:
        return False
    frame._adv_sig = sig
    for widget in frame.winfo_children(): widget.destroy()
    if not names:
        tk.Label(frame, text="자유 밴", bg=bg, fg=fg, font=UF(11, "bold")).grid(row=0, column=0, sticky="w")
        return True
    for _i, champ_name in enumerate(names):
        _r, _c = divmod(_i, 5)      # [v81.76] 5개씩 2줄
        img = load_champion_image(champ_name, size=size)
        if img:
            lbl = tk.Label(frame, image=img, bg=bg)
            lbl.image = img
            lbl.grid(row=_r, column=_c, padx=2, pady=1)
        else:
            tk.Label(frame, text=champ_name, bg=bg, fg=fg, font=UF(10, "bold")).grid(row=_r, column=_c, padx=2, pady=1)
    return True


def _set_ro_text(box, text):
    """읽기전용 Text(시너지 3칸) 내용 교체 — **같은 글자면 아무 일도 안 한다**.
       예전 코드는 1초마다 state=normal → delete → insert → disabled 를 해서, 바뀐 게 없어도
       Text 위젯을 통째로 다시 그렸다(v83.96 렉 수정)."""
    text = "" if text is None else str(text)
    if getattr(box, "_ro_text", None) == text:
        return False
    try:
        box._ro_text = text
        box.configure(state="normal"); box.delete("1.0", tk.END); box.insert(tk.END, text)
        box.configure(state="disabled")
    except Exception:
        pass
    return True


def _render_champ_row(parent, head_lbl, champs, bg, size=32, limit=5, empty=""):
    """모스트·고승률픽 초상화 줄 — **내용이 그대로면 위젯을 건드리지 않는다**.

       렉 제보의 직접 원인 ②: 예전 update_gui 는 1초마다 슬롯마다 이 줄의 자식 라벨을 전부
       destroy() 하고 새 Label 을 5개씩 다시 만들어 pack 했다. 10칸 × 2줄 × 5장 = 매 초 100개
       위젯 생성/파괴 → Tk 가 매 초 전체 레이아웃을 다시 계산하며 게임 중 입력이 끊겼다.
       지금은 (초상화 이름들 + 그 초상화가 캐시에 있는지) 를 서명으로 비교해, 바뀔 때만 다시 그린다.
       이미지가 아직 안 받아졌으면 글자로 그리고, 받아지면(서명이 바뀌므로) 다음 틱에 초상화로 바뀐다."""
    names = []
    for c in list(champs or [])[:limit]:
        try:
            nm = str((c or {}).get("name") or "")
        except Exception:
            nm = str(c or "")
        if nm:
            names.append(nm)
    avail = tuple(_champ_img_ready(nm, size) for nm in names)
    sig = (tuple(names), avail, str(bg), str(empty))
    if getattr(parent, "_row_sig", None) == sig:
        return False
    parent._row_sig = sig
    for w in parent.winfo_children():
        if w is not head_lbl:
            try: w.destroy()
            except Exception: pass
    if not names:
        if empty:
            tk.Label(parent, text=empty, bg=bg, fg=theme.TEXT_SUB, font=UF(10)).pack(side="left", padx=2)
        return True
    for nm in names:
        img = load_champion_image(nm, size)
        if img:
            lbl = tk.Label(parent, image=img, bg=bg)
            lbl.image = img; lbl.pack(side="left", padx=2)
        else:
            tk.Label(parent, text=nm + " ", bg=bg, fg=theme.TEXT_SUB, font=UF(10)).pack(side="left", padx=2)
    return True


def _display_champ_lists(p, s, pos_view):
    """대기실 슬롯 표시용 (모스트, 고승률픽, 포지션태그) 선택.
       pos_view=False → 전체 라인 모스트/고승률픽(기존). True → 현재 선택 포지션의 모스트5+고승률픽(해당 포지션 기록 없거나 미선택이면 전체 폴백)."""
    if pos_view:
        cpi = str(p.get("chosen_pos_icon", "NONE"))
        pkor = POSITION_TRANSLATE_KOR.get(cpi, "선택안함")
        mbp = s.get("most_by_pos", {}) or {}
        obp = s.get("op_by_pos", {}) or {}
        if pkor in mbp:
            return mbp.get(pkor, []), obp.get(pkor, []), "[" + pkor + "]"
        return s.get("most_list", []), s.get("op_list", []), "[전체]"
    return s.get("most_list", []), s.get("op_list", []), ""

def _gviz_tab_csv(tab_name):
    """공개 gviz로 탭 전체를 CSV로 읽기(서비스계정 읽기 할당량 미사용 — 429 무관)."""
    import csv as _csv, io as _io, urllib.request as _u, urllib.parse as _up
    url = (f"https://docs.google.com/spreadsheets/d/{DOCUMENT_ID}/gviz/tq?tqx=out:csv"
           f"&sheet={_up.quote(tab_name)}&headers=1&cb={int(time.time())}")   # cb=캐시버스터(gviz 캐시가 스키마 변경 직후 구버전을 주는 것 방지)
    raw = _u.urlopen(_u.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf-8")
    return list(_csv.reader(_io.StringIO(raw)))

_QUIZ_PREF_CACHE = {"ts": 0.0, "map": {}}

def _quiz_pref_map():
    """🔨 [2026-08-07 사장님 지시] 밴픽 퀴즈의 '상대별 밴 표'(QUIZ_PREF 탭)를 밴 추천 근거로.
    {tnorm(상대): [(챔프, 표, 적중, 최근30일표, 이유), ...표순]} — 공개 gviz, 10분 캐시.
    [2026-09-08] 봇이 열을 늘렸다(최근30일·이유). 옛 4열 탭이어도 그대로 읽힌다(없는 열은 0·빈칸)."""
    now = time.time()
    if _QUIZ_PREF_CACHE["ts"] and now - _QUIZ_PREF_CACHE["ts"] < 600: return _QUIZ_PREF_CACHE["map"]
    _QUIZ_PREF_CACHE["ts"] = now
    try:
        rows = _gviz_tab_csv("QUIZ_PREF")
        h = {c: i for i, c in enumerate(rows[0])} if rows else {}
        ni, ci, vi, hi = h.get("상대"), h.get("챔피언"), h.get("표"), h.get("적중")
        ri, wi = h.get("최근30일"), h.get("이유")
        if None not in (ni, ci, vi, hi):
            mp = {}
            for r in rows[1:]:
                if len(r) <= max(ni, ci, vi, hi): continue
                k = tnorm(r[ni])
                if not k or not str(r[ci]).strip(): continue
                try: v, ht = int(float(r[vi] or 0)), int(float(r[hi] or 0))
                except Exception: v, ht = 0, 0
                try: rc = int(float(r[ri] or 0)) if ri is not None and ri < len(r) else 0
                except Exception: rc = 0
                why = str(r[wi]).strip()[:60] if wi is not None and wi < len(r) else ""
                mp.setdefault(k, []).append((str(r[ci]).strip(), v, ht, rc, why))
            for k in mp: mp[k].sort(key=lambda x: -x[1])
            _QUIZ_PREF_CACHE["map"] = mp
    except Exception as e:
        print(f"[quiz] QUIZ_PREF 로드 실패(무시): {e}", flush=True)
    return _QUIZ_PREF_CACHE["map"]

_QUIZ_AGG_CACHE = {"ts": 0.0, "champ": [], "pick": {}}

def _quiz_agg():
    """🗳️ [2026-09-08 사장님 지시 '쌓인 데이터 갱신'] 봇이 문제 로그 전체에서 집계한 두 탭 — 10분 캐시, 실패해도 빈 값(무해).
    QUIZ_CHAMP: 챔피언별 밴 표(상대 무관) → champ = [{c, v 표, hit 적중, on 출제, react 반응, v30 최근30일표}...] 표순
    QUIZ_PICK : 픽 문제의 포지션별 표      → pick  = {포지션: [(챔프, 표, 실제픽일치)...] 표순}"""
    now = time.time()
    if _QUIZ_AGG_CACHE["ts"] and now - _QUIZ_AGG_CACHE["ts"] < 600: return _QUIZ_AGG_CACHE
    _QUIZ_AGG_CACHE["ts"] = now
    def _i(x):
        try: return int(float(x or 0))
        except Exception: return 0
    try:
        rows = _gviz_tab_csv("QUIZ_CHAMP")
        h = {c: i for i, c in enumerate(rows[0])} if rows else {}
        if "챔피언" in h and "표" in h:
            g = lambda r, k: r[h[k]] if k in h and h[k] < len(r) else ""
            ch = [{"c": str(g(r, "챔피언")).strip(), "v": _i(g(r, "표")), "hit": _i(g(r, "적중")), "on": _i(g(r, "출제")),
                   "react": _i(g(r, "반응")), "v30": _i(g(r, "최근30일표"))} for r in rows[1:] if str(g(r, "챔피언")).strip()]
            ch.sort(key=lambda e: (-e["v"], -e["on"]))
            _QUIZ_AGG_CACHE["champ"] = ch
    except Exception as e:
        print(f"[quiz] QUIZ_CHAMP 로드 실패(무시): {e}", flush=True)
    try:
        rows = _gviz_tab_csv("QUIZ_PICK")
        h = {c: i for i, c in enumerate(rows[0])} if rows else {}
        if "포지션" in h and "챔피언" in h and "표" in h:
            mp = {}
            for r in rows[1:]:
                if len(r) <= max(h["포지션"], h["챔피언"], h["표"]): continue
                pos, c = str(r[h["포지션"]]).strip(), str(r[h["챔피언"]]).strip()
                if not pos or not c: continue
                mp.setdefault(pos, []).append((c, _i(r[h["표"]]), _i(r[h["실제픽일치"]]) if "실제픽일치" in h and h["실제픽일치"] < len(r) else 0))
            for k in mp: mp[k].sort(key=lambda x: -x[1])
            _QUIZ_AGG_CACHE["pick"] = mp
    except Exception as e:
        print(f"[quiz] QUIZ_PICK 로드 실패(무시): {e}", flush=True)
    return _QUIZ_AGG_CACHE

def _quiz_champ_lines(limit=14):
    """밴 모드 시스템 프롬프트용 — 표 2개 이상인 챔프 상위 + '출제 5회 이상인데 표 0'(클랜 무반응) 목록. 없으면 빈 문자열."""
    ch = _quiz_agg()["champ"]
    top = [e for e in ch if e["v"] >= 2][:limit]
    lines = [f"- {e['c']}: {e['v']}표(적중 {e['hit']}) · 출제 {e['on']}회" + (f" · 최근30일 {e['v30']}표" if e["v30"] else "")
             for e in top]
    cold = [f"{e['c']}({e['on']}회)" for e in ch if e["on"] >= 5 and e["v"] == 0][:8]
    if cold: lines.append("- 출제 5회 이상인데 표 0(클랜이 위협으로 안 본 챔프): " + ", ".join(cold))
    return "\n".join(lines)

def _quiz_pick_blk(pos, limit=6):
    """픽 모드 사용자 프롬프트용 — 내 포지션에서 클랜원들이 뽑겠다고 적어낸 챔프(표 2개 이상). 없으면 빈 문자열."""
    if not pos or pos == "선택안함": return ""
    rows = [(c, v, m) for c, v, m in (_quiz_agg()["pick"].get(str(pos)) or []) if v >= 2][:limit]
    if not rows: return ""
    return ("\n\n[🗳️ 클랜 픽 퀴즈 — " + str(pos) + " 자리에서 클랜원들이 뽑겠다고 적어낸 챔프(표순)]\n"
            + "\n".join(f"- {c}: 퀴즈 {v}표" + (f"(실제 픽과 일치 {m})" if m else "") for c, v, m in rows))

def _crunch_from_aggregate(blue_players, red_players):
    """[v82.5 시트경량화 2b] crunch를 사전집계탭(STAT_*)에서 계산 — 원본 CLASSIC_NORMAL 전체읽기 제거.
       읽기는 전부 공개 gviz(할당량 무관). 집계가 비었거나 급감이면 예외 → 호출부가 원본 경로 폴백.
       집계는 호스트가 20분마다 갱신(rebuild_stat_aggregate) — 최대 20분 지연은 로비 표시용으로 허용."""
    def _i(x):
        try: return int(float(str(x).replace(",", "").strip() or 0))
        except Exception: return 0
    # ── 집계 로드 ──
    #   🚀 [v83.87] 집계 탭 6종을 **병렬**로 받는다 — 예전엔 한 탭씩 gviz 직렬 다운로드라
    #     10명이 찬 방에서 분석기를 처음 켤 때 이 6번의 왕복이 그대로 '인원체크 지연'으로 보였다.
    #     파싱 순서·표본 판정(20명/50픽)·없는 탭 허용(STAT_BAN_POS)은 전과 똑같다.
    _TABS = ("STAT_PLAYER", "STAT_CHAMP", "STAT_SYNERGY", "STAT_NEMESIS", "STAT_BAN", "STAT_BAN_POS")
    _tab_rows, _tab_err = {}, {}

    def _load_tab(_n):
        try: _tab_rows[_n] = _gviz_tab_csv(_n)
        except Exception as _e: _tab_err[_n] = _e

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(_TABS)) as _ex:
            list(_ex.map(_load_tab, _TABS))
    except Exception:
        for _n in _TABS:
            if _n not in _tab_rows and _n not in _tab_err: _load_tab(_n)

    def _tab(_n):
        if _n in _tab_err: raise _tab_err[_n]      # 필수 탭 실패는 전처럼 예외 → 호출부가 원본 경로 폴백
        return _tab_rows.get(_n) or []

    P = {}                      # 키 -> {name,g,w,bg,bw,rg,rw,stk}
    name_to_key = {}
    rows = _tab("STAT_PLAYER")
    h = {c: i for i, c in enumerate(rows[0])} if rows else {}
    for r in rows[1:]:
        k = str(r[h["키"]]).strip().lower()
        if not k: continue
        P[k] = {"name": r[h["소환사명"]], "g": _i(r[h["총판수"]]), "w": _i(r[h["총승"]]),
                "bg": _i(r[h["블루판"]]), "bw": _i(r[h["블루승"]]),
                "rg": _i(r[h["레드판"]]), "rw": _i(r[h["레드승"]]), "stk": _i(r[h.get("연승", -1)] if "연승" in h else 0),
                "first": (str(r[h["첫기록"]]).strip() if "첫기록" in h and h["첫기록"] < len(r) else "")}
        mn = get_main_name(str(r[h["소환사명"]]))
        if mn: name_to_key[mn] = k
    if len(P) < 20: raise RuntimeError("STAT_PLAYER 표본 부족")
    C = {}                      # 키 -> {champ: {"n":판수,"w":승, "pos":{한글포지션:(n,w)}}}
    rows = _tab("STAT_CHAMP")
    h = {c: i for i, c in enumerate(rows[0])} if rows else {}
    for r in rows[1:]:
        k = str(r[h["키"]]).strip().lower(); c = str(r[h["챔피언"]]).strip()
        if not k or not c: continue
        pos = str(r[h["포지션"]]).strip(); n, w = _i(r[h["판수"]]), _i(r[h["승"]])
        e = C.setdefault(k, {}).setdefault(c, {"n": 0, "w": 0, "pos": {}})
        e["n"] += n; e["w"] += w
        if pos:
            pn, pw_ = e["pos"].get(pos, (0, 0)); e["pos"][pos] = (pn + n, pw_ + w)
    if sum(len(v) for v in C.values()) < 50: raise RuntimeError("STAT_CHAMP 표본 부족")
    SYN, NEM, BAN = {}, {}, {}
    rows = _tab("STAT_SYNERGY")
    h = {c: i for i, c in enumerate(rows[0])} if rows else {}
    for r in rows[1:]:
        SYN[(str(r[h["키A"]]).strip().lower(), str(r[h["키B"]]).strip().lower(), str(r[h["진영"]]).strip())] = (_i(r[h["판수"]]), _i(r[h["같은팀승"]]))
    rows = _tab("STAT_NEMESIS")
    h = {c: i for i, c in enumerate(rows[0])} if rows else {}
    for r in rows[1:]:
        NEM[(str(r[h["키A"]]).strip().lower(), str(r[h["키B"]]).strip().lower())] = (_i(r[h["판수"]]), _i(r[h["A측승"]]))
    rows = _tab("STAT_BAN")
    h = {c: i for i, c in enumerate(rows[0])} if rows else {}
    for r in rows[1:]:
        BAN[(str(r[h["키"]]).strip().lower(), str(r[h["챔피언"]]).strip())] = (_i(r[h["밴판수"]]), _i(r[h["밴판승"]]))
    # 🎯 [v83.4] 포지션별 약점 — 호스트가 아직 옛 버전이면 이 탭이 없다. 없으면 조용히 전체 기준만 쓴다.
    BANP = {}
    try:
        rows = _tab("STAT_BAN_POS")
        h = {c: i for i, c in enumerate(rows[0])} if rows else {}
        if {"키", "챔피언", "포지션", "밴판수", "밴판승"} <= set(h):
            for r in rows[1:]:
                BANP[(str(r[h["키"]]).strip().lower(), str(r[h["챔피언"]]).strip(),
                      str(r[h["포지션"]]).strip())] = (_i(r[h["밴판수"]]), _i(r[h["밴판승"]]))
    except Exception:
        BANP = {}

    def _key_of(p):
        uid = str(p.get('puuid', '')).strip().lower()
        if uid and uid in P: return uid
        return name_to_key.get(get_main_name(p.get('name', '')), uid or get_main_name(p.get('name', '')))

    # ── 대시보드(원본 crunch와 동일 규칙) ──
    stats_dashboard, blue_pool, red_pool = {}, {}, {}
    for p in blue_players + red_players:
        p_key = _key_of(p)
        pd = P.get(p_key)
        is_blue = any(str(bp.get('puuid', '')).strip().lower() == str(p.get('puuid', '')).strip().lower() for bp in blue_players)
        current_pool = blue_pool if is_blue else red_pool
        if not pd or pd["g"] == 0:
            stats_dashboard[p_key] = {"summary": "기록 없음", "most_list": [], "op_list": [], "most_by_pos": {}, "op_by_pos": {}, "fatal_bans": [], "fatal_bans_by_pos": {}, "pos1": "선택안함", "pos2": "선택안함", "streak": "", "streak_val": 0, "overall_wr": 0.5, "games": 0, "side_wr_str": ""}
            continue
        total, wins = pd["g"], pd["w"]
        overall_wr = wins / total
        sg, sw = (pd["bg"], pd["bw"]) if is_blue else (pd["rg"], pd["rw"])
        side_wr_str = f"진영 승률: {round((sw/sg)*100)}% ({sw}승 {sg-sw}패)" if sg > 0 else "진영 승률: 기록없음"
        sv = pd["stk"]
        # [2026-08-01] 이름 옆 '연승중/연패중' 표기 제거 — 5연승 이상은 닉네임 불타는 효과로 대신한다.
        #   표시 문자열은 더 이상 쓰지 않고 값(streak_val)만 넘긴다.
        champs = C.get(p_key, {})
        most_list, op_list, fatal_bans, user_ban_score = [], [], [], {}
        sorted_champs = sorted(champs.items(), key=lambda x: (-x[1]["n"], x[0]))   # 동률 이름순(원본과 동일)
        for c, e in sorted_champs[:5]: most_list.append({"name": c, "count": e["n"]})
        for c, e in sorted_champs[:5]:
            c_wr = (e["w"] / e["n"]) * 100 if e["n"] else 0
            if e["n"] >= 5 and c_wr >= 60.0:
                op_list.append({"name": c, "wr": c_wr, "count": e["n"]})
                user_ban_score[c] = user_ban_score.get(c, 0) + c_wr + (min(e["n"], 10) * 2)
        for c, _e in sorted_champs[:5]:
            bg_, bw_ = BAN.get((p_key, c), (0, 0))
            if bg_ >= 5:
                b_wr = bw_ / bg_
                drop = overall_wr - b_wr
                if drop >= 0.10:
                    fatal_bans.append({"champ": c, "drop": int(drop * 100), "b_wr": int(b_wr * 100), "b_games": bg_})
                    user_ban_score[c] = user_ban_score.get(c, 0) + (drop * 100) * 1.5 + (min(bg_, 5) * 5)
        fatal_bans.sort(key=lambda x: x['drop'], reverse=True)
        for _c, _sc in sorted(user_ban_score.items(), key=lambda x: x[1], reverse=True)[:3]:
            current_pool[_c] = current_pool.get(_c, 0) + _sc
        most_by_pos, op_by_pos, fatal_bans_by_pos = {}, {}, {}
        for _pk in FB_POS_ROLES:
            _pc = {c: e["pos"][_pk] for c, e in champs.items() if _pk in e["pos"]}
            if not _pc: continue
            _sc2 = sorted(_pc.items(), key=lambda x: (-x[1][0], x[0]))   # 동률 이름순(원본과 동일)
            most_by_pos[_pk] = _dedupe_champ_entries([{"name": c, "count": nv[0]} for c, nv in _sc2[:8]])[:5]
            _ops = []
            for c, (n_, w_) in _sc2[:8]:
                _wr = (w_ / n_) * 100 if n_ else 0
                if n_ >= 3 and _wr >= 50.0: _ops.append({"name": c, "wr": _wr, "count": n_})
            _ops.sort(key=lambda x: (-x["wr"], -x["count"]))
            op_by_pos[_pk] = _ops
            # 🎯 [v83.4] 이 포지션에서의 약점 — 기준선도 이 포지션 승률로 잡는다(전체 승률이 아니라).
            _pn = sum(nv[0] for _c, nv in _pc.items()); _pw = sum(nv[1] for _c, nv in _pc.items())
            _fb = _fatal_bans_pos_entry(_pn, _pw,
                                        [(c,) + tuple(BANP.get((p_key, c, _pk), (0, 0))) for c, _nv in _sc2[:5]])
            if _fb: fatal_bans_by_pos[_pk] = _fb
        stats_dashboard[p_key] = {
            "summary": f"{total}전 {wins}승 {total-wins}패 ({round(overall_wr*100, 1)}%)",
            "most_list": most_list, "op_list": op_list, "fatal_bans": fatal_bans,
            "fatal_bans_by_pos": fatal_bans_by_pos,
            "most_by_pos": most_by_pos, "op_by_pos": op_by_pos,
            "streak": "", "streak_val": sv, "overall_wr": overall_wr, "games": total, "side_wr_str": side_wr_str,
            "first": pd.get("first", "")   # 🌱 첫 내전 기록일(뉴비 새싹 폴백)
        }

    blue_advice_list = sorted(red_pool.items(), key=lambda x: x[1], reverse=True)[:10]
    red_advice_list = sorted(blue_pool.items(), key=lambda x: x[1], reverse=True)[:10]
    with gui_lock:
        gui_data["blue_ban_advice_list"] = [c for c, _ in blue_advice_list]
        gui_data["red_ban_advice_list"] = [c for c, _ in red_advice_list]

    def calculate_hybrid_power(players_list):
        # ⚖️ [2026-08-18 사장님 지시] 웹 '내전 밸런스 사후 평가'와 같은 공용 기준(내부티어+내전 통산승률).
        return sum(_unified_power_one(p.get('name'), stats_dashboard.get(_key_of(p), {})) for p in players_list)

    blue_power, red_power = calculate_hybrid_power(blue_players), calculate_hybrid_power(red_players)
    with gui_lock:
        if blue_power + red_power > 0:
            gui_data["blue_win_rate"] = max(15, min(85, int(50 + (blue_power - red_power) * 4 + 0.5)))
            gui_data["red_win_rate"] = 100 - gui_data["blue_win_rate"]
        else:
            gui_data["blue_win_rate"] = 50; gui_data["red_win_rate"] = 50

    pos_alerts, neg_alerts, nemesis_alerts = [], [], []
    for team_players, t_name, opp_name in [(blue_players, '블루팀', '레드팀'), (red_players, '레드팀', '블루팀')]:
        for i in range(len(team_players)):
            for j in range(i + 1, len(team_players)):
                p1_key, p2_key = _key_of(team_players[i]), _key_of(team_players[j])
                p1_uid = str(team_players[i].get('puuid', '')).strip().lower()
                if p1_key and p2_key and p1_key != p2_key and not p1_uid.startswith('bot_'):
                    a, b = (p1_key, p2_key) if p1_key <= p2_key else (p2_key, p1_key)
                    dg, dw = SYN.get((a, b, t_name), (0, 0))   # 현재 배정 진영의 동반 게임만(원본 crunch와 동일)
                    if dg >= 10:
                        dwr = (dw / dg) * 100
                        p1_d, p2_d = str(team_players[i]['name']).split('#')[0], str(team_players[j]['name']).split('#')[0]
                        if dwr <= 40.0: neg_alerts.append(f" ⚠ {p1_d} & {p2_d} {round(dwr)}%")
                        elif dwr >= 60.0: pos_alerts.append(f" 🔥 {p1_d} & {p2_d} {round(dwr)}%")

    for b_p in blue_players:
        b_key = _key_of(b_p)
        b_uid = str(b_p.get('puuid', '')).strip().lower()
        if not b_key or "bot_" in b_uid: continue
        for r_p in red_players:
            r_key = _key_of(r_p)
            r_uid = str(r_p.get('puuid', '')).strip().lower()
            if not r_key or "bot_" in r_uid or b_key == r_key: continue
            a, b = (b_key, r_key) if b_key <= r_key else (r_key, b_key)
            hg, aw = NEM.get((a, b), (0, 0))
            if hg >= 10:
                bw = aw if a == b_key else (hg - aw)   # A측승 = 정렬상 앞 키 기준 → 블루측 관점으로 환산
                wr = (bw / hg) * 100
                b_disp, r_disp = str(b_p['name']).split('#')[0], str(r_p['name']).split('#')[0]
                # 🗣 [2026-08-16 사장님 지시] "A ➡ B 27%" 는 누가 앞서는지 읽는 사람마다 달랐다.
                #    강한 쪽을 앞에 두고 조사+전적으로 문장을 만든다 — "레멍이가 wei ha 상대로 8승 3패".
                #    (기존 5:5 표기는 6승 6패여도 '5:5'로 찍히던 오표기도 겸사겸사 수정)
                if wr <= 30.0: nemesis_alerts.append(f" 💀 {r_disp}{_ga(r_disp)} {b_disp} 상대로 {hg - bw}승 {bw}패")
                elif wr >= 70.0: nemesis_alerts.append(f" 💀 {b_disp}{_ga(b_disp)} {r_disp} 상대로 {bw}승 {hg - bw}패")
                elif bw == (hg - bw): nemesis_alerts.append(f" ⚔ {b_disp} 🆚 {r_disp} {bw}승 {bw}패 호각")

    return stats_dashboard, pos_alerts, neg_alerts, nemesis_alerts

def crunch_sheet_statistics(blue_players, red_players, sheet):
    # [v82.5] 협곡은 사전집계(gviz, 할당량 무관) 우선 — 실패/표본부족 시에만 원본 전체읽기 폴백(429 원인 제거)
    try:
        if getattr(sheet, "title", "") == "CLASSIC_NORMAL":
            _r = _crunch_from_aggregate(blue_players, red_players)
            print("[crunch] 사전집계 경로 사용(gviz)", flush=True)
            return _r
    except Exception as _ae:
        print(f"[crunch] 집계 폴백→원본: {type(_ae).__name__}: {_ae}", flush=True)
    try:
        rows = get_sheet_data_cached(sheet)
        if not rows or len(rows) <= 1: return {}, [], [], []
        
        headers = rows[0]
        col_gid = headers.index("게임ID") if "게임ID" in headers else -1
        col_name = headers.index("소환사명") if "소환사명" in headers else -1
        col_puuid = headers.index("PUUID") if "PUUID" in headers else -1
        col_team = headers.index("진영") if "진영" in headers else -1
        col_pos = headers.index("포지션") if "포지션" in headers else -1
        col_champ = headers.index("챔피언") if "챔피언" in headers else -1
        col_bans = headers.index("밴") if "밴" in headers else -1
        col_res = headers.index("결과") if "결과" in headers else -1
        col_date = headers.index("날짜") if "날짜" in headers else -1   # 🌱 첫기록(뉴비 새싹 폴백)
        
        if col_res == -1: return {}, [], [], []
        data_rows = rows[1:]
    except Exception: return {}, [], [], []

    name_to_puuid_fallback = {} 
    for bp in blue_players + red_players:
        bp_name = get_main_name(bp.get('name', ''))
        bp_puuid = str(bp.get('puuid', '')).strip().lower()
        if bp_name and bp_puuid and not bp_puuid.startswith('temp_'):
            name_to_puuid_fallback[bp_name] = bp_puuid

    for r in data_rows:
        r_puuid = str(r[col_puuid]).strip().lower() if col_puuid != -1 and col_puuid < len(r) else ""
        r_name = get_main_name(r[col_name] if col_name != -1 and col_name < len(r) else "")
        if r_puuid and r_name and not r_puuid.startswith('temp_'):
            name_to_puuid_fallback[r_name] = r_puuid

    game_all_bans = {}
    for r in data_rows:
        g_id = r[col_gid] if col_gid != -1 and col_gid < len(r) else ""
        if not g_id: continue
        bans_str = r[col_bans] if col_bans != -1 and col_bans < len(r) else ""
        if g_id not in game_all_bans: game_all_bans[g_id] = set()
        
        for b in str(bans_str).split(','):
            b_clean = b.strip()
            if b_clean and b_clean not in ["밴 없음", "밴 안함", "기록 대기", "결과 대기", "평가 대기", "알수없음"]:
                game_all_bans[g_id].add(b_clean)

    player_games, player_champ_counts, games_dict = {}, {}, {}
    processed_records = set()
    player_first = {}   # 🌱 p_key -> 첫 기록일 'YYYY-MM-DD'(이 탭 기준 — 아래에서 요약표 첫기록과 합친다)
    stat_first, stat_first_nm = {}, {}   # 🌱 STAT_PLAYER 첫기록(협곡+칼바람) — 칼바람 로비에서도 협곡 이력을 알게(2026-09-24 리뷰)
    try:
        _sr = _gviz_tab_csv("STAT_PLAYER"); _sh = {c: i for i, c in enumerate(_sr[0])} if _sr else {}
        if {"키", "소환사명", "첫기록"} <= set(_sh):
            for _r in _sr[1:]:
                if len(_r) <= max(_sh.values()): continue
                _fd = str(_r[_sh["첫기록"]]).strip()[:10]
                if len(_fd) != 10: continue
                stat_first[str(_r[_sh["키"]]).strip().lower()] = _fd
                _mn = get_main_name(str(_r[_sh["소환사명"]]).strip())
                if _mn and (_mn not in stat_first_nm or _fd < stat_first_nm[_mn]): stat_first_nm[_mn] = _fd
    except Exception: pass
    def _first_of(pk, pn):
        _c = [x for x in (player_first.get(pk), stat_first.get(pk), stat_first_nm.get(pn)) if x]
        return min(_c) if _c else ""

    for r in data_rows:
        g_id = r[col_gid] if col_gid != -1 and col_gid < len(r) else ""
        raw_uid = str(r[col_puuid]).strip().lower() if col_puuid != -1 and col_puuid < len(r) else ""
        raw_nam = get_main_name(r[col_name] if col_name != -1 and col_name < len(r) else "")
        
        p_key = raw_uid if raw_uid else name_to_puuid_fallback.get(raw_nam, raw_nam)
        
        t_name = r[col_team] if col_team != -1 and col_team < len(r) else ""
        matched_pos = r[col_pos] if col_pos != -1 and col_pos < len(r) else ""
        champ = r[col_champ] if col_champ != -1 and col_champ < len(r) else ""
        res = r[col_res] if col_res != -1 and col_res < len(r) else ""
        
        if not p_key or res not in ["승리", "패배"]: continue
        record_key = f"{g_id}_{p_key}"
        if record_key in processed_records: continue
        processed_records.add(record_key)
        
        if p_key not in player_games:
            player_games[p_key] = []; player_champ_counts[p_key] = {}
        
        _d10 = str(r[col_date]).strip()[:10] if col_date != -1 and col_date < len(r) else ""
        if len(_d10) == 10 and _d10[4] == "-" and (p_key not in player_first or _d10 < player_first[p_key]): player_first[p_key] = _d10
        safe_bans = ", ".join(game_all_bans.get(g_id, set()))
        player_games[p_key].append({'g_id': g_id, 'champ': champ, 'bans': safe_bans, 'result': res, 'pos': matched_pos, 'team': t_name})
        
        if champ: player_champ_counts[p_key][champ] = player_champ_counts[p_key].get(champ, 0) + 1

        if g_id not in games_dict: games_dict[g_id] = {"블루팀": [], "레드팀": [], "winner": ""}
        if t_name == "블루팀":
            games_dict[g_id]["블루팀"].append(p_key)
            if res == "승리": games_dict[g_id]["winner"] = "블루팀"
        else:
            games_dict[g_id]["레드팀"].append(p_key)
            if res == "승리": games_dict[g_id]["winner"] = "레드팀"

    # 🎯 [v82.32] 견제 압력(Ban Pressure) — "그 사람이 있을 때만 밴되는 챔프" = 클랜이 실제로 무서워하는 픽.
    #   웹(index.html computeBanPressure)과 동일 산식: present − absent×0.5, z>1.5만 유효.
    #   승률·약점밴이 못 잡는 신호(클랜의 집단 학습)를 밴 추천에 반영한다.
    _BP_MIN_CHAMP, _BP_MIN_PRESENT, _BP_MIN_ABSENT = 4, 8, 20
    def _compute_ban_pressure():
        try:
            # ① 게임별 진영·밴 수집(8인 이상 완전 기록만)
            g_side_ban, g_side_of, g_cnt = {}, {}, {}
            for r in data_rows:
                g_id = r[col_gid] if col_gid != -1 and col_gid < len(r) else ""
                if not g_id: continue
                uid = str(r[col_puuid]).strip().lower() if col_puuid != -1 and col_puuid < len(r) else ""
                nam = get_main_name(r[col_name] if col_name != -1 and col_name < len(r) else "")
                k = uid if uid else name_to_puuid_fallback.get(nam, nam)
                if not k: continue
                side = r[col_team] if col_team != -1 and col_team < len(r) else ""
                g_side_of.setdefault(g_id, {})[k] = side
                g_cnt[g_id] = g_cnt.get(g_id, 0) + 1
                b = str(r[col_bans] if col_bans != -1 and col_bans < len(r) else "").strip()
                if b and b not in ["밴 없음", "밴 안함", "기록 대기", "결과 대기", "평가 대기", "알수없음"]:
                    g_side_ban.setdefault(g_id, {}).setdefault(side, set()).add(b)
            ginfo = [(gid, g_side_ban[gid], g_side_of.get(gid, {}))
                     for gid in g_side_ban if g_cnt.get(gid, 0) >= 8]
            if not ginfo: return {}
            # ② 선수별 present/absent 분할 → 챔프별 밴율 차이
            out = {}
            for p_key, champs in player_champ_counts.items():
                mains = [(c, n) for c, n in champs.items() if n >= _BP_MIN_CHAMP]
                if not mains: continue
                mains.sort(key=lambda x: -x[1])
                present = [g for g in ginfo if p_key in g[2]]
                absent = [g for g in ginfo if p_key not in g[2]]
                if len(present) < _BP_MIN_PRESENT or len(absent) < _BP_MIN_ABSENT: continue
                for c, n in mains[:6]:
                    ino = 0
                    for _gid, bs, so in present:
                        opp = "레드팀" if so.get(p_key) == "블루팀" else "블루팀"
                        if c in bs.get(opp, set()): ino += 1
                    outo = sum(0.5 for _gid, bs, _so in absent
                               if any(c in s for s in bs.values()))   # 양팀→한팀 스케일 보정
                    a, b_ = ino / len(present), outo / len(absent)
                    se = math.sqrt(max(a * (1 - a), 1e-6) / len(present)
                                   + max(b_ * (1 - b_), 1e-6) / len(absent))
                    z = (a - b_) / se if se > 0 else 0.0
                    if z > 1.5 and (a - b_) > 0:
                        out[(p_key, c)] = {"targeted": (a - b_) * 100, "z": z}
            return out
        except Exception as e:
            print(f"[banpressure] 계산 실패(무시): {e}", flush=True)
            return {}
    ban_pressure_map = _compute_ban_pressure()
    if ban_pressure_map:
        print(f"[banpressure] 유효 견제압력 {len(ban_pressure_map)}건", flush=True)

    stats_dashboard, blue_pool, red_pool = {}, {}, {}
    for p in blue_players + red_players:
        p_puuid = str(p.get('puuid', '')).strip().lower()
        p_name = get_main_name(p.get('name', ''))
        
        p_key = p_puuid if p_puuid else name_to_puuid_fallback.get(p_name, p_name)
        
        p_matches = player_games.get(p_key, [])
        total = len(p_matches)
        
        is_blue = any(str(bp.get('puuid', '')).strip().lower() == p_puuid for bp in blue_players)
        current_pool = blue_pool if is_blue else red_pool

        if total == 0:
            stats_dashboard[p_key] = {"summary": "기록 없음", "most_list": [], "op_list": [], "most_by_pos": {}, "op_by_pos": {}, "fatal_bans": [], "fatal_bans_by_pos": {}, "pos1": "선택안함", "pos2": "선택안함", "streak": "", "streak_val": 0, "overall_wr": 0.5, "games": 0, "side_wr_str": ""}
            stats_dashboard[p_key]["first"] = _first_of(p_key, p_name)   # 🌱 이 탭엔 기록 없어도 다른 모드 첫기록
            continue
        
        wins = sum(1 for m in p_matches if m.get('result') == '승리')
        overall_wr = wins / total
        side_target = '블루팀' if is_blue else '레드팀'
        side_games = sum(1 for m in p_matches if m.get('team') == side_target)
        side_wins = sum(1 for m in p_matches if m.get('team') == side_target and m.get('result') == '승리')
        side_wr_str = f"진영 승률: {round((side_wins/side_games)*100)}% ({side_wins}승 {side_games-side_wins}패)" if side_games > 0 else "진영 승률: 기록없음"

        streak_val = 0
        if p_matches:
            recent_matches = list(reversed(p_matches))
            current_res = recent_matches[0].get('result', '')
            streak_count = 0
            for m in recent_matches:
                if m.get('result') == current_res: streak_count += 1
                else: break
            if current_res == '승리': streak_val = streak_count
            elif current_res == '패배': streak_val = -streak_count

        champ_counts = player_champ_counts.get(p_key, {})
        most_list, op_list, fatal_bans = [], [], []
        user_ban_score = {}
        if champ_counts:
            sorted_champs = sorted(champ_counts.items(), key=lambda x: (-x[1], x[0]))   # [v82.5] 동률 이름순(집계 경로와 동일)
            for c, v in sorted_champs[:8]: most_list.append({"name": c, "count": v})
            most_list = _dedupe_champ_entries(most_list)[:5]   # [시인성] 모스트5까지(초상화 표시)
            for c, v in sorted_champs[:5]:
                c_wins = sum(1 for m in p_matches if m.get('champ') == c and m.get('result') == '승리')
                c_wr = (c_wins / v) * 100
                if v >= 5 and c_wr >= 60.0:   # [시인성] 고승률픽 = 5판↑ + 승률 60%↑
                    op_list.append({"name": c, "wr": c_wr, "count": v})
                    user_ban_score[c] = user_ban_score.get(c, 0) + c_wr + (min(v, 10) * 2)
            
            op_list = _dedupe_champ_entries(op_list)
            top_5_champs = [c for c, _ in sorted_champs[:5]]
            for c in top_5_champs:
                b_games, b_wins = 0, 0
                for m in p_matches:
                    m_gid = m.get('g_id')
                    clean_bans = game_all_bans.get(m_gid, set())
                    if c in clean_bans:
                        b_games += 1
                        if m.get('result') == '승리': b_wins += 1
                if b_games >= 5:   # 약점발견 표본 최소 5판 이상
                    b_wr = b_wins / b_games
                    drop = overall_wr - b_wr
                    if drop >= 0.10:
                        fatal_bans.append({"champ": c, "drop": int(drop * 100), "b_wr": int(b_wr * 100), "b_games": b_games})
                        user_ban_score[c] = user_ban_score.get(c, 0) + (drop * 100) * 1.5 + (min(b_games, 5) * 5)
        
        # 🎯 [v82.32] 견제 압력 가산 — 클랜이 이 사람 상대로만 유독 밴하는 챔프에 점수.
        #   targeted(%p)×2.0 → +16%p면 +32점(약점밴 15%p ≈ 47점과 같은 급).
        bp_list = []
        for _c in champ_counts:
            _bp = ban_pressure_map.get((p_key, _c))
            if _bp:
                user_ban_score[_c] = user_ban_score.get(_c, 0) + _bp["targeted"] * 2.0
                bp_list.append({"champ": _c, "targeted": int(round(_bp["targeted"])), "z": round(_bp["z"], 1)})
        bp_list.sort(key=lambda x: -x["targeted"])

        fatal_bans.sort(key=lambda x: x['drop'], reverse=True)
        if user_ban_score:
            # 플레이어당 상위 3개 위협 챔프를 밴 풀에 누적 → AI 추천 밴 5개가 확실히 채워지도록
            for _c, _sc in sorted(user_ban_score.items(), key=lambda x: x[1], reverse=True)[:3]:
                current_pool[_c] = current_pool.get(_c, 0) + _sc

        # 🎯 [2026-07-08] 포지션별 모스트/고승률픽 (대기실 '현재 선택 포지션' 뷰 토글용)
        most_by_pos, op_by_pos = _compute_pos_champ_lists(p_matches)
        # 🎯 [v83.4] 포지션별 약점 — 이 경로는 원본 로그를 들고 있어 시트 집계 없이 바로 낸다.
        fatal_bans_by_pos = {}
        for _pk in FB_POS_ROLES:
            _pm = [m for m in p_matches if m.get('pos') == _pk]
            if len(_pm) < FB_POS_MIN_GAMES: continue
            _pw = sum(1 for m in _pm if m.get('result') == '승리')
            _pcnt = {}
            for m in _pm:
                _c = m.get('champ')
                if _c: _pcnt[_c] = _pcnt.get(_c, 0) + 1
            _cand = []
            for _c, _n in sorted(_pcnt.items(), key=lambda x: (-x[1], x[0]))[:5]:
                _bm = [m for m in _pm if _c in game_all_bans.get(m.get('g_id'), set())]
                _cand.append((_c, len(_bm), sum(1 for m in _bm if m.get('result') == '승리')))
            _fb = _fatal_bans_pos_entry(len(_pm), _pw, _cand)
            if _fb: fatal_bans_by_pos[_pk] = _fb

        stats_dashboard[p_key] = {
            "summary": f"{total}전 {wins}승 {total-wins}패 ({round(overall_wr*100, 1)}%)",
            "most_list": most_list, "op_list": op_list, "fatal_bans": fatal_bans, "ban_pressure": bp_list,
            "fatal_bans_by_pos": fatal_bans_by_pos,
            "most_by_pos": most_by_pos, "op_by_pos": op_by_pos,
            "streak": "", "streak_val": streak_val, "overall_wr": overall_wr, "games": total, "side_wr_str": side_wr_str,
            "first": _first_of(p_key, p_name)   # 🌱 첫 내전 기록일(이 탭 ∪ 요약표 — 뉴비 새싹 폴백·재가입 가드)
        }

    # 🚫 [v81.76 사장님 지시] 추천 밴 5 → 10개(GUI는 5개씩 2줄)
    blue_advice_list = sorted(red_pool.items(), key=lambda x: x[1], reverse=True)[:10]
    red_advice_list = sorted(blue_pool.items(), key=lambda x: x[1], reverse=True)[:10]
    
    with gui_lock:
        gui_data["blue_ban_advice_list"] = [c for c, _ in blue_advice_list]
        gui_data["red_ban_advice_list"] = [c for c, _ in red_advice_list]

    def calculate_hybrid_power(players_list):
        # ⚖️ [2026-08-18 사장님 지시] 웹 '내전 밸런스 사후 평가'와 같은 공용 기준(내부티어+내전 통산승률).
        power_sum = 0
        for p in players_list:
            p_uid = str(p.get('puuid', '')).strip().lower()
            p_nam = get_main_name(p.get('name', ''))
            p_key = p_uid if p_uid else name_to_puuid_fallback.get(p_nam, p_nam)
            power_sum += _unified_power_one(p.get('name'), stats_dashboard.get(p_key, {}))
        return power_sum

    blue_power, red_power = calculate_hybrid_power(blue_players), calculate_hybrid_power(red_players)
    with gui_lock:
        if blue_power + red_power > 0:
            gui_data["blue_win_rate"] = max(15, min(85, int(50 + (blue_power - red_power) * 4 + 0.5)))
            gui_data["red_win_rate"] = 100 - gui_data["blue_win_rate"]
        else:
            gui_data["blue_win_rate"] = 50; gui_data["red_win_rate"] = 50

    pos_alerts, neg_alerts, nemesis_alerts = [], [], []
    for team_players, t_name, opp_name in [(blue_players, '블루팀', '레드팀'), (red_players, '레드팀', '블루팀')]:
        for i in range(len(team_players)):
            for j in range(i + 1, len(team_players)):
                p1_uid = str(team_players[i].get('puuid', '')).strip().lower()
                p1_name = get_main_name(team_players[i].get('name', ''))
                p1_key = p1_uid if p1_uid else name_to_puuid_fallback.get(p1_name, p1_name)
                
                p2_uid = str(team_players[j].get('puuid', '')).strip().lower()
                p2_name = get_main_name(team_players[j].get('name', ''))
                p2_key = p2_uid if p2_uid else name_to_puuid_fallback.get(p2_name, p2_name)
                
                if p1_key and p2_key and p1_key != p2_key and not p1_uid.startswith('bot_'):
                    dg, dw = 0, 0
                    for g_data in games_dict.values():
                        if p1_key in g_data[t_name] and p2_key in g_data[t_name]:
                            dg += 1; dw += 1 if g_data['winner'] == t_name else 0
                    if dg >= 10: 
                        dwr = (dw/dg)*100
                        p1_d, p2_d = str(team_players[i]['name']).split('#')[0], str(team_players[j]['name']).split('#')[0]
                        # [v81.78 사장님 지시] 시너지 조건 완화 — 고승률 65% → 60% (역시너지는 기존 35% 유지)
                        if dwr <= 40.0: neg_alerts.append(f" ⚠ {p1_d} & {p2_d} {round(dwr)}%")
                        elif dwr >= 60.0: pos_alerts.append(f" 🔥 {p1_d} & {p2_d} {round(dwr)}%")

    for b_p in blue_players:
        b_uid = str(b_p.get('puuid', '')).strip().lower()
        b_name = get_main_name(b_p.get('name', ''))
        b_key = b_uid if b_uid else name_to_puuid_fallback.get(b_name, b_name)
        if not b_key or "bot_" in b_uid: continue
        
        for r_p in red_players:
            r_uid = str(r_p.get('puuid', '')).strip().lower()
            r_name = get_main_name(r_p.get('name', ''))
            r_key = r_uid if r_uid else name_to_puuid_fallback.get(r_name, r_name)
            if not r_key or "bot_" in r_uid or b_key == r_key: continue
            
            hg, bw = 0, 0
            for g_data in games_dict.values():
                if b_key in g_data['블루팀'] and r_key in g_data['레드팀']: hg += 1; bw += 1 if g_data['winner'] == '블루팀' else 0
                elif b_key in g_data['레드팀'] and r_key in g_data['블루팀']: hg += 1; bw += 1 if g_data['winner'] == '레드팀' else 0
            if hg >= 10:
                wr = (bw / hg) * 100
                b_disp, r_disp = str(b_p['name']).split('#')[0], str(r_p['name']).split('#')[0]
                # 🗣 [2026-08-16 사장님 지시] "A ➡ B 27%" 는 누가 앞서는지 읽는 사람마다 달랐다.
                #    강한 쪽을 앞에 두고 조사+전적으로 문장을 만든다 — "레멍이가 wei ha 상대로 8승 3패".
                #    (기존 5:5 표기는 6승 6패여도 '5:5'로 찍히던 오표기도 겸사겸사 수정)
                if wr <= 30.0: nemesis_alerts.append(f" 💀 {r_disp}{_ga(r_disp)} {b_disp} 상대로 {hg - bw}승 {bw}패")
                elif wr >= 70.0: nemesis_alerts.append(f" 💀 {b_disp}{_ga(b_disp)} {r_disp} 상대로 {bw}승 {hg - bw}패")
                elif bw == (hg - bw): nemesis_alerts.append(f" ⚔ {b_disp} 🆚 {r_disp} {bw}승 {bw}패 호각")

    return stats_dashboard, pos_alerts, neg_alerts, nemesis_alerts

def get_lcu_credentials():
    lf = _find_lol_lockfile()
    if not lf: return None, None
    try:
        with open(lf, "r") as f: content = f.read()
        parts = content.split(":")
        return parts[2], parts[3]
    except Exception: return None, None

def build_translation_map(port, password):
    raw_token = "riot:" + str(password)
    encoded_token = base64.b64encode(raw_token.encode('utf-8')).decode('utf-8')
    headers = {"Authorization": "Basic " + encoded_token, "Accept": "application/json"}
    champ_map = {}
    try:
        url = "https://127.0.0.1:" + str(port) + "/lol-game-data/assets/v1/champions.json"
        res = requests.get(url, headers=headers, verify=False, timeout=3)
        if res.status_code == 200:
            for c in res.json(): 
                if isinstance(c, dict) and c.get('id') is not None:
                    try:
                        c_id = int(c['id'])
                        champ_map[c_id] = {"kor": c.get('name', ''), "eng": c.get('alias', '')}
                        global_champ_map[c_id] = champ_map[c_id]
                    except (ValueError, TypeError): pass
    except Exception: pass
    if not champ_map: champ_map = global_champ_map.copy()
    return champ_map

# 🖥 [2026-09-28 사장님 지시] 로비 소개 — "신규 클랜원이 이 시스템도, 누가 만들었는지도 모른 채 지낸다 / 분석기 킨 채로 사설게임에
#   입장하면 '스해분 xx.xx 사용중 · 링크' 를 띄우면 내전하는 사람은 무조건 알 수밖에". 그리고 "로비 메시지가 안 떠 지금은" —
#   예전 '로딩 완료' 줄은 로비 정보의 multiplayerGameId 가 바뀔 때만 나갔는데, 요즘 로비 정보에 그 값이 비어 있어 조건이 안 켜졌다
#   (실패해도 흔적이 없어 몰랐다). 이제 로비 채팅방 ID(multiUserChatId)로 방을 알아보고, 사설게임 방에서만, 방마다 한 번만 올린다.
#   · 방이 어느 정도 찼을 때(8명↑, 또는 4명↑로 3분) 올린다 — 텅 빈 방에 올리면 나중에 들어온 사람은 못 본다.
#   · 클랜원(티어표에 있는 이름)이 2명↑인 방만 — 클랜 밖 친구들끼리 하는 사설게임엔 올리지 않는다.
#   · 분석기를 켠 사람이 여럿이면 로비 인원 PUUID 순번대로 시차를 둬서 첫 사람만 올리고, 나머지는 채팅에 이미 있으면 멈춘다.
#   · 실패하면 같은 방에서 최대 3번까지 다시 시도한다. 결과는 전부 로그에 남긴다.
LOBBY_INTRO_MARK = "스쿼드해체분석기"
SITE_URL = "https://kjp1583-art.github.io/squad-analyzer/"   # squad-gg.pages.dev 는 6월에 멈춘 옛 사본 — 안내하지 않는다
SITE_SHORT = "kjp1583-art.github.io/squad-analyzer"
_INTRO_DONE, _INTRO_BUSY, _INTRO_TRIES = set(), set(), {}   # 방 → 끝남 / 진행 중 / (시도 횟수, 마지막 시각)
_INTRO_SEEN = {}                                             # 방 → 처음 본 시각(4명↑ 3분 조건용)
_INTRO_WHY = {}                                              # 방 → 마지막으로 로그에 남긴 보류 이유

# 🖥 [2026-09-29 사장님 지시] 롤 채팅창은 어떤 주소도 눌리게 만들지 않는다 — 주소 대신 링크가 눌리는 디스코드 채널로 안내한다.
def _lobby_intro_text(extra=""):
    base = f"[{LOBBY_INTRO_MARK} v{CURRENT_VERSION}] 이 방 내전은 자동으로 기록돼요 · 전적 보기·분석기 받기: 디스코드 #squad_gg · 개발자: 맛동산장인 유미"
    return base + (f" · {extra}" if extra else "")

# 🎲 [2026-10-19 사장님 지시 「로비 채팅 메시지에 간단한 클랜 정보를 랜덤하게 — 이번 주가 아니라 지난 주(첫날엔 깡통 데이터) · 1234 전부 포함해서 랜덤」]
#   안내 문장 뒤에 한 줄을 덧붙인다(별도 메시지 아님 · 방마다 한 번). 네 갈래에서 갈래부터 무작위로 고른 뒤 그 안에서 하나:
#   ① 지난주 클랜 소식(최다 출전·MVP·최장 연승·인기 픽·바쁜 요일…)  ② 클랜 기록(누적 판수·가장 많이 나온 챔피언)  ③ 사용법 한 줄 팁
#   ④ 지금 방에 있는 클랜원 맞춤(그 사람이 지난주 판수 상위에 있으면 칭찬 한 줄). 출처 = data/weekly_review.json(웹 저장소, 월요일 아침 갱신) · clan_meta.json.
#   못 받아 오면 ②③ 만으로 — 한 줄이 비어도 안내 문장은 그대로 나간다. 설정 lobby_fun=false 로 끈다.
_WEEKLY_URL = "https://raw.githubusercontent.com/kjp1583-art/squad-analyzer/refs/heads/main/data/weekly_review.json"
_WEEKLY = {"d": None, "at": 0.0}
LOBBY_FUN_MAX = 70
import re as _re_lf
_LOBBY_FUN_BAN = _re_lf.compile(r"브장신|브키|브장|레이드|사료|가챠|장터|엘리트")   # 브장신 키우기 관련 말 — 대기실 랜덤 한 줄에서 뺀다
LOBBY_TIPS = [
    "💡 웹 squad_gg 에서 내 전적·티어·전투력을 볼 수 있어요",
    "💡 디스코드 #squad_gg 에서 오늘의 밴픽퀴즈에 참여해 보세요",
    "💡 웹의 이상형월드컵 탭에서 전투력이 비슷한 클랜원끼리 골라 볼 수 있어요",
    "💡 웹 흐접새우 서바이벌에서 내 기록을 순위표에 올려 보세요",
    "💡 매주 월요일 아침 웹 주간스쿼드에 지난주 클랜 소식이 올라와요",
    "💡 분석기가 밴픽 때 클랜 내전 통계로 픽 추천을 해 줘요",
    "💡 내전이 끝나면 결과 리포트가 자동으로 기록돼요",
]
def _weekly_data():
    """지난주 주간스쿼드 JSON(1시간 캐시) — 못 받으면 None."""
    now = time.time()
    if _WEEKLY["d"] is not None and now - _WEEKLY["at"] < 3600: return _WEEKLY["d"]
    if now - _WEEKLY["at"] < 300: return _WEEKLY["d"]
    _WEEKLY["at"] = now
    try:
        rr = requests.get(_WEEKLY_URL, timeout=4)
        if rr.status_code == 200:
            d = rr.json()
            if isinstance(d, dict) and not d.get("placeholder") and isinstance(d.get("stats"), dict): _WEEKLY["d"] = d
    except Exception as e:
        print(f"[lobby-fun] 주간 데이터 로드 실패(무시): {type(e).__name__}", flush=True)
    return _WEEKLY["d"]

def _lf_first(txt):
    return str(txt or "").split(" / ")[0].strip()

def _lobby_fun_week_lines(d):
    """① 지난주 클랜 소식 후보들."""
    out = []
    st = (d or {}).get("stats") or {}
    sr = st.get("sr") or {}
    try:
        if sr.get("games") and sr.get("players"): out.append(f"📅 지난주 협곡 내전 {int(sr['games'])}판 · {int(sr['players'])}명이 뛰었어요")
        days = sr.get("days") or []
        if len(days) == 7 and max(days) > 0:
            dn = "월화수목금토일"[days.index(max(days))]; out.append(f"📅 지난주 협곡은 {dn}요일에 {max(days)}판으로 제일 붐볐어요")
        if sr.get("top"): n, g, w = sr["top"][0][:3]; out.append(f"🏅 지난주 협곡 출석왕: {n} ({g}판 {w}승)")
        if sr.get("picks"): out.append(f"🎯 지난주 협곡 인기 픽: {sr['picks'][0][0]} ({sr['picks'][0][1]}번)")
        if sr.get("bans"): out.append(f"🚫 지난주 협곡 단골 밴: {sr['bans'][0][0]} ({sr['bans'][0][1]}번)")
        al = st.get("aram") or {}
        if al.get("top"): n, g, w = al["top"][0][:3]; out.append(f"❄️ 지난주 칼바람 출석왕: {n} ({g}판)")
    except Exception: pass
    for f in (d or {}).get("facts") or []:
        f = str(f)
        for key, fmt in (("협곡 내전 MVP 최다:", "🌟 지난주 협곡 MVP 최다: {}"), ("협곡 내전 이번 주 최장 연승:", "🔥 지난주 협곡 최장 연승: {}")):
            if f.startswith(key): out.append(fmt.format(_lf_first(f[len(key):])))
    for a in (d or {}).get("awards") or []:
        try:
            t = str(a['title'])
            # 「이주의 챔피언」 은 사람(미토 우승팀 멤버)에게 주는 상인데 로비 한 줄에서는 롤 챔피언으로 읽힌다 — 우승으로 풀어 쓴다
            if "챔피언" in t: t = "미토 우승"
            out.append(f"🏆 지난주 {t}: {a['name']}")
        except Exception: pass
    return [x for x in out if x and len(x) <= LOBBY_FUN_MAX]

def _lobby_fun_clan_lines():
    """② 클랜 기록 후보들(clan_meta.json — 누적)."""
    out = []
    try:
        M = _clanstat_meta()
        if M:
            if M.get("n_games"): out.append(f"📚 지금까지 클랜 내전 {int(M['n_games']):,}판이 기록됐어요")
            ch = [c for c in (M.get("champions") or []) if c.get("n")]
            if ch:
                top = max(ch, key=lambda c: c["n"]); out.append(f"📚 클랜 내전 최다 등장 챔피언: {top['name']} ({int(top['n'])}판)")
    except Exception: pass
    return [x for x in out if len(x) <= LOBBY_FUN_MAX]

def _lobby_fun_member_lines(d, names):
    """④ 지금 방에 있는 클랜원 중 지난주 판수 상위인 사람 칭찬 한 줄."""
    out = []
    try:
        here = {str(n).split("#")[0].replace(" ", "").lower() for n in (names or []) if n}
        sr = ((d or {}).get("stats") or {}).get("sr") or {}
        for n, g, w in (sr.get("top") or []):
            if str(n).replace(" ", "").lower() in here: out.append(f"👋 {n}님, 지난주 협곡 {int(g)}판 {int(w)}승 — 열심히 하셨어요")
        al = ((d or {}).get("stats") or {}).get("aram") or {}
        for n, g, w in (al.get("top") or []):
            if str(n).replace(" ", "").lower() in here: out.append(f"👋 {n}님, 지난주 칼바람 {int(g)}판 — 부지런하셨어요")
    except Exception: pass
    return [x for x in out if len(x) <= LOBBY_FUN_MAX]

def _lobby_fun_line(names=None, rnd=None):
    """안내 문장 뒤에 붙일 한 줄 — ①~④ 중 갈래를 무작위로(비어 있으면 다른 갈래), 못 만들면 ''."""
    rnd = rnd or random
    try:
        d = _weekly_data()
        pools = [("소식", _lobby_fun_week_lines(d)), ("기록", _lobby_fun_clan_lines()), ("팁", list(LOBBY_TIPS)), ("맞춤", _lobby_fun_member_lines(d, names))]
        pools = [(k, [x for x in v if not _LOBBY_FUN_BAN.search(str(x))]) for k, v in pools]   # 🚫 브장신 키우기 얘기는 로비에 안 올린다(2026-11-02 사장님 지시)
        pools = [p for p in pools if p[1]]
        if not pools: return ""
        return str(rnd.choice(rnd.choice(pools)[1]))[:LOBBY_FUN_MAX + 6]
    except Exception as e:
        print(f"[lobby-fun] 한 줄 만들기 실패(생략): {type(e).__name__}", flush=True)
        return ""

def _lobby_intro_ready(lobby_key, members, gc):
    """지금 이 방에 소개를 올릴 때인가 — (올릴까, 이유). members 는 관전자 뺀 로비 인원."""
    if not lobby_key: return False, "방 ID 없음"
    if lobby_key in _INTRO_DONE or lobby_key in _INTRO_BUSY: return False, "이미 함"
    n_try, t_last = _INTRO_TRIES.get(lobby_key, (0, 0.0))
    if n_try >= 3 or (n_try and time.time() - t_last < 20): return False, "재시도 대기"
    gm = str((gc or {}).get("gameMode", "")).upper()
    if gm == "PRACTICETOOL": return False, "연습 모드"
    try:
        if int((gc or {}).get("maxLobbySize") or 10) <= 1: return False, "1인 방"
    except (TypeError, ValueError): pass
    n = len(members)
    t0 = _INTRO_SEEN.setdefault(lobby_key, time.time())
    if n < 8 and not (n >= 4 and time.time() - t0 >= 180): return False, f"인원 {n}명"
    names = [str(m.get("gameName") or m.get("summonerName") or "").strip() for m in members if isinstance(m, dict)]
    names = [x for x in names if x]
    if names:                                   # 이름이 하나도 안 보이면(로비 정보 형식 변경) 클랜 확인은 건너뛴다
        clan = sum(1 for x in names if tier_of(x))
        if clan < 2: return False, f"클랜원 {clan}명"
    return True, f"인원 {n}명"

def _lobby_chat_conv(headers, base_url, lobby_key, allow_type=True):
    """로비 채팅방(대화) — 방 채팅 ID 가 들어간 대화를 먼저, 없으면(마지막 시도에서만) 종류(customGame·lobby)로. (대화, 본 종류 목록)"""
    try:
        res = requests.get(str(base_url) + "/lol-chat/v1/conversations", headers=headers, verify=False, timeout=3)
        convs = res.json() if res.status_code == 200 else []
    except Exception: convs = []
    convs = [c for c in (convs if isinstance(convs, list) else []) if isinstance(c, dict)]
    key = str(lobby_key or "").split("@")[0].lower()
    for c in convs:
        if key and key in str(c.get("id", "")).lower(): return c, [c.get("type") for c in convs]
    if not allow_type: return None, [c.get("type") for c in convs]
    for c in convs:
        if c.get("type") in ("customGame", "lobby"): return c, [c.get("type") for c in convs]
    return None, [c.get("type") for c in convs]

def _lobby_intro(headers, base_url, lobby_key, rank=0, names=None):
    done = False
    n_try, _t = _INTRO_TRIES.get(lobby_key, (0, 0.0))
    _INTRO_TRIES[lobby_key] = (n_try + 1, time.time())
    try:
        if _OUTDATED:
            print("[lobby-intro] 새 버전 받는 중 — 생략", flush=True); done = True; return
        time.sleep(1.5 + min(int(rank), 12) * 2.5 + random.uniform(0, 0.5))   # 로비 인원 PUUID 순번별 시차(게임 기록과 같은 방식)
        conv, types = None, []
        for _a in range(6):                          # 방에 막 들어온 직후엔 채팅방이 아직 안 열렸을 수 있다
            conv, types = _lobby_chat_conv(headers, base_url, lobby_key, allow_type=(_a >= 4))
            if conv: break
            time.sleep(2.0)
        if not conv:
            print(f"[lobby-intro] 로비 채팅방을 못 찾음 — 보이는 대화 종류 {types}", flush=True); return
        url = str(base_url) + "/lol-chat/v1/conversations/" + str(conv.get("id")) + "/messages"
        def _has_intro(log=False):
            """방 채팅에 소개가 이미 있나 — True/False, 못 읽으면 None."""
            try:
                r = requests.get(url, headers=headers, verify=False, timeout=3)
                if r.status_code != 200: return None
                ms = [m for m in (r.json() or []) if isinstance(m, dict)]
                if log:
                    print(f"[lobby-intro] 방 채팅 {len(ms)}줄(지난 기록 {sum(1 for m in ms if m.get('isHistorical'))}줄) · 순번 {rank}", flush=True)
                return any(str(m.get("body", "")).startswith("[" + LOBBY_INTRO_MARK) for m in ms)
            except Exception: return None
        if _has_intro(log=True):
            print("[lobby-intro] 이 방엔 이미 소개가 있음 — 생략", flush=True); done = True; return
        r = requests.post(url, headers=headers, json={"body": _lobby_intro_text(_lobby_fun_line(names) if APP_CONFIG.get("lobby_fun", True) else ""), "type": "chat"}, verify=False, timeout=3)
        print(f"[lobby-intro] 소개 보냄 → HTTP {r.status_code}"
              + (f" {str(r.text)[:120]}" if r.status_code >= 400 else "") + f" · 대화 종류 {conv.get('type')}", flush=True)
        if r.status_code >= 400: return                 # 거절·롤 쪽 일시 문제 — 다음 시도로(방마다 최대 3번)
        time.sleep(2.0)
        seen = _has_intro()
        if seen or seen is None: done = True; return    # 보였거나 확인할 수 없으면 끝(두 번 올리지 않는다)
        print("[lobby-intro] 보낸 줄이 채팅에 안 보임 — 다음 시도로", flush=True)
    except Exception as e:
        print(f"[lobby-intro] 실패: {type(e).__name__}: {str(e)[:120]}", flush=True)
    finally:
        if done: _INTRO_DONE.add(lobby_key)
        _INTRO_BUSY.discard(lobby_key)

def send_lcu_chat_announcement(message, headers, base_url):
    try:
        res = requests.get(str(base_url) + "/lol-chat/v1/conversations", headers=headers, verify=False, timeout=2)
        if res.status_code == 200:
            convs = res.json()
            if isinstance(convs, list):
                for conv in convs:
                    if isinstance(conv, dict) and conv.get('type') in ['customGame', 'lobby']:
                        c_id = conv.get('id')
                        url = str(base_url) + "/lol-chat/v1/conversations/" + str(c_id) + "/messages"
                        requests.post(url, headers=headers, json={"body": message, "type": "chat"}, verify=False, timeout=2)
                        break
    except Exception: pass

# ===== 🎲 내전진행 (2026-11-27 사장님 지시) =====
#   가위바위보 팀장 선정 → 선/후 → 진영 → 1-2-2-2-1 지명을 로비 채팅으로 자동 진행한다.
#   로직은 desktop/lobby_draft.py(DraftEngine·DraftRunner)에 있고 여기서는 창만 그린다.
#   · 방에 11~12명이 있는 경우가 있다 → 관전 슬롯(customSpectators)을 먼저 '관전자'로 표시해 두고,
#     참가자가 정확히 10명이 아니면 호스트가 관전자를 체크/해제하는 선택 창으로 10명을 확정한 뒤 시작한다.
#   · 매 차례 로비 채팅에 남은 후보를 추천 사유와 함께 띄운다 — '1.맛동산장인유미 ★[빈 포지션 원딜 · 전투력 1위]'.
#     재료는 _draft_stats(클랜 인덱스의 전투력·주포지션·티어·승률)뿐 — 데이터 없는 외부인은 추천하지 않는다.
_DRAFT_PHASE_TEXT = {"starting": "⏳ 로비 확인 중", "running": "▶ 진행 중", "rps": "✊ 가위바위보",
                     "side": "➡️ 선/후 선택", "color": "🚩 진영 선택", "draft": "📋 지명 진행",
                     "done": "🏁 종료", "aborted": "⛔ 중단", "error": "⚠️ 오류", "idle": "대기"}


def _draft_phase_text(phase):
    return _DRAFT_PHASE_TEXT.get(str(phase), str(phase))


def _start_lobby_draft(root, dummies=None):
    """'내전진행' 버튼 — 이미 돌고 있으면 상태 창만, 아니면 로비를 읽어 바로/관전자 선택 창으로 시작."""
    try:
        import lobby_draft as ld
    except Exception as e:
        messagebox.showerror("내전진행", f"내전진행 모듈을 불러오지 못했습니다.\n({e})")
        return
    cur = ld.current_runner()
    if cur is not None and cur.alive():
        open_lobby_draft_window(root, cur)        # 재클릭 = 현재 상태 확인(중단·참가자 다시 고르기)
        return
    # 📋 [2026-12-13 사장님 지시] 기록올리기는 이 창에서 — 아직 안 올린 팀뽑 명단이 있으면 새로 시작하기 전에 먼저 보여 준다.
    if dummies is None:
        _eng = getattr(cur, "engine", None) if cur is not None else None
        if (_eng is not None and getattr(_eng, "phase", "") == "done" and not getattr(cur, "rec_sent", False)
                and time.time() - float(getattr(cur, "done_at", 0) or 0) < REC_PEND_TTL):
            open_lobby_draft_window(root, cur)    # 내전진행으로 뽑은 판 — 진행 창의 [📋 기록 올리기]
            return
        if _rec_pending():
            _open_rec_popup(root)                 # 채팅으로 뽑은 판 — 명단 + [📋 기록 올리기]
            return

    def _work():
        info = ld.probe_lobby()
        root.after(0, lambda: _after(info))

    def _after(info):
        if not info.get("ok"):
            messagebox.showwarning("내전진행", info.get("error") or "로비를 읽지 못했어요.")
            return
        rows = info.get("rows") or []
        cand = [x["name"] for x in rows if not x.get("spectator")]
        if len(cand) == ld.TARGET_PLAYERS:
            _lobby_draft_launch(root, cand)       # 관전 슬롯을 뺀 이미 10명 → 선택 창 없이 바로
            return
        _lobby_draft_pick(root, rows, dummies=dummies)   # 11~12명 · 관전 슬롯 표시 · 10명 미만(늦는 사람 더미 추가)이면 호스트가 고른다
    threading.Thread(target=_work, daemon=True).start()


def _lobby_draft_launch(root, names, dummies=None):
    """확정된 참가자로 엔진을 돌린다 — 페이즈별 추천 데이터는 스레드 안에서 만든다. dummies = 늦는 인원(수동 입력)."""
    try:
        import lobby_draft as ld
        runner = ld.start_runner(names=names, stats_factory=_draft_stats, on_done=_draft_record_send,
                                 dummies=dummies or None)
    except Exception as e:
        messagebox.showerror("내전진행", f"시작하지 못했습니다.\n({e})")
        return
    open_lobby_draft_window(root, runner)


# 📋 [2026-12-13 사장님 지시] 팀뽑 명단은 #내전기록에 자동으로 올리지 않는다 — 진행자가 버튼을 눌러야 올라간다.
#    내전진행(팀뽑 자동 진행)·로비 채팅 명단 감지(옛 릴레이) 둘 다 여기 '올리기 대기'에만 넣고,
#    내전진행 창(또는 채팅으로 뽑은 판이면 내전진행을 눌렀을 때 뜨는 명단 창)의 [📋 기록 올리기]가 _rec_send_pending() 으로 보낸다.
REC_PEND_TTL = 3 * 3600          # 이만큼 지난 대기 명단은 버린다(다음 날 잘못 올라가지 않게)
_REC_PEND = {"txt": "", "h": "", "src": "", "at": 0.0, "blue": [], "red": [], "sent": set()}


def _rec_pend_set(blue, red, txt, h, src):
    """올리기 대기에 명단을 넣는다(전송 안 함). 이미 올린 h 는 다시 넣지 않는다."""
    if not h or h in _REC_PEND["sent"]:
        return False
    _REC_PEND.update({"txt": str(txt), "h": str(h), "src": str(src or ""), "at": time.time(),
                      "blue": list(blue or []), "red": list(red or [])})
    print(f"[기록올리기] 대기 등록 ({src or 'chat'} h={h}) — 진행자가 버튼을 누르면 올라감", flush=True)
    return True


def _rec_pending():
    """올릴 명단이 있으면 dict, 없으면 None."""
    d = _REC_PEND
    if not d["h"] or d["h"] in d["sent"] or time.time() - float(d["at"] or 0) > REC_PEND_TTL:
        return None
    return d


def _rec_send_pending():
    """대기 명단을 DATA 웹훅(수동기록백업 마커)으로 보낸다 → 봇이 #내전기록에 게시(해시 중복 제거). (ok, 안내문)."""
    d = _rec_pending()
    if not d:
        return False, "올릴 명단 없음"
    if _OUTDATED:
        return False, "구버전 — 업데이트 후 사용"
    if not DATA_WEBHOOK_URL or DATA_WEBHOOK_URL.startswith("여기에"):
        return False, "데이터 웹훅 미설정"
    h = d["h"]
    head = "📋 [수동기록백업] h=" + h + (" src=" + d["src"] if d["src"] else "")
    try:
        r = requests.post(DATA_WEBHOOK_URL, json={"content": head + "\n" + d["txt"]}, timeout=5)
    except Exception as e:
        print(f"[기록올리기] 발송 실패: {e}", flush=True)
        return False, "전송 실패 — 다시 눌러 주세요"
    print(f"[기록올리기] 발송 HTTP {r.status_code} (h={h})", flush=True)
    if r.status_code >= 400:
        return False, f"전송 실패 (HTTP {r.status_code})"
    d["sent"].add(h)
    if not _RREC["noticed"]:            # 로비 채팅 한 줄 안내 — 다음 채팅 틱에 올라간다
        _RREC["gap"] = _rr_gap_text({tnorm(x) for x in d["blue"]}, {tnorm(x) for x in d["red"]})
        _RREC["notice_due"] = time.time()
    return True, "#내전기록에 올림"


def _draft_record_text(res):
    """내전진행 결과 → (블루, 레드, 본문, 해시). 로비 채팅에 마지막으로 보낸 판과 같은 모양:
        1팀 형탐 22:50      ← 형탐·동탐·조율은 내전진행 창 버튼으로 고른 것(안 고르면 빠짐)
        블루 a b c d e
        레드 f g h i j
    'N팀' 을 로비 채팅에서 못 배웠으면 시각만 보내고, 봇이 참가자들의 디스코드 음성방(N팀)으로 채운다."""
    blue, red = list(res.get("blue") or []), list(res.get("red") or [])
    if not blue or not red:
        return None
    tn, hm = str(res.get("team_no") or ""), str(res.get("time") or "")
    mode = str(res.get("mode") or "")
    head = " ".join(x for x in ((f"{tn}팀" if tn else ""), mode, hm) if x)
    txt = head + "\n블루 " + " ".join(blue) + "\n레드 " + " ".join(red)
    h = hashlib.md5(("|".join(sorted(tnorm(x) for x in blue)) + "/"
                     + "|".join(sorted(tnorm(x) for x in red)) + "/" + hm).encode()).hexdigest()[:10]
    return blue, red, txt, h


def _draft_block_relay(blue, red):
    """옛 릴레이(채팅에서 블루/레드 줄을 찾는 쪽)가 같은 10명을 따로 대기에 넣지 않게 그쪽 해시를 막는다."""
    try:
        _RREC["sent"].add(hashlib.md5(("|".join(sorted({tnorm(x) for x in list(blue) + list(red)}))).encode()).hexdigest()[:10])
    except Exception: pass


def _draft_record_send(res):
    """내전진행 팀뽑이 끝나면(늦는 인원 맞추기까지) 최종 판을 '올리기 대기'에 넣는다 — 전송은 진행자 버튼.
    (이름은 옛 콜백 이름 그대로 둔다 — 러너 on_done 계약)"""
    try:
        got = _draft_record_text(res)
        if not got:
            return
        blue, red, txt, h = got
        _draft_block_relay(blue, red)
        _rec_pend_set(blue, red, txt, h, "draft")
    except Exception as e:
        print(f"[내전진행] 기록 대기 등록 실패(무시): {e}", flush=True)


def _draft_record_now(run):
    """내전진행 창 [📋 기록 올리기] — 지금 판(늦는 인원 맞추는 중이면 지금 이름)으로 바로 올린다."""
    e = getattr(run, "engine", None)
    if e is None or getattr(e, "phase", "") != "done":
        return False, "팀뽑이 끝나야 올릴 수 있어요"
    got = _draft_record_text(e.result())
    if not got:
        return False, "명단 없음"
    blue, red, txt, h = got
    if h in _REC_PEND["sent"]:
        run.rec_sent = True
        return False, "이미 올림"
    _draft_block_relay(blue, red)
    _rec_pend_set(blue, red, txt, h, "draft")
    ok, msg = _rec_send_pending()
    if ok:
        run.rec_sent = True
    return ok, msg


def _open_rec_popup(root):
    """📋 [2026-12-13] 로비 채팅으로 뽑은 판(내전진행 안 씀) — 명단을 보여 주고 진행자가 눌러 #내전기록에 올린다."""
    d = _rec_pending()
    if not d:
        return _start_lobby_draft(root, dummies=[])
    win = tk.Toplevel(root)
    win.title("내전진행")
    win.attributes("-topmost", True)
    win.configure(bg=theme.BG)
    tk.Label(win, text="📋 팀뽑 명단", bg=theme.BG, fg=theme.GOLD, font=UF(13, "bold")).pack(padx=18, pady=(14, 6))
    tk.Label(win, text=d["txt"], bg=theme.BG_CARD, fg=theme.TEXT, font=UF(10), justify="left",
             padx=12, pady=8).pack(padx=18, fill="x")
    bar = tk.Frame(win, bg=theme.BG)
    bar.pack(pady=(10, 14))
    btn = theme.make_button(bar, "📋 기록 올리기", "primary", command=lambda: _go())
    btn.pack(side="left", padx=4)
    theme.make_button(bar, "🎲 새 내전진행", "neutral",
                      command=lambda: (win.destroy(), _start_lobby_draft(root, dummies=[]))).pack(side="left", padx=4)
    theme.make_button(bar, "닫기", "neutral", command=win.destroy).pack(side="left", padx=4)

    def _go():
        try: btn.configure(state="disabled", text="⏳ 올리는 중")
        except Exception: pass

        def _work():
            ok, msg = _rec_send_pending()

            def _fin():
                if not win.winfo_exists():
                    return
                if ok:
                    btn.configure(text="✅ 올림", state="disabled")
                else:
                    btn.configure(text="📋 기록 올리기", state="normal")
                    messagebox.showwarning("기록 올리기", msg, parent=win)
            root.after(0, _fin)
        threading.Thread(target=_work, daemon=True).start()


def _draft_stats(names):
    """내전진행 페이즈별 추천용 — 이름별 전투력·주포지션·티어·내전 승률.

    이미 분석기가 들고 있는 클랜 인덱스(_clan_index)만 쓴다(시트 재조회 없음).
    클랜 데이터가 없는 외부인은 넣지 않는다 — 추천은 늘 '있는 데이터 기준'으로만 한다.
    """
    out = {}
    try:
        cidx = _clan_index() or {}
    except Exception:
        cidx = {}
    best = {}
    for e in ((cidx.get("by_pu") or {}).values()):
        k = tnorm(e.get("name") or "")
        if not k:
            continue
        if int(e.get("g") or 0) >= int((best.get(k) or {}).get("g") or 0):
            best[k] = e
    for nm in (names or []):
        e = best.get(tnorm(nm)) or {}
        g, w = int(e.get("g") or 0), int(e.get("w") or 0)
        tier = tier_of(nm) or ""
        try:
            pos = max((e.get("pos") or {}).items(), key=lambda x: x[1])[0] if e.get("pos") else ""
        except Exception:
            pos = ""
        if not (g or tier or pos):
            continue                       # 클랜 밖·기록 없는 이름 → 추천 후보에서 뺀다
        try:
            pw = float(_unified_power_one(nm, {"games": g, "overall_wr": (w / g if g else 0.5)}))
        except Exception:
            pw = 0.0
        out[nm] = {"power": round(pw, 2), "pos": pos, "tier": tier, "games": g,
                   "wr": (w / g if g else 0.0)}
    return out


def _draft_known_names():
    """늦는 인원 닉 맞추기용 클랜원 이름 — 내부티어 명단 + 클랜 인덱스(내전 기록)."""
    out = []
    try:
        for _ns in TIER_DATA.values(): out.extend(_ns)
        out.extend(TIER_NICK.keys())
    except Exception: pass
    try:
        for e in ((_clan_index() or {}).get("by_pu") or {}).values():
            if e.get("name"): out.append(str(e["name"]))
    except Exception: pass
    return out


def _draft_dummy_info(name, res):
    """더미 줄 오른쪽 안내 — 클랜 기록이 있으면 티어·판수, 없으면 그 사실."""
    st = {}
    try: st = (_draft_stats([name]) or {}).get(name) or {}
    except Exception: st = {}
    bits = []
    if res.get("status") == "partial":
        bits.append(f"'{res.get('typed', '')}' → {name}")
    if st:
        if st.get("tier"): bits.append("티어 " + str(st["tier"]))
        if st.get("games"): bits.append(f"내전 {int(st['games'])}판")
        if st.get("pos"): bits.append(str(st["pos"]))
        return "늦음 · " + " · ".join(bits or ["클랜 기록 있음"]), True
    if res.get("cands"):
        bits.append("비슷한 클랜원: " + ", ".join(res["cands"][:3]))
    return "늦음 · 클랜 기록 없음" + (f" ({' · '.join(bits)})" if bits else ""), False


def _lobby_draft_pick(root, rows, dummies=None):
    """관전자 선택 창 — 체크된 사람이 참가자. 참가 10명이 맞아야 [시작]이 켜진다.

    ➕ [2026-12-11 사장님 지시] 10명이 안 될 때(1명이 늦게 접속) 닉네임을 직접 넣어 더미 인원을 채우고 미리 팀뽑을 한다.
       더미는 지목 후보로만 나오고(채팅을 못 치니 팀장 불가), 그 사람이 방에 들어오면 러너가 자동으로 맞춘다.
    """
    try:
        import lobby_draft as ld
    except Exception as e:
        messagebox.showerror("내전진행", f"내전진행 모듈을 불러오지 못했습니다.\n({e})")
        return
    win = tk.Toplevel(root)
    win.title("내전진행 · 참가자 선택")
    win.attributes("-topmost", True)
    win.configure(bg=theme.BG)
    win.resizable(False, False)
    tk.Label(win, text="🎲 내전진행 — 관전자를 체크하세요", bg=theme.BG, fg=theme.GOLD,
             font=UF(13, "bold")).pack(padx=20, pady=(16, 2))
    tk.Label(win, text=f"방에 {len(rows)}명 있어요. 체크된 사람이 이번 내전 참가자입니다.",
             bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9)).pack(padx=20, pady=(0, 10))
    box = tk.Frame(win, bg=theme.BG_CARD, highlightthickness=1, highlightbackground=theme.LINE_STRONG)
    box.pack(padx=18, fill="x")
    rows_v = []
    for r in rows:
        v = tk.BooleanVar(value=not r.get("spectator"))
        rows_v.append((r, v))
        line = tk.Frame(box, bg=theme.BG_CARD)
        line.pack(fill="x", padx=10, pady=1)
        tk.Checkbutton(line, text=r["name"], variable=v, bg=theme.BG_CARD, fg=theme.TEXT,
                       selectcolor=theme.BG_RAISED, activebackground=theme.BG_CARD,
                       activeforeground=theme.TEXT, font=UF(10), anchor="w", bd=0,
                       highlightthickness=0, cursor="hand2",
                       command=lambda: _refresh()).pack(side="left")
        if r.get("spectator"):
            tk.Label(line, text="관전 슬롯", bg=theme.BG_CARD, fg=theme.TEXT_MUT,
                     font=UF(8)).pack(side="right", padx=4)
    # ── ➕ 늦는 인원(더미) ──
    dbox = tk.Frame(win, bg=theme.BG_CARD, highlightthickness=1, highlightbackground=theme.LINE)
    dummies_l = []           # [(이름, 줄 Frame)]
    known = {"v": None}
    add = tk.Frame(win, bg=theme.BG)
    add.pack(padx=18, pady=(10, 0), fill="x")
    tk.Label(add, text="➕ 늦는 사람", bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9)).pack(side="left")
    ent_var = tk.StringVar()
    ent = tk.Entry(add, textvariable=ent_var, bg=theme.BG_INPUT, fg=theme.TEXT, insertbackground=theme.TEXT,
                   font=UF(10), width=18, **theme.hairline())
    ent.pack(side="left", padx=6, fill="x", expand=True)
    btn_add = theme.make_button(add, "추가", "neutral", command=lambda: _add())
    btn_add.pack(side="left")
    ent.bind("<Return>", lambda _e: _add())
    add_msg = tk.Label(win, text="닉네임을 넣으면 그 사람 자리를 미리 채워 팀뽑을 해요. 방에 들어오면 자동으로 맞춰요.",
                       bg=theme.BG, fg=theme.TEXT_MUT, font=UF(8), wraplength=380, justify="left")
    add_msg.pack(padx=20, pady=(3, 0), anchor="w")
    hint = tk.Label(win, text="", bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9), wraplength=380, justify="left")
    hint.pack(padx=20, pady=(10, 2))
    bar = tk.Frame(win, bg=theme.BG)
    bar.pack(pady=(2, 14))
    btn_start = theme.make_button(bar, "시작", "primary", command=lambda: _go())
    btn_start.pack(side="left", padx=4)

    def _sel():
        return [r["name"] for r, v in rows_v if v.get()] + [n for n, _f in dummies_l]

    def _total():
        return len(rows) + len(dummies_l)

    def _add(prefill=None):
        typed = str(prefill if prefill is not None else ent_var.get()).strip()
        if not typed:
            return
        if known["v"] is None:
            known["v"] = _draft_known_names()
        res = ld.match_dummy(typed, known["v"])
        res["typed"] = typed
        name = res.get("name") or ""
        if not name:
            return
        k = ld.name_key(name)
        if any(ld.name_key(r["name"]) == k for r in rows):
            add_msg.config(text=f"{name} 님은 이미 방에 있어요 — 위 목록에서 체크하면 돼요", fg=theme.LOSE)
            return
        if any(ld.name_key(n) == k for n, _f in dummies_l):
            add_msg.config(text=f"{name} 님은 이미 추가했어요", fg=theme.LOSE)
            return
        info, has = _draft_dummy_info(name, res)
        if not dummies_l:
            dbox.pack(padx=18, pady=(8, 0), fill="x", before=add)
        line = tk.Frame(dbox, bg=theme.BG_CARD)
        line.pack(fill="x", padx=10, pady=2)
        tk.Label(line, text="⏳ " + name, bg=theme.BG_CARD, fg=theme.TEXT, font=UF(10)).pack(side="left")
        tk.Label(line, text=info, bg=theme.BG_CARD, fg=(theme.TEXT_SUB if has else theme.GOLD),
                 font=UF(8)).pack(side="left", padx=8)
        theme.make_button(line, "✕", "neutral", padx=6, pady=0,
                          command=lambda n=name, f=line: _remove(n, f)).pack(side="right")
        dummies_l.append((name, line))
        ent_var.set("")
        add_msg.config(text=(f"{name} 님 자리를 채웠어요." if has else
                             f"{name} — 클랜 기록이 없어 추천·전투력 없이 후보로만 나와요. 닉이 맞는지 확인해 주세요."),
                       fg=(theme.TEXT_MUT if has else theme.GOLD))
        _refresh()

    def _remove(name, frame):
        try: frame.destroy()
        except Exception: pass
        dummies_l[:] = [(n, f) for n, f in dummies_l if n != name]
        if not dummies_l:
            dbox.pack_forget()
        _refresh()

    def _refresh():
        names = _sel()
        hint.config(text=ld.selection_hint(_total(), len(names)))
        try:
            btn_start.configure(state="normal" if ld.selection_ready(_total(), len(names)) else "disabled")
        except Exception: pass

    def _go():
        names = _sel()
        if not ld.selection_ready(_total(), len(names)):
            hint.config(text=ld.selection_hint(_total(), len(names)))
            return
        dm = [n for n, _f in dummies_l]
        win.destroy()
        _lobby_draft_launch(root, names, dummies=dm)

    theme.make_button(bar, "취소", "neutral", command=win.destroy).pack(side="left", padx=4)
    for _d in (dummies or []):                 # '참가자 다시 고르기' — 아직 안 온 더미는 이어받는다
        if not any(ld.name_key(r["name"]) == ld.name_key(_d) for r in rows):
            _add(_d)
    _refresh()
    try: ent.focus_set()
    except Exception: pass


def open_lobby_draft_window(root, runner=None):
    """진행 상황 창 — 지금 단계·명단·로보 채팅 기록, 중단·참가자 다시 고르기·다시 시작."""
    try:
        import lobby_draft as ld
    except Exception as e:
        messagebox.showerror("내전진행", f"내전진행 모듈을 불러오지 못했습니다.\n({e})")
        return
    run = runner or ld.current_runner()
    if run is None:
        messagebox.showinfo("내전진행", "진행 중인 내전이 없습니다.")
        return
    win = tk.Toplevel(root)
    win.title("내전진행")
    win.attributes("-topmost", True)
    win.configure(bg=theme.BG)
    tk.Label(win, text="🎲 내전진행", bg=theme.BG, fg=theme.GOLD,
             font=UF(13, "bold")).pack(padx=18, pady=(14, 2))
    head = tk.Label(win, text="", bg=theme.BG, fg=theme.TEXT, font=UF(11, "bold"))
    head.pack(padx=18)
    sub = tk.Label(win, text="", bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9), wraplength=440, justify="left")
    sub.pack(padx=18, pady=(3, 8))
    # 🎯 [2026-12-11 사장님 지시] 게임 방식(형탐·동탐·조율) — 고르면 #내전기록 머리가 '1팀 형탐 22:50' 이 된다.
    #    같은 걸 다시 누르면 해제. 판이 끝나 기록이 나간 뒤에는 잠근다.
    mode_bar = tk.Frame(win, bg=theme.BG)
    mode_bar.pack(padx=18, pady=(0, 8))
    tk.Label(mode_bar, text="게임 방식", bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9)).pack(side="left", padx=(0, 6))
    mode_btns = {}
    for _m in ld.GAME_MODES:
        _b = theme.make_button(mode_bar, _m, "neutral", command=lambda m=_m: _pick_mode(m))
        _b.pack(side="left", padx=3)
        mode_btns[_m] = _b
    body = tk.Text(win, height=15, width=56, bg=theme.BG_CARD, fg=theme.TEXT, font=UF(9),
                   relief="flat", bd=0, wrap="word", padx=8, pady=6)
    body.pack(padx=18, fill="both", expand=True)
    body.configure(state="disabled")
    bar = tk.Frame(win, bg=theme.BG)
    bar.pack(pady=(8, 14))
    seen = {"n": -1}
    # 📋 [2026-12-13 사장님 지시] #내전기록은 자동으로 안 올라간다 — 팀뽑이 끝나면 켜지는 이 버튼을 진행자가 누른다.
    btn_rec = theme.make_button(bar, "📋 기록 올리기", "primary", command=lambda: _rec())
    btn_rec.pack(side="left", padx=4)
    rec_busy = {"on": False}
    btn_stop = theme.make_button(bar, "⛔ 중단", "danger", command=lambda: _stop())
    btn_stop.pack(side="left", padx=4)
    btn_pick = theme.make_button(bar, "👥 참가자 고르기", "neutral", command=lambda: _repick())
    btn_pick.pack(side="left", padx=4)
    btn_again = theme.make_button(bar, "🔁 다시 시작", "neutral", command=lambda: _restart())
    btn_again.pack(side="left", padx=4)
    theme.make_button(bar, "닫기", "neutral", command=win.destroy).pack(side="left", padx=4)

    def _stop():
        try:
            run.abort("사용자가 중단")
        except Exception: pass

    def _rec():
        if rec_busy["on"] or getattr(run, "rec_sent", False):
            return
        rec_busy["on"] = True
        try: btn_rec.configure(state="disabled", text="⏳ 올리는 중")
        except Exception: pass

        def _work():
            ok, msg = _draft_record_now(run)

            def _fin():
                rec_busy["on"] = False
                if not ok and win.winfo_exists():
                    messagebox.showwarning("기록 올리기", msg, parent=win)
            root.after(0, _fin)
        threading.Thread(target=_work, daemon=True).start()

    def _pick_mode(m):
        try:
            run.set_mode(m)
        except Exception: pass
        _paint_mode(run.status())

    def _paint_mode(st):
        cur = st.get("mode") or ""
        locked = st.get("phase") in ("aborted", "error") or bool(getattr(run, "rec_sent", False))
        for _m, _b in mode_btns.items():
            bg, fg, act = theme._BTN_KIND["primary" if _m == cur else "neutral"]
            try:
                _b.configure(bg=bg, fg=fg, activebackground=act, activeforeground=fg,
                             state="disabled" if locked else "normal")
            except Exception: pass

    def _after_dead(fn):
        """중단한 스레드가 끝난 뒤에 다음 단계로 — 진행이 겹치지 않게."""
        _stop()

        def _wait(t=0):
            if not win.winfo_exists():
                return
            if run.alive() and t < 40:
                win.after(100, lambda: _wait(t + 1))
                return
            fn()
        win.after(150, _wait)

    def _repick():
        def _go():
            win.destroy()

            def _probe():
                info = ld.probe_lobby()
                root.after(0, lambda: _after(info))

            def _after(info):
                if not info.get("ok"):
                    messagebox.showwarning("내전진행", info.get("error") or "로비를 읽지 못했어요.")
                    return
                _lobby_draft_pick(root, info.get("rows") or [], dummies=pend)

            threading.Thread(target=_probe, daemon=True).start()
        try: pend = run.pending_dummies()
        except Exception: pend = []
        _after_dead(_go)

    def _restart():
        try: pend = run.pending_dummies()
        except Exception: pend = []
        _after_dead(lambda: (win.destroy(), _start_lobby_draft(root, dummies=pend)))

    def _draw():
        if not win.winfo_exists():
            return
        st = run.status()
        _paint_mode(st)
        head.config(text=_draft_phase_text(st.get("phase"))
                         + (f"  ·  {st.get('headline')}" if st.get("headline") else ""))
        teams = st.get("teams") or {}
        b, rd = teams.get("블루") or [], teams.get("레드") or []
        err = st.get("error") or ""
        if err:
            head.config(fg=theme.LOSE)
            sub.config(text=err, fg=theme.LOSE)
        else:
            head.config(fg=theme.TEXT)
            sub.config(fg=theme.TEXT_SUB,
                       text=(f"🔵 {', '.join(b) if b else '—'}\n🔴 {', '.join(rd) if rd else '—'}")
                       + ("\n잔여: " + ", ".join(st.get("remaining") or []) if st.get("remaining") else "")
                       + ("\n⏳ 아직 안 들어옴: " + ", ".join(st.get("dummies") or [])
                          + " — 들어오면 자동으로 맞춰요" if st.get("dummies") else ""))
        lines = st.get("lines") or []
        if len(lines) != seen["n"]:
            seen["n"] = len(lines)
            body.configure(state="normal")
            body.delete("1.0", "end")
            body.insert("end", "\n".join(lines[-40:]))
            body.see("end")
            body.configure(state="disabled")
        alive = bool(st.get("alive"))
        try:
            _sent = bool(getattr(run, "rec_sent", False))
            _eng = getattr(run, "engine", None)
            _done = _eng is not None and getattr(_eng, "phase", "") == "done"
            if not rec_busy["on"]:
                btn_rec.configure(text="✅ 올림" if _sent else "📋 기록 올리기",
                                  state="normal" if (_done and not _sent) else "disabled")
        except Exception: pass
        try:
            btn_stop.configure(state="normal" if alive else "disabled")
            btn_pick.configure(state="normal")      # 진행 중이어도 "중단하고 참가자 다시 고르기"로 동작(_after_dead)
            btn_again.configure(state="normal")      # 진행 중이어도 "중단하고 다시 시작"
        except Exception: pass
        win.after(800, _draw)

    _draw()

# ===== 👑 팀장뽑기 (2026-08-06 사장님 지시) =====
#   내전 방 인원 중 전력이 가장 비슷한 2명을 팀장으로 자동 선정해 팀원뽑기를 시킨다.
#   · 직전 판 팀장은 후보에서 제외(두 판 연속 방지가 관건) — 후보가 모자라면 제외 대신 큰 감점으로 완화
#   · 주포지션 고려: 두 팀장의 주포지션이 같으면 가산(같을 필요는 없음 — 같으면 남는 포지션 풀이 대칭)
#   · 👑 [2026-09-13 사장님 지시] 전투력차가 CAPTAIN_GAP_MAX 를 넘는 두 사람은 짝으로 추천하지 않는다 — 주포지션
#     가산은 그 상한 안의 짝에만 붙이고, 상한 안에 짝이 하나도 없으면 포지션을 보지 않고 전투력 최근접 두 명.
CAPTAIN_GAP_MAX = 1.0   # 전투력차 1 = 예상승률 4%p(웹 '팽팽한 판' 기준과 같은 값)
_CAPTAIN_STATE_FILE = os.path.join(CONFIG_DIR, 'captains_recent.json')

def _captain_recent_load():
    """직전 판 팀장 tnorm 목록. 6시간 지나면 다른 날 내전으로 보고 리셋."""
    try:
        with open(_CAPTAIN_STATE_FILE, encoding='utf-8') as f: d = json.load(f)
        if time.time() - float(d.get('at', 0)) > 6 * 3600: return []
        return [str(x) for x in (d.get('last') or [])]
    except Exception: return []

def _captain_recent_save(pair_tnorms):
    try:
        if not os.path.exists(CONFIG_DIR): os.makedirs(CONFIG_DIR)
        with open(_CAPTAIN_STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump({'last': list(pair_tnorms), 'at': time.time()}, f, ensure_ascii=False)
    except Exception: pass

def _captain_power(p, s):
    """개인 전력 스칼라 — 예상 승률·웹 사후평가와 같은 공용 1인분(내부티어+내전 통산승률).
       (종전의 솔랭+연승+티어 재가중 대신 공용 기준 하나로 통일 — 2026-08-18 사장님 지시)"""
    return _unified_power_one((p or {}).get('name') or '', s or {})


def _team_power_sum(team_entries):
    """⚔ [v83.75] 팀 전투력 합 — 헤더 게이지용. 개인 전력(_captain_power)을 그대로 더한다(새 산식 없음).
       화면 표시용일 뿐이라 예상 승률·배분 로직에는 쓰지 않는다."""
    tot = 0.0
    for p, s in (team_entries or ()):
        try:
            tot += _captain_power(p, s if isinstance(s, dict) else {})
        except Exception:
            pass
    return tot

def _captain_main_pos(p, cidx):
    """주포지션 — 클랜 시트 전적의 최다 포지션 우선, 없으면 로비에서 고른 포지션."""
    try:
        e = ((cidx or {}).get('by_pu') or {}).get(str((p or {}).get('puuid') or '').strip().lower())
        if e and e.get('pos'): return max(e['pos'].items(), key=lambda x: x[1])[0]
    except Exception: pass
    return str((p or {}).get('chosen_pos_icon') or '')

def _captain_pick(entries, exclude_tnorms, cidx):
    """entries=[(player,stats)...] → (a, b, 사유) 또는 (None, None, 안내문). a/b={'nm','tn','pw','pos'}"""
    cand = []
    for p, s in entries:
        nm = str((p or {}).get('name') or '').strip()
        if not nm: continue
        if str((p or {}).get('puuid') or '').startswith('BOT_'): continue   # 연습봇 제외
        cand.append({'nm': nm, 'tn': tnorm(nm), 'pw': _captain_power(p, s),
                     'pos': _captain_main_pos(p, cidx), 'tier': tier_of(nm) or ''})
    if len(cand) < 4:
        return None, None, f"방 인원이 부족해요({len(cand)}명) — 4명부터 뽑을 수 있어요"
    hard = [c for c in cand if c['tn'] not in exclude_tnorms]
    soft = len(hard) < 2      # 직전 팀장을 빼면 2명이 안 남는 극단 상황 — 감점으로 완화(되도록 회피)
    pool = cand if soft else hard
    pairs = []      # (전투력차, 직전팀장 감점, 주포지션 동일, a, b)
    for i in range(len(pool)):
        for j in range(i + 1, len(pool)):
            a, b = pool[i], pool[j]
            gap = abs(a['pw'] - b['pw'])
            pen = 2.5 * ((a['tn'] in exclude_tnorms) + (b['tn'] in exclude_tnorms)) if soft else 0.0
            pairs.append((gap, pen, bool(a['pos']) and a['pos'] == b['pos'], a, b))
    ok = [x for x in pairs if x[0] <= CAPTAIN_GAP_MAX]
    if ok:          # 1차 — 전투력차 상한 안의 짝만 두고, 그 안에서 주포지션 동일 가산(0.6)
        gap, _, same, a, b = min(ok, key=lambda x: x[0] - (0.6 if x[2] else 0.0) + x[1])
        fallback = False
    else:           # 2차 — 비슷한 짝이 하나도 없다: 포지션은 보지 않고 전투력 최근접 두 명
        gap, _, same, a, b = min(pairs, key=lambda x: x[0] + x[1])
        fallback = True
    why = [f"전투력차 {gap:.1f}"]
    if fallback: why.append(f"전투력차 {CAPTAIN_GAP_MAX:g} 이내 짝이 없어 포지션 무시·최근접")
    elif same: why.append(f"주포지션 동일({a['pos']})")
    elif a['pos'] or b['pos']: why.append(f"주포지션 {a['pos'] or '?'}·{b['pos'] or '?'}")
    if exclude_tnorms and not soft: why.append("직전 판 팀장 제외")
    return a, b, " · ".join(why)


def _team_split(entries, cidx, avoid_key=""):
    """⚖ [2026-08-16 사장님 지시] 방 전원 5:5 자동 배분 — (A팀, B팀, 사유, 배분키) 또는 (None,None,안내문,"").
    전력(_captain_power 동일 산식) 합이 팽팽하고 주포지션이 겹치지 않게. 짝수 6명부터 받는다.
    조합 전수 채점(10명 = C(10,5)=252가지, 순간) 후 최적 근처(+0.7)에서 무작위 — '다시 뽑기'마다
    똑같은 답만 나오지 않게 하되, avoid_key(직전 배분)는 피한다."""
    import itertools
    cand = []
    for p, st_ in entries:
        nm = str((p or {}).get('name') or '').strip()
        if not nm: continue
        if str((p or {}).get('puuid') or '').startswith('BOT_'): continue
        cand.append({'nm': nm, 'tn': tnorm(nm), 'pw': _captain_power(p, st_),
                     'pos': _captain_main_pos(p, cidx), 'tier': tier_of(nm) or '',
                     'pu': str((p or {}).get('puuid') or '')})
    n = len(cand)
    if n < 6: return None, None, f"방 인원이 부족해요({n}명) — 6명부터 나눌 수 있어요", ""
    if n % 2: return None, None, f"인원이 홀수({n}명)라 5:5로 나눌 수 없어요", ""
    half = n // 2
    def _dups(team):    # 같은 주포지션이 겹치는 수(미상은 제외) — 0이면 다섯 자리가 다 다르다
        seen = {}
        for c in team:
            if c['pos']: seen[c['pos']] = seen.get(c['pos'], 0) + 1
        return sum(v - 1 for v in seen.values() if v > 1)
    # 👑 [2026-08-18 사장님 지시] 최상위권(0티어·1티어 上中下) 반반 강제 — 짝수면 정확히 반,
    #    홀수면 ±1까지만. '최상위 2+최하위 3 vs 중위 5' 같은 전력합만 맞춘 기형 매치업 차단.
    _TOPT = {"0", "1上", "1中", "1下"}
    top_n = sum(1 for c in cand if c['tier'] in _TOPT)
    _top_ok = ({top_n // 2} if top_n % 2 == 0 else {top_n // 2, top_n // 2 + 1})
    scored = []
    idxs = range(n)
    for combo in itertools.combinations(idxs, half):
        if 0 not in combo: continue                     # 대칭 제거(첫 사람을 A팀에 고정) — 중복 절반 컷
        A = [cand[i] for i in combo]; B = [cand[i] for i in idxs if i not in combo]
        if sum(1 for c in A if c['tier'] in _TOPT) not in _top_ok: continue   # 👑 최상위권 반반
        gap = abs(sum(c['pw'] for c in A) - sum(c['pw'] for c in B))
        sc = gap + 0.8 * (_dups(A) + _dups(B))
        key = ",".join(sorted(c['tn'] for c in A))
        scored.append((sc, gap, A, B, key))
    if not scored:                                      # 안전망 — 이론상 항상 가능하지만 만일을 대비해 규칙 없이 재시도
        for combo in itertools.combinations(idxs, half):
            if 0 not in combo: continue
            A = [cand[i] for i in combo]; B = [cand[i] for i in idxs if i not in combo]
            gap = abs(sum(c['pw'] for c in A) - sum(c['pw'] for c in B))
            scored.append((gap + 0.8 * (_dups(A) + _dups(B)), gap, A, B, ",".join(sorted(c['tn'] for c in A))))
    scored.sort(key=lambda x: x[0])
    best = scored[0][0]
    near = [x for x in scored if x[0] <= best + 0.7 and x[4] != avoid_key] or scored[:1]
    sc, gap, A, B, key = random.choice(near)
    dups = int(round((sc - gap) / 0.8))
    why = f"전투력차 {gap:.1f}" + (f" · 주포지션 겹침 {dups}건" if dups else " · 주포지션 전원 분산")
    if top_n >= 2:
        _ta = sum(1 for c in A if c['tier'] in _TOPT)
        why += f" · 최상위권 {top_n}명 {_ta}:{top_n - _ta} 배분"
    return A, B, why, key


# ===== ⚖️ [2026-10-03 사장님 승인 P-12] 대기실 '전력 차' 한 줄 + 1:1 맞바꾸기 제안 =====
#   10명이 찼을 때 분석기 창 안에 한 줄만(대기실 채팅 전송 없음). 산식은 새로 만들지 않는다 —
#   개인 전력 = _captain_power(=_unified_power_one), 예상 승률 = 50 + 전력차×4 (15~85, 게임 시작 화면과 동일).
#   개인 점수는 어디에도 표시하지 않고 팀 합·승률만 보인다. 설정 'lobby_balance'(기본 켬)로 끈다.
LOBBY_BALANCE_SWAP_MIN = 1.5     # 전력차가 이 이상일 때만 맞바꾸기 제안
LOBBY_BALANCE_EVEN_MAX = 1.0     # 전력차가 이 이하면 '팽팽해요'
_LB_POS_KO = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "MID": "미드", "BOTTOM": "원딜", "ADC": "원딜",
              "UTILITY": "서폿", "SUPPORT": "서폿"}

def _lobby_wr_from_diff(diff):
    """블루 예상 승률(%) — 게임 시작 화면(blue_win_rate)과 같은 식. diff = 블루 전력합 − 레드 전력합."""
    return max(15, min(85, int(50 + diff * 4 + 0.5)))

def _lb_pos_label(pos):
    pos = str(pos or '').strip()
    return _LB_POS_KO.get(pos.upper(), pos if pos in ("탑", "정글", "미드", "원딜", "서폿") else "")

def _lobby_balance_eval(blue, red):
    """blue/red = [{'nm','pw','pos'}...] → None(10명 아님·중복·빈 이름) 또는
       {'bw','rw','gap','swap': None|{'b','r','bw','rw','same_pos'}}. 팀 합·승률만 다룬다."""
    if len(blue or []) != 5 or len(red or []) != 5: return None
    names = [tnorm(str(c.get('nm') or '')) for c in list(blue) + list(red)]
    if not all(names) or len(set(names)) != 10: return None
    diff = sum(c['pw'] for c in blue) - sum(c['pw'] for c in red)
    gap = abs(diff); bw = _lobby_wr_from_diff(diff)
    out = {'bw': bw, 'rw': 100 - bw, 'gap': gap, 'swap': None}
    if gap < LOBBY_BALANCE_SWAP_MIN: return out
    best = None
    for b in blue:
        for r in red:
            nd = diff - 2 * (b['pw'] - r['pw'])            # b↔r 맞바꾼 뒤 전력차(부호 포함)
            if abs(nd) >= gap - 1e-9: continue              # 실제로 줄이는 쌍만
            same = bool(b.get('pos')) and b.get('pos') == r.get('pos')
            key = (abs(nd) - (0.5 if same else 0.0), abs(nd), b['nm'], r['nm'])   # 같은 주포지션 우선(0.5 가산), 결정적 타이브레이크
            if best is None or key < best[0]: best = (key, b, r, nd, same)
    if best:
        _, b, r, nd, same = best
        nbw = _lobby_wr_from_diff(nd)
        out['swap'] = {'b': b, 'r': r, 'bw': nbw, 'rw': 100 - nbw, 'same_pos': same}
    return out

def _lobby_balance_lines(ev):
    """_lobby_balance_eval 결과 → 화면에 보일 줄 목록(개인 점수 없음)."""
    if not ev: return []
    if ev['gap'] <= LOBBY_BALANCE_EVEN_MAX: return ["⚖️ 팽팽해요 👍"]
    lines = [f"⚖️ 예상 승률 블루 {ev['bw']}% : 레드 {ev['rw']}% · 전력차 {ev['gap']:.1f}"]
    sw = ev.get('swap')
    if sw:
        def _t(c, side):
            pl = _lb_pos_label(c.get('pos'))
            return f"{str(c['nm']).split('#')[0].strip()}({side}" + (f"·{pl}" if pl else "") + ")"
        lines.append(f"🔄 {_t(sw['b'], '블루')} ↔ {_t(sw['r'], '레드')} 바꾸면 {sw['bw']}% : {sw['rw']}%")
    return lines

def _lobby_balance_cands(entries, cidx):
    """gui_data 의 (player, stats) 목록 → _lobby_balance_eval 입력."""
    out = []
    for p, st_ in entries:
        nm = str((p or {}).get('name') or '').strip()
        out.append({'nm': nm, 'pw': _captain_power(p, st_), 'pos': _captain_main_pos(p, cidx)})
    return out

def _lobby_balance_text(blue_entries, red_entries, cidx=None):
    """대기실 한 줄 문구(여러 줄이면 줄바꿈). 10명이 아니면 빈 문자열."""
    try:
        ev = _lobby_balance_eval(_lobby_balance_cands(blue_entries, cidx), _lobby_balance_cands(red_entries, cidx))
        return "\n".join(_lobby_balance_lines(ev))
    except Exception: return ""

_PRE_WR = [None, 0.0]    # [시작 전 블루 예상 승률, 기록 시각] — 10명이 찬 화면에서 마지막으로 본 값(결과 리포트용)

def _pre_game_report_line(pre_bw, win_team_id):
    """결과 리포트 한 줄 — '시작 전 예상 44:56 → 레드 승'. 승리팀 모르면 빈 문자열."""
    if pre_bw is None or win_team_id not in (100, 200): return ""
    try: bw = int(pre_bw)
    except (TypeError, ValueError): return ""
    return f"⚖️ 시작 전 예상 {bw}:{100 - bw} → {'블루' if win_team_id == 100 else '레드'} 승"


def _pos_recommend(A, B, idx):
    """🎯 [2026-08-18 사장님 지시] 5:5 배분 뒤 팀별 포지션 추천 — 배치 조율 시간 단축용.
       팀별 5×5 전수(120가지 순열)로 [그 포지션 실측 승률(수축 K=8·판수 가중) + 선언 주/부포지션
       보너스 + 실측 최다 포지션 보너스]가 최대인 배치를 먼저 구하고(=양팀 예상 라인),
       그 예상 상대를 기준으로 맞상대 상대전적(반대팀으로 만난 판, 5판↑) 보정을 더해 재최적화.
       결과는 각 팀원 딕트에 c['rec'](한글 포지션)로 심는다. 실패해도 조용히 생략(추천은 곁가지)."""
    try:
        import itertools
        POS5 = ("탑", "정글", "미드", "원딜", "서폿")
        bp = (idx or {}).get("by_pu") or {}
        h2h = (idx or {}).get("h2h") or {}
        def comp(c, q):
            e = bp.get(c.get('pu')) or {}
            n = (e.get("pos") or {}).get(q, 0)
            w = (e.get("posw") or {}).get(q, 0)
            sc = (((w + 4.0) / (n + 8.0)) - 0.5) * 100 * min(1.0, n / 10.0) if n else 0.0
            mp, sp = POSITION_OF.get(tnorm(get_main_name(c['nm']) or c['nm']), ("", ""))
            if q == mp: sc += 6.0                              # 선언 주포지션
            elif sp and (sp == "ALL" or q in str(sp).split("/")): sc += 3.0   # 선언 부포지션
            if c.get('pos') == q: sc += 2.0                    # 실측 최다 포지션
            if n == 0 and q != mp: sc -= 4.0                   # 무경험 오프롤 회피
            return sc
        def best(team, bonus=None):
            bmax, basg = None, None
            for perm in itertools.permutations(range(5)):
                s = sum(comp(team[i], POS5[perm[i]]) for i in range(5))
                if bonus: s += sum(bonus(team[i], POS5[perm[i]]) for i in range(5))
                if bmax is None or s > bmax: bmax, basg = s, perm
            return {id(team[i]): POS5[basg[i]] for i in range(5)}
        if not A or not B or len(A) != 5 or len(B) != 5: return False
        eA, eB = best(A), best(B)                              # 자체 성적만으로 본 양팀 예상 라인
        def h2h_bonus(enemy_by_pos):
            def f(c, q):
                op = enemy_by_pos.get(q)
                if op is None: return 0.0
                a, b = sorted((c.get('pu') or "", op.get('pu') or ""))
                d = h2h.get((a, b))
                if not d or d[0] < 5: return 0.0               # 표본 5판 미만 무시(관례)
                myw = d[1] if a == (c.get('pu') or "") else d[0] - d[1]
                return max(-8.0, min(8.0, (myw / d[0] - 0.5) * 100 * 0.3))
            return f
        atq = {eA[id(c)]: c for c in A}
        btq = {eB[id(c)]: c for c in B}
        fA = best(A, h2h_bonus(btq))
        fB = best(B, h2h_bonus(atq))
        for c in A: c['rec'] = fA[id(c)]
        for c in B: c['rec'] = fB[id(c)]
        return True
    except Exception as e:
        print(f"[팀추천] 포지션 추천 생략: {e}", flush=True)
        return False


# ===== 🚫 노밴 감지(v82.41 사장님 지시) — 커스텀 로비 채팅의 '노밴' 선언을 읽어 기록·코치 반영 =====
#   선언 흐름: 진행자 "노밴" → (3333/2222 준비신호) → 각 팀 대표가 챔피언명 선언(초성 "ㅋㅇㄴ"=키아나,
#   축약 "블츠"=블리츠크랭크 등) 또는 거절("없음"/"x"/"ㅌㅌㅌ"/무응답). 감지분은 게임시작 웹훅 기록 + 코치 밴 제외.
_NB_CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
_NB_JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ",
            "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]

def _nb_jamo(s):
    """한글 문자열 → (초성열, 자음열[초성+종성]). 비한글 문자는 그대로 통과."""
    cho, full = [], []
    for ch in s:
        o = ord(ch) - 0xAC00
        if 0 <= o < 11172:
            c = _NB_CHO[o // 588]
            cho.append(c); full.append(c)
            j = _NB_JONG[o % 28]
            if j: full.append(j)
        else:
            cho.append(ch); full.append(ch)
    return "".join(cho), "".join(full)

# 자주 쓰는 축약 별칭(퍼지 매칭이 못 잡거나 모호한 것만 — 나머지는 접두/부분수열/초성이 커버)
_NB_ALIAS = {"블츠": "블리츠크랭크", "블크": "블리츠크랭크", "트페": "트위스티드 페이트", "미포": "미스 포츈",
             "아우솔": "아우렐리온 솔", "문도": "문도 박사", "케틀": "케이틀린", "그브": "그레이브즈",
             "마이": "마스터 이", "트타": "트리스타나", "하이머": "하이머딩거", "노틸": "노틸러스",
             "럼블이": "럼블", "쓰레기": "쓰레쉬"}
# 노밴 안 함 선언 패턴 — 챔피언으로 오인하면 안 됨
_NB_DECLINE = None   # 지연 컴파일(re 임포트 위치 무관)

def resolve_champ_decl(txt, champs, played=None):
    """채팅 선언 → 챔피언 한글명(없으면 None).
       우선순위: 완전일치 > 별칭 > 초성열 일치 > 자음열(종성 포함) 일치 > 접두 > 음절 부분수열.
       동률이면 '선언자가 실제로 해본 챔프' 우선(ㅋㅇㄴ: 키아나 vs 케인 같은 충돌 해소), 최후엔 짧은 이름."""
    global _NB_DECLINE
    if _NB_DECLINE is None:
        _NB_DECLINE = re.compile(r"^(없음|없어요?|없다|노|no|pass|패스|[xX.~!?]+|[ㅌ]+|ㄴㄴ+|ㄴㅇ)$", re.I)
    t = "".join(str(txt or "").split()).strip(".!?~;:")
    if not t or len(t) > 12: return None
    if _NB_DECLINE.match(t): return None
    if len(set(t)) == 1 and len(t) >= 2 and t[0] in "ㅋㅎㅠㅜzZ": return None   # ㅋㅋㅋ/ㅎㅎ 웃음
    norm = {c: "".join(str(c).split()) for c in champs if c}
    low = t.lower()
    for c, n in norm.items():
        if low == n.lower(): return c
    a = _NB_ALIAS.get(t)
    if a:
        an = "".join(a.split())
        for c, n in norm.items():
            if n == an: return c
    def _pick(cands):
        if not cands: return None
        if len(cands) == 1: return cands[0]
        pl = played or set()
        hit = [c for c in cands if c in pl]
        if len(hit) == 1: return hit[0]
        if hit: cands = hit
        return sorted(cands, key=lambda c: len(norm[c]))[0]
    if re.fullmatch(r"[ㄱ-ㅎ]{2,}", t):
        r = _pick([c for c, n in norm.items() if _nb_jamo(n)[0] == t])       # ①초성열(사람들이 주로 치는 형태)
        if r: return r
        return _pick([c for c, n in norm.items() if _nb_jamo(n)[1] == t])    # ②종성 포함 자음열
    if len(t) >= 2:
        pref = _pick([c for c, n in norm.items() if n.startswith(t)])
        if pref: return pref
        def _subseq(small, big):
            it = iter(big)
            return all(ch in it for ch in small)
        return _pick([c for c, n in norm.items() if _subseq(t, n)])
    return None

# ===== 🧹 [2026-10-04] 같은 판 통째 중복 기록 사후 정리 (check-then-act 경합 보완) =====
#   append 직전 col_values 재확인과 append 사이엔 잠금이 없어, 동시에 돌던 두 분석기가 둘 다 0을 보고 각자 10줄을 쓰면
#   한 판이 20줄이 된다(#8401542555 등). 쓴 직후 시트를 다시 읽어, '내 블록보다 앞에 같은 판의 완전한 블록이 이미 있으면'
#   내 블록만 지운다. 판단은 행 번호 — 가장 앞선 블록은 앞선 블록이 없으니 절대 안 지워서 양쪽 삭제(무기록)가 불가능.
#   확신이 없으면(읽기 실패·시그니처 불일치·행 밀림) 지우지 않고 로그만(중복 보존 > 무기록).
def _dup_block_start(append_resp):
    """gspread append_rows 응답의 updatedRange('시트!A5:Z14')에서 시작 행 번호. 못 읽으면 0."""
    try:
        rng = str(((append_resp or {}).get("updates") or {}).get("updatedRange") or (append_resp or {}).get("updatedRange") or "")
        m = re.search(r"!\$?[A-Za-z]+\$?(\d+)", rng)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def _dup_cleanup_after_append(sheet, gid_col, name_col, game_id, my_names, append_resp, sleep=None, log=print):
    """gid_col·name_col = 1-기반 열 번호. my_names = 내가 쓴 줄의 소환사명 목록(길이 n).
    반환 'none'(정상) | 'deleted'(내 블록 삭제) | 'held'(중복 의심이나 보존). 예외는 밖으로 안 던진다."""
    sleep = sleep or time.sleep
    n = len(my_names)
    tag = f"[중복정리] #{game_id}"
    try:
        start = _dup_block_start(append_resp)
        if n < 1 or start < 1:
            log(f"{tag} 보류 — 내 블록 시작 행을 알 수 없음(append 응답 없음) — 정리 생략"); return 'held'
        sig = sorted(str(x).strip() for x in my_names)

        def _read():
            g = sheet.col_values(gid_col); nm = sheet.col_values(name_col)
            return g, nm
        def _cell(col, i):   # i = 1-기반 행
            return str(col[i - 1]).strip() if 0 < i <= len(col) else ""
        g = nm = None
        # 🩹 [2026-11-07 A-43 재발] 읽기 재시도를 2회 → 5회(1·2·4·8·15초 + 지터)로. 게임 시작·종료 직후엔 여러 분석기가 같은 서비스 계정으로 시트를 읽어
        #   429(분당 쿼터)가 몰리는데, 읽기가 두 번 실패하면 정리를 접고 중복이 남았다(참가자 분석기 전원이 최신 83.62 였는데도 20행이 남은 #8447600212).
        _delays = (1.0, 2.0, 4.0, 8.0, 15.0)
        for _t, _d in enumerate(_delays):
            sleep(_d + (random.uniform(0, 0.8) if _t else 0))   # 시트 반영 지연 대기 + 분석기끼리 시차
            try:
                g, nm = _read(); break
            except Exception as e:
                log(f"{tag} 읽기 실패({type(e).__name__}) — {'재시도' if _t < len(_delays) - 1 else '정리 생략'}")
        if g is None:
            return 'held'
        pos = [i + 1 for i, v in enumerate(g) if str(v).strip() == str(game_id)]
        if len(pos) <= n:
            return 'none'                     # 내 블록뿐 — 정상
        mine = list(range(start, start + n))
        if not all(_cell(g, r) == str(game_id) for r in mine) or sorted(_cell(nm, r) for r in mine) != sig:
            log(f"{tag} 보류 — 같은 판 {len(pos)}줄이나 행 {start}~{start + n - 1} 이 내 블록과 안 맞음(행 밀림/시그니처 불일치) — 삭제 안 함"); return 'held'
        earlier = [p for p in pos if p < start]
        if len(earlier) < n:
            log(f"{tag} 유지 — 같은 판 {len(pos)}줄, 내 블록(행 {start})이 가장 앞섬 → 뒤쪽 사본이 지울 몫"); return 'none'
        first = earlier[:n]
        if first[-1] - first[0] != n - 1 or sorted(_cell(nm, r) for r in first) != sig:
            log(f"{tag} 보류 — 앞선 줄 {earlier[:3]}…이 완전한 같은 블록이 아님 — 삭제 안 함"); return 'held'
        # 삭제 직전 재확인(행 밀림 방지) — 내 블록이 그대로 같은 자리에 있고 앞선 블록도 아직 있을 때만
        try:
            g2, nm2 = _read()
        except Exception as e:
            log(f"{tag} 보류 — 삭제 직전 재확인 실패({type(e).__name__}) — 삭제 안 함"); return 'held'
        if (not all(_cell(g2, r) == str(game_id) for r in mine) or sorted(_cell(nm2, r) for r in mine) != sig
                or not all(_cell(g2, r) == str(game_id) for r in first) or sorted(_cell(nm2, r) for r in first) != sig):
            log(f"{tag} 보류 — 삭제 직전 재확인에서 행이 바뀜 — 삭제 안 함"); return 'held'
        sheet.delete_rows(start, start + n - 1)
        log(f"{tag} 중복 {n}줄 삭제(행 {start}~{start + n - 1}) — 앞선 사본(행 {first[0]}~{first[-1]}) 남김")
        return 'deleted'
    except Exception as e:
        log(f"{tag} 실패 {type(e).__name__}: {e} — 삭제 안 함")
        return 'held'


def _dup_cleanup_later(sheet, gid_col, name_col, game_id, my_names, append_resp, first_result, delays=(60.0, 180.0), sleep=None, log=print):
    """🩹 [A-43 재발] 첫 사후 정리가 'held'(읽기 실패·행 불일치 보류)로 끝났으면, 쿼터가 가라앉은 뒤 한 번 더 시도한다(별도 스레드). 'none'·'deleted' 면 아무것도 안 한다.
    같은 판단 규칙(내 블록만 · 삭제 직전 재확인)을 그대로 쓰므로 늦게 돌아도 행이 밀렸으면 지우지 않고 로그만 남긴다. 돌려주는 값 = 시작한 스레드(시험용) 또는 None."""
    if first_result != 'held': return None
    sleep = sleep or time.sleep
    def _run():
        for d in delays:
            try:
                sleep(d + random.uniform(0, 5))
                res = _dup_cleanup_after_append(sheet, gid_col, name_col, game_id, my_names, append_resp, sleep=sleep, log=log)
            except Exception as e:
                log(f"[중복정리] #{game_id} 재시도 예외 {type(e).__name__}: {e}"); return
            if res != 'held': return
        log(f"[중복정리] #{game_id} 재시도 끝 — 여전히 보류(중복이 남았을 수 있음 · dedupe-games 로 정리)")
    t = threading.Thread(target=_run, daemon=True, name=f"dup-cleanup-{game_id}")
    t.start(); return t


# ===== 🔒 [2026-11-08 A-43 세 번째] 쓰기 전 「선점(claim)」 — 읽고-지우기 사후 정리가 못 막는 동시 기록을 쓰기 전에 막는다 =====
#   사후 정리(읽고 지우기)는 429 로 읽기가 막히면 영영 못 돈다. 그래서 순서를 뒤집는다: 판 기록 전에 GAME_CLAIM 탭에 「내가 쓴다」는 줄을 먼저 붙이고(append 는
#   시트가 한 줄씩 순서대로 처리한다 = 줄 번호가 곧 선착순), 다시 읽어 그 판의 **첫 줄이 내 것일 때만** 10줄을 쓴다. 두 대가 동시에 붙여도 첫 줄은 하나라서 승자는 정확히 한 명.
#   승자가 쓰다 죽는 경우를 위해 선점은 CLAIM_TTL(150초)이 지나면 무효 — 다음 순번 키(…|1)로 다른 분석기가 다시 선점해 쓴다. 확인 자체가 실패하면 None(호출부가 잠깐 보류하다 우회).
CLAIM_TAB = "GAME_CLAIM"
CLAIM_TTL = 150.0
CLAIM_MAX_ATTEMPT = 4
_claim_logged = set()      # 같은 판에 대해 로그를 한 번만
_claim_skip = {}           # 판 → 이 시각까지는 선점을 다시 시도하지 않는다(졌거나 확인 실패 직후)

def _claim_ws(ss):
    try: return ss.worksheet(CLAIM_TAB)
    except Exception:
        try:
            ws = ss.add_worksheet(title=CLAIM_TAB, rows="1000", cols="3")
            try: ws.update(values=[["키", "누가", "시각"]], range_name="A1")
            except Exception: pass
            return ws
        except Exception:
            return ss.worksheet(CLAIM_TAB)      # 동시에 다른 분석기가 먼저 만들었으면 그걸 쓴다

def _claim_game(ss, tab_name, game_id, who, now=None, ws=None):
    """(결과, 이유). 결과: True = 내가 쓴다 · False = 남이 쓰는 중/썼다 · None = 확인 실패(시트 읽기·쓰기 오류 등)."""
    now = time.time() if now is None else float(now)
    try:
        ws = ws or _claim_ws(ss)
        rows = ws.get_all_values()
        for k in range(CLAIM_MAX_ATTEMPT):
            key = f"{tab_name}|{game_id}|{k}"
            hits = [r for r in rows if r and str(r[0]).strip() == key]
            if hits:
                first = hits[0]; mine = len(first) > 1 and str(first[1]) == who
                try: t = float(first[2]) if len(first) > 2 else 0.0
                except Exception: t = 0.0
                if now - t < CLAIM_TTL:       # 아직 유효한 선점 — 내 것이면 계속, 남의 것이면 양보
                    return (True, "재진입(내 선점)") if mine else (False, f"선점됨({str(first[1])[:8] if len(first) > 1 else '?'})")
                # 시간이 지난(못 쓴) 선점 — 다음 순번 키를 보고, 아무도 이어받지 않았으면 내 것은 그대로 쓴다
                nxt = f"{tab_name}|{game_id}|{k + 1}"
                if mine and not any(r and str(r[0]).strip() == nxt for r in rows): return True, "재진입(내 선점·만료 전 이어받은 사람 없음)"
                continue                       # 다음 순번 키로
            ws.append_rows([[key, who, str(int(now))]], value_input_option="RAW")
            rows = ws.get_all_values()
            hits = [r for r in rows if r and str(r[0]).strip() == key]
            if hits and len(hits[0]) > 1 and str(hits[0][1]) == who: return True, "선점"
            return False, "경합에서 짐"
        return False, "시도 한도"
    except Exception as e:
        return None, f"{type(e).__name__}"

def _claim_who(puuid=""):
    """선점 줄에 적는 「누가」 — 내 PUUID 앞부분 + 프로세스 번호(같은 사람이 분석기를 두 번 켜도 구분)."""
    return f"{(str(puuid or 'x').strip().lower())[:12]}:{os.getpid()}"

def _noban_sheet_push(game_id, date_str):
    """🚫 감지된 노밴 선언을 NOBAN 탭에 적재(웹 노밴률·게임 상세 표시용). 기록 append 승자만 호출(중복 방지).
       1회 시도 원칙(쿼터 보호 — v81.72 교훈), 실패는 무해(디코 리포트에는 어차피 남음)."""
    try:
        if not _NOBAN.get("decls") or global_spreadsheet is None: return
        try:
            ws = global_spreadsheet.worksheet("NOBAN")
        except Exception:
            ws = global_spreadsheet.add_worksheet(title="NOBAN", rows="1000", cols="3")
            ws.update(values=[["게임ID", "날짜", "챔피언"]], range_name="A1")
        ws.append_rows([[str(game_id), date_str, c] for c in _NOBAN["decls"]])
        print(f"[noban] NOBAN 탭 적재 — {len(_NOBAN['decls'])}건 (게임 {game_id})", flush=True)
    except Exception as e:
        print(f"[noban] 시트 적재 실패(무시): {e}", flush=True)

_NOBAN = {"decls": [], "trig": False, "conv": None, "seen": set(), "names": {}, "last": 0.0, "r1": False, "r2": False}
# 🚫 [v83.94 → v83.95] 노밴 챔프를 밴 추천에서 빼는 밴 페이즈. [2026-12-02 사장님] "1페이즈까지만 밴해"
#   클랜 룰: 노밴은 **1페이즈 밴만 참는** 약속이다 — 2페이즈에는 밴할 수 있으니 추천에 그대로 올린다.
#   그래서 후보 제외·프롬프트 금지·응답 후처리 모두 1페이즈에만 걸린다(_noban_ban_excluded 참고).
_NOBAN_BAN_PHASES = (1,)
# 🔚 막판자 조사(같은 로비 채팅 의식) — 진행자 "막판(조사)" → 카운트다운(3/2/1) 중 '.'(오타 ',' 포함) 타이핑 = 막판 선언
#    [2026-11-27] ① 개시는 명시적 표현만('막판'이 든 잡담 오발동 방지) ② 취소/안함/한판더 = 그 사람만 번복
#                 ③ 새 로비(cid 변경)·조사 종료 뒤엔 상태 초기화 ④ 게임 진입 순간 봇에 알림(_makpan_notify_start)
_MAKPAN = {"decls": [], "trig": False, "sent": 0}
_MKP_OPEN_EXACT = ("막판", "막판!", "막판.", "막판?", "막판조사", "막판조사!", "막판조사.", "막판시작")
_MKP_WITHDRAW_WORDS = ("취소", "안함", "안 함", "더함", "한판더", "한판 더", "빼줘", "뺄게", "막판아님")


def _makpan_open(nb):
    """조사 개시 표현인가 — 띄어쓰기 제거본(nb) 기준. '막판각'·'막판이네' 같은 잡담은 열지 않는다."""
    if nb in _MKP_OPEN_EXACT: return True
    if nb.startswith("막판("): return True          # '막판(조사)' 표기
    return "막판조사" in nb


def _makpan_withdraw(nb):
    """번복(이번 판 안 함·한 판 더) — 선언한 본인만 목록에서 뺀다."""
    return any(w.replace(" ", "") in nb for w in _MKP_WITHDRAW_WORDS)


def _makpan_scan(body, nb, who):
    """로비 채팅 한 줄 반영. 반환 ''(무관) | open | declare | dup | withdraw | withdraw_miss | end.
       호출부는 반환값이 비어있지 않으면 그 줄을 노밴 선언으로 더 보지 않는다(기존 continue 와 동일)."""
    if _makpan_open(nb):
        _MAKPAN["trig"] = True; _MAKPAN["decls"] = []
        return "open"
    if not _MAKPAN["trig"]: return ""
    if _makpan_withdraw(nb):
        if who and who in _MAKPAN["decls"]:
            _MAKPAN["decls"].remove(who); return "withdraw"
        return "withdraw_miss"
    if re.fullmatch(r"[.,·]+", nb):                   # '.' 선언(오타 ',' 포함)
        if who and who not in _MAKPAN["decls"]:
            _MAKPAN["decls"].append(who); return "declare"
        return "dup"
    if re.fullmatch(r"\d+명", nb):                    # 'N명' 집계 → 조사 종료
        _MAKPAN["trig"] = False
        return "end"
    return ""


def _makpan_payload(now=None):
    """게임 시작 시점의 막판 선언 → 봇(DATA) 마커. 선언이 없으면 ''.
       h 는 '이름들 + 20분 버킷' → 여러 분석기 인스턴스가 동시에 쏴도 같은 값(봇이 1회만 표시), 다음 판은 다른 값."""
    names = [str(x).strip() for x in (_MAKPAN.get("decls") or []) if str(x).strip()]
    if not names: return ""
    bucket = int(float(now or time.time()) // 1200)
    h = hashlib.md5(("|".join(sorted(names)) + "|" + str(bucket)).encode()).hexdigest()[:12]
    return ("🔚 [막판알림] h=" + h + " n=" + str(len(names)) + chr(10) + "막판: " + ", ".join(names))


def _makpan_notify_start():
    """🎬 인게임 진입 순간 봇에 막판 알림 — 봇이 #인원호출에 요약+[대기자 호출] 버튼을 띄운다.
       게임당 1회(20분 버킷) · 분석기당 1회. 실패는 무해(다음 판에 다시)."""
    try:
        p = _makpan_payload()
        if not p: return
        bucket = int(time.time() // 1200)
        if _MAKPAN.get("sent") == bucket: return
        _MAKPAN["sent"] = bucket
        url = DATA_WEBHOOK_URL if (DATA_WEBHOOK_URL and not str(DATA_WEBHOOK_URL).startswith("여기에")) else RESULT_WEBHOOK_URL
        if not url or str(url).startswith("여기에") or _OUTDATED: return
        def _send():
            for _ in range(2):
                try:
                    if requests.post(url, json={"content": p}, timeout=5).status_code < 400: return
                except Exception: pass
                time.sleep(2)
        threading.Thread(target=_send, daemon=True).start()
        print(f"[makpan] 게임 시작 알림 — {len(_MAKPAN['decls'])}명: {', '.join(_MAKPAN['decls'])}", flush=True)
    except Exception as e:
        print(f"[makpan] 시작 알림 실패(무시): {e}", flush=True)

# 📋 [2026-08-19 사장님 지시] 수동 내전기록 백업 릴레이 — 팀뽑 의식은 로비 채팅에 "블루 …"/"레드 …" 줄을
#    갱신해 가며 진행되고, 마지막 5:5 완성본을 사람이 기록 채널에 복붙해 왔다. 그 완성본(양쪽 5명 전원
#    로스터 대조 성공)을 감지해 DATA 채널로 쏘면, 봇이 중복 제거 후 수동기록 채널에 원문 그대로 게시한다.
#    감지는 로비의 어느 분석기든 가능(호스트 전용 아님) — 중복 발송 차단은 봇 쪽 해시 dedup 담당.
_RREC = {"lines": [], "sent": set(), "noticed": False, "notice_due": 0.0, "gap": "", "diag": 0.0}

def _rr_reset():
    _RREC.update({"lines": [], "sent": set(), "noticed": False, "notice_due": 0.0, "gap": "", "diag": 0.0})

def _rr_lobby():
    """로비 참가자 → {정규화닉: 원본닉}. 2글자 미만은 오탐이 커서 제외."""
    out = {}
    for v in (_NOBAN.get("names") or {}).values():
        k = tnorm(v)
        if k and len(k) >= 2: out[k] = v
    return out

def _rr_hits(body, lobby):
    """메시지에 등장하는 참가자 집합. 양식(블루:/레드:/쉼표/줄바꿈)을 전혀 보지 않고
       '이름이 들어 있는가'만 본다 — 사람마다 적는 방식이 다르기 때문(2026-08-19 사장님 지시)."""
    s = tnorm(body)
    if not s: return frozenset()
    return frozenset(k for k in lobby if k in s)

def _rr_pool():
    """이름 매칭 풀 = 로비 참가자 + 클랜 로스터.
       [2026-08-19] 참가자 목록(LCU participants)이 비거나 일부만 읽히는 경우가 있어
       로비 인원만으로 게이트를 걸면 통째로 무음이 됐다 — 로스터로도 이름을 알아본다."""
    pool = dict(_rr_lobby())
    try:
        for k in TIER_OF.keys():
            if k and len(k) >= 2: pool.setdefault(k, k)
    except Exception: pass
    return pool

def _rr_scan(body, lobby=None):
    b = (body or "").strip()
    if not b: return
    if "자동발송 완료" in b or "내전기록 올림" in b: _RREC["noticed"] = True; return   # 다른 분석기가 이미 안내함
    if lobby is None: lobby = _rr_pool()
    hit = _rr_hits(b, lobby)
    if len(hit) < 3: return                         # 3명 미만은 명단으로 보지 않는다(잡담 배제)
    L = _RREC["lines"]
    for i, e in enumerate(L):                       # 같은 사람 조합을 다시 적으면 최신본으로 갱신
        if e[1] == hit: L[i] = (b, hit); break
    else:
        L.append((b, hit))
    del L[:-8]                                      # 최근 8건만 유지

def _rr_pair(lobby, roster=None):
    """최근 명단 후보들에서 '서로 겹치지 않는 두 팀'을 찾는다.
       마지막 1명이 유찰로 채팅에 안 적히는 경우가 있어(사장님 팀뽑 규칙) 9명도 인정하고,
       로비 참가자 중 빠진 한 명을 인원이 적은 팀에 채운다."""
    L = _RREC["lines"]
    for i in range(len(L) - 1, -1, -1):
        a_txt, a = L[i]
        if not (4 <= len(a) <= 6): continue
        for j in range(i - 1, -1, -1):
            b_txt, b = L[j]
            if not (4 <= len(b) <= 6): continue
            if a & b: continue                      # 같은 사람이 양팀에 있으면 명단이 아니다
            tot = len(a) + len(b)
            if tot < 9: continue
            A, B = set(a), set(b)
            if tot == 9:                            # 유찰 1명 자동 배정(로비 인원이 10명일 때만 신뢰)
                _lob = roster if roster else lobby
                if len(_lob) != 10: continue
                rest = set(_lob) - A - B
                if len(rest) != 1: continue
                (A if len(A) < len(B) else B).add(rest.pop())
            if len(A) != 5 or len(B) != 5: continue
            # 표기에 팀색이 있으면 살리고, 없으면 먼저 적힌 쪽을 블루로 둔다
            def _side(t):
                z = t.replace(" ", "").lower()
                if any(w in z for w in ("블루", "blue", "1팀", "1team")): return "B"
                if any(w in z for w in ("레드", "red", "2팀", "2team")): return "R"
                return ""
            sa, sb = _side(a_txt), _side(b_txt)
            # a=최근 적힌 명단, b=그 앞. 팀색 표기가 있으면 그대로, 없으면 '먼저 적은 쪽'을 블루로.
            if sa == "B" or sb == "R":
                return (A, B, a_txt, b_txt)
            return (B, A, b_txt, a_txt)
    return None

def _rr_gap_text(b, r):
    """⚖ 5:5 완성 명단의 전력차·예상승률 — 팀뽑선정과 같은 공용 산식(내부티어+내전 통산승률)."""
    try:
        rec = {}
        for e in ((_clan_index() or {}).get("by_pu") or {}).values():
            k = tnorm(e.get("name") or "")
            if k and e.get("g", 0) > rec.get(k, (0, 0))[0]:   # 동명 복수 계정은 판수 많은 쪽 대표
                rec[k] = (e["g"], e["w"])
        def one(k):
            g, w = rec.get(k, (0, 0))
            return _unified_power_one(k, {"games": g, "overall_wr": (w / g if g else 0.5)})
        pa, pb = sum(one(x) for x in b), sum(one(x) for x in r)
        bw = max(15, min(85, int(50 + (pa - pb) * 4 + 0.5)))
        return f" · ⚖ 전투력차 {abs(pa - pb):.1f} (예상 블루 {bw}% : 레드 {100 - bw}%)"
    except Exception:
        return ""

def _rr_try_send(headers=None, base_url=None, cid=None):
    try:
        if _OUTDATED: return
        # 🗣 예약된 로비 채팅 안내 처리 — 지터가 지났고 아직 아무도 안내하지 않았으면 내가 올린다.
        #    (여러 분석기 동시 감지 대비: 닉 기반 지터 0.5~5.9s + 매 틱 채팅 재확인으로 선착 1명만 발화)
        if (_RREC["notice_due"] and time.time() >= _RREC["notice_due"] and not _RREC["noticed"]
                and headers and base_url and cid):
            _RREC["notice_due"] = 0.0; _RREC["noticed"] = True
            try:
                _msg = ("📋 내전기록 올림" + str(_RREC.get("gap") or ""))
                requests.post(str(base_url) + "/lol-chat/v1/conversations/" + str(cid) + "/messages",
                              headers=headers, data=json.dumps({"body": _msg}),
                              verify=False, timeout=3)
                print("[기록릴레이] 로비 채팅 안내 발화: " + _msg, flush=True)
            except Exception: pass
        elif _RREC["notice_due"] and _RREC["noticed"]:
            _RREC["notice_due"] = 0.0                    # 남이 먼저 안내함 — 예약 취소
        # 📋 [2026-12-13] 내전진행이 도는 동안엔 그쪽 결과가 기록 후보다 — 채팅 명단 감지는 쉰다.
        try:
            import lobby_draft as _ld
            _cr = _ld.current_runner()
            if _cr is not None and _cr.alive():
                return
        except Exception: pass
        lobby = _rr_lobby()          # 실제 로비 참가자(유찰 보충·표기 복원용)
        pool = _rr_pool()            # 이름 인식 풀(참가자 + 클랜 로스터)
        pair = _rr_pair(pool, lobby)
        if not pair:
            # 🔎 왜 아직인지 남긴다(30초 1회) — 실전 미발동 추적용
            try:
                if time.time() - _RREC.get("diag", 0) > 60:
                    _RREC["diag"] = time.time()
                    _sz = (" / ".join(f"{len(h)}명:'{t[:34]}'" for t, h in _RREC["lines"][-3:])
                           if _RREC["lines"] else "없음(명단으로 보이는 채팅이 아직 없음)")
                    print(f"[기록릴레이] 대기 | 로비참가자 {len(lobby)}명 · 인식풀 {len(pool)}명 · 후보 {_sz}", flush=True)
            except Exception: pass
            return
        b, r, b_txt, r_txt = pair
        h = hashlib.md5(("|".join(sorted(set(b) | set(r)))).encode()).hexdigest()[:10]
        if h in _RREC["sent"]: return                    # 이 인스턴스는 같은 매치업 1회만
        _RREC["sent"].add(h)
        if h in _REC_PEND["sent"]: return
        # [2026-12-07 사장님 지시] 닉 띄어쓰기는 지우고('맛동산장인 유미' → '맛동산장인유미'), 3번째 줄 '원문'은 싣지 않는다.
        _nm = lambda k: "".join(str(lobby.get(k) or pool.get(k) or k).split("#")[0].split())
        txt = ("블루 : " + " ".join(_nm(x) for x in sorted(b)) + "\n"
               + "레드 : " + " ".join(_nm(x) for x in sorted(r)))
        # 📋 [2026-12-13 사장님 지시] 자동 발송하지 않는다 — '올리기 대기'에 넣고 진행자가 내전진행 창에서 누른다.
        _rec_pend_set([_nm(x) for x in sorted(b)], [_nm(x) for x in sorted(r)], txt, h, "")
        print(f"[기록릴레이] 5:5 성립 → 올리기 대기 (h={h}) 블루 {sorted(b)} 레드 {sorted(r)}", flush=True)
    except Exception as e:
        print(f"[기록릴레이] 예외: {e}", flush=True)

def _noban_reset():
    _NOBAN.update({"decls": [], "trig": False, "conv": None, "seen": set(), "names": {}, "r1": False, "r2": False})
    _MAKPAN.update({"decls": [], "trig": False, "sent": 0})
    _rr_reset()

def _nb_played(who):
    try:
        return {r[0] for r in (_my_champ_pool(who) or [])}   # 🧬 최근성 가중치 열이 붙어도 읽히게
    except Exception:
        return set()

def noban_tick(headers, base_url, phase):
    """Lobby/ChampSelect에서 2초 간격으로 커스텀 로비 채팅을 읽어 노밴 선언 수집(히스토리 소급이라 순간 놓침 없음)."""
    try:
        # 📋 [2026-08-19] 팀뽑 채팅은 로비 밖(게임 중·종료 직후)에도 이어진다 — 여러 팀이 동시에 돌면
        #    내가 이미 게임에 들어가 있는 동안 다음 판 명단이 채팅에 올라온다. 그래서 채팅 스캔은
        #    모든 상태에서 하되, 로비·챔프선택이 아닐 때는 간격을 늘려 부하를 줄인다.
        _idle = phase not in ("Lobby", "ChampSelect", "Matchmaking")
        if _idle:
            # [2026-07-25] 결과 리포트가 선언을 부착하므로 종료 직후엔 유지 — 마지막 로비활동 10분 뒤에만 초기화.
            if phase == "None" and (_NOBAN["decls"] or _NOBAN["trig"] or _MAKPAN["decls"]) \
               and time.time() - _NOBAN.get("ts", 0) > 600:
                _noban_reset()
            if time.time() - _NOBAN.get("last", 0) < 8: return   # 로비 밖에서는 8초 간격으로만
        now = time.time()
        if not _idle and now - _NOBAN["last"] < 2: return   # [v82.41] 로비·챔프선택은 2초 간격
        _NOBAN["last"] = now
        _NOBAN["ts"] = now   # 로비 활동 시각(초기화 유예 기준)
        res = requests.get(str(base_url) + "/lol-chat/v1/conversations", headers=headers, verify=False, timeout=2)
        if res.status_code != 200:
            if now - _NOBAN.get("diag", 0) > 30:
                _NOBAN["diag"] = now; print(f"[noban] conversations HTTP {res.status_code}", flush=True)
            return
        _all = [c for c in (res.json() or []) if isinstance(c, dict)]
        # [v82.42] 타입명('customGame' 등)은 클라 버전에 따라 다를 수 있음 → 대화방 id 패턴으로도 이중 판정
        def _cand(c):
            t = str(c.get("type") or ""); i = str(c.get("id") or "")
            return (t in ("customGame", "lobby", "championSelect")
                    or "sec.pvp.net" in i or "champ-select" in i)
        convs = [c for c in _all if _cand(c)]
        if not convs:
            if now - _NOBAN.get("diag", 0) > 30:   # 진단: 어떤 대화방들이 보이는지 30초마다 1회
                _NOBAN["diag"] = now
                print("[noban] 후보 대화방 없음 — 보이는 대화방: "
                      + (", ".join(f"{c.get('type')}:{str(c.get('id'))[-22:]}" for c in _all[:8]) or "없음"), flush=True)
            return
        conv = sorted(convs, key=lambda c: str(c.get("type")) != "customGame")[0]   # 로비 채팅 우선
        cid = conv.get("id")
        if _NOBAN["conv"] not in (None, cid) and conv.get("type") != "championSelect":
            _noban_reset()                                       # 새 로비 → 이전 판 선언 폐기
        if _NOBAN["conv"] is None or conv.get("type") != "championSelect":
            _NOBAN["conv"] = cid
        try:
            pres = requests.get(str(base_url) + "/lol-chat/v1/conversations/" + str(cid) + "/participants",
                                headers=headers, verify=False, timeout=2)
            if pres.status_code == 200:
                for p in (pres.json() or []):
                    if isinstance(p, dict) and p.get("id"):
                        _NOBAN["names"][str(p["id"])] = str(p.get("gameName") or p.get("name") or "")
        except Exception: pass
        mres = requests.get(str(base_url) + "/lol-chat/v1/conversations/" + str(cid) + "/messages",
                            headers=headers, verify=False, timeout=2)
        if mres.status_code != 200:
            if now - _NOBAN.get("diag", 0) > 30:
                _NOBAN["diag"] = now; print(f"[noban] messages HTTP {mres.status_code} (conv {str(cid)[-22:]})", flush=True)
            return
        # [v82.42] 챔프맵이 비어도 트리거·막판조사는 동작해야 함 — 챔피언 해석 단계에서만 스킵
        champs = [v.get("kor") for v in global_champ_map.values() if isinstance(v, dict) and v.get("kor")]
        for m in (mres.json() or []):
            if not isinstance(m, dict): continue
            mid = str(m.get("id") or "") or (str(m.get("timestamp")) + "|" + str(m.get("fromId")))
            if mid in _NOBAN["seen"]: continue
            _NOBAN["seen"].add(mid)
            body = str(m.get("body") or "").strip()
            if not body: continue
            _rr_scan(body)   # 📋 수동기록 백업 릴레이 — 이름 기반 명단 감지(양식 무관)
            nb = body.replace(" ", "")
            who = (_NOBAN["names"].get(str(m.get("fromId") or "")) or
                   str(m.get("fromSummonerName") or "")).split("#")[0].strip()
            if "노밴" in nb:
                _NOBAN["trig"] = True; _NOBAN["decls"] = []      # 재선언 시 목록 리셋
                continue
            # [v82.43 사장님 제보] 실제 의식: '노밴'은 음성으로만 외치고 채팅엔 팀 준비신호만 —
            #   1팀 완료 = "1ㅇ", 2팀 완료 = "2ㅇ". 둘 다 찍히면 노밴 카운트 모드 진입.
            if nb.lower() in ("1ㅇ", "1o", "1이", "1엥"): _NOBAN["r1"] = True; continue
            if nb.lower() in ("2ㅇ", "2o", "2이", "2엥"): _NOBAN["r2"] = True; continue
            if _NOBAN["r1"] and _NOBAN["r2"] and not _NOBAN["trig"]:
                _NOBAN["trig"] = True; _NOBAN["decls"] = []
                print("[noban] 양팀 준비(1ㅇ·2ㅇ) 감지 — 노밴 카운트 모드 진입", flush=True)
            _mkp = _makpan_scan(body, nb, who)                    # 🔚 막판 조사 — 명시적 개시·선언·번복만
            if _mkp:
                if _mkp == "open": print(f"[makpan] 조사 시작 — '{body}'", flush=True)
                elif _mkp == "declare": print(f"[makpan] 막판 선언 — {who} <- '{body}'", flush=True)
                elif _mkp == "withdraw": print(f"[makpan] 번복 — {who} 제외 <- '{body}'", flush=True)
                elif _mkp == "end": print(f"[makpan] 조사 종료 — {len(_MAKPAN['decls'])}명: {', '.join(_MAKPAN['decls'])}", flush=True)
                continue
            if not _NOBAN["trig"]: continue
            if re.fullmatch(r"[\d\s]+", body): continue           # 3333/2222 준비 신호·카운트다운
            champ = resolve_champ_decl(body, champs, _nb_played(who))   # who는 동률 해소에만 사용(기록 안 함)
            if champ and champ not in _NOBAN["decls"]:
                _NOBAN["decls"].append(champ)
                print(f"[noban] 선언 감지 — {champ} <- '{body}' (by {who or '?'})", flush=True)
        if len(_NOBAN["seen"]) > 3000: _NOBAN["seen"] = set(list(_NOBAN["seen"])[-500:])
        _rr_try_send(headers, base_url, cid)   # 📋 5:5 완성 판정(발송) + 로비 채팅 '자동발송 완료' 안내
    except Exception: pass

# =========================================================================
# 🚫 V80.9 백엔드 루프
# =========================================================================
def _apply_link_account_rows(rows):
    """LINK_ACCOUNT{본계, 부계} → global_alt_map(부계 닉 → 본계 닉). 예전 connect_sheet() 안의 파싱과 동일 규칙."""
    try:
        for r in list(rows or [])[1:]:
            if len(r) >= 2 and str(r[0]).strip() and str(r[1]).strip():
                global_alt_map[str(r[1]).strip().split('#')[0].lower()] = str(r[0]).strip()
    except Exception: pass

def _tab_gids(ss, names):
    """open_by_key 가 이미 받아둔 스프레드시트 메타데이터에서 {탭이름: gid(sheetId)} — 추가 API 호출 0.
       ⚠️ gviz 를 '탭 이름'으로 부르면 이름이 틀리거나 없을 때 첫 시트(협곡)를 조용히 돌려준다 — gid 로만 부른다.
          (gspread.worksheet()는 그 자체가 탭 메타데이터 GET(request 1회)이라 직렬로 부르면 시작이 또 느려진다.)"""
    out = {}
    try:
        for s in ((getattr(ss, "_properties", None) or {}).get("sheets") or []):
            p = (s or {}).get("properties") or {}
            t = str(p.get("title") or "")
            if t in names and p.get("sheetId") is not None: out[t] = p.get("sheetId")
    except Exception:
        out = {}
    if not out:      # 메타데이터가 비어 있는 경우(구버전 gspread 등)만 목록 1회 질의
        try:
            for w in ss.worksheets():
                if getattr(w, "title", "") in names: out[w.title] = getattr(w, "id", None)
        except Exception: pass
    return out

def _tab_rows(gid, name):
    """탭 전체 행 — 공개 gviz(gid 고정·읽기 할당량 0) 우선, 실패 시 서비스계정 폴백(get_all_values). 둘 다 실패하면 None."""
    rows = None
    if name and gid is not None:
        try: rows = _gviz_rows_by_gid(gid, timeout=10)
        except Exception: rows = None
    if rows is None and name:      # 폴백은 이때만 — 서비스계정 읽기(공유 분당 할당량)를 아끼다
        try: rows = global_spreadsheet.worksheet(name).get_all_values()
        except Exception: rows = None
    return rows

def _preload_clan_tabs():
    """[v83.86] open_by_key 직후 부가 탭 3종(LINK_ACCOUNT·CLAN_TIERS·CLAN_POSITIONS)을 **병렬**로 당긴다.
       전에는 서비스계정으로 한 탭씩 직렬 읽기라 connect_sheet() 완료(=LCU 폴링 시작)가 그만큼 늦어졌다.
       읽기는 전부 공개 gviz(할당량 0) 우선, 실패한 탭만 서비스계정 폴백 → 429 상황에서도 안전하고,
       한 탭이 실패해도 그 탭의 기존 값(하드코딩 티어·이전 포지션)을 지우지 않는다."""
    if not global_spreadsheet: return
    names = ("LINK_ACCOUNT", "CLAN_TIERS", "CLAN_POSITIONS")
    gids = _tab_gids(global_spreadsheet, names)
    if not gids: return
    got = {}
    def _one(_n, _gid):
        try: got[_n] = _tab_rows(_gid, _n)
        except Exception: got[_n] = None
    _ths = [threading.Thread(target=_one, args=(n, g), daemon=True) for n, g in gids.items()]
    for _t in _ths: _t.start()
    _deadline = time.time() + 20          # gviz 10s + 폴백 여유 — 최악에도 여기서 오래 붙잡히지 않는다
    for _t in _ths: _t.join(max(0.1, _deadline - time.time()))
    _apply_link_account_rows(got.get("LINK_ACCOUNT"))
    if got.get("CLAN_TIERS"): load_clan_tiers(rows=got["CLAN_TIERS"])             # 내부티어 SSOT(하드코딩 폴백)
    if got.get("CLAN_POSITIONS"): load_clan_positions(rows=got["CLAN_POSITIONS"])  # 선언 포지션

# ===== 🗂 [v83.87] 워크시트 객체 재사용 — 매 폴링 worksheet() 메타데이터 GET 제거 =====
#   예전: 대기실에서 1.2초마다 global_spreadsheet.worksheet("CLASSIC_NORMAL") → 시트 메타데이터 GET(할당량 소모).
#   지금: (스프레드시트 객체, 탭이름) 기준으로 워크시트 객체를 들고 있다 그대로 쓴다.
#         재연결로 global_spreadsheet 이 새 객체가 되면 자동 무효(객체 동일성 비교) — 옛 객체를 붙들지 않는다.
_WS_TTL = 600.0              # 10분 — 탭이 지워졌다 다시 만들어지는 드문 경우까지 스스로 회복
_WS_CACHE = {}
_WS_CACHE_LOCK = threading.Lock()


def _ws_cache_put(spreadsheet, tab_name, ws):
    if spreadsheet is None or ws is None: return
    try:
        with _WS_CACHE_LOCK:
            if len(_WS_CACHE) > 50: _WS_CACHE.clear()
            _WS_CACHE[(id(spreadsheet), str(tab_name))] = (spreadsheet, time.time(), ws)
    except Exception: pass


def get_worksheet_cached(spreadsheet, tab_name):
    """워크시트 객체 재사용 — 없으면 worksheet() 1회, 실패하면 None(호출부가 기존 폴백을 그대로 탄다)."""
    if spreadsheet is None: return None
    key = (id(spreadsheet), str(tab_name))
    now = time.time()
    try:
        with _WS_CACHE_LOCK:
            hit = _WS_CACHE.get(key)
        if hit and hit[0] is spreadsheet and now - hit[1] < _WS_TTL:
            return hit[2]
    except Exception: pass
    try:
        ws = spreadsheet.worksheet(tab_name)
    except Exception:
        return None
    _ws_cache_put(spreadsheet, tab_name, ws)
    return ws


def connect_sheet():
    """구글 시트 연결. 성공 시 global_spreadsheet 설정 후 True, 실패(429 등) 시 None 후 False.
       시작 시 한 번 실패해도 루프에서 주기적으로 재시도 → 영구 오프라인 방지.
       [v81.62] 함수 내 3회 재시도(4~10s 지터) — open_by_key가 실제 메타데이터 읽기(공유 분당 quota 소모)라
       동시시작 버스트·순간 네트워크 블립 1회로 곧장 '시트 연결 실패' 배너가 뜨던 간헐 문제 흡수(백엔드 스레드라 GUI 무영향).
       [v83.86] 이 함수는 이제 백그라운드 워커(_sheet_connect_worker)에서만 불린다 — LCU 폴링 루프를 막지 않는다.
                내부 부가 탭 3종은 gviz 병렬(_preload_clan_tabs)로 당겨 직렬 대기 시간을 없앴다."""
    global global_spreadsheet
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/spreadsheets",
             "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
    for _ctry in range(3):
        try:
            creds = ServiceAccountCredentials.from_json_keyfile_name(resource_path('credentials.json.json'), scope)
            client = gspread.authorize(creds)
            global_spreadsheet = client.open_by_key(DOCUMENT_ID)
            _preload_clan_tabs()
            return True
        except Exception:
            if _ctry < 2: time.sleep(4 + random.uniform(0, 6))
    global_spreadsheet = None
    return False

# ===== 🔌 [v83.86] 시트 연결은 LCU 폴링을 막지 않는다 =====
#   예전엔 lcu_core_backend_loop 이 시작하자마자 pid%25(0~24초) 지터로 멈춘 뒤 connect_sheet() 를 동기로 기다렸다.
#   그동안 LCU 탐색·상태 갱신이 통째로 밀려 첫 화면이 20~30초 멈춘 것처럼 보였다.
#   지금은 루프가 0초에 LCU 폴링을 시작하고, 시트 연결(+호스트 HOF 프리로드)은 이 워커가 동시에 진행한다.
#   동시 실행 방지(running)와 실패 백오프(12s 특례 → 90·180·360·720·900s cap + 인스턴스 지터)는 기존 정책 그대로.
_SHEET_CONN = {"running": False, "attempts": 0, "fail": 0, "next_try": 0.0, "last_ok_ts": 0.0}
_SHEET_CONN_LOCK = threading.Lock()

def _sheet_connect_worker(reason="reconnect"):
    """실제 시트 연결 1회 — 성공하면 즉시(지터 없이) 호스트 HOF 프리로드까지 시작하고, 실패하면 다음 시도 시각만 잡는다.
       LCU 폴링 스레드가 부르지 않는다(항상 별도 데몬 스레드)."""
    ok = False
    try:
        ok = bool(connect_sheet())
    except Exception as e:
        print(f"[sheet] 연결 예외(무시): {type(e).__name__} {e}", flush=True)
    with _SHEET_CONN_LOCK:
        _SHEET_CONN["running"] = False
        if ok:
            _SHEET_CONN["fail"] = 0
            _SHEET_CONN["last_ok_ts"] = time.time()
            _SHEET_CONN["next_try"] = 0.0
        else:
            _f = min(int(_SHEET_CONN["fail"]) + 1, 5)
            _SHEET_CONN["fail"] = _f
            # [v81.62] 첫 실패만 12초 특례 → 이후 90·180·360·720·900s. (+ 인스턴스별 지터: 같이 재시도하는 악순환 차단)
            _SHEET_CONN["next_try"] = time.time() + (12 if _f <= 1 else min(45 * (2 ** _f), 900)) + (os.getpid() % 30)
            _fail_now = _f
    if ok:
        if reason == "reconnect":
            try:
                with gui_lock: gui_data["status"] = "✅ 시트 재연결됨"
            except Exception: pass
        # 🚀 연결 '완료 즉시' 프리로드 — 지터·직렬 대기 없이 바로.
        try:
            if load_bot_token():   # [429완화] HOF 전체읽기(큰 시트)는 호스트만 — 일반 멤버는 전당/티어 창 열 때 지연 로드
                threading.Thread(target=update_hof_stats, daemon=True).start()
        except Exception: pass
    else:
        print(f"[sheet] 연결 실패 {_fail_now}회 — 다음 시도까지 백오프", flush=True)
        if reason == "start":
            try:
                with gui_lock:
                    gui_data["status"] = "⚠ 시트 연결 실패 (오프라인 모드 · 자동 재시도 중)"
            except Exception: pass

def _kick_sheet_connect(reason="reconnect", force=False):
    """시트 연결 시도를 백그라운드로 던진다 — 호출자는 절대 기다리지 않는다. 이미 진행 중이거나 백오프 대기 중이면 False."""
    with _SHEET_CONN_LOCK:
        if _SHEET_CONN["running"]: return False
        if (not force) and time.time() < float(_SHEET_CONN["next_try"] or 0.0): return False
        _SHEET_CONN["running"] = True
        _SHEET_CONN["attempts"] = int(_SHEET_CONN["attempts"]) + 1
    threading.Thread(target=_sheet_connect_worker, args=(reason,), daemon=True).start()
    return True

# ===== 🎙 [2026-11-27 사장님 지시] 인게임 뉴럴 TTS 브리핑 =====
#   인게임(InProgress)에 들어가면 판당 **딱 1회**, 데몬 스레드에서 4가지를 묶어 10~15초 한국어 브리핑을
#   뉴럴 TTS(edge-tts)로 만들고 Windows 내장 MCI(winmm.mciSendStringW)로 그대로 재생한다.
#     ① 예상 승률(게임 시작 화면과 같은 산식 50+전력차×4, 15~85)
#     ② 최근 3연승↑/3연패↓ 핵심 인원(길이에 맞춰 1~2명)
#     ③ 상대 라인 꼬임(클랜 시트 주포지션 ↔ 이번 판 실제 포지션)
#     ④ 우리 팀 최근 흐름 + 조합(_comp_report) 기반 플레이 방향성(로컬 Claude 키가 있으면 1문장, 없으면 규칙 기반)
#   ⚠️ 사용자 PC 에 ffmpeg 가 없다 — mp3→wav 변환 없이 MCI 로 mp3 를 직접 재생한다.
#   ⚠️ 이 블록은 LCU 폴링 루프에서 불리지만 **절대 블로킹하지 않는다**(스레드만 띄운다).
#      edge-tts 미설치·네트워크 실패·비Windows 는 크래시 없이 로그만 남기고 끝난다.
INGAME_BRIEF_MAX_GAMETIME = 120     # 이 인게임 시각(초)을 넘으면 브리핑하지 않는다
INGAME_BRIEF_MAX_CHARS = 160       # [v84.28] AI 코멘트(160자 내외)를 포함해 160자 — 클립 총 길이는 INGAME_BRIEF_MAX_SEC 가 따로 막는다
INGAME_BRIEF_MIN_CHAMPS = 6        # 로딩 중 챔프가 덜 찬 상태로 읽지 않는다(10명 중 이만큼 차면 시작)
INGAME_TTS_VOICE = "ko-KR-SunHiNeural"
# 🎙 [2026-11-29 사장님 피드백] "전화하는 톤으로 더빙해야 할 것 같고, 말속도가 지금은 너무 빨라"
#    한국어 뉴럴 음성은 SunHiNeural 1종뿐이라 전화용 보이스 엔진은 못 넣는다 — 대신 속도를 낮추고
#    음높이를 눌러 '전화로 귀띔하듯' 들리게 맞췄다. (+10%/+6Hz → -8%/+1Hz)
INGAME_TTS_RATE = "-8%"
INGAME_TTS_PITCH = "+1Hz"
_BRIEFED_GAMES = set()             # 브리핑을 이미 처리한 gameId(같은 판 두 번 읽기 방지)
_BRIEF_GUARD = threading.Lock()
_BRIEF_STATE = {"pending": False, "last_try": 0.0}   # pending=작업 스레드 진행 중, last_try=마지막 시도 시각
_BRIEF_TAG = [0]                   # MCI alias 충돌 방지용 증가 번호
_BRIEF_ENG2KOR = {}                # 라이브 영문 챔프명 → 한글명 메모
_BRIEF_POS_KO = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿"}
_BRIEF_SIDE_KO = {"blue": "블루 팀", "red": "레드 팀"}

def _brief_base_name(p):
    """음성으로 읽을 이름 — 태그(#KR1)를 떼고 앞뒤 공백만 정리한다."""
    return str((p or {}).get("name") or "").split("#")[0].strip()

def _brief_sv(s):
    """슬롯 stats 의 연승값(+n연승 / -n연패 / 0)."""
    try: return int((s or {}).get("streak_val") or 0)
    except Exception: return 0

def _brief_pos_norm(v):
    """포지션 표기 통일 — 라이브(TOP…)는 한글로, 시트의 한글 표기는 그대로."""
    v = str(v or "").strip()
    if not v: return ""
    return _BRIEF_POS_KO.get(v.upper(), v)

def _brief_ira(word):
    """포지션 단어 뒤 '이라/라' — 받침이 있으면 '이라'(탑·정글·원딜·서폿), 없으면 '라'(미드)."""
    c = str(word or "").strip()[-1:]
    if "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28: return "이라"
    return "라"

def _brief_live_pos(lp):
    """인게임 playerlist 한 명의 실제 포지션 — position 우선, 비면 강타(정글)로 추정."""
    pos = str((lp or {}).get("position") or "").upper()
    if pos in _BRIEF_POS_KO: return pos
    try:
        sp = (lp or {}).get("summonerSpells") or {}
        raw = " ".join(str(((sp.get(k) or {}).get("rawDisplayName") or ""))
                       for k in ("summonerSpellOne", "summonerSpellTwo"))
        if "SummonerSmite" in raw: return "JUNGLE"
    except Exception: pass
    return ""

def _brief_main_pos(p, cidx, min_games=5):
    """클랜 시트 기준 주포지션(최다 라인, 표본 min_games 판 이상) — 없으면 빈 문자열.
       puuid 우선, 부계·닉변으로 못 찾으면 이름 폴백(nm2pu)으로 같은 사람을 찾는다."""
    try:
        cidx = cidx or {}
        bk = cidx.get("by_pu") or {}
        pu = str((p or {}).get("puuid") or "").strip().lower()
        e = bk.get(pu) if pu else None
        if not e:
            k = (cidx.get("nm2pu") or {}).get(tnorm((p or {}).get("name") or ""))
            e = bk.get(k) if k else None
        if not e: return ""
        pos = e.get("pos") or {}
        tot = sum(int(v or 0) for v in pos.values())
        if not pos or tot < int(min_games or 0): return ""
        return str(max(pos.items(), key=lambda kv: kv[1])[0])
    except Exception:
        return ""

def _brief_match_live(lp, entries):
    """라이브 playerlist 항목 → LCU 로스터 (player, stats) 짝. puuid 우선, 없으면 이름(tnorm)."""
    try:
        pu = str((lp or {}).get("puuid") or "").strip().lower()
        if pu:
            for p, s in entries or []:
                if str((p or {}).get("puuid") or "").strip().lower() == pu: return p, s
        keys = {tnorm((lp or {}).get(k) or "") for k in ("riotIdGameName", "summonerName", "riotId")}
        keys.discard("")
        if keys:
            for p, s in entries or []:
                if tnorm((p or {}).get("name") or "") in keys: return p, s
    except Exception: pass
    return None

def _brief_champ_kor(eng):
    """라이브 챔피언명 → 한글명(_champ_tags/_comp_report 가 한글 키를 쓴다).
       [2026-11-27 제보·수정] 한국어 클라이언트의 championName 은 '아리'·'리 신'·'미스 포츈'처럼
       처음부터 한글로 온다. 예전엔 영숫자만 남겨 비교해서 한글 이름이 전부 '' 가 됐고, 그 탓에
       인게임 브리핑이 '챔프가 아직 덜 찼다'고 판단해 매 틱 조용히 건너뛰었다(브리핑이 아예 안 나옴)."""
    raw = re.sub(r"\s+", " ", str(eng or "")).strip()
    if not raw: return ""
    raw_nospace = re.sub(r"\s+", "", raw)
    # ① 한글 이름 — 공백을 무시하고 정식 표기('리 신')로 맞춘다. 표에 없는 한글이면 받은 이름 그대로.
    if re.search(r"[가-힣]", raw_nospace):
        try:
            for _cid, d in global_champ_map.items():
                kor = str((d or {}).get("kor") or "")
                if kor and re.sub(r"\s+", "", kor) == raw_nospace: return kor
            for k in CHAMP_KOR_TO_ENG:
                if re.sub(r"\s+", "", str(k or "")) == raw_nospace: return str(k)
        except Exception:
            pass
        return raw
    # ② 영문 이름 — 기존 경로 그대로(영숫자만 남겨 비교, 'Kai'Sa'→'kaisa')
    e = re.sub(r"[^a-z0-9]", "", raw.lower())
    if not e: return ""
    if e in _BRIEF_ENG2KOR: return _BRIEF_ENG2KOR[e]
    kor = ""
    try:
        for k, v in CHAMP_KOR_TO_ENG.items():
            if re.sub(r"[^a-z0-9]", "", str(v or "").lower()) == e: kor = k; break
        if not kor:
            for _cid, d in global_champ_map.items():
                if re.sub(r"[^a-z0-9]", "", str((d or {}).get("eng") or "").lower()) == e:
                    kor = str((d or {}).get("kor") or ""); break
    except Exception:
        kor = ""
    if kor: _BRIEF_ENG2KOR[e] = kor
    return kor

def _brief_direction_lines(rep):
    """_comp_report 결과 → 플레이 방향성 1~2문장(규칙 기반 · AI 코멘트가 없을 때의 폴백).
       [v83.85] 안내문이 아니라 전화로 귀띔하듯 — 해요체 + 쉼표 호흡으로 말한다."""
    rep = rep or {}
    out = []
    for g in (rep.get("gaps") or []):
        g = str(g)
        if "앞라인" in g: out.append("앞라인이 없으니까, 받아치는 싸움을 하세요.")
        elif "AP 딜" in g: out.append("AP가 없으니까, 초반부터 굴리세요.")
        elif "AD 딜" in g: out.append("AD가 없으니까, 초반 교전으로 풀어가세요.")
        elif "하드CC" in g: out.append("하드CC가 없으니까, 먼저 물지는 마세요.")
        elif "이니시" in g: out.append("이니시나 포킹이 없으니까, 시야 싸움과 스플릿으로 풀어가세요.")
        if len(out) >= 2: break
    if not out:
        for t in (rep.get("threats") or []):
            t = str(t)
            if "스케일링" in t: out.append("상대 스케일링이 좋으니까, 초반에 굴리세요."); break
            if "포킹" in t: out.append("상대 포킹이 강하니까, 사이드에 혼자 서지는 마세요."); break
            if "이니시" in t: out.append("상대 이니시가 강하니까, 앞라인 뒤에서 붙으세요."); break
            if "암살" in t: out.append("상대 암살자를 조심해서, 혼자 다니지는 마세요."); break
            if "앞라인" in t: out.append("상대 앞라인이 두꺼우니까, 포킹과 스플릿으로 풀어가세요."); break
    if not out:
        out.append("조합은 무난하니까, 시야랑 오브젝트에 집중하세요.")
    return out[:2]

def _brief_trim(sentences, max_chars=None):
    """음성 길이 상한 — 뒤 문장부터 덜어낸다(핵심인 예상 승률·연승이 앞에 오게 만든다)."""
    cap = int(max_chars or INGAME_BRIEF_MAX_CHARS)
    out = []
    for s in sentences or []:
        s = re.sub(r"\s+", " ", str(s or "")).strip()
        if not s: continue
        if out and len(" ".join(out)) + 1 + len(s) > cap: break
        out.append(s)
    return out

def _build_ingame_briefing(ctx):
    """브리핑 문장 목록(음성·OS 무관 — 테스트 대상).
       ctx = {"my_side": "blue"|"red"|"", "blue": [(player, stats)…], "red": [(player, stats)…],
              "live": [liveclientdata/playerlist 항목…], "blue_wr": int(블루 예상 승률),
              "champs": {"blue": [한글 챔프…], "red": […]}, "cidx": _clan_index() 결과,
              "ai_comment": "한 문장"(선택 — 있으면 규칙 기반 방향성 대신 쓴다)}
       순서: 예상 승률 → 연승/연패 → 상대 라인 꼬임 → 우리 팀 흐름 → 플레이 방향성."""
    ctx = ctx or {}
    blue = list(ctx.get("blue") or [])
    red = list(ctx.get("red") or [])
    my_side = str(ctx.get("my_side") or "")
    if my_side == "blue": ally, enemy = blue, red
    elif my_side == "red": ally, enemy = red, blue
    else: ally, enemy = [], []
    groups = ([(my_side, ally), ({"blue": "red", "red": "blue"}.get(my_side, ""), enemy)]
              if my_side in ("blue", "red") else [("blue", blue), ("red", red)])
    out = []

    # ① 예상 승률 — 게임 시작 화면과 같은 산식(50 + 전력차×4, 15~85)
    try: bw = max(15, min(85, int(ctx.get("blue_wr", 50))))
    except Exception: bw = 50
    rw = 100 - bw
    if my_side == "red": mine = rw
    elif my_side == "blue": mine = bw
    else: mine = None
    if mine is None:
        out.append(f"예상 승률은 블루 {bw}퍼센트, 레드 {rw}퍼센트예요.")
    elif mine >= 60:
        out.append(f"우리 팀 예상 승률 {mine}퍼센트, 우리 쪽이 좀 유리해요.")
    elif mine <= 40:
        out.append(f"우리 팀 예상 승률 {mine}퍼센트, 상대가 좀 앞서요.")
    else:
        out.append(f"우리 팀 예상 승률 {mine}퍼센트, 팽팽한 판이에요.")

    # ② 연승·연패 — 상대 연승(경계) → 우리 연패 → 우리 연승 → 상대 연패 순
    ally_side = my_side
    enemy_side = {"blue": "red", "red": "blue"}.get(my_side, "")
    hot = []
    for side, entries in groups:
        for p, s in entries or []:
            sv = _brief_sv(s)
            if abs(sv) < 3: continue
            nm = _brief_base_name(p)
            if not nm: continue
            hot.append((side, 1 if sv > 0 else -1, abs(sv), nm))
    def _rank(item):
        side, sign, n, _nm = item
        if side == enemy_side and sign > 0: return (0, -n)
        if side == ally_side and sign < 0: return (1, -n)
        if side == ally_side: return (2, -n)
        return (3, -n)
    hot.sort(key=_rank)

    # ③ 상대 라인 꼬임 — 시트 주포지션(표본 5판↑)과 이번 판 실제 포지션 대조(가장 눈에 띄는 1명).
    #    연승 문장과 음성 길이를 다투므로 먼저 찾아 두고, 있으면 연승은 1명만 읽는다.
    twist_lines = []
    if enemy_side and ctx.get("live"):
        cidx = ctx.get("cidx") or {}
        for lp in (ctx.get("live") or []):
            t = str((lp or {}).get("team") or "").upper()
            side = "blue" if t == "ORDER" else ("red" if t == "CHAOS" else "")
            if side != enemy_side: continue
            hit = _brief_match_live(lp, enemy)
            if not hit: continue
            p = hit[0]
            actual = _brief_pos_norm(_brief_live_pos(lp))
            main = _brief_pos_norm(_brief_main_pos(p, cidx))
            nm = _brief_base_name(p)
            if not (actual and main and nm) or actual == main: continue
            twist_lines.append(f"상대 {actual} {nm}님, 주라인이 {main}{_brief_ira(main)} 라인이 꼬였어요.")
            break

    # ② 연승·연패 — 3연승↑/3연패↓ 중 핵심만(라인 꼬임을 읽었으면 1명)
    said_ally = False
    for side, sign, n, nm in hot[:1 if twist_lines else 2]:
        if side == enemy_side:
            out.append(f"상대 {nm}님 {n}연승 중이라 조심하셔야 해요." if sign > 0
                       else f"상대 {nm}님은 {n}연패 중이라 좀 흔들리고 있어요.")
        elif side == ally_side:
            said_ally = True
            out.append(f"우리 팀 {nm}님 {n}연승 중이라 흐름 좋아요." if sign > 0
                       else f"우리 팀 {nm}님은 {n}연패 중이라, 초반만 잘 넘기면 돼요.")
        else:   # 내 진영을 모를 때 — 팀 이름으로만 말한다
            lbl = _BRIEF_SIDE_KO.get(side, "")
            out.append(f"{lbl} {nm}님 {n}연승 중이에요." if sign > 0 else f"{lbl} {nm}님은 {n}연패 중이에요.")
    out.extend(twist_lines)

    # ④ 우리 팀 최근 흐름 — 연승/연패 인원 + 통산 승률
    if ally:
        svs = [_brief_sv(s) for _p, s in ally]
        ups = sum(1 for v in svs if v >= 2)
        downs = sum(1 for v in svs if v <= -2)
        wrs = []
        for _p, s in ally:
            try:
                if int((s or {}).get("games") or 0) >= 5 and (s or {}).get("overall_wr") is not None:
                    wrs.append(float(s.get("overall_wr")))
            except Exception: pass
        if said_ally:
            pass                  # 아군 연승/연패는 위에서 이미 한 줄 읽었다
        elif wrs:
            out.append(f"우리 팀 평균 승률 {int(round(sum(wrs) / len(wrs) * 100))}퍼센트예요.")
        elif ups >= 2 and downs == 0:
            out.append("우리 팀 최근 흐름, 괜찮아요.")
        elif downs >= 2:
            out.append("우리 팀 연패가 많으니까, 무리한 교전은 피하세요.")

    # ⑤ 플레이 방향성 — 로컬 Claude 1문장이 있으면 그것, 없으면 조합 분석 규칙.
    #    짧아도 가장 쓸모 있는 문장이라 길이 상한에서 잘리지 않게 먼저 확정하고 앞 문장을 덜어낸다.
    direction = []
    comment = re.sub(r"\s+", " ", str(ctx.get("ai_comment") or "")).strip()
    if comment:
        direction = [comment]
    elif my_side in ("blue", "red"):
        champs = ctx.get("champs") or {}
        a_ch = list(champs.get(my_side) or [])
        e_ch = list(champs.get(enemy_side) or [])
        if a_ch:
            try: rep = _comp_report(a_ch, e_ch)
            except Exception: rep = {}
            direction = _brief_direction_lines(rep)[:1]
    if direction:
        cap_body = max(20, INGAME_BRIEF_MAX_CHARS - len(direction[0]) - 1)
        # 🎙 [v83.85] 전화 톤으로 문장이 길어졌다 — 상한에 걸리면 연승 한 줄보다 '라인 꼬임'을 먼저 살린다
        #    (라인 꼬임이 있어 연승은 이미 1명만 읽게 줄여 둔 상태다)
        if twist_lines and len(" ".join(out)) > cap_body:
            rest = [s for s in out if s not in twist_lines]
            out = rest[:1] + twist_lines + rest[1:]
        out = _brief_trim(out, cap_body)
    return [str(x).strip() for x in (out + direction) if str(x or "").strip()]

# ────────────────────────────────────────────────
# 🎙 [v83.98] 아리 브리핑 음성 42종 — 포지션 기반 분기 매칭
#   1~15번은 아리 실제 녹음, 16~42번은 Fish Audio 보이스로 채운 나머지 줄(대사 고정형).
#   대사에 이름·숫자가 없도록 미리 뽑아 둔 세트라, 숫자·닉네임이 들어가는 '예상 승률 %'와
#   AI 코멘트만 기존 뉴럴 TTS 로 읽고 나머지는 이 mp3 들을 순서대로 이어 붙인다.
#   (파일: desktop/voice_ari/brief/ · exe 번들: squad_analyzer.spec 의 voice_ari 항목)
INGAME_BRIEF_MAX_SEC = 24.0      # 클립 총 길이 상한 — 늘어지지 않게(체감 20초 안팎)
_BRIEF_CLIP_POS = ("탑", "정글", "미드", "원딜", "서폿")
# 번호: (파일 이름, 길이초) — 정본은 work/fishaudio/ari_42lines/manifest.txt
_BRIEF_CLIPS = {
    1: ("우리탑_3연승", 4.10),
    2: ("우리정글_3연승", 4.91),
    3: ("우리미드_3연승", 4.10),
    4: ("우리원딜_3연승", 5.93),
    5: ("우리서폿_3연승", 4.10),
    6: ("우리탑_3연패", 5.51),
    7: ("우리정글_3연패", 4.57),
    8: ("우리미드_3연패", 5.51),
    9: ("우리원딜_3연패", 4.23),
    10: ("우리서폿_3연패", 4.70),
    11: ("상대탑_3연승", 8.33),
    12: ("상대정글_3연승", 5.36),
    13: ("상대미드_3연승", 5.64),
    14: ("상대원딜_3연승", 4.70),
    15: ("상대서폿_3연승", 5.69),
    16: ("상대탑_연패기회", 5.36),
    17: ("상대정글_연패기회", 6.11),
    18: ("상대미드_연패기회", 5.30),
    19: ("상대원딜_연패기회", 5.41),
    20: ("상대서폿_연패기회", 5.36),
    21: ("상대탑_라인꼬임", 4.94),
    22: ("상대정글_라인꼬임", 5.17),
    23: ("상대미드_라인꼬임", 5.49),
    24: ("상대원딜_라인꼬임", 5.36),
    25: ("상대서폿_라인꼬임", 5.69),
    26: ("팀평균승률", 4.91),
    27: ("팀최근흐름", 4.00),
    28: ("팀연패많음", 5.85),
    29: ("앞라인없음", 4.49),
    30: ("AP딜없음", 4.41),
    31: ("AD딜없음", 4.49),
    32: ("하드CC없음", 4.91),
    33: ("이니시포킹없음", 5.30),
    34: ("상대스케일링", 3.81),
    35: ("상대포킹강함", 4.26),
    36: ("상대이니시강함", 5.51),
    37: ("상대암살자", 4.49),
    38: ("상대앞라인두꺼움", 4.91),
    39: ("조합무난", 4.39),
    40: ("승률유리", 4.99),
    41: ("승률아쉬움", 4.78),
    42: ("승률팽팽", 4.88),
}

# 🎙 [v84.00] Heeッ(hee) 보이스 팩 — 같은 42줄, 같은 파일명 규칙. 길이만 다르다(정본 work/fishaudio/hee52/final/manifest.json).
_BRIEF_CLIPS_HEE = {
    1: ("우리탑_3연승", 4.31),
    2: ("우리정글_3연승", 4.62),
    3: ("우리미드_3연승", 4.68),
    4: ("우리원딜_3연승", 4.68),
    5: ("우리서폿_3연승", 4.86),
    6: ("우리탑_3연패", 5.67),
    7: ("우리정글_3연패", 5.56),
    8: ("우리미드_3연패", 6.45),
    9: ("우리원딜_3연패", 5.75),
    10: ("우리서폿_3연패", 6.3),
    11: ("상대탑_3연승", 5.56),
    12: ("상대정글_3연승", 5.38),
    13: ("상대미드_3연승", 5.2),
    14: ("상대원딜_3연승", 5.04),
    15: ("상대서폿_3연승", 5.56),
    16: ("상대탑_연패기회", 5.02),
    17: ("상대정글_연패기회", 5.75),
    18: ("상대미드_연패기회", 4.91),
    19: ("상대원딜_연패기회", 4.86),
    20: ("상대서폿_연패기회", 5.38),
    21: ("상대탑_라인꼬임", 4.83),
    22: ("상대정글_라인꼬임", 5.33),
    23: ("상대미드_라인꼬임", 5.04),
    24: ("상대원딜_라인꼬임", 4.86),
    25: ("상대서폿_라인꼬임", 5.51),
    26: ("팀평균승률", 5.25),
    27: ("팀최근흐름", 3.71),
    28: ("팀연패많음", 4.83),
    29: ("앞라인없음", 4.02),
    30: ("AP딜없음", 4.36),
    31: ("AD딜없음", 4.21),
    32: ("하드CC없음", 4.55),
    33: ("이니시포킹없음", 5.02),
    34: ("상대스케일링", 3.89),
    35: ("상대포킹강함", 3.79),
    36: ("상대이니시강함", 4.62),
    37: ("상대암살자", 4.26),
    38: ("상대앞라인두꺼움", 4.68),
    39: ("조합무난", 4.21),
    40: ("승률유리", 4.73),
    41: ("승률아쉬움", 5.02),
    42: ("승률팽팽", 4.41),
}


# 🎙 [v84.03] 기본(default) 보이스 팩 — 하윤 Hayoon(Fish Audio 공개 보이스), 같은 42줄·같은 파일명 규칙.
#    정본: work/fishaudio/hayoon52/final/manifest.json (활성 RMS -21dB · 128kbps 44.1kHz 모노)
_BRIEF_CLIPS_DEFAULT = {
    1: ("우리탑_3연승", 4.91),
    2: ("우리정글_3연승", 5.28),
    3: ("우리미드_3연승", 5.15),
    4: ("우리원딜_3연승", 5.38),
    5: ("우리서폿_3연승", 5.15),
    6: ("우리탑_3연패", 6.03),
    7: ("우리정글_3연패", 5.98),
    8: ("우리미드_3연패", 6.71),
    9: ("우리원딜_3연패", 6.03),
    10: ("우리서폿_3연패", 6.71),
    11: ("상대탑_3연승", 6.16),
    12: ("상대정글_3연승", 6.11),
    13: ("상대미드_3연승", 5.46),
    14: ("상대원딜_3연승", 5.33),
    15: ("상대서폿_3연승", 6.27),
    16: ("상대탑_연패기회", 5.46),
    17: ("상대정글_연패기회", 6.27),
    18: ("상대미드_연패기회", 5.43),
    19: ("상대원딜_연패기회", 6.09),
    20: ("상대서폿_연패기회", 5.56),
    21: ("상대탑_라인꼬임", 5.43),
    22: ("상대정글_라인꼬임", 5.33),
    23: ("상대미드_라인꼬임", 5.56),
    24: ("상대원딜_라인꼬임", 5.69),
    25: ("상대서폿_라인꼬임", 5.8),
    26: ("팀평균승률", 5.62),
    27: ("팀최근흐름", 4.13),
    28: ("팀연패많음", 5.51),
    29: ("앞라인없음", 4.6),
    30: ("AP딜없음", 4.31),
    31: ("AD딜없음", 4.49),
    32: ("하드CC없음", 4.96),
    33: ("이니시포킹없음", 5.56),
    34: ("상대스케일링", 4.26),
    35: ("상대포킹강함", 4.41),
    36: ("상대이니시강함", 5.2),
    37: ("상대암살자", 4.83),
    38: ("상대앞라인두꺼움", 5.38),
    39: ("조합무난", 4.6),
    40: ("승률유리", 5.33),
    41: ("승률아쉬움", 5.25),
    42: ("승률팽팽", 4.91),
}

# 🎙 [v84.20] 겨울 보이스 팩 — Fish Audio "겨울"(S3 Pro) 3회 합성 중 길이·끊김 기준으로 고른 테이크, 활성 RMS -21.6dB 맞춤.
_BRIEF_CLIPS_WINTER = {
    1: ("우리탑_3연승", 4.02),
    2: ("우리정글_3연승", 4.02),
    3: ("우리미드_3연승", 4.18),
    4: ("우리원딜_3연승", 4.41),
    5: ("우리서폿_3연승", 4.18),
    6: ("우리탑_3연패", 4.49),
    7: ("우리정글_3연패", 4.49),
    8: ("우리미드_3연패", 5.27),
    9: ("우리원딜_3연패", 4.96),
    10: ("우리서폿_3연패", 5.51),
    11: ("상대탑_3연승", 4.91),
    12: ("상대정글_3연승", 4.83),
    13: ("상대미드_3연승", 4.62),
    14: ("상대원딜_3연승", 4.31),
    15: ("상대서폿_3연승", 5.01),
    16: ("상대탑_연패기회", 4.36),
    17: ("상대정글_연패기회", 5.04),
    18: ("상대미드_연패기회", 4.49),
    19: ("상대원딜_연패기회", 4.72),
    20: ("상대서폿_연패기회", 4.72),
    21: ("상대탑_라인꼬임", 4.18),
    22: ("상대정글_라인꼬임", 4.59),
    23: ("상대미드_라인꼬임", 4.59),
    24: ("상대원딜_라인꼬임", 4.41),
    25: ("상대서폿_라인꼬임", 4.49),
    26: ("팀평균승률", 4.54),
    27: ("팀최근흐름", 3.42),
    28: ("팀연패많음", 4.18),
    29: ("앞라인없음", 3.6),
    30: ("AP딜없음", 3.52),
    31: ("AD딜없음", 3.71),
    32: ("하드CC없음", 3.89),
    33: ("이니시포킹없음", 4.41),
    34: ("상대스케일링", 3.65),
    35: ("상대포킹강함", 3.52),
    36: ("상대이니시강함", 4.12),
    37: ("상대암살자", 3.89),
    38: ("상대앞라인두꺼움", 4.12),
    39: ("조합무난", 3.78),
    40: ("승률유리", 4.18),
    41: ("승률아쉬움", 4.25),
    42: ("승률팽팽", 4.18),
}

def _voice_pack_key():
    """🎙 [v84.03] 지금 보이스 팩 키 — 'default'(하윤·기본) / 'ari'(아리) / 'hee'(Heeッ) / 'winter'(겨울 · v84.20)."""
    try:
        k = str(APP_CONFIG.get("voice_pack", "default") or "default").strip().lower()
    except Exception:
        k = "default"
    return k if k in ("default", "ari", "hee", "winter") else "default"


def _voice_pack_label():
    """시트 VERSIONS 에 남길 보이스 팩 이름."""
    return {"default": "기본", "ari": "아리", "hee": "Heeッ", "winter": "겨울"}.get(_voice_pack_key(), "기본")


def _brief_clips():
    """지금 보이스 팩의 42줄 표 — 기본(하윤)·아리·Heeッ 모두 같은 42줄, 길이만 다르다."""
    try: k = _voice_pack_key()
    except Exception: k = str(APP_CONFIG.get("voice_pack", "default") or "default").strip().lower()
    if k == "hee": return _BRIEF_CLIPS_HEE
    if k == "winter": return _BRIEF_CLIPS_WINTER
    if k == "ari": return _BRIEF_CLIPS
    return _BRIEF_CLIPS_DEFAULT


def _brief_clip_file(n):
    """클립 번호 → 실제 mp3 경로(frozen=_MEIPASS, 아니면 exe/스크립트 옆). 없으면 ''.
       고른 팩 파일이 없으면 아리(종전 기본) 파일로, 그것도 없으면 ''."""
    try:
        n = int(n or 0)
        ent = _brief_clips().get(n)
        if not ent: return ""
        _appdir = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
        try: _pk = _voice_pack_key()
        except Exception: _pk = str(APP_CONFIG.get("voice_pack", "default") or "default").strip().lower()
        _dir = {"default": "voice_default", "hee": "voice_hee", "winter": "voice_winter"}.get(_pk, "voice_ari")
        rels = [os.path.join(_dir, "brief", f"{n:02d}_{ent[0]}.mp3")]
        _ari = _BRIEF_CLIPS.get(n)
        if _ari: rels.append(os.path.join("voice_ari", "brief", f"{n:02d}_{_ari[0]}.mp3"))
        for rel in rels:
            for p in (resource_path(rel), os.path.join(_appdir, rel)):
                if p and os.path.exists(p): return p
    except Exception: pass
    return ""

def _brief_role_kor(p, ctx):
    """이번 판 그 사람의 라인(한글) — 라이브 포지션 우선, 없으면 시트 주포지션. 모르면 ''."""
    try:
        ctx = ctx or {}
        pu = str((p or {}).get("puuid") or "").strip().lower()
        nm = tnorm((p or {}).get("name") or "")
        for lp in (ctx.get("live") or []):
            lpu = str((lp or {}).get("puuid") or "").strip().lower()
            if not ((pu and lpu == pu) or (nm and tnorm((lp or {}).get("summonerName") or "") == nm)):
                continue
            role = _brief_pos_norm(_brief_live_pos(lp))
            if role in _BRIEF_CLIP_POS: return role
            break
        role = _brief_pos_norm(_brief_main_pos(p, ctx.get("cidx") or {}))
        return role if role in _BRIEF_CLIP_POS else ""
    except Exception:
        return ""

def _brief_direction_clip(rep):
    """조합 분석 결과(_comp_report) → 플레이 방향성 클립 번호(29~39). 기본 39(무난)."""
    rep = rep or {}
    for g in (rep.get("gaps") or []):
        g = str(g)
        if "앞라인" in g: return 29
        if "AP 딜" in g: return 30
        if "AD 딜" in g: return 31
        if "하드CC" in g: return 32
        if "이니시" in g: return 33
    for t in (rep.get("threats") or []):
        t = str(t)
        if "스케일링" in t: return 34
        if "포킹" in t: return 35
        if "이니시" in t: return 36
        if "암살" in t: return 37
        if "앞라인" in t: return 38
    return 39

def _build_brief_clip_plan(ctx):
    """브리핑을 아리 음성 클립 순서로 고른다 — '무엇을 말할지'만 결정(재생과 무관, 테스트 대상).
       반환 (seq, why): seq=[("clip", 번호) | ("text", 문장), …], why=로그용 짧은 요약.
       순서는 기존 문장 브리핑과 같다: 예상 승률 → 연승·연패 → 라인 꼬임 → 팀 흐름 → 방향성."""
    ctx = ctx or {}
    blue, red = list(ctx.get("blue") or []), list(ctx.get("red") or [])
    my_side = str(ctx.get("my_side") or "")
    if my_side == "blue": ally, enemy = blue, red
    elif my_side == "red": ally, enemy = red, blue
    else: ally, enemy = [], []
    enemy_side = {"blue": "red", "red": "blue"}.get(my_side, "")
    ally_side = my_side if my_side in ("blue", "red") else ""
    groups = ([(my_side, ally), (enemy_side, enemy)] if ally_side
              else [("blue", blue), ("red", red)])
    head, tail, why = [], [], []   # head: (우선순위, ("clip", n)) — 우선순위가 큰 줄부터 덜어낸다
    def _add(prio, num, note):
        head.append((prio, ("clip", num))); why.append(note)

    # ① 예상 승률 — 60↑ 40(유리) / 40↓ 41(아쉬움) / 그 사이 42(팽팽)
    try: bw = max(15, min(85, int(ctx.get("blue_wr", 50))))
    except Exception: bw = 50
    mine = (100 - bw) if ally_side == "red" else (bw if ally_side == "blue" else None)
    if mine is not None:
        n = 40 if mine >= 60 else (41 if mine <= 40 else 42)
        _add(1, n, f"승률{mine}%→{n}")

    # ② 상대 라인 꼬임 — 시트 주포지션과 이번 판 실제 라인이 다르면 그 자리를 콕 집는다
    twist_role = ""
    if enemy_side and ctx.get("live"):
        cidx = ctx.get("cidx") or {}
        for lp in (ctx.get("live") or []):
            t = str((lp or {}).get("team") or "").upper()
            side = "blue" if t == "ORDER" else ("red" if t == "CHAOS" else "")
            if side != enemy_side: continue
            hit = _brief_match_live(lp, enemy)
            if not hit: continue
            actual = _brief_pos_norm(_brief_live_pos(lp))
            main = _brief_pos_norm(_brief_main_pos(hit[0], cidx))
            if actual in _BRIEF_CLIP_POS and main and actual != main:
                twist_role = actual; break

    # ③ 연승·연패 — 상대 연승(경계) > 우리 연패 > 우리 연승 > 상대 연패, 꼬임이 있으면 1명만
    hot = []
    for side, entries in groups:
        for p, s in (entries or []):
            sv = _brief_sv(s)
            if abs(sv) < 3: continue
            role = _brief_role_kor(p, ctx)
            if not role: continue
            hot.append((side, 1 if sv > 0 else -1, abs(sv), role))
    def _rank(item):
        side, sign, n, _role = item
        if side == enemy_side and sign > 0: return (0, -n)
        if side == ally_side and sign < 0: return (1, -n)
        if side == ally_side: return (2, -n)
        return (3, -n)
    hot.sort(key=_rank)
    said_ally = False
    _hot_prio = [1]      # 연승 줄 우선순위: 먼저 넣은 줄이 더 오래 남는다(2, 3 …)
    for side, sign, n, role in hot[:1 if twist_role else 2]:
        idx = _BRIEF_CLIP_POS.index(role)
        if side == enemy_side:
            num = (11 + idx) if sign > 0 else (16 + idx)
        elif side == ally_side:
            said_ally = True
            num = (1 + idx) if sign > 0 else (6 + idx)
        else:
            continue          # 진영을 모를 때는 '우리/상대'를 말할 수 없다 — 클립 생략
        _hot_prio[0] += 1
        _add(_hot_prio[0], num, f"{side}{role}{n}{'연승' if sign > 0 else '연패'}→{num}")
    if twist_role:
        num = 21 + _BRIEF_CLIP_POS.index(twist_role)
        _add(1, num, f"꼬임{twist_role}→{num}")   # 승률과 함께 끝까지 살린다

    # ④ 우리 팀 최근 흐름 — 연승·연패 한 줄을 이미 읽었으면 겹치지 않게 생략
    if ally and not said_ally:
        svs = [_brief_sv(s) for _p, s in ally]
        ups = sum(1 for v in svs if v >= 2)
        downs = sum(1 for v in svs if v <= -2)
        wrs = []
        for _p, s in ally:
            try:
                if int((s or {}).get("games") or 0) >= 5 and (s or {}).get("overall_wr") is not None:
                    wrs.append(float(s.get("overall_wr")))
            except Exception: pass
        num = 26 if wrs else (27 if (ups >= 2 and downs == 0) else (28 if downs >= 2 else 0))
        if num:
            _add(4, num, f"팀흐름→{num}")

    # ⑤ 방향성 — AI 코멘트(숫자·이름 없는 동적 문장)는 뉴럴 TTS, 없으면 조합 규칙 클립
    comment = re.sub(r"\s+", " ", str(ctx.get("ai_comment") or "")).strip()
    if comment:
        tail.append(("text", comment)); why.append("AI코멘트")
    elif ally_side:
        champs = ctx.get("champs") or {}
        a_ch, e_ch = list(champs.get(ally_side) or []), list(champs.get(enemy_side) or [])
        if a_ch:
            try: rep = _comp_report(a_ch, e_ch)
            except Exception: rep = {}
            num = _brief_direction_clip(rep)
        else:
            num = 39
        tail.append(("clip", num)); why.append(f"방향→{num}")

    def _sec(item):
        if item[0] == "clip": return float((_brief_clips().get(item[1]) or ("", 4.5))[1])
        return min(9.0, 0.16 * len(str(item[1])) + 0.6)

    def _total():
        return sum(_sec(i) for _p, i in head) + sum(_sec(i) for i in tail)
    # 길이를 넘으면 '덜 중요한 줄'부터 덜어낸다 — 팀 흐름(4) → 연승 2번째(3) → 연승 1번째(2).
    # 승률(1)·라인 꼬임(1)은 끝까지 남긴다(꼬임이 이 브리핑에서 제일 쓸모 있다).
    while head and _total() > INGAME_BRIEF_MAX_SEC:
        _pmax = max(p for p, _i in head)
        if _pmax <= 1: break
        for _k in range(len(head) - 1, -1, -1):
            if head[_k][0] == _pmax:
                head.pop(_k); break
    return [i for _p, i in head] + tail, " · ".join(why)

def _brief_play_clip_plan(seq):
    """[v84.07/v84.28] 고른 보이스 팩 클립을 MCI로 재생하고, 뒤따르는 AI 코멘트(text)는 뉴럴 TTS로 읽는다.
       (호출은 브리핑 작업 스레드 — 재생이 끝날 때까지 그 스레드가 기다린다)"""
    played = False
    for item in (seq or []):
        try:
            if item[0] == "clip":
                p = _brief_clip_file(item[1])
                if p and _brief_mci_play(p): played = True
            elif item[0] == "text":
                if _speak_neural_tts(item[1]): played = True
        except Exception as e:
            print(f"[brief] 보이스 클립 한 줄 생략({type(e).__name__}): {item}", flush=True)
    return played

def _brief_game_key(game_id, blue, red, game_seq=0):
    """이 판의 브리핑 키 — gameId 우선, 커스텀게임(gameId=0)은 로스터+게임카운터 해시."""
    gid = str(game_id or "").strip()
    if gid and gid not in ("0", "None"): return "id:" + gid
    ids = sorted(str((p or {}).get("puuid") or "").strip().lower()
                 for p in (list(blue or []) + list(red or [])) if (p or {}).get("puuid"))
    if not ids: return ""
    return "roster:" + hashlib.md5(("|".join(ids) + f"#{int(game_seq or 0)}").encode()).hexdigest()[:12]

def _brief_claim(key):
    """이 판을 브리핑할 권한을 딱 한 번만 얻는다(게임당 1회 · 중복 방지)."""
    if not key: return False
    with _BRIEF_GUARD:
        if key in _BRIEFED_GAMES: return False
        _BRIEFED_GAMES.add(key)
        if len(_BRIEFED_GAMES) > 200:      # 하루 종일 켜 둬도 메모리가 늘지 않게
            _BRIEFED_GAMES.clear(); _BRIEFED_GAMES.add(key)
        return True

def _brief_live_json(path):
    """라이엇 로컬 API(2999) 한 번 읽기 — 실패는 None(조용히)."""
    try:
        r = requests.get("https://127.0.0.1:2999/liveclientdata/" + path, verify=False, timeout=1.5)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None

def _brief_my_side(live):
    """내 진영 — activeplayer 이름을 playerlist 의 ORDER(블루)/CHAOS(레드)와 맞춘다. 모르면 빈 문자열."""
    try:
        k = tnorm(str(_brief_live_json("activeplayername") or ""))
        if k:
            for lp in live or []:
                for cand in ((lp or {}).get("riotIdGameName"), (lp or {}).get("summonerName"), (lp or {}).get("riotId")):
                    if cand and tnorm(cand) == k:
                        t = str((lp or {}).get("team") or "").upper()
                        if t == "ORDER": return "blue"
                        if t == "CHAOS": return "red"
        k2 = tnorm(MY_RIOT_NAME[0])
        if k2:
            with gui_lock:
                for side in ("blue", "red"):
                    for p, _s in (gui_data.get(side) or []):
                        if tnorm((p or {}).get("name") or "") == k2: return side
    except Exception: pass
    return ""

def _brief_prompt_facts(ctx):
    """AI 1문장용 짧은 사실 묶음(프롬프트가 길면 3초 안에 못 끝난다)."""
    ctx = ctx or {}
    my = str(ctx.get("my_side") or "")
    champs = ctx.get("champs") or {}
    enemy = {"blue": "red", "red": "blue"}.get(my, "")
    lines = []
    try:
        if my: lines.append(f"우리 팀 챔프: {', '.join(champs.get(my) or []) or '미상'}")
        if enemy: lines.append(f"상대 챔프: {', '.join(champs.get(enemy) or []) or '미상'}")
        if my:
            rep = _comp_report(list(champs.get(my) or []), list(champs.get(enemy) or []))
            if rep.get("gaps"): lines.append("우리 결핍: " + " / ".join(rep["gaps"]))
            if rep.get("threats"): lines.append("상대 위협: " + " / ".join(rep["threats"]))
        entries = list(ctx.get(my) or []) if my else []
        hot = [f"{_brief_base_name(p)} {_brief_sv(s)}연승" for p, s in entries if _brief_sv(s) >= 3]
        cold = [f"{_brief_base_name(p)} {-_brief_sv(s)}연패" for p, s in entries if _brief_sv(s) <= -3]
        if hot: lines.append("우리 팀 연승: " + ", ".join(hot[:2]))
        if cold: lines.append("우리 팀 연패: " + ", ".join(cold[:2]))
    except Exception: pass
    return "\n".join(lines)[:900] or "내전 시작"

def _brief_ai_comment(ctx):
    """게임 시작 전략 코멘트 — 스해분PRO 구독 토큰이면 봇 서버(방안 2), 호스트 Claude 키면 로컬 Claude.
       권한(토큰·호스트 키)이 없으면 조용히 빈 문자열 → 기존 규칙 기반 방향 클립으로 폴백."""
    try:
        pl = _brief_pro_payload(ctx, event="start")
        return _brief_pro_ai_comment(pl, who=(ctx or {}).get("my_puuid") or "")
    except Exception as e:
        print(f"[brief] AI 코멘트 생략({type(e).__name__}) — 규칙 기반 방향성으로 대체", flush=True)
        return ""


# ────────────────────────────────────────────────
# 🧠 [v84.28] 스해분PRO 인게임 AI 브리핑 (방안 2+3)
#   · 구독 토큰(스해분PRO 권한) → 봇 서버 POST /pro/ingame_brief (게임 시작 맞춤 전략 코멘트 + 오브젝트 콜)
#   · 토큰 없이 호스트 Claude 키(claude_key.txt)만 있으면 같은 내용을 로컬 Claude 로 생성(개발/운영 PC)
#   · 둘 다 없으면 조용히 비활성 — 기존 규칙 기반 클립 브리핑만 유지한다.
INGAME_BRIEF_AI_MAX_CHARS = 160
INGAME_OBJ_CALL_MAX_CHARS = 90
INGAME_OBJ_LEAD_SEC = 45           # 오브젝트 스폰 N초 전에 콜
# Patch 26.x(2026 시즌) 첫 스폰 시각(초). 시즌이 바뀌면 이 표만 고치면 된다.
INGAME_OBJ_TIMERS = (
    ("dragon", "dragon", 300, "첫 드래곤"),
    ("voidgrubs", "voidgrubs", 480, "첫 공허유충"),
    ("herald", "herald", 900, "전령"),
    ("baron", "baron", 1200, "바론"),
)
_PRO_BRIEF_URL = "https://hth3thmujs.apps.bot-hosting.cloud/pro/ingame_brief"
_PRO_BRIEF_SPELL_KEYS = (
    ("SummonerFlash", "점멸"), ("SummonerDot", "점화"), ("SummonerTeleport", "순간이동"),
    ("SummonerHeal", "회복"), ("SummonerBarrier", "보호막"), ("SummonerExhaust", "탈진"),
    ("SummonerBoost", "정화"), ("SummonerSmite", "강타"), ("SummonerHaste", "유체화"),
    ("SummonerMana", "총명함"), ("SummonerSnowball", "표창"),
)
_PRO_BRIEF_SPELL_DISPLAY = {"Flash": "점멸", "Ignite": "점화", "Teleport": "순간이동", "Heal": "회복",
                            "Barrier": "보호막", "Exhaust": "탈진", "Cleanse": "정화", "Smite": "강타",
                            "Ghost": "유체화", "Clarity": "총명함", "Mark": "표창", "Snowball": "표창"}
_BRIEF_VOICE_STYLE_LOCAL = {
    "ari": "아리 보이스: 밝고 장난기 있게, 친근하게 살짝 놀리는 듯한 말투(~잖아요, ~해요!).",
    "hee": "Heeッ 보이스: 톡톡 튀고 장난스러운 말투.",
    "gyeoul": "겨울 보이스: 시크하고 담백하게, 핵심만 툭 던지는 말투.",
    "default": "기본(하윤) 보이스: 차분하고 다정한 코치 말투.",
}
_BRIEF_CTX = {}                    # 이번 판 브리핑 ctx(오브젝트 콜이 재사용)
_OBJ_SAID = set()                  # "게임키|오브젝트" — 한 판에 오브젝트마다 딱 1번
_OBJ_GUARD = threading.Lock()
_OBJ_STATE = {"pending": False, "last_try": 0.0}


def _brief_live_spells(lp):
    """라이브 playerlist summonerSpells → 한글 스펠 이름 목록(점멸·점화… 최대 2개)."""
    out = []
    try:
        sp = (lp or {}).get("summonerSpells") or {}
        slots = []
        if isinstance(sp, dict):
            slots = [sp.get("summonerSpellOne") or {}, sp.get("summonerSpellTwo") or {}]
        elif isinstance(sp, list):
            slots = list(sp)
        for sl in slots:
            if isinstance(sl, dict):
                raw = str(sl.get("rawDisplayName") or "")
                disp = str(sl.get("displayName") or "")
            else:
                raw, disp = str(sl or ""), ""
            ko = ""
            for key, name in _PRO_BRIEF_SPELL_KEYS:
                if key in raw:
                    ko = name; break
            if not ko and disp:
                ko = _PRO_BRIEF_SPELL_DISPLAY.get(disp.split("_")[-1], "")
            if ko and ko not in out: out.append(ko)
    except Exception:
        pass
    return out[:2]


def _brief_my_live(live, my_puuid="", my_name=""):
    """내 라이브 항목 찾기 — puuid 우선, 없으면 activeplayer/내 롤닉."""
    pu = str(my_puuid or "").strip().lower()
    if pu:
        for lp in live or []:
            if str((lp or {}).get("puuid") or "").strip().lower() == pu:
                return lp
    keys = set()
    cand = list(my_name) if isinstance(my_name, (list, tuple)) else [my_name]
    for v in cand:
        k = tnorm(v or "")
        if k: keys.add(k)
    if not keys:
        try:
            k = tnorm(str(_brief_live_json("activeplayername") or ""))
            if k: keys.add(k)
        except Exception:
            pass
    for lp in live or []:
        for f in ("riotIdGameName", "summonerName", "riotId"):
            k = tnorm((lp or {}).get(f) or "")
            if k and k in keys: return lp
    return None


def _brief_pro_payload(ctx, event="start", objective=None):
    """브리핑 ctx → 봇 /pro/ingame_brief 요청 본문(토큰 제외). 테스트 대상(순수에 가까움)."""
    ctx = ctx or {}
    my = str(ctx.get("my_side") or "")
    enemy = {"blue": "red", "red": "blue"}.get(my, "")
    champs = ctx.get("champs") or {}
    live = list(ctx.get("live") or [])
    me_lp = _brief_my_live(live, ctx.get("my_puuid") or "")
    me_champ, me_pos, me_spells = "", "", []
    if me_lp:
        me_champ = _brief_champ_kor((me_lp or {}).get("championName") or "")
        me_pos = _brief_pos_norm(_brief_live_pos(me_lp))
        me_spells = _brief_live_spells(me_lp)
    lane = {}
    if me_lp and me_pos:
        me_team = str((me_lp or {}).get("team") or "").upper()
        for lp in live:
            if lp is me_lp: continue
            if str((lp or {}).get("team") or "").upper() == me_team: continue
            if _brief_pos_norm(_brief_live_pos(lp)) == me_pos:
                lc = _brief_champ_kor((lp or {}).get("championName") or "")
                ln = str((lp or {}).get("riotIdGameName") or (lp or {}).get("summonerName") or "").split("#")[0].strip()
                lane = {"name": ln, "champion": lc, "position": me_pos, "spells": _brief_live_spells(lp)}
                break
    twist = None
    if enemy and live:
        cidx = ctx.get("cidx") or {}
        entries = list(ctx.get(enemy) or [])
        for lp in live:
            t = str((lp or {}).get("team") or "").upper()
            side = "blue" if t == "ORDER" else ("red" if t == "CHAOS" else "")
            if side != enemy: continue
            hit = _brief_match_live(lp, entries)
            if not hit: continue
            actual = _brief_pos_norm(_brief_live_pos(lp))
            main = _brief_pos_norm(_brief_main_pos(hit[0], cidx))
            if actual and main and actual != main:
                twist = {"name": _brief_base_name(hit[0]), "role": actual, "main": main}
                break
    streaks = []
    for side_key, entries in (("blue", ctx.get("blue") or []), ("red", ctx.get("red") or [])):
        who = "enemy" if side_key == enemy else "ally"
        for p, s in (entries or []):
            sv = _brief_sv(s)
            if abs(sv) < 3: continue
            nm = _brief_base_name(p)
            if not nm: continue
            streaks.append({"side": who, "name": nm, "n": abs(sv), "kind": "win" if sv > 0 else "lose"})
    streaks.sort(key=lambda x: (0 if (x["side"] == "enemy" and x["kind"] == "win") else
                                1 if (x["side"] == "ally" and x["kind"] == "lose") else 2, -x["n"]))
    gaps, threats = [], []
    try:
        if my and (champs.get(my) or champs.get(enemy)):
            rep = _comp_report(list(champs.get(my) or []), list(champs.get(enemy) or []))
            gaps = [str(x)[:60] for x in (rep.get("gaps") or [])][:2]
            threats = [str(x)[:60] for x in (rep.get("threats") or [])][:2]
    except Exception:
        pass
    pack = "default"
    try:
        k = _voice_pack_key()
        pack = "gyeoul" if k == "winter" else (k if k in ("ari", "hee") else "default")
    except Exception:
        pass
    out = {
        "event": "objective" if str(event).lower() == "objective" else "start",
        "voice_pack": pack, "my_side": my, "blue_wr": ctx.get("blue_wr"),
        "me": {"champion": me_champ, "position": me_pos, "spells": me_spells, "lane_enemy": lane},
        "ally_champs": [str(x) for x in (champs.get(my) or [])][:5] if my else [],
        "enemy_champs": [str(x) for x in (champs.get(enemy) or [])][:5] if enemy else [],
        "enemy_twist": twist, "streaks": streaks[:4], "gaps": gaps, "threats": threats,
        "game_time": ctx.get("game_time"),
    }
    if out["event"] == "objective":
        out["objective"] = dict(objective or {})
    return out


def _brief_clean_ai(txt, cap=160):
    """AI 응답 정리 — 마크다운·따옴표·줄바꿈 제거, 상한에서 문장 경계로 자른다."""
    t = re.sub(r"```.*?```", " ", str(txt or ""), flags=re.S)
    t = re.sub(r"[*_`#>]", "", t)
    t = re.sub(r"[\"'“”‘’「」]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"^(?:답변|코멘트|브리핑|전략)\s*[:：]\s*", "", t)
    cap = max(20, int(cap or 160))
    if len(t) > cap:
        cut = t[:cap]
        k = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        if k >= int(cap * 0.55): t = cut[:k + 1].strip()
        elif cut.rstrip().endswith((".", "!", "?")): t = cut.rstrip()
        else:
            sp = cut.rfind(" ")
            t = (cut[:sp] if sp >= int(cap * 0.6) else cut).strip().rstrip(",;·")
    return t.strip()


def _brief_host_prompt(payload):
    """[호스트 로컬 Claude용] payload → (system, user). 봇 서버 프롬프트와 같은 규칙."""
    p = payload or {}
    ev = str(p.get("event") or "start")
    style = _BRIEF_VOICE_STYLE_LOCAL.get(str(p.get("voice_pack") or "default"), _BRIEF_VOICE_STYLE_LOCAL["default"])
    me = p.get("me") or {}
    lane = me.get("lane_enemy") or {}
    lines = []
    if ev == "objective":
        obj = p.get("objective") or {}
        sec = obj.get("seconds")
        lines.append(f"[이벤트] 오브젝트 콜 — 대상: {obj.get('label') or obj.get('type') or '오브젝트'}"
                     + (f", 스폰까지 {int(sec)}초" if sec is not None else ""))
        system = ("너는 리그 오브 레전드 내전 인게임 코치다. 곧 나올 오브젝트 직전 팀원에게 건네는 짧은 음성 콜을 만들어라.\n"
                  "한국어 구어체 1문장, 90자 이내, 해요체. 지금 당장 할 행동(라인 정리→합류, 와드, 강타/스킬)만 구체적으로. "
                  "이모지·마크다운·따옴표·설명 금지. 주어진 사실만.\n"
                  f"- 말투 — {style}")
    else:
        lines.append("[이벤트] 게임 시작 브리핑")
        system = ("너는 리그 오브 레전드 내전 인게임 코치다. 게임 시작 순간 팀원에게 건네는 음성 전략 브리핑을 만들어라.\n"
                  "한국어 구어체 1~2문장, 공백 포함 160자 이내, 해요체, 쉼표 호흡. 가장 쓸모 있는 것 두 가지만: 내 챔프·맞라이너 챔프/스펠·"
                  "상대 주라인 꼬임·조합 갭/위협·연승/연패. 주어진 사실만, 뻔한 말 금지. 이모지·마크다운·따옴표·목록·설명 금지.\n"
                  f"- 말투 — {style}")
    if me.get("champion") or me.get("position"):
        lines.append(f"[내 챔프] {me.get('champion') or '미상'} · 포지션 {me.get('position') or '미상'} · 스펠 {'/'.join(me.get('spells') or []) or '미상'}")
    if lane.get("champion") or lane.get("name"):
        lines.append(f"[맞라이너] {lane.get('champion') or '미상'}"
                     + (f" ({lane.get('position')})" if lane.get("position") else "")
                     + f" · 스펠 {'/'.join(lane.get('spells') or []) or '미상'}"
                     + (f" · 닉 {lane.get('name')}" if lane.get("name") else ""))
    if p.get("ally_champs"): lines.append("[우리 팀 조합] " + ", ".join(p.get("ally_champs") or []))
    if p.get("enemy_champs"): lines.append("[상대 팀 조합] " + ", ".join(p.get("enemy_champs") or []))
    tw = p.get("enemy_twist") or {}
    if tw and (tw.get("role") or tw.get("main")):
        lines.append(f"[상대 라인 꼬임] 상대 {tw.get('role','')} {tw.get('name','')}님의 주라인 {tw.get('main','')} → 이번 판 {tw.get('role','')}")
    if p.get("streaks"):
        lines.append("[연승/연패] " + ", ".join(
            f"{'상대' if s.get('side') == 'enemy' else '우리'} {s.get('name')} {s.get('n')}"
            f"{'연승' if s.get('kind') == 'win' else '연패'}" for s in (p.get("streaks") or [])))
    if p.get("gaps"): lines.append("[우리 조합 결핍] " + " / ".join(p.get("gaps") or []))
    if p.get("threats"): lines.append("[상대 위협] " + " / ".join(p.get("threats") or []))
    return system, "\n".join(lines)[:1200] or "내전 게임 시작"


def _brief_host_ai(system, user, max_tokens=240, cap=160):
    """[호스트 전용] claude_key.txt 가 있는 PC — 같은 내용을 로컬 Claude 로 만든다(구독 토큰 없이 개발/운영용)."""
    try: key = load_claude_key()
    except Exception: key = None
    if not key: return ""
    try:
        import anthropic
    except Exception:
        return ""
    try:
        cl = anthropic.Anthropic(api_key=key, timeout=4.0, max_retries=0)
        r = cl.messages.create(model=DRAFT_MODEL, max_tokens=int(max_tokens),
                               system=system, messages=[{"role": "user", "content": user}])
        t = "".join(str(getattr(b, "text", "") or "") for b in (getattr(r, "content", None) or [])).strip()
        return _brief_clean_ai(t, cap)
    except Exception as e:
        print(f"[brief] 호스트 AI 코멘트 생략({type(e).__name__})", flush=True)
        return ""


def _pro_ingame_brief_request(payload, who="", timeout=6.0):
    """봇 서버 /pro/ingame_brief 호출 — 스해분PRO 구독 토큰이 없으면 아무것도 안 한다(조용히)."""
    try: tok = _coach_token()
    except Exception: tok = None
    if not tok: return ""
    try:
        body = dict(payload or {}); body["token"] = tok; body["who"] = str(who or "")
        r = requests.post(_PRO_BRIEF_URL, json=body, timeout=timeout)
        if r.status_code != 200:
            print(f"[brief] 스해분PRO 서버 응답 {r.status_code} — 이번 브리핑은 서버 코멘트 생략", flush=True)
            return ""
        j = r.json() if r.content else {}
        return str((j or {}).get("text") or "").strip()
    except Exception as e:
        print(f"[brief] 스해분PRO 서버 호출 실패({type(e).__name__}) — 조용히 생략", flush=True)
        return ""


def _brief_has_ai_access():
    """스해분PRO 구독 토큰 또는 호스트 Claude 키가 있는지 — 없으면 새 AI 브리핑·오브젝트 콜은 조용히 비활성."""
    try:
        if _coach_token(): return True
    except Exception:
        pass
    try:
        return bool(load_claude_key())
    except Exception:
        return False


def _brief_pro_ai_comment(payload, who=""):
    """스해분PRO 권한(구독 토큰)이 있으면 봇 서버, 호스트 키만 있으면 로컬 Claude. 둘 다 없으면 빈 문자열."""
    try:
        cap = INGAME_OBJ_CALL_MAX_CHARS if str((payload or {}).get("event") or "") == "objective" else INGAME_BRIEF_AI_MAX_CHARS
        if _coach_token():
            out = _brief_clean_ai(_pro_ingame_brief_request(payload, who=who), cap)
            if out: return out
        if load_claude_key():      # 호스트(개발/운영 PC) — 토큰이 없거나 서버가 안 될 때도 같은 내용을 로컬로
            sy, usr = _brief_host_prompt(payload)
            return _brief_host_ai(sy, usr, 240 if cap > 100 else 120, cap)
        return ""
    except Exception:
        return ""


def _brief_objective_call(ctx, objective, who=""):
    """오브젝트 직전 짧은 콜 문장 — 권한 없으면 빈 문자열."""
    try:
        pl = _brief_pro_payload(ctx, event="objective", objective=objective)
        return _brief_pro_ai_comment(pl, who=who)[:INGAME_OBJ_CALL_MAX_CHARS]
    except Exception:
        return ""


def _brief_objective_due(gt, said=None):
    """지금 시각(초) 기준 45초 안에 스폰하는 오브젝트 — 이미 콜한 키는 뺀다."""
    out = []
    try: g = float(gt)
    except Exception:
        return out
    said = set(said or ())
    for key, typ, spawn, label in INGAME_OBJ_TIMERS:
        left = spawn - g
        if 0 < left <= INGAME_OBJ_LEAD_SEC and key not in said:
            out.append({"key": key, "type": typ, "label": label, "seconds": int(round(left)), "spawn": spawn})
    return out


def _brief_obj_claim(game_key, obj_key):
    """한 판의 오브젝트 콜을 딱 한 번만 — game_key|obj_key 로 중복을 막는다."""
    k = f"{game_key}|{obj_key}"
    with _OBJ_GUARD:
        if k in _OBJ_SAID: return False
        _OBJ_SAID.add(k)
        if len(_OBJ_SAID) > 300:
            _OBJ_SAID.clear(); _OBJ_SAID.add(k)
        return True


def _ingame_objective_worker(game_key):
    """인게임 중 게임 시각을 읽어, 첫 드래곤·공허유충·전령·바론 45초 전에 짧은 콜을 1회씩 읽는다."""
    try:
        if not _brief_has_ai_access(): return
        gs = _brief_live_json("gamestats") or {}
        try: gt = float(gs.get("gameTime"))
        except Exception: gt = None
        if gt is None: return
        said = {k.split("|", 1)[1] for k in list(_OBJ_SAID) if k.startswith(str(game_key) + "|")}
        due = _brief_objective_due(gt, said)
        if not due: return
        ctx = dict(_BRIEF_CTX) if _BRIEF_CTX else {}
        ctx["game_time"] = gt
        if not ctx.get("my_side") or not ctx.get("live"):
            live = _brief_live_json("playerlist") or []
            if isinstance(live, list) and live:
                ctx["live"] = live
                if not ctx.get("my_side"): ctx["my_side"] = _brief_my_side(live)
                if not ctx.get("champs"):
                    ch = {"blue": [], "red": []}
                    for lp in live:
                        sd = "blue" if str((lp or {}).get("team") or "").upper() == "ORDER" else "red"
                        k = _brief_champ_kor((lp or {}).get("championName") or "")
                        if k: ch[sd].append(k)
                    ctx["champs"] = ch
                if not ctx.get("blue") and not ctx.get("red"):
                    try:
                        with gui_lock:
                            ctx["blue"] = list(gui_data.get("blue") or [])
                            ctx["red"] = list(gui_data.get("red") or [])
                    except Exception:
                        pass
        for ob in due:
            if not _brief_obj_claim(game_key, ob["key"]): continue
            payload_obj = {"type": ob["type"], "label": ob["label"], "seconds": ob["seconds"]}
            try: line = _brief_objective_call(ctx, payload_obj, who=ctx.get("my_puuid") or "")
            except Exception: line = ""
            if not line: continue
            print(f"[brief] 오브젝트 콜 · {ob['label']} {ob['seconds']}초 전 → {line}", flush=True)
            _speak_neural_tts(line)
    except Exception as e:
        print(f"[brief] 오브젝트 콜 예외(무시): {type(e).__name__} {e}", flush=True)
    finally:
        try:
            with _OBJ_GUARD: _OBJ_STATE["pending"] = False
        except Exception: pass


def _ingame_objective_tick(game_id=None, blue=None, red=None, game_seq=0, phase="", my_puuid="", lock_champs=None):
    """LCU 폴링 루프가 InProgress 에서 호출 — 스레드만 띄운다(절대 기다리지 않음).
       권한(스해분PRO 토큰·호스트 키)이 없으면 스레드조차 띄우지 않고 'off'."""
    try:
        if not bool(APP_CONFIG.get("ingame_tts_briefing", True)): return "off"
        if _voice_vol("brief_volume") <= 0: return "off"
        if not _brief_has_ai_access(): return "off"
        key = _brief_game_key(game_id, blue, red, game_seq)
        if not key: return "none"
        with _OBJ_GUARD:
            if _OBJ_STATE["pending"]: return "busy"
            now = time.time()
            if now - float(_OBJ_STATE.get("last_try") or 0) < 4.0: return "throttled"
            _OBJ_STATE["last_try"] = now
            _OBJ_STATE["pending"] = True
        threading.Thread(target=_ingame_objective_worker, args=(key,), daemon=True).start()
        return "started"
    except Exception as e:
        try:
            with _OBJ_GUARD: _OBJ_STATE["pending"] = False
        except Exception: pass
        print(f"[brief] 오브젝트 tick 예외(무시): {type(e).__name__} {e}", flush=True)
        return "error"


def _brief_mci_play(path, vol=None):
    """Windows 내장 MCI 로 mp3 직접 재생(ffmpeg 불필요). 재생이 끝날 때까지 이 스레드에서 기다린다.
       [v84.17] vol(0~100, 없으면 설정 brief_volume) 적용 · 0 이면 재생하지 않고 '재생한 셈'(True)."""
    _pct = _voice_vol("brief_volume", vol)
    if _pct <= 0: return True
    try:
        winmm = ctypes.windll.winmm
        winmm.mciSendStringW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
        winmm.mciSendStringW.restype = ctypes.c_uint
        with _BRIEF_GUARD:
            _BRIEF_TAG[0] += 1
            alias = f"ib{os.getpid() % 10000}_{_BRIEF_TAG[0] % 1000}"
        def cmd(text):
            return winmm.mciSendStringW(text, None, 0, None)
        err = cmd(f'open "{path}" type mpegvideo alias {alias}')
        if err:   # mpegvideo 별칭이 없는 구성 — 확장자로 열기
            err = cmd(f'open "{path}" alias {alias}')
        if err:
            print(f"[brief] MCI open 실패(code {err}) — 음성 생략", flush=True)
            return False
        try:
            _mci_set_volume(cmd, alias, _pct)
            cmd(f"play {alias} wait")
        finally:
            cmd(f"close {alias}")
        try: _voice_play_bump()          # 🎙 [v84.03] 브리핑 클립 실제 재생 카운트
        except Exception: pass
        return True
    except Exception as e:
        print(f"[brief] MCI 재생 실패(무시): {type(e).__name__} {e}", flush=True)
        return False

def _speak_neural_tts(text):
    """edge-tts 로 mp3 생성 → MCI 로 재생 → 임시파일 삭제. 실패는 조용히 False(크래시·루프 정지 금지)."""
    txt = re.sub(r"\s+", " ", str(text or "")).strip()
    if not txt: return False
    if os.name != "nt":
        print("[brief] Windows 가 아니어서 음성 재생 생략", flush=True)
        return False
    tmp = None
    try:
        # 🧯 PyInstaller(frozen) 환경에서 CA 번들이 없으면 edge-tts(aiohttp) TLS 가 실패해 음성만 조용히 막힌다.
        #    SSL_CERT_FILE 이 비어 있을 때만 certifi 기본 번들로 보정한다(설정을 덮어쓰지 않음).
        try:
            if not os.environ.get("SSL_CERT_FILE"):
                import certifi
                os.environ["SSL_CERT_FILE"] = certifi.where()
        except Exception: pass
        try:
            import asyncio
            import edge_tts
        except Exception as e:
            print(f"[brief] edge-tts 없음 — 음성 생략({type(e).__name__}) — pip install edge-tts", flush=True)
            return False
        fd, tmp = tempfile.mkstemp(prefix="ingame_brief_", suffix=".mp3")
        os.close(fd)
        async def _gen():
            com = edge_tts.Communicate(txt, INGAME_TTS_VOICE, rate=INGAME_TTS_RATE, pitch=INGAME_TTS_PITCH)
            await com.save(tmp)
        asyncio.run(_gen())
        if not os.path.exists(tmp) or os.path.getsize(tmp) < 1024:
            print("[brief] TTS 파일이 비었습니다 — 음성 생략", flush=True)
            return False
        return _brief_mci_play(tmp)
    except Exception as e:
        print(f"[brief] TTS 실패(무시): {type(e).__name__} {str(e)[:160]}", flush=True)
        return False
    finally:
        try:
            if tmp and os.path.exists(tmp): os.remove(tmp)
        except Exception: pass

def _brief_champ_by_id(cid):
    """LCU 확정 championId → 한글 챔프명(공백 유지 표기 우선 · 없으면 숫자맵). 모르면 ''."""
    try:
        cid = int(cid or 0)
    except Exception:
        return ""
    if cid <= 0: return ""
    try:
        kor = str((global_champ_map.get(cid) or {}).get("kor") or "")
        if kor: return kor
    except Exception: pass
    try: return str(GLOBAL_NUMERIC_CHAMP_MAP.get(cid) or "")
    except Exception: return ""

def _brief_pseudo_live(blue, red, lock_champs=None, lock_spells=None):
    """로딩창(GameStart)엔 2999 라이브 API 가 아직 응답하지 않는다 — LCU 로스터·확정 픽·스펠로
       liveclientdata/playerlist 와 같은 모양을 만들어 브리핑 로직을 그대로 태운다.
       포지션은 밴픽에서 확정된 chosen_pos_icon(없으면 'NONE'→빈 값=라인 꼬임 판정 생략).
       [v84.28b] lock_spells = {puuid: {spell1Id, spell2Id}} (또는 (s1,s2)) → summonerSpells 모양으로.
       로딩창 브리핑에서도 맞라이너 스펠(점화·순간이동…)을 말하기 위해서다."""
    lock = lock_champs or {}
    lsp = lock_spells or {}
    out = []
    for side_key, entries in (("blue", blue), ("red", red)):
        for p in entries or []:
            if not isinstance(p, dict): continue
            pos = str(p.get("chosen_pos_icon") or "").upper()
            pu = str(p.get("puuid") or "").strip().lower()
            try: kor = _brief_champ_by_id(lock.get(pu))
            except Exception: kor = ""
            spells = {}
            try:
                sp = lsp.get(pu)
                s1 = s2 = 0
                if isinstance(sp, dict):
                    s1, s2 = int(sp.get("spell1Id") or 0), int(sp.get("spell2Id") or 0)
                elif isinstance(sp, (list, tuple)) and len(sp) >= 2:
                    s1, s2 = int(sp[0] or 0), int(sp[1] or 0)
                if not (s1 or s2):
                    s1, s2 = int(p.get("spell1Id") or 0), int(p.get("spell2Id") or 0)
                k1 = _LCU_BF_SPELL.get(s1, "") if s1 else ""
                k2 = _LCU_BF_SPELL.get(s2, "") if s2 else ""
                if k1: spells["summonerSpellOne"] = {"rawDisplayName": k1}
                if k2: spells["summonerSpellTwo"] = {"rawDisplayName": k2}
            except Exception:
                spells = {}
            out.append({"summonerName": _brief_base_name(p), "riotIdGameName": _brief_base_name(p),
                        "puuid": p.get("puuid") or "",
                        "team": "ORDER" if side_key == "blue" else "CHAOS",
                        "position": pos if pos in _BRIEF_POS_KO else "",
                        "championName": kor, "summonerSpells": spells})
    return out

def _ingame_briefing_worker(key, blue, red, phase="", my_puuid="", lock_champs=None, lock_spells=None):
    """브리핑 생성·재생(데몬 스레드).
       [v83.83] 로딩창(GameStart)에서 부른다 — 2999 라이브 API 가 없어도 LCU 로스터·확정 픽만으로 말한다.
       자료가 정말 없을 때만 스스로 물러나 다음 폴링에서 재시도한다."""
    try:
        if not bool(APP_CONFIG.get("ingame_tts_briefing", True)): return
        roster = [(p, "blue") for p in (blue or [])] + [(p, "red") for p in (red or [])]
        lock = {}
        for _k, _v in (lock_champs or {}).items():
            try: _cid = int(_v or 0)
            except Exception: _cid = 0
            if _cid > 0: lock[str(_k or "").strip().lower()] = _cid
        lspells = {}
        for _k, _v in (lock_spells or {}).items():
            if _v: lspells[str(_k or "").strip().lower()] = _v
        live = _brief_live_json("playerlist")
        live = list(live) if isinstance(live, list) else []
        if not live:
            # 🎙 [v83.83] 로딩창은 라이브 API 가 없다 — LCU 로스터(확정 픽·스펠 포함)로 조립해 로딩 중에 읽는다.
            live = _brief_pseudo_live(blue, red, lock, lspells)
            if live:
                print(f"[brief] 라이브 API 없음({phase or '?'}) — LCU 로스터 {len(live)}명으로 브리핑 조립", flush=True)
        if not live:
            print("[brief] 인게임 플레이어 목록 없음 — 다음 폴링에서 재시도", flush=True)
            return
        # 🎭 라이브에 챔프가 비어 있으면 LCU 확정 픽으로 채운다(변신·늦게 켠 판 보정)
        if lock:
            for lp in live:
                if not isinstance(lp, dict): continue
                if _brief_champ_kor(lp.get("championName") or ""): continue
                pu = str(lp.get("puuid") or "").strip().lower()
                if not pu:
                    hit = _brief_match_live(lp, roster)
                    pu = str((hit[0] or {}).get("puuid") or "").strip().lower() if hit else ""
                if not pu: continue
                kor = _brief_champ_by_id(lock.get(pu))
                if kor: lp["championName"] = kor
        # 로딩 중엔 챔프가 덜 차 있다 — 다 찰 때까지 미룬다(판당 1회라 이때 읽어야 제대로 읽는다)
        with_champ = sum(1 for lp in live if _brief_champ_kor((lp or {}).get("championName") or ""))
        need_champ = min(INGAME_BRIEF_MIN_CHAMPS, len(live))
        if with_champ < need_champ:
            # 왜 시작 못 했는지 1회만 남긴다(매 틱 스팸 금지) — 같은 판에서 인원이 바뀔 때 다시 한 줄
            try:
                if _BRIEF_STATE.get("champ_wait") != (key, with_champ):
                    _BRIEF_STATE["champ_wait"] = (key, with_champ)
                    _names = [str((lp or {}).get("championName") or "") for lp in live[:3]]
                    print(f"[brief] 챔프 {with_champ}/{len(live)}명만 인식(필요 {need_champ}) — 다음 폴링에서 재시도 · 예: {_names}", flush=True)
            except Exception: pass
            return
        gs = _brief_live_json("gamestats") or {}
        try: gt = float(gs.get("gameTime"))
        except Exception: gt = None
        if gt is not None and gt > INGAME_BRIEF_MAX_GAMETIME:
            _brief_claim(key)          # 이미 한참 지난 판 — 브리핑하지 않고 재시도만 멈춘다
            print(f"[brief] 인게임 {int(gt)}초 — 시간이 지나 생략", flush=True)
            return
        if not _brief_claim(key): return
        my_side = _brief_my_side(live)
        if not my_side and my_puuid:      # 🎙 로딩창엔 activeplayer 도 없다 — LCU 내 PUUID 로 진영을 찾는다
            _mp = str(my_puuid or "").strip().lower()
            for _side, _entries in (("blue", blue), ("red", red)):
                if any(str((p or {}).get("puuid") or "").strip().lower() == _mp for p in (_entries or [])):
                    my_side = _side; break
        with gui_lock:
            gui_blue = list(gui_data.get("blue") or [])
            gui_red = list(gui_data.get("red") or [])
            try: blue_wr = int(gui_data.get("blue_win_rate") or 50)
            except Exception: blue_wr = 50
        if not gui_blue and not gui_red:      # 밴픽 화면을 못 본 경우(늦게 켬) — 로스터만으로
            gui_blue = [(p, {}) for p in (blue or [])]
            gui_red = [(p, {}) for p in (red or [])]
        champs = {"blue": [], "red": []}
        for lp in live:
            side = "blue" if str((lp or {}).get("team") or "").upper() == "ORDER" else "red"
            ch = _brief_champ_kor((lp or {}).get("championName") or "")
            if ch: champs[side].append(ch)
        try: cidx = _clan_index()
        except Exception: cidx = None
        ctx = {"my_side": my_side, "blue": gui_blue, "red": gui_red, "live": live,
               "blue_wr": blue_wr, "champs": champs, "cidx": cidx, "ai_comment": "",
               "my_puuid": my_puuid, "game_time": gt}
        try:
            _BRIEF_CTX.clear(); _BRIEF_CTX.update(ctx)      # 오브젝트 콜이 이 판 ctx 를 재사용
        except Exception: pass
        try: ctx["ai_comment"] = _brief_ai_comment(ctx)
        except Exception: ctx["ai_comment"] = ""
        lines = _brief_trim(_build_ingame_briefing(ctx))
        if not lines:
            print("[brief] 브리핑 내용이 없어 생략", flush=True)
            return
        text = " ".join(lines)
        print(f"[brief] {key} ({'-' if gt is None else int(gt)}s / {my_side or '진영미상'}) → {text}", flush=True)
        # 🎙 [v83.98] 아리 음성 42종 우선 — 파일이 없거나 전부 재생 실패하면 기존 뉴럴 TTS 로 그대로 읽는다
        if bool(APP_CONFIG.get("ingame_brief_ari", True)):
            try: seq, why = _build_brief_clip_plan(ctx)
            except Exception as e:
                seq, why = [], ""
                print(f"[brief] 아리 음성 선택 실패(무시): {type(e).__name__} {e}", flush=True)
            if seq:
                print(f"[brief] 아리 음성 {len(seq)}줄 · {why}", flush=True)
                if _brief_play_clip_plan(seq): return
                print("[brief] 아리 음성 재생 실패 — 뉴럴 TTS 로 대체", flush=True)
        _speak_neural_tts(text)
    except Exception as e:
        print(f"[brief] worker 예외(무시): {type(e).__name__} {e}", flush=True)
    finally:
        try:
            with _BRIEF_GUARD: _BRIEF_STATE["pending"] = False
        except Exception: pass

def _ingame_briefing_tick(game_id=None, blue=None, red=None, game_seq=0, phase="", my_puuid="", lock_champs=None, lock_spells=None):
    """LCU 폴링 루프가 인게임 중 호출 — 여기서는 스레드만 띄우고 절대 기다리지 않는다.
       [v83.83] GameStart(로딩창)에서도 부른다 — 로딩 중에 말해야 게임 시작 뒤에 늦게 들리지 않는다.
       반환값은 로그·테스트용: off/설정꺼짐 · none/키없음 · done/이미함 · busy/진행중 · throttled/방금시도 · started."""
    try:
        if not bool(APP_CONFIG.get("ingame_tts_briefing", True)): return "off"
        if _voice_vol("brief_volume") <= 0: return "off"   # 🔊 [v84.17] 볼륨 0 = 꺼짐과 같다
        key = _brief_game_key(game_id, blue, red, game_seq)
        if not key: return "none"
        with _BRIEF_GUARD:
            if key in _BRIEFED_GAMES: return "done"
            if _BRIEF_STATE["pending"]: return "busy"
            now = time.time()
            if now - float(_BRIEF_STATE.get("last_try") or 0) < 5.0: return "throttled"
            _BRIEF_STATE["last_try"] = now
            _BRIEF_STATE["pending"] = True
        threading.Thread(target=_ingame_briefing_worker,
                         args=(key, list(blue or []), list(red or []), phase, my_puuid, dict(lock_champs or {}), dict(lock_spells or {})),
                         daemon=True).start()
        return "started"
    except Exception as e:
        try:
            with _BRIEF_GUARD: _BRIEF_STATE["pending"] = False
        except Exception: pass
        print(f"[brief] tick 예외(무시): {type(e).__name__} {e}", flush=True)
        return "error"

def lcu_core_backend_loop():
    global gui_data, global_captured_bans, global_user_ban_map, frozen_user_bans, global_spreadsheet, frozen_bans_str, global_ingame_names, global_puuid_fallback_map, PATCH_VERSION_SHORT, has_logged_execution, global_discord_id, global_pick_order_map, frozen_pick_order, global_lock_champ_map, frozen_lock_champ
    # 🚀 [v83.86] 여기서 아무것도 기다리지 않는다.
    #   예전: pid%25(0~24초) 지터로 멈춘 뒤 connect_sheet() 를 동기 대기 → LCU 탐색·상태 갱신 시작이 최대 30초 밀렸다.
    #   지금: LCU 폴링이 0초에 바로 시작하고, 시트 연결(+호스트 HOF 프리로드)은 백그라운드 워커가 동시에 진행한다.
    #   여러 명이 동시에 켤 때의 시트 API 버스트는 connect_sheet 자체의 재시도 지터 + 실패 백오프(+인스턴스 지터)가 흡수한다.
    try: _kick_sheet_connect("start", force=True)
    except Exception: pass

    champ_map = {}
    last_lobby_fingerprint, last_chat_game_id = "", ""
    recorded_game_ids = set()
    appended_game_ids = set()            # 🔒 [중복방지] 이 인스턴스가 '실제로 append'한 게임ID(=기록 주체) → 웹훅도 이 인스턴스만 발송
    posted_game_ids = set()              # 🔔 [웹훅] 이 인스턴스가 결과 웹훅을 이미 보낸 게임ID (게임당 1회, cells_to_update 무관)
    announced_starts = set()             # 🎬 게임 시작 웹훅을 이미 보낸 게임ID (게임당 1회 발송)
    announced_ends = set()               # 🏁 [2026-07-07] 경기 종료 웹훅을 이미 보낸 게임ID (봇 종료신호, 인스턴스당 게임당 1회)
    nonclan_games = set()                # 🚧 [2026-08-11] 클랜원 0명이라 기록을 건너뛴 게임ID (로그 1회만)
    game_seq = 0                         # 🔢 게임 진입 카운터 (커스텀게임 gameId=0일 때 판별 — 같은멤버 연속게임 중복기록 방지)
    _gid_wait = {}                       # 👥 로스터해시 -> 게임ID 조회 첫 실패 시각 — 합성 ID 폴백 90초 유예용
    was_in_prog = False                  #    이전 루프가 InProgress였나 (전환 감지용)
    last_known_phase = "None"            # [V81.48] gameflow-phase 폴링 실패 시 직전 phase 유지(헛플립→game_seq 드리프트 방지)
    _roster_wait_since = {}              # [V81.48] 게임ID별 '완전 로스터 대기 시작 시각'(파편 append 방지 게이트용)
    _cs_since = [0.0]                    # 🧭 [2026-07-29] 밴픽 진입 시각 — 진입 직후 몇 초는 로비를 더 읽어 포지션 정정
    _crunch_retry_at = [0.0]             # 🚀 [v83.87] 로비 전적 계산 실패 뒤 재시도 시각(4초) — 429 악순환 방지
    active_recording_id = None
    active_recording_sheet_name = None   # 🔥 기록 시작 시점의 시트(KIWI/CLASSIC) 고정 — finalize가 엉뚱한 시트에 쓰는 것 방지
    eog_retry_count = 0
    eog_write_retry = 0                  # [V81.45] finalize '읽기 stale(행 가시성)' 재시도 카운터
    _fin_write_retry = 0                 # [2026-07-07] finalize 'update_cells 쓰기' 전용 재시도 카운터(가시성 대기와 예산 분리)
    eog_block_cache = None               # 🔥 [V81.24] 종료화면 진입 즉시 캡처한 '이 게임'의 전광판(전원) = {gid, data}
    EOG_MIN_ROSTER = 6                   #    완전 로스터로 인정하는 최소 인원
    last_hof_refresh = time.time()        # 🩸 십이귀월 자동감지용 주기 HOF 갱신(호스트만)
    
    last_ping_time = 0
    global_my_puuid = ""
    
    is_aram_session = False
    _mode_logged = set()                 # 🧭 [2026-07-30] 모드 정보를 게임당 한 번만 로그로 남기기 위한 표시
    global_cached_blue = []
    global_cached_red = []
    global_pos_map = {}
    coach_lobby_map = [None]     # 로비 gameConfig.mapId 마지막 값 — 스해분PRO 맵 판정의 보조 소스

    while True:
        try:
            port, password = get_lcu_credentials()
            if port and not champ_map: champ_map = build_translation_map(port, password)
            # 🔁 [v83.86] 시트 자동복구 — 시도는 백그라운드 워커가 한다(여기서 connect_sheet() 를 기다리지 않는다 → LCU 폴링 안 멈춤).
            #    429 악순환 차단 정책(첫 실패 12초 특례 → 90·180·360·720·900s 백오프 + 인스턴스 지터)은 _sheet_connect_worker 그대로.
            if global_spreadsheet is None:
                _kick_sheet_connect("reconnect")
            # 🩸 십이귀월: 호스트에서 15분마다 HOF 재갱신 → (십이귀월 디스코드 발송은 2026-10-11 폐지 — 웹으로만 본다)
            # [v82.42 사장님 지시] 인게임 중엔 무거운 집계(시트 전체 파싱) 유예 — 저사양 PC 프레임 드랍 방지(게임 끝나면 다음 주기에 자연 실행)
            if (global_spreadsheet is not None and time.time() - last_hof_refresh > 900 and load_bot_token()
                    and last_known_phase not in ("GameStart", "InProgress", "Reconnect")):
                last_hof_refresh = time.time()
                threading.Thread(target=update_hof_stats, args=(True,), daemon=True).start()
            # 📊 [v81.96] 사전집계 재계산 — 호스트만(load_bot_token), 20분 주기, 데몬(폴링 지연 없음)
            if (global_spreadsheet is not None and time.time() - _STAT_LAST_REBUILD[0] > 1200 and load_bot_token()
                    and not _LIVE_GAME[0]):      # 🧯 게임·챔프선택 중엔 미룬다(다음 주기에 자연 실행)
                _STAT_LAST_REBUILD[0] = time.time()
                threading.Thread(target=rebuild_stat_aggregate, daemon=True).start()
            if not port:
                with gui_lock:
                    if "오프라인" not in gui_data["status"]: gui_data["status"] = "💤 롤 클라이언트를 실행해 주세요."
                time.sleep(2)
                continue

            raw_token = "riot:" + str(password)
            encoded_token = base64.b64encode(raw_token.encode('utf-8')).decode('utf-8')
            headers = {"Authorization": "Basic " + encoded_token, "Accept": "application/json"}
            base_url = "https://127.0.0.1:" + str(port)

            # 🔥 [V80.9] 롤 LCU 내부 통신망에서 오피셜 현재 패치 버전 강제 추출
            try:
                ver_res = None
                if time.time() - _VER_POLL[0] >= 300:       # 🧯 5분에 한 번 — 매초 물으면 게임 내내 불필요한 요청이 쌓인다
                    _VER_POLL[0] = time.time()
                    ver_res = requests.get(str(base_url) + "/lol-patch/v1/game-version", headers=headers, verify=False, timeout=2)
                if ver_res is not None and ver_res.status_code == 200:
                    local_ver = ver_res.json()
                    if local_ver and "." in local_ver:
                        parts = str(local_ver).replace('"', '').split(".")
                        if len(parts) >= 2:
                            PATCH_VERSION_SHORT = f"{parts[0]}.{parts[1]}"
            except Exception: pass

            if not global_my_puuid or time.time() - last_ping_time > 180:
                try:
                    curr_res = requests.get(str(base_url) + "/lol-summoner/v1/current-summoner", headers=headers, verify=False, timeout=2)
                    if curr_res.status_code == 200:
                        c_data = curr_res.json()
                        c_name = str(c_data.get('gameName', '')) + "#" + str(c_data.get('tagLine', ''))
                        global_my_puuid = c_data.get('puuid', '').strip().lower()
                        if c_data.get('gameName'): MY_RIOT_NAME[0] = c_name   # 🩺 버전 하트비트용 내 계정 식별자
                        # 🏅 [v81.31 보류] 직전시즌 솔랭 앵커 반영 기능 잠정 중단.
                        # 사유: 애초 요청은 "직전시즌 최고점(맥시멈)"이었으나 LCU current-ranked-stats의
                        # previousSeasonEndTier는 "시즌 종료 시점" 값이라 개념이 달랐고(실측: 다이아3=2500점,
                        # 실제 최고점은 마스터), 진짜 최고점 필드(/lol-regalia/v2/.../regalia의
                        # lastSeasonHighestRank)는 LP가 없고 솔로/자유 랭크 중 어느 큐 값인지 구분이 안 돼
                        # 정확한 솔로랭크 전용 캡처가 불가능함(2026-07-01 실측 확인). 함수(_prev_season_from_ranked/
                        # save_prev_seasons/_load_prev_seasons)는 남겨두되 호출은 꺼서 v81.28 이전(현재시즌 점수만
                        # 사용)으로 복귀. 더 나은 데이터 소스가 생기면 여기 재활성화.
                        # try:
                        #     _my = str(c_data.get('gameName', '')).strip()
                        #     if _my and tnorm(_my) not in _PREV_SEASON_CACHE:
                        #         _rs = requests.get(str(base_url) + "/lol-ranked/v1/current-ranked-stats", headers=headers, verify=False, timeout=3)
                        #         if _rs.status_code == 200:
                        #             _pt, _psc = _prev_season_from_ranked(_rs.json() or {})
                        #             if _psc is not None:
                        #                 _PREV_SEASON_CACHE[tnorm(_my)] = (_my, _pt, _psc)
                        #                 print(f"[prev-season] {_my} 직전시즌 {_pt} ({_psc}점) 캡처", flush=True)
                        #                 if global_spreadsheet:
                        #                     try: save_prev_seasons()
                        #                     except Exception: pass
                        # except Exception: pass
                        if global_discord_id is None:   # 디스코드ID 1회 자동 획득 (롤닉↔디스코드 매핑용)
                            try: global_discord_id = get_discord_user_id()
                            except Exception: global_discord_id = None

                        if global_my_puuid and global_spreadsheet:
                            try: on_sheet = global_spreadsheet.worksheet("ONLINE_USERS")
                            except Exception:
                                on_sheet = global_spreadsheet.add_worksheet(title="ONLINE_USERS", rows="1000", cols="5")
                                on_sheet.append_row(["닉네임", "PUUID", "마지막접속시간", "누적사용시간(분)", "디스코드ID"])
                            
                            records = get_sheet_data_cached(on_sheet, force=False)   # [V81.45] 3분 주기 접속기록에 강제읽기 불필요(캐시 240s) — 쿼터 절약

                            if records and len(records[0]) < 5:
                                try:
                                    cells_to_add = []
                                    if len(records[0]) < 4: cells_to_add.append(gspread.Cell(row=1, col=4, value="누적사용시간(분)"))
                                    if len(records[0]) < 5: cells_to_add.append(gspread.Cell(row=1, col=5, value="디스코드ID"))
                                    if cells_to_add:
                                        on_sheet.update_cells(cells_to_add)
                                        invalidate_sheet_cache("ONLINE_USERS")
                                        records = get_sheet_data_cached(on_sheet, force=True)
                                except Exception: pass
                                
                            headers_row = records[0] if records else ["닉네임", "PUUID", "마지막접속시간", "누적사용시간(분)", "디스코드ID"]
                            time_col = headers_row.index("마지막접속시간") if "마지막접속시간" in headers_row else 2
                            usage_col = headers_row.index("누적사용시간(분)") if "누적사용시간(분)" in headers_row else 3
                            exec_col = headers_row.index("실행횟수") if "실행횟수" in headers_row else 4
                            dc_col = headers_row.index("디스코드ID") if "디스코드ID" in headers_row else 4

                            found = False
                            current_time_str = time.strftime("%Y-%m-%d %H:%M:%S")
                            row_idx_to_update = -1
                            
                            for idx, row in enumerate(records):
                                if len(row) > 1 and row[1] == global_my_puuid:
                                    row_idx_to_update = idx + 1
                                    found = True; break
                                    
                            if found and row_idx_to_update > 1:
                                row_data = records[row_idx_to_update - 1]
                                try: exec_count = int(row_data[exec_col]) if len(row_data) > exec_col and str(row_data[exec_col]).isdigit() else 0
                                except: exec_count = 0
                                try: total_mins = int(row_data[usage_col]) if len(row_data) > usage_col and str(row_data[usage_col]).isdigit() else 0
                                except: total_mins = 0
                                
                                if not has_logged_execution:
                                    exec_count += 1
                                    has_logged_execution = True
                                    
                                if last_ping_time > 0: 
                                    total_mins += 3
                                    
                                try:
                                    cells = [
                                        gspread.Cell(row=row_idx_to_update, col=1, value=c_name),
                                        gspread.Cell(row=row_idx_to_update, col=time_col+1, value=current_time_str),
                                        gspread.Cell(row=row_idx_to_update, col=usage_col+1, value=str(total_mins))
                                    ]
                                    if global_discord_id:
                                        cells.append(gspread.Cell(row=row_idx_to_update, col=dc_col+1, value=str(global_discord_id)))
                                    on_sheet.update_cells(cells)
                                    invalidate_sheet_cache("ONLINE_USERS")
                                except Exception: pass
                            else:
                                exec_count = 1
                                total_mins = 0
                                has_logged_execution = True
                                
                                new_row = [""] * max(len(headers_row), 5)
                                new_row[0] = c_name
                                new_row[1] = global_my_puuid
                                new_row[time_col] = current_time_str
                                new_row[usage_col] = str(total_mins)
                                if global_discord_id and dc_col < len(new_row):
                                    new_row[dc_col] = str(global_discord_id)
                                
                                try:
                                    if not records: on_sheet.append_row(["닉네임", "PUUID", "마지막접속시간", "누적사용시간(분)", "디스코드ID"])
                                    on_sheet.append_row(new_row)
                                    invalidate_sheet_cache("ONLINE_USERS")
                                except Exception: pass
                            if global_discord_id:   # 🔗 디스코드ID↔PUUID 조합 누적(부캐 후보용 · 6시간 1회)
                                _acct_link_record(global_discord_id, global_my_puuid, c_name)
                except Exception: pass
                last_ping_time = time.time()

            # [V81.48] 폴링 실패/타임아웃 시 current_phase를 "None"으로 떨구지 않고 '직전 phase 유지'.
            #   (인게임 중 gameflow-phase 요청 1회 실패 → current_phase="None" → was_in_prog 헛플립 →
            #    다음 성공 폴링에서 game_seq++ → 커스텀게임 fetched_game_id가 갈려 '같은 게임 중복기록' 유발하던 버그.)
            try:
                flow_res = requests.get(str(base_url) + "/lol-gameflow/v1/gameflow-phase", headers=headers, verify=False, timeout=3)
                current_phase = flow_res.json() if flow_res.status_code == 200 else last_known_phase
            except Exception:
                current_phase = last_known_phase
            last_known_phase = current_phase
            # 🧭 [2026-07-29 사장님 제보] 관전→플레이어로 자리를 옮기자마자 밴픽이 시작되면, 얼기 직전
            #    로비 폴링이 그 사람을 아직 관전자·포지션 미정으로 보고 그대로 굳어 포지션이 꼬였다.
            #    밴픽 진입 후 CS_REFRESH_SEC 동안은 로비를 계속 읽어 캐시를 정정한다(화면은 즉시 뜬다).
            if current_phase == "ChampSelect":
                if _cs_since[0] == 0.0: _cs_since[0] = time.time()
            else:
                _cs_since[0] = 0.0
                # 🛡️ [2026-11-27] 밴픽을 벗어나면(닷지·게임 시작·로비) 빌드 카드를 바로 내린다.
                #    밴픽 세션 조회가 404 가 되면 feed 가 안 불리므로 여기서 확실히 비운다.
                try:
                    if lolps_build is not None: lolps_build.feed(0, "", current_phase)
                except Exception: pass
            _cs_fresh = _cs_since[0] > 0 and (time.time() - _cs_since[0]) < CS_REFRESH_SEC
            try: noban_tick(headers, base_url, current_phase)   # 🚫 노밴 선언 감지(로비 채팅, 2초 간격)
            except Exception: pass

            # 🔢 게임에 새로 '진입'할 때마다 카운터 증가 (새 게임 = 새 ID 보장)
            # Reconnect 등 인게임 phase를 한 게임으로 묶어, 도중 끊김→재접속 시 중복 증가(=같은 게임 중복기록) 방지
            _INGAME_PHASES = ("GameStart", "InProgress", "Reconnect", "PreEndOfGame", "WaitingForStats", "EndOfGame")
            _in_prog_now = (current_phase in _INGAME_PHASES)
            if _in_prog_now and not was_in_prog:
                game_seq += 1
                try: _makpan_notify_start()          # 🔚 [2026-11-27] 막판 선언을 게임 시작 순간 봇에 알림(중복 방지)
                except Exception as _mpe: print(f"[makpan] 알림 예외(무시): {_mpe}", flush=True)
                # 🧠 [v82.42 사장님 지시] 게임 진입 순간 코치 팝업 즉시 숨김 — 항상-위 창이 전체화면(독점) 모드를
                #    깨서 순간 렉/깜빡임을 유발할 수 있음(90초 자동소멸을 기다리지 않음)
                try:
                    with gui_lock:
                        gui_data["draft_advice"] = ""; gui_data["draft_advice_ts"] = 0
                except Exception: pass
            was_in_prog = _in_prog_now
            if current_phase != "ChampSelect": _COACH_MAP_GATE[0] = None   # 다음 챔프셀렉트에서 맵 판정 로그를 다시 한 번 남긴다
            # 🛡️ [v81.67] 자동 업데이트 재시작 게이트용 미러 — 게임/기록 중이면 업데이터가 재시작을 연기.
            _now_live = bool(_in_prog_now or active_recording_id or current_phase == "ChampSelect")
            if _now_live and not _LIVE_GAME[0]: _LIVE_SINCE[0] = time.time(); _LIVE_STUCK_LOGGED[0] = False   # 라이브 시작 시각
            elif not _now_live: _LIVE_SINCE[0] = 0.0
            _LIVE_GAME[0] = _now_live

            c100, c200, multi_id = [], [], ""
            lobby_key, lobby_custom, gc = "", False, {}
            queue_id = -1
            map_id = 11
            is_custom_game_flag = False
            top_map_raw, gd_map_raw, gd_qmap_raw = None, None, None   # 스해분PRO용 맵 원값(없으면 None) — map_id 의 기본값 11 과 구분
            session_game_id = None            # 🎙 [2026-11-27] 브리핑 gameId(판당 1회 키)
            gf_json = {}                      # 🎙 [v83.83] 로딩창 브리핑 — 아래에서 읽은 gameflow 세션(확정 픽 소스)

            try:
                gf_res = requests.get(str(base_url) + "/lol-gameflow/v1/session", headers=headers, verify=False, timeout=3)
                if gf_res.status_code == 200:
                    gf_json = gf_res.json() or {}
                    gd = gf_json.get('gameData') or {}
                    session_game_id = gd.get('gameId')
                    
                    try:
                        top_map_raw = (gf_json.get('map') or {}).get('id')   # LCU 스키마상 지도는 세션 최상위 map
                        gd_map_raw = (gd.get('map') or {}).get('id')
                        gd_qmap_raw = (gd.get('queue') or {}).get('mapId')
                    except Exception: pass
                    map_id = gd.get('map', {}).get('id', map_id)
                    
                    if 'queue' in gd and 'id' in gd['queue']:
                        queue_id = gd['queue']['id']
                    
                    if gd.get('isCustomGame'): 
                        is_custom_game_flag = True
                    
                    if current_phase in ["ChampSelect", "GameStart", "InProgress"]:
                        raw_c100 = gd.get('teamOne') or []
                        raw_c200 = gd.get('teamTwo') or []
                        
                        c100 = [x for x in raw_c100 if isinstance(x, dict) and str(x.get('isSpectator', 'False')).lower() != 'true' and str(x.get('role', '')).upper() != "SPECTATOR"]
                        c200 = [x for x in raw_c200 if isinstance(x, dict) and str(x.get('isSpectator', 'False')).lower() != 'true' and str(x.get('role', '')).upper() != "SPECTATOR"]
            except Exception: pass

            detected_ban_ids = set()
            try:
                select_res = requests.get(str(base_url) + "/lol-champ-select/v1/session", headers=headers, verify=False, timeout=3)
                if select_res.status_code == 200:
                    s_json = select_res.json() or {}

                    # 🧠 [v81.74] 내 픽 차례면 스해분PRO(키 없으면 즉시 return, 비동기라 폴링 지연 없음)
                    # [v82.20 사장님 지시] 내전(커스텀·소환사의 협곡)에서만 작동 — 일반 매칭·칼바람(맵12)에선 비활성
                    # [2026-10-09 사장님 지시] 협곡(맵 11)이 아닌 모든 맵에서 비활성 — 판정은 coach_map_ok 한 곳
                    if _coach_map_gate(is_custom_game_flag, top_map_raw, gd_map_raw, gd_qmap_raw, coach_lobby_map[0]):
                        try: _draft_coach_tick(s_json, headers, base_url)
                        except Exception: pass

                    cell_to_puuid = {}
                    for t_key in ['myTeam', 'theirTeam']:
                        for p_info in s_json.get(t_key, []):
                            c_id = p_info.get('cellId')
                            p_puuid = p_info.get('puuid', '')
                            if not p_puuid and str(p_info.get('playerType', '')).lower() == 'bot':
                                p_puuid = f"BOT_{p_info.get('championId', 0)}"
                            elif not p_puuid and p_info.get('summonerId'):
                                p_puuid = f"TEMP_ID_{p_info['summonerId']}_{p_info.get('summonerName','')}"

                            if c_id is not None and p_puuid:
                                cell_to_puuid[c_id] = p_puuid.strip().lower()
                                # 🎭 [v82.30] 확정 챔피언 기억 — 인게임 변신(니코)에 오염되지 않는 유일한 소스
                                try:
                                    _lc = int(p_info.get('championId') or 0)
                                    if _lc > 0: global_lock_champ_map[p_puuid.strip().lower()] = _lc
                                except Exception: pass

                    # 🛡️ [2026-11-27 사장님 지시] 밴픽창 내 챔피언 lol.ps 빌드 카드.
                    #   내 칸(localPlayerCellId)의 **지금** championId 를 매번 넘긴다 — 첫 픽에서 멈추지 않고
                    #   픽 스왑으로 챔피언이 바뀌면 그 자리에서 새 챔피언 빌드로 갈아탄다(내부에서 비블로킹).
                    #   칼바람은 라인이 없어 '주 라인' 데이터가 오해를 만들므로 켜지 않는다.
                    try:
                        if lolps_build is not None:
                            if is_aram_session:
                                lolps_build.feed(0, "", "Lobby")
                            else:
                                _lb_cell, _lb_cid, _lb_pos = lolps_build.my_pick_from_session(
                                    s_json, global_my_puuid, _coach_manual_pos(s_json))
                                lolps_build.feed(_lb_cid, _lb_pos, current_phase)
                    except Exception: pass

                    # 🛟 [v82.2 긴급] 토너먼트 드래프트 커스텀(큐 3130 '토너먼트 교차 선택' 등)은 챔프선택 동안
                    #    gameData.teamOne/teamTwo가 빈 배열 → 슬롯 0명(유저 인식 안 됨). 챔프선택 세션의
                    #    myTeam/theirTeam(퍼uid·summonerId 보유)으로 로스터 폴백. team 필드 1=블루, 2=레드.
                    #    이름은 parse_team의 summonerId 조회가 채우고, 포지션은 기존 인덱스 폴백 그대로.
                    if not c100 and not c200:
                        _fb_blue, _fb_red = [], []
                        for _tk in ('myTeam', 'theirTeam'):
                            for _p in s_json.get(_tk, []) or []:
                                if not isinstance(_p, dict): continue
                                if not (_p.get('puuid') or _p.get('summonerId') or str(_p.get('playerType', '')).lower() == 'bot'): continue
                                _e = {'summonerId': _p.get('summonerId', 0),
                                      'puuid': _p.get('puuid', '') or '',
                                      'summonerName': _p.get('summonerName', '') or _p.get('gameName', ''),
                                      'assignedPosition': _p.get('assignedPosition', '')}
                                if str(_p.get('playerType', '')).lower() == 'bot':
                                    _e['puuid'] = f"BOT_{_p.get('championId', 0)}"
                                    _e['botChampionId'] = _p.get('championId', 0)
                                (_fb_blue if _p.get('team', 1) == 1 else _fb_red).append(_e)
                        if _fb_blue or _fb_red:
                            c100, c200 = _fb_blue, _fb_red
                            # 🧹 [2026-08-18 사장님 지시] 밴픽 내내 초당 1줄(판당 300~600줄) 찍히던 것을
                            #    게임·인원수가 바뀔 때만 1줄로. 폴백 대입 로직 자체는 그대로다.
                            _fb_st = f"{s_json.get('gameId') or ''}|{len(c100)}v{len(c200)}"
                            if _fb_st != _FB_LOG_LAST[0]:
                                _FB_LOG_LAST[0] = _fb_st
                                print(f"[v82.2진단] 챔프선택 폴백 로스터 {len(c100)}v{len(c200)}", flush=True)

                    # 🥇 [v82.26] 픽순서(1~10) 캡처 — 완료된 pick 액션의 등장 순서(드래프트 모드만 의미, 블라인드/칼바람은 빈 맵)
                    try:
                        _pk_n, _pk_map = 0, {}
                        for _al in s_json.get('actions', []):
                            if isinstance(_al, list):
                                for _ac in _al:
                                    if isinstance(_ac, dict) and _ac.get('type') == 'pick':
                                        _pk_n += 1
                                        if _ac.get('completed') and _ac.get('actorCellId') in cell_to_puuid:
                                            _pk_map[cell_to_puuid[_ac['actorCellId']]] = _pk_n
                        if _pk_map: global_pick_order_map = _pk_map
                    except Exception: pass

                    for act_list in s_json.get('actions', []):
                        if isinstance(act_list, list):
                            for act in act_list:
                                if isinstance(act, dict) and act.get('type') == 'ban' and act.get('completed'):
                                    banned_c_id = act.get('championId', 0)
                                    actor_cell = act.get('actorCellId')
                                    if str(banned_c_id).isdigit() and int(banned_c_id) > 0:
                                        detected_ban_ids.add(int(banned_c_id))
                                        
                                        if actor_cell in cell_to_puuid:
                                            b_id_int = int(banned_c_id)
                                            kor_n = ""
                                            if b_id_int in champ_map: kor_n = champ_map[b_id_int]['kor']
                                            elif b_id_int in GLOBAL_NUMERIC_CHAMP_MAP: kor_n = GLOBAL_NUMERIC_CHAMP_MAP[b_id_int]
                                            
                                            p_uid = cell_to_puuid[actor_cell]
                                            if kor_n: global_user_ban_map[p_uid] = kor_n

                    b_obj = s_json.get('bans') or {}
                    if isinstance(b_obj, dict):
                        for b_id in b_obj.get('myTeamBans', []) + b_obj.get('theirTeamBans', []):
                            if str(b_id).isdigit() and int(b_id) > 0: detected_ban_ids.add(int(b_id))
            except Exception: pass
            
            try:
                b_res = requests.get(str(base_url) + "/lol-champ-select/v1/banned-champions", headers=headers, verify=False, timeout=3)
                if b_res.status_code == 200:
                    b_json = b_res.json() or {}
                    for b_id in b_json.get('myTeamBans', []) + b_json.get('theirTeamBans', []):
                        if str(b_id).isdigit() and int(b_id) > 0: detected_ban_ids.add(int(b_id))
            except Exception: pass

            if detected_ban_ids:
                for b_id in detected_ban_ids:
                    kor_name = ""
                    if b_id in champ_map: kor_name = champ_map[b_id]['kor']
                    elif b_id in GLOBAL_NUMERIC_CHAMP_MAP: kor_name = GLOBAL_NUMERIC_CHAMP_MAP[b_id]
                    
                    if kor_name and kor_name not in global_captured_bans:
                        global_captured_bans.append(kor_name)

            if current_phase in ["Lobby", "Matchmaking", "ReadyCheck", "None"] or (not c100 and not c200) or _cs_fresh:
                try:
                    lobby_res = requests.get(str(base_url) + "/lol-lobby/v2/lobby", headers=headers, verify=False, timeout=3)
                    if lobby_res.status_code == 200:
                        lobby_data = lobby_res.json() or {}
                        multi_id = str(lobby_data.get('multiplayerGameId', ''))
                        lobby_key = str(lobby_data.get('multiUserChatId') or lobby_data.get('partyId') or '')
                        
                        gc = lobby_data.get('gameConfig') or {}
                        lobby_custom = bool(gc.get('isCustom'))
                        if 'queueId' in gc: queue_id = gc['queueId']
                        if gc.get('isCustom'): is_custom_game_flag = True
                        map_id = gc.get('mapId', map_id)
                        coach_lobby_map[0] = gc.get('mapId')     # 스해분PRO 맵 판정의 보조 소스(마지막 값 유지)
                        
                        dict_text = str(gc).upper()
                        # 🧭 [2026-08-01 사장님 제보] 칼바람 매치게임 방에 있다가 커스텀 방으로 옮겨도
                        #    계속 칼바람(KIWI_KIWI) 전적이 뜨던 문제.
                        #    원인: is_aram_session 이 루프 밖 변수인데 **True 로만 켜지고**, 해제는
                        #    새 게임ID(multi_id)가 잡힐 때뿐이었다. 방을 옮기는 것만으로는 안 풀린다.
                        #    → 로비·대기 단계에서는 지금 방의 설정을 그대로 반영해 해제까지 되게 한다.
                        #      (챔프선택·인게임 중에는 조회가 잠깐 흔들려도 모드가 뒤집히지 않게 래치 유지)
                        _aram_now = ("ARAM" in dict_text or "HOWLING" in dict_text or "BUTCHER" in dict_text
                                     or map_id in [12, 14] or queue_id == 450)
                        if _aram_now:
                            is_aram_session = True
                        elif current_phase in ["Lobby", "Matchmaking", "ReadyCheck", "None"]:
                            if is_aram_session:
                                print("[mode] 칼바람 신호가 사라짐(방 이동) — 협곡 기준으로 전환", flush=True)
                            is_aram_session = False
                            
                        c100_temp, c200_temp = [], []
                        
                        if is_custom_game_flag:
                            r100 = gc.get('customTeam100') or []
                            r200 = gc.get('customTeam200') or []
                            c100_temp = [x for x in r100 if str(x.get('isSpectator', 'False')).lower() != 'true']
                            c200_temp = [x for x in r200 if str(x.get('isSpectator', 'False')).lower() != 'true']
                            
                            if not c100_temp and not c200_temp:
                                for m in lobby_data.get('members', []):
                                    if not isinstance(m, dict): continue
                                    is_spec = str(m.get('isSpectator', 'False')).lower() == 'true'
                                    role = str(m.get('role', '')).upper()
                                    if is_spec or role == 'SPECTATOR': continue
                                    
                                    t_id = str(m.get('teamId', '')).strip().upper()
                                    if t_id in ["100", "1"]: c100_temp.append(m)
                                    elif t_id in ["200", "2"]: c200_temp.append(m)
                        else:
                            for m in lobby_data.get('members', []):
                                if not isinstance(m, dict): continue
                                is_spec = str(m.get('isSpectator', 'False')).lower() == 'true'
                                role = str(m.get('role', '')).upper()
                                if is_spec or role == 'SPECTATOR': continue
                                
                                t_id = str(m.get('teamId', '')).strip().upper()
                                if t_id in ["100", "1", "ORDER", "TEAM1", "BLUE"]: c100_temp.append(m)
                                elif t_id in ["200", "2", "CHAOS", "TEAM2", "RED"]: c200_temp.append(m)
                                    
                        c100, c200 = c100_temp, c200_temp
                    else:
                        coach_lobby_map[0] = None     # 로비 밖이면 옛 방의 맵값을 버린다(남은 값이 다음 방을 막지 않게)
                except Exception: pass
            
            if multi_id and multi_id != "0" and multi_id != last_chat_game_id:
                global_captured_bans.clear()
                global_user_ban_map.clear()
                frozen_user_bans.clear()
                global_pick_order_map.clear(); frozen_pick_order.clear()
                global_lock_champ_map.clear(); frozen_lock_champ.clear()
                frozen_bans_str = ""
                global_ingame_names.clear()
                global_puuid_fallback_map.clear()
                is_aram_session = False
                is_custom_game_flag = False
                global_cached_blue.clear()
                global_cached_red.clear()
                global_pos_map.clear()
                active_recording_id = None
                eog_retry_count = 0
                eog_write_retry = 0          # 새 게임 진입 시 finalize 재시도 예산도 초기화(리뷰반영: 예산 누수 방지)
                _fin_write_retry = 0
                last_lobby_fingerprint = ""
                last_chat_game_id = multi_id   # (예전 '로딩 완료' 채팅은 아래 로비 소개로 바뀜)

            # 🖥 [2026-09-28] 로비 소개 — 사설게임 방이 찼을 때 방마다 한 번(이미 누가 올렸으면 생략). 설정 lobby_intro=false 로 끈다.
            if lobby_key and lobby_custom and current_phase == "Lobby" and APP_CONFIG.get("lobby_intro", True):
                _ok, _why = _lobby_intro_ready(lobby_key, c100 + c200, gc)
                if not _ok and _why != "이미 함" and _INTRO_WHY.get(lobby_key) != _why:
                    _INTRO_WHY[lobby_key] = _why                # 보류 이유는 바뀔 때만 한 줄(조용한 보류 금지)
                    print(f"[lobby-intro] 아직 안 올림 — {_why}", flush=True)
                if _ok:
                    _INTRO_BUSY.add(lobby_key)
                    try:
                        _pus = sorted({str(x.get('puuid') or '').strip().lower() for x in (c100 + c200) if isinstance(x, dict) and x.get('puuid')})
                        _irank = _pus.index(global_my_puuid) if global_my_puuid in _pus else 10 + (int(hashlib.md5(str(global_my_puuid or 'x').encode()).hexdigest(), 16) % 3)
                    except Exception: _irank = 10
                    print(f"[lobby-intro] 올릴 때 — {_why} · 순번 {_irank}", flush=True)
                    threading.Thread(target=_lobby_intro, args=(headers, base_url, lobby_key, _irank, [str((x or {}).get('gameName') or (x or {}).get('summonerName') or '') for x in (c100 + c200) if isinstance(x, dict)]), daemon=True).start()

            if current_phase in ["Lobby", "Matchmaking"] and not active_recording_id:
                global_captured_bans.clear()
                global_user_ban_map.clear()
                frozen_user_bans.clear()
                global_pick_order_map.clear(); frozen_pick_order.clear()
                global_lock_champ_map.clear(); frozen_lock_champ.clear()
                frozen_bans_str = ""
                global_ingame_names.clear()
                global_puuid_fallback_map.clear()

            is_valid_game = (queue_id == 0 or is_custom_game_flag)
            
            with gui_lock:
                # [v81.77] 제목만 텍스트, 챔피언은 아이콘으로 → 목록을 그대로 전달
                gui_data["bans"] = f"🚫 10밴 현황 ({len(global_captured_bans)}/10):" if global_captured_bans else "🚫 10밴 현황: 대기 중"
                gui_data["ban_list"] = list(global_captured_bans)

            if current_phase == "ChampSelect":
                if global_captured_bans: frozen_bans_str = ", ".join(global_captured_bans)
                if global_user_ban_map: frozen_user_bans = global_user_ban_map.copy()
                if global_pick_order_map: frozen_pick_order = global_pick_order_map.copy()   # 🥇 [v82.26]
                if global_lock_champ_map: frozen_lock_champ = global_lock_champ_map.copy()   # 🎭 [v82.30]

            def parse_team(raw_list):
                # 🚀 [v83.87] 실제 조회는 모듈 함수 _parse_team 이 한다(병렬 2라운드 + TTL 캐시) — 루프는 인자만 묶어 준다.
                return _parse_team(raw_list, base_url, headers, champ_map)

            FREEZE_PHASES = ["ChampSelect", "GameStart", "InProgress", "PreEndOfGame", "EndOfGame", "Reconnect", "WaitingForStats"]
            is_frozen = current_phase in FREEZE_PHASES or (current_phase == "None" and (global_cached_blue or global_cached_red))
            
            need_stat_crunch = False
            
            if is_frozen:
                # [v82.2] 프리즈 캐시가 '부분 로스터'로 잠기는 문제 방어: 새 파싱이 캐시보다 인원이 많으면 갱신
                #   (재시작·타이밍에 따라 초기 폴링이 일부만 잡은 채 얼어붙어 유저 인식이 비어 보이던 것)
                if global_cached_blue or global_cached_red:
                    temp_blue, temp_red = global_cached_blue, global_cached_red
                    # 🧭 [2026-07-29] 밴픽 진입 직후 창: 인원이 같아도 포지션 배치가 달라졌으면 교체.
                    #    (관전→플레이어 이동은 인원이 그대로인 경우가 있어 아래 '인원 증가' 조건을 통과 못 했다)
                    if _cs_fresh and (c100 or c200):
                        _nb2, _nr2 = parse_team(c100), parse_team(c200)
                        def _sig(_lst):
                            return sorted((str(_p.get("puuid") or "").lower(), str(_p.get("chosen_pos_icon") or ""))
                                          for _p in (_lst or []))
                        if (_nb2 or _nr2) and (_sig(_nb2) + _sig(_nr2)) != (_sig(temp_blue) + _sig(temp_red)) \
                                and len(_nb2) + len(_nr2) >= len(temp_blue) + len(temp_red):
                            temp_blue, temp_red = _nb2, _nr2
                            global_cached_blue, global_cached_red = _nb2, _nr2
                            need_stat_crunch = True
                            print(f"[포지션정정] 밴픽 직후 로비 재확인 — {len(_nb2)}v{len(_nr2)} 갱신", flush=True)
                    if len(c100) + len(c200) > len(global_cached_blue) + len(global_cached_red):
                        _nb, _nr = parse_team(c100), parse_team(c200)
                        if len(_nb) + len(_nr) > len(temp_blue) + len(temp_red):
                            temp_blue, temp_red = _nb, _nr
                            global_cached_blue, global_cached_red = _nb, _nr
                            need_stat_crunch = True
                            print(f"[v82.2진단] 프리즈 캐시 확장 {len(_nb)}v{len(_nr)}", flush=True)
                else:
                    temp_blue, temp_red = parse_team(c100), parse_team(c200)
                    if temp_blue or temp_red:
                        global_cached_blue, global_cached_red = temp_blue, temp_red
                        need_stat_crunch = True
                        print(f"[v82.2진단] 프리즈 첫 파싱 {len(temp_blue)}v{len(temp_red)}", flush=True)
            else:
                temp_blue_parsed, temp_red_parsed = parse_team(c100), parse_team(c200)
                if temp_blue_parsed or temp_red_parsed:
                    temp_blue, temp_red = temp_blue_parsed, temp_red_parsed
                    global_cached_blue, global_cached_red = temp_blue, temp_red
                    need_stat_crunch = True
                else:
                    temp_blue, temp_red = global_cached_blue, global_cached_red

            if temp_blue or temp_red:
                global_pos_map.clear()
                for p in temp_blue + temp_red:
                    if p.get('puuid'): global_pos_map[p['puuid'].strip().lower()] = p['chosen_pos_icon']

            lobby_fingerprint = "".join([str(p['puuid']) for p in temp_blue + temp_red])
            # 🎙 [v83.83] 인게임 AI 브리핑 — 판당 1회, 데몬 스레드만 띄워 폴링을 막지 않는다(자체 5초 스로틀).
            #   로딩창(GameStart)에서도 부른다: 2999 라이브 API 는 로딩이 끝나야 응답하므로, GameStart 때는
            #   LCU 로스터·확정 픽(playerChampionSelections·lock_champs)만으로 브리핑을 만들어 로딩 중에 읽는다.
            #   같은 판의 키(game_seq 동일)라 GameStart 에서 처리되면 InProgress 에서는 중복 재생되지 않는다.
            if current_phase in ("GameStart", "InProgress") and is_valid_game and (temp_blue or temp_red):
                try:
                    _brief_lock = dict(frozen_lock_champ or {})
                    try: _brief_lock.update(global_lock_champ_map or {})
                    except Exception: pass
                    _brief_spells = {}
                    try:
                        for _sel in ((gf_json.get("gameData") or {}).get("playerChampionSelections") or []):
                            _spu = str((_sel or {}).get("puuid") or "").strip().lower()
                            try: _scid = int((_sel or {}).get("championId") or 0)
                            except Exception: _scid = 0
                            if _spu and _scid > 0: _brief_lock[_spu] = _scid
                            try:
                                _s1 = int((_sel or {}).get("spell1Id") or 0)
                                _s2 = int((_sel or {}).get("spell2Id") or 0)
                                if _spu and (_s1 or _s2):
                                    _brief_spells[_spu] = {"spell1Id": _s1, "spell2Id": _s2}
                            except Exception: pass
                        for _bp in list(temp_blue or []) + list(temp_red or []):
                            _bpu = str((_bp or {}).get("puuid") or "").strip().lower()
                            if _bpu and _bpu not in _brief_spells and ((_bp or {}).get("spell1Id") or (_bp or {}).get("spell2Id")):
                                try:
                                    _brief_spells[_bpu] = {"spell1Id": int(_bp.get("spell1Id") or 0),
                                                            "spell2Id": int(_bp.get("spell2Id") or 0)}
                                except Exception: pass
                    except Exception: pass
                    _ingame_briefing_tick(session_game_id, temp_blue, temp_red, game_seq,
                                          phase=current_phase, my_puuid=global_my_puuid, lock_champs=_brief_lock,
                                          lock_spells=_brief_spells)
                    if current_phase == "InProgress":
                        _ingame_objective_tick(session_game_id, temp_blue, temp_red, game_seq,
                                               phase=current_phase, my_puuid=global_my_puuid, lock_champs=_brief_lock)
                except Exception: pass
            target_sheet_name = "KIWI_KIWI" if is_aram_session else "CLASSIC_NORMAL"
            # 🧭 [2026-07-30] 롤 클래식 같은 새 모드를 협곡과 구분하려면 그 모드의 식별값을 알아야 한다.
            #    지금은 칼바람만 판정하고 나머지를 협곡으로 보내므로, 새 모드가 협곡 탭에 섞인다.
            #    판별 근거를 잡기 위해 게임당 한 번 모드 정보를 로그로 남긴다.
            if is_valid_game and active_recording_id and active_recording_id not in _mode_logged:
                _mode_logged.add(active_recording_id)
                if len(_mode_logged) > 200: _mode_logged.clear()
                print(f"[mode] {active_recording_id} queueId={queue_id} mapId={map_id} "
                      f"custom={is_custom_game_flag} aram={is_aram_session} → {target_sheet_name}", flush=True)

            if is_valid_game and global_spreadsheet:
                # 🗂 [v83.87] 매 폴링 worksheet()(시트 메타데이터 GET) 대신 캐시된 워크시트 객체를 그대로 쓴다
                sheet_target = get_worksheet_cached(global_spreadsheet, target_sheet_name)
                if sheet_target is None:
                    try:
                        sheet_target = global_spreadsheet.add_worksheet(title=target_sheet_name, rows="2000", cols="12")
                        sheet_target.append_row(["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "밴", "결과", "KDA", "매치평가", "패치버전", "점수", "딜량"])
                        _ws_cache_put(global_spreadsheet, target_sheet_name, sheet_target)
                    except Exception:
                        try: sheet_target = global_spreadsheet.get_worksheet(0)
                        except Exception: sheet_target = None
            else: sheet_target = None

            # 📌 [v83.87] 전적 계산이 실제로 '화면에 들어갔을 때만' last_lobby_fingerprint 를 찍는다.
            #    예전엔 시트 연결 전(sheet_target None)에도 찍혀서, 백그라운드 연결이 끝나도 다시 계산하지 않아
            #    로비 인원 전적이 빈 채로 굳었다(v83.86 에서 시트 연결을 백그라운드로 뺀 뒤 생긴 구멍).
            _stat_dec = _lobby_stat_decision(lobby_fingerprint, last_lobby_fingerprint, need_stat_crunch,
                                             sheet_target, _crunch_retry_at[0], time.time())
            if _stat_dec == "calc":
                cached_stats, cached_pos, cached_neg, cached_nem = crunch_sheet_statistics(temp_blue, temp_red, sheet_target)
                if not cached_stats and len(temp_blue + temp_red) > 0:
                    # 집계·원본 읽기가 모두 실패(429 등) — fingerprint 를 남기지 않고 4초 뒤 다시 시도한다.
                    _crunch_retry_at[0] = time.time() + _CRUNCH_RETRY_SEC
                else:
                    final_blue = []
                    for p in temp_blue:
                        default_s = {"summary": "기록 없음", "most_list": [], "op_list": [], "fatal_bans": [], "fatal_bans_by_pos": {}, "streak": "", "side_wr_str": ""}
                        p_uid = str(p.get('puuid', '')).strip().lower()
                        p_nam = get_main_name(p.get('name', ''))
                        p_key = p_uid if p_uid else p_nam
                        final_blue.append((p, cached_stats.get(p_key, default_s)))
                    final_red = []
                    for p in temp_red:
                        default_s = {"summary": "기록 없음", "most_list": [], "op_list": [], "fatal_bans": [], "fatal_bans_by_pos": {}, "streak": "", "side_wr_str": ""}
                        p_uid = str(p.get('puuid', '')).strip().lower()
                        p_nam = get_main_name(p.get('name', ''))
                        p_key = p_uid if p_uid else p_nam
                        final_red.append((p, cached_stats.get(p_key, default_s)))
                        
                    with gui_lock:
                        gui_data["blue"] = final_blue
                        gui_data["red"] = final_red
                        gui_data["pos_synergy"] = "\n".join(cached_pos) if cached_pos else " - 특이사항 없음 (안정적)"
                        gui_data["neg_synergy"] = "\n".join(cached_neg) if cached_neg else " - 특이사항 없음 (평온)"
                        gui_data["nemesis_synergy"] = "\n".join(cached_nem) if cached_nem else " - 상성 매칭 없음 (평온)"
                    last_lobby_fingerprint = lobby_fingerprint

            with gui_lock:
                if current_phase == "Lobby":
                    if "오프라인" not in gui_data["status"]: 
                        gui_data["status"] = "🟢 대기실 정찰 중 (" + (target_sheet_name if is_valid_game else "매칭 게임 기록 생략됨") + ")"
                elif current_phase == "ChampSelect":
                    if "오프라인" not in gui_data["status"]: 
                        gui_data["status"] = "🔶 밴픽 진행 중" + (" (데이터 동결됨)" if is_valid_game else " [매칭 게임 제외]")
                elif current_phase in ["GameStart", "InProgress"]:
                    if is_valid_game and active_recording_id:
                        if "오프라인" not in gui_data["status"]: gui_data["status"] = "🔥 인게임 기록 중 (데이터 동결됨)"
                    elif not is_valid_game:
                        if "오프라인" not in gui_data["status"]: gui_data["status"] = "👀 매칭 게임 (기록 생략됨)"

            # 🧯 [2026-11-21 인게임 렉 완화] 이미 기록이 끝난 판은 게임 내내 매초 playerlist(게임 프로세스 응답)·세션을 또 묻지 않는다 — 15초에 한 번.
            #    기록 전(active_recording_id 없음·처음 본 판)에는 예전처럼 매초 조회해 기록 시작이 늦어지지 않는다.
            _live_skip = _live_poll_skip(active_recording_id, _LIVE_POLL[1], recorded_game_ids, _LIVE_POLL[0], time.time())
            if current_phase == "InProgress" and is_valid_game and sheet_target and not _live_skip:
                try:
                    _LIVE_POLL[0] = time.time()
                    live_res = requests.get("https://127.0.0.1:2999/liveclientdata/playerlist", verify=False, timeout=1)
                    if live_res.status_code == 200:
                        lr_json = live_res.json()
                        if isinstance(lr_json, list):
                            # 🎭 [2026-11-27] 마지막 사용 스킨 — 이미 받은 playerlist 에서 skinID 만 쓰긴다(추가 요청 0, 기록과 무관).
                            try: collect_live_skins(lr_json)
                            except Exception: pass
                            fetched_game_id = None
                            try:
                                session_res = requests.get(str(base_url) + "/lol-gameflow/v1/session", headers=headers, verify=False, timeout=2)
                                if session_res.status_code == 200: fetched_game_id = session_res.json().get('gameData', {}).get('gameId')
                            except Exception: pass
                                
                            if not fetched_game_id:
                                fingerprint = "".join([str(p.get('puuid', '')) for p in temp_blue + temp_red])
                                hashed_id = hashlib.md5(fingerprint.encode()).hexdigest()[:10]
                                # 👥 [2026-08-16 사장님 제보 '한 경기가 두 개로'] 조회가 한 번 실패했다고 바로 합성 ID를
                                #    만들면, 실번호를 받은 다른 인스턴스와 ID가 달라 중복 게이트를 둘 다 통과한다
                                #    (실측 3건 — 7/17·7/31·8/15, 같은 판 20행). 일시 실패는 다음 폴링에서 대부분
                                #    회복되므로 90초까지는 이번 루프 기록을 미루고 재조회만 한다.
                                if len(_gid_wait) > 100: _gid_wait.clear()
                                if time.time() - _gid_wait.setdefault(hashed_id, time.time()) < 90.0:
                                    fetched_game_id = None
                                else:
                                    # 커스텀게임은 gameId=0 → 게임카운터(game_seq) 붙여 같은 멤버 연속게임도 고유 ID 보장(#2 기록버그)
                                    fetched_game_id = (f"CUSTOM_{hashed_id}_{game_seq}" if fingerprint else f"CUSTOM_MATCH_{game_seq}")

                            if fetched_game_id: _LIVE_POLL[1] = fetched_game_id
                            if fetched_game_id and fetched_game_id not in recorded_game_ids:
                                
                                human_puuids = []
                                for p in temp_blue + temp_red:
                                    p_uid = str(p.get('puuid', '')).strip().lower()
                                    if p_uid and not p_uid.startswith('bot_') and not p_uid.startswith('temp_'):
                                        human_puuids.append(p_uid)
                                human_puuids.sort()
                                
                                # [V81.45] 🎬 시작 알림을 '리더 전용'에서 '기록 승자 발송'으로 이동(아래 _appended_ok 지점).
                                #   리더(로스터 1번)가 분석기를 안 켜면 시작 웹훅이 영영 안 나가던 단일실패점 제거 —
                                #   분석기를 켠 사람 중 기록 append에 성공한 정확히 1명이 게임당 1회 발송.

                                # 📣 게임 시작 시 호출자(승격된 대기자) 멘션 — 호스트만. 내전기록 작성과 동시에.
                                try: ping_called_at_gamestart(fetched_game_id)
                                except Exception: pass

                                # 🔒 [중복방지] human_puuids 내 순위 기반 '결정적' 시차 — 순위0=0.5s, 이후 +3s씩.
                                #     앞 순위가 먼저 기록 → 뒤 순위는 append 직전 재확인 후 건너뜀.
                                #   [모의테스트 HIGH 수정] 로스터에 자기 puuid가 없는 인스턴스(관전자 등)가 전부 rank0으로
                                #     몰려 동시 append 충돌(중복 10행)하던 것 → 로스터 뒤(10~) 해시분산 순번 부여로 충돌 제거.
                                try:
                                    if human_puuids and global_my_puuid in human_puuids:
                                        _my_rank = human_puuids.index(global_my_puuid)
                                    else:
                                        _my_rank = 10 + (int(hashlib.md5(str(global_my_puuid or 'x').encode()).hexdigest(), 16) % 8)
                                except Exception:
                                    _my_rank = 10
                                time.sleep(0.5 + _my_rank * 3.0)
                                
                                lcu_puuid_map = {}
                                global_ingame_names.clear()
                                global_puuid_fallback_map.clear()
                                
                                for p in temp_blue + temp_red:
                                    c_name = str(p['name']).replace("🤖", "").replace(" 봇", "").strip().lower()
                                    lcu_puuid_map[c_name] = str(p['puuid']).strip().lower()
                                    
                                try: sheet_data_fresh = get_sheet_data_cached(sheet_target, force=True)
                                except Exception: sheet_data_fresh = []
                                
                                # list()로 복사 — get_sheet_data_cached가 캐시객체를 그대로 반환하므로 아래 headers_row.append가 캐시를 오염시키지 않게(리뷰반영)
                                # [2026-12-02] 시트 읽기가 실패한 판에도 '14칸짜리 옛 헤더'로 행을 만들지 않는다 —
                                #   그렇게 쓴 행은 아이템·주룬·보조룬·스펠·지표 칸이 아예 없어(뒤 마감 패스도
                                #   그 열을 모른다) 전적 카드가 영원히 빈 상태로 남는다. 지금 표준 19열로 짧는다.
                                headers_row = list(sheet_data_fresh[0]) if sheet_data_fresh else ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "밴", "결과", "KDA", "매치평가", "패치버전", "점수", "딜량", "아이템", "주룬", "보조룬", "스펠", "지표"]
                                if not sheet_data_fresh:
                                    print("[기록] ⚠ 시트 읽기 실패 — 표준 19열로 기록합니다(상세 칸 포함)", flush=True)

                                # 🧩 [v81.90 2026-07-15 사장님 제보] 관전→참가 등으로 밴픽 PUUID맵(lcu_puuid_map)에 없는 실제 플레이어 대비:
                                #   시트 '과거기록의 소환사명→PUUID' 폴백맵. 같은 LCU형식 PUUID라 안전(Match-V5 Riot PUUID와 형식 달라 못 씀).
                                #   사례: 건빡이 밴픽 때 관전이라 lcu_puuid_map 누락 → PUUID 빈칸 기록됐으나 과거 62행에 PUUID 존재 → 폴백으로 복구.
                                sheet_puuid_fallback = {}
                                try:
                                    _sn_i = headers_row.index("소환사명"); _pu_i = headers_row.index("PUUID")
                                    for _hr in (sheet_data_fresh[1:] if sheet_data_fresh else []):
                                        if len(_hr) <= max(_sn_i, _pu_i): continue
                                        _pv = str(_hr[_pu_i]).strip().lower(); _nm = str(_hr[_sn_i]).strip().lower()
                                        if _pv and _nm:
                                            sheet_puuid_fallback[_nm] = _pv                        # 풀 소환사명(태그포함) 키
                                            _nk = re.sub(r"#.*$", "", _nm).replace(" ", "")        # 태그·공백 제거 키
                                            if _nk: sheet_puuid_fallback.setdefault(_nk, _pv)
                                except Exception: pass

                                missing_headers = []
                                if "PUUID" not in headers_row: missing_headers.append("PUUID")
                                if "밴" not in headers_row: missing_headers.append("밴")
                                if "결과" not in headers_row: missing_headers.append("결과")
                                if "KDA" not in headers_row: missing_headers.append("KDA")
                                if "매치평가" not in headers_row: missing_headers.append("매치평가")
                                if "패치버전" not in headers_row: missing_headers.append("패치버전")
                                if "점수" not in headers_row: missing_headers.append("점수")
                                if "딜량" not in headers_row: missing_headers.append("딜량")
                                # 🛒 [v81.70 사장님 지시] 아이템 빌드 + 주룬/보조룬 기록(웹 전적카드 표시용)
                                if "아이템" not in headers_row: missing_headers.append("아이템")
                                if "주룬" not in headers_row: missing_headers.append("주룬")
                                if "보조룬" not in headers_row: missing_headers.append("보조룬")
                                if "스펠" not in headers_row: missing_headers.append("스펠")   # 🔮 [v81.73] 소환사 스펠(점멸·점화 등)
                                if "지표" not in headers_row: missing_headers.append("지표")   # 📊 [v82.26] 상세지표 팩(골드·CS·분·KP·시야·와드·오브젝트 등)+픽순서
                                
                                # [v81.72] 헤더 자동생성 사고 수정 — 과거 행 잔여값으로 테이블 폭이 부풀면(헤더행 뒤 빈칸 다수)
                                #   기존 start_col=len(headers_row)+1이 그리드 폭을 넘어 update_cells가 '영구 실패(무음 pass)'했고,
                                #   그 실패 쓰기가 기록 전까지 매 폴링루프×전 인스턴스 반복돼 분당 쓰기쿼터를 소진 → append/finalize 429
                                #   → 전 게임 결과대기(2026-07-13 실전 사고). 수정: ①빈 트레일링 헤더 슬롯을 재활용(첫 빈칸 위치에 기입)
                                #   ②그리드 부족 시 add_cols로 확장 ③시도는 시트당 세션 1회(_HDR_MIG_DONE) — 실패해도 재폭격 안 함.
                                if missing_headers and sheet_target.title not in _HDR_MIG_DONE:
                                    _HDR_MIG_DONE.add(sheet_target.title)
                                    if not sheet_data_fresh:
                                        sheet_target.append_row(headers_row)
                                    else:
                                        _eff = len(headers_row)
                                        while _eff > 0 and not str(headers_row[_eff - 1]).strip(): _eff -= 1
                                        try:
                                            _need = _eff + len(missing_headers)
                                            if sheet_target.col_count < _need:
                                                sheet_target.add_cols(_need - sheet_target.col_count)
                                        except Exception as _ge:
                                            print(f"[헤더] 그리드 확장 실패: {type(_ge).__name__}", flush=True)
                                        cells_to_add = []
                                        for i, h in enumerate(missing_headers):
                                            _col = _eff + 1 + i
                                            cells_to_add.append(gspread.Cell(row=1, col=_col, value=h))
                                            if _col - 1 < len(headers_row): headers_row[_col - 1] = h
                                            else: headers_row.append(h)
                                        try:
                                            sheet_target.update_cells(cells_to_add)
                                        except Exception as _he:
                                            print(f"[헤더] 신규 열 생성 실패({sheet_target.title}): {type(_he).__name__} {str(_he)[:120]}", flush=True)
                                    invalidate_sheet_cache(sheet_target.title)
                                    try: sheet_data_fresh = get_sheet_data_cached(sheet_target, force=True)
                                    except Exception: pass
                                    if sheet_data_fresh: headers_row = list(sheet_data_fresh[0])
                                    
                                res_col_idx = headers_row.index("결과") + 1 if "결과" in headers_row else 0
                                ban_col_idx = headers_row.index("밴") + 1 if "밴" in headers_row else 0
                                kda_col_idx = headers_row.index("KDA") + 1 if "KDA" in headers_row else 0
                                eval_col_idx = headers_row.index("매치평가") + 1 if "매치평가" in headers_row else 0
                                patch_col_idx = headers_row.index("패치버전") + 1 if "패치버전" in headers_row else 0
                                gid_idx = headers_row.index("게임ID") if "게임ID" in headers_row else 0
                                puuid_idx = headers_row.index("PUUID") if "PUUID" in headers_row else -1
                                team_idx = headers_row.index("진영") if "진영" in headers_row else -1
                                champ_idx = headers_row.index("챔피언") if "챔피언" in headers_row else -1

                                game_id_str = f"#{fetched_game_id}"
                                existing_rows_count = 0
                                has_bot = False   # 🤖 puuid 없는 봇이 끼면 True → 기록 생략(#2)

                                for row in sheet_data_fresh:
                                    if len(row) > gid_idx and row[gid_idx] == game_id_str:
                                        existing_rows_count += 1
                                # 👥 [2026-08-16] 합성 ID 폴백일 땐 게임ID 문자열 대조가 무력하다 — 남은 실번호로 적는다.
                                #    같은 로스터(PUUID 8명 이상 일치)가 최근 30분 내 다른 게임ID로 이미 기록돼 있으면
                                #    그게 이 판이다 → 내 합성 ID 기록은 중복이므로 '이미 기록됨'으로 처리.
                                if existing_rows_count == 0 and "CUSTOM" in str(fetched_game_id):
                                    try:
                                        _pu_i = headers_row.index("PUUID"); _dt_i = headers_row.index("날짜")
                                        _mine = {u for u in human_puuids if u}
                                        if len(_mine) >= 8:
                                            _now_t = time.time(); _byg = {}
                                            for row in (sheet_data_fresh[1:] if sheet_data_fresh else []):
                                                if len(row) <= max(_pu_i, _dt_i, gid_idx): continue
                                                _g = str(row[gid_idx]).strip()
                                                if not _g or _g == game_id_str: continue
                                                try: _t = time.mktime(time.strptime(str(row[_dt_i])[:16], "%Y-%m-%d %H:%M"))
                                                except Exception: continue
                                                if _now_t - _t > 1800: continue
                                                _byg.setdefault(_g, set()).add(str(row[_pu_i]).strip().lower())
                                            for _g, _pus in _byg.items():
                                                if len(_mine & _pus) >= 8:
                                                    existing_rows_count = 99
                                                    print(f"[중복방지] 같은 로스터가 {_g} 로 이미 기록됨 — 합성 ID({game_id_str}) 기록 생략", flush=True)
                                                    break
                                    except Exception: pass
                                        
                                _record_confirmed = False   # [V81.45] 기록 확정 여부 — 미확정(429 등)이면 다음 루프 재시도
                                _dedup_ok = True
                                _appended_ok = False
                                col_a_now = []   # [V81.48] 완전성 게이트로 append 블록을 건너뛰어도 아래 재확인이 NameError 안 나게 선초기화
                                if existing_rows_count >= 5:
                                    recorded_game_ids.add(fetched_game_id)
                                    active_recording_id = fetched_game_id
                                    active_recording_sheet_name = target_sheet_name
                                    eog_retry_count = 0
                                    _record_confirmed = True
                                else:
                                    rows_to_append = []
                                    team_color_cache = []
                                    roster_data = []   # 🎮 [2026-07-08] 봇 진행판 스코어보드용: (side B/R, 포지션, 챔피언, 이름)
                                    
                                    eng_to_kor_map = {v['eng'].lower().replace(" ", ""): v['kor'] for v in champ_map.values() if isinstance(v, dict)}
                                    CHAMP_ENG_TO_KOR_FALLBACK = {v: k for k, v in CHAMP_KOR_TO_ENG.items()}

                                    for p in lr_json:
                                        if not isinstance(p, dict): continue
                                        s_name = str(p.get('summonerName', '소환사'))
                                        riot_name = str(p.get('riotIdGameName', ''))
                                        riot_tag = str(p.get('riotIdTagLine', ''))
                                        
                                        if len(riot_tag) > 10 and "-" in riot_tag:
                                            riot_tag = ""
                                            
                                        c_name_key = s_name.replace(" 봇", "").strip().lower()
                                        full_riot_id = (f"{riot_name}#{riot_tag}").lower().strip() if riot_name and riot_tag else ""
                                        p_puuid = lcu_puuid_map.get(full_riot_id) or lcu_puuid_map.get(c_name_key, "")
                                        if not p_puuid and riot_name:   # [v81.90] 밴픽맵 누락(관전→참가 등) → 시트 과거기록 소환사명 폴백(같은 LCU형식)
                                            _fk = full_riot_id or c_name_key
                                            p_puuid = sheet_puuid_fallback.get(_fk) or sheet_puuid_fallback.get(re.sub(r"#.*$", "", _fk).replace(" ", "")) or ""
                                        # 🤖 puuid 없는 봇 감지 (실제 플레이어는 puuid 또는 riot ID 보유) — 봇 매치는 기록 생략(#2)
                                        if (not p_puuid) and (not riot_name or s_name.rstrip().endswith("봇")):
                                            has_bot = True

                                        if p_puuid:
                                            if full_riot_id: global_puuid_fallback_map[full_riot_id] = p_puuid
                                            global_puuid_fallback_map[c_name_key] = p_puuid
                                        
                                        c_name_raw = str(p.get('championName', 'Bot')).replace(" ", "")
                                        kor_cname = eng_to_kor_map.get(c_name_raw.lower(), c_name_raw) if eng_to_kor_map else c_name_raw
                                        if kor_cname == c_name_raw: kor_cname = CHAMP_ENG_TO_KOR_FALLBACK.get(c_name_raw, c_name_raw)
                                        # 🎭 [v82.30] 니코 변신 보정 — 라이브 playerlist는 변신 대상 챔프를 반환하므로
                                        #   밴픽에서 확정된 챔피언이 있으면 그것을 우선(같은 팀 동일 챔프 기록·MVP 오귀속의 근본 원인).
                                        try:
                                            _lc = frozen_lock_champ.get(p_puuid) or global_lock_champ_map.get(p_puuid)
                                            if _lc:
                                                _le = str((champ_map.get(_lc) or {}).get('eng', '')).replace(" ", "")
                                                _lk = (champ_map.get(_lc) or {}).get('kor') or GLOBAL_NUMERIC_CHAMP_MAP.get(_lc, "")
                                                if _lk and _lk != kor_cname:
                                                    print(f"[변신보정] {s_name}: playerlist '{kor_cname}' → 확정 '{_lk}'", flush=True)
                                                if _lk: kor_cname = _lk
                                                if _le: c_name_raw = _le
                                        except Exception: pass
                                        # 2차 방어선 — 밴픽 확정값이 없어도 변신 표시명(메가나르·에그니비아 등)은 원래 챔프로 복원
                                        _pre_fix = kor_cname
                                        kor_cname = _fix_transform_name(kor_cname)
                                        c_name_raw = _fix_transform_name(c_name_raw)
                                        if _pre_fix != kor_cname:
                                            print(f"[변신보정] {s_name}: '{_pre_fix}' → '{kor_cname}' (표시명 정규화)", flush=True)
                                        
                                        if riot_name: global_ingame_names[c_name_raw.lower()] = f"{riot_name}#{riot_tag}" if riot_tag else riot_name
                                        else: global_ingame_names[c_name_raw.lower()] = s_name

                                        team_val = "블루팀" if p.get('team', 'ORDER') == "ORDER" else "레드팀"
                                        t_id_num = 100 if team_val == "블루팀" else 200
                                        
                                        my_ban = frozen_user_bans.get(p_puuid, "")
                                        if not my_ban:
                                            for k_uid, v_ban in frozen_user_bans.items():
                                                if k_uid in p_puuid or p_puuid in k_uid:
                                                    my_ban = v_ban
                                                    break
                                                    
                                        if not my_ban:
                                            if is_aram_session or not global_captured_bans:
                                                my_ban = "밴 없음"
                                            else:
                                                my_ban = "밴 안함"
                                            
                                        row_data = [""] * len(headers_row)
                                        def set_val(col_name, val):
                                            if col_name in headers_row: row_data[headers_row.index(col_name)] = val
                                                
                                        set_val("게임ID", game_id_str)
                                        set_val("날짜", time.strftime("%Y-%m-%d %H:%M"))   # [2026-07-06 사장님 요청] 날짜+시작시간(로컬=KST). 웹 경기결과에 시간 표시. 과거 게임은 날짜만.
                                        set_val("소환사명", s_name)
                                        set_val("PUUID", p_puuid)
                                        set_val("진영", team_val)
                                        
                                        cached_pos_kor = "선택안함"
                                        for bp in temp_blue + temp_red:
                                            if str(bp['puuid']).strip().lower() == str(p_puuid).strip().lower(): 
                                                eng_pos = bp.get('chosen_pos_icon', 'NONE')
                                                cached_pos_kor = POSITION_TRANSLATE_KOR.get(eng_pos, "선택안함")
                                        set_val("포지션", cached_pos_kor)
                                        set_val("챔피언", kor_cname)
                                        set_val("밴", my_ban)
                                        set_val("결과", "결과 대기")
                                        set_val("KDA", "기록 대기")
                                        set_val("매치평가", "평가 대기")
                                        # 🛒 [v81.70] 룬은 라이브 playerlist(p.runes)에 있으므로 시작 시점 기록, 아이템은 종료(finalize/백필)에서.
                                        set_val("아이템", "기록 대기")
                                        set_val("지표", "기록 대기")   # 📊 [v82.26] finalize에서 상세지표 팩 기입
                                        try:
                                            _ru = p.get('runes') or {}
                                            _ks = (_ru.get('keystone') or {}).get('id')
                                            _pt = (_ru.get('primaryRuneTree') or {}).get('id')
                                            _st = (_ru.get('secondaryRuneTree') or {}).get('id')
                                            if _ks and _pt: set_val("주룬", f"{_ks}|{_pt}")
                                            if _st: set_val("보조룬", str(_st))
                                        except Exception: pass
                                        # 🔮 [v81.73] 소환사 스펠 — 라이브 playerlist summonerSpells.rawDisplayName에서 스펠키(SummonerFlash 등) 추출.
                                        try:
                                            _sp = p.get('summonerSpells') or {}
                                            _sk = []
                                            for _slot in ('summonerSpellOne', 'summonerSpellTwo'):
                                                _raw = str((_sp.get(_slot) or {}).get('rawDisplayName') or (_sp.get(_slot) or {}).get('rawDescription') or '')
                                                _m = re.search(r'(Summoner[A-Za-z]+)_(?:DisplayName|Description)', _raw)
                                                if _m: _sk.append(_m.group(1))
                                            if len(_sk) == 2: set_val("스펠", "|".join(_sk))
                                        except Exception: pass
                                        
                                        # 🔥 [V80.9] 패치 버전을 텍스트로 안전하게 작성 (이스케이프 문자)
                                        set_val("패치버전", f"v{PATCH_VERSION_SHORT}") 
                                        
                                        rows_to_append.append(row_data)
                                        team_color_cache.append((t_id_num, p_puuid, kor_cname.replace(" ", "")))
                                        roster_data.append(("B" if team_val == "블루팀" else "R", cached_pos_kor, kor_cname, s_name))   # 🎮 스코어보드용

                                    # 🧩 [2026-08-27 사장님 지시] 닉변 직후 PUUID 공란 방지 — 소거법으로 결정적 복구.
                                    #   PUUID 는 밴픽(챔프선택) 로스터의 '이름'으로 찾는데, 닉을 막 바꾼 사람은 LCU 에 남은
                                    #   옛 이름과 인게임 새 이름이 어긋나 못 찾고, 시트 폴백(v81.90)도 새 닉으론 과거 기록이
                                    #   없어 통하지 않는다. (실측 2026-08-27 카무사리#귤 갓 2판 — 나머지 9명은 PUUID 정상)
                                    #   이름 대신 소거법: 빈 사람이 정확히 한 명이고 밴픽 로스터 PUUID 중 이번 판에서 아무도
                                    #   안 쓴 것이 정확히 하나면 그 사람이다. 다만 '누가 빠지고 관전자가 들어온' 판도 모양이
                                    #   같으므로, 그 PUUID 가 밴픽에서 확정한 챔피언이 이 사람이 실제 플레이한 챔피언과
                                    #   일치할 때만 채운다 — 아니면 빈칸으로 둔다(틀린 PUUID 가 빈칸보다 훨씬 나쁘다).
                                    try:
                                        # ⚠️ (적대검증 반영) 소거법은 '전원이 행으로 존재'할 때만 성립한다 — 부분 로스터(9/10)에서
                                        #   빈 행의 주인(B, 맵에 없음)과 아직 안 로딩된 맵 멤버(M)가 다르면 M의 PUUID가 B에게 갈 수 있다.
                                        #   조건: 10행 이상 + 빈 행 제외 전원 PUUID 보유 + 맵의 실제 인원수 = 행 수 → 비둘기집으로 남은 1개가 곧 빈 행의 주인.
                                        #   칼바람(벤치 스왑으로 밴픽 확정 챔프≠실제 챔프가 상례)은 챔피언 대조가 무력해 제외.
                                        if rows_to_append and not has_bot and not is_aram_session and len(rows_to_append) >= 10                                                 and "PUUID" in headers_row and "챔피언" in headers_row:
                                            _pi = headers_row.index("PUUID"); _ci = headers_row.index("챔피언")
                                            _blanks = [_i for _i, _r in enumerate(rows_to_append) if not str(_r[_pi]).strip()]
                                            if len(_blanks) == 1:
                                                _used = {str(_r[_pi]).strip().lower() for _r in rows_to_append if str(_r[_pi]).strip()}
                                                _realvals = [_v for _v in dict.fromkeys(lcu_puuid_map.values())
                                                             if _v and not _v.startswith(("bot_", "temp_"))]   # 봇·임시 슬롯 제외
                                                _free = [_v for _v in _realvals if _v not in _used]
                                                if len(_free) == 1 and len(_used) == len(rows_to_append) - 1 and len(_realvals) == len(rows_to_append):
                                                    _cand = _free[0]
                                                    _lc2 = frozen_lock_champ.get(_cand) or global_lock_champ_map.get(_cand)
                                                    _kor2 = str((champ_map.get(_lc2) or {}).get('kor', '')) if _lc2 else ""
                                                    _played = str(rows_to_append[_blanks[0]][_ci])
                                                    if _kor2 and _played and _kor2.replace(" ", "") == _played.replace(" ", ""):
                                                        rows_to_append[_blanks[0]][_pi] = _cand
                                                        _nmi = headers_row.index("소환사명") if "소환사명" in headers_row else -1
                                                        print(f"[PUUID복구] {rows_to_append[_blanks[0]][_nmi] if _nmi >= 0 else '?'} ← 밴픽 로스터 소거법(챔프 {_played} 일치)", flush=True)
                                                    else:
                                                        print(f"[PUUID복구 보류] 남은 후보 1명이나 챔프 불일치(밴픽 {_kor2 or '없음'} vs 실제 {_played}) — 빈칸 유지", flush=True)
                                    except Exception as _e_pu:
                                        print(f"[PUUID복구 예외] {type(_e_pu).__name__}: {_e_pu}", flush=True)

                                    # [V81.48] 🧩 완전성 게이트 — 라이브 로스터(playerlist)가 밴픽 확정 인원만큼 다 로드됐을 때만 기록.
                                    #   근본원인: append 소스가 실시간 playerlist라 로딩 중 폴링이 '부분 로드' 순간(레드1명만 등)을 잡으면
                                    #   그 부분만 append → R1/B1R1처럼 여러 번 쪼개져 들어가 finalize 실패(결과대기)로 남던 문제.
                                    #   완전할 때만 1회 append → 정상처럼 B5 R5 나란히. 미완이면 이번 루프 기록 보류·다음 루프 재시도.
                                    _frozen_n = len([_p for _p in (temp_blue + temp_red)
                                                     if str(_p.get('puuid', '')).strip()
                                                     and not str(_p.get('puuid', '')).lower().startswith(('bot_', 'temp_'))])
                                    _live_n = len([_p for _p in lr_json if isinstance(_p, dict)])
                                    if len(_roster_wait_since) > 300: _roster_wait_since.clear()   # [리뷰반영] 메모리 상한(장수명 세션)
                                    _wait0 = _roster_wait_since.setdefault(fetched_game_id, time.time())
                                    _waited = time.time() - _wait0
                                    # 기대 인원 = 밴픽 확정 로스터(≥6)면 그 값, 미캡처(분석기 늦게 켬 등)면 표준 5v5=10 기준(리뷰반영: _frozen_n=0시 120s 지연 방지).
                                    _expected = _frozen_n if _frozen_n >= 6 else 10
                                    # 라이브 로스터가 기대 인원만큼 로드되면 즉시 기록. 미달이면 120초 후 현재값으로(무기록 방지).
                                    _roster_complete = (_live_n >= _expected) or (_waited > 120 and _live_n >= 6)
                                    if rows_to_append and not has_bot and not _roster_complete:
                                        with gui_lock: gui_data["status"] = f"⏳ 로스터 로딩 대기 ({_live_n}/{_frozen_n or '?'}인) — 완전해지면 기록"
                                    # 🚧 [2026-08-11 사장님 제보 '10명 중 한 명도 모르겠다'] 비클랜 판 기록 차단.
                                    #   분석기를 켠 사람이 우리 클랜원이 아니면 그 사람의 남의 내전까지 우리 시트에 들어오고
                                    #   시작 웹훅 → 봇 현황판에 남의 내전이 뜬다(8/11 21:07 #8336352560, 10인 전원 외부인).
                                    #   내부티어 로스터(CLAN_TIERS, 270명)에 한 명도 안 걸리면 우리 판이 아니다 → 기록·웹훅 모두 생략.
                                    #   실측: 과거 1002판 중 클랜원 0명인 판은 한 판도 없음(최소 1명) → 오탐 위험 없음.
                                    #   로스터 로드 실패(50명 미만)면 게이트를 열어 둔다(진짜 내전을 놓치는 쪽이 더 나쁨).
                                    if rows_to_append and _roster_complete and len(TIER_OF) >= 50:
                                        _clan_hit = sum(1 for _rd in roster_data if tier_of(_rd[3]))
                                        if _clan_hit == 0:
                                            if fetched_game_id not in nonclan_games:
                                                nonclan_games.add(fetched_game_id)
                                                print(f"[기록생략] 클랜원 0명 — 우리 내전이 아니라 판단해 기록·시작알림 모두 생략 ({game_id_str})", flush=True)
                                            with gui_lock: gui_data["status"] = "⏸️ 클랜원이 없는 판 — 기록하지 않습니다"
                                            rows_to_append = []
                                    # [트래픽↓ 2026-07-07 동시시작 429 완화] 신선한 col_values(서비스계정) 재확인+append는 '하위 순번(0~3)'만 수행.
                                    #   상위 순번은 서비스계정 안 건드리고 다음 루프에서 gviz(위 sheet_data_fresh)로 기록확인→existing_rows_count≥5면 스킵.
                                    #   → 2팀 동시시작 시 gviz stale이어도 서비스읽기 ~20 → ~8로 감소. 승자 append는 이미 게임당 1회.
                                    #   단 하위순번 전원 미가동 등으로 35초 넘게 미기록이면 상위 순번도 에스컬레이션해 반드시 기록(단일실패점 방지).
                                    if rows_to_append and not has_bot and _roster_complete and (_my_rank < 4 or _waited > 35):
                                        _appended_ok = False
                                        _append_resp = None
                                        if _dedup_ok and _claim_skip.get(game_id_str, 0) > time.time():
                                            _dedup_ok = False          # 방금 선점에서 졌거나 확인에 실패했다 — 폴링마다 시트를 다시 읽지 않게 잠깐 쉰다
                                        elif _dedup_ok:   # 🔒 [A-43 세 번째] 쓰기 전 선점 — 첫 줄이 내 것일 때만 쓴다(읽고 지우기보다 먼저 막는다)
                                            try:
                                                _cl, _why = _claim_game(global_spreadsheet, str(getattr(sheet_target, "title", "")), game_id_str, _claim_who(global_my_puuid))
                                            except Exception as _e_cl:
                                                _cl, _why = None, type(_e_cl).__name__
                                            if _cl is False:
                                                _dedup_ok = False; _claim_skip[game_id_str] = time.time() + 20
                                                if game_id_str not in _claim_logged: _claim_logged.add(game_id_str); print(f"[선점] #{game_id_str} — {_why} → 이번 판 기록은 다른 분석기가 한다", flush=True)
                                            elif _cl is None:
                                                if _waited > 120: print(f"[선점] #{game_id_str} 확인 실패({_why}) {int(_waited)}초째 — 기록이 안 남지 않게 선점 없이 진행(중복은 사후 정리가 잡는다)", flush=True)
                                                else:
                                                    _dedup_ok = False; _claim_skip[game_id_str] = time.time() + 6
                                                    if (game_id_str, 'f') not in _claim_logged: _claim_logged.add((game_id_str, 'f')); print(f"[선점] #{game_id_str} 확인 실패({_why}) — 잠깐 보류하고 다시 시도", flush=True)
                                            else:
                                                if game_id_str not in _claim_logged: _claim_logged.add(game_id_str); print(f"[선점] #{game_id_str} — {_why} → 내가 기록한다", flush=True)
                                        if _my_rank >= 4 and _waited > 35:   # [2026-10-04 ③] 에스컬레이션 동시 진입 창 축소 — 순번별 시차+랜덤
                                            time.sleep(min(_my_rank, 10) * 1.2 + random.uniform(0, 0.8))
                                        try: col_a_now = sheet_target.col_values(gid_idx + 1)   # 🔒 중복방지: append 직전 최신 게임ID열 재확인
                                        except Exception:
                                            col_a_now = []; _dedup_ok = False   # [V81.45] 재확인 실패(429 등) → 이번 루프 기록 보류(중복 원천 차단)
                                        # [모의테스트 HIGH 수정] 상위 순번(rank>0)은 낮은 순번의 append가 시트반영에 늦는 창을 대비해
                                        #   count가 0이면 한 번 더 짧게 대기 후 재확인 → 동시 append(중복 10행) 창을 더 좁힘.
                                        if _dedup_ok and _my_rank > 0 and col_a_now.count(game_id_str) == 0:
                                            time.sleep(1.5)
                                            try: col_a_now = sheet_target.col_values(gid_idx + 1)
                                            except Exception: pass
                                        # [2026-07-29 사장님 제보 — 한 판 20명] '5줄 미만'에서 '한 줄도 없을 때'로 좁힌다.
                                        #   완전성 게이트 도입 후로는 항상 10줄을 통째로 넣으므로, 한 줄이라도 있으면 남이 이미 쓴 것이다.
                                        if _dedup_ok and col_a_now.count(game_id_str) == 0:
                                            for _atry in range(2):   # [V81.45] 429 등 일시 오류 1회 재시도
                                                try:
                                                    if _atry > 0:
                                                        # [리뷰반영] 재시도 전 중복 재확인 — 백오프(2.5~4.5s)가 랭크시차(3s)보다 길어
                                                        #   그 사이 다른 인스턴스가 기록했을 수 있음. 재확인 불가면 보류(중복 위험 차단).
                                                        try:
                                                            if sheet_target.col_values(gid_idx + 1).count(game_id_str) > 0: break
                                                        except Exception: break
                                                    _append_resp = sheet_target.append_rows(rows_to_append); _appended_ok = True; break
                                                except Exception:
                                                    if _atry == 0: time.sleep(2.5 + random.uniform(0, 2))
                                            if _appended_ok:
                                                # [2026-10-04 ②] 사후 정리 — 동시 append 로 앞선 사본이 이미 있으면 내 블록만 삭제(시작알림·결과웹훅 이중 방지).
                                                try:
                                                    _nmc = headers_row.index("소환사명") if "소환사명" in headers_row else -1
                                                    if _nmc >= 0:
                                                        _dc = _dup_cleanup_after_append(sheet_target, gid_idx + 1, _nmc + 1, game_id_str,
                                                                                         [r[_nmc] for r in rows_to_append], _append_resp)
                                                    else:
                                                        print(f"[중복정리] #{game_id_str} 보류 — 소환사명 열 없음", flush=True); _dc = 'held'
                                                except Exception as _e_dc:
                                                    print(f"[중복정리] 예외 {type(_e_dc).__name__}: {_e_dc}", flush=True); _dc = 'held'
                                                try: _dup_cleanup_later(sheet_target, gid_idx + 1, _nmc + 1, game_id_str, [r[_nmc] for r in rows_to_append], _append_resp, _dc)
                                                except Exception: pass
                                                if _dc == 'deleted':
                                                    _appended_ok = False            # 내 블록은 지워졌다 → 시작알림·결과웹훅·행 인덱스는 앞선 사본 주인 몫
                                                    _record_confirmed = True        # 시트엔 앞선 사본이 있으므로 기록은 확정
                                            if _appended_ok:
                                                appended_game_ids.add(fetched_game_id)   # 이 인스턴스가 기록 주체 → 웹훅 발송 자격
                                                try: _noban_sheet_push(fetched_game_id, time.strftime("%Y-%m-%d %H:%M"))   # 🚫 노밴 선언 → NOBAN 탭(웹 표시용)
                                                except Exception: pass
                                        # 🎬 [V81.45] 게임 시작 알림 — 기록 승자(append 성공자)가 게임당 1회 발송.
                                        #    (구버전은 리더=로스터 1번만 발송 → 리더가 분석기 안 켜면 시작 신호 전멸이던 단일실패점 제거)
                                        if _appended_ok and fetched_game_id not in announced_starts:   # [2026-07-08] 서브게이트 (temp_blue or temp_red) 제거 — append 승자가 밴픽로스터 미보유(늦게켠/재시작 인스턴스)여도 시작웹훅 발송(lr_json 폴백, 종료웹훅과 대칭)
                                            try:
                                                def _cn_s(n): return str(n).split('#')[0].replace('🤖','').replace(' 봇','').strip()
                                                b_names_s = [_cn_s(p.get('name','')) for p in temp_blue if p.get('name')]
                                                r_names_s = [_cn_s(p.get('name','')) for p in temp_red if p.get('name')]
                                                if not (b_names_s or r_names_s):   # [2026-07-08] 밴픽 로스터 캐시 비면 append 소스 lr_json에서 직접 추출(append 승자는 반드시 lr_json 보유)
                                                    for _lp in lr_json:
                                                        if not isinstance(_lp, dict): continue
                                                        _nm = _cn_s(_lp.get('riotIdGameName') or _lp.get('summonerName') or '')
                                                        if not _nm or _nm.rstrip().endswith('봇'): continue
                                                        (b_names_s if _lp.get('team', 'ORDER') == 'ORDER' else r_names_s).append(_nm)
                                                _aram_tag = " ❄️(칼바람)" if is_aram_session else ""   # [v82.24] 자동내전기록에 칼바람 표시
                                                start_msg = (f"🎮 **{game_seq}경기 ({_rotation_label(game_seq)})**{_aram_tag}" + chr(10)
                                                             + "🟦 블루: " + ", ".join(b_names_s) + chr(10)
                                                             + "🟥 레드: " + ", ".join(r_names_s))
                                                _data_msg = None
                                                if roster_data:   # 🎮 [2026-07-08] 봇 진행판 스코어보드용 구조화 로스터(side^포지션^챔피언^이름). 봇만 파싱.
                                                    _ord = {"탑": 0, "정글": 1, "미드": 2, "원딜": 3, "서폿": 4}
                                                    _rd = sorted(roster_data, key=lambda x: (x[0], _ord.get(x[1], 8)))
                                                    _data_line = "🎯DATA: " + " | ".join(
                                                        "{}^{}^{}^{}".format(s, p, c, str(n).replace("|", "").replace("^", "")) for s, p, c, n in _rd)
                                                    if DATA_WEBHOOK_URL and not DATA_WEBHOOK_URL.startswith("여기에"):
                                                        # [v81.63 사장님 지시] 데이터줄을 전용 채널(#스해분데이터처리소)로 분리 — 자동내전기록은 사람용만.
                                                        _data_msg = start_msg + chr(10) + _data_line
                                                    else:
                                                        # 폴백(전용 웹훅 미설정): 기존 스포일러 방식으로 본문에 포함
                                                        start_msg += chr(10) + "-# ||" + _data_line + "||"
                                                broadcast_game_start_webhook(start_msg, data_text=_data_msg)
                                                announced_starts.add(fetched_game_id)
                                            except Exception: pass
                                        
                                        if _appended_ok:
                                            next_row = (len(col_a_now) if col_a_now else len(sheet_data_fresh)) + 1   # 🔧 next_row 미정의 NameError 수정
                                            new_indices = []
                                            for i, (t_id_n, player_puuid, player_c_kor) in enumerate(team_color_cache):
                                                new_indices.append((sheet_target, next_row + i, t_id_n, res_col_idx, ban_col_idx, kda_col_idx, eval_col_idx, patch_col_idx, player_puuid, player_c_kor))
                                            sheet_row_indices = new_indices
                                        
                                # [V81.45] 기록 확정 판정: 내가 저장했거나(_appended_ok), 남이 이미 저장(재확인 ≥5행)했을 때만.
                                #   확정 못 하면(429 폭주 등) 마킹하지 않고 다음 루프에서 통째로 재시도 → '기록 증발' 방지.
                                if not _record_confirmed:
                                    _record_confirmed = bool(_appended_ok)          # 내가 저장 성공
                                try:
                                    if (not _record_confirmed) and _dedup_ok and col_a_now.count(game_id_str) >= 5:
                                        _record_confirmed = True                     # 다른 인스턴스가 이미 기록 완료
                                except Exception: pass
                                if has_bot:
                                    recorded_game_ids.add(fetched_game_id)   # 🤖 봇 매치: 재처리 방지 마킹만, 기록·finalize 생략(#2)
                                    with gui_lock: gui_data["status"] = "🤖 봇 포함 매치 — 기록 생략됨"
                                elif _record_confirmed:
                                    recorded_game_ids.add(fetched_game_id)
                                    active_recording_id = fetched_game_id
                                    active_recording_sheet_name = target_sheet_name
                                    eog_retry_count = 0
                                    invalidate_sheet_cache(target_sheet_name)
                                else:
                                    time.sleep(3.0)   # 시트 일시 오류 — 마킹 없이 다음 루프에서 기록 재시도
                except Exception: pass
            
            # 🔥 [V81.24] 종료화면(전광판)이 보이는 순간 전원 스탯을 미리 캡처·캐시 — 플레이어가 곧장
            #    로비로 나가 전광판이 사라져도 최종 기록 때 이 캐시를 써서 '기록 누락'을 원천 방지.
            #    gid로 태깅 → 다음 게임에선 자동 재캡처(스테일 방지). 완전 로스터(≥6)일 때만 캐시.
            if (active_recording_id and current_phase in ("WaitingForStats", "EndOfGame", "PreEndOfGame")
                    and (eog_block_cache is None or eog_block_cache.get('gid') != active_recording_id)):
                try:
                    _eb = requests.get(str(base_url) + "/lol-end-of-game/v1/eog-stats-block", headers=headers, verify=False, timeout=3)
                    if _eb.status_code == 200:
                        _ebj = _eb.json()
                        if _ebj and _ebj.get('teams'):
                            _ebn = sum(len(t.get('players', []) or []) for t in _ebj.get('teams', []))
                            if _ebn >= EOG_MIN_ROSTER:
                                eog_block_cache = {'gid': active_recording_id, 'data': _ebj}
                except Exception: pass

            should_trigger_eog = False
            if active_recording_id is not None:
                if current_phase in ["PreEndOfGame", "EndOfGame", "WaitingForStats"]:
                    should_trigger_eog = True
                elif current_phase in ["Lobby", "Matchmaking", "ReadyCheck", "None"]:
                    should_trigger_eog = True

            if should_trigger_eog and is_valid_game and sheet_target:
                try:
                    # 🔥 [칼바람 MVP/역적 누락 수정] finalize는 항상 '기록 시작 시점의 시트'에 기록한다.
                    # 게임 종료 후 로비에서 is_aram_session이 풀리면(1066행) sheet_target이 협곡으로 바뀌어
                    # 칼바람 행을 협곡 시트에서 찾다 실패 → MVP/역적이 안 써지던 문제를 방지.
                    if active_recording_sheet_name and global_spreadsheet:
                        try: sheet_target = global_spreadsheet.worksheet(active_recording_sheet_name)
                        except Exception: pass
                    human_puuids = []
                    for p in temp_blue + temp_red:
                        p_uid = str(p.get('puuid', '')).strip().lower()
                        if p_uid and not p_uid.startswith('bot_') and not p_uid.startswith('temp_'):
                            human_puuids.append(p_uid)
                    human_puuids.sort()
                    
                    is_leader = False
                    if human_puuids and global_my_puuid == human_puuids[0]: is_leader = True
                    elif not human_puuids: is_leader = True 

                    if eog_retry_count == 0:
                        time.sleep(random.uniform(0.5, 1.5))   # 멀티 인스턴스 쓰기충돌 회피용 지터 — 게임당 1회만(재시도마다 재지불 안 함)
                    match_data = None

                    _md_verified = False   # [리뷰반영] match_data가 '이 게임'으로 검증됐는지(종료신호 오발 방지). eog(캐시 gid일치/라이브)만 True.
                    # 🔥 [V81.24] 미리 캡처해 둔 '이 게임'의 전광판 캐시 최우선 — 빨리 나가도 전원 기록(누락 방지).
                    if eog_block_cache and eog_block_cache.get('gid') == active_recording_id:
                        _cd = eog_block_cache.get('data') or {}
                        if _cd.get('teams') and sum(len(t.get('players', []) or []) for t in _cd.get('teams', [])) >= 2:
                            match_data = _cd; _md_verified = True

                    # 캐시가 없으면(캡처도 못한 극단적 빠른 이탈) 라이브 전광판 재시도.
                    # 커스텀 게임은 match-history에 '본인'만 담겨 나머지 9명이 누락되므로 전광판이 최우선.
                    if not match_data:
                        try:
                            eog_res = requests.get(str(base_url) + "/lol-end-of-game/v1/eog-stats-block", headers=headers, verify=False, timeout=3)
                            if eog_res.status_code == 200:
                                eog_json = eog_res.json()
                                if eog_json and eog_json.get('teams'):
                                    _cnt = sum(len(t.get('players', []) or []) for t in eog_json.get('teams', []))
                                    if _cnt >= 2: match_data = eog_json; _md_verified = True
                        except Exception: pass

                    # 전광판이 없으면(이미 로비로 빠진 뒤 등) 매치 히스토리로 폴백
                    if not match_data:
                        hist_url = str(base_url) + "/lol-match-history/v1/products/lol/current-summoner/matches"
                        try:
                            hist_res = requests.get(hist_url, headers=headers, verify=False, timeout=3)
                            if hist_res.status_code == 200:
                                games_list = hist_res.json().get('games', {}).get('games', [])
                                if games_list:
                                    for g in games_list:
                                        _gid_exact = str(g.get('gameId')) == str(active_recording_id)   # [리뷰반영] 정확 gameId 매칭만 검증됨(CUSTOM_ 무차별 매칭·games_list[0] 폴백은 미검증)
                                        if _gid_exact or "CUSTOM_" in str(active_recording_id):
                                            match_data = g; _md_verified = _gid_exact; break
                                    if not match_data and games_list:
                                        match_data = games_list[0]
                        except Exception: pass

                    # 참가자 수 확인 (본인만 담긴 불완전 데이터 판별)
                    _pcnt = 0
                    if match_data:
                        if match_data.get('participants'): _pcnt = len(match_data.get('participants') or [])
                        else: _pcnt = sum(len(t.get('players', []) or []) for t in match_data.get('teams', []))

                    # 🔥 [V81.24] 보통은 위 캐시로 전원(≥6) 확보됨. 그래도 부족하면 전광판 갱신을 더 기다리고,
                    #    끝내 캡처 자체가 실패한 극단적 경우에만 미기록(1명짜리 쓰레기 기록·단독 MVP 방지).
                    if _pcnt < EOG_MIN_ROSTER:
                        eog_retry_count += 1
                        if eog_retry_count < 8:
                            time.sleep(1.0)
                            continue
                        else:
                            active_recording_id = None   # 캡처 끝내 실패 → 불완전 기록 방지
                            eog_retry_count = 0
                            eog_write_retry = 0; _fin_write_retry = 0   # [리뷰반영] 게임 포기 시 재시도 예산도 대칭 리셋(방어적)
                            continue
                    
                    if match_data:
                        win_id = 0
                        for t in match_data.get('teams', []):
                            if t.get('isWinningTeam') == True or t.get('win') == 'Win' or t.get('win') == True:
                                win_id = t.get('teamId')
                                
                        achieves_list, mvp_puuid, mvp_cid, mvp_team_id, ace_puuid, ace_cid, ace_team_id, troll_puuid, troll_cid, troll_team_id, kda_map, score_map, dmg_map, item_map, metrics_map, pos_final_map = parse_endgame_achievements(
                            match_data, global_pos_map, champ_map, global_cached_blue, global_cached_red, is_aram_session
                        )

                        # 🏁 [2026-07-07 종료신호 분리] eog 확인 즉시 '경기 종료+로스터' 발송(finalize/_is_appender 무관).
                        #   → 1팀처럼 finalize가 결과대기로 멈추거나, 2팀처럼 마감 인스턴스 부재로 결과웹훅이 유실돼도
                        #     봇은 이 신호로 종료 인식(막판 제거·호출→참가). 봇은 팀 epoch 가드로 게임당 1회만 처리(중복 무해).
                        # [2026-07-08 도배완화] 종료웹훅을 append 승자(_is_appender)만 발송 → 3~4개 인스턴스 각자발송 도배를 1건화.
                        #   승자 부재/eog미포착 드문 케이스는 '매치 결과 리포트'(아래 리포트 발송 — 이제 finalizer가 확실히 발송)가 봇의 2차 종료신호로 커버 + 봇 75분 스윕 백스톱.
                        if _md_verified and (active_recording_id in appended_game_ids) and active_recording_id not in announced_ends:
                            try:
                                def _cn_e(n): return str(n).split('#')[0].replace('🤖','').replace(' 봇','').strip()
                                def _names_e(lst):
                                    out = []
                                    for p in (lst or []):
                                        nm = p.get('name') if isinstance(p, dict) else str(p)
                                        nm = _cn_e(nm)
                                        if nm and not nm.startswith('Wait') and not nm.startswith('대기'): out.append(nm)
                                    return out
                                _be = _names_e(global_cached_blue); _re = _names_e(global_cached_red)
                                if not (_be or _re):   # [리뷰반영] 캐시 비면(중간실행 인스턴스) match_data 참가자에서 직접 추출 → 캐시미스도 신호 발송
                                    _mdn = []
                                    for _tm in (match_data.get('teams') or []):
                                        for _p in (_tm.get('players') or []):
                                            _mdn.append(_cn_e(_p.get('summonerName') or _p.get('name') or ''))
                                    if not _mdn:
                                        for _pi in (match_data.get('participantIdentities') or []):
                                            _pl = _pi.get('player') or {}
                                            _mdn.append(_cn_e(_pl.get('gameName') or _pl.get('summonerName') or ''))
                                    _be = [x for x in _mdn if x]; _re = []
                                _nb_b = _noban_of_side(global_cached_blue)
                                _nb_r = _noban_of_side(global_cached_red)
                                _end_roster = ("🟦 블루: " + ", ".join(_be) + f"        (노밴 : {_nb_b})" + chr(10)
                                               + "🟥 레드: " + ", ".join(_re) + f"        (노밴 : {_nb_r})")
                                _ws = "블루" if win_id == 100 else ("레드" if win_id == 200 else None)   # 🎲 [2026-07-08] 승부예측 채점용 승리진영 부착(봇 _pred_winner가 파싱)
                                if _ws: _end_roster += chr(10) + "🏆 " + _ws + " 승"
                                broadcast_game_end_webhook(_end_roster)
                                announced_ends.add(active_recording_id)   # 로스터 비어도 마킹(결정적) — 마커만으로도 봇 종료 트리거
                            except Exception: pass

                        # 🔔 [웹훅] [A안 2026-07-06] 리포트는 '시트 평가 확정 후'에 발송(아래 finalize 성공 지점) →
                        #   웹훅↔시트가 항상 같은 '최종' 파스결과라 초박빙 ACE 불일치가 사라짐.
                        #   (예전엔 여기서 시트기록 전에 즉시 발송 → 이른 스냅샷 ACE가 나중에 시트에서 뒤집혀도 웹훅은 그대로 = 불일치)
                        #   (종료 로스터 메시지는 제거됨 — 매치 결과 리포트만. 봇은 '매치 결과 리포트'를 종료 신호로 인식.)

                        # 🔁 [v83.31] 다시하기(리메이크) 가드 — '이 게임'으로 검증된 데이터(_md_verified)에서 승리팀이
                        #   없고 전원 KDA 0/0/0이면 무효판. 승패·평가를 쓰지 않고 '결과 대기'로 남긴다 → 30분 뒤 백필
                        #   스위퍼가 리엇 공식 기록으로 확증한 뒤 '무효'로 마감(마감 지점 단일화 — 라이브 쓰기 경합 방지).
                        #   구버전은 win_id=0이면 전원 '패배'를 적어 리메이크가 승패로 남았다. 종료 웹훅은 위에서 이미
                        #   발송됐으므로(승리 진영 줄 없음) 봇의 게임 종료 인식에는 영향 없음.
                        _rmk_kvals = [v for v in kda_map.values() if isinstance(v, str) and v.count("/") == 2]
                        _rmk_zero = bool(_rmk_kvals) and all(v.strip() == "0/0/0" for v in _rmk_kvals)
                        try: _rmk_dur = float(match_data.get('gameLength', match_data.get('gameDuration', 0)) or 0)
                        except Exception: _rmk_dur = 0.0
                        # 전원 0/0/0 또는 5분 미만 종료(킬이 난 리메이크) 중 하나면 무효판. 어느 쪽도 아니면 기존
                        #   경로(승패 기입)로 두고, 백필의 '전원 패배' 재검이 최종 안전망으로 정리한다.
                        if _md_verified and win_id == 0 and (_rmk_zero or 0 < _rmk_dur < 300):
                            print(f"[finalize] 🔁 #{active_recording_id} 다시하기(리메이크) 감지 — 승패 기입 생략(백필 스위퍼가 '무효' 마감)", flush=True)
                            with gui_lock: gui_data["status"] = "🔁 다시하기 판 — 전적에 기록하지 않습니다"
                            active_recording_id = None
                            eog_retry_count = 0; eog_write_retry = 0; _fin_write_retry = 0
                            continue
                        # [V81.45→V81.47] 쓰기 폭주 차단 + 행정합 정확성(리뷰반영).
                        _finalize_gid = f"#{active_recording_id}"
                        _is_appender = active_recording_id in appended_game_ids
                        def _gid_col(rows):
                            h = rows[0] if rows else []
                            return h.index("게임ID") if "게임ID" in h else 0
                        def _game_visible(rows):
                            if not rows: return False
                            gi = _gid_col(rows)
                            return any(len(r) > gi and r[gi] == _finalize_gid for r in rows[1:])
                        def _game_all_finalized(rows):
                            """이 게임 행이 존재하고 전부 결과·평가 기입 완료면 True(=더 쓸 것 없음)."""
                            if not rows: return False
                            h = rows[0]; gi = _gid_col(rows)
                            ri = h.index("결과") if "결과" in h else -1
                            ei = h.index("매치평가") if "매치평가" in h else -1
                            found = False
                            for r in rows[1:]:
                                if len(r) > gi and r[gi] == _finalize_gid:
                                    found = True
                                    res = r[ri] if ri != -1 and len(r) > ri else ""
                                    ev = r[ei] if ei != -1 and len(r) > ei else ""
                                    if not (res in ("승리", "패배") and ev not in ("", "평가 대기")):
                                        return False
                            return found
                        def _popup_from_sheet(rows):
                            """남이 이미 마감한 판 — 쓰기·웹훅 없이 내 화면 리포트만 띄운다. MVP/ACE/역적은 시트에 먼저 적힌
                               판정과 다르면 시트 쪽으로 맞춘다(웹·디스코드와 같은 이름). 마감된 행이라 게임 간 타이틀도 정확하다."""
                            try:
                                _rep = list(achieves_list or [])
                                _mine = {"MVP": mvp_puuid or (f"cid:{mvp_cid}" if mvp_cid else ""),   # puuid 없이 챔프로 잡은 판정도 '있음'으로 비교
                                         "ACE": ace_puuid or (f"cid:{ace_cid}" if ace_cid else ""),
                                         "역적": troll_puuid or (f"cid:{troll_cid}" if troll_cid else "")}
                                _blk = sheet_report_block(rows, _finalize_gid, _mine)
                                if _blk:
                                    if _rep and str(_rep[0]).startswith("🏆 [MVP]"): _rep[0] = _blk
                                    else: _rep.insert(0, _blk)
                                _rep += cross_game_titles(rows, _finalize_gid)
                                if _rep:
                                    with gui_lock: gui_data["achievements"] = _rep
                            except Exception: pass
                        # 비주체(append 승자 아님)는 '결정적 순번(rank)' 양보 후 값싼 gviz로 '이미 마감?'만 확인 → 마감이면 스킵(쓰기 0).
                        #   [V81.48] 랜덤 15~30s → rank 계단(12 + rank*6s)으로 변경: 앞 순번이 먼저 마감하면 뒤 순번은 여기서 스킵 →
                        #   여러 비주체가 동시에 몰려 429 충돌·예산소진으로 '결과대기 영구화'되던 문제 해소. 주체 부재 시엔 순차로 반드시 1명이 마감.
                        if not _is_appender:
                            try:
                                if human_puuids and global_my_puuid in human_puuids:
                                    _fr = human_puuids.index(global_my_puuid)          # 이 게임 로스터 내 결정적 순번(0~9)
                                else:
                                    _fr = int(hashlib.md5(str(global_my_puuid or 'x').encode()).hexdigest(), 16) % 7  # 폴백: 인스턴스별 해시 분산(0~6)
                            except Exception: _fr = 0
                            time.sleep(12.0 + _fr * 6.0)
                            try: _pre = get_sheet_data_cached(sheet_target, force=True)   # gviz-first(할당량0)
                            except Exception: _pre = []
                            if _game_all_finalized(_pre):
                                # 🏆 [2026-09-25 사장님 제보 '리포트 팝업이 첫 판만 뜬다'] 여기서 바로 continue 하면 아래 팝업까지
                                #   못 가서, 시트를 직접 마감한 분석기 한 대만 리포트가 떴다(여럿이 켜 둔 방에선 대부분 이쪽).
                                _popup_from_sheet(_pre)
                                active_recording_id = None; eog_write_retry = 0; _fin_write_retry = 0   # [리뷰반영] 쓰기예산도 리셋 — 같은 로비 연속게임(multi_id 불변)서 예산 누수로 다음 게임 조기포기 방지
                                continue
                        # 실제 기입은 항상 authoritative(서비스계정) 행번호 사용 — gviz 행드롭/오시트 리스크 제거(리뷰 #1/#9).
                        try: sheet_data_check = get_sheet_data_cached(sheet_target, force=True, prefer_service=True)
                        except Exception: sheet_data_check = []
                        if (not sheet_data_check) or (not _game_visible(sheet_data_check)):
                            eog_write_retry += 1
                            if eog_write_retry < 20:
                                time.sleep(5.0)
                                continue

                        if sheet_data_check:
                            headers_ch = sheet_data_check[0]
                            gid_c = headers_ch.index("게임ID") if "게임ID" in headers_ch else -1
                            res_c = headers_ch.index("결과") if "결과" in headers_ch else -1
                            puuid_c = headers_ch.index("PUUID") if "PUUID" in headers_ch else -1
                            champ_c = headers_ch.index("챔피언") if "챔피언" in headers_ch else -1
                            team_c = headers_ch.index("진영") if "진영" in headers_ch else -1
                            ban_c = headers_ch.index("밴") if "밴" in headers_ch else -1
                            kda_c = headers_ch.index("KDA") if "KDA" in headers_ch else -1
                            eval_c = headers_ch.index("매치평가") if "매치평가" in headers_ch else -1
                            patch_c = headers_ch.index("패치버전") if "패치버전" in headers_ch else -1
                            score_c = headers_ch.index("점수") if "점수" in headers_ch else -1
                            dmg_c = headers_ch.index("딜량") if "딜량" in headers_ch else -1
                            item_c = headers_ch.index("아이템") if "아이템" in headers_ch else -1   # 🛒 [v81.70]
                            met_c = headers_ch.index("지표") if "지표" in headers_ch else -1   # 📊 [v82.26]
                            pos_c = headers_ch.index("포지션") if "포지션" in headers_ch else -1   # 🧭 [v82.31]
                            
                            target_gid = f"#{active_recording_id}"
                            cells_to_update = []
                            _sw_live = False       # 🔄 시트 진영 라벨이 리엇 실제 팀과 뒤바뀐 판이면 승패·진영을 실제 쪽으로 맞춘다
                            try:
                                if gid_c != -1 and puuid_c != -1 and team_c != -1:
                                    _pt_live = _eog_puuid_team(match_data)
                                    _sw_rows = [(_r[team_c], _r[puuid_c]) for _r in sheet_data_check[1:]
                                                if len(_r) > max(gid_c, puuid_c, team_c) and _r[gid_c] == target_gid]
                                    _sw_live = _sides_swapped(_sw_rows, _pt_live)
                                    if _sw_live: print(f"[진영뒤바뀜] {target_gid} 시트 진영이 실제 팀과 반대 — 승패·진영을 실제 팀 기준으로 기입", flush=True)
                            except Exception: _sw_live = False
                            _xt_fill = {}   # 🏅 [2026-09-25] 게임 간 타이틀용 — 방금 정한 이 판 결과·포지션(시트 사본엔 아직 '결과 대기')

                            # [모의테스트 HIGH — 잔여 중복 감지] 같은 게임ID + 같은 PUUID가 2회↑면 멀티인스턴스 동시 append 잔재(중복행).
                            #   구글시트는 원자적 락이 없어 100% 방지가 불가 → 남으면 감지해 로그·GUI로 알림(오삭제 위험 때문에 자동삭제 안 함, 수동 정리 유도).
                            if gid_c != -1 and puuid_c != -1:
                                _seen_pk, _dup_n = set(), 0
                                for _r in sheet_data_check[1:]:
                                    if len(_r) > max(gid_c, puuid_c) and _r[gid_c] == target_gid:
                                        _pk = _r[puuid_c].strip().lower()
                                        if _pk and _pk in _seen_pk: _dup_n += 1
                                        elif _pk: _seen_pk.add(_pk)
                                if _dup_n > 0:
                                    print(f"[중복감지] {target_gid} 중복행 {_dup_n}개 — 시트에서 수동 정리 필요(동시기록 잔재)", flush=True)
                                    with gui_lock: gui_data["status"] = f"⚠️ {target_gid} 중복행 {_dup_n}개 감지 — 시트 확인 요망"

                            if gid_c != -1:
                                for r_idx, r in enumerate(sheet_data_check):
                                    if r_idx == 0: continue
                                    if len(r) > gid_c and r[gid_c] == target_gid:
                                        
                                        r_res = r[res_c] if res_c != -1 and len(r) > res_c else ""
                                        r_eval = r[eval_c] if eval_c != -1 and len(r) > eval_c else ""
                                        
                                        if r_res in ["승리", "패배"] and r_eval not in ["", "평가 대기"]:
                                            continue
                                            
                                        row_num = r_idx + 1
                                        row_puuid = r[puuid_c].strip().lower() if puuid_c != -1 and len(r) > puuid_c else ""
                                        row_team_str = r[team_c] if team_c != -1 and len(r) > team_c else ""
                                        row_champ_str = r[champ_c].replace(" ", "") if champ_c != -1 and len(r) > champ_c else ""
                                        t_id_num = 100 if row_team_str == "블루팀" else (200 if row_team_str == "레드팀" else 0)
                                        if _sw_live and t_id_num:            # 🔄 라벨이 뒤바뀐 판 — 실제 팀 번호로 되돌리고 진영 칸도 바로잡는다
                                            t_id_num = 300 - t_id_num
                                            if team_c != -1: cells_to_update.append(gspread.Cell(row=row_num, col=team_c+1, value=("블루팀" if t_id_num == 100 else "레드팀")))
                                        
                                        res_str = "승리" if t_id_num == win_id else "패배"
                                        if res_c != -1: cells_to_update.append(gspread.Cell(row=row_num, col=res_c+1, value=res_str))
                                        if res_c != -1: _xt_fill.setdefault(r_idx, {})[res_c] = res_str
                                        
                                        if ban_c != -1:
                                            existing_ban = r[ban_c] if len(r) > ban_c else ""
                                            my_ban = ""
                                            if not existing_ban or existing_ban in ["대기 중", "기록 대기", "", "밴 없음"]:
                                                my_ban = frozen_user_bans.get(row_puuid, "")
                                                if not my_ban:
                                                    for k_uid, v_ban in frozen_user_bans.items():
                                                        if k_uid in row_puuid or row_puuid in k_uid:
                                                            my_ban = v_ban; break
                                                if not my_ban:
                                                    if is_aram_session or not global_captured_bans: my_ban = "밴 없음"
                                                    else: my_ban = "밴 안함"
                                                cells_to_update.append(gspread.Cell(row=row_num, col=ban_c+1, value=my_ban))
                                            
                                        row_cid = 0
                                        for k, v in global_champ_map.items():
                                            if v['kor'].replace(" ", "") == row_champ_str: row_cid = k; break
                                        if row_cid == 0:
                                            for k, v in GLOBAL_NUMERIC_CHAMP_MAP.items():
                                                if v == row_champ_str: row_cid = k; break
                                            
                                        if kda_c != -1:
                                            kda_val = kda_map.get(row_puuid) or kda_map.get(f"{t_id_num}_{row_cid}") or "-"
                                            if kda_val: cells_to_update.append(gspread.Cell(row=row_num, col=kda_c+1, value=kda_val))

                                        # 🛒 [v81.70] 최종 아이템 빌드 ("id|id|..." — 웹이 ddragon 아이콘으로 렌더)
                                        #   [2026-12-02] 값이 없을 때 빈칸으로 '덮어쓰지' 않는다 — EOG가 부분만 읽힌 판에서
                                        #   시작 때 적어 둔 '기록 대기'나 이미 기록된 상세가 지워져 전적 카드가 비어 보이던 문제.
                                        #   빈칸은 그대로 두면 Match-V5 백필 스위퍼가 채운다.
                                        if item_c != -1:
                                            _iv = item_map.get(row_puuid) or item_map.get(f"{t_id_num}_{row_cid}")
                                            if _iv:
                                                cells_to_update.append(gspread.Cell(row=row_num, col=item_c+1, value=_iv))

                                        # 🔥 웹 AI-Score/딜량 기록 (0·음수도 안전하게 — None만 스킵)
                                        if score_c != -1:
                                            sv = score_map.get(row_puuid)
                                            if sv is None: sv = score_map.get(f"{t_id_num}_{row_cid}")
                                            if sv is not None: cells_to_update.append(gspread.Cell(row=row_num, col=score_c+1, value=sv))
                                        if dmg_c != -1:
                                            dv = dmg_map.get(row_puuid)
                                            if dv is None: dv = dmg_map.get(f"{t_id_num}_{row_cid}")
                                            if dv is not None: cells_to_update.append(gspread.Cell(row=row_num, col=dmg_c+1, value=dv))

                                        # 🧭 [v82.31] 포지션 확정 — 시작 시점 값은 커스텀에서 인덱스 추측이라 틀릴 수 있어
                                        #   실제 플레이 기준(EOG)으로 덮어쓴다. EOG에 없으면 기존 값 유지.
                                        if pos_c != -1:
                                            _pv = pos_final_map.get(row_puuid) or pos_final_map.get(f"{t_id_num}_{row_cid}")
                                            _pold = r[pos_c] if len(r) > pos_c else ""
                                            if _pv and _pv != _pold:
                                                cells_to_update.append(gspread.Cell(row=row_num, col=pos_c+1, value=_pv))
                                                _xt_fill.setdefault(r_idx, {})[pos_c] = _pv
                                                print(f"[포지션정정] {target_gid} {_pold or '(빈칸)'} → {_pv}", flush=True)

                                        # 📊 [v82.26] 상세지표 팩 + 픽순서(드래프트만, pk1~10)
                                        #   [2026-12-02] 아이템과 같은 이유로 빈 값으로 덮어쓰지 않는다(부분 EOG 방어).
                                        if met_c != -1:
                                            _mv = metrics_map.get(row_puuid) or metrics_map.get(f"{t_id_num}_{row_cid}") or ""
                                            _po = frozen_pick_order.get(row_puuid)
                                            if _po: _mv = (_mv + "|" if _mv else "") + f"pk{_po}"
                                            if _mv:
                                                cells_to_update.append(gspread.Cell(row=row_num, col=met_c+1, value=_mv))
                                            
                                        eval_str = "평가 없음"
                                        is_mvp = False
                                        is_ace = False
                                        is_troll = False

                                        # 🎭 [v82.30] puuid로 판정 가능하면 챔피언 대체판정을 쓰지 않는다.
                                        #   (구버전은 puuid 불일치 시 챔프ID로 넘어가, 니코가 변신 대상의 MVP를 같이 받는 사고 발생)
                                        def _hit(_pu, _cid, _tid):
                                            _pu = str(_pu or "").strip().lower()
                                            if row_puuid and _pu: return row_puuid == _pu       # 양쪽 puuid 확보 → 이것만 신뢰
                                            return bool(row_cid and _cid and row_cid == _cid and t_id_num == _tid)
                                        is_mvp = _hit(mvp_puuid, mvp_cid, mvp_team_id)
                                        is_ace = _hit(ace_puuid, ace_cid, ace_team_id)
                                        is_troll = _hit(troll_puuid, troll_cid, troll_team_id)

                                        if is_mvp: eval_str = "MVP"
                                        elif is_ace: eval_str = "ACE"
                                        elif is_troll: eval_str = "역적"
                                        
                                        if eval_c != -1: cells_to_update.append(gspread.Cell(row=row_num, col=eval_c+1, value=eval_str))
                                        
                                        # 🔥 [V80.9] 패치 버전을 텍스트로 안전하게 고정
                                        if patch_c != -1: cells_to_update.append(gspread.Cell(row=row_num, col=patch_c+1, value=f"v{PATCH_VERSION_SHORT}"))

                            # 🏆 [2026-09-25] gviz 가 늦어 위 '이미 마감?' 확인을 놓친 비주체 — 서비스 읽기로 보니 전 행이 이미 남이 마감.
                            #   쓸 게 없는데 아래로 가면 리포트 웹훅이 한 번 더 나가고(봇 타이틀 원장 중복) 팝업은 시트와 다를 수 있다.
                            #   내가 쓰기를 한 번이라도 시도했으면(_fin_write_retry>0 — 실패로 보였어도 반영됐을 수 있다) 예전대로 간다.
                            if (not _is_appender) and (not cells_to_update) and _fin_write_retry == 0 and _game_all_finalized(sheet_data_check):
                                _popup_from_sheet(sheet_data_check)
                                active_recording_id = None; eog_retry_count = 0; eog_write_retry = 0; _fin_write_retry = 0
                                continue
                            if cells_to_update:
                                # [V81.45] '결과 대기 영원' 수정 / [2026-07-07 쓰기429 근본완화] 예전엔 실패 시 최대 20회×3=60번 update_cells를
                                #   짧은 간격(5s)으로 재시도 → 피크(2~3로비 종료 클러스터)에 분당 쓰기할당량(≈60/분)을 재시도가 스스로 소진하는 악순환.
                                #   ①429면 내부 즉시중단(짧은 연타 무의미) ②외부 20→8회·5s→25~45s 롱백오프(할당량 창≈60s 리셋 대기)
                                #   → 낭비 쓰기 60→~8회, 인스턴스별 지터로 재시도 분산 → 성공률↑·결과대기↓.
                                _final_ok = False; _last_429 = False
                                for _try in range(3):
                                    try:
                                        sheet_target.update_cells(cells_to_update)
                                        invalidate_sheet_cache(sheet_target.title)
                                        _final_ok = True
                                        break
                                    except Exception as _fe:
                                        _last_429 = ('429' in str(_fe)) or ('quota' in str(_fe).lower()) or ('rate' in str(_fe).lower())
                                        print(f"[finalize] 결과 기록 실패(시도 {_try+1}/3, 429={_last_429}): {type(_fe).__name__}", flush=True)
                                        if _last_429: break                    # 할당량 소진 → 내부 연타 무의미, 외부 롱백오프로
                                        if _try < 2: time.sleep(2.0 * (_try + 1) + random.uniform(0, 2))
                                if not _final_ok:
                                    _fin_write_retry += 1        # [2026-07-07] finalize '쓰기' 전용 카운터 — 위 '행 가시성 대기'(eog_write_retry)와 예산 분리(공유 시 가시성대기가 쓰기예산 잠식하던 문제 차단)
                                    if _fin_write_retry < 8:      # 대기가 길어졌으니 횟수↓(낭비 쓰기 60→~8, 총 재시도 ~5분)
                                        time.sleep(random.uniform(25, 45) if _last_429 else 5.0)   # 429=할당량 리셋 대기+지터, 일시오류=짧게
                                        continue
                                    else:
                                        print(f"[finalize] ⚠️ {_finalize_gid} 결과기입 최종포기(8회 초과) → 결과대기 잔존", flush=True)

                            # 🎭 [2026-11-27 사장님 「스킨 일러스트로」] 마지막 사용 스킨 — 별도 탭(LAST_SKIN)에만 남긴다.
                            #   본 기록 쓰기와 분리해 스레드로 — 시트 왕복이 길어져도 결과 기입·리포트를 막지 않고,
                            #   실패는 그 안에서 흡수한다(게임 기록은 한 칸도 건드리지 않는다).
                            try:
                                if _finalize_gid not in _LAST_SKIN_GIDS:
                                    _LAST_SKIN_GIDS.add(_finalize_gid)
                                    threading.Thread(target=record_last_skins,
                                                     args=(list(sheet_data_check), headers_ch, _finalize_gid),
                                                     kwargs={"claim": False}, daemon=True).start()
                            except Exception: pass
                            # [2026-07-07 리포트 유실 수정 / 2026-07-08 발송게이트 이동] _final_ok(시트 마감 성공) 게이트는 v81.56에서 제거됨
                            #   (마감이 429로 실패해도 리포트는 나가도록). 그런데 발송이 'if cells_to_update:' 안에 있어, 비주체가 finalize
                            #   경쟁을 먼저 이겨 전 행을 마감해버리면(비주체는 12s+ 핸디캡이라 드묾) 주체의 다음 루프에서 모든 행이 이미 마감돼
                            #   cells_to_update가 비고→블록 스킵→리포트 미발송(비주체는 _is_appender=False라 원래 안 쏨)이던 NIT(2026-07-07 리뷰).
                            #   발송을 블록 밖(마감/쓰기 여부 무관)으로 이동해 해소. achieves_list는 시트에 쓰는 값과 동일 파스라 발송해도 불일치 없음.
                            #   dedup: _is_appender(append 주체 단독 발송) + posted_game_ids(인스턴스내 1회) → 채널 중복 없음.
                            #   _game_visible 가드: 행이 실제 시트에 존재할 때만 발송(20회 가시성대기 포기한 '행 미출현' 극단케이스 배제).
                            # [2026-07-08 리포트 유실 근본수정] _is_appender(게임'시작' append 승자) 게이트 제거 —
                            #   리포트는 finalize(게임종료) 시점 발송인데, 시작 append 승자가 늦게켠/eog포기 인스턴스면 finalize를 실제 완료한 '다른'(비주체) 인스턴스가
                            #   시트는 마감하지만 _is_appender=False라 리포트를 못 쏴 매 게임 유실됐음. 이제 finalize 지점 도달(=행 가시+마감 수행) 인스턴스가 발송.
                            #   단일발송 유지: 비주체는 rank 스태거(L3012) 후 '이미 마감?' 확인되면 continue(L3017)로 여기 도달 안 함 → 실제 마감 수행한 ~1인스턴스만 도달. posted_game_ids로 인스턴스내 1회.
                            try:   # 🏅 [v82.48] 게임 간 타이틀(하루 판수·연승·다재다능·스토커) 합류
                                #   [2026-09-25] sheet_data_check 는 기입 '전' 사본이라 이 판 행이 '결과 대기'였다 → 판정이
                                #   이 판을 못 세서 타이틀이 한 번도 안 나왔다. 방금 정한 결과·포지션을 사본에 채워서 판정한다.
                                _xt_rows = list(sheet_data_check)
                                for _xi, _xf in _xt_fill.items():
                                    _xr = list(_xt_rows[_xi])
                                    for _xc, _xv in _xf.items():
                                        while len(_xr) <= _xc: _xr.append("")
                                        _xr[_xc] = _xv
                                    _xt_rows[_xi] = _xr
                                _xt = cross_game_titles(_xt_rows, _finalize_gid)
                                if _xt: achieves_list = list(achieves_list) + _xt
                            except Exception: pass
                            if achieves_list and _game_visible(sheet_data_check) and (active_recording_id not in posted_game_ids):
                                posted_game_ids.add(active_recording_id)
                                try:   # 🚫 [v82.46] 노밴 진영 판정용 팀 로스터 미러 — global_cached_blue/red는 이 루프의
                                    #    지역변수라 웹훅 함수(모듈 스코프)에서 못 읽음 → 발송 직전 모듈 전역에 복사
                                    _NB_TEAMS["blue"] = list(global_cached_blue or [])
                                    _NB_TEAMS["red"] = list(global_cached_red or [])
                                except Exception: pass
                                try:   # ⚖️ [P-12] 시작 전 예상 → 결과 한 줄(맞았는지 쌓아 간다)
                                    if APP_CONFIG.get("lobby_balance", True) and _PRE_WR[0] is not None and time.time() - _PRE_WR[1] < 4 * 3600:
                                        _pl = _pre_game_report_line(_PRE_WR[0], win_id)
                                        if _pl: achieves_list = list(achieves_list) + [_pl]
                                except Exception: pass
                                try: broadcast_to_discord_webhook(chr(10).join(achieves_list))
                                except Exception: pass

                        if achieves_list:
                            with gui_lock:
                                gui_data["achievements"] = achieves_list

                        active_recording_id = None
                        eog_retry_count = 0
                        eog_write_retry = 0
                        _fin_write_retry = 0
                except Exception as _ee:
                    print(f"[finalize] 예외로 결과대기 잔존 가능: {type(_ee).__name__} {str(_ee)[:120]}", flush=True)
        except Exception: pass
        time.sleep(1.0)
# =========================================================================================


# 🔄 [2026-11-20 사장님 제보 「인게임은 승리했는데 결과가 반대」 · #8464934822] 시트 「진영」이 리엇 실제 팀과 뒤바뀐 판의 승패 뒤집힘 방지.
#   로스터(블루/레드 라벨)는 로비·챗선택 단계에서 정해 적는다. 이 라벨이 실제 teamId 와 반대로 적히면 승패를 「라벨 → 승리팀」으로 맞추던
#   마감이 판 전체를 거꾸로 적었다(매치평가는 이름으로 계산돼 ACE 가 진짜 패배팀에 붙어 승패와 모순).
#   → 마감 때 PUUID 로 「실제 teamId」를 알 수 있는 행이 3명↑이고 전부 라벨과 반대면 이 판은 라벨이 뒤바뀐 것으로 보고 승패·진영을 실제 쪽으로 맞춘다.
#   일부만 틀리거나(섞임) 근거가 부족하면 건드리지 않는다(애매하면 예전 동작).
def _side_tid(label):
    return 100 if str(label).strip() == "블루팀" else (200 if str(label).strip() == "레드팀" else 0)

def _eog_puuid_team(match_data):
    """게임 종료 데이터(LCU eog / Match-V5 info) → {puuid(소문자): teamId}. 모르면 빈 dict."""
    out = {}
    try:
        md = match_data if isinstance(match_data, dict) else {}
        parts = list(md.get("participants") or [])
        idents = {}
        for pi in (md.get("participantIdentities") or []):
            if isinstance(pi, dict):
                pl = pi.get("player") or {}
                if isinstance(pl, dict) and pl.get("puuid"): idents[pi.get("participantId")] = str(pl.get("puuid")).strip().lower()
        for t in (md.get("teams") or []):
            if not isinstance(t, dict): continue
            for pl in (t.get("players") or []):
                if isinstance(pl, dict):
                    q = str(pl.get("puuid") or "").strip().lower()
                    try: tid = int(t.get("teamId"))
                    except Exception: tid = 0
                    if q and tid in (100, 200): out[q] = tid
        for p in parts:
            if not isinstance(p, dict): continue
            q = idents.get(p.get("participantId")) or str(p.get("puuid") or "").strip().lower()
            try: tid = int(p.get("teamId"))
            except Exception: tid = 0
            if q and tid in (100, 200): out[q] = tid
    except Exception:
        return {}
    return out


def _sides_swapped(rows, puuid_team):
    """rows: [(시트 진영 라벨, PUUID)] — 진짜 팀과 비교해 라벨이 통째로 뒤바뀐 판이면 True."""
    ok = bad = 0
    for lab, pu in rows:
        t = _side_tid(lab); r = (puuid_team or {}).get(str(pu or "").strip().lower())
        if not t or not r: continue
        if t == r: ok += 1
        else: bad += 1
    return bad >= 3 and ok == 0

def parse_endgame_achievements(match_data, pos_map, champ_map, blue_players, red_players, is_aram=False):
    achievements = []
    mvp_puuid_out = ""
    mvp_cid_out = 0
    mvp_team_id_out = 0
    ace_puuid_out = ""
    ace_cid_out = 0
    ace_team_id_out = 0
    troll_puuid_out = ""
    troll_cid_out = 0
    troll_team_id_out = 0
    kda_map = {}
    score_map = {}   # AI 종합점수 (웹 AI-Score용) : puuid / "{t_id}_{c_id}" -> 점수
    dmg_map = {}     # 챔피언에게 가한 피해량 (웹 딜량바용)
    pos_final_map = {}   # 🧭 [v82.31] 확정 포지션(한글) — finalize가 시트 '포지션'을 실제값으로 정정
    metrics_map = {} # 📊 [v82.26] 상세지표 팩 "g골드|cs|m분|kp킬관여%|vs시야|cw제어와드|wp|wk|op오브젝트관여%|tk포탑킬|dt받은피해|hs힐실드|dr용|br바론" ([v82.28] od→op: 오브젝트 딜 폐기, 처치 관여율로)
    _team_obj = {100: 0, 200: 0}   # [v82.28] 팀별 에픽 오브젝트(용+바론) 처치 수 — op 분모
    item_map = {}    # 🛒 [v81.70] 최종 아이템 빌드 "id|id|..." : puuid / "{t_id}_{c_id}"
    def _items_join(p):
        try:
            if isinstance(p.get('items'), list):   # eog-stats-block 포맷
                return "|".join(str(int(x)) for x in p['items'] if x)
            st = p.get('stats') or {}
            out = []
            for _ik in ("ITEM0","ITEM1","ITEM2","ITEM3","ITEM4","ITEM5","ITEM6",
                        "item0","item1","item2","item3","item4","item5","item6"):
                v = st.get(_ik)
                if v:
                    try: out.append(str(int(v)))
                    except Exception: pass
            return "|".join(out)
        except Exception:
            return ""

    try:
        puuid_to_true_name = {}
        for p in blue_players + red_players:
            if p.get('puuid'):
                puuid_to_true_name[p['puuid'].strip().lower()] = p['name']

        game_duration = match_data.get('gameLength', match_data.get('gameDuration', 0))
        try: game_duration = float(game_duration)            # 비숫자(문자열 등) 방어 — 분당계산 TypeError로 리포트 통째 증발하던 버그
        except Exception: game_duration = 0.0
        teams = {100: {'kills': 0, 'win': False}, 200: {'kills': 0, 'win': False}}
        
        for team in match_data.get('teams', []):
            if isinstance(team, dict):
                t_id = team.get('teamId')
                if t_id in teams: 
                    teams[t_id]['win'] = (team.get('isWinningTeam') == True or team.get('win') == 'Win' or team.get('win') == True)
                    
        participants = match_data.get('participants') or []
        participant_identities = match_data.get('participantIdentities') or []
        
        if not participants:
            for t in match_data.get('teams', []):
                tid = t.get('teamId')
                try: tid = int(tid)
                except Exception: pass
                for p in t.get('players', []):
                    p['teamId'] = tid
                    participants.append(p)
        
        id_to_name = {}
        puuid_to_name_from_identities = {}
        
        if participant_identities:
            for pi in participant_identities:
                if isinstance(pi, dict):
                    p_id = pi.get('participantId')
                    player = pi.get('player') or {}
                    if isinstance(player, dict):
                        name = player.get('gameName') or player.get('summonerName') or player.get('riotIdGameName') or f"유저{p_id}"
                        puuid = player.get('puuid') or ""
                        id_to_name[p_id] = name
                        puuid_to_name_from_identities[p_id] = str(puuid).strip().lower()
        else:
            for p in participants:
                p_id = p.get('participantId', p.get('summonerId', 0))
                name = p.get('summonerName') or p.get('gameName') or p.get('riotIdGameName') or f"유저{p_id}"
                puuid = p.get('puuid') or ""
                id_to_name[p_id] = name
                puuid_to_name_from_identities[p_id] = str(puuid).strip().lower()

        role_map = {100: {}, 200: {}}
        for p in participants:
            if isinstance(p, dict):
                t_id = p.get('teamId')
                p_id = p.get('participantId', p.get('summonerId', 0))
                puuid = puuid_to_name_from_identities.get(p_id)
                
                if not puuid:
                    riot_id = f"{p.get('riotIdGameName','')}#{p.get('riotIdTagLine','')}".lower().strip()
                    c_name = p.get('summonerName','').replace("🤖", "").replace(" 봇", "").strip().lower()
                    puuid = global_puuid_fallback_map.get(riot_id) or global_puuid_fallback_map.get(c_name)
                
                if puuid: puuid = puuid.strip().lower()

                # 🧭 [v82.31] 실제 플레이 포지션(EOG teamPosition) 우선 — 커스텀 내전은 밴픽에 포지션 배정이 없어
                #   pos_map이 '로스터 인덱스 추측값'이라 신뢰 불가(원딜이 서폿으로 잡히던 원인). EOG 값이 없을 때만 폴백.
                _eogp = str(p.get('teamPosition') or p.get('individualPosition') or '').upper()
                role = _eogp if _eogp in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY") else (pos_map.get(puuid, "NONE") if puuid else "NONE")

                if t_id in role_map and role != "NONE":
                    role_map[t_id][role] = p
                    
        # 팀 총 킬 (KP% 계산용) — 기존엔 미집계라 전투민족 업적도 안 떴음
        for _p in participants:
            if isinstance(_p, dict):
                _t = _p.get('teamId')
                _st = _p.get('stats', _p)
                if isinstance(_st, dict) and _t in teams:
                    teams[_t]['kills'] += _st.get('kills', _st.get('CHAMPIONS_KILLED', 0))
                    # [v82.28] 팀 에픽 오브젝트(용+바론) 처치 합 — 오브젝트 처치 관여율(op) 분모
                    _team_obj[_t] = _team_obj.get(_t, 0) + int(_st.get('dragonKills', _st.get('DRAGON_KILLS', 0)) or 0) + int(_st.get('baronKills', _st.get('BARON_KILLS', 0)) or 0)

        player_scores = []
        _win_names = []   # 🔥 [2026-09-26] 팀 타이틀(전투민족) 획득자 — 봇이 이 명단으로 역할을 준다
        for p in participants:
            if not isinstance(p, dict): continue
            t_id = p.get('teamId')
            if t_id not in teams: continue
            stats = p.get('stats', p)
            if not isinstance(stats, dict): continue
            
            p_id = p.get('participantId', p.get('summonerId', 0))
            puuid = puuid_to_name_from_identities.get(p_id)
            
            if not puuid:
                riot_id = f"{p.get('riotIdGameName','')}#{p.get('riotIdTagLine','')}".lower().strip()
                c_name = p.get('summonerName','').replace("🤖", "").replace(" 봇", "").strip().lower()
                puuid = global_puuid_fallback_map.get(riot_id) or global_puuid_fallback_map.get(c_name)
                
            if puuid: puuid = puuid.strip().lower()
            
            name = puuid_to_true_name.get(puuid)
            if not name: name = id_to_name.get(p_id, f"유저{p_id}")

            c_id = p.get('championId', 0)

            # 🏷️ [v81.71] '유저{숫자}' 노출 수정 — 최근 롤 패치로 종료 데이터의 summonerName이 빈 값으로 오는
            #   플레이어 발생(라이엇 소환사명 → Riot ID 전환). 밴픽 캐시 없는 인스턴스(늦게 켠/재시작)가 마감하면
            #   숫자 폴백이 그대로 리포트에 노출 → ①riotIdGameName(신표준) ②라이브 로스터의 챔피언→이름 맵으로 보강.
            if (not name) or str(name).startswith("유저"):
                _rn71 = str(p.get('riotIdGameName') or '').strip()
                if _rn71: name = _rn71
            if (not name) or str(name).startswith("유저"):
                try:
                    _eng71 = str((global_champ_map.get(c_id) or {}).get('eng', '')).replace(' ', '').lower()
                    _gn71 = global_ingame_names.get(_eng71)
                    if _gn71: name = str(_gn71).split('#')[0]
                except Exception: pass
            # 🎭 [2026-08-08 사장님 제보: 푸비니정리→리 신] 폴백이 챔피언 이름을 소환사명으로
            #   흘리면 웹 닉변 병합이 그걸 최신 닉으로 뽑는다 — 챔피언명과 같으면 무효 처리
            try:
                _kor71 = str((global_champ_map.get(c_id) or {}).get('kor', '')).replace(' ', '')
                if name and _kor71 and str(name).replace(' ', '') == _kor71:
                    name = f"유저{c_id}"
            except Exception: pass
            
            # 🧭 [v82.31] EOG 실제 포지션 우선(위와 동일 이유) — AI 평가의 역할별 데스 페널티도 이 값을 씀
            _eogp = str(p.get('teamPosition') or p.get('individualPosition') or '').upper()
            role = _eogp if _eogp in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY") else (pos_map.get(puuid, "NONE") if puuid else "NONE")
            if role != "NONE":
                _pk = POSITION_TRANSLATE_KOR.get(role)
                if _pk:
                    if puuid: pos_final_map[puuid] = _pk
                    pos_final_map[f"{t_id}_{c_id}"] = _pk

            is_win = teams[t_id]['win']
            if is_win:
                _wn = str(name or "").split('#')[0].strip()
                if _wn and not _wn.startswith("유저") and _wn not in _win_names: _win_names.append(_wn)
            deaths = stats.get('deaths', stats.get('NUM_DEATHS', 0))
            kills = stats.get('kills', stats.get('CHAMPIONS_KILLED', 0))
            assists = stats.get('assists', stats.get('ASSISTS', 0))
            dmg_dealt = stats.get('totalDamageDealtToChampions', stats.get('TOTAL_DAMAGE_DEALT_TO_CHAMPIONS', 0))
            dmg_taken = stats.get('totalDamageTaken', stats.get('TOTAL_DAMAGE_TAKEN', 0))
            penta = stats.get('pentaKills', stats.get('PENTA_KILLS', 0))
            vision = stats.get('visionScore', stats.get('VISION_SCORE', 0))
            champ_level = stats.get('champLevel', stats.get('LEVEL', 0))
            gold_earned = stats.get('goldEarned', stats.get('GOLD_EARNED', 0))
            
            # 🔥 [V80.9] 유틸 서포터를 위한 힐/보호막(HPS) 점수 반영
            heal_amount = stats.get('totalHealOnTeammates', stats.get('TOTAL_HEAL_ON_TEAMMATES', stats.get('totalHeal', stats.get('TOTAL_HEAL', 0))))
            shield_amount = stats.get('totalDamageShieldedOnTeammates', stats.get('TOTAL_DAMAGE_SHIELDED_ON_TEAMMATES', 0))
            # 🔥 [V81.7] CS·오브젝트 지표
            minions = stats.get('totalMinionsKilled', stats.get('MINIONS_KILLED', 0))
            neutral = stats.get('neutralMinionsKilled', stats.get('NEUTRAL_MINIONS_KILLED', 0))
            turret_kills = stats.get('turretKills', stats.get('TURRETS_KILLED', 0))
            obj_dmg = stats.get('damageDealtToObjectives', stats.get('TOTAL_DAMAGE_DEALT_TO_OBJECTIVES', stats.get('damageDealtToTurrets', 0)))
            # 📊 [v82.26] 상세지표 추가 수집(제어와드·와드·용/바론)
            ctrl_wards = stats.get('visionWardsBoughtInGame', stats.get('VISION_WARDS_BOUGHT_IN_GAME', 0))
            wards_placed = stats.get('wardsPlaced', stats.get('WARD_PLACED', 0))
            wards_killed = stats.get('wardsKilled', stats.get('WARD_KILLED', 0))
            dragon_k = stats.get('dragonKills', stats.get('DRAGON_KILLS', 0))
            baron_k = stats.get('baronKills', stats.get('BARON_KILLS', 0))

            kda_str = f"{kills}/{deaths}/{assists}"
            if puuid: kda_map[puuid] = kda_str
            kda_map[f"{t_id}_{c_id}"] = kda_str
            _itm = _items_join(p)   # 🛒 최종 아이템 빌드
            if _itm:
                if puuid: item_map[puuid] = _itm
                item_map[f"{t_id}_{c_id}"] = _itm
            
            # 🔥 [V81.7] 평점 공식 개편 — 분당 정규화 + KP% + 오브젝트/CS + 데스 삼중차감 완화
            safe_d = max(1, deaths)
            mins = game_duration / 60.0
            if mins < 1.0:                  # 0/누락/음수(리메이크·부분읽힘) → 분당지표 폭주 방지: 평균 게임길이로 가정
                mins = 25.0
            team_kills = teams[t_id]['kills']

            # 1) 전투 관여 (킬+어시) — [v82.38] ÷데스 폐지, ÷분(분당 관여)으로 전환.
            #    사유(실측): 기존 (킬+어시)/데스 는 데스를 KDA 분모로 한 번, 아래 데스페널티로 또 한 번 차감하는
            #    '이중차감'이라 데스↔점수 상관이 −0.71(킬 +0.40·어시 +0.35보다 강함)로 데스가 점수를 지배했음.
            #    → 6데스 이상인데 MVP 되는 비율이 4%뿐(전체 판의 49%가 6데스↑인데)이라 '캐리형(고킬 고데스)'이 배제됨.
            #    분당 관여로 바꾸면 데스는 아래 페널티에서만 반영 → 상관 −0.50, 6데스 MVP 4%→15%로 정상화.
            #    가중 18.0 = 기존 점수대(평균 ~26)와 비슷하게 유지(웹 점수칩·십이귀월 산식 호환)하며 데스 지배만 완화.
            kda_score = ((kills + assists) / mins) * 18.0
            # 2) 킬관여 KP% (팀 기여) — 1.0(100%)로 상한: 어시 폭주(예 39어시)가 KP점수를 과보상하던 문제 차단
            kp = min(1.0, (kills + assists) / max(1, team_kills))
            kp_score = kp * 12.0
            # 3) 분당 딜 (÷데스 → ÷분 정규화: 게임 길이/데스 영향 분리)
            dmg_score = (dmg_dealt / mins) / 1000.0 * 7.0
            # 4) 분당 받은피해(탱)
            tank_score = (dmg_taken / mins) / 1000.0 * 2.0
            # 5) 분당 힐/보호막 (서폿 인챈터 기여)
            heal_shield_score = ((heal_amount + shield_amount) / mins) / 1000.0 * 5.0
            # 6) 분당 시야 [2026-07-06 사장님 지시: 서폿 ACE 편중(전체 ACE의 50.6%) 교정 → 시야 가중 3.5→2.0 추가 하향.
            #    (v81.47에 5.0→3.5 했으나 여전히 서폿 우세) 시야는 역할무관 공통항이나 분당시야가 압도적인 서폿에 실질 최대 작용]
            vision_score_calc = (vision / mins) * 2.0
            # 7) 분당 CS (파밍)
            cs_score = ((minions + neutral) / mins) * 0.5
            # 8) 오브젝트 (포탑킬 + 분당 오브젝트 딜)
            obj_score = turret_kills * 1.5 + (obj_dmg / mins) / 1000.0 * 1.5

            # 9) 데스 페널티 (역할별 배수) — [v82.38] KDA 이중차감 제거에 맞춰 전 포지션 완화.
            #    기존(탑1.0/정글1.3/미드1.8/원딜1.8/서폿1.1)은 미드·원딜(1.8)이 과벌받아 포지션 평균이 낮았음
            #    (정글29.8↔미드24.0, 격차 5.8). 미드·원딜을 1.3으로 낮춰 정글과 균형 → 격차 2.9로 축소.
            penalty_multiplier = 1.5
            if not is_aram:
                if role == "BOTTOM": penalty_multiplier = 1.3
                elif role == "MIDDLE": penalty_multiplier = 1.3
                elif role == "JUNGLE": penalty_multiplier = 1.1
                elif role == "TOP": penalty_multiplier = 0.9
                elif role == "UTILITY": penalty_multiplier = 1.0
            death_penalty = deaths * penalty_multiplier

            ai_score = (kda_score + kp_score + dmg_score + tank_score + heal_shield_score
                        + vision_score_calc + cs_score + obj_score - death_penalty)

            player_scores.append({
                'name': name, 'puuid': str(puuid), 'c_id': c_id, 't_id': t_id, 'score': ai_score,
                'role': role,                                  # 🔥 같은 역할(라인 맞상대) 비교용
                'k': kills, 'd': deaths, 'a': assists, 'kp': round(kp * 100),
                'dmg': dmg_dealt, 'tank': dmg_taken, 'hs': heal_amount + shield_amount, 'vs': vision
            })
            # 🔥 웹 AI-Score/딜량용 맵 (KDA와 동일한 키 방식 → 동일 매칭 보장)
            if puuid:
                score_map[puuid] = round(ai_score, 1)
                dmg_map[puuid] = int(dmg_dealt)
            score_map[f"{t_id}_{c_id}"] = round(ai_score, 1)
            dmg_map[f"{t_id}_{c_id}"] = int(dmg_dealt)
            # 📊 [v82.26] 상세지표 팩 — 시트 '지표' 1열에 압축 저장(열 증식 방지). DPM/GPM/분당CS/골드대비딜은 g·cs·m으로 파생 계산.
            try:
                # [v82.28] op = 오브젝트 처치 관여율(%) — (내 용+바론 처치)/(팀 용+바론 처치). EOG는 어시 미제공이라 킬 기준(백필 Match-V5분은 관여 포함).
                _to = _team_obj.get(t_id, 0)
                _op_part = f"|op{round((int(dragon_k) + int(baron_k)) / _to * 100)}" if _to > 0 else ""
                _met = (f"g{int(gold_earned)}|cs{int(minions) + int(neutral)}|m{mins:.1f}|kp{round(kp * 100)}"
                        f"|vs{int(vision)}|cw{int(ctrl_wards)}|wp{int(wards_placed)}|wk{int(wards_killed)}"
                        f"{_op_part}|tk{int(turret_kills)}|dt{int(dmg_taken)}|hs{int(heal_amount + shield_amount)}"
                        f"|dr{int(dragon_k)}|br{int(baron_k)}")
                if puuid: metrics_map[puuid] = _met
                metrics_map[f"{t_id}_{c_id}"] = _met
            except Exception: pass
            
            p_achieves = []
            
            if not is_aram:
                if is_win and game_duration <= 960: p_achieves.append("⏱ [이차가 식기전에] 16분 이전 게임 승리자")
                if is_win and game_duration >= 3000: p_achieves.append("⏳ [진흙탕싸움] 50분 이상 게임 승리자")
                if is_win and deaths == 0: p_achieves.append("🛡 [불사대마왕] 노데스 게임 승리")
                if is_win and dmg_dealt >= 80000: p_achieves.append("⚔ [사디스트] 딜량 8만이상 달성 후 승리")
                if is_win and dmg_taken >= 120000: p_achieves.append("🩸 [마조히스트] 받은피해량 12만이상 달성 후 승리")
                if penta >= 1: p_achieves.append(f"💀 [학살자] 펜타킬 {penta}회 달성")
                    
                opp_t_id = 200 if t_id == 100 else 100
                opp_p = role_map[opp_t_id].get(role, {})
                opp_stats = opp_p.get('stats', opp_p)
                
                if opp_stats:
                    opp_gold = opp_stats.get('goldEarned', opp_stats.get('GOLD_EARNED', 0))
                    opp_lvl = opp_stats.get('champLevel', opp_stats.get('LEVEL', 0))
                    opp_kp = opp_stats.get('kills', opp_stats.get('CHAMPIONS_KILLED', 0)) + opp_stats.get('assists', opp_stats.get('ASSISTS', 0))
                    opp_assists = opp_stats.get('assists', opp_stats.get('ASSISTS', 0))
                    
                    if game_duration <= 2400 and (gold_earned - opp_gold) >= 5000:
                        p_achieves.append(f"💰 [빈부격차] 40분 이전 맞라이너 5000골드 이상 격차 발생 (+{gold_earned - opp_gold:,}G)")
                    if role == "TOP" and is_win and (champ_level - opp_lvl) >= 4:
                        p_achieves.append(f"💪 [(탑) 탑 차이] 상대 탑보다 4레벨 이상 격차로 승리 (나: {champ_level}렙 vs 적: {opp_lvl}렙)")
                    if role == "JUNGLE" and is_win and game_duration >= 1800 and (kills+assists) >= (opp_kp * 2) and (kills+assists) >= 5:
                        p_achieves.append(f"🌲 [(정글) 정글 차이] 30분+ 게임에서 상대 정글보다 킬관여(K+A) 2배 이상 달성 후 승리 (나: {kills+assists} vs 적: {opp_kp})")
                    if role == "UTILITY" and is_win and game_duration >= 1800 and assists >= (opp_assists * 2) and assists >= 10:
                        p_achieves.append(f"🧿 [(서폿) 서폿 차이] 30분+ 게임에서 상대 서폿보다 어시스트 2배 이상 달성 후 승리 (나: {assists} vs 적: {opp_assists})")

                if role == "UTILITY" and game_duration >= 1800:
                    ally_adc = role_map[t_id].get('BOTTOM', {})
                    if ally_adc:
                        adc_stats = ally_adc.get('stats', ally_adc)
                        adc_dmg = adc_stats.get('totalDamageDealtToChampions', adc_stats.get('TOTAL_DAMAGE_DEALT_TO_CHAMPIONS', 0))
                        if dmg_dealt > adc_dmg and dmg_dealt > 0:
                            p_achieves.append(f"💥 [(서폿) 이것도 못 넣냐] 30분 이후 게임에서 아군 원딜보다 딜량 높음 (서폿: {dmg_dealt:,} vs 원딜: {adc_dmg:,})")
                
                if penta >= 2 and is_win and role == "BOTTOM":
                    p_achieves.append(f"👑 [(원딜) 펜타킬 2회] 한 게임 펜타킬 2회 이상 달성 후 승리 ({penta}회)")

            if p_achieves:
                clean_name = name.split('#')[0]
                ach_str = f"👑 [{clean_name}]\n"
                for a in p_achieves: ach_str += f"  - {a}\n"
                achievements.append(ach_str)

        if not is_aram:
            total_kills = teams[100]['kills'] + teams[200]['kills']
            if total_kills >= 100:
                for t_id in [100, 200]:
                    if teams[t_id]['win']:
                        # [2026-09-26 사장님 제보 '전투민족 떴는데 역할이 안 붙는다'] 팀 타이틀은 괄호가 사람 이름이 아니라
                        #   봇이 누구에게 줄지 몰랐다 → 승리팀 명단을 다음 줄 '└ 획득: …' 로 싣는다(봇 _parse_title_awards 가 읽음).
                        _side = "블루팀" if t_id == 100 else "레드팀"
                        _cl = f"🔥 [전투민족] 양팀 도합 100킬 이상 돌파! ({_side} 승리 / 총 {total_kills}킬)"
                        if _win_names: _cl += "\n   └ 획득: " + ", ".join(_win_names)
                        achievements.append(_cl)
                        break

        if player_scores:
            ps = sorted(player_scores, key=lambda x: x['score'], reverse=True)
            # 🔥 봇/빈 puuid는 시트 행과 매칭이 안 돼 역적이 누락되므로, 유효 puuid 보유자를 우선 선정
            def _valid_pu(p):
                u = str(p.get('puuid', '')).strip().lower()
                return bool(u) and u != 'none' and not u.startswith('bot_') and not u.startswith('temp')
            pool = [p for p in ps if _valid_pu(p)]
            if len(pool) < 2: pool = ps              # 유효자가 2명 미만이면 전체 사용(역적 임계 표본)
            mvp = next((p for p in ps if _valid_pu(p)), ps[0])   # (임시 기본값) — 아래서 이긴팀 기준으로 재선정

            # 🔥 [V81.25] MVP=이긴팀 최고 · ACE=진팀 최고 · 역적=진팀 최저(편향수정).
            win_t = next((tid for tid in (100, 200) if teams.get(tid, {}).get('win')), None)
            if win_t:
                winners = [p for p in pool if p.get('t_id') == win_t]
                losers  = [p for p in pool if p.get('t_id') != win_t]
            else:                                    # 승패 불명(드묾) → 전체를 한 풀로(구버전 호환)
                winners, losers = pool, []
            # 🎯 [2026-12-10] 사장님 선택 「B 포지션 평균 대비」 — 원점수 1등은 원딜 MVP 36%·서폿 7%로 쏠려서
            #   같은 포지션 클랜 평균과 비교한 Z점수 1등을 뽑는다(지난 2,463판 재계산: 포지션별 MVP 15~23%).
            #   리포트·시트에 남는 AI점수는 원점수 그대로. 칼바람·포지션 미상은 전체 평균 눈금으로 같은 줄에 세운다.
            _rk = (lambda x: role_z_score(x['score'], x.get('role'), is_aram))
            if winners: mvp = max(winners, key=_rk)                          # 이긴팀 포지션 대비 최고
            ace = max(losers, key=_rk) if losers else None                    # 진팀 포지션 대비 최고

            # 역적: 진팀(없으면 전체)에서 '같은 역할 맞상대(평균 상한 cap)보다 크게 뒤진 사람'.
            #   AI점수는 역할마다 절대 스케일이 달라(원딜·미드 천장↑, 서폿↓) 전체 최저/−1σ 방식이
            #   원딜·미드를 자주, 서폿을 거의 안 잡던 편향(시뮬 8만판: 미드30%·원딜28% vs 서폿11%)을 제거.
            #   상대 스머프가 격차를 부풀려 멀쩡한 사람을 역적 만드는 것 방지 위해 상대점수는 게임평균까지 cap.
            troll_pool = losers if losers else pool
            _sc = [p['score'] for p in pool]
            _avg = sum(_sc) / len(_sc)
            ROLE_DEFICIT_MARGIN = 38.0   # [V81.26] 역적은 '한 판을 크게 말아먹은' 경우만 — 시뮬상 게임당 ~15%(5판에 한번 미만)
            def _same_role_opp_best(p):
                opp_t = 200 if p.get('t_id') == 100 else 100
                r = p.get('role', 'NONE')
                if r in ('NONE', '', None): return None
                cands = [q['score'] for q in pool if q.get('t_id') == opp_t and q.get('role') == r]
                return max(cands) if cands else None
            troll = None
            if not is_aram:
                deficits = []
                for p in troll_pool:
                    if p is mvp or p is ace: continue
                    ob = _same_role_opp_best(p)
                    if ob is None: continue
                    ref = min(ob, _avg)
                    deficits.append((ref - p['score'], p))
                if deficits:
                    gap, cand = max(deficits, key=lambda x: x[0])
                    if gap >= ROLE_DEFICIT_MARGIN: troll = cand
            if troll is None:                        # ARAM·역할매칭 불가 → 진팀(전체) 최저가 평균−max(8,1σ) 아래면
                cand = min(troll_pool, key=lambda x: x['score']) if troll_pool else None
                if cand is not None and cand is not mvp and cand is not ace:
                    _std = (sum((x - _avg) ** 2 for x in _sc) / max(1, len(_sc) - 1)) ** 0.5
                    if cand['score'] < _avg - max(18.0, 1.5 * _std): troll = cand   # [V81.26] 폴백도 강화(엄청 못한 판만)

            mvp_puuid_out = mvp.get('puuid', '')
            mvp_cid_out = mvp.get('c_id', 0)
            mvp_team_id_out = mvp.get('t_id', 0)
            if ace:
                ace_puuid_out = ace.get('puuid', '')
                ace_cid_out = ace.get('c_id', 0)
                ace_team_id_out = ace.get('t_id', 0)
            if troll:
                troll_puuid_out = troll.get('puuid', '')
                troll_cid_out = troll.get('c_id', 0)
                troll_team_id_out = troll.get('t_id', 0)

            def _champ_kr(x):   # [V81.47] MVP/ACE/역적 사용 챔피언명(한글). 조회 실패 시 빈 문자열 → 괄호 생략
                try: cid = int(x.get('c_id', 0))          # 매치히스토리 폴백 경로에서 문자열로 올 수 있어 정수화(리뷰반영)
                except Exception: cid = 0
                info = champ_map.get(cid) if isinstance(champ_map, dict) else None
                if isinstance(info, dict) and info.get('kor'): return info['kor']
                if isinstance(info, str) and info: return info
                g = global_champ_map.get(cid)             # 공백 보존된 한글명 폴백(GLOBAL_NUMERIC은 공백제거라 '리 신'→'리신' 되는 문제 회피)
                if isinstance(g, dict) and g.get('kor'): return g['kor']
                return GLOBAL_NUMERIC_CHAMP_MAP.get(cid, '')

            # [2026-07-16 사장님 지시] 시인성 향상 — MVP/ACE/역적 아래 K/D/A·딜량 상세 한 줄(_stat_line) 제거.
            #   (KDA·딜량은 시트·웹 전적에 그대로 기록됨. 리포트는 '누가 MVP/ACE/역적인가'만 간결히.)
            report_lines = []
            report_lines.append(f"🏆 [MVP] {mvp['name'].split('#')[0]}" + (f" ({_champ_kr(mvp)})" if _champ_kr(mvp) else "") + f" (AI점수 {mvp['score']:.1f}점)")
            if ace:
                report_lines.append(f"🔥 [ACE] {ace['name'].split('#')[0]}" + (f" ({_champ_kr(ace)})" if _champ_kr(ace) else "") + f" (AI점수 {ace['score']:.1f}점)")
            if troll:
                report_lines.append(f"💀 [역적] {troll['name'].split('#')[0]}" + (f" ({_champ_kr(troll)})" if _champ_kr(troll) else "") + f" (AI점수 {troll['score']:.1f}점)")
            else:
                report_lines.append("✨ 이번 경기는 역적 없이 다들 제 몫을 했어요!")

            achievements.insert(0, "\n".join(report_lines) + "\n")

    except Exception:
        try:                                        # 무음 실패 → 로그 파일에 흔적 남겨 디버깅 가능하게(드물게만 실행)
            import traceback
            with open(resource_path("score_error.log"), "a", encoding="utf-8") as _lf:
                _lf.write(traceback.format_exc() + "\n")
        except Exception: pass
    
    return achievements, mvp_puuid_out, mvp_cid_out, mvp_team_id_out, ace_puuid_out, ace_cid_out, ace_team_id_out, troll_puuid_out, troll_cid_out, troll_team_id_out, kda_map, score_map, dmg_map, item_map, metrics_map, pos_final_map

def ad_banner_engine():
    global gui_data
    last_config = ""
    while True:
        try:
            headers = {"Cache-Control": "no-cache", "User-Agent": "Mozilla/5.0"}
            req = requests.get("https://raw.githubusercontent.com/kjp1583-art/squad-analyzer/main/ad_config.txt", headers=headers, timeout=5)
            
            if req.status_code == 200:
                current_config = req.text.strip()
                if current_config and current_config != last_config:
                    new_ads = []
                    for line in current_config.split('\n'):
                        line = line.strip()
                        if not line: continue
                        img_url, click_url = None, None
                        
                        if "<a " in line.lower() and "<img " in line.lower():
                            href_match = re.search(r'href=[\'"]([^\'"]+)', line)
                            src_match = re.search(r'src=[\'"]([^\'"]+)', line)
                            if href_match and src_match:
                                click_url = href_match.group(1)
                                img_url = src_match.group(1).replace("&amp;", "&")
                        elif "|" in line:
                            parts = line.split('|')
                            if len(parts) >= 2:
                                img_url = parts[0].strip()
                                click_url = parts[1].strip()

                        if img_url and click_url and PILLOW_INSTALLED:
                            try:
                                img_res = requests.get(img_url, headers=headers, timeout=5)
                                if img_res.status_code == 200:
                                    pil_img = Image.open(BytesIO(img_res.content)).convert('RGBA')
                                    # 📐 헤더가 슬림해져도 배너가 눌리지 않게 — 비율 유지 가운데 크롭.
                                    pil_img = ImageOps.fit(pil_img, (AD_BANNER_W, AD_BANNER_H),
                                                           method=Image.Resampling.LANCZOS)
                                    new_ads.append({"img_obj": pil_img, "link": click_url})
                            except Exception: pass

                    with gui_lock:
                        if new_ads:
                            gui_data["ad_list"] = new_ads
                            gui_data["ad_index"] = 0
                            gui_data["last_ad_time"] = 0
                        last_config = current_config
        except Exception: pass
        time.sleep(60)

# =========================================================================
# 🚫 V80.0 GUI 렌더링 엔진 (Thread Safe UI Updates)
# =========================================================================
class TierAdminWindow(tk.Toplevel):
    """관리자용 내부티어 편집기 — CLAN_TIERS 시트에 부여/변경/삭제 (웹·앱 자동 반영)."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title("내부티어 관리 (관리자)")
        self.geometry("560x660")
        self.configure(bg=theme.BG)
        self.attributes("-topmost", True)
        self._all = []; self._view = []
        self._build()
        self._refresh()
        theme.apply_dark_titlebar(self)   # 상단 흰 제목표시줄 → 다크 캡션

    def _build(self):
        top = tk.Frame(self, bg=theme.BG_BAR); top.pack(fill="x")
        tk.Label(top, text="🎖 내부티어 관리", bg=theme.BG_BAR, fg=theme.GOLD,
                 font=UF(15, "bold")).pack(side="left", padx=theme.SP_4, pady=theme.SP_3)

        form = tk.Frame(self, bg=theme.BG); form.pack(fill="x", padx=theme.SP_4, pady=(theme.SP_3, theme.SP_1))
        tk.Label(form, text="닉네임", bg=theme.BG, fg=theme.TEXT, font=UF(11)).grid(row=0, column=0, sticky="w", pady=theme.SP_1)
        self.name_var = tk.StringVar()
        tk.Entry(form, textvariable=self.name_var, bg=theme.BG_INPUT, fg=theme.TEXT, insertbackground=theme.TEXT,
                 font=UF(12), **theme.hairline()).grid(row=0, column=1, padx=theme.SP_2, pady=theme.SP_1, sticky="we")
        tk.Label(form, text="티어", bg=theme.BG, fg=theme.TEXT, font=UF(11)).grid(row=1, column=0, sticky="w", pady=4)
        self.tier_var = tk.StringVar(value="1上")   # 신규 부여 기본값(0티어 오지정 방지). 목록 클릭 시 자동 대체
        ttk.Combobox(form, textvariable=self.tier_var, values=TIER_ORDER_LIST, state="readonly",
                     width=10, font=UF(12)).grid(row=1, column=1, padx=theme.SP_2, pady=theme.SP_1, sticky="w")
        form.columnconfigure(1, weight=1)

        btns = tk.Frame(self, bg=theme.BG); btns.pack(fill="x", padx=theme.SP_4, pady=theme.SP_1)
        theme.make_button(btns, "💾 부여 / 변경 저장", "success", pady=theme.SP_1, command=self._save).pack(side="left")
        theme.make_button(btns, "🗑 선택 삭제", "danger", pady=theme.SP_1, command=self._delete).pack(side="left", padx=theme.SP_2)
        tk.Label(self, text="이름 입력 후 티어 선택 → 저장 (있으면 변경·없으면 추가). 아래 목록 클릭 시 폼 자동입력. 웹·앱 자동 반영.",
                 bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9), wraplength=520, justify="left").pack(fill="x", padx=theme.SP_4, pady=(theme.SP_1, theme.SP_2))

        lf = tk.Frame(self, bg=theme.BG); lf.pack(fill="both", expand=True, padx=theme.SP_4, pady=(0, theme.SP_3))
        tk.Label(lf, text="🔎 검색", bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9)).pack(anchor="w")
        self.search_var = tk.StringVar()
        tk.Entry(lf, textvariable=self.search_var, bg=theme.BG_INPUT, fg=theme.TEXT, insertbackground=theme.TEXT,
                 font=UF(11), **theme.hairline()).pack(fill="x", pady=(0, theme.SP_2))
        self.search_var.trace_add("write", lambda *a: self._render_list())
        self.listbox = tk.Listbox(lf, bg=theme.BG_INPUT, fg=theme.TEXT, font=UF(11),
                                  selectbackground=theme.BG_RAISED, selectforeground=theme.TEXT,
                                  activestyle="none", **theme.hairline())
        self.listbox.pack(fill="both", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

    def _refresh(self):
        # 창이 즉시 뜨도록 시트 읽기는 백그라운드에서 (429/느린 연결 시 메인스레드 프리징으로 창이 안 뜨던 문제 방지)
        try: self.title("내부티어 관리 (관리자) — 불러오는 중…")
        except Exception: pass
        self._pending = None; self._poll_n = 0
        def _work():
            try:
                data = sorted(list_clan_tiers(),
                              key=lambda x: (TIER_ORDER_LIST.index(x[1]) if x[1] in TIER_ORDER_LIST else 99, x[0]))
            except Exception:
                data = []
            self._pending = data   # 참조 대입은 GIL 하에서 원자적 — 메인스레드가 폴링
        threading.Thread(target=_work, daemon=True).start()
        self._poll_refresh()

    def _poll_refresh(self):
        try:
            if not self.winfo_exists(): return
        except Exception:
            return
        if self._pending is not None:
            self._all = self._pending; self._pending = None
            self._render_list(); return
        self._poll_n += 1
        if self._poll_n > 80:   # 약 12초 후 타임아웃 → 스피너 해제
            self._all = []; self._render_list()
            try: self.title("내부티어 관리 (관리자) — 시트 연결 확인 필요")
            except Exception: pass
            return
        try: self.after(150, self._poll_refresh)
        except Exception: pass

    def _render_list(self):
        q = tnorm(self.search_var.get())
        self.listbox.delete(0, tk.END); self._view = []
        for nm, t in self._all:
            if q and q not in tnorm(nm): continue
            self.listbox.insert(tk.END, "  " + t + "    " + nm); self._view.append((nm, t))
        self.title("내부티어 관리 (관리자) — 총 " + str(len(self._all)) + "명")

    def _on_select(self, e):
        sel = self.listbox.curselection()
        if not sel: return
        nm, t = self._view[sel[0]]
        self.name_var.set(nm); self.tier_var.set(t)

    def _save(self):
        nm = self.name_var.get().strip(); t = self.tier_var.get().strip()
        if not nm: messagebox.showwarning("티어 관리", "닉네임을 입력하세요."); return
        if t not in TIER_ORDER_LIST: messagebox.showwarning("티어 관리", "티어를 선택하세요."); return
        if save_clan_tier(nm, t):
            messagebox.showinfo("티어 관리", "저장됨: " + nm + " → " + t + "\n(웹·앱 자동 반영)")
            self.name_var.set(""); self._refresh()
        else:
            messagebox.showerror("티어 관리", "저장 실패 (시트 연결을 확인하세요).")

    def _delete(self):
        nm = self.name_var.get().strip()
        if not nm: messagebox.showwarning("티어 관리", "삭제할 닉네임을 목록에서 선택하세요."); return
        if messagebox.askyesno("티어 관리", "'" + nm + "' 티어를 삭제할까요?"):
            if delete_clan_tier(nm):
                messagebox.showinfo("티어 관리", "삭제됨: " + nm); self.name_var.set(""); self._refresh()
            else:
                messagebox.showerror("티어 관리", "삭제 실패 (목록에 없거나 시트 오류).")

def _process_running(exe_name):
    """그 exe 가 돌고 있나 — ctypes 프로세스 열람(수 밀리초, 프로세스 생성 없음).
       [v83.96] 예전 stealth_monitor 는 3초마다 `tasklist` 를 subprocess 로 띄워 확인했다 —
       저사양 PC에서 3초마다 30~40MB 프로세스를 새로 만드는 비용이 계속 CPU·디스크를 먹었다.
       읽을 수 없으면 None(호출부가 창 존재로 판단)."""
    try:
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        class _PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
        k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        snap = k.CreateToolhelp32Snapshot(0x00000002, 0)   # TH32CS_SNAPPROCESS
        if not snap or int(snap) == -1:
            return None
        try:
            ent = _PROCESSENTRY32W(); ent.dwSize = ctypes.sizeof(ent)
            target = str(exe_name or "").lower()
            ok = k.Process32FirstW(snap, ctypes.byref(ent))
            while ok:
                if str(ent.szExeFile or "").lower() == target:
                    return True
                ok = k.Process32NextW(snap, ctypes.byref(ent))
            return False
        finally:
            try: k.CloseHandle(snap)
            except Exception: pass
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════════════════
# 🪟 [2026-12-16 사장님 제보 '분석기가 백그라운드에서 실행 중인데 화면이 안 뜨고 작동도 제대로 안 한다']
#   원인: 단일 인스턴스 잠금(뮤텍스)이 '이미 실행 중'이면 두 번째 실행을 **아무 말 없이** 끝냈다.
#   그런데 이미 떠 있는 쪽이 ① 부팅 자동실행(--stealth)으로 숨어서 롤을 기다리는 중이거나
#   ② 화면 스레드가 멈춘(응답 없음) 상태면, 아이콘을 아무리 눌러도 창은 안 뜨고 프로세스만 남아 보인다.
#   이제 두 번째 실행은 그냥 꺼지지 않는다:
#     1) 먼저 떠 있는 분석기에게 '창 띄워' 신호(이벤트) → 화면 스레드가 받아 창을 앞으로 + 응답 신호.
#     2) 응답이 없으면 그 프로세스를 직접 본다 — 보이는 창이 살아 있으면 앞으로, 막 켜지는 중(90초 이내)이면 기다림,
#        숨었거나 멈춘 것이면 정리하고 이번 실행이 이어받는다.
#   부팅 자동실행(--stealth) 중복은 예전처럼 조용히 끝낸다(부팅 때 창을 띄우면 안 된다).
# ══════════════════════════════════════════════════════════════════════════════
SI_MUTEX_NAME = "Global\\SquadAnalyzer_SingleInstance"
SI_SHOW_EVENT = "Local\\SquadAnalyzer_ShowRequest"      # 두 번째 실행 → 기존 분석기: 창 띄워
SI_ACK_EVENT = "Local\\SquadAnalyzer_ShowAck"           # 기존 분석기(화면 스레드) → 두 번째 실행: 띄웠다
SI_ACK_WAIT_S = 8.0          # 기존 분석기가 응답할 때까지 기다리는 시간
SI_YOUNG_S = 90.0            # 이보다 최근에 켜진 프로세스는 '아직 켜지는 중' — 정리하지 않는다
SI_TITLE_PREFIX = "스쿼드해체분석기"
SI_EXE_NAMES = ("squad_analyzer.exe",)
_SI = {"mutex": None, "show": None, "ack": None, "k": None}


def _si_plan(acked, frozen, stealth, others):
    """두 번째 실행이 무엇을 할지(순수 함수 — 시험용).
       others: [{"pid": int, "age": 초 또는 None, "win": "visible"|"hidden"|"hung"|None}]
       반환: ("exit", 이유) | ("front", pid) | ("kill", [pid…]) | ("continue", 이유)"""
    if stealth: return ("exit", "boot-dup")            # 부팅 자동실행 중복 — 창을 띄우지 않는다
    if acked: return ("exit", "acked")                 # 기존 분석기가 창을 띄웠다
    if not frozen: return ("exit", "dev")              # 개발 실행(python)은 다른 프로세스를 건드리지 않는다
    others = [o for o in (others or []) if o and o.get("pid")]
    if not others: return ("exit", "no-holder")        # 잠금은 있는데 프로세스를 못 찾음(다른 세션 등) — 중복 실행 방지가 우선
    if any(o.get("win") == "visible" for o in others):
        return ("front", next(o["pid"] for o in others if o.get("win") == "visible"))
    if any((o.get("age") is not None and o["age"] < SI_YOUNG_S) for o in others):
        return ("exit", "starting")                    # 막 켜지는 중 — 신호는 남아 있어 창이 뜨면 앞으로 온다
    return ("kill", [o["pid"] for o in others])


def _si_k32():
    if _SI.get("k") is not None: return _SI["k"]
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    k.CreateEventW.restype = wintypes.HANDLE
    k.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    k.SetEvent.argtypes = [wintypes.HANDLE]; k.ResetEvent.argtypes = [wintypes.HANDLE]
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]; k.WaitForSingleObject.restype = wintypes.DWORD
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    k.GetSystemTimeAsFileTime.argtypes = [ctypes.POINTER(wintypes.FILETIME)]
    _SI["k"] = k        # 핸들 인자형(64비트)을 지정해 둔 전용 객체 — 이벤트 확인도 이걸로 한다
    return k


def _si_events():
    """창 띄우기 신호용 이벤트 두 개를 만든다(이미 있으면 연다). 자동 리셋 — 한 번 받으면 꺼진다."""
    try:
        k = _si_k32()
        if not _SI.get("show"): _SI["show"] = k.CreateEventW(None, False, False, SI_SHOW_EVENT)
        if not _SI.get("ack"): _SI["ack"] = k.CreateEventW(None, False, False, SI_ACK_EVENT)
    except Exception as e:
        print(f"[instance] 신호 이벤트 생성 실패: {type(e).__name__} {e}", flush=True)


def _si_pids_by_exe(names):
    """그 exe 이름(들)로 돌고 있는 PID 집합. 실패하면 빈 집합."""
    out = set()
    try:
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        class _PE(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
        k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PE)]
        k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PE)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        want = {str(n or "").lower() for n in names if n}
        snap = k.CreateToolhelp32Snapshot(0x00000002, 0)
        if not snap or int(snap) == -1: return out
        try:
            ent = _PE(); ent.dwSize = ctypes.sizeof(ent)
            ok = k.Process32FirstW(snap, ctypes.byref(ent))
            while ok:
                if str(ent.szExeFile or "").lower() in want: out.add(int(ent.th32ProcessID))
                ok = k.Process32NextW(snap, ctypes.byref(ent))
        finally:
            k.CloseHandle(snap)
    except Exception:
        pass
    return out


def _si_windows():
    """제목이 '스쿼드해체분석기' 로 시작하는 최상위 창 → [(hwnd, pid, 보이는지)]. 숨긴(withdraw) Tk 창도 제목은 남아 있다."""
    res = []
    try:
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _cb(hwnd, _lp):
            try:
                n = u.GetWindowTextLengthW(hwnd)
                if n > 0:
                    buf = ctypes.create_unicode_buffer(n + 1); u.GetWindowTextW(hwnd, buf, n + 1)
                    if buf.value.startswith(SI_TITLE_PREFIX):
                        pid = wintypes.DWORD(0); u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        res.append((hwnd, int(pid.value), bool(u.IsWindowVisible(hwnd))))
            except Exception: pass
            return True
        u.EnumWindows(PROC(_cb), 0)
    except Exception:
        pass
    return res


def _si_window_alive(hwnd, timeout_ms=2000):
    """창이 메시지를 처리하나(응답 없음이 아닌가). WM_NULL 을 시간 제한으로 보내 본다."""
    try:
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                                          wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
        out = ctypes.c_size_t(0)
        return bool(u.SendMessageTimeoutW(hwnd, 0x0000, 0, 0, 0x0002, int(timeout_ms), ctypes.byref(out)))   # SMTO_ABORTIFHUNG
    except Exception:
        return False


def _si_proc_age(k, pid):
    """프로세스가 켜진 지 몇 초. 모르면 None."""
    try:
        from ctypes import wintypes
        h = k.OpenProcess(0x1000, False, int(pid))            # PROCESS_QUERY_LIMITED_INFORMATION
        if not h: return None
        try:
            c, e, kt, ut = (wintypes.FILETIME() for _ in range(4))
            if not k.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut)): return None
            now = wintypes.FILETIME(); k.GetSystemTimeAsFileTime(ctypes.byref(now))
            f = lambda t: (int(t.dwHighDateTime) << 32) | int(t.dwLowDateTime)
            return max(0.0, (f(now) - f(c)) / 10_000_000.0)
        finally:
            k.CloseHandle(h)
    except Exception:
        return None


def _si_front(hwnd):
    try:
        u = ctypes.windll.user32
        if u.IsIconic(hwnd): u.ShowWindow(hwnd, 9)            # SW_RESTORE
        else: u.ShowWindow(hwnd, 5)                           # SW_SHOW
        u.SetForegroundWindow(hwnd)
    except Exception: pass


def _si_kill(k, pids):
    for pid in pids:
        try:
            h = k.OpenProcess(0x0001 | 0x00100000, False, int(pid))   # PROCESS_TERMINATE | SYNCHRONIZE
            if not h:
                print(f"[instance] PID {pid} 열기 실패(권한) — 정리 못 함", flush=True); continue
            try:
                ok = k.TerminateProcess(h, 1)
                k.WaitForSingleObject(h, 5000)
                print(f"[instance] 숨었거나 멈춘 분석기 PID {pid} 정리 {'완료' if ok else '실패'}", flush=True)
            finally:
                k.CloseHandle(h)
        except Exception as e:
            print(f"[instance] PID {pid} 정리 오류: {type(e).__name__} {e}", flush=True)


def _single_instance_acquire():
    """단일 인스턴스 잠금. 이미 떠 있으면 위 규칙대로 그 창을 불러오거나 정리한다.
       이번 실행이 이어서 켜져야 하면 반환하고, 끝나야 하면 여기서 프로세스를 끝낸다."""
    try:
        k = _si_k32()
    except Exception as e:
        print(f"[instance] kernel32 준비 실패 — 잠금 없이 계속: {e}", flush=True); return
    h = k.CreateMutexW(None, False, SI_MUTEX_NAME)
    err = ctypes.get_last_error()
    _SI["mutex"] = h                                         # 핸들을 쥐고 있어야 잠금이 유지된다
    _si_events()
    if not h:
        print(f"[instance] 잠금 생성 실패(오류 {err}) — 잠금 없이 계속", flush=True); return
    if err != 183: return                                    # ERROR_ALREADY_EXISTS 가 아니면 우리가 첫 실행
    stealth = "--stealth" in sys.argv
    frozen = bool(getattr(sys, "frozen", False))
    print(f"[instance] 이미 실행 중인 분석기가 있음 (stealth={stealth})", flush=True)
    acked = False
    if not stealth:
        try:
            k.ResetEvent(_SI["ack"]); k.SetEvent(_SI["show"])
            acked = (k.WaitForSingleObject(_SI["ack"], int(SI_ACK_WAIT_S * 1000)) == 0)
        except Exception: acked = False
    me = os.getpid()
    others = []
    if not stealth and not acked and frozen:
        # 정리 대상은 '분석기 exe 이름'으로 도는 프로세스만 — 같은 제목의 브라우저 탭(클랜 웹) 같은 남의 프로그램은 절대 건드리지 않는다
        pids = _si_pids_by_exe(set(SI_EXE_NAMES) | {os.path.basename(sys.executable)}) - {me}
        wins = [w for w in _si_windows() if w[1] in pids]
        for pid in sorted(pids):
            mine = [w for w in wins if w[1] == pid]
            st = None
            if mine:
                vis = [w for w in mine if w[2]]
                if vis and _si_window_alive(vis[0][0]): st = "visible"
                elif any(_si_window_alive(w[0]) for w in mine): st = "hidden"
                else: st = "hung"
            others.append({"pid": pid, "age": _si_proc_age(k, pid), "win": st, "hwnd": (mine[0][0] if mine else None)})
        print("[instance] 기존 프로세스: " + ", ".join(
            f"PID {o['pid']} 창={o['win'] or '없음'} 켜진지={'?' if o['age'] is None else int(o['age'])}초" for o in others), flush=True)
    act, arg = _si_plan(acked, frozen, stealth, others)
    if act == "exit":
        print(f"[instance] 이번 실행은 끝냄 ({arg})", flush=True); os._exit(0)
    if act == "front":
        hw = next((o.get("hwnd") for o in others if o["pid"] == arg), None)
        vis = [w for w in _si_windows() if w[1] == arg and w[2]]
        if vis: hw = vis[0][0]
        if hw: _si_front(hw)
        print(f"[instance] 떠 있는 창(PID {arg})을 앞으로 불러오고 이번 실행은 끝냄", flush=True); os._exit(0)
    if act == "kill":
        print(f"[instance] 기존 분석기가 응답하지 않음 — 정리 후 이번 실행이 이어받음: {arg}", flush=True)
        _si_kill(k, arg)
        try: k.ResetEvent(_SI["show"])                         # 죽은 쪽에 보낸 신호가 우리 창에 남지 않게
        except Exception: pass


def _si_take_show_request():
    """화면 스레드에서 부른다: '창 띄워' 신호가 와 있으면 True(그리고 응답 신호를 보낸다)."""
    try:
        if not _SI.get("show"): return False
        k = _si_k32()
        if k.WaitForSingleObject(_SI["show"], 0) != 0: return False
        if _SI.get("ack"): k.SetEvent(_SI["ack"])
        return True
    except Exception:
        return False


def _show_root_front(root):
    """숨김·최소화된 메인 창을 앞으로(화면 스레드 전용)."""
    try:
        root.deiconify()
        if root.state() == "iconic": root.state("normal")
        root.lift()
        root.attributes("-topmost", True)
        root.after(150, lambda: root.attributes("-topmost", False))
        try: root.focus_force()
        except Exception: pass
        with gui_lock: gui_data["is_hidden"] = False
    except Exception as e:
        print(f"[instance] 창 앞으로 불러오기 실패: {e}", flush=True)


# 🩺 화면 스레드 감시 — 멈추면 그때 모든 스레드가 어디 있었는지 로그에 남긴다(다음엔 원인을 바로 본다)
UI_STALL_S = 60.0
_UI_BEAT = [0.0]
_UI_STALL = {"logged": False}


def _ui_watchdog_loop():
    import faulthandler
    while True:
        time.sleep(15)
        try:
            b = _UI_BEAT[0]
            if not b: continue
            gap = time.time() - b
            if gap > UI_STALL_S and not _UI_STALL["logged"]:
                _UI_STALL["logged"] = True
                print(f"[watchdog] 화면 스레드가 {int(gap)}초째 응답 없음 — 스레드 위치 기록", flush=True)
                fh = _LOG_FH[0]
                if fh is not None:
                    try: fh.flush(); faulthandler.dump_traceback(file=fh, all_threads=True); fh.flush()
                    except Exception: pass
            elif gap <= UI_STALL_S and _UI_STALL["logged"]:
                _UI_STALL["logged"] = False
                print("[watchdog] 화면 스레드 다시 응답함", flush=True)
        except Exception:
            pass


# 🔍 [2026-12-15 사장님 요청 '윈도우 텍스트 배율(125%)을 분석기에는 반영하지 말고 100% 고정']
#   ① 프로세스를 DPI 인식으로 선언 → Windows 가 창을 통째로 늘리지 않는다(늘리면 글자가 흐려짐).
#   ② 그런데 DPI 인식 상태의 Tk 는 시작할 때 'tk scaling' 을 화면 DPI/72 로 잡는다(125% = 120/72 = 1.667).
#      포인트 단위 폰트(UF(11) 등)·ttk 기본 폰트가 전부 그만큼 커져 배율을 따라가 버린다.
#      → 100% 기준값(96/72)으로 고정하면 어떤 배율(100·125·150%)에서도 100% 때와 같은 픽셀 크기가 된다.
#   창 크기·여백·이미지는 원래 픽셀 단위라 ①만으로 이미 100% 고정이다. 제목 표시줄은 Windows 가 그려 배율을 따른다.
UI_TK_SCALING_100 = 96 / 72

def _dpi_aware_process():
    """OS 가 창을 확대(비트맵 늘이기)하지 않게 프로세스를 DPI 인식으로 선언. 창을 만들기 전에 불러야 한다."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)      # 시스템 DPI 인식(Windows 8.1+)
        return
    except Exception: pass
    try: ctypes.windll.user32.SetProcessDPIAware()          # 옛 Windows 폴백
    except Exception: pass

def _lock_tk_scaling_100(root):
    """Tk 의 포인트→픽셀 환산을 100% 배율 값으로 고정한다(윈도우 배율 무시)."""
    try: root.tk.call("tk", "scaling", UI_TK_SCALING_100)
    except Exception: pass

def create_graphic_ui():
    _dpi_aware_process()

    root = tk.Tk()
    _lock_tk_scaling_100(root)   # 위젯·폰트를 만들기 전에 — 이후 만드는 모든 창이 100% 크기
    root.title("스쿼드해체분석기 [v" + str(CURRENT_VERSION) + "]")   # 마케팅 부제만 제거·버전은 유지(사장님 요청 — 실행 버전 확인용)
    
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    
    # [v82.18] 1순위: 지난 종료 시 저장된 창 크기(win_last) — 사용자가 조절한 크기를 그대로 복원
    # [v82.17] 2순위: 프리셋 / 3순위: auto(화면 맞춤)
    _preset = APP_CONFIG.get("win_preset", "auto")
    _last = str(APP_CONFIG.get("win_last") or "")
    _mres = re.fullmatch(r"(\d{3,4})x(\d{3,4})", _last)
    if _last == "max":
        root.geometry(f"{min(1560, int(screen_w*0.95))}x{min(1150, int(screen_h*0.95))}")
        root.state('zoomed')
    elif _mres:
        _lw, _lh = int(_mres.group(1)), int(_mres.group(2))
        root.geometry(f"{min(_lw, int(screen_w*0.95))}x{min(_lh, int(screen_h*0.95))}")
    elif _preset in WIN_PRESETS:
        _pw, _ph = WIN_PRESETS[_preset]
        app_w = min(_pw, int(screen_w * 0.95)); app_h = min(_ph, int(screen_h * 0.95))
        root.geometry(f"{app_w}x{app_h}")
    else:
        app_w = min(1560, int(screen_w * 0.95))   # [v82.16] 가로 +10%
        app_h = min(1150, int(screen_h * 0.95))   # [v82.10] 세로 +10%
        root.geometry(f"{app_w}x{app_h}")
        if _preset == "max" or screen_h <= 1080: root.state('zoomed')

    # 📐 [2026-12-05 사장님 제보 '해상도를 조절하면 텍스트가 잘린다'] 최소 창 크기 — 이보다 작으면
    #    메뉴·슬롯 글자를 어떻게 줄여도 서로 겹치거나 잘린다. (작은 화면에선 화면의 90% 까지만 요구)
    try: root.minsize(min(WIN_MIN_W, int(screen_w * 0.9)), min(WIN_MIN_H, int(screen_h * 0.9)))
    except Exception: pass

    BG_MAIN = theme.BG
    root.configure(bg=BG_MAIN)
    # 🎨 [디자인 리뉴얼] ttk 위젯(콤보·스크롤바·체크·탭·트리)을 다크 토큰으로 통일 —
    #    이걸 빼면 Windows 기본 밝은 회색 위젯이 다크 화면에 섞여 보인다. 실패해도 앱은 그대로 뜬다.
    theme.apply_ttk_theme(root)

    try: root.iconbitmap(resource_path("icon.ico"))
    except Exception: pass

    is_stealth = "--stealth" in sys.argv
    with gui_lock: gui_data["is_hidden"] = is_stealth
    if is_stealth: root.withdraw()

    # 🪟 [v82.30] 창 표시상태 추적 — 기존엔 --stealth/트레이 숨김만 '숨김'으로 쳐서,
    #   작업표시줄로 최소화해두면 롤을 켜도 자동 팝업이 동작하지 않았다.
    def _on_root_unmap(e):
        if e.widget is root:
            with gui_lock: gui_data["is_hidden"] = True
    def _on_root_map(e):
        if e.widget is root:
            with gui_lock: gui_data["is_hidden"] = False
    root.bind("<Unmap>", _on_root_unmap)
    root.bind("<Map>", _on_root_map)
    # 🪟 [2026-11-27] 상단 흰 제목표시줄 → 앱 배경색 DWM 다크 캡션(네이티브 스냅·리사이즈·작업표시줄 아이콘 유지).
    #    <Map> 재적용 바인딩을 쓰므로 위 표시상태 바인딩 뒤에 건다(먼저 걸면 덮어쓴다).
    theme.apply_dark_titlebar(root, bg_hex=BG_MAIN)

    def stealth_monitor():
        was_running = False
        while True:
            try:
                is_running = _process_running("LeagueClient.exe")
                if is_running is None:      # 프로세스 열람이 막힌 환경 — 클라 창 유무로 대신 판단(프로세스 생성 없음)
                    try:
                        is_running = bool(ctypes.windll.user32.FindWindowW("RCLIENT", None))
                    except Exception:
                        is_running = False
                
                if is_running and not was_running:
                    with gui_lock:
                        auto_show = APP_CONFIG.get("lol_auto_show", True)
                        is_hid = gui_data.get("is_hidden", False)
                    if auto_show and is_hid:
                        root.after(0, root.deiconify)
                        root.after(0, lambda: root.state('normal') if root.state()=='iconic' else None)
                        root.after(0, root.lift)
                        root.after(0, lambda: root.attributes('-topmost', True))
                        root.after(100, lambda: root.attributes('-topmost', False))
                        with gui_lock: gui_data["is_hidden"] = False
                was_running = is_running
            except Exception: pass
            time.sleep(3)
            
    threading.Thread(target=stealth_monitor, daemon=True).start()

    position_images = {}
    tier_images = {}
    
    def robust_load_image(file_name, target_size):
        if not PILLOW_INSTALLED: return None
        try:
            pil_img = Image.open(resource_path(file_name))
            resized = pil_img.resize((target_size, target_size), Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(resized)
        except Exception: return None

    # 🎨 [v81.93] T1 '내 꾸미기' 엠블럼 — 비율 유지 로드(로고 왜곡 방지). 번들 실패 시 None(조용히 미표시).
    # [v82.8] 엠블럼 라벨 로더 제거 — 프레임 이미지에 로고 포함(별도 엠블럼 미사용)

    # [v82.18] 엠블럼 로더 — variant별 로고를 팀 배경색 위에 합성(높이 26px, 원본 비율 유지). 캐시.
    _T1_REG = set()   # 엠블럼이 표시된 슬롯(bf) 레지스트리 — 매 사이클 스윕으로 잔상 원천 차단
    _T1_EMB_CACHE = {}
    _SPROUT_CACHE = {}
    _SPROUT_H = {}      # (폰트 이름, 크기) → 새싹 높이(px)
    def _sprout_photo(bg, h):
        """🌱 새싹 아이콘 — 흙 한 줌 + 줄기 + 물방울 잎 두 장. 파일 없이 그린다(8배로 그려 줄여 작아도 또렷).
           라벨 배경색 위에 합성(T1 엠블럼과 같은 이유 — 라벨 투명 불가). (배경, 높이)별 캐시."""
        if not PILLOW_INSTALLED: return None
        key = (str(bg), int(h))
        if key in _SPROUT_CACHE: return _SPROUT_CACHE[key]
        try:
            from PIL import ImageDraw as _ID
            S = 8; W = H = max(10, int(h)); cw, ch = W * S, H * S
            im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = _ID.Draw(im)
            OUT = (18, 60, 26, 255); SOIL = (122, 84, 52, 255); SOIL_O = (60, 38, 22, 255)
            STEM = (96, 184, 72, 255); VEIN = (205, 248, 170, 255)
            def _bez(p0, p1, p2, p3, n=24):
                return [((1-t)**3*p0[0] + 3*(1-t)**2*t*p1[0] + 3*(1-t)*t*t*p2[0] + t**3*p3[0],
                         (1-t)**3*p0[1] + 3*(1-t)**2*t*p1[1] + 3*(1-t)*t*t*p2[1] + t**3*p3[1]) for t in [i / n for i in range(n + 1)]]
            def _leaf(base, tip, bulge, fill):
                bx, by = base; tx, ty = tip; dx, dy = tx - bx, ty - by; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
                a = _bez(base, (bx+dx*.25+nx*bulge, by+dy*.25+ny*bulge), (bx+dx*.75+nx*bulge*.9, by+dy*.75+ny*bulge*.9), tip)
                b = _bez(tip, (bx+dx*.75-nx*bulge*.9, by+dy*.75-ny*bulge*.9), (bx+dx*.25-nx*bulge, by+dy*.25-ny*bulge), base)
                d.polygon(a + b[1:], fill=fill, outline=OUT, width=int(S * 1.1))
                d.line([base, (bx + dx * .8, by + dy * .8)], fill=VEIN, width=max(1, int(S * .9)))
            sx = cw * .5; top = (sx, ch * .46)
            d.ellipse([cw*.16, ch*.80, cw*.84, ch*1.08], fill=SOIL, outline=SOIL_O, width=int(S * 1.2))
            d.line([sx, ch*.90, sx, top[1]], fill=OUT, width=int(S * 3.8))
            d.line([sx, ch*.89, sx, top[1] + S*.6], fill=STEM, width=int(S * 2.2))
            _leaf(top, (cw*.05, ch*.22), ch*.17, (98, 196, 80, 255))
            _leaf(top, (cw*.97, ch*.06), ch*.21, (128, 220, 92, 255))
            d.ellipse([sx - S*1.5, top[1] - S*1.5, sx + S*1.5, top[1] + S*1.5], fill=STEM)
            im = im.resize((W, H), Image.Resampling.LANCZOS)
            gap = max(2, H // 6)                              # 이름과 붙지 않게 오른쪽 여백(compound 는 간격 옵션이 없다)
            base = Image.new("RGBA", (W + gap, H), bg)
            base.alpha_composite(im, (0, 0))
            ph = ImageTk.PhotoImage(base)
            _SPROUT_CACHE[key] = ph
            return ph
        except Exception: return None

    def _apply_newbie(slot, p, s):
        """🌱 가입 7일 이내(_is_newbie)면 이름 바로 앞에 새싹. 아니면 지운다. 상태가 그대로면 아무것도 안 한다(1초 주기 리드로우 방지)."""
        try:
            lbl = slot[0]
            on = bool(p) and _is_newbie(str((p or {}).get('name', '')), (s or {}).get("first"))
            if not on:
                if getattr(lbl, "_sprout", None) is not None:
                    lbl.config(image="", compound="none"); lbl._sprout = None
                return
            fk = str(lbl.cget("font"))
            try: _f = tkfont.nametofont(fk); ck = (fk, _f.actual("size"))   # 창 크기 변경(UF 배율)은 같은 이름 폰트의 크기만 바꾼다 → 크기까지 키로
            except Exception: _f = None; ck = (fk, None)
            h = _SPROUT_H.get(ck)
            if h is None:                                   # 폰트·크기별 한 번만 잰다 — 1초마다 Font 를 새로 만들면 Tk 폰트가 쌓인다
                try: h = max(12, int((_f or tkfont.Font(font=lbl.cget("font"))).metrics("linespace") * 0.92))
                except Exception: h = 20
                _SPROUT_H[ck] = h
            bg = lbl.cget("bg"); key = (bg, h)
            if getattr(lbl, "_sprout", None) == key: return
            ph = _sprout_photo(bg, h)
            if ph is None: return
            lbl.config(image=ph, compound="left"); lbl.image = ph; lbl._sprout = key
        except Exception: pass
    def _t1_emblem_photo(ck, soft_bg, target_h=26):
        if not PILLOW_INSTALLED: return None
        key = (ck, soft_bg)
        if key in _T1_EMB_CACHE: return _T1_EMB_CACHE[key]
        try:
            im = Image.open(resource_path(T1_EMBLEM_FILES[ck])).convert("RGBA")
            w0, h0 = im.size
            nw = max(1, int(w0 * target_h / max(1, h0)))
            im = im.resize((nw, target_h), Image.Resampling.LANCZOS)
            base = Image.new("RGBA", im.size, soft_bg)   # 팀 배경색 합성(라벨 투명 불가 대응)
            ph = ImageTk.PhotoImage(Image.alpha_composite(base, im))
            _T1_EMB_CACHE[key] = ph
            return ph
        except Exception: return None

    for pos_key in ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]:
        position_images[pos_key] = robust_load_image(str(pos_key) + ".png", 28)
        
    for tier in TIERS:
        tier_images[tier] = robust_load_image(str(tier) + ".png", 32)

    # ══════════════════════════════════════════════════════════════════════════
    # 🎨 [v83.75 Pillow 그래픽 카드] 슬롯 카드 배경 · 예상승률/전투력 게이지 · 포지션/티어 뱃지
    #    Tkinter 에는 둥근 모서리·그라데이션·알파가 없다(DESIGN.md). 그 요소만 Pillow 이미지로 얹고,
    #    글자·버튼·클릭 동작은 지금까지처럼 Tk 위젯이 그대로 맡는다 — 기능 변경 0.
    #    ⚠️ 이미지는 (종류·크기·색·값) 키로 캐시하고, 위젯 크기가 실제로 바뀔 때만 다시 그린다.
    #       카드 배경은 '칸 크기'가 정해진 뒤에만 그릴 수 있어서 <Configure> 에서 한 번(디바운스) 그린다.
    # ══════════════════════════════════════════════════════════════════════════
    _CARD_PH = {}     # 슬롯 카드 배경 PhotoImage
    _GAUGE_PH = {}    # 예상승률/전투력 게이지 PhotoImage
    _BADGE_PH = {}    # 포지션·티어 뱃지 PhotoImage
    _BAND_PH = {}     # 팀 헤더 밴드 PhotoImage
    _RAW_PIL = {}     # 원본 PNG(PIL) — 뱃지에 합성할 아이콘(축소본을 늘리면 뭉개진다)

    def _pil_raw(file_name):
        """번들 PNG 를 원본 해상도로 읽어 캐시(뱃지 합성용). 없으면 None."""
        if not PILLOW_INSTALLED or not file_name: return None
        if file_name in _RAW_PIL: return _RAW_PIL[file_name]
        im = None
        try:
            im = Image.open(resource_path(file_name)).convert("RGBA")
        except Exception:
            im = None
        _RAW_PIL[file_name] = im
        return im

    # 🧩 [2026-12-05 v84.11] 카드·팀 밴드 다시 그리기 줄 — 창 크기를 바꾸면 슬롯 10칸 + 밴드가 한꺼번에 다시
    #    그려져 한 번에 길게 멈췄다. 줄에 넣고 한 프레임에 PAINT_BUDGET_S 만큼만 그린 뒤 화면을 한 번 갱신하고 이어 그린다.
    PAINT_BUDGET_S = 0.012
    _PAINT_Q = []                     # [(parent, fn)] — 같은 칸은 한 번만
    _paint_job = [None]
    def _paint_enqueue(parent, fn):
        for i, (p_, _f) in enumerate(_PAINT_Q):
            if p_ is parent:
                _PAINT_Q[i] = (parent, fn); break
        else:
            _PAINT_Q.append((parent, fn))
        if _paint_job[0] is None:
            _paint_job[0] = root.after(1, _paint_step)
    def _paint_step():
        _paint_job[0] = None
        if _resize_busy():                         # 다시 끌기 시작했으면 끝날 때까지 미룬다
            _paint_job[0] = root.after(_resize_wait_ms(60), _paint_step); return
        t0 = time.time()
        while _PAINT_Q and (time.time() - t0) < PAINT_BUDGET_S:
            _p, fn = _PAINT_Q.pop(0)
            try: fn()
            except Exception: pass
        if _PAINT_Q:                               # 남은 건 화면을 한 번 그린 다음에(after_idle → after)
            _paint_job[0] = "idle"
            def _next():
                _paint_job[0] = root.after(1, _paint_step)
            root.after_idle(_next)

    def _card_photo(team, w, h, corner, fill):
        """슬롯 카드 배경 한 장 — 같은 (팀·크기·색)이면 같은 PhotoImage 를 돌려준다(10칸이 공유)."""
        if not CARD_UI: return None
        key = (str(team), int(w), int(h), str(corner), str(fill))
        ph = _CARD_PH.get(key)
        if ph is not None: return ph
        try:
            img = CARD.slot_card(w, h, team=team, bg=corner, fill=fill)
            ph = ImageTk.PhotoImage(img)
        except Exception:
            return None
        if len(_CARD_PH) > 8: _CARD_PH.clear()      # 창 크기를 여러 번 바꿔도 메모리가 늘지 않게
        _CARD_PH[key] = ph
        return ph

    def _card_bg(parent, team, fill, corner=None):
        """슬롯 칸 맨 뒤에 깔리는 카드 이미지 라벨. 칸 크기가 정해지면 그 크기로 그린다.
           (place → pack 으로 붙는 자식들의 레이아웃을 건드리지 않고 뒤에만 깔린다)
           corner = 카드 모서리 색 = 슬롯을 담는 패널 색(BG_CARD). 칸 자체의 bg 와는 무관하다 —
           꾸미기로 칸 배경이 바뀌어도 둥근 모서리가 배경과 이어지게 하려고 고정값을 쓴다."""
        if not CARD_UI: return None
        corner = str(corner or theme.BG_CARD)
        try:
            lbl = tk.Label(parent, bd=0, highlightthickness=0, bg=corner)
            lbl.place(x=0, y=0, relwidth=1, relheight=1)
            parent._card_lbl = lbl
            parent._card_state = None

            def _draw():
                try:
                    parent._card_job = None
                    if _resize_busy(): return _defer()     # 드래그 중이면 끝난 뒤 한 번만 그린다
                    w, h = parent.winfo_width(), parent.winfo_height()
                    if w < 8 or h < 8: return
                    if (w, h) == parent._card_state: return
                    ph = _card_photo(team, w, h, corner, fill)
                    if ph is None: return
                    parent._card_state = (w, h)
                    lbl.config(image=ph, bg=corner); lbl.image = ph
                except Exception: pass

            def _defer(_e=None):
                try:      # 크기 변경 드래그 중 수십 번 그리지 않도록 60ms 디바운스
                    if getattr(parent, "_card_job", None) is not None:
                        parent.after_cancel(parent._card_job)
                except Exception: pass
                try: parent._card_job = parent.after(_resize_wait_ms(60), lambda: (_paint_enqueue(parent, _draw)))
                except Exception: pass

            parent.bind("<Configure>", _defer, add="+")
            _draw()
            return lbl
        except Exception:
            return None

    def _gauge_photo(kind, key_vals, w, h, bg):
        """게이지 PhotoImage — kind='wr'(예상승률) / 'pw'(전투력)."""
        if not CARD_UI: return None
        key = (kind, int(w), int(h), str(bg), key_vals)
        ph = _GAUGE_PH.get(key)
        if ph is not None: return ph
        try:
            if kind == "wr":
                img = CARD.winrate_gauge(w, h, key_vals, bg=bg)
            else:
                img = CARD.power_gauge(w, h, key_vals, vmax=CARD_POWER_MAX, bg=bg, label="전투력")
            ph = ImageTk.PhotoImage(img)
        except Exception:
            return None
        if len(_GAUGE_PH) > 48: _GAUGE_PH.clear()
        _GAUGE_PH[key] = ph
        return ph

    def _set_winrate_gauge(lbl, team, pct, show=True):
        """헤더의 예상 승률 게이지 갱신 — 값이 그대로면 아무 일도 안 한다(1초 주기 리드로우 방지)."""
        if not CARD_UI or lbl is None: return
        try:
            bg = theme.TEAM_BLUE_BG if team == "blue" else theme.TEAM_RED_BG
            if not show:
                if getattr(lbl, "_ph", None) is not None:
                    lbl.config(image=""); lbl._ph = None
                lbl._ph_key = None      # 다시 보일 때 같은 값이라도 새로 그리게
                return
            v = int(round(float(pct)))
            if getattr(lbl, "_ph_key", None) == v: return
            ph = _gauge_photo("wr", v, 152, 22, bg)
            if ph is None: return
            lbl.config(image=ph, bg=bg); lbl.image = ph
            lbl._ph, lbl._ph_key = ph, v
        except Exception: pass

    def _set_power_gauge(lbl, team, total, show=True):
        """헤더의 팀 전투력 게이지 — 팀 합계(0~CARD_POWER_MAX)를 바로 보여준다."""
        if not CARD_UI or lbl is None: return
        try:
            bg = theme.TEAM_BLUE_BG if team == "blue" else theme.TEAM_RED_BG
            if not show:
                if getattr(lbl, "_ph", None) is not None:
                    lbl.config(image=""); lbl._ph = None
                lbl._ph_key = None
                return
            v = round(float(total), 1)
            if getattr(lbl, "_ph_key", None) == v: return
            ph = _gauge_photo("pw", v, 132, 22, bg)
            if ph is None: return
            lbl.config(image=ph, bg=bg); lbl.image = ph
            lbl._ph, lbl._ph_key = ph, v
        except Exception: pass

    def _badge_photo(key, ring, fill, bg, icon_file=None, size=34):
        """포지션·티어 뱃지 PhotoImage(링 + 아이콘). 같은 (종류·색·배경)이면 공유."""
        if not CARD_UI: return None
        k = (str(key), int(size), str(ring), str(fill), str(bg))
        ph = _BADGE_PH.get(k)
        if ph is not None: return ph
        try:
            icon = _pil_raw(icon_file) if icon_file else None
            if icon_file and icon is None: return None      # 아이콘 파일이 없으면 맨 아이콘으로 폴백(호출부)
            img = CARD.badge(size, ring=ring, fill=fill, bg=bg, icon=icon, kind=str(key))
            ph = ImageTk.PhotoImage(img)
        except Exception:
            return None
        if len(_BADGE_PH) > 64: _BADGE_PH.clear()
        _BADGE_PH[k] = ph
        return ph

    def _team_band(parent, team):
        """팀 헤더 배경의 은은한 팀 컬러 그라데이션 — 제목·게이지·밴 아이콘 뒤에 깔린다."""
        if not CARD_UI: return None
        bg = theme.TEAM_BLUE_BG if team == "blue" else theme.TEAM_RED_BG
        try:
            lbl = tk.Label(parent, bd=0, highlightthickness=0, bg=bg)
            lbl.place(x=0, y=0, relwidth=1, relheight=1)
            parent._band_state = None

            def _draw():
                try:
                    parent._band_job = None
                    if _resize_busy(): return _defer()
                    w, h = parent.winfo_width(), parent.winfo_height()
                    if w < 8 or h < 4 or parent._band_state == (w, h): return
                    key = (str(team), w, h, bg)
                    ph = _BAND_PH.get(key)
                    if ph is None:
                        ph = ImageTk.PhotoImage(CARD.team_band(w, h, team=team, bg=bg))
                        if len(_BAND_PH) > 8: _BAND_PH.clear()
                        _BAND_PH[key] = ph
                    parent._band_state = (w, h)
                    lbl.config(image=ph, bg=bg); lbl.image = ph
                except Exception: pass

            def _defer(_e=None):
                try:
                    if getattr(parent, "_band_job", None) is not None:
                        parent.after_cancel(parent._band_job)
                except Exception: pass
                try: parent._band_job = parent.after(_resize_wait_ms(60), lambda: (_paint_enqueue(parent, _draw)))
                except Exception: pass

            parent.bind("<Configure>", _defer, add="+")
            _draw()
            return lbl
        except Exception:
            return None

    FONT_TITLE = UF(20, "bold")
    FONT_CREDIT = UF(11)
    FONT_STATUS = UF(12, "bold")
    FONT_BANS = UF(12)
    FONT_LF_TITLE = UF(12, "bold")
    FONT_SLOT_NAME = UF(13, "bold")
    FONT_SLOT_STAT = UF(11)
    # 🔢 숫자 자리 맞춤 — 티어·전투력·승률 같은 수치 라벨은 Consolas(고정폭)로.
    #    theme.FONTS["NUM"] 의 family/size 를 그대로 쓰되 UF() 를 거쳐 '이름 있는 폰트'로 만든다
    #    — 그래야 창 크기에 따라 글자가 같이 줄고 커지는 기존 동작(ui_scale_apply)이 유지된다.
    FONT_SLOT_NUM = UF(theme.FONTS["NUM"][1], family=theme.FONTS["NUM"][0])
    FONT_SYNERGY = UF(11)

    # 🎨 [2026-11-27 텍스트 메뉴 개편] 헤더 = lol.ps 스타일 '텍스트 전용' 한 줄 메뉴 + 상태/광고.
    #    아이콘 타일 13칸(2줄, 136px)을 걷어내고 8개 텍스트 메뉴만 남겼다 → 136 → 116px.
    #    회수한 세로 공간은 본문(팀 슬롯)에 넘기고, 광고 배너는 높이에 맞춰 잘라 담는다.
    HEADER_H = 116
    header = tk.Frame(root, bg=theme.BG_BAR, height=HEADER_H)
    header.pack(fill="x", side="top", pady=(5, 5))
    header.pack_propagate(False) 
    
    # [v82.13 시안 반영] 광고 = 헤더 우측 상단 코너(꽉 차게), 개발·기획/상태/10밴 = 헤더(광고 왼쪽)
    ad_frame = tk.Frame(header, bg=theme.BG_BAR, width=AD_BANNER_W, height=HEADER_H - 8, cursor="hand2")
    ad_frame.pack_propagate(False)
    ad_frame.pack(side="right", padx=(6, 8), pady=4)
    ad_lbl = tk.Label(ad_frame, text="✨ 스폰서 배너 로딩 중... ✨", bg=theme.BG_BAR, fg=theme.WARN, font=UF(10, "bold"))
    ad_lbl.pack(expand=True, fill="both")
    def on_ad_click(event):
        link = ""
        with gui_lock: link = gui_data.get("ad_link", "")
        if link: webbrowser.open(link)
    ad_lbl.bind("<Button-1>", on_ad_click)

    mid_header = tk.Frame(header, bg=theme.BG_BAR)
    mid_header.pack(side="right", padx=12, pady=4)

    # 크레딧 줄은 좁은 창(1280 컴팩트)에서 접힌다 — 메뉴 8칸이 잘리거나 2줄로 깨지는 것보다 낫다.
    credit_row = tk.Frame(mid_header, bg=theme.BG_BAR)
    credit_row.pack(anchor="e", pady=1)
    tk.Label(credit_row, text="개발 및 기획 : 맛동산장인 유미#Teana", bg=theme.BG_BAR, fg=theme.TEXT_SUB, font=FONT_CREDIT).pack(anchor="e")

    status_var = tk.StringVar(value="📡 LCU 시스템 탐색 중...")
    bans_var = tk.StringVar(value="🚫 10밴 현황: 대기 중")
    status_lbl = tk.Label(mid_header, textvariable=status_var, bg=theme.BG_BAR, fg=theme.SUCCESS, font=FONT_STATUS)
    status_lbl.pack(anchor="e", pady=1)
    # 🚫 [v81.77 사장님 지시] 10밴 현황 = 텍스트 나열 → 챔피언 초상화 아이콘. 라벨(제목)+아이콘 줄로 분리.
    bans_row = tk.Frame(mid_header, bg=theme.BG_BAR)
    bans_row.pack(anchor="e", pady=1)
    tk.Label(bans_row, textvariable=bans_var, bg=theme.BG_BAR, fg=theme.TEXT_SUB, font=FONT_BANS).pack(side="left", padx=(0, 6))
    bans_icon_frame = tk.Frame(bans_row, bg=theme.BG_BAR)
    bans_icon_frame.pack(side="left")
    # ⚖️ [P-12] 대기실 전력차 한 줄(10명 찼을 때만 보임 · 설정 'lobby_balance' 로 끔)
    balance_var = tk.StringVar(value="")
    tk.Label(mid_header, textvariable=balance_var, bg=theme.BG_BAR, fg=theme.GOLD, font=FONT_BANS, justify="right").pack(anchor="e")
    _LB_STATE = {"fp": None}

    left_header = tk.Frame(header, bg=theme.BG_BAR)
    left_header.pack(side="left", fill="both", expand=True, padx=12)

    # 🧲 [2026-11-27] 상단 메뉴 = lol.ps 스타일 텍스트 전용 가로 1줄(아이콘 없음).
    #    hover = 글자 밝아짐(TEXT) + 미세 배경(BG_RAISED), 선택 상태 = 하단 2px 액센트 밑줄.
    #    폭은 글자 길이에 맞춰 자동 — 1280(컴팩트)에서도 8칸이 한 줄에 다 들어간다(_nav_fit 보정).
    # ⚙️ [v84.08 사장님 지시] 옵션(설정) = 글자 메뉴 대신 '팀초대' 바로 위 톱니바퀴 아이콘.
    #    · 톱니는 Pillow 로 직접 그려(gear_icon) 8배로 그린 뒤 LANCZOS 로 줄인다 — 이모지·글꼴에 기대지 않는다.
    #    · 알파값을 헤더 배경(BG_BAR)에 미리 합성해 굽는다 → 라벨에 얹어도 테두리 없이 배경에 자연스럽게 녹아든다
    #      (은은한 기본 60% → hover 100%, 커서 hand2). 클릭하면 기존 설정 창(ClanSettingsWindow)이 열린다.
    #    · 메뉴 한 줄은 nav_wrap 으로 묶어 헤더 세로 가운데 정렬을 유지한다(아이콘 줄이 위에 붙어도 균형이 같다).
    nav_wrap = tk.Frame(left_header, bg=theme.BG_BAR)
    nav_wrap.pack(expand=True, anchor="w")
    gear_row = tk.Frame(nav_wrap, bg=theme.BG_BAR)
    gear_row.pack(side="top", anchor="w", pady=(0, 1))
    GEAR_PX = [20]                  # 기본 20px — 창 배율(_UI_SCALE)에 따라 17~26px 로 따라간다
    GEAR_ALPHA = (0.60, 1.0)        # (기본, hover) 불투명도
    _gear_cache = {}                # px → (idle, hover) PhotoImage — 참조를 들고 있어야 Tk 가 지우지 않는다
    _gear_live = [False]            # Pillow/렌더 실패 시 False → 글자 폴백

    def _gear_images(px):
        px = int(px)
        got = _gear_cache.get(px)
        if got is None:
            got = (ImageTk.PhotoImage(GEAR.gear_image(px, theme.TEXT_SUB, GEAR_ALPHA[0], bg=theme.BG_BAR)),
                   ImageTk.PhotoImage(GEAR.gear_image(px, theme.TEXT_SUB, GEAR_ALPHA[1], bg=theme.BG_BAR)))
            _gear_cache[px] = got
        return got

    gear_lbl = tk.Label(gear_row, bg=theme.BG_BAR, bd=0, padx=3, pady=2, cursor="hand2")
    gear_lbl.pack(side="left")

    def _gear_paint(hover=False):
        if not _gear_live[0]: return
        try: gear_lbl.configure(image=_gear_images(GEAR_PX[0])[1 if hover else 0])
        except Exception: pass

    def _gear_scale():
        """창 배율에 맞춰 아이콘 크기도 바꾼다 — 글자만 커지고 아이콘이 작아 보이지 않게."""
        if not _gear_live[0]: return
        try: px = int(round(20 * max(0.55, min(1.30, _UI_SCALE[0]))))
        except Exception: px = 20
        px = max(17, min(26, px))
        if px == GEAR_PX[0]: return
        GEAR_PX[0] = px
        _gear_paint()

    def _open_settings():
        try: ClanSettingsWindow(root)
        except Exception as e: messagebox.showerror("설정 오류", f"설정 창을 열지 못했습니다.\n(에러: {e})")

    if GEAR_UI:
        try:
            _gear_images(GEAR_PX[0])
            _gear_live[0] = True
        except Exception:
            _gear_live[0] = False
    if _gear_live[0]:
        _gear_paint()
        # ⚡ [2026-12-05 v84.11] 톱니 아이콘(17~26px)을 시작 직후 한가할 때 미리 구워 둔다 — 창 크기를 바꾼 직후
        #    새 크기 톱니를 그 자리에서 그리느라(8배 슈퍼샘플) 끝 멈춤에 15ms 가 더해졌다. 한 번에 한 크기씩.
        _gear_warm = [px for px in range(17, 27) if px not in _gear_cache]
        def _gear_prewarm():
            if not _gear_warm: return
            try: _gear_images(_gear_warm.pop(0))
            except Exception: return
            root.after(150, _gear_prewarm)
        root.after(3000, _gear_prewarm)
    else:
        gear_lbl.configure(text="⚙", fg=theme.TEXT_SUB, font=UF(12, "bold"))
    gear_lbl.bind("<Button-1>", lambda _e: _open_settings())
    gear_lbl.bind("<Enter>", lambda _e: _gear_paint(True))
    gear_lbl.bind("<Leave>", lambda _e: _gear_paint(False))

    nav_bar = tk.Frame(nav_wrap, bg=theme.BG_BAR)
    nav_bar.pack(anchor="w")
    # 📐 [2026-12-05 사장님 제보 '창 크기를 바꾸면 메뉴 글자가 잘리고 겹친다'] 메뉴는 줄(row) 두 개에 담는다.
    #    평소엔 1줄(nav_row1)만 쓰고, 여백·글자를 다 줄여도 안 들어갈 때만 뒤쪽 버튼을 2줄(nav_row2)로 내린다
    #    — 넘친 버튼이 옆 버튼을 덮던 문제(포지션별 알약이 옆 메뉴를 덮음)를 없앤다.
    #    ⚠️ 줄 프레임을 버튼보다 먼저 만들어야 한다(Tk 는 나중에 만든 형제가 위에 그려진다 — 버튼이 줄 뒤로 숨지 않게).
    nav_row1 = tk.Frame(nav_bar, bg=theme.BG_BAR)
    nav_row1.pack(side="top", anchor="w")
    nav_row2 = tk.Frame(nav_bar, bg=theme.BG_BAR)   # 필요할 때만 pack
    _NAV_BTNS = []                                   # 메뉴 순서 그대로(_nav_fit 이 다시 배치할 때 쓴다)

    class _TextNavBtn:
        """lol.ps 스타일 텍스트 메뉴 버튼 — 아이콘 없는 한 줄, 활성은 하단 2px 밑줄.
           config(text=, bg=) 계약 유지: _posview_btn_sync·설정 창이 그대로 호출한다.
           bg 가 BG_RAISED(중립)면 꺼짐, 그 밖의 액센트 색(SUCCESS 등)이면 켜짐 → 밑줄이 그 색으로 산다.
           toggle=True 면 '알약' 모양(⇄ + 1px 테두리 + 상태 채움)으로 그려, 다른 메뉴와 달리
           누를 때마다 두 모드가 바뀌는 스위치라는 걸 한눈에 알 수 있게 한다(v83.71)."""
        PAD_X = 10   # 좌우 여백(px) — lol.ps 스타일 10~12px, 1280 에서는 _nav_fit 이 6→4 로 줄여 한 줄 유지
        def __init__(self, label, cmd, accent=None, toggle=False):
            self.accent = accent or theme.GOLD
            self._active = False
            self._hovering = False
            self.label = str(label)      # 원래 이름 — config() 가 화면 문구를 바꿔도 보존(정렬·테스트용)
            self.toggle = bool(toggle)
            if self.toggle:
                # 🕹 토글 알약: 테두리 있는 배지형 버튼 + 켜짐/꺼짐 채움색 (일반 메뉴와 확실히 구분)
                self.f = tk.Frame(nav_bar, bg=theme.BG_RAISED, cursor="hand2", bd=0,
                                  highlightthickness=1, highlightbackground=theme.LINE_STRONG)
                self._pk = dict(side="left", padx=(8, 2), pady=1)
                self.tx = tk.Label(self.f, text=TOGGLE_GLYPH + " " + self.label, bg=theme.BG_RAISED,
                                   fg=theme.TEXT_SUB, font=UF(11, "bold"), padx=8, pady=2, cursor="hand2")
                self.tx._nav_pad0 = 8
                self.tx._nav_fonts = (UF(11, "bold"), UF(10, "bold"), UF(9, "bold"))   # 알약은 줄여도 굵게
                self.tx.pack(side="top")
                self.bar = None          # 알약은 밑줄 대신 테두리·채움으로 상태를 보여준다
            else:
                self.f = tk.Frame(nav_bar, bg=theme.BG_BAR, cursor="hand2")
                self._pk = dict(side="left", padx=(0, 2), pady=2)
                self.tx = tk.Label(self.f, text=self.label, bg=theme.BG_BAR, fg=theme.TEXT_SUB,
                                   font=UF(11), padx=self.PAD_X, pady=3, cursor="hand2")
                self.tx._nav_pad0 = self.PAD_X
                self.tx._nav_fonts = (UF(11), UF(10), UF(9))
                self.tx.pack(side="top")
                self.bar = tk.Frame(self.f, bg=theme.BG_BAR, height=2)   # 활성 밑줄(2px)
                self.bar.pack(side="bottom", fill="x")
            self.f.pack(in_=nav_row1, **self._pk)
            _NAV_BTNS.append(self)
            self.cmd = cmd
            for wgt in (self.f, self.tx):
                wgt.bind("<Button-1>", self._hit)
                wgt.bind("<Enter>", lambda e: self._hover(True))
                wgt.bind("<Leave>", lambda e: self._hover(False))
        def _paint(self):
            if self.toggle:
                # 켜짐 = 액센트(SUCCESS) 채움 + 어두운 글자 / 꺼짐 = 중립 채움 + 회색 테두리
                on = self._active
                bg = self.accent if on else theme.BG_RAISED
                fg = theme.TEXT_ON if on else (theme.TEXT if self._hovering else theme.TEXT_SUB)
                bd = self.accent if on else (theme.TEXT_MUT if self._hovering else theme.LINE_STRONG)
                try:
                    self.f.configure(bg=bg, highlightbackground=bd, highlightcolor=bd)
                    self.tx.configure(bg=bg, fg=fg)
                except Exception: pass
                return
            bg = theme.BG_RAISED if self._hovering else theme.BG_BAR
            fg = theme.TEXT if (self._hovering or self._active) else theme.TEXT_SUB
            for wgt in (self.f, self.tx):
                try: wgt.configure(bg=bg)
                except Exception: pass
            try:
                self.tx.configure(fg=fg)
                self.bar.configure(bg=(self.accent if self._active else bg))
            except Exception: pass
        def _hover(self, on):
            """hover = 글자 TEXT + 미세 배경 BG_RAISED (그림자 없이 깊이를 주는 규칙)."""
            self._hovering = bool(on)
            self._paint()
        def _hit(self, _e=None):
            try: self.cmd()
            except Exception as ex: print(f"[menu] {ex}", flush=True)
        def config(self, text=None, bg=None, **_kw):
            if text:                                   # '모스트: 현재포지션' → 라벨엔 뒷부분만('포지션별')
                _t = str(text).split(":")[-1].strip() or str(text)
                _t = {"현재포지션": "포지션별"}.get(_t, _t)
                self.tx.config(text=((TOGGLE_GLYPH + " ") if self.toggle else "") + _t)
            if bg is not None:
                _b = str(bg).lower()
                self._active = _b not in (theme.BG_BAR.lower(), theme.BG_RAISED.lower())
                if self._active:
                    self.accent = bg     # 켜짐 색(SUCCESS)을 밑줄·알약 채움색으로 그대로 쓴다
            self._paint()
        configure = config

    # 📖 사용안내 · 🏆 명예전당 · 🎖 내부티어 · 🛠 티어관리 · 🗒 로그 = 메뉴에서 제외(2026-11-27).
    #    ⚠️ GuideWindow/ClanRankingWindow/TierAssessmentWindow/TierAdminWindow 클래스와
    #       open_hof_window/open_tier_window/open_tieradmin_window/_open_log 정의는 지우지 않는다
    #       — 다른 곳·테스트가 참조할 수 있다. (내부티어는 웹/봇에서 계속 쓰이고,
    #          명예전당·사용안내는 필요해지면 다시 메뉴에 붙일 수 있게 남긴다.)

    # 🎮 [2026-08-13] 음성방 초대 — 디스코드 /팀초대와 같은 일을 분석기에서 바로. 로비 호스트가 누른다.
    def _do_voice_invite():
        def _work():
            ok, msg = _invite_voice_members()
            root.after(0, lambda: (messagebox.showinfo if ok else messagebox.showwarning)("팀초대", msg))
        threading.Thread(target=_work, daemon=True).start()

    _TextNavBtn("팀초대", _do_voice_invite)   # [2026-08-18 사장님 지시] '음성초대' → 디코 명령어와 같은 이름으로

    # 📣 [2026-11-27 사장님 지시] '호출자초대' — #인원호출에서 방금 부른 사람들을 지금 로비로 바로 초대
    def _do_called_invite():
        def _work():
            ok, msg = _invite_called_members()
            root.after(0, lambda: (messagebox.showinfo if ok else messagebox.showwarning)("호출자초대", msg))
        threading.Thread(target=_work, daemon=True).start()

    _TextNavBtn("호출자초대", _do_called_invite)
    # 🎲 [2026-11-27 사장님 지시] '내전진행' — 가위바위보 팀장 선정부터 1-2-2-2-1 지명 종료까지 자동 진행.
    #    방에 11~12명이면 관전자 선택 창을 거쳐 참가 10명을 확정한 뒤 시작한다(모듈: lobby_draft).
    _TextNavBtn("내전진행", lambda: _start_lobby_draft(root))
    # 👑 [v83.71 사장님 지시] '팀뽑선정'을 팀초대 바로 옆(맨 왼쪽 묶음)으로 — 로비에서 먼저 쓰는 순서대로.
    #    _do_team_menu 정의는 아래에 있다. 버튼 클릭 시점에 이름이 바인딩되므로 람다로 넘긴다.
    _TextNavBtn("팀뽑선정", lambda: _do_team_menu())

    # 👥 접속자 버튼 제거(2026-07-05 사장님 지시). 접속기록 자체는 백그라운드로 계속 시트에 기록됨.
    # ❄ 증내의 전당 버튼 삭제(2026-07-16) → 명예의 전당 창 내부 '칼바람' 탭으로 통합
    def open_hof_window(mode_type):
        try: ClanRankingWindow(root, mode=mode_type)
        except Exception as e: messagebox.showerror("전당 오류", f"데이터를 갱신 중입니다. 잠시 후 다시 시도해주세요.\n(에러: {str(e)})")

    # 🏆 명예전당(open_hof_window)은 메뉴에서 뺐다 — 함수 정의는 보존.

    def open_tier_window():
        try: TierAssessmentWindow(root)
        except Exception as e: messagebox.showerror("평가 오류", f"데이터를 갱신 중입니다. 잠시 후 다시 시도해주세요.\n(에러: {str(e)})")
    # 🎖 내부티어(open_tier_window)는 메뉴에서 뺐다 — 함수 정의는 보존.

    _TextNavBtn("모의밴픽", lambda: webbrowser.open("https://auc-gg.up.railway.app/?tab=draft-tool"))
    _TextNavBtn("SQUAD.GG", lambda: webbrowser.open("https://kjp1583-art.github.io/squad-analyzer/"))
    # 🔗 [2026-12-16 사장님 지시 「분석기 내부 auc.gg 링크버튼 제거」] AUC.GG 메뉴 버튼 삭제 — 다시 붙이지 말 것.
    #    모의밴픽 버튼(위)은 별개 기능이라 그대로 둔다.

    # 🎯 [2026-07-08] 대기실 모스트 표시 토글: 전체 라인 ↔ 현재 선택 포지션(모스트3 + 그 포지션 고승률픽)
    def _toggle_pos_view():
        with gui_lock:
            gui_data["pos_view_mode"] = not gui_data.get("pos_view_mode", _posview_default())
            _on = gui_data["pos_view_mode"]
        _posview_btn_sync(_on)
    # [v82.37] 초기 문구·색은 설정값(pos_view_default)을 따른다 — 하드코딩하면 화면과 실동작이 어긋남
    _pv0 = _posview_default()
    # 🕹 [v83.71 사장님 지시] '포지션별/전체라인'은 다른 메뉴와 같은 글자가 아니라 **토글 알약**으로 —
    #    누를 때마다 두 모드가 바뀌는 스위치라는 걸 보자마자 알 수 있게(toggle=True).
    btn_posview = _TextNavBtn(("포지션별" if _pv0 else "전체라인"), _toggle_pos_view,
                              accent=(theme.SUCCESS if _pv0 else theme.TILE_OFF), toggle=True)
    btn_posview.config(bg=(theme.SUCCESS if _pv0 else theme.BG_RAISED))   # 켜짐 = 골드 대신 SUCCESS 밑줄
    _POSVIEW_BTN[0] = btn_posview   # 설정 창에서 즉시 갱신할 수 있도록 참조 보관

    # ⚙️ [v84.08] 설정은 여기 글자 메뉴로 두지 않는다 — 팀초대 위 톱니바퀴 아이콘(_open_settings)이 그 자리다.

    def _open_log():
        try:
            if not os.path.exists(LOG_PATH):
                messagebox.showinfo("로그", "아직 기록이 없습니다."); return
            os.startfile(LOG_PATH)
        except Exception as e:
            messagebox.showerror("로그", f"열지 못했습니다: {e}\n\n경로: {LOG_PATH}")
    # 🗒 로그(_open_log)는 메뉴에서 뺐다 — 함수 정의는 보존.

    # 👑 [2026-08-06 사장님 지시] 팀장뽑기 — 방 인원 중 전력이 가장 비슷한 2인 자동 선정(직전 판 팀장 회피)
    def _do_pick_captains(extra_exclude=None):
        with gui_lock:
            entries = list(gui_data.get("blue") or []) + list(gui_data.get("red") or [])
        def worker():
            try: cidx = _clan_index()
            except Exception: cidx = None
            recent = set(_captain_recent_load()) | set(extra_exclude or [])
            a, b, why = _captain_pick(entries, recent, cidx)
            def show():
                if not a:
                    messagebox.showinfo("팀장뽑기", why); return
                _captain_recent_save([a['tn'], b['tn']])
                w = tk.Toplevel(root); w.title("팀장뽑기")
                w.attributes("-topmost", True); w.configure(bg=theme.BG)
                tk.Label(w, text="👑 이번 판 팀장", bg=theme.BG, fg=theme.GOLD,
                         font=UF(13, "bold")).pack(padx=18, pady=(14, 4))
                def _one(c):
                    t = c['nm'].split('#')[0].strip() + (f"  [{c['tier']}티어]" if c['tier'] else "") \
                        + (f"  주:{c['pos']}" if c['pos'] else "")
                    tk.Label(w, text=t, bg=theme.BG, fg=theme.TEXT,
                             font=UF(12, "bold")).pack(padx=18, pady=2)
                _one(a)
                tk.Label(w, text="VS", bg=theme.BG, fg=theme.TEXT_SUB, font=UF(10)).pack()
                _one(b)
                tk.Label(w, text=why, bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9)).pack(padx=18, pady=(6, 2))
                bs = tk.Frame(w, bg=theme.BG); bs.pack(pady=(6, 12))
                def _announce():
                    def w2():
                        try:
                            port, pw2 = get_lcu_credentials()
                            if not port: return
                            hd = {"Authorization": "Basic " + base64.b64encode(("riot:" + str(pw2)).encode()).decode(),
                                  "Accept": "application/json"}
                            send_lcu_chat_announcement(
                                f"👑 팀장 자동선정: {a['nm'].split('#')[0]} vs {b['nm'].split('#')[0]} ({why})",
                                hd, "https://127.0.0.1:" + str(port))
                        except Exception: pass
                    threading.Thread(target=w2, daemon=True).start()
                theme.make_button(bs, "📢 로비에 알리기", "primary", command=_announce).pack(side="left", padx=4)
                theme.make_button(bs, "🔁 다시 뽑기", "neutral",
                          command=lambda: (w.destroy(), _do_pick_captains(set(extra_exclude or []) | {a['tn'], b['tn']}))
                          ).pack(side="left", padx=4)
                theme.make_button(bs, "닫기", "neutral", command=w.destroy).pack(side="left", padx=4)
            root.after(0, show)
        threading.Thread(target=worker, daemon=True).start()

    # ⚖ [2026-08-16 사장님 지시] 5:5 전원 자동 배분 — 전력 합 팽팽 + 주포지션 분산
    _TEAM_SPLIT_LAST = [""]
    def _do_team_split():
        with gui_lock:
            entries = list(gui_data.get("blue") or []) + list(gui_data.get("red") or [])
        def worker():
            try: cidx = _clan_index()
            except Exception: cidx = None
            A, B, why, key = _team_split(entries, cidx, _TEAM_SPLIT_LAST[0])
            if A: _pos_recommend(A, B, cidx)   # 🎯 팀별 포지션 추천(c['rec']) — 실패해도 배분 표시는 그대로
            def show():
                if not A:
                    messagebox.showinfo("5:5 팀짜기", why); return
                _TEAM_SPLIT_LAST[0] = key
                w = tk.Toplevel(root); w.title("5:5 팀짜기")
                w.attributes("-topmost", True); w.configure(bg=theme.BG)
                tk.Label(w, text="⚖ 자동 팀 배분", bg=theme.BG, fg=theme.GOLD,
                         font=UF(13, "bold")).pack(padx=18, pady=(14, 6))
                cols = tk.Frame(w, bg=theme.BG); cols.pack(padx=18)
                def _team_col(team, title, col, fg):
                    f = tk.Frame(cols, bg=theme.BG); f.grid(row=0, column=col, padx=10, sticky="n")
                    tk.Label(f, text=f"{title}  (전투력 {sum(c['pw'] for c in team):.1f})",
                             bg=theme.BG, fg=fg, font=UF(11, "bold")).pack(anchor="w", pady=(0, 3))
                    _PO = {"탑": 0, "정글": 1, "미드": 2, "원딜": 3, "서폿": 4}
                    _rec_all = all(c.get('rec') for c in team)
                    _order = (lambda x: _PO.get(x.get('rec'), 9)) if _rec_all else (lambda x: -x['pw'])
                    for c in sorted(team, key=_order):
                        t = c['nm'].split('#')[0].strip()                             + (f"  [{c['tier']}]" if c['tier'] else "")                             + (f"  {c['pos']}" if c['pos'] else "")                             + f"  ⚔{c['pw']:.1f}"
                        tk.Label(f, text=t, bg=theme.BG, fg=theme.TEXT, font=UF(10)).pack(anchor="w")
                        if c.get('rec'):   # 🎯 추천 라인 — 실측 성적·선언 포지션·맞상대 전적 종합
                            tk.Label(f, text=f"   ↳ 추천 {c['rec']}" + (" (주포 그대로)" if c['rec'] == c.get('pos') else ""),
                                     bg=theme.BG, fg=theme.GOLD, font=UF(9)).pack(anchor="w", padx=(8, 0))
                _team_col(A, "🟦 A팀", 0, theme.TEAM_BLUE_FG)
                _team_col(B, "🟥 B팀", 1, theme.LOSE)
                tk.Label(w, text=why, bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9)).pack(padx=18, pady=(8, 2))
                if any(c.get('rec') for c in A + B):
                    tk.Label(w, text="↳ 추천 = 그 라인 실측 승률·선언 포지션·맞상대 전적 종합 (참고용 — 팀에서 조율해도 됩니다)",
                             bg=theme.BG, fg=theme.TEXT_MUT, font=UF(8)).pack(padx=18, pady=(0, 2))
                bs = tk.Frame(w, bg=theme.BG); bs.pack(pady=(4, 12))
                def _announce():
                    def w2():
                        try:
                            port, pw2 = get_lcu_credentials()
                            if not port: return
                            hd = {"Authorization": "Basic " + base64.b64encode(("riot:" + str(pw2)).encode()).decode(),
                                  "Accept": "application/json"}
                            _n = lambda team: "·".join(
                                c['nm'].split('#')[0].strip() + (f"({c['rec']})" if c.get('rec') else "")
                                for c in team)
                            send_lcu_chat_announcement(
                                f"⚖ 자동 팀배분: [A팀] {_n(A)}  ↔  [B팀] {_n(B)} ({why})",
                                hd, "https://127.0.0.1:" + str(port))
                        except Exception: pass
                    threading.Thread(target=w2, daemon=True).start()
                theme.make_button(bs, "📢 로비에 알리기", "primary", command=_announce).pack(side="left", padx=4)
                theme.make_button(bs, "🔁 다시 뽑기", "neutral",
                          command=lambda: (w.destroy(), _do_team_split())).pack(side="left", padx=4)
                theme.make_button(bs, "닫기", "neutral", command=w.destroy).pack(side="left", padx=4)
            root.after(0, show)
        threading.Thread(target=worker, daemon=True).start()
    # 👑⚖ [2026-08-16 사장님 재지시] 팀장뽑기와 5:5팀짜기를 한 버튼으로 — 누르면 무엇을 뽑을지 고른다
    def _do_pos_recommend():
        """🎯 [2026-08-18 사장님 재지시] 포지션 추천 단독 기능 — 5:5팀짜기를 안 쓰고 수동으로
           팀을 정한 로비에서도, 현재 블루/레드 5:5 명단을 그대로 읽어 '어디 갈지'를 추천한다."""
        with gui_lock:
            blues = list(gui_data.get("blue") or []); reds = list(gui_data.get("red") or [])
        def worker():
            try: cidx = _clan_index()
            except Exception: cidx = None
            def mk(team):
                out = []
                for p, st_ in team:
                    nm = str((p or {}).get('name') or '').strip()
                    if not nm: continue
                    if str((p or {}).get('puuid') or '').startswith('BOT_'): continue
                    out.append({'nm': nm, 'tn': tnorm(nm), 'pw': _captain_power(p, st_),
                                'pos': _captain_main_pos(p, cidx), 'tier': tier_of(nm) or '',
                                'pu': str((p or {}).get('puuid') or '')})
                return out
            A, B = mk(blues), mk(reds)
            if len(A) != 5 or len(B) != 5:
                root.after(0, lambda: messagebox.showinfo(
                    "포지션 추천", f"지금 로비가 블루 {len(A)}명 · 레드 {len(B)}명이에요.\n"
                                 "5:5 명단이 완성된 뒤 다시 눌러주세요."))
                return
            _pos_recommend(A, B, cidx)
            def show():
                w = tk.Toplevel(root); w.title("포지션 추천")
                w.attributes("-topmost", True); w.configure(bg=theme.BG)
                tk.Label(w, text="🎯 포지션 추천 — 현재 로비 명단 기준", bg=theme.BG, fg=theme.GOLD,
                         font=UF(13, "bold")).pack(padx=18, pady=(14, 6))
                cols = tk.Frame(w, bg=theme.BG); cols.pack(padx=18)
                _PO = {"탑": 0, "정글": 1, "미드": 2, "원딜": 3, "서폿": 4}
                def _col(team, title, col, fg):
                    f = tk.Frame(cols, bg=theme.BG); f.grid(row=0, column=col, padx=10, sticky="n")
                    tk.Label(f, text=title, bg=theme.BG, fg=fg, font=UF(11, "bold")).pack(anchor="w", pady=(0, 3))
                    for c in sorted(team, key=lambda x: _PO.get(x.get('rec'), 9)):
                        rec = c.get('rec') or "?"
                        tk.Label(f, text=f"{rec}  ←  " + c['nm'].split('#')[0].strip()
                                 + (f"  [{c['tier']}]" if c['tier'] else ""),
                                 bg=theme.BG, fg=theme.TEXT, font=UF(10)).pack(anchor="w")
                _col(A, "🟦 블루팀", 0, theme.TEAM_BLUE_FG)
                _col(B, "🟥 레드팀", 1, theme.LOSE)
                tk.Label(w, text="그 라인 실측 승률 · 선언 주/부포지션 · 맞상대 전적 종합 (참고용 — 팀에서 조율해도 됩니다)",
                         bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9)).pack(padx=18, pady=(8, 2))
                bs = tk.Frame(w, bg=theme.BG); bs.pack(pady=(4, 12))
                def _announce():
                    def w2():
                        try:
                            port, pw2 = get_lcu_credentials()
                            if not port: return
                            hd = {"Authorization": "Basic " + base64.b64encode(("riot:" + str(pw2)).encode()).decode(),
                                  "Accept": "application/json"}
                            _n = lambda team: "·".join(
                                c['nm'].split('#')[0].strip() + (f"({c['rec']})" if c.get('rec') else "")
                                for c in team)
                            send_lcu_chat_announcement(
                                f"🎯 포지션 추천: [블루] {_n(A)}  ↔  [레드] {_n(B)}",
                                hd, "https://127.0.0.1:" + str(port))
                        except Exception: pass
                    threading.Thread(target=w2, daemon=True).start()
                theme.make_button(bs, "📢 로비에 알리기", "primary", command=_announce).pack(side="left", padx=4)
                theme.make_button(bs, "닫기", "neutral", command=w.destroy).pack(side="left", padx=4)
            root.after(0, show)
        threading.Thread(target=worker, daemon=True).start()

    def _do_team_menu():
        w = tk.Toplevel(root); w.title("팀뽑선정")
        w.attributes("-topmost", True); w.configure(bg=theme.BG); w.resizable(False, False)
        try:
            w.update_idletasks()
            w.geometry("+%d+%d" % (root.winfo_rootx() + root.winfo_width() // 2 - 170,
                                   root.winfo_rooty() + 150))
        except Exception: pass
        tk.Label(w, text="무엇을 뽑을까요?", bg=theme.BG, fg=theme.GOLD,
                 font=UF(13, "bold")).pack(padx=24, pady=(16, 10))
        def _pick(fn):
            w.destroy(); fn()
        def _big(icon, title, sub, fn, accent):
            f = tk.Frame(w, cursor="hand2", **theme.hairline(theme.BG_CARD))
            f.pack(fill="x", padx=18, pady=5, ipady=4)
            tk.Frame(f, bg=accent, width=3).pack(side="left", fill="y")
            tk.Label(f, text=icon, bg=theme.BG_CARD, fg=accent,
                     font=UF(18, family="Segoe UI Emoji")).pack(side="left", padx=(12, 8))
            tf2 = tk.Frame(f, bg=theme.BG_CARD); tf2.pack(side="left", pady=6)
            tk.Label(tf2, text=title, bg=theme.BG_CARD, fg=theme.TEXT, font=UF(12, "bold")).pack(anchor="w")
            tk.Label(tf2, text=sub, bg=theme.BG_CARD, fg=theme.TEXT_SUB, font=UF(9)).pack(anchor="w")
            for wgt in (f, tf2, *f.winfo_children(), *tf2.winfo_children()):
                try: wgt.bind("<Button-1>", lambda e, fn=fn: _pick(fn))
                except Exception: pass
        _big("👑", "팀장 2인 뽑기", "전투력차 1 이내에서 가장 비슷한 두 명을 팀장으로 (직전 판 팀장 회피)",
             _do_pick_captains, theme.GOLD)
        _big("⚖", "5:5 명단 짜기", "방 전원을 전투력·주포지션 균형으로 두 팀으로 나눔",
             _do_team_split, theme.INFO)
        _big("🎯", "포지션 추천", "수동으로 짠 팀도 OK — 현재 블루/레드 명단 그대로 라인 추천",
             _do_pos_recommend, theme.GOLD)
        theme.make_button(w, "닫기", "neutral", command=w.destroy).pack(pady=(8, 14))
    # 👑 '팀뽑선정' 메뉴 버튼은 위(팀초대 옆)에서 이미 만들었다 — 여기는 정의만 남긴다.

    # 🎖 티어관리 — token.txt 보유한 호스트 PC에서만 정의(내전 큐 버튼은 삭제됨 2026-07-02, 백엔드/데이터는 유지).
    # 🛠 2026-11-27 메뉴에서는 뺐다 — open_tieradmin_window 정의는 보존(다른 곳·테스트 참조 가능).
    if load_bot_token():
        def open_tieradmin_window():
            try: TierAdminWindow(root)
            except Exception as e:
                messagebox.showerror("티어관리 오류", f"티어 관리 창을 여는 중 오류가 발생했습니다.\n(에러: {str(e)})")

    # 💝 [2026-08-12 사장님 지시] 후원 — 계좌·예금주를 띄우고 한 번에 복사할 수 있게
    def _open_donate():
        _bank = APP_CONFIG.get("donate_bank") or DONATE_BANK
        _acct = APP_CONFIG.get("donate_acct") or DONATE_ACCT
        _name = APP_CONFIG.get("donate_name") or DONATE_NAME
        w = tk.Toplevel(root); w.title("후원")
        w.configure(bg=theme.BG); w.attributes("-topmost", True); w.resizable(False, False)
        try:   # 본체 가운데에 띄운다(모니터 구석에 뜨면 못 찾는다)
            w.update_idletasks()
            w.geometry("+%d+%d" % (root.winfo_rootx() + root.winfo_width() // 2 - 190,
                                   root.winfo_rooty() + 160))
        except Exception: pass
        tk.Frame(w, bg=theme.GOLD, height=3).pack(fill="x")
        tk.Label(w, text="💝  후원하기", bg=theme.BG, fg=theme.GOLD,
                 font=UF(15, "bold")).pack(anchor="w", padx=22, pady=(16, 2))
        tk.Label(w, text="분석기·squad.gg·디스코드 봇은 클랜원 한 명이 사비로 굴리고 있어요.\n"
                         "AI 비용·서버비에 그대로 들어갑니다. 부담 갖지 마세요 🙏",
                 bg=theme.BG, fg=theme.TEXT_SUB, font=UF(9), justify="left").pack(anchor="w", padx=22)
        box = tk.Frame(w, **theme.hairline(theme.BG_INPUT)); box.pack(fill="x", padx=22, pady=(14, 6))
        tk.Label(box, text=_bank, bg=theme.BG_INPUT, fg=theme.TEXT_SUB,
                 font=UF(10)).pack(anchor="w", padx=14, pady=(11, 0))
        tk.Label(box, text=_acct, bg=theme.BG_INPUT, fg=theme.TEXT,
                 font=UF(19, "bold")).pack(anchor="w", padx=14)
        tk.Label(box, text=f"예금주  {_name}", bg=theme.BG_INPUT, fg=theme.TEXT,
                 font=UF(10)).pack(anchor="w", padx=14, pady=(1, 12))
        _msg = tk.Label(w, text="", bg=theme.BG, fg=theme.SUCCESS, font=UF(9))
        _msg.pack(anchor="w", padx=22)
        def _copy(full=False):
            try:
                w.clipboard_clear()
                w.clipboard_append(f"{_bank} {_acct} {_name}" if full else _acct.replace("-", ""))
                w.update()          # 창이 닫혀도 클립보드가 남게(Tk 는 소유 창이 사라지면 내용도 사라진다)
                _msg.config(text=("✅ 은행·계좌·예금주를 복사했어요" if full else "✅ 계좌번호를 복사했어요"))
            except Exception as e:
                _msg.config(text=f"복사 실패: {e}", fg=theme.LOSE)
        bar = tk.Frame(w, bg=theme.BG); bar.pack(fill="x", padx=22, pady=(8, 18))
        theme.make_button(bar, "계좌번호 복사", "gold", command=lambda: _copy(False)).pack(side="left")
        theme.make_button(bar, "전체 복사", "neutral", command=lambda: _copy(True)).pack(side="left", padx=6)
        theme.make_button(bar, "닫기", "neutral", command=w.destroy).pack(side="right")
    _TextNavBtn("후원하기", _open_donate)

    # 🔠 [2026-08-13 사장님 제보] 창 크기에 맞춰 글자 크기도 같이 바꾼다.
    #   해상도만 줄고 글자는 그대로여서 작게 쓰면 읽을 수가 없었다.
    #   ⚠️ <Configure> 는 창을 끄는 동안 초당 수십 번 온다 — 그때마다 폰트를 다시 계산하면
    #      화면이 덜덜 떨린다. 마지막 이벤트로부터 140ms 뒤에 한 번만 적용한다(디바운스).
    _ui_job = [None]
    # 📐 [2026-11-27] 텍스트 메뉴가 1280(컴팩트)에서도 한 줄에 다 들어가게 폭을 지킨다.
    #    자리가 모자라면 개발·기획 크레딧 줄만 접는다 — 메뉴가 잘리거나 2줄로 깨지는 것보다 낫다.
    #    (내전진행·호출자초대가 붙은 9칸 기준 — 8칸 때 1340 이면 한 칸(약 65px)만큼 더 필요하다)
    NAV_CREDIT_MIN_W = 1470
    def _nav_fit():
        try:
            w = root.winfo_width()
            if w < 400: return                     # 최소화·초기화 중엔 무시
            show = w >= NAV_CREDIT_MIN_W
            def _credit(on):
                if on and not credit_row.winfo_manager():
                    credit_row.pack(anchor="e", pady=1, before=status_lbl)
                elif not on and credit_row.winfo_manager():
                    credit_row.pack_forget()
            _credit(show)
            # 크레딧 줄이 오른쪽 폭을 먹어 메뉴가 글자를 줄이거나 2줄로 내려가야 한다면 → 크레딧을 먼저 접는다(메뉴 우선)
            if not _nav_levels_fit() and show:
                _credit(False)
                _nav_levels_fit()
            _header_fit()
        except Exception: pass
    # 📐 [2026-12-05] 메뉴 맞춤 단계 — 매번 '원래 크기(0단계)'부터 다시 재서, 창을 줄였다 키우면 원래대로 돌아온다.
    #    (예전엔 줄이기만 하고 되돌리지 않아, 한 번 작게 쓰면 큰 창에서도 작은 글자로 남았다.)
    #    단계: (여백 배율, 글자 단계) — 여백 100%→60%→40% → 글자 11→10→9pt → 그래도 넘치면 뒤쪽 버튼을 2줄로.
    NAV_LEVELS = ((1.0, 0), (0.6, 0), (0.4, 0), (0.4, 1), (0.4, 2))
    _nav_state = {"lv": 0, "split": None}
    def _nav_apply(lv):
        if _nav_state["lv"] == lv: return
        _nav_state["lv"] = lv
        padk, fi = NAV_LEVELS[lv]
        for _b in _NAV_BTNS:
            try: _b.tx.configure(padx=max(2, int(round(_b.tx._nav_pad0 * padk))), font=_b.tx._nav_fonts[fi])
            except Exception: pass
    def _nav_split(k):
        """앞 k 개는 1줄, 나머지는 2줄. k=None 이면 전부 1줄."""
        if _nav_state["split"] == k: return
        _nav_state["split"] = k
        for _b in _NAV_BTNS: _b.f.pack_forget()
        for _i, _b in enumerate(_NAV_BTNS):
            _b.f.pack(in_=(nav_row1 if (k is None or _i < k) else nav_row2), **_b._pk)
        if k is None:
            if nav_row2.winfo_manager(): nav_row2.pack_forget()
        elif not nav_row2.winfo_manager():
            nav_row2.pack(side="top", anchor="w")
    def _nav_content_w(_b, lv):
        """버튼 글자 칸의 '바뀌는 부분' 폭 = 글자 폭 + 좌우 여백(그 단계 기준)."""
        padk, fi = NAV_LEVELS[lv]
        f = _b.tx._nav_fonts[fi]
        return f.measure(str(_b.tx.cget("text"))) + 2 * max(2, int(round(_b.tx._nav_pad0 * padk)))
    def _nav_levels_fit():
        """[2026-12-05 v84.11] 단계마다 실제로 배치해 보고 재던 것(최대 8번 재배치)을 계산으로 바꿨다 —
           지금 단계의 실제 폭에서 '글자 폭 + 여백'만 갈아 끼워 각 단계 폭을 예측하고, 고른 단계를 한 번만 적용한다."""
        _nav_split(None)
        nav_bar.update_idletasks()               # 글자 배율이 막 바뀐 직후라 폭을 새로 잰다(옛 폭으로 판단하면 한 박자 늦다)
        avail = left_header.winfo_width()
        if avail <= 60: return True
        try:
            cur = _nav_state["lv"]
            base = [_b.f.winfo_reqwidth() - _nav_content_w(_b, cur) for _b in _NAV_BTNS]   # 단계와 무관한 몫(테두리 등)
            outer = [sum(_b._pk["padx"]) for _b in _NAV_BTNS]
            def _widths(lv):
                return [base[i] + _nav_content_w(_b, lv) + outer[i] for i, _b in enumerate(_NAV_BTNS)]
            pick = None
            for lv in range(len(NAV_LEVELS)):
                if sum(_widths(lv)) <= avail - 2:            # 2px 여유 — 반올림 오차로 마지막 칸이 1px 잘리지 않게
                    pick = lv; break
            if pick is not None:
                _nav_apply(pick)
                return pick <= 2                             # True = 글자 크기 그대로 한 줄에 들어갔다
            last = len(NAV_LEVELS) - 1
            _nav_apply(last)
            ws = _widths(last)
        except Exception:
            # 폰트가 이름 있는 폰트가 아닐 때(초기화 실패 폴백) — 예전처럼 단계마다 배치해 보고 잰다
            for lv in range(len(NAV_LEVELS)):
                _nav_apply(lv)
                nav_bar.update_idletasks()
                if nav_bar.winfo_reqwidth() <= avail: return lv <= 2
            nav_bar.update_idletasks()
            ws = [_b.f.winfo_reqwidth() + sum(_b._pk["padx"]) for _b in _NAV_BTNS]
        # 가장 작게 해도 넘친다 → 들어가는 만큼만 1줄에 두고 나머지는 2줄로(겹치지 않게)
        used, k = 0, 0
        for _w in ws:
            if used + _w > avail and k > 0: break
            used += _w; k += 1
        _nav_split(k if k < len(_NAV_BTNS) else None)
        return False
    # 📐 [2026-12-05] 헤더 높이 = 내용에 맞춘다(최소 HEADER_H). 고정 116px 였을 때 창을 키워 글자가 1.3배가 되면
    #    톱니·메뉴 줄 위아래가 잘렸다. 메뉴가 2줄로 내려갈 때도 여기서 같이 늘어난다.
    def _header_fit():
        try:
            need = max(nav_wrap.winfo_reqheight(), mid_header.winfo_reqheight()) + 12
            h = max(HEADER_H, need)
            if int(header.cget("height")) != h: header.configure(height=h)
        except Exception: pass
    def _ui_do():
        _ui_job[0] = None
        try:
            w, h = root.winfo_width(), root.winfo_height()
            if w < 200 or h < 200: return          # 최소화·초기화 중엔 무시
            if _resize_busy():                     # 아직 드래그 중 — 끝나면 다시 온다
                _ui_job[0] = root.after(_resize_wait_ms(60), _ui_do); return
            ui_scale_apply(min(w / UI_BASE_W, h / UI_BASE_H))
            # ⚡ [2026-12-05 v84.11] 글자 배율 재배치와 메뉴 맞춤을 한 프레임에 몰지 않는다 — 배율 재배치가 화면에
            #    한 번 그려진 다음 프레임에 메뉴·헤더·톱니를 맞춘다(끝 멈춤 한 번의 길이를 절반 가까이로).
            def _ui_do2():
                try:
                    _nav_fit()
                    _gear_scale()
                except Exception: pass
            root.after_idle(lambda: root.after(1, _ui_do2))
        except Exception: pass
    _ui_size = [None]
    # 🖱 [v84.12] 끄는 동안 본문 고정 — 본문을 pack 에서 빼서 지금 크기 그대로 place 로 붙여 둔다(재배치 0).
    #    놓으면(버튼 뗌) 본문을 잠깐 숨긴 채 글자 배율·메뉴를 먼저 맞추고 다시 pack → 재배치는 놓을 때 한 번뿐.
    _frz = {}
    def _body_cover(bx, by, bw, bh):
        """[v84.12] 고정한 본문 위에 '지금 화면을 찍은 그림 한 장'을 덮는다 — Windows 는 창이 커질/줄어들 때마다
           안쪽 창(위젯) 수백 개를 전부 다시 그려 한 걸음 200ms 가 들었다. 그림 한 장으로 덮으면 밑의 위젯은
           가려져 그리지 않는다. 찍기에 실패하면 덮지 않고 고정만 한다(그래도 동작은 같다)."""
        try:
            from PIL import ImageGrab
            x0, y0 = root.winfo_rootx() + bx, root.winfo_rooty() + by
            shot = ImageGrab.grab(bbox=(x0, y0, x0 + bw, y0 + bh), all_screens=True)
            if shot.size != (bw, bh): return
            ph = ImageTk.PhotoImage(shot.convert("RGB"))
            lbl = tk.Label(root, image=ph, bd=0, highlightthickness=0, bg=BG_MAIN)
            lbl.image = ph
            lbl.place(x=bx, y=by, width=bw, height=bh)
            lbl.lift()
            _frz["cover"] = lbl
        except Exception:
            pass
    def _body_freeze():
        if _DRAG_HOLD[0]: return
        try:
            bw, bh = body.winfo_width(), body.winfo_height()
            if bw < 50 or bh < 50 or body.winfo_manager() != "pack": return
            info = body.pack_info()
            bx, by = body.winfo_x(), body.winfo_y()
            _frz["info"] = info
            _body_cover(bx, by, bw, bh)
            body.pack_forget()
            body.place(x=bx, y=by, width=bw, height=bh)
            _DRAG_HOLD[0] = True
            root.after(40, _hold_poll)
        except Exception:
            _DRAG_HOLD[0] = False
    def _hold_poll():
        if _mouse_down():
            root.after(40, _hold_poll); return
        _body_thaw()
    def _body_thaw():
        """놓았다 — 본문을 다시 pack 하고, 글자 배율·메뉴는 다음 프레임들로 나눠 맞춘다."""
        info = _frz.pop("info", None)
        cover = _frz.pop("cover", None)
        _DRAG_HOLD[0] = False
        _RESIZE_AT[0] = 0.0
        try:
            if _ui_job[0]:
                try: root.after_cancel(_ui_job[0])
                except Exception: pass
                _ui_job[0] = None
        except Exception: pass
        try:
            body.place_forget()
            if info:
                info = dict(info); info.pop("in", None)
                body.pack(in_=root, **info)
            else:
                body.pack(fill="both", expand=True, padx=20, pady=5)
        except Exception: pass
        # 사장님 PC 실측: 본문 다시 붙이기와 글자 배율 변경을 한 콜백에 몰면 한 번에 0.5초 넘게 멈췄다(각각 ~0.25초).
        # 프레임을 나눠 ① 본문 붙이기 → 화면 갱신 → ② 글자 배율 → 화면 갱신 → ③ 메뉴·톱니 순으로 한다.
        def _next(fn):
            root.after_idle(lambda: root.after(1, fn))
        def _step3():
            try: _nav_fit(); _gear_scale()
            except Exception: pass
        def _step2():
            try:
                if _DRAG_HOLD[0]: return            # 그새 다시 끌기 시작했으면 다음 놓기에서
                w, h = root.winfo_width(), root.winfo_height()
                if w >= 200 and h >= 200:
                    ui_scale_apply(min(w / UI_BASE_W, h / UI_BASE_H))
            except Exception: pass
            _next(_step3)
        def _drop_cover():
            try:
                if cover is not None: cover.destroy()
            except Exception: pass
            _next(_step2)
        _next(_drop_cover)                          # 덮은 그림은 본문이 새 크기로 그려진 다음에 걷는다(빈 화면 깜빡임 없이)
    def _ui_rescale(_e=None):
        # 📐 [2026-12-05] 창 '이동'도 <Configure> 로 온다 — 크기가 그대로면 아무것도 안 한다.
        if _e is not None:
            sz = (_e.width, _e.height)
            if sz == _ui_size[0]: return
            _ui_size[0] = sz
            _RESIZE_AT[0] = time.time()
            if not _DRAG_HOLD[0] and _mouse_down():
                _body_freeze()
            if _DRAG_HOLD[0]: return                 # 놓을 때(_body_thaw) 한 번에 맞춘다
        if _ui_job[0]:
            try: root.after_cancel(_ui_job[0])
            except Exception: pass
        # 드래그가 멈춘 뒤 한 번만(예전 140ms 는 드래그 중 잠깐 멈춰도 전체 재배치가 돌았다)
        _ui_job[0] = root.after(int(UI_RESIZE_SETTLE * 1000) + 30, _ui_do)
    # ⚡ [2026-12-05 v84.11] root.bind 는 '.' 태그에 걸려 **창 안 모든 위젯**의 <Configure> 가 파이썬까지 올라왔다
    #    (재배치 한 번에 500건 넘게 — 그때마다 이벤트 필드 16개를 변환). 루트 창에만 붙는 전용 태그로 받는다.
    root.bindtags(tuple(root.bindtags()) + ("SquadRootResize",))
    root.bind_class("SquadRootResize", "<Configure>", lambda e: (_ui_rescale(e) if e.widget is root else None))
    root.after(500, _ui_do)                        # 시작 크기(프리셋·저장된 크기)에도 즉시 반영
    root.after(120, _nav_fit)                      # 첫 배치 직후 메뉴 폭 보정(첫 0.5초 잘림 방지)

    # [v82.12] 하단 가로 3칸 → 레드팀 우측 세로 패널로 이동(사장님 지시). 광고·개발텍스트도 이 열로.
    body = tk.Frame(root, bg=BG_MAIN)
    body.pack(fill="both", expand=True, padx=20, pady=5)
    # [v82.15] 시안 비율 = 팀:팀:우측 2:2:1 비례 분할(고정폭 X — 창 폭 무관 동일 비율, 블루팀 우측끝이 설정버튼보다 오른쪽)
    body.columnconfigure(0, weight=2, uniform="cols3")
    body.columnconfigure(1, weight=2, uniform="cols3")
    body.columnconfigure(2, weight=1, uniform="cols3")
    body.rowconfigure(0, weight=1)

    # 🎨 [디자인 리뉴얼] 팀 카드 = surface-2(BG_CARD) + 1px 헤어라인 (위쪽 팀 헤더 워시와 함께 깊이를 만든다)
    blue_card = tk.Frame(body, **theme.hairline(theme.BG_CARD))
    red_card = tk.Frame(body, **theme.hairline(theme.BG_CARD))
    blue_card.grid(row=0, column=0, sticky="nsew", padx=6, pady=5)
    red_card.grid(row=0, column=1, sticky="nsew", padx=6, pady=5)

    right_panel = tk.Frame(body, bg=BG_MAIN)
    right_panel.grid(row=0, column=2, sticky="nsew", padx=(6, 0), pady=5)
    # 🧩 [2026-08-12 사장님 지시] 우측 시너지 3칸 접기 — 끄면 그 열을 통째로 빼서 두 팀 칸이 넓어진다.
    #   열을 남긴 채 위젯만 숨기면 빈 칸이 그대로 남는다 → grid_remove + 열 가중치 0 이 함께 가야 한다.
    def _synergy_sync(on=None):
        if on is None: on = bool(APP_CONFIG.get("show_synergy", True))
        try:
            if on:
                body.columnconfigure(2, weight=1, uniform="cols3")
                right_panel.grid()
            else:
                right_panel.grid_remove()
                body.columnconfigure(2, weight=0, uniform="")
        except Exception: pass
    _SYNERGY_SYNC[0] = _synergy_sync
    _synergy_sync()                      # 저장된 설정대로 시작(끈 채로 재시작해도 유지)
    # [v82.13 시안] 우측 열 = 시너지 3칸만 세로 균등 분할(광고·개발텍스트는 헤더로 복귀)

    # 🎨 [디자인 리뉴얼] 우측 패널 = BG_CARD 카드 + 헤어라인, 내용은 한 단 낮은 입력 우물(BG_INPUT)
    # 🧹 [v83.71 사장님 지시] 세 패널의 회색 세로 스크롤바가 늘 보여 지저분했다 → 스크롤바 위젯은 숨기고
    #    (ScrolledText.vbar.pack_forget) 마우스 휠 스크롤은 Tk Text 기본 바인딩 그대로 살려 둔다.
    def _hide_vbar(box):
        """ScrolledText 의 세로 스크롤바를 보이지 않게 — 휠(<MouseWheel>)·키 스크롤은 그대로 동작한다."""
        try: box.vbar.pack_forget()
        except Exception: pass
        return box
    pos_card = tk.Frame(right_panel, **theme.hairline(theme.BG_CARD))
    pos_card.pack(fill="both", expand=True, pady=(0, 6))
    tk.Label(pos_card, text="🔥 고승률 시너지", bg=theme.BG_RAISED, fg=theme.SUCCESS, font=FONT_LF_TITLE, anchor="w", padx=10, pady=4).pack(fill="x")
    pos_box = _hide_vbar(scrolledtext.ScrolledText(pos_card, height=3, width=22, bg=theme.BG_INPUT, fg=theme.SUCCESS, font=FONT_SYNERGY, bd=0, highlightthickness=0, padx=8, pady=8))
    pos_box.pack(fill="both", expand=True)
    pos_box.configure(state="disabled")

    neg_card = tk.Frame(right_panel, **theme.hairline(theme.BG_CARD))
    neg_card.pack(fill="both", expand=True, pady=(0, 6))
    tk.Label(neg_card, text="⚠ 역시너지 경보", bg=theme.BG_RAISED, fg=theme.WARN, font=FONT_LF_TITLE, anchor="w", padx=10, pady=4).pack(fill="x")
    neg_box = _hide_vbar(scrolledtext.ScrolledText(neg_card, height=3, width=22, bg=theme.BG_INPUT, fg=theme.WARN, font=FONT_SYNERGY, bd=0, highlightthickness=0, padx=8, pady=8))
    neg_box.pack(fill="both", expand=True)
    neg_box.configure(state="disabled")

    nemesis_card = tk.Frame(right_panel, **theme.hairline(theme.BG_CARD))
    nemesis_card.pack(fill="both", expand=True)
    tk.Label(nemesis_card, text="⚔ 적팀 인간상성", bg=theme.BG_RAISED, fg=theme.TEAM_RED_FG, font=FONT_LF_TITLE, anchor="w", padx=10, pady=4).pack(fill="x")
    nemesis_box = _hide_vbar(scrolledtext.ScrolledText(nemesis_card, height=3, width=22, bg=theme.BG_INPUT, fg=theme.TEAM_RED_FG, font=FONT_SYNERGY, bd=0, highlightthickness=0, padx=8, pady=8))
    nemesis_box.pack(fill="both", expand=True)
    nemesis_box.configure(state="disabled")

    b_head = tk.Frame(blue_card, bg=theme.TEAM_BLUE_BG)
    b_head.pack(fill="x")
    _team_band(b_head, "blue")          # 🎨 [v83.75] 헤더 배경 팀 컬러 그라데이션(가장 먼저 깔아야 뒤에 깔린다)
    # 🖥 [v83.71 사장님 제보] 제목 줄을 먼저 expand 로 붙이면 뒤에 pack 한 버튼이 남는 공간을 못 받아
    #    '멀티서치'가 '티서치'로 잘렸다 — 버튼을 먼저 오른쪽에 고정한 뒤 제목 프레임을 채운다.
    def do_blue_multi():
        with gui_lock:
            open_multisearch(gui_data.get("blue", []))
    def do_red_multi():
        with gui_lock:
            open_multisearch(gui_data.get("red", []))

    btn_b_multi = theme.make_button(b_head, "멀티서치", "win", font=UF(9, "bold"), padx=theme.SP_2, command=do_blue_multi)
    btn_b_multi.pack(side="right", padx=10, pady=5)

    b_title_frame = tk.Frame(b_head, bg=theme.TEAM_BLUE_BG)
    b_title_frame.pack(side="left", fill="x", expand=True)

    blue_title_lbl = tk.Label(b_title_frame, text="🟦 BLUE TEAM", bg=theme.TEAM_BLUE_BG, fg=theme.TEAM_BLUE_FG, font=FONT_LF_TITLE, anchor="w", padx=12, pady=6)
    blue_title_lbl.pack(side="left")

    # ⚖ [v83.75] 예상 승률/팀 전투력 게이지 — 숫자 문장 대신 눈에 보이는 바로(값은 이미지 안에 새긴다)
    blue_wr_gauge = tk.Label(b_title_frame, bg=theme.TEAM_BLUE_BG, bd=0, highlightthickness=0)
    blue_wr_gauge.pack(side="left", padx=(4, 4))
    blue_pw_gauge = tk.Label(b_title_frame, bg=theme.TEAM_BLUE_BG, bd=0, highlightthickness=0)
    blue_pw_gauge.pack(side="left", padx=(0, 4))

    blue_ban_frame = tk.Frame(b_title_frame, bg=theme.TEAM_BLUE_BG)
    blue_ban_frame.pack(side="left", padx=5)

    r_head = tk.Frame(red_card, bg=theme.TEAM_RED_BG)
    r_head.pack(fill="x")
    _team_band(r_head, "red")           # 🎨 [v83.75] 레드팀 헤더도 같은 그라데이션
    # 같은 이유로 레드팀도 버튼을 먼저 오른쪽에 고정하고 제목 프레임을 나중에 채운다(v83.71).
    btn_r_multi = theme.make_button(r_head, "멀티서치", "danger", font=UF(9, "bold"), padx=theme.SP_2, command=do_red_multi)
    btn_r_multi.pack(side="right", padx=10, pady=5)

    r_title_frame = tk.Frame(r_head, bg=theme.TEAM_RED_BG)
    r_title_frame.pack(side="left", fill="x", expand=True)

    red_title_lbl = tk.Label(r_title_frame, text="🟥 RED TEAM", bg=theme.TEAM_RED_BG, fg=theme.TEAM_RED_FG, font=FONT_LF_TITLE, anchor="w", padx=12, pady=6)
    red_title_lbl.pack(side="left")

    # ⚖ [v83.75] 레드팀 게이지 — 블루와 같은 구성
    red_wr_gauge = tk.Label(r_title_frame, bg=theme.TEAM_RED_BG, bd=0, highlightthickness=0)
    red_wr_gauge.pack(side="left", padx=(4, 4))
    red_pw_gauge = tk.Label(r_title_frame, bg=theme.TEAM_RED_BG, bd=0, highlightthickness=0)
    red_pw_gauge.pack(side="left", padx=(0, 4))

    red_ban_frame = tk.Frame(r_title_frame, bg=theme.TEAM_RED_BG)
    red_ban_frame.pack(side="left", padx=5)

    blue_slots = []
    red_slots = []

    # [v82.19] 슬롯 5칸 고정 균등 높이 — 유저가 들어와 내용이 늘어도 칸 크기가 변하지 않게 grid uniform 분할
    b_slots_wrap = tk.Frame(blue_card, bg=theme.BG_CARD)
    b_slots_wrap.pack(fill="both", expand=True)
    b_slots_wrap.columnconfigure(0, weight=1)
    r_slots_wrap = tk.Frame(red_card, bg=theme.BG_CARD)
    r_slots_wrap.pack(fill="both", expand=True)
    r_slots_wrap.columnconfigure(0, weight=1)
    for _i in range(5):
        b_slots_wrap.rowconfigure(_i, weight=1, uniform="bslot")
        r_slots_wrap.rowconfigure(_i, weight=1, uniform="rslot")

    for i in range(5):
        # 🎨 [디자인 리뉴얼] 슬롯 카드 = 1px 헤어라인 + 왼쪽 3px 팀 컬러 액센트 비
        bf = tk.Frame(b_slots_wrap, highlightbackground=theme.LINE, highlightthickness=1,
                      bd=0, relief="flat", bg=theme.TEAM_BLUE_SOFT)
        bf.grid(row=i, column=0, sticky="nsew", padx=12, pady=1)
        bf.pack_propagate(False)   # 내부(pack) 내용이 커져도 칸이 안 늘어남 — 항상 균등 분할 크기 고정
        # 🎨 [v83.75] 카드 바탕 이미지(둥근 모서리·팀 컬러 글로우) — 가장 먼저 place 해 뒤에 깔린다
        _card_bg(bf, "blue", theme.TEAM_BLUE_SOFT)
        tk.Frame(bf, bg=theme.TEAM_BLUE, width=3).pack(side="left", fill="y")   # 팀 컬러 액센트(블루)
        # [v82.9] 내용은 안쪽 컨테이너에 담고 바깥 여백(T1_FRAME_PAD)을 확보 — 프레임(베젤·하단 로고)이 여백에 보임
        binner = tk.Frame(bf, bg=theme.TEAM_BLUE_SOFT)
        binner.pack(side="left", fill="both", expand=True, padx=T1_FRAME_PAD[0], pady=(T1_FRAME_PAD[1], T1_FRAME_PAD[2]))
        bz = tk.Frame(binner, bg=theme.TEAM_BLUE_SOFT)
        bz.pack(fill="x", padx=10, pady=1)
        bti = tk.Label(bz, bg=theme.TEAM_BLUE_SOFT)
        bti.pack(side="left")
        btn = tk.Label(bz, text="Wait...", bg=theme.TEAM_BLUE_SOFT, fg=theme.TEXT, font=FONT_SLOT_NAME)
        btn.pack(side="left", padx=6)
        bcb = tk.Button(bz, text="📋", font=UF(9), bg=theme.BG_RAISED, fg=theme.TEXT, bd=0, padx=5, pady=0, cursor="hand2")
        bcb.pack(side="left", padx=2)
        b_opgg = tk.Button(bz, text="🔍", font=UF(9), bg=theme.WARN, fg=theme.TEXT, bd=0, padx=5, pady=0, cursor="hand2")
        b_opgg.pack(side="left", padx=2)
        tk.Label(bz, text="➡", bg=theme.TEAM_BLUE_SOFT, fg=theme.TEXT_MUT).pack(side="left", padx=4)
        bpi = tk.Label(bz, bg=theme.TEAM_BLUE_SOFT)
        bpi.pack(side="left", padx=4)
        btr = tk.Label(bz, text="", bg=theme.TEAM_BLUE_SOFT, fg=theme.GOLD, font=FONT_SLOT_NUM, anchor="w")
        btr.pack(side="left", padx=(2, 0))
        bem = tk.Label(bz, bg=theme.TEAM_BLUE_SOFT)   # 🎨 [v81.93] '내 꾸미기' 엠블럼(내 칸에만)
        bem.pack(side="right", padx=(0, 6))
        # 🧱 [v83.71 사장님 지시] 슬롯 카드 = 4줄 고정: ①아이디(위 bz) ②전적 ③모스트 ④고승률픽
        #    예전에는 전적과 모스트를 한 줄에 붙여 두어 아이디가 길거나 창이 좁으면
        #    모스트 초상화가 오른쪽에서 잘렸다 → 줄을 나눠 각 줄이 자기 폭을 온전히 쓰게 한다.
        bc_row_jeok = tk.Frame(binner, bg=theme.TEAM_BLUE_SOFT)
        bc_row_jeok.pack(fill="x", padx=12, pady=0)
        bsub_jeok = tk.Label(bc_row_jeok, text="정찰 대기 중...", bg=theme.TEAM_BLUE_SOFT, fg=theme.TEXT_SUB, font=FONT_SLOT_STAT, anchor="w")
        bsub_jeok.pack(side="left")
        bc_row_most = tk.Frame(binner, bg=theme.TEAM_BLUE_SOFT)
        bc_row_most.pack(fill="x", padx=12, pady=0)
        bsub_most = tk.Label(bc_row_most, text="", bg=theme.TEAM_BLUE_SOFT, fg=theme.TEXT_SUB, font=FONT_SLOT_STAT, anchor="w")
        bsub_most.pack(side="left")
        bc_row_op = tk.Frame(binner, bg=theme.TEAM_BLUE_SOFT)
        bc_row_op.pack(fill="x", padx=12, pady=0)
        bsub_op = tk.Label(bc_row_op, text="", bg=theme.TEAM_BLUE_SOFT, fg=theme.TEXT_SUB, font=FONT_SLOT_STAT, anchor="w")
        bsub_op.pack(side="left")
        # [0]=닉네임 [1]=전적라벨 [2]=티어아이콘 [3]=포지션아이콘 [4]=복사 [5]=전적줄 [6]=op.gg
        # [7]=모스트줄 [8]=모스트라벨 [9]=고승률픽줄 [10]=고승률픽라벨 [11]=내부티어 [12]=칸 프레임 [13]=🎨엠블럼
        blue_slots.append((btn, bsub_jeok, bti, bpi, bcb, bc_row_jeok, b_opgg, bc_row_most, bsub_most, bc_row_op, bsub_op, btr, bf, bem))

        rf = tk.Frame(r_slots_wrap, highlightbackground=theme.LINE, highlightthickness=1,
                      bd=0, relief="flat", bg=theme.TEAM_RED_SOFT)
        rf.grid(row=i, column=0, sticky="nsew", padx=12, pady=1)
        rf.pack_propagate(False)   # [v82.19] 균등 분할 크기 고정
        _card_bg(rf, "red", theme.TEAM_RED_SOFT)   # 🎨 [v83.75] 레드 카드 바탕
        tk.Frame(rf, bg=theme.TEAM_RED, width=3).pack(side="left", fill="y")   # 팀 컬러 액센트(레드)
        rinner = tk.Frame(rf, bg=theme.TEAM_RED_SOFT)   # [v82.9] 프레임 여백용 안쪽 컨테이너
        rinner.pack(side="left", fill="both", expand=True, padx=T1_FRAME_PAD[0], pady=(T1_FRAME_PAD[1], T1_FRAME_PAD[2]))
        rz = tk.Frame(rinner, bg=theme.TEAM_RED_SOFT)
        rz.pack(fill="x", padx=10, pady=1)
        rti = tk.Label(rz, bg=theme.TEAM_RED_SOFT)
        rti.pack(side="left")
        rtn = tk.Label(rz, text="Wait...", bg=theme.TEAM_RED_SOFT, fg=theme.TEXT, font=FONT_SLOT_NAME)
        rtn.pack(side="left", padx=6)
        rcb = tk.Button(rz, text="📋", font=UF(9), bg=theme.TEAM_RED_BG, fg=theme.TEXT, bd=0, padx=5, pady=0, cursor="hand2")
        rcb.pack(side="left", padx=2)
        r_opgg = tk.Button(rz, text="🔍", font=UF(9), bg=theme.WARN, fg=theme.TEXT, bd=0, padx=5, pady=0, cursor="hand2")
        r_opgg.pack(side="left", padx=2)
        tk.Label(rz, text="➡", bg=theme.TEAM_RED_SOFT, fg=theme.TEXT_MUT).pack(side="left", padx=4)
        rpi = tk.Label(rz, bg=theme.TEAM_RED_SOFT)
        rpi.pack(side="left", padx=4)
        rtr = tk.Label(rz, text="", bg=theme.TEAM_RED_SOFT, fg=theme.GOLD, font=FONT_SLOT_NUM, anchor="w")
        rtr.pack(side="left", padx=(2, 0))
        rem = tk.Label(rz, bg=theme.TEAM_RED_SOFT)   # 🎨 [v81.93] '내 꾸미기' 엠블럼(내 칸에만)
        rem.pack(side="right", padx=(0, 6))
        # 🧱 [v83.71] 레드팀도 같은 4줄 구조: ②전적 ③모스트 ④고승률픽
        rc_row_jeok = tk.Frame(rinner, bg=theme.TEAM_RED_SOFT)
        rc_row_jeok.pack(fill="x", padx=12, pady=0)
        rsub_jeok = tk.Label(rc_row_jeok, text="정찰 대기 중...", bg=theme.TEAM_RED_SOFT, fg=theme.TEXT_SUB, font=FONT_SLOT_STAT, anchor="w")
        rsub_jeok.pack(side="left")
        rc_row_most = tk.Frame(rinner, bg=theme.TEAM_RED_SOFT)
        rc_row_most.pack(fill="x", padx=12, pady=0)
        rsub_most = tk.Label(rc_row_most, text="", bg=theme.TEAM_RED_SOFT, fg=theme.TEXT_SUB, font=FONT_SLOT_STAT, anchor="w")
        rsub_most.pack(side="left")
        rc_row_op = tk.Frame(rinner, bg=theme.TEAM_RED_SOFT)
        rc_row_op.pack(fill="x", padx=12, pady=0)
        rsub_op = tk.Label(rc_row_op, text="", bg=theme.TEAM_RED_SOFT, fg=theme.TEXT_SUB, font=FONT_SLOT_STAT, anchor="w")
        rsub_op.pack(side="left")
        red_slots.append((rtn, rsub_jeok, rti, rpi, rcb, rc_row_jeok, r_opgg, rc_row_most, rsub_most, rc_row_op, rsub_op, rtr, rf, rem))   # [12]=칸 프레임 · [13]=🎨꾸미기 엠블럼

    # 🔥 [2026-08-01 사장님 지시] 연승/연패 텍스트는 이름 옆에서 빼고, **5연승 이상**만
    #    닉네임이 불타는 효과로 대신한다. 텍스트가 아니라 색이 일렁이는 방식.
    BURN_MIN_STREAK = 5
    BURN_COLORS = theme.BURN_COLORS   # 연승 불꽃 팔레트는 theme.py 에서 관리(값 동일)
    _BURN_LABELS = set()          # 지금 불타는 중인 이름 라벨들(티커가 여기만 다시 칠한다)

    def _apply_burn(slot, sv):
        """5연승 이상이면 닉네임을 불타게, 아니면 원래 색으로 되돌린다.
           원래 색은 불이 붙는 순간에 기억해 둔다 — 상점 테마 색을 쓰는 사람도 정확히 복원된다."""
        try:
            lbl = slot[0]
            if int(sv or 0) >= BURN_MIN_STREAK:
                if not getattr(lbl, "_burning", False):
                    lbl._burn_prev = lbl.cget("fg")
                    lbl._burning = True
                    _BURN_LABELS.add(lbl)
                lbl.config(fg=BURN_COLORS[int(time.time() * 7) % len(BURN_COLORS)])
            elif getattr(lbl, "_burning", False):
                lbl.config(fg=getattr(lbl, "_burn_prev", None) or lbl.cget("fg"))
                lbl._burning = False
                _BURN_LABELS.discard(lbl)
        except Exception:
            pass

    def _burn_tick():
        """이름 라벨 갱신은 1초 주기라 불꽃이 뚝뚝 끊긴다 → 불타는 칸만 따로 자주 다시 칠한다."""
        try:
            c = BURN_COLORS[int(time.time() * 7) % len(BURN_COLORS)]
            for lbl in list(_BURN_LABELS):
                try:
                    if getattr(lbl, "_burning", False) and lbl.winfo_exists(): lbl.config(fg=c)
                    else: _BURN_LABELS.discard(lbl)
                except Exception:
                    _BURN_LABELS.discard(lbl)
        except Exception:
            pass
        finally:
            root.after(140, _burn_tick)

    _REPORT_WIN = {"w": None, "txt": None, "gen": 0, "font": None}
    def _show_match_report(text):
        """🏆 매치 결과 리포트 창. [2026-09-25] 윈도우 기본 메시지박스(messagebox.showinfo)는 롤 클라이언트가
           앞에 있으면 앞으로 못 나오고 뒤에 깔릴 수 있다(작업표시줄만 깜빡임) → 우리 창으로 띄우고 4초간
           최상단에 뒀다 내린다(다음 판 게임 화면까지 덮지 않게). 이전 리포트 창이 열려 있으면 그 창을 새 내용으로 바꾼다."""
        try:
            w, txt = _REPORT_WIN.get("w"), _REPORT_WIN.get("txt")
            if not (w is not None and w.winfo_exists()):
                w = tk.Toplevel(root); w.title("🏆 매치 결과 리포트 및 타이틀 획득!")
                w.configure(bg=theme.BG)
                try: w.iconbitmap(resource_path("icon.ico"))
                except Exception: pass
                bar = tk.Frame(w, bg=theme.BG); bar.pack(side="bottom", fill="x")
                theme.make_button(bar, "확인", "neutral", padx=18, command=w.destroy).pack(pady=(theme.SP_1, theme.SP_3))
                box = tk.Frame(w, bg=theme.BG); box.pack(side="top", fill="both", expand=True, padx=theme.SP_4, pady=(theme.SP_3, theme.SP_1))
                # 🎨 기본 tk.Scrollbar 는 Windows 회색 → ttk 다크 스크롤바로 교체
                sb = ttk.Scrollbar(box, orient="vertical", style="Vertical.TScrollbar"); sb.pack(side="right", fill="y")
                if _REPORT_WIN.get("font") is None:   # 전용 폰트 — UF() 공용 폰트는 본체 창 배율을 따라 작은 화면에서 6~7pt로 줄어든다
                    try: _REPORT_WIN["font"] = tkfont.Font(family="Malgun Gothic", size=10)
                    except Exception: _REPORT_WIN["font"] = UF(10)
                txt = tk.Text(box, wrap="word", width=58, fg=theme.TEXT,
                              font=_REPORT_WIN["font"], yscrollcommand=sb.set, **theme.hairline(theme.BG, focus=theme.LINE))
                txt.pack(side="left", fill="both", expand=True)
                sb.config(command=txt.yview)
                w.bind("<Return>", lambda e: w.destroy()); w.bind("<Escape>", lambda e: w.destroy())
                _REPORT_WIN.update({"w": w, "txt": txt})
            txt.config(state="normal"); txt.delete("1.0", "end"); txt.insert("1.0", str(text).rstrip())
            _n = int(txt.index("end-1c").split(".")[0])
            txt.config(height=max(6, min(22, _n + 1)))
            w.update_idletasks()
            try:   # 긴 타이틀은 줄바꿈돼 두 줄을 먹는다 → 창이 뜬 뒤 화면상 줄 수로 다시 맞춘다(마지막 줄이 가려지지 않게)
                _d = txt.count("1.0", "end", "update", "displaylines")
                _d = int(_d[0] if isinstance(_d, (tuple, list)) else (_d or 0))
                if _d > _n:
                    txt.config(height=max(6, min(22, _d + 1))); w.update_idletasks()
            except Exception: pass
            txt.config(state="disabled")
            # 본체가 숨김·최소화여도 보이게 화면 가운데 기준(본체 좌표는 숨김 상태에서 의미 없음)
            w.geometry("+%d+%d" % (max(0, (w.winfo_screenwidth() - w.winfo_reqwidth()) // 2),
                                   max(0, (w.winfo_screenheight() - w.winfo_reqheight()) // 3)))
            _REPORT_WIN["gen"] += 1; _gen = _REPORT_WIN["gen"]
            w.deiconify(); w.lift(); w.attributes("-topmost", True)
            root.after(4000, lambda: _REPORT_WIN["gen"] == _gen and w.winfo_exists() and w.attributes("-topmost", False))
            try: w.bell()
            except Exception: pass
        except Exception as _re:
            print(f"[report] 리포트 창 표시 실패: {type(_re).__name__} {str(_re)[:120]}", flush=True)

    def update_gui():
        try:
            with gui_lock:
                local_achievements = list(gui_data.get("achievements", []))
                if local_achievements:
                    gui_data["achievements"] = []
                    
                local_status = gui_data.get("status", "")
                # 🕵️ 스펠체크 헬퍼 상태 — 왜 안 되는지 콘솔을 안 봐도 보이게(사장님 전용 기능이라 값이 있을 때만)
                _sd = gui_data.get("spell_diag", "")
                if _sd and time.time() - gui_data.get("spell_diag_at", 0) < 20:
                    local_status = f"🕵️ {_sd}"
                local_bans = gui_data.get("bans", "")
                local_b_wr = gui_data.get("blue_win_rate", 50)
                local_r_wr = gui_data.get("red_win_rate", 50)
                local_b_advice = list(gui_data.get("blue_ban_advice_list", []))
                local_r_advice = list(gui_data.get("red_ban_advice_list", []))
                
                local_blue = list(gui_data.get("blue", []))
                local_red = list(gui_data.get("red", []))
                local_pos_view = gui_data.get("pos_view_mode", _posview_default())   # [v82.37] 설정값 따름

                local_pos_syn = gui_data.get("pos_synergy", "")
                local_neg_syn = gui_data.get("neg_synergy", "")
                local_nem_syn = gui_data.get("nemesis_synergy", "")
                
                ad_list = list(gui_data.get("ad_list", []))
                ad_index = gui_data.get("ad_index", 0)
                last_ad_time = gui_data.get("last_ad_time", 0)
                
            if local_achievements:
                ach_text = "아래 유저들이 게임 종료 후 특수 타이틀(업적)을 달성했습니다!\n\n"
                for a in local_achievements: ach_text += str(a) + "\n"
                root.after(100, lambda t=ach_text: _show_match_report(t))
                
            status_var.set(local_status)
            bans_var.set(local_bans)

            # 🚫 [v81.77] 10밴 현황을 챔피언 초상화로 렌더(텍스트 나열 → 아이콘)
            _bl = list(gui_data.get("ban_list", []))
            # ⚡ [v83.96] 초상화를 이제 백그라운드로 받으므로, 목록이 같아도 '이미지가 도착했는지'를 서명에 넣는다
            #    (안 넣으면 밴 아이콘이 영영 예전 틱의 빈 상태로 멈춰 버린다)
            _bl_sig = (tuple(_bl), tuple(_champ_img_ready(_bn, 22) for _bn in _bl))
            if _bl_sig != _BANS_SHOWN[0]:
                _BANS_SHOWN[0] = _bl_sig
                for w in bans_icon_frame.winfo_children(): w.destroy()
                for _bn in _bl:
                    _bimg = load_champion_image(_bn, size=22)
                    if _bimg:
                        _bl2 = tk.Label(bans_icon_frame, image=_bimg, bg=theme.BG_BAR)
                        _bl2.image = _bimg
                        _bl2.pack(side="left", padx=1)
                    # [시인성] 밴 챔피언 이름 텍스트 표기 제거 — 아이콘만(이미지 없으면 생략)

            try:   # ⚖️ [P-12] 대기실 전력차 — 사람이 바뀔 때만 다시 계산(포지션용 클랜 색인은 백그라운드)
                if APP_CONFIG.get("lobby_balance", True) and len(local_blue) == 5 and len(local_red) == 5:
                    _fp = "|".join(sorted(tnorm(str((p or {}).get('name') or '')) for p, _s in local_blue + local_red))
                    _PRE_WR[0], _PRE_WR[1] = local_b_wr, time.time()
                    if _fp != _LB_STATE["fp"]:
                        _LB_STATE["fp"] = _fp
                        def _lb_work(be=list(local_blue), re_=list(local_red), fp=_fp):
                            try: cx = _clan_index()
                            except Exception: cx = None
                            t = _lobby_balance_text(be, re_, cx)
                            if _LB_STATE["fp"] == fp: root.after(0, lambda: balance_var.set(t))
                        threading.Thread(target=_lb_work, daemon=True).start()
                else:
                    _LB_STATE["fp"] = None
                    if balance_var.get(): balance_var.set("")
            except Exception: pass
            blue_title_lbl.config(text="🟦 BLUE TEAM  | 밴 추천: " if CARD_UI else f"🟦 BLUE TEAM (예상 승률: {local_b_wr}%) | 밴 추천: ")
            if CARD_UI:   # ⚖ 예상 승률·팀 전투력 게이지(10명이 찼을 때만 의미가 있다)
                _show_g = len(local_blue) == 5 and len(local_red) == 5
                _set_winrate_gauge(blue_wr_gauge, "blue", local_b_wr, _show_g)
                _set_power_gauge(blue_pw_gauge, "blue", _team_power_sum(local_blue), _show_g)
            # 🚫 [v81.76] 추천 밴 10개 → 5개씩 2줄(grid). 가로 한 줄로 늘어지지 않게.
            _render_ban_advice(blue_ban_frame, local_b_advice, theme.TEAM_BLUE_BG, theme.TEAM_BLUE_FG)

            red_title_lbl.config(text="🟥 RED TEAM  | 밴 추천: " if CARD_UI else f"🟥 RED TEAM (예상 승률: {local_r_wr}%) | 밴 추천: ")
            if CARD_UI:
                _show_g = len(local_blue) == 5 and len(local_red) == 5
                _set_winrate_gauge(red_wr_gauge, "red", local_r_wr, _show_g)
                _set_power_gauge(red_pw_gauge, "red", _team_power_sum(local_red), _show_g)
            _render_ban_advice(red_ban_frame, local_r_advice, theme.TEAM_RED_BG, theme.TEAM_RED_FG)

            if ad_list:
                current_time = time.time()
                if current_time - last_ad_time > 5.0:
                    current_ad = ad_list[ad_index]
                    photo = ImageTk.PhotoImage(current_ad["img_obj"])
                    ad_lbl.config(image=photo, text="")
                    ad_lbl.image = photo 
                    with gui_lock:
                        gui_data["ad_link"] = current_ad["link"]
                        gui_data["ad_index"] = (ad_index + 1) % len(ad_list)
                        gui_data["last_ad_time"] = current_time

            def _apply_cosmetic(slot, raw_name, soft_bg, base_fg):
                """🖼️ 상점에서 산 '내 칸' 테마 적용 — 테두리·이름색·배경·뱃지. 없으면 기본으로 복원."""
                cos = _cos_of(raw_name)
                frm = slot[12]
                cell = cos.get("cell") or {}
                nm_lbl = slot[0]
                # 👻 [v82.34] 스해분PRO 구독자 엠블렘 — 서버(봇)가 구독 검증해 내려준 값만 신뢰(로컬 위조 불가)
                _gh = " 👻" if cos.get("ghost") else ""
                if getattr(frm, "_t1_on", False):   # [v82.3] T1 꾸미기 활성 칸은 프레임/이름 리셋 금지(매 프레임 덮어쓰기 충돌 → 프리징)
                    deco = cos.get("deco") or {}
                    badge = (cell.get("badge") or "")
                    return deco.get("pre", ""), deco.get("suf", ""), ((" " + badge if badge else "") + _gh)
                try:
                    if cell:
                        bg = cell.get("bg") or soft_bg
                        bd = cell.get("border", soft_bg)
                        anim = cell.get("anim") or []
                        if anim:   # 👨‍💻 개발자 전용 — 매 프레임 색이 흐르는 네온 무지개(상점템은 전부 고정색)
                            bd = anim[int(time.time() * 3) % len(anim)]
                        frm.config(highlightbackground=bd, highlightcolor=bd,
                                   highlightthickness=int(cell.get("thick", 2) or 2), bg=bg)
                        nm_lbl.config(fg=cell.get("fg") or base_fg, bg=bg)
                    else:
                        # 🎨 꾸미기 해제 시 '기본값'은 테마 헤어라인 — 예전엔 0 으로 지워 칸 경계가 사라졌다
                        frm.config(highlightthickness=1, highlightbackground=theme.LINE,
                                   highlightcolor=theme.LINE_STRONG, bg=soft_bg)
                        nm_lbl.config(fg=base_fg, bg=soft_bg)   # 테마 해제 시 기본색 복원(잔상 방지)
                except Exception:
                    pass
                deco = cos.get("deco") or {}
                badge = (cell.get("badge") or "")
                return deco.get("pre", ""), deco.get("suf", ""), ((" " + badge if badge else "") + _gh)

            def _apply_my_cosmetic(slot, p, soft_bg):
                """🅣 [v82.18] 엠블럼 시스템 — 상점 구매·장착자(봇 /cosmetics 서버 검증)의 칸 '맨 우측 하단'에 로고만 표시.
                   프레임(배경 이미지·테두리·여백) 전면 폐기. 상태 변화 없으면 no-op(리드로우 폭풍 방지)."""
                try:
                    ck = str((_cos_of(str(p.get('name', ''))) or {}).get("frame") or "")   # 서버가 소유·장착 검증한 값만 도착
                    if ck in T1_EMBLEM_FILES:
                        _t1_live.append(slot[12])   # 이번 사이클 '살아있는' 엠블럼(스윕 보호) — 조기 return보다 먼저
                        if getattr(slot[12], "_t1_last", None) == ck: return
                        ph = _t1_emblem_photo(ck, soft_bg)
                        if ph is None: return
                        slot[12]._t1_last = ck
                        _T1_REG.add(slot[12])
                        lbl = getattr(slot[12], "_t1_bg", None)
                        if lbl is None:
                            lbl = tk.Label(slot[12], bd=0, highlightthickness=0, bg=soft_bg)
                            slot[12]._t1_bg = lbl
                        lbl.config(image=ph, bg=soft_bg); lbl.image = ph
                        lbl.place(relx=1.0, rely=1.0, x=-6, y=-4, anchor="se")   # 칸 맨 우측 하단
                        lbl.lift()
                    else:
                        if getattr(slot[12], "_t1_last", None) == "off": return
                        slot[12]._t1_last = "off"
                        lbl = getattr(slot[12], "_t1_bg", None)
                        if lbl is not None: lbl.place_forget()
                except Exception: pass

            _t1_live = []   # [v82.7] 이번 사이클에 프레임을 받은 슬롯 — 루프 뒤 스윕에서 이외 프레임 전부 제거
            for i in range(5):
                if i < len(local_blue):
                    p, s = local_blue[i]
                    name_str = str(p.get('name', '')) # 유저 요청에 따라 무조건 현재 클라이언트의 최신 닉네임 우선 표시
                    lp_str = " | " + str(p.get('lp', 0)) + " LP" if p.get('tier_icon') != "UNRANKED" else ""
                    _pre, _suf, _bdg = _apply_cosmetic(blue_slots[i], name_str, theme.TEAM_BLUE_SOFT, theme.TEAM_BLUE_FG)
                    _apply_my_cosmetic(blue_slots[i], p, theme.TEAM_BLUE_SOFT)
                    _apply_burn(blue_slots[i], s.get("streak_val", 0))   # 🔥 5연승 이상이면 닉네임이 탄다
                    _apply_newbie(blue_slots[i], p, s)                    # 🌱 가입 7일 이내 뉴비 — 이름 앞 새싹
                    name_str = _pre + name_str + _suf + _bdg
                    blue_slots[i][0].config(text=name_str + lp_str)
                    _most_disp, _op_disp, _pos_tag = _display_champ_lists(p, s, local_pos_view)
                    # 🧱 [v83.71] 줄 분리 — 전적은 자기 줄만, 모스트·고승률픽도 각자 한 줄씩.
                    #    한 줄에 붙여 두면 모스트 초상화가 오른쪽에서 잘렸다. (밴 당할 시 승률 하락 줄은 슬롯에서 뺐다)
                    blue_slots[i][1].config(text=" 전적: " + str(s.get('summary', '')))
                    blue_slots[i][8].config(text=" 모스트" + _pos_tag + ": ")
                    _render_champ_row(blue_slots[i][7], blue_slots[i][8], _most_disp, theme.TEAM_BLUE_SOFT)

                    blue_slots[i][10].config(text=" 고승률픽" + _pos_tag + ": ")
                    _render_champ_row(blue_slots[i][9], blue_slots[i][10], _op_disp, theme.TEAM_BLUE_SOFT,
                                      empty="없음")

                    ti = tier_images.get(p.get("tier_icon", "UNRANKED"))
                    ci = position_images.get(p.get("chosen_pos_icon", "NONE"))
                    # 🎨 [v83.75] 아이콘을 원형 뱃지(팀 틴트 원판 + 포지션/티어 색 링)로 감아 단다
                    _tk1 = str(p.get("tier_icon") or "UNRANKED")
                    _pk1 = str(p.get("chosen_pos_icon") or "NONE")
                    _tb1 = _badge_photo("T-" + _tk1, theme.TIER_RING.get(_tk1, theme.LINE_STRONG),
                                        theme.TEAM_BLUE_SOFT, theme.TEAM_BLUE_SOFT, _tk1 + ".png", 34)
                    _pb1 = _badge_photo("P-" + _pk1, theme.POS_RING.get(_pk1, theme.LINE_STRONG),
                                        theme.TEAM_BLUE_SOFT, theme.TEAM_BLUE_SOFT, _pk1 + ".png", 28)
                    blue_slots[i][2].config(image=_tb1 or (ti if ti else '')); blue_slots[i][2].image = _tb1 or ti
                    blue_slots[i][3].config(image=_pb1 or (ci if ci else '')); blue_slots[i][3].image = _pb1 or ci
                    _ct = tier_of(name_str)
                    # ⚔ [2026-08-22 사장님 지시] 내부티어 우측에 전투력 상시 표기 — 예상승률·웹과 같은 공용 1인분
                    try: _pw = "⚔%.1f" % _unified_power_one(name_str, s if isinstance(s, dict) else {})
                    except Exception: _pw = ""
                    blue_slots[i][11].config(text=" ".join(x for x in ((str(_ct) if _ct else ""), _pw) if x))

                    blue_slots[i][4].config(command=lambda b=blue_slots[i][4], n=name_str: copy_id_to_clipboard(root, b, n), state="normal")
                    blue_slots[i][6].config(command=lambda n=name_str: open_opgg_profile(n), state="normal")
                else:
                    _apply_my_cosmetic(blue_slots[i], {}, theme.TEAM_BLUE_SOFT)   # [v82.6] 빈 슬롯 꾸미기 잔상 정리(자리이동 시 프레임 남던 것)
                    _apply_burn(blue_slots[i], 0)   # 빈 슬롯이 되면 불도 끈다(잔상 방지)
                    _apply_newbie(blue_slots[i], None, None)   # 🌱 빈 칸이 되면 새싹도 지운다(잔상 방지)
                    blue_slots[i][0].config(text="대기 중...", fg=theme.TEXT_MUT)
                    blue_slots[i][1].config(text="소환사를 정찰하고 있습니다.")
                    blue_slots[i][8].config(text="")
                    blue_slots[i][10].config(text="")
                    _render_champ_row(blue_slots[i][7], blue_slots[i][8], [], theme.TEAM_BLUE_SOFT)
                    _render_champ_row(blue_slots[i][9], blue_slots[i][10], [], theme.TEAM_BLUE_SOFT)

                    blue_slots[i][2].config(image='')
                    blue_slots[i][3].config(image='')
                    blue_slots[i][11].config(text="")
                    blue_slots[i][4].config(command=None, state="disabled")
                    blue_slots[i][6].config(command=None, state="disabled")

                if i < len(local_red):
                    p, s = local_red[i]
                    name_str = str(p.get('name', '')) # 유저 요청에 따라 무조건 현재 클라이언트의 최신 닉네임 우선 표시
                    lp_str = " | " + str(p.get('lp', 0)) + " LP" if p.get('tier_icon') != "UNRANKED" else ""
                    
                    _pre, _suf, _bdg = _apply_cosmetic(red_slots[i], name_str, theme.TEAM_RED_SOFT, theme.TEAM_RED_FG)
                    _apply_my_cosmetic(red_slots[i], p, theme.TEAM_RED_SOFT)
                    _apply_burn(red_slots[i], s.get("streak_val", 0))    # 🔥 5연승 이상이면 닉네임이 탄다
                    _apply_newbie(red_slots[i], p, s)                     # 🌱 가입 7일 이내 뉴비 — 이름 앞 새싹
                    name_str = _pre + name_str + _suf + _bdg
                    red_slots[i][0].config(text=name_str + lp_str)
                    _most_disp, _op_disp, _pos_tag = _display_champ_lists(p, s, local_pos_view)
                    # 🧱 [v83.71] 블루팀과 같은 4줄 — 전적 / 모스트 / 고승률픽
                    red_slots[i][1].config(text=" 전적: " + str(s.get('summary', '')))
                    red_slots[i][8].config(text=" 모스트" + _pos_tag + ": ")
                    _render_champ_row(red_slots[i][7], red_slots[i][8], _most_disp, theme.TEAM_RED_SOFT)

                    red_slots[i][10].config(text=" 고승률픽" + _pos_tag + ": ")
                    _render_champ_row(red_slots[i][9], red_slots[i][10], _op_disp, theme.TEAM_RED_SOFT,
                                      empty="없음")

                    ti = tier_images.get(p.get("tier_icon", "UNRANKED"))
                    ci = position_images.get(p.get("chosen_pos_icon", "NONE"))
                    # 🎨 [v83.75] 레드팀도 같은 뱃지(배경만 레드 틴트)
                    _tk2 = str(p.get("tier_icon") or "UNRANKED")
                    _pk2 = str(p.get("chosen_pos_icon") or "NONE")
                    _tb2 = _badge_photo("T-" + _tk2, theme.TIER_RING.get(_tk2, theme.LINE_STRONG),
                                        theme.TEAM_RED_SOFT, theme.TEAM_RED_SOFT, _tk2 + ".png", 34)
                    _pb2 = _badge_photo("P-" + _pk2, theme.POS_RING.get(_pk2, theme.LINE_STRONG),
                                        theme.TEAM_RED_SOFT, theme.TEAM_RED_SOFT, _pk2 + ".png", 28)
                    red_slots[i][2].config(image=_tb2 or (ti if ti else '')); red_slots[i][2].image = _tb2 or ti
                    red_slots[i][3].config(image=_pb2 or (ci if ci else '')); red_slots[i][3].image = _pb2 or ci
                    _ct = tier_of(name_str)
                    # ⚔ [2026-08-22 사장님 지시] 내부티어 우측에 전투력 상시 표기 — 예상승률·웹과 같은 공용 1인분
                    try: _pw = "⚔%.1f" % _unified_power_one(name_str, s if isinstance(s, dict) else {})
                    except Exception: _pw = ""
                    red_slots[i][11].config(text=" ".join(x for x in ((str(_ct) if _ct else ""), _pw) if x))

                    red_slots[i][4].config(command=lambda b=red_slots[i][4], n=name_str: copy_id_to_clipboard(root, b, n), state="normal")
                    red_slots[i][6].config(command=lambda n=name_str: open_opgg_profile(n), state="normal")
                else:
                    _apply_my_cosmetic(red_slots[i], {}, theme.TEAM_RED_SOFT)   # [v82.6] 빈 슬롯 꾸미기 잔상 정리
                    _apply_burn(red_slots[i], 0)   # 빈 슬롯이 되면 불도 끈다(잔상 방지)
                    _apply_newbie(red_slots[i], None, None)    # 🌱 빈 칸이 되면 새싹도 지운다(잔상 방지)
                    red_slots[i][0].config(text="대기 중...", fg=theme.TEXT_MUT)
                    red_slots[i][1].config(text="소환사를 정찰하고 있습니다.")
                    red_slots[i][8].config(text="")
                    red_slots[i][10].config(text="")
                    _render_champ_row(red_slots[i][7], red_slots[i][8], [], theme.TEAM_RED_SOFT)
                    _render_champ_row(red_slots[i][9], red_slots[i][10], [], theme.TEAM_RED_SOFT)

                    red_slots[i][2].config(image='')
                    red_slots[i][3].config(image='')
                    red_slots[i][11].config(text="")
                    red_slots[i][4].config(command=None, state="disabled")
                    red_slots[i][6].config(command=None, state="disabled")

            # [v82.7] 엠블럼 잔상 스윕 — 이번 사이클에 엠블럼을 받지 않은 슬롯은 경로 불문 강제 제거(자리이동 잔상 방지)
            for _bf in list(_T1_REG):
                if _bf in _t1_live: continue
                try:
                    _l = getattr(_bf, "_t1_bg", None)
                    if _l is not None: _l.place_forget()
                    _bf._t1_last = "off"
                except Exception: pass
                _T1_REG.discard(_bf)

            _set_ro_text(pos_box, local_pos_syn)
            _set_ro_text(neg_box, local_neg_syn)
            _set_ro_text(nemesis_box, local_nem_syn)
            
            # 🧠 [v81.74] 스해분PRO 오버레이 — 추천이 생기면 항상-위 작은 창으로 띄움(롤 클라 위에 보이게)
            try: _draft_overlay_sync(root)
            except Exception: pass
            # 🛡️ [2026-11-27] 내 챔피언 lol.ps 빌드 카드 — 픽이 바뀌면(스왑 포함) 새 카드로 갈아탄다
            try: _lolps_build_sync(root)
            except Exception: pass

        except Exception: pass
        finally: root.after(1000, update_gui)

    root.after(1000, update_gui)
    root.after(1500, lambda: _spell_overlay_tick(root))   # 🕒 스펠체크 오버레이(전용 계정만 표시)
    root.after(200, _burn_tick)   # 🔥 불꽃 애니메이션(불타는 칸만 다시 칠함)

    # ===== 트레이 모드(설정에서 켤 때만): X(닫기)→트레이 최소화. 기본값 OFF = X 누르면 완전 종료. =====
    _tray = {"icon": None}
    def _tray_image():
        try:
            from PIL import Image
            return Image.open(resource_path("icon.ico"))
        except Exception:
            try:
                from PIL import Image
                return Image.new("RGB", (64, 64), (125, 95, 153))
            except Exception:
                return None
    def _tray_show(icon=None, item=None):
        root.after(0, root.deiconify); root.after(0, root.lift)
        root.after(0, lambda: root.attributes('-topmost', True))
        root.after(150, lambda: root.attributes('-topmost', False))
        with gui_lock: gui_data["is_hidden"] = False
    def _save_win_size():
        """[v82.18] 종료 시 현재 창 크기 저장 — 다음 실행에서 그대로 복원(사용자가 늘리고 줄인 크기 기억)."""
        try:
            if root.state() == "zoomed":
                APP_CONFIG["win_last"] = "max"
            else:
                APP_CONFIG["win_last"] = f"{root.winfo_width()}x{root.winfo_height()}"
            save_config(APP_CONFIG)
        except Exception: pass
    def _tray_quit(icon=None, item=None):
        _save_win_size()
        try:
            if _tray.get("icon"): _tray["icon"].stop()
        except Exception: pass
        os._exit(0)
    def _hide_to_tray():
        root.withdraw()
        with gui_lock: gui_data["is_hidden"] = True
        try:
            if _tray.get("icon"): _tray["icon"].notify("트레이에서 백그라운드 실행 중입니다. (우클릭 → 종료로 완전 종료)", "스쿼드해체분석기")
        except Exception: pass
    def _on_close():
        # 설정 minimize_to_tray가 켜져 있고 트레이 아이콘이 살아있으면 최소화, 아니면 완전 종료(기본값)
        if APP_CONFIG.get("minimize_to_tray", False) and _tray.get("icon"):
            _hide_to_tray()
        else:
            _tray_quit()
    if APP_CONFIG.get("minimize_to_tray", False):   # 설정 켜진 경우에만 트레이 아이콘 생성
        try:
            import pystray
            from pystray import Menu as _TMenu, MenuItem as _TItem
            _img = _tray_image()
            if _img is not None:
                _tray["icon"] = pystray.Icon("squad_analyzer", _img, "스쿼드해체분석기",
                                             _TMenu(_TItem("열기", _tray_show, default=True), _TItem("종료", _tray_quit)))
                threading.Thread(target=_tray["icon"].run, daemon=True).start()
        except Exception as _te:
            print(f"[tray] 트레이 비활성: {_te}", flush=True)
    root.protocol("WM_DELETE_WINDOW", _on_close)   # 기본 X=완전종료, 설정 켜면 트레이 최소화

    # 🔄 자동 업데이트 안내: 업데이터가 교체 준비되면(무음 종료 대신) 안내창 잠깐 띄우고 재시작
    def _show_update_notice():
        try:
            win = tk.Toplevel(root); win.overrideredirect(True); win.configure(bg=theme.BG_BAR)
            win.attributes("-topmost", True)
            w, h = 440, 140
            sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
            win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
            fr = tk.Frame(win, bg=theme.BG_BAR, highlightbackground=theme.GOLD, highlightthickness=2); fr.pack(fill="both", expand=True)
            tk.Label(fr, text="🔄  새 버전으로 업데이트 중", bg=theme.BG_BAR, fg=theme.GOLD, font=UF(15, "bold")).pack(pady=(24, 6))
            tk.Label(fr, text="잠시 후 프로그램이 자동으로 다시 시작됩니다.", bg=theme.BG_BAR, fg=theme.TEXT, font=UF(11)).pack()
            tk.Label(fr, text="(창이 잠깐 닫혔다가 새 버전으로 켜집니다 — 정상입니다)", bg=theme.BG_BAR, fg=theme.TEXT_SUB, font=UF(9)).pack(pady=(6, 0))
            win.update()
        except Exception: pass
    def _poll_update_exit():
        if _UPDATE_EXIT_REQUESTED:
            try:
                with gui_lock: gui_data["status"] = "🔄 새 버전 업데이트 적용 중..."
            except Exception: pass
            _show_update_notice()
            root.after(2800, lambda: os._exit(0))   # 안내 2.8초 노출 후 종료 → 업데이터가 폴더 교체·재실행
            return
        root.after(700, _poll_update_exit)
    root.after(1500, _poll_update_exit)

    # 🪟 [2026-12-16] 다른 실행(아이콘 다시 누름)이 보낸 '창 띄워' 신호 — 숨김(--stealth)·최소화 상태여도 창을 앞으로
    def _poll_show_request():
        try:
            if _si_take_show_request():
                print("[instance] 다시 실행 신호 받음 — 창을 앞으로 띄움", flush=True)
                _show_root_front(root)
        except Exception: pass
        root.after(400, _poll_show_request)
    root.after(200, _poll_show_request)

    # 🩺 화면 스레드 심장박동(멈춤 감시용) + 시작 완료 기록
    def _ui_beat():
        _UI_BEAT[0] = time.time()
        root.after(5000, _ui_beat)
    def _ui_ready():
        try:
            import faulthandler; faulthandler.cancel_dump_traceback_later()
        except Exception: pass
        print(f"[startup] 창 준비 완료 ({time.time() - _BOOT_T0[0]:.1f}초, stealth={'--stealth' in sys.argv})", flush=True)
        _ui_beat()
    root.after(0, _ui_ready)

    root.mainloop()

class ClanRankingWindow(tk.Toplevel):
    def __init__(self, parent, mode="CLASSIC"):
        super().__init__(parent)
        self.mode = mode   # 시작 카테고리(창 안에서 협곡/칼바람 탭으로 전환)
        self.title_text = "스쿼드 명예의 전당"
        self.title(self.title_text)
        self.geometry("1200x850")
        self.configure(bg=theme.BG)
        self.attributes("-topmost", True)
        self.resizable(False, False)
        
        self.current_pos = "ALL"
        self.current_ver = "전체 (ALL)"
        
        self.create_widgets()
        theme.apply_dark_titlebar(self)

    def create_widgets(self):
        top_bar = tk.Frame(self, bg=theme.BG_BAR, height=60)
        top_bar.pack(fill="x", side="top")
        
        self.title_lbl = tk.Label(top_bar, text=self.title_text, bg=theme.BG_BAR, fg=theme.GOLD, font=UF(16, "bold"))
        self.title_lbl.pack(side="left", padx=theme.SP_4, pady=theme.SP_3)

        btn_frame = tk.Frame(top_bar, bg=theme.BG_BAR)
        btn_frame.pack(side="right", padx=theme.SP_4, pady=theme.SP_3)

        self.btn_refresh = theme.make_button(btn_frame, "데이터 갱신", "neutral", command=self.refresh_action)
        self.btn_refresh.pack(side="right", padx=theme.SP_1)

        tk.Label(btn_frame, text="메타(패치) 필터:", bg=theme.BG_BAR, fg=theme.TEXT, font=UF(10)).pack(side="left", padx=5)

        self.ver_var = tk.StringVar()
        self.ver_combo = ttk.Combobox(btn_frame, textvariable=self.ver_var, state="readonly", width=12, font=UF(10))
        self.ver_combo.bind("<<ComboboxSelected>>", self.switch_version)
        self.ver_combo.pack(side="left", padx=5)

        # 🗺❄ 카테고리 탭(협곡/칼바람) — 기존 '증내의 전당' 버튼을 여기로 통합(2026-07-16)
        self.cat_frame = tk.Frame(self, bg=theme.BG)
        self.cat_frame.pack(fill="x", padx=20, pady=(8, 0))
        self.cat_btns = {}
        for c_key, c_kor in [("CLASSIC", "협곡"), ("ARAM", "칼바람")]:
            cb = theme.make_button(self.cat_frame, c_kor, "neutral", padx=22, pady=5, command=lambda k=c_key: self.switch_mode(k))
            cb.config(bg=theme.BG_CARD, fg=theme.TEXT_SUB, activebackground=theme.BG_RAISED)
            cb.pack(side="left", padx=(0, theme.SP_1))
            self.cat_btns[c_key] = cb
        # 🏅 [v82.22] 기록실 토글 — 킬/데스/어시/딜량/AI점수 단일게임·누적 랭킹
        self.records_mode = False
        self.btn_records = theme.make_button(self.cat_frame, "🏅 기록실", "neutral", padx=22, pady=5, command=self.toggle_records)
        self.btn_records.config(bg=theme.BG_CARD, fg=theme.TEXT_SUB, activebackground=theme.BG_RAISED)
        self.btn_records.pack(side="left", padx=(18, 0))

        # 포지션 필터(협곡 전용) — 항상 생성하고 모드에 따라 pack/pack_forget
        self.pos_frame = tk.Frame(self, bg=theme.BG)
        self.pos_btns = {}
        pos_list = [("ALL", "통합"), ("TOP", "탑"), ("JUNGLE", "정글"), ("MIDDLE", "미드"), ("BOTTOM", "원딜"), ("UTILITY", "서폿")]
        for p_key, p_kor in pos_list:
            btn = theme.make_button(self.pos_frame, p_kor, "neutral", padx=15, pady=theme.SP_1, command=lambda k=p_key: self.switch_pos(k))
            btn.config(bg=theme.BG_CARD, fg=theme.TEXT_SUB, activebackground=theme.BG_RAISED)
            btn.pack(side="left", padx=theme.SP_1)
            self.pos_btns[p_key] = btn
        self._apply_mode_ui()

        self.grid_frame = tk.Frame(self, bg=theme.BG)
        self.grid_frame.pack(fill="both", expand=True, padx=theme.SP_4, pady=(theme.SP_1, theme.SP_4))
        self.grid_frame.columnconfigure(0, weight=1, uniform="rank_card")
        self.grid_frame.columnconfigure(1, weight=1, uniform="rank_card")
        self.grid_frame.rowconfigure(0, weight=1)
        self.grid_frame.rowconfigure(1, weight=1)
        
        # HOF 데이터가 아직 없으면(비호스트 지연로드) 자동 로드 후 렌더
        with gui_lock: _has_hof = bool(gui_data.get("hof_classic", {}).get("global_stats", {}).get("전체 (ALL)")) or bool(gui_data.get("hof_aram", {}).get("global_stats", {}).get("전체 (ALL)"))
        if _has_hof:
            self.update_versions(); self.render_data()
        else:
            self.refresh_action()

        bot_bar = tk.Frame(self, bg=theme.BG, height=50)
        bot_bar.pack(fill="x", side="bottom")
        theme.make_button(bot_bar, "닫기", "neutral", width=20, pady=theme.SP_1, command=self.destroy).pack(pady=theme.SP_2)

    def _apply_mode_ui(self):
        # 카테고리 버튼 하이라이트 + 포지션 필터(협곡·종합랭킹에서만 노출)
        for k, b in self.cat_btns.items():
            if k == self.mode: b.config(bg=theme.ACCENT, fg=theme.TEXT)
            else: b.config(bg=theme.BG_CARD, fg=theme.TEXT_SUB)
        _rec = getattr(self, "records_mode", False)
        try: self.btn_records.config(bg=(theme.GOLD if _rec else theme.BG_CARD), fg=(theme.TEXT_ON if _rec else theme.TEXT_SUB))
        except Exception: pass
        if self.mode == "CLASSIC" and not _rec:
            self.pos_frame.pack(fill="x", padx=20, pady=5, after=self.cat_frame)
        else:
            self.pos_frame.pack_forget()

    def toggle_records(self):
        self.records_mode = not getattr(self, "records_mode", False)
        self._apply_mode_ui()
        self.render_data()

    def switch_mode(self, mode):
        if mode == self.mode: return
        self.mode = mode
        self.current_pos = "ALL"
        self.current_ver = "전체 (ALL)"
        self._apply_mode_ui()
        self.update_versions()
        self.render_data()

    def switch_pos(self, pos_key):
        self.current_pos = pos_key
        self.render_data()

    def switch_version(self, event=None):
        val = self.ver_var.get()
        if "ALL" in val: self.current_ver = "전체 (ALL)"
        else: self.current_ver = val
        self.render_data()

    def update_versions(self):
        target_key = "hof_classic" if self.mode == "CLASSIC" else "hof_aram"
        with gui_lock:
            patches = list(gui_data.get(target_key, {}).get("patches", ["전체 (ALL)"]))
            
        cb_values = patches
        if "과거버전" in cb_values:
            cb_values.remove("과거버전")
            cb_values.append("과거버전")
            
        self.ver_combo['values'] = cb_values
        
        if self.current_ver not in cb_values:
            if "전체 (ALL)" in cb_values:
                self.current_ver = "전체 (ALL)"
            else:
                self.current_ver = cb_values[0] if cb_values else ""
                
        self.ver_combo.set(self.current_ver)

    def refresh_action(self):
        self.btn_refresh.config(text="갱신 중...", state="disabled")
        def worker():
            update_hof_stats(force=True)
            self.after(0, self.update_versions)
            self.after(0, self.render_data)
            self.after(0, lambda: self.btn_refresh.config(text="데이터 갱신", state="normal"))
        threading.Thread(target=worker, daemon=True).start()

    def render_records(self):
        """🏅 [v82.22] 기록실 — 단일게임(최다킬/데스/어시/최대딜량/최고AI점수) + 누적(킬·데스·어시 총합, 평균딜량, KDA평점) TOP10."""
        for widget in self.grid_frame.winfo_children(): widget.destroy()
        with gui_lock:
            recs = dict(gui_data.get("hof_records", {}).get("classic" if self.mode == "CLASSIC" else "aram", {}))
        cv = tk.Canvas(self.grid_frame, bg=theme.BG, highlightthickness=0)
        sb = ttk.Scrollbar(self.grid_frame, orient="vertical", command=cv.yview)
        inner = tk.Frame(cv, bg=theme.BG)
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0, 0), window=inner, anchor="nw", width=1130)
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        inner.columnconfigure(0, weight=1, uniform="reccol"); inner.columnconfigure(1, weight=1, uniform="reccol")
        rl = list(recs.values())
        _fmtn = lambda v: f"{v:,}"
        cards = [
            ("⚔ 한 판 최다킬", theme.GOLD,
             [(x["mx_k"][0], f"{str(x['name']).split('#')[0]} — {x['mx_k'][0]}킬 ({x['mx_k'][1]} · {x['mx_k'][2]})") for x in rl if x["mx_k"][0] > 0]),
            ("💀 한 판 최다데스", theme.TEAM_RED_FG,
             [(x["mx_d"][0], f"{str(x['name']).split('#')[0]} — {x['mx_d'][0]}데스 ({x['mx_d'][1]} · {x['mx_d'][2]})") for x in rl if x["mx_d"][0] > 0]),
            ("🤝 한 판 최다어시", theme.SUCCESS,
             [(x["mx_a"][0], f"{str(x['name']).split('#')[0]} — {x['mx_a'][0]}어시 ({x['mx_a'][1]} · {x['mx_a'][2]})") for x in rl if x["mx_a"][0] > 0]),
            ("💥 한 판 최대 딜량", theme.WARN,
             [(x["mx_dmg"][0], f"{str(x['name']).split('#')[0]} — {_fmtn(x['mx_dmg'][0])} ({x['mx_dmg'][1]} · {x['mx_dmg'][2]})") for x in rl if x["mx_dmg"][0] > 0]),
            ("🧠 한 판 최고 AI점수", theme.PURPLE if hasattr(theme, "PURPLE") else theme.GOLD,
             [(x["mx_sc"][0], f"{str(x['name']).split('#')[0]} — {x['mx_sc'][0]:.1f}점 ({x['mx_sc'][1]} · {x['mx_sc'][2]})") for x in rl if x["mx_sc"][0] > 0]),
            ("⚔ 누적 킬왕", theme.GOLD,
             [(x["tk"], f"{str(x['name']).split('#')[0]} — 총 {_fmtn(x['tk'])}킬 ({x['g']}판)") for x in rl if x["tk"] > 0]),
            ("💀 누적 데스왕", theme.TEAM_RED_FG,
             [(x["td"], f"{str(x['name']).split('#')[0]} — 총 {_fmtn(x['td'])}데스 ({x['g']}판)") for x in rl if x["td"] > 0]),
            ("🤝 누적 어시왕", theme.SUCCESS,
             [(x["ta"], f"{str(x['name']).split('#')[0]} — 총 {_fmtn(x['ta'])}어시 ({x['g']}판)") for x in rl if x["ta"] > 0]),
            ("📈 KDA 평점 (10판↑)", theme.TEAM_BLUE_FG,
             [((x["tk"] + x["ta"]) / max(1, x["td"]), f"{str(x['name']).split('#')[0]} — {(x['tk'] + x['ta']) / max(1, x['td']):.2f} ({x['tk']}/{x['td']}/{x['ta']})") for x in rl if x["g"] >= 10 and (x["tk"] + x["td"] + x["ta"]) > 0]),
        ]
        # 📊 [v82.41] 웹 기록실과 동일 확장 — 포지션별 라인지표 + 상세지표(웹 squad.gg 기록실 미러)
        _POSK = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿"}
        _nm = lambda x: str(x["name"]).split("#")[0]
        def _pline(min_n, skey, nkey, fv):
            """포지션별 (선수×포지션) 엔트리 — 한 사람이 여러 포지션으로 동시 랭크 가능(웹과 동일 규칙)."""
            out = []
            for x in rl:
                for pos, v in (x.get("pp") or {}).items():
                    n = v.get(nkey, 0)
                    if n >= min_n:
                        val = v.get(skey, 0.0) / n
                        out.append((val, f"{_nm(x)} — {fv(val)} ({n}판·{_POSK.get(pos, pos)})"))
            return out
        def _avg(min_n, skey, nkey, fv):
            return [(x.get(skey, 0.0) / x.get(nkey, 1), f"{_nm(x)} — {fv(x.get(skey, 0.0) / x.get(nkey, 1))} ({x.get(nkey, 0)}판)")
                    for x in rl if x.get(nkey, 0) >= min_n]
        def _tot(skey, nkey, fv):
            return [(x.get(skey, 0), f"{_nm(x)} — {fv(x.get(skey, 0))} ({x.get(nkey, 0)}판)") for x in rl if x.get(skey, 0) > 0]
        cards += [
            ("💥 평균 딜량 (10판↑·포지션별)", theme.WARN, _pline(10, "dmg_sum", "dmg_n", lambda v: f"평균 {_fmtn(int(v))}")),
            ("🧠 평균 AI점수 (10판↑·포지션별)", theme.PURPLE if hasattr(theme, "PURPLE") else theme.GOLD,
             _pline(10, "sc_sum", "sc_n", lambda v: f"{v:.1f}점")),
            ("⚡ 분당 데미지 DPM (5판↑·포지션별)", theme.WARN, _pline(5, "dpm", "met_n", lambda v: f"분당 {_fmtn(int(v))}")),
            ("💰 분당 골드 GPM (5판↑·포지션별)", theme.GOLD, _pline(5, "gpm", "met_n", lambda v: f"분당 {_fmtn(int(v))}G")),
            ("🌾 분당 CS (5판↑·포지션별)", theme.SUCCESS, _pline(5, "cspm", "met_n", lambda v: f"분당 {v:.1f}개")),
            ("🤝 평균 킬관여율 (5판↑)", theme.SUCCESS, _avg(5, "kp_sum", "met_n", lambda v: f"{round(v)}%")),
            ("👁 평균 시야점수 (5판↑)", theme.TEAM_BLUE_FG, _avg(5, "vs_sum", "met_n", lambda v: f"{v:.1f}점")),
            ("🔮 제어와드왕 (누적)", theme.PURPLE if hasattr(theme, "PURPLE") else theme.GOLD,
             _tot("cw_sum", "met_n", lambda v: f"총 {_fmtn(v)}개")),
            ("🗡 솔로킬왕 (누적)", theme.TEAM_RED_FG, _tot("sk_sum", "met_n", lambda v: f"총 {_fmtn(v)}회")),
            ("🗡 솔킬률 (5판↑·판당 솔로킬)", theme.TEAM_RED_FG,
             [(x.get("sk_sum", 0) / x["met_n"], f"{_nm(x)} — {round(x.get('sk_sum', 0) / x['met_n'] * 100)}% ({x.get('sk_sum', 0)}회/{x['met_n']}판)")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("sk_sum", 0) > 0]),
            ("🛡 분당 받은 피해 (5판↑·탱킹)", theme.TEAM_BLUE_FG, _avg(5, "dtpm_sum", "met_n", lambda v: f"분당 {_fmtn(int(v))}")),
            ("🛡 한 판 최다 받은 피해", theme.TEAM_BLUE_FG,
             [(x["mx_dt"][0], f"{_nm(x)} — {_fmtn(x['mx_dt'][0])} ({x['mx_dt'][1]} · {x['mx_dt'][2]})") for x in rl if x.get("mx_dt", (-1,))[0] > 0]),
            ("🐉 평균 드래곤 관여 (5판↑)", theme.SUCCESS,
             [(x.get("dr_sum", 0) / x["met_n"], f"{_nm(x)} — 판당 {x.get('dr_sum', 0) / x['met_n']:.2f}마리 (총 {x.get('dr_sum', 0)}·{x['met_n']}판)")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("dr_sum", 0) > 0]),
            ("🟣 평균 바론 관여 (5판↑)", theme.PURPLE if hasattr(theme, "PURPLE") else theme.GOLD,
             [(x.get("br_sum", 0) / x["met_n"], f"{_nm(x)} — 판당 {x.get('br_sum', 0) / x['met_n']:.2f}마리 (총 {x.get('br_sum', 0)}·{x['met_n']}판)")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("br_sum", 0) > 0]),
            ("🏰 평균 포탑 철거 (5판↑)", theme.GOLD,
             [(x.get("tur_sum", 0) / x["met_n"], f"{_nm(x)} — 판당 {x.get('tur_sum', 0) / x['met_n']:.2f}개 (총 {x.get('tur_sum', 0)}·{x['met_n']}판)")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("tur_sum", 0) > 0]),
            ("💚 평균 힐+실드 (5판↑)", theme.SUCCESS,
             [(x.get("hs_sum", 0) / x["met_n"], f"{_nm(x)} — 판당 {_fmtn(int(x.get('hs_sum', 0) / x['met_n']))} ({x['met_n']}판)")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("hs_sum", 0) > 0]),
            ("👁 평균 와드 설치 (5판↑)", theme.TEAM_BLUE_FG,
             [(x.get("wp_sum", 0) / x["met_n"], f"{_nm(x)} — 판당 {x.get('wp_sum', 0) / x['met_n']:.1f}개 (총 {_fmtn(x.get('wp_sum', 0))})")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("wp_sum", 0) > 0]),
            ("🧹 평균 와드 제거 (5판↑)", theme.SUCCESS,
             [(x.get("wk_sum", 0) / x["met_n"], f"{_nm(x)} — 판당 {x.get('wk_sum', 0) / x['met_n']:.1f}개 (총 {_fmtn(x.get('wk_sum', 0))})")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("wk_sum", 0) > 0]),
            ("🤝 평균 어시스트 (5판↑)", theme.SUCCESS,
             [(x["ta"] / x["kda_n"], f"{_nm(x)} — 판당 {x['ta'] / x['kda_n']:.1f}개 (총 {_fmtn(x['ta'])}·{x['kda_n']}판)")
              for x in rl if x.get("kda_n", 0) >= 5]),
            ("🛡 무데스 경기 비율 (10판↑)", theme.TEAM_BLUE_FG,
             [(x.get("nd_n", 0) / x["kda_n"], f"{_nm(x)} — {x.get('nd_n', 0) / x['kda_n'] * 100:.1f}% ({x.get('nd_n', 0)}판/{x['kda_n']}판)")
              for x in rl if x.get("kda_n", 0) >= 10 and x.get("nd_n", 0) > 0]),
            ("🔥 두 자릿수 킬 비율 (10판↑)", theme.TEAM_RED_FG,
             [(x.get("dk_n", 0) / x["kda_n"], f"{_nm(x)} — {x.get('dk_n', 0) / x['kda_n'] * 100:.1f}% ({x.get('dk_n', 0)}판/{x['kda_n']}판)")
              for x in rl if x.get("kda_n", 0) >= 10 and x.get("dk_n", 0) > 0]),
            ("💪 골드 효율 딜/골드 (5판↑)", theme.GOLD,
             [(x.get("dpm_sum", 0.0) / x["gpm_sum"], f"{_nm(x)} — 골드당 {x.get('dpm_sum', 0.0) / x['gpm_sum']:.2f}딜 ({x['met_n']}판)")
              for x in rl if x.get("met_n", 0) >= 5 and x.get("gpm_sum", 0) > 0]),
        ]
        for idx, (title, color, entries) in enumerate(cards):
            card = tk.Frame(inner, **theme.hairline(theme.BG_CARD))
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=theme.SP_2, pady=theme.SP_2)
            tk.Label(card, text=f"{title} TOP 10", bg=theme.BG_RAISED, fg=color, font=UF(12, "bold"), anchor="w", padx=theme.SP_3, pady=theme.SP_1).pack(fill="x")
            box = tk.Text(card, bg=theme.BG_CARD, fg=theme.TEXT, font=UF(10), bd=0, highlightthickness=0, padx=theme.SP_3, pady=theme.SP_3, height=11)
            top = sorted(entries, key=lambda x: -x[0])[:10]
            if not top:
                box.insert(tk.END, "\n 💤 기록 데이터가 부족합니다.")
            else:
                for i, (_v, line) in enumerate(top):
                    medal = "🥇 " if i == 0 else ("🥈 " if i == 1 else ("🥉 " if i == 2 else f" [{i+1}위] "))
                    box.insert(tk.END, medal + line + "\n")
            box.configure(state="disabled")
            box.pack(fill="both", expand=True)

    def render_data(self):
        try:
            if getattr(self, "records_mode", False):
                self.render_records(); return
            if self.mode == "CLASSIC":
                for k, btn in self.pos_btns.items():
                    if k == self.current_pos: btn.config(bg=theme.WARN, fg=theme.TEXT)
                    else: btn.config(bg=theme.BG_CARD, fg=theme.TEXT_SUB)

            for widget in self.grid_frame.winfo_children(): widget.destroy()
            
            target_key = "hof_classic" if self.mode == "CLASSIC" else "hof_aram"
            with gui_lock:
                g_data_raw = gui_data.get(target_key, {}).get("global_stats", {})
            
            ver_data = g_data_raw.get(self.current_ver, {})
            pos = self.current_pos if self.mode == "CLASSIC" else "ALL"
            
            min_games_wr = 10 if pos == "ALL" else 5
            min_games_eval = 5 if pos == "ALL" else 3
            
            if self.current_ver != "전체 (ALL)":
                min_games_wr = max(3, min_games_wr // 2)
                min_games_eval = max(2, min_games_eval // 2)
            
            data_list = []
            for puuid, s_data in ver_data.items():
                if pos == "ALL":
                    t = s_data["ALL"]["total"]
                    w = s_data["ALL"]["wins"]
                    m = s_data["ALL"]["mvp"]
                    tr = s_data["ALL"]["troll"]
                    et = s_data["ALL"]["eval_total"]
                else:
                    p_stats = s_data.get(pos, {})
                    t = p_stats.get("total", 0)
                    w = p_stats.get("wins", 0)
                    m = p_stats.get("mvp", 0)
                    tr = p_stats.get("troll", 0)
                    et = p_stats.get("eval_total", 0)
                    
                if t == 0: continue
                data_list.append({
                    "name": s_data["name"], "total": t, "wins": w, 
                    "mvp": m, "troll": tr, "eval_total": et,
                    "main_pos": s_data.get("main_pos", {})
                })

            most_games = sorted(data_list, key=lambda x: x['total'], reverse=True)[:10]
            highest_wr = sorted([x for x in data_list if x['total'] >= min_games_wr], key=lambda x: (x['wins']/x['total'], x['total']), reverse=True)[:10]
            highest_mvp = sorted([x for x in data_list if x['eval_total'] >= min_games_eval and x['mvp'] > 0], key=lambda x: (x['mvp']/x['eval_total'], x['mvp']), reverse=True)[:10]
            highest_troll = sorted([x for x in data_list if x['eval_total'] >= min_games_eval and x['troll'] > 0], key=lambda x: (x['troll']/x['eval_total'], x['troll']), reverse=True)[:10]

            def draw_card(row, col, title, lst, stat_type):
                card = tk.Frame(self.grid_frame, **theme.hairline(theme.BG_CARD)); card.grid(row=row, column=col, sticky="nsew", padx=theme.SP_2, pady=theme.SP_2)
                header_bg = theme.BG_RAISED
                header_fg = theme.GOLD if stat_type in ["total", "wr"] else theme.TEAM_RED_FG if stat_type == "troll" else theme.GOLD
                
                if self.mode == "ARAM" and stat_type in ["total", "wr"]: header_fg = theme.TEAM_BLUE_FG
                
                lbl_f = tk.Frame(card, bg=header_bg, height=35); lbl_f.pack(fill="x")
                tk.Label(lbl_f, text=title, bg=header_bg, fg=header_fg, font=UF(12, "bold")).pack(anchor="w", padx=theme.SP_3, pady=theme.SP_1)
                box = tk.Text(card, bg=theme.BG_CARD, fg=theme.TEXT, font=UF(10), bd=0, highlightthickness=0, padx=theme.SP_3, pady=theme.SP_3); box.pack(fill="both", expand=True)
                
                if not lst:
                    box.insert(tk.END, f"\n 💤 기준({min_games_wr if stat_type == 'wr' else min_games_eval}판)을 충족하는 유저 데이터가 부족합니다.")
                else:
                    for idx, s in enumerate(lst):
                        name_clean = str(s['name']).split('#')[0]
                        pos_info = ""
                        
                        if pos == "ALL" and self.mode == "CLASSIC":
                            best_p = max(s['main_pos'], key=s['main_pos'].get) if s['main_pos'] else "NONE"
                            pos_info = f"[{POSITION_TRANSLATE_KOR.get(best_p, '선택안함')}] "
                        
                        if stat_type == "wr": metric = f"{round((s['wins'] / s['total']) * 100, 1)}% ({s['wins']}승/{s['total']}전)"
                        elif stat_type == "total": metric = f"{s['total']}판 ({s['wins']}승)"
                        elif stat_type == "mvp": metric = f"{round((s['mvp'] / s['eval_total']) * 100, 1)}% ({s['mvp']}회 / 평가 {s['eval_total']}판)"
                        elif stat_type == "troll": metric = f"{round((s['troll'] / s['eval_total']) * 100, 1)}% ({s['troll']}회 / 평가 {s['eval_total']}판)"
                        
                        medal_str = f" [{idx+1}위] "
                        if idx == 0: medal_str = "🥇 "
                        elif idx == 1: medal_str = "🥈 "
                        elif idx == 2: medal_str = "🥉 "
                        
                        box.insert(tk.END, f"{medal_str}{pos_info}{name_clean} ➡ {metric}\n")
                box.configure(state="disabled")

            pos_kor = "통합" if pos == "ALL" else POSITION_TRANSLATE_KOR.get(pos, "선택안함")
            title_prefix = f"[{pos_kor}] " if self.mode == "CLASSIC" else "[칼바람] "
            patch_txt = f"[{self.current_ver}] " if self.current_ver != "전체 (ALL)" else ""
            
            draw_card(0, 0, f"🎖 {patch_txt}{title_prefix}망령 TOP 10", most_games, "total")
            draw_card(0, 1, f"📈 {patch_txt}{title_prefix}승률왕 TOP 10", highest_wr, "wr")
            draw_card(1, 0, f"👑 {patch_txt}{title_prefix}MVP 획득률 TOP 10", highest_mvp, "mvp")
            draw_card(1, 1, f"💀 {patch_txt}{title_prefix}역적 지목률 TOP 10", highest_troll, "troll")
        except Exception as e: pass

class TierAssessmentWindow(tk.Toplevel):
    TIER_ORDER = ["0","1上","1中","1下","2上","2中","2下","3上","3中","3下"]
    def __init__(self, parent):
        super().__init__(parent)
        self.title("내부티어 평가 (동티어 평균 대비 승률·MVP율·역적율)")
        self.geometry("1120x860")
        self.configure(bg=theme.BG)
        self.attributes("-topmost", True)
        self.create_widgets()
        theme.apply_dark_titlebar(self)

    def create_widgets(self):
        top = tk.Frame(self, bg=theme.BG_BAR, height=58)
        top.pack(fill="x", side="top")
        tk.Label(top, text="🎖 내부티어 평가", bg=theme.BG_BAR, fg=theme.GOLD, font=UF(16, "bold")).pack(side="left", padx=theme.SP_4, pady=theme.SP_3)
        self.btn_refresh = theme.make_button(top, "데이터 갱신", "neutral", command=self.refresh_action)
        self.btn_refresh.pack(side="right", padx=theme.SP_4, pady=theme.SP_3)
        tk.Label(top, text="기준: 협곡 전체 · 같은 내부티어 평균 대비 (승률×1 + MVP율×0.5 − 역적율×0.5, ±7)   ·   ℹ MVP율 = (MVP + ACE×0.5) / 평가판 — 진팀 ACE도 MVP의 절반으로 합산됩니다",
                 bg=theme.BG_BAR, fg=theme.TEXT_SUB, font=UF(9)).pack(side="right", padx=theme.SP_2)

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=theme.SP_4, pady=theme.SP_2)
        self.canvas = tk.Canvas(body, bg=theme.BG, highlightthickness=0)
        sb = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=theme.BG)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.inner, anchor="nw", width=1062)
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

        # HOF 데이터가 아직 없으면(비호스트 지연로드) 자동으로 먼저 로드 후 렌더 → '갱신 눌러주세요' 회피
        with gui_lock: _has_hof = bool(gui_data.get("hof_classic", {}).get("global_stats", {}).get("전체 (ALL)"))
        if _has_hof: self.render_data()
        else: self.refresh_action()

        bot = tk.Frame(self, bg=theme.BG, height=46)
        bot.pack(fill="x", side="bottom")
        theme.make_button(bot, "닫기", "neutral", width=20, pady=theme.SP_1, command=self._close).pack(pady=theme.SP_2)

    def _close(self):
        try: self.canvas.unbind_all("<MouseWheel>")
        except Exception: pass
        self.destroy()

    def refresh_action(self):
        self.btn_refresh.config(text="갱신 중...", state="disabled")
        def worker():
            update_hof_stats(force=True)
            self.after(0, self.render_data)
            self.after(0, lambda: self.btn_refresh.config(text="데이터 갱신", state="normal"))
        threading.Thread(target=worker, daemon=True).start()

    def render_data(self):
        try:
            for w in self.inner.winfo_children(): w.destroy()
            assessments, tier_avg = compute_tier_assessment()
            if not assessments:
                tk.Label(self.inner, text="데이터를 불러오는 중입니다. 데이터 갱신을 눌러주세요.",
                         bg=theme.BG, fg=theme.TEXT_SUB, font=UF(12)).pack(pady=50)
                return
            by_tier = {}
            for a in assessments: by_tier.setdefault(a["tier"], []).append(a)
            label_color = {"고평가": theme.LOSE, "저평가": theme.ACCENT, "적절": theme.SUCCESS, "표본부족": theme.TEXT_MUT}
            order_label = {"고평가": 0, "저평가": 1, "적절": 2, "표본부족": 3}

            tk.Label(self.inner, text="🔵저평가 = 클랜 전체 성적이 현 티어보다 2등급↑ 위(승격 후보)   🟢적절 = 티어와 비슷(±0.5티어)   🔴고평가 = 2등급↑ 아래   ·   🎯전체 상위 X% = 클랜 전체 종합실력 순위",
                     bg=theme.BG, fg=theme.TEXT_SUB, font=UF(10), anchor="w").pack(fill="x", padx=4, pady=(0, 6))

            for t in self.TIER_ORDER:
                members = by_tier.get(t, [])
                if not members: continue
                avg = tier_avg.get(t, {})
                hdr = tk.Frame(self.inner, bg=theme.BG_RAISED)
                hdr.pack(fill="x", pady=(theme.SP_3, 2))
                tk.Label(hdr, text=f"  [{t}]", bg=theme.BG_RAISED, fg=theme.GOLD, font=UF(13, "bold")).pack(side="left", padx=(6, 0), pady=5)
                if avg.get("wr") is not None:
                    avg_txt = f"동티어 평균 — 승률 {round(avg['wr'])}%"
                    if avg.get("mvp") is not None: avg_txt += f" · MVP율 {round(avg['mvp'])}%"
                    if avg.get("troll") is not None: avg_txt += f" · 역적율 {round(avg['troll'])}%"
                    avg_txt += f"  ·  표본 {avg.get('n', 0)}명"
                else:
                    avg_txt = "동티어 표본 부족"
                tk.Label(hdr, text=avg_txt, bg=theme.BG_RAISED, fg=theme.TEXT_SUB, font=UF(10)).pack(side="left", padx=8, pady=5)

                members.sort(key=lambda x: (order_label.get(x["label"], 9), x.get("implPct", 999)))
                for a in members:
                    row = tk.Frame(self.inner, **theme.hairline(theme.BG_CARD))
                    row.pack(fill="x", pady=1, padx=2)
                    nm = str(a["name"]).split("#")[0]
                    tk.Label(row, text=nm, bg=theme.BG_CARD, fg=theme.TEXT, font=UF(11, "bold"), width=16, anchor="w").pack(side="left", padx=(10, 4), pady=5)
                    _pos = position_label(a["name"])   # 선언 포지션(디스코드 역할 → CLAN_POSITIONS 시트)
                    if _pos:
                        tk.Label(row, text=f" {_pos} ", bg=theme.BG_RAISED, fg=theme.TEAM_BLUE_FG,
                                 font=UF(9, "bold")).pack(side="left", padx=(0, 4))
                    if a.get("title"):   # 🗡 상현(1~3위) / 🌙 하현(4~6위) 십이귀월 정예 타이틀
                        _isup = "상현" in str(a["title"])
                        tk.Label(row, text=f" {'🗡' if _isup else '🌙'} {a['title']} ",
                                 bg=(theme.TEAM_RED_BG if _isup else theme.BG_RAISED), fg=(theme.GOLD if _isup else theme.TEXT),
                                 font=UF(10, "bold")).pack(side="left", padx=(0, 4))
                    tk.Label(row, text=f" {a['label']} ", bg=theme.BG, fg=label_color.get(a["label"], theme.TEXT), font=UF(10, "bold")).pack(side="left", padx=4)
                    d = a.get("detail")
                    if d:
                        det = (f"🎯 전체 상위 {a['implPct']}%   ·   " if a.get("implPct") is not None else "") + f"승률 {d['wr']}%(동티어 {d.get('wrAvg','—')}%)"
                        if d.get("solo") is not None: det += f"   ·   🏅솔랭 {d['solo']}점" + (f"({d['soloWR']}%)" if d.get('soloWR') is not None else "") + f"(동티어 {d.get('soloAvg','—')})"
                        if d.get("ai") is not None: det += f"   ·   AI {d['ai']}(동티어 {d.get('aiAvg','—')})"
                        if d.get("mvp") is not None: det += f"   ·   MVP율 {d['mvp']}%(동티어 {d.get('mvpAvg','—')}%)"
                        if d.get("troll") is not None: det += f"   ·   역적율 {d['troll']}%(동티어 {d.get('trollAvg','—')}%)"
                        if d.get("ace") is not None: det += f"   ·   ACE율 {d['ace']}%(패배중)"
                    else:
                        det = f"{a['games']}판 — 평가엔 10판 이상 필요"
                    tk.Label(row, text=det, bg=theme.BG_CARD, fg=theme.TEXT_SUB, font=UF(10), anchor="w").pack(side="left", padx=8)
        except Exception as e:
            for w in self.inner.winfo_children(): w.destroy()
            tk.Label(self.inner, text=f"표시 중 오류 — 잠시 후 🔄 갱신을 눌러주세요.\n({e})", bg=theme.BG, fg=theme.TEXT_SUB, font=UF(11)).pack(pady=40)

class PatchNoteWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("패치노트")
        self.geometry("600x450")
        self.configure(bg=theme.BG)
        self.attributes("-topmost", True)
        self.create_widgets()
        theme.apply_dark_titlebar(self)

    def create_widgets(self):
        tk.Label(self, text="📜 스쿼드해체분석기 버전별 업데이트 기록", bg=theme.BG_BAR, fg=theme.GOLD, font=UF(16, "bold"), pady=theme.SP_3).pack(fill="x")
        txt = scrolledtext.ScrolledText(self, fg=theme.TEXT, font=UF(11), padx=theme.SP_3, pady=theme.SP_3,
                                        **theme.hairline(theme.BG_CARD, focus=theme.LINE))
        txt.pack(fill="both", expand=True, padx=theme.SP_4, pady=theme.SP_2)
        
        notes = [
            "[V81.97] 작업표시줄 제목에 버전 표기 복원",
            "- (수정) 작업표시줄/창 제목에 현재 버전([v81.97])을 다시 표시합니다. 내가 켠 게 몇 버전인지 바로 확인돼요. (예전의 'AI 밸런스 패치 및 안정화' 문구는 계속 제외)",
            "",
            "[V81.96] (내부) 시트 장기 안정화 준비 — 사전집계 자동 갱신",
            "- (내부) 시트가 커져도 느려지지 않도록, 호스트 PC가 20분마다 전적을 '요약 표(STAT_CHAMP/STAT_PLAYER)'로 미리 계산해 둡니다. 지금은 요약 표를 만들어두기만 하고(화면 동작 변화 없음), 다음 업데이트부터 대기실·웹이 이 요약을 읽어 빨라집니다.",
            "",
            "[V81.95] 밴픽 화면 시인성 개선 — 불필요한 텍스트 대청소",
            "- (개선) 밴픽 화면을 초상화 위주로 깔끔하게 정리했어요. ①모스트=많이 한 순서로 초상화 5개(판수 텍스트 제거) ②고승률픽(60%↑)=초상화만(승률·판수 제거) ③진영승률·약점발견 문구 제거(→'○○ 밴 당할 시 승률 N% 하락'만) ④10밴 현황 챔피언 이름 텍스트 제거(아이콘만) ⑤작업표시줄 제목 간소화 ⑥하단 시너지/역시너지/상성 조건표기 제거 및 내용 간결화.",
            "",
            "[V81.94] '내 꾸미기' 적용 안 되던 문제 수정",
            "- (수정) '🎨 내 꾸미기'를 눌러도 T1이 안 뜨던 문제를 고쳤어요. 내 칸을 찾는 방식이 대기실 상황에 따라 안 맞던 걸 이름 기준으로 바꿨고, 버튼을 누르면 바로 반영되도록 했습니다.",
            "",
            "[V81.93] 🎨 '내 꾸미기'(시험) — 내 칸에 T1 테마",
            "- (신규) 상단 '🎨 내 꾸미기' 버튼으로 내 칸(밴픽 화면)에 T1 엠블럼+테두리를 입혀볼 수 있어요. 버튼을 누를 때마다 없음→레드→골드→블랙으로 바뀝니다. 지금은 시험 기능이라 '내 화면·내 칸'에만 보이고(공유 안 됨), 설정은 저장됩니다. 대기실/밴픽 화면에서 내 칸에 반영돼요.",
            "",
            "[V81.92] 긴급 롤백 — 대기실 감지 문제 수정",
            "- (수정) v81.91에서 대기실 반영 속도를 최적화하려다 일부 상황에서 대기실 인원 감지가 안 되던 문제가 있었어요. 안정성을 위해 해당 최적화를 되돌렸습니다. 대기실 감지가 정상 동작합니다. (속도 최적화는 안전하게 재작업 후 다시 적용 예정)",
            "",
            "[V81.90] 관전→참가 늦은 합류자 PUUID 누락 방지",
            "- (수정) 밴픽(챔프선택) 때 관전이었다가 게임 시작 직전 참가한 인원은 PUUID가 시트에 빈칸으로 기록되던 문제를 보완했어요. 이제 PUUID를 못 잡으면 그 사람의 과거 시트 기록(소환사명 기준)에서 PUUID를 찾아 채웁니다. 전적 통계가 더 정확하게 합쳐집니다.",
            "",
            "[V81.89] 내부티어 평가 — '적절' 판정 폭 완화(±0.5티어)",
            "- (조정) 클랜 전체 재배치 결과가 현재 티어와 ±1등급(약 0.5티어) 이내면 '적절'로 봅니다. 2등급 이상 벌어질 때만 저평가/고평가로 표시해, 애매한 차이로 과하게 등락 후보가 뜨던 걸 줄였어요. (웹과 동일)",
            "",
            "[V81.88] 내부티어 평가로직 개편 — 클랜 전체 기준",
            "- (변경) 내부티어 고평가/저평가 판정을 '같은 티어끼리 비교'에서 '클랜원 전체를 종합실력 순으로 세운 뒤 실제 티어 분포와 같은 칸 수에 재배치'하는 방식으로 바꿨습니다. 재배치된 추정 티어가 현재 티어보다 위면 저평가(승격 후보), 아래면 고평가, 같으면 적절입니다.",
            "- (표기) 각 클랜원 줄에 '🎯 전체 상위 X%'(클랜 전체 종합실력 순위)를 함께 표시합니다. 표기 라벨(고평가/저평가/적절)은 그대로라 한눈에 보기 편합니다. 스쿼드.gg 웹과 완전히 동일한 로직입니다.",
            "",
            "[V81.2] 칼바람 평가 공정화 (포지션 보정 제거 & 역적 지정 수정)",
            "- (수정) 칼바람에서 역적이 지정되지 않고 MVP만 찍히던 문제 해결. 역적 후보(최저점)의 식별자가 시트와 매칭되지 않아 누락되던 것을, 시트와 매칭되는 최저점 인원으로 정확히 지정하도록 보강했습니다.",
            "- (개선) 칼바람은 포지션이 없으므로 포지션별 데스 페널티 보정을 빼고 5명 전원을 동일 조건으로 평가합니다. (협곡은 기존대로 포지션 보정 유지)",
            "",
            "[V81.1] 칼바람 MVP/역적 기록 수정 & 닉변 통합 보강",
            "- (수정) 칼바람(증내전) 게임의 MVP/역적이 시트에 제대로 기록되지 않던 문제를 해결했습니다. 게임 종료 후 로비로 돌아갈 때 칼바람 판정이 풀려 협곡 시트에 잘못 기록을 시도하던 버그를 바로잡아, 이제 항상 올바른 시트(칼바람=KIWI)에 MVP/역적이 남습니다.",
            "- (개선) 닉네임을 바꾼 클랜원도 PUUID로 전적이 자동 통합되며(명예의전당·랭킹·내부티어평가 공통), 새 닉이 티어표에 없어도 과거 닉으로 내부티어를 자동 복원합니다. (스쿼드.gg 웹과 동일 로직)",
            "",
            "[V81.0] 내부티어 평가 신설 & 스쿼드.gg 연동",
            "- (신규) 상단 '🎖 내부티어 평가' 버튼 추가! 같은 내부티어 인원들의 평균(승률·MVP율·역적율)과 대조해 각 클랜원을 고평가/적절/저평가로 판정합니다. (개인 승률만 보던 방식보다 신뢰도 향상)",
            "- (신규) 스쿼드.gg 웹사이트가 GitHub Pages로 이전되어 더 안정적으로 열립니다. '🌐 스쿼드.gg' 버튼이 새 주소로 연결됩니다.",
            "- (개선) 웹/앱 내부티어 데이터·평가기준을 동일하게 동기화했습니다.",
            "",
            "[V80.9] AI 평가 기준 개선 & 롤 버전 텍스트 오류 해결",
            "- (개선) 원딜의 데스 페널티를 완화(-4.0 -> -3.0점)하여 불합리한 역적 지목 빈도를 낮췄습니다.",
            "- (개선) 유틸형 서포터의 힐/보호막(방어막) 제공량을 MVP 점수(가성비 딜과 동급 가중치)에 반영하여 서포터의 기여도를 공정하게 평가합니다.",
            "- (수정) 구글 시트의 자동 숫자/날짜 변환 버그를 막기 위해 패치 버전을 텍스트 형식(예: v15.4)으로 강제 고정하여 오기록 현상(26.13 등)을 완벽히 해결했습니다.",
            "",
            "[V80.8] 대기실 튕김 시 결과 누락 방어 및 전수조사 패치",
            "- 이제 통계창을 안 보고 로비로 튕기거나 '건너뛰기'를 눌러도 프로그램이 백그라운드에서 전적을 긁어와 결과를 기록합니다.",
            "- 게임 종료 시 내 기록뿐만 아니라, 중복 도배된 모든 대기줄을 전수 조사하여 한 번에 치유/업데이트 합니다.",
        ]
        
        for line in notes:
            if line.startswith("["): txt.insert(tk.END, line + "\n", "title")
            else: txt.insert(tk.END, line + "\n\n" + "-"*50 + "\n\n")
        
        txt.tag_config("title", foreground=theme.TEAM_BLUE_FG, font=UF(12, "bold"))
        txt.configure(state="disabled")

class ClanSettingsWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("환경 설정")
        self.geometry(f"{self.SET_W}x760")   # [2026-12-16] 2열 카드 — 실제 높이는 _fit_to_content 가 내용에 맞춘다
        self.configure(bg=theme.BG)
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.create_widgets()
        self._fit_to_content()
        theme.apply_dark_titlebar(self)   # 상단 흰 제목표시줄 → 다크 캡션

    # 🖥 [2026-12-16 사장님 지시 '환경설정 팝업 내용 가로 두 줄로 이쁘게 정리, 설명도 간결하게']
    #   세로 한 줄로 길게 늘어선 옵션을 '구역 제목 + 2열 카드'로 바꿨다. 기능·저장(apply_settings)은 그대로.
    #   카드 전체를 눌러도 체크가 바뀐다. 설명 줄바꿈 폭은 카드 실제 폭을 따라간다(배율·창 크기와 무관).
    SET_W = 940          # 창 너비(px) — DPI 100% 고정(v84.25) 기준
    SET_COLS = 2

    def _section(self, parent, title):
        hdr = tk.Frame(parent, bg=theme.BG); hdr.pack(fill="x", pady=(theme.SP_2, 2))
        tk.Label(hdr, text=title, bg=theme.BG, fg=theme.GOLD, font=UF(11, "bold")).pack(side="left")
        tk.Frame(hdr, bg=theme.LINE, height=1).pack(side="left", fill="x", expand=True, padx=(theme.SP_2, 0), pady=(3, 0))
        grid = tk.Frame(parent, bg=theme.BG); grid.pack(fill="x")
        for c in range(self.SET_COLS):
            grid.columnconfigure(c, weight=1, uniform="setcol")
        self._cells[grid] = 0
        return grid

    def _card(self, grid, title, desc="", var=None, span=1):
        """카드 한 칸. var(BooleanVar)를 주면 오른쪽에 체크박스 + 카드 어디를 눌러도 토글.
           돌려주는 (card, right, body): right = 제목 줄 오른쪽 칸, body = 설명 아래 추가 위젯 자리."""
        i = self._cells.get(grid, 0)
        if span > 1 and i % self.SET_COLS:
            i += self.SET_COLS - (i % self.SET_COLS)        # 넓은 카드는 새 줄에서 시작
        r, c = divmod(i, self.SET_COLS)
        self._cells[grid] = i + span
        card = tk.Frame(grid, bg=theme.BG_CARD, highlightthickness=1, highlightbackground=theme.LINE,
                        padx=theme.SP_3, pady=6)
        card.grid(row=r, column=c, columnspan=span, sticky="nsew", padx=theme.SP_1, pady=3)
        card.columnconfigure(0, weight=1)
        ttl = tk.Label(card, text=title, bg=theme.BG_CARD, fg=theme.TEXT, font=UF(11, "bold"), anchor="w", justify="left")
        ttl.grid(row=0, column=0, sticky="w")
        right = tk.Frame(card, bg=theme.BG_CARD); right.grid(row=0, column=1, rowspan=2, sticky="ne", padx=(theme.SP_2, 0))
        labels = [ttl]
        if desc:
            d = tk.Label(card, text=desc, bg=theme.BG_CARD, fg=theme.TEXT_SUB, font=UF(10), anchor="w", justify="left", wraplength=360)
            d.grid(row=1, column=0, sticky="w", pady=(2, 0))
            labels.append(d)
        body = tk.Frame(card, bg=theme.BG_CARD); body.grid(row=2, column=0, columnspan=2, sticky="ew")

        def _wrap(e, _ls=labels, _r=right):
            w = max(160, e.width - 2 * theme.SP_3 - _r.winfo_reqwidth() - theme.SP_2 - 4)
            for _l in _ls: _l.configure(wraplength=w)
        card.bind("<Configure>", _wrap, add="+")

        if var is not None:
            ttk.Checkbutton(right, variable=var, style="TCheckbutton").pack(side="right")
            def _toggle(_e=None, _v=var): _v.set(not _v.get())
            for w in [card] + labels:
                w.configure(cursor="hand2")
                w.bind("<Button-1>", _toggle)
        return card, right, body

    def _radios(self, parent, var, items, per_row=4):
        rf = tk.Frame(parent, bg=theme.BG_CARD); rf.pack(fill="x", pady=(theme.SP_1, 0))
        for n, (_lbl, _val) in enumerate(items):
            tk.Radiobutton(rf, text=_lbl, variable=var, value=_val,
                           bg=theme.BG_CARD, fg=theme.TEXT, selectcolor=theme.BG_BAR,
                           activebackground=theme.BG_CARD, activeforeground=theme.TEXT,
                           highlightthickness=0, bd=0, font=UF(10)).grid(row=n // per_row, column=n % per_row, sticky="w", padx=(0, theme.SP_3))
        return rf

    def create_widgets(self):
        self._cells = {}
        top_bar = tk.Frame(self, bg=theme.BG_BAR, height=55)
        top_bar.pack(fill="x", side="top")
        tk.Label(top_bar, text="⚙ 환경 설정 (SETTINGS)", bg=theme.BG_BAR, fg=theme.GOLD, font=UF(14, "bold")).pack(side="left", padx=theme.SP_4, pady=theme.SP_3)

        # 🐞 [2026-08-12 사장님 제보 '체크를 꺼도 다시 켜져 있다'] 원인은 저장이 아니라 배치였다.
        #   Tk packer 는 순서대로 요청 크기를 나눠 준다. 본문(body_frame)이 먼저 packed 되고 옵션이
        #   늘어 요청 높이가 창을 넘기면, 뒤에 packed 되는 저장 버튼 줄에 남는 공간이 0이 되어
        #   '설정 및 저장' 버튼이 화면 밖으로 밀려난다 → 사장님은 X 로 닫을 수밖에 없고 저장이 안 된다.
        #   ① 저장 줄을 본문보다 먼저 pack 해 항상 자리를 확보하고
        #   ② 본문을 스크롤 가능하게 만들어, 앞으로 옵션이 더 늘어도 같은 사고가 안 나게 한다.
        bot_bar = tk.Frame(self, bg=theme.BG, height=56); bot_bar.pack(fill="x", side="bottom")
        bot_bar.pack_propagate(False)
        theme.make_button(bot_bar, "설정 및 저장", "primary", width=20, pady=theme.SP_1,
                          command=self.apply_settings).pack(pady=theme.SP_3)
        # 🖥 [2026-09-28 사장님 지시] 만든 사람 표시 — "시스템은 알아도 누가 만든 건지 모르는 경우가 많다"
        _cred = tk.Label(self, text=f"만든 사람: 클랜원 맛동산장인 유미  ·  전적·다운로드 {SITE_SHORT}", bg=theme.BG, fg=theme.TEXT_SUB,
                         font=UF(9), cursor="hand2")
        _cred.pack(side="bottom", fill="x", pady=(2, 0))
        _cred.bind("<Button-1>", lambda e: webbrowser.open(SITE_URL))

        _scroll_wrap = tk.Frame(self, bg=theme.BG); _scroll_wrap.pack(fill="both", expand=True)
        _cv = tk.Canvas(_scroll_wrap, bg=theme.BG, highlightthickness=0, bd=0)
        _sb = ttk.Scrollbar(_scroll_wrap, orient="vertical", command=_cv.yview)
        _cv.configure(yscrollcommand=_sb.set)
        _sb.pack(side="right", fill="y"); _cv.pack(side="left", fill="both", expand=True)
        self._set_cv, self._set_sb = _cv, _sb
        body_frame = tk.Frame(_cv, bg=theme.BG)
        self._set_body = body_frame
        _bw = _cv.create_window(0, 0, window=body_frame, anchor="nw")
        body_frame.bind("<Configure>", lambda e: _cv.configure(scrollregion=_cv.bbox("all")))
        _cv.bind("<Configure>", lambda e: _cv.itemconfigure(_bw, width=e.width))
        self.bind("<MouseWheel>", lambda e: _cv.yview_scroll(int(-e.delta / 120), "units"))
        body_frame.configure(padx=theme.SP_4, pady=theme.SP_2)

        # 🎨 ttk 위젯(체크박스·콤보)을 다크 테마로 — 스타일 함수는 theme.py 한 곳에 있다
        theme.apply_ttk_theme(self, font=UF(10))

        self.var_startup = tk.BooleanVar(value=APP_CONFIG.get("windows_startup", True))
        self.var_lol_auto = tk.BooleanVar(value=APP_CONFIG.get("lol_auto_show", True))
        self.var_tray = tk.BooleanVar(value=APP_CONFIG.get("minimize_to_tray", False))
        self.var_posview = tk.BooleanVar(value=APP_CONFIG.get("pos_view_default", True))   # [v82.37]
        self.var_syn = tk.BooleanVar(value=APP_CONFIG.get("show_synergy", True))   # 🧩 우측 시너지 3칸
        self.var_lps = tk.BooleanVar(value=APP_CONFIG.get("show_lolps_card", True))   # 🖥 [v83.94] lol.ps 템트리 카드
        self.var_lb = tk.BooleanVar(value=APP_CONFIG.get("lobby_balance", True))   # ⚖️ [P-12] 대기실 전력차 한 줄
        self.var_itt = tk.BooleanVar(value=APP_CONFIG.get("ingame_tts_briefing", True))   # 🎙 인게임 AI 브리핑
        self.var_bvol = tk.IntVar(value=_voice_vol("brief_volume"))   # 🔊 [v84.17] 브리핑 볼륨
        self.var_svol = tk.IntVar(value=_voice_vol("spell_volume"))   # 🔊 [v84.17] 스펠체크 볼륨
        self.var_lf = tk.BooleanVar(value=APP_CONFIG.get("lobby_fun", True))   # 🎲 [2026-10-19] 안내 뒤에 클랜 정보 한 줄 랜덤
        self.var_li = tk.BooleanVar(value=APP_CONFIG.get("lobby_intro", True))   # 💬 [2026-10-17 사장님 지시] 로비 채팅 안내 멘트(스쿼드해체분석기 사용중) 켜기/끄기
        self.var_pack = tk.StringVar(value=_voice_pack_key())   # 🎙 [v84.00/v84.03] 보이스 팩(기본=하윤)
        try:
            _me_nm = (MY_RIOT_NAME[0] or "").split("#")[0].replace(" ", "").lower()
            _is_owner = _me_nm in {o.lower() for o in _SPELL_OWNERS}
        except Exception:
            _is_owner = False

        # ── 실행·창 ─────────────────────────────────────────────
        g = self._section(body_frame, "실행 · 창")
        _c, _r, _b = self._card(g, "부팅 시 숨김 자동 실행", "백그라운드에서 조용히 대기합니다.", self.var_startup)
        # 🔎 [2026-08-12] 체크박스는 '내 의도'일 뿐이고 실제로 등록됐는지는 별개다 — 진짜 상태를 그대로 보여준다
        _reg = startup_registered()
        _same = (_reg == startup_cmdline())
        tk.Label(_b,
                 text=("✅ 현재 등록됨" if _same else (f"⚠️ 등록값이 지금 실행 파일과 다릅니다 — {_reg}" if _reg else "⛔ 현재 등록 안 됨")),
                 bg=theme.BG_CARD, fg=(theme.SUCCESS if _same else (theme.WARN if _reg else theme.LOSE)),
                 font=UF(9), wraplength=380, justify="left").pack(anchor="w", pady=(2, 0))
        self._card(g, "롤 켜지면 자동으로 띄우기", "숨어 있는 분석기를 화면에 띄웁니다. 부팅 자동 실행과 함께 켜 주세요.", self.var_lol_auto)
        self._card(g, "닫기(X) 시 트레이로", "끄면 X로 완전히 종료합니다. (재시작 후 적용)", self.var_tray)
        # 🖥 [v82.17] 창 크기 프리셋 — 선택 즉시(저장 시) 적용, 재시작 후에도 유지
        _cur_key = APP_CONFIG.get("win_preset", "auto")
        _cur_label = next((lb for k, lb in WIN_PRESET_CHOICES if k == _cur_key), WIN_PRESET_CHOICES[0][1])
        self.var_preset = tk.StringVar(value=_cur_label)
        _c, _r, _b = self._card(g, "창 크기", "다음 실행에도 유지됩니다.")
        ttk.Combobox(_r, textvariable=self.var_preset, state="readonly", width=14,
                     values=[lb for _k, lb in WIN_PRESET_CHOICES], font=UF(10)).pack(side="right")

        # ── 화면 표시 ───────────────────────────────────────────
        g = self._section(body_frame, "화면 표시")
        # 🧩 [2026-08-12 사장님 지시] 우측 시너지 3칸 접기 — 끄면 두 팀 칸이 그만큼 넓어진다
        self._card(g, "우측 시너지 3칸", "끄면 그 열이 빠지고 팀 칸이 넓어집니다.", self.var_syn)
        # 🖥 [v83.94 사장님 지시 "챔피언선택하고나면 lol.ps템트리 오버레이 뜨는거 끌수있는 설정옵션 추가"]
        #   끄면 챔피언을 골라도 템트리 카드가 뜨지 않고, 떠 있던 카드도 즉시 내린다(기본 켬 = 기존 동작).
        self._card(g, "lol.ps 템트리 카드", "챔피언이 정해지면 코어템·룬·스펠 카드를 띄웁니다.", self.var_lps)
        # 🎯 [v82.37] 대기실 모스트 표시 기본값 — 켜면 '현재포지션', 끄면 '전체라인'으로 시작
        self._card(g, "대기실 모스트: 현재 포지션 기준", "끄면 전체 라인 기준으로 보여 줍니다.", self.var_posview)
        # ⚖️ [P-12] 대기실 전력차 한 줄 — 끄기(기본 켬)
        self._card(g, "대기실 전력차 한 줄", "10명이 차면 양 팀 예상 승률을 보여 줍니다.", self.var_lb)

        # ── 로비 · 밴픽 ─────────────────────────────────────────
        g = self._section(body_frame, "로비 · 밴픽")
        # 💬 [2026-10-17 사장님 지시 "해체분석기 로비에서 사용중 안내 멘트 채팅 쳐지는 거 off 할 수 있는 설정 옵션"] 로비 안내 채팅 — 끄기(기본 켬)
        self._card(g, "분석기 사용중 안내 보내기", "방마다 한 번 로비 채팅에 소개 한 줄을 올립니다.", self.var_li)
        # 🎲 [2026-10-19 사장님 지시] 로비 안내에 간단한 클랜 정보(지난주 소식·기록·팁·방 맞춤) 한 줄 랜덤 — 끄기(기본 켬)
        self._card(g, "안내 뒤에 클랜 정보 한 줄", "지난주 소식·기록·팁 중 하나를 랜덤으로 붙입니다.", self.var_lf)

        # 🧠 [v82.33] 스해분PRO 구독 토큰 — 호스트(키 보유)는 비워도 됨. 구독자는 디스코드 /구독 토큰 붙여넣기.
        _c, _r, _b = self._card(g, "🧠 스해분PRO 구독 토큰", "디스코드 /구독 토큰을 넣으면 내 밴·픽 차례에 AI 추천이 뜹니다.", span=2)
        self.var_coach = tk.StringVar(value=APP_CONFIG.get("coach_token", ""))
        tk.Entry(_r, textvariable=self.var_coach, font=UF(10, family="Consolas"), width=44,
                 bg=theme.BG_RAISED, fg=theme.TEXT, insertbackground=theme.TEXT, relief="flat").pack(side="right", pady=(theme.SP_1, 0), ipady=3)

        # ── 음성 ───────────────────────────────────────────────
        # 🎙 [2026-12-16 사장님 지시 '보이스 관련 설정은 합칠 건 합치고, 음성은 기본(하윤)/아리/Heeッ/겨울 4개만']
        #   예전 칸: 브리핑을 보이스 팩으로(끄면 뉴럴 TTS) · 보이스 팩 · 브리핑 볼륨 · 스펠 타이머 음성(6택) · 스펠 볼륨
        #   → 'AI 브리핑 켜기' + '보이스 팩(4택) · 볼륨' 두 카드. 스펠 안내는 늘 보이스 팩을 따른다(저장 시 'ari' = 따름).
        g = self._section(body_frame, "음성")
        # 🎙 [2026-11-27] 인게임 AI 브리핑 — 게임 시작 시 예상 승률·연승·라인꼬임을 음성으로(판당 1회)
        self._card(g, "인게임 AI 브리핑", "게임 시작 때 예상 승률·연승·라인 꼬임을 읽어 줍니다.", self.var_itt)
        # 🎙 [v84.00] 보이스 팩 — 인게임 브리핑 42종 + 스펠 안내를 같은 목소리로. 모든 사용자에게 노출.
        _c, _r, _b = self._card(g, "보이스 팩", "브리핑과 스펠 안내를 이 목소리로 읽습니다.")
        self._radios(_b, self.var_pack, (("기본(하윤)", "default"), ("아리", "ari"), ("Heeッ", "hee"), ("겨울", "winter")))
        # 🔊 [v84.17] 볼륨(▶ = 고른 보이스 팩으로 미리듣기 · 0 = 음소거)
        _voice_vol_row(_b, "🔊 브리핑", self.var_bvol, lambda v, _self=self: _brief_preview(v, _self.var_pack.get()),
                       bg=theme.BG_CARD, length=150, title_w=9)
        # 🔊 스펠체크 볼륨 — 스펠 타이머를 쓰는 전용 계정에서만(목소리는 위 보이스 팩)
        if _is_owner:
            def _spell_prev(v, _self=self):
                _old = (APP_CONFIG.get("spell_voice_pack", "ari"), APP_CONFIG.get("voice_pack", "default"))
                try:
                    APP_CONFIG["spell_voice_pack"] = "ari"
                    APP_CONFIG["voice_pack"] = _self.var_pack.get() or _old[1]
                    _spell_say("탑", "noflash", v)
                finally:
                    APP_CONFIG["spell_voice_pack"], APP_CONFIG["voice_pack"] = _old
            _voice_vol_row(_b, "🔊 스펠", self.var_svol, _spell_prev, bg=theme.BG_CARD, length=150, title_w=9)

    def _fit_to_content(self):
        """내용 높이에 맞춰 창 크기를 정하고 화면 가운데에 둔다. 화면보다 길면 스크롤, 아니면 스크롤바를 숨긴다."""
        try:
            self.update_idletasks()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            w = min(self.SET_W, int(sw * 0.95))
            self.geometry(f"{w}x600")
            self.update_idletasks(); self.update_idletasks()   # 카드 폭이 정해진 뒤 설명 줄바꿈이 다시 계산된다
            chrome = self.winfo_reqheight() - self._set_cv.winfo_reqheight()
            need = self._set_body.winfo_reqheight() + max(0, chrome)
            h = min(need, int(sh * 0.9))
            if need <= h:
                self._set_sb.pack_forget()
            self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 20)}")
        except Exception:
            pass


    def apply_settings(self):
        val_start = self.var_startup.get()
        val_auto = self.var_lol_auto.get()
        val_tray = self.var_tray.get()
        _tray_changed = (bool(APP_CONFIG.get("minimize_to_tray", False)) != bool(val_tray))
        APP_CONFIG["windows_startup"] = val_start
        APP_CONFIG["lol_auto_show"] = val_auto
        APP_CONFIG["minimize_to_tray"] = val_tray
        # 🖥 [v82.17] 창 크기 프리셋 저장 + 즉시 적용
        _sel_label = self.var_preset.get()
        _sel_key = next((k for k, lb in WIN_PRESET_CHOICES if lb == _sel_label), "auto")
        APP_CONFIG["win_preset"] = _sel_key
        APP_CONFIG["coach_token"] = self.var_coach.get().strip()   # 🧠 [v82.33] 구독 토큰
        # 🎯 [v82.37] 모스트 표시 기본값 — 저장 즉시 화면·버튼에 반영(재시작 기다릴 필요 없게)
        _pv = bool(self.var_posview.get())
        APP_CONFIG["pos_view_default"] = _pv
        APP_CONFIG["show_synergy"] = bool(self.var_syn.get())   # 🧩 우측 시너지 3칸
        APP_CONFIG["show_lolps_card"] = bool(self.var_lps.get())   # 🖥 [v83.94] lol.ps 템트리 카드 표시
        APP_CONFIG["lobby_balance"] = bool(self.var_lb.get())   # ⚖️ [P-12] 대기실 전력차 한 줄
        APP_CONFIG["lobby_fun"] = bool(self.var_lf.get())   # 🎲 로비 안내 뒤 클랜 정보 한 줄
        APP_CONFIG["ingame_tts_briefing"] = bool(self.var_itt.get())   # 🎙 인게임 AI 브리핑(루프가 매번 읽는다)
        APP_CONFIG["ingame_brief_ari"] = True   # 🎙 [2026-12-16] 브리핑은 늘 보이스 팩 목소리(뉴럴 TTS 전환 칸 제거)
        APP_CONFIG["lobby_intro"] = bool(self.var_li.get())   # 💬 로비 안내 채팅 — 저장 즉시 반영(루프가 매번 이 값을 읽는다)
        try:
            if _SYNERGY_SYNC[0]: _SYNERGY_SYNC[0](APP_CONFIG["show_synergy"])   # 재시작 없이 즉시 반영
        except Exception: pass
        try:   # 🖥 [v83.94] lol.ps 카드 — 저장 즉시 적용(OFF 면 떠 있는 카드도 바로 내린다)
            if lolps_build is not None:
                lolps_build.set_enabled(APP_CONFIG["show_lolps_card"])
        except Exception: pass
        try:
            with gui_lock: gui_data["pos_view_mode"] = _pv
            _posview_btn_sync(_pv)
        except Exception: pass
        APP_CONFIG.pop("win_last", None)   # [v82.18] 프리셋을 고르면 '마지막 크기 기억'보다 우선 적용되도록 초기화
        _pack_was = _voice_pack_key()      # 🎙 [v84.09] 보이스팩이 실제로 바뀌었는지 비교할 값(바뀔 때만 시트 갱신)
        try:
            _root = self.master
            _sw, _sh = _root.winfo_screenwidth(), _root.winfo_screenheight()
            if _sel_key in WIN_PRESETS:
                _pw, _ph = WIN_PRESETS[_sel_key]
                _root.state('normal')
                _root.geometry(f"{min(_pw, int(_sw*0.95))}x{min(_ph, int(_sh*0.95))}")
            elif _sel_key == "max":
                _root.state('zoomed')
            else:   # auto = 화면 맞춤(기존 동작)
                _root.state('normal')
                _root.geometry(f"{min(1560, int(_sw*0.95))}x{min(1150, int(_sh*0.95))}")
                if _sh <= 1080: _root.state('zoomed')
        except Exception: pass
        try: APP_CONFIG["voice_pack"] = self.var_pack.get() or "default"      # 🎙 [v84.03] 보이스 팩(브리핑+스펠)
        except Exception: pass
        APP_CONFIG["spell_voice_pack"] = "ari"   # 🔊 [2026-12-16] 스펠 안내는 늘 보이스 팩을 따른다(따로 고르기 제거)
        try:   # 🔊 [v84.17] 음성 볼륨(재생할 때마다 읽으므로 저장 즉시 적용)
            APP_CONFIG["brief_volume"] = _voice_vol("", self.var_bvol.get())
            APP_CONFIG["spell_volume"] = _voice_vol("", self.var_svol.get())
        except Exception: pass
        save_config(APP_CONFIG)
        try:
            if _voice_pack_key() != _pack_was:
                _push_versions_async(force=True)   # 🎙 [v84.09] 보이스팩이 바뀌면 VERSIONS D열에 바로 반영
        except Exception: pass
        _ok, _detail = toggle_windows_startup(val_start)
        self.destroy()
        if not _ok:
            messagebox.showwarning("자동 실행 등록 실패",
                                   "부팅 시 자동 실행을 " + ("등록" if val_start else "해제") + "하지 못했습니다.\n\n"
                                   + _detail + "\n\n백신·보안 프로그램이 시작프로그램 등록을 막는 경우가 많습니다. "
                                   "예외로 등록하거나, 시작프로그램 폴더에 바로가기를 직접 넣어 주세요.")
        elif val_auto and not val_start:
            messagebox.showinfo("확인해 주세요",
                                "'롤 켜질 때 자동 팝업'만 켜져 있습니다.\n\n"
                                "이 기능은 이미 실행 중인 분석기를 화면에 띄우는 것이라, 분석기가 꺼져 있으면 "
                                "롤을 켜도 아무 일도 일어나지 않습니다.\n"
                                "롤을 켤 때 분석기가 저절로 뜨게 하려면 '부팅 시 자동 실행'도 함께 켜 주세요.")
        if _tray_changed:
            messagebox.showinfo("환경 설정", "트레이 최소화 설정은 프로그램을 재시작하면 적용됩니다.")

class GuideWindow(tk.Toplevel):
    """📖 사용 안내 — [2026-08-12 정리] v81 시절 문구가 그대로 남아 실제와 어긋나 있었다.
       (없어진 '🤖 AI 밸런서' 버튼 안내, 부캐를 시트에 손으로 등록하라는 안내 등)
       지금 실제로 도는 기능만 적는다. 기능이 바뀌면 여기와 웹 소개(analyzer.html)를 같이 고칠 것."""
    def __init__(self, parent):
        super().__init__(parent)
        self.title("사용 안내")
        self.geometry("640x620")
        self.configure(bg=theme.BG)
        self.attributes("-topmost", True)
        self.create_widgets()
        theme.apply_dark_titlebar(self)

    GUIDE = [
        ("자동으로 도는 것", None),
        ("🎖 대기실·밴픽창 정보", "양 팀 10명 칸에 내부티어·내전 전적·모스트 챔피언과 그 포지션 고승률픽이 뜹니다."),
        ("🎯 저격 밴 추천", "상대가 실제로 자주 꺼내고 잘하는 챔피언을 클랜 내전 기록에서 찾아 올립니다. "
                          "승률만이 아니라 그 자리에서 몇 번 꺼냈는지(점유율)까지 봅니다."),
        ("⚔ 시너지·천적 경보", "우측 3칸 — 고승률 시너지 / 같이 서면 지는 역시너지 / 나에게 유독 강한 천적. "
                             "설정에서 끄면 두 팀 칸이 넓어집니다."),
        ("🖥 로딩 화면 오버레이", "로딩 중 10명의 티어·전적을 한 장으로 띄웁니다. 내전에서만 뜨고 솔랭·일반게임엔 안 뜹니다."),
        ("📝 전적 자동 기록", "경기가 끝나면 챔피언·KDA·아이템·룬·CS 까지 구글 시트에 쌓입니다. "
                            "그 판에 한 명만 켜져 있어도 기록됩니다."),
        ("👑 디스코드 결과 리포트", "종료 시 결과·MVP·역적·밴 목록이 디스코드에 자동으로 올라갑니다."),
        ("🔗 닉변·부계 통합", "이름을 바꿔도 PUUID 로 같은 사람으로 묶습니다. 따로 등록하지 않아도 됩니다."),
        ("🚫 노밴 선언 감지", "로비 채팅의 '○○ 노밴' 약속을 읽어 기록하고, 밴 추천에서 뺍니다 — "
                          "그 챔프와 함께 나오면 위협적인 시너지 챔프를 대신 올립니다."),
        ("🔄 자동 업데이트", "새 버전이 나오면 켜져 있는 동안 알아서 받아 교체하고 다시 켭니다."),
        ("직접 누르는 것", None),
        ("🔘 상단 버튼", "화면 위쪽 한 줄 — 팀초대·호출자초대·내전진행·팀뽑선정·모의밴픽·"
                      "SQUAD.GG / 포지션별 전환·후원이 바로 눌립니다. "
                      "설정(옵션)은 팀초대 위 톱니바퀴 아이콘입니다."),
        ("🎲 내전진행", "가위바위보 팀장 선정 → 선/후 → 진영 → 1-2-2-2-1 지명까지 로비 채팅으로 자동 진행합니다. "
                     "카운트는 '3' '2' '1' '가위바위보!'를 한 줄씩 보내고, ㅉㅉㅉㅉ(가위)·ㅁㅁㅁㅁ(바위)·ㅂㅂㅂㅂ(보) 같은 "
                     "초성도 알아봅니다. 방에 11~12명이면 관전자를 체크해 참가 10명을 확정하고, 매 차례 남은 후보 중 "
                     "전투력·팀의 빈 포지션 기준 추천을 ★로 표시합니다. 진행 창의 '게임 방식'에서 형탐·동탐·조율을 고르면 "
                     "#내전기록에 '1팀 형탐 22:50'처럼 함께 적힙니다. 팀뽑이 끝나도 자동으로 올라가지 않고, "
                     "내전진행 창의 [📋 기록 올리기]를 눌러야 #내전기록에 올라갑니다(채팅으로 뽑은 판도 내전진행을 누르면 나옵니다)."),
        ("👑 팀뽑선정", "방에 있는 사람 중 전투력이 가장 비슷한 2인을 팀장으로 뽑습니다(직전 판 팀장은 회피). "
                      "전투력차 1 이내 짝만 추천하고 그 안에서 주포지션이 같은 짝을 우선, 비슷한 짝이 없으면 "
                      "포지션을 보지 않고 전투력이 가장 가까운 두 명을 고릅니다. 결과를 로비 채팅에 바로 알릴 수 있습니다."),
        ("🎯 모스트 표시 전환", "모스트를 '현재 선택한 포지션' 기준으로 볼지 '전체 라인' 기준으로 볼지 바꿉니다."),
        ("🎙 인게임 AI 브리핑", "내전이 시작되면 판마다 한 번, 예상 승률·최근 연승/연패·상대 라인 꼬임·우리 조합 플레이 방향을 "
                            "10~15초 음성으로 읽어 줍니다. 설정에서 끌 수 있고, 인터넷이 없으면 조용히 넘어갑니다."),
        ("⚙ 설정 (팀초대 위 톱니바퀴)", "부팅 시 자동 실행(숨김) · 롤 켜질 때 자동 팝업 · 트레이 최소화 · 시너지 3칸 표시 · "
                  "lol.ps 템트리 카드 표시 · 인게임 AI 브리핑 · 창 크기 · 스해분PRO 구독 토큰. 바꾼 뒤 반드시 [설정 및 저장]을 눌러야 적용됩니다."),
        ("알아두면 좋은 것", None),
        ("🧠 스해분PRO", "밴·픽 차례에 AI 추천을 받는 구독 기능입니다. 구독 안 해도 나머지는 전부 무료입니다."),
        ("🩹 누락된 판", "아무도 분석기를 안 켠 판은 기록이 비어 있습니다. 디스코드 누락경기 채널에 "
                       "deeplol 주소를 올리면 봇이 채워 넣고 판당 포인트도 지급합니다."),
        ("🔐 계정 정보", "아이디·비밀번호는 묻지도, 알 수도 없습니다. 롤 클라이언트가 자기 PC 안에 열어 둔 "
                       "공식 통로로 화면에 이미 보이는 정보만 읽습니다."),
    ]

    def create_widgets(self):
        tk.Label(self, text="📖 스쿼드해체분석기 사용 안내", bg=theme.BG_BAR, fg=theme.GOLD,
                 font=UF(16, "bold"), pady=theme.SP_3).pack(fill="x")
        txt = scrolledtext.ScrolledText(self, fg=theme.TEXT, font=UF(11),
                                        padx=theme.SP_6, pady=theme.SP_4, wrap="word", spacing3=theme.SP_1,
                                        **theme.hairline(theme.BG_CARD, focus=theme.LINE))
        txt.pack(fill="both", expand=True)
        txt.tag_configure("sec", foreground=theme.GOLD, font=UF(11, "bold"),
                          spacing1=14, spacing3=6)
        txt.tag_configure("h", foreground=theme.TEXT, font=UF(11, "bold"), spacing1=8)
        txt.tag_configure("b", foreground=theme.TEXT_SUB, font=UF(10),
                          lmargin1=14, lmargin2=14, spacing3=6)
        for head, body in self.GUIDE:
            if body is None:
                txt.insert(tk.END, f"── {head} ──\n", "sec")
            else:
                txt.insert(tk.END, head + "\n", "h")
                txt.insert(tk.END, body + "\n", "b")
        txt.insert(tk.END, f"\n버전 v{CURRENT_VERSION} · 자세한 소개는 SQUAD.GG 웹의 "
                           "'스쿼드해체분석기' 페이지에서도 볼 수 있어요.\n", "b")
        txt.configure(state="disabled")

class OnlineUsersWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("실시간 접속자")
        self.geometry("450x450")
        self.configure(bg=theme.BG)
        self.attributes("-topmost", True)
        self.create_widgets()
        theme.apply_dark_titlebar(self)

    def create_widgets(self):
        top_bar = tk.Frame(self, bg=theme.BG_BAR, height=50)
        top_bar.pack(fill="x", side="top")
        tk.Label(top_bar, text="👥 실시간 접속자 현황", bg=theme.BG_BAR, fg=theme.SUCCESS, font=UF(14, "bold")).pack(side="left", padx=theme.SP_4, pady=theme.SP_2)
        self.list_box = scrolledtext.ScrolledText(self, fg=theme.TEXT, font=UF(11), padx=theme.SP_3, pady=theme.SP_3,
                                                  **theme.hairline(theme.BG_CARD, focus=theme.LINE))
        self.list_box.pack(fill="both", expand=True, padx=theme.SP_4, pady=theme.SP_4)
        self.list_box.insert(tk.END, "📡 통신 중... 데이터를 불러옵니다.")
        self.list_box.configure(state="disabled")
        threading.Thread(target=self.fetch_users, daemon=True).start()

    def fetch_users(self):
        global global_spreadsheet
        if not global_spreadsheet: self.update_list(["❌ 시트 연결이 되지 않았습니다."]); return
        try:
            on_sheet = global_spreadsheet.worksheet("ONLINE_USERS")
            records = get_sheet_data_cached(on_sheet)
            active_users, current_time = [], int(time.time())
            
            if len(records) > 1:
                headers = records[0]
                time_col = headers.index("마지막접속시간") if "마지막접속시간" in headers else 2
                usage_col = headers.index("누적사용시간(분)") if "누적사용시간(분)" in headers else 3
                
                for row in records[1:]:
                    if len(row) > time_col:
                        try:
                            last_time_str = str(row[time_col])
                            if last_time_str.isdigit():
                                last_t = int(last_time_str)
                            else:
                                last_t = int(time.mktime(time.strptime(last_time_str, "%Y-%m-%d %H:%M:%S")))
                                
                            if current_time - last_t <= 300:
                                min_c = row[usage_col] if len(row) > usage_col else "0"
                                
                                hours = int(min_c) // 60 if str(min_c).isdigit() else 0
                                mins = int(min_c) % 60 if str(min_c).isdigit() else 0
                                time_str = f"{hours}시간 {mins}분" if hours > 0 else f"{mins}분"
                                
                                active_users.append(f"🟢 {row[0]}\n   ↪ 누적 접속: {time_str}")
                        except Exception: pass
            self.update_list(active_users if active_users else ["💤 현재 접속 중인 다른 유저가 없습니다."])
        except Exception: self.update_list(["❌ 접속자 정보를 불러오지 못했습니다."])

    def update_list(self, items):
        self.list_box.configure(state="normal")
        self.list_box.delete("1.0", tk.END)
        for item in items: self.list_box.insert(tk.END, str(item) + "\n\n")
        self.list_box.configure(state="disabled")

if __name__ == "__main__":
    _start_file_log()          # 🗒️ 실행 폴더 analyzer_log.txt 에 기록 남기기(창 모드라 콘솔이 없음)
    _BOOT_T0[0] = time.time()
    print(f"[startup] 실행 인자: {' '.join(sys.argv[1:]) or '(없음)'} PID {os.getpid()}", flush=True)
    # 🔥 단일 인스턴스 잠금 — 중복 실행 차단(실행횟수가 인스턴스마다 중복 누적되던 문제 해결)
    #    [2026-12-16] 이미 떠 있으면 그냥 꺼지지 않고 그 창을 불러오거나, 숨었거나 멈춘 것이면 정리하고 이어받는다
    try:
        _single_instance_acquire()
    except SystemExit:
        raise
    except Exception as _sie:
        print(f"[instance] 단일 실행 확인 오류(계속 진행): {type(_sie).__name__} {_sie}", flush=True)
    # 🩺 시작이 2분 넘게 안 끝나면 그때 모든 스레드 위치를 로그에 남긴다 + 화면 스레드 멈춤 감시
    try:
        import faulthandler
        if _LOG_FH[0] is not None:
            faulthandler.enable(file=_LOG_FH[0], all_threads=True)
            faulthandler.dump_traceback_later(120, repeat=False, file=_LOG_FH[0])
    except Exception: pass
    threading.Thread(target=_ui_watchdog_loop, daemon=True).start()

    if APP_CONFIG.get("windows_startup"):
        # 설치 위치를 옮기거나 재설치하면 등록된 경로가 옛 경로로 남아 조용히 실패한다 — 매 시작 시 맞춘다
        _cur = startup_registered()
        if _cur != startup_cmdline():
            print(f"[startup] 등록값 불일치 — 재등록합니다 (이전: {_cur})", flush=True)
        toggle_windows_startup(True)
    else:
        _cur = startup_registered()
        if _cur: print(f"[startup] 설정은 꺼져 있는데 레지스트리에 남아 있음 — 정리 {_cur}", flush=True); toggle_windows_startup(False)
        
    threading.Thread(target=auto_updater_engine, daemon=True).start()
    threading.Thread(target=announce_patch_if_updated, daemon=True).start()   # 신버전 패치노트 웹훅 알림(호스트 1회)
    threading.Thread(target=solo_rank_engine, daemon=True).start()            # 솔랭 갱신(riot_key 있을 때만, 12h)
    threading.Thread(target=backfill_result_engine, daemon=True).start()      # 🛠️ '결과 대기' 백필(호스트·Match-V5, 15분) [v81.62]
    threading.Thread(target=peak_missing_engine, daemon=True).start()         # 📋 PEAK_SEASONS 누락 알림(호스트·6h) [2026-07-16]

    # 🧠 [v81.75] 스해분PRO 키 인식 여부를 켤 때 1회 알림 — '키 넣었는데 왜 안 뜨지?'를 바로 진단(키 없으면 조용, 타 클랜원 무해)
    def _draft_key_probe():
        time.sleep(6)
        try:
            if load_claude_key():
                with gui_lock:
                    gui_data["draft_advice"] = "✅ 스해분PRO 준비 완료\nAPI 키를 인식했어요. 내 픽 차례에 추천이 뜹니다."
                    gui_data["draft_advice_ts"] = time.time()
                print("[draft] 키 인식됨 — 스해분PRO 활성", flush=True)
            elif _coach_token():   # [v82.33] 구독자 — 토큰 인식
                with gui_lock:
                    gui_data["draft_advice"] = "✅ 스해분PRO 구독 활성\n구독 토큰을 인식했어요. 내 밴/픽 차례에 추천이 뜹니다."
                    gui_data["draft_advice_ts"] = time.time()
                print("[draft] 구독 토큰 인식됨 — 스해분PRO 활성", flush=True)
        except Exception: pass
    threading.Thread(target=_draft_key_probe, daemon=True).start()
    threading.Thread(target=lcu_core_backend_loop, daemon=True).start()
    threading.Thread(target=_lobby_invite_poll_loop, daemon=True).start()     # 🎮 팀초대→롤 로비 자동초대
    threading.Thread(target=_prediction_mirror_loop, daemon=True).start()     # 🎲 승부예측 전적 미러(호스트만 → PREDICTIONS 시트)
    threading.Thread(target=_career_mirror_loop, daemon=True).start()         # 🏆 커리어(우승 기록) 미러(호스트만 → CAREER 시트)
    threading.Thread(target=_version_heartbeat_loop, daemon=True).start()     # 🩺 버전 하트비트(전 인스턴스 → VERSIONS 시트)
    threading.Thread(target=_tier_role_sync_loop, daemon=True).start()        # 🎖 디스코드 티어역할 → CLAN_TIERS 신규 추가(호스트만)
    threading.Thread(target=_position_sync_loop, daemon=True).start()         # 🎯 디스코드 포지션역할 → CLAN_POSITIONS 재작성(호스트만, 1h)
    threading.Thread(target=_departed_sync_loop, daemon=True).start()         # 👥 디스코드 탈퇴자 → DEPARTED 탭(호스트만, 30분)
    threading.Thread(target=_cosmetics_loop, daemon=True).start()             # 🖼️ 상점 장식(모든 PC) → 밴픽 '내 칸' 꾸미기
    threading.Thread(target=_joined_loop, daemon=True).start()                # 🌱 클랜 서버 가입 시각(모든 PC) → 가입 7일 이내 새싹
    threading.Thread(target=_spellcheck_hotkey_loop, daemon=True).start()    # 🕵️ 스펠체크 헬퍼(사장님 계정 전용·비공개)
    threading.Thread(target=_lcu_backfill_loop, daemon=True).start()        # 🕰️ LCU 전적 백필(분석기 없이 치른 커스텀 회수)
    threading.Thread(target=ad_banner_engine, daemon=True).start()
    
    try:
        create_graphic_ui()
    except Exception as _ue:
        # 창을 못 만들고 죽으면 예전엔 아무 표시 없이 사라지거나 프로세스만 남았다 — 기록하고 알리고 확실히 끝낸다
        import traceback
        print(f"[startup] 화면 생성 실패: {type(_ue).__name__} {_ue}\n{traceback.format_exc()}", flush=True)
        try:
            ctypes.windll.user32.MessageBoxW(None, f"스쿼드해체분석기 화면을 여는 중 오류가 났어요.\n\n{type(_ue).__name__}: {_ue}\n\n자세한 기록: {LOG_PATH}",
                                             "스쿼드해체분석기", 0x10)
        except Exception: pass
        try: sys.stdout.flush()
        except Exception: pass
        os._exit(1)
    # 창이 닫혔는데 백그라운드 작업 때문에 프로세스가 남는 일이 없게 확실히 끝낸다
    print("[startup] 화면 종료 — 프로세스 종료", flush=True)
    try: sys.stdout.flush()
    except Exception: pass
    os._exit(0)