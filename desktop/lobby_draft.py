# -*- coding: utf-8 -*-
"""🎲 내전 진행(팀뽑) 자동화 — 로비 채팅만으로 가위바위보 팀장 선정부터 1-2-2-2-1 지목 종료까지.

[2026-11-27 사장님 지시]
  "내전진행 버튼을 추가해서 팀뽑진행부터 팀뽑종료까지 진행을 자동화… 각 유저에게 번호를 부여해서
   번호로 고르거나 하는 부가기능" / "각팀장제외한 8인의 유저중에 1명을 우선적으로 내팀으로 데려오고,
   그 다음 후인 팀장이 2명, 선인 팀장이 2명 … 마지막 남은 1인을 선의 팀으로 자동 배정"

두 층으로 나뉜다.
  · DraftEngine  — 순수 로직. 네트워크·Tk 없이 names/send/now 만 주입하면 그대로 돌아간다.
                   → tests/lobby_draft_test.py 가 가짜 로비로 전체 흐름을 끝까지 검증한다.
  · LcuClient / DraftRunner — 실제 롤 클라이언트(LCU) 로비·채팅 연결과 1.2초 폴링.
                   squad_analyzer.py 상단 '내전진행' 버튼이 띄운다.

진행 순서
  ⓪ (2026-11-27 추가 지시) 방에 11~12명이 있는 경우가 있다 — 관전 슬롯(customSpectators)을 먼저 관전자로
     표시하고, 참가자가 정확히 10명이 아니면 호스트가 관전자를 체크/해제하는 선택 창으로 10명을 확정한다.
  ① 로비 채팅에 '3' '2' '1' '가위바위보!' 를 한 줄씩 → 먼저 낸 2명이 팀장 (무승부면 그 둘만 재대결)
     [2026-11-29 사장님 지시] "카운트다운이 3 엔터 2 엔터 1 엔터 이렇게해야할거같고" — 한 줄에 몰아 보내지 않고
     약 1초 간격으로 나눠 보낸다(tick 이 큐에서 꺼내 보내므로 폴링 스레드는 멈추지 않는다).
  ② 승자가 '선'/'후' 선택 → 선 팀장이 '블루'/'레드' 선택(진영 선택권)
  ③ 팀장 둘을 뺀 나머지에게 1..N 번호를 붙여 공지
  ④ 선1 → 후2 → 선2 → 후2 … 남은 1명은 선 팀 자동 배정 (사장님 규칙 그대로)
      · 매 차례 남은 후보 줄에 '★[빈 포지션 정글 · 전투력 1위]' 처럼 추천 사유를 붙인다
        (전투력 = 내부티어 + 내전 승률, 이미 분석기가 들고 있는 클랜 인덱스만 사용. 데이터 없는 사람은 추천 없음)
  ⑤ 최종 🔵 블루 / 🔴 레드 명단 확정 공지

[2026-12-11 사장님 지시] 늦는 1명 — 참가자 선택 창에서 닉네임을 넣어 더미 자리를 채우고 9명이 먼저 팀뽑한다.
  더미는 지목 후보로만(채팅을 못 치니 팀장 불가). 러너가 로비 명단을 3초마다 보고, 같은 닉이 들어오면 그대로,
  다른 닉이 1명 들어오면(남은 더미 1명일 때) 그 사람으로 바꾼다. 팀뽑이 먼저 끝나도 그 사람이
  들어올 때까지(최대 15분) 이름을 맞춘다(#내전기록은 진행자가 [기록 올리기]로 올린다 · 2026-12-13). 10명이 다 차 있으면 이전과 똑같이 돈다.

[2026-11-29 제보] "가위바위보 채팅쳐도 인식을 못하네?" — 내전진행을 누른 호스트 본인의 채팅을
  발신자 이름만 보고 전부 버리던 버그. 지금은 봇이 실제로 보낸 안내문(에코)만 걸러 내고,
  호스트가 직접 친 'ㅉㅉㅉㅉ' · '선' · '블루' · '3' 은 그대로 엔진에 먹인다.
  LCU 채팅 발신자도 fromId/fromPid/fromSummonerId/fromSummonerName + '@' 접미사까지 대조한다.
"""
import hashlib
import os
import re
import threading
import time

# ─────────────────────────── 채팅 문구 해석 ───────────────────────────
#   롤 채팅은 사람마다 표기가 제각각이다 — '가위!' '묵' '✌️' '3번' '맛장유' 를 전부 받아 준다.
_VS16 = "\ufe0f\ufe0e"                                     # 이모지 변형 선택자(없애야 '✌️'=='✌')
_PUNCT = ".,!?~…·、。\"'`“”‘’《》「」『』()[]{}<>*^"
_SEP_RE = re.compile(r"[ \t\r\n\u00a0,/&+·、|;]+")


def norm_text(s):
    """비교용 문구 — 이모지 변형선택자·공백·문장부호를 없애고 소문자로."""
    t = str(s or "")
    for ch in _VS16:
        t = t.replace(ch, "")
    t = "".join(ch for ch in t if ch not in _PUNCT)
    return "".join(t.split()).lower()


def split_tokens(s):
    """한 줄을 토큰들로 — '3, 5' / '3 5' / '3/5' / '3·5' → ['3','5']."""
    t = str(s or "")
    for ch in _VS16:
        t = t.replace(ch, "")
    out = []
    for raw in _SEP_RE.split(t):
        tok = "".join(ch for ch in raw if ch not in _PUNCT)
        if tok:
            out.append(tok.lower())
    return out


def _single(s):
    """구분자가 없이 한 덩어리일 때만 그 토큰 — '선/후' 같은 문장은 선택이 아니다."""
    toks = split_tokens(s)
    return toks[0] if len(toks) == 1 else None


# ── 가위바위보 ──
RPS_HANDS = ("가위", "바위", "보")
RPS_BEATS = {"가위": "보", "바위": "가위", "보": "바위"}      # key 가 value 를 이긴다
_RPS_TOKENS = {
    "가위": "가위", "찌": "가위", "✌": "가위", "scissors": "가위", "sci": "가위",
    "ㅉ": "가위",                                              # ㅉㅉㅉㅉ = 찌찌찌찌 = 가위
    "ㅈ": "가위",                                              # [2026-12-07 Da capo 'ㅈㅈㅈ'] Shift 없이 친 ㅉ — ㅂ(=ㅃ)과 같은 이치
    "바위": "바위", "묵": "바위", "주먹": "바위", "✊": "바위", "rock": "바위",
    "ㅁ": "바위",                                              # ㅁㅁㅁㅁ = 묵묵묵묵 = 바위
    "보": "보", "빠": "보", "보자기": "보", "손바닥": "보", "✋": "보", "paper": "보",
    "ㅂ": "보", "ㅃ": "보",                                    # ㅂㅂㅂ · ㅃㅃㅃㅃ = 빠빠빠 = 보
    # [2026-12-14 사장님 지시] 한/영 전환 안 된 채 친 초성 — 같은 자판 자리: ㅈ/ㅉ=w · ㅁ=a · ㅂ/ㅃ=q
    #   'wwww' · 'aaaa' · 'qqqq' (대문자도 split_tokens 가 소문자로). 다른 글자와 섞이면 손이 아니다.
    "w": "가위", "a": "바위", "q": "보",
}
# 긴 표기부터 맞춰 본다('보자기' 를 '보'+'자기' 로 쪼개지 않게).
_RPS_UNITS = sorted(_RPS_TOKENS.items(), key=lambda kv: (-len(kv[0]), kv[0]))


def _rps_repeat(tok):
    """같은 손을 이어 친 한 덩어리 → 손. 'ㅉㅉㅉㅉ' · '찌찌찌' · '보보보' · '가위가위' 를 읽는다.

    서로 다른 손이 섞인 덩어리('가위바위보' · '찌묵' · 'ㅉㅁ')는 어느 손인지 알 수 없어 None.
    """
    hand, pos, n = "", 0, 0
    while pos < len(tok):
        for unit, h in _RPS_UNITS:
            if tok.startswith(unit, pos):
                if hand and h != hand:
                    return None
                hand, pos, n = h, pos + len(unit), n + 1
                break
        else:
            return None                                  # 손 표기가 아닌 글자가 섞임
    return hand if n else None


def parse_rps(body):
    """'가위'/'바위'/'보' 한 손만 인정 — '가위바위보!' 같은 카운트 문장은 손이 아니다.

    2026-11-29 사장님 제보 "ㅉㅉㅉㅉ, ㅁㅁㅁㅁ 해도 인식을 못하네?" —
    초성(ㅉ=찌=가위, ㅁ=묵=바위, ㅂ/ㅃ=빠=보)과 같은 손의 반복 입력도 한 손으로 읽는다.
    다른 손이 섞이면(예: '찌묵', 'ㅉㅁ') 종전처럼 거른다.
    """
    hands = set()
    for tok in split_tokens(body):
        h = _rps_repeat(tok)
        if not h:
            return None
        hands.add(h)
    return hands.pop() if len(hands) == 1 else None


def rps_result(a, b):
    """a 기준 승패 — 1:a 승, -1:b 승, 0:무승부(또는 잘못된 손)."""
    if a not in RPS_BEATS or b not in RPS_BEATS or a == b:
        return 0
    return 1 if RPS_BEATS[a] == b else -1


# ── 선/후 ──
_SIDE_TOKENS = {
    "선": "선", "선픽": "선", "선뽑": "선", "선팀": "선", "먼저": "선", "first": "선",
    "후": "후", "후픽": "후", "후뽑": "후", "후팀": "후", "나중": "후", "second": "후",
}


def parse_side(body):
    tok = _single(body)
    return _SIDE_TOKENS.get(tok) if tok else None


# ── 진영 ──
_COLOR_TOKENS = {
    "블루": "블루", "블": "블루", "블루팀": "블루", "1팀": "블루", "1": "블루",
    "blue": "블루", "b": "블루", "파랑": "블루", "파": "블루",
    "레드": "레드", "레": "레드", "레드팀": "레드", "2팀": "레드", "2": "레드",
    "red": "레드", "r": "레드", "빨강": "레드", "빨": "레드",
}


def parse_color(body):
    tok = _single(body)
    return _COLOR_TOKENS.get(tok) if tok else None


def other_color(color):
    return "레드" if color == "블루" else "블루"


# ── 번호 ──
_NUM_RE = re.compile(r"^#?0*(\d{1,2})(?:번|번째)?$")


def as_number(token):
    """'3' · '3번' · '3.' · '#3' · '03' → 3. 아니면 None."""
    m = _NUM_RE.match(norm_text(token))
    return int(m.group(1)) if m else None


# ── 이름(줄임말) ──
def name_key(s):
    """이름 비교 키 — 공백·태그(#KR1)·대소문자 무시."""
    t = str(s or "").strip()
    if "#" in t:
        t = t.split("#")[0]
    return "".join(t.split()).lower()


def tight_name(s):
    """표시용 닉 — 태그 떼고 띄어쓰기 전부 제거('맛동산장인  유미' → '맛동산장인유미'). 2026-12-07 사장님 지시."""
    t = str(s or "").strip()
    if "#" in t:
        t = t.split("#")[0]
    return "".join(t.split())


_TEAM_NO_RE = re.compile(r"^\s*([1-9])\s*팀(?![가-힣])")


GAME_MODES = ("형탐", "동탐", "조율")   # 🎯 [2026-12-11 사장님 지시] 판 머리 게임 방식 — 내전진행 창 버튼으로 고른다


def team_no_of(body):
    """'2팀 23:14 ㅎㅌ' 같은 줄 → '2'. 아니면 ''."""
    m = _TEAM_NO_RE.match(str(body or ""))
    return m.group(1) if m else ""


