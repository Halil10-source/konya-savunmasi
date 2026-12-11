## Geçici harita çizimi. İleride Blender'da üretilen gerçekçi harita görseli bunun yerine gelecek.
extends Node2D

const Data = preload("res://scripts/data.gd")

var buildings: Array = []   # {rect, color, windows: Array[Rect2]}
var trees: Array = []       # {pos, r, shade}
var lamps: Array = []


func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4242
	_make_buildings(rng)
	_make_trees(rng)


func _near_road(p: Vector2, margin: float) -> bool:
	for lane in Data.LANES:
		var pts: Array = lane["path"]
		for i in pts.size() - 1:
			var c := Geometry2D.get_closest_point_to_segment(p, pts[i], pts[i + 1])
			if c.distance_to(p) < margin:
				return true
	return false


func _make_buildings(rng: RandomNumberGenerator) -> void:
	var palette := [Color(0.62, 0.58, 0.52), Color(0.55, 0.53, 0.5), Color(0.66, 0.6, 0.5),
		Color(0.5, 0.47, 0.44), Color(0.6, 0.5, 0.44)]
	var x := -560
	while x < 1840:
		var y := -420
		while y < 1140:
			var size := Vector2(rng.randf_range(52, 66), rng.randf_range(48, 64))
			var pos := Vector2(x + rng.randf_range(-4, 4), y + rng.randf_range(-4, 4))
			var center := pos + size / 2
			if center.distance_to(Data.CAMP_POS) > Data.HILL_RADIUS + 70 and not _near_road(center, 62):
				var wins: Array = []
				for wy in range(int(pos.y) + 8, int(pos.y + size.y) - 8, 12):
					for wx in range(int(pos.x) + 7, int(pos.x + size.x) - 7, 11):
						if rng.randf() < 0.28:
							wins.append(Rect2(wx, wy, 5, 6))
				buildings.append({"rect": Rect2(pos, size), "color": palette[rng.randi() % palette.size()],
					"windows": wins})
			y += 82
		x += 84


func _make_trees(rng: RandomNumberGenerator) -> void:
	var tries := 0
	while trees.size() < 46 and tries < 2000:
		tries += 1
		var a := rng.randf() * TAU
		var d := rng.randf_range(40, Data.HILL_RADIUS - 14)
		var p := Data.CAMP_POS + Vector2(cos(a), sin(a)) * d
		if p.distance_to(Data.MOSQUE_POS) < 58 or p.distance_to(Data.CAMP_POS + Vector2(0, 6)) < 50:
			continue
		var ok := true
		for pt in Data.POINTS:
			if p.distance_to(pt["pos"]) < 46:
				ok = false
		if ok and not _near_road(p, 24):
			trees.append({"pos": p, "r": rng.randf_range(9, 15), "shade": rng.randf_range(0.8, 1.15)})
	for i in 18:
		var a := float(i) / 18.0 * TAU
		lamps.append(Data.CAMP_POS + Vector2(cos(a), sin(a)) * (Data.HILL_RADIUS + 34))


