# 두근두근! 아리의 카페 — 고닷 시범판 (1챕터 · B 시안: 머신 클로즈업)
# 규칙은 원본 aricafe.html 의 tapIng·beginExtract·stopExtract·gradeOf·serve·startShowdown·sdCupDone 을 그대로 옮겼다.
# 화면에는 설명 문장을 두지 않는다 — 그림·아이콘·짧은 꼬리표로만.
extends Control

const DATA := preload("res://data.gd")
const CupView := preload("res://cup_view.gd")
const SfxScript := preload("res://sfx.gd")
const HoldPad := preload("res://hold_pad.gd")

const INK := Color("#3B2A20")
const SUB := Color("#7A6456")
const CREAM := Color("#FFF8EE")
const MINT := Color("#5E9C78")
const ACC := Color("#E0795A")
const GOLD := Color("#C98F2E")
const BAD := Color("#D5534A")
const SPEC := 0.8   # 시범판은 연구·장비 성장이 없어서 스펙 충족률을 80% 로 고정(심사 배율 ×1.05)

var snd
var rng := RandomNumberGenerator.new()
var tex_cache := {}
var font_b: Font
var font_m: Font

# ── 진행 상태 ──
var gold := 0
var combo := 0
var best_combo := 0
var mental := 70
var fever_until := 0.0
var heat := 2
var D = null      # 하루 영업
var cur = null    # 만드는 잔
var SD = null     # 보스 심사
var screen := "title"
var busy_until := 0.0
var ari_reset_at := 0.0
var say_hide_at := 0.0

# ── 테스트용(사람 플레이에는 안 쓰임) ──
var autoplay := false
var shot_dir := ""
var shot_next := 0.0
var shot_n := 0
var ap_next := 0.0
var ap_aim := 0.0

# ── UI ──
var bg: TextureRect
var tint: ColorRect
var game: Control
var hud_day: HBoxContainer
var hud_sd: HBoxContainer
var p_clock: Label
var p_gold: Label
var p_combo: Label
var p_left: Label
var sd_time: Label
var sd_gauge: ProgressBar
var sd_gauge_lbl: Label
var sd_slots: Array = []
var ari_img: TextureRect
var ari_bubble: PanelContainer
var ari_say: Label
var guest_av: TextureRect
var guest_name: Label
var order_row: HBoxContainer
var cond_tag: Label
var pat_bar: ProgressBar
var queue_row: HBoxContainer
var machine: TextureRect
var cup_view
var metric: Label
var heat_btns: Array = []
var chip_btns: Array = []
var hold_btn
var fx: Control
var overlay: Control

func now() -> float:
	return Time.get_ticks_msec() / 1000.0

func tex(path: String) -> Texture2D:
	if not tex_cache.has(path):
		tex_cache[path] = load(path) if ResourceLoader.exists(path) else null
	return tex_cache[path]

func pick(a: Array):
	return a[rng.randi() % a.size()]

# ════════════════════════════════════════════════
func _ready() -> void:
	rng.randomize()
	# 버튼이 키보드 포커스를 잡으면 스페이스가 그 버튼을 계속 눌러 버린다 → 포커스를 아예 안 받게
	get_tree().node_added.connect(func(n: Node) -> void:
		if n is BaseButton:
			(n as BaseButton).focus_mode = Control.FOCUS_NONE)
	font_b = load("res://assets/font/Pretendard-Bold.subset.woff2")
	font_m = load("res://assets/font/Pretendard-Medium.subset.woff2")
	snd = SfxScript.new()
	add_child(snd)
	for a in OS.get_cmdline_user_args():
		if a == "--autoplay":
			autoplay = true
		elif a.begins_with("--shotdir="):
			shot_dir = a.substr(10)
		elif a == "--mute":
			snd.muted = true
	if OS.has_feature("web"):
		# 내 확인용: 로컬 주소(127.0.0.1)에서 ?autoplay 를 붙였을 때만 자동 플레이. 실제 사이트에선 동작하지 않는다
		var q = JavaScriptBridge.eval("location.hostname === '127.0.0.1' && location.search.indexOf('autoplay') >= 0 ? 1 : 0", true)
		if int(q) == 1:
			autoplay = true
			snd.muted = true
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_build()
	if not autoplay and _locked():
		_show_locked()
	else:
		_show_title()

func _locked() -> bool:
	if not OS.has_feature("web"):
		return false
	var js := "(function(){try{if(localStorage.getItem('sqadmin')==='1')return 1;var d=JSON.parse(localStorage.getItem('sgg_dc')||'null');if(d&&String(d.name||'').replace(/[\\s\\u00a0]/g,'')==='맛동산장인유미')return 1;}catch(e){}return 0;})()"
	var ok = JavaScriptBridge.eval(js, true)
	return int(ok) != 1

# ── 작은 부품 ──
func _box(c: Color, r := 18, border := Color(0, 0, 0, 0), bw := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(r)
	s.content_margin_left = 12
	s.content_margin_right = 12
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	if bw > 0:
		s.border_color = border
		s.set_border_width_all(bw)
	return s

func _lbl(t: String, sz := 26, c := INK, bold := true) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_override("font", font_b if bold else font_m)
	l.add_theme_font_size_override("font_size", sz)
	l.add_theme_color_override("font_color", c)
	return l

func _pill(text: String, icon := "") -> Label:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _box(Color(1, 0.98, 0.94, 0.92), 22))
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 6)
	p.add_child(h)
	if icon != "":
		h.add_child(_icon(icon))
	var l := _lbl(text, 26)
	h.add_child(l)
	hud_day.add_child(p)
	return l

func _icon(kind: String) -> Control:
	if kind == "cup":
		return _img("res://assets/img/ic_hot.webp", 30, 30)
	if kind == "flame":
		return _flame()
	var c := Control.new()
	c.custom_minimum_size = Vector2(26, 26)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(func():
		var o := Vector2(13, 13)
		if kind == "coin":
			c.draw_circle(o, 12, Color("#E2A93B"))
			c.draw_circle(o, 8, Color("#F6CD62"))
			c.draw_rect(Rect2(11, 7, 4, 12), Color("#E2A93B"))
		else:
			c.draw_circle(o, 12, INK)
			c.draw_circle(o, 9.5, Color.WHITE)
			c.draw_line(o, o + Vector2(0, -7), INK, 2.5)
			c.draw_line(o, o + Vector2(5, 2), INK, 2.5))
	return c

func _btn(t: String, sz := 30, bgc := MINT, fg := Color.WHITE) -> Button:
	var b := Button.new()
	b.text = t
	b.add_theme_font_override("font", font_b)
	b.add_theme_font_size_override("font_size", sz)
	for st in ["normal", "hover", "pressed", "focus", "disabled"]:
		var c := bgc
		if st == "hover":
			c = bgc.lightened(0.08)
		elif st == "pressed":
			c = bgc.darkened(0.12)
		elif st == "disabled":
			c = Color(bgc, 0.35)
		var sb := _box(c, 22)
		if st == "focus":
			sb = _box(Color(0, 0, 0, 0), 22)
		b.add_theme_stylebox_override(st, sb)
	for st in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		b.add_theme_color_override(st, fg)
	b.add_theme_color_override("font_disabled_color", Color(fg, 0.6))
	return b

