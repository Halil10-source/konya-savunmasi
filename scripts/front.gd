## Gece: garın önündeki savunma. Kahraman terasta sabit; oyuncu nişangâhı sürükler, kahraman otomatik ateş eder.
## Adamlar mevzilerden, makineli tüfekler yuvalardan ateş eder. Zombiler denizden, yoldan, sahilden gelir;
## siperi döver, gedik açılınca içeri dalar.
extends Node2D

signal finished(won: bool)

const Zombie = preload("res://scripts/zombie.gd")
const Defender = preload("res://scripts/defender.gd")
const ActorView = preload("res://scripts/actor_view.gd")
const Barricade = preload("res://scripts/barricade.gd")
const Beams = preload("res://scripts/beams.gd")
const Events = preload("res://scripts/events.gd")
const FXScript = preload("res://scripts/fx.gd")
const HumanView = preload("res://scripts/human_view.gd")
const HumanLib = preload("res://scripts/human_lib.gd")
const Gore = preload("res://scripts/gore.gd")
const Crew = preload("res://scripts/crew.gd")
const Aid = preload("res://scripts/aid.gd")
const Flares = preload("res://scripts/flares.gd")
const Zed = preload("res://scripts/zed.gd")
const Special = preload("res://scripts/special.gd")
const Giants = preload("res://scripts/giants.gd")
const Ride = preload("res://scripts/ride.gd")
const ACTOR_SHADER = preload("res://shaders/actor.gdshader")
const MAP_SHADER = preload("res://shaders/map_bg.gdshader")

var game
var data
var iso
var L: Dictionary
var PM := 40.0
var fx
var gore                 # kan, et, kopan parçalar
var crew                 # savunmacıların siper davranışı
var zed                  # zombi gövdesi: yürüyüş, sarsılma, kopma, ölüm
var special                  # özel geceler (special.gd)
var giants                   # kazancı, çengelci, anonsçu (giants.gd)
var ride = Ride.new()        # yol savaşı: giden trenin arkası (ride.gd)
var hum                  # insan/zombi sayfaları deposu
var night_sheets := {}   # tür -> bu gece görünen sayfalar
var boss_i := 0          # bu gece kaçıncı dev
var boss_list: Array = []      # bu gecenin devleri, geliş sırasıyla
var last_sheet := {}          # tür -> son çıkan sayfa
var hit_how := "shot"    # son isabetin yeri: ölüm animasyonunu seçer
var bar
var map_spr: Sprite2D
var decal_layer: Node2D
var actor_layer: Node2D
var top_layer: Node2D
var zombies: Array = []
var defenders: Array = []
var hero
var plan: Array = []
var plan_i := 0
var t := 0.0
var night_n := 1
var hard_n := 1            # can, vuruş ve hızın hesaplandığı gece (sonsuz savunmada dalgadan ileride)
var running := false
var ending := false
var talk                   # ekibin sesi ve telsiz (talk.gd; arayüz kurulunca hud verir)
var aid                    # yaralıya koşma, zafer sahnesi (aid.gd)
var aim := Vector2.ZERO
var aim_active := false
var cross: Node2D
var laser: Node2D
var hero_target = null
## nişan oturması: aynı hedefte kaldıkça artar (lazer göğüsten başa kayar, isabet ve kafadan vuruş şansı yükselir),
## her atışın geri tepmesi bozar
var aim_settle := 0.0
var settle_target = null
var recoil := Vector2.ZERO
## Gövde yüksekliği çarpanı (göğüs/kafa nişanı ve isabet noktası için).
const BODY_K := {"boss": 2.0, "brute": 1.3, "bloater": 1.08, "crawler": 0.27}
var laser_end := Vector2.ZERO
var laser_init := false
var skill_mode := ""
var grenades := 0
var molotovs := 0
var mines: Array = []
var barrels: Array = []
var fire_areas: Array = []
var throws: Array = []
var stats := {"kills": 0, "scrap": 0, "shots": 0, "hits": 0, "lost": 0}
var combo := 0
var combo_t := 0.0
var best_combo := 0
## Gece görevi (data.GOALS) ve tamamlanıp tamamlanmadığı.
var goal := {}
var goal_done := false
var shot_count := 0
var ammo := 30
var reload_t := 0.0
var hero_stats := {}
## Kahramanın elindeki silah, diğerlerinin hazne durumu ve silah değiştirme süresi.
var hero_gun := "rifle"
var view_r := 880.0        # ekranın sağ kenarı (tuval), biraz içeriden
var hero_ammo := {}
var swap_t := 0.0
var amb_fires: Array = []
var dark_fires: Array = []          # elektrik kesik gecede varil ateşinin çevreyi tutan ışığı
var flares                     # flares.gd
var lamp_glows: Array = []
var night_amt := 0.0
var rng := RandomNumberGenerator.new()
var zid := 0
var grid := {}
var turrets: Array = []
var shells: Array = []
var props_tex: Texture2D
var props_meta: Dictionary
var turret_tex: Texture2D
var turret_meta: Dictionary
var sheets := {}
var char_meta := {}
var total_enemies := 0
var gameover_t := -1.0
var dmg_k := 1.0          # zombi vuruşu: gece ve zorluk
var mercy_k := 1.0
var voice_budget := 2.0
# hava
var beams: Node2D
var weather := "clear"
var wx := Vector4.ZERO
var wx_layer: CanvasLayer
var precip: ColorRect
var splash: CPUParticles2D
var torch: Polygon2D
var torch_dir := Vector3.ZERO
var thunder_t := 0.0
var flash_t := -1.0
var power_t := 0.0


func setup(p_game) -> void:
	game = p_game
	data = game.data
	iso = game.iso_front
	L = game.front_layout
	PM = iso.px_per_m
	_cache_layout()
	rng.randomize()
	sheets = game.sheets
	char_meta = game.char_meta
	# katmanlar
	map_spr = Sprite2D.new()
	map_spr.texture = game.tex["front_day"]
	# gündüz dokusu shader'da map_day olarak da okunur; süzgeç dokuya bağlıdır, kademesiz kalırsa yansıma ve kar ışığı pürüzlenir
	map_spr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	map_spr.centered = false
	map_spr.position = Vector2(iso.sx0, iso.sy0)
	map_spr.scale = Vector2.ONE / iso.img_scale
	map_spr.z_index = -4096
	map_spr.z_as_relative = false
	var mm := ShaderMaterial.new()
	mm.shader = MAP_SHADER
	map_spr.material = mm
	add_child(map_spr)
	decal_layer = Node2D.new(); decal_layer.z_index = -4094; decal_layer.z_as_relative = false
	add_child(decal_layer)
	actor_layer = Node2D.new()
	add_child(actor_layer)
	var ct := Node2D.new()
	ct.set_script(preload("res://scripts/contact.gd"))
	add_child(ct)
	ct.setup(actor_layer)
	top_layer = Node2D.new()
	add_child(top_layer)
	fx = FXScript.new()
	add_child(fx)
	fx.setup(iso, decal_layer, top_layer, ACTOR_SHADER)
	fx.snd = Callable(self, "_snd_screen")
	gore = Gore.new()
	add_child(gore)
	gore.setup(iso, height_at, decal_layer, top_layer)
	gore.snd = fx.snd
	fx.gore = gore
	hum = HumanLib.new()
	crew = Crew.new()
	crew.setup(self)
	aid = Aid.new()
	aid.setup(self)
	flares = Flares.new()
	flares.setup(self)
	zed = Zed.new()
	zed.setup(self)
	fx.scar_ok = func(p: Vector2) -> bool:
		if holding or ride.on or p.x < g_bx + m(1.6) or p.x > g_quay - m(1.0) or p.y < g_by0 + m(1.0) or p.y > g_by1 - m(1.0):
			return false
		for o in g_obs:
			if Vector2(o.x, o.y).distance_to(p) < o.z + m(0.4):
				return false
		return true
	special = Special.new()
	special.setup(self)
	giants = Giants.new()
	giants.setup(self)
	ride.setup(self)
	bar = Barricade.new()
	actor_layer.add_child(bar)
	var blk: Array = L["block"]
	bar.setup(iso, fx, data, L["barricade_x"], blk[2], blk[3], game.tex["barricade"], game.barricade_meta)
	bar.snd = _snd
	props_tex = game.tex["props"]
	props_meta = game.props_meta
	turret_tex = game.tex["turrets"]
	turret_meta = game.turret_meta
	cross = Node2D.new()
	cross.z_index = 3990
	cross.z_as_relative = false
	cross.draw.connect(_draw_cross)
	add_child(cross)
	# tüfeğe takılı lazer: toplamalı (ışık gibi) karışım
	laser = Node2D.new()
	laser.z_index = 3989
	laser.z_as_relative = false
	var lm := CanvasItemMaterial.new()
	lm.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	laser.material = lm
	laser.draw.connect(_draw_laser)
	add_child(laser)
	beams = Beams.new()
	add_child(beams)
	beams.setup(iso, data.C["beams"])
	_setup_weather()
	rebuild_fx()


## Şehir değişti: yerleşim, ışıldak huzmeleri ve siper hattı yeni haritaya göre kurulur (perde kapalıyken).
func relayout() -> void:
	L = game.front_layout
	_cache_layout()
	map_spr.scale = Vector2.ONE / iso.img_scale
	beams.setup(iso, [] if ride.on else data.C["beams"])


## Haritadaki sürekli ışıklar ve ateşler (gar onarıldıkça sayısı ve yeri değişir).
func rebuild_fx() -> void:
	for n in amb_fires + lamp_glows:
		if is_instance_valid(n):
			n.queue_free()
	amb_fires.clear()
	lamp_glows.clear()
	for f in game.front_fx:
		var p := Vector2(f["p"][0], f["p"][1])
		var sp: Vector2 = iso.screen(p, f["p"][2])
		var kind: String = f["kind"]
		var s := float(f.get("s", 1.0))
		if kind == "fire":
			amb_fires.append(fx.fire(sp, iso.sort_z(p, 0) + 20, s, null, {"as": f.get("as", "drum"), "at": Vector3(p.x, p.y, f["p"][2]), "cut": f.get("cut", 0.0)}))
		else:
			var g: Sprite2D = fx.lamp_glow(sp, f.get("cold", false))
			if f.get("red", false):
				g.modulate = Color(1.0, 0.16, 0.08, 0.5)
			match kind:
				"bulb":
					g.scale = Vector2(0.2, 0.2) * s
				"window":
					g.scale = Vector2(1.5, 0.9) * s
					g.set_meta("a", 0.22)
			lamp_glows.append(g)


func apply_globals() -> void:
	for k in ["depth", "ground", "day", "night"]:
		RenderingServer.global_shader_parameter_set("map_" + k, game.tex[("ride_" if ride.on else "front_") + k])
	RenderingServer.global_shader_parameter_set("map_lit", game.tex["ride_light" if ride.on else "front_light"])
	RenderingServer.global_shader_parameter_set("map_rect", Vector4(iso.sx0, iso.sy0, iso.width, iso.height))
	RenderingServer.global_shader_parameter_set("iso_params", Vector4(iso.ce, iso.se, iso.dmin, iso.dmax - iso.dmin))


# ------------------------------------------------------------------ yardımcılar
func m(v: float) -> float:
	return v * PM


# Yerleşimin her karede okunan sayıları (sözlükten çekmek yüz zombide pahalı): gece başında bir kez çıkarılır.
var g_xt := 0.0
var g_xs := 0.0
var g_zt := 0.0
var g_sy0 := 0.0
var g_sy1 := 0.0
var g_rx := 0.0
var g_ry0 := 0.0
var g_ry1 := 0.0
var g_rz := 0.0
var g_bx := 0.0
var g_by0 := 0.0
var g_by1 := 0.0
var g_quay := 0.0
var g_facade := 0.0
var g_obs := PackedVector3Array()      # engeller: x, y, yarıçap
var g_decks: Array[Rect2] = []      # yüksek döşemeler (0 vagon, 1 köprü, 2 kule), yükseklikleri g_dz
var g_dz: Array[float] = []
var g_via: Array[Vector2] = []      # rampadan vagona geçiş
var g_ty := -INF                    # rampanın kuzey kenarı
var g_dx := -INF                    # yüksek döşemelerin en doğu ucu: ötesinde döşeme çarpışması aranmaz


## Açılış ekranında arkada boş bir gar önü değil, oyuncunun kaydındaki siper durur (kayıt yoksa ilk günkü hurda siper).
func show_wall(d: Dictionary) -> void:
	var l: Dictionary = d.get("lv", {})
	bar.set_state(clampi(int(l.get("siper", 0)), 0, data.TIERS.size() - 1), int(l.get("tel", 0)), d.get("bar_hp", []), d.get("wire_hp", []))
	special.tram.show(d, int(d.get("night", 1)))


func _cache_layout() -> void:
	g_xt = L["terrace_x"]
	g_xs = L["stair_x"]
	g_zt = L["terrace_z"]
	g_sy0 = L["stair_y"][0]
	g_sy1 = L["stair_y"][1]
	g_rx = L["road_x"]
	g_ry0 = L["road_y"][0]
	g_ry1 = L["road_y"][1]
	g_rz = m(float(L.get("road_dz", -0.15)))
	g_bx = L["barricade_x"]
	g_by0 = L["block"][2]
	g_by1 = L["block"][3]
	g_quay = float(L["quay_x"]) - m(0.2)
	g_facade = float(L["facade_x"]) + m(0.5)
	g_obs.clear()
	g_dz.clear()
	for o in L["obstacles"]:
		if o["kind"] == "circle":
			g_obs.append(Vector3(o["c"][0], o["c"][1], o["r"]))
	# yüksek döşemeler (Eskişehir): savaş vagonu, ona geçilen köprü, kömür kulesi
	g_decks.clear()
	g_via.clear()
	g_ty = -INF
	for k in L.get("decks", []):
		g_decks.append(Rect2(k[0], k[2], k[1] - k[0], k[3] - k[2]))
		g_dz.append(float(k[4]))
	g_dz.resize(g_decks.size())
	g_dx = -INF
	for q in g_decks:
		g_dx = maxf(g_dx, q.end.x + m(1.0))
	if g_decks.size() > 2:
		g_ty = g_decks[1].end.y      # rampanın kuzey kenarı: ötesi ray
		for ps in L["posts"]:
			for v in ps.get("via", []):
				g_via.append(Vector2(v[0], v[1]))


## Kapıdan siperlere giden yolun dönemeci: teras boyunca iç yol.
func aisle(y: float) -> Vector2:
	if ride.on:
		return Vector2(hero.post.x - m(0.9), 0.0)
	var a: Array = data.C.get("aisle", [])
	return Vector2(hero.post.x - m(0.9), signf(y) * m(0.9)) if a.is_empty() else Vector2(a[0], a[1])


## Savaş vagonunun döşemesinde mi? (oraya köprüden geçilir: g_via)
func on_wagon(p: Vector2) -> bool:
	return not g_via.is_empty() and g_decks[0].has_point(p)


func height_at(p: Vector2) -> float:
	if ride.on:
		return ride.height(p)
	for i in g_decks.size():
		if g_decks[i].has_point(p):
			return g_dz[i]
	if p.x <= g_xt:
		return g_zt
	if p.x < g_xs:
		return g_zt * (g_xs - p.x) / (g_xs - g_xt) if p.y > g_sy0 and p.y < g_sy1 else 0.0
	if p.x > g_rx and p.y > g_ry0 and p.y < g_ry1:
		return g_rz
	return 0.0


## Dar merdivenin orta çizgisi (y).
func stair_mid() -> float:
	var sy: Array = L["stair_y"]
	return (float(sy[0]) + float(sy[1])) * 0.5


func lvl(id: String) -> int:
	return int(game.state["lv"].get(id, 0))


func _new_view(sheet: String, _xray := false) -> Sprite2D:
	var v := HumanView.new()
	actor_layer.add_child(v)
	v.setup(hum.get_sheet(sheet))
	return v


## Adamın elindeki silah değişince sayfası da değişir (kahramanın silah seçimi).
func set_sheet(d, sheet: String) -> void:
	d.sheet = sheet
	d.view.use_sheet(hum.get_sheet(sheet))


## Gece kararması başlarken çağrılır: ekibin sayfaları arka planda okunmaya başlar, siyah ekranda bekleme kısalır.
func prefetch_crew() -> void:
	for n in _crew_sheets():
		if not hum.sheets.has(n) and HumanLib.Sheet.exists(n):
			HumanLib.Sheet.request(n)


## Gündüz: sahne boşalır, zombi sayfaları bellekten çıkar; yalnız ekibin sayfaları durur.
func rest() -> void:
	sweep()
	hum.want(_crew_sheets())


## Perde kapalıyken çağrılır: gecenin sayfaları gelene dek bekler, sonra bütün etkileri bir kez görünmez perdenin
## ardında çizdirir (gölgelendirici derlemesi ve ilk doku yüklemesi dövüşün ortasına kalmaz). Bitince true.
var holding := false
var warm_n := 0


func settle() -> bool:
	if not holding:
		return true
	for i in 2:
		hum.poll()
	if not hum.pending.is_empty():
		return false
	warm_n += 1
	if warm_n == 1:
		_warm()
	if warm_n < 6:
		return false
	_warm_end()
	holding = false
	return true


func _warm() -> void:
	warm_snd = [fx.snd, gore.snd]
	fx.snd = Callable()
	gore.snd = Callable()
	warm_keep = top_layer.get_children()
	var c := Vector2(m(6.0), 0.0)
	var sp: Vector2 = iso.screen(c, 0.0)
	fx.boom.warm(sp)
	fx.explosion(c, 0.0, m(2.8), true)
	fx.muzzle(sp, Vector2.RIGHT, 100, true, true, true)
	fx.tracer(sp, sp + Vector2(220, 30), 100)
	fx.ricochet(sp, Vector2.RIGHT, 100, c, 0.0)
	fx.debris(sp, 100, "metal")
	fx.dust(sp, 100, Color(0.5, 0.5, 0.5))
	fx.blood_hit(sp, Vector2.RIGHT, 100, 1.0, c, 0.0)
	fx.flame_jet(self, sp, Vector2(200, 0), 100)
	fx.popup(sp, "0123456789+", Color(1, 1, 1), 18)
	gore.headshot(c, 0.0, m(1.6), Vector2(1, 0))
	gore.pool(c, 0.0, 30.0)
	gore.gib(gore.gib_meta.keys()[0], c, 0.0, m(1.0), Vector2(m(1.0), 0), m(2.0))
	var tr: Dictionary = fx.boom.new_trail(0.5, 6.0, Color(0.6, 0.6, 0.6, 0.5), 1.0)
	for i in 4:
		fx.boom.trail_to(tr, sp + Vector2(i * 30.0, -i * 10.0))
	fx.boom.end_trail(tr)
	for k in fx.FIRES:
		fx.fire(sp, 100, 1.0, null, {"as": k, "at": Vector3(c.x, c.y, 0.0)})


var warm_snd: Array = []
var frame_n := 0
var warm_keep: Array = []


func _warm_end() -> void:
	fx.boom.clear()
	fx.clear_decals()
	fx.clear_jets()
	fx.stop_particles()
	gore.clear()
	for c in top_layer.get_children():
		if not warm_keep.has(c) and not (c is CPUParticles2D and c.one_shot):
			c.queue_free()
	fx.snd = warm_snd[0]
	gore.snd = warm_snd[1]


func _crew_sheets() -> Array:
	var need: Array = [game.sheet_name("survivor1", "sniper")] if game.state.get("perch", true) else []
	for w in game.hero_guns():
		need.append(_hero_sheet(w))      # silah değişince diskten yükleme olmasın
	for c in game.defenders_tonight():
		var sn: String = game.sheet_name(c["body"], game.member_stats(c)["weapon"])
		need.append(sn)
		if not need.has(Aid.sheet_of(sn)):      # pansuman, sevinç
			need.append(Aid.sheet_of(sn))
	need.append("hero_act")
	return need


## Bu gece görünecek sayfalar: türlerin alt kümesi (bellek sınırı), geceden geceye değişir; arka planda yüklenir.
func _prepare_sheets(crew_names: Array) -> void:
	var kinds := {}
	for e in plan:
		if not Ride.Raiders.KINDS.has(e[0]):
			kinds[e[0]] = true
	for k in special.kinds:
		kinds[k] = true
	var names: Array = crew_names.duplicate()
	var r := RandomNumberGenerator.new()
	r.seed = night_n * 7919 + 13
	night_sheets.clear()
	var order: Array = kinds.keys()
	order.sort_custom(func(a, _b): return a == "walker")
	for k in order:
		var all: Array = []
		for n in data.ZOMBIES[k]["sheets"]:
			if HumanLib.Sheet.exists(n):
				all.append(n)
		if k == "boss":                    # gecenin devleri belli bir sırayla gelir (data.gd)
			var bs: Array = data.bosses_endless(night_n) if game.endless.on() else data.bosses_of(night_n)
			if game.state.get("final", false):
				bs = data.final_boss()
			elif special.boss_sheet() != "":
				bs = [special.boss_sheet()]
			boss_list = bs.duplicate()
			bs = bs.filter(func(q): return HumanLib.Sheet.exists(q))
			if not bs.is_empty():
				all = bs
		if k == "crawler" and night_sheets.has("walker"):
			all = night_sheets["walker"].duplicate()     # sürünenler gecenin yürüyenlerinden
		if all.is_empty():
			all = ["walker"]
		var cap: int = {"walker": 5}.get(k, 3) if OS.get_environment("ST_KIND") == "" else 9
		while all.size() > cap:
			all.remove_at(r.randi() % all.size())
		night_sheets[k] = all
	# telefonun doku belleği: ekip + her türden bir sayfa kesin gelir, ek kılıklar bütçe bitene dek sırayla eklenir
	var used := 0.0
	var uniq := {}
	for n in names:
		uniq[n] = true
	for n in uniq:
		used += HumanLib.Sheet.megabytes(n)
	var limit := _sheet_budget() if OS.get_environment("ST_KIND") == "" else 900.0
	for round_ in 9:
		for k in order:
			var all: Array = night_sheets[k]
			if round_ >= all.size():
				continue
			var n: String = all[round_]
			if uniq.has(n):
				continue
			var mb: float = HumanLib.Sheet.megabytes(n)
			if round_ > 0 and not (k == "boss") and used + mb > limit:
				all.resize(round_)
				continue
			uniq[n] = true
			used += mb
			names.append(n)
	hum.want(names)


