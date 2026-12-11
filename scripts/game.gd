## Oyunun ana akışı: gündüz hazırlık, gece savunma, benzin toplanınca şehirden çıkış.
## Komutan ve sağ kalanlar tepedeki yürüyüş yollarından mevzilere gider; zombiler sokaklardan,
## engellerin etrafından dolaşarak gelir (bkz. nav.gd, level_konya.gd).
extends Node2D

const Data = preload("res://scripts/data.gd")
const LevelScript = preload("res://scripts/level_konya.gd")
const NavScript = preload("res://scripts/nav.gd")
const UnitScript = preload("res://scripts/unit.gd")
const ZombieScript = preload("res://scripts/zombie.gd")
const PointScript = preload("res://scripts/defense_point.gd")
const MapScript = preload("res://scripts/map_iso.gd")
const IsoScript = preload("res://scripts/iso.gd")
const FxScript = preload("res://scripts/fx.gd")
const HudScript = preload("res://scripts/hud.gd")
const OverlayScript = preload("res://scripts/overlay.gd")

enum Phase { INTRO, DAY, NIGHT, GAME_OVER, WIN }

const BUCKET := 48.0

var phase := Phase.INTRO
var nights_done := 0
var final_night := false

var fuel := Data.START_FUEL
var ammo := Data.START_AMMO
var scrap := Data.START_SCRAP
var camp_hp := Data.CAMP_MAX_HP
var hours_left := Data.DAY_HOURS
var meal_used_today := false
var meal_buff := false
var kills := 0
var night_kills := 0
var rescued_total := 0
var lost_total := 0
var end_reason := ""

var owned := {"tabanca": true, "pompali": false, "tufek": false}
var current_weapon := "tabanca"
var mag := {}
var reloading := 0.0
var fire_cd := 0.0
var trigger_held := false
var range_warn_cd := 0.0

var spawn_queue: Array = []
var spawn_total := 0
var spawn_timer := 0.0
var spawn_interval := 1.0
var rescue_marks: Array = []   # gece, kalan zombi sayısı bu değerlerin altına inince sağ kalan gelir
var rescue_pending: Array = [] # {t, lane}
var zombies: Array = []
var buckets := {}

var level
var nav
var mevzis: Array = []
var points: Array = []
var hero
var units: Array = []
var map_node: Sprite2D
var iso
var sheets := {}           # karakter sprite sayfaları: ad -> {tex, meta}
var char_meta := {}
var props_tex: Texture2D
var props_meta := {}
var night_amount := 0.0
var units_root: Node2D
var zombies_root: Node2D
var fx_ground: Node2D
var fx_air: Node2D
var overlay: Node2D
var hud: CanvasLayer
var camera: Camera2D
var rng := RandomNumberGenerator.new()
var shake := 0.0

# --auto: kendi kendine oynayan test modu (komut satırından)
var auto_mode := false
var auto_timer := 0.0
var off_grid := 0          # test: engel üstünde yakalanan birim sayısı
var rebuild_ms := 0

# dokunma: kısa dokunuş = komut/ateş, sürükleme = kamerayı kaydır, iki parmak = yakınlaştır
const ZOOM_MIN := 0.45
const ZOOM_MAX := 1.8
var pressing := false
var dragging := false
var fired_on_press := false
var press_pos := Vector2.ZERO
var touches := {}
var pinch_d := 0.0


