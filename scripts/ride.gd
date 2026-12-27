## Yol savaşı: iki şehir arasında giden tren. Dünya trene göredir: tren yerinde durur, arazi, cesetler, kan ve duman sağa kayar.
## Peşinden koşanlar vagonun kuyruğuna tırmanır ya da yandan üstüne atlar; savunma vagonun içindedir. front.gd'nin gece
## döngüsü çalışır, bu sınıf yalnız yolda değişen işleri yapar (yerleşim, akan yer, kovalama, vagona çıkma, vagonun canı).
extends RefCounted

const Bar = preload("res://scripts/ride_bar.gd")
const Maps = preload("res://scripts/front_maps.gd")
const Raiders = preload("res://scripts/raiders.gd")
const DIR := "res://assets/scenes/ride/"
const VIEW := Rect2(-600.0, -316.0, 1320.0, 610.0)
const SPEED := 4.3            # trenin hızı (m/s): yüklü, yaralı bir tren
const FAR := 20.5             # peştekilerin göründüğü uzaklık (m)
const HANG := 1.2             # kuyruğa asılanın ayak yüksekliği (m)
const LANES := [3.0, 2.0, 2.0]      # peştekilerin şeritleri: ray, uzak yan, yakın yan

## Her yol birkaç ayaktır; ayaklar arasında tünele girilir. waves: [saniye, tane, {tür: pay}], raid: [saniye, yağmacı aracı],
## leap: [saniye, tane] kayalıktan vagonun üstüne atlayanlar
const RIDES := {
	"yol1": [
		{"name": "SAHİL", "sub": "Arkadan geliyorlar. Vagona tırmanmalarına izin verme.", "biome": "kiyi", "night": 0.34, "moon": Vector3(0.30, 0.34, 0.42), "tint": Vector3(0.86, 0.93, 1.02), "wx": "clear", "hard": 12,
			"waves": [[0.0, 5, {"runner": 1.0}], [10.0, 9, {"runner": 1.0}], [24.0, 13, {"runner": 0.7, "climber": 0.3}], [41.0, 17, {"runner": 0.75, "climber": 0.25}]],
			"raid": [[16.0, "moto"], [31.0, "moto"], [32.5, "moto"], [47.0, "moto"], [48.0, "moto"]]},
		{"name": "BOĞAZ", "sub": "Raylar vadiye giriyor, tren yavaş. İki yandan atlayabilirler.", "biome": "bogaz", "night": 0.62, "moon": Vector3(0.40, 0.44, 0.56), "tint": Vector3(1.0, 0.84, 0.72), "wx": "rain", "hard": 12, "leap": [[19.0, 2], [36.0, 3], [53.0, 4]],
			"waves": [[0.0, 8, {"runner": 0.8, "climber": 0.2}], [12.0, 13, {"runner": 0.7, "climber": 0.3}], [27.0, 16, {"runner": 0.7, "climber": 0.3}], [44.0, 20, {"runner": 0.7, "climber": 0.3}]],
			"raid": [[8.0, "moto"], [9.5, "moto"], [22.0, "araba"], [38.0, "moto"], [39.0, "moto"], [50.0, "araba"]]},
		{"name": "BOZKIR", "sub": "Son düzlük. Eskişehir'e az kaldı.", "biome": "bozkir", "night": 0.94, "moon": Vector3(0.42, 0.48, 0.64), "tint": Vector3(1, 1, 1), "wx": "clear", "hard": 14,
			"waves": [[0.0, 9, {"runner": 0.7, "climber": 0.3}], [12.0, 14, {"runner": 0.7, "climber": 0.3}], [27.0, 18, {"runner": 0.65, "climber": 0.35}], [44.0, 23, {"runner": 0.7, "climber": 0.3}]],
			"raid": [[6.0, "moto"], [7.5, "moto"], [18.0, "araba"], [31.0, "dresin"], [42.0, "moto"], [44.0, "moto"], [55.0, "araba"]]},
	],
}
## Vagonun canı: siper ustalığı Haydarpaşa'dan taşınır, ayaklar arasında bir kısmı onarılır.
const HULL := 620.0
const MEND := 0.35

