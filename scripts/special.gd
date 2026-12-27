## Özel geceler: aynı sokakta o geceye özgü bir olay (data.SPECIALS, hangi gece: data.special_of).
##   tramvay  tramvayın içinde sıkışmış sürü camları kırıp caddeye boşalır; erken davranıp içeride yakabilirsin
##   kamyon   frensiz kamyon caddeye dalar, savrulup yan yatar; kasasından zombiler çıkar, deposu patlar, gövdesi yolda kalır
##   sisdev   yoğun sis, az zombi ve tek bir dev: yaralandıkça sise karışır, başka yerden çıkar
##   yarali   caddenin ucundan gelen dört sivili siperin arkasına sağ ulaştır
## Bunlardan ayrı olarak, garda boş yatak varken geceleri biri caddeden gara koşar (run_*): geçitten sağ girerse silahını
## alıp boş mevziye geçer ve ekibe katılır. Oyun kahraman yalnızken başlar; camdaki nişancı da böyle gelir.
extends RefCounted

const TRAM_A := Vector2(606, -268)            # tramvay gövdesi: iki uç, yarıçap (patlama ve ateş içeridekilere vurur)
const TRAM_B := Vector2(884, -268)
const TRAM_R := 54.0
const TRAM_OUT := [Vector2(640, -216), Vector2(668, -215), Vector2(700, -214), Vector2(730, -213), Vector2(762, -212), Vector2(800, -211)]      # kırılan yan camların önü
const TRUCK := "res://assets/fx/truck"
const SPILL := "res://assets/fx/spill"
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
var run_at := INF                             # koşarak gelecek olanlar: zamanı, evresi, kimler
var run_st := 0
var runners: Array = []
var joined: Array = []                        # bu gece içeri girenlerin adları
var perch_in := false                         # bu gelen nişancı camdaki yerini aldı
var tk := {}                                  # kamyon
var spill_meta: Dictionary = {}
var tk_meta := {}
var result: Array = []                        # sonuç ekranına satırlar
var tram                                      # tramvayın camları ve içeridekiler (tram.gd)


class Guest:
	extends RefCounted
	var pos := Vector2.ZERO
	var z := 0.0
	var hp := 100.0
	var max_hp := 100.0
	var state := "walk"          # walk, cower, wait (kapının açılmasını bekler), pass (geçitte), in (avludan gara), dead, gone
	var t := 0.0
	var anim := 0.0
	var speed := 40.0
	var lane := 0.0
	var view
	var face := Vector2(-1, 0)
	var x0 := 0.0
	var r := 10.0
	var cry := 2.0
	var leg := 0
	var d = null                 # koşarak gelen: siperde yerini alacak savunmacı (defender.gd)
	var go := "walk"             # yürüyüş ve siniş klipleri
	var low := "cower"
	func alive() -> bool:
		return state != "dead" and state != "gone"
	func out() -> bool:          # zombilerin ulaşabileceği yerde
		return state == "walk" or state == "cower" or state == "wait" or state == "pass"


func setup(front) -> void:
	f = front
	tram = preload("res://scripts/tram.gd").new()
	tram.setup(f)
	f.fx.boom.over = over_truck
	bars = Node2D.new()
	bars.z_index = 4050
	bars.z_as_relative = false
	bars.draw.connect(_draw_bars)
	f.add_child(bars)


# ------------------------------------------------------------------ gece kurulurken
## Gecenin olayını seçer ve zombi planını ona göre değiştirir (sayfalar yüklenmeden önce çağrılır).
## Yol savaşı: şehrin özel gecesi ve sokaktan koşanı yoktur.
func off() -> void:
	kind = ""
	kinds.clear()
	runners.clear()
	inside = 0
	perch_in = false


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
	_plan_runners(n, p)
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


## İlk gece kahraman yalnızdır. Sonraki gecelerde garda boş yatak varsa biri gelir; üçüncü geceden sonra önce camdaki nişancı.
func _plan_runners(n: int, p: Array) -> void:
	run_at = INF
	run_st = 0
	runners.clear()
	joined.clear()
	perch_in = false
	var g = f.game
	if (n == 1 and OS.get_environment("ST_RUN") == "") or kind == "yarali" or g.endless.on() or g.state.get("final", false) or p.is_empty():
		return
	var room: int = g.capacity() - g.crew().size()
	if n >= 3 and not g.state.get("perch", true):
		runners.append(g.perch_member())
	elif room > 0:
		for i in mini(room, 1 if n < 5 else 2):
			runners.append(g._new_member(int(g.state.get("crew_seq", 0))))
	if not runners.is_empty():
		run_at = p[int(p.size() * 0.38)][1] + 2.0
	if OS.get_environment("ST_RUN") != "":
		run_at = 4.0


func weather(w: String) -> String:
	return "fog" if kind == "sisdev" else w


func sheets() -> Array:
	var a: Array = ["guest1", "guest2", "guest3"] if kind == "yarali" else []
	for c in runners:
		a.append(f.game.sheet_name(c["body"], c["weapon"]))
	return a


## Dev sayfası: sisteki dev her zaman aynı.
## Sisteki dev: 11. gecede dev, 18. gecede yol ustası, sonra sırayla.
func boss_sheet() -> String:
	if kind != "sisdev":
		return ""
	return f.data.C.get("fog_boss", ["boss", "boss_rail", "boss_sea"][clampi(f.night_n / 7 - 1, 0, 2) if f.night_n < 21 else f.night_n % 3])


## Saha kurulduktan sonra.
func begin() -> void:
	tram.show(f.game.state, f.night_n)
	if kind == "kamyon":
		_truck_load()
	if kind == "sisdev":
		step_t = 7.0


func clear() -> void:
	tram.drop()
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
	return pending() > 0 or guests.any(func(g): return g.out()) or (run_st == 0 and not runners.is_empty()) or (kind in ["tramvay", "kamyon"] and not done and st < 3) or (kind == "yarali" and st == 0)


## Henüz ortaya çıkmamış zombi sayısı.
func pending() -> int:
	return inside


