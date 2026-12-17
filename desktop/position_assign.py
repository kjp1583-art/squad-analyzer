"""커스텀 내전 포지션 배정 — 5명 × 5포지션 점수표 + 120순열 전역 최적화 (T8-S2, 2026-12-17 회의 세션 15).

왜: 분석기는 지금까지 한 사람씩 따로 포지션을 정했다(EOG teamPosition → 없으면 밴픽 로스터 인덱스 추측).
    커스텀 게임은 teamPosition 자체가 비거나 틀리고, 인덱스 추측은 사람만 돌아간 '회전 오기록'을 만든다
    (2026-11-27 22:11 알리스타 '탑' 제보 판 — 한 판에 8명). 팀 단위 제약이 없으니 눈에 띄지도 않았다.

어떻게: 사람마다 5개 라인 점수를 매기고(아래 가중치), 팀 5명이 **겹치지 않게** 5개 라인을 나누는 5! = 120가지
    배치 중 총점이 가장 높은 것을 고른다. 그래서 같은 라벨이 두 번 나올 수 없다(불변식).

가중치 (Muse 초안 + 클랜 실측):
  · 정글   강타 +100 (스펠이 숫자 id 로만 남은 판은 +60) · 정글 펫 아이템 +80 · 스펠을 아는데 강타 없음 −60
  · 서폿   서폿 퀘스트템(GoldPer·500g 이하 계열: 세계 지도책 줄기) +80
           분당 CS <2 +60 · 2~3 +30 · 4.5 초과 −60 (경기 시간이 손상된 판은 팀 중앙값 대비 CS 비율로 대신)
  · 라인 좌표(초반 2~10분, 있을 때만) 최대 +50 · 원딜-서폿 동선(있을 때만) 원딜 +30 · 서폿 +20
  · EOG teamPosition +25 · individualPosition +15
  · 아이템 계열 = 클랜 실측 '이 아이템을 든 사람의 라인' 로그 우도비 합 ×3 (±40 상한)
  · 스펠 조합 = 같은 방식 ×5 (±30 상한, 강타·점멸 제외)
  · 챔피언 prior = 클랜에서 그 챔피언이 간 라인 로그 가능도 ×10 (하한 −40, 표본 8판↑)
  · 기존 라벨 유지 +10 — 단 강한 근거(강타·퀘스트템)와 어긋난 팀(=라벨이 통째로 섞인 판)은 0
판정: 사람마다 '자기 자리를 빼앗기면 잃는 점수'(차순위 차)가 15 미만이면 모호(UNKNOWN 후보)로 표시한다.
    배치 자체는 항상 5개 라인을 하나씩 채운다. 근거가 하나도 없는 팀은 판정하지 않는다(ok=False).

이 파일은 순수 계산만 한다(네트워크·tkinter 없음) — tests/position_assign_test.py 가 그대로 부른다.
"""
import itertools, math

ROLES = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY")
ROLE_KO = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서폿"}
KO_ROLE = {v: k for k, v in ROLE_KO.items()}
_ALIAS = {"MID": "MIDDLE", "ADC": "BOTTOM", "BOT": "BOTTOM", "SUPPORT": "UTILITY", "SUP": "UTILITY",
          "JUNGLER": "JUNGLE", "JG": "JUNGLE"}

# 서폿 퀘스트템 — ddragon 'GoldPer' 태그 + 500g 이하 (3302 「경계」(3000g)는 GoldPer 지만 원딜템이라 제외)
SUPPORT_QUEST = {3865, 3866, 3867, 3869, 3870, 3871, 3876, 3877}
JUNGLE_PET = {1101, 1102, 1103, 1105, 1106, 1107}
SPELL_ID = {1: "SummonerBoost", 3: "SummonerExhaust", 4: "SummonerFlash", 6: "SummonerHaste",
            7: "SummonerHeal", 11: "SummonerSmite", 12: "SummonerTeleport", 13: "SummonerMana",
            14: "SummonerDot", 21: "SummonerBarrier", 32: "SummonerSnowball"}

W = {
    "smite": 100, "smite_numeric": 60, "pet": 80, "no_smite": -60,
    "quest": 80, "cs_lt2": 60, "cs_2_3": 30, "cs_gt45": -60,
    "lane": 50, "duo_adc": 30, "duo_sup": 20,
    "team_pos": 25, "indiv_pos": 15,
    "item_k": 3.0, "item_cap": 40, "spell_k": 5.0, "spell_cap": 30,
    "prior_k": 10.0, "prior_floor": -40, "prior_min": 8,
    "keep": 10, "margin": 15,
}


