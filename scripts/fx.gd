## Efektler: namlu alevi, iz mermisi, kan, toz, kıymık, kıvılcım, patlama, alev, duman, yazı, kamera sarsıntısı.
## Dokular çalışma anında üretilir; parçacıklar CPUParticles2D (web'de de çalışır).
extends Node2D

const ADD := CanvasItemMaterial.BLEND_MODE_ADD
const BoomScript = preload("res://scripts/boom.gd")

var iso
var glow_tex: Texture2D
var soft_tex: Texture2D
var smoke_tex: Texture2D          # 4x4 kabarık duman öbeği (tools/gen_smoke.py), üstten sol ışıklı
var smoke_mat: CanvasItemMaterial
var clod_mat: ShaderMaterial      # taş, toprak, kıymık: geçtiği yerin ışığını alır
const SMOKE_K := 0.55             # yumuşak lekeyle aynı boyda görünmesi için ölçek çarpanı
var dust_texs: Array = []
var chip_tex: Texture2D
var clod_tex: Texture2D
var streak_tex: Texture2D
var casing_tex: Texture2D
var flash_texs: Array[Texture2D] = []
var hole_tex: Texture2D
var casings: Array = []
var MAX_CASINGS := 60
var decal_layer: Node2D
var roll := Vector2.ZERO      # yol savaşı: kayan yer katmanının konumu (ride.gd)
var wind := Vector2.ZERO      # giden trende duman ve toz geriye savrulur
var top_layer: Node2D
var add_mat: CanvasItemMaterial
var decal_mat: ShaderMaterial
var shake_amt := 0.0
var boom: Node2D
var night := 0.0
var dark := 0.0      # elektrik kesintisi: duman, toz ve kovanlar da kararır
var gore                # gore.gd: kan ve kopan parçalar (front.gd kurar)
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
	smoke_tex = load("res://assets/fx/smoke.png")
	smoke_mat = CanvasItemMaterial.new()
	smoke_mat.particles_animation = true
	smoke_mat.particles_anim_h_frames = 4
	smoke_mat.particles_anim_v_frames = 4
	smoke_mat.particles_anim_loop = false
	soft_tex = load("res://assets/fx/puff.png") if ResourceLoader.exists("res://assets/fx/puff.png") else _soft_blob(64)
	for i in 3:
		dust_texs.append(load("res://assets/fx/dust%d.png" % i) if ResourceLoader.exists("res://assets/fx/dust%d.png" % i) else soft_tex)
	chip_tex = _radial(8, [Color(1, 1, 1, 1), Color(1, 1, 1, 1), Color(1, 1, 1, 0)], [0.0, 0.6, 1.0])
	clod_tex = _clod()
	clod_mat = ShaderMaterial.new()
	clod_mat.shader = load("res://shaders/clod.gdshader")
	streak_tex = _streak()
	casing_tex = _casing()
	for i in 8:      # tools/muzzle_tex.py: sekiz ayrı atış anı, namlu ucu hücrede (52, 80)
		var at := AtlasTexture.new()
		at.atlas = load("res://assets/fx/muzzle.png")
		at.region = Rect2((i % 4) * 224, (i / 4) * 160, 224, 160)
		flash_texs.append(at)
	hole_tex = load("res://assets/fx/pits.png")
	add_mat = CanvasItemMaterial.new()
	add_mat.blend_mode = ADD


var lean := false      # telefon en düşük çözünürlükte de zorlanıyor: taneler seyrekleşir


func set_lean(on: bool) -> void:
	lean = on
	if on:
		q = minf(q, 0.35)
		MAX_CASINGS = 8


## Ayarlar ekranı: 0 az, 1 orta, 2 yüksek.
func set_quality(i: int) -> void:
	q = [0.35, 0.6, 1.0][clampi(i, 0, 2)]
	lean = false
	MAX_DECALS = [70, 120, 260][clampi(i, 0, 2)]
	MAX_CASINGS = [14, 26, 60][clampi(i, 0, 2)]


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
	# pirinç kovan: 28x10 çizilir, küçültülerek gösterilir (silindir gölgesi, dip tırnağı, isli ağız)
	var img := Image.create(28, 10, false, Image.FORMAT_RGBA8)
	for y in 10:
		for x in 28:
			var r := 1.0
			if x < 2:
				r = 0.98
			elif x < 4:
				r = 0.74      # tırnak oluğu
			elif x > 20:
				r = lerpf(0.92, 0.66, clampf((x - 20) / 3.0, 0.0, 1.0))
			var v := (y + 0.5) / 5.0 - 1.0
			var u := v / r
			var a := clampf((r - absf(v)) * 5.0, 0.0, 1.0)
			var n := sqrt(maxf(0.0, 1.0 - u * u))
			var hl := 0.22 + 0.55 * n * clampf(0.75 - u * 0.55, 0.0, 1.0) + 0.75 * pow(maxf(0.0, 1.0 - absf(u + 0.42) * 2.6), 2.0)
			var c := Color(0.72, 0.52, 0.24) * hl
			if x > 24:
				c = c.lerp(Color(0.08, 0.07, 0.06), 0.65)
			c.a = a
			img.set_pixel(x, y, c)
	return ImageTexture.create_from_image(img)


## Uçan bomba dokuları: 40 mm (he), el bombası, molotof. 3 kat büyük çizilir, küçültülmüş gösterilir.
var _shells := {}


const SHELL_K := {"he": 0.25, "grenade": 0.19, "molotov": 0.21}      # doku payından oyun boyuna


