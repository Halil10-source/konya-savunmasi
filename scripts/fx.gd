## Efektler: namlu alevi, iz mermisi, kan, toz, kıymık, kıvılcım, patlama, alev, duman, yazı, kamera sarsıntısı.
## Dokular çalışma anında üretilir; parçacıklar CPUParticles2D (web'de de çalışır).
extends Node2D

const ADD := CanvasItemMaterial.BLEND_MODE_ADD
const BoomScript = preload("res://scripts/boom.gd")

var iso
var glow_tex: Texture2D
var soft_tex: Texture2D
var chip_tex: Texture2D
var streak_tex: Texture2D
var splat_texs: Array[Texture2D] = []
var casing_tex: Texture2D
var flash_texs: Array[Texture2D] = []
var hole_tex: Texture2D
var spray_tex: Texture2D
var bone_tex: Texture2D
var gib_cache := {}
var casings: Array = []
var MAX_CASINGS := 60
var decal_layer: Node2D
var top_layer: Node2D
var add_mat: CanvasItemMaterial
var decal_mat: ShaderMaterial
var shake_amt := 0.0
var boom: Node2D
var night := 0.0
var snd := Callable()   # (ad, ekran noktası, dB, perde oynaması, ara ms): konumlu ses
var decals: Array = []
var MAX_DECALS := 260
## Mobilde daha az parçacık ve iz (akıcılık için)
var q := 1.0


func _init() -> void:
	if OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios"):
		q = 0.55
		MAX_DECALS = 110
	glow_tex = _radial(64, [Color(1, 1, 1, 1), Color(1, 1, 1, 0.35), Color(1, 1, 1, 0)], [0.0, 0.25, 1.0])
	soft_tex = load("res://assets/fx/puff.png") if ResourceLoader.exists("res://assets/fx/puff.png") else _soft_blob(64)
	chip_tex = _radial(8, [Color(1, 1, 1, 1), Color(1, 1, 1, 1), Color(1, 1, 1, 0)], [0.0, 0.6, 1.0])
	streak_tex = _streak()
	for i in 5:
		splat_texs.append(_splat(64, i))
	casing_tex = _casing()
	for i in 3:
		flash_texs.append(_flash(i))
	hole_tex = _radial(16, [Color(0.02, 0.02, 0.02, 0.95), Color(0.05, 0.045, 0.04, 0.7), Color(0.1, 0.09, 0.08, 0)], [0.0, 0.35, 1.0])
	spray_tex = _spray()
	bone_tex = _radial(8, [Color(0.92, 0.88, 0.78, 1), Color(0.8, 0.74, 0.62, 1), Color(0.6, 0.5, 0.4, 0)], [0.0, 0.55, 1.0])
	if q < 1.0:
		MAX_CASINGS = 24
	add_mat = CanvasItemMaterial.new()
	add_mat.blend_mode = ADD


func setup(p_iso, decal_parent: Node2D, top_parent: Node2D, actor_shader: Shader) -> void:
	iso = p_iso
	decal_layer = decal_parent
	top_layer = top_parent
	decal_mat = ShaderMaterial.new()
	decal_mat.shader = actor_shader
	decal_mat.set_shader_parameter("decal", 1.0)
	decal_mat.set_shader_parameter("xray", 0.0)
	boom = BoomScript.new()
	top_layer.add_child(boom)
	boom.setup(self)


# ------------------------------------------------------------------ dokular
func _radial(sz: int, cols: Array, offs: Array) -> Texture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray(cols)
	g.offsets = PackedFloat32Array(offs)
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = sz
	t.height = sz
	return t


func _soft_blob(sz: int) -> Texture2D:
	var img := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var n := FastNoiseLite.new()
	n.frequency = 0.09
	n.seed = 3
	for y in sz:
		for x in sz:
			var d := Vector2(x - sz / 2.0, y - sz / 2.0).length() / (sz / 2.0)
			var a := clampf(1.0 - d, 0.0, 1.0)
			a = a * a * (0.6 + 0.4 * (n.get_noise_2d(x, y) * 0.5 + 0.5))
			img.set_pixel(x, y, Color(1, 1, 1, a))
	return ImageTexture.create_from_image(img)


func _streak() -> Texture2D:
	var img := Image.create(32, 6, false, Image.FORMAT_RGBA8)
	for y in 6:
		for x in 32:
			var a := (1.0 - absf(y - 2.5) / 3.0) * (x / 32.0)
			img.set_pixel(x, y, Color(1, 1, 1, clampf(a, 0, 1)))
	return ImageTexture.create_from_image(img)


func _casing() -> Texture2D:
	# pirinç kovan: 7x3, uzunlamasına parlak şerit
	var img := Image.create(7, 3, false, Image.FORMAT_RGBA8)
	for y in 3:
		for x in 7:
			var hl := 1.0 if y == 0 else (0.75 if y == 1 else 0.5)
			var c := Color(0.95, 0.72, 0.3).darkened(0.0) * hl
			if x == 0:
				c = Color(0.6, 0.45, 0.2)
			c.a = 1.0
			img.set_pixel(x, y, c)
	return ImageTexture.create_from_image(img)


## Uçan bomba dokuları: 40 mm (he), el bombası, molotof. 3 kat büyük çizilir, küçültülmüş gösterilir.
var _shells := {}


func shell_tex(kind: String) -> Texture2D:
	if _shells.has(kind):
		return _shells[kind]
	var w := 13 if kind == "he" else (10 if kind == "grenade" else 14)
	var h := 6 if kind == "he" else (8 if kind == "grenade" else 7)
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in h:
		for x in w:
			var u := (x + 0.5) / w
			var v := (y + 0.5) / h * 2.0 - 1.0
			var rad := 1.0
			var c := Color(0.3, 0.33, 0.2)
			if kind == "he":
				rad = 1.0 if u < 0.62 else sqrt(maxf(0.0, 1.0 - pow((u - 0.62) / 0.38, 2.0)))
				c = Color(0.86, 0.68, 0.3) if u < 0.18 else (Color(0.85, 0.72, 0.25) if u > 0.66 else Color(0.32, 0.36, 0.22))
			elif kind == "grenade":
				rad = sqrt(maxf(0.0, 1.0 - pow(u * 2.0 - 1.0, 2.0)))
			else:
				rad = 1.0 if u < 0.6 else 0.42
				c = Color(0.3, 0.42, 0.24) if u < 0.85 else Color(1.0, 0.75, 0.3)
			if absf(v) > rad:
				continue
			c = c * (1.25 - 0.6 * (v * 0.5 + 0.5))
			c.a = 1.0
			img.set_pixel(x, y, c)
	_shells[kind] = ImageTexture.create_from_image(img)
	return _shells[kind]