# ------------------------------------------------------------------ her kare
func tick(dt: float) -> void:
	if not runners.is_empty() and run_st < 2:
		_runners(dt)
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
				tram.gather(kinds)
				f._snd("growl", TRAM_A.lerp(TRAM_B, 0.4), 40.0, 2.0, 0.05, 10)
		1:      # içeriden vururlar: sac inler, camlardan toz dökülür
			knock -= dt
			tram.tick(dt, inside)
			if knock <= 0.0:
				knock = lerpf(0.62, 0.16, clampf(st_t / 7.5, 0.0, 1.0)) * f.rng.randf_range(0.7, 1.4)
				var q: Vector2 = tram.front_of(tram.knock(clampf(st_t / 7.5, 0.0, 1.0)))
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
				_say("CAMLAR KIRILDI: SÜRÜ BOŞALIYOR" if tram.mask != 0 else "SÜRÜ TRAMVAYDAN BOŞALIYOR", Color(1.0, 0.45, 0.32), 2.8)
				f.game.sfx.play("roar_boss", -15.0, 0.15)
				for i in tram.N:
					if tram.smash(i):
						_glass(tram.front_of(i, 0.15))
		2:      # camlardan dökülürler
			out_cd -= dt
			tram.tick(dt, inside)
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
			if inside <= 0 and st_t > 1.0:
				_next(3)
		3:
			tram.tick(dt, 0)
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
	f.fx.popup(f.iso.screen(p, f.m(2.4)), "İÇERİDE %d LEŞ" % k, Color(1.0, 0.66, 0.3), 16, 36)
	f._snd("die", p, 30.0, -4.0, 0.2, 40)


## front._explode her patlamada çağırır.
func blast(p: Vector2, r: float, dmg: float) -> void:
	for i in tram.blast(p, r):
		_glass(tram.front_of(i, 0.15))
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
	if not tk_meta.has("rest"):
		tk_meta = {}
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
	tk = {"nodes": [], "cols": [], "mat": mat, "tex": load(TRUCK + ".png"), "f": -1, "burnt": false, "hp": 130.0, "fires": [], "v": 0.0,
		"items": [], "skids": [], "skid_t": 0.0, "spin": 22.0, "ang": 0.0, "steam": 0.0}
	spill_meta = JSON.parse_string(FileAccess.get_file_as_string(SPILL + ".json"))
	tk["spill"] = load(SPILL + ".png")
	tk["lamps"] = []
	for i in 2:
		var g: Sprite2D = f.fx.lamp_glow(Vector2.ZERO, false)
		g.visible = false
		g.scale = Vector2(0.24, 0.24)
		tk["lamps"].append(g)
		tk["nodes"].append(g)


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
	var last := int(tk_meta["rest"])           # yatan son kare; ardından dönen tekerlek kareleri ve yanmış hâli
	_items(dt)
	match st:
		0:
			if _due():
				_next(1)
				_say("FRENSİZ BİR KAMYON GELİYOR", Color(1.0, 0.6, 0.35), 3.0)
				f.game.sfx.play("truck_run", -3.0, 0.02)
		1:      # caddenin ucundan dalar; farları önce sisin içinde büyür
			var x0 := Vector2(pth[0][0], pth[0][1])
			var v := (Vector2(pth[1][0], pth[1][1]) - x0) / float(ts[1])
			var tt := st_t - 2.5
			if tt < -1.15:
				return
			if tt < 0.0:
				_truck_drive(int(st_t * 24.0) % 2, x0 + v * tt, dt)
			else:
				_next(2)
				tk["snd"] = false
				f.game.sfx.play("truck_skid", -5.0, 0.03)
		2:      # savrulur, devrilir, sürüklenir
			var i := 0
			while i < last and st_t >= float(ts[i + 1]):
				i += 1
			var c := Vector2(pth[i][0], pth[i][1])
			if i < last:
				c = c.lerp(Vector2(pth[i + 1][0], pth[i + 1][1]), clampf((st_t - float(ts[i])) / (float(ts[i + 1]) - float(ts[i])), 0.0, 1.0))
			_truck_drive(i, c, dt)
			_skid(c, float(pth[i][2]), float(pth[i][3]), i >= last)
			if not tk["snd"] and st_t >= float(tk_meta["hit"]):
				tk["snd"] = true
				_truck_hit(c, float(pth[i][2]))
			if i >= last:
				_truck_rest()
				_next(3)
				out_cd = 1.6
		3:      # kasadan sürünerek çıkarlar; motor yanar, sonunda depo patlar
			_truck_settle(dt)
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


## Kamyonun kendi ekseninde bir nokta (metre: ileri, sağ) -> yer noktası. Gövde sağ alt kenarının üstüne yatar.
func _tk_at(c: Vector2, yaw: float, ahead: float, right: float) -> Vector2:
	var hd := Vector2.from_angle(PI - deg_to_rad(yaw))
	return c + hd * f.m(ahead) + Vector2(-hd.y, hd.x) * f.m(right)


## Farlar: camda küçük parıltı, öndeki yolda hüzme. Gövde sağ alt kenarı üstünde döndükçe lambalar da onunla döner. e: parlaklık 0..1
func _truck_lamps(c: Vector2, yaw: float, roll: float, e: float) -> void:
	var ph := deg_to_rad(roll)
	for i in 2:
		var l: float = [2.05, 0.4][i]
		var p := _tk_at(c, yaw, 3.62, 1.22 - l * cos(ph) + 0.92 * sin(ph))
		var g: Sprite2D = tk["lamps"][i]
		g.visible = e > 0.02
		g.position = f.iso.screen(p, f.height_at(p) + f.m(l * sin(ph) + 0.92 * cos(ph)))
		g.modulate.a = [0.8, 0.5][i] * e
	if e > 0.02:
		for q in [[5.6, 70.0, 1.0], [8.4, 110.0, 0.7], [12.0, 145.0, 0.4]]:
			var gp := _tk_at(c, yaw, q[0], 0.0)
			var sp: Vector2 = f.iso.screen(gp, f.height_at(gp))
			f.fx.boom.steady.append(Vector4(sp.x, sp.y, q[1], q[2] * e * (1.0 if roll < 40.0 else 0.6)))


