## Yolun yağmacıları: trenin peşindeki motosikletliler, zırhlı araba ve raydan kovalayan dresin. ride.gd'nin parçası.
## Araçlar front.zombies içinde durur (zombie.gd, veh = true): nişan, isabet, bomba, sayaç aynı yoldan geçer; hareket, ateş,
## hasar ve ölüm burada işler. Çizim: tools/blender/raiders.py -> tools/pack_raiders.py.
extends RefCounted

const Zombie = preload("res://scripts/zombie.gd")
const DIR := "res://assets/scenes/ride/"

## half: boyun yarısı (m), w: enin yarısı, hull/crew: mermi başına hasar (vagon/adam), burst: seri, rest: serilerin arası (sn),
## lanes: yol şeritleri (m), ram: bindirme hasarı
const KINDS := {
	"moto": {"looks": ["moto", "moto2"], "hp": 105.0, "mass": 6.0, "r": 0.62, "half": 1.1, "w": 0.4, "speed": 4.2, "armor": 0.0, "hull": 1.7, "crew": 5.0, "rate": 9.0, "burst": [4, 7], "rest": [1.1, 2.2],
		"snd": "smg", "reward": 14, "lanes": [5.1, 6.4, 7.8, -3.35], "ram": 0.0, "far": 14.0, "loop": "moto_run", "db": -15.0, "size_k": 1.4},
	"araba": {"looks": ["araba"], "hp": 470.0, "mass": 14.0, "r": 0.95, "half": 2.35, "w": 0.9, "speed": 3.2, "armor": 0.35, "hull": 1.8, "crew": 6.0, "rate": 10.0, "burst": [7, 12], "rest": [1.6, 2.8],
		"snd": "mg", "reward": 32, "lanes": [5.6, 7.2], "ram": 34.0, "far": 14.0, "loop": "car_run", "db": -12.0, "size_k": 1.5},
	"dresin": {"looks": ["dresin"], "hp": 1050.0, "mass": 30.0, "r": 1.05, "half": 2.75, "w": 1.1, "speed": 2.4, "armor": 0.35, "hull": 1.6, "crew": 5.0, "rate": 10.0, "burst": [9, 15], "rest": [2.0, 3.0],
		"snd": "mg", "reward": 120, "lanes": [0.0], "ram": 40.0, "far": 12.0, "loop": "car_run", "db": -10.0, "size_k": 1.6},
}
const MAN_T := [0.05, 0.14, 0.24, 0.35, 0.48, 0.64, 0.85, 1.5]


## Araç ya da savrulan adam: HumanView'ın cephede kullanılan işlevlerinin aracı karşılayanı.
class View extends Sprite2D:
	var I: Dictionary
	var cell := -1
	var pose := 0
	var yaw := 0.0
	var shear := 0.0
	var shadow_spr = null
	var size_k := 1.5
	var aim_k := 0.0
	var foot_z := -1.0

	func setup(inf: Dictionary, atlas: Texture2D, normals: Texture2D) -> void:
		I = inf
		texture = atlas
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		region_enabled = true
		centered = false
		top_level = true
		z_as_relative = false
		scale = Vector2.ONE * (40.0 / float(I["px"]))
		var mt := ShaderMaterial.new()
		mt.shader = load("res://shaders/veh.gdshader")
		mt.set_shader_parameter("aux_tex", normals)
		material = mt

	func show_cell(i: int, sh := 0.0) -> void:
		if i != cell:
			cell = i
			var a: Array = I["at"][i]
			offset = Vector2(a[0], a[1])
			region_rect = Rect2(a[2], a[3], a[4], a[5])
		if absf(sh - shear) > 0.002:
			shear = sh
			material.set_shader_parameter("shear", sh)

	## Duruş (0 nişan, 1 atış, 2 sinme) ve yön: en yakın kare, kalan fark kesme ile.
	func drive(p: int, deg: float) -> void:
		pose = p
		yaw = deg
		var ys: Array = I["yaws"]
		var bi := 0
		for i in ys.size():
			if absf(float(ys[i]) - deg) < absf(float(ys[bi]) - deg):
				bi = i
		show_cell(p * ys.size() + bi, 0.5736 * (tan(deg_to_rad(deg)) - tan(deg_to_rad(float(ys[bi])))))

	func muzzle() -> Vector2:
		var m: Array = I["mz"][mini(cell, (I["mz"] as Array).size() - 1)]
		return position + Vector2(m[0], m[1] + m[0] * shear)

	func tick(_dt: float) -> void:
		pass

	func has(_c: String) -> bool:
		return false

	func point(nm: String) -> Variant:
		match nm:
			"mz":
				return muzzle()
			"head":
				return muzzle() + Vector2(24, -2)
		return position + Vector2(randf_range(-0.34, 0.34) * region_rect.size.x * scale.x, -randf_range(0.18, 0.52) * region_rect.size.y * scale.y)

	func param(n: String, v: Variant) -> void:
		if n in ["char_k", "lamps", "fade"]:
			material.set_shader_parameter(n, v)

	func set_flash(c: Color) -> void:
		material.set_shader_parameter("flash", c)

	func set_fade(a: float) -> void:
		material.set_shader_parameter("fade", a)
		if shadow_spr:
			shadow_spr.modulate.a = a

	func set_shadow(on: bool) -> void:
		if shadow_spr:
			shadow_spr.visible = on

	func place(iso, p: Vector2, z: float) -> void:
		position = iso.screen(p, z)
		z_index = iso.sort_z(p, z)
		if shadow_spr:
			shadow_spr.position = iso.screen(p, 0.0) + Vector2((offset.x + region_rect.size.x * 0.5) * scale.x, -1.0)
		if absf(z - foot_z) > 0.25:
			foot_z = z
			material.set_shader_parameter("foot_z", z)


