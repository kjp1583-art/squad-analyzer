# -*- coding: utf-8 -*-
"""화면 두 개를 고르고 띄우는 곳 — 하이브리드 2트랙의 '스위치'.

두뇌(파이썬 코어)는 그대로 두고 화면만 고른다.
  · 일반 모드(web)  : `pywebview` + Windows Edge WebView2 로 `web_ui/` 를 띄운다(화려한 디자인·커스터마이징)
  · 저사양 모드(low): 지금의 `tkinter + Pillow` 화면 그대로. **webview 를 아예 import 하지 않는다**(브라우저 RAM 0MB)

이 파일의 약속
--------------
1. 저사양 모드에서는 `import webview` 가 **절대** 일어나지 않는다(`choose_mode` 는 import 없이 판단,
   `import_webview` 는 웹 모드에서만 부른다). 테스트가 `IMPORT_LOG` 로 이걸 검사한다.
2. 웹 모드가 실패하면(미설치·WebView2 런타임 없음·창 생성 실패·로드 실패) **크래시하지 않는다**.
   `WebUnavailable` 을 돌려주고 부르는 쪽이 저사양 모드로 내려간다.
3. 이 파일은 tkinter 도 webview 도 파일 맨 위에서 import 하지 않는다 — 창 없이 테스트할 수 있다.
"""

import base64
import json
import os
import re
import sys
import time
import pathlib
import subprocess
import threading
import webbrowser

import platform_compat as PC   # 🍎 [PR1] OS 어댑터(표준 라이브러리만 사용 — tkinter·webview 없음)

MODE_WEB = "web"
MODE_LOW = "low"
MODE_CHOICES = ((MODE_WEB, "일반 모드 (웹 UI)"), (MODE_LOW, "저사양 모드 (tkinter)"))
MODE_LABEL = dict(MODE_CHOICES)

# 테스트용 — webview 를 실제로 import 한 순간의 기록(비어 있으면 저사양 모드에서 안 건드린 것)
IMPORT_LOG = []
# 테스트용 — 마지막으로 시도한 모드 판단 근거
LAST_REASON = {"reason": "", "detail": ""}

_WEBVIEW2_KEYS = (
    (r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}", "pv"),
    (r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}", "pv"),
)

# 웹 화면에서 바꿀 수 있는 설정 키 — 여기 없는 키는 무시한다(원격에서 아무 값이나 못 쓰게).
SETTING_KEYS = (
    "theme", "theme_image_dim", "web_accent", "web_opacity", "web_glow", "web_font_scale",
    "web_animation", "web_pos_view", "voice_pack", "voice_volume", "show_synergy",
    "web_side_art", "web_yuumi_art", "web_ahri_bgm_paused", "web_yuumi_bgm_paused", "web_memo_text", "web_memo_open", "web_hide_synergy", "web_hide_radar", "brief_preset", "display_preset", "ui_mode", "web_frameless",
    # 🗺 [2026-12-17 아리님 요청] 미니맵 브리핑 — ON/OFF 토글 + 간격(10~60초, 5초 단위, 기본 30초)
    "minimap_brief", "minimap_interval",
    # 🔊 [2026-12-17 아리님 요청 6] 아리 프리셋 전용 — 미니맵·오브젝트 브리핑 볼륨(0~100, 기본 100)
    "minimap_volume", "obj_brief_volume",
    # 🎙 [v84.42.09b FixCode-0065] 브리핑 항목별 ON/OFF
    "brief_cannon", "brief_crab", "brief_grub", "brief_herald", "brief_baron", "brief_dragon",
    # 🖥 [21차 id 274-2] 창 크기 프리셋(win_preset) · 🔑 [21차 id 274-1] 스해분PRO 구독 토큰(coach_token)
    "win_preset", "coach_token", "coach_token_clear",
    # 🧭 [22차 id 275] 시작 시 오른쪽 화면 기본 탭 — 대기실·시너지·고스트밴픽왕·메모·없음(닫힘)
    "web_start_tab",
    "web_ghost_overlay", "web_ghost_overlay_top",  # [v84.45.17b FixCode-0135]
    "show_lolps_card",  # [v84.46.04b FixCode-0161] lol.ps 빌드 카드(웹뷰 오버레이)
)

# 🧭 [22차 id 275] 시작 시 오른쪽 화면 탭 — 'auto' 는 예전처럼 '마지막에 보던 탭'(또는 권한별 기본값).
#   config.json 에는 web_start_tab 으로 저장되고, 앱을 다시 켤 때 popup.js 가 이 값으로 첫 탭을 정한다.
START_TABS = ("auto", "lobby", "synergy", "ghost", "memo", "none")

# 🖥 [23차 id 287] 웹 설정 창 크기 프리셋 5개 — 최소 크기(1024×576) · 1280×720 ·
#   1600×900 · 1920×1080 · 최대 크기(max). 요청 원문의 6줄 중 '최소 크기'와
#   '1024x576'은 같은 항목으로 합쳤다(총 5개).
#   'auto'(미선택·기존 사용자)는 화면에는 안 보이는 내부 기본값으로만 남긴다 —
#   아무것도 안 고른 기존 사용자의 시작 크기가 바뀌지 않게(22차 id 275와 같은 방식).
#   예전 키(compact/standard/wide)는 가장 가까운 새 프리셋으로 읽어 준다.
WIN_PRESET_SIZES = {"min": (1024, 576), "1280x720": (1280, 720),
                    "1600x900": (1600, 900), "1920x1080": (1920, 1080)}
WIN_PRESET_KEYS = tuple(WIN_PRESET_SIZES) + ("max",)
WIN_PRESET_LEGACY = {"compact": "1280x720", "standard": "1600x900", "wide": "1600x900"}
WIN_MIN_SIZE = (1024, 576)   # 🖥 [23차 id 287] 최소 프리셋이 실제로 적용되도록 pywebview 하한도 같은 값


def win_preset_key(value, default="auto"):
    """config의 win_preset 값을 새 프리셋 키로 정규화한다(예전 키·미선택 포함)."""
    k = str(value or "").strip().lower()
    if k in WIN_PRESET_KEYS or k == "auto":
        return k
    return WIN_PRESET_LEGACY.get(k, default)


def centered_preset_pos(x, y, w, h, tw, th):
    """🖥 [v84.40.6b id 529] 프리셋 적용 시 왼쪽 상단이 아니라 창 가운데를 기준으로 크기를 바꾼다.
       지금 창(x,y,w,h)의 중심이 그대로 유지되는 새 왼쪽 상단 좌표를 돌려준다(순수 함수)."""
    return (int(round(float(x) + (float(w) - float(tw)) / 2.0)),
            int(round(float(y) + (float(h) - float(th)) / 2.0)))


