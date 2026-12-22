## Gündüz: siperlerin arkasındaki üs. Raylardaki vagonlar binalardır (koğuş, revir, atölye, depo, lokomotif).
## Vagona dokununca yükseltme paneli açılır. Adamlar kamp ateşi, tezgâh ve sedyelerin başında bekler.
extends Node2D

const ActorView = preload("res://scripts/actor_view.gd")
const FXScript = preload("res://scripts/fx.gd")
const ACTOR_SHADER = preload("res://shaders/actor.gdshader")

var game
var iso
var L: Dictionary
var fx
var map_spr: Sprite2D
var actor_layer: Node2D
var top_layer: Node2D
var decal_layer: Node2D
var hulls := {}
var labels := {}
var hover := ""
var people: Array = []
var fires: Array = []
var spark_pts: Array = []
var t := 0.0
var sel: Node2D
var active := false
var rng := RandomNumberGenerator.new()


func setup(p_game) -> void:
	game = p_game
	iso = game.iso_back
	L = game.back_layout
	map_spr = Sprite2D.new()
	map_spr.texture = game.tex["back_day"]
	map_spr.centered = false
	map_spr.position = Vector2(iso.sx0, iso.sy0)
	map_spr.scale = Vector2.ONE / iso.img_scale
	map_spr.z_index = -4096
	map_spr.z_as_relative = false
	add_child(map_spr)
	decal_layer = Node2D.new()
	add_child(decal_layer)
	actor_layer = Node2D.new()
	add_child(actor_layer)
	top_layer = Node2D.new()
	add_child(top_layer)
	fx = FXScript.new()
	add_child(fx)
	fx.setup(iso, decal_layer, top_layer, ACTOR_SHADER)
	sel = Node2D.new()
	sel.z_index = 3900
	sel.z_as_relative = false
	sel.draw.connect(_draw_sel)
	add_child(sel)
	var pz: float = L.get("platform_z", 36.0)
	for w in L["wagons"]:
		var hy: float = 1.5 * iso.px_per_m
		var z0 := 0.0
		var z1: float = {"lokomotif": 4.8, "silahhane": 2.8}.get(w["id"], 4.2) * iso.px_per_m
		var pts := PackedVector2Array()
		for x in [w["x0"], w["x1"]]:
			for y in [w["y"] - hy, w["y"] + hy]:
				for z in [z0, z1]:
					pts.append(iso.screen(Vector2(x, y), z))
		hulls[w["id"]] = {"hull": Geometry2D.convex_hull(pts), "y": w["y"]}
		var lb := _make_label(w["id"])
		lb.position = Vector2(w["label"][0], w["label"][1]) + Vector2(0, -26)
		labels[w["id"]] = lb
	for f in L.get("fx", []):
		var p := Vector2(f["p"][0], f["p"][1])
		var sp: Vector2 = iso.screen(p, f["p"][2])
		if f["kind"] == "fire":
			fires.append(fx.fire(sp, iso.sort_z(p, f["p"][2]) + 20, float(f["s"]), true))
		elif f["kind"] == "sparks":
			spark_pts.append([sp, iso.sort_z(p, f["p"][2]) + 20])


func _make_label(id: String) -> Control:
	var box := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.06, 0.06, 0.05, 0.78)
	sb.border_color = Color(0.85, 0.68, 0.35, 0.7)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(4)
	sb.content_margin_left = 9
	sb.content_margin_right = 9
	sb.content_margin_top = 3
	sb.content_margin_bottom = 3
	box.add_theme_stylebox_override("panel", sb)
	var l := Label.new()
	l.add_theme_font_size_override("font_size", 15)
	l.add_theme_color_override("font_color", Color(1.0, 0.92, 0.75))
	box.add_child(l)
	box.z_index = 3950
	box.z_as_relative = false
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.set_meta("label", l)
	top_layer.add_child(box)
	return box


func refresh_labels() -> void:
	for id in labels:
		var lb: Control = labels[id]
		var l: Label = lb.get_meta("label")
		var txt: String = game.data.up(game.data.BUILDINGS[id]["name"])
		if id == "lokomotif":
			txt += "  %d/%d" % [int(game.train()["step"]), game.data.TRAIN_STEPS.size()]
		elif game.affordable_in(id) > 0:
			txt += "  •"
		l.text = txt
		lb.reset_size()
		lb.position.x = lb.position.x  # konum sabit
		lb.pivot_offset = lb.size / 2.0