func _ready() -> void:
	rng.randomize()
	var args := OS.get_cmdline_user_args()
	auto_mode = "--auto" in args
	if auto_mode:
		Engine.time_scale = 4.0
	iso = IsoScript.new()
	iso.load_info("res://assets/map/iso.json")
	_load_sprites()
	level = LevelScript.new()
	camera = Camera2D.new()
	camera.position = iso.screen(level.C, level.H1) + Vector2(0, 40)
	camera.zoom = Vector2.ONE * (0.62 if auto_mode else 1.0)
	add_child(camera)
	camera.make_current()

	mevzis = level.mevzis
	nav = NavScript.new()
	var t0 := Time.get_ticks_msec()
	nav.add_static(level.obstacles)
	nav.set_outside_cost(level.C, level.R + 2.0, 8.0)

	map_node = MapScript.new()
	add_child(map_node)
	map_node.setup(iso)
	fx_ground = FxScript.new()
	add_child(fx_ground)
	fx_ground.setup(self, "ground")
	for i in mevzis.size():
		var p = PointScript.new()
		p.setup(i, mevzis[i], self)
		add_child(p)
		points.append(p)
	_rebuild_nav()
	# kamp noktaları çadır, sandık ve ateşin üstüne denk gelmesin
	level.hero_spot = _walkable(level.hero_spot)
	for i in level.camp_spots.size():
		level.camp_spots[i] = _walkable(level.camp_spots[i])
	print("Yol ızgarası hazır: %d ms (yeniden kurma %d ms)" % [Time.get_ticks_msec() - t0, rebuild_ms])

	units_root = Node2D.new()
	add_child(units_root)
	zombies_root = Node2D.new()
	add_child(zombies_root)
	fx_air = FxScript.new()
	add_child(fx_air)
	fx_air.setup(self, "air")
	overlay = OverlayScript.new()
	add_child(overlay)
	overlay.setup(self)

	hero = UnitScript.new()
	hero.setup(self, true)
	hero.position = level.hero_spot
	units_root.add_child(hero)
	for i in Data.START_SURVIVORS:
		var u = _new_survivor(level.camp_spots[i % level.camp_spots.size()])
		_place_at_post(u, i % mevzis.size(), true)

	for w in Data.WEAPONS:
		mag[w] = Data.WEAPONS[w]["mag"]
	hud = HudScript.new()
	add_child(hud)
	hud.setup(self)
	if "--nav" in args:
		overlay.toggle_nav()
	if "--navtest" in args:
		_nav_test()
		get_tree().quit()
		return
	if auto_mode:
		start_game()
	else:
		hud.show_intro()


func _load_sprites() -> void:
	var cm = JSON.parse_string(FileAccess.get_file_as_string("res://assets/characters/characters.json"))
	char_meta = cm if cm is Dictionary else {}
	var pm = JSON.parse_string(FileAccess.get_file_as_string("res://assets/props/props.json"))
	props_meta = pm if pm is Dictionary else {}
	props_tex = load("res://assets/props/props.png")


## Karakter sprite sayfası (Blender'da 3D modelden 8 yönde render, tools/blender/build_characters.py).
func sheet(name: String) -> Dictionary:
	if not sheets.has(name):
		if not char_meta.has(name):
			name = "walker" if not name in ["hero", "survivor1", "survivor2", "survivor3", "civilian"] else "hero"
		if not sheets.has(name):
			sheets[name] = {"tex": load("res://assets/characters/%s.png" % name), "meta": char_meta[name]}
	return sheets[name]


func _walkable(p: Vector2) -> Vector2:
	if nav.walkable_at("friend", p):
		return p
	return nav.center_of(nav.nearest_walkable("friend", nav.cell_of(p)))


func _rebuild_nav() -> void:
	var t0 := Time.get_ticks_msec()
	nav.friend_extra.clear()
	nav.zombie_extra.clear()
	for p in points:
		nav.friend_extra.append_array(p.nav_friend())
		nav.zombie_extra.append_array(p.nav_zombie())
	nav.rebuild()
	rebuild_ms = Time.get_ticks_msec() - t0
	if overlay and overlay.show_nav:
		overlay.refresh_nav()


func current_night() -> int:
	return nights_done + 1


func start_game() -> void:
	start_day(true)


# ---------------------------------------------------------------- birimler

func _new_survivor(pos: Vector2):
	var u = UnitScript.new()
	u.setup(self, false)
	u.position = pos
	units_root.add_child(u)
	units.append(u)
	return u


func team() -> Array:
	var out: Array = []
	for u in units:
		if u.joined and not u.dead:
			out.append(u)
	return out


func survivors_total() -> int:
	return team().size()


func waiting_units() -> Array:
	var out: Array = []
	for u in team():
		if u.post < 0:
			out.append(u)
	return out


func units_at_post(i: int) -> Array:
	var out: Array = []
	for u in units:
		if u.post == i and not u.dead:
			out.append(u)
	return out


func _free_slot(i: int) -> int:
	var used := {}
	for u in units_at_post(i):
		used[u.slot] = true
	for k in Data.MAX_PER_MEVZI:
		if not used.has(k):
			return k
	return -1


func _free_camp_spot() -> int:
	var used := {}
	for u in units:
		if u.post < 0 and not u.dead:
			used[u.slot] = true
	for k in level.camp_spots.size():
		if not used.has(k):
			return k
	return rng.randi() % level.camp_spots.size()


