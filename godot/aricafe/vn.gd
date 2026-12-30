# 비주얼 노벨 — 원본 VN 엔진(스탠딩 2칸·표정·타자기·자동·스킵·로그·선택지)을 옮겼다.
# play(scene, on_end, on_choice) 로 띄우고, 끝나면 on_end 를 부른다.
extends Control

signal finished

const INK := Color("#3B2A20")
const SUB := Color("#7A6456")
const ACC := Color("#E0795A")

var main            # main.gd (글꼴·소리·그림 불러오기)
var NAME := {}
var ART := {}
var NOVEL_AV := {}

var bg: TextureRect
var bg2: TextureRect
var chars: Control
var slot := {}
var plate: PanelContainer
var plate_av: TextureRect
var plate_name: Label
var box: PanelContainer
var text: Label
var chap: Label
var next_mark: Control
var choice_box: VBoxContainer
var tools: HBoxContainer
var log_panel: PanelContainer
var log_list: VBoxContainer
var btn_auto: Button
var btn_skip: Button

var scene: Dictionary = {}
var lines: Array = []
var idx := -1
var typing := false
var full := ""
var shown := 0.0
var type_speed := 50.0
var auto := false
var skip := false
var wait_t := 0.0
var choice_on := false
var on_end: Callable
var on_choice: Callable
var seen: Array = []
var cur_bg := ""
var is_open := false
var shake := 0.0

func setup(m, who: Array) -> void:
	main = m
	NAME = {"ari": "아리", "cat": "맛장유", "ugeoji": "듀우쿠키", "jelly": "대한제일젤리", "parrot": "탑위치생각해요", "sinrin": "마왕 신림"}
	for w in who:
		NAME[w.id] = w.n
	NAME["sinrin"] = "마왕 신림"
	var ari_dir := "res://assets/img/"
	ART = {
		"ari": {"smile": ari_dir + "vn_ari.webp", "laugh": ari_dir + "vn_ari_laugh.webp", "panic": ari_dir + "vn_ari_panic.webp",
			"sad": ari_dir + "vn_ari_sad.webp", "neutral": ari_dir + "vn_ari_neutral.webp"},
		"cat": {"idle": ari_dir + "vn_cat.webp", "cheer": ari_dir + "vn_cat_cheer.webp", "flat": ari_dir + "vn_cat_flat.webp", "sad": ari_dir + "vn_cat_flat.webp"},
	}
	for b in ["ugeoji", "jelly", "parrot", "sinrin"]:
		ART[b] = {"neutral": ari_dir + "vn_%s.webp" % b}
	for id in ["ugeoji", "jelly", "parrot", "sinrin", "yumi", "seungwoo", "myeongtae", "ttokku", "hallabong", "ongaeng", "yeri", "gaeul", "hungry", "usjeul"]:
		NOVEL_AV[id] = "res://assets/novel/av_%s.webp" % id
	# 이름표 얼굴도 스탠딩과 같은 새 그림으로(예전 생존게임 그림 X)
	for b in ["ugeoji", "jelly", "parrot", "sinrin"]:
		NOVEL_AV[b] = ari_dir + "av_%s.webp" % b
	# 신규 손님(프싱·Hee) — 확정 일러스트. 대사가 생기면 다른 손님과 같은 기준으로 스탠딩이 뜬다
	for b in ["psing", "hee"]:
		ART[b] = {"neutral": "res://assets/av/vn_%s.webp" % b}
		NOVEL_AV[b] = "res://assets/av/av_%s.png" % b
	_build()
	visible = false

