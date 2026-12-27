## Ses motoru. Silahlar gerçek kayıttan (tools/gen_guns_real.py), öbür efektler tools/gen_sfx_real.py ile kurulur (assets/sfx): her sesin birkaç çeşidi vardır,
## art arda aynısı çalmaz. Dünyadaki sesler (zombi, kovan, sekme) konumlarına göre sağa/sola dağılır ve uzaklıkla
## kısılır. Ortam döngüsü (gece/gündüz), hava döngüsü (yağmur, fırtına) ve üç katmanlı müzik (drone, nabız,
## gerilim) aynı anda başlar; katmanlar gecenin gerginliğine göre yumuşakça açılıp kapanır.
extends Node

const Prefs = preload("res://scripts/prefs.gd")
const Lang = preload("res://scripts/lang.gd")
const DIR := "res://assets/sfx/"
var streams := {}
var last_var := {}
var players: Array[AudioStreamPlayer] = []
var players2d: Array[AudioStreamPlayer2D] = []
var next := 0
var next2 := 0
var last := {}
var amb: AudioStreamPlayer
var amb_kind := ""
var amb_db := -24.0
var amb_on := false
var wx: AudioStreamPlayer
var wx_kind := ""
var wx_db := -18.0
var mus: Array[AudioStreamPlayer] = []
var mus_on := false
var mus_lin := [0.0, 0.0, 0.0]
var mus_want := [0.0, 0.0, 0.0]
const MUS_DB := [-11.0, -13.0, -15.0]
var rng := RandomNumberGenerator.new()
var muted := false
var loops := {}
var asked: Array = []
var vox: AudioStreamPlayer                    # telsizdeki konuşma


func _ready() -> void:
	rng.randomize()
	# uzun döngüler arka planda açılır: ilk yağmurlu gece başlarken dosya beklemesin
	for n in ["amb_night", "rain", "storm", "train_idle"]:
		if ResourceLoader.exists(DIR + n + ".ogg"):
			ResourceLoader.load_threaded_request(DIR + n + ".ogg")
			asked.append(n)
	# ana çıkışta sert sınırlayıcı: aynı anda patlayan onlarca ses kırpılmaz, hafifçe sıkışır
	if AudioServer.get_bus_effect_count(0) == 0:
		var lim := AudioEffectHardLimiter.new()
		lim.ceiling_db = -0.6
		lim.pre_gain_db = 0.0
		AudioServer.add_bus_effect(0, lim)
	Prefs.buses()
	process_mode = Node.PROCESS_MODE_ALWAYS      # duraklatmada ortam sesi ve müzik sürer, düğmeler ses verir
	var f := FileAccess.open(DIR + "sfx.json", FileAccess.READ)
	var man: Dictionary = JSON.parse_string(f.get_as_text())
	var one: Dictionary = man["one"]
	for n in one:
		var arr: Array = []
		for i in int(one[n]):
			var s = load(DIR + "%s_%d.wav" % [n, i + 1])
			if s:
				arr.append(s)
		streams[n] = arr
	for i in 26:
		var p := AudioStreamPlayer.new()
		p.bus = Prefs.FX_BUS
		add_child(p)
		players.append(p)
	for i in 22:
		var p2 := AudioStreamPlayer2D.new()
		p2.max_distance = 1000000.0
		p2.attenuation = 0.0001
		p2.panning_strength = 0.75
		p2.bus = Prefs.FX_BUS
		add_child(p2)
		players2d.append(p2)
	amb = AudioStreamPlayer.new()
	amb.bus = Prefs.FX_BUS
	add_child(amb)
	wx = AudioStreamPlayer.new()
	wx.bus = Prefs.FX_BUS
	add_child(wx)
	for k in ["mus_drone", "mus_pulse", "mus_tension"]:
		var mp := AudioStreamPlayer.new()
		mp.stream = _loop(k)
		mp.volume_db = -80.0
		mp.bus = Prefs.MUS_BUS
		add_child(mp)
		mus.append(mp)


func _loop(n: String) -> AudioStream:
	if not loops.has(n):
		var s = ResourceLoader.load_threaded_get(DIR + n + ".ogg") if asked.has(n) else load(DIR + n + ".ogg")
		if s is AudioStreamOggVorbis:
			(s as AudioStreamOggVorbis).loop = true
		loops[n] = s
	return loops[n]


func has(n: String) -> bool:
	return streams.has(n)


func _pick(n: String) -> AudioStream:
	var arr: Array = streams[n]
	if arr.size() == 1:
		return arr[0]
	var i := rng.randi() % arr.size()
	if i == int(last_var.get(n, -1)):
		i = (i + 1 + rng.randi() % (arr.size() - 1)) % arr.size()
	last_var[n] = i
	return arr[i]


func _gate(n: String, ms: int) -> bool:
	var now := Time.get_ticks_msec()
	if now - int(last.get(n, -100000)) < ms:
		return false
	last[n] = now
	return true


## Biri konuşurken silahlar biraz geri çekilir: söz anlaşılsın.
const LOUD := ["rifle", "rifle2", "smg", "mg", "shotgun", "sniper", "explosion", "explosion_small", "thump", "mortar", "flame"]


func _duck(n: String) -> float:
	return 6.0 if vox != null and vox.playing and n in LOUD else 0.0


