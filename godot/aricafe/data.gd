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
