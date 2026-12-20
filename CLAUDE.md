# 작업 규칙 — squad-analyzer / squad-naejeon-bot

## 🗞 패치노트는 기능과 같이 나간다 (2026-09-15 사장님 지시)
> "브장신키우기 패치노트가 너무 안 발송되는데 / 클랜원들이 뭐가 바뀌는지 하나도 인지를 못하고 있어"

봇은 10분마다 조용히 자기를 갱신한다. 그래서 **공지를 따로 넣지 않으면 아무도 모른 채 지나간다.**

**클랜원 눈에 보이는 변화를 배포할 때는 `data/patch_notes.json` 에 항목을 같이 넣는다.**
- 새 콘텐츠·아이템·명령어, 확률/수치 조정, 눈에 띄는 버그 수정 → **넣는다**
- 내부 리팩터링, 로그, 테스트, 성능 → 넣지 않는다

### 형식
```json
{ "id": "2026-09-15-무엇",   // 한 번 배포하면 절대 바꾸지 않는다(봇의 '공지함' 기록 키)
  "date": "2026-09-15",
  "tag": "신규|개편|변경|밸런스|수정",
  "area": "brj|squad",   // brj = 브장신 키우기·레이드·브장신 아이템 / squad = 그 밖(내전·웹·분석기·봇 일반)
  "game": "sv",   // 선택 — 흐접새우 서바이벌(survivors.html) 변경일 때만. 아니면 줄 자체를 빼도 된다
  "title": "🍣 한 줄 제목",
  "how": "채널에 아카보시",   // 쓰는 법(없으면 "")
  "lines": ["클랜원이 읽는 말로. 커밋 메시지 말고.", "**굵게** 와 `코드` 만 먹는다."] }
```
새 항목은 `notes` **배열 맨 앞**(최신 우선). 날짜 내림차순을 유지한다.

**`area` 는 반드시 넣는다** (2026-09-28 사장님 지시 "브키도감 패치노트에는 브장신키우기에 관련된 패치노트만").
웹 `isBrjPatch`(패치바)와 봇 `#브장신키우기` 공지·`패치노트` 채팅(`_brj_patch_is_brj`)은 **`"brj"` 만** 보여 준다.
`"squad"` 항목은 봇이 공지 없이 '본 것'으로만 기록한다(나중에 몰려 나오지 않게). area 가 빠진 항목은 제목·본문 키워드
(브장신·레이드·사료·가챠·장터·스킨 …)로 가르지만 그건 옛 항목용 안전망이다 — 새 항목은 직접 적는다.

**흐접새우 서바이벌 변경이면 `"game": "sv"` 를 같이 넣는다** (2026-10-08 사장님 지시 "흐접새우 패치노트만 따로 볼 수 있는 대시보드").
`survivors.html` 첫 화면의 「🗞 패치노트」 대시보드(`isSvPatch`)가 이 값으로 모은다 — 캐릭터·무기·보스·유물·모드·순위표·첫 화면 UI·서바이벌 기록처럼
**게임 자체**가 바뀐 항목만. 브장신 키우기·내전·분석기·스콰드 노벨·주간스쿼드는 넣지 않는다. 키는 `area` 바로 뒤에 둔다. `game` 이 없는 옛 항목은
`how`/`title` 에 "흐접새우 서바이벌" 이 있을 때만 서바이벌로 본다(안전망). 봇은 `game` 을 읽지 않으므로 `area` 규칙은 그대로다.

### 이게 어떻게 쓰이나 — 출처는 이 파일 하나
- **웹**: ~~브키도감 🗞 패치노트 탭~~ — 2026-11-22 사장님 지시로 웹 브키도감 탭 자체를 삭제했다(`#brj/…`·가이드북 주소는 `brjhunt.html` 로 넘김). 웹에서 이 파일을 읽는 곳은 홈 패치바·흐접새우 서바이벌 대시보드(`isSvPatch`)뿐
- **봇**: 부팅 뒤 `_brj_patch_announce()` 가 raw.githubusercontent 로 읽어 **아직 공지 안 한 것만**
  **패치노트 채널 한 곳**(`PATCH_CHANNEL_ID` = 1521310311158911127 · 2026-10-23 사장님 지시 「패치노트는 거기로만 쏴라」 — 브장신·스쿼드 둘 다. 다른 채널에 공지를 새로 만들지 말 것)에 올리고 최신 것을 **고정(pin)** 한다. 공지한 id 는 `brj_patch_seen.json` 에 남는다
  (봇이 10분마다 재시작하므로 메모리에 두면 무한 반복된다).
- 클랜원은 채널에 `패치노트` 라고 쳐서 언제든 다시 볼 수 있다.

둘이 같은 파일을 보므로 **웹과 디스코드가 어긋날 일이 없다.** 한쪽만 고치지 말 것.

## 🔚 막판 알림·호출자초대 (2026-11-27 사장님 지시)
- **`_MAKPAN` 개시는 명시적 표현만** — `_makpan_open`(막판 / 막판조사 / 막판(…)). '막판각?' 같은 잡담으로 조사가 열리면 안 된다.
- 조사 중 `취소·안 함·한 판 더·빼줘` 는 `_makpan_withdraw` → **그 사람만** 목록에서 뺀다(전에는 '막판' 이 든 문구가 목록을 통째로 리셋).
- 인게임 진입(`_in_prog_now and not was_in_prog`)에서 `_makpan_notify_start()` → `🔚 [막판알림] h=… n=…` 마커를 DATA 웹훅(없으면 결과 웹훅)으로.
  h = 이름들 + 20분 버킷 → 여러 인스턴스가 같이 쏴도 봇이 1회만 표시. 결과 리포트의 `🔚 막판 선언:` 줄은 **그대로 유지**(중복 발송 없음).
- 상단 메뉴 **호출자초대** = `_invite_called_members()` — 봇 `/called`(최근 90분 호출자 롤닉) → 팀초대와 같은 LCU 경로(`/lol-lobby/v2/lobby/invitations`).
  본인 제외·중복 제거, 못 찾은 사람은 닉으로 안내. 봇 쪽 계약은 squad-naejeon-bot 의 `CLAUDE.md` 📣 절.
