## Özel geceler: aynı sokakta o geceye özgü bir olay (data.SPECIALS, hangi gece: data.special_of).
##   tramvay  tramvayın içinde sıkışmış sürü camları kırıp caddeye boşalır; erken davranıp içeride yakabilirsin
##   kamyon   frensiz kamyon caddeye dalar, savrulup yan yatar; kasasından zombiler çıkar, deposu patlar, gövdesi yolda kalır
##   sisdev   yoğun sis, az zombi ve tek bir dev: yaralandıkça sise karışır, başka yerden çıkar
##   yarali   caddenin ucundan gelen dört sivili siperin arkasına sağ ulaştır
extends RefCounted

const TRAM_A := Vector2(606, -268)            # tramvay gövdesi: iki uç, yarıçap (patlama ve ateş içeridekilere vurur)
const TRAM_B := Vector2(884, -268)
const TRAM_R := 54.0
const TRAM_OUT := [Vector2(640, -216), Vector2(668, -215), Vector2(700, -214), Vector2(730, -213), Vector2(762, -212), Vector2(800, -211)]      # kırılan yan camların önü
const TRUCK := "res://assets/fx/truck"
const COL_W := 26.0                           # yatan kamyon sütun sütun sıralanır: zombi önünden de arkasından da geçer
const GUESTS := ["guest1", "guest2", "guest3", "guest1"]
const GUEST_TONE := [Vector3(1, 1, 1), Vector3(1, 1, 1), Vector3(1, 1, 1), Vector3(0.74, 0.78, 0.92)]

var f                                         # front.gd
var kind := ""
var done := false                             # gecenin olayı bitti mi
var won := 0                                  # kurtarılan sivil / içeride yakılan zombi
var at := INF                                 # olayın zamanı (front.t)
var st := 0                                   # olayın evresi
var st_t := 0.0
var inside := 0                               # tramvayda ya da kasada bekleyen zombi
var inside0 := 0
var out_cd := 0.0
var kinds: Array = []                         # içeridekilerin türleri
var burn_acc := 0.0
var knock := 0.0
var guests: Array = []
var bars: Node2D
var boss = null
var hide_t := 0.0
var step_t := 0.0
var hides := 0
var tk := {}                                  # kamyon
var tk_meta := {}
var result: Array = []                        # sonuç ekranına satırlar


class Guest:
	extends RefCounted
	var pos := Vector2.ZERO
	var z := 0.0
	var hp := 100.0
	var max_hp := 100.0
	var state := "walk"          # walk, cower, over (siperi aşıyor), in (içeride), dead, gone
	var t := 0.0
	var anim := 0.0
	var speed := 40.0
	var lane := 0.0
	var view
	var face := Vector2(-1, 0)
	var x0 := 0.0
	var r := 10.0
	var cry := 2.0
	func alive() -> bool:
		return state != "dead" and state != "gone"
	func out() -> bool:          # zombilerin ulaşabileceği yerde
		return state == "walk" or state == "cower"


func setup(front) -> void:
	f = front
	bars = Node2D.new()
	bars.z_index = 4050
	bars.z_as_relative = false
	bars.draw.connect(_draw_bars)
	f.add_child(bars)


# ------------------------------------------------------------------ gece kurulurken
## Gecenin olayını seçer ve zombi planını ona göre değiştirir (sayfalar yüklenmeden önce çağrılır).
func plan(n: int, p: Array) -> Array:
	kind = f.data.special_of(n) if not f.game.state.get("final", false) else ""
	if OS.get_environment("ST_SPECIAL") != "":
		kind = OS.get_environment("ST_SPECIAL")
	done = kind == ""
	won = 0
	st = 0
	st_t = 0.0
	inside = 0
	kinds.clear()
	result.clear()
	burn_acc = 0.0
	hides = 0
	boss = null
	at = INF
	match kind:
		"tramvay", "kamyon":
			var i0 := int(p.size() * (0.36 if kind == "tramvay" else 0.3))
			at = p[i0][1] + 3.0
			inside = clampi(11 + n, 14, 26) if kind == "tramvay" else clampi(7 + n, 10, 20)
			# sayı artmaz: olaydan sonra gelecek hafif zombilerden bir bölümü içeride bekler
			var i := i0 + 4
			while i < p.size() and kinds.size() < inside:
				if String(p[i][0]) in ["walker", "runner", "crawler", "charred"] and i % 2 == 0:
					kinds.append(p[i][0])
					p.remove_at(i)
				else:
					i += 1
			inside = kinds.size()
			inside0 = inside
		"sisdev":
			# az zombi, seyrek; ortada tek dev
			var keep := []
			var tt := 2.0
			for i in p.size():
				if i % 5 < 2 and p[i][0] != "boss":
					keep.append([p[i][0], tt])
					tt += f.rng.randf_range(1.6, 3.6)
			var bi := mini(keep.size(), 9)
			keep.insert(bi, ["boss", keep[bi - 1][1] + 2.0])
			p = keep
		"yarali":
			at = p[int(p.size() * 0.24)][1] + 3.0
	if OS.get_environment("ST_SPECIAL") != "" and at < INF:
		at = 5.0
	return p