func apply_globals() -> void:
	RenderingServer.global_shader_parameter_set("map_depth", game.tex["back_depth"])
	RenderingServer.global_shader_parameter_set("map_ground", game.tex["back_ground"])
	RenderingServer.global_shader_parameter_set("map_day", game.tex["back_day"])
	RenderingServer.global_shader_parameter_set("map_night", game.tex["back_day"])
	RenderingServer.global_shader_parameter_set("map_rect", Vector4(iso.sx0, iso.sy0, iso.width, iso.height))
	RenderingServer.global_shader_parameter_set("iso_params", Vector4(iso.ce, iso.se, iso.dmin, iso.dmax - iso.dmin))
	RenderingServer.global_shader_parameter_set("night_amount", 0.0)


func enter_day() -> void:
	active = true
	if depart_spr:
		depart_spr.queue_free()
		depart_spr = null
	sel.visible = true
	for id in labels:
		(labels[id] as Control).visible = true
	apply_globals()
	for p in people:
		p["view"].queue_free()
		if p.get("bubble") != null and is_instance_valid(p["bubble"]):
			(p["bubble"] as Control).queue_free()
	people.clear()
	# adamlar: lokomotifte çekiç ve kaynak, atölyede anahtar, depodan sandık taşıyan, koğuş önünde sohbet,
	# ateş başında oturanlar; yaralılar revirde
	var bodies: Array = ["hero"]
	var force: Array = [""]
	for c in game.crew():
		bodies.append(String(c.get("body", "survivor1")))
		force.append("revir" if int(c.get("injured", 0)) > 0 else "")
	var order := ["lokomotif", "lokomotif", "depo", "kogus", "kogus", "atolye", "silahhane", "kogus", "atolye", "kogus", "kogus"]
	var used := {}
	var talkers: Array = []
	for i in bodies.size():
		var b: String = order[i % order.size()]
		if force[i] != "":
			b = force[i]
		var k: int = used.get(b, 0)
		used[b] = k + 1
		var role := "idle"
		var p := Vector2.ZERO
		var z := 0.0
		var face := Vector2(0, -1)
		var route: Array = []
		match b:
			"lokomotif":
				role = "hammer" if k % 2 == 0 else "weld"
			"atolye":
				role = "wrench" if k % 2 == 0 else "hammer"
			"silahhane":
				role = "wrench"
			"depo":
				role = "carry"
				route = [Vector2(330, 352), Vector2(118, 340)]
			"revir":
				role = "sit"
			"kogus":
				role = "talk" if k < 2 else "sit"
		if b == "depo":
			p = route[0]
		elif b == "kogus" and role == "sit":
			# ateşin çevresinde oturanlar, yüzleri ateşe dönük
			var fire_p := Vector2(-272, 332)
			var ang := -0.9 + float(k - 2) * 1.5
			p = fire_p + Vector2(cos(ang), sin(ang)) * 46.0
			face = (fire_p - p).normalized()
		elif b == "kogus":
			# iki kişi karşılıklı sohbet
			p = Vector2(-196.0 + 34.0 * k, 352.0 - 6.0 * k)
			face = Vector2(-1 if k == 1 else 1, -0.15).normalized()
			talkers.append(i)
		else:
			if not L["spots"].has(b):
				b = "kogus"
			var list: Array = L["spots"][b]
			var q: Array = list[k % list.size()]
			p = Vector2(q[0], q[1])
			z = L["spot_z"].get(b, 0.0)
			if b == "revir":
				face = Vector2(rng.randf_range(-1, 1), 1).normalized()
		var sheet_n: String = String(bodies[i]) + "_work"
		if not game.char_meta.has(sheet_n):
			sheet_n = game.sheet_name(String(bodies[i]), "rifle")
			if role != "talk" and role != "sit":
				role = "legacy"
		var v := ActorView.new()
		actor_layer.add_child(v)
		v.setup(game.sheet(sheet_n), game.char_meta[sheet_n], false, false)
		v.place(iso, p, z)
		people.append({"view": v, "pos": p, "z": z, "face": face, "role": role, "ph": rng.randf() * 4.0, "turn": rng.randf_range(3, 9),
			"route": route, "leg": 0, "loaded": true, "wait": rng.randf_range(0.0, 1.5), "last_f": -1, "say_cd": rng.randf_range(2.0, 9.0),
			"bubble": null, "b": b})
	if talkers.size() == 2:
		people[talkers[0]]["partner"] = talkers[1]
		people[talkers[1]]["partner"] = talkers[0]
	refresh_labels()


