## Denge denemesi: oyunu baştan oynayan basit bir robot. Ekransız, gerçek zamandan hızlı çalışır.
## godot --headless --fixed-fps 30 --path . -s tools/balance.gd -- [--nights=12] [--skill=0.7] [--diff=1] [--tune=can,hız,sayı,vuruş]
##   --endless=N  sonsuz savunmayı düşene kadar N kez oynar
##   --dump=GECE:dosya  o gecenin sabahındaki kaydı yazar;  --load=dosya --tries=6  o sabahtan başlayıp aynı geceyi defalarca oynar
extends SceneTree

const WANT := ["silah_hasar", "siper", "kapasite", "silah_hiz", "gar", "kapasite", "siper", "sarjor", "can", "malzeme", "w_shotgun", "el_bombasi", "silah_hasar",
	"mg", "egitim", "tel", "kapasite", "w_smg", "varil", "silah_hiz", "kritik", "bombaatar", "siper", "havan", "gar", "wl_rifle", "w_lmg", "zirh", "kapasite", "silah_hasar", "mayin", "mg_hasar", "delici",
	"hg_lmg", "w_glauncher", "egitim", "silah_hasar", "w_sniper", "siper", "gar", "mg", "kapasite", "wl_rifle", "agl_hasar", "silah_hiz", "egitim", "malzeme", "can", "w_flame", "wl_lmg", "kritik"]

var g
var nights := 12
var skill := 0.7
var diff := 1
var tune := {}
var fails := 0
var wi := 0
var last_mode := ""
var t0 := 0.0
var clock := 0.0
var dump := ""
var from := {}
var tries := 6
var endless := 0
var took: Array = []


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--nights="):
			nights = int(a.get_slice("=", 1))
		elif a.begins_with("--skill="):
			skill = float(a.get_slice("=", 1))
		elif a.begins_with("--tune="):
			var q := a.get_slice("=", 1).split(",")
			tune = {"hp": float(q[0]), "speed": float(q[1]), "count": float(q[2]), "dmg": float(q[3])}
		elif a.begins_with("--diff="):
			diff = int(a.get_slice("=", 1))
		elif a.begins_with("--endless="):
			endless = int(a.get_slice("=", 1))
		elif a.begins_with("--dump="):
			dump = a.get_slice("=", 1)
		elif a.begins_with("--load="):
			from = str_to_var(FileAccess.get_file_as_string(a.get_slice("=", 1)))
		elif a.begins_with("--tries="):
			tries = int(a.get_slice("=", 1))
	g = load("res://main.tscn").instantiate()
	root.add_child(g)
	print("gece;sonuç;süre;leş;hurda;siper%;en_dusuk%;ekip;hayatta;görev;cepte")


func _process(delta: float) -> bool:
	clock += delta
	if g == null or not g.is_node_ready():
		return false
	if g.mode == "title" or g.mode == "":
		if clock > 1.0 and endless > 0:
			g.prefs.d["tips"] = false
			g.sfx.set_muted(true)
			g.mode = "wait"
			g.endless.begin(diff)
			return false
		if clock > 1.0:
			g.state = g._default_state()
			g.state["perch"] = false
			if not from.is_empty():
				g.state = from["state"].duplicate(true)
				wi = from["wi"]
			g.set_difficulty(diff, false)
			if not tune.is_empty():
				load("res://scripts/data.gd").tune = tune
			g.prefs.d["tips"] = false
			g.sfx.set_muted(true)      # onlarca kat hızlı koşarken motorun ses iş parçacığıyla yarışmasın
			g._enter_day()
		return false
	if endless > 0:
		return _endless(delta)
	if g.mode != last_mode:
		var was: String = last_mode
		last_mode = g.mode
		t0 = clock
		if was == "night":
			var f = g.front
			print("%d;%s;%d;%d;%d;%d;%d;%d;%d;%s;%s" % [f.night_n, "kazandı" if g.mode != "over" else "KAYBETTİ", int(f.t), f.stats["kills"], f.stats["scrap"], int(f.bar.total_frac() * 100),
				int(f.stats["wall"]), f.defenders.size() - 1, g.crew().size(), "+" if f.goal_done else "-", str(int(g.state["scrap"]))])
			if f.special.kind != "":
				print("  özel gece %s: %d, %s" % [f.special.kind, f.special.won, " ".join(f.special.result)])
			if g.mode == "over":      # neden kaybedildi: sahada kim kaldı, kahramanın canı, siperin parçaları
				var left := {}
				for z in f.zombies:
					if z.alive():
						left[z.kind] = int(left.get(z.kind, 0)) + 1
				print("  kayıp: saha %s, gelecek %d, kahraman %d, siper %s, hava %s" % [left, f.plan.size() - f.plan_i, int(f.hero.hp) if f.hero else -1, f.bar.segs.map(func(q): return int(100.0 * q["hp"] / q["max"])), f.weather])
			if not from.is_empty():
				tries -= 1
				if tries <= 0:
					quit()
					return true
				g.state = from["state"].duplicate(true)
				g._enter_day()
				last_mode = "day"
				t0 = clock
				return false
			fails = fails + 1 if g.mode == "over" else 0
			if fails > 3 or (g.mode != "over" and f.night_n >= nights):
				quit()
				return true
	match g.mode:
		"over":
			if clock - t0 > 0.5:
				g.continue_game()
				t0 = clock + 1000.0
		"results":
			if clock - t0 > 0.5:
				g.go_day()
		"day":
			if clock - t0 > 0.5:
				if g.state.has("event"):      # sabah olayı: gücü yeten cevaplardan rastgele biri
					var ev: Dictionary = g.Events.by_id(g.state["event"]["id"])
					var can := []
					for i in ev["opts"].size():
						if g.Events.can_pick(g, ev["opts"][i]):
							can.append(i)
					print("  olay %s: %s" % [ev["title"], g.Events.pick(g, can.pick_random())[1]])
				_shop()
				if dump != "" and int(g.state["night"]) == int(dump.get_slice(":", 0)):
					var fa := FileAccess.open(dump.substr(dump.find(":") + 1), FileAccess.WRITE)
					fa.store_string(var_to_str({"state": g.state, "wi": wi}))
					fa.close()
					dump = ""
				g.start_night()
				t0 = clock + 1000.0
		"night":
			_aim(delta)
	return false


