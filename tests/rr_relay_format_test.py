#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""📋 수동기록 백업 릴레이 발송 형식 — `python3 tests/rr_relay_format_test.py`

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


check("5:5 성립 → 한 번 발송", len(sent) == 1, sent)
body = sent[0].split("\n") if sent else []
check("본문은 마커 + 블루 + 레드 세 줄뿐(원문 줄 없음)", len(body) == 3 and not any("원문" in ln for ln in body), body)
check("닉 띄어쓰기 제거", "맛동산장인유미" in sent[0] and "좌거" in sent[0] and "맛동산장인  유미" not in sent[0]
      and "난오늘만살아" in sent[0], body)
print("\n✅ 전부 통과" if ok else "\n❌ 실패")
sys.exit(0 if ok else 1)