func _truck_drive(k: int, c: Vector2, dt: float) -> void:
	var yaw := float(tk_meta["path"][k][2])
	var roll := float(tk_meta["path"][k][3])
	var jolt := Vector2(0, sin(f.t * 41.0) * 0.9) if k < 2 else Vector2.ZERO
	_truck_show(k, c)
	for s in tk["cols"]:
		s.position += jolt
	var hd := Vector2.from_angle(PI - deg_to_rad(yaw))
	_truck_lamps(c, yaw, roll, 1.0 if roll < 86.0 or f.rng.randf() < 0.6 else 0.0)
	# yolda toz, yanan lastiğin dumanı; yatınca saçtan asfalta kıvılcım sağanağı
	if roll < 70.0 and f.rng.randf() < dt * (18.0 if st < 2 else 46.0):
		var q := _tk_at(c, yaw, [2.3, -1.75][f.rng.randi() % 2], f.rng.randf_range(0.5, 1.1))
		if st < 2:
			f.fx.dust(f.iso.screen(q, 2.0), f.iso.sort_z(q, 0.0) - 2, Color(0.36, 0.34, 0.32), 1.0, 1.3)
		else:
			f.fx.dust(f.iso.screen(q, 3.0), _tk_z(q, 85.0), Color(0.62, 0.62, 0.63), 0.9, 1.15)
	if roll > 84.0 and st_t < float(tk_meta["t"][int(tk_meta["rest"]) - 1]):
		for j in 2:
			if f.rng.randf() < dt * 34.0:
				var q2 := _tk_at(c, yaw, [3.1, 1.2, -3.2][f.rng.randi() % 3], f.rng.randf_range(1.2, 3.2))
				f.fx.scrape(f.iso.screen(q2, 2.0), _tk_z(q2, 60.0), f.iso.screen(q2 - hd * 40.0, 0.0) - f.iso.screen(q2, 0.0))
		if f.rng.randf() < dt * 14.0:
			var q3 := _tk_at(c, yaw, f.rng.randf_range(-3.2, 3.0), f.rng.randf_range(1.2, 3.0))
			f.fx.dust(f.iso.screen(q3, 3.0), _tk_z(q3, 95.0), Color(0.42, 0.38, 0.33), 0.9, 1.3)
	_crush()
	# önüne çıkanı ezer
	for z in f.zombies:
		if z.alive() and z.kind != "boss" and Geometry2D.get_closest_point_to_segment(z.pos, tk["a"], tk["b"]).distance_to(z.pos) < f.m(1.15) + z.r:
			var dv: Vector2 = (hd * 1.4 + (z.pos - c).normalized()).normalized()
			if f._hurt(z, 900.0, dv):
				won += 1
			f.zed.blast(z, z.pos - dv * f.m(0.8), f.m(2.0), 1.4)
			f._snd("splat", z.pos, 10.0, -3.0, 0.1, 40)


## Fren izi ve kazıntı: tekerlekler yerdeyken siyah lastik, gövde sürürken asfaltta açık renk çizikler. Yerde kalır.
func _skid(c: Vector2, yaw: float, roll: float, end: bool) -> void:
	var L: Array = tk["skids"]
	if L.is_empty():
		for w in [[2.3, 0.93, 0], [-1.75, 0.88, 0], [2.3, -0.93, 1], [-1.75, -0.88, 1], [3.15, 1.75, 2], [3.05, 3.1, 2], [1.2, 3.15, 2], [-3.3, 3.2, 2], [-3.3, 1.35, 2], [-1.2, 1.2, 2]]:
			var l := Line2D.new()
			var tyre: bool = w[2] < 2
			l.width = 9.5 if tyre else f.rng.randf_range(1.2, 3.4)
			l.default_color = f.fx._nightc(Color(0.02, 0.019, 0.018, 0.62)) if tyre else f.fx._nightc(Color(0.66, 0.63, 0.58, 0.42))
			l.material = f.fx.decal_mat
			l.texture = f.fx.skid_tex(tyre)
			l.texture_mode = Line2D.LINE_TEXTURE_TILE
			l.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
			l.joint_mode = Line2D.LINE_JOINT_ROUND
			f.fx.decal_layer.add_child(l)
			tk["nodes"].append(l)
			L.append({"l": l, "w": w})
	for q in L:
		var w: Array = q["w"]
		var on := (st_t > 0.18 and roll < 60.0) if w[2] == 0 else ((st_t > 0.18 and roll < 2.5) if w[2] == 1 else roll > 80.0)
		if on and not end:
			(q["l"] as Line2D).add_point(f.iso.screen(_tk_at(c, yaw, w[0], w[1]), 0.0))


