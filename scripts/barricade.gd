## Siper hattı: hat boyunca 2.3 m'lik yedi bölüm, tek parça çizilmiş bir duvarın dilimleri. Her bölümün canı, hasar aşaması
## (0 sağlam … 5 yarılmış) ve kademesi (hurda → çelik) var. Orta bölümde içeri açılan bir geçit bulunur: kurtulanlar oradan
## girer; açık geçitten ve yarılmış bölümden zombi de geçer. Önünde isteğe bağlı dikenli tel hattı.
extends Node2D

const SHADER = preload("res://shaders/siper.gdshader")
const SHADOW = preload("res://shaders/siper_shadow.gdshader")
const DIR := "res://assets/barricade/"
const OPEN := 5                                      # yarılmış bölüm: geçilir
const CUTS := [0.84, 0.66, 0.46, 0.24, 0.0]          # aşama sınırları (kalan canın oranı)
const KINDS := {"hurda": ["rubber", "wood", "metal"], "tahta": ["wood"], "kum": ["sand"], "beton": ["concrete", "sand"], "celik": ["metal", "concrete"],
	"travers": ["wood", "concrete"], "vagon": ["metal", "wood"]}
const DUST := {"hurda": Color(0.4, 0.36, 0.3), "tahta": Color(0.5, 0.42, 0.32), "kum": Color(0.66, 0.57, 0.4), "beton": Color(0.62, 0.61, 0.58), "celik": Color(0.45, 0.44, 0.42),
	"travers": Color(0.44, 0.40, 0.35), "vagon": Color(0.47, 0.42, 0.37)}
const BITS := {"hurda": ["plank", "tin", "tyre", "crate", "brick", "chunk2", "brick"], "tahta": ["plank", "log", "plank", "sheet", "brick", "plank"],
	"kum": ["bag", "bag", "bag", "plank"], "beton": ["chunk", "chunk2", "brick", "chunk2", "bag"], "celik": ["plate", "chunk2", "beam", "sheet", "bag"],
	"travers": ["log", "plank", "chunk2", "log", "beam", "chunk2"], "vagon": ["plate", "plank", "beam", "sheet", "bag"]}
const SMALL := {"hurda": ["brick", "chunk2"], "tahta": ["plank"], "kum": [], "beton": ["chunk2", "chunk2", "brick"], "celik": ["chunk2"],
	"travers": ["chunk2", "chunk2", "plank"], "vagon": ["plank", "chunk2"]}
const SANDY := {"kum": 1.0, "beton": 0.35, "celik": 0.4, "hurda": 0.0, "tahta": 0.25, "travers": 0.15, "vagon": 0.4}
const BIT_MAX := 46

var iso
var fx
var data
var atlas: Texture2D
var meta: Dictionary
var x := 0.0             # hat konumu (yerel x, px)
var wire_x := 0.0
var segs: Array = []     # {cy, y0, y1, hp, max, stage, spr, shd, shake, vx, off, leak}
var wires: Array = []    # {cy, hp, max, stage, spr, var}
var tail: Array = []     # hattın güney ucundan harita kenarına uzanan bölümler: zombi oraya varmaz, hasar almaz {i, spr, shd, wire, var}
var tier := -1
var wire_level := 0
var seg_px := 92.0
var gate := 3            # geçidin bölümü
var gate_k := 0.0        # 0 kapalı … 1 açık
var gate_want := 0.0
var gate_half := 25.0
var bits: Array = []
var leaks: Array = []
var _set := {}           # kademe -> {tex, night, shadow}
var _night_mat: ShaderMaterial
var snd := Callable()    # front._snd


