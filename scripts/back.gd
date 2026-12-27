## Gündüz: gar arkasındaki kamp. Barınaklara (koğuş, revir, atölye, silahhane, depo) ya da trene dokununca yükseltme
## paneli açılır. Trenin her adımı (0..24) ayrı bir katmandır; aynı anda yalnız biri bellekte durur.
## Kamp halkı back.json'daki yürüme ızgarasında yer yer dolaşır, durur, çalışır, ateş başına oturur; engellerin
## ve birbirinin içinden geçmez. Ses yalnız görülen işlerden gelir (çekiç, kaynak, anahtar, ateş çıtırtısı).
extends Node2D

const ActorView = preload("res://scripts/actor_view.gd")
const FXScript = preload("res://scripts/fx.gd")
const ACTOR_SHADER = preload("res://shaders/actor.gdshader")
const HOME := "res://assets/scenes/back/"      # Haydarpaşa; kalkış katmanı (loco) her şehirde bunun
var DIR := HOME

## Üs güneşi ön saldırı sahnesinden alçak: gölge sola-geriye ve uzun düşer (build_back.light ile aynı yön).
const SHADOW_ROT := -0.946
const SHADOW_SCALE := Vector2(0.74, 1.28)
const PERSON_LIGHT := Color(1.95, 1.72, 1.46)      # sayfalar koyu render edildi: alçak ikindi güneşine uyarla
const MIN_PEOPLE := 9          # kamp halkı en çok bu sayıya tamamlar
const FOLK_NIGHT := 1.3        # ilk gün kahraman yalnızdır; atlatılan her geceyle kampa bu kadar kişi sığınır
const NEAR := 34.0             # kişiler arası rahat mesafe (px, 85 cm)
const BODY := 20.0             # gövdeler bundan fazla yaklaşamaz (px, 50 cm)
const STRIDE := 1.4            # bir yürüme döngüsünde alınan yol (m)

var game
var iso
var L: Dictionary
var fx
var map_spr: Sprite2D
var train_spr: Sprite2D
var actor_layer: Node2D
var top_layer: Node2D
var decal_layer: Node2D
var hulls := {}
var labels := {}
var contact_tex: Texture2D
var hover := ""
var sync_t := 1.0
var people: Array = []
var base_fx: Array = []        # sürekli etkiler: {kind, node/pos, ...}
var step_fx: Array = []
var step_root: Node2D
var step := -1
var step_data: Dictionary = {}
var base_depth: Image
var depth_tex: ImageTexture
var astar := AStarGrid2D.new()
var nav_free := PackedByteArray()      # 1: omuz paylı serbest hücre
var nav_open := PackedByteArray()      # 1: engelsiz hücre
var nw := 0
var nh := 0
var cell := 10.0
var nav_o := Vector2.ZERO
var busy := {}                 # durak anahtarı -> kişi
var t := 0.0
var sel: Node2D
var active := false
var boarding := false
var rng := RandomNumberGenerator.new()
var check := OS.get_environment("ST_DAY") != ""      # deneme: içinden geçme / çakışma sayımı


func setup(p_game) -> void:
	game = p_game
	iso = game.iso_back
	L = game.back_layout
	DIR = game.back_dir
	map_spr = _map_sprite(null, Vector2(iso.sx0, iso.sy0), -4096)
	train_spr = _map_sprite(null, Vector2.ZERO, -4095)
	decal_layer = Node2D.new()
	add_child(decal_layer)
	actor_layer = Node2D.new()
	add_child(actor_layer)
	top_layer = Node2D.new()
	add_child(top_layer)
	step_root = Node2D.new()
	add_child(step_root)
	fx = FXScript.new()
	add_child(fx)
	fx.setup(iso, decal_layer, top_layer, ACTOR_SHADER)
	sel = Node2D.new()
	sel.z_index = 3900
	sel.z_as_relative = false
	sel.draw.connect(_draw_sel)
	add_child(sel)
	for w in L["buildings"]:
		var pts := PackedVector2Array()
		for x in [w["x0"], w["x1"]]:
			for y in [w["y0"], w["y1"]]:
				for z in [w["z0"], w["z1"]]:
					pts.append(iso.screen(Vector2(x, y), z))
		hulls[w["id"]] = {"hull": Geometry2D.convex_hull(pts), "y": w["y1"]}
		var lb := _make_label(w["id"])
		lb.set_meta("at", Vector2(w["label"][0], w["label"][1]))
		labels[w["id"]] = lb
	base_depth = load(DIR + "base_d.webp")
	_setup_nav()
	for f in L["fx"]:
		_add_fx(f, base_fx, top_layer)
	_ash()


# ------------------------------------------------------------------ bellek
## Üs görüntüleri yalnız gündüz ekran kartında durur; gece yerini zombi ve ekip sayfalarına bırakır.
const PEOPLE := ["hero", "survivor1", "survivor2", "survivor3", "civilian"]
var asked: Array = []


func _tex_list(k: int) -> Array:
	k = clampi(k, 0, (L["steps"] as Array).size() - 1)
	var a := [DIR + "base.png", DIR + "ground.png", DIR + "t%02d.png" % k, DIR + "t%02d_d.webp" % k]
	for n in PEOPLE:
		if game.char_meta.has(n + "_work"):
			a.append("res://assets/characters/%s_work.png" % n)
	return a


## Arka planda istemeye başlar (sonuç ekranı).
func want_tex(k: int) -> void:
	if map_spr.texture != null:
		return
	for p in _tex_list(k):
		if not asked.has(p) and ResourceLoader.exists(p):
			ResourceLoader.load_threaded_request(p)
			asked.append(p)


func _take_tex(p: String) -> Resource:
	if asked.has(p):
		asked.erase(p)
		return ResourceLoader.load_threaded_get(p)
	return load(p)


func load_tex() -> void:
	if map_spr.texture != null:
		return
	map_spr.texture = _take_tex(DIR + "base.png")
	game.tex["back_day"] = map_spr.texture
	game.tex["back_ground"] = _take_tex(DIR + "ground.png")
	for n in PEOPLE:
		if game.char_meta.has(n + "_work"):
			game.sheets[n + "_work"] = _take_tex("res://assets/characters/%s_work.png" % n)
	step = -1


func drop_tex() -> void:
	for p in asked:
		ResourceLoader.load_threaded_get(p)
	asked.clear()
	_clear_people()
	_end_departure()
	map_spr.texture = null
	train_spr.texture = null
	depth_tex = null
	step = -1
	game.tex.erase("back_day")
	game.tex.erase("back_ground")
	game.sheets.clear()


func _map_sprite(tex: Texture2D, pos: Vector2, z: int) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.position = pos
	s.scale = Vector2.ONE / float(iso.img_scale)
	s.z_index = z
	s.z_as_relative = false
	add_child(s)
	return s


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
	l.add_theme_font_size_override("font_size", 14)
	l.add_theme_color_override("font_color", Color(1.0, 0.92, 0.75))
	box.add_child(l)
	box.z_index = 3950
	box.z_as_relative = false
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.set_meta("label", l)
	box.set_meta("id", id)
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
		lb.position = (lb.get_meta("at") as Vector2) - Vector2(lb.size.x / 2.0, lb.size.y)
		lb.pivot_offset = lb.size / 2.0


# ------------------------------------------------------------------ trenin adımı
## k. adımın katmanını yükler: renk (saydam kenarlı kırpım), derinlik (taban kopyasına yapıştırılır), yürüme
## engelleri ve o adımın etkileri. Yalnız ekran karardığında çağrılır; oyun sırasında iş yapmaz.
func set_step(k: int) -> void:
	k = clampi(k, 0, (L["steps"] as Array).size() - 1)
	if k == step:
		return
	step = k
	step_data = L["steps"][k]
	var c: Array = step_data["crop"]
	train_spr.texture = _take_tex(DIR + "t%02d.png" % k)
	train_spr.position = Vector2(iso.sx0, iso.sy0) + Vector2(c[0], c[1]) / float(iso.img_scale)
	train_spr.visible = true
	_set_depth(_take_tex(DIR + "t%02d_d.webp" % k), Vector2i(int(c[0]), int(c[1])))
	_set_nav(step_data["cells"])
	for f in step_fx:
		if is_instance_valid(f.get("node")):
			(f["node"] as Node).queue_free()
	step_fx.clear()
	for f in step_data["fx"]:
		_add_fx(f, step_fx, step_root)