## Yere vurduğu an: sarsıntı, toz duvarı, camlar, saçılan yük, takılı kalan korna.
func _truck_hit(c: Vector2, yaw: float) -> void:
	f.game.sfx.play("truck_crash", 0.0, 0.02)
	f.game.sfx.play("truck_horn", -9.0, 0.02)
	f.game.prefs.buzz(260, 1.0)
	f.fx.shake(7.0)
	for j in 9:
		var q := _tk_at(c, yaw, lerpf(-3.4, 3.3, j / 8.0), f.rng.randf_range(2.4, 3.4))
		f.fx.dust(f.iso.screen(q, 5.0), _tk_z(q, 150.0, false), Color(0.42, 0.37, 0.31), 1.5, 2.0)
	for j in 4:
		var q := _tk_at(c, yaw, lerpf(-2.8, 3.2, j / 3.0), 1.0)
		f.fx.dust(f.iso.screen(q, 3.0), _tk_z(q, 110.0), Color(0.42, 0.37, 0.31), 1.1, 1.5)
		f.fx.debris(f.iso.screen(q, 10.0), _tk_z(q, 110.0), "metal", 1.2)
	_glass(_tk_at(c, yaw, 3.2, 1.6))
	_glass(_tk_at(c, yaw, 2.6, 2.0))
	var hd := Vector2.from_angle(PI - deg_to_rad(yaw))
	var rt := Vector2(-hd.y, hd.x)
	# kapılar vuruşla açılır: kasalar arkadan ve üstten döküle döküle gelir
	for j in 20:
		var kind_: String = ["crate", "tin", "sack", "crateb", "tin", "carton", "sack", "crate", "tin", "carton"][j % 10]
		var at := _tk_at(c, yaw, f.rng.randf_range(-4.0, -3.3), f.rng.randf_range(1.0, 2.9))
		var v: Vector2 = hd * f.m(f.rng.randf_range(-1.6, 5.2)) + rt * f.m(f.rng.randf_range(-3.6, 1.6))
		_toss(kind_, at, f.m(f.rng.randf_range(0.4, 1.9)), v, f.m(f.rng.randf_range(0.6, 3.2)), f.rng.randf_range(0.0, 0.5))
	_toss("hubcap", _tk_at(c, yaw, 2.3, 0.2), f.m(1.2), hd * f.m(5.5) - rt * f.m(3.4), f.m(2.6), 0.0)
	_toss("mirror", _tk_at(c, yaw, 3.3, 2.0), f.m(0.5), hd * f.m(4.0) + rt * f.m(1.5), f.m(2.8), 0.0)
	_toss("panel", _tk_at(c, yaw, 3.4, 1.2), f.m(0.6), hd * f.m(3.2) - rt * f.m(1.8), f.m(3.4), 0.0)


const ITEM_SH := {"crate": 0.23, "crateb": 0.23, "tin": 0.12, "sack": 0.27, "carton": 0.21, "hubcap": 0.13, "panel": 0.24, "mirror": 0.12}


## Saçılan parça: yerçekimiyle düşer, seker, yuvarlanıp durur.
func _toss(what: String, at: Vector2, z: float, v: Vector2, vz: float, wait: float) -> void:
	var cell: float = spill_meta["cell"]
	var s := Sprite2D.new()
	s.texture = tk["spill"]
	s.region_enabled = true
	s.region_rect = Rect2(0, spill_meta["rows"].find(what) * cell, cell, cell)
	s.scale = Vector2.ONE / float(spill_meta["scale"])
	s.flip_h = f.rng.randf() < 0.5
	s.material = _item_mat()
	s.set_instance_shader_parameter("inst", Vector4(z * f.iso.ce, 0.0, ITEM_SH.get(what, 0.0), 0.0))
	s.z_as_relative = false
	s.visible = false
	f.actor_layer.add_child(s)
	tk["nodes"].append(s)
	tk["items"].append({"s": s, "p": at, "z": z, "v": v, "vz": vz, "wait": wait, "r": f.rng.randf() * 7.0, "roll": what in ["tin", "hubcap"], "n": 0, "k": what})


## Saçılan yük durduğu yerin ışığını alır (lit_item.gdshader).
func _item_mat() -> ShaderMaterial:
	if not tk.has("item_mat"):
		var mt := ShaderMaterial.new()
		mt.shader = load("res://shaders/lit_item.gdshader")
		mt.set_shader_parameter("cells", Vector2(spill_meta["cols"], spill_meta["rows"].size()))
		tk["item_mat"] = mt
	return tk["item_mat"]


## Patlayan çuvaldan dökülen bulgur: çuvalın yanına serpilir.
func _grain(at: Vector2) -> void:
	var cell: float = spill_meta["cell"]
	var s := Sprite2D.new()
	s.texture = tk["spill"]
	s.region_enabled = true
	s.region_rect = Rect2((f.rng.randi() % int(spill_meta["cols"])) * cell, spill_meta["rows"].find("grain") * cell, cell, cell)
	s.scale = Vector2.ONE / float(spill_meta["scale"]) * f.rng.randf_range(0.8, 1.15)
	s.material = _item_mat()
	s.set_instance_shader_parameter("inst", Vector4.ZERO)
	s.position = f.iso.screen(at, f.height_at(at))
	s.z_as_relative = false
	s.z_index = f.iso.sort_z(at, 0.0) - 3
	f.actor_layer.add_child(s)
	tk["nodes"].append(s)
	var full: Vector2 = s.scale
	s.scale = full * 0.35
	s.create_tween().tween_property(s, "scale", full, 0.7).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


func _items(dt: float) -> void:
	var cell: float = spill_meta["cell"]
	for it in tk["items"]:
		if it["n"] < 0:
			continue
		it["wait"] -= dt
		if it["wait"] > 0.0:
			continue
		var s: Sprite2D = it["s"]
		s.visible = true
		it["p"] += it["v"] * dt
		it["vz"] -= f.m(9.8) * dt
		it["z"] += it["vz"] * dt
		var sp: float = (it["v"] as Vector2).length()
		if it["z"] <= 0.0:
			it["z"] = 0.0
			if it["vz"] < -f.m(1.2):
				it["n"] += 1
				if it["n"] <= 2:
					f._snd("bit_tin" if it["k"] in ["hubcap", "mirror", "panel"] else "crate_hit", it["p"], 0.0, -9.0 - 5.0 * it["n"], 0.14, 45)
				it["vz"] *= -(0.42 if it["roll"] else 0.26)
				it["v"] *= 0.62
			else:
				it["vz"] = 0.0
				it["v"] = (it["v"] as Vector2).move_toward(Vector2.ZERO, f.m(1.6 if it["roll"] else 6.5) * dt)
		it["r"] += dt * (3.0 + sp / f.m(1.0) * 3.4)
		var col := int(it["r"]) % 7
		if it["z"] <= 0.0 and sp < f.m(0.12):
			it["n"] = -1
			col = 7 + f.rng.randi() % maxi(int(spill_meta["cols"]) - 7, 1)      # yan, ters, ezik: yerdeki her parça ayrı yatar
			if it["k"] == "sack" and f.rng.randf() < 0.65:
				_grain(it["p"] + Vector2.from_angle(f.rng.randf() * TAU) * f.m(0.34))
		s.region_rect.position.x = col * cell
		s.position = f.iso.screen(it["p"], f.height_at(it["p"]) + it["z"])
		s.set_instance_shader_parameter("inst", Vector4(it["z"] * f.iso.ce, it.get("burn", 0.0), ITEM_SH.get(it["k"], 0.0), 0.0))
		s.z_index = f.iso.sort_z(it["p"], 0.0)


