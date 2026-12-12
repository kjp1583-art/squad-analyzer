# -*- coding: utf-8 -*-
"""🕒 스펠체크 — 스쿼드해체분석기의 스펠체크 헬퍼만 떼어 낸 단독 프로그램.

상대 점멸을 보고 단축키를 누르면 롤 공식 로컬 API(https://127.0.0.1:2999, 게임 중에만 열림)에서
인게임 시각을 읽어 "가렌 17:00 리신 18:00" 형태로 클립보드에 넣고, 화면 위 오버레이에 포지션별
카운트다운을 띄우며, "탑 노플!" / "탑 플래시 온!" 음성을 낸다.

  F6~F10 (또는 숫자패드 1~5)  = 탑 / 정글 / 미드 / 원딜 / 서폿 점멸 사용(5:00)
  Shift 같이 누르기            = 우주적 통찰 쿨(4:32) — Shift+숫자패드도 된다(아래 numpad_nav)
  F11 (또는 숫자패드 0)        = 남은 타이머 다시 복사 + 숨긴 오버레이 다시 보이기
  오버레이 우클릭으로 숨겨도 F11·숫자패드 0·점멸 단축키·새 판 시작 중 하나면 다시 나온다.

게임에 키 입력을 주입하거나 게임 메모리를 읽지 않는다. 채팅 붙여넣기(Ctrl+V)는 사람이 직접 한다.
분석기(squad_analyzer.py)와 같은 음성 폴더(voice_*/spell, voice)를 그대로 쓴다.

허용 목록: 롤 닉이 허용 목록에 있는 계정만 쓴다(게임에 들어가 단축키를 누를 때 확인).
목록은 저장소 spellcheck-allow 브랜치의 spellcheck_allow.json 한 파일 — 고치면 exe 를 다시 만들지 않아도
다음 실행(또는 10분 안)부터 반영된다. 목록을 못 받아 오면 마지막으로 받은 목록을 쓰고, 그것도 없으면 막는다.
설정은 %APPDATA%/SquadSpellcheck/config.json 에 따로 저장한다(분석기 설정과 섞이지 않는다).

실행:  python desktop/spellcheck.py        빌드:  pyinstaller --clean spellcheck.spec
시험:  python desktop/spellcheck_test.py
"""
import json
import os
import sys
import threading
import time

APP_TITLE = "스펠체크"
FLASH_CD = 300          # 점멸 5:00
COSMIC_CD = 272         # 우주적 통찰 적용 4:32
UP_HOLD = 12            # 쿨 회복 뒤 'UP!' 을 보여 주는 초
POSITIONS = (("TOP", "탑"), ("JUNGLE", "정글"), ("MIDDLE", "미드"),
             ("BOTTOM", "원딜"), ("UTILITY", "서폿"))
POS_KOR = dict(POSITIONS)
POS_FALLBACK = {"TOP": "top", "JUNGLE": "jg", "MIDDLE": "mid", "BOTTOM": "bot", "UTILITY": "sup"}

# 음성 팩: 키 → (보여 줄 이름, [(폴더, 확장자)…] 우선순위). 앞에서 못 찾으면 뒤로, 끝까지 없으면 비프음.
VOICE_PACKS = {
    "ari":     ("아리",      [("voice_ari/spell", ".mp3")]),
    "default": ("하윤",      [("voice_default/spell", ".mp3")]),
    "hee":     ("Heeッ",     [("voice_hee/spell", ".mp3")]),
    "winter":  ("겨울",      [("voice_winter/spell", ".mp3")]),
    "pickle":  ("피클",      [("voice_pickle", ".wav")]),
    "tts":     ("내장 음성", []),
}
VOICE_ORDER = ("ari", "default", "hee", "winter", "pickle", "tts")
_FALLBACK_DIRS = [("voice_ari/spell", ".mp3"), ("voice", ".wav")]

ALLOW_URL = ("https://raw.githubusercontent.com/kjp1583-art/squad-analyzer/"
             "refs/heads/spellcheck-allow/spellcheck_allow.json")
ALLOW_REFRESH = 600     # 허용 목록 다시 받기 간격(초)

DEFAULT_CONFIG = {"voice_pack": "ari", "volume": 100, "ovl_pos": None, "ovl_scale": 1.0}


