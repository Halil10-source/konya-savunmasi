## Savunmacıların siper davranışı: siner, bakınır, kalkar, nişan alır, seri atar, siner, siper altında doldurur,
## yakına düşen patlamada başını korur. Herkesin kendi temposu vardır; kıdemliler daha sakin ve uzun kalır.
## Atış gücü sabit kalsın diye siperde geçen süre "banka"ya yazılır ve kalkınca hızlı atışla geri ödenir.
extends RefCounted

const WALL_H := 1.08         # torbaların üst yüzü (m): bunun üstünde kalan kol ve tüfek duvarın önünde çizilir
const DIE_T := [0.05, 0.14, 0.24, 0.35, 0.48, 0.64, 0.85, 1.5]

var f                      # front.gd
var rng: RandomNumberGenerator


func setup(front) -> void:
	f = front
	rng = front.rng


## Kıyafet: aynı sayfayı giyen iki kişi ayırt edilsin (boya rengi, boya payı). Renkler portrelerle uyumlu:
## Lamba ışığı turuncu olduğundan boyalar soluk ve koyu tutulur (yoksa pembe görünür).
## survivor2 pas kızılı gömlek, civilian hardal ceket, survivor3 haki gri; her bireyde küçük parlaklık sapması.
const CLOTH := {"survivor1": Vector4(0.44, 0.5, 0.62, 0.8), "survivor2": Vector4(0.76, 0.5, 0.39, 0.9), "civilian": Vector4(0.8, 0.68, 0.47, 0.9), "survivor3": Vector4(0.44, 0.48, 0.38, 0.9)}
## Pantolonlar koyu: zeytin, kömür, soluk lacivert, koyu kahve (sıra ile, yan yana iki kişi aynı giymez)
const PANTS := [Vector3(0.36, 0.38, 0.25), Vector3(0.31, 0.31, 0.33), Vector3(0.27, 0.32, 0.43), Vector3(0.38, 0.31, 0.25)]


func dress(d) -> void:
	Wardrobe.boots(d.view, f.defenders.size() if not d.is_hero else 1)
	if d.is_hero:
		return
	var body := String(d.member.get("body", "survivor1"))
	var c: Vector4 = CLOTH.get(body, CLOTH["survivor1"])
	var own: bool = body != "survivor1" and d.sheet.begins_with(body + "_")
	if own:
		c.w = 0.45 if body == "survivor3" else 0.12      # kendi giysisiyle çizilmiş: yalnız hafifçe koyulur
	var b := rng.randf_range(0.86, 1.1)
	d.view.param("cloth", Vector4(c.x * b, c.y * b, c.z * b, c.w))
	var i: int = f.defenders.find(d)
	if i < 0:
		i = f.defenders.size() + 1
	var q: Vector3 = PANTS[i % PANTS.size()] * rng.randf_range(0.9, 1.12)
	d.view.param("pants", Vector4(q.x, q.y, q.z, 0.35 if own and body != "survivor3" else 0.95))


## Mevziye vardı.
func begin(d) -> void:
	_cover(d)
	d.vet = clampf(float(d.ws.get("rank", 0)) / 4.0, 0.0, 1.0)
	d.tempo = rng.randf_range(0.82, 1.22)
	d.breath = rng.randf()
	d.up = 0.0
	_go(d, "duck", rng.randf_range(0.2, 0.7))
	if d.is_hero:
		_go(d, "rise", 0.3)


## Siperin yüksekliği duruşu belirler: korkuluk ve sağlam duvar göğüs hizasındadır, tüfek üstüne dayanır; duvar ufalanınca adam çöker.
func _cover(d) -> void:
	var kind := "high" if d.perch else ""
	d.wall = false
	if d.post_i >= 0:
		var ps: Dictionary = f.L["posts"][d.post_i]
		d.wall = ps.get("kind", "") == "line"
		kind = String(ps.get("cover", "high" if ps.get("kind", "") == "terrace" or (d.wall and f.bar.stage_at(d.pos.y) < 4) else "low"))
	d.hi = kind == "high" and d.view.has("aim_hi")


func _go(d, st: String, dur := 0.0) -> void:
	d.st = st
	d.st_t = dur
	d.st_n = dur


## Ateş edebilir mi? (yalnız siperden kalkmış, nişan almış)
func exposed(d) -> bool:
	return d.window or d.is_hero or d.st == "aim"


func _clip(d, n: String) -> String:
	return n + "_hi" if d.hi else n


