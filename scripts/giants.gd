## Üç bölge devi: kazancı (sırtındaki ocaktan köz savurur), çengelci (kancasını sipere takıp söker), anonsçu
## (hoparlörlerinin çığlığı yatan ölüleri kaldırır). Çizimleri tools/blender/giants.py'den gelir.
## front.gd çağırır: arrive (sahaya giriş), skill (her kare, yürüyüş hızını döndürür), pose (özel klip), hurt, died, tick.
extends RefCounted

const KIND := ["boss_stoker", "boss_hook", "boss_horn"]
const THROW_T := 2.5        # köz savurma: kapak açılır, kürek dalar, savrulur
const CAST_T := 1.75        # kanca başının üstünde iki tur döner
const SCREAM_T := 2.7
const PULL_T := 5.2         # bu kadar çekerse siperi söker
const OPEN_K := 2.0         # kapak açıkken alınan hasar
const BOILER := 0.2         # kazan: kapak açıkken canının bu kadarını yiyince çatlar
const CHAIN := 0.07         # zincir: gerginken canının bu kadarı koparır
const HORNS := 0.26         # dört hoparlörün toplam dayanımı
const MAX_COALS := 7
const HOOK_L := 49.0        # hook.png: ilk halkadan kancanın ağzına (oyun pikseli)

var f                       # front.gd
var fx
var iso
var rng: RandomNumberGenerator
var coals: Array = []       # yerde yanan közler {p, z, t, node}
var hooks: Array = []       # atılmış kancalar {z, node, ...}
var glows: Array = []       # kazancıların ocak ışığı [dev, sprite, ölümden beri geçen süre]
var rings: Array = []       # çığlığın yerde yayılan halkaları
var ring_n: Node2D
var chain_tex: Texture2D
var hook_tex: Texture2D
var raised := 0             # bu gece çığlıkla kalkan ölü sayısı


func setup(front) -> void:
	f = front
	fx = front.fx
	iso = front.iso
	rng = front.rng
	ring_n = Node2D.new()
	ring_n.z_index = -4085
	ring_n.z_as_relative = false
	ring_n.draw.connect(_draw_rings)
	fx.top_layer.add_child(ring_n)
	chain_tex = load("res://assets/fx/chain.png")
	hook_tex = load("res://assets/fx/hook.png")


static func has(b: String) -> bool:
	return b in KIND


# ------------------------------------------------------------------ giriş
func arrive(z) -> void:
	z.gd = {}
	match z.boss:
		"boss_stoker":
			z.armor = 0.35
			z.weak_max = z.max_hp * BOILER
			z.skill_cd = rng.randf_range(5.0, 7.0)
		"boss_hook":
			z.skill_cd = rng.randf_range(3.0, 5.0)
		"boss_horn":
			z.weak_max = z.max_hp * HORNS
			z.horns = 4
			z.skill_cd = rng.randf_range(6.0, 8.0)
	z.weak = z.weak_max


## Alt gösterge (hud): zayıf noktanın kalanı 0..1, yoksa eksi.
func gauge(z) -> float:
	if z.boss == "boss_hook":
		return clampf(z.charge_hp / (z.max_hp * CHAIN), 0.0, 1.0) if z.charge == "pull" else -1.0
	return z.weak / z.weak_max if z.weak > 0.0 else -1.0


## Gelen hasarın çarpanı.
func scale(z, amount: float) -> float:
	if z.boss == "boss_stoker" and z.open:
		return amount * OPEN_K
	return amount


# ------------------------------------------------------------------ her kare
func skill(z, delta: float, spd: float, gap: float) -> float:
	match z.boss:
		"boss_stoker":
			_stoker_look(z, delta)
			if z.charge == "throw":
				return _throwing(z, delta)
			if z.skill_cd <= 0.0 and (z.state == "walk" or z.state == "siege") and z.act == "" and z.stagger < 0.3 and gap < f.m(15.0) and gap > -f.m(0.3):
				z.charge = "throw"
				z.charge_t = 0.0
				z.gd["shot"] = false
				z.gd["said"] = false
				f._snd("furnace_open", z.pos, z.z, -3.0, 0.05, 10)
		"boss_hook":
			if z.charge == "cast" or z.charge == "pull":
				return _hooking(z, delta)
			if z.skill_cd <= 0.0 and z.state == "walk" and z.act == "" and z.stagger < 0.3 and gap > f.m(2.6) and gap < f.m(11.5):
				var si: int = f.bar.seg_at(clampf(z.pos.y, f.L["block"][2] + f.m(0.4), f.L["block"][3] - f.m(0.4)))
				if not f.bar.breached(si):
					z.charge = "cast"
					z.charge_t = 0.0
					z.gd["seg"] = si
					f._boss_say(z, "KANCAYI SAVURUYOR")
					f._snd("chain_swing", z.pos, z.z, -4.0, 0.05, 10)
		"boss_horn":
			z.view.param("glow", (0.85 + 0.25 * sin(f.t * 23.0) * sin(f.t * 7.0)) * (1.7 if z.charge == "scream" else 1.0) * (1.0 if z.horns > 0 else 0.35))
			if z.charge == "scream":
				return _screaming(z, delta)
			if z.skill_cd <= 0.0 and z.horns > 0 and (z.state == "walk" or z.state == "siege") and z.act == "" and z.stagger < 0.3 and gap < f.m(19.0):
				z.charge = "scream"
				z.charge_t = 0.0
				z.gd["shot"] = false
				z.gd["ring"] = 0
				f._snd("horn_hum", z.pos, z.z, -4.0, 0.03, 10)
	return spd


