## Zombi: sokaklardan araçların, çöp konteynerlerinin ve duvarların etrafından dolaşarak
## kendi mevzisinin önüne gelir, barikatı yıkar; barikat düşerse içeri girip yolundaki
## sağ kalanlara ve kampa saldırır.
extends Node2D

const Data = preload("res://scripts/data.gd")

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
	queue_redraw()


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
	game.fx_ground.blood(position + Vector2(randf_range(-6, 6), randf_range(-6, 6)), radius * 0.5)
	if hp <= 0.0:
		dead = true
		game.on_zombie_killed(self)
		game.fx_ground.corpse(position, radius, color, facing)
		queue_free()


func _draw() -> void:
	var bob := sin(anim) * 1.4
	if is_attacking():
		bob = sin(anim * 3.0) * 1.8
	var body := color.lerp(Color.WHITE, hit_flash * 0.8)
	var side := Vector2(-facing.y, facing.x)
	draw_circle(Vector2(3, 4), radius * 0.95, Color(0, 0, 0, 0.38))
	# bacaklar
	for s in [-1.0, 1.0]:
		var leg: Vector2 = side * radius * 0.35 * s + facing * sin(anim + (0.0 if s < 0 else PI)) * radius * 0.35
		draw_circle(leg, radius * 0.3, Color(0.2, 0.2, 0.22))
	# öne uzanmış kollar
	var reach := radius * 1.25 + (sin(anim * 3.0) * 3.0 if is_attacking() else 0.0)
	for s in [-1.0, 1.0]:
		var base: Vector2 = side * radius * 0.7 * s + Vector2(0, bob)
		draw_line(base, base + facing * reach, body.darkened(0.25), maxf(2.0, radius * 0.3), true)
	draw_circle(Vector2(0, bob), radius, body.darkened(0.3))
	draw_circle(Vector2(0, bob), radius * 0.8, body.darkened(0.1))
	# yırtık giysi lekeleri
	draw_circle(side * radius * 0.3 + Vector2(0, bob), radius * 0.28, Color(0.35, 0.08, 0.06, 0.7))
	draw_circle(facing * radius * 0.3 + Vector2(0, bob), radius * 0.48, body.lightened(0.1))
	var eye_col := Color(1.0, 0.25, 0.15) if type_id == "boss" else Color(0.85, 0.9, 0.5)
	for s in [-1.0, 1.0]:
		draw_circle(facing * radius * 0.55 + side * radius * 0.18 * s + Vector2(0, bob), maxf(1.1, radius * 0.09), eye_col)
	if hp < max_hp:
		var w := radius * 2.2
		var y := -radius - 9.0
		draw_rect(Rect2(-w / 2, y, w, 3), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(-w / 2, y, w * clampf(hp / max_hp, 0, 1), 3), Color(0.9, 0.2, 0.15))