func shot(d) -> void:
	d.fire_t = 0.0
	if d.window and d.view.has("perch_fire"):
		d.view.pose("perch_fire", 0.0, _deg(d), 0.03)
	else:
		d.view.pose(_clip(d, "fire"), 0.0, _deg(d), 0.03)


func _deg(d) -> float:
	return rad_to_deg(d.ang + d.va)


func muzzle(d) -> Variant:
	return d.view.point_at("mz", "perch_fire" if d.window and d.view.has("perch_fire") else _clip(d, "fire"), 0, _deg(d))


## Atış klibinin kesirli karesi; -1: bitti. İlk dört kare tepme, sonrası pompa/sürgü çekişi.
func _fire_frame(d, clip: String) -> float:
	var n: int = d.view.sh.clips[clip]["n"]
	if d.fire_t < 0.2:
		return d.fire_t / 0.2 * 3.4
	if n <= 4:
		return -1.0 if d.fire_t > 0.26 else 3.0
	var full: float = clampf(0.92 / maxf(0.3, d.rate), 0.62, 1.25)
	if d.fire_t > full:
		return -1.0
	return 3.4 + (d.fire_t - 0.2) / (full - 0.2) * (n - 1 - 3.4)


func _breath(d, dt: float) -> float:
	# yorgun, korkmuş nefes: çatışmada hızlı, sakinken yavaş
	var r := 0.62 if d.target != null else 0.34
	d.breath += dt * r * d.tempo * (1.35 if d.hp < d.max_hp * 0.35 else 1.0)
	return d.breath * 4.0


func update(d, dt: float) -> void:
	d.fire_t += dt
	if d.shoot_t > d.shoot_p:      # bu karede ateş etti
		shot(d)
	d.shoot_p = d.shoot_t
	_sight(d, dt)
	d.view.tick(dt)
	if d.is_hero:
		_hero(d, dt)
	elif d.window:
		_perch(d, dt)
	else:
		_man(d, dt)
	# dipçik omuza vurur: gövde bir an geri itilir
	var kick: float = exp(-d.fire_t * 16.0) * (1.5 if d.ws.get("weapon", "") in ["shotgun", "sniper", "glauncher"] else 0.8) if d.fire_t < 0.35 else 0.0
	d.view.place(f.iso, d.pos - Vector2.from_angle(d.ang) * kick, d.z)
	if d.wall and d.hi and d.up > 0.0:      # kolları ve tüfeği torbaların üstünde görünür
		var g: Vector2 = f.iso.screen(Vector2.from_angle(d.ang + d.va))
		d.view.over(f.bar.over_z(d.pos.y), f.m(WALL_H) * f.iso.ce, clampf(g.y / maxf(g.x, 0.2), -1.2, 1.2))
	else:
		d.view.over_off()


## Namlu hedefin kendisine bakar: gövde yönü sayfadan gelir, aradaki fark ve aşağı eğim omuzdan döndürülür.
func _sight(d, dt: float) -> void:
	var v = d.view
	var on := false
	if d.is_hero:
		if f.laser_init and f.reload_t <= 0.0 and d.th_t < 0.0:
			v.aim_p = f.laser_end
			on = true
	elif d.target != null and d.reload_t <= 0.0:
		var z = d.target
		var r: float = maxf(d.pos.distance_to(z.pos), f.m(1.2))
		v.aim_p = f.iso.screen(d.pos + Vector2.from_angle(d.ang) * r, z.z) + Vector2(0, -f.m(1.15) * f.iso.ce)
		on = true
	# sayfadaki tüfek yere paraleldir; hedef aşağıda kalınca ekrandaki açısı kayar. Gövde, tüfeği ekranda hedefe
	# en yakın duran yöne çevrilir, kalan küçük fark omuzdan tamamlanır.
	var va := 0.0
	if on:
		var s: Vector2 = v.aim_p - v.position - Vector2(12.0, -27.0) * v.size_k
		if s.length_squared() > 900.0:
			va = clampf(angle_difference(d.ang, f.iso.ground(s).angle()), -0.45, 0.45)
	d.va = move_toward(d.va, va, dt * 2.6)
	v.aim_k = move_toward(v.aim_k, 1.0 if on else 0.0, dt * 7.0)
	if not d.window:
		v.aim_k = minf(v.aim_k, d.up * d.up)      # doğrulurken tüfek hizaya yavaş yavaş girer


