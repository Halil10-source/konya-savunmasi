## Patlama sahnesi: simülasyondan gelen toz-toprak kareleri (he1-3), kısa parlama ve ışık, savrulan toprak, yanık izi.
## Alev topu (burst1) yalnız yakıt varilinde görülür; bomba patlaması alev değil toz ve duman kaldırır.
## Bomba ve mermi izleri (el bombası, bombaatar) de burada çizilir. Bütün düğümler gece başında hazırlanır,
## oyun sırasında doku ya da gölgelendirici yüklenmez (takılma olmaz).
extends Node2D

const DIR := "res://assets/fx/"
const FLAME := preload("res://shaders/flame.gdshader")
const BURST := preload("res://shaders/burst.gdshader")
const POOL := ["he1", "he2", "he3", "he1", "he2", "he3", "he1", "he2", "burst1", "burst1"]
const LIGHT_MAX := 4

var fx
var iso
var pm := 40.0
var books := {}
var blasts: Array = []          # {spr, mat, meta, t, dur, on}
var loops: Array = []           # sürekli yanan ateşler {spr, mat, meta, t, rate}
var trails: Array = []          # {line, pts, age, life, on, head, glow}
var bits: Array = []            # savrulan közler
var lights: Array = []          # {p, r, e, t, dur}
var lit := false                # gölgelendiricilerde yanan bir ışık var mı
var steady: Array = []          # bu karede yanan ateşlerin karakterlere vuran ışığı (Vector4)
var scorch: Array[Texture2D] = []
var ring_tex: Texture2D
var noise_tex: Texture2D
var trail_mat: ShaderMaterial
var warmed := 0
var over := Callable()          # yatan kamyon: önündeki patlama gövdenin dilimlerine bölünmez (special.over_truck)


func setup(p_fx) -> void:
	fx = p_fx
	iso = fx.iso
	pm = float(iso.px_per_m)
	for n in ["he1", "he2", "he3", "burst1", "wreck1", "drum1", "jet1"]:
		if ResourceLoader.exists(DIR + n + ".png"):
			var js: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + n + ".json"))
			books[n] = {"tex": load(DIR + n + ".png"), "meta": js}
	for i in 3:
		if ResourceLoader.exists(DIR + "scorch%d.png" % i):
			scorch.append(load(DIR + "scorch%d.png" % i))
	if ResourceLoader.exists(DIR + "ring.png"):
		ring_tex = load(DIR + "ring.png")
	if ResourceLoader.exists(DIR + "noise.png"):
		noise_tex = load(DIR + "noise.png")
	for bk in POOL:
		var s := _flip_sprite(bk)
		if s == null:
			continue
		s.visible = false
		add_child(s)
		blasts.append({"spr": s, "mat": s.material, "book": bk, "fuel": bk == "burst1", "t": 0.0, "dur": 1.0, "on": false, "fade": 1.0})
	_push_lights()


func _flip_sprite(book: String) -> Sprite2D:
	if not books.has(book):
		return null
	var b: Dictionary = books[book]
	var me: Dictionary = b["meta"]
	var s := Sprite2D.new()
	s.texture = b["tex"]
	s.region_enabled = true
	var bx: Array = me.get("box", [0, 0, me["px"], me["px"]])      # karelerin üst ve alt boşluğu çizilmez (yanlar kalır: alev aynalanır, dibi yayılır)
	s.region_rect = Rect2(float(bx[0]), float(bx[1]), float(bx[2]) - float(bx[0]), float(bx[3]) - float(bx[1]))
	s.centered = false
	s.offset = Vector2(float(bx[0]) - float(me["foot"][0]), float(bx[1]) - float(me["foot"][1]))
	s.z_as_relative = false
	var mt := ShaderMaterial.new()
	mt.shader = BURST if book.begins_with("he") else FLAME
	mt.set_shader_parameter("grid", Vector2(float(me["cols"]), float(me["rows"])))
	mt.set_shader_parameter("noise_tex", noise_tex)
	mt.set_shader_parameter("seed", randf())
	if book == "burst1":
		mt.set_shader_parameter("expo", 0.8)
		mt.set_shader_parameter("sway", 0.3)
	s.material = mt
	return s