def log(msg):
    """콘솔 인코딩(cp1252 등)이 한글을 못 받아도, exe(창 모드)라 콘솔이 없어도 죽지 않는 출력."""
    try:
        print(msg, flush=True)
    except Exception:
        try:
            print(str(msg).encode("ascii", "backslashreplace").decode("ascii"), flush=True)
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────
# 순수 로직(플랫폼 무관 — spellcheck_test.py 가 이 부분을 시험한다)
# ─────────────────────────────────────────────────────────────
def mmss(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def clamp_volume(v, default=100):
    try:
        return max(0, min(100, int(round(float(v)))))
    except Exception:
        return default


def voice_dirs(pack):
    """선택한 팩 → 찾을 폴더 순서(선택 팩 → 아리 mp3 → 내장 wav, 중복 제거)."""
    dirs = list(VOICE_PACKS.get(pack, VOICE_PACKS["ari"])[1]) + _FALLBACK_DIRS
    out = []
    for d in dirs:
        if d not in out:
            out.append(d)
    return out


def voice_candidates(pack, pos_kor, kind, bases):
    """재생 후보 파일 경로(존재하는 것만, 우선순위 순). bases = 찾아볼 기준 폴더들(exe 옆, 번들 안)."""
    out = []
    for d, ext in voice_dirs(pack):
        fn = f"{pos_kor}_{kind}{ext}"
        for b in bases:
            p = os.path.join(b, *d.split("/"), fn)
            if os.path.exists(p) and p not in out:
                out.append(p)
    return out


def enemy_champ(playerlist, me, pos_key):
    """라이브 playerlist 에서 내 상대 팀 pos_key 챔피언 → (표시 이름, 영문 키) 또는 (None, None)."""
    try:
        me = str(me or "").strip()
        my_team = next((p.get("team") for p in playerlist or []
                        if str(p.get("riotId") or p.get("summonerName") or "") == me
                        or str(p.get("summonerName") or "") == me), None)
        if not my_team:
            return None, None
        for p in playerlist:
            if p.get("team") != my_team and str(p.get("position") or "").upper() == pos_key:
                name = str(p.get("championName") or "").replace(" ", "") or None
                raw = str(p.get("rawChampionName") or "")
                key = raw.rsplit("_", 1)[-1] if raw.startswith("game_character_displayname_") else None
                return name, (key or None)
    except Exception:
        pass
    return None, None


class SpellTracker:
    """점멸 타이머 상태. 단축키 스레드가 쓰고 GUI 틱이 읽는다 — 모든 접근은 lock 안에서."""

    def __init__(self):
        self.lock = threading.Lock()
        self.timers = {}        # 표시 이름 → 만료 인게임초 (클립보드용)
        self.ovl = {}           # pos_key → {"label", "key", "until"(벽시계), "said_up"}
        self.last_gt = 0
        self.seq = 0            # 단축키로 타이머를 걸 때마다 +1 (숨긴 오버레이를 다시 꺼내는 신호)

    def note_game_time(self, now_gt):
        """인게임 시각이 1분 넘게 뒤로 가면 새 게임 — 이전 판 타이머를 버리고 숨긴 오버레이도 꺼낸다."""
        with self.lock:
            if now_gt < self.last_gt - 60:
                self.timers.clear()
                self.ovl.clear()
                self.seq += 1
            self.last_gt = now_gt

    def reveal(self):
        """숨긴 오버레이를 다시 꺼내라는 신호(GUI 틱이 seq 변화를 보고 보인다)."""
        with self.lock:
            self.seq += 1

    def mark(self, pos_key, label, champ_key, now_gt, cd, wall_now):
        with self.lock:
            self.timers[label] = now_gt + cd
            self.ovl[pos_key] = {"label": label, "key": champ_key, "until": wall_now + cd, "said_up": False}
            self.seq += 1

    def clip_text(self, now_gt):
        """아직 안 지난 타이머를 빨리 끝나는 순으로 "가렌 17:00 리신 18:00". 지난 건 지운다. 없으면 ""."""
        with self.lock:
            for n in [n for n, x in self.timers.items() if x <= now_gt]:
                self.timers.pop(n, None)
            live = sorted(self.timers.items(), key=lambda e: e[1])
        return " ".join(f"{n} {mmss(x)}" for n, x in live)

    def rows(self, wall_now):
        """오버레이 5줄 상태. 반환: [(pos_key, 한글, state, label, champ_key, left)], 새로 'UP' 된 포지션 목록.
           state = idle(—) / run(카운트다운) / up(쿨 회복 직후 UP_HOLD 초)."""
        out, became_up = [], []
        with self.lock:
            for pk, kor in POSITIONS:
                t = self.ovl.get(pk)
                if not t:
                    out.append((pk, kor, "idle", "", None, 0)); continue
                left = int(t["until"] - wall_now)
                if left > 0:
                    out.append((pk, kor, "run", t["label"], t.get("key"), left))
                elif left > -UP_HOLD:
                    if not t.get("said_up"):
                        t["said_up"] = True
                        became_up.append(kor)
                    out.append((pk, kor, "up", t["label"], t.get("key"), left))
                else:
                    self.ovl.pop(pk, None)
                    out.append((pk, kor, "idle", "", None, 0))
        return out, became_up


def config_path():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "SquadSpellcheck", "config.json")


