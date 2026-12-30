# 두근두근! 아리의 카페 챌린지 — 고닷 마스터판
# 규칙·수치·스토리는 원본 aricafe.html 을 그대로 옮겼다(4장 · 14일 · 연구·장비·재료 · 사건 · 맛장유 · 보스 쇼다운).
# 조리 화면은 B 시안(머신 클로즈업 + 컵이 아래부터 차오름). 화면 문구는 짧은 꼬리표만.
extends Control

const DATA := preload("res://data.gd")
const CupView := preload("res://cup_view.gd")
const SfxScript := preload("res://sfx.gd")
const HoldPad := preload("res://hold_pad.gd")
const VNScript := preload("res://vn.gd")
const FxScript := preload("res://fx.gd")
var fxs

const INK := Color("#3B2A20")
const SUB := Color("#7A6456")
const CREAM := Color("#FFF8EE")
const MINT := Color("#5E9C78")
const ACC := Color("#E0795A")
const GOLD := Color("#C98F2E")
const BAD := Color("#D5534A")
const PANEL := Color(1, 0.98, 0.94, 0.94)
const SAVE_PATH := "user://aricafe_save.json"
const GRADE_COL := {"S": Color("#E0795A"), "A": Color("#5E9C78"), "B": Color("#C98F2E"), "C": Color("#D5534A")}

var G: Dictionary
var snd
var vn
var rng := RandomNumberGenerator.new()
var tex_cache := {}
var font_b: Font
var font_m: Font

# ── 상태 (원본 S · D · CUR · SD) ──
var S = null
var D = null
var cur = null
var SD = null
var screen := "title"
var busy_until := 0.0
var ari_reset_at := 0.0
var say_hide_at := 0.0
var toast_hide_at := 0.0
var cat_cool_until := 0.0
var ari_cheer_cd := 0.0
var paused := false

# ── 테스트용(사람 플레이에는 안 쓰임) ──
var autoplay := false
var shot_dir := ""
var shot_next := 0.0
var shot_n := 0
var ap_next := 0.0
var ap_aim := 0.0
var jump_ch := -1
var jump_day := 0

# ── UI ──
var bg: TextureRect
var tint: ColorRect
var game: Control
var hud_day: HBoxContainer
var hud_sd: HBoxContainer
var p_day: Label
var p_clock: Label
var p_gold: Label
var p_combo: Label
var row2: HBoxContainer
var mental_bar: ProgressBar
var fever_bar: ProgressBar
var evt_badge: PanelContainer
var evt_ic: Label
var evt_tx: Label
var evt_bar: ProgressBar
var boss_chip: PanelContainer
var boss_av: TextureRect
var boss_d: Label
var boss_prog: ProgressBar
var sd_time: Label
var sd_gauge: ProgressBar
var sd_gauge_lbl: Label
var sd_slots: Array = []
var ari_img: TextureRect
var ari_bubble: PanelContainer
var ari_say: Label
var cat_btn: TextureButton
var guest_panel: PanelContainer
var guest_av: TextureRect
var guest_name: Label
var order_row: HBoxContainer
var ord_wrap: PanelContainer
const ORD_SZ := 84
var big_ari: TextureRect
var ari_slot: Control
var cat_slot: Control
var stage_box: VBoxContainer
var col_box: VBoxContainer
var lay := "B"  # 2026-12-05 사장님 「B로 가자」 — 배치 B 고정
var ari_expr := "smile"
var cat_face := ""
var cat_face_until := 0.0
var cond_tag: Label
var pat_bar: ProgressBar
var queue_row: HBoxContainer
var machine: TextureRect
var cup_view
var metric: Label
var heat_btns: Array = []
var prep_btn: Button
var chip_btns: Array = []
var chip_row2: HBoxContainer
var receipt: PanelContainer
var receipt_list: VBoxContainer
var jin_bad_until := 0.0
var hold_btn
var cat_block: Control
var fx: Control
var overlay: Control
var toast_box: PanelContainer
var toast_lbl: Label

func now() -> float:
	return Time.get_ticks_msec() / 1000.0

func tex(path: String) -> Texture2D:
	if path == "":
		return null
	if not tex_cache.has(path):
		tex_cache[path] = load(path) if ResourceLoader.exists(path) else null
	return tex_cache[path]

# ── 스탠딩 idle 애니메이션 (프레임 순환) ──
var anim_cache := {}
var anim_list := []
func anim_frames(nm: String) -> Array:
	if anim_cache.has(nm):
		return anim_cache[nm]
	var frames: Array = []
	for i in 30:
		var fp := "res://assets/anim/anim_%s/f_%02d.webp" % [nm, i + 1]
		if ResourceLoader.exists(fp):
			frames.append(tex(fp))
	anim_cache[nm] = frames
	return frames

func set_anim(node: Object, nm: String, crop := Rect2()) -> bool:
	if node == null or anim_frames(nm).is_empty():
		return false
	for e in anim_list:
		if e.r.get_ref() == node:
			e.nm = nm
			e.crop = crop
			_anim_apply(e)
			return true
	var e := {"r": weakref(node), "nm": nm, "crop": crop, "phase": randf() * 30.0}
	anim_list.append(e)
	_anim_apply(e)
	return true

func clear_anim(node: Object) -> void:
	for i in range(anim_list.size() - 1, -1, -1):
		if anim_list[i].r.get_ref() == node:
			anim_list.remove_at(i)

func _anim_apply(e: Dictionary) -> void:
	var node: Object = e.r.get_ref()
	if node == null:
		return
	var frames := anim_frames(e.nm)
	if frames.is_empty():
		return
	var idx := int(now() * 5.0 + e.phase) % frames.size()
	var t: Texture2D = frames[idx]
	var crop: Rect2 = e.crop
	if crop.size.x > 0.0:
		var key := "crop|%s|%d|%s" % [e.nm, idx, str(crop)]
		if not anim_cache.has(key):
			var at := AtlasTexture.new()
			at.atlas = t
			at.region = Rect2(crop.position.x * t.get_width(), crop.position.y * t.get_height(), crop.size.x * t.get_width(), crop.size.y * t.get_height())
			anim_cache[key] = at
		t = anim_cache[key]
	if node is TextureButton:
		(node as TextureButton).texture_normal = t
	elif node is TextureRect:
		(node as TextureRect).texture = t

func _anim_tick() -> void:
	if big_ari != null:
		var anm := "vn_ari" if ari_expr == "smile" else "vn_ari_%s" % ari_expr
		set_anim(big_ari, anm, Rect2() if lay == "B" else Rect2(0.0625, 0, 0.875, 0.667))
	if cat_btn != null:
		set_anim(cat_btn, "vn_cat" if cat_face == "" else "vn_cat_%s" % cat_face)
	for i in range(anim_list.size() - 1, -1, -1):
		var e: Dictionary = anim_list[i]
		if e.r.get_ref() == null:
			anim_list.remove_at(i)
		else:
			_anim_apply(e)

func pick(a: Array):
	return a[rng.randi() % a.size()]

func fmt(n) -> String:
	var s := str(roundi(float(n)))
	var out := ""
	var neg := s.begins_with("-")
	if neg:
		s = s.substr(1)
	while s.length() > 3:
		out = "," + s.substr(s.length() - 3) + out
		s = s.substr(0, s.length() - 3)
	return ("-" if neg else "") + s + out

# ════════════════════════════════════════════════
func _ready() -> void:
	rng.randomize()
	G = DATA.load_all()
	# 버튼이 키보드 포커스를 잡으면 스페이스가 그 버튼을 눌러 버린다 → 포커스를 아예 안 받게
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
		elif a == "--apbad":
			set_meta("apbad", 1)
		elif a == "--mute":
			snd.muted = true
		elif a.begins_with("--ch="):
			jump_ch = int(a.substr(5))
		elif a.begins_with("--day="):
			jump_day = int(a.substr(6))
	if OS.has_feature("web"):
		# 내 확인용: 로컬 주소(127.0.0.1)에서 ?autoplay 를 붙였을 때만 자동 플레이. 실제 사이트에선 동작하지 않는다
		var q = JavaScriptBridge.eval("location.hostname === '127.0.0.1' && location.search.indexOf('autoplay') >= 0 ? 1 : 0", true)
		if int(q) == 1:
			autoplay = true
			snd.muted = true
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_build()
	_load_lay()
	_apply_lay()
	# 내 확인용(--vntest=PATH): 듀우쿠키 스탠딩 + 선택지가 보이는 장면을 찍고 끝낸다
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--vntest="):
			var outp := a.substr(9)
			var tw := "ugeoji"
			for b in OS.get_cmdline_user_args():
				if b.begins_with("--vnwho="):
					tw = b.substr(8)
			await get_tree().process_frame
			vn.play({"chap": "TEST", "bg": "bg_vn_morning", "lines": [["ari", "선택지 확인", "panic"], [tw, "오늘 다시 보여 주시죠.", "neutral"],
				["choice", [{"key": "a", "label": "리스트레토 20ml로 정면 승부", "sub": "리스트레토 2잔"}, {"key": "b", "label": "스팀 온도로 승부", "sub": "마이크로폼 2잔"}]]]}, func(): pass)
			for _i in 3:
				await get_tree().create_timer(0.6).timeout
				vn.next()
			await get_tree().create_timer(1.2).timeout
			get_viewport().get_texture().get_image().save_png(outp)
			get_tree().quit()
			return
	if not autoplay and _locked():
		_show_locked()
	else:
		_show_title()

# 🔗 2026-12-05 사장님 「고닷 링크 나말고 다른사람도 할수있게 열어둬줘」 — 공유 링크(?k=…)로 들어오면 게임만 열린다(관리자 권한 X).
# 웹판(aricafe.html ARICA_SHARE)과 같은 방식: 저장소가 공개라 원문 키는 두지 않고 해시만 비교, 한 번 들어오면 이 브라우저에 기억(aricafe_godot_k).
# 링크를 막으려면 GODOT_SHARE 를 비우면 된다(기억된 키도 같이 무효).
const PUBLIC := true
const GODOT_SHARE := ["zzl4f6cmgg"]

func _locked() -> bool:
	# 2026-12-06 사장님 「나 말고 다른 사람한테도 노출되게 배포」 → 모두에게 공개. 다시 잠그려면 PUBLIC 을 false 로
	if PUBLIC:
		return false
	if not OS.has_feature("web"):
		return false
	var js := "(function(){var S=%s;function H(str){var h1=0xdeadbeef^0,h2=0x41c6ce57^0;for(var i=0;i<str.length;i++){var c=str.charCodeAt(i);h1=Math.imul(h1^c,2654435761);h2=Math.imul(h2^c,1597334677);}h1=Math.imul(h1^(h1>>>16),2246822507)^Math.imul(h2^(h2>>>13),3266489909);h2=Math.imul(h2^(h2>>>16),2246822507)^Math.imul(h1^(h1>>>13),3266489909);return (4294967296*(2097151&h2)+(h1>>>0)).toString(36);}try{var k=new URLSearchParams(location.search).get('k')||localStorage.getItem('aricafe_godot_k')||'';if(k&&S.indexOf(H(String(k)))>=0){try{localStorage.setItem('aricafe_godot_k',String(k));}catch(e){}return 1;}if(localStorage.getItem('aricafe_godot_k')){try{localStorage.removeItem('aricafe_godot_k');}catch(e){}}}catch(e){}try{if(localStorage.getItem('sqadmin')==='1')return 1;var d=JSON.parse(localStorage.getItem('sgg_dc')||'null');if(d&&String(d.name||'').replace(/[\\s\\u00a0]/g,'')==='맛동산장인유미')return 1;}catch(e){}return 0;})()" % JSON.stringify(GODOT_SHARE)
	var ok = JavaScriptBridge.eval(js, true)
	return int(ok) != 1

# ════════════════════════════════════════════════
#  저장
# ════════════════════════════════════════════════
func _fresh_state() -> Dictionary:
	return {"v": 2, "ch": 0, "day": 1, "gold": 150, "mental": 82, "stars": 4.2,
		"gear": {"beans": 0, "machine": 0, "decor": 0, "grinder": 0},
		"rec": {}, "serves": {}, "unlocked": {"base": {"esp": 1}, "top": {"none": 1, "milk": 1}},
		"combo": 0, "bestCombo": 0, "served": 0, "sCups": 0, "retries": 0, "ended": null, "recXp": {},
		"vn": {}, "heat": 2, "lastEvt": "", "evtHist": [], "evtWins": 0, "evtLosses": 0, "evtSeen": {}, "feverUntil": 0.0}

func _save() -> void:
	if S == null or autoplay:
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		var copy: Dictionary = S.duplicate(true)
		copy.feverUntil = 0.0
		f.store_string(JSON.stringify(copy))

func _load_save():
	if not FileAccess.file_exists(SAVE_PATH):
		return null
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	var o = JSON.parse_string(f.get_as_text())
	if not (o is Dictionary):
		return null
	var fr := _fresh_state()
	for k in fr:
		if not o.has(k):
			o[k] = fr[k]
	return o

# ════════════════════════════════════════════════
#  계산 (원본 stats · needMet · needPct · zoneW …)
# ════════════════════════════════════════════════
func gear_lv(id: String) -> int:
	return int(S.gear.get(id, 0))

func rec_lv(id: String) -> int:
	return int(S.rec.get(id, 0))

func stats(rec_id: String) -> Dictionary:
	var r: Dictionary = G.REC[rec_id]
	var lv := rec_lv(rec_id)
	return {"taste": int(r.s[0]) + lv * 6 + gear_lv("beans") * 7,
		"aroma": int(r.s[1]) + lv * 5 + gear_lv("machine") * 7,
		"visual": int(r.s[2]) + lv * 4 + gear_lv("decor") * 6,
		"skill": int(r.s[3]) + lv * 5 + gear_lv("grinder") * 7}

func rec_cost(id: String) -> int:
	return 45 + rec_lv(id) * 30

func gear_cost(id: String) -> int:
	for g in G.GEAR:
		if g.id == id:
			return int(g.cost) + gear_lv(id) * 55
	return 9999

func chapter() -> Dictionary:
	return G.CHAPTERS[int(S.ch)]

func boss_rec() -> String:
	return chapter().rec

func base_unlocked(id: String) -> bool:
	return S.unlocked.base.has(id)

func top_unlocked(id: String) -> bool:
	return S.unlocked.top.has(id)

func rec_available(id: String) -> bool:
	var r: Dictionary = G.REC[id]
	if r.get("boss", 0):
		return id == boss_rec()
	return base_unlocked(r.base) and (r.top == "none" or top_unlocked(r.top))

func _base_name(id: String) -> String:
	for b in G.BASES:
		if b.id == id:
			return b.n
	return id

func _top_name(id: String) -> String:
	for t in G.TOPS:
		if t.id == id:
			return t.n
	return id

func missing_ing(ch_idx := -1) -> Array:
	var c: Dictionary = G.CHAPTERS[int(S.ch) if ch_idx < 0 else ch_idx]
	var r: Dictionary = G.REC[c.rec]
	var m := []
	if not base_unlocked(r.base):
		m.append(_base_name(r.base))
	if r.top != "none" and not top_unlocked(r.top):
		m.append(_top_name(r.top))
	return m

func need_met(ch_idx := -1) -> bool:
	var c: Dictionary = G.CHAPTERS[int(S.ch) if ch_idx < 0 else ch_idx]
	var st := stats(c.rec)
	for k in DATA.STATKEY:
		if st[k] < int(c.need[k]):
			return false
	return missing_ing(ch_idx).is_empty()

func need_pct(c = null) -> float:
	if c == null:
		c = chapter()
	var st := stats(c.rec)
	var p := 1.0
	for k in DATA.STATKEY:
		p = minf(p, float(st[k]) / float(c.need[k]))
	if not missing_ing(G.CHAPTERS.find(c)).is_empty():
		p = minf(p, 0.4)
	return clampf(p, 0, 1)

func tip_bonus() -> float:
	return 1.0 + gear_lv("decor") * 0.04

func pat_bonus() -> float:
	return 1.0 + gear_lv("decor") * 0.05

func zone_w() -> float:
	return float(G.BAL.zoneBase) + gear_lv("grinder") * 0.012 + gear_lv("machine") * 0.008 + rec_lv(boss_rec()) * 0.002

func fever_on() -> bool:
	return S != null and now() < float(S.get("feverUntil", 0.0))

func sd_mul(p: float) -> float:
	return 0.45 + 0.75 * clampf(p, 0, 1)

func sd_outlook(p: float) -> Dictionary:
	var m := sd_mul(p)
	var s: float = G.BAL.gradePts.S * m
	var a: float = G.BAL.gradePts.A * m
	var need: float = G.BAL.sdNeed
	if s * 3 < need:
		return {"m": m, "c": BAD, "t": "S×3 불가"}
	if s * 2 + a < need:
		return {"m": m, "c": GOLD, "t": "S×3 필요"}
	if s + a * 2 < need:
		return {"m": m, "c": MINT, "t": "S×2 + A"}
	return {"m": m, "c": MINT, "t": "A×3 OK"}

# ════════════════════════════════════════════════
#  작은 부품
# ════════════════════════════════════════════════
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
	if w > 0 or h > 0:
		r.custom_minimum_size = Vector2(w, h)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r

func _bar(col: Color, h := 12) -> ProgressBar:
	var p := ProgressBar.new()
	p.show_percentage = false
	p.max_value = 100
	p.custom_minimum_size = Vector2(0, h)
	p.add_theme_stylebox_override("background", _box(Color(0.9, 0.86, 0.8), int(h / 2)))
	var f := _box(col, int(h / 2))
	f.content_margin_top = 0
	f.content_margin_bottom = 0
	p.add_theme_stylebox_override("fill", f)
	return p