## Kitabın 1 metresi oyunda kaç piksel: k = 1 gerçek boy.
func _book_scale(book: String, k: float) -> float:
	var me: Dictionary = books[book]["meta"]
	return pm * float(me["span_m"]) / float(me["px"]) * k


## Gece başında bir kez: her kare kitabı görünmez denecek kadar soluk çizilir; doku yüklemesi ve
## gölgelendirici derlemesi oyunun ortasına kalmaz.
func warm(center: Vector2) -> void:
	for b in blasts:
		var s: Sprite2D = b["spr"]
		s.position = center
		s.visible = true
		b["mat"].set_shader_parameter("fade", 0.004)
	warmed = 3


# ------------------------------------------------------------------ patlama
## size: 1 = el bombası (şarapneli 2,8 m; görünen toz sütunu yaklaşık 2,5 m). fuel: yakıt varili, alev topu çıkarır.
func blast(wpos: Vector2, z: float, size: float, heavy: bool, fuel := false) -> void:
	var p: Vector2 = iso.screen(wpos, z)
	var zz: int = iso.sort_z(wpos, z) + 40
	var pool := blasts.filter(func(q): return q["fuel"] == fuel)
	if not pool.is_empty():
		var pick: Dictionary = pool[0]
		for b in pool:
			if float(b["t"]) > float(pick["t"]):
				pick = b
		# her seferinde başka bir simülasyon ve ayna
		var free_ := pool.filter(func(q): return not q["on"])
		if not free_.is_empty():
			pick = free_[randi() % free_.size()]
		var s: Sprite2D = pick["spr"]
		var k := _book_scale(pick["book"], size * randf_range(0.92, 1.1) * (0.56 if fuel else 0.66))
		s.position = p
		s.scale = Vector2(k * randf_range(0.92, 1.05), k * randf_range(0.92, 1.12))
		s.z_index = zz
		if over.is_valid():
			over.call([s], Vector2.ZERO, wpos)
		s.visible = true
		pick["on"] = true
		pick["t"] = 0.0
		pick["speed"] = randf_range(0.95, 1.12) / sqrt(maxf(size, 0.5))
		pick["mat"].set_shader_parameter("flip", 1.0 if randf() < 0.5 else 0.0)
		pick["mat"].set_shader_parameter("fade", 1.0)
		pick["mat"].set_shader_parameter("seed", randf())
	# 1) parlama: bir iki kare
	var fl: Sprite2D = fx._sprite(fx.glow_tex, p + Vector2(0, -9 * size), zz + 6, true, Color(1, 0.9, 0.72, 0.95), Vector2(1.7, 1.25) * size * (1.5 if fuel else 1.0))
	fx._fade_free(fl, 0.07, Vector2(0.9, 0.7) * size)
	if fuel:
		add_light(p + Vector2(0, -8 * size), 270.0 * size, 2.0, 0.65)
	else:
		add_light(p + Vector2(0, -6 * size), 210.0 * size, 2.3, 0.2)
	# 2) basınç dalgası: yerden toz kaldıran hızlı, silik halka
	if ring_tex:
		var r: Sprite2D = fx._sprite(ring_tex, p, -4085, false, fx._nightc(Color(0.62, 0.57, 0.5, 0.42)), Vector2(0.1, 0.062) * size)
		var tr := r.create_tween().set_parallel(true)
		tr.tween_property(r, "scale", Vector2(0.86, 0.53) * size, 0.34).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_EXPO)
		tr.tween_property(r, "modulate:a", 0.0, 0.34).set_ease(Tween.EASE_IN)
		tr.chain().tween_callback(r.queue_free)
	# 3) toprak ve taş fıskiyesi: havaya fırlayıp düşen koyu parçalar
	var dc := Color(0.33, 0.29, 0.25)
	fx._particles(p + Vector2(0, -4), zz + 5, 30 if heavy else 18, 1.15, fx.clod_tex, fx._grad([dc.lightened(0.12), dc, dc.darkened(0.2), Color(dc.r * 0.6, dc.g * 0.6, dc.b * 0.6, 0)], [0.0, 0.2, 0.85, 1.0]),
		Vector2(130, 430) * sqrt(size), Vector2(0, -1), 52, Vector2(0, 980), Vector2(0.06, 0.24))
	# 4) şarapnel: göz açıp kapayana dek
	fx._particles(p + Vector2(0, -5), zz + 7, 9 if heavy else 6, 0.13, fx.streak_tex, fx._grad([Color(1, 0.95, 0.8, 0.8), Color(1, 0.66, 0.3, 0.45), Color(0.6, 0.25, 0.08, 0)], [0.0, 0.4, 1.0]),
		Vector2(620, 1150) * sqrt(size), Vector2(0, -0.4), 180, Vector2(0, 240), Vector2(0.12, 0.26), true, 0.0)
	# 5) arkasında toz bırakarak savrulan topaklar
	var nb := int(round((4 if heavy else 2) * lerpf(0.5, 1.0, fx.q)))
	for i in nb:
		var a := randf() * TAU
		var dist := randf_range(1.0, 2.6) * pm * size
		_throw_bit(wpos, z, wpos + Vector2(cos(a), sin(a)) * dist, randf_range(0.8, 2.1) * pm * size, randf_range(0.45, 0.85), randf_range(0.5, 0.9) if fuel else 0.0)
	# 6) yerde kalan is ve toprak izi
	burn_mark(wpos, z, size * 0.72, fuel)
	if heavy:
		fx.scar("c", wpos, z, clampf(size * randf_range(0.62, 0.74), 0.5, 0.95))


