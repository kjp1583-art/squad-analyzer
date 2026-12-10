# 클랜 디펜스(가제) — 세로 화면 랜덤 디펜스
# 2026-12-10 사장님 지시: 폰에서도 하기 좋게 · 소환하면 3티어(1단)가 랜덤으로 나오고, 같은 사람 둘을 합치면 다음 단 랜덤 …
#   마지막은 내부티어 1上(4단). 합치기는 「같은 사람끼리만」, 영웅은 뺐다. 0티어는 숨은 5단(1上 둘을 합치면).
# 적은 바깥 고리 길을 끝없이 돈다. 살아 있는 적이 ENEMY_LIMIT 를 넘거나 보스를 BOSS_SEC 안에 못 잡으면 진다.
# 단마다 오늘의 명단(날짜 시드) ROSTER_N 명만 나온다 — 62명 중에서 같은 사람을 두 번 뽑기는 사실상 불가능해서.
extends Node2D

const W := 720.0
const H := 1280.0

# 고리 길(가운데 선)
const PL := 80.0
const PR := 640.0
const PT := 190.0
const PB := 870.0
const PATH_W := 70.0
const L1 := PR - PL
const L2 := PB - PT
const LOOP := 2.0 * (L1 + L2)

# 4×4 칸
const COLS := 4
const ROWS := 4
const CW := 110.0
const CH := 124.0
const GAP := 10.0
const GX := 125.0
const GY := 267.0

const WAVES := 20
const WAVE_SEC := 24.0
const SPAWN_N := 20
const SPAWN_SEC := 14.0
const ENEMY_LIMIT := 60
const BOSS_SEC := 60.0
const START_GOLD := 100
const ROSTER_N := 6
const BUBBLE_CD := 8.0
const BUBBLE_MAX := 2
const SAVE_PATH := "user://towerdef_rtd.cfg"

# 수치는 여기 한 곳
const STAGE_MUL := [1.0, 3.2, 9.0, 24.0, 60.0]
const SUMMON_ODDS := [0.90, 0.09, 0.01]   # 1단·2단·3단
const SUMMON_BASE := 20
const SUMMON_STEP := 1                     # 소환할 때마다 값이 오른다
const SELL_BACK := [8, 25, 70, 180, 450]
const HP0 := 26.0
const HPG := 1.27
const KILL_GOLD := 2
const WAVE_GOLD := 20
const BOSS_GOLD := 60
const SKILL_EVERY := 4                     # 대사 있는 사람은 4번째 공격마다 스킬(피해 ×3)

const POS := {
	"ad":  {"nm": "원딜", "cd": 0.6, "dmg": 10.0, "rng": 340.0, "col": Color("#ff9a3c")},
	"mid": {"nm": "미드", "cd": 1.6, "dmg": 13.0, "rng": 300.0, "aoe": 75.0, "col": Color("#b07cff")},
	"jg":  {"nm": "정글", "cd": 1.2, "dmg": 22.0, "rng": 260.0, "exe": 0.15, "col": Color("#5fd16a")},
	"top": {"nm": "탑",   "cd": 1.8, "dmg": 9.0,  "rng": 240.0, "knock": 30.0, "col": Color("#e2334f")},
	"sup": {"nm": "서폿", "cd": 1.4, "dmg": 6.0,  "rng": 280.0, "slow": 1.5, "buff": 0.15, "col": Color("#5aa9ff")},
}
const POS_KEYS := ["top", "jg", "mid", "ad", "sup"]
const STAGE_TAG := ["3티어", "2티어", "1中·下", "1上", "0티어"]
const STAGE_COL := [Color("#8a9a7a"), Color("#4f8fe0"), Color("#a46be6"), Color("#f2b632"), Color("#ff4d6d")]

# 대사·그림이 있는 클랜원(이름은 띄어쓰기 빼고 소문자로 맞춘다)
const SPECIAL := {
	"일단즐겨": {"img": "char_ildj", "ln": "이러면 저는 주의를 줄 수밖에 없어요", "ln2": "레드카드입니다", "card": true},
	"집중겜": {"img": "char_jjg", "ln": "집중해. 한 방이면 돼"},
	"망무새": {"img": "char_mms", "ln": "난 망했어..."},
	"단단묵직": {"img": "char_ddmj", "ln": "묵직하게 막아선다"},
	"김야옹": {"img": "char_kyo", "ln": "편의점 햄버거로 꺼지쇼"},
	"앙앵모르딱": {"img": "char_amd", "ln": "나 탑으로 포변할래"},
	"배불배불": {"img": "char_bbb", "ln": "아 서폿차이 ㅅㅂ"},
	"배고배고": {"img": "boss_bgb", "ln": "플레이브 콘서트 보러가서 롤체하실분"},
	"흐접새우": {"img": "hero_brj", "ln": "잘못들었습니다?"},
	"아리": {"img": "av_ari", "ln": "호에엥 하이영"},
	"heeツ": {"img": "av_hee", "ln": "모근이 너무 불쌍해.."},
	"jester": {"img": "hero_brj", "ln": "아 미연시하고싶다"},
	"한입": {"img": "hero_brj", "ln": "난 못생긴 여자 싫어해"},
	"하오": {"img": "hero_brj", "ln": "서폿 빈집털이하러가야겠다"},
	"팀원과싸우지말자": {"img": "hero_brj", "ln": "서폿도벽이즈의 시간이다"},
	"우거": {"img": "av_ugeoji", "ln": "아 뭐지요?"},
	"프싱": {"img": "char_psg", "ln": "용의 강림"},
	"맛동산장인유미": {"img": "char_yumi", "ln": "맛동산 드실래요?"},
	"조선제일하리보": {"img": "char_hrb", "ln": "집집집집집집"},
	"승수": {"img": "char_ssu", "ln": "승객 여러분, 안전벨트를 매 주세요."},
}