func weather(w: String) -> String:
	return "fog" if kind == "sisdev" else w


func sheets() -> Array:
	return ["guest1", "guest2", "guest3"] if kind == "yarali" else []


## Dev sayfası: sisteki dev her zaman aynı.
## Sisteki dev: 11. gecede dev, 18. gecede yol ustası, sonra sırayla.
func boss_sheet() -> String:
	return ["boss", "boss_rail", "boss_sea"][f.night_n / 7 - 1 if f.night_n < 21 else f.night_n % 3] if kind == "sisdev" else ""


## Saha kurulduktan sonra.
func begin() -> void:
	if kind == "kamyon":
		_truck_load()
	if kind == "sisdev":
		step_t = 7.0


func clear() -> void:
	for g in guests:
		if g.view and is_instance_valid(g.view):
			g.view.queue_free()
	guests.clear()
	if bars:
		bars.queue_redraw()
	for n in tk.get("nodes", []):
		if is_instance_valid(n):
			n.queue_free()
	tk.clear()
	boss = null


## Gecenin bitmesini bekleten iş var mı?
func busy() -> bool:
	return pending() > 0 or guests.any(func(g): return g.out() or g.state == "over") or (kind in ["tramvay", "kamyon"] and not done and st < 3) or (kind == "yarali" and st == 0)


## Henüz ortaya çıkmamış zombi sayısı.
func pending() -> int:
	return inside


# ------------------------------------------------------------------ her kare
func tick(dt: float) -> void:
	if kind == "":
		return
	st_t += dt
	match kind:
		"tramvay":
			_tram(dt)
		"kamyon":
			_truck(dt)
		"sisdev":
			_fog_giant(dt)
		"yarali":
			_guests(dt)


func _say(txt: String, col := Color(1.0, 0.72, 0.36), dur := 4.0) -> void:
	f.game.hud.toast(txt, col, dur)


func _next(s: int) -> void:
	st = s
	st_t = 0.0


## Olay zamanı: plan ilerledikçe ya da sahada kimse kalmayınca (beklemeden) başlar.
func _due() -> bool:
	return f.t > 6.0 + at or (f.t > 14.0 and f.plan_i >= f.plan.size() and f._alive_count() == 0)


## İçeriden çıkan zombi: f._spawn_one ile aynı kurallarla, verilen yerde.
func _emit(p: Vector2):
	var k: String = kinds.pop_back()
	inside = kinds.size()
	if not f.night_sheets.has(k):
		k = "walker"
	f._spawn_one(k)
	var z = f.zombies[-1]
	z.pos = p
	z.t = 0.6
	z.view.set_fade(1.0)
	z.lane_y = clampf(p.y + f.rng.randf_range(0.0, f.m(7.0)), f.g_by0 + f.m(0.6), f.g_by1 - f.m(0.6))
	z.state = "walk"
	z.face = Vector2(0.0, 1.0)
	return z


# ------------------------------------------------------------------ tramvay
func _tram(dt: float) -> void:
	match st:
		0:
			if _due():
				_next(1)
				_say("TRAMVAYIN İÇİNDE BİR ŞEY KIPIRDIYOR. Çıkmadan önce ateşe ver!")
				f._snd("growl", TRAM_A.lerp(TRAM_B, 0.4), 40.0, 2.0, 0.05, 10)
		1:      # içeriden vururlar: sac inler, camlardan toz dökülür
			knock -= dt
			if knock <= 0.0:
				knock = lerpf(0.62, 0.16, clampf(st_t / 7.5, 0.0, 1.0)) * f.rng.randf_range(0.7, 1.4)
				var q: Vector2 = TRAM_OUT[f.rng.randi() % 5]
				var sp: Vector2 = f.iso.screen(q, f.m(f.rng.randf_range(1.0, 1.7)))
				f._snd("impact_hurda" if f.rng.randf() < 0.6 else "thump", q, 40.0, -4.0, 0.18, 60)
				f.fx.dust(sp, f.iso.sort_z(q, 0.0) + 3, Color(0.42, 0.38, 0.33), 0.7, 0.55)
				if f.rng.randf() < 0.3:
					f._snd("moan" if f.rng.randf() < 0.5 else "growl", q, 40.0, -4.0, 0.1, 200)
			if inside <= 0:
				_next(3)
			elif st_t > 8.0:
				_next(2)
				out_cd = 0.0
				_say("CAMLAR KIRILDI: SÜRÜ BOŞALIYOR", Color(1.0, 0.45, 0.32), 2.8)
				f.game.sfx.play("roar_boss", -15.0, 0.15)
				for q in TRAM_OUT:
					_glass(q)
		2:      # camlardan dökülürler
			out_cd -= dt
			if out_cd <= 0.0 and inside > 0:
				out_cd = f.rng.randf_range(0.12, 0.5)
				var q: Vector2 = TRAM_OUT[f.rng.randi() % TRAM_OUT.size()] + Vector2(f.rng.randf_range(-9, 9), 0)
				var z = _emit(q)
				z.z = f.m(f.rng.randf_range(0.9, 1.2))
				f.zed.throw_z(z, Vector2(f.rng.randf_range(-0.45, 0.25), 1.0).normalized(), f.rng.randf_range(55, 120), f.rng.randf_range(20, 70))
				z.air_clip = "blast_f"
				z.air_deg = 90.0 + f.rng.randf_range(-20, 40)
				z.lie_t = f.rng.randf_range(0.25, 1.2)
				if f.rng.randf() < 0.5:
					f._snd("scream" if f.rng.randf() < 0.3 else "attack", q, 40.0, -8.0, 0.1, 120)
				if f.rng.randf() < 0.35:
					_glass(q)
			if inside <= 0 and st_t > 1.0:
				_next(3)
		3:
			done = true