func burn_mark(wpos: Vector2, z: float, size: float, ember := true) -> void:
	if z > fx.gore.flat_max:
		return
	if scorch.is_empty():
		fx.decal(wpos, z, 1.0 * size, 0.0, Color(0, 0, 0, 0.8))
		return
	var s: Sprite2D = fx.decal(wpos, z, 1.0, 0.0, Color(1, 1, 1, 1))
	s.texture = scorch[randi() % scorch.size()]
	s.rotation = 0.0
	var k := 3.6 * pm * size / float(s.texture.get_width())
	s.scale = Vector2(k * (1.0 if randf() < 0.5 else -1.0), k * 0.6)
	if not ember:
		return
	var e: Sprite2D = fx._sprite(fx.glow_tex, s.position + fx.roll, -4086, true, Color(1.0, 0.33, 0.08, 0.55), Vector2(1.1, 0.6) * size)
	fx._fade_free(e, 2.4)


func _throw_bit(a: Vector2, z: float, b: Vector2, h: float, dur: float, heat: float) -> void:
	var tr := new_trail(0.45, 1.8, Color(0.36, 0.33, 0.3, 0.36), heat)
	bits.append({"a": a, "b": b, "z": z, "h": h, "t": 0.0, "dur": dur, "tr": tr})


# ------------------------------------------------------------------ uçan mermilerin izi
## life: dumanın havada kalma süresi; w: baş genişliği; heat: 0 ise köz parıltısı yok.
func new_trail(life: float, w: float, col: Color, heat := 0.0) -> Dictionary:
	var l := Line2D.new()
	l.width = w * 5.2      # kenarları gölgelendirici dağıtır
	if noise_tex:
		if trail_mat == null:
			trail_mat = ShaderMaterial.new()
			trail_mat.shader = load("res://shaders/trail.gdshader")
			trail_mat.set_shader_parameter("noise_tex", noise_tex)
		l.texture = noise_tex
		l.texture_mode = Line2D.LINE_TEXTURE_STRETCH
		l.material = trail_mat
	var wc := Curve.new()
	wc.add_point(Vector2(0, 1.0))
	wc.add_point(Vector2(0.75, 0.55))
	wc.add_point(Vector2(1, 0.22))
	l.width_curve = wc
	var c: Color = fx._nightc(col).lerp(col, 0.45)
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(c.r, c.g, c.b, 0), Color(c.r, c.g, c.b, col.a * 0.6), Color(c.r * 1.15, c.g * 1.1, c.b, col.a)])
	g.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	l.gradient = g
	l.joint_mode = Line2D.LINE_JOINT_ROUND
	l.begin_cap_mode = Line2D.LINE_CAP_ROUND
	l.z_index = 3970
	l.z_as_relative = false
	add_child(l)
	var gl: Sprite2D = null
	if heat > 0.0:
		gl = Sprite2D.new()
		gl.texture = fx.glow_tex
		gl.material = fx.add_mat
		gl.modulate = Color(1.0, 0.55, 0.2, 0.9 * heat)
		gl.scale = Vector2(0.16, 0.16)
		gl.z_index = 3981
		gl.z_as_relative = false
		add_child(gl)
	var tr := {"line": l, "pts": PackedVector2Array(), "age": PackedFloat32Array(), "life": life, "on": true, "glow": gl}
	trails.append(tr)
	return tr