## Bir gecenin karakter sayfalarına ayrılan ekran kartı belleği (MB): telefonun belleğine göre.
func _sheet_budget() -> float:
	var ram: float = float(OS.get_memory_info().get("physical", -1)) / 1073741824.0
	if ram <= 0.0:
		return 155.0
	return 125.0 if ram < 4.6 else (160.0 if ram < 7.0 else 195.0)


func _prop(name: String, p: Vector2, z := 0.0, zoff := 0) -> Sprite2D:
	var f: Dictionary = props_meta["frames"][name]
	var s := Sprite2D.new()
	s.texture = props_tex
	s.region_enabled = true
	s.region_rect = Rect2(f["rect"][0], f["rect"][1], f["rect"][2], f["rect"][3])
	s.centered = false
	s.offset = -Vector2(f["anchor"][0], f["anchor"][1])
	s.scale = Vector2.ONE / float(props_meta["scale"])
	s.position = iso.screen(p, z)
	s.z_index = iso.sort_z(p, z) + zoff
	s.z_as_relative = false
	var mat := ShaderMaterial.new()
	mat.shader = ACTOR_SHADER
	mat.set_shader_parameter("xray", 0.0)
	mat.set_shader_parameter("foot_z", z)
	s.material = mat
	actor_layer.add_child(s)
	return s


# ------------------------------------------------------------------ gece başlangıcı
## Sahada ne varsa kaldırır: yeni gece ya da geceyi yarıda bırakma.
func sweep() -> void:
	if talk:
		talk.stop()
	if aid:
		aid.clear()
	for b in bodies:
		b["v"].queue_free()
	bodies.clear()
	for z in zombies:
		if z.burn_fx and is_instance_valid(z.burn_fx):
			z.burn_fx.queue_free()
			z.burn_fx = null
		if z.veh:
			ride.raid.wipe(z)
		if z.view:
			z.view.queue_free()
	zombies.clear()
	ride.raid.clear()
	for d in defenders:
		if d.view:
			d.view.queue_free()
	defenders.clear()
	for mn in mines:
		mn["spr"].queue_free()
	mines.clear()
	for b in barrels:
		b["spr"].queue_free()
	barrels.clear()
	for tu in turrets:
		tu["spr"].queue_free()
		if tu.has("glow"):
			tu["glow"].queue_free()
	turrets.clear()
	for sh in shells:
		sh["spr"].queue_free()
	shells.clear()
	for th in throws:
		th["spr"].queue_free()
	throws.clear()
	for f in fire_areas:
		for n in f["nodes"]:
			if is_instance_valid(n):
				n.queue_free()
	fire_areas.clear()
	fx.clear_decals()
	fx.clear_scars()
	fx.clear_jets()
	fx.boom.clear()
	gore.clear()
	special.clear()
	giants.clear()
	flares.clear()
	hero = null
	cross.queue_redraw()
	laser.queue_redraw()


func start_night(n: int) -> void:
	night_n = n
	var last: bool = game.state.get("final", false)
	hard_n = int(ride.leg()["hard"]) if ride.on else (game.endless.hard(n) if game.endless.on() else data.hard(n, last))
	_cache_layout()
	apply_globals()
	t = 0.0
	running = true
	ending = false
	gameover_t = -1.0
	stats = {"kills": 0, "scrap": 0, "shots": 0, "hits": 0, "lost": 0, "parts": 0, "head": 0, "boom": 0, "burn": 0, "hero": 0, "wall": 100, "combo": 0, "points": 0, "multi": 0, "giants": []}
	goal = {"key": "wall", "n": 45, "text": "Vagonu %%%d üstünde tut" % 45, "scrap": 60, "parts": 0} if ride.on else data.goal_of(event_n(), game.lv)
	goal_done = false
	combo = 0
	best_combo = 0
	boss_i = 0
	night_amt = 0.0
	holding = true
	warm_n = 0
	var wk: String = OS.get_environment("ST_WX")
	aim_settle = 0.0
	settle_target = null
	plan = Events.scale_plan(game.endless.plan(n, rng) if game.endless.on() else data.night_plan(n, rng, {"final": last}), Events.mod(game, "count"), rng)
	if last:
		plan = plan.filter(func(e): return e[0] != "boss")      # son gece: üç bölge devi arka arkaya
		var tl: float = plan[-1][1]
		for i in data.final_boss().size():
			plan.append(["boss", tl + 2.0 + 9.0 * i])
	if ride.on:
		special.off()
		plan = ride.plan()
	else:
		plan = special.plan(n, plan)
	set_weather(ride.leg()["wx"] if ride.on else wk if wk != "" else special.weather(data.weather_of(n + int(game.state.get("sky", 0)) if n > 1 else 1, last)))
	plan_i = 0
	total_enemies = plan.size() + special.pending()
	if OS.get_environment("ST_KIND") != "":      # deneme: gecenin tümü tek türden, bütün görünüşleriyle ("runner:20" = 20 kat can, "brute,soldier" = sırayla)
		var ks := OS.get_environment("ST_KIND").get_slice(":", 0).split(",")
		for i in plan.size():
			plan[i][0] = ks[i % ks.size()]
	_prepare_sheets(_crew_sheets() + special.sheets())
	sweep()
	fx.scars_in([] if ride.on else game.state.get("scars", []), n)
	dmg_k = data.night_dmg(hard_n)
	mercy_k = 1.0 - 0.08 * mini(4, int(game.state.get("mercy", 0)))      # aynı gecede yenildikçe sürü biraz hafifler
	bar.set_state(lvl("siper"), lvl("tel"), game.state.get("bar_hp", []), game.state.get("wire_hp", []))
	if goal["key"] == "wall" and not ride.on:      # yıpranmış siperle başlanan gecede hedef de düşer
		goal["n"] = clampi(int(bar.total_frac() * 75.0), 15, 60)
		goal["text"] = "Siperi %%%d üstünde tut" % goal["n"]
	# kahraman
	var hl: Array = L["hero"]
	hero = Defender.new()
	hero.is_hero = true
	hero.sheet = "hero"
	var hmul := 1.0 + 0.2 * lvl("can")
	hero.max_hp = data.HERO["hp"] * hmul
	hero.hp = hero.max_hp
	hero.post = Vector2(hl[0], hl[1])
	hero.post_z = hl[2]
	hero_ammo = {}
	if not game.hero_guns().has(hero_gun):
		hero_gun = "rifle"
	hero.sheet = _hero_sheet(hero_gun)
	hero_stats = game.hero_gun_stats(hero_gun)
	hero.ws = hero_stats.merged({"settle": 0.05})
	ammo = hero_stats["mag"]
	reload_t = 0.0
	swap_t = 0.0
	_spawn_defender(hero, 0.0)
	# adamlar mevzilere
	var posts: Array = L["posts"]
	var men: Array = game.defenders_tonight()
	for i in mini(men.size(), posts.size()):
		_spawn_defender(_man(men[i], i), 0.35 + i * 0.35)
	# pencere nişancısı: burcun içinde, denizliğe dayanmış; zombiler ulaşamaz. Üçüncü geceden sonra gelir (special.gd)
	if L.has("perch") and game.state.get("perch", true):
		var sn := _man(game.perch_member(), -1)
		sn.perch = true
		sn.view = _new_view(sn.sheet)
		crew.dress(sn)
		sn.state = "walk"
		sn.cd = 0.3
		_seat_perch(sn)
		defenders.append(sn)
	# otomatik silah yuvaları (yuvalar haritada hazır; satın alınan silah yerine konur)
	var nmg := maxi(1, lvl("mg")) if ride.on else lvl("mg")      # vagonun çatısında her zaman bir makineli vardır
	for ns in L.get("nests", []):
		var kind: String = ns["kind"]
		if (kind == "mg" and nmg <= 0) or (kind == "agl" and lvl("bombaatar") <= 0) or (kind == "mortar" and lvl("havan") <= 0):
			continue
		if kind == "mg":
			nmg -= 1
		var p := Vector2(ns["p"][0], ns["p"][1])
		var tu := {"kind": kind, "pos": p, "z": float(ns["p"][2]), "face": Vector2(1, 0), "cd": rng.randf() * 0.5,
			"target": null, "retarget": 0.0, "burst": 0, "flash": 0.0, "load": 0.0, "phase": rng.randf() * TAU, "frame": "",
			"belt": BELT, "heat": 0.0, "idle": 0.0, "wisp": 0.0, "dip": 0.0, "axis": 0.0}
		tu["spr"] = _turret_sprite(p, tu["z"])
		if tu["z"] > m(2.0):      # kule: altlarındaki döşeme lambayla aydınlıkken adamlar kara bir leke kalmasın
			tu["spr"].material.set_shader_parameter("lamp", Vector3(1.42, 1.20, 0.96))
		elif tu["z"] >= 1.0:      # terastaki yuva
			tu["spr"].material.set_shader_parameter("lamp", Vector3(1.04, 0.89, 0.72))
		if kind == "mg":
			tu["glow"] = _barrel_glow(tu)
		_set_turret_frame(tu)
		turrets.append(tu)
	# tuzaklar
	var slots: Array = L["traps"].duplicate()
	slots.shuffle()
	var nm := 2 * lvl("mayin")
	var nb := 2 * lvl("varil")
	var bk := rng.randi() % 5
	for i in slots.size():
		var p := Vector2(slots[i][0], slots[i][1])
		if nm > 0:
			nm -= 1
			mines.append({"p": p, "spr": _prop("mine%d" % (rng.randi() % 3), p, height_at(p), -40), "armed": true})
		elif nb > 0:
			nb -= 1
			barrels.append({"p": p, "spr": _prop("barrel%d" % ((bk + barrels.size()) % 5), p, height_at(p)), "hp": 2})
	grenades = lvl("el_bombasi") + int(game.state.get("bonus_gren", 0))
	molotovs = lvl("molotof")
	if not ride.on:
		special.begin()
	aid.clear()
	flares.begin()
	talk.begin()
	aim = Vector2(m(6.0), 0)
	if ride.on:
		ride.begin()
	aim_active = true
	skill_mode = ""


## Ekip üyesinden savunmacı; i: mevzi (−1: henüz yeri yok).
func _man(c: Dictionary, i: int) -> Defender:
	var d := Defender.new()
	d.member = c
	d.ws = game.member_stats(c)
	d.sheet = game.sheet_name(c["body"], d.ws["weapon"])
	d.max_hp = d.ws["hp"]
	d.hp = d.max_hp
	d.dmg = d.ws["dmg"]
	d.acc = d.ws["acc"] * (1.1 if game.fort_k() >= 3 else 1.0) * Events.mod(game, "acc")
	d.rate = d.ws["rate"]
	d.rng_px = m(d.ws["range"] + (2.0 if game.fort_k() >= 3 else 0.0)) * (0.72 if weather == "fog" else 1.0)
	d.ammo = int(d.ws["mag"])
	if i >= 0:
		_set_post(d, i)
	return d


func _set_post(d, i: int) -> void:
	var pp: Array = L["posts"][i]["p"]
	d.post = Vector2(pp[0], pp[1])
	d.post_z = pp[2]
	d.post_i = i


## Nişancı pencerede: haritadaki açıklığın çizgileri (sol pervaz, eğimli denizlik); tüfek torbanın üstünden uzanır.
func _seat_perch(d) -> void:
	var pc: Array = L["perch"]["p"]
	var out: bool = ride.on or data.C.has("foot")      # açık havada, torbaların ardında (kömür kulesi): pencere çizgisi yok
	d.post_z = pc[2]
	d.post = Vector2(pc[0], pc[1]) if out else iso.ground(Vector2(-288.0, -162.0), d.post_z)      # haritadaki pencere açıklığının ortası (ekran)
	d.max_hp = 999.0
	d.hp = d.max_hp
	d.rate = d.ws["rate"] * 0.8
	d.rng_px = m(d.ws["range"]) * (0.72 if weather == "fog" else 1.1)
	d.pos = d.post
	d.z = d.post_z
	d.path = []
	d.view.param("min_light", 0.62)
	d.window = not out
	if not out:
		d.view.param("sill", Vector4(-307.8, -178.8, -0.407, -287.0))
	d.view.set_shadow(out)
	d.view.set_fade(1.0)
	d.view.visible = false


## Nişancının yerine çıkarken gözden kaybolduğu nokta: gar kapısı ya da kulenin merdiven dibi.
func perch_door() -> Vector2:
	var a: Array = data.C.get("foot", L["door"])
	return Vector2(a[0], a[1])


## Olayların ve ödüllerin büyüklüğü: sonsuz savunmada dalga, şehirlerde gecenin zorluğu.
func event_n() -> int:
	return night_n if game.endless.on() else hard_n


## Sokaktan koşan (special.gd): sahada giysisi ve silahıyla görünür, henüz savunmacı değildir.
func make_man(c: Dictionary):
	var d := _man(c, -1)
	d.view = _new_view(d.sheet)
	d.view.param("min_light", 0.56)
	d.view.param("rim", 0.4)
	crew.dress(d)
	return d


## Teras lambayla aydınlıktır: koyu giyimli adam aydınlık taşta simsiyah bir leke kalmasın. Siper dibi daha loştur.
func _man_light(d) -> void:
	var up: bool = d.post_z >= 1.0
	d.view.param("min_light", 0.70 if d.is_hero else (0.80 if up else 0.58))
	d.view.param("rim", 0.85 if d.is_hero else (0.6 if up else 0.35))


## Geçitten giren adam boş mevziye koşar; nişancı gar kapısından camın önüne çıkar.
func join(d, from: Vector2) -> void:
	d.pos = from
	d.z = height_at(from)
	d.cd = 0.0
	d.state = "walk"
	_man_light(d)
	var sm := stair_mid()
	var up := [Vector2(L["stair_x"] + m(0.4), sm), Vector2(L["terrace_x"] - m(0.35), sm)]
	d.path = []
	if d.perch:
		d.path = up + [perch_door()]
	else:
		var used := {}
		for o in defenders:
			if o.alive() and not o.is_hero and not o.perch:
				used[o.post_i] = true
		var i := 0
		while used.has(i) and i < L["posts"].size() - 1:
			i += 1
		_set_post(d, i)
		if d.post_z >= 1.0:
			d.path = up + ([] if g_ty > -INF and d.post.y > sm else [aisle(d.post.y)])
			if on_wagon(d.post):
				d.path += g_via
		else:
			d.path = [Vector2(d.post.x - m(0.45), clampf(d.post.y, -m(1.2), m(1.2))), Vector2(d.post.x - m(0.45), d.post.y)]
		d.path.append(d.post)
	defenders.append(d)


func _spawn_defender(d, delay: float) -> void:
	var door: Array = L["door"]
	d.pos = Vector2(door[0], door[1] + rng.randf_range(-m(0.6), m(0.6)))
	if ride.on:      # herkes vagonda, mevzisinde
		d.pos = d.post - Vector2(0.5, 0.0)
		delay = 0.0
	d.z = height_at(d.pos)
	d.path = []
	if ride.on:
		pass
	elif d.post_z >= 1.0 and not d.is_hero:
		d.path.append(aisle(d.post.y))
		if on_wagon(d.post):
			d.path += g_via
	if d.post_z < 1.0:
		if g_ty > -INF:
			d.path.append(aisle(0.0))
		# dar merdivenden tek sıra inilir, sonra siper hattı boyunca mevziye
		var sm := stair_mid()
		d.path.append(Vector2(L["terrace_x"] - m(0.6), sm))
		d.path.append(Vector2(L["stair_x"] + m(0.25), sm))
		if absf(d.post.y - sm) > m(1.5):
			d.path.append(Vector2(d.post.x - m(0.75), d.post.y - signf(d.post.y - sm) * m(1.2)))
	d.path.append(d.post)
	d.state = "walk"
	d.cd = delay
	d.view = _new_view(d.sheet)
	_man_light(d)
	crew.dress(d)
	d.view.param("tone", Vector3.ONE * rng.randf_range(0.93, 1.06))
	if not d.is_hero:
		d.view.set_size_k(rng.randf_range(0.97, 1.04))
	d.view.visible = false
	defenders.append(d)


# ------------------------------------------------------------------ giriş
func on_input(ev: InputEvent) -> void:
	if not running or holding:
		return
	var pressed := false
	var pos := Vector2.ZERO
	if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT and ev.pressed:
		pressed = true
		pos = ev.position
	elif ev is InputEventMouseMotion and (ev.button_mask & MOUSE_BUTTON_MASK_LEFT):
		pos = ev.position
	elif ev is InputEventScreenTouch and ev.pressed:
		pressed = true
		pos = ev.position
	elif ev is InputEventScreenDrag:
		pos = ev.position
	else:
		return
	var wp: Vector2 = get_canvas_transform().affine_inverse() * pos
	var g: Vector2 = iso.pick_ground(wp, height_at)
	if ending:
		if pressed and aid.win_t > 1.4:
			end_scene()
		return
	if skill_mode != "" and pressed:
		_throw(skill_mode, g)
		skill_mode = ""
		game.hud.set_skill_mode("")
		return
	var blk: Array = L["block"]
	aim = Vector2(clampf(g.x, L["barricade_x"] - m(6), blk[1]), clampf(g.y, blk[2], blk[3]))
	aim_active = true


# ------------------------------------------------------------------ ana döngü
func _process(delta: float) -> void:
	if holding:
		return
	position = fx.shake_offset(delta)
	for f in amb_fires:
		fx.flicker(f, t)
	for f in dark_fires:
		f.set_meta("power", wx.z)
		fx.flicker(f, t)
	for i in range(corpse_fires.size() - 1, -1, -1):
		if is_instance_valid(corpse_fires[i]):
			fx.flicker(corpse_fires[i], t)
		else:
			corpse_fires.remove_at(i)
	cross.queue_redraw()
	laser.queue_redraw()
	if not running:
		return
	_goal_tick()
	view_r = game.cam.position.x + game.get_viewport_rect().size.x / game.cam.zoom.x * 0.5 - 30.0
	t += delta
	# alacakaranlıktan geceye
	night_amt = minf(1.0, night_amt + delta / 7.0) if not ending else maxf(0.58, night_amt - delta / 11.0)      # zaferle şafak söker
	if ride.on:
		night_amt = ride.night()
		ride.tick(delta)
	RenderingServer.global_shader_parameter_set("night_amount", night_amt)
	fx.night = night_amt
	fx.dark = wx.z
	game.set_night_look(night_amt)
	for g in lamp_glows:
		g.modulate.a = float(g.get_meta("a", 0.55)) * night_amt * (1.0 - wx.z)
	_update_weather(delta)
	voice_budget = minf(3.0, voice_budget + delta * 1.4)
	_music_tension(delta)
	hum.poll()
	gore.tick(delta)
	zed.tick(delta)
	_spawn(delta)
	special.tick(delta)
	giants.tick(delta)
	_build_grid()
	aid.tick(delta)
	talk.tick(delta)
	for z in zombies:
		_update_zombie(z, delta)
	for d in defenders:
		_update_defender(d, delta)
	_update_turrets(delta)
	_update_shells(delta)
	_update_traps(delta)
	_update_throws(delta)
	flares.tick(delta)
	_update_fire_areas(delta)
	if combo_t > 0.0:
		combo_t -= delta
		if combo_t <= 0.0:
			combo = 0
	# ölüler: yığılma, savrulma, sonra yerde kalan ceset (en çok 24; en eskiler söner)
	var lying := 0
	for z in zombies:
		if z.state == "dead" and not z.shredded and not z.gone:
			lying += 1
	for i in range(zombies.size() - 1, -1, -1):
		var z = zombies[i]
		if z.state == "dead":
			z.dead_t += delta
			if z.veh:
				ride.raid.dead(z, delta)
			else:
				zed.dead_tick(z, delta)
			if z.shredded:
				z.view.queue_free()
				zombies.remove_at(i)
				continue
			# eskiyen ceset hesaptan çıkar ama yattığı yerde kalır: sabaha kadar kimse gözün önünde kaybolmaz
			if (z.act == "still" or z.dead_t > 60.0) and (z.dead_t > 45.0 or (lying > 26 and z.dead_t > 6.0 and i < zombies.size() / 2)):
				z.gone = true
				lying -= 1
				bodies.append({"v": z.view, "x": z.pos.x, "y": z.pos.y, "out": -1.0})
				zombies.remove_at(i)
	_update_bodies(delta)
	frame_n += 1
	if frame_n % 30 == 1:
		fx.px = game.world_px() / maxf(0.1, get_canvas_transform().get_scale().y)
	if frame_n % 3 == 0:      # sayaçlar ve çubuklar saniyede 20 kez yeter
		game.hud.update_night(self)
	# bitiş
	if gameover_t >= 0.0:
		gameover_t += delta
		if gameover_t > 2.5:
			running = false
			finished.emit(false)
		return
	if plan_i >= plan.size() and _alive_count() == 0 and not ending and not special.busy():
		ending = true
		skill_mode = ""
		game.hud.set_skill_mode("")
		aid.victory()
	if ending and aid.win_over(delta):
		end_scene()


## Zafer sahnesini bitirir (kendiliğinden ya da dokununca).
func end_scene() -> void:
	running = false
	talk.stop()
	finished.emit(true)


var mus_t := 0.0


## Müzik gerginliği: sahadaki zombi sayısı, siperin ne kadar dayandığı, gediği geçenler ve dev.
func _music_tension(delta: float) -> void:
	mus_t -= delta
	if mus_t > 0.0:
		return
	mus_t = 0.5
	var n := 0
	var inside := 0
	var boss := false
	for z in zombies:
		if z.alive() and z.state != "enter":
			n += 1
			if z.state == "breach" or z.state == "attack":
				inside += 1
			if z.kind == "boss":
				boss = true
	var x: float = clampf(n / 22.0, 0.0, 0.7) + 0.35 * (1.0 - float(bar.total_frac())) + 0.15 * minf(inside, 3)
	if hero != null and hero.hp < hero.max_hp * 0.4:
		x += 0.2
	game.sfx.music_intensity(clampf(x, 0.0, 1.0), boss)