func shell_tex(kind: String) -> Texture2D:
	if _shells.has(kind):
		return _shells[kind]
	if kind == "bile":      # irin topağı: düzensiz, yumuşak kenarlı, üstü ıslak parlak
		var bi := Image.create(28, 20, false, Image.FORMAT_RGBA8)
		for y in 20:
			for x in 28:
				var q := Vector2((x + 0.5) / 14.0 - 1.0, (y + 0.5) / 10.0 - 1.0)
				var an := q.angle()
				var edge := 0.72 + 0.12 * sin(an * 3.0 + 0.7) + 0.08 * sin(an * 5.0 + 2.1)
				var al := clampf((edge - q.length()) * 5.0, 0.0, 1.0)
				var lit := clampf(0.75 - q.y * 0.45, 0.35, 1.2)
				var bc := Color(0.3, 0.27, 0.1) * lit
				var hl := clampf(1.0 - q.distance_to(Vector2(0.1, -0.3)) * 4.0, 0.0, 1.0)
				bi.set_pixel(x, y, Color(bc.r + hl * 0.3, bc.g + hl * 0.3, bc.b + hl * 0.22, al))
		_shells[kind] = ImageTexture.create_from_image(bi)
		return _shells[kind]
	if kind == "coal":      # köz: köşeli taş kömürü, çatlakları akkor
		var ki := Image.create(16, 13, false, Image.FORMAT_RGBA8)
		for y in 13:
			for x in 16:
				var kq := Vector2((x + 0.5) / 8.0 - 1.0, (y + 0.5) / 6.5 - 1.0)
				var ka := kq.angle()
				var ke := 0.74 + 0.14 * sin(ka * 2.0 + 0.4) + 0.1 * sin(ka * 5.0 + 1.3)
				var hot := clampf(0.62 - 0.5 * kq.y + 0.22 * sin(x * 0.55 + 0.6) * cos(y * 0.7 - x * 0.2), 0.0, 1.0)      # altı akkor, üstü kararmış
				hot *= 0.55 + 0.45 * smoothstep(0.0, 0.22, absf(kq.y * 0.8 - kq.x * 0.5 + 0.12 * sin(x * 0.9)))      # ortasında koyu çatlak
				var kc := Color(0.16, 0.05, 0.03).lerp(Color(1.0, 0.36, 0.07), hot).lerp(Color(1.0, 0.82, 0.42), clampf(hot * 2.6 - 1.7, 0.0, 1.0))
				ki.set_pixel(x, y, Color(kc.r, kc.g, kc.b, clampf((ke - kq.length()) * 5.0, 0.0, 1.0)))
		_shells[kind] = ImageTexture.create_from_image(ki)
		return _shells[kind]
	if kind == "mortar":      # 82 mm havan bombası: damla gövde, ince kuyruk, kanatçık; hızla geçtiği için ucu bulanık
		var mi := Image.create(30, 9, false, Image.FORMAT_RGBA8)
		for y in 9:
			for x in 30:
				var mu := (x + 0.5) / 30.0
				var mv := absf((y + 0.5) / 9.0 * 2.0 - 1.0)
				var mr := 0.8 if mu < 0.14 else (0.24 if mu < 0.36 else sin(clampf((mu - 0.3) / 0.7, 0.0, 1.0) * PI * 0.94 + 0.1) * 0.95)
				var lit2 := 0.7 + 0.5 * (1.0 - (y + 0.5) / 9.0)
				var mc := (Color(0.5, 0.41, 0.2) if mu > 0.9 else Color(0.2, 0.22, 0.15)) * lit2
				mi.set_pixel(x, y, Color(mc.r, mc.g, mc.b, clampf((mr - mv) * 5.0, 0.0, 1.0)))
		_shells[kind] = ImageTexture.create_from_image(mi)
		return _shells[kind]
	# el bombası, 40 mm mermi, benzin şişesi: dört kat ayrıntılı çizilir (SHELL_K ile küçülür), kenarı yumuşak
	var w: int = {"he": 52, "grenade": 46}.get(kind, 60)
	var h: int = {"he": 22, "grenade": 34}.get(kind, 26)
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in h:
		for x in w:
			var u := (x + 0.5) / w
			var v := (y + 0.5) / h * 2.0 - 1.0
			var rad := 1.0
			var gl := 0.0      # parlak çizgi
			var c := Color(0.20, 0.205, 0.135)
			if kind == "he":
				rad = 0.92 if u < 0.60 else 0.92 * sqrt(maxf(0.0, 1.0 - pow((u - 0.60) / 0.40, 2.0)))
				c = Color(0.33, 0.29, 0.20) if u > 0.80 else (Color(0.42, 0.25, 0.13) if u > 0.10 and u < 0.17 else Color(0.19, 0.21, 0.14))
				gl = 0.35
			elif kind == "grenade":      # yivli döküm gövde, çelik tapa, gövdeye yatan maşa kolu
				if u < 0.76:
					rad = 0.80 * sqrt(maxf(0.0, 1.0 - pow((u - 0.38) / 0.39, 2.0)))
					var vv := v / maxf(rad, 0.05)
					var cut := minf(absf(fposmod(u * 6.6, 1.0) - 0.5), absf(fposmod(asin(clampf(vv, -1.0, 1.0)) * 1.75 + 0.5, 1.0) - 0.5))
					c = c * lerpf(0.42, 1.12, smoothstep(0.02, 0.17, cut))
				else:
					rad = 0.27 if u < 0.93 else 0.17
					c = Color(0.25, 0.24, 0.22)
				if v < -0.52 and v > -0.86 and u > 0.30 and u < 0.94:
					rad = 1.0
					c = Color(0.27, 0.26, 0.23)
				gl = 0.12
			else:      # bira şişesi: yuvarlak dip, omuz, boyun, ağzına tıkılı yanan bez
				if u < 0.52:
					rad = 0.94 * minf(1.0, 0.72 + u * 5.0)
				elif u < 0.68:
					rad = lerpf(0.94, 0.36, smoothstep(0.52, 0.68, u))
				else:
					rad = 0.36 if u < 0.80 else 0.30 + 0.30 * sin((u - 0.80) * 13.0) + 0.10 * sin(u * 61.0 + v * 3.0)      # bezin ucu dağınık
				c = Color(0.095, 0.058, 0.022) if u < 0.80 else Color(0.30, 0.22, 0.14).lerp(Color(1.0, 0.66, 0.24), smoothstep(0.84, 0.94, u + 0.03 * sin(v * 5.0)))      # koyu cam, kararan bez, yanan ucu
				if u > 0.08 and u < 0.44:      # içindeki benzin: camdan sızan sarı
					c = Color(0.145, 0.085, 0.026)
				gl = 0.42 if u < 0.80 else 0.0
			var al := clampf((rad - absf(v)) * h * 0.5 + 0.5, 0.0, 1.0)
			if al <= 0.0:
				continue
			var k := v / maxf(rad, 0.05)
			c = c * (1.32 - 0.62 * (k * 0.5 + 0.5)) + Color(1, 0.96, 0.88) * gl * 0.5 * exp(-pow((k + 0.45) / 0.16, 2.0))
			c.a = al
			img.set_pixel(x, y, c)
	img.generate_mipmaps()
	_shells[kind] = ImageTexture.create_from_image(img)
	return _shells[kind]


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
	# yayıcılar havuzdan gelir: her atışta düğüm ve ekran kartı tamponu açıp kapatmak telefonda takılma yapıyordu
	var n := maxi(1, int(amount * q))
	var key := n * 2 + int(additive)
	var idle: Array = pool.get(key, [])
	var p: CPUParticles2D
	if idle.is_empty():
		p = CPUParticles2D.new()
		p.emitting = false
		p.one_shot = true
		p.explosiveness = 0.95
		p.amount = n
		p.z_as_relative = false
		top_layer.add_child(p)
		p.finished.connect(_park.bind(p, key))
	else:
		p = idle.pop_back()
	p.position = pos
	p.z_index = z
	p.lifetime = life
	p.texture = tex
	var smk: bool = tex == smoke_tex
	p.material = add_mat if additive else (smoke_mat if smk else (clod_mat if tex == clod_tex else null))
	p.angle_min = -35.0 if smk else 0.0
	p.angle_max = 35.0 if smk else 360.0
	p.anim_offset_max = 0.999 if smk else 0.0
	if smk:
		scl *= SMOKE_K
	p.direction = dir
	p.spread = spread
	p.initial_velocity_min = vel.x
	p.initial_velocity_max = vel.y
	p.gravity = grav + wind
	p.scale_amount_min = scl.x
	p.scale_amount_max = scl.y
	p.color_ramp = col
	p.damping_min = damp
	p.damping_max = damp * 1.3
	p.visible = true
	p.restart()
	return p


var pool := {}      # tane sayısı ve karışım -> boşta bekleyen yayıcılar


func _park(p: CPUParticles2D, key: int) -> void:
	p.visible = false
	if not pool.has(key):
		pool[key] = []
	if not pool[key].has(p):
		pool[key].append(p)


## Yaşayan bütün taneleri keser (gece başındaki ön ısıtma perde açılınca görünmesin).
func stop_particles() -> void:
	for c in top_layer.get_children():
		if c is CPUParticles2D and c.one_shot and c.visible:
			c.emitting = false
			_park(c, c.amount * 2 + int(c.material == add_mat))


## Kırık taş ya da toprak parçası: köşeli, bir yüzü aydınlık (nokta yerine). Döndürülerek ve ölçeklenerek kullanılır.
func _clod() -> Texture2D:
	var img := Image.create(16, 16, false, Image.FORMAT_RGBA8)
	var rad := [7.4, 5.2, 7.0, 4.6, 6.6, 5.6, 7.6, 4.4]
	for y in 16:
		for x in 16:
			var q := Vector2(x - 7.5, (y - 7.5) * 1.35)
			var an := fposmod(q.angle(), TAU) / TAU * rad.size()
			var i := int(an) % rad.size()
			var edge := lerpf(rad[i], rad[(i + 1) % rad.size()], an - floorf(an))
			var al := clampf(edge - q.length() + 0.5, 0.0, 1.0)
			var face := 1.15 if q.y < q.x * 0.45 - 0.6 else 0.62
			img.set_pixel(x, y, Color(face, face, face, al).clamp())
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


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
	c = c.lerp(Color(c.r * 0.45, c.g * 0.5, c.b * 0.62, c.a), night * 0.7)
	return c.lerp(Color(c.r * 0.34, c.g * 0.4, c.b * 0.56, c.a), dark * night)


# ------------------------------------------------------------------ silah
## case_from/case_drop: kovanın çıktığı yer ve yerden yüksekliği (px). Verilmezse namlunun yarım metre gerisi.
func muzzle(pos: Vector2, dir: Vector2, z: int, big := false, eject := true, hero := false, case_from := Vector2.INF, case_drop := 0.0) -> void:
	var a := dir.angle()
	var k := 1.2 if big else (0.9 if hero else 0.8)
	# alev: sekiz biçimden biri, her atışta ayna, boy ve açı değişir
	var ft: Texture2D = flash_texs[randi() % flash_texs.size()]
	var fs := 0.30 * k * randf_range(0.82, 1.18)
	var f := _sprite(ft, pos + dir * (60.0 * fs - 1.0), z + 2, true, Color(1.0, 0.95, 0.88, 1), Vector2(fs, fs * randf_range(0.85, 1.15) * (1.0 if randf() < 0.5 else -1.0)), a + randf_range(-0.07, 0.07))
	_fade_free(f, 0.055)
	var g := _sprite(glow_tex, pos, z + 2, true, Color(1.0, 0.66, 0.32, 0.55), Vector2(0.62, 0.62) * k)
	_fade_free(g, 0.07, Vector2(0.3, 0.3))
	# çevreye düşen ışık: kahramanın ve ağır silahların atışı yüzeyleri gerçekten aydınlatır (boom.add_light); ötekilerde silik bir ışık yeter
	if big or hero:
		boom.add_light(pos + dir * 20.0 + Vector2(0, 14), 170.0 * k, 0.8 * night, 0.07)
	else:
		var lg := _sprite(glow_tex, pos + dir * 12.0 + Vector2(0, 20), -4090, true, Color(1.0, 0.6, 0.3, 0.06 + night * 0.16), Vector2(2.8, 1.5) * k)
		_fade_free(lg, 0.07)
	# barut dumanı: namludan ileri çıkıp yavaşça yükselen gri bulut
	var sc := _nightc(Color(0.62, 0.6, 0.57))
	_particles(pos + dir * 6, z + 1, 4 if not big else 7, 1.3, soft_tex, _grad([Color(sc.r, sc.g, sc.b, 0.0), Color(sc.r, sc.g, sc.b, 0.32), Color(sc.r, sc.g, sc.b, 0)], [0.0, 0.1, 1.0]),
		Vector2(20, 60), dir, 22, Vector2(4, -22), Vector2(0.12, 0.3) * k, false, 45.0)
	# kıvılcım taneleri (yanmamış barut)
	_particles(pos + dir * 4, z + 2, 3, 0.18, chip_tex, _grad([Color(1, 0.85, 0.5), Color(1, 0.4, 0.1, 0)]),
		Vector2(150, 320), dir, 12, Vector2.ZERO, Vector2(0.12, 0.22), true)
	if eject:
		casing(case_from if case_from != Vector2.INF else pos - dir * 17 + Vector2(0, 1), dir, z, "casing", case_drop)