const BOSSES := {
	5: {"img": "boss_sr", "nm": "클랜마스터 신림", "hp": 2600.0, "sp": 60.0, "ln": ["장신씨.. 스탭하실래요?", "나랑 싸워서 지면 스탭하는거다?"]},
	10: {"img": "boss_ddo", "nm": "클랜마스터 또뀨", "hp": 9000.0, "sp": 58.0, "ln": ["장신씨, 진실의 방으로 오시죠.", "억울하면 이기면 됩니다. 규정입니다."]},
	15: {"img": "boss_tw", "nm": "멘헤라 태웅", "hp": 20000.0, "sp": 66.0, "ln": ["씩씩... 나와 같은 기분을 느껴봐라!!", "3연패다. 3연패. 씩씩."]},
	20: {"img": "boss_fin", "nm": "흐접새우 본체", "hp": 42000.0, "sp": 54.0, "ln": ["증바람 하실분?", "이거 캐리 픽임"]},
}

const INK := Color("#1b1f16")
const GOLD := Color("#ffcf3f")
const BAD := Color("#e2334f")
const GOOD := Color("#5fd16a")

var rng := RandomNumberGenerator.new()
var font: Font
var tex := {}

var members: Array = []          # {n, t, s, p, key}
var roster: Array = [[], [], [], [], []]   # 단별 오늘의 명단(members 인덱스)
var seed_day := ""

var state := "title"   # title · play · over
var wave := 0
var wave_t := 0.0
var spawn_left := 0
var spawn_t := 0.0
var gold := START_GOLD
var summons := 0
var kills := 0
var t_play := 0.0
var won := false
var speed_x := 1
var boss_id := -1
var boss_t := 0.0
var boss_w := 0
var lose_why := ""

var cells: Array = []    # 16칸, null 또는 타워
var enemies: Array = []
var shots: Array = []
var rings: Array = []
var floats: Array = []
var bubbles: Array = []
var next_eid := 1

# 끌기
var drag_from := -1
var drag_pos := Vector2.ZERO
var press_pos := Vector2.ZERO
var dragging := false
var sel_cell := -1

var best_wave := 0
var best_day := ""
var best_today := 0

# 버튼 칸
const R_SELL := Rect2(24, 950, 150, 150)
const R_SUMMON := Rect2(194, 950, 332, 150)
const R_SPEED := Rect2(546, 950, 150, 150)
const R_START := Rect2(160, 1010, 400, 120)

var autoplay := false
var fast := 1


func _ready() -> void:
	font = load("res://assets/font/Pretendard-Bold.subset.woff2")
	var fb = load("res://assets/font/fallback_cjk.ttf")
	if fb and font is FontFile:
		(font as FontFile).fallbacks = [fb]
	for k in ["char_ildj", "char_jjg", "char_mms", "char_ddmj", "char_kyo", "char_amd", "char_bbb", "boss_bgb",
			"hero_brj", "av_ari", "av_hee", "av_ugeoji", "char_psg", "char_yumi", "char_hrb", "char_ssu",
			"boss_sr", "boss_ddo", "boss_tw", "boss_fin"]:
		tex[k] = load("res://assets/img/%s.webp" % k)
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
	_load_members()
	_build_roster(seed_v)
	_load_best()
	rng.seed = seed_v
	if autoplay:
		_start()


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
		members.append({"n": m.n, "t": m.t, "s": int(m.s), "p": p, "key": key})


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
	summons = 0
	kills = 0
	t_play = 0.0
	won = false
	boss_id = -1
	lose_why = ""
	cells = []
	cells.resize(COLS * ROWS)
	enemies.clear()
	shots.clear()
	rings.clear()
	floats.clear()
	bubbles.clear()
	sel_cell = -1
	drag_from = -1


func _over(w: bool, why: String = "") -> void:
	won = w
	lose_why = why
	state = "over"
	_save_best()
	if autoplay:
		print("RESULT wave=%d won=%s kills=%d t=%d summons=%d top=%d gold=%d alive=%d why=%s" % [wave, w, kills, int(t_play), summons, _top_stage(), gold, enemies.size(), why])
		if fast > 1:
			get_tree().quit()