# 🎨 [2026-12-16 아리 요청] 설정 서랍 「기본값으로 돌아가기」가 되돌리는 일반 모드 UI 기본값.
#   화면 모드(ui_mode)는 앱 재시작이 필요하므로 건드리지 않는다.
RESET_SETTINGS = {
    "theme": "default",
    "theme_image_dim": 40,
    "web_accent": "",
    "web_opacity": 78,
    "web_glow": 70,
    "web_font_scale": 100,
    "web_animation": True,
    "web_pos_view": True,
    "web_side_art": False,
    "web_yuumi_art": False,   # [v84.41.7b FixCode-0038] 유미 일러스트
    "web_ahri_bgm_paused": False,   # [v84.41.15b FixCode-0046] 아리 BGM 일시정지 기억
    "web_yuumi_bgm_paused": False,  # [v84.41.15b FixCode-0046] 유미 BGM 일시정지 기억
    "voice_pack": "default",
    "voice_volume": 100,
    "brief_preset": "normal",
    "display_preset": "yumi",   # [v84.38.02b #10] 표시 데이터 프리셋
    "minimap_brief": False,
    "minimap_interval": 30,
    "minimap_volume": 100,
    "obj_brief_volume": 100,
    "brief_cannon": True, "brief_crab": True, "brief_grub": True,
    "brief_herald": True, "brief_baron": True, "brief_dragon": True,
    "web_start_tab": "auto",      # 🧭 [22차 id 275] 시작 탭도 '기본값으로 돌아가기'에 포함된다
    "web_ghost_overlay": False,   # [v84.45.17b FixCode-0135]
    "web_ghost_overlay_top": False,  # [v84.45.17b FixCode-0135]
    "show_lolps_card": True,      # [v84.46.04b FixCode-0161] 기본 켬(기존 동작)
}
VOICE_PACKS = ("default", "ari", "hee", "winter")
# 🗺 [2026-12-17 아리님 요청] 미니맵 브리핑 간격 — 5~60초, 5초 단위, 기본 30초
#   (7차: 최소 10초 → 5초 · 아리 프리셋에서만 조절 — 일반 프리셋은 분석기가 읽을 때 10초로 붙잡는다)
MINIMAP_INTERVAL_MIN = 5
MINIMAP_INTERVAL_MAX = 60
MINIMAP_INTERVAL_STEP = 5
MINIMAP_INTERVAL_DEFAULT = 30
# [2026-12-16 아리 요청 5] 브리핑 프리셋 — 일반(normal, 기본) / 아리(ahri, 아리님 전용 커스텀 브리핑 규칙)
BRIEF_PRESETS = ("normal", "ahri")
DISPLAY_PRESETS = ("yumi", "ahri")   # [v84.38.02b #10] 표시 데이터 프리셋
HEX6 = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_STATE_BYTES = 512 * 1024


class WebUnavailable(Exception):
    """웹 화면을 못 띄우는 사정 — 부르는 쪽은 저사양 모드로 내려간다."""

    def __init__(self, reason, detail=""):
        super().__init__("%s %s" % (reason, detail))
        self.reason = reason
        self.detail = detail


# ── 모드 ──────────────────────────────────────────────────────────────
def normalize_mode(value, default=MODE_WEB):
    v = str(value or "").strip().lower()
    if v in (MODE_WEB, MODE_LOW):
        return v
    # 예전/오타 값 흡수
    if v in ("low_spec", "lowspec", "light", "tk", "tkinter"):
        return MODE_LOW
    if v in ("modern", "webview", "web_ui", "webui"):
        return MODE_WEB
    return default


def import_webview():
    """웹 모드에서만 부르는 지연 import. 실패하면 WebUnavailable."""
    if "webview" in sys.modules:          # 이미 있으면 그대로
        return sys.modules["webview"]
    try:
        import importlib
        mod = importlib.import_module("webview")
    except Exception as e:
        raise WebUnavailable("no-webview", "%s: %s" % (type(e).__name__, e))
    IMPORT_LOG.append({"at": time.time(), "pid": os.getpid()})
    return mod


def webview2_runtime():
    """웹 화면 런타임 준비 여부 → (True/False/None, 설명). None = 이 환경에서 확인 불가.
       Windows: Edge WebView2 설치 여부. macOS: pywebview 의 Cocoa/WKWebView 백엔드(pyobjc) 확인."""
    if PC.IS_MAC:
        try:
            import importlib.util
            missing = [n for n in ("objc", "Cocoa", "WebKit") if importlib.util.find_spec(n) is None]
        except Exception as e:
            return None, "pyobjc-check-failed: %s" % type(e).__name__
        if missing:
            return False, "no-pyobjc"
        return True, "pyobjc"
    if not sys.platform.startswith("win"):
        return None, "windows-only"
    try:
        import winreg
    except Exception:
        return None, "no-winreg"
    for path, name in _WEBVIEW2_KEYS:
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive, path) as k:
                    val = str(winreg.QueryValueEx(k, name)[0] or "").strip()
                    if val:
                        return True, val
            except Exception:
                continue
    return False, "not-installed"


def webview_status():
    """웹 모드를 켤 수 있는지 — import 는 하지 않는다(모듈 존재 여부만 확인)."""
    try:
        import importlib.util
        spec = importlib.util.find_spec("webview")
    except Exception:
        spec = None
    have = bool(spec)
    runtime, detail = webview2_runtime()
    return {"module": have, "runtime": runtime, "runtimeDetail": detail,
            "ok": bool(have and runtime is not False)}


def choose_mode(cfg, argv=None):
    """→ (모드, 이유, 상세). 저사양 모드면 webview 를 import 하지 않는다."""
    reason, detail = "config", ""
    cfg = cfg or {}
    want = normalize_mode(cfg.get("ui_mode"), MODE_WEB)
    args = [str(a or "").lower() for a in (argv if argv is not None else sys.argv)]
    if "--low" in args or "--low-spec" in args or "--tk" in args:
        want, reason = MODE_LOW, "flag"
    elif "--web" in args or "--web-ui" in args:
        want, reason = MODE_WEB, "flag"
    if want == MODE_LOW:
        LAST_REASON.update(reason=reason or "config", detail="")
        return MODE_LOW, reason or "config", ""
    st = webview_status()
    if not st["module"]:
        LAST_REASON.update(reason="no-webview", detail="pywebview 모듈 없음")
        return MODE_LOW, "no-webview", "pywebview 모듈 없음"
    if st["runtime"] is False:
        LAST_REASON.update(reason="no-webview2", detail="WebView2 런타임 없음")
        return MODE_LOW, "no-webview2", "Edge WebView2 런타임 없음"
    LAST_REASON.update(reason=reason or "config", detail=st.get("runtimeDetail") or "")
    return MODE_WEB, reason or "config", st.get("runtimeDetail") or ""