func _man(d, dt: float) -> void:
	var v = d.view
	var seen: bool = d.target != null
	var weak: bool = d.hp < d.max_hp * 0.35
	var a := _deg(d)
	d.st_t -= dt
	d.fl_cd -= dt
	if not exposed(d) and seen and d.cd <= 0.0 and d.reload_t <= 0.0:
		d.bank = minf(d.bank + dt, 2.4)
	elif d.st == "aim" and d.bank > 0.0 and d.cd > 0.0:
		d.cd -= dt * 0.6
		d.bank -= dt * 0.6
	match d.st:
		"duck":
			if d.wall:
				_cover(d)
			if weak:
				v.pose("wound", 1.0 + 0.5 + 0.5 * sin(_breath(d, dt) * 1.57), a, 0.22)
			else:
				v.pose("duck", _breath(d, dt), a, 0.12)
			if d.reload_t > 0.0:
				d.rl0 = d.reload_t
				_go(d, "reload")
			elif seen:
				if d.st_t <= 0.0 or d.melee:
					_go(d, "rise")
			elif d.st_t <= 0.0:
				var r := rng.randf()
				if r < 0.36:
					_go(d, "look", rng.randf_range(1.9, 3.0))
				elif r < 0.6 and not weak:
					_go(d, "calm", rng.randf_range(3.2, 4.6))
				else:
					_go(d, "rise")
		"held":
			v.pose("wound", 1.5 + 0.5 * sin(_breath(d, dt) * 1.57), a, 0.24)
		"rise":
			d.up += dt / ((0.44 if d.hi else 0.36) * (1.25 - 0.3 * d.vet) * (1.3 if weak else 1.0))
			var n: int = v.sh.clips[_clip(d, "rise")]["n"]
			v.pose(_clip(d, "rise"), clampf(d.up * (n + 1) - 1.0, 0.0, n - 1.0), a, 0.08)
			if d.up >= 1.0:
				d.up = 1.0
				var pk: float = rng.randf_range(2.4, 4.6) * d.tempo * (0.8 + 0.6 * d.vet) * (0.6 if weak else 1.0)
				_go(d, "aim", pk if seen else rng.randf_range(1.6, 3.6))
		"aim":
			var fc := _clip(d, "fire")
			var fr := _fire_frame(d, fc)
			if fr >= 0.0:
				v.pose(fc, fr, a, 0.05)
				_breath(d, dt)
			else:
				v.pose(_clip(d, "aim"), _breath(d, dt), a, 0.11)
			if d.reload_t > 0.0:
				if d.fire_t > 0.2:
					_go(d, "drop")
			elif d.st_t <= 0.0 and d.burst_left <= 0 and d.fire_t > 0.24 and not d.melee:
				if d.bank > 0.8 and seen and d.st_t > -1.5:
					pass       # borcunu ödemeden sinmez
				else:
					_go(d, "drop")
		"drop":
			d.up -= dt / (0.3 if d.hi else 0.25)
			var n2: int = v.sh.clips[_clip(d, "rise")]["n"]
			v.pose(_clip(d, "rise"), clampf(d.up * (n2 + 1) - 1.0, 0.0, n2 - 1.0), a, 0.06)
			if d.up <= 0.0:
				d.up = 0.0
				_go(d, "duck", rng.randf_range(0.45, 1.25) * d.tempo * (1.15 - 0.45 * d.vet) * (1.8 if weak else 1.0))
		"reload":
			var k: float = clampf(1.0 - d.reload_t / maxf(0.05, d.rl0), 0.0, 1.0)
			v.pose("reload", clampf(k * 10.0 - 0.5, 0.0, 9.0), a, 0.13)
			if d.reload_t <= 0.0:
				_go(d, "duck", rng.randf_range(0.05, 0.35))
		"flinch":
			var e: float = d.st_n - d.st_t
			v.pose("flinch", e / 0.1 if e < 0.1 else 1.5 + 0.5 * sin(e * 21.0), a, 0.06)
			if d.st_t <= 0.0:
				if d.up > 0.5 and d.melee:
					_go(d, "aim", 2.0)
				else:
					d.up = 0.0
					_go(d, "duck", rng.randf_range(0.15, 0.5))
		"look":
			# yana döner, gerekirse bağırır
			var e2: float = clampf((d.st_n - d.st_t) / d.st_n, 0.0, 1.0)
			v.pose("look", _hold(e2, 4.0), a, 0.14)
			if seen:
				d.st_t = minf(d.st_t, 0.45)
			if d.st_t <= 0.0 or d.reload_t > 0.0:
				_go(d, "duck", rng.randf_range(0.2, 0.9))
		"calm":
			var e3: float = clampf((d.st_n - d.st_t) / d.st_n, 0.0, 1.0)
			v.pose("calm", _hold(e3, 5.0), a, 0.16)
			if seen:
				d.st_t = minf(d.st_t, 0.35)
			if d.st_t <= 0.0 or d.reload_t > 0.0:
				_go(d, "duck", rng.randf_range(0.2, 0.9))