func _build() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var black := ColorRect.new()
	black.color = Color(0.1, 0.07, 0.06)
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(black)
	for i in 2:
		var t := TextureRect.new()
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		t.set_anchors_preset(Control.PRESET_FULL_RECT)
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(t)
		if i == 0:
			bg = t
		else:
			bg2 = t
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.12)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	chars = Control.new()
	chars.set_anchors_preset(Control.PRESET_FULL_RECT)
	chars.offset_bottom = -300
	chars.offset_top = 90
	chars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(chars)
	for k in ["left", "right"]:
		var t := TextureRect.new()
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		t.visible = false
		chars.add_child(t)
		slot[k] = {"img": t, "key": "", "expr": "", "on": false, "enter": 0.0, "talk": 0.0}
	chars.resized.connect(_layout_chars)

	chap = main._lbl("", 22, Color.WHITE)
	chap.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
	chap.add_theme_constant_override("outline_size", 8)
	chap.position = Vector2(24, 26)
	add_child(chap)

	tools = HBoxContainer.new()
	tools.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tools.offset_left = -330
	tools.offset_right = -18
	tools.offset_top = 18
	tools.alignment = BoxContainer.ALIGNMENT_END
	tools.add_theme_constant_override("separation", 8)
	add_child(tools)
	btn_auto = _tool("자동", _toggle_auto)
	btn_skip = _tool("스킵", _toggle_skip)
	_tool("로그", _open_log)

	box = PanelContainer.new()
	var sb: StyleBoxFlat = main._box(Color(1, 0.98, 0.95, 0.96), 30, Color.WHITE, 4)
	sb.content_margin_left = 30
	sb.content_margin_right = 30
	sb.content_margin_top = 34
	sb.content_margin_bottom = 26
	sb.shadow_color = Color(0, 0, 0, 0.25)
	sb.shadow_size = 14
	box.add_theme_stylebox_override("panel", sb)
	box.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	box.offset_left = 18
	box.offset_right = -18
	box.offset_top = -290
	box.offset_bottom = -22
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(box)
	text = main._lbl("", 30, INK, false)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	box.add_child(text)

	plate = PanelContainer.new()
	plate.add_theme_stylebox_override("panel", main._box(ACC, 20))
	plate.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	plate.offset_left = 40
	plate.offset_top = -318
	plate.offset_bottom = -264
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(plate)
	var ph := HBoxContainer.new()
	ph.add_theme_constant_override("separation", 8)
	plate.add_child(ph)
	plate_av = main._img("", 38, 38)
	ph.add_child(plate_av)
	plate_name = main._lbl("", 26, Color.WHITE)
	ph.add_child(plate_name)

	next_mark = Control.new()
	next_mark.size = Vector2(30, 30)
	next_mark.custom_minimum_size = Vector2(30, 30)
	next_mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	next_mark.draw.connect(func():
		next_mark.draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(26, 0), Vector2(13, 16)]), ACC))
	add_child(next_mark)

	choice_box = VBoxContainer.new()
	choice_box.set_anchors_preset(Control.PRESET_CENTER)
	choice_box.offset_left = -310
	choice_box.offset_right = 310
	choice_box.offset_top = -260
	choice_box.offset_bottom = 120
	choice_box.alignment = BoxContainer.ALIGNMENT_CENTER
	choice_box.add_theme_constant_override("separation", 16)
	choice_box.visible = false
	choice_box.z_index = 10  # 말하는 캐릭터(z 1)보다 위 — 선택지가 일러스트에 가려지던 문제
	add_child(choice_box)

	log_panel = PanelContainer.new()
	log_panel.add_theme_stylebox_override("panel", main._box(Color(0.12, 0.09, 0.07, 0.94), 0))
	log_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	log_panel.visible = false
	add_child(log_panel)
	var lv := VBoxContainer.new()
	log_panel.add_child(lv)
	var lclose: Button = main._btn("닫기", 26, ACC)
	lclose.size_flags_horizontal = Control.SIZE_SHRINK_END
	lclose.pressed.connect(func(): log_panel.visible = false)
	lv.add_child(lclose)
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	lv.add_child(sc)
	log_list = VBoxContainer.new()
	log_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	log_list.add_theme_constant_override("separation", 10)
	sc.add_child(log_list)

func _tool(t: String, f: Callable) -> Button:
	var b: Button = main._btn(t, 22, Color(1, 1, 1, 0.85), INK)
	b.custom_minimum_size = Vector2(92, 52)
	b.pressed.connect(func(): main.snd.play("tap"); f.call())
	tools.add_child(b)
	return b

