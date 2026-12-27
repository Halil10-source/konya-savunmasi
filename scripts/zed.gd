## Zombi gövdesi: yürüyüş temposu, tökezleme, isabet sarsılmaları, uzuv kopması, patlamayla savrulma,
## yanma ve ölümler. front.gd'deki zombi mantığı (yol, saldırı, hasar) buradaki işlevleri çağırır.
extends RefCounted

const RAG_T := [0.06, 0.16, 0.28, 0.42, 0.56, 0.72, 0.95, 1.5]
const KNEE_T := [0.1, 0.28, 0.45, 0.63, 0.79, 0.95, 1.2, 1.95]
const LAND_T := [0.05, 0.13, 0.24, 0.42, 1.0]
const G := 440.0
const RISE_T := 1.7
const STUMP := {"al": 0, "ar": 1, "ll": 2, "lr": 3}
## Yürüyüşün adım içindeki hızlanıp yavaşlaması (topallayan, sendeleyen öne atılır gibi yürür).
const SURGE := {"walker": 0.42, "walker2": 0.16, "walker3": 0.3, "walker4": 0.5, "walker5": 0.16, "walker6": 0.3, "walker7": 0.42, "soldier": 0.4,
	"brute": 0.3, "boss": 0.34, "boss_rail": 0.26, "boss_sea": 0.32, "boss_stoker": 0.3, "boss_hook": 0.34, "boss_horn": 0.18, "bloater": 0.28, "charred": 0.35, "fireman": 0.28, "bride": 0.18, "office": 0.35, "coat": 0.3, "runner2": 0.14, "runner4": 0.24,
	"brute2": 0.22, "soldier2": 0.26, "bloater2": 0.34, "climber2": 0.2, "charred2": 0.42}
## Fazla temiz duran giysiler sokağın kirine çekilir, gece kaybolan koyu giysiler hafif açılır.
const GRIME := {"runner3": Vector3(1.4, 1.36, 1.3), "runner5": Vector3(1.22, 1.2, 1.12), "runner4": Vector3(0.84, 0.76, 0.68), "walker7": Vector3(0.82, 0.74, 0.64), "walker2": Vector3(0.92, 0.88, 0.84),
	"fireman": Vector3(0.84, 0.75, 0.66), "bride": Vector3(0.86, 0.8, 0.74)}
## Kopan parçanın giysisi: sayfa -> gibs.json ön eki
const GIB_OF := {"walker": "walker", "walker2": "office", "walker3": "walker3", "walker4": "soldier", "walker5": "walker5", "walker6": "bride", "walker7": "walker7",
	"runner": "runner", "runner2": "runner2", "runner3": "runner3", "runner4": "runner4", "runner5": "runner5", "brute": "brute", "boss": "brute", "boss_rail": "walker7", "boss_sea": "office", "boss_stoker": "walker5", "boss_hook": "brute", "boss_horn": "bride", "bloater": "office", "climber": "walker5", "charred": "charred",
	"brute2": "brute2", "soldier2": "soldier2", "bloater2": "bloater2", "climber2": "climber2", "charred2": "charred",
	"soldier": "soldier", "fireman": "fireman", "office": "office", "bride": "bride", "coat": "coat"}
## Koşucuların temposu bedenine göre: formalı sporcu uzun adımla açılır, sırtı yüklü kurye biraz geride kalır (ortalama aynı).
const PACE := {"runner4": 0.92, "runner5": 1.08}
const HAMMER := ["brute", "boss", "bloater", "soldier"]

var f                       # front.gd
var g                       # gore.gd
var rng: RandomNumberGenerator
var blast_n := 0.0          # son saniyedeki parçalanma sayısı (bütçe)


func setup(front) -> void:
	f = front
	g = front.gore
	rng = front.rng


func tick(dt: float) -> void:
	blast_n = maxf(0.0, blast_n - dt * 3.0)


## Gövde yere çarpınca yanlara yayılan ince toz: birkaç büyük leke yerine çok sayıda küçük, soluk parça.
func thud(v, k: float) -> void:
	var c: Color = f.fx._nightc(Color(0.36, 0.31, 0.265))
	f.fx._particles(v.position, v.z_index + 1, 5 + int(7.0 * k), 0.85, f.fx.soft_tex, f.fx._grad([Color(c.r, c.g, c.b, 0.0), Color(c.r, c.g, c.b, 0.2), Color(c.r, c.g, c.b, 0.0)], [0.0, 0.12, 1.0]),
		Vector2(18, 62) * k, Vector2(0, -0.2), 180, Vector2(0, -9), Vector2(0.14, 0.38) * k, false, 30.0)