## Klip ilerleyişi: her karede biraz bekleyip yumuşak geçer.
func _hold(e: float, n: float) -> float:
	var x := e * (n + 0.999)
	var i := floorf(x)
	return minf(i + smoothstep(0.55, 1.0, x - i), n)


# ---------------------------------------------------------------- kahraman
const THROW_T := [0.0, 0.17, 0.31, 0.40, 0.46, 0.60, 0.76]
const THROW_REL := 0.45      # elden çıktığı an
const THROW_END := 0.92


## Elle atış hareketini başlatır; elden çıkana kadar geçecek süreyi verir.
func hurl(d, to: Vector2) -> float:
	if d == null or d.view == null or not d.view.has("throw"):
		return 0.0
	d.th_t = 0.0
	d.th_a = clampf((to - d.pos).angle(), -1.15, 1.15)
	return THROW_REL


func _hero(d, dt: float) -> void:
	var v = d.view
	var a := _deg(d)
	d.st_t -= dt
	d.fl_cd -= dt
	if d.th_t >= 0.0:
		d.th_t += dt
		d.view.aim_k = 0.0
		if d.th_t < THROW_END:
			v.pose("throw", frame_at(THROW_T, d.th_t), rad_to_deg(d.th_a), 0.05)
			return
		d.th_t = -1.0
		d.up = 1.0
	var rt: float = f.reload_t
	if rt > 0.0:
		if d.st != "reload":
			_go(d, "reload")
			d.rl0 = rt
		var e: float = d.rl0 - rt
		var n: int = v.sh.clips["rise"]["n"]
		if e < 0.2 and d.rl0 > 0.7:
			d.up = 1.0 - e / 0.2
			v.pose("rise", clampf(d.up * (n + 1) - 1.0, 0.0, n - 1.0), a, 0.05)
		elif rt < 0.24:
			d.up = 1.0 - rt / 0.24
			v.pose("rise", clampf(d.up * (n + 1) - 1.0, 0.0, n - 1.0), a, 0.08)
		else:
			d.up = 0.0
			v.pose("reload", clampf((e - 0.2) / maxf(0.1, d.rl0 - 0.44) * 10.0 - 0.5, 0.0, 9.0), a, 0.1)
		return
	if d.st == "reload":
		_go(d, "aim")
	d.up = minf(1.0, d.up + dt / 0.28)
	if d.up < 1.0:
		var n3: int = v.sh.clips["rise"]["n"]
		v.pose("rise", clampf(d.up * (n3 + 1) - 1.0, 0.0, n3 - 1.0), a, 0.08)
		return
	var fr := _fire_frame(d, "fire")
	if fr >= 0.0:
		v.pose("fire", fr, a, 0.04)
		_breath(d, dt)
	elif d.st == "flinch" and d.st_t > 0.0:
		var e2: float = d.st_n - d.st_t
		v.pose("flinch", minf(e2 / 0.09, 1.0) if d.st_t > 0.1 else 0.0, a, 0.06)
	else:
		v.pose("aim", _breath(d, dt), a, 0.1)


# ---------------------------------------------------------------- penceredeki nişancı
func _perch(d, dt: float) -> void:
	var v = d.view
	var a := _deg(d)
	d.st_t -= dt
	if not v.has("perch_aim"):
		v.pose("aim_hi", _breath(d, dt), a, 0.14)      # nişancı sayfası henüz yoksa
		return
	var fr := _fire_frame(d, "perch_fire")
	if fr >= 0.0:
		v.pose("perch_fire", fr, a, 0.05)
		_breath(d, dt)
	elif d.reload_t > 0.0:
		v.pose("perch_reload", clampf((1.0 - d.reload_t / maxf(0.05, float(d.ws["reload"]))) * 6.0 - 0.5, 0.0, 5.0), a, 0.16)
	elif d.target == null and d.st == "look":
		v.pose("perch_look", _hold(clampf((d.st_n - d.st_t) / d.st_n, 0.0, 1.0), 4.0), a, 0.18)
		if d.st_t <= 0.0:
			_go(d, "aim", rng.randf_range(2.0, 5.0))
	else:
		v.pose("perch_aim", _breath(d, dt), a, 0.14)
		if d.target == null and d.st_t <= 0.0:
			_go(d, "look", rng.randf_range(3.6, 6.0))


