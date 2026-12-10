# 클랜 디펜스(가제) — 세로 화면 랜덤 디펜스 2차
# 2026-12-10 사장님 지시 ①: 폰 세로 · 소환하면 3티어 랜덤 · 같은 사람 둘 → 다음 티어 랜덤 … 1上 (영웅 없음, 0티어는 숨은 5단)
# 2026-12-10 사장님 지시 ②: 꼬불꼬불 넓은 길 · 타워마다 다른 능력 · 공격력/공속 강화 · 도박 · 5웨이브 보스 처치 보상 선택
# 적은 꼬불길을 따라 내려가고, 끝에 닿으면 목숨이 준다(보스는 BOSS_LEAK). 수치는 맨 위 상수들 한 곳.
extends Node2D

const W := 720.0
const H := 1280.0
const MAP_T := 124.0
const MAP_B := 916.0
const PATH_W := 60.0

# 설치 칸 4줄 × 5
const PAD_COLS := 5
const PAD_ROWS := 4
const PAD_W := 98.0
const PAD_H := 122.0
const PAD_GAP := 8.0
const PAD_X := 112.0
const RUN_Y := [180.0, 354.0, 544.0, 734.0]

const WAVES := 20
const WAVE_SEC := 24.0
const SPAWN_N := 18
const SPAWN_SEC := 13.0
const LIVES := 20
const BOSS_LEAK := 10
const START_GOLD := 100
const ROSTER_N := 6
const BUBBLE_CD := 8.0
const BUBBLE_MAX := 2
const SAVE_PATH := "user://towerdef_rtd2.cfg"

const STAGE_MUL := [1.0, 3.2, 9.0, 24.0, 60.0]
const SUMMON_ODDS := [0.90, 0.09, 0.01]
const SUMMON_BASE := 20
const SUMMON_STEP := 1
const SELL_BACK := [8, 25, 70, 180, 450]
const HP0 := 66
const HPG := 1.410
const ESPD := 70.0
const KILL_GOLD := 2
const WAVE_GOLD := 28
# 강화 — 포지션마다 공격력·공속 따로. 합쳐도 유지
const UP_MAX := 15
const UP_ATK := 0.15          # 레벨당 피해 +15%
const UP_SPD := 0.08          # 레벨당 공속 +8%
const UP_ATK_COST := [30, 20] # 기본 + 레벨당
const UP_SPD_COST := [40, 25]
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
const STAGE_TAG := ["3티어", "2티어", "1中·下", "1上", "0티어"]
const STAGE_COL := [Color("#8a9a7a"), Color("#4f8fe0"), Color("#a46be6"), Color("#f2b632"), Color("#ff4d6d")]

# 능력 — 포지션마다 3갈래(이름 해시로 고정) + 대사 있는 사람 고유 능력
# k = 처리 방식. 설명(ds)은 정보 칸에 개조식으로 나간다.
const AB := {
	# 원딜
	"rapid": {"pos": "ad", "nm": "연사", "k": "single", "cd": 0.5, "dmg": 8.0, "rng": 260.0, "ds": ["빠른 단일 공격"]},
	"pierce": {"pos": "ad", "nm": "관통", "k": "pierce", "cd": 1.0, "dmg": 13.0, "rng": 280.0, "n": 2, "ds": ["뒤의 적 2명까지 관통"]},
	"snipe": {"pos": "ad", "nm": "저격", "k": "single", "cd": 2.2, "dmg": 38.0, "rng": 430.0, "crit": 0.25, "critx": 3.0, "ds": ["긴 사거리", "치명타 25% ×3"]},
	# 미드
	"blast": {"pos": "mid", "nm": "폭발", "k": "aoe", "cd": 1.6, "dmg": 12.0, "rng": 270.0, "aoe": 75.0, "ds": ["범위 75 폭발"]},
	"chain": {"pos": "mid", "nm": "연쇄", "k": "chain", "cd": 1.4, "dmg": 12.0, "rng": 260.0, "n": 4, "ds": ["4명에게 튕김"]},
	"burn": {"pos": "mid", "nm": "장판", "k": "zone", "cd": 2.4, "dmg": 7.0, "rng": 260.0, "aoe": 70.0, "dur": 3.0, "ds": ["불 장판 3초", "지나가는 적 지속 피해"]},
	# 정글
	"execute": {"pos": "jg", "nm": "처형", "k": "single", "cd": 1.2, "dmg": 18.0, "rng": 240.0, "exe": 0.15, "ds": ["체력 15% 아래 즉사(보스 제외)"]},
	"bleed": {"pos": "jg", "nm": "출혈", "k": "single", "cd": 1.0, "dmg": 9.0, "rng": 240.0, "bleed": 1.5, "ds": ["출혈 3초(피해 ×1.5)", "겹쳐 쌓임"]},
	"smash": {"pos": "jg", "nm": "강타", "k": "single", "cd": 1.3, "dmg": 17.0, "rng": 240.0, "every": 3, "stun": 0.8, "ds": ["3번째 공격마다 기절 0.8초"]},
	# 탑
	"knock": {"pos": "top", "nm": "밀치기", "k": "single", "cd": 1.8, "dmg": 9.0, "rng": 220.0, "knock": 40.0, "ds": ["뒤로 밀침"]},
	"stun": {"pos": "top", "nm": "기절", "k": "single", "cd": 1.5, "dmg": 11.0, "rng": 220.0, "stunp": 0.3, "stun": 0.7, "ds": ["30% 확률 기절 0.7초"]},
	"quake": {"pos": "top", "nm": "진동", "k": "around", "cd": 2.0, "dmg": 12.0, "rng": 170.0, "ds": ["사거리 안 모든 적 피해"]},
	# 서폿
	"slow": {"pos": "sup", "nm": "둔화", "k": "single", "cd": 1.4, "dmg": 6.0, "rng": 260.0, "slow": 1.6, "ds": ["맞은 적 40% 느려짐"]},
	"cheer": {"pos": "sup", "nm": "응원", "k": "single", "cd": 1.4, "dmg": 6.0, "rng": 260.0, "buff": 0.2, "ds": ["옆 칸 타워 피해 +20%"]},
	"allow": {"pos": "sup", "nm": "용돈", "k": "single", "cd": 1.4, "dmg": 6.0, "rng": 260.0, "goldp": 0.2, "ds": ["공격마다 20% 금화 +1"]},
	# ── 고유 능력 ──
	"card": {"nm": "카드", "k": "single", "cd": 1.4, "dmg": 10.0, "rng": 270.0, "card": true, "ds": ["2번째마다 옐로카드(둔화)", "3번째 카드는 레드카드(기절 1.5초)"]},
	"focus": {"nm": "집중", "k": "single", "cd": 2.0, "dmg": 45.0, "rng": 460.0, "crit": 0.35, "critx": 4.0, "ds": ["가장 긴 사거리", "치명타 35% ×4"]},
	"doom": {"nm": "망했어", "k": "aoe", "cd": 1.8, "dmg": 15.0, "rng": 270.0, "aoe": 115.0, "ds": ["범위 115 큰 폭발"]},
	"wall": {"nm": "묵직", "k": "single", "cd": 1.8, "dmg": 11.0, "rng": 220.0, "knock": 70.0, "stunp": 1.0, "stun": 0.3, "ds": ["크게 밀침 + 기절 0.3초"]},
	"burger": {"nm": "햄버거", "k": "chain", "cd": 1.3, "dmg": 13.0, "rng": 260.0, "n": 6, "ds": ["6명에게 튕김"]},
	"swap": {"nm": "포변", "k": "swap", "cd": 1.6, "dmg": 10.0, "rng": 230.0, "ds": ["10초마다 서폿↔탑 전환", "서폿: 둔화 · 탑: 밀치기"]},
	"loner": {"nm": "서폿차이", "k": "single", "cd": 0.55, "dmg": 9.0, "rng": 270.0, "loner": 0.8, "ds": ["빠른 연사", "옆에 서폿 없으면 피해 +80%"]},
	"roulette": {"nm": "롤체", "k": "roulette", "cd": 1.5, "dmg": 13.0, "rng": 260.0, "ds": ["맞힐 때마다 효과 랜덤", "둔화·기절·폭발·연쇄·금화"]},
	"salute": {"nm": "군기", "k": "burst", "cd": 2.4, "dmg": 9.0, "rng": 280.0, "n": 5, "ds": ["5연발 사격"]},
	"charm": {"nm": "하이영", "k": "single", "cd": 1.5, "dmg": 9.0, "rng": 260.0, "charm": 1.2, "ds": ["맞은 적 1.2초 뒷걸음"]},
	"hair": {"nm": "모근", "k": "single", "cd": 0.9, "dmg": 8.0, "rng": 240.0, "bleed": 3.0, "ds": ["강한 출혈 3초(피해 ×3)", "겹쳐 쌓임"]},
	"dating": {"nm": "미연시", "k": "chain", "cd": 1.6, "dmg": 9.0, "rng": 260.0, "n": 3, "charm": 0.8, "ds": ["3명에게 튕김", "맞은 적 0.8초 뒷걸음"]},
	"picky": {"nm": "편식", "k": "single", "cd": 1.6, "dmg": 30.0, "rng": 300.0, "pick": "hp", "ds": ["체력 가장 많은 적만 노림"]},
	"rob": {"nm": "빈집털이", "k": "single", "cd": 1.1, "dmg": 14.0, "rng": 250.0, "goldp": 0.35, "gold": 2, "ds": ["공격마다 35% 금화 +2"]},
	"steal": {"nm": "도벽", "k": "single", "cd": 1.2, "dmg": 15.0, "rng": 250.0, "killgold": 3, "exe": 0.1, "ds": ["이 타워가 잡으면 금화 ×3", "체력 10% 아래 즉사"]},
	"huh": {"nm": "뭐지요", "k": "around", "cd": 2.2, "dmg": 10.0, "rng": 200.0, "stunp": 0.4, "stun": 1.0, "ds": ["사거리 안 모든 적 피해", "40% 기절 1초"]},
	"dragon": {"nm": "용의 강림", "k": "zone", "cd": 2.0, "dmg": 12.0, "rng": 280.0, "aoe": 95.0, "dur": 3.5, "ds": ["큰 불 장판 3.5초"]},
	"snack": {"nm": "맛동산", "k": "single", "cd": 1.4, "dmg": 7.0, "rng": 260.0, "buff": 0.35, "haste": 0.15, "ds": ["옆 칸 피해 +35%", "옆 칸 공속 +15%"]},
	"jjip": {"nm": "집집집", "k": "burst", "cd": 1.6, "dmg": 10.0, "rng": 240.0, "n": 3, "exe": 0.15, "ds": ["3연타", "체력 15% 아래 즉사"]},
	"belt": {"nm": "안전벨트", "k": "around", "cd": 5.0, "dmg": 20.0, "rng": 240.0, "stunp": 1.0, "stun": 1.2, "ds": ["5초마다 범위 전체 기절 1.2초"]},
}
const POS_AB := {"ad": ["rapid", "pierce", "snipe"], "mid": ["blast", "chain", "burn"], "jg": ["execute", "bleed", "smash"],
	"top": ["knock", "stun", "quake"], "sup": ["slow", "cheer", "allow"]}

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
	"jester": {"img": "hero_brj", "ab": "dating", "ln": "아 미연시하고싶다"},
	"한입": {"img": "hero_brj", "ab": "picky", "ln": "난 못생긴 여자 싫어해"},
	"하오": {"img": "hero_brj", "ab": "rob", "ln": "서폿 빈집털이하러가야겠다"},
	"팀원과싸우지말자": {"img": "hero_brj", "ab": "steal", "ln": "서폿도벽이즈의 시간이다"},
	"우거": {"img": "av_ugeoji", "ab": "huh", "ln": "아 뭐지요?"},
	"프싱": {"img": "char_psg", "ab": "dragon", "ln": "용의 강림"},
	"맛동산장인유미": {"img": "char_yumi", "ab": "snack", "ln": "맛동산 드실래요?"},
	"조선제일하리보": {"img": "char_hrb", "ab": "jjip", "ln": "집집집집집집"},
	"승수": {"img": "char_ssu", "ab": "belt", "ln": "승객 여러분, 안전벨트를 매 주세요."},
}

const BOSSES := {
	5: {"img": "boss_sr", "nm": "클랜마스터 신림", "hp": 2600.0, "sp": 46.0, "ln": ["장신씨.. 스탭하실래요?", "나랑 싸워서 지면 스탭하는거다?"]},
	10: {"img": "boss_ddo", "nm": "클랜마스터 또뀨", "hp": 11000.0, "sp": 44.0, "ln": ["장신씨, 진실의 방으로 오시죠.", "억울하면 이기면 됩니다. 규정입니다."]},
	15: {"img": "boss_tw", "nm": "멘헤라 태웅", "hp": 30000.0, "sp": 50.0, "ln": ["씩씩... 나와 같은 기분을 느껴봐라!!", "3연패다. 3연패. 씩씩."]},
	20: {"img": "boss_fin", "nm": "흐접새우 본체", "hp": 70000.0, "sp": 40.0, "ln": ["증바람 하실분?", "이거 캐리 픽임"]},
}