## Merkezde (kahramanın kulağında) çalan ses.
func play(n: String, db := 0.0, pitch_var := 0.0, gap_ms := 28) -> void:
	if muted or not streams.has(n) or not _gate(n, gap_ms):
		return
	var p := players[next]
	next = (next + 1) % players.size()
	p.stream = _pick(n)
	p.volume_db = db - _duck(n)
	p.pitch_scale = 1.0 + rng.randf_range(-pitch_var, pitch_var)
	p.play()


## Telsiz sesi: assets/voice/<dil>/<ad>.ogg. Uzunluğunu döndürür (dosya yoksa 0); "" verilirse konuşma kesilir.
func voice(n: String) -> float:
	if vox == null:
		vox = AudioStreamPlayer.new()
		vox.bus = Prefs.FX_BUS
		vox.volume_db = -5.0
		add_child(vox)
	vox.stop()
	var path := "res://assets/voice/%s/%s.ogg" % [Lang.cur, n]
	if n == "" or not ResourceLoader.exists(path):
		return 0.0
	var st: AudioStream = load(path)
	if not muted:
		vox.stream = st
		vox.play()
	return st.get_length()


## Dünyada bir noktadan gelen ses: ekrandaki yerine göre stereo, uzaklık (m) ile kısılır ve boğuklaşmaz ama azalır.
func play_at(n: String, gpos: Vector2, dist_m: float, db := 0.0, pitch_var := 0.0, gap_ms := 28) -> void:
	if muted or not streams.has(n):
		return
	var drop := clampf((dist_m - 3.0) * 0.32, 0.0, 16.0)
	if db - drop < -46.0 or not _gate(n, gap_ms):
		return
	var p := players2d[next2]
	next2 = (next2 + 1) % players2d.size()
	p.stream = _pick(n)
	p.global_position = gpos
	p.volume_db = db - drop - _duck(n)
	p.pitch_scale = 1.0 + rng.randf_range(-pitch_var, pitch_var)
	p.play()


# ------------------------------------------------------------------ ortam, hava, müzik
func ambience(on: bool, db := -22.0, kind := "") -> void:
	amb_on = on
	amb_db = db
	if kind != "" and kind != amb_kind:
		amb_kind = kind
		amb.stream = _loop("amb_" + kind)
		if amb.playing:
			amb.play()
	if amb.stream == null:
		amb_kind = "night"
		amb.stream = _loop("amb_night")
	if on and not muted:
		if not amb.playing:
			amb.volume_db = -50.0
			amb.play(rng.randf() * 40.0)
		_fade_to(amb, db, 2.0)
	else:
		_fade_to(amb, -80.0, 1.2)


func weather(kind: String, db := -16.0) -> void:
	wx_db = db
	if kind == "":
		_fade_to(wx, -80.0, 2.0, true)
		wx_kind = ""
		return
	if kind != wx_kind:
		wx_kind = kind
		wx.stream = _loop(kind)
		wx.volume_db = -50.0
		if not muted:
			wx.play(rng.randf() * 10.0)
	_fade_to(wx, db if not muted else -80.0, 2.5)


func music_start() -> void:
	mus_on = true
	if muted:
		return
	for i in mus.size():
		mus[i].volume_db = -80.0
		mus_lin[i] = 0.0
		mus[i].play()


func music_stop() -> void:
	mus_on = false
	for i in mus.size():
		mus_want[i] = 0.0


## 0..1 gerginlik: 0 boş gece (yalnız alçak drone), 0.4 kalabalık (nabız), 0.75+ ve dev: gerilim katmanı.
func music_intensity(x: float, boss := false) -> void:
	mus_want[0] = 0.55 + 0.45 * clampf(x * 2.0, 0.0, 1.0)
	mus_want[1] = clampf((x - 0.18) / 0.35, 0.0, 1.0)
	mus_want[2] = 1.0 if boss else clampf((x - 0.6) / 0.3, 0.0, 1.0)


func _process(delta: float) -> void:
	for i in mus.size():
		var want: float = mus_want[i] if mus_on and not muted else 0.0
		var spd := 0.35 if want > mus_lin[i] else 0.22
		mus_lin[i] = move_toward(mus_lin[i], want, spd * delta)
		var p := mus[i]
		if mus_lin[i] <= 0.001:
			if p.playing and not mus_on:
				p.stop()
			_vol(p, -80.0)
		else:
			_vol(p, MUS_DB[i] + linear_to_db(mus_lin[i]))


## Yalnız duyulur bir fark varsa yazar: her yazış motorun ses iş parçacığıyla paylaşılan yeni bir kayıt açar.
func _vol(p: AudioStreamPlayer, db: float) -> void:
	if absf(p.volume_db - db) > 0.08:
		p.volume_db = db


func _fade_to(p: AudioStreamPlayer, db: float, t: float, stop_after := false) -> void:
	var tw := create_tween()
	tw.tween_property(p, "volume_db", db, t)
	if stop_after or db <= -79.0:
		tw.tween_callback(p.stop)


func set_muted(v: bool) -> void:
	muted = v
	if v:
		for p in players:
			p.stop()
		for p in players2d:
			p.stop()
		amb.stop()
		wx.stop()
		for p in mus:
			p.stop()
	else:
		ambience(amb_on, amb_db)
		if wx_kind != "":
			var k := wx_kind
			wx_kind = ""
			weather(k, wx_db)
		if mus_on:
			music_start()
