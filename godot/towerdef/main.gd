# 클랜 디펜스(가제) — 클랜원 타워 + 직접 움직이는 브장신 영웅
# 2026-12-10 사장님 선택: 시안 A 히어로 TD · 고닷 · 타워 대사는 말풍선만.
# 한 판 = 웨이브 20 · 5웨이브마다 보스(신림 → 또뀨 → 태웅 → 흐접새우 본체) · 길 모양은 날짜 시드로 매일 바뀐다.
# 영웅은 WASD/방향키(폰: 끌기)로 움직이며 자동 공격, 쓰러진 적의 금화는 영웅이 직접 주워야 한다(가만히 서 있으면 돈이 사라진다).
extends Node2D

const W := 1280.0
const H := 720.0
const MAP_TOP := 56.0
const MAP_BOT := 598.0
const PATH_HALF := 30.0
const WAVES := 20
const LIVES := 20
const START_GOLD := 260
const BUBBLE_CD := 8.0
const BUBBLE_MAX := 2
const SAVE_PATH := "user://towerdef_best.cfg"

const INK := Color("#1b1f16")
const GOLD := Color("#ffcf3f")
const MINE := Color("#5aa9ff")
const BAD := Color("#e2334f")

# 타워 6명 — 수치는 여기 한 곳. ln = 스킬이 나갈 때 말풍선(같은 타워 8초에 한 번).
const TW := {
	"ildj": {"nm": "일단즐겨", "cost": 120, "rng": 210.0, "cd": 1.4, "dmg": 10.0,
		"ln": "이러면 저는 주의를 줄 수밖에 없어요", "ln2": "레드카드입니다"},
	"jjg": {"nm": "집중겜", "cost": 150, "rng": 380.0, "cd": 2.2, "dmg": 62.0, "crit": 0.3,
		"ln": "집중해. 한 방이면 돼"},
	"mms": {"nm": "망무새", "cost": 130, "rng": 230.0, "cd": 2.0, "dmg": 26.0, "aoe": 72.0,
		"ln": "난 망했어..."},
	"ddmj": {"nm": "단단묵직", "cost": 110, "rng": 125.0, "cd": 2.6, "dmg": 12.0, "knock": 46.0,
		"ln": "묵직하게 막아선다"},
	"kyo": {"nm": "김야옹", "cost": 120, "rng": 230.0, "cd": 1.3, "dmg": 20.0, "bounce": 2,
		"ln": "편의점 햄버거로 꺼지쇼"},
	"amd": {"nm": "앙앵모르딱", "cost": 140, "rng": 200.0, "cd": 2.8, "dmg": 12.0, "stun": 1.0, "aura": 160.0,
		"swap": 20.0, "top_dmg": 30.0, "knock": 40.0, "ln": "나 탑으로 포변할래"},
	# 배불배불 — 주변 타워가 적을수록(서폿 없이 혼자일수록) 세다
	"bbb": {"nm": "배불배불", "cost": 130, "rng": 240.0, "cd": 1.0, "dmg": 15.0, "alone": 180.0,
		"ln": "아 서폿차이 ㅅㅂ"},
	# 배고배고 — 쏠 때마다 효과가 랜덤(롤체 룰렛)
	"bgb": {"nm": "배고배고", "cost": 140, "rng": 220.0, "cd": 1.7, "dmg": 18.0,
		"ln": "플레이브 콘서트 보러가서 롤체하실분"},
}
const TW_ORDER := ["ildj", "jjg", "mms", "ddmj", "kyo", "amd", "bbb", "bgb"]
const MAX_LV := 3

const BOSSES := {
	5: {"img": "boss_sr", "nm": "클랜마스터 신림", "hp": 1400.0, "sp": 46.0, "ln": ["장신씨.. 스탭하실래요?", "나랑 싸워서 지면 스탭하는거다?"]},
	10: {"img": "boss_ddo", "nm": "클랜마스터 또뀨", "hp": 3600.0, "sp": 44.0, "ln": ["장신씨, 진실의 방으로 오시죠.", "억울하면 이기면 됩니다. 규정입니다."]},
	15: {"img": "boss_tw", "nm": "멘헤라 태웅", "hp": 8000.0, "sp": 52.0, "ln": ["씩씩... 나와 같은 기분을 느껴봐라!!", "3연패다. 3연패. 씩씩."]},
	20: {"img": "boss_fin", "nm": "흐접새우 본체", "hp": 17000.0, "sp": 40.0, "ln": ["증바람 하실분?", "이거 캐리 픽임"]},
}

var rng := RandomNumberGenerator.new()
var font: Font
var tex := {}

# 길
var pts: PackedVector2Array
var seg_len: PackedFloat32Array
var path_len := 0.0
var seed_day := ""

# 상태
var state := "title"   # title · play · over
var wave := 0
var lives := LIVES
var gold := START_GOLD
var t_play := 0.0
var spawn_left := 0
var spawn_t := 0.0
var wave_gap := 0.0
var boss_pending := false
var kills := 0
var won := false
var speed_x := 1.0

var hero := {"p": Vector2(640, 330), "cd": 0.0, "lv": 1, "face": 1.0}
var enemies: Array = []
var towers: Array = []
var shots: Array = []
var coins: Array = []
var rings: Array = []
var floats: Array = []
var bubbles: Array = []
var next_eid := 1

var sel := ""            # 고른 카드
var hover := Vector2(-999, -999)
var joy_id := -1
var joy_o := Vector2.ZERO
var joy_v := Vector2.ZERO

var best_today := 0
var best_all := 0