var f                         # front.gd
var on := false
var id := ""
var k := 0                    # kaçıncı ayak
var J: Dictionary = {}        # ride.json
var bar_home                  # şehirdeki siper
var bar_ride := Bar.new()
var raid = Raiders.new()
var root: Node2D
var ground: Sprite2D
var train: Sprite2D
var wheel: Sprite2D
var road := 0.0               # kat edilen yol (px)
var tail := 0.0               # vagonun arka ucu
var head := 0.0               # vagonun ön ucu
var w2 := 0.0
var deck := 0.0
var plat := Vector2.ZERO      # platformun arka ucu (x) ve yüksekliği
var roof := Vector3.ZERO      # yük vagonunun çatısı: x0, x1, yükseklik
var creak := 0.0


static func ready(ride: String) -> bool:
	return RIDES.has(ride) and FileAccess.file_exists(DIR + "ride.json")


func setup(front) -> void:
	f = front
	raid.setup(front, self)


func legs() -> Array:
	return RIDES[id]


func leg() -> Dictionary:
	return RIDES[id][k]


# ------------------------------------------------------------------ yerleşim
## front.json'ın yol savaşındaki karşılığı: gece kodu aynı alanları okur.
func layout(ride: String) -> Dictionary:
	J = JSON.parse_string(FileAccess.get_file_as_string(DIR + "ride.json"))
	id = ride
	var px := 40.0
	tail = J["x1"] * px
	head = J["x0"] * px
	w2 = J["w2"] * px
	deck = J["deck"] * px
	plat = Vector2(J["plat"][1], J["plat"][2]) * px
	roof = Vector3(J["roof"][0], J["roof"][1], J["roof"][2]) * px
	var at := func(a: Array) -> Array: return [a[0] * px, a[1] * px, a[2] * px]
	var posts: Array = J["posts"].map(func(a): return {"p": at.call(a), "kind": "terrace", "cover": "high"})
	var nests: Array = J["nests"].map(func(n): return {"kind": n["kind"], "p": at.call(n["p"])})
	var lane := func(y0: float, y1: float) -> Dictionary: return {"a": [FAR * px, y0 * px], "b": [FAR * px, y1 * px], "enter": "walk"}
	return {"iso": J["iso"], "barricade_x": tail, "block": [-280.0, (FAR + 1.5) * px, -290.0, 300.0], "hero": at.call(J["hero"]), "terrace_z": deck, "terrace_x": tail,
		"stair_x": tail + px, "stair_y": [-px, px], "road_x": 1.0e6, "road_y": [0.0, 0.0], "road_dz": 0.0, "quay_x": 1.0e6, "facade_x": head - px, "door": [head + px, 0.0],
		"obstacles": [], "posts": posts, "perch": {"p": at.call(J["perch"])}, "nests": nests, "traps": [], "decks": [],
		"spawns": [lane.call(-0.95, 0.95), lane.call(-3.1, -2.2), lane.call(2.2, 3.1)]}


## Lambaların parıltısı (front.rebuild_fx).
func lamp_fx() -> Array:
	var a: Array = []
	for l in J["lamps"]:
		var spot: bool = l[3] == "spot"
		var red: bool = float(l[4][1]) < 0.3
		a.append({"kind": "lamp" if spot else "bulb", "p": [l[0] * 40.0, l[1] * 40.0, l[2] * 40.0], "s": 1.0 if spot else (0.9 if not red else 0.7), "red": red})
	return a


## Yola çıkılır: perde kapalıyken. Şehrin haritası bellekten çıkar, trenin ve arazinin çizimleri gelir.
func enter(leg_k: int) -> void:
	k = clampi(leg_k, 0, legs().size() - 1)
	road = 0.0
	if not on:
		on = true
		bar_home = f.bar
		bar_home.visible = false
		bar_home.process_mode = Node.PROCESS_MODE_DISABLED
		f.bar = bar_ride
		f.map_spr.visible = false
		for n in f.special.tram.panes:      # caddenin tramvayı
			n.visible = false
		_build()
		raid.enter()
	bar_ride.x = tail
	_biome(leg()["biome"])
	f.fx.roll = Vector2.ZERO
	f.gore.roll = Vector2.ZERO
	f.decal_layer.position = Vector2.ZERO


func leave() -> void:
	if not on:
		return
	on = false
	raid.leave()
	f.bar = bar_home
	bar_home.visible = true
	bar_home.process_mode = Node.PROCESS_MODE_INHERIT
	f.map_spr.visible = true
	root.queue_free()
	root = null
	rail = null
	loco = null
	f.decal_layer.position = Vector2.ZERO
	f.fx.roll = Vector2.ZERO
	f.gore.roll = Vector2.ZERO
	f.fx.wind = Vector2.ZERO
	f.gore.flat_max = INF