func _set_depth(img: Image, at: Vector2i) -> void:
	var d: Image = base_depth.duplicate()
	if img:
		if img.get_format() != d.get_format():
			img = img.duplicate()
			img.convert(d.get_format())
		d.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), at)
	# trenin arkasında kalan ateş, lamba, duman görünmez
	for f in base_fx:
		if f.has("node"):
			(f["node"] as CanvasItem).visible = not _covered(d, f["at"])
	d.convert(Image.FORMAT_RG8)
	depth_tex = ImageTexture.create_from_image(d)


## Nokta (px, z dahil) derinlik görüntüsünde daha yakın bir şeyin arkasında mı?
func _covered(d: Image, at: Vector3) -> bool:
	var sp: Vector2 = iso.screen(Vector2(at.x, at.y), at.z + 6.0)
	var q := Vector2i((sp - Vector2(iso.sx0, iso.sy0)) * float(iso.img_scale))
	if q.x < 0 or q.y < 0 or q.x >= d.get_width() or q.y >= d.get_height():
		return false
	var c := d.get_pixelv(q)
	var scene: float = (roundf(c.r * 255.0) * 256.0 + roundf(c.g * 255.0)) / 65535.0 * (iso.dmax - iso.dmin) + iso.dmin
	return scene < float(iso.depth(Vector2(at.x, at.y), at.z + 6.0)) - 60.0


func apply_globals() -> void:
	RenderingServer.global_shader_parameter_set("map_depth", depth_tex)
	RenderingServer.global_shader_parameter_set("map_ground", game.tex["back_ground"])
	RenderingServer.global_shader_parameter_set("map_day", game.tex["back_day"])
	RenderingServer.global_shader_parameter_set("map_night", game.tex["back_day"])
	RenderingServer.global_shader_parameter_set("map_rect", Vector4(iso.sx0, iso.sy0, iso.width, iso.height))
	RenderingServer.global_shader_parameter_set("iso_params", Vector4(iso.ce, iso.se, iso.dmin, iso.dmax - iso.dmin))
	RenderingServer.global_shader_parameter_set("night_amount", 0.0)
	RenderingServer.global_shader_parameter_set("torch_p", Vector4.ZERO)


# ------------------------------------------------------------------ duman, ateş, lamba, toz
func _add_fx(f: Dictionary, list: Array, parent: Node2D) -> void:
	var p := Vector2(f["p"][0], f["p"][1])
	var z := float(f["p"][2])
	var sp: Vector2 = iso.screen(p, z)
	var sz: int = iso.sort_z(p, z)
	var s := float(f["s"])
	var n0 := list.size()
	match String(f["kind"]):
		"fire":
			list.append({"kind": "fire", "node": fx.fire(sp, sz + 20, s * 0.8, parent, {"hide": Vector3(p.x, p.y, z)}), "pos": sp, "next": rng.randf_range(1, 4)})
		"smoke":
			list.append({"kind": "smoke", "node": _smoke(sp, sz + 30, s * 1.25, Color(0.66, 0.63, 0.59), 0.5, parent)})
		"chimney":
			list.append({"kind": "smoke", "node": _smoke(sp, sz + 60, s * 2.0, Color(0.46, 0.44, 0.42), 0.72, parent)})
		"steam":
			list.append({"kind": "smoke", "node": _smoke(sp, sz + 40, s * 1.1, Color(0.9, 0.88, 0.85), 0.36, parent)})
		"weld":
			list.append({"kind": "weld", "pos": sp, "z": sz + 24, "s": s, "until": 0.0, "next": rng.randf_range(0.5, 3.0)})
		"lamp":
			var g := Sprite2D.new()
			g.texture = fx.glow_tex
			g.material = fx.add_mat
			g.position = sp
			g.scale = Vector2(0.62, 0.62) * s
			g.modulate = Color(1.0, 0.66, 0.32, 0.4)
			g.z_index = sz + 10
			g.z_as_relative = false
			parent.add_child(g)
			list.append({"kind": "lamp", "node": g, "pos": sp, "ph": rng.randf() * 6.0, "s": s})
	for i in range(n0, list.size()):
		list[i]["at"] = Vector3(p.x, p.y, z)


func _smoke(pos: Vector2, z: int, s: float, col: Color, a: float, parent: Node2D) -> CPUParticles2D:
	var sm := CPUParticles2D.new()
	sm.position = pos
	sm.z_index = clampi(z, -4000, 3890)
	sm.z_as_relative = false
	sm.amount = 20
	sm.lifetime = 5.0
	sm.preprocess = 5.0
	sm.texture = fx.smoke_tex
	sm.material = fx.smoke_mat
	sm.anim_offset_max = 0.999
	sm.angle_min = -30.0
	sm.angle_max = 30.0
	sm.direction = Vector2(0.35, -1)
	sm.spread = 9
	sm.initial_velocity_min = 13.0
	sm.initial_velocity_max = 21.0
	sm.gravity = Vector2(4.5, -2.0)
	sm.angular_velocity_min = -14.0
	sm.angular_velocity_max = 14.0
	sm.scale_amount_min = 0.42 * s * fx.SMOKE_K
	sm.scale_amount_max = 0.68 * s * fx.SMOKE_K
	var c := Curve.new()
	c.max_value = 3.0
	c.add_point(Vector2(0, 0.28)); c.add_point(Vector2(0.3, 0.9)); c.add_point(Vector2(1, 2.5))
	sm.scale_amount_curve = c
	sm.color_ramp = fx._grad([Color(col, 0), Color(col, a), Color(col, a * 0.45), Color(col, 0)], [0.0, 0.08, 0.45, 1.0])
	parent.add_child(sm)
	return sm


## Kampın üstünde süzülen seyrek kül ve toz: tek üretici, az parça.
func _ash() -> void:
	var a := CPUParticles2D.new()
	a.z_index = 3880
	a.z_as_relative = false
	a.amount = 34
	a.lifetime = 11.0
	a.preprocess = 11.0
	a.texture = fx.soft_tex
	a.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	a.emission_rect_extents = Vector2(760, 330)
	a.direction = Vector2(1, 0.25)
	a.spread = 25
	a.initial_velocity_min = 7.0
	a.initial_velocity_max = 20.0
	a.gravity = Vector2(0.6, 0.9)
	a.scale_amount_min = 0.02
	a.scale_amount_max = 0.055
	a.color_ramp = fx._grad([Color(0.8, 0.76, 0.7, 0), Color(0.8, 0.76, 0.7, 0.55), Color(0.8, 0.76, 0.7, 0)], [0.0, 0.4, 1.0])
	top_layer.add_child(a)


func _run_fx(list: Array, delta: float) -> void:
	for f in list:
		if f.has("node") and not (f["node"] as CanvasItem).visible:
			continue
		match String(f["kind"]):
			"fire":
				fx.flicker(f["node"], t)
				f["next"] -= delta
				if f["next"] <= 0.0:
					f["next"] = rng.randf_range(4.0, 11.0)
					game.sfx.play_at("camp_fire", f["pos"], 0.0, -14.0, 0.15, 1500)
			"lamp":
				# kabloda hafif salınım + cılız titreme
				var g: Sprite2D = f["node"]
				var ph: float = f["ph"]
				g.position = (f["pos"] as Vector2) + Vector2(sin(t * 1.1 + ph) * 1.6, 0.0)
				var dip := 0.55 if fmod(t * 0.37 + ph, 5.0) < 0.05 else 1.0
				g.modulate.a = 0.4 * dip * (0.92 + 0.08 * sin(t * 9.0 + ph * 3.0))
			"weld":
				# yalnız başında kaynakçı varken parlar
				if f.get("on", false):
					f["next"] -= delta
					if f["next"] <= 0.0:
						f["until"] = t + rng.randf_range(0.5, 1.5)
						f["next"] = rng.randf_range(1.8, 4.5)
						game.sfx.play_at("camp_weld", f["pos"], 0.0, -13.0, 0.08, 2600)
					if t < float(f["until"]):
						_arc(f["pos"], int(f["z"]), delta, 1.0)


