## Mevzi barikatı: merdiven girişini kapatan kum torbası hattı ve yan tarafındaki ahşap kapı.
## Kapıdan sadece dost birimler geçebilir; zombiler barikatı yıkmak zorunda.
extends Node2D

const Data = preload("res://scripts/data.gd")
const ViewScript = preload("res://scripts/actor_view.gd")

var idx := 0
var point_name := ""
var game
var m: Dictionary
var hp := 300.0
var max_hp := 300.0
var center := Vector2.ZERO
var bags: Array = []     # {node, layer}
var gate: Sprite2D
var label_pos := Vector2.ZERO   # ekranda isim/dayanıklılık çubuğunun yeri


func setup(i: int, mevzi: Dictionary, g) -> void:
	idx = i
	m = mevzi
	point_name = m["name"]
	game = g
	center = m["center"]
	position = Vector2.ZERO
	max_hp = Data.BARRICADE_HP
	hp = max_hp
	_build_visuals()


func _prop(name: String, col: int, p: Vector2, z: float) -> Sprite2D:
	var info: Dictionary = game.props_meta[name]
	var v := ViewScript.new()
	add_child(v)
	v.setup(game.props_tex, info, false, false)
	var f := int(info["frame"])
	v.region_rect = Rect2(col * f, int(info["y"]), f, f)
	v.place(game.iso, p, z)
	return v


## Kum torbası hattı (iki sıra, üç kat, şaşırtmalı) ve yanında ahşap kapı paneli.
func _build_visuals() -> void:
	var a: Vector2 = m["a"]
	var gs: Vector2 = m["gate_start"]
	var dv: Vector2 = m["dir"]
	var along := (gs - a).normalized()
	var col := posmod(roundi(atan2(along.y, along.x) / (PI / 4.0)), 4)
	var length := a.distance_to(gs)
	var n := int(length / 14.5)
	var lvl = game.level
	for layer in 3:
		for row in 2:
			var off := 0.5 if (layer + row) % 2 == 1 else 0.0
			for k in n:
				var t := (float(k) + 0.5 + off * 0.5) / float(n)
				if t > 1.0:
					continue
				var p := a.lerp(gs, t) + dv * (5.0 if row == 0 else -5.0) + Vector2(randf_range(-0.8, 0.8), randf_range(-0.8, 0.8))
				var z: float = lvl.height_at(p) + layer * 4.6
				var v := _prop("sandbag", col, p, z)
				v.modulate = Color(1, 1, 1).darkened(randf_range(0.0, 0.12))
				bags.append({"node": v, "layer": layer, "p": p})
	bags.sort_custom(func(x, y): return x["layer"] < y["layer"])
	var gm: Vector2 = gs.lerp(m["b"], 0.5) + dv * 4.0
	gate = _prop("gate", col, gm, lvl.height_at(gm))
	label_pos = game.iso.screen(center, lvl.height_at(center) + 40.0)


func _update_visuals() -> void:
	var alive := int(ceil(bags.size() * hp / max_hp))
	for k in bags.size():
		var v: Sprite2D = bags[k]["node"]
		if hp <= 0.0:
			# yıkıldı: sadece en alt katın bir kısmı dağınık kalır
			v.visible = bags[k]["layer"] == 0 and k % 3 != 0
			v.modulate = Color(0.75, 0.72, 0.68)
		else:
			v.visible = k < alive
			if v.visible and v.modulate.r < 0.8:
				v.modulate = Color(1, 1, 1)
	gate.visible = hp > 0.0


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
	_update_visuals()