def norm_role(v):
    """'TOP'·'탑'·'MID'·'ADC'·'SUPPORT' … → ROLES 중 하나, 모르면 ''."""
    s = str(v or "").strip()
    if not s: return ""
    if s in KO_ROLE: return KO_ROLE[s]
    s = s.upper()
    s = _ALIAS.get(s, s)
    return s if s in ROLES else ""


def parse_spells(raw):
    """'SummonerFlash|SummonerSmite' 또는 숫자 id('11|4') → (스펠 키 집합, 숫자였는지). 못 읽으면 (None, False)."""
    if raw is None: return None, False
    if isinstance(raw, (list, tuple, set)):
        toks = [str(x) for x in raw]
    else:
        toks = [t for t in str(raw).replace(",", "|").split("|")]
    out, numeric = set(), False
    for t in toks:
        t = t.strip()
        if not t: continue
        if t.isdigit():
            k = SPELL_ID.get(int(t))
            if k: out.add(k); numeric = True
        elif t.startswith("Summoner"):
            out.add(t)
    return (out or None), numeric


def parse_items(raw):
    if raw is None: return []
    toks = raw if isinstance(raw, (list, tuple)) else str(raw).split("|")
    out = []
    for t in toks:
        try:
            v = int(str(t).strip())
            if v > 0: out.append(v)
        except Exception: pass
    return out


def _cs_minutes_bad(players):
    """지표 m(분) 손상 판정 — 분당 CS 가 15 를 넘거나, 같은 팀 경기 시간이 사람마다 크게 다르면 손상.
       (2026-11-24~28 판들: m 이 cs 에서 역산돼 분당 CS 가 전원 33 으로 같다 — 조기 종료로 읽으면 안 된다.)"""
    mins = [p.get("minutes") for p in players if p.get("minutes")]
    if not mins: return True
    if max(mins) - min(mins) > 0.2 * max(mins): return True
    for p in players:
        cs, m = p.get("cs"), p.get("minutes")
        if cs is not None and m and cs / m > 15: return True
    return False


def _lr(table, key, k, base):
    """클랜 실측 표에서 '이 신호를 든 사람이 라인 k 일' 로그 우도비. 표본이 없으면 None."""
    row = table.get(key) if table else None
    if not row: return None
    n = sum(row)
    if n <= 0: return None
    p = (row[k] + 1.0) / (n + 5.0)
    return math.log(p / base[k])


def _base(table):
    tot = [0] * 5
    for row in (table or {}).values():
        for i in range(5): tot[i] += row[i]
    s = sum(tot) or 1
    return [max(1e-6, t / s) for t in tot]


class Signals:
    """클랜 실측 표(아이템·스펠·챔피언 → 라인별 판수). champ_pos 는 바깥(clan_meta)에서 덮어쓸 수 있다."""
    def __init__(self, item_pos=None, spell_pos=None, champ_pos=None):
        self.item_pos = item_pos or {}
        self.spell_pos = spell_pos or {}
        self.champ_pos = champ_pos or {}
        self.item_base = _base(self.item_pos)
        self.spell_base = _base(self.spell_pos)

    @classmethod
    def default(cls, champ_pos=None):
        try:
            try: from . import position_signals as S   # 패키지로 불릴 때
            except Exception: import position_signals as S
            cp = dict(S.CHAMP_POS)
            if champ_pos: cp.update(champ_pos)
            return cls(S.ITEM_POS, S.SPELL_POS, cp)
        except Exception:
            return cls(champ_pos=champ_pos)


def champ_pos_from_clan_meta(meta):
    """clan_meta.json champions[{name, positions{탑:n…}}] → {이름(공백 제거): [탑,정글,미드,원딜,서폿]}."""
    out = {}
    for c in (meta or {}).get("champions") or []:
        nm = str(c.get("name") or "").replace(" ", "")
        pos = c.get("positions") or {}
        row = [int(pos.get(ROLE_KO[r], 0) or 0) for r in ROLES]
        if nm and sum(row): out[nm] = row
    return out