func _arc(pos: Vector2, z: int, delta: float, k: float) -> void:
	if rng.randf() < delta * 20.0:
		var g: Sprite2D = fx._sprite(fx.glow_tex, pos, z + 3, true, Color(0.72, 0.84, 1.0, rng.randf_range(0.45, 0.85)), Vector2(0.55, 0.55) * rng.randf_range(0.6, 1.25) * k)
		fx._fade_free(g, 0.06)
	if rng.randf() < delta * 7.0:
		fx.sparks(pos, z, 0.22 * k)


# ------------------------------------------------------------------ yürüme ızgarası
func _setup_nav() -> void:
	var n: Dictionary = L["nav"]
	nw = int(n["w"])
	nh = int(n["h"])
	cell = float(n["cell"])
	nav_o = Vector2(n["x0"], n["y0"])
	astar.region = Rect2i(0, 0, nw, nh)
	astar.cell_size = Vector2(cell, cell)
	astar.offset = nav_o + Vector2(cell, cell) * 0.5
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	nav_free.resize(nw * nh)
	nav_open.resize(nw * nh)
	for j in nh:
		var row: String = n["rows"][j]
		for i in nw:
			var ch := row.unicode_at(i)
			if ch != 35:
				astar.set_point_weight_scale(Vector2i(i, j), [1.0, 1.0, 1.35, 1.9, 2.8][ch - 48])


func _set_nav(cells: Array) -> void:
	var rows: Array = L["nav"]["rows"]
	for j in nh:
		var row: String = rows[j]
		for i in nw:
			nav_open[j * nw + i] = 0 if row.unicode_at(i) == 35 else 1
	for c in cells:
		nav_open[int(c)] = 0
	for j in nh:
		for i in nw:
			var k := j * nw + i
			var ok := nav_open[k] == 1 and i > 0 and j > 0 and i < nw - 1 and j < nh - 1
			if ok:
				ok = nav_open[k - 1] == 1 and nav_open[k + 1] == 1 and nav_open[k - nw] == 1 and nav_open[k + nw] == 1
			nav_free[k] = 1 if ok else 0
			astar.set_point_solid(Vector2i(i, j), not ok)


func _cell(p: Vector2) -> Vector2i:
	var q := (p - nav_o) / cell
	return Vector2i(clampi(int(q.x), 0, nw - 1), clampi(int(q.y), 0, nh - 1))


func _is_free(p: Vector2) -> bool:
	var c := _cell(p)
	return nav_free[c.y * nw + c.x] == 1


func _is_open(p: Vector2) -> bool:
	var c := _cell(p)
	return nav_open[c.y * nw + c.x] == 1


func _nearest_free(p: Vector2) -> Vector2i:
	var c := _cell(p)
	for r in 7:
		var best := Vector2i(-1, -1)
		var bd := INF
		for j in range(c.y - r, c.y + r + 1):
			for i in range(c.x - r, c.x + r + 1):
				if i < 0 or j < 0 or i >= nw or j >= nh or nav_free[j * nw + i] == 0:
					continue
				var d := astar.get_point_position(Vector2i(i, j)).distance_squared_to(p)
				if d < bd:
					bd = d
					best = Vector2i(i, j)
		if best.x >= 0:
			return best
	return Vector2i(-1, -1)


func _clear_line(a: Vector2, b: Vector2) -> bool:
	var n := int(a.distance_to(b) / (cell * 0.5)) + 1
	for i in range(1, n + 1):
		if not _is_free(a.lerp(b, float(i) / n)):
			return false
	return true


## from -> to yolu (px). Duran kişilerin hücreleri geçici olarak kapatılır; sonuç kısa görüş hatlarıyla yumuşatılır.
func _find_path(from: Vector2, to: Vector2, me: Dictionary) -> PackedVector2Array:
	var a := _nearest_free(from)
	var b := _nearest_free(to)
	if a.x < 0 or b.x < 0:
		return PackedVector2Array()
	var shut: Array[Vector2i] = []
	for o in people:
		if o == me or o["mode"] == "gone" or o.has("fixed"):
			continue
		# yürüyenler yalnız tıkanınca ve yakındaysa engel sayılır
		if o["mode"] == "go" and (int(me["jam"]) == 0 or from.distance_to(o["pos"]) > 120.0):
			continue
		var c := _cell(o["pos"])
		for d in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var q: Vector2i = c + d
			if q != a and q != b and astar.is_in_boundsv(q) and not astar.is_point_solid(q):
				astar.set_point_solid(q, true)
				shut.append(q)
	var raw := astar.get_point_path(a, b)
	for q in shut:
		astar.set_point_solid(q, false)
	if raw.is_empty():
		return raw
	var out := PackedVector2Array()
	var i := 0
	while i < raw.size() - 1:
		var j := mini(i + 7, raw.size() - 1)
		while j > i + 1 and not _clear_line(raw[i], raw[j]):
			j -= 1
		out.append(raw[j])
		i = j
	return out


# ------------------------------------------------------------------ kamp halkı
## Kişinin gün içindeki yerleri: [yer, ağırlık]. "tren" o adımın iş durakları.
const DAYS := {
	"tren": [["tren", 7.0], ["ates", 1.0], ["su", 0.8], ["depo", 1.4], ["atolye", 1.0]],
	"atolye": [["atolye", 6.0], ["depo", 1.2], ["tren", 1.4], ["ates", 1.0]],
	"silahhane": [["silahhane", 6.0], ["gezi", 1.2], ["ates", 0.8], ["depo", 0.8]],
	"depo": [["depo", 6.0], ["tren", 1.6], ["su", 1.2], ["kogus", 0.8]],
	"kogus": [["kogus", 4.0], ["ates", 3.0], ["gezi", 1.4], ["su", 1.0]],
	"revir": [["revir", 5.0], ["su", 1.0], ["ates", 0.8], ["kogus", 1.0]],
	"hero": [["gezi", 2.6], ["tren", 2.4], ["silahhane", 1.6], ["ates", 1.4], ["atolye", 1.4], ["kogus", 1.0]],
	"halk": [["ates", 3.0], ["kogus", 2.6], ["su", 2.0], ["gezi", 1.6], ["mezar", 1.0], ["depo", 1.4], ["revir", 0.6]],
}
const HANDS := ["tren", "atolye", "hero", "depo", "silahhane"]
const CARRY_TO := ["tren", "atolye", "kogus", "ates", "silahhane"]


func enter_day() -> void:
	active = true
	boarding = false
	_end_departure()
	sel.visible = true
	for id in labels:
		(labels[id] as Control).visible = true
	apply_globals()
	_clear_people()
	var cast: Array = [["hero", "hero", false, -1]]
	var jobs := ["tren", "tren", "atolye", "depo", "silahhane", "tren", "revir", "kogus", "atolye", "depo", "kogus"]
	var i := 0
	for c in game.crew():
		var hurt: bool = int(c.get("injured", 0)) > 0
		cast.append([String(c.get("body", "survivor1")), "revir" if hurt else jobs[i % jobs.size()], hurt, int(c["id"])])
		if not hurt:
			i += 1
	var folk := ["civilian", "survivor1", "survivor3", "survivor2"]
	var past: int = maxi(0, game.day_n() - 1)
	var need := clampi(int(past * FOLK_NIGHT), 0, maxi(2, MIN_PEOPLE - cast.size()))
	for k in need:
		# küçük ekipte halk da işe koşulur ki tren başı ve atölye boş kalmasın
		var job := "halk"
		if game.crew().size() < 3 and k < 2:
			job = ["tren", "atolye"][k]
		cast.append([folk[(k + game.crew().size()) % folk.size()], job, false, -1])
	for q in cast:
		_spawn(q[0], q[1], q[2], q[3])
	refresh_labels()