def is_subsequence(needle, hay):
    """글자 순서가 유지되면 True — '맛장유' ⊂ '맛동산장인유미'."""
    it = iter(hay)
    return all(ch in it for ch in needle)


def match_names(token, names):
    """토큰 → (단계, [후보 인덱스]). 단계는 정확 → 접두 → 부분 → 글자순서 순으로 가장 강한 것만."""
    tk = name_key(token)
    if not tk:
        return None, []
    keys = [name_key(n) for n in names]
    tests = (
        ("exact", lambda k: k == tk),
        ("prefix", lambda k: k.startswith(tk)),
        ("sub", lambda k: tk in k),
        ("seq", lambda k: is_subsequence(tk, k)),
    )
    for tier, test in tests:
        hits = [i for i, k in enumerate(keys) if k and test(k)]
        if hits:
            return tier, hits
    return None, []


def expand_digit_run(token, roster_len):
    """[2026-12-10 사장님 지시] '15' 처럼 붙여 친 번호 → ['1','5'].

    번호 범위(1~roster_len)를 넘는 두 자리 이상 숫자이고, 각 자리가 모두 1~roster_len 안의
    서로 다른 번호일 때만 나눈다. 아니면 [token] 그대로('10' · '11' · '19'(9명 미만) 은 안 나눈다).
    """
    num = as_number(token)
    if num is None or 1 <= num <= roster_len:
        return [token]
    digits = re.sub(r"\D", "", norm_text(token))
    if len(digits) < 2 or len(set(digits)) != len(digits):
        return [token]
    if all(1 <= int(d) <= roster_len for d in digits):
        return list(digits)
    return [token]


def resolve_pick(token, roster, taken):
    """토큰 하나 → 로스터 번호.

    roster: [(번호, 이름)] 번호 순 · taken: 이미 뽑힌 번호 집합
    반환 kind — pick(확정) / taken(이미 뽑힘) / range(번호 범위 밖) / ambiguous(후보 여럿) / none(잡담)
    """
    tk = norm_text(token)
    if not tk:
        return {"kind": "none"}
    num = as_number(tk)
    if num is not None:
        if not (1 <= num <= len(roster)):
            return {"kind": "range", "num": num}
        if num in taken:
            return {"kind": "taken", "num": num}
        return {"kind": "pick", "num": num, "by": "number"}
    tier, idxs = match_names(tk, [nm for _n, nm in roster])
    if tier is None:
        return {"kind": "none"}
    nums = [roster[i][0] for i in idxs]
    alive = [n for n in nums if n not in taken]
    if len(nums) > 1 and len(alive) != 1:            # 2명 이상 겹치면 확정하지 않는다
        return {"kind": "ambiguous", "nums": nums, "tier": tier}
    num = alive[0] if len(nums) > 1 else nums[0]     # 이미 뽑힌 사람을 빼면 1명만 남는 경우도 확정
    if num in taken:
        return {"kind": "taken", "num": num}
    return {"kind": "pick", "num": num, "by": tier}


TARGET_PLAYERS = 10                                  # 내전 5:5 — 참가 확정 인원

# ── 페이즈별 추천 (2026-11-27 사장님 추가 지시) ──
#   "팀뽑할 때 너뽑고나뽑고 하는 각 페이즈마다 그 페이즈에 가장 강한 유저를 추천 …
#    1.맛동산장인 유미 (추천) 이런 느낌? 더 고급스럽게"
#   전투력(내부티어+내전 승률) + 이번 차례 팀의 빈 포지션 보너스로 줄을 세우고,
#   후보 목록에 '★[빈 포지션 정글 · 전투력 1위]'처럼 사유를 짧게 붙인다. 데이터 없는 외부인은 추천하지 않는다.
POS_ORDER = ("탑", "정글", "미드", "원딜", "서폿")
POS_BONUS = 0.45                                     # 빈 포지션을 채우는 후보 가산(전투력 1 = 예상승률 4%p)
_POS_ALIASES = {
    "탑": "탑", "top": "탑", "정글": "정글", "jungle": "정글", "jg": "정글",
    "미드": "미드", "mid": "미드", "middle": "미드", "원딜": "원딜", "adc": "원딜",
    "bottom": "원딜", "bot": "원딜", "서폿": "서폿", "서포터": "서폿", "support": "서폿",
    "utility": "서폿", "sup": "서폿",
}


def norm_pos(p):
    """'TOP'·'MIDDLE'·'BOTTOM'·'UTILITY' 까지 탑/정글/미드/원딜/서폿 로 맞춘다."""
    t = str(p or "\u0000").strip()
    return _POS_ALIASES.get(t, _POS_ALIASES.get(t.lower(), "")) if t != "\u0000" else ""


def _stat_of(stats, name):
    if not stats:
        return None
    return stats.get(name) or stats.get(name_key(name))


def recommend_picks(candidates, stats, filled_positions=(), limit=2):
    """이번 차례 팀 기준 추천 — candidates=[(번호, 이름)], stats={이름: {'power','pos','tier','games','wr'}}.

    반환: [(번호, '빈 포지션 정글 · 전투력 1위')] — 데이터가 있는 후보 중 상위 limit 명.
    """
    filled = [norm_pos(p) for p in (filled_positions or []) if norm_pos(p)]
    empty = [p for p in POS_ORDER if p not in filled]
    have = [(num, nm, st) for num, nm in (candidates or []) if (st := _stat_of(stats, nm))]
    if not have:
        return []
    ranked = sorted(have, key=lambda x: (-float(x[2].get("power") or 0), -int(x[2].get("games") or 0)))
    power_rank = {num: i + 1 for i, (num, _nm, _st) in enumerate(ranked)}
    scored = []
    for num, nm, st in have:
        pw = float(st.get("power") or 0)
        pos = norm_pos(st.get("pos"))
        fill = pos if (pos and pos in empty) else ""
        scored.append((pw + (POS_BONUS if fill else 0.0), pw, int(st.get("games") or 0), num, nm, st, fill))
    scored.sort(key=lambda x: (-x[0], -x[1], -x[2], x[3]))
    out = []
    for _score, pw, games, num, _nm, st, fill in scored[:max(1, int(limit or 1))]:
        bits = []
        if fill:
            bits.append("빈 포지션 " + fill)
        r = power_rank.get(num)
        if r == 1:
            bits.append("전투력 1위")
        elif r == 2:
            bits.append("전투력 2위")
        wr = float(st.get("wr") or 0)
        if not bits and games >= 10 and wr >= 0.6:
            bits.append(f"내전 승률 {int(round(wr * 100))}%")
        if not bits:
            t = str(st.get("tier") or "")
            bits.append(("티어 " + t) if t else f"전투력 {pw:.1f}")
        out.append((num, " · ".join(bits)))
    return out


# ── 늦는 인원 더미 (2026-12-11 사장님 지시) ──
#   "1명이 어떠한 이유로 방에 접속이 늦어져서 … 9명이서 미리 팀뽑기를 진행하고있기위해서 10명 미만인상태에서
#    수동으로 닉네임을 입력해서 더미인원을 추가해서 미리 팀뽑을 진행할수있도록"
#   참가자 선택 창에서 닉네임을 넣어 빈자리를 채운다. 더미는 채팅을 못 치므로 팀장(가위바위보)이 될 수 없고,
#   지목 후보로만 나온다. 그 사람이 방에 들어오면 러너가 로비 명단을 보고 자동으로 맞물린다
#   (같은 닉이면 그대로, 다른 닉이 1명 들어왔고 남은 더미가 1명이면 그 사람으로 바꾼다).
DUMMY_TAG = "(늦음)"                                   # 로비 채팅 '남은인원' 칸에서만 붙는 표시 — 최종 판·기록엔 안 붙는다
DUMMY_WAIT_AFTER_DONE = 15 * 60                      # 팀뽑이 끝났는데 아직 안 온 더미가 있으면 이만큼 기다리며 이름을 맞춘다(#내전기록은 진행자가 버튼으로 올린다)


def match_dummy(typed, known):
    """수동 입력한 닉 → 클랜 기록 이름과 맞춰 본다.

    반환 {'name': 쓸 이름, 'status': 'exact'|'partial'|'ambiguous'|'none'|'empty', 'cands': [후보]}
      · exact     — 공백·대소문자·태그를 빼면 똑같은 클랜원이 있다 → 그 표기로
      · partial   — 앞부분·일부가 딱 한 명과 겹친다(예: '맛동산' → '맛동산장인유미') → 그 사람으로
                    (글자순서 줄임말 '맛장유' 처럼 느슨한 것은 확정하지 않고 후보로만 보여 준다)
      · ambiguous — 여러 명이 걸린다 → 입력 그대로 두고 후보를 보여 준다
      · none      — 기록 없음 → 입력 그대로(외부인·새 클랜원)
    """
    raw = " ".join(str(typed or "").split()).strip()
    if "#" in raw:
        raw = raw.split("#")[0].strip()
    if not raw:
        return {"name": "", "status": "empty", "cands": []}
    uniq, seen = [], set()
    for n in known or []:
        n = str(n or "").strip()
        k = name_key(n)
        if k and k not in seen:
            seen.add(k)
            uniq.append(n)
    tier, idxs = match_names(raw, uniq)
    if tier is None:
        return {"name": raw, "status": "none", "cands": []}
    cands = [uniq[i] for i in idxs]
    if tier == "exact":
        return {"name": cands[0], "status": "exact", "cands": cands[:1]}
    if tier in ("prefix", "sub") and len(cands) == 1 and len(name_key(raw)) >= 2:
        return {"name": cands[0], "status": "partial", "cands": cands}
    return {"name": raw, "status": "ambiguous" if len(cands) > 1 else "none", "cands": cands[:6]}


def selection_ready(total, selected):
    """참가 확정이 가능한가 — 10명 이상 있으면 정확히 10명을 골라야 하고,
       10명이 안 되면 모인 전원으로 진행한다(그 사실은 selection_hint 가 안내한다)."""
    total, selected = int(total or 0), int(selected or 0)
    if total >= TARGET_PLAYERS:
        return selected == TARGET_PLAYERS
    return selected == total and total > 0


def selection_hint(total, selected):
    """선택 창 아래에 띄울 한 줄 — 왜 [시작]이 꺼져 있는지 바로 알 수 있게."""
    total, selected = int(total or 0), int(selected or 0)
    if total <= 0:
        return "로비에 아무도 없어요"
    if total >= TARGET_PLAYERS:
        if selected == TARGET_PLAYERS:
            return f"참가 {selected}명 — 시작할 수 있어요"
        left = selected - TARGET_PLAYERS
        if left > 0:
            return f"참가 {selected}명 — {left}명을 관전자로 체크해 주세요"
        return f"참가 {selected}명 — {TARGET_PLAYERS - selected}명을 더 참가로 체크해 주세요"
    if selected == total:
        return (f"참가 {selected}명 — 10명이 안 돼요. 늦는 사람이 있으면 아래에 닉네임을 넣어 "
                f"{TARGET_PLAYERS - selected}자리를 미리 채울 수 있어요(그냥 시작해도 됩니다)")
    return f"참가 {selected}/{total}명 — 10명이 안 되니 이 인원으로 시작합니다"


DRAFT_CYCLE = ("S", "H", "H", "S")                   # 선1 → 후2 → 선2 → 후2 …


def draft_order(n_players):
    """뽑기 순서 — 남는 1명은 순서에 넣지 않는다(선 팀 자동 배정). 8명 → S H H S S H H."""
    n = max(0, int(n_players or 0))
    return [DRAFT_CYCLE[i % len(DRAFT_CYCLE)] for i in range(n - 1)]