func _flash(seed_: int) -> Texture2D:
	# namlu alevi: ileri uzayan çekirdek + yanlara açılan yıldız dilleri (her atışta farklı biri)
	var rng := RandomNumberGenerator.new()
	rng.seed = 501 + seed_
	var w := 64
	var h := 32
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var petals := []
	for i in 5:
		petals.append([rng.randf_range(-1.2, 1.2), rng.randf_range(0.35, 0.8), rng.randf_range(0.05, 0.12)])
	for y in h:
		for x in w:
			var u := float(x) / w          # 0 namlu, 1 uç
			var v := (float(y) - h / 2.0) / (h / 2.0)
			# ana koni
			var core := clampf(1.0 - absf(v) / (0.12 + 0.55 * u * (1.0 - u) * 2.0), 0.0, 1.0) * clampf(1.0 - u * 1.05, 0.0, 1.0)
			var a := core * core
			# yan diller
			for pt in petals:
				var ang: float = pt[0]
				var dx := u
				var dy := v * 0.5
				var along := dx * cos(ang) + dy * sin(ang)
				var perp := -dx * sin(ang) + dy * cos(ang)
				if along > 0.0 and along < pt[1]:
					a = maxf(a, clampf(1.0 - absf(perp) / (pt[2] * (1.0 - along / pt[1])), 0.0, 1.0) * (1.0 - along / pt[1]) * 0.8)
			var hot := clampf(a * 1.4, 0.0, 1.0)
			img.set_pixel(x, y, Color(1.0, 0.75 + 0.25 * hot, 0.35 + 0.6 * hot * hot, clampf(a, 0.0, 1.0)))
	return ImageTexture.create_from_image(img)


func _spray() -> Texture2D:
	# yön verilmiş kan sıçraması (kafadan vuruş): bir uçtan genişleyen damla yelpazesi
	var rng := RandomNumberGenerator.new()
	rng.seed = 909
	var w := 96
	var h := 48
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var drops := []
	for i in 40:
		var u := pow(rng.randf(), 0.7)
		drops.append([Vector2(u * w * 0.95, h / 2.0 + rng.randf_range(-1, 1) * h * 0.45 * u), 1.0 + rng.randf() * 3.5 * (1.0 - u * 0.6)])
	for y in h:
		for x in w:
			var vv := 0.0
			var pp := Vector2(x, y)
			for d in drops:
				var dd: float = pp.distance_to(d[0]) / d[1]
				vv += 1.0 / (1.0 + dd * dd * dd * dd)
			var core := clampf(1.0 - pp.distance_to(Vector2(4, h / 2.0)) / 12.0, 0.0, 1.0)
			var a := clampf((vv + core) * 2.0 - 0.6, 0.0, 1.0)
			img.set_pixel(x, y, Color(0.3, 0.02, 0.015, a * 0.9))
	return ImageTexture.create_from_image(img)


## Kopan uzuv dokusu: deri silindiri (gölgeli), giysi kısmı, uçta el/ayakkabı, kopuk uçta kemik ve et.
func gib_tex(kind: String, skin: Color, cloth: Color) -> Texture2D:
	var key := "%s_%s_%s" % [kind, skin.to_html(), cloth.to_html()]
	if gib_cache.has(key):
		return gib_cache[key]
	var w := 34 if kind == "arm" else 40
	var h := 10 if kind == "arm" else 12
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(key)
	for y in h:
		for x in w:
			var u := float(x) / (w - 1)
			var rad := 0.5
			if kind == "arm":
				rad = 0.36 if u < 0.78 else 0.46     # el biraz daha geniş
			else:
				rad = 0.46 - 0.12 * u if u < 0.82 else 0.5   # ayakkabı
			var v := (float(y) - (h - 1) / 2.0) / ((h - 1) / 2.0)
			if absf(v) > rad * 2.0:
				continue
			var nv := v / (rad * 2.0)
			var shade := 0.55 + 0.45 * sqrt(maxf(0.0, 1.0 - nv * nv)) - 0.25 * maxf(0.0, nv)
			var c: Color
			if u < 0.08:
				# kopuk uç: et ve ortada kemik
				c = Color(0.92, 0.88, 0.78) if absf(nv) < 0.35 else Color(0.45, 0.03, 0.02)
			elif kind == "arm" and u < 0.55:
				c = cloth * shade     # kol yeni
			elif kind == "leg" and u < 0.82:
				c = cloth * shade     # pantolon
			elif kind == "leg":
				c = Color(0.08, 0.07, 0.06) * shade   # ayakkabı
			else:
				c = skin * shade
				if u > 0.9 and absf(nv) > 0.3:
					continue          # parmak araları
			# kan lekeleri
			if u < 0.3 and rng.randf() < (0.3 - u) * 2.5:
				c = c.lerp(Color(0.35, 0.02, 0.01), 0.7)
			c.a = 1.0
			img.set_pixel(x, y, c)
	var tex := ImageTexture.create_from_image(img)
	gib_cache[key] = tex
	return tex