func _pill_panel(c := Color(1, 0.98, 0.94, 0.92)) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _box(c, 22))
	return p

func _pill(text: String, icon := "", expand := true) -> Label:
	var p := _pill_panel()
	if expand:
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 6)
	p.add_child(h)
	if icon != "":
		h.add_child(_icon(icon))
	var l := _lbl(text, 24)
	h.add_child(l)
	hud_day.add_child(p)
	return l

func _icon(kind: String) -> Control:
	if kind == "cup":
		return _img("res://assets/img/ic_hot.webp", 28, 28)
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
		elif kind == "heart":
			c.draw_circle(Vector2(8, 10), 6.5, BAD)
			c.draw_circle(Vector2(18, 10), 6.5, BAD)
			c.draw_colored_polygon(PackedVector2Array([Vector2(2, 12), Vector2(24, 12), Vector2(13, 24)]), BAD)
		else:
			c.draw_circle(o, 12, INK)
			c.draw_circle(o, 9.5, Color.WHITE)
			c.draw_line(o, o + Vector2(0, -7), INK, 2.5)
			c.draw_line(o, o + Vector2(5, 2), INK, 2.5))
	return c

func _flame(k := 1.0) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(16, 26) * k
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(func():
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2(k, k))
		var pts := PackedVector2Array([Vector2(8, 2), Vector2(15, 16), Vector2(12, 24), Vector2(4, 24), Vector2(1, 16)])
		c.draw_colored_polygon(pts, Color("#F07A3A"))
		c.draw_colored_polygon(PackedVector2Array([Vector2(8, 11), Vector2(11, 19), Vector2(8, 24), Vector2(5, 19)]), Color("#FFD36B")))
	return c

func _av_path(id: String) -> String:
	for b in ["ugeoji", "jelly", "parrot", "sinrin"]:
		if id == b:
			return "res://assets/img/av_%s.webp" % id
	if id in ["psing", "hee"]:
		return "res://assets/av/av_%s.png" % id  # 2026-12-06 확정 일러스트(프싱 A4 · Hee B4)
	return "res://assets/av/av_%s.webp" % id

# ════════════════════════════════════════════════
#  화면 만들기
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
		mc.add_theme_constant_override("margin_" + side, 14)
	add_child(mc)
	game = mc
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 8)
	mc.add_child(col)

	# 1) HUD 첫 줄
	var hud_wrap := Control.new()
	hud_wrap.custom_minimum_size = Vector2(0, 54)
	col.add_child(hud_wrap)
	hud_day = HBoxContainer.new()
	hud_day.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud_day.add_theme_constant_override("separation", 6)
	hud_wrap.add_child(hud_day)
	p_day = _pill("1장 1일", "", false)
	p_clock = _pill("09:00", "clock")
	p_gold = _pill("0", "coin")
	p_combo = _pill("× 0", "flame")
	var pause := _btn("Ⅱ", 24, Color(1, 0.98, 0.94, 0.92), INK)
	pause.text = ""
	pause.custom_minimum_size = Vector2(54, 0)
	var pz := Control.new()
	pz.set_anchors_preset(Control.PRESET_FULL_RECT)
	pz.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pz.draw.connect(func():
		var cx := pz.size.x * 0.5
		var cy := pz.size.y * 0.5
		pz.draw_rect(Rect2(cx - 9, cy - 10, 6, 20), INK)
		pz.draw_rect(Rect2(cx + 3, cy - 10, 6, 20), INK))
	pause.add_child(pz)
	pause.pressed.connect(_show_pause)
	hud_day.add_child(pause)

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
	var gp := _pill_panel()
	gp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var gwrap := Control.new()
	gp.add_child(gwrap)
	sd_gauge = _bar(ACC, 30)
	sd_gauge.set_anchors_preset(Control.PRESET_FULL_RECT)
	gwrap.add_child(sd_gauge)
	sd_gauge_lbl = _lbl("0 / 100", 22, INK)
	sd_gauge_lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
	sd_gauge_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sd_gauge_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	gwrap.add_child(sd_gauge_lbl)
	hud_sd.add_child(gp)
	for i in 3:
		var sp := _pill_panel()
		var sl := _lbl("·", 26, SUB)
		sl.custom_minimum_size = Vector2(44, 0)
		sl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		sp.add_child(sl)
		hud_sd.add_child(sp)
		sd_slots.append(sl)

	# 2) HUD 둘째 줄: 멘탈 · 피버 · 오늘의 사건 · 보스 D-day
	row2 = HBoxContainer.new()
	row2.add_theme_constant_override("separation", 6)
	row2.custom_minimum_size = Vector2(0, 46)
	col.add_child(row2)
	var mp := _pill_panel()
	mp.custom_minimum_size = Vector2(150, 0)
	var mh := HBoxContainer.new()
	mh.add_theme_constant_override("separation", 6)
	mp.add_child(mh)
	mh.add_child(_icon("heart"))
	var mv := VBoxContainer.new()
	mv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mv.alignment = BoxContainer.ALIGNMENT_CENTER
	mv.add_theme_constant_override("separation", 4)
	mental_bar = _bar(BAD, 10)
	mv.add_child(mental_bar)
	fever_bar = _bar(Color("#F2A33A"), 6)
	mv.add_child(fever_bar)
	mh.add_child(mv)
	row2.add_child(mp)
	evt_badge = _pill_panel()
	evt_badge.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var eh := HBoxContainer.new()
	eh.add_theme_constant_override("separation", 6)
	evt_badge.add_child(eh)
	evt_ic = _lbl("", 20, ACC)
	eh.add_child(evt_ic)
	var ev := VBoxContainer.new()
	ev.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ev.add_theme_constant_override("separation", 2)
	evt_tx = _lbl("", 18, INK)
	evt_tx.clip_text = true
	ev.add_child(evt_tx)
	evt_bar = _bar(MINT, 6)
	ev.add_child(evt_bar)
	eh.add_child(ev)
	row2.add_child(evt_badge)
	boss_chip = _pill_panel()
	boss_chip.custom_minimum_size = Vector2(170, 0)
	var bh := HBoxContainer.new()
	bh.add_theme_constant_override("separation", 6)
	boss_chip.add_child(bh)
	boss_av = _img("", 30, 30)
	bh.add_child(boss_av)
	var bv := VBoxContainer.new()
	bv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bv.add_theme_constant_override("separation", 2)
	boss_d = _lbl("D-14", 18, INK)
	bv.add_child(boss_d)
	boss_prog = _bar(ACC, 6)
	bv.add_child(boss_prog)
	bh.add_child(bv)
	row2.add_child(boss_chip)

	# 3) 아리 얼굴 + 맛장유 + 손님 주문
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	top.custom_minimum_size = Vector2(0, 200)
	col.add_child(top)
	var ari_col := VBoxContainer.new()
	ari_col.custom_minimum_size = Vector2(190, 0)
	ari_col.add_theme_constant_override("separation", 4)
	top.add_child(ari_col)
	var ari_wrap := Control.new()
	ari_wrap.custom_minimum_size = Vector2(190, 150)
	ari_col.add_child(ari_wrap)
	var ari_frame := PanelContainer.new()
	var af := _box(CREAM, 75, Color.WHITE, 5)
	af.content_margin_left = 4
	af.content_margin_right = 4
	af.content_margin_top = 4
	af.content_margin_bottom = 4
	ari_frame.add_theme_stylebox_override("panel", af)
	ari_frame.size = Vector2(150, 150)
	ari_frame.position = Vector2(0, 0)
	ari_frame.clip_contents = true
	ari_frame.mouse_filter = Control.MOUSE_FILTER_STOP
	ari_frame.gui_input.connect(func(e):
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			_ari_tapped())
	ari_img = _img("res://assets/img/av_ari.webp")
	ari_frame.add_child(ari_img)
	ari_wrap.add_child(ari_frame)
	cat_btn = TextureButton.new()
	cat_btn.texture_normal = tex("res://assets/img/av_cat.webp")
	cat_btn.ignore_texture_size = true
	cat_btn.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
	cat_btn.size = Vector2(70, 70)
	cat_btn.position = Vector2(118, 86)
	cat_btn.pressed.connect(_pet_cat)
	ari_wrap.add_child(cat_btn)
	ari_bubble = PanelContainer.new()
	ari_bubble.add_theme_stylebox_override("panel", _box(Color(1, 1, 1, 0.95), 16))
	ari_say = _lbl("", 18, INK, false)
	ari_say.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	ari_say.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ari_bubble.add_child(ari_say)
	ari_bubble.modulate.a = 0.0
	ari_col.add_child(ari_bubble)

	guest_panel = PanelContainer.new()
	guest_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	guest_panel.add_theme_stylebox_override("panel", _box(PANEL, 24))
	top.add_child(guest_panel)
	var gcol := VBoxContainer.new()
	gcol.add_theme_constant_override("separation", 6)
	guest_panel.add_child(gcol)
	var grow := HBoxContainer.new()
	grow.add_theme_constant_override("separation", 10)
	gcol.add_child(grow)
	guest_av = _img("", 88, 88)
	grow.add_child(guest_av)
	var gr := VBoxContainer.new()
	gr.add_theme_constant_override("separation", 4)
	gr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grow.add_child(gr)
	guest_name = _lbl("", 19, SUB, false)
	guest_name.clip_text = true
	gr.add_child(guest_name)
	# 레시피 재료 줄은 손님 칸이 아니라 큰 띠(ord_wrap)로 따로 — 위치는 배치 시안(A·B)이 정한다
	ord_wrap = PanelContainer.new()
	var ows := _box(Color(1, 0.98, 0.94, 0.94), 22, Color.WHITE, 4)
	ows.content_margin_left = 10
	ows.content_margin_right = 10
	ows.content_margin_top = 8
	ows.content_margin_bottom = 8
	ows.shadow_color = Color(0, 0, 0, 0.18)
	ows.shadow_size = 8
	ord_wrap.add_theme_stylebox_override("panel", ows)
	ord_wrap.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	ord_wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	order_row = HBoxContainer.new()
	order_row.add_theme_constant_override("separation", 8)
	order_row.alignment = BoxContainer.ALIGNMENT_CENTER
	order_row.custom_minimum_size = Vector2(0, ORD_SZ + 8)
	ord_wrap.add_child(order_row)
	cond_tag = _lbl("", 19, Color.WHITE)
	var ct := PanelContainer.new()
	var cts := _box(ACC, 12)
	cts.content_margin_top = 2
	cts.content_margin_bottom = 2
	ct.add_theme_stylebox_override("panel", cts)
	ct.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	ct.add_child(cond_tag)
	gr.add_child(ct)
	cond_tag.set_meta("panel", ct)
	pat_bar = _bar(MINT, 14)
	gcol.add_child(pat_bar)
	queue_row = HBoxContainer.new()
	queue_row.add_theme_constant_override("separation", 6)
	queue_row.custom_minimum_size = Vector2(0, 40)
	gcol.add_child(queue_row)

	# 4) 머신 + 컵 (B 시안의 주인공)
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
	machine.custom_minimum_size = Vector2(280, 170)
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
	# 추출기 양옆: 아리(왼쪽) · 맛장유(오른쪽) 일러스트가 상황마다 호들갑
	var mrow := HBoxContainer.new()
	mrow.add_theme_constant_override("separation", 0)
	stage.add_child(mrow)
	ari_slot = Control.new()
	ari_slot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ari_slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mrow.add_child(ari_slot)
	mrow.add_child(mframe)
	cat_slot = Control.new()
	cat_slot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cat_slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mrow.add_child(cat_slot)
	big_ari = TextureRect.new()
	big_ari.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	big_ari.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	big_ari.mouse_filter = Control.MOUSE_FILTER_STOP
	big_ari.gui_input.connect(func(e):
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			_ari_tapped())
	ari_slot.add_child(big_ari)
	ari_wrap.remove_child(cat_btn)
	cat_btn.texture_normal = tex("res://assets/img/vn_cat.webp")
	cat_slot.add_child(cat_btn)
	ari_col.remove_child(ari_bubble)
	ari_slot.add_child(ari_bubble)
	ari_bubble.custom_minimum_size = Vector2(200, 0)
	ari_bubble.z_index = 5
	ari_col.visible = false
	top.custom_minimum_size = Vector2(0, 0)
	ari_slot.resized.connect(_place_chars)
	cat_slot.resized.connect(_place_chars)
	stage_box = stage
	col_box = col
	cup_view = CupView.new()
	cup_view.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cup_view.custom_minimum_size = Vector2(0, 220)
	cup_view.pressed_down.connect(_hold_start)
	cup_view.released.connect(_hold_end)
	stage.add_child(cup_view)
	metric = _lbl("", 24, INK)
	var mtp := PanelContainer.new()
	mtp.add_theme_stylebox_override("panel", _box(Color(1, 1, 1, 0.85), 14))
	mtp.add_child(metric)
	mtp.position = Vector2(6, 6)
	mtp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cup_view.add_child(mtp)
	metric.set_meta("panel", mtp)
	# 진상 영수증 — 컵 옆에 붙은 감열지. 담은 줄은 흐리게, 지금 담을 줄은 강조, NO 줄은 빨강
	receipt = PanelContainer.new()
	var rs := _box(Color("#FFFDF6"), 6, Color(0.82, 0.78, 0.7), 2)
	rs.shadow_color = Color(0, 0, 0, 0.25)
	rs.shadow_size = 8
	rs.content_margin_left = 14
	rs.content_margin_right = 14
	receipt.add_theme_stylebox_override("panel", rs)
	receipt.custom_minimum_size = Vector2(250, 0)
	receipt.rotation = 0.03
	receipt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	receipt.visible = false
	receipt_list = VBoxContainer.new()
	receipt_list.add_theme_constant_override("separation", 2)
	receipt.add_child(receipt_list)
	cup_view.add_child(receipt)

	# 5) 조리대 (불 세기 · 공정 · 재료 · 꾹)
	var bench := PanelContainer.new()
	bench.add_theme_stylebox_override("panel", _box(Color(1, 0.98, 0.94, 0.96), 28))
	col.add_child(bench)
	var bwrap := Control.new()
	bwrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bench.add_child(bwrap)
	var bcol := VBoxContainer.new()
	bcol.add_theme_constant_override("separation", 8)
	bench.add_child(bcol)
	var hrow := HBoxContainer.new()
	hrow.add_theme_constant_override("separation", 8)
	bcol.add_child(hrow)
	for i in [1, 2, 3]:
		var hb := _btn(["", "약", "중", "강"][i], 26, Color(0.85, 0.8, 0.74), INK)
		hb.custom_minimum_size = Vector2(0, 58)
		hb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.pressed.connect(_set_heat.bind(i))
		var flames := HBoxContainer.new()
		flames.mouse_filter = Control.MOUSE_FILTER_IGNORE
		flames.alignment = BoxContainer.ALIGNMENT_END
		flames.set_anchors_preset(Control.PRESET_FULL_RECT)
		flames.offset_right = -12
		for k in i:
			flames.add_child(_flame())
		hb.add_child(flames)
		hrow.add_child(hb)
		heat_btns.append(hb)
	prep_btn = _btn("탬핑", 22, Color("#8C6A52"))
	prep_btn.custom_minimum_size = Vector2(130, 58)
	prep_btn.gui_input.connect(_prep_input)
	# 꾹 누르는 세기 막대(버튼 아래쪽 띠): 어두운 바탕 · 초록 목표 구간 · 차오르는 막대
	var track := Control.new()
	track.mouse_filter = Control.MOUSE_FILTER_IGNORE
	track.anchor_top = 1.0
	track.anchor_right = 1.0
	track.anchor_bottom = 1.0
	track.offset_left = 16
	track.offset_right = -16
	track.offset_top = -13
	track.offset_bottom = -7
	prep_btn.add_child(track)
	for k in 3:
		var rr := ColorRect.new()
		rr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		rr.anchor_bottom = 1.0
		if k == 0:
			rr.color = Color(0, 0, 0, 0.25)
			rr.anchor_right = 1.0
		elif k == 1:
			rr.color = Color(MINT.r, MINT.g, MINT.b, 0.55)
			rr.anchor_left = DATA.TAMP_BAND.x
			rr.anchor_right = DATA.TAMP_BAND.y
		else:
			rr.anchor_right = 0.0
			prep_btn.set_meta("fill", rr)
		track.add_child(rr)
	hrow.add_child(prep_btn)
	var crow := HBoxContainer.new()
	crow.add_theme_constant_override("separation", 6)
	bcol.add_child(crow)
	chip_row2 = HBoxContainer.new()
	chip_row2.add_theme_constant_override("separation", 6)
	chip_row2.visible = false
	bcol.add_child(chip_row2)
	for i in 12:
		if i == 6:
			crow = chip_row2
		var cb := _btn("", 18, Color(1, 1, 1), INK)
		cb.custom_minimum_size = Vector2(0, 106)
		cb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cb.add_theme_stylebox_override("normal", _box(Color.WHITE, 18, Color(0.88, 0.83, 0.76), 3))
		cb.add_theme_stylebox_override("hover", _box(Color.WHITE, 18, MINT, 3))
		var v := VBoxContainer.new()
		v.set_anchors_preset(Control.PRESET_FULL_RECT)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		var ic := _img("", 60, 60)
		v.add_child(ic)
		var nl := _lbl("", 18, INK)
		nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(nl)
		cb.add_child(v)
		cb.set_meta("ic", ic)
		cb.set_meta("nl", nl)
		cb.pressed.connect(_chip_pressed.bind(i))
		crow.add_child(cb)
		chip_btns.append(cb)
	hold_btn = HoldPad.new()
	hold_btn.add_theme_stylebox_override("panel", _box(ACC, 24))
	hold_btn.custom_minimum_size = Vector2(0, 98)
	var hl := _lbl("꾹", 40, Color.WHITE)
	hl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hold_btn.add_child(hl)
	hold_btn.pressed_down.connect(_hold_start)
	hold_btn.released.connect(_hold_end)
	bcol.add_child(hold_btn)
	hold_btn.enabled = false
	# 맛장유가 드러누우면 조리대를 덮는다 — 두 번 쓰다듬어 비키게
	cat_block = Control.new()
	cat_block.set_anchors_preset(Control.PRESET_FULL_RECT)
	cat_block.visible = false
	cat_block.mouse_filter = Control.MOUSE_FILTER_STOP
	var cbd := ColorRect.new()
	cbd.color = Color(0.2, 0.14, 0.1, 0.35)
	cbd.set_anchors_preset(Control.PRESET_FULL_RECT)
	cbd.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cat_block.add_child(cbd)
	var cbi := _img("res://assets/img/vn_cat_flat.webp")
	set_anim(cbi, "vn_cat_flat")
	cbi.set_anchors_preset(Control.PRESET_FULL_RECT)
	cat_block.add_child(cbi)
	cat_block.set_meta("img", cbi)
	cat_block.gui_input.connect(func(e):
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			_pet_cat_block())
	bwrap.add_child(cat_block)
	bench.move_child(bwrap, -1)  # 맛장유는 조리대 버튼들 위에 — 아래 있으면 터치를 버튼이 가로챈다

	fx = Control.new()
	fx.set_anchors_preset(Control.PRESET_FULL_RECT)
	fx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fx)
	toast_box = PanelContainer.new()
	toast_box.add_theme_stylebox_override("panel", _box(Color(0.23, 0.16, 0.13, 0.88), 20))
	toast_box.set_anchors_preset(Control.PRESET_CENTER_TOP)
	toast_box.offset_top = 130
	toast_box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toast_box.modulate.a = 0.0
	toast_lbl = _lbl("", 22, Color.WHITE)
	toast_box.add_child(toast_lbl)
	add_child(toast_box)
	overlay = Control.new()
	overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(overlay)
	vn = VNScript.new()
	add_child(vn)
	vn.setup(self, G.WHO)
	fxs = FxScript.new()
	add_child(fxs)
	var fx_top := Control.new()
	fx_top.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fx_top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fx_top)
	fxs.setup(self, fx_top)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--fx="):
			fxs.style = a.substr(5)