func _top_stage() -> int:
	var b := 0
	for c in cells:
		if c != null:
			b = max(b, c.s)
	return b


func summon_cost() -> int:
	return SUMMON_BASE + summons * SUMMON_STEP


func cell_rect(i: int) -> Rect2:
	var cx := i % COLS
	var cy := i / COLS
	return Rect2(GX + cx * (CW + GAP), GY + cy * (CH + GAP), CW, CH)


func cell_at(p: Vector2) -> int:
	for i in range(COLS * ROWS):
		if cell_rect(i).grow(GAP * 0.5).has_point(p):
			return i
	return -1


func _new_tower(st: int) -> Dictionary:
	var pool: Array = roster[st - 1]
	var mi: int = pool[rng.randi() % pool.size()]
	return {"m": mi, "s": st, "cd": rng.randf_range(0.2, 0.8), "n": 0, "bub": 0.0, "cards": 0, "pop": 0.35}


func _summon() -> bool:
	if state != "play" or gold < summon_cost():
		return false
	var empty: Array = []
	for i in range(cells.size()):
		if cells[i] == null:
			empty.append(i)
	if empty.is_empty():
		_float(R_SUMMON.get_center() + Vector2(0, -90), "칸 없음", BAD)
		return false
	gold -= summon_cost()
	summons += 1
	var x := rng.randf()
	var st := 1
	if x > SUMMON_ODDS[0] + SUMMON_ODDS[1]:
		st = 3
	elif x > SUMMON_ODDS[0]:
		st = 2
	var i: int = empty[rng.randi() % empty.size()]
	cells[i] = _new_tower(st)
	if st > 1:
		_float(cell_rect(i).get_center(), "대박! %s" % STAGE_TAG[st - 1], STAGE_COL[st - 1])
	return true


func can_merge(a: int, b: int) -> bool:
	if a == b or a < 0 or b < 0:
		return false
	var ta = cells[a]
	var tb = cells[b]
	return ta != null and tb != null and ta.m == tb.m and ta.s == tb.s and ta.s < 5


func _merge(a: int, b: int) -> void:
	var st: int = cells[a].s + 1
	cells[a] = null
	cells[b] = _new_tower(st)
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
	_float(R_SELL.get_center() + Vector2(0, -90), "+%d" % SELL_BACK[t.s - 1], GOLD)
	cells[i] = null
	if sel_cell == i:
		sel_cell = -1


# ── 입력(마우스 하나로 PC·폰 둘 다 — 터치는 마우스로 흉내 낸다) ──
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


func _press(p: Vector2) -> void:
	if state != "play":
		if R_START.has_point(p):
			_start()
		return
	if R_SUMMON.has_point(p):
		_summon()
		return
	if R_SPEED.has_point(p):
		speed_x = 1 + speed_x % 3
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
	if R_SELL.has_point(p):
		_sell(a)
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
	# 화면비가 9:16 과 다르면(긴 폰·PC 가로) 가운데로
	var vs := get_viewport_rect().size
	position = Vector2(max(0.0, (vs.x - W) * 0.5), max(0.0, (vs.y - H) * 0.5)).round()
	if state == "play":
		var n := fast * speed_x
		var dt: float = min(delta, 0.05) if fast == 1 else 1.0 / 30.0
		for i in range(n):
			_tick(dt)
			if state != "play":
				break
		if autoplay:
			_auto(delta * n)
	else:
		_step_fx(delta)
	queue_redraw()


func _tick(dt: float) -> void:
	t_play += dt
	_step_waves(dt)
	_step_enemies(dt)
	_step_towers(dt)
	_step_shots(dt)
	_step_fx(dt)
	if enemies.size() > ENEMY_LIMIT:
		_over(false, "적 %d마리 초과" % ENEMY_LIMIT)
		return
	if boss_id >= 0:
		boss_t -= dt
		if boss_t <= 0.0:
			var bb = _enemy(boss_id)
			if autoplay and bb != null:
				print("BOSS w=%d hp=%d/%d" % [bb.w, int(bb.hp), int(bb.mhp)])
				var tw := ""
				for c in cells:
					if c != null:
						tw += "%s%d " % [members[c.m].p, c.s]
				print("TOWERS ", tw)
			_over(false, "보스 시간 초과")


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


func _spawn_minion() -> void:
	var hp := HP0 * pow(HPG, wave - 1)
	enemies.append({"id": next_eid, "d": 0.0, "hp": hp, "mhp": hp, "sp": 80.0 + wave * 1.5,
		"slow": 0.0, "stun": 0.0, "boss": false, "r": 15.0, "w": wave, "say": 0.0})
	next_eid += 1


func _spawn_boss(w: int) -> void:
	var b: Dictionary = BOSSES[w]
	enemies.append({"id": next_eid, "d": 0.0, "hp": b.hp, "mhp": b.hp, "sp": b.sp,
		"slow": 0.0, "stun": 0.0, "boss": true, "r": 38.0, "w": w, "say": 1.0, "line": 0})
	boss_id = next_eid
	boss_t = BOSS_SEC * (1.5 if w >= WAVES else 1.0)
	boss_w = w
	next_eid += 1