func _splat(sz: int, seed_: int) -> Texture2D:
	var rng := RandomNumberGenerator.new()
	rng.seed = 77 + seed_
	var img := Image.create(sz, sz, false, Image.FORMAT_RGBA8)
	var blobs := []
	for i in 9:
		var c := Vector2(sz / 2.0, sz / 2.0) + Vector2(rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * sz * (0.05 + 0.25 * rng.randf())
		blobs.append([c, sz * rng.randf_range(0.06, 0.2)])
	for i in 14:   # sıçrayan damlalar
		var a := rng.randf() * TAU
		var r := sz * rng.randf_range(0.25, 0.46)
		blobs.append([Vector2(sz / 2.0, sz / 2.0) + Vector2(cos(a), sin(a)) * r, sz * rng.randf_range(0.012, 0.035)])
	for y in sz:
		for x in sz:
			var v := 0.0
			for b in blobs:
				var d: float = (Vector2(x, y) - b[0]).length() / b[1]
				v += 1.0 / (1.0 + d * d * d * d)
			var a := clampf((v - 0.5) * 3.0, 0.0, 1.0)
			var dark := clampf(v * 0.25, 0.0, 0.5)
			img.set_pixel(x, y, Color(0.32 - dark * 0.3, 0.02, 0.015, a * 0.92))
	return ImageTexture.create_from_image(img)


# ------------------------------------------------------------------ yardımcılar
func _sprite(tex: Texture2D, pos: Vector2, z: int, additive: bool, col: Color, scl: Vector2, rot := 0.0) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.position = pos
	s.z_index = z
	s.z_as_relative = false
	s.modulate = col
	s.scale = scl
	s.rotation = rot
	if additive:
		s.material = add_mat
	top_layer.add_child(s)
	return s


func _fade_free(node: CanvasItem, t: float, grow := Vector2.ZERO) -> void:
	var tw := node.create_tween().set_parallel(true)
	tw.tween_property(node, "modulate:a", 0.0, t)
	if grow != Vector2.ZERO:
		tw.tween_property(node, "scale", node.scale + grow, t)
	tw.chain().tween_callback(node.queue_free)


func _particles(pos: Vector2, z: int, amount: int, life: float, tex: Texture2D, col: Gradient, vel: Vector2, dir: Vector2,
		spread: float, grav: Vector2, scl: Vector2, additive := false, damp := 0.0) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.position = pos
	p.z_index = z
	p.z_as_relative = false
	p.emitting = false
	p.one_shot = true
	p.explosiveness = 0.95
	p.amount = maxi(1, int(amount * q))
	p.lifetime = life
	p.texture = tex
	p.direction = dir
	p.spread = spread
	p.initial_velocity_min = vel.x
	p.initial_velocity_max = vel.y
	p.gravity = grav
	p.scale_amount_min = scl.x
	p.scale_amount_max = scl.y
	p.color_ramp = col
	p.damping_min = damp
	p.damping_max = damp * 1.3
	p.angle_min = 0
	p.angle_max = 360
	if additive:
		p.material = add_mat
	top_layer.add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)
	return p


func _grad(cols: Array, offs: Array = []) -> Gradient:
	var g := Gradient.new()
	g.colors = PackedColorArray(cols)
	if offs.is_empty():
		var o := []
		for i in cols.size():
			o.append(float(i) / maxf(1.0, cols.size() - 1))
		g.offsets = PackedFloat32Array(o)
	else:
		g.offsets = PackedFloat32Array(offs)
	return g


func _nightc(c: Color) -> Color:
	# gece parçacıkları da karanlıkta görünsün: hafif mavi ve koyu
	return c.lerp(Color(c.r * 0.45, c.g * 0.5, c.b * 0.62, c.a), night * 0.7)


# ------------------------------------------------------------------ silah
func muzzle(pos: Vector2, dir: Vector2, z: int, big := false, eject := true, hero := false) -> void:
	var a := dir.angle()
	var k := 1.2 if big else (0.9 if hero else 0.8)
	# alev: rastgele yıldız biçimi, ölçeği ve açısı her atışta biraz farklı
	var ft: Texture2D = flash_texs[randi() % flash_texs.size()]
	var f := _sprite(ft, pos + dir * 10 * k, z + 2, true, Color(1.0, 0.9, 0.7, 1), Vector2(0.5, 0.42 * randf_range(0.8, 1.2)) * k, a + randf_range(-0.12, 0.12))
	_fade_free(f, 0.05)
	# yanlara kaçan gaz (namlu freni / alev gizleyici)
	for sgn in [-1.0, 1.0]:
		var sd := dir.rotated(sgn * randf_range(1.2, 1.6))
		var sf := _sprite(streak_tex, pos + sd * 4, z + 2, true, Color(1.0, 0.7, 0.35, 0.7), Vector2(0.35, 0.8) * k, sd.angle())
		_fade_free(sf, 0.04)
	var g := _sprite(glow_tex, pos, z + 2, true, Color(1.0, 0.72, 0.38, 0.8), Vector2(0.5, 0.5) * k)
	_fade_free(g, 0.07, Vector2(0.3, 0.3))
	# zemine ve çevreye düşen ışık (geceleri çok daha belirgin)
	var lg := _sprite(glow_tex, pos + Vector2(0, 26), -4090, true, Color(1.0, 0.6, 0.3, 0.25 + night * 0.45), Vector2(2.6, 1.3) * k)
	_fade_free(lg, 0.07)
	if big or hero:
		boom.add_light(pos + dir * 20.0 + Vector2(0, 14), 150.0 * k, 0.75 * night, 0.07)
	# barut dumanı: namludan ileri çıkıp yavaşça yükselen gri bulut
	var sc := _nightc(Color(0.62, 0.6, 0.57))
	_particles(pos + dir * 6, z + 1, 4 if not big else 7, 1.3, soft_tex, _grad([Color(sc.r, sc.g, sc.b, 0.0), Color(sc.r, sc.g, sc.b, 0.32), Color(sc.r, sc.g, sc.b, 0)], [0.0, 0.1, 1.0]),
		Vector2(20, 60), dir, 22, Vector2(4, -22), Vector2(0.12, 0.3) * k, false, 45.0)
	# kıvılcım taneleri (yanmamış barut)
	_particles(pos + dir * 4, z + 2, 3, 0.18, chip_tex, _grad([Color(1, 0.85, 0.5), Color(1, 0.4, 0.1, 0)]),
		Vector2(150, 320), dir, 12, Vector2.ZERO, Vector2(0.12, 0.22), true)
	if eject:
		casing(pos - dir * 9 + Vector2(0, 2), dir, z)