func _sync_tools() -> void:
	btn_auto.text = "자동 ON" if auto else "자동"
	btn_skip.text = "스킵 ON" if skip else "스킵"
	btn_auto.modulate = Color(1, 0.75, 0.6) if auto else Color.WHITE
	btn_skip.modulate = Color(1, 0.75, 0.6) if skip else Color.WHITE

func _toggle_auto() -> void:
	auto = not auto
	if auto:
		skip = false
	_sync_tools()
	if auto and not typing:
		_finish_typing()

func _toggle_skip() -> void:
	skip = not skip
	if skip:
		auto = false
	_sync_tools()
	if skip:
		next()

func _open_log() -> void:
	for c in log_list.get_children():
		c.queue_free()
	for s in seen:
		var l: Label = main._lbl(("%s  %s" % [s.who, s.t]) if s.who != "" else s.t, 24, Color.WHITE if s.who != "" else Color(1, 1, 1, 0.6), s.who != "")
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		log_list.add_child(l)
	log_panel.visible = true

# ── 진행 ──
func play(sc: Dictionary, end_cb: Callable = Callable(), choice_cb: Callable = Callable()) -> void:
	scene = sc
	lines = (sc.get("lines", []) as Array).duplicate()
	idx = -1
	on_end = end_cb
	on_choice = choice_cb
	choice_on = false
	auto = false
	skip = false
	_sync_tools()
	chap.text = sc.get("chap", "")
	for k in slot:
		slot[k].key = ""
		slot[k].img.visible = false
	cur_bg = ""
	_set_bg(sc.get("bg", "bg_vn_morning"), true)
	choice_box.visible = false
	log_panel.visible = false
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	visible = true
	is_open = true
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, 0.25)
	main.snd.play("page")
	next()

func _set_bg(id: String, instant := false) -> void:
	if id == "" or id == cur_bg:
		return
	cur_bg = id
	var t: Texture2D = main.tex("res://assets/img/%s.webp" % id)
	if instant or bg.texture == null:
		bg.texture = t
		bg2.modulate.a = 0.0
		return
	bg2.texture = t
	bg2.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(bg2, "modulate:a", 1.0, 0.45)
	tw.tween_callback(func(): bg.texture = t; bg2.modulate.a = 0.0)

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		next()

func key_next() -> void:
	if is_open and not log_panel.visible:
		next()

func next(silent := false) -> void:
	if not is_open:
		return
	if not silent and choice_on:
		return
	if not silent and typing:
		_complete()
		return
	wait_t = 0.0
	idx += 1
	if idx >= lines.size():
		_end()
		return
	_render(idx)

func _render(i: int) -> void:
	var L: Array = lines[i]
	var who: String = L[0]
	if who == "bg":
		_set_bg(L[1])
		next(true)
		return
	if who == "choice":
		_render_choice(L[1])
		return
	if who == "fx":
		if L[1] == "shake":
			shake = 1.0
		elif L[1] == "flash":
			var f := ColorRect.new()
			f.color = Color.WHITE
			f.set_anchors_preset(Control.PRESET_FULL_RECT)
			f.mouse_filter = Control.MOUSE_FILTER_IGNORE
			add_child(f)
			var tw := create_tween()
			tw.tween_property(f, "modulate:a", 0.0, 0.25)
			tw.tween_callback(f.queue_free)
		next(true)
		return
	var line_text: String = L[1] if L.size() > 1 else ""
	var expr: String = L[2] if L.size() > 2 and L[2] != null else "smile"
	var vo: String = L[3] if L.size() > 3 and L[3] != null else ""
	var narr := who == "narr"
	if narr:
		plate.visible = false
		text.add_theme_color_override("font_color", SUB)
		_focus("")
	else:
		plate.visible = true
		text.add_theme_color_override("font_color", INK)
		plate_name.text = NAME.get(who, who)
		var avp: String = NOVEL_AV.get(who, "")
		plate_av.texture = main.tex(avp) if avp != "" else null
		plate_av.visible = avp != ""
		if who == "ari":
			_show("left", "ari", expr)
			_focus("left")
		elif who == "cat":
			_show("right", "cat", "idle" if expr == "neutral" or expr == "smile" else expr)
			_focus("right")
			if slot.left.key == "":
				_show("left", "ari", "smile")
		elif ART.has(who):
			_show("right", who, expr)
			_focus("right")
			if slot.left.key == "":
				_show("left", "ari", "smile")
		else:
			_focus("left")
	_layout_chars()
	full = line_text
	shown = 0.0
	text.text = ""
	typing = true
	type_speed = 80.0 if full.length() > 70 else 50.0
	next_mark.visible = false
	if vo != "":
		main.snd.voice(vo.trim_prefix("vo_"))
	seen.append({"who": "" if narr else NAME.get(who, who), "t": line_text})
	if seen.size() > 200:
		seen.pop_front()
	if skip:
		_complete()