# UI
var ui: CanvasLayer
var hud: Label
var gap_lbl: Label
var cards := {}
var panel: Panel
var panel_title: Label
var panel_body: Label
var panel_btn: Button
var spd_btn: Button

# 시험용 — ?auto=1 이면 봇이 영웅을 몰고 타워를 깐다
var autoplay := false
var fast := 1
var lazy := false


func _ready() -> void:
	font = load("res://assets/font/Pretendard-Bold.subset.woff2")
	for k in ["ildj", "jjg", "mms", "ddmj", "kyo", "amd", "bbb"]:
		tex[k] = load("res://assets/img/char_%s.webp" % k)
	tex["bgb"] = load("res://assets/img/boss_bgb.webp")
	for k in ["boss_sr", "boss_ddo", "boss_tw", "boss_fin", "hero_brj"]:
		tex[k] = load("res://assets/img/%s.webp" % k)
	var d := Time.get_date_dict_from_system()
	seed_day = "%04d-%02d-%02d" % [d.year, d.month, d.day]
	_build_path(hash(seed_day))
	_load_best()
	_build_ui()
	if OS.has_feature("web"):
		var q = JavaScriptBridge.eval("location.search", true)
		if typeof(q) == TYPE_STRING and q.find("auto=1") >= 0:
			autoplay = true
	for a in OS.get_cmdline_user_args():
		if a == "--auto":
			autoplay = true
		if a == "--lazy":
			lazy = true
		if a.begins_with("--seed="):
			_build_path(int(a.substr(7)))
		if a == "--fast":
			fast = 40
	if autoplay:
		_start()


# ── 길: 날짜 시드로 왼쪽 → 오른쪽 기지까지 꺾이는 길 ──
func _build_path(s: int) -> void:
	rng.seed = s
	pts = PackedVector2Array()
	var cols := 5
	var y := rng.randf_range(MAP_TOP + 70, MAP_BOT - 70)
	pts.append(Vector2(-40, y))
	for i in range(cols):
		var x := 150.0 + (i + 0.5) * (1040.0 / cols) + rng.randf_range(-40, 40)
		pts.append(Vector2(x, y))
		var ny := y
		while abs(ny - y) < 150:
			ny = rng.randf_range(MAP_TOP + 60, MAP_BOT - 60)
		y = ny
		pts.append(Vector2(x, y))
	pts.append(Vector2(1200, y))
	seg_len = PackedFloat32Array()
	path_len = 0.0
	for i in range(pts.size() - 1):
		var l := pts[i].distance_to(pts[i + 1])
		seg_len.append(l)
		path_len += l


func path_pos(d: float) -> Vector2:
	var acc := 0.0
	for i in range(seg_len.size()):
		if d <= acc + seg_len[i]:
			return pts[i].lerp(pts[i + 1], (d - acc) / max(seg_len[i], 0.001))
		acc += seg_len[i]
	return pts[pts.size() - 1]


func dist_to_path(p: Vector2) -> float:
	var best := 1e9
	for i in range(pts.size() - 1):
		var c := Geometry2D.get_closest_point_to_segment(p, pts[i], pts[i + 1])
		best = min(best, c.distance_to(p))
	return best


# ── 저장 ──
func _load_best() -> void:
	var cf := ConfigFile.new()
	if cf.load(SAVE_PATH) == OK:
		best_all = int(cf.get_value("best", "all", 0))
		if str(cf.get_value("best", "day", "")) == seed_day:
			best_today = int(cf.get_value("best", "today", 0))


func _save_best() -> void:
	var reached := wave if not won else WAVES + 1
	best_today = max(best_today, reached)
	best_all = max(best_all, reached)
	var cf := ConfigFile.new()
	cf.set_value("best", "all", best_all)
	cf.set_value("best", "day", seed_day)
	cf.set_value("best", "today", best_today)
	cf.save(SAVE_PATH)


