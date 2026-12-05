# 효과음 — 원본 SND.sfx 의 톤 조합을 그대로 합성해서 쓴다(파일 없이). 처음 쓸 때 한 번 만들어 둔다.
extends Node

const RATE := 22050
var cache := {}
var players: Array[AudioStreamPlayer] = []
var next_i := 0
var bgm: AudioStreamPlayer
var vo: AudioStreamPlayer
var muted := false

func _ready() -> void:
	for i in 8:
		var p := AudioStreamPlayer.new()
		add_child(p)
		players.append(p)
	bgm = AudioStreamPlayer.new()
	bgm.volume_db = -9.0
	add_child(bgm)
	vo = AudioStreamPlayer.new()
	add_child(vo)

static func hz(n: float) -> float:
	return 440.0 * pow(2.0, (n - 69.0) / 12.0)

func _tone(buf: PackedFloat32Array, f: float, t: float, dur: float, type: String, gain: float, slide := 0.0) -> void:
	var s0 := int(t * RATE)
	var n := int((dur + 0.02) * RATE)
	var ph := 0.0
	var a := 0.008
	for i in n:
		var idx := s0 + i
		if idx >= buf.size():
			break
		var tt := float(i) / RATE
		var fr := f
		if slide > 0.0:
			fr = f * pow(slide / f, minf(1.0, tt / dur))
		ph += fr / RATE
		var x := fposmod(ph, 1.0)
		var v := 0.0
		match type:
			"triangle": v = 1.0 - 4.0 * absf(x - 0.5)
			"square": v = 1.0 if x < 0.5 else -1.0
			"sawtooth": v = 2.0 * x - 1.0
			_: v = sin(ph * TAU)
		var env := tt / a if tt < a else exp(-6.9 * (tt - a) / maxf(0.01, dur - a))
		buf[idx] += v * gain * env

func _noise(buf: PackedFloat32Array, t: float, dur: float, gain: float, freq: float) -> void:
	var s0 := int(t * RATE)
	var n := int(dur * RATE)
	var k := clampf(freq / RATE * 6.0, 0.02, 0.95)
	var lp := 0.0
	for i in n:
		var idx := s0 + i
		if idx >= buf.size():
			break
		lp += (randf_range(-1.0, 1.0) - lp) * k
		var tt := float(i) / RATE
		buf[idx] += lp * gain * 2.0 * exp(-5.0 * tt / dur)