func _glass(q: Vector2) -> void:
	var sp: Vector2 = f.iso.screen(q, f.m(1.3))
	var c: Color = f.fx._nightc(Color(0.75, 0.82, 0.84))
	f._snd("glass", q, 40.0, -5.0, 0.12, 70)
	f.fx._particles(sp, f.iso.sort_z(q, 0.0) + 8, 14, 0.8, f.fx.chip_tex, f.fx._grad([Color(c.r, c.g, c.b, 0.95), Color(c.r, c.g, c.b, 0.7), Color(c.r, c.g, c.b, 0.0)], [0.0, 0.8, 1.0]),
		Vector2(40, 190), Vector2(0.0, 0.2), 80, Vector2(0, 760), Vector2(0.08, 0.26))
	f.fx.dust(sp, f.iso.sort_z(q, 0.0) + 4, Color(0.42, 0.38, 0.33), 0.8, 0.8)


## Dışarı çıkmadan içeridekileri vur: patlama ya da ateş tramvaya / yatan kamyona değerse.
func _inside_at(p: Vector2, r: float) -> bool:
	if inside <= 0:
		return false
	if kind == "tramvay":
		return st in [1, 2] and Geometry2D.get_closest_point_to_segment(p, TRAM_A, TRAM_B).distance_to(p) < TRAM_R + r
	return kind == "kamyon" and st == 3 and tk.has("a") and Geometry2D.get_closest_point_to_segment(p, tk["a"], tk["b"]).distance_to(p) < f.m(1.2) + r


func _cull(k: int, p: Vector2) -> void:
	k = mini(k, inside)
	if k <= 0:
		return
	for i in k:
		var nm: String = kinds.pop_back()
		f.stats["kills"] += 1
		f.stats["burn"] += 1
		f.stats["scrap"] += int(f.data.ZOMBIES[nm]["reward"])
		f.stats["points"] += int(f.data.ZOMBIES[nm]["reward"]) * 10
	inside = kinds.size()
	won += k
	f.fx.popup(f.iso.screen(p, f.m(2.4)), "İÇERİDE %d ZOMBİ" % k, Color(1.0, 0.66, 0.3), 16, 36)
	f._snd("die", p, 30.0, -4.0, 0.2, 40)


## front._explode her patlamada çağırır.
func blast(p: Vector2, r: float, dmg: float) -> void:
	if kind == "" or dmg < 60.0 and kind != "kamyon":
		return
	if _inside_at(p, r * 0.4):
		_cull(int(ceil(inside0 * clampf(dmg / 800.0, 0.1, 0.34))), p)
	if kind == "kamyon" and st >= 2 and tk.has("tank") and not tk["burnt"] and p.distance_to(tk["tank"]) < r + f.m(1.2):
		_hit_tank(dmg)
	for g in guests:
		if g.out() and g.pos.distance_to(p) < r * 0.8:
			hurt_guest(g, dmg * 0.12)


## Yanan benzin gölü: her karede.
func fire(p: Vector2, r: float, dt: float) -> void:
	if kind == "":
		return
	if _inside_at(p, r):
		burn_acc += dt * 2.6
		if burn_acc >= 1.0:
			burn_acc -= 1.0
			_cull(1, p)
	if kind == "kamyon" and st >= 2 and tk.has("tank") and not tk["burnt"] and p.distance_to(tk["tank"]) < r + f.m(1.0):
		_hit_tank(70.0 * dt)
	for g in guests:
		if g.out() and g.pos.distance_to(p) < r:
			hurt_guest(g, 14.0 * dt)


