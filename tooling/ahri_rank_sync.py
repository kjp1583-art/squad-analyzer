#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""📊 AHRI_RANK100 정기 자동 수집 (GitHub Actions · tooling/ahri_rank_sync.py)

아리 프리셋 전용 「최근 솔랭(420)+자랭(440) 100판 · 작년 기록」을 분석기 앱 없이
독립 실행해 Google Sheets 의 AHRI_RANK100 탭에 적재한다.

분석기 desktop/squad_analyzer.py 의 update_ahri_ranks() 와 같은 규칙:
  · 소환사명#태그 수집원 = CLASSIC_NORMAL 시트 '소환사명' 열 (사람별 가장 최근 날짜 행)
  · 대상 필터 = CLAN_TIERS(내부티어 보유자) — LINK_ACCOUNT 부계→본계 폴백 포함(tier_of 와 동일)
  · 수집 = desktop/ahri_rank.py 의 fetch_recent(최근 100판 증분) + fetch_year(작년, 사람당 최대 60건)
  · 회차당 상세 조회 budget 상한(기본 400, 429 가드) · 사람별 오래 안 갱신된 순 → 예전 3열 행 되채우기 우선
  · 저장 = AHRI_RANK100 탭 [닉네임, PUUID, 갱신, 최근100판JSON, 작년JSON] 5열 전체 덮어쓰기

비밀값은 GitHub Secrets(CREDENTIALS_JSON_B64 · APP_SECRETS_B64 · RIOT_API_KEY)에서 환경변수로 받는다.
  · CREDENTIALS_JSON_B64 → 임시 creds.json (서비스계정) → 실행 후 반드시 삭제
  · APP_SECRETS_B64 → 임시 app_secrets.py → RIOT_API_KEY 속성만 ast 로 읽고 삭제(다른 값은 안 읽는다)
  · 어떤 경로로도 비밀값·Riot 키 문자열을 출력하지 않는다(로그는 전부 _redact 를 거친다).

