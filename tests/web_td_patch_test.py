# -*- coding: utf-8 -*-
# 🏰 타워디펜스 계약 시험(2026-12-16) — 자동 조기호출 · 정지 중 배속 · 온라인 전원 정지 · 관전 · 연결 끊김 · 방 난이도
#   python3 tests/web_td_patch_test.py
#   실제 동작은 브라우저 e2e 로 확인하고, 이 시험은 파일 계약이 다시 깨지지 않게 지킨다.
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
G = open(os.path.join(REPO, 'godot/towerdef/main.gd'), encoding='utf-8').read()
K = open(os.path.join(REPO, 'towerdef_godot/keyart.js'), encoding='utf-8').read()
IDX = open(os.path.join(REPO, 'towerdef_godot/index.html'), encoding='utf-8').read()
PN = json.load(open(os.path.join(REPO, 'data/patch_notes.json'), encoding='utf-8'))
fails = []
def ok(m, c):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)

ok('자동 조기호출 토글 버튼·저장·자동 호출', 'RT_AECALL' in G and 'func _draw_aecall_btn' in G and 'r_aecall()' in G
   and 'cf.set_value("b", "auto_ecall", auto_ecall)' in G and 'if auto_ecall and ecall_avail():' in G)
ok('정지 중 배속 버튼 동작(정지 유지) + 재개 시 새 배속', 'if paused:' in G and 'if r_speed().has_point(p):' in G
   and 'func _press_speed()' in G and 'spd_acc = 0.0' in G)
ok('온라인 전원 정지: pause API·paused_by·ctl 읽기·표시', 'td_room_pause' in K and '/td/room/pause' in K
   and 'window.td_room_ctl' in K and 'func _net_read_ctl()' in G and 'net_paused_by' in G and '님이 일시정지' in G)
ok('온라인 관전: 스냅샷 업로드·상태 조회·관전 화면·내 화면으로 돌아가기', 'snap' in G and '"snap": _snap_data()' in G
   and 'func _draw_watch(' in G and 'func _is_watch_view()' in G and '내 화면으로 돌아가기' in G
   and '/td/room/state?' in K and 'window.td_watch_back' in K and 'data-wuid' in K)
ok('연결 끊김: 404 즉시·연속 실패 3회 → 정지·안내·로비 버튼', 'netDisconnect' in K and 'window.td_room_lost' in K
   and '방 연결이 끊겼습니다' in K and '로비로 돌아가기' in K and 'func _net_read_lost()' in G
   and 'func _on_net_lost()' in G and 'if net_lost:' in G)
ok('방 난이도: 온라인은 해금 조건으로 낮추지 않는다', 'diff: NET.diff' in K and 'v.diff' in K
   and 'if net_diff >= 0 and net_diff < DIFF.size():' in G and '방 난이도는 아직 안 열렸어요' not in G)
ok('솔로 해금 조건 유지(타이틀 난이도 선택)', 'if not _unlocked(i):' in G and 'func _unlocked(d: int)' in G)
ok('keyart 캐시 버전 e · 웹 빌드에 keyart.js 포함', 'keyart.js?v=20261216e' in IDX)
notes = PN.get('notes') or []
mine = [n for n in notes if n.get('id') == '2026-12-16-타워디펜스-자동조기호출-전원정지-관전']
ok('패치노트 항목이 맨 위에 있다', len(mine) == 1 and notes[0].get('id') == mine[0].get('id') and mine[0].get('area') == 'squad'
   and len(mine[0].get('lines') or []) >= 5)
ids = [n.get('id') for n in notes]
ok('패치노트 id 중복 없음', len(ids) == len(set(ids)))
print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails))
sys.exit(1 if fails else 0)