## Boş kovan: sağa-yukarı fırlar, dönerek düşer, yerde iki kez seker, bir süre parlayıp söner.
func _sound(n: String, p: Vector2, db: float, pv := 0.1, gap := 28) -> void:
	if snd.is_valid():
		snd.call(n, p, db, pv, gap)


func casing(pos: Vector2, dir: Vector2, z: int, snd_name := "casing") -> void:
	var side := Vector2(-dir.y, dir.x)
	if side.y > 0.0:
		side = -side
	var c := Sprite2D.new()
	c.texture = casing_tex
	c.position = pos
	c.z_index = z + 1
	c.z_as_relative = false
	c.scale = Vector2(0.85, 0.85)
	c.modulate = _nightc(Color(1, 1, 1)).lightened(0.0)
	top_layer.add_child(c)
	casings.append(c)
	if casings.size() > MAX_CASINGS:
		var old = casings.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	var v0 := (side * randf_range(45, 70) + Vector2(-dir.x * 20, -randf_range(70, 110)))
	var drop := randf_range(14, 22)
	var t1 := randf_range(0.32, 0.42)
	var land := pos + Vector2(v0.x * t1, drop)
	var spin := randf_range(18, 30) * (1.0 if randf() < 0.5 else -1.0)
	var tw := c.create_tween()
	var p_air := pos
	var p_land := land
	var arc := -v0.y * t1 * 0.5
	var fly := func(tt: float) -> void:
		if is_instance_valid(c):
			c.position = p_air.lerp(p_land, tt) + Vector2(0, -arc * 4.0 * tt * (1.0 - tt))
			c.rotation = spin * tt * t1
	tw.tween_method(fly, 0.0, 1.0, t1)
	var lp_ := land
	tw.tween_callback(func(): _sound(snd_name, lp_, -21.0 if snd_name == "casing" else -17.0, 0.08, 45))
	# sekme 1 ve 2
	for bnc in [[0.16, 9.0, 0.45], [0.09, 3.5, 0.2]]:
		var p0 := land
		var p1 := land + Vector2(v0.x * float(bnc[2]) * 0.3 + randf_range(-3, 3), randf_range(-1, 2))
		land = p1
		var hgt: float = bnc[1]
		var hop := func(tt: float) -> void:
			if is_instance_valid(c):
				c.position = p0.lerp(p1, tt) + Vector2(0, -hgt * 4.0 * tt * (1.0 - tt))
				c.rotation += spin * 0.016
		tw.tween_method(hop, 0.0, 1.0, float(bnc[0]))
	var settle := func() -> void:
		if is_instance_valid(c):
			c.z_index = -4080
			c.modulate = c.modulate.darkened(0.25)
	tw.tween_callback(settle)
	tw.tween_interval(randf_range(3.0, 5.0))
	tw.tween_property(c, "modulate:a", 0.0, 1.0)
	var gone := func() -> void:
		casings.erase(c)
		c.queue_free()
	tw.tween_callback(gone)


func tracer(a: Vector2, b: Vector2, z: int, col := Color(1.0, 0.85, 0.5, 0.9), wide := 1.0, chance := 1.0) -> void:
	# iz mermisi: gerçek fişek izi gibi ince, kısa bir ışık çizgisi; hızla akar, kuyruğu söner
	if chance < 1.0 and randf() > chance:
		return
	var l := Line2D.new()
	var d := b - a
	var dl := d.length()
	if dl < 4.0:
		return
	var dn := d / dl
	var seg := minf(dl * 0.3, 135.0)		# görünen iz boyu (piksel)
	var s := a + d * randf_range(0.04, 0.1)
	l.width = 1.25 * wide
	l.default_color = col
	l.z_index = z + 3
	l.z_as_relative = false
	l.material = add_mat
	l.begin_cap_mode = Line2D.LINE_CAP_NONE
	l.end_cap_mode = Line2D.LINE_CAP_ROUND
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(col.r, col.g * 0.6, col.b * 0.4, 0), Color(col.r, col.g, col.b, col.a * 0.7), Color(1, 0.98, 0.92, 1.0)])
	g.offsets = PackedFloat32Array([0.0, 0.75, 1.0])
	l.gradient = g
	top_layer.add_child(l)
	# çok hafif sıcak hale (yalnız gece belirgin)
	var gl := Line2D.new()
	gl.width = 4.6 * wide
	gl.default_color = Color(1.0, 0.6, 0.3, 1.0)
	gl.z_index = z + 2
	gl.z_as_relative = false
	gl.material = add_mat
	var gg := Gradient.new()
	gg.colors = PackedColorArray([Color(1, 0.5, 0.2, 0), Color(1, 0.62, 0.28, 0.12 + 0.2 * night)])
	gl.gradient = gg
	top_layer.add_child(gl)
	var tl := clampf(dl / 1250.0, 0.045, 0.1)
	var tw := l.create_tween()
	tw.tween_method(func(tt: float):
		var head := s + (b - s) * tt
		var tail := head - dn * minf(seg, (head - s).length() + 6.0)
		var pts := PackedVector2Array([tail, head])
		l.points = pts
		gl.points = pts, 0.12, 1.0, tl)
	tw.tween_callback(l.queue_free)
	tw.tween_callback(gl.queue_free)
	# merminin havada bıraktığı incecik buğu: bir an görünüp dağılır
	if dl > 60.0:
		var vp := Line2D.new()
		vp.points = PackedVector2Array([s, b])
		vp.width = 1.5 * wide
		vp.z_index = z + 1
		vp.z_as_relative = false
		var vg := Gradient.new()
		vg.colors = PackedColorArray([Color(0.75, 0.74, 0.7, 0.0), Color(0.78, 0.76, 0.72, 0.17), Color(0.8, 0.78, 0.74, 0.1)])
		vg.offsets = PackedFloat32Array([0.0, 0.4, 1.0])
		vp.gradient = vg
		vp.modulate.a = 0.0
		top_layer.add_child(vp)
		var vt := vp.create_tween()
		vt.tween_property(vp, "modulate:a", 1.0, tl)
		vt.tween_property(vp, "modulate:a", 0.0, 0.22)
		vt.tween_callback(vp.queue_free)