# ------------------------------------------------------------------ kamyon
func _truck_load() -> void:
	if tk_meta.is_empty() and FileAccess.file_exists(TRUCK + ".json"):
		tk_meta = JSON.parse_string(FileAccess.get_file_as_string(TRUCK + ".json"))
	if tk_meta.is_empty():
		kind = ""
		done = true
		kinds.clear()
		inside = 0
		return
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/siper.gdshader")
	mat.set_shader_parameter("night_tex", load(TRUCK + "_n.png"))
	mat.set_shader_parameter("bias", 90.0)
	mat.set_shader_parameter("gain", 1.12)
	tk = {"nodes": [], "cols": [], "mat": mat, "tex": load(TRUCK + ".png"), "f": -1, "burnt": false, "hp": 130.0, "fires": [], "v": 0.0}
	var glow: Sprite2D = f.fx.lamp_glow(Vector2.ZERO, false)
	glow.visible = false
	tk["glow"] = glow
	tk["nodes"].append(glow)


## k. kareyi c merkezinde göster: her sütun kendi yer noktasına göre sıralanır.
func _truck_show(k: int, c: Vector2) -> void:
	var fr: Dictionary = tk_meta["frames"][k]
	var sc: float = tk_meta["scale"]
	var pth: Array = tk_meta["path"][k]
	var sp: Vector2 = f.iso.screen(c, f.height_at(c)) + Vector2(fr["off"][0], fr["off"][1])
	var w: float = fr["size"][0]
	var h: float = fr["size"][1]
	var nc := int(ceil(w / COL_W))
	var cols: Array = tk["cols"]
	while cols.size() < nc:
		var s := Sprite2D.new()
		s.texture = tk["tex"]
		s.region_enabled = true
		s.centered = false
		s.z_as_relative = false
		s.material = tk["mat"]
		s.scale = Vector2.ONE / sc
		f.actor_layer.add_child(s)
		cols.append(s)
		tk["nodes"].append(s)
	# gövdenin ekseni: yatarken merkez kuzeye kayar
	var hd := Vector2.from_angle(PI - deg_to_rad(float(pth[2])))
	var side: Vector2 = Vector2(-hd.y, hd.x) * (f.m(1.3) * clampf(float(pth[3]) / 90.0, 0.0, 1.0))
	var a: Vector2 = c + side + hd * f.m(3.3)
	var b: Vector2 = c + side - hd * f.m(3.3)
	var ua: float = f.iso.screen(a, 0.0).x
	var ub: float = f.iso.screen(b, 0.0).x
	for i in cols.size():
		var s: Sprite2D = cols[i]
		s.visible = i < nc
		if i >= nc:
			continue
		var x0 := i * COL_W
		var cw := minf(COL_W, w - x0)
		var g: Vector2 = a.lerp(b, clampf((sp.x + x0 + cw * 0.5 - ua) / (ub - ua), 0.0, 1.0))
		var gp: Vector2 = f.iso.screen(g, f.height_at(g))
		s.region_rect = Rect2(fr["rect"][0] + x0 * sc, fr["rect"][1], cw * sc, h * sc)
		s.position = gp
		s.offset = (sp + Vector2(x0, 0) - gp) * sc
		s.z_index = f.iso.sort_z(g, 0.0) + 1
	tk["f"] = k
	tk["a"] = a
	tk["b"] = b


func _truck(dt: float) -> void:
	if tk.is_empty():
		return
	var pth: Array = tk_meta["path"]
	var ts: Array = tk_meta["t"]
	var last := pth.size() - 2           # yatan son kare; sonuncusu yanmış hâli
	match st:
		0:
			if _due():
				_next(1)
				_say("FRENSİZ BİR KAMYON GELİYOR", Color(1.0, 0.6, 0.35), 3.0)
				f.game.sfx.play("truck_run", -3.0, 0.02)
		1:      # caddenin ucundan dalar
			var x0 := Vector2(pth[0][0], pth[0][1])
			var v := (Vector2(pth[1][0], pth[1][1]) - x0) / float(ts[1])
			var tt := st_t - 1.7
			if tt < -1.0:
				return
			if tt < 0.0:
				_truck_drive(0, x0 + v * tt, dt)
			else:
				_next(2)
				tk["snd"] = false
		2:      # savrulur, devrilir, sürüklenir
			var i := 0
			while i < last and st_t >= float(ts[i + 1]):
				i += 1
			var c := Vector2(pth[i][0], pth[i][1])
			if i < last:
				c = c.lerp(Vector2(pth[i + 1][0], pth[i + 1][1]), clampf((st_t - float(ts[i])) / (float(ts[i + 1]) - float(ts[i])), 0.0, 1.0))
			_truck_drive(i, c, dt)
			if not tk["snd"] and float(pth[i][3]) > 60.0:
				tk["snd"] = true
				f.game.sfx.play("truck_crash", 0.0, 0.02)
				f.game.prefs.buzz(260, 1.0)
				f.fx.shake(7.0)
				for j in 5:
					var q: Vector2 = tk["a"].lerp(tk["b"], j / 4.0)
					f.fx.dust(f.iso.screen(q, 6.0), f.iso.sort_z(q, 0.0) + 6, Color(0.42, 0.37, 0.31), 1.6, 1.9)
					f.fx.debris(f.iso.screen(q, 10.0), f.iso.sort_z(q, 0.0) + 8, "metal", 1.3)
				_glass(tk["a"])
			if i >= last:
				_truck_rest()
				_next(3)
				out_cd = 1.6
		3:      # kasadan sürünerek çıkarlar; motor yanar, sonunda depo patlar
			tk["glow"].visible = false
			out_cd -= dt
			if out_cd <= 0.0 and inside > 0:
				out_cd = f.rng.randf_range(0.3, 0.95)
				var q: Vector2 = tk["mouth"] + Vector2(f.rng.randf_range(4, 16), f.rng.randf_range(-24, 20))
				var z = _emit(q)
				z.face = (tk["out"] - tk["mouth"]).normalized()
				z.vel = z.face * 30.0
				f.zed.stumble(z, 0.42 * 1.6)
				z.dusted = true
				f._snd("climb" if f.rng.randf() < 0.5 else "impact_hurda", q, 8.0, -9.0, 0.15, 100)
				if f.rng.randf() < 0.4:
					f._snd("growl", q, 20.0, -7.0, 0.1, 150)
			if not tk["burnt"]:
				tk["fuse"] -= dt
				if tk["fuse"] <= 0.0:
					_truck_boom()
			_truck_fires(dt)
			if inside <= 0:
				done = true


