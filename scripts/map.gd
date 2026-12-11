## Haritanın çizimi. Her şey level_konya.gd'deki yerleşimden çizilir, yani çizilen her engel
## yürüme ızgarasında da engeldir. (Gerçekçi görsel aşamasında bu çizim, aynı yerleşimden üretilmiş
## önceden işlenmiş bir harita görseliyle değiştirilecek.)
extends Node2D

var level
var speckles: Array = []   # çimen ve asfalt dokusu için küçük lekeler
var cracks: Array = []


func setup(lv) -> void:
	level = lv
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	var C: Vector2 = level.C
	for i in 1400:
		var p: Vector2 = C + Vector2.RIGHT.rotated(rng.randf() * TAU) * sqrt(rng.randf()) * (level.R - 4.0)
		speckles.append({"p": p, "r": rng.randf_range(1.0, 2.6), "c": Color(0.16, 0.28, 0.13, 0.5) if rng.randf() < 0.6 else Color(0.38, 0.5, 0.26, 0.45)})
	for i in 220:
		var p := Vector2(rng.randf_range(-280, 1680), rng.randf_range(-320, 1240))
		if p.distance_to(C) > level.R + 10:
			cracks.append({"a": p, "b": p + Vector2.RIGHT.rotated(rng.randf() * TAU) * rng.randf_range(8, 30)})
	queue_redraw()


func _draw() -> void:
	if level == null:
		return
	var C: Vector2 = level.C
	var R: float = level.R
	draw_rect(Rect2(-1400, -1000, 4200, 3000), Color(0.19, 0.19, 0.2))
	# kaldırımlar ve binalar
	for o in level.obstacles:
		if o["kind"] == "building":
			var r := Rect2(o["c"] - o["size"] * 0.5, o["size"])
			draw_rect(r.grow(7), Color(0.33, 0.32, 0.3))
	# sokaklar (mevzilere çıkan caddeler)
	for m in level.mevzis:
		var a: Vector2 = C + m["dir"] * (R + 40.0)
		var b: Vector2 = m["spawn"]
		draw_line(a, b, Color(0.39, 0.38, 0.36), 110.0)
		draw_line(a, b, Color(0.25, 0.25, 0.27), 92.0)
		var n := int(a.distance_to(b) / 26.0)
		for k in n:
			if k % 2 == 0:
				draw_line(a.lerp(b, float(k) / n), a.lerp(b, float(k + 1) / n), Color(0.85, 0.8, 0.6, 0.55), 2.0)
	for c in cracks:
		draw_line(c["a"], c["b"], Color(0.12, 0.12, 0.13, 0.7), 1.0)
	# çevre yolu
	draw_arc(C, R + 36.0, 0, TAU, 128, Color(0.39, 0.38, 0.36), 66.0)
	draw_arc(C, R + 36.0, 0, TAU, 128, Color(0.25, 0.25, 0.27), 50.0)
	for k in 64:
		if k % 2 == 0:
			draw_arc(C, R + 36.0, k * TAU / 64, (k + 1) * TAU / 64, 4, Color(0.85, 0.8, 0.6, 0.5), 2.0)
	# binalar
	for o in level.obstacles:
		if o["kind"] == "building":
			_building(o)
	# tepe: çimenli teras
	draw_circle(C, R + 6.0, Color(0.36, 0.34, 0.3))
	draw_circle(C, R, Color(0.22, 0.33, 0.18))
	for s in speckles:
		draw_circle(s["p"], s["r"], s["c"])
	# yürüyüş yolları (taş döşeme)
	var stone := Color(0.66, 0.62, 0.53)
	draw_arc(C, level.PATH_R, 0, TAU, 128, stone.darkened(0.25), 30.0)
	draw_arc(C, level.PATH_R, 0, TAU, 128, stone, 25.0)
	for m in level.mevzis:
		var from: Vector2 = m["center"] - m["dir"] * 8.0
		var to: Vector2 = C + m["dir"] * level.PATH_R
		draw_line(from, to, stone.darkened(0.25), 30.0)
		draw_line(from, to, stone, 25.0)
	for ang in level.INNER_STAIRS:
		var d := Vector2.RIGHT.rotated(deg_to_rad(ang))
		draw_line(C + d * (level.RI - 20.0), C + d * level.PATH_R, stone.darkened(0.25), 30.0)
		draw_line(C + d * (level.RI - 20.0), C + d * level.PATH_R, stone, 25.0)
		draw_line(C + d * (level.RI - 20.0), level.camp_target.lerp(C, 0.4), stone, 22.0)
	# iç alan (kamp meydanı)
	draw_circle(C, level.RI - 6.0, Color(0.25, 0.36, 0.2))
	draw_circle(level.camp_target + Vector2(0, -14), 70.0, Color(0.55, 0.5, 0.42))
	draw_circle(level.mosque_c, 60.0, Color(0.6, 0.57, 0.5))
	# merdivenler
	for m in level.mevzis:
		_stairs(m["center"], m["dir"], level.GAP_HALF * 2.0 - 8.0, 30.0)
	for ang in level.INNER_STAIRS:
		var d := Vector2.RIGHT.rotated(deg_to_rad(ang))
		_stairs(C + d * level.RI, d, level.INNER_GAP_HALF * 2.0 - 6.0, 20.0)
	# engeller
	for o in level.obstacles:
		match o["kind"]:
			"wall_outer", "wall_inner":
				_wall(o)
	for o in level.obstacles:
		match o["kind"]:
			"car":
				_car(o)
			"dumpster":
				_box(o, Color(0.2, 0.36, 0.25), Color(0.14, 0.26, 0.18))
			"crate":
				_crate(o)
			"bench":
				_box(o, Color(0.45, 0.32, 0.2), Color(0.3, 0.2, 0.12))
			"bin":
				draw_circle(o["c"] + Vector2(1.5, 2), o["r"], Color(0, 0, 0, 0.35))
				draw_circle(o["c"], o["r"], Color(0.3, 0.32, 0.3))
			"lamp":
				draw_circle(o["c"] + Vector2(2, 3), 3.0, Color(0, 0, 0, 0.4))
				draw_circle(o["c"], 3.0, Color(0.25, 0.25, 0.25))
				draw_circle(o["c"], 1.6, Color(1, 0.9, 0.6))
			"tent":
				_tent(o)
			"campfire":
				draw_circle(o["c"], 8.0, Color(0.32, 0.3, 0.28))
				draw_circle(o["c"], 5.5, Color(0.2, 0.14, 0.1))
				draw_circle(o["c"], 4.0, Color(1.0, 0.55, 0.15))
				draw_circle(o["c"], 2.0, Color(1.0, 0.88, 0.45))
			"generator":
				_box(o, Color(0.65, 0.55, 0.15), Color(0.3, 0.28, 0.2))
			"mosque":
				_mosque(o)
			"minaret":
				draw_circle(o["c"] + Vector2(4, 6), 8.0, Color(0, 0, 0, 0.35))
				draw_circle(o["c"], 8.0, Color(0.82, 0.77, 0.66))
				draw_circle(o["c"], 4.5, Color(0.45, 0.5, 0.56))
	for o in level.obstacles:
		if o["kind"] == "tree":
			_tree(o)