def score_player(p, sig, cs_bad, team_cs_med):
    """한 사람의 5개 라인 점수와 근거. p = {champion, spells, items, cs, minutes, team_pos, indiv_pos,
       lane_share{ROLE: 0~1}, duo('ADC'|'SUP'|None), recorded}"""
    sc = [0.0] * 5
    why = [[] for _ in range(5)]
    J, U, B = 1, 4, 3

    def add(k, v, tag):
        if v:
            sc[k] += v; why[k].append(f"{tag}{v:+.0f}")

    spells, numeric = parse_spells(p.get("spells"))
    items = parse_items(p.get("items"))
    if spells is not None:
        if "SummonerSmite" in spells: add(J, W["smite_numeric"] if numeric else W["smite"], "강타")
        else: add(J, W["no_smite"], "강타없음")
    if any(i in JUNGLE_PET for i in items): add(J, W["pet"], "정글펫")
    if any(i in SUPPORT_QUEST for i in items): add(U, W["quest"], "서폿템")

    cs, m = p.get("cs"), p.get("minutes")
    if cs is not None:
        if not cs_bad and m:
            v = cs / m
            if v < 2: add(U, W["cs_lt2"], "분당CS")
            elif v < 3: add(U, W["cs_2_3"], "분당CS")
            elif v > 4.5: add(U, W["cs_gt45"], "분당CS")
        elif team_cs_med:
            r = cs / team_cs_med                      # 경기 시간이 손상된 판 — 팀 중앙값 대비 CS 비율로
            if r < 0.3: add(U, W["cs_lt2"], "CS비율")
            elif r < 0.45: add(U, W["cs_2_3"], "CS비율")
            elif r > 0.75: add(U, W["cs_gt45"], "CS비율")

    for r_, frac in (p.get("lane_share") or {}).items():
        k = ROLES.index(r_) if r_ in ROLES else -1
        if k >= 0: add(k, round(W["lane"] * max(0.0, min(1.0, float(frac)))), "라인좌표")
    duo = str(p.get("duo") or "").upper()
    if duo == "ADC": add(B, W["duo_adc"], "동선")
    elif duo == "SUP": add(U, W["duo_sup"], "동선")

    tp, ip = norm_role(p.get("team_pos")), norm_role(p.get("indiv_pos"))
    if tp: add(ROLES.index(tp), W["team_pos"], "teamPos")
    if ip: add(ROLES.index(ip), W["indiv_pos"], "indivPos")

    for k in range(5):
        if items and sig.item_pos:
            s = sum(v for v in (_lr(sig.item_pos, i, k, sig.item_base) for i in set(items)) if v is not None)
            add(k, round(max(-W["item_cap"], min(W["item_cap"], s * W["item_k"]))), "아이템")
        if spells and sig.spell_pos:
            s = sum(v for v in (_lr(sig.spell_pos, x, k, sig.spell_base) for x in spells
                                if x not in ("SummonerSmite", "SummonerFlash")) if v is not None)
            add(k, round(max(-W["spell_cap"], min(W["spell_cap"], s * W["spell_k"]))), "스펠")
    c = str(p.get("champion") or "").replace(" ", "")
    row = sig.champ_pos.get(c)
    if row and sum(row) >= W["prior_min"]:
        n = sum(row)
        for k in range(5):
            lp = math.log((row[k] + 0.5) / (n + 2.5)) * W["prior_k"]
            add(k, round(max(W["prior_floor"], lp)), "챔프")
    return sc, why, {"smite": bool(spells and "SummonerSmite" in spells), "quest": any(i in SUPPORT_QUEST for i in items),
                     "spells_numeric": numeric, "has_cs": cs is not None, "has_spells": spells is not None,
                     "has_prior": bool(row and sum(row) >= W["prior_min"])}


