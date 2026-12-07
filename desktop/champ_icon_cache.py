"""🖼 챔피언 초상화·챔프 목록 디스크 캐시 (2026-12-07 사장님 「켤 때마다 초상화를 받는 것 같은데 미리 저장해 두면 안 돼?」)

예전엔 받은 초상화를 메모리에만 들고 있어서 분석기를 끌 때마다 사라졌고, 켤 때마다 인터넷에서 다시 받았다.
게다가 밴픽 카드·스펠 타이머·일반 초상화가 각자 따로 받아서 같은 챔프를 한 실행에 여러 번 받기도 했다.
이제 세 곳 모두 이 모듈을 먼저 본다:
  · 초상화: %APPDATA%\\SquadAnalyzer\\champ_icons\\<영문명>.png — 한 번 받으면 디스크에서 바로 읽는다.
    ICON_MAX_AGE(30일)가 지나면 새로 받아 본다(챔프 아트 변경 반영). 새로 받기에 실패하면 옛 파일을 그대로 쓴다.
  · 챔프 목록(champion.json): ddragon_champs.json — 켤 때 인터넷을 기다리지 않고 이걸로 바로 채우고,
    최신 버전 확인·갱신은 백그라운드에서 한다(예전엔 시작할 때 최대 약 6초를 기다렸다).
Windows 전용 import 가 없어 리눅스에서도 시험할 수 있다(desktop/champ_icon_cache_test.py).
"""
import json
import os
import re
import threading
import time

ICON_MAX_AGE = 30 * 24 * 3600
_DIR = None
_LOCK = threading.Lock()
_MAGIC = (b"\x89PNG", b"\xff\xd8\xff", b"RIFF")   # PNG · JPEG · WEBP


def configure(base_dir):
    """캐시 폴더를 정한다(CONFIG_DIR). 비어 있으면 캐시를 끈다(모든 조회가 None)."""
    global _DIR
    _DIR = os.path.join(base_dir, "champ_icons") if base_dir else None


def _key(name):
    k = re.sub(r"[^A-Za-z0-9_]", "", str(name or ""))
    return k[:64] or None


def _path(name):
    k = _key(name)
    if not (_DIR and k): return None
    return os.path.join(_DIR, k + ".png")


def _valid(raw):
    return bool(raw) and len(raw) > 64 and raw[:4] in _MAGIC


def get(name, allow_stale=False):
    """저장된 초상화 bytes. 없거나 30일이 지났으면 None(allow_stale=True 면 오래된 것도 준다)."""
    p = _path(name)
    if not p: return None
    try:
        st = os.stat(p)
        if not allow_stale and time.time() - st.st_mtime > ICON_MAX_AGE: return None
        with open(p, "rb") as f: raw = f.read()
        return raw if _valid(raw) else None
    except Exception:
        return None


def put(name, raw):
    """받은 초상화를 저장한다(원자적 교체 — 쓰다 꺼져도 반쪽 파일이 남지 않는다). 이상한 데이터는 버린다."""
    p = _path(name)
    if not (p and _valid(raw)): return False
    tmp = p + ".%d.tmp" % threading.get_ident()
    try:
        with _LOCK:
            os.makedirs(_DIR, exist_ok=True)
            with open(tmp, "wb") as f: f.write(raw)
            os.replace(tmp, p)
        return True
    except Exception:
        try: os.remove(tmp)
        except Exception: pass
        return False


def fetch(name, downloader):
    """디스크 → (없거나 오래됨) downloader() → 실패하면 오래된 디스크 파일. downloader 는 bytes|None 을 돌려준다."""
    raw = get(name)
    if raw: return raw
    try: raw = downloader()
    except Exception: raw = None
    if _valid(raw):
        put(name, raw); return raw
    return get(name, allow_stale=True)


# ── 챔프 목록(champion.json) ──────────────────────────────────────────────
def _meta_path():
    return os.path.join(os.path.dirname(_DIR), "ddragon_champs.json") if _DIR else None


def load_champ_meta():
    """(버전, champion.json 의 data) 또는 (None, None)."""
    p = _meta_path()
    if not p: return None, None
    try:
        with open(p, encoding="utf-8") as f: d = json.load(f)
        ver, data = d.get("version"), d.get("data")
        if ver and isinstance(data, dict) and data: return ver, data
    except Exception: pass
    return None, None


def save_champ_meta(version, data):
    p = _meta_path()
    if not (p and version and isinstance(data, dict) and data): return False
    tmp = p + ".tmp"
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f: json.dump({"version": version, "data": data}, f, ensure_ascii=False)
        os.replace(tmp, p)
        return True
    except Exception:
        return False
