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
		var txt: String = game.data.BUILDINGS[id]["name"].to_upper()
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
	people.clear()
	# adamlar: atölyede iki usta, kalanlar ateş başında; yaralı varsa revirde
	var sheets: Array = ["hero"]
	var force: Array = [""]
	for c in game.crew():
		sheets.append(game.sheet_name(c["body"], c.get("weapon", "rifle")))
		force.append("revir" if int(c.get("injured", 0)) > 0 else "")
	var order := ["lokomotif", "atolye", "silahhane", "kogus", "depo", "kogus", "revir", "silahhane", "atolye", "kogus", "depo"]
	var used := {}
	for i in sheets.size():
		var b: String = order[i % order.size()]
		if force[i] != "":
			b = force[i]
		if not L["spots"].has(b):
			b = "kogus"
		var list: Array = L["spots"][b]
		var k: int = used.get(b, 0)
		if k >= list.size():
			b = "kogus"
			list = L["spots"][b]
			k = used.get(b, 0) % list.size()
		used[b] = k + 1
		var p := Vector2(list[k][0], list[k][1])
		var z: float = L["spot_z"].get(b, 0.0)
		var v := ActorView.new()
		actor_layer.add_child(v)
		v.setup(game.sheet(sheets[i]), game.char_meta[sheets[i]], false, false)
		v.set_xray_color(Color(0.6, 0.85, 1.0, 0.45))
		var face := Vector2(rng.randf_range(-1, 1), rng.randf_range(-1, 1)).normalized()
		var work := b == "atolye" or b == "lokomotif" or b == "silahhane"
		if work:
			face = Vector2(0, -1)
		v.place(iso, p, z)
		people.append({"view": v, "pos": p, "z": z, "face": face, "work": work, "ph": rng.randf() * 4.0, "turn": rng.randf_range(3, 9)})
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
		var v = p["view"]
		var meta: Dictionary = v.meta
		if p["work"]:
			p["ph"] += delta * 3.0
			var act := int(meta["act"])
			v.show_frame(int(meta["walk"]) + int(p["ph"]) % act, iso.dir_index(p["face"], v.dirs))
		else:
			p["turn"] -= delta
			if p["turn"] <= 0.0:
				p["turn"] = rng.randf_range(4, 10)
				p["face"] = p["face"].rotated(rng.randf_range(-1.2, 1.2))
			v.show_frame(int(meta["idle"]), iso.dir_index(p["face"], v.dirs))
	for id in labels:
		var lb: Control = labels[id]
		var target := 1.12 if id == hover else 1.0
		lb.scale = lb.scale.lerp(Vector2(target, target), minf(1.0, delta * 10.0))
	sel.queue_redraw()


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