# ── 설정 검증 ─────────────────────────────────────────────────────────
def _int(v, lo, hi, default):
    try:
        n = int(round(float(v)))
    except Exception:
        return default
    return max(lo, min(hi, n))


def _bool(v):
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("1", "true", "yes", "on"): return True
    if s in ("0", "false", "no", "off", ""): return False
    return None


def clean_settings(patch):
    """웹에서 올라온 설정 → 저장해도 되는 값만. (모르는 키·이상한 값은 버린다)"""
    out, dropped = {}, []
    if not isinstance(patch, dict):
        return out, ["<not-a-dict>"]
    for k, v in patch.items():
        if k not in SETTING_KEYS:
            dropped.append(str(k))
            continue
        if k == "theme":
            out[k] = "" if v in (None, "") else re.sub(r"[^a-z_]", "", str(v))[:16]
        elif k == "theme_image_dim":
            out[k] = _int(v, 0, 90, 40)
        elif k == "web_accent":
            s = str(v or "").strip()
            out[k] = s if HEX6.match(s) else ""
        elif k == "web_opacity":
            out[k] = _int(v, 30, 100, 78)
        elif k == "web_glow":
            out[k] = _int(v, 0, 100, 70)
        elif k == "web_font_scale":
            out[k] = _int(v, 80, 140, 100)
        elif k in ("voice_volume", "minimap_volume", "obj_brief_volume"):
            out[k] = _int(v, 0, 100, 100)
        elif k == "web_memo_text":
            # [v84.41.17b FixCode-0048] 메모장 영속 저장 — config.json 에 그대로 보관(상한 20000자)
            out[k] = str(v or "")[:20000]
        elif k in ("web_animation", "web_pos_view", "show_synergy", "web_frameless", "web_side_art", "web_yuumi_art",
                   "web_ahri_bgm_paused", "web_yuumi_bgm_paused", "web_memo_open",
                   "web_hide_synergy", "web_hide_radar",
                   "web_ghost_overlay", "web_ghost_overlay_top", "show_lolps_card"):
            b = _bool(v)
            if b is None:
                dropped.append(str(k))
            else:
                out[k] = b
        elif k == "ui_mode":
            m = normalize_mode(v, "")
            if m:
                out[k] = m
            else:
                dropped.append(str(k))
        elif k == "win_preset":
            w = win_preset_key(v, default="")
            if w:
                out[k] = w
            else:
                dropped.append(str(k))
        elif k == "coach_token":
            # 공백·줄바꿈만 지우고 그대로(토큰 형식은 서버가 판단). 너무 길면 자른다.
            t = re.sub(r"\s+", "", str(v or ""))[:200]
            if t:
                out[k] = t
            else:
                dropped.append(str(k))
        elif k == "coach_token_clear":
            b = _bool(v)
            if b is None:
                dropped.append(str(k))
            else:
                out[k] = b
        elif k == "voice_pack":
            s = str(v or "").strip().lower()
            if s in VOICE_PACKS:
                out[k] = s
            else:
                dropped.append(str(k))
        elif k == "brief_preset":
            s = str(v or "").strip().lower()
            if s in BRIEF_PRESETS:
                out[k] = s
            else:
                dropped.append(str(k))
        elif k == "display_preset":
            s = str(v or "").strip().lower()
            if s in DISPLAY_PRESETS:
                out[k] = s
            else:
                dropped.append(str(k))
        elif k == "web_start_tab":
            # 🧭 [22차 id 275] 시작 시 오른쪽 화면 탭 — 정해 둔 값만 받는다(모르는 값은 버린다)
            s = str(v or "").strip().lower()
            if s in START_TABS:
                out[k] = s
            else:
                dropped.append(str(k))
        elif k in ("brief_cannon", "brief_crab", "brief_grub",
                   "brief_herald", "brief_baron", "brief_dragon"):
            b = _bool(v)
            if b is None:
                dropped.append(str(k))
            else:
                out[k] = b
        elif k == "minimap_brief":
            b = _bool(v)
            if b is None:
                dropped.append(str(k))
            else:
                out[k] = b
        elif k == "minimap_interval":
            # 5~60초, 5초 단위(5·10·15 … 60) — 범위 밖은 붙잡고, 단위는 가장 가까운 5초로
            n = _int(v, MINIMAP_INTERVAL_MIN, MINIMAP_INTERVAL_MAX, MINIMAP_INTERVAL_DEFAULT)
            n = int(round(n / float(MINIMAP_INTERVAL_STEP))) * MINIMAP_INTERVAL_STEP
            out[k] = max(MINIMAP_INTERVAL_MIN, min(MINIMAP_INTERVAL_MAX, n))
    return out, dropped


# ── JS 브리지 ─────────────────────────────────────────────────────────
def _clipboard_windows(text):
    """Windows 클립보드 — clip.exe 로 넣는다(Tk 창을 새로 만들지 않는다). [PR1 mac] platform_compat 위임."""
    return PC.clipboard_copy(text, platform="win32")