func _spr(tex: Texture2D, box: Array, z: int, mat: ShaderMaterial) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	s.centered = false
	s.position = Vector2(box[0], box[1])
	s.scale = Vector2(box[2] / tex.get_width(), box[3] / tex.get_height())
	s.z_index = z
	s.z_as_relative = false
	s.material = mat
	root.add_child(s)
	return s


func _build() -> void:
	root = Node2D.new()
	f.add_child(root)
	f.move_child(root, 0)
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/ride_ground.gdshader")
	var one := PlaceholderTexture2D.new()
	one.size = Vector2(4, 4)
	ground = _spr(one, [-900.0, -318.0, 2000.0, 612.0], -4096, gm)
	var box: Array = J["train"]["box"]
	var sm := ShaderMaterial.new()      # trenin yere düşen gölgesi
	sm.shader = Shader.new()
	sm.shader.code = "shader_type canvas_item;\nglobal uniform float night_amount;\nvoid fragment() { COLOR = vec4(0.0, 0.0, 0.0, texture(TEXTURE, UV).r * mix(0.42, 0.16, night_amount)); }"
	var sb: Array = J["shadow"]
	_spr(load(DIR + "train_s.webp"), [sb[0], sb[1], sb[2] - sb[0], sb[3] - sb[1]], -4096, sm)
	var tm := ShaderMaterial.new()
	tm.shader = load("res://shaders/ride_train.gdshader")
	tm.set_shader_parameter("lamps", load(DIR + "train_l.webp"))
	tm.set_shader_parameter("box", Vector4(box[0], box[1], box[2], box[3]))
	train = _spr(load(DIR + "train.webp"), box, -4095, tm)
	var wb: Array = J["wheel"]["box"]
	var wt: Texture2D = load(DIR + "wheel.webp")
	var fh := wt.get_height() / 6
	wheel = _spr(wt, wb, -4095, tm)
	wheel.region_enabled = true
	wheel.region_rect = Rect2(0, 0, wt.get_width(), fh)
	wheel.scale.y = wb[3] / fh


## Arazinin şeridi ve karakterlerin okuduğu ışık, zemin rengi.
func _biome(b: String) -> void:
	var q: Dictionary = J["biome"].get(b, {})
	if q.is_empty():
		b = J["biome"].keys()[0]
		q = J["biome"][b]
	var g := leg()
	var gm := ground.material as ShaderMaterial
	gm.set_shader_parameter("strip", load(DIR + "g_%s.webp" % b))
	gm.set_shader_parameter("relief", load(DIR + "g_%s_n.webp" % b))
	gm.set_shader_parameter("water", load(DIR + "g_%s_m.webp" % b) if q["water"] else null)
	ground.scale.y = float(q["h"]) / 4.0
	var tm := train.material as ShaderMaterial
	for mt in [gm, tm]:
		mt.set_shader_parameter("moon", g["moon"])
		mt.set_shader_parameter("day_tint", g["tint"])
	# karakter ışığı: lambalar + ay
	var li: Image = Maps._webp(DIR + "light.bin", Image.FORMAT_RGB8)
	var mo: Vector3 = g["moon"]
	var n := Vector2i(li.get_width() / 2, li.get_height() / 2)
	var foot: Image = li.duplicate()
	var lamp := Image.create(li.get_width(), li.get_height(), false, Image.FORMAT_RGBF)      # zeminin okuduğu: kesirli
	var day := Image.create(n.x, n.y, false, Image.FORMAT_RGB8)
	var night := Image.create(n.x, n.y, false, Image.FORMAT_RGB8)
	var rows: Array = q["rows"]
	var iso: Dictionary = J["iso"]
	for y in li.get_height():
		for x in li.get_width():
			var c := li.get_pixel(x, y)
			var r := Vector3(c.r * c.r, c.g * c.g, c.b * c.b) * 1.6
			r = r / (1.0 + maxf(0.0, maxf(r.x, r.y) - 0.45) * 0.75) + mo      # ışıldağın dibinde zombi kireç gibi patlamasın
			lamp.set_pixel(x, y, Color(r.x, r.y, r.z))
			foot.set_pixel(x, y, Color(sqrt(minf(1.0, r.x / 1.6)), sqrt(minf(1.0, r.y / 1.6)), sqrt(minf(1.0, r.z / 1.6))))
			if x % 2 == 0 and y % 2 == 0 and x / 2 < n.x and y / 2 < n.y:
				var v: float = (float(iso["sy0"]) + (y + 0.5) / li.get_height() * float(iso["height"]) + 318.0) / float(q["h"])
				var rc: Array = rows[clampi(int(v * rows.size()), 0, rows.size() - 1)]
				var dc := Vector3(rc[0], rc[1], rc[2])
				day.set_pixel(x / 2, y / 2, Color(dc.x, dc.y, dc.z))
				var nc := dc * r
				night.set_pixel(x / 2, y / 2, Color(nc.x, nc.y, nc.z))
	f.game.tex["ride_light"] = ImageTexture.create_from_image(foot)
	lamp.resize(n.x, n.y, Image.INTERPOLATE_BILINEAR)      # yarıya indirip büyütmek 8 bitin basamaklarını siler
	lamp.resize(n.x * 2, n.y * 2, Image.INTERPOLATE_CUBIC)
	lamp.convert(Image.FORMAT_RGBAH)
	gm.set_shader_parameter("lamp", ImageTexture.create_from_image(lamp))
	day.generate_mipmaps()
	night.generate_mipmaps()
	f.game.tex["ride_day"] = ImageTexture.create_from_image(day)
	f.game.tex["ride_night"] = ImageTexture.create_from_image(night)
	for m in ["depth", "ground"]:
		if not f.game.tex.has("ride_" + m):
			f.game.tex["ride_" + m] = ImageTexture.create_from_image(Maps._webp(DIR + m + ".bin", Image.FORMAT_RG8))


