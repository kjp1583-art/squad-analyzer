# -*- coding: utf-8 -*-
"""아리 프리셋 전용 랭크 최근 100판 수집 (v84.38.05b, 피클 전달 source 406).

사장님 지시(2026-12-18): 공통 데이터 계층으로 공급하지 않고 아리 프리셋으로
분리한다. 그래서 이 모듈의 집계는 아리 프리셋 모스트 계산에서만 쓰이고,
유미 프리셋·내부티어·솔랭(SOLO_RANK) 경로는 건드리지 않는다.

수집: Riot match-v5 솔로랭크(queue 420)+자유랭크(queue 440) 최근 100판.
대기실 실시간 조회 금지 — 백그라운드 백필 + 새 판만 증분 수집해
AHRI_RANK100 시트에 [닉네임, PUUID, 갱신, JSON]으로 적재하고,
분석기는 저장된 집계를 즉시 읽는다. 429면 그 회차를 멈춘다.
순수 표준 라이브러리 — 창·네트워크 없이 단위 테스트 가능하게 get 콜러블 주입.
"""
import json
import time
from datetime import datetime, timedelta, timezone

QUEUES = (420, 440)          # 솔로랭크, 자유랭크
RECENT_LIMIT = 100           # 최근 랭크 100판 (솔랭+자랭 합산, 최신순)
SHEET_TITLE = "AHRI_RANK100"
HEADER = ["닉네임", "PUUID", "갱신", "최근100판JSON", "작년JSON"]
POS_OK = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY")
ROLLOVER_YEAR = 2027         # [2027-01-01 00:00 KST] 최근100판=올해 · 작년JSON=전년 자동 전환 시작 연도
KST = timezone(timedelta(hours=9))


def kst_year(ms):
    """[v84.38.14b id 455-2] match-v5 gameCreation(ms) → KST 기준 연도."""
    try:
        return time.gmtime((float(ms) or 0) / 1000.0 + 9 * 3600).tm_year
    except Exception:
        return 0


def current_year_kst():
    return time.gmtime(time.time() + 9 * 3600).tm_year


def year_range_epoch(year):
    """연도 → (KST 그 해 1/1, 다음 해 1/1) 에폭 초."""
    import calendar
    a = calendar.timegm((int(year), 1, 1, 0, 0, 0)) - 9 * 3600
    b = calendar.timegm((int(year) + 1, 1, 1, 0, 0, 0)) - 9 * 3600
    return a, b


def kst_datetime(now=None):
    """now(없으면 현재) → KST aware datetime. naive datetime 은 KST 로 보고, epoch 초(s)도 받는다."""
    if now is None:
        return datetime.now(KST)
    if isinstance(now, datetime):
        return now.replace(tzinfo=KST) if now.tzinfo is None else now.astimezone(KST)
    return datetime.fromtimestamp(float(now), KST)


def slot_years(now=None):
    """KST 시각 기준 AHRI_RANK100 슬롯 계획.

    · 2026-12-31 23:59:59 KST 까지: rollover=False — 올해(cur_year) 데이터만 수집(작년 신규 수집 중단)
    · 2027-01-01 00:00 KST 부터: rollover=True — 최근100판=올해, 작년JSON=전년 자동 이관·균형 수집
    반환: {"cur_year": int, "prev_year": int, "rollover": bool}
    """
    cur = kst_datetime(now).year
    return {"cur_year": cur, "prev_year": cur - 1, "rollover": cur >= ROLLOVER_YEAR}


def parse_participant(match_json, puuid):
    """match-v5 상세 → (championName, win) 또는 None."""
    try:
        parts = (match_json or {}).get("info", {}).get("participants") or []
    except Exception:
        return None
    for p in parts:
        if isinstance(p, dict) and p.get("puuid") == puuid:
            champ = str(p.get("championName") or "").strip()
            if champ:
                return champ, bool(p.get("win"))
            return None
    return None


