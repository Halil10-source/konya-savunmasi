## Konya – Alaaddin Tepesi bölümünün yerleşimi (gerçek ölçek: 1 m = 24 px).
## Bütün engeller (istinat duvarları, merdiven kenarları, ağaç gövdeleri, araçlar, binalar...) burada
## tanımlanır. Yol bulma (nav.gd), Blender'daki gerçekçi harita render'ı (tools/blender/build_map.py)
## ve oyundaki izometrik görüntü bu tek listeden üretilir; görünen ile yürünen yer birebir aynıdır.
extends RefCounted

const PX_PER_M := 24.0
const C := Vector2.ZERO
const R := 528.0          # dış istinat duvarı (teras kenarı)
const RI := 300.0         # iç istinat duvarı (tepe düzlüğü kenarı)
const H1 := 40.0          # teras yüksekliği (sokaktan, px)
const H2 := 80.0          # tepe düzlüğü yüksekliği
const PATH_R := 414.0     # teras yürüyüş yolu ortası
const PATH_W := 60.0
const PARAPET_W := 12.0
const GAP_HALF := 60.0    # mevzi merdiveninin yarı genişliği
const STAIR_OUT := 96.0   # dış merdivenin duvardan dışarı uzunluğu
const GATE_W := 40.0      # barikattaki dost geçiş kapısı
const INNER_GAP_HALF := 36.0
const INNER_STAIR := 72.0
const ROAD_IN := R + 130.0     # çevre yolunun iç kenarı
const ROAD_OUT := R + 300.0
const BUILD_MIN := R + 440.0
const EXTENT := 1300.0         # haritanın yarı genişliği (dünya px)
const STREET_W := 300.0

# Mevziler: açı derece (0 = doğu, 90 = güney; izometrik ekranda 45° = aşağı)
const MEVZI_DEFS := [
	{"name": "Güneydoğu", "angle": 50.0},
	{"name": "Güneybatı", "angle": 150.0},
	{"name": "Kuzeydoğu", "angle": 320.0},
]
const SPAWN_R := 1180.0
const INNER_STAIRS := [20.0, 120.0, 285.0]

var obstacles: Array = []
var mevzis: Array = []
var mosque_c := C + Vector2.RIGHT.rotated(deg_to_rad(225.0)) * 150.0
var mosque_size := Vector2(216, 144)
var camp_c := C + Vector2.RIGHT.rotated(deg_to_rad(60.0)) * 100.0
var camp_target := camp_c
var camp_spots: Array = []
var hero_spot := camp_c + Vector2(-60, 40)
var lights: Array = []       # gece ışıkları {p, z, color, energy, kind}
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


static func ang_diff(a: float, b: float) -> float:
	return absf(fposmod(a - b + 180.0, 360.0) - 180.0)


func circle(kind: String, c: Vector2, r: float, extra := {}) -> Dictionary:
	var o := {"type": "circle", "kind": kind, "c": c, "r": r}
	o.merge(extra)
	obstacles.append(o)
	return o


func rect(kind: String, c: Vector2, size: Vector2, rot := 0.0, extra := {}) -> Dictionary:
	var o := {"type": "rect", "kind": kind, "c": c, "size": size, "rot": rot}
	o.merge(extra)
	obstacles.append(o)
	return o


func seg(kind: String, a: Vector2, b: Vector2, w: float, extra := {}) -> Dictionary:
	var o := {"type": "seg", "kind": kind, "a": a, "b": b, "w": w}
	o.merge(extra)
	obstacles.append(o)
	return o


## Bir noktadaki zemin yüksekliği (px). Sokak 0, teras H1, tepe H2; merdivenlerde doğrusal geçiş.
func height_at(p: Vector2) -> float:
	var d := p - C
	var r := d.length()
	if r <= RI:
		return H2
	if r <= RI + INNER_STAIR:
		for a in INNER_STAIRS:
			if _lateral(d, a) < INNER_GAP_HALF and d.dot(dir(a)) > 0.0:
				return H2 - (r - RI) / INNER_STAIR * (H2 - H1)
	if r <= R:
		return H1
	if r <= R + STAIR_OUT:
		for m in mevzis:
			if _lateral(d, m["angle"]) < GAP_HALF and d.dot(m["dir"]) > 0.0:
				return H1 * (1.0 - (r - R) / STAIR_OUT)
	return 0.0


