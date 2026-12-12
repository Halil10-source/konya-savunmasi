## Efektler: namlu alevi, iz mermisi, kan, toz, kıymık, kıvılcım, patlama, alev, duman, yazı, kamera sarsıntısı.
## Dokular çalışma anında üretilir; parçacıklar CPUParticles2D (web'de de çalışır).
extends Node2D

const ADD := CanvasItemMaterial.BLEND_MODE_ADD

var iso
var glow_tex: Texture2D
var soft_tex: Texture2D
var chip_tex: Texture2D
var streak_tex: Texture2D
var splat_texs: Array[Texture2D] = []
var decal_layer: Node2D
var top_layer: Node2D
var add_mat: CanvasItemMaterial
var decal_mat: ShaderMaterial
var shake_amt := 0.0
var night := 0.0
var decals: Array = []
var MAX_DECALS := 260
## Mobilde daha az parçacık ve iz (akıcılık için)
var q := 1.0


func _init() -> void:
	if OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios"):
		q = 0.55
		MAX_DECALS = 110
	glow_tex = _radial(64, [Color(1, 1, 1, 1), Color(1, 1, 1, 0.35), Color(1, 1, 1, 0)], [0.0, 0.25, 1.0])
	soft_tex = _soft_blob(64)
	chip_tex = _radial(8, [Color(1, 1, 1, 1), Color(1, 1, 1, 1), Color(1, 1, 1, 0)], [0.0, 0.6, 1.0])
	streak_tex = _streak()
	for i in 5:
		splat_texs.append(_splat(64, i))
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
func muzzle(pos: Vector2, dir: Vector2, z: int, big := false) -> void:
	var a := dir.angle()
	var k := 1.6 if big else 1.0
	var f := _sprite(streak_tex, pos + dir * 10 * k, z + 2, true, Color(1.0, 0.85, 0.5, 1), Vector2(1.1, 1.6) * k, a)
	_fade_free(f, 0.06)
	var g := _sprite(glow_tex, pos, z + 2, true, Color(1.0, 0.7, 0.35, 0.9), Vector2(0.5, 0.5) * k)
	_fade_free(g, 0.07)
	# zemine düşen ışık
	var lg := _sprite(glow_tex, pos + Vector2(0, 26), -4090, true, Color(1.0, 0.6, 0.3, 0.25 + night * 0.35), Vector2(2.2, 1.1) * k)
	_fade_free(lg, 0.08)
	if randf() < 0.5:   # boş kovan
		_particles(pos + Vector2(0, 4), z + 1, 1, 0.45, chip_tex, _grad([Color(0.9, 0.7, 0.3), Color(0.6, 0.45, 0.2, 0)]),
			Vector2(60, 110), Vector2(-dir.x, -1).normalized(), 30, Vector2(0, 520), Vector2(0.25, 0.35))


func tracer(a: Vector2, b: Vector2, z: int, col := Color(1.0, 0.85, 0.5, 0.9)) -> void:
	var l := Line2D.new()
	var d := b - a
	var s := a + d * randf_range(0.1, 0.3)
	l.points = PackedVector2Array([s, s + d * 0.45])
	l.width = 1.6
	l.default_color = col
	l.z_index = z + 3
	l.z_as_relative = false
	l.material = add_mat
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(col.r, col.g, col.b, 0), col])
	l.gradient = g
	top_layer.add_child(l)
	var tw := l.create_tween()
	tw.tween_method(func(t): l.points = PackedVector2Array([s + d * t * 0.6, s + d * minf(1.0, 0.45 + t * 0.55)]), 0.0, 1.0, 0.05)
	tw.tween_callback(l.queue_free)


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
func explosion(wpos: Vector2, z: float, radius_px: float, scorch := true) -> void:
	var p: Vector2 = iso.screen(wpos, z)
	var zz: int = iso.sort_z(wpos, z) + 40
	var fl := _sprite(glow_tex, p + Vector2(0, -10), zz + 5, true, Color(1, 0.85, 0.55, 1), Vector2(1, 1) * radius_px / 18.0)
	_fade_free(fl, 0.25, Vector2(1, 1) * radius_px / 30.0)
	var lg := _sprite(glow_tex, p, -4090, true, Color(1.0, 0.55, 0.25, 0.7), Vector2(2.4, 1.3) * radius_px / 20.0)
	_fade_free(lg, 0.5)
	_particles(p + Vector2(0, -8), zz + 4, 22, 0.55, soft_tex, _grad([Color(1, 0.95, 0.7, 1), Color(1, 0.55, 0.15, 0.9), Color(0.35, 0.12, 0.05, 0)], [0.0, 0.35, 1.0]),
		Vector2(40, 160) * radius_px / 60.0, Vector2(0, -1), 180, Vector2(0, -60), Vector2(0.5, 1.2) * radius_px / 50.0, true, 80.0)
	_particles(p + Vector2(0, -12), zz + 3, 16, 2.4, soft_tex, _grad([Color(0.2, 0.18, 0.16, 0), Color(0.18, 0.16, 0.15, 0.75), Color(0.1, 0.1, 0.1, 0)], [0.0, 0.12, 1.0]),
		Vector2(20, 90) * radius_px / 60.0, Vector2(0, -1), 140, Vector2(0, -35), Vector2(0.8, 1.8) * radius_px / 50.0, false, 25.0)
	debris(p, zz, "concrete", 1.6)
	sparks(p, zz, 2.0)
	# şok halkası
	var ring := Line2D.new()
	ring.points = iso.ground_circle(wpos, 6.0, z, 40)
	ring.width = 3
	ring.default_color = Color(1, 0.9, 0.7, 0.6)
	ring.z_index = -4089
	ring.z_as_relative = false
	ring.material = add_mat
	top_layer.add_child(ring)
	var tw := ring.create_tween()
	tw.tween_method(func(r): ring.points = iso.ground_circle(wpos, r, z, 40), 6.0, radius_px * 1.25, 0.28)
	tw.parallel().tween_property(ring, "modulate:a", 0.0, 0.3)
	tw.tween_callback(ring.queue_free)
	if scorch:
		decal(wpos, z, radius_px / 70.0, 0.0, Color(0.0, 0.0, 0.0, 0.85))
	shake(clampf(radius_px / 12.0, 3.0, 14.0))


## Sürekli yanan ateş (varil, yanmış araba, kamp ateşi): alev dilleri, köz, duman ve titreyen ışık.
func fire(pos: Vector2, z: int, size := 1.0, smoke := true, parent: Node = null) -> Node2D:
	var root := Node2D.new()
	root.position = pos
	(parent if parent else top_layer).add_child(root)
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
	if smoke:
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
