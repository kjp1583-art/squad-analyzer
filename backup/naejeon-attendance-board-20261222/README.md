# 내전출석 게시판 · 메인 버튼 4개 백업 (2026-12-22)

사용자(박상준 님) 지시(`#62047`, 2026-12-22 21:43 KST)로 **SQUAD.GG 웹(squad-analyzer)의 내전출석 게시판(`#attend` 탭)과 메인 버튼 4개(내전출석·출석취소·우선출석·진행보드)를 제거하고, 이전의 「뉴스 짜투리」(홈 1면 오른쪽 기사 맛보기 4줄 + 「지면 전체 보기」)로 롤백**하기 전에 만든 통째 백업이다.

> "내전출석게시판이랑 메인 버튼4개 지우고 이전처럼 뉴스짜투리로 롤백해줘, 단 출석보드 내용은 다시 롤백될수있으니까 내용은 가지고있어" — 2026-12-22 21:43 KST

- 백업 시각: 2026-12-22 21:51 KST (12:51 UTC)
- 대상 저장소
  - 웹: `kjp1583-art/squad-analyzer` — `main` `3e32141b4e1c3e62d415fdb5cbc655c4354b722e` (PR #380 `v84.42` 릴리스)
  - 봇: `kjp1583-art/squad-naejeon-bot` (private) — `main` `7be0a4bedcae8ba1ff2b375256b7866a7e499c99` *(이번 롤백에서는 코드 변경 없음 — 데이터·API 보존)*
- 이 폴더를 GitHub 에도 보존:
  - `squad-analyzer` 브랜치 `backup/attendance-board-20261222` · 태그 `attendance-board-backup-20261222`
  - `squad-naejeon-bot` 브랜치 `backup/attendance-board-20261222` · 태그 `attendance-board-backup-20261222` (라이브 데이터 포함 — private)

## 무엇을 찾았나 (도입 커밋)

### 웹(squad-analyzer) — 전부 2026-12-16 같은 날 도입
| 커밋 | PR | 내용 |
|---|---|---|
| `fba1ee22269a816c37cbfbc825f178da2eab42a0` | #316 | ⚔️ 내전출석 탭 — 봇 `/attend` 실시간 연동(출석·대기·호출·막판·우선권) **← 내전출석 게시판 도입** |
| `9e0ab2d9` | #319 | 웹 출석 → 디스코드 #내전출석 봇 알림 안내·패치노트 |
| `b896431f` | #326 | 내전출석 대기판 — 진행자 드래그 이동·📋 명단정리 버튼·취소 사유 팝업 |
| `893262df` | #329 | 내전출석 드래그 즉시 반응(낙관적 업데이트) |
| `50a07aed` | #334 | 호출자초대 — 웹 내전출석 명단에서 골라 초대 (분석기 쪽 — 웹 게시판과 별개로 유지) |
| `9e8d4ade` | #337 | 내전출석 버튼 즉시 반응 · 일괄제거 명칭 · 2초 ver 실시간 동기화 |
| `fb8b6d9d` | #335 | **⚔️ 웹 메인 오른쪽 칸을 내전 버튼 네 개로** — 이 커밋 직전(`fb8b6d9d^`)의 홈 오른쪽 칸이 「뉴스 짜투리」 (기사 맛보기 4줄 + 「지면 전체 보기」) |
| `9d565e3e` | #340 | 메인 내전 버튼 — 그 자리에서 처리 · 진행보드 |
| `3ff22d4d` | #344 | 웹 막판선언 버튼 → 💎 우선출석 (홈·출석보드) |

복원한 「뉴스 짜투리」: `fb8b6d9d^` (`⧺ fb8b6d9d 이전 main`)의 `newsTeaserHtml()` 오른쪽 칸 — `fb8b6d9d` 커밋 메시지 "웹 메인 오른쪽 칸을 내전 버튼 네 개로" 그 자체가 버튼 4개가 「기사 목록·지면 전체 보기」를 걷어 내고 들어온 커밋이다. (그 구현 원본은 `code-extracts/newsTeaserHtml_pre335.txt`)

### 봇(squad-naejeon-bot) — 2026-12-16 ~ 12-17 / 이번에는 건드리지 않음
| 커밋 | PR | 내용 |
|---|---|---|
| `60d9db8` | #119 | 내전 출석·대기판 웹 API(`/attend/state`·`/attend/action`) |
| `9c51683` | #121 | 웹 내전출석 → #내전출석 봇 알림 |
| `6a35ec9` | #125 | 웹 출석 취소 — 기존 봇 출석 글을 (취소)로 수정 |
| `b85b9b0` | #129 | 진행자 역할 확대·드래그 이동/순서·명단정리·취소 사유 |
| `8c73086` | #131 | 우선권 출석 글 표기·진행자 제외 |
| `80f219d` | #133 | 드래그 즉시 반응·명단정리는 #내전출석 으로 |
| `ec03fcc` | #137 | 내전출석 버튼 속도개선·2초 ver 동기화 |
| `83ecd84` | #139 | 명단정리 자동 갱신 |
| `3272dbc` | #142 | 명단 오파싱 수정 |
| `4e813af` | #143 | 명단정리 꼬리표·진행자 조작 로그 제거 |
| `e7bdcf3` | #144 | 막판 감지 → #인원호출 카드 대신 웹 출석탭 막판 체크로 반영 |
| `2ae1ccc` | #151 | 대기판·호출자초대 응답 빠르게 |

자세한 목록은 `git/analyzer_attendance_commits.txt`, `git/bot_attendance_commits.txt`.

## 폴더 구성

> ⚠ **이 사본(squad-analyzer public 저장소)에는 봇 소스(`bot/`)와 라이브 출석 명단(`live-data/`)이 빠져 있다.** 둘 다 private 저장소 `squad-naejeon-bot` 의 백업 브랜치 `backup/attendance-board-20261222` 와 워크스페이스 백업 폴더에만 둔다. 아래 폴더 구성의 `bot/`·`live-data/` 설명은 그 private 사본 기준이다.

- `web/index.html` — 롤백 직전 `squad-analyzer` main `3e32141b` 의 `index.html` 원본 전체 (1,698,724 B)
- `web/tests/web_attend_test.py` · `web/tests/web_home_att_btns_test.js` — 내전출석 게시판·홈 버튼 4개 시험 (롤백 PR 에서 삭제한 파일 원본)
- `web/patch_notes_attend_entries.json` — `data/patch_notes.json` 에서 내전출석·버튼 관련 항목 10건 추출
- `web/patch_notes_pre_rollback.json` · `web/tooling_patch_note_pre_rollback.md` — 롤백 직전 패치노트 파일 전체 사본
- `code-extracts/` — `index.html` 에서 떼어 낸 조각(복원용)
  - `web_attend_board.css.txt` — 내전출석 게시판 CSS (원본 lines 3390–3496)
  - `web_home_buttons_4.css.txt` — 홈 버튼 4개 CSS (원본 lines 2725–2734)
  - `web_attend_board_and_home_buttons.js.txt` — 내전출석 게시판 + 홈 버튼 JS 전체 (원본 lines 10855–11563)
  - `newsTeaserHtml_pre335.txt` — 뉴스 짜투리 시절 `newsTeaserHtml()` 원문
- `bot/bot.py` · `bot/CLAUDE.md` · `bot/tests/attend_td_test.py` · `bot/tests/call_assist_test.py` — 봇 main `7be0a4b` 스냅샷 (봇은 손대지 않음 — API·계산 그대로 보존)
- `live-data/` — **2026-12-22 21:51 KST 라이브 출석보드 스냅샷** (`GET /attend/state`, `GET /called` 실제 응답)
  - `attend_state_20261222T125105Z.json` — 진행중 10명(블루 5·레드 5) · 대기 7명 · 호출확정 0 · 막판 0 · ver 206 · 세션 `notice:1584824599064088669`(시작 2026-12-22 15:47:09 KST) · 응답 시각 21:51:05 KST
  - `called_20261222T125105Z.json` — 호출자 0명
  - 응답 헤더 사본 포함
  - ※ 봇 호스트 내부 파일 `call_assist_state.json`(web/prio/mak/webpost/order/summary 등)은 외부에서 직접 받을 수 없어 API 응답으로 확인 가능한 내용을 저장했다.
- `git/` — 관련 커밋·PR 목록과 도입 직전 커밋
- `MANIFEST.sha256` · `MANIFEST.md` — 파일 목록·크기·SHA256 (코드·문서 18개 파일. `live-data/` 4개는 `live-data/MANIFEST.*` 에 따로 — public 저장소 사본에는 live-data 를 넣지 않는다)
- `RESTORE.md` — 다시 내전출석 게시판으로 되돌리는 방법

## 롤백 실행 결과 (요약)
- 롤백 PR: **#381** (https://github.com/kjp1583-art/squad-analyzer/pull/381) · 머지 2026-12-22 22:04:33 KST · 머지 커밋 `0a53eef2699af9b98a03c7e37e12d12f3713afcc` · 롤백 커밋 `ca5fd023ff51ff7a706a5c51509b724e64046456`
- 웹 `index.html`: 내전출석 탭(`#attend` 라우트·딥링크·내비 탭·T_HELP·CSS·JS 전체)과 홈 버튼 4개(.nt-acts·homeAtt*)를 제거하고, `newsTeaserHtml()` 오른쪽 칸을 뉴스 맛보기 4줄 + 「지면 전체 보기」로 복원. `BUILD_ID` 갱신(캐시 무효화).
- 시험: `tests/web_attend_test.py`·`tests/web_home_att_btns_test.js` 삭제(기능 제거에 따른 조치, 백업 보관). `web_patch_notes_test.py`·`web_weekly_body_test.py`·`web_home_v1_test.py`·`web_newpatch_test.py`·`web_lazy_tabs_test.py` 통과, 브라우저 스모크로 홈 `.nt-side .nt-it` 4개·`.nt-open` 1개·`.nt-acts` 0개·pageerror 0 확인.
- 봇 `squad-naejeon-bot`: **변경 없음**. `/attend/state`·`/attend/action` API 와 `call_assist_state.json` 데이터가 그대로 남아 있어, 필요하면 웹만 되돌리면 다시 붙는다. (디스코드 `#내전출석` 출석·인원호출 로직도 그대로)
- 라이브 반영: `main` 머지 → GitHub Pages(legacy, main `/`) 자동 빌드. `https://kjp1583-art.github.io/squad-analyzer/` 에서 확인.