## Bellekten çıkar (şehre varınca).
func drop_tex() -> void:
	for n in ["light", "day", "night", "depth", "ground"]:
		f.game.tex.erase("ride_" + n)


## Gecenin karanlığı: ayağın saatine göre; yol boyunca biraz ilerler.
func night() -> float:
	return clampf(float(leg()["night"]) + 0.0009 * f.t, 0.0, 1.0)


# ------------------------------------------------------------------ ayağın başı
func plan() -> Array:
	var a: Array = []
	var last := ""
	for w in leg()["waves"]:
		var t: float = w[0]
		for i in int(w[1]):
			var r: float = f.rng.randf()
			for kd in w[2]:
				last = kd
				r -= float(w[2][kd])
				if r <= 0.0:
					break
			a.append([last, t])
			t += f.rng.randf_range(0.22, 0.62)
	if Raiders.ready() and OS.get_environment("ST_KIND") == "":
		for r in leg().get("raid", []):
			a.append([r[1], r[0]])
	if OS.get_environment("ST_KIND") == "":
		for l in leg().get("leap", []):
			for i in int(l[1]):
				a.append(["runner", l[0] + 0.55 * i, "ledge"])
	a.sort_custom(func(p, q): return p[1] < q[1])
	return a


## Kayalıkta bekleyen: tren altından geçerken vagonun üstüne atlar.
func ledge(z) -> void:
	z.pos = Vector2(head - f.m(f.rng.randf_range(2.0, 3.2)), -f.m(f.rng.randf_range(3.5, 3.8)))
	z.z = f.m(f.rng.randf_range(2.7, 3.2))
	z.state = "walk"
	z.gd["ledge"] = f.rng.randf_range(0.35, 0.8)      # vagon boyunun neresine
	z.gd["lane"] = -1
	z.gd["y"] = 0.0
	z.view.set_shadow(false)


func _on_ledge(z, dt: float) -> void:
	var q: Dictionary = z.gd
	z.t += dt
	z.view.set_fade(minf(1.0, z.t / 0.35))
	z.pos.x += SPEED * f.PM * dt
	z.face = Vector2(0.25, 1.0).normalized()
	f.zed.idle(z)
	var to := Vector2(lerpf(head, tail, q["ledge"]), f.rng.randf_range(-0.35, 0.2) * w2)
	var hop: float = f.m(0.45)
	var up: float = sqrt(2.0 * f.zed.G * hop)
	var air: float = up / f.zed.G + sqrt(2.0 * maxf(1.0, z.z + hop - deck) / f.zed.G)
	if z.pos.x + SPEED * f.PM * air * 0.6 < to.x:
		return
	q.erase("ledge")
	z.view.set_shadow(true)
	var h: float = z.z
	_leap(z)
	z.z = h
	z.vel = (to - z.pos) / air
	z.vz = up
	z.air_n = air
	z.air_deg = rad_to_deg(z.vel.angle())