# ── 3단계: 타워 타겟팅 우선순위 ──
# tm 0=선두(가장 많이 진행) · 1=강적(체력 최대) · 2=약적(체력 최소). 보스는 어느 모드든 우선.
const TM_NM := ["선두", "강적", "약적"]
const TM_DS := ["가장 앞선 적", "체력이 가장 많은 적", "체력이 가장 적은 적"]
const TM_COL := [Color("#e8f0d8"), Color("#ff7a3c"), Color("#5aa9ff")]

# ── 3단계: 웨이브 조기 호출 ──
const ECALL_MIN := 5
const ECALL_PER_SEC := 1.5     # 남은 대기 1초당 보너스 금화
const R_ECALL := Rect2(470, 76, 230, 42)

# ── 3단계: 보스 4종 고유 기믹 ──
const BOSS_GK := {
	5:  {"k": "dash", "nm": "가속 돌진", "ds": "5초마다 1.8초 이속 +60%", "cd": 5.0, "dur": 1.8},
	10: {"k": "summon", "nm": "부하 소환", "ds": "7초마다 부하 2~3기", "cd": 7.0, "n": [2, 3]},
	15: {"k": "shield", "nm": "보호막", "ds": "6초마다 2초 피해 절반", "cd": 6.0, "dur": 2.0},
	20: {"k": "enrage", "nm": "최종 광폭화", "ds": "체력 45% 이하 광폭화 · 이속 +25%", "at": 0.45},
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
		"need": [{"p": "ad", "s": 3}, {"p": "jg", "s": 3}],
		"ds": ["3연발 집중 사격", "체력 12% 아래 즉사"],
		"ab": {"nm": "질풍", "k": "burst", "cd": 1.2, "dmg": 9.0, "rng": 440.0, "n": 3, "exe": 0.12}},
	"dragon": {"nm": "용의 강림", "pos": "mid", "img": "char_psg", "col": Color("#ff8a3d"),
		"need": [{"p": "mid", "s": 4}, {"p": "mid", "s": 3}],
		"ds": ["초대형 불 장판 3초", "사거리 300 · 범위 118"],
		"ab": {"nm": "용강림", "k": "zone", "cd": 3.0, "dmg": 11.0, "rng": 300.0, "aoe": 118.0, "dur": 3.0}},
	"ironwall": {"nm": "철벽 진형", "pos": "top", "img": "char_ddmj", "col": Color("#9fb4c9"),
		"need": [{"p": "top", "s": 3}, {"p": "sup", "s": 3}, {"jk": true}],
		"ds": ["사거리 안 전체 타격", "45% 기절 1초", "옆 칸 피해 +50% · 공속 +24%"],
		"ab": {"nm": "철벽", "k": "around", "cd": 1.7, "dmg": 10.0, "rng": 230.0, "stunp": 0.45, "stun": 1.0, "buff": 0.25, "haste": 0.12}},
	"master": {"nm": "클랜마스터", "pos": "jk", "img": "hero_brj", "col": Color("#ffcf3f"),
		"need": [{"all": ["top", "jg", "mid", "ad", "sup"], "s": 2}],
		"ds": ["5포지션 2티어+ 전부 소모", "7명 연쇄 · 처치 금화 ×3", "공격마다 50% 금화 +2"],
		"ab": {"nm": "군단", "k": "chain", "cd": 1.6, "dmg": 15.0, "rng": 280.0, "n": 7, "goldp": 0.5, "gold": 2, "killgold": 3}},
}
const REC_KEYS := ["gale", "ironwall", "dragon", "master"]

# ── 2단계: 판마다 도전하는 미니 미션 5종 ──
const MISSION_DEF := [
	{"k": "merge3", "nm": "첫 합성 3회", "goal": 3, "rew": "gold", "amt": 60, "rtxt": "금화 +60"},
	{"k": "syn4", "nm": "포지션 시너지 4단계", "goal": 4, "rew": "freesum", "amt": 3, "rtxt": "무료 소환 3회"},
	{"k": "full", "nm": "풀스쿼드 달성", "goal": 5, "rew": "gold", "amt": 120, "rtxt": "금화 +120"},
	{"k": "grow15", "nm": "성장 타워 15킬", "goal": 15, "rew": "freeup", "amt": 2, "rtxt": "무료 강화 2회"},
	{"k": "hidden", "nm": "히든 조합 · 0티어 소환", "goal": 1, "rew": "life", "amt": 3, "rtxt": "목숨 +3"},
]
const MIS_ALL_GOLD := 150

const JOKER_CHANCE := 0.07
const JOKER_AB := {"nm": "만능", "k": "single", "cd": 1.2, "dmg": 7.0, "rng": 250.0,
	"ds": ["같은 등급 아무 타워와 합성 가능", "상대 포지션의 다음 등급으로 승급"]}
const GROW_CHANCE := 0.30
const GROW_PER := 0.015
const GROW_CAP := 1.20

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
	"upfree": {"nm": "무료 강화 3회", "ic": "▲"},
	"freesum": {"nm": "무료 소환 5회", "ic": "+"},
	"life": {"nm": "목숨 +5", "ic": "♥"},
	"joker": {"nm": "조커 타워", "ic": "J"},
}

const R_REC := Rect2(486, 10, 84, 50)
const R_MIS := Rect2(578, 10, 74, 50)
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
var roster: Array = [[], [], [], [], []]
var seed_day := ""
var mirror := false

# 길
var pts := PackedVector2Array()
var seg_len := PackedFloat32Array()
var path_len := 0.0

var state := "title"   # title · play · reward · pick · over
var wave := 0
var wave_t := 0.0
var spawn_left := 0
var spawn_t := 0.0
var gold := START_GOLD
var lives := LIVES
var summons := 0
var kills := 0
var t_play := 0.0
var won := false
var speed_x := 1
var boss_id := -1
var lose_why := ""
var up_atk := {}
var up_spd := {}
var free_up := 0
var free_sum := 0
var rewards: Array = []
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
var st_hidden := 0
var st_t5 := 0
var mis: Array = []             # [{k,nm,goal,rew,amt,rtxt,done}]
var mis_clear := false
var toasts: Array = []

var cells: Array = []
var enemies: Array = []
var shots: Array = []
var zones: Array = []
var rings: Array = []
var floats: Array = []
var bubbles: Array = []
var sparks: Array = []
var banner := {"t": 0.0, "nm": "", "img": "", "w": 0}
var next_eid := 1

var drag_from := -1
var drag_pos := Vector2.ZERO
var press_pos := Vector2.ZERO
var dragging := false
var sel_cell := -1

var best_wave := 0
var best_day := ""
var best_today := 0

const R_SELL := Rect2(12, 928, 150, 120)
const R_SUMMON := Rect2(174, 928, 372, 120)
const R_SPEED := Rect2(558, 928, 150, 120)
const R_MUTE := Rect2(660, 14, 48, 44)
const R_START := Rect2(160, 1040, 400, 110)
const UP_X := 12.0
const UP_Y := 1060.0
const UP_CW := 132.0
const UP_GAP := 7.0

var autoplay := false
var fast := 1

# 소리
var audio_ok := true
var bgm_player: AudioStreamPlayer
var bgm_started := false
var muted := false
var sfx_players: Array = []
var sfx_streams := {}
var sfx_last := {}
var _sb: StyleBoxFlat
var hit_n := 0


func _ready() -> void:
	_sb = StyleBoxFlat.new()
	font = load("res://assets/font/Pretendard-Bold.subset.woff2")
	var fb = load("res://assets/font/fallback_cjk.ttf")
	if fb and font is FontFile:
		(font as FontFile).fallbacks = [fb]
	for k in ["char_ildj", "char_jjg", "char_mms", "char_ddmj", "char_kyo", "char_amd", "char_bbb", "boss_bgb",
			"hero_brj", "av_ari", "av_hee", "av_ugeoji", "char_psg", "char_yumi", "char_hrb", "char_ssu",
			"boss_sr", "boss_ddo", "boss_tw", "boss_fin",
			"mob_slime", "mob_goblin", "mob_mage", "mob_golem"]:
		tex[k] = load("res://assets/img/%s.webp" % k)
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
		if a == "--fast":
			fast = 40
	for p in POS_KEYS:
		up_atk[p] = 0
		up_spd[p] = 0
	_load_members()
	_build_roster(seed_v)
	_build_path(seed_v)
	_load_best()
	rng.seed = seed_v
	grng.seed = seed_v + 606
	if autoplay:
		_start()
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
	bgm_player.volume_db = -10.0
	add_child(bgm_player)
	for k in ["click", "summon", "merge", "hit", "kill", "upgrade", "boss", "win", "lose"]:
		sfx_streams[k] = load("res://assets/audio/sfx_%s.wav" % k)
	for i in range(6):
		var p := AudioStreamPlayer.new()
		p.volume_db = -4.0
		add_child(p)
		sfx_players.append(p)


# 첫 터치(사용자 제스처)에서 BGM 시작 — 브라우저 자동재생 정책
func _bgm_start() -> void:
	if not audio_ok or bgm_started or bgm_player == null:
		return
	bgm_started = true
	if not muted:
		bgm_player.play()


func _toggle_mute() -> void:
	muted = not muted
	if not audio_ok or bgm_player == null:
		return
	if muted:
		bgm_player.stop()
	elif bgm_started:
		bgm_player.play()


func play_sfx(k: String, cd: float = 0.0) -> void:
	if not audio_ok or muted or not sfx_streams.has(k):
		return
	if cd > 0.0:
		var t := Time.get_ticks_msec() / 1000.0
		if t - float(sfx_last.get(k, -99.0)) < cd:
			return
		sfx_last[k] = t
	for p in sfx_players:
		if not p.playing:
			p.stream = sfx_streams[k]
			p.play()
			return
	if sfx_players.size() > 0:
		var p0: AudioStreamPlayer = sfx_players[0]
		p0.stream = sfx_streams[k]
		p0.play()


func _demo(k: String) -> void:
	_start()
	wave = 5
	wave_t = 20.0
	gold = 340
	for i in range(cells.size()):
		if i % 4 != 3:
			cells[i] = _new_tower(1 + (i * 7) % 4)
	# 조커·성장형·시너지 시연
	cells[2] = _new_joker(2)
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
	cells[8] = _new_hidden("gale", 0.4)
	cells[13] = _new_hidden("ironwall", 0.4)
	_recalc_syn()
	_recalc_recipes()
	if k == "reward":
		_boss_reward()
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
		# 3단계 — 20웨이브 최종 보스 광폭화·보호막 확인용
		enemies.clear()
		wave = 18
		wave_t = 16.0
		spawn_left = 0
		gold = 640
		sel_cell = -1
		_spawn_boss(20)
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
	for i in range(arr.size()):
		var m: Dictionary = arr[i]
		var key := norm(m.n)
		var p: String = m.p
		if p == "":
			p = POS_KEYS[abs(hash(key)) % POS_KEYS.size()]
		var ab: String = POS_AB[p][abs(hash(key + "#ab")) % 3]
		var sp = SPECIAL.get(key)
		if sp != null:
			ab = sp.ab
		members.append({"n": m.n, "t": m.t, "s": int(m.s), "p": p, "key": key, "ab": ab})


func _build_roster(s: int) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = s
	for st in range(1, 6):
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
		for i in ot:
			if pick.size() >= ROSTER_N:
				break
			pick.append(i)
		for i in sp.slice(2):
			if pick.size() >= ROSTER_N:
				break
			pick.append(i)
		roster[st - 1] = pick


func _shuffle(a: Array, r: RandomNumberGenerator) -> void:
	for i in range(a.size() - 1, 0, -1):
		var j := r.randi_range(0, i)
		var t = a[i]
		a[i] = a[j]
		a[j] = t


# 꼬불길: 가로 4줄을 지그재그로 내려간다. 날짜마다 좌우 뒤집기 + 줄 가운데 작은 굴곡
func _build_path(s: int) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = s + 77
	mirror = r.randf() < 0.5
	var L := 70.0
	var R := 650.0
	var p: Array = []
	p.append(Vector2(-40, RUN_Y[0]))
	for i in range(4):
		var y: float = RUN_Y[i]
		var to_right := i % 2 == 0
		var x_end := R if to_right else L
		if r.randf() < 0.6:
			var bx := r.randf_range(220, 500)
			var dir := -1.0 if i == 0 else (-1.0 if r.randf() < 0.5 else 1.0)
			if i == 3:
				dir = 1.0
			var h := 26.0 * dir
			var a := bx - 50.0 if to_right else bx + 50.0
			var b := bx + 50.0 if to_right else bx - 50.0
			p.append(Vector2(a, y))
			p.append(Vector2(a, y + h))
			p.append(Vector2(b, y + h))
			p.append(Vector2(b, y))
		p.append(Vector2(x_end, y))
		if i < 3:
			p.append(Vector2(x_end, RUN_Y[i + 1]))
	p.append(Vector2(p[p.size() - 1].x, MAP_B + 40))
	pts = PackedVector2Array()
	for v in p:
		pts.append(Vector2(720.0 - v.x, v.y) if mirror else v)
	seg_len = PackedFloat32Array()
	path_len = 0.0
	for i in range(pts.size() - 1):
		var l := pts[i].distance_to(pts[i + 1])
		seg_len.append(l)
		path_len += l