var f                       # front.gd
var ride                    # ride.gd
var info: Dictionary = {}
var atlas: Texture2D
var normals: Texture2D
var men: Array = []         # araçtan savrulanlar
var look := 0
var told := {}


static func ready() -> bool:
	return FileAccess.file_exists(DIR + "raiders.json")


func setup(front, p_ride) -> void:
	f = front
	ride = p_ride


## Yola çıkarken: çizimler belleğe gelir; şehre varınca bırakılır.
func enter() -> void:
	if info.is_empty() and ready():
		info = JSON.parse_string(FileAccess.get_file_as_string(DIR + "raiders.json"))
		atlas = load(DIR + "raiders.webp")
		normals = load(DIR + "raiders_n.webp")


func leave() -> void:
	clear()
	info = {}
	atlas = null
	normals = null


func clear() -> void:
	for d in men:
		if is_instance_valid(d["v"]):
			d["v"].queue_free()
	men.clear()
	told.clear()


func wipe(z) -> void:
	if z.gd.has("plume"):
		f.fx.plume_stop(z.gd["plume"])
	for n in z.gd.get("nodes", []):
		if is_instance_valid(n):
			n.queue_free()
	z.gd["nodes"] = []


func _spr(tex: Texture2D, col: Color, scl: Vector2, zi: int, add: bool) -> Sprite2D:
	return f.fx._sprite(tex, Vector2.ZERO, zi, add, col, scl)


func _shadow(half: float, w: float) -> Sprite2D:
	var tex: Texture2D = f.fx.soft_tex
	var s := Sprite2D.new()
	s.texture = tex
	s.modulate = Color(0, 0, 0, 0.62)
	s.scale = Vector2(half * 2.75, w * 2.0) * 40.0 / tex.get_width()
	s.top_level = true
	s.z_index = -4091
	s.z_as_relative = false
	return s