## Ekip vagonda yerini aldıktan sonra (front.start_night sonunda).
func begin() -> void:
	var st: Dictionary = f.game.state
	bar_ride.begin(HULL * (1.0 + 0.18 * f.lvl("siper")), float(st.get("wagon", 1.0)))
	f.gore.flat_max = deck * 0.5
	f.fx.wind = Vector2(150.0, 0.0)
	f.fx.night = night()
	f.aim = Vector2(f.m(5.0), 0.0)


## Ayak bitti: vagon tünelde biraz onarılır.
func rest_frac() -> float:
	return minf(1.0, bar_ride.total_frac() + MEND)


# ------------------------------------------------------------------ yer
func aboard(p: Vector2) -> bool:
	return p.x < tail and p.x > head and absf(p.y) < w2


func height(p: Vector2) -> float:
	if absf(p.y) > w2 or p.x > tail:
		return 0.0
	if p.x > head:
		return plat.y if p.x < plat.x else deck
	return roof.z if p.x > roof.x and p.x < roof.y else 0.0


# ------------------------------------------------------------------ her kare
func tick(dt: float) -> void:
	var dx: float = SPEED * f.PM * dt
	road += dx
	var gm := ground.material as ShaderMaterial
	gm.set_shader_parameter("off", road)
	gm.set_shader_parameter("smear", clampf(dx * 0.55, 0.8, 2.6))
	# rayın titreşimi: tren kadrajda sabit durur, altındaki yer oynar
	var j := 0.35 * sin(road * 0.071) + 0.25 * sin(road * 0.0233 + 1.7)
	ground.position.y = -318.0 + j
	# yerde ne varsa geride kalır
	var roll := Vector2(road, 0.0)
	f.decal_layer.position = roll
	f.fx.roll = roll
	f.gore.roll = roll
	var fh: float = wheel.region_rect.size.y
	wheel.region_rect.position.y = fh * (int(road / f.PM / 0.46 / deg_to_rad(6.0)) % 6)
	raid.men_tick(dt)
	for z in f.zombies:
		if z.veh or z.z > f.m(0.35) or aboard(z.pos) or z.act == "air":
			continue
		if z.state == "dead" or z.act in ["stumble", "land"]:      # ayağı yerden kesilen geride kalır
			var s := 1.0 - exp(-(z.dead_t if z.state == "dead" else z.act_t) * 5.0)
			z.pos.x += dx * s
			_carry(z.view, dx * s)
			if z.pos.x > f.m(FAR + 3.0):
				if z.state == "dead":
					z.shredded = true      # görüş dışında: döngü siler
				else:
					z.pos.x = f.m(FAR + 3.0)
	for i in range(f.bodies.size() - 1, -1, -1):
		var b: Dictionary = f.bodies[i]
		if aboard(Vector2(b["x"], b["y"])):
			continue
		_carry(b["v"], dx)
		b["x"] += dx
		if b["x"] > f.m(FAR + 3.0):
			b["v"].queue_free()
			f.bodies.remove_at(i)
	for g in f.gore.gibs:
		if g.on and not g.fly and not aboard(g.p):
			g.p.x += dx
			g.spr.position.x += dx
	for b in f.fx.boom.blasts:      # patlamanın dumanı ve ışığı da yerle birlikte geride kalır
		if b["on"]:
			b["spr"].position.x += dx
	for l in f.fx.boom.lights:
		l["p"].x += dx
	for tr in f.fx.boom.trails:
		tr["pts"] = Transform2D(0.0, Vector2(dx, 0.0)) * (tr["pts"] as PackedVector2Array)
	for n in f.corpse_fires:
		if is_instance_valid(n) and n.position.x > tail:
			n.position.x += dx
	for a in f.fire_areas:
		if not aboard(a["p"]):
			a["p"].x += dx
			for n in a["nodes"]:
				if is_instance_valid(n):
					n.position.x += dx
	_sounds(dt)
	if bar_ride.hp <= 0.0 and f.gameover_t < 0.0 and not f.ending:
		f.gameover_t = 0.0
		f.fx.shake(9.0)
		f.game.sfx.play("collapse", -4.0)
		f.game.hud.toast("VAGON DAYANAMADI", Color(1.0, 0.45, 0.32), 3.0)


func _carry(v, dx: float) -> void:
	v.position.x += dx
	if v.shadow_spr:
		v.shadow_spr.position.x += dx