func _img(path: String, w := 0, h := 0) -> TextureRect:
	var r := TextureRect.new()
	r.texture = tex(path)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	if w > 0:
		r.custom_minimum_size = Vector2(w, h)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r

# ════════════════════════════════════════════════
func _build() -> void:
	bg = TextureRect.new()
	bg.texture = tex("res://assets/img/bg_cafe.webp")
	bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bg.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	tint = ColorRect.new()
	tint.color = Color(1, 0.97, 0.92, 0.18)
	tint.set_anchors_preset(Control.PRESET_FULL_RECT)
	tint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(tint)

	var mc := MarginContainer.new()
	mc.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		mc.add_theme_constant_override("margin_" + side, 16)
	add_child(mc)
	game = mc
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	mc.add_child(col)

	# 1) HUD
	var hud_wrap := Control.new()
	hud_wrap.custom_minimum_size = Vector2(0, 58)
	col.add_child(hud_wrap)
	hud_day = HBoxContainer.new()
	hud_day.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud_day.add_theme_constant_override("separation", 8)
	hud_wrap.add_child(hud_day)
	p_clock = _pill("09:00", "clock")
	p_gold = _pill("0", "coin")
	p_combo = _pill("× 0", "flame")
	p_left = _pill("0/5", "cup")
	hud_sd = HBoxContainer.new()
	hud_sd.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud_sd.add_theme_constant_override("separation", 8)
	hud_sd.visible = false
	hud_wrap.add_child(hud_sd)
	var tp := PanelContainer.new()
	tp.add_theme_stylebox_override("panel", _box(Color(0.23, 0.16, 0.13, 0.9), 22))
	sd_time = _lbl("56.0", 28, Color.WHITE)
	sd_time.custom_minimum_size = Vector2(96, 0)
	sd_time.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tp.add_child(sd_time)
	hud_sd.add_child(tp)
	var gp := PanelContainer.new()
	gp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gp.add_theme_stylebox_override("panel", _box(Color(1, 0.98, 0.94, 0.92), 22))
	var gwrap := Control.new()
	gp.add_child(gwrap)
	sd_gauge = ProgressBar.new()
	sd_gauge.max_value = 100
	sd_gauge.show_percentage = false
	sd_gauge.set_anchors_preset(Control.PRESET_FULL_RECT)
	sd_gauge.add_theme_stylebox_override("background", _box(Color(0.9, 0.86, 0.8), 14))
	sd_gauge.add_theme_stylebox_override("fill", _box(ACC, 14))
	gwrap.add_child(sd_gauge)
	sd_gauge_lbl = _lbl("0 / 100", 22, INK)
	sd_gauge_lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
	sd_gauge_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sd_gauge_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	gwrap.add_child(sd_gauge_lbl)
	hud_sd.add_child(gp)
	for i in 3:
		var sp := PanelContainer.new()
		sp.add_theme_stylebox_override("panel", _box(Color(1, 0.98, 0.94, 0.92), 22))
		var sl := _lbl("·", 26, SUB)
		sl.custom_minimum_size = Vector2(44, 0)
		sl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		sp.add_child(sl)
		hud_sd.add_child(sp)
		sd_slots.append(sl)

	# 2) 아리 얼굴 + 손님 주문
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	top.custom_minimum_size = Vector2(0, 210)
	col.add_child(top)
	var ari_col := VBoxContainer.new()
	ari_col.custom_minimum_size = Vector2(190, 0)
	ari_col.add_theme_constant_override("separation", 4)
	top.add_child(ari_col)
	var ari_frame := PanelContainer.new()
	var af := _box(CREAM, 95, Color.WHITE, 5)
	af.content_margin_left = 4
	af.content_margin_right = 4
	af.content_margin_top = 4
	af.content_margin_bottom = 4
	ari_frame.add_theme_stylebox_override("panel", af)
	ari_frame.custom_minimum_size = Vector2(150, 150)
	ari_frame.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	ari_frame.clip_contents = true
	ari_img = _img("res://assets/img/av_ari.webp")
	ari_frame.add_child(ari_img)
	ari_col.add_child(ari_frame)
	ari_bubble = PanelContainer.new()
	ari_bubble.add_theme_stylebox_override("panel", _box(Color(1, 1, 1, 0.95), 16))
	ari_say = _lbl("", 19, INK, false)
	ari_say.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	ari_say.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ari_bubble.add_child(ari_say)
	ari_bubble.modulate.a = 0.0
	ari_col.add_child(ari_bubble)

	var gpanel := PanelContainer.new()
	gpanel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gpanel.add_theme_stylebox_override("panel", _box(Color(1, 0.98, 0.94, 0.94), 24))
	top.add_child(gpanel)
	var gcol := VBoxContainer.new()
	gcol.add_theme_constant_override("separation", 6)
	gpanel.add_child(gcol)
	var grow := HBoxContainer.new()
	grow.add_theme_constant_override("separation", 10)
	gcol.add_child(grow)
	guest_av = _img("", 92, 92)
	grow.add_child(guest_av)
	var gr := VBoxContainer.new()
	gr.add_theme_constant_override("separation", 4)
	gr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grow.add_child(gr)
	guest_name = _lbl("", 20, SUB, false)
	guest_name.clip_text = true
	gr.add_child(guest_name)
	order_row = HBoxContainer.new()
	order_row.add_theme_constant_override("separation", 6)
	order_row.custom_minimum_size = Vector2(0, 62)
	gr.add_child(order_row)
	cond_tag = _lbl("", 20, Color.WHITE)
	var ct := PanelContainer.new()
	var cts := _box(ACC, 12)
	cts.content_margin_top = 2
	cts.content_margin_bottom = 2
	ct.add_theme_stylebox_override("panel", cts)
	ct.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	ct.add_child(cond_tag)
	gr.add_child(ct)
	cond_tag.set_meta("panel", ct)
	pat_bar = ProgressBar.new()
	pat_bar.show_percentage = false
	pat_bar.custom_minimum_size = Vector2(0, 14)
	pat_bar.add_theme_stylebox_override("background", _box(Color(0.9, 0.86, 0.8), 7))
	pat_bar.add_theme_stylebox_override("fill", _box(MINT, 7))
	gcol.add_child(pat_bar)
	queue_row = HBoxContainer.new()
	queue_row.add_theme_constant_override("separation", 6)
	queue_row.custom_minimum_size = Vector2(0, 46)
	gcol.add_child(queue_row)

	# 3) 머신 + 컵 (B 시안의 주인공)
	var stage := VBoxContainer.new()
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stage.add_theme_constant_override("separation", 0)
	col.add_child(stage)
	machine = TextureRect.new()
	var at := AtlasTexture.new()
	at.atlas = tex("res://assets/img/bg_cafe.webp")
	at.region = Rect2(1252, 318, 284, 206)
	machine.texture = at
	machine.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	machine.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	machine.custom_minimum_size = Vector2(300, 190)
	machine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mframe := PanelContainer.new()
	var mfs := _box(Color(0.25, 0.18, 0.14), 26, Color.WHITE, 6)
	mfs.content_margin_left = 6
	mfs.content_margin_right = 6
	mfs.content_margin_top = 6
	mfs.content_margin_bottom = 6
	mfs.shadow_color = Color(0, 0, 0, 0.22)
	mfs.shadow_size = 10
	mframe.add_theme_stylebox_override("panel", mfs)
	mframe.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	mframe.clip_contents = true
	mframe.add_child(machine)
	stage.add_child(mframe)
	cup_view = CupView.new()
	cup_view.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cup_view.custom_minimum_size = Vector2(0, 260)
	cup_view.pressed_down.connect(_hold_start)
	cup_view.released.connect(_hold_end)
	stage.add_child(cup_view)
	metric = _lbl("", 24, INK)
	var mp := PanelContainer.new()
	mp.add_theme_stylebox_override("panel", _box(Color(1, 1, 1, 0.85), 14))
	mp.add_child(metric)
	mp.position = Vector2(6, 6)
	mp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cup_view.add_child(mp)
	metric.set_meta("panel", mp)

	# 4~6) 조리대 (불 세기 · 재료 · 꾹)
	var bench := PanelContainer.new()
	bench.add_theme_stylebox_override("panel", _box(Color(1, 0.98, 0.94, 0.96), 28))
	col.add_child(bench)
	var bcol := VBoxContainer.new()
	bcol.add_theme_constant_override("separation", 10)
	bench.add_child(bcol)
	var hrow := HBoxContainer.new()
	hrow.add_theme_constant_override("separation", 8)
	bcol.add_child(hrow)
	for i in [1, 2, 3]:
		var hb := _btn(["", "약", "중", "강"][i], 26, Color(0.85, 0.8, 0.74), INK)
		hb.custom_minimum_size = Vector2(0, 62)
		hb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.pressed.connect(_set_heat.bind(i))
		var flames := HBoxContainer.new()
		flames.mouse_filter = Control.MOUSE_FILTER_IGNORE
		flames.alignment = BoxContainer.ALIGNMENT_END
		flames.set_anchors_preset(Control.PRESET_FULL_RECT)
		flames.offset_right = -14
		for k in i:
			var f := _flame()
			flames.add_child(f)
		hb.add_child(flames)
		hrow.add_child(hb)
		heat_btns.append(hb)
	var crow := HBoxContainer.new()
	crow.add_theme_constant_override("separation", 6)
	bcol.add_child(crow)
	for i in 6:
		var cb := _btn("", 18, Color(1, 1, 1), INK)
		cb.custom_minimum_size = Vector2(0, 112)
		cb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cb.add_theme_stylebox_override("normal", _box(Color.WHITE, 18, Color(0.88, 0.83, 0.76), 3))
		cb.add_theme_stylebox_override("hover", _box(Color.WHITE, 18, MINT, 3))
		var v := VBoxContainer.new()
		v.set_anchors_preset(Control.PRESET_FULL_RECT)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		var ic := _img("", 64, 64)
		v.add_child(ic)
		var nl := _lbl("", 18, INK)
		nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(nl)
		cb.add_child(v)
		cb.set_meta("ic", ic)
		cb.set_meta("nl", nl)
		cb.pivot_offset = Vector2(50, 56)
		cb.pressed.connect(_chip_pressed.bind(i))
		crow.add_child(cb)
		chip_btns.append(cb)
	hold_btn = HoldPad.new()
	hold_btn.add_theme_stylebox_override("panel", _box(ACC, 24))
	hold_btn.custom_minimum_size = Vector2(0, 104)
	var hl := _lbl("꾹", 40, Color.WHITE)
	hl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hold_btn.add_child(hl)
	hold_btn.pressed_down.connect(_hold_start)
	hold_btn.released.connect(_hold_end)
	bcol.add_child(hold_btn)
	hold_btn.enabled = false

	fx = Control.new()
	fx.set_anchors_preset(Control.PRESET_FULL_RECT)
	fx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fx)
	overlay = Control.new()
	overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(overlay)