def assign_team(players, sig=None):
    """players: 5명 dict 목록(score_player 참고). 반환:
       {ok, roles[5](ROLES · 120순열 1위), final[5](시트에 쓸 값), hold(모호해서 기록 유지), conf[5]('high'|'medium'|'low'), margin[5], total, unknown[5](bool),
        scrambled, cs_bad, why[5](str), changed[5](bool, recorded 대비)}"""
    sig = sig or Signals.default()
    n = len(players)
    if n != 5: return {"ok": False, "reason": f"{n}명"}
    cs_bad = _cs_minutes_bad(players)
    css = sorted(p["cs"] for p in players if p.get("cs") is not None)
    med = css[len(css) // 2] if css else 0
    mats, whys, flags = [], [], []
    for p in players:
        s, w, f = score_player(p, sig, cs_bad, med)
        mats.append(s); whys.append(w); flags.append(f)
    rec = [norm_role(p.get("recorded")) for p in players]
    # 강한 근거(강타·서폿템)가 기록 라벨과 어긋나면 그 팀 라벨은 통째로 섞인 것 — 유지 보너스를 주지 않는다
    scrambled = any((f["smite"] and r and r != "JUNGLE") or (f["quest"] and r and r != "UTILITY")
                    for f, r in zip(flags, rec))
    if not scrambled:
        seen = {}
        for i, r in enumerate(rec):
            if r: seen.setdefault(r, []).append(i)
        for r, ids in seen.items():
            if len(ids) == 1:                              # 겹친 라벨은 아무도 선점하지 못하게
                mats[ids[0]][ROLES.index(r)] += W["keep"]; whys[ids[0]][ROLES.index(r)].append(f"유지+{W['keep']}")
    # 판정을 시작할 근거: 강타·서폿템·챔피언 prior 중 하나라도. CS 하나만으로는 다섯 자리를 못 가른다
    #   (그런 팀은 예전 방식 — EOG teamPosition → 밴픽 추측 — 그대로 둔다).
    signal = any(f["smite"] or f["quest"] or f["has_prior"] for f in flags)
    if not signal:
        return {"ok": False, "reason": "근거 없음", "roles": rec}

    perms = []
    for perm in itertools.permutations(range(5)):
        perms.append((sum(mats[i][perm[i]] for i in range(5)), perm))
    perms.sort(key=lambda x: -x[0])
    best_total, best = perms[0]
    margin = []
    for i in range(5):
        alt = next((t for t, pm in perms if pm[i] != best[i]), None)
        margin.append(round(best_total - alt, 1) if alt is not None else 999.0)
    conf = ["high" if mg >= 2 * W["margin"] else "medium" if mg >= W["margin"] else "low" for mg in margin]
    roles = [ROLES[k] for k in best]
    # 스펠이 숫자 id 로만 남은 판은 가장 강한 근거(강타)를 온전히 믿지 않는다 — 최대 medium
    for i, f in enumerate(flags):
        if f["spells_numeric"] and conf[i] == "high": conf[i] = "medium"
    why = []
    for i in range(5):
        k = best[i]
        why.append(" ".join(whys[i][k]) or "-")
    # 시트에 쓸 최종값: 기록이 이미 5개 라인을 다 갖춘 팀에서 바뀌는 사람이 전부 '모호'면 손대지 않는다
    #   (근거 없는 탑↔미드 맞바꿈으로 남의 오프라인 픽을 지우지 않기 위해 — fix_positions.py 의 원칙과 같다)
    valid_rec = sorted(r for r in rec if r) == sorted(ROLES)
    diff = [i for i in range(5) if rec[i] != roles[i]]
    hold = bool(diff) and valid_rec and all(conf[i] == "low" for i in diff)
    final = list(rec) if hold else list(roles)
    # 기준 미달(차순위 차 <15) + 기록도 없는 사람은 UNKNOWN('') — 추측을 기록으로 남기지 않는다
    if not hold:
        for i in range(5):
            if conf[i] == "low" and not rec[i]: final[i] = ""
    return {"ok": True, "roles": roles, "final": final, "hold": hold, "conf": conf, "margin": margin, "total": round(best_total, 1),
            "unknown": [c == "low" for c in conf], "scrambled": scrambled, "cs_bad": cs_bad, "why": why,
            "changed": [bool(rec[i]) and rec[i] != roles[i] or not rec[i] for i in range(5)],
            "recorded": rec, "matrix": [[round(v, 1) for v in m] for m in mats]}


def from_sheet_row(row_get):
    """시트 한 행(열 이름 → 값 함수) → assign_team 입력 한 명."""
    met = {}
    import re as _re
    for tok in str(row_get("지표") or "").split("|"):
        mm = _re.match(r"^([a-z]+)(-?\d+(?:\.\d+)?)$", tok.strip())
        if mm: met[mm.group(1)] = float(mm.group(2))
    return {"champion": row_get("챔피언"), "spells": row_get("스펠") or None, "items": row_get("아이템"),
            "cs": met.get("cs"), "minutes": met.get("m") if met.get("m", 0) > 0 else None,
            "recorded": row_get("포지션")}