## Özel klip sürüyorsa gövdeyi o çizer; true dönerse yürüyüş ve saldırı pozu uygulanmaz.
func pose(z) -> bool:
	var v = z.view
	var a: float = f.zed.deg(z)
	match z.charge:
		"throw":
			if v.has("throw"):
				v.pose("throw", clampf(z.charge_t / THROW_T, 0.0, 1.0) * 11.0, a, 0.12)
				return true
		"cast":
			if v.has("cast"):
				v.pose("cast", clampf(z.charge_t / CAST_T, 0.0, 1.0) * 11.0, a, 0.12)
				return true
		"pull":
			if v.has("pull"):
				v.pose("pull", fmod(z.charge_t * 5.2, 8.0), a, 0.14)
				return true
		"scream":
			if v.has("scream"):
				var u: float = z.charge_t / SCREAM_T
				var fr: float = u * 11.0
				if u > 0.36 and u < 0.80:      # haykırış: iki titreme karesi arasında gidip gelir
					fr = 4.0 + absf(fmod(z.charge_t * 11.0, 8.0) - 4.0)
				v.pose("scream", fr, a, 0.1)
				return true
	return false


func _pt(z, nm: String, h: float) -> Vector2:
	var q = z.view.point(nm)
	return q if q != null else iso.screen(z.pos, z.z + f.m(h))


# ------------------------------------------------------------------ kazancı
## Bacadan duman, ocak ağzından titrek ışık; kapak açıkken ışık büyür.
func _stoker_look(z, delta: float) -> void:
	var k: float = 0.82 + 0.18 * sin(f.t * 13.0) * sin(f.t * 5.3)
	var op: float = 1.0 if z.open else 0.0
	z.gd["glow"] = lerpf(float(z.gd.get("glow", 0.0)), op, 1.0 - exp(-7.0 * delta))
	var g: float = z.gd["glow"]
	z.view.param("glow", k * (0.95 + 0.9 * g))
	var d: Vector2 = _pt(z, "fx1", 1.9)
	var foot: Vector2 = iso.screen(z.pos, z.z)
	fx.boom.steady.append(Vector4(d.x + 14.0, foot.y - 14.0, 110.0 + 90.0 * g, -(0.18 + 0.46 * g) * k))
	var gl: Sprite2D = z.gd.get("spr")
	if gl == null:
		gl = Sprite2D.new()
		gl.texture = fx.glow_tex
		gl.material = fx.add_mat
		gl.z_as_relative = false
		fx.top_layer.add_child(gl)
		z.gd["spr"] = gl
		glows.append([z, gl, 0.0])
	gl.position = d
	gl.z_index = z.view.z_index + 2
	gl.scale = Vector2.ONE * (0.8 + 1.3 * g) * (0.92 + 0.08 * k)
	gl.modulate = Color(1.0, 0.42, 0.12, (0.16 + 0.3 * g) * k * (0.0 if z.hid else 1.0))
	z.gd["sm"] = float(z.gd.get("sm", 0.0)) - delta
	if z.gd["sm"] <= 0.0:
		z.gd["sm"] = 0.24 if g < 0.5 else 0.12
		var c: Vector2 = _pt(z, "fx2", 4.4)
		var s := 0.5 if z.weak > 0.0 else 0.8
		fx._particles(c, z.view.z_index + 3, 2, 1.9, fx.smoke_tex, fx._grad([Color(0.075, 0.07, 0.068, 0.0), Color(0.075, 0.07, 0.068, 0.5), Color(0.11, 0.105, 0.10, 0.0)], [0.0, 0.18, 1.0]),
			Vector2(16, 34), Vector2(0.25, -1), 16, Vector2(16, -12), Vector2(0.22, 0.6) * s, false, 5.0)
		if rng.randf() < 0.3 + g * 0.5:
			fx._particles(c, z.view.z_index + 4, 2, 0.9, fx.glow_tex, fx._grad([Color(1, 0.7, 0.3, 1), Color(0.9, 0.22, 0.04, 0)]), Vector2(30, 70), Vector2(0.2, -1), 24, Vector2(10, -20), Vector2(0.02, 0.04), true)
	if z.weak <= 0.0 and rng.randf() < delta * 5.0:      # çatlaktan kaçan buhar
		_steam(d + Vector2(rng.randf_range(-6, 6), rng.randf_range(-26, 2)), z.view.z_index + 3, 0.7)