func trail_to(tr: Dictionary, p: Vector2) -> void:
	tr["pts"].append(p)
	tr["age"].append(0.0)
	if tr["glow"]:
		tr["glow"].position = p


func end_trail(tr: Dictionary) -> void:
	tr["on"] = false
	if tr["glow"]:
		tr["glow"].queue_free()
		tr["glow"] = null


# ------------------------------------------------------------------ ışık
func add_light(p: Vector2, r: float, e: float, dur: float) -> void:
	lights.append({"p": p, "r": r, "e": e, "t": 0.0, "dur": dur})
	if lights.size() > 12:
		lights.pop_front()


func _push_lights() -> void:
	var cur: Array = steady.duplicate()
	steady.clear()
	for l in lights:
		var k: float = 1.0 - float(l["t"]) / float(l["dur"])
		cur.append(Vector4(l["p"].x, l["p"].y, l["r"], float(l["e"]) * k * k))
	lit = not cur.is_empty()
	if cur.size() > LIGHT_MAX:
		cur.sort_custom(func(a, b): return absf(a.w * a.z) > absf(b.w * b.z))
	for i in LIGHT_MAX:
		RenderingServer.global_shader_parameter_set("fx_l%d" % i, cur[i] if i < cur.size() else Vector4(0, 0, 1, 0))


# ------------------------------------------------------------------ sürekli ateş ve duman
## Kare kitabından süren ateş. ign: tutuşma kareleriyle başlar (yoksa döngünün rastgele bir yerinden).
func loop(book: String, pos: Vector2, z: int, k: float, parent: Node, rate := 1.0) -> Sprite2D:
	var s := _flip_sprite(book)
	if s == null:
		return null
	var me: Dictionary = books[book]["meta"]
	var q := _book_scale(book, k)
	s.scale = Vector2(q * randf_range(0.92, 1.08), q)
	s.position = pos
	s.z_index = z
	s.material.set_shader_parameter("flip", 1.0 if randf() < 0.5 else 0.0)
	parent.add_child(s)
	var n0 := float(me.get("loop0", 0))
	var l := {"spr": s, "mat": s.material, "book": book, "t": (n0 + randf() * (float(me["n"]) - n0)) / float(me["fps"]), "rate": rate}
	loops.append(l)
	_loop_frame(l)
	return s


func _loop_frame(l: Dictionary) -> void:
	var me: Dictionary = books[l["book"]]["meta"]
	var n := float(me["n"])
	var n0 := float(me.get("loop0", 0))
	var f: float = float(l["t"]) * float(me["fps"])
	if f >= n:
		f = n0 + fmod(f - n0, n - n0)
	var i := floorf(f)
	l["mat"].set_shader_parameter("f0", i)
	l["mat"].set_shader_parameter("f1", i + 1.0 if i + 1.0 < n else n0)
	l["mat"].set_shader_parameter("k", f - i)


func clear() -> void:
	for tr in trails:
		tr["line"].queue_free()
		if tr["glow"]:
			tr["glow"].queue_free()
	trails.clear()
	bits.clear()
	lights.clear()
	for b in blasts:
		b["on"] = false
		b["spr"].visible = false
	_push_lights()