func loop_pos(d: float) -> Vector2:
	d = fposmod(d, LOOP)
	if d < L1:
		return Vector2(PL + d, PT)
	d -= L1
	if d < L2:
		return Vector2(PR, PT + d)
	d -= L2
	if d < L1:
		return Vector2(PR - d, PB)
	d -= L1
	return Vector2(PL, PB - d)


func _step_enemies(dt: float) -> void:
	for e in enemies:
		if e.stun > 0.0:
			e.stun -= dt
			continue
		var sp: float = e.sp
		if e.slow > 0.0:
			e.slow -= dt
			sp *= 0.6
		e.d += sp * dt
		if e.boss:
			e.say -= dt
			if e.say <= 0.0:
				e.say = 9.0
				var lines: Array = BOSSES[e.w].ln
				_say_at(loop_pos(e.d), lines[e.line % lines.size()], true)
				e.line += 1


func _kill(e) -> void:
	enemies.erase(e)
	kills += 1
	if e.boss:
		gold += BOSS_GOLD
		_float(loop_pos(e.d), "+%d" % BOSS_GOLD, GOLD)
		boss_id = -1
		if e.w >= WAVES:
			_over(true)
	else:
		gold += KILL_GOLD + wave / 4


func hurt(e, dmg: float) -> void:
	e.hp -= dmg
	if e.hp <= 0.0 and enemies.has(e):
		_kill(e)


func _enemy(id: int):
	for e in enemies:
		if e.id == id:
			return e
	return null


func _target(p: Vector2, r: float):
	var best = null
	var bd := 1e9
	for e in enemies:
		var d: float = loop_pos(e.d).distance_to(p)
		if d > r:
			continue
		if e.boss:
			d -= 2000.0   # 보스가 사거리에 있으면 먼저
		if d < bd:
			bd = d
			best = e
	return best


func _sup_buff(i: int) -> float:
	var b := 0.0
	var cx := i % COLS
	var cy := i / COLS
	for o in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var nx: int = cx + o.x
		var ny: int = cy + o.y
		if nx < 0 or ny < 0 or nx >= COLS or ny >= ROWS:
			continue
		var t = cells[ny * COLS + nx]
		if t != null and members[t.m].p == "sup":
			b += POS.sup.buff * (1.0 + 0.25 * (t.s - 1))
	return b


func _step_towers(dt: float) -> void:
	for i in range(cells.size()):
		var t = cells[i]
		if t == null:
			continue
		t.bub -= dt
		t.pop = max(0.0, t.pop - dt)
		t.cd -= dt
		if t.cd > 0.0:
			continue
		var m: Dictionary = members[t.m]
		var df: Dictionary = POS[m.p]
		var c := cell_rect(i).get_center()
		var e = _target(c, df.rng)
		if e == null:
			t.cd = 0.1
			continue
		t.cd = df.cd
		t.n += 1
		var sp = SPECIAL.get(m.key)
		var skill: bool = sp != null and t.n % SKILL_EVERY == 0
		var dmg: float = df.dmg * STAGE_MUL[t.s - 1] * (1.0 + _sup_buff(i))
		if skill:
			dmg *= 3.0
			_bubble(i, sp.ln, false)
		var card := ""
		if sp != null and sp.has("card") and skill:
			t.cards += 1
			card = "red" if t.cards % 3 == 0 else "yellow"
			if card == "red":
				_bubble(i, sp.ln2, true)
		shots.append({"p": c, "to": e.id, "dmg": dmg, "pos": m.p, "s": t.s, "skill": skill, "card": card, "col": df.col})


func _step_shots(dt: float) -> void:
	for s in shots.duplicate():
		var e = _enemy(s.to)
		if e == null:
			shots.erase(s)
			continue
		var tp := loop_pos(e.d)
		var v: Vector2 = tp - s.p
		var step := 900.0 * dt
		if v.length() > step:
			s.p += v.normalized() * step
			continue
		shots.erase(s)
		_hit(s, e)


func _hit(s, e) -> void:
	var df: Dictionary = POS[s.pos]
	var tp := loop_pos(e.d)
	match s.pos:
		"mid":
			var r: float = df.aoe * (1.5 if s.skill else 1.0)
			rings.append({"p": tp, "r": 8.0, "max": r, "t": 0.25, "c": df.col})
			for o in enemies.duplicate():
				if loop_pos(o.d).distance_to(tp) <= r:
					hurt(o, s.dmg)
		"jg":
			if not e.boss and (e.hp - s.dmg) < e.mhp * df.exe:
				hurt(e, e.hp + 1.0)
			else:
				hurt(e, s.dmg)
		"top":
			hurt(e, s.dmg)
			if enemies.has(e):
				var k: float = df.knock * (2.0 if s.skill else 1.0) * (0.2 if e.boss else 1.0)
				e.d = max(0.0, e.d - k)
		"sup":
			hurt(e, s.dmg)
			if enemies.has(e):
				e.slow = df.slow * (2.0 if s.skill else 1.0)
		_:
			hurt(e, s.dmg)
	if s.card != "" and enemies.has(e):
		if s.card == "red":
			e.stun = 1.5 if not e.boss else 0.5
		else:
			e.slow = 2.0
		_float(tp + Vector2(0, -30), "레드카드" if s.card == "red" else "옐로카드", BAD if s.card == "red" else GOLD)


