## Oyunun ana akışı: gündüz hazırlık, gece savunma, benzin toplanınca şehirden çıkış.
extends Node2D

const Data = preload("res://scripts/data.gd")
const ZombieScript = preload("res://scripts/zombie.gd")
const PointScript = preload("res://scripts/defense_point.gd")
const MapScript = preload("res://scripts/map.gd")
const FxScript = preload("res://scripts/fx.gd")
const HudScript = preload("res://scripts/hud.gd")

enum Phase { INTRO, DAY, NIGHT, GAME_OVER, WIN }

var phase := Phase.INTRO
var nights_done := 0
var final_night := false

var fuel := Data.START_FUEL
var ammo := Data.START_AMMO
var scrap := Data.START_SCRAP
var survivors_total := Data.START_SURVIVORS
var camp_hp := Data.CAMP_MAX_HP
var hours_left := Data.DAY_HOURS
var meal_used_today := false
var meal_buff := false
var kills := 0
var night_kills := 0

var owned := {"tabanca": true, "pompali": false, "tufek": false}
var current_weapon := "tabanca"
var mag := {}
var reloading := 0.0
var fire_cd := 0.0
var trigger_held := false

var spawn_queue: Array = []
var spawn_timer := 0.0
var spawn_interval := 1.0
var zombies: Array = []

var points: Array = []
var map_node: Node2D
var zombies_root: Node2D
var fx_ground: Node2D
var fx_air: Node2D
var hud: CanvasLayer
var camera: Camera2D
var modulate_node: CanvasModulate
var camp_light: PointLight2D
var light_tex: Texture2D
var rng := RandomNumberGenerator.new()
var shake := 0.0

# --auto: kendi kendine oynayan test modu (komut satırından)
var auto_mode := false
var auto_timer := 0.0
var auto_log := []


func _ready() -> void:
	rng.randomize()
	auto_mode = "--auto" in OS.get_cmdline_user_args()
	if auto_mode:
		Engine.time_scale = 4.0
	light_tex = _make_light_texture()
	camera = Camera2D.new()
	camera.position = Vector2(640, 360)
	add_child(camera)
	camera.make_current()
	map_node = MapScript.new()
	add_child(map_node)
	fx_ground = FxScript.new()
	add_child(fx_ground)
	for i in Data.POINTS.size():
		var p = PointScript.new()
		p.setup(i, Data.POINTS[i], self, light_tex)
		p.survivors = 1
		add_child(p)
		points.append(p)
	zombies_root = Node2D.new()
	add_child(zombies_root)
	fx_air = FxScript.new()
	add_child(fx_air)
	camp_light = PointLight2D.new()
	camp_light.texture = light_tex
	camp_light.texture_scale = 1.15
	camp_light.color = Color(1.0, 0.7, 0.4)
	camp_light.position = Data.CAMP_POS
	add_child(camp_light)
	modulate_node = CanvasModulate.new()
	modulate_node.color = Data.DAY_COLOR
	add_child(modulate_node)
	for w in Data.WEAPONS:
		mag[w] = Data.WEAPONS[w]["mag"]
	hud = HudScript.new()
	add_child(hud)
	hud.setup(self)
	if auto_mode:
		start_game()
	else:
		hud.show_intro()


static func _make_light_texture() -> Texture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 256
	t.height = 256
	return t


func current_night() -> int:
	return nights_done + 1


func start_game() -> void:
	start_day(true)


# ---------------------------------------------------------------- gündüz

func start_day(first := false) -> void:
	phase = Phase.DAY
	hours_left = Data.DAY_HOURS
	meal_used_today = false
	meal_buff = false
	trigger_held = false
	if not first:
		camp_hp = minf(Data.CAMP_MAX_HP, camp_hp + Data.CAMP_DAILY_HEAL)
	_tween_light(Data.DAY_COLOR)
	hud.show_day(first)