func _flame() -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(16, 26)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(func():
		var pts := PackedVector2Array([Vector2(8, 2), Vector2(15, 16), Vector2(12, 24), Vector2(4, 24), Vector2(1, 16)])
		c.draw_colored_polygon(pts, Color("#F07A3A"))
		c.draw_colored_polygon(PackedVector2Array([Vector2(8, 11), Vector2(11, 19), Vector2(8, 24), Vector2(5, 19)]), Color("#FFD36B")))
	return c

# ════════════════════════════════════════════════
#  오버레이 카드
# ════════════════════════════════════════════════
func _clear_overlay() -> void:
	for c in overlay.get_children():
		c.queue_free()
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _card() -> VBoxContainer:
	_clear_overlay()
	overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.12, 0.08, 0.06, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.add_child(dim)
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.add_child(cc)
	var p := PanelContainer.new()
	var sb := _box(CREAM, 34)
	sb.content_margin_left = 30
	sb.content_margin_right = 30
	sb.content_margin_top = 28
	sb.content_margin_bottom = 28
	p.add_theme_stylebox_override("panel", sb)
	p.custom_minimum_size = Vector2(600, 0)
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 16)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	p.add_child(v)
	p.scale = Vector2(0.92, 0.92)
	p.pivot_offset = Vector2(300, 300)
	var tw := create_tween()
	tw.tween_property(p, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	return v

func _center(l: Control) -> Control:
	if l is Label:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.size_flags_horizontal = Control.SIZE_SHRINK_CENTER if not (l is Label) else Control.SIZE_FILL
	return l

func _show_locked() -> void:
	screen = "locked"
	game.visible = false
	var v := _card()
	v.add_child(_img("res://assets/img/ic_hot.webp", 0, 96))
	v.add_child(_center(_lbl("아리의 카페", 40)))
	v.add_child(_center(_lbl("사장님 전용 · 준비 중", 26, SUB, false)))

func _show_title() -> void:
	screen = "title"
	game.visible = false
	bg.texture = tex("res://assets/img/bg_title.webp")
	_clear_overlay()
	overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_END
	v.add_theme_constant_override("separation", 18)
	overlay.add_child(v)
	var ari := _img("res://assets/img/vn_ari_laugh.webp")
	ari.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(ari)
	var t := _lbl("두근두근! 아리의 카페", 46, INK)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_color_override("font_outline_color", Color.WHITE)
	t.add_theme_constant_override("outline_size", 14)
	v.add_child(t)
	var s := _lbl("CHAPTER 1 · 듀우쿠키", 24, SUB)
	s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	s.add_theme_color_override("font_outline_color", Color.WHITE)
	s.add_theme_constant_override("outline_size", 10)
	v.add_child(s)
	var go := _btn("영업 시작", 34, ACC)
	go.custom_minimum_size = Vector2(380, 96)
	go.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	go.pressed.connect(_start_game)
	v.add_child(go)
	var pad := Control.new()
	pad.custom_minimum_size = Vector2(0, 60)
	v.add_child(pad)

func _start_game() -> void:
	snd.play("start")
	snd.voice("title")
	snd.music(true)
	bg.texture = tex("res://assets/img/bg_cafe.webp")
	gold = 0
	combo = 0
	mental = 70
	_clear_overlay()
	game.visible = true
	_start_day()

# ════════════════════════════════════════════════
#  하루 영업
# ════════════════════════════════════════════════
func _start_day() -> void:
	screen = "day"
	SD = null
	hud_day.visible = true
	hud_sd.visible = false
	pat_bar.visible = true
	D = {"clock": 540.0, "total": DATA.CH1.count, "spawned": 0, "served": 0, "misses": 0, "revenue": 0,
		"grades": {"S": 0, "A": 0, "B": 0, "C": 0}, "queue": [], "active": null,
		"spawn_t": 0.0, "next_spawn": 2.6, "last_who": ""}
	combo = 0
	cur = null
	for i in 2:
		D.queue.append(_make_customer(false))
	_next_customer(true)
	_render_hud()
	_ari("smile", "오늘도… 잘 해 봐요!")

func _make_customer(is_boss: bool) -> Dictionary:
	var rec_id: String = DATA.CH1.rec if is_boss else pick(DATA.POOL)
	var cond = _pick_cond(rec_id) if rng.randf() < 0.4 else null
	var who: Dictionary
	if is_boss:
		who = {"id": DATA.CH1.boss, "n": DATA.CH1.bn}
	else:
		var pool := DATA.WHO.filter(func(w): return D == null or w.id != D.last_who)
		who = pick(pool)
		if D != null:
			D.last_who = who.id
	if D != null and not is_boss:
		D.spawned += 1
	var base := 36.0 if is_boss else 27.0
	return {"who": who, "rec": rec_id, "cond": cond, "boss": is_boss, "pat": base, "max": base}

func _pick_cond(rec_id: String):
	var r: Dictionary = DATA.RECIPES[rec_id]
	var conds := []
	if r.temp != "xice":
		conds.append("ice3")
	if r.top != "none":
		conds.append("plain")
	if r.temp == "hot" and r.top == "milk":
		conds.append_array(["microfoam", "extrahot"])
	elif r.base == "esp":
		conds.append_array(["ristretto", "lungo"])
	conds.append_array(["perfect", "quick"])
	return pick(conds)

func _seq(rec_id: String) -> Array:
	var r: Dictionary = DATA.RECIPES[rec_id]
	var s := [r.base, r.temp]
	if r.top != "none":
		s.append(r.top)
	return s

func _craft_mode(c) -> String:
	if c == null:
		return "extract"
	var r: Dictionary = DATA.RECIPES[c.rec]
	if r.temp == "hot" and c.need.has("milk"):
		return "steam"
	if r.temp == "ice" or r.temp == "xice":
		return "blend"
	return "extract"

func _build_cup(rec_id: String, cond, sd := false) -> Dictionary:
	var r: Dictionary = DATA.RECIPES[rec_id]
	var need := _seq(rec_id)
	if cond == "plain" and r.top != "none":
		need = need.filter(func(x): return x != r.top)
	if cond == "ice3":
		need = need.map(func(x): return "ice" if (x == "hot" or x == "xice") else x)
	var pool := need.duplicate()
	var decoys := DATA.ING.keys().filter(func(x): return not need.has(x))
	decoys.shuffle()
	while pool.size() < 6 and decoys.size() > 0:
		pool.append(decoys.pop_front())
	pool.shuffle()
	var peek := 2.4 if sd else 0.0   # 1장 1일차는 주문표를 가리지 않는다(원본 peekMs)
	return {"rec": rec_id, "cond": cond, "need": need, "pool": pool, "got": [], "step": 0,
		"running": false, "pos": 0.0, "zone": Vector2(0.36, 0.6), "errors": 0, "timing": "",
		"started": now(), "heat": heat, "holding": false, "coast": 0.0, "zone_mul": 1.0,
		"hide_at": (now() + peek) if peek > 0 else 0.0, "done": false, "hidden": false, "used": [], "started_brew": 0.0}

func _next_customer(first := false) -> void:
	if D == null or D.active != null:
		return
	if D.queue.is_empty():
		if D.served + D.misses >= D.total:
			_end_day()
		return
	D.active = D.queue.pop_front()
	cur = _build_cup(D.active.rec, D.active.cond)
	if _fever_on():
		cur.zone_mul = 1.0
	snd.play("order" if first else "door")
	if rng.randf() < 0.65:
		snd.voice("order")
	if rng.randf() < 0.45:
		_ari("smile", pick(DATA.ARI.order))
	_render_guest()
	_render_queue()
	_render_craft()
	_render_hud()

func _fever_on() -> bool:
	return now() < fever_until

func _process(delta: float) -> void:
	if screen == "day" and D != null:
		_tick(delta)
	if screen == "boss" and SD != null and SD.playing:
		SD.time_left -= delta
		sd_time.text = "%.1f" % maxf(0.0, SD.time_left)
		sd_time.add_theme_color_override("font_color", BAD if SD.time_left < 10 else Color.WHITE)
		if SD.time_left <= 0:
			SD.playing = false
			_sd_resolve()
	if cur != null and cur.running:
		_step(delta)
	# 우유 스팀: 누르는 동안만 부드러운 "쉬익" 한 줄기(예전엔 짧은 잡음을 무작위로 끊어 틀어서 탁탁 소리가 났다)
	snd.hiss(cur != null and cur.running and cur.holding and _craft_mode(cur) == "steam")
	if cur != null and cur.hide_at > 0 and not cur.get("hidden", false) and now() >= cur.hide_at and cur.step < cur.need.size():
		cur.hidden = true
		_render_guest()
	if ari_reset_at > 0 and now() > ari_reset_at:
		ari_reset_at = 0
		ari_img.texture = tex("res://assets/img/av_ari.webp")
	if say_hide_at > 0 and now() > say_hide_at:
		say_hide_at = 0
		create_tween().tween_property(ari_bubble, "modulate:a", 0.0, 0.25)
	tint.color = Color(1, 0.8, 0.4, 0.22 + 0.06 * sin(now() * 8)) if _fever_on() else Color(1, 0.97, 0.92, 0.18)
	if autoplay:
		_autoplay()
	if shot_dir != "" and now() >= shot_next:
		shot_next = now() + 0.8
		var img := get_viewport().get_texture().get_image()
		img.save_png("%s/shot_%03d.png" % [shot_dir, shot_n])
		shot_n += 1

func _tick(delta: float) -> void:
	D.clock += delta * 4.6
	D.spawn_t += delta
	var in_shop: int = D.queue.size() + (1 if D.active != null else 0)
	if D.spawn_t >= D.next_spawn and D.spawned < D.total and in_shop < 5:
		D.spawn_t = 0.0
		D.next_spawn = 6.2 + rng.randf_range(-0.6, 0.7)
		D.queue.append(_make_customer(false))
		snd.play("door")
		if D.active == null:
			_next_customer()
		_render_queue()
	var rate := 0.55 if _fever_on() else 1.0
	if D.active != null:
		D.active.pat -= delta * rate
		if D.active.pat <= 0:
			_miss_customer()
			return
	for i in range(D.queue.size() - 1, -1, -1):
		var q = D.queue[i]
		q.pat -= delta * rate * 0.42
		if q.pat <= 0:
			D.queue.remove_at(i)
			D.misses += 1
			combo = 0
			mental = clampi(mental - 3, 0, 100)
			snd.play("miss")
			_floaty("놓침", Vector2(size.x * 0.7, 300), BAD, 30)
			_render_queue()
	if D.active != null:
		pat_bar.max_value = D.active.max
		pat_bar.value = D.active.pat
		var k: float = D.active.pat / D.active.max
		(pat_bar.get_theme_stylebox("fill") as StyleBoxFlat).bg_color = MINT if k > 0.5 else (GOLD if k > 0.25 else BAD)
	_render_hud()
	if D.served + D.misses >= D.total and D.queue.is_empty() and D.active == null and now() > busy_until:
		_end_day()

func _miss_customer() -> void:
	var g = D.active
	D.active = null
	D.misses += 1
	combo = 0
	mental = clampi(mental - 4, 0, 100)
	cur = null
	snd.play("miss")
	snd.voice("miss")
	_ari("sad", pick(DATA.ARI.miss))
	_floaty("놓침!", Vector2(size.x * 0.5, 420), BAD, 40)
	_render_guest()
	_render_craft()
	busy_until = now() + 0.5
	get_tree().create_timer(0.48).timeout.connect(func():
		if D != null and D.active == null:
			_next_customer())

# ── 재료 ──
func _chip_pressed(i: int) -> void:
	if cur == null or i >= cur.pool.size():
		return
	if cur.used.has(i):
		return
	_tap_ing(cur.pool[i], chip_btns[i], i)

func _tap_ing(id: String, chip: Button, idx := -1) -> bool:
	if cur == null or cur.done or cur.step >= cur.need.size():
		return false
	if SD != null and not SD.playing:
		return false
	var wi := -1
	for k in cur.need.size():
		if cur.need[k] == id and not cur.got.has(k):
			wi = k
			break
	if wi >= 0:
		cur.got.append(wi)
		cur.used.append(idx)
		cur.step += 1
		snd.play("good" if cur.step == cur.need.size() else "tick")
		_pop(chip)
		if cur.step >= cur.need.size():
			_begin_extract()
		_render_guest()
		return true
	cur.errors += 1
	snd.play("bad")
	if D != null and D.active != null and SD == null:
		D.active.pat -= 2.2
	mental = clampi(mental - 1, 0, 100)
	_shake(chip)
	_floaty("앗!", chip.global_position + Vector2(chip.size.x * 0.5, -10), BAD, 34)
	_ari("panic", pick(DATA.ARI.wrong))
	return false

# ── 추출 (꾹 누르는 동안만 차오르고, 떼면 잔열로 조금 더 간 뒤 멈춤) ──
func _begin_extract() -> void:
	var w: float = DATA.BAL.zone_base * (1.45 if _fever_on() else 1.0) * cur.zone_mul
	var m := _craft_mode(cur)
	var z0 := rng.randf_range(0.28, maxf(0.30, 0.72 - w))
	if cur.cond == "ristretto":
		z0 = maxf(0.08, 0.24 - w * 0.4)
	elif cur.cond == "lungo":
		z0 = minf(0.92 - w, 0.72 - w * 0.4)
	elif m == "steam" and cur.cond == "extrahot":
		z0 = minf(0.88 - w, 0.68 - w * 0.4)
	elif m == "steam" and cur.cond == "microfoam":
		z0 = maxf(0.32, minf(0.62 - w, 0.46))
	cur.zone = Vector2(z0, z0 + w)
	cur.pos = 0.0
	cur.running = true
	cur.heat = heat
	cur.started_brew = now()
	_render_craft()
	if rng.randf() < 0.4:
		_ari("smile", "스팀 온도 잘 보세요!" if m == "steam" else "지금 타이밍이에요!")

func _heat_rate() -> float:
	var r: float = DATA.HEAT[cur.heat] * DATA.CH1.speed * (1.08 if mental < 35 else 1.0)
	return r * 0.85 if SD != null else r

func _hold_start() -> void:
	if cur == null or not cur.running or cur.coast > 0 or cur.holding:
		return
	if SD != null and not SD.playing:
		return
	cur.holding = true
	snd.play("tick")
	_render_craft()

func _hold_end() -> void:
	if cur == null or not cur.running or not cur.holding:
		return
	cur.holding = false
	cur.coast = 0.15
	_render_craft()

func _input(e: InputEvent) -> void:
	# 스페이스 = 꾹 누르기 전용. 화면 버튼보다 먼저 받아서 삼킨다(키 반복 포함).
	if e is InputEventKey and e.keycode == KEY_SPACE:
		get_viewport().set_input_as_handled()
		if e.echo:
			return
		if e.pressed:
			_hold_start()
		else:
			_hold_end()

func _step(delta: float) -> void:
	var dt := minf(0.064, delta)
	var rate := _heat_rate()
	if cur.holding:
		cur.pos += rate * dt
	elif cur.coast > 0:
		var d := minf(cur.coast, dt)
		cur.pos += rate * d * (cur.coast / 0.15) * 0.6
		cur.coast -= d
		if cur.coast <= 0:
			cur.coast = 0.0
			cur.pos = minf(cur.pos, 1.0)
			_stop_extract()
			return
	if cur.pos >= 1.0:
		cur.pos = 1.0
		_stop_extract()
		return
	cup_view.pos = cur.pos
	metric.text = _metric_text()

func _metric_text() -> String:
	var m := _craft_mode(cur)
	var p: float = cur.pos if cur != null else 0.0
	if m == "steam":
		return "우유 %d°C" % roundi(25 + p * 53)
	if m == "blend":
		return "얼음 %d%%" % roundi(30 + p * 70)
	var ml := roundi(10 + p * 40)
	return "%s %dml" % ["리스트레토" if ml < 23 else ("에스프레소" if ml <= 35 else "룽고"), ml]

func _stop_extract() -> void:
	cur.running = false
	cur.holding = false
	cur.coast = 0.0
	var z: Vector2 = cur.zone
	if cur.pos >= z.x and cur.pos <= z.y:
		cur.timing = "perfect"
	elif cur.pos >= z.x - 0.08 and cur.pos <= z.y + 0.08:
		cur.timing = "good"
	else:
		cur.timing = "miss"
	cup_view.pos = cur.pos
	cup_view.holding = false
	var cpos: Vector2 = cup_view.global_position + Vector2(cup_view.size.x * 0.5, cup_view.size.y * 0.12)
	if cur.timing == "perfect":
		snd.play("perfect")
		cup_view.flash(Color(0.4, 0.85, 0.5))
		_floaty("PERFECT!", cpos, MINT, 52)
	elif cur.timing == "good":
		snd.play("good")
		cup_view.flash(GOLD)
		_floaty("GOOD", cpos, GOLD, 44)
	else:
		snd.play("bad")
		snd.voice("fail")
		cup_view.shake = 1.0
		cup_view.flash(BAD)
		_floaty("넘쳤다!" if cur.pos >= z.y else "모자라!", cpos, BAD, 44)
		_ari("panic", pick(DATA.ARI.over))
	_render_craft()
	var c = cur
	get_tree().create_timer(0.3).timeout.connect(func():
		if not is_same(cur, c):
			return
		if SD != null:
			_sd_cup_done()
		else:
			_serve())

# ── 서빙 ──
func _cond_met(c, elapsed: float) -> bool:
	var cond = c.cond
	if cond == null:
		return true
	if cond in ["perfect", "ristretto", "lungo", "microfoam", "extrahot"]:
		return c.timing == "perfect"
	if cond == "quick":
		return elapsed <= 12.0
	if cond in ["plain", "ice3"]:
		return c.errors == 0
	return true

func _grade_of(c) -> String:
	var pts := 2
	if c.timing == "perfect":
		pts += 2
	elif c.timing == "good":
		pts += 1
	var elapsed: float = now() - c.started
	if elapsed <= 7.0:
		pts += 1
	if c.cond != null and _cond_met(c, elapsed):
		pts += 1
	pts -= mini(3, c.errors)
	return "S" if pts >= 5 else ("A" if pts >= 4 else ("B" if pts >= 3 else "C"))

func _serve() -> void:
	if D == null or D.active == null or cur == null:
		return
	cur.done = true
	var g = D.active
	var r: Dictionary = DATA.RECIPES[g.rec]
	var grade := _grade_of(cur)
	var elapsed: float = now() - cur.started
	var cond_ok := _cond_met(cur, elapsed)
	var tip := {"S": 5, "A": 3, "B": 0, "C": -2}[grade] as int
	var pay := maxi(3, roundi((r.p * DATA.CH1.mul * 1.5 + tip + (3 if (cond_ok and g.cond != null) else 0))))
	if _fever_on():
		pay *= DATA.BAL.fever_mul
	gold += pay
	D.grades[grade] += 1
	D.served += 1
	D.revenue += pay
	var spot := guest_av.global_position + guest_av.size * 0.5
	if grade == "S" or grade == "A":
		combo += 1
		best_combo = maxi(best_combo, combo)
		mental = clampi(mental + (2 if grade == "S" else 1), 0, 100)
		snd.play("coin" if grade == "S" else "good")
		snd.play("combo", combo)
		if grade == "S":
			snd.voice("perfect")
			_ari("laugh", pick(DATA.ARI.s))
			_sparks(spot, 14)
		else:
			_ari("smile", pick(DATA.ARI.a))
		if combo == DATA.BAL.combo_fever:
			_start_fever()
		elif combo >= 2:
			_floaty("%d 연속!" % combo, spot + Vector2(0, -70), ACC, 34)
	else:
		combo = 0
		mental = clampi(mental - (4 if grade == "C" else 2), 0, 100)
		snd.play("bad")
		_ari("panic" if grade == "C" else "neutral", pick(DATA.ARI.c if grade == "C" else DATA.ARI.a))
	_stamp(grade, pay, cond_ok and g.cond != null)
	D.active = null
	cur = null
	_render_guest()
	_render_craft()
	_render_hud()
	var delay := 1.65 if grade == "S" else 1.0
	busy_until = now() + delay
	get_tree().create_timer(delay).timeout.connect(func():
		if D == null or screen != "day":
			return
		if D.served + D.misses >= D.total and D.queue.is_empty():
			_end_day()
		else:
			_next_customer())

func _start_fever() -> void:
	fever_until = now() + DATA.BAL.fever_sec
	snd.play("fever")
	snd.voice("fever")
	_ari("laugh", pick(DATA.ARI.fever))
	_floaty("FEVER ×2", Vector2(size.x * 0.5, size.y * 0.42), ACC, 64)
	_sparks(Vector2(size.x * 0.5, size.y * 0.42), 24)

func _end_day() -> void:
	if screen != "day":
		return
	screen = "daycard"
	ap_next = now() + 3.0
	cur = null
	snd.voice("day")
	var v := _card()
	v.add_child(_center(_lbl("영업 끝", 40)))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	for gname in ["S", "A", "B", "C"]:
		var gv := VBoxContainer.new()
		var gl := _lbl(gname, 44, {"S": ACC, "A": MINT, "B": GOLD, "C": BAD}[gname])
		gl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		gv.add_child(gl)
		var nl := _lbl("×%d" % D.grades[gname], 28, INK)
		nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		gv.add_child(nl)
		gv.custom_minimum_size = Vector2(90, 0)
		row.add_child(gv)
	v.add_child(row)
	var info := _lbl("수익 +%d   ·   놓침 %d   ·   최고 %d연속" % [D.revenue, D.misses, best_combo], 26, SUB, false)
	info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(info)
	var brow := HBoxContainer.new()
	brow.add_theme_constant_override("separation", 12)
	var again := _btn("다시", 30, Color(0.85, 0.8, 0.74), INK)
	again.custom_minimum_size = Vector2(110, 88)
	again.pressed.connect(func(): _clear_overlay(); _start_day())
	brow.add_child(again)
	var boss := _btn("보스 심사", 32, ACC)
	boss.custom_minimum_size = Vector2(0, 88)
	boss.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	boss.pressed.connect(_boss_intro)
	brow.add_child(boss)
	v.add_child(brow)

# ════════════════════════════════════════════════
#  보스 심사 — 제한 시간 3잔
# ════════════════════════════════════════════════
func _sd_mul(p: float) -> float:
	return 0.45 + 0.75 * clampf(p, 0, 1)

func _boss_intro() -> void:
	screen = "bossintro"
	snd.play("boss")
	snd.voice("boss")
	var v := _card()
	v.add_child(_center(_lbl("CHAPTER 1 · 보스", 24, ACC)))
	var im := _img("res://assets/img/vn_ugeoji.webp", 0, 360)
	v.add_child(im)
	v.add_child(_center(_lbl(DATA.CH1.bn, 40)))
	v.add_child(_center(_lbl("「%s」" % DATA.CH1.menu, 28, INK, false)))
	var q := _lbl("\"%s\"" % DATA.CH1.intro, 24, SUB, false)
	q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	q.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(q)
	var tags := HBoxContainer.new()
	tags.alignment = BoxContainer.ALIGNMENT_CENTER
	tags.add_theme_constant_override("separation", 10)
	for t in ["3잔", "%d초" % _sd_time_total(), "합격 100"]:
		var tp := PanelContainer.new()
		tp.add_theme_stylebox_override("panel", _box(Color(1, 1, 1), 14))
		tp.add_child(_lbl(t, 24, INK))
		tags.add_child(tp)
	v.add_child(tags)
	var go := _btn("심사 시작", 32, ACC)
	go.custom_minimum_size = Vector2(0, 88)
	go.pressed.connect(_start_showdown)
	v.add_child(go)

func _sd_time_total() -> int:
	return DATA.BAL.sd_time + roundi(clampf((mental - 50) * 0.12, -6, 8) + SPEC * 6)

func _start_showdown() -> void:
	_clear_overlay()
	screen = "boss"
	D = null
	var tt := float(_sd_time_total())
	SD = {"playing": true, "done": false, "time_left": tt, "total": tt, "cups": [], "idx": 0,
		"gauge": 0.0, "zone_mul": 1.0 + SPEC * 0.35}
	hud_day.visible = false
	hud_sd.visible = true
	pat_bar.visible = false
	for s in sd_slots:
		s.text = "·"
		s.add_theme_color_override("font_color", SUB)
	_render_sd_gauge()
	snd.voice("showdown")
	_next_sd_cup(true)

func _next_sd_cup(first: bool) -> void:
	if SD == null:
		return
	if SD.idx >= 3:
		SD.playing = false
		_sd_resolve()
		return
	var cond = null if first else _pick_cond(DATA.CH1.rec)
	cur = _build_cup(DATA.CH1.rec, cond, true)
	cur.zone_mul = SD.zone_mul
	snd.play("order")
	_render_guest()
	_render_craft()
	_ari("smile", "%d잔째…!" % (SD.idx + 1))

func _render_sd_gauge() -> void:
	sd_gauge.value = clampf(SD.gauge, 0, 100)
	sd_gauge_lbl.text = "%d / %d" % [roundi(SD.gauge), DATA.BAL.sd_need]

func _sd_cup_done() -> void:
	if SD == null or cur == null or not SD.playing:
		return
	var c = cur
	c.done = true
	var el: float = now() - c.started
	var pts: int = 2 + (2 if c.timing == "perfect" else (1 if c.timing == "good" else 0)) - mini(3, c.errors)
	if el <= 9.0:
		pts += 1
	var ok := _cond_met(c, el)
	if c.cond != null:
		pts += 1 if ok else -2
	var grade := "S" if pts >= 5 else ("A" if pts >= 4 else ("B" if pts >= 3 else "C"))
	SD.cups.append(grade)
	var add: float = DATA.BAL.grade_pts[grade] * _sd_mul(SPEC)
	SD.gauge = minf(120.0, SD.gauge + add)
	var slot: Label = sd_slots[SD.idx]
	slot.text = grade
	slot.add_theme_color_override("font_color", {"S": ACC, "A": MINT, "B": GOLD, "C": BAD}[grade])
	_pop(slot.get_parent())
	SD.idx += 1
	_render_sd_gauge()
	var spot := guest_av.global_position + guest_av.size * 0.5
	if c.cond != null and not ok:
		_floaty("조건 실패", spot + Vector2(0, -60), BAD, 30)
	_floaty("%s  +%d" % [grade, roundi(add)], spot, {"S": ACC, "A": MINT, "B": GOLD, "C": BAD}[grade], 48)
	_boss_line({"S": "…완벽하네요.", "A": "괜찮은 잔이에요.", "B": "마실 만은 하네요.", "C": "…이건 아니죠."}[grade])
	if grade == "S":
		snd.play("perfect")
		_sparks(spot, 14)
	elif grade == "C":
		snd.play("bad")
	else:
		snd.play("good")
	cur = null
	_render_craft()
	get_tree().create_timer(0.76).timeout.connect(func():
		if SD == null or not SD.playing:
			return
		if SD.gauge >= DATA.BAL.sd_need or SD.idx >= 3:
			SD.playing = false
			_sd_resolve()
		else:
			_next_sd_cup(false))

func _boss_line(t: String) -> void:
	guest_name.text = "%s · \"%s\"" % [DATA.CH1.bn, t]

func _sd_resolve() -> void:
	if SD == null or SD.done:
		return
	SD.done = true
	SD.playing = false
	cur = null
	_render_craft()
	var pass_ok: bool = SD.gauge >= DATA.BAL.sd_need
	screen = "result"
	snd.play("clear" if pass_ok else "lose")
	snd.voice("win" if pass_ok else "closed")
	var v := _card()
	v.add_child(_center(_lbl("판정", 26, SUB)))
	var big := _lbl("통과" if pass_ok else "탈락", 84, MINT if pass_ok else BAD)
	big.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(big)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 18)
	for i in 3:
		var g: String = SD.cups[i] if i < SD.cups.size() else "-"
		row.add_child(_lbl(g, 48, {"S": ACC, "A": MINT, "B": GOLD, "C": BAD}.get(g, SUB)))
	v.add_child(row)
	v.add_child(_center(_lbl("%d / %d" % [roundi(SD.gauge), DATA.BAL.sd_need], 30, INK)))
	var q := _lbl("%s: \"%s\"" % [DATA.CH1.bn, DATA.CH1.win if pass_ok else DATA.CH1.lose], 24, SUB, false)
	q.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(q)
	var brow := HBoxContainer.new()
	brow.add_theme_constant_override("separation", 12)
	var again := _btn("보스 다시", 28, Color(0.85, 0.8, 0.74), INK)
	again.custom_minimum_size = Vector2(0, 88)
	again.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	again.pressed.connect(_boss_intro)
	brow.add_child(again)
	var home := _btn("처음으로", 28, ACC)
	home.custom_minimum_size = Vector2(0, 88)
	home.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	home.pressed.connect(func(): SD = null; _show_title())
	brow.add_child(home)
	v.add_child(brow)