func _steam(p: Vector2, zi: int, k: float) -> void:
	var c: Color = fx._nightc(Color(0.72, 0.74, 0.76))
	fx._particles(p, zi, 3 + int(5.0 * k), 0.8, fx.smoke_tex, fx._grad([Color(c.r, c.g, c.b, 0.55), Color(c.r, c.g, c.b, 0.0)]), Vector2(40, 110) * k, Vector2(1, -0.5).rotated(rng.randf_range(-0.6, 0.4)), 14, Vector2(0, -30), Vector2(0.14, 0.5) * k, false, 2.0)


func _throwing(z, delta: float) -> float:
	z.charge_t += delta
	var u: float = z.charge_t / THROW_T
	z.open = u > 0.13 and u < 0.93
	z.face = z.face.lerp(Vector2(-1, 0), 1.0 - exp(-6.0 * delta)).normalized()
	if z.open and not z.gd["said"]:
		z.gd["said"] = true
		if z.weak > 0.0:
			f._boss_say(z, "KAPAK AÇIK: OCAĞA VUR")
		f.talk.shout("koz")
	if u > 0.30 and u < 0.36 and rng.randf() < delta * 40.0:
		fx.sparks(_pt(z, "fx1", 1.9), z.view.z_index + 3, 0.6)
	if u >= 0.70 and not z.gd["shot"]:
		z.gd["shot"] = true
		_fling(z)
	if u >= 1.0:
		z.charge = ""
		z.open = false
		z.skill_cd = rng.randf_range(6.5, 9.0) * (0.7 if z.phase >= 1 else 1.0)
	return 0.0


func _fling(z) -> void:
	f._snd("coal_throw", z.pos, z.z, -2.0, 0.08, 10)
	var from: Vector2 = z.pos + Vector2(-f.m(0.9), 0)
	var live: Array = f.defenders.filter(func(d): return d.alive() and not d.is_hero and not d.perch)
	var n: int = 3 + mini(z.phase, 2)
	var z0: float = z.z + f.m(2.7)
	for i in n:
		var to := Vector2(f.bar.x - f.m(rng.randf_range(-0.2, 1.0)), z.pos.y + f.m(rng.randf_range(-3.6, 3.6)))
		if not live.is_empty() and rng.randf() < 0.6:
			to = live[rng.randi() % live.size()].pos + Vector2(rng.randf_range(-0.9, 0.9), rng.randf_range(-1.1, 1.1)) * f.PM
		to.y = clampf(to.y, f.L["block"][2] + f.m(0.3), f.L["block"][3] - f.m(0.3))
		_coal_shell(from, z0, to, 1.0, i * 0.045)
	for i in 6:      # dökülen ufak közler: zararsız
		var to2: Vector2 = z.pos + Vector2(-f.m(rng.randf_range(1.5, 6.0)), f.m(rng.randf_range(-1.6, 1.6)))
		_coal_shell(from, z0, to2, rng.randf_range(0.3, 0.55), rng.randf_range(0.0, 0.1))
	fx.sparks(_pt(z, "fx3", 2.7), z.view.z_index + 4, 1.4)


func _coal_shell(from: Vector2, z0: float, to: Vector2, k: float, wait: float) -> void:
	var spr: Sprite2D = f._shell_sprite("coal")
	spr.scale *= 0.85 * k
	var sh := {"from": from, "z0": z0, "to": to, "t": -wait, "dur": clampf(from.distance_to(to) / f.m(10.5), 0.5, 1.6), "radius": f.m(0.9), "dmg": 0.0, "by": null, "spr": spr, "coal": k}
	sh["tr"] = fx.boom.new_trail(0.5, 1.5 * k + 0.4, Color(0.95, 0.4, 0.1, 0.4), 0.8 * k)
	spr.visible = false
	f.shells.append(sh)


## Köz yere düştü (front._update_shells).
func coal_hit(p: Vector2, k: float) -> void:
	var z0: float = f.height_at(p)
	var sp: Vector2 = iso.screen(p, z0)
	fx.sparks(sp, iso.sort_z(p, z0) + 6, 0.5 + 0.7 * k)
	if k < 0.9:
		return
	f._snd("coal_hit", p, z0, -5.0, 0.12, 40)
	fx.dust(sp, iso.sort_z(p, z0) + 2, Color(0.2, 0.18, 0.17), 0.7, 0.7)
	for d in f.defenders:
		if d.alive() and d.pos.distance_to(p) < f.m(0.75) and absf(d.z - z0) < f.m(1.0):
			f._hurt_def(d, 11.0 * f.data.night_dmg(f.hard_n, 0.3) * f.mercy_k, null)
	if absf(p.x - f.bar.x) < f.m(0.8):
		f.bar.damage(f.bar.seg_at(p.y), 26.0 * f.dmg_k * f.mercy_k, p.y)
	while coals.size() >= MAX_COALS:
		if is_instance_valid(coals[0]["node"]):
			fx.fire_out(coals[0]["node"], 0.6)
		coals.remove_at(0)
	var n: Node2D = fx.fire(sp, iso.sort_z(p, z0) + 8, rng.randf_range(0.5, 0.68), null, {"as": "drum", "at": Vector3(p.x, p.y, z0), "ign": true})
	fx.boom.burn_mark(p, z0, 0.42)
	coals.append({"p": p, "z": z0, "t": rng.randf_range(4.6, 6.0), "node": n, "hurt": 0.5})
	f.crew.scare(p, f.m(0.8))