## Yağmacı doğar: trenin arkasında, görüşün dışında.
func spawn(kind: String) -> void:
	var c: Dictionary = KINDS[kind]
	var looks: Array = (c["looks"] as Array).filter(func(n): return info.has(n))
	if looks.is_empty():
		return
	var z := Zombie.new()
	f.zid += 1
	z.id = f.zid
	z.veh = true
	z.kind = kind
	z.spec = {"hp": c["hp"], "speed": c["speed"], "r": c["r"], "mass": c["mass"], "dmg": c["hull"], "rate": 1.0, "reward": c["reward"], "armor": c["armor"], "fireproof": true}
	z.max_hp = float(c["hp"]) * f.data.night_hp(f.hard_n) / f.data.night_hp(8) * f.mercy_k
	z.hp = z.max_hp
	z.dmg = f.dmg_k * f.mercy_k
	z.dmg_def = f.data.night_dmg(f.hard_n, 0.3) * f.mercy_k
	z.r = f.m(c["r"])
	z.reward = c["reward"]
	z.state = "walk"
	z.speed = f.m(c["speed"]) * f.rng.randf_range(0.9, 1.1)
	look += 1
	var nm: String = looks[look % looks.size()]
	z.sheet = nm
	var v := View.new()
	v.size_k = c["size_k"]
	v.setup(info[nm], atlas, normals)
	f.actor_layer.add_child(v)
	v.shadow_spr = _shadow(c["half"], c["w"])
	v.add_child(v.shadow_spr)
	z.view = v
	var ln: float = _lane(kind)
	z.pos = Vector2(f.m(ride.FAR + float(c["half"]) + 1.0), f.m(ln))
	var q := {"c": c, "mode": "come", "lane": ln, "x": _goal_x(kind, ln), "hold": 0.0, "burst": 0, "cd": f.rng.randf_range(1.0, 2.0), "kick": 0.0, "duck": 0.0, "ph": f.rng.randf() * TAU,
		"ram": f.rng.randf_range(5.0, 9.0), "nodes": [], "dust": null, "yaw": 0.0}
	z.gd = q
	# far: camın parıltısı ve önüne düşen ışık
	var gl := _spr(f.fx.glow_tex, Color(1.0, 0.86, 0.62, 0.55), Vector2(0.5, 0.42), 0, true)
	var pool := _spr(f.fx.glow_tex, Color(1.0, 0.80, 0.55, 0.0), Vector2(5.4 + float(c["half"]) * 0.8, 1.35), -4089, true)
	q["glow"] = gl
	q["pool"] = pool
	q["nodes"].append_array([gl, pool])
	q["dust"] = _wheel_dust(c)
	q["nodes"].append(q["dust"])
	var a := AudioStreamPlayer2D.new()
	if ResourceLoader.exists("res://assets/sfx/%s.ogg" % c["loop"]):
		a.stream = f.game.sfx._loop(c["loop"])
	a.max_distance = 1000000.0
	a.attenuation = 0.0001
	a.panning_strength = 0.75
	a.bus = f.game.sfx.players2d[0].bus
	a.volume_db = -60.0
	a.pitch_scale = f.rng.randf_range(0.92, 1.08)
	f.actor_layer.add_child(a)
	if a.stream and not f.game.sfx.muted:
		a.play(f.rng.randf() * 2.0)
	q["snd"] = a
	q["nodes"].append(a)
	_place(z, 0.016)
	f.zombies.append(z)
	if not told.has(kind):
		told[kind] = true
		if not f.talk.shout("dresin" if kind == "dresin" else "yagmaci"):
			f.game.hud.toast("ZIRHLI DRESİN" if kind == "dresin" else "YAĞMACILAR GELİYOR", Color(1.0, 0.45, 0.32), 2.6)
	if kind == "dresin":
		f.game.sfx.play("truck_horn", -8.0, 0.03)


func _wheel_dust(c: Dictionary) -> CPUParticles2D:
	var wet: bool = f.weather in ["rain", "storm"]
	var p := CPUParticles2D.new()
	p.amount = int(lerpf(10.0, 20.0, f.fx.q)) if c["mass"] > 8.0 else int(lerpf(7.0, 13.0, f.fx.q))
	p.lifetime = 0.75 if wet else 1.25
	p.texture = f.fx.soft_tex if wet else f.fx.dust_texs[0]
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(6, 9.0 * float(c["w"]))
	p.direction = Vector2(1, -0.35)
	p.spread = 16.0
	p.initial_velocity_min = 70.0
	p.initial_velocity_max = 170.0
	p.gravity = Vector2(60, 90 if wet else -14)
	p.angle_max = 360.0
	p.scale_amount_min = 0.12 if wet else 0.20
	p.scale_amount_max = 0.26 if wet else 0.44
	var k: float = 0.55 if c["mass"] > 20.0 else 1.0
	var col: Color = f.fx._nightc(Color(0.62, 0.66, 0.72) if wet else Color(0.52, 0.46, 0.38))
	p.color_ramp = f.fx._grad([Color(col, 0.0), Color(col, (0.20 if wet else 0.34) * k), Color(col, 0.12 * k), Color(col, 0.0)], [0.0, 0.12, 0.5, 1.0])
	p.z_as_relative = false
	f.fx.top_layer.add_child(p)
	return p


func _lane(kind: String) -> float:
	var ls: Array = KINDS[kind]["lanes"]
	# en boş şerit
	var best: float = ls[0]
	var bn := 99.0
	for l in ls:
		var n: float = f.rng.randf() * 0.8 + (0.6 if float(l) < 0.0 else 0.0)
		for o in f.zombies:
			if o.veh and o.alive() and absf(float(o.gd["lane"]) - float(l)) < 1.0:
				n += 1.0
		if n < bn:
			bn = n
			best = l
	return best


func _goal_x(kind: String, ln: float) -> float:
	var t: float = ride.tail
	match kind:
		"dresin":
			return t + f.m(f.rng.randf_range(5.2, 8.0))
		"araba":
			return t + f.m(f.rng.randf_range(-3.0, 5.5))
	return t + f.m(f.rng.randf_range(-3.5, 6.0) if ln > 0.0 else f.rng.randf_range(1.5, 6.5))