# ════════════════════════════════════════════════
#  오버레이 카드
# ════════════════════════════════════════════════
func _clear_overlay() -> void:
	for c in overlay.get_children():
		c.queue_free()
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _card(width := 620) -> VBoxContainer:
	_clear_overlay()
	overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.12, 0.08, 0.06, 0.6)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.add_child(dim)
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.add_child(cc)
	var p := PanelContainer.new()
	var sb := _box(CREAM, 34)
	sb.content_margin_left = 28
	sb.content_margin_right = 28
	sb.content_margin_top = 26
	sb.content_margin_bottom = 26
	p.add_theme_stylebox_override("panel", sb)
	p.custom_minimum_size = Vector2(width, 0)
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	p.add_child(v)
	p.modulate.a = 0.0
	p.scale = Vector2(0.94, 0.94)
	p.resized.connect(func(): p.pivot_offset = p.size * 0.5)
	var tw := create_tween()
	tw.tween_property(p, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(p, "modulate:a", 1.0, 0.15)
	return v

func _center(l: Control) -> Control:
	if l is Label:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	else:
		l.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return l

func _row(btns: Array) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	for b in btns:
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		if b.custom_minimum_size.y < 80:
			b.custom_minimum_size.y = 86
		h.add_child(b)
	return h

# 스탯 4줄 — 막대 + 목표선 + 수치
func _need_rows(c: Dictionary) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	var st := stats(c.rec)
	for k in DATA.STATKEY:
		var val: int = st[k]
		var n: int = int(c.need[k])
		var ok := val >= n
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 10)
		var nl := _lbl(DATA.STATN[k], 22, SUB)
		nl.custom_minimum_size = Vector2(76, 0)
		h.add_child(nl)
		var b := _bar(MINT if ok else GOLD, 18)
		b.max_value = maxf(val, n)
		b.value = val
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var mark := Control.new()
		mark.set_anchors_preset(Control.PRESET_FULL_RECT)
		mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
		mark.draw.connect(func():
			var x := mark.size.x * float(n) / float(maxi(val, n))
			mark.draw_line(Vector2(x, -4), Vector2(x, mark.size.y + 4), INK, 3.0))
		b.add_child(mark)
		h.add_child(b)
		var vl := _lbl(("%d ✓" if ok else "%d/" + str(n)) % val if ok else "%d/%d" % [val, n], 22, MINT if ok else INK)
		vl.text = ("%d" % val) if ok else ("%d/%d" % [val, n])
		vl.custom_minimum_size = Vector2(96, 0)
		vl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		h.add_child(vl)
		v.add_child(h)
	var ol := sd_outlook(need_pct(c))
	var op := PanelContainer.new()
	op.add_theme_stylebox_override("panel", _box(Color(ol.c, 0.15), 14, ol.c, 2))
	var ot := _lbl("×%.2f · %s" % [ol.m, ol.t], 22, ol.c)
	ot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	op.add_child(ot)
	v.add_child(op)
	return v

func _show_locked() -> void:
	screen = "locked"
	game.visible = false
	var v := _card()
	v.add_child(_center(_img("res://assets/img/ic_hot.webp", 0, 96)))
	v.add_child(_center(_lbl("아리의 카페", 40)))
	v.add_child(_center(_lbl("사장님 전용 · 준비 중", 26, SUB, false)))

func _show_title() -> void:
	screen = "title"
	game.visible = false
	snd.music(false)
	bg.texture = tex("res://assets/img/bg_title.webp")
	_clear_overlay()
	overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_END
	v.add_theme_constant_override("separation", 16)
	overlay.add_child(v)
	var ari := _img("res://assets/img/vn_ari_laugh.webp")
	set_anim(ari, "vn_ari_laugh")
	ari.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(ari)
	var t := _lbl("두근두근! 아리의 카페 챌린지", 42, INK)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_color_override("font_outline_color", Color.WHITE)
	t.add_theme_constant_override("outline_size", 14)
	v.add_child(t)
	var sv = _load_save()
	var has_save: bool = sv != null and sv.get("ended") != "clear"
	var go := _btn("이어하기" if has_save else "영업 시작", 34, ACC)
	go.custom_minimum_size = Vector2(380, 92)
	go.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	go.pressed.connect(_continue_game if has_save else _new_game)
	v.add_child(go)
	if has_save:
		var info := _lbl("%d장 · %d일차 · %sG" % [int(sv.ch) + 1, int(sv.day), fmt(sv.gold)], 22, SUB)
		info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		info.add_theme_color_override("font_outline_color", Color.WHITE)
		info.add_theme_constant_override("outline_size", 8)
		v.add_child(info)
		var nw := _btn("처음부터", 26, Color(1, 1, 1, 0.9), INK)
		nw.custom_minimum_size = Vector2(260, 70)
		nw.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		nw.pressed.connect(_new_game)
		v.add_child(nw)
	var pad := Control.new()
	pad.custom_minimum_size = Vector2(0, 50)
	v.add_child(pad)
	_js_title(has_save, ("%d장 · %d일차" % [int(sv.ch) + 1, int(sv.day)]) if has_save else "")

# 웹 키아트 첫 화면(keyart.js)의 시작 버튼이 고닷 타이틀을 건너뛰고 바로 들어오게 하는 다리
var _js_go_cb = null
func _js_title(has_save: bool, info: String) -> void:
	if not OS.has_feature("web"):
		return
	if _js_go_cb == null:
		_js_go_cb = JavaScriptBridge.create_callback(_on_js_go)
	var w = JavaScriptBridge.get_interface("window")
	w.aricafe_go = _js_go_cb
	JavaScriptBridge.eval("window.aricafe_title = %s;" % JSON.stringify({"save": has_save, "info": info}))

func _on_js_go(args: Array) -> void:
	if screen != "title":
		return
	var sv = _load_save()
	var has_save: bool = sv != null and sv.get("ended") != "clear"
	if has_save and not (args.size() > 0 and str(args[0]) == "new"):
		_continue_game()
	else:
		_new_game()

func _fx_preview() -> void:
	var c: Dictionary = G.CHAPTERS[0]
	var mid := size * Vector2(0.5, 0.45)
	var dummy := Control.new()
	dummy.size = Vector2(200, 260)
	dummy.position = mid - dummy.size * 0.5
	fx.add_child(dummy)
	snd.play("perfect")
	fxs.perfect(mid, dummy)
	get_tree().create_timer(0.9).timeout.connect(func():
		snd.play("fever")
		fxs.preview = true
		fxs.fever_start())
	get_tree().create_timer(3.2).timeout.connect(func():
		fxs.fever_stop()
		fxs.preview = false
		dummy.queue_free()
		fxs.boss_cutin(c.boss, c.bn, c.menu, func(): pass))

func _show_pause() -> void:
	if SD != null or screen != "day":
		return
	paused = true
	snd.play("tap")
	var v := _card(520)
	v.add_child(_center(_lbl("일시정지", 36)))
	var mute := _btn("소리 끄기" if not snd.muted else "소리 켜기", 26, Color(0.85, 0.8, 0.74), INK)
	mute.custom_minimum_size = Vector2(0, 76)
	mute.pressed.connect(func():
		snd.muted = not snd.muted
		snd.music(not snd.muted)
		mute.text = "소리 끄기" if not snd.muted else "소리 켜기")
	v.add_child(mute)
	var resume := _btn("계속", 30, ACC)
	resume.pressed.connect(func(): paused = false; _clear_overlay())
	var home := _btn("타이틀", 26, Color(0.85, 0.8, 0.74), INK)
	home.pressed.connect(func():
		paused = false
		_save()
		D = null
		cur = null
		_show_title())
	v.add_child(_row([home, resume]))

func _toast(t: String) -> void:
	toast_lbl.text = t
	toast_box.reset_size()
	toast_box.position.x = (size.x - toast_box.size.x) * 0.5
	toast_box.modulate.a = 1.0
	toast_hide_at = now() + 1.9

# ════════════════════════════════════════════════
#  게임 흐름 — 새 게임 · 장 시작 · 보스 소개
# ════════════════════════════════════════════════
func _vn(scene_id_or_dict, end_cb: Callable, choice_cb := Callable()) -> void:
	var sc: Dictionary = scene_id_or_dict if scene_id_or_dict is Dictionary else G.STORY.get(scene_id_or_dict, {})
	if sc.is_empty():
		end_cb.call()
		return
	screen = "vn"
	snd.music(true)
	vn.play(sc, end_cb, choice_cb)

func _new_game() -> void:
	snd.play("start")
	S = _fresh_state()
	D = null
	cur = null
	SD = null
	_clear_overlay()
	if jump_ch >= 0:
		S.ch = jump_ch
		S.gold = 3000
		S.vn[G.CHAPTERS[jump_ch].story.open] = 1
		_start_chapter(jump_ch, true)
		if jump_day > 0:
			S.day = jump_day
		return
	_vn("prologue", func(): _start_chapter(0))
	_save()

func _continue_game() -> void:
	var s = _load_save()
	if s == null:
		_new_game()
		return
	S = s
	S.day = clampi(int(S.day), 1, 14)
	S.combo = 0
	_clear_overlay()
	snd.music(true)
	_boss_intro()

func _start_chapter(i: int, no_bonus := false) -> void:
	S.ch = i
	S.day = 1
	S.combo = 0
	if not no_bonus:
		S.gold += 300
	if not S.rec.has(boss_rec()):
		S.rec[boss_rec()] = 0
	var open_id: String = chapter().story.open
	if not S.vn.has(open_id):
		S.vn[open_id] = 1
		_save()
		_vn(open_id, _boss_intro)
		return
	_boss_intro()
	_save()

func _boss_intro() -> void:
	screen = "bossintro"
	game.visible = true
	bg.texture = tex("res://assets/img/bg_cafe.webp")
	_render_all()
	snd.music(true)
	snd.play("boss")
	snd.voice("boss")
	var c := chapter()
	var v := _card()
	v.add_child(_center(_lbl("CHAPTER %d · 보스" % (int(S.ch) + 1), 24, ACC)))
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 14)
	var im := _img("res://assets/img/vn_%s.webp" % c.boss, 200, 280)
	set_anim(im, "vn_%s" % c.boss)
	hb.add_child(im)
	var info := VBoxContainer.new()
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.alignment = BoxContainer.ALIGNMENT_CENTER
	info.add_theme_constant_override("separation", 8)
	info.add_child(_lbl(c.bn, 34))
	var mn := _lbl("「%s」" % c.menu, 24, INK, false)
	mn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_child(mn)
	var q := _lbl(c.intro, 21, SUB, false)
	q.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_child(q)
	var tags := HBoxContainer.new()
	tags.add_theme_constant_override("separation", 8)
	for t in ["D-%d" % maxi(0, 14 - int(S.day) + 1), "3잔", "합격 100"]:
		var tp := PanelContainer.new()
		tp.add_theme_stylebox_override("panel", _box(Color.WHITE, 14))
		tp.add_child(_lbl(t, 20, INK))
		tags.add_child(tp)
	info.add_child(tags)
	hb.add_child(info)
	v.add_child(hb)
	# 필요 재료 (원두 · 토핑)
	var r: Dictionary = G.REC[c.rec]
	var ing := HBoxContainer.new()
	ing.alignment = BoxContainer.ALIGNMENT_CENTER
	ing.add_theme_constant_override("separation", 10)
	for id in r.seq:
		var p := PanelContainer.new()
		var have := true
		if id == r.base:
			have = base_unlocked(id)
		elif id == r.top:
			have = top_unlocked(id)
		p.add_theme_stylebox_override("panel", _box(Color.WHITE if have else Color(1, 0.9, 0.88), 14, MINT if have else BAD, 3))
		var pv := VBoxContainer.new()
		pv.add_child(_img("res://assets/img/ic_%s.webp" % G.ING[id].ic, 52, 52))
		var pl := _lbl(G.ING[id].n if have else "미수급", 16, INK if have else BAD)
		pl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		pv.add_child(pl)
		p.add_child(pv)
		ing.add_child(p)
	v.add_child(ing)
	v.add_child(_need_rows(c))
	var go := _btn("영업 시작" if int(S.day) < 14 or not need_met() else "영업 시작", 32, ACC)
	go.pressed.connect(func(): snd.play("tap"); _clear_overlay(); _start_day())
	var grow := _btn("성장", 28, Color(0.85, 0.8, 0.74), INK)
	grow.pressed.connect(func(): _show_grow(_boss_intro))
	v.add_child(_row([grow, go]))

# ════════════════════════════════════════════════
#  하루 영업
# ════════════════════════════════════════════════
func _fresh_evt_stats() -> Dictionary:
	return {"cond": {}, "perfect": 0, "s": 0, "prep": 0, "c": 0, "served": 0, "maxCombo": 0}

func _start_day(silent := false) -> void:
	screen = "day"
	game.visible = true
	bg.texture = tex("res://assets/img/bg_cafe.webp")
	SD = null
	hud_day.visible = true
	hud_sd.visible = false
	row2.visible = true
	pat_bar.visible = true
	var c := chapter()
	var count: int = int(c.pace.count) + mini(3, int(S.day) / 5)
	var rush: bool = int(S.day) % 5 == 0
	if rush:
		count += 1
	D = {"clock": 540.0, "total": count, "left": count, "served": 0, "revenue": 0,
		"grades": {"S": 0, "A": 0, "B": 0, "C": 0}, "misses": 0, "rush": rush,
		"queue": [], "active": null, "lastWho": "", "spawn_t": 0.0, "next_spawn": 2.6,
		"catNext": now() + 11.0 + rng.randf_range(0, 5), "catBlock": null, "discount": 0, "feverCount": 0,
		"ev": null, "evt": "", "mission": null, "evst": _fresh_evt_stats(), "running": false,
		"spawnN": 0, "jinAt": []}
	# 진상 손님 순번 — 첫 손님은 빼고 그날 손님 중 무작위 자리에
	var jn := mini(_jin_count(), count - 1)
	var slots := range(1, count)
	slots.shuffle()
	D.jinAt = slots.slice(0, maxi(0, jn))
	if "--jin" in OS.get_cmdline_user_args():
		D.jinAt = range(0, count + 6)
	cur = null
	S.combo = 0
	D.queue.append(_new_cust())
	D.queue.append(_new_cust())
	_next_customer(true)
	_render_all()
	snd.music(true)
	if rush:
		_toast("RUSH")
		_floaty("RUSH!", Vector2(size.x * 0.5, size.y * 0.3), ACC, 64)
	if float(S.mental) < 35:
		_ari("neutral", "저… 아직 할 수 있어요.")
		snd.voice("low")
	if not silent and not (int(S.ch) == 0 and int(S.day) == 1):
		_start_event_story()
	else:
		D.running = true
		_flush_order_sound()
	_save()