func _truck_drive(k: int, c: Vector2, dt: float) -> void:
	var jolt := Vector2(0, sin(f.t * 41.0) * 0.9) if k < 4 else Vector2.ZERO
	_truck_show(k, c)
	for s in tk["cols"]:
		s.position += jolt
	var hd := Vector2.from_angle(PI - deg_to_rad(float(tk_meta["path"][k][2])))
	var gl: Sprite2D = tk["glow"]
	gl.visible = float(tk_meta["path"][k][3]) < 80.0
	gl.position = f.iso.screen(c + hd * f.m(4.6), 0.0)
	gl.modulate.a = 0.75
	# lastik dumanı, kıvılcım
	if f.rng.randf() < dt * 26.0:
		var q: Vector2 = c - hd * f.m(f.rng.randf_range(1.0, 3.2))
		f.fx.dust(f.iso.screen(q, 2.0), f.iso.sort_z(q, 0.0) - 2, Color(0.36, 0.34, 0.32), 1.0, 1.3)
	if k >= 7:
		var q2: Vector2 = tk["a"].lerp(tk["b"], f.rng.randf())
		f.fx.sparks(f.iso.screen(q2, 3.0), f.iso.sort_z(q2, 0.0) + 4, 1.4)
	_crush()
	# önüne çıkanı ezer
	for z in f.zombies:
		if z.alive() and z.kind != "boss" and Geometry2D.get_closest_point_to_segment(z.pos, tk["a"], tk["b"]).distance_to(z.pos) < f.m(1.15) + z.r:
			var dv: Vector2 = (hd * 1.4 + (z.pos - c).normalized()).normalized()
			if f._hurt(z, 900.0, dv):
				won += 1
			f.zed.blast(z, z.pos - dv * f.m(0.8), f.m(2.0), 1.4)
			f._snd("splat", z.pos, 10.0, -3.0, 0.1, 40)


func _truck_rest() -> void:
	var F: Dictionary = tk_meta["final"]
	var v2 := func(k: String) -> Vector2: return Vector2(F[k][0], F[k][1])
	tk["tank"] = v2.call("tank")
	tk["mouth"] = v2.call("mouth")
	tk["out"] = v2.call("out")
	tk["engine"] = v2.call("engine")
	tk["fuse"] = 17.0 if OS.get_environment("ST_FUSE") == "" else float(OS.get_environment("ST_FUSE"))
	for i in 6:      # yolda engel: zombiler çevresinden dolanır
		var q: Vector2 = tk["a"].lerp(tk["b"], i / 5.0)
		f.g_obs.append(Vector3(q.x, q.y, f.m(1.15)))
	_crush()
	_say("KASASI AÇILDI: İÇİ DOLU. Yakıt deposuna ateş edersen hepsi birden gider.", Color(1.0, 0.72, 0.36), 4.5)


## Altında kalan mayın ve variller patlar.
func _crush() -> void:
	for mn in f.mines:
		if mn["armed"] and _under(mn["p"]):
			mn["armed"] = false
			mn["spr"].visible = false
			f._explode(mn["p"], f.m(2.2), 160.0, true)
	for b in f.barrels:
		if b["spr"].visible and _under(b["p"]):
			f._explode_barrel(b)


func _under(p: Vector2) -> bool:
	return Geometry2D.get_closest_point_to_segment(p, tk["a"], tk["b"]).distance_to(p) < f.m(1.3)


func _truck_fires(_dt: float) -> void:
	var fires: Array = tk["fires"]
	if fires.is_empty() and st_t > 1.2:
		_truck_fire("engine", 0.42, "wreck", 34.0)
	for n in fires:
		if is_instance_valid(n):
			f.fx.flicker(n, f.t)


