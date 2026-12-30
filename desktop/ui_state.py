# -*- coding: utf-8 -*-
"""하이브리드 2트랙 공통 상태 어댑터 — 두뇌(파이썬 코어) 하나를 화면 두 개가 함께 읽는다.

왜 이 파일이 있나
------------------
스쿼드해체분석기의 진짜 일(롤 클라이언트 감시·전적 집계·시너지·AI 브리핑·봇 통신)은
`squad_analyzer.py` 의 백그라운드 스레드가 `gui_data` 에 쌓아 둔다. 예전에는 화면(tkinter)이
그 dict 를 직접 읽어 위젯을 고쳤기 때문에 '화면 = 프로그램' 이었다. 이제 화면이 두 개
(저사양 tkinter / 일반 웹 UI)이므로, **화면이 소비할 상태를 직렬화 가능한 JSON 한 덩어리**로
뽑아 주는 어댑터가 필요하다. 이 모듈이 그 어댑터다.

규칙
----
- 여기서는 tkinter 도 webview 도 import 하지 않는다(순수 표준 라이브러리).
  → 창 없이(CI·리눅스·테스트) 그대로 돌려 스냅샷을 검사할 수 있다.
- 코어의 자료 구조를 **바꾸지 않는다**. 읽기만 하고, 모양만 웹이 쓰기 좋게 다듬는다.
  (그래서 저사양 모드의 tkinter 화면은 예전 그대로 동작한다.)
- 어떤 입력이 이상해도 예외를 올리지 않는다. 화면이 죽는 것보다 빈 칸이 낫다.

스냅샷 계약(웹 UI `app.js` 가 소비):
    {
      "v": 1, "now": 1734..., "app": {...}, "teams": {"blue": {...}, "red": {...}},
      "synergy": {"good": {...}, "bad": {...}, "nemesis": {...}},
      "radar": {"labels": [...], "blue": [...], "red": [...]},
      "briefing": {"text": "...", "ts": 0.0}, "achievements": [...],
      "settings": {...}, "theme": {...css 변수...}
    }
"""

import json
import re
import time

SNAPSHOT_VERSION = 1

# 🎨 [2026-12-17 아리 요청 6] 멤버 팝업 6지표 — 양옆 창 값 + 대기실 인원 기준 순위 + 6각형 레이더
MEMBER_METRIC_KEYS = ("kda", "dpm", "kp", "kp15", "csd15", "gd15")
MEMBER_METRIC_LABELS = {
    "kda": ("KDA", "킬 · 데스 · 어시스트"), "dpm": ("DPM", "분당 대미지"),
    "kp": ("KP", "킬 관여율"), "kp15": ("KP@15", "15분 킬 관여율"),
    "csd15": ("CSD@15", "15분 CS 차이"), "gd15": ("GD@15", "15분 골드 차이"),
}
# 🎖 내부티어 정렬 순서 — TIER_ORDER_LIST(1上 … 3下 · 휴면)와 같다. 0티어는 폐지. 없는 사람은 맨 뒤.
INTERNAL_TIER_ORDER = ("1上", "1中", "1下", "2上", "2中", "2下", "3上", "3中", "3下", "휴면")
INTERNAL_TIER_RANK = {t: i for i, t in enumerate(INTERNAL_TIER_ORDER)}


def match_key(puuid="", name=""):
    """[v84.43.06b FixCode-0107] 단일 출처 매칭 키 — PUUID 우선(소문자),
    없으면 공백 제거·대소문자 무시 Riot ID(태그 포함) 정규화.
    슬롯(team_json)과 인원 리스트 행(lobby_json)이 같은 키를 써서
    공백·태그 1글자 차이로 카드 없는 사람으로 오분류되지 않게 한다."""
    pu = str(puuid or "").strip().lower()
    if pu:
        return "puuid:" + pu
    nm = re.sub(r"\s+", "", str(name or "")).casefold()
    return "name:" + nm if nm else ""

# ── 포지션 ────────────────────────────────────────────────────────────
POSITIONS = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY")
POS_KEY = {"TOP": "TOP", "JUNGLE": "JUNGLE", "MIDDLE": "MID",
           "BOTTOM": "ADC", "UTILITY": "SUPPORT", "NONE": "NONE"}
POS_LABEL = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드",
             "BOTTOM": "원딜", "UTILITY": "서폿", "NONE": "없음"}  # [v84.42.18b FixCode-0075] 관전·미선택 표기 통일


def normalize_sub_pos_list(subs, main_pos=None):
    """[v84.41.2b FixCode-0033] 부라인 표시 정규화 — squad_analyzer 정본과 동일 순서.
       ① 주라인 제거 → ② 중복 제거 → ③ ALL 포함 시 ['ALL'] → ④ 고유 4개 이상이면 ['ALL']."""
    main = str(main_pos or "").strip().upper()
    out = []
    for _k in (subs or []):
        k = str(_k or "").strip().upper()
        if k == "전라인":
            k = "ALL"
        if k not in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY", "ALL"):
            continue
        if k == main:
            continue
        if k not in out:
            out.append(k)
    if "ALL" in out or len(out) >= 4:
        return ["ALL"]
    return out


# [v84.41.12b FixCode-0043] 솔랭 티어 표시는 영문 약어로 통일한다(에메랄드=E 포함).
TIER_LABEL = {"IRON": "I", "BRONZE": "B", "SILVER": "S", "GOLD": "G",
              "PLATINUM": "P", "EMERALD": "E", "DIAMOND": "D",
              "MASTER": "M", "GRANDMASTER": "GM", "CHALLENGER": "C",
              "UNRANKED": "언랭"}
# 🎖 [23차 id 297] 아이언~다이아몬드는 디비전 숫자까지 붙여 표시한다(P 4).
#    마스터 이상·언랭은 디비전이 없으므로 티어명만. rank 는 LCU division / Riot rank 의
#    로마숫자(I~IV)나 숫자(1~4) 어느 쪽이 와도 받는다.
TIER_DIVISION_TIERS = ("IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND")
TIER_DIVISION_NUM = {"I": "1", "II": "2", "III": "3", "IV": "4",
                     "1": "1", "2": "2", "3": "3", "4": "4"}


def tier_label(tier, rank=""):
    """티어 코드 + 디비전(rank) → 표시 이름. 예: ('PLATINUM', 'IV') → 'P 4'."""
    label = TIER_LABEL.get(tier, "")
    if tier in TIER_DIVISION_TIERS:
        num = TIER_DIVISION_NUM.get(str(rank or "").strip().upper(), "")
        if num:
            return "%s %s" % (label, num)
    return label


# 🎯 [15차 id 229] 롤(솔로랭크) 티어 순서 — 아이언 0 … 챌린저 9, 언랭은 그 아래(-1)
LOL_TIER_RANK = {"UNRANKED": -1, "IRON": 0, "BRONZE": 1, "SILVER": 2, "GOLD": 3,
                 "PLATINUM": 4, "EMERALD": 5, "DIAMOND": 6, "MASTER": 7,
                 "GRANDMASTER": 8, "CHALLENGER": 9}

WAITING_NAME = "대기 중..."
WAITING_SUB = "소환사를 정찰하고 있습니다."

# 시너지 카드 3종 — (스냅샷 키, 제목, 아이콘, 톤, 비었을 때 배지)
SYNERGY_CARDS = (
    ("good", "고승률 시너지", "flame", "good", "안정적"),
    ("bad", "역시너지 경보", "warn", "warn", "평온"),
    ("nemesis", "적팀 인간상성", "swords", "danger", "평온"),
)

_DEFAULT_PALETTE = {
    "BG": "#0a0f1a", "BG_BAR": "#111827", "BG_CARD": "#141c2b", "BG_RAISED": "#1b2436",
    "TEXT": "#e7eaf3", "TEXT_SUB": "#9aa3b8", "TEXT_MUT": "#7d869c", "TEXT_ON": "#0e1017",
    "LINE": "#2a3042", "LINE_STRONG": "#3a4056", "ACCENT": "#e0a437", "ACCENT_H": "#f0c05a",
    "TEAM_BLUE": "#3a73e8", "TEAM_BLUE_BG": "#16243f", "TEAM_BLUE_FG": "#9cc0ff", "TEAM_BLUE_SOFT": "#182233",
    "TEAM_RED": "#e84057", "TEAM_RED_BG": "#3a1c25", "TEAM_RED_FG": "#ff9aa8", "TEAM_RED_SOFT": "#281a20",
    "GOLD": "#e0a437", "SUCCESS": "#2bb177", "WARN": "#e8930c", "INFO": "#39c7d6", "PURPLE": "#8a5cd6",
}