## Yeni zombi: ten/giysi tonu, boy ve tempo farkı; sürünen türde kopuk bacaklar.
func begin(z) -> void:
	var v = z.view
	var l := rng.randf_range(0.8, 1.14)
	var w := rng.randf_range(-0.05, 0.05)
	v.param("tone", Vector3(l * (1.0 + w), l, l * (1.0 - w * 1.4)) * GRIME.get(z.sheet, Vector3.ONE))
	if z.kind != "boss":
		v.set_size_k(rng.randf_range(0.93, 1.07))
	v.param("min_light", 0.3)
	v.param("sat", 0.98)
	v.param("char_o", Vector2(rng.randf() * 90.0, rng.randf() * 90.0))
	z.yaw_off = rng.randf_range(-13.0, 13.0)
	z.surge = float(SURGE.get(z.sheet, 0.1)) * rng.randf_range(0.7, 1.25)
	z.hammer = z.kind in HAMMER or rng.randf() < 0.3
	z.gib = String(GIB_OF.get(z.sheet, "walker"))
	Wardrobe.dress(z, rng)
	z.speed *= float(PACE.get(z.sheet, 1.0))
	if z.kind == "crawler":
		z.legless = true
		var r := rng.randf()
		if r < 0.45:
			z.cut.z = rng.randf_range(0.3, 0.6)
		elif r < 0.7:
			z.cut.w = rng.randf_range(0.3, 0.6)
		elif r < 0.9:
			z.cut.z = rng.randf_range(0.25, 0.5)
			z.cut.w = rng.randf_range(0.25, 0.5)
		_push_cut(z)


func _push_cut(z) -> void:
	z.view.param("cut", z.cut)
	z.view.param("cut2", z.cut2)


func deg(z) -> float:
	return rad_to_deg(z.face.angle())


# ------------------------------------------------------------------ hareket
## Adım içi hız çarpanı: ayak kaymasın diye görüntü kat edilen yola bağlı, hız adımın evresine.
func pace(z) -> float:
	if z.surge <= 0.02 or z.legless:
		return 1.0 + (0.55 * sin(z.anim * TAU / 4.0) if z.legless else 0.0)
	return 1.0 + z.surge * sin(z.anim * TAU / 6.0 + 0.6)


func walk(z, moved: float) -> void:
	var v = z.view
	var c := "walk"
	if z.legless:
		c = "crawl"
	elif z.burn > 0.0 and v.has("burn") and z.flail:
		c = "burn"
	var q: Dictionary = v.sh.clips[c]
	z.anim = fmod(z.anim + moved / maxf(1.0, float(q["stride"]) * f.PM * v.size_k) * float(q["n"]), float(q["n"]) * 6.0)
	if z.hit_t > 0.0 and z.hit_clip != "" and not z.legless:
		_hit_pose(z)
	else:
		v.pose(c, z.anim, deg(z), 0.13)
	if z.legless:
		# sürünme izi
		z.trail += moved
		if z.trail > 19.0:
			z.trail = 0.0
			z.trail_n += 1
			var a: float = clampf(1.1 - z.trail_n * 0.012, 0.3, 1.0)
			var sd := Vector2(-z.face.y, z.face.x) * rng.randf_range(-2.5, 2.5)
			g.stain("crawl", z.pos - z.face * rng.randf_range(12.0, 20.0) + sd, z.z, rng.randf_range(54, 74) * z.view.size_k, g.ang_of(z.face) + rng.randf_range(-0.09, 0.09), 0.12, a * rng.randf_range(0.75, 1.0), 0.0, rng.randf_range(0.55, 0.7) if z.cut2.y > 0.0 else rng.randf_range(0.44, 0.58))


func idle(z) -> void:
	if z.legless:
		z.view.pose("crawl", z.anim, deg(z), 0.13)
	elif z.hit_t > 0.0 and z.hit_clip != "":
		_hit_pose(z)
	else:
		z.view.pose("idle", (f.t * 0.32 + z.idle_ph) * 4.0, deg(z), 0.2)


func _hit_pose(z) -> void:
	var k: float = clampf(1.0 - z.hit_t / f.HIT_T, 0.0, 1.0)
	z.view.pose(z.hit_clip, k * 3.0, deg(z), 0.05)


## Siperi pençeleme/yumruklama ya da adama saldırı; ph 0..1, 1 = vuruş anı.
func attack(z, ph: float, strikes: int) -> void:
	var v = z.view
	if z.legless:
		v.pose("crawl", ph * 4.0 + 4.0 * (strikes % 2), deg(z), 0.12)
	elif z.hit_t > 0.0 and z.hit_clip != "" and z.kind != "boss" and ph < 0.6:
		_hit_pose(z)
	elif z.hammer and z.state == "siege":
		v.pose("hammer", (ph + 0.64) * 8.0, deg(z) + z.yaw_off, 0.14)
	else:
		v.pose("claw", ((strikes % 2) * 0.5 + ph * 0.5 + 0.2) * 8.0, deg(z) + z.yaw_off, 0.14)