class WebApi:
    """`window.pywebview.api.*` 로 노출되는 다리.

    코어와 직접 엮이지 않게 콜백만 받는다:
      state_fn()            → 스냅샷 dict (코어가 락 잡고 만든다)
      settings_fn(patch, save=True) → 적용하고 결과 dict 를 돌려준다. save=False 면 저장하지 않는다(미리보기)
      mode_fn(mode)         → 모드 저장(재시작 안내 문구를 돌려준다)
      voice_fn(pack)        → 보이스 팩 저장
    """

    def __init__(self, state_fn=None, settings_fn=None, mode_fn=None, voice_fn=None,
                 clipboard_fn=None, open_fn=None, restart_fn=None, log_fn=None, action_fn=None,
                 core_fn=None):
        self._state_fn = state_fn
        self._settings_fn = settings_fn
        self._mode_fn = mode_fn
        self._voice_fn = voice_fn
        self._action_fn = action_fn
        # 🎮 [22차 id 276·277] 팀초대·호출자초대·내전진행·팀뽑선정 — 이름+인자로 코어 기능을 부른다
        self._core_fn = core_fn
        self._clipboard_fn = clipboard_fn or PC.clipboard_copy
        self._open_fn = open_fn or webbrowser.open
        self._restart_fn = restart_fn
        self._log_fn = log_fn
        self._window = None
        self._started = time.time()
        self.calls = {}          # 메서드별 호출 수(진단·테스트)

    # pywebview 가 창을 만든 뒤 넘겨준다
    def attach(self, window):
        self._window = window

    def _hit(self, name):
        self.calls[name] = self.calls.get(name, 0) + 1

    def _state(self):
        if not self._state_fn:
            return {"ok": False, "error": "no-state"}
        try:
            return self._state_fn() or {}
        except Exception as e:
            return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}

    # ── 상태 ──
    def get_state(self):
        self._hit("get_state")
        return self._state()

    def bootstrap(self):
        """첫 화면 — 상태 + 자산 경로 + 창 정보."""
        self._hit("bootstrap")
        st = self._state()
        return {"ok": True, "state": st,
                "assets": {"video": "assets/ahri.mp4", "poster": "assets/ahri_poster.jpg",
                           "emblem": "assets/emblem.png", "blue": "assets/team_blue.png",
                           "red": "assets/team_red.png"},
                "window": {"frameless": False, "version": self._version()},
                "now": time.time()}

    def _version(self):
        try:
            st = self._state()
            return (st.get("app") or {}).get("version") or ""
        except Exception:
            return ""

    # ── 설정 ──
    def apply_settings(self, patch=None, save=True):
        """웹 설정을 적용한다.

        save=True  — 지금까지처럼 적용하고 config.json 에 저장한다(「설정 저장」·빠른 토글·패널 숨기기).
        save=False — **미리보기**: 화면에만 반영하고 config.json 에는 쓰지 않는다(설정 서랍에서 조작 중).
        """
        self._hit("apply_settings")
        save = bool(save)
        clean, dropped = clean_settings(patch)
        if not clean:
            return {"ok": False, "error": "nothing-valid", "dropped": dropped}
        # 모드 변경은 따로 처리한다(재시작이 필요해서 안내문이 다르다)
        mode = clean.pop("ui_mode", None)
        result = {"ok": True, "dropped": dropped, "applied": clean, "saved": save}
        if self._settings_fn:
            try:
                extra = self._settings_fn(clean, save=save) or {}
                result.update(extra if isinstance(extra, dict) else {})
            except Exception as e:
                return {"ok": False, "error": "%s: %s" % (type(e).__name__, e), "dropped": dropped}
        if mode:
            if save:
                try:
                    result["mode"] = self.set_ui_mode(mode)
                except Exception as e:
                    result["mode"] = {"ok": False, "error": str(e)}
            else:
                result["mode"] = {"ok": True, "preview": True, "uiMode": mode}
        result["state"] = self._state()
        return result

    def set_ui_mode(self, mode=None):
        self._hit("set_ui_mode")
        m = normalize_mode(mode, "")
        if not m:
            return {"ok": False, "error": "bad-mode"}
        if not self._mode_fn:
            return {"ok": False, "error": "no-mode-fn"}
        try:
            self._mode_fn(m)
        except Exception as e:
            return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}
        return {"ok": True, "uiMode": m,
                "note": ("저사양 모드로 저장했어요. 분석기를 다시 시작하면 가벼운 화면으로 열립니다."
                         if m == MODE_LOW else
                         "일반 모드(웹 UI)로 저장했어요. 분석기를 다시 시작하면 새 화면으로 열립니다.")}

    def apply_win_preset(self, key=None, width=None, height=None):
        """🖥 [23차 id 287] 웹 화면에서 고른 창 크기를 지금 창에 바로 적용한다.
           min 1024×576 · 1280x720 · 1600x900 · 1920x1080 · max 최대화.
           auto(내부 기본값)는 코어가 넘겨 주는 '화면 맞춤' 크기를 쓴다."""
        self._hit("apply_win_preset")
        k = win_preset_key(key, default="")
        if k not in WIN_PRESET_KEYS and k != "auto":
            return {"ok": False, "error": "bad-preset"}
        w = self._window
        if w is None:
            return {"ok": False, "error": "no-window"}
        try:
            if k == "max":
                w.maximize()
                return {"ok": True, "preset": k}
            try:
                if getattr(w, "maximized", False):
                    w.restore()
            except Exception:
                pass
            tw, th = WIN_PRESET_SIZES.get(k, (1560, 980))   # auto 기본값
            try:
                if width: tw = int(width)
                if height: th = int(height)
            except Exception:
                pass
            # 🖥 [23차 id 287] 하한이 1180×720이면 최소 프리셋(1024×576)이 막힌다
            tw = max(WIN_MIN_SIZE[0], min(3840, int(tw)))
            th = max(WIN_MIN_SIZE[1], min(2160, int(th)))
            # 🖥 [v84.40.6b id 529] 왼쪽 상단 고정이 아니라 창 가운데 기준으로 크기 변경 —
            #   resize 전에 지금 중심을 재고, resize 뒤 그 중심에 맞춰 move 한다.
            #   위치를 못 읽는 창(테스트 가짜 창 등)은 종전처럼 resize 만 한다.
            _pos = None
            try:
                _pos = centered_preset_pos(w.x, w.y, w.width, w.height, tw, th)
            except Exception:
                _pos = None
            w.resize(tw, th)
            if _pos is not None:
                try:
                    w.move(_pos[0], _pos[1])
                except Exception:
                    _pos = None
            return {"ok": True, "preset": k, "size": [tw, th],
                    "pos": list(_pos) if _pos is not None else None}
        except Exception as e:
            return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}

    def set_voice_pack(self, pack=None):
        self._hit("set_voice_pack")
        s = str(pack or "").strip().lower()
        if s not in VOICE_PACKS:
            return {"ok": False, "error": "bad-pack"}
        if not self._voice_fn:
            return {"ok": False, "error": "no-voice-fn"}
        try:
            self._voice_fn(s)
        except Exception as e:
            return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}
        return {"ok": True, "voicePack": s}

    def reset_settings(self):
        """설정 서랍 「기본값으로 돌아가기」 — 일반 모드 UI 설정을 기본값으로 되돌려 저장한다."""
        self._hit("reset_settings")
        clean, dropped = clean_settings(dict(RESET_SETTINGS))
        result = {"ok": True, "dropped": dropped, "applied": clean}
        if self._settings_fn:
            try:
                extra = self._settings_fn(clean, save=True) or {}
                result.update(extra if isinstance(extra, dict) else {})
            except Exception as e:
                return {"ok": False, "error": "%s: %s" % (type(e).__name__, e), "dropped": dropped}
        result["state"] = self._state()
        return result

    # ── 편의 기능 ──
    def action(self, name=None):
        """상단 메뉴 같은 '코어에 있는 기능' — 웹은 이름만 보내고 코어가 답한다."""
        self._hit("action")
        if not self._action_fn:
            return {"ok": False, "error": "no-action"}
        try:
            return self._action_fn(str(name or "")[:40]) or {"ok": False}
        except Exception as e:
            return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}

    def core_action(self, name=None, payload=None):
        """🎮 [22차 id 276·277] 코어 기능 실행 — 웹은 이름과 인자만 보내고 코어가 답한다.

        팀초대(invite) · 호출자초대(called_roster/called_invite) ·
        내전진행(scrim_lobby/scrim_status/scrim_start/scrim_stop/scrim_mode/rec_send) ·
        팀뽑선정(teampick) 이 모두 이 한 통로를 쓴다(허용 목록은 코어 `_web_core_action`).
        """
        self._hit("core_action")
        if not self._core_fn:
            return {"ok": False, "error": "no-core"}
        if isinstance(payload, dict):
            p = payload
        elif isinstance(payload, list):
            p = {"items": payload}
        else:
            p = {}
        try:
            return self._core_fn(str(name or "")[:40], p) or {"ok": False}
        except Exception as e:
            return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}

    def copy_text(self, text=None):
        self._hit("copy_text")
        s = str(text or "")[:200]
        if not s:
            return {"ok": False, "error": "empty"}
        if not self._clipboard_fn:
            return {"ok": False, "error": "no-clipboard"}
        try:
            return {"ok": bool(self._clipboard_fn(s))}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def open_url(self, url=None):
        self._hit("open_url")
        u = str(url or "").strip()
        if not re.match(r"^https?://", u, re.I):
            return {"ok": False, "error": "bad-url"}
        try:
            self._open_fn(u)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ── 창 ──
    def minimize(self):
        self._hit("minimize")
        try:
            self._window.minimize()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def toggle_max(self):
        self._hit("toggle_max")
        try:
            w = self._window
            if getattr(w, "maximized", False):
                w.restore()
            else:
                w.maximize()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def close(self):
        self._hit("close")
        try:
            self._window.destroy()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def restart_app(self):
        """설정(모드) 적용을 위해 프로그램을 다시 켠다 — 실패해도 창은 살려 둔다."""
        self._hit("restart_app")
        if not self._restart_fn:
            return {"ok": False, "error": "no-restart-fn"}
        try:
            self._restart_fn()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def log(self, msg=None):
        self._hit("log")
        if self._log_fn:
            try:
                self._log_fn(str(msg)[:400])
            except Exception:
                pass
        return {"ok": True}