## Gündüz ekibe katılan kişi: herkes yerinde kalır, yeni gelen kampın sol yolundan yürüyerek girer.
func add_person(body: String, cid := -1) -> void:
	if not active:
		return
	_spawn(body, ["tren", "atolye", "depo"][rng.randi() % 3], false, cid)
	var p: Dictionary = people[people.size() - 1]
	if p.has("fixed"):
		return
	var c := _nearest_free(Vector2(-14.0, 1.2) * float(iso.px_per_m))
	if c.x >= 0:
		p["pos"] = astar.get_point_position(c)
		p["left"] = 0.0
		_place(p)


## Gün içinde ekip değişirse (alım, sabah olayı: gelen kişi, yaralanan, iyileşen) kamp da değişir.
func sync_crew() -> void:
	if not active or boarding:
		return
	for c in game.crew():
		var p := {}
		for q in people:
			if q["cid"] == int(c["id"]):
				p = q
				break
		var hurt: bool = int(c.get("injured", 0)) > 0
		if p.is_empty():
			add_person(String(c.get("body", "survivor1")), int(c["id"]))
		elif hurt and not p["hurt"] and not p.has("fixed"):
			p["hurt"] = true
			p["job"] = "revir"
			var s := _pick_spot(p)
			if s.is_empty() or not _go(p, s):
				p["left"] = INF
		elif not hurt and p["hurt"]:
			p["hurt"] = false
			p["job"] = "tren"
			p["left"] = rng.randf_range(1.0, 6.0)


func _clear_people() -> void:
	for p in people:
		(p["view"] as Node).queue_free()
		_drop_bubble(p)
	people.clear()
	busy.clear()


func _spawn(body: String, job: String, hurt: bool, cid := -1) -> void:
	var sheet_n := body + "_work"
	if not game.char_meta.has(sheet_n):
		sheet_n = game.sheet_name(body, "rifle")
	var v := ActorView.new()
	actor_layer.add_child(v)
	v.setup(game.sheet(sheet_n), game.char_meta[sheet_n], false, false)
	if v.shadow_spr:
		v.shadow_spr.material.set_shader_parameter("shadow_alpha", 0.55)
		# ayak dibindeki koyu değme gölgesi: kişi yere basar (aynı gölge gereci, engelin arkasında görünmez)
		if contact_tex == null:
			contact_tex = _contact()
		var c := Sprite2D.new()
		c.texture = contact_tex
		c.top_level = true
		c.z_index = -4093
		c.z_as_relative = false
		c.scale = Vector2(0.5, 0.23)
		var cm: ShaderMaterial = v.shadow_spr.material.duplicate()
		cm.set_shader_parameter("shadow_alpha", 0.72)
		c.material = cm
		v.add_child(c)
		v.set_meta("contact", c)
	# aynı gövdeden iki kişi birebir aynı durmasın: küçük ton farkı
	var k := rng.randf_range(0.86, 1.06)
	v.modulate = Color(PERSON_LIGHT.r * k, PERSON_LIGHT.g * k * rng.randf_range(0.96, 1.02), PERSON_LIGHT.b * k * rng.randf_range(0.92, 1.04))
	var p := {"view": v, "pos": Vector2.ZERO, "z": 0.0, "face": Vector2(0, 1), "want": Vector2(0, 1), "job": job, "hurt": hurt, "cid": cid, "mode": "work", "role": "idle",
		"path": PackedVector2Array(), "pi": 0, "spot": "", "left": 0.0, "ph": rng.randf() * 4.0, "spd": rng.randf_range(1.02, 1.3), "loaded": false,
		"stuck": 0.0, "jam": 0, "last_f": -1, "say_cd": rng.randf_range(3.0, 14.0), "bubble": null, "turn": rng.randf_range(3, 8), "sf": rng.randi() % 2, "place": ""}
	people.append(p)
	# başlangıç: doğrudan bir durakta, işin ortasında
	var s := _pick_spot(p, true)
	if s.is_empty():
		s = _any_spot()
	_take(p, s)
	p["pos"] = Vector2(s["p"][0], s["p"][1])
	p["z"] = float(s.get("z", 0.0))
	if s.has("z"):
		p["fixed"] = true
	_start_work(p, s)
	p["left"] *= rng.randf_range(0.25, 1.0)      # herkes aynı anda kalkmasın
	if p["role"] == "idle":
		p["left"] += 6.0
	p["face"] = p["want"]
	_place(p)


func _contact() -> Texture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(0, 0, 0, 1), Color(0, 0, 0, 0.62), Color(0, 0, 0, 0)])
	g.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	var tx := GradientTexture2D.new()
	tx.gradient = g
	tx.fill = GradientTexture2D.FILL_RADIAL
	tx.fill_from = Vector2(0.5, 0.5)
	tx.fill_to = Vector2(1.0, 0.5)
	tx.width = 64
	tx.height = 64
	return tx


func _spots(place: String) -> Array:
	return step_data.get("work", []) if place == "tren" else (L["spots"] as Dictionary).get(place, [])


func _key(place: String, i: int) -> String:
	return "%s:%d" % [place, i]


## Boş bir durak seç: yer ağırlığa göre, durak rastgele. first: sahne kurulurken (iskele üstü duraklar yalnız burada).
func _pick_spot(p: Dictionary, first := false) -> Dictionary:
	if p["hurt"]:
		for i in _spots("revir").size():
			var s: Dictionary = _spots("revir")[i]
			if s["role"] == "sit" and (first or not s.has("z")) and not busy.has(_key("revir", i)) and not _crowded(s, p):
				return _tag(s, "revir", i)
	# trenin başı boş kalmasın: iki kişiden az çalışan varsa eli iş tutan oraya gider
	if not first and p["job"] in HANDS and _count_at("tren", p) < 2:
		var tr := _spots("tren")
		var o0 := rng.randi()
		for n in tr.size():
			var ti := (o0 + n) % tr.size()
			if not busy.has(_key("tren", ti)) and not (tr[ti] as Dictionary).has("z") and not _crowded(tr[ti], p):
				return _tag(tr[ti], "tren", ti)
	var list: Array = DAYS[p["job"]]
	var own: bool = first and p["job"] != "halk"      # güne kendi işinin başında başlar; halk dağınık
	for attempt in 8:
		var place := ""
		if own and attempt < 2:
			place = list[0][0]
		else:
			var tot := 0.0
			for e in list:
				tot += float(e[1]) * (0.25 if e[0] == p["place"] and not first else 1.0)
			var r := rng.randf() * tot
			for e in list:
				r -= float(e[1]) * (0.25 if e[0] == p["place"] and not first else 1.0)
				if r <= 0.0:
					place = e[0]
					break
		var opts: Array = []
		var sp := _spots(place)
		for i in sp.size():
			if busy.has(_key(place, i)) or _key(place, i) == p["spot"]:
				continue
			if (sp[i] as Dictionary).has("z") and not first or _crowded(sp[i], p):
				continue
			opts.append(i)
		if opts.size() > 0:
			var i: int = opts[0] if first else opts[rng.randi() % opts.size()]
			return _tag(sp[i], place, i)
	return {}


func _count_at(place: String, me: Dictionary) -> int:
	var n := 0
	for o in people:
		if o != me and o["mode"] != "gone" and o["place"] == place:
			n += 1
	return n