# ------------------------------------------------------------------ hava
## Ekran üstü yağış katmanı, yere düşen damla sıçramaları ve kesinti gecesi için kahramanın el feneri.
func _setup_weather() -> void:
	wx_layer = CanvasLayer.new()
	wx_layer.layer = 1
	wx_layer.visible = false
	add_child(wx_layer)
	precip = ColorRect.new()
	precip.set_anchors_preset(Control.PRESET_FULL_RECT)
	precip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pm := ShaderMaterial.new()
	pm.shader = load("res://shaders/precip.gdshader")
	pm.set_shader_parameter("rain_tex", load("res://assets/fx/rain.png"))
	pm.set_shader_parameter("snow_tex", load("res://assets/fx/snow.png"))
	precip.material = pm
	wx_layer.add_child(precip)
	splash = CPUParticles2D.new()
	splash.emitting = false
	splash.amount = 140
	splash.lifetime = 0.26
	splash.texture = load("res://assets/fx/splash.png")      # tools/splash_tex.py: sekiz karelik taç sıçraması
	var sm := CanvasItemMaterial.new()
	sm.particles_animation = true
	sm.particles_anim_h_frames = 8
	sm.particles_anim_v_frames = 1
	sm.particles_anim_loop = false
	splash.material = sm
	splash.anim_speed_min = 1.0
	splash.anim_speed_max = 1.0
	splash.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	var r: Rect2 = iso.map_rect()
	splash.position = r.get_center()
	splash.emission_rect_extents = r.size * 0.5
	splash.gravity = Vector2.ZERO
	splash.scale_amount_min = 0.12
	splash.scale_amount_max = 0.24
	splash.color = Color(0.72, 0.80, 0.94, 0.5)
	splash.z_index = -4090
	splash.z_as_relative = false
	top_layer.add_child(splash)
	torch = Beams.hand(Color(1.0, 0.94, 0.8), 0.15)
	torch.z_index = 3985
	torch.z_as_relative = false
	torch.visible = false
	top_layer.add_child(torch)


func _torch_off() -> void:
	torch_dir = Vector3.ZERO
	if torch:
		torch.visible = false
	RenderingServer.global_shader_parameter_set("torch_p", Vector4.ZERO)


## El feneri: havadaki huzme (Beams.hand) ve sahneye gerçekten düşen koni ışık (fxlight: fx_torch).
func _aim_torch(delta: float) -> void:
	var lp = hero.view.gun_point("lz")
	var mp: Vector2 = lp if lp != null else _muzzle_point(hero)
	var tpos := aim
	var tz := height_at(aim) + m(0.4)
	if hero_target != null and hero_target.alive():
		tpos = hero_target.pos
		tz = hero_target.z + m(1.3)
	if reload_t > 0.0:      # şarjör değişirken namlu, fenerle birlikte yere bakar
		var r: float = clampf(reload_t / maxf(0.01, hero_stats.get("reload", 1.0)), 0.0, 1.0)
		var w := clampf(sin(r * PI) * 1.6, 0.0, 1.0)
		tpos = tpos.lerp(hero.pos + hero.face * m(4.5), w)
		tz = lerpf(tz, 0.0, w)
	var foot: Vector2 = iso.screen(hero.pos + hero.face * m(0.5), 0.0)
	var from := Vector3(mp.x, foot.y / iso.se, maxf((foot.y - mp.y) / iso.ce, 10.0))
	var g: Vector2 = iso.screen(tpos, 0.0)
	var dir := (Vector3(g.x, g.y / iso.se, tz) - from).normalized()
	torch_dir = torch_dir.slerp(dir, clampf(delta * 12.0, 0.0, 1.0)) if torch_dir != Vector3.ZERO else dir
	var amp := night_amt * (0.97 + 0.03 * sin(t * 37.0))
	RenderingServer.global_shader_parameter_set("torch_p", Vector4(from.x, from.y, from.z, 2.6 * amp))
	RenderingServer.global_shader_parameter_set("torch_d", Vector4(torch_dir.x, torch_dir.y, torch_dir.z, 0.0))
	# huzme ekranda aynı doğrultuda uzar, ucunda dağılıp kaybolur
	var far := from + torch_dir * m(11.0)
	var tip := Vector2(far.x, far.y * iso.se - far.z * iso.ce)
	torch.position = mp
	torch.rotation = ((laser_end if laser_init else tip) - mp).angle()
	torch.scale = Vector2((tip - mp).length(), m(1.55))
	torch.modulate.a = 1.0


func set_weather(kind: String) -> void:
	weather = kind
	wx = Vector4.ZERO
	flash_t = -1.0
	power_t = 0.0
	var pm := precip.material as ShaderMaterial
	var fogm := game.fog.material as ShaderMaterial
	fogm.set_shader_parameter("thick", 0.0)
	fogm.set_shader_parameter("bank", 0.0)
	beams.set_fog(kind == "fog")
	_dark_fires(kind == "blackout")
	wx_layer.visible = false
	splash.emitting = false
	_torch_off()
	game.sfx.weather("")
	match kind:
		"rain", "storm":
			wx.x = 0.8      # akşam başladı; birikintiler gece boyu büyür
			_ground_tex("wet", Image.FORMAT_RGBA8)
			wx_layer.visible = true
			pm.set_shader_parameter("mode", 0.0)
			pm.set_shader_parameter("amount", 0.8 if kind == "rain" else 1.0)
			pm.set_shader_parameter("slant", 0.16 if kind == "rain" else 0.34)
			splash.emitting = true
			splash.amount = 260 if kind == "rain" else 420
			game.sfx.weather("rain", -9.0 if kind == "rain" else -5.0)
			thunder_t = rng.randf_range(6.0, 14.0) if kind == "storm" else rng.randf_range(14.0, 30.0)
		"snow":
			wx.y = 0.52      # akşamdan beri yağıyor
			_ground_tex("snow", Image.FORMAT_L8)
			wx_layer.visible = true
			pm.set_shader_parameter("mode", 1.0)
			pm.set_shader_parameter("amount", 0.85)
			pm.set_shader_parameter("slant", 0.3)
			game.sfx.weather("storm", -14.0)
		"fog":
			fogm.set_shader_parameter("thick", 0.78)
			fogm.set_shader_parameter("bank", 0.78 if special.kind == "sisdev" else 0.0)
		"blackout":
			power_t = 0.01
	RenderingServer.global_shader_parameter_set("weather", wx)


## Lambalar sönünce geceyi varillerdeki ateş aydınlatır.
func _dark_fires(on: bool) -> void:
	for n in dark_fires:
		n.queue_free()
	dark_fires.clear()
	if not on:
		return
	for f in game.front_fx:
		if f["kind"] == "fire" and f.get("as", "drum") == "drum":
			var at := Vector3(f["p"][0], f["p"][1], f["p"][2])
			dark_fires.append(fx.fire(iso.screen(Vector2(at.x, at.y), at.z), 0, float(f.get("s", 1.0)), null, {"as": "dark", "at": at}))


## Karın tutunma ve yağmurun birikme haritaları yalnız o havada bellektedir.
func _ground_tex(map: String, fmt: Image.Format) -> void:
	if ride.on:
		return
	var im: Image = game.Maps.image(game.front_stage_loaded, map, fmt)
	if im:
		(map_spr.material as ShaderMaterial).set_shader_parameter(map + "_map", ImageTexture.create_from_image(im))


func clear_weather() -> void:
	set_weather("clear")


## Sisi içinden aydınlatan ışıklar (kule ışıldağı, caddedeki ışık havuzu, teras lambası, ateş varili): yerleri ekrana göre, city.gd "fog_lamps".
func _fog_lamps() -> void:
	var fm := game.fog.material as ShaderMaterial
	var sz := get_viewport_rect().size
	var xf := get_viewport_transform() * global_transform
	var v: Array[Vector4] = []
	var c: Array[Color] = []
	for q in data.C["fog_lamps"]:
		var p: Vector2 = xf * (q[0] as Vector2)
		v.append(Vector4(p.x / sz.x, p.y / sz.y, float(q[1]) * xf.get_scale().x * 594.0 / sz.y, q[2]))
		c.append(q[3])
	fm.set_shader_parameter("asp", sz.x / sz.y)
	fm.set_shader_parameter("terr", (xf * Vector2(-205.0, 0.0)).x / sz.x)
	fm.set_shader_parameter("lamp", v)
	fm.set_shader_parameter("lamp_c", c)


## Hava çarpanı: ekibin isabeti (yağmurda, karda, karanlıkta düşer).
func wx_acc() -> float:
	return _wx_acc() * (0.86 if ride.on else 1.0)      # sallanan vagonda nişan zor tutulur


func _wx_acc() -> float:
	match weather:
		"rain":
			return 0.92
		"storm":
			return 0.86
		"snow":
			return 0.93
		"blackout":
			return 0.84
		"fog":
			return 0.95
	return 1.0


func _update_weather(delta: float) -> void:
	if weather == "fog":
		_fog_lamps()
	if weather == "clear" or weather == "fog":
		return
	var pm := precip.material as ShaderMaterial
	pm.set_shader_parameter("night", night_amt)
	if weather == "snow":
		wx.y = lerpf(0.52, 0.9, clampf(t / 130.0, 0.0, 1.0))
	if weather == "rain" or weather == "storm":
		wx.x = lerpf(0.8, 1.0, clampf(t / 110.0, 0.0, 1.0))
		thunder_t -= delta
		if thunder_t <= 0.0:
			thunder_t = rng.randf_range(6.0, 15.0) if weather == "storm" else rng.randf_range(16.0, 34.0)
			flash_t = 0.0
			var dl := rng.randf_range(0.3, 2.8)
			var vol := -2.0 - dl * 4.0
			get_tree().create_timer(dl).timeout.connect(func(): game.sfx.play("thunder", vol, 0.08, 500))
		if flash_t >= 0.0:
			flash_t += delta
			var f := 0.85 * exp(-flash_t * 14.0)
			if flash_t > 0.13:
				f += 0.65 * exp(-(flash_t - 0.13) * 9.0)
			wx.w = f * night_amt
			pm.set_shader_parameter("flash", clampf(f, 0.0, 1.0))
			if flash_t > 0.9:
				flash_t = -1.0
				wx.w = 0.0
	if weather == "blackout":
		# gece başında elektrik gider: lambalar titrer, sonra sönük kalır
		if power_t > 0.0:
			power_t += delta
			if power_t > 2.0 and power_t < 3.6:
				wx.z = 0.0 if rng.randf() < 0.45 else 0.85
			elif power_t >= 3.6:
				wx.z = 1.0
				power_t = -1.0
				game.sfx.play("power_down", -6.0)
				fx.popup(iso.screen(hero.pos, hero.z) + Vector2(0, -110), "ELEKTRİK GİTTİ", Color(0.8, 0.85, 1.0), 16, 30)
		var on: bool = wx.z > 0.5 and hero != null and hero.alive() and night_amt > 0.3
		if on and not torch.visible:
			game.sfx.play("flashlight", -12.0)
		torch.visible = on
		if on:
			_aim_torch(delta)
		else:
			_torch_off()
	RenderingServer.global_shader_parameter_set("weather", wx)


func _alive_count() -> int:
	var c := 0
	for z in zombies:
		if z.alive():
			c += 1
	return c


func remaining() -> int:
	return plan.size() - plan_i + _alive_count() + special.pending()


# ------------------------------------------------------------------ doğma
func _spawn(_delta: float) -> void:
	# sürü uyarısı: ilk zombisinden bir buçuk saniye önce
	for i in range(plan_i, mini(plan_i + 6, plan.size())):
		if (plan[i] as Array).size() > 2 and str(plan[i][2]) != "ledge" and t > 4.5 + plan[i][1]:
			(plan[i] as Array).resize(2)
			if not talk.shout("suru"):      # haberi ekipten biri bağırır; kimse yoksa yazı çıkar
				game.hud.toast("SÜRÜ GELİYOR", Color(1.0, 0.45, 0.32), 2.4)
			game.sfx.play("roar_boss", -13.0, 0.12)
			game.sfx.play("growl", -8.0, 0.1)
	while plan_i < plan.size() and t > 6.0 + plan[plan_i][1]:
		if Ride.Raiders.KINDS.has(plan[plan_i][0]):
			ride.raid.spawn(plan[plan_i][0])
			plan_i += 1
			continue
		var ns: Array = night_sheets.get(plan[plan_i][0], ["walker"])
		if hum.only_ready(ns).is_empty() and hum.waiting(ns):
			break      # sayfası arka planda yükleniyor: gelişi biraz gecikir, oyun takılmaz
		_spawn_one(plan[plan_i][0])
		if (plan[plan_i] as Array).size() > 2 and str(plan[plan_i][2]) == "ledge":
			ride.ledge(zombies[-1])
		plan_i += 1


func _spawn_one(kind: String) -> void:
	var sp: Array = L["spawns"]
	# hepsi caddenin uzak ucundan gelir; boss tam ortadan
	var w: Array = ride.LANES if ride.on else [5.0, 2.0, 2.0]
	if kind == "boss":
		w = [1.0, 0.0, 0.0]
	var tot := 0.0
	for x in w:
		tot += x
	var r := rng.randf() * tot
	var gi := 0
	for i in w.size():
		r -= w[i]
		if r <= 0.0:
			gi = i
			break
	var g: Dictionary = sp[gi]
	var a := Vector2(g["a"][0], g["a"][1])
	var b := Vector2(g["b"][0], g["b"][1])
	var p := a.lerp(b, rng.randf())
	var blk: Array = L["block"]
	p.y = clampf(p.y, blk[2] + m(0.4), blk[3] - m(0.4))
	var z := Zombie.new()
	zid += 1
	z.id = zid
	z.kind = kind
	z.spec = data.ZOMBIES[kind]
	var sheet_list: Array = night_sheets.get(kind, ["walker"])
	var in_mem: Array = hum.only_ready(sheet_list)
	if not in_mem.is_empty():
		sheet_list = in_mem
	var si := rng.randi() % sheet_list.size()
	if kind == "boss" and not boss_list.is_empty():      # sayfası yüklenemediyse huyu yine kendisinindir
		z.boss = boss_list[boss_i % boss_list.size()]
		si = maxi(0, sheet_list.find(z.boss))
		boss_i += 1
	elif sheet_list.size() > 1 and sheet_list[si] == last_sheet.get(kind, ""):      # aynı görünüş art arda gelmesin
		si = (si + 1) % sheet_list.size()
	var sheet: String = sheet_list[si]
	last_sheet[kind] = sheet
	z.max_hp = z.spec["hp"] * data.night_hp(hard_n) * mercy_k
	z.dmg = z.spec["dmg"] * dmg_k * mercy_k
	z.dmg_def = z.spec["dmg"] * data.night_dmg(hard_n, 0.3) * mercy_k
	if kind == "boss":      # devin canı ve vuruşu daha yavaş büyür: gece tek vuruşta bitmesin
		var bn := hard_n - 3 if game.endless.on() else hard_n
		z.max_hp = z.spec["hp"] * pow(data.night_hp(bn), 0.72) * mercy_k * (0.76 if bn < 10 else (0.88 if bn < 15 else (0.7 if bn < 20 else 0.6)))      # ilk dev tanışma niyetine
		z.dmg = z.spec["dmg"] * lerpf(1.0, dmg_k, 0.4) * mercy_k
	if OS.get_environment("ST_KIND").contains(":"):
		z.max_hp *= float(OS.get_environment("ST_KIND").get_slice(":", 1))
	z.hp = z.max_hp
	z.speed = m(z.spec["speed"]) * rng.randf_range(0.85, 1.15) * data.night_speed(hard_n) * (0.88 if weather == "snow" else 1.0)
	z.r = m(z.spec["r"])
	z.reward = z.spec["reward"]
	z.pos = p
	z.enter_kind = g["enter"]
	z.state = "enter"
	z.z = -m(1.4) if z.enter_kind == "climb" else 0.0
	z.lane_y = clampf(p.y + rng.randf_range(-m(3), m(3)), blk[2] + m(0.5), blk[3] - m(0.5))
	z.wobble = rng.randf() * TAU
	z.idle_ph = rng.randf() * 3.0
	z.anim = rng.randf() * 8.0
	z.sheet = sheet
	z.voice_cd = 0.8 if kind == "boss" else rng.randf_range(1.0, 6.0)
	if kind == "boss":
		_boss_arrive(z)
	z.view = _new_view(sheet)
	z.view.set_fade(0.0)
	zed.begin(z)
	zombies.append(z)


# ------------------------------------------------------------------ zombi
func _build_grid() -> void:
	grid.clear()
	for z in zombies:
		if z.alive() and z.state != "enter":
			var k := Vector2i(int(z.pos.x / 48.0), int(z.pos.y / 48.0))
			if not grid.has(k):
				grid[k] = []
			grid[k].append(z)


func _update_zombie(z, delta: float) -> void:
	if z.state == "dead":
		return
	if z.veh:
		ride.raid.tick(z, delta)
		return
	z.view.tick(delta)
	if z.hid:
		return
	z.voice_cd -= delta
	if z.voice_cd <= 0.0:
		_zombie_voice(z)
	if z.flash > 0.0:
		z.flash -= delta
		z.view.set_flash(Color(1.0, 0.86, 0.74, clampf(z.flash * 1.4, 0.0, 0.1)))
	elif z.burn > 0.0:
		z.view.set_flash(Color(1.0, 0.5, 0.18, 0.2 + 0.08 * sin(t * 20.0)))
		z.soot = minf(z.soot + delta * 0.15, 0.85)      # yandığı süre kadar kavrulur
		z.view.param("char_k", z.soot)
	else:
		z.view.set_flash(Color(1, 1, 1, 0))
	if z.burn > 0.0:
		z.burn -= delta
		_hurt(z, 12.0 * delta * (1 + lvl("yanici")) * 0.6, Vector2.ZERO, false, true)
		if z.burn <= 0.0 and z.burn_fx:
			z.burn_fx.queue_free()
			z.burn_fx = null
			z.flail = false
		if z.state == "dead":
			return
	if zed.act_tick(z, delta):
		return
	if z.stagger > 0.0:
		z.stagger -= delta
	if z.hit_t > 0.0:
		z.hit_t -= delta
	var spd: float = z.speed * (0.0 if z.stagger > 0.0 else 1.0)
	if z.slow > 0.0:
		z.slow -= delta
		spd *= 0.45
	if z.frenzy > 0.0:
		z.frenzy -= delta
		spd *= 1.45
	if z.kind == "boss":
		_boss_phase(z)
		if z.phase >= 2:
			spd *= 1.4
		spd = _boss_skill(z, delta, spd)
		if z.charge != "" and giants.pose(z):      # köz savurma, kanca, çığlık: olduğu yerde
			_separate(z)
			_place(z)
			return
	if z.flail and z.burn > 0.0:
		spd = maxf(spd, m(1.5))
	spd *= zed.pace(z)
	if ride.on:
		ride.zombie(z, spd, delta)
		return
	var target: Vector2 = z.pos
	var bx: float = L["barricade_x"]
	var blk: Array = L["block"]
	match z.state:
		"enter":
			z.t += delta
			z.view.set_fade(minf(1.0, z.t / 0.6))
			if z.enter_kind == "climb":
				z.z = minf(0.0, -m(1.4) + z.t * m(1.4) / 1.1)
				z.face = Vector2(-1, 0)
				zed.climb(z, delta * 0.7)
				z.pos.x -= delta * m(0.3)
				if z.t >= 1.1:
					z.z = 0.0
					z.state = "walk"
			else:
				if z.t >= 0.6:
					z.state = "walk"
				target = Vector2(z.pos.x - m(1), z.lane_y)
				_move(z, target, spd, delta)
			_place(z)
			return
		"walk":
			if z.pos.x < bx - m(0.2):
				z.state = "breach"
			else:
				var gu = special.bait(z) if special.kind == "yarali" and z.kind != "boss" else null      # yakındaki yaralıya yönelir
				if gu != null:
					if z.pos.distance_to(gu.pos) < z.r + m(0.55):
						z.state = "attack"
						z.target_def = gu
						z.atk_cd = 0.35
					target = gu.pos
				var gap: float = bar.nearest_gap(z.pos.y)
				if gu != null:
					pass
				elif gap != INF and absf(gap - z.pos.y) < m(4.5):
					target = Vector2(bx - m(1.2), gap)
				else:
					var si: int = bar.seg_at(z.lane_y)
					var s: Dictionary = bar.segs[si]
					var ty := clampf(z.lane_y, maxf(s["y0"], blk[2]) + z.r, minf(s["y1"], blk[3]) - z.r)
					target = Vector2(bx + m(0.55) + z.r, ty)
					if z.pos.distance_to(target) < m(0.5) or (z.pos.x < bx + m(0.75) + z.r and absf(z.pos.y - ty) < m(1.0)):
						z.target_seg = si
						z.atk_cd = rng.randf_range(0.2, 0.8)
						if z.spec.get("climb", false) and not z.legless and z.view.has("over"):
							# tırmanıcı: siperi dövmez, tutunup üstünden aşar (o sırada açıkta kalır)
							z.state = "climb"
							z.t = -1.0      # önce duvarın dibine sokulur
						else:
							z.state = "siege"
		"climb":
			_climb(z, delta, spd)
			_place(z)
			return
		"siege":
			if bar.breached(z.target_seg) or (z.target_seg == bar.gate and bar.gate_open()):
				z.state = "walk"
			else:
				z.face = Vector2(-1, 0)
				z.atk_cd -= delta
				zed.attack(z, 1.0 - clampf(z.atk_cd / z.spec["rate"], 0.0, 1.0), z.strikes)
				if z.atk_cd <= 0.0:
					z.strikes += 1
					z.atk_cd = z.spec["rate"] * rng.randf_range(0.85, 1.15) * (0.7 if z.frenzy > 0.0 else 1.0)
					var bdmg: float = z.dmg * (2.6 if z.phase >= 2 else 1.0)
					bar.damage(z.target_seg, bdmg, z.pos.y)
					if z.kind == "boss":
						fx.shake(3.0 if z.phase >= 2 else 1.5)
						fx.dust(iso.screen(z.pos + Vector2(-m(0.6), 0), z.z), z.view.z_index + 2, Color(0.42, 0.38, 0.33), 1.4, 1.3)
					_snd("impact_" + bar.snd_id(), z.pos, z.z, -9.0, 0.15, 40)
				_separate(z)
				_place(z)
				return
		"breach":
			var d = _nearest_defender(z.pos)
			if d == null:
				target = Vector2(L["door"][0], L["door"][1])
			else:
				target = _path_to(z, d.pos, d.z)
				var dz: float = absf(d.z - z.z)
				if z.pos.distance_to(d.pos) < z.r + m(0.55) and dz < m(0.7):
					z.state = "attack"
					z.target_def = d
					z.atk_cd = 0.3
		"attack":
			var d = z.target_def
			if d == null or not d.alive() or z.pos.distance_to(d.pos) > z.r + m(0.9):
				z.state = "breach" if z.pos.x < bx else "walk"
			else:
				z.face = (d.pos - z.pos).normalized()
				z.atk_cd -= delta
				zed.attack(z, 1.0 - clampf(z.atk_cd / z.spec["rate"], 0.0, 1.0), z.strikes)
				if z.atk_cd <= 0.0:
					z.strikes += 1
					z.atk_cd = z.spec["rate"]
					_hurt_def(d, z.dmg_def, z)
				_place(z)
				return
	# tel: yavaşlatır ve keser
	if z.state == "walk" and absf(z.pos.x - bar.wire_x) < m(0.6) and bar.wire_active(z.pos.y):
		z.slow = 0.3
		_hurt(z, 7.0 * lvl("tel") * delta * 3.0, Vector2.ZERO, false, true)
		bar.damage_wire(bar.seg_at(z.pos.y), 9.0 * delta * z.spec["mass"])
		if rng.randf() < delta * 2.0:
			gore.hit(z.pos, z.z, m(0.4), Vector2(1, 0), 0.4)
		if rng.randf() < delta * 0.35:
			zed.stumble(z)      # tele takılıp kapaklanır
	if z.state == "dead":
		return
	if z.state == "walk" and z.act == "" and rng.randf() < delta * (0.012 if z.kind != "runner" else 0.03):
		zed.stumble(z)
	_move(z, target, spd, delta)
	_place(z)