def load_config(path=None):
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(path or config_path(), encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            cfg.update({k: raw[k] for k in DEFAULT_CONFIG if k in raw})
    except Exception:
        pass
    if cfg.get("voice_pack") not in VOICE_PACKS:
        cfg["voice_pack"] = "ari"
    cfg["volume"] = clamp_volume(cfg.get("volume"))
    try:
        cfg["ovl_scale"] = min(2.2, max(0.6, float(cfg.get("ovl_scale") or 1.0)))
    except Exception:
        cfg["ovl_scale"] = 1.0
    return cfg


def save_config(cfg, path=None):
    path = path or config_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        return True
    except Exception as e:
        log(f"[spell] 설정 저장 실패(무시): {e}")
        return False


# ─────────────────────────────────────────────────────────────
# 허용 목록 — 넷푸네푸님이 허용한 클랜원(롤 닉)만 쓴다
# ─────────────────────────────────────────────────────────────
def norm_name(s):
    """롤 닉 비교용: '#태그' 떼고, 공백 없애고, 소문자."""
    return str(s or "").split("#", 1)[0].replace(" ", "").strip().lower()


def parse_allow(raw):
    """JSON 문자열/객체 → 정규화한 닉 집합. 형식이 틀리면 None."""
    try:
        d = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
        names = d.get("allow") if isinstance(d, dict) else None
        if not isinstance(names, list):
            return None
        return {n for n in (norm_name(x) for x in names if isinstance(x, str)) if n}
    except Exception:
        return None


def allow_cache_path():
    return os.path.join(os.path.dirname(config_path()), "allow_cache.json")


class Allowlist:
    """허용 목록. fetch() 는 원문 JSON 을 돌려주거나 실패 시 예외/None."""

    def __init__(self, fetch=None, cache_path=None):
        self.fetch = fetch or self._http
        self.cache_path = cache_path or allow_cache_path()
        self.names, self.source, self.at = None, "", 0.0
        self.lock = threading.Lock()
        self._busy = False

    @staticmethod
    def _http():
        import requests
        r = requests.get(ALLOW_URL, timeout=6, headers={"Cache-Control": "no-cache"})
        r.raise_for_status()
        return r.text

    def refresh(self):
        """목록을 새로 받는다. 실패하면 캐시(마지막으로 받은 목록)로 버틴다. → 지금 목록이 있나."""
        got = None
        try:
            got = parse_allow(self.fetch())
        except Exception as e:
            log(f"[spell] 허용 목록 받기 실패: {e}")
        with self.lock:
            self.at = time.time()
            if got is not None:
                self.names, self.source = got, "net"
                try:
                    os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
                    with open(self.cache_path, "w", encoding="utf-8") as f:
                        json.dump({"allow": sorted(got)}, f, ensure_ascii=False)
                except Exception:
                    pass
            elif self.names is None:
                try:
                    with open(self.cache_path, encoding="utf-8") as f:
                        cached = parse_allow(f.read())
                    if cached is not None:
                        self.names, self.source = cached, "cache"
                except Exception:
                    pass
            return self.names is not None

    def refresh_bg(self, force=False):
        """오래됐으면 뒤에서 다시 받는다(키 처리 흐름을 막지 않게)."""
        if self._busy or time.time() - self.at < (30 if force else ALLOW_REFRESH):
            return
        self._busy = True

        def run():
            try:
                self.refresh()
            finally:
                self._busy = False
        threading.Thread(target=run, daemon=True).start()

    def check(self, riot_id):
        """→ (허용?, 안내 문구). 목록이 아직 없으면 막는다."""
        with self.lock:
            names = self.names
        if names is None:
            return False, "허용 목록을 아직 못 받았어요 — 인터넷 연결을 확인해 주세요"
        me = norm_name(riot_id)
        if not me:
            return False, "내 롤 닉을 못 읽었어요 — 잠시 뒤 다시 눌러 주세요"
        if me in names:
            return True, ""
        nick = str(riot_id).split("#", 1)[0].strip()
        return False, f"{nick} 계정은 허용 목록에 없어요 — 클랜 관리자에게 요청해 주세요"


def app_dir():
    return os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))


def resource_bases():
    """음성·아이콘을 찾을 폴더: exe(또는 스크립트) 옆 → PyInstaller 번들(_internal)."""
    bases = [app_dir()]
    mp = getattr(sys, "_MEIPASS", None)
    if mp and mp not in bases:
        bases.append(mp)
    return bases


# ─────────────────────────────────────────────────────────────
# 롤 로컬 API(2999) — 게임 중에만 응답
# ─────────────────────────────────────────────────────────────
class LiveClient:
    BASE = "https://127.0.0.1:2999/liveclientdata/"

    def __init__(self):
        import requests
        try:
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        except Exception:
            pass
        self.s = requests.Session()
        self.s.verify = False   # 롤 클라이언트 자체서명 인증서(로컬호스트 전용)

    def get(self, path):
        try:
            r = self.s.get(self.BASE + path, timeout=1.5)
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    def game_time(self):
        t = (self.get("gamestats") or {}).get("gameTime")
        try:
            return int(float(t)) if t is not None else None
        except Exception:
            return None

    def me(self):
        v = self.get("activeplayername")
        return v if isinstance(v, str) else None

    def enemy(self, pos_key):
        return enemy_champ(self.get("playerlist") or [], self.get("activeplayername"), pos_key)


# ─────────────────────────────────────────────────────────────
# Windows 전용: 클립보드 · 음성 재생
# ─────────────────────────────────────────────────────────────
def set_clipboard(text):
    """CF_UNICODETEXT 로 클립보드 쓰기. 64비트 핸들 절단을 막으려고 restype/argtypes 를 명시한다(분석기 v2026-08-12 수정과 동일)."""
    if os.name != "nt":
        return False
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
    for _ in range(10):
        if u.OpenClipboard(None):
            opened = True; break
        time.sleep(0.05)
    if not opened:
        return False
    h = None
    try:
        u.EmptyClipboard()
        data = text.encode("utf-16-le") + b"\x00\x00"
        h = k.GlobalAlloc(0x2002, len(data))
        if not h:
            return False
        ptr = k.GlobalLock(h)
        if not ptr:
            return False
        ctypes.memmove(ptr, data, len(data)); k.GlobalUnlock(h)
        if not u.SetClipboardData(13, h):
            return False
        h = None                                  # 성공하면 소유권은 OS 로 — 우리가 free 하면 안 된다
        return True
    except Exception:
        return False
    finally:
        if h:
            k.GlobalFree(h)
        u.CloseClipboard()