## Bu durağın dibinde başka biri duruyor ya da oraya gidiyor mu?
func _crowded(s: Dictionary, p: Dictionary) -> bool:
	var at := Vector2(s["p"][0], s["p"][1])
	for o in people:
		if o == p or o["mode"] == "gone":
			continue
		var g: Dictionary = o.get("goal", {})
		var q: Vector2 = Vector2(g["p"][0], g["p"][1]) if o["mode"] == "go" and g.has("p") else o["pos"]
		if at.distance_to(q) < 22.0:
			return true
	return false


## Yol açılmıyor: başka bir yere dön.
func _give_up(p: Dictionary) -> void:
	var from: String = p["goal"].get("place", "")
	for k in 8:
		var s := _pick_spot(p)
		if not s.is_empty() and s.get("place", "") != from and _go(p, s):
			return
	p["mode"] = "work"
	p["role"] = "idle"
	p["left"] = 2.0


func _any_spot() -> Dictionary:
	for place in L["spots"]:
		for i in _spots(place).size():
			if not busy.has(_key(place, i)):
				return _tag(_spots(place)[i], place, i)
	return _tag(_spots("ates")[0], "ates", 0)


func _tag(s: Dictionary, place: String, i: int) -> Dictionary:
	var o := s.duplicate()
	o["key"] = _key(place, i)
	o["place"] = place
	return o


func _take(p: Dictionary, s: Dictionary) -> void:
	if p["spot"] != "":
		busy.erase(p["spot"])
	p["spot"] = s["key"]
	p["place"] = s["place"]
	busy[s["key"]] = p


func _start_work(p: Dictionary, s: Dictionary) -> void:
	p["mode"] = "work"
	p["role"] = s["role"]
	p["want"] = Vector2(s["face"][0], s["face"][1]).normalized()
	p["ph"] = rng.randf() * 3.0
	match String(s["role"]):
		"sit": p["left"] = rng.randf_range(25, 60)
		"idle": p["left"] = rng.randf_range(5, 14)
		"talk": p["left"] = rng.randf_range(14, 32)
		"carry": p["left"] = rng.randf_range(1.6, 2.8)
		_: p["left"] = rng.randf_range(22, 55)
	if p["hurt"]:
		p["left"] = INF
	if p["loaded"]:       # yükü burada bırakır
		p["loaded"] = false
		game.sfx.play_at("thump", (p["view"] as Node2D).position, 0.0, -30.0, 0.2, 300)


func _go(p: Dictionary, s: Dictionary) -> bool:
	var tgt := Vector2(s["p"][0], s["p"][1])
	var via := Vector2(s["via"][0], s["via"][1]) if s.has("via") else tgt
	var path := _find_path(p["pos"], via, p)
	if path.is_empty() and (p["pos"] as Vector2).distance_to(via) > cell * 2.0:
		return false
	path.append(tgt)
	_take(p, s)
	p["goal"] = s
	p["path"] = path
	p["pi"] = 0
	p["mode"] = "go"
	p["stuck"] = 0.0
	return true


func _next_task(p: Dictionary) -> void:
	if p.has("fixed") or p["hurt"]:
		p["left"] = 30.0
		return
	var carry: bool = p["role"] == "carry"
	for k in 6:
		var s := {}
		if carry:
			var to: String = CARRY_TO[rng.randi() % CARRY_TO.size()]
			var sp := _spots(to)
			for i in sp.size():
				if not busy.has(_key(to, i)) and not (sp[i] as Dictionary).has("z") and sp[i]["role"] != "sit" and to != p["place"]:
					s = _tag(sp[i], to, i)
					break
		else:
			s = _pick_spot(p)
		if s.is_empty():
			continue
		if _go(p, s):
			p["loaded"] = carry
			return
	p["left"] = rng.randf_range(3, 7)


# ------------------------------------------------------------------ her kare
func _process(delta: float) -> void:
	if not active and not boarding:
		return
	delta = minf(delta, 0.1)
	t += delta
	_run_fx(base_fx, delta)
	_run_fx(step_fx, delta)
	for f in step_fx:
		if f["kind"] == "weld":
			f["on"] = false
	for p in people:
		if p["mode"] == "go":
			_walk(p, delta)
		elif p["mode"] == "work":
			_work(p, delta)
	if check:
		_check()
	if boarding:
		return
	_life(delta)
	sync_t -= delta
	if sync_t <= 0.0:
		sync_t = 1.0
		sync_crew()
	for id in labels:
		var lb: Control = labels[id]
		var target := 1.12 if id == hover else 1.0
		lb.scale = lb.scale.lerp(Vector2(target, target), minf(1.0, delta * 10.0))
	sel.queue_redraw()


## Yaşam sesleri: sürekli uğultu yok; birkaç saniyede bir, sesi çıkaran kişinin ya da yerin olduğu yönden kısa bir ses.
var life_t := 3.0
var life_last := ""


func _life(delta: float) -> void:
	life_t -= delta
	if life_t > 0.0:
		return
	life_t = rng.randf_range(4.5, 11.0)
	var opts: Array = []
	for p in people:
		var at: Vector2 = (p["view"] as Node2D).position
		if p["mode"] == "go":
			opts.append(["camp_steps", at, -12.0])
			continue
		if p["mode"] != "work":
			continue
		match String(p["place"]):
			"ates": opts.append(["camp_pots", at, -12.0])
			"tren": opts.append(["camp_shovel", at, -12.0])
			"atolye": opts.append(["camp_saw", at, -12.0])
			"revir": opts.append(["camp_cough", at, -12.0])
			"depo", "su": opts.append(["camp_steps", at, -12.0])
		if p["role"] == "talk" and not _listener(p).is_empty():
			opts.append(["camp_talk", at, -12.0])
	for i in opts.size():
		var o: Array = opts[rng.randi() % opts.size()]
		if o[0] != life_last:
			life_last = o[0]
			game.sfx.play_at(o[0], o[1], 0.0, o[2], 0.05, 3000)
			return


## Deneme kipi: engel içinde yürüyen ya da birbirine giren kişileri bildirir.
func _check() -> void:
	if int(t / 20.0) != int((t - 0.034) / 20.0):
		var w := 0
		for p in people:
			w += 1 if p["mode"] == "go" else 0
		print("USTE t=", snappedf(t, 0.1), " kisi=", people.size(), " yuruyen=", w, " trende=", _count_at("tren", {}))
	for i in people.size():
		var p: Dictionary = people[i]
		if p["mode"] == "gone":
			continue
		if p["mode"] == "go" and not _is_open(p["pos"]):
			print("NAV engelde ", p["job"], " ", (p["pos"] as Vector2) / 40.0, " -> ", p["spot"], " t=", snappedf(t, 0.1))
		for j in range(i + 1, people.size()):
			var o: Dictionary = people[j]
			if o["mode"] != "gone" and (p["mode"] == "go" or o["mode"] == "go") and (p["pos"] as Vector2).distance_to(o["pos"]) < 18.0:
				print("NAV carpisma ", ((p["pos"] as Vector2) / 40.0).snappedf(0.01), " ", ((o["pos"] as Vector2) / 40.0).snappedf(0.01), " ", p["mode"], " ", o["mode"], " ", p["spot"], " ", o["spot"], " t=", snappedf(t, 0.1))


func _place(p: Dictionary) -> void:
	(p["view"] as Object).call("place", iso, p["pos"], p["z"])
	if (p["view"] as Object).has_meta("contact"):
		((p["view"] as Object).get_meta("contact") as Sprite2D).position = (p["view"] as Node2D).position + Vector2(-1.0, -1.5)


func _set_frame(p: Dictionary, f: int) -> void:
	var v = p["view"]
	v.show_frame(f, iso.dir_index(p["face"], v.dirs))
	if v.shadow_spr:
		v.shadow_spr.rotation = SHADOW_ROT
		v.shadow_spr.scale = v.scale * SHADOW_SCALE
	p["last_f"] = f


