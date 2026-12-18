# -*- coding: utf-8 -*-
"""SOLO_RANK 주간 스냅샷(append-only) — 🗓 2026-12-18 회의 세션 18 · 사장님 승인 「SOLO_RANK 주 1회 스냅샷 자동 저장」.

확정안: aichat-data design/tier-eval-v2-protocol-r18.md §2-5
- 같은 스프레드시트의 새 탭 SOLO_RANK_HISTORY 에 **덧붙이기만** 한다(지우거나 고치지 않는다).
  기존 SOLO_RANK(최신값 탭)는 앱·웹이 읽는 그대로 — 덮어쓰기 구조·열 순서를 바꾸지 않는다.
- 주기: 매주 월요일 06:00 KST 1회. 그 주(ISO 주) 행이 이미 있으면 다시 쓰지 않는다(주당 멱등).
  PC 가 꺼져 월요일을 놓치면 그 주 안의 다음 수집 때 1회 보충(스냅샷시각 = 실제 실행 시각).
  탭에 행이 하나도 없으면(처음) 요일과 무관하게 바로 1회(W0).
- 값은 update_solo_ranks() 가 Riot league-v4 로 방금 조회한 것 그대로 — 새 외부 수집·새 API 없음.
  수집 0건·급감 보호에 걸려 SOLO_RANK 를 안 쓴 회차는 여기도 안 쓴다(호출부가 성공 뒤에만 부른다).

순수 함수 모듈 — 시트 객체는 호출부가 넘긴다(get_all_values · append_rows 만 쓴다).
"""
import datetime as _dt

TAB = "SOLO_RANK_HISTORY"
HEADER = ["스냅샷시각", "주차", "키", "닉네임", "롤닉", "큐", "티어", "랭크", "LP", "승", "패", "판수", "점수", "출처"]
QUEUE = "RANKED_SOLO_5x5"
KST = _dt.timezone(_dt.timedelta(hours=9))
DUE_WEEKDAY, DUE_HOUR = 0, 6          # 월요일 06:00 KST


def now_kst(ts=None):
    return _dt.datetime.fromtimestamp(ts, KST) if ts is not None else _dt.datetime.now(KST)


def iso_week(d):
    y, w, _ = d.isocalendar()
    return "%04d-W%02d" % (y, w)


def week_due_at(d):
    """d 가 속한 ISO 주의 정기 시각(월요일 06:00 KST)."""
    d = d.astimezone(KST)
    mon = (d - _dt.timedelta(days=d.weekday())).replace(hour=DUE_HOUR, minute=0, second=0, microsecond=0)
    return mon


def next_due_after(d):
    """d 이후 처음 오는 월요일 06:00 KST."""
    due = week_due_at(d)
    return due if d < due else due + _dt.timedelta(days=7)


def weeks_in(rows):
    """탭의 기존 행 → 이미 찍힌 주차 집합(헤더·빈 행 무시)."""
    out = set()
    if not rows: return out
    h = list(rows[0])
    wi = h.index("주차") if "주차" in h else 1
    for r in rows[1:]:
        if len(r) > wi and str(r[wi]).strip(): out.add(str(r[wi]).strip())
    return out


def should_snapshot(existing_rows, d):
    """(찍을지, 이유) — 처음이면 바로, 아니면 이번 주 정기 시각이 지났고 이번 주 행이 없을 때만."""
    weeks = weeks_in(existing_rows)
    wk = iso_week(d)
    if not weeks: return True, "W0(첫 스냅샷)"
    if wk in weeks: return False, "이번 주(%s) 이미 있음" % wk
    if d < week_due_at(d): return False, "정기 시각 전(월 06:00 KST)"
    return True, "정기" if d < week_due_at(d) + _dt.timedelta(hours=12) else "보충"


def split_tier(tier_txt):
    """'DIAMOND II' → ('DIAMOND', 'II') · 'MASTER I' → ('MASTER', 'I') · 'UNRANKED' → ('UNRANKED', '')."""
    p = str(tier_txt or "").split()
    return (p[0] if p else "", p[1] if len(p) > 1 else "")


def build_rows(entries, d, tnorm):
    """entries: [{name, riot, tier, rank, lp, wins, losses, score, source}] → 14열 행 목록(같은 키는 한 번만)."""
    stamp, wk = d.strftime("%Y-%m-%d %H:%M"), iso_week(d)
    out, seen = [], set()
    for e in entries or ():
        nm = str(e.get("name") or "").strip()
        k = tnorm(nm)
        if not k or k in seen: continue
        seen.add(k)
        def _i(v):
            try: return int(v)
            except Exception: return ""
        w, l = _i(e.get("wins")), _i(e.get("losses"))
        games = (w + l) if isinstance(w, int) and isinstance(l, int) else ""
        sc = e.get("score")
        out.append([stamp, wk, k, nm, str(e.get("riot") or ""), QUEUE, str(e.get("tier") or ""), str(e.get("rank") or ""),
                    _i(e.get("lp")) if e.get("lp") not in (None, "") else "", w, l, games,
                    "" if sc in (None, "") else sc, str(e.get("source") or "")])
    return out


def append_snapshot(ws, entries, d, tnorm, log=print):
    """ws(SOLO_RANK_HISTORY) 에 이번 주 스냅샷을 1회 덧붙인다. 반환 = 덧붙인 행 수(안 썼으면 0)."""
    try:
        existing = ws.get_all_values() or []
    except Exception as e:
        log("[solo-hist] 기존 행 읽기 실패 — 이번 회차 건너뜀(중복 방지): %s" % type(e).__name__)
        return 0
    go, why = should_snapshot(existing, d)
    if not go:
        return 0
    rows = build_rows(entries, d, tnorm)
    if not any(str(r[12]).strip() for r in rows):
        log("[solo-hist] 솔랭 점수 있는 행 0건 — 스냅샷 안 씀")
        return 0
    if not existing or not existing[0] or str(existing[0][0]).strip() != HEADER[0]:
        if existing and any(any(str(c).strip() for c in r) for r in existing):
            log("[solo-hist] %s 첫 행이 머리글이 아님 — 덮어쓰지 않고 건너뜀" % TAB)
            return 0
        rows = [HEADER] + rows
    ws.append_rows(rows, value_input_option="RAW")
    n = len(rows) - (1 if rows and rows[0] is HEADER else 0)
    log("[solo-hist] %s %s %d명 덧붙임(%s)" % (TAB, iso_week(d), n, why))
    return n