## Boş kovan: sağa-yukarı fırlar, dönerek düşer, yerde iki kez seker, bir süre parlayıp söner.
func _sound(n: String, p: Vector2, db: float, pv := 0.1, gap := 28) -> void:
	if snd.is_valid():
		snd.call(n, p, db, pv, gap)


func casing(pos: Vector2, dir: Vector2, z: int, snd_name := "casing", drop_px := 0.0) -> void:
	var side := Vector2(-dir.y, dir.x)
	if side.y > 0.0:
		side = -side
	var c := Sprite2D.new()
	c.texture = casing_tex
	c.position = pos
	c.z_index = z + 1
	c.z_as_relative = false
	c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	c.scale = Vector2(0.115, 0.115) * (1.5 if snd_name == "shell" else 1.0)
	c.modulate = _nightc(Color(1.15, 1.1, 1.05))
	top_layer.add_child(c)
	casings.append(c)
	if casings.size() > MAX_CASINGS:
		var old = casings.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	var v0 := (side.rotated(randf_range(-0.5, 0.5)) * randf_range(35, 95) + Vector2(-dir.x * randf_range(5, 45), -randf_range(60, 110)))
	var drop := (drop_px if drop_px > 0.0 else 22.0) + randf_range(-7, 9)
	var t1 := randf_range(0.32, 0.46)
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


## Çözünürlük düşünce ince çizgi piksel aralarına düşüp boncuk boncuk görünmesin: en az bir pikselden biraz kalın,
## kalınlaştığı oranda soluk. px: dünya görüntüsünde bir pikselin tuvaldeki boyu.
var px := 1.0


func thin(w: float) -> Vector2:
	var k := maxf(w, 1.3 * px)
	return Vector2(k, w / k)


var prof_tex: Texture2D