func path_pos(d: float) -> Vector2:
	if d <= 0.0:
		return pts[0]
	var acc := 0.0
	for i in range(seg_len.size()):
		if d <= acc + seg_len[i]:
			return pts[i].lerp(pts[i + 1], (d - acc) / max(seg_len[i], 0.001))
		acc += seg_len[i]
	return pts[pts.size() - 1]


func _load_best() -> void:
	var cf := ConfigFile.new()
	if cf.load(SAVE_PATH) == OK:
		best_wave = cf.get_value("b", "all", 0)
		best_day = cf.get_value("b", "day", "")
		if best_day == seed_day:
			best_today = cf.get_value("b", "today", 0)


func _save_best() -> void:
	var w := wave if not won else WAVES + 1
	best_wave = max(best_wave, w)
	best_today = max(best_today, w)
	var cf := ConfigFile.new()
	cf.set_value("b", "all", best_wave)
	cf.set_value("b", "day", seed_day)
	cf.set_value("b", "today", best_today)
	cf.save(SAVE_PATH)


# ── 판 흐름 ──
func _start() -> void:
	state = "play"
	wave = 0
	wave_t = 3.0
	spawn_left = 0
	gold = START_GOLD
	lives = LIVES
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
	for p in POS_KEYS:
		up_atk[p] = 0
		up_spd[p] = 0
	cells = []
	cells.resize(PAD_COLS * PAD_ROWS)
	enemies.clear()
	shots.clear()
	zones.clear()
	rings.clear()
	floats.clear()
	bubbles.clear()
	sparks.clear()
	banner = {"t": 0.0, "nm": "", "img": "", "w": 0}
	sel_cell = -1
	drag_from = -1
	syn_open = false
	rec_open = false
	mis_open = false
	_reset_missions()
	_roll_buffs()
	_recalc_syn()
	_recalc_recipes()


func _over(w: bool, why: String = "") -> void:
	won = w
	lose_why = why
	state = "over"
	_save_best()
	play_sfx("win" if w else "lose")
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
		print("HIDDEN n=%d merges=%d t5=%d mis=%d/%d" % [st_hidden, merges_n, st_t5, _mis_done_n(), mis.size()])
		if fast > 1:
			get_tree().quit()


func _mis_done_n() -> int:
	var n := 0
	for m in mis:
		if m.done:
			n += 1
	return n


func _top_stage() -> int:
	var b := 0
	for c in cells:
		if c != null:
			b = max(b, c.s)
	return b


func summon_cost() -> int:
	return 0 if free_sum > 0 else SUMMON_BASE + summons * SUMMON_STEP


func up_cost(kind: String, p: String) -> int:
	if free_up > 0:
		return 0
	if kind == "atk":
		return UP_ATK_COST[0] + UP_ATK_COST[1] * up_atk[p]
	return UP_SPD_COST[0] + UP_SPD_COST[1] * up_spd[p]


func cell_rect(i: int) -> Rect2:
	var cx := i % PAD_COLS
	var cy := i / PAD_COLS
	var band_y: float = (RUN_Y[cy] + RUN_Y[cy + 1]) * 0.5 if cy < 3 else (RUN_Y[3] + MAP_B) * 0.5 + 4.0
	return Rect2(PAD_X + cx * (PAD_W + PAD_GAP), band_y - PAD_H * 0.5, PAD_W, PAD_H)


func cell_at(p: Vector2) -> int:
	for i in range(PAD_COLS * PAD_ROWS):
		if cell_rect(i).grow(PAD_GAP * 0.5).has_point(p):
			return i
	return -1


func _new_tower(st: int, mi: int = -1) -> Dictionary:
	if mi < 0:
		var pool: Array = roster[st - 1]
		mi = pool[rng.randi() % pool.size()]
	return {"m": mi, "s": st, "cd": rng.randf_range(0.2, 0.8), "n": 0, "bub": 0.0, "cards": 0, "pop": 0.35, "mode": 0, "mt": 10.0,
		"grow": rng.randf() < GROW_CHANCE, "gk": 0, "tm": 0}


func _new_joker(st: int) -> Dictionary:
	return {"m": -1, "jk": true, "s": st, "cd": rng.randf_range(0.2, 0.8), "n": 0, "bub": 0.0, "cards": 0, "pop": 0.35, "mode": 0, "mt": 10.0,
		"grow": rng.randf() < GROW_CHANCE, "gk": 0, "tm": 0}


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
		_float(R_SUMMON.get_center() + Vector2(0, -80), "칸 없음", BAD)
		return false
	gold -= cost
	if free_sum > 0:
		free_sum -= 1
	else:
		summons += 1
	var x := rng.randf()
	var st := 1
	if x > SUMMON_ODDS[0] + SUMMON_ODDS[1]:
		st = 3
	elif x > SUMMON_ODDS[0]:
		st = 2
	var i: int = empty[rng.randi() % empty.size()]
	if rng.randf() < JOKER_CHANCE:
		cells[i] = _new_joker(st)
		st_joker += 1
		play_sfx("summon")
		_float(cell_rect(i).get_center(), "조커!", POS["jk"].col)
		_recalc_recipes()
		return true
	cells[i] = _new_tower(st)
	play_sfx("summon")
	if st > 1:
		_float(cell_rect(i).get_center(), "대박! %s" % STAGE_TAG[st - 1], STAGE_COL[st - 1])
	_recalc_recipes()
	return true


func can_merge(a: int, b: int) -> bool:
	if a == b or a < 0 or b < 0:
		return false
	var ta = cells[a]
	var tb = cells[b]
	if ta == null or tb == null or ta.s != tb.s or ta.s >= 5:
		return false
	if ta.get("jk", false) or tb.get("jk", false):
		return true
	return ta.m == tb.m


func _merge(a: int, b: int) -> void:
	var ta = cells[a]
	var tb = cells[b]
	var st: int = ta.s + 1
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
	cells[a] = null
	if ta.get("jk", false) and tb.get("jk", false):
		cells[b] = _new_joker(st)
		st_jmerge += 1
		rings.append({"p": cell_rect(b).get_center(), "r": 10.0, "max": 90.0, "t": 0.4, "c": POS["jk"].col})
		_float(cell_rect(b).get_center() + Vector2(0, -50), "조커 %s!" % STAGE_TAG[st - 1], POS["jk"].col)
	else:
		_promote(b, st, base_mi)
	cells[b].grow = grow
	cells[b].gk = gk
	cells[b].tm = tm0
	play_sfx("merge")
	merges_n += 1
	_recalc_recipes()
	_check_missions()


func _promote(b: int, st: int, src_mi: int = -1) -> void:
	var mi := -1
	if src_mi >= 0:
		# 조커 합성: 상대 타워의 포지션 계열로 다음 등급
		var want: String = members[src_mi].p
		var cand: Array = []
		for x in roster[st - 1]:
			if members[x].p == want:
				cand.append(x)
		if cand.size() > 0:
			mi = cand[rng.randi() % cand.size()]
	cells[b] = _new_tower(st, mi)
	if st >= 5:
		st_t5 += 1
	rings.append({"p": cell_rect(b).get_center(), "r": 10.0, "max": 90.0, "t": 0.4, "c": STAGE_COL[st - 1]})
	if st >= 4:
		_float(cell_rect(b).get_center() + Vector2(0, -50), STAGE_TAG[st - 1] + "!", STAGE_COL[st - 1])
	var sp = SPECIAL.get(members[cells[b].m].key)
	if sp != null:
		_bubble(b, sp.ln, true)


func _sell(i: int) -> void:
	var t = cells[i]
	if t == null:
		return
	gold += SELL_BACK[t.s - 1]
	_float(R_SELL.get_center() + Vector2(0, -80), "+%d" % SELL_BACK[t.s - 1], GOLD)
	cells[i] = null
	if sel_cell == i:
		sel_cell = -1
	_recalc_recipes()


# ── 히든 0티어 조합식 ──
func _new_hidden(k: String, pop: float = 0.35) -> Dictionary:
	return {"m": -1, "hd": k, "s": 5, "cd": rng.randf_range(0.2, 0.8), "n": 0, "bub": 0.0, "cards": 0,
		"pop": pop, "mode": 0, "mt": 10.0, "grow": false, "gk": 0, "tm": 0}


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
		var r := _recipe_match(k)
		if r.ok:
			rec_ok.append(k)
			for ci in r.cells:
				rec_mat[ci] = k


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
	_float(Vector2(W * 0.5, 600), s, c)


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
	play_sfx("upgrade")
	return true


# ── 보스 보상 ──
func _boss_reward() -> void:
	var pool: Array = REWARDS.keys()
	_shuffle(pool, rng)
	rewards = pool.slice(0, 3)
	state = "reward"


func _reward_gold() -> int:
	return 60 + wave * 10


func _take_reward(k: String) -> void:
	state = "play"
	match k:
		"gold":
			gold += _reward_gold()
		"pick":
			pick_stage = 2 if wave < 10 else 3
			var pool: Array = (roster[pick_stage - 1] as Array).duplicate()
			_shuffle(pool, rng)
			pick_opts = pool.slice(0, 3)
			state = "pick"
		"upfree":
			free_up += 3
		"freesum":
			free_sum += 5
		"life":
			lives += 5
		"joker":
			var empty := _empty_cells()
			if empty.is_empty():
				gold += 80
				_flash("칸이 없어 금화로 받음", GOLD)
			else:
				var i: int = empty[rng.randi() % empty.size()]
				cells[i] = _new_joker(2 if wave < 10 else 3)
				cells[i].pop = 0.5
				play_sfx("summon")
				_float(cell_rect(i).get_center(), "조커!", POS["jk"].col)
				_recalc_recipes()


func _take_pick(mi: int) -> void:
	state = "play"
	var empty := _empty_cells()
	if empty.is_empty():
		gold += SELL_BACK[pick_stage - 1] * 2
		_flash("칸이 없어 금화로 받음", GOLD)
		return
	var i: int = empty[0]
	cells[i] = _new_tower(pick_stage, mi)
	cells[i].pop = 0.5
	play_sfx("summon")
	_recalc_recipes()
	var sp = SPECIAL.get(members[mi].key)
	if sp != null:
		_bubble(i, sp.ln, true)


# ── 입력 ──
func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
		if ev.pressed:
			_press(to_local(ev.position))
		else:
			_release(to_local(ev.position))
	elif ev is InputEventMouseMotion and drag_from >= 0:
		drag_pos = to_local(ev.position)
		if not dragging and drag_pos.distance_to(press_pos) > 12.0:
			dragging = true
	elif ev is InputEventKey and ev.pressed and not ev.echo and state == "play":
		if ev.keycode == KEY_SPACE or ev.keycode == KEY_S:
			_summon()


func _card_rect(i: int, n: int) -> Rect2:
	var w := 200.0
	var gap := 16.0
	var x0 := (W - (w * n + gap * (n - 1))) * 0.5
	return Rect2(x0 + i * (w + gap), 470, w, 300)


func _up_rect(col: int, kind: String) -> Rect2:
	var x := UP_X + col * (UP_CW + UP_GAP)
	return Rect2(x, UP_Y + 34 + (0 if kind == "atk" else 94), UP_CW, 86)


func _press(p: Vector2) -> void:
	_bgm_start()
	if R_MUTE.has_point(p):
		_toggle_mute()
		play_sfx("click")
		return
	if state == "play":
		if rec_open:
			for i in range(REC_KEYS.size()):
				if rec_ok.has(REC_KEYS[i]) and _rec_btn_rect(i).has_point(p):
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
		if R_REC.has_point(p):
			rec_open = true
			sel_cell = -1
			play_sfx("click")
			return
		if R_MIS.has_point(p):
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
		if R_ECALL.has_point(p) and ecall_avail():
			_early_call()
			return
	match state:
		"title", "over":
			if R_START.has_point(p):
				play_sfx("click")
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
	if R_SELL.has_point(p):
		if sel_cell >= 0 and cells[sel_cell] != null:
			_sell(sel_cell)
			play_sfx("click")
		return
	if R_SUMMON.has_point(p):
		_summon()
		return
	if R_SPEED.has_point(p):
		speed_x = 1 + speed_x % 3
		play_sfx("click")
		return
	for col in range(5):
		for kind in ["atk", "spd"]:
			if _up_rect(col, kind).has_point(p):
				_upgrade(kind, POS_KEYS[col])
				return
	var c := cell_at(p)
	if c >= 0 and cells[c] != null:
		drag_from = c
		press_pos = p
		drag_pos = p
		dragging = false
	else:
		sel_cell = -1


func _release(p: Vector2) -> void:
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
	if R_SELL.has_point(p):
		_sell(a)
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
	var vs := get_viewport_rect().size
	position = Vector2(max(0.0, (vs.x - W) * 0.5), max(0.0, (vs.y - H) * 0.5)).round()
	if state == "play":
		if rec_open or mis_open:
			_step_fx(delta)
			queue_redraw()
			return
		var n := fast * speed_x
		var dt: float = min(delta, 0.05) if fast == 1 else 1.0 / 30.0
		for i in range(n):
			_tick(dt)
			if autoplay:
				_auto(dt)
			if state != "play":
				break
	else:
		_step_fx(delta)
		if autoplay:
			_auto(delta * fast * speed_x)
	queue_redraw()


