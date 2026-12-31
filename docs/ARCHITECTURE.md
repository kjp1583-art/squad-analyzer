# ARCHITECTURE — 구성요소와 경계

이 문서는 **무엇이 어디서 돌고, 서로 어떻게 말하는가**만 적는다.
작업 규칙은 [`../CLAUDE.md`](../CLAUDE.md), 결정의 이유는 [`DECISIONS.md`](DECISIONS.md), 디렉토리 지도는 [`../README.md`](../README.md)에 있다.

## 한 장 그림

```
                         HTTPS (공개 API · JSON / 음성)
  ┌───────────────────────────┐  ───────────────────────────▶  ┌────────────────────────────────┐
  │  GitHub Pages 정적 웹 (main)│  ◀───────────────────────────  │  내전봇 경량 API 프록시 (비공개)  │
  │  index.html  banpick.html  │     응답 · data:audio/mpeg     │  POST /banpick/commentary      │
  │  auction.html  auction-    │                                │  /auction/room*  /tourney/*    │
  │  stats.html  analyzer.html │                                │  /use/hit  /visit  /td/*       │
  │  devnotes.html  coach.html │                                │  /attend/*                     │
  └─────────────┬─────────────┘                                └───────┬───────────────┬────────┘
                │ data/*.json · assets/ (같은 저장소 정적 파일)             │               │ 시크릿·권한
                ▼                                                      ▼               ▼
  ┌───────────────────────────┐                              ┌──────────────────┐  ┌───────────────┐
  │  data/ · assets/          │                              │ 비공개 데이터      │  │ GitHub Secrets │
  │  공개 JSON · 음성 · 이미지  │                              │ (기록 시트 · 로그)  │  │ (빌드·정기작업) │
  └───────────────────────────┘                              └──────────────────┘  └───────┬───────┘
                                                                                          │
  ┌───────────────────────────┐    빌드 업로드 / 다운로드     ┌──────────────────────────┐ │
  │  Desktop 분석기 (desktop/) │ ◀──────────────────────────▶ │  GitHub Actions           │◀┘
  │  일반: pywebview + WebView2│                              │  analyzer-release (Win)   │
  │  저사양: tkinter (--low)   │                              │  analyzer-mac-build        │
  │  LCU 읽기 → 계산 → 기록 전송│                              │  analyzer-test-build       │
  └───────────────────────────┘                              │  people-build (30분)       │
                ▲                                             │  link-nickchange (6시간)   │
                │ people.json (identity-data 브랜치)           │  patch-note · signals-relay│
                └─────────── 웹 · 봇 · 분석기 · 툴링이 함께 읽음 ─┴────────────┬──────────────┘
                                                                              │ 결과물만 PR로 반영
                                                              ┌──────────────┴───────────────┐
                                                              │  비공개 협업 허브               │
                                                              │  (운영·규칙·회의 · 기획안·표준안)  │
                                                              └──────────────────────────────┘
```

## 구성요소

| 구성요소 | 어디 | 하는 일 |
|---|---|---|
| GitHub Pages 정적 웹 | `main` 루트 | 빌드 없이 HTML·JS·CSS·`data/*.json`·`assets/`를 그대로 서빙. 페이지 하나가 한 파일인 경우가 많다 |
| 내전봇 경량 API 프록시 | 비공개 저장소·호스팅 | 웹이 시트·키를 직접 만지지 않도록 앞단에서 받아 처리. 실시간 해설·경매 방·대회 신청·이용률·타워디펜스 방·출석 명단 API를 제공 |
| Desktop 분석기 | `desktop/` | Python(PyInstaller, Windows는 onedir zip / macOS는 `.app`). LoL 클라이언트(LCU)에서 대기실·밴픽·종료를 읽어 팀 밸런스·내부티어·기록을 계산한다. 일반 모드는 `pywebview`(Windows Edge WebView2 / macOS WKWebView)로 `desktop/web_ui/`를 띄우고, 엔진·모듈이 없으면 저사양 `tkinter`(`--low`)로 자동 폴백한다 |
| GitHub Actions | `.github/workflows/` | 분석기 빌드·릴리스, macOS 빌드·릴리스 첨부, 공용 신원표 생성, 닉변 기록, 패치노트 발송, 신호 릴레이, 시트 정리 작업. `main` push 시 Pages 배포는 GitHub가 자동 수행 |
| 비공개 협업 허브 | 저장소 밖 | 운영 규칙·회의 결론·기획안·표준안·프로토콜이 모이는 곳. 이 저장소에는 결과물(코드·문서·데이터)만 들어온다 |

## 웹 페이지별 역할과 연동

