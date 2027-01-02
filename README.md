# SQUAD.GG — squad-analyzer

리그 오브 레전드 클랜 **SQUAD.GG**의 공개 저장소. 클랜 전적 웹사이트(GitHub Pages 정적 페이지), 데스크톱 분석기, 실시간 경매, 밴픽 시뮬레이터, 미니게임의 소스와 공개 데이터를 담는다.

- 웹: <https://kjp1583-art.github.io/squad-analyzer/> (`main` 머지 = 자동 배포)
- 분석기 최신 정식 릴리스: [releases/latest](https://github.com/kjp1583-art/squad-analyzer/releases/latest) · 현재 버전 `84.48` ([`version.txt`](version.txt))
- 비공개로 운영하는 내전봇·운영 기록·회의는 이 저장소 밖에 있다 → [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) 「저장소 경계」

## 라이브 페이지

| 페이지 | 파일 | 주소 | 역할 |
|---|---|---|---|
| 홈 · 전적검색 | `index.html` | <https://kjp1583-art.github.io/squad-analyzer/> | 클랜원 전적·내부티어·주간스쿼드·멸망전·미니게임 포털 |
| 분석기 다운로드 | `analyzer.html` | <https://kjp1583-art.github.io/squad-analyzer/analyzer.html> | 스쿼드해체분석기(Windows·macOS) 소개·다운로드 |
| 밴픽 시뮬레이터 | `banpick.html` | <https://kjp1583-art.github.io/squad-analyzer/banpick.html> | 20턴 드래프트·하드 피어리스(Bo1/3/5)·실시간 해설·BGM |
| 실시간 경매 | `auction.html` | <https://kjp1583-art.github.io/squad-analyzer/auction.html> | 진행자·팀장·관전 경매장 + 2-in-1 대회 참가 신청 |
| 경매 분석 | `auction-stats.html` | <https://kjp1583-art.github.io/squad-analyzer/auction-stats.html> | `data/auctions.json` 아카이브 분석 |
| 개발자 노트 | `devnotes.html` | <https://kjp1583-art.github.io/squad-analyzer/devnotes.html> | 버전별 변경 메모(`data/devnotes.json`) |
| 스해분PRO | `coach.html` | <https://kjp1583-art.github.io/squad-analyzer/coach.html> | 밴픽 추천·인게임 AI 브리핑 안내 |

그 밖의 루트 HTML은 미니게임·운영용 보조 페이지다 — 예: `brjang.html`(브장신 키우기), `brjhunt.html`(사냥터), `survivors.html`(흐접새우 서바이벌), `aricafe.html`(아리 카페), `liar.html`(라이어 게임), `mbti.html`(롤 MBTI), `novel.html`(스콰드 생존게임), `draft.html`(토너먼트 팀 드래프트), `recap.html`(시즌 결산), `towerdef_godot/`(Godot 타워디펜스 웹 빌드).

## 디렉토리 지도

| 경로 | 무엇이 있나 |
|---|---|
| `*.html` (루트) | GitHub Pages가 그대로 서빙하는 정적 페이지. 대부분 페이지 하나에 HTML·CSS·JS가 다 들어 있다 |
| `desktop/` | 데스크톱 분석기(Python) — `squad_analyzer.py`, 하이브리드 UI(`ui_mode.py`·`web_ui/`), `tier_eval.py`, `position_assign.py`, 빌드 spec. 설치·빌드는 [`desktop/README.md`](desktop/README.md) |
| `assets/` | 웹 정적 자산 — 밴픽·경매 BGM/보이스 팩, 분석기 스크린샷, 페이지별 이미지 |
| `data/` | 웹이 읽는 공개 JSON — `patch_notes.json`, `weekly_review.json`, `weekly_archive/`, `devnotes.json`, `auctions.json`, `guides.json` 등 |
| `tests/` | Python·Node 시험. 웹 시험은 Playwright 브라우저 시험이거나 외부 라이브러리 없는 정적 검사 |
| `docs/` | 설계·스키마 문서 — [`ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`DECISIONS.md`](docs/DECISIONS.md), [`auctions-schema.md`](docs/auctions-schema.md) 등 |
| `tooling/` | 데이터 생성·이관·검증 스크립트. `tooling/improve/` — 자동 개선 루프([`LOOP.md`](tooling/improve/LOOP.md)) |
| `img/`, `audio/` | 미니게임·배너 이미지와 음원 |
| `godot/`, `towerdef_godot/`, `aricafe_godot/` | Godot 미니게임 소스(`godot/towerdef`·`godot/aricafe`)와 그 웹 빌드(wasm·pck) |
| `.github/workflows/` | GitHub Actions — 분석기 빌드·릴리스, 정기 데이터 작업, 시크릿 점검 |
| `deploy/`, `lab/` | 배포 스냅샷, 승인 전 기획 미리보기(`lab/P-*.html`) |

## 빠른 실행 · 시험

웹은 빌드가 없다. 루트를 정적으로 열거나 로컬 서버로 열면 된다.

```bash
python3 -m http.server 8000          # http://localhost:8000/banpick.html

# 웹 정적 검사 (외부 라이브러리 없음)
python3 tests/web_auction_stats_test.py

# 브라우저 시험 (Playwright 필요 · 로컬 서버는 시험이 직접 띄운다)
python3 tests/web_banpick_test.py
python3 tests/web_auction_test.py

# 분석기·데이터 시험 예
python3 tests/position_assign_test.py
python3 tests/tier_eval_parity_test.py
python3 tests/people_build_test.py
```

시험 파일 머리말(`"""…"""`)에 그 시험이 보는 것과 실행법이 적혀 있다. 전체 목록은 `ls tests/`.

## 배포

- **웹**: `main`에 머지하면 GitHub Pages가 자동 재빌드한다. `index.html`의 `BUILD_ID`, `banpick.html`의 `CAST_VER` 같은 `?v=` 캐시버스터를 같이 올린다.
- **분석기**: GitHub Actions `Analyzer build & release`(Windows)·`Analyzer macOS build`(arm64·x86_64)로 빌드해 GitHub Release에 올린다. 정식 릴리스는 명시적 지시가 있을 때만([`OPERATIONS.md`](OPERATIONS.md)).
- **데이터**: 정기 워크플로(`people-build.yml` 등)가 가공한 공개 자료를 `main`이 아닌 별도 브랜치(`identity-data`)에 올린다 — Pages 재배포를 피하기 위해서다.

## 처음 오는 AI / 개발자가 읽는 순서

1. [`AGENTS.md`](AGENTS.md) — 모든 AI 에이전트 공용 진입점: 일하는 방식·필수 원칙·문서 지도
2. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — 구성요소·데이터 흐름·저장소 경계
3. [`CLAUDE.md`](CLAUDE.md) — 작업 규칙·사고 기록·배포 규칙(규칙이 어긋나면 이 문서가 최우선)
4. [`docs/DECISIONS.md`](docs/DECISIONS.md) — 최근 확정된 기술·UX 결정(경량 ADR)

디자인 토큰은 [`DESIGN.md`](DESIGN.md), 운영 정책은 [`OPERATIONS.md`](OPERATIONS.md), 보안 신고는 [`SECURITY.md`](SECURITY.md)를 본다.