func _tick(dt: float) -> void:
	t_play += dt
	_step_waves(dt)
	_step_enemies(dt)
	if state != "play":
		return
	_step_zones(dt)
	_step_towers(dt)
	_step_shots(dt)
	_step_fx(dt)
	_check_missions()


func _step_waves(dt: float) -> void:
	wave_t -= dt
	if wave_t <= 0.0:
		if wave >= WAVES:
			wave_t = 999.0
		else:
			wave += 1
			wave_t = WAVE_SEC
			spawn_left = SPAWN_N if not BOSSES.has(wave) else SPAWN_N / 2
			spawn_t = 0.0
			if wave > 1:
				gold += WAVE_GOLD
			if BOSSES.has(wave):
				_spawn_boss(wave)
	if spawn_left > 0:
		spawn_t -= dt
		if spawn_t <= 0.0:
			spawn_t = SPAWN_SEC / SPAWN_N
			spawn_left -= 1
			_spawn_minion()


# ── 3단계: 웨이브 조기 호출 ──
# 이번 웨이브 잡몹이 다 나오고 다음 웨이브까지 기다리는 중에만 열린다.
func ecall_avail() -> bool:
	if state != "play" or wave < 1 or wave >= WAVES:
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
	_float(Vector2(W * 0.5, 176.0), "조기호출 +%dG" % b, GOLD, 30)
	rings.append({"p": Vector2(W * 0.5, 196.0), "r": 12.0, "max": 200.0, "t": 0.42, "c": GOLD})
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
	var hp := HP0 * pow(HPG, wave - 1)
	enemies.append({"id": next_eid, "d": 0.0, "hp": hp, "mhp": hp, "sp": ESPD + wave * 1.5,
		"slow": 0.0, "stun": 0.0, "charm": 0.0, "bleed": 0.0, "bt": 0.0, "boss": false, "r": 14.0, "w": wave, "say": 0.0, "flash": 0.0})
	next_eid += 1


func _spawn_boss(w: int) -> void:
	var b: Dictionary = BOSSES[w]
	var g: Dictionary = BOSS_GK.get(w, {})
	var g0: float = 999.0 if String(g.get("k", "")) == "enrage" else 3.0
	enemies.append({"id": next_eid, "d": 0.0, "hp": b.hp, "mhp": b.hp, "sp": b.sp,
		"slow": 0.0, "stun": 0.0, "charm": 0.0, "bleed": 0.0, "bt": 0.0, "boss": true, "r": 34.0, "w": w, "say": 1.0, "line": 0, "flash": 0.0,
		"gt": g0, "dash": 0.0, "shield": 0.0, "enr": false, "gn": 0})
	boss_id = next_eid
	next_eid += 1
	banner = {"t": 2.9, "nm": String(b.nm), "img": String(b.img), "w": w}
	play_sfx("boss")


# 보스 고유 기믹 — 돌진 · 부하 소환 · 보호막 · 광폭화
func _step_boss_gk(e, dt: float) -> void:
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
		var p0 := path_pos(e.d)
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
			_float(path_pos(e.d) + Vector2(0, -52), "가속 돌진!", Color("#ffb347"), 24)
			if autoplay:
				print("GIMMICK w=%d dash t=%d" % [int(e.w), int(t_play)])
		"summon":
			e.gt = float(g.cd)
			_boss_summon(e, grng.randi_range(int(g.n[0]), int(g.n[1])))
		"shield":
			e.gt = float(g.cd)
			e.shield = float(g.dur)
			_float(path_pos(e.d) + Vector2(0, -52), "보호막!", Color("#7ad2ff"), 24)
			if autoplay:
				print("GIMMICK w=%d shield t=%d" % [int(e.w), int(t_play)])
		"enrage":
			e.gt = 5.5
			if bool(e.get("enr", false)):
				e.gn = int(e.get("gn", 0)) + 1
				if e.gn % 2 == 1:
					_boss_summon(e, 2)
				else:
					e.shield = 2.0
					_float(path_pos(e.d) + Vector2(0, -52), "보호막!", Color("#7ad2ff"), 24)


