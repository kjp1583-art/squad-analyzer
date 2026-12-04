# 아리카페 1챕터 데이터 — 원본 aricafe.html 의 BASES·TEMPS·TOPS·RECIPES·CHAPTERS[0]·WHO·ARI·BAL 에서 옮겼다.
extends RefCounted

# 재료 칩 (원두 + 온도 + 토핑). 같은 id 'milk' 는 원본처럼 토핑 쪽 이름을 쓴다.
const ING := {
	"esp": {"n": "에스프", "ic": "esp"},
	"cb": {"n": "콜드", "ic": "cb"},
	"tea": {"n": "티", "ic": "tea"},
	"choco": {"n": "초코", "ic": "choco"},
	"frappe": {"n": "프라페", "ic": "frappe"},
	"hot": {"n": "따뜻", "ic": "hot"},
	"ice": {"n": "아이스", "ic": "ice"},
	"xice": {"n": "얼음+", "ic": "xice"},
	"milk": {"n": "우유", "ic": "milk"},
	"syrup": {"n": "시럽", "ic": "syrup"},
	"mat": {"n": "맛동산", "ic": "mat"},
	"whip": {"n": "휘핑", "ic": "whip"},
	"shot": {"n": "샷+", "ic": "shot"},
}

# 1장 시작 시 열린 재료(에스프레소 + 우유)로 만들 수 있는 메뉴 + 1장 보스 메뉴
const RECIPES := {
	"americano": {"n": "아메리카노", "base": "esp", "temp": "hot", "top": "none", "p": 9},
	"latte": {"n": "카페라떼", "base": "esp", "temp": "hot", "top": "milk", "p": 10},
	"cappuccino": {"n": "카푸치노", "base": "esp", "temp": "ice", "top": "milk", "p": 11},
	"b_latte": {"n": "궁극의 카페라떼", "base": "esp", "temp": "hot", "top": "milk", "p": 16, "boss": true},
}
const POOL := ["americano", "latte", "cappuccino"]

const CH1 := {
	"boss": "ugeoji", "bn": "듀우쿠키", "menu": "궁극의 카페라떼", "rec": "b_latte", "mul": 1.0,
	"intro": "…이 정도면 안 팔리진 않겠네요",
	"win": "…인정. 안 팔리진 않겠네요.",
	"lose": "안 팔리면 안 파는 거예요. …문 닫으시죠.",
	"count": 5, "speed": 1.0,
}

const WHO := [
	{"id": "seungwoo", "n": "승우", "lines": ["오늘도 왔어요 ㅋㅋ", "저는 가만히 있을게요 ㅋㅋ"]},
	{"id": "myeongtae", "n": "간장맛명태소환사", "lines": ["…저 원딜입니다.", "…조용히 마시고 갈게요."]},
	{"id": "ttokku", "n": "또꾸", "lines": ["지금 20시 51분.", "시간은 정확해야죠."]},
	{"id": "yumi", "n": "맛동산장인 유미", "lines": ["9시요.", "맛동산도 하나 주세요."]},
	{"id": "hallabong", "n": "헤롱우", "lines": ["아 맞다 여기가 거기네", "아직은 안 싫은데"]},
	{"id": "ongaeng", "n": "앙앵모르콩", "lines": ["90을 부르겠습니다", "그 가격이면 마시겠습니다."]},
	{"id": "yeri", "n": "예리야", "lines": ["저 보는 쪽이라 싸요", "3/5 ㄷㄷ"]},
	{"id": "gaeul", "n": "가을", "lines": ["빨리 주세요."]},
	{"id": "hungry", "n": "허기허기", "lines": ["나도 내려줘", "배고파요."]},
	{"id": "usjeul", "n": "우선즐겨", "lines": ["300 가긴 해요", "적당히 주세요."]},
]

const ARI := {
	"s": ["이… 이건 제가 만든 거 맞아요?", "오늘은 좀 잘 된 것 같은데요?", "네, 나왔습니다!"],
	"a": ["네, 여기요!", "금방 나왔죠?"],
	"c": ["저… 다시 할게요.", "근데 이거 와드 맞아요? 아 맞네"],
	"miss": ["아… 가버리셨네요.", "저는 그냥 따라가기만 했는데…"],
	"fever": ["지금은… 할 수 있을 것 같아요!", "손이 저절로 움직여요!"],
	"wrong": ["아, 이거 아니에요…!", "손이 미끄러졌어요…"],
	"over": ["으아, 넘쳤어요…!", "손이… 손이 미끄러졌어요…"],
	"order": ["어서 오세요!", "바로 만들어 드릴게요~", "이 메뉴는 자신 있어요!"],
}

# 손님 조건 — 화면에는 짧은 꼬리표만
const COND := {
	"ice3": "얼음×3", "perfect": "정확", "plain": "토핑 X", "quick": "빨리",
	"ristretto": "진하게", "lungo": "부드럽게", "microfoam": "얇은 거품", "extrahot": "65°C",
}

const BAL := {
	"combo_fever": 4, "fever_sec": 9.0, "fever_mul": 2,
	"grade_pts": {"S": 40, "A": 27, "B": 14, "C": 5},
	"sd_need": 100, "sd_time": 56, "zone_base": 0.20,
}

const HEAT := {1: 0.30, 2: 0.50, 3: 0.80}