## Zombiler sürekli inlemez: her birinin kendi aralığı var, hepsi için saniyede sınırlı ses hakkı (kalabalıkta
## uğultu olur ama boğmaz). Yürürken inilti, siperde/saldırıda hırıltı, koşucu çığlık, iri olanlar kükrer.
func _zombie_voice(z) -> void:
	var n := "moan"
	var db := -15.0
	var cd := rng.randf_range(4.0, 9.0)
	var busy: bool = z.state == "siege" or z.state == "attack"
	match z.kind:
		"boss":
			n = "roar_boss"
			db = -3.0
			cd = rng.randf_range(7.0, 11.0)
		"brute":
			n = "roar" if rng.randf() < 0.6 else "growl"
			db = -8.0
			cd = rng.randf_range(4.0, 8.0)
		"runner", "climber", "charred":
			n = "scream" if not busy or rng.randf() < 0.3 else "attack"
			db = -12.0
			cd = rng.randf_range(2.5, 5.5)
		"bloater":
			n = "die" if rng.randf() < 0.5 else "growl"   # ıslak, köpüklü hırıltı
			db = -13.0
			cd = rng.randf_range(3.0, 6.0)
		"crawler":
			n = "growl" if busy or rng.randf() < 0.4 else "moan"
			db = -16.0
			cd = rng.randf_range(3.5, 7.0)
		"soldier":
			n = "growl" if busy else "moan"
			db = -13.0
			cd = rng.randf_range(3.0, 7.0)
		_:
			if busy:
				n = "growl" if rng.randf() < 0.6 else "attack"
				db = -13.0
				cd = rng.randf_range(1.8, 4.0)
	z.voice_cd = cd
	if z.state == "enter" or voice_budget < 1.0:
		return
	voice_budget -= 1.0
	_snd(n, z.pos, z.z, db, 0.07, 150)


## Dünyadaki bir noktadan ses: kahramana uzaklığa göre kısılır, ekrandaki yerine göre sağdan/soldan gelir.
func _snd(n: String, wp: Vector2, zh: float, db := 0.0, pv := 0.1, gap := 28) -> void:
	var hp_: Vector2 = hero.pos if hero != null else wp
	game.sfx.play_at(n, to_global(iso.screen(wp, zh)), wp.distance_to(hp_) / PM, db, pv, gap)


## fx katmanındaki ekran noktası için (kovan, sekme): uzaklık ekrandaki mesafeden kestirilir.
func _snd_screen(n: String, sp: Vector2, db: float, pv: float, gap: int) -> void:
	var hs: Vector2 = iso.screen(hero.pos, hero.z) if hero != null else sp
	game.sfx.play_at(n, to_global(sp), sp.distance_to(hs) / PM * 1.3, db, pv, gap)


func _path_to(z, tp: Vector2, tz: float) -> Vector2:
	var xs: float = L["stair_x"]
	var xt: float = L["terrace_x"]
	var sm := stair_mid()
	if not g_via.is_empty() and z.z > g_zt * 0.8 and tz > m(1.0) and on_wagon(z.pos) != on_wagon(tp):      # rampa ile vagon arası: köprüden
		var a: Vector2 = g_via[0] if on_wagon(tp) else g_via[1]
		var b: Vector2 = g_via[1] if on_wagon(tp) else g_via[0]
		return b if absf(z.pos.x - a.x) < m(0.35) and (z.pos.y - a.y) * (b.y - a.y) > -m(8.0) else a
	if tz > m(1.0) and z.pos.x > xt and not on_wagon(z.pos):
		# merdivenin altına gel, hizalan, sonra çık
		if z.z < m(0.15) and (z.pos.x > xs + m(0.5) or absf(z.pos.y - sm) > m(0.35)):
			return Vector2(xs + m(0.35), sm)
		return Vector2(xt - m(0.4), sm)
	if tz < m(1.0) and z.z > m(0.15):
		# terastan aşağıdaki adama: yine merdivenden
		if z.pos.x < xt and absf(z.pos.y - sm) > m(0.3):
			return Vector2(xt - m(0.5), sm)
		return Vector2(xs + m(0.4), sm)
	return tp


func _nearest_defender(p: Vector2):
	var best = null
	var bd := INF
	for d in defenders:
		if d.alive() and d.state != "walk" and not d.perch:
			var dd: float = p.distance_squared_to(d.pos) + (0.0 if d.post_z < 1.0 else m(3) * m(3))
			if dd < bd:
				bd = dd
				best = d
	return best


func _move(z, target: Vector2, spd: float, delta: float) -> void:
	var to: Vector2 = target - z.pos
	var dist: float = to.length()
	var dirv: Vector2 = to / dist if dist > 0.5 else Vector2.ZERO
	# zombi sallantısı
	z.wobble += delta * 1.7
	if z.kind != "runner" and z.kind != "climber":
		dirv = dirv.rotated(sin(z.wobble) * (0.18 if z.kind != "crawler" else 0.08))
	var steer: Vector2 = dirv
	# engellerden sıyrıl
	var zp: Vector2 = z.pos
	var zr: float = z.r + 1.2 * PM
	for o in g_obs:
		var ox := zp.x - o.x
		var oy := zp.y - o.y
		var near: float = o.z + zr
		if absf(ox) > near or absf(oy) > near:
			continue
		var dl := sqrt(ox * ox + oy * oy)
		if dl < near and dl > 0.01:
			var push: float = (near - dl) / (1.2 * PM)
			var tang := Vector2(-oy, ox) / dl
			if tang.dot(dirv) < 0:
				tang = -tang
			steer += (Vector2(ox, oy) / dl * 0.9 + tang * 0.8) * push
	if steer.length() > 0.01:
		steer = steer.normalized()
	z.vel = z.vel.lerp(steer * spd, minf(1.0, delta * 6.0))
	z.pos += z.vel * delta
	if (z.id + frame_n) & 1:      # itişme iki karede bir (iki kat adımla)
		_separate(z)
	_constrain(z)
	z.z = height_at(z.pos) if z.state != "enter" or z.enter_kind != "climb" else z.z
	var moved: float = z.vel.length() * delta
	if moved > 0.01:
		z.face = z.vel.normalized()
	if z.vel.length() < 4.0:
		zed.idle(z)
	else:
		zed.walk(z, moved)


func _separate(z) -> void:
	var p: Vector2 = z.pos
	var r0: float = z.r
	var ms: float = z.spec["mass"]
	var kx := int(p.x / 48.0)
	var ky := int(p.y / 48.0)
	for dx in range(-1, 2):
		for dy in range(-1, 2):
			var cell = grid.get(Vector2i(kx + dx, ky + dy))
			if cell == null:
				continue
			for o in cell:
				if o == z:
					continue
				var dv: Vector2 = p - o.pos
				var rr: float = (r0 + o.r) * 0.92
				var dl := dv.length_squared()
				if dl < rr * rr and dl > 0.0001:
					var d := sqrt(dl)
					var mo: float = o.spec["mass"]
					p += dv * ((rr - d) / d * mo / (ms + mo) * 0.95)
	z.pos = p


## Son söz: sağlam bölümün içinden kimse geçmez. Yan yalnız gedikte, açık kapıda ya da siperin üstünde değişir.
func _hold_side(z) -> void:
	var s := 1 if z.pos.x >= bar.x else -1
	if s == z.side:
		return
	if z.side == 0 or z.top or z.state == "climb" or bar.passable(z.pos.y):
		z.side = s
	else:
		z.pos.x = bar.x + z.side


## Vuruş ve patlama itmesi: sağlam siperin öbür yanına geçiremez.
func _shove(z, d: Vector2) -> void:
	var to: Vector2 = z.pos + d
	if (z.pos.x - bar.x) * (to.x - bar.x) < 0.0 and not bar.passable(to.y):
		to.x = z.pos.x
	var from: Vector2 = z.pos
	z.pos = to
	keep_off(z, from)


func _constrain(z) -> void:
	var p: Vector2 = z.pos
	var r: float = z.r
	p.y = clampf(p.y, g_by0 + r * 0.6, g_by1 - r * 0.6)
	p.x = minf(p.x, g_quay)
	if p.x < g_dx:
		p = _decks(p, r, z.z > g_zt * 0.8)
		if on_wagon(p) and z.z > g_zt * 0.8:
			z.pos = p
			return
	if p.x < g_bx + 0.45 * PM + r * 0.5:      # siper hattı ve gerisi
		if p.x > g_bx - 0.6 * PM and z.state != "climb" and not bar.passable(p.y):
			var gp: float = bar.near_gap(p.y) if z.side < 0 or z.state == "breach" else INF
			if gp != INF and p.x < g_bx + 0.5 * PM:      # gedikten geçerken kalabalık yandaki yığının içine itemez
				p.y = gp
			elif z.side < 0:
				p.x = g_bx - 0.6 * PM
			else:
				p.x = g_bx + 0.45 * PM + r * 0.5
		# teras duvarı ve merdiven yanakları
		if p.x < g_xs and p.x > g_xt - 0.2 * PM:
			if z.z > 0.12 * PM:
				# merdivenin üstünde: korkuluklar arasında kal
				p.y = clampf(p.y, g_sy0 + r * 0.6, g_sy1 - r * 0.6)
			elif p.y > g_sy0 - r and p.y < g_sy1 + r and p.x < g_xs - 0.35 * PM:
				p.y = g_sy0 - r if p.y < stair_mid() else g_sy1 + r
		if z.z < 0.3 * PM and p.x < g_xt + r and not (p.y > g_sy0 and p.y < g_sy1):
			p.x = g_xt + r
		if p.x < g_facade:
			p.x = g_facade
	z.pos = p


## İtilen, savrulan, siperden atlayan zombi yüksek döşemenin (vagon, kule) içine düşmez, kenarında kalır. from: önceki yeri.
func keep_off(z, from: Vector2) -> void:
	if z.pos.x < g_dx and not (z.z > g_zt * 0.8 and (on_wagon(from) or g_decks[2].has_point(from) or g_decks[1].has_point(from) or from.x < g_xt)):
		z.pos = _decks(z.pos, z.r * 0.6, false)


## Yüksek döşemeler: yerdeki zombi vagonun ve kulenin içine giremez; rampadaki, vagona yalnız köprüden geçer ve kenardan düşmez.
func _decks(p: Vector2, r: float, up: bool) -> Vector2:
	var w := g_decks[0]
	var br := g_decks[1]
	for i in ([2] if up else [0, 2]):
		var q: Rect2 = g_decks[i].grow(r)
		if q.has_point(p):
			var ey := q.end.y - p.y if i == 0 else p.y - q.position.y      # açık yanları: vagonun güneyi, kulenin kuzeyi
			if q.end.x - p.x < ey:
				p.x = q.end.x
			else:
				p.y = q.end.y if i == 0 else q.position.y
	if up and p.y < g_ty:
		if p.y > (w.end.y + br.end.y) * 0.5 and (p.x < br.position.x or p.x > br.end.x):
			p.y = g_ty
		elif p.x < br.position.x or p.x > br.end.x or p.y < w.end.y:
			p = p.clamp(w.position + Vector2(r, r) * 0.6, Vector2(w.end.x - r * 0.6, w.end.y - 1.0))
	return p


const HIT_T := 0.3


## Tırmanıcının siperi aşması: dibine sokulur, ellerini torbalara atar, karnının üstünde asılır, öbür yana ellerinin üstüne düşer.
## Kök yolu ve duvar yüksekliği çizimle aynı (tools/blender/clips.py OVER, z_over).
const OVER_X := Vector2(0.62, -0.80)
const OVER_T := 2.3


func _climb(z, delta: float, spd: float) -> void:
	z.face = Vector2(-1, 0)
	var bx: float = L["barricade_x"]
	z.z = minf(0.0, height_at(z.pos))
	if z.t < 0.0:
		var x1: float = bx + m(OVER_X.x)
		var st: float = minf(absf(z.pos.x - x1), maxf(spd, m(0.5)) * delta)
		z.pos.x = move_toward(z.pos.x, x1, st)
		zed.walk(z, st)
		if absf(z.pos.x - x1) < 0.5:
			z.t = 0.0
			z.top = true
			_snd("climb", z.pos, z.z, -13.0, 0.1, 120)
		return
	var t0: float = z.t
	z.t += delta / OVER_T * (1.45 if z.frenzy > 0.0 else 1.0) * (0.3 if z.stagger > 0.0 else 1.0)
	var u := clampf(z.t, 0.0, 1.0)
	var e: float = u + 0.075 * sin(TAU * u)      # atılış hızlı, duvarın üstünde debelenirken yavaş, düşüş hızlı
	z.pos.x = bx + m(lerpf(OVER_X.x, OVER_X.y, e))
	keep_off(z, Vector2(bx, z.pos.y))
	zed.vault(z, e)
	if e > 0.22 and e < 0.68 and bar.breached(bar.seg_at(z.pos.y)):      # altındaki parça çöktü: molozla birlikte iner
		zed.fall_off(z, 20.0, 5.0)
		return
	if t0 < 0.42 and z.t >= 0.42:      # ağırlığı torbaların üstüne biner
		fx.dust(iso.screen(Vector2(bx, z.pos.y), m(1.05)), z.view.z_index + 1, Color(0.4, 0.37, 0.32), 0.35, 0.5)
		_snd("climb", z.pos, z.z, -15.0, 0.1, 120)
	if t0 < 0.8 and z.t >= 0.8:      # elleri ve göğsü yere vurur
		fx.dust(iso.screen(Vector2(z.pos.x - m(0.4), z.pos.y), z.z), z.view.z_index, Color(0.4, 0.37, 0.32), 0.6, 0.8)
		_snd("bit_rubber", z.pos, z.z, -14.0, 0.2, 80)
	if u >= 1.0:
		z.top = false
		z.state = "breach"
		z.vel = Vector2.ZERO
		zed.from_four(z)


func _place(z) -> void:
	if not ride.on:
		_hold_side(z)
	z.view.place(iso, z.pos, z.z)
	if z.top:      # siperin üstünde: duvar dilimlerinin önünde çizilir
		z.view.z_index = maxi(z.view.z_index, bar.over_z(z.pos.y) + 1)
	if z.burn_fx:      # yerine oturduktan sonra: alev bir kare geriden gelmesin
		_burn_follow(z)


# ------------------------------------------------------------------ hasar
func _hurt(z, amount: float, dir: Vector2, show_flash := true, silent := false) -> bool:
	if not z.alive() or z.hid:
		return false
	if z.veh:
		return ride.raid.hurt(z, amount, dir, show_flash)
	if z.boss != "":
		amount = giants.scale(z, amount)
	z.hp -= amount
	if z.boss != "":
		_boss_hurt(z, amount, dir)
	if show_flash:
		z.flash = 0.09
		var st: float = 0.1 / z.spec["mass"]
		z.stagger = maxf(z.stagger, st)
		# büyük isabet (canın %12'si) ya da hafif zombi: gövde geri savrulur
		if z.kind != "boss" and (amount > z.max_hp * 0.12 or z.spec["mass"] < 1.5) and z.hit_t <= 0.0 and z.state != "attack":
			zed.jolt(z, dir, hit_how == "head")
			z.stagger = maxf(z.stagger, HIT_T * 0.7)
			# koşarken ya da sendelerken vurulan yere kapaklanabilir
			if rng.randf() < (0.2 if z.spec["speed"] > 1.4 else 0.07):
				zed.stumble(z)
		if z.state != "climb":
			_shove(z, dir * m(0.12) / z.spec["mass"])
		if rng.randf() < 0.6:
			zed.wound(z)
	if z.hp <= 0.0:
		_kill(z, dir, silent)
		return true
	return false


func _kill(z, dir: Vector2, _silent: bool) -> void:
	if z.burn > 0.0:
		stats["burn"] += 1
	if ride.on:
		ride.fell(z, dir)
	elif z.state == "climb" and z.top:      # siperin üstünde vurulan havada asılı kalmaz, düşer
		zed.fall_off(z)
	z.state = "dead"
	z.dead_t = 0.0
	if z.burn_fx:
		z.burn_fx.queue_free()
		z.burn_fx = null
		if corpse_fires.size() < 5:      # tutuşmuş ölü yattığı yerde bir süre daha yanar
			var cf: Node2D = fx.fire(iso.screen(z.pos, z.z), iso.sort_z(z.pos, z.z) + 4, 1.0, null, {"as": "corpse", "at": Vector3(z.pos.x, z.pos.y, z.z), "free": true})
			fx.fire_out(cf, 2.2, 2.4)
			corpse_fires.append(cf)
	var sp: Vector2 = iso.screen(z.pos, z.z)
	var how := hit_how if dir != Vector2.ZERO else ("burn" if z.burn > 0.0 else "shot")
	zed.die(z, dir, how)
	z.view.z_index = iso.sort_z(z.pos, z.z) - 30
	if dir != Vector2.ZERO:
		gore.hit(z.pos, z.z, 46.0 if not z.legless else 14.0, dir, 1.5)
	if z.kind == "brute" or z.kind == "boss":
		fx.shake(4.0 if z.kind == "brute" else 10.0)
		fx.dust(sp, z.view.z_index, Color(0.4, 0.36, 0.3), 2.0, 1.5)
	var gain := int(round(z.reward * (1.0 + 0.15 * lvl("malzeme")) * Events.mod(game, "loot")))
	if z.kind == "boss" or (z.kind == "brute" and rng.randf() < 0.25):
		var pc := 2 if z.kind == "boss" else 1
		stats["parts"] += pc
		fx.popup(sp + Vector2(0, -60), "+%d TREN PARÇASI" % pc, Color(0.75, 0.9, 1.0), 16)
	stats["kills"] += 1
	stats["scrap"] += gain
	stats["points"] += int(z.reward) * 10
	if z.kind == "boss":
		giants.died(z)
		stats["giants"].append(z.boss)
		talk.later(0.9, func(): talk.shout("devoldu"))
	if z.spec.get("burst", false):
		var bp: Vector2 = z.pos
		var bz: float = z.z
		get_tree().create_timer(0.18).timeout.connect(func(): _bloat_burst(bp, bz, z))
	_snd("roar_boss" if z.kind == "boss" else "die", z.pos, z.z, -2.0 if z.kind == "boss" else -11.0, 0.12 if z.kind == "walker" else 0.05, 60)


## Uzuv kopması: parça gövdeden ayrılıp uçar, kopuktan kan fışkırır; kol/bacak sprite'tan da eksilir.
func _dismember(z, dirw: Vector2, kind: String) -> void:
	if z.shredded or z.veh:
		return
	var ok: bool = zed.cut_arm(z, dirw) if kind == "arm" else zed.cut_leg(z, dirw)
	if ok:
		_snd("dismember", z.pos, z.z, -7.0, 0.1, 80)
		if kind != "arm" and z.alive() and not z.legless:
			zed.to_crawl(z)
			zed.throw_z(z, dirw, 40.0, 60.0)


## Patlama kurbanı: güce ve uzaklığa göre parçalanma, uzuv kaybı ve savrulma ya da yere serilme (zed.gd).
## Patlama kodu, hasar verdikten sonra yarıçaptaki her zombi için çağırır. power: 40 mm ~1, el bombası/mayın ~2.
func _blast_victim(z, center: Vector2, radius: float, power: float) -> void:
	if z.veh:
		return
	zed.blast(z, center, radius, power)


## Patlama başına bir kez: yakındaki adamlar irkilip siner, yerde yatan cesetler savrulur.
func _blast_wave(p: Vector2, radius: float, power: float, fuel := false) -> void:
	crew.scare(p, radius, fuel)
	zed.stir(p, radius, power)


## Test (ST_FX=2): patlamanın evreleri yan yana, dondurulmuş. Üst sıra 40 mm, orta el bombası, alt havan ve en sağda yakıt varili.
func _debug_booms() -> void:
	fx.boom.set_process(false)
	var ages := [0.03, 0.1, 0.22, 0.5, 1.1, 1.8]
	for row in 3:
		for i in 6:
			var p := Vector2(bar.x + m(2.6 + i * 3.0), g_by0 + m(2.4 + row * 4.4))
			var fuel := row == 2 and i >= 4
			var free_: Array = fx.boom.blasts.filter(func(b): return not b["on"] and b["fuel"] == fuel)
			if free_.is_empty():
				var bk: String = ["he1", "he2", "he3"][i % 3]
				var s: Sprite2D = fx.boom._flip_sprite(bk)
				fx.boom.add_child(s)
				fx.boom.blasts.append({"spr": s, "mat": s.material, "book": bk, "fuel": false, "t": 0.0, "dur": 1.0, "on": false, "fade": 1.0})
			fx.explosion(p, height_at(p), m([data.AGL["radius"], 2.8, data.MORTAR["radius"] * 1.12][row]), row > 0, fuel)
			for b in fx.boom.blasts:
				if b["on"] and not b.has("shown"):
					b["shown"] = true
					b["t"] = [0.55, 1.15][i - 4] if fuel else ages[i]
	fx.boom.lights.clear()
	fx.boom._process(0.0)
	fx.boom._push_lights()
	for b in fx.boom.blasts:
		b["mat"].set_shader_parameter("crowd", 1.0)