# ── 창 띄우기 ─────────────────────────────────────────────────────────
def look_for_assets(asset_dir):
    """PyInstaller onedir/onefile 양쪽에서 web_ui 폴더를 찾는다."""
    cands = []
    base = getattr(sys, "_MEIPASS", None)
    if base:
        cands.append(os.path.join(base, "web_ui"))
    try:
        cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web_ui"))
    except Exception:
        pass
    cands.append(os.path.join(os.getcwd(), "web_ui"))
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "index.html")):
            return c
    return ""


def _dark_caption(window):
    """창 제목 표시줄을 앱 배경처럼 어둡게(Windows 10/11). 실패해도 조용히 넘어간다."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        dwm, user32 = ctypes.windll.dwmapi, ctypes.windll.user32
    except Exception:
        return False
    try:
        native = getattr(window, "native", None)
        hwnd = int(getattr(native, "Handle", 0) or 0)
        if not hwnd:
            return False
        def _set(attr, value):
            v = ctypes.c_int(int(value))
            return dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), ctypes.c_uint(attr),
                                             ctypes.byref(v), ctypes.sizeof(v)) in (0, None)
        bg = 0x00140A05          # COLORREF(#050a14) — BGR 순서
        txt = 0x00F3EAE7
        if not _set(20, 1):
            _set(19, 1)
        _set(35, bg)
        _set(36, txt)
        return True
    except Exception:
        return False



# ── [v84.47.07b FixCode-0169] 밴픽툴 온라인 방 생성 ─────────────────────
BANPICK_ROOM_BASE = "https://hth3thmujs.apps.bot-hosting.cloud"
BANPICK_PAGE = "https://kjp1583-art.github.io/squad-analyzer/banpick.html"


def _banpick_name_key(name):
    """[v84.48.01b FixCode-0170] 사람 식별 키 — '#' 태그·공백·대소문자 무시
    (lobby_draft.name_key 와 같은 규칙). gui_data 의 '게임이름#태그'와
    lobby_draft 행의 '게임이름'이 같은 사람으로 묶인다."""
    t = str(name or "").strip()
    if "#" in t:
        t = t.split("#")[0]
    return "".join(t.split()).lower()


def _banpick_clean(names):
    return [str(x).strip() for x in (names or []) if str(x or "").strip()]


def banpick_roster_teams(blue, red, lobby_order=None, spectators=None):
    """대기실 인원 → (블루5, 레드5) 이름 목록. [FixCode-0170] 정규화 키로
    dedupe 하고, 팀 배정자(각 최대 5)는 그 팀을 유지하며 빈자리는
    관전자/미배치(spectators 우선, 그다음 lobby_order 순)로 블루→레드
    순서로 5:5 충원한다. 10명 초과면 팀 배정자 우선·앞 10명만,
    고유 인원 10명 미만이면 None. 표시 이름은 태그 없는 쪽을 우선한다."""
    blue = _banpick_clean(blue)
    red = _banpick_clean(red)
    order = _banpick_clean(lobby_order)
    spec = _banpick_clean(spectators)
    display = {}
    for n in order + spec + blue + red:
        k = _banpick_name_key(n)
        if k and (k not in display or ("#" in display[k] and "#" not in n)):
            display[k] = n

    def _keys(names, exclude=()):
        seen, out = set(exclude), []
        for n in names:
            k = _banpick_name_key(n)
            if k and k not in seen:
                seen.add(k); out.append(k)
        return out

    blue_keys = _keys(blue)[:5]
    red_keys = _keys(red, blue_keys)[:5]
    assigned = blue_keys + red_keys
    # 충원 후보: 관전자 → 로비 순서 → 팀 정원 초과분(배정에서 밀린 인원)
    cand = _keys(spec + order + blue + red, assigned)
    if len(assigned) + len(cand) < 10:
        return None
    for team in (blue_keys, red_keys):
        while len(team) < 5 and cand:
            team.append(cand.pop(0))
    if len(blue_keys) < 5 or len(red_keys) < 5:
        return None
    return ([display[k] for k in blue_keys],
            [display[k] for k in red_keys])


def banpick_room_enc(blue, red, most=None):
    """banpick.html encodeState 호환 enc(base64url 무패딩) — 노밴룰 nb:1 기본 ON."""
    most = most or {}
    # [FixCode-0170] most 키가 '게임이름#태그'여도 태그 없는 로스터 이름과 매칭
    most_by_key = {}
    for k, v in most.items():
        most_by_key.setdefault(_banpick_name_key(k), v)
    def _row(names):
        return [{"n": str(n)[:20],
                 "c": list(most.get(n) or most_by_key.get(_banpick_name_key(n)) or [])[:5]}
                for n in names]
    payload = {"v": 1, "m": "normal", "bo": 1, "cur": 0, "free": 0,
               "t": [["블루팀", 0], ["레드팀", 0]],
               "s": [{"p": [[""] * 5, [""] * 5], "b": [[""] * 5, [""] * 5], "w": ""}],
               "r": [_row(blue), _row(red)], "nb": 1}
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def banpick_room_links(room_id, blue_key, red_key):
    return {"blue": "%s?room=%s&role=blue&key=%s" % (BANPICK_PAGE, room_id, blue_key),
            "red": "%s?room=%s&role=red&key=%s" % (BANPICK_PAGE, room_id, red_key),
            "watch": "%s?room=%s&role=watch" % (BANPICK_PAGE, room_id)}


def banpick_room_create(blue, red, lobby_order=None, most=None, post_fn=None,
                        spectators=None):
    """온라인 밴픽 방 생성 — post_fn(url, body, timeout) -> (status, dict). 실패는 안내 문구로."""
    teams = banpick_roster_teams(blue, red, lobby_order, spectators=spectators)
    if teams is None:
        # [FixCode-0170] 정규화 고유 인원 + 블루/레드/관전 내역 (중복 카운트 금지)
        def _keyset(names, exclude=()):
            return {_banpick_name_key(x) for x in _banpick_clean(names)
                    if _banpick_name_key(x)} - set(exclude)
        b_keys = _keyset(blue)
        r_keys = _keyset(red, b_keys)
        s_keys = _keyset(spectators, b_keys | r_keys)
        n = len(b_keys | r_keys | s_keys | _keyset(lobby_order))
        return {"ok": False, "message": "대기실 인원이 부족해요 — 10명(5:5)이 모여야 "
                "밴픽 방을 만들 수 있어요(현재 %d명 · 블루 %d / 레드 %d / 관전 %d)"
                % (n, len(b_keys), len(r_keys), len(s_keys))}
    b5, r5 = teams
    body = {"enc": banpick_room_enc(b5, r5, most), "pending": "", "ti": 0,
            "kind": "", "side": "", "public": True, "blueName": "블루팀",
            "redName": "레드팀", "blueCaptain": "", "redCaptain": "", "title": ""}
    try:
        status, data = post_fn(BANPICK_ROOM_BASE + "/banpick/room", body, 8)
    except Exception as e:
        return {"ok": False, "message": "밴픽 방 서버에 연결하지 못했어요 — 잠시 후 다시 시도해 주세요 (%s)" % type(e).__name__}
    data = data if isinstance(data, dict) else {}
    if status == 429:
        err = str(data.get("error") or "")
        if err == "too_many_rooms":
            return {"ok": False, "message": "방이 너무 많아요(최대 12개) — 잠시 후 다시 시도해 주세요"}
        return {"ok": False, "message": "잠시 후 다시 시도해 주세요"}
    if status != 200 or not data.get("ok") or not data.get("roomId"):
        return {"ok": False, "message": "밴픽 방을 만들지 못했어요 (HTTP %s%s)" %
                (status, (" · " + str(data.get("error"))) if data.get("error") else "")}
    room_id = str(data["roomId"])
    return {"ok": True, "roomId": room_id, "blue": b5, "red": r5,
            "links": banpick_room_links(room_id, data.get("blueKey") or "",
                                        data.get("redKey") or ""),
            "message": "밴픽 방을 만들었어요"}


# ── [v84.45.31b FixCode-0149] 고스트 밴픽왕 오버레이 독립 창 ──────────────
# 메인 창 안 DOM 패널(#ghostOverlay)을 별도 pywebview 프레임리스 창으로 분리한다.
# 오버레이 창은 쿼리 없는 단독 ghost_overlay.html 로 연다.
# [v84.47.06b FixCode-0168] overlay.html → index.html?overlay=1 리다이렉트는
# pywebview 브리지 주입 레이스로 빈 창이 될 수 있어 제거했다. 단독 페이지가
# window.__squadOverlayMode=true 로 OVERLAY_MODE 판정을 유지한다.
GHOST_OVERLAY_W = 356
GHOST_OVERLAY_H = 640


def _virtual_desktop():
    """가상 데스크톱 영역 (x, y, w, h) — 보조 모니터 음수 좌표 포함. 실패 시 주 모니터."""
    try:
        x, y, w, h = PC.virtual_screen_rect()
        if w > 0 and h > 0:
            return x, y, w, h
    except Exception:
        pass
    return 0, 0, 1920, 1080


def clamp_overlay_pos(pos, width=GHOST_OVERLAY_W, height=GHOST_OVERLAY_H, area=None):
    """저장 위치를 가상 데스크톱 안으로 clamp — 모니터 분리 후 화면 밖 고립 방지.

    [v84.47.06b FixCode-0168] 좌표는 pywebview logical 좌표계로 다룬다. 저장값이
    이상값이거나 가상 데스크톱과 전혀 겹치지 않으면(모니터 분리·DPI 변경 뒤
    화면 밖) 기본 안전 좌표(우측 상단 여백 24px·80px)로 강제한다. 일부만
    걸친 경우는 작업영역 안으로 끌어들인다(음수 좌표 보조 모니터 포함)."""
    ax, ay, aw, ah = area or _virtual_desktop()
    width = max(1, min(int(width), aw)) if aw > 0 else int(width)
    height = max(1, min(int(height), ah)) if ah > 0 else int(height)
    default = (ax + aw - width - 24, ay + 80)
    try:
        x, y = int(pos[0]), int(pos[1])
    except Exception:
        return default
    if x + width <= ax or x >= ax + aw or y + height <= ay or y >= ay + ah:
        return default
    x = max(ax, min(x, ax + aw - width))
    y = max(ay, min(y, ay + ah - height))
    return x, y


def overlay_url(index_url):
    """[v84.47.06b FixCode-0168] index file:// URL → 쿼리 없는 ghost_overlay.html URL.

    리다이렉트(overlay.html → index.html?overlay=1)를 거치지 않고 단독 페이지를
    직접 연다. pywebview create_window(url=...) 에는 쿼리 없는 순수 file://
    경로만 전달한다(FixCode-0159)."""
    base = str(index_url or "").split("?", 1)[0].split("#", 1)[0]
    if base.endswith("/index.html"):
        return base[: -len("index.html")] + "ghost_overlay.html"
    return base.rstrip("/") + "/ghost_overlay.html"


def lolps_url(index_url):
    """[v84.46.04b FixCode-0161] index file:// URL → 쿼리 없는 lolps.html URL.

    고스트 오버레이(FixCode-0159)와 동일하게 pywebview 에는 쿼리 없는 순수
    file:// 경로만 전달한다. 카드 그림은 컨트롤러가 evaluate_js 로 주입한다."""
    base = str(index_url or "").split("?", 1)[0].split("#", 1)[0]
    if base.endswith("/index.html"):
        return base[: -len("index.html")] + "lolps.html"
    return base.rstrip("/") + "/lolps.html"