# ── UI ──
func _build_ui() -> void:
	ui = CanvasLayer.new()
	add_child(ui)
	var top := ColorRect.new()
	top.color = Color(0, 0, 0, 0.55)
	top.position = Vector2.ZERO
	top.size = Vector2(W, 50)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(top)
	hud = Label.new()
	hud.position = Vector2(20, 9)
	hud.add_theme_font_size_override("font_size", 22)
	ui.add_child(hud)
	spd_btn = Button.new()
	spd_btn.text = "x1"
	spd_btn.position = Vector2(W - 84, 7)
	spd_btn.size = Vector2(70, 36)
	spd_btn.focus_mode = Control.FOCUS_NONE
	spd_btn.pressed.connect(func():
		speed_x = 2.0 if speed_x == 1.0 else 1.0
		spd_btn.text = "x%d" % int(speed_x))
	ui.add_child(spd_btn)
	gap_lbl = Label.new()
	gap_lbl.position = Vector2(0, 66)
	gap_lbl.size = Vector2(W, 50)
	gap_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	gap_lbl.add_theme_font_size_override("font_size", 30)
	gap_lbl.add_theme_color_override("font_color", GOLD)
	gap_lbl.add_theme_color_override("font_outline_color", Color.BLACK)
	gap_lbl.add_theme_constant_override("outline_size", 8)
	ui.add_child(gap_lbl)

	var bar := ColorRect.new()
	bar.color = Color(0, 0, 0, 0.65)
	bar.position = Vector2(0, MAP_BOT + 2)
	bar.size = Vector2(W, H - MAP_BOT - 2)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(bar)
	var x := 18.0
	for k in TW_ORDER:
		var b := Button.new()
		b.position = Vector2(x, MAP_BOT + 10)
		b.size = Vector2(104, 104)
		b.focus_mode = Control.FOCUS_NONE
		b.toggle_mode = true
		b.clip_contents = true
		var ic := TextureRect.new()
		ic.texture = tex[k]
		ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		ic.position = Vector2(4, 0)
		ic.size = Vector2(96, 80)
		ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.add_child(ic)
		var l := Label.new()
		l.text = "%s  %d" % [TW[k].nm, TW[k].cost]
		l.position = Vector2(0, 78)
		l.size = Vector2(104, 24)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_theme_font_size_override("font_size", 14)
		l.add_theme_color_override("font_outline_color", Color.BLACK)
		l.add_theme_constant_override("outline_size", 5)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.add_child(l)
		var kk: String = k
		b.pressed.connect(func(): _pick_card(kk))
		ui.add_child(b)
		cards[k] = b
		x += 114.0

	panel = Panel.new()
	panel.position = Vector2(W / 2 - 300, 150)
	panel.size = Vector2(600, 380)
	var psb := StyleBoxFlat.new()
	psb.bg_color = Color(0.08, 0.1, 0.07, 0.94)
	psb.set_corner_radius_all(18)
	psb.border_color = GOLD
	psb.set_border_width_all(3)
	panel.add_theme_stylebox_override("panel", psb)
	ui.add_child(panel)
	panel_title = Label.new()
	panel_title.position = Vector2(0, 30)
	panel_title.size = Vector2(600, 60)
	panel_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	panel_title.add_theme_font_size_override("font_size", 44)
	panel_title.add_theme_color_override("font_color", GOLD)
	panel.add_child(panel_title)
	panel_body = Label.new()
	panel_body.position = Vector2(40, 110)
	panel_body.size = Vector2(520, 170)
	panel_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	panel_body.add_theme_font_size_override("font_size", 22)
	panel.add_child(panel_body)
	panel_btn = Button.new()
	panel_btn.position = Vector2(200, 290)
	panel_btn.size = Vector2(200, 62)
	panel_btn.add_theme_font_size_override("font_size", 28)
	panel_btn.focus_mode = Control.FOCUS_NONE
	panel_btn.pressed.connect(_start)
	panel.add_child(panel_btn)
	_show_title()


func _show_title() -> void:
	panel.visible = true
	panel_title.text = "클랜 디펜스"
	panel_body.text = "WASD · 끌기  =  영웅 이동 · 금화 줍기\n카드 → 빈 땅  =  타워\n타워 누르기  =  강화\n\n오늘 최고 %s  ·  전체 최고 %s" % [_wave_txt(best_today), _wave_txt(best_all)]
	panel_btn.text = "시작"


func _wave_txt(v: int) -> String:
	if v <= 0:
		return "-"
	if v > WAVES:
		return "클리어"
	return "%d웨이브" % v


func _pick_card(k: String) -> void:
	if state != "play":
		cards[k].button_pressed = false
		return
	sel = "" if sel == k else k
	for kk in cards:
		cards[kk].button_pressed = (kk == sel)


func _start() -> void:
	state = "play"
	panel.visible = false
	wave = 0
	lives = LIVES
	gold = START_GOLD
	t_play = 0.0
	kills = 0
	won = false
	enemies.clear(); towers.clear(); shots.clear(); coins.clear(); rings.clear(); floats.clear(); bubbles.clear()
	hero = {"p": Vector2(640, 330), "cd": 0.0, "lv": 1, "face": 1.0}
	sel = ""
	for kk in cards:
		cards[kk].button_pressed = false
	wave_gap = 5.0
	spawn_left = 0


func _over(w: bool) -> void:
	state = "over"
	if autoplay:
		print("RESULT wave=%d won=%s kills=%d t=%d towers=%d gold=%d lives=%d" % [wave, w, kills, int(t_play), towers.size(), gold, lives])
		if fast > 1:
			get_tree().quit()
	won = w
	_save_best()
	panel.visible = true
	panel_title.text = "클리어!" if w else "기지 함락"
	panel_body.text = "%s  ·  처치 %d  ·  %d분 %02d초\n\n오늘 최고 %s  ·  전체 최고 %s" % [
		_wave_txt(WAVES + 1 if w else wave), kills, int(t_play) / 60, int(t_play) % 60, _wave_txt(best_today), _wave_txt(best_all)]
	panel_btn.text = "다시"
	sel = ""
	for kk in cards:
		cards[kk].button_pressed = false


# ── 입력 ──
func _unhandled_input(ev: InputEvent) -> void:
	if state != "play":
		return
	if ev is InputEventScreenTouch:
		if ev.pressed:
			if sel != "":
				_place(sel, ev.position)
			elif not _try_upgrade(ev.position) and joy_id < 0:
				joy_id = ev.index
				joy_o = ev.position
				joy_v = Vector2.ZERO
		elif ev.index == joy_id:
			joy_id = -1
			joy_v = Vector2.ZERO
	elif ev is InputEventScreenDrag and ev.index == joy_id:
		var d: Vector2 = ev.position - joy_o
		joy_v = d.limit_length(70.0) / 70.0 if d.length() > 8.0 else Vector2.ZERO
	elif ev is InputEventMouseButton and ev.device != InputEvent.DEVICE_ID_EMULATION:
		if ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
			if sel != "":
				_place(sel, ev.position)
			else:
				_try_upgrade(ev.position)
		elif ev.pressed and ev.button_index == MOUSE_BUTTON_RIGHT:
			_pick_card(sel)
	elif ev is InputEventMouseMotion:
		hover = ev.position
	elif ev is InputEventKey and ev.pressed and not ev.echo:
		var n: int = ev.keycode - KEY_1
		if n >= 0 and n < TW_ORDER.size():
			_pick_card(TW_ORDER[n])
		elif ev.keycode == KEY_ESCAPE:
			_pick_card(sel)
		elif ev.keycode == KEY_SPACE and spawn_left == 0 and enemies.is_empty() and wave_gap > 0.0:
			wave_gap = 0.01