func setup(p_iso, p_fx, p_data, line_x: float, y0: float, y1: float, tex: Texture2D, m: Dictionary) -> void:
	iso = p_iso
	fx = p_fx
	data = p_data
	x = line_x
	atlas = tex
	meta = m
	seg_px = float(m["seg_px"])
	gate = int(m.get("gate", 3))
	gate_half = float(m.get("gate_y", 0.62)) * float(iso.px_per_m)
	wire_x = x + 1.7 * iso.px_per_m
	var n := int(round((y1 - y0) / seg_px))
	var start := (y0 + y1) / 2.0 - n * seg_px / 2.0
	var nwv: int = int(m.get("wire_variants", 2))
	var rng := RandomNumberGenerator.new()
	rng.seed = 7741
	var wprev := -1
	for i in n:
		var cy := start + (i + 0.5) * seg_px
		var wv := rng.randi_range(0, nwv - 1)
		while nwv > 1 and wv == wprev:
			wv = rng.randi_range(0, nwv - 1)
		wprev = wv
		var s := {"cy": cy, "y0": cy - seg_px / 2.0, "y1": cy + seg_px / 2.0, "hp": 1.0, "max": 1.0, "stage": 0, "i": i, "shake": 0.0, "off": 0.0, "vx": 0.0, "leak": 0.0, "frame": ""}
		s["spr"] = _make_sprite(Vector2(x, cy), true)
		s["shd"] = _make_shadow(Vector2(x, cy))
		segs.append(s)
		var w := {"cy": cy, "hp": 0.0, "max": 1.0, "stage": 3, "var": wv, "i": i}
		w["spr"] = _make_sprite(Vector2(wire_x, cy), false)
		wires.append(w)
	for i in range(n, n + int(m.get("tail", 0))):
		var cy := start + (i + 0.5) * seg_px
		tail.append({"i": i, "spr": _make_sprite(Vector2(x, cy), true), "shd": _make_shadow(Vector2(x, cy)), "wire": _make_sprite(Vector2(wire_x, cy), false), "var": (i + 1) % nwv})
	# hattın iki ucu blok kenarına kadar kapalı sayılır
	segs[0]["y0"] = -100000.0
	segs[-1]["y1"] = 100000.0


## Duvarın üstünden geçen şeyin (alev huzmesi, namlu alevi) katmanı: y hizasındaki ve komşu parçaların önü.
func over_z(y: float) -> int:
	var z := -4000
	for s in segs:
		if absf(float(s["cy"]) - y) < seg_px * 1.1:
			z = maxi(z, s["spr"].z_index)
	return z + 1


## y hizasındaki duvar parçasının yıkım aşaması (0 sağlam).
func stage_at(y: float) -> int:
	for s in segs:
		if y >= float(s["y0"]) and y < float(s["y1"]):
			return int(s["stage"])
	return 0


func _make_sprite(p: Vector2, wall: bool) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = atlas
	s.region_enabled = true
	s.centered = false
	var sc := 1.0 / float(meta["scale"])
	s.scale = Vector2(sc, sc)
	s.offset = -Vector2(meta["anchor"][0], meta["anchor"][1])
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	s.z_as_relative = false
	var mat := ShaderMaterial.new()
	mat.shader = SHADER
	mat.set_shader_parameter("bias", 85.0)
	mat.set_shader_parameter("night_tex", load(DIR + "barricade_n.png"))
	s.material = mat
	s.position = iso.screen(p, 0.0)
	s.z_index = iso.sort_z(p + Vector2((0.3 if wall else 0.4) * iso.px_per_m, 0), 0.0)
	s.set_meta("base", s.position)
	add_child(s)
	return s


## Duvarın yere düşen gölgesi: ayrı sprite, oyuncuların altında (üstünden geçen zombi gölgenin üstünde yürür).
func _make_shadow(p: Vector2) -> Sprite2D:
	var s := Sprite2D.new()
	s.region_enabled = true
	s.centered = false
	var sc := 2.0 / float(meta["scale"])
	s.scale = Vector2(sc, sc)
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	s.z_as_relative = false
	s.z_index = -4092
	var mat := ShaderMaterial.new()
	mat.shader = SHADOW
	s.material = mat
	s.position = iso.screen(p, 0.0)
	add_child(s)
	return s