# ─────────────────────────── 엔진(순수 로직) ───────────────────────────
class DraftEngine:
    """로비 채팅 한 줄씩을 먹여 팀뽑을 진행하는 상태 기계. 네트워크·Tk 를 모른다."""

    RPS_WAIT = 25.0        # 카운트가 끝난('가위바위보!') 뒤 2명이 낼 때까지 기다리는 시간
    RPS_TRIES = 3          # 다시 카운트하는 최대 횟수
    ASK_WAIT = 60.0        # 선/후 · 진영 선택 대기
    ASK_TRIES = 4          # 같은 질문을 다시 하는 최대 횟수
    PICK_WAIT = 75.0       # 한 차례 지목 대기
    PICK_TRIES = 5         # 같은 차례를 다시 안내하는 최대 횟수(넘으면 중단)
    COUNTDOWN = ("3", "2", "1", "가위바위보!")   # 한 줄씩 따로 — "3 엔터 2 엔터 1 엔터"(사장님 지시)
    COUNTDOWN_GAP = 1.0    # 줄 사이 간격(초) — 롤 채팅에 한꺼번에 몰리지 않게

    def __init__(self, names, send=None, now=None, stats=None, dummies=None, captains=None):
        self.names = [str(n).strip() for n in (names or []) if str(n or "").strip()]
        # 아직 방에 없는 더미(늦는 인원) — names 에도 들어 있다. 들어오면 arrive/replace_name 으로 빠진다
        dk = {name_key(d) for d in (dummies or []) if name_key(d)}
        self.dummies = [n for n in self.names if name_key(n) in dk]
        self.stats = stats or {}          # {이름: {'power','pos','tier','games','wr'}} — 분석기가 넣어 준다
        self._by_key = {}
        for n in self.names:
            self._by_key.setdefault(name_key(n), n)
        # 👑 [내전진행 통합] 팀뽑선정 '팀장 2인 뽑기'로 미리 정한 팀장 2인(참가자 명단 안의 이름).
        #   있으면 가위바위보는 그 두 사람만 — 이겨서 선/후를 고른다(없으면 기존처럼 먼저 낸 두 사람).
        self.preset_captains = []
        got = []
        for c in (captains or [])[:2]:
            canon = self._by_key.get(name_key(c))
            if canon and canon not in got:
                got.append(canon)
        if len(got) == 2:
            self.preset_captains = got
        self._send = send if callable(send) else (lambda _t: None)
        self.now = now or time.monotonic
        self.sent = []          # 이 엔진이 로비에 보낸 말들(테스트·UI 공용)
        self.lines = []         # 진행 로그(최근 것만 유지)
        self.phase = "idle"
        self.reason = ""
        # 진행 상태
        self.captains = []      # [승자, 패자] — 가위바위보를 낸 순서가 아니라 판정 결과 순서
        self.winner = ""
        self.loser = ""
        self.seon = ""
        self.hu = ""
        self.seon_color = ""
        self.roster = []        # [(번호, 이름)] — 팀장 둘 제외
        self.order = []         # ['S','H','H',...] 뽑는 순서
        self.turn = 0
        self.taken = set()
        self.teams = {"블루": [], "레드": []}
        self.rps_round = []     # 이번 판정에서 던진 [(이름, 손)]
        self.tie_pair = []      # 무승부 재대결 대상
        self.tries = 0
        self.ask_tries = 0
        self.pick_tries = 0
        self.deadline = 0.0
        self._noticed = set()
        self._pending = []      # [(보낼 시각, 문구)] — 카운트다운을 한 줄씩 순서대로 보내는 큐
        self.team_no = ""       # 판 머리 'N팀' — 로비 채팅에 'N팀 HH:MM' 이 보이면 러너가 채운다
        self.board_time = ""    # 판 머리 시각(지목 시작 시각, PC 시계)
        self.mode = ""          # 판 머리 게임 방식(형탐·동탐·조율) — 내전진행 창 버튼으로 고른다. 안 고르면 비움
        self.clock = time.time

    # ── 바깥으로 말하기 ──
    def says(self, text):
        text = str(text)
        self.sent.append(text)
        self.lines.append(text)
        if len(self.lines) > 300:
            del self.lines[:-300]
        try:
            self._send(text)
        except Exception:
            pass

    def _notice_once(self, key, text):
        if key in self._noticed:
            return
        self._noticed.add(key)
        self.says(text)

    def note(self, text):
        """로비에는 안 보내고 진행 로그창에만 남긴다 — 진단·안내용."""
        text = str(text)
        if not text:
            return
        self.lines.append(text)
        if len(self.lines) > 300:
            del self.lines[:-300]

    # ── 시작 ──
    def start(self):
        if not self.names:
            self.abort("로비 인원을 읽지 못했어요")
            return self
        self.phase = "rps"
        self.tries = 0
        self.rps_round = []
        self.tie_pair = list(self.preset_captains)     # 미리 뽑은 팀장 2인만 가위바위보
        if self.dummies:
            self.says("⏳ 늦는 인원 자리 미리 채움: " + ", ".join(tight_name(d) for d in self.dummies))
            self.note("더미는 팀장이 될 수 없고 지목 후보로만 나와요 — 방에 들어오면 자동으로 맞춰요")
        if self.preset_captains:
            a, b = self.preset_captains
            self._countdown("👑 팀장 가위바위보 — %s vs %s" % (tight_name(a), tight_name(b)))
        else:
            self._countdown("🎲 팀장 가위바위보")
        return self

    # ── 늦는 인원(더미) ──
    def is_dummy(self, name):
        k = name_key(name)
        return bool(k) and any(name_key(d) == k for d in self.dummies)

    def arrive(self, name):
        """더미와 같은 닉의 사람이 방에 들어왔다 — 더미 표시만 뗀다. 맞췄으면 True."""
        k = name_key(name)
        hit = [d for d in self.dummies if name_key(d) == k]
        if not hit:
            return False
        self.dummies = [d for d in self.dummies if name_key(d) != k]
        self.note(f"✅ {hit[0]} 입장 — 미리 채운 자리가 실제 인원이 됐어요")
        return True

    def replace_name(self, old, new):
        """더미 old 를 실제로 들어온 new 로 바꾼다 — 명단·번호표·팀·팀장 전부. 바꿨으면 True."""
        new = str(new or "").strip()
        ko = name_key(old)
        if not new or not ko or not self.is_dummy(old):
            return False
        if any(name_key(n) == name_key(new) for n in self.names):
            return False                                     # 이미 명단에 있는 사람이면 바꾸지 않는다

        def sw(n):
            return new if name_key(n) == ko else n
        self.names = [sw(n) for n in self.names]
        self._by_key = {}
        for n in self.names:
            self._by_key.setdefault(name_key(n), n)
        self.roster = [(i, sw(n)) for i, n in self.roster]
        self.teams = {c: [sw(n) for n in v] for c, v in self.teams.items()}
        self.captains = [sw(n) for n in self.captains]
        self.dummies = [d for d in self.dummies if name_key(d) != ko]
        oldn = str(old).strip()
        self.note(f"🔄 {oldn} 자리 → {new} (방에 들어온 사람으로 바꿈)")
        if self.phase not in ("idle", "aborted"):
            self.says(f"🔄 {tight_name(oldn)} 자리 → {tight_name(new)}")
            if self.phase == "done":
                self.says(self.board())                     # 바뀐 최종 명단을 다시 한 장
        return True

    def _flush_pending(self):
        """때가 된 대기 문구를 보낸다 — tick 마다 불러, 기다리는 동안에도 스레드가 막지 않는다."""
        now = self.now()
        while self._pending and now >= self._pending[0][0]:
            _due, text = self._pending.pop(0)
            self.says(text)

    def _countdown(self, header):
        """안내 한 줄을 보내고 '3' '2' '1' '가위바위보!' 를 각각 따로, 1초 간격으로 큐에 넣는다.

        [2026-11-29 사장님 지시] "내전진행 눌러서 카운트다운이 3 엔터 2 엔터 1 엔터 이렇게해야할거같고" —
        한 줄에 '3.. 2.. 1.. 가위바위보!' 를 몰아 보내면 사람들이 낄 틈이 없다. 실제 전송은 tick 이 하므로
        1.2초 폴링 루프가 멈추지 않고, 응답 대기(deadline)는 '가위바위보!' 가 나간 뒤부터 센다.
        """
        self.tries += 1
        self._pending = []
        self.says(header)
        base = self.now()
        for i, text in enumerate(self.COUNTDOWN):
            self._pending.append((base + i * self.COUNTDOWN_GAP, text))
        self.deadline = base + (len(self.COUNTDOWN) - 1) * self.COUNTDOWN_GAP + self.RPS_WAIT
        self._flush_pending()                          # '3' 은 바로 (나머지는 tick 이 시각 맞춰)

    def abort(self, reason="중단"):
        self.reason = str(reason)
        if self.phase not in ("done", "aborted"):
            self.phase = "aborted"
            self._pending = []
            self.says("⛔ 중단 — " + str(reason))

    # ── 채팅 한 줄 ──
    def feed(self, who, body):
        if self.phase in ("idle", "done", "aborted"):
            return
        name = self._resolve(who)
        if not name:
            # 로비 인원이 아니면(관전자·외부) 무시 — 다만 가위바위보 손이면 왜 안 받았는지 진행창에 남긴다.
            # [2026-12-07 사장님 제보 "ㅉㅉ ㅁㅁ 외쳐도 전혀 감지를 못해"] 방장이 관전 슬롯에 앉아 낸 손이 조용히 버려졌다.
            if self.phase == "rps" and str(who or "").strip() and parse_rps(body):
                key = ("skip", name_key(who))
                if key not in self._noticed:
                    self._noticed.add(key)
                    self.note(f"[진단] {str(who).strip()}님 손은 안 받았어요 — 참가자 명단에 없음(관전 슬롯?)")
            return
        if self.phase == "rps":
            self._feed_rps(name, body)
        elif self.phase == "side":
            self._feed_side(name, body)
        elif self.phase == "color":
            self._feed_color(name, body)
        elif self.phase == "draft":
            self._feed_draft(name, body)

    def _resolve(self, who):
        k = name_key(who)
        if k in self._by_key:
            return self._by_key[k]
        tier, idxs = match_names(k, self.names)
        return self.names[idxs[0]] if tier == "exact" and len(idxs) == 1 else ""

    # ── ① 가위바위보 ──
    def _feed_rps(self, name, body):
        hand = parse_rps(body)
        if not hand:
            return
        if self.tie_pair and name not in self.tie_pair:
            return                                   # 재대결은 두 팀장만
        if any(n == name for n, _h in self.rps_round):
            return                                   # 한 판정에서 한 번만 센다
        self.rps_round.append((name, hand))
        if len(self.rps_round) < 2:
            # [2026-12-07] 받은 손을 바로 알린다 — 표시가 없어 '감지 못함'으로 보였다. 손 모양은 숨긴다(두 번째 사람이 보고 이기는 손을 낼 수 있다).
            self.says(f"✋ {tight_name(name)} (1/2)")
            return
        (na, ha), (nb, hb) = self.rps_round
        res = rps_result(ha, hb)
        if res == 0:
            self.tie_pair = [na, nb]
            self.rps_round = []
            self.tries = 0
            self._countdown(f"🤝 무승부 — {tight_name(na)} · {tight_name(nb)} 다시")
            return
        win, lose = (na, nb) if res > 0 else (nb, na)
        wh, lh = (ha, hb) if res > 0 else (hb, ha)
        self.captains = [win, lose]
        self.winner, self.loser = win, lose
        self.tie_pair = []
        self._pending = []                               # 판정됐으면 남은 카운트 줄은 보내지 않는다
        self.phase = "side"
        self.ask_tries = 0
        self.deadline = self.now() + self.ASK_WAIT
        self.says(f"👑 {tight_name(win)} 승 ({wh}>{lh}) — 선/후?")

    # ── ②+③(+④) 한 줄에 몰아 말하기 ──
    #   [2026-12-14 사장님 지시] "팀뽑진행할때 선 레드 우거 이렇게 3개의 내용을 한번에 말해도 인식되게"
    #   가위바위보 승자가 '선 레드 우거' = 선 + 진영 레드 + 첫 지목 우거. '선 레드' 만도 된다.
    #   진영 단계에서는 선 팀장이 '레드 우거' = 진영 + 첫 지목.
    #   오인식을 막는 규칙 — 첫 토큰이 선(진영 단계는 색)이고 바로 다음이 색일 때만 받는다.
    #   '선 할게' · '선 아니면 후' 같은 잡담은 예전처럼 통째로 무시. '후'는 진영이 상대 몫이라 한 줄 처리 안 함.
    #   지목은 이름만(번호는 아직 공지 전이라 받지 않는다). 이름이 하나라도 안 맞으면 지목만 빼고 선·진영은 받는다.
    def _combo_picks(self, seon, hu, toks):
        """첫 지목 후보 토큰 → 전부 이름으로 풀리면 그대로, 아니면 []."""
        if not toks:
            return []
        others = [(i + 1, n) for i, n in enumerate(x for x in self.names if x not in (seon, hu))]
        for tok in toks:
            if as_number(tok) is not None:
                return []
            if resolve_pick(tok, others, set()).get("kind") == "none":
                return []
        return toks

    def _apply_color(self, color, picks=()):
        self.seon_color = color
        opp = other_color(color)
        self.teams = {color: [self.seon], opp: [self.hu]}
        if not picks:
            self._begin_draft()
            return
        self._begin_draft(announce=False)
        if self.phase != "draft":
            return
        self._feed_draft(self.seon, " ".join(picks))
        if self.phase == "draft" and self.turn == 0:
            self._announce_turn()                    # 지목이 안 됐으면(모호 등) 판을 그제서야 보여 준다

    def _feed_side_combo(self, name, body):
        toks = split_tokens(body)
        if len(toks) < 2 or _SIDE_TOKENS.get(toks[0]) != "선" or toks[1] not in _COLOR_TOKENS:
            return False
        if name != self.winner:
            self._notice_once(("side", name), f"🙋 선/후는 {tight_name(self.winner)}")
            return True
        picks = self._combo_picks(self.winner, self.loser, toks[2:])
        if toks[2:] and not picks:
            self.note(f"[한 줄] '{' '.join(toks[2:])}' 지목은 못 알아들어 선·진영만 받았어요")
        self.seon, self.hu = self.winner, self.loser
        self._apply_color(_COLOR_TOKENS[toks[1]], picks)
        return True

    def _feed_color_combo(self, name, body):
        toks = split_tokens(body)
        if len(toks) < 2 or toks[0] not in _COLOR_TOKENS or name != self.seon:
            return False
        picks = self._combo_picks(self.seon, self.hu, toks[1:])
        if not picks:
            return False                             # '레드 할게' 등 — 예전처럼 무시
        self._apply_color(_COLOR_TOKENS[toks[0]], picks)
        return True

    # ── ② 선/후 ──
    def _feed_side(self, name, body):
        pick = parse_side(body)
        if not pick:
            self._feed_side_combo(name, body)
            return
        if name != self.winner:
            self._notice_once(("side", name), f"🙋 선/후는 {tight_name(self.winner)}")
            return
        if pick == "선":
            self.seon, self.hu = self.winner, self.loser
        else:
            self.seon, self.hu = self.loser, self.winner
        self.phase = "color"
        self.ask_tries = 0
        self.deadline = self.now() + self.ASK_WAIT
        self.says(f"🚩 선 {tight_name(self.seon)} — 블루/레드?")

    # ── ③ 진영 → 번호 부여 ──
    def _feed_color(self, name, body):
        color = parse_color(body)
        if not color:
            self._feed_color_combo(name, body)
            return
        if name != self.seon:
            self._notice_once(("color", name), f"🙋 진영은 {tight_name(self.seon)}")
            return
        self._apply_color(color)

    def _begin_draft(self, announce=True):
        others = [n for n in self.names if n not in (self.seon, self.hu)]
        self.roster = [(i + 1, n) for i, n in enumerate(others)]
        self.order = draft_order(len(self.roster))
        self.turn = 0
        self.taken = set()
        self.phase = "draft"
        if not self.roster:
            self._finish()
            return
        if not self.board_time:
            self.board_time = time.strftime("%H:%M", time.localtime(self.clock()))
        if announce:
            self._announce_turn()

    # ── ④ 지목 ──
    def _feed_draft(self, name, body):
        cap = self._current_captain()
        if not cap or name != cap:
            return                                   # 차례가 아닌 사람의 채팅은 조용히 무시
        toks = [t for tok in split_tokens(body) for t in expand_digit_run(tok, len(self.roster))]
        if not toks:
            return
        run = self._run_len()
        picks, msgs = [], []
        took = set(self.taken)
        for tok in toks:
            r = resolve_pick(tok, self.roster, took)
            kind = r.get("kind")
            if kind == "pick":
                if len(picks) >= run:
                    msgs.append(f"✋ 이번엔 {run}명까지")
                    break
                picks.append(r["num"])
                took.add(r["num"])
            elif kind == "ambiguous":
                cand = [n for n in r.get("nums") or [] if n not in took]
                msgs.append(f"❓ '{tok}' — " + "/".join(f"{n}번" for n in sorted(cand)) + " 중 번호로")
            elif kind == "taken":
                msgs.append(f"🚫 {r['num']}번 이미 뽑힘")
            elif kind == "range":
                msgs.append(f"❓ {r['num']}번 없음 (1~{len(self.roster)})")
        for m in dict.fromkeys(msgs):
            self.says(m)
        for num in picks:
            self._assign(num)
            if self.phase != "draft":
                return
        if picks:
            return
        if not msgs and any(as_number(t) is not None for t in toks):
            self._announce_turn()                    # 못 알아들었으면 남은 번호를 다시 보여 준다

    def _assign(self, num):
        side = self._current_side()
        color = self._color_of(side)
        name = dict(self.roster)[num]
        self.teams.setdefault(color, []).append(name)
        self.taken.add(num)
        self.turn += 1
        if self.turn >= len(self.order):
            self._finish()
        else:
            self._announce_turn()

    def _filled_positions(self, color):
        """그 팀에 이미 앉은 사람들의 주포지션 — 빈 자리를 알아 추천에 쓴다."""
        out = []
        for nm in (self.teams.get(color) or []):
            st = _stat_of(self.stats, nm)
            if st and st.get("pos"):
                out.append(st["pos"])
        return out

    def _turn_recommendation(self, left):
        """이번 차례 추천 — {번호: '빈 포지션 정글 · 전투력 1위'}. 데이터 있는 후보만."""
        if not self.stats or not left:
            return {}
        color = self._color_of(self._current_side())
        recs = recommend_picks(left, self.stats, self._filled_positions(color),
                               limit=min(self._run_len() or 1, 2))
        return {num: why for num, why in recs}

    def _announce_turn(self, remind=False):
        """[2026-12-07 사장님 지시] 팀뽑 채팅은 닉네임만 — 아래 판 한 장을 차례마다 보낸다.

            1팀 12:29
            블루 맛동산장인유미 그냥해
            레드 일단즐겨
            남은인원
            1. apieu / 2. 아이스아메리카노
            3. 아리 / 4. 프싱

        차례·추천·포지션 같은 다른 정보는 로비 채팅에 싣지 않는다(추천은 진행창에만).
        """
        side = self._current_side()
        if not side:
            self._finish()
            return
        left = [(n, nm) for n, nm in self.roster if n not in self.taken]
        self.deadline = self.now() + self.PICK_WAIT
        if not remind:
            self.pick_tries = 0                   # 새 차례 — 다시 안내 횟수 초기화
        recs = self._turn_recommendation(left)
        if recs:
            self.note(f"★추천({self._current_captain()}) — "
                      + " · ".join(f"{n}.{nm}[{recs[n]}]" for n, nm in left if n in recs))
        self.says(self.board(left))

    def board_head(self):
        t = self.board_time or time.strftime("%H:%M", time.localtime(self.clock()))
        # 'N팀 형탐 22:50' — 팀 번호·방식은 아는 것만 붙인다
        return " ".join(x for x in ((f"{self.team_no}팀" if self.team_no else ""), self.mode or "", t) if x)

    def board(self, left=None):
        """판 한 장(여러 줄). left 가 비면 '남은인원' 칸 없이 최종 명단만."""
        lines = [self.board_head(),
                 "블루 " + " ".join(tight_name(n) for n in (self.teams.get("블루") or [])),
                 "레드 " + " ".join(tight_name(n) for n in (self.teams.get("레드") or []))]
        if left:
            lines.append("남은인원")
            cells = [f"{n}. {tight_name(nm)}" + (DUMMY_TAG if self.is_dummy(nm) else "") for n, nm in left]
            for k in range(0, len(cells), 2):
                lines.append(" / ".join(cells[k:k + 2]))
        return "\n".join(lines)

    def result(self):
        """종료된 판 — {'team_no','time','blue','red','board'}. 이름은 판과 같은 표기(띄어쓰기 없음)."""
        return {"team_no": self.team_no or "",
                "mode": self.mode or "",
                "time": self.board_time or time.strftime("%H:%M", time.localtime(self.clock())),
                "blue": [tight_name(n) for n in (self.teams.get("블루") or [])],
                "red": [tight_name(n) for n in (self.teams.get("레드") or [])],
                "board": self.board()}

    def _finish(self):
        if self.phase == "done":
            return
        left = [(n, nm) for n, nm in self.roster if n not in self.taken]
        for num, nm in left:                         # 마지막 남은 1명은 선 팀으로 자동 배정
            self.teams.setdefault(self.seon_color, []).append(nm)
            self.taken.add(num)
        self.turn = max(self.turn, len(self.order))
        self.phase = "done"
        self.says(self.board())                      # 최종 명단 — 남은인원 칸 없이

    # ── 시간 초과 ──
    def tick(self):
        self._flush_pending()
        if self.phase in ("idle", "done", "aborted"):
            return
        if self.now() < self.deadline:
            return
        if self.phase == "rps":
            if self.tries >= self.RPS_TRIES:
                self.abort("가위바위보 참가자가 모자라요")
                return
            got = [n for n, _h in self.rps_round]
            left = 2 - len(got)
            self._countdown((f"⏳ {left}명 더 — 다시" ) if got else "⏳ 다시")
        elif self.phase in ("side", "color"):
            self.ask_tries += 1
            if self.ask_tries > self.ASK_TRIES:
                self.abort("선택 응답이 없어서")
                return
            self.deadline = self.now() + self.ASK_WAIT
            if self.phase == "side":
                self.says(f"⏳ {tight_name(self.winner)} — 선/후?")
            else:
                self.says(f"⏳ 선 {tight_name(self.seon)} — 블루/레드?")
        elif self.phase == "draft":
            self.pick_tries += 1
            if self.pick_tries > self.PICK_TRIES:
                self.abort("지명 응답이 없어서")
                return
            self._announce_turn(remind=True)

    # ── 조회 ──
    def _current_side(self):
        return self.order[self.turn] if self.turn < len(self.order) else ""

    def _current_captain(self):
        side = self._current_side()
        return self.seon if side == "S" else (self.hu if side == "H" else "")

    def _color_of(self, side):
        if side == "S":
            return self.seon_color or "블루"
        return other_color(self.seon_color or "블루")

    def _run_len(self):
        side = self._current_side()
        if not side:
            return 0
        n = 0
        for i in range(self.turn, len(self.order)):
            if self.order[i] != side:
                break
            n += 1
        return n

    def headline(self):
        if self.phase == "rps":
            return "✊ 팀장 가위바위보"
        if self.phase == "side":
            return f"➡️ {self.winner} 선/후 선택"
        if self.phase == "color":
            return f"🚩 {self.seon} 진영 선택"
        if self.phase == "draft":
            color = self._color_of(self._current_side())
            icon = "🔵" if color == "블루" else "🔴"
            return f"{icon} {color} 지목 {self.turn + 1}/{len(self.order)}"
        if self.phase == "done":
            return "🏁 팀뽑 종료"
        if self.phase == "aborted":
            return "⛔ 중단됨"
        return "대기"


