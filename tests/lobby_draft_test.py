#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🎲 내전진행(팀뽑 자동화) 단위 테스트 — `python3 tests/lobby_draft_test.py`

롤 클라이언트 없이 돈다. DraftEngine 은 순수 로직이라 가짜 로비(이름 목록 + now 함수)만 주면
전체 흐름을 끝까지 돌릴 수 있다. LCU 층은 응답 dict 를 직접 넣어 확인한다.

검사: 가위바위보 승패·무승부 재대결·표기(묵/찌/빠/이모지)·초성 반복(ㅉㅉㅉㅉ/ㅁㅁㅁㅁ/ㅂㅂㅂㅂ/ㅃㅃㅃㅃ),
      카운트다운 '3' · '2' · '1' · '가위바위보!' 순차 전송, 선/후, 블루/레드, 1-2-2-2-1 순서,
      남은 1명 선 팀 자동 배정, 번호 파싱, 줄임말(맛장유→맛동산장인유미)·모호한 줄임말 재요청,
      비차례 발언·이미 뽑힌 인원·로비 밖 인원 무시, 시간 초과 재안내/중단,
      관전 슬롯(customSpectators) 판별과 참가 10명 확정 규칙(11~12명 방),
      커스텀 로비(MUC) type='groupchat' 채팅 인식·시스템 줄 거름, puuid 기반 본인 채팅,
      sec.pvp.net 대화방 ID 폴백, 진단 로그가 진행 로그창에 남는지.