## Durduktan sonra: üstte kalan tekerlekler yavaşlayarak döner, far titreyip söner, radyatörden buhar fışkırır.
func _truck_settle(dt: float) -> void:
	if tk["burnt"]:
		for g in tk["lamps"]:
			g.visible = false
		return
	var on := st_t < 7.0 and (st_t < 1.0 or fmod(sin(f.t * 13.7) * 43.0 + sin(f.t * 3.1) * 17.0, 1.0) > lerpf(-0.6, 0.7, st_t / 7.0))
	var pe: Array = tk_meta["path"][int(tk_meta["rest"])]
	_truck_lamps(Vector2(pe[0], pe[1]), float(pe[2]), float(pe[3]), 1.0 - st_t / 9.0 if on else 0.0)
	if tk["spin"] > 0.7:
		tk["spin"] *= exp(-dt * 0.42)
		tk["ang"] += tk["spin"] * dt
		var fr: int = tk_meta["spin"][int(rad_to_deg(tk["ang"]) / 15.0) % 4]
		if fr != tk["f"]:
			_truck_show(fr, Vector2(tk_meta["path"][fr][0], tk_meta["path"][fr][1]))
	tk["steam"] -= dt
	if st_t < 6.5 and tk["steam"] <= 0.0:
		tk["steam"] = 0.09 + st_t * 0.02
		var p: Vector2 = tk["engine"]
		f.fx.steam(f.iso.screen(p, 38.0), f.iso.sort_z(tk["a"], 0.0) + 6, 1.0 - st_t / 8.0)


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
	# delinen depodan yola yayılan mazot
	var foot: Vector2 = tk["tank"] - (Vector2(F["axis"][0][0], F["axis"][0][1]) - Vector2(F["axis"][1][0], F["axis"][1][1])).orthogonal().normalized() * f.m(0.5)
	var leak: Sprite2D = f.fx.decal(foot, 0.0, 0.2, 0.0, f.fx._nightc(Color(0.02, 0.018, 0.02, 0.85)))
	leak.texture = f.fx.oil_tex()
	leak.create_tween().tween_property(leak, "scale", Vector2(1.5, 0.93), 13.0).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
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


## Yangın yakıtı kadar sürer: önce depo, sonra motor, en son kasanın tahtaları söner; ardından ince duman kalır.
func _truck_fires(dt: float) -> void:
	var fires: Array = tk["fires"]
	if fires.is_empty() and st_t > 4.2 and not tk["burnt"]:      # buhar kesilirken motor tutuşur
		_truck_fire("engine", ENGINE_FIRE, 34.0, INF)
	var hot := 0
	for e in fires:
		if not is_instance_valid(e["n"]):
			continue
		hot += 1
		f.fx.flicker(e["n"], f.t)
		e["left"] -= dt
		if e["left"] <= 0.0:
			f.fx.fire_out(e["n"], 5.0)
			f.fx.plume_stop(e["smoke"])
	if tk["burnt"] and hot == 0 and not tk.has("cold"):       # alev bitti: karanlıkta ince ince tütmeye devam eder
		tk["cold"] = true
		var p: Vector2 = tk["engine"]
		tk["nodes"].append(f.fx.plume(f.iso.screen(p, 50.0), f.iso.sort_z(tk["a"], 0.0) + 7, 0.6, 0.5, 0.0))


## Tek dev alev değil, sacın kenarlarından ve tahtalardan çıkan ayrı diller: [kare kitabı, kamyon boyunca, ekranda dikey, boy, dibinin eridiği yükseklik].
const ENGINE_FIRE := [["wreck1", -4, 2, 0.24, 9], ["drum1", 12, -4, 0.42, 8], ["drum1", -17, 5, 0.3, 7]]
const TANK_FIRE := [["wreck1", -6, -4, 0.36, 12], ["wreck1", 20, 4, 0.27, 10], ["wreck1", -27, 6, 0.23, 9], ["drum1", 40, -3, 0.42, 9], ["drum1", 6, 13, 0.5, 9], ["drum1", -45, 3, 0.3, 7]]
const CARGO_FIRE := [["wreck1", -22, 2, 0.24, 10], ["drum1", 2, -5, 0.46, 9], ["drum1", -46, 6, 0.4, 9], ["drum1", 18, 6, 0.3, 7]]


func _truck_fire(where: String, tongues: Array, z: float, last: float) -> void:
	var p: Vector2 = tk[where]
	var ax: Vector2 = (f.iso.screen(tk["b"], 0.0) - f.iso.screen(tk["a"], 0.0)).normalized()
	if ax.x < 0.0:
		ax = -ax
	var plan: Array = []
	for q in tongues:
		var o: Vector2 = ax * float(q[1]) + Vector2(0, q[2])
		plan.append([q[0], o.x, o.y, q[3], q[4], 0])
	var n: Node2D = f.fx.fire(f.iso.screen(p, z), f.iso.sort_z(tk["a"], 0.0) + 4, 1.0, null,
		{"as": "hull", "parts": plan, "at": Vector3(p.x, p.y, z), "free": true})
	over_truck(n.get_meta("parts").map(func(q): return q[0]), n.position)
	var big: float = {"tank": 1.25, "mouth": 0.85}.get(where, 0.6)
	var sm: CPUParticles2D = f.fx.plume(f.iso.screen(p, z + 30.0 * big), f.iso.sort_z(tk["a"], 0.0) + 7, big, 0.85)
	tk["fires"].append({"n": n, "left": last, "smoke": sm})
	tk["nodes"].append(n)
	tk["nodes"].append(sm)