func _truck_fire(where: String, size: float, as_: String, z: float) -> void:
	var p: Vector2 = tk[where]
	var n: Node2D = f.fx.fire(f.iso.screen(p, z), f.iso.sort_z(p if where == "mouth" else tk["a"], 0.0) + 4, size, null, {"as": as_, "at": Vector3(p.x, p.y, z), "free": true})
	tk["fires"].append(n)
	tk["nodes"].append(n)


func _hit_tank(d: float) -> void:
	if tk["burnt"] or st < 3:
		return
	tk["hp"] -= d
	if tk["hp"] <= 0.0:
		_truck_boom()


## Yakıt deposu patlar: kasa ağzındakilerle içeridekiler de gider, gövde kararır.
func _truck_boom() -> void:
	if tk["burnt"]:
		return
	tk["burnt"] = true
	var p: Vector2 = tk["tank"]
	_cull(int(ceil(inside * 0.75)), tk["mouth"])
	f._explode(p, f.m(3.8), 260.0, true, true)
	f.game.sfx.play("explosion", 0.0, 0.05)
	f._fire_area(p + Vector2(f.m(0.6), f.m(1.7)), f.m(1.8), 9.0, 30.0)
	_truck_show(tk_meta["path"].size() - 1, Vector2(tk_meta["path"][-1][0], tk_meta["path"][-1][1]))
	_truck_fire("tank", 0.62, "wreck", 26.0)
	_truck_fire("mouth", 0.7, "drum", 14.0)


## Kahramanın nişanı yatan kamyonun deposunda mı? (front._hero_fire: varil gibi vurulur)
func tank_at(aim: Vector2, r: float) -> Variant:
	if kind != "kamyon" or st != 3 or tk.is_empty() or tk["burnt"] or st_t < 1.0:
		return null
	return tk["tank"] if (tk["tank"] as Vector2).distance_to(aim) < r else null


# ------------------------------------------------------------------ sisteki dev
func _fog_giant(dt: float) -> void:
	step_t -= dt
	match st:
		0:      # önce sesi gelir
			if step_t <= 0.0:
				step_t = 1.5
				var far := Vector2(f.g_quay, 0.0)
				f._snd("giant_step", far, 0.0, -2.0, 0.06, 100)
				if st_t > 5.0:
					f.fx.shake(0.8)
			if st_t > 9.0 and hides == 0:
				hides = 1
				_say("SİSİN İÇİNDE BİR ŞEY YÜRÜYOR", Color(0.86, 0.88, 0.92), 4.0)
			for z in f.zombies:
				if z.kind == "boss" and z.alive():
					boss = z
					hides = 0
					_next(1)
					break
		1:      # görünür: canı düşünce sise karışır
			if boss == null or not boss.alive():
				_next(4)
				return
			_steps(dt, 0.0)
			var q: float = boss.hp / boss.max_hp
			if hides < 2 and q < [0.68, 0.36][hides] and boss.state == "walk" and boss.act == "" and boss.charge == "":
				hides += 1
				boss.hid = true
				boss.target_def = null
				hide_t = 0.0
				_next(2)
				f._snd("roar_boss", boss.pos, 40.0, 0.0, 0.05, 10)
				_say("SİSE KARIŞTI. Ayak seslerini dinle.", Color(0.86, 0.88, 0.92), 3.6)
		2:      # yok olur
			boss.view.set_fade(clampf(1.0 - st_t / 1.1, 0.0, 1.0))
			boss.view.set_shadow(st_t < 0.6)
			if st_t < 1.2 and f.rng.randf() < dt * 16.0:
				f.fx.dust(boss.view.position + Vector2(f.rng.randf_range(-22, 22), f.rng.randf_range(-70, 0)), boss.view.z_index + 2, Color(0.6, 0.63, 0.68), 0.8, 2.6)
			if st_t > 1.2:
				# yolun başka bir yerinden, en az dört metre öteden ve biraz geriden çıkar
				var bp: Vector2 = boss.pos
				for i in 24:
					var q := Vector2(minf(boss.pos.x + f.m(f.rng.randf_range(1.0, 4.0)), f.g_quay - f.m(2.0)), f.rng.randf_range(f.g_ry0 + f.m(1.2), f.g_ry1 - f.m(0.8)))
					var free_ := true
					for o in f.g_obs:
						free_ = free_ and Vector2(o.x, o.y).distance_to(q) > o.z + f.m(1.4)
					if free_:
						bp = q
						if absf(q.y - boss.pos.y) > f.m(4.0):
							break
				boss.pos = bp
				var y: float = bp.y
				boss.lane_y = y
				_next(3)
				step_t = 0.6
		3:      # yalnız ayak sesi, sonra koşarak döner
			_steps(dt, -2.0)
			if st_t > 4.2:
				boss.hid = false
				boss.view.set_shadow(true)
				boss.view.set_fade(1.0)
				boss.frenzy = 7.0
				f._snd("roar_boss", boss.pos, 40.0, 0.0, 0.05, 10)
				f.fx.dust(boss.view.position, boss.view.z_index + 1, Color(0.6, 0.63, 0.68), 2.0, 2.6)
				_next(1)
		4:
			if not done:
				done = true
				won = 1
				f.stats["parts"] += 1
				result.append("Sisteki dev devrildi: +1 tren parçası.")