func _load_tier(tid: String) -> Dictionary:
	if not _set.has(tid):
		_set.clear()             # yalnız kullanılan kademe bellekte durur
		_set[tid] = {"tex": load(DIR + tid + ".png"), "night": load(DIR + tid + "_n.png"), "shadow": load(DIR + tid + "_s.png"),
			"up": load(DIR + tid + "_k.png")}
	return _set[tid]


func _apply_tier() -> void:
	var t := _load_tier(tid())
	for s in segs + tail:
		var spr: Sprite2D = s["spr"]
		spr.texture = t["tex"]
		(spr.material as ShaderMaterial).set_shader_parameter("night_tex", t["night"])
		(spr.material as ShaderMaterial).set_shader_parameter("up_tex", t["up"])
		(spr.material as ShaderMaterial).set_shader_parameter("has_up", 1.0)
		(s["shd"] as Sprite2D).texture = t["shadow"]
		s["frame"] = ""
	for s in tail:
		_set_frame(s["spr"], meta["tier_frames"][tid()], "0_%d" % s["i"])
		_set_frame(s["shd"], meta["tier_shadows"][tid()], "0_%d" % s["i"], Vector2(meta["anchor"][0], meta["anchor"][1]) * 0.5)


var shown := ""                  # atlası yüklü kademe


func tid() -> String:
	var id: String = data.TIERS[tier]["id"]
	return id if meta["tier_frames"].has(id) else "kum"      # atlası olmayan kademe kum torbasıyla görünür


## Vuruş sesi: malzemenin kendi sesi yoksa ona en yakını (city.gd "snd").
func snd_id() -> String:
	return data.TIERS[tier].get("snd", data.TIERS[tier]["id"])


## Kareyi uygula: sıkıştırılmış atlasta her kare kırpılmıştır, [x, y, w, h, ox, oy] -> kaydırma çapaya eklenir.
func _set_frame(spr: Sprite2D, frames: Dictionary, name: String, anchor := Vector2(meta["anchor"][0], meta["anchor"][1])) -> void:
	var f: Array = frames.get(name, [0, 0, 1, 1, 0, 0])
	spr.region_rect = Rect2(f[0], f[1], f[2], f[3])
	spr.offset = Vector2(f[4], f[5]) - anchor


func set_state(p_tier: int, p_wire: int, hps: Array = [], wire_hps: Array = []) -> void:
	tier = p_tier
	wire_level = p_wire
	if shown != tid():      # kademe ya da şehir değişti
		shown = tid()
		_apply_tier()
	sweep()
	gate_k = 0.0
	gate_want = 0.0
	var mx: float = data.TIERS[tier]["hp"]
	for i in segs.size():
		var s: Dictionary = segs[i]
		s["max"] = mx
		s["hp"] = mx * (hps[i] if i < hps.size() else 1.0)
		s["leak"] = 0.0
		_update_stage(s, false)
	for i in wires.size():
		var w: Dictionary = wires[i]
		w["max"] = 120.0 * wire_level
		w["hp"] = w["max"] * (wire_hps[i] if i < wire_hps.size() else 1.0) if wire_level > 0 else 0.0
		_update_wire(w)
	for s in tail:
		s["wire"].visible = wire_level > 0
		_set_frame(s["wire"], meta["frames"], "wire_0_%d" % s["var"])


## Yerdeki dökülen parçalar toplanır (yeni gece, yeniden kurulum).
func sweep() -> void:
	for b in bits:
		b["spr"].queue_free()
	bits.clear()


func hp_fracs() -> Array:
	var a := []
	for s in segs:
		a.append(clampf(s["hp"] / s["max"], 0.0, 1.0))
	return a


func wire_fracs() -> Array:
	var a := []
	for w in wires:
		a.append(clampf(w["hp"] / maxf(1.0, w["max"]), 0.0, 1.0))
	return a


