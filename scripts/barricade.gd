## Siper hattı: hat boyunca 2.3 m'lik segmentler. Her segmentin canı, hasar aşaması (0 sağlam … 3 yıkık)
## ve kademesi (hurda → çelik) var. Görüntü Blender'da render edilmiş atlas karelerinden seçilir.
## Yıkık segmentten zombi geçer. Önünde isteğe bağlı dikenli tel hattı.
extends Node2D

const SHADER = preload("res://shaders/siper.gdshader")
const NIGHT = preload("res://assets/barricade/barricade_n.png")   # aynı kareler, gece ışığıyla
const KINDS := {"hurda": ["rubber", "wood", "metal"], "tahta": ["wood"], "kum": ["sand"], "beton": ["concrete", "sand"], "celik": ["metal", "concrete"]}
const DUST := {"hurda": Color(0.4, 0.36, 0.3), "tahta": Color(0.5, 0.42, 0.32), "kum": Color(0.66, 0.57, 0.4), "beton": Color(0.62, 0.61, 0.58), "celik": Color(0.45, 0.44, 0.42)}

var iso
var fx
var data
var atlas: Texture2D
var meta: Dictionary
var x := 0.0             # hat konumu (yerel x, px)
var wire_x := 0.0
var segs: Array = []     # {cy, y0, y1, hp, max, stage, spr, var, shake}
var wires: Array = []    # {cy, hp, max, stage, spr}
var tier := 0
var wire_level := 0
var seg_px := 92.0


func setup(p_iso, p_fx, p_data, line_x: float, y0: float, y1: float, tex: Texture2D, m: Dictionary) -> void:
	iso = p_iso
	fx = p_fx
	data = p_data
	x = line_x
	atlas = tex
	meta = m
	seg_px = float(m["seg_px"])
	wire_x = x + 1.7 * iso.px_per_m
	var n := int(round((y1 - y0) / seg_px))
	var start := (y0 + y1) / 2.0 - n * seg_px / 2.0
	# çeşitler: sabit tohumla karışık, komşu segmentler asla aynı çeşidi almaz (tekrar deseni görünmesin)
	var nv: int = int(m.get("variants", 2))
	var nwv: int = int(m.get("wire_variants", 2))
	var rng := RandomNumberGenerator.new()
	rng.seed = 7741
	var prev := -1
	var prev2 := -1
	var wprev := -1
	for i in n:
		var cy := start + (i + 0.5) * seg_px
		var v := rng.randi_range(0, nv - 1)
		while nv > 2 and (v == prev or v == prev2):
			v = rng.randi_range(0, nv - 1)
		prev2 = prev
		prev = v
		var wv := rng.randi_range(0, nwv - 1)
		while nwv > 1 and wv == wprev:
			wv = rng.randi_range(0, nwv - 1)
		wprev = wv
		var s := {"cy": cy, "y0": cy - seg_px / 2.0, "y1": cy + seg_px / 2.0, "hp": 1.0, "max": 1.0, "stage": 0, "var": v, "shake": 0.0}
		s["spr"] = _make_sprite(Vector2(x, cy))
		segs.append(s)
		var w := {"cy": cy, "hp": 0.0, "max": 1.0, "stage": 3, "var": wv}
		w["spr"] = _make_sprite(Vector2(wire_x, cy))
		wires.append(w)
	# hattın iki ucu blok kenarına kadar kapalı sayılır
	segs[0]["y0"] = -100000.0
	segs[-1]["y1"] = 100000.0


func _make_sprite(p: Vector2) -> Sprite2D:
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
	mat.set_shader_parameter("night_tex", NIGHT)
	s.material = mat
	s.position = iso.screen(p, 0.0)
	s.z_index = iso.sort_z(p + Vector2(0.4 * iso.px_per_m, 0), 0.0)
	s.set_meta("base", s.position)
	add_child(s)
	return s


## Kareyi uygula: sıkıştırılmış atlasta her kare kırpılmıştır, [x, y, w, h, ox, oy] -> kaydırma çapaya eklenir.
func _set_frame(spr: Sprite2D, name: String) -> void:
	var f: Array = meta["frames"].get(name, [0, 0, 1, 1])
	spr.region_rect = Rect2(f[0], f[1], f[2], f[3])
	var o := Vector2.ZERO
	if f.size() >= 6:
		o = Vector2(f[4], f[5])
	spr.offset = -Vector2(meta["anchor"][0], meta["anchor"][1]) + o


func _frame(name: String) -> Rect2:
	var f: Array = meta["frames"].get(name, [0, 0, 1, 1])
	return Rect2(f[0], f[1], f[2], f[3])