# ------------------------------------------------------------------ her kare
func tick(z, dt: float) -> void:
	var q: Dictionary = z.gd
	var c: Dictionary = q["c"]
	if z.flash > 0.0:
		z.flash -= dt
		z.view.set_flash(Color(1.0, 0.86, 0.74, clampf(z.flash * 1.6, 0.0, 0.12)))
	else:
		z.view.set_flash(Color(1, 1, 1, 0))
	z.t += dt
	z.view.set_fade(minf(1.0, z.t / 0.5))
	_steer(z, q, c, dt)
	_shoot(z, q, c, dt)
	_place(z, dt)


func _steer(z, q: Dictionary, c: Dictionary, dt: float) -> void:
	var side: float = 1.0 if float(q["lane"]) >= 0.0 else -1.0
	var rail: bool = z.kind == "dresin"
	var goal := Vector2(q["x"], f.m(q["lane"]))
	match q["mode"]:
		"come":
			if absf(z.pos.x - goal.x) < f.m(1.2):
				q["mode"] = "pace"
				q["hold"] = f.rng.randf_range(2.0, 4.5)
		"pace":
			q["hold"] -= dt
			if q["hold"] <= 0.0:
				q["hold"] = f.rng.randf_range(2.2, 4.8)
				q["x"] = _goal_x(z.kind, q["lane"])
				if z.kind == "moto" and side > 0.0:
					q["lane"] = [5.1, 6.4, 7.8][f.rng.randi() % 3]
			q["ram"] -= dt
			if float(c["ram"]) > 0.0 and q["ram"] <= 0.0 and (rail or z.pos.x < ride.tail + f.m(1.0)):
				q["mode"] = "ram"
				q["hold"] = 4.0
				f._snd("truck_horn" if f.rng.randf() < 0.5 else "impact_hurda", z.pos, 0.0, -14.0, 0.1, 300)
		"ram":
			q["hold"] -= dt
			goal = Vector2(ride.tail + f.m(float(c["half"]) - 0.1), 0.0) if rail else Vector2(clampf(z.pos.x, ride.head + f.m(4.0), ride.tail - f.m(1.4)), side * (ride.w2 + f.m(float(c["w"]) - 0.1)))
			if (rail and z.pos.x < ride.tail + f.m(float(c["half"]) + 0.12)) or (not rail and absf(z.pos.y) < ride.w2 + f.m(float(c["w"]) + 0.12)):
				_ram(z, q, c, side, rail)
			elif q["hold"] <= 0.0:
				q["mode"] = "back"
				q["hold"] = 1.6
		"back":
			q["hold"] -= dt
			if q["hold"] <= 0.0:
				q["mode"] = "pace"
				q["ram"] = f.rng.randf_range(6.5, 11.0)
	if q["mode"] != "ram" and not rail:
		goal.y += f.m(0.22) * sin(z.t * 0.9 + float(q["ph"]))
	var d: Vector2 = goal - z.pos
	var top: float = z.speed * (1.0 if q["mode"] == "come" else (1.25 if q["mode"] == "ram" else 0.55))
	var want := Vector2(clampf(d.x * 1.3, -top, top * 0.8), clampf(d.y * 1.6, -f.m(1.9), f.m(1.9)))
	if rail:
		want.y = 0.0
	z.vel = z.vel.lerp(want, 1.0 - exp(-dt * (2.6 if q["mode"] == "ram" else 1.9)))
	z.pos += z.vel * dt
	# araçlar iç içe girmez, raydakiler dresinin altında kalır
	for o in f.zombies:
		if o == z or not o.alive():
			continue
		var r: Vector2 = o.pos - z.pos
		if o.veh:
			var lx: float = f.m(float(c["half"]) + float(o.gd["c"]["half"]) + 0.3)
			var ly: float = f.m(float(c["w"]) + float(o.gd["c"]["w"]) + 0.15)
			if absf(r.x) < lx and absf(r.y) < ly:
				z.pos.x -= (signf(r.x) if absf(r.x) > 1.0 else (1.0 if z.id > o.id else -1.0)) * f.m(1.3) * dt
				if not rail and not o.kind == "dresin":
					z.pos.y -= signf(r.y if absf(r.y) > 0.5 else 0.5 - float(z.id % 2)) * f.m(0.5) * dt
		elif absf(r.x) < f.m(float(c["half"]) + 0.1) and absf(r.y) < f.m(float(c["w"]) + 0.15) and o.z < f.m(0.5) and not ride.aboard(o.pos):
			if rail or z.vel.length() > f.m(1.6):
				var dir := Vector2(0.8, signf(r.y if r.y != 0.0 else 1.0) * 0.7).normalized()
				f.gore.hit(o.pos, o.z, 30.0, dir, 1.6)
				f._snd("hit_flesh", o.pos, 0.0, -5.0, 0.1, 80)
				if not f._hurt(o, 160.0 if rail else 70.0, dir) and not o.legless:
					f.zed.throw_z(o, dir, f.m(3.0), f.m(2.2))
			else:
				o.pos.y += signf(r.y if r.y != 0.0 else 1.0) * f.m(2.4) * dt


