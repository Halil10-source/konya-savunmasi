## Mevzi barikatı: merdiven girişini kapatan kum torbası hattı ve yan tarafındaki ahşap kapı.
## Kapıdan sadece dost birimler geçebilir; zombiler barikatı yıkmak zorunda.
extends Node2D

const Data = preload("res://scripts/data.gd")

var idx := 0
var point_name := ""
var game
var m: Dictionary
var hp := 300.0
var max_hp := 300.0
var center := Vector2.ZERO
var light: PointLight2D
var font: Font
var bags: Array = []


func setup(i: int, mevzi: Dictionary, g, light_tex: Texture2D) -> void:
	idx = i
	m = mevzi
	point_name = m["name"]
	game = g
	center = m["center"]
	position = Vector2.ZERO
	max_hp = Data.BARRICADE_HP
	hp = max_hp
	font = ThemeDB.fallback_font
	var a: Vector2 = m["a"]
	var gs: Vector2 = m["gate_start"]
	var n := 7
	for k in n:
		var t := float(k) / (n - 1)
		bags.append(a.lerp(gs, t) + m["dir"] * (sin(t * PI) * 5.0))
	light = PointLight2D.new()
	light.texture = light_tex
	light.texture_scale = 0.9
	light.color = Color(1.0, 0.8, 0.55)
	light.energy = 0.9
	light.position = center - m["dir"] * 20.0
	add_child(light)


## Yol ızgarası için barikat engelleri: dostlar için kapı açık, zombiler için kapalı.
func nav_friend() -> Array:
	if hp <= 0.0:
		return []
	return [{"type": "seg", "a": m["a"], "b": m["gate_start"], "w": 16.0}]


func nav_zombie() -> Array:
	if hp <= 0.0:
		return []
	return [{"type": "seg", "a": m["a"], "b": m["b"], "w": 16.0}]


func take_damage(amount: float) -> void:
	if hp <= 0.0:
		return
	hp = maxf(0.0, hp - amount)
	if hp <= 0.0:
		game.on_barricade_broken(self)


func repair(fraction: float) -> void:
	var was_broken := hp <= 0.0
	hp = minf(max_hp, hp + max_hp * fraction)
	if was_broken and hp > 0.0:
		game.on_barricade_restored(self)


func fortify(amount: float) -> void:
	var was_broken := hp <= 0.0
	max_hp += amount
	hp += amount
	if was_broken:
		game.on_barricade_restored(self)


func survivors() -> int:
	return game.units_at_post(idx).size()


func _process(_delta: float) -> void:
	light.energy = 0.85 + sin(Time.get_ticks_msec() * 0.011 + idx) * 0.05
	queue_redraw()


func _draw() -> void:
	var alive := int(ceil(bags.size() * hp / max_hp))
	var dv: Vector2 = m["dir"]
	for k in bags.size():
		var p: Vector2 = bags[k]
		if hp > 0.0 and k < alive:
			for layer in [Vector2(2, 3), Vector2.ZERO]:
				var col := Color(0, 0, 0, 0.38) if layer != Vector2.ZERO else Color(0.47, 0.4, 0.28)
				draw_circle(p + layer, 7.0, col)
			draw_circle(p - dv * 2.0, 4.8, Color(0.56, 0.48, 0.34))
			draw_line(p - Vector2(-dv.y, dv.x) * 5.0, p + Vector2(-dv.y, dv.x) * 5.0, Color(0.38, 0.32, 0.22), 1.0)
		else:
			draw_circle(p + Vector2(randf_range(-0.3, 0.3), 0), 3.0, Color(0.42, 0.37, 0.27, 0.8))
	# kapı (ahşap)
	var gs: Vector2 = m["gate_start"]
	var b: Vector2 = m["b"]
	if hp > 0.0:
		draw_line(gs + dv * 7.0, b + dv * 7.0, Color(0.36, 0.24, 0.13), 4.0)
		for k in 4:
			var t := (float(k) + 0.5) / 4.0
			var q := gs.lerp(b, t)
			draw_line(q + dv * 3.0, q + dv * 11.0, Color(0.45, 0.31, 0.17), 3.0)
	# dayanıklılık ve isim
	var bar_pos := center + dv * 26.0 + Vector2(-26, -4)
	draw_rect(Rect2(bar_pos, Vector2(52, 5)), Color(0, 0, 0, 0.65))
	var frac := clampf(hp / max_hp, 0.0, 1.0)
	var col2 := Color(0.35, 0.8, 0.3).lerp(Color(0.9, 0.2, 0.15), 1.0 - frac)
	draw_rect(Rect2(bar_pos, Vector2(52 * frac, 5)), col2)
	var label := "%s · %d kişi" % [point_name, survivors()] if hp > 0.0 else point_name + " (YIKILDI)"
	draw_string(font, bar_pos + Vector2(-34, -5), label, HORIZONTAL_ALIGNMENT_CENTER, 120, 12,
		Color(1, 0.95, 0.85) if hp > 0.0 else Color(1, 0.45, 0.35))
