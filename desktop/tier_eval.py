# -*- coding: utf-8 -*-
"""내부티어 평가 — 웹 index.html computeAssessments 와 같은 한 벌 (2026-12-18 통일).

[회의 세션 18 · 사장님 승인 2026-12-18 08:05 「앱·웹 산식 통일 + 웹 순환참조 보정 제거」]
예전엔 분석기(B0-D: 가중치 0.35/0.20/0.15/0.10/0.10/0.10, 판별 가중 없음)와 웹(B0-W: 0.25/0.25/0.20/0.05/0.15/0.10 + 신뢰도 6종)이
따로 계산해 같은 시트로도 라벨이 14% 갈렸다. 기준 = 웹 B0-W 에서 매치 난이도 보정(_buildDiffExp)만 뺀 한 벌.
가중치·6종 상수는 웹과 같은 값이어야 한다 — 시험 tests/tier_eval_parity_test.py 가 두 구현을 같은 합성 시트로 대조하고
상수표를 index.html 에서 읽어 이 파일과 비교한다. **한쪽만 고치지 말 것.**

순수 함수 모듈(tkinter·시트 없음). 분석기 compute_tier_assessment / _sibguiwol_aram_roster 가 행을 모아 넘긴다.

입력 Player:
  name   표시 이름(웹 PLAYERS_ALL 키에 해당)
  tier   CLAN_TIERS 티어('1上' …) — 없으면 넘기지 않는다
  rows   [{"day": "YYYY-MM-DD…", "pos": "미드", "res": "승리|패배|…", "ev": "MVP|ACE|역적|…", "gid": "…", "score": "24.7"|float|None}]
  solo   SOLO_RANK 후보 엔트리 목록(현재닉 → 과거닉 순) [{score, wins, losses, wr, cur}] — 웹 tierMetricsOf 와 같은 고르기
  departed  탈퇴자(DEPARTED) 여부
  decl_pos  선언 주포지션(CLAN_POSITIONS) — 뛴 라인이 하나도 없을 때만 쓴다
"""
import math
import re
import time

# ── 상수 — index.html 과 같은 값(시험이 대조한다) ──────────────────────────────
TIER_MIN_GAMES, TIER_MIN_EVAL = 10, 5
TIER_POW_BORDER, TIER_POW_URGENT = 0.25, 0.45
SHRINK_WR, SHRINK_AI, SHRINK_EVAL, ASSESS_Z, SHRINK_SOLOWR = 10, 10, 5, 0.85, 20
W_SOLO, W_AI, W_WR, W_SOLOWR, W_MVP, W_TROLL = 0.25, 0.25, 0.20, 0.05, 0.15, 0.10
TD_HALF_LIFE, TD_MIN_W = 60, 0.25
SOLO_REL_GAMES, SOLO_PEAK_ONLY = 30, 0.6
OFFROLE_W, POS_MIN_PLAYERS = 0.5, 4
PDEV_GRACE = 0.5
REL_GOOD_G, REL_GOOD_SOLO, REL_GOOD_DAYS = 30, 30, 14
REL_WEAK_G, REL_WEAK_SOLO, REL_WEAK_DAYS = 15, 10, 60
GHOST_DAYS = 90

POS_LIST = ["탑", "정글", "미드", "원딜", "서폿"]
POS_ORDER = {"탑": 0, "탑솔": 0, "top": 0, "정글": 1, "정굴": 1, "jungle": 1, "미드": 2, "mid": 2,
             "원딜": 3, "바텀": 3, "adc": 3, "서폿": 4, "서포터": 4, "support": 4}
TORD = ['1上', '1中', '1下', '2上', '2中', '2下', '3上', '3中', '3下']   # 0티어는 폐지 — 휴면은 티어가 아니라 평가·분포에서 뺀다
_DAY_RE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})")
_DAY_ANY = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
_NUM_RE = re.compile(r"^\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)")


def lane_of_pos(p):
    s = str(p or "").strip()
    if not s: return ""
    k = s if s in POS_ORDER else s.lower()
    return POS_LIST[POS_ORDER[k]] if k in POS_ORDER else ""


