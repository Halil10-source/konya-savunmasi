## Konya – Alaaddin Tepesi bölümünün yerleşimi.
## Bütün engeller (duvar, ağaç, araç, bina, kasa...) burada tanımlanır. Hem yürüme yolları (nav.gd)
## hem de harita çizimi (map.gd) bu listeyi kullanır; böylece görünen ile yürünen yer birebir aynı olur.
## İleride gerçekçi harita görseli de aynı listeden üretilecek.
extends RefCounted

const C := Vector2(640, 392)      # tepenin ortası (kamp)
const R := 230.0                  # dış istinat duvarı yarıçapı
const RI := 126.0                 # iç teras duvarı yarıçapı
const PATH_R := 178.0             # teras yürüyüş yolu yarıçapı
const WALL_W := 12.0
const GAP_HALF := 46.0            # dış duvardaki merdiven girişinin yarı genişliği (px)
const GATE_W := 34.0              # barikattaki dost geçiş kapısı genişliği
const INNER_GAP_HALF := 24.0

# Mevziler: dış duvardaki merdiven girişleri. açı derece cinsinden (0 = doğu, 90 = güney)
const MEVZI_DEFS := [
	{"name": "Kuzeybatı", "angle": 222.0, "spawn": 760.0},
	{"name": "Doğu", "angle": 352.0, "spawn": 740.0},
	{"name": "Güney", "angle": 97.0, "spawn": 560.0},
]
# İç teras duvarındaki merdivenler (kampa çıkış)
const INNER_STAIRS := [300.0, 40.0, 165.0]

var obstacles: Array = []    # {type: circle|rect|seg, kind, ...}
var mevzis: Array = []
var camp_target := C + Vector2(0, 46)
var camp_spots: Array = []
var hero_spot := C + Vector2(-8, 52)
var mosque_c := C + Vector2(0, -72)
var mosque_size := Vector2(92, 54)
var buildings: Array = []
var street_ends: Array = []
var rng := RandomNumberGenerator.new()


func _init() -> void:
	rng.seed = 1071
	_build_mevzis()
	_build_walls()
	_build_hilltop()
	_build_terrace()
	_build_city()


static func dir(deg: float) -> Vector2:
	return Vector2.RIGHT.rotated(deg_to_rad(deg))


func circle(kind: String, c: Vector2, r: float) -> void:
	obstacles.append({"type": "circle", "kind": kind, "c": c, "r": r})


func rect(kind: String, c: Vector2, size: Vector2, rot := 0.0, extra := {}) -> void:
	var o := {"type": "rect", "kind": kind, "c": c, "size": size, "rot": rot}
	o.merge(extra)
	obstacles.append(o)


func seg(kind: String, a: Vector2, b: Vector2, w: float) -> void:
	obstacles.append({"type": "seg", "kind": kind, "a": a, "b": b, "w": w})


func _angle_near(deg: float, list: Array, tol_deg: float) -> bool:
	for a in list:
		var d := absf(fposmod(deg - a + 180.0, 360.0) - 180.0)
		if d < tol_deg:
			return true
	return false


func _build_mevzis() -> void:
	var g := rad_to_deg(GAP_HALF / R)
	for i in MEVZI_DEFS.size():
		var d: Dictionary = MEVZI_DEFS[i]
		var ang: float = d["angle"]
		var dv := dir(ang)
		var a := C + dir(ang - g) * (R - 4)
		var b := C + dir(ang + g) * (R - 4)
		var u := (b - a).normalized()
		var gate_start := b - u * GATE_W
		var slots: Array = []
		for k in 4:
			var t := 0.12 + k * 0.22
			slots.append(a.lerp(gate_start, t) - dv * 26.0)
		var spawn := C + dv * float(d["spawn"])
		mevzis.append({
			"name": d["name"], "angle": ang, "dir": dv,
			"a": a, "b": b, "gate_start": gate_start, "gate_mid": gate_start.lerp(b, 0.5),
			"center": a.lerp(b, 0.5), "front": C + dv * (R + 30.0),
			"slots": slots, "spawn": spawn,
			"lane": [spawn, C + dv * (float(d["spawn"]) * 0.55), C + dv * (R + 70.0)],
		})
		street_ends.append(spawn)