## Bindirme: araba vagonun böğrüne, dresin tamponuna vurur.
func _ram(z, q: Dictionary, c: Dictionary, side: float, rail: bool) -> void:
	q["mode"] = "back"
	q["hold"] = 1.8
	var at := Vector2(ride.tail, 0.0) if rail else Vector2(z.pos.x, side * ride.w2)
	ride.strike(float(c["ram"]) * z.dmg, at, f.m(0.8), "truck_crash" if rail else "impact_hurda")
	f.fx.shake(6.0 if rail else 4.5)
	f.game.prefs.buzz(60, 0.8)
	var sp: Vector2 = f.iso.screen(at, f.m(0.7))
	var zi: int = f.iso.sort_z(at, f.m(0.7)) + 40
	f.fx.scrape(sp, zi, Vector2(1, 0))
	f.fx.debris(sp, zi, "celik", 1.0)
	f._snd("impact_celik", at, 0.0, -2.0, 0.1, 60)
	if rail:
		z.vel.x = f.m(2.6)
	else:
		z.vel.y = side * f.m(2.4)
	# sarsıntı ayaktaki zombiyi vagondan düşürür
	for o in f.zombies:
		if not o.veh and o.alive() and (o.state == "climb" or ride.aboard(o.pos)) and absf(o.pos.x - at.x) < f.m(2.4) and f.rng.randf() < 0.5:
			f.zed.stumble(o)
	for d in f.defenders:
		if d.alive() and not d.is_hero and d.pos.distance_to(at) < f.m(3.0):
			f.talk.say(d, "vuruldum")
			break


# ------------------------------------------------------------------ ateş
func _shoot(z, q: Dictionary, c: Dictionary, dt: float) -> void:
	q["kick"] = maxf(0.0, float(q["kick"]) - dt)
	q["duck"] = maxf(0.0, float(q["duck"]) - dt)
	q["cd"] -= dt
	if z.pos.x > ride.tail + f.m(c["far"]) or f.gameover_t >= 0.0 or f.ending:
		return
	if q["cd"] > 0.0:
		return
	if q["burst"] <= 0:
		q["burst"] = f.rng.randi_range(c["burst"][0], c["burst"][1])
		q["who"] = _victim(z)
	q["burst"] -= 1
	q["cd"] = 1.0 / float(c["rate"]) * f.rng.randf_range(0.85, 1.2)
	q["kick"] = 0.055
	_shot(z, q, c)
	if q["burst"] <= 0:
		q["cd"] = f.rng.randf_range(c["rest"][0], c["rest"][1])
		q["duck"] = float(q["cd"]) - 0.35 if f.rng.randf() < 0.65 else 0.0


## Seri bir adama mı, vagona mı? Adamlar torbaların ardında: çoğu mermi saca, torbaya gider.
func _victim(_z):
	if f.rng.randf() > 0.34:
		return null
	var a: Array = f.defenders.filter(func(d): return d.alive() and d.view != null)
	return null if a.is_empty() else a[f.rng.randi() % a.size()]


func _shot(z, q: Dictionary, c: Dictionary) -> void:
	z.view.drive(1, q["yaw"])
	var mp: Vector2 = z.view.muzzle()
	var zi: int = z.view.z_index + 2
	var side: float = signf(z.pos.y) if absf(z.pos.y) > f.m(1.0) else 0.0
	var who = q.get("who")
	var tp: Vector2
	var at := Vector2.ZERO
	var h := 0.0
	if who != null and who.alive() and who.view != null:
		var ch = who.view.point("chest")
		tp = (ch if ch != null else f.iso.screen(who.pos, who.z + f.m(1.0))) + Vector2(f.rng.randf_range(-12, 12), f.rng.randf_range(-12, 12))
	else:
		who = null
		h = f.m(f.rng.randf_range(0.9, 2.3))
		at = Vector2(ride.tail, f.rng.randf_range(-0.8, 0.8) * ride.w2) if side == 0.0 else Vector2(clampf(z.pos.x + f.m(f.rng.randf_range(-4.5, 0.5)), ride.head, ride.tail), side * ride.w2)
		tp = f.iso.screen(at, h)
	var dir := (tp - mp).normalized()
	f.fx.muzzle(mp, dir, zi, c["snd"] == "mg", false)
	f._snd(c["snd"], z.pos, 0.0, -15.0, 0.08, 24)
	f.fx.tracer(mp, tp, zi, Color(1.0, 0.72, 0.42, 0.9), 1.0, 0.6)
	if who != null:
		if f.rng.randf() < 0.42 * (0.55 if who.is_hero else 1.0):
			f._hurt_def(who, float(c["crew"]) * z.dmg_def, z)
		else:      # torbaya, saca
			f.fx.sand(tp + Vector2(0, 10), who.view.z_index + 4)
			f._snd("impact_kum", who.pos, who.z, -14.0, 0.15, 60)
			ride.bar_ride.damage(0, float(c["hull"]) * z.dmg * 0.4)
	elif f.rng.randf() < 0.82:
		ride.strike(float(c["hull"]) * z.dmg, at, h)
	else:
		f.fx.ricochet(tp + Vector2(0, 24), dir, zi - 4)


