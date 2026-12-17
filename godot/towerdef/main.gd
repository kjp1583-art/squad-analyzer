# 스쿼드 타워디펜스 — 세로 화면 랜덤 디펜스 2차
# 2026-12-10 사장님 지시 ①: 폰 세로 · 소환하면 3티어 랜덤 · 같은 사람 둘 → 다음 티어 랜덤 … 1上 (영웅 없음, 0티어는 숨은 5단)
# 2026-12-10 사장님 지시 ②: 꼬불꼬불 넓은 길 · 타워마다 다른 능력 · 공격력/공속 강화 · 도박 · 5웨이브 보스 처치 보상 선택
# 2026-12-11 4차: 지형 6×5(30칸) · 50웨이브 · 적 방어력(방깎으로 카운터) · 둔화/방깎/공버프 역할 배지 · 요충지 · 타격 이펙트 강화
# 2026-12-11 5차: 지도 2.1배(세로 스크롤·전체 보기) · 두 갈래 길(늪/협곡) · 고지대 · 바위/숲 — 어디에 세우느냐가 전략
# 적은 꼬불길을 따라 내려가고, 끝에 닿으면 목숨이 준다(보스는 BOSS_LEAK). 수치는 맨 위 상수들 한 곳.
extends Node2D

const W := 720.0
const H := 1280.0
const MAP_T := 124.0
const MAP_B := 916.0
const PATH_W := 52.0

# ── 5차: 넓은 전략 지도 ──
# 지도는 화면보다 두 배 넘게 길다(8열 × 15행 격자, 위아래로 끌어서 스크롤 · 「전체」로 한눈에).
# 길은 위에서 들어와 두 갈래(서쪽 늪길 · 동쪽 협곡길)로 나뉘었다가 가운데에서 합쳐져 남쪽 진영으로 내려간다.
# 적은 번갈아 두 길로 들어온다. 설치 칸은 길이 지나지 않는 격자 칸 전부.
const PAD_COLS := 8
const PAD_ROWS := 15
const PAD_W := 82.0
const PAD_H := 106.0
const PAD_GAP := 7.0
const CW := 89.0                  # 격자 한 칸 폭(PAD_W + PAD_GAP)
const CH := 113.0                 # 격자 한 칸 높이(PAD_H + PAD_GAP)
const WORLD_W := 720.0
const WORLD_H := 1695.0           # 15행 × 113
# 길 — 격자 좌표(열, 행). 공통 입구 → 갈래 → 합류 → 공통 남쪽 길
const LANE_IN := [[3, -0.7], [3, 1]]
const LANE_W := [[3, 1], [1, 1], [1, 3], [0, 3], [0, 5], [1, 5], [1, 7], [3, 7]]                  # 서쪽 — 늪을 크게 돌아간다
const LANE_E := [[3, 1], [6, 1], [6, 2.4], [6, 5.6], [6, 7], [3, 7]]                              # 동쪽 — 좁은 협곡
const LANE_S := [[3, 7], [3, 9], [6, 9], [6, 11], [1, 11], [1, 13], [5, 13], [5, 14.9]]           # 합류 뒤 남쪽 꼬불길
# 길 위 지형 — 늪(서쪽 갈래 굽이)은 적이 느려지고, 협곡(동쪽 갈래)은 적이 몰려 범위 공격이 잘 들어간다
const SWAMP_AT := [[1, 3], [1, 5]]     # 서쪽 갈래에서 이 두 꼭짓점 사이
const CANYON_AT := [[6, 2.4], [6, 5.6]] # 동쪽 갈래에서 이 두 꼭짓점 사이
const SWAMP_SLOW := 0.72               # 늪 안 이동속도 ×0.72
const CANYON_AOE := 1.30               # 협곡 안 적에게 범위 공격(폭발·장판·진동·연쇄·랜덤) 피해 ×1.30
const AOE_K := ["aoe", "zone", "around", "chain", "roulette"]
# 칸 지형 — 고지대(사거리·피해↑) · 바위(설치 불가)
const HILL := [[3, 3], [4, 3], [3, 4], [4, 4], [3, 10], [4, 10]]
const HILL_RNG := 1.20
const HILL_DMG := 1.10
const ROCK := [[7, 3], [7, 4], [7, 5], [0, 14], [7, 0]]
const MAP_HP := 0.45                   # 2026-12-14 금화를 크게 줄인 만큼 적 체력도 낮춤(5차 지도 0.80 → 0.45)
const SPOT_MIN_COV := 300.0       # 길이 거의 닿지 않는 칸은 숲으로 남긴다
# 카메라 — 확대(1.0, 위아래 스크롤) · 전체(지도 전체가 한 화면)
const VIEW_H := 792.0              # MAP_B - MAP_T
const R_ZOOM := Rect2(616, 846, 92, 60)
# 2026-12-14 사장님 「내부티어 3단계까지는 자동조합 on off 토글」 — 3下·3中·3上 같은 타워 둘을 알아서 합친다
const RT_AUTO := Rect2(518, 846, 92, 60)
# 2026-12-16 사장님 「자동 조기호출 토글」 — 조기호출 버튼과 자동조합 사이. 켜 두면 조건이 차는 순간 다음 웨이브를 부른다
const RT_AECALL := Rect2(280, 846, 136, 60)
const AUTO_MAX_ST := 3
const AUTO_GAP := 0.35
const SCROLL_X := 712.0            # 오른쪽 스크롤 막대(적 위치 표시)
# 타일 내부 높이(이름줄 · 상태줄 · 등급줄)
const TH_N := 21.0   # 이름 바 — 글자 16px
const TH_S := 0.0    # (예전 능력·역할 줄 — 모바일 가독성 때문에 없앰, 자세한 건 정보 패널)
const TH_B := 21.0   # 아래 바 — 등급 | 포지션, 글자 16px
const TILE_FS := 16  # 타일 위 글자 최소 크기

# 2026-12-14 사장님 지시 「100웨이브까지 · 10웨이브마다 일반몹 없이 아주 단단한 보스 단독 · 못 막으면 목숨 무관 패배」
# 곡선은 예전 50웨이브 판을 두 배로 늘린 것 — wp(w) 가 「예전 몇 웨이브에 해당하나」를 준다(체력·방어·속도·보상 단계 전부 이걸로)
const WAVES := 100
const WAVE_REF := 50.0
const GATE_EVERY := 10          # 이 배수 웨이브는 관문 보스 단독(놓치면 즉시 패배)
const GATE_MUL0 := 2.8          # 관문 보스 체력 = 같은 단계 보스 × 이 값(10웨이브) …
const GATE_MUL1 := 7.0          # … 100웨이브까지 이 값으로 올라감(자동 플레이로 관문이 길 60~90% 까지 오도록 맞춤)
const GATE_SP := 0.86           # 관문 보스 이동 속도 배수(혼자 오니 조금 느리게)
const GOLD_STRETCH := 0.6       # 웨이브가 두 배라 처치·웨이브 금화는 이만큼만(총량이 예전과 비슷하게)
# 2026-12-15 사장님 「골드·소환·강화의 물량을 50% 미만으로 — 너무 물량공세」 — 들어오는 금화를 전부 ECON 배로 줄인다.
# 소환·강화 가격은 그대로라 소환·강화 횟수도 같이 줄고, 적 체력은 ECON_HP 배로 낮춰 한 판의 난이도를 맞춘다.
# 초반(웨이브 1~)은 거의 예전대로 두고 웨이브 40쯤까지 점점 줄여 그 뒤로 ECON 배 — 초반에 타워 2개로 버티다 죽는 일을 막는다.
const ECON := 0.42
const ECON_HP := 0.36
const ECON_EARLY := 0.85
const ECON_HP_EARLY := 0.92


func econ_ramp(w: int) -> float:
	return clampf((wp(w) - 1.0) / 20.0, 0.0, 1.0)


func econ_mul(w: int) -> float:
	return lerpf(ECON_EARLY, ECON, econ_ramp(w))


func econ_hp(w: int) -> float:
	return lerpf(ECON_HP_EARLY, ECON_HP, econ_ramp(w))
const WAVE_SEC := 24.0
const SPAWN_N := 18
const SPAWN_SEC := 13.0
const LIVES := 25
# 난이도 — 0 쉬움(원래 밸런스 그대로) · 1 보통 · 2 어려움 · 3 지옥 · 4 불지옥 · 5 공허 · 6 신. 적 체력·이동 속도·처치/웨이브 금화·목숨만 바꾼다
# 쉬움을 깨야 보통이 열리고, 보통을 깨야 어려움 … 불지옥까지 차례로 열린다(_unlocked · 2026-12-14 사장님 지시)
const DIFF := [
	{"nm": "쉬움", "hp": 1.0, "sp": 1.0, "gold": 1.0, "lives": 25, "col": Color("#5fd16a")},
	{"nm": "보통", "hp": 1.1, "sp": 1.03, "gold": 1.0, "lives": 20, "col": Color("#ffcf3f")},
	{"nm": "어려움", "hp": 1.22, "sp": 1.05, "gold": 0.95, "lives": 15, "col": Color("#e2334f")},
	{"nm": "지옥", "hp": 1.45, "sp": 1.1, "gold": 0.92, "lives": 10, "col": Color("#b05cff")},
	{"nm": "불지옥", "hp": 1.75, "sp": 1.14, "gold": 0.88, "lives": 5, "col": Color("#ff6a1f")},
	# 2026-12-15 사장님 「불지옥 다음 난이도 공허」 — 불지옥을 깨면 열린다. 목숨 3이라 관문 보스 하나만 놓쳐도 끝
	{"nm": "공허", "hp": 2.1, "sp": 1.18, "gold": 0.85, "lives": 3, "col": Color("#8f7dff")},
	# 2026-12-15 사장님 「공허 다음 신 난이도」 — 공허를 깨면 열리는 마지막 난이도. 공허와 같은 폭(체력 ×1.2)으로 올리고 목숨 2
	{"nm": "신", "hp": 2.5, "sp": 1.22, "gold": 0.82, "lives": 2, "col": Color("#ffe08a")},
]
const BOSS_LEAK := 8
const START_GOLD := 250          # 2026-12-15 사장님 「스타트 금액 100원 추가」 150 → 250
const ROSTER_N := 9            # 등급마다 한 판에 나오는 사람 수(2026-12-14 사장님 「타워 종류 1.5배」 · 1上·0티어는 실제 인원이 더 적어 전원)
const MERGE_SAME_POS := 0.75    # 같은 사람 합성 결과가 재료와 같은 포지션으로 나올 확률(나머지는 아무 포지션)
const BUBBLE_CD := 8.0
const BUBBLE_MAX := 2
const SAVE_PATH := "user://towerdef_rtd2.cfg"

# 2026-12-14 사장님 「내부티어가 3下~1上 9단계니 타워단계도 9단계로」 — 단계 1~9 = 3下·3中·3上·2下·2中·2上·1下·1中·1上, 10 = 히든 0티어.
# 같은 사람 둘을 합성하면 두 단계 오른다(3下+3下 → 3上). 홀수 단계는 옛 5단계 전투력과 같고, 짝수 단계는 그 사이 값이다.
const ST_MAX := 9               # 합성으로 오를 수 있는 끝(1上)
const ST_HID := 10              # 히든 조합 전용(0티어)
const MERGE_STEP := 2
const FLEX_FILL := false        # 빈 포지션을 다른 사람 부포지션으로 채우기(꺼 둠)
const STAGE_MUL := [1.0, 1.79, 3.2, 5.37, 9.0, 14.7, 24.0, 37.9, 60.0, 60.0]
const SUMMON_ODDS := [0.80, 0.15, 0.045]   # 3下 · 3中 · 3上 · 나머지 2下
# 2026-12-14 사장님 지시: 금화를 크게 줄이고 소환 가격은 고정 — 소환·합성만 반복하지 말고 강화·배치로 풀게
const SUMMON_COST := 50
# 2026-12-14 사장님 「클랜원이 120명이라 원하는 걸 뽑기 힘드니 판매로 70% 정도 돌려받아 순환」
# 단계 값어치 = 소환가 50 × 2^((단계-1)/2) (같은 사람 둘 → 두 단계) 의 70%. 예전엔 3下 8금화(16%)~1上 450(56%).
# 소환 한 번을 바로 팔면 평균 약 39금화(78%)라 소환·판매만으로 금화가 늘지는 않는다.
const SELL_BACK := [35, 50, 70, 100, 140, 200, 280, 400, 560, 560]
const HP0 := 66
const HPG := 1.178           # 1~50웨이브 완만한 체력 곡선
const HP_X := 2.0            # 2026-12-15 사장님 「너무 쉬운데? 몬스터 체력을 2배는」 — 모든 난이도·보스·갱킹 소환까지 한꺼번에
const ESPD := 70.0
const KILL_GOLD := 1
const KILL_GOLD_W := 0.22      # 웨이브당 처치 금화 증가
const WAVE_GOLD := 16
const WAVE_GOLD_W := 1.1       # 웨이브당 웨이브 보상 증가
# 웨이브가 오를수록 적 기본 방어력 — 방깎 타워 없이는 후반 딜이 급감한다
const ARMOR0 := 0.04
const ARMOR_PER := 0.0105
const ARMOR_MAX := 0.50
const ARMOR_BOSS_ADD := 0.06
const SHRED_MAX := 0.62
# 출혈 — 중첩마다 따로 BLEED_DUR 초 뒤 사라진다(예전엔 타이머만 갱신돼 무한 누적됐다)
const BLEED_DUR := 3.0
const BLEED_MAX := 12           # 한 적에게 쌓이는 출혈 중첩 상한(가장 오래된 것부터 버림)
# 군중 제어 반복 감소 — 같은 적에게 기절·밀치기·뒷걸음이 이어질수록 지속(거리)이 CC_DR 배씩 줄어든다
const CC_DR := 0.65
const CC_DR_MIN := 0.2
# 2026-12-15 사장님 「후반에 CC가 겹쳐 라인 몬스터가 아예 못 움직인다」 → ① 기절·뒷걸음이 풀리면 CC_IMM 초 동안 다시 안 걸림
# (묶인 동안 새 기절로 늘어나지 않음 · 밀치기는 한 번 밀린 뒤 KNOCK_IMM 초) ③ 둔화(빙결·늪 등)를 아무리 겹쳐도 이동속도는 SLOW_CAP 아래로 안 떨어짐(최대 70% 둔화)
const CC_IMM := 1.0
const KNOCK_IMM := 0.8
const SLOW_CAP := 0.30
const CC_DECAY := 0.5           # 초당 중첩 감소량
# 강화 — 포지션마다 공격력·공속 따로. 50웨이브 볼륨에 맞춰 상한 30
# 2026-12-15 사장님 「강화 물량도 50% 미만으로」 — 값 두 배 · 한 번의 효과 ×1.6 · 상한 30 → 20(누르는 횟수를 줄이고 한 번을 묵직하게)
const UP_MAX := 20
const UP_ATK := 0.24          # 레벨당 피해 +24%(예전 15%)
const UP_SPD := 0.12          # 레벨당 공속 +12%(예전 8%)
const UP_ATK_COST := [52, 18]  # 기본 + 레벨당(예전 26·9)
const UP_SPD_COST := [68, 22]  # 예전 34·11
# 몬스터 이미지 — 웨이브 구간별
const MOB_SCALE := {"mob_slime": 1.6, "mob_goblin": 1.7, "mob_mage": 1.8, "mob_golem": 2.1}

const POS := {
	"top": {"nm": "탑",   "col": Color("#e2334f")},
	"jg":  {"nm": "정글", "col": Color("#5fd16a")},
	"mid": {"nm": "미드", "col": Color("#b07cff")},
	"ad":  {"nm": "원딜", "col": Color("#ff9a3c")},
	"sup": {"nm": "서폿", "col": Color("#5aa9ff")},
	"jk":  {"nm": "만능", "col": Color("#ff7ad9")},
}
const POS_KEYS := ["top", "jg", "mid", "ad", "sup"]
const STAGE_TAG := ["3下", "3中", "3上", "2下", "2中", "2上", "1下", "1中", "1上", "0티어"]
# 2026-12-14 사장님 「다른 타워여도 내부티어별로 색상을 명확히 통일」 — 단계마다 서로 다른 색 하나(타워 종류와 무관)
# 3下 회색 · 3中 초록 · 3上 청록 · 2下 파랑 · 2中 남색 · 2上 보라 · 1下 분홍 · 1中 주황 · 1上 금색 · 0티어 빨강
const STAGE_COL := [Color("#a3adb8"), Color("#62cc4f"), Color("#22c7b8"), Color("#3d8bfd"), Color("#6a5cff"), Color("#b45cff"),
	Color("#ff5fa8"), Color("#ff8a2a"), Color("#ffd23f"), Color("#ff3b3b")]

# 능력 — 포지션마다 3갈래(이름 해시로 고정) + 대사 있는 사람 고유 능력
# k = 처리 방식. 설명(ds)은 정보 칸에 개조식으로 나간다.
const AB := {
	# 원딜
	"rapid": {"pos": "ad", "nm": "연사", "k": "single", "cd": 0.5, "dmg": 9.0, "rng": 260.0, "ds": ["빠른 단일 공격"]},
	"pierce": {"pos": "ad", "nm": "관통", "k": "pierce", "cd": 1.0, "dmg": 15.0, "rng": 280.0, "n": 2, "ds": ["뒤 2명 관통"]},
	"snipe": {"pos": "ad", "nm": "저격", "k": "single", "cd": 2.2, "dmg": 38.0, "rng": 430.0, "crit": 0.25, "critx": 3.0, "ds": ["긴 사거리", "치명타 25% ×3"]},
	# 미드
	"blast": {"pos": "mid", "nm": "폭발", "k": "aoe", "cd": 1.6, "dmg": 15.0, "rng": 270.0, "aoe": 75.0, "ds": ["범위 75 폭발"]},
	"chain": {"pos": "mid", "nm": "연쇄", "k": "chain", "cd": 1.4, "dmg": 15.0, "rng": 260.0, "n": 4, "ds": ["4명 튕김"]},
	"burn": {"pos": "mid", "nm": "장판", "k": "zone", "cd": 2.4, "dmg": 9.0, "rng": 260.0, "aoe": 70.0, "dur": 3.0, "ds": ["불 장판 3초", "지속 피해"]},
	# 정글
	"execute": {"pos": "jg", "nm": "처형", "k": "single", "cd": 1.2, "dmg": 18.0, "rng": 240.0, "exe": 0.15, "ds": ["체력 15% 아래 즉사(보스 제외)"]},
	"bleed": {"pos": "jg", "nm": "출혈", "k": "single", "cd": 1.0, "dmg": 10.5, "rng": 240.0, "bleed": 1.5, "ds": ["출혈 3초 · 피해 ×1.5", "중첩별 3초"]},
	"smash": {"pos": "jg", "nm": "강타", "k": "single", "cd": 1.3, "dmg": 20.0, "rng": 240.0, "every": 3, "stun": 0.8, "ds": ["3타마다 기절 0.8초"]},
	# 탑
	"knock": {"pos": "top", "nm": "밀치기", "k": "single", "cd": 1.8, "dmg": 9.0, "rng": 220.0, "knock": 40.0, "ds": ["넉백"]},
	"stun": {"pos": "top", "nm": "기절", "k": "single", "cd": 1.5, "dmg": 11.0, "rng": 220.0, "stunp": 0.3, "stun": 0.7, "ds": ["30% 확률 기절 0.7초"]},
	"quake": {"pos": "top", "nm": "진동", "k": "around", "cd": 2.0, "dmg": 12.0, "rng": 170.0, "ds": ["사거리 내 전체 피해"]},
	# 서폿 — 둔화 · 방깎 · 공버프 세 갈래가 요충지 전략의 축
	"slow": {"pos": "sup", "nm": "빙결", "k": "single", "cd": 1.2, "dmg": 6.0, "rng": 260.0, "slow": 2.4, "slowm": 0.52, "frost": true, "ds": ["이속 -48% · 2.4초", "보스 동일"]},
	# 2026-12-14 사장님 「3下 서폿 헤롱좌 버프가 너무 강력하다 — 하향」 28%/10% → 15%/5%
	"cheer": {"pos": "sup", "nm": "응원", "k": "single", "cd": 1.2, "dmg": 6.0, "rng": 260.0, "buff": 0.15, "haste": 0.05, "ds": ["주변(대각선 포함) 타워 피해 +15%", "공속 +5%"]},
	# 2026-12-14 사장님 「3上 정도 유저에게 중간급 버프」 — 3上(단계 보정 ×1.5)에서 피해 +45% · 공속 +18%.
	# 헤롱좌(3下 +15%/+5%)와 맛동산장인 유미(2中 +70%/+30%) 사이. 주인은 AB_PICK 에서 정한다.
	"rally": {"pos": "sup", "nm": "옴팡 응원", "k": "single", "cd": 1.3, "dmg": 7.0, "rng": 260.0, "buff": 0.30, "haste": 0.12, "ds": ["주변(대각선 포함) 타워 피해 +45%", "공속 +18%"]},
	"melt": {"pos": "sup", "nm": "용해", "k": "single", "cd": 1.3, "dmg": 7.0, "rng": 270.0, "shred": 0.30, "shdur": 4.0, "ds": ["방어력 -30% · 4초", "중첩·갱신 · 아군 화력 증폭"]},
	"allow": {"pos": "sup", "nm": "용돈", "k": "single", "cd": 1.4, "dmg": 6.0, "rng": 260.0, "goldp": 0.1, "ds": ["공격마다 10% 금화 +1"]},
	# ── 고유 능력 ──
	# 2026-12-16 피클 기획서 「4타의 미학」 — 일단즐겨: 4번째 공격마다 레드카드 한 방
	"card": {"nm": "4타의 미학", "k": "single", "cd": 1.3, "dmg": 12.0, "rng": 290.0, "card": true, "ds": ["4타마다 레드카드 · 피해 ×3.5 · 기절 1초", "2타째 옐로카드 · 둔화"]},
	"focus": {"nm": "집중", "k": "single", "cd": 2.0, "dmg": 45.0, "rng": 460.0, "crit": 0.35, "critx": 4.0, "ds": ["가장 긴 사거리", "치명타 35% ×4"]},
	"doom": {"nm": "망했어", "k": "aoe", "cd": 1.8, "dmg": 15.0, "rng": 270.0, "aoe": 115.0, "shred": 0.22, "shdur": 4.0, "ds": ["범위 115 큰 폭발", "방어력 -22% · 4초"]},
	"wall": {"nm": "묵직", "k": "single", "cd": 1.8, "dmg": 11.0, "rng": 220.0, "knock": 70.0, "stunp": 1.0, "stun": 0.3, "ds": ["강한 넉백 · 기절 0.3초"]},
	"burger": {"nm": "햄버거", "k": "chain", "cd": 1.3, "dmg": 13.0, "rng": 260.0, "n": 6, "ds": ["6명 튕김"]},
	"swap": {"nm": "포변", "k": "swap", "cd": 1.6, "dmg": 10.0, "rng": 230.0, "ds": ["10초마다 서폿↔탑", "서폿 둔화 · 탑 넉백"]},
	"loner": {"nm": "서폿차이", "k": "single", "cd": 0.55, "dmg": 9.0, "rng": 270.0, "loner": 0.8, "ds": ["빠른 연사", "옆 서폿 없음 → 피해 +80%"]},
	"roulette": {"nm": "롤체", "k": "roulette", "cd": 1.5, "dmg": 13.0, "rng": 260.0, "ds": ["적중 효과 랜덤", "둔화·기절·폭발·연쇄·금화"]},
	"salute": {"nm": "군기", "k": "burst", "cd": 2.4, "dmg": 9.0, "rng": 280.0, "n": 5, "ds": ["5연발 사격"]},
	"charm": {"nm": "하이영", "k": "single", "cd": 1.5, "dmg": 9.0, "rng": 260.0, "charm": 1.2, "ds": ["매혹 · 1.2초 후퇴"]},
	"hair": {"nm": "모근", "k": "single", "cd": 0.9, "dmg": 8.0, "rng": 240.0, "bleed": 3.0, "ds": ["강한 출혈 3초 · 피해 ×3", "중첩별 3초"]},
	"dating": {"nm": "미연시", "k": "chain", "cd": 1.6, "dmg": 9.0, "rng": 260.0, "n": 3, "charm": 0.8, "ds": ["3명 튕김", "매혹 · 0.8초 후퇴"]},
	"picky": {"nm": "편식", "k": "single", "cd": 1.6, "dmg": 30.0, "rng": 300.0, "pick": "hp", "ds": ["최대 체력 적 우선"]},
	"rob": {"nm": "빈집털이", "k": "single", "cd": 1.1, "dmg": 14.0, "rng": 250.0, "goldp": 0.16, "gold": 2, "ds": ["공격마다 16% 금화 +2"]},
	"steal": {"nm": "도벽", "k": "single", "cd": 1.2, "dmg": 15.0, "rng": 250.0, "killgold": 3, "exe": 0.1, "ds": ["처치 금화 ×3", "체력 10% 아래 즉사"]},
	"huh": {"nm": "뭐지요", "k": "around", "cd": 2.2, "dmg": 10.0, "rng": 200.0, "stunp": 0.4, "stun": 1.0, "ds": ["사거리 내 전체 피해", "40% 기절 1초"]},
	"dragon": {"nm": "용의 강림", "k": "zone", "cd": 2.0, "dmg": 12.0, "rng": 280.0, "aoe": 95.0, "dur": 3.5, "ds": ["큰 불 장판 3.5초"]},
	"snack": {"nm": "맛동산", "k": "single", "cd": 1.4, "dmg": 7.0, "rng": 260.0, "buff": 0.35, "haste": 0.15, "ds": ["주변(대각선 포함) 타워 피해 +70%", "공속 +30%"]},
	"jjip": {"nm": "집집집", "k": "burst", "cd": 1.6, "dmg": 10.0, "rng": 240.0, "n": 3, "exe": 0.15, "ds": ["3연타", "체력 15% 아래 즉사"]},
	# ── 2026-12-16 피클 기획서(타워 개성 [완성] 8건) ──
	"shadow": {"nm": "그림자", "k": "single", "cd": 1.1, "dmg": 13.0, "rng": 270.0, "shadow": 8.0, "weak": 0.10, "ds": ["8초마다 그림자 4초 · 표창 같이 던짐", "체력 50%↓ 적 · 최대 체력 10% 추가 · 적마다 1회 (보스 5%)"]},
	"jgdiff": {"nm": "강한 정글", "k": "aoe", "cd": 1.5, "dmg": 15.0, "rng": 270.0, "aoe": 70.0, "jgx": 0.4, "ds": ["범위 70 폭발", "지르보다 센 정글 타워 보유 → 피해 +40%"]},
	"chicken": {"nm": "치킨 돌리기", "k": "single", "cd": 1.4, "dmg": 10.0, "rng": 230.0, "chicken": 5.0, "ds": ["5초마다 가까운 아군 4명에게 치킨", "치킨 5초 · 피해 +30% · 공속 +12%"]},
	"erase": {"nm": "소멸", "k": "single", "cd": 1.1, "dmg": 18.0, "rng": 260.0, "erase": 10.0, "ds": ["10초마다 사거리 안 적 1명 즉시 소멸", "보스 제외 · 처치 금화 그대로"]},
	"topfan": {"nm": "탑신병자", "k": "single", "cd": 1.6, "dmg": 26.0, "rng": 230.0, "toprow": 0.6, "ds": ["강한 단일 공격", "맵 맨 윗줄 배치 → 피해 +60%"]},
	"horizon": {"nm": "사건의 지평선", "k": "single", "cd": 1.7, "dmg": 26.0, "rng": 280.0, "horizon": 7.0, "ds": ["7초마다 선두 앞에 장판 3초", "장판에 들어온 적 기절 1.2초"]},
	"shrimp": {"nm": "흐접새우 소환", "k": "single", "cd": 1.2, "dmg": 12.0, "rng": 280.0, "shrimp": 9.0, "ds": ["9초마다 흐접새우 소환 · 길 거꾸로 돌진", "부딪힌 적 피해 · 6번 치면 퇴장"]},
	"belt": {"nm": "안전벨트", "k": "around", "cd": 5.0, "dmg": 20.0, "rng": 240.0, "stunp": 1.0, "stun": 1.2, "ds": ["5초마다 범위 기절 1.2초"]},
}
# 특수 캐릭터(SPECIAL — 전용 그림·대사)는 아니지만 능력만 정해 주는 사람(키 = 공백 없는 소문자 닉)
const AB_PICK := {"옴팡이": "rally"}
const POS_AB := {"ad": ["rapid", "pierce", "snipe"], "mid": ["blast", "chain", "burn"], "jg": ["execute", "bleed", "smash"],
	"top": ["knock", "stun", "quake"], "sup": ["slow", "melt", "cheer"]}

# ── 특수 역할 — 슬로우 · 방깎 · 공버프를 한눈에 ──
const ROLE := {
	"slow": {"nm": "둔화", "ic": "빙", "col": Color("#5aa9ff"), "ds": "이동속도 48% 둔화"},
	"shred": {"nm": "방깎", "ic": "파", "col": Color("#ff8a3c"), "ds": "적 방어력 -30%"},
	"buff": {"nm": "공버프", "ic": "강", "col": Color("#5fd16a"), "ds": "주변 타워 피해·공속 강화"},
}

const SPECIAL := {
	"일단즐겨": {"img": "char_ildj", "ab": "card", "ln": "이러면 저는 주의를 줄 수밖에 없어요", "ln2": "레드카드입니다"},
	"집중겜": {"img": "char_jjg", "ab": "focus", "ln": "집중해. 한 방이면 돼"},
	"망무새": {"img": "char_mms", "ab": "doom", "ln": "난 망했어..."},
	"단단묵직": {"img": "char_ddmj", "ab": "wall", "ln": "묵직하게 막아선다"},
	"김야옹": {"img": "char_kyo", "ab": "burger", "ln": "편의점 햄버거로 꺼지쇼"},
	"앙앵모르딱": {"img": "char_amd", "ab": "swap", "ln": "나 탑으로 포변할래"},
	"배불배불": {"img": "char_bbb", "ab": "loner", "ln": "아 서폿차이 ㅅㅂ"},
	"배고배고": {"img": "boss_bgb", "ab": "roulette", "ln": "플레이브 콘서트 보러가서 롤체하실분"},
	"흐접새우": {"img": "hero_brj", "ab": "salute", "ln": "잘못들었습니다?"},
	"아리": {"img": "av_ari", "ab": "charm", "ln": "호에엥 하이영"},
	"heeツ": {"img": "av_hee", "ab": "hair", "ln": "모근이 너무 불쌍해.."},
	"jester": {"img": "char_jester", "ab": "dating", "ln": "아 미연시하고싶다"},
	"한입": {"img": "char_hanip", "ab": "picky", "ln": "난 못생긴 여자 싫어해"},
	"하오": {"img": "char_hao", "ab": "rob", "ln": "서폿 빈집털이하러가야겠다"},
	"팀원과싸우지말자": {"img": "char_team", "ab": "steal", "ln": "서폿도벽이즈의 시간이다"},
	"우거": {"img": "av_ugeoji", "ab": "shadow", "ln": "아 뭐지요?!"},
	"프싱": {"img": "char_psg", "ab": "dragon", "ln": "용의 강림", "lns": ["용의 강림", "프싱이 없다고? 서운하네"]},
	"맛동산장인유미": {"img": "char_yumi", "ab": "snack", "ln": "맛동산 드실래요?"},
	"조선제일하리보": {"img": "char_hrb", "ab": "jjip", "ln": "집집집집집집"},
	"승수": {"img": "char_ssu", "ab": "belt", "ln": "승객 여러분, 안전벨트를 매 주세요."},
	# 2026-12-16 피클 기획서 [완성] — 전용 그림이 없으면 포지션 × 단계 그림을 쓴다(img "")
	"겨울": {"img": "", "ab": "shrimp", "ln": "아니 새우야 깝치지마 좀 아니 나한테 왜 개념싸움을 하는거야 왜",
		"lns": ["아니 흐접새우 그냥 ㅋㅋㅋ 개까부네? 3티어상따리가 말이 많네", "아니 흐접새우 유미하고 내리지 말라니까 왜 자꾸 내리는거야? 새우야",
			"아니 새우야 깝치지마 좀 아니 나한테 왜 개념싸움을 하는거야 왜"]},
	"지르": {"img": "", "ab": "jgdiff", "ln": "강한 정글이 강한 미드를 만든다."},
	"태양": {"img": "", "ab": "chicken", "ln": "죄송합니다.. 치킨돌릴게요"},
	"해원": {"img": "", "ab": "erase", "ln": "야 유미야 너가 만든 저것좀 안되게 해줘 내가 불편해 ㅇㅅㅇ"},
	"탑박이": {"img": "", "ab": "topfan", "ln": ""},
	"삼겹살맛있더라": {"img": "", "ab": "horizon", "ln": "베이가를 풀어? 너넨 져라"},
}

const CARD_RED_X := 3.5     # 일단즐겨 4번째 공격
const SHADOW_DUR := 4.0     # 우거 그림자 지속
const SHADOW_X := 0.6       # 그림자 표창 피해 배율
const SHRIMP_SPD := 190.0   # 겨울 흐접새우 역주행 속도
const SHRIMP_HITS := 6
const SHRIMP_X := 2.0       # 흐접새우 한 번 부딪힐 때 = 겨울 피해 ×2
const CHICKEN_DMG := 0.20   # 태양 치킨(단계 보정 1+0.25×(단계-1) 곱함)
const CHICKEN_SPD := 0.08
const CHICKEN_DUR := 5.0
const HORIZON_R := 85.0
const HORIZON_DUR := 3.0
const HORIZON_STUN := 1.2

const BOSSES := {
	5: {"img": "boss_sr", "nm": "클랜마스터 신림", "ln": ["장신씨.. 스탭하실래요?", "나랑 싸워서 지면 스탭하는거다?"]},
	10: {"img": "boss_ddo", "nm": "관문 · 클랜마스터 또뀨", "ln": ["장신씨, 진실의 방으로 오시죠.", "억울하면 이기면 됩니다. 규정입니다."]},
	15: {"img": "boss_tw", "nm": "멘헤라 태웅", "ln": ["씩씩... 나와 같은 기분을 느껴봐라!!", "3연패다. 3연패. 씩씩."]},
	20: {"img": "boss_fin", "nm": "관문 · 흐접새우 본체", "ln": ["증바람 하실분?", "이거 캐리 픽임"]},
	25: {"img": "boss_sr", "nm": "신림 · 각성", "ln": ["장신씨, 이번엔 진짜 스탭입니다.", "각성했으니 다시 하시죠."]},
	30: {"img": "boss_ddo", "nm": "관문 · 또뀨 진실의 방", "ln": ["규정이 바뀌었습니다.", "이제부턴 제가 심판입니다."]},
	35: {"img": "boss_tw", "nm": "태웅 · 폭주", "ln": ["씩씩씩!!! 이제 멈출 수 없어", "4연패면... 5연패도 하는거지."]},
	40: {"img": "boss_bgb2", "nm": "관문 · 배고배고 대장", "ln": ["콘서트 끝나고 한 판 더?", "롤체만 하다 왔습니다."]},
	45: {"img": "boss_fin", "nm": "흐접새우 · 증바람", "ln": ["증바람 한 번 더 하실분?", "캐리 픽으로 끝내드리죠."]},
	50: {"img": "boss_sr", "nm": "관문 · 신림 스탭 면접", "ln": ["면접 시작하겠습니다.", "여기까지 온 거면 스탭 자격 있네요."]},
	55: {"img": "boss_bgb2", "nm": "배고배고 · 앵콜", "ln": ["앵콜! 앵콜!", "한 판만 더 하고 잡니다."]},
	60: {"img": "boss_ddo", "nm": "관문 · 또뀨 최종 심판", "ln": ["판결합니다. 유죄.", "규정 제1조, 또뀨는 지지 않는다."]},
	65: {"img": "boss_tw", "nm": "태웅 · 멸망전", "ln": ["멸망전은 이기러 나왔다.", "씩씩... 이번엔 안 진다."]},
	70: {"img": "boss_fin", "nm": "관문 · 흐접새우 장인", "ln": ["이 챔프 300판 했음", "장인한테 덤비지 마세요."]},
	75: {"img": "boss_sr", "nm": "신림 · 스탭 총동원", "ln": ["스탭 전원 집합!", "장신씨도 스탭 하셔야죠."]},
	80: {"img": "boss_tw", "nm": "관문 · 태웅 10연패", "ln": ["10연패... 이제 무서울 게 없다.", "씩씩씩씩!!!"]},
	85: {"img": "boss_ddo", "nm": "또뀨 · 운영진 회의", "ln": ["회의 결과 장신씨는 탈락입니다.", "이의는 받지 않습니다."]},
	90: {"img": "boss_bgb2", "nm": "관문 · 배고배고 마지막 콘서트", "ln": ["오늘이 마지막 공연입니다.", "끝나고 롤체 한 판?"]},
	95: {"img": "boss_sr", "nm": "신림 · 클랜마스터 각성", "ln": ["클랜마스터의 진짜 힘을 보여주지.", "장신씨, 마지막 기회입니다."]},
	100: {"img": "boss_fin", "nm": "흐접새우 본체 · 최종", "ln": ["이게 마지막 캐리 픽임", "잘못들었습니다? 이번엔 안 끝났습니다."]},
}
# 보스 체력 배수 — 예전 50웨이브 표(웨이브 → 배수)를 wp 로 이어서 읽는다. 관문은 여기에 GATE_MUL
const BOSS_MUL_REF := [[5.0, 9.0], [10.0, 7.0], [15.0, 5.5], [20.0, 4.6], [25.0, 4.0], [30.0, 3.6], [35.0, 3.3], [40.0, 3.0], [45.0, 2.7], [50.0, 2.5]]
const BOSS_SP_REF := 45.0

# ── 3단계: 타워 타겟팅 우선순위 ──
# tm 0=선두(가장 많이 진행) · 1=강적(체력 최대) · 2=약적(체력 최소). 보스는 어느 모드든 우선.
const TM_NM := ["선두", "강적", "약적"]
const TM_DS := ["가장 앞선 적", "체력이 가장 많은 적", "체력이 가장 적은 적"]
const TM_COL := [Color("#e8f0d8"), Color("#ff7a3c"), Color("#5aa9ff")]

# ── 3단계: 웨이브 조기 호출 ──
const ECALL_MIN := 2
const ECALL_PER_SEC := 0.36    # 남은 대기 1초당 보너스 금화(2026-12-15 물량 감축 0.8 → 0.36)
const RT_ECALL := Rect2(12, 846, 262, 60)   # 2026-12-14 사장님 「조기호출 버튼 잘 보이는 곳으로」 — 지도 왼쪽 아래(소환 바로 위)

# ── 3단계: 보스 고유 기믹 — 5의 배수마다, 후반은 강화 변형 ──
const BOSS_GK := {
	5:  {"k": "dash", "nm": "가속 돌진", "ds": "5초마다 1.8초 이속 +60%", "cd": 5.0, "dur": 1.8},
	10: {"k": "shield", "nm": "보호막", "ds": "6초마다 2초 피해 절반", "cd": 6.0, "dur": 2.0},
	15: {"k": "summon", "nm": "부하 소환", "ds": "7초마다 부하 2~3기", "cd": 7.0, "n": [2, 3]},
	20: {"k": "enrage", "nm": "광폭화", "ds": "체력 45% 이하 광폭화 · 이속 +25%", "at": 0.45},
	25: {"k": "dash", "nm": "각성 돌진", "ds": "4.6초마다 1.8초 이속 +70%", "cd": 4.6, "dur": 1.8},
	30: {"k": "shield", "nm": "보호막", "ds": "5.5초마다 2초 피해 절반", "cd": 5.5, "dur": 2.0},
	35: {"k": "shield", "nm": "보호막", "ds": "5.5초마다 2.2초 피해 절반", "cd": 5.5, "dur": 2.2},
	40: {"k": "dash", "nm": "돌진", "ds": "4.6초마다 1.8초 이속 +60%", "cd": 4.6, "dur": 1.8},
	45: {"k": "summon", "nm": "부하 소환", "ds": "6초마다 부하 3~4기", "cd": 6.0, "n": [3, 4]},
	50: {"k": "enrage", "nm": "광폭화", "ds": "체력 55% 이하 광폭화 · 이속 +25%", "at": 0.55},
	55: {"k": "dash", "nm": "앵콜 돌진", "ds": "4.2초마다 1.8초 이속 +75%", "cd": 4.2, "dur": 1.8},
	60: {"k": "shield", "nm": "보호막", "ds": "5초마다 2.5초 피해 절반", "cd": 5.0, "dur": 2.5},
	65: {"k": "summon", "nm": "부하 소환", "ds": "5.5초마다 부하 3~4기", "cd": 5.5, "n": [3, 4]},
	70: {"k": "dash", "nm": "장인 돌진", "ds": "4초마다 1.8초 이속 +75%", "cd": 4.0, "dur": 1.8},
	75: {"k": "enrage", "nm": "광폭화", "ds": "체력 60% 이하 광폭화 · 이속 +25%", "at": 0.60},
	80: {"k": "enrage", "nm": "광폭화", "ds": "체력 60% 이하 광폭화 · 이속 +25%", "at": 0.60},
	85: {"k": "shield", "nm": "보호막", "ds": "4.6초마다 2.5초 피해 절반", "cd": 4.6, "dur": 2.5},
	90: {"k": "shield", "nm": "보호막", "ds": "4.6초마다 2.5초 피해 절반", "cd": 4.6, "dur": 2.5},
	95: {"k": "dash", "nm": "각성 돌진", "ds": "3.6초마다 1.8초 이속 +85%", "cd": 3.6, "dur": 1.8},
	100: {"k": "enrage", "nm": "최종 광폭화", "ds": "체력 65% 이하 광폭화 · 이속 +30%", "at": 0.65},
}
const GK_DASH_MUL := 1.60
const GK_ENR_MUL := 1.25
const GK_SHIELD_RED := 0.5
const GK_ADD_HP := 0.35         # 부하 소환 체력 = 같은 웨이브 잡몹 × 이 값

# ── 1단계 고도화: 포지션 시너지 · 조커 · 성장형 · 버프 타일 ──
# 시너지: 포지션별 동일 2개/4개 + 5포지션 전부 보유(풀스쿼드)
const SYN_T := [2, 4]
const SYN_Y := 126.0
const SYN_H := 26.0
const SYN_CHIP_W := 100.0
const SYN_CHIP_GAP := 4.0
const SYN_DMG := {"top": [0.08, 0.15], "jg": [0.10, 0.20], "mid": [0.12, 0.25]}
const SYN_SPD_AD := [0.12, 0.25]
const SYN_CC := [0.25, 0.50]      # 탑: 기절·둔화·밀치기 지속
const SYN_JG_GOLD := [1, 2]
const SYN_SUP_DMG := [0.06, 0.12] # 서폿: 전 타워
const SYN_SUP_RNG := [0.06, 0.12]
const SYN_FULL_DMG := 0.10
const SYN_FULL_SPD := 0.10
const SYN_FULL_GOLD := 1
const SYN_DESC := {
	"top": {"t2": "기절·둔화·밀치기 +25% · 피해 +8%", "t4": "기절·둔화·밀치기 +50% · 피해 +15%"},
	"jg":  {"t2": "피해 +10% · 처치 금화 +1", "t4": "피해 +20% · 처치 금화 +2"},
	"mid": {"t2": "피해 +12%", "t4": "피해 +25%"},
	"ad":  {"t2": "공격 속도 +12%", "t4": "공격 속도 +25%"},
	"sup": {"t2": "전 타워 피해·사거리 +6%", "t4": "전 타워 피해·사거리 +12%"},
	"jk":  {"t2": "-", "t4": "-"},
}
const SYN_FULL_TXT := "5포지션 모두 1개 이상 → 전 타워 피해·공속 +10%, 처치 금화 +1"

# ── 2단계: 히든 0티어 조합식 ──
# 보드에 재료가 다 모이면 [조합] 버튼이 반짝이고, 패널에서 원클릭 합성. 재료는 소모된다.
# need: {"p": 포지션, "s": 최소 등급} · {"jk": true} 조커 아무 등급 · {"all": [포지션…], "s": 최소 등급}
const HIDDEN := {
	"gale": {"nm": "질풍의 추격", "pos": "ad", "img": "char_hrb", "col": Color("#4fe6dc"),
		"need": [{"p": "ad", "s": 7}, {"p": "jg", "s": 5}],
		"ds": ["3연발 집중 사격", "체력 10% 아래 즉사"],
		# 2026-12-11 밸런스: 재료(2티어+1中·下 둘 = 전투력 18)에 비해 0티어(60)라 3.3배 이득이었다.
		# 피해 9→6 · 쿨 1.2→1.4초로 초당 피해를 약 57%로 낮춰 실효 이득을 약 1.9배로 맞춘다.
		# 2026-12-15 밸런스: 실제 6판 모두 질풍을 평균 6기씩 쌓아 전체 피해의 58%를 냈다(자동 플레이 72%).
		# 재료를 원딜 7단계+정글 5단계(용의 강림과 같은 값)로 올리고 피해 6→4 · 즉사 12%→10%.
		"ab": {"nm": "질풍", "k": "burst", "cd": 1.4, "dmg": 4.0, "rng": 440.0, "n": 3, "exe": 0.10}},
	"dragon": {"nm": "용의 강림", "pos": "mid", "img": "char_psg", "col": Color("#ff8a3d"),
		"need": [{"p": "mid", "s": 7}, {"p": "mid", "s": 5}],
		"ds": ["초대형 불 장판 3초", "사거리 300 · 범위 118"],
		"ab": {"nm": "용강림", "k": "zone", "cd": 3.0, "dmg": 14.0, "rng": 300.0, "aoe": 118.0, "dur": 3.0}},
	"ironwall": {"nm": "철벽 진형", "pos": "top", "img": "char_ddmj", "col": Color("#9fb4c9"),
		"need": [{"p": "top", "s": 5}, {"p": "sup", "s": 5}, {"jk": true}],
		"ds": ["사거리 내 전체 피해", "45% 기절 1초", "주변(대각선 포함) 타워 피해 +81% · 공속 +39%"],
		"ab": {"nm": "철벽", "k": "around", "cd": 1.7, "dmg": 14.0, "rng": 230.0, "stunp": 0.45, "stun": 1.0, "buff": 0.25, "haste": 0.12}},
	"master": {"nm": "클랜마스터", "pos": "jk", "img": "hero_brj", "col": Color("#ffcf3f"),
		# 2026-12-11 밸런스: 2티어 5기(전투력 16) → 0티어(60) 3.75배 이득에 횟수 제한도 없어 정석 합성을 대체했다.
		# 재료를 1中·下 5기(45)로 올리고(1.33배) 판당 1회만 만들 수 있게 한다.
		"need": [{"all": ["top", "jg", "mid", "ad", "sup"], "s": 5}], "once": true,
		"ds": ["5포지션 2中+ 전부 소모 · 판당 1회", "7명 연쇄 · 처치 금화 ×3", "공격마다 50% 금화 +2"],
		"ab": {"nm": "군단", "k": "chain", "cd": 1.6, "dmg": 15.0, "rng": 280.0, "n": 7, "goldp": 0.5, "gold": 2, "killgold": 3}},
}
# 2026-12-15 사장님 「질풍추격·철벽진형 같은 퀘스트조합유닛 삭제」 — 조합식을 비워 새로 만들 수 없게 한다.
# HIDDEN 표는 남긴다(오늘 이어하던 판·옛 로그의 히든 타워가 깨지지 않게). 조합 버튼·패널·자동 플레이 합성도 꺼진다.
const REC_KEYS := []

# ── 2단계: 판마다 도전하는 미니 미션 5종 ──
const MISSION_DEF := [
	{"k": "merge3", "nm": "첫 합성 3회", "goal": 3, "rew": "gold", "amt": 20, "rtxt": "금화 +20"},
	{"k": "syn4", "nm": "포지션 시너지 4단계", "goal": 4, "rew": "freesum", "amt": 2, "rtxt": "무료 소환 2회"},
	{"k": "full", "nm": "풀스쿼드 달성", "goal": 5, "rew": "gold", "amt": 40, "rtxt": "금화 +40"},
	{"k": "grow15", "nm": "성장 타워 15킬", "goal": 15, "rew": "gold", "amt": 30, "rtxt": "금화 +30"},
	{"k": "hidden", "nm": "최고 단계(1上) 만들기", "goal": 1, "rew": "life", "amt": 3, "rtxt": "목숨 +3"},
]
const MIS_ALL_GOLD := 50

const JOKER_CHANCE := 0.07
const JOKER_AB := {"nm": "만능", "k": "single", "cd": 1.2, "dmg": 7.0, "rng": 250.0,
	"ds": ["같은 등급 아무 타워와 합성", "→ 상대 포지션 다음 등급"]}
const GROW_CHANCE := 0.30
const GROW_PER := 0.005       # 2026-12-14 사장님 「성장형이 밑도 끝도 없이 강해진다 — 한도」: 처치 1당 +0.5%
const GROW_CAP := 0.40       # 상한 +40%(처치 80에서 멈춤 · 전엔 +120%)

# ── 정글 고유 역할(2026-12-14 사장님 「정글이 애매하다」 → 1번 강타 · 2번 갱킹) ──
# 강타: 사거리 안 체력이 가장 많은 적에게 고정 피해(방어력 무시) · 보스에게 3배 → 보스 웨이브 담당
# 갱킹: 사거리와 상관없이 맵 전체에서 출구에 가장 가까운 적을 한 번 친다 → 새는 길 막기
const SMITE_CD := 8.0
const SMITE_X := 3.0
const SMITE_BOSS := 3.0
const GANK_CD := 12.0
const GANK_X := 2.0

# ── 배치 특성(2026-12-14 사장님 「배불배불의 서포터와 떨어지면 강해지는 특성 같은 특수 능력 여러 가지 · 밸붕 안 되게」) ──
# 고유 캐릭터가 아닌 클랜원 일부가 이름 해시로 하나씩 갖는다. 한 특성의 피해 상승은 +40% 안쪽.
const TRAIT_CHANCE := 0.40
const TRAIT := {
	"lone": {"nm": "고독", "ds": "상하좌우 빈칸 → 피해 +35%"},
	"duo": {"nm": "듀오", "ds": "옆 같은 포지션 → 피해 +20% · 공속 +10%"},
	"care": {"nm": "서폿바라기", "ds": "옆 서폿 → 공속 +25%"},
	"team": {"nm": "팀워크", "ds": "옆 다른 포지션 1개당 피해 +8% (최대 +32%)"},
	"choke": {"nm": "길목지기", "ds": "요충지 → 피해 +25%"},
	"clutch": {"nm": "역전각", "ds": "목숨 절반 이하 → 피해 +30%"},
	"carry": {"nm": "캐리", "ds": "옆에 상위 단계 없음 → 피해 +20%"},
}
const TRAIT_KEYS := ["lone", "duo", "care", "team", "choke", "clutch", "carry"]

const BUFF_N := [3, 4]
const BUFF := {
	"atk": {"nm": "공격력", "ic": "공", "col": Color("#ff6a3d"), "ds": "공격력 +30%"},
	"spd": {"nm": "공속", "ic": "속", "col": Color("#ffd23f"), "ds": "공격 속도 +25%"},
	"rng": {"nm": "사거리", "ic": "거", "col": Color("#5aa9ff"), "ds": "사거리 +25%"},
	"gold": {"nm": "금화", "ic": "금", "col": Color("#5fd16a"), "ds": "처치 금화 +2"},
}
const BUFF_MUL := {"atk": 1.30, "spd": 1.25, "rng": 1.25, "gold": 2}
const BUFF_VAL := {"atk": "+30%", "spd": "+25%", "rng": "+25%", "gold": "+2"}

# 보스 보상 카드
const REWARDS := {
	"gold": {"nm": "금화", "ic": "G"},
	"pick": {"nm": "타워 선택권", "ic": "★"},
	"upfree": {"nm": "무료 강화", "ic": "▲"},
	"freesum": {"nm": "무료 소환", "ic": "+"},
	"life": {"nm": "목숨 +5", "ic": "♥"},
	"joker": {"nm": "조커 타워", "ic": "J"},
}

# ── 🎴 T5-S3 재미 고도화(2026-12-17 회의 13차 · 설계 design/towerdef-fun-v2.md) ──
# 보상 창 10초 제한 · 안전 카드 15종 + 도박 카드 7종 · 태그 시너지 6종 · 대표 조합 컷인 · 밈 보스 기믹 3종
const REWARD_SEC := 10.0
const REWARD_SEC_TALL := 8.0          # 난이도 공허(5)·신(6)
const TAG_DMG_CAP := 0.60             # 태그로 오르는 피해 합계 상한
const CARD_SAFE := ["gold", "pick", "freesum", "life", "joker", "s6", "s7", "s8", "s9", "s10", "s11", "s12", "s13", "s14", "s15"]
const CARD_GAMBLE := ["g1", "g2", "g3", "g4", "g5", "g6", "g7"]
const CARD_MAX := {"s6": 3, "s7": 3, "s8": 2, "s9": 2, "s10": 3, "s11": 2, "s12": 2, "s13": 3, "s14": 2, "s15": 1, "g2": 1, "g6": 1}
const GAMBLE_LATE := 0.40             # 50·60·70·80·90 웨이브 보상에 도박 카드가 끼는 확률
const CUT_SEC := 2.4                  # 대표 조합 컷인 길이
# 카드 글 — nm 이름 · ds 한 줄(안전) / gain·loss 두 줄(도박)
const CARD_TXT := {
	"s6": {"nm": "포지션 훈련", "ds": "피해 +15%"},
	"s7": {"nm": "손풀기", "ds": "전 타워 공속 +8%"},
	"s8": {"nm": "시야 확보", "ds": "전 타워 사거리 +8%"},
	"s9": {"nm": "방어구 분쇄", "ds": "적 방어력 -8% · 2초"},
	"s10": {"nm": "발목 잡기", "ds": "적 이동속도 -5%"},
	"s11": {"nm": "보스 사냥꾼", "ds": "보스 피해 +18%"},
	"s12": {"nm": "금화 손길", "ds": "처치 금화 +1"},
	"s13": {"nm": "웨이브 보너스", "ds": "웨이브 금화 +20%"},
	"s14": {"nm": "판매왕", "ds": "판매 환급 +20%"},
	"s15": {"nm": "첫 타격", "ds": "웨이브 첫 적 · 체력 6% 피해"},
	"g1": {"nm": "노밴 선언", "gain": "금화 +%d · 다음 웨이브 ×2", "loss": "최다 포지션 봉인 · 1웨이브"},
	"g2": {"nm": "증바람", "gain": "처치 금화 ×2", "loss": "적 이동속도 +25%"},
	"g3": {"nm": "목숨 도박", "gain": "선택권 2장 · 금화 +%d", "loss": "목숨 -2"},
	"g4": {"nm": "강제 앵콜", "gain": "다음 웨이브 금화 ×3", "loss": "즉시 시작 · 적 1.6배"},
	"g5": {"nm": "전부 아니면 전무", "gain": "50% · 금화 ×2", "loss": "50% · 금화 0"},
	"g6": {"nm": "광폭화 실험", "gain": "전 타워 피해 +40%", "loss": "목숨 -3"},
	"g7": {"nm": "보스 조기 소환", "gain": "처치 시 목숨 +3 · 금화 +%d", "loss": "놓치면 즉시 패배"},
}
# 밈 보스 기믹 — 이 웨이브에서는 BOSS_GK 를 대신한다
const BOSS_MEME := {10: "room", 15: "sigh", 30: "room", 35: "sigh", 40: "concert", 55: "concert",
	60: "room", 65: "sigh", 80: "sigh", 85: "room", 90: "concert"}
const MEME := {
	"room": {"nm": "진실의 방", "cd": 8.0, "dur": 1.5, "sp": 1.30},
	"concert": {"nm": "콘서트 매혹", "cd": 12.0, "n": 2, "dur": 5.0},
	"sigh": {"nm": "씩씩 연패", "at": 0.5},
}

const RT_REC := Rect2(486, 10, 84, 50)
const RT_MIS := Rect2(578, 10, 74, 50)
const PANEL_Y := 160.0

const INK := Color("#1b1f16")
const GOLD := Color("#ffcf3f")
const BAD := Color("#e2334f")
const GOOD := Color("#5fd16a")

var rng := RandomNumberGenerator.new()
var grng := RandomNumberGenerator.new()   # 보스 기믹 전용 — 본 게임 난수 흐름을 건드리지 않는다
var font: Font
var tex := {}

var members: Array = []
var roster: Array = [[], [], [], [], [], [], [], [], [], []]
var seed_day := ""
# 2026-12-15 사장님 「게임 스타트유닛이 매번 똑같은 기분」 — 소환 난수·등급별 명단을 날짜 시드 하나로 묶어 두면
# 새로고침할 때마다 같은 순서로 같은 사람이 나오고, 1下처럼 9명 넘는 등급은 하루 종일 같은 두 명이 빠졌다.
# 이제 판마다 새 시드(지도는 그대로 날짜별). --seed 를 준 시험은 그 값 그대로라 재현된다.
var game_seed := 0
var fixed_seed := false
var mirror := false

# 길 — lanes[k] = {"pts", "seg", "len", "zones": [[d0, d1, "swamp"|"canyon"]]}. pts·seg_len·path_len은 0번 길(그리기·데모용)
var lanes: Array = []
var pts := PackedVector2Array()
var seg_len := PackedFloat32Array()
var path_len := 0.0
var spawn_n := 0              # 잡몹 번갈아 보내기용
# 칸 — 격자 좌표 · 지형
var spot_g: Array = []        # [Vector2i(열, 행)]
var spot_hill: Array = []     # bool
var spot_at := {}             # Vector2i → 칸 인덱스
var rocks: Array = []         # [Vector2] 바위 중심(월드)
var trees: Array = []         # [Vector2] 숲 칸 중심(월드)
# 카메라
var cam_s := 1.0
var cam_x := 0.0
var cam_y := 0.0
var cam_over := false          # 전체 보기
# 2026-12-14 사장님 지시 「PC 에선 16:9 꽉 채우기」 — 가로 화면이면 지도를 눕혀(입구 왼쪽 → 진영 오른쪽) 왼쪽에 크게,
# 조작판(720 세로 칸)은 오른쪽에 붙인다. 세로 화면(폰)은 예전 그대로.
var wmap := false              # 가로 지도
var force_wide := -1           # --wide / --tall (시험용)
var map_seed := 0
var vsz := Vector2(W, H)       # 지금 화면 크기(논리 좌표)
var modal_o := Vector2.ZERO    # 가로 화면에서 시작·결과·보상 창을 화면 가운데로
var rock_g: Array = []
var tree_g: Array = []
var map_hp := MAP_HP
var shot_demo := ""
var panning := false
var pan_from := Vector2.ZERO
var pan_cam := 0.0
var scroll_drag := false

var state := "title"   # title · play · reward · pick · over
var wave := 0
var wave_t := 0.0
var spawn_left := 0
var spawn_t := 0.0
var gold := START_GOLD
var gold_acc := 0.0            # 처치 금화 소수점 모으기
var lives := LIVES
var diff := 0              # 난이도(DIFF 인덱스) — 첫 화면에서 고르고, 고른 값은 저장
var best_d := [0, 0, 0, 0, 0, 0, 0]  # 난이도별 최고 웨이브(깨면 WAVES+1)
# 난이도별 「깬 적 있음」 — 웨이브 수가 20→50→100 으로 바뀌어 옛 클리어(21·51)가 best_d 로는 깬 걸로 안 보였다
# (2026-12-15 아리 제보 「이지 깼는데 보통이 안 열림」). 이제 깨면 이 표에 남고, 디스코드 로그인 기록(window.td_clr)도 합친다.
var clr_d := [false, false, false, false, false, false, false]
var clr_poll := ""
var today_d := [0, 0, 0, 0, 0, 0, 0]   # 난이도별 오늘 최고
var unlock_msg := ""             # 이번 판으로 새로 열린 난이도(결과 화면에 띄움)
var summons := 0
var kills := 0
var t_play := 0.0
var won := false
var speed_x := 1
# 🌐 온라인 생존 대결(2026-12-16 사장님 「누가 오래살아남냐로 대결」) — 키아트 화면(keyart.js)이 window.td_room 을 두면
#    그 방의 시드·배속·난이도로 시작하고, 내 웨이브·목숨·킬을 주기적으로 올려 서로의 생존 현황을 본다.
var net_on := false            # 이번 판이 온라인 대결인가
var net_room := ""             # 방 코드(5자리)
var net_uid := ""              # 방 안에서만 쓰는 표식
var net_who := ""              # 방 안 닉네임(정지 표시·관전 표시용)
var net_seed := 0              # 방이 정한 공통 시드(지도·명단이 같아진다)
var net_spd := 1.0             # 방이 정한 배속 1·1.5·2·3
var net_diff := -1             # 방이 정한 난이도(방장이 고른 값 · -1 이면 내 저장값)
var net_sync_t := 0.0          # 다음 생존 상태 올리기까지
var net_alive := true          # 아직 살아 있는가(끝나면 false 로 한 번 올린다)
var net_paused := false        # 방 전원 일시정지 상태(keyart.js window.td_room_ctl)
var net_paused_by := ""        # 누가 정지했나
var net_paused_by_uid := ""
var net_lost := false           # 방 연결이 끊겼다(keyart.js window.td_room_lost) — 혼자 계속하지 않고 멈춘다
var net_ctl_t := 0.0           # 방 상태(정지·배속) 읽는 간격
const NET_CTL_SEC := 0.2
var spd_acc := 0.0             # 1.5배속처럼 실수 배속을 1/60초 단위로 쌓는 그릇
var net_auto_t := 0.0          # 로비 자동 시작 확인 간격
const NET_SYNC_SEC := 1.5      # 생존 상태·보드 스냅샷 올리는 간격(초) — 관전 화면이 1.5초마다 새로워진다
const DLG_CD := 20.0           # 한 타워가 대사를 다시 하기까지(초) — 125명이 쉬지 않고 수다 떨지 않게
var boss_id := -1
var lose_why := ""
# 📊 밸런스 로그(2026-12-14 사장님 「유저들의 플레이로그를 남겨서 밸런스 패치할 수 있도록」)
# 판이 끝나면 _submit_log 가 웹(keyart.js td_log → 봇 /td/log)으로 보낸다. 밸런스를 바꿀 때마다 LOG_VER 를 올린다 — 통계가 판본별로 갈린다.
const LOG_VER := "2026-12-17a"
var lg_rw: Array = []          # 보스 보상 [웨이브, 나온 셋, 고른 것, 자동 선택, 고르기까지 걸린 초]
var lg_leak: Dictionary = {}   # "웨이브" → 새어 나간 목숨
var lg_sell: Array = []        # 단계별 판매 수(1~10)
var lg_up := 0                 # 강화 횟수
var up_atk := {}
var up_spd := {}
var free_up := 0
var free_sum := 0
var rewards: Array = []
var card_rng := RandomNumberGenerator.new()   # 보상 카드 후보 전용(주간 시드에서 후보가 같아야 한다)
var rb := {}                   # 이번 판 카드 효과(중첩 수·도박 상태)
var reward_t := 0.0            # 보상·선택권 창 남은 초
var reward_t0 := 0.0
var reward_w := 0              # 이번 보상 창의 보스 웨이브
var s6_pos := "top"            # 포지션 훈련 카드가 고를 포지션(카드에 미리 보인다)
var pick_more := 0             # 목숨 도박 — 선택권이 한 장 더 남았다
var rw_freeze := false        # 화면 확인용(?demo=rewardg) — 제한시간을 멈춘다
var rw_wait := false           # 시험용 --rwwait: 자동 플레이가 카드를 안 골라 제한시간 자동 선택을 시험한다
var auto_gamble := false       # 시험용 --gamble: 자동 플레이가 도박 카드를 먼저 고른다
var tags_d := {}               # data/tags.json
var tag_m := {}                # norm(이름) → 클랜원 번호
var tg: Array = []             # 칸별 태그 [피해, 공속, 사거리, 보스 피해]
var tg_kgold := 0              # 운영진 — 처치 금화 +1
var tg_staff3 := false         # 운영진 3명 — 웨이브 보상 +25%
var tg_live := {}              # 지금 발동 중인 태그 → 타워 수
var tg_sig := -1
var tags_on := {}              # 이번 판에 한 번이라도 발동한 태그
var combo_seen := {}           # 이번 판에 컷인을 띄운 대표 조합
var staff3_done := false
var cutins: Array = []         # 띄울 컷인 줄
var lg_gamble: Array = []      # [{w, id, ok}]
var pick_opts: Array = []
var pick_stage := 2
var syn_n := {}
var syn_full := false
var buffs: Array = []
var syn_open := false
var st_joker := 0
var st_jmerge := 0
var st_growkill := 0
# 3단계 — 조기 호출
var ecall_n := 0
var ecall_gold := 0

# 2단계 — 히든 조합 · 미니 미션
var rec_open := false
var mis_open := false
var rec_ok: Array = []          # 지금 합성 가능한 레시피 키
var rec_mat: Dictionary = {}    # 칸 인덱스 → 레시피 키 (반짝임 표시용)
var merges_n := 0
var crafted: Dictionary = {}    # 이번 판에 만든 히든 조합 키 — 판당 1회 레시피(once) 확인용
var st_hidden := 0
var st_t5 := 0
var mis: Array = []             # [{k,nm,goal,rew,amt,rtxt,done}]
var mis_clear := false
var toasts: Array = []

var cells: Array = []
var enemies: Array = []
var shots: Array = []
var zones: Array = []
var allies: Array = []    # 겨울 흐접새우 — 길을 거꾸로 달리는 아군
var tosses: Array = []    # 태양 치킨 던지기 연출
var rings: Array = []
var floats: Array = []
var bubbles: Array = []
var sparks: Array = []
var muzzles: Array = []     # 발사 순간 총구 플래시
var beams: Array = []       # 체인 번개 · 저격 법 · 히트 섬광
var choke_n := {}           # 칸 → 사거리 안 길이(px)
var choke_cells: Array = [] # 요충지 칸
var banner := {"t": 0.0, "nm": "", "img": "", "w": 0}
var next_eid := 1

var drag_from := -1
var drag_pos := Vector2.ZERO
var shot_t := -1.0
var shot_clk := 0.0
var web_ui := OS.has_feature("web")   # 웹 빌드(순위표 단추 표시) — 화면 확인 때는 --webui
var shot_path := ""
var shot_over := false
var shot_camy := -1.0
var press_pos := Vector2.ZERO
var dragging := false
var sel_cell := -1
var spd_ok_c := true      # ⏩ 배속 해금 여부(1초마다 다시 읽음 — 버튼 글자용)
var spd_ok_t := 0.0
var paused := false        # 일시정지 버튼 — 아무 곳이나 누르면 계속
# 👁 온라인 대결 관전(2026-12-16 사장님 「다른 참가자 화면 관전」) — keyart.js 패널의 닉네임을 누르면 window.td_watch 가 선다.
var watch_on := false
var watch_uid := ""
var watch_who := ""
var watch_snap: Dictionary = {}
var watch_t := 0.0
var watch_save_cam: Array = []
var watch_save_cam_ok := false
const WATCH_POLL_SEC := 0.35
var sell_arm := -1         # 판매 확인 대기 중인 칸(한 번 더 눌러야 판다)
var sell_arm_t := 0.0
const SELL_ARM_SEC := 3.0
var tut := -1              # 첫 판 안내 단계 0 소환 → 1 합성 → 2 강화, -1 끝
var tut_done := false
const TUT_TXT := ["① 소환", "② 같은 유닛 끌어 겹치기 → 합성", "③ 공격·공속 강화"]
const R_TUT := Rect2(12, 130, 696, 56)
# 판 중간 저장 — 웨이브가 시작될 때마다, 앱이 뒤로 갈 때 저장. 오늘 시드일 때만 이어하기.
const RUN_PATH := "user://towerdef_run3.cfg"   # 9단계(2026-12-14)부터 단계 번호가 달라 예전 판 저장은 안 읽는다
const R_CONT := Rect2(160, 956, 400, 74)
const RUN_KEYS := ["wave", "wave_t", "spawn_left", "spawn_t", "gold", "lives", "summons", "kills", "t_play",
	"boss_id", "up_atk", "up_spd", "free_up", "free_sum", "buffs", "st_joker", "st_jmerge", "st_growkill",
	"ecall_n", "ecall_gold", "merges_n", "crafted", "st_hidden", "st_t5", "mis", "mis_clear", "lg_rw", "lg_leak", "lg_sell", "lg_up",
	"cells", "enemies", "next_eid", "speed_x", "diff", "spawn_n",
	"rb", "tags_on", "combo_seen", "staff3_done", "lg_gamble", "s6_pos", "pick_more"]
var run_wave := 0          # 이어할 판의 웨이브(0이면 없음)
var run_diff := 0
func _diff_rect(i: int) -> Rect2:
	# 난이도 7개(신 추가) — 한 줄에 다 들어가게 폭을 나눈다
	var n := DIFF.size()
	var gap := 6.0
	var w := (W - 48.0 - gap * float(n - 1)) / float(n)
	return Rect2(24.0 + float(i) * (w + gap), 1162, w, 60)


# 난이도 해금: 바로 아래 난이도를 깼거나, 이미 그 난이도로 뛴 기록이 있으면(예전부터 보통·어려움을 하던 사람) 열려 있다
func _unlocked(d: int) -> bool:
	return autoplay or d <= 0 or int(best_d[d]) > 0 or int(best_d[d - 1]) > WAVES or bool(clr_d[d - 1])

var best_wave := 0
var best_day := ""
var best_today := 0

const RT_SELL := Rect2(12, 928, 150, 120)
const RT_SUMMON := Rect2(174, 928, 372, 120)
const RT_SPEED := Rect2(558, 928, 72, 120)
const RT_PAUSE := Rect2(636, 928, 72, 120)
const RT_MUTE := Rect2(660, 14, 48, 44)
const R_START := Rect2(160, 1040, 400, 110)
# 2026-12-15 사장님 「클리어 시 다시하기만 있는데 메인 화면 돌아가기·다음 난이도 넘어가기 추가」 — 결과 화면 버튼
const R_NEXT := Rect2(160, 948, 400, 80)    # 다음 난이도로(깼고 다음 난이도가 있을 때만)
const R_HOME := Rect2(160, 1166, 400, 74)   # 메인 화면으로
const R_RANK := Rect2(250, 300, 220, 50)   # 첫 화면 「🏆 순위표」(웹에서만 — 키아트 덮개를 다시 연다)
const UP_X := 12.0
const UP_Y := 1060.0
const UP_CW := 132.0
const UP_GAP := 7.0

var autoplay := false
var log_print := false          # 시험용: 판이 끝나면 밸런스 로그를 LOG 줄로 찍는다(--logjson)
# 2026-12-14 사장님 「프레임이 뚝뚝 끊긴다」 — 매 프레임 다시 그리던 지도(길·지형·칸 바닥)를 한 번만 그려 두는 층.
# map_layer 는 부모보다 먼저(뒤에) 그려지고, 카메라는 위치·배율만 바꾼다. 내용이 바뀔 때(map_key)만 다시 그린다.
var cv: CanvasItem = self
var sb_cache := {}
var nd_cache := {}
var map_layer: Node2D
var map_key := ""
var fast := 1
var quiet := false

# 소리
var audio_ok := true
var bgm_player: AudioStreamPlayer
var bgm_bgb: AudioStreamPlayer   # 2026-12-15 사장님 「배고배고 출현시 bgm 이걸로」 — 배고배고 보스가 살아 있는 동안만
const BGB_DB := -5.0             # 원곡이 기본 배경음보다 5dB 크다 — 같은 크기로 들리게
var bgm_started := false
var muted := false
# 2026-12-14 사장님 「볼륨이 온오프만 되고 조절이 안 된다」 — 스피커를 누르면 음량 창(배경음악·효과음 따로)
var vol_open := false
var vol_bgm := 0.8
var vol_sfx := 0.8
var vol_drag := -1
const RT_VOL := Rect2(420, 64, 288, 190)
const BGM_DB := -10.0
const SFX_DB := -4.0

# ── 2026-12-14 사장님 「오른쪽 강화·설명 UI 대폭 축소 · 대부분 팝업 · 인게임 화면 더 크게」 ──
# 가로 화면의 오른쪽 조작판을 720 → SIDE_W 로 줄이고, 설명(지형 안내·타워 상세·시너지·조합·미션·DPS)은 화면 가운데 팝업으로 띄운다.
# 세로 화면은 예전 자리(RT_*) 그대로 — 아래 r_*() 가 화면 방향에 맞는 자리를 준다.
const SIDE_W := 440.0
const SX := 14.0            # 조작판 왼쪽 여백
const SBW := 78.0           # 조작판 5칸 버튼 너비
const SBG := 5.5
const WR_INFO_Y := 312.0    # 고른 타워 정보 카드 시작
const WR_ECALL_Y := 950.0
const WR_UP_Y := 1028.0
const WR_BOT_Y := 1150.0
const RT_DPS := Rect2(420, 846, 92, 60)
const DPS_WIN := 10.0       # 최근 DPS — 이 초 동안의 피해(지수 가중)
var dps_open := false
var help_open := false
var info_pop := -1          # 가로: 「자세히」 로 연 타워 칸
var info_nobtn := false


func _sb5(k: int) -> float:
	return SX + float(k) * (SBW + SBG)


func r_rec() -> Rect2:
	return Rect2(_sb5(0), 78, SBW, 50) if wmap else RT_REC


func r_mis() -> Rect2:
	return Rect2(_sb5(1), 78, SBW, 50) if wmap else RT_MIS


func r_dps() -> Rect2:
	return Rect2(_sb5(2), 78, SBW, 50) if wmap else RT_DPS


func r_help() -> Rect2:
	return Rect2(_sb5(3), 78, SBW, 50) if wmap else Rect2()


func r_mute() -> Rect2:
	return Rect2(_sb5(4), 78, SBW, 50) if wmap else RT_MUTE


func r_vol() -> Rect2:
	return Rect2(SIDE_W - SX - 300.0, 136, 300, 190) if wmap else RT_VOL


func r_ecall() -> Rect2:
	return Rect2(242, WR_ECALL_Y, SIDE_W - SX - 242.0, 68) if wmap else RT_ECALL


func r_auto() -> Rect2:
	return Rect2(SX, WR_ECALL_Y, 96, 68) if wmap else RT_AUTO


func r_aecall() -> Rect2:
	return Rect2(118, WR_ECALL_Y, 116, 68) if wmap else RT_AECALL


func r_watch_back() -> Rect2:
	return Rect2(SX, 1010, SIDE_W - SX * 2.0, 76) if wmap else Rect2(120, 1036, 480, 104)


func r_sell() -> Rect2:
	return Rect2(SX, WR_BOT_Y, 92, 118) if wmap else RT_SELL


func r_summon() -> Rect2:
	return Rect2(SX + 98, WR_BOT_Y, 186, 118) if wmap else RT_SUMMON


func r_speed() -> Rect2:
	return Rect2(SX + 290, WR_BOT_Y, 58, 118) if wmap else RT_SPEED


func r_pause() -> Rect2:
	return Rect2(SX + 354, WR_BOT_Y, 58, 118) if wmap else RT_PAUSE


func _any_pop() -> bool:
	return syn_open or rec_open or mis_open or dps_open or help_open or info_pop >= 0


# 지도 위 가운데에 720 폭 UI(튜토리얼·알림)를 얹는 자리 — 세로는 그대로
func _mapui_o() -> Vector2:
	if not wmap:
		return Vector2.ZERO
	var mr := map_r()
	return Vector2(mr.position.x + (mr.size.x - W) * 0.5, mr.position.y).round()


# 2026-12-16 사장님 「모바일 가로 화면에서 보상 선택창·보스 등장 경고 글자가 너무 작다」 —
# 가로는 캔버스 높이 1280 이 폰 세로 1080px 안에 줄어 들어가서 720 폭 창이 작게 보인다. 옆 자리는 남으니 창째로 키운다.
const WIDE_MODAL_K := 1.8     # 보상·선택권 창 배율(가로)
const WIDE_MODAL_PIV := Vector2(360, 560)   # 그 창을 키울 때 가운데로 삼는 점
const WIDE_BANNER_K := 1.6     # 보스 경보·알림 배율(가로) — 지도 폭이 모자라면 그만큼 줄인다


func _modal_k() -> float:
	return WIDE_MODAL_K if wmap and (state == "reward" or state == "pick") else 1.0


func _modal_xf_o() -> Vector2:
	var k := _modal_k()
	return modal_o + WIDE_MODAL_PIV - WIDE_MODAL_PIV * k


func _banner_k() -> float:
	if not wmap:
		return 1.0
	return clampf(map_r().size.x / W, 1.0, WIDE_BANNER_K)


# ── DPS ──
func t_dps(t) -> float:
	return float(t.get("dw", 0.0)) / DPS_WIN


func _dps_list() -> Array:
	var out: Array = []
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		out.append([i, t_dps(t)])
	out.sort_custom(func(a, b): return a[1] > b[1])
	return out


func _tower_nm(t) -> String:
	if t.get("jk", false):
		return "조커"
	if is_hidden(t):
		return String(HIDDEN[t.hd].nm)
	return String(members[t.m].n)


func _fmt_n(v: float) -> String:
	var n := int(round(v))
	if n >= 100000:
		return "%.0fk" % (float(n) / 1000.0)
	if n >= 10000:
		return "%.1fk" % (float(n) / 1000.0)
	var s := str(n)
	if n >= 1000:
		s = s.substr(0, s.length() - 3) + "," + s.substr(s.length() - 3)
	return s


func _draw_dps_panel() -> void:
	var lst := _dps_list()
	var rows_max := 22 if wmap else int((MAP_B - 8.0 - PANEL_Y - 6.0 - 236.0) / 36.0)
	var nrow: int = mini(lst.size(), rows_max)
	var ph := 196.0 + maxf(1.0, float(nrow)) * 36.0 + 40.0
	var pr := Rect2(12, PANEL_Y + 6, W - 24, ph)
	draw_rect(Rect2(0, PANEL_Y, W, H - PANEL_Y), Color(0.02, 0.03, 0.02, 0.90))
	_rrect(pr, Color(0.05, 0.07, 0.05, 0.99), 16, Color(GOLD, 0.85), 3)
	var tot := 0.0
	var byp := {}
	for p in POS_KEYS:
		byp[p] = 0.0
	var other := 0.0
	for it in lst:
		tot += float(it[1])
		var tp := tower_pos(cells[it[0]])
		if byp.has(tp):
			byp[tp] += float(it[1])
		else:
			other += float(it[1])
	_text(Vector2(28, PANEL_Y + 44), "유닛 DPS", 27, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(150, PANEL_Y + 44), "팀 합계 %s" % _fmt_n(tot), 20, Color.WHITE, -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_x_icon(Vector2(pr.end.x - 30, PANEL_Y + 36), 0.6)
	_text(Vector2(28, PANEL_Y + 66), "최근 %d초 초당 피해 · 버프·둔화 타워 낮음" % int(DPS_WIN), 14, Color(1, 1, 1, 0.52), W - 56, false, HORIZONTAL_ALIGNMENT_LEFT)
	# 포지션별 합계
	var bx := 28.0
	var bw := (W - 56.0 - 4.0 * 8.0) / 5.0
	for k in range(5):
		var p: String = POS_KEYS[k]
		var col: Color = POS[p].col
		var r := Rect2(bx + k * (bw + 8.0), PANEL_Y + 80, bw, 78)
		_rrect(r, Color(col, 0.16), 10, Color(col, 0.75), 2)
		_text(Vector2(r.position.x, r.position.y + 22), "%s %d" % [POS[p].nm, int(syn_n.get(p, 0))], 16, col.lightened(0.3), r.size.x)
		_text(Vector2(r.position.x, r.position.y + 50), _fmt_n(byp[p]), 24, Color.WHITE, r.size.x, true)
		var sh := 0.0 if tot <= 0.0 else float(byp[p]) / tot * 100.0
		_text(Vector2(r.position.x, r.position.y + 70), "%d%%" % int(round(sh)), 13, Color(1, 1, 1, 0.6), r.size.x)
	# 목록 머리
	var y := PANEL_Y + 186.0
	_text(Vector2(40, y), "#", 14, Color(1, 1, 1, 0.45), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(76, y), "유닛", 14, Color(1, 1, 1, 0.45), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(0, y), "DPS", 14, Color(1, 1, 1, 0.45), W - 190, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(0, y), "이번 판 누적", 14, Color(1, 1, 1, 0.45), W - 44, false, HORIZONTAL_ALIGNMENT_RIGHT)
	y += 10.0
	if lst.size() == 0:
		_text(Vector2(0, y + 30), "—", 18, Color(1, 1, 1, 0.55), W)
	var top := float(lst[0][1]) if lst.size() > 0 else 0.0
	for n in range(nrow):
		var i: int = lst[n][0]
		var t = cells[i]
		var d: float = lst[n][1]
		var tp := tower_pos(t)
		var col: Color = POS[tp].col if POS.has(tp) else Color("#e6d36b")
		var r := Rect2(28, y, W - 56, 32)
		if n % 2 == 0:
			_rrect(r, Color(1, 1, 1, 0.04), 6)
		if top > 0.0:
			_rrect(Rect2(r.position.x, r.position.y, maxf(6.0, r.size.x * d / top), r.size.y), Color(col, 0.16), 6)
		_text(Vector2(40, y + 22), "%d" % (n + 1), 15, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		draw_rect(Rect2(66, y + 6, 4, 20), col)
		var nm := _tower_nm(t)
		_text(Vector2(76, y + 22), nm, _fit(nm, 230.0, 17), Color.WHITE, 236.0, false, HORIZONTAL_ALIGNMENT_LEFT)
		var tag: String = STAGE_TAG[t.s - 1] if t.s <= STAGE_TAG.size() else ""
		_text(Vector2(316, y + 22), tag, 14, STAGE_COL[t.s - 1], -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(0, y + 23), _fmt_n(d) if d >= 0.5 else "-", 19, GOLD if d >= 0.5 else Color(1, 1, 1, 0.4), W - 190, false, HORIZONTAL_ALIGNMENT_RIGHT)
		_text(Vector2(0, y + 22), _fmt_n(float(t.get("dsum", 0.0))), 15, Color(1, 1, 1, 0.7), W - 44, false, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 36.0
	if lst.size() > nrow:
		_text(Vector2(0, y + 22), "+%d" % (lst.size() - nrow), 15, Color(1, 1, 1, 0.5), W)


# 가로 조작판 가운데 — 아무 칸도 안 골랐을 때 DPS 상위 몇 명(누르면 전체 DPS 창)
func _dps_mini_rect() -> Rect2:
	if sel_cell >= 0 and cells[sel_cell] != null:   # 타워 정보 카드 아래로
		return Rect2(SX, WR_ECALL_Y - 12.0 - 290.0, SIDE_W - SX * 2.0, 290)
	return Rect2(SX, WR_INFO_Y, SIDE_W - SX * 2.0, 290)


func _draw_dps_mini() -> void:
	var r := _dps_mini_rect()
	var lst := _dps_list()
	_rrect(r, Color(0.05, 0.07, 0.05, 0.80), 12, Color(1, 1, 1, 0.12), 2)
	_text(Vector2(r.position.x + 14, r.position.y + 30), "DPS 상위", 20, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(r.position.x, r.position.y + 30), "›", 26, Color(1, 1, 1, 0.6), r.size.x - 14, false, HORIZONTAL_ALIGNMENT_RIGHT)
	var y := r.position.y + 50.0
	if lst.size() == 0:
		_text(Vector2(r.position.x, y + 40), "—", 15, Color(1, 1, 1, 0.5), r.size.x)
	var top := float(lst[0][1]) if lst.size() > 0 else 0.0
	for n in range(mini(lst.size(), 6)):
		var t = cells[lst[n][0]]
		var d: float = lst[n][1]
		var tp := tower_pos(t)
		var col: Color = POS[tp].col if POS.has(tp) else Color("#e6d36b")
		var rr := Rect2(r.position.x + 10, y, r.size.x - 20, 36)
		if top > 0.0:
			_rrect(Rect2(rr.position, Vector2(maxf(6.0, rr.size.x * d / top), rr.size.y)), Color(col, 0.18), 6)
		draw_rect(Rect2(rr.position.x + 6, y + 8, 4, 20), col)
		var nm := _tower_nm(t)
		_text(Vector2(rr.position.x + 18, y + 24), nm, _fit(nm, 200.0, 17), Color.WHITE, 206.0, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(rr.position.x + 226, y + 24), STAGE_TAG[t.s - 1], 13, STAGE_COL[t.s - 1], -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(rr.position.x, y + 25), _fmt_n(d) if d >= 0.5 else "-", 19, GOLD if d >= 0.5 else Color(1, 1, 1, 0.4), rr.size.x - 10, false, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 40.0


# ── 가로 조작판 위쪽 ──
func _draw_hud_wide() -> void:
	draw_rect(Rect2(0, 0, SIDE_W, 232), Color(0, 0, 0, 0.25))
	_text(Vector2(SX + 2, 28), "WAVE", 15, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	var wv := "%d/%d" % [max(wave, 1), WAVES]
	_text(Vector2(SX + 2, 60), wv, _fit(wv, 140.0, 30), Color.WHITE, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_bar(Rect2(SX + 2, 66, 150, 6), 1.0 - wave_t / WAVE_SEC if wave > 0 else 0.0, Color("#ffffffaa"))
	var lc := GOOD if lives > 10 else (GOLD if lives > 5 else BAD)
	_heart(Vector2(190, 44), 12, lc)
	var ls := "%d" % lives
	_text(Vector2(208, 56), ls, _fit(ls, 70.0, 30), lc, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	draw_circle(Vector2(300, 44), 13, GOLD)
	draw_circle(Vector2(300, 44), 13, INK, false, 2.0)
	var gs := "%d" % gold
	_text(Vector2(320, 56), gs, _fit(gs, SIDE_W - 330.0, 30), GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_draw_entry_buttons()
	_draw_side_btns()
	_draw_syn()
	# 보스 줄
	var y0 := 242.0
	var b = _enemy(boss_id) if boss_id >= 0 else null
	if b != null:
		var info: Dictionary = BOSSES[b.w]
		var tx: Texture2D = tex.get(info.img)
		if tx:
			draw_texture_rect(tx, Rect2(SX, y0, 42, 42), false)
		var bn: String = String(info.nm)
		_text(Vector2(62, y0 + 18), bn, _fit(bn, 140.0, 17), Color.WHITE, 146.0, true, HORIZONTAL_ALIGNMENT_LEFT)
		var gks: String = _boss_gk_nm(int(b.w))
		if gks != "":
			var gcol: Color = BAD if bool(b.get("enr", false)) else (Color("#c9a6ff") if BOSS_MEME.has(int(b.w)) else Color("#ffb347"))
			var gr := Rect2(212, y0 + 1, SIDE_W - SX - 212.0, 22)
			_rrect(gr, Color(gcol, 0.20), 7, Color(gcol, 0.70), 2)
			_text(Vector2(gr.position.x, gr.position.y + 16), gks, _fit(gks, gr.size.x - 12.0, 13), Color(gcol.lightened(0.35), 0.98), gr.size.x)
		_bar(Rect2(62, y0 + 28, SIDE_W - SX - 62.0, 14), b.hp / b.mhp, BAD)
		if float(b.get("shield", 0.0)) > 0.0:
			_rrect(Rect2(62, y0 + 45, SIDE_W - SX - 62.0, 3), Color(0.48, 0.84, 1.0, 0.92), 2)
	elif wave > 0:
		var nb := 0
		for k in BOSSES.keys():
			if int(k) > wave and (nb == 0 or int(k) < nb):
				nb = int(k)
		if nb > 0:
			var tx2: Texture2D = tex.get(BOSSES[nb].img)
			if tx2:
				draw_texture_rect(tx2, Rect2(SX, y0, 42, 42), false, Color(1, 1, 1, 0.6))
			_text(Vector2(62, y0 + 28), ("관문 · WAVE %d" if is_gate(nb) else "보스 · WAVE %d") % nb, 18, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	draw_line(Vector2(SX, 300), Vector2(SIDE_W - SX, 300), Color(1, 1, 1, 0.08), 2.0)
	_draw_ecall()


# DPS · 도움말 버튼 (도움말은 가로만)
func _draw_side_btns() -> void:
	var r := r_dps()
	_btn(r, Color(0.16, 0.12, 0.05, 0.92) if dps_open else Color(0.10, 0.10, 0.08, 0.92), Color(GOLD, 0.75))
	_text(Vector2(r.position.x, r.position.y + (26 if r.size.y < 56 else 30)), "DPS", 21, Color.WHITE, r.size.x)
	_text(Vector2(r.position.x, r.position.y + (43 if r.size.y < 56 else 50)), "유닛별", 12, Color(GOLD, 0.85), r.size.x)
	if wmap:
		var h := r_help()
		_btn(h, Color(0.10, 0.10, 0.08, 0.92), Color(1, 1, 1, 0.35))
		_text(Vector2(h.position.x, h.get_center().y + 12.0), "?", 34, Color.WHITE, h.size.x, true)


# ── 가로: 고른 타워 정보 카드(짧게) — 자세한 설명은 「자세히」 팝업 ──
func _winfo_chips(i: int) -> Array:
	var t = cells[i]
	var jk: bool = t.get("jk", false)
	var hd: bool = is_hidden(t)
	var a := t_ab(t)
	var p := tower_pos(t)
	var chips: Array = [[("히든" if hd else ("JOKER" if jk else (STAGE_TAG[t.s - 1] if t.s < ST_HID else "0티어"))), STAGE_COL[t.s - 1]], [POS[p].nm, POS[p].col], [a.nm, GOLD]]
	for rk in t_roles(t):
		chips.append([ROLE[rk].nm, ROLE[rk].col])
	if t.get("grow", false):
		chips.append(["성장형", GOOD])
	var tk := t_trait(t)
	if tk != "":
		chips.append([String(TRAIT[tk].nm), Color("#c9a0ff")])
	return chips


# 칩을 줄바꿈해 놓았을 때 끝나는 y
func _winfo_chips_end(i: int) -> float:
	var x := SX + 14.0
	var y := WR_INFO_Y + 52.0
	for c in _winfo_chips(i):
		var w := font.get_string_size(c[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 18
		if x + w > SIDE_W - SX - 10.0:
			x = SX + 14.0
			y += 34.0
		x += w + 6
	return y + 30.0


func _winfo_h(i: int) -> float:
	return _winfo_chips_end(i) - WR_INFO_Y + 176.0


func _draw_info_wide(i: int) -> void:
	var t = cells[i]
	var r := Rect2(SX, WR_INFO_Y, SIDE_W - SX * 2.0, _winfo_h(i))
	_rrect(r, Color(0.06, 0.08, 0.05, 0.95), 12, STAGE_COL[t.s - 1], 3)
	var nm := _tower_nm(t)
	_text(Vector2(SX + 14, WR_INFO_Y + 38), nm, _fit(nm, r.size.x - 28.0, 28), Color.WHITE, r.size.x - 28.0, true, HORIZONTAL_ALIGNMENT_LEFT)
	var x := SX + 14.0
	var y := WR_INFO_Y + 52.0
	for c in _winfo_chips(i):
		var w := font.get_string_size(c[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 18
		if x + w > SIDE_W - SX - 10.0:
			x = SX + 14.0
			y += 34.0
		draw_rect(Rect2(x, y, w, 28), Color(c[1], 0.22))
		draw_rect(Rect2(x, y, w, 28), c[1], false, 2.0)
		_text(Vector2(x, y + 20), c[0], 16, Color.WHITE, w)
		x += w + 6
	var ye := _winfo_chips_end(i)
	_text(Vector2(SX + 14, ye + 22), "피해 %d · %.1f초 · 사거리 %d" % [int(tower_dmg(i)), tower_cd(i), int(tower_rng(i))], 17, Color(1, 1, 1, 0.85), r.size.x - 28.0, false, HORIZONTAL_ALIGNMENT_LEFT)
	var d := t_dps(t)
	_text(Vector2(SX + 14, ye + 50), "DPS %s" % (_fmt_n(d) if d >= 0.5 else "-"), 19, GOLD, -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(SX + 14, ye + 50), "누적 %s" % _fmt_n(float(t.get("dsum", 0.0))), 15, Color(1, 1, 1, 0.6), r.size.x - 28.0, false, HORIZONTAL_ALIGNMENT_RIGHT)
	var tr := _tm_rect(i)
	var tm := int(t.get("tm", 0)) % 3
	var tc: Color = TM_COL[tm]
	_btn(tr, Color(tc.darkened(0.78), 0.96), Color(tc, 0.85))
	_text(Vector2(tr.position.x + 12, tr.position.y + 26), "타겟 · %s" % TM_NM[tm], 18, Color(tc.lightened(0.35), 1.0), 180.0, false, HORIZONTAL_ALIGNMENT_LEFT)
	_mode_dots(Vector2(tr.end.x - 16.0, tr.get_center().y), tm, tc)
	var lr := _lk_rect(i)
	var lk: bool = t.get("lk", false)
	_btn(lr, Color(0.20, 0.16, 0.04, 0.96) if lk else Color(0.08, 0.1, 0.07, 0.96), GOLD if lk else Color(1, 1, 1, 0.45))
	_padlock(Vector2(lr.position.x + 26.0, lr.get_center().y + 2.0), 16.0, GOLD if lk else Color(1, 1, 1, 0.8), not lk)
	_text(Vector2(lr.position.x + 40.0, lr.position.y + 26), "잠김" if lk else "잠금", 18, GOLD if lk else Color.WHITE, lr.size.x - 48.0)
	var mr := _more_rect(i)
	_btn(mr, Color(0.08, 0.1, 0.07, 0.96), Color(1, 1, 1, 0.45))
	_text(Vector2(mr.position.x, mr.position.y + 26), "자세히 ›", 18, Color.WHITE, mr.size.x)


func _more_rect(i: int) -> Rect2:
	var y := _winfo_chips_end(i) + 118.0
	var w := (SIDE_W - SX * 2.0 - 28.0 - 10.0) * 0.5
	return Rect2(SX + 14.0 + w + 10.0, y, w, 40)
var auto_merge := false   # 저장: SAVE_PATH b/auto
var auto_ecall := false   # 저장: SAVE_PATH b/auto_ecall — 자동 조기호출 토글
var auto_t := 0.0
var auto_merge_arg := false
var sfx_players: Array = []
var sfx_streams := {}
var sfx_last := {}
var _sb: StyleBoxFlat
var hit_n := 0
var dbg_t := 0.0


func _ready() -> void:
	_sb = StyleBoxFlat.new()
	RenderingServer.set_default_clear_color(Color("#22331f"))
	map_layer = Node2D.new()
	map_layer.show_behind_parent = true
	add_child(map_layer)
	map_layer.draw.connect(_draw_map_layer)
	font = load("res://assets/font/Pretendard-Bold.subset.woff2")
	var fb = load("res://assets/font/fallback_cjk.ttf")
	if fb and font is FontFile:
		(font as FontFile).fallbacks = [fb]
	for k in ["char_ildj", "char_jjg", "char_mms", "char_ddmj", "char_kyo", "char_amd", "char_bbb", "boss_bgb",
			"hero_brj", "av_ari", "av_hee", "av_ugeoji", "char_psg", "char_yumi", "char_hrb", "char_ssu",
			"char_jester", "char_hanip", "char_hao", "char_team",
			"boss_sr", "boss_ddo", "boss_tw", "boss_fin", "boss_bgb2",
			"pos_top", "pos_jg", "pos_mid", "pos_ad", "pos_sup", "pos_jk",
			"mob_slime", "mob_goblin", "mob_mage", "mob_golem"]:
		tex[k] = load("res://assets/img/%s.webp" % k)
	# 단계 × 포지션 그림(고유 그림이 없는 클랜원) — td_<포지션>_<단계 1~9>
	for pk in POS_KEYS:
		for sn in range(1, ST_MAX + 1):
			var tk := "td_%s_%d" % [pk, sn]
			tex[tk] = load("res://assets/img/%s.webp" % tk)
	audio_ok = DisplayServer.get_name() != "headless"
	if audio_ok:
		_setup_audio()
	var d := Time.get_date_dict_from_system()
	seed_day = "%04d-%02d-%02d" % [d.year, d.month, d.day]
	var seed_v := hash(seed_day)
	if OS.has_feature("web"):
		var q = JavaScriptBridge.eval("location.search", true)
		if typeof(q) == TYPE_STRING and q.find("auto=1") >= 0:
			autoplay = true
	for a in OS.get_cmdline_user_args():
		if a == "--auto":
			autoplay = true
		if a.begins_with("--seed="):
			seed_v = int(a.substr(7))
			fixed_seed = true
		if a.begins_with("--diff="):
			diff = clampi(int(a.substr(7)), 0, DIFF.size() - 1)
		if a == "--fast":
			fast = 40
		if a == "--wide":
			force_wide = 1
		if a == "--tall":
			force_wide = 0
		if a.begins_with("--hp="):
			map_hp = float(a.substr(5))
		if a.begins_with("--quiet"):
			quiet = true
		# 개발용 화면 캡처: --shot=초:경로 --over --camy=값
		if a.begins_with("--shot="):
			var sp2: PackedStringArray = a.substr(7).split(":")
			shot_t = float(sp2[0])
			shot_path = sp2[1]
		if a == "--over":
			shot_over = true
		if a == "--rwwait":   # 시험용: 보상 카드를 안 골라 10초 자동 선택을 시험
			rw_wait = true
		if a == "--gamble":   # 시험용: 도박 카드를 먼저 고른다
			auto_gamble = true
		if a == "--logjson":
			log_print = true
		if a == "--automerge":   # 시험용: 자동조합 켠 채로
			auto_merge_arg = true
		if a == "--autoecall":   # 시험용: 자동 조기호출 켠 채로
			auto_ecall = true
		if a == "--webui":   # 화면 확인용: 웹 전용 단추(순위표)를 데스크톱에서도 그린다
			web_ui = true
		if a.begins_with("--camy="):
			shot_camy = float(a.substr(7))
		if a.begins_with("--demo="):
			shot_demo = a.substr(7)
	for p in POS_KEYS:
		up_atk[p] = 0
		up_spd[p] = 0
	_load_members()
	_load_dialogues()
	_load_tags()
	_build_roster(seed_v)
	map_seed = seed_v
	wmap = _want_wide()
	_build_path(seed_v)
	_load_best()
	if auto_merge_arg:
		auto_merge = true
	_load_run_info()
	if autoplay and not quiet:
		print("MAP choke_cells=%s path_len=%.0f cells=%d" % [str(choke_cells), path_len, n_cells()])
	rng.seed = seed_v
	grng.seed = seed_v + 606
	if autoplay:
		_start()
	if shot_demo != "":
		_demo(shot_demo)
	# 화면 확인용: ?demo=board|reward|pick|info
	if OS.has_feature("web"):
		var q2 = JavaScriptBridge.eval("location.search", true)
		if typeof(q2) == TYPE_STRING and q2.find("demo=") >= 0:
			_demo(q2.get_slice("demo=", 1).get_slice("&", 0))


# ── 소리 ──
func _setup_audio() -> void:
	bgm_player = AudioStreamPlayer.new()
	var b: AudioStream = load("res://assets/audio/bgm_defense.mp3")
	if b is AudioStreamMP3:
		(b as AudioStreamMP3).loop = true
	bgm_player.stream = b
	bgm_player.volume_db = BGM_DB
	add_child(bgm_player)
	bgm_bgb = AudioStreamPlayer.new()
	var bb: AudioStream = load("res://assets/audio/bgm_bgb.mp3")
	if bb is AudioStreamMP3:
		(bb as AudioStreamMP3).loop = true
	bgm_bgb.stream = bb
	add_child(bgm_bgb)
	# 2026-12-14 효과음 교체 — Kenney CC0 재료를 겹쳐 만든 한 방 소리(tooling/towerdef_sfx.py · assets/audio/CREDITS.txt)
	for k in ["click", "summon", "merge", "hit", "hit2", "hit3", "kill", "upgrade", "boss", "win", "lose", "wave", "leak"]:
		sfx_streams[k] = load("res://assets/audio/sfx_%s.wav" % k)
	# 2026-12-15 사장님 「타워의 공격사운드 전부 제각각으로 분리」 — 능력마다 고유 공격음(tooling/towerdef_atk_sfx.py 로 합성)
	for k in AB.keys() + ["joker"]:
		var fk: String = String(ATK_ALIAS.get(k, k))
		var path := "res://assets/audio/sfx_atk_%s.wav" % fk
		if not ResourceLoader.exists(path):
			continue
		var st = load(path)
		if st != null:
			sfx_streams["atk_" + k] = st
	for i in range(6):
		var p := AudioStreamPlayer.new()
		p.volume_db = SFX_DB
		add_child(p)
		sfx_players.append(p)
	_apply_vol()


func _apply_vol() -> void:
	if bgm_player == null:
		return
	bgm_player.volume_db = BGM_DB + linear_to_db(maxf(vol_bgm, 0.001))
	if bgm_bgb != null:
		bgm_bgb.volume_db = BGM_DB + BGB_DB + linear_to_db(maxf(vol_bgm, 0.001))
	for p in sfx_players:
		p.volume_db = SFX_DB + linear_to_db(maxf(vol_sfx, 0.001))
	_music_sync()


# 배고배고 보스(boss_bgb2)가 살아 있으면 그 곡, 아니면 기본 배경음 — 기본 곡은 멈춘 자리에서 이어 튼다
func _bgb_on() -> bool:
	if state != "play" or boss_id < 0 or bgm_bgb == null or bgm_bgb.stream == null:
		return false
	var b = _enemy(boss_id)
	if b == null:
		return false
	return String(BOSSES.get(int(b.get("w", 0)), {}).get("img", "")) == "boss_bgb2"


func _music_sync() -> void:
	if bgm_player == null:
		return
	var want_bgm: bool = audio_ok and bgm_started and not muted and vol_bgm > 0.01
	var bgb := want_bgm and _bgb_on()
	if bgm_bgb != null:
		if bgb and not bgm_bgb.playing:
			bgm_bgb.play()
		elif not bgb and bgm_bgb.playing:
			bgm_bgb.stop()
	# 멈춰 둔(paused) 동안은 playing 이 false 라서 둘 다 본다 — 아니면 매 프레임 처음부터 다시 튼다
	var on: bool = bgm_player.playing or bgm_player.stream_paused
	if want_bgm and not on:
		bgm_player.play()
	elif not want_bgm and on:
		bgm_player.stream_paused = false
		bgm_player.stop()
	if want_bgm and bgm_player.stream_paused != bgb:
		bgm_player.stream_paused = bgb


func _vol_bar(k: int) -> Rect2:
	return Rect2(r_vol().position.x + 20.0, r_vol().position.y + 84.0 + 66.0 * k, r_vol().size.x - 40.0, 16.0)


func _vol_mute_rect() -> Rect2:
	return Rect2(r_vol().end.x - 104.0, r_vol().position.y + 12.0, 92.0, 34.0)


func _vol_set(k: int, x: float) -> void:
	var b := _vol_bar(k)
	var v: float = clampf((x - b.position.x) / b.size.x, 0.0, 1.0)
	v = snappedf(v, 0.05)
	if k == 0:
		vol_bgm = v
	else:
		vol_sfx = v
	if v > 0.0 and muted:
		muted = false
	_apply_vol()


# 음량 창 누르기 — 창이 열려 있으면 이 입력은 여기서 끝난다
func _vol_press(p: Vector2) -> bool:
	if not vol_open:
		if r_mute().has_point(p):
			vol_open = true
			play_sfx("click")
			return true
		return false
	if r_vol().has_point(p):
		if _vol_mute_rect().has_point(p):
			muted = not muted
			_apply_vol()
			_save_cfg()
			play_sfx("click")
			return true
		for k in range(2):
			if _vol_bar(k).grow_individual(6, 22, 6, 22).has_point(p):
				vol_drag = k
				_vol_set(k, p.x)
				return true
		return true
	vol_open = false   # 창 밖을 누르면 닫기만
	_save_cfg()
	return true


func _draw_vol() -> void:
	var r := r_vol()
	_rrect(Rect2(r.position + Vector2(0, 4), r.size), Color(0, 0, 0, 0.35), 14)
	_rrect(r, Color(0.06, 0.08, 0.05, 0.97), 14, Color(GOLD, 0.7), 2)
	_text(Vector2(r.position.x + 20, r.position.y + 37), "소리", 24, GOLD, -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	var mr := _vol_mute_rect()
	_btn(mr, Color(BAD.darkened(0.5), 0.95) if muted else Color(0.12, 0.15, 0.11, 0.95), BAD if muted else Color(1, 1, 1, 0.45))
	_text(Vector2(mr.position.x, mr.position.y + 23), "음소거 중" if muted else "음소거", 17, Color.WHITE, mr.size.x)
	var nm := ["배경음악", "효과음"]
	for k in range(2):
		var b := _vol_bar(k)
		var v: float = vol_bgm if k == 0 else vol_sfx
		var al: float = 0.45 if muted else 1.0
		_text(Vector2(b.position.x, b.position.y - 12), nm[k], 19, Color(1, 1, 1, 0.9 * al), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(b.position.x, b.position.y - 12), "%d%%" % int(round(v * 100.0)), 19, Color(GOLD, al), b.size.x, false, HORIZONTAL_ALIGNMENT_RIGHT)
		_rrect(b, Color(1, 1, 1, 0.14), 8)
		if v > 0.0:
			_rrect(Rect2(b.position, Vector2(maxf(16.0, b.size.x * v), b.size.y)), Color(GOLD, 0.85 * al), 8)
		var kx: float = b.position.x + b.size.x * v
		draw_circle(Vector2(kx, b.get_center().y), 14.0, Color(0, 0, 0, 0.35))
		draw_circle(Vector2(kx, b.get_center().y - 1.0), 12.0, Color(1, 1, 1, al))


# 첫 터치(사용자 제스처)에서 BGM 시작 — 브라우저 자동재생 정책
func _bgm_start() -> void:
	if not audio_ok or bgm_started or bgm_player == null:
		return
	bgm_started = true
	_apply_vol()


# 공격음 — 능력별 소리, 같은 소리는 0.12초 간격, 공격음끼리는 동시에 ATK_VOICES 개까지만(후반 소음 방지).
# 자리가 없으면 다른 소리를 끊지 않고 그냥 건너뛴다.
const ATK_VOICES := 4
const HD_SND := {"gale": "rapid", "dragon": "dragon", "ironwall": "quake", "master": "chain"}
# 2026-12-15 사장님 「공격이펙트, 공격방식 차별화」 — 능력마다 탄 모양·속도·궤적·맞는 연출을 나눈다.
# 그리기 호출은 예전 공용 탄(꼬리 6마디 ×2 + 원 6개 ≈ 18번)보다 적게 — 렉 수정 때 줄인 비용을 다시 늘리지 않는다.
const SHOT_ST := {
	"rapid": "bullet", "loner": "bullet", "salute": "bullet", "joker": "bullet",
	"pierce": "arrow", "snipe": "tracer", "focus": "tracer",
	"blast": "orb", "doom": "orb", "swap": "orb", "burn": "fire", "dragon": "fire", "melt": "acid",
	"chain": "bolt", "burger": "bolt", "dating": "heart", "charm": "heart",
	"execute": "blade", "bleed": "blade", "hair": "blade", "steal": "blade", "jjip": "blade",
	"smash": "rock", "knock": "rock", "stun": "rock", "wall": "rock", "picky": "rock",
	"slow": "ice", "cheer": "star", "rally": "star", "snack": "star", "allow": "coin", "rob": "coin",
	"roulette": "dice",
	"shadow": "blade", "jgdiff": "orb", "chicken": "rock", "erase": "blade", "topfan": "rock", "horizon": "orb", "shrimp": "bullet",
}
# 2026-12-16 새 고유 능력은 비슷한 기존 공격음을 빌려 쓴다
const ATK_ALIAS := {"shadow": "jjip", "jgdiff": "blast", "chicken": "knock", "erase": "execute", "topfan": "stun",
	"horizon": "doom", "shrimp": "salute"}
const SHOT_SPD := {"bullet": 1450.0, "tracer": 2600.0, "arrow": 1550.0, "orb": 760.0, "fire": 760.0, "acid": 800.0,
	"bolt": 1700.0, "blade": 1150.0, "rock": 980.0, "ice": 1200.0, "star": 950.0, "coin": 950.0, "heart": 900.0, "dice": 950.0}
const LOB_ST := ["orb", "fire", "acid", "rock", "coin", "dice"]  # 포물선으로 던지는 탄


func _shot_st(t) -> String:
	return str(SHOT_ST.get(_atk_snd(t).substr(4), "bullet"))


func _atk_snd(t) -> String:
	if t.get("hd", "") != "":
		return "atk_" + str(HD_SND.get(t.hd, "rapid"))
	if t.get("jk", false):
		return "atk_joker"
	return "atk_" + str(members[t.m].ab)


func play_atk(k: String) -> void:
	if not sfx_streams.has(k):
		play_sfx("hit", 0.12)
		return
	if not audio_ok or muted or vol_sfx <= 0.01:
		return
	var t := Time.get_ticks_msec() / 1000.0
	if t - float(sfx_last.get(k, -99.0)) < 0.12 or t - float(sfx_last.get("_atk", -99.0)) < 0.035:
		return
	var busy := 0
	var free_p: AudioStreamPlayer = null
	for p in sfx_players:
		if p.playing:
			if p.has_meta("atk") and bool(p.get_meta("atk")):
				busy += 1
		elif free_p == null:
			free_p = p
	if busy >= ATK_VOICES or free_p == null:
		return
	sfx_last[k] = t
	sfx_last["_atk"] = t
	free_p.stream = sfx_streams[k]
	free_p.set_meta("atk", true)
	free_p.play()


func play_sfx(k: String, cd: float = 0.0) -> void:
	if not audio_ok or muted or vol_sfx <= 0.01 or not sfx_streams.has(k):
		return
	if cd > 0.0:
		var t := Time.get_ticks_msec() / 1000.0
		if t - float(sfx_last.get(k, -99.0)) < cd:
			return
		sfx_last[k] = t
	if k == "hit":  # 타격은 아주 자주 나니까 세 가지 중 하나를 골라 같은 소리 반복을 피한다
		k = ["hit", "hit2", "hit3"][randi() % 3]
	for p in sfx_players:
		if not p.playing:
			p.stream = sfx_streams[k]
			p.set_meta("atk", false)
			p.play()
			return
	if sfx_players.size() > 0:
		var p0: AudioStreamPlayer = sfx_players[0]
		p0.stream = sfx_streams[k]
		p0.set_meta("atk", false)
		p0.play()


func _demo(k: String) -> void:
	_start()
	wave = 5
	wave_t = 20.0
	gold = 340
	for i in range(cells.size()):
		if i % 4 != 3:
			cells[i] = _new_tower(1 + (i * 7) % 7)
	# 조커·성장형·시너지 시연
	cells[2] = _new_joker(3)
	cells[17] = _new_joker(1)
	var gp := [0, 5, 9, 14]
	var gv := [12, 34, 51, 8]
	for j in range(gp.size()):
		if cells[gp[j]] != null:
			cells[gp[j]].grow = true
			cells[gp[j]].gk = gv[j]
	_recalc_syn()
	for p in POS_KEYS:
		up_atk[p] = (hash(p) % 4)
		up_spd[p] = (hash(p + "s") % 3)
	for j in range(14):
		_spawn_minion()
		enemies[j].d = 140.0 + j * 150.0
	_spawn_boss(5)
	enemies[enemies.size() - 1].d = 900.0
	enemies[enemies.size() - 1].hp = 1e9
	enemies[enemies.size() - 1].mhp = 2e9
	_recalc_syn()
	_recalc_recipes()
	if k == "reward":
		_boss_reward()
	elif k == "reward2":
		_boss_reward()
		rewards = ["gold", "freesum", "life"]
	elif k == "rewardg":      # 관문 보상 — 안전 2 + 도박 1 · 제한시간 게이지
		wave = 20
		_boss_reward_at(20)
		rewards = ["s7", "s6", "g1"]
		reward_t = 6.4
		rw_freeze = true
	elif k == "rewardg2":
		wave = 40
		_boss_reward_at(40)
		rewards = ["s11", "s15", "g7"]
		reward_t = 2.2
		rw_freeze = true
	elif k == "cutin":        # 대표 조합 컷인 C1(겨울·흐접새우)
		var c0: Dictionary = tags_d.combos[0]
		var ma: int = int(tag_m.get(norm(String(c0.cut[0][0])), 0))
		var mb: int = int(tag_m.get(norm(String(c0.cut[1][0])), 1))
		cutins = [{"id": "C1", "tag": String(c0.tag), "a": {"m": ma, "s": int(members[ma].s), "ln": String(c0.cut[0][1])},
			"b": {"m": mb, "s": int(members[mb].s), "ln": String(c0.cut[1][1])}, "t": CUT_SEC * 0.5, "hold": true}]
	elif k == "meme":         # 진실의 방(무적) + 콘서트 매혹(타워 2기) 화면
		enemies[enemies.size() - 1]["inv"] = 1e9
		enemies[enemies.size() - 1].w = 10
		enemies[enemies.size() - 1].gt = 1e9
		for pt in [Vector2(250, 300), Vector2(420, 420)]:
			var ci := cell_at(pt)
			if ci >= 0 and cells[ci] != null:
				cells[ci]["chm"] = 1e9
		var be = enemies[enemies.size() - 1]
		cam_y = epos(be).y - VIEW_H * 0.5
		_cam_clamp()
		for ci in range(cells.size()):
			if cells[ci] != null and absf(cell_rect(ci).get_center().y - epos(be).y) < 150.0 and int(ci) % 3 == 0:
				cells[ci]["chm"] = 1e9
	elif k == "drag":
		# 단계 색·드래그 점선 가이드 확인 — 1~9단계를 고루 깔고 같은 사람 셋을 흩어 둔 뒤 하나를 끄는 중
		for i in range(cells.size()):
			if cells[i] != null and not is_hidden(cells[i]) and not cells[i].get("jk", false):
				cells[i] = _new_tower(1 + i % 9)
		var src := 10
		cells[src] = _new_tower(2)
		for j in [1, 22, 31]:
			if j < cells.size():
				cells[j] = _new_tower(2, int(cells[src].m))
		auto_merge = false
		drag_from = src
		dragging = true
		drag_pos = view_o() - Vector2(cam_x, cam_y) * cam_s + cell_rect(src).get_center() * cam_s + Vector2(60, 40)
		_recalc_syn()
	elif k == "pick":
		_take_reward("pick")
	elif k == "info":
		sel_cell = 8
		speed_x = 1
	elif k == "recipe":
		_demo_fill("ironwall")
		_recalc_recipes()
		rec_open = true
	elif k == "mission":
		merges_n = 4
		st_growkill = 9
		st_hidden = 1
		_check_missions()
		mis_open = true
	elif k == "fx":
		# 이펙트 검수 — 요충지에 둔화 · 방깎 · 공버프 · 딜러를 모아 놓고 적을 쏟아 붓는다
		enemies.clear()
		cells = []
		cells.resize(n_cells())
		wave = 20
		wave_t = 20.0
		spawn_left = 0
		gold = 900
		sel_cell = -1
		toasts.clear()
		for m in mis:
			m.done = true
		mis_clear = true
		var slots := [8, 9, 10, 15, 16, 20, 21, 14]
		var abs := ["slow", "melt", "cheer", "snipe", "chain", "blast", "focus", "quake"]
		for j in range(slots.size()):
			var mi := _find_ab(String(abs[j]))
			if mi >= 0:
				cells[slots[j]] = _new_tower(5 + 2 * (j % 2), mi)
		_recalc_syn()
		var base_d := _demo_d_near(cell_rect(15).get_center())
		for j in range(16):
			_spawn_minion()
			var e0 = enemies[enemies.size() - 1]
			e0.d = max(40.0, base_d - 260.0 + float(j) * 34.0)
			e0.hp = e0.mhp * 0.9
			e0.mhp = e0.hp / 0.62
			if j % 3 == 0:
				e0.sh = 0.30
				e0.sht = 60.0
			if j % 4 == 1:
				e0.slow = 60.0
				e0.slowm = 0.52
		_spawn_boss(95)
		var b3 = _enemy(boss_id)
		if b3 != null:
			b3.d = max(40.0, base_d - 40.0)
			b3.hp = b3.mhp * 0.55
			b3.sh = 0.45
			b3.sht = 60.0
			b3.slow = 60.0
			b3.slowm = 0.52
		banner = {"t": 0.0, "nm": "", "img": "", "w": 0}
		speed_x = 1
		autoplay = false
	elif k == "cast":
		# 신규 초상 4종(jester · 한입 · 하오 · 팀원과싸우지말자) 검수용
		enemies.clear()
		cells = []
		cells.resize(n_cells())
		wave = 8
		wave_t = 30.0
		spawn_left = 0
		toasts.clear()
		var want := ["jester", "한입", "하오", "팀원과싸우지말자"]
		for j in range(want.size()):
			var mi2 := _find_key(String(want[j]))
			if mi2 >= 0:
				cells[13 + j] = _new_tower(5, mi2)
				cells[13 + j].pop = 0.0
		_recalc_syn()
		banner = {"t": 0.0, "nm": "", "img": "", "w": 0}
		sel_cell = -1
		speed_x = 1
		autoplay = false
	elif k == "action":
		for j in range(26):
			_spawn_minion()
			var e0 = enemies[enemies.size() - 1]
			e0.d = 240.0 + float(j) * 58.0
			e0.hp = e0.mhp * 0.55
			e0.mhp = e0.hp / 0.72
	elif k == "aim":
		# 3단계 — 타겟 우선순위가 실제로 먹는지(조준 표시) 확인용
		wave = 8
		wave_t = 15.0
		spawn_left = 0
		toasts.clear()
		for m in mis:
			m.done = true
		mis_clear = true
		enemies.clear()
		boss_id = -1
		banner = {"t": 0.0, "nm": "", "img": "", "w": 0}
		var d0 := _demo_d_near(cell_rect(1).get_center())
		var f0 := [0.80, 0.95, 0.55]
		for j in range(3):
			_spawn_minion()
			var e1 = enemies[enemies.size() - 1]
			e1.d = max(20.0, d0 - 18.0 - float(j) * 30.0)
			e1.mhp = 6000.0
			e1.hp = e1.mhp * float(f0[j])
		sel_cell = 1
		if cells[1] != null:
			cells[1].tm = 0
	elif k == "dash":
		# 3단계 — 5웨이브 보스 가속 돌진 연출 확인용
		enemies.clear()
		wave = 10
		wave_t = 16.0
		spawn_left = 0
		gold = 520
		sel_cell = -1
		_spawn_boss(5)
		var b2 = _enemy(boss_id)
		if b2 != null:
			b2.d = _demo_d_near(Vector2(300, 544))
			b2.hp = 1e9
			b2.mhp = 2e9
			b2.dash = 9.0
	elif k == "final":
		# 3단계 — 마지막 관문 보스 광폭화·보호막 확인용
		enemies.clear()
		wave = WAVES - 1
		wave_t = 16.0
		spawn_left = 0
		gold = 640
		sel_cell = -1
		_spawn_boss(WAVES)
		var b1 = _enemy(boss_id)
		if b1 != null:
			b1.d = _demo_d_near(Vector2(300, 544))
			b1.hp = b1.mhp * 0.44
			b1.shield = 9.0


# 시험용 — 주어진 지점에서 가장 가까운 경로 거리(보스/몹 배치)
func _demo_d_near(p: Vector2) -> float:
	var bd := 0.0
	var bdist := 1e9
	var q := 0.0
	while q < path_len:
		var dd := path_pos(q).distance_to(p)
		if dd < bdist:
			bdist = dd
			bd = q
		q += 16.0
	return bd


func _demo_put(p: String, st: int) -> void:
	var e := _empty_cells()
	if e.is_empty():
		return
	for mi in roster[st - 1]:
		if members[mi].p == p:
			cells[e[0]] = _new_tower(st, mi)
			return
	cells[e[0]] = _new_tower(st)


func _find_ab(k: String) -> int:
	for i in range(members.size()):
		if String(members[i].ab) == k:
			return i
	return -1


func _find_key(k: String) -> int:
	var nk := norm(k)
	for i in range(members.size()):
		if String(members[i].key) == nk:
			return i
	return -1


func _demo_fill(k: String) -> void:
	for nd in HIDDEN[k].need:
		if nd.has("all"):
			for p in nd.all:
				_demo_put(String(p), int(nd.s))
		elif nd.has("jk"):
			var e := _empty_cells()
			if not e.is_empty():
				cells[e[0]] = _new_joker(2)
		else:
			_demo_put(String(nd.p), int(nd.s))


func norm(s: String) -> String:
	return s.replace(" ", "").to_lower()


func _load_members() -> void:
	var f := FileAccess.open("res://data/members.json", FileAccess.READ)
	var arr = JSON.parse_string(f.get_as_text())
	var blank: Array = []
	for i in range(arr.size()):
		var m: Dictionary = arr[i]
		var key := norm(String(m.get("key", m.n)))   # 닉변한 특수 캐릭터는 옛 이름 키로 그림·대사를 찾는다
		members.append({"n": m.n, "t": m.t, "s": int(m.s), "p": String(m.p), "key": key, "ab": "", "flex": false})
		if String(m.p) == "":
			blank.append(members.size() - 1)
	# 포지션이 비어 있는 사람은 같은 등급에서 가장 적은 포지션부터 채운다(이름순 · 날짜와 무관하게 고정)
	blank.sort_custom(func(a, b): return String(members[a].key) < String(members[b].key))
	for i in blank:
		members[i].p = _least_pos(int(members[i].s))
	# 그래도 비는 포지션은 같은 등급에서 가장 많은 포지션의 한 명이 「부포지션」으로 한 칸 더 맡는다
	# 2026-12-14 사장님 「kbj 만 포지션이 3개」 — 한 사람이 여러 칸에 나오는 게 어색해 9단계부터 끈다(빈 포지션은 그냥 빈다)
	for st in (range(1, ST_MAX + 1) if FLEX_FILL else []):
		for p in POS_KEYS:
			if _pos_count(st, p) > 0:
				continue
			var src := _flex_source(st)
			if src < 0:
				continue
			var c: Dictionary = (members[src] as Dictionary).duplicate()
			c.p = p
			c.flex = true
			c.key = String(c.key) + "#" + p
			members.append(c)
	for m in members:
		var p2: String = m.p
		var ab: String = POS_AB[p2][abs(hash(String(m.key) + "#ab")) % (POS_AB[p2] as Array).size()]
		if AB_PICK.has(m.key):
			ab = String(AB_PICK[m.key])
		var sp = SPECIAL.get(m.key)
		if sp != null:
			ab = sp.ab
		m.ab = ab
		m["tr"] = ""
		if sp == null:
			var hv: int = abs(hash(String(m.key) + "#trait"))
			if float(hv % 1000) / 1000.0 < TRAIT_CHANCE:
				m["tr"] = String(TRAIT_KEYS[(hv / 1000) % TRAIT_KEYS.size()])


# ── 💬 클랜원 개성 대사(2026-12-16 사장님 「대사도 한개말고 여러대사」) ──
#   data/dialogues.json — 125명 전부의 상황별 대사(소환·스킬·처치·MVP·웃음·잡담·위기·패배)와 한 줄 컨셉.
#   이름에서 공백을 뺀 소문자(norm)를 키로 쓴다 — members.json 과 같은 규칙.
var dlg := {}          # 키 → {"n": 이름, "c": 컨셉, "t": {태그: [대사…]}}
var dlg_last := {}     # 같은 대사가 연달아 나오지 않게 마지막으로 고른 번호
var dlg_n := 0         # 이번 판에 클랜원이 말한 횟수(자동 시험 확인용)

func _load_dialogues() -> void:
	dlg.clear()
	var f := FileAccess.open("res://data/dialogues.json", FileAccess.READ)
	if f == null:
		return
	var d = JSON.parse_string(f.get_as_text())
	if typeof(d) != TYPE_DICTIONARY:
		return
	var p = d.get("people", {})
	if typeof(p) == TYPE_DICTIONARY:
		dlg = p
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.td_dlg_count = %d" % dlg.size(), true)   # 점검용 — 웹에서 대사 데이터가 실렸는지 한 줄로 확인

func _dlg_of(key: String) -> Dictionary:
	var k := String(key).split("#")[0]      # 부포지션 키(이름#pos)는 원래 이름으로
	var p = dlg.get(k)
	return p if typeof(p) == TYPE_DICTIONARY else {}

func dlg_concept(key: String) -> String:
	return String(_dlg_of(key).get("c", ""))

func _dlg_line(key: String, tag: String) -> String:
	var p := _dlg_of(key)
	var t = p.get("t", {})
	if typeof(t) != TYPE_DICTIONARY:
		return ""
	var arr = t.get(tag)
	if typeof(arr) != TYPE_ARRAY or (arr as Array).is_empty():
		for alt in ["잡담", "소환", "스킬", "대사"]:      # 그 상황 대사가 없으면 가까운 것으로
			arr = t.get(alt)
			if typeof(arr) == TYPE_ARRAY and not (arr as Array).is_empty():
				break
	if typeof(arr) != TYPE_ARRAY or (arr as Array).is_empty():
		return ""
	var n: int = (arr as Array).size()
	var li: int = abs(rng.randi()) % n
	var lk := String(key).split("#")[0] + "|" + tag
	if n > 1 and int(dlg_last.get(lk, -1)) == li:
		li = (li + 1) % n
	dlg_last[lk] = li
	return String(arr[li])

# 그 칸의 클랜원이 말한다(조커·히든·빈 칸은 조용히 넘긴다). 말했으면 true
func _say_member(i: int, tag: String, force: bool = false) -> bool:
	var m := _member_of(i)
	if m.is_empty():
		return false
	if not force and float(cells[i].get("dbub", 0.0)) > 0.0:
		return false
	var s := _dlg_line(String(m.key), tag)
	if s == "":
		return false
	_bubble(i, s, force)
	cells[i]["dbub"] = DLG_CD
	dlg_n += 1
	return true

func _member_of(i: int) -> Dictionary:
	if i < 0 or i >= cells.size():
		return {}
	var t = cells[i]
	if t == null or t.get("jk", false) or is_hidden(t) or int(t.m) < 0 or int(t.m) >= members.size():
		return {}
	return members[t.m]

# 지금 보드에서 말할 수 있는 아무 타워 하나(가장 센 타워 쪽) — 웨이브·패배 알림용
func _any_tower_cell(top: bool = false) -> int:
	var best := -1
	for i in range(cells.size()):
		if _member_of(i).is_empty():
			continue
		if not top:
			return i
		if best < 0 or int(cells[i].s) > int(cells[best].s):
			best = i
	return best

func _pos_count(st: int, p: String) -> int:
	var n := 0
	for m in members:
		if int(m.s) == st and String(m.p) == p:
			n += 1
	return n


func _least_pos(st: int) -> String:
	var best := ""
	var bn := 1 << 30
	for p in POS_KEYS:
		var n := _pos_count(st, p)
		if n < bn:
			bn = n
			best = p
	return best


# 부포지션을 맡을 사람 — 같은 등급에서 가장 많은 포지션의, 아직 부포지션이 없는 일반 클랜원(이름순 첫 사람)
func _flex_source(st: int) -> int:
	var bp := ""
	var bn := 0
	for p in POS_KEYS:
		var n := _pos_count(st, p)
		if n > bn:
			bn = n
			bp = p
	var best := -1
	for i in range(members.size()):
		var m: Dictionary = members[i]
		if int(m.s) != st or String(m.p) != bp or bool(m.flex) or SPECIAL.has(m.key):
			continue
		var used := false
		for o in members:
			if bool(o.flex) and String(o.n) == String(m.n):
				used = true
				break
		if used:
			continue
		if best < 0 or String(m.key) < String(members[best].key):
			best = i
	if best < 0:
		for i in range(members.size()):
			if int(members[i].s) == st and not bool(members[i].flex):
				return i
	return best


# 한 판의 로스터(판마다 새 시드) — 등급마다 ROSTER_N 명. 고유 캐릭터 2명 + 다섯 포지션이 최소 1명씩 들어가게 보장한다.
func _build_roster(s: int) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = s
	for st in range(1, ST_MAX + 1):
		var sp: Array = []
		var ot: Array = []
		for i in range(members.size()):
			if members[i].s != st:
				continue
			if SPECIAL.has(members[i].key):
				sp.append(i)
			else:
				ot.append(i)
		_shuffle(sp, r)
		_shuffle(ot, r)
		var pick: Array = sp.slice(0, 2)
		for p in POS_KEYS:
			var have := false
			for i in pick:
				if members[i].p == p:
					have = true
					break
			if have:
				continue
			for i in ot + sp.slice(2):
				if members[i].p == p and not pick.has(i):
					pick.append(i)
					break
		for i in ot:
			if pick.size() >= ROSTER_N:
				break
			if not pick.has(i):
				pick.append(i)
		for i in sp.slice(2):
			if pick.size() >= ROSTER_N:
				break
			if not pick.has(i):
				pick.append(i)
		roster[st - 1] = pick


func _shuffle(a: Array, r: RandomNumberGenerator) -> void:
	for i in range(a.size() - 1, 0, -1):
		var j := r.randi_range(0, i)
		var t = a[i]
		a[i] = a[j]
		a[j] = t


# ── 난이도 곡선 — 50웨이브 완주 기준 ──
# 체력은 완만한 지수 곡선, 방어력은 후반으로 갈수록 쌓여 방깎·고티어가 필요해진다.
# 예전 50웨이브 판의 몇 웨이브에 해당하나 — 1 → 1, WAVES → WAVE_REF
func wp(w: int) -> float:
	return 1.0 + float(max(w, 1) - 1) * (WAVE_REF - 1.0) / float(WAVES - 1)


func wave_hp(w: int) -> float:
	# 첫 관문 보스(10웨이브) 전에 판이 끝나지 않게 1웨이브 1.5배 → 10웨이브부터 2배
	var hx: float = lerpf(1.5, HP_X, clampf(float(max(w, 1) - 1) / 9.0, 0.0, 1.0))
	return HP0 * hx * pow(HPG, wp(w) - 1.0) * float(DIFF[diff].hp) * map_hp * econ_hp(w)


func wave_armor(w: int) -> float:
	return clamp(ARMOR0 + ARMOR_PER * (wp(w) - 1.0), 0.0, ARMOR_MAX)


# 적 기동 — 후반에도 너무 빨라지지 않게 완만하게
func wave_spd(w: int) -> float:
	return (ESPD + min(wp(w) * 1.1, 46.0)) * float(DIFF[diff].sp)


# 처치 금화(소수) — 웨이브가 두 배라 GOLD_STRETCH 만큼만. 소수는 gold_acc 에 모았다가 1G 씩 준다
func wave_kill_gold(w: int) -> float:
	return float(KILL_GOLD + int(wp(w) * KILL_GOLD_W)) * float(DIFF[diff].gold) * econ_mul(w)


func wave_gold(w: int) -> int:
	return int(round(float(WAVE_GOLD + int(wp(w) * WAVE_GOLD_W)) * float(DIFF[diff].gold) * GOLD_STRETCH * econ_mul(w)))


func is_gate(w: int) -> bool:
	return w > 0 and w % GATE_EVERY == 0


func boss_mul(w: int) -> float:
	var x := wp(w)
	var t: Array = BOSS_MUL_REF
	var m: float = float(t[0][1])
	if x >= float(t[t.size() - 1][0]):
		m = float(t[t.size() - 1][1])
	else:
		for i in range(t.size() - 1):
			if x >= float(t[i][0]) and x <= float(t[i + 1][0]):
				m = lerp(float(t[i][1]), float(t[i + 1][1]), (x - float(t[i][0])) / (float(t[i + 1][0]) - float(t[i][0])))
				break
	if is_gate(w):
		m *= lerp(GATE_MUL0, GATE_MUL1, clamp(float(w - GATE_EVERY) / float(WAVES - GATE_EVERY), 0.0, 1.0))
	return m


func _add_gold_f(g: float) -> void:
	gold_acc += g
	var n := int(floor(gold_acc))
	if n > 0:
		gold += n
		gold_acc -= float(n)


func gate_alive() -> bool:
	var b = _enemy(boss_id) if boss_id >= 0 else null
	return b != null and bool(b.get("gate", false))


# 지도 만들기 — 날짜마다 좌우 뒤집기. 길 두 갈래 · 늪·협곡 구간 · 고지대·바위·숲 · 설치 칸
# 격자(열 c, 행 r) → 월드 좌표. 세로 지도는 행이 아래로, 가로 지도는 행이 오른쪽으로 간다(열·행을 맞바꿈)
func _gp(c: float, r: float) -> Vector2:
	var cc: float = float(PAD_COLS - 1) - c if mirror else c
	if wmap:
		return Vector2(4.0 + CW * r + CW * 0.5, CH * cc + CH * 0.5)
	return Vector2(4.0 + CW * cc + CW * 0.5, CH * r + CH * 0.5)


# 칸 중심(g = 이미 뒤집힌 실제 열, 행)
func _cell_c(g: Vector2i) -> Vector2:
	if wmap:
		return Vector2(4.0 + CW * g.y + CW * 0.5, CH * g.x + CH * 0.5)
	return Vector2(4.0 + CW * g.x + CW * 0.5, CH * g.y + CH * 0.5)


func world_w() -> float:
	return 8.0 + CW * PAD_ROWS if wmap else WORLD_W


func world_h() -> float:
	return CH * PAD_COLS if wmap else WORLD_H


func _want_wide() -> bool:
	if force_wide >= 0:
		return force_wide == 1
	if DisplayServer.get_name() == "headless":
		return false
	var vs := get_viewport_rect().size
	return vs.x >= vs.y * 1.15 and vs.x - W >= 640.0


func _gcol(c: int) -> int:
	return PAD_COLS - 1 - c if mirror else c


func _wp(a: Array) -> Vector2:
	return _gp(float(a[0]), float(a[1]))


func _build_path(s: int) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = s + 77
	mirror = r.randf() < 0.5
	# 설치 칸·바위·숲은 늘 세로 기준으로 정한다 — 가로/세로를 바꿔도 칸 목록(번호)이 같아서 판을 이어 갈 수 있다
	var keep := wmap
	wmap = false
	_make_lanes()
	_build_spots()
	wmap = keep
	if wmap:
		_make_lanes()
	rocks = []
	trees = []
	for g in rock_g:
		rocks.append(_cell_c(g))
	for g in tree_g:
		trees.append(_cell_c(g))
	_calc_chokes()


func _make_lanes() -> void:
	lanes = []
	for k in range(2):
		var wps: Array = LANE_IN.duplicate()
		var mid: Array = LANE_W if k == 0 else LANE_E
		for j in range(1, mid.size()):
			wps.append(mid[j])
		for j in range(1, LANE_S.size()):
			wps.append(LANE_S[j])
		var lp := PackedVector2Array()
		for w in wps:
			lp.append(_wp(w))
		var sl := PackedFloat32Array()
		var tot := 0.0
		var cum: Array = [0.0]
		for i in range(lp.size() - 1):
			var l := lp[i].distance_to(lp[i + 1])
			sl.append(l)
			tot += l
			cum.append(tot)
		var zs: Array = []
		var za: Array = SWAMP_AT if k == 0 else CANYON_AT
		var i0 := -1
		var i1 := -1
		for j in range(wps.size()):
			if float(wps[j][0]) == float(za[0][0]) and float(wps[j][1]) == float(za[0][1]) and i0 < 0:
				i0 = j
			if float(wps[j][0]) == float(za[1][0]) and float(wps[j][1]) == float(za[1][1]):
				i1 = j
		if i0 >= 0 and i1 > i0:
			zs.append([float(cum[i0]), float(cum[i1]), "swamp" if k == 0 else "canyon"])
		lanes.append({"pts": lp, "seg": sl, "len": tot, "zones": zs})
	pts = lanes[0].pts
	seg_len = lanes[0].seg
	path_len = lanes[0].len


# 화면 방향이 바뀌면(창 크기·폰 회전) 지도를 다시 눕히거나 세운다 — 칸·타워는 그대로, 적은 같은 비율 지점으로
func _set_orient(w: bool) -> void:
	if w == wmap:
		return
	var old: Array = []
	for L in lanes:
		old.append(float(L.len))
	wmap = w
	_build_path(map_seed)
	for e in enemies:
		var k := int(e.get("ln", 0))
		e.d = float(e.d) * float(lanes[k].len) / max(float(old[k]), 1.0)
	shots.clear()
	zones.clear()
	allies.clear()
	tosses.clear()
	rings.clear()
	sparks.clear()
	muzzles.clear()
	beams.clear()
	bubbles.clear()
	var keepf: Array = []
	for f in floats:
		if f.get("ui", false):
			keepf.append(f)
	floats = keepf
	drag_from = -1
	panning = false
	scroll_drag = false
	cam_over = false
	cam_s = 1.0
	cam_x = 0.0
	cam_y = cam_max_y()
	_fit_cam()


func _lane_samples(step: float) -> Array:
	var out: Array = []
	for k in range(lanes.size()):
		var q := 0.0
		while q < float(lanes[k].len):
			out.append(lane_pos(k, q))
			q += step
	return out


# 설치 칸 — 길과 겹치지 않는 격자 칸. 길이 거의 닿지 않는 칸은 숲(장식)
func _build_spots() -> void:
	spot_g = []
	spot_hill = []
	spot_at = {}
	rock_g = []
	tree_g = []
	var sm := _lane_samples(6.0)
	var rk := {}
	for g in ROCK:
		rk[Vector2i(_gcol(int(g[0])), int(g[1]))] = true
	var hl := {}
	for g in HILL:
		hl[Vector2i(_gcol(int(g[0])), int(g[1]))] = true
	for rr in range(PAD_ROWS):
		for cc in range(PAD_COLS):
			var g := Vector2i(cc, rr)
			var c := _cell_c(g)
			if rk.has(g):
				rock_g.append(g)
				continue
			var box := Rect2(c - Vector2(PAD_W, PAD_H) * 0.5, Vector2(PAD_W, PAD_H)).grow(30.0)
			var bad := false
			var cov := 0.0
			for p in sm:
				if box.has_point(p):
					var rr2 := Rect2(c - Vector2(PAD_W, PAD_H) * 0.5, Vector2(PAD_W, PAD_H))
					var dx: float = max(max(rr2.position.x - p.x, 0.0), p.x - rr2.end.x)
					var dy: float = max(max(rr2.position.y - p.y, 0.0), p.y - rr2.end.y)
					if dx * dx + dy * dy < 900.0:
						bad = true
						break
				if p.distance_to(c) <= 250.0:
					cov += 6.0
			if bad:
				continue
			if cov < SPOT_MIN_COV and not hl.has(g):
				tree_g.append(g)
				continue
			spot_at[g] = spot_g.size()
			spot_g.append(g)
			spot_hill.append(hl.has(g))


func n_cells() -> int:
	return spot_g.size()


# 요충지 — 사거리 안을 길(두 갈래 합)이 가장 많이 지나가는 칸. 여기에 둔화·방깎·공버프를 몰아야 후반이 뚫린다.
func _calc_chokes() -> void:
	choke_n = {}
	var arr: Array = []
	var sm := _lane_samples(12.0)
	for i in range(n_cells()):
		var c := cell_rect(i).get_center()
		var n := 0.0
		for p in sm:
			if p.distance_to(c) <= 250.0:
				n += 12.0
		choke_n[i] = n
		arr.append([n, i])
	arr.sort_custom(func(a, b): return float(a[0]) > float(b[0]))
	choke_cells = []
	for k in range(min(5, arr.size())):
		if float(arr[k][0]) >= 900.0:
			choke_cells.append(int(arr[k][1]))


func lane_pos(k: int, d: float) -> Vector2:
	var L: Dictionary = lanes[k]
	var lp: PackedVector2Array = L.pts
	var sl: PackedFloat32Array = L.seg
	if d <= 0.0:
		return lp[0]
	var acc := 0.0
	for i in range(sl.size()):
		if d <= acc + sl[i]:
			return lp[i].lerp(lp[i + 1], (d - acc) / max(sl[i], 0.001))
		acc += sl[i]
	return lp[lp.size() - 1]


func path_pos(d: float) -> Vector2:
	return lane_pos(0, d)


# 적 위치 — 자기 길 기준
func epos(e) -> Vector2:
	return lane_pos(int(e.get("ln", 0)), float(e.d))


func elen(e) -> float:
	return float(lanes[int(e.get("ln", 0))].len)


# 적이 서 있는 길 위 지형("" · swamp · canyon)
# 칸 i의 사거리가 늪(k=0)/협곡(k=1) 구간에 닿는지
func _covers_zone(i: int, za: Array) -> bool:
	var k := 0 if za == SWAMP_AT else 1
	var L: Dictionary = lanes[k]
	if L.zones.is_empty():
		return false
	var c := cell_rect(i).get_center()
	var rg := tower_rng(i)
	var q: float = float(L.zones[0][0])
	while q <= float(L.zones[0][1]):
		if lane_pos(k, q).distance_to(c) <= rg:
			return true
		q += 20.0
	return false


func _is_aoe(t) -> bool:
	return t != null and AOE_K.has(String(t_ab(t).get("k", "")))


func ezone(e) -> String:
	var L: Dictionary = lanes[int(e.get("ln", 0))]
	for z in L.zones:
		if float(e.d) >= float(z[0]) and float(e.d) <= float(z[1]):
			return String(z[2])
	return ""


func _bkey(k: String, d: int) -> String:
	return k if d == 0 else "%s%d" % [k, d]   # 쉬움은 예전 키 그대로 — 이전 기록 유지


func _load_best() -> void:
	var cf := ConfigFile.new()
	if cf.load(SAVE_PATH) == OK:
		best_day = cf.get_value("b", "day", "")
		tut_done = bool(cf.get_value("b", "tut", false))
		if not autoplay:
			auto_merge = bool(cf.get_value("b", "auto", false))
			auto_ecall = bool(cf.get_value("b", "auto_ecall", false))
		vol_bgm = clampf(float(cf.get_value("b", "vbgm", 0.8)), 0.0, 1.0)
		vol_sfx = clampf(float(cf.get_value("b", "vsfx", 0.8)), 0.0, 1.0)
		muted = bool(cf.get_value("b", "mute", false))
		_apply_vol()
		if not autoplay:
			diff = clampi(int(cf.get_value("b", "diff", 0)), 0, DIFF.size() - 1)
		for d in range(DIFF.size()):
			best_d[d] = int(cf.get_value("b", _bkey("all", d), 0))
			today_d[d] = int(cf.get_value("b", _bkey("today", d), 0)) if best_day == seed_day else 0
			clr_d[d] = bool(cf.get_value("b", _bkey("clr", d), false))
			# 100웨이브 이전 저장(wv 없음): 20웨이브판 클리어 21 · 50웨이브판 클리어 51 을 깬 것으로 옮긴다
			if int(cf.get_value("b", "wv", 0)) < WAVES and (best_d[d] == 21 or best_d[d] == 51):
				clr_d[d] = true
	while diff > 0 and not _unlocked(diff):
		diff -= 1
	_sync_best()


func _sync_best() -> void:
	best_wave = best_d[diff]
	best_today = today_d[diff]


func _save_best() -> void:
	var w := wave if not won else WAVES + 1
	var was := _unlocked(diff + 1) if diff + 1 < DIFF.size() else true
	best_d[diff] = max(int(best_d[diff]), w)
	if won:
		clr_d[diff] = true
	unlock_msg = ""
	if not was and _unlocked(diff + 1):
		unlock_msg = "%s 해금" % DIFF[diff + 1].nm
	today_d[diff] = max(int(today_d[diff]), w)
	_sync_best()
	_save_cfg()


func _save_cfg() -> void:
	if autoplay:
		return
	var cf := ConfigFile.new()
	cf.load(SAVE_PATH)
	cf.set_value("b", "day", seed_day)
	for d in range(DIFF.size()):
		cf.set_value("b", _bkey("all", d), best_d[d])
		cf.set_value("b", _bkey("today", d), today_d[d])
		cf.set_value("b", _bkey("clr", d), clr_d[d])
	cf.set_value("b", "wv", WAVES)
	cf.set_value("b", "tut", tut_done)
	cf.set_value("b", "auto", auto_merge)
	cf.set_value("b", "auto_ecall", auto_ecall)
	cf.set_value("b", "vbgm", vol_bgm)
	cf.set_value("b", "vsfx", vol_sfx)
	cf.set_value("b", "mute", muted)
	cf.set_value("b", "diff", diff)
	cf.save(SAVE_PATH)


func _load_run_info() -> void:
	run_wave = 0
	var cf := ConfigFile.new()
	if cf.load(RUN_PATH) != OK:
		return
	if String(cf.get_value("r", "day", "")) != seed_day:
		_clear_run()
		return
	var d = cf.get_value("r", "data", null)
	if typeof(d) == TYPE_DICTIONARY:
		run_wave = int(d.get("wave", 0))
		run_diff = clampi(int(d.get("diff", 0)), 0, DIFF.size() - 1)


func _autosave() -> void:
	if autoplay or state != "play" or net_on:
		return      # 온라인 대결은 방 시드로만 이어지므로 중간 저장을 남기지 않는다
	var d := {}
	for k in RUN_KEYS:
		d[k] = get(k)
	d["rng"] = rng.state
	d["grng"] = grng.state
	d["crng"] = card_rng.state
	d["gseed"] = game_seed
	var cf := ConfigFile.new()
	cf.set_value("r", "day", seed_day)
	cf.set_value("r", "data", d)
	cf.save(RUN_PATH)
	run_wave = wave


func _clear_run() -> void:
	run_wave = 0
	if autoplay:
		return
	var cf := ConfigFile.new()
	cf.set_value("r", "day", "")
	cf.save(RUN_PATH)


func _continue() -> bool:
	var cf := ConfigFile.new()
	if cf.load(RUN_PATH) != OK or String(cf.get_value("r", "day", "")) != seed_day:
		return false
	var d = cf.get_value("r", "data", null)
	if typeof(d) != TYPE_DICTIONARY:
		return false
	diff = clampi(int(d.get("diff", 0)), 0, DIFF.size() - 1)
	_sync_best()
	_start()
	for k in RUN_KEYS:
		if d.has(k):
			set(k, d[k])
	game_seed = int(d.get("gseed", map_seed))   # 예전 저장(날짜 명단)은 날짜 시드로
	_build_roster(game_seed)
	rng.state = int(d.get("rng", rng.state))
	grng.state = int(d.get("grng", grng.state))
	card_rng.state = int(d.get("crng", card_rng.state))
	tg_sig = -1
	# 2026-12-15 강화 상한 30 → 20 — 예전 판의 강화 단계는 새 상한까지만
	for p in POS_KEYS:
		up_atk[p] = mini(int(up_atk.get(p, 0)), UP_MAX)
		up_spd[p] = mini(int(up_spd.get(p, 0)), UP_MAX)
	if not _spd_ok():
		speed_x = 1
	tut = -1
	paused = true   # 이어할 때는 멈춘 채로 시작 — 아무 곳이나 누르면 계속
	_recalc_syn()
	_recalc_recipes()
	return true


func _notification(what: int) -> void:
	# 휴대폰에서 다른 앱으로 가거나 탭을 닫으려 할 때 — 멈추고 저장
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST:
		if state == "play" and not autoplay and not net_on:   # 온라인은 혼자 멈추지 않는다 — 방 전원 정지(pause)로만
			paused = true
			_autosave()


func _tut_next(step: int) -> void:
	if tut != step:
		return
	tut += 1
	if tut >= TUT_TXT.size():
		_tut_finish()


func _tut_finish() -> void:
	tut = -1
	tut_done = true
	var cf := ConfigFile.new()
	cf.load(SAVE_PATH)
	cf.set_value("b", "tut", true)
	cf.save(SAVE_PATH)


# ── 판 흐름 ──
func _start() -> void:
	if watch_on:
		_watch_leave()
	_net_read()
	if net_on:
		# 방이 정한 공통 시드 — 지도(미러·바위·숲)와 로스터가 모두 이 시드에서 나와야 서로 같은 판이 된다
		fixed_seed = true
		if net_seed > 0:
			map_seed = net_seed
			if net_diff >= 0 and net_diff < DIFF.size():
				# 2026-12-16 사장님 「방장이 신 난이도로 정했는데 참가자는 해금이 안 돼 있어 어려움으로 시작」
				# 온라인 대결은 방장이 정한 난이도를 해금 조건과 무관하게 그대로 따른다(해금은 솔로에서만).
				diff = net_diff
			_build_path(map_seed)
			_fit_cam()
		_clear_run()
		net_alive = true
		net_sync_t = 0.0
	else:
		net_room = ""
	if fixed_seed:
		game_seed = map_seed
	else:
		game_seed = int(Time.get_unix_time_from_system() * 1000.0) ^ Time.get_ticks_usec() ^ (randi() << 20)
	rng.seed = game_seed
	grng.seed = game_seed + 606
	card_rng.seed = game_seed + 909
	_build_roster(game_seed)
	state = "play"
	rb = {}
	tags_on = {}
	combo_seen = {}
	staff3_done = false
	lg_gamble = []
	cutins = []
	tg_sig = -1
	tg = []
	tg_kgold = 0
	tg_staff3 = false
	pick_more = 0
	reward_t = 0.0
	wave = 0
	wave_t = 3.0
	spawn_left = 0
	gold = START_GOLD
	lives = int(DIFF[diff].lives)
	summons = 0
	kills = 0
	t_play = 0.0
	won = false
	boss_id = -1
	lose_why = ""
	free_up = 0
	free_sum = 0
	ecall_n = 0
	ecall_gold = 0
	lg_rw = []
	lg_leak = {}
	lg_sell = []
	lg_sell.resize(ST_HID)
	lg_sell.fill(0)
	lg_up = 0
	for p in POS_KEYS:
		up_atk[p] = 0
		up_spd[p] = 0
	cells = []
	cells.resize(n_cells())
	enemies.clear()
	spawn_n = 0
	shots.clear()
	zones.clear()
	allies.clear()
	tosses.clear()
	rings.clear()
	floats.clear()
	bubbles.clear()
	sparks.clear()
	muzzles.clear()
	beams.clear()
	banner = {"t": 0.0, "nm": "", "img": "", "w": 0}
	sel_cell = -1
	drag_from = -1
	cam_over = false
	cam_s = 1.0
	cam_x = 0.0
	cam_y = cam_max_y()   # 우리 진영 쪽에서 시작
	_fit_cam()
	panning = false
	scroll_drag = false
	syn_open = false
	rec_open = false
	mis_open = false
	paused = false
	sell_arm = -1
	tut = 0 if not (tut_done or autoplay) else -1
	_reset_missions()
	_roll_buffs()
	_recalc_syn()
	_recalc_recipes()


# 🏆 순위 기록 — 웹에서만. 첫 화면(keyart.js)의 td_submit 이 디스코드 로그인 토큰을 붙여 봇 서버(/td/run)로 보낸다
func _submit_rank() -> void:
	if autoplay or not OS.has_feature("web"):
		return
	var d := {"diff": diff, "wave": wave if not won else WAVES, "won": won, "kills": kills, "summons": summons,
		"t": int(t_play), "top": _top_stage()}
	JavaScriptBridge.eval("window.td_submit && window.td_submit(%s)" % JSON.stringify(JSON.stringify(d)), true)


# 📊 밸런스 로그 한 판 — 밸런스에 필요한 것만(누가 했는지는 웹이 디스코드 id 만 붙인다)
func _log_data() -> Dictionary:
	var tw: Array = []
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		var nm := ""
		var kind := "m"
		if is_hidden(t):
			nm = String(HIDDEN[t.hd].nm)
			kind = "h"
		elif t.get("jk", false):
			nm = "조커"
			kind = "j"
		else:
			nm = String(members[t.m].n)
		# [이름, 단계, 포지션, 능력, 이번 판 누적 피해, 종류(m 클랜원·j 조커·h 히든), 칸, 성장 처치]
		tw.append([nm, int(t.s), tower_pos(t), String(t_ab(t).get("nm", "")), int(float(t.get("dsum", 0.0))), kind, i, int(t.get("gk", 0))])
	var up := {}
	var syn := {}
	for p in POS_KEYS:
		up[p] = [int(up_atk[p]), int(up_spd[p])]
		syn[p] = int(syn_n.get(p, 0))
	return {"v": LOG_VER, "diff": diff, "wave": wave if not won else WAVES, "won": won, "why": lose_why, "t": int(t_play),
		"kills": kills, "summons": summons, "lives": lives, "gold": gold, "up": up, "upn": lg_up, "sell": lg_sell,
		"rw": lg_rw, "leak": lg_leak, "syn": syn, "full": syn_full, "hid": crafted.keys(), "mis": _mis_done_n(),
		"ecall": ecall_n, "merges": merges_n, "tw": tw, "wide": wmap,
		"tags": {"on": tags_on.keys(), "combos": combo_seen.keys()}, "gamble": lg_gamble}


func _submit_log() -> void:
	if autoplay:
		if log_print:
			print("LOG ", JSON.stringify(_log_data()))
		return
	if not OS.has_feature("web"):
		return
	JavaScriptBridge.eval("window.td_log && window.td_log(%s)" % JSON.stringify(JSON.stringify(_log_data())), true)


# ⏩ 2·3배속 — 디스코드 맛동산 상점 「배속 해금」을 산 사람만(2026-12-14 사장님 지시). 기본은 1배속.
#   웹: 첫 화면(keyart.js)이 봇 /td/me 의 spd 를 window.td_spd 에 넣는다. 웹이 아닌 곳(편집기·자동 시험)은 막지 않는다.
func _spd_ok() -> bool:
	if autoplay or not OS.has_feature("web"):
		return true
	if net_on:
		return true      # 온라인 대결의 배속은 방이 정한다(권한자 1명이 고르면 방 전원 같은 배속)
	return bool(JavaScriptBridge.eval("!!window.td_spd", true))


# ── 🌐 온라인 생존 대결 ──
#   keyart.js 로비가 방을 만들고/참가해 window.td_room 을 둔다 → 이 게임이 시드·배속·난이도를 받아 시작한다.
#   진행 중에는 window.td_room_stat 으로 내 상태를 넘기고(keyart.js 가 봇 /td/room/sync 로 올린다), 화면 위 패널에
#   상대방 남은 목숨·웨이브·처치와 최후 생존 우승이 뜬다. 방·상태는 봇 메모리에만 있고 누가 했는지는 남기지 않는다.
func _net_cfg() -> Dictionary:
	if not OS.has_feature("web"):
		return {}
	var js = JavaScriptBridge.eval("JSON.stringify(window.td_room || null)", true)
	if typeof(js) != TYPE_STRING or String(js) == "" or String(js) == "null":
		return {}
	var d = JSON.parse_string(String(js))
	return d if typeof(d) == TYPE_DICTIONARY else {}

func _net_read() -> void:
	var d := _net_cfg()
	if d.is_empty():
		net_on = false
		return
	net_on = true
	net_room = String(d.get("room_id", ""))
	net_uid = String(d.get("uid", ""))
	net_who = String(d.get("who", ""))
	net_seed = int(d.get("seed", 0))
	var sp := float(d.get("speed", 1.0))
	net_spd = sp if sp > 0.0 else 1.0
	net_diff = int(d.get("diff", -1))
	net_alive = true
	net_sync_t = 0.0
	net_paused = false
	net_paused_by = ""
	net_paused_by_uid = ""
	net_lost = false
	net_ctl_t = 0.0
	watch_t = 0.0

# 관전용 경량 보드 스냅샷 — 타워 배치·유닛/성급·적 진행·웨이브·목숨·골드를 작은 배열로. 봇 /td/room/sync 가 방 참가자 전원에게 나눠 준다.
# 점검용 — 화면에는 안 쓰고 시험에서만 읽는다: window.td_dbg (일시정지·배속·관전·자동조기호출 상태)
func _dbg_push() -> void:
	if not OS.has_feature("web"):
		return
	var d := {"paused": paused, "speed": speed_x, "net_spd": net_spd, "net_on": net_on, "net_paused": net_paused,
		"net_paused_by": net_paused_by, "net_lost": net_lost, "state": state, "wave": wave, "lives": lives, "gold": gold,
		"kills": kills, "diff": diff, "diff_nm": String(DIFF[diff].nm) if diff >= 0 and diff < DIFF.size() else "",
		"towers": _tower_n(), "enemies": enemies.size(), "watch": watch_on, "watch_uid": watch_uid,
		"watch_who": watch_who, "watch_snap": watch_snap.get("w", -1) if not watch_snap.is_empty() else -1,
		"ecall_auto": auto_ecall, "ecall_n": ecall_n, "ecall_gold": ecall_gold}
	JavaScriptBridge.eval("window.td_dbg = %s" % JSON.stringify(d), true)


func _snap_data() -> Dictionary:
	var ts: Array = []
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		ts.append([i, int(t.get("m", -1)), int(t.get("s", 1)), String(t.get("hd", "")), 1 if t.get("jk", false) else 0,
			int(t.get("tm", 0)), 1 if t.get("lk", false) else 0, int(t.get("mode", 0))])
	var es: Array = []
	for e in enemies:
		if es.size() >= 60:
			break
		var hp_pct := clampi(int(round(100.0 * float(e.hp) / max(float(e.mhp), 1.0))), 0, 100)
		var fl := (1 if bool(e.get("gate", false)) else 0) | (2 if bool(e.get("enr", false)) else 0) | (4 if float(e.get("shield", 0.0)) > 0.0 else 0) | (8 if float(e.get("dash", 0.0)) > 0.0 else 0)
		es.append([int(round(float(e.d))), int(e.get("ln", 0)) % 2, int(round(float(e.r))), 1 if bool(e.boss) else 0, int(e.w), hp_pct, fl])
	var sts := "play"
	if state == "over":
		sts = "win" if won else "lose"
	elif state == "reward" or state == "pick":
		sts = String(state)
	return {"v": 1, "st": sts, "w": wave, "wt": snappedf(wave_t, 0.1), "sl": spawn_left, "g": int(round(gold)), "l": lives, "k": kills, "d": diff, "ts": ts, "es": es}

func _net_push() -> void:
	if not net_on or net_lost or not OS.has_feature("web"):
		return
	var d := {"room_id": net_room, "uid": net_uid, "wave": wave, "lives": lives, "kills": kills, "alive": net_alive, "snap": _snap_data()}
	JavaScriptBridge.eval("window.td_room_stat && window.td_room_stat(%s)" % JSON.stringify(JSON.stringify(d)), true)

# 방 전원 일시정지/재개 요청 — keyart.js 가 봇 /td/room/pause 를 부르고 window.td_room_ctl 을 갱신한다
func _net_room_req(want: bool) -> void:
	if not net_on or net_lost or not OS.has_feature("web"):
		return
	JavaScriptBridge.eval("window.td_room_pause && window.td_room_pause(%s)" % ("true" if want else "false"), true)

# 연결 끊김 확인 — keyart.js 가 404(방 사라짐)나 연속 실패로 끊기면 window.td_room_lost 를 세운다
func _net_read_lost() -> void:
	if net_lost or not OS.has_feature("web"):
		return
	var js = JavaScriptBridge.eval("JSON.stringify(window.td_room_lost || null)", true)
	if typeof(js) == TYPE_STRING and String(js) != "" and String(js) != "null":
		_on_net_lost()

func _on_net_lost() -> void:
	net_lost = true
	paused = true
	net_paused = false
	net_paused_by = ""
	net_paused_by_uid = ""
	if watch_on:
		_watch_leave()
	queue_redraw()

func _net_read_ctl() -> void:
	if not net_on or net_lost or not OS.has_feature("web"):
		return
	var js = JavaScriptBridge.eval("JSON.stringify(window.td_room_ctl || null)", true)
	if typeof(js) != TYPE_STRING or String(js) == "" or String(js) == "null":
		return
	var c = JSON.parse_string(String(js))
	if typeof(c) != TYPE_DICTIONARY:
		return
	net_paused = bool(c.get("paused", false))
	var pb = c.get("paused_by")
	if typeof(pb) == TYPE_DICTIONARY:
		net_paused_by = String(pb.get("who", ""))
		net_paused_by_uid = String(pb.get("uid", ""))
	else:
		net_paused_by = ""
		net_paused_by_uid = ""
	if state == "play":
		if net_paused and not paused:
			spd_acc = 0.0
		paused = net_paused

# ── 👁 다른 참가자 화면 관전 ──
func _is_watch_view() -> bool:
	return net_on and watch_on and watch_uid != ""

func _watch_enter(uid: String, who: String) -> void:
	if not watch_on:
		watch_save_cam = [cam_over, cam_s, cam_x, cam_y]
		watch_save_cam_ok = true
	watch_on = true
	watch_uid = uid
	watch_who = who
	watch_snap = {}
	drag_from = -1
	dragging = false
	panning = false
	scroll_drag = false
	sel_cell = -1
	sell_arm = -1
	if not wmap:
		cam_over = true
		cam_s = VIEW_H / world_h()
		cam_x = 0.0
		cam_y = 0.0
	_sync_map_layer()

func _watch_leave() -> void:
	watch_on = false
	watch_uid = ""
	watch_who = ""
	watch_snap = {}
	if watch_save_cam_ok:
		cam_over = bool(watch_save_cam[0])
		cam_s = float(watch_save_cam[1])
		cam_x = float(watch_save_cam[2])
		cam_y = float(watch_save_cam[3])
		watch_save_cam_ok = false
		_cam_clamp()
		_sync_map_layer()

func _watch_back() -> void:
	_watch_leave()
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.td_watch_back && window.td_watch_back()", true)

func _net_read_watch() -> void:
	if not net_on or not OS.has_feature("web"):
		return
	var js = JavaScriptBridge.eval("JSON.stringify(window.td_watch || null)", true)
	var uid := ""
	var who := ""
	if typeof(js) == TYPE_STRING and String(js) != "" and String(js) != "null":
		var d = JSON.parse_string(String(js))
		if typeof(d) == TYPE_DICTIONARY:
			uid = String(d.get("uid", ""))
			who = String(d.get("who", ""))
	if uid == "":
		if watch_on:
			_watch_leave()
		return
	if not watch_on or watch_uid != uid:
		_watch_enter(uid, who)
	else:
		watch_who = who
	var js2 = JavaScriptBridge.eval("JSON.stringify(window.td_watch_snap || null)", true)
	if typeof(js2) == TYPE_STRING and String(js2) != "" and String(js2) != "null":
		var d2 = JSON.parse_string(String(js2))
		if typeof(d2) == TYPE_DICTIONARY and String(d2.get("uid", "")) == uid:
			var sn = d2.get("snap")
			if typeof(sn) == TYPE_DICTIONARY:
				watch_snap = sn

# 로비에서 「시작」을 눌러 자동으로 판을 여는 경우(keyart.js 가 window.td_room_go 를 1로) — 첫 화면에서 한 번만
func _net_auto() -> bool:
	if net_on or not OS.has_feature("web"):
		return false
	return bool(JavaScriptBridge.eval("!!window.td_room_go", true))

# 배속 표시 — 1 · 1.5 · 2 · 3
func _spd_txt(v: float) -> String:
	return str(int(round(v))) if abs(v - round(v)) < 0.01 else str(snappedf(v, 0.1))

func _net_quit() -> void:
	if net_on and OS.has_feature("web"):
		JavaScriptBridge.eval("window.td_room_leave && window.td_room_leave()", true)
	if watch_on:
		_watch_leave()
	net_on = false
	net_room = ""
	net_uid = ""
	net_who = ""
	net_alive = true
	net_paused = false
	net_paused_by = ""
	net_paused_by_uid = ""
	net_lost = false


# 디스코드 로그인한 사람의 서버 클리어 기록(keyart.js 가 /td/me 의 clr 를 window.td_clr 에 둔다) — 다른 기기에서 깬 것도 연다
func _clr_sync() -> void:
	if autoplay or not OS.has_feature("web"):
		return
	var js = JavaScriptBridge.eval("JSON.stringify(window.td_clr || [])", true)
	if typeof(js) != TYPE_STRING or String(js) == clr_poll:
		return
	clr_poll = String(js)
	var arr = JSON.parse_string(clr_poll)
	if typeof(arr) != TYPE_ARRAY:
		return
	var ch := false
	for d in range(min(arr.size(), clr_d.size())):
		if arr[d] == true and not clr_d[d]:
			clr_d[d] = true
			ch = true
	if ch:
		_save_cfg()


func _open_rank() -> void:
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.tdShowCover && window.tdShowCover()", true)


func _over(w: bool, why: String = "") -> void:
	won = w
	lose_why = why
	state = "over"
	if net_on:
		net_alive = w      # 이겼으면 살아 있는 채로(방은 남이 다 죽어야 끝난다), 졌으면 탈락으로 올린다
		_net_push()
		var ci := _any_tower_cell(true)
		if ci >= 0:
			_say_member(ci, "처치·MVP" if w else "위기·패배", true)
	_clear_run()
	_save_best()
	play_sfx("win" if w else "lose")
	_submit_rank()
	_submit_log()
	if autoplay:
		var ups := ""
		for p in POS_KEYS:
			ups += "%s%d/%d " % [p, up_atk[p], up_spd[p]]
		print("RESULT wave=%d won=%s lives=%d kills=%d t=%d summons=%d top=%d gold=%d ups=%s why=%s ecall=%d(+%dG)" % [wave, w, lives, kills, int(t_play), summons, _top_stage(), gold, ups, why, ecall_n, ecall_gold])
		var sl := ""
		for p in POS_KEYS:
			sl += "%s%d " % [p, int(syn_n.get(p, 0))]
		var nj := 0
		var ng := 0
		for c in cells:
			if c != null and c.get("jk", false):
				nj += 1
			if c != null and c.get("grow", false):
				ng += 1
		print("SYN %s full=%s jokers=%d grow=%d buffs=%d" % [sl, syn_full, nj, ng, buffs.size()])
		print("STAT joker_sum=%d joker_merge=%d grow_kills=%d" % [st_joker, st_jmerge, st_growkill])
		print("DLG said=%d people=%d" % [dlg_n, dlg.size()])
		var rwa := 0
		for x in lg_rw:
			if (x as Array).size() >= 4 and bool(x[3]):
				rwa += 1
		print("TAGS on=%s combos=%s gamble=%s cards=%s rw=%d auto=%d" % [",".join(PackedStringArray(tags_on.keys())), ",".join(PackedStringArray(combo_seen.keys())),
			JSON.stringify(lg_gamble), JSON.stringify(rb), lg_rw.size(), rwa])
		print("HIDDEN n=%d merges=%d t5=%d mis=%d/%d" % [st_hidden, merges_n, st_t5, _mis_done_n(), mis.size()])
		if fast > 1:
			get_tree().quit()


func _mis_done_n() -> int:
	var n := 0
	for m in mis:
		if m.done:
			n += 1
	return n


func _tower_n() -> int:
	var n := 0
	for c in cells:
		if c != null:
			n += 1
	return n


func _top_stage() -> int:
	var b := 0
	for c in cells:
		if c != null:
			b = max(b, c.s)
	return b


# 현재 보드 초당 피해(표시·밸런스 검증용)
func board_dps() -> float:
	var d := 0.0
	for i in range(cells.size()):
		if cells[i] != null:
			d += tower_dmg(i) / max(tower_cd(i), 0.05)
	return d


func summon_cost() -> int:
	return 0 if free_sum > 0 else SUMMON_COST


func up_cost(kind: String, p: String) -> int:
	if free_up > 0:
		return 0
	if kind == "atk":
		return UP_ATK_COST[0] + UP_ATK_COST[1] * up_atk[p]
	return UP_SPD_COST[0] + UP_SPD_COST[1] * up_spd[p]


func cell_rect(i: int) -> Rect2:
	var c := _cell_c(spot_g[i])
	return Rect2(c - Vector2(PAD_W, PAD_H) * 0.5, Vector2(PAD_W, PAD_H))


# 화면 좌표 칸 사각형(정보 패널 위치 · UI용)
func cell_srect(i: int) -> Rect2:
	var r := cell_rect(i)
	return Rect2(w2s(r.position), r.size * cam_s)


# p는 화면 좌표
func cell_at(p: Vector2) -> int:
	if not map_r().has_point(p):
		return -1
	var wp := s2w(p)
	for i in range(n_cells()):
		if cell_rect(i).grow(PAD_GAP * 0.5).has_point(wp):
			return i
	return -1


# ── 카메라 ──
# 지도가 보이는 화면 영역(이 노드 좌표). 세로: 위 HUD 와 아래 버튼 사이 · 가로: 오른쪽 조작판 왼쪽 전부
func map_r() -> Rect2:
	if wmap:
		return Rect2(-position.x + 14.0, -position.y + 14.0, position.x - 24.0, vsz.y - 28.0)
	return Rect2(0, MAP_T, W, VIEW_H)


# 가로 지도에서 화면에 맞출 월드 범위 — 입구·진영 쪽으로 삐져나간 길까지
const WIDE_PAD := Vector2(46.0, 6.0)
func view_o() -> Vector2:
	if wmap:
		var mr := map_r()
		var cs := Vector2(world_w(), world_h()) + WIDE_PAD * 2.0
		return mr.position + (mr.size - cs * cam_s) * 0.5 + WIDE_PAD * cam_s
	return Vector2((W - world_w() * cam_s) * 0.5, MAP_T)


func _fit_cam() -> void:
	if not wmap:
		return
	var mr := map_r()
	var cs := Vector2(world_w(), world_h()) + WIDE_PAD * 2.0
	cam_s = max(0.2, min(mr.size.x / cs.x, mr.size.y / cs.y))
	cam_x = 0.0
	cam_y = 0.0
	cam_over = true


func w2s(p: Vector2) -> Vector2:
	return (p - Vector2(cam_x, cam_y)) * cam_s + view_o()


func s2w(p: Vector2) -> Vector2:
	return (p - view_o()) / cam_s + Vector2(cam_x, cam_y)


func cam_max_y() -> float:
	if wmap:
		return 0.0
	return max(0.0, world_h() - VIEW_H / cam_s)


func _cam_clamp() -> void:
	cam_y = clamp(cam_y, 0.0, cam_max_y())


func _set_zoom(over: bool) -> void:
	if wmap:
		return
	var mid_w := s2w(Vector2(W * 0.5, (MAP_T + MAP_B) * 0.5)).y
	cam_over = over
	cam_s = VIEW_H / world_h() if over else 1.0
	cam_x = 0.0
	cam_y = mid_w - (VIEW_H * 0.5) / cam_s
	_cam_clamp()


# 화면 안(지도 영역)에 보이는 월드 사각형
func view_rect() -> Rect2:
	var mr := map_r()
	return Rect2(s2w(mr.position), mr.size / cam_s)


func _new_tower(st: int, mi: int = -1) -> Dictionary:
	if mi < 0:
		var pool: Array = roster[st - 1]
		mi = pool[rng.randi() % pool.size()]
	return {"m": mi, "s": st, "cd": rng.randf_range(0.2, 0.8), "n": 0, "bub": 0.0, "cards": 0, "pop": 0.35, "mode": 0, "mt": 10.0,
		"grow": rng.randf() < GROW_CHANCE, "gk": 0, "tm": 0, "rec": 0.0, "rd": Vector2.ZERO}


func _new_joker(st: int) -> Dictionary:
	return {"m": -1, "jk": true, "s": st, "cd": rng.randf_range(0.2, 0.8), "n": 0, "bub": 0.0, "cards": 0, "pop": 0.35, "mode": 0, "mt": 10.0,
		"grow": rng.randf() < GROW_CHANCE, "gk": 0, "tm": 0, "rec": 0.0, "rd": Vector2.ZERO}


func _empty_cells() -> Array:
	var e: Array = []
	for i in range(cells.size()):
		if cells[i] == null:
			e.append(i)
	return e


func _summon() -> bool:
	if state != "play":
		return false
	var cost := summon_cost()
	if gold < cost:
		return false
	var empty := _empty_cells()
	if empty.is_empty():
		_float_ui(r_summon().get_center() + Vector2(0, -80), "칸 없음", BAD)
		return false
	gold -= cost
	if free_sum > 0:
		free_sum -= 1
	else:
		summons += 1
	var x := rng.randf()
	var st := 1
	if x > SUMMON_ODDS[0] + SUMMON_ODDS[1] + SUMMON_ODDS[2]:
		st = 4
	elif x > SUMMON_ODDS[0] + SUMMON_ODDS[1]:
		st = 3
	elif x > SUMMON_ODDS[0]:
		st = 2
	# 새 캐릭터는 길이 가장 많이 지나가는 빈칸에 선다 — 옮겨서 지형을 살리는 건 플레이어 몫
	var i: int = empty[0]
	for k in empty:
		if float(choke_n.get(k, 0.0)) > float(choke_n.get(i, 0.0)):
			i = k
	_reveal(i)
	if rng.randf() < JOKER_CHANCE:
		cells[i] = _new_joker(st)
		st_joker += 1
		play_sfx("summon")
		_float(cell_rect(i).get_center(), "조커!", POS["jk"].col)
		_recalc_recipes()
		return true
	cells[i] = _new_tower(st)
	_say_member(i, "소환")
	play_sfx("summon")
	_tut_next(0)
	if st > 1:
		_float(cell_rect(i).get_center(), "대박! %s" % STAGE_TAG[st - 1], STAGE_COL[st - 1])
	_recalc_recipes()
	return true


# 화면 밖 칸에 섰으면 어느 쪽인지 알려 준다
func _reveal(i: int) -> void:
	var c := cell_rect(i).get_center()
	var vr := view_rect()
	if c.y < vr.position.y + 20.0:
		_float_ui(Vector2(W * 0.5, MAP_T + 40.0), "▲ 위쪽 칸에 배치", Color(1, 1, 1, 0.9), 20)
	elif c.y > vr.end.y - 20.0:
		_float_ui(Vector2(W * 0.5, MAP_B - 40.0), "▼ 아래쪽 칸에 배치", Color(1, 1, 1, 0.9), 20)


func can_merge(a: int, b: int) -> bool:
	if a == b or a < 0 or b < 0:
		return false
	var ta = cells[a]
	var tb = cells[b]
	if ta == null or tb == null or ta.s != tb.s or ta.s >= ST_MAX:
		return false
	if ta.get("jk", false) or tb.get("jk", false):
		return true
	return ta.m == tb.m


# 자동조합 — 3上까지(AUTO_MAX_ST) 같은 사람 둘을 한 번에 한 쌍씩. 조커·히든·잠긴 타워(lk)는 손으로만.
# 남는 칸은 버프 바닥·고지대 쪽을 우선한다.
func _auto_merge_once() -> bool:
	for i in range(cells.size()):
		var ta = cells[i]
		if ta == null or i == drag_from or ta.get("jk", false) or ta.get("lk", false) or is_hidden(ta) or int(ta.s) > AUTO_MAX_ST:
			continue
		for j in range(i + 1, cells.size()):
			var tb = cells[j]
			if tb == null or j == drag_from or tb.get("jk", false) or tb.get("lk", false) or is_hidden(tb):
				continue
			if not can_merge(i, j):
				continue
			var keep := j
			var gone := i
			if (buff_at(i) != "" or spot_hill[i]) and not (buff_at(j) != "" or spot_hill[j]):
				keep = i
				gone = j
			if sel_cell == gone:
				sel_cell = -1
			_merge(gone, keep)
			cells[keep].pop = 0.35
			return true
	return false


func _merge(a: int, b: int) -> void:
	var ta = cells[a]
	var tb = cells[b]
	var st: int = mini(int(ta.s) + MERGE_STEP, ST_MAX)
	if (ta.get("jk", false) or tb.get("jk", false)) and not (ta.get("jk", false) and tb.get("jk", false)):
		st_jmerge += 1
	var grow: bool = ta.get("grow", false) or tb.get("grow", false)
	var gk: int = max(int(ta.gk), int(tb.gk))
	var tm0: int = int(ta.get("tm", 0))
	var base_mi := -1
	if ta.get("jk", false) and not tb.get("jk", false):
		base_mi = tb.m
	elif tb.get("jk", false) and not ta.get("jk", false):
		base_mi = ta.m
	var same_pos := ""
	if base_mi < 0 and not ta.get("jk", false) and int(ta.m) >= 0 and rng.randf() < MERGE_SAME_POS:
		same_pos = String(members[ta.m].p)
	cells[a] = null
	if ta.get("jk", false) and tb.get("jk", false):
		cells[b] = _new_joker(st)
		st_jmerge += 1
		rings.append({"p": cell_rect(b).get_center(), "r": 10.0, "max": 90.0, "t": 0.4, "c": POS["jk"].col})
		_float(cell_rect(b).get_center() + Vector2(0, -50), "조커 %s!" % STAGE_TAG[st - 1], POS["jk"].col)
	else:
		_promote(b, st, base_mi, same_pos)
	cells[b].grow = grow
	cells[b].gk = gk
	cells[b].tm = tm0
	play_sfx("merge")
	merges_n += 1
	_tut_next(1)
	_recalc_recipes()
	_check_missions()


func _promote(b: int, st: int, src_mi: int = -1, same_pos: String = "") -> void:
	var mi := -1
	if src_mi >= 0 or same_pos != "":
		# 조커 합성: 상대 타워의 포지션 계열로 다음 등급 · 같은 사람 합성: MERGE_SAME_POS 확률로 같은 포지션
		var want: String = members[src_mi].p if src_mi >= 0 else same_pos
		var cand: Array = []
		for x in roster[st - 1]:
			if members[x].p == want:
				cand.append(x)
		if cand.size() > 0:
			mi = cand[rng.randi() % cand.size()]
	cells[b] = _new_tower(st, mi)
	if st >= ST_MAX:
		st_t5 += 1
	rings.append({"p": cell_rect(b).get_center(), "r": 10.0, "max": 90.0, "t": 0.4, "c": STAGE_COL[st - 1]})
	if st >= 7:
		_float(cell_rect(b).get_center() + Vector2(0, -50), STAGE_TAG[st - 1] + "!", STAGE_COL[st - 1])
	var sp = SPECIAL.get(members[cells[b].m].key)
	if sp != null:
		_bubble(b, _sp_ln(sp), true)
	else:
		_say_member(b, "소환", true)


func _sell(i: int) -> void:
	var t = cells[i]
	if t == null:
		return
	gold += _sell_val(t.s)
	if lg_sell.size() >= t.s:
		lg_sell[t.s - 1] = int(lg_sell[t.s - 1]) + 1
	_float_ui(r_sell().get_center() + Vector2(0, -80), "+%d" % _sell_val(t.s), GOLD)
	cells[i] = null
	if sel_cell == i:
		sel_cell = -1
	_recalc_recipes()


# ── 히든 0티어 조합식 ──
func _new_hidden(k: String, pop: float = 0.35) -> Dictionary:
	return {"m": -1, "hd": k, "s": ST_HID, "cd": rng.randf_range(0.2, 0.8), "n": 0, "bub": 0.0, "cards": 0,
		"pop": pop, "mode": 0, "mt": 10.0, "grow": false, "gk": 0, "tm": 0, "rec": 0.0, "rd": Vector2.ZERO}


func _find_mat(used: Array, p: String, st: int) -> int:
	var best := -1
	for i in range(cells.size()):
		if cells[i] == null or used.has(i):
			continue
		var t = cells[i]
		if is_hidden(t) or t.get("jk", false):
			continue
		if int(t.s) < st or tower_pos(t) != p:
			continue
		if best < 0 or int(cells[i].s) < int(cells[best].s):
			best = i
	return best


func _find_joker(used: Array) -> int:
	var best := -1
	for i in range(cells.size()):
		if cells[i] == null or used.has(i) or not cells[i].get("jk", false):
			continue
		if best < 0 or int(cells[i].s) < int(cells[best].s):
			best = i
	return best


# 레시피 하나의 재료 충족 여부 — {"ok":bool, "cells":[칸…], "have":[bool…], "got":N, "total":N}
func _recipe_match(k: String) -> Dictionary:
	var used: Array = []
	var out_cells: Array = []
	var have: Array = []
	var got := 0
	var total := 0
	for nd in HIDDEN[k].need:
		if nd.has("all"):
			var ps: Array = nd.all
			total += ps.size()
			var found: Array = []
			for p in ps:
				var ci := _find_mat(used, String(p), int(nd.s))
				if ci < 0:
					break
				found.append(ci)
				used.append(ci)
			if found.size() == ps.size():
				for ci in found:
					out_cells.append(ci)
				got += ps.size()
				have.append(true)
			else:
				have.append(false)
		elif nd.has("jk"):
			total += 1
			var cj := _find_joker(used)
			have.append(cj >= 0)
			if cj >= 0:
				used.append(cj)
				out_cells.append(cj)
				got += 1
		else:
			total += 1
			var cm := _find_mat(used, String(nd.p), int(nd.s))
			have.append(cm >= 0)
			if cm >= 0:
				used.append(cm)
				out_cells.append(cm)
				got += 1
	return {"ok": got == total, "cells": out_cells, "have": have, "got": got, "total": total}


func _recalc_recipes() -> void:
	rec_ok = []
	rec_mat = {}
	for k in REC_KEYS:
		if rec_used(k):
			continue
		var r := _recipe_match(k)
		if r.ok:
			rec_ok.append(k)
			for ci in r.cells:
				rec_mat[ci] = k


# 판당 1회 레시피를 이미 만들었으면 true
func rec_used(k: String) -> bool:
	return bool(HIDDEN[k].get("once", false)) and crafted.has(k)


func _craft(k: String) -> bool:
	if state != "play" or not rec_ok.has(k):
		return false
	var r := _recipe_match(k)
	if not r.ok or (r.cells as Array).is_empty():
		return false
	var dst: int = r.cells[0]
	for ci in r.cells:
		cells[ci] = null
	cells[dst] = _new_hidden(k, 0.5)
	st_hidden += 1
	crafted[k] = true
	play_sfx("merge")
	var cr := cell_rect(dst).get_center()
	for j in range(3):
		rings.append({"p": cr, "r": 12.0 + float(j) * 16.0, "max": 96.0 + float(j) * 26.0, "t": 0.45 + float(j) * 0.1, "c": HIDDEN[k].col})
	_spark(cr, HIDDEN[k].col, 12)
	_float(cr + Vector2(0, -54), "히든 %s!" % HIDDEN[k].nm, HIDDEN[k].col, 26)
	rec_open = false
	_recalc_recipes()
	_check_missions()
	return true


# ── 미니 미션 ──
func _reset_missions() -> void:
	mis = []
	for d in MISSION_DEF:
		mis.append({"k": String(d.k), "nm": String(d.nm), "goal": int(d.goal), "rew": String(d.rew),
			"amt": int(d.amt), "rtxt": String(d.rtxt), "done": false})
	mis_clear = false
	merges_n = 0
	crafted = {}
	st_hidden = 0
	st_t5 = 0
	toasts = []


func _mission_cur(k: String) -> int:
	match k:
		"merge3":
			return merges_n
		"syn4":
			var m := 0
			for p in POS_KEYS:
				m = max(m, int(syn_n.get(p, 0)))
			return m
		"full":
			var n := 0
			for p in POS_KEYS:
				if int(syn_n.get(p, 0)) > 0:
					n += 1
			return n
		"grow15":
			return st_growkill
		"hidden":
			return mini(st_hidden + st_t5, 1)
	return 0


func _grant(k: String, n: int) -> void:
	match k:
		"gold":
			gold += n
		"freesum":
			free_sum += n
		"freeup":
			free_up += n
		"life":
			lives += n


func _toast(s: String, sub: String) -> void:
	if toasts.size() >= 3:
		toasts.pop_front()
	toasts.append({"t": 2.8, "t0": 2.8, "s": s, "sub": sub})


func _check_missions() -> void:
	var done_n := 0
	for m in mis:
		if m.done:
			done_n += 1
			continue
		if _mission_cur(String(m.k)) >= int(m.goal):
			m.done = true
			done_n += 1
			_grant(String(m.rew), int(m.amt))
			_toast("미션 달성 · %s" % m.nm, "+ %s" % m.rtxt)
			play_sfx("upgrade")
	if done_n >= mis.size() and not mis_clear:
		mis_clear = true
		gold += MIS_ALL_GOLD
		_toast("미션 올클리어!", "+ 금화 %d" % MIS_ALL_GOLD)
		play_sfx("win")


# ── 도박 제거: 승급·금화 도박 기능은 폐지 ──
func _flash(s: String, c: Color) -> void:
	_float_ui(Vector2(W * 0.5, 600), s, c)


func _upgrade(kind: String, p: String) -> bool:
	var lv: int = up_atk[p] if kind == "atk" else up_spd[p]
	if lv >= UP_MAX:
		return false
	var c := up_cost(kind, p)
	if gold < c:
		return false
	gold -= c
	if free_up > 0:
		free_up -= 1
	if kind == "atk":
		up_atk[p] += 1
	else:
		up_spd[p] += 1
	lg_up += 1
	play_sfx("upgrade")
	_tut_next(2)
	return true


# ── 보스 보상 ──
func _boss_reward() -> void:
	# 2026-12-17 T5-S3 — 안전 15종 · 도박 7종(10·20·30·40 고정 1칸, 50 이후 40%) · 10초 제한
	_boss_reward_at(wave if wave % 5 == 0 else (wave / 5) * 5)


# 2026-12-14 사장님 「보스 보상 선택지 3개 다 밸런스가 맞게」 — 여섯 카드 모두 같은 값어치(예산)에서 나온다.
# 예산 = 그 보스의 타워 선택권 단계 타워 값어치(소환가 × 2^((단계-1)/2)) × 1.25
# → 10·20웨이브 125 · 30~50웨이브 250 · 60~80웨이브 500 · 90웨이브 1000 금화어치.
# 예전엔 금화 67~265 · 무료 소환 5회(250) 고정 · 무료 강화 3회 고정 · 목숨 +5 만 · 조커가 선택권보다 한 단계 높아 고르는 카드가 뻔했다.
func _rw_budget() -> float:
	return float(SUMMON_COST) * pow(2.0, float(_pick_stage() - 1) * 0.5) * 1.25


func _reward_gold() -> int:
	return int(_rw_budget())


func _reward_sum() -> int:
	# 무료 소환은 3下 위주라 같은 금화보다 조금 덜 쓸모 있어 30% 얹어 준다
	return maxi(3, int(round(_rw_budget() * 1.3 / float(SUMMON_COST))))


func _reward_up() -> int:
	# 지금 강화 단계에서 다섯 포지션의 다음 강화(공격·공속 중 싼 쪽) 평균값으로 예산을 나눈다
	var tot := 0.0
	for p in POS_KEYS:
		var a: int = UP_ATK_COST[0] + UP_ATK_COST[1] * int(up_atk[p])
		var b: int = UP_SPD_COST[0] + UP_SPD_COST[1] * int(up_spd[p])
		tot += float(mini(a, b))
	var avg := maxf(1.0, tot / float(POS_KEYS.size()))
	return clampi(int(round(_rw_budget() * 1.15 / avg)), 2, 30)


func _reward_life_gold() -> int:
	return int(_rw_budget() * 0.5)


func _pick_stage() -> int:
	# 2026-12-15 물량 감축 — 보상 단계를 두 칸 낮춰 값어치(예산)도 절반으로(3/5/7/9 → 1/3/5/7)
	return 1 if wp(wave) < 15.0 else (3 if wp(wave) < 30.0 else (5 if wp(wave) < 45.0 else 7))


func _take_reward(k: String, auto: bool = false, extra: bool = false) -> void:
	state = "play"
	if not extra:
		lg_rw.append([wave, rewards.duplicate(), k, auto, int(round(reward_t0 - maxf(0.0, reward_t))) if not auto else int(reward_t0)])
		if autoplay and not quiet:
			print("REWARD w=%d set=%s pick=%s auto=%s" % [wave, ",".join(PackedStringArray(rewards)), k, str(auto)])
	if not ["gold", "pick", "upfree", "freesum", "life", "joker"].has(k):
		if CARD_TXT.has(k):
			_take_card(k)
		else:
			gold += _reward_gold()      # 모르는 카드(옛 저장) → 금화
		return
	match k:
		"gold":
			gold += _reward_gold()
		"pick":
			pick_stage = _pick_stage()
			var pool: Array = (roster[pick_stage - 1] as Array).duplicate()
			_shuffle(pool, rng)
			pick_opts = pool.slice(0, 3)
			_reward_open("pick")
		"upfree":
			free_up += _reward_up()
		"freesum":
			free_sum += _reward_sum()
		"life":
			lives += 5
			gold += _reward_life_gold()
		"joker":
			var empty := _empty_cells()
			if empty.is_empty():
				gold += _reward_gold()
				_flash("칸 없음 → 금화", GOLD)
			else:
				var i: int = empty[rng.randi() % empty.size()]
				cells[i] = _new_joker(_pick_stage())
				cells[i].pop = 0.5
				play_sfx("summon")
				_float(cell_rect(i).get_center(), "조커!", POS["jk"].col)
				_recalc_recipes()


func _take_pick(mi: int) -> void:
	state = "play"
	if pick_more > 0:
		pick_more -= 1
		call_deferred("_take_reward", "pick", false, true)   # 목숨 도박 — 선택권 한 장 더
	var empty := _empty_cells()
	if empty.is_empty():
		gold += _reward_gold()
		_flash("칸 없음 → 금화", GOLD)
		return
	var i: int = empty[0]
	cells[i] = _new_tower(pick_stage, mi)
	cells[i].pop = 0.5
	play_sfx("summon")
	_recalc_recipes()
	var sp = SPECIAL.get(members[mi].key)
	if sp != null:
		_bubble(i, _sp_ln(sp), true)


# ── 입력 ──
func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
		if ev.pressed:
			_press(to_local(ev.position))
		else:
			_release(to_local(ev.position))
		queue_redraw()
	elif ev is InputEventMouseButton and ev.pressed and (ev.button_index == MOUSE_BUTTON_WHEEL_UP or ev.button_index == MOUSE_BUTTON_WHEEL_DOWN):
		if state != "title":
			cam_y += (-90.0 if ev.button_index == MOUSE_BUTTON_WHEEL_UP else 90.0) / cam_s
			_cam_clamp()
	elif ev is InputEventMouseMotion and vol_drag >= 0:
		_vol_set(vol_drag, to_local(ev.position).x)
	elif ev is InputEventMouseMotion and scroll_drag:
		_scroll_to(to_local(ev.position).y)
	elif ev is InputEventMouseMotion and panning:
		var lp := to_local(ev.position)
		cam_y = pan_cam - (lp.y - pan_from.y) / cam_s
		_cam_clamp()
	elif ev is InputEventMouseMotion and drag_from >= 0:
		drag_pos = to_local(ev.position)
		if not dragging and drag_pos.distance_to(press_pos) > 12.0:
			dragging = true
	elif ev is InputEventKey and ev.pressed and not ev.echo and state == "play" and not paused and not watch_on:
		if ev.keycode == KEY_SPACE or ev.keycode == KEY_S:
			_summon()


func _card_rect(i: int, n: int) -> Rect2:
	var w := 200.0
	var gap := 16.0
	var x0 := (W - (w * n + gap * (n - 1))) * 0.5
	return Rect2(x0 + i * (w + gap), 470, w, 300)


func _up_rect(col: int, kind: String) -> Rect2:
	if wmap:
		return Rect2(_sb5(col), WR_UP_Y + 24.0 + (0.0 if kind == "atk" else 46.0), SBW, 42)
	var x := UP_X + col * (UP_CW + UP_GAP)
	return Rect2(x, UP_Y + 34 + (0 if kind == "atk" else 94), UP_CW, 86)


func _press_speed() -> void:
	if net_on:
		_toast("온라인 대결", "배속은 방에서 정해요 · %s배속 고정" % _spd_txt(net_spd))
		play_sfx("click")
		return
	if not _spd_ok():
		speed_x = 1
		_toast("2·3배속 잠김", "해금 · 맛동산 상점 「배속 해금」 · 디스코드 로그인")
		play_sfx("click")
		return
	speed_x = 1 + speed_x % 3
	spd_acc = 0.0
	play_sfx("click")


func _press(p: Vector2) -> void:
	_bgm_start()
	if _vol_press(p):
		return
	if net_lost:
		return      # 방 연결이 끊겼다 — 로비로 돌아가기 전까지 아무 조작도 받지 않는다
	if _is_watch_view():
		if r_watch_back().has_point(p):
			_watch_back()
			play_sfx("click")
		return
	if state == "play":
		if paused:
			# 일시정지 중에도 배속 버튼은 동작 — 바꾼 배속으로 재개한다(온라인은 방 고정 배속이라 안내만)
			if r_speed().has_point(p):
				_press_speed()
				return
			if net_on:
				_net_room_req(false)      # 온라인은 방 전원 재개 요청 — 모두 같이 풀린다
			else:
				paused = false
				spd_acc = 0.0
			play_sfx("click")
			return
		if tut >= 0 and R_TUT.has_point(p - _mapui_o()) and not _any_pop():
			_tut_finish()
			play_sfx("click")
			return
		var pp := p - modal_o if wmap else p   # 가로 팝업은 화면 가운데
		if rec_open:
			for i in range(REC_KEYS.size()):
				if rec_ok.has(REC_KEYS[i]) and _rec_btn_rect(i).has_point(pp):
					play_sfx("click")
					_craft(REC_KEYS[i])
					return
			rec_open = false
			return
		if mis_open:
			mis_open = false
			return
		if syn_open:
			syn_open = false
			return
		if dps_open or help_open or info_pop >= 0:
			dps_open = false
			help_open = false
			info_pop = -1
			return
		if r_dps().has_point(p):
			dps_open = true
			sel_cell = -1
			play_sfx("click")
			return
		if wmap and r_help().has_point(p):
			help_open = true
			sel_cell = -1
			play_sfx("click")
			return
		if wmap and sel_cell >= 0 and cells[sel_cell] != null and _more_rect(sel_cell).has_point(p):
			info_pop = sel_cell
			play_sfx("click")
			return
		if wmap and _dps_mini_rect().has_point(p) and not (sel_cell >= 0 and cells[sel_cell] != null and Rect2(SX, WR_INFO_Y, SIDE_W, _winfo_h(sel_cell)).has_point(p)):
			dps_open = true
			play_sfx("click")
			return
		if r_pause().has_point(p):
			if net_on:
				_net_room_req(true)       # 온라인은 방 전원 일시정지 요청(누가 눌렀는지 표시)
			else:
				paused = true
			sel_cell = -1
			sell_arm = -1
			play_sfx("click")
			return
		if not REC_KEYS.is_empty() and r_rec().has_point(p):
			rec_open = true
			sel_cell = -1
			play_sfx("click")
			return
		if r_mis().has_point(p):
			mis_open = true
			sel_cell = -1
			play_sfx("click")
			return
		for k in range(6):
			if _syn_chip_rect(k).has_point(p):
				syn_open = true
				play_sfx("click")
				return
		if sel_cell >= 0 and cells[sel_cell] != null and _tm_rect(sel_cell).has_point(p):
			_cycle_target(sel_cell)
			return
		if sel_cell >= 0 and cells[sel_cell] != null and _lk_rect(sel_cell).has_point(p):
			_toggle_lock(sel_cell)
			return
		if r_ecall().has_point(p) and ecall_avail():
			_early_call()
			return
	if state != "play":
		p -= modal_o
		var mk := _modal_k()
		if mk != 1.0:   # 가로 보상·선택권 창은 키워서 그렸다 — 누른 점도 같은 비율로 되돌린다
			p = WIDE_MODAL_PIV + (p - WIDE_MODAL_PIV) / mk
	match state:
		"title", "over":
			if state == "title" and run_wave > 0 and R_CONT.has_point(p):
				play_sfx("click")
				if not _continue():
					run_wave = 0
				return
			if state == "title" and web_ui and R_RANK.has_point(p):
				play_sfx("click")
				_open_rank()
				return
			if state == "title":
				for i in range(DIFF.size()):
					if _diff_rect(i).has_point(p):
						if net_on:
							play_sfx("click")
							_toast("온라인 대결", "난이도는 방에서 정해요 · %s 고정" % DIFF[diff].nm)
							return
						if not _unlocked(i):
							play_sfx("click")
							_toast("%s 잠김" % DIFF[i].nm, "해금 · %s 클리어" % DIFF[i - 1].nm)
							return
						diff = i
						_sync_best()
						_save_cfg()
						play_sfx("click")
						return
			if state == "over" and _has_next() and R_NEXT.has_point(p):
				play_sfx("click")
				if net_on:
					_go_title()      # 온라인 대결은 방이 끝났으면 다음 난이도로 이어가지 않는다
					return
				diff += 1
				_sync_best()
				_save_cfg()
				_start()
				return
			if state == "over" and R_HOME.has_point(p):
				play_sfx("click")
				_go_title()
				return
			if R_START.has_point(p):
				play_sfx("click")
				if net_on and state == "over":
					_go_title()      # 끝난 온라인 판은 같은 방으로 다시 시작하지 않는다
					return
				_start()
			return
		"reward":
			for i in range(rewards.size()):
				if _card_rect(i, rewards.size()).has_point(p):
					play_sfx("click")
					_take_reward(rewards[i])
			return
		"pick":
			for i in range(pick_opts.size()):
				if _card_rect(i, pick_opts.size()).has_point(p):
					play_sfx("click")
					_take_pick(pick_opts[i])
			return
	if r_sell().has_point(p):
		if sel_cell >= 0 and cells[sel_cell] != null:
			if sell_arm == sel_cell and sell_arm_t > 0.0:
				_sell(sel_cell)
				sell_arm = -1
			else:
				sell_arm = sel_cell
				sell_arm_t = SELL_ARM_SEC
			play_sfx("click")
		return
	if r_summon().has_point(p):
		_summon()
		return
	if r_speed().has_point(p):
		_press_speed()
		return
	for col in range(5):
		for kind in ["atk", "spd"]:
			if _up_rect(col, kind).has_point(p):
				_upgrade(kind, POS_KEYS[col])
				return
	if state == "play" and r_aecall().has_point(p) and not (rec_open or mis_open or syn_open):
		auto_ecall = not auto_ecall
		_save_cfg()
		_float_ui(r_aecall().get_center() + Vector2(0, -44), "자동 조기호출 ON" if auto_ecall else "자동 조기호출 OFF", GOLD if auto_ecall else Color(1, 1, 1, 0.85), 20)
		play_sfx("click")
		return
	if state == "play" and r_auto().has_point(p) and not (rec_open or mis_open or syn_open):
		auto_merge = not auto_merge
		auto_t = 0.0
		_save_cfg()
		_float_ui(r_auto().get_center() + Vector2(0, -44), "자동조합 ON · ~3上" if auto_merge else "자동조합 OFF", GOLD if auto_merge else Color(1, 1, 1, 0.85), 20)
		play_sfx("click")
		return
	if state != "title" and not wmap and R_ZOOM.has_point(p):
		_set_zoom(not cam_over)
		play_sfx("click")
		return
	var c := cell_at(p)
	if c >= 0 and cells[c] != null:
		drag_from = c
		press_pos = p
		drag_pos = p
		dragging = false
		return
	sel_cell = -1
	if not wmap and p.y >= MAP_T and p.y <= MAP_B:
		if not cam_over and p.x >= SCROLL_X - 14.0:
			scroll_drag = true
			_scroll_to(p.y)
		else:
			panning = true
			pan_from = p
			pan_cam = cam_y


# 오른쪽 막대를 눌러 그 위치로 지도 이동
func _scroll_to(sy: float) -> void:
	var top := MAP_T + 34.0
	var hh := VIEW_H - 120.0
	var f: float = clamp((sy - top) / hh, 0.0, 1.0)
	cam_y = f * world_h() - (VIEW_H * 0.5) / cam_s
	_cam_clamp()


func _release(p: Vector2) -> void:
	if _is_watch_view():
		drag_from = -1
		dragging = false
		return
	if vol_drag >= 0:
		vol_drag = -1
		_save_cfg()
		play_sfx("click")
		return
	panning = false
	scroll_drag = false
	if drag_from < 0:
		return
	var a := drag_from
	drag_from = -1
	if not dragging:
		sel_cell = a if sel_cell != a else -1
		return
	dragging = false
	if state != "play":
		return
	if r_sell().has_point(p):
		# 끌어다 놓아도 바로 팔지 않는다 — 고르고 확인 대기, 한 번 더 누르면 판매
		sel_cell = a
		sell_arm = a
		sell_arm_t = SELL_ARM_SEC
		play_sfx("click")
		return
	var b := cell_at(p)
	if b < 0 or b == a:
		return
	sel_cell = -1
	if can_merge(a, b):
		_merge(a, b)
	else:
		var t = cells[b]
		cells[b] = cells[a]
		cells[a] = t


# ── 진행 ──
func _process(delta: float) -> void:
	spd_ok_t -= delta
	_music_sync()
	_net_poll(delta)
	if spd_ok_t <= 0.0:
		spd_ok_t = 1.0
		spd_ok_c = _spd_ok()
		_clr_sync()
		if not spd_ok_c and speed_x > 1:
			speed_x = 1
	var vs := get_viewport_rect().size
	vsz = vs
	var ww := _want_wide()
	if ww != wmap:
		_set_orient(ww)
	if wmap:
		position = Vector2(max(0.0, vs.x - SIDE_W), max(0.0, (vs.y - H) * 0.5)).round()
		modal_o = Vector2(vs.x * 0.5 - W * 0.5 - position.x, 0.0).round()   # 720 폭 창을 화면 가운데에
		_fit_cam()
	else:
		position = Vector2(max(0.0, (vs.x - W) * 0.5), max(0.0, (vs.y - H) * 0.5)).round()
		modal_o = Vector2.ZERO
	shot_clk += delta
	dbg_t -= delta
	if dbg_t <= 0.0:
		dbg_t = 0.2
		_dbg_push()
	if shot_t >= 0.0 and (t_play >= shot_t or shot_clk >= shot_t + 1.0):
		if shot_over and not cam_over:
			_set_zoom(true)
		if shot_camy >= 0.0:
			cam_y = shot_camy
			_cam_clamp()
		shot_t = -2.0
		if shot_demo == "drag":   # 방향 전환이 끌기를 지우므로 찍기 직전에 다시 — 화면 안 칸으로 고른다
			var src := cell_at(Vector2(230, 400))
			if src >= 0:
				cells[src] = _new_tower(2)
				for pt in [Vector2(590, 620), Vector2(320, 850), Vector2(680, 300)]:
					var tc := cell_at(pt)
					if tc >= 0 and tc != src:
						cells[tc] = _new_tower(2, int(cells[src].m))
				drag_from = src
				dragging = true
				drag_pos = Vector2(330, 500)
		elif shot_demo == "pick":   # 타워 선택권 보유중 표시 확인
			autoplay = false
			pick_stage = 3
			var pool: Array = (roster[pick_stage - 1] as Array).duplicate()
			pick_opts = pool.slice(0, 3)
			var e := _empty_cells()
			for k in range(mini(3, e.size())):
				cells[e[k]] = _new_tower(3 if k < 2 else 1, int(pick_opts[0]))
			if e.size() > 3:
				cells[e[3]] = _new_tower(5, int(pick_opts[2]))
			state = "pick"
		elif shot_demo == "reward":   # 보스 처치 보상 창(가로 배율 확인)
			autoplay = false
			rewards = ["joker", "life", "gold"]
			state = "reward"
		elif shot_demo == "banner":   # 보스 등장 경보 + 알림(가로 배율 확인)
			banner = {"t": 1.6, "nm": String(BOSSES[50].nm), "img": String(BOSSES[50].img), "w": 50, "gate": true}
			_toast("보스 처치", "금화 +250")
		elif shot_demo == "won":   # 결과 화면 버튼 확인(클리어 · 다음 난이도 열림)
			autoplay = false
			won = true
			state = "over"
			clr_d[diff] = true
			unlock_msg = "%s 해금" % DIFF[diff + 1].nm
		elif shot_demo == "lock":   # 잠긴 타워 하나를 골라 정보창의 잠금 버튼을 보인다
			var lc := cell_at(Vector2(230, 400)) if not wmap else 10
			var lc2 := cell_at(Vector2(590, 620)) if not wmap else 22
			if lc >= 0:
				cells[lc] = _new_tower(3)
				cells[lc].lk = true
				sel_cell = lc
			if lc2 >= 0 and lc2 != lc:
				cells[lc2] = _new_tower(5)
				cells[lc2].lk = true
		elif shot_demo == "vol":
			vol_open = true
			vol_bgm = 0.6
		elif shot_demo in ["ui", "dps", "more", "help", "ecall"]:   # 화면 개편 확인용 — DPS 값을 채우고 칸 하나를 고른다
			var k := 0
			for i in range(cells.size()):
				if cells[i] != null:
					cells[i]["dw"] = float(300 + (k * 137) % 2400)
					cells[i]["dsum"] = float(cells[i].dw) * 9.0
					k += 1
			for i in range(cells.size()):
				if cells[i] != null:
					sel_cell = i
					break
			if shot_demo == "dps":
				sel_cell = -1
				dps_open = true
			elif shot_demo == "more":
				info_pop = sel_cell
			elif shot_demo == "help":
				sel_cell = -1
				help_open = true
			elif shot_demo == "ecall":
				sel_cell = -1
				spawn_left = 0
				wave_t = 14.0
		_sync_map_layer()
		queue_redraw()
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(shot_path)
		get_tree().quit()
		return
	# 캐릭터를 끌고 지도 위·아래 끝에 대면 지도가 따라 움직인다
	if drag_from >= 0 and dragging and not cam_over:
		if drag_pos.y < MAP_T + 70.0 and drag_pos.y > MAP_T - 60.0:
			cam_y -= 620.0 * delta
			_cam_clamp()
		elif drag_pos.y > MAP_B - 70.0 and drag_pos.y < MAP_B + 20.0:
			cam_y += 620.0 * delta
			_cam_clamp()
	_sync_map_layer()
	if state == "play":
		if sell_arm >= 0:
			sell_arm_t -= delta
			if sell_arm_t <= 0.0 or sel_cell != sell_arm or cells[sell_arm] == null:
				sell_arm = -1
		if rec_open or mis_open or syn_open or paused:
			_step_fx(delta)
			queue_redraw()
			return
		var n := fast * speed_x
		var dt: float = min(delta, 0.05) if fast == 1 else 1.0 / 30.0
		if net_on:
			# 방 배속은 1·1.5·2·3 처럼 실수다 — 1/60초 단위로 쌓아 정확히 맞춘다(fast 시험 모드는 그대로)
			if fast > 1:
				n = int(round(fast * net_spd))
			else:
				n = 1
				spd_acc += delta * (net_spd - 1.0)
				while dt > 0.001 and spd_acc >= dt:
					n += 1
					spd_acc -= dt
		for i in range(n):
			_tick(dt)
			if autoplay:
				_auto(dt)
			if state != "play":
				break
		if state == "play" and auto_merge:
			auto_t -= delta
			if auto_t <= 0.0:
				auto_t = AUTO_GAP
				_auto_merge_once()
	else:
		_step_fx(delta)
		_step_reward_timer(delta)
		if autoplay:
			_auto(delta * fast * speed_x)
	queue_redraw()


func _net_poll(delta: float) -> void:
	if not OS.has_feature("web"):
		return
	net_auto_t -= delta
	if state == "title" and not net_on and net_auto_t <= 0.0:
		net_auto_t = 0.25
		if _net_auto():      # 로비에서 「시작」을 눌렀다 — 방 설정을 읽어 바로 판을 연다
			JavaScriptBridge.eval("window.td_room_go = 0", true)
			_start()
	if net_on:
		net_ctl_t -= delta
		if net_ctl_t <= 0.0:
			net_ctl_t = NET_CTL_SEC
			_net_read_lost()
			if not net_lost:
				_net_read_ctl()
		if not net_lost:
			watch_t -= delta
			if watch_t <= 0.0:
				watch_t = WATCH_POLL_SEC
				_net_read_watch()
	if state == "play" and net_on and not net_lost:
		net_sync_t -= delta
		if net_sync_t <= 0.0:
			net_sync_t = NET_SYNC_SEC
			_net_push()


func _tick(dt: float) -> void:
	t_play += dt
	_step_waves(dt)
	_step_enemies(dt)
	if state != "play":
		return
	_step_zones(dt)
	_step_allies(dt)
	_step_towers(dt)
	_step_shots(dt)
	_step_fx(dt)
	# ⏩ 자동 조기호출 — 켜 두면 조기호출 조건(이번 웨이브 출현 완료 · 대기 시간 남음)이 차는 순간 부른다
	if auto_ecall and ecall_avail():
		_early_call()
	_check_missions()


func _step_waves(dt: float) -> void:
	if gate_alive():
		return      # 관문 보스와 1:1 — 다음 웨이브는 관문이 끝난 뒤
	wave_t -= dt
	if wave_t <= 0.0:
		if wave >= WAVES:
			wave_t = 999.0
		else:
			wave += 1
			wave_t = WAVE_SEC
			spawn_left = 0 if is_gate(wave) else (SPAWN_N if not BOSSES.has(wave) else SPAWN_N / 2)
			if int(rb.get("g4_w", -1)) == wave:
				spawn_left = int(round(spawn_left * 1.6))     # 강제 앵콜 — 적 1.6배
			spawn_t = 0.0
			if wave > 1:
				gold += _wave_gold_mod(wave_gold(wave))
			if BOSSES.has(wave) and not rb.get("early", {}).has(str(wave)):
				_spawn_boss(wave)
			else:
				play_sfx("wave")
			if wave % 10 == 0:      # 10웨이브마다 타워 하나가 한마디 — 판이 길어도 사람 냄새가 나게
				var ci := _any_tower_cell(true)
				if ci >= 0:
					_say_member(ci, "웃음" if wave % 20 == 0 else "잡담", true)
			_autosave()
			if autoplay and not quiet:
				print("WAVE %d hp=%.0f armor=%.2f lives=%d gold=%d dps=%.0f towers=%d top=%d" % [
					wave, wave_hp(wave), wave_armor(wave), lives, gold, board_dps(), _tower_n(), _top_stage()])
	if spawn_left > 0:
		spawn_t -= dt
		if spawn_t <= 0.0:
			spawn_t = SPAWN_SEC / SPAWN_N
			spawn_left -= 1
			_spawn_minion()


# ── 3단계: 웨이브 조기 호출 ──
# 이번 웨이브 잡몹이 다 나오고 다음 웨이브까지 기다리는 중에만 열린다.
func ecall_avail() -> bool:
	if state != "play" or wave < 1 or wave >= WAVES or gate_alive():
		return false
	if spawn_left > 0:
		return false
	return wave_t > 0.6


func ecall_bonus() -> int:
	return max(ECALL_MIN, int(round(wave_t * ECALL_PER_SEC)))


func _early_call() -> void:
	if not ecall_avail():
		return
	var b := ecall_bonus()
	gold += b
	ecall_n += 1
	ecall_gold += b
	_float_ui(Vector2(W * 0.5, 176.0), "조기호출 +%dG" % b, GOLD, 30)
	rings.append({"p": s2w(Vector2(W * 0.5, 196.0)), "r": 12.0, "max": 200.0, "t": 0.42, "c": GOLD})
	play_sfx("upgrade")
	wave_t = 0.0


func _cycle_target(i: int) -> void:
	var t = cells[i]
	var n := (int(t.get("tm", 0)) + 1) % 3
	t.tm = n
	play_sfx("click")
	_float(cell_rect(i).get_center() + Vector2(0, -58), "타겟 " + String(TM_NM[n]), TM_COL[n], 22)
	if autoplay:
		print("TARGET tm=%d" % n)


func _spawn_minion() -> void:
	var hp := wave_hp(wave)
	spawn_n += 1
	enemies.append({"id": next_eid, "d": 0.0, "ln": spawn_n % 2, "hp": hp, "mhp": hp, "sp": wave_spd(wave),
		"armor": wave_armor(wave), "sh": 0.0, "sht": 0.0,
		"slow": 0.0, "stun": 0.0, "charm": 0.0, "bleed": 0.0, "bt": 0.0, "boss": false, "r": 14.0, "w": wave, "say": 0.0, "flash": 0.0})
	next_eid += 1


func _spawn_boss(w: int) -> void:
	var b: Dictionary = BOSSES[w]
	var g: Dictionary = BOSS_GK.get(w, {})
	var g0: float = 999.0 if String(g.get("k", "")) == "enrage" else 3.0
	if BOSS_MEME.has(w):
		g0 = 4.0
	var gate := is_gate(w)
	var hp := wave_hp(w) * boss_mul(w)
	var bsp: float = (BOSS_SP_REF + min(wp(w) * 0.12, 6.0)) * (GATE_SP if gate else 1.0)
	enemies.append({"id": next_eid, "d": 0.0, "ln": (w / 5) % 2, "hp": hp, "mhp": hp, "sp": bsp * float(DIFF[diff].sp), "gate": gate,
		"armor": min(wave_armor(w) + ARMOR_BOSS_ADD, 0.62), "sh": 0.0, "sht": 0.0,
		"slow": 0.0, "stun": 0.0, "charm": 0.0, "bleed": 0.0, "bt": 0.0, "boss": true, "r": 34.0, "w": w, "say": 1.0, "line": 0, "flash": 0.0,
		"gt": g0, "dash": 0.0, "shield": 0.0, "enr": false, "gn": 0})
	boss_id = next_eid
	next_eid += 1
	banner = {"t": 2.9, "nm": String(b.nm), "img": String(b.img), "w": w, "gate": gate}
	play_sfx("boss")


# 보스 고유 기믹 — 돌진 · 부하 소환 · 보호막 · 광폭화
func _step_boss_gk(e, dt: float) -> void:
	var mk: String = String(BOSS_MEME.get(int(e.w), ""))
	if mk != "":
		_step_meme(e, mk, dt)
		return
	var g: Dictionary = BOSS_GK.get(int(e.w), {})
	if g.size() == 0:
		return
	var k := String(g.k)
	if float(e.get("dash", 0.0)) > 0.0:
		e.dash = max(0.0, float(e.dash) - dt)
	if float(e.get("shield", 0.0)) > 0.0:
		e.shield = max(0.0, float(e.shield) - dt)
	if k == "enrage" and not bool(e.get("enr", false)) and e.hp <= e.mhp * float(g.at):
		e.enr = true
		e.gt = 3.0
		var p0 := epos(e)
		_float(p0 + Vector2(0, -64), "광폭화!", BAD, 36)
		_spark(p0, BAD, 12)
		rings.append({"p": p0, "r": 16.0, "max": 170.0, "t": 0.55, "c": BAD})
		play_sfx("boss")
		if autoplay:
			print("GIMMICK w=%d %s t=%d" % [int(e.w), String(g.nm), int(t_play)])
	e.gt = float(e.get("gt", 999.0)) - dt
	if e.gt > 0.0:
		return
	match k:
		"dash":
			e.gt = float(g.cd)
			e.dash = float(g.dur)
			_float(epos(e) + Vector2(0, -52), "가속 돌진!", Color("#ffb347"), 24)
			if autoplay:
				print("GIMMICK w=%d dash t=%d" % [int(e.w), int(t_play)])
		"summon":
			e.gt = float(g.cd)
			_boss_summon(e, grng.randi_range(int(g.n[0]), int(g.n[1])))
		"shield":
			e.gt = float(g.cd)
			e.shield = float(g.dur)
			_float(epos(e) + Vector2(0, -52), "보호막!", Color("#7ad2ff"), 24)
			if autoplay:
				print("GIMMICK w=%d shield t=%d" % [int(e.w), int(t_play)])
		"enrage":
			e.gt = 5.5
			if bool(e.get("enr", false)):
				e.gn = int(e.get("gn", 0)) + 1
				if e.gn % 2 == 1 and not bool(e.get("gate", false)):
					_boss_summon(e, 2)
				else:
					e.shield = 2.0
					_float(epos(e) + Vector2(0, -52), "보호막!", Color("#7ad2ff"), 24)


func _boss_summon(e, n: int) -> void:
	var base := wave_hp(wave) * GK_ADD_HP
	var p0 := epos(e)
	for k in range(n):
		var d0: float = max(0.0, e.d - grng.randf_range(14.0, 64.0))
		var hp := base * grng.randf_range(0.85, 1.15)
		enemies.append({"id": next_eid, "d": d0, "ln": int(e.get("ln", 0)), "hp": hp, "mhp": hp, "sp": wave_spd(wave),
			"armor": wave_armor(wave), "sh": 0.0, "sht": 0.0,
			"slow": 0.0, "stun": 0.0, "charm": 0.0, "bleed": 0.0, "bt": 0.0, "boss": false, "r": 14.0, "w": wave, "say": 0.0, "flash": 0.0})
		next_eid += 1
	_spark(p0, Color("#ffb347"), 8)
	rings.append({"p": p0, "r": 8.0, "max": 78.0, "t": 0.35, "c": Color("#ffb347")})
	_float(p0 + Vector2(0, -52), "부하 소환!", Color("#ffb347"), 24)
	if autoplay:
		print("GIMMICK w=%d summon n=%d t=%d" % [int(e.w), n, int(t_play)])


func _step_enemies(dt: float) -> void:
	for e in enemies.duplicate():
		if float(e.get("flash", 0.0)) > 0.0:
			e.flash = max(0.0, float(e.flash) - dt)
		if float(e.get("sht", 0.0)) > 0.0:
			e.sht = max(0.0, float(e.sht) - dt)
			if float(e.sht) <= 0.0:
				e.sh = 0.0
		if float(e.get("ccn", 0.0)) > 0.0:
			e.ccn = max(0.0, float(e.ccn) - CC_DECAY * dt)
		var bl: Array = e.get("bl", [])
		if not bl.is_empty():
			var bd := 0.0
			var bsum := 0.0
			var bmax := 0.0
			for k in range(bl.size() - 1, -1, -1):
				var stk: Array = bl[k]
				bd += float(stk[0]) * min(dt, float(stk[1]))
				stk[1] = float(stk[1]) - dt
				if float(stk[1]) <= 0.0:
					bl.remove_at(k)
				else:
					bsum += float(stk[0])
					bmax = max(bmax, float(stk[1]))
			e.bleed = bsum
			e.bt = bmax
			hurt(e, bd, null)
			if not enemies.has(e):
				continue
		if e.boss:
			e.say -= dt
			if e.say <= 0.0:
				e.say = 9.0
				var lines: Array = BOSSES[e.w].ln
				_say_at(epos(e), lines[e.line % lines.size()], true)
				e.line += 1
			_step_boss_gk(e, dt)
		if float(e.get("imm", 0.0)) > 0.0:
			e.imm = float(e.imm) - dt
		if float(e.get("kimm", 0.0)) > 0.0:
			e.kimm = float(e.kimm) - dt
		if e.stun > 0.0:
			e.stun -= dt
			if e.stun <= 0.0:
				e["imm"] = CC_IMM
			continue
		var sp: float = e.sp
		if float(e.get("dash", 0.0)) > 0.0:
			sp *= GK_DASH_MUL
		if bool(e.get("enr", false)):
			sp *= GK_ENR_MUL
		var sf := 1.0
		if e.slow > 0.0:
			e.slow -= dt
			sf *= float(e.get("slowm", 0.52))
		if ezone(e) == "swamp":
			sf *= SWAMP_SLOW
		sf *= 1.0 - 0.05 * _rbn("s10")
		sp *= max(sf, SLOW_CAP)
		if _rbn("g2") > 0:
			sp *= 1.25
		if float(e.get("inv", 0.0)) > 0.0:
			sp *= float(MEME.room.sp)
		if e.charm > 0.0:
			e.charm -= dt
			if e.charm <= 0.0:
				e["imm"] = CC_IMM
			e.d = max(0.0, e.d - sp * 0.6 * dt)
			continue
		e.d += sp * dt
		if e.d >= elen(e):
			enemies.erase(e)
			var lk: int = BOSS_LEAK if e.boss else (2 if bool(e.get("clone", false)) else 1)
			lives -= lk
			lg_leak[str(wave)] = int(lg_leak.get(str(wave), 0)) + lk
			play_sfx("leak", 0.25)
			if e.boss:
				boss_id = -1
				_flash("%s 통과!" % BOSSES[e.w].nm, BAD)
			if bool(e.get("gate", false)):
				_over(false, "조기 소환 보스 통과" if bool(e.get("early", false)) else "관문 보스 통과")
				return
			if lives <= 0:
				lives = 0
				_over(false, "목숨 0")
				return
			if e.boss and e.w >= WAVES:
				_over(false, "본체 통과")
				return


func _kill(e, t) -> void:
	var kp := epos(e)
	enemies.erase(e)
	kills += 1
	play_sfx("kill", 0.08)
	_spark(kp, GOLD if e.boss else Color(1.0, 0.88, 0.5), 9 if e.boss else 4)
	rings.append({"p": kp, "r": 4.0, "max": 34.0 if e.boss else 15.0, "t": 0.24, "c": Color(1.0, 0.9, 0.6)})
	if e.boss:
		_float(epos(e), "처치!", GOLD)
		if t != null:
			_say_member(cell_of(t), "처치·MVP", true)      # 보스 막타를 친 타워가 한마디
		boss_id = -1
		if e.w >= WAVES:
			_over(true)
		else:
			if bool(e.get("gate", false)):
				wave_t = min(wave_t, 6.0)     # 관문을 넘기면 곧 다음 웨이브
				if autoplay:
					print("GATE w=%d reach=%.2f" % [int(e.w), float(e.d) / max(1.0, float(lanes[int(e.get("ln", 0)) % lanes.size()].len))])
			if bool(e.get("early", false)):
				lives += 3
				gold += _reward_gold() * 2
				_flash("조기 소환 보스 처치 · 목숨 +3", GOOD)
			_boss_reward_at(int(e.w))
	else:
		var g: float = wave_kill_gold(wave)
		if t != null:
			var a := t_ab(t)
			if a.has("killgold"):
				g *= a.killgold
			g += syn_kill_gold(tower_pos(t)) + tg_kgold + _rbn("s12")
			if buff_at(cell_of(t)) == "gold":
				g += int(BUFF_MUL["gold"])
			if t.get("grow", false):
				t.gk += 1
				st_growkill += 1
		if bool(e.get("clone", false)):
			g += _reward_gold() * 0.25 / GOLD_STRETCH     # 씩씩 분신 처치 — 금화 +B/4
		_add_gold_f(g * GOLD_STRETCH * _kill_gold_mul())


func hurt(e, dmg: float, t) -> void:
	if float(e.get("inv", 0.0)) > 0.0:
		return      # 진실의 방 — 무적
	if t != null:
		if e.boss or bool(e.get("gate", false)):
			dmg *= (1.0 + 0.18 * _rbn("s11")) * (1.0 + _tg(cell_of(t), 3))
		if _rbn("s9") > 0:
			e["sh"] = minf(SHRED_MAX, maxf(float(e.get("sh", 0.0)), 0.08 * _rbn("s9")))
			e["sht"] = maxf(float(e.get("sht", 0.0)), 2.0)
		if _rbn("s15") > 0 and int(rb.get("first_w", -1)) != wave:
			rb["first_w"] = wave
			dmg += e.mhp * (0.01 if e.boss else 0.06)
	if float(e.get("shield", 0.0)) > 0.0:
		dmg *= GK_SHIELD_RED
	# 협곡 — 좁은 길에 몰린 적에게 범위 공격이 더 아프다
	if t != null and AOE_K.has(String(t_ab(t).get("k", ""))) and ezone(e) == "canyon":
		dmg *= CANYON_AOE
	var ar := float(e.get("armor", 0.0))
	var sh := float(e.get("sh", 0.0))
	if ar > 0.0 or sh > 0.0:
		# 방어력은 방깎으로 깎이고, 방깎 자체가 받는 피해를 증폭한다
		dmg *= (1.0 - ar * (1.0 - sh)) * (1.0 + sh * 0.55)
	e.hp -= dmg
	if t != null:
		e["flash"] = 0.16
		t["dw"] = float(t.get("dw", 0.0)) + dmg
		t["dsum"] = float(t.get("dsum", 0.0)) + dmg
	if e.hp <= 0.0 and enemies.has(e):
		_kill(e, t)


func _enemy(id: int):
	for e in enemies:
		if e.id == id:
			return e
	return null


func _target(p: Vector2, r: float, mode: String = "", tm: int = 0):
	var best = null
	var bv := -1e9
	for e in enemies:
		var d: float = epos(e).distance_to(p)
		if d > r:
			continue
		var v := 0.0
		if mode == "hp" or tm == 1:
			v = e.hp            # 강적 — 체력 최대
		elif tm == 2:
			v = -e.hp           # 약적 — 체력 최소
		else:
			v = e.d - elen(e)   # 선두 — 진영까지 남은 거리가 가장 짧은 적
		if e.boss:
			v += 1e6
		if v > bv:
			bv = v
			best = e
	return best


func _neighbors(i: int) -> Array:
	var out: Array = []
	var g: Vector2i = spot_g[i]
	for o in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var j = spot_at.get(g + o, -1)
		if int(j) >= 0 and cells[j] != null:
			out.append(cells[j])
	return out


# 공버프는 대각선까지 — 요충지에서 서로를 감싸게 배치하는 게 이득 (길 건너 칸은 이웃이 아니다)
func _neighbors8(i: int) -> Array:
	var out: Array = []
	var g: Vector2i = spot_g[i]
	for dy in [-1, 0, 1]:
		for dx in [-1, 0, 1]:
			if dx == 0 and dy == 0:
				continue
			var j = spot_at.get(g + Vector2i(dx, dy), -1)
			if int(j) >= 0 and cells[j] != null:
				out.append(cells[j])
	return out


func _buff_sources(i: int) -> Array:
	var out: Array = []
	for t in _neighbors8(i):
		if t.get("jk", false):
			continue
		var a: Dictionary = t_ab(t)
		if a.has("buff") or a.has("haste"):
			out.append(t)
	return out


func _aura(i: int) -> Vector2:
	# x = 피해 보너스, y = 공속 보너스
	var b := Vector2.ZERO
	for t in _neighbors8(i):
		if t.get("jk", false):
			continue
		var a: Dictionary = t_ab(t)
		var k: float = 1.0 + 0.25 * (t.s - 1)
		if a.has("buff"):
			b.x += float(a.buff) * k
		if a.has("haste"):
			b.y += float(a.haste) * k
	return b


# 특수 역할 — 둔화 / 방깎 / 공버프
func t_roles(t) -> Array:
	if t == null:
		return []
	var a: Dictionary = t_ab(t)
	var out: Array = []
	if a.has("slow") or a.k == "swap":
		out.append("slow")
	if a.has("shred"):
		out.append("shred")
	if a.has("buff") or a.has("haste") or a.has("chicken"):
		out.append("buff")
	return out


func _has_sup_near(i: int) -> bool:
	for t in _neighbors(i):
		if t.get("jk", false):
			continue
		if tower_pos(t) == "sup":
			return true
	return false


# ── 타워 공통 접근자(조커 포함) ──
func is_joker(t) -> bool:
	return t != null and t.get("jk", false)


func t_ab(t) -> Dictionary:
	if t.get("hd", "") != "":
		return HIDDEN[t.hd].ab
	if t.get("jk", false):
		return JOKER_AB
	return AB[members[t.m].ab]


func t_key(t) -> String:
	if t.get("hd", "") != "" or t.get("jk", false):
		return ""
	return members[t.m].key


func is_hidden(t) -> bool:
	return t != null and t.get("hd", "") != ""


func tower_pos(t) -> String:
	if t.get("hd", "") != "":
		return String(HIDDEN[t.hd].pos)
	if t.get("jk", false):
		return "jk"
	var m: Dictionary = members[t.m]
	if m.ab == "swap":
		return "top" if t.mode == 1 else "sup"
	return m.p


# ── 포지션 시너지 ──
func _recalc_syn() -> void:
	syn_n = {}
	for p in POS_KEYS:
		syn_n[p] = 0
	for t in cells:
		if t == null or t.get("jk", false):
			continue
		var p := tower_pos(t)
		if syn_n.has(p):
			syn_n[p] += 1
	syn_full = true
	for p in POS_KEYS:
		if int(syn_n.get(p, 0)) < 1:
			syn_full = false


func syn_tier(p: String) -> int:
	var n: int = int(syn_n.get(p, 0))
	if n >= int(SYN_T[1]):
		return 2
	if n >= int(SYN_T[0]):
		return 1
	return 0


func syn_dmg_mul(p: String) -> float:
	var m := 1.0
	var tr := syn_tier(p)
	if SYN_DMG.has(p) and tr > 0:
		m *= 1.0 + float(SYN_DMG[p][tr - 1])
	var st := syn_tier("sup")
	if st > 0:
		m *= 1.0 + float(SYN_SUP_DMG[st - 1])
	if syn_full:
		m *= 1.0 + SYN_FULL_DMG
	return m


func syn_spd_mul(p: String) -> float:
	var m := 1.0
	var tr := syn_tier(p)
	if p == "ad" and tr > 0:
		m *= 1.0 + float(SYN_SPD_AD[tr - 1])
	if syn_full:
		m *= 1.0 + SYN_FULL_SPD
	return m


func syn_rng_mul() -> float:
	var tr := syn_tier("sup")
	if tr > 0:
		return 1.0 + float(SYN_SUP_RNG[tr - 1])
	return 1.0


func syn_kill_gold(p: String) -> int:
	var g := 0
	if p == "jg":
		var tr := syn_tier("jg")
		if tr > 0:
			g += int(SYN_JG_GOLD[tr - 1])
	if syn_full:
		g += SYN_FULL_GOLD
	return g


# ── 버프 타일 ──
func buff_at(i: int) -> String:
	for b in buffs:
		if int(b.i) == i:
			return b.k
	return ""


func buff_mul(i: int, kind: String) -> float:
	if buff_at(i) == kind:
		return float(BUFF_MUL[kind])
	return 1.0


func cell_of(t) -> int:
	for i in range(cells.size()):
		if cells[i] == t:
			return i
	return -1


func _roll_buffs() -> void:
	buffs = []
	var n: int = rng.randi_range(int(BUFF_N[0]), int(BUFF_N[1]))
	var pool: Array = []
	for i in range(n_cells()):
		pool.append(i)
	_shuffle(pool, rng)
	var keys: Array = BUFF.keys()
	for j in range(n):
		buffs.append({"i": pool[j], "k": keys[rng.randi() % keys.size()]})
	# 2026-12-14 사장님 「금화 지형 위치가 구려서 넣을 일이 없다 · 앞라인 쪽으로 당겨」
	# 금화 칸은 입구 쪽 앞 절반 길을 사거리 안에 많이 두는 칸(상위 6칸 중 하나)으로 옮긴다
	var front := _front_cells(6)
	var taken := {}
	for b in buffs:
		if b.k != "gold":
			taken[int(b.i)] = true
	for b in buffs:
		if b.k != "gold":
			continue
		var cand: Array = []
		for c in front:
			if not taken.has(int(c)):
				cand.append(int(c))
		if cand.size() > 0:
			b.i = cand[rng.randi() % cand.size()]
		taken[int(b.i)] = true


# 앞라인 칸 — 길 앞쪽(입구 → 길이의 FRONT_FRAC)을 사거리 250 안에 가장 많이 두는 칸 n개
const FRONT_FRAC := 0.45
func _front_cells(n: int) -> Array:
	var sm: Array = []
	for k in range(lanes.size()):
		var q := 0.0
		while q < float(lanes[k].len) * FRONT_FRAC:
			sm.append(lane_pos(k, q))
			q += 12.0
	var arr: Array = []
	for i in range(n_cells()):
		var c := cell_rect(i).get_center()
		var sc := 0.0
		for p in sm:
			if p.distance_to(c) <= 250.0:
				sc += 1.0
		arr.append([sc, i])
	arr.sort_custom(func(a, b): return float(a[0]) > float(b[0]))
	var out: Array = []
	for k in range(min(n, arr.size())):
		if float(arr[k][0]) > 0.0:
			out.append(int(arr[k][1]))
	return out


func tower_dmg(i: int) -> float:
	var t = cells[i]
	var a := t_ab(t)
	var p := tower_pos(t)
	var dmg: float = a.dmg * STAGE_MUL[t.s - 1] * (1.0 + UP_ATK * int(up_atk.get(p, 0))) * (1.0 + _aura(i).x)
	dmg *= syn_dmg_mul(p)
	dmg *= (1.0 + _tg(i, 0)) * _card_dmg(p)
	dmg *= buff_mul(i, "atk")
	if choke_cells.has(i):
		dmg *= 1.12
	if spot_hill[i]:
		dmg *= HILL_DMG
	if a.has("loner") and not _has_sup_near(i):
		dmg *= 1.0 + a.loner
	if t.get("grow", false):
		dmg *= 1.0 + min(float(t.gk) * GROW_PER, GROW_CAP)
	dmg *= _trait_mul(i).x
	if float(t.get("ckb", 0.0)) > 0.0:
		dmg *= 1.0 + float(t.get("ckd", 0.0))
	if a.has("toprow") and _is_top_row(i):
		dmg *= 1.0 + float(a.toprow)
	if a.has("jgx"):
		t["jgon"] = _strong_jg(i, dmg)
		if t.jgon:
			dmg *= 1.0 + float(a.jgx)
	return dmg


# 지르 — 지르(이번 한 방)보다 피해가 센 정글 타워가 판 위에 있나
func _strong_jg(i: int, mine: float) -> bool:
	for j in range(cells.size()):
		var o = cells[j]
		if j == i or o == null or o.get("jk", false) or is_hidden(o):
			continue
		if tower_pos(o) == "jg" and tower_dmg(j) > mine:
			return true
	return false


# 탑박이 — 지도 맨 윗줄 칸인가(화면 기준 · 가로·세로 배치 모두)
func _is_top_row(i: int) -> bool:
	var y0 := 1e9
	for j in range(n_cells()):
		y0 = min(y0, cell_rect(j).position.y)
	return cell_rect(i).position.y <= y0 + 4.0


func _sp_ln(sp) -> String:
	if sp == null:
		return ""
	var l: Array = sp.get("lns", [])
	if l.is_empty():
		return String(sp.ln)
	return String(l[rng.randi() % l.size()])


func t_trait(t) -> String:
	if t == null or t.get("jk", false) or is_hidden(t) or int(t.m) < 0:
		return ""
	return String(members[t.m].get("tr", ""))


# 배치 특성 배율 — x = 피해, y = 공속
func _trait_mul(i: int) -> Vector2:
	var t = cells[i]
	var k := t_trait(t)
	if k == "":
		return Vector2.ONE
	var nb := _neighbors(i)
	match k:
		"lone":
			if nb.is_empty():
				return Vector2(1.35, 1.0)
		"duo":
			var p := tower_pos(t)
			for o in nb:
				if not o.get("jk", false) and tower_pos(o) == p:
					return Vector2(1.20, 1.10)
		"care":
			if _has_sup_near(i):
				return Vector2(1.0, 1.25)
		"team":
			var ps := {}
			for o in nb:
				if not o.get("jk", false):
					ps[tower_pos(o)] = true
			ps.erase(tower_pos(t))
			return Vector2(1.0 + 0.08 * min(ps.size(), 4), 1.0)
		"choke":
			if choke_cells.has(i):
				return Vector2(1.25, 1.0)
		"clutch":
			if lives * 2 <= int(DIFF[diff].lives):
				return Vector2(1.30, 1.0)
		"carry":
			for o in nb:
				if int(o.s) > int(t.s):
					return Vector2.ONE
			return Vector2(1.20, 1.0)
	return Vector2.ONE


func tower_cd(i: int) -> float:
	var t = cells[i]
	var a := t_ab(t)
	var p := tower_pos(t)
	var ck: float = 1.0 + (float(t.get("cks", 0.0)) if float(t.get("ckb", 0.0)) > 0.0 else 0.0)
	return a.cd / ((1.0 + UP_SPD * int(up_spd.get(p, 0))) * (1.0 + _aura(i).y) * syn_spd_mul(p) * buff_mul(i, "spd") * _trait_mul(i).y * ck * (1.0 + _tg(i, 1)) * (1.0 + 0.08 * _rbn("s7")))


func tower_rng(i: int) -> float:
	var r: float = t_ab(cells[i]).rng * syn_rng_mul() * buff_mul(i, "rng") * (1.0 + _tg(i, 2)) * (1.0 + 0.08 * _rbn("s8"))
	if choke_cells.has(i):
		r *= 1.08
	if spot_hill[i]:
		r *= HILL_RNG
	return r


func _step_towers(dt: float) -> void:
	_recalc_syn()
	if _tag_sig() != tg_sig:
		_recalc_tags()
	var dk := exp(-dt / DPS_WIN)
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		t["dw"] = float(t.get("dw", 0.0)) * dk
		t.bub -= dt
		t.pop = max(0.0, t.pop - dt)
		t["dbub"] = max(0.0, float(t.get("dbub", 0.0)) - dt)
		t["rec"] = max(0.0, float(t.get("rec", 0.0)) - dt * 6.0)
		var jk: bool = t.get("jk", false)
		var hd: bool = is_hidden(t)
		var plain: bool = not jk and not hd
		var m: Dictionary = members[t.m] if plain else {}
		var a: Dictionary = t_ab(t)
		if a.k == "swap":
			t.mt -= dt
			if t.mt <= 0.0:
				t.mt = 10.0
				t.mode = 1 - t.mode
				if t.mode == 1:
					_bubble(i, _sp_ln(SPECIAL[m.key]), false)
		if float(t.get("chm", 0.0)) > 0.0:
			t["chm"] = float(t.chm) - dt      # 콘서트 매혹 — 공격만 멈춘다(아군을 치지 않는다)
			continue
		if _sealed(t):
			continue                          # 노밴 선언 — 봉인된 포지션
		if tower_pos(t) == "jg" and not jk:
			_jungle_step(i, t, dt)
		if float(t.get("ckb", 0.0)) > 0.0:
			t["ckb"] = float(t.ckb) - dt
		if plain:
			_special_step(i, t, a, m, dt)
		t.cd -= dt
		if t.cd > 0.0:
			continue
		var c := cell_rect(i).get_center()
		var rng_i := tower_rng(i)
		var e = _target(c, rng_i, a.get("pick", ""), int(t.get("tm", 0)))
		if e == null:
			t.cd = 0.1
			continue
		t.cd = tower_cd(i)
		t.n += 1
		var dmg := tower_dmg(i)
		var sp = null if not plain else SPECIAL.get(m.key)
		if a.k != "swap" and t.n % 5 == 0:      # 5번마다 한마디 — 전용 대사(스킬)가 있으면 절반은 그쪽, 나머지는 특수 대사
			var said := _say_member(i, "스킬", false) if rng.randf() < 0.5 else false
			if not said and sp != null:
				_bubble(i, _sp_ln(sp), false)
		var card := ""
		if a.has("card"):
			if t.n % 4 == 0:
				card = "red"
				dmg *= CARD_RED_X
				t.cards += 1
				if t.cards % 3 == 1:
					_bubble(i, String(sp.get("ln2", sp.ln)) if sp != null else "", true)
			elif t.n % 4 == 2:
				card = "yellow"
		var col: Color = POS[tower_pos(t)].col
		var tp := epos(e)
		var dir := (tp - c).normalized() if tp != c else Vector2(0, -1)
		t["rec"] = 1.0
		t["rd"] = dir
		var st := _shot_st(t)
		_muzzle(c, dir, col, a, st)
		var sz: float = 1.0
		if a.k == "single" and float(a.get("rng", 0.0)) >= 360.0:
			sz = 2.2
		elif a.k == "aoe" or a.k == "zone":
			sz = 1.8
		elif a.k == "chain":
			sz = 1.3
		match a.k:
			"around":
				# 진동은 굵은 흙빛 파동, 안전벨트는 노란 경고 고리, 그 밖(뭐지요 등)은 두 겹 고리
				var ak := _atk_snd(t)
				if ak == "atk_quake":
					rings.append({"p": c, "r": 24.0, "max": rng_i, "t": 0.34, "c": Color("#c9a26a"), "w": 7.0, "al": 0.55})
				elif ak == "atk_belt":
					rings.append({"p": c, "r": 24.0, "max": rng_i, "t": 0.36, "c": GOLD, "w": 5.0, "al": 0.7})
				else:
					rings.append({"p": c, "r": 24.0, "max": rng_i, "t": 0.3, "c": col, "w": 3.0, "al": 0.45})
					rings.append({"p": c, "r": 12.0, "max": rng_i * 0.6, "t": 0.26, "c": col.lightened(0.4), "w": 2.0, "al": 0.4})
				for o in enemies.duplicate():
					if epos(o).distance_to(c) <= rng_i:
						_apply(i, o, dmg, a)
			"burst":
				for k in range(int(a.n)):
					shots.append({"p": c + Vector2(rng.randf_range(-10, 10), rng.randf_range(-10, 10)), "to": e.id,
						"dmg": dmg, "t": i, "card": "", "col": col, "delay": k * 0.08, "k": a.k, "sz": 0.9, "v": dir, "hist": [],
						"st": st, "d0": c.distance_to(tp)})
			_:
				shots.append({"p": c, "to": e.id, "dmg": dmg, "t": i, "card": card, "col": col, "delay": 0.0,
					"k": a.k, "sz": sz, "v": dir, "hist": [], "st": st, "d0": c.distance_to(tp)})
		# 우거 그림자 — 떠 있는 동안 그림자도 같은 적에게 표창을 던진다
		if float(t.get("sdw", 0.0)) > 0.0:
			var spp: Vector2 = t.get("sdp", c)
			shots.append({"p": spp, "to": e.id, "dmg": dmg * SHADOW_X, "t": i, "card": "", "col": Color("#9a6bff"), "delay": 0.06,
				"k": "single", "sz": 0.9, "v": (tp - spp).normalized(), "hist": [], "st": "blade", "d0": spp.distance_to(tp)})


# ── 2026-12-16 피클 기획서 — 고유 능력의 주기 행동(그림자·흐접새우·치킨·소멸·사건의 지평선) ──
func _special_step(i: int, t, a: Dictionary, m: Dictionary, dt: float) -> void:
	var c := cell_rect(i).get_center()
	if float(t.get("sdw", 0.0)) > 0.0:
		t["sdw"] = float(t.sdw) - dt
	var sp = SPECIAL.get(m.key)
	for key in ["shadow", "shrimp", "chicken", "erase", "horizon"]:
		if not a.has(key):
			continue
		var tk: String = "sx_" + key
		if not t.has(tk):
			t[tk] = rng.randf_range(1.5, float(a[key]))
		t[tk] = float(t[tk]) - dt
		if float(t[tk]) > 0.0:
			continue
		if enemies.is_empty():
			t[tk] = 0.5
			continue
		t[tk] = float(a[key])
		match key:
			"shadow":
				var e = _target(c, tower_rng(i), "", int(t.get("tm", 0)))
				if e == null:
					t[tk] = 0.4
					continue
				var dv := (epos(e) - c).normalized()
				t["sdw"] = SHADOW_DUR
				t["sdp"] = c + dv.rotated(PI * 0.5) * 46.0 + dv * 18.0
				rings.append({"p": t.sdp, "r": 6.0, "max": 40.0, "t": 0.3, "c": Color("#9a6bff"), "w": 4.0})
				_bubble(i, _sp_ln(sp), false)
			"shrimp":
				var best = null
				var bv := -1e9
				for o in enemies:
					var v: float = o.d - elen(o)
					if v > bv:
						bv = v
						best = o
				var ln := int(best.get("ln", 0)) if best != null else 0
				var L: Dictionary = lanes[ln % lanes.size()]
				allies.append({"ln": ln % lanes.size(), "d": float(L.len), "hits": SHRIMP_HITS, "dmg": tower_dmg(i) * SHRIMP_X,
					"ti": i, "hit": {}, "t": 0.0})
				rings.append({"p": lane_pos(ln % lanes.size(), float(L.len)), "r": 8.0, "max": 46.0, "t": 0.34, "c": Color("#ff8a6a"), "w": 4.0})
				_bubble(i, _sp_ln(sp), false)
			"chicken":
				var nb: Array = []
				var g: Vector2i = spot_g[i]
				for dy in [-1, 0, 1]:
					for dx in [-1, 0, 1]:
						if dx == 0 and dy == 0:
							continue
						var j = spot_at.get(g + Vector2i(dx, dy), -1)
						if int(j) >= 0 and cells[j] != null:
							nb.append([abs(dx) + abs(dy), int(j)])
				nb.sort_custom(func(x, y): return int(x[0]) < int(y[0]))
				var k: float = 1.0 + 0.25 * (int(t.s) - 1)
				for q in nb.slice(0, 4):
					var o = cells[int(q[1])]
					o["ckb"] = CHICKEN_DUR
					o["ckd"] = max(float(o.get("ckd", 0.0)) if float(o.get("ckb", 0.0)) > 0.0 else 0.0, CHICKEN_DMG * k)
					o["cks"] = CHICKEN_SPD * k
					tosses.append({"a": c, "b": cell_rect(int(q[1])).get_center(), "t": 0.5, "t0": 0.5})
				if nb.is_empty():
					t[tk] = 1.0
				else:
					_bubble(i, _sp_ln(sp), false)
			"erase":
				var best2 = null
				var bh := -1.0
				for o in enemies:
					if o.boss or epos(o).distance_to(c) > tower_rng(i):
						continue
					if float(o.hp) > bh:
						bh = float(o.hp)
						best2 = o
				if best2 == null:
					t[tk] = 0.5
					continue
				var ep := epos(best2)
				rings.append({"p": ep, "r": 30.0, "max": 4.0, "t": 0.32, "c": Color("#c07bff"), "w": 5.0})
				rings.append({"p": ep, "r": 4.0, "max": 44.0, "t": 0.3, "c": Color(1, 1, 1), "w": 3.0})
				beams.append({"pts": PackedVector2Array([c, ep]), "t": 0.24, "t0": 0.24, "c": Color("#c07bff"), "w": 5.0, "beam": true})
				_float(ep + Vector2(0, -30), "소멸", Color("#c07bff"), 22)
				t["dw"] = float(t.get("dw", 0.0)) + max(0.0, float(best2.hp))
				t["dsum"] = float(t.get("dsum", 0.0)) + max(0.0, float(best2.hp))
				_kill(best2, t)
				_bubble(i, _sp_ln(sp), false)
			"horizon":
				var e2 = _target(c, tower_rng(i))
				if e2 == null:
					t[tk] = 0.4
					continue
				var ln2 := int(e2.get("ln", 0))
				var zp := lane_pos(ln2, min(float(e2.d) + 70.0, elen(e2)))
				zones.append({"p": zp, "r": HORIZON_R, "t": HORIZON_DUR, "dps": tower_dmg(i) * 0.4, "ti": i, "hz": true, "hit": {}})
				rings.append({"p": zp, "r": 8.0, "max": HORIZON_R, "t": 0.34, "c": Color("#b45cff"), "w": 5.0})
				_bubble(i, _sp_ln(sp), false)


# 겨울 흐접새우 — 출구 쪽에서 입구 쪽으로 길을 거꾸로 달리며 부딪힌 적을 친다
func _step_allies(dt: float) -> void:
	for al in allies.duplicate():
		al.t = float(al.t) + dt
		al.d = float(al.d) - SHRIMP_SPD * dt
		var ln: int = int(al.ln)
		if ln >= lanes.size() or float(al.d) <= 0.0 or int(al.hits) <= 0:
			allies.erase(al)
			continue
		var p := lane_pos(ln, float(al.d))
		var t = cells[int(al.ti)] if int(al.ti) < cells.size() else null
		for e in enemies.duplicate():
			if int(e.get("ln", 0)) != ln or al.hit.has(e.id):
				continue
			if epos(e).distance_to(p) > 30.0:
				continue
			al.hit[e.id] = true
			al.hits = int(al.hits) - (SHRIMP_HITS if e.boss else 1)
			_spark(epos(e), Color("#ff8a6a"), 6)
			rings.append({"p": epos(e), "r": 4.0, "max": 26.0, "t": 0.18, "c": Color("#ffb39a"), "w": 3.0})
			hurt(e, float(al.dmg), t)
			if int(al.hits) <= 0:
				break


# ── 정글: 강타 · 갱킹 ──
func _jungle_step(i: int, t, dt: float) -> void:
	if not t.has("smt"):
		t["smt"] = rng.randf_range(2.0, SMITE_CD)
		t["gkt"] = rng.randf_range(4.0, GANK_CD)
	t.smt = float(t.smt) - dt
	t.gkt = float(t.gkt) - dt
	var c := cell_rect(i).get_center()
	var col: Color = POS["jg"].col
	if float(t.smt) <= 0.0:
		var e = _target(c, tower_rng(i), "hp")
		if e == null:
			t.smt = 0.3
		else:
			t.smt = SMITE_CD
			var d: float = tower_dmg(i) * SMITE_X * (SMITE_BOSS if e.boss else 1.0)
			if float(e.get("shield", 0.0)) > 0.0:
				d *= GK_SHIELD_RED
			if float(e.get("inv", 0.0)) > 0.0:
				d = 0.0
			var tp := epos(e)
			rings.append({"p": tp, "r": 6.0, "max": 46.0 if e.boss else 30.0, "t": 0.3, "c": Color("#ffe27a"), "w": 5.0})
			_spark(tp, Color("#ffe27a"), 8)
			if e.boss:
				_float(tp + Vector2(0, -40), "강타!", Color("#ffe27a"), 24)
			e.hp -= d
			e["flash"] = 0.16
			t["dw"] = float(t.get("dw", 0.0)) + d
			t["dsum"] = float(t.get("dsum", 0.0)) + d
			if e.hp <= 0.0 and enemies.has(e):
				_kill(e, t)
	if float(t.gkt) <= 0.0:
		var best = null
		var bv := -1e9
		for o in enemies:
			var v: float = o.d - elen(o)
			if v > bv:
				bv = v
				best = o
		if best == null:
			t.gkt = 0.5
		else:
			t.gkt = GANK_CD
			var tp2 := epos(best)
			muzzles.append({"p": c, "v": (tp2 - c).normalized(), "t": 0.22, "t0": 0.22, "c": col, "r": 26.0})
			shots.append({"p": c, "to": best.id, "dmg": tower_dmg(i) * GANK_X, "t": i, "card": "", "col": col, "delay": 0.0,
				"k": "gank", "sz": 1.6, "v": (tp2 - c).normalized(), "hist": []})


# ── 발사 연출: 총구 플래시(큰 발광 원 + 짧은 방출 링) ──
func _muzzle(c: Vector2, dir: Vector2, col: Color, a: Dictionary, st: String = "") -> void:
	if st in ["star", "coin", "heart", "ice"]:  # 서폿 계열은 섬광 없이 작게 반짝
		muzzles.append({"p": c + dir * 26.0, "v": dir, "t": 0.16, "t0": 0.16, "c": col.lightened(0.3), "r": 14.0})
		return
	var big: bool = a.k == "single" and float(a.get("rng", 0.0)) >= 360.0
	muzzles.append({"p": c + dir * 30.0, "v": dir, "t": 0.22, "t0": 0.22, "c": col,
		"r": (34.0 if big else 24.0) + (14.0 if a.k == "aoe" else 0.0)})
	rings.append({"p": c + dir * 26.0, "r": 8.0, "max": 52.0 if big else 34.0, "t": 0.24, "c": col, "w": 4.0})


func _step_shots(dt: float) -> void:
	for s in shots.duplicate():
		if s.delay > 0.0:
			s.delay -= dt
			continue
		var e = _enemy(s.to)
		if e == null:
			shots.erase(s)
			continue
		var tp := epos(e)
		var v: Vector2 = tp - s.p
		var st: String = s.get("st", "")
		var step := float(SHOT_SPD.get(st, 1050.0)) * dt
		s["age"] = float(s.get("age", 0.0)) + dt
		if v.length() > step:
			var dv := v.normalized()
			s["v"] = dv
			s.p += dv * step
			var h: Array = s.get("hist", [])
			h.append(_shot_dp(s))
			if h.size() > 6:
				h.pop_front()
			s["hist"] = h
			continue
		shots.erase(s)
		if cells[s.t] == null:
			hurt(e, s.dmg, null)
			continue
		_hit(s.t, e, s.dmg, s.card, s)


func _hit(i: int, e, dmg: float, card: String, s = null) -> void:
	var t = cells[i]
	var a := t_ab(t)
	var tp := epos(e)
	var col: Color = POS[tower_pos(t)].col
	play_atk(_atk_snd(t))
	hit_n += 1
	var hst: String = s.get("st", "") if s != null else ""
	if hst == "" or hst in ["orb", "fire", "acid"]:
		_spark(tp, col.lightened(0.25), 7)
	_hit_fx(tp, col, 1.1 if (a.k == "aoe" or a.k == "zone") else 1.0, hst, s.get("v", Vector2.RIGHT) if s != null else Vector2.RIGHT)
	var k: String = a.k
	if k == "roulette":
		k = ["slowr", "stunr", "aoe", "chain", "goldr"][rng.randi() % 5]
	match k:
		"aoe":
			var r: float = a.get("aoe", 80.0)
			rings.append({"p": tp, "r": 10.0, "max": r, "t": 0.3, "c": col, "w": 5.0})
			rings.append({"p": tp, "r": 4.0, "max": r * 0.55, "t": 0.24, "c": Color(1, 1, 1), "w": 3.0})
			for o in enemies.duplicate():
				if epos(o).distance_to(tp) <= r:
					_apply(i, o, dmg, a)
		"chain":
			var hit: Array = [e]
			_apply(i, e, dmg, a)
			var cur: Vector2 = tp
			var dd := dmg
			for n in range(int(a.get("n", 3)) - 1):
				dd *= 0.85
				var nb = null
				var bd := 170.0
				for o in enemies:
					if hit.has(o):
						continue
					var d2: float = epos(o).distance_to(cur)
					if d2 < bd:
						bd = d2
						nb = o
				if nb == null:
					break
				var np := epos(nb)
				_bolt(cur, np, col)
				hit.append(nb)
				cur = np
				_apply(i, nb, dd, a)
		"pierce":
			_apply(i, e, dmg, a)
			var n := 0
			for o in enemies.duplicate():
				if o != e and n < int(a.n) and epos(o).distance_to(tp) < 90.0:
					_apply(i, o, dmg * 0.8, a)
					n += 1
		"zone":
			zones.append({"p": tp, "r": a.aoe, "t": a.dur, "dps": dmg, "ti": i})
			_apply(i, e, dmg, a)
		"slowr":
			_apply(i, e, dmg, a)
			if enemies.has(e):
				e.slow = 2.4
				e.slowm = 0.52
		"stunr":
			_apply(i, e, dmg, a)
			if enemies.has(e):
				e.stun = max(e.stun, _cc(e, 0.6 if not e.boss else 0.2))
		"goldr":
			_apply(i, e, dmg, a)
			gold += 1
		_:
			_apply(i, e, dmg, a)
	# 긴 사거리 저격은 굵은 법으로 꽂는다
	if float(a.get("rng", 0.0)) >= 360.0:
		beams.append({"pts": PackedVector2Array([cell_rect(i).get_center(), tp]), "t": 0.22, "t0": 0.22, "c": col, "w": 7.0, "beam": true})
	if card != "" and enemies.has(e):
		if card == "red":
			e.stun = max(e.stun, _cc(e, 1.0 if not e.boss else 0.35))
		else:
			e.slow = 2.0
		_float(tp + Vector2(0, -30), "레드카드" if card == "red" else "옐로카드", BAD if card == "red" else GOLD)


# 히트 스파크 — 흰 섬광 + 파편 + 작은 충격파 링
func _hit_fx(p: Vector2, col: Color, sz: float = 1.0, st: String = "", v: Vector2 = Vector2.RIGHT) -> void:
	match st:
		"bullet", "tracer":  # 작은 탄착 — 불꽃 몇 개
			_spark(p, col.lightened(0.5), 4)
			rings.append({"p": p, "r": 2.0, "max": 13.0, "t": 0.12, "c": Color(1, 1, 0.92), "w": 2.0})
			return
		"arrow":  # 꽂히는 자리 — 진행 방향으로 짧은 꼬리 둘
			_spark(p, col.lightened(0.5), 4)
			for sg in [-1.0, 1.0]:
				var dv := v.rotated(PI + sg * 0.35)
				beams.append({"pts": PackedVector2Array([p, p + dv * 20.0]), "t": 0.14, "t0": 0.14, "c": col, "w": 2.6, "beam": false})
			return
		"blade":  # 베기 — 진행 방향에 비스듬한 칼자국 한 줄
			var nv := v.rotated(0.9)
			beams.append({"pts": PackedVector2Array([p - nv * 22.0, p + nv * 22.0]), "t": 0.18, "t0": 0.18, "c": col.lightened(0.2), "w": 4.0, "beam": false})
			_spark(p, Color(1, 0.35, 0.35), 4)
			return
		"rock":  # 둔탁한 타격 — 흙먼지 고리
			rings.append({"p": p, "r": 6.0, "max": 28.0 * sz, "t": 0.2, "c": Color("#d2bb8c"), "w": 6.0, "al": 0.8})
			_spark(p, Color("#e8d6ae"), 5)
			return
		"ice":  # 얼음 조각
			_spark(p, Color(0.78, 0.95, 1.0), 6)
			rings.append({"p": p, "r": 3.0, "max": 20.0, "t": 0.18, "c": Color(0.75, 0.92, 1.0), "w": 2.5})
			return
		"coin":
			_spark(p, GOLD, 6)
			return
		"star", "heart", "dice":
			_spark(p, col.lightened(0.55), 5)
			rings.append({"p": p, "r": 3.0, "max": 18.0, "t": 0.16, "c": col.lightened(0.4), "w": 2.0})
			return
		"bolt":
			_spark(p, Color(0.85, 0.92, 1.0), 6)
			rings.append({"p": p, "r": 3.0, "max": 20.0, "t": 0.14, "c": Color(0.85, 0.92, 1.0), "w": 2.5})
			return
	_spark(p, col.lightened(0.45), int(7 * sz))
	rings.append({"p": p, "r": 3.0, "max": 22.0 * sz, "t": 0.16, "c": Color(1, 1, 0.92), "w": 3.0})
	# 파편 — 짧은 방사선 조각
	var n := int(6 * sz)
	for k in range(n):
		var ang := float(k) * TAU / float(max(n, 1)) + rng.randf_range(-0.4, 0.4)
		var dv := Vector2(cos(ang), sin(ang))
		var l0: float = rng.randf_range(12.0, 22.0) * sz
		beams.append({"pts": PackedVector2Array([p + dv * l0 * 0.4, p + dv * l0]), "t": 0.14, "t0": 0.14,
			"c": Color(1, 0.96, 0.85) if k % 2 == 0 else col, "w": 2.8, "beam": false})


# 맞은 한 명에게 능력 효과
func _apply(i: int, e, dmg: float, a: Dictionary) -> void:
	var t = cells[i]
	if a.has("crit") and rng.randf() < a.crit:
		dmg *= a.critx
		_float(epos(e) + Vector2(0, -26), "치명!", GOLD, 26)
	if a.has("exe") and not e.boss and (e.hp - dmg) < e.mhp * a.exe:
		dmg = e.hp + 1.0
	hurt(e, dmg, t)
	if not enemies.has(e):
		return
	# 우거 약자멸시 — 체력 50% 아래로 떨어진 적에게 최대 체력 비례 추가 피해(적마다 한 번)
	if a.has("weak") and not e.get("ugw", false) and e.hp < e.mhp * 0.5:
		e["ugw"] = true
		var xp := epos(e)
		_float(xp + Vector2(0, -34), "약자멸시", Color("#c07bff"), 22)
		rings.append({"p": xp, "r": 6.0, "max": 34.0, "t": 0.26, "c": Color("#c07bff"), "w": 4.0})
		hurt(e, e.mhp * float(a.weak) * (0.5 if e.boss else 1.0), t)
		if not enemies.has(e):
			return
	var boss_k := 0.25 if e.boss else 1.0
	var p := tower_pos(t) if t != null else ""
	# 탑 시너지: 기절·둔화·밀치기 지속 증가
	var cc := 1.0
	if p == "top":
		var tr := syn_tier("top")
		if tr > 0:
			cc = 1.0 + float(SYN_CC[tr - 1])
	if a.k == "swap":
		if p == "top":
			e.d = max(0.0, e.d - _cc(e, 40.0 * boss_k * cc, "knock"))
		else:
			e.slow = 2.4 * cc
			e.slowm = 0.52
	if a.has("knock"):
		e.d = max(0.0, e.d - _cc(e, a.knock * boss_k * cc, "knock"))
	if a.has("slow"):
		e.slow = float(a.slow) * cc
		e.slowm = float(a.get("slowm", 0.52))
		_frost_wave(epos(e))
	if a.has("shred"):
		var sh0 := float(e.get("sh", 0.0))
		e.sh = min(SHRED_MAX, sh0 + float(a.shred) * (0.45 if sh0 > 0.0 else 1.0))
		e.sht = float(a.get("shdur", 4.0))
		_shred_wave(epos(e))
	if a.has("stun") and not a.has("every") and rng.randf() < a.get("stunp", 0.0):
		e.stun = max(e.stun, _cc(e, a.stun * boss_k * cc))
	if a.has("every") and t != null and t.n % int(a.every) == 0:
		e.stun = max(e.stun, _cc(e, a.stun * boss_k * cc))
	if a.has("charm"):
		e.charm = max(e.charm, _cc(e, a.charm * boss_k))
	if a.has("bleed"):
		# 중첩마다 따로 3초 — 총 출혈 피해 = 맞힌 피해 × bleed 배수
		if not e.has("bl"):
			e["bl"] = []
		var bl: Array = e.bl
		bl.append([dmg * float(a.bleed) / BLEED_DUR, BLEED_DUR])
		if bl.size() > BLEED_MAX:
			bl.pop_front()
		e.bt = BLEED_DUR
	if a.has("goldp") and rng.randf() < a.goldp:
		gold += int(a.get("gold", 1))


# 군중 제어 반복 감소 — 이번 효과의 지속(거리)을 줄여 돌려주고 중첩을 하나 올린다
func _cc(e, v: float, kind: String = "stun") -> float:
	if float(e.get("inv", 0.0)) > 0.0:
		return 0.0
	if kind == "knock":
		if float(e.get("kimm", 0.0)) > 0.0:
			return 0.0
		e["kimm"] = KNOCK_IMM
	elif float(e.get("imm", 0.0)) > 0.0 or e.stun > 0.0 or e.charm > 0.0:
		return 0.0   # 면역 중이거나 이미 묶여 있으면 새로 걸지도, 늘리지도 않는다(끝나면 면역)
	var n := float(e.get("ccn", 0.0))
	e["ccn"] = n + 1.0
	return v * max(CC_DR_MIN, pow(CC_DR, n))


# 빙결 오라 — 맞은 자리에서 퍼지는 파란 파동 + 얼음 조각
func _frost_wave(p: Vector2) -> void:
	rings.append({"p": p, "r": 8.0, "max": 46.0, "t": 0.34, "c": Color("#7fd0ff"), "w": 3.0})
	for k in range(4):
		var ang := float(k) * TAU / 4.0 + rng.randf_range(-0.3, 0.3)
		var dv := Vector2(cos(ang), sin(ang))
		beams.append({"pts": PackedVector2Array([p + dv * 8.0, p + dv * 24.0]), "t": 0.3, "t0": 0.3,
			"c": Color(0.72, 0.90, 1.0), "w": 3.0, "beam": false, "ice": true})


# 방깎 — 보라·주황 갈라진 링 + 부서진 방패 조각
func _shred_wave(p: Vector2) -> void:
	rings.append({"p": p, "r": 10.0, "max": 54.0, "t": 0.38, "c": Color("#c07bff"), "w": 4.0})
	rings.append({"p": p, "r": 6.0, "max": 30.0, "t": 0.28, "c": Color("#ff9a3c"), "w": 2.5})
	for k in range(3):
		var ang := -PI * 0.5 + rng.randf_range(-0.9, 0.9)
		var dv := Vector2(cos(ang), sin(ang))
		beams.append({"pts": PackedVector2Array([p + dv * 10.0, p + dv * 26.0, p + dv * 20.0 + dv.orthogonal() * 10.0]),
			"t": 0.34, "t0": 0.34, "c": Color("#ffb066"), "w": 3.2, "beam": false})


# 체인 번개 — 굵고 지직거리는 다중 꺾임 선 + 분기 스파크
func _bolt(a: Vector2, b: Vector2, col: Color) -> void:
	var perp := (b - a).orthogonal().normalized()
	var n := 5
	var pts := PackedVector2Array()
	for k in range(n + 1):
		var tt := float(k) / float(n)
		var p := a.lerp(b, tt)
		if k > 0 and k < n:
			p += perp * rng.randf_range(-10.0, 10.0)
		pts.append(p)
	beams.append({"pts": pts, "t": 0.26, "t0": 0.26, "c": col, "w": 6.0, "beam": true})
	# 분기 스파크
	for k in range(2):
		var mid: Vector2 = pts[1 + rng.randi() % max(n - 1, 1)]
		var ang := rng.randf_range(0.0, TAU)
		var dv := Vector2(cos(ang), sin(ang))
		beams.append({"pts": PackedVector2Array([mid, mid + dv * 18.0]), "t": 0.18, "t0": 0.18, "c": Color(1, 1, 1), "w": 2.5, "beam": false})


func _step_zones(dt: float) -> void:
	for z in zones.duplicate():
		z.t -= dt
		if z.t <= 0.0:
			zones.erase(z)
			continue
		var t = cells[z.ti]
		var hz: bool = z.get("hz", false)
		for e in enemies.duplicate():
			if epos(e).distance_to(z.p) <= z.r:
				if hz and not z.hit.has(e.id):
					z.hit[e.id] = true
					e.stun = max(e.stun, _cc(e, HORIZON_STUN * (0.25 if e.boss else 1.0)))
					rings.append({"p": epos(e), "r": 4.0, "max": 24.0, "t": 0.2, "c": Color("#d6a8ff"), "w": 3.0})
				hurt(e, z.dps * dt, t)


func _step_fx(dt: float) -> void:
	for r in rings.duplicate():
		r.t -= dt
		r.r = lerp(float(r.r), float(r.max), 0.3)
		if r.t <= 0.0:
			rings.erase(r)
	if rings.size() > 80:
		rings = rings.slice(rings.size() - 80)
	if beams.size() > 150:
		beams = beams.slice(beams.size() - 150)
	if muzzles.size() > 40:
		muzzles = muzzles.slice(muzzles.size() - 40)
	for m in muzzles.duplicate():
		m.t -= dt
		if m.t <= 0.0:
			muzzles.erase(m)
	for bm in beams.duplicate():
		bm.t -= dt
		if bm.t <= 0.0:
			beams.erase(bm)
	for ts in tosses.duplicate():
		ts.t -= dt
		if ts.t <= 0.0:
			tosses.erase(ts)
			rings.append({"p": ts.b, "r": 6.0, "max": 30.0, "t": 0.22, "c": Color("#ffb648"), "w": 3.0})
	for f in floats.duplicate():
		f.t -= dt
		f.p.y -= 26.0 * dt
		if f.t <= 0.0:
			floats.erase(f)
	for b in bubbles.duplicate():
		b.t -= dt
		if b.t <= 0.0:
			bubbles.erase(b)
	for s in sparks.duplicate():
		s.t -= dt
		if s.t <= 0.0:
			sparks.erase(s)
	if float(banner.get("t", 0.0)) > 0.0:
		banner["t"] = max(0.0, float(banner.t) - dt)
	_step_cutins(dt)
	for tst in toasts.duplicate():
		tst.t -= dt
		if tst.t <= 0.0:
			toasts.erase(tst)

func _float(p: Vector2, s: String, c: Color, fs: int = 24) -> void:
	floats.append({"p": p, "s": s, "c": c, "t": 1.0, "fs": fs})


# 화면 좌표에 띄우는 글자(버튼 위 등) — 지도 카메라와 무관
func _float_ui(p: Vector2, s: String, c: Color, fs: int = 24) -> void:
	floats.append({"p": p, "s": s, "c": c, "t": 1.0, "fs": fs, "ui": true})


func _bubble(i: int, s: String, force: bool) -> void:
	var t = cells[i]
	if t == null or s == "":
		return
	if not force and t.bub > 0.0:
		return
	var n := 0
	for b in bubbles:
		if not b.boss:
			n += 1
	if n >= BUBBLE_MAX:
		if not force:
			return
		for b in bubbles:
			if not b.boss:
				bubbles.erase(b)
				break
	t.bub = BUBBLE_CD
	var r := cell_rect(i)
	bubbles.append({"p": Vector2(r.get_center().x, r.position.y + 6), "s": s, "t": 2.2, "boss": false})


func _say_at(p: Vector2, s: String, boss: bool) -> void:
	bubbles.append({"p": p + Vector2(0, -34), "s": s, "t": 2.6, "boss": boss})


# ── 그리기 도우미 ──
func _rule(c: Vector2, w: float, col: Color, al: float = 1.0) -> void:
	draw_line(Vector2(c.x - w * 0.5, c.y), Vector2(c.x + w * 0.5, c.y), Color(col, 0.85 * al), 2.0)
	_star(Vector2(c.x - w * 0.5 - 10.0, c.y), 5.0, col, 0.9 * al)
	_star(Vector2(c.x + w * 0.5 + 10.0, c.y), 5.0, col, 0.9 * al)


# 포지션 아이콘(작게) — 방패/단검/마법모자/활/하트
func _icon_pos(p: String, c: Vector2, s: float, col: Color) -> void:
	var lw: float = max(1.2, s * 0.10)
	match p:
		"top":
			var pts := PackedVector2Array([c + Vector2(-0.34, -0.40) * s, c + Vector2(0.34, -0.40) * s,
				c + Vector2(0.30, 0.06) * s, c + Vector2(0.0, 0.42) * s, c + Vector2(-0.30, 0.06) * s])
			draw_colored_polygon(pts, col)
			draw_line(c + Vector2(0, -0.26) * s, c + Vector2(0, 0.22) * s, Color(0, 0, 0, 0.45), lw)
		"jg":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.08, -0.44) * s, c + Vector2(0.10, -0.44) * s,
				c + Vector2(0.05, 0.06) * s, c + Vector2(-0.05, 0.06) * s]), col)
			draw_line(c + Vector2(-0.26, 0.10) * s, c + Vector2(0.22, 0.06) * s, col, lw * 1.6)
			draw_line(c + Vector2(0.0, 0.10) * s, c + Vector2(-0.08, 0.42) * s, Color(col.darkened(0.4), 1.0), lw * 1.4)
		"mid":
			draw_colored_polygon(PackedVector2Array([c + Vector2(0.02, -0.44) * s, c + Vector2(0.32, 0.10) * s,
				c + Vector2(-0.28, 0.10) * s]), col)
			draw_line(c + Vector2(-0.40, 0.18) * s, c + Vector2(0.40, 0.18) * s, col, lw * 1.5)
			draw_circle(c + Vector2(0.14, -0.20) * s, max(1.0, s * 0.06), Color(1, 1, 1, 0.9))
		"ad":
			draw_arc(c + Vector2(-0.06, 0.0) * s, s * 0.36, -PI * 0.55, PI * 0.55, 10, col, lw * 1.4)
			draw_line(c + Vector2(-0.06, -0.34) * s, c + Vector2(-0.06, 0.34) * s, Color(1, 1, 1, 0.7), max(1.0, lw))
			draw_line(c + Vector2(-0.24, 0.0) * s, c + Vector2(0.34, 0.0) * s, col, max(1.0, lw * 1.2))
		"sup":
			_heart(c + Vector2(0, -0.02) * s, s * 0.34, col)
		_:
			draw_circle(c, s * 0.28, col)


func _pos_badge(p: String, c: Vector2, rad: float, al: float) -> void:
	if rad < 6.0:
		return
	var col: Color = POS[p].col
	draw_circle(c, rad + 1.2, Color(0, 0, 0, 0.55 * al))
	draw_circle(c, rad, Color(col.darkened(0.78), 0.95 * al))
	draw_arc(c, rad - 0.6, 0, TAU, 20, Color(col, 0.95 * al), 1.6)
	_icon_pos(p, c, rad * 1.45, Color(col.lightened(0.30), al))


func _icon_reward(k: String, c: Vector2, s: float, col: Color) -> void:
	match k:
		"gold":
			draw_circle(c, s * 0.40, col)
			draw_circle(c, s * 0.40, Color(0.35, 0.22, 0.02, 0.55), false, max(2.0, s * 0.05))
			draw_arc(c, s * 0.22, 0, TAU, 18, Color(0.35, 0.22, 0.02, 0.55), max(2.0, s * 0.05))
			draw_line(c + Vector2(0, -0.18) * s, c + Vector2(0, 0.18) * s, Color(0.35, 0.22, 0.02, 0.55), max(2.0, s * 0.05))
		"pick":
			_star(c, s * 0.46, col, 1.0)
			draw_circle(c, s * 0.12, Color(1, 1, 1, 0.85))
		"upfree":
			draw_colored_polygon(PackedVector2Array([c + Vector2(0, -0.44) * s, c + Vector2(0.36, -0.04) * s,
				c + Vector2(0.14, -0.04) * s, c + Vector2(0.14, 0.40) * s, c + Vector2(-0.14, 0.40) * s,
				c + Vector2(-0.14, -0.04) * s, c + Vector2(-0.36, -0.04) * s]), col)
		"freesum":
			draw_line(c + Vector2(0, -0.44) * s, c + Vector2(0, 0.44) * s, col, max(3.0, s * 0.13))
			draw_line(c + Vector2(-0.44, 0) * s, c + Vector2(0.44, 0) * s, col, max(3.0, s * 0.13))
		"life":
			_heart(c, s * 0.44, col)
		"joker":
			_star(c, s * 0.46, Color.from_hsv(0.92, 0.35, 1.0), 1.0)
			_star(c, s * 0.26, Color.WHITE, 0.95)
		"s6":
			_pos_badge(s6_pos, c, s * 0.40, 1.0)
		"s7":
			for dx in [-0.22, 0.10]:
				draw_colored_polygon(PackedVector2Array([c + Vector2(dx - 0.12, -0.34) * s, c + Vector2(dx + 0.20, 0) * s, c + Vector2(dx - 0.12, 0.34) * s]), col)
		"s8":
			draw_arc(c, s * 0.40, 0, TAU, 28, col, max(3.0, s * 0.07))
			draw_arc(c, s * 0.22, 0, TAU, 22, col, max(3.0, s * 0.07))
			draw_circle(c, s * 0.08, col)
		"s9":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.34, -0.36) * s, c + Vector2(0.34, -0.36) * s, c + Vector2(0.30, 0.10) * s, c + Vector2(0, 0.42) * s, c + Vector2(-0.30, 0.10) * s]), col)
			draw_line(c + Vector2(0.06, -0.40) * s, c + Vector2(-0.10, 0.0) * s, Color(0.1, 0.1, 0.1), max(3.0, s * 0.07))
			draw_line(c + Vector2(-0.10, 0.0) * s, c + Vector2(0.08, 0.40) * s, Color(0.1, 0.1, 0.1), max(3.0, s * 0.07))
		"s10":
			draw_line(c + Vector2(0, -0.40) * s, c + Vector2(0, 0.28) * s, col, max(4.0, s * 0.12))
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.26, 0.14) * s, c + Vector2(0.26, 0.14) * s, c + Vector2(0, 0.44) * s]), col)
		"s11":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-0.40, 0.26) * s, c + Vector2(-0.40, -0.24) * s, c + Vector2(-0.18, 0.0) * s, c + Vector2(0, -0.36) * s,
				c + Vector2(0.18, 0.0) * s, c + Vector2(0.40, -0.24) * s, c + Vector2(0.40, 0.26) * s]), col)
		"s12", "s13", "s14":
			draw_circle(c + Vector2(-0.08, 0.04) * s, s * 0.30, col)
			draw_circle(c + Vector2(-0.08, 0.04) * s, s * 0.30, Color(0.35, 0.22, 0.02, 0.55), false, max(2.0, s * 0.05))
			var sym := "+1" if k == "s12" else ("%" if k == "s13" else "+%")
			_text(c + Vector2(-0.38, 0.16) * s, sym, int(s * 0.30), Color(0.35, 0.22, 0.02), s * 0.6, false)
			if k == "s13":
				draw_circle(c + Vector2(0.22, -0.20) * s, s * 0.16, col.lightened(0.25))
		"s15":
			draw_colored_polygon(PackedVector2Array([c + Vector2(0.06, -0.44) * s, c + Vector2(-0.24, 0.06) * s, c + Vector2(0.0, 0.06) * s,
				c + Vector2(-0.08, 0.44) * s, c + Vector2(0.26, -0.08) * s, c + Vector2(0.02, -0.08) * s]), col)
		_:
			if k.begins_with("g"):
				# 도박 — 주사위
				var rr := Rect2(c - Vector2(0.36, 0.36) * s, Vector2(0.72, 0.72) * s)
				_rrect(rr, col, int(s * 0.12))
				var pip := [[0.0, 0.0]] if k in ["g1", "g5"] else [[-0.18, -0.18], [0.18, 0.18], [0.0, 0.0]]
				if k in ["g2", "g6"]:
					pip = [[-0.18, -0.18], [0.18, -0.18], [-0.18, 0.18], [0.18, 0.18]]
				for q in pip:
					draw_circle(c + Vector2(float(q[0]), float(q[1])) * s, s * 0.07, Color.WHITE)
			else:
				draw_circle(c, s * 0.30, col)
func _rrect(r: Rect2, c: Color, rad: int = 8, bd: Color = Color(0, 0, 0, 0), bw: int = 0,
		ktl: int = -1, ktr: int = -1, kbl: int = -1, kbr: int = -1) -> void:
	# 같은 모양은 만들어 둔 상자를 다시 쓴다 — 매번 속성을 바꾸면 상자가 바뀜 알림을 쏴서 느리다(2026-12-14 끊김)
	var key := Vector4i(c.to_rgba32(), bd.to_rgba32(), rad | (bw << 8), (ktl + 1) | ((ktr + 1) << 8) | ((kbl + 1) << 16) | ((kbr + 1) << 24))
	var sb: StyleBoxFlat = sb_cache.get(key)
	if sb == null:
		if sb_cache.size() > 2048:
			sb_cache.clear()
		sb = StyleBoxFlat.new()
		sb.bg_color = c
		sb.border_color = bd
		sb.set_border_width_all(bw)
		sb.corner_radius_top_left = rad if ktl < 0 else ktl
		sb.corner_radius_top_right = rad if ktr < 0 else ktr
		sb.corner_radius_bottom_left = rad if kbl < 0 else kbl
		sb.corner_radius_bottom_right = rad if kbr < 0 else kbr
		sb_cache[key] = sb
	cv.draw_style_box(sb, r)


func _star(c: Vector2, rad: float, col: Color, al: float) -> void:
	if rad <= 0.5 or al <= 0.01:
		return
	var pts := PackedVector2Array()
	for i in range(8):
		var ang: float = -PI * 0.5 + float(i) * TAU / 8.0
		var rr: float = rad if i % 2 == 0 else rad * 0.30
		pts.append(c + Vector2(cos(ang), sin(ang)) * rr)
	draw_colored_polygon(pts, Color(col, al))


func _spark(p: Vector2, c: Color, n: int = 5) -> void:
	if sparks.size() > 90:
		return
	sparks.append({"p": p, "c": c, "t": 0.26, "t0": 0.26, "n": n, "sd": float(sparks.size()) * 1.7})


func _ring(p: Vector2, r0: float, rmax: float, t: float, c: Color, w: float = 4.0) -> void:
	if rings.size() > 90:
		return
	rings.append({"p": p, "r": r0, "max": rmax, "t": t, "c": c, "w": w})


func _draw_sparks() -> void:
	for s in sparks:
		var k: float = 1.0 - float(s.t) / float(s.t0)
		var al: float = clamp(float(s.t) / float(s.t0), 0.0, 1.0)
		var c: Color = s.c
		for i in range(int(s.n)):
			var ang: float = float(i) * TAU / float(s.n) + float(s.sd)
			var dv := Vector2(cos(ang), sin(ang))
			var d0: float = 5.0 + 15.0 * k
			draw_line(s.p + dv * d0, s.p + dv * (d0 + 3.0 + 10.0 * (1.0 - k)), Color(c, al * 0.9), 3.0 * (1.0 - k) + 1.0)
		draw_circle(s.p, 7.0 * (1.0 - k) + 1.0, Color(1, 1, 1, al * 0.45))


# 버프·보상용 벡터 아이콘: 검/번개/조준경/금화
func _icon_buff(k: String, c: Vector2, s: float, col: Color) -> void:
	var lw: float = max(1.5, s * 0.11)
	match k:
		"atk":
			draw_line(c + Vector2(-0.34, 0.38) * s, c + Vector2(0.24, -0.20) * s, col, lw * 1.4)
			draw_colored_polygon(PackedVector2Array([c + Vector2(0.30, -0.46) * s, c + Vector2(0.46, -0.26) * s, c + Vector2(0.16, -0.22) * s]), col)
			draw_line(c + Vector2(-0.46, 0.16) * s, c + Vector2(-0.12, 0.50) * s, col, lw * 1.3)
			draw_circle(c + Vector2(-0.42, 0.44) * s, max(1.2, s * 0.10), col)
		"spd":
			draw_colored_polygon(PackedVector2Array([c + Vector2(0.06, -0.52) * s, c + Vector2(0.40, -0.52) * s,
				c + Vector2(0.06, -0.04) * s, c + Vector2(0.34, -0.04) * s, c + Vector2(-0.26, 0.52) * s,
				c + Vector2(-0.02, 0.02) * s, c + Vector2(-0.32, 0.02) * s]), col)
		"rng":
			draw_arc(c, s * 0.30, 0, TAU, 18, col, lw)
			draw_circle(c, max(1.2, s * 0.10), col)
			for i in range(4):
				var dv := Vector2(cos(float(i) * PI * 0.5), sin(float(i) * PI * 0.5))
				draw_line(c + dv * s * 0.38, c + dv * s * 0.52, col, lw)
		"gold":
			draw_circle(c, s * 0.34, col)
			draw_arc(c, s * 0.20, 0, TAU, 14, Color(0, 0, 0, 0.32), lw)


# 치킨 다리 — 갈색 살 + 흰 뼈
func _drumstick(p: Vector2, sz: float, rot: float, al: float = 1.0) -> void:
	var dv := Vector2(cos(rot), sin(rot))
	var bone := p - dv * sz * 0.9
	draw_line(p, bone, Color(0.97, 0.95, 0.88, al), sz * 0.32)
	draw_circle(bone - dv.orthogonal() * sz * 0.16, sz * 0.2, Color(0.97, 0.95, 0.88, al))
	draw_circle(bone + dv.orthogonal() * sz * 0.16, sz * 0.2, Color(0.97, 0.95, 0.88, al))
	draw_circle(p + dv * sz * 0.15, sz * 0.55, Color(0.78, 0.45, 0.16, al))
	draw_circle(p + dv * sz * 0.05 - dv.orthogonal() * sz * 0.14, sz * 0.2, Color(0.95, 0.66, 0.3, al))


# 피클 기획서 능력 연출 — 우거 그림자 · 겨울 흐접새우 · 태양 치킨
func _draw_specials() -> void:
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		if float(t.get("sdw", 0.0)) > 0.0:
			var sp: Vector2 = t.get("sdp", cell_rect(i).get_center())
			var al: float = clamp(float(t.sdw) * 2.0, 0.0, 1.0)
			var bob := sin(t_play * 6.0 + float(i)) * 3.0
			var q := sp + Vector2(0, bob)
			draw_circle(q + Vector2(0, 18), 16.0, Color(0, 0, 0, 0.25 * al))
			draw_circle(q, 19.0, Color(0.12, 0.05, 0.22, 0.85 * al))
			draw_arc(q, 21.0, 0, TAU, 24, Color(0.6, 0.42, 1.0, 0.9 * al), 3.0)
			draw_line(q + Vector2(-11, -3), q + Vector2(-3, -1), Color(1.0, 0.3, 0.3, al), 3.0)
			draw_line(q + Vector2(3, -1), q + Vector2(11, -3), Color(1.0, 0.3, 0.3, al), 3.0)
		if float(t.get("ckb", 0.0)) > 0.0:
			var r := cell_rect(i)
			_drumstick(Vector2(r.end.x - 14.0, r.position.y + 38.0), 12.0, -0.8 + sin(t_play * 4.0) * 0.2,
				clamp(float(t.ckb) * 2.0, 0.0, 1.0))
	var stx: Texture2D = tex.get("hero_brj")
	for al2 in allies:
		var ln: int = int(al2.ln)
		if ln >= lanes.size():
			continue
		var p := lane_pos(ln, float(al2.d))
		var hop: float = abs(sin(float(al2.t) * 12.0)) * 6.0
		var sz := 46.0
		draw_circle(p + Vector2(0, 14), 14.0, Color(0, 0, 0, 0.25))
		if stx:
			var rr := Rect2(p.x - sz * 0.5, p.y - sz * 0.6 - hop, sz, sz)
			draw_texture_rect(stx, rr, false)
		else:
			draw_circle(p, 16.0, Color("#ff8a6a"))
	for ts in tosses:
		var k: float = 1.0 - float(ts.t) / float(ts.t0)
		var pp: Vector2 = ts.a.lerp(ts.b, k) + Vector2(0, -sin(k * PI) * 46.0)
		_drumstick(pp, 10.0, k * TAU * 1.5)


func _draw_shot(s) -> void:
	var sz: float = float(s.get("sz", 1.0))
	if s.card != "":
		var rc: Color = BAD if s.card == "red" else GOLD
		_rrect(Rect2(s.p - Vector2(10, 14), Vector2(20, 28)), rc, 4, INK, 2)
		return
	var v: Vector2 = s.get("v", Vector2.ZERO)
	var col: Color = s.col
	var st: String = s.get("st", "")
	if st != "":
		_draw_shot_st(s, st, v, col, sz)
		return
	var hist: Array = s.get("hist", [])
	# 잔상 꼬리 — 지나온 자리를 굵게 칠한다
	for k in range(hist.size()):
		var t2: float = float(k + 1) / float(max(hist.size(), 1))
		var prev: Vector2 = hist[k - 1] if k > 0 else s.p
		draw_line(prev, hist[k], Color(col, 0.32 * t2), 15.0 * sz * t2)
		draw_line(prev, hist[k], Color(col.lightened(0.30), 0.85 * t2), 6.5 * sz * t2)
	if v != Vector2.ZERO:
		draw_line(s.p - v * 34.0 * sz, s.p, Color(col, 0.24), 17.0 * sz)
		draw_line(s.p - v * 22.0 * sz, s.p, Color(col, 0.70), 8.0 * sz)
		draw_line(s.p - v * 14.0 * sz, s.p, Color(col.lightened(0.55), 0.95), 3.4 * sz)
	# 발광 + 흰 코어
	draw_circle(s.p, 15.0 * sz, Color(col, 0.18))
	draw_circle(s.p, 8.6 * sz, Color(col.lightened(0.42), 0.62))
	draw_circle(s.p, 4.6 * sz, Color(1, 1, 1, 1.0))


# 포물선 탄은 그리는 자리만 위로 띄운다(맞는 판정·추적은 그대로 s.p)
func _shot_dp(s) -> Vector2:
	var st: String = s.get("st", "")
	if not (st in LOB_ST):
		return s.p
	var e = _enemy(s.to)
	var d0: float = maxf(float(s.get("d0", 1.0)), 1.0)
	var rem: float = epos(e).distance_to(s.p) if e != null else 0.0
	var pr: float = clampf(1.0 - rem / d0, 0.0, 1.0)
	return s.p + Vector2(0, -1) * sin(PI * pr) * minf(70.0, d0 * 0.32)


func _draw_shot_st(s, st: String, v: Vector2, col: Color, sz: float) -> void:
	var p := _shot_dp(s)
	var age: float = float(s.get("age", 0.0))
	if v == Vector2.ZERO:
		v = Vector2.RIGHT
	var nv := Vector2(-v.y, v.x)
	match st:
		"bullet":  # 짧고 빠른 탄 — 꼬리 한 줄 + 흰 심
			draw_line(p - v * 22.0 * sz, p, Color(col.lightened(0.3), 0.8), 5.0 * sz)
			draw_circle(p, 3.6 * sz, Color(1, 1, 0.95))
		"tracer":  # 저격 예광 — 길고 가는 흰 줄
			draw_line(p - v * 70.0, p, Color(col, 0.45), 9.0)
			draw_line(p - v * 70.0, p, Color(1, 1, 1, 0.95), 3.0)
		"arrow":  # 화살 — 자루 + 촉
			draw_line(p - v * 34.0, p - v * 6.0, Color(col.lightened(0.35), 0.95), 4.0)
			draw_colored_polygon(PackedVector2Array([p + v * 10.0, p - v * 6.0 + nv * 7.0, p - v * 6.0 - nv * 7.0]), Color(1, 1, 0.95))
		"orb", "fire", "acid":  # 던지는 구슬 — 지나온 자리에 점점이 잔상
			var oc := col
			if st == "fire":
				oc = Color("#ff7a2a").lerp(Color("#ffd23a"), 0.5 + 0.5 * sin(age * 40.0))
			elif st == "acid":
				oc = Color("#9be64a")
			var hist: Array = s.get("hist", [])
			for k in range(0, hist.size(), 2):
				var t2: float = float(k + 1) / float(max(hist.size(), 1))
				draw_circle(hist[k], 6.0 * sz * t2, Color(oc, 0.45 * t2))
			draw_circle(p, 14.0 * sz, Color(oc, 0.25))
			draw_circle(p, 8.5 * sz, Color(oc.lightened(0.35), 0.85))
			draw_circle(p, 4.0 * sz, Color(1, 1, 0.95))
		"bolt":  # 번개 — 지그재그 한 토막
			var a0 := p - v * 34.0
			var pts := PackedVector2Array([a0, a0 + v * 11.0 + nv * 7.0, a0 + v * 22.0 - nv * 7.0, p])
			draw_polyline(pts, Color(col, 0.45), 8.0)
			draw_polyline(pts, Color(0.92, 0.96, 1.0), 2.6)
		"blade":  # 회전하는 초승달 칼날
			var r0 := age * 22.0
			draw_arc(p, 12.0 * sz, r0, r0 + PI * 1.2, 10, Color(col.lightened(0.3), 0.9), 5.0 * sz)
			draw_arc(p, 12.0 * sz, r0 + 0.3, r0 + PI * 1.0, 8, Color(1, 1, 1, 0.95), 2.0)
		"rock":  # 굴러가는 돌덩이
			var r1 := age * 9.0
			var q := PackedVector2Array()
			for k in range(5):
				var ang := r1 + float(k) * TAU / 5.0
				q.append(p + Vector2(cos(ang), sin(ang)) * (10.0 if k % 2 == 0 else 8.0) * sz)
			draw_colored_polygon(q, col.darkened(0.15))
			q.append(q[0])
			draw_polyline(q, INK, 2.0)
		"ice":  # 길쭉한 얼음 조각
			draw_line(p - v * 26.0, p, Color(0.75, 0.92, 1.0, 0.4), 4.0)
			draw_colored_polygon(PackedVector2Array([p + v * 12.0, p + nv * 5.0, p - v * 10.0, p - nv * 5.0]), Color(0.82, 0.96, 1.0))
		"star":  # 돌며 반짝이는 별
			var r2 := age * 8.0
			var d1 := Vector2(cos(r2), sin(r2)) * 11.0
			var d2 := d1.rotated(PI * 0.5)
			draw_line(p - d1, p + d1, Color(col.lightened(0.5), 0.95), 3.0)
			draw_line(p - d2, p + d2, Color(col.lightened(0.5), 0.95), 3.0)
			draw_circle(p, 4.0, Color(1, 1, 0.9))
		"coin":  # 금화 — 납작해졌다 펴지며 돈다
			var w := absf(cos(age * 14.0))
			draw_circle(p, 7.5, Color("#c99a1e"))
			draw_line(p - Vector2(0, 6.5), p + Vector2(0, 6.5), GOLD.lightened(0.3), 3.0 + 9.0 * w)
		"heart":  # 하트
			var hc := Color("#ff6fae")
			draw_circle(p + Vector2(-4.5, -2.0), 5.5, hc)
			draw_circle(p + Vector2(4.5, -2.0), 5.5, hc)
			draw_colored_polygon(PackedVector2Array([p + Vector2(-9.8, 0.0), p + Vector2(9.8, 0.0), p + Vector2(0, 10.0)]), hc)
		"dice":  # 롤체 — 색이 돌아가는 주사위
			var dc := Color.from_hsv(fmod(age * 2.5, 1.0), 0.65, 1.0)
			var r3 := age * 10.0
			var sq := PackedVector2Array()
			for k in range(4):
				var ang := r3 + float(k) * TAU / 4.0 + PI * 0.25
				sq.append(p + Vector2(cos(ang), sin(ang)) * 9.0)
			draw_colored_polygon(sq, Color(1, 1, 1))
			sq.append(sq[0])
			draw_polyline(sq, dc, 2.5)
			draw_circle(p, 2.4, dc)
		_:
			draw_circle(p, 8.0 * sz, Color(col.lightened(0.42), 0.8))
			draw_circle(p, 4.0 * sz, Color(1, 1, 1))


func _draw_beams() -> void:
	for b in beams:
		var al: float = clamp(float(b.t) / max(float(b.get("t0", 0.2)), 0.001), 0.0, 1.0)
		var pts: PackedVector2Array = b.pts
		if pts.size() < 2:
			continue
		var w: float = float(b.get("w", 3.0))
		var c: Color = b.c
		var wide: bool = bool(b.get("beam", false))
		for i in range(pts.size() - 1):
			draw_line(pts[i], pts[i + 1], Color(c, (0.45 if wide else 0.26) * al), w * (3.0 if wide else 2.2))
		for i in range(pts.size() - 1):
			draw_line(pts[i], pts[i + 1], Color(c.lightened(0.30), 0.95 * al), w)
		for i in range(pts.size() - 1):
			draw_line(pts[i], pts[i + 1], Color(1, 1, 1, 0.85 * al), w * 0.38)
		if bool(b.get("ice", false)):
			var tip: Vector2 = pts[pts.size() - 1]
			draw_circle(tip, 3.4, Color(0.80, 0.95, 1.0, al))
			draw_arc(tip, 6.5, 0, TAU, 10, Color(0.75, 0.92, 1.0, 0.7 * al), 1.6)


func _draw_muzzles() -> void:
	for m in muzzles:
		var k: float = float(m.t) / max(float(m.t0), 0.001)
		var p: Vector2 = m.p
		var c: Color = m.c
		var rr: float = float(m.r) * (0.55 + 0.45 * (1.0 - k))
		draw_circle(p, rr * 0.60, Color(c, 0.25 * k))
		draw_circle(p, rr * 0.34, Color(c.lightened(0.5), 0.55 * k))
		draw_circle(p, rr * 0.17, Color(1, 1, 1, 0.95 * k))
		draw_arc(p, 6.0 + rr * 1.15 * (1.0 - k), 0, TAU, 22, Color(c, 0.75 * k), 2.5)
		for i in range(3):
			var ang: float = (float(i) - 1.0) * 0.55
			var dv: Vector2 = m.v.rotated(ang)
			draw_line(p + dv * 5.0, p + dv * (12.0 + 12.0 * (1.0 - k)), Color(c.lightened(0.45), 0.85 * k), 2.5)


func _draw_floats() -> void:
	for f in floats:
		var ui: bool = f.get("ui", false)
		var fp: Vector2 = f.p if ui else w2s(f.p)
		if not ui and not map_r().has_point(fp):
			continue
		if f.has("line"):
			var fl: Vector2 = f.line if ui else w2s(f.line)
			draw_line(fp, fl, Color(0.72, 0.88, 1.0, 0.80), 3.0)
			draw_circle(fp, 3.0, Color(0.85, 0.95, 1.0))
			draw_circle(fl, 3.5, Color(0.85, 0.95, 1.0))
			continue
		if f.s == "":
			continue
		var al: float = clamp(float(f.t) * 2.2, 0.0, 1.0)
		var fs: int = int(f.get("fs", 24))
		var tw: float = font.get_string_size(f.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var bw: float = tw + 22.0
		var bh: float = fs + 11.0
		var r := Rect2(fp.x - bw * 0.5, fp.y - bh * 0.5, bw, bh)
		_rrect(r, Color(0.04, 0.05, 0.03, 0.80 * al), 9, Color(f.c, 0.75 * al), 2)
		_text(Vector2(r.position.x, r.position.y + fs + 1.0), f.s, fs, Color(f.c.lightened(0.25), al), bw)


func _draw_boss_banner() -> void:
	var bt: float = float(banner.get("t", 0.0))
	if bt <= 0.0:
		return
	var el: float = 2.9 - bt
	var ik: float = clamp(el / 0.45, 0.0, 1.0)
	var ok2: float = clamp(bt / 0.55, 0.0, 1.0)
	var al: float = min(ik, ok2)
	var y: float = lerp(-124.0, 0.0, 1.0 - pow(1.0 - ik, 3.0))
	var h := 116.0
	draw_rect(Rect2(-10, y - 8, W + 20, h + 16), Color(0, 0, 0, 0.32 * al))
	_rrect(Rect2(0, y, W, h), Color(0.34, 0.04, 0.08, 0.95 * al), 0, Color(BAD, al), 3)
	for k in range(10):
		var x0: float = -50.0 + float(k) * 86.0
		draw_colored_polygon(PackedVector2Array([Vector2(x0, y + h), Vector2(x0 + 34.0, y + h),
			Vector2(x0 + 74.0, y), Vector2(x0 + 40.0, y)]), Color(1, 1, 1, 0.035 * al))
	var tx: Texture2D = tex.get(String(banner.get("img", "")))
	if tx:
		_rrect(Rect2(16, y + 24, 68, 68), Color(0, 0, 0, 0.45 * al), 8, Color(BAD, 0.5 * al), 2)
		draw_texture_rect(tx, Rect2(20, y + 28, 60, 60), false, Color(1, 1, 1, al))
	var nm: String = String(banner.get("nm", ""))
	var gtag := "관문 보스 · 통과 시 패배" if bool(banner.get("gate", false)) else "WARNING · 보스 등장"
	_text(Vector2(100, y + 48), gtag, 20, Color(1, 0.86, 0.36, al), 340, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(100, y + 88), nm, _fit(nm, 480.0, 32), Color(1, 1, 1, al), 490, true, HORIZONTAL_ALIGNMENT_LEFT)
	var bgn: String = _boss_gk_nm(int(banner.get("w", 0)))
	if bgn != "":
		var gs: String = "기믹 · " + bgn
		_rrect(Rect2(448, y + 24, 180, 32), Color(1, 0.86, 0.36, 0.16 * al), 8, Color(1, 0.86, 0.36, 0.72 * al), 1)
		_text(Vector2(448, y + 47), gs, _fit(gs, 166.0, 18), Color(1, 0.93, 0.60, al), 180)
	var wc := Vector2(W - 54, y + h * 0.5)
	draw_colored_polygon(PackedVector2Array([wc + Vector2(0, -26), wc + Vector2(28, 22), wc + Vector2(-28, 22)]), Color(1, 0.86, 0.36, al))
	_text(wc + Vector2(-28, 15), "!", 24, Color(0.30, 0.03, 0.06, al), 56)


# ── 그리기 ──
func _draw_watch_stats(x: float, y: float, w: float) -> void:
	if watch_snap.is_empty():
		_text(Vector2(x, y + 24.0), "화면 정보를 받는 중…", 22, Color(1, 1, 1, 0.72), w, false, HORIZONTAL_ALIGNMENT_LEFT)
		return
	var sw := int(watch_snap.get("w", 0))
	var sl := int(watch_snap.get("l", 0))
	var sg := int(watch_snap.get("g", 0))
	var sk := int(watch_snap.get("k", 0))
	var sts := String(watch_snap.get("st", "play"))
	var s := "WAVE %d/%d · 목숨 %d · 금화 %d · 처치 %d" % [max(sw, 1), WAVES, sl, sg, sk]
	_text(Vector2(x, y + 24.0), s, _fit(s, w, 24), Color.WHITE, w, false, HORIZONTAL_ALIGNMENT_LEFT)
	if sts == "lose":
		_text(Vector2(x, y + 54.0), "탈락 — 이 화면은 마지막으로 남긴 화면이에요", 18, BAD, w, false, HORIZONTAL_ALIGNMENT_LEFT)
	elif sts == "win":
		_text(Vector2(x, y + 54.0), "클리어!", 18, GOLD, w, false, HORIZONTAL_ALIGNMENT_LEFT)
	elif sts == "reward" or sts == "pick":
		_text(Vector2(x, y + 54.0), "보상 고르는 중…", 18, Color(1, 1, 1, 0.7), w, false, HORIZONTAL_ALIGNMENT_LEFT)


# 👁 다른 참가자 화면 관전 — 그 사람이 sync 로 올린 스냅샷을 같은 시드의 지도 위에 그대로 그린다(내 타워는 그리지 않고 조작도 막는다)
func _draw_watch(vs: Vector2) -> void:
	var tf := Transform2D(0.0, Vector2(cam_s, cam_s), 0.0, view_o() - Vector2(cam_x, cam_y) * cam_s)
	draw_set_transform_matrix(tf)
	if not watch_snap.is_empty():
		var ts = watch_snap.get("ts", [])
		if typeof(ts) == TYPE_ARRAY:
			for it in ts:
				if typeof(it) != TYPE_ARRAY or it.size() < 3:
					continue
				var ci := int(it[0])
				if ci < 0 or ci >= n_cells():
					continue
				var hdk := String(it[3]) if it.size() > 3 else ""
				if hdk != "" and not HIDDEN.has(hdk):
					continue
				var jk := bool(int(it[4]) == 1) if it.size() > 4 else false
				var mi := int(it[1])
				if hdk == "" and not jk and (mi < 0 or mi >= members.size()):
					continue
				var ft := {"m": mi, "s": int(it[2]), "hd": hdk, "jk": jk, "tm": int(it[5]) if it.size() > 5 else 0,
					"lk": bool(int(it[6]) == 1) if it.size() > 6 else false, "mode": int(it[7]) if it.size() > 7 else 0,
					"pop": 0.0, "rec": 0.0, "rd": Vector2.ZERO, "gk": 0, "bub": 0.0, "cd": 0.0, "n": 0, "grow": false}
				_draw_tile(ft, cell_rect(ci), 1.0, -1)
		var es = watch_snap.get("es", [])
		if typeof(es) == TYPE_ARRAY:
			for it in es:
				if typeof(it) != TYPE_ARRAY or it.size() < 6:
					continue
				var ew := clampi(int(it[4]), 1, WAVES)
				var bb := int(it[3]) == 1 and BOSSES.has(ew)
				var fl := int(it[6]) if it.size() > 6 else 0
				var fe := {"id": -1, "d": float(it[0]), "ln": int(it[1]) % 2, "r": float(it[2]), "boss": bb, "w": ew,
					"hp": float(it[5]), "mhp": 100.0, "sp": 0.0, "armor": 0.0, "sh": 0.0, "slow": 0.0, "stun": 0.0, "charm": 0.0,
					"bt": 0.0, "flash": 0.0, "enr": (fl & 2) != 0, "shield": 1.0 if (fl & 4) != 0 else 0.0,
					"dash": 1.0 if (fl & 8) != 0 else 0.0, "gate": (fl & 1) != 0}
				_draw_enemy(fe)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 관전 HUD — 내 화면 HUD 대신 이 참가자의 웨이브·목숨·골드를 보여 준다
	var wn := watch_who if watch_who != "" else "?"
	if wmap:
		draw_rect(Rect2(0, 0, SIDE_W, H), Color(0.05, 0.07, 0.06, 0.98))
		_text(Vector2(SX, 46), "관전 중", 26, Color("#8fe0ff"), -1, true, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(SX, 92), wn, _fit(wn, SIDE_W - SX * 2.0, 36), GOLD, SIDE_W - SX * 2.0, true, HORIZONTAL_ALIGNMENT_LEFT)
		_draw_watch_stats(SX, 126.0, SIDE_W - SX * 2.0)
		_text(Vector2(SX, 520), "왼쪽 지도가 이 참가자의 화면이에요", 17, Color(1, 1, 1, 0.72), SIDE_W - SX * 2.0, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(SX, 552), "관전 중에는 타워를 조작할 수 없어요", 15, Color(1, 1, 1, 0.55), SIDE_W - SX * 2.0, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(SX, 584), "상대 닉네임을 다시 누르거나 아래 버튼으로 돌아가요", 14, Color(1, 1, 1, 0.45), SIDE_W - SX * 2.0, false, HORIZONTAL_ALIGNMENT_LEFT)
	else:
		draw_rect(Rect2(0, 0, W, MAP_T), Color(0.05, 0.08, 0.07, 0.97))
		_text(Vector2(20, 48), "관전 중", 24, Color("#8fe0ff"), -1, true, HORIZONTAL_ALIGNMENT_LEFT)
		var wn2 := "%s 화면" % wn
		_text(Vector2(120, 48), wn2, _fit(wn2, W - 140.0, 26), GOLD, W - 140.0, true, HORIZONTAL_ALIGNMENT_LEFT)
		_draw_watch_stats(20.0, 68.0, W - 40.0)
		draw_rect(Rect2(0, MAP_B, W, H - MAP_B), Color(0.05, 0.08, 0.07, 0.97))
		_text(Vector2(0, MAP_B + 40), "관전 중에는 내 타워를 조작할 수 없어요", 22, Color(1, 1, 1, 0.65), W)
	var br := r_watch_back()
	_btn(br, Color(0.12, 0.22, 0.28, 0.98), Color("#8fe0ff"))
	_text(Vector2(br.position.x, br.position.y + br.size.y * 0.5 + 11.0), "← 내 화면으로 돌아가기", 30 if br.size.y < 90 else 34, Color.WHITE, br.size.x, true)


func _draw() -> void:
	var vs := get_viewport_rect().size
	if _is_watch_view():
		_draw_watch(vs)
		return
	_calc_merge_marks()
	# 바탕·지도·칸 바닥은 map_layer 가 한 번 그려 둔 것(_draw_map_layer) — 여기선 움직이는 것만
	draw_set_transform(view_o() - Vector2(cam_x, cam_y) * cam_s, 0.0, Vector2(cam_s, cam_s))
	_draw_map_live()
	for z in zones:
		var za: float = clamp(z.t, 0.0, 1.0)
		if z.get("hz", false):   # 사건의 지평선 — 보라 우리
			draw_circle(z.p, z.r, Color(0.45, 0.2, 0.8, 0.20 * za))
			draw_arc(z.p, z.r, 0, TAU, 40, Color(0.78, 0.55, 1.0, 0.85 * za), 5.0)
			draw_arc(z.p, z.r * 0.82, t_play * 2.0, t_play * 2.0 + PI * 1.4, 20, Color(0.9, 0.75, 1.0, 0.6 * za), 2.5)
			continue
		draw_circle(z.p, z.r, Color(1.0, 0.45, 0.1, 0.18 * za))
		draw_arc(z.p, z.r, 0, TAU, 28, Color(1.0, 0.55, 0.2, 0.5 * za), 2.0)
	_draw_cells()
	_draw_specials()
	_draw_buff_links()
	for e in enemies:
		_draw_enemy(e)
	_draw_target_mark()
	for r in rings:
		var ra: float = clamp(r.t * 4.0, 0.0, 1.0) * float(r.get("al", 1.0))
		draw_arc(r.p, r.r, 0, TAU, 32, Color(r.c, ra), float(r.get("w", 4.0)))
		draw_arc(r.p, r.r * 0.62, 0, TAU, 24, Color(r.c.lightened(0.35), ra * 0.55), 2.0)
	_draw_beams()
	_draw_sparks()
	_draw_muzzles()
	for s in shots:
		if s.delay > 0.0:
			continue
		_draw_shot(s)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 지도 밖으로 삐져나온 그림 가리기
	if wmap:
		var mr := map_r()
		draw_rect(Rect2(-position.x, -position.y, vs.x, mr.position.y + position.y), Color("#22331f"))
		draw_rect(Rect2(-position.x, mr.end.y, vs.x, vs.y), Color("#22331f"))
		draw_rect(Rect2(-position.x, -position.y, mr.position.x + position.x, vs.y), Color("#22331f"))
		draw_rect(Rect2(mr.end.x, -position.y, vs.x, vs.y), Color("#1d2c1a"))
		draw_line(Vector2(mr.end.x + 1.0, -position.y), Vector2(mr.end.x + 1.0, vs.y), Color(1, 1, 1, 0.10), 2.0)
		_rrect(mr.grow(2.0), Color(0, 0, 0, 0), 14, Color(1, 1, 1, 0.14), 2)
	else:
		draw_rect(Rect2(-position.x, -position.y, vs.x, MAP_T + position.y), Color("#22331f"))
		draw_rect(Rect2(-position.x, MAP_B, vs.x, vs.y), Color("#22331f"))
	if state != "title" and not wmap:
		_draw_scroll()
	if wmap:
		_draw_hud_wide()
	else:
		_draw_hud()
		if syn_open:
			_draw_syn_panel()
		if rec_open:
			_draw_rec_panel()
		if mis_open:
			_draw_mis_panel()
		if dps_open:
			_draw_dps_panel()
	_draw_bottom()
	_draw_floats()
	_draw_bubbles()
	if drag_from >= 0 and dragging and cells[drag_from] != null:
		_draw_merge_guides()
		var dr := Rect2(drag_pos - Vector2(PAD_W, PAD_H) * 0.5 * cam_s, Vector2(PAD_W, PAD_H) * cam_s)
		_draw_tile(cells[drag_from], dr, 0.85, -1)
	var pop := _any_pop()
	if wmap and state == "play":
		var sel_ok := sel_cell >= 0 and cells[sel_cell] != null
		if not sel_ok or WR_INFO_Y + _winfo_h(sel_cell) < _dps_mini_rect().position.y - 8.0:
			_draw_dps_mini()
		if sel_ok and not pop:
			_draw_info_wide(sel_cell)
	elif sel_cell >= 0 and cells[sel_cell] != null and state == "play" and not pop:
		_draw_info(sel_cell)
	if wmap and state == "play":
		_draw_aecall_btn()
		_draw_auto_btn()
	# 지도 위 가운데에 얹는 것(보스 경보·튜토리얼·알림) — 가로는 지도 한가운데 위쪽
	draw_set_transform(_mapui_o(), 0.0, Vector2.ONE)
	if state == "play" and tut >= 0 and not (pop or paused):
		_draw_tut()
	var bk := _banner_k()   # 보스 경보·알림은 튜토리얼 위에(가로는 키워서 겹친다)
	draw_set_transform(_mapui_o() + Vector2(W * 0.5 * (1.0 - bk), 0.0), 0.0, Vector2(bk, bk))
	_draw_boss_banner()
	_draw_cutin()
	_draw_toasts()
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if state == "play" and tut >= 0 and not (pop or paused):
		_tut_ring()
	# 가로: 설명 창은 화면 가운데 팝업
	if wmap and pop and state == "play":
		draw_set_transform(modal_o, 0.0, Vector2.ONE)
		_dim(0.45)
		if syn_open:
			_draw_syn_panel()
		if rec_open:
			_draw_rec_panel()
		if mis_open:
			_draw_mis_panel()
		if dps_open:
			_draw_dps_panel()
		if help_open:
			_draw_legend()
		if info_pop >= 0 and cells[info_pop] != null:
			info_nobtn = true
			_draw_info(info_pop)
			info_nobtn = false
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_set_transform(modal_o, 0.0, Vector2.ONE)
	if state == "play" and paused:
		_dim(0.62)
		if net_lost:
			_text(Vector2(0, H * 0.5 - 20), "방 연결이 끊겼습니다", 52, BAD.lightened(0.25), W, true)
			_text(Vector2(0, H * 0.5 + 62), "봇 서버가 다시 시작됐거나 방이 사라져 대결을 이어갈 수 없어요", 24, Color(1, 1, 1, 0.88), W)
			_text(Vector2(0, H * 0.5 + 110), "로비로 돌아가기 버튼을 눌러 주세요", 28, Color("#8fe0ff"), W, true)
		else:
			_text(Vector2(0, H * 0.5 - 20), "일시정지", 56, Color.WHITE, W, true)
			var pc := Vector2(W * 0.5, H * 0.5 + 70.0)
			draw_circle(pc, 40.0, Color(1, 1, 1, 0.14))
			draw_arc(pc, 40.0, 0.0, TAU, 48, Color(1, 1, 1, 0.55), 3.0, true)
			draw_colored_polygon(PackedVector2Array([pc + Vector2(-12, -18), pc + Vector2(20, 0), pc + Vector2(-12, 18)]), Color.WHITE)
			if net_on:
				var pbw := net_paused_by if net_paused_by != "" else "참가자"
				var ptxt := "%s 님이 일시정지 — 아무 곳이나 누르면 모두 재개" % pbw
				_text(Vector2(0, H * 0.5 + 152), ptxt, _fit(ptxt, W - 40.0, 28), Color("#8fe0ff"), W - 40.0, true)
				_text(Vector2(0, H * 0.5 + 192), "온라인 대결 · 방 전원 정지 중 · 배속은 방에서 정해요 (%s배속)" % _spd_txt(net_spd), 20, Color(1, 1, 1, 0.8), W)
			else:
				_text(Vector2(0, H * 0.5 + 152), "아무 곳이나 누르면 계속", 28, Color(1, 1, 1, 0.85), W)
				_text(Vector2(0, H * 0.5 + 192), "배속은 정지 중에도 「속도」 버튼으로 바꿀 수 있어요 · 지금 x%d" % speed_x, 20, Color(GOLD, 0.92), W)
	match state:
		"title":
			_draw_title()
		"over":
			_draw_over()
		"reward", "pick":
			_dim(0.84)
			var mk := _modal_k()
			draw_set_transform(_modal_xf_o(), 0.0, Vector2(mk, mk))
			if state == "reward":
				_draw_reward()
			else:
				_draw_pick()
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_draw_mute()
	if vol_open:
		_draw_vol()

func _text(p: Vector2, s: String, fs: int, c: Color, w: float = -1.0, outline: bool = false, align := HORIZONTAL_ALIGNMENT_CENTER) -> void:
	if outline:
		cv.draw_string_outline(font, p, s, align, w, fs, 6, Color(0, 0, 0, c.a))
	cv.draw_string(font, p, s, align, w, fs, c)


func _fit(s: String, w: float, fs: int) -> int:
	while fs > 8 and font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > w:
		fs -= 1
	return fs


# 이름이 넘치면 폰트를 줄이고, 그래도 넘치면 말줄임 — CJK 폴백 폰트 실측 차이를 감안한다
func _name_disp(s: String, w: float) -> Array:
	var ck := "%s|%d" % [s, int(w)]
	var hit = nd_cache.get(ck)
	if hit != null:
		return hit
	var res := _name_disp_calc(s, w)
	nd_cache[ck] = res
	return res


func _name_disp_calc(s: String, w: float) -> Array:
	var nfs := TILE_FS
	while nfs > TILE_FS and font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x > w:
		nfs -= 1
	if font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x <= w:
		return [s, nfs]
	var out := s
	while out.length() > 2 and font.get_string_size(out + "…", HORIZONTAL_ALIGNMENT_LEFT, -1, nfs).x > w * 0.97:
		out = out.substr(0, out.length() - 1)
	return [out + "…", nfs]


# 지도 층 — 내용이 바뀔 때만 다시 그린다(카메라는 위치·배율만)
func _sync_map_layer() -> void:
	if map_layer == null:
		return
	map_layer.position = view_o() - Vector2(cam_x, cam_y) * cam_s
	map_layer.scale = Vector2(cam_s, cam_s)
	var k := "%s|%d|%d|%s" % [wmap, map_seed, n_cells(), str(buffs)]
	if wmap:
		k += "|%s|%s|%s|%.4f" % [vsz, position, map_layer.position, cam_s]
	if k != map_key:
		map_key = k
		map_layer.queue_redraw()


func _draw_map_layer() -> void:
	cv = map_layer
	if wmap:
		cv.draw_set_transform_matrix(map_layer.transform.affine_inverse())
		_rrect(map_r(), Color("#2c4227"), 14)
		cv.draw_set_transform_matrix(Transform2D.IDENTITY)
	_draw_map()
	_draw_cell_bases()
	cv = self


# 칸 바닥(그림자·바탕·버프 바닥 바탕) — 판 안에서 바뀌지 않는다
func _draw_cell_bases() -> void:
	for i in range(cells.size()):
		var r := cell_rect(i)
		var bk := buff_at(i)
		_rrect(Rect2(r.position + Vector2(0, 3), r.size), Color(0, 0, 0, 0.20), 11)
		if bk != "":
			var bc: Color = BUFF[bk].col
			_rrect(r, Color(bc.darkened(0.74), 0.60), 11, Color(bc, 0.55), 2)
		else:
			_rrect(r, Color(1, 1, 1, 0.05), 11, Color(1, 1, 1, 0.09), 2)


# 지도에서 움직이는 것 — 우리 진영 테두리 깜빡임만
func _draw_map_live() -> void:
	var e := pts[pts.size() - 1]
	var gp: float = 0.5 + 0.5 * sin(t_play * 4.0)
	if wmap:
		_rrect(Rect2(world_w() - 100, e.y - 70, 120, 28), Color(0, 0, 0, 0), 6, Color(BAD, 0.55 + 0.35 * gp), 2)
	else:
		_rrect(Rect2(e.x - 52, WORLD_H - 30, 104, 24), Color(0, 0, 0, 0), 6, Color(BAD, 0.55 + 0.35 * gp), 2)


# 화면에 보이는 월드 범위(칸 하나만큼 여유) — 보이지 않는 칸은 그리지 않는다
func _vis_world() -> Rect2:
	return Rect2((-position - view_o()) / cam_s + Vector2(cam_x, cam_y), vsz / cam_s).grow(PAD_H)


func _draw_map() -> void:
	if wmap:
		cv.draw_rect(Rect2(-WIDE_PAD, Vector2(world_w(), world_h()) + WIDE_PAD * 2.0), Color("#2c4227"))
	else:
		cv.draw_rect(Rect2(0, 0, WORLD_W, WORLD_H + 60.0), Color("#2c4227"))
	for k in range(14):
		var yy: float = world_h() * (0.04 + 0.07 * float(k))
		var xx: float = world_w() * (0.12 + 0.19 * float((k * 3) % 5))
		if wmap:
			xx = world_w() * (0.04 + 0.07 * float(k))
			yy = world_h() * (0.12 + 0.19 * float((k * 3) % 5))
		cv.draw_circle(Vector2(xx, yy), 120.0, Color(1, 1, 1, 0.012))
	_draw_terrain_under()
	var edge := Color("#8f7f58")
	var road := Color("#c9b98f")
	var passes := [
		[PATH_W + 18.0, Color(0.04, 0.08, 0.03, 0.55)],
		[PATH_W + 8.0, edge],
		[PATH_W, road],
		[PATH_W * 0.32, road.lightened(0.13)],
	]
	for pss in passes:
		var pw: float = pss[0]
		var pc: Color = pss[1]
		for L in lanes:
			var lp: PackedVector2Array = L.pts
			for i in range(lp.size() - 1):
				cv.draw_line(lp[i], lp[i + 1], pc, pw)
			for v in lp:
				cv.draw_circle(v, pw * 0.5, pc)
	_draw_terrain_over()
	for k in range(lanes.size()):
		var d := 120.0
		var ln: float = lanes[k].len
		while d < ln:
			var a := lane_pos(k, d)
			var b := lane_pos(k, d + 14.0)
			var dir := (b - a).normalized()
			var n := Vector2(-dir.y, dir.x)
			cv.draw_colored_polygon(PackedVector2Array([a + dir * 11, a - dir * 7 + n * 8, a - dir * 7 - n * 8]), Color(0, 0, 0, 0.12))
			d += 220.0
	# 입구 · 우리 진영
	var e := pts[pts.size() - 1]
	var gp := 0.0   # 깜빡임은 _draw_map_live 가 위에 덧그린다
	if wmap:
		var st2 := pts[0]
		_rrect(Rect2(-30, st2.y - 66, 80, 26), Color(0.1, 0.1, 0.1, 0.72), 6, Color(1, 1, 1, 0.35), 2)
		_text(Vector2(-30, st2.y - 47), "입구 ▶", 16, Color(1, 1, 1, 0.9), 80)
		_rrect(Rect2(world_w() - 100, e.y - 70, 120, 28), Color(BAD.darkened(0.35), 0.92), 6, Color(BAD, 0.55 + 0.35 * gp), 2)
		_text(Vector2(world_w() - 100, e.y - 50), "우리 진영", 17, Color(1, 1, 1, 0.92), 120)
		return
	var st := pts[0] + Vector2(0, 70)
	_rrect(Rect2(st.x - 40, 6, 80, 22), Color(0.1, 0.1, 0.1, 0.65), 6, Color(1, 1, 1, 0.35), 2)
	_text(Vector2(st.x - 40, 23), "입구", 14, Color(1, 1, 1, 0.85), 80)
	_rrect(Rect2(e.x - 52, WORLD_H - 30, 104, 24), Color(BAD.darkened(0.35), 0.92), 6, Color(BAD, 0.55 + 0.35 * gp), 2)
	_text(Vector2(e.x - 52, WORLD_H - 12), "우리 진영", 15, Color(1, 1, 1, 0.9), 104)


# 길 아래 지형 — 고지대 언덕 · 늪 물웅덩이 · 협곡 절벽 · 바위 · 숲
func _draw_terrain_under() -> void:
	# 고지대 — 붙어 있는 고지대 칸을 하나의 언덕으로
	for i in range(n_cells()):
		if not spot_hill[i]:
			continue
		var r := cell_rect(i).grow(5.0)
		_rrect(Rect2(r.position + Vector2(0, 9), r.size), Color(0.05, 0.08, 0.03, 0.45), 16)
		_rrect(r, Color("#6f7a3e"), 16, Color("#a9b56a"), 3)
		for j in range(3):
			var y := r.position.y + 14.0 + 30.0 * float(j)
			cv.draw_line(Vector2(r.position.x + 10, y), Vector2(r.end.x - 10, y), Color(1, 1, 0.8, 0.07), 2.0)
	# 늪 — 서쪽 갈래 구간 주변 물웅덩이
	for z in lanes[0].zones:
		var d: float = z[0]
		while d <= float(z[1]):
			var p := lane_pos(0, d)
			var wob: float = sin(d * 0.05) * 10.0
			cv.draw_circle(p + Vector2(wob, -wob * 0.6), 58.0, Color("#2d4a3a"))
			cv.draw_circle(p + Vector2(-wob, wob * 0.5), 44.0, Color("#3b5e4b"))
			d += 34.0
	for p in rocks:
		_draw_rock(p, 1.0)
	for p in trees:
		_draw_tree_patch(p)


# 길 위 지형 — 늪 물빛 · 협곡 절벽 벽 · 표지
func _draw_terrain_over() -> void:
	var tt := 0.0   # 한 번만 그리는 층이라 물방울은 멈춘 그림
	for z in lanes[0].zones:
		var d: float = z[0]
		while d <= float(z[1]):
			var p := lane_pos(0, d)
			cv.draw_circle(p, PATH_W * 0.52, Color("#4d6b4f"))
			cv.draw_circle(p + Vector2(sin(tt * 1.3 + d) * 8.0, cos(tt + d * 0.3) * 6.0), 6.0, Color(0.75, 0.95, 0.80, 0.18))
			d += 16.0
		var mp := lane_pos(0, (float(z[0]) + float(z[1])) * 0.5)
		_map_sign(mp + Vector2(0, -6), "늪", "이동 -28%", Color("#7fe0a8"))
	for z in lanes[1].zones:
		var d: float = z[0]
		var side := 1.0
		while d <= float(z[1]):
			var a := lane_pos(1, d)
			var b := lane_pos(1, d + 10.0)
			var dir := (b - a).normalized()
			var n := Vector2(-dir.y, dir.x)
			for sgn in [-1.0, 1.0]:
				var c: Vector2 = a + n * sgn * (PATH_W * 0.5 + 6.0)
				var jag: float = 7.0 + 5.0 * absf(sin(d * 0.11 + sgn))
				cv.draw_colored_polygon(PackedVector2Array([c - dir * 9.0, c + dir * 9.0, c + n * sgn * jag * 2.2]), Color("#6b5a48"))
				cv.draw_colored_polygon(PackedVector2Array([c - dir * 6.0, c + dir * 6.0, c + n * sgn * jag * 1.4]), Color("#8a7660"))
			d += 12.0
			side = -side
		var mp := lane_pos(1, (float(z[0]) + float(z[1])) * 0.5)
		_map_sign(mp + Vector2(0, -6), "협곡", "범위 +30%", Color("#ffb36b"))


func _map_sign(p: Vector2, nm: String, sub: String, col: Color) -> void:
	var w := 92.0
	_rrect(Rect2(p.x - w * 0.5, p.y - 22, w, 40), Color(0.05, 0.07, 0.05, 0.82), 8, Color(col, 0.7), 2)
	_text(Vector2(p.x - w * 0.5, p.y - 4), nm, 16, col, w)
	_text(Vector2(p.x - w * 0.5, p.y + 13), sub, 13, Color(1, 1, 1, 0.85), w)


func _draw_rock(p: Vector2, k: float) -> void:
	cv.draw_circle(p + Vector2(4, 10) * k, 36.0 * k, Color(0, 0, 0, 0.25))
	cv.draw_colored_polygon(PackedVector2Array([p + Vector2(-34, 14) * k, p + Vector2(-26, -20) * k, p + Vector2(-4, -34) * k,
		p + Vector2(24, -24) * k, p + Vector2(36, 6) * k, p + Vector2(18, 28) * k, p + Vector2(-16, 30) * k]), Color("#6d6a5f"))
	cv.draw_colored_polygon(PackedVector2Array([p + Vector2(-22, -14) * k, p + Vector2(-4, -28) * k, p + Vector2(18, -18) * k,
		p + Vector2(4, -6) * k]), Color("#8d8a7c"))


func _draw_tree_patch(p: Vector2) -> void:
	for o in [Vector2(-20, -24), Vector2(18, -14), Vector2(-8, 18), Vector2(22, 30)]:
		var c: Vector2 = p + o
		cv.draw_circle(c + Vector2(3, 8), 20.0, Color(0, 0, 0, 0.22))
		cv.draw_circle(c, 20.0, Color("#2f5a2c"))
		cv.draw_circle(c + Vector2(-5, -6), 11.0, Color("#44773c"))


# 오른쪽 스크롤 막대 — 지금 보는 곳 · 적 위치(빨강) · 보스(큰 점). 누르고 끌면 그곳으로 이동
func _draw_scroll() -> void:
	var x := SCROLL_X
	var top := MAP_T + 34.0
	var hh := VIEW_H - 120.0
	if not cam_over:
		_rrect(Rect2(x - 5, top - 4, 10, hh + 8), Color(0, 0, 0, 0.42), 5)
		var vr := view_rect()
		var y0: float = top + hh * clamp(vr.position.y / world_h(), 0.0, 1.0)
		var y1: float = top + hh * clamp(vr.end.y / world_h(), 0.0, 1.0)
		_rrect(Rect2(x - 4, y0, 8, max(10.0, y1 - y0)), Color(1, 1, 1, 0.22), 4, Color(1, 1, 1, 0.55), 2)
		for e in enemies:
			var ey: float = top + hh * clamp(epos(e).y / world_h(), 0.0, 1.0)
			if e.boss:
				draw_circle(Vector2(x, ey), 7.0, BAD)
				draw_arc(Vector2(x, ey), 7.0, 0, TAU, 14, Color.WHITE, 1.5)
			else:
				draw_line(Vector2(x - 5, ey), Vector2(x + 5, ey), Color(1.0, 0.35, 0.35, 0.8), 2.0)
	_btn(R_ZOOM, Color(0.08, 0.1, 0.07, 0.86), Color(1, 1, 1, 0.45))
	_text(Vector2(R_ZOOM.position.x, R_ZOOM.position.y + 27), "확대" if cam_over else "전체", 21, Color.WHITE, R_ZOOM.size.x)
	_text(Vector2(R_ZOOM.position.x, R_ZOOM.position.y + 48), "지도", 14, Color(1, 1, 1, 0.65), R_ZOOM.size.x)
	if state == "play":
		_draw_aecall_btn()
		_draw_auto_btn()
		_draw_side_btns()


func _draw_auto_btn() -> void:
	var on := auto_merge
	_btn(r_auto(), Color(0.16, 0.13, 0.04, 0.92) if on else Color(0.08, 0.1, 0.07, 0.86), GOLD if on else Color(1, 1, 1, 0.45))
	_text(Vector2(r_auto().position.x, r_auto().position.y + 25), "자동조합", 17, GOLD if on else Color(1, 1, 1, 0.85), r_auto().size.x)
	# 켬/끔 스위치
	var sw := Rect2(r_auto().get_center().x - 22.0, r_auto().position.y + 35.0, 44.0, 18.0)
	_rrect(sw, Color(GOLD, 0.85) if on else Color(1, 1, 1, 0.18), 9)
	var kx: float = sw.end.x - 9.0 if on else sw.position.x + 9.0
	draw_circle(Vector2(kx, sw.get_center().y), 7.0, Color.WHITE if on else Color(1, 1, 1, 0.75))
	_text(Vector2(sw.position.x + (2.0 if on else 18.0), sw.position.y + 14.0), "ON" if on else "OFF", 11, INK if on else Color(1, 1, 1, 0.7), 24.0)


func _draw_aecall_btn() -> void:
	# ⏩ 자동 조기호출 토글 — 켜면 조건이 차는 순간 다음 웨이브를 부른다(조기호출 버튼 옆)
	var on := auto_ecall
	var r := r_aecall()
	_btn(r, Color(0.16, 0.13, 0.04, 0.92) if on else Color(0.08, 0.1, 0.07, 0.86), GOLD if on else Color(1, 1, 1, 0.45))
	var lab := "자동 조기호출"
	_text(Vector2(r.position.x + 4.0, r.position.y + 26.0), lab, _fit(lab, r.size.x - 8.0, 18), GOLD if on else Color(1, 1, 1, 0.85), r.size.x - 8.0, false)
	var sw := Rect2(r.get_center().x - 24.0, r.position.y + 34.0, 48.0, 18.0)
	_rrect(sw, Color(GOLD, 0.85) if on else Color(1, 1, 1, 0.18), 9)
	var kx: float = sw.end.x - 9.0 if on else sw.position.x + 9.0
	draw_circle(Vector2(kx, sw.get_center().y), 7.0, Color.WHITE if on else Color(1, 1, 1, 0.75))
	_text(Vector2(sw.position.x + (2.0 if on else 18.0), sw.position.y + 14.0), "ON" if on else "OFF", 11, INK if on else Color(1, 1, 1, 0.7), 24.0)


func _draw_cells() -> void:
	var vis := _vis_world()
	for i in range(cells.size()):
		var r := cell_rect(i)
		if not vis.intersects(r) and i != sel_cell:
			continue
		var bk := buff_at(i)
		if bk != "":
			var bc: Color = BUFF[bk].col
			var pulse: float = 0.10 + 0.05 * sin(t_play * 3.0 + float(i))
			_rrect(r.grow(4.0), Color(0, 0, 0, 0), 13, Color(bc, pulse), 4)
		if cells[i] != null:
			if i == drag_from and dragging:
				_draw_tile(cells[i], r, 0.25, i)
			else:
				var rr := r.grow(cells[i].pop * 16.0)
				_draw_tile(cells[i], rr, 1.0, i)
				if float(cells[i].pop) > 0.02:
					_draw_pop(cells[i], rr)
		elif bk != "":
			_draw_buff_floor(r, bk, i)
		else:
			var cc := r.get_center()
			draw_line(cc + Vector2(-7, 0), cc + Vector2(7, 0), Color(1, 1, 1, 0.07), 2.0)
			draw_line(cc + Vector2(0, -7), cc + Vector2(0, 7), Color(1, 1, 1, 0.07), 2.0)
		if choke_cells.has(i):
			_draw_choke(r, i, cells[i] == null)
		if spot_hill[i]:
			_draw_hill_mark(r, cells[i] == null)
		if drag_from >= 0 and dragging and can_merge(drag_from, i):
			var ma: float = 0.55 + 0.45 * sin(t_play * 10.0)
			_rrect(r.grow(4), Color(0, 0, 0, 0), 12, Color(1, 0.95, 0.4, ma), 6)
		if i == sel_cell and cells[i] != null:
			var san := tower_rng(i)
			draw_arc(r.get_center(), san, 0, TAU, 64, Color(1, 1, 1, 0.30), 3.0)
			_rrect(r.grow(3), Color(0, 0, 0, 0), 12, Color(1, 1, 1, 0.85), 3)
		# 2026-12-14 사장님 「고티어 타워 반짝이는 효과 제거」 — 조합 재료 타워의 깜빡이는 금테·별은 없앴다(알림은 [조합] 버튼만)
	# 조합 가능 마크는 모든 타일을 그린 뒤 한 번 더 — 옆 타일·이름표에 가리지 않게
	for i in mg_marks:
		if dragging and i == drag_from:
			continue
		var mr := cell_rect(i)
		if vis.intersects(mr):
			_merge_mark(mr, 1.0)
	# 튜토리얼 ② — 합칠 수 있는 타워에 깜빡이는 테두리(글자 대신 대상 표시)
	if tut == 1 and state == "play" and not dragging:
		var tp := 0.5 + 0.5 * sin(t_play * 4.0)
		for i in mg_marks:
			_rrect(cell_rect(i).grow(4.0 + 3.0 * tp), Color(0, 0, 0, 0), 12, Color(GOLD, 0.45 + 0.55 * tp), 3)

# 고지대 표시 — 빈 칸엔 산 그림 + 글자, 타워 위엔 왼쪽 아래 작은 산 배지
func _draw_hill_mark(r: Rect2, empty: bool) -> void:
	var col := Color("#e8d98a")
	if empty:
		var c := r.get_center() + Vector2(0, -6)
		draw_colored_polygon(PackedVector2Array([c + Vector2(-24, 14), c + Vector2(-6, -12), c + Vector2(4, 2), c + Vector2(12, -6), c + Vector2(26, 14)]), Color(col, 0.55))
		_text(Vector2(r.position.x, r.end.y - 30.0), "고지대", TILE_FS, Color(col, 0.95), r.size.x)
		_text(Vector2(r.position.x, r.end.y - 12.0), "사거리↑", 13, Color(1, 1, 1, 0.75), r.size.x)
	else:
		var b := Vector2(r.end.x - 20.0, r.end.y - 24.0)
		draw_colored_polygon(PackedVector2Array([b + Vector2(0, 0), b + Vector2(9, -13), b + Vector2(18, 0)]), Color(col, 0.95))
		draw_polyline(PackedVector2Array([b, b + Vector2(9, -13), b + Vector2(18, 0), b]), Color(0.2, 0.15, 0.02, 0.9), 1.4)


func _draw_pop(t, r: Rect2) -> void:
	var k: float = clamp(float(t.pop) / 0.35, 0.0, 1.0)
	_rrect(r.grow(2.0), Color(1, 1, 1, 0.30 * k), 10, Color(STAGE_COL[int(t.s) - 1].lightened(0.35), 0.85 * k), 3)
	var pts := [Vector2(r.position.x + 8, r.position.y + 8), Vector2(r.end.x - 10, r.position.y + 12),
		Vector2(r.position.x + 12, r.end.y - 12), Vector2(r.end.x - 12, r.end.y - 10)]
	for j in range(4):
		_star(pts[j], 3.0 + 7.0 * k, Color(1, 1, 0.88), k)


# 요충지 표시 — 사거리 안을 길이 가장 많이 지나가는 칸
func _draw_choke(r: Rect2, i: int, empty: bool) -> void:
	var gp: float = 0.5 + 0.5 * sin(t_play * 2.6 + float(i))
	var c := r.get_center()
	var col := Color("#ffcf3f")
	if empty:
		_rrect(r.grow(2.0), Color(col, 0.04 + 0.03 * gp), 11, Color(col, 0.26 + 0.24 * gp), 2)
		var dp := PackedVector2Array([c + Vector2(0, -19), c + Vector2(17, 0), c + Vector2(0, 19), c + Vector2(-17, 0)])
		draw_colored_polygon(dp, Color(col, 0.10 + 0.07 * gp))
		draw_polyline(dp, Color(col, 0.50 + 0.35 * gp), 2.0)
		_text(Vector2(r.position.x, c.y + 34.0), "요충", TILE_FS, Color(col.lightened(0.20), 0.95), r.size.x)
	else:
		# 타워 위 — 금테 + 아래변 가운데 노치
		_rrect(r.grow(1.0), Color(0, 0, 0, 0), 11, Color(col, 0.45 + 0.35 * gp), 2)
		var nb := Vector2(r.get_center().x, r.end.y)
		draw_colored_polygon(PackedVector2Array([nb + Vector2(-7, 0), nb + Vector2(7, 0), nb + Vector2(0, -8)]), Color(col, 0.95))
		draw_polyline(PackedVector2Array([nb + Vector2(-7, 0), nb + Vector2(0, -8), nb + Vector2(7, 0)]), Color(0.35, 0.22, 0.02, 0.9), 1.2)


# 공버프 받는 타워 — 황금·초록 오라 테두리 + 버프 타워와의 반투명 연결선
func _draw_buff_links() -> void:
	if state == "title":
		return
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		var src := _buff_sources(i)
		if src.is_empty():
			continue
		var c := cell_rect(i).get_center() + Vector2(0, -6)
		var gp: float = 0.5 + 0.5 * sin(t_play * 3.4 + float(i))
		var glow := Color("#9bf28a")
		for s in src:
			var si := cell_of(s)
			if si < 0:
				continue
			var sc := cell_rect(si).get_center() + Vector2(0, -6)
			draw_line(sc, c, Color(glow, 0.16 + 0.10 * gp), 2.0)
			var k: float = fposmod(t_play * 0.7 + float(i) * 0.11, 1.0)
			draw_circle(sc.lerp(c, k), 3.2, Color(1, 1, 0.72, 0.60))
		var rr := cell_rect(i).grow(3.0)
		_rrect(rr, Color(0, 0, 0, 0), 12, Color(1.0, 0.90, 0.42, 0.10 + 0.10 * gp), 2)
		draw_arc(Vector2(rr.get_center().x, rr.get_center().y), rr.size.x * 0.46, 0, TAU, 22,
			Color(0.62, 0.95, 0.55, 0.06 + 0.06 * gp), 1.5)


func _draw_buff_floor(r: Rect2, bk: String, i: int) -> void:
	var bc: Color = BUFF[bk].col
	var c := r.get_center()
	var pulse: float = 0.5 + 0.5 * sin(t_play * 2.2 + float(i))
	draw_circle(c + Vector2(0, -12), 40.0, Color(bc, 0.05 + 0.03 * pulse))
	draw_circle(c + Vector2(0, -12), 26.0, Color(bc, 0.07 + 0.04 * pulse))
	_icon_buff(bk, c + Vector2(0, -16), 34.0, Color(bc.lightened(0.22), 0.95))
	var lw := 2.0
	var ln := 13.0
	var pts := [Vector2(r.position.x, r.position.y), Vector2(r.end.x, r.position.y),
		Vector2(r.position.x, r.end.y), Vector2(r.end.x, r.end.y)]
	for j in range(4):
		var p0: Vector2 = pts[j]
		var sx: float = 1.0 if j % 2 == 0 else -1.0
		var sy: float = 1.0 if j < 2 else -1.0
		draw_line(p0, p0 + Vector2(ln * sx, 0), Color(bc, 0.45 + 0.3 * pulse), lw)
		draw_line(p0, p0 + Vector2(0, ln * sy), Color(bc, 0.45 + 0.3 * pulse), lw)
	var lbl: String = String(BUFF[bk].nm)
	_text(Vector2(r.position.x, c.y + 40.0), lbl, TILE_FS, Color(bc.lightened(0.30), 0.95), r.size.x)

func _draw_tile(t, r: Rect2, a: float, ci: int = -1) -> void:
	# 반동 — 발사 순간 적 반대 방향으로 살짝 튀는
	var off: Vector2 = -Vector2(t.get("rd", Vector2.ZERO)) * float(t.get("rec", 0.0)) * 5.0
	if off != Vector2.ZERO:
		r = Rect2(r.position + off, r.size)
	if t.get("hd", "") != "":
		_draw_hidden(t, r, a, ci)
		return
	if t.get("jk", false):
		_draw_joker(t, r, a, ci)
		return
	var m: Dictionary = members[t.m]
	var st: int = t.s
	var col: Color = STAGE_COL[st - 1]
	if st >= ST_HID:
		col = Color.from_hsv(fposmod(t_play * 0.3, 1.0), 0.7, 1.0)
	var sp = SPECIAL.get(m.key)
	var p: String = tower_pos(t)
	var pc: Color = POS[p].col
	var nh := TH_N
	var ch := TH_S
	var bh := TH_B
	_rrect(r, Color(col.darkened(0.55), a), 10)
	var pr := Rect2(r.position.x + 3.0, r.position.y + nh + ch, r.size.x - 6.0, r.size.y - nh - ch - bh - 1.0)
	_rrect(pr, Color(col.darkened(0.72), a * 0.92), 4)
	# 고유 그림이 없는 클랜원은 포지션 × 단계 그림(없으면 포지션 그림)
	var img_key: String = String(sp.img) if sp != null and tex.has(String(sp.img)) else ("td_%s_%d" % [p, st] if tex.has("td_%s_%d" % [p, st]) else "pos_" + p)
	var tx: Texture2D = tex.get(img_key, tex.get("hero_brj"))
	if tx:
		var s: float = min(pr.size.x - 2.0, pr.size.y - 2.0)
		var ir := Rect2(pr.get_center().x - s * 0.5, pr.get_center().y - s * 0.5 + 1.0, s, s)
		draw_texture_rect(tx, ir, false, Color(1, 1, 1, a))
		_pos_badge(p, Vector2(ir.position.x + s * 0.16, ir.position.y + s * 0.84), s * 0.145, a)
	# 이름 바(전체 폭) — 16px 이름 하나만. 성장·버프 타일은 글자 없는 표시로 그림 모서리에
	_rrect(Rect2(r.position, Vector2(r.size.x, nh + 1.0)), Color(0, 0, 0, 0.58 * a), 10, Color(0, 0, 0, 0), 0, 10, 10, 0, 0)
	var nmw: float = r.size.x - 6.0
	var nm_res := _name_disp(m.n, nmw)
	_text(Vector2(r.position.x + 3.0, r.position.y + 17.0), String(nm_res[0]), int(nm_res[1]), Color(GOLD if sp != null else Color.WHITE, a), nmw, false, HORIZONTAL_ALIGNMENT_CENTER)
	_tile_marks(t, r, pr, a, ci)
	# 역할 배지 하나(그림 오른쪽 위) — 가장 중요한 역할만
	var roles := t_roles(t)
	if roles.size() > 0:
		_role_badge(String(roles[roles.size() - 1]), Vector2(pr.end.x - 11.0, pr.position.y + 11.0), a)
	# 아래 바: 등급 | 포지션 (16px)
	var by: float = r.end.y - bh
	var hw: float = r.size.x * 0.5
	_rrect(Rect2(r.position.x, by, hw, bh), Color(col, a), 10, Color(0, 0, 0, 0), 0, 0, 0, 10, 0)
	var stg: String = STAGE_TAG[st - 1] if st < ST_HID else "0"
	_text(Vector2(r.position.x, by + 17.0), stg, TILE_FS, Color(_stage_ink(col), a), hw)
	_rrect(Rect2(r.position.x + hw, by, hw, bh), Color(pc.darkened(0.28), a), 10, Color(0, 0, 0, 0), 0, 0, 0, 0, 10)
	_text(Vector2(r.position.x + hw, by + 17.0), POS[p].nm, TILE_FS, Color(1, 1, 1, a), hw)
	_rrect(r, Color(0, 0, 0, 0), 10, Color(col, a), 5)
	var tm0 := int(t.get("tm", 0))
	if tm0 != 0:
		var tmc: Color = TM_COL[tm0]
		draw_line(Vector2(r.position.x + 1.5, r.position.y + 13.0), Vector2(r.position.x + 1.5, r.end.y - 13.0), Color(tmc, 0.85 * a), 3.0)
		draw_circle(Vector2(r.position.x + 1.5, r.position.y + 8.0), 2.8, Color(tmc, a))
	if t.get("lk", false):
		var lc := Vector2(r.end.x - 13.0, r.position.y + 14.0)
		draw_circle(lc, 12.0, Color(0, 0, 0, 0.70 * a))
		draw_arc(lc, 12.0, 0, TAU, 18, Color(GOLD, a), 2.0)
		_padlock(lc + Vector2(0, 1.5), 11.0, Color(GOLD, a))

# 2026-12-14 사장님 「타워를 드래그해서 합쳐지는 타워를 찾을 때 점선으로 가이드 유도선」
# 끌고 있는 타워 → 합칠 수 있는 모든 타워로 단계 색 점선(화면 좌표). 화면 밖 타워는 가장자리 화살표.
func _draw_merge_guides() -> void:
	# 2026-12-15 사장님 「가이드라인 점선을 강화가 가능한 같은 타워에게서 길게 뽑아줘」
	# 끌고 있는 유닛(손가락 위치)에서 합쳐 강화할 수 있는 같은 타워 전부에게 굵은 점선을 끝까지 잇는다.
	# 화면 밖 타워는 화면 가장자리까지 긋고 화살표. 출발 칸 → 놓을 칸 선은 없앴다(헷갈려서).
	var t = cells[drag_from]
	var col: Color = STAGE_COL[clampi(int(t.s), 1, ST_MAX) - 1].lightened(0.25)
	var o := view_o() - Vector2(cam_x, cam_y) * cam_s
	var vr := map_r().grow(-14.0)
	if vr.size.x <= 0.0 or vr.size.y <= 0.0:   # 가로 지도에서 지도 칸 계산이 음수가 되는 화면 — 보이는 화면 전체로
		vr = Rect2(-position, vsz).grow(-14.0)
	var flow: float = fposmod(t_play * 40.0, 22.0)
	var src: Vector2 = drag_pos
	var di := cell_at(drag_pos)
	var n := 0
	for i in range(cells.size()):
		if i == drag_from or not can_merge(drag_from, i):
			continue
		n += 1
		var hov := i == di
		var lc: Color = GOOD if hov else col
		var c: Vector2 = o + cell_rect(i).get_center() * cam_s
		if vr.has_point(c):
			_dash(src, c, Color(lc, 0.95), flow, 6.0 if hov else 4.5)
			draw_arc(c, 32.0 * cam_s + 4.0 * sin(t_play * 8.0), 0, TAU, 28, Color(lc, 0.95), 4.0)
		else:
			var end := _ray_to_rect(src if vr.has_point(src) else vr.get_center(), c, vr)
			_dash(src, end, Color(lc, 0.95), flow, 4.5)
			var u := (c - end).normalized()
			var nv := Vector2(-u.y, u.x)
			draw_colored_polygon(PackedVector2Array([end + u * 14.0, end - u * 7.0 + nv * 11.0, end - u * 7.0 - nv * 11.0]), Color(lc, 0.95))
	# 놓을 칸 표시(선 없이 고리만)
	if di >= 0 and di != drag_from and not can_merge(drag_from, di):
		var dst: Vector2 = o + cell_rect(di).get_center() * cam_s
		draw_arc(dst, 34.0 * cam_s, 0, TAU, 32, Color(Color(1, 1, 1) if cells[di] == null else GOLD, 0.8), 3.0)
	if n == 0:
		_text(Vector2(drag_pos.x - 110.0, drag_pos.y - 62.0 * cam_s), "합칠 타워 없음", 16, Color(1, 1, 1, 0.75), 220.0)


# 흐르는 점선(검은 테두리 + 색)
func _dash(a: Vector2, b: Vector2, c: Color, flow: float, w: float) -> void:
	var tot := a.distance_to(b)
	if tot < 4.0:
		return
	var u := (b - a) / tot
	var d: float = flow
	while d < tot - 2.0:
		var p0: Vector2 = a + u * d
		var p1: Vector2 = a + u * minf(d + 12.0, tot)
		draw_line(p0, p1, Color(0, 0, 0, 0.55 * c.a), w + 2.5)
		draw_line(p0, p1, c, w)
		d += 22.0


# a(사각형 안)에서 b 쪽으로 쏜 선이 사각형 r 테두리와 만나는 점
func _ray_to_rect(a: Vector2, b: Vector2, r: Rect2) -> Vector2:
	var v := b - a
	var k := 1.0
	if v.x > 0.001:
		k = minf(k, (r.end.x - a.x) / v.x)
	elif v.x < -0.001:
		k = minf(k, (r.position.x - a.x) / v.x)
	if v.y > 0.001:
		k = minf(k, (r.end.y - a.y) / v.y)
	elif v.y < -0.001:
		k = minf(k, (r.position.y - a.y) / v.y)
	return a + v * clampf(k, 0.0, 1.0)


# 단계 색 위 글자 — 어두운 단계 색(파랑·남색·보라)엔 흰 글자
func _stage_ink(c: Color) -> Color:
	return Color.WHITE if c.get_luminance() < 0.50 else INK

# 역할 배지 — 원 안에 한 글자(16px)
func _role_badge(rk: String, c: Vector2, a: float) -> void:
	var rc: Color = ROLE[rk].col
	draw_circle(c, 11.0, Color(rc, 0.95 * a))
	draw_arc(c, 11.0, 0, TAU, 20, Color(0, 0, 0, 0.45 * a), 1.5)
	_text(Vector2(c.x - 11.0, c.y + 6.0), String(ROLE[rk].ic), TILE_FS, Color(INK, a), 22.0)


# 2026-12-15 사장님 「인게임 타워 머리 위에도 조합 가능 마크 작게」 — 같은 사람·같은 단계 짝이 보드에 있는 타워.
# 조커·히든·잠긴 타워(lk)·최고 단계는 빼고, 반짝임 없이 고정 표시. 매 프레임 이름+단계로 묶어 O(칸 수).
var mg_marks: Dictionary = {}
func _calc_merge_marks() -> void:
	mg_marks = {}
	if state != "play":
		return
	var grp := {}
	for i in range(cells.size()):
		var c = cells[i]
		if c == null or c.get("jk", false) or c.get("lk", false) or is_hidden(c) or int(c.s) >= ST_MAX:
			continue
		var k := "%d|%d" % [int(c.m), int(c.s)]
		if not grp.has(k):
			grp[k] = []
		grp[k].append(i)
	for k in grp:
		if grp[k].size() >= 2:
			for i in grp[k]:
				mg_marks[i] = true


func _merge_mark(r: Rect2, a: float) -> void:
	# 타일 오른쪽 위 모서리에 걸친 작은 초록 원 + 위 화살표(가운데는 이름표 자리)
	var c := Vector2(r.end.x - 4.0, r.position.y + 4.0)
	draw_circle(c, 9.5, Color(0, 0, 0, 0.55 * a))
	draw_circle(c, 8.0, Color(GOOD.darkened(0.15), a))
	draw_colored_polygon(PackedVector2Array([c + Vector2(0, -5.0), c + Vector2(4.6, 1.2), c + Vector2(-4.6, 1.2)]), Color(1, 1, 1, a))
	draw_rect(Rect2(c.x - 1.6, c.y + 0.5, 3.2, 3.8), Color(1, 1, 1, a))


# 글자 없는 표시 — 성장형(주황 불꽃 점, 처치할수록 채워짐) · 버프 타일(색 점)
func _tile_marks(t, r: Rect2, pr: Rect2, a: float, ci: int) -> void:
	if float(t.get("chm", 0.0)) > 0.0:      # 콘서트 매혹 — 분홍 덮개 + 음표
		_rrect(r, Color(1.0, 0.48, 0.72, 0.30 * a), 10, Color("#ff7ab8"), 3)
		var nc := Vector2(r.get_center().x + 6.0 * sin(t_play * 5.0), r.position.y + 30.0 - 6.0 * absf(sin(t_play * 4.0)))
		draw_circle(nc, 9.0, Color("#ff7ab8"))
		draw_line(nc + Vector2(8, 0), nc + Vector2(8, -28), Color("#ff7ab8"), 4.0)
		draw_line(nc + Vector2(8, -28), nc + Vector2(20, -20), Color("#ff7ab8"), 4.0)
	elif ci >= 0 and _sealed(t):            # 노밴 선언 봉인 — 회색 덮개 + X
		_rrect(r, Color(0.1, 0.1, 0.1, 0.55 * a), 10, Color(BAD, 0.9), 3)
		var cc := r.get_center()
		draw_line(cc + Vector2(-18, -18), cc + Vector2(18, 18), BAD, 5.0)
		draw_line(cc + Vector2(18, -18), cc + Vector2(-18, 18), BAD, 5.0)
	var x := pr.position.x + 8.0
	var y := pr.position.y + 8.0
	if t.get("grow", false):
		var k: float = clamp(float(int(t.gk)) * GROW_PER / GROW_CAP, 0.0, 1.0)
		draw_circle(Vector2(x, y), 6.5, Color(0.2, 0.1, 0.02, 0.85 * a))
		draw_arc(Vector2(x, y), 6.5, -PI * 0.5, -PI * 0.5 + TAU * max(k, 0.08), 16, Color(1.0, 0.55, 0.14, a), 3.0)
		y += 16.0
	if ci >= 0:
		var bk := buff_at(ci)
		if bk != "":
			draw_circle(Vector2(x, y), 5.5, Color(BUFF[bk].col, a))
			draw_arc(Vector2(x, y), 5.5, 0, TAU, 14, Color(0, 0, 0, 0.5 * a), 1.2)


func _draw_hidden(t, r: Rect2, a: float, ci: int = -1) -> void:
	var h: Dictionary = HIDDEN[t.hd]
	var col: Color = h.col
	var nh := TH_N
	var ch := TH_S
	var bh := TH_B
	var gp := 0.5   # 2026-12-14 반짝임 제거 — 맥박 없이 고정
	_rrect(r, Color(col.darkened(0.74), a), 10)
	var pr := Rect2(r.position.x + 3.0, r.position.y + nh + ch, r.size.x - 6.0, r.size.y - nh - ch - bh - 1.0)
	_rrect(pr, Color(col.darkened(0.88), a * 0.95), 4)
	draw_circle(pr.get_center(), pr.size.x * 0.46, Color(col, 0.10 + 0.08 * gp))
	var tx: Texture2D = tex.get(String(h.img))
	if tx:
		var s: float = min(pr.size.x - 2.0, pr.size.y - 2.0)
		draw_texture_rect(tx, Rect2(pr.get_center().x - s * 0.5, pr.get_center().y - s * 0.5 + 1.0, s, s), false, Color(1, 1, 1, a))
	# 이름 바 (16px)
	_rrect(Rect2(r.position, Vector2(r.size.x, nh + 1.0)), Color(col.darkened(0.90), 0.92 * a), 10, Color(0, 0, 0, 0), 0, 10, 10, 0, 0)
	var hn := _name_disp(String(h.nm), r.size.x - 6.0)
	_text(Vector2(r.position.x + 3.0, r.position.y + 17.0), String(hn[0]), int(hn[1]), Color(col.lightened(0.42), a), r.size.x - 6.0)
	var roles := t_roles(t)
	if roles.size() > 0:
		_role_badge(String(roles[roles.size() - 1]), Vector2(pr.end.x - 11.0, pr.position.y + 11.0), a)
	# 아래 바: 0티어 | 포지션 (16px)
	var by: float = r.end.y - bh
	var hw2: float = r.size.x * 0.5
	_rrect(Rect2(r.position.x, by, hw2, bh), Color(col, a), 10, Color(0, 0, 0, 0), 0, 0, 0, 10, 0)
	_text(Vector2(r.position.x, by + 17.0), "히든", TILE_FS, Color(INK, a), hw2)
	var p: String = String(h.pos)
	_rrect(Rect2(r.position.x + hw2, by, hw2, bh), Color(POS[p].col.darkened(0.30), a), 10, Color(0, 0, 0, 0), 0, 0, 0, 0, 10)
	_text(Vector2(r.position.x + hw2, by + 17.0), POS[p].nm, TILE_FS, Color(1, 1, 1, a), hw2)
	_rrect(r, Color(0, 0, 0, 0), 10, Color(col, 0.75 + 0.25 * gp), 4)


func _draw_joker(t, r: Rect2, a: float, ci: int = -1) -> void:
	var hue := fposmod(t_play * 0.22 + float(t.s) * 0.13, 1.0)
	var nh := TH_N
	var ch := TH_S
	var bh := TH_B
	_rrect(r, Color(0.09, 0.06, 0.15, a), 10)
	var pr := Rect2(r.position.x + 3.0, r.position.y + nh + ch, r.size.x - 6.0, r.size.y - nh - ch - bh - 1.0)
	_rrect(pr, Color(0.17, 0.10, 0.26, a * 0.9), 4)
	var c := pr.get_center()
	for k in range(8):
		var ang: float = t_play * 0.7 + float(k) * TAU / 8.0
		var cc: Color = Color.from_hsv(fposmod(hue + float(k) / 8.0, 1.0), 0.8, 1.0)
		var dv := Vector2(cos(ang), sin(ang))
		var nv := Vector2(-dv.y, dv.x)
		draw_colored_polygon(PackedVector2Array([c + dv * 4.0, c + dv * pr.size.x * 0.80 + nv * pr.size.x * 0.26,
			c + dv * pr.size.x * 0.80 - nv * pr.size.x * 0.26]), Color(cc, a * 0.07))
	var rad: float = min(pr.size.x, pr.size.y) * 0.30
	_star(c, rad * 1.55, Color.from_hsv(fposmod(hue + 0.5, 1.0), 0.62, 1.0), a * 0.20)
	_star(c, rad, Color.from_hsv(hue, 0.52, 1.0), a * 0.95)
	_star(c, rad * 0.62, Color.WHITE, a * 0.55)
	_star(c, rad * 0.32, Color.WHITE, a)
	for k in range(3):
		var ang2: float = t_play * 1.3 + float(k) * TAU / 3.0
		var sp2 := c + Vector2(cos(ang2), sin(ang2)) * rad * 1.45
		var tw: float = 0.45 + 0.55 * abs(sin(t_play * 4.0 + float(k) * 2.1))
		_star(sp2, 3.0 + 4.0 * tw, Color(1, 1, 1), a * tw)
	var jc: Color = Color.from_hsv(hue, 0.55, 1.0)
	_rrect(Rect2(r.position, Vector2(r.size.x, nh + 1.0)), Color(0.06, 0.04, 0.10, 0.88 * a), 10, Color(0, 0, 0, 0), 0, 10, 10, 0, 0)
	_text(Vector2(r.position.x + 2.0, r.position.y + 17.0), "조커", TILE_FS, Color(jc.lightened(0.45), a), r.size.x - 4.0)
	_tile_marks(t, r, pr, a, ci)
	var by: float = r.end.y - bh
	var hw: float = r.size.x * 0.5
	_rrect(Rect2(r.position.x, by, hw, bh), Color(STAGE_COL[clampi(int(t.s), 1, ST_MAX) - 1], a), 10, Color(0, 0, 0, 0), 0, 0, 0, 10, 0)
	var stag: String = (STAGE_TAG[clampi(int(t.s), 1, ST_MAX) - 1] as String)
	_text(Vector2(r.position.x, by + 17.0), stag, TILE_FS, Color(_stage_ink(STAGE_COL[clampi(int(t.s), 1, ST_MAX) - 1]), a), hw)
	_rrect(Rect2(r.position.x + hw, by, hw, bh), Color(POS["jk"].col.darkened(0.30), a), 10, Color(0, 0, 0, 0), 0, 0, 0, 0, 10)
	_text(Vector2(r.position.x + hw, by + 17.0), "만능", TILE_FS, Color(1, 1, 1, a), hw)
	var e := [0.0, 0.25, 0.5, 0.75]
	draw_line(Vector2(r.position.x + 9, r.position.y + 2), Vector2(r.end.x - 9, r.position.y + 2), Color.from_hsv(fposmod(hue + e[0], 1.0), 0.75, 1.0), 3.0)
	draw_line(Vector2(r.end.x - 2, r.position.y + 9), Vector2(r.end.x - 2, r.end.y - 9), Color.from_hsv(fposmod(hue + e[1], 1.0), 0.75, 1.0), 3.0)
	draw_line(Vector2(r.position.x + 9, r.end.y - 2), Vector2(r.end.x - 9, r.end.y - 2), Color.from_hsv(fposmod(hue + e[2], 1.0), 0.75, 1.0), 3.0)
	draw_line(Vector2(r.position.x + 2, r.position.y + 9), Vector2(r.position.x + 2, r.end.y - 9), Color.from_hsv(fposmod(hue + e[3], 1.0), 0.75, 1.0), 3.0)

func _draw_enemy(e) -> void:
	var p := epos(e)
	var half: float = e.r
	var spr_tex: Texture2D = null
	var spr_rect := Rect2()
	if e.boss:
		var tx: Texture2D = tex.get(BOSSES[e.w].img)
		spr_tex = tx
		spr_rect = Rect2(p - Vector2(e.r, e.r), Vector2(e.r, e.r) * 2.0)
		draw_circle(p, e.r + 8, Color(BAD.darkened(0.25), 0.45))
		draw_arc(p, e.r + 9, 0, TAU, 26, Color(BAD, 0.75), 2.5)
		if tx:
			draw_texture_rect(tx, spr_rect, false)
		# 광폭화 오라
		if bool(e.get("enr", false)):
			var ea: float = 0.5 + 0.5 * sin(t_play * 6.0)
			draw_circle(p, e.r + 14.0 + 5.0 * ea, Color(BAD, 0.10 + 0.08 * ea))
			draw_arc(p, e.r + 18.0 + 5.0 * ea, 0, TAU, 30, Color(BAD, 0.45 + 0.35 * ea), 3.0)
		# 가속 돌진 잔상
		if float(e.get("dash", 0.0)) > 0.0:
			for k in range(3):
				var yy: float = -12.0 + float(k) * 12.0
				var ln: float = 20.0 + 10.0 * float(k)
				draw_line(p + Vector2(-e.r - 4.0, yy), p + Vector2(-e.r - 4.0 - ln, yy), Color(1, 0.64, 0.26, 0.72), 3.0)
		# 진실의 방 — 보라 방 + 글자
		if float(e.get("inv", 0.0)) > 0.0:
			var ia: float = 0.5 + 0.5 * sin(t_play * 10.0)
			var rr := Rect2(p - Vector2(e.r + 16, e.r + 16), Vector2(e.r + 16, e.r + 16) * 2.0)
			draw_rect(rr, Color(0.55, 0.38, 0.95, 0.20 + 0.10 * ia))
			draw_rect(rr, Color("#c9a6ff"), false, 3.0)
			_text(Vector2(rr.position.x - 30, rr.position.y - 8), "진실의 방", 20, Color("#e6d6ff"), rr.size.x + 60, true)
		# 보호막 링
		if float(e.get("shield", 0.0)) > 0.0:
			var sa: float = 0.5 + 0.5 * sin(t_play * 9.0)
			draw_circle(p, e.r + 12.0, Color(0.40, 0.80, 1.0, 0.10 + 0.06 * sa))
			draw_arc(p, e.r + 13.0, 0, TAU, 30, Color(0.55, 0.88, 1.0, 0.88), 3.0)
			draw_arc(p, e.r + 7.0, t_play * 2.0, t_play * 2.0 + TAU, 26, Color(0.86, 0.96, 1.0, 0.50 + 0.30 * sa), 1.5)
	elif bool(e.get("clone", false)):
		spr_tex = tex.get(String(e.get("cimg", "")))
		spr_rect = Rect2(p - Vector2(e.r, e.r), Vector2(e.r, e.r) * 2.0)
		draw_arc(p, e.r + 5, 0, TAU, 22, Color(BAD, 0.55), 2.0)
		if spr_tex:
			draw_texture_rect(spr_tex, spr_rect, false, Color(1, 0.75, 0.75, 0.85))
	else:
		var key := _mob_key(e.w)
		var tx2: Texture2D = tex.get(key)
		var sz: float = e.r * 2.0 * float(MOB_SCALE.get(key, 1.6)) * (1.0 + 0.012 * float(e.w))
		half = sz * 0.5
		spr_tex = tx2
		spr_rect = Rect2(p - Vector2(sz, sz) * 0.5, Vector2(sz, sz))
		draw_circle(p + Vector2(0, sz * 0.32), sz * 0.30, Color(0, 0, 0, 0.28))
		if tx2:
			draw_texture_rect(tx2, spr_rect, false)
		else:
			draw_circle(p, e.r + 2, INK)
			draw_circle(p, e.r, Color.from_hsv(fposmod(e.w * 0.13, 1.0), 0.55, 0.85))
	# 피격 섬광 — 스프라이트를 하얗게 태운다
	var fl: float = clamp(float(e.get("flash", 0.0)) / 0.16, 0.0, 1.0)
	if fl > 0.0:
		if spr_tex != null:
			draw_texture_rect(spr_tex, spr_rect, false, Color(1.55, 1.55, 1.6, fl * 0.72))
		draw_circle(p, half * 0.80, Color(1, 1, 1, 0.12 * fl))
		draw_arc(p, half + 4.0, 0, TAU, 22, Color(1, 1, 1, 0.50 * fl), 2.5)
	# 상태 시각화
	if e.stun > 0.0:
		draw_arc(p, half + 7, 0, TAU, 20, GOLD, 3.0)
		_star(p + Vector2(0, -half - 12.0), 5.0 + 2.0 * sin(t_play * 8.0), Color(1, 0.92, 0.5, 0.9), 1.0)
	elif e.charm > 0.0:
		draw_arc(p, half + 7, 0, TAU, 20, Color("#ff7ab8"), 3.0)
	if e.slow > 0.0:
		# 파란 얼음 테두리 + 서리 파티클
		var sa2: float = 0.72 + 0.28 * sin(t_play * 6.0)
		draw_arc(p, half + 6.0, 0, TAU, 22, Color(0.52, 0.84, 1.0, 0.85 * sa2), 3.0)
		draw_arc(p, half + 10.0, t_play * 2.2, t_play * 2.2 + PI * 1.2, 12, Color(0.80, 0.95, 1.0, 0.65), 2.0)
		for k in range(3):
			var ang: float = t_play * 1.6 + float(k) * TAU / 3.0
			var dv := Vector2(cos(ang), sin(ang))
			var ip: Vector2 = p + dv * (half + 5.0)
			var nd := Vector2(-dv.y, dv.x)
			draw_colored_polygon(PackedVector2Array([ip + dv * 5.0, ip + nd * 3.0, ip - dv * 5.0, ip - nd * 3.0]), Color(0.86, 0.97, 1.0, 0.90))
	if float(e.get("sh", 0.0)) > 0.0:
		# 방깎 — 보라·주황 갈라진 링 + 부서진 방패
		var shp: float = 0.6 + 0.4 * sin(t_play * 7.0)
		draw_arc(p, half + 8.0, 0, TAU, 24, Color(0.72, 0.45, 1.0, 0.75 * shp), 2.5)
		draw_arc(p, half + 12.0, -0.6, 0.6, 10, Color(1.0, 0.62, 0.28, 0.85), 3.0)
		_shield_broken(p + Vector2(half * 0.85 + 6.0, -half * 0.55), 9.0)
	if e.bt > 0.0:
		draw_circle(p + Vector2(e.r * 0.7, e.r * 0.7), 4, BAD)
	if e.hp < e.mhp - 0.01 or e.boss:
		var w: float = max(e.r * 2.0, 34.0)
		var f: float = clamp(e.hp / e.mhp, 0.0, 1.0)
		var by: float = p.y - half - 11.0
		if float(e.get("armor", 0.0)) > 0.04:
			_shield_glyph(Vector2(p.x - w * 0.5 - 9.0, by + 3.0), 6.5, float(e.get("armor", 0.0)), float(e.get("sh", 0.0)))
		_rrect(Rect2(p.x - w * 0.5 - 1, by - 1, w + 2, 7), Color(0, 0, 0, 0.68), 3)
		draw_rect(Rect2(p.x - w * 0.5, by, w * f, 5), BAD if e.boss else GOOD)
		draw_rect(Rect2(p.x - w * 0.5, by, w * f, 2), Color(1, 1, 1, 0.22))


# 방어력 방패 — 채운 만큼 단단하고, 방깎을 맞으면 주황으로 갈라진다
func _shield_glyph(c: Vector2, s: float, ar: float, sh: float) -> void:
	var pts := PackedVector2Array([c + Vector2(-s * 0.8, -s * 0.9), c + Vector2(s * 0.8, -s * 0.9),
		c + Vector2(s * 0.7, s * 0.2), c + Vector2(0, s), c + Vector2(-s * 0.7, s * 0.2)])
	draw_colored_polygon(pts, Color(0.06, 0.09, 0.12, 0.85))
	var lvl2: float = clamp(ar * (1.0 - sh), 0.0, 1.0)
	draw_colored_polygon(PackedVector2Array([c + Vector2(-s * 0.55, -s * 0.6), c + Vector2(s * 0.55, -s * 0.6),
		c + Vector2(s * 0.5, s * 0.1), c + Vector2(0, s * 0.6 * lvl2), c + Vector2(-s * 0.5, s * 0.1)]),
		Color(0.55, 0.78, 1.0, 0.95) if sh < 0.01 else Color(1.0, 0.62, 0.28, 0.95))
	draw_polyline(pts, Color(1, 1, 1, 0.55), 1.2)
	if sh > 0.01:
		draw_line(c + Vector2(-s * 0.5, -s * 0.5), c + Vector2(s * 0.2, 0.0), Color(1, 0.9, 0.6, 0.95), 1.6)
		draw_line(c + Vector2(s * 0.2, 0.0), c + Vector2(-s * 0.1, s * 0.7), Color(1, 0.9, 0.6, 0.95), 1.6)


func _shield_broken(c: Vector2, s: float) -> void:
	var pts := PackedVector2Array([c + Vector2(-s * 0.8, -s * 0.9), c + Vector2(s * 0.8, -s * 0.9),
		c + Vector2(s * 0.7, s * 0.2), c + Vector2(0, s), c + Vector2(-s * 0.7, s * 0.2)])
	draw_polyline(pts, Color(0.80, 0.55, 1.0, 0.75), 1.6)
	draw_line(c + Vector2(-s * 0.45, -s * 0.85), c + Vector2(s * 0.15, -s * 0.05), Color(1, 0.66, 0.32, 0.95), 1.6)
	draw_line(c + Vector2(s * 0.15, -s * 0.05), c + Vector2(-s * 0.12, s * 0.85), Color(1, 0.66, 0.32, 0.95), 1.6)

# 선택한 타워가 지금 노리는 적 — 타겟 우선순위가 실제로 먹는지 눈으로 확인
func _draw_target_mark() -> void:
	if sel_cell < 0 or sel_cell >= cells.size() or cells[sel_cell] == null:
		return
	if state != "play" or syn_open or rec_open or mis_open:
		return
	var i := sel_cell
	var a := t_ab(cells[i])
	var tm := int(cells[i].get("tm", 0))
	var e = _target(cell_rect(i).get_center(), tower_rng(i), a.get("pick", ""), tm)
	if e == null:
		return
	var p := epos(e)
	var tc: Color = TM_COL[tm % 3]
	var rr: float = e.r + 12.0 + 2.0 * sin(t_play * 5.0)
	draw_arc(p, rr, 0, TAU, 24, Color(tc, 0.88), 2.0)
	for k in range(4):
		var ang: float = TAU * float(k) * 0.25 + t_play * 0.7
		var v := Vector2(cos(ang), sin(ang))
		draw_line(p + v * (rr + 3.0), p + v * (rr + 9.0), Color(tc, 0.88), 2.0)


func _mob_key(w: int) -> String:
	# 4종이 13웨이브 단위로 자연스럽게 바뀌며 50웨이브까지 이어진다
	if w <= 13:
		return "mob_slime"
	if w <= 26:
		return "mob_goblin"
	if w <= 39:
		return "mob_mage"
	return "mob_golem"


func _bar(r: Rect2, f: float, c: Color) -> void:
	draw_rect(r, Color(0, 0, 0, 0.45))
	draw_rect(Rect2(r.position, Vector2(r.size.x * clamp(f, 0.0, 1.0), r.size.y)), c)


func _draw_hud() -> void:
	draw_rect(Rect2(0, 0, W, MAP_T), Color(0, 0, 0, 0.35))
	_draw_syn()
	_text(Vector2(20, 48), "WAVE", 20, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(90, 50), "%d/%d" % [max(wave, 1), WAVES], 34, Color.WHITE, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_bar(Rect2(20, 62, 200, 10), 1.0 - wave_t / WAVE_SEC if wave > 0 else 0.0, Color("#ffffffaa"))
	var lc := GOOD if lives > 10 else (GOLD if lives > 5 else BAD)
	_heart(Vector2(262, 38), 13, lc)
	var ls := "%d" % lives
	_text(Vector2(284, 50), ls, _fit(ls, 74.0, 34), lc, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	draw_circle(Vector2(390, 38), 14, GOLD)
	draw_circle(Vector2(390, 38), 14, INK, false, 2.0)
	var gs := "%d" % gold
	_text(Vector2(412, 50), gs, _fit(gs, 66.0, 32), GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_draw_entry_buttons()
	var b = _enemy(boss_id) if boss_id >= 0 else null
	if b != null:
		var info: Dictionary = BOSSES[b.w]
		var tx: Texture2D = tex.get(info.img)
		if tx:
			draw_texture_rect(tx, Rect2(16, 80, 38, 38), false)
		var bn: String = String(info.nm)
		_text(Vector2(62, 106), bn, _fit(bn, 142.0, 19), Color.WHITE, 148.0, true, HORIZONTAL_ALIGNMENT_LEFT)
		var gks: String = _boss_gk_nm(int(b.w))
		if gks != "":
			var gcol: Color = BAD if bool(b.get("enr", false)) else (Color("#c9a6ff") if BOSS_MEME.has(int(b.w)) else Color("#ffb347"))
			_rrect(Rect2(236, 74, 228, 24), Color(gcol, 0.20), 7, Color(gcol, 0.70), 2)
			_text(Vector2(236, 92), gks, _fit(gks, 214.0, 14), Color(gcol.lightened(0.35), 0.98), 228)
		_bar(Rect2(236, 101, 228, 17), b.hp / b.mhp, BAD)
		if float(b.get("shield", 0.0)) > 0.0:
			_rrect(Rect2(236, 120, 228, 3), Color(0.48, 0.84, 1.0, 0.92), 2)
	elif wave > 0:
		var nb := 0
		for k in BOSSES.keys():
			if int(k) > wave and (nb == 0 or int(k) < nb):
				nb = int(k)
		if nb > 0:
			var tx2: Texture2D = tex.get(BOSSES[nb].img)
			if tx2:
				draw_texture_rect(tx2, Rect2(16, 80, 38, 38), false, Color(1, 1, 1, 0.6))
			_text(Vector2(62, 108), ("관문 · WAVE %d" if is_gate(nb) else "보스 · WAVE %d") % nb, 20, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_draw_ecall()


# ── 3단계: 조기 호출 버튼 ──
func _draw_ecall() -> void:
	var r := r_ecall()
	var cy := r.get_center().y
	var tw := r.size.x - 64.0
	if not ecall_avail():
		if wmap and state == "play":   # 가로는 자리를 늘 보여 준다(어디 있는지 알게)
			_rrect(r, Color(0.07, 0.09, 0.06, 0.85), 12, Color(1, 1, 1, 0.14), 2)
			_text(Vector2(r.position.x + 18, cy - 2.0), "조기호출", 22, Color(1, 1, 1, 0.38), tw, false, HORIZONTAL_ALIGNMENT_LEFT)
			# 글자 대신 출현 진행 막대 — 다 차면 버튼이 켜진다
			var tot := SPAWN_N if not BOSSES.has(wave) else SPAWN_N / 2
			var fr := 1.0 if gate_alive() or wave >= WAVES or tot <= 0 else clampf(float(tot - spawn_left) / float(tot), 0.0, 1.0)
			var br := Rect2(r.position.x + 18, cy + 12.0, r.size.x - 36.0, 6.0)
			_rrect(br, Color(1, 1, 1, 0.10), 3)
			if fr > 0.0:
				_rrect(Rect2(br.position, Vector2(br.size.x * fr, br.size.y)), Color(GOLD, 0.45), 3)
		return
	var pulse: float = 0.5 + 0.5 * sin(t_play * 5.0)
	_rrect(Rect2(r.position + Vector2(0, 4), r.size), Color(0, 0, 0, 0.35), 12)
	_rrect(r, Color(0.16, 0.24, 0.08, 0.97), 12, Color(GOLD, 0.55 + 0.45 * pulse), 3)
	_rrect(r.grow(3.0 + 2.0 * pulse), Color(0, 0, 0, 0), 14, Color(GOLD, 0.15 + 0.35 * pulse), 2)
	for k in range(2):
		var x0 := r.position.x + 14.0 + float(k) * 15.0
		draw_colored_polygon(PackedVector2Array([Vector2(x0, cy - 12), Vector2(x0 + 14, cy), Vector2(x0, cy + 12)]), Color(GOLD, 0.75 + 0.25 * pulse))
	var bs := "조기호출 +%dG" % ecall_bonus()
	_text(Vector2(r.position.x + 52, cy + 1.0), bs, _fit(bs, tw, 24), Color.WHITE, tw, true, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(r.position.x + 52, cy + 21.0), "다음 웨이브 -%d초" % int(ceil(wave_t)), 13, Color(GOLD, 0.9), tw, false, HORIZONTAL_ALIGNMENT_LEFT)


func _syn_chip_rect(k: int) -> Rect2:
	if wmap:
		if k < 5:
			return Rect2(_sb5(k), 138, SBW, 62)
		return Rect2(SX, 206, SIDE_W - SX * 2.0, 24)
	var x0 := 8.0
	if k < 5:
		return Rect2(x0 + k * (SYN_CHIP_W + SYN_CHIP_GAP), SYN_Y, SYN_CHIP_W, SYN_H)
	var w := W - 16.0 - 5.0 * (SYN_CHIP_W + SYN_CHIP_GAP) - SYN_CHIP_GAP
	return Rect2(x0 + 5.0 * (SYN_CHIP_W + SYN_CHIP_GAP), SYN_Y, w, SYN_H)


func _draw_syn() -> void:
	if wmap:
		_draw_syn_wide()
		return
	for k in range(6):
		var r := _syn_chip_rect(k)
		draw_rect(r, Color(0.06, 0.09, 0.06, 0.92))   # 밑에 지나가는 지도 글자가 비치지 않게
		if k < 5:
			var p: String = POS_KEYS[k]
			var n: int = int(syn_n.get(p, 0))
			var tr := syn_tier(p)
			var col: Color = POS[p].col
			var act := tr > 0
			draw_rect(r, Color(col, 0.55 if act else 0.14))
			draw_rect(r, Color(col, 1.0 if tr == 2 else (0.85 if tr == 1 else 0.28)), false, 3.0 if tr == 2 else 1.5)
			# 2026-12-14 사장님 「상단에 탑1 정글2 미드4 … 처럼 보유 유닛 수」 — 시너지 n/4 대신 실제 보유 수
			_text(Vector2(r.position.x, r.position.y + 19), "%s %d%s" % [POS[p].nm, n, (" ★" if tr == 2 else "")], 16, Color(1, 1, 1, 1.0 if (act or n > 0) else 0.45), r.size.x)
			if tr == 2:
				draw_circle(Vector2(r.end.x - 7, r.position.y + 7), 3.0, GOLD)
		else:
			var cnt := 0
			for p2 in POS_KEYS:
				if int(syn_n.get(p2, 0)) > 0:
					cnt += 1
			draw_rect(r, Color(GOLD, 0.5 if syn_full else 0.10))
			draw_rect(r, Color(GOLD, 1.0 if syn_full else 0.28), false, 3.0 if syn_full else 1.5)
			_text(Vector2(r.position.x, r.position.y + 19), "풀스쿼드 ON" if syn_full else "풀스쿼드 %d/5" % cnt, 14, Color(1, 1, 1, 1.0 if syn_full else 0.5), r.size.x)


# 가로: 포지션별 보유 유닛 수(큰 숫자) — 누르면 시너지 설명 팝업
func _draw_syn_wide() -> void:
	for k in range(5):
		var r := _syn_chip_rect(k)
		var p: String = POS_KEYS[k]
		var n: int = int(syn_n.get(p, 0))
		var tr := syn_tier(p)
		var col: Color = POS[p].col
		_rrect(r, Color(col, 0.50 if tr > 0 else (0.22 if n > 0 else 0.10)), 8, Color(col, 1.0 if tr == 2 else (0.85 if tr == 1 else 0.35)), 3 if tr == 2 else 2)
		_text(Vector2(r.position.x, r.position.y + 20), POS[p].nm, 15, Color(1, 1, 1, 0.9 if n > 0 else 0.5), r.size.x)
		_text(Vector2(r.position.x, r.position.y + 53), "%d" % n, 30, Color.WHITE if n > 0 else Color(1, 1, 1, 0.4), r.size.x, true)
		for q in range(tr):
			_star(Vector2(r.end.x - 9.0 - q * 13.0, r.position.y + 10.0), 5.0, GOLD, 1.0)
	var fr := _syn_chip_rect(5)
	var cnt := 0
	for p2 in POS_KEYS:
		if int(syn_n.get(p2, 0)) > 0:
			cnt += 1
	_rrect(fr, Color(GOLD, 0.40 if syn_full else 0.08), 6, Color(GOLD, 1.0 if syn_full else 0.28), 2 if syn_full else 1)
	var fs := "풀스쿼드 ON · 전 타워 피해·공속 +10%" if syn_full else "풀스쿼드 %d/5 ›" % cnt
	_text(Vector2(fr.position.x, fr.position.y + 17), fs, 14, Color(1, 1, 1, 1.0 if syn_full else 0.6), fr.size.x)


func _draw_syn_panel() -> void:
	var h := 52.0 + 5.0 * 48.0 + 66.0
	var r := Rect2(16, SYN_Y + SYN_H + 8, W - 32, h)
	draw_rect(r, Color(0.05, 0.07, 0.04, 0.97))
	draw_rect(r, GOLD, false, 3.0)
	_text(Vector2(32, r.position.y + 32), "포지션 시너지", 26, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_x_icon(Vector2(r.end.x - 30, r.position.y + 26), 0.6)
	var y := r.position.y + 56
	for k in range(5):
		var p: String = POS_KEYS[k]
		var n: int = int(syn_n.get(p, 0))
		var tr := syn_tier(p)
		var col: Color = POS[p].col
		draw_rect(Rect2(32, y, 4, 40), col)
		_text(Vector2(44, y + 18), "%s %d개" % [POS[p].nm, n], 19, col, -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		var t2c := Color(1, 1, 1, 0.88) if tr >= 1 else Color(1, 1, 1, 0.34)
		var t4c := Color(1, 1, 1, 0.88) if tr >= 2 else Color(1, 1, 1, 0.34)
		_text(Vector2(150, y + 16), "2개 " + str(SYN_DESC[p].t2), 15, t2c, 560, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(150, y + 36), "4개 " + str(SYN_DESC[p].t4), 15, t4c, 560, false, HORIZONTAL_ALIGNMENT_LEFT)
		y += 48
	draw_rect(Rect2(32, y + 2, W - 64, 56), Color(GOLD, 0.5 if syn_full else 0.08))
	draw_rect(Rect2(32, y + 2, W - 64, 56), Color(GOLD, 1.0 if syn_full else 0.3), false, 2.0)
	_text(Vector2(44, y + 22), "풀스쿼드", 18, GOLD, -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(44, y + 44), SYN_FULL_TXT, 14, Color(1, 1, 1, 0.85), W - 88, false, HORIZONTAL_ALIGNMENT_LEFT)


func _draw_entry_buttons() -> void:
	# 조합 — 재료가 모이면 금테가 반짝인다(히든 조합이 없으면 그리지 않는다)
	var pulse: float = 0.5 + 0.5 * sin(t_play * 6.5)
	if REC_KEYS.is_empty():
		_draw_entry_rest(pulse)
		return
	var hot := rec_ok.size() > 0
	_btn(r_rec(), Color(0.10, 0.16, 0.09, 0.92), Color(GOLD, 0.55 + 0.45 * pulse) if hot else Color(1, 1, 1, 0.16))
	if hot:
		_rrect(r_rec().grow(3.0), Color(0, 0, 0, 0), 5, Color(GOLD, 0.30 + 0.55 * pulse), 2)
	_text(Vector2(r_rec().position.x, r_rec().position.y + 26), "조합", 21, Color.WHITE if hot else Color(1, 1, 1, 0.72), r_rec().size.x, hot)
	_text(Vector2(r_rec().position.x, r_rec().position.y + 43), ("합성 %d" % rec_ok.size()) if hot else "도감 4", 12,
		GOLD if hot else Color(1, 1, 1, 0.40), r_rec().size.x)
	if hot:
		draw_circle(Vector2(r_rec().end.x - 8, r_rec().position.y + 8), 4.0 + 2.0 * pulse, Color(1, 0.95, 0.55, 0.55 + 0.45 * pulse))
	_draw_entry_rest(pulse)


func _draw_entry_rest(_pulse: float) -> void:
	# 미션
	var dn := _mis_done_n()
	var all_done := mis.size() > 0 and dn >= mis.size()
	_btn(r_mis(), Color(0.09, 0.13, 0.19, 0.92), GOLD if all_done else Color("#6fb2f0", 0.75))
	_text(Vector2(r_mis().position.x, r_mis().position.y + 26), "미션", 21, Color.WHITE, r_mis().size.x)
	_text(Vector2(r_mis().position.x, r_mis().position.y + 43), "%d/%d" % [dn, mis.size()], 13,
		GOLD if all_done else Color("#9ed2ff"), r_mis().size.x)
	if all_done:
		_star(Vector2(r_mis().end.x - 9, r_mis().position.y + 9), 6.0, GOLD, 1.0)


func _need_txt(nd: Dictionary) -> String:
	if nd.has("all"):
		var nm: Array = []
		for p in nd.all:
			nm.append(String(POS[p].nm))
		return "%s %s+" % ["·".join(nm), STAGE_TAG[int(nd.s) - 1]]
	if nd.has("jk"):
		return "조커"
	return "%s %s+" % [POS[nd.p].nm, STAGE_TAG[int(nd.s) - 1]]


func _rec_row_rect(i: int) -> Rect2:
	return Rect2(24, PANEL_Y + 74 + i * 100, W - 48, 92)


func _rec_btn_rect(i: int) -> Rect2:
	var r := _rec_row_rect(i)
	return Rect2(r.end.x - 112, r.position.y + 26, 96, 40)


func _mis_row_rect(i: int) -> Rect2:
	return Rect2(24, PANEL_Y + 78 + i * 78, W - 48, 70)


func _draw_rec_panel() -> void:
	draw_rect(Rect2(0, PANEL_Y, W, H - PANEL_Y), Color(0.02, 0.04, 0.02, 0.90))
	var ph := 74.0 + REC_KEYS.size() * 100.0 + 44.0
	var pr := Rect2(12, PANEL_Y + 6, W - 24, ph)
	_rrect(pr, Color(0.05, 0.08, 0.05, 0.99), 16, Color(GOLD, 0.85), 3)
	_text(Vector2(28, PANEL_Y + 44), "히든 조합식 · 0티어", 27, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_x_icon(Vector2(pr.end.x - 30, PANEL_Y + 36), 0.6)
	_text(Vector2(28, PANEL_Y + 64), "재료 모으기 → 원클릭 합성 · 재료 소모", 14, Color(1, 1, 1, 0.52), W - 56, false, HORIZONTAL_ALIGNMENT_LEFT)
	for i in range(REC_KEYS.size()):
		var k: String = REC_KEYS[i]
		var h: Dictionary = HIDDEN[k]
		var col: Color = h.col
		var ok := rec_ok.has(k)
		var m := _recipe_match(k)
		var r := _rec_row_rect(i)
		_rrect(r, Color(col.darkened(0.88), 0.96) if ok else Color(0.07, 0.09, 0.07, 0.96), 12, Color(col, 0.9 if ok else 0.26), 2)
		if ok:
			var gp: float = 0.5 + 0.5 * sin(t_play * 5.0 + float(i))
			_rrect(r.grow(3.0), Color(0, 0, 0, 0), 13, Color(col, 0.18 + 0.30 * gp), 2)
		_star(Vector2(r.position.x + 20, r.position.y + 22), 9.0, Color(col, 0.95), 1.0)
		_text(Vector2(r.position.x + 34, r.position.y + 28), String(h.nm), 21, Color(1, 1, 1, 0.96), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(r.position.x + 34, r.position.y + 48), "%s · %s · %s" % [POS[h.pos].nm, String(h.ab.nm), String(h.ds[0])], 14,
			Color(1, 1, 1, 0.55), r.size.x - 150, false, HORIZONTAL_ALIGNMENT_LEFT)
		var x := r.position.x + 14
		for j in range(h.need.size()):
			var nd: Dictionary = h.need[j]
			var have: bool = j < m.have.size() and bool(m.have[j])
			var txt := ("O " if have else "X ") + _need_txt(nd)
			var cw: float = font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x + 22
			var cr := Rect2(x, r.position.y + 58, cw, 22)
			_rrect(cr, Color(GOOD, 0.20) if have else Color(BAD, 0.16), 7, Color(GOOD, 0.75) if have else Color(BAD, 0.45), 1)
			_text(Vector2(cr.position.x, cr.position.y + 16), txt, 13, Color(1, 1, 1, 0.92) if have else Color(1, 1, 1, 0.48), cw)
			x += cw + 6
		var br := _rec_btn_rect(i)
		_btn(br, Color("#3f7d34") if ok else Color(0.11, 0.14, 0.11, 0.9), GOLD if ok else Color(1, 1, 1, 0.14))
		var bt: String = "합성" if ok else ("사용함" if rec_used(k) else "재료 %d/%d" % [int(m.got), int(m.total)])
		_text(Vector2(br.position.x, br.position.y + 27), bt, 19,
			Color.WHITE if ok else Color(1, 1, 1, 0.42), br.size.x, ok)
	_text(Vector2(28, pr.end.y - 14), "결과 · 첫 재료 칸에 0티어 · 시너지 포함", 13,
		Color(1, 1, 1, 0.42), W - 56, false, HORIZONTAL_ALIGNMENT_LEFT)


func _draw_mis_panel() -> void:
	draw_rect(Rect2(0, PANEL_Y, W, H - PANEL_Y), Color(0.02, 0.03, 0.05, 0.90))
	var ph := 78.0 + mis.size() * 78.0 + 38.0
	var pr := Rect2(12, PANEL_Y + 6, W - 24, ph)
	_rrect(pr, Color(0.05, 0.07, 0.09, 0.99), 16, Color("#6fb2f0", 0.85), 3)
	var dn := _mis_done_n()
	_text(Vector2(28, PANEL_Y + 44), "미션 %d/%d" % [dn, mis.size()], 27, Color("#cfe6ff"), -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_x_icon(Vector2(pr.end.x - 30, PANEL_Y + 36), 0.6)
	_text(Vector2(28, PANEL_Y + 66), "판마다 갱신 · 즉시 지급 · 올클리어 금화 +%d" % MIS_ALL_GOLD, 14, Color(1, 1, 1, 0.52), W - 56, false, HORIZONTAL_ALIGNMENT_LEFT)
	for i in range(mis.size()):
		var m: Dictionary = mis[i]
		var r := _mis_row_rect(i)
		var cur := _mission_cur(String(m.k))
		var goal := int(m.goal)
		var done := bool(m.done)
		var bc: Color = GOLD if done else Color("#6fb2f0")
		_rrect(r, Color(bc.darkened(0.88), 0.96) if done else Color(0.08, 0.10, 0.13, 0.96), 12, Color(bc, 0.85 if done else 0.22), 2)
		_text(Vector2(r.position.x + 14, r.position.y + 26), String(m.nm), 19, Color(1, 1, 1, 0.96 if not done else 1.0), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(r.end.x - 110, r.position.y + 26), "달성" if done else "%d/%d" % [mini(cur, goal), goal], 18,
			GOLD if done else Color("#9ed2ff"), 96, false, HORIZONTAL_ALIGNMENT_RIGHT)
		var bw := r.size.x - 28.0
		var bar := Rect2(r.position.x + 14, r.position.y + 36, bw - 120.0, 10)
		_bar(bar, float(mini(cur, goal)) / float(max(goal, 1)), GOLD if done else Color("#4f8fe0"))
		_text(Vector2(r.position.x + 14, r.position.y + 62), "보상 · %s" % m.rtxt, 14,
			GOLD if done else Color(1, 1, 1, 0.55), r.size.x - 28, false, HORIZONTAL_ALIGNMENT_LEFT)
		if done:
			_star(Vector2(r.end.x - 132, r.position.y + 20), 6.0, Color(1, 0.92, 0.5, 0.95), 1.0)


func _draw_toasts() -> void:
	for i in range(toasts.size()):
		var t: Dictionary = toasts[i]
		var el: float = float(t.t0) - float(t.t)
		var al: float = clampf(float(t.t) * 3.0, 0.0, 1.0) * clampf(el * 5.0, 0.0, 1.0)
		if al <= 0.01:
			continue
		var w := 470.0
		var x := (W - w) * 0.5
		var y: float = 168.0 + float(i) * 54.0 - (1.0 - clampf(el * 5.0, 0.0, 1.0)) * 12.0
		_rrect(Rect2(x + 3, y + 4, w, 48), Color(0, 0, 0, 0.35 * al), 12)
		_rrect(Rect2(x, y, w, 48), Color(0.10, 0.14, 0.08, 0.94 * al), 12, Color(GOLD, 0.95 * al), 2)
		_star(Vector2(x + 26, y + 24), 9.0, Color(GOLD, al), al)
		_text(Vector2(x + 40, y + 21), String(t.s), _fit(String(t.s), w - 150.0, 17), Color(1, 1, 1, al), w - 56, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(x + 40, y + 40), String(t.sub), 15, Color(GOLD, al), w - 56, false, HORIZONTAL_ALIGNMENT_LEFT)


func _heart(c: Vector2, r: float, col: Color) -> void:
	draw_circle(c + Vector2(-r * 0.5, -r * 0.2), r * 0.6, col)
	draw_circle(c + Vector2(r * 0.5, -r * 0.2), r * 0.6, col)
	draw_colored_polygon(PackedVector2Array([c + Vector2(-r * 1.05, 0), c + Vector2(r * 1.05, 0), c + Vector2(0, r * 1.1)]), col)


func _btn(r: Rect2, bg: Color, border: Color) -> void:
	draw_rect(r, bg)
	draw_rect(r, border, false, 3.0)


func _draw_tut() -> void:
	var pulse: float = 0.5 + 0.5 * sin(t_play * 4.0)
	_rrect(R_TUT, Color(0.05, 0.08, 0.05, 0.90), 12, Color(GOLD, 0.55 + 0.45 * pulse), 3)
	_text(Vector2(R_TUT.position.x + 14, R_TUT.position.y + 36), String(TUT_TXT[tut]), _fit(String(TUT_TXT[tut]), R_TUT.size.x - 90.0, 22), Color.WHITE, R_TUT.size.x - 90.0, false, HORIZONTAL_ALIGNMENT_LEFT)
	_x_icon(Vector2(R_TUT.end.x - 30, R_TUT.get_center().y), 0.6)


# 튜토리얼 ①·③ — 눌러야 할 버튼을 깜빡이는 테두리로 가리킨다
func _tut_ring() -> void:
	var r := Rect2()
	if tut == 0:
		r = r_summon()
	elif tut == 2:
		r = _up_rect(0, "atk").merge(_up_rect(4, "spd"))
	else:
		return
	var tp := 0.5 + 0.5 * sin(t_play * 4.0)
	_rrect(r.grow(5.0 + 4.0 * tp), Color(0, 0, 0, 0), 14, Color(GOLD, 0.45 + 0.55 * tp), 4)


func _draw_bottom() -> void:
	var hot := drag_from >= 0 and dragging and cells[drag_from] != null
	var show_i := drag_from if hot else (sel_cell if sel_cell >= 0 and cells[sel_cell] != null and state == "play" else -1)
	var armed := show_i >= 0 and show_i == sell_arm and not hot
	_btn(r_sell(), Color("#c0392b") if armed else (Color("#7a2733") if show_i >= 0 else Color("#3a1d22")), Color.WHITE if armed else BAD)
	_text(Vector2(r_sell().position.x, r_sell().position.y + 56), "한 번 더" if armed else "판매", 30 if armed else 32, Color.WHITE, r_sell().size.x)
	if show_i >= 0:
		_text(Vector2(r_sell().position.x, r_sell().position.y + 100), "+%d" % _sell_val(cells[show_i].s), 26, GOLD, r_sell().size.x)
	var ok := gold >= summon_cost() and _empty_cells().size() > 0
	_btn(r_summon(), Color("#3f7d34") if ok else Color("#33402f"), GOLD if ok else Color("#ffffff33"))
	_text(Vector2(r_summon().position.x, r_summon().position.y + 62), "소환", 44, Color.WHITE if ok else Color(1, 1, 1, 0.45), r_summon().size.x, true)
	if free_sum > 0:
		_text(Vector2(r_summon().position.x, r_summon().position.y + 104), "무료 %d" % free_sum, 26, GOOD, r_summon().size.x, true)
	else:
		draw_circle(Vector2(r_summon().get_center().x - 30, r_summon().position.y + 95), 11, GOLD)
		_text(Vector2(r_summon().get_center().x - 14, r_summon().position.y + 105), "%d" % summon_cost(), 28, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_btn(r_speed(), Color("#26303a"), Color("#ffffff55"))
	_text(Vector2(r_speed().position.x, r_speed().position.y + 62), "속도", 18, Color(1, 1, 1, 0.7), r_speed().size.x)
	if not spd_ok_c and not net_on:
		_padlock(Vector2(r_speed().end.x - 18.0, r_speed().position.y + 20.0), 14.0, Color(1, 1, 1, 0.75))
	if net_on:
		_text(Vector2(r_speed().position.x, r_speed().position.y + 100), "x%s" % _spd_txt(net_spd), 26, Color("#8fe0ff"), r_speed().size.x)
	else:
		_text(Vector2(r_speed().position.x, r_speed().position.y + 100), "x%d" % speed_x, 30, Color.WHITE, r_speed().size.x)
	_btn(r_pause(), Color("#26303a"), Color("#ffffff55"))
	var pc0 := Vector2(r_pause().get_center().x, r_pause().position.y + 50)
	draw_rect(Rect2(pc0.x - 11, pc0.y - 15, 8, 30), Color.WHITE)
	draw_rect(Rect2(pc0.x + 3, pc0.y - 15, 8, 30), Color.WHITE)
	_text(Vector2(r_pause().position.x, r_pause().position.y + 100), "정지", 18, Color(1, 1, 1, 0.7), r_pause().size.x)
	if wmap:
		_draw_up_wide()
		return
	for col in range(5):
		var p: String = POS_KEYS[col]
		var x := UP_X + col * (UP_CW + UP_GAP)
		var pc: Color = POS[p].col
		draw_rect(Rect2(x, UP_Y, UP_CW, 28), Color(pc, 0.8))
		_text(Vector2(x, UP_Y + 22), POS[p].nm, 20, INK, UP_CW)
		for kind in ["atk", "spd"]:
			var r := _up_rect(col, kind)
			var lv: int = up_atk[p] if kind == "atk" else up_spd[p]
			var c := up_cost(kind, p)
			var can := lv < UP_MAX and gold >= c
			_btn(r, Color("#2e3b2a") if can else Color("#232a21"), pc if can else Color("#ffffff22"))
			_text(Vector2(r.position.x + 8, r.position.y + 28), "공격" if kind == "atk" else "공속", 19, Color(1, 1, 1, 0.75), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
			_text(Vector2(r.position.x, r.position.y + 28), "Lv%d " % lv, 19, Color.WHITE, r.size.x - 6, false, HORIZONTAL_ALIGNMENT_RIGHT)
			if lv >= UP_MAX:
				_text(Vector2(r.position.x, r.position.y + 70), "MAX", 24, GOLD, r.size.x)
			elif c == 0:
				_text(Vector2(r.position.x, r.position.y + 70), "무료 %d" % free_up, 22, GOOD, r.size.x)
			else:
				draw_circle(Vector2(r.position.x + 40, r.position.y + 62), 9, GOLD if can else Color(GOLD, 0.4))
				_text(Vector2(r.position.x + 54, r.position.y + 71), "%d" % c, 24, GOLD if can else Color(GOLD, 0.4), -1, false, HORIZONTAL_ALIGNMENT_LEFT)


# 가로: 강화 단추를 작게(포지션 머리 + 공격·공속 두 줄)
func _draw_up_wide() -> void:
	for col in range(5):
		var p: String = POS_KEYS[col]
		var x := _sb5(col)
		var pc: Color = POS[p].col
		_rrect(Rect2(x, WR_UP_Y, SBW, 20), Color(pc, 0.8), 5)
		_text(Vector2(x, WR_UP_Y + 16), POS[p].nm + " 강화", 14, INK, SBW)
		for kind in ["atk", "spd"]:
			var r := _up_rect(col, kind)
			var lv: int = up_atk[p] if kind == "atk" else up_spd[p]
			var c := up_cost(kind, p)
			var can := lv < UP_MAX and gold >= c
			_btn(r, Color("#2e3b2a") if can else Color("#232a21"), pc if can else Color("#ffffff22"))
			_text(Vector2(r.position.x + 5, r.position.y + 16), ("공격 %d" if kind == "atk" else "공속 %d") % lv, 14, Color(1, 1, 1, 0.8), r.size.x - 8, false, HORIZONTAL_ALIGNMENT_LEFT)
			if lv >= UP_MAX:
				_text(Vector2(r.position.x, r.position.y + 36), "MAX", 16, GOLD, r.size.x)
			elif c == 0:
				_text(Vector2(r.position.x, r.position.y + 36), "무료 %d" % free_up, 15, GOOD, r.size.x)
			else:
				draw_circle(Vector2(r.position.x + 18, r.position.y + 30), 6, GOLD if can else Color(GOLD, 0.4))
				_text(Vector2(r.position.x + 28, r.position.y + 36), "%d" % c, 17, GOLD if can else Color(GOLD, 0.4), -1, false, HORIZONTAL_ALIGNMENT_LEFT)


func _draw_mute() -> void:
	var c := r_mute().get_center()
	var on := not muted and (vol_bgm > 0.01 or vol_sfx > 0.01)
	_btn(r_mute(), Color(0.1, 0.13, 0.1, 0.85), Color("#ffcf3f") if on else Color(1, 1, 1, 0.35))
	draw_rect(Rect2(c.x - 15, c.y - 4, 6, 8), Color(1, 1, 1, 0.9))
	draw_colored_polygon(PackedVector2Array([Vector2(c.x - 9, c.y - 8), Vector2(c.x - 2, c.y - 14), Vector2(c.x - 2, c.y + 14), Vector2(c.x - 9, c.y + 8)]), Color(1, 1, 1, 0.9))
	if on:
		draw_arc(Vector2(c.x - 2, c.y), 8.0, -0.9, 0.9, 12, GOLD, 2.0)
		draw_arc(Vector2(c.x - 2, c.y), 14.0, -0.9, 0.9, 16, GOLD, 2.0)
	else:
		draw_line(Vector2(c.x + 3, c.y - 13), Vector2(c.x + 15, c.y + 13), BAD, 3.5)


func _info_sp(i: int):
	var t = cells[i]
	if t.get("jk", false) or is_hidden(t):
		return null
	return SPECIAL.get(members[t.m].key)


# 정보 패널에 적힐 개조식 줄 — 패널 높이 계산과 공유
func _info_lines(i: int) -> Array:
	var t = cells[i]
	var jk: bool = t.get("jk", false)
	var hd: bool = is_hidden(t)
	var a := t_ab(t)
	var p := tower_pos(t)
	var ds: Array = []
	if hd:
		ds = (HIDDEN[t.hd].ds as Array).duplicate()
	else:
		ds = a.ds.duplicate()
	if not jk and not hd and bool(members[t.m].get("flex", false)):
		ds.append("부포지션 · %s 겸임" % POS[p].nm)
	if not jk and not hd:
		var cc := dlg_concept(String(members[t.m].key))      # 기획서 한 줄 컨셉(2026-12-16)
		if cc != "":
			ds.insert(0, "컨셉 · " + cc)
	if hd:
		var parts: Array = []
		for nd in HIDDEN[t.hd].need:
			parts.append(_need_txt(nd))
		ds.append("히든 조합 · 재료 " + ", ".join(parts))
	if not jk and not hd and syn_tier(p) > 0:
		var tr0 := syn_tier(p)
		var sd: Dictionary = SYN_DESC.get(p, {})
		ds.append("시너지 %s %d개 · %s" % [POS[p].nm, int(syn_n.get(p, 0)), String(sd.get("t%d" % int(SYN_T[tr0 - 1]), ""))])
	if syn_full:
		ds.append("풀스쿼드 · 전 타워 피해·공속 +10%, 처치 금화 +1")
	var bk := buff_at(i)
	if bk != "":
		ds.append("버프 타일 · %s" % BUFF[bk].ds)
	for rk in t_roles(t):
		ds.append("역할 · %s (%s)" % [ROLE[rk].nm, ROLE[rk].ds])
	if choke_cells.has(i):
		ds.append("요충지 · 피해 +12% · 사거리 +8%")
	if spot_hill[i]:
		ds.append("고지대 · 피해 +%d%% · 사거리 +%d%%" % [int(round((HILL_DMG - 1.0) * 100.0)), int(round((HILL_RNG - 1.0) * 100.0))])
	if _covers_zone(i, CANYON_AT) and _is_aoe(t):
		ds.append("협곡 인접 · 범위 +%d%%" % int(round((CANYON_AOE - 1.0) * 100.0)))
	if t.get("grow", false):
		ds.append("성장형 · 처치 %d → 피해 +%d%%" % [int(t.gk), int(min(float(t.gk) * GROW_PER, GROW_CAP) * 100.0)])
	if p == "jg" and not jk:
		ds.append("정글 강타 · %d초 · 최대 체력 적 ×%d (보스 ×%d)" % [int(SMITE_CD), int(SMITE_X), int(SMITE_X * SMITE_BOSS)])
		ds.append("정글 갱킹 · %d초 · 선두 적 ×%d" % [int(GANK_CD), int(GANK_X)])
	if not jk and not hd:
		if a.has("jgx"):
			ds.append("강한 정글 · %s" % ("발동 중 · 피해 +%d%%" % int(round(float(a.jgx) * 100.0)) if bool(t.get("jgon", false)) else "더 센 정글 타워 없음"))
		if a.has("toprow"):
			ds.append("탑신병자 · %s" % ("맨 윗줄 · 발동 중" if _is_top_row(i) else "맨 윗줄 아님"))
	if float(t.get("ckb", 0.0)) > 0.0:
		ds.append("치킨 · 피해 +%d%% · 공속 +%d%% · %d초" % [int(round(float(t.get("ckd", 0.0)) * 100.0)), int(round(float(t.get("cks", 0.0)) * 100.0)), int(ceil(float(t.ckb)))])
	var tk := t_trait(t)
	if tk != "":
		var on := _trait_mul(i) != Vector2.ONE
		ds.append("특성 · %s: %s%s" % [TRAIT[tk].nm, TRAIT[tk].ds, (" (발동 중)" if on else "")])
	return ds


func _info_h(i: int) -> float:
	var n := _info_lines(i).size()
	return 118.0 + n * 30.0 + (34.0 if _info_sp(i) != null else 0.0) + (8.0 if info_nobtn else 48.0)


func _info_top(i: int) -> float:
	if wmap:
		return maxf(PANEL_Y, (H - _info_h(i)) * 0.5)   # 가로는 「자세히」 팝업 — 화면 가운데
	var cr := cell_srect(i)
	var y: float = cr.end.y + 10.0 if cr.get_center().y < 520 else cr.position.y - _info_h(i) - 10.0
	return clamp(y, MAP_T + 4.0, MAP_B - _info_h(i))


func _tm_rect(i: int) -> Rect2:
	if wmap:
		return Rect2(SX + 14.0, _winfo_chips_end(i) + 70.0, SIDE_W - SX * 2.0 - 28.0, 40)
	return Rect2(32, _info_top(i) + _info_h(i) - 42.0, W - 64 - LK_W - 8.0, 36)


# 2026-12-14 사장님 「자동조합에 휘말리지 않는 타워 잠금」 — 정보창 오른쪽 아래 버튼. 손으로 끌어 합치는 건 그대로 된다.
const LK_W := 132.0
func _lk_rect(i: int) -> Rect2:
	if wmap:
		return Rect2(SX + 14.0, _winfo_chips_end(i) + 118.0, (SIDE_W - SX * 2.0 - 28.0 - 10.0) * 0.5, 40)
	return Rect2(W - 32 - LK_W, _info_top(i) + _info_h(i) - 42.0, LK_W, 36)


func _toggle_lock(i: int) -> void:
	var t = cells[i]
	if t == null:
		return
	t.lk = not t.get("lk", false)
	_float_ui(_lk_rect(i).get_center() + Vector2(-120, -40),
		"잠금 · 자동조합 제외" if t.lk else "잠금 해제", GOLD if t.lk else Color(1, 1, 1, 0.85), 20)
	play_sfx("click")


# 자물쇠 그림(글꼴에 이모지가 없을 수 있어 직접 그린다). c = 몸통 가운데, s = 몸통 너비
# 닫기 표시 — 글자 대신 ✕ 원
func _x_icon(c: Vector2, a: float) -> void:
	draw_circle(c, 15.0, Color(1, 1, 1, 0.10 * a / 0.6))
	draw_arc(c, 15.0, 0.0, TAU, 32, Color(1, 1, 1, a * 0.6), 2.0, true)
	var d := 6.0
	draw_line(c + Vector2(-d, -d), c + Vector2(d, d), Color(1, 1, 1, a), 3.0, true)
	draw_line(c + Vector2(d, -d), c + Vector2(-d, d), Color(1, 1, 1, a), 3.0, true)


# 3단 전환 — 지금 몇 번째인지 점 셋으로(누르면 다음 점)
func _mode_dots(c: Vector2, k: int, col: Color) -> void:
	for j in range(3):
		var p := c + Vector2(0, (float(j) - 1.0) * 10.0)
		if j == k:
			draw_circle(p, 4.2, col.lightened(0.3))
		else:
			draw_arc(p, 3.4, 0.0, TAU, 16, Color(1, 1, 1, 0.45), 1.5, true)


func _padlock(c: Vector2, s: float, col: Color, open := false) -> void:
	var bw := s
	var bh := s * 0.78
	var body := Rect2(c.x - bw * 0.5, c.y - bh * 0.35, bw, bh)
	var sr := s * 0.30
	var sc := Vector2(c.x + (s * 0.22 if open else 0.0), body.position.y - (s * 0.10 if open else 0.0))
	draw_arc(sc, sr, PI, TAU, 12, col, maxf(2.0, s * 0.14))
	var lx: float = sc.x - sr
	var rx: float = sc.x + sr
	draw_line(Vector2(lx, sc.y), Vector2(lx, body.position.y + 1.0), col, maxf(2.0, s * 0.14))
	if not open:
		draw_line(Vector2(rx, sc.y), Vector2(rx, body.position.y + 1.0), col, maxf(2.0, s * 0.14))
	_rrect(body, col, maxf(2.0, s * 0.14))
	draw_circle(Vector2(c.x, body.get_center().y - 1.0), maxf(1.5, s * 0.10), Color(0, 0, 0, 0.75 * col.a))


func _draw_info(i: int) -> void:
	var t = cells[i]
	var jk: bool = t.get("jk", false)
	var hd: bool = is_hidden(t)
	var m: Dictionary = members[t.m] if (not jk and not hd) else {}
	var a := t_ab(t)
	var sp = _info_sp(i)
	var p := tower_pos(t)
	var ds := _info_lines(i)
	var h := _info_h(i)
	var y := _info_top(i)
	var r := Rect2(16, y, W - 32, h)
	draw_rect(r, Color(0.06, 0.08, 0.05, 0.94))
	draw_rect(r, STAGE_COL[t.s - 1], false, 3.0)
	_text(Vector2(32, y + 40), "조커" if jk else (String(HIDDEN[t.hd].nm) if hd else m.n), 30, Color.WHITE, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	var chips: Array = [[("히든" if hd else ("JOKER" if jk else (STAGE_TAG[t.s - 1] if t.s < ST_HID else "0티어"))), STAGE_COL[t.s - 1]], [POS[p].nm, POS[p].col], [a.nm, GOLD],
		["피해 %d" % int(tower_dmg(i)), Color.WHITE], ["%.1f초" % tower_cd(i), Color.WHITE], ["사거리 %d" % int(tower_rng(i)), Color.WHITE]]
	for rk in t_roles(t):
		chips.append([ROLE[rk].nm, ROLE[rk].col])
	var x := 32.0
	for c in chips:
		var w := font.get_string_size(c[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x + 20
		draw_rect(Rect2(x, y + 56, w, 32), Color(c[1], 0.22))
		draw_rect(Rect2(x, y + 56, w, 32), c[1], false, 2.0)
		_text(Vector2(x, y + 79), c[0], 19, Color.WHITE, w)
		x += w + 6
	var ly := y + 118.0
	for d in ds:
		_text(Vector2(36, ly), "· " + str(d), 21, Color(1, 1, 1, 0.85), W - 72, false, HORIZONTAL_ALIGNMENT_LEFT)
		ly += 30
	if sp != null:
		_text(Vector2(36, ly + 2), "「%s」" % sp.ln, 20, Color(1, 1, 1, 0.6), W - 72, false, HORIZONTAL_ALIGNMENT_LEFT)
	if info_nobtn:
		return
	# 타겟팅 전환 — 탭할 때마다 선두 → 강적 → 약적
	var tr := _tm_rect(i)
	var tm := int(t.get("tm", 0)) % 3
	var tc: Color = TM_COL[tm]
	_btn(tr, Color(tc.darkened(0.78), 0.96), Color(tc, 0.85))
	_text(Vector2(tr.position.x + 12, tr.position.y + 25), "타겟 · %s" % TM_NM[tm], 20, Color(tc.lightened(0.35), 1.0), 200.0, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(tr.position.x + 12, tr.position.y + 25), String(TM_DS[tm]), 15, Color(1, 1, 1, 0.72), tr.size.x - 60.0, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_mode_dots(Vector2(tr.end.x - 16.0, tr.get_center().y), tm, tc)
	var lr := _lk_rect(i)
	var lk: bool = t.get("lk", false)
	_btn(lr, Color(0.20, 0.16, 0.04, 0.96) if lk else Color(0.08, 0.1, 0.07, 0.96), GOLD if lk else Color(1, 1, 1, 0.45))
	_padlock(Vector2(lr.position.x + 24.0, lr.get_center().y + 2.0), 16.0, GOLD if lk else Color(1, 1, 1, 0.8), not lk)
	_text(Vector2(lr.position.x + 40.0, lr.position.y + 25), "잠김" if lk else "잠금", 20, GOLD if lk else Color.WHITE, lr.size.x - 48.0)


func _draw_bubbles() -> void:
	for b in bubbles:
		var bp := w2s(b.p)
		var bmr := map_r()
		if not bmr.grow(20.0).has_point(bp):
			continue
		var fs := 22 if not b.boss else 24
		var sz := font.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var bw: float = min(sz.x + 28, W - 16)
		fs = _fit(b.s, bw - 28, fs)
		sz = font.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var bx: float = clamp(bp.x - bw * 0.5, bmr.position.x + 8, bmr.end.x - bw - 8)
		var by: float = max(bp.y - sz.y - 30, bmr.position.y + 4)
		var box := Rect2(bx, by, bw, sz.y + 16)
		var bg := Color.WHITE if not b.boss else Color("#ffe1e4")
		var a: float = clamp(b.t * 4, 0, 1)
		bg.a = a
		var tipx: float = clamp(bp.x, bx + 14, bx + bw - 14)
		draw_colored_polygon(PackedVector2Array([Vector2(tipx - 8, box.end.y - 1), Vector2(tipx + 8, box.end.y - 1), Vector2(tipx, box.end.y + 12)]), bg)
		var sb := StyleBoxFlat.new()
		sb.bg_color = bg
		sb.set_corner_radius_all(14)
		if b.boss:
			sb.border_color = Color(BAD, a)
			sb.set_border_width_all(3)
		draw_style_box(sb, box)
		draw_string(font, Vector2(bx + 14, by + 8 + sz.y * 0.78), b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.13, 0.13, 0.13, a))


# 가로 화면 — 조작판 가운데(아무 칸도 안 골랐을 때) 지형 안내
func _draw_legend() -> void:
	var rows := [
		[Color("#7fe0a8"), "늪", "적 이속 -28%"],
		[Color("#ffb36b"), "협곡", "범위 피해 +30%"],
		[Color("#a9b56a"), "고지대", "피해 +10% · 사거리 +20%"],
		[GOLD, "요충지", "피해 +12% · 사거리 +8%"],
		[Color("#8d8a7c"), "바위·숲", "설치 불가"],
	]
	var h := 70.0 + 46.0 * rows.size() + 92.0
	var r := Rect2(16, (H - h) * 0.5, W - 32, h)   # 가로 「도움말」 팝업 — 화면 가운데
	_rrect(r, Color(0.05, 0.07, 0.05, 0.82), 14, Color(1, 1, 1, 0.12), 2)
	_text(Vector2(36, r.position.y + 42), "지도 보는 법", 24, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(36, r.position.y + 42), "입구 → 우리 진영", 17, Color(1, 1, 1, 0.55), W - 104, false, HORIZONTAL_ALIGNMENT_RIGHT)
	var y := r.position.y + 70.0
	for rw in rows:
		var c: Color = rw[0]
		_rrect(Rect2(36, y + 6, 92, 32), Color(c, 0.18), 8, Color(c, 0.8), 2)
		_text(Vector2(36, y + 29), String(rw[1]), 18, c.lightened(0.2), 92)
		_text(Vector2(146, y + 29), String(rw[2]), 20, Color(1, 1, 1, 0.85), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
		y += 46.0
	_text(Vector2(36, y + 34), "탭 · 정보   끌기 · 이동·합성", 18, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(36, y + 64), "Space · S · 소환", 18, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)


func _dim(a: float) -> void:
	draw_rect(Rect2(-position - modal_o, get_viewport_rect().size), Color(0.04, 0.06, 0.04, a))


func _draw_reward() -> void:
	_text(Vector2(0, 342), "보스 처치!", 58, GOLD, W, true)
	_rule(Vector2(W * 0.5, 366), 108, GOLD)
	for i in range(rewards.size()):
		var k: String = rewards[i]
		var r := _card_rect(i, rewards.size())
		var gm := _is_gamble(k)
		var cc: Color = BAD if gm else GOLD
		_rrect(Rect2(r.position + Vector2(0, 7), r.size), Color(0, 0, 0, 0.35), 16)
		_rrect(r, Color(0.20, 0.07, 0.08, 0.98) if gm else Color(0.13, 0.18, 0.11, 0.98), 16, Color(cc, 0.80), 3)
		if gm:
			# 도박 — 빨간 띠 + 표시
			_rrect(Rect2(r.position, Vector2(r.size.x, 34)), Color(BAD, 0.95), 3, Color(0, 0, 0, 0), 0, 16, 16, 0, 0)
			_text(Vector2(r.position.x, r.position.y + 25), "⚠ 도박", 20, Color.WHITE, r.size.x, true)
		else:
			_rrect(Rect2(r.position, Vector2(r.size.x, 6)), Color(GOLD, 0.95), 3, Color(0, 0, 0, 0), 0, 16, 16, 0, 0)
		var ic := Vector2(r.get_center().x, r.position.y + (96 if gm else 92))
		var pulse: float = 0.5 + 0.5 * sin(t_play * 2.0 + float(i))
		draw_circle(ic, 48 if gm else 52, Color(cc, 0.08 + 0.05 * pulse))
		draw_arc(ic, 48 if gm else 52, 0, TAU, 28, Color(cc, 0.30 + 0.15 * pulse), 2)
		_icon_reward(k, ic, 56 if gm else 62, cc)
		var nm: String = _card_nm(k)
		if k == "gold":
			nm = "금화 +%d" % _reward_gold()
		elif k == "pick":
			nm = "%s 선택권" % STAGE_TAG[_pick_stage() - 1]
		elif k == "joker":
			nm = "조커 %s" % STAGE_TAG[_pick_stage() - 1]
		elif k == "upfree":
			nm = "무료 강화 %d회" % _reward_up()
		elif k == "freesum":
			nm = "무료 소환 %d회" % _reward_sum()
		if gm:
			# 얻는 것 / 잃는 것 — 같은 크기로 두 줄
			_text(Vector2(r.position.x + 6, r.position.y + 180), nm, _fit(nm, r.size.x - 16, 26), Color.WHITE, r.size.x - 12)
			var gs := "+ " + _card_gain(k)
			var ls := "− " + String(CARD_TXT[k].loss)
			_text(Vector2(r.position.x + 8, r.position.y + 214), gs, _fit(gs, r.size.x - 16, 18), GOOD.lightened(0.2), r.size.x - 16)
			_text(Vector2(r.position.x + 8, r.position.y + 242), ls, _fit(ls, r.size.x - 16, 18), Color("#ff8a8a"), r.size.x - 16)
		else:
			_text(Vector2(r.position.x + 6, r.position.y + 200), nm, _fit(nm, r.size.x - 16, 26), Color.WHITE, r.size.x - 12)
			var sub := ""
			match k:
				"pick": sub = "3택 1"
				"joker": sub = "만능 합성"
				"upfree": sub = "강화 비용 0"
				"freesum": sub = "소환 비용 0"
				"life": sub = "목숨 %d → %d · 금화 +%d" % [lives, lives + 5, _reward_life_gold()]
				"gold": sub = "즉시"
				_: sub = _card_ds(k)
			_text(Vector2(r.position.x + 4, r.position.y + 240), sub, _fit(sub, r.size.x - 14, 20), Color(1, 1, 1, 0.72), r.size.x - 8)
		_rrect(Rect2(r.position.x + 16, r.position.y + 262, r.size.x - 32, 26), Color(cc, 0.12), 8, Color(cc, 0.30), 1)
		_text(Vector2(r.position.x + 16, r.position.y + 281), "선택", 17, Color(cc, 0.9), r.size.x - 32)
	_draw_reward_timer()


# 보상·선택권 제한시간 — 카드 아래 가로 게이지 + 남은 초
func _draw_reward_timer() -> void:
	if reward_t0 <= 0.0:
		return
	var k: float = clampf(reward_t / reward_t0, 0.0, 1.0)
	var bw := 440.0
	var r := Rect2((W - bw) * 0.5, 806, bw, 16)
	var c: Color = GOOD if k > 0.5 else (GOLD if k > 0.25 else BAD)
	_rrect(r, Color(1, 1, 1, 0.10), 8)
	if k > 0.0:
		_rrect(Rect2(r.position, Vector2(maxf(16.0, bw * k), r.size.y)), c, 8)
	_text(Vector2(0, 866), "%d" % int(ceil(maxf(0.0, reward_t))), 40, c, W, true)
	_text(Vector2(W * 0.5 + 40, 862), "0초 → 왼쪽 자동", 18, Color(1, 1, 1, 0.45), 160, false, HORIZONTAL_ALIGNMENT_LEFT)


func _draw_pick() -> void:
	var sc: Color = STAGE_COL[pick_stage - 1]
	_text(Vector2(0, 342), "타워 선택권", 54, GOLD, W, true)
	_rule(Vector2(W * 0.5, 366), 108, GOLD)
	_text(Vector2(0, 412), "%s · 3택 1" % STAGE_TAG[pick_stage - 1], 24, Color(1, 1, 1, 0.75), W)
	for i in range(pick_opts.size()):
		var r := _card_rect(i, pick_opts.size())
		_rrect(Rect2(r.position + Vector2(0, 7), r.size), Color(0, 0, 0, 0.35), 16)
		_rrect(r, Color(0.13, 0.18, 0.11, 0.98), 16, Color(sc, 0.75), 3)
		_rrect(Rect2(r.position, Vector2(r.size.x, 6)), Color(sc, 0.95), 3, Color(0, 0, 0, 0), 0, 16, 16, 0, 0)
		_draw_tile({"m": pick_opts[i], "s": pick_stage, "mode": 0}, Rect2(r.position + Vector2(12, 22), Vector2(r.size.x - 24, 240)), 1.0, -1)
		var a: Dictionary = AB[members[pick_opts[i]].ab]
		var sub: String = String(a.ds[0])
		_text(Vector2(r.position.x + 6, r.position.y + 286), sub, _fit(sub, r.size.x - 12, 19), Color(1, 1, 1, 0.8), r.size.x - 12)
		# 2026-12-15 사장님 「선택권 3장 중 내가 보유 중인 타워는 보유중 마크」 — 보드에 같은 사람이 몇 명 있는지(같은 단계면 바로 합칠 수 있다고)
		var own := _owned_of(int(pick_opts[i]))
		if own[0] > 0:
			var pw := 132.0
			var pr2 := Rect2(r.get_center().x - pw * 0.5, r.position.y - 16.0, pw, 32.0)
			_rrect(pr2, Color(GOOD.darkened(0.35), 0.98), 16, Color(1, 1, 1, 0.9), 2)
			_text(Vector2(pr2.position.x, pr2.position.y + 23.0), "보유중 ×%d" % own[0], 20, Color.WHITE, pw, true)
			if own[1] > 0:
				_text(Vector2(r.position.x, r.end.y + 30.0), "합성 가능 ×%d" % own[1], 18, GOOD.lightened(0.3), r.size.x, true)
	_draw_reward_timer()


# 보드 위 같은 클랜원(조커·히든 제외) 수와 그중 선택권 단계와 같은 수
func _owned_of(mi: int) -> Array:
	var n := 0
	var same := 0
	for c in cells:
		if c == null or c.get("jk", false) or is_hidden(c) or int(c.m) != mi:
			continue
		n += 1
		if int(c.s) == pick_stage:
			same += 1
	return [n, same]

func _draw_title() -> void:
	_dim(0.94)
	_text(Vector2(0, 230), "스쿼드 타워디펜스", _fit("스쿼드 타워디펜스", W - 40, 72), GOLD, W, true)
	_text(Vector2(0, 280), "소환 → 합성 → 강화", 24, Color(1, 1, 1, 0.75), W)
	if net_on:
		_text(Vector2(0, 316), "온라인 생존 대결 · 방 %s · %s배속 · %s" % [net_room, _spd_txt(net_spd), DIFF[diff].nm], 22, Color("#8fe0ff"), W)
	if web_ui:
		_btn(R_RANK, Color(0.16, 0.12, 0.04, 0.9), GOLD)
		_text(Vector2(R_RANK.position.x, R_RANK.position.y + 34), "순위표", 24, GOLD, R_RANK.size.x, true)
	# 2026-12-15 사장님 「오늘의 1상 시스템 제거」 — 날짜별 1上 명단 카드를 없애고 관문 보스 줄만 가운데에
	_text(Vector2(0, 560), "관문 보스", 26, Color(1, 1, 1, 0.55), W)
	var x := 80.0
	for w in [20, 50, 80, 100]:
		var tx: Texture2D = tex.get(BOSSES[w].img)
		if tx:
			draw_texture_rect(tx, Rect2(x, 590, 96, 96), false)
		_text(Vector2(x - 20, 710), "W%d" % w, 22, Color(1, 1, 1, 0.7), 136)
		x += 150
	if run_wave > 0:
		_btn(R_CONT, Color("#2d5a7a"), Color("#9fd3ff"))
		_text(Vector2(R_CONT.position.x, R_CONT.position.y + 50), "이어하기 · %s WAVE %d" % [DIFF[run_diff].nm, run_wave], 30, Color.WHITE, R_CONT.size.x, true)
	_btn(R_START, Color("#3f7d34"), GOLD)
	_text(Vector2(R_START.position.x, R_START.position.y + 74), "새로 시작" if run_wave > 0 else "시작", 50, Color.WHITE, R_START.size.x, true)
	for i in range(DIFF.size()):
		var r := _diff_rect(i)
		var dc: Color = DIFF[i].col
		var on := i == diff
		var open := _unlocked(i)
		_btn(r, Color(dc.darkened(0.55), 0.95) if on else Color(0.1, 0.13, 0.1, 0.85), dc if on else Color(1, 1, 1, 0.25 if open else 0.12))
		var nm := String(DIFF[i].nm)
		_text(Vector2(r.position.x, r.position.y + (40 if open else 30)), nm, _fit(nm, r.size.x - 8, 24), Color.WHITE if on else Color(1, 1, 1, 0.55 if open else 0.3), r.size.x, on)
		if not open:
			_padlock(Vector2(r.get_center().x, r.position.y + 46.0), 12.0, Color(1, 1, 1, 0.4))
		elif int(best_d[i]) > WAVES:
			_text(Vector2(r.position.x, r.position.y + 56), "클리어", 14, Color(dc, 0.9), r.size.x)
	if best_wave > 0:
		_text(Vector2(0, 1258), "%s · 최고 %d · 오늘 %d" % [DIFF[diff].nm, min(best_wave, WAVES), min(best_today, WAVES)], 22, Color(1, 1, 1, 0.6), W)


func _draw_over() -> void:
	_dim(0.85)
	_text(Vector2(0, 360), "클리어!" if won else "패배", 80, GOLD if won else BAD, W, true)
	if lose_why != "":
		_text(Vector2(0, 420), lose_why, 28, Color(1, 1, 1, 0.8), W)
	var rows := [["난이도", String(DIFF[diff].nm)], ["WAVE", "%d/%d" % [wave, WAVES]], ["목숨", "%d" % lives], ["처치", "%d" % kills], ["소환", "%d" % summons], ["최고 티어", STAGE_TAG[max(_top_stage(), 1) - 1]]]
	var y := 490.0
	for r in rows:
		_text(Vector2(160, y), r[0], 30, Color(1, 1, 1, 0.6), 200, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(360, y), r[1], 34, Color.WHITE, 200, true, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 64
	if unlock_msg != "":
		_text(Vector2(0, 900), unlock_msg, 34, DIFF[min(diff + 1, DIFF.size() - 1)].col, W, true)
	if _has_next() and not net_on:
		var nc: Color = DIFF[diff + 1].col
		_btn(R_NEXT, Color(nc.darkened(0.45)), nc)
		_text(Vector2(R_NEXT.position.x, R_NEXT.position.y + 52), "다음 난이도 · %s ▶" % DIFF[diff + 1].nm, 32, Color.WHITE, R_NEXT.size.x, true)
	_btn(R_START, Color("#3f7d34"), GOLD)
	_text(Vector2(R_START.position.x, R_START.position.y + 74), "다시", 50, Color.WHITE, R_START.size.x, true)
	_btn(R_HOME, Color(0.16, 0.18, 0.24), Color(1, 1, 1, 0.55))
	_text(Vector2(R_HOME.position.x, R_HOME.position.y + 48), "메인 화면", 30, Color.WHITE, R_HOME.size.x, true)


# 결과 화면 「다음 난이도」 — 깼고, 다음 난이도가 있고, 열려 있을 때만(해금 저장은 _over → _save_best 에서 이미 끝났다)
func _has_next() -> bool:
	return state == "over" and won and diff + 1 < DIFF.size() and _unlocked(diff + 1)


func _go_title() -> void:
	if net_on:
		_net_quit()      # 온라인 대결을 마치고 첫 화면으로 — 로비 패널도 닫는다
	state = "title"
	unlock_msg = ""
	lose_why = ""
	_sync_best()


# ── 시험용 자동 플레이(사람 플레이에는 안 쓰임) ──
var _auto_t := 0.0
func _auto(dt: float) -> void:
	if state == "reward":
		if rw_wait:
			return      # 제한시간 자동 선택 시험
		var order: Array = ["pick", "joker", "s11", "s7", "s6", "freesum", "s12", "s13", "s9", "s8", "s15", "gold", "life", "s10", "s14", "upfree"]
		if auto_gamble:
			order = ["g2", "g6", "g3", "g1", "g4", "g7", "g5"] + order
		for want in order:
			if rewards.has(want):
				_take_reward(want)
				return
		_take_reward(String(rewards[0]))
		return
	if state == "pick":
		if rw_wait:
			return
		_take_pick(pick_opts[0])
		return
	if state != "play":
		return
	_auto_t -= dt
	if _auto_t > 0.0:
		return
	_auto_t = 0.25
	# 타겟팅 — 보스가 있으면 강적, 없으면 선두
	var want_tm := 1 if boss_id >= 0 else 0
	for idx in range(cells.size()):
		if cells[idx] != null:
			cells[idx].tm = want_tm
	# 조기 호출 — 필드를 거의 정리했고 기다리는 시간이 남았을 때만 쓴다
	if ecall_avail() and enemies.size() <= 2 and wave_t > 6.0:
		_early_call()
		return
	var best_a := -1
	var best_b := -1
	var bs := 0
	for a in range(cells.size()):
		for b in range(a + 1, cells.size()):
			if can_merge(a, b) and cells[a].s > bs:
				bs = cells[a].s
				# 합친 결과가 남는 칸(b)을 길이 더 많이 지나가는 쪽으로
				if float(choke_n.get(a, 0.0)) > float(choke_n.get(b, 0.0)):
					best_a = b
					best_b = a
				else:
					best_a = a
					best_b = b
	if best_a >= 0:
		_merge(best_a, best_b)
		return
	if rec_ok.size() > 0 and wave >= 2:
		if _craft(rec_ok[0]):
			return
	var weight := {}
	for p in POS_KEYS:
		weight[p] = 0.0
	for c in cells:
		if c != null and not c.get("jk", false):
			var tp := tower_pos(c)
			if weight.has(tp):
				weight[tp] += STAGE_MUL[c.s - 1]
	var bp := ""
	var bw := 0.0
	for p in POS_KEYS:
		if weight[p] > bw:
			bw = weight[p]
			bp = p
	var full := _empty_cells().is_empty()
	if bp != "" and (full or (wave >= 4 and _tower_n() >= 6)):
		var kind := "atk" if up_atk[bp] <= up_spd[bp] else "spd"
		# 소환 가격이 고정이라 웨이브가 오를수록 강화 쪽에 더 쓴다
		# 2026-12-15 강화값이 두 배가 됐으니 비교도 절반 값으로(한 번의 효과가 커진 만큼)
		if up_cost(kind, bp) * 0.5 <= summon_cost() * ((1.0 + wp(wave) / 8.0) if _tower_n() >= 10 else 1.0) or full:
			if _upgrade(kind, bp):
				return
			if gold < up_cost(kind, bp) and _tower_n() >= 8 and float(lg_up) < float(summons) * 0.3:
				return  # 강화할 차례면 소환에 쓰지 말고 모은다
	if gold >= summon_cost():
		if not full:
			_summon()
			return
		var lo := -1
		for i in range(cells.size()):
			if cells[i] != null and (lo < 0 or cells[i].s < cells[lo].s):
				lo = i
		if lo >= 0 and cells[lo].s <= 1 and gold > 150:
			_sell(lo)


# ── 🎴 보상 카드(T5-S3) ──
func _rbn(k: String) -> int:
	return int(rb.get(k, 0))


func _card_ok(k: String) -> bool:
	if CARD_MAX.has(k) and _rbn(k) >= int(CARD_MAX[k]):
		return false
	match k:
		"g1":
			return _tower_n() >= 2
		"g3", "g6":
			return lives >= 4
		"g4":
			return wave + 1 < WAVES and not BOSSES.has(wave + 1) and not is_gate(wave + 1)
		"g5":
			return gold >= 50
		"g7":
			var nb := _next_boss_w()
			return nb > 0 and nb < WAVES and boss_id < 0 and not rb.get("early", {}).has(str(nb))
	return true


func _next_boss_w() -> int:
	var nb := (wave / 5 + 1) * 5
	return nb if BOSSES.has(nb) else -1


func _is_gamble(k: String) -> bool:
	return k.begins_with("g") and k != "gold"


func _boss_reward_at(w: int) -> void:
	reward_w = w
	var safe: Array = []
	for k in CARD_SAFE:
		if _card_ok(k):
			safe.append(k)
	_shuffle(safe, card_rng)
	var gam: Array = []
	var want_g := false
	if w % 10 == 0 and w <= 40:
		want_g = true
	elif w % 10 == 0 and w >= 50:
		want_g = card_rng.randf() < GAMBLE_LATE
	if want_g:
		for k in CARD_GAMBLE:
			if _card_ok(k):
				gam.append(k)
		_shuffle(gam, card_rng)
	if gam.is_empty():
		rewards = safe.slice(0, 3)
	else:
		rewards = safe.slice(0, 2)
		rewards.append(gam[0])        # 도박은 늘 오른쪽 끝 한 칸 — 자동 선택은 왼쪽 안전 카드
	s6_pos = String(POS_KEYS[card_rng.randi() % POS_KEYS.size()])
	_reward_open("reward")


func _reward_open(st: String) -> void:
	state = st
	reward_t0 = REWARD_SEC_TALL if diff >= 5 else REWARD_SEC
	reward_t = reward_t0


# 보상·선택권 창의 제한시간 — 0초가 되면 안전 카드 첫 장(선택권은 첫 사람)을 고른다. 도박 카드는 절대 자동으로 고르지 않는다
func _step_reward_timer(delta: float) -> void:
	if state != "reward" and state != "pick":
		return
	if net_on and (net_paused or net_lost):
		return
	if rw_freeze:
		return
	reward_t -= delta
	if reward_t > 0.0:
		return
	if state == "reward":
		for k in rewards:
			if not _is_gamble(String(k)):
				_take_reward(String(k), true)
				return
		_take_reward(String(rewards[0]), true)
	elif pick_opts.size() > 0:
		_take_pick(int(pick_opts[0]))


func _card_nm(k: String) -> String:
	if CARD_TXT.has(k):
		return String(CARD_TXT[k].nm)
	return String(REWARDS.get(k, {"nm": k}).nm)


func _card_ds(k: String) -> String:
	if k == "s6":
		return "%s %s" % [POS[s6_pos].nm, CARD_TXT.s6.ds]
	var d: String = String(CARD_TXT.get(k, {}).get("ds", ""))
	var mx := int(CARD_MAX.get(k, 0))
	if mx > 1:
		d += " · %d/%d" % [_rbn(k) + 1, mx]
	return d


func _card_gain(k: String) -> String:
	var s: String = String(CARD_TXT[k].gain)
	if s.find("%d") >= 0:
		return s % (_reward_gold() * (1 if k == "g3" else 2))
	return s


# 가장 많은 포지션(노밴 선언 봉인 대상)
func _most_pos() -> String:
	var best := "top"
	var bn := -1
	for p in POS_KEYS:
		if int(syn_n.get(p, 0)) > bn:
			bn = int(syn_n.get(p, 0))
			best = p
	return best


# 도박·안전 신규 카드 효과 — 기존 5종은 _take_reward 가 처리
func _take_card(k: String) -> void:
	var b := _reward_gold()
	if CARD_MAX.has(k):
		rb[k] = _rbn(k) + 1
	match k:
		"s6":
			var pk := "s6_" + s6_pos
			rb[pk] = _rbn(pk) + 1
		"g1":
			gold += b * 2
			rb["g1_w"] = wave + 1
			rb["seal_pos"] = _most_pos()
			rb["seal_w"] = wave + 1
			_wave_mul_set(wave + 2, 2.0)
			_flash("%s 봉인 · 1웨이브" % POS[String(rb.seal_pos)].nm, BAD)
		"g2":
			pass
		"g3":
			lives = max(1, lives - 2)
			gold += b
			pick_more = 1
			_take_reward("pick", false, true)
		"g4":
			rb["g4_w"] = wave + 1
			_wave_mul_set(wave + 2, 3.0)
			wave_t = 0.0
			_flash("강제 앵콜!", BAD)
		"g5":
			var ok := rng.randf() < 0.5
			lg_gamble.append({"w": wave, "id": k, "ok": ok})
			if ok:
				gold *= 2
				_flash("금화 ×2!", GOLD)
			else:
				gold = 0
				_flash("금화 0…", BAD)
		"g6":
			lives = max(1, lives - 3)
		"g7":
			var nb := _next_boss_w()
			var ea: Dictionary = rb.get("early", {})
			ea[str(nb)] = true
			rb["early"] = ea
			_spawn_boss(nb)
			var e = enemies[enemies.size() - 1]
			e["gate"] = true
			e["early"] = true
			banner["gate"] = true
	if _is_gamble(k) and k != "g5":
		lg_gamble.append({"w": wave, "id": k, "ok": true})
	if autoplay and not quiet:
		print("CARD w=%d %s" % [wave, k])


func _wave_mul_set(w: int, m: float) -> void:
	var wm: Dictionary = rb.get("wmul", {})
	wm[str(w)] = float(wm.get(str(w), 1.0)) * m
	rb["wmul"] = wm


# 웨이브 보상 금화 — 카드·운영진 태그·도박 배수
func _wave_gold_mod(g: int) -> int:
	var m := 1.0 + 0.20 * _rbn("s13")
	if tg_staff3:
		m *= 1.25
	m *= float(rb.get("wmul", {}).get(str(wave), 1.0))
	return int(round(float(g) * m))


func _kill_gold_mul() -> float:
	var m := 1.0
	if _rbn("g2") > 0:
		m *= 2.0
	if int(rb.get("g1_w", -1)) == wave:
		m *= 2.0
	return m


func _card_dmg(p: String) -> float:
	var m := 1.0 + 0.15 * _rbn("s6_" + p)
	if _rbn("g6") > 0:
		m *= 1.40
	return m


func _sealed(t) -> bool:
	return rb.has("seal_w") and wave <= int(rb.seal_w) and tower_pos(t) == String(rb.get("seal_pos", ""))


func _sell_val(s: int) -> int:
	return int(round(float(SELL_BACK[s - 1]) * (1.0 + 0.20 * _rbn("s14"))))


# ── 🏷 태그 시너지(T5-S3) — 포지션 시너지와 별개 축, 칸 단위로 곱한다 ──
func _load_tags() -> void:
	var f := FileAccess.open("res://data/tags.json", FileAccess.READ)
	if f == null:
		return
	var d = JSON.parse_string(f.get_as_text())
	if typeof(d) == TYPE_DICTIONARY:
		tags_d = d
	tag_m.clear()
	for i in range(members.size()):
		if bool(members[i].get("flex", false)):
			continue
		tag_m[norm(String(members[i].n))] = i


func _tag_sig() -> int:
	var h := 17
	for i in range(cells.size()):
		var t = cells[i]
		if t != null:
			h = (h * 31 + i * 7919 + int(t.get("m", -1)) * 131 + int(t.s) * 17 + (1 if t.get("jk", false) else 0)) & 0x7fffffff
	return h


func _cheb(i: int, j: int) -> int:
	var a: Vector2i = spot_g[i]
	var b: Vector2i = spot_g[j]
	return maxi(absi(a.x - b.x), absi(a.y - b.y))


func _recalc_tags() -> void:
	tg_sig = _tag_sig()
	tg = []
	tg.resize(cells.size())
	var dm := {}    # 칸 → {태그: 피해}
	var sp := {}
	var rg := {}
	var bs := {}
	tg_live = {}
	tg_kgold = 0
	tg_staff3 = false
	var by_m := {}
	for i in range(cells.size()):
		tg[i] = [0.0, 0.0, 0.0, 0.0]
		var t = cells[i]
		if t == null or t.get("jk", false) or is_hidden(t) or int(t.get("m", -1)) < 0:
			continue
		var mk := norm(String(members[t.m].n))
		if not by_m.has(mk):
			by_m[mk] = []
		by_m[mk].append(i)
	if tags_d.is_empty():
		return
	var put := func(tb: Dictionary, i: int, tag: String, v: float) -> void:
		if not tb.has(i):
			tb[i] = {}
		tb[i][tag] = maxf(float(tb[i].get(tag, 0.0)), v)
	var pairs: Dictionary = tags_d.get("pairs", {})
	# 라이벌 — 둘 다 있으면 피해 +15% · 같은 행·열 3칸 이내면 공속 +10%
	for pr in pairs.get("rival", []):
		var ca: Array = by_m.get(norm(String(pr[0])), [])
		var cb: Array = by_m.get(norm(String(pr[1])), [])
		if ca.is_empty() or cb.is_empty():
			continue
		tg_live["rival"] = int(tg_live.get("rival", 0)) + 1
		for pa in [[ca, cb], [cb, ca]]:
			for i in pa[0]:
				put.call(dm, i, "rival", 0.15)
				for j in pa[1]:
					var gi: Vector2i = spot_g[i]
					var gj: Vector2i = spot_g[j]
					if (gi.x == gj.x or gi.y == gj.y) and _cheb(i, j) <= 3:
						put.call(sp, i, "rival", 0.10)
	# 듀오 — 공속 +15% · 사거리 +10% · 8칸 이내에 서폿 짝이 있으면 피해 +10%
	for pr in pairs.get("duo", []):
		var ca: Array = by_m.get(norm(String(pr[0])), [])
		var cb: Array = by_m.get(norm(String(pr[1])), [])
		if ca.is_empty() or cb.is_empty():
			continue
		tg_live["duo"] = int(tg_live.get("duo", 0)) + 1
		for pa in [[ca, cb], [cb, ca]]:
			for i in pa[0]:
				put.call(sp, i, "duo", 0.15)
				put.call(rg, i, "duo", 0.10)
				for j in pa[1]:
					if _cheb(i, j) <= 8 and tower_pos(cells[j]) == "sup":
						put.call(dm, i, "duo", 0.10)
	# 사제 — 같은 포지션 단계 차 6 이상: 낮은 쪽 피해 +30% · 공속 +10%, 높은 쪽 피해 +12%
	var plain: Array = []
	for k in by_m:
		plain.append_array(by_m[k])
	for i in plain:
		var p := tower_pos(cells[i])
		var s := int(cells[i].s)
		for j in plain:
			if j == i or tower_pos(cells[j]) != p:
				continue
			var d := int(cells[j].s) - s
			if d >= 6:
				put.call(dm, i, "master", 0.30)
				put.call(sp, i, "master", 0.10)
				tg_live["master"] = 1
			elif d <= -6:
				put.call(dm, i, "master", 0.12)
				tg_live["master"] = 1
	# 챔프 장인 — 같은 챔피언 장인 2명 이상
	var ch: Dictionary = tags_d.get("champs", {})
	for c in ch:
		var have: Array = []
		for nm in ch[c]:
			if by_m.has(norm(String(nm))):
				have.append(norm(String(nm)))
		if have.size() < 2:
			continue
		var v: float = [0.0, 0.0, 0.12, 0.18, 0.21, 0.24][mini(have.size(), 5)]
		tg_live["champ"] = int(tg_live.get("champ", 0)) + 1
		for k in have:
			for i in by_m[k]:
				put.call(dm, i, "champ", v)
	# 운영진 — 2명 처치 금화 +1 · 3명 웨이브 보상 +25% · 목숨 +1(판에 한 번)
	var stn := 0
	for nm in tags_d.get("staff", []):
		if by_m.has(norm(String(nm))):
			stn += 1
	if stn >= 2:
		tg_live["staff"] = stn
		tg_kgold = 1
	if stn >= 3:
		tg_staff3 = true
		if not staff3_done:
			staff3_done = true
			lives += 1
			_flash("운영진 집합 · 목숨 +1", GOOD)
	# 상현·하현 — 상현(1上·1中)과 하현(3上·3中·3下)이 함께
	var tr: Dictionary = tags_d.get("tier", {})
	var top: Array = []
	var low: Array = []
	for nm in tr.get("top", []):
		top.append_array(by_m.get(norm(String(nm)), []))
	for nm in tr.get("low", []):
		low.append_array(by_m.get(norm(String(nm)), []))
	if top.size() > 0 and low.size() > 0:
		tg_live["tier"] = top.size() + low.size()
		var big := top.size() >= 3
		for i in top:
			put.call(dm, i, "tier", 0.12 if big else 0.08)
			if big:
				put.call(bs, i, "tier", 0.10)
		for i in low:
			put.call(sp, i, "tier", 0.12)
	for i in range(cells.size()):
		var sd := 0.0
		for v in dm.get(i, {}).values():
			sd += float(v)
		var ss := 0.0
		for v in sp.get(i, {}).values():
			ss += float(v)
		var sr := 0.0
		for v in rg.get(i, {}).values():
			sr += float(v)
		var sb := 0.0
		for v in bs.get(i, {}).values():
			sb += float(v)
		tg[i] = [minf(sd, TAG_DMG_CAP), ss, sr, sb]
	for k in tg_live:
		if not tags_on.has(k):
			tags_on[k] = true
			if autoplay and not quiet:
				print("TAG on=%s w=%d" % [k, wave])
	_check_combos(by_m)


func _tg(i: int, k: int) -> float:
	if i < 0 or i >= tg.size() or tg[i] == null:
		return 0.0
	return float(tg[i][k])


# 대표 조합 10개 — 조건이 처음 맞는 순간 한 판에 한 번 컷인
func _check_combos(by_m: Dictionary) -> void:
	for c in tags_d.get("combos", []):
		var id := String(c.id)
		if combo_seen.has(id):
			continue
		var ca: Array = by_m.get(norm(String(c.a)), [])
		var cb: Array = by_m.get(norm(String(c.b)), [])
		if ca.is_empty() or cb.is_empty():
			continue
		if String(c.tag) == "duo":
			var near := false
			for i in ca:
				for j in cb:
					if _cheb(i, j) <= 8:
						near = true
			if not near:
				continue
		combo_seen[id] = true
		var cut: Array = c.get("cut", [])
		var side := []
		for k in range(mini(2, cut.size())):
			var who: Array = by_m.get(norm(String(cut[k][0])), ca if k == 0 else cb)
			var ci: int = who[0]
			side.append({"m": int(cells[ci].m), "s": int(cells[ci].s), "ln": String(cut[k][1])})
		if side.size() == 2:
			cutins.append({"id": id, "tag": String(c.tag), "a": side[0], "b": side[1], "t": CUT_SEC})
			play_sfx("boss")
		if autoplay and not quiet:
			print("COMBO %s w=%d" % [id, wave])


func _step_cutins(dt: float) -> void:
	if cutins.is_empty():
		return
	if bool(cutins[0].get("hold", false)):
		return
	cutins[0].t = float(cutins[0].t) - dt
	if float(cutins[0].t) <= 0.0:
		cutins.pop_front()


const TAG_NM := {"rival": "라이벌", "duo": "듀오", "master": "사제", "champ": "챔프 장인", "staff": "운영진", "tier": "상현·하현"}
const TAG_COL := {"rival": Color("#ff6a5a"), "duo": Color("#ffd23f"), "champ": Color("#b45cff")}

func _draw_cutin() -> void:
	if cutins.is_empty() or state == "title" or state == "over":
		return
	var c: Dictionary = cutins[0]
	var t: float = float(c.t)
	var ik: float = clamp((CUT_SEC - t) / 0.22, 0.0, 1.0)
	var ok2: float = clamp(t / 0.3, 0.0, 1.0)
	var al: float = minf(ik, ok2)
	var col: Color = TAG_COL.get(String(c.tag), GOLD)
	var h := 156.0
	var y := 132.0
	var slide: float = (1.0 - pow(1.0 - ik, 3.0))
	draw_rect(Rect2(0, y - 6, W, h + 12), Color(0, 0, 0, 0.45 * al))
	# 왼쪽 → 가운데, 오른쪽 → 가운데로 미끄러져 들어오는 두 판
	var lx: float = lerp(-W * 0.5, 0.0, slide)
	var rx: float = lerp(W * 0.5, 0.0, slide)
	_rrect(Rect2(lx + 6, y, W * 0.5 - 10, h), Color(col.darkened(0.70), 0.96 * al), 12, Color(col, al), 3)
	_rrect(Rect2(rx + W * 0.5 + 4, y, W * 0.5 - 10, h), Color(col.darkened(0.70), 0.96 * al), 12, Color(col, al), 3)
	var tw := 96.0
	_draw_tile({"m": int(c.a.m), "s": int(c.a.s), "mode": 0}, Rect2(lx + 16, y + 12, tw, 132), al, -1)
	_draw_tile({"m": int(c.b.m), "s": int(c.b.s), "mode": 0}, Rect2(rx + W - 16 - tw, y + 12, tw, 132), al, -1)
	var bw: float = W * 0.5 - 30.0 - tw
	_cut_line(Vector2(lx + 24 + tw, y + 14), bw, String(c.a.ln), al, HORIZONTAL_ALIGNMENT_LEFT)
	_cut_line(Vector2(rx + W * 0.5 + 8, y + 14), bw, String(c.b.ln), al, HORIZONTAL_ALIGNMENT_RIGHT)
	# 가운데 태그 배지
	var bc := Vector2(W * 0.5, y + h - 4)
	var tn: String = String(TAG_NM.get(String(c.tag), ""))
	_rrect(Rect2(bc.x - 70, bc.y - 18, 140, 36), Color(col, al), 18, Color(1, 1, 1, 0.9 * al), 2)
	_text(Vector2(bc.x - 70, bc.y + 9), tn, 22, Color(0.1, 0.05, 0.05, al), 140, false)


# 컷인 대사 — 폭에 맞춰 최대 3줄
func _cut_line(p: Vector2, w: float, s: String, al: float, align) -> void:
	var fs := 22
	var lines: Array = []
	var cur := ""
	for ch in s:
		var nx: String = cur + ch
		if font.get_string_size(nx, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > w and cur != "":
			lines.append(cur)
			cur = ch
		else:
			cur = nx
	if cur != "":
		lines.append(cur)
	if lines.size() > 4:
		lines = lines.slice(0, 4)
		lines[3] = String(lines[3]).substr(0, maxi(0, String(lines[3]).length() - 1)) + "…"
	for k in range(lines.size()):
		_text(Vector2(p.x, p.y + 26.0 + 28.0 * k), String(lines[k]), fs, Color(1, 1, 1, al), w, true, align)


# ── 😈 밈 보스 기믹(T5-S3) — 진실의 방(또뀨) · 콘서트 매혹(배고배고) · 씩씩 연패(태웅) ──
func _boss_gk_nm(w: int) -> String:
	if BOSS_MEME.has(w):
		return String(MEME[BOSS_MEME[w]].nm)
	return String(BOSS_GK.get(w, {}).get("nm", ""))


func _step_meme(e, mk: String, dt: float) -> void:
	var g: Dictionary = MEME[mk]
	if float(e.get("inv", 0.0)) > 0.0:
		e.inv = maxf(0.0, float(e.inv) - dt)
	if mk == "sigh":
		if not bool(e.get("split", false)) and e.hp <= e.mhp * float(g.at):
			e["split"] = true
			_boss_split(e)
		return
	e.gt = float(e.get("gt", 3.0)) - dt
	if e.gt > 0.0:
		return
	e.gt = float(g.cd)
	var p0 := epos(e)
	match mk:
		"room":
			e["inv"] = float(g.dur)
			e.stun = 0.0
			e.charm = 0.0
			_float(p0 + Vector2(0, -64), "진실의 방", Color("#c9a6ff"), 32)
			rings.append({"p": p0, "r": 10.0, "max": 110.0, "t": 0.45, "c": Color("#c9a6ff")})
			if autoplay:
				print("GIMMICK w=%d room t=%d" % [int(e.w), int(t_play)])
		"concert":
			var cand: Array = []
			for i in range(cells.size()):
				if cells[i] != null and float(cells[i].get("chm", 0.0)) <= 0.0:
					cand.append(i)
			_shuffle(cand, grng)
			var n := 0
			for i in cand:
				if n >= int(g.n):
					break
				cells[i]["chm"] = float(g.dur)
				_float(cell_rect(i).get_center() + Vector2(0, -60), "매혹", Color("#ff7ab8"), 24)
				n += 1
			_float(p0 + Vector2(0, -64), "앵콜! 앵콜!", Color("#ff7ab8"), 30)
			rings.append({"p": p0, "r": 10.0, "max": 150.0, "t": 0.5, "c": Color("#ff7ab8")})
			if autoplay:
				print("GIMMICK w=%d concert n=%d t=%d" % [int(e.w), n, int(t_play)])


func _boss_split(e) -> void:
	var p0 := epos(e)
	for k in range(2):
		var hp: float = e.mhp * 0.25
		enemies.append({"id": next_eid, "d": maxf(0.0, e.d - 30.0 - 40.0 * k), "ln": (int(e.get("ln", 0)) + k) % maxi(1, lanes.size()), "hp": hp, "mhp": hp,
			"sp": float(e.sp) * 1.1, "armor": float(e.armor), "sh": 0.0, "sht": 0.0,
			"slow": 0.0, "stun": 0.0, "charm": 0.0, "bleed": 0.0, "bt": 0.0, "boss": false, "clone": true, "cimg": String(BOSSES[e.w].img),
			"r": 24.0, "w": int(e.w), "say": 0.0, "flash": 0.0})
		next_eid += 1
	_float(p0 + Vector2(0, -64), "씩씩... 분신!", BAD, 32)
	_say_at(p0, "3연패다. 3연패. 씩씩.", true)
	_spark(p0, BAD, 14)
	rings.append({"p": p0, "r": 10.0, "max": 140.0, "t": 0.5, "c": BAD})
	if autoplay:
		print("GIMMICK w=%d sigh split t=%d" % [int(e.w), int(t_play)])