def parse_participant_detail(match_json, puuid):
    """[v84.38.14b id 455-2] match-v5 상세 → {champ, win, pos, year, ts} 또는 None.
       pos = teamPosition(TOP~UTILITY) · year = gameCreation 의 KST 연도 (올해/작년 구분용).
       [v84.42.01b FixCode-0057] ts = gameCreation(ms) 원값 — 최근 랭크 10판을
       솔랭+자랭 합산 시간순으로 자르기 위해 6번째 칸에 함께 저장한다."""
    try:
        info = (match_json or {}).get("info", {}) or {}
        parts = info.get("participants") or []
    except Exception:
        return None
    for p in parts:
        if isinstance(p, dict) and p.get("puuid") == puuid:
            champ = str(p.get("championName") or "").strip()
            if not champ:
                return None
            pos = str(p.get("teamPosition") or "").strip().upper()
            if pos not in POS_OK:
                pos = ""
            try:
                ts = int(info.get("gameCreation") or 0)
            except Exception:
                ts = 0
            return {"champ": champ, "win": bool(p.get("win")), "pos": pos,
                    "year": kst_year(info.get("gameCreation")), "ts": ts}
    return None


def _fresh_row(mid, v):
    """새로 받은 상세값(dict 또는 tuple) → 저장 행 [mid, champ, win, pos, year, ts].
       [v84.42.01b FixCode-0057] 6번째 칸 ts = gameCreation(ms). tuple 경로는
       (champ, win, pos, year, ts) 순서이며 뒤 칸이 없으면 기존 길이 그대로 둔다."""
    if isinstance(v, dict):
        try:
            ts = int(v.get("ts") or 0)
        except Exception:
            ts = 0
        return [str(mid), str(v.get("champ") or ""), 1 if v.get("win") else 0,
                str(v.get("pos") or ""), int(v.get("year") or 0), ts]
    try:
        v = list(v)
    except Exception:
        return None
    if not v or not str(v[0] or "").strip():
        return None
    row = [str(mid), str(v[0]).strip(), 1 if (len(v) > 1 and v[1]) else 0]
    if len(v) > 2:
        row.append(str(v[2] or ""))
    if len(v) > 3:
        try: row.append(int(v[3] or 0))
        except Exception: row.append(0)
    if len(v) > 4:
        try: row.append(int(v[4] or 0))
        except Exception: row.append(0)
    return row


def row_pos(row):
    try:
        p = str(row[3] or "").upper() if len(row) > 3 else ""
    except Exception:
        p = ""
    return p if p in POS_OK else ""


def row_year(row):
    try:
        return int(row[4]) if len(row) > 4 and row[4] else 0
    except Exception:
        return 0


def row_has_detail(row):
    """[v84.38.16b id 478] 포지션·연도까지 저장된 상세 행인지.
    14b 이전에 모은 3열 행([mid, champ, win])은 pos/year 가 없어 B·C 기준 집계에서 빠졌다 —
    fetch_recent 가 한 번 더 상세를 받아 5열로 채울 수 있도록 '아는 판'에서 잠시 뺀다."""
    try:
        return len(row) > 4 and bool(int(row[4] or 0))
    except Exception:
        return False


def row_ts(row):
    """[v84.42.01b FixCode-0057] 6번째 칸 gameCreation(ms). 없으면 0(5열 레거시)."""
    try:
        return int(row[5]) if len(row) > 5 and row[5] else 0
    except Exception:
        return 0


def row_has_ts(row):
    """[v84.42.01b FixCode-0057] gameCreation 까지 저장된 6열 행인지."""
    return row_ts(row) > 0


def match_id_num(mid):
    """[v84.42.01b FixCode-0057] 'KR_12345' → 12345. 파싱 불가면 0(원래 순서 유지용)."""
    try:
        return int(str(mid).rsplit("_", 1)[-1])
    except Exception:
        return 0


def sorted_recent(rows, limit=None):
    """[v84.42.01b FixCode-0057] 최근 판 목록을 시간순(최신 먼저)으로 정렬한다.
       ts(gameCreation)>0 행은 ts 내림차순, ts 없는 레거시 행은 그 뒤에
       KR_ matchId 숫자 내림차순(같으면 원래 순서)으로 둔다 — 백필 전·중간
       과도기에도 예외 없이 근사 순서를 보장한다."""
    def _key(item):
        i, row = item
        ts = row_ts(row)
        if ts:
            return (0, -ts, i)
        try:
            mid = row[0]
        except Exception:
            mid = ""
        return (1, -match_id_num(mid), i)
    out = [row for _i, row in sorted(enumerate(rows or []), key=_key)]
    return out[:limit] if limit is not None else out


def _row_richness(row):
    try:
        return (1 if row_has_ts(row) else 0, 1 if row_has_detail(row) else 0, len(row or []))
    except Exception:
        return (0, 0, 0)