func total_frac() -> float:
	var t := 0.0
	for s in segs:
		t += clampf(s["hp"] / s["max"], 0.0, 1.0)
	return t / segs.size()


func repair(frac: float) -> void:
	for s in segs:
		s["hp"] = minf(s["max"], s["hp"] + s["max"] * frac)
		var old: int = s["stage"]
		_update_stage(s, false)
		if s["stage"] < old:         # yeni konan malzemenin tozu
			var p: Vector2 = iso.screen(Vector2(x, s["cy"]), 20.0)
			fx.dust(p, s["spr"].z_index + 1, DUST[tid()], 1.4, 1.3)
	for w in wires:
		if wire_level > 0:
			w["hp"] = minf(w["max"], w["hp"] + w["max"] * frac)
			_update_wire(w)


func _stage_for(r: float) -> int:
	for i in CUTS.size():
		if r > CUTS[i]:
			return i
	return OPEN


func _show(s: Dictionary) -> void:
	var st: int = s["stage"]
	var nm := "%d_%d" % [st, s["i"]]
	if s["i"] == gate and st < OPEN:
		var k := int(round(gate_k * float(meta.get("gate_frames", 6))))
		if k > 0:
			nm = "%d_g%d" % [st, k]
	if nm == s["frame"]:
		return
	s["frame"] = nm
	_set_frame(s["spr"], meta["tier_frames"][tid()], nm)
	_set_frame(s["shd"], meta["tier_shadows"][tid()], "%d_%d" % [st, s["i"]], Vector2(meta["anchor"][0], meta["anchor"][1]) * 0.5)


func _update_stage(s: Dictionary, effects: bool, hit_y := INF) -> void:
	var st := _stage_for(s["hp"] / s["max"])
	var old: int = s["stage"]
	if effects and st > old:
		_crumble(s, old, st, s["cy"] if hit_y == INF else hit_y)
	s["stage"] = st
	_show(s)


## Aşama değişimi: üst sıra kopar, parçalar iki yana yuvarlanır, eski duvar toz içinde çöker.
func _crumble(s: Dictionary, old: int, st: int, hit_y: float) -> void:
	var t := tid()
	var spr: Sprite2D = s["spr"]
	var z: int = spr.z_index
	var full := st == OPEN
	# eski görüntü kısa süre çökerek solar: kare değişimi göze atlama gibi gelmez
	var g := Sprite2D.new()
	for k in ["texture", "region_enabled", "region_rect", "centered", "offset", "scale", "texture_filter", "z_as_relative", "z_index", "material", "position"]:
		g.set(k, spr.get(k))
	add_child(g)
	var tw := create_tween().set_parallel(true)
	tw.tween_property(g, "position", g.position + Vector2(-5 if full else -2, 16 if full else 8), 0.34).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(g, "scale", g.scale * Vector2(1.03, 0.86 if full else 0.94), 0.34).set_ease(Tween.EASE_IN)
	tw.tween_property(g, "modulate:a", 0.0, 0.2).set_delay(0.14)
	tw.chain().tween_callback(g.queue_free)
	# parçalar: üstten kopar, çoğu dışarı (zombi tarafına) ve içeri yuvarlanır
	var h: float = float(iso.px_per_m) * lerpf(1.25, 0.6, old / 5.0)
	for i in (9 if full else 5):
		var y := clampf(hit_y + randf_range(-0.55, 0.55) * seg_px, s["cy"] - seg_px * 0.55, s["cy"] + seg_px * 0.55)
		var out := 1.0 if randf() < 0.55 else -1.0
		_bit(BITS[t][randi() % BITS[t].size()], Vector2(x + randf_range(-8, 8), y), h * randf_range(0.7, 1.05), Vector2(out * randf_range(18, 74), randf_range(-26, 26)), randf_range(10, 90))
	for i in 4:
		var q: Vector2 = iso.screen(Vector2(x + randf_range(-14, 14), s["cy"] + randf_range(-0.45, 0.45) * seg_px), h * randf_range(0.2, 0.8))
		fx.debris(q, z, KINDS[t][i % KINDS[t].size()], 1.1)
		fx.dust(q + Vector2(randf_range(-16, 16), 8), z + 2, DUST[t], 1.8 if full else 1.2, 1.9 if full else 1.4)
	fx.dust(iso.screen(Vector2(x + 24, s["cy"]), 4.0), z + 3, DUST[t], 2.2, 2.4 if full else 1.7)
	fx.shake(9.0 if full else 2.5 + st)
	s["shake"] = 0.4
	s["vx"] -= 60.0
	if SANDY[t] > 0.0:
		s["leak"] = maxf(s["leak"], 3.2 * SANDY[t] + 0.8)
		s["leak_y"] = hit_y
	if snd.is_valid():
		snd.call("collapse" if full else "crumble", Vector2(x, s["cy"]), 20.0, -1.0 if full else -5.0, 0.08, 60)