## Iskalayan mermi yere çarpar: toprak fışkırması, taş kırıntısı, sert zeminde kıvılcım, sekerek uzaklaşan iz, kurşun deliği.
func ricochet(pos: Vector2, dir: Vector2, z: int, wpos := Vector2.INF, gz := 0.0) -> void:
	var dc := _nightc(Color(0.46, 0.42, 0.36))
	_sound("impact_dirt", pos, -17.0, 0.1, 40)
	# toprak fışkırması: dar, yukarı ve mermi yönüne eğik
	_particles(pos, z + 1, 9, 0.55, chip_tex, _grad([dc, Color(dc.r * 0.6, dc.g * 0.6, dc.b * 0.6, 0)]),
		Vector2(80, 220), Vector2(dir.x * 0.5, -1).normalized(), 18, Vector2(0, 700), Vector2(0.2, 0.45))
	_particles(pos, z + 1, 3, 0.9, soft_tex, _grad([Color(dc.r, dc.g, dc.b, 0), Color(dc.r, dc.g, dc.b, 0.5), Color(dc.r, dc.g, dc.b, 0)], [0.0, 0.1, 1.0]),
		Vector2(10, 40), Vector2(dir.x * 0.3, -1).normalized(), 30, Vector2(0, -10), Vector2(0.2, 0.45), false, 25.0)
	if randf() < 0.55:
		# sekme: kıvılcım ve kısa, yükselen ikinci iz
		_particles(pos, z + 2, 6, 0.25, streak_tex, _grad([Color(1, 0.95, 0.7), Color(1, 0.5, 0.15, 0)]),
			Vector2(160, 380), Vector2(dir.x, -0.5).normalized(), 30, Vector2(0, 500), Vector2(0.12, 0.25), true)
		var rd := Vector2(dir.x * randf_range(0.7, 1.0), -randf_range(0.25, 0.6)).normalized()
		rd = rd.rotated(randf_range(-0.35, 0.35))
		tracer(pos, pos + rd * randf_range(60, 140), z, Color(1.0, 0.8, 0.45, 0.7), 0.8)
		if randf() < 0.45:
			_sound("ricochet", pos, -15.0, 0.12, 90)
	var fl := _sprite(glow_tex, pos, z + 2, true, Color(1.0, 0.75, 0.45, 0.5), Vector2(0.18, 0.18))
	_fade_free(fl, 0.06)
	if wpos != Vector2.INF:
		var s := Sprite2D.new()
		s.texture = hole_tex
		s.position = iso.screen(wpos, gz)
		s.scale = Vector2(0.55, 0.34) * randf_range(0.8, 1.2)
		s.material = decal_mat
		decal_layer.add_child(s)
		decals.append(s)
		if decals.size() > MAX_DECALS:
			var old: Sprite2D = decals.pop_front()
			if is_instance_valid(old):
				old.queue_free()


## Kafadan vuruş: kan bulutu, kafatası ve beyin parçaları, arkaya yön verilmiş sıçrama izi.
func headshot(pos: Vector2, dir: Vector2, z: int, wpos := Vector2.INF, gz := 0.0, wdir := Vector2.ZERO) -> void:
	var c1 := _nightc(Color(0.6, 0.04, 0.03))
	var c2 := _nightc(Color(0.35, 0.02, 0.02))
	# kan bulutu (pembe-kırmızı sis)
	_particles(pos, z + 3, 10, 0.7, soft_tex, _grad([Color(c1.r, c1.g, c1.b, 0.75), Color(c2.r, c2.g, c2.b, 0.35), Color(c2.r, c2.g, c2.b, 0)], [0.0, 0.3, 1.0]),
		Vector2(30, 120), dir, 55, Vector2(0, 40), Vector2(0.2, 0.5), false, 60.0)
	# kalın damlalar
	_particles(pos, z + 3, 22, 0.6, chip_tex, _grad([c1, Color(c2.r, c2.g, c2.b, 0)], [0.0, 1.0]),
		Vector2(120, 380), dir, 40, Vector2(0, 760), Vector2(0.3, 0.75))
	# kafatası parçaları ve beyin topakları
	_particles(pos, z + 3, 7, 0.75, bone_tex, _grad([_nightc(Color(0.95, 0.9, 0.8)), _nightc(Color(0.7, 0.6, 0.5))]),
		Vector2(100, 300), Vector2(dir.x, -0.8).normalized(), 50, Vector2(0, 820), Vector2(0.35, 0.7))
	_particles(pos, z + 3, 6, 0.75, chip_tex, _grad([_nightc(Color(0.55, 0.25, 0.25)), _nightc(Color(0.4, 0.12, 0.1))]),
		Vector2(80, 260), Vector2(dir.x, -0.7).normalized(), 45, Vector2(0, 820), Vector2(0.5, 0.9))
	var fl := _sprite(soft_tex, pos, z + 4, false, Color(c1.r, c1.g, c1.b, 0.85), Vector2(0.35, 0.35))
	_fade_free(fl, 0.35, Vector2(0.6, 0.6))
	if wpos != Vector2.INF:
		# yerde mermi yönünde uzanan sıçrama izi
		var s := Sprite2D.new()
		s.texture = spray_tex
		var sd: Vector2 = iso.screen(wpos + wdir * 30.0, gz) - iso.screen(wpos, gz)
		s.position = iso.screen(wpos, gz)
		s.offset = Vector2(48 - 6, 0)
		s.rotation = sd.angle()
		s.scale = Vector2(0.75, 0.55)
		s.material = decal_mat
		decal_layer.add_child(s)
		decals.append(s)
		s.modulate.a = 0.0
		s.create_tween().tween_property(s, "modulate:a", 1.0, 0.25).set_delay(0.12)
		decal(wpos + wdir * 14.0, gz, 0.3, 0.5)


