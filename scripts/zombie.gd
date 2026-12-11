## Tek bir zombi: yoldan barikata yürür, barikatı yıkar, sonra kampa saldırır.
extends Node2D

const Data = preload("res://scripts/data.gd")

enum State { WALK, ATTACK_BARRICADE, TO_CAMP, ATTACK_CAMP }

var type_id := "walker"
var lane := 0
var game
var hp := 40.0
var max_hp := 40.0
var speed := 30.0
var dmg := 5.0
var radius := 10.0
var color := Color.WHITE
var state := State.WALK
var path: Array = []
var path_i := 1
var offset := Vector2.ZERO
var anim := 0.0
var hit_flash := 0.0
var dead := false
var facing := Vector2.RIGHT


func setup(t: String, l: int, g, night: int) -> void:
	type_id = t
	lane = l
	game = g
	var d: Dictionary = Data.ZOMBIES[t]
	max_hp = float(d["hp"]) * (1.0 + 0.07 * night)
	hp = max_hp
	speed = float(d["speed"]) * randf_range(0.85, 1.15)
	dmg = d["dmg"]
	radius = d["radius"]
	color = (d["color"] as Color).lightened(randf_range(-0.08, 0.08))
	offset = Vector2(randf_range(-24, 24), randf_range(-24, 24))
	path = []
	for p in Data.LANES[l]["path"]:
		path.append(p + offset * 0.7)
	position = path[0]
	anim = randf() * 10.0


func barricade():
	return game.points[lane]


func _process(delta: float) -> void:
	if dead or game.phase != game.Phase.NIGHT:
		return
	anim += delta * speed * 0.18
	hit_flash = maxf(0.0, hit_flash - delta * 6.0)
	var bar = barricade()
	match state:
		State.WALK:
			var target: Vector2
			var at_end := path_i >= path.size()
			if at_end:
				if bar.hp <= 0.0:
					state = State.TO_CAMP
					return
				target = bar.front_pos() + offset * 0.55
			else:
				target = path[path_i]
			if _move_to(target, delta):
				if at_end:
					state = State.ATTACK_BARRICADE
				else:
					path_i += 1
		State.ATTACK_BARRICADE:
			if bar.hp <= 0.0:
				state = State.TO_CAMP
			else:
				bar.take_damage(dmg * delta)
		State.TO_CAMP:
			if _move_to(Data.CAMP_POS + offset * 0.9, delta):
				state = State.ATTACK_CAMP
		State.ATTACK_CAMP:
			game.damage_camp(dmg * delta)
	queue_redraw()


func _move_to(target: Vector2, delta: float) -> bool:
	var to := target - position
	var step := speed * delta
	if to.length() <= step:
		position = target
		return true
	facing = to.normalized()
	position += facing * step
	return false


func is_attacking() -> bool:
	return state == State.ATTACK_BARRICADE or state == State.ATTACK_CAMP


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
	var bob := sin(anim) * 1.6
	if is_attacking():
		bob = sin(anim * 3.0) * 2.0
	var body := color.lerp(Color.WHITE, hit_flash * 0.8)
	draw_set_transform(Vector2(0, bob))
	# gölge
	draw_circle(Vector2(3, 5), radius * 0.95, Color(0, 0, 0, 0.35))
	# kollar (öne uzanmış)
	var side := Vector2(-facing.y, facing.x)
	var arm_len := radius * 1.25 + (sin(anim * 3.0) * 3.0 if is_attacking() else 0.0)
	for s in [-1.0, 1.0]:
		var base: Vector2 = side * radius * 0.7 * s
		draw_line(base, base + facing * arm_len, body.darkened(0.25), maxf(2.0, radius * 0.32), true)
	# gövde ve kafa
	draw_circle(Vector2.ZERO, radius, body.darkened(0.15))
	draw_circle(Vector2.ZERO, radius * 0.78, body)
	draw_circle(facing * radius * 0.35, radius * 0.5, body.lightened(0.12))
	# gözler
	var eye_col := Color(1.0, 0.25, 0.15) if type_id == "boss" else Color(0.85, 0.9, 0.5)
	for s in [-1.0, 1.0]:
		draw_circle(facing * radius * 0.6 + side * radius * 0.2 * s, maxf(1.2, radius * 0.1), eye_col)
	draw_set_transform(Vector2.ZERO)
	# can çubuğu
	if hp < max_hp:
		var w := radius * 2.2
		var y := -radius - 9.0
		draw_rect(Rect2(-w / 2, y, w, 3), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(-w / 2, y, w * clampf(hp / max_hp, 0, 1), 3), Color(0.9, 0.2, 0.15))