def _js_round(x):
    return None if x is None else math.floor(x + 0.5)


def _parse_float(v):
    """JS parseFloat — 앞쪽 숫자만, 없으면 None."""
    if v is None: return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return None if (isinstance(v, float) and math.isnan(v)) else float(v)
    m = _NUM_RE.match(str(v))
    return float(m.group(1)) if m else None


def _day_ms(day):
    m = _DAY_RE.match(str(day or ""))
    if not m: return None
    import calendar
    try:
        return calendar.timegm((int(m.group(1)), int(m.group(2)), int(m.group(3)), 0, 0, 0)) * 1000
    except Exception:
        return None


def _amean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _astd(xs, mu):
    xs = [x for x in xs if x is not None]
    if len(xs) < 2 or mu is None: return None
    return math.sqrt(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1))


def _nz(v, d):   # JS `??`
    return d if v is None else v


def _sign(x):
    return (x > 0) - (x < 0)


def tier_assess_label(di, pdev):
    border = abs(di) >= 2 and pdev is not None and pdev < TIER_POW_BORDER
    urgent = abs(di) >= 4 and (pdev is None or pdev >= TIER_POW_URGENT)
    if urgent: return {"label": "오염평가↑" if di > 0 else "오염평가↓", "urgent": True, "border": False}
    if border or abs(di) < 2: return {"label": "적절", "urgent": False, "border": border}
    return {"label": "저평가" if di > 0 else "고평가", "urgent": False, "border": False}


def assess_terms(z, rel):
    t, sr = [], (1 if rel is None else rel)
    if z.get("solo") is not None: t.append((W_SOLO * sr, z["solo"]))
    if z.get("ai") is not None: t.append((W_AI, z["ai"]))
    if z.get("wr") is not None: t.append((W_WR, z["wr"]))
    if z.get("solowr") is not None: t.append((W_SOLOWR * sr, z["solowr"]))
    if z.get("mvp") is not None: t.append((W_MVP, z["mvp"]))
    if z.get("tr") is not None: t.append((W_TROLL, -z["tr"]))
    return t


def mix_power(terms):
    ws = sum(w for w, _ in terms) or 1
    return sum(w * v for w, v in terms) / ws


def eval_game_set(all_rows):
    """매치평가(MVP·역적·ACE)가 하나라도 있는 게임ID — 티어 없는 사람의 행까지 전부(웹 evalGameSet)."""
    return {r.get("gid") for r in all_rows if r.get("gid") and r.get("ev") in ("MVP", "역적", "ACE")}


def data_last_day(all_rows):
    mx = ""
    for r in all_rows:
        d = str(r.get("day") or "")[:10]
        if d > mx: mx = d
    return mx


def _cut_behind(last_day, days):
    import datetime as _dt
    try: d = _dt.date.fromisoformat(last_day or "2026-01-01")
    except Exception: d = _dt.date(2026, 1, 1)
    return (d - _dt.timedelta(days=days)).isoformat()


class _Ctx:
    def __init__(self, ref_ms):
        self.ref = ref_ms
        self.age = {}

    def age_days(self, day):
        d = str(day or "")[:10]
        if d in self.age: return self.age[d]
        ms = _day_ms(d)
        a = None if (ms is None or self.ref is None) else max(0, int(_js_round((self.ref - ms) / 86400000)))
        self.age[d] = a
        return a

    def row_weight(self, r, main_pos):
        w = 1.0
        age = self.age_days(r.get("day"))
        if age is not None: w = max(TD_MIN_W, math.pow(0.5, age / TD_HALF_LIFE))
        if main_pos:
            ln = lane_of_pos(r.get("pos"))
            if ln and ln != main_pos: w *= OFFROLE_W
        return w