## Kopan uzuv: dönerek uçar, yere düşer, seker, kan izi bırakıp yerde kalır (gece sonunda temizlenir).
func gib(pos: Vector2, dir: Vector2, z: int, kind: String, skin: Color, cloth: Color, wpos: Vector2, gz: float) -> void:
	var tex := gib_tex(kind, skin, cloth)
	var s := Sprite2D.new()
	s.texture = tex
	s.position = pos
	s.z_index = z + 3
	s.z_as_relative = false
	s.scale = Vector2(0.75, 0.75)
	s.modulate = _nightc(Color(1, 1, 1))
	top_layer.add_child(s)
	var land: Vector2 = iso.screen(wpos, gz)
	var hgt := randf_range(40, 90)
	var ft := randf_range(0.45, 0.65)
	var spin := randf_range(10, 22) * (1.0 if randf() < 0.5 else -1.0)
	var r0 := randf() * TAU
	var tw := s.create_tween()
	var fly := func(tt: float) -> void:
		if is_instance_valid(s):
			s.position = pos.lerp(land, tt) + Vector2(0, -hgt * 4.0 * tt * (1.0 - tt))
			s.rotation = r0 + spin * tt * ft
	tw.tween_method(fly, 0.0, 1.0, ft)
	var p1 := land + Vector2(dir.x * randf_range(6, 14), randf_range(-2, 3))
	var hop := func(tt: float) -> void:
		if is_instance_valid(s):
			s.position = land.lerp(p1, tt) + Vector2(0, -8.0 * 4.0 * tt * (1.0 - tt))
			s.rotation += spin * 0.01
	tw.tween_method(hop, 0.0, 1.0, 0.16)
	# kan damlası izi uçuş boyunca
	_particles(pos, z + 2, 6, 0.5, chip_tex, _grad([_nightc(Color(0.5, 0.03, 0.02)), Color(0.3, 0.0, 0.0, 0)]),
		Vector2(40, 140), Vector2(dir.x, -0.6).normalized(), 40, Vector2(0, 700), Vector2(0.25, 0.5))
	var rest := func() -> void:
		if not is_instance_valid(s):
			return
		# yerde kalan parça: çıkartma katmanına taşı (karakterlerin altında)
		decal(wpos + Vector2(randf_range(-6, 6), randf_range(-4, 4)), gz, randf_range(0.2, 0.32), 0.6)
		var rot := s.rotation
		var gp := s.position
		s.get_parent().remove_child(s)
		s.material = decal_mat
		s.position = gp
		s.rotation = rot
		s.scale = Vector2(0.75, 0.6)
		s.z_index = 0
		s.z_as_relative = true
		decal_layer.add_child(s)
		decals.append(s)
	tw.tween_callback(rest)
	tw.tween_callback(func(): _sound("splat", land, -16.0, 0.1, 60))


## Şişko patlaması: sarı-yeşil safra bulutu, et ve kan yağmuru, geniş ıslak leke.
func gore_burst(pos: Vector2, z: int, wpos: Vector2, gz: float) -> void:
	var bile := _nightc(Color(0.55, 0.55, 0.2))
	var c1 := _nightc(Color(0.5, 0.05, 0.03))
	_particles(pos, z + 3, 16, 1.1, soft_tex, _grad([Color(bile.r, bile.g, bile.b, 0.7), Color(bile.r * 0.7, bile.g * 0.7, bile.b * 0.5, 0.35), Color(bile.r * 0.5, bile.g * 0.5, bile.b * 0.4, 0)], [0.0, 0.35, 1.0]),
		Vector2(40, 170), Vector2(0, -1), 180, Vector2(0, 30), Vector2(0.4, 0.9), false, 70.0)
	_particles(pos, z + 3, 40, 0.8, chip_tex, _grad([c1, Color(c1.r * 0.6, 0.01, 0.01, 0)]),
		Vector2(150, 460), Vector2(0, -1), 160, Vector2(0, 800), Vector2(0.35, 0.8))
	_particles(pos, z + 3, 24, 0.8, chip_tex, _grad([bile, Color(bile.r * 0.6, bile.g * 0.6, bile.b * 0.4, 0)]),
		Vector2(120, 380), Vector2(0, -1), 170, Vector2(0, 760), Vector2(0.3, 0.7))
	var fl := _sprite(soft_tex, pos, z + 4, false, Color(bile.r, bile.g, bile.b, 0.8), Vector2(0.6, 0.6))
	_fade_free(fl, 0.5, Vector2(1.2, 1.2))
	decal(wpos, gz, 0.75, 1.2, Color(0.75, 0.8, 0.45, 1))
	for i in 6:
		decal(wpos + Vector2(randf_range(-60, 60), randf_range(-40, 40)), gz, randf_range(0.15, 0.3), 0.6)
	for i in 3:
		gib(pos, Vector2(randf_range(-1, 1), -0.6).normalized(), z, "arm" if i == 0 else "leg", _nightc(Color(0.55, 0.56, 0.42)), _nightc(Color(0.5, 0.48, 0.4)),
			wpos + Vector2(randf_range(-70, 70), randf_range(-45, 45)), gz)


# ------------------------------------------------------------------ kan ve isabet
func blood_hit(pos: Vector2, dir: Vector2, z: int, amount := 1.0, ground_pos := Vector2.INF, ground_z := 0.0) -> void:
	var c1 := _nightc(Color(0.55, 0.03, 0.02))
	_particles(pos, z + 1, int(10 * amount), 0.45, chip_tex, _grad([c1, Color(c1.r * 0.6, 0.01, 0.01, 0)]),
		Vector2(70, 220), dir, 35, Vector2(0, 700), Vector2(0.25, 0.6))
	_particles(pos, z + 1, int(4 * amount), 0.3, soft_tex, _grad([Color(c1.r, 0.02, 0.02, 0.55), Color(0.3, 0.0, 0.0, 0)]),
		Vector2(20, 60), dir, 50, Vector2.ZERO, Vector2(0.12, 0.25))
	if ground_pos != Vector2.INF and randf() < 0.55 * amount:
		decal(ground_pos + Vector2(randf_range(-10, 10), randf_range(-6, 6)), ground_z, randf_range(0.18, 0.4))