| 페이지 | 핵심 역할 | 읽고 쓰는 것 |
|---|---|---|
| `index.html` | 클랜 전적검색·내부티어·주간스쿼드·멸망전·미니게임 포털·댓글 | `data/*.json`(패치노트·주간스쿼드·보관호 등), `people.json`(identity-data), Riot Data Dragon, 공개 경매 API, 봇 `/use/hit`·`/visit`; 댓글·스크림 릴레이는 Apps Script |
| `banpick.html` | 20턴 밴픽 시뮬레이터 — 하드 피어리스(Bo1/3/5)·30초 타이머·해시 공유 링크·5인 로스터·라인별 선수카드·드래그 스왑·최종 배치 | 정적: `assets/banpick/voice/manifest.json?v=CAST_VER`(103팩), `assets/banpick/bgm_01~02.mp3`(직접 `sfx_*` 교체 슬롯도 로컬). 실시간: 봇 `POST /banpick/commentary` — `mode:"close"`(20턴 완료 3단 마무리, 20초 타임아웃)·`mode:"turn"`(매 턴 한 줄, 4.5초). 실패·타임아웃·`template_only`면 조용히 로컬 팩으로 폴백 |
| `auction.html` | 실시간 경매 — 진행자·팀장·관전 화면, 12팀 경매장, 2-in-1 대회 참가 신청 모달 | 봇 `/auction/room`(생성)·`/auction/room/{id}`·`…/start`·`…/bid`·`…/close`·`…/undo`·`…/pause`·`…/finish`·`…/export`; 봇 `/tourney/signups?id=current`·`/tourney/signup`·`/tourney/signup/cancel`. 봇이 응답하지 않으면 같은 브라우저 안 로컬 데모(`?demo=1`)로 폴백. 종료 시 `data/auctions.json`과 같은 스키마 JSON 내보내기 |
| `auction-stats.html` | 경매 아카이브 분석(팀 지출·포지션별 낙찰가·적정가 괴리·팀장 성향) | `data/auctions.json` 하나만 읽는다(외부 API 없음). 스키마는 [`auctions-schema.md`](auctions-schema.md) |
| `analyzer.html` | 분석기 소개·스크린샷·Windows/macOS 다운로드 | `version.txt`, `releases/latest` 다운로드 링크 |
| `devnotes.html` | 버전별 개발자 노트 | `data/devnotes.json` |
| `coach.html` | 스해분PRO(밴픽 추천·인게임 AI 브리핑) 안내 | 정적 안내 페이지 |
| 미니게임 — `brjang.html`·`brjhunt.html`·`survivors.html`·`aricafe.html`·`brjvolley.html`·`liar.html`·`mbti.html`·`novel.html`·`towerdef_godot/` 등 | 웹 미니게임, 일부는 Godot 웹 빌드(`godot/` 소스 → `towerdef_godot/`·`aricafe_godot/` 내보내기) | `usage.js` → 봇 `POST /use/hit`·`/visit`(30분 1회, 로그인 시 디스코드 토큰 동봉). 타워디펜스 방·로그는 봇 `/td/*`(자세한 계약은 `CLAUDE.md`) |
| `usage_dash.html` | 미니게임 이용률(운영자 전용 · 어디에도 링크하지 않음) | 봇 `POST /use/stats`(소유자만) |

## 데이터 흐름

- **정적 데이터 (빌드 없음)**: `data/*.json`·`assets/*` → 페이지가 직접 `fetch`. 수정은 파일을 고쳐 `main`에 머지하는 것이 곧 배포다.
- **실시간(선택)**: 웹 → 봇 공개 API → 응답(JSON·`data:audio/mpeg`). 봇이 없거나 느리면 페이지의 로컬 기능으로 **조용히 폴백**한다 — 밴픽 해설은 로컬 팩, 경매는 로컬 데모.
- **이름**: `tooling/people_build.py`가 `identity-data` 브랜치의 `people.json`(30분마다)을 만들고 웹 `who()`·봇·분석기·툴링이 함께 읽는다. 화면에 이름을 찍기 전에 반드시 이 표를 거친다.
- **분석기**: LCU → `desktop/` 계산 → 기록·알림은 비공개 봇·시트로. 배포 파일은 Actions가 빌드해 GitHub Release에 올리고 앱이 자동 업데이트한다.
- **공통 규칙**: 내부티어 산식은 웹(`index.html`)과 분석기(`desktop/tier_eval.py`)가 한 벌이고, `tests/tier_eval_parity_test.py`가 두 곳의 상수와 결과를 대조한다.

## 저장소 경계

| 구분 | 위치 | 들어가는 것 |
|---|---|---|
| 공개 본체 (이 저장소) | GitHub public | 웹 페이지·정적 자산·공개 `data/*.json`·분석기 소스·툴링·시험·문서. 비밀값·개인정보 없음 |
| 비공개 봇 | 비공개 저장소·호스팅 | API 런타임, 시크릿, 회원 데이터 접근, 자체 갱신 |
| 비공개 데이터 | 저장소 밖(기록 시트·로그) | 내전 기록과 운영 자료 |
| 비공개 협업 허브 | 저장소 밖 | 운영 규칙·회의·기획안·표준안 |

원칙:

- **키는 공개 저장소에 없다.** 키·토큰은 GitHub Secrets(빌드·정기작업)와 봇 호스트 환경에만 둔다. `.github/workflows/check-secrets.yml`은 Secret의 길이·base64 유효성만 확인하고 내용은 출력하지 않는다.
- **공개 저장소에 쓰지 않는 것**: API 키·토큰·비밀번호, 이메일·전화번호·실명·생년월일 원값, 회사·개인 정보, 비공개 협업 허브의 주소·계정 ID·내부 대화. 필요하면 "비공개 협업 허브"라고만 쓴다.
- **공개 웹은 공개 API만 호출한다.** 쓰기·권한·개인정보 판단은 봇이 하고, 웹은 키를 갖지 않는다.
- **정기 데이터는 `main`이 아닌 별도 브랜치(`identity-data`)에 올린다** — 30분마다 `main`이 바뀌면 GitHub Pages가 매번 재배포되기 때문이다.
- **비공개 허브의 내용을 공개로 옮기지 않는다.** 허브의 표준안·회의 결론은 여기서 코드·문서·데이터로 구현된 결과만 남는다.