# ─────────────────────────── LCU 연결 ───────────────────────────
LOL_PATHS = [r"C:\Riot Games\League of Legends"]


def find_lockfile():
    """롤 lockfile 경로 — 설치 드라이브가 C:가 아니어도 찾는다(분석기 본체와 같은 규칙)."""
    env = os.environ.get("LOBBY_DRAFT_LOCKFILE")
    if env and os.path.exists(env):
        return env
    candidates = []
    try:
        import json
        meta = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"),
                            "Riot Games", "RiotClientInstalls.json")
        if os.path.exists(meta):
            with open(meta, "r", encoding="utf-8") as f:
                candidates += [os.path.normpath(k) for k in (json.load(f).get("associated_client") or {})]
    except Exception:
        pass
    candidates += LOL_PATHS + [f"{d}:\\Riot Games\\League of Legends" for d in "CDEFG"]
    seen = set()
    for base in candidates:
        if base in seen:
            continue
        seen.add(base)
        lf = os.path.join(base, "lockfile")
        if os.path.exists(lf):
            return lf
    return ""


def _creds_from_lockfile(path):
    """lockfile(name:pid:port:password:protocol) → (base_url, headers)."""
    import base64
    with open(path, "r", encoding="utf-8") as f:
        parts = f.read().strip().split(":")
    if len(parts) < 4:
        return None
    port, pw = parts[2], parts[3]
    tok = base64.b64encode(("riot:" + pw).encode()).decode()
    return (f"https://127.0.0.1:{port}",
            {"Authorization": "Basic " + tok, "Accept": "application/json",
             "Content-Type": "application/json"})