## Test: efekt vitrini (ST_FX) — kafadan vuruş, kol/bacak kopması, yerden seken mermi, patlama, namlu.
func debug_fx() -> void:
	if OS.get_environment("ST_FX") == "2":
		_debug_booms()
		return
	if OS.get_environment("ST_FX") == "4":      # kan: sürüklenme, sürünme, sıçrama, gölcük
		for i in 10:
			var a := i * TAU / 10.0
			gore.stain("drag", Vector2(m(3.0 + (i % 5) * 2.6), m(-4.6 + (i / 5) * 3.0)), 0.0, 50.0 + i * 5.0, a, 0.3, 1.0, 0.0, 0.5)
		for j in 3:
			var q := Vector2(m(3.0 + j * 4.5), m(2.4))
			var dv := Vector2.from_angle(PI + (j - 1) * 0.5)
			for i in 10:
				gore.stain("crawl", q - dv * 19.0 * i, 0.0, randf_range(42, 58), gore.ang_of(dv) + randf_range(-0.09, 0.09), 0.12, randf_range(0.7, 1.0) * (1.0 - i * 0.05), 0.0, randf_range(0.4, 0.6))
		for i in 4:
			gore.stain("pool", Vector2(m(3.0 + i * 3.0), m(5.0)), 0.0, 52.0, INF, 3.0)
			gore.stain("splat", Vector2(m(4.5 + i * 3.0), m(4.6)), 0.0, 52.0, INF, 0.1)
			gore.stain("cast", Vector2(m(4.5 + i * 3.0), m(5.8)), 0.0, 60.0, 0.6 * i, 0.1, 1.0, 0.0, 0.8)
		return
	if OS.get_environment("ST_FX") == "3":      # yanan benzin (yeni tutuşan ve eskisi), yanan zombiler, varil, çukurlar
		_fire_area(Vector2(m(3.2), m(-1.0)), m(1.9), 60.0, 0.0, true)
		_fire_area(Vector2(m(8.0), m(1.6)), m(1.9), 60.0, 0.0)
		_explode_barrel({"p": Vector2(m(12.0), m(-1.2)), "spr": _prop("barrel0", Vector2(m(12.0), m(-1.2)), 0.0), "hp": 0})
		for i in 6:
			fx.scar("c", Vector2(m(4.0 + i * 2.0), m(4.4 - (i % 2) * 1.4)), 0.0, [0.55, 0.7, 0.85, 0.95][i % 4])
		var n := 0
		for z in zombies:
			if z.alive() and z.kind != "boss" and n < 8:
				z.pos = Vector2(m(5.0 + n * 1.35), m(-4.0 + (n % 2) * 1.0))
				z.hp = 9999.0
				if n < 5:
					_ignite(z, 60.0)
				elif n < 7:
					_ignite(z, 60.0)
					_kill(z, Vector2(1, 0), true)
				n += 1
		return
	var zs := []
	for z in zombies:
		if z.alive() and z.state != "enter" and z.kind != "boss":
			zs.append(z)
	zs.sort_custom(func(a, b): return a.pos.x < b.pos.x)
	for z in zombies:      # dalgıcın safrası: biri havada, biri yere çarpmış
		if z.boss == "boss_sea" and z.alive():
			_boss_spit(z)
			_bile_hit(z.pos - Vector2(m(5.0), m(2.0)), m(1.4))
			break
	if hero:
		var mp := _muzzle_point(hero)
		fx.muzzle(mp, Vector2(1, 0.3).normalized(), hero.view.z_index + 1, false, true, true)
	if zs.size() > 0:
		var z = zs[0]
		gore.headshot(z.pos, z.z, m(1.6), Vector2(1, 0))
		hit_how = "head"
		zed.cut_head(z, Vector2(1, 0), true)
		_hurt(z, 9999.0, Vector2(1, 0))
		hit_how = "shot"
	if zs.size() > 1:
		_dismember(zs[1], Vector2(1, 0.2).normalized(), "arm")
	if zs.size() > 2:
		_dismember(zs[2], Vector2(1, -0.3).normalized(), "leg")
	if zs.size() > 4:
		zed.stumble(zs[4])
	for i in 6:
		var w := Vector2(bar.x + m(3.0 + i * 0.8), bar.segs[0]["cy"] + m(2.0 + i * 1.3))
		var gz := height_at(w)
		fx.ricochet(iso.screen(w, gz), Vector2(1, 0), iso.sort_z(w, gz), w, gz)
	if OS.get_environment("ST_ARM").contains("flame") and hero:
		# alev makinesi denemesi: siperin önünden caddeye 4 sn püskürt
		for i in 40:
			get_tree().create_timer(i * 0.1).timeout.connect(func():
				var a := Vector2(m(1.0), m(1.5))
				var b := a + Vector2.from_angle(-0.25 + i * 0.012) * m(7.6)
				fx.flame_jet(self, iso.screen(a, m(1.2)), iso.screen(b, 0.0) - iso.screen(a, m(1.2)), iso.sort_z(a, 0.0) + 5)
				if i % 12 == 3:
					_fire_area(b, m(0.8), 2.6, 14.0))
	if zs.size() > 3:
		fx.explosion(zs[3].pos + Vector2(m(1.5), 0), zs[3].z, m(2.5), true)
	var ep := Vector2(bar.x + m(9.0), bar.segs[0]["cy"] + m(4.0))      # her zaman kadrajda bir patlama
	fx.explosion(ep, height_at(ep), m(2.5), true)


func _armor_of(z) -> float:
	if z.open:      # kazancının ocak kapağı açık: zırh yok
		return 0.0
	return z.armor if z.armor > 0.0 else float(z.spec.get("armor", 0.0))


## Zırhlı gövdeye isabet: kıvılcım, metalik çınlama, kan yok. Gerçekleşirse true (hasar azaltılır).
func _armored(z, sp: Vector2, sdir: Vector2, ch := 0.85) -> bool:
	if z.veh:
		ride.raid.spark(z, sp, sdir)
		return true
	if _armor_of(z) <= 0.0 or rng.randf() > ch:
		return false
	fx.sparks(sp, z.view.z_index + 3, 0.6)
	fx.dust(sp, z.view.z_index + 2, Color(0.35, 0.36, 0.3), 0.25, 0.4)
	_snd("armor", z.pos, z.z, -12.0, 0.12, 60)
	if rng.randf() < 0.25:
		fx.tick(sp, Color(0.72, 0.78, 0.85), 0.8)
	return true


## Yakın saçma ya da patlama bacağı koparır: yürüyen zombi yere kapaklanır, sürünerek gelir.
func _legs_off(z, dirw: Vector2) -> void:
	if z.legless or z.veh or not z.alive() or z.kind == "boss" or z.kind == "brute":
		return
	if zed.cut_leg(z, dirw):
		if rng.randf() < 0.5:
			zed.cut_leg(z, dirw)
		_snd("dismember", z.pos, z.z, -7.0, 0.1, 80)
		zed.to_crawl(z)
		zed.throw_z(z, dirw, 70.0, 70.0)


## Şişko patlar: safra ve et yağmuru; yakındaki zombileri ve adamları yaralar, siperin dibindeyse siperi oyar.
func _bloat_burst(p: Vector2, pz: float, src = null) -> void:
	var sp: Vector2 = iso.screen(p, pz) + Vector2(0, -m(0.9) * iso.ce)
	fx.gore_burst(sp, iso.sort_z(p, pz) + 40, p, pz)
	zed.burst(src, p, pz)
	_snd("bloat", p, pz, -3.0, 0.06, 80)
	var r := m(2.4)
	for z in zombies:
		if z.alive() and z.pos.distance_to(p) < r + z.r:
			var dv: Vector2 = (z.pos - p).normalized()
			_hurt(z, 45.0 * (1.0 - z.pos.distance_to(p) / (r + z.r) * 0.5), dv)
	for d in defenders:
		if d.alive() and d.pos.distance_to(p) < r and absf(d.z - pz) < m(1.2):
			_hurt_def(d, 22.0, null)
	if absf(p.x - bar.x) < m(1.8):
		bar.damage(bar.seg_at(p.y), 140.0, p.y)
		fx.popup(iso.screen(Vector2(bar.x, p.y), pz) + Vector2(0, -60), "SİPER OYULDU", Color(0.85, 0.75, 0.35), 14, 30)


## Dev: canının üçte ikisinde kükreyip çevresindekileri kışkırtır, üçte birinde kudurur (hızlanır, siperi yıkar).
func _boss_phase(z) -> void:
	var f: float = z.hp / z.max_hp
	if z.phase == 0 and f < 0.66:
		z.phase = 1
		_boss_roar(z, "SÜRÜYÜ ÇAĞIRDI" if z.boss == "boss_sea" else "ÖFKE: ÇEVRESİNİ KIŞKIRTTI")
		_boss_call(z)
	elif z.phase == 1 and f < 0.33:
		z.phase = 2
		z.stagger = 0.0
		_boss_roar(z, "KUDURDU: SİPERİ YIKIYOR")
		_boss_call(z)


const PLATE_K := 0.2       # yol ustasının plakaları: canının bu kadarını emince dökülür
const HELM_N := 10.0       # dalgıcın başlığı bu kadar kafadan isabette çatlar


## Dev sahaya girer: uyarı, kükreme, türüne özgü zırh.
func _boss_arrive(z) -> void:
	if OS.get_environment("ST_BOSS") != "" or z.boss == "":      # ST_BOSS: huyu denemek için
		z.boss = OS.get_environment("ST_BOSS") if OS.get_environment("ST_BOSS") != "" else z.sheet
	var nm := "DEV"
	var tip := ""
	if data.BOSSES.has(z.boss):
		nm = data.BOSSES[z.boss]["name"]
		tip = data.BOSSES[z.boss]["tip"]
	match z.boss:
		"boss_rail":
			z.armor = 0.45
			z.armor_hp = z.max_hp * PLATE_K
			z.skill_cd = rng.randf_range(6.0, 9.0)
		"boss_sea":
			z.helm = int(HELM_N)
			z.skill_cd = rng.randf_range(9.0, 12.0)
	giants.arrive(z)
	if not zombies.any(func(o): return o.boss == z.boss and o.alive()):      # aynı türden ikincisi yalnız kükrer
		game.hud.toast("%s GELİYOR. %s" % [nm, tip], Color(1.0, 0.42, 0.3), 5.0)
	game.sfx.play("roar_boss", -7.0, 0.05)
	game.prefs.buzz(260, 0.9)


## Devin özel hareketleri. Yol ustası: durup gerilir, sonra koşup sipere toslar (yeterli hasar alırsa sendeler).
## Dalgıç: uzaktan safra tükürür. Dönen değer: bu karedeki yürüyüş hızı.
func _boss_skill(z, delta: float, spd: float) -> float:
	z.skill_cd -= delta
	var gap: float = z.pos.x - L["barricade_x"]
	if Giants.has(z.boss):
		return giants.skill(z, delta, spd, gap)
	match z.boss:
		"boss_rail":
			if z.charge == "wind":
				z.charge_t -= delta
				if z.charge_t <= 0.0:
					z.charge = "run"
					z.charge_t = 7.0
					_snd("roar_boss", z.pos, z.z, -3.0, 0.08, 10)
				return 0.0
			if z.charge == "run":
				z.charge_t -= delta
				if z.state == "siege":
					_boss_ram(z)
					return 0.0
				if z.charge_t <= 0.0 or z.state != "walk":
					z.charge = ""
					z.skill_cd = 12.0
					return spd
				if rng.randf() < delta * 11.0:
					fx.dust(iso.screen(z.pos + Vector2(m(0.5), 0), z.z), z.view.z_index - 1, Color(0.42, 0.37, 0.31), 1.1, 1.0)
					_snd("impact_kum", z.pos, z.z, -10.0, 0.15, 170)
				for o in zombies:      # önüne çıkanı çiğner
					if o != z and o.alive() and o.kind != "boss" and o.act == "" and o.pos.distance_to(z.pos) < z.r + m(0.35):
						zed.stumble(o)
				return m(4.6) * (0.88 if weather == "snow" else 1.0)
			if z.state == "walk" and z.skill_cd <= 0.0 and z.stagger < 0.4 and gap > m(5.0) and gap < m(16.0):
				z.charge = "wind"
				z.charge_t = 1.15
				z.charge_hp = z.max_hp * 0.075
				_boss_say(z, "HÜCUMA GEÇİYOR")
				fx.dust(iso.screen(z.pos, z.z), z.view.z_index - 1, Color(0.42, 0.37, 0.31), 1.6, 1.4)
				_snd("growl", z.pos, z.z, 0.0, 0.05, 10)
		"boss_sea":
			if z.charge == "wind":
				z.charge_t -= delta
				if z.charge_t <= 0.0:
					z.charge = ""
					_boss_spit(z)
				return 0.0
			if z.skill_cd <= 0.0 and (z.state == "walk" or z.state == "siege") and gap < m(15.0):
				z.skill_cd = rng.randf_range(6.5, 9.0) * (0.7 if z.phase >= 1 else 1.0)
				z.charge = "wind"
				z.charge_t = 0.75
				_snd("die", z.pos, z.z, -2.0, 0.05, 10)
	return spd


func _boss_say(z, txt: String) -> void:
	if OS.get_environment("ST_BOSS") != "":
		print("DEV %.1f can %.0f/%.0f zırh %.0f başlık %d: %s" % [t, z.hp, z.max_hp, z.armor_hp, z.helm, txt])
	fx.popup(iso.screen(z.pos, z.z) + Vector2(0, -m(4.0) * iso.ce), txt, Color(1.0, 0.45, 0.3), 16, 40)


func _boss_ram(z) -> void:
	z.charge = ""
	z.skill_cd = rng.randf_range(12.0, 15.0)
	z.atk_cd = 1.5
	z.stagger = 0.5
	bar.damage(z.target_seg, z.dmg * 3.4, z.pos.y)
	talk.shout("sarsinti", z.pos)
	var sp: Vector2 = iso.screen(z.pos + Vector2(-m(0.7), 0), z.z)
	fx.shake(8.0)
	fx.dust(sp, z.view.z_index + 2, Color(0.42, 0.38, 0.33), 2.6, 2.0)
	_boss_say(z, "SİPERE TOSLADI")
	_snd("impact_" + bar.snd_id(), z.pos, z.z, 0.0, 0.05, 10)
	_snd("explosion_small", z.pos, z.z, -9.0, 0.1, 10)
	crew.scare(z.pos, m(3.2))
	game.prefs.buzz(120, 0.8)


## Hasarın dev üstündeki yan etkileri: plaka kırılması, hücumun kesilmesi.
func _boss_hurt(z, amount: float, dir: Vector2) -> void:
	if z.hp <= 0.0:
		return
	giants.hurt(z, amount, dir)
	if z.armor_hp > 0.0:
		z.armor_hp -= amount
		if z.armor_hp <= 0.0:
			z.armor_hp = 0.0
			z.armor = 0.0
			var c = z.view.point("chest")
			var sp: Vector2 = c if c != null else iso.screen(z.pos, z.z + m(2.2))
			for k in 3:
				fx.sparks(sp + Vector2(rng.randf_range(-14, 14), rng.randf_range(-16, 10)), z.view.z_index + 3, 1.6)
			fx.debris(sp, z.view.z_index + 2, "metal", 1.4)
			_boss_say(z, "ZIRHI DAĞILDI")
			_snd("impact_celik", z.pos, z.z, 0.0, 0.05, 10)
			z.stagger = maxf(z.stagger, 1.0)
	if z.charge != "" and z.boss == "boss_rail":
		z.charge_hp -= amount
		if z.charge_hp <= 0.0:
			z.charge = ""
			z.skill_cd = rng.randf_range(11.0, 14.0)
			z.stagger = 2.4
			zed.jolt(z, dir if dir != Vector2.ZERO else Vector2(1, 0), true)
			_boss_say(z, "SENDELEDİ")
			fx.dust(iso.screen(z.pos, z.z), z.view.z_index - 1, Color(0.42, 0.37, 0.31), 2.0, 1.6)
			_snd("roar", z.pos, z.z, -3.0, 0.05, 10)


func _helm_hit(z, sp: Vector2, k: int) -> void:
	z.helm = maxi(0, z.helm - k)
	fx.sparks(sp, z.view.z_index + 3, 1.0)
	_snd("armor", z.pos, z.z, -6.0, 0.1, 40)
	if z.helm > 0:
		fx.tick(sp, Color(0.95, 0.8, 0.5), 0.9)
		return
	for i in 3:
		fx.sparks(sp + Vector2(rng.randf_range(-8, 8), rng.randf_range(-8, 8)), z.view.z_index + 3, 1.5)
	_snd("glass", z.pos, z.z, 0.0, 0.05, 10)
	_snd("roar_boss", z.pos, z.z, -2.0, 0.05, 10)
	z.stagger = maxf(z.stagger, 1.4)
	_boss_say(z, "BAŞLIĞI ÇATLADI: KAFAYA VUR")


## Dev kükreyince uzaktan yeni zombiler koşar (dalgıçta kalabalık).
func _boss_call(z) -> void:
	var k := (5 + night_n / 4) if z.boss == "boss_sea" else 0
	for i in mini(k, 11):
		var kd: String = "runner" if i % 3 == 0 and night_sheets.has("runner") else "walker"
		plan.insert(plan_i, [kd, t - 6.0])
		total_enemies += 1


func _boss_spit(z) -> void:
	var live := defenders.filter(func(d): return d.alive() and not d.is_hero)
	var to := Vector2(bar.x, z.pos.y + rng.randf_range(-m(1.0), m(1.0)))
	if not live.is_empty() and rng.randf() < 0.65:
		to = live[rng.randi() % live.size()].pos
	elif hero and rng.randf() < 0.5:
		to = hero.pos
	to += Vector2(rng.randf_range(-0.5, 0.5), rng.randf_range(-0.6, 0.6)) * PM
	var h = z.view.point("head")
	var z0: float = z.z + m(2.7)
	var from: Vector2 = z.pos + Vector2(-m(0.5), 0)
	var dur := clampf(from.distance_to(to) / m(9.5), 0.6, 1.7)
	shells.append({"from": from, "z0": z0, "to": to, "t": 0.0, "dur": dur, "radius": m(1.4), "dmg": 0.0, "by": null, "bile": true,
		"spr": _shell_sprite("bile"), "tr": fx.boom.new_trail(0.16, 1.1, Color(0.3, 0.27, 0.1, 0.4))})
	shells[-1]["spr"].scale *= 0.62
	# ana kütlenin çevresinde dağılan damlalar: hasar vermez, yere düşünce lekeler
	for i in 11:
		var dr := _shell_sprite("bile")
		dr.scale *= rng.randf_range(0.14, 0.42)
		dr.modulate = Color(1, 1, 1, rng.randf_range(0.6, 0.95))
		dr.visible = false
		var off := Vector2(rng.randf_range(-0.5, 1.6), rng.randf_range(-0.8, 0.8)) * PM
		shells.append({"from": from, "z0": z0 + m(rng.randf_range(-0.15, 0.1)), "to": to + off, "t": -rng.randf_range(0.0, 0.24), "dur": dur * rng.randf_range(0.94, 1.08), "drop": true, "spr": dr, "tr": {}})
	if h != null:
		fx.dust(h, z.view.z_index + 2, Color(0.42, 0.42, 0.14), 0.7, 0.7)
	_snd("bloat", z.pos, z.z, -6.0, 0.1, 10)


func _bile_hit(p: Vector2, r: float) -> void:
	var z0 := height_at(p)
	fx.gore_burst(iso.screen(p, z0 + m(0.3)), iso.sort_z(p, z0) + 40, p, z0)
	_snd("bloat", p, z0, -5.0, 0.1, 10)
	for d in defenders:
		if d.alive() and d.pos.distance_to(p) < r and absf(d.z - z0) < m(1.3):
			_hurt_def(d, (12.0 if d.is_hero else 18.0) * data.night_dmg(hard_n, 0.3) * mercy_k, null)
	if absf(p.x - bar.x) < m(1.5):
		bar.damage(bar.seg_at(p.y), 70.0 * dmg_k * mercy_k, p.y)


func _boss_roar(z, txt: String) -> void:
	_snd("roar_boss", z.pos, z.z, 0.0, 0.03, 10)
	z.voice_cd = 8.0
	fx.shake(7.0)
	var sp: Vector2 = iso.screen(z.pos, z.z)
	fx.dust(sp, z.view.z_index, Color(0.4, 0.36, 0.3), 2.5, 2.0)
	fx.popup(sp + Vector2(0, -m(4.2) * iso.ce), txt, Color(1.0, 0.45, 0.3), 16, 40)
	for o in zombies:
		if o.alive() and o != z and o.pos.distance_to(z.pos) < m(14.0):
			o.frenzy = 9.0
			o.voice_cd = rng.randf_range(0.1, 1.2)


func _hurt_def(d, amount: float, z) -> void:
	if d is Special.Guest:
		special.hurt_guest(d, amount)
		return
	# tek vuruş kahramanı deviremez: dev terasa çıktığında oyuncunun üç vuruşluk zamanı vardır
	d.hp -= minf(amount * (1.0 - 0.1 * game.fort_k()), d.max_hp * (0.36 if d.is_hero else 0.75))
	d.flash = 0.12
	var sp: Vector2 = iso.screen(d.pos, d.z)
	var hd: Vector2 = (d.pos - z.pos).normalized() if z != null else Vector2(0, -1)
	gore.hit(d.pos, d.z, 34.0, hd, 0.7)
	crew.hurt(d)
	if not d.is_hero and d.hp > 0.0:
		talk.say(d, "agir" if d.hp < d.max_hp * 0.35 else "vuruldum")
	game.sfx.play("hit_flesh", -8.0, 0.2)
	if d.is_hero:
		fx.shake(3.0)
		game.hud.hurt_flash()
		game.prefs.buzz(45, 0.7)
	if d.hp <= 0.0:
		d.state = "dead"
		crew.die(d, hd if z != null else Vector2.ZERO)
		if d.is_hero:
			gameover_t = 0.0
			game.prefs.buzz(380, 1.0)
		else:
			stats["lost"] += 1
			aid.fallen(d)