func _cond_allowed(cond: String, r: Dictionary) -> bool:
	if cond == "ice3":
		return r.temp != "xice"
	if cond == "plain":
		return r.top != "none"
	if cond in ["microfoam", "extrahot"]:
		return r.temp == "hot" and r.seq.has("milk")
	if cond in ["ristretto", "lungo"]:
		return r.base == "esp"
	return true

func _conds_for(r: Dictionary) -> Array:
	var conds := []
	if r.temp != "xice":
		conds.append("ice3")
	if r.top != "none":
		conds.append("plain")
	if r.temp == "hot" and r.seq.has("milk"):
		conds.append_array(["microfoam", "extrahot"])
	elif r.base == "esp":
		conds.append_array(["ristretto", "lungo"])
	conds.append_array(["perfect", "quick"])
	return conds

# ════════════════════════════════════════════════
#  진상 손님(영수증 폭탄) — 원본 JIN 그대로
#  1장 3일차부터 · 장별 하루 1/2/2/3명 · 담기 7~14회 · 수량 ×2·×3 · NO 줄 1~3개
#  NO 재료를 담으면 최고 B · 성공 보수 ×3·별점 +0.2 · 실패/놓침 별점 −0.3·멘탈 −15
# ════════════════════════════════════════════════
const JIN := {"fromDay": 3, "perDay": [1, 2, 2, 3], "taps": [7, 9, 11, 13], "bans": [1, 2, 2, 3],
	"chips": 12, "patMul": 1.6, "payMul": 3, "starsUp": 0.2, "starsDown": 0.3, "mentalDown": 15}
const JIN_SAY := ["적힌 대로요. 하나라도 틀리면 다시.", "영수증 그대로요. 빼라는 건 빼고요.", "제 주문 좀 길어요. 괜찮죠?", "저번에 틀렸으니까 이번엔 제대로요.", "옵션 다 적어 왔어요. 읽어 보세요."]

func _jin_count() -> int:
	if S == null:
		return 0
	if int(S.ch) == 0 and int(S.day) < int(JIN.fromDay):
		return 0
	return int(JIN.perDay[int(S.ch)])

func _new_cust() -> Dictionary:
	var jin := false
	if D != null:
		jin = (D.jinAt as Array).has(int(D.spawnN))
		D.spawnN = int(D.spawnN) + 1
	return _make_customer(false, jin)

func _jin_line_name(id: String, i: int) -> String:
	var g: Dictionary = G.ING[id]
	if g.kind == "base":
		return g.full + (" 베이스" if i == 0 else " 한 방울")
	if g.kind == "temp":
		return {"hot": "따뜻하게", "ice": "아이스", "xice": "얼음 많이"}[id]
	return {"shot": "샷 추가", "syrup": "시럽", "mat": "맛동산", "whip": "휘핑", "milk": "우유"}.get(id, g.full)

func _make_jin_order(rec: Dictionary) -> Dictionary:
	var ch := int(S.ch)
	var cnt := {}
	var order := []
	var add := func(id: String):
		if not cnt.has(id):
			cnt[id] = 0
			order.append(id)
		cnt[id] += 1
	add.call(rec.base)
	if rng.randf() < 0.5:
		var others: Array = G.BASES.filter(func(b): return b.id != rec.base and b.id != "frappe")
		add.call(pick(others).id)
	add.call(rec.temp)
	if rec.top != "none":
		add.call(rec.top)
	var T: int = int(JIN.taps[ch]) + (1 if rng.randf() < 0.5 else 0)
	var guard := 0
	while guard < 60:
		guard += 1
		var sum := 0
		for k in order:
			sum += int(cnt[k])
		if sum >= T:
			break
		var t: String = pick(["shot", "syrup", "mat", "whip", "milk"])
		if int(cnt.get(t, 0)) < 3:
			add.call(t)
	var free: Array = G.ING.keys().filter(func(x): return not cnt.has(x))
	var prefer: Array = free.filter(func(x): return x in ["hot", "ice", "xice"])
	var rest: Array = free.filter(func(x): return not (x in ["hot", "ice", "xice"]))
	prefer.shuffle()
	rest.shuffle()
	rest.sort_custom(func(a, b): return G.ING[a].kind == "top" and G.ING[b].kind != "top")
	var ban: Array = (prefer.slice(0, 1) + rest).slice(0, int(JIN.bans[ch]))
	var head: Array = order.filter(func(k): return G.ING[k].kind != "top")
	var body: Array = order.filter(func(k): return G.ING[k].kind == "top")
	body.shuffle()
	var lines := []
	var need := []
	for k in head + body:
		lines.append({"id": k, "n": int(cnt[k])})
		for i in int(cnt[k]):
			need.append(k)
	return {"lines": lines, "ban": ban, "need": need, "no": rng.randi_range(1, 98)}

func _jin_after(g: Dictionary, grade: String) -> void:
	var at := Vector2(size.x * 0.5, size.y * 0.3)
	if grade == "S" or grade == "A":
		S.stars = clampf(float(S.stars) + float(JIN.starsUp), 1, 5)
		get_tree().create_timer(0.38).timeout.connect(func(): _floaty("진상 만족 ★+%s" % str(JIN.starsUp), at, MINT, 40))
	elif grade == "C":
		S.stars = clampf(float(S.stars) - float(JIN.starsDown), 1, 5)
		S.mental = clampf(float(S.mental) - float(JIN.mentalDown), 0, 100)
		get_tree().create_timer(0.38).timeout.connect(func(): _floaty("리뷰 테러 ★−%s" % str(JIN.starsDown), at, BAD, 40))
		_toast("%s 별점 테러 · ★−%s · 멘탈 −%d" % [g.who.n, str(JIN.starsDown), int(JIN.mentalDown)])

func _make_customer(is_boss: bool, jin := false) -> Dictionary:
	var pool := []
	for r in G.RECIPES:
		if not r.get("boss", 0) and rec_available(r.id):
			pool.append(r)
	var rec: Dictionary = G.REC[boss_rec()] if is_boss else pick(pool)
	var want := ""
	if not is_boss and D != null and D.mission != null and D.mission.kind == "cond":
		want = D.mission.cond
	if want != "":
		var can := pool.filter(func(r): return _cond_allowed(want, r))
		if not can.is_empty() and not _cond_allowed(want, rec):
			rec = pick(can)
	var cond = pick(_conds_for(rec)) if rng.randf() < 0.4 else null
	if want != "" and rng.randf() < 0.72:
		cond = want
	var who: Dictionary
	if is_boss:
		who = {"id": chapter().boss, "n": chapter().bn}
	else:
		var wp: Array = G.WHO.filter(func(w): return D == null or w.id != D.lastWho)
		who = pick(wp)
	if D != null:
		D.lastWho = who.id
	var ev_pat: float = D.ev.patMul if (D != null and D.ev != null) else 1.0
	var jo = _make_jin_order(rec) if (jin and not is_boss) else null
	if jo != null:
		cond = null
	var base: float = (36.0 if is_boss else 27.0) * pat_bonus() * ev_pat * (float(JIN.patMul) if jo != null else 1.0)
	return {"who": who, "rec": rec.id, "cond": cond, "boss": is_boss, "pat": base, "max": base, "jin": jo}

func _craft_mode(c) -> String:
	if c == null:
		return "extract"
	var r: Dictionary = G.REC[c.rec]
	if r.temp == "hot" and c.need.has("milk"):
		return "steam"
	if r.temp == "ice" or r.temp == "xice":
		return "blend"
	return "extract"

# 🧠 주문표 기억 — 잠깐 보여 주고 가린다. 장이 오를수록 짧고, 연구 Lv 이 오를수록 길다. 1장 1~2일차는 안 가린다.
func _peek(rec_id: String, is_sd: bool) -> float:
	if not is_sd and int(S.ch) == 0 and int(S.day) <= 2:
		return 0.0
	var base: float = ([2.4, 2.0, 1.7, 1.4] if is_sd else [3.4, 2.6, 2.0, 1.6])[int(S.ch)]
	return base + rec_lv(rec_id) * 0.09

func _build_cup(rec_id: String, cond, sd := false, jin = null) -> Dictionary:
	var r: Dictionary = G.REC[rec_id]
	var need: Array = (r.seq as Array).duplicate()
	if cond == "plain" and r.top != "none":
		need = need.filter(func(x): return x != r.top)
	if cond == "ice3":
		need = need.map(func(x): return "ice" if (x == "hot" or x == "xice") else x)
	# 🧊 얼음은 개수로: 아이스 2개 · 얼음 많이(또는 얼음×3) 3개. 「얼음 많이」 칩은 따로 없고 같은 얼음 칩을 여러 번 누른다
	var ice_n := 0
	for x in need:
		if x == "ice" or x == "xice":
			ice_n = 3 if cond == "ice3" else int(DATA.ICE_N[x])
	if ice_n > 0:
		var n2 := []
		for x in need:
			if x == "ice" or x == "xice":
				for _k in ice_n:
					n2.append("ice")
			else:
				n2.append(x)
		need = n2
	if jin != null:
		need = (jin.need as Array).duplicate()
	var pool := []
	for x in need:
		if not pool.has(x):
			pool.append(x)
	if jin != null:
		for x in jin.ban:
			if not pool.has(x):
				pool.append(x)
	var decoys: Array = G.ING.keys().filter(func(x): return not pool.has(x) and x != "xice")
	decoys.shuffle()
	while pool.size() < (int(JIN.chips) if jin != null else 6) and decoys.size() > 0:
		pool.append(decoys.pop_front())
	pool.shuffle()
	var pk := 0.0 if jin != null else _peek(rec_id, sd)
	return {"rec": rec_id, "cond": cond, "need": need, "pool": pool, "got": [], "step": 0,
		"running": false, "pos": 0.0, "zone": Vector2(0.36, 0.6), "errors": 0, "timing": "",
		"started": now(), "heat": int(S.heat), "holding": false, "coast": 0.0, "zone_mul": 1.0,
		"hide_at": (now() + pk) if pk > 0 else 0.0, "done": false, "used": [], "hint": "", "prepDone": false,
		"jin": jin, "banHit": 0, "heatNeed": int(DATA.REC_HEAT.get(rec_id, 0)), "heatUsed": 0, "tamp": -1.0}

func _cup_hidden(c) -> bool:
	return c != null and c.hide_at > 0 and now() >= c.hide_at and not fever_on() and c.step < c.need.size()

func _order_sound(first: bool) -> void:
	if D == null or D.active == null:
		return
	snd.play("order" if first else "door")
	if D.active.get("jin") != null:
		snd.play("boss")
	elif not snd.order_voice(str(D.active.who.id), str(D.active.rec)) and rng.randf() < 0.65:
		snd.voice("order")

func _flush_order_sound() -> void:
	var p := int(D.get("pendingSound", 0))
	if p > 0:
		D.pendingSound = 0
		_order_sound(p == 2)

func _next_customer(first := false) -> void:
	if D == null or D.active != null:
		return
	if D.queue.is_empty():
		if D.left <= 0 and D.served + D.misses >= D.total:
			_end_day()
		return
	D.active = D.queue.pop_front()
	cur = _build_cup(D.active.rec, D.active.cond, false, D.active.get("jin"))
	# 이벤트 스토리(VN)가 떠 있는 동안엔 소리를 미뤘다가 영업이 실제로 시작될 때 낸다
	if D.running:
		_order_sound(first)
	else:
		D.pendingSound = 2 if first else 1
	if D.active.get("jin") != null:
		_floaty("진상 주문!", Vector2(size.x * 0.5, size.y * 0.28), BAD, 52)
		_ari("panic", pick(["으… 영수증이 엄청 길어요…!", "이, 이걸 다요…? 해볼게요!", "NO 줄은 절대 넣으면 안 돼요…!"]))
	if D.active.get("jin") != null:
		pass
	elif D.active.cond != null and rng.randf() < 0.65:
		_ari("smile", pick(["네~ 바로 맞춰드릴게요~", "잠시만요, 정성껏!"]))
	elif rng.randf() < 0.45:
		_ari("smile", pick(DATA.ARI_EXTRA.order))
	_guest_enter()
	_render_guest()
	_render_queue()
	_render_craft()
	_render_hud()

func _process(delta: float) -> void:
	_anim_tick()
	# 내 확인용(--tamptest): 공정 버튼을 실제 입력으로 0.6초 꾹 눌렀다 떼서 세기·구간이 반영되는지 본다
	if "--tamptest" in OS.get_cmdline_user_args() and screen == "day" and cur != null and _prep_can() and not vn.is_open and not has_meta("tamptest"):
		set_meta("tamptest", 1)
		var pc := prep_btn.get_global_rect().get_center()
		for down in [true, false]:
			var tev := InputEventMouseButton.new()
			tev.button_index = MOUSE_BUTTON_LEFT
			tev.pressed = down
			tev.position = pc
			tev.global_position = pc
			get_viewport().push_input(tev, true)
			if down:
				await get_tree().create_timer(0.6).timeout
				print("TAMPTEST mid fill=", (prep_btn.get_meta("fill") as ColorRect).anchor_right)
		await get_tree().process_frame
		print("TAMPTEST done=", cur.prepDone, " tamp=", cur.tamp, " zone_mul=", cur.zone_mul)
	if tamp_t0 >= 0:
		if not _prep_can():
			tamp_t0 = -1.0
			_tamp_fill(0.0)
		else:
			_tamp_fill(clampf((now() - tamp_t0) / DATA.TAMP_FULL, 0.0, 1.0))
	# 내 확인용(--cattest): 맛장유를 눕히고 그 위를 실제 터치 이벤트로 두 번 눌러 비키는지 본다
	if "--cattest" in OS.get_cmdline_user_args() and screen == "day" and D != null and D.running and not vn.is_open and not has_meta("cattest"):
		set_meta("cattest", 1)
		D.catNext = now() + 999.0
		D.catBlock = null
		rng.seed = 1
		while true:
			var st := rng.state
			if rng.randf() >= 0.74:
				rng.state = st
				break
		_cat_event()
		await get_tree().create_timer(0.6).timeout
		var c := cat_block.get_global_rect().get_center()
		print("CATTEST shown=", cat_block.visible, " rect=", cat_block.get_global_rect())
		var hv := get_viewport().gui_get_hovered_control()
		for i in 2:
			for down in [true, false]:
				var ev := InputEventMouseButton.new()
				ev.button_index = MOUSE_BUTTON_LEFT
				ev.pressed = down
				ev.position = c
				ev.global_position = c
				get_viewport().push_input(ev, true)
				await get_tree().process_frame
			await get_tree().create_timer(0.2).timeout
		print("CATTEST after2taps visible=", cat_block.visible, " block=", D.catBlock)
	if screen == "day" and D != null and D.running and not paused and not vn.is_open:
		_tick(delta)
	if screen == "boss" and SD != null and SD.playing:
		SD.time_left -= delta
		sd_time.text = "%.1f" % maxf(0.0, SD.time_left)
		sd_time.add_theme_color_override("font_color", BAD if SD.time_left < 10 else Color.WHITE)
		if SD.time_left <= 0:
			SD.playing = false
			_sd_resolve()
	if cur != null and cur.running and not paused:
		_step(delta)
	snd.hiss(cur != null and cur.running and cur.holding and _craft_mode(cur) == "steam")
	fxs.tick(delta, fever_on() and screen == "day")
	if cur != null and not cur.get("hid_drawn", false) and _cup_hidden(cur):
		cur.hid_drawn = true
		_render_guest()
	if ari_reset_at > 0 and now() > ari_reset_at:
		ari_reset_at = 0
		ari_img.texture = tex("res://assets/img/av_ari.webp")
		if big_ari != null:
			ari_expr = "smile"
			big_ari.texture = _ari_art("smile")
	if say_hide_at > 0 and now() > say_hide_at:
		say_hide_at = 0
		create_tween().tween_property(ari_bubble, "modulate:a", 0.0, 0.25)
	if toast_hide_at > 0 and now() > toast_hide_at:
		toast_hide_at = 0
		create_tween().tween_property(toast_box, "modulate:a", 0.0, 0.25)
	cat_btn.modulate = Color(1, 1, 1, 0.45) if now() < cat_cool_until else Color.WHITE
	cat_btn.visible = D == null or D.catBlock == null
	if cat_face != "" and now() > cat_face_until:
		_cat_face("")
	tint.color = Color(1, 0.8, 0.4, 0.22 + 0.06 * sin(now() * 8)) if fever_on() else Color(1, 0.97, 0.92, 0.18)
	if S != null and screen == "day":
		fever_bar.value = clampf((float(S.feverUntil) - now()) / float(G.BAL.feverSec) * 100000.0 / 1000.0, 0, 100) if fever_on() else 0.0
	if autoplay:
		_autoplay()
	if shot_dir != "" and now() >= shot_next:
		shot_next = now() + (0.12 if "--shotfast" in OS.get_cmdline_user_args() else 0.8)
		var img := get_viewport().get_texture().get_image()
		img.save_png("%s/shot_%03d.png" % [shot_dir, shot_n])
		shot_n += 1