# ════════════════════════════════════════════════
#  그리기
# ════════════════════════════════════════════════
func _render_hud() -> void:
	if D == null:
		return
	var m := int(D.clock)
	p_clock.text = "%02d:%02d" % [m / 60, m % 60]
	p_gold.text = "%d" % gold
	p_combo.text = "× %d" % combo
	p_combo.add_theme_color_override("font_color", ACC if combo >= 2 else INK)
	p_left.text = "%d/%d" % [D.served, D.total]

func _av_path(id: String) -> String:
	if id == DATA.CH1.boss:
		return "res://assets/img/av_%s.webp" % id
	return "res://assets/av/av_%s.webp" % id

func _render_guest() -> void:
	for c in order_row.get_children():
		c.queue_free()
	var ct: Control = cond_tag.get_meta("panel")
	if cur == null:
		guest_av.texture = null
		guest_name.text = ""
		ct.visible = false
		return
	var who: Dictionary = {"id": DATA.CH1.boss, "n": DATA.CH1.bn} if SD != null else D.active.who
	guest_av.texture = tex(_av_path(who.id))
	if SD == null:
		guest_name.text = "%s · %s" % [who.n, DATA.RECIPES[cur.rec].n]
	else:
		guest_name.text = "%s · %s" % [who.n, DATA.CH1.menu]
	var hidden: bool = cur.get("hidden", false)
	for k in cur.need.size():
		var id: String = cur.need[k]
		var got: bool = cur.got.has(k)
		var p := PanelContainer.new()
		var sb := _box(Color(0.36, 0.75, 0.45, 0.25) if got else Color.WHITE, 14, MINT if got else Color(0.88, 0.83, 0.76), 3)
		sb.content_margin_left = 4
		sb.content_margin_right = 4
		sb.content_margin_top = 4
		sb.content_margin_bottom = 4
		p.add_theme_stylebox_override("panel", sb)
		if hidden and not got:
			var q := _lbl("?", 32, SUB)
			q.custom_minimum_size = Vector2(50, 50)
			q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			q.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			p.add_child(q)
		else:
			p.add_child(_img("res://assets/img/ic_%s.webp" % DATA.ING[id].ic, 50, 50))
		order_row.add_child(p)
	if cur.cond != null:
		cond_tag.text = DATA.COND[cur.cond]
		ct.visible = true
	else:
		ct.visible = false

