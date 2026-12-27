## Ekip dayanışması: düşen ya da ağır yaralanan adama en yakın arkadaşı koşar, diz çöküp pansuman yapar; zamanında
## yetişirse adam ölmez, birkaç gün yatar. Gece bitince de herkes siperden kalkıp sevinir ya da soluklanır.
extends RefCounted

const BLEED := 15.0            # düşen adama bu sürede yetişilmeli (sn)
const CARE := 3.4              # pansuman süresi
const WIN := 5.4               # zafer sahnesi
const CHEER_T := [0.0, 0.16, 0.32, 0.52, 0.76, 0.96, 1.16, 1.36]
const RELIEF_T := [0.0, 0.35, 0.85, 1.9, 2.4, 3.1]

var f                          # front.gd
var rng: RandomNumberGenerator
var jobs: Array = []           # {who, man, st, t, down}
var win_t := -1.0
var look_cd := 0.0
var tests: Array = []


func setup(front) -> void:
	f = front
	rng = front.rng


func clear() -> void:
	jobs.clear()
	win_t = -1.0
	look_cd = 0.0
	tests = Array(OS.get_environment("ST_HURT").split(",", false))


static func sheet_of(sheet: String) -> String:
	return sheet.get_slice("_", 0) + "_act"


func _has_act(d) -> bool:
	return f.HumanLib.Sheet.exists(sheet_of(d.sheet))


func fallen(d) -> void:
	var nm := String(d.member.get("name", "Bir adamımız"))
	d.bleed = BLEED + 1.0 * f.lvl("tedavi")
	f.talk.hush(d)
	if not f.talk.shout("dustu", d.pos, d, false, nm):      # söyleyen yoksa üstte bildirim
		f.game.hud.toast("%s düştü!" % nm, Color(1, 0.5, 0.4))


## Deneme (ST_HURT="8:dead,14:weak,20:win"): verilen anda bir adam düşer, ağır yaralanır ya da gece biter.
func _test() -> void:
	for e in tests.duplicate():
		if f.t < float(e.get_slice(":", 0)):
			continue
		var men: Array = f.defenders.filter(func(d): return d.state == "ready" and not d.is_hero and not d.perch and not _job_of(d) and d.post_z < 1.0)
		if men.is_empty():
			continue
		tests.erase(e)
		match e.get_slice(":", 1):
			"dead":
				f._hurt_def(men[0], 9999.0, null)
				f._hurt_def(men[0], 9999.0, null)
			"weak":
				men[0].hp = men[0].max_hp * 0.3
				f.crew.hurt(men[0])
			"spot":      # üst sipere taşınır (ışık denemesi)
				men[0].pos = Vector2(-72.0, -184.0)
				men[0].post = men[0].pos
			"win":
				f.plan_i = f.plan.size()
				for z in f.zombies:
					if z.alive():
						f._hurt(z, 99999.0, Vector2(1, 0))


func tick(dt: float) -> void:
	if win_t >= 0.0:
		return
	if not tests.is_empty():
		_test()
	for d in f.defenders:
		if d.bleed > 0.0 and not d.saved and not _job_of(d):
			d.bleed -= dt
			if d.bleed <= 0.0:
				f.talk.shout("yetisemedim", d.pos, d, false, String(d.member.get("name", "")))
	for i in range(jobs.size() - 1, -1, -1):
		if _job(jobs[i], dt):
			jobs.remove_at(i)
	look_cd -= dt
	if look_cd > 0.0 or jobs.size() >= 2:
		return
	look_cd = 0.4
	var ready := 0
	for d in f.defenders:
		if d.state == "ready" and not d.is_hero and not d.perch:
			ready += 1
	for d in f.defenders:
		if d.is_hero or d.perch or _job_of(d):
			continue
		if d.state == "dead" and d.bleed > 2.0 and not d.saved and d.dead_t > 1.2:
			if _send(d, true):
				return
		elif d.state == "ready" and ready >= 3 and jobs.is_empty() and d.hp < d.max_hp * 0.42 and not d.melee and f.t - d.aided > 24.0:
			if _send(d, false):
				return