# 멤버 dict 에서 닉네임이 들어오는 자리들 — LCU 응답마다 어느 칸에 들어오는지가 다르다.
NAME_FIELDS = ("gameName", "summonerName", "displayName", "summonerInternalName")


def _slot_name(d):
    """로비 인원/슬롯 dict → 닉네임(태그 제외). gameName 이 비어 있어도 displayName·summonerName 을 본다."""
    if not isinstance(d, dict):
        return ""
    for k in NAME_FIELDS:
        v = d.get(k)
        if v:
            nm = str(v).split("#")[0].strip()
            if nm:
                return nm
    return ""


def _id_str(v):
    """puuid/summonerId 를 문자열로 — 빈 슬롯이 0/None 으로 오는 것을 빈 값으로 본다."""
    t = str(v if v is not None else "").strip()
    return "" if t.lower() in ("", "0", "none", "null") else t


def _slot_id_keys(s):
    """dict 하나에서 puuid·summonerId·게임닉 키를 뽑는다(소문자)."""
    keys = set()
    for k in ("puuid", "summonerId"):
        v = _id_str(s.get(k))
        if v:
            keys.add(v.lower())
    nm = _slot_name(s)
    if nm:
        keys.add(name_key(nm))
    return keys


def _spec_keys(game_config):
    """gameConfig.customSpectators → 관전자 식별 키 집합(puuid·summonerId·게임닉)."""
    keys = set()
    for s in (game_config.get("customSpectators") or []):
        if isinstance(s, dict):
            keys |= _slot_id_keys(s)
        elif s:
            keys.add(str(s).lower())
    return keys


def _team_keys(game_config):
    """customTeam100/200 에 앉아 있는 사람 — 표시가 엇갈려도 참가자로 확정한다."""
    keys = set()
    for slot in ("customTeam100", "customTeam200"):
        for s in (game_config.get(slot) or []):
            if isinstance(s, dict):
                keys |= _slot_id_keys(s)
            elif s:
                keys.add(str(s).lower())
    return keys


def _slot_entries(game_config):
    """gameConfig 의 팀·관전 슬롯 → [(dict, 'team'|'spec')] — members 에 빠져 있어도 살리기 위한 목록.

    문자열로만 오는 슬롯은 puuid 와 닉네임을 구분할 수 없어 raw 로 넘긴다(양쪽 키로 맞춰 본다).
    """
    out = []
    for slot, place in (("customTeam100", "team"), ("customTeam200", "team"),
                        ("customSpectators", "spec")):
        for s in (game_config.get(slot) or []):
            if isinstance(s, dict):
                out.append((s, place))
            elif s:
                tok = str(s).strip()
                if tok:
                    out.append(({"_raw": tok}, place))
    return out


def classify_members(lobby):
    """로비 응답 → [{'name','key','spectator','puuid','summonerId'}] — members + 팀·관전 슬롯을 모두 합친다.

    11~12명 방에서 '누가 관전자인지'를 미리 표시해 주는 것이 목적이라, 확실한 신호가 없으면
    참가자로 둔다(관전자를 참가자로 잘못 볼지언정, 참가자를 관전자로 몰지 않는다 — 호스트가 창에서 고친다).

    2026-11-28 사장님 제보(관전자 슬롯 인원이 목록에 안 떠서 시작 불가):
      실제 `/lol-lobby/v2/lobby` 는 관전 슬롯(`customSpectators`) 인원을 members 에 넣지 않거나,
      gameName 이 비고 puuid/summonerId·displayName 만 넣어 준다. 그래서 members 만 돌면 그 사람이
      통째로 빠져 인원이 모자라고 관전자 체크도 할 수 없었다 → 멤버·팀·관전 슬롯을 puuid·summonerId·
      닉네임 기준으로 하나로 합친다. 이름이 아직 비면 probe_lobby 가 LCU 소환사 조회로 채운다.
    """
    lobby = lobby or {}
    gc = lobby.get("gameConfig") or {}
    spec, team = _spec_keys(gc), _team_keys(gc)
    rows, index = [], {}          # index: 'pu:…' / 'sid:…' / 'n:…' → row (같은 사람을 한 줄로 합치기)

    def _keys(pu, sid, key, raw):
        ks = []
        for k in (("pu:" + pu) if pu else "", ("sid:" + sid) if sid else "",
                  ("n:" + key) if key else "", ("pu:" + raw) if raw else "",
                  ("n:" + raw) if raw else ""):
            if k and k not in ks:
                ks.append(k)
        return ks

    def _merge(pu="", sid="", name="", raw="", spec_hint=False, team_hint=False):
        push = str(pu or "").lower()
        sid = str(sid or "").lower()
        raw = str(raw or "").strip().lower()
        name = str(name or "").strip()
        key = name_key(name) if name else ""
        row = None
        for k in _keys(push, sid, key, raw):
            if k in index:
                row = index[k]
                break
        if row is None:
            row = {"name": "", "key": "", "spectator": False, "puuid": "", "summonerId": "",
                   "raw": "", "_spec": False, "_team": False}
            rows.append(row)
        if name and not row["name"]:
            row["name"], row["key"] = name, key          # 한쪽에만 이름이 있으면 그 이름을 살린다
        if push and not row["puuid"]:
            row["puuid"] = push
        if sid and not row["summonerId"]:
            row["summonerId"] = sid
        if raw and not row["raw"]:
            row["raw"] = raw
        row["_spec"] = row["_spec"] or bool(spec_hint)
        row["_team"] = row["_team"] or bool(team_hint)
        for k in _keys(row["puuid"], row["summonerId"], row["key"], row["raw"]):
            index[k] = row
        return row

    for m in (lobby.get("members") or []):
        if not isinstance(m, dict):
            continue
        pu = _id_str(m.get("puuid"))
        sid = _id_str(m.get("summonerId"))
        nm = _slot_name(m)
        key = name_key(nm) if nm else ""
        spec_flag = (str(m.get("isSpectator", "")).lower() == "true"
                     or str(m.get("role", "")).upper() == "SPECTATOR"
                     or str(m.get("teamId", "")).strip() == "-1"
                     or (pu and pu.lower() in spec) or (sid and sid.lower() in spec)
                     or (key and key in spec))
        in_team = bool((pu and pu.lower() in team) or (sid and sid.lower() in team)
                       or (key and key in team))
        _merge(pu=pu, sid=sid, name=nm, spec_hint=bool(spec_flag and not in_team), team_hint=in_team)

    for rec, place in _slot_entries(gc):
        pu = _id_str(rec.get("puuid"))
        sid = _id_str(rec.get("summonerId"))
        nm = _slot_name(rec)
        if not (pu or sid or nm):
            tok = str(rec.get("_raw") or "").strip()
            if not tok:
                continue
            low = tok.lower()
            if ("pu:" + low) in index or ("sid:" + low) in index:
                pu = tok
            elif ("n:" + name_key(tok)) in index or len(low) < 24:
                nm = tok                       # 닉네임으로 본다
            else:
                pu = tok                       # puuid 모양(36자 UUID)으로 본다
        _merge(pu=pu, sid=sid, name=nm,
               spec_hint=(place == "spec"), team_hint=(place == "team"))

    out = []
    for r in rows:
        if r["_team"]:
            r["spectator"] = False             # 팀 슬롯에 앉아 있으면 참가자
        else:
            r["spectator"] = bool(r["_spec"])
        out.append({"name": r["name"], "key": r["key"], "spectator": r["spectator"],
                    "puuid": r["puuid"], "summonerId": r["summonerId"]})
    return out


def default_selection(rows):
    """선택 창의 기본값 — 관전 슬롯으로 보이는 사람만 빼 둔 참가자 이름들(이름 미확인 행은 뺀다)."""
    return [r["name"] for r in (rows or [])
            if not r.get("spectator") and str(r.get("name") or "").strip()]


def _resolve_names(client, rows):
    """이름이 빈 행(puuid/summonerId 만 온 사람)을 LCU 소환사 조회·로비 채팅으로 채운다."""
    blank = [r for r in rows if not str(r.get("name") or "").strip()]
    if not blank:
        return rows
    parts = {}
    try:
        if not getattr(client, "cid", ""):
            client.chat_id()
        parts = client.participants() or {}
    except Exception:
        parts = {}
    for r in blank:
        pu, sid = _id_str(r.get("puuid")), _id_str(r.get("summonerId"))
        nm = ""
        for path in ((f"/lol-summoner/v2/summoners/puuid/{pu}" if pu else ""),
                     (f"/lol-summoner/v1/summoners/{sid}" if sid else "")):
            if not path:
                continue
            try:
                nm = _slot_name(client.get(path) or {})
            except Exception:
                nm = ""
            if nm:
                break
        if not nm and sid:
            nm = _slot_name({"gameName": parts.get(sid) or parts.get(sid.lower()) or ""})
        if nm:
            r["name"], r["key"] = nm, name_key(nm)
    return rows


