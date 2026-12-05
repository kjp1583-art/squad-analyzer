# 아리카페 데이터 — 원본 aricafe.html 의 데이터·스토리(BASES·TOPS·TEMPS·RECIPES·GEAR·CHAPTERS·WHO·ARI·BAL·STORY·EVT_STORY)를
# game.json 으로 뽑아 그대로 읽는다(tools/extract.js). 여기에는 화면용 짧은 꼬리표만 따로 둔다.
extends RefCounted

static var G := {}

static func load_all() -> Dictionary:
	if G.is_empty():
		var f := FileAccess.open("res://game.json", FileAccess.READ)
		G = JSON.parse_string(f.get_as_text())
		var rec := {}
		for r in G.RECIPES:
			var seq := [r.base, r.temp]
			if r.top != "none":
				seq.append(r.top)
			r.seq = seq
			rec[r.id] = r
		G.REC = rec
		var ev := {}
		for e in G.EVT_STORY:
			ev[e.id] = e
		G.EVT_BY_ID = ev
		# 2026-12-05 사장님 「신규캐릭터 프싱, hee 추가 — 역할은 뭐든」 → 단골 손님으로
		G.WHO.append({"id": "psing", "n": "프싱", "lines": ["오늘 추천 메뉴 뭐예요?", "아 여기 분위기 좋다."]})
		G.WHO.append({"id": "hee", "n": "hee", "lines": ["아리 씨, 오늘도 제일 달달한 걸로 부탁해요!", "안녕하세요~ 저 또 왔어요."]})
	return G

# 손님 조건 — 화면에는 짧은 꼬리표만
const COND := {
	"ice3": "얼음×3", "perfect": "정확", "plain": "토핑 X", "quick": "빨리",
	"ristretto": "리스트레토", "lungo": "룽고", "microfoam": "마이크로폼", "extrahot": "65°C",
}

const HEAT := {1: 0.30, 2: 0.50, 3: 0.80}

const STATN := {"taste": "맛", "aroma": "향", "visual": "비주얼", "skill": "숙련"}
const STATKEY := ["taste", "aroma", "visual", "skill"]

const GEAR_IC := {"beans": "esp", "machine": "hot", "decor": "whip", "grinder": "cb"}

const ARI_EXTRA := {
	"wrong": ["아, 이거 아니에요…!", "손이 미끄러졌어요…"],
	"over": ["으아, 넘쳤어요…!", "손이… 손이 미끄러졌어요…"],
	"order": ["어서 오세요!", "사장님, 새 주문 들어왔어요!", "이 메뉴는 자신 있어요!"],
}

# 🔥 2026-12-05 사장님 「댐퍼·얼음·불세기가 부실」 → B안(메뉴마다 정답)
# 메뉴마다 맞는 불 세기(1 약 · 2 중 · 3 강). 주문표에 불꽃 개수로 보여 주고, 틀리면 등급 상한 B.
const REC_HEAT := {
	"americano": 2, "latte": 2, "cappuccino": 1, "matlatte": 1, "coldbrew": 1, "icetea": 1,
	"milktea": 2, "frappe": 3, "darkmocha": 3, "chocofrappe": 3, "shotade": 3, "matfrappe": 3,
	"b_latte": 2, "b_milktea": 2, "b_matfrappe": 3, "b_americano": 3,
}
# 얼음 개수: 아이스 2 · 얼음 많이 3 (얼음×3 조건도 3)
const ICE_N := {"ice": 2, "xice": 3}
# 탬핑(꾹 누르는 시간 = 세기): 0.9초에 가득. 초록 구간에서 떼면 성공.
const TAMP_FULL := 0.9
const TAMP_BAND := Vector2(0.55, 0.8)