## Çizgilere yumuşak kenar: enine profil dokusu (kenarda saydam). Çizgi basamaklı görünmez.
func soft_line(l: Line2D) -> void:
	if prof_tex == null:
		var g := Gradient.new()
		g.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0.55), Color(1, 1, 1, 1), Color(1, 1, 1, 0.55), Color(1, 1, 1, 0)])
		g.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.75, 1.0])
		var t := GradientTexture2D.new()
		t.width = 4
		t.height = 32
		t.fill_from = Vector2(0, 0)
		t.fill_to = Vector2(0, 1)
		t.gradient = g
		prof_tex = t
	l.texture = prof_tex
	l.texture_mode = Line2D.LINE_TEXTURE_STRETCH
	l.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	l.width *= 1.9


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
	var tk := thin(1.25 * wide)
	l.width = tk.x
	l.modulate.a = sqrt(tk.y)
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
	soft_line(l)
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
	soft_line(gl)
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
		vp.width = thin(1.5 * wide).x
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
	var dc := Color(0.46, 0.42, 0.36)
	_sound("impact_dirt", pos, -17.0, 0.1, 40)
	# toprak fışkırması: dar, yukarı ve mermi yönüne eğik
	_particles(pos, z + 1, 9, 0.55, clod_tex, _grad([dc, Color(dc.r * 0.6, dc.g * 0.6, dc.b * 0.6, 0)]),
		Vector2(80, 220), Vector2(dir.x * 0.5, -1).normalized(), 18, Vector2(0, 700), Vector2(0.11, 0.24))
	var dm := _nightc(dc)
	_particles(pos, z + 1, 3, 0.9, soft_tex, _grad([Color(dm.r, dm.g, dm.b, 0), Color(dm.r, dm.g, dm.b, 0.5), Color(dm.r, dm.g, dm.b, 0)], [0.0, 0.1, 1.0]),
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
	if wpos != Vector2.INF and gz <= gore.flat_max:
		var s := Sprite2D.new()
		s.texture = hole_tex
		s.region_enabled = true
		s.region_rect = Rect2(72 * (randi() % 8), 0, 72, 72)
		s.flip_h = randf() < 0.5
		s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		s.position = iso.screen(wpos, gz) - roll
		s.scale = Vector2(1.0, iso.se) * float(iso.px_per_m) / 200.0 * randf_range(0.8, 1.25)
		s.material = decal_mat
		decal_layer.add_child(s)
		decals.append(s)
		if decals.size() > MAX_DECALS:
			var old: Sprite2D = decals.pop_front()
			if is_instance_valid(old):
				old.queue_free()


## Kafadan vuruş: kan bulutu, kafatası ve beyin parçaları, arkaya yön verilmiş sıçrama izi.
func headshot(pos: Vector2, dir: Vector2, z: int, wpos := Vector2.INF, gz := 0.0, wdir := Vector2.ZERO) -> void:
	var gp: Vector2 = wpos if wpos != Vector2.INF else iso.ground(pos + Vector2(0, 52), gz)
	gore.headshot(gp, gz, clampf((iso.screen(gp, gz).y - pos.y) / iso.ce, 8.0, 140.0), _wdir(dir, wdir))


## Kopan uzuv: dönerek uçar, yere düşer, seker, kan izi bırakıp yerde kalır (gece sonunda temizlenir).
func gib(pos: Vector2, dir: Vector2, _z: int, kind: String, _skin: Color, _cloth: Color, wpos: Vector2, gz: float) -> void:
	var d := _wdir(dir, Vector2.ZERO)
	gore.gib("walker_" + ("arm" if kind == "arm" else "leg"), wpos - d * 30.0, gz, 40.0, d * 130.0, 150.0)


## Şişko patlaması: sarı-yeşil safra bulutu, et ve kan yağmuru, geniş ıslak leke.
func gore_burst(pos: Vector2, z: int, wpos: Vector2, gz: float) -> void:
	var bile := _nightc(Color(0.42, 0.4, 0.16))
	_particles(pos, z + 3, 16, 1.1, soft_tex, _grad([Color(bile.r, bile.g, bile.b, 0.6), Color(bile.r * 0.7, bile.g * 0.7, bile.b * 0.5, 0.3), Color(bile.r * 0.5, bile.g * 0.5, bile.b * 0.4, 0)], [0.0, 0.35, 1.0]),
		Vector2(40, 170), Vector2(0, -1), 180, Vector2(0, 30), Vector2(0.4, 0.9), false, 70.0)
	gore.spray(wpos, gz, 40.0, Vector2.ZERO, 26, 260.0, 230.0, 1.0, 11.0, 6)


# ------------------------------------------------------------------ kan ve isabet
## Ekran yönünü yer yönüne çevirir (yukarı bileşen atılır).
func _wdir(dir: Vector2, wdir: Vector2) -> Vector2:
	if wdir != Vector2.ZERO:
		return wdir.normalized()
	var d: Vector2 = iso.ground(Vector2(dir.x, dir.y * 0.4)) - iso.ground(Vector2.ZERO)
	return d.normalized() if d.length() > 0.01 else Vector2(1, 0)


func blood_hit(pos: Vector2, dir: Vector2, _z: int, amount := 1.0, ground_pos := Vector2.INF, ground_z := 0.0) -> void:
	# ekran noktasından yer noktası: verilmediyse ortalama göğüs yüksekliği varsayılır
	var d := _wdir(dir, Vector2.ZERO)
	var h := 42.0
	var gp: Vector2 = iso.ground(pos + Vector2(0, h * iso.ce), ground_z)
	if ground_pos != Vector2.INF:
		gp = ground_pos - d * 14.0
		h = clampf((iso.screen(gp, ground_z).y - pos.y) / iso.ce, 6.0, 120.0)
	gore.hit(gp, ground_z, h, d, amount)


## Kan gölü (grow > 0) ya da yere yapışan sprite (is, yanık; dokusunu çağıran değiştirebilir).
func decal(wpos: Vector2, z: float, size: float, grow := 0.0, col := Color(1, 1, 1, 1)) -> Sprite2D:
	if grow > 0.0:
		gore.stain("pool", wpos, z, size * 90.0, INF, 6.0)
		return null
	var s := Sprite2D.new()
	s.texture = soft_tex
	s.position = iso.screen(wpos, z) - roll
	s.scale = Vector2(size, size * 0.62)
	s.modulate = col
	s.material = decal_mat
	decal_layer.add_child(s)
	decals.append(s)
	if decals.size() > MAX_DECALS:
		var old: Sprite2D = decals.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	return s


# ------------------------------------------------------------------ kalıcı izler
## Büyük patlamanın çukuru ("c") ve yanan benzinin isi ("b") sonraki gecelere de kalır; her gece biraz silinir,
## dört gece sonra kaybolur. Kan ve küçük izlerden ayrı tutulur, sayıları sınırlıdır (yol okunur kalsın).
const SCAR_MAX := {"c": 16, "b": 10}
const SCAR_AGE := [1.0, 0.9, 0.76, 0.58, 0.36]
var scars: Array = []           # {p, z, k, i, s, flip, n, spr}
var scar_ok := Callable()       # front: burada iz kalabilir mi? (yol; siper dibi ve enkaz altı değil)
var scar_night := 0
var crater_tex: Texture2D
var crater_meta := {}


func scar(k: String, wpos: Vector2, z: float, size: float) -> void:
	if not scar_ok.is_valid() or not scar_ok.call(wpos):
		return
	for o in scars:      # üst üste düşen bombalar tek çukuru büyütür
		if o["k"] == k and o["n"] == scar_night and o["p"].distance_to(wpos) < 34.0 * maxf(size, float(o["s"])):
			if size * 1.06 > float(o["s"]) and float(o["s"]) < 1.1:
				o["s"] = minf(1.1, maxf(size, float(o["s"])) * 1.06)
				_scar_place(o)
			return
	_scar_add({"p": wpos, "z": z, "k": k, "i": randi() % 12, "s": size, "flip": randf() < 0.5, "n": scar_night})
	var same := scars.filter(func(o): return o["k"] == k)
	if same.size() > int(SCAR_MAX[k]):
		_scar_drop(same[0])


func _scar_add(o: Dictionary) -> void:
	var s := Sprite2D.new()
	if o["k"] == "c":
		if crater_tex == null:
			return
		s.texture = crater_tex
		s.region_enabled = true
		var w: float = crater_meta["w"]
		s.region_rect = Rect2(w * (int(o["i"]) % int(crater_meta["n"])), 0, w, crater_meta["h"])
	else:
		if boom.scorch.is_empty():
			return
		s.texture = boom.scorch[int(o["i"]) % boom.scorch.size()]
	s.material = decal_mat
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	decal_layer.add_child(s)
	decal_layer.move_child(s, 0)      # kanın ve cesetlerin altında
	o["spr"] = s
	_scar_place(o)
	scars.append(o)


func _scar_place(o: Dictionary) -> void:
	var s: Sprite2D = o["spr"]
	s.position = iso.screen(o["p"], o["z"])
	var k: float = float(o["s"])
	if o["k"] == "c":
		k /= float(crater_meta["scale"])
		s.scale = Vector2(-k if o["flip"] else k, k)
	else:
		k *= 3.6 * float(iso.px_per_m) / float(s.texture.get_width())
		s.scale = Vector2(-k if o["flip"] else k, k * 0.6)
	s.modulate.a = SCAR_AGE[clampi(scar_night - int(o["n"]), 0, SCAR_AGE.size() - 1)]


func _scar_drop(o: Dictionary) -> void:
	if is_instance_valid(o["spr"]):
		o["spr"].queue_free()
	scars.erase(o)


func clear_scars() -> void:
	for o in scars:
		if is_instance_valid(o["spr"]):
			o["spr"].queue_free()
	scars.clear()


## Kayda yazılan hâli: [tür, x, y, z, boy, şekil, ayna, gece]
func scars_out() -> Array:
	return scars.map(func(o): return [o["k"], snappedf(o["p"].x, 0.1), snappedf(o["p"].y, 0.1), snappedf(o["z"], 0.1), snappedf(o["s"], 0.01), o["i"], o["flip"], o["n"]])


func scars_in(list: Array, night_: int) -> void:
	clear_scars()
	scar_night = night_
	if crater_tex == null and ResourceLoader.exists("res://assets/fx/crater.png"):
		crater_tex = load("res://assets/fx/crater.png")
		crater_meta = JSON.parse_string(FileAccess.get_file_as_string("res://assets/fx/crater.json"))
	for e in list:
		if e is Array and e.size() >= 8 and night_ - int(e[7]) < SCAR_AGE.size() and night_ >= int(e[7]):
			_scar_add({"k": String(e[0]), "p": Vector2(e[1], e[2]), "z": float(e[3]), "s": float(e[4]), "i": int(e[5]), "flip": bool(e[6]), "n": int(e[7])})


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
	# iki ayrı bulut dokusu: önce hızlı çıkan küçük topaklar, ardından yavaş açılıp yatışan geniş bulut
	var k := randi() % dust_texs.size()
	_particles(pos, z + 1, ceili(3.0 * amount), 0.75, dust_texs[k], _grad([Color(c.r, c.g, c.b, 0.0), Color(c.r, c.g, c.b, 0.8), Color(c.r, c.g, c.b, 0)], [0.0, 0.08, 1.0]),
		Vector2(40, 110) * size, Vector2(0, -1), 70, Vector2(0, 40), Vector2(0.14, 0.3) * size, false, 90.0)
	_particles(pos, z + 1, ceili(3.0 * amount), 1.5, dust_texs[(k + 1) % dust_texs.size()], _grad([Color(c.r, c.g, c.b, 0.0), Color(c.r, c.g, c.b, 0.5), Color(c.r, c.g, c.b, 0.22), Color(c.r, c.g, c.b, 0)], [0.0, 0.14, 0.5, 1.0]),
		Vector2(12, 42) * size, Vector2(0, -1), 85, Vector2(4, -5), Vector2(0.3, 0.62) * size, false, 24.0)


## Asfaltta sürünen sacın kıvılcımı: gidiş yönünün tersine alçaktan uzun, sıcak çizgiler ve kısa bir ışık.
func scrape(pos: Vector2, z: int, back: Vector2) -> void:
	var d := (back.normalized() + Vector2(0, -0.35)).normalized()
	_particles(pos, z, 9, 0.5, streak_tex, _grad([Color(1, 0.93, 0.68), Color(1, 0.55, 0.14), Color(0.8, 0.16, 0.03, 0)], [0.0, 0.45, 1.0]),
		Vector2(120, 460), d, 17, Vector2(0, 520), Vector2(0.14, 0.34), true)
	var g := _sprite(glow_tex, pos, z + 1, true, Color(1.0, 0.62, 0.25, 0.5), Vector2(0.45, 0.3))
	_fade_free(g, 0.09, Vector2(0.2, 0.14))
	if randf() < 0.3:
		boom.add_light(pos, 130.0, 0.5 * night, 0.08)


## Patlayan radyatörün buharı: hızla fışkırır, açılır, dağılır.
func steam(pos: Vector2, z: int, amount := 1.0) -> void:
	var c := _nightc(Color(0.86, 0.88, 0.9))
	_particles(pos, z, 2, 1.25, soft_tex, _grad([Color(c.r, c.g, c.b, 0.0), Color(c.r, c.g, c.b, 0.42 * amount), Color(c.r, c.g, c.b, 0)], [0.0, 0.12, 1.0]),
		Vector2(50, 120) * (0.5 + 0.5 * amount), Vector2(-0.25, -1).normalized(), 24, Vector2(14, -10), Vector2(0.16, 0.62), false, 40.0)


## Sürekli yanan şeyin duman sütunu: dibi alevle kızarır, yükseldikçe kararıp açılır, dağılır. plume_stop ile kesilir.
func plume(pos: Vector2, z: int, size: float, a := 0.55, lit := 1.0) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.position = pos
	p.z_index = z
	p.z_as_relative = false
	p.amount = maxi(7, int(lerpf(12.0, 26.0, clampf(size, 0.0, 1.0)) * lerpf(0.6, 1.0, q)))
	p.lifetime = lerpf(2.4, 4.6, clampf(size, 0.0, 1.0))
	p.lifetime_randomness = 0.25
	p.texture = smoke_tex
	p.material = smoke_mat
	p.anim_offset_max = 0.999
	p.angle_min = -35.0
	p.angle_max = 35.0
	p.angular_velocity_min = -10.0
	p.angular_velocity_max = 10.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(17, 5) * size
	p.direction = Vector2(-0.14, -1)
	p.spread = 8.0
	p.initial_velocity_min = 30.0 * sqrt(size)
	p.initial_velocity_max = 48.0 * sqrt(size)
	p.gravity = Vector2(-7, -2)
	p.scale_amount_min = 0.40 * size
	p.scale_amount_max = 0.62 * size
	var c := Curve.new()
	c.max_value = 3.0
	c.add_point(Vector2(0, 0.42)); c.add_point(Vector2(0.35, 1.2)); c.add_point(Vector2(1, 2.3))
	p.scale_amount_curve = c
	var top := _nightc(Color(0.46, 0.445, 0.43) if lit > 0.0 else Color(0.78, 0.77, 0.76))      # sönen enkaz ıslak ıslak, açık renk tüter
	var low := top.lerp(Color(0.80, 0.36, 0.13), 0.62 * lit)
	var mid := top.lerp(Color(0.56, 0.27, 0.12), 0.34 * lit)
	p.color_ramp = _grad([Color(low, 0.0), Color(low, a * 0.8), Color(mid, a), Color(top, a * 0.5), Color(top, 0.0)], [0.0, 0.10, 0.28, 0.62, 1.0])
	top_layer.add_child(p)
	return p


func plume_stop(p) -> void:
	if p != null and is_instance_valid(p) and p.emitting:
		p.emitting = false
		var tw: Tween = p.create_tween()
		tw.tween_interval(p.lifetime + 0.2)
		tw.tween_callback(p.queue_free)


## Fren izi (diş oluklu lastik) ve asfalt çiziği dokusu: boyuna kesintili, kenarları dağınık.
var _skid_t := {}
func skid_tex(tyre: bool) -> Texture2D:
	if not _skid_t.has(tyre):
		var n := FastNoiseLite.new()
		n.seed = 7
		n.frequency = 0.045
		var im := Image.create(192, 16, true, Image.FORMAT_RGBA8)
		for x in 192:
			var k := clampf(0.72 + 1.1 * (n.get_noise_2d(cos(x / 192.0 * TAU) * 34.0, sin(x / 192.0 * TAU) * 34.0)), 0.0, 1.0)
			for y in 16:
				var v := (y + 0.5) / 16.0
				var edge := smoothstep(0.0, 0.16, v) * smoothstep(1.0, 0.84, v)
				var a := k * edge * (0.72 + 0.5 * n.get_noise_2d(x * 5.0, y * 16.0))
				if tyre:
					a *= 0.45 if absf(v - 0.36) < 0.05 or absf(v - 0.64) < 0.05 else 1.0
				im.set_pixel(x, y, Color(1, 1, 1, clampf(a, 0.0, 1.0)))
		im.generate_mipmaps()
		_skid_t[tyre] = ImageTexture.create_from_image(im)
	return _skid_t[tyre]


## Yere yayılan mazot: girintili çıkıntılı kenar, ortası koyu, kıyısında hafif parıltı.
var _oil: Texture2D
func oil_tex() -> Texture2D:
	if _oil == null:
		var n := FastNoiseLite.new()
		n.seed = 21
		n.frequency = 0.03
		n.fractal_octaves = 3
		var im := Image.create(128, 128, true, Image.FORMAT_RGBA8)
		for x in 128:
			for y in 128:
				var q := Vector2(x - 63.5, y - 63.5) / 63.5
				var r := q.length() + 0.55 * n.get_noise_2d(x, y)
				var a := smoothstep(0.78, 0.68, r)
				var rim := smoothstep(0.5, 0.68, r) * a
				im.set_pixel(x, y, Color(1.0, 1.0, 1.0, a * (1.0 - 0.25 * rim)))
		im.generate_mipmaps()
		_oil = ImageTexture.create_from_image(im)
	return _oil


## Sıcak namludan tüten ince duman.
func wisp(pos: Vector2, z: int, amount := 1.0) -> void:
	var c := _nightc(Color(0.66, 0.65, 0.63))
	_particles(pos, z, 2, 1.5, soft_tex, _grad([Color(c.r, c.g, c.b, 0.0), Color(c.r, c.g, c.b, 0.26 * amount), Color(c.r, c.g, c.b, 0)], [0.0, 0.2, 1.0]),
		Vector2(5, 16), Vector2(0.15, -1).normalized(), 16, Vector2(5, -16), Vector2(0.07, 0.17), false, 40.0)


## Delinen torbadan akan kum: ince, dümdüz aşağı.
func sand(pos: Vector2, z: int) -> void:
	var c := Color(0.68, 0.58, 0.40)
	_particles(pos, z, 5, 0.42, clod_tex, _grad([c, Color(c.r * 0.9, c.g * 0.9, c.b * 0.9, 0.9), Color(c.r, c.g, c.b, 0)], [0.0, 0.8, 1.0]),
		Vector2(6, 30), Vector2(0.4, 0.3).normalized(), 24, Vector2(0, 420), Vector2(0.045, 0.10))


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
	var c0: Color = c[0]
	var c1: Color = c[1]
	var sc := Vector2(0.18, 0.46) if kind != "sand" else Vector2(0.13, 0.28)
	_particles(pos, z + 1, int(9 * amount), 0.8, clod_tex, _grad([c0, c1, Color(c1.r, c1.g, c1.b, 0)], [0.0, 0.8, 1.0]),
		Vector2(90, 260), Vector2(0.4, -1).normalized(), 70, Vector2(0, 820), sc)
	if kind == "metal":
		sparks(pos, z, amount)


func sparks(pos: Vector2, z: int, amount := 1.0) -> void:
	_particles(pos, z + 2, int(8 * amount), 0.35, streak_tex, _grad([Color(1, 0.9, 0.5), Color(1, 0.5, 0.1, 0)]),
		Vector2(120, 340), Vector2(0, -1), 85, Vector2(0, 600), Vector2(0.15, 0.3), true)


# ------------------------------------------------------------------ patlama ve ateş
## Gaz simülasyonundan gelen kareler + ışık + savrulan közler (scripts/boom.gd). Bombaatar patlamasında ekran sarsılmaz.
func explosion(wpos: Vector2, z: float, radius_px: float, heavy := true, fuel := false) -> void:
	var size := clampf(radius_px / (2.8 * float(iso.px_per_m)), 0.5, 1.7)
	boom.blast(wpos, z, size, heavy, fuel)
	debris(iso.screen(wpos, z), int(iso.sort_z(wpos, z)) + 40, "concrete", 0.9 if heavy else 0.5)


## Sürekli yanan ateş. as: "drum" (varil, kamp ateşi, küçük yangın), "wreck" (araç ve oda yangını, isli),
## "pool" (yere saçılmış benzin), "body" (tutuşmuş beden), "crawl" (yerde yanan beden), "corpse" (yanan ölü).
## at: yerdeki nokta ve yükseklik verilirse alev haritadaki nesnelerin arkasında kalır ve çevresini gerçek yönüyle
## aydınlatır. ign: tutuşma anından başlar, alev ortadan kenarlara yayılır.
## parts: [kare kitabı, ekranda x, y (px), boy, dibinin eridiği yükseklik (px), sıra farkı]. Yayılan ateş tek leke değil,
## her biri kendi zamanında yanan ayrı alev dilleridir. Bedende yedinci değer alevin tuttuğu yerdir (bel, göğüs, bacak, boyun).
const FIRES := {
	"drum": {"reach": 62.0, "power": 0.85, "lift": 24.0, "ember": 5, "r": 105.0, "e": 0.55, "parts": [["drum1", 0, 0, 1.0, 0, 0]]},
	"dark": {"reach": 150.0, "power": 2.5, "lift": 34.0, "ember": 0, "r": 185.0, "e": 0.5, "parts": []},      # elektrik kesilince varil ateşinin meydana çıkan ışığı
	"wreck": {"reach": 128.0, "power": 1.8, "lift": 46.0, "ember": 12, "r": 190.0, "e": 0.8, "parts": [["wreck1", 0, 0, 1.0, 0, 0]]},
	"hull": {"reach": 146.0, "power": 3.6, "lift": 34.0, "ember": 8, "r": 165.0, "e": 0.62, "parts": []},      # sacın kenarlarından çıkan diller; yerleri "parts" ile gelir
	"pool": {"reach": 150.0, "power": 2.6, "lift": 30.0, "ember": 12, "r": 200.0, "e": 0.95, "parts": []},      # her seferinde _spill dizer
	"body": {"reach": 58.0, "power": 0.6, "lift": 40.0, "ember": 3, "r": 95.0, "e": 0.5, "parts": [
		["drum1", 1, -20, 0.7, 14, -2, "waist"], ["drum1", -3, -33, 0.52, 12, 1, "chest"], ["drum1", 3, -11, 0.44, 12, 1, "lr"], ["drum1", 1, -46, 0.38, 9, 1, "neck"]]},
	"crawl": {"reach": 52.0, "power": 0.6, "lift": 14.0, "ember": 3, "r": 90.0, "e": 0.5, "parts": [
		["drum1", -13, -5, 0.44, 10, 1, "chest"], ["drum1", 1, -4, 0.56, 11, 1, "waist"], ["drum1", 3, -3, 0.36, 9, -2, "neck"]]},
	"corpse": {"reach": 52.0, "power": 0.6, "lift": 12.0, "ember": 2, "r": 90.0, "e": 0.45, "parts": [
		["drum1", -17, -2, 0.36, 8, 0], ["drum1", -4, 3, 0.55, 10, 0], ["drum1", 10, -3, 0.45, 9, 0], ["drum1", 21, 2, 0.3, 7, 0]]},
}
const FIRELIGHT := preload("res://shaders/firelight.gdshader")
const FIRELIT := preload("res://shaders/firelit.gdshader")
var white_tex: ImageTexture


## Yere saçılan benzinin biçimi: her seferinde başka. Girintili çıkıntılı bir gölcük (loblar, uzama yönü), kızgın bir
## ocak ve ilerisine sıçramış bir iki küçük birikinti. dir: şişenin geliş yönü (tuvalde), sıfırsa rastgele.
func _spill(dir := Vector2.ZERO) -> Array:
	var th: float = randf() * TAU if dir == Vector2.ZERO else Vector2(dir.x, dir.y * 1.7).angle() + randf_range(-0.35, 0.35)
	var ax := Vector2.from_angle(th)
	var st := randf_range(1.0, 1.5)                    # uzama
	var a2 := randf_range(0.10, 0.28)
	var a3 := randf_range(0.08, 0.24)
	var p2 := randf() * TAU
	var p3 := randf() * TAU
	var core := Vector2.from_angle(randf() * TAU) * randf_range(0.0, 0.42)
	var rim := func(a: float) -> float: return 1.0 + a2 * cos(2.0 * a + p2) + a3 * cos(3.0 * a + p3)
	var pts: Array = [core]
	var tries := 0
	while pts.size() < 14 and tries < 160:
		tries += 1
		var a := randf() * TAU
		var q: Vector2 = Vector2.from_angle(a) * sqrt(randf()) * rim.call(a)
		var gap := 0.38 - tries * 0.0016
		if pts.all(func(o): return (o as Vector2).distance_to(q) > gap):
			pts.append(q)
	var out: Array = []
	for i in pts.size():
		var q: Vector2 = pts[i]
		var edge: float = clampf(q.distance_to(core) / 1.25, 0.0, 1.0)
		var w: Vector2 = ax * q.dot(ax) * st + ax.orthogonal() * q.dot(ax.orthogonal()) / sqrt(st)
		var k: float = lerpf(0.26, 0.15, pow(edge, 0.7)) * randf_range(0.8, 1.2)      # en yüksek dil insan göğsünde kalır
		var big: bool = k > 0.2 or randf() < 0.4
		out.append(["wreck1" if big else "drum1", w.x * 47.0, w.y * 25.0, k if big else k * 1.7, 7, 0, "", edge])
	for i in randi() % 3:                              # sıçrayıp ayrı yanan damlalar
		var w: Vector2 = ax.rotated(randf_range(-0.7, 0.7)) * randf_range(1.5, 1.95)
		out.append(["drum1", w.x * 47.0, w.y * 25.0, randf_range(0.22, 0.4), 6, 0, "", 1.0])
	return out


func fire(pos: Vector2, z: int, size := 1.0, parent: Node = null, opt := {}) -> Node2D:
	var root := Node2D.new()
	root.position = pos
	(parent if parent else top_layer).add_child(root)
	var kind := String(opt.get("as", "drum"))
	var d: Dictionary = FIRES[kind]
	var plan: Array = opt["parts"] if opt.has("parts") else (d["parts"] if kind != "pool" else _spill(opt.get("dir", Vector2.ZERO)))
	var many: bool = plan.size() > 1
	var mats: Array = []
	var parts: Array = []
	for e in plan:
		var off := Vector2(e[1], e[2]) * size
		var k: float = float(e[3]) * (pow(size, 0.75) if many else size)
		if many:
			off += Vector2(randf_range(-4, 4), randf_range(-2, 2)) * size
			k *= randf_range(0.86, 1.14)
		var dz: int = int(e[5]) if int(e[5]) != 0 or not many else int(off.y * 0.6)
		var fl: Sprite2D = boom.loop(e[0], off, z + 2 + dz, k, root, randf_range(0.9, 1.08) / sqrt(clampf(k, 0.5, 1.2)))
		var mt: ShaderMaterial = fl.material
		mt.set_shader_parameter("body", (0.42 if many else 0.8) if e[0] == "wreck1" else 0.7)
		mt.set_shader_parameter("spread", 0.95 if many and kind != "body" else 0.0)
		mt.set_shader_parameter("cut", float(opt.get("cut", 0.0)) if not many else float(e[4]) * pow(size, 0.75))
		if kind == "body" or kind == "crawl":
			mt.set_shader_parameter("sway", 0.6)
		mt.set_shader_parameter("base", Vector4(0.0, pos.y + off.y, 0.0, 0.0))
		if opt.has("at") and not opt.get("free", false):
			var at: Vector3 = opt["at"]
			var gp: Vector2 = Vector2(at.x, at.y) if off == Vector2.ZERO else iso.ground(pos + off, at.z)
			mt.set_shader_parameter("base", Vector4(iso.depth(gp, at.z), pos.y + off.y, 0.0, 1.0))
		if opt.has("hide"):       # yalnız örtülme: önündeki saçak, direk ve varil ağzı alevi gizler (üs)
			var hd: Vector3 = opt["hide"]
			mt.set_shader_parameter("base", Vector4(iso.depth(Vector2(hd.x, hd.y), hd.z), pos.y + off.y, 0.0, 1.0))
		if opt.get("ign", false):
			mt.set_shader_parameter("fuel", 0.0)
			var ti := fl.create_tween()
			ti.tween_interval(off.length() / 76.0 * 0.38 + randf() * 0.12)
			ti.tween_method(func(v: float): mt.set_shader_parameter("fuel", v), 0.0, 1.0, 0.34).set_ease(Tween.EASE_OUT)
		var life: float = float(opt.get("dur", 0.0)) - 1.6      # yaktığı sürece görünür
		if e.size() > 7 and float(e[7]) > 0.35 and life > 0.5:      # benzin kenarda incedir: oradaki diller önce söner
			var te := fl.create_tween()
			te.tween_interval(life * lerpf(1.0, 0.74, float(e[7])) * randf_range(0.86, 1.0))
			te.tween_method(func(v: float): mt.set_shader_parameter("fuel", v), 1.0, 0.0, 1.2)
		mats.append(mt)
		parts.append([fl, dz, e[6] if e.size() > 6 else "", off, fl.position])
	root.set_meta("mats", mats)
	root.set_meta("parts", parts)
	root.set_meta("kind", kind)
	root.set_meta("size", size)
	root.set_meta("ph", randf() * 20.0)
	root.set_meta("power", 1.0)
	if opt.has("at"):
		var at: Vector3 = opt["at"]
		if white_tex == null:
			var im := Image.create(4, 4, false, Image.FORMAT_L8)
			im.fill(Color.WHITE)
			white_tex = ImageTexture.create_from_image(im)
		var ls := Sprite2D.new()
		var lm := ShaderMaterial.new()
		var reach: float = float(d["reach"]) * sqrt(size)
		var up: float = float(d["lift"]) * size
		if kind in ["body", "crawl", "corpse"]:
			lm.shader = FIRELIT
			lm.set_shader_parameter("power", 0.0)
		else:
			lm.shader = FIRELIGHT
			lm.set_shader_parameter("src", Vector3(pos.x, (pos.y + at.z * iso.ce) / iso.se + 6.0, at.z + up))
			lm.set_shader_parameter("reach", reach)
			lm.set_shader_parameter("power", 0.0)
			root.set_meta("bake", ls)
		ls.texture = white_tex
		ls.material = lm
		ls.scale = Vector2(reach * 3.9, reach * 2.75) / 4.0
		ls.position = Vector2(0, -up * 0.4)
		ls.z_index = -4095      # haritanın üstünde, lekelerin altında: kan, is ve mazot yolun parlaklığıyla ağarmaz
		ls.z_as_relative = false
		root.add_child(ls)
		root.set_meta("light", lm)
	else:
		var gl := Sprite2D.new()
		gl.texture = glow_tex
		gl.z_index = -4090
		gl.z_as_relative = false
		gl.position = Vector2(0, 6)
		gl.material = add_mat
		gl.modulate = Color(1, 0.5, 0.18, 0.3)
		gl.scale = Vector2(1.9, 1.05) * size * float(d["reach"]) / 62.0
		root.add_child(gl)
		root.set_meta("glow", gl)
	if float(d["ember"]) <= 0.0:
		return root
	# havaya savrulan közler: ince, titrek, soğudukça kızaran noktalar
	var em := CPUParticles2D.new()
	em.z_index = z + 3
	em.z_as_relative = false
	em.amount = maxi(2, int(float(d["ember"]) * size * lerpf(0.6, 1.0, q)))
	em.lifetime = 1.7
	em.lifetime_randomness = 0.5
	em.texture = glow_tex
	em.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	em.emission_rect_extents = Vector2(float(d["reach"]) * 0.22, 5.0) * size
	em.position = Vector2(0, -float(d["lift"]) * 0.7 * size)
	em.direction = Vector2(0.1, -1)
	em.spread = 20
	em.initial_velocity_min = 26.0
	em.initial_velocity_max = 74.0
	em.gravity = Vector2(7, -22)
	em.tangential_accel_min = -34.0
	em.tangential_accel_max = 34.0
	em.scale_amount_min = 0.018
	em.scale_amount_max = 0.034
	em.color_ramp = _grad([Color(1, 0.86, 0.5, 1), Color(1, 0.5, 0.14, 0.95), Color(0.8, 0.16, 0.03, 0)], [0.0, 0.45, 1.0])
	em.material = add_mat
	root.add_child(em)
	return root


## Ateş sönüyor: yakıt biter, diller kısalır, ışık azalır; bitince düğüm silinir.
func fire_out(root: Node2D, dur: float, wait := 0.0) -> void:
	if not is_instance_valid(root) or root.has_meta("out"):
		return
	root.set_meta("out", true)
	var tw := root.create_tween()
	if wait > 0.0:
		tw.tween_interval(wait)
	tw.tween_method(func(v: float):
		for mt in root.get_meta("mats"):
			var own: Variant = mt.get_shader_parameter("fuel")
			if own == null or float(own) > v:
				mt.set_shader_parameter("fuel", v)
		root.set_meta("power", v), 1.0, 0.0, dur)
	tw.tween_callback(root.queue_free)


## Yerinden kıpırdamayan ateşin ışığı bir kez hesaplanır (derinlik, yüz yönü), resmi saklanır; sonra her karede
## yalnız o resim titreşerek çizilir. Ağır hesap her karede yapılınca telefonun ekran kartını yarı yarıya dolduruyordu.
func _bake_light(root: Node2D, power: float) -> void:
	var ls: Sprite2D = root.get_meta("bake")
	root.remove_meta("bake")
	var sz: Vector2 = (ls.scale * 4.0).ceil()
	var c: Vector2 = ls.global_position
	var vp := SubViewport.new()
	vp.size = Vector2i(sz)
	vp.disable_3d = true
	vp.transparent_bg = true
	vp.gui_disable_input = true
	vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	var s := Sprite2D.new()
	s.texture = white_tex
	s.scale = ls.scale
	s.position = c
	s.material = ls.material
	s.material.set_shader_parameter("power", power)
	vp.add_child(s)
	root.add_child(vp)
	vp.canvas_transform = Transform2D(0.0, sz * 0.5 - c)
	var lm := ShaderMaterial.new()
	lm.shader = FIRELIT
	lm.set_shader_parameter("baked", true)
	ls.texture = vp.get_texture()
	ls.scale = Vector2.ONE
	ls.material = lm
	root.set_meta("light", lm)
	root.set_meta("baked", true)


## Her karede: alevin titremesi, haritaya ve karakterlere vuran ışığı.
func flicker(root: Node2D, t: float) -> void:
	var d: Dictionary = FIRES[root.get_meta("kind")]
	var ph: float = root.get_meta("ph")
	var k: float = 0.80 + 0.11 * sin(t * 11.3 + ph) * sin(t * 6.1 + ph * 1.7) + 0.09 * sin(t * 17.0 + ph * 0.6) * sin(t * 4.3 + ph)
	k *= float(root.get_meta("power"))
	if root.has_meta("light"):
		if root.has_meta("bake"):
			_bake_light(root, float(d["power"]))
		root.get_meta("light").set_shader_parameter("power", k if root.has_meta("baked") else float(d["power"]) * k)
		boom.steady.append(Vector4(root.position.x, root.position.y, float(d["r"]) * sqrt(float(root.get_meta("size"))), -float(d["e"]) * k))
	elif root.has_meta("glow"):
		root.get_meta("glow").modulate.a = 0.34 * k


## İşaret fişeği (flares.gd): karton gövde, akkor uç, ucundan fışkıran kıvılcım, kızıla boyanmış duman, hâle.
func flare(pos: Vector2, z: int, size := 1.0) -> Node2D:
	var root := Node2D.new()
	root.position = pos
	top_layer.add_child(root)
	var ax := Vector2(-0.93, 0.36)      # gövdenin uzandığı yön; uç (0,0)
	var body := Node2D.new()
	body.z_index = z
	body.z_as_relative = false
	body.set_meta("lit", true)
	body.draw.connect(func():
		var n := Vector2(-ax.y, ax.x)
		var ln := 13.0 * size
		var on: bool = body.get_meta("lit")
		body.draw_line(Vector2(1, 2.4), ax * ln + Vector2(1, 2.4), Color(0, 0, 0, 0.4), 3.2 * size, true)
		body.draw_line(ax * 2.0, ax * ln, Color(0.30, 0.035, 0.025) if on else Color(0.17, 0.05, 0.04), 2.9 * size, true)
		body.draw_line(ax * 2.0 - n * 0.8 * size, ax * ln - n * 0.8 * size, Color(0.75, 0.16, 0.10) if on else Color(0.30, 0.11, 0.09), 0.8 * size, true)
		body.draw_line(ax * ln * 0.62, ax * ln * 0.74, Color(0.55, 0.50, 0.42) if on else Color(0.3, 0.27, 0.23), 3.0 * size, true)
		body.draw_line(Vector2.ZERO, ax * (3.2 if on else 5.5) * size, Color(0.05, 0.035, 0.03), 3.0 * size, true)
		if on:
			body.draw_circle(-ax * 1.5, 2.6 * size, Color(1, 0.55, 0.42, 0.9), true, -1.0, true)
			body.draw_circle(-ax * 1.7, 1.6 * size, Color(1, 0.97, 0.93), true, -1.0, true))
	root.add_child(body)
	root.set_meta("body", body)
	var sparks: Array = []
	for k in 2:      # kısa parlak püskürtü ve uzağa sıçrayan seyrek kıvılcım
		var p := CPUParticles2D.new()
		p.z_index = 3982
		p.z_as_relative = false
		p.amount = maxi(4, int([16, 7][k] * q))
		p.lifetime = [0.26, 0.8][k]
		p.texture = [streak_tex, chip_tex][k]
		p.angle_min = [-62.0, 0.0][k]
		p.angle_max = [-26.0, 90.0][k]
		p.direction = -ax + Vector2(0, -0.55)
		p.spread = [24.0, 48.0][k]
		p.initial_velocity_min = [30.0, 45.0][k] * size
		p.initial_velocity_max = [70.0, 110.0][k] * size
		p.gravity = Vector2(0, [40.0, 190.0][k])
		p.scale_amount_min = [0.10, 0.12][k] * size
		p.scale_amount_max = [0.20, 0.22][k] * size
		p.color_ramp = _grad([Color(1, 0.95, 0.88, 1), Color(1, 0.35, 0.22, 0.9), Color(0.9, 0.08, 0.03, 0)], [0.0, 0.4, 1.0])
		p.material = add_mat
		root.add_child(p)
		sparks.append(p)
	root.set_meta("sparks", sparks)
	var sm := CPUParticles2D.new()
	sm.z_index = 3981
	sm.z_as_relative = false
	sm.amount = maxi(5, int(13 * q))
	sm.lifetime = 3.2
	sm.texture = smoke_tex
	sm.material = smoke_mat
	sm.anim_offset_max = 0.999
	sm.position = Vector2(2, -4) * size
	sm.direction = Vector2(0.25, -1)
	sm.spread = 9
	sm.initial_velocity_min = 13 * size
	sm.initial_velocity_max = 22 * size
	sm.gravity = Vector2(5, -3)
	sm.angle_min = -35
	sm.angle_max = 35
	sm.scale_amount_min = 0.30 * size * SMOKE_K
	sm.scale_amount_max = 0.55 * size * SMOKE_K
	var ss := Curve.new()
	ss.add_point(Vector2(0, 0.3)); ss.add_point(Vector2(1, 1.9))
	sm.scale_amount_curve = ss
	sm.color_ramp = _grad([Color(1.0, 0.42, 0.34, 0), Color(1.0, 0.36, 0.28, 0.62), Color(0.62, 0.25, 0.22, 0.42), Color(0.30, 0.24, 0.24, 0)], [0.0, 0.07, 0.42, 1.0])
	root.add_child(sm)
	root.set_meta("smoke", sm)
	var gl: Array = []
	for e in [[Color(1.0, 0.1, 0.05), Vector2(1.15, 0.74), 0.24], [Color(1.0, 0.62, 0.5), Vector2(0.24, 0.20), 1.0]]:
		var g := Sprite2D.new()
		g.texture = glow_tex
		g.z_index = 3983
		g.z_as_relative = false
		g.material = add_mat
		g.modulate = Color(e[0], 0.0)
		g.scale = e[1] * size
		root.add_child(g)
		gl.append([g, e[2]])
	root.set_meta("glow", gl)
	return root


## Yere oturdu: artık haritadaki sırasına girer, ışığı yolu ve yakındaki yüzleri gerçekten aydınlatır.
func flare_rest(root: Node2D, z: int, at: Vector3) -> void:
	root.get_meta("body").z_index = z
	root.get_meta("smoke").z_index = z + 1
	for p in root.get_meta("sparks"):
		p.z_index = z + 2
	if white_tex == null:
		var im := Image.create(4, 4, false, Image.FORMAT_L8)
		im.fill(Color.WHITE)
		white_tex = ImageTexture.create_from_image(im)
	var ls := Sprite2D.new()
	var lm := ShaderMaterial.new()
	lm.shader = FIRELIGHT
	lm.set_shader_parameter("src", Vector3(root.position.x, (root.position.y + at.z * iso.ce) / iso.se + 4.0, at.z + 13.0))
	lm.set_shader_parameter("reach", 74.0)
	lm.set_shader_parameter("tint", Vector3(1.0, 0.075, 0.04))
	lm.set_shader_parameter("power", 0.0)
	ls.texture = white_tex
	ls.material = lm
	ls.scale = Vector2(74.0 * 3.9, 74.0 * 2.75) / 4.0
	ls.z_index = -4095
	ls.z_as_relative = false
	root.add_child(ls)
	root.set_meta("bake", ls)
	root.set_meta("light", lm)
	_bake_light(root, 1.7)


## k: yanma gücü (0..1). Her karede çağrılır: titreme, hâle, haritaya ve karakterlere vuran kızıl ışık.
func flare_power(root: Node2D, k: float) -> void:
	var j := k * randf_range(0.74, 1.08)
	for e in root.get_meta("glow"):
		e[0].modulate.a = float(e[1]) * j * night
	for p in root.get_meta("sparks"):
		p.emitting = k > 0.22
	if root.has_meta("light"):
		root.get_meta("light").set_shader_parameter("power", j)
	boom.steady.append(Vector4(root.position.x, root.position.y, -165.0, -0.62 * j))


## Söndü: ışık yok, ucu kararmış sopa bir süre ince ince tüter.
func flare_out(root: Node2D) -> void:
	for e in root.get_meta("glow"):
		e[0].visible = false
	for p in root.get_meta("sparks"):
		p.emitting = false
	if root.has_meta("light"):
		root.get_meta("light").set_shader_parameter("power", 0.0)
	var body: Node2D = root.get_meta("body")
	body.set_meta("lit", false)
	body.queue_redraw()
	var sm: CPUParticles2D = root.get_meta("smoke")
	sm.color_ramp = _grad([Color(0.5, 0.48, 0.47, 0), Color(0.5, 0.48, 0.47, 0.2), Color(0.4, 0.4, 0.4, 0.1), Color(0.3, 0.3, 0.3, 0)], [0.0, 0.1, 0.5, 1.0])
	sm.scale_amount_min = 0.12
	sm.scale_amount_max = 0.26
	var tw := root.create_tween()
	tw.tween_interval(9.0)
	tw.tween_callback(func(): sm.emitting = false)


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
		j = {"spr": s, "k0": boom._book_scale("jet1", 1.0)}
		s.modulate.a = 0.0
		s.material.set_shader_parameter("flip", 0.0)
		s.material.set_shader_parameter("jet", 1.0)
		s.material.set_shader_parameter("sway", 0.25)
		if white_tex == null:
			var im := Image.create(4, 4, false, Image.FORMAT_L8)
			im.fill(Color.WHITE)
			white_tex = ImageTexture.create_from_image(im)
		var ls := Sprite2D.new()      # huzmenin altındaki yol aydınlanır
		var lm := ShaderMaterial.new()
		lm.shader = FIRELIT
		lm.set_shader_parameter("power", 0.0)
		ls.texture = white_tex
		ls.material = lm
		ls.z_index = -4095
		ls.z_as_relative = false
		top_layer.add_child(ls)
		s.tree_exiting.connect(ls.queue_free)
		j["ls"] = ls
		_jets[who] = j
	var sp: Sprite2D = j["spr"]
	var me: Dictionary = boom.books["jet1"]["meta"]
	var full := float(me.get("throw", 5.04)) * float(iso.px_per_m)      # benzetimde huzmenin yere vardığı uzaklık
	# yakıt tutuşup görünür olunca başlar: ilk alev kutunun 10. sütunundadır, namlunun tam ucuna o oturur
	sp.offset = -Vector2(10.0, float(me["foot"][1]) - float(me["z0"]) * 0.819 / float(me["span_m"]) * float(me["px"])) + sp.region_rect.position
	sp.position = from
	sp.z_index = z
	# huzme hedefe uzanır, alevi yana değil hep göğe doğru kıvrılır: dikey eksen huzmeyle birlikte tam dönmez
	var ku: float = j["k0"]
	var xa := dir * (ku / full)
	var ya := dir.orthogonal().normalized() if dir.x >= 0.0 else -dir.orthogonal().normalized()
	if ya.y < 0.0:
		ya = -ya
	ya = ya.lerp(Vector2.DOWN, 0.7).normalized() * ku * clampf(dir.length() / full, 0.8, 1.15)
	sp.transform = Transform2D(xa, ya, from)
	var ls: Sprite2D = j["ls"]
	ls.position = from + dir * 0.62 + Vector2(0, 34)
	ls.scale = Vector2(maxf(absf(dir.x) * 1.5, 230.0), maxf(absf(dir.y) * 1.3, 190.0)) / 4.0
	ls.material.set_shader_parameter("power", 1.5 * night * randf_range(0.8, 1.05))
	if j.has("tw") and j["tw"].is_valid():
		j["tw"].kill()
	var tw := sp.create_tween()
	tw.tween_property(sp, "modulate:a", 1.0, 0.06)
	tw.tween_interval(0.16)
	tw.tween_property(sp, "modulate:a", 0.0, 0.2)
	tw.parallel().tween_property(ls.material, "shader_parameter/power", 0.0, 0.24)
	j["tw"] = tw
	j["from"] = from
	j["dir"] = dir


## Yanan huzmelerin ışığı (her karede): biri uçta yuvarlanan alevden, biri namlunun önünden; torbalar ve adam da aydınlanır.
func _process(_delta: float) -> void:
	for w in _jets:
		var j: Dictionary = _jets[w]
		if not is_instance_valid(j["spr"]) or not j.has("dir"):
			continue
		var a: float = j["spr"].modulate.a
		if a < 0.02:
			continue
		var t := Time.get_ticks_msec() * 0.001
		var fl: float = a * (0.88 + 0.12 * sin(t * 23.0 + j["from"].y) * sin(t * 13.7))
		var fr: Vector2 = j["from"]
		var dr: Vector2 = j["dir"]
		boom.steady.append(Vector4(fr.x + dr.x * 0.62, fr.y + dr.y * 0.62 + 26.0, 260.0, 0.50 * fl))
		boom.steady.append(Vector4(fr.x + dr.x * 0.12, fr.y + dr.y * 0.12 + 8.0, 130.0, 0.72 * fl))


func clear_jets() -> void:
	for k in _jets:
		if is_instance_valid(_jets[k]["spr"]):
			_jets[k]["spr"].queue_free()
	_jets.clear()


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
## İsabet işareti: vurulan yerde açılıp sönen dört ince çizgi (kafa kızıl, ağır isabet turuncu, zırh gri). Sahneye yazı yazılmaz.
var _tick_t := 0


func tick(pos: Vector2, col: Color, size := 1.0) -> void:
	var ms := Time.get_ticks_msec()
	if ms - _tick_t < 50:
		return
	_tick_t = ms
	var n := Node2D.new()
	n.position = pos
	n.z_index = 4000
	n.z_as_relative = false
	n.draw.connect(func():
		for a in 4:
			var u := Vector2.from_angle(PI * 0.25 + a * PI * 0.5)
			n.draw_line(u * 4.6, u * 9.4, Color(0, 0, 0, 0.45), 2.0, true)
			n.draw_line(u * 5.0, u * 9.0, Color(1, 1, 1), 0.9, true))
	n.modulate = Color(col, 0.95)
	n.scale = Vector2.ONE * size * 0.72
	top_layer.add_child(n)
	var tw := n.create_tween()
	tw.tween_property(n, "scale", Vector2.ONE * size, 0.07)
	tw.tween_property(n, "modulate:a", 0.0, 0.2)
	tw.tween_callback(n.queue_free)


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
