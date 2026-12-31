# AGENTS.md — 모든 AI 에이전트 공용 진입점

이 저장소에서 일하는 AI 에이전트는 도구를 가리지 않고 작업 전에 이 파일을 먼저 읽는다.
규칙이 서로 어긋나면 [`CLAUDE.md`](CLAUDE.md) → [`OPERATIONS.md`](OPERATIONS.md) → 이 파일 순으로 우선한다.
무엇이 어디 있는지는 [`README.md`](README.md), 구조는 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)에 있다.

## 일하는 방식: 선(先)제작 · 후(後)고정

1. **먼저 돌아가게 만든다** — 1판을 빠르게 구현하고, 시험으로 확인하고, 머지·배포한다.
2. **돌아간 직후 핵심만 고정한다** — 바뀐 결정의 핵심 5줄을 문서 또는 [`docs/DECISIONS.md`](docs/DECISIONS.md) 항목으로 남긴다.
3. **설계서를 다 쓰려고 멈추지 않는다.** 문서는 이미 돌아가는 코드를 설명하는 데 쓴다.
4. 단, **되돌리기 어려운 결정**(기존 데이터 이관·행 수정·분석기 릴리스)은 만들기 전에 근거와 승인을 확인한다.

## 필수 원칙

- **PR 단위로 작업한다.** `main`에 바로 밀지 않는다. 작업 브랜치 → PR → 시험·점검 통과 → 머지. 웹은 `main` 머지가 곧 GitHub Pages 배포다.
- **머지 전에 시험을 돌려 통과를 확인한다.** 바꾼 영역의 시험을 `python3 tests/<파일>.py`로 돌리고 결과(`ALL PASS` 등)를 PR 본문에 적는다. 웹 시험은 Playwright 브라우저 시험이거나 정적 검사다.
- **같은 값을 두 곳에서 쓰면 한 커밋에서 같이 고친다.** 예: 내부티어 산식(`index.html` ↔ `desktop/tier_eval.py`), 공용 신원표(`tooling/people_build.py` → `people.json`)를 읽는 쪽들.
- **정적 자산을 바꾸면 캐시버스터를 올린다.** 웹: `index.html`의 `BUILD_ID`, `banpick.html`의 `CAST_VER`(→ `manifest.json?v=`·음성 mp3 `?v=`), `<script src="...?v=">`·이미지 `?v=`. 안 올리면 GitHub Pages 캐시 때문에 옛 파일이 보인다.
- **UI 이모지를 넣지 않는다.** 아이콘은 인라인 SVG, 상태 표시는 텍스트·이미지 배지로 한다. 웹 시험 다수가 UI 이모지 0건을 검사한다(예: `tests/web_banpick_test.py`, `tests/web_auction_test.py`).
- **공개 저장소다 — 비밀·개인정보를 쓰지 않는다.**
  - API 키·토큰·비밀번호·자격증명, 이메일·전화번호·실명·생년월일 원값·회사 정보·개인 사정을 코드·문서·커밋·PR 본문·스크린샷에 남기지 않는다.
  - 비밀값은 GitHub Secrets 또는 호스트 환경변수에만 둔다. 어디에 있는지·어떻게 쓰는지만 적는다.
  - **비공개 협업 허브(운영·규칙·회의)** 의 주소·계정 ID·내부 대화는 공개 저장소에 옮기지 않는다. 필요하면 "비공개 협업 허브"라고만 쓴다.
  - 내전봇은 비공개 저장소다. 공개 웹은 그 공개 API만 호출한다([docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
- **사람 이름은 공용 신원표를 거친다.** 화면·표에 이름을 찍거나 이름 키 표를 조회할 때는 `people.json`(웹 `who()`, 툴링 `people_build.current_name`)을 쓴다. 사람 묶기를 새로 구현하지 않는다([CLAUDE.md](CLAUDE.md) 「공용 신원표」 절).
- **패치노트는 기능과 같이 나간다.** 클랜원 눈에 보이는 변화는 `data/patch_notes.json`에 항목(`id`·`date`·`tag`·`area`·`title`·`lines`)을 같은 커밋에 넣는다.
- **문서는 복사하지 말고 링크한다.** 아래 단일 출처에 이미 있는 내용을 새 문서에 다시 쓰지 않는다.
- **커밋 메시지·PR 본문·코드 주석에 모델 이름을 적지 않는다.**
- **분석기(`desktop/`) 릴리스는 명시적 지시가 있을 때만** 한다. 웹·데이터 수정과 섞지 않는다.

## 머지 전 체크리스트

1. 바꾼 영역의 시험을 돌려 `ALL PASS`를 확인했고, 그 결과를 PR 본문에 적었다.
2. 정적 자산을 바꿨으면 `BUILD_ID`·`CAST_VER`·`?v=`를 올렸다.
3. `git diff --stat`에 의도하지 않은 파일이 없다.
4. 공개 저장소에 비밀값·개인정보·비공개 협업 허브 내용이 없다(`grep`으로 확인).
5. 클랜원 눈에 보이는 변화면 `data/patch_notes.json` 항목을 같은 커밋에 넣었다.
6. 바뀐 기술·UX 결정이 있으면 `docs/DECISIONS.md`에 날짜·결정·이유로 고정했다.

## 자주 쓰는 명령

```bash
python3 -m http.server 8000                  # 웹 로컬 확인 (http://localhost:8000/)
python3 tests/web_banpick_test.py            # 밴픽 시험 (Playwright)
python3 tests/web_auction_test.py            # 경매 시험 (Playwright)
python3 tests/web_auction_stats_test.py      # 경매 분석 정적 검사 (외부 라이브러리 없음)
python3 tests/tier_eval_parity_test.py       # 웹·분석기 내부티어 산식 일치
```

## 문서 단일 출처 지도

| 문서 | 이 문서가 답하는 질문 |
|---|---|
| [`README.md`](README.md) | 30초 온보딩 — 라이브 페이지·디렉토리·실행·읽는 순서 |
| [`CLAUDE.md`](CLAUDE.md) | 작업 규칙·사고 기록·안 되는 것 — 규칙의 단일 출처(최우선) |
| [`DESIGN.md`](DESIGN.md) | 웹·데스크톱 공용 디자인 토큰과 컴포넌트 규범 |
| [`OPERATIONS.md`](OPERATIONS.md) | 릴리스 정책·패치노트·닉변 기록 같은 운영 정책 |
| [`SECURITY.md`](SECURITY.md) | 보안 정책·취약점 신고 절차(현재 GitHub 기본 템플릿) |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | 구성요소·데이터 흐름·엔드포인트·저장소 경계 |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | 최근 확정된 기술·UX 결정 — 경량 ADR(날짜·결정·이유) |
| [`docs/auctions-schema.md`](docs/auctions-schema.md) | `data/auctions.json` 경매 아카이브 스키마 |
| [`desktop/README.md`](desktop/README.md) | 분석기 설치·다운로드·macOS·소스 빌드 |
| [`tooling/improve/LOOP.md`](tooling/improve/LOOP.md) | 자동 개선 루프 헌장(자율 등급·절차) |

## 새 결정을 문서에 고정할 때

- `docs/DECISIONS.md` 맨 위(최신)에 **날짜 · 결정 · 이유** 세 줄로 항목 하나를 추가하고, 근거 커밋·PR 번호를 한 줄 덧붙인다.
- 구조가 바뀌면 `docs/ARCHITECTURE.md`의 그림과 표를 같은 PR에서 고친다.
- 이 파일에는 도구와 무관한 공용 규칙만 둔다. 특정 도구 전용 지침은 여기에 늘리지 않는다.