LOLPS_OVERLAY_W = 520
LOLPS_OVERLAY_H = 640


class LolpsOverlayController:
    """[v84.46.04b FixCode-0161] lol.ps 빌드 카드 웹뷰 독립 오버레이.

    0.5초 주기 스레드가 card_fn()(lolps_build.web_card)을 폴링해 카드가 있으면
    쿼리 없는 lolps.html 창을 띄우고 PNG data URI 를 evaluate_js 로 주입한다.
    카드가 사라지면(밴픽 종료·설정 OFF) 창을 내린다. 창을 직접 닫으면 같은
    카드(key)는 다시 띄우지 않는다(새 챔피언 카드부터 다시 표시)."""

    def __init__(self, wv, api, index_url, cfg, card_fn, save_pos):
        self.wv, self.api, self.cfg = wv, api, cfg
        self.url = lolps_url(index_url)
        self.card_fn, self.save_pos = card_fn, save_pos
        self.overlay = None
        self._stop = threading.Event()
        self._key = None
        self._size = None
        self._dismissed = None
        self._pending_pos = None
        self._pending_at = 0.0

    def start(self, main_window):
        try:
            main_window.events.closed += lambda: self.stop()
        except Exception:
            pass
        t = threading.Thread(target=self._loop, name="lolps-overlay", daemon=True)
        t.start()
        return t

    def stop(self):
        self._stop.set()
        self._destroy()

    def _destroy(self):
        ov, self.overlay = self.overlay, None
        self._key = None
        self._size = None
        if ov is not None:
            try:
                ov.destroy()
            except Exception:
                pass

    def _on_closed(self):
        self._dismissed = self._key
        self.overlay = None
        self._key = None
        self._size = None

    def _on_moved(self, x, y):
        self._pending_pos = [int(x), int(y)]
        self._pending_at = time.time()

    def _flush_pos(self):
        if self._pending_pos and time.time() - self._pending_at >= 1.0:
            pos, self._pending_pos = self._pending_pos, None
            try:
                self.save_pos(pos)
            except Exception:
                pass

    def _push(self, card):
        ov = self.overlay
        if ov is None:
            return
        try:
            ov.evaluate_js("window.__lolpsSet && window.__lolpsSet(%s, %s)"
                           % (json.dumps(card.get("key") or ""),
                              json.dumps(card.get("src") or "")))
        except Exception:
            pass
        size = (int(card.get("w") or LOLPS_OVERLAY_W), int(card.get("h") or LOLPS_OVERLAY_H))
        if size != self._size:
            self._size = size
            try:
                ov.resize(size[0], size[1])
            except Exception:
                pass

    def _create(self, card):
        w = int(card.get("w") or LOLPS_OVERLAY_W)
        h = int(card.get("h") or LOLPS_OVERLAY_H)
        x, y = clamp_overlay_pos(self.cfg.get("lolps_card_pos"), w, h)
        ov = self.wv.create_window(
            "챔피언 빌드 (lol.ps)", url=self.url, js_api=self.api,
            width=w, height=h, x=x, y=y,
            frameless=True, easy_drag=True, shadow=False, on_top=True,
            resizable=False, background_color="#050a14", focus=False,
            text_select=False, confirm_close=False)
        self.overlay = ov
        self._size = (w, h)
        try:
            ov.events.moved += self._on_moved
        except Exception:
            pass
        try:
            ov.events.closed += self._on_closed
        except Exception:
            pass
        try:
            ov.events.loaded += lambda: self._push(card)
        except Exception:
            pass
        self._push(card)

    def _loop(self):
        while not self._stop.wait(0.5):
            try:
                self._flush_pos()
                card = self.card_fn()
            except Exception:
                continue
            try:
                if not card or card.get("key") == self._dismissed:
                    if self.overlay is not None:
                        self._destroy()
                    continue
                if self.overlay is None:
                    self._create(card)
                    self._key = card.get("key")
                elif card.get("key") != self._key:
                    self._key = card.get("key")
                    self._push(card)
            except Exception:
                self.overlay = None
                self._key = None