func _coal_tick(delta: float) -> void:
	for i in range(coals.size() - 1, -1, -1):
		var c: Dictionary = coals[i]
		c["t"] -= delta
		if is_instance_valid(c["node"]):
			fx.flicker(c["node"], f.t)
		if c["t"] <= 0.0:
			if is_instance_valid(c["node"]):
				fx.fire_out(c["node"], 1.3)
			coals.remove_at(i)
			continue
		c["hurt"] -= delta
		if c["hurt"] <= 0.0:
			c["hurt"] = 0.6
			for d in f.defenders:
				if d.alive() and d.pos.distance_to(c["p"]) < f.m(0.8) and absf(d.z - c["z"]) < f.m(0.8):
					f._hurt_def(d, 3.6 * f.data.night_dmg(f.hard_n, 0.3) * f.mercy_k, null)
			if absf(c["p"].x - f.bar.x) < f.m(0.8):
				f.bar.damage(f.bar.seg_at(c["p"].y), 11.0 * f.dmg_k * f.mercy_k, c["p"].y)
			for o in f.zombies:
				if o.alive() and o.kind != "boss" and o.burn <= 0.0 and o.pos.distance_to(c["p"]) < f.m(0.45) + o.r:
					f._ignite(o, 3.0)


# ------------------------------------------------------------------ çengelci
func _hooking(z, delta: float) -> float:
	z.charge_t += delta
	z.face = z.face.lerp(Vector2(-1, 0), 1.0 - exp(-6.0 * delta)).normalized()
	var s: Dictionary = f.bar.segs[z.gd["seg"]]
	if z.charge == "cast":
		if z.charge_t >= CAST_T * 0.80 and not z.gd.has("hook"):
			z.gd["hook"] = _hook_out(z, s)
		if z.charge_t >= CAST_T:
			z.charge = "pull"
			z.charge_t = 0.0
			z.charge_hp = z.max_hp * CHAIN
			z.gd["tick"] = 0.6
		return 0.0
	var h: Dictionary = z.gd["hook"]
	if not h["set"]:      # kanca daha havada
		z.charge_t = 0.0
		return 0.0
	if f.bar.breached(z.gd["seg"]):
		_unhook(z, false)
		return 0.0
	z.gd["tick"] -= delta
	if z.gd["tick"] <= 0.0:
		z.gd["tick"] = 0.62
		h["jerk"] = 1.0
		s["shake"] = maxf(s["shake"], 0.3)
		f.bar.damage(z.gd["seg"], s["max"] * 0.035, s["cy"])
		f._snd("chain_pull", h["at"], 0.0, -5.0, 0.12, 60)
		fx.shake(1.2)
	if z.charge_t >= PULL_T:
		f._boss_say(z, "SİPERİ SÖKTÜ")
		f.bar.damage(z.gd["seg"], maxf(s["max"] * 0.42, z.dmg * 4.0), s["cy"])
		f._snd("impact_" + str(f.data.TIERS[f.bar.tier]["id"]), h["at"], 0.0, 1.0, 0.05, 10)
		f._snd("explosion_small", h["at"], 0.0, -9.0, 0.1, 10)
		fx.shake(8.0)
		fx.dust(iso.screen(h["at"], f.m(0.4)), iso.sort_z(h["at"], 0.0) + 20, Color(0.42, 0.38, 0.33), 2.8, 2.0)
		f.crew.scare(h["at"], f.m(2.0))
		f.talk.shout("sarsinti", h["at"])
		f.game.prefs.buzz(140, 0.9)
		_unhook(z, false)
	return 0.0