class VoicePlayer:
    """mp3 는 MCI(mpegvideo)로, wav 는 볼륨 100 이면 winsound, 아니면 MCI 로. 볼륨은 그 재생에만 적용."""

    def __init__(self, cfg):
        self.cfg = cfg
        self._lock = threading.Lock()
        self._alias = ""
        self._tag = 0

    def _mci(self, path, vol):
        def _worker():
            alias = None
            try:
                import ctypes
                winmm = ctypes.windll.winmm
                winmm.mciSendStringW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
                winmm.mciSendStringW.restype = ctypes.c_uint
                def cmd(t): return winmm.mciSendStringW(t, None, 0, None)
                with self._lock:
                    if self._alias:
                        cmd(f"close {self._alias}")     # 앞 음성을 끊고 새 음성
                    self._tag += 1
                    alias = f"sc{self._tag % 10000}"
                    self._alias = alias
                if cmd(f'open "{path}" type mpegvideo alias {alias}') and cmd(f'open "{path}" alias {alias}'):
                    return
                if vol < 100:
                    cmd(f"setaudio {alias} volume to {vol * 10}")
                cmd(f"play {alias} wait")
            except Exception:
                pass
            finally:
                if alias:
                    try:
                        import ctypes
                        ctypes.windll.winmm.mciSendStringW(f"close {alias}", None, 0, None)
                    except Exception:
                        pass
                    with self._lock:
                        if self._alias == alias:
                            self._alias = ""
        threading.Thread(target=_worker, daemon=True).start()

    def say(self, pos_kor, kind, vol=None, pack=None):
        """kind: 'noflash'(점멸 사용) / 'flashon'(쿨 회복). 볼륨 0 = 음소거(비프음도 없음)."""
        vol = clamp_volume(self.cfg.get("volume") if vol is None else vol)
        if vol <= 0 or os.name != "nt":
            return
        try:
            import winsound
            for p in voice_candidates(pack or self.cfg.get("voice_pack", "ari"), pos_kor, kind, resource_bases()):
                if p.endswith(".mp3") or vol < 100:
                    self._mci(p, vol); return
                winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                return
            winsound.MessageBeep(0x40)
        except Exception:
            pass

    def beep(self):
        if os.name == "nt" and clamp_volume(self.cfg.get("volume")) > 0:
            try:
                import winsound
                winsound.MessageBeep(0x40)
            except Exception:
                pass


# ─────────────────────────────────────────────────────────────
# 챔피언 초상화(Data Dragon) — 받기는 단축키 스레드, PhotoImage 는 GUI 스레드에서만
# ─────────────────────────────────────────────────────────────
class Portraits:
    def __init__(self):
        self.raw = {}           # 영문 키 → png bytes(None = 실패 기록, 재시도 폭주 방지)
        self.tk = {}            # (영문 키, 크기) → PhotoImage
        self._ver = None

    def _version(self):
        if self._ver is None:
            try:
                import requests
                self._ver = requests.get("https://ddragon.leagueoflegends.com/api/versions.json", timeout=3).json()[0]
            except Exception:
                self._ver = ""
        return self._ver

    def prefetch(self, key):
        """백그라운드로 받는다 — 단축키 처리(복사·음성)를 네트워크가 막지 않게."""
        if not key or key in self.raw:
            return
        self.raw[key] = None
        threading.Thread(target=self._fetch, args=(key,), daemon=True).start()

    def _fetch(self, key):
        try:
            import requests
            ver = self._version()
            if ver:
                r = requests.get(f"https://ddragon.leagueoflegends.com/cdn/{ver}/img/champion/{key}.png", timeout=3)
                if r.status_code == 200 and r.content:
                    self.raw[key] = r.content
        except Exception:
            pass

    def photo(self, key, size):
        if not key or not self.raw.get(key):
            return None
        ck = (key, size)
        if ck not in self.tk:
            try:
                from io import BytesIO
                from PIL import Image, ImageTk
                im = Image.open(BytesIO(self.raw[key])).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
                self.tk[ck] = ImageTk.PhotoImage(im)
            except Exception:
                self.tk[ck] = None
        return self.tk[ck]


# ─────────────────────────────────────────────────────────────
# 단축키 감시(Windows) — 눌림→뗌 전환을 직접 추적(GetAsyncKeyState &1 은 롤이 가로챈다)
# ─────────────────────────────────────────────────────────────
SOLO = {0x75: "TOP", 0x76: "JUNGLE", 0x77: "MIDDLE", 0x78: "BOTTOM", 0x79: "UTILITY"}     # F6~F10
NUMPAD = {0x61: "TOP", 0x62: "JUNGLE", 0x63: "MIDDLE", 0x64: "BOTTOM", 0x65: "UTILITY"}   # 숫자패드 1~5
VK_RECOPY, VK_NUM0, VK_SHIFT = 0x7A, 0x60, 0x10                                          # F11, 숫자패드 0
# ⌨ [2026-12-12 클랜원 건의 "우통 체크를 쉬프트+숫자패드로도"] NumLock 이 켜진 채 Shift+숫자패드를 누르면
#   윈도가 숫자패드 키를 End/↓/PgDn/←/Clear/Insert 로 바꿔 보낸다(VK_NUMPAD1 은 안 눌린 것으로 보임).
#   GetAsyncKeyState 로는 방향키 블록의 End·↓ 와 구분이 안 돼서, 저수준 키보드 훅의 '확장키' 표시로 가른다:
#   방향키 블록 = 확장키, 숫자패드 = 확장키 아님. 숫자패드에서 온 것만 받는다.
NUMPAD_NAV = {0x23: "TOP", 0x28: "JUNGLE", 0x22: "MIDDLE", 0x25: "BOTTOM", 0x0C: "UTILITY"}  # End ↓ PgDn ← Clear
VK_NUMPAD_INS = 0x2D                                                                         # Insert(숫자패드 0)
LLKHF_EXTENDED = 0x01