func _place_at_post(u, i: int, instant := false) -> bool:
	var s := _free_slot(i)
	if s < 0:
		return false
	u.post = i
	u.slot = s
	var target: Vector2 = mevzis[i]["slots"][s]
	if instant:
		u.position = target
		u.moving = false
		u.arrived = true
		u.aim = mevzis[i]["dir"]
	else:
		u.go_to(target)
	return true


func _send_to_camp(u) -> void:
	u.post = -1
	u.slot = _free_camp_spot()
	var spot: Vector2 = level.camp_spots[u.slot]
	u.go_to(spot + Vector2(rng.randf_range(-6, 6), rng.randf_range(-6, 6)))


## Mevziye bir kişi ekle (+1, kamptaki en yakın bekleyen) veya çıkar (−1, kampa döner).
func assign(i: int, delta: int) -> void:
	if phase == Phase.GAME_OVER or phase == Phase.WIN:
		return
	if delta > 0:
		if units_at_post(i).size() >= Data.MAX_PER_MEVZI:
			hud.flash("%s mevzisi dolu (en fazla %d kişi)" % [mevzis[i]["name"], Data.MAX_PER_MEVZI])
			return
		var best = null
		var best_d := INF
		for u in waiting_units():
			var d: float = u.position.distance_to(mevzis[i]["center"])
			if d < best_d:
				best_d = d
				best = u
		if best == null:
			hud.flash("Kampta bekleyen kimse yok")
			return
		_place_at_post(best, i)
	else:
		var list := units_at_post(i)
		if list.is_empty():
			return
		var last = list[0]
		for u in list:
			if u.slot > last.slot:
				last = u
		_send_to_camp(last)
	hud.refresh()


func hero_spot(i: int) -> Vector2:
	if i < 0:
		return level.hero_spot
	var m: Dictionary = mevzis[i]
	return m["gate_mid"] - m["dir"] * 22.0


## Komutanı bir mevziye (0..2) veya kampa (-1) gönder.
func send_hero(i: int) -> void:
	if hero.dead or phase == Phase.GAME_OVER or phase == Phase.WIN:
		return
	hero.post = i
	if not hero.go_to(hero_spot(i)):
		hud.flash("Oraya yol yok")


func move_hero(p: Vector2) -> void:
	if hero.dead:
		return
	hero.post = -2
	if not hero.go_to(p):
		hud.flash("Oraya yol yok")


## Komutan yanındaysa mevzideki ekip daha hızlı ve isabetli ateş eder.
func survivor_rate(u) -> float:
	var r := 0.75 if meal_buff else 1.0
	if not hero.dead and u.position.distance_to(hero.position) < 120.0:
		r *= 0.8
	return r


func nearest_unit(from: Vector2, max_d: float):
	var best = null
	var best_d := max_d
	for u in units + [hero]:
		if u.dead:
			continue
		var d: float = from.distance_to(u.position) - u.radius
		if d < best_d:
			best_d = d
			best = u
	return best


func on_rescue_arrived(u) -> void:
	rescued_total += 1
	u.post = -1
	u.slot = _free_camp_spot()
	hud.flash("Yeni sağ kalan kampa ulaştı! Bir mevziye yerleştir.", 3.0, Color(0.7, 1, 0.7))
	hud.refresh()


func on_unit_died(u) -> void:
	if u == hero:
		end_reason = "hero"
		fx_ground.corpse(u.sheet, u.position, u.facing)
		u.visible = false
		_game_over()
		return
	lost_total += 1
	fx_ground.corpse(u.sheet if u.joined else "civilian", u.position, u.facing)
	units.erase(u)
	u.queue_free()
	hud.flash("Bir arkadaşımızı kaybettik!", 2.5, Color(1, 0.5, 0.4))
	hud.refresh()


# ---------------------------------------------------------------- gündüz

func start_day(first := false) -> void:
	phase = Phase.DAY
	hours_left = Data.DAY_HOURS
	meal_used_today = false
	meal_buff = false
	trigger_held = false
	if not first:
		camp_hp = minf(Data.CAMP_MAX_HP, camp_hp + Data.CAMP_DAILY_HEAL)
	hero.hp = hero.max_hp
	for u in units.duplicate():
		u.hp = u.max_hp
		if not u.joined:
			# gece yolda kalan sağ kalan sabah kampa varır
			u.position = level.camp_spots[_free_camp_spot()]
			u.moving = false
			u._on_arrive()
	_tween_light(0.0)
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
			if survivors_total() > 1 and rng.randf() < 0.1:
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
				var u = _new_survivor(level.camp_spots[_free_camp_spot()])
				u.post = -1
				u.slot = _free_camp_spot()
				msg = "Yeni bir sağ kalan ekibe katıldı! Kampta bekliyor, bir mevziye yerleştir."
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
	hud.refresh()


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
	hud.refresh()