def dedupe_rows(rows):
    """같은 matchId 행은 정보가 더 많은 행(ts·detail 있는 쪽) 하나만 남긴다(나머지 순서 보존)."""
    out, pos = [], {}
    for r in rows or []:
        try:
            mid = str(r[0])
        except Exception:
            continue
        if not mid:
            continue
        if mid in pos:
            i = pos[mid]
            if _row_richness(r) > _row_richness(out[i]):
                out[i] = list(r)
            continue
        pos[mid] = len(out)
        out.append(list(r))
    return out


def rollover_rows(recent, last, cur_year):
    """[2027-01-01 00:00 KST 자동 전환] 최근100판 슬롯을 올해(cur_year) 기준으로 정리한다(멱등).

    · 최근100판JSON 에 남아 있던 전년(cur_year-1) 행은 작년JSON 슬롯으로 이관(병합·중복제거·시간순·100판 상한)
    · 최근100판JSON 은 올해(cur_year) 행만 남긴다(전년 행을 다시 넣지 않는다)
    · 작년JSON 은 전년 행만 남긴다 — 빈 값으로 지우지 않고, 올해 데이터로 덮어쓰지 않는다
    두 번 이상 적용해도 결과가 같다(이미 이관된 행은 그대로).
    """
    cur_year = int(cur_year)
    prev_year = cur_year - 1
    rec = list(recent or [])
    old = list(last or [])
    keep_cur = [r for r in rec if row_year(r) == cur_year]
    carry = [r for r in rec if row_year(r) == prev_year]
    keep_prev = [r for r in old if row_year(r) == prev_year]
    new_recent = sorted_recent(dedupe_rows(keep_cur), RECENT_LIMIT)
    new_last = sorted_recent(dedupe_rows(keep_prev + carry), RECENT_LIMIT)
    return new_recent, new_last


def merge_recent(existing, fresh_ids_in_order, fetched, limit=RECENT_LIMIT):
    """기존 [[matchId, champ, win], ...](최신순)에 새 판을 합쳐 최근 limit판만 남긴다.

    fresh_ids_in_order: API가 준 최신순 matchId 목록(솔랭+자랭 합산 정렬 전제 아님 —
    호출부가 두 큐를 번갈아 합친 순서). fetched: {matchId: (champ, win)}.
    이미 아는 판은 기존 값을 재사용하고, 모르는 판은 fetched에 있을 때만 넣는다.
    [v84.42.01b FixCode-0057] 합친 결과는 sorted_recent 로 시간순 정렬 후 자른다
    (ts>0 내림차순 → ts 없는 레거시는 KR_ 숫자 내림차순 보조 정렬).
    """
    known = {}
    for row in existing or []:
        try:
            # [v84.38.14b id 455-2] 4·5번째(포지션·연도)는 있으면 보존한다
            known[str(row[0])] = [str(row[0]), str(row[1]), 1 if row[2] else 0] + list(row[3:])
        except Exception:
            continue
    out, seen = [], set()
    for mid in fresh_ids_in_order or []:
        mid = str(mid)
        if mid in seen:
            continue
        seen.add(mid)
        # [v84.38.16b id 478] 상세(pos·year)를 새로 받아 온 판은 예전 3열 행보다 우선해 5열로 채운다
        if mid in (fetched or {}):
            nr = _fresh_row(mid, fetched[mid])
            if nr and row_has_detail(nr):
                out.append(nr)
                if len(out) >= limit:
                    break
                continue
        if mid in known:
            out.append(known[mid])
        elif mid in (fetched or {}):
            nr = _fresh_row(mid, fetched[mid])
            if nr: out.append(nr)
        if len(out) >= limit:
            break
    # API 목록이 짧아도(큐 분리 조회 실패 등) 기존 기록은 뒤에 이어 붙여 보존한다.
    if len(out) < limit:
        for row in existing or []:
            try:
                mid = str(row[0])
            except Exception:
                continue
            if mid not in seen:
                seen.add(mid)
                out.append(known[mid])
                if len(out) >= limit:
                    break
    # [v84.42.01b FixCode-0057] 인터리브 순서 그대로 저장하지 않고 시간순으로 정렬해 자른다
    return sorted_recent(out, limit)