class GhostOverlayController:
    """0.5초 주기 스레드가 표시 조건을 판단해 오버레이 창을 lazy 생성/파괴한다.
    pywebview 6.2.1: start 후 create_window 는 비-MainThread에서 불러야 즉시 표시된다."""

    def __init__(self, wv, api, index_url, cfg, should_show, save_pos):
        self.wv, self.api, self.cfg = wv, api, cfg
        # [FixCode-0168] 쿼리 없는 단독 ghost_overlay.html 직접 전달(리다이렉트 없음).
        self.url = overlay_url(index_url)
        self.should_show, self.save_pos = should_show, save_pos
        self.overlay = None
        self._stop = threading.Event()
        self._pending_pos = None
        self._pending_at = 0.0
        self._on_top = None

    def start(self, main_window):
        try:
            main_window.events.closed += lambda: self.stop()
        except Exception:
            pass
        t = threading.Thread(target=self._loop, name="ghost-overlay", daemon=True)
        t.start()
        return t

    def stop(self):
        self._stop.set()
        self._destroy()

    def _destroy(self):
        ov, self.overlay = self.overlay, None
        if ov is not None:
            try:
                ov.destroy()
            except Exception:
                pass

    def _create(self):
        x, y = clamp_overlay_pos(self.cfg.get("web_ghost_overlay_pos"))
        self._on_top = bool(self.cfg.get("web_ghost_overlay_top"))
        # [FixCode-0168] transparent 는 켜지 않는다(불투명 배경 유지·가시 렌더 우선).
        print("[overlay] create x=%s y=%s w=%s h=%s on_top=%s transparent=False "
              "frameless=True focus=False background_color=#050a14 url=%s"
              % (x, y, GHOST_OVERLAY_W, GHOST_OVERLAY_H, self._on_top, self.url),
              flush=True)
        ov = self.wv.create_window(
            "고스트 밴픽왕 오버레이", url=self.url, js_api=self.api,
            width=GHOST_OVERLAY_W, height=GHOST_OVERLAY_H, x=x, y=y,
            frameless=True, easy_drag=False, shadow=False, on_top=self._on_top,
            resizable=False, background_color="#050a14", focus=False, hidden=False,
            text_select=False, confirm_close=False)
        self.overlay = ov
        for _name, _fn in (("moved", self._on_moved), ("closed", self._on_closed),
                           ("loaded", self._on_loaded)):
            try:
                _ev = getattr(ov.events, _name)
                _ev += _fn
            except Exception as _e:
                print("[overlay] event bind failed %s: %r" % (_name, _e), flush=True)
        # 생성 직후 표시 상태 복원 — 최소화/숨김으로 굳지 않게 show·restore 시도.
        for _m in ("show", "restore"):
            try:
                getattr(ov, _m)()
            except Exception as _e:
                print("[overlay] %s failed: %r" % (_m, _e), flush=True)

    def _on_loaded(self):
        print("[overlay] loaded", flush=True)

    def _on_closed(self):
        print("[overlay] closed", flush=True)
        self.overlay = None

    def _on_moved(self, x, y):
        self._pending_pos = [int(x), int(y)]
        self._pending_at = time.time()

    def _flush_pos(self):
        if self._pending_pos and time.time() - self._pending_at >= 1.0:
            pos, self._pending_pos = self._pending_pos, None
            try:
                self.save_pos(pos)
            except Exception:
                pass

    def _loop(self):
        while not self._stop.wait(0.5):
            try:
                self._flush_pos()
                want = bool(self.should_show())
            except Exception as _e:
                print("[overlay] should_show failed: %r" % (_e,), flush=True)
                continue
            try:
                if want and self.overlay is None:
                    self._create()
                elif not want and self.overlay is not None:
                    self._destroy()
                elif want and self.overlay is not None:
                    top = bool(self.cfg.get("web_ghost_overlay_top"))
                    if top != self._on_top:
                        self._on_top = top
                        self.overlay.on_top = top
            except Exception as _e:
                print("[overlay] loop failed: %r" % (_e,), flush=True)
                self.overlay = None

