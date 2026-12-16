"""고스트밴픽왕 v2 점수 — 순수 함수만(네트워크·Tk·LCU 없음). 설계: docs/ghostbanpick_v2_plan.md · 로그: docs/coach_log_schema_v2.md

지금(2026-12-17)은 **백테스트·로그 전용**이다. 분석기 squad_analyzer.py 는 이 파일을 아직 부르지 않는다
(분석기 반영·릴리스는 사장님 지시 때만). 숫자 상수는 백테스트로 고른 뒤 여기 한 곳에서 바꾼다.

  · shrink        — 베이지안 수축 승률 (w + k·μ) / (g + k)
  · ngame_weight  — 최근 N판 반감기 감쇠 0.5^(i/H)  (i = 그 사람의 최근 판 순번, 0 = 가장 최근)
  · skill         — 숙련 = 수축승률 + 0.3·min(1, 유효표본/40)
  · ban_v2        — 밴 가치 = 등장확률 × (기본 위협 + λ·2순위 낙폭)
  · pick_v2       — 픽 가치 = 수축승률 − 남은 내 대체 픽 중 최고 + 조합 결핍 소가산
  · conf_grade    — 확신도 상/중/하
  · log_line      — 스키마 v2 한 줄(dict)
"""
import json

K_BAN = 10          # 밴 쪽 수축 강도(백테스트 격자 5/10/15/20)
K_PICK_MULT = 1.5   # 픽은 승패 노이즈가 커서 밴보다 세게 수축
H_GAMES = 40        # 최근 N판 반감기(격자 20/40/80)
LAMBDA = 0.5        # 2순위 낙폭 가중(격자 0/0.5/1/2 — 2026-12-17 합성 400판 격자 1위 k=10·λ=0.5)
WEAK_NE = 5.0       # 유효 표본이 이보다 적으면 '근거 약함'
LIMIT = 10


def shrink(w, g, mu=0.5, k=K_BAN):
    """수축 승률 0~1. g=0 이면 μ 그대로."""
    try:
        w, g, mu, k = float(w), float(g), float(mu), float(k)
    except Exception:
        return 0.5
    if g < 0 or k < 0:
        return mu
    d = g + k
    return (w + k * mu) / d if d > 0 else mu


def ngame_weight(i, h=H_GAMES):
    """최근 i 번째 판(0 = 가장 최근)의 무게. h<=0 이면 감쇠 없음(1.0)."""
    try:
        i, h = max(0.0, float(i)), float(h)
    except Exception:
        return 1.0
    return 1.0 if h <= 0 else 0.5 ** (i / h)


def ngame_counts(games, h=H_GAMES):
    """games: 최근순 [(챔프, 승1/패0)] — 한 사람의 판 목록 → {챔프: [유효판수, 유효승수]}."""
    out = {}
    for i, (c, win) in enumerate(games or ()):
        if not c:
            continue
        wt = ngame_weight(i, h)
        e = out.setdefault(c, [0.0, 0.0])
        e[0] += wt
        e[1] += wt * (1.0 if win else 0.0)
    return out


def skill(w, g, ne=None, mu=0.5, k=K_BAN):
    ne = g if ne is None else ne
    try:
        ne = float(ne)
    except Exception:
        ne = 0.0
    return shrink(w, g, mu, k) + 0.3 * min(1.0, max(0.0, ne) / 40.0)


def _base_threat(wrs, ne):
    """지금 엔진(_ban_candidates)의 승률·숙련 항과 같은 꼴 — v1 과 비교 가능하게 유지."""
    t = 1.0
    t += max(-0.25, min(0.45, (wrs - 0.5) * 1.6))
    t += min(0.30, 0.30 * (max(0.0, ne) / 40.0))
    return t