func _lose_survivor() -> void:
	var list := team()
	if list.is_empty():
		return
	var u = list[rng.randi() % list.size()]
	lost_total += 1
	units.erase(u)
	u.queue_free()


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
	spawn_total = spawn_queue.size()
	spawn_interval = maxf(0.35, 1.3 - current_night() * 0.1)
	spawn_timer = 2.0
	reloading = 0.0
	fire_cd = 0.0
	rescue_marks = [int(spawn_total * rng.randf_range(0.35, 0.65))]
	rescue_pending.clear()
	_tween_light(1.0)
	hud.show_night()
	if final_night:
		hud.flash("SON GECE! Sabaha kadar dayan, sonra Konya'dan çıkıyoruz.", 4.0)
	else:
		hud.flash("Gece %d başladı" % current_night(), 2.5)


func _process(delta: float) -> void:
	if shake > 0.0:
		shake = maxf(0.0, shake - delta * 18.0)
		camera.offset = Vector2(rng.randf_range(-shake, shake), rng.randf_range(-shake, shake))
	_keyboard_pan(delta)
	range_warn_cd = maxf(0.0, range_warn_cd - delta)
	_rebuild_buckets()
	match phase:
		Phase.NIGHT:
			_process_night(delta)
		Phase.DAY:
			if auto_mode:
				_auto_day()
	if auto_mode:
		_check_grid()


func _rebuild_buckets() -> void:
	buckets.clear()
	for z in zombies:
		var k := Vector2i(floori(z.position.x / BUCKET), floori(z.position.y / BUCKET))
		if buckets.has(k):
			buckets[k].append(z)
		else:
			buckets[k] = [z]


func zombies_near(p: Vector2) -> Array:
	var out: Array = []
	var k := Vector2i(floori(p.x / BUCKET), floori(p.y / BUCKET))
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var kk := k + Vector2i(dx, dy)
			if buckets.has(kk):
				out.append_array(buckets[kk])
	return out


func _process_night(delta: float) -> void:
	if not spawn_queue.is_empty():
		spawn_timer -= delta
		if spawn_timer <= 0.0:
			_spawn(spawn_queue.pop_front())
			spawn_timer = spawn_interval * rng.randf_range(0.5, 1.5)
	if not rescue_marks.is_empty() and spawn_queue.size() <= rescue_marks[0]:
		rescue_marks.pop_front()
		_announce_rescue()
	for r in rescue_pending.duplicate():
		r["t"] -= delta
		if r["t"] <= 0.0:
			rescue_pending.erase(r)
			_spawn_rescue(r["lane"])
	fire_cd = maxf(0.0, fire_cd - delta)
	if reloading > 0.0:
		reloading -= delta
		if reloading <= 0.0:
			_finish_reload()
	if trigger_held and Data.WEAPONS[current_weapon]["auto"]:
		try_fire_screen(get_global_mouse_position())
	if auto_mode:
		_auto_night(delta)
	if phase == Phase.NIGHT and spawn_queue.is_empty() and zombies.is_empty() and rescue_pending.is_empty():
		_end_night()


func _spawn(type_id: String) -> void:
	var lane := rng.randi() % mevzis.size()
	var m: Dictionary = mevzis[lane]
	var side := Vector2(-m["dir"].y, m["dir"].x)
	var p: Vector2 = m["spawn"] + side * rng.randf_range(-34.0, 34.0)
	var z = ZombieScript.new()
	z.setup(type_id, lane, self, nights_done, p)
	zombies_root.add_child(z)
	zombies.append(z)
	if type_id == "boss":
		hud.flash("DEV ZOMBİ GELİYOR! (%s)" % m["name"], 3.0)
		shake = 6.0


## Sokakta sağ kalanlar görüldü: zombisi en az olan sokaktan tepeye koşacaklar.
func _announce_rescue() -> void:
	var counts := []
	for i in mevzis.size():
		counts.append(0)
	for z in zombies:
		counts[z.lane] += 1
	var lane := 0
	for i in mevzis.size():
		if counts[i] < counts[lane] or (counts[i] == counts[lane] and rng.randf() < 0.5):
			lane = i
	var n := rng.randi_range(Data.RESCUE_MIN, Data.RESCUE_MAX)
	for k in n:
		rescue_pending.append({"t": 0.6 + k * 1.1, "lane": lane})
	var who := "Bir sağ kalan" if n == 1 else "%d sağ kalan" % n
	hud.flash("%s %s sokağından tepeye koşuyor! Kapıyı koru." % [who, mevzis[lane]["name"]], 3.5, Color(0.7, 1, 0.7))