def run_web(api, *, cfg=None, asset_dir="", title="스쿼드해체분석기", width=1560, height=980,
            debug=False, on_ready=None, ghost_overlay=None, lolps_overlay=None):
    """웹 화면을 띄우고 **닫힐 때까지** 붙잡고 있는다(성공 True).
       실패는 WebUnavailable — 부르는 쪽이 tkinter 로 내려간다."""
    cfg = cfg or {}
    assets = asset_dir or look_for_assets(asset_dir)
    index_path = os.path.join(assets, "index.html") if assets else ""
    if not index_path or not os.path.isfile(index_path):
        # 넘겨받은 폴더가 비었으면 한 번 더 찾아본다(onedir/onefile 경로 차이 흡수)
        assets = look_for_assets("")
        index_path = os.path.join(assets, "index.html") if assets else ""
    if not index_path or not os.path.isfile(index_path):
        raise WebUnavailable("no-assets", "web_ui/index.html 없음")
    wv = import_webview()
    url = pathlib.Path(index_path).resolve().as_uri()
    kwargs = dict(title=title, url=url, js_api=api, width=int(width), height=int(height),
                  min_size=WIN_MIN_SIZE, background_color="#050a14", resizable=True,
                  text_select=True, confirm_close=False, easy_drag=False)
    if win_preset_key(cfg.get("win_preset")) == "max":
        kwargs["maximized"] = True   # 🖥 [23차 id 287] 최대 크기 프리셋은 시작부터 최대화
    if cfg.get("web_frameless"):
        kwargs.update(frameless=True, easy_drag=False, shadow=True)
    window = None
    try:
        window = wv.create_window(**kwargs)
    except Exception as e:
        # frameless·maximized 가 문제면 그 옵션만 빼고 한 번 더(사용자는 언제나 쓸 수 있어야 한다)
        if kwargs.get("frameless") or kwargs.get("maximized"):
            try:
                kwargs.pop("frameless", None); kwargs.pop("shadow", None); kwargs.pop("maximized", None)
                window = wv.create_window(**kwargs)
            except Exception as e2:
                raise WebUnavailable("create-failed", "%s: %s" % (type(e2).__name__, e2))
        else:
            raise WebUnavailable("create-failed", "%s: %s" % (type(e).__name__, e))
    if window is None:
        raise WebUnavailable("create-failed", "create_window returned None")
    if isinstance(api, WebApi):
        api.attach(window)
    try:
        window.events.shown += lambda: _dark_caption(window)
    except Exception:
        pass
    try:
        if on_ready:
            window.events.loaded += lambda: on_ready(window)
    except Exception:
        pass
    if lolps_overlay and PC.IS_MAC:
        # 고스트 오버레이와 동일 — macOS 백그라운드 create_window 는 AppKit 위반이라 끈다
        # (메인스레드 마샬링 복구 전까지. Windows WebView2 는 정상 동작).
        lolps_overlay = None
    if lolps_overlay:
        # [v84.46.04b FixCode-0161] lol.ps 빌드 카드 웹뷰 오버레이 컨트롤러 시작
        def _start_lolps(_w=window):
            try:
                LolpsOverlayController(wv, api, url, cfg,
                                       lolps_overlay["card_fn"],
                                       lolps_overlay["save_pos"]).start(_w)
            except Exception:
                pass
        try:
            window.events.loaded += _start_lolps
        except Exception:
            pass
    if ghost_overlay and PC.IS_MAC:
        # [PR1 mac] pywebview create_window 를 백그라운드 스레드에서 부르면 AppKit 메인스레드 위반으로 죽는다
        # → macOS 에서는 고스트 오버레이를 끈다(PR3에서 메인스레드 마샬링으로 복구).
        ghost_overlay = None
    if ghost_overlay:
        # [v84.45.31b FixCode-0149] loaded 콜백(별도 스레드)에서 컨트롤러 시작
        def _start_overlay(_w=window):
            try:
                GhostOverlayController(wv, api, url, cfg,
                                       ghost_overlay["should_show"],
                                       ghost_overlay["save_pos"]).start(_w)
            except Exception:
                pass
        try:
            window.events.loaded += _start_overlay
        except Exception:
            pass
    try:
        wv.start(debug=bool(debug))
    except Exception as e:
        raise WebUnavailable("start-failed", "%s: %s" % (type(e).__name__, e))
    return True


def describe(mode, reason="", detail=""):
    """사람에게 보여 줄 한 줄 — 시작 로그·설정 화면에 쓴다."""
    want = MODE_LABEL.get(mode, mode)
    if not reason or reason == "config":
        return want
    why = {"no-webview": "pywebview 없음", "no-webview2": "WebView2 런타임 없음",
           "flag": "실행 인자", "error": "오류", "create-failed": "창 생성 실패",
           "start-failed": "화면 시작 실패", "no-assets": "웹 화면 파일 없음"}.get(reason, reason)
    return "%s (%s%s)" % (want, why, (": " + detail) if detail else "")
