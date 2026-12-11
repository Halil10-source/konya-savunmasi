## Zombi: sokaklardan araçların, çöp konteynerlerinin ve duvarların etrafından dolaşarak
## kendi mevzisinin önüne gelir, barikatı yıkar; barikat düşerse içeri girip yolundaki
## sağ kalanlara ve kampa saldırır.
extends Node2D

const Data = preload("res://scripts/data.gd")
const ViewScript = preload("res://scripts/actor_view.gd")

enum State { WALK, ATTACK_BARRICADE, TO_CAMP, ATTACK_CAMP, ATTACK_UNIT }

var type_id := "walker"
var lane := 0
var game
var hp := 40.0
var max_hp := 40.0
var speed := 30.0
var dmg := 5.0
var radius := 10.0
var nav_kind := "small"
var color := Color.WHITE
var state := State.WALK
var path := PackedVector2Array()
var path_i := 0
var goal := Vector2.ZERO
var anim := 0.0
var hit_flash := 0.0
var dead := false
var facing := Vector2.RIGHT
var target_unit = null
var repath_timer := 0.0
var stuck_timer := 0.0
var last_pos := Vector2.ZERO
var view: Sprite2D
var sheet := "walker"
var walk_phase := 0.0
var body_h := 42.0      # vurulacak gövde ortasının yerden yüksekliği (px)
var z := 0.0


func setup(t: String, l: int, g, night: int, spawn: Vector2) -> void:
	type_id = t
	lane = l
	game = g
	var d: Dictionary = Data.ZOMBIES[t]
	max_hp = float(d["hp"]) * (1.0 + 0.07 * night)
	hp = max_hp
	speed = float(d["speed"]) * randf_range(0.85, 1.15)
	dmg = d["dmg"]
	radius = d["radius"]
	nav_kind = "large" if radius > 12.0 else "small"
	color = (d["color"] as Color).lightened(randf_range(-0.08, 0.08))
	position = spawn
	last_pos = spawn
	anim = randf() * 10.0
	walk_phase = randf()
	match t:
		"walker":
			sheet = "walker" if randf() < 0.5 else "walker2"
		_:
			sheet = t
	body_h = {"walker": 26.0, "runner": 25.0, "brute": 32.0, "boss": 52.0}.get(t, 26.0)
	var s: Dictionary = game.sheet(sheet)
	view = ViewScript.new()
	add_child(view)
	view.setup(s["tex"], s["meta"])
	view.set_xray_color(Color(1.0, 0.3, 0.25, 0.55))
	update_view()
	_go_barricade()


func mevzi() -> Dictionary:
	return game.mevzis[lane]


func barricade():
	return game.points[lane]


func _go_barricade() -> void:
	var m := mevzi()
	var side := Vector2(-m["dir"].y, m["dir"].x)
	goal = m["front"] + side * randf_range(-34.0, 34.0) + m["dir"] * randf_range(0.0, 18.0)
	state = State.WALK
	_repath()


func go_camp() -> void:
	goal = game.level.camp_target + Vector2(randf_range(-40, 40), randf_range(-14, 20))
	state = State.TO_CAMP
	_repath()


func _repath() -> void:
	path = game.nav.find_path(nav_kind, position, goal)
	if path.is_empty() and nav_kind == "large" and position.distance_to(goal) > 30.0:
		# iri zombinin sığacağı yol kalmadıysa (ör. araçlar ve ağaçlar sıkıştırdı) dar yoldan zorlar
		nav_kind = "small"
		path = game.nav.find_path(nav_kind, position, goal)
	path_i = 0
	repath_timer = 2.5


func is_attacking() -> bool:
	return state in [State.ATTACK_BARRICADE, State.ATTACK_CAMP, State.ATTACK_UNIT]