func _spawn_rescue(lane: int) -> void:
	var m: Dictionary = mevzis[lane]
	var side := Vector2(-m["dir"].y, m["dir"].x)
	var start: Vector2 = m["spawn"].lerp(level.C, 0.18) + side * rng.randf_range(-20.0, 20.0)
	start = nav.center_of(nav.nearest_walkable("friend", nav.cell_of(start)))
	var u = _new_survivor(start)
	u.set_civilian()
	u.speed = Data.RESCUE_SPEED * rng.randf_range(0.95, 1.05)
	u.post = -1
	u.slot = _free_camp_spot()
	u.go_to(level.camp_spots[u.slot])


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


## Ekranda dokunulan noktadaki zombi: ayaktan başa uzanan gövdeye en yakın olan.
func zombie_at_screen(s: Vector2, assist: float) -> Node2D:
	var best: Node2D = null
	var best_d := INF
	for z in zombies:
		var foot: Vector2 = iso.screen(z.position, z.z)
		var head: Vector2 = iso.screen(z.position, z.z + z.body_h * 2.0)
		var q := Geometry2D.get_closest_point_to_segment(s, foot, head)
		var d := s.distance_to(q)
		if d <= z.radius * 0.9 + assist and d < best_d:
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
	_rebuild_nav()
	for z in zombies:
		if z.lane == p.idx:
			z.go_camp()
		else:
			z.path_i = z.path.size()  # yollar değişti: bir sonraki adımda yeniden hesapla
	hud.flash("%s barikatı yıkıldı! Zombiler içeri giriyor!" % p.point_name, 3.0, Color(1, 0.4, 0.3))


func on_barricade_restored(_p) -> void:
	_rebuild_nav()


func damage_camp(amount: float) -> void:
	if phase != Phase.NIGHT:
		return
	camp_hp -= amount
	if camp_hp <= 0.0:
		camp_hp = 0.0
		end_reason = "camp"
		_game_over()


func _end_night() -> void:
	nights_done += 1
	_tween_light(0.0)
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
	if phase == Phase.GAME_OVER:
		return
	phase = Phase.GAME_OVER
	trigger_held = false
	shake = 12.0
	hud.show_end(false)
	_auto_finish("LOSE (%s)" % end_reason)


func restart() -> void:
	get_tree().reload_current_scene()


func _tween_light(target: float) -> void:
	var tw := create_tween()
	tw.tween_method(_set_night, night_amount, target, 2.0)


func _set_night(v: float) -> void:
	night_amount = v
	map_node.set_night(v)


# ---------------------------------------------------------------- dokunma ve silah

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_N:
				overlay.toggle_nav()
			KEY_1:
				switch_weapon("tabanca")
			KEY_2:
				switch_weapon("pompali")
			KEY_3:
				switch_weapon("tufek")
			KEY_R:
				start_reload()
			KEY_Q:
				send_hero(0)
			KEY_W:
				send_hero(1)
			KEY_E:
				send_hero(2)
			KEY_C:
				send_hero(-1)
			KEY_H:
				focus_hero()
		return
	# iki parmakla yakınlaştırma
	if event is InputEventScreenTouch:
		if event.pressed:
			touches[event.index] = event.position
		else:
			touches.erase(event.index)
		if touches.size() >= 2:
			dragging = true
			trigger_held = false
			pinch_d = _pinch_distance()
		return
	if event is InputEventScreenDrag:
		touches[event.index] = event.position
		if touches.size() >= 2:
			var d := _pinch_distance()
			if pinch_d > 0.0 and d > 0.0:
				zoom_at(d / pinch_d, _pinch_center())
			pinch_d = d
		return
	if event is InputEventMagnifyGesture:
		zoom_at(event.factor, event.position)
		return
	if event is InputEventPanGesture:
		camera.position += event.delta * 12.0 / camera.zoom.x
		_clamp_camera()
		return
	if event is InputEventMouseButton:
		if event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom_at(1.1, event.position)
			return
		if event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom_at(1.0 / 1.1, event.position)
			return
		if event.button_index != MOUSE_BUTTON_LEFT:
			return
		if event.pressed:
			pressing = true
			dragging = false
			fired_on_press = false
			press_pos = event.position
			# gece zombiye dokunmak hemen ateş eder (otomatik silahta basılı tutunca devam eder)
			if phase == Phase.NIGHT:
				var s := get_global_mouse_position()
				if zombie_at_screen(s, Data.WEAPONS[current_weapon]["assist"] + 6.0) != null:
					fired_on_press = true
					trigger_held = true
					try_fire_screen(s)
		else:
			pressing = false
			trigger_held = false
			if not dragging and not fired_on_press:
				_tap(get_global_mouse_position())
		return
	if event is InputEventMouseMotion and pressing:
		if not dragging and not fired_on_press and event.position.distance_to(press_pos) > 14.0:
			dragging = true
		if dragging and touches.size() < 2:
			camera.position -= event.relative / camera.zoom.x
			_clamp_camera()