func _process(delta: float) -> void:
	if not active:
		return
	t += delta
	for f in fires:
		fx.flicker(f, t)
	for sp in spark_pts:
		if rng.randf() < delta * 1.6:
			fx.sparks(sp[0], sp[1], 0.5)
			game.sfx.play("impact_celik", -30.0, 0.2)
	for p in people:
		_update_person(p, delta)
	for id in labels:
		var lb: Control = labels[id]
		var target := 1.12 if id == hover else 1.0
		lb.scale = lb.scale.lerp(Vector2(target, target), minf(1.0, delta * 10.0))
	sel.queue_redraw()


const LINES := {
	"talk": ["Kazanın basıncı hâlâ tutmuyor.", "Bu gece kuzeyden gelirler, eminim.", "Çay kaldı mı?", "Kardeşimi Kadıköy'de kaybettim.",
		"Tren kalkınca ilk iş denizi göreceğim.", "Cephaneyi idareli kullanın.", "Dün gece az kalsın siperi aşıyorlardı.",
		"Sefere kim çıkacak?", "Uyku yok, nöbet var.", "Raylar Gebze'ye kadar sağlam mı acaba?", "Telsizde yine ses yok.",
		"Yanıkları gördün mü? Ateş işlemiyor onlara.", "Kömür üç günlük ancak."],
	"work": ["Şu cıvatayı tut!", "Sac yamalı, bir kat daha kaynak lazım.", "Anahtarı uzat!", "Buhar borusu sızdırıyor.",
		"Az kaldı, bir vuruş daha.", "Kömür yetmez bu gidişle.", "Contayı değiştirmek lazım."],
	"carry": ["Son sandık bu.", "Ağır be...", "Kenara çekil!"],
	"sit": ["Bacağım hâlâ zonkluyor.", "Biraz soluklanayım.", "Ateş iyi geldi."],
}


func _set_frame(p: Dictionary, f: int) -> void:
	var v = p["view"]
	v.show_frame(f, iso.dir_index(p["face"], v.dirs))
	p["last_f"] = f


func _update_person(p: Dictionary, delta: float) -> void:
	var v = p["view"]
	var meta: Dictionary = v.meta
	var role: String = p["role"]
	p["ph"] += delta
	p["say_cd"] -= delta
	if role == "legacy" or not meta.has("work"):
		# eski sayfa: yalnız bekleme karesi, arada etrafa bakınır
		p["turn"] -= delta
		if p["turn"] <= 0.0:
			p["turn"] = rng.randf_range(4, 10)
			p["face"] = (p["face"] as Vector2).rotated(rng.randf_range(-1.2, 1.2))
		_set_frame(p, int(meta["idle"]))
		return
	match role:
		"hammer":
			var n := int(meta["hammer_n"])
			var cyc := 1.45
			var f := int(fmod(p["ph"], cyc) / cyc * n)
			if f == 4 and p["last_f"] != int(meta["hammer"]) + 4:
				var hp: Vector2 = iso.screen(p["pos"] + (p["face"] as Vector2) * 26.0, p["z"] + 36.0)
				fx.sparks(hp, v.z_index + 2, 0.35)
				game.sfx.play("impact_celik", -26.0, 0.15)
			_set_frame(p, int(meta["hammer"]) + f)
		"weld":
			var f := int(p["ph"] * 7.0) % int(meta["weld_n"])
			_set_frame(p, int(meta["weld"]) + f)
			if rng.randf() < delta * 9.0:
				var wp_: Vector2 = iso.screen(p["pos"] + (p["face"] as Vector2) * 30.0, p["z"] + 26.0)
				fx.sparks(wp_, v.z_index + 2, 0.2)
				var g: Sprite2D = fx._sprite(fx.glow_tex, wp_, v.z_index + 3, true, Color(0.75, 0.85, 1.0, rng.randf_range(0.5, 0.9)), Vector2(0.5, 0.5) * rng.randf_range(0.7, 1.3))
				fx._fade_free(g, 0.06)
			if rng.randf() < delta * 0.4:
				game.sfx.play("scrap", -30.0, 0.2)
		"wrench":
			var n := int(meta["wrench_n"])
			_set_frame(p, int(meta["wrench"]) + int(fmod(p["ph"], 1.3) / 1.3 * n))
		"talk":
			var n := int(meta["talk_n"])
			var speaking: bool = p.get("speaking", false) or not p.has("partner")
			if speaking:
				_set_frame(p, int(meta["talk"]) + int(fmod(p["ph"], 1.6) / 1.6 * n))
			else:
				_set_frame(p, int(meta["idle"]))
			if p["say_cd"] <= 0.0:
				p["say_cd"] = rng.randf_range(4.0, 7.0)
				_say(p, "talk")
				p["speaking"] = true
				if p.has("partner"):
					var o: Dictionary = people[int(p["partner"])]
					o["speaking"] = false
					o["say_cd"] = maxf(float(o["say_cd"]), rng.randf_range(2.6, 3.4))
		"sit":
			var n := int(meta["sit_n"])
			p["turn"] -= delta
			if p["turn"] <= 0.0:
				p["turn"] = rng.randf_range(3, 8)
				p["sf"] = (int(p.get("sf", 0)) + 1) % n
			_set_frame(p, int(meta["sit"]) + int(p.get("sf", 0)))
		"carry":
			_update_carrier(p, delta)
		_:
			_set_frame(p, int(meta["idle"]))
	if p["say_cd"] <= 0.0 and role != "talk":
		p["say_cd"] = rng.randf_range(10.0, 22.0)
		if rng.randf() < 0.6:
			_say(p, "work" if role in ["hammer", "weld", "wrench"] else role)