func can_place(p: Vector2) -> bool:
	if p.y < MAP_TOP + 26 or p.y > MAP_BOT - 26 or p.x < 26 or p.x > 1150:
		return false
	if dist_to_path(p) < PATH_HALF + 30:
		return false
	for t in towers:
		if t.p.distance_to(p) < 64:
			return false
	return true


func _place(k: String, p: Vector2) -> void:
	if p.y > MAP_BOT:
		return
	var c: int = TW[k].cost
	if gold < c or not can_place(p):
		_float(p, "놓을 수 없어요" if gold >= c else "금화 부족", BAD)
		return
	gold -= c
	towers.append({"k": k, "p": p, "lv": 1, "cd": 0.3, "bub": 0.0, "spent": c})
	rings.append({"p": p, "r": 10.0, "max": 70.0, "t": 0.35, "c": MINE})
	if not Input.is_key_pressed(KEY_SHIFT):
		_pick_card(k)


func up_cost(t) -> int:
	return int(TW[t.k].cost * 0.8 * t.lv)


func _try_upgrade(p: Vector2) -> bool:
	for t in towers:
		if t.p.distance_to(p) < 36:
			if t.lv >= MAX_LV:
				_float(t.p, "최대 레벨", GOLD)
			elif gold >= up_cost(t):
				gold -= up_cost(t)
				t.spent += up_cost(t)
				t.lv += 1
				rings.append({"p": t.p, "r": 10.0, "max": 80.0, "t": 0.4, "c": GOLD})
				_float(t.p, "Lv%d" % t.lv, GOLD)
			else:
				_float(t.p, "금화 %d 필요" % up_cost(t), BAD)
			return true
	return false


# ── 진행 ──
func _process(delta: float) -> void:
	for _i in range(fast):
		_tick(minf(delta, 0.05) * speed_x if fast == 1 else 0.05)
	_update_hud()
	queue_redraw()


func _tick(dt: float) -> void:
	if state == "play":
		t_play += dt
		if autoplay:
			_auto(dt)
		_step_waves(dt)
		_step_hero(dt)
		_step_enemies(dt)
		_step_towers(dt)
		_step_shots(dt)
		_step_coins(dt)
	_step_fx(dt)


func _step_waves(dt: float) -> void:
	if spawn_left == 0 and enemies.is_empty():
		if wave >= WAVES and wave > 0:
			_over(true)
			return
		wave_gap -= dt
		if wave_gap <= 0.0:
			wave += 1
			spawn_left = 6 + wave * 2
			spawn_t = 0.0
			boss_pending = BOSSES.has(wave)
			wave_gap = 3.0
		return
	if spawn_left > 0:
		spawn_t -= dt
		if spawn_t <= 0.0:
			spawn_t = 0.55 if wave % 3 != 0 else 0.4
			_spawn_minion()
			spawn_left -= 1
			if spawn_left == 0 and boss_pending:
				_spawn_boss(wave)
				boss_pending = false


func _spawn_minion() -> void:
	var hp := 28.0 * pow(1.25, wave - 1)
	var sp := 62.0 + wave * 1.2
	var kind := "m"
	var r := 12.0
	var roll := rng.randf()
	if wave >= 3 and roll < 0.2:
		kind = "f"; hp *= 0.6; sp *= 1.6; r = 10.0
	elif wave >= 6 and roll < 0.35:
		kind = "t"; hp *= 2.6; sp *= 0.7; r = 17.0
	enemies.append({"id": next_eid, "d": 0.0, "hp": hp, "mhp": hp, "sp": sp, "r": r, "k": kind,
		"slow": 0.0, "stun": 0.0, "vul": 0.0, "card": 0, "boss": "", "gold": 3 + wave / 5, "p": path_pos(0.0)})
	next_eid += 1


func _spawn_boss(w: int) -> void:
	var b: Dictionary = BOSSES[w]
	enemies.append({"id": next_eid, "d": 0.0, "hp": b.hp, "mhp": b.hp, "sp": b.sp, "r": 40.0, "k": "b",
		"slow": 0.0, "stun": 0.0, "vul": 0.0, "card": 0, "boss": b.img, "gold": 60 + w * 4, "p": path_pos(0.0)})
	next_eid += 1
	gap_lbl.text = b.nm
	_say_at(Vector2(110, pts[0].y - 40), b.ln[rng.randi() % b.ln.size()], true)


func _step_hero(dt: float) -> void:
	var v := Vector2.ZERO
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): v.x -= 1
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): v.x += 1
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): v.y -= 1
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): v.y += 1
	if v == Vector2.ZERO:
		v = joy_v
	elif v.length() > 1.0:
		v = v.normalized()
	if autoplay and hero.has("av"):
		v = hero.av
	var p: Vector2 = hero.p + v * 240.0 * dt
	hero.p = Vector2(clamp(p.x, 24, W - 24), clamp(p.y, MAP_TOP + 24, MAP_BOT - 24))
	if v.x != 0:
		hero.face = sign(v.x)
	hero.cd -= dt
	if hero.cd <= 0.0:
		var tg = _nearest(hero.p, 270.0)
		if tg != null:
			hero.cd = 0.55
			var base: Vector2 = (tg.p - hero.p).normalized()
			for a in [-0.22, 0.0, 0.22]:
				shots.append({"k": "feather", "p": hero.p, "v": base.rotated(a) * 620.0, "dmg": 9.0 + wave * 0.9, "life": 0.6})