## Kısa dokunuş: gece boş yere = ateş (menzil içindeyse), tepenin içi = komutan oraya yürür.
func _tap(s: Vector2) -> void:
	if phase == Phase.GAME_OVER or phase == Phase.WIN or phase == Phase.INTRO:
		return
	var p: Vector2 = iso.pick_ground(s, level.height_at)
	if p.distance_to(level.C) < level.R - 8.0:
		move_hero(p)
	elif phase == Phase.NIGHT:
		try_fire_screen(s)


func _pinch_distance() -> float:
	var k := touches.keys()
	return (touches[k[0]] - touches[k[1]]).length() if k.size() >= 2 else 0.0


func _pinch_center() -> Vector2:
	var k := touches.keys()
	return (touches[k[0]] + touches[k[1]]) * 0.5 if k.size() >= 2 else get_viewport().get_visible_rect().size * 0.5


## Ekrandaki bir noktayı sabit tutarak yakınlaştır.
func zoom_at(factor: float, screen_pos: Vector2) -> void:
	var before := _screen_to_canvas(screen_pos)
	var z := clampf(camera.zoom.x * factor, ZOOM_MIN, ZOOM_MAX)
	camera.zoom = Vector2(z, z)
	var after := _screen_to_canvas(screen_pos)
	camera.position += before - after
	_clamp_camera()


func _screen_to_canvas(sp: Vector2) -> Vector2:
	return camera.position + (sp - get_viewport().get_visible_rect().size * 0.5) / camera.zoom.x


func _clamp_camera() -> void:
	var r: Rect2 = map_node.rect()
	var half := get_viewport().get_visible_rect().size * 0.5 / camera.zoom.x
	var lo := r.position + half
	var hi := r.end - half
	camera.position.x = clampf(camera.position.x, lo.x, maxf(lo.x, hi.x)) if hi.x > lo.x else r.get_center().x
	camera.position.y = clampf(camera.position.y, lo.y, maxf(lo.y, hi.y)) if hi.y > lo.y else r.get_center().y


func focus_hero() -> void:
	var tw := create_tween()
	tw.tween_property(camera, "position", iso.screen(hero.position, hero.z), 0.4).set_trans(Tween.TRANS_SINE)
	tw.tween_callback(_clamp_camera)


func _keyboard_pan(delta: float) -> void:
	var v := Vector2.ZERO
	if Input.is_key_pressed(KEY_LEFT) or Input.is_key_pressed(KEY_A):
		v.x -= 1
	if Input.is_key_pressed(KEY_RIGHT) or Input.is_key_pressed(KEY_D):
		v.x += 1
	if Input.is_key_pressed(KEY_UP):
		v.y -= 1
	if Input.is_key_pressed(KEY_DOWN) or Input.is_key_pressed(KEY_S):
		v.y += 1
	if v != Vector2.ZERO:
		camera.position += v.normalized() * 700.0 * delta / camera.zoom.x
		_clamp_camera()


func switch_weapon(id: String) -> void:
	if not owned[id] or id == current_weapon:
		return
	current_weapon = id
	reloading = 0.0
	fire_cd = 0.15


## Ekrandaki bir noktaya ateş: üstünde zombi varsa ona, yoksa o noktadaki zemine.
func try_fire_screen(s: Vector2) -> void:
	if phase != Phase.NIGHT:
		return
	var w: Dictionary = Data.WEAPONS[current_weapon]
	var z = zombie_at_screen(s, w["assist"])
	if z:
		try_fire(z.position, z)
	else:
		try_fire(iso.pick_ground(s, level.height_at), null)


