# 연출 시안 3종 — 사장님이 고를 수 있게 같은 장면을 세 가지 방식으로 보여 준다.
#  A 통통 만화풍 · B 카페 무드 · C 리듬 임팩트
extends Node

var main
var layer: Control       # 화면 맨 위 연출 층(입력 통과)
var style := "C"
var fever_node: Control = null
var t := 0.0
var preview := false

func setup(m, l: Control) -> void:
	main = m
	layer = l

func _rng() -> RandomNumberGenerator:
	return main.rng

# ── 손님 등장 ──
func guest_enter(panel: Control, av: Control) -> void:
	panel.pivot_offset = panel.size * 0.5
	var tw := create_tween()
	match style:
		"A":
			var x0: float = panel.position.x
			panel.position.x = x0 + 260
			panel.modulate.a = 1.0
			panel.rotation = 0.06
			tw.tween_property(panel, "position:x", x0, 0.38).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(panel, "rotation", 0.0, 0.38).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			av.pivot_offset = av.size * 0.5
			var tw2 := create_tween()
			tw2.tween_interval(0.3)
			tw2.tween_property(av, "scale", Vector2(1.15, 0.88), 0.08)
			tw2.tween_property(av, "scale", Vector2(0.94, 1.08), 0.08)
			tw2.tween_property(av, "scale", Vector2.ONE, 0.1)
		"B":
			panel.modulate.a = 0.0
			panel.scale = Vector2(0.97, 0.97)
			tw.tween_property(panel, "modulate:a", 1.0, 0.45).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(panel, "scale", Vector2.ONE, 0.6).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		_:
			panel.modulate = Color(3, 3, 3, 1)
			panel.scale = Vector2(1.08, 1.08)
			tw.tween_property(panel, "scale", Vector2.ONE, 0.12).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(panel, "modulate", Color.WHITE, 0.18)
			_line_sweep(panel.get_global_rect())