## Toz ve kıvılcımın katmanı: yayıldığı bütün dilimlerin ya önünde ya arkasında durur, bulut dilim kenarında kesilmez.
func _tk_z(p: Vector2, half: float, front := true) -> int:
	var z: int = f.iso.sort_z(p, 0.0)
	var x: float = f.iso.screen(p, 0.0).x
	for c in tk["cols"]:
		var x0: float = c.position.x + c.offset.x * c.scale.x
		if c.visible and x0 < x + half and x0 + c.region_rect.size.x * c.scale.x > x - half:
			z = maxi(z, c.z_index + 3) if front else mini(z, c.z_index - 4)
	return z


## Kamyon dikey dilimler hâlinde çizilir, kabin tarafındaki dilimler kameraya daha yakındır. Alev dili altına girdiği
## dilimlerin hepsinin önünde durmalı; yoksa bir dilimin kenarında bıçakla kesilmiş gibi düz biter.
## Patlama ve yerdeki benzin (p verilir) kamyonun arkasındaysa yerinde kalır, gövde onu örter.
func over_truck(sprites: Array, at: Vector2, p := Vector2.INF) -> void:
	if tk.is_empty() or tk["cols"].is_empty():
		return
	if p != Vector2.INF:
		var g: Vector2 = Geometry2D.get_closest_point_to_segment(p, tk["a"], tk["b"])
		if g.distance_to(p) > f.m(1.2) and f.iso.sort_z(p) < f.iso.sort_z(g):
			return
	for s: Sprite2D in sprites:
		var w: float = s.region_rect.size.x * absf(s.scale.x) * 0.5
		var x: float = at.x + s.position.x
		for c in tk["cols"]:
			if not c.visible:
				continue
			var x0: float = c.position.x + c.offset.x * c.scale.x
			if x0 < x + w and x0 + c.region_rect.size.x * c.scale.x > x - w:
				s.z_index = maxi(s.z_index, c.z_index + 3)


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
	var bk := int(tk_meta["burnt"])
	_truck_show(bk, Vector2(tk_meta["path"][bk][0], tk_meta["path"][bk][1]))
	f._fire_area(p + Vector2(f.m(0.6), f.m(1.7)), f.m(1.8), 9.0, 30.0)
	for it in tk["items"]:      # yakındaki yük kömürleşir, savrulur
		if (it["p"] as Vector2).distance_to(p) < f.m(4.2):
			it["burn"] = 1.0
			var away: Vector2 = ((it["p"] as Vector2) - p).normalized()
			it["v"] = away * f.m(f.rng.randf_range(2.0, 5.0))
			it["vz"] = f.m(f.rng.randf_range(2.0, 4.6))
			it["n"] = 0
	for e in tk["fires"]:
		e["left"] = 20.0
	_truck_fire("tank", TANK_FIRE, 46.0, 13.0)
	_truck_fire("mouth", CARGO_FIRE, 64.0, 27.0)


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


# ------------------------------------------------------------------ gara koşanlar
func _runners(dt: float) -> void:
	if run_st == 0:
		# tramvay boşalırken ya da kamyon gelirken yola çıkmazlar: iki olay ve iki yazı üst üste binmesin
		if kind in ["tramvay", "kamyon"] and ((st == 0 and f.t > at) or st in [1, 2] or (st == 3 and st_t < 7.0)):
			return
		if not (f.t > 6.0 + run_at or (f.t > 12.0 and f.plan_i >= f.plan.size() and f._alive_count() == 0)):
			return
		run_st = 1
		var c0: Dictionary = runners[0]
		if c0["weapon"] == "sniper":
			_say("SIRTINDA DÜRBÜNLÜ TÜFEKLE BİRİ KOŞUYOR! Önünü aç, geçide ulaşsın.", Color(0.75, 0.9, 1.0), 4.5)
		elif runners.size() > 1:
			_say(f.data.say("İKİ KİŞİ GARA KOŞUYOR! Peşlerindekileri indir."), Color(0.75, 0.9, 1.0), 4.5)
		else:
			_say(f.data.say("BİRİ GARA KOŞUYOR! Geçide sağ varırsa sipere geçer."), Color(0.75, 0.9, 1.0), 4.5)
		f.game.sfx.play("whistle", -10.0, 0.05)
		f.talk.runner(c0)
		for i in runners.size():
			_add_runner(runners[i], i)
	for g in guests:
		_guest(g, dt)
	_gate()
	bars.queue_redraw()
	if not guests.any(func(q): return q.alive()):
		run_st = 2
		guests.clear()
		for c in runners:
			if not joined.has(c["name"]):
				result.append("%s geçide varamadı." % c["name"])


## Sokağın en boş şeridinden girer; giysisi ve silahı siperde göreceğimiz adamınkiyle aynıdır.
func _add_runner(c: Dictionary, i: int) -> void:
	var d = f.make_man(c)
	d.perch = c["weapon"] == "sniper" and not c.has("id")
	var g := Guest.new()
	g.d = d
	g.go = "run"
	g.low = "flinch"
	var best := INF
	for k in [-4.6, -2.4, 0.4, 2.8, 5.0]:
		var y: float = f.m(k)
		var w: float = absf(k) * 0.12
		for z in f.zombies:
			if z.alive() and absf(z.pos.y - y) < f.m(1.5):
				w += 1.0
		for o in guests:
			w += 3.0 if absf(o.lane - y) < f.m(1.0) else 0.0
		if w < best:
			best = w
			g.lane = y
	g.pos = Vector2(f.g_quay - f.m(0.3), clampf(g.lane, f.m(-1.6), f.m(1.8)))
	g.t = -i * 1.3
	g.speed = f.m(2.35 + 0.15 * i)
	g.max_hp = 80.0 + 8.0 * f.event_n()
	g.hp = g.max_hp
	g.view = d.view
	g.view.set_fade(0.0)
	g.view.visible = true
	guests.append(g)


