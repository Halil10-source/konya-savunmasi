## İşaret fişekleri: kahraman karanlık caddeye elle atar. Fişek yolda seker, kırmızı kırmızı yanar, 40 saniye kadar
## sonra cızırdayıp söner; geriye yerde tüten kararmış sopası kalır. Aynı anda tek fişek yanar.
extends RefCounted

const T_FLY := 0.95
const HOPS := [[30.0, 15.0, 0.34], [15.0, 5.0, 0.2], [7.0, 0.0, 0.2]]      # yol, yükseklik (px), süre

var f                          # front.gd
var rng: RandomNumberGenerator
var list: Array = []
var left := 0
var next := 0.0
var wait := 0.0


func setup(front) -> void:
	f = front
	rng = front.rng


func clear() -> void:
	for q in list:
		if is_instance_valid(q["n"]):
			q["n"].queue_free()
	list.clear()
	left = 0


func begin() -> void:
	clear()
	left = 0 if f.ride.on else (2 if f.night_n < 4 else 3)
	next = rng.randf_range(6.0, 9.0)
	wait = 0.0


func tick(dt: float) -> void:
	for i in range(list.size() - 1, -1, -1):
		_step(list[i], dt)
	if left <= 0 or f.ending or f.night_amt < 0.8 or f.t < 1.0:
		return
	for q in list:
		if q["burn"] > 0.0:
			return
	next -= dt
	if next > 0.0:
		return
	# atış için eli boş bir an kollanır; çok beklerse çatışmanın ortasında da atar
	wait += dt
	var h = f.hero
	if h == null or h.state != "ready" or f.skill_mode != "" or f.reload_t > 0.0 or h.th_t >= 0.0 or not f.throws.is_empty():
		return
	if f.hero_target != null and wait < 14.0:
		return
	var p = _spot()
	if p == null:
		return
	left -= 1
	next = rng.randf_range(16.0, 30.0)
	wait = 0.0
	toss(p)


func _spot() -> Variant:
	for k in 14:
		var p := Vector2(rng.randf_range(f.m(4.4), f.m(9.6)), rng.randf_range(-f.m(3.6), f.m(3.6)))
		if absf(f.height_at(p)) > 2.0:
			continue
		var ok := true
		for o in f.L["obstacles"]:
			if o["kind"] == "circle" and p.distance_to(Vector2(o["c"][0], o["c"][1])) < float(o["r"]) + 46.0:
				ok = false
		for b in f.barrels:
			if b["spr"].visible and p.distance_to(b["p"]) < 60.0:
				ok = false
		for q in list:
			if p.distance_to(q["p"]) < 110.0:
				ok = false
		if ok:
			return p
	return null


func toss(p: Vector2) -> void:
	var dly: float = f.crew.hurl(f.hero, p)
	var q := {"p": f.hero.pos, "to": p, "t": -dly, "st": "wait", "burn": rng.randf_range(34.0, 46.0), "n": null, "spin": rng.randf_range(9.0, 14.0), "hop": 0}
	list.append(q)


func _step(q: Dictionary, dt: float) -> void:
	q["t"] += dt
	match q["st"]:
		"wait":
			if q["t"] < 0.0:
				return
			q["from"] = f.hero.pos + (q["to"] - f.hero.pos).normalized() * f.m(0.3) if f.hero else q["p"]
			q["z0"] = (f.hero.z if f.hero else 80.0) + f.m(1.75)
			q["n"] = f.fx.flare(f.iso.screen(q["from"], q["z0"]), 3980)
			q["st"] = "fly"
			f._snd("flare", q["from"], q["z0"], -9.0, 0.04, 200)
			f.game.sfx.play("throw", -12.0)
		"fly":
			var k: float = clampf(q["t"] / T_FLY, 0.0, 1.0)
			var g: Vector2 = q["from"].lerp(q["to"], k)
			_at(q, g, lerpf(q["z0"], 2.0, k) + sin(k * PI) * f.m(2.4), dt)
			f.fx.flare_power(q["n"], minf(1.0, 0.35 + k))
			if k >= 1.0:
				q["st"] = "hop"
				q["t"] = 0.0
				q["dir"] = (q["to"] - q["from"]).normalized().rotated(rng.randf_range(-0.5, 0.5))
				q["p"] = q["to"]
				f._snd("bit_wood", q["p"], 0.0, -10.0, 0.1, 40)
		"hop":
			var hp: Array = HOPS[q["hop"]]
			var kh: float = clampf(q["t"] / float(hp[2]), 0.0, 1.0)
			q["spin"] = 7.0 - 2.0 * q["hop"]
			_at(q, q["p"] + q["dir"] * float(hp[0]) * kh, 2.0 + sin(kh * PI) * float(hp[1]), dt)
			if q["hop"] == HOPS.size() - 1:      # yere yatar: boylu boyunca, kaldırım açısında durur
				var bd: Node2D = q["n"].get_meta("body")
				if not q.has("lie"):
					q["lie"] = roundf(bd.rotation / PI) * PI + rng.randf_range(-0.35, 0.3)
				bd.rotation = lerpf(bd.rotation, q["lie"], minf(1.0, dt * 14.0) if kh < 1.0 else 1.0)
			f.fx.flare_power(q["n"], 1.0)
			if kh >= 1.0:
				q["p"] += q["dir"] * float(hp[0])
				q["t"] = 0.0
				q["hop"] += 1
				if q["hop"] < HOPS.size():
					f._snd("bit_wood", q["p"], 0.0, -15.0, 0.1, 40)
				else:
					q["st"] = "burn"
					q["dur"] = q["burn"]
					q["n"].position = f.iso.screen(q["p"], f.height_at(q["p"]))
					f.fx.flare_rest(q["n"], f.iso.sort_z(q["p"], 0) + 2, Vector3(q["p"].x, q["p"].y, 0.0))
		"burn":
			q["burn"] -= dt
			var b: float = q["burn"]
			var pw := minf(1.0, 0.55 + q["t"] * 1.6)
			if b < 5.0:      # barutu bitiyor: kısılır, bir iki kez parlayıp söner
				pw = b / 5.0 * 0.75 + (0.35 if fposmod(b * 1.7 + sin(b * 5.0), 1.0) > 0.72 else 0.0)
			if b <= 0.0:
				q["st"] = "out"
				q["burn"] = 0.0
				q["t"] = 0.0
				f.fx.flare_out(q["n"])
			else:
				f.fx.flare_power(q["n"], pw)
				if q["t"] > 3.0 and q["t"] - dt <= 3.0:
					f._snd("flare_hiss", q["p"], 0.0, -20.0, 0.05, 400)


func _at(q: Dictionary, g: Vector2, h: float, dt: float) -> void:
	q["n"].position = f.iso.screen(g, h)
	q["n"].get_meta("body").rotation += q["spin"] * dt
