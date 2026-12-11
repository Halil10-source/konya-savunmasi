## Dost birim (komutan ve sağ kalanlar): yürüme yollarını izleyerek hareket eder, mevzide ateş eder.
extends Node2D

const Data = preload("res://scripts/data.gd")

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
	if moving:
		var target := path[path_i]
		var to := target - position
		var step := speed * delta
		anim += delta * speed * 0.25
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
	queue_redraw()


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
	var muzzle := position + aim * 10.0
	game.fx_air.flash(muzzle, 4.0)
	if randf() < Data.SURVIVOR_ACCURACY:
		game.fx_air.tracer(muzzle, target.position)
		target.take_hit(Data.SURVIVOR_DAMAGE)
	else:
		game.fx_air.tracer(muzzle, target.position + Vector2(randf_range(-22, 22), randf_range(-22, 22)))


func _draw() -> void:
	var bob := sin(anim) * 1.2 if moving else 0.0
	var side := Vector2(-aim.y, aim.x)
	if is_hero:
		draw_arc(Vector2.ZERO, radius + 5.0, 0, TAU, 28, Color(1.0, 0.82, 0.35, 0.75), 2.0, true)
	# gölge
	draw_circle(Vector2(2.5, 3.5), radius, Color(0, 0, 0, 0.38))
	# bacaklar (yürürken)
	if moving:
		for s in [-1.0, 1.0]:
			var leg: Vector2 = side * 3.0 * s + facing * sin(anim + (0.0 if s < 0 else PI)) * 4.0
			draw_circle(leg, 2.6, shirt.darkened(0.55))
	# silah
	draw_line(side * 2.5, side * 2.5 + aim * (13.0 if is_hero else 11.0), Color(0.1, 0.1, 0.1), 3.0, true)
	# gövde, omuzlar, kafa
	var body := shirt.lerp(Color(1, 0.3, 0.25), hurt_flash * 0.7)
	draw_circle(Vector2(0, bob), radius, body.darkened(0.25))
	draw_circle(Vector2(0, bob), radius * 0.8, body)
	for s in [-1.0, 1.0]:
		draw_circle(side * radius * 0.75 * s + Vector2(0, bob), radius * 0.38, body.darkened(0.1))
	draw_circle(aim * 1.5 + Vector2(0, bob), radius * 0.48, skin)
	if is_hero:
		# bere
		draw_circle(aim * 0.5 + Vector2(0, bob), radius * 0.42, Color(0.55, 0.12, 0.1))
	if hp < max_hp:
		var w := 20.0
		draw_rect(Rect2(-w / 2, -radius - 9, w, 3), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(-w / 2, -radius - 9, w * clampf(hp / max_hp, 0, 1), 3), Color(0.35, 0.85, 0.35))