static func _lateral(d: Vector2, deg: float) -> float:
	var v := dir(deg)
	return absf(d.x * v.y - d.y * v.x)


func _near_dir(p: Vector2, deg: float, half: float) -> bool:
	var d := p - C
	return d.dot(dir(deg)) > 0.0 and _lateral(d, deg) < half


func _build_mevzis() -> void:
	for i in MEVZI_DEFS.size():
		var d: Dictionary = MEVZI_DEFS[i]
		var ang: float = d["angle"]
		var dv := dir(ang)
		var side := Vector2(-dv.y, dv.x)
		var br := R - 14.0
		var a := C + dv * br - side * GAP_HALF
		var b := C + dv * br + side * GAP_HALF
		var gate_start := b - side * GATE_W
		var slots: Array = []
		for k in 4:
			var t := 0.1 + k * 0.24
			slots.append(a.lerp(gate_start, t) - dv * 44.0)
		var spawn := C + dv * SPAWN_R
		mevzis.append({
			"name": d["name"], "angle": ang, "dir": dv, "side": side,
			"a": a, "b": b, "gate_start": gate_start, "gate_mid": gate_start.lerp(b, 0.5),
			"center": a.lerp(b, 0.5), "front": C + dv * (R + 62.0),
			"slots": slots, "spawn": spawn,
		})
		# mevzi feneri
		lights.append({"p": C + dv * (R - 60.0) - side * (GAP_HALF + 12.0), "z": H1 + 40.0,
			"color": Color(1.0, 0.72, 0.4), "energy": 1.0, "kind": "lantern"})


func _ring_wall(kind: String, radius: float, gap_angles: Array, gap_half: float) -> void:
	var step := 2.5
	var a := 0.0
	while a < 360.0 - 0.01:
		var b := a + step
		var p := C + dir((a + b) * 0.5) * radius
		var blocked := false
		for g in gap_angles:
			if _near_dir(p, g, gap_half + 6.0):
				blocked = true
		if not blocked:
			seg(kind, C + dir(a) * radius, C + dir(b) * radius, PARAPET_W)
		a = b


func _build_walls() -> void:
	var ma := []
	for m in mevzis:
		ma.append(m["angle"])
	_ring_wall("wall_outer", R - 6.0, ma, GAP_HALF)
	_ring_wall("wall_inner", RI - 6.0, INNER_STAIRS, INNER_GAP_HALF)
	# merdiven yan duvarları (yükseklik farkı olan kenarlar)
	for m in mevzis:
		var dv: Vector2 = m["dir"]
		var side: Vector2 = m["side"]
		for s in [-1.0, 1.0]:
			var base: Vector2 = C + dv * (R - 4.0) + side * (GAP_HALF + 6.0) * s
			seg("stair_side", base, base + dv * (STAIR_OUT + 4.0), PARAPET_W)
	for ang in INNER_STAIRS:
		var dv := dir(ang)
		var side := Vector2(-dv.y, dv.x)
		for s in [-1.0, 1.0]:
			var base: Vector2 = C + dv * (RI - 4.0) + side * (INNER_GAP_HALF + 6.0) * s
			seg("stair_side", base, base + dv * (INNER_STAIR + 4.0), PARAPET_W)


func _clear_of(p: Vector2, margin: float) -> bool:
	for o in obstacles:
		match o["type"]:
			"circle":
				if p.distance_to(o["c"]) < float(o["r"]) + margin:
					return false
			"rect":
				if p.distance_to(o["c"]) < (o["size"] as Vector2).length() * 0.5 + margin:
					return false
			"seg":
				var cp := Geometry2D.get_closest_point_to_segment(p, o["a"], o["b"])
				if p.distance_to(cp) < float(o["w"]) * 0.5 + margin:
					return false
	return true