func _show(side: String, who: String, expr: String) -> void:
	var art: Dictionary = ART.get(who, {})
	var p: String = art.get(expr, art.get("neutral", art.get("smile", art.get("idle", ""))))
	if p == "":
		return
	var s: Dictionary = slot[side]
	var im: TextureRect = s.img
	if not im.visible:
		im.visible = true
		s.enter = 1.0
	im.texture = _crop_tex(p) if not (who in ["ari", "cat"]) else main.tex(p)
	var anm := ""
	if who == "ari":
		anm = "vn_ari" if expr == "smile" else "vn_ari_%s" % expr
	elif who == "cat":
		anm = "vn_cat" if expr == "idle" else "vn_cat_%s" % ("flat" if expr == "sad" else expr)
	elif who in ["ugeoji", "jelly", "parrot", "sinrin"]:
		anm = "vn_%s" % who
	if anm != "" and main.set_anim(im, anm, Rect2() if who in ["ari", "cat"] else Rect2(0, 0, 1, 0.6)):
		pass
	else:
		main.clear_anim(im)
	s.key = who
	s.expr = expr

# 아리처럼 허벅지에서 잘리는 구도 — 전신 스탠딩의 위쪽 60%만 쓴다
var crop_cache := {}
func _crop_tex(p: String) -> Texture2D:
	if crop_cache.has(p):
		return crop_cache[p]
	var t: Texture2D = main.tex(p)
	var at := AtlasTexture.new()
	at.atlas = t
	at.region = Rect2(0, 0, t.get_width(), t.get_height() * 0.6)
	crop_cache[p] = at
	return at

func _focus(side: String) -> void:
	for k in slot:
		slot[k].on = (k == side) or side == ""
		if k == side:
			slot[k].talk = 1.0

const STAND_H := 0.95
# 아리 그림은 더 가까이서 그린 구도(얼굴이 큼) — 남자 손님과 얼굴 크기가 비슷해지게 줄인다
const ARI_K := 0.86
func _layout_chars() -> void:
	var W := chars.size.x
	var H := chars.size.y
	if W <= 0:
		return
	var L: Dictionary = slot.left
	var R: Dictionary = slot.right
	var two: bool = L.key != "" and R.key != ""
	for k in ["left", "right"]:
		var s: Dictionary = slot[k]
		var im: TextureRect = s.img
		if s.key == "":
			continue
		var cat: bool = s.key == "cat"
		var h: float
		var w: float
		if cat:
			h = H * 0.45
			w = W * 0.4
		else:
			# 사람은 모두 같은 키(머리~허벅지 = 화면 높이의 STAND_H)로, 바닥선도 같게 — 그림 비율 따라 폭만 달라진다
			h = H * STAND_H * (ARI_K if s.key == "ari" else 1.0)
			var t: Texture2D = im.texture
			var asp: float = (float(t.get_width()) / float(t.get_height())) if t != null and t.get_height() > 0 else 0.5
			w = h * asp
		im.size = Vector2(w, h)
		var cx := W * 0.5
		if two:
			cx = W * (0.3 if k == "left" else 0.7)
		var x := cx - w * 0.5
		if cat and two:
			x = W * 0.02 if k == "left" else W * 0.98 - w
		im.position = Vector2(x, H - h)
		im.pivot_offset = Vector2(w * 0.5, h)