var loco: AudioStreamPlayer = null
var rail: AudioStreamPlayer = null      # rayın takırtısı ve gövdenin uğultusu


func _sounds(dt: float) -> void:
	bar_ride.hit_t += dt
	var sf = f.game.sfx
	if rail == null and ResourceLoader.exists("res://assets/sfx/rail_run.ogg"):
		rail = AudioStreamPlayer.new()
		rail.stream = sf._loop("rail_run")
		rail.bus = sf.amb.bus
		rail.volume_db = -60.0
		root.add_child(rail)
		loco = AudioStreamPlayer.new()      # ilerideki lokomotifin soluğu
		loco.stream = sf._loop("loco_run")
		loco.bus = rail.bus
		loco.volume_db = -60.0
		root.add_child(loco)
	if rail and rail.is_inside_tree():
		if not rail.playing and not sf.muted:
			rail.play()
			loco.play()
		var want := -60.0 if sf.muted else (-13.0 if f.gameover_t < 0.0 else -26.0)
		loco.volume_db = move_toward(loco.volume_db, want + 3.0, dt * (60.0 if loco.volume_db < -30.0 else 14.0))
		rail.volume_db = move_toward(rail.volume_db, want, dt * (60.0 if rail.volume_db < -30.0 else 14.0))
	creak -= dt
	if creak <= 0.0:
		creak = f.rng.randf_range(3.5, 9.0)
		sf.play("wagon_creak", -25.0, 0.15)


# ------------------------------------------------------------------ peştekiler
## front._update_zombie yönlendirir: ortak işler (ses, yanma, sarsılma) orada bitmiştir.
func zombie(z, spd: float, dt: float) -> void:
	if z.gd.has("ledge"):
		_on_ledge(z, dt)
		f._place(z)
		return
	var up := aboard(z.pos)
	if z.state == "breach" and not up and z.z < f.m(0.3):
		z.state = "walk"      # patlama yere attı: yeniden koşar
	elif z.state == "walk" and up:
		z.state = "breach"
	match z.state:
		"enter", "walk":
			_chase(z, spd, dt)
		"climb":
			_board(z, dt)
		"breach":
			_prowl(z, spd, dt)
		"attack":
			_fight(z, dt)
	f._place(z)


## Kovalama: hedefe göre yaklaşır, ayakları yere göre koşar (trenin hızı + yaklaşma).
func _chase(z, spd: float, dt: float) -> void:
	var q: Dictionary = z.gd
	if not q.has("lane"):
		q["lane"] = 0 if absf(z.pos.y) < f.m(1.2) else int(signf(z.pos.y))
		q["y"] = clampf(z.pos.y, -f.m(0.8), f.m(0.8))
		q["x"] = f.rng.randf_range(tail - f.m(5.2), tail - f.m(0.9))
		q["wait"] = f.rng.randf_range(0.0, 0.8)
	if z.state == "enter":
		z.t += dt
		z.view.set_fade(minf(1.0, z.t / 0.5))
		if z.t > 0.5:
			z.state = "walk"
	var ln: int = q["lane"]
	var grip: bool = ln == 0 and z.view.has("climb") and not z.maimed
	var goal := Vector2(tail + f.m(0.5 if grip else 1.05), q["y"]) if ln == 0 else Vector2(q["x"], ln * (w2 + f.m(1.0)))
	if ln != 0 and z.pos.x > tail + f.m(2.0):      # kuyruğu geçene dek kendi şeridinde
		goal.y = ln * maxf(absf(z.pos.y), w2 + f.m(0.8))
	var d: Vector2 = goal - z.pos
	var want: Vector2 = d * 2.2
	want = want.limit_length(spd * 0.9)
	if z.legless or z.stagger > 0.0:      # vurulan ayağını kaybeder: tren uzaklaşır
		want = Vector2(f.m(SPEED * 0.9 if z.legless else 1.5), 0.0)
	z.vel = z.vel.lerp(want, 1.0 - exp(-dt * 3.2))
	z.pos += z.vel * dt
	f._separate(z)
	_out(z)
	z.z = 0.0
	var run := Vector2(z.vel.x - SPEED * f.PM, z.vel.y * 1.4)
	z.face = run.normalized()
	f.zed.walk(z, run.length() * dt)
	if z.legless:
		if z.pos.x > f.m(FAR + 1.0):
			_lost(z)
		return
	z.pos.x = minf(z.pos.x, f.m(FAR + 2.0))
	if z.stagger <= 0.0 and absf(d.x) < f.m(0.35) and absf(d.y) < f.m(0.45):
		q["wait"] -= dt
		if q["wait"] <= 0.0:
			if grip:
				z.state = "climb"
				z.t = 0.0
				z.vel = Vector2.ZERO
				q["hang"] = f.rng.randf_range(0.8, 2.4)
				q["beat"] = 0.3
				q["at"] = z.pos
				f._snd("climb", z.pos, z.z, -11.0, 0.1, 120)
			else:
				_leap(z)