func _render_queue() -> void:
	for c in queue_row.get_children():
		c.queue_free()
	if D == null:
		return
	for q in D.queue:
		var w := Control.new()
		w.custom_minimum_size = Vector2(46, 46)
		var im := _img(_av_path(q.who.id))
		im.set_anchors_preset(Control.PRESET_FULL_RECT)
		w.add_child(im)
		var k: float = q.pat / q.max
		if k < 0.35:
			im.modulate = Color(1, 0.7, 0.7)
		queue_row.add_child(w)

func _render_craft() -> void:
	var has := cur != null
	var mode := _craft_mode(cur)
	cup_view.mode = mode
	cup_view.pos = cur.pos if has else 0.0
	cup_view.zone = cur.zone if has else Vector2.ZERO
	cup_view.show_zone = has and (cur.running or cur.timing != "")
	cup_view.holding = has and cur.holding
	cup_view.ready_to_hold = has and cur.running and not cur.holding and cur.pos <= 0.0
	metric.text = _metric_text() if has else ""
	(metric.get_meta("panel") as Control).visible = has and (cur.running or cur.timing != "")
	var can_hold: bool = has and cur.running
	hold_btn.enabled = can_hold
	var locked_heat: bool = has and (cur.holding or cur.pos > 0.0)
	for i in heat_btns.size():
		var b: Button = heat_btns[i]
		var on: bool = (i + 1) == (cur.heat if (has and cur.running) else heat)
		b.add_theme_stylebox_override("normal", _box(ACC if on else Color(0.9, 0.86, 0.8), 22))
		b.add_theme_color_override("font_color", Color.WHITE if on else INK)
		b.disabled = locked_heat and not on
	for i in chip_btns.size():
		var cb: Button = chip_btns[i]
		var ic: TextureRect = cb.get_meta("ic")
		var nl: Label = cb.get_meta("nl")
		if has and i < cur.pool.size() and cur.step < cur.need.size() and not cur.used.has(i):
			var id: String = cur.pool[i]
			ic.texture = tex("res://assets/img/ic_%s.webp" % DATA.ING[id].ic)
			nl.text = DATA.ING[id].n
			cb.disabled = false
			cb.modulate = Color.WHITE
		elif has and i < cur.pool.size():
			cb.disabled = true
			cb.modulate = Color(1, 1, 1, 0.35)
		else:
			ic.texture = null
			nl.text = ""
			cb.disabled = true
			cb.modulate = Color(1, 1, 1, 0.35)