def numpad_nav(vk, flags, numlock, shift):
    """저수준 훅에서 받은 키 하나 → (pos_key, cosmic, recopy) 또는 None(우리 키 아님).
       NumLock 켜짐 + 숫자패드가 탐색키로 왔다 = Shift 를 누른 것(윈도가 Shift 를 잠깐 뗀 것처럼 보이게 해서
       Shift 상태는 못 믿는다) → 우통. NumLock 꺼짐이면 원래 탐색키라 Shift 를 실제로 본다."""
    if flags & LLKHF_EXTENDED:
        return None                                     # 방향키 블록의 End·↓·Insert … — 건드리지 않는다
    if vk == VK_NUMPAD_INS:
        return (None, False, True)
    pk = NUMPAD_NAV.get(vk)
    if not pk:
        return None
    return (pk, bool(numlock or shift), False)


class Engine:
    """단축키 하나를 처리하는 흐름(키 감시와 분리 — 시험에서 가짜 API 로 돌린다)."""

    def __init__(self, tracker, live, voice, portraits, clip=set_clipboard, diag=log, allow=None):
        self.tracker, self.live, self.voice, self.portraits = tracker, live, voice, portraits
        self.clip, self.diag, self.allow = clip, diag, allow

    def press(self, pos_key=None, shift=False, recopy=False):
        if recopy:
            self.tracker.reveal()                              # F11·숫자패드 0 = 숨긴 오버레이도 다시
        now = self.live.game_time()
        if now is None:
            self.diag("게임 중이 아니에요(인게임 API 2999 무응답) — 게임에 들어가면 동작해요")
            return
        if self.allow is not None:
            ok, why = self.allow.check(self.live.me())
            self.allow.refresh_bg(force=not ok)
            if not ok:
                self.diag(why)
                return
        self.tracker.note_game_time(now)
        if pos_key:
            cd = COSMIC_CD if shift else FLASH_CD
            label, key = self.live.enemy(pos_key)
            label = label or POS_FALLBACK[pos_key]
            self.tracker.mark(pos_key, label, key, now, cd, time.time())
            self.voice.say(POS_KOR[pos_key], "noflash")          # 🔊 "탑 노플!"
            self.portraits.prefetch(key)
        txt = self.tracker.clip_text(now)
        if not txt:
            self.diag("복사할 타이머가 없어요(전부 끝남)")
            return
        ok = self.clip(txt)
        self.diag(("복사됨: " + txt) if ok else ("클립보드 쓰기 실패 — " + txt))
        if ok and recopy and not pos_key:
            self.voice.beep()                                  # 재복사만 비프(위치키는 음성이 대신)


    def poll_new_game(self, state):
        """단축키를 안 눌러도 새 판이 시작되면 숨긴 오버레이를 꺼낸다(게임 밖 → 게임 안, 또는 시각 역행).
           state = {"gt": 직전 인게임초 또는 None}. 새 판이면 True."""
        now = self.live.game_time()
        prev = state.get("gt")
        state["gt"] = now
        if now is None:
            return False
        if prev is None or now < prev - 60:
            self.tracker.reveal()
            return True
        return False


def numpad_hook_loop(events, stop):
    """저수준 키보드 훅(읽기만 — 키를 막거나 만들지 않는다). Shift+숫자패드만 골라 events 에 넣는다.
       콜백이 느리면 윈도가 훅을 조용히 떼므로 판정만 하고 바로 넘긴다."""
    import ctypes
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    WH_KEYBOARD_LL, WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 13, 0x100, 0x101, 0x104, 0x105

    class KBD(ctypes.Structure):
        _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]
    PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    u.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    u.CallNextHookEx.restype = ctypes.c_ssize_t
    u.SetWindowsHookExW.argtypes = [ctypes.c_int, PROC, wintypes.HINSTANCE, wintypes.DWORD]
    u.SetWindowsHookExW.restype = wintypes.HHOOK
    u.GetKeyState.argtypes = [ctypes.c_int]; u.GetKeyState.restype = ctypes.c_short
    u.GetAsyncKeyState.argtypes = [ctypes.c_int]; u.GetAsyncKeyState.restype = ctypes.c_short
    k.GetModuleHandleW.restype = wintypes.HMODULE
    held = set()
    # NumLock 토글은 훅이 직접 따라간다 — 입력 메시지를 안 읽는 이 스레드의 GetKeyState 는 낡을 수 있다
    numlock = [bool(u.GetKeyState(0x90) & 1)]

    def cb(code, wp, lp):
        try:
            if code == 0:
                kb = ctypes.cast(lp, ctypes.POINTER(KBD)).contents
                vk = int(kb.vkCode)
                if wp in (WM_KEYUP, WM_SYSKEYUP):
                    held.discard(vk)
                elif wp in (WM_KEYDOWN, WM_SYSKEYDOWN) and vk not in held:   # 꾹 누름 반복은 한 번만
                    if vk == 0x90:
                        held.add(vk); numlock[0] = not numlock[0]
                    hit = numpad_nav(vk, int(kb.flags), numlock[0],
                                     bool(u.GetAsyncKeyState(VK_SHIFT) & 0x8000))
                    if hit:
                        held.add(vk)
                        events.append(hit)
        except Exception:
            pass
        return u.CallNextHookEx(None, code, wp, lp)

    proc = PROC(cb)                                     # 참조를 쥐고 있어야 GC 로 콜백이 사라지지 않는다
    hook = u.SetWindowsHookExW(WH_KEYBOARD_LL, proc, k.GetModuleHandleW(None), 0)
    if not hook:
        log("[spell] Shift+숫자패드 훅 설치 실패 — F6~F10+Shift 는 그대로 동작")
        return
    log("[spell] Shift+숫자패드 훅 설치")
    msg = wintypes.MSG()
    while not stop.is_set() and u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u.TranslateMessage(ctypes.byref(msg)); u.DispatchMessageW(ctypes.byref(msg))
    u.UnhookWindowsHookEx(hook)