func _hook_out(z, s: Dictionary) -> Dictionary:
	var n := Node2D.new()
	n.z_as_relative = false
	n.z_index = 3300
	fx.top_layer.add_child(n)
	var ln := Line2D.new()
	ln.texture = chain_tex
	ln.texture_mode = Line2D.LINE_TEXTURE_TILE
	ln.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	ln.width = 8.0
	ln.default_color = Color(1.5, 1.42, 1.3) * fx._nightc(Color.WHITE).lerp(Color.WHITE, 0.45)
	ln.default_color.a = 1.0
	var dk := Line2D.new()      # baklaların altındaki karanlık: zincir açık ve koyu zeminde aynı ölçüde okunur
	dk.width = 7.0
	dk.default_color = Color(0.02, 0.018, 0.016, 0.5)
	dk.position = Vector2(0, 1.2)
	n.add_child(dk)
	n.add_child(ln)
	var sh := Line2D.new()      # yere düşen gölge
	sh.width = 6.0
	sh.default_color = Color(0, 0, 0, 0.3)
	sh.z_as_relative = false
	sh.z_index = -4080
	n.add_child(sh)
	var hs := Sprite2D.new()
	hs.texture = hook_tex
	hs.scale = Vector2.ONE * 0.5
	hs.offset = Vector2(hook_tex.get_width() * 0.5 - 5.0, 0)      # başlangıç noktası ilk halka, kancanın ağzı HOOK_L ötede
	hs.modulate = fx._nightc(Color(1.0, 0.94, 0.86)).lerp(Color.WHITE, 0.4)
	n.add_child(hs)
	var h := {"z": z, "node": n, "line": ln, "dark": dk, "shade": sh, "spr": hs, "t": 0.0, "set": false, "at": Vector2(f.bar.x + f.m(0.25), clampf(z.pos.y + f.m(rng.randf_range(-0.5, 0.5)), maxf(s["y0"], f.L["block"][2]) + f.m(0.35), minf(s["y1"], f.L["block"][3]) - f.m(0.35))),
		"h": f.m(0.78 + 0.08 * f.bar.tier), "from": _pt(z, "fx1", 3.0), "jerk": 0.0, "free": 0.0, "seg": z.gd["seg"]}
	hooks.append(h)
	f._snd("coal_throw", z.pos, z.z, -4.0, 0.05, 10)
	return h


## Kanca bırakıldı: snapped ise zincir ortadan kopar, uçları yere düşer.
func _unhook(z, snapped: bool) -> void:
	z.charge = ""
	z.skill_cd = rng.randf_range(8.5, 11.5) * (0.75 if z.phase >= 1 else 1.0)
	if z.gd.has("hook"):
		var h: Dictionary = z.gd["hook"]
		h["free"] = 0.001
		h["snap"] = snapped
		h["a"] = _hand(z)
		z.gd.erase("hook")


func _hand(z) -> Vector2:
	return _pt(z, "fx1", 2.4)


func _hook_tick(delta: float) -> void:
	for i in range(hooks.size() - 1, -1, -1):
		var h: Dictionary = hooks[i]
		var z = h["z"]
		h["t"] += delta
		h["jerk"] = maxf(0.0, h["jerk"] - delta * 3.0)
		var tip: Vector2 = iso.screen(h["at"], h["h"])
		var a: Vector2 = h.get("a", Vector2.ZERO) if h["free"] > 0.0 else _hand(z)
		var ln: Line2D = h["line"]
		var spr: Sprite2D = h["spr"]
		if h["free"] <= 0.0 and not z.alive():      # dev öldü: zincir elinden düşer
			h["free"] = 0.001
			h["snap"] = false
			h["a"] = a
		if h["free"] > 0.0:
			h["free"] += delta
			var u: float = h["free"]
			var gy: float = iso.screen(h["at"], 0.0).y
			var q := minf(1.0, u * u * 5.0)
			var pts := PackedVector2Array()
			var cut := 0.55 if h["snap"] else 1.0
			for j in 10:      # sipere takılı parça sarkar
				var v := j / 9.0 * cut
				var p: Vector2 = tip.lerp(a, v)
				pts.append(Vector2(p.x, minf(p.y + 260.0 * u * u * minf(1.0, v * 6.0), lerpf(p.y, gy + 6.0 + sin(v * 40.0) * 3.0, q) if v > 0.12 else p.y + 8.0)))
			ln.points = pts
			h["dark"].points = pts
			h["shade"].visible = false
			h["node"].modulate.a = clampf(1.0 - (u - 2.2) / 1.0, 0.0, 1.0)
			if u > 3.2:
				h["node"].queue_free()
				hooks.remove_at(i)
			continue
		if not h["set"]:
			var u2 := clampf(h["t"] / 0.34, 0.0, 1.0)
			var p2: Vector2 = (h["from"] as Vector2).lerp(tip, u2) + Vector2(0, -sin(u2 * PI) * 34.0)
			var ang: float = (p2 - a).angle() if u2 > 0.12 else (tip - a).angle()
			spr.rotation = ang
			spr.position = p2 - Vector2.from_angle(ang) * HOOK_L
			ln.points = _sag(a, spr.position, 16.0 * sin(u2 * PI) + 4.0, 0.0)
			h["dark"].points = ln.points
			if u2 >= 1.0:
				h["set"] = true
				h["t"] = 0.0
				f._snd("chain_hit", h["at"], 0.0, 0.0, 0.05, 10)
				fx.sparks(tip, 3301, 1.3)
				f.bar.damage(h["seg"], f.bar.segs[h["seg"]]["max"] * 0.05, h["at"].y)
				f._boss_say(z, "KANCA SİPERE TAKILDI: ZİNCİRİ KOPAR")
				f.talk.shout("kanca", h["at"])
			continue
		# gergin: her asılışta titrer, kanca siperin üstünde oynar
		var jk: float = h["jerk"]
		spr.rotation = (tip - a).angle() - 0.08
		spr.position = tip - Vector2.from_angle(spr.rotation) * (HOOK_L - 4.0 + jk * 3.5)
		ln.points = _sag(a, spr.position, 9.0 * (1.0 - jk) + 2.0, jk * 2.6 * sin(h["t"] * 70.0))
		h["dark"].points = ln.points
		h["shade"].points = PackedVector2Array([iso.screen(h["at"] + Vector2(f.m(0.5), 0.0), 0.0), iso.screen(z.pos + Vector2(-f.m(0.5), 0.0), z.z)])


