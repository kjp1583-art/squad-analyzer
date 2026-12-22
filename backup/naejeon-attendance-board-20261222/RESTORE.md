# RESTORE — 내전출석 게시판 · 메인 버튼 4개 되돌리기 (2026-12-22 백업 기준)

이 문서는 2026-12-22 롤백(내전출석 게시판 `#attend`·홈 버튼 4개 제거 → 뉴스 짜투리 복원)을 **다시 되돌려** 내전출석 게시판과 버튼 4개를 복구하는 방법이다.
출석 데이터는 이번 롤백에서 지우지 않았다 — 봇(`squad-naejeon-bot`)은 손대지 않았고 `/attend/state` API 와 `call_assist_state.json` 이 그대로다.

## 0. 백업이 있는 곳
- 워크스페이스: `/workspace/backup/naejeon-attendance-board-20261222/` (이 폴더)
- GitHub (public, 웹): `kjp1583-art/squad-analyzer` 브랜치 `backup/attendance-board-20261222` · 태그 `attendance-board-backup-20261222`
  - 이 폴더에서 `live-data/` 만 뺀 사본 (라이브 출석 명단에 디스코드 uid·닉네임이 있어 public 저장소엔 넣지 않음)
- GitHub (private, 봇): `kjp1583-art/squad-naejeon-bot` 브랜치 `backup/attendance-board-20261222` · 태그 `attendance-board-backup-20261222`
  - 이 폴더 전체 사본 (live-data 포함)
- 원본 커밋: 웹 `kjp1583-art/squad-analyzer` `3e32141b4e1c3e62d415fdb5cbc655c4354b722e` (롤백 직전 main), 봇 `7be0a4bedcae8ba1ff2b375256b7866a7e499c99`

## 방법 A — 롤백 커밋을 git revert (가장 간단 · 그때까지 index.html 이 크게 안 바뀌었을 때)
```
git clone https://github.com/kjp1583-art/squad-analyzer.git && cd squad-analyzer
git revert -m 1 <롤백 PR 머지 커밋 sha>    # 「롤백 실행 기록」 참고
# 충돌이 나면 방법 B 로.
git push origin HEAD:main   # 또는 PR 로 올려 머지
```
되돌리면 `index.html`(내전출석 CSS·JS·라우트·내비 탭·T_HELP·홈 버튼 4개·newsTeaser 원복), `tests/web_attend_test.py`, `tests/web_home_att_btns_test.js`, `data/patch_notes.json`(롤백 패치노트 취소) 가 한 번에 돌아온다.
`BUILD_ID` 는 revert 뒤 한 번 더 올려 캐시를 갱신한다(CLAUDE.md 배포 규칙). 봇은 건드릴 것이 없다.

## 방법 B — 손으로 조각 복원 (index.html 이 그 사이 많이 바뀌었을 때)
`web/index.html` 은 롤백 직전(2026-12-22) `index.html` 전체 사본이다. 그대로 덮어쓰면 롤백 이후의 다른 변경이 사라지니, 아래 조각만 옮겨 심는다.

### B-1. CSS (`<style>` 안)
1) `code-extracts/web_home_buttons_4.css.txt` 의 10줄(주석 1 + CSS 9)을 `@media(max-width:760px){.nt{...}.nt-open small{display:none}}` 줄 **바로 뒤**에 넣는다.
2) `code-extracts/web_attend_board.css.txt` 의 107줄(첫 주석 + `.att-*` 규칙 전체, 원본 lines 3390–3496)을 `/* ===== 🎨 [2026-12-17 T4-S3] 토스 공통 컴포넌트(t-*)` 주석 **바로 앞**에 넣는다.

### B-2. JS (`index.html` 끝쪽 `<script>` 안)
3) `code-extracts/web_attend_board_and_home_buttons.js.txt` (원본 lines 10855–11563, 710줄)을 `function renderCal(){…}` 이 끝나는 `}` **바로 뒤**, `let WEB_ROLES=[];` **바로 앞**에 넣는다.
   - 이 조각 안에 `ATT_API`·`ATT`·`att*` 함수들, `homeAttBtnsHtml`·`homeAttGo`·`homeAttResume`·`homeAttLock`·`homeAttSend`·`homeAttDoneMsg`·`attRunIntent`·`attIntentFail`·`renderAttend` 이 전부 들어 있다.

### B-3. 라우트·내비·도움말 (손으로 되살릴 곳 — 롤백 때 지운/바꾼 자리)
4) `popstate` 핸들러: `if(st.route!=='hof'&&!GAMES.size)return;` → `if(st.route!=='hof'&&st.route!=='attend'&&!GAMES.size)return;`
5) `hashchange` 핸들러의 `#report` 줄 앞에 한 줄 추가:
   `if(location.hash==="#attend"){ if(!(history.state&&history.state.route==='attend')) go('attend'); return; }   // ⚔️ 주소창에 #attend`
6) `BOOT_LANDING` 부근:
   - `const ATTEND_BOOT_HASH=()=>String(location.hash||"")==="#attend";` 한 줄 추가(`_bootRoutePending` 정의 바로 앞)
   - `_bootRoutePending` 의 `||REPORT_BOOT_HASH` 앞에 `||ATTEND_BOOT_HASH()` 추가
   - `if(!BOOT_LANDING||ROUTE_BOOT_HASH) return false;` 줄은 원래 `   // #p/#g/#c — _openBootRoute 가 따로 처리` 주석이 붙어 있던 줄이다(롤백 때 그 주석을 이 줄로 되돌려 놓았다).
   - `if(REPORT_BOOT_HASH){ go('report'); return true; }` **앞**에 `if(ATTEND_BOOT_HASH()){ go('attend'); return true; }   // ⚔️ 내전출석 — 봇 API 한 장이라 시트 로딩과 무관` 한 줄 추가