## Sonsuz savunma: karşısına çıkan kartlardan işe en çok yarayanı alır, parası yeterse siperi onarır ve ikinci kartı alır.
func _endless(delta: float) -> bool:
	if g.mode != last_mode:
		var was: String = last_mode
		last_mode = g.mode
		t0 = clock
		var f = g.front
		if was == "night" and (g.mode == "cards" or g.mode == "over"):
			print("%d;%s;%d;%d;%d;%d;%d;%d/%d;puan %d;cepte %d;%s;%s" % [f.night_n, "tuttu" if g.mode == "cards" else "DÜŞTÜ", int(f.t), f.stats["kills"], f.stats["scrap"], int(f.bar.total_frac() * 100), int(f.stats["wall"]),
				f.defenders.size() - 1, g.crew().size(), int(g.state["score"]), int(g.state["scrap"]), f.weather + " " + f.special.kind, " ".join(took)])
			took.clear()
			if g.mode == "over":
				var left := {}
				for z in f.zombies:
					if z.alive():
						left[z.kind] = int(left.get(z.kind, 0)) + 1
				print("  kayıp: saha %s, gelecek %d, kahraman %d, siper %s" % [left, f.plan.size() - f.plan_i, int(f.hero.hp) if f.hero else -1, f.bar.segs.map(func(q): return int(100.0 * q["hp"] / q["max"]))])
	match g.mode:
		"over":
			endless -= 1
			if endless <= 0:
				quit()
				return true
			last_mode = "wait"
			g.mode = "wait"
			g.endless.begin(diff)
		"cards":
			if clock - t0 > 0.5:
				t0 = clock + 1000.0
				var E = g.endless
				for k in 6:
					var o: Array = E.offer().filter(func(x): return x != "")
					if o.is_empty():
						break
					var fix: int = g.repair_cost()
					if E.free_left() <= 0 and fix > 0 and g.bar_frac() < 0.6 and fix <= int(g.state["scrap"]):
						g.state["scrap"] -= fix
						g.state["bar_hp"] = []
						g.state["wire_hp"] = []
						took.append("ONARIM")
						continue
					if E.price() > int(g.state["scrap"]):
						break
					var wt := {}
					for x in o:
						wt[x] = _worth(x)
					o.sort_custom(func(a, b): return wt[a] > wt[b])
					took.append(o[0] if E.free_left() > 0 else o[0] + "$")
					E.take(o[0])
				g.state["phase"] = "fight"
				g.save()
				g._begin_night()
		"night":
			_aim(delta)
	return false


func _worth(id: String) -> float:
	if id == "onar":
		return 3.0 if g.bar_frac() < 0.5 else 0.8
	return {"adam": 2.8, "kapasite": 2.6, "siper": 2.4, "silah_hasar": 2.3, "bombaatar": 2.2, "havan": 2.2, "w_lmg": 2.2, "w_shotgun": 1.9, "mg": 2.1, "silah_hiz": 2.0, "gar": 1.4, "ilac": 1.6, "hurda": 0.4, "talim": 1.2}.get(id, 1.5) + randf() * 0.8


func _shop() -> void:
	if g.repair_cost() > 0 and g.repair_cost() <= int(g.state["scrap"]):
		g.repair()
	while wi < WANT.size() and g.can_buy(WANT[wi]):
		g.buy(WANT[wi])
		wi += 1
	# ekip silahları: açılan en iyi silahları dağıt
	var open: Array = []
	for w in ["lmg", "glauncher", "sniper", "smg", "shotgun", "flame"]:
		if g.lv("w_" + w) > 0:
			open.append(w)
	var i := 0
	for c in g.crew():
		if i < open.size():
			g.set_weapon(int(c["id"]), open[i])
		i += 1


## İnsan gibi: en yakındakine gecikmeli döner, her seferinde tam üstüne gelmez.
var off := Vector2.ZERO
var off_t := 0.0
func _aim(delta: float) -> void:
	var f = g.front
	if not f.running or f.hero == null:
		return
	off_t -= delta
	if off_t <= 0.0:
		off_t = 0.7
		off = Vector2.from_angle(randf() * TAU) * f.m(1.6) * (1.0 - skill)
	var best = null
	var bd := INF
	for z in f.zombies:
		if z.alive() and z.state != "enter":
			var d: float = z.pos.x - (2000.0 if z.state == "breach" or z.state == "attack" else 0.0)
			if d < bd:
				bd = d
				best = z
	if best:
		f.aim = f.aim.lerp(best.pos + off, minf(1.0, delta * lerpf(2.5, 8.0, skill)))
	if f.grenades > 0 and best and f.zombies.size() > 9 and f.has_method("use_skill_at"):
		f.use_skill_at("grenade", best.pos)