func _tick(delta: float) -> void:
	D.clock += delta * 4.6
	D.spawn_t += delta
	var in_shop: int = D.queue.size() + (1 if D.active != null else 0)
	if D.spawn_t >= D.next_spawn and D.left > in_shop - (0) and _remaining_to_spawn() > 0 and in_shop < 5:
		D.spawn_t = 0.0
		D.next_spawn = maxf(2.4, 6.2 - int(S.ch) * 0.5 - (1.5 if D.rush else 0.0)) + rng.randf_range(-0.6, 0.7)
		D.queue.append(_new_cust())
		snd.play("door")
		if D.active == null:
			_next_customer()
		_render_queue()
		if D.queue.size() >= 3:
			_floaty("줄 섰다!", Vector2(size.x * 0.7, 330), ACC, 26)
	var rate := (1.25 if D.rush else 1.0) * (0.55 if fever_on() else 1.0)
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
			D.left -= 1
			S.combo = 0
			S.mental = clampf(float(S.mental) - 3, 0, 100)
			if q.get("jin") != null:
				_jin_after(q, "C")
			snd.play("miss")
			_toast("%s 퇴장" % q.who.n)
			_floaty("놓쳤다…", Vector2(size.x * 0.7, 330), BAD, 28)
			_render_queue()
	if D.active != null:
		pat_bar.max_value = D.active.max
		pat_bar.value = D.active.pat
		var k: float = D.active.pat / D.active.max
		(pat_bar.get_theme_stylebox("fill") as StyleBoxFlat).bg_color = MINT if k > 0.5 else (GOLD if k > 0.2 else BAD)
	# 맛장유 돌발
	if D.catBlock == null and now() > D.catNext and (D.active != null or not D.queue.is_empty()):
		D.catNext = now() + rng.randf_range(11, 19)
		_cat_event()
	if D.catBlock != null and now() > D.catBlock.until:
		D.catBlock = null
		cat_block.visible = false
		S.combo = 0
		S.mental = clampf(float(S.mental) - 3, 0, 100)
		_toast("맛장유 심술 · 콤보 0")
	_render_hud()
	if D.served + D.misses >= D.total and D.queue.is_empty() and D.active == null and now() > busy_until:
		_end_day()

# 오늘 아직 안 들어온 손님 수
func _remaining_to_spawn() -> int:
	return D.total - D.served - D.misses - D.queue.size() - (1 if D.active != null else 0)

func _miss_customer() -> void:
	var g = D.active
	D.active = null
	D.misses += 1
	D.left -= 1
	S.combo = 0
	S.mental = clampf(float(S.mental) - 4, 0, 100)
	if g.get("jin") != null:
		_jin_after(g, "C")
	cur = null
	snd.play("miss")
	snd.voice("miss")
	_ari("sad", pick(G.ARI.miss))
	_guest_leave(false)
	_floaty("놓침!", Vector2(size.x * 0.5, 420), BAD, 40)
	_toast("%s 퇴장" % g.who.n)
	_render_craft()
	_render_hud()
	busy_until = now() + 0.5
	get_tree().create_timer(0.48).timeout.connect(func():
		if D != null and D.active == null and screen == "day":
			_next_customer())