## Kopan parça: havada döner, yere çarpınca seker, yana yatıp kalır.
func _bit(kind: String, p: Vector2, h: float, v: Vector2, vz: float, small := false) -> void:
	var B: Dictionary = meta.get("bits", {})
	if B.is_empty():
		return
	while bits.size() >= BIT_MAX:
		bits[0]["spr"].queue_free()
		bits.pop_front()
	var s := _make_sprite(p, true)
	var sc: float = (0.55 if small else randf_range(0.82, 1.1)) / float(meta["scale"])
	s.scale = Vector2(sc * (-1.0 if randf() < 0.5 else 1.0), sc)
	(s.material as ShaderMaterial).set_shader_parameter("bias", 60.0)
	(s.material as ShaderMaterial).set_shader_parameter("loose", 1.0)
	var b := {"spr": s, "kind": kind, "p": p, "h": h, "v": v, "vz": vz, "a": randf() * 8.0, "w": randf_range(5.0, 13.0) * (1.0 if randf() < 0.5 else -1.0), "rest": false, "t": 0.0, "hop": 0, "small": small, "lie": 8 + randi() % maxi(1, int(B["frames"]) - 8)}
	bits.append(b)
	_place_bit(b)


func _place_bit(b: Dictionary) -> void:
	var s: Sprite2D = b["spr"]
	var A: Array = meta["bits"]["anchor"]
	var k: int = b["lie"] if b["rest"] else int(fposmod(b["a"], 8.0))
	_set_frame(s, meta["frames"], "bit_%s_%d" % [b["kind"], k], Vector2(A[0], A[1]))
	s.position = iso.screen(b["p"], b["h"])
	s.z_index = iso.sort_z(b["p"], 0.0) - (12 if b["rest"] else 0)


func _update_bits(dt: float) -> void:
	var i := 0
	while i < bits.size():
		var b: Dictionary = bits[i]
		b["t"] += dt
		if b["rest"]:
			if b["small"] and b["t"] > 14.0 or b["t"] > 70.0:      # yerdeki parçalar bir süre sonra yıkıntıya karışır
				var s: Sprite2D = b["spr"]
				s.modulate.a -= dt * 0.5
				if s.modulate.a <= 0.02:
					s.queue_free()
					bits.remove_at(i)
					continue
			i += 1
			continue
		b["vz"] -= 390.0 * dt
		b["h"] += b["vz"] * dt
		b["p"] += b["v"] * dt
		b["a"] += b["w"] * dt
		if b["h"] <= 3.0:
			b["h"] = 3.0
			b["hop"] += 1
			if b["vz"] < -70.0 and not b["small"]:
				fx.dust(iso.screen(b["p"], 2.0), b["spr"].z_index + 1, DUST[tid()], 0.4, 0.7)
				if snd.is_valid() and b["hop"] == 1:
					snd.call("bit_" + _bit_snd(b["kind"]), b["p"], 0.0, -12.0, 0.18, 70)
			b["vz"] = -b["vz"] * (0.1 if b["kind"] == "bag" else (0.5 if b["kind"] == "tyre" else 0.26))
			b["v"] *= 0.45
			b["w"] *= 0.5
			if b["vz"] < 26.0:
				b["rest"] = true
				b["h"] = 2.0
				b["t"] = 0.0
		_place_bit(b)
		i += 1