func climb(z, dt: float) -> void:
	z.anim += dt * 9.0
	z.view.pose("climb" if z.view.has("climb") else "claw", z.anim, 180.0 + z.yaw_off, 0.12)


## Siperi aşma: e 0..1 (front.gd _climb).
func vault(z, e: float) -> void:
	z.view.pose("over", e * 15.0, 180.0, 0.14)


## Leğenin yerden yüksekliği (m), ayakta durana göre fazlası: clips.py z_over'daki yolla aynı.
const LIFT := [0.0, 0.0, 0.1, 0.27, 0.31, 0.2, 0.0]


## Siperin üstündeyken düşer: ağırlığı hangi yandaysa oraya. Ölü de diri de olabilir.
func fall_off(z, sp := 58.0, up := 46.0) -> void:
	var e: float = clampf((f.L["barricade_x"] + f.m(f.OVER_X.x) - z.pos.x) / f.m(f.OVER_X.x - f.OVER_X.y), 0.0, 1.0)
	var i: float = e * 6.0
	var out: bool = e < 0.42
	z.z += f.m(lerpf(LIFT[int(i)], LIFT[mini(int(i) + 1, 6)], i - floorf(i)))
	z.state = "walk"
	throw_z(z, Vector2(1.0 if out else -1.0, rng.randf_range(-0.2, 0.2)).normalized(), sp, up)
	# yan duvara takılmasın: düştüğü yandaki boşluktan başlar
	z.pos.x = maxf(z.pos.x, f.L["barricade_x"] + f.m(0.2)) if out else minf(z.pos.x, f.L["barricade_x"] - f.m(0.1))
	z.state = "walk" if out else "breach"
	z.top = true


## Siperi aşıp ellerinin üstüne düşen: dört ayaktan doğrulur.
func from_four(z) -> void:
	if not z.view.has("stumble"):
		return
	z.act = "stumble"
	z.act_t = 0.62 * (2.5 if z.spec["speed"] < 1.4 else 1.55)
	z.dusted = true
	z.hit_t = 0.0


## Isabet sarsılması: yön ve vücut bölgesine göre.
func jolt(z, dirw: Vector2, head := false) -> void:
	z.hit_t = f.HIT_T
	if head:
		z.hit_clip = "hit_h"
	else:
		var side: float = z.face.cross(dirw) + rng.randf_range(-0.6, 0.6)
		z.hit_clip = "hit_l" if side > 0.0 else "hit_r"


## Mermi yarası: gövdede/kolda kalıcı kanlı delik (en çok iki yer).
func wound(z) -> void:
	z.wnd_i = 1 - z.wnd_i
	var limb := 5.0 if rng.randf() < 0.62 else float(rng.randi_range(1, 4))
	var at := rng.randf_range(0.35, 0.9) if limb == 5.0 else rng.randf_range(0.05, 0.6)
	if z.wnd_i == 0:
		z.wnd.x = limb
		z.wnd.y = at
	else:
		z.wnd.z = limb
		z.wnd.w = at
	z.view.param("wnd", z.wnd)


# ------------------------------------------------------------------ olaylar: tökezleme, savrulma
func stumble(z, from := 0.0) -> void:
	if z.act != "" or z.legless or not z.view.has("stumble") or z.kind == "boss" or z.state == "climb":
		return
	z.act = "stumble"
	z.act_t = from
	z.hit_t = 0.0