7) `go(route,arg)` 안, `if(route==='cal'){…}` 와 `if(route==='deals'){…}` 사이에 한 줄 추가:
   `if(route==='attend'){navPush(route,arg);renderAttend();try{ history.replaceState(history.state,"",location.pathname+location.search+"#attend"); }catch(e){} window.scrollTo(0,0); return;}   // ⚔️ 내전출석 — 봇 /attend 실시간 대기판(#attend)`
8) `renderHome()` 끝 `mjPickPaint();` 줄 뒤 `homeAttResume();` 한 줄 추가:
   `homeAttResume(); // ⚔️ 로그인하고 돌아왔으면 홈 내전 버튼(출석·취소·우선출석)을 이어서 처리`
9) `navGroups()` 의 war 구역 탭: `[["home","홈"],["log","내전기록"],` → `[["home","홈"],["attend","내전출석"],["log","내전기록"],`
10) `NAV_DESC`: `home:"한눈에 보는 내전 · 방금 끝난 판",` 뒤에 `attend:"출석·대기·호출 실시간 대기판",` 추가
11) `T_HELP` 블록(const T_HELP={}; 아래)에 한 줄 추가 — 원문은 `web/index.html` 에서 `T_HELP.attend={title:"내전출석 이용 안내"` 줄을 복사한다.
12) `newsTeaserHtml()`: `code-extracts/newsTeaserHtml_pre335.txt` 를 참고해 버튼 4개(`<div class="nt-side nt-acts" …>${homeAttBtnsHtml()}</div>`) 부분을, 그 함수 안의 `side`·`cnt`·`items`·`push`·`KIND` 코드와 함께 예전 `<div class="nt-side">${side} … 지면 전체 보기 …</div>` 로 되어 있던 자리를 다시 버튼으로 바꾼다. (현재 파일은 이 반대 — `web/index.html` 의 `newsTeaserHtml` 를 그대로 복사해도 된다)
13) 테스트 2개 복구: `web/tests/web_attend_test.py` → `tests/web_attend_test.py`, `web/tests/web_home_att_btns_test.js` → `tests/web_home_att_btns_test.js`
14) `data/patch_notes.json` 맨 앞의 롤백 항목(`2026-12-22-내전출석-탭-메인버튼-롤백`)은 지우거나, 새 항목(신규/변경)을 하나 더 앞에 넣는다. (기존 `web/patch_notes_pre_rollback.json` 는 롤백 직전 원본)
15) `index.html` 의 `BUILD_ID`(롤백 때 `202612222155`)를 현재 시각 형식 `YYYYMMDDHHMM` 으로 올린다.

### B-4. 검증
```
export LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH   # 이 작업환경의 Chromium 라이브러리
python3 tests/web_attend_test.py
node tests/web_home_att_btns_test.js        # node 가 있는 환경에서
python3 tests/web_patch_notes_test.py
python3 tests/web_weekly_body_test.py
```
`#attend` 으로 열리고 KPI 4칸·내 상태·호출 확정·대기자·진행중 팀이 그려지고 pageerror 0 이면 된다.

## B-5. 출석보드 데이터(라이브)
- 봇 서버의 `call_assist_state.json` 은 이번 롤백에서 그대로 두었다 — 웹만 되살리면 `/attend/state` 로 그 데이터가 다시 보인다.
- 만약 그 사이 데이터가 바뀌어도 **되돌리지 않는다**(라이브 데이터가 우선). `live-data/attend_state_20261222T125105Z.json` 은 2026-12-22 21:51 KST 시점 스냅샷이다.
- 봇 API 계약: `GET /attend/state?token=&ver=` · `POST /attend/action {token, action, target?, value?, index?, reason?}` (봇 `CLAUDE.md` 📣 절, `bot/CLAUDE.md` 사본).

## 롤백 실행 기록 (2026-12-22)
- 롤백 PR: **#381** https://github.com/kjp1583-art/squad-analyzer/pull/381 — 머지 2026-12-22 22:04:33 KST
- 롤백 커밋: `ca5fd023ff51ff7a706a5c51509b724e64046456` (브랜치 `rollback/remove-attend-board-20261222`)
- 롤백 머지 커밋: **`0a53eef2699af9b98a03c7e37e12d12f3713afcc`** ← 방법 A 의 `git revert -m 1 0a53eef2699af9b98a03c7e37e12d12f3713afcc`
- 롤백 직전 main: `squad-analyzer` `3e32141b4e1c3e62d415fdb5cbc655c4354b722e`
- 라이브 확인(2026-12-22 22:06 KST, Pages 빌드 `built` 13:05:56 UTC): https://kjp1583-art.github.io/squad-analyzer/ — 홈 오른쪽 `.nt-side` 에 `.nt-it` 4줄 + `.nt-open`(「지면 전체 보기 · 기사 2 · 알림 5 · 인물 15 · 이주의 인물 5 · 💬 독자 댓글」), `.nt-acts` 0, `data-home-att` 0, 내전 탭에 「내전출석」 없음, `BUILD_ID="202612222155"`, pageerror 0. 라이브 `index.html` SHA256 `b906002bcec772a519624e5ed790b87393ab9f7b2c59498d597261ec0655d679` = 롤백 커밋의 `index.html` 과 동일.
- 봇(`squad-naejeon-bot`): main `7be0a4bedcae8ba1ff2b375256b7866a7e499c99` 그대로, 변경 없음.