# ------------------------------------------------------------------ yer, yön, ışık
func _place(z, dt: float) -> void:
	var q: Dictionary = z.gd
	var c: Dictionary = q["c"]
	var want := -rad_to_deg(atan2(z.vel.y, ride.SPEED * f.PM - z.vel.x))
	q["yaw"] = lerpf(q["yaw"], clampf(want * 1.15, -21.0, 21.0), 1.0 - exp(-dt * 7.0))
	var rail: bool = z.kind == "dresin"
	z.view.drive(1 if q["kick"] > 0.0 else (2 if q["duck"] > 0.0 else 0), 0.0 if rail else float(q["yaw"]))
	# yolun tümsekleri
	var b: float = (0.7 * sin(z.t * 13.0 + float(q["ph"])) + 0.5 * sin(z.t * 21.7)) * (0.5 if rail else (0.9 if z.kind == "araba" else 1.2))
	z.z = 0.0
	z.view.place(f.iso, z.pos, 0.0)
	z.view.position.y += b
	var half: float = f.m(c["half"])
	var nose: float = tan(deg_to_rad(float(q["yaw"]))) * -0.5736 if not rail else 0.0
	var foot: Vector2 = f.iso.screen(z.pos, 0.0)
	var gl: Sprite2D = q["glow"]
	var lh := {"moto": Vector2(-0.60, 0.90), "araba": Vector2(-1.0, 0.95), "dresin": Vector2(-0.60, 2.08)}[z.kind] as Vector2
	gl.position = foot + Vector2(lh.x * half, -f.m(lh.y) * f.iso.ce + b - lh.x * half * nose * -1.0)
	gl.z_index = z.view.z_index + 1
	gl.modulate.a = 0.16 + 0.44 * f.fx.night
	var pool: Sprite2D = q["pool"]
	pool.position = foot + Vector2(-half - f.m(3.1), 2.0 + (half + f.m(3.1)) * nose)
	pool.modulate.a = 0.40 * f.fx.night * (0.94 + 0.06 * sin(z.t * 31.0))
	var du: CPUParticles2D = q["dust"]
	du.position = foot + Vector2(half * 0.72, -2.0)
	du.z_index = z.view.z_index - 1
	var a: AudioStreamPlayer2D = q["snd"]
	a.global_position = z.view.position
	var dist: float = z.pos.distance_to(Vector2(ride.tail - f.m(3.0), 0.0)) / f.PM
	a.volume_db = float(c["db"]) - clampf((dist - 3.0) * 0.8, 0.0, 22.0)
	if q.has("plume") and is_instance_valid(q["plume"]):
		q["plume"].position = foot + Vector2(-half * 0.55 if z.kind == "araba" else half * 0.5, -f.m(1.0) * f.iso.ce)
		q["plume"].z_index = z.view.z_index + 3


# ------------------------------------------------------------------ isabet, hasar
## Araca isabet: kıvılcım, sac sesi; açıkta oturanlar da vurulur.
func spark(z, sp: Vector2, sdir: Vector2) -> void:
	f.fx.ricochet(sp, sdir, z.view.z_index + 3)
	f._snd("impact_hurda" if f.rng.randf() < 0.5 else "armor", z.pos, 0.0, -13.0, 0.14, 50)
	if z.kind == "moto" and f.rng.randf() < 0.35:
		f.gore.hit(z.pos, z.z, 48.0, sdir, 0.7)


func hurt(z, amount: float, dir: Vector2, show := true) -> bool:
	if not z.alive():
		return false
	z.hp -= amount
	if show:
		z.flash = 0.07
	var q: Dictionary = z.gd
	if z.kind != "moto" and z.hp < z.max_hp * 0.45 and not q.has("plume"):      # motor tütmeye başlar
		var p: CPUParticles2D = f.fx.plume(z.view.position, z.view.z_index + 3, 0.42, 0.42, 0.25)
		p.direction = Vector2(1, -0.7)
		p.gravity = Vector2(95, -10)
		q["plume"] = p
	if z.hp <= 0.0:
		_die(z, dir)
		return true
	return false