func _step_fx(dt: float) -> void:
	for r in rings.duplicate():
		r.t -= dt
		r.r = lerp(float(r.r), float(r.max), 0.3)
		if r.t <= 0.0:
			rings.erase(r)
	for f in floats.duplicate():
		f.t -= dt
		f.p.y -= 40.0 * dt
		if f.t <= 0.0:
			floats.erase(f)
	for b in bubbles.duplicate():
		b.t -= dt
		if b.t <= 0.0:
			bubbles.erase(b)


func _float(p: Vector2, s: String, c: Color) -> void:
	floats.append({"p": p, "s": s, "c": c, "t": 1.0})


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
	bubbles.append({"p": p + Vector2(0, -36), "s": s, "t": 2.6, "boss": boss})


# ── 그리기 ──
func _draw() -> void:
	var vs := get_viewport_rect().size
	draw_rect(Rect2(-position, vs), Color("#22331f"))
	_draw_path()
	_draw_cells()
	for r in rings:
		draw_arc(r.p, r.r, 0, TAU, 32, Color(r.c, clamp(r.t * 4.0, 0.0, 1.0)), 4.0)
	for e in enemies:
		_draw_enemy(e)
	for s in shots:
		if s.card != "":
			draw_rect(Rect2(s.p - Vector2(9, 12), Vector2(18, 24)), BAD if s.card == "red" else GOLD)
			draw_rect(Rect2(s.p - Vector2(9, 12), Vector2(18, 24)), INK, false, 2.0)
		else:
			draw_circle(s.p, 9.0 if s.skill else 5.0, GOLD if s.skill else s.col)
	_draw_hud()
	_draw_bottom()
	for f in floats:
		_text(f.p + Vector2(-90, 0), f.s, 26, f.c, 180, true)
	_draw_bubbles()
	if drag_from >= 0 and dragging and cells[drag_from] != null:
		var r := Rect2(drag_pos - Vector2(CW, CH) * 0.5, Vector2(CW, CH))
		_draw_tile(cells[drag_from], r, 0.85)
	if state == "title":
		_draw_title()
	elif state == "over":
		_draw_over()


func _text(p: Vector2, s: String, fs: int, c: Color, w: float = -1.0, outline: bool = false, align := HORIZONTAL_ALIGNMENT_CENTER) -> void:
	if outline:
		draw_string_outline(font, p, s, align, w, fs, 6, Color(0, 0, 0, c.a))
	draw_string(font, p, s, align, w, fs, c)


func _fit(s: String, w: float, fs: int) -> int:
	while fs > 10 and font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > w:
		fs -= 1
	return fs


func _draw_path() -> void:
	var road := Color("#c9b98f")
	var edge := Color("#8f7f58")
	var o := Rect2(PL - PATH_W * 0.5, PT - PATH_W * 0.5, L1 + PATH_W, L2 + PATH_W)
	draw_rect(o.grow(4), edge)
	draw_rect(o, road)
	var inner := Rect2(PL + PATH_W * 0.5, PT + PATH_W * 0.5, L1 - PATH_W, L2 - PATH_W)
	draw_rect(inner.grow(4), edge)
	draw_rect(inner, Color("#2c4227"))
	# 출발점 표시
	draw_rect(Rect2(PL - PATH_W * 0.5, PT - PATH_W * 0.5, 10, PATH_W), Color("#ffffff55"))
	# 진행 방향 화살표
	for d in [L1 * 0.5, L1 + L2 * 0.5, L1 * 1.5 + L2, 2 * L1 + L2 * 1.5]:
		var a := loop_pos(d)
		var b := loop_pos(d + 18.0)
		var dir := (b - a).normalized()
		var n := Vector2(-dir.y, dir.x)
		draw_colored_polygon(PackedVector2Array([a + dir * 12, a - dir * 8 + n * 9, a - dir * 8 - n * 9]), Color("#00000033"))


func _draw_cells() -> void:
	for i in range(cells.size()):
		var r := cell_rect(i)
		var hl := false
		if drag_from >= 0 and dragging and can_merge(drag_from, i):
			hl = true
		var bg := Color("#ffffff10")
		draw_rect(r, bg)
		draw_rect(r, Color("#ffffff22"), false, 2.0)
		if cells[i] != null:
			if i == drag_from and dragging:
				_draw_tile(cells[i], r, 0.25)
			else:
				var pop: float = cells[i].pop
				_draw_tile(cells[i], r.grow(pop * 20.0), 1.0)
		if hl:
			var a: float = 0.55 + 0.45 * sin(t_play * 10.0)
			draw_rect(r.grow(4), Color(1, 0.95, 0.4, a), false, 6.0)
		if i == sel_cell and cells[i] != null:
			var df: Dictionary = POS[members[cells[i].m].p]
			draw_arc(r.get_center(), df.rng, 0, TAU, 64, Color(1, 1, 1, 0.35), 3.0)
			draw_rect(r.grow(3), Color.WHITE, false, 4.0)