func _make(kind: String, extra := 0) -> AudioStreamWAV:
	var buf := PackedFloat32Array()
	buf.resize(int(RATE * 1.4))
	match kind:
		"tap": _tone(buf, 880, 0, 0.05, "triangle", 0.10)
		"tick": _tone(buf, 1320, 0, 0.035, "sine", 0.07)
		"order": _tone(buf, 1046, 0, 0.12, "sine", 0.10); _tone(buf, 1568, 0.07, 0.18, "sine", 0.08)
		"good": _tone(buf, 784, 0, 0.09, "triangle", 0.10); _tone(buf, 1175, 0.06, 0.12, "triangle", 0.08)
		"perfect":
			_tone(buf, 1046, 0, 0.10, "triangle", 0.10); _tone(buf, 1318, 0.06, 0.10, "triangle", 0.09)
			_tone(buf, 1568, 0.12, 0.18, "sine", 0.09)
		"bad": _noise(buf, 0, 0.16, 0.16, 300); _tone(buf, 150, 0, 0.18, "sawtooth", 0.07)
		"miss": _noise(buf, 0, 0.3, 0.12, 200); _tone(buf, 120, 0, 0.3, "sine", 0.09, 60)
		"coin": _tone(buf, 1568, 0, 0.06, "square", 0.06); _tone(buf, 2093, 0.05, 0.10, "square", 0.05)
		"combo": _tone(buf, 880 * pow(1.09, mini(8, extra)), 0, 0.08, "triangle", 0.09)
		"fever":
			for i in 5:
				_tone(buf, 523 * pow(1.26, i), i * 0.055, 0.16, "triangle", 0.075)
			_noise(buf, 0, 0.5, 0.06, 3000)
		"door": _tone(buf, 660, 0, 0.06, "sine", 0.07, 990)
		"boss":
			for d in [0, 3, 7]:
				_tone(buf, hz(45 + d), 0, 0.6, "sawtooth", 0.055)
			_noise(buf, 0, 0.5, 0.10, 120)
		"start":
			for i in 4:
				_tone(buf, hz(60 + [0, 4, 7, 12][i]), i * 0.08, 0.22, "triangle", 0.075)
		"lose":
			for i in 3:
				_tone(buf, hz(57 + [0, -3, -7][i]), i * 0.18, 0.5, "sine", 0.09)
		"clear":
			for i in 5:
				_tone(buf, hz(60 + [0, 4, 7, 12, 16][i]), i * 0.1, 0.4, "triangle", 0.08)
		"steam": _noise(buf, 0, 0.24, 0.10, 3800)
		_: _tone(buf, 600, 0, 0.05, "sine", 0.05)
	# 끝의 무음 자르기
	var last := buf.size() - 1
	while last > 0 and absf(buf[last]) < 0.0005:
		last -= 1
	var bytes := PackedByteArray()
	bytes.resize((last + 1) * 2)
	for i in last + 1:
		bytes.encode_s16(i * 2, int(clampf(buf[i] * 3.2, -1.0, 1.0) * 32767.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.stereo = false
	w.data = bytes
	return w

func play(kind: String, extra := 0) -> void:
	if muted:
		return
	var key := kind + (str(mini(8, extra)) if kind == "combo" else "")
	if not cache.has(key):
		cache[key] = _make(kind, extra)
	var p := players[next_i]
	next_i = (next_i + 1) % players.size()
	p.stream = cache[key]
	p.play()

var hiss_p: AudioStreamPlayer
var hiss_on := false

# 이어지는 스팀 소리: 끊김 없이 반복되는 부드러운 잡음. 켤 때 살짝 키우고 끌 때 살짝 줄여서 딸깍 소리가 안 나게 한다
func hiss(on: bool) -> void:
	if hiss_p == null:
		hiss_p = AudioStreamPlayer.new()
		add_child(hiss_p)
		var n := RATE  # 1초짜리 반복
		var bytes := PackedByteArray()
		bytes.resize(n * 2)
		var lp := 0.0
		var lp2 := 0.0
		var raw := PackedFloat32Array()
		raw.resize(n)
		for i in n:
			lp += (randf_range(-1.0, 1.0) - lp) * 0.55
			lp2 += (lp - lp2) * 0.5
			raw[i] = lp - lp2 * 0.6
		var fade := 600  # 반복 이음새를 섞어서 매끄럽게
		for i in fade:
			var k := float(i) / fade
			raw[i] = raw[i] * k + raw[n - fade + i] * (1.0 - k)
		for i in n - fade:
			bytes.encode_s16(i * 2, int(clampf(raw[i] * 0.35, -1.0, 1.0) * 32767.0))
		bytes.resize((n - fade) * 2)
		var w := AudioStreamWAV.new()
		w.format = AudioStreamWAV.FORMAT_16_BITS
		w.mix_rate = RATE
		w.data = bytes
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_end = n - fade
		hiss_p.stream = w
		hiss_p.volume_db = -60.0
	on = on and not muted
	if on == hiss_on:
		if on and hiss_p.volume_db < -6.0:
			hiss_p.volume_db = minf(-6.0, hiss_p.volume_db + 4.0)
		elif not on and hiss_p.playing:
			hiss_p.volume_db -= 6.0
			if hiss_p.volume_db < -50.0:
				hiss_p.stop()
		return
	hiss_on = on
	if on:
		hiss_p.volume_db = -36.0
		if not hiss_p.playing:
			hiss_p.play()

func voice(key: String) -> void:
	if muted:
		return
	var path := "res://assets/audio/vo_%s.mp3" % key
	if not ResourceLoader.exists(path):
		return
	vo.stream = load(path)
	vo.play()

func music(on: bool) -> void:
	if on and not muted:
		if not bgm.playing:
			var s: AudioStreamMP3 = load("res://assets/audio/bgm_01.mp3")
			s.loop = true
			bgm.stream = s
			bgm.play()
	else:
		bgm.stop()

# 손님 주문 음성 — 오픈소스 TTS(Supertonic 3)로 미리 녹음한 「따뜻한 카페라떼 주세요」 (hee 는 피쉬보이스)
func order_voice(who: String, rec: String) -> bool:
	if muted:
		return false
	var path := "res://assets/audio/order/%s_%s.ogg" % [who, rec]
	if not ResourceLoader.exists(path):
		# 메뉴별 녹음이 없는 손님(hee — 피쉬보이스 1줄)은 인사 녹음으로
		path = "res://assets/audio/order/%s_greet.mp3" % who
		if not ResourceLoader.exists(path):
			return false
	vo.stream = load(path)
	vo.play()
	return true