func _job_of(d) -> bool:
	return jobs.any(func(j): return j["man"] == d or j["who"] == d)


func _danger(p: Vector2, r: float) -> bool:
	for z in f.zombies:
		if z.alive() and (z.state == "breach" or z.state == "attack") and z.pos.distance_squared_to(p) < r * r:
			return true
	return false


## En yakın eli boş arkadaş yola çıkar.
func _send(man, down: bool) -> bool:
	if _danger(man.pos, f.m(3.0)):
		return false
	var best = null
	var bd: float = f.m(17.0)
	for d in f.defenders:
		if d == man or d.is_hero or d.perch or d.state != "ready" or d.melee or d.reload_t > 0.0 or d.st == "held" or d.hp < d.max_hp * 0.35 or not _has_act(d):
			continue
		var q: float = d.pos.distance_to(man.pos) + (0.0 if absf(d.post_z - man.post_z) < 20.0 else f.m(6.0))
		if q < bd:
			bd = q
			best = d
	if best == null:
		return false
	# yaralının göğsünün yanına diz çöker
	var c: Vector2 = man.pos
	var cp = man.view.point("chest")
	if cp is Vector2 and down:
		c = f.iso.ground(cp, man.z + 8.0)
	var side := -1.0      # yaralının arkasına çöker: ikisinin de yüzü görünür
	var tp := Vector2(c.x - f.m(0.18), c.y + side * f.m(0.52)) if down else Vector2(man.pos.x - f.m(0.34), man.pos.y + side * f.m(0.5))
	best.path = _route(best, tp, man.post_z)
	best.state = "aid"
	best.target = null
	best.burst_left = 0
	jobs.append({"who": best, "man": man, "st": "run", "t": 0.0, "down": down, "at": c})
	f.talk.say(best, "geliyorum", false, String(man.member.get("name", "")))
	return true


func _route(d, tp: Vector2, tz: float) -> Array:
	var r: Array = []
	if f.on_wagon(d.pos) != f.on_wagon(tp):      # rampa ile savaş vagonu arasında köprüden geçilir
		var v: Array = f.g_via
		if f.on_wagon(tp):
			if d.post_z < 1.0 and d.pos.x > f.g_xs:
				r.append_array([Vector2(d.pos.x - f.m(0.72), d.pos.y), Vector2(f.L["stair_x"] + f.m(0.25), f.stair_mid()), Vector2(f.L["terrace_x"] - f.m(0.6), f.stair_mid())])
			r.append_array([f.aisle(-1.0), v[0], v[1], tp])
		else:
			r.append_array([v[1], v[0]])
			if tz < 1.0:
				r.append_array([f.aisle(-1.0), Vector2(f.L["terrace_x"] - f.m(0.6), f.stair_mid()), Vector2(f.L["stair_x"] + f.m(0.25), f.stair_mid())])
			r.append(tp)
		return r
	var bx: float = d.pos.x - f.m(0.72)
	if absf(d.post_z - tz) < 20.0:
		if absf(d.pos.y - tp.y) > f.m(0.8):
			r.append(Vector2(bx, d.pos.y + signf(tp.y - d.pos.y) * f.m(0.4)))
			r.append(Vector2(bx, tp.y - signf(tp.y - d.pos.y) * f.m(0.3)))
	else:
		var sm: float = f.stair_mid()
		var up := Vector2(f.L["terrace_x"] - f.m(0.6), sm)
		var dn := Vector2(f.L["stair_x"] + f.m(0.25), sm)
		if d.post_z < 1.0:
			r.append_array([Vector2(bx, d.pos.y), dn, up])
		else:
			r.append_array([Vector2(bx, d.pos.y), up, dn])
	r.append(tp)
	return r