수동 실행:  python3 tooling/ahri_rank_sync.py --budget 400
"""
import argparse
import ast
import base64
import importlib.util
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESKTOP = os.path.join(ROOT, "desktop")
if DESKTOP not in sys.path:
    sys.path.insert(0, DESKTOP)

import ahri_rank  # noqa: E402  (desktop/ahri_rank.py — 순수 표준 라이브러리)

SHEET_ID = "10j2QBdXiyL0_UGKLMDcndieXD7jeMGxVHqH3nj6gJnU"
CLASSIC_TAB = "CLASSIC_NORMAL"
TIERS_TAB = "CLAN_TIERS"
LINK_TAB = "LINK_ACCOUNT"
DEFAULT_BUDGET = 400
MAX_BUDGET = 5000
YEAR_PER_PERSON_CAP = 60
SLEEP_BETWEEN_PEOPLE = 0.3
RIOT_ROUTING = "asia"
AUTH_STATUSES = (401, 403)
SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

_SECRET_VALUES = []   # 출력 직전 마스킹용(값은 절대 밖으로 내보내지 않는다)


def _register_secret(v):
    v = str(v or "").strip()
    if v and v not in _SECRET_VALUES:
        _SECRET_VALUES.append(v)
    return v


def _redact(text):
    """로그 한 줄에서 등록된 비밀값(키·서비스계정 원문 조각)을 지운다."""
    s = str(text)
    for sec in list(_SECRET_VALUES):
        if sec and sec in s:
            s = s.replace(sec, "***")
    return s


def log(msg):
    print(_redact(msg), flush=True)


def tnorm(s):
    """분석기 tnorm 과 동일: '#' 앞 · 소문자 · 공백 제거."""
    return "".join(str(s or "").split("#")[0].lower().split())


def base_name(s):
    return str(s or "").split("#")[0].strip()


def _alt_key(name):
    """LINK_ACCOUNT 부계정 키 규칙 — 분석기 _apply_link_account_rows 와 동일(소문자, # 앞, 앞뒤 공백 제거)."""
    return str(name or "").split("#")[0].strip().lower()


# ─────────────────────────── 시트 행 해석 ───────────────────────────
def build_rid_map(rows):
    """CLASSIC_NORMAL 행 → {tnorm(소환사명): (날짜, '소환사명#태그')} — 사람별 가장 최근 행."""
    out = {}
    rows = list(rows or [])
    if not rows:
        return out
    h = rows[0]
    ni = h.index("소환사명") if "소환사명" in h else 2
    di = h.index("날짜") if "날짜" in h else -1
    for r in rows[1:]:
        if len(r) <= ni:
            continue
        rid = str(r[ni]).strip()
        if "#" not in rid:
            continue
        dt = str(r[di]).strip() if 0 <= di < len(r) else ""
        k = tnorm(rid)
        if not k:
            continue
        if k not in out or dt >= out[k][0]:
            out[k] = (dt, rid)
    return out


def parse_tiers(rows):
    """CLAN_TIERS 행 → {tnorm(닉네임): 티어}. 분석기 load_clan_tiers 와 동일 규칙."""
    out = {}
    rows = list(rows or [])
    if len(rows) < 2:
        return out
    h = rows[0]
    ni = h.index("닉네임") if "닉네임" in h else 0
    ti = h.index("티어") if "티어" in h else 1
    for r in rows[1:]:
        if len(r) > max(ni, ti):
            nm = str(r[ni]).strip()
            t = str(r[ti]).strip()
            if nm and t:
                out[tnorm(nm)] = t
    return out


def parse_alt_map(rows):
    """LINK_ACCOUNT 행 → {부계정 base(소문자): 본계정 이름}. 분석기 _apply_link_account_rows 와 동일."""
    out = {}
    rows = list(rows or [])
    for r in rows[1:]:
        if len(r) >= 2 and str(r[0]).strip() and str(r[1]).strip():
            out[_alt_key(r[1])] = str(r[0]).strip()
    return out


def main_name(name, alt_map):
    """분석기 get_main_name 과 동일 — 부계 닉이면 LINK_ACCOUNT 본계 이름."""
    return (alt_map or {}).get(_alt_key(name), base_name(name))


def tier_of(name, tiers, alt_map):
    """분석기 tier_of 와 동일 — 본 닉 티어, 없으면 본계 이름으로 폴백."""
    t = tiers.get(tnorm(name))
    if t:
        return t
    mn = main_name(name, alt_map)
    if mn and tnorm(mn) != tnorm(name):
        return tiers.get(tnorm(mn))
    return None


def pick_targets(classic_rows, tier_rows, link_rows=None):
    """수집 대상(표시 닉네임)과 rid_map 을 고른다.

    · CLASSIC_NORMAL 에서 '소환사명#태그' 를 모아 사람별 가장 최근 표시 닉(태그 뗀 base)을 정한다
    · LINK_ACCOUNT 로 부계→본계를 한 사람으로 묶고, 최신 행이 가리키는 이름을 표시 닉으로 쓴다
      (분석기 HOF global_stats 의 display_name = 가장 최근 판의 닉 과 같은 규칙)
    · CLAN_TIERS 에 티어가 있는 사람만(부계 티어 → 본계 폴백 포함)
    반환: (targets[list[str]], rid_map{tnorm: (날짜, '닉#태그')})
    """
    rid_map = build_rid_map(classic_rows)
    tiers = parse_tiers(tier_rows)
    alt_map = parse_alt_map(link_rows)
    rows = list(classic_rows or [])
    if not rows or not rid_map or not tiers:
        return [], rid_map
    h = rows[0]
    ni = h.index("소환사명") if "소환사명" in h else 2
    di = h.index("날짜") if "날짜" in h else -1
    latest = {}   # canon tnorm -> (date, display base name)
    for r in rows[1:]:
        if len(r) <= ni:
            continue
        rid = str(r[ni]).strip()
        if "#" not in rid:
            continue
        dt = str(r[di]).strip() if 0 <= di < len(r) else ""
        base = base_name(rid)
        ck = tnorm(main_name(base, alt_map))
        if not ck:
            continue
        if ck not in latest or dt >= latest[ck][0]:
            latest[ck] = (dt, base)
    targets = []
    for ck in sorted(latest):
        disp = latest[ck][1]
        if not tier_of(disp, tiers, alt_map):
            continue
        if tnorm(disp) not in rid_map:
            continue
        targets.append(disp)
    # 같은 표시 닉이 두 번 들어가지 않도록(이론상 불가하지만) 순서 보존 제거
    seen, uniq = set(), []
    for nm in targets:
        if nm not in seen:
            seen.add(nm)
            uniq.append(nm)
    return uniq, rid_map


def sort_targets(targets, prev):
    """분석기 update_ahri_ranks 정렬 규칙: 예전 3열 행(pos·year 없음) 되채우기 우선 → 오래 안 갱신된 순.
       [v84.42.01b FixCode-0057] gameCreation(ts) 없는 5열 행 백필 대상도 함께 센다."""
    def _legacy_rows(nm):
        try:
            return sum(1 for r in ((prev.get(nm) or {}).get("recent") or [])
                       if not ahri_rank.row_has_detail(r) or not ahri_rank.row_has_ts(r))
        except Exception:
            return 0
    return sorted(targets, key=lambda nm: (-_legacy_rows(nm), (prev.get(nm) or {}).get("updated") or ""))


# ─────────────────────────── Riot 수집 ───────────────────────────
MAX_429_RETRIES = 6            # 한 요청이 429 를 만나도 기다렸다 다시 해 보는 횟수
MAX_429_WAIT_EACH = 90.0       # 429 Retry-After 1회 대기 상한(초)
MAX_ROUND_429_WAIT = 900.0     # 회차당 429 대기 총합 상한(초) — 넘기면 그 회차를 멈춘다(잡 타임아웃 30분 안)


def riot_get(url, headers, timeout=10, sleep=time.sleep, max_429=MAX_429_RETRIES, wait_state=None):
    """분석기 _riot_get 과 같은 재시도 규칙 — 429 는 Retry-After 로 최대 2회, 5xx·타임아웃 1회.

    [2026-12-20] 429 는 Retry-After(초)를 존중해 최대 max_429 회까지 기다렸다 다시 보낸다.
    Riot 개발용 키의 '100요청/2분' 한도에 걸려도 회차 예산(budget 400)을 다 쓰도록.
    wait_state({"left": 초, "count": n}) 를 주면 회차 총 대기(MAX_ROUND_429_WAIT)를 넘길 때는
    기다리지 않고 429 를 그대로 돌려 그 회차를 멈춘다.
    """
    import requests
    n429 = ntmp = 0
    while True:
        try:
            r = requests.get(url, headers=headers, timeout=timeout)
        except Exception:
            if ntmp >= 1:
                return None
            ntmp += 1
            sleep(1.0)
            continue
        if r.status_code == 429 and n429 < max_429:
            try:
                ra = float(r.headers.get("Retry-After", 3))
            except Exception:
                ra = 3.0
            wait = min(max(ra + 0.5, 2.0), MAX_429_WAIT_EACH)
            if wait_state is not None:
                if float(wait_state.get("left", 0.0)) < wait:
                    return r
                wait_state["left"] = float(wait_state.get("left", 0.0)) - wait
                wait_state["count"] = int(wait_state.get("count", 0)) + 1
            n429 += 1
            sleep(wait)
            continue
        if 500 <= r.status_code < 600 and ntmp < 1:
            ntmp += 1
            sleep(1.5)
            continue
        return r


def make_get(key, sleep=time.sleep, getter=None, wait_state=None):
    """X-Riot-Token 헤더를 붙인 get(url) — 키는 클로저에만 있다."""
    headers = {"X-Riot-Token": key}
    if getter is not None:
        return lambda url: getter(url, headers)
    if wait_state is None:
        wait_state = {"left": MAX_ROUND_429_WAIT, "count": 0}
    return lambda url: riot_get(url, headers, sleep=sleep, wait_state=wait_state)


def run_sync(*, targets, rid_map, prev, get, budget=DEFAULT_BUDGET, sleep=time.sleep,
             out=log, time_str=None):
    """대상 목록을 예산 안에서 증분 수집한다(시트 쓰기 없음 — 순수 로직).

    get(url) -> 응답(status_code, json()) 또는 None.
    반환: {"out": {닉: {...}}, "done": int, "used": int, "auth_status": int,
           "stopped_rate": bool, "rows": 시트에 쓸 2차원 배열 또는 None}
    """
    budget = max(0, int(budget))
    # 갱신 시각은 분석기(호스트, KST)와 같은 표기 — 러너는 UTC 라 +9h 로 맞춘다
    time_str = time_str or (lambda: time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + 9 * 3600)))
    targets = sort_targets(list(targets or []), prev or {})
    state = {"auth_status": 0}

    def _get(url):
        # 인증 거절(401/403) 뒤에는 네트워크를 때리지 않고 None — fetch_recent 가 그 회차를 멈춘다
        if state["auth_status"]:
            return None
        r = get(url)
        st = int(getattr(r, "status_code", 0) or 0) if r is not None else 0
        if st in AUTH_STATUSES:
            state["auth_status"] = st
        return r

    outd = dict(prev or {})
    used_total, done, changed, account_fail, stopped_rate = 0, 0, 0, 0, False
    for nm in targets:
        if used_total >= budget or state["auth_status"]:
            break
        rr = rid_map.get(tnorm(nm))
        if not rr:
            continue
        rid = rr[1]
        puuid = (prev.get(nm) or {}).get("puuid") or ""
        if not puuid:
            try:
                gn, tl = rid.rsplit("#", 1)
                ar = _get("https://%s.api.riotgames.com/riot/account/v1/accounts/by-riot-id/"
                          "%s/%s" % (RIOT_ROUTING, urllib.parse.quote(gn.strip()), urllib.parse.quote(tl.strip())))
            except Exception:
                ar = None
            if ar is None or state["auth_status"]:
                if state["auth_status"]:
                    break
                account_fail += 1
                continue
            if getattr(ar, "status_code", 0) != 200:
                account_fail += 1
                continue
            try:
                puuid = ar.json().get("puuid") or ""
            except Exception:
                puuid = ""
            if not puuid:
                account_fail += 1
                continue
        existing = (prev.get(nm) or {}).get("recent") or []
        recent, used, stopped = ahri_rank.fetch_recent(
            _get, puuid, existing, budget - used_total, routing=RIOT_ROUTING, sleep=sleep)
        used_total += used
        if state["auth_status"]:
            break
        person_used = used
        # fetch_recent 의 stopped 는 ① 이번 회차 예산 소진 ② 429/네트워크 중단 둘 다 —
        #   예산이 아직 남았는데 멈췄다면 ②이므로 그 회차를 끝낸다.
        person_stopped = bool(stopped) and used_total < budget
        existing_last = (prev.get(nm) or {}).get("last") or []
        last = existing_last
        if not stopped and used_total < budget:
            py = ahri_rank.current_year_kst() - 1
            last2, used2, stopped2 = ahri_rank.fetch_year(
                _get, puuid, existing_last, py, min(budget - used_total, YEAR_PER_PERSON_CAP),
                routing=RIOT_ROUTING, sleep=sleep)
            used_total += used2
            person_used += used2
            if state["auth_status"]:
                break
            if last2:
                last = last2
            # stopped2 는 사람당 작년 상한(60)에 닿았을 때도 True — 예산이 남아 있으면 다음 사람도 시도한다.
            # (진짜 429/네트워크였다면 다음 사람의 ids 조회가 곧바로 멈춰 회차가 끝난다.)
        if recent or last:
            if person_used > 0 or nm not in (prev or {}):
                outd[nm] = {"puuid": puuid, "updated": time_str(), "recent": recent, "last": last}
                done += 1
                if person_used > 0:
                    changed += 1
            else:
                # 새로 받은 판 없음 — 기존 행(갱신 시각 포함)을 그대로 둔다
                outd[nm] = {"puuid": puuid, "updated": (prev.get(nm) or {}).get("updated") or "",
                            "recent": recent, "last": last}
        if person_stopped:
            stopped_rate = True
            break
        try:
            sleep(SLEEP_BETWEEN_PEOPLE)
        except Exception:
            pass
    rows = build_sheet_rows(outd) if changed else None
    return {"out": outd, "done": done, "changed": changed, "used": used_total,
            "auth_status": state["auth_status"], "stopped_rate": stopped_rate,
            "account_fail": account_fail, "rows": rows}