func _sag(a: Vector2, b: Vector2, s: float, wob: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var nrm := (b - a).orthogonal().normalized()
	for j in 11:
		var u := j / 10.0
		pts.append(a.lerp(b, u) + Vector2(0, sin(u * PI) * s) + nrm * sin(u * PI * 3.0) * wob)
	return pts


# ------------------------------------------------------------------ anonsçu
func _screaming(z, delta: float) -> float:
	z.charge_t += delta
	var u: float = z.charge_t / SCREAM_T
	if u > 0.30 and u < 0.82:
		if not z.gd["shot"]:
			z.gd["shot"] = true
			f._snd("horn_scream", z.pos, z.z, 1.0, 0.03, 10)
			f._boss_say(z, "ÇIĞLIK: ÖLÜLER KALKIYOR")
			f.game.prefs.buzz(200, 0.6)
			if _raise_near(z) > 0:
				f.talk.shout("ciglik")
			f.crew.scare(Vector2(f.bar.x - f.m(0.8), z.pos.y), f.m(5.0))
		z.gd["ring"] -= delta
		if z.gd["ring"] <= 0.0:
			z.gd["ring"] = 0.26
			rings.append({"p": z.pos, "z": z.z, "t": 0.0, "k": 0.4 + 0.15 * z.horns})
			fx.shake(1.6)
			for i in 5:
				var q: Vector2 = z.pos + Vector2.from_angle(rng.randf() * TAU) * f.m(rng.randf_range(1.0, 4.5))
				fx.dust(iso.screen(q, f.height_at(q)), iso.sort_z(q, 0.0), Color(0.34, 0.31, 0.27), 0.35, 0.8)
	if u >= 1.0:
		z.charge = ""
		z.skill_cd = rng.randf_range(8.5, 11.0) * (0.75 if z.phase >= 1 else 1.0)
	return 0.0


## Çevrede bütün yatan ölüler: en yakından başlayarak birkaçı doğrulur.
func _raise_near(z) -> int:
	var c: Array = []
	for o in f.zombies:
		if o.state == "dead" and _can_rise(o) and o.pos.distance_to(z.pos) < f.m(13.0):
			c.append(o)
	c.sort_custom(func(a, b): return a.pos.distance_squared_to(z.pos) < b.pos.distance_squared_to(z.pos))
	var n: int = mini(c.size(), 1 + z.horns + z.phase)
	for i in n:
		var o = c[i]
		f.get_tree().create_timer(0.12 + i * rng.randf_range(0.1, 0.22), false).timeout.connect(func():
			if f.running and o.state == "dead" and _can_rise(o):
				raise(o))
	return n


func _can_rise(o) -> bool:
	return o.kind != "boss" and o.act == "still" and o.die_clip != "" and o.die_clip != "die_spin" and not o.shredded and not o.gone and not o.legless and o.burn <= 0.0 and o.cut2.x > 1.5 and o.cut2.y <= 0.0 and o.cut.z > 1.5 and o.cut.w > 1.5 and int(o.rises) < 1 and not o.spec.get("burst", false)


## Yatan ölü geri kalkar: düşüşünü tersinden yaşar, sonra yürür.
func raise(o) -> void:
	raised += 1
	o.rises += 1
	o.state = "walk"
	o.act = "rise"
	o.act_t = 0.0
	o.dead_t = 0.0
	o.vel = Vector2.ZERO
	o.hp = o.max_hp * 0.4
	o.reward = 0
	o.stagger = 0.0
	o.target_def = null
	o.target_seg = -1
	if o.pos.x < f.bar.x - f.m(0.2):
		o.state = "breach"
	f.total_enemies += 1
	fx.dust(iso.screen(o.pos, o.z), o.view.z_index + 1, Color(0.4, 0.36, 0.3), 0.7, 0.8)


func _draw_rings() -> void:
	for r in rings:
		var u: float = r["t"] / 0.95
		var rad: float = f.m(0.8 + 12.0 * (1.0 - pow(1.0 - u, 1.7)))
		var al: float = pow(1.0 - u, 1.6) * float(r["k"])
		var pts: PackedVector2Array = iso.ground_circle(r["p"], rad, r["z"], 56)
		for w in [[30.0, 0.045], [17.0, 0.06], [8.0, 0.08], [3.0, 0.07]]:      # sert çizgi değil, kalkan toz ve titreyen hava
			ring_n.draw_polyline(pts, Color(0.80, 0.75, 0.66, w[1] * al), w[0] * (0.45 + u), true)


# ------------------------------------------------------------------ hasar ve ölüm
func hurt(z, amount: float, dir: Vector2) -> void:
	match z.boss:
		"boss_stoker":
			if z.open and z.weak > 0.0:
				z.weak -= amount
				if rng.randf() < 0.35:
					fx.sparks(_pt(z, "fx1", 1.9), z.view.z_index + 3, 0.7)
				if z.weak <= 0.0:
					z.weak = 0.0
					z.armor = 0.0
					z.charge = ""
					z.open = false
					z.skill_cd = rng.randf_range(8.0, 10.0)
					_reel(z, dir, 2.6)
					f._boss_say(z, "KAZAN ÇATLADI")
					var p: Vector2 = _pt(z, "fx1", 2.0)
					for i in 5:
						_steam(p + Vector2(rng.randf_range(-12, 12), rng.randf_range(-40, 6)), z.view.z_index + 3, 1.3)
					fx.debris(p, z.view.z_index + 2, "metal", 1.4)
					fx.boom.add_light(p, 190.0, 0.9, 0.5)
					f._snd("impact_celik", z.pos, z.z, 0.0, 0.05, 10)
					f._snd("steam", z.pos, z.z, -1.0, 0.05, 10)
		"boss_hook":
			if z.charge == "pull" and z.gd.has("hook"):
				z.charge_hp -= amount
				if z.charge_hp <= 0.0:
					_unhook(z, true)
					z.skill_cd += 2.0
					_reel(z, Vector2(1, 0), 2.6)
					f._boss_say(z, "ZİNCİR KOPTU")
					f.talk.shout("koptu")
					fx.sparks(_hand(z), z.view.z_index + 3, 1.6)
					f._snd("chain_snap", z.pos, z.z, 1.0, 0.05, 10)
					f.stats["chains"] = int(f.stats.get("chains", 0)) + 1
		"boss_horn":
			if z.horns > 0:
				z.weak -= amount * (1.0 if z.charge == "scream" or f.hit_how == "head" else 0.4)
				var left: int = clampi(int(ceil(z.weak / z.weak_max * 4.0)), 0, 4)
				while z.horns > left:
					_horn_off(z, dir)


func _reel(z, dir: Vector2, dur: float) -> void:
	z.stagger = maxf(z.stagger, dur)
	f.zed.jolt(z, dir if dir != Vector2.ZERO else Vector2(1, 0), true)
	fx.dust(iso.screen(z.pos, z.z), z.view.z_index - 1, Color(0.42, 0.37, 0.31), 1.8, 1.5)
	f._snd("roar", z.pos, z.z, -3.0, 0.05, 10)


const HORN_AT := [0.1, 0.36, 0.61, 0.87, 2.0]      # kalan hoparlör sayısına göre kesim (giants.py: 225, 234, 243, 252)


func _horn_off(z, dir: Vector2) -> void:
	z.horns -= 1
	z.view.param("prop_cut", HORN_AT[z.horns])
	var p: Vector2 = _pt(z, "fx3" if z.horns >= 2 else "fx1", 4.0)
	fx.sparks(p, z.view.z_index + 4, 1.7)
	fx.debris(p, z.view.z_index + 3, "metal", 1.6)
	f._snd("horn_break", z.pos, z.z, 0.0, 0.08, 10)
	_drop_horn(p, z, dir)
	if z.horns > 0:
		fx.popup(p + Vector2(0, -18), "HOPARLÖR %d / 4" % (4 - z.horns), Color(0.95, 0.85, 0.5), 14, 26)
		return
	z.weak = 0.0
	if z.charge == "scream":
		z.charge = ""
	z.skill_cd = 999.0
	_reel(z, dir, 2.2)
	f._boss_say(z, "HOPARLÖRLERİ SUSTU")
	f.stats["muted"] = int(f.stats.get("muted", 0)) + 1


## Kopan hoparlör döne döne yere düşer, bir süre orada kalır.
func _drop_horn(p: Vector2, z, dir: Vector2) -> void:
	var s := Sprite2D.new()
	s.texture = load("res://assets/fx/horn.png")
	s.scale = Vector2.ONE * 0.5
	s.modulate = fx._nightc(Color(1.0, 0.97, 0.9)).lerp(Color.WHITE, 0.2)
	s.z_as_relative = false
	s.z_index = z.view.z_index + 2
	s.position = p
	s.rotation = rng.randf() * TAU
	fx.top_layer.add_child(s)
	var gp: Vector2 = z.pos + Vector2(f.m(rng.randf_range(0.3, 1.5)), f.m(rng.randf_range(-1.3, 1.3))) + dir * f.m(0.4)
	var to: Vector2 = iso.screen(gp, f.height_at(gp))
	var tw := s.create_tween()
	tw.tween_method(func(u: float): s.position = p.lerp(to, u) + Vector2(0, -sin(u * PI) * 26.0 - (1.0 - u) * u * 40.0), 0.0, 1.0, 0.62).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	tw.parallel().tween_property(s, "rotation", s.rotation + rng.randf_range(-5.0, 5.0), 0.62)
	tw.tween_callback(func():
		s.z_index = iso.sort_z(gp, 0.0) - 20
		f._snd("chain_hit", gp, 0.0, -6.0, 0.15, 30)
		fx.dust(to, s.z_index + 2, Color(0.4, 0.36, 0.3), 0.6, 0.7))
	tw.tween_interval(14.0)
	tw.tween_property(s, "modulate:a", 0.0, 1.5)
	tw.tween_callback(s.queue_free)


## Dev öldü. Kazancının kazanı yere devrilirken patlar.
func died(z) -> void:
	z.open = false
	if z.boss == "boss_stoker":
		var p0: Vector2 = _pt(z, "fx1", 2.0)
		for i in 4:
			_steam(p0 + Vector2(rng.randf_range(-10, 10), rng.randf_range(-30, 4)), z.view.z_index + 3, 1.2)
		f._snd("steam", z.pos, z.z, 0.0, 0.05, 10)
		f._boss_say(z, "KAZAN PATLIYOR")
		f.get_tree().create_timer(1.15, false).timeout.connect(func():
			if not f.running:
				return
			z.view.param("glow", 0.0)
			z.view.param("char_k", 0.55)
			_boiler(z.pos))
	elif z.boss == "boss_horn":
		z.view.param("glow", 0.12)
		f._snd("horn_break", z.pos, z.z, -2.0, 0.05, 10)
	z.charge = ""


func _boiler(p: Vector2) -> void:
	f._explode(p, f.m(3.0), 170.0, true, true)
	f._snd("steam", p, 0.0, 0.0, 0.05, 10)
	var sp: Vector2 = iso.screen(p, f.m(0.5))
	for i in 5:
		_steam(sp + Vector2(rng.randf_range(-16, 16), rng.randf_range(-16, 6)), iso.sort_z(p, 0.0) + 30, 1.8)
	fx.debris(sp, iso.sort_z(p, 0.0) + 20, "metal", 2.4)
	for d in f.defenders:
		if d.alive() and d.pos.distance_to(p) < f.m(3.0) and absf(d.z) < f.m(1.2):
			f._hurt_def(d, 24.0 * f.mercy_k, null)
	if absf(p.x - f.bar.x) < f.m(3.2):
		f.bar.damage(f.bar.seg_at(p.y), f.bar.segs[f.bar.seg_at(p.y)]["max"] * 0.35, p.y)
		fx.popup(iso.screen(Vector2(f.bar.x, p.y), 0.0) + Vector2(0, -60), "KAZAN SİPERİN DİBİNDE PATLADI", Color(1.0, 0.6, 0.3), 14, 30)


func tick(delta: float) -> void:
	if not coals.is_empty():
		_coal_tick(delta)
	if not hooks.is_empty():
		_hook_tick(delta)
	for i in range(glows.size() - 1, -1, -1):
		var q: Array = glows[i]
		if not q[0].alive():
			q[2] += delta
			if q[2] < 1.1:      # yere devrilirken ocak son kez harlar
				q[1].position = _pt(q[0], "fx1", 1.0)
				q[1].modulate.a = 0.3 + 0.4 * q[2]
				continue
			q[1].queue_free()
			glows.remove_at(i)
	if not rings.is_empty():
		for i in range(rings.size() - 1, -1, -1):
			rings[i]["t"] += delta
			if rings[i]["t"] > 0.95:
				rings.remove_at(i)
		ring_n.queue_redraw()


## Gece bitti ya da yeni gece: sahadaki her şey toplanır.
func clear() -> void:
	for c in coals:
		if is_instance_valid(c["node"]):
			c["node"].queue_free()
	for h in hooks:
		if is_instance_valid(h["node"]):
			h["node"].queue_free()
	for q in glows:
		q[1].queue_free()
	glows.clear()
	coals.clear()
	hooks.clear()
	rings.clear()
	raised = 0
	if ring_n:
		ring_n.queue_redraw()