func _draw_tile(t, r: Rect2, a: float) -> void:
	var m: Dictionary = members[t.m]
	var st: int = t.s
	var col: Color = STAGE_COL[st - 1]
	if st == 5:
		col = Color.from_hsv(fposmod(t_play * 0.3, 1.0), 0.7, 1.0)
	var bg := Color(col.darkened(0.55), a)
	draw_rect(r, bg)
	var sp = SPECIAL.get(m.key)
	var img_key: String = sp.img if sp != null else "hero_brj"
	var tx: Texture2D = tex.get(img_key)
	if tx:
		var s: float = min(r.size.x - 10, r.size.y - 44)
		var ir := Rect2(r.get_center().x - s * 0.5, r.position.y + 22, s, s)
		draw_texture_rect(tx, ir, false, Color(1, 1, 1, a if sp != null else a * 0.45))
	# 이름 띠
	draw_rect(Rect2(r.position, Vector2(r.size.x, 22)), Color(0, 0, 0, 0.55 * a))
	var fs := _fit(m.n, r.size.x - 6, 17)
	_text(r.position + Vector2(0, 17), m.n, fs, Color(1, 1, 1, a), r.size.x)
	# 아래 띠: 티어 · 포지션
	var by := r.end.y - 22
	draw_rect(Rect2(r.position.x, by, r.size.x * 0.55, 22), Color(col, a))
	_text(Vector2(r.position.x, by + 17), m.t if st < 5 else "0", 16, Color(INK, a), r.size.x * 0.55)
	var pc: Color = POS[m.p].col
	draw_rect(Rect2(r.position.x + r.size.x * 0.55, by, r.size.x * 0.45, 22), Color(pc.darkened(0.35), a))
	_text(Vector2(r.position.x + r.size.x * 0.55, by + 17), POS[m.p].nm, 15, Color(1, 1, 1, a), r.size.x * 0.45)
	draw_rect(r, Color(col, a), false, 4.0 if st < 4 else 6.0)
	# 대사 있는 사람 표시
	if sp != null:
		draw_circle(r.position + Vector2(r.size.x - 10, 32), 7, Color(1, 1, 1, a))
		_text(r.position + Vector2(r.size.x - 20, 37), "…", 14, Color(INK, a), 20)


func _draw_enemy(e) -> void:
	var p := loop_pos(e.d)
	if e.boss:
		var tx: Texture2D = tex.get(BOSSES[e.w].img)
		draw_circle(p, e.r + 4, BAD)
		if tx:
			draw_texture_rect(tx, Rect2(p - Vector2(e.r, e.r), Vector2(e.r, e.r) * 2.0), false)
	else:
		var hue := fposmod(e.w * 0.13, 1.0)
		draw_circle(p, e.r + 2, INK)
		draw_circle(p, e.r, Color.from_hsv(hue, 0.55, 0.85))
		draw_circle(p + Vector2(-5, -3), 3, INK)
		draw_circle(p + Vector2(5, -3), 3, INK)
	if e.stun > 0.0:
		draw_arc(p, e.r + 7, 0, TAU, 20, GOLD, 3.0)
	elif e.slow > 0.0:
		draw_arc(p, e.r + 6, 0, TAU, 20, Color("#5aa9ff"), 2.0)
	var w: float = e.r * 2.0
	var f: float = clamp(e.hp / e.mhp, 0.0, 1.0)
	draw_rect(Rect2(p.x - w * 0.5, p.y - e.r - 10, w, 5), Color(0, 0, 0, 0.6))
	draw_rect(Rect2(p.x - w * 0.5, p.y - e.r - 10, w * f, 5), BAD if e.boss else GOOD)


func _bar(r: Rect2, f: float, c: Color) -> void:
	draw_rect(r, Color(0, 0, 0, 0.45))
	draw_rect(Rect2(r.position, Vector2(r.size.x * clamp(f, 0.0, 1.0), r.size.y)), c)


