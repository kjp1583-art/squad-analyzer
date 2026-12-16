# -*- coding: utf-8 -*-
"""📊 [2026-12-16] 리포트(#report) 탭 안의 실시간 방문자·미니게임 통계 섹션 — 유미·아리 두 사람만.

  사용: python3 tests/web_visit_stats_report_test.py
  소스 점검만 한다(브라우저 없이): 화이트리스트·인증 호출·숨김·UI 구성·기존 리포트 유지.
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, '..', 'index.html'), encoding='utf-8').read()
fails = []


def ok(name, cond):
    print(('  ok   ' if cond else '  FAIL ') + name)
    if not cond:
        fails.append(name)


# 1) 화이트리스트 — 사장님(BOT_OWNER_ID)·아리님(Orange) 디스코드 사용자 ID 두 개만
ok('통계 인증 API 주소가 /visit/stats_auth', 'const VISIT_STATS_API="https://hth3thmujs.apps.bot-hosting.cloud/visit/stats_auth"' in SRC)
ok('허용 ID 두 개(사장님·아리님)만', 'const VISIT_STATS_UIDS=new Set(["1207546237289496687","724915482603552809"])' in SRC)
ok('vstCanSee 는 dcValid() 와 DISCORD_USER.id 화이트리스트를 함께 본다',
   bool(re.search(r'function vstCanSee\(\)\{\s*try\{\s*return !\!\(dcValid\(\) && DISCORD_USER && VISIT_STATS_UIDS\.has\(String\(DISCORD_USER\.id\)\)\);', SRC)))
ok('비허용 계정이면 섹션 HTML 자체가 빈 문자열', bool(re.search(r'function vstShellHtml\(\)\{\s*if\(!vstCanSee\(\)\) return "";', SRC)))
ok('vstLoad 도 vstCanSee 를 먼저 확인', bool(re.search(r'async function vstLoad\(\)\{\s*const box=document\.getElementById\("vstBody"\); if\(!box\|\|!vstCanSee\(\)\) return;', SRC)))

# 2) 인증 호출 — POST {token: sgg_dc.token}, 403 이면 권한 안내
ok('통계 호출은 POST + sgg_dc.token(DISCORD_USER.token)',
   bool(re.search(r'fetch\(VISIT_STATS_API,\{method:"POST",headers:\{"Content-Type":"application/json"\},body:JSON\.stringify\(\{token:String\(DISCORD_USER\.token\|\|""\)\}\)', SRC)))
ok('403 이면 "접근 권한이 없습니다" 안내', 'if(r.status===403){ box.innerHTML=`<div class="muted" style="font-size:13px">접근 권한이 없습니다.</div>`; return; }' in SRC)
ok('401 이면 로그인 만료 안내', 'if(r.status===401)' in SRC and '디스코드 로그인이 만료됐어요' in SRC)

# 3) 리포트 탭 통합 — 기존 내용은 그대로, 섹션은 vstShellHtml 로만 추가
ok('renderReport 가 리포트 템플릿에 vstShellHtml() 를 넣는다', '${vstShellHtml()}\n    ${coachSectionHtml()}\n    ${balanceSectionHtml()}' in SRC)
ok('renderReport 가 허용된 두 사람일 때만 vstLoad() 호출', 'if(vstCanSee()) vstLoad();' in SRC)
ok('기존 리포트(밴픽 추천 성적·내전 밸런스)는 그대로 남아 있다', 'function coachSectionHtml()' in SRC and 'function balanceSectionHtml()' in SRC)
ok('로그인 복귀 시 report 화면도 다시 그린다(_dcRefreshView)', "else if(st.route==='report') renderReport();" in SRC)
ok('별도 HTML 페이지·공개 내비 탭을 새로 만들지 않았다', not os.path.exists(os.path.join(HERE, '..', 'visit_stats.html')) and 'visit_stats' not in SRC)

# 3b) #report 딥링크 — 아리님께 안내할 주소(…/#report)로 처음 열어도 리포트 탭이 바로 열린다
ok('#report 부팅 딥링크 상수', 'const REPORT_BOOT_HASH=(location.hash==="#report");' in SRC)
ok('#report 부팅 착지(_bootLanding)', "if(REPORT_BOOT_HASH){ go('report'); return true; }" in SRC)
ok('#report hashchange 라우터', "if(location.hash===\"#report\"){ if(!(history.state&&history.state.route==='report')) go('report'); return; }" in SRC)
ok('#report 가 부팅 대기 목록(_bootRoutePending)에 포함', 'ATTEND_BOOT_HASH()||REPORT_BOOT_HASH' in SRC)

# 4) UI 구성 — 미니앱과 같은 항목
for needle, label in (
    ('오늘 조회수', '오늘 조회수'), ('오늘 순방문자', '오늘 순방문자'), ('PC : 모바일', 'PC:모바일 비율'),
    ('⏰ 오늘 시간대별 조회', '시간대별 그래프'), ('🎮 미니게임 이용률', '미니게임 이용률'),
    ("vstSetMode('today')", '게임 이용률 오늘 보기'), ("vstSetMode('d7')", '게임 이용률 최근 7일 보기'),
    ('🔥 인기 탭 (최근 7일)', '인기 탭'), ('📅 일별 추이 (최근 7일)', '일별 추이'),
    ('🕒 최근 방문 기록', '최근 방문 기록'), ('onclick="vstLoad()"', '새로고침 버튼'),
):
    ok('UI: ' + label, needle in SRC)

# 4b) 리포트 탭 통계 섹션(vstShellHtml)의 전용 표시 (2026-12-16)
#     · 후원 계좌 예금주 실명은 원래 표기(정상)이므로 index.html 전체 실명 부재는 검사하지 않는다.
#     · 리포트 통계 섹션 안에만 '유미 · 아리 전용'이 있고, 실명은 없어야 한다.
_m = re.search(r'function vstShellHtml\(\)\{.*?\n\}', SRC, re.S)
_vst = _m.group(0) if _m else ''
ok('리포트 통계 섹션(vstShellHtml)에 유미 · 아리 전용 표시', '유미 · 아리 전용' in _vst)
ok('리포트 통계 섹션에 실명이 없다', '\ubc15\uc0c1\uc900' not in _vst)
ok('유미 · 아리 전용 표기는 리포트 통계 섹션에만 있다', SRC.count('유미 · 아리 전용') == _vst.count('유미 · 아리 전용') == 1)

# 5) 최근 방문 이름 등은 escape 해서 그린다
ok('최근 방문 who 를 esc 로 출력', '${esc(x.who||"비로그인")}' in SRC)
ok('탭·게임 이름도 esc/escAttr 로 출력', 'esc(x.name||x.game)' in SRC and 'escAttr(k)' in SRC)

print('FAILED' if fails else 'ALL PASS')
raise SystemExit(1 if fails else 0)