func _nearest(p: Vector2, r: float):
	var best = null
	var bd := r
	for e in enemies:
		var d: float = e.p.distance_to(p)
		if d <= bd:
			bd = d
			best = e
	return best


func _step_enemies(dt: float) -> void:
	for e in enemies:
		e.stun -= dt
		e.slow -= dt
		e.vul -= dt
		if e.stun > 0.0:
			continue
		var m := 0.55 if e.slow > 0.0 else 1.0
		e.d += e.sp * m * dt
		e.p = path_pos(e.d)
	var keep: Array = []
	for e in enemies:
		if e.hp <= 0.0:
			_kill(e)
		elif e.d >= path_len:
			lives -= 5 if e.k == "b" else 1
			rings.append({"p": pts[pts.size() - 1], "r": 20.0, "max": 120.0, "t": 0.5, "c": BAD})
			for t in towers:
				if t.k == "mms" and rng.randf() < 0.5:
					_bubble(t, TW.mms.ln)
		else:
			keep.append(e)
	enemies = keep
	if lives <= 0:
		lives = 0
		_over(false)


func _kill(e) -> void:
	kills += 1
	var n := 3 if e.k == "b" else 1
	for i in range(n):
		var off := Vector2(rng.randf_range(-24, 24), rng.randf_range(-24, 24)) if n > 1 else Vector2.ZERO
		coins.append({"p": e.p + off, "v": int(e.gold / n), "t": 10.0})
	rings.append({"p": e.p, "r": 6.0, "max": e.r * 2.2, "t": 0.25, "c": Color(1, 0.6, 0.6)})
	if e.k == "b":
		gap_lbl.text = ""


func hurt(e, dmg: float) -> void:
	if e.vul > 0.0:
		dmg *= 1.2
	e.hp -= dmg


