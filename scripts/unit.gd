## Dost birim (komutan ve sağ kalanlar): yürüme yollarını izleyerek hareket eder, mevzide ateş eder.
extends Node2D

const Data = preload("res://scripts/data.gd")
const ViewScript = preload("res://scripts/actor_view.gd")

var game
var is_hero := false
var unit_name := ""
var speed := 62.0
var radius := 7.0
var hp := 60.0
var max_hp := 60.0
var path := PackedVector2Array()
var path_i := 0
var moving := false
var facing := Vector2.UP
var aim := Vector2.UP
var anim := 0.0
var post := -1          # -1 = kamp, 0..2 = mevzi
var slot := -1
var arrived := false
var joined := true      # gece kurtarılan sağ kalan kampa ulaşana kadar false
var cooldown := 0.5
var hurt_flash := 0.0
var dead := false
var shirt := Color(0.3, 0.38, 0.5)
var skin := Color(0.85, 0.7, 0.55)
var view: Sprite2D
var sheet := "survivor1"
var walk_phase := 0.0
var shoot_t := 0.0      # ateş animasyonu
var z := 0.0            # ayağın bastığı zemin yüksekliği


func setup(g, hero: bool) -> void:
	game = g
	is_hero = hero
	if hero:
		unit_name = "Komutan"
		speed = Data.HERO_SPEED
		radius = 8.0
		max_hp = Data.HERO_HP
		shirt = Color(0.32, 0.36, 0.22)
	else:
		speed = Data.SURVIVOR_SPEED * randf_range(0.92, 1.08)
		max_hp = Data.SURVIVOR_HP
		var shirts := [Color(0.3, 0.38, 0.5), Color(0.45, 0.3, 0.28), Color(0.35, 0.42, 0.35),
			Color(0.5, 0.45, 0.35), Color(0.28, 0.3, 0.34)]
		shirt = shirts[randi() % shirts.size()]
		skin = Color(0.85, 0.7, 0.55).darkened(randf_range(0.0, 0.25))
	hp = max_hp
	if hero:
		sheet = "hero"
	else:
		sheet = ["survivor1", "survivor2", "survivor3"][randi() % 3]
	view = ViewScript.new()
	add_child(view)
	_apply_sheet()


func _apply_sheet() -> void:
	var s: Dictionary = game.sheet(sheet if joined else "civilian")
	view.setup(s["tex"], s["meta"])
	if is_hero:
		view.set_xray_color(Color(1.0, 0.85, 0.35, 0.65))
	else:
		view.set_xray_color(Color(0.6, 0.85, 1.0, 0.5))


## Gece kurtarılan sivil: kampa varana kadar silahsız görünür.
func set_civilian() -> void:
	joined = false
	_apply_sheet()


func go_to(target: Vector2) -> bool:
	var p: PackedVector2Array = game.nav.find_path("friend", position, target)
	if p.is_empty():
		if position.distance_to(target) < 4.0:
			moving = false
			_on_arrive()
			return true
		return false
	path = p
	path_i = 0
	moving = true
	arrived = false
	return true


func remaining_path() -> PackedVector2Array:
	var out := PackedVector2Array([position])
	for i in range(path_i, path.size()):
		out.append(path[i])
	return out


func _on_arrive() -> void:
	arrived = true
	if post >= 0:
		aim = game.mevzis[post]["dir"]
	if not joined:
		joined = true
		_apply_sheet()
		game.on_rescue_arrived(self)


func take_damage(amount: float) -> void:
	if dead:
		return
	hp -= amount
	hurt_flash = 1.0
	if hp <= 0.0:
		dead = true
		game.on_unit_died(self)


func _process(delta: float) -> void:
	if dead or game.phase == game.Phase.GAME_OVER or game.phase == game.Phase.WIN:
		return
	hurt_flash = maxf(0.0, hurt_flash - delta * 4.0)
	shoot_t = maxf(0.0, shoot_t - delta)
	if moving:
		var target := path[path_i]
		var to := target - position
		var step := speed * delta
		walk_phase = fmod(walk_phase + step / 46.0, 1.0)
		if to.length() <= step:
			position = target
			path_i += 1
			if path_i >= path.size():
				moving = false
				_on_arrive()
		else:
			facing = to.normalized()
			aim = facing
			position += facing * step
	if not is_hero and game.phase == game.Phase.NIGHT and arrived and post >= 0:
		_survivor_fire(delta)
	update_view()


func muzzle() -> Vector3:
	var p := position + aim * 14.0
	return Vector3(p.x, p.y, z + 34.0)


func shot_fired() -> void:
	shoot_t = 0.28


func update_view() -> void:
	z = game.level.height_at(position)
	var m: Dictionary = view.meta
	var f: int
	var d: int
	if moving:
		f = int(walk_phase * m["walk"]) % int(m["walk"])
		d = ViewScript.dir_index(facing)
	elif shoot_t > 0.0:
		f = int(m["walk"]) + mini(int((0.28 - shoot_t) / 0.07), int(m["act"]) - 1)
		d = ViewScript.dir_index(aim)
	elif game.phase == game.Phase.NIGHT and (post >= 0 or is_hero) and joined:
		f = int(m["walk"])   # nişan alıyor
		d = ViewScript.dir_index(aim)
	else:
		f = int(m["idle"])
		d = ViewScript.dir_index(aim)
	view.show_frame(f, d)
	view.place(game.iso, position, z)
	view.modulate = Color(1, 1, 1).lerp(Color(1.6, 0.6, 0.5), hurt_flash * 0.8)


func _survivor_fire(delta: float) -> void:
	cooldown -= delta
	if cooldown > 0.0:
		return
	var target = game.nearest_zombie(position, Data.SURVIVOR_RANGE)
	if target == null:
		cooldown = 0.15
		return
	var rate: float = game.survivor_rate(self)
	cooldown = Data.SURVIVOR_COOLDOWN * rate * randf_range(0.85, 1.15)
	aim = (target.position - position).normalized()
	shot_fired()
	var mz := muzzle()
	game.fx_air.flash(mz, 4.0)
	if randf() < Data.SURVIVOR_ACCURACY:
		game.fx_air.tracer(mz, target.hit_point())
		target.take_hit(Data.SURVIVOR_DAMAGE)
	else:
		var miss: Vector2 = target.position + Vector2(randf_range(-22, 22), randf_range(-22, 22))
		game.fx_air.tracer(mz, Vector3(miss.x, miss.y, game.level.height_at(miss)))
		game.fx_ground.dust(miss)