# ── 맛장유 ──
func _cat_event() -> void:
	var roll := rng.randf()
	if roll < 0.30:
		var g := 12 + int(S.day) * 2
		S.gold += g
		snd.play("coin")
		snd.voice("cat")
		_pop(cat_btn)
		_floaty("+%dG" % g, cat_btn.global_position + Vector2(35, 0), GOLD, 32)
		_toast("맛장유 팁 +%dG" % g)
		_ari("laugh", "맛장유가 용돈 벌었대요.")
	elif roll < 0.55:
		if cur != null and D.active != null and cur.step < cur.need.size():
			cur.hint = cur.need[_cue_idx(cur)]
		snd.play("tap")
		snd.voice("hint")
		_toast("맛장유 힌트")
		_ari("laugh", "맛장유, 너 천재야?")
		_render_craft()
		get_tree().create_timer(6.0).timeout.connect(func():
			if cur != null:
				cur.hint = ""
				_render_craft())
	elif roll < 0.74:
		D.discount = 3
		snd.play("coin")
		snd.voice("cat")
		_toast("맛장유 할인 · 3잔 +25%")
		_floaty("할인!", cat_btn.global_position + Vector2(35, 0), GOLD, 32)
	else:
		D.catBlock = {"taps": 2, "until": now() + 7.0}
		cat_block.visible = true
		var ci: Control = cat_block.get_meta("img")
		ci.scale = Vector2(0.6, 0.6)
		ci.pivot_offset = ci.size * 0.5
		create_tween().tween_property(ci, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		snd.play("miss")
		snd.voice("catflat")
		_toast("맛장유가 드러누웠다!")
		_ari("panic", "맛장유! 거기 누우면 안 돼요!")

func _pet_cat_block() -> void:
	if D == null or D.catBlock == null:
		return
	D.catBlock.taps -= 1
	snd.play("tap")
	_pop(cat_block.get_meta("img"))
	if D.catBlock.taps <= 0:
		D.catBlock = null
		cat_block.visible = false
		S.gold += 6
		snd.play("coin")
		_floaty("+6G", Vector2(size.x * 0.5, size.y * 0.75), GOLD, 32)
		_ari("laugh", "고마워요, 맛장유.")
		_save()

func _pet_cat() -> void:
	if S == null or now() < cat_cool_until or screen != "day":
		return
	cat_cool_until = now() + 5.2
	_pop(cat_btn)
	var r := rng.randf()
	if r < 0.3:
		S.gold += 12
		snd.play("coin")
		_floaty("+12G", cat_btn.global_position + Vector2(35, 0), GOLD, 30)
	elif r < 0.66:
		snd.play("tap")
		if cur != null and D != null and D.active != null and cur.step < cur.need.size():
			cur.hint = cur.need[_cue_idx(cur)]
			_render_craft()
			get_tree().create_timer(5.0).timeout.connect(func():
				if cur != null:
					cur.hint = ""
					_render_craft())
		_toast("힌트")
	else:
		snd.play("tap")
		S.mental = clampf(float(S.mental) + 3, 0, 100)
		_floaty("멘탈 +3", cat_btn.global_position + Vector2(35, 0), BAD, 26)
	S.mental = clampf(float(S.mental) + 1, 0, 100)
	snd.voice("cat")
	_ari("laugh", pick(G.ARI.pet))
	_render_hud()

func _ari_tapped() -> void:
	if D == null or screen != "day":
		return
	if now() < ari_cheer_cd:
		_toast("아리 열일 중")
		return
	ari_cheer_cd = now() + 12.0
	S.mental = clampf(float(S.mental) + 5, 0, 100)
	if D.active != null:
		D.active.pat = minf(D.active.max, D.active.pat + 3)
	snd.play("tap")
	snd.voice(pick(["ok", "combo", "fever"]))
	_ari("laugh", pick(["사장님 파이팅!", "하이파이브!", "저 믿고 맡겨주세요!"]))
	_floaty("멘탈 +5 ♥", ari_img.global_position + Vector2(75, 20), BAD, 28)
	_render_hud()

# ── 재료 ──
func _cue_idx(c) -> int:
	for i in c.need.size():
		if not c.got.has(i):
			return i
	return c.need.size() - 1

func _chip_pressed(i: int) -> void:
	if cur == null or i >= cur.pool.size() or cur.used.has(i):
		return
	if D != null and D.catBlock != null:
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
		# 같은 재료가 ×2·×3 이면 다 담을 때까지 칩이 남는다
		var left := 0
		for k in cur.need.size():
			if cur.need[k] == id and not cur.got.has(k):
				left += 1
		if left == 0:
			cur.used.append(idx)
		cur.step += 1
		snd.play("good" if cur.step == cur.need.size() else "tick")
		_pop(chip)
		_floaty("+", chip.global_position + Vector2(chip.size.x * 0.5, 0), MINT, 30)
		if cur.step >= cur.need.size():
			_begin_extract()
		_render_guest()
		_render_craft()
		return true
	# NO 줄 재료 — 진상 손님이 「빼라」고 적은 것
	if cur.jin != null and (cur.jin.ban as Array).has(id):
		cur.errors += 1
		cur.banHit += 1
		snd.play("bad")
		if D != null and D.active != null:
			D.active.pat -= 5
		S.mental = clampf(float(S.mental) - 2, 0, 100)
		_shake(chip)
		_floaty("NO 줄!", chip.global_position + Vector2(chip.size.x * 0.5, -10), BAD, 40)
		_ari("panic", pick(["헉, 그건 빼라고 했는데…!", "아앗, NO 줄이었어요…!"]))
		jin_bad_until = now() + 0.7
		get_tree().create_timer(0.72).timeout.connect(_render_receipt)
		_render_receipt()
		_render_hud()
		return false
	cur.errors += 1
	if SD != null and SD.forgive > 0:
		SD.forgive -= 1
		_toast("실수 방지 · 남은 %d" % SD.forgive)
		snd.play("good")
		return false
	snd.play("bad")
	if D != null and D.active != null and SD == null:
		D.active.pat -= 2.2
	S.mental = clampf(float(S.mental) - 1, 0, 100)
	_shake(chip)
	_floaty("앗!", chip.global_position + Vector2(chip.size.x * 0.5, -10), BAD, 34)
	_ari("panic", pick(DATA.ARI_EXTRA.wrong))
	_render_hud()
	return false

# ── 공정(탬핑 · 퍼징 · 칠링): 초록 구간 ×1.15 · +2G ──
func _prep_name(c) -> String:
	var m := _craft_mode(c)
	return "퍼징" if m == "steam" else ("칠링" if m == "blend" else "탬핑")

# 공정 버튼은 꾹 누르는 시간 = 세기. 초록 구간(TAMP_BAND)에서 떼면 성공(구간 ×1.15 · +2G), 너무 세면 구간 ×0.85
var tamp_t0 := -1.0

func _prep_can() -> bool:
	return cur != null and not cur.prepDone and not cur.done and not cur.running and cur.timing == "" and SD == null

func _prep_input(e: InputEvent) -> void:
	if not (e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT):
		return
	if e.pressed:
		if _prep_can() and tamp_t0 < 0:
			tamp_t0 = now()
			snd.play("tick")
	elif tamp_t0 >= 0:
		var t := clampf((now() - tamp_t0) / DATA.TAMP_FULL, 0.0, 1.0)
		tamp_t0 = -1.0
		_tamp_fill(0.0)
		_prep(t)

func _tamp_fill(t: float) -> void:
	var f: ColorRect = prep_btn.get_meta("fill")
	f.anchor_right = t
	f.color = MINT if (t >= DATA.TAMP_BAND.x and t <= DATA.TAMP_BAND.y) else (BAD if t > DATA.TAMP_BAND.y else Color(1, 1, 1, 0.55))

func _prep(t := 0.67) -> void:
	if not _prep_can():
		return
	cur.prepDone = true
	cur.tamp = t
	var m := _craft_mode(cur)
	var at := prep_btn.global_position + Vector2(prep_btn.size.x * 0.5, 0)
	if t >= DATA.TAMP_BAND.x and t <= DATA.TAMP_BAND.y:
		cur.zone_mul *= 1.15
		S.gold += 2
		snd.play("steam" if m == "steam" else ("good" if m == "blend" else "tap"))
		if rng.randf() < 0.5:
			snd.voice("ok")
		_ari("laugh", "치익~ 노즐 깔끔!" if m == "steam" else ("잔이 시원해졌어요!" if m == "blend" else "탬핑 각도 완벽!"))
		_floaty("딱 좋아 +2G", at, GOLD, 28)
		_note_evt_prep()
	elif t > DATA.TAMP_BAND.y:
		cur.zone_mul *= 0.85
		snd.play("bad")
		_ari("panic", "너무 세게 눌렀어요…!")
		_floaty("너무 세게", at, BAD, 28)
	else:
		snd.play("tick")
		_floaty("약하게", at, SUB, 28)
	_render_craft()
	_render_hud()

func _heat_wrong(c) -> bool:
	return int(c.get("heatNeed", 0)) > 0 and int(c.get("heatUsed", 0)) > 0 and int(c.heatUsed) != int(c.heatNeed)
# ── 추출 (꾹 누르는 동안만 차오르고, 떼면 잔열로 조금 더 간 뒤 멈춤) ──
func _begin_extract() -> void:
	var w: float = zone_w() * (1.45 if fever_on() else 1.0) * cur.zone_mul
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
	cur.heat = int(S.heat)
	_render_craft()
	if rng.randf() < 0.4:
		_ari("smile", "스팀 온도 잘 보세요!" if m == "steam" else "지금 타이밍이에요!")

func _heat_rate() -> float:
	var r: float = DATA.HEAT[int(cur.heat)] * float(chapter().pace.speed) * (1.08 if float(S.mental) < 35 else 1.0)
	# 탬핑 세기: 약하게 누르면 빨리 흐르고(×1.2) 세게 누르면 느리게 흐른다(×0.8) — 에스프레소 추출만
	if float(cur.get("tamp", -1.0)) >= 0.0 and _craft_mode(cur) == "extract":
		r *= lerpf(1.2, 0.8, float(cur.tamp))
	return r * 0.85 if SD != null else r

func _hold_start() -> void:
	if cur == null or not cur.running or cur.coast > 0 or cur.holding:
		return
	if SD != null and not SD.playing:
		return
	if D != null and D.catBlock != null and SD == null:
		return
	cur.holding = true
	if int(cur.heatUsed) == 0:
		cur.heatUsed = int(cur.heat)
	snd.play("tick")
	_render_craft()

func _hold_end() -> void:
	if cur == null or not cur.running or not cur.holding:
		return
	cur.holding = false
	cur.coast = 0.15
	_render_craft()

func _input(e: InputEvent) -> void:
	if not (e is InputEventKey):
		return
	var k: int = e.keycode
	if vn.is_open:
		if (k == KEY_SPACE or k == KEY_ENTER) and e.pressed and not e.echo:
			get_viewport().set_input_as_handled()
			vn.key_next()
		return
	# 스페이스 = 꾹 누르기 전용. 화면 버튼보다 먼저 받아서 삼킨다(키 반복 포함).
	if k == KEY_SPACE:
		get_viewport().set_input_as_handled()
		if e.echo:
			return
		if e.pressed:
			_hold_start()
		else:
			_hold_end()
		return
	if not e.pressed or e.echo:
		return
	# Q·W·E = 불 세기, 1~6 = 재료 칩
	if k in [KEY_Q, KEY_W, KEY_E]:
		_set_heat({KEY_Q: 1, KEY_W: 2, KEY_E: 3}[k])
	elif k >= KEY_1 and k <= KEY_6:
		_chip_pressed(k - KEY_1)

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
		if fxs.style != "C":
			_floaty("PERFECT!", cpos, MINT, 52)
		fxs.perfect(cup_view.global_position + cup_view.size * 0.5, cup_view)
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
		_ari("panic", pick(DATA.ARI_EXTRA.over))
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
func _cond_met(c, cond, elapsed: float) -> bool:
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
	if elapsed <= ((4.0 + c.need.size() * 0.9) if c.get("jin") != null else 7.0):
		pts += 1
	if c.cond != null and _cond_met(c, c.cond, elapsed):
		pts += 1
	pts -= mini(3, c.errors)
	if c.get("jin") != null and int(c.banHit) > 0 and pts >= 4:
		return "B"
	if _heat_wrong(c) and pts >= 4:
		return "B"
	return "S" if pts >= 5 else ("A" if pts >= 4 else ("B" if pts >= 3 else "C"))

func _serve() -> void:
	if D == null or D.active == null or cur == null:
		return
	cur.done = true
	var g = D.active
	var r: Dictionary = G.REC[g.rec]
	var c := chapter()
	var grade := _grade_of(cur)
	if _heat_wrong(cur):
		var hb0: Control = heat_btns[int(cur.heatNeed) - 1]
		_floaty("불 세기 X", hb0.global_position + Vector2(hb0.size.x * 0.5, -10), BAD, 34)
		_shake(hb0)
	var elapsed: float = now() - cur.started
	var cond_ok := _cond_met(cur, g.cond, elapsed)
	var tip: int = {"S": 5, "A": 3, "B": 0, "C": -2}[grade]
	var ev_tip: float = D.ev.tipMul if D.ev != null else 1.0
	var pay := maxi(3, roundi((float(r.p) * float(c.mul) * 1.5 + tip + (3 if (cond_ok and g.cond != null) else 0)) * tip_bonus() * (1.25 if D.rush else 1.0) * ev_tip))
	if grade == "S" and D.ev != null and D.ev.sBonus:
		pay += int(D.ev.sBonus)
	if D.discount > 0:
		pay = roundi(pay * 1.25)
		D.discount -= 1
	if fever_on():
		pay *= int(G.BAL.feverMul)
	if g.boss and (grade == "S" or grade == "A"):
		pay += 120
	if g.get("jin") != null:
		pay = roundi(pay * float(JIN.payMul))
	S.gold += pay
	S.served += 1
	if grade == "S":
		S.sCups += 1
	D.grades[grade] += 1
	D.served += 1
	D.revenue += pay
	D.left -= 1
	S.serves[g.rec] = int(S.serves.get(g.rec, 0)) + 1
	var spot := guest_av.global_position + guest_av.size * 0.5
	if grade == "S" or grade == "A":
		S.combo += 1
		S.bestCombo = maxi(int(S.bestCombo), int(S.combo))
		S.mental = clampf(float(S.mental) + (2 if grade == "S" else 1), 0, 100)
		snd.play("coin" if grade == "S" else "good")
		snd.play("combo", int(S.combo))
		if grade == "S":
			snd.voice("perfect")
			_ari("laugh", pick(G.ARI.s))
			_sparks(spot, 14)
		else:
			_ari("smile", pick(G.ARI.a))
		if int(S.combo) == int(G.BAL.comboFever):
			_start_fever()
		elif int(S.combo) == 2 or int(S.combo) == 3:
			_floaty("%d 연속!" % int(S.combo), spot + Vector2(0, -70), ACC, 34)
			if int(S.combo) == 3:
				_sparks(spot, 12)
	else:
		S.combo = 0
		S.mental = clampf(float(S.mental) - (4 if grade == "C" else 2), 0, 100)
		snd.play("bad")
		_ari("panic" if grade == "C" else "smile", pick(G.ARI.c if grade == "C" else G.ARI.a))
	S.stars = clampf((float(S.stars) * 18.0 + {"S": 5, "A": 4, "B": 3, "C": 2}[grade]) / 19.0, 1, 5)
	if g.get("jin") != null:
		_jin_after(g, grade)
	_note_evt_serve(grade, g.cond, cond_ok, cur.timing)
	# 숙련도 — 잘 만든 잔이 레시피를 키운다 (피버엔 2배)
	if grade == "S" or grade == "A":
		var gain := (2 if grade == "S" else 1) * (2 if fever_on() else 1)
		var rid: String = g.rec
		S.recXp[rid] = int(S.recXp.get(rid, 0)) + gain
		while int(S.recXp[rid]) >= 12 and rec_lv(rid) < int(G.REC_MAX):
			S.recXp[rid] = int(S.recXp[rid]) - 12
			S.rec[rid] = rec_lv(rid) + 1
			_toast("숙련 ↑ %s Lv.%d" % [r.n, rec_lv(rid)])
			_floaty("Lv.%d" % rec_lv(rid), spot + Vector2(0, -110), ACC, 30)
	_stamp(grade, pay, cond_ok and g.cond != null)
	_guest_leave(grade == "S" or grade == "A")
	D.active = null
	cur = null
	_render_craft()
	_render_hud()
	_save()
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
	S.feverUntil = now() + float(G.BAL.feverSec) / 1000.0
	if D != null:
		D.feverCount += 1
	snd.play("fever")
	snd.voice("fever")
	_ari("laugh", pick(G.ARI.fever))
	fxs.fever_start()

# ════════════════════════════════════════════════
#  오늘의 사건 (원본 EVT_STORY)
# ════════════════════════════════════════════════
func _pick_daily_event() -> Dictionary:
	var hist: Array = (S.evtHist as Array).duplicate()
	var pool: Array = G.EVT_STORY.filter(func(e): return e.id != S.lastEvt and not hist.has(e.id))
	if pool.is_empty():
		pool = G.EVT_STORY.filter(func(e): return e.id != S.lastEvt)
	if pool.is_empty():
		pool = G.EVT_STORY.duplicate()
	var ev: Dictionary = pick(pool)
	hist.append(ev.id)
	S.evtHist = hist.slice(-2)
	S.lastEvt = ev.id
	return ev

func _ev_info(m: Dictionary, st: Dictionary) -> Dictionary:
	var misses: int = D.misses if D != null else 0
	var need := maxi(1, int(m.get("need", 1)))
	var r := {"cur": 0, "need": need, "text": "", "ok": false}
	match m.kind:
		"cond":
			r.cur = int(st.cond.get(m.cond, 0))
			r.text = "%s %d/%d" % [m.short, r.cur, need]
		"perfect":
			r.cur = st.perfect
			r.text = "완벽 %d/%d" % [r.cur, need]
		"s":
			r.cur = st.s
			r.text = "S컵 %d/%d" % [r.cur, need]
		"combo":
			r.cur = st.maxCombo
			r.text = "연속 %d/%d" % [r.cur, need]
		"prep":
			r.cur = st.prep
			r.text = "공정 %d/%d" % [r.cur, need]
		"clean":
			r.cur = mini(st.served, need)
			r.text = "C 0 · 서빙 %d/%d" % [r.cur, need]
			r.ok = st.c == 0 and st.served >= need
		"audit":
			var pn := maxi(1, int(m.get("prepNeed", 1)))
			r.need = pn
			r.cur = mini(st.prep, pn)
			r.text = "공정 %d/%d · 실수 %d" % [r.cur, pn, st.c]
			r.ok = st.prep >= pn and st.c == 0 and st.served >= int(m.get("need", 0))
		"served":
			r.cur = mini(st.served, need)
			r.text = "서빙 %d/%d" % [r.cur, need]
			r.ok = st.served >= need and misses <= int(m.get("maxMiss", 0))
		"nomiss":
			r.cur = mini(st.served, need)
			r.text = "놓침 %d · 서빙 %d/%d" % [misses, r.cur, need]
			r.ok = st.served >= need and misses == 0
		"repair":
			r.cur = mini(st.perfect, need)
			r.text = "완벽 %d/%d · 놓침 %d" % [r.cur, need, misses]
			r.ok = st.perfect >= need and misses == 0 and st.served >= need
		_:
			r.cur = st.served
			r.text = "서빙 %d/%d" % [r.cur, need]
	if m.kind in ["cond", "perfect", "s", "combo", "prep"]:
		r.ok = r.cur >= r.need
	r.ratio = 1.0 if r.ok else clampf(float(r.cur) / float(r.need), 0, 0.99)
	r.cur = mini(r.cur, r.need)
	return r

func _check_evt_done() -> void:
	if D == null or D.mission == null:
		return
	var m: Dictionary = D.mission
	var pr := _ev_info(m, D.evst)
	if not pr.ok or m.done:
		return
	m.done = true
	snd.play("perfect")
	snd.voice("perfect")
	_floaty("사건 해결!", Vector2(size.x * 0.5, 200), MINT, 46)
	_pop(evt_badge)

func _note_evt_serve(grade: String, cond, cond_ok: bool, timing: String) -> void:
	if D == null or D.mission == null:
		return
	var st: Dictionary = D.evst
	st.served += 1
	if grade == "S":
		st.s += 1
	if grade == "C":
		st.c += 1
	if cond != null and cond_ok:
		st.cond[cond] = int(st.cond.get(cond, 0)) + 1
	if timing == "perfect":
		st.perfect += 1
	st.maxCombo = maxi(st.maxCombo, int(S.combo))
	_check_evt_done()

func _note_evt_prep() -> void:
	if D == null or D.mission == null:
		return
	D.evst.prep += 1
	_check_evt_done()

func _apply_event_option(ev: Dictionary, key: String) -> void:
	var o: Dictionary = ev.opts[0]
	for x in ev.opts:
		if x.key == key:
			o = x
	if D == null:
		return
	var mi: Dictionary = o.mission
	D.mission = {"id": ev.id, "key": o.key, "ic": ev.get("ic", ""), "who": ev.who, "title": ev.title,
		"kind": mi.kind, "cond": mi.get("cond", ""), "need": mi.get("need", 1), "prepNeed": mi.get("prepNeed", 0),
		"maxMiss": mi.get("maxMiss", 0), "short": mi.get("short", ""), "reward": o.get("reward", {}), "label": o.label, "done": false}
	var ef: Dictionary = o.get("eff", {})
	D.ev = {"tipMul": float(ef.get("tipMul", 1.0)), "patMul": float(ef.get("patMul", 1.0)), "sBonus": int(ef.get("sBonus", 0))}
	if ef.has("gold"):
		S.gold += int(ef.gold)
	if ef.has("mental"):
		S.mental = clampf(float(S.mental) + float(ef.mental), 0, 100)
	if ef.has("addCust"):
		D.total += int(ef.addCust)
		D.left += int(ef.addCust)
		for i in int(ef.addCust):
			if D.queue.size() < 4:
				D.queue.append(_new_cust())
	if ef.has("patMul") and D.active != null:
		D.active.pat *= float(ef.patMul)
		D.active.max *= float(ef.patMul)
	_render_all()

func _start_event_story() -> void:
	var ev := _pick_daily_event()
	var seen: bool = S.evtSeen.has(ev.id)
	S.evtSeen[ev.id] = int(S.evtSeen.get(ev.id, 0)) + 1
	var opts := []
	for o in ev.opts:
		opts.append({"key": o.key, "label": o.label, "sub": o.get("sub", "")})
	var choice := ["choice", opts]
	var lines: Array
	if seen:
		lines = [["narr", "오늘도 %s — %s!" % [ev.kicker, ev.title]], ev.lines[ev.lines.size() - 1], choice]
	else:
		lines = (ev.lines as Array).duplicate()
		lines.append(choice)
	var sc := {"chap": "EVENT · " + ev.kicker, "bg": ev.bg, "lines": lines, "byChoice": null if seen else ev.get("byChoice")}
	D.mission = null
	D.ev = null
	D.evt = ev.id
	D.evtRepeat = seen
	_vn(sc, func():
		screen = "day"
		D.running = true
		_flush_order_sound()
		_render_all()
		_save(),
		func(key): _apply_event_option(ev, key))

func _resolve_evt_mission():
	if D == null or D.mission == null:
		return null
	var m: Dictionary = D.mission
	var pr := _ev_info(m, D.evst)
	var res := {"id": m.id, "ic": m.ic, "title": m.title, "label": m.label, "ok": pr.ok, "text": pr.text, "reward": m.reward}
	if pr.ok:
		var r: Dictionary = m.reward
		S.gold += int(r.get("gold", 0))
		S.stars = clampf(float(S.stars) + float(r.get("stars", 0)), 1, 5)
		S.mental = clampf(float(S.mental) + float(r.get("mental", 0)), 0, 100)
		S.evtWins += 1
	else:
		S.evtLosses += 1
	return res

# ════════════════════════════════════════════════
#  하루 마감 · 결산
# ════════════════════════════════════════════════
func _end_day() -> void:
	if screen != "day" or D == null:
		return
	screen = "daycard"
	D.running = false
	cur = null
	if D.catBlock != null:
		D.catBlock = null
		cat_block.visible = false
	_render_craft()
	var ev_res = _resolve_evt_mission()
	var bonus := 30 + int(S.day) * 3
	S.gold += bonus
	S.mental = clampf(float(S.mental) + 8, 0, 100)
	_save()
	var show := func(): _show_day_card(ev_res, bonus)
	if ev_res != null and not D.get("evtRepeat", false):
		var ev: Dictionary = G.EVT_BY_ID.get(ev_res.id, {})
		if not ev.is_empty():
			var ep := {"chap": "후일담 · " + ev.kicker, "bg": "bg_vn_night" if ev_res.ok else "bg_vn_closed",
				"lines": (ev.ep.win if ev_res.ok else ev.ep.lose)}
			_vn(ep, show)
			return
	show.call()

func _stat_box(k: String, v: String, sub := "") -> PanelContainer:
	var p := PanelContainer.new()
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.add_theme_stylebox_override("panel", _box(Color.WHITE, 16))
	var vb := VBoxContainer.new()
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	var a := _lbl(k, 18, SUB, false)
	a.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(a)
	var b := _lbl(v, 26, INK)
	b.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(b)
	if sub != "":
		var c := _lbl(sub, 16, SUB, false)
		c.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		vb.add_child(c)
	p.add_child(vb)
	return p

func _show_day_card(ev_res, bonus: int) -> void:
	screen = "daycard"
	game.visible = true
	snd.voice("day")
	var c := chapter()
	var v := _card()
	v.add_child(_center(_lbl("%d장 · %d일차 마감" % [int(S.ch) + 1, int(S.day)], 22, ACC)))
	v.add_child(_center(_lbl("2주 끝" if int(S.day) >= 14 else "오늘의 결산", 36)))
	var g1 := HBoxContainer.new()
	g1.add_theme_constant_override("separation", 8)
	g1.add_child(_stat_box("매출", "%sG" % fmt(D.revenue)))
	g1.add_child(_stat_box("서빙", "%d잔" % D.served, ("놓침 %d" % D.misses) if D.misses else ""))
	g1.add_child(_stat_box("S · A", "%d · %d" % [D.grades.S, D.grades.A]))
	v.add_child(g1)
	var g2 := HBoxContainer.new()
	g2.add_theme_constant_override("separation", 8)
	g2.add_child(_stat_box("최고 콤보", str(int(S.bestCombo)), "피버 %d" % D.feverCount))
	g2.add_child(_stat_box("마감 팁", "+%sG" % fmt(bonus)))
	g2.add_child(_stat_box("평판", "%.1f★" % float(S.stars)))
	v.add_child(g2)
	if ev_res != null:
		var ep := PanelContainer.new()
		var col: Color = MINT if ev_res.ok else BAD
		ep.add_theme_stylebox_override("panel", _box(Color(col, 0.12), 16, col, 2))
		var evb := VBoxContainer.new()
		evb.add_child(_lbl("%s · %s" % ["사건 해결" if ev_res.ok else "미달성", ev_res.title], 22, col))
		evb.add_child(_lbl(ev_res.text, 20, INK, false))
		if ev_res.ok:
			var rw: Dictionary = ev_res.reward
			var parts := []
			if rw.get("gold", 0):
				parts.append("+%dG" % int(rw.gold))
			if rw.get("mental", 0):
				parts.append("멘탈 +%d" % int(rw.mental))
			if rw.get("stars", 0):
				parts.append("평판 +%s" % str(rw.stars))
			evb.add_child(_lbl(" · ".join(parts), 20, GOLD))
		ep.add_child(evb)
		v.add_child(ep)
	v.add_child(_need_rows(c))
	var nx := _btn("보스 시식" if int(S.day) >= 14 else "다음 날", 32, ACC)
	nx.pressed.connect(func(): snd.play("tap"); _after_day())
	var gr := _btn("성장", 28, Color(0.85, 0.8, 0.74), INK)
	gr.pressed.connect(func(): _show_grow(func(): _show_day_card(ev_res, bonus)))
	v.add_child(_row([gr, nx]))

func _after_day() -> void:
	if int(S.day) >= 14:
		_go_trial()
		return
	var mid: String = chapter().story.mid
	if int(S.day) == 7 and not S.vn.has(mid):
		S.vn[mid] = 1
		_save()
		_clear_overlay()
		_vn(mid, func():
			S.day += 1
			_save()
			_start_day())
		return
	_clear_overlay()
	S.day += 1
	_save()
	_start_day()

# ════════════════════════════════════════════════
#  성장 — 연구 · 장비 · 재료
# ════════════════════════════════════════════════
var grow_tab := "rec"

func _show_grow(back: Callable) -> void:
	screen = "grow"
	var v := _card(680)
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 8)
	var gl := _lbl("%sG" % fmt(S.gold), 30, GOLD)
	gl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(gl)
	var close := _btn("닫기", 24, Color(0.85, 0.8, 0.74), INK)
	close.custom_minimum_size = Vector2(110, 60)
	close.pressed.connect(func(): snd.play("tap"); back.call())
	head.add_child(close)
	v.add_child(head)
	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 8)
	for t in [["rec", "연구"], ["gear", "장비"], ["ing", "재료"]]:
		var on: bool = grow_tab == t[0]
		var tb := _btn(t[1], 26, ACC if on else Color.WHITE, Color.WHITE if on else INK)
		tb.custom_minimum_size = Vector2(0, 64)
		tb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tb.pressed.connect(func(): grow_tab = t[0]; snd.play("tap"); _show_grow(back))
		tabs.add_child(tb)
	v.add_child(tabs)
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(0, 700)
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(sc)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 8)
	sc.add_child(list)
	var refresh := func(): _show_grow(back)
	if grow_tab == "rec":
		var recs := [G.REC[boss_rec()]]
		for r in G.RECIPES:
			if not r.get("boss", 0) and rec_available(r.id):
				recs.append(r)
		for r in recs:
			var lv := rec_lv(r.id)
			var cost := rec_cost(r.id)
			var mx: bool = lv >= int(G.REC_MAX)
			var st := stats(r.id)
			var card := _grow_card(r.n, "Lv.%d" % lv, r.get("boss", 0) != 0,
				"맛 %d · 향 %d · 비주얼 %d · 숙련 %d" % [st.taste, st.aroma, st.visual, st.skill],
				"MAX" if mx else "%sG" % fmt(cost), not mx and float(S.gold) >= cost,
				func(): _buy_research(r.id); refresh.call())
			list.add_child(card)
		var locked := 0
		for r in G.RECIPES:
			if r.get("boss", 0) or rec_available(r.id) or locked >= 6:
				continue
			locked += 1
			var miss := []
			if not base_unlocked(r.base):
				miss.append(_base_name(r.base))
			if r.top != "none" and not top_unlocked(r.top):
				miss.append(_top_name(r.top))
			var lc := _grow_card(r.n, "잠김", false, " · ".join(miss) + " 필요", "", false, Callable())
			lc.modulate = Color(1, 1, 1, 0.55)
			list.add_child(lc)
	elif grow_tab == "gear":
		for g in G.GEAR:
			var lv := gear_lv(g.id)
			var cost := gear_cost(g.id)
			var mx: bool = lv >= int(G.GEAR_MAX)
			var pips := ""
			for i in int(G.GEAR_MAX):
				pips += "●" if i < lv else "○"
			list.add_child(_grow_card(g.n, pips, false, g.desc, "MAX" if mx else "%sG" % fmt(cost),
				not mx and float(S.gold) >= cost, func(): _buy_gear(g.id); refresh.call()))
	else:
		for b in G.BASES:
			if int(b.cost) <= 0:
				continue
			var has := base_unlocked(b.id)
			list.add_child(_grow_card(b.n, "원두", false, "수급 완료" if has else "새 메뉴 해금",
				"완료" if has else "%sG" % fmt(b.cost), not has and float(S.gold) >= float(b.cost),
				func(): _buy_ing("base", b.id); refresh.call(), "res://assets/img/ic_%s.webp" % b.ic))
		for t in G.TOPS:
			if int(t.cost) <= 0:
				continue
			var has := top_unlocked(t.id)
			list.add_child(_grow_card(t.n, "토핑", false, "수급 완료" if has else "새 메뉴 해금",
				"완료" if has else "%sG" % fmt(t.cost), not has and float(S.gold) >= float(t.cost),
				func(): _buy_ing("top", t.id); refresh.call(), "res://assets/img/ic_%s.webp" % t.ic))