# ------------------------------------------------------------------ savunmacılar
func _update_defender(d, delta: float) -> void:
	if d.state == "dead":
		crew.dead_tick(d, delta)
		return
	if d.flash > 0.0:
		d.flash -= delta
		d.view.set_flash(Color(1.0, 0.72, 0.6, clampf(d.flash * 1.4, 0.0, 0.14)))
	elif d.view:
		d.view.set_flash(Color(0, 0, 0, 0))
	if d.state == "aid":      # aid.gd yürütür
		return
	if d.state == "win":
		aid.win_tick(d, delta)
		return
	if d.state == "walk":
		if d.cd > 0.0:
			d.cd -= delta
			return
		d.view.visible = true
		if d.path.is_empty() and d.perch and d.pos != d.post:      # kapıdan girdi: merdiveni çıkıp pencereye yerleşir
			_seat_perch(d)
			d.cd = 3.2
			return
		if d.path.is_empty():
			d.state = "ready"
			d.pos = d.post
			d.z = d.post_z
			d.face = Vector2(1, 0)
			d.ang = 0.0
			crew.begin(d)
		else:
			var tgt: Vector2 = d.path[0]
			var to: Vector2 = tgt - d.pos
			var step := m(2.6) * delta
			if to.length() <= step:
				d.pos = tgt
				d.path.pop_front()
			else:
				d.pos += to.normalized() * step
				d.face = to.normalized()
				d.ang = d.face.angle()
			d.z = height_at(d.pos)
			if d.perch and d.path.size() <= 1:
				d.view.set_fade(clampf((d.pos.distance_to(perch_door()) - m(0.1)) / m(0.6), 0.0, 1.0))
			d.anim += step / m(1.875) * 8.0
			d.view.pose("run", d.anim, rad_to_deg(d.ang), 0.14)
			d.view.tick(delta)
		d.view.place(iso, d.pos, d.z)
		return
	d.shoot_t = maxf(0.0, d.shoot_t - delta)
	d.cd -= delta
	if game.fort_k() >= 2 and d.hp < d.max_hp:
		d.hp = minf(d.max_hp, d.hp + d.max_hp * 0.006 * delta)
	if d.is_hero:
		_hero_fire(d, delta)
		_turn_to(d, d.face, delta)
	elif d.reload_t > 0.0:
		# siperin altında şarjör değiştiriyor
		d.reload_t -= delta
		if d.reload_t <= 0.0:
			d.ammo = int(d.ws["mag"])
			game.sfx.play("reload_done", -16.0)
	else:
		d.retarget -= delta
		if d.retarget <= 0.0 or d.target == null or not d.target.alive():
			var nt = _pick_target(d)
			if nt != d.target:
				d.settle = 0.0
				d.burst_left = 0
			d.target = nt
			d.retarget = 0.4
			d.melee = _beset(d)
		if d.target != null:
			var want: Vector2 = (d.target.pos - d.pos).normalized()
			var diff := _turn_to(d, want, delta)
			# hedefe dönünce nişan oturur; oturmadan ateş etmez
			if diff < deg_to_rad(7.0):
				d.settle += delta
			else:
				d.settle = 0.0
			if d.cd <= 0.0 and d.settle >= float(d.ws["settle"]) and d.ammo > 0 and crew.exposed(d):
				_crew_shot(d)
	crew.update(d, delta)


## Dibine kadar gelen zombi var mı? (varsa sinmez, dövüşür)
func _beset(d) -> bool:
	for z in zombies:
		if z.alive() and ((z.state == "attack" and z.target_def == d) or (z.state == "breach" and z.pos.distance_squared_to(d.pos) < m(2.4) * m(2.4) and absf(z.z - d.z) < m(0.8))):
			return true
	return false


## Nişancının gövdesini hedefe sınırlı hızla çevirir (silahın ağırlığı). Kalan açı farkını döndürür.
func _turn_to(d, want: Vector2, delta: float) -> float:
	if want.length_squared() < 0.0001:
		return PI
	var target_ang := want.angle()
	var diff := angle_difference(d.ang, target_ang)
	var step := deg_to_rad(float(d.ws.get("turn", 240.0))) * delta
	d.ang += clampf(diff, -step, step)
	return absf(angle_difference(d.ang, target_ang))


func _vface(d) -> Vector2:
	return Vector2.from_angle(d.ang)


## Ekipten bir atış: silah türüne göre tek atış, seri, saçma ya da delici mermi.
func _crew_shot(d) -> void:
	var ws: Dictionary = d.ws
	var burst := int(ws["burst"])
	d.ammo -= 1
	if burst > 1:
		if d.burst_left <= 0:
			d.burst_left = burst
		d.burst_left -= 1
		d.cd = 1.0 / d.rate * rng.randf_range(0.9, 1.1)
		if d.burst_left <= 0:
			d.cd += rng.randf_range(0.35, 0.7)
	else:
		d.cd = 1.0 / d.rate * rng.randf_range(0.88, 1.15)
	# nişan yeni oturduysa isabet düşük; zamanla tam isabet
	var steady := clampf(d.settle / maxf(0.05, float(ws["settle"]) * 2.0), 0.6, 1.0)
	if ws["weapon"] == "glauncher":
		var lead: Vector2 = d.target.pos + d.target.vel * 0.8 + Vector2(rng.randf_range(-m(0.7), m(0.7)), rng.randf_range(-m(0.7), m(0.7))) * (2.0 - steady)
		_lob(d, lead, d.dmg, m(float(ws["radius"])))
	elif ws["weapon"] == "flame":
		_flame(d)
	elif int(ws["pellets"]) > 1:
		_shotgun(d, steady)
		get_tree().create_timer(0.38).timeout.connect(func(): game.sfx.play("pump", -14.0, 0.1))
	else:
		_fire(d, d.target, d.dmg, d.acc * steady * wx_acc(), false)
		if ws["weapon"] == "sniper":
			get_tree().create_timer(0.5).timeout.connect(func(): game.sfx.play("bolt", -13.0, 0.1))
	if d.ammo <= 0:
		d.reload_t = float(ws["reload"])
		d.burst_left = 0
		talk.reload(d)
		game.sfx.play("reload", -14.0, 0.1)


## Bombaatar tüfek: 40 mm bomba kavisli gider, patlayınca kalabalığı dağıtır.
func _lob(d, to: Vector2, dmg: float, radius: float) -> void:
	d.shoot_t = 0.12
	stats["shots"] += 1
	var mp := _muzzle_point(d)
	fx.muzzle(mp, (iso.screen(to, m(2.0)) - mp).normalized(), _muzzle_z(d), false, false, d.is_hero)
	_snd("thump", d.pos, d.z, -5.0, 0.1, 60)
	_launch_shell(d.pos + d.face * m(0.7), d.z + m(1.2), to, m(18.0), radius, dmg, d)


## Alev makinesi: koni içindeki herkesi yakar, tutuşturur; ulaştığı yerde yerde de alev bırakır.
func _flame(d) -> void:
	d.shoot_t = 0.16
	var mp := _muzzle_point(d)
	var reach := m(float(d.ws["range"]))
	var sd: Vector2 = iso.screen(d.pos + d.face * reach, d.z * 0.4) - iso.screen(d.pos, d.z)
	fx.flame_jet(d, mp, sd, _muzzle_z(d))
	_snd("flame", d.pos, d.z, -9.0, 0.06, 240)
	stats["shots"] += 1
	var cone := deg_to_rad(float(d.ws["spread"]))
	for z in zombies:
		if not z.alive() or (z.state == "enter" and z.z < -m(0.5)):
			continue
		var rel: Vector2 = z.pos - d.pos
		var dd := rel.length()
		if dd > reach + z.r or absf(angle_difference(rel.angle(), d.ang)) > cone + atan2(z.r, maxf(dd, 1.0)):
			continue
		if z.spec.get("fireproof", false):
			continue
		stats["hits"] += 1
		if _hurt(z, d.dmg * (1.0 - 0.35 * clampf(dd / reach, 0.0, 1.0)), rel.normalized(), false, true):
			d.kills += 1
		elif z.burn <= 0.5:
			_ignite(z, 5.0)
	if d.ammo % 14 == 0 and d.target != null:
		_fire_area(d.target.pos, m(0.8), 2.6, 14.0)


## Pompalı: saçmalar koni içinde dağılır; her saçma yolundaki ilk zombiye çarpar, mesafe arttıkça zayıflar.
func _shotgun(d, steady: float) -> void:
	d.shoot_t = 0.12
	stats["shots"] += 1
	var mp := _muzzle_point(d)
	var mz := _muzzle_z(d)
	var base: float = (d.target.pos - d.pos).angle()
	var rng_m := m(float(d.ws["range"]))
	var sgd: Vector2 = (iso.screen(d.target.pos, d.target.z) - iso.screen(d.pos, d.z)).normalized()
	fx.muzzle(mp, sgd, mz, true, false)
	if d == hero:
		game.sfx.play("shotgun", -6.0, 0.06)
	else:
		_snd("shotgun", d.pos, d.z, -15.0, 0.06)
	# pompa çekilince kırmızı fişek kovanı atılır
	get_tree().create_timer(0.4).timeout.connect(func(): fx.casing(mp - sgd * 6, sgd, d.view.z_index + 1, "shell"))
	var spread := deg_to_rad(float(d.ws["spread"])) * (2.0 - steady)
	var any_hit := false
	for i in int(d.ws["pellets"]):
		var a: float = base + rng.randf_range(-spread, spread)
		var dirw := Vector2.from_angle(a)
		var best = null
		var bd := rng_m
		for z in zombies:
			if not z.alive() or (z.state == "enter" and z.z < -m(0.5)):
				continue
			var rel: Vector2 = z.pos - d.pos
			var along := rel.dot(dirw)
			if along <= 0.0 or along > bd:
				continue
			if absf(rel.cross(dirw)) < z.r + m(0.1):
				bd = along
				best = z
		var endw: Vector2 = d.pos + dirw * (bd if best != null else rng_m * rng.randf_range(0.5, 1.0))
		var endp: Vector2 = iso.screen(endw, height_at(endw)) + Vector2(0, -m(rng.randf_range(0.6, 1.3)) * iso.ce)
		if i % 2 == 0:
			fx.tracer(mp, endp, mz, Color(1.0, 0.8, 0.45, 0.55))
		if best != null:
			any_hit = true
			var fall := 1.0 - 0.6 * clampf(bd / rng_m, 0.0, 1.0)
			if _armored(best, endp, sgd, 0.5):
				fall *= 1.0 - _armor_of(best) * 0.7
			else:
				gore.hit(best.pos, best.z, maxf(6.0, (iso.screen(best.pos, best.z).y - endp.y) / iso.ce) if not best.low() else 12.0, dirw, 0.55)
				if not best.maimed and bd < m(5.0) and rng.randf() < 0.18:
					_dismember(best, dirw, "arm")
			hit_how = "leg" if rng.randf() < 0.3 else "shot"
			if _hurt(best, d.dmg * fall, dirw):
				d.kills += 1
				if bd < m(4.0) and rng.randf() < 0.35:
					_dismember(best, dirw, "leg" if rng.randf() < 0.5 else "arm")
				elif bd < m(3.0) and rng.randf() < 0.3:
					zed.cut_head(best, dirw, rng.randf() < 0.5)
			elif bd < m(3.5) and rng.randf() < 0.05:
				_legs_off(best, dirw)
		else:
			var gz := height_at(endw)
			if i % 2 == 0:
				fx.ricochet(iso.screen(endw, gz), Vector2(dirw.x, 0).normalized(), iso.sort_z(endw, gz), endw, gz)
			else:
				fx.dust(endp + Vector2(0, m(0.8) * iso.ce), mz - 2, Color(0.5, 0.47, 0.42), 0.25, 0.35)
	hit_how = "shot"
	if any_hit:
		stats["hits"] += 1


## Ateş hattı: zombi ekrana girmeden kimse ateş etmez; keskin nişancılar kenardan, ötekiler caddenin ortasından başlar.
const FIRE_X := 17.5


func _in_fire_zone(z, long_range: bool) -> bool:
	return not z.hid and (long_range or z.pos.x < m(FIRE_X)) and iso.screen(z.pos, z.z).x < view_r


func _pick_target(d):
	var best = null
	var bs := INF
	var far: bool = d.perch or d.ws.get("weapon", "") == "sniper"
	for z in zombies:
		if not z.alive() or z.state == "enter" and z.z < -m(0.5) or z.gd.has("ledge"):      # kayalıktakini atlayana dek kimse fark etmez
			continue
		var dd: float = d.pos.distance_to(z.pos)
		if dd > d.rng_px or dd < m(float(d.ws.get("min", 0.0))) or not _in_fire_zone(z, far):
			continue
		var score := dd
		if d.ws.has("radius") and float(d.ws["radius"]) > 0.0:
			for o in zombies:
				if o.alive() and o.pos.distance_squared_to(z.pos) < m(1.8) * m(1.8):
					score -= m(2.2)
		if z.state == "breach" or z.state == "attack":
			score -= m(12)
		elif z.state == "siege":
			score -= m(4)
		if z.veh:      # mermi yağdıran araç yakındaki koşandan önce gelir
			score -= m(5)
		if d.perch and (z.veh or z.kind == "brute" or z.kind == "boss" or z.kind == "soldier" or z.kind == "bloater"):
			score -= m(10)
		if score < bs:
			bs = score
			best = z
	return best


func _hero_sheet(w: String) -> String:
	return "hero" if w == "rifle" or not char_meta.has("hero_" + w) else "hero_" + w


## Kahraman silah değiştirir: eldekinin haznesi hatırlanır.
func set_hero_gun(w: String) -> void:
	if hero == null or not hero.alive() or w == hero_gun:
		return
	hero_ammo[hero_gun] = ammo
	hero_gun = w
	hero_stats = game.hero_gun_stats(w)
	hero.ws = hero_stats.merged({"settle": 0.05})
	ammo = int(hero_ammo.get(w, hero_stats["mag"]))
	reload_t = float(hero_stats["reload"]) if ammo <= 0 else 0.0
	swap_t = 0.55
	hero.sheet = _hero_sheet(w)
	set_sheet(hero, hero.sheet)
	aim_settle = 0.0
	game.sfx.play("reload_done", -9.0)
	game.hud.toast(data.up(String(hero_stats["name"])), Color(1, 0.88, 0.55), 0.9)


## Görev sayacı: hedefe varınca ödül anında verilir; "siper" görevi gece bitince sayılır.
func _goal_tick() -> void:
	stats["wall"] = mini(int(stats["wall"]), int(round(bar.total_frac() * 100.0)))
	if hero:
		stats["hero"] = hero.kills
	if goal_done or goal.is_empty() or goal["key"] == "wall":
		return
	if int(stats[goal["key"]]) >= int(goal["n"]):
		_goal_win()


func _goal_win() -> void:
	goal_done = true
	stats["scrap"] += int(goal["scrap"])
	stats["parts"] += int(goal["parts"])
	game.sfx.play("reload_done", -4.0)
	game.hud.toast("GÖREV TAMAM   +%d hurda%s" % [goal["scrap"], "  +1 tren parçası" if int(goal["parts"]) > 0 and not game.endless.on() else ""], Color(0.62, 0.86, 0.42), 3.2)


## Gece kazanılınca çağrılır (siper görevi burada sonuçlanır).
func goal_settle() -> void:
	if not goal_done and not goal.is_empty() and goal["key"] == "wall" and int(stats["wall"]) >= int(goal["n"]):
		_goal_win()


func next_hero_gun() -> void:
	var g: Array = game.hero_guns()
	if g.size() > 1:
		set_hero_gun(g[(g.find(hero_gun) + 1) % g.size()])


func _hero_fire(d, delta: float) -> void:
	if aim_active:      # gövde, hedef olmasa da hep nişangâha döner
		var af: Vector2 = aim - d.pos
		d.face = Vector2(maxf(af.x, absf(af.y) * 0.2 + m(0.5)), af.y).normalized()
	if swap_t > 0.0:
		swap_t -= delta
		return
	if d.th_t >= 0.0:      # eli dolu: bomba ya da fişek atıyor
		return
	if reload_t > 0.0:
		reload_t -= delta
		if reload_t <= 0.0:
			ammo = hero_stats["mag"]
			game.sfx.play("reload_done", -10.0)
		return
	hero_target = null
	if not aim_active:
		return
	var aim_r := m(1.7)
	# varil: yakınında zombi varsa önce onu vur
	for b in barrels:
		if b["p"].distance_to(aim) < aim_r:
			for z in zombies:
				if z.alive() and z.pos.distance_to(b["p"]) < m(2.8):
					d.face = (b["p"] - d.pos).normalized()
					if d.cd <= 0.0:
						_hero_shot_at_point(d, b["p"], m(0.5))
						b["hp"] -= 1
						if b["hp"] <= 0:
							_explode_barrel(b)
					return
	var tank = special.tank_at(aim, m(1.1))      # yatan kamyonun yakıt deposu
	if tank != null:
		d.face = (tank - d.pos).normalized()
		if d.cd <= 0.0 and ammo > 0:
			if hero_gun == "glauncher":
				d.cd = 1.0 / hero_stats["rate"]
				ammo -= 1
				_lob(d, tank, hero_stats["dmg"], m(float(hero_stats["radius"])))
				if ammo <= 0:
					reload_t = hero_stats["reload"]
			else:
				_hero_shot_at_point(d, tank, m(0.5))
				special._hit_tank(float(hero_stats["dmg"]))
		return
	var best = null
	var bd := aim_r
	for z in zombies:
		if not z.alive() or (z.state == "enter" and z.z < -m(0.6)) or not _in_fire_zone(z, true):
			continue
		var dd: float = z.pos.distance_to(aim)
		if dd < bd + z.r:
			bd = dd
			best = z
	if best == null:
		return
	hero_target = best
	d.face = (best.pos - d.pos).normalized()
	var on_line := absf(angle_difference(d.ang, d.face.angle())) < deg_to_rad(12.0)
	if best != settle_target:
		settle_target = best
		aim_settle = 0.0
	elif on_line:
		aim_settle = minf(1.0, aim_settle + delta * 1.7)
	if d.cd <= 0.0 and ammo > 0 and on_line:
		d.cd = 1.0 / hero_stats["rate"]
		ammo -= 1
		shot_count += 1
		var dmg: float = hero_stats["dmg"]
		var kick := float(hero_stats.get("kick", 1.0))
		if hero_gun == "glauncher":
			_lob(d, best.pos + best.vel * 0.6, dmg, m(float(hero_stats["radius"])))
		elif hero_gun == "shotgun":
			d.target = best
			d.dmg = dmg
			_shotgun(d, 0.75 + 0.25 * aim_settle)
			get_tree().create_timer(0.36).timeout.connect(func(): game.sfx.play("pump", -9.0, 0.08))
		else:
			_fire(d, best, dmg, minf(0.99, (0.84 + 0.14 * aim_settle) * float(hero_stats.get("acc", 1.0))), true)
			if hero_gun == "sniper":
				get_tree().create_timer(0.42).timeout.connect(func(): game.sfx.play("bolt", -8.0, 0.08))
		# geri tepme: nişan bozulur, ışın yukarı-yana sıçrar, ekran hafif titrer
		aim_settle *= 0.55
		recoil = Vector2(rng.randf_range(-9.0, 9.0), -rng.randf_range(20.0, 28.0)) * kick
		if ammo <= 0:
			reload_t = hero_stats["reload"]
			game.sfx.play("reload", -8.0)


## Namlu alevinin katmanı: siperdeki adamın namlusu torbaların üstünden uzanır, alevi duvarın arkasında kalmaz.
func _muzzle_z(d) -> int:
	var z: int = d.view.z_index + 1
	if d.pos.x < bar.x and bar.x - d.pos.x < m(2.2) and d.z < m(1.6):
		z = maxi(z, bar.over_z(d.pos.y))
	return z


func _muzzle_point(d) -> Vector2:
	# sayfada ölçülmüş namlu ucu: atış karesi, şu anki yön
	if d.view:
		var mp = crew.muzzle(d)
		if mp != null:
			return mp
	var sp: Vector2 = iso.screen(d.pos, d.z)
	var tip: Vector2 = iso.screen(d.pos + d.face * m(0.75), d.z) - sp
	return sp + tip + Vector2(0, -m(1.3) * iso.ce)