func _process(delta: float) -> void:
	if not is_open:
		return
	if typing:
		shown += delta * type_speed
		var n := mini(int(shown), full.length())
		text.text = full.substr(0, n)
		if n >= full.length():
			_finish_typing()
	elif (auto or skip) and not choice_on:
		wait_t -= delta
		if wait_t <= 0:
			next()
	for k in slot:
		var s: Dictionary = slot[k]
		var im: TextureRect = s.img
		if not im.visible:
			continue
		s.enter = maxf(0.0, s.enter - delta * 3.0)
		s.talk = maxf(0.0, s.talk - delta * 4.0)
		var dim := 1.0 if s.on else 0.62
		im.modulate = Color(dim, dim, dim, 1.0 - s.enter)
		im.z_index = 1 if s.on else 0
		var bob := sin(s.talk * PI) * 0.025
		im.scale = Vector2(1.0 + bob, 1.0 + bob)
		im.position.y = (chars.size.y - im.size.y) + s.enter * 40.0
	if shake > 0:
		shake = maxf(0.0, shake - delta * 2.5)
		position = Vector2(sin(Time.get_ticks_msec() * 0.08) * 14.0 * shake, 0)
	else:
		position = Vector2.ZERO
	next_mark.position = Vector2(size.x - 84, size.y - 76 + sin(Time.get_ticks_msec() * 0.006) * 4.0)

func _finish_typing() -> void:
	typing = false
	text.text = full
	next_mark.visible = true
	wait_t = 0.06 if skip else minf(2.6, 0.7 + full.length() * 0.026)

func _complete() -> void:
	if typing:
		_finish_typing()

func _render_choice(opts: Array) -> void:
	choice_on = true
	typing = false
	next_mark.visible = false
	for c in choice_box.get_children():
		c.queue_free()
	for i in opts.size():
		var o: Dictionary = opts[i]
		var b: Button = main._btn("", 26, ACC if i == 0 else Color.WHITE, Color.WHITE if i == 0 else INK)
		b.custom_minimum_size = Vector2(0, 120)
		var v := VBoxContainer.new()
		v.set_anchors_preset(Control.PRESET_FULL_RECT)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var t1: Label = main._lbl(o.label, 28, Color.WHITE if i == 0 else INK)
		t1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		t1.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(t1)
		if o.get("sub", "") != "":
			var t2: Label = main._lbl(o.sub, 21, Color(1, 1, 1, 0.85) if i == 0 else SUB, false)
			t2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			t2.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			v.add_child(t2)
		b.add_child(v)
		b.pressed.connect(_pick.bind(o.key))
		choice_box.add_child(b)
	choice_box.visible = true

func _pick(key: String, silent := false) -> void:
	if not choice_on:
		return
	var o: Dictionary = {}
	for c in lines[idx][1]:
		if c.key == key:
			o = c
	choice_on = false
	choice_box.visible = false
	if not silent:
		main.snd.play("pop")
	seen.append({"who": "", "t": "→ " + str(o.get("label", ""))})
	var bc = scene.get("byChoice")
	if bc is Dictionary and bc.has(key):
		var head := lines.slice(0, idx + 1)
		var tail := lines.slice(idx + 1)
		lines = head + (bc[key] as Array) + tail
	if on_choice.is_valid():
		on_choice.call(key)
	if not silent:
		next(true)

func choose_first() -> void:
	if choice_on:
		_pick(lines[idx][1][0].key)

func _end() -> void:
	is_open = false
	typing = false
	choice_on = false
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.2)
	tw.tween_callback(func():
		visible = false
		var cb := on_end
		on_end = Callable()
		finished.emit()
		if cb.is_valid():
			cb.call())