def hotkey_loop(engine, stop):
    import ctypes
    u = ctypes.windll.user32
    u.GetAsyncKeyState.argtypes = [ctypes.c_int]; u.GetAsyncKeyState.restype = ctypes.c_short
    down = {}

    def pressed(vk):
        cur = bool(u.GetAsyncKeyState(vk) & 0x8000)
        was = down.get(vk, False)
        down[vk] = cur
        return cur and not was

    events = []                                          # 훅 스레드 → 이 스레드(press 는 한 스레드에서만)
    threading.Thread(target=numpad_hook_loop, args=(events, stop), daemon=True).start()
    game_state, next_poll = {"gt": None}, 0.0
    while not stop.is_set():
        time.sleep(0.05)
        try:
            while events:
                pk, cosmic, rc = events.pop(0)
                engine.press(pk, shift=cosmic, recopy=rc)
            if time.time() >= next_poll:                 # 새 판 감시는 5초에 한 번(게임 밖이면 2999 가 바로 거절)
                next_poll = time.time() + 5.0
                engine.poll_new_game(game_state)
            hit = None
            for table in (SOLO, NUMPAD):
                for vk, pk in table.items():
                    if pressed(vk):
                        hit = pk
            recopy = pressed(VK_RECOPY) | pressed(VK_NUM0)
            if not (hit or recopy):
                continue
            engine.press(hit, shift=bool(u.GetAsyncKeyState(VK_SHIFT) & 0x8000), recopy=recopy)
        except Exception:
            time.sleep(1)


def single_instance():
    """두 개 켜면 단축키 한 번에 음성·복사가 두 번 된다 — 이미 떠 있으면 False."""
    if os.name != "nt":
        return True
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.CreateMutexW.restype = ctypes.c_void_p
        single_instance._h = k.CreateMutexW(None, False, "Local\\SquadSpellcheckSingleton")
        return k.GetLastError() != 183      # ERROR_ALREADY_EXISTS
    except Exception:
        return True