func _rect_points(o: Dictionary, grow := 0.0, shift := Vector2.ZERO) -> PackedVector2Array:
	var h: Vector2 = o["size"] * 0.5 + Vector2(grow, grow)
	var pts := PackedVector2Array()
	for c in [Vector2(-h.x, -h.y), Vector2(h.x, -h.y), Vector2(h.x, h.y), Vector2(-h.x, h.y)]:
		pts.append(o["c"] + shift + (c as Vector2).rotated(o["rot"]))
	return pts


func _box(o: Dictionary, col: Color, edge: Color) -> void:
	draw_colored_polygon(_rect_points(o, 0.0, Vector2(2.5, 3.5)), Color(0, 0, 0, 0.38))
	draw_colored_polygon(_rect_points(o), edge)
	draw_colored_polygon(_rect_points(o, -1.8), col)


func _crate(o: Dictionary) -> void:
	_box(o, Color(0.58, 0.44, 0.26), Color(0.36, 0.26, 0.14))
	var p := _rect_points(o, -2.0)
	draw_line(p[0], p[2], Color(0.36, 0.26, 0.14), 1.5)
	draw_line(p[1], p[3], Color(0.36, 0.26, 0.14), 1.5)


func _car(o: Dictionary) -> void:
	var col: Color = o.get("color", Color(0.5, 0.5, 0.5))
	draw_colored_polygon(_rect_points(o, 1.0, Vector2(3, 4)), Color(0, 0, 0, 0.42))
	draw_colored_polygon(_rect_points(o), col.darkened(0.35))
	draw_colored_polygon(_rect_points(o, -1.5), col)
	# kabin ve camlar
	var cab := {"c": o["c"], "size": Vector2(o["size"].x * 0.5, o["size"].y * 0.78), "rot": o["rot"]}
	draw_colored_polygon(_rect_points(cab), Color(0.12, 0.14, 0.17))
	var roof := {"c": o["c"] - Vector2(2, 0).rotated(o["rot"]), "size": Vector2(o["size"].x * 0.3, o["size"].y * 0.62), "rot": o["rot"]}
	draw_colored_polygon(_rect_points(roof), col.darkened(0.12))
	# pas ve hasar
	draw_circle(o["c"] + Vector2(o["size"].x * 0.3, 2).rotated(o["rot"]), 3.0, Color(0.35, 0.2, 0.1, 0.6))