## Ağaç için yer uygun mu: duvarlara yakın olabilir, diğer engellere geniş boşluk bırakır.
func _tree_ok(p: Vector2, tr: float, gap: float) -> bool:
	for o in obstacles:
		match o["type"]:
			"circle":
				if p.distance_to(o["c"]) < float(o["r"]) + tr + gap:
					return false
			"rect":
				if p.distance_to(o["c"]) < (o["size"] as Vector2).length() * 0.5 + tr + gap:
					return false
			"seg":
				var cp := Geometry2D.get_closest_point_to_segment(p, o["a"], o["b"])
				if p.distance_to(cp) < float(o["w"]) * 0.5 + tr + 10.0:
					return false
	return true


func _in_any_stairs(p: Vector2, extra: float) -> bool:
	for m in mevzis:
		if _near_dir(p, m["angle"], GAP_HALF + extra) and (p - C).length() > R - 140.0:
			return true
	for a in INNER_STAIRS:
		if _near_dir(p, a, INNER_GAP_HALF + extra) and (p - C).length() > RI - 80.0 and (p - C).length() < RI + INNER_STAIR + 60.0:
			return true
	return false


func _build_hilltop() -> void:
	# Alaaddin Camii (hasar almaz, sadece engel)
	var mrot := deg_to_rad(-45.0)
	rect("mosque", mosque_c, mosque_size, mrot)
	circle("minaret", mosque_c + Vector2(118, -8).rotated(mrot), 20.0)
	# kamp: askerî çadırlar, ateş, kasalar, jeneratör, su bidonları
	var cc := camp_c
	rect("tent", cc + Vector2(-110, -40), Vector2(96, 72), deg_to_rad(-45.0))
	rect("tent", cc + Vector2(20, -120), Vector2(96, 72), deg_to_rad(-40.0))
	rect("tent", cc + Vector2(120, 10), Vector2(84, 66), deg_to_rad(-60.0))
	circle("campfire", cc, 18.0)
	lights.append({"p": cc, "z": H2 + 20.0, "color": Color(1.0, 0.55, 0.2), "energy": 4.0, "kind": "fire"})
	rect("crate", cc + Vector2(-60, 70), Vector2(29, 24), 0.2)
	rect("crate", cc + Vector2(-34, 82), Vector2(24, 24), -0.3)
	rect("crate", cc + Vector2(70, 80), Vector2(34, 24), 0.5)
	rect("generator", cc + Vector2(-140, 60), Vector2(34, 22), deg_to_rad(-45.0))
	lights.append({"p": cc + Vector2(-150, 30), "z": H2 + 60.0, "color": Color(0.9, 0.95, 1.0), "energy": 1.2, "kind": "floodlight"})
	camp_spots = []
	for k in 8:
		var ang := 200.0 + k * 22.0
		camp_spots.append(cc + dir(ang + 180.0) * 62.0 + Vector2(0, 10))
	camp_target = cc + Vector2(0, 50)
	hero_spot = cc + Vector2(-50, 54)
	# tepedeki ağaçlar
	var placed := 0
	var tries := 0
	while placed < 10 and tries < 800:
		tries += 1
		var p := C + dir(rng.randf() * 360.0) * rng.randf_range(40.0, RI - 40.0)
		if p.distance_to(mosque_c) < 170.0 or p.distance_to(cc) < 210.0 or _in_any_stairs(p, 30.0):
			continue
		var tr := rng.randf_range(10.0, 13.0)
		if _tree_ok(p, tr, 70.0):
			circle("tree", p, tr, {"canopy": rng.randf_range(52.0, 72.0), "height": rng.randf_range(150.0, 210.0), "seed": rng.randi() % 1000})
			placed += 1


