#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""📋 수동기록 백업 릴레이 발송 형식 · [2026-12-13] 자동 발송 폐지(진행자 버튼) — `python3 tests/rr_relay_format_test.py`

[2026-12-07 사장님 지시] 디스코드 내전기록 자동 발송은
  · 닉 띄어쓰기를 지운다('맛동산장인  유미' → '맛동산장인유미')
  · 3번째 줄 '-# 원문 · …' 은 싣지 않는다
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _analyzer_headless import load_analyzer  # noqa: E402

S = load_analyzer()
sent = []


class _R:
    status_code = 204


S.requests.post = lambda url, json=None, **k: (sent.append(json["content"]), _R())[1]
S.DATA_WEBHOOK_URL = "https://example.invalid/hook"
S._OUTDATED = False
S._rr_reset()
names = ["맛동산장인  유미", "좌 거", "우 거", "난 오늘만 살아", "Siah K", "덜맞았네", "한 입", "반 가", "브론즈장인신지드", "아 리"]
S._NOBAN["names"] = {str(i): n for i, n in enumerate(names)}
lobby = S._rr_pool()
S._rr_scan("블루 : 좌 거 맛동산장인  유미 난 오늘만 살아 덜맞았네 아 리", lobby)
S._rr_scan("레드 : 우 거 Siah K 한 입 반 가 브론즈장인신지드", lobby)
S._rr_try_send()
ok = True


def check(name, cond, info=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  — {info}"))
    ok = ok and bool(cond)


check("5:5 성립만으로는 안 보냄(진행자 버튼)", sent == [], sent)
check("올리기 대기에 들어감", S._rec_pending() is not None)
S._rr_try_send()
check("다시 틱이 돌아도 안 보냄", sent == [], sent)
okk, msg = S._rec_send_pending()
check("버튼 → 한 번 발송", okk and len(sent) == 1, (okk, msg, sent))
body = sent[0].split("\n") if sent else []
check("본문은 마커 + 블루 + 레드 세 줄뿐(원문 줄 없음)", len(body) == 3 and not any("원문" in ln for ln in body), body)
check("닉 띄어쓰기 제거", bool(sent) and "맛동산장인유미" in sent[0] and "좌거" in sent[0] and "맛동산장인  유미" not in sent[0]
      and "난오늘만살아" in sent[0], body)
okk2, _ = S._rec_send_pending()
check("두 번 눌러도 한 번만", not okk2 and len(sent) == 1, sent)
check("로비 채팅 안내 예약", S._RREC["notice_due"] > 0)

# ── 내전진행 결과: on_done 은 대기만, 창 버튼이 보낸다 ──
sent.clear()
res = {"team_no": "1", "mode": "형탐", "time": "22:50", "blue": list("abcde"), "red": list("fghij")}
S._draft_record_send(res)
check("내전진행 종료 → 자동 발송 없음", sent == [], sent)
check("내전진행 결과가 올리기 대기", (S._rec_pending() or {}).get("src") == "draft")


class _Eng:
    phase = "done"
    def result(self): return dict(res, mode="동탐")


class _Run:
    engine = _Eng()
    rec_sent = False


run = _Run()
okk3, _ = S._draft_record_now(run)
check("창 버튼 → 발송 · 고친 방식 반영", okk3 and len(sent) == 1 and sent[0].split("\n")[1] == "1팀 동탐 22:50"
      and "src=draft" in sent[0], sent)
check("창 버튼 후 rec_sent", run.rec_sent is True)
run.rec_sent = False
okk4, msg4 = S._draft_record_now(run)
check("같은 판 다시 → 이미 올림", not okk4 and msg4 == "이미 올림" and len(sent) == 1, (msg4, sent))

# ── 내전진행 버튼 갈래: 안 올린 명단이 있으면 새로 시작 전에 먼저 보여 준다 ──
import lobby_draft as _ld
calls = []
S.open_lobby_draft_window = lambda root, run=None: calls.append("win")
S._open_rec_popup = lambda root: calls.append("popup")
S.threading.Thread = lambda target=None, daemon=None: type("T", (), {"start": lambda self: calls.append("new")})()


class _Dead:
    engine = _Eng()
    rec_sent = False
    done_at = S.time.time()
    def alive(self): return False


_ld.RUNNER["r"] = _Dead()
S._start_lobby_draft(None)
check("끝난 내전진행·안 올림 → 진행 창", calls == ["win"], calls)
calls.clear(); _ld.RUNNER["r"].rec_sent = True
S._REC_PEND.update({"h": "zz", "txt": "블루 a\n레드 b", "at": S.time.time()})
S._start_lobby_draft(None)
check("채팅 명단 대기 → 명단 창", calls == ["popup"], calls)
calls.clear(); S._REC_PEND["sent"].add("zz")
S._start_lobby_draft(None)
check("올릴 것 없음 → 새 내전진행", calls == ["new"], calls)
calls.clear(); S._REC_PEND["sent"].discard("zz")
S._start_lobby_draft(None, dummies=[])
check("[새 내전진행]·[다시 시작] → 바로 새로", calls == ["new"], calls)
print("\n✅ 전부 통과" if ok else "\n❌ 실패")
sys.exit(0 if ok else 1)
