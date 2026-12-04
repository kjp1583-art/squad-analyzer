# B 시안 — 머신 아래 컵이 아래부터 차오른다. 오른쪽 눈금의 초록 칸 = 멈출 곳.
extends Control

signal pressed_down
signal released

var pos := 0.0            # 0..1 차오른 정도
var zone := Vector2(0.36, 0.56)
var show_zone := false
var holding := false
var mode := "extract"      # extract | steam | blend
var ready_to_hold := false
var t := 0.0
var puffs: Array = []
var drips: Array = []
var shake := 0.0
var glow := 0.0
var glow_col := Color.WHITE

const COL := {
	"extract": Color("#5A2E12"),
	"steam": Color("#F2E3CC"),
	"blend": Color("#B98A5E"),
}
const CREMA := Color("#C88A4A")

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			pressed_down.emit()
		else:
			released.emit()
		accept_event()

func flash(c: Color) -> void:
	glow = 1.0
	glow_col = c

func _process(delta: float) -> void:
	t += delta
	if holding:
		if mode == "steam":
			if randf() < 0.7:
				puffs.append({"p": Vector2(randf_range(-30, 30), 0), "life": 1.0, "r": randf_range(8, 18)})
		elif randf() < 0.35:
			drips.append({"y": 0.0, "x": randf_range(-3, 3)})
	for b in puffs:
		b.life -= delta * 1.3
		b.p.y -= delta * 110
		b.p.x += sin(t * 4.0 + b.r) * 0.6
	puffs = puffs.filter(func(b): return b.life > 0)
	for d in drips:
		d.y += delta * 900
	drips = drips.filter(func(d): return d.y < 2000)
	shake = maxf(0.0, shake - delta * 3.0)
	glow = maxf(0.0, glow - delta * 1.8)
	queue_redraw()

func _edge_x(y: float, top: float, ch: float, cx: float, cw: float, left: bool) -> float:
	var k := clampf((y - top) / ch, 0.0, 1.0)
	var half := lerpf(cw * 0.5, cw * 0.38, k)
	return cx - half if left else cx + half