func _build_terrace() -> void:
	var ma := []
	for m in mevzis:
		ma.append(m["angle"])
	var props_start := obstacles.size()
	# yol kenarında banklar, çöp kutuları, lambalar
	for ang in range(0, 360, 30):
		var a := float(ang) + 8.0
		var p := C + dir(a) * (PATH_R + PATH_W * 0.5 + 18.0)
		if _in_any_stairs(p, 50.0):
			continue
		rect("bench", p, Vector2(43, 12), deg_to_rad(a + 90.0))
		var lp := C + dir(a + 9.0) * (PATH_R - PATH_W * 0.5 - 14.0)
		if not _in_any_stairs(lp, 40.0):
			circle("lamp", lp, 4.0, {"height": 96.0})
			if rng.randf() < 0.7:
				lights.append({"p": lp, "z": H1 + 96.0, "color": Color(1.0, 0.75, 0.45), "energy": 0.8, "kind": "lamp"})
		var bp := C + dir(a + 15.0) * (PATH_R + PATH_W * 0.5 + 16.0)
		if not _in_any_stairs(bp, 40.0):
			circle("bin", bp, 7.0)
	# yolun üstünde terk edilmiş bir araç ve malzeme yığınları (etrafından dolaşılır)
	rect("car", C + dir(205.0) * (PATH_R + 4.0), Vector2(106, 43), deg_to_rad(205.0 + 90.0) + 0.3,
		{"color": Color(0.55, 0.12, 0.1), "wreck": true})
	rect("crate", C + dir(10.0) * (PATH_R - 10.0), Vector2(29, 26), 0.4)
	rect("crate", C + dir(13.0) * (PATH_R + 14.0), Vector2(24, 24), -0.3)
	rect("crate", C + dir(250.0) * (PATH_R - 6.0), Vector2(34, 24), 0.9)
	var props := obstacles.slice(props_start)
	# ağaçlar ve çalılar: yolun iki yanında, eşyaların etrafında geçit bırakarak
	var placed := 0
	var tries := 0
	while placed < 46 and tries < 6000:
		tries += 1
		var ang := rng.randf() * 360.0
		var tr := rng.randf_range(10.0, 13.0)
		var r := rng.randf_range(RI + 20.0, R - 26.0)
		if absf(r - PATH_R) < PATH_W * 0.5 + 30.0:
			continue
		var p := C + dir(ang) * r
		if _in_any_stairs(p, 34.0):
			continue
		if not _tree_ok(p, tr, 40.0):
			continue
		var near_prop := false
		for o in props:
			if o["kind"] in ["car", "crate"] and p.distance_to(o["c"]) < (o["size"] as Vector2).length() * 0.5 + tr + 60.0:
				near_prop = true
		if near_prop:
			continue
		circle("tree", p, tr, {"canopy": rng.randf_range(44.0, 66.0), "height": rng.randf_range(130.0, 200.0), "seed": rng.randi() % 1000})
		placed += 1


func _on_street(p: Vector2, margin: float) -> bool:
	for m in mevzis:
		var cp := Geometry2D.get_closest_point_to_segment(p, C, C + m["dir"] * (EXTENT * 2.0))
		if cp.distance_to(p) < STREET_W * 0.5 + margin:
			return true
	return false


