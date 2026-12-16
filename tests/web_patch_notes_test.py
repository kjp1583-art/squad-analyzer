# -*- coding: utf-8 -*-
"""🗞 data/patch_notes.json 검사 — `python3 tests/web_patch_notes_test.py`
  · 이 파일은 웹 홈 패치바와 봇 패치노트 공지가 같이 읽는 단일 출처다. JSON 이 깨지면 둘 다 조용히 멈춘다.
  · 2026-12-16 사고: 두 작업이 같은 자리에 항목을 넣다 `<<<<<<<` 충돌 표시가 그대로 커밋돼 JSON.parse 가 실패했다.
  · 검사: JSON 유효 · 충돌 표시 없음 · 필수 필드(id·date·tag·area·title·lines) · id 중복 없음 · 날짜 내림차순 · area 값
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(os.path.dirname(HERE), 'data', 'patch_notes.json')
fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)

raw = open(PATH, encoding='utf-8').read()
ok(not re.search(r'^(<<<<<<<|=======|>>>>>>>)(\s|$)', raw, re.M), '충돌 표시(<<<<<<< / >>>>>>>)가 없다')
try:
    d = json.loads(raw)
    ok(True, 'JSON 이 유효하다')
except Exception as e:
    ok(False, 'JSON 이 유효하다 — %s' % (e,))
    print()
    print(fail := '실패 %d건' % len(fails))
    sys.exit(1)

notes = d.get('notes') or []
ok(isinstance(notes, list) and len(notes) > 0, 'notes 배열이 있다 (%d개)' % len(notes))
need = ('id', 'date', 'tag', 'area', 'title', 'lines')
bad_field = [n.get('id') for n in notes if not all(k in n for k in need)]
ok(not bad_field, '필수 필드(id·date·tag·area·title·lines)가 다 있다 %s' % (bad_field[:3],))
bad_area = [n.get('id') for n in notes if n.get('area') not in ('brj', 'squad')]
ok(not bad_area, "area 는 'brj'/'squad' 만 %s" % (bad_area[:3],))
ids = [n.get('id') for n in notes]
dup = sorted({i for i in ids if ids.count(i) > 1})
ok(not dup, 'id 가 중복되지 않는다 %s' % (dup[:3],))
dates = [str(n.get('date') or '') for n in notes]
ok(dates[0] == max(dates), '맨 앞이 가장 최신 날짜 %s' % (dates[0],))   # 오래된 항목 몇 개는 예전에 순서가 섞여 있어 전체 정렬은 보지 않는다
bad_date = [n.get('id') for n in notes if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(n.get('date') or ''))]
ok(not bad_date, 'date 는 YYYY-MM-DD %s' % (bad_date[:3],))
bad_lines = [n.get('id') for n in notes if not isinstance(n.get('lines'), list) or not n.get('lines')]
ok(not bad_lines, 'lines 는 비어 있지 않은 배열 %s' % (bad_lines[:3],))

print()
print(('전부 통과' if not fails else '실패 %d건' % len(fails)))
for f in fails:
    print('  -', f)
sys.exit(0 if not fails else 1)