func _die(z, dir: Vector2) -> void:
	var q: Dictionary = z.gd
	z.state = "dead"
	z.dead_t = 0.0
	var gain := int(round(z.reward * (1.0 + 0.15 * f.lvl("malzeme"))))
	f.stats["kills"] += 1
	f.stats["scrap"] += gain
	f.stats["points"] += int(z.reward) * 10
	f.fx.popup(z.view.position + Vector2(0, -70), "+%d" % gain, Color(1.0, 0.82, 0.45), 17)
	q["y1"] = (signf(z.pos.y) if absf(z.pos.y) > 4.0 else 0.0) * f.m(f.rng.randf_range(0.6, 1.5))
	q["boom"] = f.rng.randf_range(0.5, 1.0) if z.kind == "araba" else (0.05 if z.kind == "dresin" else (0.35 if f.hit_how == "blast" or f.rng.randf() < 0.4 else -1.0))
	for k in ["glow", "pool", "dust", "snd"]:
		if q.has(k) and is_instance_valid(q[k]):
			if k == "dust":      # kayarken de toz kalkar; dead() durunca keser
				continue
			elif k == "snd":
				var tw: Tween = q[k].create_tween()
				tw.tween_property(q[k], "volume_db", -60.0, 0.5)
				tw.parallel().tween_property(q[k], "pitch_scale", 0.4, 0.5)
			else:
				q[k].visible = false
	z.view.param("lamps", 0.0)
	f._snd("truck_crash" if z.kind != "moto" else "moto_crash", z.pos, 0.0, -4.0 if z.kind != "moto" else -6.0, 0.08, 60)
	var i := 0
	for mn in info[z.sheet]["men"]:
		_throw(z, mn, dir, i)
		i += 1
	if z.kind == "dresin":
		f.talk.later(1.0, func(): f.talk.shout("devoldu"))
		f.stats["parts"] += 1
		f.fx.popup(z.view.position + Vector2(0, -100), "+%d TREN PARÇASI" % 1, Color(0.75, 0.9, 1.0), 16)
	elif f.rng.randf() < 0.5:
		f.talk.shout("helal")


## Enkaz: savrulur, kıvılcım saçar, yanar; tren uzaklaştıkça geride kalır.
func dead(z, dt: float) -> void:
	var q: Dictionary = z.gd
	var u: float = z.dead_t
	var go: float = (1.0 - exp(-u * 1.5)) * ride.SPEED * f.PM
	z.pos.x += (go + z.vel.x * exp(-u * 3.0)) * dt
	z.pos.y += float(q["y1"]) * exp(-u * 1.6) * 1.6 * dt
	var w: Array = info[z.sheet]["wreck"]
	var n: int = int(w[1]) - int(w[0])
	var dur: float = {"moto": 0.62, "araba": 1.15, "dresin": 9.0}[z.kind]
	z.view.show_cell(int(w[0]) + mini(n - 1, int(pow(u / dur, 0.8) * n)))
	z.view.place(f.iso, z.pos, 0.0)
	z.view.position.y -= absf(sin(minf(u / dur, 1.0) * PI * 2.0)) * (5.0 if z.kind == "moto" else 3.0) * maxf(0.0, 1.0 - u / dur)
	z.view.set_flash(Color(1, 1, 1, 0))
	var foot: Vector2 = f.iso.screen(z.pos, 0.0)
	var half: float = f.m(q["c"]["half"])
	q["sp"] = float(q.get("sp", 0.0)) - dt
	if u < dur * 1.5 and q["sp"] <= 0.0:
		q["sp"] = 0.055
		f.fx.scrape(foot + Vector2(f.rng.randf_range(-0.6, 0.6) * half, -2.0), z.view.z_index + 2, Vector2(1, 0))
	if is_instance_valid(q["dust"]):
		q["dust"].position = foot + Vector2(half * 0.3, -2.0)
		q["dust"].z_index = z.view.z_index - 1
		q["dust"].emitting = u < dur * 1.6
	if float(q["boom"]) >= 0.0 and u >= float(q["boom"]):
		q["boom"] = -1.0
		f.fx.explosion(z.pos, 0.0, f.m({"moto": 1.1, "araba": 1.9, "dresin": 2.6}[z.kind]), z.kind != "moto", true)
		f.game.sfx.play("explosion" if z.kind != "moto" else "explosion_small", -4.0 if z.kind != "moto" else -8.0, 0.08, 60)
		for o in f.zombies:      # yakıt patlaması yanındakileri de götürür
			if o != z and not o.veh and o.alive() and o.pos.distance_to(z.pos) < f.m(2.4) and not ride.aboard(o.pos):
				f._hurt(o, 140.0, (o.pos - z.pos).normalized())
		z.view.param("char_k", 0.55 if z.kind == "moto" else 0.8)
		q["fire"] = f.fx.fire(foot + Vector2(0, -10), z.view.z_index + 3, {"moto": 0.42, "araba": 0.62, "dresin": 0.74}[z.kind], null, {"as": "corpse" if z.kind == "moto" else "wreck", "at": Vector3(z.pos.x, z.pos.y, 0.0), "free": true})
		q["nodes"].append(q["fire"])
		if q.has("plume"):
			f.fx.plume_stop(q["plume"])
		q["plume"] = f.fx.plume(foot, z.view.z_index + 4, 0.35 if z.kind == "moto" else 0.75, 0.5, 0.8)
		q["plume"].direction = Vector2(0.4, -1)
		q["plume"].gravity = Vector2(20, -8)
	if q.has("fire") and is_instance_valid(q["fire"]):
		var hood := Vector2.ZERO      # açılan kaputun altı: araba dönerken onunla döner
		if z.kind == "araba":
			var a := deg_to_rad(lerpf(10.0, 70.0, minf(1.0, pow(u / dur, 0.8))))
			hood = -Vector2(cos(a), sin(a) * 0.5736) * half * 0.62
		q["fire"].position = foot + hood + Vector2(0.0, -f.m({"moto": 0.25, "araba": 0.62, "dresin": 0.9}[z.kind]))
		for pt in q["fire"].get_meta("parts"):
			if is_instance_valid(pt[0]):
				pt[0].z_index = z.view.z_index + 3 + int(pt[1])
		f.fx.flicker(q["fire"], f.t)
	if q.has("plume") and is_instance_valid(q["plume"]):
		q["plume"].position = foot + Vector2(-half * 0.3, -f.m(0.8))
	if z.pos.x > f.m(ride.FAR + 6.0):
		wipe(z)
		z.shredded = true


