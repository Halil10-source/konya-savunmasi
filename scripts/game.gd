## Son Tren: Haydarpaşa — oyun akışı. Gece garın önündeki siperde savaş, gündüz siperlerin arkasındaki
## vagon üssünde yükseltme. Durum user:// altına kaydedilir.
extends Node2D

const Iso = preload("res://scripts/iso.gd")
const Data = preload("res://scripts/data.gd")
const Front = preload("res://scripts/front.gd")
const Back = preload("res://scripts/back.gd")
const Hud = preload("res://scripts/hud.gd")
const Sfx = preload("res://scripts/sfx.gd")
const SAVE := "user://sontren.json"
const MEN := ["survivor1", "survivor2", "survivor3", "civilian"]

var data
var iso_front
var iso_back
var front_layout: Dictionary
var back_layout: Dictionary
var barricade_meta: Dictionary
var props_meta: Dictionary
var turret_meta: Dictionary
var tex := {}
var sheets := {}
var char_meta := {}
var state := {}
var mode := "title"
var cam: Camera2D
var backdrop: ColorRect
var fog: ColorRect
var front
var back
var hud
var sfx
var auto := false
var shots_dir := ""
var test_t := 0.0
var test_step := 0


func _ready() -> void:
	randomize()
	for a in OS.get_cmdline_user_args():
		if a == "--auto":
			auto = true
		elif a.begins_with("--shots="):
			shots_dir = a.substr(8)
			auto = true
	data = Data.new()
	front_layout = _json("res://assets/scenes/front/front.json")
	back_layout = _json("res://assets/scenes/back/back.json")
	barricade_meta = _json("res://assets/barricade/barricade.json")
	props_meta = _json("res://assets/props/props.json")
	turret_meta = _json("res://assets/props/turrets.json")
	char_meta = _json("res://assets/characters/characters.json")
	iso_front = Iso.new()
	iso_front.load_dict(front_layout["iso"])
	iso_back = Iso.new()
	iso_back.load_dict(back_layout["iso"])
	for k in ["day", "dusk", "night", "depth", "ground"]:
		tex["front_" + k] = load("res://assets/scenes/front/%s.png" % k)
	for k in ["day", "depth", "ground"]:
		tex["back_" + k] = load("res://assets/scenes/back/%s.png" % k)
	tex["barricade"] = load("res://assets/barricade/barricade.png")
	tex["props"] = load("res://assets/props/props.png")
	tex["turrets"] = load("res://assets/props/turrets.png")
	for s in char_meta:
		sheets[s] = load("res://assets/characters/%s.png" % s)
	# arka plan sisi
	var bl := CanvasLayer.new()
	bl.layer = -1
	add_child(bl)
	backdrop = ColorRect.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bm := ShaderMaterial.new()
	bm.shader = load("res://shaders/backdrop.gdshader")
	backdrop.material = bm
	bl.add_child(backdrop)
	sfx = Sfx.new()
	add_child(sfx)
	front = Front.new()
	add_child(front)
	back = Back.new()
	add_child(back)
	var fl := CanvasLayer.new()
	fl.layer = 1
	add_child(fl)
	fog = ColorRect.new()
	fog.set_anchors_preset(Control.PRESET_FULL_RECT)
	fog.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fm := ShaderMaterial.new()
	fm.shader = load("res://shaders/fog_overlay.gdshader")
	fog.material = fm
	fl.add_child(fog)
	hud = Hud.new()
	add_child(hud)
	hud.setup(self)
	front.setup(self)
	back.setup(self)
	front.finished.connect(_on_night_end)
	front.visible = false
	cam = Camera2D.new()
	add_child(cam)
	cam.make_current()
	get_viewport().size_changed.connect(_fit)
	# başlıkta arkada gece sahnesi görünür
	front.visible = true
	back.visible = false
	front.apply_globals()
	set_night_look(0.75)
	RenderingServer.global_shader_parameter_set("night_amount", 0.75)
	_fit()
	hud.show_title(FileAccess.file_exists(SAVE))
	sfx.ambience(true, -24.0)


func _json(p: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(p))


func _fit() -> void:
	var vs := get_viewport_rect().size
	var r: Rect2 = (iso_front if front.visible else iso_back).map_rect()
	var z := minf(vs.x / (r.size.x * 0.95), vs.y / (r.size.y * 0.95))
	cam.zoom = Vector2(z, z)
	cam.position = r.get_center() + (Vector2(-40, 0) if front.visible else Vector2.ZERO)


func set_night_look(n: float) -> void:
	(backdrop.material as ShaderMaterial).set_shader_parameter("night", n)
	(fog.material as ShaderMaterial).set_shader_parameter("night", n)