## Etkinken true döner: front normal davranışı atlar.
func act_tick(z, dt: float) -> bool:
	if z.act == "":
		return false
	z.act_t += dt
	var v = z.view
	match z.act:
		"stumble":
			var dur := 2.5 if z.spec["speed"] < 1.4 else 1.55
			var k: float = z.act_t / dur
			if k < 0.2:
				_slide(z, z.vel * dt * (1.0 - k * 5.0))
			elif not z.dusted:
				z.dusted = true
				thud(v, 0.6)
				f._snd("thump", z.pos, z.z, -21.0, 0.2, 120)
			v.pose("stumble", k * 12.0 - 0.5, deg(z), 0.12 if z.act_t < 0.3 else 0.2)
			if k >= 1.0:
				z.act = ""
				z.dusted = false
				z.vel = Vector2.ZERO
		"air":
			z.vz -= G * dt
			z.z += z.vz * dt
			_slide(z, z.vel * dt)
			var gz: float = f.height_at(z.pos)
			var pr: float = clampf(z.act_t / z.air_n, 0.0, 1.0)
			v.pose(z.air_clip, pr * 5.0, z.air_deg, 0.07)
			v.param("air", maxf(0.0, z.z - gz))
			if not z.leap and (z.act_t > 0.08 and z.act_t - dt <= 0.08 or rng.randf() < dt * 14.0):
				for j in 2:
					g.drop("drop", z.pos, gz, z.z - gz + 24.0, z.vel * rng.randf_range(0.25, 0.5), z.vz * 0.3, rng.randf_range(1.8, 4.6), 1.0, rng.randf_range(7, 14) if j == 0 else 0.0)
			if z.z <= gz and z.vz < 0.0:
				z.z = gz
				z.top = false
				z.act = "land"
				z.act_t = 0.0
				v.param("air", 0.0)
				thud(v, 0.9)
				f._snd("thump", z.pos, z.z, -14.0, 0.2, 60)
				if z.leap:      # kendi atladı: yarası yok, kan bırakmaz
					z.leap = false
					return true
				g.stain("splat", z.pos, z.z, rng.randf_range(26, 40), INF, 0.12, 0.95)
				if z.vel.length() > 60.0:
					g.stain("drag", z.pos + z.vel.normalized() * 16.0, z.z, clampf(z.vel.length() * 0.55, 44.0, 96.0), g.ang_of(z.vel) + rng.randf_range(-0.07, 0.07), 0.3, 1.0, 0.05, rng.randf_range(0.42, 0.56))
		"land":
			var sp: float = exp(-z.act_t * 7.0)
			if sp > 0.02:
				_slide(z, z.vel * dt * sp)
			v.pose(z.air_clip, 5.0 + _tab(LAND_T, z.act_t) + (1.0 if z.act_t > LAND_T[0] else z.act_t / LAND_T[0]), z.air_deg, 0.05)
			if z.state == "dead":
				v.param("dim", lerpf(1.0, 0.70, clampf(z.act_t / 1.2, 0.0, 1.0)))
				if z.act_t > 1.2:
					z.act = "still"
					_corpse(z)
			elif z.act_t > z.lie_t:
				if z.legless:
					z.act = ""
				else:
					z.act = "stumble"
					z.act_t = 0.36 * (2.5 if z.spec["speed"] < 1.4 else 1.55)
					z.dusted = true
				z.vel = Vector2.ZERO
				z.face = Vector2.from_angle(deg_to_rad(z.air_deg))
				if z.air_clip == "blast_f" and absf(wrapf(z.air_deg - 180.0, -180.0, 180.0)) > 100.0:
					z.face = Vector2(-1, 0)
		"rise":      # anonsçunun çığlığı: düşüşünü tersinden yaşayıp doğrulur
			var kt: float = clampf(z.act_t / RISE_T, 0.0, 1.0)
			var e: float = 1.0 - kt
			v.pose(z.die_clip, (e * e * 0.35 + e * 0.65) * 7.0 + 0.25 * sin(z.act_t * 21.0) * e * kt, lerp_angle(deg_to_rad(z.die_deg), PI, smoothstep(0.55, 1.0, kt)) * 180.0 / PI, 0.12)
			if kt >= 1.0:
				z.act = ""
				z.die_clip = ""
				z.face = Vector2(-1, 0)
				z.voice_cd = f.rng.randf_range(0.0, 0.5)
		"still":
			return true
	f._place(z)
	return true


func _tab(ts: Array, t: float) -> float:
	if t <= ts[0]:
		return 0.0
	for i in range(1, ts.size()):
		if t < ts[i]:
			return i - 1 + (t - ts[i - 1]) / (ts[i] - ts[i - 1])
	return ts.size() - 1.0


func _slide(z, d: Vector2) -> void:
	if f.ride.on:
		f.ride.slide(z, d)
		return
	var from: Vector2 = z.pos
	var x0: float = from.x
	z.pos += d
	var blk: Array = f.L["block"]
	z.pos.y = clampf(z.pos.y, blk[2] + z.r, blk[3] - z.r)
	z.pos.x = minf(z.pos.x, f.L["quay_x"] - f.m(0.2))
	# siperin ve teras duvarının içinden geçmez
	var bx: float = f.L["barricade_x"]
	if z.pos.x < bx + f.m(0.5) and z.pos.x > bx - f.m(0.7) and not f.bar.passable(z.pos.y):
		if x0 >= bx and d.x < 0.0:
			z.pos.x = bx + f.m(0.5)
			z.vel.x *= -0.2
		elif x0 < bx and d.x > 0.0:      # içeri girmiş zombi dışarı savrulurken de duvara çarpar
			z.pos.x = minf(x0, bx - f.m(0.7))
			z.vel.x *= -0.2
	elif (x0 - bx) * (z.pos.x - bx) < 0.0 and not f.bar.passable(z.pos.y):
		z.pos.x = x0
		z.vel.x *= -0.2
	if z.pos.x < f.L["terrace_x"] + z.r and z.z < f.L["terrace_z"] * 0.5:
		z.pos.x = f.L["terrace_x"] + z.r
		z.vel.x = absf(z.vel.x) * 0.2
	f.keep_off(z, from)


