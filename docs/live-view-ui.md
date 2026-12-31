# 세컨드 모니터 라이브 뷰 UI (`desktop/web_ui/live_view.html`)

2026-12-31 합의(`20261231-second-monitor-live-view`)에 따른 세로 패널형 **3패널 라이브 뷰**(기본 `520×940`, 최소 `420×640`)의 화면 계약이다.
데이터는 공식 Live Client Data API(`https://127.0.0.1:2999/liveclientdata/allgamedata`)만 읽고, 뮤즈의 `live_snapshot` v1 계층이 `window.LIVE_VIEW.applySnapshot(snap)` 으로 주입한다.
이 문서는 **화면이 읽는 필드·클랜 표시 규칙·수동 타이머·정책 체크리스트**만 정한다(스냅샷 생성·폴링·창 라우팅은 뮤즈 몫).

## 1. 여는 법 · 배선

- pywebview 두 번째 창은 **쿼리 없는 `live_view.html`** 을 연다(기존 FixCode-0159: `file://...html?demo=1` 은 파일명 일부로 해석됨). 창 제목·크기·위치·`live_view_pos/live_view_size` 저장은 창 라우팅 쪽 몫.
- 스냅샷 주입: `window.evaluate_js("window.LIVE_VIEW.applySnapshot(" + json + ")")` — 1초마다(창이 열려 있을 때만).
- `validGame=false` 스냅샷을 넣으면 화면이 스스로 숨는다(`#lvRoot.hidden = true`, 다음 정상 스냅샷에 복귀). `--low` 에서는 창 라우팅 자체를 열지 않는다.
- 브라우저 미리보기: `live_view.html?demo=1`(진행 중) · `?demo=waiting`(대기 중) · `?demo=hidden`(비커스텀 숨김). `file://` 에서는 해시(`#demo=1`)도 된다.
- 공개 API: `window.LIVE_VIEW.applySnapshot(snap)` · `demo(mode)` · `getState()`(시험·디버그용) · `version === 1`.

## 2. 표시 필드 화이트리스트 (live_snapshot v1)

화면에 그리는 값은 아래 키와 그 단순 가공(포맷·차이 계산)뿐이다. `me.puuid`·`opponent.puuid`·`opponent.riotId` 는 읽지 않거나(개인 식별자) 표시하지 않는다.

| 스냅샷 키 | 화면 위치 | 표시 방식 |
|---|---|---|
| `ok` | 상태 배지 | `false` 면 마지막 보드에 '대기 중'만 남긴다 |
| `validGame` | 루트 숨김 게이트 | `false` → `#lvRoot.hidden = true` |
| `status` | 상태 배지 | `"진행 중"` 이면 초록 점등, 그 밖엔 '대기 중' |
| `gameTime` | 상단 시계 | `mm:ss`, 진행 중이면 받은 시각 뒤로 로컬 1초 보정 |
| `me.championId/championName/position/level/cs/kills/deaths/assists/items[]/spellKeys[]` | ① 내 카드 | 챔프 초상(로컬 `assets/champs`), 포지션 한글, Lv, KDA, CS, 아이템 7칸, 장착 스펠 2개, 궁 카드 |
| `opponent.(같은 키)` + `riotId` | ① 상대 카드 | 내 포지션 기준 '같은 라인 상대'로 표시. `riotId` 는 부제로만(길면 말줄임) |
| `opponent.clan.tier` / `nemesisLabel` | 상대 카드 '클랜' 줄 | §3 |
| `csPerMin` | 상단 `CS/분` 칩 | 소수 1자리 |
| `objectTimers[].key/nextSpawnAt/remaining/state` | ③ 오브젝트 4카드 + '다음' 요약 | §4 |
| `manualTimers[]` | ② 수동 타이머 | 로컬에 없는 타이머만 이어받기(§5) |

보조 계산은 스냅샷 값의 차이뿐이다: 요약 줄 `CS 격차 = me.cs - opponent.cs`, `레벨 격차`, `킬 격차`, `데스 (나/상대)`. **추정·예측 값은 만들지 않는다.**

## 3. 클랜 맞춤 카드 표시 규칙

- 매칭은 스냅샷 계층이 로컬 데이터(`CLAN_TIERS`·`tier_of`, 인간상성 `nemesisOf`)로만 채운다(새 수집·외부 조회 없음).
- `clan.tier` 가 비어 있거나 `clan` 이 `null` 이면 **'미등록'** 배지를 회색으로 표시한다.
- `clan.nemesisLabel` 은 문자열이 있으면 보라 배지로 그대로 보여 주고 없으면 배지를 숨긴다.
- 표시 예: `내부티어 A+` + `인간상성 · 3승 1패` / 모르는 닉 → `미등록`.

## 4. 오브젝트 카드 (`objectTimers`)