func _tent(o: Dictionary) -> void:
	_box(o, Color(0.4, 0.44, 0.32), Color(0.26, 0.3, 0.2))
	var h: Vector2 = o["size"] * 0.5
	var a: Vector2 = o["c"] + Vector2(-h.x, 0).rotated(o["rot"])
	var b: Vector2 = o["c"] + Vector2(h.x, 0).rotated(o["rot"])
	draw_line(a, b, Color(0.24, 0.27, 0.18), 2.0)


func _mosque(o: Dictionary) -> void:
	var stone := Color(0.84, 0.79, 0.67)
	draw_colored_polygon(_rect_points(o, 0.0, Vector2(4, 6)), Color(0, 0, 0, 0.38))
	draw_colored_polygon(_rect_points(o), stone.darkened(0.22))
	draw_colored_polygon(_rect_points(o, -3.0), stone)
	var c: Vector2 = o["c"]
	draw_circle(c, 22.0, Color(0.38, 0.43, 0.48))
	draw_circle(c + Vector2(-5, -5), 13.0, Color(0.48, 0.53, 0.58))
	draw_circle(c, 3.0, Color(0.8, 0.7, 0.3))
	for s in [-1, 1]:
		draw_circle(c + Vector2(33 * s, -12), 7.0, Color(0.42, 0.47, 0.52))
		draw_circle(c + Vector2(33 * s, 12), 7.0, Color(0.42, 0.47, 0.52))


func _tree(o: Dictionary) -> void:
	var c: Vector2 = o["c"]
	var r: float = o["r"]
	draw_circle(c + Vector2(r * 0.35, r * 0.45), r * 1.05, Color(0, 0, 0, 0.35))
	draw_circle(c, r, Color(0.12, 0.24, 0.11))
	draw_circle(c + Vector2(-r * 0.25, -r * 0.2), r * 0.72, Color(0.17, 0.32, 0.14))
	draw_circle(c + Vector2(r * 0.3, r * 0.05), r * 0.5, Color(0.15, 0.29, 0.13))
	draw_circle(c + Vector2(-r * 0.35, -r * 0.35), r * 0.35, Color(0.24, 0.4, 0.19))


func _wall(o: Dictionary) -> void:
	var a: Vector2 = o["a"]
	var b: Vector2 = o["b"]
	var inner: bool = o["kind"] == "wall_inner"
	var w: float = o["w"]
	draw_line(a + Vector2(2, 3), b + Vector2(2, 3), Color(0, 0, 0, 0.35), w)
	draw_line(a, b, Color(0.5, 0.47, 0.42) if inner else Color(0.47, 0.44, 0.4), w)
	draw_line(a, b, Color(0.62, 0.58, 0.51) if inner else Color(0.58, 0.55, 0.49), w - 4.0)
	var mid := a.lerp(b, 0.5)
	var n := (b - a).normalized()
	var s := Vector2(-n.y, n.x) * (w * 0.5 - 2.0)
	draw_line(mid - s, mid + s, Color(0.4, 0.37, 0.33), 1.0)


func _stairs(center: Vector2, d: Vector2, width: float, depth: float) -> void:
	var side := Vector2(-d.y, d.x)
	var steps := int(depth / 5.0)
	for k in steps + 1:
		var off := d * (-depth * 0.5 + k * depth / steps)
		draw_line(center + off - side * width * 0.5, center + off + side * width * 0.5,
			Color(0.55, 0.52, 0.46) if k % 2 == 0 else Color(0.68, 0.64, 0.56), 5.0)


func _building(o: Dictionary) -> void:
	var r := Rect2(o["c"] - o["size"] * 0.5, o["size"])
	var col: Color = o["color"]
	draw_rect(Rect2(r.position + Vector2(6, 8), r.size), Color(0, 0, 0, 0.42))
	draw_rect(r, col.darkened(0.2))
	draw_rect(r.grow(-3), col)
	draw_rect(r.grow(-3), col.darkened(0.3), false, 1.0)
	for w in o["windows"]:
		draw_rect(w, Color(1.0, 0.82, 0.45, 0.85))
	# çatı: su deposu, klima, uydu anteni
	var roof: int = o["roof"]
	var p := r.position
	if roof == 0:
		draw_circle(p + Vector2(r.size.x - 12, 12), 6.0, Color(0.3, 0.32, 0.34))
		draw_circle(p + Vector2(r.size.x - 12, 12), 4.0, Color(0.45, 0.47, 0.48))
	elif roof == 1:
		draw_rect(Rect2(p + Vector2(8, 8), Vector2(10, 7)), Color(0.75, 0.75, 0.72))
		draw_circle(p + Vector2(r.size.x - 14, r.size.y - 14), 5.0, Color(0.85, 0.85, 0.82))
	else:
		draw_rect(Rect2(p + Vector2(r.size.x * 0.5 - 8, r.size.y * 0.5 - 6), Vector2(16, 12)), col.darkened(0.25))
