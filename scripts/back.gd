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
	apply_globals()
	for p in people:
		p["view"].queue_free()
	people.clear()
	# adamlar: atölyede iki usta, kalanlar ateş başında; yaralı varsa revirde
	var sheets: Array = ["hero"]
	for c in game.crew():
		sheets.append(game.sheet_name(c["body"], c.get("weapon", "rifle")))
	var order := ["lokomotif", "atolye", "silahhane", "kogus", "depo", "kogus", "revir", "silahhane", "atolye", "kogus", "depo"]
	var used := {}
	for i in sheets.size():
		var b: String = order[i % order.size()]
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
		v.setup(game.sheet(sheets[i]), game.char_meta[sheets[i]], false, true)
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