func set_state(p_tier: int, p_wire: int, hps: Array = [], wire_hps: Array = []) -> void:
	tier = p_tier
	wire_level = p_wire
	var mx: float = data.TIERS[tier]["hp"]
	for i in segs.size():
		var s: Dictionary = segs[i]
		s["max"] = mx
		s["hp"] = mx * (hps[i] if i < hps.size() else 1.0)
		_update_stage(s, false)
	for i in wires.size():
		var w: Dictionary = wires[i]
		w["max"] = 120.0 * wire_level
		w["hp"] = w["max"] * (wire_hps[i] if i < wire_hps.size() else 1.0) if wire_level > 0 else 0.0
		_update_wire(w)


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
		_update_stage(s, false)
	for w in wires:
		if wire_level > 0:
			w["hp"] = minf(w["max"], w["hp"] + w["max"] * frac)
			_update_wire(w)


func _stage_for(r: float) -> int:
	if r > 0.7:
		return 0
	if r > 0.38:
		return 1
	if r > 0.0:
		return 2
	return 3


func _update_stage(s: Dictionary, effects: bool) -> void:
	var st := _stage_for(s["hp"] / s["max"])
	var tid: String = data.TIERS[tier]["id"]
	var spr: Sprite2D = s["spr"]
	_set_frame(spr, "%s_%d_%d" % [tid, st, s["var"]])
	if effects and st != s["stage"]:
		var p: Vector2 = iso.screen(Vector2(x, s["cy"]), 30.0)
		var z: int = spr.z_index
		for k in KINDS[tid]:
			fx.debris(p, z, k, 2.2)
		fx.dust(p + Vector2(0, 10), z, DUST[tid], 2.5, 1.6)
		fx.dust(p + Vector2(-20, 14), z, DUST[tid], 1.5, 1.2)
		fx.shake(4.0 + st * 2.0)
		s["shake"] = 0.35
	s["stage"] = st


func _update_wire(w: Dictionary) -> void:
	var spr: Sprite2D = w["spr"]
	if wire_level <= 0:
		spr.visible = false
		w["stage"] = 3
		return
	spr.visible = true
	var st := _stage_for(w["hp"] / maxf(1.0, w["max"]))
	w["stage"] = st
	_set_frame(spr, "wire_%d_%d" % [st, w["var"]])


func seg_at(y: float) -> int:
	for i in segs.size():
		if y >= segs[i]["y0"] and y < segs[i]["y1"]:
			return i
	return 0 if y < 0 else segs.size() - 1


func passable(y: float) -> bool:
	return segs[seg_at(y)]["stage"] == 3


func wire_active(y: float) -> bool:
	if wire_level <= 0:
		return false
	return wires[seg_at(y)]["stage"] < 3


func damage(i: int, amount: float, hit_y: float) -> void:
	var s: Dictionary = segs[i]
	if s["stage"] == 3:
		return
	s["hp"] -= amount
	var tid: String = data.TIERS[tier]["id"]
	var p: Vector2 = iso.screen(Vector2(x + 10, hit_y), randf_range(12, 40))
	var kinds: Array = KINDS[tid]
	fx.debris(p, s["spr"].z_index, kinds[randi() % kinds.size()], 0.7)
	if randf() < 0.6:
		fx.dust(p + Vector2(0, 8), s["spr"].z_index, DUST[tid], 0.8, 0.9)
	s["shake"] = maxf(s["shake"], 0.12)
	_update_stage(s, true)


func damage_wire(i: int, amount: float) -> void:
	var w: Dictionary = wires[i]
	if w["stage"] == 3:
		return
	w["hp"] -= amount
	var old: int = w["stage"]
	_update_wire(w)
	if w["stage"] != old:
		fx.sparks(iso.screen(Vector2(wire_x, w["cy"]), 20.0), w["spr"].z_index, 1.2)


## En yakın yıkık segmentin (geçidin) ortası; yoksa INF.
func nearest_gap(y: float) -> float:
	var best := INF
	for s in segs:
		if s["stage"] == 3 and absf(s["cy"] - y) < absf(best - y):
			best = s["cy"]
	return best


func any_gap() -> bool:
	for s in segs:
		if s["stage"] == 3:
			return true
	return false


func _process(delta: float) -> void:
	for s in segs:
		if s["shake"] > 0.0:
			s["shake"] = maxf(0.0, s["shake"] - delta)
			var spr: Sprite2D = s["spr"]
			var k: float = s["shake"] * 14.0
			spr.position = spr.get_meta("base") + Vector2(randf_range(-k, k), randf_range(-k, k) * 0.5)