func _fire(d, z, dmg: float, acc: float, is_hero: bool) -> void:
	d.shoot_t = 0.12
	stats["shots"] += 1
	var mp := _muzzle_point(d)
	var mz := _muzzle_z(d)
	var sdir: Vector2 = ((d.view.aim_p - mp) if d.view.aim_k > 0.5 else iso.screen(z.pos, z.z) - iso.screen(d.pos, d.z)).normalized()
	var snd: String = d.ws.get("sound", "rifle2")
	fx.muzzle(mp, sdir, mz, snd == "mg" or snd == "sniper", false, is_hero)
	fx.casing(mp - sdir * 17 + Vector2(0, 1), sdir, d.view.z_index + 1)      # kovan adamın yanına düşer
	if is_hero:
		game.sfx.play(snd, -6.0, 0.06, 20)
	else:
		_snd(snd, d.pos, d.z, -13.0 if snd == "sniper" else -15.0, 0.06, 20)      # yandakinin silahı: kahramanınkini örtmez
	var k: float = BODY_K.get(z.kind, 1.0)
	if z.legless:
		k = BODY_K["crawler"]
	var body: Vector2 = iso.screen(z.pos, z.z) + Vector2(rng.randf_range(-5, 5), -m(rng.randf_range(0.8, 1.4)) * iso.ce * k)
	var chest = z.view.point("chest")
	if chest != null:
		body = chest + Vector2(rng.randf_range(-4, 4), rng.randf_range(-6, 9) * (0.4 if z.low() else 1.0))
	var dist: float = d.pos.distance_to(z.pos)
	var hit_p := acc * (1.0 - clampf(dist / m(40.0), 0.0, 0.35))
	var dir0: Vector2 = (z.pos - d.pos).normalized()
	if rng.randf() > hit_p:
		# ıska: mermi hedefin arkasında yere çarpar, toz kaldırır, çoğu zaman seker
		var mw: Vector2 = z.pos + dir0 * m(rng.randf_range(0.4, 2.2)) + Vector2(-dir0.y, dir0.x) * m(rng.randf_range(-0.7, 0.7))
		var mgz := height_at(mw)
		var miss: Vector2 = iso.screen(mw, mgz)
		fx.tracer(mp, miss, mz)
		fx.ricochet(miss, sdir, iso.sort_z(mw, mgz), mw, mgz)
		if is_hero:
			combo = 0
		return
	# kafadan vuruş: kahramanda nişan oturmasına bağlı; keskin nişancıda yüksek
	var hs_ch := 0.0
	if is_hero:
		hs_ch = 0.05 + (0.55 if hero_gun == "sniper" else 0.3) * aim_settle * aim_settle + 0.03 * lvl("kritik")
	else:
		hs_ch = 0.22 if snd == "sniper" else 0.05
	if z.kind == "brute" or z.kind == "boss":
		hs_ch *= 0.5
	var headshot := rng.randf() < hs_ch
	var rider: bool = z.veh and headshot      # açıkta oturan sürücü ya da nişancı vuruldu
	headshot = headshot and not z.veh
	if headshot:
		body = iso.screen(z.pos, z.z) + Vector2(rng.randf_range(-2, 2), -m(1.6) * iso.ce * k)
		var hp_ = z.view.point("head")
		if hp_ != null:
			body = hp_
	if headshot and z.helm > 0:      # pirinç başlık: kafadan isabet çınlayıp seker, başlığı çatlatır
		headshot = false
		_helm_hit(z, body, 3 if snd == "sniper" else 1)
	stats["hits"] += 1
	fx.tracer(mp, body, mz, Color(1.0, 0.92, 0.7, 1.0) if snd == "sniper" else Color(1.0, 0.85, 0.5, 0.9))
	var dirw: Vector2 = (z.pos - d.pos).normalized()
	var amount := dmg
	var crit := false
	var hh: float = clampf((iso.screen(z.pos, z.z).y - body.y) / iso.ce, 5.0, 170.0)
	hit_how = "head" if headshot else ("leg" if rng.randf() < 0.14 else "shot")
	if rider:
		amount *= 2.4 if z.kind == "moto" else 1.5
		gore.hit(z.pos, z.z, hh, dirw, 1.2)
		if is_hero:
			fx.tick(body, Color(1.0, 0.3, 0.22), 1.0)
	if is_hero:
		if rng.randf() < 0.07 * lvl("kritik"):
			amount *= 2.5
			crit = true
		combo += 1
		combo_t = 1.2
		best_combo = maxi(best_combo, combo)
		stats["combo"] = best_combo
		if combo >= 14 and combo % 7 == 0:
			talk.shout("helal", d.pos)
		var stacks := mini(combo, 8 * lvl("seri"))
		amount *= 1.0 + 0.05 * stacks
		if lvl("seri") > 0 and combo >= 5 and combo % 5 == 0:
			fx.popup(iso.screen(d.pos, d.z) + Vector2(0, -90), "SERİ ×%d" % combo, Color(1.0, 0.8, 0.3), 20)
		if crit:
			fx.tick(body, Color(1.0, 0.62, 0.35), 0.9)
		if lvl("yanici") > 0 and rng.randf() < 0.12 * lvl("yanici") and z.burn <= 0.0:
			_ignite(z, 4.0)
		if lvl("patlayici") > 0 and shot_count % 10 == 0:
			d.kills += _explode(z.pos, m(1.0 + 0.3 * lvl("patlayici")), 30.0 + 20.0 * lvl("patlayici"), false)
	if headshot:
		stats["head"] += 1
		amount *= (2.6 if z.boss == "boss_sea" else 1.8) if z.kind == "boss" else 3.2      # başlığı kırılan dalgıcın kafası açıktadır
		gore.headshot(z.pos, z.z, hh, dirw)
		if z.hp <= amount and z.kind != "boss" and (snd == "sniper" or rng.randf() < 0.35):
			zed.cut_head(z, dirw, snd == "sniper" and rng.randf() < 0.4)
		if is_hero:
			fx.tick(body, Color(1.0, 0.3, 0.22), 1.15)
			fx.shake(1.6)
		_snd("headshot", z.pos, z.z, -4.0, 0.08, 50)
	elif _armored(z, body, sdir):
		amount *= 1.0 - _armor_of(z)
	else:
		gore.hit(z.pos, z.z, hh, dirw, 1.5 if crit or snd == "sniper" else 0.9)
		# ağır isabet kolu koparabilir
		if not z.maimed and (crit or snd == "sniper" or amount >= z.max_hp * 0.45) and rng.randf() < 0.5 and z.hp > amount:
			_dismember(z, dirw, "arm")
	if _hurt(z, amount, dirw):
		d.kills += 1
		if not is_hero and not d.perch:
			if z.kind == "brute" or z.kind == "soldier":
				talk.say(d, "indirdim")
			elif headshot:
				talk.say(d, "kafa")
	# keskin nişancı mermisi arkadakileri de deler
	if int(d.ws.get("pierce", 0)) > 0:
		var left2: int = d.ws["pierce"]
		for o in zombies:
			if left2 <= 0:
				break
			if o == z or not o.alive():
				continue
			var rel2: Vector2 = o.pos - z.pos
			var along2 := rel2.dot(dirw)
			if along2 > 0.0 and along2 < m(10) and absf(rel2.cross(dirw)) < o.r + m(0.2):
				_bleed(o, 14.0 if o.low() else 44.0, dirw, 1.1)
				if _hurt(o, amount * 0.8, dirw):
					d.kills += 1
				left2 -= 1
	if is_hero and lvl("delici") > 0:
		var left := lvl("delici")
		for o in zombies:
			if left <= 0:
				break
			if o == z or not o.alive():
				continue
			var rel: Vector2 = o.pos - z.pos
			var along := rel.dot(dirw)
			if along > 0.0 and along < m(6) and absf(rel.cross(dirw)) < o.r + m(0.25):
				if _hurt(o, amount * 0.7, dirw):
					d.kills += 1
				_bleed(o, 14.0 if o.low() else 42.0, dirw, 0.8)
				left -= 1


func _bleed(o, h: float, dirw: Vector2, amount: float) -> void:
	if o.veh:
		ride.raid.spark(o, iso.screen(o.pos, o.z + h), dirw)
	else:
		gore.hit(o.pos, o.z, h, dirw, amount)


func _hero_shot_at_point(d, p: Vector2, rad: float) -> void:
	d.cd = 1.0 / hero_stats["rate"]
	d.shoot_t = 0.12
	ammo -= 1
	var mp := _muzzle_point(d)
	var tp: Vector2 = iso.screen(p, height_at(p)) + Vector2(rng.randf_range(-rad, rad) * 0.2, -m(0.5))
	fx.muzzle(mp, (tp - mp).normalized(), d.view.z_index + 1)
	fx.tracer(mp, tp, d.view.z_index + 1, Color(1.0, 0.85, 0.5, 0.9), 1.0, 0.45)
	fx.sparks(tp, 3000, 0.6)
	game.sfx.play("rifle", -6.0, 0.1)
	if ammo <= 0:
		reload_t = hero_stats["reload"]


var bodies: Array = []           # yatan cesetler: yalnız çizilir


## Sayı sınırı aşılınca önce caddenin karanlık ucundaki en eski ceset, yoksa en eskisi ağır ağır silinir.
func _update_bodies(dt: float) -> void:
	var cap: int = [34, 60, 90][clampi(int(game.prefs.d["gfx"]), 0, 2)]
	var n := 0
	for i in range(bodies.size() - 1, -1, -1):
		var b: Dictionary = bodies[i]
		if b["out"] < 0.0:
			n += 1
			continue
		b["out"] += dt
		b["v"].set_fade(maxf(0.0, 1.0 - b["out"] / 6.0))
		if b["out"] >= 6.0:
			b["v"].queue_free()
			bodies.remove_at(i)
	if n > cap:
		var pick = null
		for b in bodies:
			if b["out"] < 0.0:
				if pick == null:
					pick = b
				if b["x"] > m(16.0):
					pick = b
					break
		pick["out"] = 0.0


var corpse_fires: Array = []


## Bedendeki alev zombiyle yürür; hızlı gidende geriye yatar.
func _burn_follow(z) -> void:
	var n: Node2D = z.burn_fx
	var sp: Vector2 = iso.screen(z.pos, z.z)
	var dt := maxf(get_process_delta_time(), 0.001)
	var back: float = clampf((n.position.x - sp.x) / dt * 0.0055, -0.42, 0.42)      # alev gidişin tersine yatar
	n.position = sp
	for pt in n.get_meta("parts"):      # biri gövdenin arkasında, ötekiler önünde; her dil bedenin kendi yerinden çıkar
		var s: Sprite2D = pt[0]
		var q: Variant = z.view.point(pt[2])
		if q == null:
			q = z.view.point("waist")
		var to: Vector2 = pt[3] if q == null else (q as Vector2) - sp + Vector2((pt[3] as Vector2).x * 0.5, 7.0)
		s.position = s.position.lerp(to, 1.0 - exp(-14.0 * dt))
		s.skew = lerpf(s.skew, back, 1.0 - exp(-5.0 * dt))
		s.z_index = z.view.z_index + pt[1]
	var mats: Array = n.get_meta("mats")
	for i in mats.size():
		mats[i].set_shader_parameter("base", Vector4(0.0, sp.y + n.get_meta("parts")[i][0].position.y, 0.0, 0.0))
	fx.flicker(n, t)


func _ignite(z, dur: float) -> void:
	if z.veh or z.spec.get("fireproof", false) or z.boss == "boss_stoker":      # kazancı ateşten anlamaz
		return
	z.burn = dur
	if not z.legless and z.spec["mass"] < 2.5 and rng.randf() < 0.75:
		z.flail = true
	if z.burn_fx == null:
		z.burn_fx = fx.fire(iso.screen(z.pos, z.z), z.view.z_index + 1, 0.9 if z.legless else z.view.size_k * float(BODY_K.get(z.sheet, BODY_K.get(z.kind, 1.0))), null,
			{"as": "crawl" if z.legless else "body", "at": Vector3(z.pos.x, z.pos.y, z.z), "free": true})


# ------------------------------------------------------------------ tuzaklar, el bombası, molotof
func _update_traps(_delta: float) -> void:
	for mn in mines:
		if not mn["armed"]:
			continue
		for z in zombies:
			if z.alive() and z.state != "enter" and z.pos.distance_to(mn["p"]) < m(0.7) + z.r:
				mn["armed"] = false
				mn["spr"].visible = false
				_explode(mn["p"], m(2.6), 200.0, true)
				break


func _explode_barrel(b: Dictionary) -> void:
	if not b["spr"].visible:
		return
	b["spr"].visible = false
	_explode(b["p"], m(3.0), 240.0, true, true)
	_fire_area(b["p"], m(1.8), 5.0, 30.0)


## Patlama; öldürdüğü zombi sayısını döndürür.
func _explode(p: Vector2, radius: float, dmg: float, big: bool, fuel := false) -> int:
	var killed := 0
	var z0 := height_at(p)
	fx.explosion(p, z0, radius, big, fuel)
	game.sfx.play("explosion" if big else "explosion_small", -2.0 if big else -7.0, 0.08, 60)
	for z in zombies:
		if not z.alive():
			continue
		var dd: float = z.pos.distance_to(p)
		if dd < radius + z.r:
			var f := 1.0 - clampf(dd / (radius + z.r), 0.0, 1.0) * 0.6
			var dirv: Vector2 = (z.pos - p).normalized()
			_shove(z, dirv * m(0.6) * f / z.spec["mass"])
			if _hurt(z, dmg * f, dirv):
				killed += 1
			_blast_victim(z, p, radius + z.r, 2.0 if big else 1.0)
	_blast_wave(p, radius, 2.0 if big else 1.0, fuel)
	special.blast(p, radius, dmg)
	# yakındaki siper de hasar alır
	if absf(p.x - bar.x) < radius:
		var i: int = bar.seg_at(p.y)
		bar.damage(i, dmg * 0.25, p.y)
	stats["boom"] += killed
	stats["multi"] = maxi(int(stats["multi"]), killed)
	if big:      # patlama yakındaki varili de ateşler: zincirleme, çok kısa arayla
		for b in barrels:
			if b["spr"].visible and not b.has("lit") and b["p"].distance_to(p) < radius + m(0.4):
				b["lit"] = true
				get_tree().create_timer(rng.randf_range(0.16, 0.38), false).timeout.connect(func():
					if is_instance_valid(b["spr"]) and barrels.has(b):
						_explode_barrel(b))
	return killed


## Yere saçılıp yanan benzin: tek, bütün bir alev gölü. ign: gözümüzün önünde tutuşur (şişe kırıldığında).
func _fire_area(p: Vector2, r: float, dur: float, dps: float, ign := false, dir := Vector2.ZERO) -> void:
	var z0 := height_at(p)
	var n: Node2D = fx.fire(iso.screen(p, z0), iso.sort_z(p, z0) + 10, r / m(1.9), null, {"as": "pool", "at": Vector3(p.x, p.y, z0), "ign": ign, "dur": dur, "dir": dir})
	special.over_truck(n.get_meta("parts").map(func(q): return q[0]), n.position, p)
	fx.boom.burn_mark(p, z0, r / m(2.2))
	fx.scar("b", p, z0, r / m(2.2))
	fire_areas.append({"p": p, "r": r, "t": dur, "dps": dps, "nodes": [n]})


func _update_fire_areas(delta: float) -> void:
	for i in range(fire_areas.size() - 1, -1, -1):
		var f: Dictionary = fire_areas[i]
		f["t"] -= delta
		if f["t"] > -1.4:
			for n in f["nodes"]:
				if is_instance_valid(n):
					fx.flicker(n, t)
		if f["t"] > 0.0:
			special.fire(f["p"], f["r"], delta)
			for z in zombies:
				if z.alive() and z.pos.distance_to(f["p"]) < f["r"] + z.r and not z.spec.get("fireproof", false):
					_hurt(z, f["dps"] * delta, Vector2.ZERO, false, true)
					if z.burn <= 0.5 and z.alive():
						_ignite(z, 3.0)
			if f["t"] < 1.6:      # son saniyelerde benzin azalır, alev çekilir
				for n in f["nodes"]:
					fx.fire_out(n, 2.6)
		elif f["t"] < -1.4:
			fire_areas.remove_at(i)


func use_skill(kind: String) -> void:
	if kind == "grenade" and grenades <= 0:
		return
	if kind == "molotov" and molotovs <= 0:
		return
	skill_mode = kind if skill_mode != kind else ""
	game.hud.set_skill_mode(skill_mode)


func _throw(kind: String, target: Vector2) -> void:
	if kind == "grenade":
		grenades -= 1
	else:
		molotovs -= 1
	var s := _shell_sprite("grenade" if kind == "grenade" else "molotov")
	var tr: Dictionary = fx.boom.new_trail(0.8, 2.3, Color(0.74, 0.72, 0.68, 0.5), 0.0) if kind == "grenade" else fx.boom.new_trail(0.45, 3.2, Color(0.95, 0.42, 0.12, 0.55), 1.0)
	talk.shout("bomba" if kind == "grenade" else "molotof", hero.pos)
	var from: Vector2 = hero.pos
	var dly: float = crew.hurl(hero, target)      # pimi çeker, gerilir; elden çıkınca uçuş başlar
	s.visible = dly <= 0.0
	throws.append({"kind": kind, "from": from, "to": target, "t": -dly, "dur": 0.85, "spr": s, "tr": tr})
	if dly <= 0.0:
		game.sfx.play("throw", -10.0)


func _update_throws(delta: float) -> void:
	for i in range(throws.size() - 1, -1, -1):
		var th: Dictionary = throws[i]
		th["t"] += delta
		if th["t"] < 0.0:
			continue
		if not th["spr"].visible:
			th["spr"].visible = true
			game.sfx.play("throw", -10.0)
		var k: float = clampf(th["t"] / th["dur"], 0.0, 1.0)
		var p: Vector2 = th["from"].lerp(th["to"], k)
		var zz: float = lerpf(hero.z + m(1.5), height_at(th["to"]), k) + sin(k * PI) * m(3.5)
		th["spr"].position = iso.screen(p, zz)
		th["spr"].rotation += delta * 14.0
		fx.boom.trail_to(th["tr"], th["spr"].position)
		if k >= 1.0:
			th["spr"].queue_free()
			fx.boom.end_trail(th["tr"])
			if th["kind"] == "grenade":
				hero.kills += _explode(th["to"], m(2.8), 230.0, true)
			else:
				game.sfx.play("glass", -6.0)
				_snd("flame", th["to"], height_at(th["to"]), -3.0, 0.05, 60)
				_fire_area(th["to"], m(2.2), 6.0, 45.0, true, iso.screen(th["to"]) - iso.screen(th["from"]))
			throws.remove_at(i)