def probe_lobby(client=None):
    """내전진행을 누른 직후 로비를 읽어 온다 — {'ok','error','rows','candidates'}."""
    c = client or LcuClient()
    try:
        if not c.connect():
            return {"ok": False, "rows": [], "candidates": [],
                    "error": "롤 클라이언트를 찾지 못했어요 — 롤을 켜고 커스텀 로비에 들어간 뒤 다시 눌러 주세요."}
        lobby = c.lobby()
        if not lobby:
            return {"ok": False, "rows": [], "candidates": [],
                    "error": "로비 정보를 읽지 못했어요 — 커스텀 게임 방에 들어가 있는지 확인해 주세요."}
        rows = _resolve_names(c, classify_members(lobby))
        for r in rows:                                    # 끝내 이름을 못 얻어도 목록에서 빼지 않는다
            if not str(r.get("name") or "").strip():
                tail = str(r.get("summonerId") or r.get("puuid") or "")[:6]
                r["name"] = "이름 미확인" + (f"({tail})" if tail else "")
                r["key"] = ""
                r["unknown"] = True
        if not rows:
            return {"ok": False, "rows": [], "candidates": [], "error": "로비 인원을 읽지 못했어요."}
        return {"ok": True, "error": "", "rows": rows, "candidates": default_selection(rows)}
    except Exception as e:
        return {"ok": False, "rows": [], "candidates": [], "error": f"{type(e).__name__}: {e}"}


# ─────────────────── 채팅 참가자 → 닉네임 (발신자 식별) ───────────────────
#   LCU /lol-chat/v1/conversations/{cid}/participants 는 버전마다 키가 다르다 —
#   id · pid · puuid · summonerId 가 섞여 오고, 메시지의 fromId 도 같은 값이 아닐 때가 있다.
#   그래서『어떤 식별자로 와도 닉네임을 찾을 수 있게』 전부 같은 이름에 매핑해 둔다.
_CHAT_ID_KEYS = ("id", "pid", "puuid", "summonerId", "summonerPid", "accountId", "currentAccountId")


def chat_participant_names(ps):
    """채팅 참가자 목록 → {식별자: 닉네임}. 식별자는 '@region.pvp.net' 앞부분까지 같이 넣는다."""
    out = {}
    for p in ps if isinstance(ps, list) else []:
        if not isinstance(p, dict):
            continue
        lol = p.get("lol") if isinstance(p.get("lol"), dict) else {}
        name = ""
        for src in (p, lol):
            name = str(src.get("gameName") or src.get("name") or src.get("displayName") or "").strip()
            if name:
                break
        if not name:
            continue
        for key in _CHAT_ID_KEYS:
            v = p.get(key)
            if v is None or v == "" or v == 0:
                continue
            sid = str(v).strip()
            if not sid:
                continue
            for alias in (sid, sid.split("@")[0].strip()):
                if alias:
                    out.setdefault(alias, name)
    return out


class LcuClient:
    """롤 클라이언트(LCU) 로비·채팅 — 분석기 본체가 쓰는 경로와 같은 것만 쓴다."""

    def __init__(self, lockfile=None, timeout=2.5, http=None):
        self.lockfile = lockfile
        self.timeout = timeout
        self._http = http
        self.base = ""
        self.headers = {}
        self.lobby_key = ""
        self.cid = ""
        self.my_id = ""
        self.my_puuid = ""
        self.conv_seen = ""      # 진단용 — 마지막으로 본 대화방 (type:id) 목록

    # ── 저수준 ──
    def _requests(self):
        if self._http is None:
            import requests
            try:
                import urllib3
                urllib3.disable_warnings()
            except Exception:
                pass
            self._http = requests
        return self._http

    def connect(self):
        lf = self.lockfile or find_lockfile()
        if not lf or not os.path.exists(lf):
            return False
        got = _creds_from_lockfile(lf)
        if not got:
            return False
        self.base, self.headers = got
        return True

    def get(self, path):
        r = self._requests().get(self.base + path, headers=self.headers, verify=False,
                                 timeout=self.timeout)
        return r.json() if r.status_code == 200 else None

    def post(self, path, obj):
        r = self._requests().post(self.base + path, headers=self.headers, json=obj,
                                  verify=False, timeout=self.timeout)
        return r.status_code < 400

    # ── 로비/채팅 ──
    def lobby(self):
        return self.get("/lol-lobby/v2/lobby") or {}

    def members(self):
        """로비 인원 전체(관전자 포함) — [{'name','key','spectator'}]."""
        return classify_members(self.lobby())

    def players(self):
        """관전 슬롯에 없는 인원 — [{'name','key'}]."""
        return [m for m in self.members() if not m.get("spectator")]

    def me(self):
        """내 소환사 — summonerId 뿐 아니라 puuid 도 기억한다.

        [2026-11-29] 커스텀 로비 채팅(MUC)은 메시지 발신자를 puuid 로만 주는 경우가 있어,
        summonerId 하나만 들고 있으면 호스트 본인 채팅을 못 알아본다.
        """
        j = self.get("/lol-summoner/v1/current-summoner") or {}
        self.my_id = str(j.get("summonerId") or "")
        self.my_puuid = str(j.get("puuid") or "")
        return {"id": self.my_id, "puuid": self.my_puuid,
                "gameName": str(j.get("gameName") or j.get("displayName") or "")}

    def chat_id(self):
        """로비 채팅방 — 방 채팅 ID(multiUserChatId)가 들어간 대화 우선, 없으면 customGame/lobby,
        그래도 없으면 id 가 sec.pvp.net 인 방(커스텀 로비 MUC — 클라 버전에 따라 type 이 다르다)."""
        self.lobby_key = str((self.lobby() or {}).get("multiUserChatId") or "")
        convs = self.get("/lol-chat/v1/conversations") or []
        convs = [c for c in convs if isinstance(c, dict)]
        self.conv_seen = ", ".join(f"{c.get('type')}:{str(c.get('id'))[-22:]}" for c in convs[:8]) or "없음"
        key = self.lobby_key.split("@")[0].lower()
        for c in convs:
            if key and key in str(c.get("id", "")).lower():
                self.cid = str(c.get("id"))
                return self.cid
        for c in convs:
            if str(c.get("type")) in ("customGame", "lobby"):
                self.cid = str(c.get("id"))
                return self.cid
        for c in convs:                     # [2026-11-29] type 이름이 달라도 방 id 로 잡는다(squad_analyzer _noban 과 같은 판정)
            if "sec.pvp.net" in str(c.get("id") or "").lower():
                self.cid = str(c.get("id"))
                return self.cid
        return ""

    def chat_types(self):
        """진단 — 지금 보이는 대화방 (type:id). 왜 채팅방을 못 잡았는지 로그에 남길 때 쓴다."""
        return self.conv_seen or "없음"

    def messages(self):
        if not self.cid:
            return None
        ms = self.get("/lol-chat/v1/conversations/" + self.cid + "/messages")
        return ms if isinstance(ms, list) else None

    def participants(self):
        """LCU 채팅 참가자 → {식별자: 게임닉}.

        [2026-11-29] id 하나만 저장해 두면 fromPid/fromSummonerId/puuid 로 오는 메시지의 발신자를
        못 찾아 who='' 가 되고 조용히 버려졌다. 식별자 전부를 같은 닉네임에 매핑한다.
        """
        if not self.cid:
            return {}
        ps = self.get("/lol-chat/v1/conversations/" + self.cid + "/participants") or []
        return chat_participant_names(ps)

    def send(self, text):
        if not self.cid and not self.chat_id():
            return False
        return self.post("/lol-chat/v1/conversations/" + self.cid + "/messages",
                         {"body": str(text), "type": "chat"})


# ─────────────────────────── 🔚 막판조사 ───────────────────────────
# [2026-12-16 사장님 「분석기 내전진행에 막판조사버튼 추가해서 가위바위보 3,2,1카운트하듯이 진행」]
#   내전진행 창 [🔚 막판조사] → 로비 채팅에 머리줄 · '3' '2' '1' 한 줄씩 → 잠깐 기다렸다가 머리줄 뒤의 '.' 를 센다
#   → '🔚 막판 N명: 이름…' 집계 한 줄. 분석기 본체(_MAKPAN)는 같은 명단을 받아 게임 시작 때 봇에 알린다
#   (봇이 웹 ⚔️내전출석 탭에 🔚 막판 체크를 붙인다). 머리줄에 '막판조사' 가 들어 있어야 손으로 하던 의식과 같은 판정이 된다.
MAKPAN_HEAD = "🔚 막판조사 — 막판이면 ."
MAKPAN_COUNT = ("3", "2", "1")
MAKPAN_GAP = 1.0        # 카운트 줄 사이(초) — 가위바위보 카운트와 같다
MAKPAN_WAIT = 4.0       # '1' 뒤에 '.' 를 더 기다리는 시간(초)
_MKP_DOT = re.compile(r"[.,·]+")                       # '.' (오타 ',' 포함) — 분석기 본체 _makpan_scan 과 같은 판정
_MKP_UNDO = ("취소", "안함", "더함", "한판더", "빼줘", "뺄게", "막판아님")
SENDER_KEYS = ("fromId", "fromPid", "fromSummonerId", "fromSummonerPid", "fromAccountId", "fromCurrentAccountId")


def msg_sender(m, ids):
    """LCU 메시지 → 닉네임. fromId → fromPid → fromSummonerId → fromSummonerName 순(태그는 뗀다)."""
    for key in SENDER_KEYS:
        raw = m.get(key)
        if raw is None or raw == "" or raw == 0:
            continue
        sid = str(raw).strip()
        if not sid:
            continue
        for alias in (sid, sid.split("@")[0].strip()):
            nm = (ids or {}).get(alias)
            if nm:
                return str(nm).strip()
    nm = str(m.get("fromSummonerName") or m.get("fromName") or "").strip()
    return nm.split("#")[0].strip()


def makpan_tally(messages, ids, head=MAKPAN_HEAD):
    """마지막 머리줄 뒤의 채팅만 본다 — '.' = 막판 선언 · '취소/한판더…' = 그 사람만 번복. 선언 순서대로 이름 목록."""
    msgs = [m for m in (messages or []) if isinstance(m, dict)]
    key = " ".join(str(head).split())
    start = -1
    for i, m in enumerate(msgs):
        if " ".join(str(m.get("body") or "").split()) == key:
            start = i
    if start < 0:
        return []
    out = []
    for m in msgs[start + 1:]:
        nb = str(m.get("body") or "").replace(" ", "").strip()
        if not nb:
            continue
        who = msg_sender(m, ids)
        if not who:
            continue
        if _MKP_DOT.fullmatch(nb):
            if who not in out:
                out.append(who)
        elif any(w in nb for w in _MKP_UNDO):
            if who in out:
                out.remove(who)
    return out


def makpan_summary(names):
    names = [tight_name(n) for n in (names or []) if str(n or "").strip()]
    return f"🔚 막판 {len(names)}명" + (": " + ", ".join(names) if names else "")


def run_makpan_survey(client, gap=MAKPAN_GAP, wait=MAKPAN_WAIT, sleep=time.sleep, on_send=None):
    """막판조사 한 번 — (ok, 이름 목록, 오류 문구). 네트워크는 client(LcuClient 꼴)만 쓴다."""
    try:
        if not getattr(client, "base", "") and not client.connect():
            return False, [], "롤 클라이언트를 찾지 못했어요"
        if not getattr(client, "cid", "") and not client.chat_id():
            return False, [], "로비 채팅방을 못 찾았어요"

        def say(t):
            ok = client.send(t)
            if on_send:
                try:
                    on_send(t)
                except Exception:
                    pass
            return ok

        if not say(MAKPAN_HEAD):
            return False, [], "로비 채팅을 보내지 못했어요"
        for t in MAKPAN_COUNT:
            sleep(gap)
            say(t)
        sleep(wait)
        names = makpan_tally(client.messages() or [], client.participants())
        say(makpan_summary(names))
        return True, names, ""
    except Exception as e:
        return False, [], f"{type(e).__name__}: {e}"


