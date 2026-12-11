## Basit efektler: mermi izleri, namlu ateşi, kan, cesetler, toz.
extends Node2D

var tracers: Array = []   # {a, b, t}
var flashes: Array = []   # {p, t, r}
var blood_marks: Array = []  # {p, r, t}
var corpses: Array = []   # {p, r, c, dir, t}
var dusts: Array = []     # {p, t}


func tracer(a: Vector2, b: Vector2) -> void:
	tracers.append({"a": a, "b": b, "t": 0.09})


func flash(p: Vector2, r := 7.0) -> void:
	flashes.append({"p": p, "t": 0.06, "r": r})


func blood(p: Vector2, r: float) -> void:
	if blood_marks.size() > 260:
		blood_marks.pop_front()
	blood_marks.append({"p": p, "r": r * randf_range(0.6, 1.4), "t": 14.0})


func corpse(p: Vector2, r: float, c: Color, dir: Vector2) -> void:
	if corpses.size() > 120:
		corpses.pop_front()
	corpses.append({"p": p, "r": r, "c": c.darkened(0.35), "dir": dir, "t": 16.0})
	for i in 4:
		blood(p + Vector2(randf_range(-r, r), randf_range(-r, r)), r * 0.7)


func dust(p: Vector2) -> void:
	dusts.append({"p": p, "t": 0.25})


func clear_all() -> void:
	tracers.clear()
	flashes.clear()
	blood_marks.clear()
	corpses.clear()
	dusts.clear()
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
	_tick(corpses, delta)
	_tick(dusts, delta)
	queue_redraw()


func _draw() -> void:
	for m in blood_marks:
		var a := clampf(float(m["t"]) / 4.0, 0.0, 1.0) * 0.75
		draw_circle(m["p"], m["r"], Color(0.35, 0.02, 0.02, a))
	for c in corpses:
		var a := clampf(float(c["t"]) / 4.0, 0.0, 1.0)
		var col: Color = c["c"]
		col.a = a
		var side := Vector2(-c["dir"].y, c["dir"].x)
		draw_circle(c["p"], c["r"] * 0.9, col)
		draw_circle(c["p"] + c["dir"] * c["r"] * 0.9, c["r"] * 0.45, col)
		draw_line(c["p"], c["p"] + side * c["r"] * 1.3, col, 3)
	for d in dusts:
		var a := float(d["t"]) / 0.25
		draw_circle(d["p"], 6.0 * (1.5 - a), Color(0.8, 0.75, 0.6, a * 0.5))
	for t in tracers:
		var a := float(t["t"]) / 0.09
		draw_line(t["a"], t["b"], Color(1.0, 0.9, 0.55, a * 0.85), 1.6, true)
	for f in flashes:
		draw_circle(f["p"], f["r"], Color(1.0, 0.85, 0.4, 0.9))
		draw_circle(f["p"], f["r"] * 0.5, Color(1, 1, 0.9))