# ------------------------------------------------------------------ otomatik silahlar
func _turret_sprite(p: Vector2, z: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = turret_tex
	s.region_enabled = true
	s.centered = false
	s.scale = Vector2.ONE / float(turret_meta["scale"])
	s.position = iso.screen(p, z)
	s.z_index = iso.sort_z(p, z) + 2
	s.z_as_relative = false
	var mat := ShaderMaterial.new()
	mat.shader = ACTOR_SHADER
	mat.set_shader_parameter("xray", 0.0)
	mat.set_shader_parameter("foot_z", z)
	mat.set_shader_parameter("min_light", 0.8)      # çukurun içi karanlık: mürettebat ve namlu seçilsin
	mat.set_shader_parameter("deck", 1.0)           # yardımcının bacakları kule döşemesinde: sokağın derinliğiyle kesilmez
	s.material = mat
	actor_layer.add_child(s)
	return s


## Namlu yönü (yerel) -> 16 yönlü sayfa karesi. Ateşte mekanizma gidip gelir, şerit ilerler; boşta nişancı doğrulup
## meydana bakar; şerit bitince kapak açılır, yardımcı yeni kutuyu oturtur, nişancı kurma kolunu çeker.
func _set_turret_frame(tu: Dictionary) -> void:
	var nd: int = int(turret_meta.get("dirs", 16))
	var w: Vector2 = iso.to_world(tu["face"])
	var k := posmod(roundi(atan2(w.y, w.x) / (TAU / nd)), nd)
	var pose := ""
	match tu["kind"]:
		"mortar":
			pose = "_f" if tu["flash"] > 0.0 else ("_l" if tu["load"] > 0.0 else "")
		_:
			if tu["load"] > 0.0:
				pose = "_r" if tu["load"] > RELOAD_T * 0.42 else "_s"
			elif tu["flash"] > 0.05:
				pose = "_f"
			elif tu["flash"] > 0.0:
				pose = "_g"
			elif tu["idle"] > 1.6 and fmod(tu["idle"] + tu["phase"], 7.0) > 3.2:
				pose = "_i"
	var name := "%s%s_%d" % [tu["kind"], pose, k]
	var s: Sprite2D = tu["spr"]
	var gun: bool = tu["kind"] != "mortar"
	if name != tu["frame"]:
		tu["frame"] = name
		var f: Dictionary = turret_meta["frames"][name]
		var pad := 20.0 if gun else 0.0      # dönen namlu karesinin dışına taşabilir
		s.region_rect = Rect2(f["rect"][0] - pad, f["rect"][1] - pad, f["rect"][2] + pad * 2.0, f["rect"][3] + pad * 2.0)
		s.offset = -Vector2(f["anchor"][0] + pad, f["anchor"][1] + pad)
		if gun:
			(s.material as ShaderMaterial).set_shader_parameter("cell", Vector4(f["rect"][0], f["rect"][1], f["rect"][2], f["rect"][3]))
	if gun:
		var up := m(0.93 if tu["kind"] == "mg" else 0.54)
		var a0: float = iso.screen(iso.to_local(Vector2.from_angle(k * TAU / nd))).angle()
		var a1: float = iso.screen(tu["face"]).angle()
		if tu["kind"] == "mg" and tu["load"] <= 0.0:      # makineli hedefe doğru eğilir
			a1 += tu["dip"]
		var tw := clampf(angle_difference(a0, a1), -0.32, 0.32)
		tu["axis"] = a0 + tw
		var k_: float = turret_meta["scale"]
		(s.material as ShaderMaterial).set_shader_parameter("turn", Vector4(0.0, -up * iso.ce * k_, a0, tw))


## Döner silahın ekseni üstünde, yuvadan r metre ileride bir nokta (tuval): namlu ucu, kızaran namlu, duman.
func _gun_at(tu: Dictionary, r: float) -> Vector2:
	var up := m(0.93 if tu["kind"] == "mg" else 0.54)
	return iso.screen(tu["pos"], tu["z"] + up) + Vector2.from_angle(tu["axis"]) * iso.screen(tu["face"]).length() * m(r)


## Silahı hedefe doğru, nişancının kaide döndürme hızıyla çevir (anında dönmez).
func _turn_turret(tu: Dictionary, want: Vector2, delta: float, speed_deg: float) -> void:
	var a: float = tu["face"].angle()
	var d := wrapf(want.angle() - a, -PI, PI)
	var step := deg_to_rad(speed_deg) * delta
	a += clampf(d, -step, step)
	tu["face"] = Vector2.from_angle(a)


const BELT := 110                                      # şeritteki fişek
const RELOAD_T := 2.7


## Kızaran namlu: uzun seriden sonra kılıfın ucundan ağza doğru solgun kor. Kendi üstüne toplanır (additive).
func _barrel_glow(tu: Dictionary) -> Line2D:
	var l := Line2D.new()
	l.width = 2.4
	l.default_color = Color(1.0, 0.32, 0.08, 0.0)
	var cv := Curve.new()
	cv.add_point(Vector2(0.0, 0.25)); cv.add_point(Vector2(0.55, 1.0)); cv.add_point(Vector2(1.0, 0.7))
	l.width_curve = cv
	l.begin_cap_mode = Line2D.LINE_CAP_ROUND
	l.end_cap_mode = Line2D.LINE_CAP_ROUND
	var mt := CanvasItemMaterial.new()
	mt.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	l.material = mt
	l.z_as_relative = false
	l.z_index = tu["spr"].z_index + 1
	l.points = PackedVector2Array([Vector2.ZERO, Vector2.ZERO])
	actor_layer.add_child(l)
	return l


## Namlunun ısısı: atışta artar, boşta düşer. Sıcak namludan ince duman tüter.
func _barrel(tu: Dictionary, delta: float) -> void:
	tu["heat"] = maxf(0.0, tu["heat"] - delta * (0.10 if tu["flash"] <= 0.0 else 0.0))
	var l: Line2D = tu["glow"]
	var h: float = clampf((tu["heat"] - 0.45) / 0.55, 0.0, 1.0)
	l.visible = h > 0.02
	if l.visible:
		l.points = PackedVector2Array([_gun_at(tu, 0.86), _gun_at(tu, 1.18)])
		l.default_color = Color(1.0, 0.24 + 0.22 * h, 0.06 + 0.08 * h, 0.55 * h)
	tu["wisp"] -= delta
	if tu["heat"] > 0.3 and tu["flash"] <= 0.0 and tu["wisp"] <= 0.0:
		tu["wisp"] = 0.28
		fx.wisp(_gun_at(tu, rng.randf_range(0.9, 1.3)), l.z_index + 1, 0.4 + 0.6 * float(tu["heat"]))


## Şerit bitti ya da ortalık sakin: yardımcı yeni kutuyu yerine oturtur. Sürerken ateş kesilir.
func _belt_change(tu: Dictionary) -> void:
	tu["load"] = RELOAD_T
	tu["burst"] = 0
	var at: Vector2 = tu["pos"]
	_snd("reload", at, tu["z"], -7.0, 0.05, 200)


func _update_turrets(delta: float) -> void:
	for tu in turrets:
		tu["cd"] -= delta
		tu["retarget"] -= delta
		tu["flash"] = maxf(0.0, tu["flash"] - delta)
		if tu["kind"] == "mortar":
			_update_mortar(tu, delta)
			continue
		var is_mg: bool = tu["kind"] == "mg"
		if is_mg:
			_barrel(tu, delta)
		if tu["load"] > 0.0:
			var was: float = tu["load"]
			tu["load"] = maxf(0.0, was - delta)
			if was > 0.55 and tu["load"] <= 0.55:
				_snd("reload_done", tu["pos"], tu["z"], -6.0, 0.05, 200)
			if tu["load"] <= 0.0:
				tu["belt"] = BELT
			_set_turret_frame(tu)
			continue
		var rng_px := m(data.MG["range"] if is_mg else data.AGL["range"] + 2.0 * lvl("agl_hiz"))
		if tu["retarget"] <= 0.0 or tu["target"] == null or not tu["target"].alive():
			tu["retarget"] = 0.5
			tu["target"] = _turret_target(tu, rng_px)
		var z = tu["target"]
		var turn := (150.0 if is_mg else 95.0) * (1.0 + 0.25 * lvl("mg_hiz") if is_mg else 1.0)
		if z == null:
			# hedef yok: nişancı meydanı tarar, namlu yavaşça sağa sola gezinir
			var scan := Vector2.from_angle(sin(t * 0.35 + tu["phase"]) * 0.75)
			_turn_turret(tu, scan, delta, 28.0)
			tu["dip"] = move_toward(tu["dip"], 0.0, delta * 0.2)
			tu["idle"] += delta
			if is_mg and tu["belt"] < BELT * 0.45 and tu["idle"] > 1.2:
				_belt_change(tu)
			_set_turret_frame(tu)
			continue
		tu["idle"] = 0.0
		if is_mg and tu["belt"] <= 0:
			_belt_change(tu)
			_set_turret_frame(tu)
			continue
		var want: Vector2 = (z.pos - tu["pos"]).normalized()
		_turn_turret(tu, want, delta, turn)
		if is_mg:
			var hub: Vector2 = iso.screen(tu["pos"], tu["z"] + m(0.93))
			var see: Vector2 = iso.screen(z.pos, z.z + m(1.0)) - hub
			tu["dip"] = move_toward(tu["dip"], clampf(angle_difference(iso.screen(want).angle(), see.angle()), -0.2, 0.2), delta * 0.7)
		_set_turret_frame(tu)
		if tu["face"].dot(want) < 0.97 or tu["cd"] > 0.0:
			continue
		var zi: int = tu["spr"].z_index + 1
		tu["flash"] = 0.105
		_set_turret_frame(tu)
		var mp: Vector2 = _gun_at(tu, 1.36 if is_mg else 0.58)
		if is_mg:
			# kısa seriler, sonra namlu soğur
			tu["burst"] += 1
			tu["belt"] -= 1
			tu["heat"] = minf(1.0, tu["heat"] + 0.021)
			tu["cd"] = 1.0 / (data.MG["rate"] * (1.0 + 0.15 * lvl("mg_hiz"))) * rng.randf_range(0.85, 1.15)
			if tu["burst"] >= 6 + 2 * lvl("mg_hiz"):
				tu["burst"] = 0
				tu["cd"] = rng.randf_range(0.5, 0.9)
			var tgt: Vector2 = iso.screen(z.pos, z.z) + Vector2(rng.randf_range(-5, 5), -m(rng.randf_range(0.7, 1.3)) * iso.ce)
			fx.muzzle(mp, (tgt - mp).normalized(), zi, true, true, false, iso.screen(tu["pos"], tu["z"] + m(0.86)), m(0.86) * iso.ce)
			game.sfx.play("mg", -13.0, 0.06)
			stats["shots"] += 1
			if rng.randf() < data.MG["acc"] * (1.0 + 0.1 * lvl("egitim") + 0.08 * lvl("mg_hasar")):
				stats["hits"] += 1
				fx.tracer(mp, tgt, zi, Color(1.0, 0.85, 0.5, 0.9), 1.0, 0.35)
				var dirw: Vector2 = (z.pos - tu["pos"]).normalized()
				var arm_k := 1.0
				if _armored(z, tgt, (tgt - mp).normalized(), 0.35):
					arm_k = 1.0 - _armor_of(z)
				else:
					fx.blood_hit(tgt, Vector2(dirw.x, -0.3).normalized(), z.view.z_index, 0.8, z.pos + dirw * m(0.5), z.z)
				_hurt(z, data.MG["dmg"] * (1.0 + 0.2 * lvl("mg_hasar")) * arm_k, dirw)
			else:
				var miss: Vector2 = tgt + Vector2(rng.randf_range(-26, 26), rng.randf_range(6, 30))
				fx.tracer(mp, miss, zi, Color(1.0, 0.85, 0.5, 0.9), 1.0, 0.35)
				fx.ricochet(miss, (miss - mp).normalized(), z.view.z_index - 2)
		else:
			tu["cd"] = 1.0 / (data.AGL["rate"] * (1.0 + 0.18 * lvl("agl_hiz"))) * rng.randf_range(0.9, 1.1)
			fx.muzzle(mp, Vector2(tu["face"].x, -0.6).normalized(), zi, true, true, false, iso.screen(tu["pos"], tu["z"] + m(0.5)), m(0.5) * iso.ce)
			game.sfx.play("thump", -6.0, 0.1)
			var lead: Vector2 = z.pos + z.vel * 0.9 + Vector2(rng.randf_range(-m(0.6), m(0.6)), rng.randf_range(-m(0.6), m(0.6)))
			var from: Vector2 = tu["pos"] + tu["face"] * m(0.58)
			_launch_shell(from, tu["z"] + m(0.54), lead, m(16.0), m(data.AGL["radius"] * (1.0 + 0.12 * lvl("agl_hasar"))), data.AGL["dmg"] * (1.0 + 0.2 * lvl("agl_hasar")))


## Havancı: bombayı namlunun ağzına uzatır, bırakır, başını eğer; bomba göğe çıkar, gözden kaybolur ve tepeden iner.
func _update_mortar(tu: Dictionary, delta: float) -> void:
	var fly: float = data.MORTAR["fly"]
	if tu["load"] > 0.0:
		tu["load"] -= delta
		if tu["load"] <= 0.0:
			tu["load"] = 0.0
			tu["flash"] = 0.75
			tu["cd"] = 1.0 / (data.MORTAR["rate"] * (1.0 + 0.18 * lvl("agl_hiz"))) * rng.randf_range(0.9, 1.1)
			var up: float = tu["z"] + m(1.2)
			var mz: Vector2 = tu["pos"] + tu["face"] * m(0.1)
			var mp: Vector2 = iso.screen(mz, up)
			fx.muzzle(mp, Vector2(tu["face"].x * 0.3, -1.0).normalized(), tu["spr"].z_index + 1, true, true, false, iso.screen(tu["pos"], tu["z"]), m(1.2) * iso.ce)
			fx.dust(iso.screen(tu["pos"], tu["z"]), tu["spr"].z_index + 1, Color(0.42, 0.39, 0.35), 0.7, 0.7)
			game.sfx.play("mortar", -5.0, 0.06)
			var kd := 1.0 + 0.2 * lvl("agl_hasar")
			shells.append({"high": true, "from": mz, "z0": up, "to": tu["aim"], "t": 0.0, "dur": fly, "radius": m(data.MORTAR["radius"] * (1.0 + 0.12 * lvl("agl_hasar"))),
				"dmg": data.MORTAR["dmg"] * kd, "by": null, "spr": _shell_sprite("mortar"), "tr": fx.boom.new_trail(0.45, 2.4, Color(0.7, 0.69, 0.66, 0.4), 0.0), "heard": false})
		_set_turret_frame(tu)
		return
	if tu["retarget"] <= 0.0 or tu["target"] == null or not tu["target"].alive():
		tu["retarget"] = 0.6
		tu["target"] = _turret_target(tu, m(data.MORTAR["range"] + 2.0 * lvl("agl_hiz")))
	var z = tu["target"]
	if z != null and tu["flash"] <= 0.0:
		# bomba havadayken hedef yürür: düşeceği yer kestirilir, siper hattına yakın düşürülmez
		var lead: Vector2 = z.pos + z.vel * (fly + 0.5) * 0.9 + Vector2(rng.randf_range(-m(0.7), m(0.7)), rng.randf_range(-m(0.7), m(0.7)))
		lead.x = maxf(lead.x, bar.x + m(3.6))
		_turn_turret(tu, (lead - tu["pos"]).normalized(), delta, 40.0)
		if tu["cd"] <= 0.0 and tu["face"].dot((lead - tu["pos"]).normalized()) > 0.96:
			tu["aim"] = lead
			tu["load"] = 0.5
	_set_turret_frame(tu)


func _turret_target(tu: Dictionary, rng_px: float):
	var best = null
	var bs := INF
	for z in zombies:
		if not z.alive() or (z.state == "enter" and z.z < -m(0.5)):
			continue
		var d: float = tu["pos"].distance_to(z.pos)
		if d > rng_px or (tu["kind"] == "agl" and d < m(4.0)) or (tu["kind"] == "mortar" and d < m(data.MORTAR["min"])) or not _in_fire_zone(z, false):
			continue
		var score := d
		if tu["kind"] != "mg":
			# bomba atar ve havan kalabalığı seçer
			var crowd := 0
			for o in zombies:
				if o.alive() and o.pos.distance_squared_to(z.pos) < m(2.0) * m(2.0):
					crowd += 1
			score -= crowd * m(3.0)
		elif z.state == "breach" or z.state == "attack":
			score -= m(12)
		elif z.state == "siege":
			score -= m(4)
		if score < bs:
			bs = score
			best = z
	return best


## 40 mm bomba: kavisli uçar, arkasında duman izi bırakır, düştüğü yerde patlar (ekran sarsılmaz).
func _launch_shell(from: Vector2, z0: float, to: Vector2, speed: float, radius: float, dmg: float, by = null) -> void:
	var dur := clampf(from.distance_to(to) / speed, 0.5, 1.4)
	shells.append({"from": from, "z0": z0, "to": to, "t": 0.0, "dur": dur, "radius": radius, "dmg": dmg, "by": by,
		"spr": _shell_sprite("he"), "tr": fx.boom.new_trail(1.0, 2.9, Color(0.74, 0.72, 0.68, 0.6), 0.95)})


func _shell_sprite(kind: String) -> Sprite2D:
	var sh := Sprite2D.new()
	sh.texture = fx.shell_tex(kind)
	sh.scale = Vector2.ONE * float(fx.SHELL_K.get(kind, 1.0))
	if kind in ["grenade", "he", "mortar"]:      # kendi ışığı yok: karanlıkta koyu bir cisimdir
		sh.material = fx.clod_mat
	sh.z_index = 3980
	sh.z_as_relative = false
	top_layer.add_child(sh)
	return sh


## Havan bombasının yolu: göğe çıkış, görünmeden süzülüş, ıslıkla tepeden iniş. Yere vurduysa true.
func _fly_high(sh: Dictionary) -> bool:
	const UP := 0.4
	const DOWN := 0.42
	var tt: float = sh["t"]
	var left: float = sh["dur"] - tt
	if not sh["heard"] and left < 0.95:
		sh["heard"] = true
		game.sfx.play("whistle", -13.0, 0.08)
	var p: Vector2
	var zz: float
	if tt < UP:
		p = sh["from"].lerp(sh["to"], 0.05 * tt / UP)
		zz = sh["z0"] + m(24.0) * tt / UP
	elif left > DOWN:
		if sh["tr"] != null:
			fx.boom.end_trail(sh["tr"])
			sh["tr"] = null
		sh["spr"].visible = false
		return false
	else:
		var k := clampf(1.0 - left / DOWN, 0.0, 1.0)
		p = sh["from"].lerp(sh["to"], 0.93 + 0.07 * k)
		zz = lerpf(m(22.0), height_at(sh["to"]), k)
	var np: Vector2 = iso.screen(p, zz)
	var sp: Sprite2D = sh["spr"]
	if sp.visible and np.distance_squared_to(sp.position) > 0.01:
		sp.rotation = (np - sp.position).angle()
	elif left <= DOWN:
		sp.rotation = PI * 0.5
	sp.scale = Vector2(1.7, 0.85)
	sp.position = np
	sp.visible = true
	if sh["tr"] != null:
		fx.boom.trail_to(sh["tr"], np)
	if left <= 0.0:
		sp.queue_free()
		_explode(sh["to"], sh["radius"], sh["dmg"], true)
		return true
	return false


func _update_shells(delta: float) -> void:
	for i in range(shells.size() - 1, -1, -1):
		var sh: Dictionary = shells[i]
		sh["t"] += delta
		if sh["t"] < 0.0:
			continue
		if sh.has("high"):
			if _fly_high(sh):
				shells.remove_at(i)
			continue
		sh["spr"].visible = true
		var k: float = clampf(sh["t"] / sh["dur"], 0.0, 1.0)
		var p: Vector2 = sh["from"].lerp(sh["to"], k)
		var arc: float = m(1.2) + sh["from"].distance_to(sh["to"]) * 0.17
		var zz: float = lerpf(sh["z0"], height_at(sh["to"]), k) + sin(k * PI) * arc
		var np: Vector2 = iso.screen(p, zz)
		if k > 0.0 and np.distance_squared_to(sh["spr"].position) > 0.01:
			sh["spr"].rotation = (np - sh["spr"].position).angle()
		# iz: kare hızı düşse de kavis köşesiz kalsın diye aradaki noktalar da eklenir
		if sh.has("drop"):
			sh["spr"].position = np
			if k >= 1.0:
				sh["spr"].queue_free()
				fx.dust(np, iso.sort_z(p, zz) + 2, Color(0.4, 0.4, 0.13), 0.35, 0.45)
				shells.remove_at(i)
			continue
		var k0: float = sh.get("k", 0.0)
		var steps := clampi(int(np.distance_to(sh["spr"].position) / 12.0), 1, 12) if k0 > 0.0 else 1
		for q in range(1, steps + 1):
			var kq := lerpf(k0, k, float(q) / steps)
			fx.boom.trail_to(sh["tr"], iso.screen(sh["from"].lerp(sh["to"], kq), lerpf(sh["z0"], height_at(sh["to"]), kq) + sin(kq * PI) * arc))
		sh["k"] = k
		sh["spr"].position = np
		if k >= 1.0:
			sh["spr"].queue_free()
			fx.boom.end_trail(sh["tr"])
			if sh.get("bile", false):
				_bile_hit(sh["to"], sh["radius"])
			elif sh.has("coal"):
				giants.coal_hit(sh["to"], sh["coal"])
			else:
				var n := _explode(sh["to"], sh["radius"], sh["dmg"], false)
				if sh["by"] != null:
					sh["by"].kills += n
			shells.remove_at(i)


# ------------------------------------------------------------------ nişangâh
func _draw_cross() -> void:
	if not running or not aim_active or ending:
		return
	var z := height_at(aim)
	var pts: PackedVector2Array = iso.ground_circle(aim, m(1.7), z, 40)
	var col := Color(1.0, 0.85, 0.45, 0.75) if skill_mode == "" else Color(1.0, 0.45, 0.3, 0.85)
	var lock := false
	for zb in zombies:
		if zb.alive() and zb.pos.distance_to(aim) < m(1.7) + zb.r:
			lock = true
			break
	if lock:
		col = Color(1.0, 0.35, 0.25, 0.9)
	if skill_mode == "":
		# lazerli nişan: yalnızca ince, sönük bir menzil halkası kalır
		cross.draw_polyline(pts, Color(1.0, 0.25, 0.2, 0.16 if lock else 0.1), 1.2, true)
		return
	cross.draw_polyline(pts, Color(0, 0, 0, 0.35), 4.0, true)
	cross.draw_polyline(pts, col, 1.6, true)
	var c: Vector2 = iso.screen(aim, z)
	var s := 9.0 + sin(t * 6.0) * 1.5
	for dvec in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
		cross.draw_line(c + dvec * s, c + dvec * (s + 10), Color(0, 0, 0, 0.5), 3.5)
		cross.draw_line(c + dvec * s, c + dvec * (s + 10), col, 1.6)
	cross.draw_circle(c, 1.8, col)
	if hero and hero.alive() and hero.state == "ready":
		var hp: Vector2 = iso.screen(hero.pos, hero.z) + Vector2(0, -m(1.2) * iso.ce)
		cross.draw_dashed_line(hp, c, Color(col.r, col.g, col.b, 0.18), 1.2, 6.0)


# ------------------------------------------------------------------ lazer nişangâh
## Tüfeğin altındaki kırmızı lazer: namludan çıkan ışın, havadaki tozda görünür
## zerreler, hedefte titreyen nokta. Gece belirginleşir, atışta seker, şarjör
## değişirken namlu aşağı iner.
func _draw_laser() -> void:
	if not running or ending or not aim_active or skill_mode != "" or hero == null or not hero.alive() or hero.state != "ready" or hero.th_t >= 0.0:
		laser_init = false
		return
	var lp = hero.view.gun_point("lz")
	var mp: Vector2 = lp if lp != null else _muzzle_point(hero)
	# hedef noktası: kilitli zombinin göğsü ya da yerdeki nişan noktası
	var tgt: Vector2
	var on_body := false
	if hero_target != null and hero_target.alive():
		var k: float = BODY_K.get(hero_target.kind, 1.0) if not hero_target.legless else BODY_K["crawler"]
		# nişan oturdukça göğüsten kafaya
		var hh := lerpf(1.15, 1.58, aim_settle * aim_settle)
		tgt = iso.screen(hero_target.pos, hero_target.z) + Vector2(0, -m(hh) * iso.ce * k)
		on_body = true
	else:
		tgt = iso.screen(aim, height_at(aim))
	# el titremesi ve nefes
	tgt += Vector2(sin(t * 2.3) * 1.6 + sin(t * 7.9) * 0.7, cos(t * 1.7) * 1.2 + sin(t * 6.1) * 0.6)
	# geri tepme: ışın bir an yukarı sıçrar
	recoil = recoil.lerp(Vector2.ZERO, clampf(get_process_delta_time() * 9.0, 0.0, 1.0))
	tgt += recoil
	# şarjör değişimi: namlu aşağı, kahramanın önündeki yere
	if reload_t > 0.0:
		var dn: Vector2 = iso.screen(hero.pos + hero.face * m(3.0), hero.z)
		var r: float = clampf(reload_t / maxf(0.01, hero_stats.get("reload", 1.0)), 0.0, 1.0)
		var w := sin(r * PI)
		tgt = tgt.lerp(dn, clampf(w * 1.6, 0.0, 1.0))
		on_body = on_body and w < 0.3
	# ışın hedefe bir anda değil, elle çevrilir gibi kayar
	if not laser_init:
		laser_end = tgt
		laser_init = true
	laser_end = laser_end.lerp(tgt, clampf(get_process_delta_time() * 22.0, 0.0, 1.0))
	var e := laser_end
	var vis := 0.45 + 0.55 * night_amt
	var beam := e - mp
	var ln := beam.length()
	if ln < 2.0:
		return
	var red := Color(1.0, 0.08, 0.04)
	# ışın: dışta geniş hâle, içte sıcak çekirdek; namluya yakın daha yoğun
	for layer in [[6.0, 0.035], [2.6, 0.09], [1.1, 0.34], [0.6, 0.5]]:
		var th: Vector2 = fx.thin(layer[0])
		var a: float = layer[1] * vis * th.y
		var c0 := Color(red.r, red.g + (0.35 if layer[0] < 1.0 else 0.0), red.b + (0.2 if layer[0] < 1.0 else 0.0), a)
		var c1 := Color(c0.r, c0.g, c0.b, a * 0.35)
		laser.draw_polyline_colors(PackedVector2Array([mp, e]), PackedColorArray([c0, c1]), th.x, true)
	# havadaki toz zerreleri ışında parlar
	var dir := beam / ln
	var nrm := Vector2(-dir.y, dir.x)
	for i in 14:
		var ph := fposmod(float(i) * 0.6180339 + t * (0.025 + 0.01 * (i % 3)), 1.0)
		var flick := 0.5 + 0.5 * sin(t * (3.0 + i) + float(i) * 2.1)
		var q := mp + beam * ph + nrm * sin(float(i) * 12.9898 + t * 0.7) * 1.2
		_laser_dot(q, 2.2 + flick * 1.6, 1.0, Color(1.0, 0.25, 0.15, 0.7 * flick * vis * night_amt))
	# hedef noktası
	var pul := 0.85 + 0.15 * sin(t * 17.0) + 0.05 * sin(t * 41.0)
	var sq := 1.0 if on_body else sin(deg_to_rad(35.0))
	for g in [[30.0, 0.24], [11.0, 0.85]]:
		_laser_dot(e, g[0] * pul, sq, Color(1.0, 0.1, 0.05, g[1] * (0.6 + 0.4 * vis)))
	_laser_dot(e, 4.6, sq, Color(1.0, 0.78, 0.62, 1.0))
	_laser_dot(e, 3.0, sq, Color(1.0, 0.85, 0.72, 1.0))
	# namlu ağzındaki lazer modülünün küçük parıltısı
	_laser_dot(mp, 4.5, 1.0, Color(1.0, 0.12, 0.06, 0.7 * vis))


func _laser_dot(c: Vector2, r: float, sq: float, col: Color) -> void:
	laser.draw_texture_rect(fx.glow_tex, Rect2(c.x - r, c.y - r * sq, r * 2.0, r * 2.0 * sq), false, col)