- [2026-12-16 사장님 지시] **호출자초대 = 웹 ⚔️내전출석 '📣 호출 확정' 명단에서 골라 초대** — `_open_called_picker` 가 창을 바로 띄우고
  `_fetch_called_roster`(봇 `GET /attend/state` 의 `callers[{name, riot, note}]`, 못 읽거나 riot 이 없으면 `/called` 로 받침)를 뒤에서 채운다.
  본인은 잠금. [초대] = 창 닫기 → 안내 먼저(`_quick_toast`) → `_invite_called_members(selected=…)` 는 스레드에서, 실패만 경고.
- **팀초대도 선안내 후조치** — 누르면 `_quick_toast` 가 먼저 뜨고 `_invite_voice_members` 는 스레드에서. 성공 팝업(showinfo)을 다시 붙이지 말 것(멈칫의 원인).
- 시험: `python3 desktop/makpan_scan_test.py` · `python3 desktop/called_invite_test.py` · `python3 desktop/called_picker_test.py`

## 🧭 전적 포지션은 팀 단위로 한 번에 배정한다 (2026-12-17 회의 세션 15 · T8)
> 사장님 제보 「웹 전적에 알리스타가 탑」(11/27 22:11 판 — 한 판에 8명이 돌아가 앉음)
- 커스텀 내전은 EOG `teamPosition` 이 비거나 틀리고, 밴픽 `pos_map` 은 로스터 인덱스 추측이다. 사람별로 따로 정하면 회전 오기록·라벨 중복이 생긴다.
- 분석기 마감(`parse_endgame_achievements` → `_pos_assign_eog`)은 `desktop/position_assign.py` 로 **팀 5명 × 5라인 점수표 → 120순열 최고 총점**을 고른다(강타·서폿 퀘스트템(GoldPer+500g 이하 — 3302 「경계」 제외)·분당CS·teamPosition·아이템/스펠 실측·챔피언 prior). 같은 라벨 둘은 불가능하다. 근거가 없는 팀(강타·서폿템·prior 전무)만 예전 방식.
- 모호(차순위 차 <15)한 사람: 기록이 없으면 비워 두고, 기록이 이미 5라인을 갖춘 팀에서 바뀌는 사람이 전부 모호면 기록 유지(`hold`).
- 마감 때 EOG 원본(teamPosition·individualPosition·lane·role·밴픽 추측)과 판정을 `%APPDATA%/SquadAnalyzer/position_raw_log.jsonl` + 로그 `[포지션원본]` 으로 남긴다 — 예전엔 원본이 어디에도 없어 실측이 불가능했다.
- 신호표 `desktop/position_signals.py` 는 생성물(`tooling/position_signals_build.py --xlsx`). 과거 전적 재배정은 `tooling/position_dryrun.py --xlsx`(읽기 전용) — **실제 백필은 사장님 승인 뒤**.
- 시험: `python3 tests/position_assign_test.py`(피클 고정 샘플 14판·140명 = `tests/fixtures/position_fix_samples.json` · `--report` 로 판별 표).

## 🧪 테스트할 땐 장비를 끼워라 (2026-09-16 사고)
> "레이드 공격이 항상 18/20 에서 멈춘다" — 원인 찾는 데 세 번 헛짚었다.

`_name_swap`(🪪 명패)이 `g["me"]` 만 갈아끼우고 `g["lanes"]`(밴픽 라인표)를 안 고쳐
결산에서 `KeyError` 가 났다. **명패를 낀 사람은 100% 터졌다.**

못 잡은 이유는 하나다 — **재현 스크립트의 테스트 캐릭터에 장비를 하나도 안 끼웠다.**
300판을 돌려도 장비 효과 코드는 한 줄도 실행되지 않았다.

전투 쪽(팀뽑·밴픽·결산·레이드·야생)을 건드렸으면 **반드시**:
- `r["gear"]` / `r["gear_lv"]` / `r["gear_um"]` 를 채워서 돌린다
- **장비 전 종목 × 보스 3종(sr·ddo·yj) × 엄/비엄** 을 한 번씩은 통과시킨다
- 조건부 경로(레벨·칭호·회차·연패)도 같은 눈으로 본다 — 평범한 캐릭터는 안 밟는다

그리고 **뭘 확정해 두고 원본만 바꾸는 코드**를 의심하라. `g["lanes"]` 는 `_bp_init` 이
확정하고, `g["me"]` 를 나중에 바꾸는 쪽이 라인표를 같이 안 고치면 조용히 어긋난다.
`g["hp"]["st"]`(`_hp_init` 캐시)도 같은 성질이다.

## 🩸 십이귀월은 세 군데가 같이 움직인다 (2026-09-17 사고)
> "웹엔 칼바람 상현1인데 웹훅은 2로 떴다 — 저번에 동기화했는데 왜 또"

명단을 뽑는 구현이 **셋**이다(웹이 화면, 나머지 둘은 일치 검증용). 하나만 고치면 반드시 갈라진다.
- 웹 `index.html` `computeAssessments` (화면)
- 분석기 `desktop/squad_analyzer.py` `compute_tier_assessment` · `_sibguiwol_aram_roster` (일치 검증용 계산 — 🔕 2026-10-11 사장님 지시 「십이귀월 디스코드 웹훅 제거 · 웹으로만 보게」 로 디스코드 발송은 없앴다. 다시 만들지 말 것)
- 툴링 `tooling/sibguiwol.py` (같은 계산의 파이썬 이식 — 발송 기능·`.github/workflows/sibguiwol.yml` 삭제)

산식(가중치·shrink·ACE 0.5·피크 블렌드)만 맞추면 안 된다. **분모(elig)** 도 같아야 한다:
10판↑ · **DEPARTED 탈퇴자 제외** · **마지막 기록일 기준 90일 유령 제외** · 협곡만 최근 30일 5판(칼바람은 통산).
2026-09-17 은 분석기가 탈퇴자를 안 빼서 갈렸다. 필터를 하나 더할 때는 세 파일에 같은 커밋으로 넣는다.