# ---------------------------------------------------------------- korku, yara, ölüm
## Yakına düşen patlama: çevredekiler irkilip siner (kıdemliler daha az). Yakıt patlamasında bütün siper başını eğer.
func scare(p: Vector2, r: float, fuel := false) -> void:
	var low := []
	for d in f.defenders:
		if d.state != "ready" or d.perch or d.is_hero or d.reload_t > 0.0 or d.st == "flinch" or d.st == "held":
			continue
		var q: float = d.pos.distance_to(p) / (r + f.m(11.0 if fuel else 3.2))
		if q < 1.0 and (d.fl_cd <= 0.0 or fuel) and rng.randf() < (1.0 if fuel else 1.0 - 0.45 * d.vet):
			d.fl_cd = rng.randf_range(2.5, 5.0)
			d.up = 0.0
			_go(d, "flinch", rng.randf_range(0.45, 1.0) * (1.2 - 0.5 * d.vet) + (0.25 if fuel else 0.0))
			low.append(d)
	if not low.is_empty():
		f.talk.say(low[rng.randi() % low.size()], "egil")


## Pansuman sürerken yaralı siperin dibinde oturur.
func hold(d) -> void:
	d.up = 0.0
	d.burst_left = 0
	_go(d, "held")


func release(d) -> void:
	if d.state == "ready":
		_go(d, "duck", rng.randf_range(0.3, 0.7))


func hurt(d) -> void:
	if d.perch or d.state != "ready" or d.fl_cd > 0.0:
		return
	if d.is_hero:
		if f.reload_t <= 0.0 and d.fire_t > 0.2:
			d.fl_cd = 1.2
			_go(d, "flinch", 0.3)
	elif d.st == "aim" or d.st == "duck":
		d.fl_cd = rng.randf_range(2.2, 3.6)
		_go(d, "flinch", 0.32)


func die(d, dirw: Vector2) -> void:
	d.st = "die"
	d.dead_t = 0.0
	var clip := "die_hi" if d.hi and d.up > 0.4 else "die"
	d.die_clip = clip
	d.die_deg = rad_to_deg((-dirw).angle()) if dirw != Vector2.ZERO else _deg(d)
	d.view.set_flash(Color(0, 0, 0, 0))
	d.view.over_off()
	d.view.pose(clip, 0.0, d.die_deg, 0.1)
	d.view.z_index -= 12


func dead_tick(d, dt: float) -> void:
	if d.saved and d.dead_t > 1.4:      # arkadaşı yetişti: ağır ağır doğrulur, yarasını tutup oturur
		d.saved_t += dt
		var n: int = d.view.sh.clips[d.die_clip]["n"]
		if d.saved_t < 1.5:
			d.view.pose(d.die_clip, lerpf(n - 1.0, n * 0.45, smoothstep(0.2, 1.5, d.saved_t)), d.die_deg, 0.12)
		else:
			d.view.pose("wound", 1.5 + 0.5 * sin(d.saved_t * 1.7), d.die_deg, 0.35)
		d.view.tick(dt)
		d.view.place(f.iso, d.pos, d.z)
		return
	if d.dead_t > 2.5:
		return
	var t0: float = d.dead_t
	d.dead_t += dt
	d.view.pose(d.die_clip, frame_at(DIE_T, d.dead_t), d.die_deg, 0.1)
	d.view.tick(dt)
	if t0 < 1.1 and d.dead_t >= 1.1:
		var c = d.view.position
		f.gore.stain_scr("pool", c + Vector2(rng.randf_range(-8, 8), 2), 44.0, INF, 11.0)
		f.game.sfx.play("thump", -20.0, 0.2)


## Kare anları dizisinden kesirli kare.
static func frame_at(ts: Array, t: float) -> float:
	if t <= ts[0]:
		return 0.0
	for i in range(1, ts.size()):
		if t < ts[i]:
			return i - 1 + (t - ts[i - 1]) / (ts[i] - ts[i - 1])
	return ts.size() - 1.0