func _update_carrier(p: Dictionary, delta: float) -> void:
	var v = p["view"]
	var meta: Dictionary = v.meta
	var route: Array = p["route"]
	if p["wait"] > 0.0:
		p["wait"] -= delta
		_set_frame(p, int(meta["idle"]))
		return
	var tgt: Vector2 = route[(int(p["leg"]) + 1) % route.size()]
	var to: Vector2 = tgt - p["pos"]
	var spd: float = 1.25 * float(iso.px_per_m) * (0.8 if p["loaded"] else 1.0)
	var step: float = spd * delta
	if to.length() <= step:
		p["pos"] = tgt
		p["leg"] = (int(p["leg"]) + 1) % route.size()
		p["loaded"] = int(p["leg"]) == 0   # depodan yüklenir, lokomotifte bırakır
		p["wait"] = rng.randf_range(1.2, 2.2)
		if not p["loaded"]:
			game.sfx.play("thump", -26.0, 0.2)
	else:
		p["pos"] += to.normalized() * step
		p["face"] = to.normalized()
	p["ph"] += step / (1.4 * iso.px_per_m) - delta   # adım uzunluğuna bağlı kare
	var key := "carry" if p["loaded"] else "walk"
	var n := int(meta[key + "_n"])
	v.place(iso, p["pos"], p["z"])
	_set_frame(p, int(meta[key]) + int(fmod(p["ph"], 1.0) * n))
	if p["bubble"]:
		(p["bubble"] as Control).position = iso.screen(p["pos"], p["z"]) + Vector2(-(p["bubble"] as Control).size.x / 2.0, -112)


func _say(p: Dictionary, kind: String) -> void:
	var pool: Array = LINES.get(kind, LINES["talk"])
	if pool.is_empty():
		return
	if p["bubble"] != null and is_instance_valid(p["bubble"]):
		(p["bubble"] as Control).queue_free()
	var box := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.96, 0.94, 0.88, 0.9)
	sb.set_corner_radius_all(7)
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	sb.content_margin_top = 3
	sb.content_margin_bottom = 3
	sb.shadow_color = Color(0, 0, 0, 0.35)
	sb.shadow_size = 3
	box.add_theme_stylebox_override("panel", sb)
	var l := Label.new()
	l.text = String(pool[rng.randi() % pool.size()])
	l.add_theme_font_size_override("font_size", 13)
	l.add_theme_color_override("font_color", Color(0.12, 0.1, 0.08))
	box.add_child(l)
	box.z_index = 3940
	box.z_as_relative = false
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_layer.add_child(box)
	box.reset_size()
	box.position = iso.screen(p["pos"], p["z"]) + Vector2(-box.size.x / 2.0, -112)
	box.modulate.a = 0.0
	p["bubble"] = box
	var tw := box.create_tween()
	tw.tween_property(box, "modulate:a", 1.0, 0.25)
	tw.tween_interval(2.6)
	tw.tween_property(box, "modulate:a", 0.0, 0.4)
	tw.tween_callback(box.queue_free)


func pick(wp: Vector2) -> String:
	var best := ""
	var by := -INF
	for id in hulls:
		var h: Dictionary = hulls[id]
		if Geometry2D.is_point_in_polygon(wp, h["hull"]) and h["y"] > by:
			by = h["y"]
			best = id
	return best


func _unhandled_input(ev: InputEvent) -> void:
	if not active or game.hud.panel_open():
		return
	if ev is InputEventMouseMotion:
		hover = pick(get_canvas_transform().affine_inverse() * ev.position)
	elif (ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT) or (ev is InputEventScreenTouch and ev.pressed):
		var id := pick(get_canvas_transform().affine_inverse() * ev.position)
		if id != "":
			hover = id
			game.sfx.play("click", -8.0)
			game.hud.open_building(id)