func _grow_card(title: String, tag: String, boss: bool, desc: String, price: String, can: bool, buy: Callable, icon := "") -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _box(Color(1, 0.95, 0.9) if boss else Color.WHITE, 18, ACC if boss else Color(0.88, 0.83, 0.76), 3 if boss else 2))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	p.add_child(h)
	if icon != "":
		h.add_child(_img(icon, 56, 56))
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var t := HBoxContainer.new()
	t.add_theme_constant_override("separation", 8)
	t.add_child(_lbl(title, 24, INK))
	if boss:
		t.add_child(_lbl("보스", 18, ACC))
	t.add_child(_lbl(tag, 20, SUB, false))
	v.add_child(t)
	var d := _lbl(desc, 18, SUB, false)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(d)
	h.add_child(v)
	if price != "":
		var b := _btn(price, 22, MINT)
		b.custom_minimum_size = Vector2(130, 64)
		b.disabled = not can
		if buy.is_valid():
			b.pressed.connect(buy)
		h.add_child(b)
	return p

func _buy_research(id: String) -> void:
	var cost := rec_cost(id)
	if float(S.gold) < cost or rec_lv(id) >= int(G.REC_MAX):
		return
	S.gold -= cost
	S.rec[id] = rec_lv(id) + 1
	snd.play("coin")
	_save()

func _buy_gear(id: String) -> void:
	var cost := gear_cost(id)
	if float(S.gold) < cost or gear_lv(id) >= int(G.GEAR_MAX):
		return
	S.gold -= cost
	S.gear[id] = gear_lv(id) + 1
	snd.play("coin")
	_save()

func _buy_ing(kind: String, id: String) -> void:
	var list: Array = G.BASES if kind == "base" else G.TOPS
	for x in list:
		if x.id == id:
			if float(S.gold) < float(x.cost):
				return
			S.gold -= int(x.cost)
			S.unlocked[kind][id] = 1
			snd.play("coin")
			_save()

# ════════════════════════════════════════════════
#  보스 시식 — 제한 시간 3잔
# ════════════════════════════════════════════════
func _go_trial() -> void:
	var scene: String = chapter().story.trial
	if not S.vn.has(scene):
		S.vn[scene] = 1
		_save()
		_clear_overlay()
		_vn(scene, _show_trial)
		return
	_show_trial()

func _sd_time_total() -> int:
	return int(G.BAL.sdTime) + roundi(clampf((float(S.mental) - 50) * 0.12, -6, 8) + need_pct() * 6)

func _show_trial() -> void:
	screen = "trial"
	game.visible = true
	snd.music(true)
	snd.play("boss")
	var c := chapter()
	var v := _card()
	v.add_child(_center(_lbl("보스 시식", 24, ACC)))
	var trial_im := _img("res://assets/img/vn_%s.webp" % c.boss, 0, 300)
	set_anim(trial_im, "vn_%s" % c.boss)
	v.add_child(_center(trial_im))
	v.add_child(_center(_lbl(c.bn, 34)))
	v.add_child(_center(_lbl("「%s」" % c.menu, 24, INK, false)))
	var tags := HBoxContainer.new()
	tags.alignment = BoxContainer.ALIGNMENT_CENTER
	tags.add_theme_constant_override("separation", 10)
	var forgive := (1 if rec_lv(c.rec) >= 4 else 0) + (1 if gear_lv("grinder") >= 3 else 0)
	for t in ["3잔", "%d초" % _sd_time_total(), "합격 100", "방지 %d" % forgive]:
		var tp := PanelContainer.new()
		tp.add_theme_stylebox_override("panel", _box(Color.WHITE, 14))
		tp.add_child(_lbl(t, 22, INK))
		tags.add_child(tp)
	v.add_child(tags)
	v.add_child(_need_rows(c))
	var go := _btn("심사 시작", 32, ACC)
	go.pressed.connect(_start_showdown)
	v.add_child(go)

func _start_showdown() -> void:
	_clear_overlay()
	screen = "boss"
	var c := chapter()
	var spec := need_pct()
	var tt := float(_sd_time_total())
	SD = {"playing": true, "done": false, "time_left": tt, "total": tt, "cups": [], "idx": 0,
		"gauge": 0.0, "zone_mul": 1.0 + spec * 0.35, "spec": spec,
		"forgive": (1 if rec_lv(c.rec) >= 4 else 0) + (1 if gear_lv("grinder") >= 3 else 0)}
	D = null
	hud_day.visible = false
	hud_sd.visible = true
	row2.visible = false
	pat_bar.visible = false
	for s in sd_slots:
		s.text = "·"
		s.add_theme_color_override("font_color", SUB)
	_render_sd_gauge()
	snd.voice("showdown")
	SD.playing = false
	cur = null
	_render_guest()
	_render_craft()
	fxs.boss_cutin(c.boss, c.bn, c.menu, func():
		if SD == null:
			return
		SD.playing = true
		_next_sd_cup(true))

func _next_sd_cup(first: bool) -> void:
	if SD == null:
		return
	if SD.idx >= 3:
		SD.playing = false
		_sd_resolve()
		return
	var c := chapter()
	var cond = null if first else pick(_conds_for(G.REC[c.rec]))
	cur = _build_cup(c.rec, cond, true)
	cur.zone_mul = SD.zone_mul
	snd.play("order")
	_guest_enter()
	_render_guest()
	_render_craft()
	_boss_line(c.intro if first else pick(["다음 잔.", "아직 시간 있어.", "손이 떨리나?", "…계속."]))

func _render_sd_gauge() -> void:
	sd_gauge.value = clampf(SD.gauge, 0, 100)
	sd_gauge_lbl.text = "%d / %d" % [roundi(SD.gauge), int(G.BAL.sdNeed)]

func _sd_cup_done() -> void:
	if SD == null or cur == null or not SD.playing:
		return
	var c = cur
	c.done = true
	var el: float = now() - c.started
	var pts: int = 2 + (2 if c.timing == "perfect" else (1 if c.timing == "good" else 0)) - mini(3, c.errors)
	if el <= 9.0:
		pts += 1
	var ok := _cond_met(c, c.cond, el)
	if c.cond != null:
		pts += 1 if ok else -2
	var grade := "S" if pts >= 5 else ("A" if pts >= 4 else ("B" if pts >= 3 else "C"))
	SD.cups.append(grade)
	var add: float = float(G.BAL.gradePts[grade]) * sd_mul(SD.spec)
	SD.gauge = minf(120.0, SD.gauge + add)
	var slot: Label = sd_slots[SD.idx]
	slot.text = grade
	slot.add_theme_color_override("font_color", GRADE_COL[grade])
	_pop(slot.get_parent())
	SD.idx += 1
	_render_sd_gauge()
	var spot := guest_av.global_position + guest_av.size * 0.5
	if c.cond != null and not ok:
		_floaty("조건 실패", spot + Vector2(0, -60), BAD, 30)
	_floaty("%s  +%d" % [grade, roundi(add)], spot, GRADE_COL[grade], 48)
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
		if SD.gauge >= float(G.BAL.sdNeed) or SD.idx >= 3:
			SD.playing = false
			_sd_resolve()
		else:
			_next_sd_cup(false))

func _boss_line(t: String) -> void:
	guest_name.text = "%s · \"%s\"" % [chapter().bn, t]

func _sd_resolve() -> void:
	if SD == null or SD.done:
		return
	SD.done = true
	SD.playing = false
	cur = null
	_render_craft()
	var pass_ok: bool = SD.gauge >= float(G.BAL.sdNeed)
	screen = "result"
	snd.play("clear" if pass_ok else "lose")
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
		row.add_child(_lbl(g, 48, GRADE_COL.get(g, SUB)))
	v.add_child(row)
	v.add_child(_center(_lbl("%d / %d" % [roundi(SD.gauge), int(G.BAL.sdNeed)], 30, INK)))
	var ok := _btn("확인", 30, ACC)
	ok.pressed.connect(func():
		SD = null
		_clear_overlay()
		if pass_ok:
			_finish_chapter()
		else:
			_closed_game())
	v.add_child(ok)

func _finish_chapter() -> void:
	var c := chapter()
	var nxt := func():
		if int(S.ch) >= G.CHAPTERS.size() - 1:
			_clear_game()
			return
		S.gold += 350
		snd.voice("win")
		_show_end("보스 격파", "CHAPTER %d 클리어" % (int(S.ch) + 1), c.win, MINT, "다음 장",
			func(): _clear_overlay(); _start_chapter(int(S.ch) + 1), "성장",
			func(): _show_grow(func(): _clear_overlay(); _start_chapter(int(S.ch) + 1)))
	var scene: String = c.story.win
	if not S.vn.has(scene):
		S.vn[scene] = 1
		_save()
		_vn(scene, nxt)
	else:
		nxt.call()

func _closed_game() -> void:
	var c := chapter()
	var nxt := func():
		S.ended = "closed"
		_save()
		snd.voice("closed")
		_show_end("폐 업", "ENDING · 폐업", c.lose + "\n아리: \"저… 문 닫을게요.\"", BAD, "이 장 재도전",
			_retry_chapter, "처음부터", _new_game)
	var scene: String = c.story.lose
	if not S.vn.has(scene):
		S.vn[scene] = 1
		_save()
		_vn(scene, nxt)
	else:
		nxt.call()

func _retry_chapter() -> void:
	for k in S.rec.keys():
		S.rec[k] = int(floor(int(S.rec[k]) * 0.6))
	S.gold = 400
	S.mental = 80
	S.day = 1
	S.ended = null
	S.combo = 0
	S.retries += 1
	_clear_overlay()
	_toast("장비 유지 · 연구 60% · 400G")
	_save()
	_boss_intro()

func _clear_game() -> void:
	S.ended = "clear"
	_save()
	snd.play("clear")
	snd.voice("clear")
	_show_end("게임 클리어", "ENDING · 마왕 신림 격파", "\"이 정도라면, 시간은 내가 보겠습니다.\"\n아리: \"오늘은… 제가 정했어요.\"", GOLD,
		"처음부터", _new_game, "", Callable())

func _show_end(big: String, kicker: String, line: String, col: Color, main_t: String, main_cb: Callable, sub_t: String, sub_cb: Callable) -> void:
	screen = "end"
	var v := _card()
	v.add_child(_center(_lbl(kicker, 22, col)))
	v.add_child(_center(_lbl(big, 64, col)))
	v.add_child(_center(_lbl(line, 22, SUB, false)))
	var g := HBoxContainer.new()
	g.add_theme_constant_override("separation", 8)
	g.add_child(_stat_box("도달", "%d장 %d일" % [int(S.ch) + 1, mini(14, int(S.day))]))
	g.add_child(_stat_box("서빙", "%d잔" % int(S.served), "S컵 %d" % int(S.sCups)))
	g.add_child(_stat_box("최고 콤보", str(int(S.bestCombo))))
	g.add_child(_stat_box("골드", "%sG" % fmt(S.gold)))
	v.add_child(g)
	var btns := []
	if sub_t != "":
		var sb := _btn(sub_t, 26, Color(0.85, 0.8, 0.74), INK)
		sb.pressed.connect(sub_cb)
		btns.append(sb)
	var mb := _btn(main_t, 30, ACC)
	mb.pressed.connect(main_cb)
	btns.append(mb)
	v.add_child(_row(btns))

# ════════════════════════════════════════════════
#  그리기
# ════════════════════════════════════════════════
func _render_all() -> void:
	_render_hud()
	_render_guest()
	_render_queue()
	_render_craft()

func _render_hud() -> void:
	if S == null:
		return
	p_day.text = "%d장 %d일" % [int(S.ch) + 1, mini(14, int(S.day))]
	if D != null:
		var m := int(D.clock)
		p_clock.text = "%02d:%02d" % [m / 60, m % 60]
	p_gold.text = fmt(S.gold)
	p_combo.text = "× %d" % int(S.combo)
	p_combo.add_theme_color_override("font_color", ACC if int(S.combo) >= 2 else INK)
	mental_bar.value = float(S.mental)
	var c := chapter()
	boss_av.texture = tex("res://assets/img/av_%s.webp" % c.boss)
	boss_d.text = "D-%d" % maxi(0, 14 - int(S.day) + 1)
	boss_prog.value = need_pct() * 100.0
	var m = D.mission if D != null else null
	if m == null:
		evt_ic.text = ""
		evt_tx.text = "—"
		evt_bar.value = 0
		evt_badge.modulate.a = 0.5
	else:
		var pr := _ev_info(m, D.evst)
		evt_badge.modulate.a = 1.0
		evt_ic.text = "✓" if pr.ok else "!"
		evt_tx.text = pr.text
		evt_bar.value = pr.ratio * 100.0
		(evt_bar.get_theme_stylebox("fill") as StyleBoxFlat).bg_color = MINT if pr.ok else GOLD

func _render_guest() -> void:
	for c in order_row.get_children():
		c.queue_free()
	var ct: Control = cond_tag.get_meta("panel")
	if cur == null:
		guest_av.texture = null
		if SD == null:
			guest_name.text = ""
		ct.visible = false
		return
	var who: Dictionary = {"id": chapter().boss, "n": chapter().bn} if SD != null else D.active.who
	guest_av.texture = tex(_av_path(who.id))
	if SD == null:
		guest_name.text = "%s · %s" % [who.n, G.REC[cur.rec].n]
	if cur.get("jin") != null:
		guest_name.text = "%s · %s" % [who.n, G.REC[cur.rec].n]
		cond_tag.text = "진상 · 영수증 %d/%d" % [cur.step, cur.need.size()]
		(cond_tag.get_meta("panel") as PanelContainer).add_theme_stylebox_override("panel", _box(BAD, 12))
		ct.visible = true
		return
	(cond_tag.get_meta("panel") as PanelContainer).add_theme_stylebox_override("panel", _box(ACC, 12))
	var hidden := _cup_hidden(cur)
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
			var q := _lbl("?", 44, SUB)
			q.custom_minimum_size = Vector2(ORD_SZ, ORD_SZ)
			q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			q.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			p.add_child(q)
		else:
			p.add_child(_img("res://assets/img/ic_%s.webp" % G.ING[id].ic, ORD_SZ, ORD_SZ))
		order_row.add_child(p)
	# 🔥 이 메뉴의 정답 불 세기 — 불꽃 개수(주문표처럼 기억 시간이 지나면 가려진다)
	if int(cur.heatNeed) > 0:
		var hp := PanelContainer.new()
		var hsb := _box(Color(1, 0.94, 0.86), 14, Color("#F07A3A"), 3)
		hsb.content_margin_left = 6
		hsb.content_margin_right = 6
		hsb.content_margin_top = 4
		hsb.content_margin_bottom = 4
		hp.add_theme_stylebox_override("panel", hsb)
		if hidden and int(cur.heatUsed) == 0:
			var hq := _lbl("?", 30, SUB)
			hq.custom_minimum_size = Vector2(ORD_SZ, ORD_SZ)
			hq.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			hq.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			hp.add_child(hq)
		else:
			var fr := HBoxContainer.new()
			fr.alignment = BoxContainer.ALIGNMENT_CENTER
			fr.add_theme_constant_override("separation", 1)
			fr.custom_minimum_size = Vector2(ORD_SZ, ORD_SZ)
			for _k in int(cur.heatNeed):
				var fl := _flame(2.0)
				fl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
				fr.add_child(fl)
			hp.add_child(fr)
		order_row.add_child(hp)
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
	for q in D.queue.slice(0, 6):
		var w := Control.new()
		w.custom_minimum_size = Vector2(40, 40)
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
	hold_btn.enabled = has and cur.running
	var locked_heat: bool = has and (cur.holding or cur.pos > 0.0)
	var h_now: int = int(cur.heat) if (has and cur.running) else (int(S.heat) if S != null else 2)
	for i in heat_btns.size():
		var b: Button = heat_btns[i]
		var on: bool = (i + 1) == h_now
		b.add_theme_stylebox_override("normal", _box(ACC if on else Color(0.9, 0.86, 0.8), 22))
		b.add_theme_color_override("font_color", Color.WHITE if on else INK)
		b.disabled = locked_heat and not on
	prep_btn.visible = SD == null
	if has and SD == null:
		prep_btn.text = _prep_name(cur) + (" ✓" if cur.prepDone else "")
		prep_btn.disabled = cur.prepDone or cur.running or cur.timing != ""
	else:
		prep_btn.disabled = true
	var many: bool = has and cur.pool.size() > 6
	chip_row2.visible = many
	for cb in chip_btns:
		cb.custom_minimum_size.y = 80 if many else 106
		(cb.get_meta("ic") as Control).custom_minimum_size = Vector2(44, 44) if many else Vector2(60, 60)
	_render_receipt()
	for i in chip_btns.size():
		var cb: Button = chip_btns[i]
		var ic: TextureRect = cb.get_meta("ic")
		var nl: Label = cb.get_meta("nl")
		if has and i < cur.pool.size() and cur.step < cur.need.size() and not cur.used.has(i):
			var id: String = cur.pool[i]
			ic.texture = tex("res://assets/img/ic_%s.webp" % G.ING[id].ic)
			nl.text = G.ING[id].n
			cb.disabled = false
			cb.modulate = Color.WHITE
			var hint: bool = cur.hint == id
			cb.add_theme_stylebox_override("normal", _box(Color(1, 0.96, 0.8) if hint else Color.WHITE, 18, GOLD if hint else Color(0.88, 0.83, 0.76), 5 if hint else 3))
		elif has and i < cur.pool.size():
			cb.disabled = true
			cb.modulate = Color(1, 1, 1, 0.35)
		else:
			ic.texture = null
			nl.text = ""
			cb.disabled = true
			cb.modulate = Color(1, 1, 1, 0.35)