func _set_heat(h: int) -> void:
	if cur != null and (cur.holding or cur.pos > 0.0):
		return
	heat = h
	if cur != null:
		cur.heat = h
	snd.play("tap")
	_render_craft()

# ── 아리 ──
func _ari(expr: String, line := "") -> void:
	var path := "res://assets/img/av_ari.webp" if expr == "smile" else "res://assets/img/av_ari_%s.webp" % expr
	ari_img.texture = tex(path)
	ari_reset_at = now() + 1.6 if expr != "smile" else 0.0
	if line != "":
		ari_say.text = line
		ari_bubble.modulate.a = 1.0
		say_hide_at = now() + 2.2

# ── 연출 ──
func _floaty(t: String, at: Vector2, c: Color, sz := 36) -> void:
	var l := _lbl(t, sz, c)
	l.add_theme_color_override("font_outline_color", Color.WHITE)
	l.add_theme_constant_override("outline_size", 10)
	fx.add_child(l)
	l.reset_size()
	l.position = at - l.size * 0.5
	l.pivot_offset = l.size * 0.5
	l.scale = Vector2(0.6, 0.6)
	var tw := create_tween()
	tw.tween_property(l, "scale", Vector2.ONE, 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "position:y", l.position.y - 60, 0.7)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.7).set_delay(0.2)
	tw.tween_callback(l.queue_free)