func _bit_snd(k: String) -> String:
	return {"bag": "sand", "plank": "wood", "log": "wood", "crate": "wood", "tyre": "rubber", "sheet": "tin", "tin": "tin", "plate": "metal", "beam": "metal"}.get(k, "stone")


func _update_wire(w: Dictionary) -> void:
	var spr: Sprite2D = w["spr"]
	if wire_level <= 0:
		spr.visible = false
		w["stage"] = 3
		return
	spr.visible = true
	var r: float = w["hp"] / maxf(1.0, w["max"])
	var st := 0 if r > 0.7 else (1 if r > 0.38 else (2 if r > 0.0 else 3))
	w["stage"] = st
	var v: int = w["var"]
	if w["i"] == gate:      # geçidin önünde kenara çekilen kirpi (dikenli at)
		v = int(meta.get("wire_variants", 2)) + (1 if gate_k > 0.35 else 0)
	_set_frame(spr, meta["frames"], "wire_%d_%d" % [st, v])


func seg_at(y: float) -> int:
	for i in segs.size():
		if y >= segs[i]["y0"] and y < segs[i]["y1"]:
			return i
	return 0 if y < 0 else segs.size() - 1


func in_gate(y: float) -> bool:
	return absf(y - segs[gate]["cy"]) < gate_half + 2.0


func gate_y() -> float:
	return segs[gate]["cy"]


func gate_open() -> bool:
	return gate_k > 0.55


func passable(y: float) -> bool:
	var s: Dictionary = segs[seg_at(y)]
	if s["stage"] >= OPEN:
		return absf(y - s["cy"]) < seg_px * 0.40      # yarığın iki yanında hâlâ yığın var: ortasından geçilir
	return gate_k > 0.55 and in_gate(y)


## y'nin hemen yanında (yarım bölümden yakın) gedik ya da açık kapı varsa onun içindeki en yakın y; yoksa INF.
func near_gap(y: float) -> float:
	var g := nearest_gap(y)
	if g == INF or absf(g - y) > seg_px * 0.58:
		return INF
	var h: float = seg_px * 0.39 if segs[seg_at(g)]["stage"] >= OPEN else gate_half
	return clampf(y, g - h, g + h)


func breached(i: int) -> bool:
	return segs[i]["stage"] >= OPEN


func wire_active(y: float) -> bool:
	if wire_level <= 0 or (gate_k > 0.35 and in_gate(y)):
		return false
	return wires[seg_at(y)]["stage"] < 3


## Darbe: isabet yerinden kıymık, toz ya da kum; duvar o yönden iterek sarsılır, can düştükçe adım adım dökülür.
func damage(i: int, amount: float, hit_y: float) -> void:
	var s: Dictionary = segs[i]
	if s["stage"] >= OPEN:
		return
	s["hp"] -= amount
	var t := tid()
	var k: float = clampf(amount / (s["max"] * 0.05), 0.35, 2.4)      # darbenin duvara göre ağırlığı
	hit_y = clampf(hit_y, s["cy"] - seg_px * 0.5, s["cy"] + seg_px * 0.5)
	var hz := randf_range(12, 40)
	var p: Vector2 = iso.screen(Vector2(x + 13, hit_y), hz)
	var z: int = s["spr"].z_index
	var kinds: Array = KINDS[t]
	fx.debris(p, z, kinds[randi() % kinds.size()], 0.45 + 0.35 * k)
	if randf() < 0.45 + 0.2 * k:
		fx.dust(p + Vector2(0, 6), z, DUST[t], 0.6 + 0.3 * k, 0.7 + 0.25 * k)
	if t == "celik" and randf() < 0.4:
		fx.sparks(p, z, 0.4 + 0.3 * k)
	if not SMALL[t].is_empty() and randf() < 0.10 + 0.12 * k:
		_bit(SMALL[t][randi() % SMALL[t].size()], Vector2(x + 12, hit_y), hz + 6.0, Vector2(randf_range(10, 46), randf_range(-24, 24)), randf_range(20, 70), true)
	if SANDY[t] > 0.0 and randf() < 0.3 * SANDY[t] + 0.1 * k * SANDY[t]:      # delinen torbadan ince ince kum akar
		s["leak"] = maxf(s["leak"], randf_range(1.2, 3.0))
		s["leak_y"] = hit_y
	s["shake"] = maxf(s["shake"], minf(0.3, 0.07 + 0.05 * k))
	s["vx"] -= 26.0 * k
	_update_stage(s, true, hit_y)