func guest_leave(panel: Control, happy: bool, done: Callable) -> void:
	panel.pivot_offset = panel.size * 0.5
	var tw := create_tween()
	match style:
		"A":
			var x0: float = panel.position.x
			tw.tween_property(panel, "position:x", x0 - 300, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
			tw.tween_callback(func(): panel.position.x = x0; done.call())
			if happy:
				for i in 5:
					_heart(panel.get_global_rect().get_center() + Vector2(_rng().randf_range(-80, 80), 0), i * 0.06)
		"B":
			tw.tween_property(panel, "modulate:a", 0.0, 0.4)
			tw.tween_callback(func(): panel.modulate.a = 1.0; done.call())
		_:
			tw.tween_property(panel, "scale", Vector2(1.0, 0.0), 0.12).set_ease(Tween.EASE_IN)
			tw.tween_callback(func(): panel.scale = Vector2.ONE; done.call())

# ── PERFECT ──
func perfect(at: Vector2, cup: Control) -> void:
	match style:
		"A":
			for i in 16:
				var a := TAU * i / 16.0
				_star(at, at + Vector2(cos(a), sin(a)) * _rng().randf_range(120, 220), [main.ACC, main.GOLD, main.MINT, Color("#7CC4F2")][i % 4])
			cup.pivot_offset = Vector2(cup.size.x * 0.5, cup.size.y)
			var tw := create_tween()
			tw.tween_property(cup, "scale", Vector2(1.08, 0.92), 0.07)
			tw.tween_property(cup, "scale", Vector2(0.96, 1.06), 0.09)
			tw.tween_property(cup, "scale", Vector2.ONE, 0.12)
		"B":
			for k in 2:
				var r := _ring(at, Color(1, 0.86, 0.55, 0.9), k * 0.12)
				r.set_meta("max", 260.0 + k * 80)
			var glow := ColorRect.new()
			glow.color = Color(1, 0.85, 0.6, 0.28)
			glow.set_anchors_preset(Control.PRESET_FULL_RECT)
			glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
			layer.add_child(glow)
			var tw := create_tween()
			tw.tween_property(glow, "modulate:a", 0.0, 0.7)
			tw.tween_callback(glow.queue_free)
		_:
			_flash(Color.WHITE, 0.16)
			_screen_shake(10.0, 0.22)
			var l: Label = main._lbl("PERFECT", 110, main.ACC)
			l.add_theme_color_override("font_outline_color", Color.WHITE)
			l.add_theme_constant_override("outline_size", 16)
			layer.add_child(l)
			l.reset_size()
			l.position = at - l.size * 0.5
			l.pivot_offset = l.size * 0.5
			l.scale = Vector2(2.4, 2.4)
			l.rotation = -0.08
			var tw := create_tween()
			tw.tween_property(l, "scale", Vector2.ONE, 0.12).set_ease(Tween.EASE_IN)
			tw.tween_interval(0.35)
			tw.tween_property(l, "modulate:a", 0.0, 0.25)
			tw.tween_callback(l.queue_free)

# ── 피버 ──
func fever_start() -> void:
	fever_stop()
	fever_node = Control.new()
	fever_node.set_anchors_preset(Control.PRESET_FULL_RECT)
	fever_node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(fever_node)
	fever_node.draw.connect(_draw_fever)
	match style:
		"A":
			_banner("FEVER ×2", main.ACC, 0.9)
		"B":
			_banner("FEVER ×2", Color("#C98F2E"), 1.2)
		_:
			_flash(Color(1, 0.6, 0.3), 0.25)
			_screen_shake(14.0, 0.3)
			_banner("FEVER ×2", Color("#D5534A"), 0.7)

func fever_stop() -> void:
	if fever_node != null and is_instance_valid(fever_node):
		fever_node.queue_free()
	fever_node = null

func tick(delta: float, fever: bool) -> void:
	t += delta
	if fever and fever_node == null:
		fever_start()
	elif not fever and fever_node != null and not preview:
		fever_stop()
	if fever_node != null:
		fever_node.queue_redraw()
		if style == "A" and _rng().randf() < delta * 14.0:
			_confetti()

func _draw_fever() -> void:
	var n := fever_node
	var W := n.size.x
	var H := n.size.y
	match style:
		"A":
			# 무지개 테두리가 돌아간다
			var cols := [Color("#FF7A7A"), Color("#FFC56B"), Color("#8FE08A"), Color("#7CC4F2"), Color("#C79BF2")]
			var seg := 18
			for i in seg * 4:
				var k := float(i) / (seg * 4)
				var c: Color = cols[int(k * 20 + t * 6) % cols.size()]
				var p0: Vector2
				var p1: Vector2
				var side := i / seg
				var f := float(i % seg) / seg
				var f2 := float(i % seg + 1) / seg
				if side == 0:
					p0 = Vector2(W * f, 4); p1 = Vector2(W * f2, 4)
				elif side == 1:
					p0 = Vector2(W - 4, H * f); p1 = Vector2(W - 4, H * f2)
				elif side == 2:
					p0 = Vector2(W * (1 - f), H - 4); p1 = Vector2(W * (1 - f2), H - 4)
				else:
					p0 = Vector2(4, H * (1 - f)); p1 = Vector2(4, H * (1 - f2))
				n.draw_line(p0, p1, c, 8.0)
		"B":
			# 따뜻한 햇살 줄기 + 가장자리 은은한 빛
			for i in 5:
				var x := W * (0.1 + i * 0.22) + sin(t * 0.8 + i) * 30
				var a := 0.12 + 0.05 * sin(t * 2 + i * 1.7)
				n.draw_colored_polygon(PackedVector2Array([Vector2(x, 0), Vector2(x + 70, 0), Vector2(x - 120, H), Vector2(x - 260, H)]), Color(1, 0.88, 0.6, a))
			for k in 6:
				var a2 := 0.05 * (6 - k) / 6.0
				n.draw_rect(Rect2(k * 10, k * 10, W - k * 20, H - k * 20), Color(1, 0.75, 0.4, a2), false, 10.0)
		_:
			# 집중선
			var c := Vector2(W * 0.5, H * 0.55)
			var r := 0.0
			for i in 44:
				var ang := TAU * i / 44.0 + float(int(t * 12)) * 0.07
				r = maxf(W, H) * 0.75
				var inner := r * (0.4 + 0.12 * float((i * 7 + int(t * 20)) % 5) / 5.0)
				var d := Vector2(cos(ang), sin(ang))
				var side_v := Vector2(-d.y, d.x) * 14.0
				n.draw_colored_polygon(PackedVector2Array([c + d * inner, c + d * r + side_v, c + d * r - side_v]), Color(0.3, 0.12, 0.08, 0.32))

# ── 보스 컷인 ──
func boss_cutin(boss_id: String, name: String, menu: String, done: Callable) -> void:
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	layer.add_child(root)
	var W: float = main.size.x
	var H: float = main.size.y
	var img: TextureRect = main._img("res://assets/img/vn_%s.webp" % boss_id)
	main.set_anim(img, "vn_%s" % boss_id)
	var nm: Label = main._lbl(name, 54, Color.WHITE)
	nm.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	nm.add_theme_constant_override("outline_size", 12)
	var mn: Label = main._lbl("「%s」" % menu, 28, Color.WHITE, false)
	mn.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	mn.add_theme_constant_override("outline_size", 8)
	main.snd.play("boss")
	var tw := create_tween()
	match style:
		"A":
			var dim := ColorRect.new()
			dim.color = Color(0.1, 0.06, 0.05, 0.6)
			dim.set_anchors_preset(Control.PRESET_FULL_RECT)
			root.add_child(dim)
			var card := PanelContainer.new()
			card.add_theme_stylebox_override("panel", main._box(main.CREAM, 34, Color.WHITE, 8))
			card.size = Vector2(W * 0.78, H * 0.56)
			card.position = Vector2(W, H * 0.16)
			card.rotation = 0.12
			card.pivot_offset = card.size * 0.5
			var v := VBoxContainer.new()
			v.alignment = BoxContainer.ALIGNMENT_CENTER
			img.size_flags_vertical = Control.SIZE_EXPAND_FILL
			v.add_child(img)
			nm.add_theme_color_override("font_color", main.INK)
			nm.add_theme_color_override("font_outline_color", Color.WHITE)
			nm.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			v.add_child(nm)
			card.add_child(v)
			root.add_child(card)
			var vs: Label = main._lbl("VS", 140, main.ACC)
			vs.add_theme_color_override("font_outline_color", Color.WHITE)
			vs.add_theme_constant_override("outline_size", 20)
			root.add_child(vs)
			vs.reset_size()
			vs.position = Vector2(W * 0.5 - vs.size.x * 0.5, H * 0.74)
			vs.pivot_offset = vs.size * 0.5
			vs.scale = Vector2.ZERO
			tw.tween_property(card, "position:x", W * 0.11, 0.42).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(card, "rotation", -0.04, 0.42).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.tween_property(vs, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.tween_interval(1.0)
			tw.tween_property(root, "modulate:a", 0.0, 0.25)
		"B":
			var dim := ColorRect.new()
			dim.color = Color(0.05, 0.03, 0.02, 0.0)
			dim.set_anchors_preset(Control.PRESET_FULL_RECT)
			root.add_child(dim)
			img.size = Vector2(W, H * 0.7)
			img.position = Vector2(0, H * 0.12)
			img.modulate.a = 0.0
			root.add_child(img)
			var top := ColorRect.new()
			top.color = Color.BLACK
			top.size = Vector2(W, 0)
			root.add_child(top)
			var bot := ColorRect.new()
			bot.color = Color.BLACK
			bot.position = Vector2(0, H)
			bot.size = Vector2(W, 0)
			root.add_child(bot)
			nm.position = Vector2(40, H * 0.78)
			nm.modulate.a = 0.0
			root.add_child(nm)
			mn.position = Vector2(44, H * 0.78 + 70)
			mn.modulate.a = 0.0
			root.add_child(mn)
			tw.tween_property(dim, "color:a", 0.75, 0.4)
			tw.parallel().tween_property(top, "size:y", H * 0.1, 0.4)
			tw.parallel().tween_property(bot, "position:y", H * 0.9, 0.4)
			tw.parallel().tween_property(bot, "size:y", H * 0.1, 0.4)
			tw.tween_property(img, "modulate:a", 1.0, 0.5)
			tw.parallel().tween_property(img, "position:y", H * 0.08, 1.6)
			tw.parallel().tween_property(nm, "modulate:a", 1.0, 0.5).set_delay(0.25)
			tw.parallel().tween_property(mn, "modulate:a", 1.0, 0.5).set_delay(0.45)
			tw.tween_interval(0.5)
			tw.tween_property(root, "modulate:a", 0.0, 0.35)
		_:
			var band := Control.new()
			band.set_anchors_preset(Control.PRESET_FULL_RECT)
			band.mouse_filter = Control.MOUSE_FILTER_IGNORE
			band.draw.connect(func():
				band.draw_rect(Rect2(0, 0, W, H), Color(0, 0, 0, 0.55))
				band.draw_colored_polygon(PackedVector2Array([Vector2(0, H * 0.3), Vector2(W, H * 0.18), Vector2(W, H * 0.62), Vector2(0, H * 0.74)]), Color("#D5534A"))
				band.draw_line(Vector2(0, H * 0.3), Vector2(W, H * 0.18), Color.WHITE, 6.0)
				band.draw_line(Vector2(0, H * 0.74), Vector2(W, H * 0.62), Color.WHITE, 6.0))
			band.scale = Vector2(0, 1)
			root.add_child(band)
			img.size = Vector2(W * 0.7, H * 0.5)
			img.position = Vector2(-W, H * 0.2)
			root.add_child(img)
			nm.position = Vector2(W, H * 0.5)
			root.add_child(nm)
			_flash(Color.WHITE, 0.12)
			_screen_shake(16.0, 0.3)
			tw.tween_property(band, "scale", Vector2.ONE, 0.12).set_ease(Tween.EASE_OUT)
			tw.tween_property(img, "position:x", W * 0.32, 0.18).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(nm, "position:x", W * 0.06, 0.18).set_ease(Tween.EASE_OUT)
			tw.tween_property(img, "position:x", W * 0.36, 1.0)
			tw.parallel().tween_property(nm, "position:x", W * 0.03, 1.0)
			tw.tween_property(root, "modulate:a", 0.0, 0.15)
	tw.tween_callback(func(): root.queue_free(); done.call())

# ── 부품 ──
func _banner(text: String, col: Color, dur: float) -> void:
	var l: Label = main._lbl(text, 84, col)
	l.add_theme_color_override("font_outline_color", Color.WHITE)
	l.add_theme_constant_override("outline_size", 18)
	layer.add_child(l)
	l.reset_size()
	var W: float = main.size.x
	var H: float = main.size.y
	l.pivot_offset = l.size * 0.5
	var tw := create_tween()
	if style == "A":
		l.position = Vector2(W * 0.5 - l.size.x * 0.5, H * 0.38)
		l.scale = Vector2.ZERO
		tw.tween_property(l, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	elif style == "B":
		l.position = Vector2(W * 0.5 - l.size.x * 0.5, H * 0.4)
		l.modulate.a = 0.0
		tw.tween_property(l, "modulate:a", 1.0, 0.35)
		tw.parallel().tween_property(l, "position:y", H * 0.37, 0.8)
	else:
		l.position = Vector2(-l.size.x, H * 0.38)
		tw.tween_property(l, "position:x", W * 0.5 - l.size.x * 0.5, 0.12)
	tw.tween_interval(dur)
	tw.tween_property(l, "modulate:a", 0.0, 0.3)
	tw.tween_callback(l.queue_free)

func _flash(c: Color, dur: float) -> void:
	var f := ColorRect.new()
	f.color = c
	f.set_anchors_preset(Control.PRESET_FULL_RECT)
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(f)
	var tw := create_tween()
	tw.tween_property(f, "modulate:a", 0.0, dur)
	tw.tween_callback(f.queue_free)

func _screen_shake(amp: float, dur: float) -> void:
	var g: Control = main.game
	var tw := create_tween()
	var n := int(dur / 0.03)
	for i in n:
		var k := 1.0 - float(i) / n
		tw.tween_property(g, "position", Vector2(_rng().randf_range(-amp, amp) * k, _rng().randf_range(-amp, amp) * k), 0.03)
	tw.tween_property(g, "position", Vector2.ZERO, 0.03)

func _line_sweep(r: Rect2) -> void:
	var l := ColorRect.new()
	l.color = Color(1, 1, 1, 0.8)
	l.size = Vector2(18, r.size.y)
	l.position = Vector2(r.position.x, r.position.y)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(l)
	var tw := create_tween()
	tw.tween_property(l, "position:x", r.end.x, 0.18)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.18)
	tw.tween_callback(l.queue_free)

func _star(from: Vector2, to: Vector2, c: Color) -> void:
	var s := Control.new()
	s.size = Vector2(28, 28)
	s.pivot_offset = Vector2(14, 14)
	s.position = from - Vector2(14, 14)
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s.draw.connect(func():
		var pts := PackedVector2Array()
		for i in 10:
			var a := -PI / 2 + i * PI / 5
			var r := 14.0 if i % 2 == 0 else 6.0
			pts.append(Vector2(14, 14) + Vector2(cos(a), sin(a)) * r)
		s.draw_colored_polygon(pts, c))
	layer.add_child(s)
	var tw := create_tween()
	tw.tween_property(s, "position", to - Vector2(14, 14), 0.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(s, "rotation", _rng().randf_range(-4, 4), 0.6)
	tw.parallel().tween_property(s, "modulate:a", 0.0, 0.3).set_delay(0.35)
	tw.tween_callback(s.queue_free)

func _heart(at: Vector2, delay: float) -> void:
	var l: Label = main._lbl("♥", 40, main.BAD)
	l.add_theme_color_override("font_outline_color", Color.WHITE)
	l.add_theme_constant_override("outline_size", 8)
	layer.add_child(l)
	l.position = at
	l.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_interval(delay)
	tw.tween_property(l, "modulate:a", 1.0, 0.05)
	tw.tween_property(l, "position:y", at.y - 120, 0.7).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.4).set_delay(0.3)
	tw.tween_callback(l.queue_free)

func _ring(at: Vector2, c: Color, delay: float) -> Control:
	var r := Control.new()
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.set_meta("k", 0.0)
	r.draw.connect(func():
		var k: float = r.get_meta("k")
		var mx: float = r.get_meta("max", 260.0)
		r.draw_arc(at, 20 + mx * k, 0, TAU, 64, Color(c, c.a * (1.0 - k)), 10.0 * (1.0 - k) + 2.0))
	layer.add_child(r)
	var tw := create_tween()
	tw.tween_interval(delay)
	tw.tween_method(func(v): r.set_meta("k", v); r.queue_redraw(), 0.0, 1.0, 0.7).set_ease(Tween.EASE_OUT)
	tw.tween_callback(r.queue_free)
	return r

func _confetti() -> void:
	var W: float = main.size.x
	var H: float = main.size.y
	var p := ColorRect.new()
	p.color = [Color("#FF7A7A"), Color("#FFC56B"), Color("#8FE08A"), Color("#7CC4F2"), Color("#C79BF2")][_rng().randi() % 5]
	p.size = Vector2(12, 7)
	p.position = Vector2(_rng().randf_range(0, W), -10)
	p.pivot_offset = p.size * 0.5
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(p)
	var tw := create_tween()
	var dur := _rng().randf_range(1.6, 2.6)
	tw.tween_property(p, "position", Vector2(p.position.x + _rng().randf_range(-80, 80), H + 20), dur)
	tw.parallel().tween_property(p, "rotation", _rng().randf_range(-8, 8), dur)
	tw.tween_callback(p.queue_free)