func decal(wpos: Vector2, z: float, size: float, grow := 0.0, col := Color(1, 1, 1, 1)) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = splat_texs[randi() % splat_texs.size()]
	s.position = iso.screen(wpos, z)
	s.scale = Vector2(size, size * 0.62)
	s.rotation = randf_range(-0.3, 0.3)
	s.modulate = col
	s.material = decal_mat
	decal_layer.add_child(s)
	decals.append(s)
	if decals.size() > MAX_DECALS:
		var old: Sprite2D = decals.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	if grow > 0.0:
		var target := s.scale * (1.0 + grow)
		s.scale *= 0.3
		s.create_tween().tween_property(s, "scale", target, 2.2).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	return s


func clear_decals() -> void:
	for d in decals:
		if is_instance_valid(d):
			d.queue_free()
	decals.clear()
	for c in casings:
		if is_instance_valid(c):
			c.queue_free()
	casings.clear()


func dust(pos: Vector2, z: int, col: Color, amount := 1.0, size := 1.0) -> void:
	var c := _nightc(col)
	_particles(pos, z + 1, int(6 * amount), 1.1, soft_tex, _grad([Color(c.r, c.g, c.b, 0.0), Color(c.r, c.g, c.b, 0.55), Color(c.r, c.g, c.b, 0)], [0.0, 0.15, 1.0]),
		Vector2(15, 55) * size, Vector2(0, -1), 80, Vector2(0, -12), Vector2(0.35, 0.8) * size, false, 30.0)


func debris(pos: Vector2, z: int, kind: String, amount := 1.0) -> void:
	var cols := {
		"wood": [Color(0.55, 0.4, 0.24), Color(0.35, 0.24, 0.13)],
		"sand": [Color(0.62, 0.53, 0.36), Color(0.45, 0.38, 0.25)],
		"rubber": [Color(0.08, 0.08, 0.08), Color(0.03, 0.03, 0.03)],
		"concrete": [Color(0.62, 0.61, 0.58), Color(0.42, 0.41, 0.39)],
		"metal": [Color(0.5, 0.52, 0.5), Color(0.3, 0.2, 0.12)],
		"flesh": [Color(0.45, 0.05, 0.03), Color(0.25, 0.02, 0.02)],
	}
	var c: Array = cols.get(kind, cols["wood"])
	var c0 := _nightc(c[0])
	var c1 := _nightc(c[1])
	var sc := Vector2(0.35, 0.9) if kind != "sand" else Vector2(0.25, 0.55)
	_particles(pos, z + 1, int(9 * amount), 0.8, chip_tex, _grad([c0, c1, Color(c1.r, c1.g, c1.b, 0)], [0.0, 0.8, 1.0]),
		Vector2(90, 260), Vector2(0.4, -1).normalized(), 70, Vector2(0, 820), sc)
	if kind == "metal":
		sparks(pos, z, amount)


func sparks(pos: Vector2, z: int, amount := 1.0) -> void:
	_particles(pos, z + 2, int(8 * amount), 0.35, streak_tex, _grad([Color(1, 0.9, 0.5), Color(1, 0.5, 0.1, 0)]),
		Vector2(120, 340), Vector2(0, -1), 85, Vector2(0, 600), Vector2(0.15, 0.3), true)


# ------------------------------------------------------------------ patlama ve ateş
## Gaz simülasyonundan gelen kareler + ışık + savrulan közler (scripts/boom.gd). Bombaatar patlamasında ekran sarsılmaz.
func explosion(wpos: Vector2, z: float, radius_px: float, heavy := true) -> void:
	var size := clampf(radius_px / (2.8 * float(iso.px_per_m)), 0.5, 1.7)
	boom.blast(wpos, z, size, heavy)
	debris(iso.screen(wpos, z), int(iso.sort_z(wpos, z)) + 40, "concrete", 1.4 if heavy else 0.8)


## Sürekli yanan ateş (varil, yanmış araba, kamp ateşi): alev dilleri, köz, duman ve titreyen ışık.
func fire(pos: Vector2, z: int, size := 1.0, smoke := true, parent: Node = null) -> Node2D:
	var root := Node2D.new()
	root.position = pos
	(parent if parent else top_layer).add_child(root)
	# simülasyondan gelen alev; kareler yüklenemezse parçacıkla
	var fl: Sprite2D = boom.loop("fire1", Vector2(0, 2), z + 2, 0.95 * size, root, randf_range(0.9, 1.15)) if boom else null
	if fl:
		fl.material.set_shader_parameter("dense", 0.45)
	else:
		_fire_particles(root, z, size)
	var em := CPUParticles2D.new()
	em.z_index = z + 3
	em.z_as_relative = false
	em.amount = int(6 * size) + 2
	em.lifetime = 1.4
	em.texture = chip_tex
	em.direction = Vector2(0, -1)
	em.spread = 25
	em.initial_velocity_min = 30
	em.initial_velocity_max = 80 * size
	em.gravity = Vector2(10, -20)
	em.scale_amount_min = 0.15
	em.scale_amount_max = 0.3
	em.color_ramp = _grad([Color(1, 0.8, 0.4, 1), Color(1, 0.4, 0.1, 0)])
	em.material = add_mat
	root.add_child(em)
	if smoke and (boom == null or boom.loop("smoke1", Vector2(0, -12 * size), z + 1, 0.75 * sqrt(size), root, randf_range(0.85, 1.05), 0.8) == null):
		var sm := CPUParticles2D.new()
		sm.z_index = z + 1
		sm.z_as_relative = false
		sm.amount = int((8 * size + 4) * q) + 1
		sm.lifetime = 3.0
		sm.texture = soft_tex
		sm.position = Vector2(0, -14 * size)
		sm.direction = Vector2(0.15, -1)
		sm.spread = 10
		sm.initial_velocity_min = 18
		sm.initial_velocity_max = 30
		sm.gravity = Vector2(6, -6)
		sm.scale_amount_min = 0.4 * size
		sm.scale_amount_max = 0.8 * size
		var ss := Curve.new()
		ss.add_point(Vector2(0, 0.4)); ss.add_point(Vector2(1, 1.8))
		sm.scale_amount_curve = ss
		sm.color_ramp = _grad([Color(0.15, 0.13, 0.12, 0), Color(0.14, 0.13, 0.13, 0.45), Color(0.1, 0.1, 0.1, 0)], [0.0, 0.15, 1.0])
		root.add_child(sm)
	var gl := Sprite2D.new()
	gl.texture = glow_tex
	gl.z_index = -4090
	gl.z_as_relative = false
	gl.position = Vector2(0, 6)
	gl.material = add_mat
	gl.modulate = Color(1, 0.5, 0.18, 0.35)
	gl.scale = Vector2(3.0, 1.6) * size
	gl.set_meta("flicker", 0.35)
	root.add_child(gl)
	root.set_meta("glow", gl)
	return root