func _steps(_dt: float, db: float) -> void:
	if step_t <= 0.0 and boss and (boss.vel.length() > 6.0 or boss.hid):
		step_t = 0.72 if boss.frenzy > 0.0 else 1.05
		f._snd("giant_step", boss.pos, 0.0, db, 0.07, 100)
		if not boss.hid:
			f.fx.dust(f.iso.screen(boss.pos, boss.z), boss.view.z_index - 1, Color(0.42, 0.38, 0.33), 0.5, 1.0)


## Dev sisin içinde mi? O sırada görünmez, vurulmaz, yürümez.
func hidden(z) -> bool:
	return z.hid


# ------------------------------------------------------------------ yaralı grubu
func _guests(dt: float) -> void:
	if st == 0:
		if not _due():
			return
		_next(1)
		_say("CADDENİN UCUNDA YARALILAR VAR. Siperin arkasına sağ ulaştır!", Color(0.75, 0.9, 1.0), 5.0)
		f.game.sfx.play("whistle", -10.0, 0.05)
		for i in GUESTS.size():
			_add_guest(i)
	for g in guests:
		_guest(g, dt)
	bars.queue_redraw()
	if st == 1 and not guests.is_empty() and not guests.any(func(q): return q.out() or q.state == "over"):
		_next(2)
		done = true
		var n: int = guests.size()
		if won <= 0:
			_say("KİMSE KURTULAMADI", Color(1.0, 0.45, 0.35), 3.5)
			result.append("Yaralı gruptan kimse gara ulaşamadı.")
			return
		var gain: int = won * (18 + 3 * f.night_n)
		f.stats["scrap"] += gain
		result.append("Yaralı gruptan %d / %d kişi gara ulaştı: +%d hurda." % [won, n, gain])
		f.game.state["meds"] = int(f.game.state.get("meds", 0)) + (2 if won == n else 1)
		result.append("Yanlarındaki çantadan ilaç çıktı: +%d ilaç." % (2 if won == n else 1))
		if won == n:
			f.stats["parts"] += 1
		_say("%d KİŞİ GARDA   +%d hurda  +%d ilaç%s" % [won, gain, 2 if won == n else 1, "  +1 tren parçası" if won == n else ""], Color(0.62, 0.86, 0.42), 4.0)


func _add_guest(i: int) -> void:
	var g := Guest.new()
	var nm: String = GUESTS[i]
	if not f.HumanLib.Sheet.exists(nm):
		return
	g.pos = Vector2(f.g_quay - f.m(0.3) - i * f.m(0.2), f.m([-1.1, 0.3, 1.6, 0.9][i]))
	g.t = -i * 0.9                      # peş peşe çıkarlar
	g.lane = f.m([-2.2, -0.6, 2.4, 1.0][i])
	g.speed = f.m([1.0, 1.22, 1.08, 0.94][i])
	g.max_hp = 90.0 + 9.0 * f.night_n
	g.hp = g.max_hp
	g.view = f._new_view(nm)
	g.view.set_fade(0.0)
	g.view.param("tone", GUEST_TONE[i])
	g.view.param("min_light", 0.56)
	g.view.param("rim", 0.4)
	guests.append(g)


## Yakındaki zombi sivile yönelir (front._update_zombie "walk"): hedefi döndürür.
func bait(z) -> Variant:
	var best = null
	var bd: float = f.m(3.4)
	for g in guests:
		if g.out() and g.t > 0.5:
			var d: float = g.pos.distance_to(z.pos)
			if d < bd:
				bd = d
				best = g
	return best


func hurt_guest(g, amount: float) -> void:
	if not g.out():
		return
	g.hp -= amount
	if g.cry <= 0.0:
		g.cry = 1.6
		f._snd("scream", g.pos, 40.0, -7.0, 0.2, 300)
	if amount > 3.0:
		f.gore.hit(g.pos, g.z, 40.0, Vector2(-1, 0), 0.7)
	if g.hp <= 0.0:
		g.state = "dead"
		g.t = 0.0
		f._snd("die", g.pos, 20.0, -4.0, 0.2, 40)
		f.fx.popup(f.iso.screen(g.pos, 0.0) + Vector2(0, -70), "ÖLDÜ", Color(1.0, 0.4, 0.3), 15, 30)
		f.gore.stain("pool", g.pos, g.z, 40.0, INF, 6.0)