# ─────────────────────────────────────────────────────────────
# 화면: 작은 설정 창 + 게임 위 오버레이
# ─────────────────────────────────────────────────────────────
class App:
    def __init__(self, root, cfg, tracker, engine, voice, portraits, cfg_path=None):
        import tkinter as tk
        import theme
        self.tk, self.theme = tk, theme
        self.root, self.cfg, self.tracker = root, cfg, tracker
        self.engine, self.voice, self.portraits = engine, voice, portraits
        self.cfg_path = cfg_path
        self.diag_msg = ["", 0.0]
        self.ovl = {"win": None, "rows": None, "hidden": False, "vis": False}
        engine.diag = self.set_diag
        self._build_main()
        root.after(500, self.tick)

    # ── 설정 창 ──
    def _build_main(self):
        tk, T = self.tk, self.theme
        r = self.root
        r.title(APP_TITLE)
        r.configure(bg=T.BG)
        r.resizable(False, False)
        try:
            ico = [os.path.join(b, "icon.ico") for b in resource_bases() if os.path.exists(os.path.join(b, "icon.ico"))]
            if ico:
                r.iconbitmap(ico[0])
        except Exception:
            pass
        try:
            T.apply_dark_titlebar(r)
        except Exception:
            pass
        body = tk.Frame(r, bg=T.BG, padx=T.SP_4, pady=T.SP_4); body.pack(fill="both")
        tk.Label(body, text="🕒 스펠체크", bg=T.BG, fg=T.TEXT, font=T.FONTS["H1"], anchor="w").pack(fill="x")
        guide = ("F6~F10 · 숫자패드 1~5  =  탑 / 정글 / 미드 / 원딜 / 서폿 점멸\n"
                 "Shift + 위 키  =  우주적 통찰(4:32)\n"
                 "F11 · 숫자패드 0  =  다시 복사(Ctrl+V) · 오버레이 다시 보이기")
        tk.Label(body, text=guide, bg=T.BG, fg=T.TEXT_SUB, font=T.FONTS["SMALL"], justify="left",
                 anchor="w").pack(fill="x", pady=(T.SP_1, T.SP_3))

        card = tk.Frame(body, padx=T.SP_3, pady=T.SP_2, **T.hairline(T.BG_CARD)); card.pack(fill="x")
        tk.Label(card, text="음성", bg=T.BG_CARD, fg=T.TEXT, font=T.FONTS["BODY"], width=6, anchor="w").grid(row=0, column=0, sticky="w")
        self.var_pack = tk.StringVar(value=self.cfg.get("voice_pack", "ari"))
        packs = tk.Frame(card, bg=T.BG_CARD); packs.grid(row=0, column=1, columnspan=3, sticky="w")
        for i, k in enumerate(VOICE_ORDER):
            tk.Radiobutton(packs, text=VOICE_PACKS[k][0], value=k, variable=self.var_pack, command=self._save,
                           bg=T.BG_CARD, fg=T.TEXT, selectcolor=T.BG_RAISED, activebackground=T.BG_CARD,
                           activeforeground=T.TEXT, font=T.FONTS["SMALL"], bd=0, highlightthickness=0
                           ).grid(row=i // 3, column=i % 3, sticky="w", padx=(0, T.SP_2))
        tk.Label(card, text="볼륨", bg=T.BG_CARD, fg=T.TEXT, font=T.FONTS["BODY"], width=6, anchor="w").grid(row=1, column=0, sticky="w", pady=(T.SP_2, 0))
        self.var_vol = tk.IntVar(value=clamp_volume(self.cfg.get("volume")))
        self.lb_pct = tk.Label(card, bg=T.BG_CARD, fg=T.TEXT_SUB, font=T.FONTS["SMALL"], width=5, anchor="e")
        tk.Scale(card, from_=0, to=100, orient="horizontal", resolution=5, variable=self.var_vol, showvalue=False,
                 command=lambda _v: self._vol_changed(), bg=T.BG_CARD, fg=T.TEXT, troughcolor=T.BG_RAISED,
                 activebackground=T.ACCENT, highlightthickness=0, bd=0, sliderlength=18, length=200
                 ).grid(row=1, column=1, sticky="we", pady=(T.SP_2, 0))
        self.lb_pct.grid(row=1, column=2, pady=(T.SP_2, 0))
        T.make_button(card, "▶", command=self._preview, width=3).grid(row=1, column=3, padx=(T.SP_1, 0), pady=(T.SP_2, 0))
        self._vol_changed(save=False)

        row = tk.Frame(body, bg=T.BG); row.pack(fill="x", pady=(T.SP_3, 0))
        T.make_button(row, "오버레이 보이기", command=self._show_overlay).pack(side="left")
        T.make_button(row, "위치 처음으로", command=self._reset_overlay).pack(side="left", padx=(T.SP_2, 0))
        self.lb_diag = tk.Label(body, text="허용된 클랜원 계정만 쓸 수 있어요 · 게임에 들어가면 단축키가 동작해요", bg=T.BG, fg=T.TEXT_MUT,
                                font=T.FONTS["SMALL"], anchor="w", justify="left", wraplength=340)
        self.lb_diag.pack(fill="x", pady=(T.SP_3, 0))
        tk.Label(body, text="오버레이: 드래그 = 이동 · 우클릭 = 숨기기(F11로 복귀) · Ctrl+휠 = 크기", bg=T.BG, fg=T.TEXT_MUT,
                 font=T.FONTS["MICRO"], anchor="w").pack(fill="x", pady=(T.SP_1, 0))

    def _vol_changed(self, save=True):
        n = clamp_volume(self.var_vol.get())
        self.lb_pct.config(text=("🔇" if n <= 0 else f"{n}%"))
        if save:
            self._save()

    def _save(self):
        self.cfg["voice_pack"] = self.var_pack.get() if self.var_pack.get() in VOICE_PACKS else "ari"
        self.cfg["volume"] = clamp_volume(self.var_vol.get())
        if getattr(self, "_sav", None):
            try: self.root.after_cancel(self._sav)
            except Exception: pass
        self._sav = self.root.after(500, lambda: save_config(self.cfg, self.cfg_path))

    def _preview(self):
        self.voice.say("탑", "noflash", vol=self.var_vol.get(), pack=self.var_pack.get())

    def set_diag(self, msg):
        self.diag_msg[0], self.diag_msg[1] = msg, time.time()
        log(f"[spell] {msg}")

    def _show_overlay(self):
        self.ovl["hidden"] = False

    def _reset_overlay(self):
        self.cfg["ovl_pos"] = None
        self.cfg["ovl_scale"] = 1.0
        save_config(self.cfg, self.cfg_path)
        w = self.ovl.get("win")
        if w is not None:
            w.destroy()
            self.ovl.update({"win": None, "rows": None, "vis": False})
        self.ovl["hidden"] = False

    # ── 오버레이 ──
    def _make_overlay(self):
        tk, T, U = self.tk, self.theme, self.ovl
        w = tk.Toplevel(self.root)
        w.overrideredirect(True); w.attributes("-topmost", True)
        try: w.attributes("-alpha", 0.85)
        except Exception: pass
        w.configure(bg=T.BG)
        frame = tk.Frame(w, padx=7, pady=5, **T.hairline(T.BG)); frame.pack()
        rows = {}
        for pk, kor in POSITIONS:
            lb = tk.Label(frame, text=f"{kor}  —", bg=T.BG, fg=T.TEXT_MUT, anchor="w")
            lb.pack(fill="x", pady=1); rows[pk] = lb
        U.update({"win": w, "rows": rows, "font": None})
        self._apply_scale(self.cfg.get("ovl_scale"))
        drag = {"x": 0, "y": 0}
        def _dn(e): drag["x"], drag["y"] = e.x_root - w.winfo_x(), e.y_root - w.winfo_y()
        def _mv(e): w.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}")
        def _up(e):
            self.cfg["ovl_pos"] = [w.winfo_x(), w.winfo_y()]; save_config(self.cfg, self.cfg_path)
        def _hide(e): U["hidden"] = True
        for wd in (w, frame, *rows.values()):
            wd.bind("<ButtonPress-1>", _dn); wd.bind("<B1-Motion>", _mv)
            wd.bind("<ButtonRelease-1>", _up); wd.bind("<Button-3>", _hide)
        w.bind("<MouseWheel>", self._wheel)
        p = self.cfg.get("ovl_pos")
        try: w.geometry(f"+{int(p[0])}+{int(p[1])}")
        except Exception: w.geometry(f"+12+{max(0, w.winfo_screenheight() // 2 - 90)}")
        U["vis"] = True; U["vis_ts"] = time.time()

    def _apply_scale(self, sc):
        from tkinter import font as tkfont
        U = self.ovl
        try: sc = float(sc or 1.0)
        except Exception: sc = 1.0
        U["scale"] = min(2.2, max(0.6, sc))
        fs = max(7, int(round(11 * U["scale"])))
        U["isz"] = max(12, int(round(18 * U["scale"])))
        if U.get("font") is None:
            try: U["font"] = tkfont.Font(family="Malgun Gothic", size=fs, weight="bold")
            except Exception: U["font"] = ("Malgun Gothic", fs, "bold")
        else:
            try: U["font"].configure(size=fs)
            except Exception: pass
        # 이미지가 붙은 Label 의 width 는 픽셀 단위 — 투명 자리끼를 깔아 단위를 고정한다(분석기 v83.20 교훈)
        U["blank"] = self.tk.PhotoImage(width=U["isz"], height=U["isz"])
        try: tw = U["font"].measure(" 원딜 가나다라마바 00:00 ")
        except Exception: tw = int(190 * U["scale"])
        for lb in U["rows"].values():
            lb.config(font=U["font"], width=tw + U["isz"] + 8, image=U["blank"], compound="left")

    def _wheel(self, e):
        """Ctrl+휠만 크기조절 — 맨 휠은 게임 카메라 줌이 호버 스크롤로 넘어와 오발동한다."""
        U = self.ovl
        try:
            import ctypes
            ctrl = bool(ctypes.windll.user32.GetAsyncKeyState(0x11) & 0x8000)
        except Exception:
            ctrl = bool(getattr(e, "state", 0) & 0x4)
        if not ctrl or (getattr(e, "state", 0) & 0x1):
            return
        d = getattr(e, "delta", 0)
        stp = max(1, abs(int(d)) // 120)
        s1 = round(min(2.2, max(0.6, U.get("scale", 1.0) * ((1.1 if d > 0 else 1 / 1.1) ** stp))), 2)
        if abs(s1 - U.get("scale", 1.0)) < 0.005:
            return
        self._apply_scale(s1)
        self.cfg["ovl_scale"] = U["scale"]
        self._save()

    def tick(self):
        T, U = self.theme, self.ovl
        try:
            msg, at = self.diag_msg
            if msg and time.time() - at < 20:
                self.lb_diag.config(text=msg, fg=T.TEXT_SUB)
            rows, became_up = self.tracker.rows(time.time())
            for kor in became_up:
                self.voice.say(kor, "flashon")                 # 🔊 "탑 플래시 온!"
            if self.tracker.seq != U.get("seq", 0):           # 새 단축키 → 숨겨 놨어도 다시 표시
                U["seq"] = self.tracker.seq
                U["hidden"] = False
            if U["hidden"]:
                if U["win"] is not None and U.get("vis"):
                    U["win"].withdraw(); U["vis"] = False
            else:
                if U["win"] is None:
                    self._make_overlay()
                w = U["win"]
                now = time.time()
                if not U.get("vis") or now - float(U.get("vis_ts") or 0) > 5.0:   # Z순서는 5초에 한 번만 다시 잡는다
                    if not U.get("vis"): w.deiconify()
                    w.attributes("-topmost", True)
                    U["vis"] = True; U["vis_ts"] = now
                for pk, kor, st, label, key, left in rows:
                    lb = U["rows"][pk]
                    if st == "idle":
                        lb.config(text=f"{kor}  —", fg=T.TEXT_MUT, image=U["blank"]); continue
                    img = self.portraits.photo(key, U["isz"])
                    shown = "" if img else f" {label[:6]}"
                    lb.config(image=(img if img is not None else U["blank"]))
                    if st == "run":
                        lb.config(text=f"{kor}{shown} {mmss(left)}", fg=(T.LOSE if left <= 30 else T.GOLD))
                    else:
                        lb.config(text=f"{kor}{shown} UP!", fg=T.SUCCESS_SOFT)
        except Exception as e:
            log(f"[spell] 화면 갱신 오류(무시): {type(e).__name__} {e}")
        finally:
            try: self.root.after(500, self.tick)
            except Exception: pass


def main():
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    if not single_instance():
        root.withdraw()
        messagebox.showinfo(APP_TITLE, "스펠체크가 이미 켜져 있어요.")
        return
    cfg = load_config()
    tracker = SpellTracker()
    voice = VoicePlayer(cfg)
    portraits = Portraits()
    allow = Allowlist()
    allow.refresh_bg(force=True)
    engine = Engine(tracker, LiveClient(), voice, portraits, allow=allow)
    app = App(root, cfg, tracker, engine, voice, portraits)
    stop = threading.Event()
    if os.name == "nt":
        threading.Thread(target=hotkey_loop, args=(engine, stop), daemon=True).start()
    else:
        app.set_diag("단축키 감시는 윈도에서만 동작해요")
    try:
        root.mainloop()
    finally:
        stop.set()
        save_config(cfg)


if __name__ == "__main__":
    main()