func _build_walls() -> void:
	var mevzi_angles := []
	for m in mevzis:
		mevzi_angles.append(m["angle"])
	_ring_wall(R, mevzi_angles, rad_to_deg(GAP_HALF / R), "wall_outer")
	_ring_wall(RI, INNER_STAIRS, rad_to_deg(INNER_GAP_HALF / RI), "wall_inner")


func _ring_wall(radius: float, gaps: Array, gap_deg: float, kind: String) -> void:
	var step := 3.0
	var a := 0.0
	while a < 360.0:
		var b := a + step
		var mid := (a + b) * 0.5
		if not _angle_near(mid, gaps, gap_deg + step * 0.5):
			seg(kind, C + dir(a) * radius, C + dir(b) * radius, WALL_W)
		a = b


func _build_hilltop() -> void:
	# tarihi yapı (hasar almaz, sadece engel)
	rect("mosque", mosque_c, mosque_size)
	circle("minaret", mosque_c + Vector2(56, -18), 8.0)
	# kamp: çadırlar, ateş, kasalar, jeneratör
	rect("tent", C + Vector2(-38, 4), Vector2(30, 24), 0.05)
	rect("tent", C + Vector2(36, 8), Vector2(30, 24), -0.08)
	circle("campfire", C + Vector2(0, 2), 7.0)
	rect("crate", C + Vector2(-14, 26), Vector2(14, 12), 0.1)
	rect("crate", C + Vector2(18, 28), Vector2(12, 12), -0.2)
	rect("generator", C + Vector2(60, -18), Vector2(18, 12), 0.0)
	camp_spots = [C + Vector2(-58, 40), C + Vector2(58, 44), C + Vector2(-30, 60), C + Vector2(30, 62),
		C + Vector2(-70, 14), C + Vector2(74, 22)]
	# iç alandaki ağaçlar
	var placed := 0
	var tries := 0
	while placed < 9 and tries < 400:
		tries += 1
		var p := C + dir(rng.randf() * 360.0) * rng.randf_range(30.0, RI - 18.0)
		if p.distance_to(mosque_c) < 66 or p.distance_to(C + Vector2(0, 20)) < 72:
			continue
		if _angle_near(rad_to_deg((p - C).angle()), INNER_STAIRS, 18.0):
			continue
		if _clear_of(p, 22.0):
			circle("tree", p, rng.randf_range(9.0, 13.0))
			placed += 1


func _clear_of(p: Vector2, margin: float) -> bool:
	for o in obstacles:
		match o["type"]:
			"circle":
				if p.distance_to(o["c"]) < float(o["r"]) + margin:
					return false
			"rect":
				var half: Vector2 = o["size"] * 0.5
				if p.distance_to(o["c"]) < half.length() + margin:
					return false
	return true


func _build_terrace() -> void:
	var mevzi_angles := []
	for m in mevzis:
		mevzi_angles.append(m["angle"])
	var props_start := obstacles.size()
	# önce yolun üstündeki / kenarındaki eşyalar: banklar, çöp kutuları, terk edilmiş araç, kasalar
	for ang in [10.0, 70.0, 130.0, 190.0, 255.0, 285.0, 325.0]:
		if _angle_near(ang, mevzi_angles, 22.0) or _angle_near(ang, INNER_STAIRS, 14.0):
			continue
		var p := C + dir(ang) * (PATH_R + 22.0)
		rect("bench", p, Vector2(22, 7), deg_to_rad(ang + 90.0))
		circle("bin", C + dir(ang + 6.0) * (PATH_R - 23.0), 4.0)
	rect("car", C + dir(150.0) * (PATH_R + 2.0), Vector2(36, 18), deg_to_rad(150.0 + 90.0) + 0.25,
		{"color": Color(0.55, 0.12, 0.1)})
	rect("crate", C + dir(20.0) * (PATH_R - 2.0), Vector2(16, 14), 0.4)
	rect("crate", C + dir(23.0) * (PATH_R + 8.0), Vector2(12, 12), -0.3)
	rect("crate", C + dir(250.0) * (PATH_R - 4.0), Vector2(18, 12), 0.9)
	var props := obstacles.slice(props_start)
	# sonra ağaçlar: yolun iki yanında, eşyaların etrafında iri bir zombinin bile geçeceği boşluk bırakarak
	var placed := 0
	var tries := 0
	while placed < 40 and tries < 4000:
		tries += 1
		var ang := rng.randf() * 360.0
		var tr := rng.randf_range(8.0, 12.0)
		var r := rng.randf_range(RI + 10.0 + tr, R - 10.0 - tr)
		if absf(r - PATH_R) < 18.0 + tr:
			continue
		if _angle_near(ang, mevzi_angles, 24.0) or _angle_near(ang, INNER_STAIRS, 15.0):
			continue
		var p := C + dir(ang) * r
		if not _clear_of(p, tr + 4.0):
			continue
		var near_prop := false
		for o in props:
			var ext: float = o["r"] if o["type"] == "circle" else (o["size"] as Vector2).length() * 0.5
			if o["kind"] in ["bench", "bin"]:
				continue
			if p.distance_to(o["c"]) < ext + tr + 40.0:
				near_prop = true
		if not near_prop:
			circle("tree", p, tr)
			placed += 1