"""
import os
import py_compile
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MOD = os.path.join(ROOT, "desktop", "lobby_draft.py")
sys.path.insert(0, os.path.join(ROOT, "desktop"))

import lobby_draft as ld   # noqa: E402  (desktop 경로를 먼저 넣고 불러온다)

FAILS = []


def check(name, cond, info=""):
    ok = bool(cond)
    if not ok:
        FAILS.append(name)
    print(("PASS " if ok else "FAIL ") + name + (f"  — {info}" if (info and not ok) else ""), flush=True)


def spoken(eng):
    return "\n".join(eng.sent)


TEN = ["맛동산장인유미", "김철수", "이영희", "박민수", "최지훈",
      "정수빈", "한예린", "오도현", "서하늘", "강보람"]


# ─────────────────────── 1. 문구 해석 ───────────────────────
def test_parsing():
    check("가위/바위/보 그대로 인식", (ld.parse_rps("가위"), ld.parse_rps("바위"), ld.parse_rps("보")) == ("가위", "바위", "보"))
    check("묵=바위 · 찌=가위 · 빠=보", (ld.parse_rps("묵"), ld.parse_rps("찌"), ld.parse_rps("빠")) == ("바위", "가위", "보"))
    check("이모지·느낌표·공백 허용", ld.parse_rps(" ✌️ ") == "가위" and ld.parse_rps("바위!!") == "바위")
    check("'가위바위보!' 카운트 문장은 손이 아님",
          ld.parse_rps("3.. 2.. 1.. 가위바위보!") is None and ld.parse_rps("가위바위보") is None)
    check("두 손을 같이 쓴 줄은 무시", ld.parse_rps("가위 바위") is None and ld.parse_rps("가위/보") is None)
    check("잡담은 손이 아님", ld.parse_rps("가는중") is None and ld.parse_rps("ㅋㅋ") is None)

    # [2026-11-29 사장님 제보 "ㅉㅉㅉㅉ, ㅁㅁㅁㅁ 해도 인식을 못하네?"] 초성·반복 입력
    check("초성 반복: ㅉ=가위 · ㅁ=바위 · ㅂ/ㅃ=보",
          [ld.parse_rps(x) for x in ("ㅉ", "ㅉㅉ", "ㅉㅉㅉㅉ", "ㅁ", "ㅁㅁㅁㅁ", "ㅂㅂㅂㅂ", "ㅃㅃㅃㅃ")]
          == ["가위", "가위", "가위", "바위", "바위", "보", "보"])
    check("같은 손 반복: 찌찌찌 · 묵묵묵 · 빠빠빠 · 가위가위 · 바위바위 · 보보보",
          [ld.parse_rps(x) for x in ("찌찌찌", "묵묵묵", "빠빠빠", "가위가위", "바위바위", "보보보")]
          == ["가위", "바위", "보", "가위", "바위", "보"])
    check("반복 표기도 공백·느낌표 허용", ld.parse_rps(" ㅉㅉㅉ ") == "가위" and ld.parse_rps("묵묵묵!") == "바위")
    check("서로 다른 손이 섞이면 거름(찌묵 · ㅉㅁ · ㅁㅂ · 가위바위보)",
          all(ld.parse_rps(x) is None for x in ("찌묵", "ㅉㅁ", "ㅁㅂ", "보가위", "가위바위보")))
    check("카운트 숫자는 손이 아님", all(ld.parse_rps(x) is None for x in ("3", "2", "1", "가위바위보!")))

    check("가위>보 · 바위>가위 · 보>바위",
          (ld.rps_result("가위", "보"), ld.rps_result("바위", "가위"), ld.rps_result("보", "바위")) == (1, 1, 1))
    check("역방향은 -1 · 같은 손은 0",
          (ld.rps_result("보", "가위"), ld.rps_result("가위", "가위")) == (-1, 0))

    check("선/후 표기들", (ld.parse_side("선"), ld.parse_side("선픽"), ld.parse_side("후"), ld.parse_side("후픽"))
          == ("선", "선", "후", "후"))
    check("'선/후' 처럼 둘 다 쓴 질문 문장은 선택이 아님", ld.parse_side("선/후") is None)
    check("블루/레드 표기들", (ld.parse_color("블루"), ld.parse_color("블"), ld.parse_color("1팀"),
                          ld.parse_color("레드"), ld.parse_color("레"), ld.parse_color("2팀"))
          == ("블루", "블루", "블루", "레드", "레드", "레드"))
    check("'블루/레드' 안내문은 선택이 아님", ld.parse_color("블루/레드") is None)

    check("번호 표기 3·3번·#3·03", [ld.as_number(x) for x in ("3", "3번", "#3", "03", " 3. ")] == [3, 3, 3, 3, 3])
    check("번호가 아닌 것", (ld.as_number("삼"), ld.as_number("3번째아님"), ld.as_number("김철수")) == (None, None, None))

    check("줄임말 글자순서: 맛장유 → 맛동산장인유미",
          ld.match_names("맛장유", ["맛동산장인유미", "김철수"]) == ("seq", [0]))
    check("접두 일치가 부분 일치보다 우선", ld.match_names("김", ["김철수", "박김"])[0] == "prefix")
    check("정확 일치가 최우선", ld.match_names("김철수", ["김철수", "김철수2"]) == ("exact", [0]))


# ─────────────────────── 2. 엔진 도우미 ───────────────────────
class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def tick(self, dt):
        self.t += dt


def test_engine_basics():
    check("8명 뽑기 순서 = 선1·후2·선2·후2 (7회) + 남은 1명",
          ld.draft_order(8) == ["S", "H", "H", "S", "S", "H", "H"], ld.draft_order(8))
    check("2명이면 뽑기 1회 + 남은 사람 없음", ld.draft_order(2) == ["S"], ld.draft_order(2))
    check("순서가 4칸 주기로 반복", ld.draft_order(12) == ["S", "H", "H", "S", "S", "H", "H", "S", "S", "H", "H"])

    rows = [{"name": "A", "key": "a", "spectator": False}, {"name": "B", "key": "b", "spectator": True}]
    check("선택 기본값 = 관전 슬롯 제외", ld.default_selection(rows) == ["A"])
    check("10명 이상이면 정확히 10명이어야 시작", (ld.selection_ready(12, 10), ld.selection_ready(12, 11),
                                              ld.selection_ready(12, 9)) == (True, False, False))
    check("10명 미만이면 모인 전원으로 시작", (ld.selection_ready(8, 8), ld.selection_ready(8, 7)) == (True, False))
    check("안내 문구: 12명 중 10명", "시작할 수 있어요" in ld.selection_hint(12, 10))
    check("안내 문구: 12명 중 11명 → 한 명 더 체크", "관전자로 체크" in ld.selection_hint(12, 11))

    eng = ld.DraftEngine(TEN, now=Clock())
    eng.start()
    check("시작하자마자 가위바위보 안내가 나감",
          eng.sent[0] == "🎲 팀장 가위바위보", eng.sent[:2])

    eng.feed("김철수", "가위")
    check("한 명만 냈을 때는 아직 팀장 확정 전", eng.phase == "rps" and not eng.winner)
    eng.feed("박민수", "보")
    check("두 번째가 내면 승패 판정(가위>보)",
          eng.winner == "김철수" and eng.phase == "side", (eng.winner, eng.phase))
    check("팀장 확정 공지는 승자 한 줄(가위>보 · 선/후?)",
          "👑 김철수 승 (가위>보) — 선/후?" in eng.sent, eng.sent[-2:])
    e2 = ld.DraftEngine(TEN, now=Clock())
    e2.start()
    e2.feed("김철수", "가위")
    e2.feed("박민수", "바위")
    check("두 번째 사람이 이겨도 '승자 손>패자 손' 으로 표기", "👑 박민수 승 (바위>가위) — 선/후?" in e2.sent, e2.sent[-1])
    eng.feed("김철수", "후")
    check("승자가 '후' → 진영 선택권은 패자에게", eng.seon == "박민수" and eng.hu == "김철수")
    eng.feed("박민수", "레드")
    check("진영 확정 — 선 팀장이 레드", eng.seon_color == "레드" and eng.teams["레드"][:1] == ["박민수"])
    check("팀장 둘은 번호 명단에서 빠짐",
          len(eng.roster) == 8 and "김철수" not in [n for _i, n in eng.roster]
          and "박민수" not in [n for _i, n in eng.roster])
    check("번호 1~8 이 로비 순서대로", [n for n, _nm in eng.roster] == list(range(1, 9)))
    board = eng.sent[-1]
    check("지목 판 — 'HH:MM / 블루 / 레드 / 남은인원 / 두 명씩' 만", board.split("\n")[1:4] == ["블루 김철수", "레드 박민수", "남은인원"]
          and board.split("\n")[4].startswith("1. 맛동산장인유미 / 2. "), board)
    check("지목 판에 차례·추천·이모지 없음", not any(w in board for w in ("차례", "★", "🔵", "🔴", "번호나")), board)


# ─────────────────────── 3. 전체 흐름 ───────────────────────
def play_to_draft(eng):
    eng.start()
    eng.feed(TEN[1], "바위")
    eng.feed(TEN[2], "가위")          # 바위 승 → TEN[1] 팀장 승
    eng.feed(TEN[1], "선")            # 승자가 선
    eng.feed(TEN[1], "블루")          # 선이 블루


def test_preset_captains_rps():
    """👑 [2026-12-26 내전진행 통합] 팀뽑선정에서 뽑은 팀장 2인 — 가위바위보는 그 둘만, 이기면 선/후."""
    clk = Clock()
    a, b = TEN[1], TEN[2]
    eng = ld.DraftEngine(TEN, now=clk, captains=[a, b])
    check("미리 뽑은 팀장 2인은 참가자 이름으로 정규화(태그·공백 무시)",
          ld.DraftEngine(TEN, captains=[a + "#KR1", " " + b + " "], now=clk).preset_captains == [a, b])
    check("참가자에 없는 팀장이면 미리 뽑기 무시(기존 가위바위보)",
          ld.DraftEngine(TEN, captains=[a, "없는사람"], now=clk).preset_captains == [])
    eng.start()
    check("안내문에 팀장 두 사람 이름",
          eng.sent[0] == "👑 팀장 가위바위보 — %s vs %s" % (a, b), eng.sent[:2])
    eng.feed(TEN[3], "바위")          # 팀장이 아닌 사람은 무시
    check("뽑은 팀장이 아닌 사람의 손은 받지 않는다", eng.rps_round == [] and eng.phase == "rps", eng.rps_round)
    eng.feed(a, "가위")
    eng.feed(TEN[4], "보")            # 다른 비팀장도 무시
    check("한 명만 냈으면 아직 판정 전", eng.phase == "rps" and not eng.winner)
    eng.feed(b, "보")
    check("뽑은 두 팀장이 내면 승패 판정 → 선/후 단계",
          eng.phase == "side" and eng.captains == [a, b] and eng.winner == a, (eng.phase, eng.captains))
    eng.feed(a, "선")
    check("이긴 팀장이 선/후를 고른다", eng.seon == a and eng.hu == b, (eng.seon, eng.hu))
    # 무승부 — 그 둘만 재대결
    clk2 = Clock()
    e2 = ld.DraftEngine(TEN, now=clk2, captains=[a, b])
    e2.start()
    e2.feed(a, "가위")
    e2.feed(b, "가위")
    check("무승부면 두 팀장만 재대결 대상", e2.phase == "rps" and e2.tie_pair == [a, b], e2.tie_pair)
    e2.feed(TEN[3], "바위")
    check("재대결에도 다른 사람은 무시", e2.rps_round == [], e2.rps_round)
    e2.feed(b, "바위")
    e2.feed(a, "가위")
    check("재대결 판정도 두 팀장만으로", e2.phase == "side" and e2.winner == b, (e2.phase, e2.winner))
    # captains 없이 시작하면 기존처럼 먼저 낸 두 사람 (회귀)
    e3 = ld.DraftEngine(TEN, now=Clock())
    e3.start()
    e3.feed(TEN[3], "가위")
    e3.feed(TEN[4], "보")
    check("captains 없으면 기존처럼 아무나 먼저 낸 두 사람", e3.phase == "side" and e3.captains == [TEN[3], TEN[4]])


def test_full_flow():
    eng = ld.DraftEngine(TEN, now=Clock())
    play_to_draft(eng)
    check("드래프트 시작 — 블루 팀장이 선", eng.phase == "draft" and eng.seon == TEN[1] and eng.seon_color == "블루")
    check("첫 차례는 선 팀장", eng._current_captain() == TEN[1] and eng._current_side() == "S")

    # 후 팀장(레드)의 차례가 아닐 때 말해도 무시
    eng.feed(TEN[2], "5")
    check("차례가 아닌 사람의 지목은 무시", len(eng.teams["레드"]) == 1 and eng.turn == 0)

    eng.feed(TEN[1], "1")             # 선 1명
    check("선 팀장 1명 지목", len(eng.teams["블루"]) == 2 and eng.turn == 1)
    eng.feed(TEN[1], "2")             # 연속 차례가 아니므로 무시
    check("연속 차례가 아니면 같은 사람이 또 못 뽑음", len(eng.teams["블루"]) == 2)

    eng.feed(TEN[2], "2, 3")          # 후 2명
    check("후 팀장 2명 지목", [n for n in eng.teams["레드"]] == [TEN[2], TEN[3], TEN[4]],
          eng.teams["레드"])
    eng.feed(TEN[1], "4 5")           # 선 2명
    check("선 팀장 2명 지목", [n for n in eng.teams["블루"]] == [TEN[1], TEN[0], TEN[5], TEN[6]],
          eng.teams["블루"])
    eng.feed(TEN[2], "6")
    eng.feed(TEN[2], "7")
    check("후 팀장 마지막 2명", [n for n in eng.teams["레드"]] == [TEN[2], TEN[3], TEN[4], TEN[7], TEN[8]],
          eng.teams["레드"])
    check("남은 1명은 선 팀으로 자동 배정하고 종료",
          eng.phase == "done" and TEN[9] in eng.teams["블루"] and len(eng.teams["블루"]) == 5)
    check("최종 5:5 명단을 로비에 확정 공지",
          eng.sent[-1].split("\n")[1:] == ["블루 " + " ".join(ld.tight_name(n) for n in eng.teams["블루"]),
                                            "레드 " + " ".join(ld.tight_name(n) for n in eng.teams["레드"])], eng.sent[-1])
    check("종료 뒤 채팅에는 반응하지 않음",
          (eng.feed(TEN[1], "8"), eng.phase) == (None, "done"))


def test_tie_and_redeal():
    clk = Clock()
    eng = ld.DraftEngine(TEN, now=clk)
    eng.start()
    eng.feed(TEN[1], "가위")
    eng.feed(TEN[2], "찌")            # 찌 = 가위 → 무승부
    check("무승부면 자동 재대결 카운트", "무승부" in spoken(eng) and eng.phase == "rps" and eng.tie_pair == [TEN[1], TEN[2]])
    eng.feed(TEN[3], "보")
    check("재대결에는 두 팀장의 손만 반영", eng.phase == "rps" and len(eng.rps_round) == 0)
    eng.feed(TEN[1], "보")
    eng.feed(TEN[2], "가위")          # 가위 > 보 → TEN[2] 승
    check("재대결 판정", eng.winner == TEN[2] and eng.phase == "side")


def test_abbreviation_and_ambiguity():
    names = ["맛동산장인유미", "맛동산장인유미2", "김철수", "이영희", "박민수", "최지훈", "정수빈", "한예린", "오도현", "서하늘"]
    eng = ld.DraftEngine(names, now=Clock())
    eng.start()
    eng.feed(names[8], "바위")
    eng.feed(names[9], "가위")
    eng.feed(names[8], "선")
    eng.feed(names[8], "블루")
    draft_cap = names[8]
    body = "\n".join(ld.split_tokens("1"))
    check("드래프트 준비 완료", eng.phase == "draft" and len(eng.roster) == 8, (eng.phase, len(eng.roster)))

    eng.feed(draft_cap, "맛")
    check("'맛'은 두 명과 겹침 → 확정하지 않고 후보 번호를 알려 줌",
          "❓ '맛' — 1번/" in spoken(eng) and len(eng.teams["블루"]) == 1)
    check("모호할 때는 차례가 넘어가지 않음", eng.turn == 0)
    eng.feed(draft_cap, "맛장유")
    check("'맛장유'도 두 명과 겹쳐 재요청", "❓ '맛장유' — " in spoken(eng) and len(eng.teams["블루"]) == 1)
    eng.feed(draft_cap, "1번")
    check("번호로 다시 고르면 확정", len(eng.teams["블루"]) == 2)

    # 한 명만 남는 줄임말은 바로 확정
    eng2 = ld.DraftEngine(TEN, now=Clock())
    play_to_draft(eng2)
    eng2.feed(eng2.seon, "맛장유")
    check("유일한 줄임말은 바로 확정", "맛동산장인유미" in eng2.teams["블루"], eng2.teams["블루"])

    eng3 = ld.DraftEngine(TEN, now=Clock())
    play_to_draft(eng3)
    eng3.feed(eng3.seon, "철수")
    check("이름 일부(부분일치)로도 확정", "김철수" in eng3.teams["블루"], eng3.teams["블루"])


def test_ignored_and_errors():
    eng = ld.DraftEngine(TEN, now=Clock())
    play_to_draft(eng)
    eng.feed("로비밖사람", "1")
    check("로비 인원이 아니면 무시", len(eng.teams["블루"]) == 1)
    eng.feed(TEN[1], "1")
    eng.feed(TEN[2], "99")
    check("번호 범위 밖은 안내만, 차례 유지", eng.turn == 1 and "99번 없음 (1~8)" in spoken(eng),
          (eng.turn, eng.sent[-1]))
    eng.feed(TEN[2], "zzzz")
    check("알아들을 수 없는 잡담은 조용히 무시", eng.turn == 1)
    eng.feed(TEN[2], "1")
    check("이미 뽑힌 번호는 안내만, 차례 유지", eng.turn == 1 and "1번 이미 뽑힘" in spoken(eng))

    eng.feed(TEN[2], "2")
    eng.feed(TEN[2], "3 4")
    check("연속 1차례일 때는 2명을 한꺼번에 받지 않음", len(eng.teams["레드"]) == 3 and "이번엔 1명까지" in spoken(eng),
          (eng.teams["레드"], eng.sent[-1]))


def test_countdown_lines():
    """[2026-11-29 사장님 지시] 카운트다운을 '3' '2' '1' '가위바위보!' 로 각각 따로, 1초 간격으로 보낸다."""
    clk = Clock()
    eng = ld.DraftEngine(TEN, now=clk)
    eng.start()
    check("안내문 다음에 '3' 이 바로 따로 나감(한 줄에 몰아 보내지 않음)",
          eng.sent[:2] == ["🎲 팀장 가위바위보", "3"], eng.sent[:3])
    check("'2'·'1'·'가위바위보!' 는 큐에 대기(전송 함수가 한 번도 막히지 않음)", len(eng.sent) == 2, eng.sent)
    got = ["3"]
    for _ in range(3):
        clk.tick(ld.DraftEngine.COUNTDOWN_GAP)
        eng.tick()
        got.append(eng.sent[-1])
    check("'3' → '2' → '1' → '가위바위보!' 순서로 한 줄씩", got == ["3", "2", "1", "가위바위보!"], got)
    check("카운트가 끝나도 가위바위보 단계 유지", eng.phase == "rps")
    check("응답 대기(deadline)는 카운트가 끝난 시점부터 셈",
          abs(eng.deadline - (clk.t + ld.DraftEngine.RPS_WAIT)) < 0.01, (eng.deadline, clk.t))
    check("카운트 중에도 사람 손은 그대로 받음",
          (eng.feed(TEN[1], "묵묵묵"), eng.rps_round) == (None, [(TEN[1], "바위")]), eng.rps_round)

    # 판정이 나면 남은 카운트 줄은 보내지 않는다(판정 뒤 로비에 '1' · '가위바위보!' 가 튀지 않게)
    clk2 = Clock()
    eng2 = ld.DraftEngine(TEN, now=clk2)
    eng2.start()
    eng2.feed(TEN[1], "ㅁㅁㅁㅁ")
    eng2.feed(TEN[2], "ㅉㅉㅉㅉ")
    check("초성 반복으로도 판정 — ㅁ(바위) > ㅉ(가위)", eng2.winner == TEN[1] and eng2.phase == "side",
          (eng2.winner, eng2.phase))
    n_before = len(eng2.sent)
    for _ in range(4):
        clk2.tick(ld.DraftEngine.COUNTDOWN_GAP)
        eng2.tick()
    check("판정 뒤 남은 카운트 줄은 보내지 않음", len(eng2.sent) == n_before, eng2.sent[n_before:])

    # 재대결·응답 없음 재시도도 같은 방식으로 한 줄씩
    clk3 = Clock()
    eng3 = ld.DraftEngine(TEN, now=clk3)
    eng3.start()
    eng3.feed(TEN[1], "ㅁㅁㅁㅁ")
    eng3.feed(TEN[2], "ㅁ")
    check("무승부 안내는 따로 나가고 카운트는 '3' 부터 다시",
          "무승부" in eng3.sent[-2] and eng3.sent[-1] == "3", eng3.sent[-2:])
    clk3.tick(ld.DraftEngine.COUNTDOWN_GAP)
    eng3.tick()
    check("무승부 재대결 카운트도 한 줄씩", eng3.sent[-1] == "2", eng3.sent[-1])


def test_timeout():
    clk = Clock()
    eng = ld.DraftEngine(TEN, now=clk)
    eng.start()
    clk.tick(ld.DraftEngine.COUNTDOWN_GAP * (len(ld.DraftEngine.COUNTDOWN) - 1) + ld.DraftEngine.RPS_WAIT + 1)
    eng.tick()
    check("가위바위보 응답이 없으면 다시 카운트", eng.sent[-2] == "⏳ 다시" and eng.sent[-1] == "3"
          and eng.phase == "rps", eng.sent[-2:])
    eng.feed(TEN[1], "바위")
    for _ in range(4):
        clk.tick(ld.DraftEngine.RPS_WAIT + 1)
        eng.tick()
    check("재시도 후에도 안 모이면 중단하고 알림", eng.phase == "aborted" and "중단" in eng.sent[-1], eng.phase)

    clk2 = Clock()
    eng2 = ld.DraftEngine(TEN, now=clk2)
    play_to_draft(eng2)
    clk2.tick(ld.DraftEngine.PICK_WAIT + 1)
    eng2.tick()
    check("지목이 없으면 판을 다시 보냄", "남은인원" in eng2.sent[-1]
          and eng2.phase == "draft", eng2.sent[-1])
    for _ in range(ld.DraftEngine.PICK_TRIES + 1):
        clk2.tick(ld.DraftEngine.PICK_WAIT + 1)
        eng2.tick()
    check("계속 지목이 없으면 채팅 도배 대신 중단", eng2.phase == "aborted", eng2.phase)

    clk3 = Clock()
    eng3 = ld.DraftEngine(TEN, now=clk3)
    eng3.start()
    eng3.feed(TEN[1], "바위")
    eng3.feed(TEN[2], "가위")
    for _ in range(ld.DraftEngine.ASK_TRIES + 1):
        clk3.tick(ld.DraftEngine.ASK_WAIT + 1)
        eng3.tick()
    check("선/후 응답이 계속 없으면 중단", eng3.phase == "aborted", eng3.phase)


# ─────────────────────── 4. 관전자 (11~12명 방) ───────────────────────
def lobby(members, spec=None, team100=None):
    return {"members": members,
            "gameConfig": {"isCustom": True,
                           "customTeam100": team100 or [],
                           "customTeam200": [],
                           "customSpectators": spec or []}}


def member(name, puuid=None, **kw):
    m = {"gameName": name, "puuid": puuid or ("pu_" + name)}
    m.update(kw)
    return m


def test_spectators():
    twelve = [member(n) for n in TEN] + [member("관전1"), member("관전2")]
    rows = ld.classify_members(lobby(twelve, spec=[{"puuid": "pu_관전1", "gameName": "관전1"},
                                                   {"puuid": "pu_관전2"}]))
    check("12명 방 — 관전 슬롯 2명을 관전자로 표시",
          [r["name"] for r in rows if r["spectator"]] == ["관전1", "관전2"])
    check("관전 슬롯을 제외하면 참가 후보 10명", len(ld.default_selection(rows)) == 10)

    rows2 = ld.classify_members(lobby([member(n) for n in TEN] + [member("관전1", isSpectator=True)]))
    check("isSpectator=true 도 관전자", [r["name"] for r in rows2 if r["spectator"]] == ["관전1"])

    rows3 = ld.classify_members(lobby([member(n) for n in TEN] + [member("관전1", role="SPECTATOR")]))
    check("role=SPECTATOR 도 관전자", [r["name"] for r in rows3 if r["spectator"]] == ["관전1"])

    rows4 = ld.classify_members(lobby([member(n) for n in TEN] + [member("관전1")],
                                      spec=["pu_관전1"], team100=[{"puuid": "pu_관전1"}]))
    check("팀 슬롯에 앉아 있으면 관전자 표시를 풀어 참가자로", not [r for r in rows4 if r["spectator"]])

    rows5 = ld.classify_members(lobby([member(n) for n in TEN]))
    check("10명 방은 관전자 없음 → 바로 시작 가능", ld.default_selection(rows5) == TEN)

    # 12명 방에서 호스트가 2번/3번을 관전자로 체크하면 참가 10명
    rows6 = ld.classify_members(lobby([member(n) for n in TEN] + [member("관전1"), member("관전2")]))
    picked = [r["name"] for r in rows6 if r["name"] not in ("김철수", "이영희")]
    check("표시가 없어도 호스트가 체크해 10명을 만들 수 있음", ld.selection_ready(len(rows6), len(picked)) is True)

    # 엔진은 확정된 10명만 안다 — 관전자 채팅은 무시
    eng = ld.DraftEngine(TEN, now=Clock())
    eng.start()
    eng.feed("관전1", "바위")
    eng.feed("관전2", "가위")
    check("확정 명단 밖(관전자) 채팅은 진행에 영향 없음", eng.phase == "rps" and not eng.rps_round)


def test_spectator_slots_merged():
    """2026-11-28 제보다 — members 에 빠진 관전 슬롯 인원·이름 빈 멤버가 목록에서 사라지지 않는지."""
    nine = [member(n) for n in TEN[:9]]

    # ① members 에 아예 없고 customSpectators 에만 있는 사람 → 관전자로 포함
    rows = ld.classify_members(lobby(nine, spec=[{"puuid": "pu_관전1", "summonerId": 111,
                                                   "gameName": "관전1#KR1"}]))
    names = [r["name"] for r in rows]
    check("members 에 없고 관전 슬롯에만 있어도 목록에 포함", "관전1" in names and len(rows) == 10, names)
    check("그 사람은 spectator=True (태그 #KR1 은 떼고 표시)",
          [r["name"] for r in rows if r["spectator"]] == ["관전1"])
    check("9명 팀 + 1명 관전 → 전원 체크하면 시작 가능(10명)",
          ld.selection_ready(len(rows), len(names)) is True and len(ld.default_selection(rows)) == 9)

    # ② members 의 gameName/summonerName 이 비고 displayName 만 있는 경우
    mem = nine + [{"puuid": "pu_관전2", "gameName": "", "summonerName": "", "displayName": "관전2"}]
    rows = ld.classify_members(lobby(mem, spec=[{"puuid": "pu_관전2"}]))
    check("gameName 비고 displayName 만 있어도 누락 없이 인식",
          [r["name"] for r in rows if r["spectator"]] == ["관전2"], [r["name"] for r in rows])

    # ③ members 쪽에는 이름이 아예 없고 customSpectators 에만 이름이 있는 경우 — 같은 사람을 한 줄로
    mem = nine + [{"puuid": "pu_관전3", "summonerId": 333}]
    rows = ld.classify_members(lobby(mem, spec=[{"puuid": "pu_관전3", "gameName": "관전3"}]))
    names = [r["name"] for r in rows]
    check("members 에는 이름이 없고 관전 슬롯에만 이름 → 관전 슬롯 이름으로 인식",
          "관전3" in names and names.count("관전3") == 1, names)
    check("이름 없는 빈 줄이 따로 생기지 않음", len(rows) == 10 and "" not in names, names)
    check("그 사람은 관전자로 표시", [r["name"] for r in rows if r["spectator"]] == ["관전3"])

    # ④ 같은 사람이 members·팀 슬롯·관전 슬롯에 같이 있어도 한 줄로 합치고 참가자로
    mem = nine + [member("관전4")]
    rows = ld.classify_members(lobby(mem,
                                     spec=[{"puuid": "pu_관전4", "gameName": "관전4"}],
                                     team100=[{"puuid": "pu_관전4", "gameName": "관전4"}]))
    names = [r["name"] for r in rows]
    check("members·팀·관전 슬롯 중복 → 한 줄로 합침", len(rows) == 10 and names.count("관전4") == 1, names)
    check("팀 슬롯에 앉아 있으면 참가자(spectator=False) 유지",
          not [r for r in rows if r.get("spectator")], [r for r in rows if r.get("spectator")])

    # ⑤ 팀 슬롯에만 있고 members 에 없는 사람도 빠지지 않는다
    rows = ld.classify_members(lobby(nine, team100=[{"puuid": "pu_팀원9", "gameName": "팀원9"}]))
    check("팀 슬롯에만 있는 사람도 참가자로 포함",
          "팀원9" in [r["name"] for r in rows] and not [r for r in rows if r.get("spectator")],
          [r["name"] for r in rows])

    # ⑥ 문자열 슬롯(puuid 문자열만 오는 형태)도 관전자로 잡는다
    rows = ld.classify_members(lobby(nine + [member("관전5")], spec=["pu_관전5"]))
    check("문자열 관전 슬롯(puuid)도 관전자로 표시",
          [r["name"] for r in rows if r["spectator"]] == ["관전5"], rows)

    # ⑦ 9명 팀 + 관전 2명 = 11명 방 → 관전 1명만 체크하면 10명 확정
    rows = ld.classify_members(lobby(nine,
                                     spec=[{"puuid": "pu_관전1", "gameName": "관전1"},
                                           {"puuid": "pu_관전2", "gameName": "관전2"}],
                                     team100=[{"puuid": "pu_관전1"}]))
    base = ld.default_selection(rows)                       # 팀 슬롯에 있는 관전1 만 참가자
    check("11명 방(팀 9 + 관전 2) — 전원이 rows 에 있고 참가 후보 10명",
          len(rows) == 11 and len(base) == 10, (len(rows), base))
    check("11명 방에서 관전자 1명만 빼면 시작 가능", ld.selection_ready(len(rows), len(base)) is True)

    # ⑧ 빈 슬롯(실제 로비는 빈 자리를 summonerId 0 / 빈 puuid 로 줄 수 있다)은 사람으로 세지 않는다
    empty = {"summonerId": 0, "puuid": "", "displayName": "", "gameName": ""}
    rows = ld.classify_members({"members": nine,
                               "gameConfig": {"customTeam100": [dict(empty), dict(empty)],
                                              "customTeam200": [dict(empty)],
                                              "customSpectators": [dict(empty), dict(empty)]}})
    check("빈 슬롯(summonerId 0·빈 puuid)은 사람으로 세지 않음",
          len(rows) == 9 and not [r for r in rows if r.get("spectator")], [r["name"] for r in rows])


def test_probe_names_via_lcu():
    """이름 없이 puuid/summonerId 만 온 사람을 probe_lobby 가 LCU 조회·채팅으로 채우는지."""
    nine = [member(n) for n in TEN[:9]]

    class FakeLcu:
        def __init__(self, lobby_obj, summoners=None, parts=None):
            self.lobby_obj = lobby_obj
            self.summoners = summoners or {}
            self.parts = parts or {}
            self.cid = ""
            self.asked = []
        def connect(self):
            return True
        def lobby(self):
            return self.lobby_obj
        def get(self, path):
            self.asked.append(path)
            return self.summoners.get(path)
        def chat_id(self):
            self.cid = "cid"
            return self.cid
        def participants(self):
            return self.parts

    # ① 소환사 조회(puuid) 로 이름을 얻는다
    lob = lobby(nine + [{"puuid": "pu_관전1"}], spec=[{"puuid": "pu_관전1"}])
    fake = FakeLcu(lob, summoners={"/lol-summoner/v2/summoners/puuid/pu_관전1":
                                   {"gameName": "관전1#KR1", "displayName": "관전1"}})
    info = ld.probe_lobby(fake)
    names = [r["name"] for r in info["rows"]]
    check("probe: puuid 만 있는 관전자도 목록에 들어간다", info["ok"] and len(info["rows"]) == 10, info)
    check("probe: 소환사 조회로 이름을 채운다", "관전1" in names, names)
    check("probe: 그 사람은 관전자 표시", [r["name"] for r in info["rows"] if r["spectator"]] == ["관전1"])
    check("probe: 참가 후보는 9명(관전자 제외)", info["candidates"] == TEN[:9], info["candidates"])

    # ② puuid 조회가 없으면 summonerId 조회로
    lob = lobby(nine + [{"summonerId": 222}], spec=[{"summonerId": 222}])
    fake = FakeLcu(lob, summoners={"/lol-summoner/v1/summoners/222": {"gameName": "관전2"}})
    info = ld.probe_lobby(fake)
    check("probe: summonerId 조회로 이름 보충", "관전2" in [r["name"] for r in info["rows"]], info["rows"])

    # ③ 소환사 조회가 실패하면 로비 채팅 참가자 명단으로
    lob = lobby(nine + [{"summonerId": 333}], spec=[{"summonerId": 333}])
    fake = FakeLcu(lob, parts={"333": "관전3"})
    info = ld.probe_lobby(fake)
    check("probe: 채팅 참가자 명단으로 이름 보충", "관전3" in [r["name"] for r in info["rows"]], info["rows"])

    # ④ 끝내 못 채워도 줄은 남긴다(인원이 모자라 보이지 않게)
    lob = lobby(nine + [{"summonerId": 444}], spec=[{"summonerId": 444}])
    info = ld.probe_lobby(FakeLcu(lob))
    names = [r["name"] for r in info["rows"]]
    check("probe: 이름을 못 얻어도 목록에서 빼지 않는다", len(info["rows"]) == 10 and any("이름 미확인" in n for n in names), names)


def test_engine_twelve_confirmed():
    """12명 방에서 관전 2명을 뺀 10명으로 돌린 전체 흐름."""
    eng = ld.DraftEngine(TEN, now=Clock())
    play_to_draft(eng)
    check("확정 10명으로 시작하면 번호는 8개", len(eng.roster) == 8)
    order = ["1", "2 3", "4 5", "6", "7"]
    caps = [eng._current_captain()]
    for tok in order:
        cap = eng._current_captain()
        eng.feed(cap, tok)
    check("관전자 2명이 빠진 10명도 5:5로 끝남",
          eng.phase == "done" and len(eng.teams["블루"]) == 5 and len(eng.teams["레드"]) == 5,
          (eng.phase, eng.teams))


# ─────────────────────── 4-1. 페이즈별 추천 ───────────────────────
STATS = {
    "맛동산장인유미": {"power": 3.2, "pos": "원딜", "tier": "T1", "games": 40, "wr": 0.55},
    "김철수": {"power": 3.0, "pos": "탑", "tier": "T2", "games": 30, "wr": 0.50},
    "이영희": {"power": 2.9, "pos": "정글", "tier": "T2", "games": 25, "wr": 0.52},
    "박민수": {"power": 3.1, "pos": "정글", "tier": "T1", "games": 28, "wr": 0.54},
    "최지훈": {"power": 2.6, "pos": "서폿", "tier": "T3", "games": 20, "wr": 0.48},
    "정수빈": {"power": 2.7, "pos": "원딜", "tier": "T3", "games": 18, "wr": 0.47},
    "한예린": {"power": 2.8, "pos": "미드", "tier": "T2", "games": 22, "wr": 0.51},
    "오도현": {"power": 2.5, "pos": "탑", "tier": "T3", "games": 15, "wr": 0.44},
    # 서하늘 — 클랜 기록 없음(추천 대상 아님)
}


def test_recommendations():
    cand = [(1, "맛동산장인유미"), (2, "서하늘")]
    rec = ld.recommend_picks(cand, STATS, filled_positions=["탑"])
    check("추천은 데이터 있는 후보 중에서만", [n for n, _w in rec] == [1] and len(rec) == 1, rec)
    check("추천 사유 = 빈 포지션 + 전투력 순위", rec[0][1] == "빈 포지션 원딜 · 전투력 1위", rec[0][1])

    flip = ld.recommend_picks([(1, "이영희"), (2, "최지훈")], STATS, filled_positions=["탑", "서폿"], limit=1)
    check("전투력이 낮아도 팀의 빈 포지션을 체우면 위로", flip[0][0] == 1 and "빈 포지션 정글" in flip[0][1], flip)
    nofill = ld.recommend_picks([(1, "이영희"), (2, "최지훈")], STATS, filled_positions=["탑", "서폿", "정글"], limit=1)
    check("빈 포지션이 없으면 전투력 순서로", nofill[0][0] == 1 and nofill[0][1] == "전투력 1위", nofill)
    check("데이터가 하나도 없으면 추천하지 않음", ld.recommend_picks([(1, "서하늘")], STATS, []) == [])
    check("2명 뽑는 차례는 1~2순위까지", len(ld.recommend_picks([(i + 1, n) for i, n in enumerate(TEN)], STATS, [], limit=2)) == 2)

    # 엔진: 차례마다 추천이 바뀌는지 — 포지션이 차면 그 포지션 추천이 사라진다
    eng = ld.DraftEngine(TEN, now=Clock(), stats=STATS)
    play_to_draft(eng)                       # 블루 팀장 = 김철수(탑)
    rec_of = lambda e: [ln for ln in e.lines if ln.startswith("★추천")][-1]
    turn1 = rec_of(eng)
    check("추천은 로비 채팅이 아니라 진행창에만", "★" not in eng.sent[-1] and "★" in turn1, (eng.sent[-1], turn1))
    check("첫 추천 — 원딜 1순위(맛동산장인유미)", "1.맛동산장인유미[빈 포지션 원딜 · 전투력 1위]" in turn1, turn1)
    check("데이터 없는 후보에는 ★가 붙지 않음", "8.서하늘[" not in turn1)

    eng.feed(eng._current_captain(), "1")    # 블루 → 맛동산(원딜)
    red_turn = rec_of(eng)
    check("후 팀장 차례 — 정글은 이미 있으니 보너스 없는 박민수는 추천 제외",
          "2.박민수[" not in red_turn, red_turn)
    check("후 팀장 추천은 빈 포지션 기준(미드·원딜)",
          "5.한예린[빈 포지션 미드" in red_turn and "4.정수빈[빈 포지션 원딜" in red_turn, red_turn)

    eng.feed(eng._current_captain(), "3 4")  # 레드 → 박민수·최지훈
    blue_turn = rec_of(eng)
    check("블루 다음 차례 — 남은 인원·빈 포지션에 맞춰 추천이 바뀜",
          "2.박민수[빈 포지션 정글 · 전투력 1위]" in blue_turn, blue_turn)


# ─────────────────────── 5. LCU 응답·실행기 구조 ───────────────────────
def test_lcu_shapes():
    class FakeClient:
        def __init__(self, lobby_obj, msgs):
            self.lobby_obj = lobby_obj
            self.msgs = msgs
            self.sent = []
            self.cid = "cid"
        def connect(self):
            return True
        def lobby(self):
            return self.lobby_obj
        def me(self):
            return {"id": "me", "gameName": "맛동산장인유미"}
        def chat_id(self):
            return self.cid
        def messages(self):
            return list(self.msgs)
        def participants(self):
            return {"id1": "김철수", "id2": "이박민수".replace("이", "")}
        def send(self, text):
            self.sent.append(text)
            return True

    lob = lobby([member(n) for n in TEN] + [member("관전1", isSpectator=True)])
    fake = FakeClient(lob, [
        {"id": "m0", "type": "chat", "fromId": "id1", "body": "지난 이야기"},
        {"id": "m1", "type": "chat", "fromId": "id2", "body": "바위"},
    ])
    runner = ld.DraftRunner(client=fake, interval=0.01, names=TEN)
    runner.start()
    for _ in range(200):
        if not runner.alive():
            break
        import time as _t
        _t.sleep(0.01)
    st = runner.status()
    check("실행기: 확정 명단으로 시작하고 엔진이 돌았다", st["members"] == TEN and st["phase"] in ("rps", "side", "done"))
    check("실행기: 시작 전 대화(히스토리)는 먹이지 않음", st["phase"] == "rps")
    check("실행기: 로비에 카운트를 보냈다", any("가위바위보" in s for s in fake.sent))
    check("실행기: 상태 조회에 단계·명단·기록이 있다",
          set(("phase", "lines", "teams", "remaining", "error")) - set(st) == set())

    runner.abort("테스트 종료")
    for _ in range(100):
        if not runner.alive():
            break
        import time as _t
        _t.sleep(0.01)
    check("실행기: 중단하면 스레드가 멈춘다", not runner.alive())


# ──────────── 6. 호스트 본인 채팅 · LCU 발신자 식별 (2026-11-29 제보) ────────────
#   "가위바위보 채팅쳐도 인식을 못하네?" — 내전진행을 누른 본인 채팅이 전부 버려지던 버그.
ME = TEN[0]          # 맛동산장인유미 — 분석기를 켜고 '내전진행'을 누른 호스트


class EchoLcu:
    """로비 채팅을 닮은 LCU 클라이언트 — 보낸 말이 곧바로 채팅 목록에 되돌아온다(실제 롤과 같다)."""

    def __init__(self, me, my_id, parts, echo=True, my_puuid=""):
        self._me = me
        self.my_id = my_id
        self.my_puuid = my_puuid
        self.parts = parts
        self.echo = echo
        self.msgs = []
        self.sent = []
        self.cid = "cid"

    def connect(self):
        return True

    def me(self):
        return {"id": self.my_id, "puuid": self.my_puuid, "gameName": self._me}

    def chat_id(self):
        return self.cid

    def chat_types(self):
        return "groupchat:" + str(self.cid)

    def messages(self):
        return list(self.msgs)

    def participants(self):
        return ld.chat_participant_names(self.parts) if isinstance(self.parts, list) else dict(self.parts)

    def send(self, text):
        self.sent.append(text)
        if self.echo:                    # 내가 보낸 안내문이 내 이름으로 채팅 목록에 다시 나온다
            self.msgs.append({"id": f"bot{len(self.msgs)}", "type": "chat", "body": text,
                              "fromId": self.my_id, "fromPid": "pid-1@kr.pvp.net",
                              "fromSummonerName": self._me})
        return True

    def say(self, from_id, body, name=None, **ids):
        m = {"id": f"m{len(self.msgs)}", "type": "chat", "body": body}
        if from_id:
            m["fromId"] = from_id
        if name:
            m["fromSummonerName"] = name
        m.update(ids)
        self.msgs.append(m)
        return m


def manual_runner(client, names, clk=None):
    """스레드 없이 _pump 를 직접 돌리는 실행기 — _run 이 하던 초기화만 옮겨 온다."""
    r = ld.DraftRunner(client=client, interval=0.01, names=names)
    mine = client.me()
    r._me = str(mine.get("gameName") or "")
    r._my_id = str(mine.get("id") or "")
    r._my_puuid = str(mine.get("puuid") or getattr(client, "my_puuid", "") or "")
    r.engine = ld.DraftEngine(names, send=r._chat_send, now=clk or Clock())
    r.engine.start()
    r._pump()                            # 첫 폴링 = 시작 전 대화 프라임
    return r


def record_feed(runner):
    """엔진에 실제로 들어간 (발신자, 본문) 을 모은다."""
    fed = []
    orig = runner.engine.feed

    def rec(who, body):
        fed.append((who, body))
        orig(who, body)

    runner.engine.feed = rec
    return fed


def test_host_own_chat():
    parts = {f"id{i + 1}": n for i, n in enumerate(TEN)}
    c = EchoLcu(ME, "id1", parts)
    r = manual_runner(c, TEN)
    fed = record_feed(r)

    check("봇 안내문 에코(시작 전 히스토리)는 엔진에 먹이지 않음", fed == [], fed)
    check("봇이 보낸 문구는 에코를 받으면 기억에서 지운다", r._bot_sent == [], r._bot_sent)

    c.say("id1", "ㅉㅉㅉㅉ")                     # 호스트 본인이 직접 친 가위
    r._pump()
    check("호스트 본인 채팅이 엔진에 들어간다", (ME, "ㅉㅉㅉㅉ") in fed, fed)
    check("한 명만 냈으면 아직 팀장 확정 전", r.engine.phase == "rps" and not r.engine.captains)

    c.say("id2", "ㅂㅂㅂㅂ")                     # 김철수의 보 — 호스트 가위가 이긴다
    r._pump()
    check("호스트가 낸 가위도 인식돼 판정이 끝난다",
          r.engine.captains == [ME, TEN[1]] and r.engine.phase == "side",
          (r.engine.captains, r.engine.phase))

    c.say("id1", "선")                          # 호스트(승자)가 선
    r._pump()
    check("호스트가 친 '선' 인식", r.engine.phase == "color" and r.engine.seon == ME,
          (r.engine.phase, r.engine.seon))

    c.say("id1", "블루")                         # 호스트가 진영
    r._pump()
    check("호스트가 친 '블루' 인식 → 지명 시작",
          r.engine.phase == "draft" and r.engine.seon_color == "블루" and len(r.engine.roster) == 8,
          (r.engine.phase, r.engine.seon_color))

    # 지명 차례 — 호스트가 팀장이면 본인이 친 번호도 들어가야 한다
    cap = r.engine._current_captain()
    who_id = "id1" if cap == ME else [k for k, v in parts.items() if v == cap][0]
    c.say(who_id, "3")
    r._pump()
    check("지명 차례에 본인이 친 '3' 도 인식", 3 in r.engine.taken, (cap, r.engine.taken))


def test_participant_ids():
    ps = [
        {"id": "111", "pid": "pid-1@kr.pvp.net", "puuid": "pu-1-uuid", "summonerId": 111,
         "gameName": "맛동산장인유미", "gameTag": "KR1"},
        {"pid": "pid-2@kr.pvp.net", "puuid": "pu-2", "summonerId": 222, "gameName": "김철수"},
        {"id": "333", "name": "이영희"},
        {"lol": {"gameName": "박민수"}, "puuid": "pu-4"},
        {"id": "", "gameName": ""},
    ]
    m = ld.chat_participant_names(ps)
    check("id·pid·puuid·summonerId·'@' 앞까지 전부 한 닉네임으로 매핑",
          all(m.get(k) == "맛동산장인유미"
              for k in ("111", "pid-1", "pid-1@kr.pvp.net", "pu-1-uuid")), m)
    check("gameTag 가 있어도 닉네임은 gameName", m.get("pid-2") == "김철수" and m.get("pu-2") == "김철수", m)
    check("id 없이 name 만 있는 참가자도 매핑", m.get("333") == "이영희", m)
    check("lol 안에만 gameName 이 있어도 매핑", m.get("pu-4") == "박민수", m)
    check("이름 없는 참가자는 매핑하지 않음", "" not in m and len(m) >= 9, m)

    c = ld.LcuClient()
    c.cid = "cid"
    c.get = lambda path: ps               # LCU 응답을 그대로 준다
    got = ld.LcuClient.participants(c)
    check("LcuClient.participants 도 식별자 전부를 매핑",
          got.get("pu-1-uuid") == "맛동산장인유미" and got.get("pid-2@kr.pvp.net") == "김철수", got)


def test_pump_sender_ids():
    """fromPid('@' 접미사)·puuid·fromSummonerName 만 있는 LCU 메시지도 발신자를 찾는지."""
    raw = [{"id": "id1", "pid": "pid-1@kr.pvp.net", "summonerId": 111, "gameName": ME},
           {"pid": "pid-2@kr.pvp.net", "summonerId": 222, "gameName": TEN[1]},
           {"puuid": "pu-3", "summonerId": 333, "gameName": TEN[2]}]
    c = EchoLcu(ME, "id1", raw, echo=False)
    r = manual_runner(c, TEN)
    fed = record_feed(r)

    c.say(None, "바위", fromPid="pid-2@kr.pvp.net")          # fromId 없음 · '@' 접미사
    c.say(None, "가위", fromPid="pu-3")                       # fromPid 가 puuid 모양으로
    c.say(None, "보", name=TEN[3] + "#KR1")                  # 식별자 없이 fromSummonerName 만
    r._pump()
    check("fromPid('@' 포함) 로 발신자 식별", (TEN[1], "바위") in fed, fed)
    check("fromPid 가 puuid 모양이어도 발신자 식별", (TEN[2], "가위") in fed, fed)
    check("fromSummonerName 만 와도 발신자 식별(#태그 무시)", (TEN[3], "보") in fed, fed)

    # 명단에 없고 이름도 없는 줄은 버린다(디버그 로그는 한 번만)
    c.say(None, "ㅋㅋ", fromPid="pid-외부인@kr.pvp.net")
    r._pump()
    check("발신자를 못 찾는 줄은 건너뛰고 로그를 한 번만 남김",
          not [x for x in fed if x[1] == "ㅋㅋ"] and any(k.startswith("who-") for k in r._dbg_once), r._dbg_once)


def test_host_self_by_summoner_id():
    """참가자 명단에 내가 없고 fromSummonerName 도 비어 있어도 내 소환사 ID 로 내 채팅을 알아본다."""
    c = EchoLcu(ME, "111", {"id2": TEN[1]}, echo=False)
    r = manual_runner(c, TEN)
    fed = record_feed(r)
    c.say(None, "ㅉㅉㅉㅉ", fromSummonerId=111)
    r._pump()
    check("내 소환사 ID 만으로 내 채팅 인식", (ME, "ㅉㅉㅉㅉ") in fed, fed)


def test_bot_echo_filter():
    r = ld.DraftRunner(client=EchoLcu(ME, "id1", {}), names=TEN)
    r._me = ME
    r._remember_bot_text("3")
    r._remember_bot_text("3")
    check("봇이 같은 문구를 두 번 보내면 두 번까지 에코로 봄",
          (r._take_bot_echo(" 3 "), r._take_bot_echo("3"), r._take_bot_echo("3")) == (True, True, False))
    r._bot_sent[:] = [(time.monotonic() - 999.0, "2")]
    check("만료된 봇 문구는 에코로 보지 않음 — 호스트가 직접 친 같은 말은 먹인다",
          r._take_bot_echo("2") is False)


def test_groupchat_messages():
    """[2026-11-29 사장님 제보] 커스텀 로비(MUC) 채팅은 type='groupchat' — 예전엔 전부 걸러져
    'ㅉ'·'찌'를 아예 감지하지 못했다. 시스템·정보 줄만 빠지고 나머지는 다 먹여야 한다."""
    parts = {f"id{i + 1}": n for i, n in enumerate(TEN)}
    c = EchoLcu(ME, "id1", parts)

    def say(mtype, from_id, body):
        m = c.say(from_id, body)
        if mtype is not None:
            m["type"] = mtype
        return m

    # 시작 전에 쌓여 있던 시스템 줄·대화는 먹이지 않는다(프라임)
    say("system", None, "맛동산장인유미 님이 로비에 참가했습니다")
    say("groupchat", "id2", "ㅉㅉㅉㅉ")
    r = manual_runner(c, TEN)                 # 첫 _pump = 프라임
    fed = record_feed(r)
    check("시작 전 groupchat 히스토리·시스템 줄은 먹이지 않음", fed == [], fed)

    say("system", None, "김철수 님이 로비에 참가했습니다")
    say("information", None, "대기 중")
    r._pump()
    check("system·information 줄은 사용자 채팅이 아님", fed == [], fed)

    say("groupchat", "id1", "ㅉ")           # 호스트 — 초성 가위
    say("groupchat", "id2", "ㅂ")            # 김철수 — 초성 보
    r._pump()
    check("type='groupchat' 'ㅉ'·'ㅂ' 채팅이 엔진에 들어간다", (ME, "ㅉ") in fed and (TEN[1], "ㅂ") in fed, fed)
    check("groupchat 채팅으로 가위바위보 판정 완료",
          r.engine.captains == [ME, TEN[1]] and r.engine.phase == "side",
          (r.engine.captains, r.engine.phase))

    say("groupchat", "id1", "찌")           # 이번 판정이 끝나 '찌'는 무시돼야 한다(이미 팀장 확정)
    say("groupchat", "id1", "선")
    r._pump()
    check("groupchat '선' 인식", r.engine.phase == "color" and r.engine.seon == ME,
          (r.engine.phase, r.engine.seon))

    say("groupchat", "id1", "레드")          # 진영은 선(호스트)이 고른다
    r._pump()
    check("groupchat '레드' 인식 → 지명 시작",
          r.engine.phase == "draft" and r.engine.seon_color == "레드" and len(r.engine.roster) == 8,
          (r.engine.phase, r.engine.seon_color))

    cap = r.engine._current_captain()
    who_id = "id1" if cap == ME else [k for k, v in parts.items() if v == cap][0]
    say("groupchat", who_id, "3")
    r._pump()
    check("groupchat 번호 지목 '3' 인식", 3 in r.engine.taken, (cap, r.engine.taken))

    # 예전 동작(chat·type 없음)도 그대로 살아 있어야 한다
    say("chat", "id2", "가위")
    say(None, "id2", "바위")
    r._pump()
    check("type='chat'·type 없음 메시지도 계속 통과", (TEN[1], "가위") in fed and (TEN[1], "바위") in fed, fed)


def test_host_self_by_puuid():
    """커스텀 로비 메시지는 발신자를 puuid 로만 주기도 한다 — summonerId 가 아닌 puuid 로도 내 채팅을 알아본다."""
    c = EchoLcu(ME, "111", {"id2": TEN[1]}, echo=False, my_puuid="pu-me-1111")
    r = manual_runner(c, TEN)
    fed = record_feed(r)
    c.say(None, "ㅉ", fromPid="pu-me-1111")
    r._pump()
    check("puuid(fromPid)만으로 내 채팅 인식", (ME, "ㅉ") in fed, fed)
    c.say(None, "ㅁ", fromPid="pu-me-1111@kr.pvp.net")
    r._pump()
    check("puuid 에 '@도메인' 이 붙어도 인식", (ME, "ㅁ") in fed, fed)
    c.say(None, "보", fromSummonerId=111)
    r._pump()
    check("summonerId 기반 인식도 유지", (ME, "보") in fed, fed)

    c2 = EchoLcu(ME, "", {"id2": TEN[1]}, echo=False, my_puuid="pu-me-1111")
    r2 = manual_runner(c2, TEN)
    c2.say(None, "ㅉ", fromPid="pu-me-1111")
    r2._my_id = ""                                  # summonerId 를 못 읽은 경우
    fed2 = record_feed(r2)
    r2._pump()
    check("summonerId 없이 puuid 만 있어도 내 채팅 인식", (ME, "ㅉ") in fed2, fed2)


def test_chat_id_sec_pvp_fallback():
    """multiUserChatId·type(customGame/lobby) 이 안 잡혀도 대화방 id 로 로비 채팅방을 찾는다."""
    def client(lobby, convs):
        c = ld.LcuClient()

        def get(path):
            if path == "/lol-lobby/v2/lobby":
                return lobby
            if path == "/lol-chat/v1/conversations":
                return convs
            return None
        c.get = get
        return c

    muc = {"id": "0055e8a1-7d3c-4a7e-9f4b-1c2d3e4f5a6b@sec.pvp.net", "type": "groupchat"}
    c = client({}, [{"id": "friend-1", "type": "friend"}, muc])
    check("sec.pvp.net 대화방 id 로 로비 채팅방 폴백", c.chat_id() == muc["id"], c.cid)
    check("폴백 후 대화방 목록을 진단용으로 남긴다", "sec.pvp.net" in c.chat_types(), c.chat_types())

    custom = {"id": "custom-1", "type": "customGame"}
    c2 = client({}, [{"id": "friend-1", "type": "friend"}, muc, custom])
    check("customGame 이 있으면 그 방을 먼저 쓴다", c2.chat_id() == "custom-1", c2.cid)

    lid = "6a0f2c3d-1111-2222-3333-444455556666@sec.pvp.net"
    c3 = client({"multiUserChatId": lid}, [{"id": "x-other@sec.pvp.net", "type": "groupchat"}, {"id": lid, "type": "groupchat"}])
    check("multiUserChatId 가 맞는 방을 최우선", c3.chat_id() == lid, c3.cid)

    c4 = client({}, [{"id": "friend-1", "type": "friend"}])
    check("로비 방이 없으면 빈 값(친구 대화방은 쓰지 않음)", c4.chat_id() == "", c4.cid)


def test_debug_notes_in_lines():
    """창모드 .exe 에는 stdout 이 없다 — 진단은 진행 로그창(engine.lines)에도 남아야 한다."""
    sent = []
    r = ld.DraftRunner(client=EchoLcu(ME, "id1", {}), names=TEN)
    r.engine = ld.DraftEngine(TEN, send=sent.append)
    r.engine.start()
    r._debug_once("no-cid", "로비 채팅방 ID를 못 찾았습니다 — 채팅을 읽지 못해 진행이 안 됩니다")
    r._debug_once("no-cid", "같은 경고는 두 번 남기지 않는다")
    notes = [x for x in r.engine.lines if x.startswith("[진단]")]
    check("진단이 진행 로그창에 한 줄 남는다", len(notes) == 1 and "채팅방 ID" in notes[0], notes)
    check("진단은 로비 채팅으로 보내지 않는다", not [x for x in sent if "[진단]" in x], sent)


def test_debug_no_cid_includes_conv_types():
    """채팅방을 못 잡았을 때 어떤 대화방이 보이는지 진단에 적는다(현장 디버깅용)."""
    c = EchoLcu(ME, "id1", {})
    c.cid = ""
    c.chat_id = lambda: ""
    c.chat_types = lambda: "friend:abc, groupchat:0055e8a1-7d3c"
    r = ld.DraftRunner(client=c, interval=0.01, names=TEN)
    r.engine = ld.DraftEngine(TEN, send=lambda _t: None)
    r.engine.start()
    r._pump()
    notes = [x for x in r.engine.lines if x.startswith("[진단]")]
    check("no-cid 진단에 보이는 대화방 목록이 붙는다",
          bool(notes) and "groupchat:0055e8a1" in notes[0], notes)


def test_transient_pump_errors():
    """[2026-12-01 제보] 로비 조회가 네트워크 순단으로 한 번 던졌다고 진행 중이던 드래프트가 통째로 날아갔다.
    일시적 실패는 다음 틱에 다시 시도하고, PUMP_FAIL_MAX 회 **연속** 실패에만 error 로 접는다."""
    parts = {f"id{i + 1}": n for i, n in enumerate(TEN)}

    class FlakyLcu(EchoLcu):
        """messages() 가 정해진 횟수만큼(또는 계속) 네트워크 오류를 던지는 로비."""

        def __init__(self, fail_times=0, fail_always=False):
            EchoLcu.__init__(self, ME, "id1", parts, echo=False)
            self.fail_left = fail_times
            self.fail_always = fail_always
            self.calls = 0

        def messages(self):
            self.calls += 1
            if self.fail_always:
                raise ConnectionResetError("peer reset by peer")
            if self.fail_left > 0:
                self.fail_left -= 1
                raise OSError("lcu connection aborted")
            return EchoLcu.messages(self)

    def wait_for(fn, n=400):
        for _ in range(n):
            if fn():
                return True
            time.sleep(0.01)
        return False

    # ① 짧은 순단(2틱)은 세션을 죽이지 않고, 그 사이 쌓인 채팅도 복구 후에 먹인다
    c = FlakyLcu(fail_times=0)
    r = ld.DraftRunner(client=c, interval=0.01, names=TEN)
    r.start()
    check("순단 시험: 엔진이 가위바위보 단계까지 뜨다", wait_for(lambda: r.engine is not None and r.engine.phase == "rps"),
          r.status())
    c.fail_left = 2
    c.say("id1", "ㅉㅉㅉㅉ")
    c.say("id2", "ㅂㅂㅂㅂ")
    check("2틱 순단을 견디고 판정까지 이어진다(phase 그대로 rps→side)",
          wait_for(lambda: r.engine.phase == "side"),
          (r.status().get("phase"), r.status().get("error")))
    check("순단 시험: 성공하면 실패 카운터가 0으로 되돌아간다", r._pump_fail == 0 and not r.error, (r._pump_fail, r.error))
    check("순단 시험: 실패는 진행 로그창에 진단으로 한 번 남는다", any(k.startswith("pump-") for k in r._dbg_once), r._dbg_once)
    r.abort("테스트 종료")
    wait_for(lambda: not r.alive())

    # ② 짧게 끊겼다 붙으면 계속 돈다(PUMP_FAIL_MAX-1 회 연속 실패 후 성공)
    c2 = FlakyLcu(fail_times=ld.DraftRunner.PUMP_FAIL_MAX - 1)
    r2 = ld.DraftRunner(client=c2, interval=0.01, names=TEN)
    r2.start()
    check("%d회 연속 실패까지는 살아 있다" % (ld.DraftRunner.PUMP_FAIL_MAX - 1),
          wait_for(lambda: r2._pump_fail == 0 and c2.calls > ld.DraftRunner.PUMP_FAIL_MAX + 1),
          (r2._pump_fail, c2.calls, r2.status()))
    check("%d회 실패 뒤에도 error 가 아니다" % (ld.DraftRunner.PUMP_FAIL_MAX - 1),
          r2.status().get("phase") != "error" and not r2.error, r2.status())
    r2.abort("테스트 종료")
    wait_for(lambda: not r2.alive())

    # ③ 계속 끊긴 채 PUMP_FAIL_MAX 회 연속 실패하면 그때만 error 로 접는다(무한 재시도 금지)
    c3 = FlakyLcu(fail_always=True)
    r3 = ld.DraftRunner(client=c3, interval=0.01, names=TEN)
    r3.start()
    check("계속 실패하면 PUMP_FAIL_MAX 틱에서 멈춘다",
          wait_for(lambda: not r3.alive(), n=800), (c3.calls, r3._pump_fail, r3.status()))
    st = r3.status()
    check("그때만 phase=error · 사유에 '연속 실패'와 원인 예외가 남는다",
          st.get("phase") == "error" and "연속 실패" in st.get("error", "")
          and "ConnectionResetError" in st.get("error", ""), st)
    check("실패가 %d회를 넘겨 계속 돌지 않았다" % ld.DraftRunner.PUMP_FAIL_MAX,
          c3.calls <= ld.DraftRunner.PUMP_FAIL_MAX + 1, c3.calls)


def test_compile():
    import tempfile
    tmp = tempfile.mkdtemp()
    for path in (MOD, os.path.join(ROOT, "desktop", "squad_analyzer.py"),
                 os.path.join(ROOT, "desktop", "theme_ui_test.py")):
        try:
            py_compile.compile(path, doraise=True, cfile=os.path.join(tmp, os.path.basename(path) + "c"))
            check("py_compile " + os.path.basename(path), True)
        except Exception as e:
            check("py_compile " + os.path.basename(path), False, e)


def test_jieut_scissors():
    """[2026-12-07 2차 제보] Da capo 가 'ㅈㅈㅈ'·'ㅈㅈ' 를 쳤는데 인식 못함 — Shift 없이 친 ㅉ 도 가위."""
    check("'ㅈㅈㅈ' = 가위", ld.parse_rps("ㅈㅈㅈ") == "가위", ld.parse_rps("ㅈㅈㅈ"))
    check("'ㅈ' = 가위", ld.parse_rps("ㅈ") == "가위")
    check("'ㅈㅁ' 처럼 섞이면 무효", ld.parse_rps("ㅈㅁ") is None)
    e = ld.DraftEngine(["Da capo", "쭌 생", "x", "y"], now=Clock())
    e.start()
    e.feed("Da capo", "ㅈㅈㅈ")
    e.feed("쭌 생", "ㅁㅁㅁㅁ")
    check("Da capo 'ㅈㅈㅈ' vs 쭌생 'ㅁ' → 쭌생 승", e.winner == "쭌 생" and e.phase == "side", (e.winner, e.phase))


def test_real_lobby_1207():
    """[2026-12-07 사장님 제보 "3,2,1하고 ㅉㅉㅉ ㅁㅁㅁ 외쳐도 전혀 감지를 못해"] — 실제 로비 채팅 모양 그대로.
    fromSummonerId=0 · fromId/fromPid='{puuid}@kr1.pvp.net' · type='groupchat' · 방장(우 거)은 관전 슬롯."""
    ME = "cac75d28"
    P = {"cac75d28": "맛동산장인  유미", "1a69a4f5": "좌 거", "7e2bfe82": "우 거", "e25a31d2": "난 오늘만 살아",
         "b5380629": "Siah K", "631ea04d": "덜맞았네", "72e917d7": "한 입", "707f68d4": "반 가",
         "6a4f5512": "브론즈장인신지드", "a7fe1bb4": "맨헤라공원팬티도둑"}
    msgs, n = [], [0]

    def say(pu, b):
        n[0] += 1
        msgs.append({"body": b, "fromId": pu + "@kr1.pvp.net", "fromPid": pu + "@kr1.pvp.net",
                     "fromPuuid": pu, "fromSummonerId": 0, "id": f"179665291{n[0]:04d}:1", "type": "groupchat"})

    class C:
        cid = "31997d0f@lol-pre-game.kr1.pvp.net"

        def chat_id(self):
            return self.cid

        def messages(self):
            return list(msgs)

        def participants(self):
            return ld.chat_participant_names([{"gameName": v, "gameTag": "KR1", "id": k + "@kr1.pvp.net",
                                               "pid": k + "@kr1.pvp.net", "puuid": k, "summonerId": 0, "name": ""}
                                              for k, v in P.items()])

        def send(self, t):
            say(ME, t)
            return True

    names = [v for k, v in P.items() if k not in ("7e2bfe82", "a7fe1bb4")]   # 기본 선택: 관전 슬롯 둘 제외
    r = ld.DraftRunner(client=C(), names=names)
    r._me, r._my_puuid = "맛동산장인  유미", "cac75d28"
    r.engine = ld.DraftEngine(names, send=r._chat_send)
    r.engine.start()
    r._pump()
    say(ME, "ㅉㅉㅉㅉㅉ")
    r._pump()
    check("12/07 호스트 'ㅉㅉㅉㅉㅉ' 1/2 로 받음", r.engine.rps_round == [("맛동산장인  유미", "가위")], r.engine.rps_round)
    check("12/07 받은 손을 채팅에 바로 알림(손 모양은 숨김)",
          "✋ 맛동산장인유미 (1/2)" in r.engine.sent, r.engine.sent[-2:])
    say("7e2bfe82", "ㅃ")
    r._pump()
    check("12/07 관전 슬롯 방장 손은 안 받음", len(r.engine.rps_round) == 1, r.engine.rps_round)
    check("12/07 안 받은 이유가 진행창에 남음", any("우 거" in ln and "[진단]" in ln for ln in r.engine.lines),
          r.engine.lines[-3:])
    say("1a69a4f5", "ㅁㅁㅁㅁㅁ")
    r._pump()
    check("12/07 좌 거 'ㅁㅁㅁㅁㅁ' → 팀장 확정",
          r.engine.phase == "side" and r.engine.captains == ["좌 거", "맛동산장인  유미"],
          (r.engine.phase, r.engine.captains))
    say("7e2bfe82", "2팀 23:14 ㅎㅌ\n블루 : \n레드 :")        # 방장이 적는 방 번호 줄
    say("1a69a4f5", "선")
    r._pump()
    say("1a69a4f5", "블루")
    r._pump()
    head = r.engine.sent[-1].split("\n")
    check("12/07 판 머리 'N팀' 은 로비 채팅의 방 번호를 따름", head[0].startswith("2팀 "), head[:2])
    check("12/07 판 이름은 띄어쓰기 없이", head[1] == "블루 좌거" and head[2] == "레드 맛동산장인유미", head[:3])


# ─────────────────────── 2026-12-10 붙여 친 번호 · 종료 결과 ───────────────────────
def test_digit_run_and_result():
    check("'15' → 1·5 (8명 명단)", ld.expand_digit_run("15", 8) == ["1", "5"])
    check("'15번' 도 1·5", ld.expand_digit_run("15번", 8) == ["1", "5"])
    check("범위 안 숫자는 그대로", ld.expand_digit_run("5", 8) == ["5"])
    check("'10'(0 포함)·'11'(같은 자리)·'19'(9 범위 밖) 은 안 나눔",
          (ld.expand_digit_run("10", 8), ld.expand_digit_run("11", 8), ld.expand_digit_run("19", 8))
          == (["10"], ["11"], ["19"]))
    check("이름 토큰은 손대지 않음", ld.expand_digit_run("맛장유", 8) == ["맛장유"])

    eng = ld.DraftEngine(TEN, now=Clock())
    play_to_draft(eng)
    eng.feed(TEN[1], "1")                         # 선 1명
    eng.feed(TEN[2], "23")                        # 후 2명 — 붙여서
    check("후 팀장 '23' → 2번·3번 두 명", eng.teams["레드"] == [TEN[2], TEN[3], TEN[4]], eng.teams["레드"])
    check("'23' 에 '없음' 안내가 안 나감", not any("없음" in x for x in eng.sent[-3:]), eng.sent[-3:])
    eng.feed(TEN[1], "45")
    eng.feed(TEN[2], "67")
    check("붙여 친 번호만으로 끝까지 진행", eng.phase == "done", eng.phase)
    res = eng.result()
    check("결과: 블루/레드 5명씩 · 시각 HH:MM",
          len(res["blue"]) == 5 and len(res["red"]) == 5 and len(res["time"]) == 5 and res["time"][2] == ":", res)
    check("결과 판 = 로비에 보낸 마지막 판", res["board"] == eng.sent[-1], (res["board"], eng.sent[-1]))

    e1 = ld.DraftEngine(TEN, now=Clock())
    play_to_draft(e1)
    e1.feed(TEN[1], "1")
    e1.feed(TEN[2], "15")                         # 2명 차례에 1번(이미 뽑힘)+5번
    check("이미 뽑힌 번호가 섞인 '15' → 5번만 + 뽑힘 안내",
          e1.teams["레드"] == [TEN[2], dict(e1.roster)[5]] and any("1번 이미 뽑힘" in x for x in e1.sent), (e1.teams, e1.sent[-3:]))

    e2 = ld.DraftEngine(TEN, now=Clock())
    e2.team_no = "1"
    play_to_draft(e2)
    check("방 번호를 배웠으면 결과에 team_no", e2.result()["team_no"] == "1")


# ─────────────────────── 2026-12-11 게임 방식(형탐·동탐·조율) ───────────────────────
def test_game_mode():
    check("방식 세 가지", ld.GAME_MODES == ("형탐", "동탐", "조율"))
    e = ld.DraftEngine(TEN, now=Clock())
    e.team_no, e.mode, e.board_time = "1", "형탐", "22:00"
    check("머리 = '1팀 형탐 22:00'", e.board_head() == "1팀 형탐 22:00", e.board_head())
    check("결과에 mode", e.result()["mode"] == "형탐")
    e.team_no = ""
    check("팀 모르면 '형탐 22:00'", e.board_head() == "형탐 22:00", e.board_head())
    e.mode = ""
    check("방식 안 고르면 예전처럼 '22:00'", e.board_head() == "22:00", e.board_head())

    r = ld.DraftRunner(client=object(), names=TEN)
    check("엔진 전에 눌러도 기억", r.set_mode("동탐") == "동탐" and r.status()["mode"] == "동탐")
    check("없는 방식은 무시", r.set_mode("아무거나") == "동탐")
    check("같은 걸 또 누르면 해제", r.set_mode("동탐") == "" and r.status()["mode"] == "")
    r.set_mode("조율")
    r.engine = ld.DraftEngine(TEN, now=Clock())
    r.engine.mode = r.mode
    check("엔진 생긴 뒤 바꾸면 엔진에도", r.set_mode("형탐") == "형탐" and r.engine.mode == "형탐")
    r.engine.phase = "done"
    # 📋 [2026-12-13] 기록은 진행자가 버튼으로 올린다 — 판이 끝나도 올리기 전까지는 바꿀 수 있다
    check("판이 끝나도 올리기 전엔 바뀜", r.set_mode("조율") == "조율" and r.engine.mode == "조율")
    r.rec_sent = True
    check("기록을 올린 뒤에는 안 바뀜", r.set_mode("형탐") == "조율" and r.engine.mode == "조율")


def test_runner_on_done():
    got = []

    class _Eng:
        phase = "done"
        def result(self):
            return {"blue": ["a"], "red": ["b"]}

    r = ld.DraftRunner(client=object(), names=["a", "b", "c"], on_done=got.append)
    r.engine = _Eng()
    # _run 의 finally 부분만 흉내 — connect 실패로 바로 끝나는 경우엔 호출되면 안 된다
    class _C:
        def connect(self):
            return False
    r2 = ld.DraftRunner(client=_C(), names=["a", "b", "c"], on_done=got.append)
    r2._run()
    check("연결 실패로 끝나면 on_done 안 부름", got == [])
    # 엔진이 done 으로 끝나는 경로
    class _C2:
        cid = "x"
        def connect(self): return True
        def me(self): return {"gameName": "a"}
        def chat_id(self): return "x"
        def messages(self): return []
        def participants(self): return {}
        def send(self, t): return True
    class _E:
        def __init__(self, names, send=None, stats=None):
            self.phase = "idle"
        def start(self): self.phase = "done"
        def tick(self): pass
        def result(self): return {"blue": ["a"], "red": ["b"], "board": "x"}
    r3 = ld.DraftRunner(client=_C2(), names=["a", "b", "c"], engine_factory=_E, on_done=got.append, interval=0.01)
    r3._run()
    check("팀뽑 종료(done) → on_done 한 번", len(got) == 1 and got[0]["blue"] == ["a"], got)


# ─────────────────────── 늦는 인원 더미 (2026-12-11 사장님 지시) ───────────────────────
def test_dummy_late_player():
    """1명이 늦게 접속 — 9명 + 닉네임 직접 입력한 더미 1명으로 미리 팀뽑. 들어오면 자동으로 맞춘다."""
    known = ["맛동산장인유미", "김철수", "이영희", "박민수", "강보람"]
    r = ld.match_dummy("  강 보람#KR1 ", known)
    check("더미 닉: 공백·태그 무시 정확 일치 → 클랜 표기", r["status"] == "exact" and r["name"] == "강보람", r)
    r = ld.match_dummy("맛동산", known)
    check("더미 닉: 앞부분이 한 명과만 겹치면 그 사람으로", r["status"] == "partial" and r["name"] == "맛동산장인유미", r)
    r = ld.match_dummy("맛장유", known)
    check("더미 닉: 글자순서 줄임말은 확정하지 않고 후보로만", r["status"] == "none" and r["name"] == "맛장유"
          and r["cands"] == ["맛동산장인유미"], r)
    r = ld.match_dummy("홍길동", known)
    check("더미 닉: 기록 없으면 입력 그대로 · status none", r == {"name": "홍길동", "status": "none", "cands": []}, r)
    r = ld.match_dummy("김", ["김철수", "김영희"])
    check("더미 닉: 여러 명 걸리면 ambiguous · 입력 그대로", r["status"] == "ambiguous" and r["name"] == "김", r)
    check("더미 닉: 빈 입력", ld.match_dummy("  ", known)["status"] == "empty")

    check("9명 + 더미 1명 = 10명 → 시작 가능", ld.selection_ready(10, 10) and not ld.selection_ready(10, 9))
    check("9명뿐일 때 안내에 '닉네임을 넣어' 채울 수 있다는 말", "닉네임" in ld.selection_hint(9, 9)
          and ld.selection_ready(9, 9), ld.selection_hint(9, 9))

    # ── 엔진: 9명 + 더미(강보람=TEN[9]) ──
    eng = ld.DraftEngine(TEN, now=Clock(), dummies=["강보람"])
    play_to_draft(eng)
    check("더미 시작 안내가 로비에 한 줄", any("늦는 인원" in x and "강보람" in x for x in eng.sent), eng.sent[:3])
    check("더미는 지목 후보 번호표에 들어간다", (8, "강보람") in eng.roster, eng.roster)
    check("남은인원 칸에만 (늦음) 표시", "8. 강보람(늦음)" in eng.sent[-1], eng.sent[-1])
    eng.feed(TEN[1], "8")                             # 선 팀장이 더미를 첫 지목
    check("더미도 지목된다", "강보람" in eng.teams["블루"], eng.teams)
    # 늦은 사람이 다른 닉(새닉)으로 들어와 자리를 바꾼다
    ok = eng.replace_name("강보람", "강보람부계")
    check("다른 닉으로 들어오면 더미 자리를 그 사람으로 바꾼다",
          ok and "강보람부계" in eng.teams["블루"] and "강보람" not in eng.teams["블루"] and not eng.dummies, eng.teams)
    check("바뀐 사람은 채팅도 인식된다", eng._resolve("강보람부계") == "강보람부계")
    check("이미 명단에 있는 이름으로는 안 바꾼다", not eng.replace_name("강보람부계", TEN[0]))
    for who, body in ((TEN[2], "1 2"), (TEN[1], "3 4"), (TEN[2], "5 6")):
        eng.feed(who, body)
    res = eng.result()
    check("최종 판(#내전기록)에 실제 이름 · (늦음) 표시 없음",
          eng.phase == "done" and "강보람부계" in res["blue"] and "(늦음)" not in res["board"], res)

    # ── 엔진: 같은 닉이 들어오면 표시만 뗀다 ──
    e2 = ld.DraftEngine(TEN, now=Clock(), dummies=["강보람"])
    check("같은 닉 입장 → arrive", e2.arrive("강 보람") and not e2.dummies and "강보람" in e2.names)
    check("더미 아닌 사람은 arrive 아님", not e2.arrive(TEN[0]))

    # ── 러너: 로비 명단을 읽어 맞추기 ──
    class _LobbyC:
        def __init__(self, ps):
            self.ps = list(ps)
        def players(self):
            return [{"name": n} for n in self.ps]
    nine = TEN[:9]
    c = _LobbyC(nine + ["관전안한사람"])               # 시작할 때 이미 있던(호스트가 뺀) 사람
    r = ld.DraftRunner(client=c, names=nine + ["강보람"], dummies=["강보람"], interval=0.01)
    r.engine = ld.DraftEngine(nine + ["강보람"], now=Clock(), dummies=["강보람"])
    r._arrival_snapshot()
    check("시작 때 있던 사람은 더미로 바꾸지 않는다",
          r.check_arrivals(force=True) == 0 and r.pending_dummies() == ["강보람"], r.pending_dummies())
    c.ps.append("늦게온사람")
    check("새로 들어온 1명 + 남은 더미 1명 → 자동 교체",
          r.check_arrivals(force=True) == 1 and "늦게온사람" in r.engine.names and not r.pending_dummies(),
          (r.engine.names, r.pending_dummies()))
    check("상태에 남은 더미가 비어 있다", r.status()["dummies"] == [])

    c2 = _LobbyC(TEN[:8])
    r2 = ld.DraftRunner(client=c2, names=TEN[:8] + ["a1", "b2"], dummies=["a1", "b2"], interval=0.01)
    r2.engine = ld.DraftEngine(TEN[:8] + ["a1", "b2"], now=Clock(), dummies=["a1", "b2"])
    r2._arrival_snapshot()
    c2.ps += ["모르는사람"]
    r2.check_arrivals(force=True)
    check("더미 2명 남았는데 모르는 새 사람 → 누군지 몰라 그대로 둔다",
          r2.pending_dummies() == ["a1", "b2"] and "모르는사람" not in r2.engine.names,
          (r2.pending_dummies(), r2.engine.names))
    c2.ps += ["B2"]
    r2.check_arrivals(force=True)
    check("같은 닉(B2)은 더미 수와 상관없이 맞춘다", r2.pending_dummies() == ["a1"], r2.pending_dummies())
    c2.ps += ["또다른사람"]
    r2.check_arrivals(force=True)
    check("더미가 1명만 남은 뒤 새로 들어온 사람 → 그 자리로", r2.pending_dummies() == []
          and "또다른사람" in r2.engine.names and "모르는사람" not in r2.engine.names, r2.engine.names)

    class _Bad:
        def players(self):
            raise OSError("lcu down")
    r3 = ld.DraftRunner(client=_Bad(), names=TEN, dummies=["강보람"], interval=0.01)
    r3.engine = ld.DraftEngine(TEN, now=Clock(), dummies=["강보람"])
    check("로비 명단을 못 읽어도 진행에 영향 없음", r3.check_arrivals(force=True) == 0 and r3.pending_dummies() == ["강보람"])

    # ── 러너: 팀뽑이 끝났는데 더미가 아직 → 들어올 때까지 기다렸다 #내전기록 ──
    got = []
    c4 = _LobbyC(nine)
    r4 = ld.DraftRunner(client=c4, names=nine + ["강보람"], dummies=["강보람"], interval=0.01, on_done=got.append)
    e4 = ld.DraftEngine(nine + ["강보람"], now=Clock(), dummies=["강보람"])
    r4.engine = e4
    r4._arrival_snapshot()
    play_to_draft(e4)
    for who, body in ((TEN[1], "1"), (TEN[2], "2 3"), (TEN[1], "4 5"), (TEN[2], "6 7")):
        e4.feed(who, body)
    check("더미 포함 팀뽑 종료(5:5)", e4.phase == "done" and len(e4.teams["블루"]) == 5 and len(e4.teams["레드"]) == 5,
          e4.teams)
    r4.ARRIVAL_EVERY = 0.0
    import threading as _th
    t = _th.Thread(target=r4._wait_dummies_after_done, daemon=True)
    t.start()
    time.sleep(0.05)
    check("기다리는 동안은 아직 보내지 않는다", t.is_alive() and got == [])
    c4.ps.append("진짜닉")
    t.join(2.0)
    check("들어오면 기다림이 끝나고 이름이 바뀐다", not t.is_alive() and "진짜닉" in e4.names, e4.names)
    check("바뀐 최종 명단을 로비에 다시 한 장", e4.sent[-1].startswith(e4.board_head()) and "진짜닉" in e4.sent[-1],
          e4.sent[-1])
    r5 = ld.DraftRunner(client=_LobbyC([]), names=TEN, dummies=["강보람"], interval=0.01, on_done=got.append)
    r5.engine = ld.DraftEngine(TEN, now=Clock(), dummies=["강보람"])
    r5.engine.phase = "done"
    r5.abort("x")
    check("끝난 판을 기다리다 중단하면 #내전기록 발송 안 함", r5._done_skip)

    # ── 스레드 끝까지: 9명 로비 + 더미 → 지목 중에 늦은 사람이 다른 닉으로 입장 → on_done 에 실제 이름 ──
    parts = {f"id{i + 1}": n for i, n in enumerate(nine)}

    class LobbyEcho(EchoLcu):
        def __init__(self):
            EchoLcu.__init__(self, nine[0], "id1", parts, echo=True)
            self.ps = list(nine)

        def players(self):
            return [{"name": n} for n in self.ps]

    def wait_for(fn, n=500):
        for _ in range(n):
            if fn():
                return True
            time.sleep(0.01)
        return False

    done = []
    c6 = LobbyEcho()
    r6 = ld.DraftRunner(client=c6, names=nine + ["강보람"], dummies=["강보람"], interval=0.01, on_done=done.append)
    r6.ARRIVAL_EVERY = 0.0
    r6.start()
    check("스레드: 가위바위보까지", wait_for(lambda: r6.engine is not None and r6.engine.phase == "rps"), r6.status())
    c6.say("id2", "바위")
    c6.say("id3", "가위")
    wait_for(lambda: r6.engine.phase == "side")
    c6.say("id2", "선")
    wait_for(lambda: r6.engine.phase == "color")
    c6.say("id2", "블루")
    check("스레드: 지목 단계 · 더미 번호 있음", wait_for(lambda: r6.engine.phase == "draft")
          and any(nm == "강보람" for _n, nm in r6.engine.roster), r6.engine.roster)
    c6.ps.append("보람이본계")
    check("스레드: 진행 중 입장 → 자동 교체", wait_for(lambda: "보람이본계" in r6.engine.names), r6.status())
    parts["id10"] = "보람이본계"
    for who, body in (("id2", "1"), ("id3", "2 3"), ("id2", "4 5"), ("id3", "6 7")):
        c6.say(who, body)
        time.sleep(0.05)
    check("스레드: 종료 → on_done 한 번 · 실제 이름으로",
          wait_for(lambda: len(done) == 1) and "보람이본계" in (done[0]["blue"] + done[0]["red"])
          and "강보람" not in (done[0]["blue"] + done[0]["red"]), done)


# ─────────────────────── 한 줄에 선·진영·첫 지목 (2026-12-14) ───────────────────────
def test_one_line_combo():
    names = ["맛동산장인유미", "김철수", "이영희", "우거", "최지훈", "정수빈", "레드불", "오도현", "서하늘", "강보람"]

    def to_side():
        e = ld.DraftEngine(names, now=Clock())
        e.start()
        e.feed("김철수", "바위")
        e.feed("이영희", "가위")          # 김철수 승
        return e

    e = to_side()
    n0 = len(e.sent)
    e.feed("김철수", "선 레드 우거")
    check("'선 레드 우거' — 선·레드·첫 지목 우거 한 번에",
          e.seon == "김철수" and e.seon_color == "레드" and e.teams["레드"] == ["김철수", "우거"]
          and e.turn == 1 and e._current_captain() == "이영희", (e.seon, e.seon_color, e.teams, e.turn))
    boards = [x for x in e.sent[n0:] if "남은인원" in x]
    check("판은 한 장만(지목 뒤 상태)", len(boards) == 1 and "우거" not in boards[0].split("남은인원")[1], e.sent[n0:])

    e = to_side()
    e.feed("김철수", "선, 블루")
    check("'선, 블루' — 선·진영만, 지목 판 공지", e.phase == "draft" and e.seon_color == "블루" and e.turn == 0
          and "남은인원" in e.sent[-1])

    e = to_side()
    e.feed("김철수", "선 r 맛장유")
    check("줄임말·영문 색도 한 줄로", e.teams["레드"] == ["김철수", "맛동산장인유미"], e.teams)

    e = to_side()
    e.feed("김철수", "선 레드 ㅋㅋㅋ")
    check("못 알아듣는 지목은 빼고 선·진영만", e.phase == "draft" and e.seon_color == "레드" and e.turn == 0
          and any("[한 줄]" in x for x in e.lines), e.lines[-2:])

    e = to_side()
    e.feed("김철수", "선 레드 3")
    check("번호 지목은 한 줄에서 안 받음(번호 공지 전)", e.seon_color == "레드" and e.turn == 0)

    e = to_side()
    e.feed("김철수", "레드불")
    check("'레드불'(이름) 한 단어는 선/후로 안 읽음", e.phase == "side")
    e.feed("김철수", "선 레드불")
    check("'선 레드불' — 둘째 토큰이 색이 아니면 무시", e.phase == "side")
    e.feed("김철수", "선 할게")
    e.feed("김철수", "선 아니면 후")
    check("잡담('선 할게' · '선 아니면 후')은 예전처럼 무시", e.phase == "side")
    e.feed("김철수", "후 레드")
    check("'후 레드' — 진영은 상대 몫이라 무시", e.phase == "side")
    e.feed("이영희", "선 레드 우거")
    check("패자가 치면 안내만", e.phase == "side" and any("선/후는 김철수" in x for x in e.sent), e.sent[-1])
    e.feed("김철수", "선 블루 레드불")
    check("색 뒤 이름이 색처럼 생겨도(레드불) 지목", e.seon_color == "블루" and e.teams["블루"] == ["김철수", "레드불"], e.teams)

    # 진영 단계: 선 팀장이 '레드 우거'
    e = to_side()
    e.feed("김철수", "후")                # 선 = 이영희
    e.feed("이영희", "레드 우거")
    check("진영 단계 '레드 우거' — 진영+첫 지목", e.seon_color == "레드" and e.teams["레드"] == ["이영희", "우거"], e.teams)
    e = to_side()
    e.feed("김철수", "후")
    e.feed("이영희", "레드 할게")
    check("진영 단계 '레드 할게' 는 예전처럼 무시", e.phase == "color")
    e.feed("김철수", "레드 우거")
    check("진영 단계 남의 한 줄은 무시", e.phase == "color")

    # 모호한 이름 — 선·진영은 받고 재요청, 판은 한 장
    names2 = ["맛동산장인유미", "맛동산장인유미2", "김철수", "이영희"] + names[4:]
    e = ld.DraftEngine(names2, now=Clock())
    e.start(); e.feed("김철수", "바위"); e.feed("이영희", "가위")
    e.feed("김철수", "선 레드 맛")
    check("모호한 이름 — 선·진영 확정 + 번호로 재요청 + 판 공지",
          e.seon_color == "레드" and e.turn == 0 and any("❓ '맛'" in x for x in e.sent) and "남은인원" in e.sent[-1], e.sent[-2:])


def test_eng_keyboard_rps():
    """[2026-12-14] 한/영 안 바꾸고 친 초성 — ㅈ=w · ㅁ=a · ㅂ=q."""
    check("영타 초성 반복: w=가위 · a=바위 · q=보 (대문자 포함)",
          [ld.parse_rps(x) for x in ("wwwwwwww", "W", "WWWW", "aaaaaa", "AAA", "qqqqqq", "QQ")]
          == ["가위", "가위", "가위", "바위", "바위", "보", "보"])
    check("한글·영타 섞어 이어 쳐도 같은 손", ld.parse_rps("ㅈㅈㅈㅈwwww") == "가위" and ld.parse_rps("ㅁㅁaa") == "바위")
    check("다른 손이 섞이거나 잡담은 손 아님",
          [ld.parse_rps(x) for x in ("wa", "wq", "qwer", "asdf", "ww ㅋㅋ", "wow", "aq")] == [None] * 7)
    check("기존 영단어 표기는 그대로", (ld.parse_rps("paper"), ld.parse_rps("rock"), ld.parse_rps("scissors")) == ("보", "바위", "가위"))
    eng = ld.DraftEngine(TEN, now=Clock())
    eng.start()
    eng.feed(TEN[1], "wwwwwwwwwwwwwwww")
    eng.feed(TEN[2], "qqqqqq")
    check("영타 가위(w) > 영타 보(q) 판정", eng.winner == TEN[1] and eng.phase == "side", (eng.winner, eng.phase))


def main():
    test_parsing()
    test_engine_basics()
    test_countdown_lines()
    test_preset_captains_rps()
    test_full_flow()
    test_tie_and_redeal()
    test_abbreviation_and_ambiguity()
    test_ignored_and_errors()
    test_timeout()
    test_spectators()
    test_spectator_slots_merged()
    test_probe_names_via_lcu()
    test_engine_twelve_confirmed()
    test_recommendations()
    test_lcu_shapes()
    test_host_own_chat()
    test_participant_ids()
    test_pump_sender_ids()
    test_host_self_by_summoner_id()
    test_groupchat_messages()
    test_host_self_by_puuid()
    test_chat_id_sec_pvp_fallback()
    test_debug_notes_in_lines()
    test_debug_no_cid_includes_conv_types()
    test_bot_echo_filter()
    test_transient_pump_errors()
    test_real_lobby_1207()
    test_jieut_scissors()
    test_digit_run_and_result()
    test_runner_on_done()
    test_game_mode()
    test_dummy_late_player()
    test_one_line_combo()
    test_eng_keyboard_rps()
    test_compile()
    print()
    if FAILS:
        print(f"❌ 실패 {len(FAILS)}건: " + ", ".join(FAILS))
        return 1
    print("✅ 전부 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