func do_action(id: String) -> void:
	if phase != Phase.DAY:
		return
	var act: Dictionary = {}
	for a in Data.ACTIONS:
		if a["id"] == id:
			act = a
	if act.is_empty() or hours_left < int(act["hours"]):
		return
	var msg := ""
	match id:
		"fuel":
			var got := rng.randi_range(5, 10)
			fuel += got
			msg = "Benzin bulundu: +%d L" % got
			if survivors_total > 1 and rng.randf() < 0.1:
				_lose_survivor()
				msg += ". Ama bir arkadaşımız geri dönmedi."
		"ammo":
			var got := rng.randi_range(30, 60)
			ammo += got
			msg = "Cephane bulundu: +%d mermi" % got
		"scrap":
			var got := rng.randi_range(15, 25)
			scrap += got
			msg = "Malzeme toplandı: +%d" % got
		"people":
			if rng.randf() < 0.55:
				survivors_total += 1
				_assign_to_weakest()
				msg = "Yeni bir hayatta kalan ekibe katıldı!"
			else:
				msg = "Kimseyi bulamadık."
		"repair":
			if scrap < Data.REPAIR_COST:
				hud.flash("Yeterli malzeme yok (%d gerekli)" % Data.REPAIR_COST)
				return
			scrap -= Data.REPAIR_COST
			for p in points:
				p.repair(0.4)
			msg = "Barikatlar onarıldı."
		"meal":
			if meal_used_today:
				hud.flash("Bugün zaten yendi.")
				return
			meal_used_today = true
			meal_buff = true
			camp_hp = minf(Data.CAMP_MAX_HP, camp_hp + 40.0)
			msg = "Etli ekmek ziyafeti! Kamp +40, bu gece ekip daha hızlı ateş edecek."
	hours_left -= int(act["hours"])
	hud.add_log(msg)
	hud.refresh_day()


func buy(id: String) -> void:
	if phase != Phase.DAY:
		return
	if id == "fortify":
		if scrap < Data.FORTIFY_COST:
			hud.flash("Yeterli malzeme yok")
			return
		scrap -= Data.FORTIFY_COST
		for p in points:
			p.fortify(Data.FORTIFY_AMOUNT)
		hud.add_log("Barikatlar güçlendirildi: +%d dayanıklılık" % int(Data.FORTIFY_AMOUNT))
	else:
		var cost: int = Data.WEAPONS[id]["cost"]
		if owned[id] or scrap < cost:
			return
		scrap -= cost
		owned[id] = true
		current_weapon = id
		hud.add_log("%s alındı!" % Data.WEAPONS[id]["name"])
	hud.refresh_day()


func assigned_count() -> int:
	var n := 0
	for p in points:
		n += p.survivors
	return n


func assign(point_idx: int, delta: int) -> void:
	var p = points[point_idx]
	if delta > 0 and assigned_count() < survivors_total:
		p.survivors += 1
	elif delta < 0 and p.survivors > 0:
		p.survivors -= 1
	hud.refresh_day()


func _assign_to_weakest() -> void:
	var best = points[0]
	for p in points:
		if p.survivors < best.survivors:
			best = p
	best.survivors += 1


func _lose_survivor() -> void:
	survivors_total -= 1
	var most = points[0]
	for p in points:
		if p.survivors > most.survivors:
			most = p
	if assigned_count() > survivors_total and most.survivors > 0:
		most.survivors -= 1


func can_leave() -> bool:
	return fuel >= Data.FUEL_TARGET


# ---------------------------------------------------------------- gece

func start_night(is_final := false) -> void:
	if phase != Phase.DAY:
		return
	final_night = is_final
	phase = Phase.NIGHT
	night_kills = 0
	fx_ground.clear_all()
	spawn_queue = Data.night_wave(current_night(), final_night, rng)
	spawn_interval = maxf(0.35, 1.3 - current_night() * 0.1)
	spawn_timer = 2.0
	reloading = 0.0
	fire_cd = 0.0
	_tween_light(Data.NIGHT_COLOR)
	hud.show_night()
	if final_night:
		hud.flash("SON GECE! Sabaha kadar dayan, sonra Konya'dan çıkıyoruz.", 4.0)
	else:
		hud.flash("Gece %d başladı" % current_night(), 2.5)


func _process(delta: float) -> void:
	if shake > 0.0:
		shake = maxf(0.0, shake - delta * 18.0)
		camera.offset = Vector2(rng.randf_range(-shake, shake), rng.randf_range(-shake, shake))
	camp_light.energy = 0.85 + sin(Time.get_ticks_msec() * 0.013) * 0.08 + rng.randf() * 0.05
	match phase:
		Phase.NIGHT:
			_process_night(delta)
		Phase.DAY:
			if auto_mode:
				_auto_day()