# ------------------------------------------------------------------ durum
func lv(id: String) -> int:
	return int(state.get("lv", {}).get(id, 0))


func capacity() -> int:
	return 1 + lv("kapasite")


func bar_frac() -> float:
	var a: Array = state.get("bar_hp", [])
	if a.is_empty():
		return 1.0
	var t := 0.0
	for x in a:
		t += float(x)
	return t / a.size()


func repair_cost() -> int:
	var a: Array = state.get("bar_hp", [])
	var miss := 0.0
	for x in a:
		miss += 1.0 - float(x)
	return int(ceil(miss * (5.0 + 4.0 * lv("siper"))))


func affordable_in(b: String) -> int:
	var c := 0
	for uid in data.UPGRADES:
		if data.UPGRADES[uid]["b"] == b:
			var k: int = data.cost_of(uid, lv(uid))
			if k >= 0 and k <= state["scrap"]:
				c += 1
	return c


func _default_state() -> Dictionary:
	return {"night": 1, "scrap": 70, "lv": {}, "men": ["survivor1"], "bar_hp": [], "wire_hp": [], "final": false, "kills": 0}


func save() -> void:
	var f := FileAccess.open(SAVE, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(state))


func new_game() -> void:
	state = _default_state()
	hud.fade_through(Color(0, 0, 0), func():
		_enter_day()
		hud.toast("Haydarpaşa Garı. Gece gelmeden siperi güçlendir.", Color(1, 0.85, 0.6), 4.0)
		hud.toast("Vagonlara dokun: atölye, koğuş, revir, depo, lokomotif.", Color(0.9, 0.9, 0.85), 4.5))


func continue_game() -> void:
	if not FileAccess.file_exists(SAVE):
		new_game()
		return
	var d = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
	state = _default_state()
	if d is Dictionary:
		state.merge(d, true)
	hud.fade_through(Color(0, 0, 0), _enter_day)


func go_day() -> void:
	hud.fade_through(Color(1.0, 0.9, 0.75), _enter_day, 1.2)


func _enter_day() -> void:
	mode = "day"
	front.running = false
	front.visible = false
	front.set_process(false)
	back.visible = true
	back.enter_day()
	set_night_look(0.0)
	_fit()
	hud.show_day()
	sfx.ambience(not sfx.muted, -26.0)
	save()


func start_night() -> void:
	if mode != "day":
		return
	if lv("lokomotif") >= 5:
		state["final"] = true
	save()
	hud.close_panel()
	hud.fade_through(Color(0, 0, 0), func():
		mode = "night"
		back.active = false
		back.visible = false
		front.visible = true
		front.set_process(true)
		_fit()
		front.start_night(int(state["night"]))
		hud.show_night(int(state["night"]))
		sfx.ambience(not sfx.muted, -20.0), 1.4)


func _on_night_end(won: bool) -> void:
	var n: int = state["night"]
	if not won:
		mode = "over"
		hud.show_gameover(n)
		return
	var st: Dictionary = front.stats.duplicate()
	st["combo"] = front.best_combo
	st["bar"] = front.bar.total_frac()
	state["scrap"] += st["scrap"]
	state["kills"] = int(state.get("kills", 0)) + st["kills"]
	state["bar_hp"] = front.bar.hp_fracs()
	state["wire_hp"] = front.bar.wire_fracs()
	var extra := []
	# düşen adamlar
	var alive_men := []
	var lost := 0
	for d in front.defenders:
		if d.is_hero:
			continue
		if d.alive():
			alive_men.append(d.sheet)
		else:
			lost += 1
			if randf() < 0.3 * lv("tedavi"):
				alive_men.append(d.sheet)
				extra.append("Revir bir yaralıyı kurtardı.")
			else:
				extra.append("Bir adamımızı kaybettik.")
	if front.defenders.size() - 1 < state["men"].size():
		for i in range(front.defenders.size() - 1, state["men"].size()):
			alive_men.append(state["men"][i])
	state["men"] = alive_men
	if state.get("final", false):
		mode = "win"
		sfx.play("horn", -4.0)
		hud.show_win(n, int(state["kills"]))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE))
		return
	state["night"] = n + 1
	# sabah: yarı onarım bedava, yeni gelen
	for i in state["bar_hp"].size():
		state["bar_hp"][i] = minf(1.0, float(state["bar_hp"][i]) + 0.25)
	if state["men"].size() < capacity():
		state["men"].append(MEN[state["men"].size() % MEN.size()])
		extra.append("Sabah bir sağ kalan garın kapısına geldi.")
	mode = "results"
	hud.show_results(n, st, extra)
	save()