func _draw() -> void:
	var w := size.x
	var h := size.y
	var cw := minf(250.0, w * 0.42)
	var ch := minf(h - 70.0, 360.0)
	var cx := w * 0.5 + sin(t * 60.0) * shake * 6.0
	var top := minf(46.0, h - ch - 10.0)
	var bot := top + ch
	var inner := ch - 18.0
	var level := bot - 9.0 - clampf(pos, 0.0, 1.0) * inner
	var liquid: Color = COL.get(mode, COL.extract)

	# 바닥 그림자
	draw_circle(Vector2(cx, bot + 6), 1.0, Color(0, 0, 0, 0))
	draw_rect(Rect2(cx - cw * 0.45, bot + 2, cw * 0.9, 10), Color(0, 0, 0, 0.12))

	# 컵 안쪽(유리 느낌)
	var glass := PackedVector2Array([
		Vector2(_edge_x(top, top, ch, cx, cw, true), top),
		Vector2(_edge_x(top, top, ch, cx, cw, false), top),
		Vector2(_edge_x(bot, top, ch, cx, cw, false), bot),
		Vector2(_edge_x(bot, top, ch, cx, cw, true), bot)])
	draw_colored_polygon(glass, Color(1, 1, 1, 0.55))

	# 초록 칸 (컵 안 띠)
	if show_zone:
		var zy0 := bot - 9.0 - zone.x * inner
		var zy1 := bot - 9.0 - zone.y * inner
		var band := PackedVector2Array([
			Vector2(_edge_x(zy1, top, ch, cx, cw, true) + 4, zy1),
			Vector2(_edge_x(zy1, top, ch, cx, cw, false) - 4, zy1),
			Vector2(_edge_x(zy0, top, ch, cx, cw, false) - 4, zy0),
			Vector2(_edge_x(zy0, top, ch, cx, cw, true) + 4, zy0)])
		var pulse := 0.22 + 0.08 * sin(t * 5.0)
		draw_colored_polygon(band, Color(0.36, 0.75, 0.45, pulse))
		draw_line(band[0], band[1], Color(0.25, 0.62, 0.35, 0.9), 3.0)
		draw_line(band[3], band[2], Color(0.25, 0.62, 0.35, 0.9), 3.0)

	# 음료
	if pos > 0.03:
		var pts := PackedVector2Array()
		var lx := _edge_x(level, top, ch, cx, cw, true) + 5
		var rx := _edge_x(level, top, ch, cx, cw, false) - 5
		var segs := 16
		var amp := 4.0 if holding else 1.5
		for i in segs + 1:
			var x := lerpf(lx, rx, float(i) / segs)
			pts.append(Vector2(x, minf(level + sin(t * 9.0 + i * 0.8) * amp, bot - 10.0)))
		pts.append(Vector2(_edge_x(bot, top, ch, cx, cw, false) - 5, bot - 6))
		pts.append(Vector2(_edge_x(bot, top, ch, cx, cw, true) + 5, bot - 6))
		draw_colored_polygon(pts, liquid)
		# 표면 크레마/거품
		var foam := CREMA if mode == "extract" else Color(1, 0.98, 0.93)
		for i in segs:
			draw_line(pts[i], pts[i + 1], foam, 7.0)
		if mode == "blend":
			for i in 5:
				var iy := lerpf(level + 18, bot - 26, float(i % 3) / 2.0)
				var ix := lerpf(lx + 26, rx - 26, float(i) / 4.0) + sin(t * 2.0 + i) * 4
				if iy > level + 10:
					draw_rect(Rect2(ix - 13, iy - 13, 26, 26), Color(0.88, 0.95, 1.0, 0.75))

	# 흘러내리는 줄기 / 스팀
	if holding:
		if mode == "steam":
			draw_line(Vector2(cx + 30, 0), Vector2(cx + 14, level - 4), Color(0.75, 0.75, 0.78), 8.0)
		else:
			draw_line(Vector2(cx, 0), Vector2(cx, level), liquid.darkened(0.1), 7.0)
	for d in drips:
		if d.y < level:
			draw_circle(Vector2(cx + d.x, d.y), 4.0, liquid)
	for b in puffs:
		draw_circle(Vector2(cx, level - 10) + b.p, b.r * (1.6 - b.life), Color(1, 1, 1, 0.55 * b.life))

	# 컵 테두리 + 손잡이
	var rim := Color(1, 1, 1, 0.95)
	draw_polyline(PackedVector2Array([glass[0], glass[3], glass[2], glass[1]]), rim, 6.0, true)
	var hx := _edge_x(top + ch * 0.45, top, ch, cx, cw, false)
	draw_arc(Vector2(hx + 6, top + ch * 0.45), 44.0, -PI * 0.42, PI * 0.42, 24, rim, 9.0, true)

	# 오른쪽 눈금 막대
	var rx0 := cx + cw * 0.5 + 72.0
	draw_line(Vector2(rx0, top + 9), Vector2(rx0, bot - 9), Color(1, 1, 1, 0.7), 14.0)
	if show_zone:
		draw_line(Vector2(rx0, bot - 9.0 - zone.y * inner), Vector2(rx0, bot - 9.0 - zone.x * inner), Color(0.3, 0.72, 0.42), 14.0)
	var my := level
	var tri := PackedVector2Array([Vector2(rx0 - 14, my), Vector2(rx0 - 32, my - 11), Vector2(rx0 - 32, my + 11)])
	draw_colored_polygon(tri, Color("#3B2A20"))

	# 누를 수 있을 때 손가락 표시(글자 없이)
	if ready_to_hold and not holding and pos < 0.01:
		var a := 0.5 + 0.5 * sin(t * 6.0)
		draw_circle(Vector2(cx, top + ch * 0.55), 34 + a * 8, Color(1, 1, 1, 0.25 + a * 0.2))
		draw_circle(Vector2(cx, top + ch * 0.55), 18, Color(1, 1, 1, 0.8))

	if glow > 0.0:
		draw_polyline(PackedVector2Array([glass[0], glass[3], glass[2], glass[1]]), Color(glow_col, glow), 14.0, true)