func damage_wire(i: int, amount: float) -> void:
	var w: Dictionary = wires[i]
	if w["stage"] == 3:
		return
	w["hp"] -= amount
	var old: int = w["stage"]
	_update_wire(w)
	if w["stage"] != old:
		fx.sparks(iso.screen(Vector2(wire_x, w["cy"]), 20.0), w["spr"].z_index, 1.2)


## En yakın geçit (yarılmış bölüm ya da açık kapı); yoksa INF.
func nearest_gap(y: float) -> float:
	var best := INF
	for s in segs:
		if (s["stage"] >= OPEN or (s["i"] == gate and gate_k > 0.55)) and absf(s["cy"] - y) < absf(best - y):
			best = s["cy"]
	return best


func any_gap() -> bool:
	for s in segs:
		if s["stage"] >= OPEN:
			return true
	return false


## Kapıyı aç/kapat. Yarılmış bölümde kapı kalmamıştır.
func set_gate(open_: bool) -> void:
	var w := 1.0 if open_ and segs[gate]["stage"] < OPEN else 0.0
	if w != gate_want:
		gate_want = w
		if snd.is_valid():
			snd.call("gate", Vector2(x, gate_y()), 20.0, -4.0, 0.04, 200)


func _process(delta: float) -> void:
	if gate_k != gate_want:
		var was := gate_k
		gate_k = move_toward(gate_k, gate_want, delta / 1.15)
		_show(segs[gate])
		if (was > 0.35) != (gate_k > 0.35):
			_update_wire(wires[gate])
		if gate_k == 0.0:
			segs[gate]["shake"] = 0.12
	for s in segs:
		if s["vx"] != 0.0 or s["off"] != 0.0 or s["shake"] > 0.0:
			# yaylanan eğilme: darbeyle geriye yatar, sönümlenerek doğrulur
			s["vx"] += (-s["off"] * 420.0 - s["vx"] * 15.0) * delta
			s["off"] = clampf(s["off"] + s["vx"] * delta, -5.0, 5.0)
			s["shake"] = maxf(0.0, s["shake"] - delta)
			var k: float = s["shake"] * 4.5
			var spr: Sprite2D = s["spr"]
			if absf(s["off"]) < 0.03 and absf(s["vx"]) < 0.6 and s["shake"] <= 0.0:
				s["off"] = 0.0
				s["vx"] = 0.0
			spr.position = spr.get_meta("base") + Vector2(randf_range(-k, k) + s["off"] * 0.5, randf_range(-k, k) * 0.5)
			spr.skew = -s["off"] * 0.006
		if s["leak"] > 0.0:
			s["leak"] -= delta
			if randf() < delta * 26.0:
				fx.sand(iso.screen(Vector2(x + randf_range(10, 15), s["leak_y"] + randf_range(-3, 3)), randf_range(20, 28)), s["spr"].z_index + 1)
	if not bits.is_empty():
		_update_bits(delta)