## İçeri girdi: koşmayı bırakmadan mevzisine (nişancı kapıdan yukarıya) geçer.
func _join(g) -> void:
	joined.append(g.d.member["name"])
	perch_in = perch_in or g.d.perch
	var first: bool = not f.defenders.any(func(q): return not q.is_hero)
	f.join(g.d, g.pos)
	g.state = "gone"
	g.view = null
	if first:
		_say("ARTIK YALNIZ DEĞİLSİN. %s sipere geçiyor." % f.data.up(String(g.d.member["name"])), Color(0.62, 0.86, 0.42), 4.0)
	result.append("%s sokaktan koşup geldi, artık bizimle." % g.d.member["name"])


# ------------------------------------------------------------------ yaralı grubu
func _guests(dt: float) -> void:
	if st == 0:
		if not _due():
			return
		_next(1)
		_say(f.data.say("CADDENİN UCUNDA YARALILAR VAR. Geçide kadar koru: kapı onlara açılacak, ama zombiye de açık kalır!"), Color(0.75, 0.9, 1.0), 5.0)
		f.game.sfx.play("whistle", -10.0, 0.05)
		for i in GUESTS.size():
			_add_guest(i)
	for g in guests:
		_guest(g, dt)
	_gate()
	bars.queue_redraw()
	if st == 1 and not guests.is_empty() and not guests.any(func(q): return q.out()):
		_next(2)
		done = true
		var n: int = guests.size()
		if won <= 0:
			_say("KİMSE KURTULAMADI", Color(1.0, 0.45, 0.35), 3.5)
			result.append(f.data.say("Yaralı gruptan kimse gara ulaşamadı."))
			return
		var gain: int = won * (18 + 3 * f.event_n())
		f.stats["scrap"] += gain
		result.append(f.data.say("Yaralı gruptan %d / %d kişi gara ulaştı: +%d hurda.") % [won, n, gain])
		f.game.state["meds"] = int(f.game.state.get("meds", 0)) + (2 if won == n else 1)
		result.append("Yanlarındaki çantadan ilaç çıktı: +%d ilaç." % (2 if won == n else 1))
		if won == n:
			f.stats["parts"] += 1
		_say(f.data.say("%d KİŞİ GARDA   +%d hurda  +%d ilaç%s") % [won, gain, 2 if won == n else 1, "  +1 tren parçası" if won == n else ""], Color(0.62, 0.86, 0.42), 4.0)


func _add_guest(i: int) -> void:
	var g := Guest.new()
	var nm: String = GUESTS[i]
	if not f.HumanLib.Sheet.exists(nm):
		return
	g.pos = Vector2(f.g_quay - f.m(0.3) - i * f.m(0.2), f.m([-1.1, 0.3, 1.6, 0.9][i]))
	g.t = -i * 0.9                      # peş peşe çıkarlar
	g.lane = f.m([-2.2, -0.6, 2.4, 1.0][i])
	g.speed = f.m([1.0, 1.22, 1.08, 0.94][i])
	g.max_hp = 90.0 + 9.0 * f.event_n()
	g.hp = g.max_hp
	g.view = f._new_view(nm)
	g.view.set_fade(0.0)
	g.view.param("tone", GUEST_TONE[i])
	Wardrobe.boots(g.view, i + 1)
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
	if g.t < 0.0 or g.view == null:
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
			elif g.state == "cower" and (near > f.m(1.5) or f.t - g.x0 > (2.4 if g.d == null else 0.7)):
				g.state = "walk"
				g.cry = 3.4          # çömelip kalmaz: bir süre sonra yine koşar
			if g.state == "cower":
				g.anim += dt * 5.0
				v.pose(g.low, g.anim if g.d == null else 1.5 + 0.5 * sin(g.anim * 3.0), 180.0, 0.18)
			else:
				var hurry := 1.28 if near < f.m(4.0) else 1.0
				# kendi şeridinden gelir, son dört metrede geçide yönelir
				var gy: float = f.bar.gate_y()
				var to: Vector2 = Vector2(bx + f.m(1.0), gy) - g.pos
				if g.pos.x > bx + f.m(4.2):
					to = Vector2(-f.m(3.0), g.lane - g.pos.y)
				var dv: Vector2 = to.normalized()
				for o in f.g_obs:
					var rel: Vector2 = g.pos - Vector2(o.x, o.y)
					var lim: float = o.z + f.m(0.9)
					if rel.length() < lim:
						var tg := Vector2(-rel.y, rel.x).normalized()
						dv += rel.normalized() * 0.8 + (tg if tg.dot(dv) > 0.0 else -tg) * 0.9
				if g.d != null:          # koşan, önüne çıkan zombinin boş yanından dolanır
					for z in f.zombies:
						if z.alive() and not z.hid and z.pos.x < g.pos.x + f.m(0.4):
							var rz: Vector2 = g.pos - z.pos
							var lz: float = z.r + f.m(1.7)
							if rz.length() < lz:
								dv += Vector2(rz.x * 0.3, rz.y + signf(rz.y + 0.01) * f.m(0.4)).normalized() * 1.7 * (1.0 - rz.length() / lz)
				g.face = g.face.lerp(dv.normalized(), minf(1.0, dt * 4.0)).normalized()
				var mv: float = g.speed * hurry * dt
				g.pos += g.face * mv
				g.pos.y = clampf(g.pos.y, f.g_by0 + 12.0, f.g_by1 - 12.0)
				if g.pos.x < bx + f.m(0.75):      # duvarın dibi: içinden geçemez, dibinden geçide kayar
					g.pos.x = bx + f.m(0.75)
					g.pos.y = move_toward(g.pos.y, gy, mv)
				g.z = f.height_at(g.pos)
				_stride(g, mv)
				if g.pos.x < bx + f.m(1.35) and absf(g.pos.y - gy) < f.m(0.9):
					g.state = "pass" if f.bar.passable(gy) else "wait"
					g.t = 1.0
		"wait":      # kapı kapalı: duvarın dibine çömelir
			g.anim += dt * 4.0
			v.pose(g.low if g.d == null else "duck", g.anim, 180.0 if g.d == null else rad_to_deg((g.pos - Vector2(bx - f.m(2.0), g.pos.y)).angle()), 0.2)
			if f.bar.passable(f.bar.gate_y()):
				g.state = "pass"
		"pass":      # kanadın önünden içeri: tek sıra, geçidin ortasından
			var gy2: float = f.bar.gate_y()
			var ahead := false
			for o in guests:
				if o != g and o.state == "pass" and o.pos.x < g.pos.x and g.pos.x - o.pos.x < f.m(0.62):
					ahead = true
			if not f.bar.passable(gy2) and g.pos.x > bx + f.m(0.5):
				g.state = "wait"
			else:
				_go(g, Vector2(bx - f.m(1.0), gy2) if absf(g.pos.y - gy2) < f.m(0.3) or g.pos.x < bx + f.m(0.4) else Vector2(bx + f.m(0.75), gy2), 0.35 if ahead else 1.25, dt)
				if g.pos.x < bx - f.m(0.9):
					g.state = "in"
					g.t = 0.0
					g.leg = 0
					f.fx.popup(f.iso.screen(g.pos, 0.0) + Vector2(0, -74), "KURTULDU", Color(0.62, 0.9, 0.5), 16, 34)
					f.game.sfx.play("scrap", -8.0, 0.05)
					if g.d != null:
						_join(g)
						return
					won += 1
		"in":      # avludan merdivene, terastan gar kapısına; içeri girince gözden kaybolur
			var sm: float = f.stair_mid()
			var door := Vector2(f.L["door"][0], f.L["door"][1])
			var way := [Vector2(f.g_xs + f.m(0.4), sm), Vector2(f.g_xt - f.m(0.35), sm)]
			if f.g_ty > -INF:
				way.append(f.aisle(0.0))
			way.append(door)
			var end := way.size() - 1
			if g.pos.distance_to(way[g.leg]) < f.m(0.22) and g.leg < end:
				g.leg += 1
			_go(g, way[g.leg], 1.3, dt)
			var left: float = g.pos.distance_to(door) if g.leg == end else INF
			v.set_fade(clampf((left - f.m(0.15)) / f.m(0.6), 0.0, 1.0))
			if left < f.m(0.2):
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


