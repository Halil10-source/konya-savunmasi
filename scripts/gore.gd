## Kan, et ve kopan parçalar. Yerdeki lekeler ve uçan damlalar iki MultiMesh'te toplanır (birer çizim), yörüngeler
## shader'da zamandan hesaplanır; gerçek parçalar (kol, bacak, baş, gövde…) havuzlu sprite'lardır, balistik uçar,
## seker, kayar, kan izi bırakır ve yerde kalır. Hepsinin saniyelik bütçesi vardır.
extends Node2D

# yerdeki lekeler üç ayrı halkada döner: saniyede onlarca minik damla, büyük kan göllerinin ve sürüklenme izlerinin yerini kapmasın
const RING := [230, 210, 220]      # göl ve büyük leke, uzun iz, damla
const MAX_DEC := 660
const MAX_FLY := 800
const MAX_GIB := 52
const G := 430.0            # px/s2 (40 px = 1 m, oyun hissi için biraz ağır)
const DIRS := "res://assets/gibs/"

var iso
var height_at: Callable
var snd := Callable()
var now := 0.0

var cells := {}             # ad -> [ilk sıra, adet]
var cell_tab := PackedVector4Array()
var dec_mm: MultiMesh
var fly_mm: MultiMesh
var dec_mat: ShaderMaterial
var fly_mat: ShaderMaterial
var dec_i := [0, 0, 0]
var fly_i := 0
var ex := Vector2.ZERO
var ey := Vector2.ZERO

var gib_meta := {}
var gib_ss := 2.25
var gib_tex: Texture2D
var gib_mat: ShaderMaterial
var gibs: Array = []        # etkin ve duran parçalar
var gib_next := 0
var budget := 14.0          # saniyede en çok parça (birikimli)
var spray_b := 90.0
var stumps: Array = []      # kanayan kopuklar
var late: Array = []        # gecikmeli işler: [an, Callable]


class Gib:
	var spr: Sprite2D
	var on := false
	var fly := false
	var p := Vector2.ZERO
	var z := 0.0
	var v := Vector2.ZERO
	var vz := 0.0
	var f := 0.0
	var fs := 0.0
	var born := 0.0
	var drip := 0.0
	var bleed := 1.0
	var meta: Dictionary
	var hits := 0
	var size := 1.0
	var flat := false


var dry := OS.get_environment("ST_KAN") == "0"      # mağaza çekimi: herkese gösterilebilir, kansız görüntü


func setup(p_iso, p_height: Callable, ground: Node2D, actors: Node2D) -> void:
	iso = p_iso
	height_at = p_height
	ex = iso.screen(Vector2(1, 0)) - iso.screen(Vector2.ZERO)
	ey = iso.screen(Vector2(0, 1)) - iso.screen(Vector2.ZERO)
	var js: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIRS + "blood.json"))
	for n in ["splat", "cast", "pool", "drag", "crawl", "spot", "drop", "strand", "chunk", "chip", "mist"]:
		cells[n] = [cell_tab.size(), js[n].size()]
		for q in js[n]:
			cell_tab.append(Vector4(q[0], q[1], q[2], q[3]))
	# köşe dizisi küçük kalsın diye yer lekeleri ve uçanlar ayrı tablo kullanır
	var atlas: Texture2D = load(DIRS + "blood.png")
	dec_mat = _mat("res://shaders/blood_decal.gdshader", atlas, 0, 32)
	fly_mat = _mat("res://shaders/blood_fly.gdshader", atlas, int(cells["drop"][0]), 40)
	dec_mm = _multi(MAX_DEC, dec_mat, ground, 0, true)
	fly_mm = _multi(MAX_FLY, fly_mat, actors, 3906, false)
	var gj: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIRS + "gibs.json"))
	gib_ss = float(gj["ss"])
	gib_tex = load(DIRS + "gibs.png")
	gib_mat = ShaderMaterial.new()
	gib_mat.shader = load("res://shaders/gib.gdshader")
	gib_mat.set_shader_parameter("nrm_tex", load(DIRS + "gibs_n.png"))
	for n in gj["p"]:
		var q: Dictionary = gj["p"][n]
		var fr: Array = []
		for f in q["f"]:
			fr.append([Rect2(f[0], f[1], f[2], f[3]), Vector2(f[4], f[5])])
		gib_meta[n] = {"f": fr, "r": float(q["r"]) * 40.0, "rest": q["rest"]}
	for i in MAX_GIB:
		var g := Gib.new()
		g.spr = Sprite2D.new()
		g.spr.texture = gib_tex
		g.spr.centered = false
		g.spr.region_enabled = true
		g.spr.material = gib_mat
		g.spr.visible = false
		g.spr.z_as_relative = false
		g.spr.top_level = true
		actors.add_child(g.spr)
		gibs.append(g)