func _receipt_row(left: String, right: String, col: Color, strike := false, hl := false) -> Control:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(1, 0.86, 0.4, 0.55) if hl else Color(0, 0, 0, 0)
	sb.set_corner_radius_all(4)
	sb.content_margin_left = 4
	sb.content_margin_right = 4
	p.add_theme_stylebox_override("panel", sb)
	var h := HBoxContainer.new()
	var a := _lbl(left, 19, col, not strike)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(a)
	h.add_child(_lbl(right, 19, col))
	p.add_child(h)
	if strike:
		var line := Control.new()
		line.set_anchors_preset(Control.PRESET_FULL_RECT)
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		line.draw.connect(func(): line.draw_line(Vector2(0, line.size.y * 0.55), Vector2(line.size.x, line.size.y * 0.55), col, 2.0))
		p.add_child(line)
	return p

func _render_receipt() -> void:
	var on: bool = cur != null and cur.get("jin") != null and SD == null
	receipt.visible = on
	if not on:
		return
	for c in receipt_list.get_children():
		receipt_list.remove_child(c)
		c.queue_free()
	var jin: Dictionary = cur.jin
	var cnt := {}
	for i in cur.got:
		var k: String = cur.need[i]
		cnt[k] = int(cnt.get(k, 0)) + 1
	var now_id: String = cur.need[_cue_idx(cur)] if cur.step < cur.need.size() else ""
	var rows := []
	var li := 0
	for l in jin.lines:
		var g := int(cnt.get(l.id, 0))
		var done: bool = g >= int(l.n)
		var q: String = ("%d/%d" % [g, l.n] if (g > 0 and not done) else "×%d" % l.n) if int(l.n) > 1 else "1"
		rows.append(_receipt_row(_jin_line_name(l.id, li), q, Color(0.6, 0.56, 0.5) if done else INK, done, (l.id == now_id) and not done))
		li += 1
	# 🔥 불 세기 줄 — 일반 손님 주문표의 불꽃 칸과 같은 정보 (영수증엔 맨 위)
	var hn := int(cur.get("heatNeed", 0))
	if hn > 0:
		var hu := int(cur.get("heatUsed", 0))
		var hdone := hu > 0 and hu == hn
		var hcol: Color = BAD if _heat_wrong(cur) else (Color(0.6, 0.56, 0.5) if hdone else INK)
		var hr := _receipt_row("불 세기", ["", "약", "중", "강"][clampi(hn, 0, 3)], hcol, hdone, hu == 0)
		var hb: HBoxContainer = hr.get_child(0)
		var fl := HBoxContainer.new()
		fl.add_theme_constant_override("separation", 0)
		for _k in hn:
			var f := _flame(0.8)
			f.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			fl.add_child(f)
		hb.add_child(fl)
		hb.move_child(fl, 1)
		rows.insert(0, hr)
	# NO 줄은 사이사이에 — 맨 아래 몰아 두면 안 읽고 넘긴다
	var bad_flash: bool = now() < jin_bad_until
	var step := maxi(2, rows.size() / (jin.ban.size() + 1))
	var k := 0
	for id in jin.ban:
		var nm := _jin_line_name(id, 1).replace(" 한 방울", "")
		var r := _receipt_row("NO " + nm, "X", Color.WHITE if bad_flash else BAD, false, false)
		if bad_flash:
			(r.get_theme_stylebox("panel") as StyleBoxFlat).bg_color = BAD
		rows.insert(mini(rows.size(), step * (k + 1) + k), r)
		k += 1
	var hd := HBoxContainer.new()
	var h1 := _lbl("RECEIPT", 16, SUB)
	h1.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hd.add_child(h1)
	hd.add_child(_lbl("#%02d" % int(jin.no), 16, SUB))
	receipt_list.add_child(hd)
	receipt_list.add_child(_receipt_rule())
	for r in rows:
		receipt_list.add_child(r)
	receipt_list.add_child(_receipt_rule())
	var ft := HBoxContainer.new()
	var f1 := _lbl("%d줄" % rows.size(), 16, SUB)
	f1.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ft.add_child(f1)
	ft.add_child(_lbl("%d/%d" % [cur.step, cur.need.size()], 16, INK))
	receipt_list.add_child(ft)
	_place_receipt.call_deferred()

func _receipt_rule() -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(0, 6)
	c.draw.connect(func():
		var x := 0.0
		while x < c.size.x:
			c.draw_line(Vector2(x, 3), Vector2(x + 6, 3), Color(0.6, 0.56, 0.5), 2.0)
			x += 10)
	return c

func _set_heat(h: int) -> void:
	if S == null:
		return
	if cur != null and (cur.holding or cur.pos > 0.0):
		return
	S.heat = h
	if cur != null:
		cur.heat = h
	snd.play("tap")
	_render_craft()

# ── 아리 ──
func _ari(expr: String, line := "") -> void:
	var path := "res://assets/img/av_ari.webp" if expr == "smile" else "res://assets/img/av_ari_%s.webp" % expr
	ari_img.texture = tex(path)
	ari_reset_at = now() + 2.2 if expr in ["panic", "sad"] else (now() + 1.6 if expr != "smile" else 0.0)
	if big_ari != null:
		ari_expr = expr
		big_ari.texture = _ari_art(expr)
		_char_react(big_ari, "ari", {"laugh": "jump", "panic": "shake", "sad": "droop"}.get(expr, "bob"))
		# 맛장유도 같이 호들갑
		if expr == "laugh":
			_cat_face("cheer")
			_char_react(cat_btn, "cat", "hop")
		elif expr == "panic" and (D == null or D.catBlock == null):
			_char_react(cat_btn, "cat", "shake")
	if line != "":
		ari_say.text = line
		ari_bubble.modulate.a = 1.0
		say_hide_at = now() + 2.6

# ── 손님 들어오고 나가기 ──
func _guest_enter() -> void:
	fxs.guest_enter(guest_panel, guest_av)

func _guest_leave(happy: bool) -> void:
	if happy and fxs.style != "A":
		_floaty("♥", guest_av.global_position + guest_av.size * 0.5 + Vector2(30, -30), BAD, 40)
	fxs.guest_leave(guest_panel, happy, func():
		if cur == null:
			_render_guest())

# ── 연출 시안 고르기 (A·B·C) ──
const FX_PATH := "user://aricafe_fx.txt"

func _load_fx() -> void:
	if FileAccess.file_exists(FX_PATH):
		var s := FileAccess.open(FX_PATH, FileAccess.READ).get_as_text().strip_edges()
		if s in ["A", "B", "C"]:
			fxs.style = s

func _set_fx(s: String) -> void:
	fxs.style = s
	var f := FileAccess.open(FX_PATH, FileAccess.WRITE)
	if f:
		f.store_string(s)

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
	var c: Color = GRADE_COL[grade]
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
func _ap_find_button(t: String) -> Button:
	var found: Button = null
	var stack: Array = [overlay]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is Button and (n as Button).text == t and not (n as Button).disabled:
			found = n
		for c in n.get_children():
			stack.append(c)
	return found

func _ap_press(t: String) -> bool:
	var b := _ap_find_button(t)
	if b:
		b.pressed.emit()
		return true
	return false

func _autoplay() -> void:
	if now() < ap_next:
		return
	ap_next = now() + 0.3
	if vn.is_open:
		if vn.choice_on:
			vn.choose_first()
		else:
			vn.next()
		ap_next = now() + 0.12
		return
	match screen:
		"title":
			if "--fxprev" in OS.get_cmdline_user_args() and not has_meta("fxprev"):
				set_meta("fxprev", 1)
				_fx_preview()
				ap_next = now() + 7.0
				return
			ap_next = now() + 1.5
			_new_game()
			return
		"bossintro", "daycard", "trial", "result", "end":
			ap_next = now() + (3.5 if shot_dir != "" else 1.6)
			if shot_dir != "" and screen == "daycard" and not has_meta("grew"):
				set_meta("grew", 1)
				get_tree().create_timer(2.5).timeout.connect(func(): grow_tab = "rec"; _show_grow(func(): pass))
				get_tree().create_timer(6.0).timeout.connect(func(): _clear_overlay(); _after_day())
				ap_next = now() + 7.0
				return
			# 결산 화면에선 살 수 있는 것부터 산다(보스 메뉴 연구 → 장비 → 재료)
			if screen in ["daycard", "bossintro"]:
				_ap_shop()
			for t in ["영업 시작", "다음 날", "보스 시식", "심사 시작", "확인", "다음 장", "이 장 재도전", "처음부터"]:
				if _ap_press(t):
					return
			return
	if screen != "day" and screen != "boss":
		return
	if D != null and D.catBlock != null:
		_pet_cat_block()
		return
	if cur == null or cur.done:
		return
	if cur.step < cur.need.size():
		if int(cur.heatNeed) > 0 and int(S.heat) != int(cur.heatNeed) and rng.randf() < 0.85:
			_set_heat(int(cur.heatNeed))
			return
		if SD == null and not cur.prepDone and rng.randf() < 0.5:
			_prep(rng.randf_range(0.4, 1.0))
			return
		var want: String = cur.need[_cue_idx(cur)]
		if rng.randf() < 0.1:
			for i in cur.pool.size():
				if not cur.need.has(cur.pool[i]) and not cur.used.has(i):
					_chip_pressed(i)
					return
		for i in cur.pool.size():
			if cur.pool[i] == want and not cur.used.has(i):
				_ap_click(chip_btns[i])
				return
		return
	if cur.running and not cur.holding and cur.coast <= 0:
		if cur.pos <= 0.0:
			ap_aim = lerpf(cur.zone.x, cur.zone.y, rng.randf_range(0.15, 0.85)) - 0.05 + rng.randf_range(-0.04, 0.04)
			if has_meta("apbad"):
				ap_aim = 1.0
			_ap_mouse(true)
	if cur != null and cur.running and cur.holding:
		ap_next = now()
		if cur.pos >= ap_aim:
			_ap_mouse(false)

func _ap_shop() -> void:
	var guard := 0
	while guard < 40:
		guard += 1
		var bought := false
		var mi := missing_ing()
		if not mi.is_empty():
			var r: Dictionary = G.REC[boss_rec()]
			if not base_unlocked(r.base):
				for b in G.BASES:
					if b.id == r.base and float(S.gold) >= float(b.cost):
						_buy_ing("base", b.id)
						bought = true
			if r.top != "none" and not top_unlocked(r.top):
				for t in G.TOPS:
					if t.id == r.top and float(S.gold) >= float(t.cost):
						_buy_ing("top", t.id)
						bought = true
		var cheapest := ""
		var cost := 1 << 30
		for g in G.GEAR:
			if gear_lv(g.id) < int(G.GEAR_MAX) and gear_cost(g.id) < cost:
				cost = gear_cost(g.id)
				cheapest = "g:" + g.id
		if rec_lv(boss_rec()) < int(G.REC_MAX) and rec_cost(boss_rec()) <= cost:
			cost = rec_cost(boss_rec())
			cheapest = "r:" + boss_rec()
		if cheapest != "" and float(S.gold) >= cost:
			if cheapest.begins_with("g:"):
				_buy_gear(cheapest.substr(2))
			else:
				_buy_research(cheapest.substr(2))
			bought = true
		if not bought:
			break

func _ap_click(b: Control) -> void:
	for d in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = d
		e.position = get_viewport().get_screen_transform() * b.get_global_rect().get_center()
		e.global_position = e.position
		Input.parse_input_event(e)

func _ap_mouse(down: bool) -> void:
	# 실제 화면 좌표로 마우스 누름/뗌을 흘려 넣어 「꾹」 패드 입력 경로까지 확인한다
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = down
	var c: Vector2 = hold_btn.get_global_rect().get_center()
	e.position = get_viewport().get_screen_transform() * c
	e.global_position = e.position
	Input.parse_input_event(e)

func _place_receipt() -> void:
	if not receipt.visible:
		return
	receipt.size = receipt.get_combined_minimum_size()
	var x: float = cup_view.size.x - receipt.size.x - 8
	var y: float = cup_view.size.y - receipt.size.y - 8
	receipt.position = Vector2(x, maxf(-150.0, y))

# ── 배치 시안 (A·B) — 2026-12-05 사장님 「레시피 재료가 너무 작다 · 아리랑 맛장유가 추출기 옆에서 호들갑」 ──
# A: 레시피 띠 = 추출기와 컵 사이 · 아리/맛장유 = 추출기 양옆(상반신)
# B: 레시피 띠 = 조리대 바로 위 · 아리/맛장유 = 더 크게, 컵 옆까지 내려옴
const LAY_PATH := "user://aricafe_lay.txt"

func _load_lay() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--lay="):
			lay = a.substr(6)
			return

func _set_lay(v: String) -> void:
	lay = v
	var f := FileAccess.open(LAY_PATH, FileAccess.WRITE)
	if f:
		f.store_string(v)
	_apply_lay()

func _apply_lay() -> void:
	if ord_wrap.get_parent() != null:
		ord_wrap.get_parent().remove_child(ord_wrap)
	if lay == "B":
		col_box.add_child(ord_wrap)
		col_box.move_child(ord_wrap, stage_box.get_index() + 1)
	else:
		stage_box.add_child(ord_wrap)
		stage_box.move_child(ord_wrap, 1)
	_place_chars()

func _ari_art(expr: String) -> Texture2D:
	var p := "res://assets/img/vn_ari.webp" if expr == "smile" else "res://assets/img/vn_ari_%s.webp" % expr
	if lay == "B":
		return tex(p)
	var key := p + "#top"
	if not tex_cache.has(key):
		var at := AtlasTexture.new()
		at.atlas = tex(p)
		at.region = Rect2(40, 0, 560, 640)
		tex_cache[key] = at
	return tex_cache[key]

func _place_chars() -> void:
	if big_ari == null or ari_slot.size.x <= 0:
		return
	big_ari.texture = _ari_art(ari_expr)
	var aw := ari_slot.size.x
	var ah := ari_slot.size.y
	if lay == "B":
		big_ari.size = Vector2(aw + 40, (aw + 40) * 1.5)
		big_ari.position = Vector2(-26, ah - big_ari.size.y * 0.55)
		cat_btn.size = Vector2(cat_slot.size.x + 10, cat_slot.size.x + 10)
		cat_btn.position = Vector2(0, ah * 0.35)
	else:
		big_ari.size = Vector2(aw, minf(ah + 30, aw * 1.15))
		big_ari.position = Vector2(-6, ah - big_ari.size.y + 30)
		cat_btn.size = Vector2(cat_slot.size.x * 0.95, cat_slot.size.x * 0.95)
		cat_btn.position = Vector2(4, ah - cat_btn.size.y + 26)
	big_ari.pivot_offset = Vector2(big_ari.size.x * 0.5, big_ari.size.y)
	cat_btn.pivot_offset = Vector2(cat_btn.size.x * 0.5, cat_btn.size.y)
	char_base = {"ari": big_ari.position, "cat": cat_btn.position}
	ari_bubble.position = Vector2(big_ari.position.x + 10, big_ari.position.y - 40)

# 호들갑 — kind: hop(깡총) · jump(크게 두 번) · shake(부들부들) · droop(축) · bob(살짝)
var char_base := {}
var char_tw := {}
func _char_react(n: Control, key: String, kind: String) -> void:
	if not char_base.has(key):
		return
	if char_tw.has(key) and char_tw[key] != null:
		(char_tw[key] as Tween).kill()
	var base: Vector2 = char_base[key]
	n.position = base
	n.rotation = 0.0
	n.scale = Vector2.ONE
	var tw := n.create_tween()
	char_tw[key] = tw
	match kind:
		"jump":
			for i in 2:
				tw.tween_property(n, "position:y", base.y - 46, 0.14).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
				tw.parallel().tween_property(n, "scale", Vector2(0.94, 1.08), 0.14)
				tw.tween_property(n, "position:y", base.y, 0.14).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
				tw.parallel().tween_property(n, "scale", Vector2(1.08, 0.92), 0.14)
			tw.tween_property(n, "scale", Vector2.ONE, 0.12)
		"hop":
			tw.tween_property(n, "position:y", base.y - 26, 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			tw.tween_property(n, "position:y", base.y, 0.14).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		"shake":
			tw.tween_property(n, "scale", Vector2(1.1, 1.1), 0.06)
			for i in 6:
				tw.tween_property(n, "rotation", 0.09 if i % 2 == 0 else -0.09, 0.05)
			tw.tween_property(n, "rotation", 0.0, 0.05)
			tw.parallel().tween_property(n, "scale", Vector2.ONE, 0.12)
		"droop":
			tw.tween_property(n, "scale", Vector2(1.04, 0.9), 0.25)
			tw.parallel().tween_property(n, "position:y", base.y + 10, 0.25)
			tw.tween_interval(0.6)
			tw.tween_property(n, "scale", Vector2.ONE, 0.3)
			tw.parallel().tween_property(n, "position:y", base.y, 0.3)
		_:
			tw.tween_property(n, "position:y", base.y - 10, 0.1)
			tw.tween_property(n, "position:y", base.y, 0.12)

func _cat_face(f: String, sec := 1.6) -> void:
	cat_face = f
	cat_face_until = now() + sec
	cat_btn.texture_normal = tex("res://assets/img/vn_cat%s.webp" % ("" if f == "" else "_" + f))