func _go(g, to: Vector2, k: float, dt: float) -> void:
	var d: Vector2 = to - g.pos
	if d.length() > 1.0:
		g.face = g.face.lerp(d.normalized(), minf(1.0, dt * 7.0)).normalized()
	var mv: float = minf(g.speed * k * dt, d.length())
	g.pos += d.normalized() * mv
	g.z = f.height_at(g.pos)
	_stride(g, mv)


## Adım: gidilen yol kadar kare (ayak yerde kaymaz).
func _stride(g, mv: float) -> void:
	var c: Dictionary = g.view.sh.clips[g.go]
	var sd := float(c.get("stride", 0.0))      # savunmacı sayfasında adım boyu yazılı değildir (0)
	if sd < 0.05:
		sd = 0.8 if g.go == "walk" else 1.875
	g.anim += mv / (sd * f.PM) * float(c["n"])
	g.view.pose(g.go, g.anim, rad_to_deg(g.face.angle()), 0.12)


## Geçit yalnız kurtulan yaklaşınca ve kapının önü boşken açılır; açık kaldığı sürece zombi de girebilir. İçeri
## giren kapıda beklemez, son kişi geçince ya da zombi kapıya dayanınca kanat kapanır.
func _gate() -> void:
	var gp := Vector2(f.g_bx, f.bar.gate_y())
	var near := INF              # kapıya en yakın kurtulan ve zombi
	var inside_ := false
	for g in guests:
		if g.out():
			near = minf(near, g.pos.distance_to(gp))
			inside_ = inside_ or (g.state == "pass" and g.pos.x < gp.x + f.m(0.55))
	var zd := INF
	for z in f.zombies:
		if z.alive() and not z.hid and z.pos.x > gp.x - f.m(0.5):
			zd = minf(zd, z.pos.distance_to(gp) - z.r)
	if inside_:
		f.bar.set_gate(true)
	elif f.bar.gate_want > 0.5:
		f.bar.set_gate(near < f.m(3.6) and zd > f.m(0.9))
	else:
		f.bar.set_gate(near < f.m(2.7) and zd > f.m(1.8))


func _draw_bars() -> void:
	for g in guests:
		if not g.out() or g.t < 0.4:
			continue
		var c: Vector2 = f.iso.screen(g.pos, g.z) + Vector2(0, -70)
		var k: float = clampf(g.hp / g.max_hp, 0.0, 1.0)
		# sağlam kurtulanın üstünde yalnız küçük bir işaret durur; yaralandıkça ince can çizgisi belirir
		var tone := Color(0.90, 0.87, 0.76).lerp(Color(0.93, 0.62, 0.26), smoothstep(0.85, 0.5, k)).lerp(Color(0.86, 0.22, 0.14), smoothstep(0.5, 0.2, k))
		var beat := 1.0 if k > 0.35 else 0.72 + 0.28 * sin(g.t * 9.0)
		var y := -3.5 if k < 0.995 else 0.0
		for q in [[Color(0, 0, 0, 0.55), 2.6], [Color(tone, 0.92 * beat), 1.3]]:
			bars.draw_polyline(PackedVector2Array([c + Vector2(-4.2, y - 3.4), c + Vector2(0, y), c + Vector2(4.2, y - 3.4)]), q[0], q[1], true)
		if k < 0.995:
			bars.draw_line(c + Vector2(-12.0, 0.6), c + Vector2(12.0, 0.6), Color(0, 0, 0, 0.55), 3.2, true)
			bars.draw_line(c + Vector2(-11.4, 0.6), c + Vector2(-11.4 + 22.8 * k, 0.6), Color(tone, 0.95 * beat), 1.7, true)