func _stamp(grade: String, pay: int, cond_ok: bool) -> void:
	var at: Vector2 = cup_view.global_position + Vector2(cup_view.size.x * 0.5, cup_view.size.y * 0.45)
	var c: Color = {"S": ACC, "A": MINT, "B": GOLD, "C": BAD}[grade]
	_floaty(grade, at + Vector2(0, -40), c, 120)
	_floaty("+%d%s" % [pay, "  조건 OK" if cond_ok else ""], at + Vector2(0, 50), GOLD, 40)

func _pop(n: Control) -> void:
	n.pivot_offset = n.size * 0.5
	var tw := create_tween()
	tw.tween_property(n, "scale", Vector2(1.12, 1.12), 0.07)
	tw.tween_property(n, "scale", Vector2.ONE, 0.1)

func _shake(n: Control) -> void:
	var x := n.position.x
	n.modulate = Color(1, 0.6, 0.6)
	var tw := create_tween()
	for i in 4:
		tw.tween_property(n, "position:x", x + (10 if i % 2 == 0 else -10), 0.04)
	tw.tween_property(n, "position:x", x, 0.04)
	tw.tween_property(n, "modulate", Color.WHITE, 0.15)

func _sparks(at: Vector2, n: int) -> void:
	for i in n:
		var s := ColorRect.new()
		s.color = [ACC, GOLD, MINT, Color.WHITE][i % 4]
		s.size = Vector2(10, 10)
		s.position = at
		s.mouse_filter = Control.MOUSE_FILTER_IGNORE
		fx.add_child(s)
		var ang := rng.randf() * TAU
		var dist := rng.randf_range(60, 160)
		var tw := create_tween()
		tw.tween_property(s, "position", at + Vector2(cos(ang), sin(ang)) * dist, 0.5).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(s, "modulate:a", 0.0, 0.5)
		tw.tween_callback(s.queue_free)