## Havaya savur: dirw yer yönü, sp hız (px/s), up düşey hız.
func throw_z(z, dirw: Vector2, sp: float, up: float) -> void:
	if dirw == Vector2.ZERO:
		dirw = Vector2(1, 0)
	if z.state == "climb" and z.top:      # patlama siperin üstünde yakaladı
		fall_off(z, maxf(sp, 58.0), up)
		return
	z.act = "air"
	z.act_t = 0.0
	z.hit_t = 0.0
	z.vel = dirw * sp
	z.vz = up
	z.z += 1.0
	z.air_n = 2.0 * up / G
	z.leap = false
	z.lie_t = rng.randf_range(0.9, 1.7)
	z.dusted = false
	# yalnız sola bakan kareler var: sağa savrulan sırtüstü, sola savrulan yüzükoyun uçar
	var back: bool = dirw.x > 0.0 if absf(dirw.x) > 0.25 else rng.randf() < 0.5
	z.air_clip = "blast_b" if back else "blast_f"
	z.air_deg = rad_to_deg((-dirw if back else dirw).angle())
	if z.state != "dead":
		z.state = "walk" if z.pos.x > f.L["barricade_x"] else "breach"
		z.target_def = null


# ------------------------------------------------------------------ uzuv kopması
func _stump_at(z, nm: String) -> Callable:
	var iso = f.iso
	return func():
		if not is_instance_valid(z.view) or z.shredded:
			return null
		var pt = z.view.point(nm)
		if pt == null:
			return null
		var foot: Vector2 = z.view.position
		var h: float = clampf((foot.y - pt.y) / iso.ce, 1.0, 90.0)
		var gp: Vector2 = iso.ground(Vector2(pt.x, foot.y), z.z)
		var side: Vector2 = gp - z.pos
		var d: Vector2 = (side.normalized() if side.length() > 2.0 else z.face).lerp(z.face, 0.25)
		return [gp, z.z, h, d.normalized()]


## Kopan parçayı fırlatır; parts: gibs.json son ekleri.
func fling(z, part: String, h: float, dirw: Vector2, sp: float, up: float, bleed := 1.0) -> bool:
	return g.gib(z.gib + "_" + part, z.pos, z.z, h, dirw.rotated(rng.randf_range(-0.45, 0.45)) * sp * rng.randf_range(0.6, 1.2), up * rng.randf_range(0.7, 1.25), bleed, z.view.size_k * float(z.spec.get("big", 1.0)), Wardrobe.scrap(z, part))


## Kol (dirsek altından ya da omuza yakın). Kopacak kol kalmadıysa false.
func cut_arm(z, dirw: Vector2, sp := 150.0, up := 150.0) -> bool:
	var side := 0 if rng.randf() < 0.5 else 1
	if z.cut[side] < 1.5:
		side = 1 - side
	if z.cut[side] < 1.5:
		return false
	var fore := rng.randf() < 0.35
	z.cut[side] = 0.5 if fore else 0.24
	_push_cut(z)
	fling(z, "fore" if fore else "arm", 48.0, dirw, sp, up)
	var nm := "al" if side == 0 else "ar"
	g.spray(z.pos, z.z, 48.0, dirw, 9, 170.0, 130.0, 0.7, 9.0, 2)
	g.stump(_stump_at(z, nm), 1.0, 5.5 if z.alive() else 2.6)
	z.maimed = true
	return true


func cut_leg(z, dirw: Vector2, sp := 130.0, up := 130.0) -> bool:
	var side := 2 if rng.randf() < 0.5 else 3
	if z.cut[side] < 1.5:
		side = 5 - side
	if z.cut[side] < 1.5:
		return false
	var low := rng.randf() < 0.45
	z.cut[side] = 0.56 if low else 0.24
	_push_cut(z)
	fling(z, "shin" if low else "leg", 18.0, dirw, sp, up)
	g.spray(z.pos, z.z, 20.0, dirw, 8, 150.0, 90.0, 0.8, 9.0, 1)
	g.stump(_stump_at(z, "ll" if side == 2 else "lr"), 0.9, 4.5 if z.alive() else 2.4)
	return true


