## Sesler çalışma anında sentezlenir (dosya yok): tüfek, makineli, patlama, siper darbeleri, ölüm, şarjör.
extends Node

const RATE := 22050
var streams := {}
var players: Array[AudioStreamPlayer] = []
var next := 0
var last := {}
var amb: AudioStreamPlayer
var rng := RandomNumberGenerator.new()
var muted := false


func _ready() -> void:
	rng.seed = 7
	for i in 20:
		var p := AudioStreamPlayer.new()
		add_child(p)
		players.append(p)
	streams["rifle"] = _gun(0.32, 900.0, 1.0, 0.9)
	streams["rifle2"] = _gun(0.28, 1300.0, 0.8, 0.7)
	streams["mg"] = _gun(0.16, 1100.0, 0.9, 0.8)
	streams["shotgun"] = _gun(0.6, 520.0, 1.7, 1.4)
	streams["smg"] = _gun(0.13, 1600.0, 0.55, 0.45)
	streams["sniper"] = _gun(0.9, 640.0, 1.6, 1.8)
	streams["pump"] = _clicks([0.0, 0.14], 0.3)
	streams["bolt"] = _clicks([0.0, 0.1, 0.24], 0.4)
	streams["explosion"] = _boom(1.6, 1.0)
	streams["explosion_small"] = _boom(0.7, 0.55)
	streams["impact_hurda"] = _thud(0.22, 300.0, 0.5, 0.35)
	streams["impact_tahta"] = _thud(0.2, 420.0, 0.6, 0.2)
	streams["impact_kum"] = _thud(0.25, 160.0, 0.2, 0.6)
	streams["impact_beton"] = _thud(0.18, 220.0, 0.35, 0.25)
	streams["impact_celik"] = _clang(0.45)
	streams["die"] = _groan(0.7, 90.0)
	streams["hit_flesh"] = _thud(0.12, 200.0, 0.3, 0.7)
	streams["reload"] = _clicks([0.0, 0.35, 0.5], 0.7)
	streams["reload_done"] = _clicks([0.0, 0.08], 0.25)
	streams["thump"] = _thud(0.3, 85.0, 0.35, 0.6)
	streams["throw"] = _whoosh(0.4)
	streams["glass"] = _glass(0.6)
	streams["click"] = _clicks([0.0], 0.08)
	streams["build"] = _clicks([0.0, 0.18, 0.36, 0.55], 0.75)
	streams["horn"] = _horn(2.6)
	amb = AudioStreamPlayer.new()
	amb.stream = _wind(6.0)
	amb.volume_db = -22.0
	add_child(amb)


func play(name: String, db := 0.0, pitch_var := 0.0) -> void:
	if muted or not streams.has(name):
		return
	var now := Time.get_ticks_msec()
	if now - int(last.get(name, -1000)) < 28:
		return
	last[name] = now
	var p := players[next]
	next = (next + 1) % players.size()
	p.stream = streams[name]
	p.volume_db = db
	p.pitch_scale = 1.0 + rng.randf_range(-pitch_var, pitch_var)
	p.play()


func ambience(on: bool, db := -22.0) -> void:
	amb.volume_db = db
	if on and not amb.playing and not muted:
		amb.play()
	elif not on:
		amb.stop()


