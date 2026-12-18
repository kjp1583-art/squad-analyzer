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

QUEUES = (420, 440)          # 솔로랭크, 자유랭크
RECENT_LIMIT = 100           # 최근 랭크 100판 (솔랭+자랭 합산, 최신순)
SHEET_TITLE = "AHRI_RANK100"
HEADER = ["닉네임", "PUUID", "갱신", "최근100판JSON"]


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


def merge_recent(existing, fresh_ids_in_order, fetched, limit=RECENT_LIMIT):
    """기존 [[matchId, champ, win], ...](최신순)에 새 판을 합쳐 최근 limit판만 남긴다.

    fresh_ids_in_order: API가 준 최신순 matchId 목록(솔랭+자랭 합산 정렬 전제 아님 —
    호출부가 두 큐를 번갈아 합친 순서). fetched: {matchId: (champ, win)}.
    이미 아는 판은 기존 값을 재사용하고, 모르는 판은 fetched에 있을 때만 넣는다.
    """
    known = {}
    for row in existing or []:
        try:
            known[str(row[0])] = [str(row[0]), str(row[1]), 1 if row[2] else 0]
        except Exception:
            continue
    out, seen = [], set()
    for mid in fresh_ids_in_order or []:
        mid = str(mid)
        if mid in seen:
            continue
        seen.add(mid)
        if mid in known:
            out.append(known[mid])
        elif mid in (fetched or {}):
            champ, win = fetched[mid]
            out.append([mid, str(champ), 1 if win else 0])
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
    return out[:limit]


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


def encode_row(name, puuid, updated, recent):
    return [str(name), str(puuid or ""), str(updated),
            json.dumps(recent or [], ensure_ascii=False, separators=(",", ":"))]


def decode_rows(rows):
    """시트 행들 → {닉네임: {"puuid":..., "updated":..., "recent":[...]}}."""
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
        out[str(r[0]).strip()] = {
            "puuid": str(r[1]).strip() if len(r) > 1 else "",
            "updated": str(r[2]).strip() if len(r) > 2 else "",
            "recent": recent,
        }
    return out


def fetch_recent(get, puuid, existing, budget, routing="asia", sleep=lambda s: None):
    """한 사람분 증분 수집. get(url)->응답(status_code, json()) 또는 None.

    반환 (recent, used, stopped): used=상세 조회 횟수, stopped=429 등으로 중단 여부.
    이미 아는 matchId는 상세를 다시 받지 않는다(증분). budget 안에서만 상세를 받는다.
    """
    known_ids = set()
    for row in existing or []:
        try:
            known_ids.add(str(row[0]))
        except Exception:
            pass
    ids_by_queue = []
    for queue in QUEUES:
        url = (f"https://{routing}.api.riotgames.com/lol/match/v5/matches/by-puuid/"
               f"{puuid}/ids?queue={queue}&start=0&count={RECENT_LIMIT}")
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
    # 두 큐 최신순 목록을 번갈아 합친다(정확한 시간순은 상세의 gameCreation이 있어야
    # 알지만, 최근 100판 경계에서만 미세하게 어긋나는 수준이라 번갈아 합치기로 충분).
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
            parsed = parse_participant(r.json(), puuid)
        except Exception:
            parsed = None
        if parsed:
            fetched[mid] = parsed
        sleep(0.05)
    return merge_recent(existing, merged_ids, fetched), used, stopped