def ban_v2(rows, dead=(), k=K_BAN, lam=LAMBDA, mu=None, limit=LIMIT):
    """rows: [{'name','champ','p_show','g','w', 'ne'?}] — 상대 전원 후보(지금 엔진의 _pool_p_show 출력 + 이름).
    mu: {챔프: 사전 승률} (없으면 0.5)

    선수마다 숙련 순으로 늘어놓고 '이 챔프가 막히면 다음 후보로 떨어지는 낙폭'을 잰다.
    챔프 점수 = Σ_선수 p_show × (기본위협 + λ·낙폭)  → 여러 상대가 쓰면 합산.
    """
    deadn = {str(c).strip() for c in (dead or ()) if c}
    mu = mu or {}
    by_p = {}
    for r in rows or ():
        c = str((r or {}).get("champ") or "").strip()
        if not c or c in deadn:
            continue
        try:
            p = max(0.0, min(0.98, float(r.get("p_show") or 0)))
            g = float(r.get("g") or 0)
            w = float(r.get("w") or 0)
            ne = float(r.get("ne") if r.get("ne") is not None else g)
        except Exception:
            continue
        if p <= 0:
            continue
        m = float(mu.get(c, 0.5))
        by_p.setdefault(str(r.get("name") or ""), []).append(
            {"c": c, "p": p, "g": g, "w": w, "ne": ne,
             "wrs": shrink(w, g, m, k), "sk": skill(w, g, ne, m, k)})
    agg = {}
    for nm, lst in by_p.items():
        lst.sort(key=lambda x: -x["sk"])
        for i, e in enumerate(lst):
            # 이 챔프가 막히면 갈 곳 = 남은 후보 중 최고(1위면 2위, 아니면 1위). 후보가 하나뿐이면 평균(0.5+0)
            alt = (lst[1]["sk"] if len(lst) > 1 else 0.5) if i == 0 else lst[0]["sk"]
            drop = max(0.0, e["sk"] - alt)
            val = e["p"] * (_base_threat(e["wrs"], e["ne"]) + lam * drop)
            a = agg.get(e["c"])
            if a is None:
                a = agg[e["c"]] = {"c": e["c"], "s": 0.0, "miss": 1.0, "t": 0.0, "drop": 0.0,
                                   "n": 0, "ne": 0.0, "w": 0.0, "wrs": e["wrs"], "who_e": 0}
            a["s"] += val
            a["miss"] *= (1.0 - e["p"])
            a["t"] = max(a["t"], _base_threat(e["wrs"], e["ne"]))
            if drop > a["drop"]:
                a["drop"] = drop
            a["n"] += int(e["g"])
            a["w"] += e["w"]
            a["ne"] += e["ne"]
            a["wrs"] = max(a["wrs"], e["wrs"])
            a["who_e"] += 1
    out = []
    for a in agg.values():
        out.append({"c": a["c"], "s": round(a["s"], 4), "p": round(1.0 - a["miss"], 3),
                    "t": round(a["t"], 3), "drop": round(a["drop"], 3), "n": a["n"],
                    "ne": round(a["ne"], 1), "wr": round(a["w"] / a["n"], 3) if a["n"] else 0.0,
                    "wrs": round(a["wrs"], 3), "who_e": a["who_e"]})
    out.sort(key=lambda x: (-x["s"], -x["p"], -x["n"], x["c"]))
    out = out[:limit]
    _grade(out)
    return out