func _process(delta: float) -> void:
	if fx == null:
		return
	if warmed > 0:
		warmed -= 1
		if warmed == 0:
			for b in blasts:
				if not b["on"]:
					b["spr"].visible = false
	var crowd := 0.0
	for b in blasts:
		crowd += 1.0 if b["on"] else 0.0
	crowd = 1.0 / (1.0 + 0.3 * maxf(0.0, crowd - 1.0))
	for b in blasts:
		if not b["on"]:
			continue
		# ateş topu çabuk şişip söner, duman ağır ağır dağılır; toz sütunu gerçek zamanlı akar
		b["t"] = float(b["t"]) + delta * float(b["speed"]) * (1.3 if b["fuel"] else 1.0)
		var me: Dictionary = books[b["book"]]["meta"]
		var fr: Array = me["frames"]
		var ft: float = 1.0 + float(b["t"]) * float(me["fps"])
		var i := 0
		while i < fr.size() - 2 and float(fr[i + 1]) <= ft:
			i += 1
		var k := clampf((ft - float(fr[i])) / maxf(1.0, float(fr[i + 1]) - float(fr[i])), 0.0, 1.0)
		var mt: ShaderMaterial = b["mat"]
		mt.set_shader_parameter("f0", float(i))
		mt.set_shader_parameter("f1", float(i + 1))
		mt.set_shader_parameter("k", k)
		var last: float = float(fr[fr.size() - 1])
		mt.set_shader_parameter("fade", 1.0 - (smoothstep(last * 0.5, last * 0.98, ft) if b["fuel"] else smoothstep(last * 0.2, last * 0.98, ft)))
		if not b["fuel"]:
			mt.set_shader_parameter("crowd", crowd)
		if ft >= last:
			b["on"] = false
			b["spr"].visible = false
	for i in range(loops.size() - 1, -1, -1):
		var l: Dictionary = loops[i]
		if not is_instance_valid(l["spr"]):
			loops.remove_at(i)
			continue
		l["t"] = float(l["t"]) + delta * float(l["rate"])
		_loop_frame(l)
	for i in range(bits.size() - 1, -1, -1):
		var b: Dictionary = bits[i]
		b["t"] = float(b["t"]) + delta
		var k: float = clampf(float(b["t"]) / float(b["dur"]), 0.0, 1.0)
		var p: Vector2 = iso.screen(b["a"].lerp(b["b"], k), float(b["z"]) + float(b["h"]) * 4.0 * k * (1.0 - k))
		trail_to(b["tr"], p)
		if k >= 1.0:
			end_trail(b["tr"])
			fx.dust(p, iso.sort_z(b["b"], b["z"]), Color(0.45, 0.4, 0.34), 0.5, 0.6)
			bits.remove_at(i)
	for i in range(trails.size() - 1, -1, -1):
		var tr: Dictionary = trails[i]
		var ages: PackedFloat32Array = tr["age"]
		var pts: PackedVector2Array = tr["pts"]
		var cut := 0
		for j in ages.size():
			ages[j] += delta
			pts[j].y -= delta * 5.0
			if ages[j] > float(tr["life"]):
				cut = j + 1
		if cut > 0:
			ages = ages.slice(cut)
			pts = pts.slice(cut)
		tr["age"] = ages
		tr["pts"] = pts
		tr["line"].points = pts
		if not tr["on"]:
			tr["line"].modulate.a = maxf(0.0, tr["line"].modulate.a - delta * 1.1)
			if pts.size() < 2 or tr["line"].modulate.a <= 0.0:
				tr["line"].queue_free()
				trails.remove_at(i)
	for i in range(lights.size() - 1, -1, -1):
		lights[i]["t"] = float(lights[i]["t"]) + delta
		if float(lights[i]["t"]) >= float(lights[i]["dur"]):
			lights.remove_at(i)
	# her karede: süren ateşlerin listesi de burada boşalır (yoksa patlama olana dek birikir)
	if lit or not lights.is_empty() or not steady.is_empty():
		_push_lights()