def aggregate(recent):
    """[[matchId, champ, win], ...] → ahri_rank_list [{name, count, wins, wr}]."""
    agg = {}
    for row in (recent or [])[:RECENT_LIMIT]:
        try:
            champ, win = str(row[1]).strip(), bool(row[2])
        except Exception:
            continue
        if not champ:
            continue
        a = agg.setdefault(champ, {"name": champ, "count": 0, "wins": 0})
        a["count"] += 1
        a["wins"] += 1 if win else 0
    out = []
    for a in sorted(agg.values(), key=lambda c: (-c["count"], c["name"])):
        a = dict(a)
        a["wr"] = round(100.0 * a["wins"] / a["count"], 1) if a["count"] else 0.0
        out.append(a)
    return out


def aggregate_pos(recent, year=None, current_year=None):
    """[v84.38.14b id 455-2] [{mid, champ, win, pos, year}] → {pos: [{name,count,wins,wr}]}.
       포지션(row[3])이 기록된 행만 — year 를 주면 그 해 판만(연도 없는 옛 행은 current_year 로 간주)."""
    agg = {}
    for row in (recent or []):
        try:
            champ, win = str(row[1]).strip(), bool(row[2])
        except Exception:
            continue
        pos = row_pos(row)
        if not champ or not pos:
            continue
        if year is not None:
            eff = row_year(row) or (int(current_year) if current_year else 0)
            if eff != int(year):
                continue
        a = agg.setdefault(pos, {}).setdefault(champ, {"name": champ, "count": 0, "wins": 0})
        a["count"] += 1; a["wins"] += 1 if win else 0
    out = {}
    for pos, d in agg.items():
        lst = []
        for a in sorted(d.values(), key=lambda c: (-c["count"], c["name"])):
            e = dict(a)
            e["wr"] = round(100.0 * e["wins"] / e["count"], 1) if e["count"] else 0.0
            lst.append(e)
        out[pos] = lst
    return out


def encode_row(name, puuid, updated, recent, last_year=None):
    """[v84.38.14b id 455-2] 5열 — 4열(최근 100판) + 5열(작년 판). 4열만 있던 시트도 그대로 읽힌다."""
    return [str(name), str(puuid or ""), str(updated),
            json.dumps(recent or [], ensure_ascii=False, separators=(",", ":")),
            json.dumps(last_year or [], ensure_ascii=False, separators=(",", ":"))]


def decode_rows(rows):
    """시트 행들 → {닉네임: {"puuid":..., "updated":..., "recent":[...], "last":[...]}}."""
    out = {}
    for r in (rows or [])[1:]:
        if not r or not str(r[0]).strip():
            continue
        try:
            recent = json.loads(r[3]) if len(r) > 3 and str(r[3]).strip() else []
        except Exception:
            recent = []
        if not isinstance(recent, list):
            recent = []
        last_year = []
        try:
            if len(r) > 4 and str(r[4]).strip():
                _lv = json.loads(r[4])
                if isinstance(_lv, list):
                    last_year = _lv
        except Exception:
            last_year = []
        out[str(r[0]).strip()] = {
            "puuid": str(r[1]).strip() if len(r) > 1 else "",
            "updated": str(r[2]).strip() if len(r) > 2 else "",
            "recent": recent,
            "last": last_year,
        }
    return out