func _mat(path: String, atlas: Texture2D, from: int, n: int) -> ShaderMaterial:
	var mt := ShaderMaterial.new()
	mt.shader = load(path)
	mt.set_shader_parameter("atlas", atlas)
	var t := PackedVector4Array()
	for i in n:
		t.append(cell_tab[mini(from + i, cell_tab.size() - 1)])
	mt.set_shader_parameter("cells", t)
	return mt


func _multi(n: int, mt: ShaderMaterial, parent: Node2D, zi: int, rel: bool) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_2D
	mm.use_colors = true
	mm.use_custom_data = true
	# birim kare (y aşağı): QuadMesh'in dokusu 2B'de ters durur
	var am := ArrayMesh.new()
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-0.5, -0.5, 0), Vector3(0.5, -0.5, 0), Vector3(0.5, 0.5, 0), Vector3(-0.5, 0.5, 0)])
	arr[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mm.mesh = am
	mm.instance_count = n
	mm.custom_aabb = AABB(Vector3(-4000, -4000, -1), Vector3(8000, 8000, 2))
	for i in n:
		mm.set_instance_transform_2d(i, Transform2D(Vector2.ZERO, Vector2(-1e6, 0), Vector2.ZERO))
		mm.set_instance_custom_data(i, Color(0, 0, 0, 0))
		mm.set_instance_color(i, Color(0, 0, 0, 0))
	var node := MultiMeshInstance2D.new()
	node.multimesh = mm
	node.material = mt
	node.z_index = zi
	node.z_as_relative = rel
	parent.add_child(node)
	return mm


func clear() -> void:
	for i in MAX_DEC:
		dec_mm.set_instance_custom_data(i, Color(0, 0, 0, 0))
	for i in MAX_FLY:
		fly_mm.set_instance_color(i, Color(0, 0, 0, 0))
	for g in gibs:
		g.on = false
		g.fly = false
		g.spr.visible = false
	stumps.clear()
	late.clear()


func to_scr(v: Vector2) -> Vector2:
	return ex * v.x + ey * v.y


## Dünya yönünün yer düzlemindeki leke açısı.
func ang_of(v: Vector2) -> float:
	var s := to_scr(v)
	return atan2(s.y / iso.se, s.x)


func _cell(n: String) -> int:
	var q: Array = cells[n]
	return int(q[0]) + randi() % int(q[1])


# ------------------------------------------------------------------ yerdeki lekeler
var roll := Vector2.ZERO      # yol savaşında yer kayar: izler kayan katmanın kendi yerine konur (ride.gd)
var flat_max := INF           # bundan yüksek döşemede leke kalmaz (giden vagon)


## size: px (40 = 1 m); grow: yayılma süresi (0: anında); delay: şu kadar sonra belirir
func stain(kind: String, p: Vector2, z: float, size: float, ang := INF, grow := 0.0, a := 1.0, delay := 0.0, aspect := 1.0, tint := Color(1, 1, 1), life := 150.0) -> void:
	if z > flat_max:
		return
	stain_scr(kind, iso.screen(p, z), size, ang, grow, a, delay, aspect, tint, life)


func stain_scr(kind: String, s: Vector2, size: float, ang := INF, grow := 0.0, a := 1.0, delay := 0.0, aspect := 1.0, tint := Color(1, 1, 1), life := 150.0) -> void:
	if dry:
		return
	var rn := 1 if kind in ["cast", "crawl"] else (0 if kind in ["pool", "drag"] or size >= 26.0 else 2)
	var i: int = dec_i[rn] + (0 if rn == 0 else (RING[0] if rn == 1 else RING[0] + RING[1]))
	dec_i[rn] = (dec_i[rn] + 1) % RING[rn]
	if ang == INF:
		ang = randf() * TAU
	dec_mm.set_instance_transform_2d(i, Transform2D(Vector2(size, ang), Vector2(now + delay, maxf(grow, 0.12)), s - roll))
	dec_mm.set_instance_color(i, Color(tint.r, tint.g, tint.b, a))
	var rub := kind == "drag" or kind == "crawl"
	dec_mm.set_instance_custom_data(i, Color(_cell(kind), aspect * (-1.0 if rub and randf() < 0.5 else 1.0), 1.0 if rub else (2.0 if kind == "pool" else (0.25 if kind != "cast" else 0.0)), life))


## Cesedin altında yavaşça büyüyen göl.
func pool(p: Vector2, z: float, size: float, grow := 9.0, delay := 0.0) -> void:
	stain("pool", p, z, size, INF, grow, 1.0, delay)


# ------------------------------------------------------------------ uçanlar
const KIND := {"drop": 0.0, "mist": 1.0, "chunk": 2.0, "strand": 3.0, "chip": 4.0}


## Tek damla/topak: p yer noktası, h yerden yükseklik, v yer hızı (px/s), vh düşey hız.
func drop(kind: String, p: Vector2, z: float, h: float, v: Vector2, vh: float, size: float, a := 1.0, spot := 0.0) -> void:
	if dry or spray_b < 1.0:
		return
	spray_b -= 0.35
	var i := fly_i
	fly_i = (fly_i + 1) % MAX_FLY
	var life: float
	if kind == "mist":
		life = randf_range(0.16, 0.26) if a > 1.0 else randf_range(0.45, 0.95)      # a > 1: yaradaki kısa buğu
	else:
		life = minf((vh + sqrt(vh * vh + 2.0 * G * maxf(h, 0.1))) / G, 2.4)
	var sv := to_scr(v)
	fly_mm.set_instance_transform_2d(i, Transform2D(sv, Vector2(vh, now), iso.screen(p, z)))
	fly_mm.set_instance_color(i, Color(h, size, life, float(_cell(kind) - int(cells["drop"][0]))))
	fly_mm.set_instance_custom_data(i, Color(KIND[kind], randf(), a, z))
	if spot > 0.0:
		# damlanın düşeceği yerdeki leke: hız yönünde uzar
		var q := p + v * (1.0 - exp(-1.3 * life)) / 1.3
		var sp := v.length()
		stain("spot" if randf() < 0.6 else "splat", q, height_at.call(q), spot, ang_of(v), 0.0, 0.95, life, clampf(1.0 - sp / 500.0, 0.45, 1.0))


## Yönlü püskürme: dirw yer yönü (sıfırsa her yöne), n damla, spd hız (px/s), up düşey hız, cone rad.
func spray(p: Vector2, z: float, h: float, dirw: Vector2, n: int, spd: float, up: float, cone := 0.6, size := 9.0, mist := 2) -> void:
	for i in int(n * 3.4):
		var d: Vector2 = Vector2.from_angle(dirw.angle() + randfn(0.0, cone * 0.6)) if dirw != Vector2.ZERO else Vector2.from_angle(randf() * TAU)
		var k := randf_range(0.2, 1.0)
		# boylar geniş dağılır: çoğu toz gibi ince, birkaçı iri; ince damla daha uzağa gider
		var u := pow(randf(), 3.0)
		var s := size * (0.11 + 0.36 * u)
		drop("drop", p, z, h * randf_range(0.84, 1.14), d * spd * k * (1.12 - 0.35 * u), up * randf_range(-0.25, 1.0), s, 1.0, s * randf_range(1.5, 3.6) if randf() < 0.3 else 0.0)
	# yaradan çıkan ince buğu: bir an görünür
	for i in 2:
		var d3: Vector2 = dirw.rotated(randf_range(-0.4, 0.4)) if dirw != Vector2.ZERO else Vector2.from_angle(randf() * TAU)
		drop("mist", p + d3 * 3.0, z, h, d3 * spd * randf_range(0.35, 0.8), up * 0.25, size * randf_range(1.3, 2.3), 1.001)
	for i in mist:
		var d2: Vector2 = dirw.rotated(randf_range(-cone, cone)) if dirw != Vector2.ZERO else Vector2.from_angle(randf() * TAU)
		drop("mist", p, z, h, d2 * spd * randf_range(0.3, 0.9), up * 0.4, size * randf_range(1.8, 3.4), 0.34)


## Mermi isabeti: giriş deliğinden kısa püskürme, çıkış yönünde konik sıçrama; ara sıra yerde uzun iz.
func hit(p: Vector2, z: float, h: float, dirw: Vector2, amount := 1.0) -> void:
	spray(p, z, h, dirw, int(4 + 5 * amount), 190.0 + 60.0 * amount, 80.0, 0.5, 7.0 + 2.0 * amount, 1 + int(amount))
	if randf() < 0.3 * amount:
		drop("mist", p, z, h, -dirw * 60.0, 20.0, 12.0, 0.4)
	if randf() < 0.32 * amount:
		stain("cast", p + dirw * randf_range(12, 26), height_at.call(p + dirw * 20.0), randf_range(34, 58) * sqrt(amount), ang_of(dirw), 0.14, 0.9, 0.22, randf_range(0.5, 0.9))


## Kafadan vuruş: sis, kemik, beyin; arkada uzun sıçrama.
func headshot(p: Vector2, z: float, h: float, dirw: Vector2) -> void:
	spray(p, z, h, dirw, 16, 290.0, 150.0, 0.55, 9.0, 5)
	for i in 4:
		drop("chip", p, z, h, dirw.rotated(randf_range(-0.7, 0.7)) * randf_range(70, 240), randf_range(60, 190), randf_range(7, 12))
	for i in 5:
		drop("chunk", p, z, h, dirw.rotated(randf_range(-0.6, 0.6)) * randf_range(60, 230), randf_range(30, 170), randf_range(6, 11), 1.0, randf_range(8, 16))
	var q := p + dirw * 34.0
	stain("cast", q, height_at.call(q), randf_range(72, 104), ang_of(dirw), 0.2, 1.0, 0.24, 0.8)
	stain("spot", q + dirw * 26.0, height_at.call(q), randf_range(22, 34), INF, 0.0, 1.0, 0.34)


# ------------------------------------------------------------------ kopan parçalar
func gib(name: String, p: Vector2, z: float, h: float, v: Vector2, vz: float, bleed := 1.0, size := 1.0, dye := []) -> bool:
	if budget < 1.0 or not gib_meta.has(name):
		return false
	budget -= 1.0
	var g: Gib = null
	for i in MAX_GIB:      # boş ya da en eski duran
		var c: Gib = gibs[(gib_next + i) % MAX_GIB]
		if not c.on:
			g = c
			gib_next = (gib_next + i + 1) % MAX_GIB
			break
	if g == null:
		var old := INF
		for c in gibs:
			var age: float = c.born + (1000.0 if c.fly else 0.0)
			if age < old:
				old = age
				g = c
	g.on = true
	g.fly = true
	g.p = p
	g.z = z + h
	g.v = v
	g.vz = vz
	g.meta = gib_meta[name]
	g.f = randf() * 12.0
	g.fs = randf_range(9.0, 26.0) * (1.0 if randf() < 0.5 else -1.0)
	g.born = now
	g.drip = 0.0
	g.bleed = bleed
	g.hits = 0
	g.size = size
	g.flat = name.begins_with("x_gut")
	g.spr.visible = true
	g.spr.modulate.a = 1.0
	g.spr.scale = Vector2.ONE * size / gib_ss
	g.spr.flip_h = randf() < 0.5
	g.spr.set_instance_shader_parameter("dy", dye[1] if dye.size() > 1 else Vector4.ZERO)
	if dye.size() > 1:
		g.spr.set_instance_shader_parameter("dk", dye[0])
	_put(g)
	return true


func _put(g: Gib) -> void:
	var gz: float = height_at.call(g.p)
	var fi := posmod(int(g.f), 12)
	var q: Array = g.meta["f"][fi]
	g.spr.region_rect = q[0]
	g.spr.offset = q[1] if not g.spr.flip_h else Vector2(-q[1].x - q[0].size.x, q[1].y)
	g.spr.position = iso.screen(g.p, g.z)
	g.spr.z_index = clampi(iso.sort_z(g.p, gz) - (6 if not g.fly else -4), -3800, 3890)
	g.spr.set_instance_shader_parameter("inst", Vector4(maxf(g.z - gz, 0.0), gz, clampf(1.0 - (now - g.born) / 40.0, 0.25, 1.0), 0.0))


func _tick_gib(g: Gib, dt: float) -> void:
	var gz: float = height_at.call(g.p)
	g.vz -= G * dt
	g.p += g.v * dt
	g.z += g.vz * dt
	g.f += g.fs * dt
	var low: float = gz + float(g.meta["r"]) * 0.22 * g.size
	if g.bleed > 0.0:
		g.drip -= dt
		if g.drip <= 0.0 and g.z > low + 2.0:
			g.drip = randf_range(0.035, 0.08) / g.bleed
			drop("drop", g.p, gz, g.z - gz, g.v * randf_range(0.2, 0.6), g.vz * 0.4, randf_range(1.8, 4.2), 1.0, randf_range(5, 11) if randf() < 0.5 else 0.0)
	if g.z <= low and g.vz < 0.0:
		g.z = low
		g.hits += 1
		var sp := g.v.length()
		if g.hits <= 2:
			stain("splat" if g.hits == 1 else "spot", g.p, gz, (16.0 + float(g.meta["r"]) * 1.7) * g.size * clampf(g.bleed, 0.3, 1.2) * (1.0 if g.hits == 1 else 0.7), INF, 0.1, 0.95)
			if sp > 60.0:
				stain("cast", g.p, gz, clampf(sp * 0.35, 24.0, 70.0), ang_of(g.v), 0.12, 0.85, 0.03, 0.5)
			if snd.is_valid() and g.hits == 1:
				snd.call("splat", g.spr.position, -17.0, 0.12, 60)
		g.vz = -g.vz * (0.12 if g.flat else 0.27)
		g.v *= 0.55
		g.fs *= 0.5
		if g.vz < 34.0:
			g.vz = 0.0
			# kayarak durur
			g.v = g.v.move_toward(Vector2.ZERO, 420.0 * dt)
			if g.v.length() < 26.0:
				_rest(g, gz)
				return
	_put(g)


func _rest(g: Gib, gz: float) -> void:
	g.fly = false
	var rs: Array = g.meta["rest"]
	var fi := posmod(int(g.f), 12)
	var best: int = int(rs[0])
	for r in rs:
		if absi(posmod(int(r) - fi + 6, 12) - 6) < absi(posmod(best - fi + 6, 12) - 6):
			best = int(r)
	g.f = float(best) + 0.5
	if g.bleed > 0.3:
		stain("pool", g.p, gz, (14.0 + float(g.meta["r"]) * 2.1) * g.size, INF, 4.0, 0.95)
	_put(g)


# ------------------------------------------------------------------ kanayan kopuk
## at: Callable -> [yer noktası, zemin z, yükseklik, yön] ya da null (bitti); pow: kuvvet, dur: süre
func stump(at: Callable, pow := 1.0, dur := 5.0) -> void:
	if stumps.size() >= 9:
		stumps.pop_front()
	stumps.append({"at": at, "t": 0.0, "dur": dur, "pow": pow, "ph": 0.0})


func _tick_stumps(dt: float) -> void:
	for i in range(stumps.size() - 1, -1, -1):
		var s: Dictionary = stumps[i]
		s["t"] += dt
		s["ph"] -= dt
		var k: float = 1.0 - s["t"] / s["dur"]
		if k <= 0.0:
			stumps.remove_at(i)
			continue
		if s["ph"] <= 0.0:
			# kalp atışı: güçlü püskürme, araları sızıntı
			var beat: bool = int(s["t"] / 0.46) != int((s["t"] - 0.12) / 0.46) or s["t"] < 0.12
			s["ph"] = 0.06 if beat else 0.13
			var q = s["at"].call()
			if q == null:
				stumps.remove_at(i)
				continue
			var pw: float = s["pow"] * k * (1.0 if beat else 0.3)
			var d: Vector2 = q[3]
			if beat:
				# fışkırma: aynı yöne giden ip ve arkasından boncuk boncuk kopan damlalar
				var jd := d.rotated(randf_range(-0.22, 0.22))
				var jv := 50.0 + 130.0 * pw
				var ju := 60.0 + 110.0 * pw
				if randf() < 0.6:
					drop("strand", q[0], q[1], q[2], jd * jv, ju, randf_range(9, 14) * (0.7 + 0.5 * pw), 1.0, randf_range(8, 17))
				for j in 7:
					var jk := randf_range(0.62, 1.12)
					drop("drop", q[0], q[1], q[2], jd.rotated(randfn(0.0, 0.09)) * jv * jk, ju * jk * randf_range(0.93, 1.07), 1.4 + 3.4 * pow(randf(), 2.0), 1.0, randf_range(4, 11) if j < 3 else 0.0)
			else:
				drop("drop", q[0], q[1], q[2], d.rotated(randf_range(-0.4, 0.4)) * 40.0 * pw, 30.0 * pw, randf_range(1.8, 3.8), 1.0, randf_range(5, 12))
			if beat:
				if randf() < 0.4:
					drop("mist", q[0], q[1], q[2], d * 70.0 * pw, 30.0, 16.0, 0.35)


func later(delay: float, f: Callable) -> void:
	late.append([now + delay, f])


func tick(dt: float) -> void:
	now += dt
	budget = minf(26.0, budget + 22.0 * dt)
	spray_b = minf(150.0, spray_b + 170.0 * dt)
	dec_mat.set_shader_parameter("now", now)
	fly_mat.set_shader_parameter("now", now)
	for g in gibs:
		if g.on:
			if g.fly:
				_tick_gib(g, minf(dt, 0.033))
			elif now - g.born > 45.0:
				g.spr.modulate.a = 1.0 - (now - g.born - 45.0) / 3.0
				if now - g.born > 48.0:
					g.on = false
					g.spr.visible = false
	if not stumps.is_empty():
		_tick_stumps(dt)
	for i in range(late.size() - 1, -1, -1):
		if now >= late[i][0]:
			var f: Callable = late[i][1]
			late.remove_at(i)
			f.call()