func _build_city() -> void:
	var mevzi_angles := []
	for m in mevzis:
		mevzi_angles.append(m["angle"])
	# çevre yolundaki terk edilmiş araçlar
	var car_colors := [Color(0.85, 0.85, 0.82), Color(0.2, 0.22, 0.26), Color(0.62, 0.1, 0.1),
		Color(0.9, 0.75, 0.2), Color(0.25, 0.35, 0.55), Color(0.5, 0.5, 0.48)]
	for ang in [8.0, 40.0, 63.0, 125.0, 160.0, 190.0, 252.0, 285.0, 315.0]:
		if _angle_near(ang, mevzi_angles, 16.0):
			continue
		var p := C + dir(ang) * (R + 36.0 + rng.randf_range(-8.0, 8.0))
		rect("car", p, Vector2(38, 18), deg_to_rad(ang + 90.0) + rng.randf_range(-0.5, 0.5),
			{"color": car_colors[rng.randi() % car_colors.size()]})
	# sokak lambaları
	for i in 20:
		var ang := i * 18.0 + 9.0
		if _angle_near(ang, mevzi_angles, 10.0):
			continue
		circle("lamp", C + dir(ang) * (R + 66.0), 3.0)
	# sokaklarda araçlar ve çöp konteynerleri (zombiler etrafından dolaşır)
	for m in mevzis:
		var dv: Vector2 = m["dir"]
		var side := Vector2(-dv.y, dv.x)
		for k in 4:
			var dist := R + 130.0 + k * 120.0 + rng.randf_range(-20, 20)
			if dist > m["spawn"].distance_to(C) - 60.0:
				continue
			var lateral := (24.0 if k % 2 == 0 else -26.0) + rng.randf_range(-6, 6)
			var p := C + dv * dist + side * lateral
			if k == 2:
				rect("dumpster", p, Vector2(26, 16), dv.angle() + rng.randf_range(-0.2, 0.2))
			else:
				rect("car", p, Vector2(38, 18), dv.angle() + rng.randf_range(-0.35, 0.35),
					{"color": car_colors[rng.randi() % car_colors.size()]})
	# binalar
	var palette := [Color(0.62, 0.58, 0.52), Color(0.55, 0.53, 0.5), Color(0.68, 0.62, 0.52),
		Color(0.5, 0.47, 0.44), Color(0.6, 0.5, 0.44), Color(0.72, 0.68, 0.6)]
	var x := -260.0
	while x < 1620.0:
		var y := -300.0
		while y < 1180.0:
			var size := Vector2(rng.randf_range(56, 72), rng.randf_range(50, 68))
			var c := Vector2(x, y) + size * 0.5 + Vector2(rng.randf_range(-4, 4), rng.randf_range(-4, 4))
			var ok := c.distance_to(C) > R + 92.0 + size.length() * 0.35
			if ok:
				for m in mevzis:
					var cp := Geometry2D.get_closest_point_to_segment(c, C, m["spawn"])
					if cp.distance_to(c) < 58.0 + size.length() * 0.4:
						ok = false
			if ok:
				var wins: Array = []
				var top := c - size * 0.5
				for wy in range(int(top.y) + 9, int(top.y + size.y) - 8, 12):
					for wx in range(int(top.x) + 8, int(top.x + size.x) - 7, 11):
						if rng.randf() < 0.22:
							wins.append(Rect2(wx, wy, 5, 6))
				rect("building", c, size, 0.0, {"color": palette[rng.randi() % palette.size()],
					"windows": wins, "roof": rng.randi() % 3})
			y += 84.0
		x += 86.0