func cut_head(z, dirw: Vector2, whole: bool) -> void:
	if z.veh or z.cut2.x < 1.5:
		return
	z.cut2.x = 0.06 if whole else rng.randf_range(0.42, 0.62)
	_push_cut(z)
	if whole:
		fling(z, "head", 62.0, dirw, 120.0, 160.0)
		g.stump(_stump_at(z, "neck"), 1.35, 3.2)
	else:
		g.gib("x_skull", z.pos, z.z, 64.0, dirw.rotated(rng.randf_range(-0.5, 0.5)) * 160.0, 150.0, 0.6)
		g.gib("x_meat3", z.pos, z.z, 64.0, dirw.rotated(rng.randf_range(-0.5, 0.5)) * 190.0, 110.0, 0.6)


## Yürüyen zombi sürünene döner. torn: belden kopar, bağırsaklarını sürükler.
func to_crawl(z, torn := false) -> void:
	z.legless = true
	z.maimed = true
	z.surge = 0.0
	z.trail = 99.0
	if torn:
		z.cut2.y = 0.24
		_push_cut(z)
		g.gib("x_gut1", z.pos, z.z, 24.0, z.face * -30.0, 40.0, 1.0)
		g.stain("splat", z.pos, z.z, 52.0, INF, 0.14)
	z.r = f.m(0.3)
	z.speed = f.m(0.38) * rng.randf_range(0.8, 1.2)
	z.hit_t = 0.0
	z.stagger = 0.5


# ------------------------------------------------------------------ ölüm
## how: "shot", "head", "leg", "burn", "air" (zaten savruluyor)
func die(z, dirw: Vector2, how: String) -> void:
	z.dead_t = 0.0
	z.hit_t = 0.0
	z.flail = false
	var v = z.view
	v.set_flash(Color(0, 0, 0, 0))
	z.gone = false
	if z.act == "air" or z.act == "land" or how == "air":
		z.die_clip = ""
		return
	z.act = "die"
	z.die_ts = RAG_T
	z.die_deg = deg(z)
	if z.legless:
		# sürünürken ölen: olduğu yere yığılır (yüzükoyun son kare)
		z.die_clip = "die_face"
		z.dead_t = 1.3
	else:
		var from_back: bool = dirw != Vector2.ZERO and dirw.dot(z.face) > 0.35
		var r := rng.randf()
		match how:
			"head":
				z.die_clip = "die_head" if r < 0.6 else ("die_knee" if r < 0.8 else "die_back")
			"leg":
				z.die_clip = "die_knee" if r < 0.55 else "die_face"
			"burn":
				z.die_clip = "die_knee" if r < 0.6 else "die_face"
			_:
				if from_back or (z.vel.length() > f.m(1.6) and r < 0.6):
					z.die_clip = "die_face"
				elif r < 0.4:
					z.die_clip = "die_back"
				elif r < 0.62:
					z.die_clip = "die_spin"
				elif r < 0.84:
					z.die_clip = "die_knee"
				else:
					z.die_clip = "die_head"
		if not v.has(z.die_clip):      # yeni devlerin ölümü yalnız üç türlü
			z.die_clip = ["die_face", "die_knee", "die_head"][rng.randi() % 3]
		if z.die_clip == "die_knee":
			z.die_ts = KNEE_T
	z.die_deg += rng.randf_range(-48.0, 48.0)
	if not z.legless:
		_clear_fall(z)
	v.pose(z.die_clip, _tab(z.die_ts, z.dead_t), z.die_deg, 0.1 if not z.legless else 0.2)


## Devrilen beden duvarın, merdiven yanağının içine girmez: önü (ya da ardı) kapalıysa boş yana doğru düşer.
func _clear_fall(z) -> void:
	var h0: float = f.height_at(z.pos)
	if h0 > 4.0 and h0 < float(f.L["terrace_z"]) - 4.0:      # basamakların üstünde: yön aranmaz
		return
	var s: float = 1.0 if z.die_clip in ["die_face", "die_knee"] else -1.0
	for a in [0.0, 28.0, -28.0, 56.0, -56.0, 84.0, -84.0, 120.0, -120.0]:
		var d := Vector2.from_angle(deg_to_rad(z.die_deg + a)) * s
		var ok := true
		for t in [0.5, 1.0, 1.5, 1.9]:
			for w in [-0.28, 0.28]:
				if absf(f.height_at(z.pos + d * f.m(t) + d.orthogonal() * f.m(w)) - h0) > 6.0:
					ok = false
		if ok:
			z.die_deg += a
			return