## Koşanlar trenin içinden geçmez.
func _out(z) -> void:
	var r: float = z.r + 3.0
	if z.pos.x > tail + r or absf(z.pos.y) > w2 + r:
		return
	if z.gd.get("lane", 0) == 0:
		z.pos.x = tail + r
	else:
		z.pos.y = signf(z.pos.y if z.pos.y != 0.0 else 1.0) * (w2 + r)


## Vagonun üstüne atlayış: balistik, güverteye yüzükoyun düşer.
func _leap(z) -> void:
	var ln: int = z.gd["lane"]
	var to := Vector2(tail - f.m(f.rng.randf_range(0.5, 1.1)), float(z.gd["y"]) * 0.7) if ln == 0 else Vector2(z.pos.x - f.m(0.4), ln * f.rng.randf_range(0.0, 0.35) * w2)
	var h := maxf(height(to), deck)
	var up := sqrt(2.0 * f.zed.G * (h + f.m(0.30)))
	var air: float = up / f.zed.G + sqrt(2.0 * f.m(0.30) / f.zed.G)
	z.vel = (to - z.pos) / air
	z.vz = up
	z.act = "air"
	z.act_t = 0.0
	z.hit_t = 0.0
	z.z += 1.0
	z.air_n = air
	z.lie_t = f.rng.randf_range(0.2, 0.55)
	z.dusted = false
	z.leap = true
	z.air_clip = "blast_f"
	z.air_deg = rad_to_deg(z.vel.angle())
	z.state = "breach"
	z.target_def = null
	f._snd("attack", z.pos, z.z, -8.0, 0.1, 120)


## Kuyruğa tırmanış: tampona sıçrar, asılı kalıp sacı döver, sonra kenardan içeri aşar.
func _board(z, dt: float) -> void:
	var q: Dictionary = z.gd
	z.t += dt * (0.35 if z.stagger > 0.0 else 1.0)
	z.face = Vector2(-1, 0)
	var t1 := 0.5
	var t2: float = t1 + q["hang"]
	if z.t < t1:
		var u: float = z.t / t1
		z.z = f.m(HANG) * sin(u * PI * 0.5)
		z.pos = (q["at"] as Vector2).lerp(Vector2(tail + f.m(0.40), (q["at"] as Vector2).y), u)
		f.zed.climb(z, dt * 1.1)
		return
	if z.t < t2:
		z.z = f.m(HANG) + 1.2 * sin(z.t * 7.0)
		f.zed.climb(z, dt * 0.4)
		q["beat"] -= dt
		if q["beat"] <= 0.0:
			q["beat"] = 0.62
			strike(z.dmg, z.pos, z.z + f.m(1.0))
		return
	var over: bool = z.view.has("over")
	var u := clampf((z.t - t2) / (1.7 if over else 0.6), 0.0, 1.0)
	if over:
		var e: float = u + 0.075 * sin(TAU * u)
		z.z = lerpf(f.m(HANG), deck, minf(1.0, u * 3.0))
		z.pos.x = tail + f.m(lerpf(f.OVER_X.x, f.OVER_X.y, e))
		f.zed.vault(z, e)
		if u >= 1.0:
			z.state = "breach"
			z.vel = Vector2.ZERO
			f.zed.from_four(z)
			f._snd("thump", z.pos, z.z, -15.0, 0.2, 80)
		return
	z.z = f.m(HANG) + f.m(0.55) * u
	f.zed.climb(z, dt)
	if u >= 1.0:      # kenardan içeri yuvarlanır
		z.gd["lane"] = 0
		_leap(z)
		z.z = f.m(HANG + 0.55)
		z.vz = f.m(1.1)
		z.vel = Vector2(-f.m(2.6), 0.0)
		z.air_n = 0.5