# ------------------------------------------------------------------ sentez
func _wav(data: PackedFloat32Array, loop := false) -> AudioStreamWAV:
	var b := PackedByteArray()
	b.resize(data.size() * 2)
	for i in data.size():
		b.encode_s16(i * 2, int(clampf(data[i], -1.0, 1.0) * 32000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.data = b
	if loop:
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_end = data.size()
	return w


func _lp(x: float, y: float, a: float) -> float:
	return y + a * (x - y)


func _gun(dur: float, crack_f: float, body: float, tail: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var y1 := 0.0
	var y2 := 0.0
	for i in n:
		var t := float(i) / RATE
		var nz := rng.randf_range(-1, 1)
		y1 = _lp(nz, y1, 0.5)
		y2 = _lp(nz, y2, 0.06)
		var crack := y1 * exp(-t * 90.0) * 1.2
		var thump := sin(TAU * (crack_f * 0.09) * t * (1.0 - t * 2.0)) * exp(-t * 28.0) * body
		var rumble := y2 * exp(-t * 9.0) * 2.4 * tail
		d[i] = tanh((crack + thump + rumble) * 1.6) * 0.9
	return _wav(d)


func _boom(dur: float, k: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var y := 0.0
	var y2 := 0.0
	for i in n:
		var t := float(i) / RATE
		var nz := rng.randf_range(-1, 1)
		y = _lp(nz, y, 0.03)
		y2 = _lp(nz, y2, 0.3)
		var env := exp(-t * 3.2 / k) * minf(1.0, t * 300.0)
		var sub := sin(TAU * 48.0 * t * (1.0 - t * 0.3)) * exp(-t * 5.0) * 0.8
		var crack := y2 * exp(-t * 30.0) * 0.8
		d[i] = tanh((y * 6.0 * env + sub + crack) * 1.4) * 0.95 * k
	return _wav(d)


func _thud(dur: float, f: float, crack: float, rumble: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var y := 0.0
	for i in n:
		var t := float(i) / RATE
		var nz := rng.randf_range(-1, 1)
		y = _lp(nz, y, 0.08)
		var body := sin(TAU * f * t * (1.0 - t)) * exp(-t * 30.0)
		d[i] = tanh(body * 0.9 + nz * crack * exp(-t * 60.0) + y * rumble * 3.0 * exp(-t * 14.0)) * 0.8
	return _wav(d)


func _clang(dur: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var fs := [523.0, 1307.0, 2213.0, 3011.0]
	for i in n:
		var t := float(i) / RATE
		var s := 0.0
		for k in fs.size():
			s += sin(TAU * fs[k] * t) * exp(-t * (8.0 + k * 6.0)) / (k + 1)
		s += rng.randf_range(-1, 1) * exp(-t * 80.0) * 0.6
		d[i] = s * 0.6
	return _wav(d)


func _groan(dur: float, f0: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var ph := 0.0
	var y := 0.0
	for i in n:
		var t := float(i) / RATE
		var f := f0 * (1.2 - t * 0.5) + sin(t * 31.0) * 6.0
		ph += TAU * f / RATE
		var saw := fmod(ph / TAU, 1.0) * 2.0 - 1.0
		y = _lp(saw + rng.randf_range(-0.4, 0.4), y, 0.12)
		var env := minf(1.0, t * 12.0) * exp(-t * 3.0)
		d[i] = y * env * 0.9
	return _wav(d)


func _clicks(times: Array, dur: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	for i in n:
		var t := float(i) / RATE
		var s := 0.0
		for c in times:
			var dt: float = t - c
			if dt >= 0.0:
				s += (rng.randf_range(-1, 1) * 0.6 + sin(TAU * 2400.0 * dt)) * exp(-dt * 180.0)
				s += sin(TAU * 700.0 * dt) * exp(-dt * 60.0) * 0.4
		d[i] = s * 0.5
	return _wav(d)


func _whoosh(dur: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var y := 0.0
	for i in n:
		var t := float(i) / RATE
		var a := 0.02 + 0.2 * sin(PI * t / dur)
		y = _lp(rng.randf_range(-1, 1), y, a)
		d[i] = y * sin(PI * t / dur) * 1.4
	return _wav(d)


func _glass(dur: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	for i in n:
		var t := float(i) / RATE
		var s := rng.randf_range(-1, 1) * exp(-t * 25.0)
		for k in 5:
			s += sin(TAU * (2600.0 + k * 900.0) * t + k) * exp(-t * (14.0 + k * 4.0)) * 0.3
		d[i] = s * 0.5
	return _wav(d)


func _horn(dur: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var y := 0.0
	for i in n:
		var t := float(i) / RATE
		var env := minf(1.0, t * 6.0) * minf(1.0, (dur - t) * 3.0)
		var s := 0.0
		for f in [220.0, 277.0, 330.0]:
			s += sin(TAU * f * t + sin(TAU * 5.0 * t) * 0.3)
		y = _lp(s + rng.randf_range(-0.3, 0.3), y, 0.25)
		d[i] = tanh(y * 0.6) * env * 0.7
	return _wav(d)


func _wind(dur: float) -> AudioStreamWAV:
	var n := int(dur * RATE)
	var d := PackedFloat32Array()
	d.resize(n)
	var y := 0.0
	var y2 := 0.0
	for i in n:
		var t := float(i) / RATE
		var nz := rng.randf_range(-1, 1)
		y = _lp(nz, y, 0.01 + 0.015 * (0.5 + 0.5 * sin(TAU * t / dur * 2.0)))
		y2 = _lp(nz, y2, 0.2)
		var cross := minf(1.0, minf(t, dur - t) * 4.0)
		d[i] = (y * 5.0 + y2 * 0.05 * (0.5 + 0.5 * sin(TAU * t / dur * 3.0))) * cross
	return _wav(d, true)