func _turn_to(p: Dictionary, d: Vector2, delta: float, rate := 6.5) -> void:
	if d.length_squared() < 0.001:
		return
	var a := (p["face"] as Vector2).angle_to(d)
	p["face"] = (p["face"] as Vector2).rotated(clampf(a, -rate * delta, rate * delta)).normalized()


func _walk(p: Dictionary, delta: float) -> void:
	var v = p["view"]
	var meta: Dictionary = v.meta
	var path: PackedVector2Array = p["path"]
	var pos: Vector2 = p["pos"]
	var pi: int = p["pi"]
	var last := pi >= path.size() - 1
	var tgt: Vector2 = path[pi]
	var to := tgt - pos
	if to.length() < (3.0 if last else 11.0):
		if last:
			p["pos"] = tgt
			_place(p)
			_arrive(p)
			return
		p["pi"] = pi + 1
		return
	var dir := to.normalized()
	var spd: float = float(p["spd"]) * float(iso.px_per_m) * (0.8 if p["loaded"] else 1.0)
	# başkalarına yol ver: önündekinin sağından dolaş, çok yakınsa yavaşla/dur
	var steer := dir
	var slow := 1.0
	for o in people:
		if o == p or o.has("fixed"):
			continue
		var d: Vector2 = (o["pos"] as Vector2) - pos
		var dl := d.length()
		if dl > NEAR * 1.5 or dl < 0.01 or d.dot(dir) <= 0.0:
			continue
		var side := dir.orthogonal()
		var lat := d.dot(side)
		if absf(lat) > NEAR * 0.75:
			continue
		var w := 1.0 - dl / (NEAR * 1.5)
		var moving: bool = o["mode"] == "go"
		if moving and (o["face"] as Vector2).dot(dir) > 0.4:
			# ikisi de ötekini önünde görüyorsa yalnız sıra numarası büyük olan bekler
			if (-d).dot(o["face"]) > 0.0 and people.find(p) < people.find(o):
				continue
			slow = minf(slow, clampf((dl - 16.0) / 26.0, 0.0, 1.0))      # aynı yöne gidenin arkasında kal
		else:
			var sgn := -1.0 if (lat > 2.0 or (absf(lat) <= 2.0)) else 1.0
			steer += side * sgn * w * 1.7
			if dl < 17.0:
				slow = minf(slow, 0.25)
	steer = steer.normalized()
	var stepv := steer * spd * slow * delta
	var np := pos + stepv
	if not last and not _is_free(np):
		np = pos + dir * spd * slow * delta
		steer = dir
		if not _is_open(np):
			np = pos
	# kimse kimsenin içinden geçmez: BODY'den yakına girecek adım yerine yana kay, olmuyorsa dur
	if not (p.has("board") and int(p["jam"]) > 1):
		var near := _too_near(p, np)
		if near.size() > 0:
			var away: Vector2 = (near["pos"] as Vector2) - pos
			np = pos + away.normalized().orthogonal() * -spd * 0.6 * delta
			if not _is_open(np) or _too_near(p, np).size() > 0:
				np = pos
	var moved := np.distance_to(pos)
	# hedefe yaklaşamayan (yerinde sallanan dahil) tıkanmış sayılır
	if (np - pos).dot(dir) < spd * delta * 0.3:
		p["stuck"] += delta
		if p["stuck"] > 1.2:
			p["stuck"] = 0.0
			p["jam"] = int(p["jam"]) + 1
			if p.has("board"):
				_go(p, p["goal"])
			elif int(p["jam"]) > 2 or not _go(p, p["goal"]):
				_give_up(p)
			return
	else:
		p["stuck"] = maxf(0.0, float(p["stuck"]) - delta)
	p["pos"] = np
	_turn_to(p, steer, delta, 9.0)
	_place(p)
	p["ph"] += moved / (STRIDE * float(iso.px_per_m))
	if moved < 0.05:
		_set_frame(p, int(meta["idle"]))
	elif meta.has("work"):
		var key := "carry" if p["loaded"] else "walk"
		_set_frame(p, int(meta[key]) + int(fmod(p["ph"], 1.0) * int(meta[key + "_n"])))
	else:
		_set_frame(p, int(meta.get("walk", 0)) + int(fmod(p["ph"], 1.0) * int(meta.get("walk_n", 8))))
	_follow_bubble(p)


## q noktasına girince BODY'den yakın kalacağı (ve yaklaştığı) kişi; yoksa boş.
func _too_near(p: Dictionary, q: Vector2) -> Dictionary:
	for o in people:
		if o == p or o["mode"] == "gone" or o.has("fixed"):
			continue
		var nd := q.distance_to(o["pos"])
		if nd < BODY and nd < (p["pos"] as Vector2).distance_to(o["pos"]) - 0.001:
			return o
	return {}


func _arrive(p: Dictionary) -> void:
	p["jam"] = 0
	if p.has("board"):
		p["mode"] = "gone"
		var tw := create_tween()
		tw.tween_property(p["view"], "modulate:a", 0.0, 0.35)
		tw.tween_callback(func(): (p["view"] as CanvasItem).visible = false)
		return
	_start_work(p, p["goal"])


var hush_until := 0      # son sözden sonraki sessizlik (ms)


## Söz ancak doğruyken söylenir: [ilk adım, son adım, söz]. Adım = trenin sıradaki işi (24 = tren hazır).
const LINES := {
	"talk": [[13, 22, "Kazanın basıncı hâlâ tutmuyor."], [0, 24, "Bu gece kuzeyden gelirler, eminim."], [0, 24, "Çay kaldı mı?"],
		[0, 24, "Kardeşimi Kadıköy'de kaybettim."], [0, 24, "Tren kalkınca ilk iş denizi göreceğim."], [0, 24, "Cephaneyi idareli kullanın."],
		[0, 23, "Sefere kim çıkacak?"], [0, 24, "Uyku yok, nöbet var."], [8, 24, "Raylar Gebze'ye kadar sağlam mı acaba?"],
		[0, 24, "Telsizden bir haber var mı?"], [0, 14, "Kömür üç günlük ancak."], [0, 5, "Bu hurda yürür mü dersin?"],
		[12, 22, "İlk geldiğimde bu tren bir hurda yığınıydı."], [24, 24, "Bu gece son. Sabaha yoldayız."], [24, 24, "Eşyanı topladın mı?"]],
	"tren": [[0, 0, "Şu taşı kenara alalım."], [0, 3, "Pas iki parmak olmuş."], [1, 3, "Krikoyu biraz daha kaldır!"],
		[2, 3, "Dikkat, gövde oynuyor!"], [4, 6, "Alev borularının yarısı çürük."], [4, 6, "Bu delikten kol geçer, yama büyük olsun."],
		[5, 7, "Sac yamalı, bir kat daha kaynak lazım."], [8, 11, "Contayı değiştirmek lazım."], [9, 10, "Biyel eğri, ısıtıp düzelteceğiz."],
		[10, 11, "Fren pabuçları bitmiş."], [13, 16, "Buhar borusu sızdırıyor."], [12, 14, "Tenderin dibi delik, su tutmaz."],
		[16, 19, "Bu levhayı kurşun delmez."], [17, 21, "Kaynak soğusun, ötekine geçeriz."], [20, 22, "Vagon kancasını bir daha yokla."],
		[23, 23, "Basınç yükseliyor, gözün ibrede olsun."], [24, 24, "Her şey hazır, son bir kontrol."], [24, 24, "Yağını tamamla, bu gece gidiyoruz."],
		[1, 23, "Şu cıvatayı tut!"], [1, 23, "Az kaldı, bir vuruş daha."]],
	"silahhane": [[0, 24, "Namluyu iyice silmek lazım."], [0, 24, "Şarjör yayı gevşemiş."], [0, 24, "Bu tüfek bu gece de dayanır."]],
	"work": [[0, 24, "Anahtarı uzat!"], [0, 24, "Şu cıvatayı tut!"], [0, 24, "Az kaldı, bir vuruş daha."]],
	"sit": [[0, 24, "Biraz soluklanayım."], [0, 24, "Ayaklarım su topladı."]],
	"hurt": [[0, 24, "Bacağım hâlâ zonkluyor."], [0, 24, "Sargıyı akşama değiştirelim."]],
	"mezar": [[0, 24, "Rahat uyu kardeşim."], [0, 24, "Sizi unutmadık."]],
	"yalniz": [[0, 24, "Tek başıma da olsa bu tren kalkacak."], [0, 24, "Bu ışığı elbet biri görür."], [0, 24, "Bir ses mi geldi? Yok, rüzgâr."],
		[0, 24, "Hava kararmadan siperi toparlamalıyım."]],
}