그리고 **DEPARTED 자체가 틀리면 어느 규칙으로 맞춰도 틀린다.** 같은 날 두 번째 발견 — 웹훅 상현1 "카무사리" 는
'귤 갓' 의 닉변이고 디스코드에 멀쩡히 있는데, 탈퇴 판정기(`_departed_sync_loop`)가 CLAN_TIERS 의 옛 닉 **한 개**만
디스코드 명단과 대조해 탈퇴로 찍었다. 게다가 40% 절대 상한에 막혀 DEPARTED 탭은 9/3 이후 2주 동안 조용히 동결돼 있었다.
- 탈퇴 판정은 **사람 단위**: LINK_ACCOUNT 그룹(본계↔부계 양방향·사슬) ∪ 같은 PUUID 로 기록된 닉 전부 중
  하나라도 명단에 있으면 재직. 최근 2주 안에 클랜 내전을 뛰었으면 이름이 안 맞아도 재직. **애매하면 재직 쪽** —
  재직자를 탈퇴로 찍는 쪽이 십이귀월 타이틀을 빼앗는 눈에 보이는 피해다.
- 소비처(웹 `isDeparted` · 분석기 `_sibgui_excluded` · 툴링)는 현재닉·과거닉·LINK 그룹 전부를 DEPARTED 와 대조한다.
- 보류할 땐 **반드시 로그**를 남긴다. 조용한 보류가 2주 동결을 만들었다.
- LINK_ACCOUNT 는 **본계정 = 지금 이름** 규약이다. 본계정에 옛 닉을 두면(귤 갓#Gyul ← 카무사리#귤 갓) 웹의 해당 탭에
  옛 닉 행이 없을 때 대표닉이 옛 닉으로 되돌아가 옛 티어·피크 전용 솔랭으로 계산된다. `link_nickchange.py` 가 요약에
  "⚠ 방향 역전" 으로 알려 준다.
- **솔랭(🏅)도 같은 사람 단위로 묶는다** (2026-10-09 "카무사리 웹에서 언랭으로 뜨는 이유"): 계정 이전 + 닉변이 겹친 **3단 사슬**
  (귤갓입니다 → 귤 갓 → 카무사리)을 웹이 중간에서 끊어, 현시즌 기록이 적힌 옛 닉 행을 못 찾고 「언랭」으로 떴다.
  LINK_ACCOUNT 는 **연결 요소 전체가 한 그룹**이고, 현시즌 솔랭은 그 그룹에서 실제로 돌린 행의 것, 피크는 그룹 best 를 모두가 공유한다
  — 웹 `linkComponents`·`blendSoloRanks` / 분석기 `_load_solo_ranks`(LINK 행 순서에 기대면 안 된다) / 툴링 `link_components`·`share_best`.
  한 단계만 푸는 코드(`resolveAlt`·`get_main_name`·`link_group`)를 새로 쓰지 말 것. 세 구현이 같은 솔랭 지도·명단을 내는지는
  `python3 tests/web_replay/parity.py --xlsx <시트 스냅샷>` 으로(합성 시험: `tests/web_replay/chain_test.py` · `desktop/solo_link_chain_test.py`).

## 📰 주간스쿼드(주간평)는 파일 하나를 셋이 읽는다 (2026-09-19 · 2026-09-21 이름 변경)
`data/weekly_review.json` 이 단일 출처다. **필드명을 바꾸면 세 곳을 같은 커밋에서 고친다.**
- 봇 `bot.py` `_weekly_clean`(검수·필드 확정) · `_weekly_push`(호수 `issue`·`history`·`data/weekly_archive/{to}.json` 사본)
- 프롬프트 `tooling/weekly_review_prompt.md`(첫 `---` 아래가 system · 사장님이 톤을 고치는 파일) — user 메시지는 `<week>…</week>` + `<facts>…</facts>` 만
- 웹 `index.html` `newsPageHtml` / `newsTeaserHtml`(#news 라우트 · 홈 1면 미리보기)
**`roster`(이번 주 출석부 · 2026-10-21 P-27)는 모델을 거치지 않는다** — 봇 `_wk_roster_rows` 가 협곡 내전 참가자 전원의 {n 이름·g 판·w 승·t 좋은 사실 한 줄}을 숫자로만 만들고(나쁜 기록은 규칙에 없다 · LINK 그룹은 한 사람으로) `_weekly_clean` 이 파일에 싣는다. 웹 `newsPageHtml` 이 지면 아래 접힌 「📋 출석부」(`_npRoster`)로 그린다(없으면 칸을 숨긴다). 프롬프트·모델은 이 칸을 보지 않는다.
규칙: 모델이 낸 이름·사진(`photo.key`)은 **사실 목록에 있는 것만** 통과(봇이 걸러 낸다). 웹은 모든 문자열을 `esc/mdLite`, 종료일은 `_npTo` 로 검증한 뒤에만 링크·댓글 target(`뉴스:{종료일}`) 을 만든다.
**7단 표준 지면(2026-12-19 사장님 「새 표준안으로 바꿔줘」 · 14차 AI 회의 표준안 aichat-data `design/weekly-squad-editorial.md` §10)**: 새 칸 `summary_lines`(3) · `numbers`(3~5행 {label,value,sample}) · `interview`({name,question_id,question,answer:"",answered:false,sent:false,fallback_id,fallback,fallback_used:true}) · `snacks`(≤2) · `watch`({recall,next}) · `editorial`({standard,angle,auto_compare} — 지면에 안 찍힌다). `events` 는 핵심 경기 1~2개(`WEEKLY_STD_EVENTS`), `homework` 는 `[]`.
봇 `_weekly_run` 이 `[지난 호 관전 포인트]`(`_weekly_prev_watch_lines`)·`[각도 후보]`(`_weekly_angle_lines` = `angles.judge` 임계값 통과만) 줄을 사실 맨 앞에 끼우고, `_weekly_clean_std` 가 7단 칸 필수 검사, `_weekly_generate` 가 `verify_numbers.verify_review` 로 지면 전체 수치·구성을 대조 — **불일치 0건일 때만 커밋**(불일치면 같은 모델에 `<fix>` 고쳐 쓰기 1회 → 대체 모델 → 보류 + 사장님 DM `_weekly_block_dm`). 대조 도구는 `_weekly_tools()` 가 매 발행 때 main 의 `tooling/weekly_editorial/` 를 GitHub API 로 받아 `.wk_tools/` 에서 읽는다(self_update 는 bot.py 만 받으므로). 인터뷰는 전달 경로 미정 — 질문을 보내지 않고 폴백 F1~F3 만.
웹 `_npIsStd`(summary_lines 유무)로 새 호만 7단으로 그리고(`_npStdMain`), 옛 호는 예전 지면 그대로(바이트 동일 확인). 시험: 봇 `tests/weekly_review_verify_test.py`·`tests/weekly_std_flow_test.py`, 웹 `node tests/web_weekly_std_render_test.js`.
독자 댓글은 기존 댓글 시스템(디스코드 로그인 + Apps Script + COMMENTS 시트) 그대로 — 별도 채널·스레드로 나누지 않는다(사장님 지시 "웹으로 가야 해").
**브장신은 별도 코너(`brj` 필드)에만** (2026-09-28 사장님 지시 "브장신키우기에 관련된 뉴스는 따로 분리시키고 굳이 내전내용에 연관시키지 말아줘, 브장신키우기를 플레이하는 클랜원은 극소수야").
레이드·브장신·모의 팀뽑·야생 사실은 봇이 `[브장신 코너 전용]` 으로 넘기고, 모델은 `brj`(0~2건)에만 쓴다. 봇 `_weekly_split_brj` 가 그 밖의 칸(헤드라인·기사·알림·인물·상·숙제·칼럼)에 섞인 것을 떼어 내고,
웹은 지면 맨 아래 「🍗 브장신 키우기 코너」(`_npBrjCorner` — 레이드 숫자·장터 매물 포함)에만 그린다. 내전 지면의 사진·인물 칸에 브장신 그림을 대신 쓰지 않는다.
이름은 **주간스쿼드**(스쿼드 일보 아님). 지면 안에서 **브장신은 브장신 키우기·레이드 문맥에서만** 등장한다 — 발행인·광고 문의·편집국·클랜 운영 자리는 **맛장유**(사장님 · 사실 표기 "맛동산장인 유미")다(2026-09-21 사장님 지시 "관련 없는 내용에 브장신 넣지 말고 내 아이디를").
**2026-11-27 프롬프트 개편 — 「판수를 세는 신문」에서 「사건을 읽는 신문」으로**: `headline`·`events[0]` 은 **판수·요일 요약 금지**(5-1절)이고 티어 이변 → 연승연패 드라마 → 듀오·라이벌 → 챔피언 메타 → 멸망전/대회 순으로 가장 센 사건을 세운다. `events` 는 **4~5개**, 각 `body` 는 **200~260자 3~4문장**(무슨 일 → 왜/배경 → 그래서/다음 주), 전체 출력 7,500자. `summary` 는 요일별 판수 나열 대신 **메타 한 줄 진단 + 다음 주 관전 포인트**. 봇이 새로 넘기는 `[전주 대비]` `[원챔/장인]` `[라이벌 맞대결]` `[포지션/시간 메타]` `[티어 이변]` `[멸망전/대회]` 줄의 쓰임은 2-3절.
⚠ 본문이 길어져 웹은 홈 1면 미리보기의 **「이어 읽기 ›」를 2줄 클램프 밖으로** 뺐다(클램프 안에 있으면 긴 본문에서 통째로 잘린다) — `tests/web_weekly_body_test.py` 가 지면·미리보기 양쪽을 잰다. 봇 `_weekly_clean` 의 `body` 상한은 `WEEKLY_BODY_MAX`(300자)로 이미 올렸다(#84) — 200~260자 본문이 잘리지 않는다.

## 🧮 내부티어 평가는 웹·분석기가 한 벌이다 (2026-12-18 회의 세션 18 · 사장님 승인 「앱·웹 산식 통일 + 웹 순환참조 보정 제거」)
- 산식 = 웹 `index.html` `computeAssessments`(B0-W: 0.25/0.25/0.20/0.05/0.15/0.10 + 시간 감쇠·포지션 정규화·부포 감쇠·솔랭 판수 신뢰도·pdev 상한·신뢰도 배지) **에서 매치 난이도 보정(`_buildDiffExp`)만 뺀 것**. 분석기는 같은 계산을 `desktop/tier_eval.py` 로 한다(`compute_tier_assessment` · `_sibguiwol_aram_roster` 가 HOF 집계의 `tier_rows`(판당 1행)를 넘긴다).
- **가중치·상수를 바꾸면 두 곳을 같은 커밋에서** — `tests/tier_eval_parity_test.py` 가 상수표를 index.html 에서 읽어 대조하고, 같은 합성 시트로 라벨·추정티어·칭호 100% 일치를 본다. 분석기 실경로는 `tests/tier_eval_app_path_test.py`(실제 시트는 `--xlsx` 로 일치율만).
- 가중치 변경·후보 ①~⑤ 채택은 재검증 프로토콜(aichat-data `design/tier-eval-v2-protocol-r18.md`)을 통과하고 사장님 컨펌 뒤에만.
- `SOLO_RANK_HISTORY`(append-only 14열 · 주 1회 월 06:00 KST · 주당 멱등) = `desktop/solo_history.py` — `update_solo_ranks()` 가 SOLO_RANK 를 실제로 쓴 회차에만 덧붙인다. 기존 `SOLO_RANK` 열 순서·덮어쓰기는 그대로. 시험 `tests/solo_history_test.py`.
- ⚠ `tooling/sibguiwol.py` 는 아직 옛 산식(B0-D)이다(웹과 이미 갈려 `tests/web_replay/chain_test.py` 2건 실패 — 이번 변경 전부터).

## 🪪 이름은 공용 신원표를 거친다 — 닉변한 사람이 옛 닉으로 보이는 문제 (2026-12-10 사장님 결정 A안)
> "모든 시스템 전반에 닉네임 변경한 유저가 닉네임변경 전 닉네임으로 표기되는 문제가 계속 반복되고있는데, 근본적인 해결방법"

반복된 이유: '이 이름은 누구냐'를 웹(`buildIdentity`·`resolveAlt`)·봇(미토·미토보상·레이드·새내기·주간스쿼드)·분석기·툴링이 **10곳 넘게 따로** 계산했고,
새 화면이 그중 하나를 빠뜨리면 옛 닉이 다시 보였다(#287 천쇄참월 등). 이름을 키로 적는 표(CLAN_TIERS·MITO·CAREER·MBTI·GPTI·DEPARTED …)는 닉변해도 옛 이름 그대로다.
- **단일 출처**: `tooling/people_build.py` → `people.json`(30분마다 `.github/workflows/people-build.yml` · `identity-data` 브랜치 — main 이 아니라서 웹 재배포 없음).
  읽는 주소 `https://raw.githubusercontent.com/kjp1583-art/squad-analyzer/identity-data/people.json`. 규칙은 파일 머리말(PUUID 최신 관측 · LINK 사슬 · 동명이인은 지금 이름 임자만 · 자리표시자 PUUID 제외).
- **분석기 실행 기록(ONLINE_USERS·ACCOUNT_LINKS)도 관측**이라 닉변 후 아직 판을 안 뛴 사람도 분석기를 켜면 새 닉이 잡힌다.
- **새 코드 규칙**: 화면에 이름을 찍거나 이름 키 표를 조회할 때는 신원표 함수 하나만 쓴다 — 웹 `who(이름)`(`peopleName`·`PEOPLE`) · 봇 `_who`/`_who_base`/`_who_pu`/`_who_key`(`_people_doc` — 루프 없이 30분 TTL, 뒤에서 데몬 스레드로 받음) · 툴링 `people_build.current_name`. 사람 묶기를 새로 구현하지 않는다.
  웹에서 이름으로 적힌 시트 탭을 새로 붙이면 `LATE_TABS` 처럼 받자마자 `_whoMap`/`_whoName` 으로 사람 단위로 묶는다(옛 닉 줄 → 지금 닉, 두 줄 → 한 줄).
  ⚠ 봇 미토 보상(`_mito_from_games`)의 이름은 **바꾸지 않는다** — 보상 멱등키(sid)의 재료라 바꾸면 지난 회차를 다시 지급할 수 있다. 표시는 MITO 탭 기록(`_mito_match_and_push`)과 웹이 맞춘다.
- **마스터 티어 차트·디스코드 닉은 손으로 고치지 않아도 된다**(사장님 확인) — 옛 닉은 그 사람의 별칭으로 읽힌다. 디스코드 닉은 사장님이 직접 바꾼다(봇이 바꾸지 않는다).
- 진행: ① 생성기 ✅ ② 웹 ✅ ③ 봇(미토 탭 기록·주간스쿼드·레이드 챔프 풀) ✅ ④ 툴링·분석기(분석기 릴리스는 지시 시) ⑤ 재발 방지 시험 ⑥ Riot 현재 닉 조회 ✅(시크릿 `RIOT_API_KEY` — 키 원본은 호스트 PC 분석기 폴더의 `riot_key.txt`). 시트 PUUID 는 LCU 형식이라 API 에 못 쓴다 → 이름이 유효할 때 by-riot-id 로 API PUUID 를 묶고(`identity-data/riot.json`) 그 뒤엔 by-puuid 로 지금 이름을 묻는다. 한 번에 90회.
- 시험: `python3 tests/people_build_test.py`(합성) · 실제 시트 대조는 `--xlsx` 스냅샷으로 웹 `canonOfName` 과 비교(차이는 전부 웹 쪽 구멍이었다: 탭별 대표닉·태그 없는 LINK 본계·챔피언 이름 행).

## 📊 흐접새우 캐릭터가 약하다·세다는 의견은 먼저 숫자로 잰다 (2026-10-09 엄장신)
> "엄장신 너무 구리다는 의견이 나왔는데 검증" → 사장님이 직접 해 보고 「각성하면 공포로 일반몹이 접근도 못 하는 사기인데 피해는 끝내주게 약하다」 → 공포를 짧은 넉백으로, 피해 상향, 범위 하향.
`python3 tests/survivors_charbal_sim.py run --out <폴더> --seeds 1-8 --procs 3` 로 **전 캐릭터를 같은 정책 봇·같은 시드로** 재고(`report --focus <캐릭터>` 로 로스터 중앙값 대비 순위·신뢰구간),
`--html <사본>` 으로 상향안을 같은 틀에서 잰다(결과 줄에 html 해시가 남아 안 섞인다). 봇이라 절대 수치는 약하다 — 캐릭터끼리의 상대 비교용이다.
한 가지만 보면 틀린다: 엄장신은 **피해·처치·레벨은 꼴찌인데 접촉 방어는 최상**이라 판 길이만 보면 멀쩡해 보였다 — 처치@5/10/15분·Lv5/10 도달·받은 피해를 같이 본다.
수치는 `U3.<무기>` 한 곳에 모으고, 카드 문구의 숫자는 그 값을 읽는 시험(`tests/survivors_eom_rework_test.py` 꼴)으로 묶는다.

## 🐛 풀 칸은 쓰러지는 순간 비어 있다 — 쓰러지며 뭘 만드는 코드는 칸을 쥐고 있어라 (2026-10-09 자크)
> "특정 자크가 죽지 않고 무한 분열하면서 킬 수를 왕창 올릴 수 있는 버그" — 흐접새우 서바이벌 `zacSplit`.
적 풀(`Pool.get`)은 **가장 낮은 빈 칸**을 주고, 쓰러진 적의 칸은 그 순간 빈 칸이다. 쓰러지는 자크가 `spawnEnemy` 로 새끼를 만들면 새끼가 **부모 칸을 그대로 덮어써**
세대(`gen`)·반지름·속도가 기본값으로 돌아가고, 부모가 읽어 두려던 「gen+1」 도 이미 0 이라 세대가 1 에서 멈춘다 → 같은 칸에서 영원히 되살아나며 킬만 센다.
- 쓰러지며 새로 만들어 내는 코드(분열·소환·파편 …)는 **만들기 전에 `e.on=true` 로 부모 칸을 잡고 끝나면 `false`** 로 돌린다. 풀이 꽉 차서 새끼가 0마리 나오는 건 정상이다.
- 이런 버그는 **풀이 꽉 찼을 때가 아니라 낮은 칸이 비어 있을 때** 터진다. 시험은 「그 칸이 비도록」 배치를 만들어 N세대를 돌려 본다 — `tests/survivors_zac_test.py`.
- 킬 기록은 이런 버그로 부풀 수 있다. 순위표에 눈에 띄게 큰 킬 수가 보이면 값을 믿기 전에 먼저 이걸 의심한다.

## 🔁 자동 개선 루프 (2026-09-27 사장님 지시 "주도적으로 개선 루프를 만들고 스스로 계속 업그레이드")
매일 루틴이 깨어나 `squad-analyzer/tooling/improve/LOOP.md` 헌장대로 신호 수집(`signals.py` · 봇 `/health`) → 백로그 → 1건 수정·검증 → 배포 확인·롤백 → `log.md` 기록.
- 혼자 배포는 **A등급**(증거 있는 버그·데이터 무결성·관측·성능)만. 새 기능·수치·기존 시트 행 수정은 **B등급** — `backlog.md` 에 `[승인]` 이 붙어야 한다.
- 다른 세션에서 고친 것도 `log.md` 맨 위에 한 줄 남기면 루프가 같은 일을 두 번 하지 않는다.

## 🧩 일이 여러 개 오면 세션을 나눠도 된다 (2026-10-16 사장님 허락 「일을 여러 개 주면 알아서 세션 분배해도 될 것 같으면 분배」)
측정이 무거운 일(charbal·finduel 시뮬, 브라우저 시험이 수십 분 이상)을 한 서버에 몰면 느려지고, 서버가 재시작되면 돌던 일이 한꺼번에 끊긴다(10/15~16 실제로 두 번).
- **분배해도 되는 경우**: 서로 독립적인 일이 3개 이상이고 그중 둘 이상이 무거운 측정을 한다. 가벼운 일(문구·작은 수정·거의 끝난 일)은 이 세션에 둔다.
- **방법**: 일마다 브랜치(`rs-<이름>`)를 만들고 저장소 루트에 `TASK.md`(공통 맥락 + 그 갈래의 일 + 진행 규칙: main 에 push 금지·직접 적대적 검수·끝나면 `RESULT.md` 작성·push)를 커밋해 push → `mcp__Claude_Code_Remote__create_session`(source_url=이 저장소, source_revision=outcome_branch=그 브랜치, 프롬프트는 「TASK.md 를 읽고 끝까지 해라」)로 세션을 연다. 조율은 이 세션이 한다: `get_session`/브랜치 커밋으로 진행을 보고, 끝난 갈래부터 `origin/main` 병합(같은 파일 충돌 정리) → 시험 → 패치노트 → 배포 → 사장님께 보고. 사장님께는 나누기 전에 한 줄로 알리고(무엇을 몇 개로), 나눈 뒤 어느 일이 어디서 도는지 진행 보고에 적는다.
- **하지 않는 것**: 서로 같은 코드를 크게 고치는 일을 쪼개 놓고 병합을 미루지 않는다(충돌이 쌓인다) · 비밀 값을 TASK.md 에 적지 않는다 · 사장님이 「이 세션에서만」이라 하면 따른다.

## 🎨 그림(일러스트)이 필요하면 OpenAI 이미지 API 로 만든다 — 사장님이 이미 연결해 둠 (2026-10-17)
> "아니 오픈ai api 줬잖아 그걸로 만들어와 / 세션 초기화될 때마다 이런 거 설명해야 해?" — 코드로 직접 그린 그림을 먼저 내밀었다가 지적받았다. **캐릭터·아이템 그림 요청은 코드로 그리지 말고 아래 방법으로 뽑는다.**
- **키는 환경에 없다**(`env` 에 `OPENAI_API_KEY` 가 안 보이는 게 정상) — 세션 프록시가 `https://api.openai.com` 호출에 인증을 붙여 준다. 그냥 부르면 된다. 키를 채팅·코드·저장소에 쓰지 않는다.
- 호출: `POST https://api.openai.com/v1/images/edits` 멀티파트(`model=gpt-image-2`, `image=@원본.png`, `quality=low`, `size=1024x1024`, `output_format=png`, `prompt`). 결과는 `data[0].b64_json`(base64).
  - 프록시가 ~30초 이상 걸리면 끊는다 → `quality=low`(~20초). medium 은 실패. 분당 입력 이미지 5장 제한 → 동시 4개 이하, 429 는 재시도.
  - **`background=transparent` 는 이 모델이 지원하지 않는다**(오류 invalid_value) → 프롬프트에 「단색 연두/마젠타 배경」을 적어 뽑고 배경을 지워 투명으로 만든다(PIL 로 가장자리부터 flood-fill · 외곽선 안쪽은 건드리지 않게).
- 원본은 브장신 병아리: `img/brjang/parts/body_chick/front.png`(정면, 1024²) 등. 프롬프트 틀과 8종 캐릭터 소품 문구는 `tooling/improve/ideas/P-6-brj-survivors.md` 「그림 제작 완료」에 있다:
  `Keep this yellow chick character exactly as it is — same head shape, face, cheeks, beak, feet, outline and art style — and it is <소품>. Front view, full body, centered, ... same art style as the original, no text, no letters, no numbers.`
- 결과는 **눈으로 확인**(어두운 배경에 합성한 contact sheet) 후, 256px WebP(`img/survivors/char_<키>.webp`, 10~25KB)로 줄여 쓴다. 틀리면 프롬프트를 고쳐 다시. 여러 장 뽑아 제일 나은 것을 고른다.
- **스크립트가 있다: `tooling/openai_chick_art.py`**(생성 N장 → 초록 배경 제거 → 256px WebP). 사용법은 파일 머리 주석. 팬티도둑(`pty`)이 이걸로 만든 첫 결과(처음엔 PIL 로 직접 그려 올렸다가 사장님이 API 로 다시 뽑으라고 해서 교체).

## 🧠 사장님이 "남겨 놔 / 기억해 / 초기화되기 전에" 라고 하면 — 바로 CLAUDE.md 에 쓴다 (2026-10-17)
> "세션 초기화될 때마다 이런 거 설명해야 해?" → "초기화되기 전에 남겨놔" → "이 남겨두라는 내용조차 남겨놔"
- 세션은 자주 초기화되고, 초기화되면 **대화에서 들은 방법·결정·주의점은 전부 사라진다.** 사장님은 같은 설명을 다시 하고 싶어 하지 않는다.
- 그래서 사장님이 "남겨 놔 · 기억해 · 다음엔 알아서" 류로 말하면, 또는 **같은 설명을 두 번 들을 뻔했다면**: 말로만 답하지 말고 **그 자리에서** 이 `CLAUDE.md`(웹·봇 **두 저장소 모두** 같은 절)에 쓰고 main 으로 push 한다. 그 뒤에 하던 일을 계속한다.
- 쓸 것: 무엇을 어떻게(명령·경로·모델명·제약) · 왜(사장님 말 인용) · 실패한 길(예: 투명 배경 불가). 키·토큰 값은 절대 쓰지 않는다(어디에 있는지·어떻게 쓰는지만).
- **일을 시작하기 전에 먼저 찾아본다**: 이 파일 · `tooling/improve/ideas/*.md` · `tooling/improve/log.md` · `git log --grep`. "환경에 키가 없네" 같은 결론을 내기 전에 저장소 메모부터 읽는다(그림 API 건은 메모가 이미 있었는데 안 읽고 직접 그려 내밀었다).

## 🎯 흐접새우 캐릭터는 「한 줄 컨셉」이 분명해야 재밌다 · 가만히 서 있는 설계는 금지 (2026-10-19 사장님)
> "집중겜은 재밌다는 평가야 — 컨셉이 명확해, 강력한 단일 데미지로 카이팅하는 재미를 확실히 얻을 수 있어" / "결국 각 캐릭터의 강점을 명확히 해줘야 하는데 그렇지 못한 캐릭터들은 재미없다는 거지" / "난 가만히 서 있는 걸 원하지 않아, 이 게임에서"
- 고유 무기·고유 스텟을 설계할 때 「이 캐릭터는 ○○하는 재미」를 한 줄로 쓸 수 있어야 한다. 수치만 평균에 맞춘 「적당히 쏘는 무기」는 재미없다는 평가를 받는다(배불배불·배고배고 사례).
- **플레이어를 멈춰 세우는 보상(서 있을수록 세짐)은 설계하지 않는다** — 이 게임은 계속 움직이는 게임이다. 움직이면서 얻는 재미(카이팅·몰이·콤보)로 만든다.
- 새 캐릭터 기획안을 낼 때는 컨셉 한 줄 + 집중겜 같은 기존 캐릭터와 겹치지 않는지부터 적는다.

## 🛡 멸망전 팀 엠블럼 (2026-11-22 사장님 「팀장이 밑배경·문양·색을 조합해 꾸미고, 첫 엠블럼은 랜덤」)
- **문양 32종은 OpenAI 이미지로 그린 흰 실루엣**(`img/emblem/s0~31.webp` · 스크립트 `tooling/openai_emblem_symbols.py`) — 웹이 SVG 마스크로 읽어 색을 입힌다. 모양·배경 무늬·색·테두리는 코드(`index.html` `EMB_*`). 실제 프로게임단 로고를 따라 그리지 않는다(흔한 동물·무기·천체 상징만).
- **조합 한도 `EMB_LIM` 은 웹(`index.html`)과 봇(`bot.py` `EMB_LIM`)이 같아야 한다.** 값을 늘리면 두 곳을 같은 날 고친다.
- 저장: 봇 `/emb/save`(디스코드 로그인한 본인 = 팀장 이름일 때만 · 운영자는 누구든) → 봇 `emblems.json` · 읽기 `/emb/all`. 저장값이 없는 팀은 `_embAssign` 이 이름 순으로 해시 배정(같은 회차 안에서 문양·배경색이 안 겹침).
- 시험: `tests/web_emblem_test.js`(웹) · `tests/emb_test.py`(봇).

## 📊 타워디펜스 밸런스 로그 (2026-12-14 사장님 「유저들의 플레이로그를 남겨서 밸런스 패치할 수 있도록」)
- 판이 끝나면 `godot/towerdef/main.gd` `_submit_log` → `towerdef_godot/keyart.js` `td_log` → 봇 `POST /td/log` → 봇 `td_logs.jsonl`(한 줄 한 판, 30MB 넘으면 `.1`).
- 모은 통계: `towerdef_godot/stats.html`(봇 `GET /td/stats?v=&diff=` · 사람 id 없음) · 원본: 봇 `POST /td/logs {token, n}`(운영자만).
- **밸런스를 바꿔 릴리스할 때마다 `main.gd` `LOG_VER` 를 올린다** — 통계를 판본별로 갈라 보는 키다.
- 남기는 칸을 바꾸면 봇 `_td_log_clean`(받는 칸 목록)과 시험 `tests/td_log_test.py` 를 같이 고친다. 개인정보는 디스코드 id 하나만(IP·이름·토큰 저장 금지).
- 로그 확인용 자동 플레이: `godot --headless --path . -- --auto --fast --seed=3 --diff=1 --quiet --logjson` → `LOG {...}` 줄.

## 📈 미니게임 이용률 — 사장님 전용 (2026-12-15 사장님 「미니게임 전체를 통틀어서 사용자 이용률 로그수집 페이지 만들어줘 나만보는걸로」)
- 게임 화면이 열리면 웹 `usage.js`(일반 게임은 `<script src="usage.js" data-g="키" async>` · 고닷 게임은 `keyart.js` 끝에서 `../usage.js` 를 붙인다) → 봇 `POST /use/hit {g, token?}` → 봇 `game_usage.json`(날짜(KST)·게임별 횟수·익명 횟수·디스코드 id별 횟수 + 사람별 이름·처음·마지막).
  같은 기기·같은 게임은 30분에 1번(웹 localStorage `sgg_use_<키>` + 봇 `USE_GAP`). 로그인 안 했으면 익명 횟수만. IP 는 중복 판정 해시로만 쓰고 저장하지 않는다.
- 화면: `usage_dash.html` — **어디에도 링크하지 않는다.** 봇 `POST /use/stats {token}` 은 **`BOT_OWNER_ID` 한 명만**(운영진 `SUB_OWNER_IDS` 도 403). 로그인 복귀 키 `게임:usage_dash`(index.html `_dcReturn`).
  타워디펜스는 예전부터 남던 판 기록(`td_logs.jsonl`)을 '끝낸 판'으로 같이 보여 준다.
- **미니게임을 새로 추가하면 세 곳을 같이**: 봇 `USE_GAMES` · `usage.js` `KEYS` · 그 게임 페이지의 태그. 시험: 봇 `tests/use_test.py`(`--dump` 로 웹 표본 갱신) · 웹 `tests/web_usage_test.js`(미니게임 탭 `MG_CATALOG` 키가 전부 기록 대상인지도 본다).

## 🌐 타워디펜스 온라인 생존 대결 · 125명 대사 · 타이틀 보이스 (2026-12-16)
> 사장님: "타워디펜스를 온라인모드로 하면 누가 오래살아남냐로 대결하는걸로 추가못하나?" / "배속설정권한이 있는 유저가 1명이라도 있으면 시작전에 배속선택 가능" / "대사도 한개말고 여러대사" / "3명의 tts로 … 3개중1개 랜덤재생"
- **방 중계는 봇 API**(`GET /td/rooms` · `POST /td/room/create|join|speed|start|pause|sync` · `GET /td/room/state` — 봇 `CLAUDE.md` 🏰 절). 화면은 `towerdef_godot/keyart.js` 로비가 만들고/참가한다.
- **방 난이도**: `POST /td/room/create` 에 `diff`(0~6)를 싣고 봇이 방에 저장해 create·join·start·sync·pause·state 응답에 `diff` 로 돌려준다. 방장 uid 끝 `-d<0~6>` 도 옛 클라이언트용으로 남아 있다. `main.gd _start` 는 온라인일 때 **해금(`_unlocked`)과 무관하게 방장 난이도 `net_diff` 를 그대로 적용**한다(해금은 솔로에서만).
- 시작하면 keyart.js 가 `window.td_room {room_id, uid, who, seed, speed, diff, auto}` + `window.td_room_go=1` → `main.gd _net_read/_net_poll` 이 `_start()` 한다. **지도까지 같은 시드로 다시 만든다**(`_build_path(map_seed)` — 미러·바위·숲이 시드에서 나온다).
- 진행 중 `main.gd _net_push` → `window.td_room_stat` → keyart.js 가 **1.5초마다** `/td/room/sync` (생존 상태 + 경량 보드 스냅샷 `snap` — 타워 배치·유닛/성급·적·웨이브·목숨·골드) · **0.9초마다** `GET /td/room/state`. 화면 왼쪽 위 패널(`#tdnetp`)에 상대 목숨·웨이브·처치, 끝나면 우승 창(`#tdnetw`).
- **온라인 전원 정지**: `POST /td/room/pause {room_id, uid, paused}` — 방 참가자 누구나 전원 정지/재개, `paused`·`paused_by {uid, who}` 가 모든 방 응답에 실린다. keyart.js 가 `window.td_room_ctl` 에 옭기고 `main.gd _net_read_ctl` 이 0.2초마다 읽는다. 온라인에서는 혼자 일시정지가 없다(포커스 아웃도 로컬 정지 안 함). 정지 중에는 시간·웨이브가 멈추고 화면·패널에 누가 정지했는지 표시. 완전히 끊기면 `_watch+_net_lost` 로 마무리.
- **관전**: 패널의 다른 참가자 닉네임을 누르면 keyart.js 가 `window.td_watch {uid, who}` + 상태 조회 `snap=대상uid` → `window.td_watch_snap` 을 둔다. `main.gd _net_read_watch` 가 0.35초마다 읽어 `_draw_watch` 로 같은 시드 지도에 상대 스냅샷을 그린다(`_draw_tile`·`_draw_enemy` 재이용). 관전 중에는 `_press` 가 「← 내 화면으로 돌아가기」(`r_watch_back`) 외 모든 조작을 막고, `_watch_back()` 이 `window.td_watch_back()` 을 부른다.
- **연결 끊김**: `/td/room/sync`·`state` 가 404(`no_room`) 를 받거나 3회 연속 실패하면 keyart.js `netDisconnect` 가 타이머를 멈추고 `window.td_room_lost` + 「방 연결이 끊겼습니다」/「로비로 돌아가기」 창(`#tdnetx`, `location.reload()`)을 띄운다. `main.gd _net_read_lost` 가 0.2초마다 읽어 `_on_net_lost()` — 즉시 `paused=true`, `net_lost=true`, 관전 해제, `_press`/`_net_push` 정지. 다시 진행하지 않는다.
- **자동 조기호출** 토글(`RT_AECALL` — 폰은 조기호출과 DPS 사이, 가로는 조기호출 앞)·기억됨(`b/auto_ecall`). 켜면 `_tick` 에서 `auto_ecall and ecall_avail()` 순간 `_early_call()`. **일시정지 중에도 속도 버튼이 동작**(`_press_speed`) — 바꾼 `speed_x` 로 재개 즉시 진행, 온라인은 방 고정 배속 안내만(방 동기화와 충돌 없음).
- **배속은 방이 정한다**(1·1.5·2·3). `main.gd` 는 실수 배속을 `net_spd` + `spd_acc` 로 1/60초 단위로 쌓아 맞춘다 — `speed_x`(정수 1~3)는 혼자 하기 전용 그대로 둔다. 온라인에선 속도 버튼·난이도 버튼이 잠긴다.
- 대사: `godot/towerdef/data/dialogues.json`(키 = 이름 공백 제거 소문자 · 태그 소환/스킬/처치·MVP/웃음/잡담/위기·패배 · `c` = 한 줄 컨셉). `_load_dialogues`·`_say_member` — 한 타워가 다시 말하기까지 `DLG_CD`(20초).
- 타이틀 보이스 3종: `towerdef_godot/audio/towerdef_title_{ari,hee,gyeoul}.mp3` (웹 전용 — PCK 밖). keyart.js 가 랜덤 1개 재생, 자동재생이 막히면 첫 클릭·터치에 1회. 🔊/↻ 버튼은 카드 안 `#kavoice`.
- 점검용(화면에는 안 씀): `window.td_dlg_count`(대사 인원) · `window.td_voice_info()` · `window.td_net_info()` · `window.td_dbg`(일시정지·배속·관전·자동조기호출·난이도).
- 웹을 다시 내보내면 `index.html` 끝의 `<script src="keyart.js?v=…">` 한 줄을 다시 넣는다(내보내기가 지운다).
- 시험: `tests/web_td_patch_test.py`(계약) · 브라우저 e2e(솔로 자동호출/정지중 배속, 온라인 난이도·전원 정지·관전·연결 끊김) · 봇 `tests/attend_td_test.py` 10~12절.

## 배포
- 두 저장소 모두 `claude/project-cloud-migration-0qtorl` 에서 작업 → main 으로 fast-forward
- 웹을 고쳤으면 `index.html` 의 `BUILD_ID` 를 올린다(안 올리면 캐시 때문에 안 바뀐 것처럼 보인다)
- 봇은 main 을 10분 내 스스로 받아 재시작한다

## 안 되는 것
- 커밋 메시지·PR 본문·코드 주석에 모델 이름을 적지 않는다
- 토큰·API 키는 코드에 넣지 않는다(GitHub secrets / 봇 환경변수)
- 웹에 생년 원값을 노출하지 않는다(연령대만)
