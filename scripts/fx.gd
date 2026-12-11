## Efektler. Konumlar dünya koordinatında gelir, izometrik ekrana yansıtılarak çizilir.
##   mode "ground": yere düşen kan izleri ve cesetler (haritanın zemin derinliğiyle test edilir:
##                  arabanın, ağacın altında kalan kısım görünmez)
##   mode "air":    mermi izleri, namlu ateşi, kan sıçraması, toz (her şeyin üstünde)
extends Node2D

const ViewScript = preload("res://scripts/actor_view.gd")
const SHADER = preload("res://shaders/actor.gdshader")

var game
var mode := "air"
var tracers: Array = []   # {a: Vector2, b: Vector2, t}
var flashes: Array = []   # {p: Vector2, t, r}
var blood_marks: Array = []  # {pts: PackedVector2Array, t, c}
var corpses: Array = []   # {node, t}
var dusts: Array = []     # {p: Vector2, t}
var drops: Array = []     # kan damlaları {p, v, t}


func setup(g, m: String) -> void:
	game = g
	mode = m
	if mode == "ground":
		z_index = RenderingServer.CANVAS_ITEM_Z_MIN + 2
		var mat := ShaderMaterial.new()
		mat.shader = SHADER
		mat.set_shader_parameter("decal", 1.0)
		mat.set_shader_parameter("xray", 0.0)
		material = mat
	else:
		z_index = RenderingServer.CANVAS_ITEM_Z_MAX - 20


func _scr(p: Vector3) -> Vector2:
	return game.iso.screen(Vector2(p.x, p.y), p.z)


func _gscr(p: Vector2) -> Vector2:
	return game.iso.screen(p, game.level.height_at(p))


func tracer(a: Vector3, b: Vector3) -> void:
	tracers.append({"a": _scr(a), "b": _scr(b), "t": 0.07})


func flash(p: Vector3, r := 7.0) -> void:
	flashes.append({"p": _scr(p), "t": 0.06, "r": r})


func splash(p: Vector3) -> void:
	var s := _scr(p)
	for i in 7:
		var v := Vector2(randf_range(-70, 70), randf_range(-110, -20))
		drops.append({"p": s, "v": v, "t": randf_range(0.25, 0.45)})


func blood(p: Vector2, r: float) -> void:
	if blood_marks.size() > 220:
		blood_marks.pop_front()
	var c := _gscr(p)
	var pts := PackedVector2Array()
	var n := 10
	var rr := r * randf_range(0.7, 1.5)
	for i in n:
		var a := TAU * i / n
		var k := randf_range(0.55, 1.25)
		pts.append(c + Vector2(cos(a) * rr * k, sin(a) * rr * k * game.iso.se))
	blood_marks.append({"pts": pts, "t": 18.0, "c": Color(randf_range(0.22, 0.34), 0.01, 0.01, 0.85)})


func corpse(sheet: String, p: Vector2, facing: Vector2) -> void:
	if corpses.size() > 70:
		var old: Dictionary = corpses.pop_front()
		old["node"].queue_free()
	var s: Dictionary = game.sheet(sheet)
	var v := ViewScript.new()
	add_child(v)
	v.setup(s["tex"], s["meta"], true, false)
	v.show_frame(int(s["meta"]["dead"]), ViewScript.dir_index(facing))
	v.place(game.iso, p, game.level.height_at(p))
	v.z_index = RenderingServer.CANVAS_ITEM_Z_MIN + 3
	corpses.append({"node": v, "t": 22.0})
	for i in 4:
		blood(p + Vector2(randf_range(-10, 10), randf_range(-10, 10)), 7.0)


func dust(p: Vector2) -> void:
	dusts.append({"p": _gscr(p), "t": 0.35})


func clear_all() -> void:
	tracers.clear()
	flashes.clear()
	blood_marks.clear()
	for c in corpses:
		c["node"].queue_free()
	corpses.clear()
	dusts.clear()
	drops.clear()
	queue_redraw()


func _tick(list: Array, delta: float) -> void:
	for i in range(list.size() - 1, -1, -1):
		list[i]["t"] -= delta
		if list[i]["t"] <= 0.0:
			list.remove_at(i)


func _process(delta: float) -> void:
	_tick(tracers, delta)
	_tick(flashes, delta)
	_tick(blood_marks, delta)
	_tick(dusts, delta)
	for d in drops:
		d["v"].y += 420.0 * delta
		d["p"] += d["v"] * delta
	_tick(drops, delta)
	for i in range(corpses.size() - 1, -1, -1):
		var c: Dictionary = corpses[i]
		c["t"] -= delta
		c["node"].modulate.a = clampf(c["t"] / 4.0, 0.0, 1.0)
		if c["t"] <= 0.0:
			c["node"].queue_free()
			corpses.remove_at(i)
	queue_redraw()


func _draw() -> void:
	for m in blood_marks:
		var col: Color = m["c"]
		col.a *= clampf(float(m["t"]) / 4.0, 0.0, 1.0)
		draw_colored_polygon(m["pts"], col)
	for d in dusts:
		var a := float(d["t"]) / 0.35
		draw_circle(d["p"] + Vector2(0, -6.0 * (1.0 - a)), 4.0 + 7.0 * (1.0 - a), Color(0.75, 0.7, 0.6, a * 0.45))
	for d in drops:
		draw_circle(d["p"], 1.4, Color(0.45, 0.02, 0.02, 0.9))
	for t in tracers:
		var a := float(t["t"]) / 0.07
		draw_line(t["a"], t["b"], Color(1.0, 0.85, 0.5, a * 0.35), 3.0, true)
		draw_line(t["a"], t["b"], Color(1.0, 0.95, 0.75, a * 0.9), 1.2, true)
	for f in flashes:
		draw_circle(f["p"], f["r"] * 1.8, Color(1.0, 0.6, 0.2, 0.35))
		draw_circle(f["p"], f["r"], Color(1.0, 0.85, 0.4, 0.9))
		draw_circle(f["p"], f["r"] * 0.45, Color(1, 1, 0.9))
