# 꾹 누르기 패드 — 누르는 동안만 신호를 낸다(웹·폰에서 Button 의 button_down 대신 직접 받는다)
extends PanelContainer

signal pressed_down
signal released

var enabled := false:
	set(v):
		enabled = v
		modulate.a = 1.0 if v else 0.4
var down := false

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		if e.pressed and enabled and not down:
			down = true
			scale = Vector2(0.97, 0.97)
			pressed_down.emit()
		elif not e.pressed and down:
			down = false
			scale = Vector2.ONE
			released.emit()

func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and down:
		down = false
		scale = Vector2.ONE
		released.emit()
	elif what == NOTIFICATION_RESIZED:
		pivot_offset = size * 0.5