def pick_v2(rows, dead=(), k=K_BAN * K_PICK_MULT, mu=None, lack=None, limit=LIMIT):
    """rows: [{'champ','g','w','ne'?}] — 내 챔프폭(이번 판 자리). lack: {챔프: 메우는 조합 결핍 수}.
    픽 가치 = 수축승률 − (그 챔프를 빼고 남은 내 후보 중 최고 수축승률) + 0.03·결핍해소(상한 0.06)."""
    deadn = {str(c).strip() for c in (dead or ()) if c}
    mu = mu or {}
    lack = lack or {}
    lst = []
    for r in rows or ():
        c = str((r or {}).get("champ") or "").strip()
        if not c or c in deadn:
            continue
        try:
            g, w = float(r.get("g") or 0), float(r.get("w") or 0)
            ne = float(r.get("ne") if r.get("ne") is not None else g)
        except Exception:
            continue
        lst.append({"c": c, "n": int(g), "w": w, "ne": ne, "wrs": shrink(w, g, float(mu.get(c, 0.5)), k)})
    lst.sort(key=lambda x: -x["wrs"])
    out = []
    for i, e in enumerate(lst):
        alt = lst[1]["wrs"] if i == 0 and len(lst) > 1 else (lst[0]["wrs"] if i > 0 else 0.5)
        gain = e["wrs"] - alt + min(0.06, 0.03 * float(lack.get(e["c"], 0) or 0))
        out.append({"c": e["c"], "s": round(gain, 4), "p": 1.0, "t": round(gain, 4), "drop": round(gain, 4),
                    "n": e["n"], "ne": round(e["ne"], 1), "wr": round(e["w"] / e["n"], 3) if e["n"] else 0.0,
                    "wrs": round(e["wrs"], 3)})
    out.sort(key=lambda x: (-x["s"], -x["n"], x["c"]))
    out = out[:limit]
    _grade(out)
    return out


def conf_grade(top, second, ne):
    """1·2위 점수 차(1위 대비 비율)와 유효 표본으로 상/중/하."""
    try:
        top, second, ne = float(top), float(second or 0), float(ne)
    except Exception:
        return "하"
    if ne < WEAK_NE:
        return "하"
    span = abs(top) if top else 0.0
    gap = ((top - second) / span) if span else 0.0
    if gap < 0.08:
        return "하"
    if gap >= 0.25 and ne >= 10:
        return "상"
    return "중"


def _grade(out):
    for i, c in enumerate(out):
        nxt = out[i + 1]["s"] if i + 1 < len(out) else 0.0
        c["conf"] = conf_grade(c["s"], nxt, c.get("ne", 0))
        tags = []
        if c.get("ne", 0) < WEAK_NE:
            tags.append("근거 약함")
        if c.get("wrs", 0) >= 0.58 and c.get("ne", 0) >= 10:
            tags.append("숙련 최상")
        if c.get("drop", 0) >= 0.08:
            tags.append("대체 픽 약함")
        c["tags"] = tags


def log_line(mode, cands, actual, *, eng="v2", ts=0, sid="", who="", phase=1, turn=0,
             side="", pos="", patch="", ally=(), enemy=(), banned=(), res=None):
    """스키마 v2 한 줄(dict). cands 는 ban_v2/pick_v2 출력 또는 같은 키를 가진 dict 목록."""
    cl = []
    for c in (cands or [])[:LIMIT]:
        cl.append({k: c.get(k) for k in ("c", "s", "p", "t", "drop", "n", "ne", "wr", "wrs", "conf", "tags", "who_e")
                   if k in c})
    names = [c.get("c") for c in cl]
    line = {"v": 2, "eng": eng, "ts": int(ts or 0), "sid": str(sid or ""), "who": str(who or ""),
            "mode": mode, "phase": int(phase), "turn": int(turn), "side": side, "pos": pos, "patch": patch,
            "ally": list(ally), "enemy": list(enemy), "banned": list(banned), "cands": cl,
            "actual": actual or "", "rank": (names.index(actual) + 1) if actual in names else 0}
    if res is not None:
        line["res"] = res
    return line


def dumps(line):
    """JSONL 한 줄(2KB 넘으면 후보를 뒤에서부터 줄인다)."""
    s = json.dumps(line, ensure_ascii=False, separators=(",", ":"))
    while len(s.encode("utf-8")) > 2048 and line.get("cands"):
        line["cands"] = line["cands"][:-1]
        s = json.dumps(line, ensure_ascii=False, separators=(",", ":"))
    return s