## Bir yardım işini yürütür; bitince true.
func _job(j: Dictionary, dt: float) -> bool:
	var d = j["who"]
	var man = j["man"]
	if d.state != "aid":      # yardıma giden vuruldu
		_let_go(man)
		return true
	var gone: bool = not j["down"] and not man.alive()
	if gone and man.bleed > 0.0:      # yaralı bu arada düştü: aynı adam artık onu kurtarır
		j["down"] = true
		gone = false
	if gone or (j["st"] != "run" and _danger(d.pos, f.m(1.7))) or (j["down"] and man.saved):
		_let_go(man)
		_back(d)
		return true
	j["t"] += dt
	match j["st"]:
		"run":
			if _run(d, dt, 3.5):
				j["st"] = "kneel"
				j["t"] = 0.0
				d.view.use_sheet(f.hum.get_sheet(sheet_of(d.sheet)))
				if not j["down"]:
					f.crew.hold(man)
		"kneel":
			_face(d, j["at"], dt, 500.0)
			d.view.pose("kneel", minf(j["t"] / 0.2, 2.0), rad_to_deg(d.ang), 0.1)
			if j["t"] > 0.5:
				j["st"] = "care"
				j["t"] = 0.0
				if rng.randf() < 0.7:
					f.talk.later(0.6, func():
						if d.state == "aid":
							f.talk.say(d, "pansuman"))
		"care":
			_face(d, j["at"], dt, 200.0)
			d.view.pose("aid", j["t"] * 2.7, rad_to_deg(d.ang), 0.12)
			if j["t"] > CARE - 0.35 * f.lvl("tedavi"):
				_done(j)
				_back(d)
				return true
	d.view.tick(dt)
	d.view.place(f.iso, d.pos, d.z)
	return false


func _done(j: Dictionary) -> void:
	var man = j["man"]
	var nm := String(man.member.get("name", ""))
	man.aided = f.t
	if j["down"]:
		man.saved = true
		man.bleed = 0.0
		f.stats["lost"] -= 1
		f.stats["saved"] = int(f.stats.get("saved", 0)) + 1
		f.talk.say(j["who"], "yasiyor", false, nm)
		f.fx.popup(f.iso.screen(man.pos, man.z) + Vector2(0, -46), "KURTARILDI", Color(0.62, 0.9, 0.5), 15, 30)
	else:
		man.hp = minf(man.max_hp, man.hp + man.max_hp * (0.34 + 0.08 * f.lvl("tedavi")))
		_let_go(man)
		f.talk.say(man, "sagol")


func _let_go(man) -> void:
	if man.st == "held":
		f.crew.release(man)


## Yerine döner.
func _back(d) -> void:
	d.view.use_sheet(f.hum.get_sheet(d.sheet))
	d.path = _route(d, d.post, d.post_z)
	d.state = "walk"
	d.cd = 0.0


func _run(d, dt: float, speed: float) -> bool:
	if d.path.is_empty():
		return true
	var to: Vector2 = d.path[0] - d.pos
	var step: float = f.m(speed) * dt
	if to.length() <= step:
		d.pos = d.path[0]
		d.path.pop_front()
	else:
		d.pos += to.normalized() * step
		var a := to.angle()
		d.ang += clampf(angle_difference(d.ang, a), -9.0 * dt, 9.0 * dt)
	d.z = f.height_at(d.pos)
	d.anim += step / f.m(1.875) * 8.0
	d.view.pose("run", d.anim, rad_to_deg(d.ang), 0.12)
	return d.path.is_empty()


func _face(d, p: Vector2, dt: float, deg_s: float) -> void:
	var q := deg_to_rad(deg_s) * dt
	d.ang += clampf(angle_difference(d.ang, (p - d.pos).angle()), -q, q)