func _guest(g, dt: float) -> void:
	g.t += dt
	g.cry -= dt
	if g.t < 0.0:
		return
	var v = g.view
	v.tick(dt)
	var bx: float = f.g_bx
	match g.state:
		"walk", "cower":
			v.set_fade(clampf(g.t / 0.7, 0.0, 1.0))
			var near := INF
			for z in f.zombies:
				if z.alive() and not z.hid:
					near = minf(near, z.pos.distance_to(g.pos) - z.r)
			if g.state == "walk" and near < f.m(0.75) and g.cry < 1.2:
				g.state = "cower"
				g.x0 = f.t
			elif g.state == "cower" and (near > f.m(1.5) or f.t - g.x0 > 2.4):
				g.state = "walk"
				g.cry = 3.4          # çömelip kalmaz: bir süre sonra yine koşar
			if g.state == "cower":
				g.anim += dt * 5.0
				v.pose("cower", g.anim, 180.0, 0.18)
			else:
				var hurry := 1.28 if near < f.m(4.0) else 1.0
				var to: Vector2 = Vector2(bx + f.m(0.9), g.lane) - g.pos
				if g.pos.x > bx + f.m(3.0):
					to = Vector2(-f.m(3.0), g.lane - g.pos.y)
				var dv: Vector2 = to.normalized()
				for o in f.g_obs:
					var rel: Vector2 = g.pos - Vector2(o.x, o.y)
					var lim: float = o.z + f.m(0.9)
					if rel.length() < lim:
						var tg := Vector2(-rel.y, rel.x).normalized()
						dv += rel.normalized() * 0.8 + (tg if tg.dot(dv) > 0.0 else -tg) * 0.9
				g.face = g.face.lerp(dv.normalized(), minf(1.0, dt * 4.0)).normalized()
				var mv: float = g.speed * hurry * dt
				g.pos += g.face * mv
				g.pos.y = clampf(g.pos.y, f.g_by0 + 12.0, f.g_by1 - 12.0)
				g.z = f.height_at(g.pos)
				var c: Dictionary = v.sh.clips["walk"]
				var stride: float = float(c.get("stride", 0.8)) * f.PM
				g.anim += mv / stride * float(c["n"])
				v.pose("walk", g.anim, rad_to_deg(g.face.angle()), 0.12)
				if g.pos.x < bx + f.m(1.0) and absf(g.pos.y - g.lane) < f.m(0.8):
					g.state = "over"
					g.t = 0.0
					g.x0 = g.pos.x
		"over":      # siperin üstünden içeri alınır
			var e: float = clampf(g.t / 1.5, 0.0, 1.0)
			g.pos.x = lerpf(g.x0, bx - f.m(1.1), smoothstep(0.0, 1.0, e))
			g.z = f.height_at(g.pos) + sin(e * PI) * f.m(1.0 + 0.12 * f.bar.tier)
			g.anim += dt * 11.0
			v.pose("walk", g.anim, 180.0, 0.12)
			if e >= 1.0:
				g.state = "in"
				g.t = 0.0
				won += 1
				g.z = f.height_at(g.pos)
				f.fx.popup(f.iso.screen(g.pos, 0.0) + Vector2(0, -74), "KURTULDU", Color(0.62, 0.9, 0.5), 16, 34)
				f.game.sfx.play("scrap", -8.0, 0.05)
		"in":      # avludan gara doğru yürür, gözden kaybolur
			var mv2: float = g.speed * dt
			var tg := Vector2(f.g_xt + f.m(0.5), f.m(1.2) if g.pos.y > 0.0 else -f.m(0.8))
			var d2: Vector2 = (tg - g.pos).normalized()
			g.pos += d2 * mv2
			g.z = f.height_at(g.pos)
			g.anim += mv2 / (0.8 * f.PM) * 12.0
			v.pose("walk", g.anim, rad_to_deg(d2.angle()), 0.12)
			v.set_fade(clampf(1.0 - (g.t - 2.2) / 0.9, 0.0, 1.0))
			if g.t > 3.2:
				g.state = "gone"
				v.visible = false
				v.set_shadow(false)
		"dead":
			v.pose("die", minf(g.t / 0.95 * 7.0, 7.0), rad_to_deg(g.face.angle()), 0.08)
			v.z_index = f.iso.sort_z(g.pos, g.z) - 30
			return
		"gone":
			return
	v.place(f.iso, g.pos, g.z)


func _draw_bars() -> void:
	for g in guests:
		if not g.out() or g.t < 0.4:
			continue
		var p: Vector2 = f.iso.screen(g.pos, g.z) + Vector2(-15, -84)
		var k: float = clampf(g.hp / g.max_hp, 0.0, 1.0)
		bars.draw_rect(Rect2(p - Vector2(1, 1), Vector2(32, 6)), Color(0, 0, 0, 0.62))
		bars.draw_rect(Rect2(p, Vector2(30.0 * k, 4)), Color(0.45, 0.78, 0.95) if k > 0.4 else Color(0.95, 0.45, 0.3))