func dead_tick(z, dt: float) -> void:
	var v = z.view
	if z.shredded:
		return
	if z.act == "die":
		var t0: float = z.dead_t - dt
		v.pose(z.die_clip, _tab(z.die_ts, z.dead_t), z.die_deg, 0.09)
		if z.dead_t < 0.6 and z.vel.length() > 5.0:
			_slide(z, z.vel * dt * exp(-z.dead_t * 6.0))
			z.z = f.height_at(z.pos)
			f._place(z)
			v.z_index -= 30
		var hit: float = z.die_ts[5]
		if t0 < hit and z.dead_t >= hit:
			f._snd("thump", z.pos, z.z, -19.0 if z.spec["mass"] < 2.0 else -9.0, 0.2, 60)
			thud(v, 0.6 if z.spec["mass"] < 2.0 else 1.5)
		v.param("dim", lerpf(1.0, 0.70, clampf(z.dead_t / maxf(0.1, z.die_ts[7]), 0.0, 1.0)))
		if z.dead_t > z.die_ts[7] + 0.05:
			z.act = "still"
			_corpse(z)
	elif z.act != "still":
		act_tick(z, dt)
		v.z_index -= 30
	v.tick(dt)


## Yere yatan cesedin altına göl.
func _corpse(z) -> void:
	if z.z > g.flat_max:
		return
	var p = z.view.point("chest")
	if p == null:
		p = z.view.position
	var big: float = sqrt(float(z.spec["mass"]))
	g.stain_scr("pool", p + Vector2(rng.randf_range(-5, 5), 3.0), rng.randf_range(34, 54) * clampf(big, 0.9, 2.2), INF, rng.randf_range(7.0, 14.0), 1.0)
	if z.cut2.x < 1.5:
		var n = z.view.point("neck")
		if n != null:
			g.stain_scr("pool", n + Vector2(0, 3), rng.randf_range(22, 32), INF, 5.0)


# ------------------------------------------------------------------ patlama kurbanı
## Ana patlama kodu, öldürdüğü ya da ağır yaraladığı her zombi için çağırır. power ~1: 40 mm bomba, ~2: el bombası/mayın.
## Güce ve uzaklığa göre: tümüyle parçalanır, uzuvlarını yitirip savrulur ya da yere serilip kalkar.
func blast(z, center: Vector2, radius: float, power: float) -> void:
	if z.shredded or z.gone:
		return
	var d: Vector2 = z.pos - center
	var q: float = clampf(d.length() / maxf(1.0, radius), 0.0, 1.0)
	var dirw: Vector2 = d.normalized() if d.length() > 1.0 else Vector2.from_angle(rng.randf() * TAU)
	var k: float = power * (1.0 - 0.72 * q) / pow(maxf(0.6, z.spec["mass"]), 0.7)
	var dead: bool = not z.alive()
	if dead and k > 0.72 and z.kind != "boss" and blast_n < 6.0 and g.budget > 7.0:
		_shred(z, dirw, k)
		return
	if z.kind == "boss":
		if not dead:
			jolt(z, dirw, true)
			z.stagger = maxf(z.stagger, 0.4 * k)
		return
	var sp: float = clampf(60.0 + 190.0 * k, 50.0, 270.0) * rng.randf_range(0.8, 1.2)
	var up: float = clampf(70.0 + 170.0 * k, 70.0, 265.0) * rng.randf_range(0.85, 1.15)
	if dead:
		var n := 0
		if k > 0.3 and blast_n < 14.0:
			blast_n += 0.6
			n = rng.randi_range(1, 3)
		for i in n:
			if rng.randf() < 0.5:
				cut_leg(z, dirw, sp * 1.1, up)
			else:
				cut_arm(z, dirw, sp * 1.2, up)
		if k > 0.5 and rng.randf() < 0.25:
			cut_head(z, dirw, true)
		g.spray(z.pos, z.z, 34.0, dirw, 10, 230.0, 150.0, 0.9, 10.0, 3)
		if z.z <= f.height_at(z.pos) + 2.0 and z.act != "air":
			throw_z(z, dirw, sp, up)
		return
	if k > 0.5 and not z.legless and rng.randf() < 0.45:
		var torn: bool = k > 0.75 and rng.randf() < 0.4
		if torn:
			fling(z, "pelvis", 30.0, dirw, sp, up * 0.8)
		else:
			cut_leg(z, dirw, sp, up)
			if rng.randf() < 0.4:
				cut_leg(z, dirw, sp, up)
		to_crawl(z, torn)
		throw_z(z, dirw, sp * 0.7, up * 0.7)
	elif k > 0.32:
		if rng.randf() < 0.35:
			cut_arm(z, dirw, sp, up)
		throw_z(z, dirw, sp * 0.8, up * 0.8)
	elif z.act == "":
		if rng.randf() < 0.7:
			stumble(z)
		else:
			jolt(z, dirw)