def main_pos_of(rows, decl=None):
    cnt, last = {}, {}
    for r in rows or ():
        if r.get("res") not in ("승리", "패배"): continue
        ln = lane_of_pos(r.get("pos"))
        if not ln: continue
        cnt[ln] = cnt.get(ln, 0) + 1
        d = str(r.get("day") or "")[:10]
        if d > last.get(ln, ""): last[ln] = d
    mp = None
    for ln in POS_LIST:
        if not cnt.get(ln): continue
        if not mp: mp = ln; continue
        if cnt[ln] > cnt[mp] or (cnt[ln] == cnt[mp] and last.get(ln, "") > last.get(mp, "")): mp = ln
    if not mp and decl: mp = lane_of_pos(decl) or None
    return mp


def _pick_solo(cands):
    v = [c for c in (cands or ()) if c]
    return next((c for c in v if c.get("wr") is not None), v[0] if v else None)


def tier_metrics(p, eval_gids, ctx, mp):
    w = l = mvp = ace = troll = ai_sum = ai_n = eval_w = 0.0
    g = 0
    eg = set()
    for r in p.get("rows") or ():
        res = r.get("res"); is_g = res in ("승리", "패배")
        wgt = ctx.row_weight(r, mp)
        if is_g:
            g += 1
            if res == "승리": w += wgt
            else: l += wgt
        e = r.get("ev")
        if e == "MVP": mvp += wgt
        elif e == "ACE": ace += wgt
        elif e == "역적": troll += wgt
        gid = r.get("gid")
        if gid and gid in eval_gids: eg.add(gid); eval_w += wgt
        sv = _parse_float(r.get("score"))
        if sv is not None: ai_sum += sv * wgt; ai_n += wgt
    sr = _pick_solo(p.get("solo"))
    eval_g, gw = len(eg), w + l
    solo_g = ((int(sr.get("wins") or 0)) + (int(sr.get("losses") or 0))) if sr else 0
    solo_base = min(1, solo_g / SOLO_REL_GAMES) if solo_g > 0 else 0.5
    solo_rel = (solo_base * (1 if sr.get("cur") is not None else SOLO_PEAK_ONLY)) if (sr and sr.get("score") is not None) else None
    return {"g": g, "evalG": eval_g, "evalW": eval_w, "w": w, "l": l, "mvp": mvp, "ace": ace, "troll": troll,
            "aiSum": ai_sum, "aiN": ai_n,
            "wr": (w / gw * 100) if gw else None,
            "mvpRate": ((mvp + 0.5 * ace) / eval_w * 100) if eval_w else None,
            "trollRate": (troll / eval_w * 100) if eval_w else None,
            "aceRate": (ace / l * 100) if l else None,
            "avgAI": (ai_sum / ai_n) if ai_n else None,
            "soloScore": sr.get("score") if sr else None, "soloWR": sr.get("wr") if sr else None,
            "soloW": (sr.get("wins") or 0) if sr else 0, "soloL": (sr.get("losses") or 0) if sr else 0, "soloRel": solo_rel,
            "soloCur": sr.get("cur") if sr else None}


def tier_rel_of(m, last_day, ref_ms):
    solo_g = (float(m.get("soloW") or 0)) + (float(m.get("soloL") or 0))
    dms = _day_ms(last_day)
    days = None if (dms is None or ref_ms is None) else max(0, int(_js_round((ref_ms - dms) / 86400000)))
    strong = m["g"] >= REL_GOOD_G and solo_g >= REL_GOOD_SOLO and days is not None and days <= REL_GOOD_DAYS
    weak = m["g"] < REL_WEAK_G or solo_g < REL_WEAK_SOLO or days is None or days > REL_WEAK_DAYS
    return {"grade": "상" if strong else ("하" if weak else "중"), "games": m["g"], "solo": int(solo_g), "days": days}


def _recent_count(rows, now_ts):
    cut = now_ts - 30 * 86400
    c = 0
    for r in rows or ():
        if r.get("res") not in ("승리", "패배"): continue
        m = _DAY_ANY.search(str(r.get("day") or ""))
        if not m: continue
        try:
            t = time.mktime((int(m.group(1)), int(m.group(2)), int(m.group(3)), 0, 0, 0, 0, 0, -1))
        except Exception:
            continue
        if t >= cut: c += 1
    return c