func _process_night(delta: float) -> void:
	if not spawn_queue.is_empty():
		spawn_timer -= delta
		if spawn_timer <= 0.0:
			_spawn(spawn_queue.pop_front())
			spawn_timer = spawn_interval * rng.randf_range(0.5, 1.5)
	fire_cd = maxf(0.0, fire_cd - delta)
	if reloading > 0.0:
		reloading -= delta
		if reloading <= 0.0:
			_finish_reload()
	if trigger_held and Data.WEAPONS[current_weapon]["auto"]:
		try_fire(get_global_mouse_position())
	if auto_mode:
		_auto_night(delta)
	if spawn_queue.is_empty() and zombies.is_empty() and phase == Phase.NIGHT:
		_end_night()


func _spawn(type_id: String) -> void:
	var lane := rng.randi() % Data.LANES.size()
	var z = ZombieScript.new()
	z.setup(type_id, lane, self, nights_done)
	zombies_root.add_child(z)
	zombies.append(z)
	if type_id == "boss":
		hud.flash("DEV ZOMBİ GELİYOR! (%s)" % Data.POINTS[lane]["name"], 3.0)
		shake = 6.0


func zombies_left() -> int:
	return zombies.size() + spawn_queue.size()


func nearest_zombie(from: Vector2, max_range: float) -> Node2D:
	var best: Node2D = null
	var best_d := max_range
	for z in zombies:
		var d: float = from.distance_to(z.position)
		if d < best_d:
			best_d = d
			best = z
	return best


func zombie_at(p: Vector2, assist: float) -> Node2D:
	var best: Node2D = null
	var best_d := INF
	for z in zombies:
		var d: float = p.distance_to(z.position)
		if d <= z.radius + assist and d < best_d:
			best_d = d
			best = z
	return best


func on_zombie_killed(z) -> void:
	zombies.erase(z)
	kills += 1
	night_kills += 1
	var bonus: int = Data.ZOMBIES[z.type_id]["scrap"]
	if bonus > 0:
		scrap += bonus


func on_barricade_broken(p) -> void:
	shake = 9.0
	hud.flash("%s barikatı yıkıldı! Zombiler kampa yürüyor!" % p.point_name, 3.0, Color(1, 0.4, 0.3))


func damage_camp(amount: float) -> void:
	if phase != Phase.NIGHT:
		return
	camp_hp -= amount
	if camp_hp <= 0.0:
		camp_hp = 0.0
		_game_over()


func _end_night() -> void:
	nights_done += 1
	_tween_light(Data.DAY_COLOR)
	if final_night:
		phase = Phase.WIN
		hud.show_end(true)
		_auto_finish("WIN")
		return
	hud.add_log("Gece %d atlatıldı. %d zombi öldürüldü." % [nights_done, night_kills])
	if auto_mode:
		_auto_report()
	start_day()


func _game_over() -> void:
	phase = Phase.GAME_OVER
	trigger_held = false
	shake = 12.0
	hud.show_end(false)
	_auto_finish("LOSE")


func restart() -> void:
	get_tree().reload_current_scene()


func _tween_light(c: Color) -> void:
	var tw := create_tween()
	tw.tween_property(modulate_node, "color", c, 1.6)


# ---------------------------------------------------------------- silah

func _unhandled_input(event: InputEvent) -> void:
	if phase != Phase.NIGHT:
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		trigger_held = event.pressed
		if event.pressed:
			try_fire(get_global_mouse_position())
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1:
				switch_weapon("tabanca")
			KEY_2:
				switch_weapon("pompali")
			KEY_3:
				switch_weapon("tufek")
			KEY_R:
				start_reload()


func switch_weapon(id: String) -> void:
	if not owned[id] or id == current_weapon:
		return
	current_weapon = id
	reloading = 0.0
	fire_cd = 0.15