## Güvertede: en yakın adama yürür.
func _prowl(z, spd: float, dt: float) -> void:
	z.z = move_toward(z.z, height(z.pos), f.m(2.4) * dt)
	var d = f._nearest_defender(z.pos)
	if d == null:
		z.vel = Vector2.ZERO
		f.zed.idle(z)
		return
	var to: Vector2 = d.pos - z.pos
	if to.length() < z.r + f.m(0.55):
		z.state = "attack"
		z.target_def = d
		z.atk_cd = 0.3
		return
	z.vel = z.vel.lerp(to.normalized() * minf(spd * 0.62, f.m(1.5)), minf(1.0, dt * 6.0))
	z.pos += z.vel * dt
	f._separate(z)
	z.pos = z.pos.clamp(Vector2(head + f.m(0.3), -w2 + f.m(0.3)), Vector2(tail - f.m(0.25), w2 - f.m(0.3)))
	if z.vel.length() > 3.0:
		z.face = z.vel.normalized()
	f.zed.walk(z, z.vel.length() * dt)


func _fight(z, dt: float) -> void:
	var d = z.target_def
	if d == null or not d.alive() or z.pos.distance_to(d.pos) > z.r + f.m(0.95):
		z.state = "breach" if aboard(z.pos) else "walk"
		return
	z.face = (d.pos - z.pos).normalized()
	z.atk_cd -= dt
	f.zed.attack(z, 1.0 - clampf(z.atk_cd / z.spec["rate"], 0.0, 1.0), z.strikes)
	if z.atk_cd <= 0.0:
		z.strikes += 1
		z.atk_cd = z.spec["rate"]
		f._hurt_def(d, z.dmg_def, z)


## Vagona darbe: can, kıvılcım, saç sesi.
func strike(dmg: float, p: Vector2, h: float, snd := "impact_celik") -> void:
	bar_ride.damage(0, dmg)
	var sp: Vector2 = f.iso.screen(p, h)
	f.fx.ricochet(sp, Vector2(1, -0.3), f.iso.sort_z(p, h) + 6)
	f._snd(snd, p, h, -10.0, 0.15, 60)


## Koşan geride kaldı: bir daha yetişemez.
func _lost(z) -> void:
	z.state = "dead"
	z.shredded = true
	f.stats["kills"] += 1
	f.stats["scrap"] += int(z.reward)


# ------------------------------------------------------------------ vurulma, düşme
## Havada savrulan ya da yuvarlanan beden (zed._slide): vagonun yan sacından geçmez.
func slide(z, d: Vector2) -> void:
	var was := aboard(z.pos)
	z.pos += d
	z.pos.y = clampf(z.pos.y, -f.m(7.0), f.m(7.2))
	if not was and aboard(z.pos) and z.z < deck * 0.8:
		if z.gd.get("lane", 0) == 0:
			z.pos.x = tail + 2.0
			z.vel.x *= -0.2
		else:
			z.pos.y = signf(z.pos.y) * (w2 + 2.0)
			z.vel.y *= -0.2
	elif was and z.act == "land" and not aboard(z.pos):
		z.act = "air"      # kenardan aşağı kayar
		z.vz = 0.0


## Ölüm anı (front._kill, zed.die'dan önce): vagonda ya da asılıyken vurulan aşağı düşer; güvertede en çok üç ceset kalır.
func fell(z, dir: Vector2) -> void:
	if z.act == "air":
		return
	var up: bool = aboard(z.pos) and z.state != "climb"
	if not up and z.z < f.m(0.3):
		return
	if z.gd.has("ledge"):      # kayalıkta vurulan rayın kıyısına düşer
		z.gd.erase("ledge")
		z.view.set_shadow(true)
		f.zed.throw_z(z, Vector2(0.6, 0.8).normalized(), f.m(1.6), f.m(0.6))
		return
	if up:
		var lying := 0
		for o in f.zombies:
			if o != z and o.state == "dead" and aboard(o.pos):
				lying += 1
		if lying < 3 and f.rng.randf() < 0.55:
			return
	var sy: float = signf(z.pos.y) if absf(z.pos.y) > 6.0 else (1.0 if f.rng.randf() < 0.5 else -1.0)
	var out := Vector2(1.0, sy * f.rng.randf_range(0.1, 0.5)) if not up else (Vector2(1.0, sy * 0.25) if z.pos.x > tail - f.m(1.0) else Vector2(0.25, sy))
	if dir != Vector2.ZERO:
		out += dir * 0.3
	z.state = "walk"
	z.top = false
	f.zed.throw_z(z, out.normalized(), f.m(2.7), f.m(3.1 if up else 1.0))