def build_sheet_rows(out_map):
    """{닉: {...}} → AHRI_RANK100 시트 2차원 배열(헤더 포함, 닉 가나다/영문 정렬)."""
    return [list(ahri_rank.HEADER)] + [
        ahri_rank.encode_row(nm, v.get("puuid"), v.get("updated"), v.get("recent"), v.get("last"))
        for nm, v in sorted((out_map or {}).items())
    ]


# ─────────────────────────── 비밀값 취급 ───────────────────────────
def decode_b64_env(name):
    """base64 환경변수 → bytes (공백 제거, 내용은 절대 출력하지 않는다)."""
    raw = os.environ.get(name) or ""
    s = re.sub(r"\s", "", raw)
    if not s:
        return b""
    return base64.b64decode(s)


def read_secret_attr(path, attr="RIOT_API_KEY"):
    """임시 app_secrets.py 에서 attr 문자열만 안전하게 꺼낸다(실행하지 않고 ast 로만 읽음).

    모듈을 import 하지 않으므로 __pycache__ 에 비밀값이 남지 않는다. 못 찾으면 "".
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=os.path.basename(path))
    except Exception:
        return ""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == attr:
                    try:
                        v = ast.literal_eval(node.value)
                        if isinstance(v, str) and v.strip():
                            return _register_secret(v.strip())
                    except Exception:
                        return ""
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == attr:
            try:
                v = ast.literal_eval(node.value)
                if isinstance(v, str) and v.strip():
                    return _register_secret(v.strip())
            except Exception:
                return ""
    return ""


def cleanup_temp_paths(paths):
    """임시 비밀 파일·pycache 를 지운다. 남은 파일이 있으면 False."""
    ok = True
    for p in paths:
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            ok = False
        if os.path.exists(p):
            ok = False
    return ok


def candidate_keys(secret_file, env=None):
    """Riot 키 후보 — APP_SECRETS_B64(app_secrets.py) 값 우선, 환경변수 RIOT_API_KEY 는 다음."""
    env = os.environ if env is None else env
    keys = []
    if secret_file and os.path.exists(secret_file):
        k = read_secret_attr(secret_file, "RIOT_API_KEY")
        if k:
            keys.append(k)
    ek = _register_secret((env.get("RIOT_API_KEY") or "").strip())
    if ek and ek not in keys:
        keys.append(ek)
    return keys


def resolve_budget(value, default=DEFAULT_BUDGET):
    try:
        b = int(str(value).strip())
    except Exception:
        return default
    if b < 0:
        return default
    return min(b, MAX_BUDGET)


# ─────────────────────────── 실행 ───────────────────────────
def _open_sheet(creds_path):
    import gspread
    from oauth2client.service_account import ServiceAccountCredentials
    creds = ServiceAccountCredentials.from_json_keyfile_name(creds_path, SCOPE)
    return gspread.authorize(creds).open_by_key(SHEET_ID)


def main(argv=None):
    ap = argparse.ArgumentParser(description="AHRI_RANK100 자동 수집")
    ap.add_argument("--budget", default=None, help="회차당 Riot 상세 조회 상한(기본 400)")
    args = ap.parse_args(argv)
    budget = resolve_budget(args.budget if args.budget is not None else os.environ.get("BUDGET"),
                            DEFAULT_BUDGET)
    log(f"[ahri-rank] 시작 · 예산 {budget}건")

    creds_path = os.path.join(ROOT, "creds.json")
    secrets_path = os.path.join(ROOT, "app_secrets.py")
    temps = [creds_path, secrets_path,
             os.path.join(ROOT, "__pycache__", "app_secrets.cpython-%d%d.pyc" % sys.version_info[:2])]
    try:
        try:
            creds_bytes = decode_b64_env("CREDENTIALS_JSON_B64")
        except Exception:
            creds_bytes = b""
        if not creds_bytes:
            log("❌ CREDENTIALS_JSON_B64 시크릿이 없습니다.")
            return 1
        _register_secret(creds_bytes.decode("utf-8", "replace"))
        with open(creds_path, "wb") as f:
            f.write(creds_bytes)
        try:
            apps_bytes = decode_b64_env("APP_SECRETS_B64")
        except Exception:
            apps_bytes = b""
        if apps_bytes:
            _register_secret(apps_bytes.decode("utf-8", "replace"))
            with open(secrets_path, "w", encoding="utf-8") as f:
                f.write(apps_bytes.decode("utf-8", "replace"))
        keys = candidate_keys(secrets_path if os.path.exists(secrets_path) else None)
        if not keys:
            log("❌ Riot API 키가 없습니다 (APP_SECRETS_B64.RIOT_API_KEY · RIOT_API_KEY 모두 비어 있음).")
            return 1
        log(f"[ahri-rank] Riot 키 후보 {len(keys)}개 로드")

        try:
            ss = _open_sheet(creds_path)
        except Exception as e:
            log(f"❌ 시트 접속 실패: {type(e).__name__}")
            return 1

        try:
            classic_rows = ss.worksheet(CLASSIC_TAB).get_all_values()
        except Exception as e:
            log(f"❌ {CLASSIC_TAB} 읽기 실패: {type(e).__name__}")
            return 1
        try:
            tier_rows = ss.worksheet(TIERS_TAB).get_all_values()
        except Exception as e:
            log(f"❌ {TIERS_TAB} 읽기 실패: {type(e).__name__}")
            return 1
        try:
            link_rows = ss.worksheet(LINK_TAB).get_all_values()
        except Exception:
            link_rows = None   # LINK_ACCOUNT 없어도 부계 폴백만 빠지고 진행

        targets, rid_map = pick_targets(classic_rows, tier_rows, link_rows)
        log(f"[ahri-rank] {CLASSIC_TAB} 소환사명 {len(rid_map)}명 · 내부티어 보유 대상 {len(targets)}명")
        if not targets:
            log("⚠ 수집 대상이 0명입니다 — 시트(CLASSIC_NORMAL·CLAN_TIERS) 확인 필요.")
            return 1

        import gspread
        try:
            ws = ss.worksheet(ahri_rank.SHEET_TITLE)
            created = False
        except gspread.exceptions.WorksheetNotFound:
            ws = ss.add_worksheet(title=ahri_rank.SHEET_TITLE, rows="400", cols="5")
            created = True
        except Exception as e:
            log(f"❌ {ahri_rank.SHEET_TITLE} 탭 접근 실패: {type(e).__name__}")
            return 1
        log(f"[ahri-rank] {ahri_rank.SHEET_TITLE} 탭 {'생성' if created else '기존'} 사용")
        try:
            prev = ahri_rank.decode_rows(ws.get_all_values() or [])
        except Exception as e:
            log(f"❌ {ahri_rank.SHEET_TITLE} 읽기 실패: {type(e).__name__}")
            return 1
        log(f"[ahri-rank] 기존 적재 {len(prev)}명")

        result = None
        for ki, key in enumerate(keys):
            get = make_get(key)
            result = run_sync(targets=targets, rid_map=rid_map, prev=prev, get=get,
                              budget=budget, sleep=time.sleep)
            if result["auth_status"] and ki + 1 < len(keys):
                log(f"[ahri-rank] Riot 키 후보 {ki + 1}번 인증 거절(HTTP {result['auth_status']}) — 다음 후보로 재시도")
                continue
            break

        if result["auth_status"]:
            log(f"❌ Riot API 인증 거절(HTTP {result['auth_status']}) — RIOT_API_KEY 만료/무효로 보입니다. 수집한 사람 0명, 시트 변경 없음.")
            return 2
        if result["changed"] <= 0 or not result["rows"]:
            if result["stopped_rate"]:
                log(f"⚠ 429/네트워크로 수집 중단 · 상세 조회 {result['used']}건 · 시트 변경 없음")
                return 1
            if result["account_fail"] and result["used"] == 0:
                log(f"❌ Riot 계정 조회 실패 {result['account_fail']}명 · 상세 조회 0건 — 시트 변경 없음")
                return 1
            log("ℹ 새로 받은 판 없음(이미 최신) — 시트 변경 없음")
            return 0

        rows = result["rows"]
        try:
            if getattr(ws, "row_count", len(rows)) < len(rows):
                ws.add_rows(len(rows) - ws.row_count + 20)
            try:
                if getattr(ws, "col_count", 5) < 5:
                    ws.add_cols(5 - ws.col_count)
            except Exception:
                pass
            ws.clear()
            ws.update(values=rows, range_name="A1")
        except Exception as e:
            log(f"❌ {ahri_rank.SHEET_TITLE} 기록 실패: {type(e).__name__}")
            return 1
        log(f"[ahri-rank] {ahri_rank.SHEET_TITLE} 갱신 {result['done']}명 · 상세 조회 {result['used']}건 · 시트 {len(rows) - 1}행")
        if result["stopped_rate"]:
            log("⚠ 회차 중단(429/네트워크) — 남은 인원은 다음 회차에 이어서 수집")
        return 0
    finally:
        if not cleanup_temp_paths(temps):
            log("⚠ 임시 비밀 파일 정리가 불완전합니다.")


if __name__ == "__main__":
    sys.exit(main())