# ─────────────────────────── 실행 스레드 ───────────────────────────
class DraftRunner:
    """실제 로비에서 엔진을 돌린다 — 1.2초마다 로비 채팅을 훑어 엔진에 먹이고, 끝나면 스스로 멈춘다."""

    INTERVAL = 1.2
    BOT_ECHO_TTL = 10.0     # 봇이 보낸 안내문이 채팅 목록에 되돌아오는 시간 — 이 안의 같은 문구만 재입력으로 본다
    BOT_ECHO_KEEP = 60      # 기억해 둘 최근 봇 발송 문구 수
    # [2026-12-01 제보] 로비 조회(채팅 목록·참가자 명단)가 네트워크 순단으로 한 번 던지면 진행 중이던
    #   밴픽·가위바위보가 통째로 날아갔다. 일시적 실패는 다음 틱에 다시 시도하고,
    #   PUMP_FAIL_MAX 회(1.2초 × 8 ≈ 10초) **연속** 실패했을 때만 세션을 접는다. 한 번이라도 성공하면 0으로 되돌린다.
    PUMP_FAIL_MAX = 8

    ARRIVAL_EVERY = 3.0      # 더미가 있을 때 로비 명단을 다시 읽는 간격(초) — 늦는 사람이 들어왔는지

    def __init__(self, client=None, interval=None, engine_factory=None, names=None,
                 stats=None, stats_factory=None, on_done=None, dummies=None, captains=None):
        self.client = client or LcuClient()
        self.dummies = [str(d).strip() for d in (dummies or []) if str(d or "").strip()]   # 늦는 인원(수동 입력)
        self.captains = [str(c).strip() for c in (captains or []) if str(c or "").strip()][:2]   # 👑 팀뽑선정에서 뽑은 팀장 2인
        self._arr_at = 0.0
        self._arr_known = set()   # 이미 본 로비 인원(name_key) — 같은 사람을 두 번 처리하지 않게
        self._done_skip = False   # 팀뽑이 끝난 뒤 더미를 기다리다 사용자가 중단하면 기록을 보내지 않는다
        self.on_done = on_done              # 팀뽑이 끝나면 한 번 — 결과(engine.result())를 넘긴다(#내전기록 올리기 대기로 보관 · 전송은 버튼)
        self.done_at = 0.0
        self.rec_sent = False               # 📋 [2026-12-13] 진행자가 [기록 올리기]를 눌러 #내전기록에 올렸는지
        self.mode = ""                      # 형탐·동탐·조율 — 창 버튼(set_mode). 엔진이 생기기 전에 눌러도 넘겨 준다
        self.interval = float(interval or self.INTERVAL)
        self.engine_factory = engine_factory or DraftEngine
        self.engine = None
        self.confirmed = [str(n) for n in (names or []) if str(n or "").strip()]   # 호스트가 확정한 참가자
        self.stats = stats or {}           # 페이즈별 추천용 데이터(분석기가 주입)
        self.stats_factory = stats_factory  # 스레드 안에서 만드는 게 낫다(시트 조회가 느릴 수 있음)
        self.error = ""
        self.phase = "starting"
        self._stop = threading.Event()
        self._th = None
        self._seen = set()
        self._ids = {}
        self._tick_no = 0
        self._primed = False
        self._me = ""
        self._my_id = ""
        self._my_puuid = ""
        self._bot_sent = []      # [(monotonic, 정규화 문구)] — 봇이 보낸 안내문(에코만 걸러 낼 때 쓴다)
        self._dbg_once = set()   # 같은 디버그 경고를 반복해서 찍지 않는다
        self._pump_fail = 0      # 연속으로 실패한 로비 조회 횟수(성공하면 0)
        self._pump_err = ""      # 마지막 로비 조회 실패 사유
        self._names = []
        self.started_at = time.time()

    # ── 밖에서 쓰는 것 ──
    def start(self):
        self._th = threading.Thread(target=self._run, daemon=True)
        self._th.start()
        return self

    def alive(self):
        return bool(self._th and self._th.is_alive())

    def stop(self):
        self._stop.set()

    def abort(self, reason="사용자가 중단"):
        try:
            if self.engine and self.engine.phase not in ("done", "aborted"):
                self.engine.abort(reason)
            elif self.engine and self.engine.phase == "done" and getattr(self.engine, "dummies", None):
                self._done_skip = True
                self.engine.note("⛔ 늦는 인원 기다리기 중단 — 지금 명단으로 [📋 기록 올리기] 가능")
        except Exception:
            pass
        self._stop.set()

    def pending_dummies(self):
        e = self.engine
        return list(getattr(e, "dummies", []) or []) if e is not None else list(self.dummies)

    def check_arrivals(self, force=False):
        """🙋 늦는 인원이 방에 들어왔나 — 로비 명단(관전 슬롯 제외)을 읽어 더미와 맞춘다.

        ① 더미와 같은 닉이 보이면 → 그대로 실제 인원(arrive)
        ② 명단에 없던 새 사람이 보이면 → 남은 더미가 딱 1명일 때만 그 사람으로 바꾼다(replace_name).
           더미가 여럿이면 누가 누군지 모르니 진행 로그에만 남긴다(호스트가 '참가자 다시 고르기'로 고친다).
        반환: 이번에 처리한 건수. 로비를 못 읽으면 0(진행에는 영향 없음).
        """
        e = self.engine
        if e is None or not getattr(e, "dummies", None):
            return 0
        now = time.monotonic()
        if not force and now - self._arr_at < self.ARRIVAL_EVERY:
            return 0
        self._arr_at = now
        try:
            ps = [m for m in (self.client.players() or []) if str(m.get("name") or "").strip()
                  and not m.get("unknown") and not str(m.get("name")).startswith("이름 미확인")]
        except Exception as ex:
            self._debug_once("arr-" + type(ex).__name__, f"늦는 인원 확인용 로비 명단을 못 읽었어요({type(ex).__name__}) — 다음에 다시 봐요")
            return 0
        done = 0
        in_names = {name_key(n) for n in e.names}
        for m in ps:
            nm = str(m.get("name")).strip()
            k = name_key(nm)
            if e.is_dummy(nm):
                if e.arrive(nm):
                    done += 1
                self._arr_known.add(k)
            elif k in in_names:
                self._arr_known.add(k)
        new = [str(m.get("name")).strip() for m in ps
               if name_key(m.get("name")) not in self._arr_known and name_key(m.get("name")) not in in_names]
        for nm in new:
            pend = list(e.dummies)
            if len(pend) == 1:
                old = pend[0]
                if e.replace_name(old, nm):
                    done += 1
                    self._arr_known.add(name_key(nm))
                    if self.stats_factory:
                        try:
                            add = self.stats_factory([nm]) or {}
                            if add:
                                e.stats = dict(e.stats or {}, **add)
                        except Exception:
                            pass
            elif len(pend) > 1:
                self._debug_once("arr-many-" + name_key(nm),
                                 f"{nm} 님이 들어왔는데 미리 채운 자리({', '.join(pend)}) 중 누구인지 몰라 그대로 둬요")
                self._arr_known.add(name_key(nm))
            else:
                self._arr_known.add(name_key(nm))
        return done

    def _arrival_snapshot(self):
        """시작할 때 방에 이미 있던 사람(호스트가 참가자에서 뺀 사람 포함)은 '새로 들어온 사람'으로 보지 않는다."""
        e = self.engine
        if e is None or not getattr(e, "dummies", None):
            return
        try:
            for m in (self.client.players() or []):
                nm = str(m.get("name") or "").strip()
                if nm and not e.is_dummy(nm):
                    self._arr_known.add(name_key(nm))
        except Exception:
            pass
        self._arr_at = time.monotonic()

    def _wait_dummies_after_done(self):
        """팀뽑은 끝났는데 늦는 인원이 아직 안 왔다 — 들어와서 이름이 맞춰질 때까지(최대 DUMMY_WAIT_AFTER_DONE)
        이름을 맞춘다. 그 사람이 다른 닉으로 들어오면 바뀐 이름으로 바뀐다(#내전기록은 진행자가 버튼으로 올린다)."""
        e = self.engine
        if e is None or not getattr(e, "dummies", None) or self.on_done is None:
            return
        e.note("⏳ 팀뽑 끝 — 늦는 인원(" + ", ".join(e.dummies) + ")이 들어오면 이름을 맞춰요 "
               f"(최대 {DUMMY_WAIT_AFTER_DONE // 60}분)")
        t0 = time.monotonic()
        while not self._stop.is_set() and e.dummies and time.monotonic() - t0 < DUMMY_WAIT_AFTER_DONE:
            self.check_arrivals()
            if not e.dummies:
                break
            time.sleep(min(self.interval, 1.0))
        if e.dummies and not self._done_skip:
            e.note("⌛ 늦는 인원 기다리기 끝 — 지금 명단 그대로")

    def set_mode(self, mode):
        """🎯 판 머리 게임 방식(형탐·동탐·조율). 같은 걸 다시 누르면 해제. #내전기록을 올린 뒤에는 바꾸지 않는다."""
        m = str(mode or "").strip()
        if m and m not in GAME_MODES:
            return self.mode
        e = self.engine
        # 📋 [2026-12-13] 기록을 진행자가 버튼으로 올리게 바뀌어 — 판이 끝나도 올리기 전까지는 바꿀 수 있다.
        if e is not None and (getattr(e, "phase", "") == "aborted" or self.rec_sent):
            return self.mode
        self.mode = "" if m == self.mode else m
        if e is not None:
            e.mode = self.mode
            try:
                e.note("게임 방식: " + (self.mode or "선택 안 함"))
            except Exception: pass
        return self.mode

    def status(self):
        e = self.engine
        if self.error:
            phase = "error"
        elif e is not None:
            phase = e.phase                      # 화면에는 엔진의 단계(rps/side/color/draft/done)를 보여 준다
        else:
            phase = "starting"
        return {
            "phase": phase,
            "error": self.error,
            "alive": self.alive(),
            "headline": e.headline() if e else "",
            "teams": {k: list(v) for k, v in (e.teams if e else {}).items()},
            "remaining": ([f"{n}. {nm}" for n, nm in e.roster if n not in e.taken] if e else []),
            "lines": list(e.lines) if e else [],
            "members": list(e.names) if e else [],
            "mode": (getattr(e, "mode", "") if e else self.mode) or "",
            "dummies": self.pending_dummies(),
        }

    # ── 스레드 본체 ──
    def _run(self):
        try:
            c = self.client
            if not c.connect():
                self.error = "롤 클라이언트를 찾지 못했어요 — 롤을 켜고 커스텀 로비에 들어간 뒤 다시 눌러 주세요."
                self.phase = "error"
                return
            if self.confirmed:
                names = list(self.confirmed)          # 호스트가 선택 창에서 확정한 참가자 그대로
            else:
                names = [m["name"] for m in c.players() if m.get("name")]   # 관전 슬롯 제외
            if len(names) < 3:
                self.error = (f"참가자가 {len(names)}명이에요 — 팀장 2명 + 1명, 최소 3명이 있어야 시작할 수 있어요."
                              if names else "커스텀 로비에 들어가 있는지 확인해 주세요.")
                self.phase = "error"
                return
            self._names = names
            mine = c.me() or {}
            self._me = str(mine.get("gameName") or "")
            self._my_id = str(mine.get("id") or getattr(c, "my_id", "") or "")
            self._my_puuid = str(mine.get("puuid") or getattr(c, "my_puuid", "") or "")
            if not self.stats and self.stats_factory:
                try:
                    self.stats = self.stats_factory(names) or {}
                except Exception as e:
                    print(f"[lobby-draft] 추천 데이터를 못 만들었습니다(추천 없이 진행): {type(e).__name__}", flush=True)
                    self.stats = {}
            try:
                kw = {"send": self._chat_send, "stats": self.stats}
                if self.dummies:
                    kw["dummies"] = self.dummies
                if len(self.captains) == 2:
                    kw["captains"] = self.captains
                self.engine = self.engine_factory(names, **kw)
            except TypeError:
                self.engine = self.engine_factory(names, send=self._chat_send)
            try:
                self.engine.mode = self.mode
            except Exception: pass
            self._arrival_snapshot()
            self.phase = "running"
            self.engine.start()
            while not self._stop.is_set():
                self._pump_guarded()
                self.check_arrivals()
                self.engine.tick()
                if self.engine.phase in ("done", "aborted"):
                    break
                time.sleep(self.interval)
            if getattr(self.engine, "phase", "") == "done":
                self.done_at = time.time()     # 📋 기록 올리기 대기 만료 기준(분석기 REC_PEND_TTL)
                self._wait_dummies_after_done()
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            self.phase = "error"
        finally:
            if self.engine is not None and self.phase != "error":
                self.phase = self.engine.phase
            self._stop.set()
            if (self.on_done and self.engine is not None and getattr(self.engine, "phase", "") == "done"
                    and not self._done_skip):
                try:
                    self.on_done(self.engine.result())
                except Exception as e:
                    print(f"[lobby-draft] 종료 후 처리 실패(무시): {type(e).__name__}: {e}", flush=True)

    def _pump_guarded(self):
        """_pump 한 번 — 일시적 조회 예외는 세션을 죽이지 않고 다음 틱에 다시 시도한다.

        PUMP_FAIL_MAX 회 연속 실패하면 그때만 예외를 올려 _run 이 phase="error" 로 접는다(무한 재시도 금지).
        성공하는 순간 카운터를 0으로 되돌리므로, 10초 넘게 끊긴 게 아니면 진행 중이던 드래프트는 그대로 이어진다.
        """
        try:
            self._pump()
        except Exception as e:
            self._pump_fail += 1
            self._pump_err = f"{type(e).__name__}: {e}"
            print(f"[lobby-draft] 로비 조회 실패 {self._pump_fail}/{self.PUMP_FAIL_MAX} — {self._pump_err}", flush=True)
            if self._pump_fail == 1:
                self._debug_once("pump-" + type(e).__name__,
                                 f"로비 조회가 잠깐 실패했습니다({type(e).__name__}) — 진행을 유지한 채 다시 시도합니다")
            if self._pump_fail >= self.PUMP_FAIL_MAX:
                raise RuntimeError(f"로비 조회가 {self._pump_fail}회 연속 실패해 진행을 멈췄습니다 — {self._pump_err}")
            return False
        if self._pump_fail:
            print(f"[lobby-draft] 로비 조회 복구 — {self._pump_fail}회 실패 뒤 성공", flush=True)
            try:
                if self.engine is not None:
                    self.engine.note(f"[진단] 로비 조회 복구({self._pump_fail}회 실패 뒤)")
            except Exception:
                pass
            self._pump_fail = 0
            self._pump_err = ""
        return True

    def _chat_send(self, text):
        """엔진이 시키는 말을 로비에 보낸다 — 보낸 문구는 기억해 두었다가 에코만 걸러 낸다."""
        try:
            ok = self.client.send(text)
            self._remember_bot_text(text)
            if not ok:
                print(f"[lobby-draft] 채팅 발송 실패: {str(text)[:40]}", flush=True)
        except Exception as e:
            self._remember_bot_text(text)         # 나갔는지 몰라도 기억해 둔다 — 사용자가 같은 말을 치면 그때 지워진다
            print(f"[lobby-draft] 채팅 발송 예외: {type(e).__name__}", flush=True)

    # ── 봇이 보낸 안내문 기억 (호스트 본인 채팅과 구분) ──
    @staticmethod
    def _echo_key(text):
        return " ".join(str(text or "").split())     # 공백만 정리 — 롤이 본문을 살짝 다듬어도 같은 줄로 본다

    def _remember_bot_text(self, text):
        key = self._echo_key(text)
        if not key:
            return
        now = time.monotonic()
        self._bot_sent.append((now, key))
        if len(self._bot_sent) > self.BOT_ECHO_KEEP:
            del self._bot_sent[:-self.BOT_ECHO_KEEP]
        self._expire_bot_text(now)

    def _expire_bot_text(self, now=None):
        now = time.monotonic() if now is None else now
        ttl = float(self.BOT_ECHO_TTL)
        self._bot_sent[:] = [(t, k) for t, k in self._bot_sent if now - t <= ttl]

    def _take_bot_echo(self, body):
        """내가 보낸 그 문구가 되돌아온 줄인가 — 맞으면 한 번 쓰고 지운다.

        한 번만 쓰는 이유: 봇이 '3' 을 보낸 뒤 사용자가 직접 '3' 을 쳐도 그건 먹여야 한다.
        """
        self._expire_bot_text()
        key = self._echo_key(body)
        if not key:
            return False
        for i, (_t, sent) in enumerate(self._bot_sent):
            if sent == key:
                del self._bot_sent[i]
                return True
        return False

    def _debug_once(self, key, msg):
        """같은 경고는 한 번만 — 1.2초 폴링에서 로그가 쌓이지 않게.

        [2026-11-29] Windows GUI(창모드 .exe)에는 stdout 이 없어 print 만으로는 원인을 볼 수 없다.
        진행 로그창(status()['lines'])에도 '[진단] ...' 한 줄을 남긴다 — 로비 채팅으로 보내지는 않는다.
        """
        if key in self._dbg_once:
            return
        self._dbg_once.add(key)
        print(f"[lobby-draft] {msg}", flush=True)
        try:
            if self.engine is not None:
                self.engine.note(f"[진단] {msg}")
        except Exception:
            pass

    # ── 채팅 한 줄의 발신자 ──
    _SENDER_KEYS = SENDER_KEYS

    def _sender(self, m, ids):
        """LCU 메시지 → 닉네임. fromId → fromPid → fromSummonerId → fromSummonerName 순."""
        return msg_sender(m, ids)              # '박민수#KR1' → '박민수' (이름 비교는 어차피 태그를 뗀다)

    def _from_me(self, m):
        """내 소환사 ID·puuid 와 같은 줄인가 — 닉네임을 못 읽어도 내 채팅임을 알아본다."""
        mine = {x for x in (str(self._my_id or "").strip(), str(self._my_puuid or "").strip()) if x}
        if not mine:
            return False
        for key in self._SENDER_KEYS:
            raw = m.get(key)
            if raw is None or raw == "" or raw == 0:
                continue
            sid = str(raw).strip()
            if sid in mine or sid.split("@")[0].strip() in mine:
                return True
        return False

    def _pump(self):
        c = self.client
        if not c.cid:
            c.chat_id()
        if not c.cid:
            self._debug_once("no-cid", "로비 채팅방 ID를 못 찾았습니다 — 채팅을 읽지 못해 진행이 안 됩니다"
                             + " (보이는 대화방: " + str(c.chat_types() if hasattr(c, "chat_types") else "?") + ")")
            return
        msgs = c.messages()
        if msgs is None:
            self._debug_once("no-msgs", "로비 채팅 목록 응답이 비었습니다(/messages)")
            return
        self._tick_no += 1
        if not self._ids or self._tick_no % 5 == 1:   # 참가자 id→닉은 5회마다 갱신(이름 변경 대비)
            try:
                self._ids = c.participants() or {}
            except Exception as e:
                self._debug_once("parts-" + type(e).__name__,
                                 f"채팅 참가자 명단 조회 실패({type(e).__name__}) — fromSummonerName 으로 대체합니다")
        ids = self._ids or {}
        me_key = name_key(self._me)
        cur = set()
        for m in msgs:
            if not isinstance(m, dict):
                continue
            mid = str(m.get("id") or "")
            if not mid:
                mid = hashlib.md5((str(m.get("timestamp")) + "|"
                                   + str(m.get("fromId") or m.get("fromPid") or "") + "|"
                                   + str(m.get("body"))).encode()).hexdigest()
            cur.add(mid)
            if mid in self._seen:
                continue
            self._seen.add(mid)
            body = str(m.get("body") or "").strip()
            # [2026-11-29 사장님 제보 "ㅉ, 찌를 아예 감지 못함"] 커스텀 로비 채팅(MUC)은 type 이
            # 'groupchat' 으로 온다. 예전엔 chat/'' 만 통과시켜 로비 채팅이 전부 버려졌다.
            # 시스템·정보 줄만 거르고 나머지 타입은 모두 사용자 채팅으로 본다(_noban 스캐너와 같은 판정).
            if str(m.get("type") or "").strip().lower() in ("system", "information"):
                continue
            # 판 머리 'N팀' — 방장이 적는 'N팀 HH:MM …' 줄에서 방 번호를 배운다(지난 대화 포함 · 지목 시작 전까지만).
            tn = team_no_of(body)
            if tn and self.engine is not None and not getattr(self.engine, "board_time", ""):
                self.engine.team_no = tn
            if not self._primed:
                # 시작 전에 쌓여 있던 대화는 먹이지 않는다 — 다만 그 안에 섞인 '내 안내문 에코'는
                # 지워 둔다(안 지우면 나중에 호스트가 친 같은 문구를 봇 안내문으로 오해한다).
                if body:
                    self._take_bot_echo(body)
                continue
            if not body:
                continue
            who = self._sender(m, ids)
            mine = bool(me_key) and name_key(who) == me_key
            if not mine:
                mine = self._from_me(m)
            if mine:
                # [2026-11-29] 내가(호스트가) 보낸 줄 — 봇 안내문이 되돌아온 것만 건너뛰고,
                # 직접 친 'ㅉㅉㅉㅉ' · '선' · '블루' · '3' 은 그대로 엔진에 먹인다.
                if self._take_bot_echo(body):
                    continue
                who = who or self._me
                if not who:
                    self._debug_once("self-no-name",
                                     "내 닉네임을 읽지 못해 내 채팅을 로스터에 맞추지 못했습니다")
                    continue
            elif not who:
                self._debug_once("who-" + str(m.get("fromId") or m.get("fromPid") or "?"),
                                 "채팅 발신자를 명단에서 찾지 못했습니다 (fromId="
                                 + str(m.get("fromId") or "-") + ", fromPid="
                                 + str(m.get("fromPid") or "-") + ")")
                continue
            self.engine.feed(who, body)
        if not self._primed:
            self._primed = True
        if cur:
            self._seen &= cur                     # 롤이 오래된 줄을 지우면 우리 기록도 같이 정리


# ── 프로세스 하나에 하나만 — 버튼을 두 번 눌러도 진행이 겹치지 않는다 ──
RUNNER = {"r": None}


def current_runner():
    return RUNNER["r"]


def start_runner(client=None, names=None, stats=None, stats_factory=None, on_done=None, dummies=None, captains=None):
    r = RUNNER["r"]
    if r is not None and r.alive():
        return r
    prev = r
    r = DraftRunner(client=client, names=names, stats=stats, stats_factory=stats_factory, on_done=on_done,
                    dummies=dummies, captains=captains)
    # 중단 뒤 '다시 시작'·'참가자 다시 고르기'는 같은 판 — 고른 게임 방식을 이어받는다(끝난 판 다음 판은 새로 고름)
    if prev is not None and getattr(getattr(prev, "engine", None), "phase", "") != "done":
        r.mode = getattr(prev, "mode", "") or ""
    RUNNER["r"] = r
    return r.start()