func try_fire(target: Vector2, target_z = null) -> void:
	if phase != Phase.NIGHT or hero.dead or reloading > 0.0 or fire_cd > 0.0:
		return
	var w: Dictionary = Data.WEAPONS[current_weapon]
	if hero.position.distance_to(target) > Data.HERO_RANGE:
		if range_warn_cd <= 0.0:
			hud.flash("Menzil dışı — komutanı o mevziye gönder", 1.6, Color(1, 0.75, 0.4))
			range_warn_cd = 1.6
		return
	if mag[current_weapon] <= 0:
		start_reload()
		return
	mag[current_weapon] -= 1
	fire_cd = w["cooldown"]
	hero.aim = (target - hero.position).normalized()
	hero.shot_fired()
	var origin: Vector3 = hero.muzzle()
	fx_air.flash(origin, 8.0)
	if int(w["pellets"]) > 1:
		for i in int(w["pellets"]):
			var sp: float = w["spread"]
			var p := target + Vector2(rng.randf_range(-sp, sp), rng.randf_range(-sp, sp))
			var z = zombie_at(p, 3.0)
			if z:
				fx_air.tracer(origin, z.hit_point())
				z.take_hit(w["damage"])
			else:
				fx_air.tracer(origin, Vector3(p.x, p.y, level.height_at(p)))
				fx_ground.dust(p)
	else:
		var z = target_z if target_z != null and is_instance_valid(target_z) and not target_z.dead else zombie_at(target, w["assist"])
		if z:
			fx_air.tracer(origin, z.hit_point())
			z.take_hit(w["damage"])
		else:
			fx_air.tracer(origin, Vector3(target.x, target.y, level.height_at(target)))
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


# ---------------------------------------------------------------- testler

## Kimse engelin üstünde durmamalı (her karede kontrol, sadece --auto)
func _check_grid() -> void:
	for z in zombies:
		if not nav.walkable_at(z.nav_kind, z.position):
			off_grid += 1
			if off_grid < 12:
				print("[IHLAL] zombi %s %s durum %d poz %s" % [z.type_id, z.nav_kind, z.state, z.position])
	for u in units + [hero]:
		if not u.dead and u.moving and not nav.walkable_at("friend", u.position):
			off_grid += 1
			if off_grid < 12:
				print("[IHLAL] birim hero=%s post %d poz %s" % [u.is_hero, u.post, u.position])


func _nav_test() -> void:
	print("[NAV] yeniden kurma: %d ms" % rebuild_ms)
	var t0 := Time.get_ticks_msec()
	for i in mevzis.size():
		var m: Dictionary = mevzis[i]
		for j in mevzis.size():
			if i == j:
				continue
			var p: PackedVector2Array = nav.find_path("friend", hero_spot(i), hero_spot(j))
			var outside := 0
			var prev := hero_spot(i)
			var length := 0.0
			for q in p:
				length += prev.distance_to(q)
				prev = q
				if q.distance_to(level.C) > level.R:
					outside += 1
			print("[NAV] komutan %s -> %s: %d nokta, %d px, dışarı çıkan nokta %d" % [m["name"], mevzis[j]["name"], p.size(), int(length), outside])
		for s in m["slots"]:
			if nav.find_path("friend", level.hero_spot, s).is_empty():
				print("[NAV] HATA: kamptan %s yuvasına yol yok" % m["name"])
		for kind in ["small", "large"]:
			var a: PackedVector2Array = nav.find_path(kind, m["spawn"], m["front"])
			print("[NAV] %s zombi %s: sokak -> barikat önü %s" % [kind, m["name"], "OK %d nokta" % a.size() if not a.is_empty() else "YOL YOK"])
	# barikatlar yıkılmış gibi: zombi kampa ulaşabiliyor mu?
	for p in points:
		p.hp = 0.0
	_rebuild_nav()
	print("[NAV] yeniden kurma (barikatsız): %d ms" % rebuild_ms)
	for m in mevzis:
		for kind in ["small", "large"]:
			var a: PackedVector2Array = nav.find_path(kind, m["front"], level.camp_target)
			print("[NAV] %s zombi %s: barikat önü -> kamp %s" % [kind, m["name"], "OK %d nokta" % a.size() if not a.is_empty() else "YOL YOK"])
	print("[NAV] testler %d ms" % (Time.get_ticks_msec() - t0))
	_dump_grid(OS.get_environment("NAV_DUMP"))
	# iri zombi için darboğaz taraması: tepe merkezinden dışarı her açıda yürünebilir mi?
	for m in mevzis:
		var line := ""
		for r in range(60, 260, 8):
			var q: Vector2 = level.C + m["dir"] * r
			line += "#" if nav.walkable_at("large", q) else "."
		print("[NAV] %s large ışın: %s" % [m["name"], line])