func _step_towers(dt: float) -> void:
	for t in towers:
		t.bub -= dt
		var df: Dictionary = TW[t.k]
		var spd := 1.0
		for o in towers:
			if o.k == "amd" and o != t and not o.get("top", false) and o.p.distance_to(t.p) <= TW.amd.aura:
				spd = 1.25
		if t.k == "amd":
			t["sw"] = t.get("sw", df.swap) - dt
			if t.sw <= 0.0:
				t.sw = df.swap
				t["top"] = not t.get("top", false)
				rings.append({"p": t.p, "r": 10.0, "max": 60.0, "t": 0.4, "c": BAD if t.top else MINE})
				if t.top:
					t.bub = 0.0
					_bubble(t, df.ln)
		t.cd -= dt * spd
		if t.cd > 0.0:
			continue
		var r: float = df.rng * (1.0 + 0.1 * (t.lv - 1))
		var mul: float = pow(1.5, t.lv - 1)
		match t.k:
			"ildj":
				var tg = _pick_target(t.p, r, "first")
				if tg == null: continue
				shots.append({"k": "card", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": df.dmg * mul, "red": tg.card >= 1, "sp": 520.0, "from": t})
				t.cd = df.cd
			"jjg":
				var tg = _pick_target(t.p, r, "strong")
				if tg == null: continue
				var crit: bool = rng.randf() < df.crit
				shots.append({"k": "bullet", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": df.dmg * mul * (2.2 if crit else 1.0), "crit": crit, "sp": 1300.0})
				if crit: _bubble(t, df.ln)
				t.cd = df.cd
			"mms":
				var tg = _pick_target(t.p, r, "first")
				if tg == null: continue
				var desp := 1.0 + 1.5 * (1.0 - float(lives) / LIVES)
				shots.append({"k": "bomb", "p": t.p, "o": t.p, "tid": tg.id, "tp": tg.p, "dmg": df.dmg * mul * desp, "aoe": df.aoe, "sp": 380.0, "big": desp})
				t.cd = df.cd
			"ddmj":
				var hit := false
				for e in enemies:
					if e.p.distance_to(t.p) <= r:
						hurt(e, df.dmg * mul)
						if e.k != "b":
							e.d = max(0.0, e.d - df.knock)
						else:
							e.d = max(0.0, e.d - df.knock * 0.25)
						hit = true
				if not hit: continue
				rings.append({"p": t.p, "r": 20.0, "max": r, "t": 0.35, "c": MINE})
				_bubble(t, df.ln)
				t.cd = df.cd
			"kyo":
				var tg = _pick_target(t.p, r, "first")
				if tg == null: continue
				shots.append({"k": "burger", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": df.dmg * mul, "left": df.bounce + (t.lv - 1), "sp": 560.0, "hit": []})
				_bubble(t, df.ln)
				t.cd = df.cd
			"amd" when t.get("top", false):
				var hit := false
				for e in enemies:
					if e.p.distance_to(t.p) <= 130.0:
						hurt(e, df.top_dmg * mul)
						e.d = max(0.0, e.d - (df.knock if e.k != "b" else df.knock * 0.25))
						hit = true
				if not hit: continue
				rings.append({"p": t.p, "r": 20.0, "max": 130.0, "t": 0.35, "c": BAD})
				t.cd = 2.0
			"bbb":
				var tg = _pick_target(t.p, r, "first")
				if tg == null: continue
				var near := 0
				for o in towers:
					if o != t and o.p.distance_to(t.p) <= df.alone:
						near += 1
				var m2: float = 1.0 + 0.3 * max(0, 3 - near)
				shots.append({"k": "bullet", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": df.dmg * mul * m2, "crit": near == 0, "sp": 900.0})
				if near == 0: _bubble(t, df.ln)
				t.cd = df.cd
			"bgb":
				var tg = _pick_target(t.p, r, "first")
				if tg == null: continue
				var roll := rng.randi() % 4
				var d2: float = df.dmg * mul
				if roll == 0:
					shots.append({"k": "heart", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": d2, "stun": 0.8, "sp": 420.0})
				elif roll == 1:
					shots.append({"k": "bomb", "p": t.p, "o": t.p, "tid": tg.id, "tp": tg.p, "dmg": d2 * 1.2, "aoe": 70.0, "sp": 380.0, "big": 1.0})
				elif roll == 2:
					shots.append({"k": "card", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": d2, "red": false, "sp": 520.0, "from": null})
				else:
					shots.append({"k": "burger", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": d2, "left": 2, "sp": 560.0, "hit": []})
				_bubble(t, df.ln)
				t.cd = df.cd
			"amd":
				var tg = _pick_target(t.p, r, "strong")
				if tg == null: continue
				shots.append({"k": "heart", "p": t.p, "tid": tg.id, "tp": tg.p, "dmg": df.dmg * mul, "stun": df.stun + 0.25 * (t.lv - 1), "sp": 420.0})
				t.cd = df.cd


func _pick_target(p: Vector2, r: float, mode: String):
	var best = null
	var bv := -1e9
	for e in enemies:
		if e.p.distance_to(p) > r:
			continue
		var v: float = e.d if mode == "first" else e.hp
		if v > bv:
			bv = v
			best = e
	return best


func _enemy(id: int):
	for e in enemies:
		if e.id == id:
			return e
	return null


func _step_shots(dt: float) -> void:
	var keep: Array = []
	for s in shots:
		if s.k == "feather":
			s.p += s.v * dt
			s.life -= dt
			var gone: bool = s.life <= 0.0
			for e in enemies:
				if e.p.distance_to(s.p) <= e.r + 6:
					hurt(e, s.dmg)
					gone = true
					break
			if not gone:
				keep.append(s)
			continue
		var tg = _enemy(s.tid)
		if tg != null:
			s.tp = tg.p
		var to: Vector2 = s.tp - s.p
		var step: float = s.sp * dt
		if to.length() > step:
			s.p += to.normalized() * step
			keep.append(s)
			continue
		s.p = s.tp
		match s.k:
			"card":
				if tg != null:
					if s.red and tg.card >= 1:
						if tg.k == "b":
							hurt(tg, tg.mhp * 0.08)
						else:
							tg.hp = 0.0
						_bubble(s.from, TW.ildj.ln2)
						_float(tg.p, "퇴장", BAD)
					else:
						hurt(tg, s.dmg)
						tg.card += 1
						tg.slow = 2.0
						tg.vul = 4.0
						_bubble(s.from, TW.ildj.ln)
			"bullet":
				if tg != null:
					hurt(tg, s.dmg)
					if s.crit:
						_float(tg.p, "%d" % int(s.dmg), GOLD)
			"bomb":
				var ar: float = s.aoe * (0.8 + 0.2 * s.big)
				for e in enemies:
					if e.p.distance_to(s.p) <= ar:
						hurt(e, s.dmg)
				rings.append({"p": s.p, "r": 10.0, "max": ar, "t": 0.3, "c": Color(1, 0.55, 0.2)})
			"burger":
				if tg != null:
					hurt(tg, s.dmg)
					s.hit.append(tg.id)
					if s.left > 0:
						var nx = null
						var nd := 140.0
						for e in enemies:
							if s.hit.has(e.id) or e.hp <= 0.0:
								continue
							var dd: float = e.p.distance_to(s.p)
							if dd < nd:
								nd = dd
								nx = e
						if nx != null:
							s.tid = nx.id
							s.tp = nx.p
							s.left -= 1
							keep.append(s)
			"heart":
				if tg != null:
					hurt(tg, s.dmg)
					tg.stun = max(tg.stun, s.stun * (0.35 if tg.k == "b" else 1.0))
	shots = keep


func _step_coins(dt: float) -> void:
	var keep: Array = []
	for c in coins:
		c.t -= dt
		var d: float = c.p.distance_to(hero.p)
		if d < 120.0:
			c.p = c.p.move_toward(hero.p, 420.0 * dt)
		if d < 26.0:
			gold += c.v
			_float(hero.p + Vector2(0, -40), "+%d" % c.v, GOLD)
			continue
		if c.t > 0.0:
			keep.append(c)
	coins = keep


func _step_fx(dt: float) -> void:
	var k2: Array = []
	for r in rings:
		r.t -= dt
		r.r = lerp(r.r, r.max, 0.25)
		if r.t > 0: k2.append(r)
	rings = k2
	var k3: Array = []
	for f in floats:
		f.t -= dt
		f.p.y -= 30 * dt
		if f.t > 0: k3.append(f)
	floats = k3
	var k4: Array = []
	for b in bubbles:
		b.t -= dt
		if b.t > 0: k4.append(b)
	bubbles = k4


func _float(p: Vector2, s: String, c: Color) -> void:
	floats.append({"p": p, "s": s, "c": c, "t": 0.9})


func _bubble(t, s: String) -> void:
	if t == null or t.bub > 0.0 or bubbles.size() >= BUBBLE_MAX:
		return
	t.bub = BUBBLE_CD
	_say_at(t.p + Vector2(0, -50), s, false)


func _say_at(p: Vector2, s: String, boss: bool) -> void:
	bubbles.append({"p": p, "s": s, "t": 2.4 if not boss else 3.2, "boss": boss})


func _update_hud() -> void:
	hud.text = "웨이브 %d / %d     기지 %d     금화 %d     오늘 최고 %s" % [max(wave, 0), WAVES, lives, gold, _wave_txt(best_today)]
	if state == "play" and spawn_left == 0 and enemies.is_empty() and wave < WAVES:
		gap_lbl.text = "다음 웨이브 %d   (Space)" % int(ceil(wave_gap))
	elif state == "play" and gap_lbl.text.begins_with("다음"):
		gap_lbl.text = ""
	for k in cards:
		cards[k].modulate = Color(1, 1, 1, 1) if gold >= TW[k].cost else Color(1, 1, 1, 0.45)


# ── 그리기 ──
func _draw() -> void:
	draw_rect(Rect2(0, 0, W, H), Color("#2f5a2a"))
	# 잔디 결
	var gr := RandomNumberGenerator.new()
	gr.seed = 7
	for i in range(160):
		var p := Vector2(gr.randf() * W, MAP_TOP + gr.randf() * (MAP_BOT - MAP_TOP))
		draw_circle(p, gr.randf_range(8, 26), Color(0.25, 0.45, 0.22, 0.35))
	# 길
	for i in range(pts.size() - 1):
		draw_line(pts[i], pts[i + 1], Color("#6b5636"), PATH_HALF * 2 + 8)
	for p in pts:
		draw_circle(p, PATH_HALF + 4, Color("#6b5636"))
	for i in range(pts.size() - 1):
		draw_line(pts[i], pts[i + 1], Color("#8b7552"), PATH_HALF * 2)
	for p in pts:
		draw_circle(p, PATH_HALF, Color("#8b7552"))
	# 기지
	var nx := pts[pts.size() - 1]
	draw_rect(Rect2(nx + Vector2(-10, -50), Vector2(80, 100)), Color("#2a6fd6"))
	draw_rect(Rect2(nx + Vector2(-10, -50), Vector2(80, 100)), Color.WHITE, false, 4)
	# 타워 사거리(고른 카드·마우스)
	if sel != "" and state == "play" and hover.y < MAP_BOT:
		var ok: bool = can_place(hover) and gold >= TW[sel].cost
		var c := MINE if ok else BAD
		draw_circle(hover, TW[sel].rng, Color(c.r, c.g, c.b, 0.10))
		draw_arc(hover, TW[sel].rng, 0, TAU, 64, Color(c.r, c.g, c.b, 0.7), 2)
		draw_texture_rect(tex[sel], Rect2(hover - Vector2(36, 40), Vector2(72, 72)), false, Color(1, 1, 1, 0.6))
	# 동전
	for c in coins:
		if c.t > 2.5 or int(c.t * 8) % 2 == 0:
			draw_circle(c.p, 8, GOLD)
			draw_arc(c.p, 8, 0, TAU, 16, Color("#8a6d00"), 2)
	# 적
	for e in enemies:
		if e.k == "b":
			draw_circle(e.p, e.r + 4, Color(0.6, 0.05, 0.1, 0.6))
			draw_texture_rect(tex[e.boss], Rect2(e.p - Vector2(e.r, e.r) * 1.3, Vector2(e.r, e.r) * 2.6), false)
		else:
			var col := BAD
			if e.k == "f": col = Color("#ff7a3d")
			elif e.k == "t": col = Color("#9b1d33")
			draw_circle(e.p, e.r + 3, Color("#5c0d1a"))
			draw_circle(e.p, e.r, col)
		if e.card >= 1:
			draw_rect(Rect2(e.p + Vector2(e.r - 4, -e.r - 10), Vector2(10, 14)), Color("#ffd400"))
		if e.stun > 0.0:
			draw_arc(e.p, e.r + 7, 0, TAU, 20, Color(0.6, 0.8, 1), 3)
		if e.hp < e.mhp:
			var w: float = max(e.r * 2, 26)
			draw_rect(Rect2(e.p + Vector2(-w / 2, -e.r - 9), Vector2(w, 4)), Color(0, 0, 0, 0.6))
			draw_rect(Rect2(e.p + Vector2(-w / 2, -e.r - 9), Vector2(w * clamp(e.hp / e.mhp, 0, 1), 4)), Color("#7dff7a"))
	# 타워
	for t in towers:
		var rr := 37.0
		draw_circle(t.p + Vector2(0, 4), rr, Color("#2d5c8f"))
		draw_circle(t.p, rr, Color("#e8e2cf"))
		draw_arc(t.p, rr, 0, TAU, 40, MINE, 4)
		draw_texture_rect(tex[t.k], Rect2(t.p - Vector2(34, 36), Vector2(68, 68)), false)
		for i in range(t.lv):
			draw_circle(t.p + Vector2(-12 + i * 12, rr - 2), 5, GOLD)
		if t.k == "amd":
			var top: bool = t.get("top", false)
			var tag := "TOP" if top else "SUP"
			draw_string_outline(font, t.p + Vector2(-30, -rr + 2), tag, HORIZONTAL_ALIGNMENT_CENTER, 60, 14, 4, Color.BLACK)
			draw_string(font, t.p + Vector2(-30, -rr + 2), tag, HORIZONTAL_ALIGNMENT_CENTER, 60, 14, BAD if top else MINE)
		if hover.distance_to(t.p) < 36 and sel == "":
			var r: float = TW[t.k].rng * (1.0 + 0.1 * (t.lv - 1))
			draw_arc(t.p, r, 0, TAU, 64, Color(MINE.r, MINE.g, MINE.b, 0.6), 2)
			var tx := "최대" if t.lv >= MAX_LV else "강화 %d" % up_cost(t)
			draw_string(font, t.p + Vector2(-40, -46), tx, HORIZONTAL_ALIGNMENT_CENTER, 80, 16, GOLD)
	# 영웅
	var hp: Vector2 = hero.p
	draw_circle(hp, 46, Color(1, 0.88, 0.48, 0.25))
	draw_arc(hp, 40, 0, TAU, 40, Color("#ffe07a"), 4)
	var hr := Rect2(hp - Vector2(36, 42), Vector2(72, 80))
	if hero.face < 0:
		draw_set_transform(hp, 0, Vector2(-1, 1))
		draw_texture_rect(tex["hero_brj"], Rect2(Vector2(-36, -42), Vector2(72, 80)), false)
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	else:
		draw_texture_rect(tex["hero_brj"], hr, false)
	# 투사체
	for s in shots:
		match s.k:
			"feather":
				draw_line(s.p, s.p - s.v.normalized() * 14, Color("#fff6c9"), 4)
			"card":
				var c := BAD if s.red else Color("#ffd400")
				draw_set_transform(s.p, t_play * 12.0, Vector2.ONE)
				draw_rect(Rect2(Vector2(-8, -11), Vector2(16, 22)), c)
				draw_rect(Rect2(Vector2(-8, -11), Vector2(16, 22)), Color(0, 0, 0, 0.5), false, 2)
				draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
			"bullet":
				draw_circle(s.p, 5 if s.crit else 3, GOLD if s.crit else Color.WHITE)
			"bomb":
				var full: float = max(s.o.distance_to(s.tp), 1.0)
				var k: float = clamp(1.0 - s.p.distance_to(s.tp) / full, 0, 1)
				var lift := sin(k * PI) * 60.0
				draw_circle(s.p + Vector2(0, -lift), 9 + 3 * (s.big - 1), Color("#333333"))
				draw_circle(s.p + Vector2(4, -lift - 6), 3, Color("#ff9d2e"))
			"burger":
				draw_circle(s.p, 10, Color("#c9852f"))
				draw_rect(Rect2(s.p + Vector2(-10, -1), Vector2(20, 3)), Color("#5a2e12"))
			"heart":
				draw_circle(s.p + Vector2(-5, -2), 6, Color("#ff6fa8"))
				draw_circle(s.p + Vector2(5, -2), 6, Color("#ff6fa8"))
				draw_colored_polygon(PackedVector2Array([s.p + Vector2(-11, 0), s.p + Vector2(11, 0), s.p + Vector2(0, 12)]), Color("#ff6fa8"))
	# 효과
	for r in rings:
		draw_arc(r.p, r.r, 0, TAU, 40, Color(r.c.r, r.c.g, r.c.b, clamp(r.t * 3, 0, 1)), 4)
	for f in floats:
		draw_string_outline(font, f.p + Vector2(-60, 0), f.s, HORIZONTAL_ALIGNMENT_CENTER, 120, 18, 5, Color.BLACK)
		draw_string(font, f.p + Vector2(-60, 0), f.s, HORIZONTAL_ALIGNMENT_CENTER, 120, 18, f.c)
	# 말풍선
	for b in bubbles:
		var fs := 18 if not b.boss else 22
		var sz := font.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var bw := sz.x + 28
		var bx: float = clamp(b.p.x - 30, 8, W - bw - 8)
		var by: float = max(b.p.y - 40, MAP_TOP + 4)
		var box := Rect2(bx, by, bw, sz.y + 16)
		var bg := Color.WHITE if not b.boss else Color("#ffe1e4")
		var a: float = clamp(b.t * 4, 0, 1)
		bg.a = a
		draw_colored_polygon(PackedVector2Array([Vector2(b.p.x - 6, by + box.size.y - 1), Vector2(b.p.x + 10, by + box.size.y - 1), Vector2(b.p.x, by + box.size.y + 12)]), bg)
		var sb := StyleBoxFlat.new()
		sb.bg_color = bg
		sb.set_corner_radius_all(14)
		draw_style_box(sb, box)
		draw_string(font, Vector2(bx + 14, by + 8 + sz.y * 0.78), b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.13, 0.13, 0.13, a))
	# 폰 조이스틱
	if joy_id >= 0:
		draw_circle(joy_o, 70, Color(1, 1, 1, 0.12))
		draw_circle(joy_o + joy_v * 70.0, 26, Color(1, 1, 1, 0.4))


# ── 시험용 자동 플레이(사람 플레이에는 안 쓰임) ──
var _auto_t := 0.0
func _auto(dt: float) -> void:
	_auto_t -= dt
	# 가장 가까운 동전으로, 없으면 길 가운데 쪽으로
	var goal := Vector2(640, 330)
	var bd := 1e9
	for c in coins:
		var d: float = c.p.distance_to(hero.p)
		if d < bd:
			bd = d
			goal = c.p
	var v: Vector2 = goal - hero.p
	hero.av = v.normalized() if v.length() > 10 and not lazy else Vector2.ZERO
	if _auto_t > 0:
		return
	_auto_t = 1.0
	var k: String = TW_ORDER[rng.randi() % TW_ORDER.size()]
	if gold >= TW[k].cost:
		for i in range(40):
			var d := rng.randf_range(0, path_len * 0.85)
			var p := path_pos(d) + Vector2(rng.randf_range(-110, 110), rng.randf_range(-110, 110))
			if can_place(p):
				gold -= TW[k].cost
				towers.append({"k": k, "p": p, "lv": 1, "cd": 0.3, "bub": 0.0, "spent": TW[k].cost})
				return
	for t in towers:
		if t.lv < MAX_LV and gold >= up_cost(t) + 150:
			gold -= up_cost(t)
			t.lv += 1
			return
