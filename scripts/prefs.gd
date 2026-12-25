## Oyuncu ayarları: kayıttan bağımsız, telefonda kalır (user://ayar.json). Değişen ayar anında uygulanır.
extends RefCounted

const Lang = preload("res://scripts/lang.gd")
const FILE := "user://ayar.json"
const FX_BUS := "Efekt"
const MUS_BUS := "Muzik"

var d := {"sfx": 1.0, "mus": 0.8, "light": 1.0, "vib": true, "gfx": 1, "fps": 60, "res_k": 1.0, "show_fps": false, "tips": true, "talk": true, "lang": "", "learn": {}}
var game


func setup(p_game) -> void:
	game = p_game
	if FileAccess.file_exists(FILE):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(FILE))
		if j is Dictionary:
			for k in d:
				if j.has(k) and typeof(j[k]) == typeof(d[k]):
					d[k] = j[k]
				elif j.has(k) and d[k] is int and j[k] is float:
					d[k] = int(j[k])
	Lang.setup(String(d["lang"]))
	d["res_k"] = clampf(float(d["res_k"]) * 1.16, 0.55, 1.0)      # her açılışta bir kademe yukarı denenir
	apply()


## Arayüz kurulmadan önce yalnız dil okunur.
static func early_lang() -> void:
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(FILE)) if FileAccess.file_exists(FILE) else null
	Lang.setup(String(j.get("lang", "")) if j is Dictionary else "")


## Ses yolları bir kez kurulur (ana menüye dönünce sahne yeniden yüklenir, yollar kalır).
static func buses() -> void:
	for n in [FX_BUS, MUS_BUS]:
		if AudioServer.get_bus_index(n) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, n)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")


func put(k: String, v: Variant) -> void:
	d[k] = v
	if k == "gfx":
		d["res_k"] = 1.0
	apply()
	save()


func save() -> void:
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(d))


func apply() -> void:
	buses()
	for q in [[FX_BUS, "sfx"], [MUS_BUS, "mus"]]:
		var i := AudioServer.get_bus_index(q[0])
		var v := clampf(float(d[q[1]]), 0.0, 1.0)
		AudioServer.set_bus_mute(i, v < 0.02)
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * v, 0.0004)))      # kare eğri: kulağa düzgün artar
	RenderingServer.global_shader_parameter_set("night_gain", clampf(float(d["light"]), 0.7, 1.6))
	# 120 Hz ekranda da en çok 60 kare: fazlası telefonu ısıtır, ısınan telefon yavaşlar
	Engine.max_fps = 30 if int(d["fps"]) == 30 else 60
	if game and game.front and game.front.fx:
		game.front.fx.set_quality(int(d["gfx"]))
	if game and game.world:
		game.apply_res()
	if game and game.hud:
		game.hud.show_fps(bool(d["show_fps"]))


## Kısa titreşim (telefon): yalnız önemli anlarda.
func buzz(ms: int, power := 0.6) -> void:
	if bool(d["vib"]) and OS.has_feature("mobile"):
		Input.vibrate_handheld(ms, power)


# ------------------------------------------------------------------ öğretici: görülen ipuçları
func seen(id: String) -> bool:
	return not bool(d["tips"]) or bool((d["learn"] as Dictionary).get(id, false))


func learned(id: String) -> void:
	d["learn"][id] = true
	save()