- 카드 순서 고정: `dragon`(드래곤) · `voidgrubs`(공허유충) · `herald`(전령) · `baron`(바론). 없는 키는 `—`.
- `remaining > 0` 이면 큰 글씨로 `m:ss` 카운트다운(진행 중일 때 받은 시각 기준 로컬 보정), 30초 이하는 강조색. `nextSpawnAt` 은 아래 `생성 mm:ss` 로 보조 표시.
- `state` 는 흔한 영문 값을 한글로 옮겨 표시한다(`waiting→생성 대기`, `soon→곧 생성`, `alive→생성됨`, `dead→처치됨`, `done→종료`), 모르는 문자열은 그대로 보여 준다.
- 헤더 우측 '다음' 요약 = 남은 시간이 가장 짧은 오브젝트. 대기 상태면 `대기 중`.
- 진행 중이 아니고 `ok=false` 인 구간에는 마지막 보드만 '대기 중' 배지로 흐리게 남긴다.

## 5. 수동 타이머 (`manualTimers`·로컬 상태)

- **소환사 주문 9종 기본 쿨표**: 점멸 `SummonerFlash` 300 · 순간이동 `SummonerTeleport` 300 · 점화 `SummonerDot` 180 · 탈진 `SummonerExhaust` 240 · 회복 `SummonerHeal` 240 · 방어막 `SummonerBarrier` 180 · 정화 `SummonerBoost` 240 · 유체화 `SummonerHaste` 240 · 강타 `SummonerSmite` 15 (패치 26.x · Data Dragon 16.24.1 `summoner.json` cooldown). 기본값일 뿐이다.
- 진영 세그먼트 `상대`(기본) / `나` — 고른 진영의 타이머를 9종 타일에 크게, 반대 진영 타이머는 타일 아래 미니 표시(나=파랑, 상대=빨강). 장착 스펠(`spellKeys`)은 점으로 표시.
- **아이콘 탭 = 시작 / 다시 탭 = 리셋.** 남은 초는 `m:ss` 로 카운트다운, 0초가 되면 `0:00` 준비 상태.
- **초 입력칸 수정 → 이 PC에 저장**(`localStorage` `squad.liveView.spellCd.v1`, 스펠 키별) → 다음 클릭부터 그 값. 실행 중에 고치면 그 타이머 길이도 바뀐다.
- **궁극기는 고정표가 없다.** 진영별 챔피언 궁 카드에 초를 입력하고 탭하면 시작, 다시 탭하면 리셋. 입력값은 **챔피언 ID별**로 기억한다(`localStorage` `squad.liveView.ultCd.v1`). 비어 있으면 시작하지 않고 입력칸에 포커스.
- 자동 감지·게임 상태 연동 없음. 게임 종료(`status != '진행 중'`)·새 게임(내 챔프 변경·시계 되감김)·`validGame=false` 에서 초기화된다(저장한 초 입력값은 유지).
- 스냅샷 `manualTimers` 에 로컬에 없는 타이머(`remaining > 0`)가 있으면 `id`(`spell|ult:<me|opp>:<key>`) 기준으로 이어받는다. 로컬 탭이 항상 우선.

## 6. 라이엇 정책 체크리스트

- [x] 데이터 출처는 공식 Live Client Data API(2999)만 — 화면은 `fetch/XHR/WebSocket/EventSource` 0건, 새 수집·외부 조회 0. (이미지 폴백으로 Riot Data Dragon 정적 PNG 1곳만 허용, 실패 시 로컬 대체)
- [x] 2999가 주지 않는 값(상대 위치·정글 캠프·스펠/궁 자동 쿨) 추정·예측 0.
- [x] 메모리 읽기·화면 캡처·키보드/마우스 자동 입력 0.
- [x] 표시 필드는 `live_snapshot` v1 화이트리스트(§2) 밖 사용 금지. `puuid` 미표시.
- [x] 클랜 카드는 로컬 데이터 매칭만, 모르는 닉은 '미등록'.
- [x] `validGame=false` 면 화면 숨김(사설 내전 전용).
- [x] `--low` 비활성·webview 미import 유지(창 라우팅 쪽 몫 — 화면은 브라우저를 만들지 않는다).
- [x] 자동 팝업 아님(수동 개폐), 테두리 없는 오버레이·topmost 미사용은 창 라우팅 쪽 설정.
- [x] 개인정보·실명 0, UI 이모지 0(DESIGN.md 규칙), 네이티브 `title` 툴팁 0(`web_ui_test.py` 규칙).

## 7. 검증

```bash
python3 tests/web_live_view_test.py   # 정적 점검 + Playwright(520×940 · 420×640 · 대기 중 · validGame=false · 수동 타이머·localStorage)
```

- 스크린샷: `docs/img/live_view_520x940.png` · `docs/img/live_view_420x640.png` · `docs/img/live_view_waiting_520x940.png`
- 자산: `desktop/web_ui/assets/live/Summoner*.png`(9종), `assets/live/items/*.png`(샘플 아이템 13종), 챔피언 초상은 기존 `assets/champs/*.png`, 폰트는 기존 `fonts/`.
- 밴픽(`banpick.html` · `tests/web_banpick_test.py`)은 건드리지 않는다.