def fetch_recent(get, puuid, existing, budget, routing="asia", sleep=lambda s: None, year=None):
    """한 사람분 증분 수집. get(url)->응답(status_code, json()) 또는 None.

    반환 (recent, used, stopped): used=상세 조회 횟수, stopped=429 등으로 중단 여부.
    이미 아는 matchId는 상세를 다시 받지 않는다(증분). budget 안에서만 상세를 받는다.
    [v84.42.01b FixCode-0057] gameCreation(ts)이 없는 기존 5열 행도 1회 소급
    백필 대상이라 '아는 판'에서 뺀다 — 429·예산 소진 시 그 회차는 기존 행을
    보존하고 stopped=True 로 즉시 중단해 다음 회차에서 이어서 백필한다.
    [2027 자동 전환] year 를 주면 그 해(KST 연도) 판만 수집한다 — ids 조회에
    startTime/endTime 을 붙이고, existing 도 그 해 행만 남긴다(다른 해 행은 제외).
    """
    if year is not None:
        year = int(year)
        existing = [r for r in (existing or []) if row_year(r) == year]
    known_ids = set()
    for row in existing or []:
        try:
            # [v84.38.16b id 478] pos·year 가 없는 예전 행은 '아는 판'에서 빼 상세를 다시 받는다
            # [v84.42.01b FixCode-0057] ts 없는 5열 행도 백필 대상이라 함께 뺀다
            if row_has_detail(row) and row_has_ts(row):
                known_ids.add(str(row[0]))
        except Exception:
            pass
    ids_by_queue = []
    for queue in QUEUES:
        url = (f"https://{routing}.api.riotgames.com/lol/match/v5/matches/by-puuid/"
               f"{puuid}/ids?queue={queue}&start=0&count={RECENT_LIMIT}")
        if year is not None:
            a, b = year_range_epoch(year)
            url += f"&startTime={a}&endTime={b}"
        r = get(url)
        if r is None or getattr(r, "status_code", 0) == 429:
            return list(existing or []), 0, True
        if getattr(r, "status_code", 0) != 200:
            ids_by_queue.append([])
            continue
        try:
            ids_by_queue.append([str(x) for x in (r.json() or [])])
        except Exception:
            ids_by_queue.append([])
        sleep(0.05)
    # 두 큐 최신순 목록을 번갈아 합친다(후보 수집 순서일 뿐 — 최종 저장 순서는
    # [v84.42.01b FixCode-0057] merge_recent 가 gameCreation 시간순으로 다시 정렬한다).
    merged_ids, seen = [], set()
    for i in range(RECENT_LIMIT):
        for ids in ids_by_queue:
            if i < len(ids) and ids[i] not in seen:
                seen.add(ids[i])
                merged_ids.append(ids[i])
    fetched, used, stopped = {}, 0, False
    for mid in merged_ids[:RECENT_LIMIT]:
        if mid in known_ids:
            continue
        if used >= budget:
            stopped = True
            break
        r = get(f"https://{routing}.api.riotgames.com/lol/match/v5/matches/{mid}")
        used += 1
        if r is None or getattr(r, "status_code", 0) == 429:
            stopped = True
            break
        if getattr(r, "status_code", 0) != 200:
            continue
        try:
            parsed = parse_participant_detail(r.json(), puuid)
        except Exception:
            parsed = None
        if parsed:
            fetched[mid] = parsed
        sleep(0.05)
    return merge_recent(existing, merged_ids, fetched), used, stopped


def fetch_year(get, puuid, existing, year, budget, routing="asia", sleep=lambda s: None):
    """[v84.38.14b id 455-2] 지난 해(작년) 솔랭+자랭 판을 startTime/endTime 으로 받는다.
       반환 (rows, used, stopped) — rows 는 [mid, champ, win, pos, year] 목록(최신 id 순)."""
    existing = list(existing or [])
    known_ids = set()
    for row in existing:
        try: known_ids.add(str(row[0]))
        except Exception: pass
    a, b = year_range_epoch(year)
    ids_by_queue = []
    for queue in QUEUES:
        url = (f"https://{routing}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
               f"?queue={queue}&start=0&count={RECENT_LIMIT}&startTime={a}&endTime={b}")
        r = get(url)
        if r is None or getattr(r, "status_code", 0) == 429:
            return existing, 0, True
        if getattr(r, "status_code", 0) != 200:
            ids_by_queue.append([]); continue
        try:
            ids_by_queue.append([str(x) for x in (r.json() or [])])
        except Exception:
            ids_by_queue.append([])
        sleep(0.05)
    merged_ids, seen = [], set()
    for i in range(RECENT_LIMIT):
        for ids in ids_by_queue:
            if i < len(ids) and ids[i] not in seen:
                seen.add(ids[i]); merged_ids.append(ids[i])
    fetched, used, stopped = {}, 0, False
    for mid in merged_ids[:RECENT_LIMIT]:
        if mid in known_ids:
            continue
        if used >= budget:
            stopped = True; break
        r = get(f"https://{routing}.api.riotgames.com/lol/match/v5/matches/{mid}")
        used += 1
        if r is None or getattr(r, "status_code", 0) == 429:
            stopped = True; break
        if getattr(r, "status_code", 0) != 200:
            continue
        try:
            parsed = parse_participant_detail(r.json(), puuid)
        except Exception:
            parsed = None
        if parsed:
            parsed["year"] = int(year)
            fetched[mid] = parsed
        sleep(0.05)
    merged = merge_recent(existing, merged_ids, fetched, limit=RECENT_LIMIT)
    return merged, used, stopped