func try_fire(target: Vector2) -> void:
	if phase != Phase.NIGHT or reloading > 0.0 or fire_cd > 0.0:
		return
	var w: Dictionary = Data.WEAPONS[current_weapon]
	if mag[current_weapon] <= 0:
		start_reload()
		return
	mag[current_weapon] -= 1
	fire_cd = w["cooldown"]
	var origin := Data.CAMP_POS + (target - Data.CAMP_POS).normalized() * 12.0
	fx_air.flash(origin, 8.0)
	if int(w["pellets"]) > 1:
		for i in int(w["pellets"]):
			var s: float = w["spread"]
			var p := target + Vector2(rng.randf_range(-s, s), rng.randf_range(-s, s))
			var z = zombie_at(p, 3.0)
			fx_air.tracer(origin, p)
			if z:
				z.take_hit(w["damage"])
			else:
				fx_ground.dust(p)
	else:
		var z = zombie_at(target, w["assist"])
		var hit_p: Vector2 = z.position if z else target
		fx_air.tracer(origin, hit_p)
		if z:
			z.take_hit(w["damage"])
		else:
			fx_ground.dust(target)
	if mag[current_weapon] <= 0:
		start_reload()


func start_reload() -> void:
	if reloading > 0.0:
		return
	var w: Dictionary = Data.WEAPONS[current_weapon]
	if mag[current_weapon] >= int(w["mag"]):
		return
	if not w["infinite"] and ammo <= 0:
		hud.flash("Cephane bitti! Tabancaya geç (1)", 2.0, Color(1, 0.5, 0.3))
		return
	reloading = w["reload"]


func _finish_reload() -> void:
	reloading = 0.0
	var w: Dictionary = Data.WEAPONS[current_weapon]
	var need: int = int(w["mag"]) - int(mag[current_weapon])
	if w["infinite"]:
		mag[current_weapon] = w["mag"]
	else:
		var take := mini(need, ammo)
		ammo -= take
		mag[current_weapon] += take


# ---------------------------------------------------------------- otomatik test modu

func _auto_day() -> void:
	auto_timer += get_process_delta_time()
	if auto_timer < 0.2:
		return
	auto_timer = 0.0
	if not owned["tufek"] and scrap >= Data.WEAPONS["tufek"]["cost"]:
		buy("tufek")
	elif not owned["pompali"] and scrap >= Data.WEAPONS["pompali"]["cost"] + 20:
		buy("pompali")
	var unassigned := survivors_total - assigned_count()
	for i in unassigned:
		_assign_to_weakest()
	var weakest := 1.0
	for p in points:
		weakest = minf(weakest, p.hp / p.max_hp)
	if hours_left >= 1 and weakest < 0.6 and scrap >= Data.REPAIR_COST:
		do_action("repair")
	elif hours_left >= 3 and fuel < Data.FUEL_TARGET:
		do_action("fuel")
	elif hours_left >= 2 and ammo < 80:
		do_action("ammo")
	elif hours_left >= 2:
		do_action("scrap")
	elif hours_left >= 1 and not meal_used_today:
		do_action("meal")
	else:
		if owned["tufek"]:
			current_weapon = "tufek"
		start_night(can_leave())


func _auto_night(delta: float) -> void:
	auto_timer -= delta
	if auto_timer > 0.0:
		return
	auto_timer = 0.35
	var z = nearest_zombie(Data.CAMP_POS, 2000.0)
	if z:
		if current_weapon != "tabanca" and ammo <= 0 and mag[current_weapon] <= 0:
			switch_weapon("tabanca")
		try_fire(z.position + Vector2(rng.randf_range(-10, 10), rng.randf_range(-10, 10)))


func _auto_report() -> void:
	var bars := []
	for p in points:
		bars.append("%s %d/%d (%d kişi)" % [p.point_name, int(p.hp), int(p.max_hp), p.survivors])
	print("[AUTO] Gece %d bitti | kamp %d | benzin %d | cephane %d | malzeme %d | ekip %d | silah %s | %s" % [
		nights_done, int(camp_hp), int(fuel), ammo, scrap, survivors_total, current_weapon, ", ".join(bars)])


func _auto_finish(result: String) -> void:
	if not auto_mode:
		return
	_auto_report()
	print("[AUTO] SONUÇ: %s | geceler %d | toplam öldürülen %d" % [result, nights_done, kills])
	get_tree().quit()