func _process(delta: float) -> void:
	if dead or game.phase != game.Phase.NIGHT:
		return
	anim += delta * speed * 0.18
	hit_flash = maxf(0.0, hit_flash - delta * 6.0)
	var bar = barricade()
	match state:
		State.WALK:
			if bar.hp <= 0.0:
				go_camp()
			elif position.distance_to(bar.center) < 44.0 + radius or _follow(delta):
				state = State.ATTACK_BARRICADE
		State.ATTACK_BARRICADE:
			if bar.hp <= 0.0:
				go_camp()
			else:
				facing = (bar.center - position).normalized()
				bar.take_damage(dmg * delta)
				_separate(delta)
		State.TO_CAMP:
			var u = game.nearest_unit(position, radius + 14.0)
			if u != null:
				target_unit = u
				state = State.ATTACK_UNIT
			elif position.distance_to(game.level.camp_target) < 46.0 or _follow(delta):
				state = State.ATTACK_CAMP
		State.ATTACK_CAMP:
			facing = (game.level.C - position).normalized()
			game.damage_camp(dmg * delta)
			_separate(delta)
		State.ATTACK_UNIT:
			if target_unit == null or target_unit.dead or position.distance_to(target_unit.position) > radius + 22.0:
				target_unit = null
				go_camp()
			else:
				facing = (target_unit.position - position).normalized()
				target_unit.take_damage(dmg * delta)
	update_view()


## Mermi izinin bittiği nokta: gövdenin ortası (dünya x, y ve yükseklik).
func hit_point() -> Vector3:
	return Vector3(position.x, position.y, z + body_h)


## Ekranda gövdenin ortası (dokunarak hedef seçmek için).
func screen_center() -> Vector2:
	return game.iso.screen(position, z + body_h)


func update_view() -> void:
	z = game.level.height_at(position)
	var m: Dictionary = view.meta
	var f: int
	if is_attacking():
		f = int(m["walk"]) + int(Time.get_ticks_msec() / 160.0 + walk_phase * 4.0) % int(m["act"])
	else:
		f = int(walk_phase * m["walk"]) % int(m["walk"])
	view.show_frame(f, ViewScript.dir_index(facing))
	view.place(game.iso, position, z)
	view.modulate = Color(1, 1, 1).lerp(Color(1.8, 1.5, 1.4), hit_flash * 0.7)


## Yolu izler. Hedefe varınca true döner.
func _follow(delta: float) -> bool:
	repath_timer -= delta
	if path.is_empty() or path_i >= path.size():
		if position.distance_to(goal) < 10.0:
			return true
		if repath_timer <= 0.0:
			_repath()
		return path.is_empty() and position.distance_to(goal) < 30.0
	var target := path[path_i]
	var to := target - position
	var step := speed * delta
	walk_phase = fmod(walk_phase + step / (40.0 if type_id != "boss" else 80.0), 1.0)
	if to.length() <= maxf(step, 3.0):
		path_i += 1
		if path_i >= path.size():
			return true
	else:
		facing = to.normalized()
		_try_move(facing * step + _separation() * delta)
	# takılırsa yeniden yol bul
	stuck_timer += delta
	if stuck_timer > 1.0:
		if position.distance_to(last_pos) < speed * 0.25:
			_repath()
		last_pos = position
		stuck_timer = 0.0
	return false


func _separation() -> Vector2:
	var push := Vector2.ZERO
	for o in game.zombies_near(position):
		if o == self:
			continue
		var d: Vector2 = position - o.position
		var min_d: float = radius + o.radius + 1.0
		var l := d.length()
		if l < min_d and l > 0.01:
			push += d / l * (min_d - l) * 9.0
	return push


func _separate(delta: float) -> void:
	_try_move(_separation() * delta)


func _try_move(v: Vector2) -> void:
	if v == Vector2.ZERO:
		return
	var nav = game.nav
	var np := position + v
	if nav.walkable_at(nav_kind, np):
		position = np
	elif nav.walkable_at(nav_kind, position + Vector2(v.x, 0)):
		position += Vector2(v.x, 0)
	elif nav.walkable_at(nav_kind, position + Vector2(0, v.y)):
		position += Vector2(0, v.y)


func take_hit(amount: float) -> void:
	if dead:
		return
	hp -= amount
	hit_flash = 1.0
	game.fx_ground.blood(position + Vector2(randf_range(-8, 8), randf_range(-8, 8)), radius * 0.5)
	game.fx_air.splash(hit_point())
	if hp <= 0.0:
		dead = true
		game.on_zombie_killed(self)
		game.fx_ground.corpse(sheet, position, facing)
		queue_free()
