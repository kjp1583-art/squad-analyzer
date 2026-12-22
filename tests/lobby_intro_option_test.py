#!/usr/bin/env python3
"""💬 로비 안내 채팅 시험 — 2026-12-22 정책 안전 조치(기본 꺼짐 · 광고 문구 제거).
  A. 설정 창에 체크박스(var_li)가 있고 기본값은 끔(False)  B. 저장 때 APP_CONFIG["lobby_intro"] 로 쓴다
  C. 채팅을 보내는 곳(_lobby_intro 호출)은 APP_CONFIG lobby_intro 가 꺼짐이 아니면(기본 False) 아예 안 들어간다
  D. 로비 채팅 POST 는 _lobby_intro_text 한 곳뿐이고, 문구는 광고·링크·개발자 이름 없이 단순 안내만
  E. 변이: 옵션 검사를 빼면 C 가 빨개진다.  사용: python3 tests/lobby_intro_option_test.py"""
import os, re, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = open(os.path.join(ROOT, 'desktop', 'squad_analyzer.py'), encoding='utf-8').read()
FAILS = []
def check(n, c, x=''):
    print(('PASS ' if c else 'FAIL ') + n + (' ' + str(x) if x and not c else ''))
    if not c: FAILS.append(n)
def gate_ok(src):
    m = re.search(r'if lobby_key and lobby_custom and current_phase == "Lobby" and APP_CONFIG\.get\("lobby_intro", False\):\n\s+_ok, _why = _lobby_intro_ready', src)
    return bool(m)
check('A 체크박스 변수 var_li (기본 끔)', 'self.var_li = tk.BooleanVar(value=APP_CONFIG.get("lobby_intro", False))' in SRC)
check('A 설정 카드 문구', 'self._card(g, "분석기 사용중 안내 보내기", "방마다 한 번 로비 채팅에 소개 한 줄을 올립니다.", self.var_li)' in SRC)
check('B 저장 때 lobby_intro 를 쓴다', 'APP_CONFIG["lobby_intro"] = bool(self.var_li.get())' in SRC)
check('C 소개 채팅 진입점이 lobby_intro 꺼짐(기본)이면 막힌다', gate_ok(SRC))
check('D 로비 채팅 POST 는 _lobby_intro_text() 한 곳', SRC.count('json={"body": _lobby_intro_text(), "type": "chat"}') == 1 and len(re.findall(r'_lobby_intro\(', SRC)) == 1)
m = re.search(r'def _lobby_intro_text\(extra=""\):\n\s+base = (f".*?")\n', SRC)
check('D 안내 문구는 단순 안내(광고·링크·개발자 이름 없음)', bool(m) and m.group(1) == 'f"[{LOBBY_INTRO_MARK} v{CURRENT_VERSION}] 이 방 내전은 자동으로 기록돼요"', m.group(1) if m else None)
LOBBY_SEG = SRC[SRC.index('LOBBY_INTRO_MARK ='):SRC.index('def _lobby_intro_ready')]
for bad in ('#squad_gg', '전적 보기', '분석기 받기', '맛동산장인 유미', '디스코드'):
    check('D 로비 안내 문구에 광고·링크 없음: ' + bad, bad not in LOBBY_SEG)
check('D 안내 뒤 클랜 정보 한 줄(로비 홍보) 제거', 'lobby_fun' not in SRC)
mut = SRC.replace(' and APP_CONFIG.get("lobby_intro", False):\n                _ok, _why = _lobby_intro_ready', ':\n                _ok, _why = _lobby_intro_ready')
check('E 변이(옵션 검사 삭제) 에서 C 가 빨개진다', mut != SRC and not gate_ok(mut))
print('\n전부 통과' if not FAILS else '\n실패 %d건' % len(FAILS)); sys.exit(1 if FAILS else 0)
