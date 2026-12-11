## Tepedeki bir savunma noktası: kum torbası barikat ve başındaki hayatta kalanlar.
extends Node2D

const Data = preload("res://scripts/data.gd")

var idx := 0
var point_name := ""
var game
var hp := 300.0
var max_hp := 300.0
var survivors := 0
var cooldowns: Array = []
var outward := Vector2.RIGHT
var side := Vector2.DOWN
var aim_dirs: Array = []
var light: PointLight2D
var font: Font


func setup(i: int, info: Dictionary, g, light_tex: Texture2D) -> void:
	idx = i
	point_name = info["name"]
	game = g
	position = info["pos"]
	outward = (position - Data.CAMP_POS).normalized()
	side = Vector2(-outward.y, outward.x)
	max_hp = Data.BARRICADE_HP
	hp = max_hp
	font = ThemeDB.fallback_font
	light = PointLight2D.new()
	light.texture = light_tex
	light.texture_scale = 1.0
	light.color = Color(1.0, 0.8, 0.55)
	light.energy = 0.9
	light.position = -outward * 10
	add_child(light)


func front_pos() -> Vector2:
	return position + outward * 30.0


func survivor_pos(s: int) -> Vector2:
	var spread := (float(s) - (survivors - 1) / 2.0) * 15.0
	return position - outward * 14.0 + side * spread


func take_damage(amount: float) -> void:
	if hp <= 0.0:
		return
	hp = maxf(0.0, hp - amount)
	if hp <= 0.0:
		game.on_barricade_broken(self)


func repair(fraction: float) -> void:
	hp = minf(max_hp, hp + max_hp * fraction)


func fortify(amount: float) -> void:
	max_hp += amount
	hp += amount


func _process(delta: float) -> void:
	light.energy = 0.85 + sin(Time.get_ticks_msec() * 0.011 + idx) * 0.05
	while cooldowns.size() < survivors:
		cooldowns.append(randf_range(0.1, 0.9))
		aim_dirs.append(outward)
	if cooldowns.size() > survivors:
		cooldowns.resize(survivors)
		aim_dirs.resize(survivors)
	if game.phase == game.Phase.NIGHT:
		var rate := 0.75 if game.meal_buff else 1.0
		for s in survivors:
			cooldowns[s] -= delta
			if cooldowns[s] > 0.0:
				continue
			var from := survivor_pos(s)
			var target = game.nearest_zombie(from, Data.SURVIVOR_RANGE)
			if target == null:
				cooldowns[s] = 0.15
				continue
			cooldowns[s] = Data.SURVIVOR_COOLDOWN * rate * randf_range(0.85, 1.15)
			aim_dirs[s] = (target.position - from).normalized()
			var muzzle: Vector2 = from + aim_dirs[s] * 9.0
			game.fx_air.flash(muzzle, 4.0)
			if randf() < Data.SURVIVOR_ACCURACY:
				game.fx_air.tracer(muzzle, target.position)
				target.take_hit(Data.SURVIVOR_DAMAGE)
			else:
				var miss: Vector2 = target.position + Vector2(randf_range(-20, 20), randf_range(-20, 20))
				game.fx_air.tracer(muzzle, miss)
	queue_redraw()


func _draw() -> void:
	# kum torbası barikat: hasar aldıkça torbalar eksilir
	var bags := 9
	var alive := int(ceil(bags * hp / max_hp))
	for b in bags:
		var t := float(b) / (bags - 1) - 0.5
		var p := outward * 18.0 + side * t * 62.0 + outward * (-absf(t) * 14.0)
		if hp > 0.0 and b < alive:
			draw_circle(p + Vector2(2, 3), 7.5, Color(0, 0, 0, 0.35))
			draw_circle(p, 7.5, Color(0.47, 0.4, 0.28))
			draw_circle(p - outward * 2, 5.0, Color(0.56, 0.48, 0.34))
		else:
			draw_circle(p, 3.0, Color(0.45, 0.4, 0.3, 0.8))
	# hayatta kalanlar
	for s in survivors:
		var sp := survivor_pos(s) - position
		var dir: Vector2 = aim_dirs[s] if s < aim_dirs.size() else outward
		draw_circle(sp + Vector2(2, 3), 6.5, Color(0, 0, 0, 0.35))
		draw_line(sp, sp + dir * 11.0, Color(0.12, 0.12, 0.12), 3)
		draw_circle(sp, 6.5, Color(0.3, 0.38, 0.5))
		draw_circle(sp + dir * 1.5, 3.8, Color(0.85, 0.7, 0.55))
	# barikat dayanıklılığı ve isim
	var bar_pos := outward * 18.0 + Vector2(-26, -30)
	draw_rect(Rect2(bar_pos, Vector2(52, 5)), Color(0, 0, 0, 0.6))
	var frac := clampf(hp / max_hp, 0.0, 1.0)
	var col := Color(0.35, 0.8, 0.3).lerp(Color(0.9, 0.2, 0.15), 1.0 - frac)
	draw_rect(Rect2(bar_pos, Vector2(52 * frac, 5)), col)
	var label := point_name if hp > 0.0 else point_name + " (YIKILDI)"
	draw_string(font, bar_pos + Vector2(-20, -4), label, HORIZONTAL_ALIGNMENT_CENTER, 92, 12,
		Color(1, 0.95, 0.85) if hp > 0.0 else Color(1, 0.45, 0.35))