## Yalnız Haydarpaşa'da söylenenler
const FAR_TALK := ["Tren kalkınca ilk iş denizi göreceğim.", "Raylar Gebze'ye kadar sağlam mı acaba?"]


## O sabah gerçekten söylenebilecek sözler.
func _lines(p: Dictionary, kind: String) -> Array:
	var step := int(game.train()["step"])
	var night: int = game.day_n()
	var here: Dictionary = game.data.C.get("day", {})
	var out: Array = (here.get(kind, []) as Array).duplicate()
	for l: Array in LINES["yalniz" if people.size() < 2 else kind]:
		if step < int(l[0]) or step > int(l[1]) or (not here.is_empty() and (int(l[1]) < 23 or int(l[0]) > 1 or String(l[2]) in FAR_TALK)):
			continue
		if String(l[2]).ends_with("!") and _listener(p, 220.0).is_empty():      # emir ancak yanında biri varken
			continue
		out.append(l[2])
	if people.size() > 1:
		if kind == "talk":
			if night > 1 and game.bar_frac() < 0.55:
				out.append("Dün gece az kalsın siperi aşıyorlardı.")
			if night > 6:
				out.append("Yanıkları gördün mü? Ateş işlemiyor onlara.")
		elif kind == "sit" and p["place"] == "ates":
			out.append("Ateş iyi geldi.")
	return out


func _work(p: Dictionary, delta: float) -> void:
	var v = p["view"]
	var meta: Dictionary = v.meta
	var role: String = p["role"]
	p["ph"] += delta
	p["say_cd"] -= delta
	p["left"] -= delta
	_turn_to(p, p["want"], delta)
	if p["left"] <= 0.0:
		_next_task(p)
		return
	var ready: bool = absf((p["face"] as Vector2).angle_to(p["want"])) < 0.35
	if not meta.has("work") or not ready:
		_set_frame(p, int(meta["idle"]))
		return
	var hand: Vector2 = (p["pos"] as Vector2) + (p["face"] as Vector2) * 27.0
	match role:
		"hammer":
			var n := int(meta["hammer_n"])
			var cyc := 1.45
			# birkaç vuruş, kısa soluk
			if fmod(p["ph"], cyc * 5.0) > cyc * 4.0:
				_set_frame(p, int(meta["idle"]))
			else:
				var f := int(fmod(p["ph"], cyc) / cyc * n)
				if f == 4 and p["last_f"] != int(meta["hammer"]) + 4:
					var hp: Vector2 = iso.screen(hand, p["z"] + 34.0)
					fx.sparks(hp, v.z_index + 2, 0.25)
					game.sfx.play_at("camp_hammer", hp, 0.0, -12.0, 0.05, 120)
				_set_frame(p, int(meta["hammer"]) + f)
		"weld":
			var on := fmod(p["ph"], 5.2) < 3.4
			_set_frame(p, int(meta["weld"]) + (int(p["ph"] * 7.0) % int(meta["weld_n"]) if on else 0))
			if on:
				var wp_: Vector2 = iso.screen(hand + (p["face"] as Vector2) * 4.0, p["z"] + 26.0)
				_arc(wp_, v.z_index + 2, delta, 0.85)
				if rng.randf() < delta * 0.7:
					game.sfx.play_at("camp_weld", wp_, 0.0, -13.0, 0.08, 2600)
		"wrench":
			var n := int(meta["wrench_n"])
			if fmod(p["ph"], 7.0) > 5.2:
				_set_frame(p, int(meta["idle"]))
			else:
				_set_frame(p, int(meta["wrench"]) + int(fmod(p["ph"], 1.3) / 1.3 * n))
				if rng.randf() < delta * 0.16 and p["place"] in ["tren", "atolye"]:
					game.sfx.play_at("camp_wrench", v.position, 0.0, -11.0, 0.08, 1800)
		"talk":
			var n := int(meta["talk_n"])
			var alone := _listener(p).is_empty()
			var speaking: bool = fmod(p["ph"] + float(p["turn"]), 7.0) < (2.2 if alone else 3.6)
			_set_frame(p, int(meta["talk"]) + int(fmod(p["ph"], 1.6) / 1.6 * n) if speaking else int(meta["idle"]))
		"sit":
			p["turn"] -= delta
			if p["turn"] <= 0.0:
				p["turn"] = rng.randf_range(3, 8)
				p["sf"] = (int(p["sf"]) + 1) % int(meta["sit_n"])
			_set_frame(p, int(meta["sit"]) + int(p["sf"]))
		_:
			# bekler, arada başka yöne bakar
			p["turn"] -= delta
			if p["turn"] <= 0.0 and role == "idle" and p["place"] != "mezar":
				p["turn"] = rng.randf_range(2.5, 6)
				p["want"] = (p["want"] as Vector2).rotated(rng.randf_range(-0.9, 0.9))
			_set_frame(p, int(meta["idle"]))
	if p["say_cd"] <= 0.0:
		p["say_cd"] = rng.randf_range(24.0, 50.0)
		if rng.randf() < 0.55 and _bubbles() == 0 and Time.get_ticks_msec() > hush_until:      # kampta da tek tük konuşulur
			if p["place"] == "mezar":
				_say(p, "mezar")
			elif role in ["hammer", "weld", "wrench"]:
				_say(p, p["place"] if p["place"] in ["tren", "silahhane"] else "work")
			elif role == "talk" and not _listener(p).is_empty():
				_say(p, "talk")
			elif role == "sit":
				_say(p, "hurt" if p["hurt"] else ("sit" if rng.randf() < 0.5 or _listener(p).is_empty() else "talk"))


## Yanında (2 m) durup kendisini dinleyebilecek biri.
func _listener(p: Dictionary, r := 84.0) -> Dictionary:
	for o in people:
		if o != p and o["mode"] == "work" and (o["pos"] as Vector2).distance_to(p["pos"]) < r:
			return o
	return {}


func _bubbles() -> int:
	var n := 0
	for p in people:
		if p["bubble"] != null and is_instance_valid(p["bubble"]):
			n += 1
	return n


func _drop_bubble(p: Dictionary) -> void:
	if p.get("bubble") != null and is_instance_valid(p["bubble"]):
		(p["bubble"] as Control).queue_free()
	p["bubble"] = null


func _follow_bubble(p: Dictionary) -> void:
	if p["bubble"] != null and is_instance_valid(p["bubble"]):
		var b: Control = p["bubble"]
		var at: Vector2 = iso.screen(p["pos"], p["z"])
		b.position = at + Vector2(-b.size.x / 2.0, -96)
		# yazı ekranın kenarında kesilmez; konuşan görünmüyorsa yazısı da görünmez
		var vr: Rect2 = b.get_canvas_transform().affine_inverse() * b.get_viewport_rect()
		b.visible = vr.has_point(at + Vector2(0, -40))
		if vr.size.x > b.size.x + 16.0:
			b.position.x = clampf(b.position.x, vr.position.x + 8.0, vr.end.x - b.size.x - 8.0)