def compute(players, all_rows=None, *, eval_gids=None, last_day=None, now_ts=None, cat="rift"):
    """웹 computeAssessments 와 같은 계산. 반환 (assess{name: dict}, tier_avg{tier: dict}).
    all_rows: 그 탭의 전체 행(티어 없는 사람 포함) — eval_gids·last_day 를 안 주면 여기서 만든다."""
    all_rows = all_rows if all_rows is not None else [r for p in players for r in (p.get("rows") or ())]
    eval_gids = eval_gids if eval_gids is not None else eval_game_set(all_rows)
    last_day = last_day if last_day is not None else data_last_day(all_rows)
    now_ts = time.time() if now_ts is None else now_ts
    ctx = _Ctx(_day_ms(last_day))
    gcut = _cut_behind(last_day, GHOST_DAYS)

    members = []
    for p in players:
        tier = p.get("tier")
        if not tier: continue
        if tier == "0": tier = "휴면"          # 옛 0티어 값은 휴면과 같게 본다
        mp = main_pos_of(p.get("rows"), p.get("decl_pos"))
        last = data_last_day(p.get("rows") or ())
        members.append({"name": p["name"], "t": tier, "last": last, "mp": mp, "p": p,
                        "m": tier_metrics(p, eval_gids, ctx, mp), "act": last >= gcut, "dep": bool(p.get("departed"))})
    elig = [x for x in members if x["m"]["g"] >= TIER_MIN_GAMES and x["act"] and not x["dep"] and x["t"] != "휴면"]

    # ④ 포지션 정규화
    pos_ms = {}
    for x in elig:
        if x["mp"]: pos_ms.setdefault(x["mp"], []).append(x["m"])
    pos_base = {}
    for pp, ms in pos_ms.items():
        if len(ms) < POS_MIN_PLAYERS: continue
        b = {"ai": _amean([m["avgAI"] for m in ms]),
             "mvp": _amean([m["mvpRate"] for m in ms if m["evalG"] >= TIER_MIN_EVAL]),
             "tr": _amean([m["trollRate"] for m in ms if m["evalG"] >= TIER_MIN_EVAL])}
        if b["ai"] is not None or b["mvp"] is not None: pos_base[pp] = b
    g_ai_raw = _amean([x["m"]["avgAI"] for x in elig])
    g_mvp_raw = _amean([x["m"]["mvpRate"] for x in elig if x["m"]["evalG"] >= TIER_MIN_EVAL])
    g_tr_raw = _amean([x["m"]["trollRate"] for x in elig if x["m"]["evalG"] >= TIER_MIN_EVAL])
    for x in members:
        m, b = x["m"], pos_base.get(x["mp"] or "")
        def adj(v, key, ref):
            return (v - b[key] + ref) if (v is not None and b and b.get(key) is not None and ref is not None) else v
        m["aiAdj"] = adj(m["avgAI"], "ai", g_ai_raw)
        m["mvpAdj"] = adj(m["mvpRate"], "mvp", g_mvp_raw)
        m["trAdj"] = adj(m["trollRate"], "tr", g_tr_raw)
    g_wr = _nz(_amean([x["m"]["wr"] for x in elig]), 50)
    g_ai = _nz(_amean([x["m"]["aiAdj"] for x in elig if x["m"]["aiAdj"] is not None]), 0)
    g_mvp = _nz(_amean([x["m"]["mvpAdj"] for x in elig if x["m"]["evalG"] >= TIER_MIN_EVAL]), 10)
    g_tr = _nz(_amean([x["m"]["trAdj"] for x in elig if x["m"]["evalG"] >= TIER_MIN_EVAL]), 10)
    g_solowr = _nz(_amean([x["m"]["soloWR"] for x in elig if x["m"]["soloWR"] is not None]), 50)

    def shrunk(m):
        gw = m["w"] + m["l"]
        wr = (m["w"] + SHRINK_WR * (g_wr / 100)) / (gw + SHRINK_WR) * 100
        ai = ((m["aiSum"] + SHRINK_AI * g_ai) / (m["aiN"] + SHRINK_AI)) if m["aiN"] > 0 else None
        mvp = tr = None
        if m["evalG"] >= TIER_MIN_EVAL:
            mvp = ((m["mvp"] + 0.5 * m["ace"]) + SHRINK_EVAL * (g_mvp / 100)) / ((m["evalW"] or 0) + SHRINK_EVAL) * 100
            tr = (m["troll"] + SHRINK_EVAL * (g_tr / 100)) / ((m["evalW"] or 0) + SHRINK_EVAL) * 100
        solowr = ((m["soloW"] + SHRINK_SOLOWR * (g_solowr / 100)) / (m["soloW"] + m["soloL"] + SHRINK_SOLOWR) * 100) if m["soloWR"] is not None else None
        return {"wr": wr, "ai": ai, "mvp": mvp, "tr": tr, "solo": m["soloScore"], "solowr": solowr,
                "wrAdj": (m["w"] / gw * 100) if gw else None}

    for x in members:
        if x["m"]["g"] >= TIER_MIN_GAMES: x["sh"] = shrunk(x["m"])
    by_tier = {}
    for x in elig: by_tier.setdefault(x["t"], []).append(x)
    KEYS = ("wr", "ai", "mvp", "tr", "solo", "solowr")
    def col(k): return [x["sh"][k] for x in elig]
    G_STD = {k: (_astd(col(k), _amean(col(k))) or 1) for k in KEYS}
    tier_avg = {}
    for t, ms in by_tier.items():
        tier_avg[t] = {"wr": _amean([x["sh"]["wr"] for x in ms]), "ai": _amean([x["sh"]["ai"] for x in ms]),
                       "mvp": _amean([x["sh"]["mvp"] for x in ms]), "troll": _amean([x["sh"]["tr"] for x in ms]),
                       "solo": _amean([x["sh"]["solo"] for x in ms]), "solowr": _amean([x["sh"]["solowr"] for x in ms]),
                       "n": len(ms), "soloCur": _amean([x["m"]["soloCur"] for x in ms])}

    out = {}
    for x in members:
        name, t, m = x["name"], x["t"], x["m"]
        rel = tier_rel_of(m, x["last"], ctx.ref)
        if m["g"] < TIER_MIN_GAMES:
            out[name] = {"name": name, "tier": t, "label": "표본부족", "games": m["g"], "rel": rel, "detail": None}
            continue
        peers = [pp for pp in by_tier.get(t, []) if pp is not x]
        s_me = x.get("sh")
        def z(metric, gkey):
            me = s_me and s_me.get(metric)
            if me is None: return None
            vals = [pp["sh"][metric] for pp in peers if pp["sh"][metric] is not None]
            mu = _amean(vals)
            if mu is None: return 0
            sd = _astd(vals, mu) or 0
            sd = max(sd, 0.6 * G_STD[gkey])
            return (me - mu) / sd
        terms = assess_terms({"solo": z("solo", "solo"), "ai": z("ai", "ai"), "wr": z("wr", "wr"),
                              "solowr": z("solowr", "solowr"), "mvp": z("mvp", "mvp"), "tr": z("tr", "tr")}, m["soloRel"])
        wsum = sum(w for w, _ in terms) or 1
        composite = sum(w * v for w, v in terms) / wsum
        label = "적절"
        if not x["act"] or t == "휴면": label = "휴면"
        elif composite >= ASSESS_Z: label = "저평가"
        elif composite <= -ASSESS_Z: label = "고평가"
        avg = tier_avg.get(t, {})
        r1 = _js_round
        r2 = lambda v: None if v is None else math.floor(v * 10 + 0.5) / 10
        out[name] = {"name": name, "tier": t, "label": label, "games": m["g"], "rel": rel,
                     "soloRel": None if m["soloRel"] is None else math.floor(m["soloRel"] * 100 + 0.5) / 100,
                     "detail": {"wr": r1(m["wr"]), "wrAvg": r1(avg.get("wr")), "wrAdj": r1(s_me and s_me.get("wrAdj")),
                                "ai": r2(m["aiAdj"]), "aiRaw": r2(m["avgAI"]), "aiAvg": r2(avg.get("ai")),
                                "mvp": r1(m["mvpAdj"]), "mvpRaw": r1(m["mvpRate"]), "mvpAvg": r1(avg.get("mvp")),
                                "troll": r1(m["trAdj"]), "trollRaw": r1(m["trollRate"]), "trollAvg": r1(avg.get("troll")),
                                "ace": r1(m["aceRate"]), "solo": r1(m["soloScore"]), "soloAvg": r1(avg.get("solo")),
                                "soloWR": r1(m["soloWR"]), "score": math.floor(composite * 100 + 0.5) / 100}}

    # 🗡 십이귀월 파워랭킹
    GM = {k: _amean(col(k)) for k in KEYS}
    def zG(sh, k):
        if sh[k] is None: return None
        return (sh[k] - (GM[k] or 0)) / (G_STD[k] or 1)
    def power_of(x):
        sh = x["sh"]
        return mix_power(assess_terms({k2: zG(sh, k) for k2, k in (("solo", "solo"), ("ai", "ai"), ("wr", "wr"),
                                                                   ("solowr", "solowr"), ("mvp", "mvp"), ("tr", "tr"))}, x["m"]["soloRel"]))
    min_recent = 5 if cat == "rift" else 0
    powered = []
    for x in elig:
        if x["sh"]["solo"] is None: continue
        if _recent_count(x["p"].get("rows"), now_ts) < min_recent: continue
        powered.append((power_of(x), x["sh"]["solo"] if x["sh"]["solo"] is not None else -1e9, x["name"]))
    powered.sort(key=lambda q: (-q[0], -q[1], q[2]))
    if cat != "rift":
        for i, q in enumerate(powered[:6]): out[q[2]]["title"] = "상현 %d" % (i + 1)
        for i, q in enumerate(powered[6:12]): out[q[2]]["title"] = "하현 %d" % (i + 1)
    else:
        west = [q for q in powered if str(out[q[2]]["tier"])[:1] == "1"]
        east = [q for q in powered if str(out[q[2]]["tier"])[:1] != "1"]
        for i, q in enumerate(west[:6]): out[q[2]]["title"] = "상현 %d" % (i + 1)
        for i, q in enumerate(east[:6]): out[q[2]]["title"] = "하현 %d" % (i + 1)

    # 🎯 클랜 전체 재배치 + ⑤ pdev 상한
    pall = sorted(((power_of(x), x["name"], x["t"]) for x in elig), key=lambda q: (-q[0], q[1]))
    acc = {}
    for pw, _, t in pall: acc.setdefault(t, []).append(pw)
    tmu = {t: sum(v) / len(v) for t, v in acc.items()}
    torder = [t for t in TORD if t in by_tier] + [t for t in by_tier if t not in TORD]
    slots = [t for t in torder for _ in range(len(by_tier[t]))]
    def tidx(t): return TORD.index(t) if t in TORD else 99
    pts = sorted(([tidx(t), tmu[t]] for t in torder if tmu.get(t) is not None), key=lambda q: q[0])
    gp = sorted(g for g in (abs(pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts))) if g > 1e-6)
    pow_step = max(0.05, gp[len(gp) // 2]) if gp else 0.25
    N = len(pall) or 1
    for i, (pw, name, t) in enumerate(pall):
        a = out.get(name)
        if not a or not a.get("detail"): continue
        impl = slots[i] if i < len(slots) else t
        a["implTier"] = impl
        a["implPct"] = max(1, int(_js_round((i + 1) / N * 100)))
        a["power"] = pw
        ti = tidx(a["tier"]); di = ti - tidx(impl)
        a["implGap"] = abs(di)
        mu = tmu.get(a["tier"])
        pdev = None if mu is None else abs(pw - mu)
        a["powerDev"] = None if pdev is None else math.floor(pdev * 100 + 0.5) / 100
        allow = 99 if (pdev is None or ti > 90) else (pdev / pow_step) + PDEV_GRACE
        di_eff = di if pdev is None else _sign(di) * min(abs(di), allow)
        a["diEff"] = di_eff
        r = tier_assess_label(di_eff, pdev)
        a["urgent"] = r["urgent"]
        a["label"] = r["label"]
    return out, tier_avg