HEX6 = re.compile(r"^#[0-9a-fA-F]{6}$")


# ── 작은 도우미 ───────────────────────────────────────────────────────
def _d(obj, key, default=None):
    """dict/tuple 어떤 모양이 와도 안전하게 꺼낸다."""
    try:
        if isinstance(obj, dict):
            v = obj.get(key, default)
        else:
            v = getattr(obj, key, default)
        return default if v is None else v
    except Exception:
        return default


def _s(v, limit=160):
    try:
        t = str(v if v is not None else "")
    except Exception:
        return ""
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t).strip()
    return t[:limit]


def _num(v, default=0.0):
    try:
        f = float(v)
        if f != f or f in (float("inf"), float("-inf")):   # NaN/inf 는 JSON 에 못 쓴다
            return default
        return f
    except Exception:
        return default


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def json_safe(obj):
    """json.dumps 가 확실히 받는 모양으로 바꾼다(모르는 타입은 문자열). 테스트·브리지 공용."""
    if obj is None or isinstance(obj, (bool, int, str)):
        return obj
    if isinstance(obj, float):
        return obj if obj == obj and obj not in (float("inf"), float("-inf")) else None
    if isinstance(obj, dict):
        return {str(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    return _s(obj, 400)


# ── 챔피언 ────────────────────────────────────────────────────────────
def champ_json(entry, kor_to_eng=None, ddragon=None, want_wr=False, icon_base=None):
    """모스트·고승률픽·밴추천 항목 → {name, eng, icon, count, wr}.
       entry 는 {'name':..,'count':..} dict 이거나 그냥 문자열일 수 있다(코어가 둘 다 만든다).
       icon_base: 🖼 [2026-12-17 아리 요청] 번들 챔피언 초상화 폴더(예 'assets/champs') — 주면 그 안의
       로컬 png(assets/champs/<Eng>.png)를 쓰고, 없으면 예전처럼 Data Dragon 주소를 만든다."""
    if entry is None:
        return None
    if isinstance(entry, str):
        name, count, wr = entry, None, None
    else:
        name = _d(entry, "name") or _d(entry, "champ") or ""
        count = _d(entry, "count")
        wr = _d(entry, "wr") if _d(entry, "wr") is not None else _d(entry, "winrate")
    name = _s(name, 40)
    if not name:
        return None
    eng = ""
    try:
        if kor_to_eng:
            eng = kor_to_eng.get(name) or kor_to_eng.get(name.replace(" ", "")) or ""
    except Exception:
        eng = ""
    eng = _s(eng, 40)
    icon = ""
    if eng and icon_base:
        icon = "%s/%s.png" % (str(icon_base).rstrip("/"), eng)
    elif eng and ddragon:
        icon = "https://ddragon.leagueoflegends.com/cdn/%s/img/champion/%s.png" % (_s(ddragon, 20), eng)
    out = {"name": name, "eng": eng, "icon": icon}
    if count is not None:
        try:
            out["count"] = int(_num(count, 0))
        except Exception:
            out["count"] = 0
    if want_wr and wr is not None:
        out["wr"] = round(_num(wr, 0.0), 1)
    return out


def champ_list(entries, limit=5, kor_to_eng=None, ddragon=None, want_wr=False, icon_base=None):
    out = []
    for e in list(entries or [])[:limit]:
        c = champ_json(e, kor_to_eng=kor_to_eng, ddragon=ddragon, want_wr=want_wr, icon_base=icon_base)
        if c:
            out.append(c)
    return out


# ── 슬롯(선수 한 칸) ─────────────────────────────────────────────────
def slot_json(row, side, pos_view=True, ahri_lobby=False, kor_to_eng=None, ddragon=None,
              power_fn=None, lock_champ=None, icon_base=None, tier_fn=None):
    """gui_data 의 (p, stats) 한 쌍 → 웹 슬롯 한 칸.

    p     : {'name','puuid','chosen_pos_icon','tier_icon','lp', ...}
    stats : {'summary','most_list','op_list','most_by_pos','op_by_pos','streak_val',
             'overall_wr','games','side_wr_str', ...}
    빈 칸(None)은 '대기 중...' 슬롯으로 돌려준다 — 웹이 모양을 따로 만들지 않게.
    """
    if not row:
        return empty_slot(side)
    try:
        p, s = row[0], row[1]
    except Exception:
        p, s = row, {}
    if not isinstance(p, dict):
        try:
            p = dict(p)
        except Exception:
            return empty_slot(side)
    if not isinstance(s, dict):
        s = {}

    # [v84.38.11b id 169] 아리 프리셋: 대기실 선택 포지션 그대로(미선택=NONE, 중복 허용)
    pos = _s(_d(p, "lobby_pos" if ahri_lobby else "chosen_pos_icon", "NONE"), 16).upper() or "NONE"
    if pos not in POS_KEY:
        pos = "NONE"
    name = _s(_d(p, "name") or _d(p, "summonerName") or _d(p, "gameName"), 60)
    if not name or name.startswith("Wait") or name in ("대기 중...", "알 수 없는 유저"):
        return empty_slot(side, pos)

    tier = _s(_d(p, "tier_icon", "UNRANKED"), 20).upper() or "UNRANKED"
    if tier not in TIER_LABEL:
        tier = "UNRANKED"
    lp = int(_num(_d(p, "lp", 0), 0))

    # 포지션 뷰(현재 자리) / 전체 뷰 — tkinter 화면과 똑같은 규칙(코어 _display_champ_lists 와 동일)
    pkor = POS_LABEL.get(pos, "없음")
    most, op, tag = s.get("most_list") or [], s.get("op_list") or [], ""
    if pos_view:
        mbp = s.get("most_by_pos") or {}
        obp = s.get("op_by_pos") or {}
        if pkor in mbp:
            most, op, tag = mbp.get(pkor) or [], obp.get(pkor) or [], pkor
        else:
            tag = "전체"

    # 확정 픽 — 호출자가 puuid→{'name'|'kor','eng'} 로 풀어서 넘긴다(코어의 챔프 id 맵은 이 모듈이 모른다).
    champ = None
    try:
        pu = _s(_d(p, "puuid"), 80).lower()
        got = (lock_champ or {}).get(pu) if pu else None
        if got is None:
            got = _d(p, "championId") if isinstance(_d(p, "championId"), (dict, str)) else None
        if isinstance(got, dict):
            nm = _d(got, "name") or _d(got, "kor") or ""
            eng = _d(got, "eng") or ""
            if nm or eng:
                champ = champ_json({"name": nm or eng}, kor_to_eng=kor_to_eng, ddragon=ddragon, icon_base=icon_base)
                if champ and eng and not champ.get("icon"):
                    champ["eng"] = _s(eng, 40)
                    if icon_base:
                        champ["icon"] = "%s/%s.png" % (str(icon_base).rstrip("/"), _s(eng, 40))
                    elif ddragon:
                        champ["icon"] = ("https://ddragon.leagueoflegends.com/cdn/%s/img/champion/%s.png"
                                         % (_s(ddragon, 20), _s(eng, 40)))
        elif isinstance(got, str) and got and not got.isdigit():
            champ = champ_json(got, kor_to_eng=kor_to_eng, ddragon=ddragon, icon_base=icon_base)
    except Exception:
        champ = None

    # 🎖 [21차 id 271] 내부티어(클랜 티어표) — 코어 tier_of() 를 그대로 받아 슬롯에 싣는다.
    #    (스냅샷 어댑터는 시트·클랜 티어표를 모르므로 창의에서 함수로 받는다. 없으면 빈 문자열)
    itier = ""
    if tier_fn is not None:
        try: itier = _s(tier_fn(name) or "", 8)
        except Exception: itier = ""

    _spec = bool(_d(p, "is_spectator"))
    power = None
    if power_fn is not None and not _spec:  # [v84.42.18b] 관전자는 전투력·레이더·승률에서 제외
        try:
            power = round(_num(power_fn(name, s), 0.0), 1)
            if power <= 0:
                power = None
        except Exception:
            power = None

    out = {
        "empty": False,
        "side": side,
        "pos": pos,
        "posKey": POS_KEY.get(pos, "NONE"),
        "posLabel": POS_LABEL.get(pos, ""),
        "name": name,
        "matchKey": match_key(_d(p, "puuid"), name),
        "tier": tier,
        "tierLabel": tier_label(tier, _d(p, "rank") or _d(p, "division")),
        "itier": itier,
        "lp": lp,
        "power": power,
        "champ": champ,
        "records": _s(s.get("summary") or "기록 없음", 80),
        "sideWr": _s(s.get("side_wr_str") or "", 40),
        "streak": int(_num(s.get("streak_val", 0), 0)),
        "games": int(_num(s.get("games", 0), 0)),
        "wr": round(_num(s.get("overall_wr", 0.0), 0.0) * 100, 1) if s.get("overall_wr") is not None else None,
        "most": champ_list(most, 5, kor_to_eng=kor_to_eng, ddragon=ddragon, icon_base=icon_base),
        "op": champ_list(op, 5, kor_to_eng=kor_to_eng, ddragon=ddragon, want_wr=True, icon_base=icon_base),
        # [v84.38.04b id 393] 아리 프리셋 모스트(최대 10, 승률 포함) — stats에 있으면 전달
        "ahri": champ_list(s.get("ahri_list") or [], 10, kor_to_eng=kor_to_eng, ddragon=ddragon, want_wr=True, icon_base=icon_base),
        "posTag": _s(tag, 8),
        "spectator": _spec,
    }
    return out


def empty_slot(side, pos="NONE"):
    pos = pos if pos in POS_KEY else "NONE"
    return {"empty": True, "side": side, "pos": pos, "posKey": POS_KEY.get(pos, "NONE"),
            "posLabel": POS_LABEL.get(pos, ""), "name": WAITING_NAME, "matchKey": "", "sub": WAITING_SUB,
            "tier": "UNRANKED", "tierLabel": "", "itier": "", "lp": 0, "power": None, "champ": None,
            "records": "", "sideWr": "", "streak": 0, "games": 0, "wr": None,
            "most": [], "op": [], "ahri": [], "posTag": "", "spectator": False}


_POS_ALIAS = {"MID": "MIDDLE", "ADC": "BOTTOM", "SUPPORT": "UTILITY"}


def _champ_select_key(row):
    """[v84.42.12b FixCode-0069] 밴픽 정렬 키 — lobby_pos 우선, 없으면 chosen_pos_icon.
    유효 포지션은 탑→서폿 순, 미배정(NONE)·중복은 original_idx 순으로 뒤에 붙는다."""
    try:
        p = row[0] if isinstance(row, (list, tuple)) else row
        if not isinstance(p, dict):
            return (len(POSITIONS), 99)
        try:
            oi = int(p.get("original_idx", 99))
        except Exception:
            oi = 99
        for key in ("lobby_pos", "chosen_pos_icon"):
            pos = _s(p.get(key) or "", 16).upper()
            pos = _POS_ALIAS.get(pos, pos)
            if pos in POSITIONS:
                return (POSITIONS.index(pos), oi)
        return (len(POSITIONS), oi)
    except Exception:
        return (len(POSITIONS), 99)


def team_json(side, rows, pos_view=True, ahri_lobby=False, champ_select=False, **kw):
    """한 팀 5칸 — 모자라면 빈 칸으로 채운다(웹은 언제나 5칸을 그린다).
    [v84.38.11b id 169] ahri_lobby 면 고정 5라인 강제 정렬 없이 대기실 배치 순서
    (original_idx) 그대로, 포지션도 선택값 그대로(중복·미선택 포함) 보여준다.
    [v84.42.12b FixCode-0069] 단, 밴픽창(champ_select) 돌입 시에는 프리셋과 무관하게
    양 팀 모두 탑·정글·미드·원딜·서폿 순으로 정렬한다."""
    rows = list(rows or [])[:5]
    if champ_select:
        rows = sorted(rows, key=_champ_select_key)
    elif ahri_lobby:
        def _oi(r):
            try: return int((r[0] if isinstance(r, (list, tuple)) else r).get("original_idx", 99))
            except Exception: return 99
        rows = sorted(rows, key=_oi)
    slots = []
    for i in range(5):
        row = rows[i] if i < len(rows) else None
        slot = slot_json(row, side, pos_view=pos_view, ahri_lobby=ahri_lobby, **kw) if row else empty_slot(side)
        if slot.get("empty") and (champ_select or not ahri_lobby):
            # 자리는 비어 있어도 포지션 이름은 보여 준다(tkinter 화면과 동일한 느낌)
            slot["pos"] = POSITIONS[i]
            slot["posKey"] = POS_KEY[POSITIONS[i]]
            slot["posLabel"] = POS_LABEL[POSITIONS[i]]
        slots.append(slot)
    return slots


# ── 시너지 3칸 ────────────────────────────────────────────────────────
def split_synergy(raw, limit=6):
    """gui_data 의 시너지 문자열(줄바꿈 묶음) → 줄 목록.
       코어는 ' - 특이사항 없음 (안정적)' 처럼 앞에 ' - ' 를 붙여 둔다 — 그 표식만 떼고 그대로 보여 준다."""
    text = _s(raw, 1200)
    if not text:
        return []
    lines = []
    for ln in re.split(r"[\r\n]+", text):
        ln = ln.strip()
        ln = re.sub(r"^[-•·]\s*", "", ln).strip()
        if ln:
            lines.append(_s(ln, 200))
        if len(lines) >= limit:
            break
    return lines


def synergy_card(raw, title, icon, tone, empty_pill):
    lines = split_synergy(raw)
    quiet = (not lines) or all(("특이사항 없음" in ln) or ("상성 매칭 없음" in ln) for ln in lines)
    pill = empty_pill if quiet else "주의"
    if not lines:
        lines = ["- 특이사항 없음"]
    return {"title": title, "icon": icon, "tone": tone if not quiet else "calm",
            "pill": pill, "lines": lines, "quiet": bool(quiet)}


# ── 레이더(팀 5축) ────────────────────────────────────────────────────
def radar_json(blue_slots, red_slots):
    """5축(탑·정글·미드·원딜·서폿) = 그 자리 선수의 '1인분 전투력'(0~12).
       전투력을 못 구한 자리는 None — 웹은 그 축을 비워 그린다(0 으로 속이지 않는다)."""
    def axis(slots):
        vals = []
        for i in range(5):
            v = slots[i].get("power") if i < len(slots) else None
            vals.append(None if v is None else round(_clamp(_num(v, 0.0), 0.0, 12.0), 2))
        return vals
    b, r = axis(blue_slots), axis(red_slots)
    has = any(v is not None for v in b + r)
    return {"labels": ["탑", "정글", "미드", "원딜", "서폿"], "keys": list(POSITIONS),
            "blue": b, "red": r, "max": 12.0, "has": has}


# ── 테마 ──────────────────────────────────────────────────────────────
def theme_json(palette=None, cfg=None, web=None):
    """코어 팔레트(+웹 전용 설정) → 웹 CSS 변수 묶음.
       theme.py 의 토큰을 그대로 쓰므로 tkinter 화면과 웹 화면의 색이 같은 곳에서 온다."""
    pal = dict(_DEFAULT_PALETTE)
    for k, v in (palette or {}).items():
        if k in pal and isinstance(v, str) and HEX6.match(v.strip()):
            pal[k] = v.strip()
    cfg = cfg or {}
    web = web or {}
    accent = _s(web.get("accent") or cfg.get("web_accent") or "", 7)
    if HEX6.match(accent):
        pal["ACCENT"] = accent
    try:
        opacity = _clamp(int(_num(web.get("opacity", cfg.get("web_opacity", 78)), 78)), 30, 100)
    except Exception:
        opacity = 78
    try:
        glow = _clamp(int(_num(web.get("glow", cfg.get("web_glow", 70)), 70)), 0, 100)
    except Exception:
        glow = 70
    try:
        scale = _clamp(int(_num(web.get("fontScale", cfg.get("web_font_scale", 100)), 100)), 80, 140)
    except Exception:
        scale = 100
    anim = bool(web.get("animation", cfg.get("web_animation", True)))
    return {
        "bg": pal["BG"], "bgBar": pal["BG_BAR"], "card": pal["BG_CARD"], "raised": pal["BG_RAISED"],
        "text": pal["TEXT"], "sub": pal["TEXT_SUB"], "mut": pal["TEXT_MUT"],
        "line": pal["LINE"], "lineStrong": pal["LINE_STRONG"],
        "accent": pal["ACCENT"], "accentH": pal["ACCENT_H"],
        "blue": pal["TEAM_BLUE"], "blueBg": pal["TEAM_BLUE_BG"], "blueFg": pal["TEAM_BLUE_FG"],
        "blueSoft": pal["TEAM_BLUE_SOFT"],
        "red": pal["TEAM_RED"], "redBg": pal["TEAM_RED_BG"], "redFg": pal["TEAM_RED_FG"],
        "redSoft": pal["TEAM_RED_SOFT"],
        "gold": pal["GOLD"], "green": pal["SUCCESS"], "warn": pal["WARN"],
        "cyan": pal["INFO"], "purple": pal["PURPLE"],
        "opacity": opacity, "glow": glow / 100.0, "fontScale": scale / 100.0,
        "animation": anim,
    }


# ── 설정 ──────────────────────────────────────────────────────────────
def _minimap_interval_json(v):
    """미니맵 브리핑 간격 — 5~60초로 붙잡아 5초 단위(5·10·15…60)로 맞춘다. 기본 30. (7차: 최소 10 → 5초)"""
    n = int(_clamp(_num(v, 30), 5, 60))
    n = int(round(n / 5.0)) * 5
    return max(5, min(60, n))


def _start_tab_json(v):
    """🧭 [22차 id 275] 시작 시 오른쪽 화면 탭 — 정해 둔 값만 통과, 그 밖은 'auto'(마지막 탭 기억)."""
    s = str(v or "").strip().lower()
    return s if s in ("auto", "lobby", "synergy", "ghost", "memo", "none") else "auto"


def _win_preset_json(v):
    """🖥 [23차 id 287] 창 크기 프리셋 5개 — 예전 키는 가장 가까운 새 프리셋으로,
    미선택·모르는 값은 'auto'(화면에 안 보이는 내부 기본값)."""
    s = str(v or "").strip().lower()
    legacy = {"compact": "1280x720", "standard": "1600x900", "wide": "1600x900"}
    if s in ("min", "1280x720", "1600x900", "1920x1080", "max", "auto"):
        return s
    return legacy.get(s, "auto")


def settings_json(cfg, mode="web"):
    cfg = cfg or {}
    try:
        pack = _s(cfg.get("voice_pack") or "default", 16) or "default"
    except Exception:
        pack = "default"
    return {
        "uiMode": _s(mode, 8) or "web",
        "theme": _s(cfg.get("theme") or "default", 16) or "default",
        "themeImageDim": int(_clamp(_num(cfg.get("theme_image_dim", 40), 40), 0, 90)),
        "hasThemeImage": bool(cfg.get("theme_image")),
        "accent": _s(cfg.get("web_accent") or "", 7),
        "opacity": int(_clamp(_num(cfg.get("web_opacity", 78), 78), 30, 100)),
        "glow": int(_clamp(_num(cfg.get("web_glow", 70), 70), 0, 100)),
        "fontScale": int(_clamp(_num(cfg.get("web_font_scale", 100), 100), 80, 140)),
        "animation": bool(cfg.get("web_animation", True)),
        "sideArt": bool(cfg.get("web_side_art", False)) and not bool(cfg.get("web_yuumi_art", False)),  # 상호배타(둘 다 true 인 옛 값은 유미 우선)
        "yuumiArt": bool(cfg.get("web_yuumi_art", False)),   # [v84.41.7b FixCode-0038]
        "ahriBgmPaused": bool(cfg.get("web_ahri_bgm_paused", False)),   # [v84.41.15b FixCode-0046]
        "yuumiBgmPaused": bool(cfg.get("web_yuumi_bgm_paused", False)), # [v84.41.15b FixCode-0046]
        "memoText": str(cfg.get("web_memo_text") or "")[:20000],  # [v84.41.17b FixCode-0048]
        "memoOpen": bool(cfg.get("web_memo_open", False)),        # [v84.41.17b FixCode-0048]
        "posView": bool(cfg.get("web_pos_view", cfg.get("pos_view_default", True))),
        "voicePack": pack,
        "voiceVolume": int(_clamp(_num(cfg.get("brief_volume", cfg.get("voice_volume", 100)), 100), 0, 100)),
        "briefPreset": ("ahri" if _s(cfg.get("brief_preset") or "", 12).lower() == "ahri" else "normal"),
        "displayPreset": ("ahri" if _s(cfg.get("display_preset") or "", 12).lower() == "ahri" else "yumi"),   # [v84.38.02b #10]
        # 🗺 [2026-12-17 아리님 요청] 미니맵 브리핑 — 기본 꺼짐 · 간격 10~60초(5초 단위, 기본 30초)
        "minimapBrief": bool(cfg.get("minimap_brief", False)),
        "minimapInterval": _minimap_interval_json(cfg.get("minimap_interval", 30)),
        # 🔊 [2026-12-17 아리님 요청 6] 아리 프리셋 전용 볼륨(0~100, 기본 100)
        "minimapVolume": int(_clamp(_num(cfg.get("minimap_volume", 100), 100), 0, 100)),
        "objBriefVolume": int(_clamp(_num(cfg.get("obj_brief_volume", 100), 100), 0, 100)),
        # 🎙 [v84.42.09b FixCode-0065] 브리핑 항목별 ON/OFF(기본 켬)
        "briefCannon": bool(cfg.get("brief_cannon", True)),
        "briefCrab": bool(cfg.get("brief_crab", True)),
        "briefGrub": bool(cfg.get("brief_grub", True)),
        "briefHerald": bool(cfg.get("brief_herald", True)),
        "briefBaron": bool(cfg.get("brief_baron", True)),
        "briefDragon": bool(cfg.get("brief_dragon", True)),
        "showSynergy": bool(cfg.get("show_synergy", True)),
        "hideSynergy": bool(cfg.get("web_hide_synergy", False)),
        "hideRadar": bool(cfg.get("web_hide_radar", False)),
        "frameless": bool(cfg.get("web_frameless", False)),
        # 🖥 [23차 id 287] 창 크기 프리셋 5개 — 같은 config 키(win_preset), 예전 키는 정규화
        "winPreset": _win_preset_json(cfg.get("win_preset")),
        # 🧭 [22차 id 275] 시작 시 오른쪽 화면 기본 탭 — 대기실·시너지·고스트밴픽왕·메모·없음(닫힘).
        #   'auto' 는 예전처럼 '마지막에 보던 탭'(또는 권한별 기본값)이다.
        "startTab": _start_tab_json(cfg.get("web_start_tab")),
        "ghostOverlay": bool(cfg.get("web_ghost_overlay", False)),  # [v84.45.17b FixCode-0135]
        "ghostOverlayTop": bool(cfg.get("web_ghost_overlay_top", False)),  # [v84.45.17b FixCode-0135]
        "lolpsCard": bool(cfg.get("show_lolps_card", True)),  # [v84.46.04b FixCode-0161] 기본 켬
        # 🔑 [21차 id 274-1] 스해분PRO 구독 토큰 — 값은 내려보내지 않고 '등록 여부·끝 4자리'만(화면 노출 최소화)
        "pro": _pro_info(cfg.get("coach_token")),
    }


def _pro_info(token):
    """구독 토큰 → 화면에 보여 줄 요약 {has, hint}. 토큰 원문은 웹으로 내려보내지 않는다."""
    t = str(token or "").strip()
    if not t:
        return {"has": False, "hint": ""}
    tail = t[-4:] if len(t) > 4 else t
    return {"has": True, "hint": "끝 " + tail}


def _phase_of(status):
    s = _s(status, 80)
    if "인게임" in s:
        return "INGAME"
    if "밴픽" in s:
        return "CHAMPSELECT"
    if "대기실" in s or "정찰" in s:
        return "LOBBY"
    if "오프라인" in s or "클라이언트를 실행" in s or "탐색" in s:
        return "OFFLINE"
    return "IDLE"


def _ban_label(names):
    names = [(_d(n, "name") if isinstance(n, dict) else str(n)) for n in (names or [])]
    names = [_s(n, 20) for n in names if _s(n, 20)]
    if not names:
        return "자유 밴"
    return " · ".join(names[:5])


def ban_list(entries, enemy_slots=None, kor_to_eng=None, ddragon=None, limit=5, icon_base=None):
    """🖼 [2026-12-17 아리 요청] 밴 추천 목록 → 챔피언 초상화 카드 [{name, eng, icon, count?, wr?}].
       · 코어 목록은 챔프 이름 문자열(또는 {'name':..}) — champ_json 으로 영문명·초상화 주소를 붙인다.
       · 상대 팀 슬롯의 모스트·고승률 통계에서 같은 챔프의 판수·승률을 모아 툴팁에 보탠다(없으면 이름만)."""
    raw = list(entries or [])
    if not raw:
        return []
    agg = {}
    for slot in list(enemy_slots or []):
        if not isinstance(slot, dict) or slot.get("empty"):
            continue
        covered = set()
        for c in (slot.get("op") or []):
            if not isinstance(c, dict) or not c.get("name"):
                continue
            nm = c["name"]
            n = int(_num(c.get("count", 0), 0))
            wr = _num(c.get("wr", 0), 0.0)
            a = agg.setdefault(nm, {"games": 0, "wins": 0.0, "extra": 0})
            a["games"] += n
            a["wins"] += wr * n / 100.0
            covered.add(nm)
        for c in (slot.get("most") or []):
            if not isinstance(c, dict) or not c.get("name"):
                continue
            nm = c["name"]
            if nm in covered:
                continue
            a = agg.setdefault(nm, {"games": 0, "wins": 0.0, "extra": 0})
            a["extra"] += int(_num(c.get("count", 0), 0))
    out = []
    for e in raw[:limit]:
        c = champ_json(e, kor_to_eng=kor_to_eng, ddragon=ddragon, want_wr=True, icon_base=icon_base)
        if not c:
            continue
        a = agg.get(c["name"])
        if a:
            total = int(a["games"] + a["extra"])
            if a["games"] > 0 and c.get("wr") is None:
                c["wr"] = round(100.0 * a["wins"] / a["games"], 1)
            if c.get("count") is None and total > 0:
                c["count"] = total
        out.append(c)
    return out


# ── 멤버 팝업 · 대기실 인원 리스트 · 6지표 레이더 ─────────────────────
def _metric_num(v):
    if v is None:
        return None
    try:
        f = float(v)
    except Exception:
        return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    return round(f, 2)


def _lane_champs(entries, limit, with_wr):
    """[10차 id 188] 라인별 모스트픽·고승률픽 카드 정리 — 이름·아이콘·판수·승·승률만 남긴다."""
    out = []
    for c in (entries or [])[:limit]:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        ent = {"name": _s(c.get("name"), 40), "icon": _s(c.get("icon") or "", 200),
               "games": int(_num(c.get("games"), 0))}
        if with_wr:
            if c.get("wins") is not None:
                ent["wins"] = int(_num(c.get("wins"), 0))
            _wr = c.get("wr") if c.get("wr") is not None else c.get("winRate")
            if _wr is not None:
                ent["wr"] = round(_num(_wr, 0.0), 1)
                ent["winRate"] = ent["wr"]
            ent["count"] = ent["games"]
        out.append(ent)
    return out


def _ahri_picks(entries):
    """[v84.42.01b FixCode-0057] 아리 프리셋 POINT PICKS 최대 5칸 정리 —
       이름·아이콘·판수·승·패·승률·그룹(green/yellow/normal)만 남긴다."""
    out = []
    for c in (entries or [])[:5]:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        games = int(_num(c.get("games") if c.get("games") is not None
                         else c.get("count"), 0))
        wins = int(_num(c.get("wins"), 0))
        wr = c.get("wr") if c.get("wr") is not None else c.get("winRate")
        group = _s(c.get("group") or "normal", 12)
        out.append({"name": _s(c.get("name"), 40), "icon": _s(c.get("icon") or "", 200),
                    "games": games, "count": games, "wins": wins,
                    "losses": int(_num(c.get("losses"), max(0, games - wins))),
                    "wr": round(_num(wr, 0.0), 1), "winRate": round(_num(wr, 0.0), 1),
                    "group": group if group in ("green", "yellow", "normal") else "normal"})
    return out


def member_json(slot, detail=None):
    """대기실 한 명 → 멤버 팝업 데이터.
       slot   : team_json 이 만든 슬롯 dict
       detail : 코어(_web_member_details)가 내전 시트에서 계산한 값 —
                {internalTier, mainPos, subPos, metrics, most, best, ...}
                없으면 슬롯의 모스트/고승률픽으로 폴백하고 지표는 None 으로 둔다(0 으로 속이지 않는다)."""
    slot = slot if isinstance(slot, dict) else {}
    d = detail if isinstance(detail, dict) else {}
    src = d.get("metrics") if isinstance(d.get("metrics"), dict) else {}
    metrics = {k: _metric_num(src.get(k)) for k in MEMBER_METRIC_KEYS}

    most = []
    for c in (d.get("most") or slot.get("most") or []):
        if not isinstance(c, dict) or not c.get("name"):
            continue
        games = c.get("games")
        if games is None:
            games = c.get("count")
        ent = {"name": _s(c.get("name"), 40), "eng": _s(c.get("eng") or "", 40),
               "icon": _s(c.get("icon") or "", 200),
               "games": int(_num(games, 0)) if games is not None else None}
        if c.get("wins") is not None:
            ent["wins"] = int(_num(c.get("wins"), 0))
            ent["losses"] = int(_num(c.get("losses"), max(0, int(_num(games, 0)) - ent["wins"])))
        most.append(ent)
    best = []
    for c in (d.get("best") or slot.get("op") or []):
        if not isinstance(c, dict) or not c.get("name"):
            continue
        wr = c.get("winRate") if c.get("winRate") is not None else c.get("wr")
        games = c.get("games")
        if games is None:
            games = c.get("count")
        best.append({"name": _s(c.get("name"), 40), "eng": _s(c.get("eng") or "", 40),
                     "icon": _s(c.get("icon") or "", 200),
                     "games": int(_num(games, 0)) if games is not None else None,
                     "winRate": round(_num(wr, 0.0), 1) if wr is not None else None})

    _allowed_pos = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY", "ALL")
    internal = _s(d.get("internalTier") or "", 8)
    if internal == "0": internal = "휴면"      # 0티어 폐지 — 옛 값은 휴면으로 본다
    main_pos = (_s(d.get("mainPos") or slot.get("pos") or "NONE", 12).upper() or "NONE")
    sub_pos = (_s(d.get("subPos") or "NONE", 12).upper() or "NONE")
    # [FixCode-0033] 주라인 제거·ALL/4개 축약 — 목록이 비면 subPos 폴백도 같은 규칙
    sub_list = normalize_sub_pos_list(d.get("subPosList") or [], main_pos)
    if not sub_list and sub_pos in _allowed_pos:
        sub_list = normalize_sub_pos_list([sub_pos], main_pos)
    sub_label = _s(d.get("subPosLabel") or "", 12)
    if sub_list == ["ALL"]:
        sub_pos, sub_label = "ALL", "전라인"
    elif sub_list:
        sub_pos = sub_list[0]
    # 🎨 [10차 id 188] 라인별 상세(판수·비중·승률·KDA/DPM/KP·모스트픽·고승률픽) + 최근 10판
    lanes = {}
    for key, L in (d.get("lanes") or {}).items():
        if not isinstance(L, dict):
            continue
        lanes[_s(key, 12)] = {
            "pos": _s(L.get("pos") or key, 12), "label": _s(L.get("label") or "", 12),
            "games": int(_num(L.get("games"), 0)), "wins": int(_num(L.get("wins"), 0)),
            "wr": _metric_num(L.get("wr")), "kda": _metric_num(L.get("kda")),
            "dpm": _metric_num(L.get("dpm")), "kp": _metric_num(L.get("kp")),
            "pct": _metric_num(L.get("pct")) or 0.0,
            "most": _lane_champs(L.get("most"), 4, True),
            "best": _lane_champs(L.get("best"), 3, True),
        }
    # 🏷 [v84.38.14b id 455-2 (id 439 적용)] 아리 프리셋 A/B/C 기준별 라인 모스트픽·고승률픽(최대 5개씩)
    #   A 내전만 · B 내전+올해 솔·자랭 · C 내전+올해·작년 솔·자랭 — 없으면 빈 dict(유미 프리셋은 안 쓴다)
    scopes = {}
    _sc_src = d.get("champScopes") if isinstance(d.get("champScopes"), dict) else {}
    for _sk in ("A", "B", "C"):
        _per = _sc_src.get(_sk)
        if not isinstance(_per, dict):
            continue
        _lane_out = {}
        for _pk, _L in _per.items():
            if not isinstance(_L, dict):
                continue
            _lane_out[_s(_pk, 12).upper()] = {
                "most": _lane_champs(_L.get("most"), 5, True),
                "best": _lane_champs(_L.get("best"), 5, True),
                # [v84.38.16b id 478] 기준별 합산 판수·승률 (B·C 블록 머리 표기용)
                "games": int(_num(_L.get("games"), 0)),
                "wins": int(_num(_L.get("wins"), 0)),
                "wr": _metric_num(_L.get("wr")),
            }
        scopes[_sk] = _lane_out
    # ⚔️ [v84.38.10b id 424] 상대 전적 — 상대 이름별 {all: 포지션 무관, pos: 현재 포지션 기준}
    vs = {}
    for opp, rec in list((d.get("vs") or {}).items())[:5]:
        if not isinstance(rec, dict):
            continue
        ent = {}
        for kind in ("all", "pos"):
            r = rec.get(kind)
            if isinstance(r, dict) and int(_num(r.get("g"), 0)) > 0:
                ent[kind] = {"g": int(_num(r.get("g"), 0)), "w": int(_num(r.get("w"), 0)),
                             "l": int(_num(r.get("l"), 0)), "wr": _metric_num(r.get("wr"))}
            else:
                ent[kind] = None
        if ent["all"] or ent["pos"]:
            vs[_s(opp, 60)] = ent
    # [v84.41.8b FixCode-0039] laneGames 는 작은 배지(주라인) 기준 판수 —
    #   선언 주라인(main_pos)의 lanes 판수, 없으면 코어가 준 주라인 판수.
    #   큰 아이콘(배정 라인)은 pos/posLabel 이 따로 담당한다.
    _main_lane = lanes.get(main_pos) if isinstance(lanes, dict) else None
    if isinstance(_main_lane, dict) and int(_num(_main_lane.get("games"), 0)) > 0:
        _main_lane_games = int(_num(_main_lane.get("games"), 0))
    elif d.get("laneGames") is not None:
        _main_lane_games = int(_num(d.get("laneGames"), 0)) or None
    else:
        _main_lane_games = None
    recent = []
    for r in (d.get("recent") or [])[-10:]:
        if not isinstance(r, dict):
            continue
        recent.append({"win": bool(r.get("win")), "champ": _s(r.get("champ"), 40),
                       "pos": _s(r.get("pos"), 12)})
    return {
        "name": _s(slot.get("name"), 60), "side": _s(slot.get("side"), 8),
        "pos": _s(slot.get("pos") or "NONE", 12), "posLabel": _s(slot.get("posLabel") or "", 12),
        "tier": _s(slot.get("tier") or "UNRANKED", 20), "tierLabel": _s(slot.get("tierLabel") or "", 20),
        "lp": int(_num(slot.get("lp"), 0)),
        "records": _s(slot.get("records") or "", 80), "games": int(_num(slot.get("games"), 0)),
        "internalTier": internal, "internalRank": INTERNAL_TIER_RANK.get(internal, 99),
        "mainPos": main_pos, "mainPosLabel": _s(d.get("mainPosLabel") or slot.get("posLabel") or "", 12),
        "subPos": sub_pos, "subPosLabel": sub_label,
        "subPosList": sub_list,
        "laneGames": _main_lane_games,
        "metrics": metrics, "ranks": {}, "most": most[:5], "best": best[:3],
        "ahri": _lane_champs(d.get("ahri") or slot.get("ahri") or [], 10, True),
        # [v84.42.01b FixCode-0057] 아리 프리셋 POINT PICKS(초록/노란/일반 최대 5칸)
        "ahriPicks": _ahri_picks(d.get("ahriPicks") or []),
        "champScopes": scopes,
        # 🦊 [v84.38.16.1b] 솔랭·자랭 전적(AHRI_RANK100) 상태 — ready / collecting / missing
        "rankState": _s(d.get("rankState") or "", 16),
        "lanes": lanes, "laneSum": int(_num(d.get("laneSum"), 0)),
        "recent": recent, "recentWr": _metric_num(d.get("recentWr")), "vs": vs,
    }


def assign_member_ranks(members):
    """🎖 [아리 요청 6] 지표별 '현재 대기실 인원(최대 10명)' 기준 순위 — 값이 있는 사람만 센다(동점 동순위)."""
    members = members if isinstance(members, dict) else {}
    for key in MEMBER_METRIC_KEYS:
        vals = []
        for nm, m in members.items():
            v = ((m.get("metrics") or {}).get(key))
            if v is not None:
                vals.append((nm, v))
        vals.sort(key=lambda t: (-t[1], t[0]))
        total = len(vals)
        for nm, m in members.items():
            v = ((m.get("metrics") or {}).get(key))
            rk = m.setdefault("ranks", {})
            if v is None:
                rk[key] = None
                continue
            rank = 1 + sum(1 for _, other in vals if other > v)
            rk[key] = {"rank": rank, "total": total}
    return members


def lobby_json(blue_slots, red_slots, members, spectator_slots=None):
    """🎨 [아리 요청 7] 대기실 인원 리스트 — 팀 구분 없이 한 줄, 내부티어 순서(동률은 팀·자리 순)."""
    # [v84.43.06b FixCode-0107] members 조회도 단일 매칭 키 기준(공백·태그 차이 흡수)
    _midx = {}
    for _k, _v in (members or {}).items():
        if isinstance(_v, dict):
            _midx.setdefault(match_key(_v.get("puuid"), _v.get("name") or _k), _v)
            _midx.setdefault(match_key("", _k), _v)
    def _member_of(slot):
        return (_midx.get(slot.get("matchKey") or "")
                or _midx.get(match_key("", slot.get("name"))) or {})
    out = []
    for side, slots in (("blue", blue_slots), ("red", red_slots)):
        for i, slot in enumerate(slots or []):
            if not isinstance(slot, dict) or slot.get("empty"):
                continue
            m = _member_of(slot)
            _main = {"MID": "MIDDLE", "ADC": "BOTTOM", "SUPPORT": "UTILITY"}.get(
                str(m.get("mainPos") or slot.get("pos") or "NONE").upper(),
                str(m.get("mainPos") or slot.get("pos") or "NONE").upper())
            _subs = normalize_sub_pos_list(
                m.get("subPosList") or ([m.get("subPos")] if m.get("subPos") else []), _main)
            out.append({
                "name": m.get("name") or _s(slot.get("name"), 60),
                "matchKey": slot.get("matchKey") or match_key(m.get("puuid"), m.get("name") or slot.get("name")),
                "side": side, "idx": i,
                "pos": m.get("pos") or slot.get("pos") or "NONE",
                "posKey": slot.get("posKey") or "NONE",
                "posLabel": m.get("posLabel") or slot.get("posLabel") or "",
                "internalTier": m.get("internalTier") or "",
                # [v84.41.21b FixCode-0052] rank 결측 시 티어 문자열에서 복원
                "internalRank": (m.get("internalRank") if isinstance(m.get("internalRank"), (int, float))
                                 else INTERNAL_TIER_RANK.get(str(m.get("internalTier") or "").strip(), 99)),
                "mainPos": _main,
                "mainPosLabel": m.get("mainPosLabel") or slot.get("posLabel") or "",
                "subPos": _subs[0] if _subs else "NONE",
                "subPosLabel": "전라인" if _subs == ["ALL"] else (m.get("subPosLabel") or ""),
                "subPosList": _subs,
                "tier": m.get("tier") or slot.get("tier") or "UNRANKED",
                "tierLabel": m.get("tierLabel") or slot.get("tierLabel") or "",
                "tierRank": LOL_TIER_RANK.get(
                    str(m.get("tier") or slot.get("tier") or "UNRANKED").upper(), -1),
                "lp": int(_num(m.get("lp", slot.get("lp", 0)), 0)),
                "records": m.get("records") or slot.get("records") or "",
                "games": int(_num(m.get("games", slot.get("games", 0)), 0)),
            })
    # [v84.42.36b FixCode-0095] 관전자 행 — 카드 미표기, 인원 리스트 맨 밑(티어 무관)·회색, 최대 4명, 관전끼리 티어 높은 순
    for i, slot in enumerate(list(spectator_slots or [])[:4]):
        if not isinstance(slot, dict) or slot.get("empty"):
            continue
        m = _member_of(slot)
        # [v84.45.05b FixCode-0123] 관전자도 주/부포지션 표기 (pos NONE·spectator 유지)
        _main = {"MID": "MIDDLE", "ADC": "BOTTOM", "SUPPORT": "UTILITY"}.get(
            str(m.get("mainPos") or "NONE").upper(), str(m.get("mainPos") or "NONE").upper())
        _subs = normalize_sub_pos_list(
            m.get("subPosList") or ([m.get("subPos")] if m.get("subPos") else []), _main)
        out.append({
            "name": m.get("name") or _s(slot.get("name"), 60),
            "matchKey": slot.get("matchKey") or match_key(m.get("puuid"), m.get("name") or slot.get("name")),
            "side": "spec", "idx": i,
            "spectator": True,
            "pos": "NONE", "posKey": "NONE", "posLabel": "",
            "internalTier": m.get("internalTier") or slot.get("itier") or "",
            "internalRank": (m.get("internalRank") if isinstance(m.get("internalRank"), (int, float))
                             else INTERNAL_TIER_RANK.get(str(m.get("internalTier") or slot.get("itier") or "").strip(), 99)),
            "mainPos": _main, "mainPosLabel": m.get("mainPosLabel") or "",
            "subPos": _subs[0] if _subs else "NONE",
            "subPosLabel": "전라인" if _subs == ["ALL"] else (m.get("subPosLabel") or ""),
            "subPosList": _subs,
            "tier": m.get("tier") or slot.get("tier") or "UNRANKED",
            "tierLabel": m.get("tierLabel") or slot.get("tierLabel") or "",
            "tierRank": LOL_TIER_RANK.get(str(m.get("tier") or slot.get("tier") or "UNRANKED").upper(), -1),
            "lp": int(_num(m.get("lp", slot.get("lp", 0)), 0)),
            "records": m.get("records") or "", "games": int(_num(m.get("games", 0), 0)),
        })
    out.sort(key=lambda r: (1 if r.get("spectator") else 0, r.get("internalRank", 99),
                            0 if r.get("side") == "blue" else 1, r.get("idx", 0)))
    return out


def radar6_json(members):
    """🎨 [아리 요청 129] 6지표 육각형 레이더 — 팀별 지표 평균(값이 있는 사람만). 없는 지표는 None."""
    members = members if isinstance(members, dict) else {}
    out = {"labels": [MEMBER_METRIC_LABELS[k][0] for k in MEMBER_METRIC_KEYS],
           "keys": list(MEMBER_METRIC_KEYS), "blue": {}, "red": {}, "has": False}
    for side in ("blue", "red"):
        for k in MEMBER_METRIC_KEYS:
            vals = [m["metrics"][k] for m in members.values()
                    if m.get("side") == side and isinstance(m.get("metrics"), dict)
                    and m["metrics"].get(k) is not None]
            out[side][k] = round(sum(vals) / len(vals), 2) if vals else None
            if vals:
                out["has"] = True
    return out


# ── 👻 고스트밴픽왕 (스해분PRO · id 163) ─────────────────────────────
# [15차 id 230] 고스트 카드 문구의 '내 …' → '나의 …' — 내전·안내처럼 붙은 말은 그대로 둔다.
_NA_WORD = re.compile(r"(^|[\s(])내 (?=\S)")


def _na_word(s):
    return _NA_WORD.sub(lambda m: m.group(1) + "나의 ", str(s or ""))


def ghost_json(ghost, pro=None):
    """고스트밴픽왕 탭 데이터 — 오른쪽 패널 부착형 카드.
       밴/픽 탭 · 최대 10개 카드(이름·맥락·확신도·이유 태그 · pos/target) · 노밴 줄.
       데이터가 없으면 ready=False 안내만 보여 준다.
       👻 [v84.41 긴급 핫픽스] pro: 스냅샷의 스해분PRO 권한(app.pro)을 그대로 받는다 —
          넘기지 않으면 payload 의 pro(없으면 False)로 판단한다(데이터 없을 때 True 로 지어내지 않는다)."""
    g = ghost if isinstance(ghost, dict) else {}
    _pro = bool(pro) if pro is not None else bool(g.get("pro", False))
    ready = bool(g.get("ready", bool(g.get("bans") or g.get("picks"))))
    _bf = g.get("briefing") if isinstance(g.get("briefing"), dict) else {}
    # 🎙 [회의 id 212] 타이머 판정은 백엔드 단일 출처 — isInGame/source/startedAt 을 그대로 통과시킨다
    _briefing = {"isInGame": bool(_bf.get("isInGame")),
                 "source": _s(_bf.get("source"), 10) if _bf.get("source") in ("live", "demo") else "",
                 "startedAt": _num(_bf.get("startedAt"), 0),
                 "gameTime": _num(_bf.get("gameTime"), 0) if _bf.get("gameTime") is not None else None,
                 "gameTimeAt": _num(_bf.get("gameTimeAt"), 0),
                 # 🛡 [2026-12-22] False = 비커스텀(솔랭·일반 등) 인게임 — 화면이 브리핑 탭·타이머를 숨긴다
                 "validGame": bool(_bf.get("validGame", True)),
                 # [v84.40.11b FixCode-0028] 처치 확정 타이머(용·바론) — spawn None=타입 미상
                 "dynTimers": [{"cat": _s(d.get("cat"), 10), "label": _s(d.get("label"), 10),
                                "spawn": (_num(d.get("spawn"), 0) if d.get("spawn") is not None else None),
                                "killAt": _num(d.get("killAt"), 0),
                                "unknown": bool(d.get("unknown"))}
                               for d in (_bf.get("dynTimers") or [])[:4] if isinstance(d, dict)]}
    if not ready:
        return {"ready": False, "pro": _pro, "title": "고스트밴픽왕",
                "briefing": _briefing,
                "note": _s(g.get("note") or "밴픽 화면에서 상대 5명이 확정되면 추천이 표시됩니다.", 140)}
    def _card(c, rank):
        if not isinstance(c, dict): return None
        tags = []
        for t in (c.get("tags") or [])[:5]:
            if isinstance(t, dict):
                tags.append({"t": _s(_na_word(t.get("t") or t.get("text") or ""), 60),
                             "k": _s(t.get("k") or t.get("kind") or "sig", 10)})
            elif t:
                tags.append({"t": _s(_na_word(t), 60), "k": "sig"})
        return {
            "rank": int(_num(c.get("rank", rank), rank)),
            "champ": _s(c.get("champ"), 30), "eng": _s(c.get("eng"), 30), "icon": _s(c.get("icon"), 200),
            "context": _s(_na_word(c.get("context")), 80),
            "confidence": _s(c.get("confidence") or "하", 4),
            "tags": [t for t in tags if t["t"]],
            "pos": _s(c.get("pos") or c.get("position") or "", 12).upper(),
            "target": _s(c.get("target") or c.get("vs") or c.get("enemy") or "", 60),
            # [v84.45.37b FixCode-0155] 기여 상대·포지션 복수 매칭 (멤버/포지션 필터)
            "targets": [_s(x, 60) for x in (c.get("targets") or [])[:5] if _s(x, 60)],
            "positions": [_s(x, 12).upper() for x in (c.get("positions") or [])[:5] if _s(x, 12)],
        }
    # [11차 id 195-4] 포지션별·적팀 멤버별 필터에서도 5개 이상 남도록 60개까지 넘긴다(전체 탭은 화면에서 10개)
    bans = [x for x in (_card(c, i + 1) for i, c in enumerate((g.get("bans") or [])[:60])) if x]
    picks = [x for x in (_card(c, i + 1) for i, c in enumerate((g.get("picks") or [])[:60])) if x]
    nb = g.get("noban") if isinstance(g.get("noban"), dict) else None
    enemies = []
    for e in (g.get("enemies") or [])[:5]:
        if isinstance(e, dict) and e.get("name"):
            enemies.append({"name": _s(e.get("name"), 60), "pos": _s(e.get("pos"), 12).upper(),
                            "posLabel": _s(e.get("posLabel"), 12)})
    out = {
        "ready": True, "pro": _pro, "title": _s(g.get("title") or "고스트밴픽왕", 20),
        "meta": _s(g.get("meta"), 80), "mode": "pick" if _s(g.get("mode"), 8) == "pick" else "ban",
        "remainingBans": g.get("remainingBans"),
        "objective": {
            "ban": _s(_na_word(((g.get("objective") or {}).get("ban") if isinstance(g.get("objective"), dict) else "")), 120),
            "pick": _s(_na_word(((g.get("objective") or {}).get("pick") if isinstance(g.get("objective"), dict) else "")), 120),
        },
        "logId": _s(g.get("logId"), 16), "samples": g.get("samples"),
        "bans": bans, "picks": picks, "enemies": enemies,
        "noban": ({"champ": _s(nb.get("champ"), 30), "eng": _s(nb.get("eng"), 30),
                   "icon": _s(nb.get("icon"), 200), "why": _s(_na_word(nb.get("why")), 60)} if nb and nb.get("champ") else None),
        "backtest": (g.get("backtest") if isinstance(g.get("backtest"), dict) else None),
        "briefing": _briefing,
    }
    return out


def build_snapshot(gui, cfg=None, version="", palette=None, kor_to_eng=None,
                   ddragon="", power_fn=None, user="", mode="web", lock_champ=None,
                   now=None, member_detail=None, champ_icon_base=None, ghost=None, pro=None,
                   tier_fn=None):
    """코어 상태 → 웹 스냅샷. gui 는 gui_data 의 얕은 사본(dict)을 넘겨받는다(락 밖에서 만든다)."""
    gui = gui if isinstance(gui, dict) else {}
    cfg = cfg or {}
    pos_view = bool(cfg.get("web_pos_view", cfg.get("pos_view_default", True)))
    # 👻 [14차 id 213-3] 스해분PRO(고스트밴픽왕) 권한 — 넘어오지 않으면 구독 토큰 유무로 판단한다
    if pro is None:
        try:
            pro = bool(str(cfg.get("coach_token") or "").strip())
        except Exception:
            pro = False
    kw = dict(kor_to_eng=kor_to_eng, ddragon=ddragon, power_fn=power_fn, icon_base=champ_icon_base,
              tier_fn=tier_fn)
    _ahri_lobby = str(cfg.get("display_preset") or "").lower() == "ahri"   # [v84.38.11b id 169]
    status = _s(gui.get("status") or "", 120)
    phase = _phase_of(status)
    # [v84.42.12b FixCode-0069] 밴픽창에서는 아리 프리셋도 포지션 순 정렬
    _champ_select = phase in ("CHAMPSELECT", "INGAME")  # [FixCode-0126] 인게임에서도 밴픽창과 같은 포지션 순 정렬 유지
    blue = team_json("blue", gui.get("blue"), pos_view=pos_view, ahri_lobby=_ahri_lobby,
                     champ_select=_champ_select, lock_champ=lock_champ, **kw)
    red = team_json("red", gui.get("red"), pos_view=pos_view, ahri_lobby=_ahri_lobby,
                    champ_select=_champ_select, lock_champ=lock_champ, **kw)

    syn = {}
    for key, title, icon, tone, pill in SYNERGY_CARDS:
        raw = {"good": gui.get("pos_synergy"), "bad": gui.get("neg_synergy"),
               "nemesis": gui.get("nemesis_synergy")}.get(key)
        syn[key] = synergy_card(raw, title, icon, tone, pill)

    try:
        bwr = int(_clamp(_num(gui.get("blue_win_rate", 50), 50), 0, 100))
    except Exception:
        bwr = 50
    try:
        rwr = int(_clamp(_num(gui.get("red_win_rate", 100 - bwr), 100 - bwr), 0, 100))
    except Exception:
        rwr = 100 - bwr

    members = {}
    detail_map = member_detail if isinstance(member_detail, dict) else {}
    for _side, _slots in (("blue", blue), ("red", red)):
        for _slot in _slots:
            if _slot.get("empty"):
                continue
            _nm = _slot.get("name") or ""
            members[_nm] = member_json(_slot, detail_map.get(_nm))
    # [v84.42.36b FixCode-0095] 관전자 슬롯(카드 미표기) — 멤버 상세·인원 리스트 전용
    _spec_slots = []
    for _row in list(gui.get("spectators") or [])[:4]:
        _slot = slot_json(_row, "spec", pos_view=pos_view, ahri_lobby=_ahri_lobby, **kw)
        if not _slot.get("empty"):
            _spec_slots.append(_slot)
            members.setdefault(_slot.get("name") or "", member_json(_slot, detail_map.get(_slot.get("name"))))
    assign_member_ranks(members)
    lobby = lobby_json(blue, red, members, _spec_slots)
    radar6 = radar6_json(members)

    brief = _s(gui.get("draft_advice") or "", 4000)
    ts = _num(gui.get("draft_advice_ts", 0), 0)
    # 🖼 [2026-12-17 아리 요청] 밴 추천 챔피언 초상화 — 블루팀 추천은 레드팀 챔프, 레드팀 추천은 블루팀 챔프 기준
    blue_ban_list = ban_list(gui.get("blue_ban_advice_list"), red, kor_to_eng=kor_to_eng, ddragon=ddragon,
                             icon_base=champ_icon_base)
    red_ban_list = ban_list(gui.get("red_ban_advice_list"), blue, kor_to_eng=kor_to_eng, ddragon=ddragon,
                            icon_base=champ_icon_base)
    achievements = []
    for a in list(gui.get("achievements") or [])[:6]:
        if isinstance(a, dict):
            achievements.append({"text": _s(a.get("text") or a.get("label") or a, 120),
                                 "tone": _s(a.get("tone") or "gold", 12)})
        elif a:
            achievements.append({"text": _s(a, 120), "tone": "gold"})

    snap = {
        "v": SNAPSHOT_VERSION,
        "now": round(_num(now if now is not None else time.time(), 0), 3),
        "app": {
            "version": _s(version, 20),
            "title": "스쿼드해체분석기",
            "user": _s(user, 60),
            "status": status,
            "phase": phase,
            # [v84.45.12b FixCode-0130] 현재 밴/픽 차례('ban'/'pick'/'') — 프론트 자동 전환용
            "draftTurn": (gui.get("ghost_turn") if gui.get("ghost_turn") in ("ban", "pick") else ""),
            "bans": _s(gui.get("bans") or "", 80),
            "queue": _s(gui.get("queue") or "", 80),
            "mode": "web" if mode == "web" else "low",
            # 👻 [14차 id 213-3] 스해분PRO(고스트밴픽왕) 권한 — 있으면 오른쪽 패널 첫 탭이 고스트밴픽왕
            "pro": bool(pro),
        },
        "teams": {
            "blue": {"label": "BLUE TEAM", "ban": _ban_label(gui.get("blue_ban_advice_list")),
                     "banList": blue_ban_list,
                     "winRate": bwr, "slots": blue},
            "red": {"label": "RED TEAM", "ban": _ban_label(gui.get("red_ban_advice_list")),
                    "banList": red_ban_list,
                    "winRate": rwr, "slots": red},
        },
        "synergy": syn,
        "radar": radar_json(blue, red),
        "members": members,
        "lobby": lobby,
        "radar6": radar6,
        "ghost": ghost_json(ghost, pro=bool(pro)),
        "briefing": {"text": brief, "ts": ts, "idle": WAITING_SUB},
        "achievements": achievements,
        "settings": settings_json(cfg, mode),
        "theme": theme_json(palette, cfg),
    }
    return json_safe(snap)


def dumps(snap):
    """브리지 응답용 — pywebview 는 dict 를 그대로 JS 로 넘기지만, 값 검증 겸 쓴다."""
    return json.dumps(snap, ensure_ascii=False, separators=(",", ":"))