func buy(uid: String) -> void:
	var l := lv(uid)
	var c: int = data.cost_of(uid, l)
	if c < 0 or c > state["scrap"]:
		return
	if data.UPGRADES[uid].has("need") and lv(data.UPGRADES[uid]["need"]) <= 0:
		return
	state["scrap"] -= c
	state["lv"][uid] = l + 1
	sfx.play("build", -6.0)
	var u: Dictionary = data.UPGRADES[uid]
	hud.toast("%s: seviye %d" % [u["name"], l + 1], Color(1, 0.85, 0.5))
	if uid == "siper":
		state["bar_hp"] = []
		hud.toast("Siper yeniden kuruldu: " + data.TIERS[l + 1]["name"], Color(1, 0.85, 0.5))
	elif uid == "tel":
		state["wire_hp"] = []
	elif uid == "kapasite":
		state["men"].append(MEN[state["men"].size() % MEN.size()])
		back.enter_day()
	elif uid == "lokomotif" and l + 1 >= 5:
		hud.toast("Lokomotif hazır! Son gece yaklaşıyor.", Color(1, 0.8, 0.4), 4.0)
	back.refresh_labels()
	hud.refresh_day()
	save()


func repair() -> void:
	var c := repair_cost()
	if c <= 0 or c > state["scrap"]:
		return
	state["scrap"] -= c
	state["bar_hp"] = []
	state["wire_hp"] = []
	sfx.play("build", -6.0)
	hud.toast("Siper onarıldı.", Color(1, 0.85, 0.5))
	hud.refresh_day()
	save()


# ------------------------------------------------------------------ otomatik test (--auto, --shots=klasör)
func _process(delta: float) -> void:
	if not auto:
		return
	test_t += delta
	if mode == "night" and front.running and front.hero and OS.get_environment("ST_NOAIM") == "":
		var best = null
		var bd := INF
		for z in front.zombies:
			if z.alive() and z.state != "enter":
				var d: float = z.pos.x - (2000.0 if z.state == "breach" or z.state == "attack" else 0.0)
				if d < bd:
					bd = d
					best = z
		if best:
			front.aim = front.aim.lerp(best.pos, minf(1.0, delta * 8.0))
	if shots_dir == "":
		return
	var plan := [
		[2.0, "title"], [2.5, "new"], [5.5, "day"], [6.0, "panel"], [8.0, "panel_shot"], [8.5, "night"],
		[14.0, "n1"], [24.0, "n2"], [34.0, "n3"], [46.0, "n4"],
	]
	if OS.get_environment("ST_LONG") != "":
		plan = plan.slice(0, plan.size() - 1) + [[46.0, "n4b"], [58.0, "n5"], [70.0, "n6"], [82.0, "n7"], [95.0, "n8"]]
	if test_step < plan.size() and test_t >= plan[test_step][0]:
		var what: String = plan[test_step][1]
		test_step += 1
		match what:
			"title": _shot("01_title")
			"new":
				state = _default_state()
				state["scrap"] = 2000
				state["lv"] = {"siper": int(OS.get_environment("ST_TIER") if OS.get_environment("ST_TIER") != "" else "0"), "mayin": 1, "varil": 1, "kapasite": 6, "mg": 2, "bombaatar": 2, "mg_hiz": 1, "agl_hasar": 1, "el_bombasi": 1, "tel": int(OS.get_environment("ST_WIRE") if OS.get_environment("ST_WIRE") != "" else "0")}
				var nm := int(OS.get_environment("ST_MEN")) if OS.get_environment("ST_MEN") != "" else 5
				state["men"] = ["survivor1", "survivor2", "survivor3", "civilian", "survivor1", "survivor2", "survivor3"].slice(0, nm)
				state["night"] = int(OS.get_environment("ST_NIGHT") if OS.get_environment("ST_NIGHT") != "" else "3")
				_enter_day()
			"day": _shot("02_day")
			"panel": hud.open_building("atolye")
			"panel_shot": _shot("03_panel")
			"night": start_night()
			"n1": _shot("04_night_a")
			"n2": _shot("05_night_b")
			"n3": _shot("06_night_c")
			"n4":
				_shot("07_night_d")
				get_tree().quit()
			"n4b": _shot("07_night_d")
			"n5": _shot("08_night_e")
			"n6": _shot("09_night_f")
			"n7": _shot("10_night_g")
			"n8":
				_shot("11_night_h")
				get_tree().quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(shots_dir.path_join(name + ".png"))
	print("SHOT ", name)