func _draw() -> void:
	# zemin
	draw_rect(Rect2(-1200, -900, 3700, 2600), Color(0.2, 0.2, 0.21))
	# binalar (gölge + çatı + pencereler)
	for b in buildings:
		var r: Rect2 = b["rect"]
		draw_rect(Rect2(r.position + Vector2(5, 6), r.size), Color(0, 0, 0, 0.35))
		draw_rect(r, b["color"])
		draw_rect(r.grow(-5), (b["color"] as Color).darkened(0.12))
		for w in b["windows"]:
			draw_rect(w, Color(1.0, 0.82, 0.45, 0.9))
	# çevre yolu
	draw_arc(Data.CAMP_POS, Data.HILL_RADIUS + 30, 0, TAU, 96, Color(0.3, 0.3, 0.32), 44)
	draw_arc(Data.CAMP_POS, Data.HILL_RADIUS + 30, 0, TAU, 96, Color(0.55, 0.52, 0.42, 0.5), 2)
	# şehirden gelen yollar
	for i in Data.LANES.size():
		var pts: Array = Data.LANES[i]["path"].duplicate()
		pts.append(Data.POINTS[i]["pos"])
		var packed := PackedVector2Array(pts)
		draw_polyline(packed, Color(0.3, 0.3, 0.32), 52, true)
		draw_polyline(packed, Color(0.55, 0.52, 0.42, 0.45), 2, true)
	for l in lamps:
		draw_circle(l, 3, Color(1, 0.9, 0.6))
	# tepe: kat kat yeşil alan ve taş istinat duvarı
	draw_circle(Data.CAMP_POS, Data.HILL_RADIUS + 6, Color(0.42, 0.4, 0.36))
	draw_circle(Data.CAMP_POS, Data.HILL_RADIUS, Color(0.24, 0.36, 0.2))
	draw_arc(Data.CAMP_POS, Data.HILL_RADIUS, 0, TAU, 96, Color(0.55, 0.52, 0.46), 4)
	draw_circle(Data.CAMP_POS, Data.HILL_RADIUS * 0.7, Color(0.27, 0.4, 0.22))
	draw_arc(Data.CAMP_POS, Data.HILL_RADIUS * 0.7, 0, TAU, 80, Color(0.5, 0.48, 0.42), 3)
	draw_circle(Data.CAMP_POS, Data.HILL_RADIUS * 0.42, Color(0.3, 0.43, 0.24))
	# yürüyüş yolları
	draw_arc(Data.CAMP_POS, Data.HILL_RADIUS * 0.56, 0.3, 5.6, 64, Color(0.7, 0.66, 0.56), 7)
	for pt in Data.POINTS:
		draw_line(Data.CAMP_POS, pt["pos"], Color(0.7, 0.66, 0.56), 7)
	# ağaçlar
	for t in trees:
		var c := Color(0.16, 0.3, 0.14) * float(t["shade"])
		draw_circle(t["pos"] + Vector2(3, 4), t["r"], Color(0, 0, 0, 0.3))
		draw_circle(t["pos"], t["r"], c)
		draw_circle(t["pos"] - Vector2(3, 3), t["r"] * 0.55, c.lightened(0.15))
	_draw_mosque(Data.MOSQUE_POS)
	_draw_camp(Data.CAMP_POS + Vector2(0, 8))


## Tepedeki tarihi yapı. Oyunda hasar almaz, sadece manzaranın parçası.
func _draw_mosque(p: Vector2) -> void:
	var stone := Color(0.86, 0.8, 0.68)
	draw_rect(Rect2(p + Vector2(-44, -24) + Vector2(4, 5), Vector2(88, 50)), Color(0, 0, 0, 0.35))
	draw_rect(Rect2(p + Vector2(-44, -24), Vector2(88, 50)), stone)
	draw_rect(Rect2(p + Vector2(-44, -24), Vector2(88, 50)), stone.darkened(0.25), false, 2)
	draw_circle(p, 21, Color(0.45, 0.5, 0.55))
	draw_circle(p + Vector2(-5, -5), 12, Color(0.55, 0.6, 0.65))
	draw_circle(p, 3, Color(0.8, 0.7, 0.3))
	for s in [-1, 1]:
		draw_circle(p + Vector2(32 * s, -10), 7, Color(0.48, 0.52, 0.57))
	draw_circle(p + Vector2(54, -16), 7, stone.darkened(0.1))
	draw_circle(p + Vector2(54, -16), 4, Color(0.45, 0.5, 0.55))


func _draw_camp(p: Vector2) -> void:
	# çadırlar, kasalar ve kamp ateşi
	for off in [Vector2(-34, 4), Vector2(30, 8)]:
		var o: Vector2 = p + off
		draw_colored_polygon(PackedVector2Array([o + Vector2(-14, 10), o + Vector2(14, 10), o + Vector2(0, -12)]),
			Color(0.38, 0.42, 0.3))
		draw_line(o + Vector2(0, -12), o + Vector2(0, 10), Color(0.2, 0.22, 0.16), 2)
	draw_rect(Rect2(p + Vector2(-8, 18), Vector2(12, 9)), Color(0.45, 0.33, 0.2))
	draw_rect(Rect2(p + Vector2(6, 20), Vector2(9, 8)), Color(0.4, 0.3, 0.18))
	draw_circle(p + Vector2(0, -2), 7, Color(0.25, 0.2, 0.15))
	draw_circle(p + Vector2(0, -3), 5, Color(1.0, 0.55, 0.15))
	draw_circle(p + Vector2(0, -4), 2.5, Color(1.0, 0.85, 0.4))