## Alev makinesinin püskürttüğü alev: atıcı başına tek sprite, ateş kesilince söner.
var _jets := {}


func flame_jet(who, from: Vector2, dir: Vector2, z: int) -> void:
	var j: Dictionary = _jets.get(who, {})
	if j.is_empty() or not is_instance_valid(j["spr"]):
		var s: Sprite2D = boom.loop("jet1", from, z, 1.0, top_layer, 1.0)
		if s == null:
			_particles(from, z, 14, 0.5, soft_tex, _grad([Color(1, 0.9, 0.5, 0.9), Color(1, 0.45, 0.1, 0.8), Color(0.3, 0.1, 0.05, 0)], [0.0, 0.4, 1.0]),
				Vector2(420, 620), dir.normalized(), 7, Vector2(0, -60), Vector2(0.3, 0.9), true, 200.0)
			boom.add_light(from + dir * 0.5, 240.0, 0.9, 0.2)
			return
		j = {"spr": s, "k0": s.scale.x}
		s.modulate.a = 0.0
		s.material.set_shader_parameter("dense", 0.85)
		_jets[who] = j
	var sp: Sprite2D = j["spr"]
	var me: Dictionary = boom.books["jet1"]["meta"]
	var full := float(me["span_m"]) * 0.86 * float(iso.px_per_m)
	sp.offset = -Vector2(float(me["x0"]) / float(me["span_m"]) * float(me["px"]), float(me["foot"][1]) - float(me["z0"]) * 0.819 / float(me["span_m"]) * float(me["px"]))
	sp.position = from
	sp.z_index = z
	sp.rotation = dir.angle()
	sp.scale = Vector2(j["k0"] * dir.length() / full, j["k0"] * clampf(dir.length() / full, 0.75, 1.1))
	sp.material.set_shader_parameter("flip", 0.0)
	if j.has("tw") and j["tw"].is_valid():
		j["tw"].kill()
	var tw := sp.create_tween()
	tw.tween_property(sp, "modulate:a", 1.0, 0.06)
	tw.tween_interval(0.16)
	tw.tween_property(sp, "modulate:a", 0.0, 0.2)
	j["tw"] = tw
	boom.add_light(from + dir * 0.6 + Vector2(0, 26), 250.0, 0.42 + 0.14 * randf(), 0.22)


func clear_jets() -> void:
	for k in _jets:
		if is_instance_valid(_jets[k]["spr"]):
			_jets[k]["spr"].queue_free()
	_jets.clear()


func _fire_particles(root: Node2D, z: int, size: float) -> void:
	var fl := CPUParticles2D.new()
	fl.z_index = z + 2
	fl.z_as_relative = false
	fl.amount = int((18 * size + 6) * q) + 2
	fl.lifetime = 0.55
	fl.texture = soft_tex
	fl.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	fl.emission_sphere_radius = 6.0 * size
	fl.direction = Vector2(0, -1)
	fl.spread = 12
	fl.initial_velocity_min = 25 * size
	fl.initial_velocity_max = 60 * size
	fl.gravity = Vector2(0, -50)
	fl.scale_amount_min = 0.25 * size
	fl.scale_amount_max = 0.5 * size
	var sc := Curve.new()
	sc.add_point(Vector2(0, 0.6)); sc.add_point(Vector2(0.3, 1.0)); sc.add_point(Vector2(1, 0.1))
	fl.scale_amount_curve = sc
	fl.color_ramp = _grad([Color(1, 0.95, 0.6, 0.9), Color(1, 0.55, 0.12, 0.85), Color(0.6, 0.12, 0.03, 0)], [0.0, 0.35, 1.0])
	fl.material = add_mat
	root.add_child(fl)


func flicker(root: Node2D, t: float) -> void:
	var gl: Sprite2D = root.get_meta("glow")
	if gl:
		var base: float = gl.get_meta("flicker")
		gl.modulate.a = base * (0.75 + 0.25 * sin(t * 13.0 + root.position.x) * sin(t * 7.3 + root.position.y))


func lamp_glow(pos: Vector2, cold: bool) -> Sprite2D:
	var g := Sprite2D.new()
	g.texture = glow_tex
	g.position = pos
	g.z_index = 3950
	g.z_as_relative = false
	g.material = add_mat
	g.modulate = Color(0.75, 0.85, 1.0, 0.5) if cold else Color(1.0, 0.72, 0.4, 0.55)
	g.scale = Vector2(0.55, 0.55)
	top_layer.add_child(g)
	return g


# ------------------------------------------------------------------ yazı ve sarsıntı
func popup(pos: Vector2, text: String, col: Color, size := 18, rise := 40.0) -> void:
	var l := Label.new()
	l.text = text
	l.position = pos - Vector2(40, 20)
	l.size = Vector2(80, 24)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.z_index = 4000
	l.z_as_relative = false
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.add_theme_constant_override("outline_size", 5)
	top_layer.add_child(l)
	l.pivot_offset = Vector2(40, 12)
	l.scale = Vector2(0.6, 0.6)
	var tw := l.create_tween().set_parallel(true)
	tw.tween_property(l, "scale", Vector2(1, 1), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "position:y", l.position.y - rise, 0.8).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "modulate:a", 0.0, 0.35).set_delay(0.5)
	tw.chain().tween_callback(l.queue_free)


func shake(a: float) -> void:
	shake_amt = maxf(shake_amt, a)


func shake_offset(delta: float) -> Vector2:
	if shake_amt < 0.05:
		shake_amt = 0.0
		return Vector2.ZERO
	var o := Vector2(randf_range(-1, 1), randf_range(-1, 1)) * shake_amt
	shake_amt = lerpf(shake_amt, 0.0, minf(1.0, delta * 9.0))
	return o