func _draw_sel() -> void:
	if hover == "" or not hulls.has(hover):
		return
	var h: PackedVector2Array = hulls[hover]["hull"]
	var a := 0.35 + 0.15 * sin(t * 4.0)
	sel.draw_colored_polygon(h, Color(1.0, 0.8, 0.4, 0.06))
	sel.draw_polyline(h, Color(1.0, 0.8, 0.4, a), 2.0, true)


# ------------------------------------------------------------------ final: son tren kalkıyor
## Boş raylar görüntüsünün üstünde ayrı render edilmiş tren katmanı raylar boyunca kayar;
## bacadan buhar, düdük, kalkış sesi. Bitince done çağrılır.
var depart_spr: Sprite2D


func play_departure(done: Callable) -> void:
	active = false
	game.back_stage_loaded = -1
	for p in people:
		p["view"].visible = false
		if p.get("bubble") != null and is_instance_valid(p["bubble"]):
			(p["bubble"] as Control).queue_free()
	for id in labels:
		(labels[id] as Control).visible = false
	sel.visible = false
	var dir := "res://assets/scenes/back/s5/"
	if not ResourceLoader.exists(dir + "loco.png"):
		done.call()
		return
	map_spr.texture = load(dir + "noloco.png")
	var J: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "loco.json"))
	var pm: float = iso.px_per_m
	var ly: float = 6.2 * pm
	var face0: Vector2 = iso.screen(Vector2(0, ly + 1.15 * pm))
	var dxv: Vector2 = iso.screen(Vector2(pm, ly + 1.15 * pm)) - face0
	var spr := Sprite2D.new()
	spr.texture = load(dir + "loco.png")
	spr.centered = false
	var base: Vector2 = Vector2(iso.sx0, iso.sy0) + Vector2(J["crop"][0], J["crop"][1]) / iso.img_scale
	spr.position = base
	spr.scale = Vector2.ONE / iso.img_scale
	spr.z_index = 10
	spr.z_as_relative = false
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/loco.gdshader")
	mat.set_shader_parameter("face0", face0)
	mat.set_shader_parameter("dx", dxv)
	mat.set_shader_parameter("cut_m", 13.9)
	spr.material = mat
	add_child(spr)
	depart_spr = spr
	# buhar: bacadan, dünya koordinatında kalır (tren ilerledikçe arkada iz bırakır)
	var ch := Vector2(J["chimney"][0], J["chimney"][1])
	var steam := CPUParticles2D.new()
	steam.z_index = 12
	steam.z_as_relative = false
	steam.local_coords = false
	steam.amount = 70
	steam.lifetime = 4.5
	steam.texture = fx.soft_tex
	steam.direction = Vector2(-0.2, -1)
	steam.spread = 14
	steam.initial_velocity_min = 22
	steam.initial_velocity_max = 40
	steam.gravity = Vector2(-5, -8)
	steam.damping_min = 4
	steam.damping_max = 7
	var sc := Curve.new()
	sc.add_point(Vector2(0, 0.35)); sc.add_point(Vector2(1, 2.6))
	steam.scale_amount_curve = sc
	steam.scale_amount_min = 0.7
	steam.scale_amount_max = 1.2
	steam.color_ramp = fx._grad([Color(0.9, 0.9, 0.88, 0), Color(0.86, 0.86, 0.84, 0.55), Color(0.7, 0.7, 0.7, 0)], [0.0, 0.12, 1.0])
	steam.position = (ch - base) * iso.img_scale
	steam.speed_scale = 0.6
	spr.add_child(steam)
	game.sfx.weather("train_idle", -15.0)
	var moved := {"m": 0.0}
	var travel := 22.0
	var tw := create_tween()
	tw.tween_interval(1.4)
	tw.tween_callback(func(): game.sfx.play("horn", -3.0))
	tw.tween_interval(1.6)
	tw.tween_callback(func():
		game.sfx.play("train_depart", -2.0)
		steam.speed_scale = 1.0
		steam.amount = 110)
	tw.tween_method(func(x: float):
		moved["m"] = x
		var o: Vector2 = dxv * x
		spr.position = base + o
		mat.set_shader_parameter("off", o)
		mat.set_shader_parameter("moved_m", x)
		steam.speed_scale = 1.0 + x * 0.08, 0.0, travel, 12.0).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func(): steam.emitting = false)
	tw.tween_interval(1.2)
	tw.tween_callback(func(): game.sfx.weather(""))
	tw.tween_callback(done)