func _build_city() -> void:
	var car_colors := [Color(0.86, 0.86, 0.84), Color(0.12, 0.13, 0.15), Color(0.6, 0.08, 0.07),
		Color(0.85, 0.7, 0.15), Color(0.16, 0.26, 0.48), Color(0.45, 0.46, 0.47), Color(0.3, 0.32, 0.28)]
	# çevre yolunda terk edilmiş araçlar
	var road_mid := (ROAD_IN + ROAD_OUT) * 0.5
	for ang in [5.0, 28.0, 85.0, 110.0, 178.0, 200.0, 232.0, 258.0, 280.0, 300.0, 345.0]:
		var near := false
		for m in mevzis:
			if ang_diff(ang, m["angle"]) < 12.0:
				near = true
		if near:
			continue
		var p := C + dir(ang) * (road_mid + rng.randf_range(-50.0, 50.0))
		rect("car", p, Vector2(106, 43), deg_to_rad(ang + 90.0) + rng.randf_range(-0.6, 0.6),
			{"color": car_colors[rng.randi() % car_colors.size()], "wreck": rng.randf() < 0.3})
	# sokak lambaları (çevre yolu kenarı)
	for i in 24:
		var ang := i * 15.0 + 7.5
		var p := C + dir(ang) * (ROAD_OUT + 22.0)
		if _on_street(p, -40.0):
			continue
		circle("lamp", p, 5.0, {"height": 190.0})
		if rng.randf() < 0.55:
			lights.append({"p": p, "z": 190.0, "color": Color(1.0, 0.62, 0.28), "energy": 1.4, "kind": "streetlamp"})
	# caddelerde araçlar, çöp konteynerleri, yanan bir araç
	var burning_done := false
	for m in mevzis:
		var dv: Vector2 = m["dir"]
		var side: Vector2 = m["side"]
		for k in 3:
			var dist := ROAD_OUT + 90.0 + k * 150.0 + rng.randf_range(-25, 25)
			if dist > SPAWN_R - 90.0:
				continue
			var lateral := (60.0 if k % 2 == 0 else -64.0) + rng.randf_range(-10, 10)
			var p := C + dv * dist + side * lateral
			if k == 1:
				rect("dumpster", p, Vector2(48, 29), dv.angle() + rng.randf_range(-0.3, 0.3))
			else:
				var burning := not burning_done and k == 2
				var o := rect("car", p, Vector2(106, 43), dv.angle() + rng.randf_range(-0.45, 0.45),
					{"color": car_colors[rng.randi() % car_colors.size()], "wreck": burning or rng.randf() < 0.3, "burning": burning})
				if burning:
					burning_done = true
					lights.append({"p": o["c"], "z": 50.0, "color": Color(1.0, 0.45, 0.12), "energy": 3.0, "kind": "fire"})
		for s in [-1.0, 1.0]:
			for k in 3:
				var p: Vector2 = C + dv * (ROAD_OUT + 120.0 + k * 240.0) + side * (STREET_W * 0.5 + 6.0) * s
				if (p - C).length() > EXTENT * 1.3:
					continue
				circle("lamp", p, 5.0, {"height": 190.0})
				if rng.randf() < 0.5:
					lights.append({"p": p, "z": 190.0, "color": Color(1.0, 0.62, 0.28), "energy": 1.4, "kind": "streetlamp"})
	# apartmanlar (Konya tipi 3–6 katlı)
	var palette := [Color(0.86, 0.8, 0.68), Color(0.78, 0.74, 0.66), Color(0.82, 0.7, 0.58),
		Color(0.72, 0.7, 0.66), Color(0.88, 0.84, 0.76), Color(0.74, 0.62, 0.52), Color(0.66, 0.68, 0.7)]
	var x := -EXTENT - 120.0
	while x < EXTENT + 120.0:
		var y := -EXTENT - 120.0
		var bw := rng.randf_range(250.0, 380.0)
		while y < EXTENT + 120.0:
			var size := Vector2(bw - rng.randf_range(10, 40), rng.randf_range(220.0, 360.0))
			var c := Vector2(x, y) + size * 0.5
			var ok := c.distance_to(C) > BUILD_MIN + size.length() * 0.5
			var corners := [c - size * 0.5, c + size * 0.5, c + Vector2(size.x, -size.y) * 0.5, c + Vector2(-size.x, size.y) * 0.5]
			for q in corners + [c]:
				if _on_street(q, 30.0) or q.distance_to(C) < BUILD_MIN:
					ok = false
			if ok:
				# izleyiciye (ekranın altına) yakın binalar alçak: tepeyi ve sokakları kapatmasın
				var toward_viewer := (c.x + c.y) * 0.7071 > 200.0
				rect("building", c, size, 0.0, {"color": palette[rng.randi() % palette.size()],
					"floors": rng.randi_range(1, 2) if toward_viewer else rng.randi_range(3, 6),
					"seed": rng.randi() % 10000, "roof": rng.randi() % 3})
			y += size.y + rng.randf_range(60.0, 110.0)
		x += bw + rng.randf_range(70.0, 120.0)