func _draw_hud() -> void:
	draw_rect(Rect2(0, 0, W, 132), Color(0, 0, 0, 0.35))
	# 웨이브
	_text(Vector2(24, 50), "WAVE", 20, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(96, 52), "%d/%d" % [max(wave, 1), WAVES], 36, Color.WHITE, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_bar(Rect2(24, 66, 220, 10), 1.0 - wave_t / WAVE_SEC if wave > 0 else 0.0, Color("#ffffffaa"))
	# 적 수
	var n := enemies.size()
	var ec := GOOD if n < ENEMY_LIMIT * 0.6 else (GOLD if n < ENEMY_LIMIT * 0.85 else BAD)
	_text(Vector2(276, 50), "적", 20, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)
	_text(Vector2(310, 52), "%d/%d" % [n, ENEMY_LIMIT], 36, ec, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	_bar(Rect2(276, 66, 200, 10), float(n) / ENEMY_LIMIT, ec)
	# 금화
	draw_circle(Vector2(530, 40), 15, GOLD)
	draw_circle(Vector2(530, 40), 15, INK, false, 2.0)
	_text(Vector2(554, 52), "%d" % gold, 36, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	# 보스 칸
	var b = _enemy(boss_id) if boss_id >= 0 else null
	if b != null:
		var info: Dictionary = BOSSES[b.w]
		var tx: Texture2D = tex.get(info.img)
		if tx:
			draw_texture_rect(tx, Rect2(20, 86, 40, 40), false)
		_text(Vector2(70, 114), info.nm, 20, Color.WHITE, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
		_bar(Rect2(250, 98, 330, 18), b.hp / b.mhp, BAD)
		var tc := Color.WHITE if boss_t > 15.0 else BAD
		_text(Vector2(596, 116), "%d초" % int(ceil(boss_t)), 26, tc, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	elif wave > 0:
		var nb := 0
		for k in BOSSES.keys():
			if k >= wave and (k > wave or boss_id < 0) and nb == 0 and k > wave:
				nb = k
		if nb > 0:
			var tx2: Texture2D = tex.get(BOSSES[nb].img)
			if tx2:
				draw_texture_rect(tx2, Rect2(20, 86, 40, 40), false, Color(1, 1, 1, 0.6))
			_text(Vector2(70, 114), "보스 · WAVE %d" % nb, 20, Color(1, 1, 1, 0.6), -1, false, HORIZONTAL_ALIGNMENT_LEFT)


func _draw_bottom() -> void:
	# 판매 칸
	var sell_hot := drag_from >= 0 and dragging
	draw_rect(R_SELL, Color("#3a1d22") if not sell_hot else Color("#7a2733"))
	draw_rect(R_SELL, BAD, false, 3.0)
	_text(Vector2(R_SELL.position.x, R_SELL.position.y + 70), "판매", 30, Color.WHITE, R_SELL.size.x)
	if sell_hot and cells[drag_from] != null:
		_text(Vector2(R_SELL.position.x, R_SELL.position.y + 112), "+%d" % SELL_BACK[cells[drag_from].s - 1], 26, GOLD, R_SELL.size.x)
	else:
		_text(Vector2(R_SELL.position.x, R_SELL.position.y + 112), "끌어다 놓기", 18, Color(1, 1, 1, 0.5), R_SELL.size.x)
	# 소환
	var ok := gold >= summon_cost() and _has_empty()
	draw_rect(R_SUMMON, Color("#3f7d34") if ok else Color("#33402f"))
	draw_rect(R_SUMMON, GOLD if ok else Color("#ffffff33"), false, 4.0)
	_text(Vector2(R_SUMMON.position.x, R_SUMMON.position.y + 72), "소환", 44, Color.WHITE if ok else Color(1, 1, 1, 0.45), R_SUMMON.size.x, true)
	draw_circle(Vector2(R_SUMMON.get_center().x - 34, R_SUMMON.position.y + 110), 12, GOLD)
	_text(Vector2(R_SUMMON.get_center().x - 18, R_SUMMON.position.y + 120), "%d" % summon_cost(), 30, GOLD, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
	# 속도
	draw_rect(R_SPEED, Color("#26303a"))
	draw_rect(R_SPEED, Color("#ffffff55"), false, 3.0)
	_text(Vector2(R_SPEED.position.x, R_SPEED.position.y + 92), "x%d" % speed_x, 44, Color.WHITE, R_SPEED.size.x)
	# 아래: 고른 사람 정보 또는 합치기 사다리
	var y := 1124.0
	if sel_cell >= 0 and cells[sel_cell] != null:
		var t = cells[sel_cell]
		var m: Dictionary = members[t.m]
		var df: Dictionary = POS[m.p]
		var sp = SPECIAL.get(m.key)
		_text(Vector2(24, y + 40), m.n, 32, Color.WHITE, -1, true, HORIZONTAL_ALIGNMENT_LEFT)
		var chips: Array = [[m.t if t.s < 5 else "0티어", STAGE_COL[t.s - 1]], [df.nm, df.col],
			["피해 %d" % int(df.dmg * STAGE_MUL[t.s - 1]), Color("#ffffff")], ["사거리 %d" % int(df.rng), Color("#ffffff")]]
		var x := 24.0
		for c in chips:
			var w := font.get_string_size(c[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x + 24
			draw_rect(Rect2(x, y + 60, w, 34), Color(c[1], 0.25))
			draw_rect(Rect2(x, y + 60, w, 34), c[1], false, 2.0)
			_text(Vector2(x, y + 85), c[0], 20, Color.WHITE, w)
			x += w + 8
		if sp != null:
			_text(Vector2(24, y + 132), "「%s」" % sp.ln, 22, Color(1, 1, 1, 0.75), W - 48, false, HORIZONTAL_ALIGNMENT_LEFT)
	else:
		# 합치기 사다리: 3티어 → 2티어 → 1中·下 → 1上 (→ 0)
		var x2 := 24.0
		var bw := 118.0
		for st in range(1, 5):
			var r := Rect2(x2, y + 26, bw, 60)
			draw_rect(r, Color(STAGE_COL[st - 1], 0.22))
			draw_rect(r, STAGE_COL[st - 1], false, 3.0)
			_text(Vector2(x2, y + 66), STAGE_TAG[st - 1], 22, Color.WHITE, bw)
			if st < 4:
				_text(Vector2(x2 + bw, y + 66), "×2›", 22, Color(1, 1, 1, 0.6), 54)
			x2 += bw + 54
		_text(Vector2(24, y + 128), "같은 사람 2명 → 다음 티어 랜덤", 22, Color(1, 1, 1, 0.55), W - 48, false, HORIZONTAL_ALIGNMENT_LEFT)


func _has_empty() -> bool:
	for c in cells:
		if c == null:
			return true
	return false


func _draw_bubbles() -> void:
	for b in bubbles:
		var fs := 22 if not b.boss else 24
		var sz := font.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var bw: float = min(sz.x + 28, W - 16)
		fs = _fit(b.s, bw - 28, fs)
		sz = font.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var bx: float = clamp(b.p.x - bw * 0.5, 8, W - bw - 8)
		var by: float = max(b.p.y - sz.y - 30, 140)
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


func _draw_title() -> void:
	draw_rect(Rect2(-position, get_viewport_rect().size), Color(0.07, 0.1, 0.06, 0.94))
	_text(Vector2(0, 250), "클랜 디펜스", 72, GOLD, W, true)
	_text(Vector2(0, 300), "소환 · 같은 사람 합치기 · 1上 완성", 24, Color(1, 1, 1, 0.75), W)
	# 오늘의 1上
	_text(Vector2(0, 390), "오늘의 1上  %s" % seed_day, 26, STAGE_COL[3], W)
	var pool: Array = roster[3]
	for k in range(pool.size()):
		var cx := k % 3
		var cy := k / 3
		var r := Rect2(90 + cx * 190, 420 + cy * 200, 160, 180)
		_draw_tile({"m": pool[k], "s": 4}, r, 1.0)
	# 보스
	var x := 80.0
	for w in [5, 10, 15, 20]:
		var tx: Texture2D = tex.get(BOSSES[w].img)
		if tx:
			draw_texture_rect(tx, Rect2(x, 850, 96, 96), false)
		_text(Vector2(x - 20, 970), "W%d" % w, 22, Color(1, 1, 1, 0.7), 136)
		x += 150
	draw_rect(R_START, Color("#3f7d34"))
	draw_rect(R_START, GOLD, false, 4.0)
	_text(Vector2(R_START.position.x, R_START.position.y + 80), "시작", 52, Color.WHITE, R_START.size.x, true)
	if best_wave > 0:
		_text(Vector2(0, 1190), "최고 WAVE %d · 오늘 %d" % [min(best_wave, WAVES), min(best_today, WAVES)], 24, Color(1, 1, 1, 0.6), W)


func _draw_over() -> void:
	draw_rect(Rect2(-position, get_viewport_rect().size), Color(0, 0, 0, 0.8))
	_text(Vector2(0, 360), "클리어!" if won else "패배", 80, GOLD if won else BAD, W, true)
	if lose_why != "":
		_text(Vector2(0, 420), lose_why, 28, Color(1, 1, 1, 0.8), W)
	var rows := [["WAVE", "%d/%d" % [wave, WAVES]], ["처치", "%d" % kills], ["소환", "%d" % summons], ["최고 티어", STAGE_TAG[max(_top_stage(), 1) - 1]]]
	var y := 520.0
	for r in rows:
		_text(Vector2(160, y), r[0], 30, Color(1, 1, 1, 0.6), 200, false, HORIZONTAL_ALIGNMENT_LEFT)
		_text(Vector2(360, y), r[1], 34, Color.WHITE, 200, true, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 64
	draw_rect(R_START, Color("#3f7d34"))
	draw_rect(R_START, GOLD, false, 4.0)
	_text(Vector2(R_START.position.x, R_START.position.y + 80), "다시", 52, Color.WHITE, R_START.size.x, true)


# ── 시험용 자동 플레이(사람 플레이에는 안 쓰임) ──
var _auto_t := 0.0
func _auto(dt: float) -> void:
	if state != "play":
		return
	_auto_t -= dt
	if _auto_t > 0.0:
		return
	_auto_t = 0.25
	# 합칠 수 있으면 높은 단부터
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
	if gold >= summon_cost():
		if _has_empty():
			_summon()
			return
		# 꽉 찼고 합칠 게 없으면 가장 낮은 단 하나를 판다
		var lo := -1
		for i in range(cells.size()):
			if cells[i] != null and (lo < 0 or cells[i].s < cells[lo].s):
				lo = i
		if lo >= 0 and cells[lo].s <= 2:
			_sell(lo)