# ------------------------------------------------------------------ savrulanlar
func _throw(z, mn: Array, dir: Vector2, i: int) -> void:
	var v := View.new()
	v.setup(info[z.sheet], atlas, normals)
	f.actor_layer.add_child(v)
	v.shadow_spr = _shadow(0.42, 0.34)
	v.add_child(v.shadow_spr)
	v.show_cell(int(mn[2]))
	var p: Vector2 = z.pos - Vector2(mn[0], mn[1]) * f.PM
	var out := dir if dir != Vector2.ZERO else Vector2(1, 0)
	men.append({"v": v, "p": p, "c": int(mn[2]), "t": -0.03 * i, "z": f.m(0.5 if z.kind != "moto" else 0.0), "vel": Vector2(z.vel.x + f.m(f.rng.randf_range(1.6, 3.4)), (-1.0 if (i + z.id) % 2 == 0 else 1.0) * f.m(f.rng.randf_range(1.9, 3.0)) + out.y * f.m(0.6)), "hit": false})
	f.gore.hit(p, 0.0, 44.0, (out + Vector2(0.6, 0)).normalized(), 1.2)


func men_tick(dt: float) -> void:
	for i in range(men.size() - 1, -1, -1):
		var d: Dictionary = men[i]
		d["t"] += dt
		var u: float = maxf(0.0, d["t"])
		var fi := 0
		while fi < 7 and MAN_T[fi] < u * 1.05:
			fi += 1
		var gz: float = 0.0
		if ride.aboard(d["p"]):      # vagonun böğrüne savrulan aşağı kayar
			d["p"].y += (signf(d["p"].y) if d["p"].y != 0.0 else 1.0) * f.m(3.0) * dt
		d["z"] = maxf(gz, float(d["z"]) - f.m(1.6) * dt)
		var s := smoothstep(0.35, 1.0, u)
		d["p"] += (d["vel"] as Vector2) * (1.0 - s) * dt + Vector2(ride.SPEED * f.PM * s * dt, 0.0)
		var v: View = d["v"]
		v.show_cell(int(d["c"]) + fi)
		v.place(f.iso, d["p"], d["z"])
		if not d["hit"] and u > 0.62:
			d["hit"] = true
			f.fx.dust(v.position, v.z_index - 1, Color(0.46, 0.42, 0.36), 0.7, 0.7)
			f._snd("thump", d["p"], 0.0, -14.0, 0.2, 60)
			f.gore.pool(d["p"] + Vector2(8, 0), 0.0, 13.0)
		if u > 1.6:
			v.z_index -= 30
			f.bodies.append({"v": v, "x": d["p"].x, "y": d["p"].y, "out": -1.0})
			men.remove_at(i)