# ════════════════════════════════════════════════
#  자동 플레이(내 확인용: --autoplay). 사람 플레이에는 영향 없음
# ════════════════════════════════════════════════
func _autoplay() -> void:
	if now() < ap_next:
		return
	ap_next = now() + 0.35
	if screen in ["title", "daycard", "bossintro"]:
		ap_next = now() + 3.2
		if screen == "title":
			_start_game()
		elif screen == "daycard":
			_clear_overlay()
			_boss_intro()
		else:
			_start_showdown()
		return
	if cur == null or cur.done:
		return
	if cur.step < cur.need.size():
		var want: String = cur.need[cur.step]
		# 가끔 일부러 틀린 재료
		if rng.randf() < 0.12:
			for i in cur.pool.size():
				if not cur.need.has(cur.pool[i]):
					_chip_pressed(i)
					return
		for i in cur.pool.size():
			if cur.pool[i] == want and not chip_btns[i].disabled:
				_chip_pressed(i)
				return
		return
	if cur.running and not cur.holding and cur.coast <= 0:
		if cur.pos <= 0.0:
			ap_aim = lerpf(cur.zone.x, cur.zone.y, rng.randf_range(0.1, 0.9)) - 0.05 + rng.randf_range(-0.06, 0.06)
			_ap_mouse(true)
	if cur.running and cur.holding:
		ap_next = now()
		if cur.pos >= ap_aim:
			_ap_mouse(false)

func _ap_mouse(down: bool) -> void:
	# 실제 화면 좌표로 마우스 누름/뗌을 흘려 넣어 「꾹」 패드 입력 경로까지 확인한다
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = down
	var c: Vector2 = hold_btn.get_global_rect().get_center()
	e.position = get_viewport().get_screen_transform() * c
	e.global_position = e.position
	Input.parse_input_event(e)