func _boss_summon(e, n: int) -> void:
	var base := HP0 * pow(HPG, wave - 1) * GK_ADD_HP
	var p0 := path_pos(e.d)
	for k in range(n):
		var d0: float = max(0.0, e.d - grng.randf_range(14.0, 64.0))
		var hp := base * grng.randf_range(0.85, 1.15)
		enemies.append({"id": next_eid, "d": d0, "hp": hp, "mhp": hp, "sp": ESPD + wave * 1.5,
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
		if e.bt > 0.0:
			e.bt -= dt
			hurt(e, e.bleed * dt, null)
			if e.bt <= 0.0:
				e.bleed = 0.0
			if not enemies.has(e):
				continue
		if e.boss:
			e.say -= dt
			if e.say <= 0.0:
				e.say = 9.0
				var lines: Array = BOSSES[e.w].ln
				_say_at(path_pos(e.d), lines[e.line % lines.size()], true)
				e.line += 1
			_step_boss_gk(e, dt)
		if e.stun > 0.0:
			e.stun -= dt
			continue
		var sp: float = e.sp
		if float(e.get("dash", 0.0)) > 0.0:
			sp *= GK_DASH_MUL
		if bool(e.get("enr", false)):
			sp *= GK_ENR_MUL
		if e.slow > 0.0:
			e.slow -= dt
			sp *= 0.6
		if e.charm > 0.0:
			e.charm -= dt
			e.d = max(0.0, e.d - sp * 0.6 * dt)
			continue
		e.d += sp * dt
		if e.d >= path_len:
			enemies.erase(e)
			lives -= BOSS_LEAK if e.boss else 1
			play_sfx("lose", 0.12)
			if e.boss:
				boss_id = -1
				_flash("%s 통과!" % BOSSES[e.w].nm, BAD)
			if lives <= 0:
				lives = 0
				_over(false, "목숨 0")
				return
			if e.boss and e.w >= WAVES:
				_over(false, "본체 통과")
				return


func _kill(e, t) -> void:
	var kp := path_pos(e.d)
	enemies.erase(e)
	kills += 1
	play_sfx("kill", 0.08)
	_spark(kp, GOLD if e.boss else Color(1.0, 0.88, 0.5), 9 if e.boss else 4)
	rings.append({"p": kp, "r": 4.0, "max": 34.0 if e.boss else 15.0, "t": 0.24, "c": Color(1.0, 0.9, 0.6)})
	if e.boss:
		_float(path_pos(e.d), "처치!", GOLD)
		boss_id = -1
		if e.w >= WAVES:
			_over(true)
		else:
			_boss_reward()
	else:
		var g := KILL_GOLD + wave / 4
		if t != null:
			var a := t_ab(t)
			if a.has("killgold"):
				g *= a.killgold
			g += syn_kill_gold(tower_pos(t))
			if buff_at(cell_of(t)) == "gold":
				g += int(BUFF_MUL["gold"])
			if t.get("grow", false):
				t.gk += 1
				st_growkill += 1
		gold += g


func hurt(e, dmg: float, t) -> void:
	if float(e.get("shield", 0.0)) > 0.0:
		dmg *= GK_SHIELD_RED
	e.hp -= dmg
	if t != null:
		e["flash"] = 0.12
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
		var d: float = path_pos(e.d).distance_to(p)
		if d > r:
			continue
		var v := 0.0
		if mode == "hp" or tm == 1:
			v = e.hp            # 강적 — 체력 최대
		elif tm == 2:
			v = -e.hp           # 약적 — 체력 최소
		else:
			v = e.d             # 선두 — 가장 많이 간 적
		if e.boss:
			v += 1e6
		if v > bv:
			bv = v
			best = e
	return best


func _neighbors(i: int) -> Array:
	var out: Array = []
	var cx := i % PAD_COLS
	var cy := i / PAD_COLS
	for o in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var nx: int = cx + o.x
		var ny: int = cy + o.y
		if nx < 0 or ny < 0 or nx >= PAD_COLS or ny >= PAD_ROWS:
			continue
		var t = cells[ny * PAD_COLS + nx]
		if t != null:
			out.append(t)
	return out


func _aura(i: int) -> Vector2:
	# x = 피해 보너스, y = 공속 보너스
	var b := Vector2.ZERO
	for t in _neighbors(i):
		if t.get("jk", false):
			continue
		var a: Dictionary = t_ab(t)
		var k: float = 1.0 + 0.25 * (t.s - 1)
		if a.has("buff"):
			b.x += a.buff * k
		if a.has("haste"):
			b.y += a.haste * k
	return b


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
	for i in range(PAD_COLS * PAD_ROWS):
		pool.append(i)
	_shuffle(pool, rng)
	var keys: Array = BUFF.keys()
	for j in range(n):
		buffs.append({"i": pool[j], "k": keys[rng.randi() % keys.size()]})


func tower_dmg(i: int) -> float:
	var t = cells[i]
	var a := t_ab(t)
	var p := tower_pos(t)
	var dmg: float = a.dmg * STAGE_MUL[t.s - 1] * (1.0 + UP_ATK * int(up_atk.get(p, 0))) * (1.0 + _aura(i).x)
	dmg *= syn_dmg_mul(p)
	dmg *= buff_mul(i, "atk")
	if a.has("loner") and not _has_sup_near(i):
		dmg *= 1.0 + a.loner
	if t.get("grow", false):
		dmg *= 1.0 + min(float(t.gk) * GROW_PER, GROW_CAP)
	return dmg


func tower_cd(i: int) -> float:
	var t = cells[i]
	var a := t_ab(t)
	var p := tower_pos(t)
	return a.cd / ((1.0 + UP_SPD * int(up_spd.get(p, 0))) * (1.0 + _aura(i).y) * syn_spd_mul(p) * buff_mul(i, "spd"))


func tower_rng(i: int) -> float:
	return t_ab(cells[i]).rng * syn_rng_mul() * buff_mul(i, "rng")


func _step_towers(dt: float) -> void:
	_recalc_syn()
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		t.bub -= dt
		t.pop = max(0.0, t.pop - dt)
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
					_bubble(i, SPECIAL[m.key].ln, false)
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
		if sp != null and t.n % 5 == 0 and a.k != "swap":
			_bubble(i, sp.ln, false)
		var card := ""
		if a.has("card") and t.n % 2 == 0:
			t.cards += 1
			card = "red" if t.cards % 3 == 0 else "yellow"
			if card == "red":
				_bubble(i, sp.ln2, true)
		var col: Color = POS[tower_pos(t)].col
		match a.k:
			"around":
				rings.append({"p": c, "r": 20.0, "max": rng_i, "t": 0.3, "c": col})
				for o in enemies.duplicate():
					if path_pos(o.d).distance_to(c) <= rng_i:
						_apply(i, o, dmg, a)
			"burst":
				for k in range(int(a.n)):
					shots.append({"p": c + Vector2(rng.randf_range(-10, 10), rng.randf_range(-10, 10)), "to": e.id, "dmg": dmg, "t": i, "card": "", "col": col, "delay": k * 0.08})
			_:
				shots.append({"p": c, "to": e.id, "dmg": dmg, "t": i, "card": card, "col": col, "delay": 0.0})


func _step_shots(dt: float) -> void:
	for s in shots.duplicate():
		if s.delay > 0.0:
			s.delay -= dt
			continue
		var e = _enemy(s.to)
		if e == null:
			shots.erase(s)
			continue
		var tp := path_pos(e.d)
		var v: Vector2 = tp - s.p
		var step := 900.0 * dt
		if v.length() > step:
			s["v"] = v.normalized()
			s.p += v.normalized() * step
			continue
		shots.erase(s)
		if cells[s.t] == null:
			hurt(e, s.dmg, null)
			continue
		_hit(s.t, e, s.dmg, s.card)


func _hit(i: int, e, dmg: float, card: String) -> void:
	var t = cells[i]
	var a := t_ab(t)
	var tp := path_pos(e.d)
	play_sfx("hit", 0.12)
	hit_n += 1
	if hit_n % 2 == 1:
		_spark(tp, POS[tower_pos(t)].col.lightened(0.2), 4)
	var k: String = a.k
	if k == "roulette":
		k = ["slowr", "stunr", "aoe", "chain", "goldr"][rng.randi() % 5]
	match k:
		"aoe":
			var r: float = a.get("aoe", 80.0)
			rings.append({"p": tp, "r": 8.0, "max": r, "t": 0.25, "c": POS[tower_pos(t)].col})
			for o in enemies.duplicate():
				if path_pos(o.d).distance_to(tp) <= r:
					_apply(i, o, dmg, a)
		"chain":
			var hit: Array = [e]
			_apply(i, e, dmg, a)
			var cur: Vector2 = tp
			var d := dmg
			for n in range(int(a.get("n", 3)) - 1):
				d *= 0.85
				var nb = null
				var bd := 160.0
				for o in enemies:
					if hit.has(o):
						continue
					var dd: float = path_pos(o.d).distance_to(cur)
					if dd < bd:
						bd = dd
						nb = o
				if nb == null:
					break
				var np := path_pos(nb.d)
				floats.append({"p": cur, "s": "", "c": Color.WHITE, "t": 0.15, "line": np})
				hit.append(nb)
				cur = np
				_apply(i, nb, d, a)
		"pierce":
			_apply(i, e, dmg, a)
			var n := 0
			for o in enemies.duplicate():
				if o != e and n < int(a.n) and path_pos(o.d).distance_to(tp) < 90.0:
					_apply(i, o, dmg * 0.8, a)
					n += 1
		"zone":
			zones.append({"p": tp, "r": a.aoe, "t": a.dur, "dps": dmg, "ti": i})
			_apply(i, e, dmg, a)
		"slowr":
			_apply(i, e, dmg, a)
			if enemies.has(e):
				e.slow = 1.6
		"stunr":
			_apply(i, e, dmg, a)
			if enemies.has(e):
				e.stun = 0.6 if not e.boss else 0.2
		"goldr":
			_apply(i, e, dmg, a)
			gold += 2
		_:
			_apply(i, e, dmg, a)
	if card != "" and enemies.has(e):
		if card == "red":
			e.stun = 1.5 if not e.boss else 0.5
		else:
			e.slow = 2.0
		_float(tp + Vector2(0, -30), "레드카드" if card == "red" else "옐로카드", BAD if card == "red" else GOLD)


# 맞은 한 명에게 능력 효과
func _apply(i: int, e, dmg: float, a: Dictionary) -> void:
	var t = cells[i]
	if a.has("crit") and rng.randf() < a.crit:
		dmg *= a.critx
		_float(path_pos(e.d) + Vector2(0, -26), "치명!", GOLD)
	if a.has("exe") and not e.boss and (e.hp - dmg) < e.mhp * a.exe:
		dmg = e.hp + 1.0
	hurt(e, dmg, t)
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
			e.d = max(0.0, e.d - 40.0 * boss_k * cc)
		else:
			e.slow = 1.6 * cc
	if a.has("knock"):
		e.d = max(0.0, e.d - a.knock * boss_k * cc)
	if a.has("slow"):
		e.slow = a.slow * cc
	if a.has("stun") and not a.has("every") and rng.randf() < a.get("stunp", 0.0):
		e.stun = max(e.stun, a.stun * boss_k * cc)
	if a.has("every") and t != null and t.n % int(a.every) == 0:
		e.stun = max(e.stun, a.stun * boss_k * cc)
	if a.has("charm"):
		e.charm = a.charm * boss_k
	if a.has("bleed"):
		e.bleed += dmg * a.bleed / 3.0
		e.bt = 3.0
	if a.has("goldp") and rng.randf() < a.goldp:
		gold += int(a.get("gold", 1))


func _step_zones(dt: float) -> void:
	for z in zones.duplicate():
		z.t -= dt
		if z.t <= 0.0:
			zones.erase(z)
			continue
		var t = cells[z.ti]
		for e in enemies.duplicate():
			if path_pos(e.d).distance_to(z.p) <= z.r:
				hurt(e, z.dps * dt, t)


func _step_fx(dt: float) -> void:
	for r in rings.duplicate():
		r.t -= dt
		r.r = lerp(float(r.r), float(r.max), 0.3)
		if r.t <= 0.0:
			rings.erase(r)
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
	for tst in toasts.duplicate():
		tst.t -= dt
		if tst.t <= 0.0:
			toasts.erase(tst)

func _float(p: Vector2, s: String, c: Color, fs: int = 24) -> void:
	floats.append({"p": p, "s": s, "c": c, "t": 1.0, "fs": fs})


func _bubble(i: int, s: String, force: bool) -> void:
	var t = cells[i]
	if t == null:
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
		_:
			draw_circle(c, s * 0.30, col)
func _rrect(r: Rect2, c: Color, rad: int = 8, bd: Color = Color(0, 0, 0, 0), bw: int = 0,
		ktl: int = -1, ktr: int = -1, kbl: int = -1, kbr: int = -1) -> void:
	_sb.bg_color = c
	_sb.border_color = bd
	_sb.set_border_width_all(bw)
	_sb.corner_radius_top_left = rad if ktl < 0 else ktl
	_sb.corner_radius_top_right = rad if ktr < 0 else ktr
	_sb.corner_radius_bottom_left = rad if kbl < 0 else kbl
	_sb.corner_radius_bottom_right = rad if kbr < 0 else kbr
	draw_style_box(_sb, r)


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


func _draw_shot(s) -> void:
	if s.card != "":
		var rc: Color = BAD if s.card == "red" else GOLD
		_rrect(Rect2(s.p - Vector2(8, 11), Vector2(16, 22)), rc, 3, INK, 2)
		return
	var v: Vector2 = s.get("v", Vector2.ZERO)
	if v != Vector2.ZERO:
		draw_line(s.p - v * 17.0, s.p, Color(s.col, 0.30), 5.0)
		draw_line(s.p - v * 10.0, s.p, Color(s.col, 0.85), 2.5)
	draw_circle(s.p, 6.5, Color(s.col, 0.18))
	draw_circle(s.p, 3.0, Color(s.col.lightened(0.45), 0.95))


func _draw_floats() -> void:
	for f in floats:
		if f.has("line"):
			draw_line(f.p, f.line, Color(0.72, 0.88, 1.0, 0.80), 3.0)
			draw_circle(f.p, 3.0, Color(0.85, 0.95, 1.0))
			draw_circle(f.line, 3.5, Color(0.85, 0.95, 1.0))
			continue
		if f.s == "":
			continue
		var al: float = clamp(float(f.t) * 2.2, 0.0, 1.0)
		var fs: int = int(f.get("fs", 24))
		var tw: float = font.get_string_size(f.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var bw: float = tw + 22.0
		var bh: float = fs + 11.0
		var r := Rect2(f.p.x - bw * 0.5, f.p.y - bh * 0.5, bw, bh)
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
	_text(Vector2(100, y + 48), "WARNING · 보스 등장", 17, Color(1, 0.86, 0.36, al), 490, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(100, y + 88), nm, _fit(nm, 480.0, 32), Color(1, 1, 1, al), 490, true, HORIZONTAL_ALIGNMENT_LEFT)
	var bg: Dictionary = BOSS_GK.get(int(banner.get("w", 0)), {})
	if bg.size() > 0:
		var gs: String = "기믹 · " + String(bg.nm)
		_rrect(Rect2(448, y + 28, 180, 26), Color(1, 0.86, 0.36, 0.16 * al), 8, Color(1, 0.86, 0.36, 0.72 * al), 1)
		_text(Vector2(448, y + 47), gs, _fit(gs, 164.0, 14), Color(1, 0.93, 0.60, al), 180)
	var wc := Vector2(W - 54, y + h * 0.5)
	draw_colored_polygon(PackedVector2Array([wc + Vector2(0, -26), wc + Vector2(28, 22), wc + Vector2(-28, 22)]), Color(1, 0.86, 0.36, al))
	_text(wc + Vector2(-28, 15), "!", 24, Color(0.30, 0.03, 0.06, al), 56)


# ── 그리기 ──
func _draw() -> void:
	var vs := get_viewport_rect().size
	draw_rect(Rect2(-position, vs), Color("#22331f"))
	_draw_map()
	for z in zones:
		var za: float = clamp(z.t, 0.0, 1.0)
		draw_circle(z.p, z.r, Color(1.0, 0.45, 0.1, 0.18 * za))
		draw_arc(z.p, z.r, 0, TAU, 28, Color(1.0, 0.55, 0.2, 0.5 * za), 2.0)
	for e in enemies:
		_draw_enemy(e)
	_draw_cells()
	_draw_target_mark()
	for r in rings:
		var ra: float = clamp(r.t * 4.0, 0.0, 1.0)
		draw_arc(r.p, r.r, 0, TAU, 32, Color(r.c, ra), 4.0)
		draw_arc(r.p, r.r * 0.62, 0, TAU, 24, Color(r.c.lightened(0.35), ra * 0.55), 2.0)
	_draw_sparks()
	for s in shots:
		if s.delay > 0.0:
			continue
		_draw_shot(s)
	_draw_hud()
	if syn_open:
		_draw_syn_panel()
	if rec_open:
		_draw_rec_panel()
	if mis_open:
		_draw_mis_panel()
	_draw_bottom()
	_draw_floats()
	_draw_bubbles()
	_draw_toasts()
	if drag_from >= 0 and dragging and cells[drag_from] != null:
		var dr := Rect2(drag_pos - Vector2(PAD_W, PAD_H) * 0.5, Vector2(PAD_W, PAD_H))
		_draw_tile(cells[drag_from], dr, 0.85, -1)
	if sel_cell >= 0 and cells[sel_cell] != null and state == "play" and not (syn_open or rec_open or mis_open):
		_draw_info(sel_cell)
	_draw_boss_banner()
	match state:
		"title":
			_draw_title()
		"over":
			_draw_over()
		"reward":
			_draw_reward()
		"pick":
			_draw_pick()
	_draw_mute()

func _text(p: Vector2, s: String, fs: int, c: Color, w: float = -1.0, outline: bool = false, align := HORIZONTAL_ALIGNMENT_CENTER) -> void:
	if outline:
		draw_string_outline(font, p, s, align, w, fs, 6, Color(0, 0, 0, c.a))
	draw_string(font, p, s, align, w, fs, c)


func _fit(s: String, w: float, fs: int) -> int:
	while fs > 10 and font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > w:
		fs -= 1
	return fs


func _draw_map() -> void:
	draw_rect(Rect2(0, MAP_T, W, MAP_B - MAP_T), Color("#2c4227"))
	for k in range(5):
		var yy: float = MAP_T + (MAP_B - MAP_T) * (0.10 + 0.19 * float(k))
		var xx: float = W * (0.16 + 0.17 * float((k * 3) % 5))
		draw_circle(Vector2(xx, yy), 120.0, Color(1, 1, 1, 0.012))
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
		for i in range(pts.size() - 1):
			draw_line(pts[i], pts[i + 1], pc, pw)
		for v in pts:
			draw_rect(Rect2(v - Vector2(pw, pw) * 0.5, Vector2(pw, pw)), pc)
	var d := 120.0
	while d < path_len:
		var a := path_pos(d)
		var b := path_pos(d + 14.0)
		var dir := (b - a).normalized()
		var n := Vector2(-dir.y, dir.x)
		draw_colored_polygon(PackedVector2Array([a + dir * 11, a - dir * 7 + n * 8, a - dir * 7 - n * 8]), Color(0, 0, 0, 0.10))
		d += 260.0
	var e := pts[pts.size() - 1]
	var gp: float = 0.5 + 0.5 * sin(t_play * 4.0)
	_rrect(Rect2(e.x - 46, MAP_B - 19, 92, 19), Color(BAD.darkened(0.35), 0.92), 6, Color(BAD, 0.55 + 0.35 * gp), 2)
	_text(Vector2(e.x - 46, MAP_B - 5), "우리 진영", 12, Color(1, 1, 1, 0.85), 92)

func _draw_cells() -> void:
	for i in range(cells.size()):
		var r := cell_rect(i)
		var bk := buff_at(i)
		_rrect(Rect2(r.position + Vector2(0, 3), r.size), Color(0, 0, 0, 0.20), 11)
		if bk != "":
			var bc: Color = BUFF[bk].col
			var pulse: float = 0.10 + 0.05 * sin(t_play * 3.0 + float(i))
			_rrect(r.grow(4.0), Color(bc, pulse), 13)
			_rrect(r, Color(bc.darkened(0.74), 0.60), 11, Color(bc, 0.55), 2)
		else:
			_rrect(r, Color(1, 1, 1, 0.05), 11, Color(1, 1, 1, 0.09), 2)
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
		if drag_from >= 0 and dragging and can_merge(drag_from, i):
			var ma: float = 0.55 + 0.45 * sin(t_play * 10.0)
			_rrect(r.grow(4), Color(0, 0, 0, 0), 12, Color(1, 0.95, 0.4, ma), 6)
		if i == sel_cell and cells[i] != null:
			var san := tower_rng(i)
			draw_arc(r.get_center(), san, 0, TAU, 64, Color(1, 1, 1, 0.30), 3.0)
			_rrect(r.grow(3), Color(0, 0, 0, 0), 12, Color(1, 1, 1, 0.85), 3)
		if cells[i] != null and rec_mat.has(i):
			var mp: float = 0.5 + 0.5 * sin(t_play * 7.0 + float(i))
			_rrect(r.grow(5), Color(0, 0, 0, 0), 13, Color(GOLD, 0.30 + 0.60 * mp), 3)
			_star(Vector2(r.end.x - 7.0, r.position.y + 7.0), 8.0 + 2.5 * mp, Color(1, 0.95, 0.55, 0.55 + 0.45 * mp), 1.0)


func _draw_pop(t, r: Rect2) -> void:
	var k: float = clamp(float(t.pop) / 0.35, 0.0, 1.0)
	_rrect(r.grow(2.0), Color(1, 1, 1, 0.30 * k), 10, Color(STAGE_COL[int(t.s) - 1].lightened(0.35), 0.85 * k), 3)
	var pts := [Vector2(r.position.x + 8, r.position.y + 8), Vector2(r.end.x - 10, r.position.y + 12),
		Vector2(r.position.x + 12, r.end.y - 12), Vector2(r.end.x - 12, r.end.y - 10)]
	for j in range(4):
		_star(pts[j], 3.0 + 7.0 * k, Color(1, 1, 0.88), k)


func _draw_buff_floor(r: Rect2, bk: String, i: int) -> void:
	var bc: Color = BUFF[bk].col
	var c := r.get_center()
	var pulse: float = 0.5 + 0.5 * sin(t_play * 2.2 + float(i))
	draw_circle(c + Vector2(0, -10), 42.0, Color(bc, 0.05 + 0.03 * pulse))
	draw_circle(c + Vector2(0, -10), 27.0, Color(bc, 0.07 + 0.04 * pulse))
	_icon_buff(bk, c + Vector2(0, -12), 40.0, Color(bc.lightened(0.22), 0.95))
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
	var lbl: String = "%s %s" % [BUFF[bk].nm, BUFF_VAL[bk]]
	_text(Vector2(r.position.x, c.y + 34.0), lbl, _fit(lbl, r.size.x - 8.0, 13), Color(bc.lightened(0.30), 0.95), r.size.x)

func _draw_tile(t, r: Rect2, a: float, ci: int = -1) -> void:
	if t.get("hd", "") != "":
		_draw_hidden(t, r, a, ci)
		return
	if t.get("jk", false):
		_draw_joker(t, r, a, ci)
		return
	var m: Dictionary = members[t.m]
	var st: int = t.s
	var col: Color = STAGE_COL[st - 1]
	if st == 5:
		col = Color.from_hsv(fposmod(t_play * 0.3, 1.0), 0.7, 1.0)
	var sp = SPECIAL.get(m.key)
	var p: String = tower_pos(t)
	var pc: Color = POS[p].col
	var nh := 20.0
	var ch := 17.0
	var bh := 20.0
	_rrect(r, Color(col.darkened(0.68), a), 10)
	var pr := Rect2(r.position.x + 3.0, r.position.y + nh + ch, r.size.x - 6.0, r.size.y - nh - ch - bh - 1.0)
	_rrect(pr, Color(col.darkened(0.78), a * 0.92), 4)
	var img_key: String = sp.img if sp != null else "hero_brj"
	var tx: Texture2D = tex.get(img_key)
	if tx:
		var s: float = min(pr.size.x - 2.0, pr.size.y - 2.0)
		var ir := Rect2(pr.get_center().x - s * 0.5, pr.get_center().y - s * 0.5 + 2.0, s, s)
		var tnt := Color(1, 1, 1, a) if sp != null else Color.WHITE.lerp(pc, 0.16)
		draw_texture_rect(tx, ir, false, Color(tnt.r, tnt.g, tnt.b, a if sp != null else a * 0.92))
		_pos_badge(p, Vector2(ir.position.x + s * 0.16, ir.position.y + s * 0.84), s * 0.145, a)
	# 이름 바(전체 폭)
	_rrect(Rect2(r.position, Vector2(r.size.x, nh + 1.0)), Color(0, 0, 0, 0.58 * a), 10, Color(0, 0, 0, 0), 0, 10, 10, 0, 0)
	_text(Vector2(r.position.x + 2.0, r.position.y + 14.5), m.n, _fit(m.n, r.size.x - 8.0, 14), Color(1, 1, 1, a), r.size.x - 4.0)
	# 상태 줄: 능력 · 버프 · 성장
	var sy: float = r.position.y + nh + 1.0
	var sh := 15.0
	var right: float = r.position.x + r.size.x - 3.0
	if t.get("grow", false):
		var gk := int(t.gk)
		var pct := int(min(float(gk) * GROW_PER, GROW_CAP) * 100.0)
		var gr := Rect2(right - 31.0, sy, 31.0, sh)
		_rrect(gr, Color(1.0, 0.55, 0.14, 0.95 * a), 5, Color(0.28, 0.12, 0.02, 0.8 * a), 1)
		_text(Vector2(gr.position.x, gr.position.y + 11.5), "성장" if gk <= 0 else "+%d%%" % pct, 10, Color(INK, a), gr.size.x)
		right -= 34.0
	var bk := ""
	if ci >= 0:
		bk = buff_at(ci)
	if bk != "":
		var bc: Color = BUFF[bk].col
		var br := Rect2(right - 16.0, sy, 16.0, sh)
		_rrect(br, Color(bc, 0.95 * a), 5, Color(1, 1, 1, 0.35 * a), 1)
		_text(Vector2(br.position.x, br.position.y + 11.5), String(BUFF[bk].ic), 10, Color(INK, a), br.size.x)
		right -= 19.0
	var ab: Dictionary = t_ab(t)
	var an: String = String(ab.nm)
	var aw: float = min(font.get_string_size(an, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x + 10.0, max(right - r.position.x - 5.0, 0.0))
	if aw > 20.0:
		var ar := Rect2(r.position.x + 3.0, sy, aw, sh)
		_rrect(ar, Color(0, 0, 0, 0.62 * a), 5)
		_text(Vector2(ar.position.x, ar.position.y + 11.5), an, _fit(an, aw - 6.0, 12), Color(GOLD if sp != null else Color.WHITE, a), aw)
	# 아래 바: 등급 | 포지션
	var by: float = r.end.y - bh
	var hw: float = r.size.x * 0.5
	_rrect(Rect2(r.position.x, by, hw, bh), Color(col, a), 10, Color(0, 0, 0, 0), 0, 0, 0, 10, 0)
	var stg: String = m.t if st < 5 else "0"
	_text(Vector2(r.position.x, by + 15.0), stg, _fit(stg, hw - 6.0, 14), Color(INK, a), hw)
	_rrect(Rect2(r.position.x + hw, by, hw, bh), Color(pc.darkened(0.28), a), 10, Color(0, 0, 0, 0), 0, 0, 0, 0, 10)
	_text(Vector2(r.position.x + hw, by + 15.0), POS[p].nm, 13, Color(1, 1, 1, a), hw)
	_rrect(r, Color(0, 0, 0, 0), 10, Color(col, a), 4 if st < 4 else 5)
	var tm0 := int(t.get("tm", 0))
	if tm0 != 0:
		var tmc: Color = TM_COL[tm0]
		draw_line(Vector2(r.position.x + 1.5, r.position.y + 13.0), Vector2(r.position.x + 1.5, r.end.y - 13.0), Color(tmc, 0.85 * a), 3.0)
		draw_circle(Vector2(r.position.x + 1.5, r.position.y + 8.0), 2.8, Color(tmc, a))

func _draw_hidden(t, r: Rect2, a: float, ci: int = -1) -> void:
	var h: Dictionary = HIDDEN[t.hd]
	var col: Color = h.col
	var nh := 20.0
	var ch := 17.0
	var bh := 20.0
	var gp: float = 0.5 + 0.5 * sin(t_play * 3.2)
	_rrect(r, Color(col.darkened(0.74), a), 10)
	var pr := Rect2(r.position.x + 3.0, r.position.y + nh + ch, r.size.x - 6.0, r.size.y - nh - ch - bh - 1.0)
	_rrect(pr, Color(col.darkened(0.88), a * 0.95), 4)
	draw_circle(pr.get_center(), pr.size.x * 0.46, Color(col, 0.10 + 0.08 * gp))
	draw_arc(pr.get_center(), pr.size.x * 0.42, t_play * 1.4, t_play * 1.4 + TAU, 18, Color(col, 0.35 * a), 2.0)
	var tx: Texture2D = tex.get(String(h.img))
	if tx:
		var s: float = min(pr.size.x - 2.0, pr.size.y - 2.0)
		draw_texture_rect(tx, Rect2(pr.get_center().x - s * 0.5, pr.get_center().y - s * 0.5 + 2.0, s, s), false, Color(1, 1, 1, a))
	_star(Vector2(r.end.x - 10.0, pr.end.y - 9.0), 5.0 + 2.5 * gp, Color(col.lightened(0.35), a), a)
	# 이름 바
	_rrect(Rect2(r.position, Vector2(r.size.x, nh + 1.0)), Color(col.darkened(0.90), 0.92 * a), 10, Color(0, 0, 0, 0), 0, 10, 10, 0, 0)
	_text(Vector2(r.position.x + 2.0, r.position.y + 14.5), String(h.nm), _fit(String(h.nm), r.size.x - 8.0, 14), Color(col.lightened(0.42), a), r.size.x - 4.0)
	# 상태 줄 — 히든 태그 + 능력 이름
	var sy: float = r.position.y + nh + 1.0
	var hw := 34.0
	_rrect(Rect2(r.position.x + 3.0, sy, hw, 15.0), Color(col, 0.30 * a), 5, Color(col, 0.75 * a), 1)
	_text(Vector2(r.position.x + 3.0, sy + 11.5), "히든", 10, Color(1, 1, 1, a), hw)
	var an := String(h.ab.nm)
	var aw: float = min(font.get_string_size(an, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x + 10.0, max(r.size.x - hw - 12.0, 0.0))
	if aw > 20.0:
		var ar := Rect2(r.position.x + hw + 6.0, sy, aw, 15.0)
		_rrect(ar, Color(0, 0, 0, 0.62 * a), 5)
		_text(Vector2(ar.position.x, ar.position.y + 11.5), an, _fit(an, aw - 6.0, 12), Color(GOLD, a), aw)
	# 아래 바: 0티어 | 포지션
	var by: float = r.end.y - bh
	var hw2: float = r.size.x * 0.5
	_rrect(Rect2(r.position.x, by, hw2, bh), Color(col, a), 10, Color(0, 0, 0, 0), 0, 0, 0, 10, 0)
	_text(Vector2(r.position.x, by + 15.0), "0티어", _fit("0티어", hw2 - 6.0, 13), Color(INK, a), hw2)
	var p: String = String(h.pos)
	_rrect(Rect2(r.position.x + hw2, by, hw2, bh), Color(POS[p].col.darkened(0.30), a), 10, Color(0, 0, 0, 0), 0, 0, 0, 0, 10)
	_text(Vector2(r.position.x + hw2, by + 15.0), POS[p].nm, 13, Color(1, 1, 1, a), hw2)
	_rrect(r, Color(0, 0, 0, 0), 10, Color(col, 0.75 + 0.25 * gp), 4)


func _draw_joker(t, r: Rect2, a: float, ci: int = -1) -> void:
	var hue := fposmod(t_play * 0.22 + float(t.s) * 0.13, 1.0)
	var nh := 20.0
	var ch := 17.0
	var bh := 20.0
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
	_text(Vector2(r.position.x + 2.0, r.position.y + 14.5), "JOKER", _fit("JOKER", r.size.x - 8.0, 14), Color(jc.lightened(0.45), a), r.size.x - 4.0)
	var sy: float = r.position.y + nh + 1.0
	var rgt: float = r.position.x + r.size.x - 3.0
	if t.get("grow", false):
		var gk := int(t.gk)
		var pct := int(min(float(gk) * GROW_PER, GROW_CAP) * 100.0)
		var gr := Rect2(rgt - 31.0, sy, 31.0, 15.0)
		_rrect(gr, Color(1.0, 0.55, 0.14, 0.95 * a), 5, Color(0.28, 0.12, 0.02, 0.8 * a), 1)
		_text(Vector2(gr.position.x, gr.position.y + 11.5), "성장" if gk <= 0 else "+%d%%" % pct, 10, Color(INK, a), gr.size.x)
		rgt -= 34.0
	var ar := Rect2(r.position.x + 3.0, sy, min(46.0, rgt - r.position.x - 5.0), 15.0)
	if ar.size.x > 20.0:
		_rrect(ar, Color(POS["jk"].col, 0.30 * a), 5, Color(POS["jk"].col, 0.65 * a), 1)
		_text(Vector2(ar.position.x, ar.position.y + 11.5), "만능", 11, Color(1, 1, 1, a), ar.size.x)
	var by: float = r.end.y - bh
	var hw: float = r.size.x * 0.5
	_rrect(Rect2(r.position.x, by, hw, bh), Color(jc.darkened(0.10), a), 10, Color(0, 0, 0, 0), 0, 0, 0, 10, 0)
	var stag: String = STAGE_TAG[t.s - 1] if t.s <= 5 else "0"
	_text(Vector2(r.position.x, by + 15.0), stag, _fit(stag, hw - 6.0, 13), Color(INK, a), hw)
	_rrect(Rect2(r.position.x + hw, by, hw, bh), Color(POS["jk"].col.darkened(0.30), a), 10, Color(0, 0, 0, 0), 0, 0, 0, 0, 10)
	_text(Vector2(r.position.x + hw, by + 15.0), "만능", 13, Color(1, 1, 1, a), hw)
	var e := [0.0, 0.25, 0.5, 0.75]
	draw_line(Vector2(r.position.x + 9, r.position.y + 2), Vector2(r.end.x - 9, r.position.y + 2), Color.from_hsv(fposmod(hue + e[0], 1.0), 0.75, 1.0), 3.0)
	draw_line(Vector2(r.end.x - 2, r.position.y + 9), Vector2(r.end.x - 2, r.end.y - 9), Color.from_hsv(fposmod(hue + e[1], 1.0), 0.75, 1.0), 3.0)
	draw_line(Vector2(r.position.x + 9, r.end.y - 2), Vector2(r.end.x - 9, r.end.y - 2), Color.from_hsv(fposmod(hue + e[2], 1.0), 0.75, 1.0), 3.0)
	draw_line(Vector2(r.position.x + 2, r.position.y + 9), Vector2(r.position.x + 2, r.end.y - 9), Color.from_hsv(fposmod(hue + e[3], 1.0), 0.75, 1.0), 3.0)

func _draw_enemy(e) -> void:
	var p := path_pos(e.d)
	var half: float = e.r
	if e.boss:
		var tx: Texture2D = tex.get(BOSSES[e.w].img)
		draw_circle(p, e.r + 8, Color(BAD.darkened(0.25), 0.45))
		draw_arc(p, e.r + 9, 0, TAU, 26, Color(BAD, 0.75), 2.5)
		if tx:
			draw_texture_rect(tx, Rect2(p - Vector2(e.r, e.r), Vector2(e.r, e.r) * 2.0), false)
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
		# 보호막 링
		if float(e.get("shield", 0.0)) > 0.0:
			var sa: float = 0.5 + 0.5 * sin(t_play * 9.0)
			draw_circle(p, e.r + 12.0, Color(0.40, 0.80, 1.0, 0.10 + 0.06 * sa))
			draw_arc(p, e.r + 13.0, 0, TAU, 30, Color(0.55, 0.88, 1.0, 0.88), 3.0)
			draw_arc(p, e.r + 7.0, t_play * 2.0, t_play * 2.0 + TAU, 26, Color(0.86, 0.96, 1.0, 0.50 + 0.30 * sa), 1.5)
	else:
		var key := _mob_key(e.w)
		var tx2: Texture2D = tex.get(key)
		var sz: float = e.r * 2.0 * float(MOB_SCALE.get(key, 1.6))
		half = sz * 0.5
		draw_circle(p + Vector2(0, sz * 0.32), sz * 0.30, Color(0, 0, 0, 0.28))
		if tx2:
			draw_texture_rect(tx2, Rect2(p - Vector2(sz, sz) * 0.5, Vector2(sz, sz)), false)
		else:
			draw_circle(p, e.r + 2, INK)
			draw_circle(p, e.r, Color.from_hsv(fposmod(e.w * 0.13, 1.0), 0.55, 0.85))
	var fl: float = clamp(float(e.get("flash", 0.0)) / 0.12, 0.0, 1.0)
	if fl > 0.0:
		draw_circle(p, half * 0.90, Color(1, 1, 1, 0.24 * fl))
	if e.stun > 0.0:
		draw_arc(p, half + 7, 0, TAU, 20, GOLD, 3.0)
	elif e.charm > 0.0:
		draw_arc(p, half + 7, 0, TAU, 20, Color("#ff7ab8"), 3.0)
	elif e.slow > 0.0:
		draw_arc(p, half + 6, 0, TAU, 20, Color("#5aa9ff"), 2.0)
	if e.bt > 0.0:
		draw_circle(p + Vector2(e.r * 0.7, e.r * 0.7), 4, BAD)
	if e.hp < e.mhp - 0.01 or e.boss:
		var w: float = max(e.r * 2.0, 34.0)
		var f: float = clamp(e.hp / e.mhp, 0.0, 1.0)
		var by: float = p.y - half - 11.0
		_rrect(Rect2(p.x - w * 0.5 - 1, by - 1, w + 2, 7), Color(0, 0, 0, 0.68), 3)
		draw_rect(Rect2(p.x - w * 0.5, by, w * f, 5), BAD if e.boss else GOOD)
		draw_rect(Rect2(p.x - w * 0.5, by, w * f, 2), Color(1, 1, 1, 0.22))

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
	var p := path_pos(e.d)
	var tc: Color = TM_COL[tm % 3]
	var rr: float = e.r + 12.0 + 2.0 * sin(t_play * 5.0)
	draw_arc(p, rr, 0, TAU, 24, Color(tc, 0.88), 2.0)
	for k in range(4):
		var ang: float = TAU * float(k) * 0.25 + t_play * 0.7
		var v := Vector2(cos(ang), sin(ang))
		draw_line(p + v * (rr + 3.0), p + v * (rr + 9.0), Color(tc, 0.88), 2.0)


func _mob_key(w: int) -> String:
	if w <= 5:
		return "mob_slime"
	if w <= 10:
		return "mob_goblin"
	if w <= 15:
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
		var g: Dictionary = BOSS_GK.get(int(b.w), {})
		if g.size() > 0:
			var gcol: Color = BAD if bool(b.get("enr", false)) else Color("#ffb347")
			_rrect(Rect2(236, 74, 228, 24), Color(gcol, 0.20), 7, Color(gcol, 0.70), 2)
			var gks: String = String(g.nm)
			_text(Vector2(236, 92), gks, _fit(gks, 214.0, 14), Color(gcol.lightened(0.35), 0.98), 228)
		_bar(Rect2(236, 101, 228, 17), b.hp / b.mhp, BAD)
		if float(b.get("shield", 0.0)) > 0.0:
			_rrect(Rect2(236, 120, 228, 3), Color(0.48, 0.84, 1.0, 0.92), 2)
	elif wave > 0:
		var nb := 0
		for k in [5, 10, 15, 20]:
			if k > wave and nb == 0:
				nb = k
		if nb > 0:
			var tx2: Texture2D = tex.get(BOSSES[nb].img)
			if tx2:
				draw_texture_rect(tx2, Rect2(16, 80, 38, 38), false, Color(1, 1, 1, 0.6))
			_text(Vector2(62, 108), "보스 · WAVE %d" % nb, 20, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_draw_ecall()


# ── 3단계: 조기 호출 버튼 ──
func _draw_ecall() -> void:
	if not ecall_avail():
		return
	var r := R_ECALL
	var pulse: float = 0.5 + 0.5 * sin(t_play * 5.0)
	var cy := r.get_center().y
	_rrect(Rect2(r.position + Vector2(0, 3), r.size), Color(0, 0, 0, 0.30), 10)
	_rrect(r, Color(0.10, 0.16, 0.07, 0.95), 10, Color(GOLD, 0.45 + 0.45 * pulse), 2)
	for k in range(2):
		var x0 := r.position.x + 14.0 + float(k) * 13.0
		draw_colored_polygon(PackedVector2Array([Vector2(x0, cy - 9), Vector2(x0 + 11, cy), Vector2(x0, cy + 9)]), Color(GOLD, 0.70 + 0.30 * pulse))
	var bs := "조기호출 +%dG" % ecall_bonus()
	_text(Vector2(r.position.x + 48, cy - 1.0), bs, _fit(bs, 170.0, 19), Color(1, 1, 1, 0.97), 172.0, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(r.position.x + 48, cy + 15.0), "%d초 앞당김 · 탭" % int(ceil(wave_t)), 12, Color(GOLD, 0.85), 172.0, false, HORIZONTAL_ALIGNMENT_LEFT)


func _syn_chip_rect(k: int) -> Rect2:
	var x0 := 8.0
	if k < 5:
		return Rect2(x0 + k * (SYN_CHIP_W + SYN_CHIP_GAP), SYN_Y, SYN_CHIP_W, SYN_H)
	var w := W - 16.0 - 5.0 * (SYN_CHIP_W + SYN_CHIP_GAP) - SYN_CHIP_GAP
	return Rect2(x0 + 5.0 * (SYN_CHIP_W + SYN_CHIP_GAP), SYN_Y, w, SYN_H)


func _draw_syn() -> void:
	for k in range(6):
		var r := _syn_chip_rect(k)
		if k < 5:
			var p: String = POS_KEYS[k]
			var n: int = int(syn_n.get(p, 0))
			var tr := syn_tier(p)
			var col: Color = POS[p].col
			var act := tr > 0
			draw_rect(r, Color(col, 0.55 if act else 0.14))
			draw_rect(r, Color(col, 1.0 if tr == 2 else (0.85 if tr == 1 else 0.28)), false, 3.0 if tr == 2 else 1.5)
			_text(Vector2(r.position.x, r.position.y + 19), "%s %d/%d%s" % [POS[p].nm, min(n, int(SYN_T[1])), int(SYN_T[1]), (" ★" if tr == 2 else "")], 15, Color(1, 1, 1, 1.0 if act else 0.45), r.size.x)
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


func _draw_syn_panel() -> void:
	var h := 52.0 + 5.0 * 48.0 + 66.0
	var r := Rect2(16, SYN_Y + SYN_H + 8, W - 32, h)
	draw_rect(r, Color(0.05, 0.07, 0.04, 0.97))
	draw_rect(r, GOLD, false, 3.0)
	_text(Vector2(32, r.position.y + 32), "포지션 시너지", 26, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(r.end.x - 96, r.position.y + 32), "탭해서 닫기", 16, Color(1, 1, 1, 0.5), 80, false, HORIZONTAL_ALIGNMENT_RIGHT)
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
	# 조합 — 재료가 모이면 금테가 반짝인다
	var pulse: float = 0.5 + 0.5 * sin(t_play * 6.5)
	var hot := rec_ok.size() > 0
	_btn(R_REC, Color(0.10, 0.16, 0.09, 0.92), Color(GOLD, 0.55 + 0.45 * pulse) if hot else Color(1, 1, 1, 0.16))
	if hot:
		_rrect(R_REC.grow(3.0), Color(0, 0, 0, 0), 5, Color(GOLD, 0.30 + 0.55 * pulse), 2)
	_text(Vector2(R_REC.position.x, R_REC.position.y + 26), "조합", 21, Color.WHITE if hot else Color(1, 1, 1, 0.72), R_REC.size.x, hot)
	_text(Vector2(R_REC.position.x, R_REC.position.y + 43), ("합성 %d" % rec_ok.size()) if hot else "도감 4", 12,
		GOLD if hot else Color(1, 1, 1, 0.40), R_REC.size.x)
	if hot:
		draw_circle(Vector2(R_REC.end.x - 8, R_REC.position.y + 8), 4.0 + 2.0 * pulse, Color(1, 0.95, 0.55, 0.55 + 0.45 * pulse))
	# 미션
	var dn := _mis_done_n()
	var all_done := mis.size() > 0 and dn >= mis.size()
	_btn(R_MIS, Color(0.09, 0.13, 0.19, 0.92), GOLD if all_done else Color("#6fb2f0", 0.75))
	_text(Vector2(R_MIS.position.x, R_MIS.position.y + 26), "미션", 21, Color.WHITE, R_MIS.size.x)
	_text(Vector2(R_MIS.position.x, R_MIS.position.y + 43), "%d/%d" % [dn, mis.size()], 13,
		GOLD if all_done else Color("#9ed2ff"), R_MIS.size.x)
	if all_done:
		_star(Vector2(R_MIS.end.x - 9, R_MIS.position.y + 9), 6.0, GOLD, 1.0)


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
	_text(Vector2(pr.end.x - 148, PANEL_Y + 42), "빈 곳 탭해서 닫기", 15, Color(1, 1, 1, 0.45), 124, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(28, PANEL_Y + 64), "재료 타워를 보드에 모으면 원클릭 합성 · 재료는 소모된다", 14, Color(1, 1, 1, 0.52), W - 56, false, HORIZONTAL_ALIGNMENT_LEFT)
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
		_text(Vector2(br.position.x, br.position.y + 27), "합성" if ok else "재료 %d/%d" % [int(m.got), int(m.total)], 19,
			Color.WHITE if ok else Color(1, 1, 1, 0.42), br.size.x, ok)
	_text(Vector2(28, pr.end.y - 14), "합성하면 첫 번째 재료 칸에 0티어 히든 타워가 생긴다 · 히든 타워는 포지션 시너지에 포함", 13,
		Color(1, 1, 1, 0.42), W - 56, false, HORIZONTAL_ALIGNMENT_LEFT)


func _draw_mis_panel() -> void:
	draw_rect(Rect2(0, PANEL_Y, W, H - PANEL_Y), Color(0.02, 0.03, 0.05, 0.90))
	var ph := 78.0 + mis.size() * 78.0 + 38.0
	var pr := Rect2(12, PANEL_Y + 6, W - 24, ph)
	_rrect(pr, Color(0.05, 0.07, 0.09, 0.99), 16, Color("#6fb2f0", 0.85), 3)
	var dn := _mis_done_n()
	_text(Vector2(28, PANEL_Y + 44), "미션 %d/%d" % [dn, mis.size()], 27, Color("#cfe6ff"), -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(pr.end.x - 148, PANEL_Y + 42), "빈 곳 탭해서 닫기", 15, Color(1, 1, 1, 0.45), 124, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(28, PANEL_Y + 66), "판마다 새로 도전 · 달성 즉시 보상 지급 · 모두 달성하면 금화 %d" % MIS_ALL_GOLD, 14, Color(1, 1, 1, 0.52), W - 56, false, HORIZONTAL_ALIGNMENT_LEFT)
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


func _draw_bottom() -> void:
	var hot := drag_from >= 0 and dragging and cells[drag_from] != null
	var show_i := drag_from if hot else (sel_cell if sel_cell >= 0 and cells[sel_cell] != null and state == "play" else -1)
	_btn(R_SELL, Color("#7a2733") if show_i >= 0 else Color("#3a1d22"), BAD)
	_text(Vector2(R_SELL.position.x, R_SELL.position.y + 56), "판매", 32, Color.WHITE, R_SELL.size.x)
	if show_i >= 0:
		_text(Vector2(R_SELL.position.x, R_SELL.position.y + 100), "+%d" % SELL_BACK[cells[show_i].s - 1], 26, GOLD, R_SELL.size.x)
	else:
		_text(Vector2(R_SELL.position.x, R_SELL.position.y + 100), "타워 선택", 17, Color(1, 1, 1, 0.5), R_SELL.size.x)
	var ok := gold >= summon_cost() and _empty_cells().size() > 0
	_btn(R_SUMMON, Color("#3f7d34") if ok else Color("#33402f"), GOLD if ok else Color("#ffffff33"))
	_text(Vector2(R_SUMMON.position.x, R_SUMMON.position.y + 62), "소환", 44, Color.WHITE if ok else Color(1, 1, 1, 0.45), R_SUMMON.size.x, true)
	if free_sum > 0:
		_text(Vector2(R_SUMMON.position.x, R_SUMMON.position.y + 104), "무료 %d" % free_sum, 26, GOOD, R_SUMMON.size.x, true)
	else:
		draw_circle(Vector2(R_SUMMON.get_center().x - 30, R_SUMMON.position.y + 95), 11, GOLD)
		_text(Vector2(R_SUMMON.get_center().x - 14, R_SUMMON.position.y + 105), "%d" % summon_cost(), 28, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_btn(R_SPEED, Color("#26303a"), Color("#ffffff55"))
	_text(Vector2(R_SPEED.position.x, R_SPEED.position.y + 70), "속도", 22, Color(1, 1, 1, 0.7), R_SPEED.size.x)
	_text(Vector2(R_SPEED.position.x, R_SPEED.position.y + 105), "x%d" % speed_x, 34, Color.WHITE, R_SPEED.size.x)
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


func _draw_mute() -> void:
	var c := R_MUTE.get_center()
	var on := not muted
	_btn(R_MUTE, Color(0.1, 0.13, 0.1, 0.85), Color("#ffcf3f") if on else Color(1, 1, 1, 0.35))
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
	if t.get("grow", false):
		ds.append("성장형 · 처치 %d → 피해 +%d%%" % [int(t.gk), int(min(float(t.gk) * GROW_PER, GROW_CAP) * 100.0)])
	return ds


func _info_h(i: int) -> float:
	var n := _info_lines(i).size()
	return 118.0 + n * 30.0 + (34.0 if _info_sp(i) != null else 0.0) + 48.0


func _info_top(i: int) -> float:
	var cr := cell_rect(i)
	return cr.end.y + 10.0 if cr.get_center().y < 520 else cr.position.y - _info_h(i) - 10.0


func _tm_rect(i: int) -> Rect2:
	return Rect2(32, _info_top(i) + _info_h(i) - 42.0, W - 64, 36)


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
	var chips: Array = [[("히든" if hd else ("JOKER" if jk else (m.t if t.s < 5 else "0티어"))), STAGE_COL[t.s - 1]], [POS[p].nm, POS[p].col], [a.nm, GOLD],
		["피해 %d" % int(tower_dmg(i)), Color.WHITE], ["%.1f초" % tower_cd(i), Color.WHITE], ["사거리 %d" % int(tower_rng(i)), Color.WHITE]]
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
	# 타겟팅 전환 — 탭할 때마다 선두 → 강적 → 약적
	var tr := _tm_rect(i)
	var tm := int(t.get("tm", 0)) % 3
	var tc: Color = TM_COL[tm]
	_btn(tr, Color(tc.darkened(0.78), 0.96), Color(tc, 0.85))
	_text(Vector2(tr.position.x + 12, tr.position.y + 25), "타겟 · %s" % TM_NM[tm], 20, Color(tc.lightened(0.35), 1.0), 200.0, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(tr.position.x + 12, tr.position.y + 25), "%s · 탭해서 전환" % TM_DS[tm], 15, Color(1, 1, 1, 0.72), tr.size.x - 24.0, false, HORIZONTAL_ALIGNMENT_RIGHT)


func _draw_bubbles() -> void:
	for b in bubbles:
		var fs := 22 if not b.boss else 24
		var sz := font.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var bw: float = min(sz.x + 28, W - 16)
		fs = _fit(b.s, bw - 28, fs)
		sz = font.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var bx: float = clamp(b.p.x - bw * 0.5, 8, W - bw - 8)
		var by: float = max(b.p.y - sz.y - 30, MAP_T + 4)
		var box := Rect2(bx, by, bw, sz.y + 16)
		var bg := Color.WHITE if not b.boss else Color("#ffe1e4")
		var a: float = clamp(b.t * 4, 0, 1)
		bg.a = a
		var tipx: float = clamp(b.p.x, bx + 14, bx + bw - 14)
		draw_colored_polygon(PackedVector2Array([Vector2(tipx - 8, box.end.y - 1), Vector2(tipx + 8, box.end.y - 1), Vector2(tipx, box.end.y + 12)]), bg)
		var sb := StyleBoxFlat.new()
		sb.bg_color = bg
		sb.set_corner_radius_all(14)
		if b.boss:
			sb.border_color = Color(BAD, a)
			sb.set_border_width_all(3)
		draw_style_box(sb, box)
		draw_string(font, Vector2(bx + 14, by + 8 + sz.y * 0.78), b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.13, 0.13, 0.13, a))


func _dim(a: float) -> void:
	draw_rect(Rect2(-position, get_viewport_rect().size), Color(0.04, 0.06, 0.04, a))


func _draw_reward() -> void:
	_dim(0.84)
	_text(Vector2(0, 342), "보스 처치!", 58, GOLD, W, true)
	_rule(Vector2(W * 0.5, 366), 108, GOLD)
	_text(Vector2(0, 412), "보상을 하나 고르세요", 24, Color(1, 1, 1, 0.72), W)
	for i in range(rewards.size()):
		var k: String = rewards[i]
		var r := _card_rect(i, rewards.size())
		_rrect(Rect2(r.position + Vector2(0, 7), r.size), Color(0, 0, 0, 0.35), 16)
		_rrect(r, Color(0.13, 0.18, 0.11, 0.98), 16, Color(GOLD, 0.70), 3)
		_rrect(Rect2(r.position, Vector2(r.size.x, 6)), Color(GOLD, 0.95), 3, Color(0, 0, 0, 0), 0, 16, 16, 0, 0)
		var ic := Vector2(r.get_center().x, r.position.y + 92)
		var pulse: float = 0.5 + 0.5 * sin(t_play * 2.0 + float(i))
		draw_circle(ic, 52, Color(GOLD, 0.08 + 0.05 * pulse))
		draw_arc(ic, 52, 0, TAU, 28, Color(GOLD, 0.30 + 0.15 * pulse), 2)
		_icon_reward(k, ic, 62, GOLD)
		var info: Dictionary = REWARDS[k]
		var nm: String = info.nm
		if k == "gold":
			nm = "금화 +%d" % _reward_gold()
		elif k == "pick":
			nm = "%s 선택권" % STAGE_TAG[(1 if wave < 10 else 2)]
		elif k == "joker":
			nm = "조커 %s" % STAGE_TAG[(1 if wave < 10 else 2)]
		_text(Vector2(r.position.x + 6, r.position.y + 200), nm, _fit(nm, r.size.x - 16, 26), Color.WHITE, r.size.x - 12)
		var sub := ""
		match k:
			"pick": sub = "3명 중 1명"
			"joker": sub = "아무 타워와 합성"
			"upfree": sub = "강화 비용 0"
			"freesum": sub = "소환 비용 0"
			"life": sub = "목숨 %d → %d" % [lives, lives + 5]
			"gold": sub = "즉시 지급"
		_text(Vector2(r.position.x, r.position.y + 240), sub, 20, Color(1, 1, 1, 0.6), r.size.x)
		_rrect(Rect2(r.position.x + 16, r.position.y + 262, r.size.x - 32, 26), Color(GOLD, 0.12), 8, Color(GOLD, 0.30), 1)
		_text(Vector2(r.position.x + 16, r.position.y + 281), "선택", 17, Color(GOLD, 0.9), r.size.x - 32)

func _draw_pick() -> void:
	_dim(0.84)
	var sc: Color = STAGE_COL[pick_stage - 1]
	_text(Vector2(0, 342), "타워 선택권", 54, GOLD, W, true)
	_rule(Vector2(W * 0.5, 366), 108, GOLD)
	_text(Vector2(0, 412), "%s · 1명 선택" % STAGE_TAG[pick_stage - 1], 24, Color(1, 1, 1, 0.75), W)
	for i in range(pick_opts.size()):
		var r := _card_rect(i, pick_opts.size())
		_rrect(Rect2(r.position + Vector2(0, 7), r.size), Color(0, 0, 0, 0.35), 16)
		_rrect(r, Color(0.13, 0.18, 0.11, 0.98), 16, Color(sc, 0.75), 3)
		_rrect(Rect2(r.position, Vector2(r.size.x, 6)), Color(sc, 0.95), 3, Color(0, 0, 0, 0), 0, 16, 16, 0, 0)
		_draw_tile({"m": pick_opts[i], "s": pick_stage, "mode": 0}, Rect2(r.position + Vector2(12, 22), Vector2(r.size.x - 24, 240)), 1.0, -1)
		var a: Dictionary = AB[members[pick_opts[i]].ab]
		var sub: String = String(a.ds[0])
		_text(Vector2(r.position.x + 6, r.position.y + 286), sub, _fit(sub, r.size.x - 12, 19), Color(1, 1, 1, 0.8), r.size.x - 12)

func _draw_title() -> void:
	_dim(0.94)
	_text(Vector2(0, 230), "클랜 디펜스", 72, GOLD, W, true)
	_text(Vector2(0, 280), "소환 · 같은 사람 합치기 · 강화", 24, Color(1, 1, 1, 0.75), W)
	_text(Vector2(0, 360), "오늘의 1上  %s" % seed_day, 26, STAGE_COL[3], W)
	var pool: Array = roster[3]
	for k in range(pool.size()):
		var cx := k % 3
		var cy := k / 3
		_draw_tile({"m": pool[k], "s": 4, "mode": 0}, Rect2(90 + cx * 190, 390 + cy * 200, 160, 180), 1.0)
	var x := 80.0
	for w in [5, 10, 15, 20]:
		var tx: Texture2D = tex.get(BOSSES[w].img)
		if tx:
			draw_texture_rect(tx, Rect2(x, 820, 96, 96), false)
		_text(Vector2(x - 20, 940), "W%d" % w, 22, Color(1, 1, 1, 0.7), 136)
		x += 150
	_btn(R_START, Color("#3f7d34"), GOLD)
	_text(Vector2(R_START.position.x, R_START.position.y + 74), "시작", 50, Color.WHITE, R_START.size.x, true)
	if best_wave > 0:
		_text(Vector2(0, 1200), "최고 WAVE %d · 오늘 %d" % [min(best_wave, WAVES), min(best_today, WAVES)], 24, Color(1, 1, 1, 0.6), W)


func _draw_over() -> void:
	_dim(0.85)
	_text(Vector2(0, 360), "클리어!" if won else "패배", 80, GOLD if won else BAD, W, true)
	if lose_why != "":
		_text(Vector2(0, 420), lose_why, 28, Color(1, 1, 1, 0.8), W)
	var rows := [["WAVE", "%d/%d" % [wave, WAVES]], ["목숨", "%d" % lives], ["처치", "%d" % kills], ["소환", "%d" % summons], ["최고 티어", STAGE_TAG[max(_top_stage(), 1) - 1]]]
	var y := 520.0
	for r in rows:
		_text(Vector2(160, y), r[0], 30, Color(1, 1, 1, 0.6), 200, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(360, y), r[1], 34, Color.WHITE, 200, true, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 64
	_btn(R_START, Color("#3f7d34"), GOLD)
	_text(Vector2(R_START.position.x, R_START.position.y + 74), "다시", 50, Color.WHITE, R_START.size.x, true)


# ── 시험용 자동 플레이(사람 플레이에는 안 쓰임) ──
var _auto_t := 0.0
func _auto(dt: float) -> void:
	if state == "reward":
		for want in ["pick", "joker", "upfree", "freesum", "gold", "life"]:
			if rewards.has(want):
				_take_reward(want)
				return
	if state == "pick":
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
	if bp != "" and (full or wave >= 4):
		var kind := "atk" if up_atk[bp] <= up_spd[bp] else "spd"
		if up_cost(kind, bp) <= summon_cost() or full:
			if _upgrade(kind, bp):
				return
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