# ------------------------------------------------------------------ zafer
func victory() -> void:
	win_t = 0.0
	for j in jobs:
		_let_go(j["man"])
	var lost := ""
	for d in f.defenders:
		if d.state == "dead" and not d.saved and not d.is_hero:
			if d.bleed > 0.0:      # dövüş bitti: arkadaşları hemen başına koşar
				d.saved = true
				f.stats["lost"] -= 1
			else:
				lost = String(d.member.get("name", ""))
	var i := 0
	var able := []
	for d in f.defenders:
		if not d.alive() or d.perch:
			continue
		var caring := false
		for j in jobs:
			if j["who"] == d and j["st"] != "run":
				caring = true
		if d.state == "aid" and not caring:
			d.view.use_sheet(f.hum.get_sheet(d.sheet))
		d.win = {"t": 0.0, "at": (0.9 if d.is_hero else rng.randf_range(0.15, 1.3)) + (1.6 if caring else 0.0), "kind": "cheer" if d.is_hero or (lost == "" and rng.randf() < 0.6) or rng.randf() < 0.25 else "relief",
			"deg": [70.0, 120.0, 180.0][i % 3] if not d.is_hero else 70.0, "caring": caring, "act": false, "say": false}
		d.state = "win"
		i += 1
		if not d.is_hero:
			able.append(d)
	jobs.clear()
	able.shuffle()
	for k in mini(3, able.size()):
		var d = able[k]
		var key := "buruk" if lost != "" and k == 0 else "zafer"
		f.talk.later(0.5 + k * 1.15, func(): f.talk.say(d, key, true, lost))
	if rng.randf() < 0.35 and not f.ride.on:
		f.talk.later(1.6, func(): f.talk.radio(f.talk.Radio.pick(f.talk.own("morning", f.talk.Radio.MORNING), rng)))


## Sahne bitti mi?
func win_over(dt: float) -> bool:
	win_t += dt
	return win_t > WIN


func win_tick(d, dt: float) -> void:
	var w: Dictionary = d.win
	w["t"] += dt
	var e: float = w["t"] - w["at"]
	var v = d.view
	var act := _has_act(d)
	if e < 0.0 or not act:
		# siperden son bir kez caddeye bakar
		if w["caring"]:
			v.pose("aid", w["t"] * 2.7, rad_to_deg(d.ang), 0.12)
		elif d.path.is_empty() or d.is_hero:
			d.up = minf(1.0, d.up + dt / 0.5)
			var c: String = f.crew._clip(d, "rise")
			var n: int = v.sh.clips[c]["n"]
			if d.up < 1.0:
				v.pose(c, clampf(d.up * (n + 1) - 1.0, 0.0, n - 1.0), rad_to_deg(d.ang), 0.1)
			else:
				v.pose(f.crew._clip(d, "aim"), w["t"] * 1.3, rad_to_deg(d.ang), 0.14)
		else:
			_run(d, dt, 2.4)
	else:
		if not w["act"]:
			w["act"] = true
			if not w["caring"]:
				v.use_sheet(f.hum.get_sheet(sheet_of(d.sheet)))
		var low: bool = not d.hi and not d.is_hero
		if low and e < 0.55:      # diz çöktüğü yerden doğrulur
			v.pose("kneel", 2.0 - e / 0.275, rad_to_deg(d.ang), 0.1)
		else:
			e -= 0.55 if low else 0.0
			d.ang += clampf(angle_difference(d.ang, deg_to_rad(w["deg"])), -4.6 * dt, 4.6 * dt)
			var fr: float
			if w["kind"] == "cheer":
				fr = f.crew.frame_at(CHEER_T, e)
				if e > 1.36:
					fr = 6.0 + absf(fposmod((e - 1.36) * 2.6, 2.0) - 1.0)
			else:
				fr = f.crew.frame_at(RELIEF_T, e)
			v.pose(w["kind"], fr, rad_to_deg(d.ang), 0.16)
	v.tick(dt)
	v.place(f.iso, d.pos, d.z)