## Izgarayı ve komutanın mevziler arası yollarını PNG olarak kaydeder (NAV_DUMP=dosya.png).
func _dump_grid(path: String) -> void:
	if path == "":
		return
	var img := Image.create(nav.COLS, nav.ROWS, false, Image.FORMAT_RGB8)
	for y in nav.ROWS:
		for x in nav.COLS:
			var i: int = y * nav.COLS + x
			var c := Color(0.15, 0.15, 0.15)
			if nav.static_block[i] == 1:
				c = Color(0.9, 0.9, 0.9)
			elif nav.walk["friend"][i] == 0:
				c = Color(0.6, 0.2, 0.2)
			elif nav.walk["large"][i] == 0:
				c = Color(0.2, 0.3, 0.6)
			img.set_pixel(x, y, c)
	for i in mevzis.size():
		var j := (i + 1) % mevzis.size()
		var prev := hero_spot(i)
		for q in nav.find_path("friend", hero_spot(i), hero_spot(j)):
			for k in 20:
				var c: Vector2i = nav.cell_of(prev.lerp(q, k / 20.0))
				if nav.in_bounds(c):
					img.set_pixel(c.x, c.y, Color(1, 0.85, 0.2))
			prev = q
	img.save_png(path)


func _auto_day() -> void:
	auto_timer += get_process_delta_time()
	if auto_timer < 0.2:
		return
	auto_timer = 0.0
	if not owned["tufek"] and scrap >= Data.WEAPONS["tufek"]["cost"]:
		buy("tufek")
	elif not owned["pompali"] and scrap >= Data.WEAPONS["pompali"]["cost"] + 20:
		buy("pompali")
	_auto_assign()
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


func _auto_assign() -> void:
	for u in waiting_units():
		if u.moving:
			continue
		var best := -1
		for i in mevzis.size():
			var n := units_at_post(i).size()
			if n < Data.MAX_PER_MEVZI and (best < 0 or n < units_at_post(best).size()):
				best = i
		if best >= 0:
			assign(best, 1)


func _auto_night(delta: float) -> void:
	auto_timer -= delta
	if auto_timer > 0.0:
		return
	auto_timer = 0.35
	_auto_assign()
	# komutanı en çok baskı gören mevziye gönder
	var pressure := []
	for i in mevzis.size():
		pressure.append(0.0)
	for z in zombies:
		if z.position.distance_to(mevzis[z.lane]["front"]) < 320.0:
			pressure[z.lane] += z.hp
	var worst := 0
	for i in mevzis.size():
		if pressure[i] > pressure[worst]:
			worst = i
	var target := worst if points[worst].hp > 0.0 else -1   # yıkılan mevziye girme, kampı koru
	if pressure[worst] > 0.0 and hero.post != target:
		send_hero(target)
	var z = nearest_zombie(hero.position, Data.HERO_RANGE - 5.0)
	if z:
		if current_weapon != "tabanca" and ammo <= 0 and mag[current_weapon] <= 0:
			switch_weapon("tabanca")
		try_fire(z.position + Vector2(rng.randf_range(-8, 8), rng.randf_range(-8, 8)), z if rng.randf() < 0.85 else null)


func _auto_report() -> void:
	var bars := []
	for p in points:
		bars.append("%s %d/%d (%d kişi)" % [p.point_name, int(p.hp), int(p.max_hp), p.survivors()])
	print("[AUTO] Gece %d bitti | kamp %d | komutan %d | benzin %d | cephane %d | malzeme %d | ekip %d (kurtarılan %d, kayıp %d) | engel ihlali %d | %s" % [
		nights_done, int(camp_hp), int(hero.hp), int(fuel), ammo, scrap, survivors_total(), rescued_total, lost_total, off_grid, ", ".join(bars)])


func _auto_finish(result: String) -> void:
	if not auto_mode:
		return
	_auto_report()
	print("[AUTO] SONUÇ: %s | geceler %d | toplam öldürülen %d" % [result, nights_done, kills])
	get_tree().quit()