## Bütün gövde parçalanır: dışa saçılan uzuvlar, bağırsak, et, kan halkası.
func _shred(z, dirw: Vector2, k: float) -> void:
	z.shredded = true
	z.act = "still"
	blast_n += 1.0
	z.view.visible = false
	z.view.set_shadow(false)
	var sp := clampf(150.0 + 90.0 * k, 150.0, 330.0)
	var up := clampf(150.0 + 70.0 * k, 150.0, 300.0)
	var parts := [["torso", 40.0, 0.65], ["pelvis", 28.0, 0.6], ["leg", 18.0, 1.0], ["arm", 46.0, 1.1], ["head", 62.0, 1.0], ["shin", 12.0, 1.1], ["fore", 40.0, 1.3], ["foot", 6.0, 1.2], ["hand", 40.0, 1.5]]
	if z.cut2.x < 1.5:
		parts.remove_at(4)
	for q in parts:
		if g.budget < 1.0 or (q[0] in ["foot", "hand", "fore"] and rng.randf() < 0.4):
			continue
		fling(z, q[0], q[1], dirw.rotated(rng.randf_range(-0.9, 0.9)), sp * q[2], up * q[2])
	for n in ["x_gut1", "x_gut2", "x_ribs", "x_meat1", "x_meat2", "x_meat4", "x_bone1", "x_meat3"]:
		if g.budget > 2.0 and rng.randf() < 0.75:
			g.gib(n, z.pos, z.z, rng.randf_range(20, 50), dirw.rotated(rng.randf_range(-1.3, 1.3)) * sp * rng.randf_range(0.3, 1.1), up * rng.randf_range(0.5, 1.1), 0.8)
	g.spray(z.pos, z.z, 36.0, dirw, 20, 330.0, 220.0, 1.3, 11.0, 7)
	for i in 5:
		g.drop("chunk", z.pos, z.z, 36.0, dirw.rotated(rng.randf_range(-1.4, 1.4)) * rng.randf_range(60, 300), rng.randf_range(60, 230), rng.randf_range(8, 15), 1.0, rng.randf_range(10, 20))
	var big: float = sqrt(float(z.spec["mass"]))
	g.stain("splat", z.pos, z.z, 92.0 * big, INF, 0.14)
	g.stain("pool", z.pos, z.z, 46.0 * big, INF, 5.0, 1.0, 0.2)
	for i in 3:
		var a := dirw.rotated(rng.randf_range(-0.8, 0.8))
		var q2: Vector2 = z.pos + a * rng.randf_range(24, 44)
		g.stain("cast", q2, f.height_at(q2), rng.randf_range(60, 110), g.ang_of(a), 0.16, 1.0, 0.1, 0.7)
	f._snd("dismember", z.pos, z.z, -5.0, 0.12, 70)


## Yerdeki cesetler: yakındaki patlama onları da savurur ya da parçalar.
func stir(p: Vector2, radius: float, power: float) -> void:
	var n := 0
	for z in f.zombies:
		if z.state != "dead" or z.shredded or z.gone or z.act != "still" or z.kind == "boss" or n >= 4:
			continue
		var d: Vector2 = z.pos - p
		var q: float = d.length() / maxf(1.0, radius)
		if q > 0.75:
			continue
		n += 1
		var dirw: Vector2 = d.normalized() if d.length() > 1.0 else Vector2(1, 0)
		if power * (1.0 - q) > 0.75 and g.budget > 9.0 and blast_n < 5.0:
			_shred(z, dirw, 0.9)
		elif g.budget > 4.0:
			if rng.randf() < 0.5:
				cut_leg(z, dirw, 170.0, 150.0)
			else:
				cut_arm(z, dirw, 190.0, 160.0)


## Şişko: şişmiş gövde patlar; safralı et parçaları, bağırsaklar, geniş ıslak leke.
func burst(z, p: Vector2, pz: float) -> void:
	if z != null and is_instance_valid(z.view) and not z.shredded:
		z.pos = p
		_shred(z, Vector2.from_angle(rng.randf() * TAU), 0.8)
	var bile := Color(1.25, 3.2, 0.7)
	g.stain("splat", p, pz, 118.0, INF, 0.16, 0.9, 0.0, 1.0, bile)
	g.stain("pool", p, pz, 84.0, INF, 4.0, 0.85, 0.1, 1.0, bile)
	# gövde bir yanından yarılır: çoğu bir yöne, azı iki yana saçılır
	var way := rng.randf() * TAU
	for i in 9:
		var a := Vector2.from_angle(way + (rng.randfn(0.0, 0.45) if i < 5 else rng.randfn(2.3 if i % 2 == 0 else -1.9, 0.5)))
		var q: Vector2 = p + a * rng.randf_range(30, 105 if i < 5 else 60)
		g.stain("spot" if i % 2 == 0 else "cast", q, f.height_at(q), rng.randf_range(24, 52), g.ang_of(a), 0.12, 0.9, 0.25, 0.8, bile if i % 3 != 0 else Color(1, 1, 1))