func _say(p: Dictionary, kind: String) -> void:
	var pool := _lines(p, kind)
	if pool.is_empty():
		return
	_drop_bubble(p)
	var box := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.045, 0.04, 0.72)      # gecedeki bağırışlarla aynı yazı kutusu
	sb.set_corner_radius_all(5)
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	sb.content_margin_top = 3
	sb.content_margin_bottom = 3
	box.add_theme_stylebox_override("panel", sb)
	var l := Label.new()
	l.text = String(pool[rng.randi() % pool.size()])
	l.add_theme_font_size_override("font_size", 13)
	l.add_theme_color_override("font_color", Color(0.93, 0.89, 0.81))
	hush_until = Time.get_ticks_msec() + int(rng.randf_range(11.0, 20.0) * 1000.0)
	box.add_child(l)
	box.z_index = 3940
	box.z_as_relative = false
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_layer.add_child(box)
	box.reset_size()
	p["bubble"] = box
	_follow_bubble(p)
	box.modulate.a = 0.0
	var tw := box.create_tween()
	tw.tween_property(box, "modulate:a", 1.0, 0.25)
	tw.tween_interval(2.8)
	tw.tween_property(box, "modulate:a", 0.0, 0.4)
	tw.tween_callback(box.queue_free)


# ------------------------------------------------------------------ dokunma
func pick(wp: Vector2) -> String:
	var best := ""
	var by := -INF
	for id in hulls:
		var h: Dictionary = hulls[id]
		if h["y"] > by and (Geometry2D.is_point_in_polygon(wp, h["hull"]) or (labels[id] as Control).get_rect().grow(6.0).has_point(wp)):
			by = h["y"]
			best = id
	return best


func on_input(ev: InputEvent) -> void:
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
	var a := 0.3 + 0.12 * sin(t * 4.0)
	sel.draw_colored_polygon(h, Color(1.0, 0.8, 0.4, 0.045))
	sel.draw_polyline(h, Color(1.0, 0.8, 0.4, a), 1.5, true)
	sel.draw_line(h[h.size() - 1], h[0], Color(1.0, 0.8, 0.4, a), 1.5, true)


# ------------------------------------------------------------------ final: son tren kalkıyor
## Durağan üs (trensiz) üstünde ayrı render edilmiş tren katmanı ray boyunca kayar. Ekip trene yürüyüp biner,
## düdük çalar, tren ağır ağır hızlanıp ekrandan çıkar. Bitince done çağrılır.
const TRAVEL := 44.0
var depart_spr: Sprite2D


func _end_departure() -> void:
	if depart_spr:
		depart_spr.queue_free()
		depart_spr = null
		step = -1            # derinlik ve engeller adım görüntüsüyle yeniden kurulsun


func play_departure(done: Callable) -> void:
	active = false
	_clear_people()
	for id in labels:
		(labels[id] as Control).visible = false
	sel.visible = false
	if not L.has("loco") or not ResourceLoader.exists(HOME + "loco.png"):
		done.call()
		return
	var J: Dictionary = L["loco"]
	set_step((L["steps"] as Array).size() - 1)
	# yolcular: yürüme ızgarası tren yerindeyken geçerli, sonra tren ayrı katmana geçer
	boarding = true
	var pm: float = iso.px_per_m
	var doors := [Vector2(-0.2, 7.35), Vector2(0.9, 7.3), Vector2(-7.2, 7.3), Vector2(-9.6, 7.35), Vector2(-8.4, 7.3), Vector2(-12.0, 7.35)]
	var from := ["ates", "kogus", "atolye", "silahhane", "su", "gezi"]
	var bodies := ["hero", "survivor1", "civilian", "survivor3", "survivor2", "survivor1"]
	for i in doors.size():
		_spawn(bodies[i], "halk", false)
		var p: Dictionary = people[people.size() - 1]
		p.erase("fixed")
		p["z"] = 0.0
		var sp := _spots(from[i])
		if sp.size() > 0:
			var q: Dictionary = sp[mini(1, sp.size() - 1)]
			p["pos"] = Vector2(q["p"][0], q["p"][1])
		p["say_cd"] = 999.0
		p["spd"] = rng.randf_range(1.5, 1.75)
		p["board"] = true
		var d: Vector2 = doors[i] * pm
		var c := _nearest_free(d)
		var tgt := astar.get_point_position(c) if c.x >= 0 else d
		if not _go(p, {"p": [tgt.x, tgt.y], "face": [0, -1], "role": "idle", "key": "bin:%d" % i, "place": "bin"}):
			(p["view"] as CanvasItem).visible = false
			p["mode"] = "gone"
		_place(p)
	train_spr.visible = false
	for f in step_fx:
		if is_instance_valid(f.get("node")):
			(f["node"] as Node).queue_free()
	step_fx.clear()
	_set_depth(null, Vector2i.ZERO)
	RenderingServer.global_shader_parameter_set("map_depth", depth_tex)
	var ly: float = float(J["y"]) * pm
	var dxv: Vector2 = iso.screen(Vector2(pm, ly)) - iso.screen(Vector2(0, ly))
	var base: Vector2 = Vector2(iso.sx0, iso.sy0) + Vector2(J["crop"][0], J["crop"][1]) / float(iso.img_scale)
	var spr := _map_sprite(load(HOME + "loco.png"), base, 0)
	# yolcular trenin önünde yürür: tren hattın derinliğinde sıralanır
	spr.z_index = iso.sort_z(Vector2(-4.0 * pm, 6.6 * pm)) - 60
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/loco.gdshader")
	mat.set_shader_parameter("loco_depth", load(HOME + "loco_d.png"))
	mat.set_shader_parameter("ddepth", iso.depth(Vector2(pm, 0)) - iso.depth(Vector2.ZERO))
	spr.material = mat
	depart_spr = spr
	var ch: Vector2 = _loco_pt(J["chimney"])
	var steam := _smoke((ch - base) * float(iso.img_scale), 3000, 2.6 * float(iso.img_scale), Color(0.5, 0.49, 0.47), 0.6, spr)
	steam.amount = 60
	steam.lifetime = 4.2
	steam.local_coords = false
	steam.initial_velocity_min = 34.0 * float(iso.img_scale)
	steam.initial_velocity_max = 52.0 * float(iso.img_scale)
	steam.scale_amount_min = 1.0 * fx.SMOKE_K
	steam.scale_amount_max = 1.9 * fx.SMOKE_K
	var cocks := _smoke((_loco_pt(J["cocks"]) - base) * float(iso.img_scale), 3001, 1.6 * float(iso.img_scale), Color(0.93, 0.92, 0.9), 0.5, spr)
	cocks.direction = Vector2(0.5, 0.35)
	cocks.spread = 38
	cocks.local_coords = false
	cocks.lifetime = 1.7
	cocks.amount = 26
	cocks.initial_velocity_min = 50.0
	cocks.initial_velocity_max = 110.0
	cocks.scale_amount_min = 0.7 * fx.SMOKE_K
	cocks.scale_amount_max = 1.3 * fx.SMOKE_K
	cocks.emitting = false
	game.sfx.weather("train_idle", -12.0)
	var tw := create_tween()
	tw.tween_interval(6.2)
	tw.tween_callback(func():
		game.sfx.play("horn", -4.0)
		cocks.emitting = true)
	tw.tween_interval(1.7)
	tw.tween_callback(func():
		game.sfx.play("train_depart", -2.0)
		boarding = false
		for p in people:
			(p["view"] as CanvasItem).visible = false)
	tw.tween_method(func(x: float):
		spr.position = base + dxv * x
		mat.set_shader_parameter("off", dxv * x)
		mat.set_shader_parameter("moved_m", x)
		if x > 5.0:
			cocks.emitting = false, 0.0, TRAVEL, 14.0).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		steam.emitting = false
		game.sfx.weather(""))
	tw.tween_interval(1.4)
	tw.tween_callback(done)


func _loco_pt(m: Array) -> Vector2:
	var pm: float = iso.px_per_m
	return iso.screen(Vector2(m[0], m[1]) * pm, float(m[2]) * pm)
