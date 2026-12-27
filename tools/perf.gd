## Akıcılık ölçümü: seçilen geceyi robotla oynar, kare başına işlemci süresini yazar.
## godot --headless --fixed-fps 60 --path . -s tools/perf.gd -- --night=6 --men=5 [--sec=60] [--gar=1] [--wx=rain] [--tier=3] [--at=2]
## --at: durak sırası (Story.ROUTE); 0 Haydarpaşa, 2 Eskişehir
## Süreler bu bilgisayarındır; orta sınıf telefon işlemcisi kabaca 4-5 kat yavaştır.
extends "res://tools/balance.gd"

var night := 6
var men := 5
var sec := 60.0
var gar := 1
var tier := 3
var at := 0
var last_us := 0
var ft: PackedFloat32Array = []
var zs := 0
var peak := 0
var spikes: Array = []
var loads: Array = []


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		var v := a.get_slice("=", 1)
		match a.get_slice("=", 0):
			"--night": night = int(v)
			"--men": men = int(v)
			"--sec": sec = float(v)
			"--gar": gar = int(v)
			"--tier": tier = int(v)
			"--at": at = int(v)
	g = load("res://main.tscn").instantiate()
	root.add_child(g)


func _process(delta: float) -> bool:
	clock += delta
	if g == null or not g.is_node_ready():
		return false
	if g.mode == "title":
		if clock < 0.5:
			return false
		var s: Dictionary = g._default_state()
		s["scrap"] = 500
		s["lv"] = {"siper": tier, "gar": gar, "kapasite": 6, "mayin": 1, "varil": 1, "tel": 1, "el_bombasi": 1, "mg": 2, "bombaatar": 2, "mg_hiz": 1, "silah_hasar": 2, "silah_hiz": 2, "sarjor": 1, "egitim": 1,
			"w_shotgun": 1, "w_smg": 1, "w_sniper": 1, "w_lmg": 1, "w_glauncher": 1, "w_flame": 1}
		g.state = s
		g.set_difficulty(1, false)
		s["crew"] = []
		for i in men:
			var c: Dictionary = g._new_member(i)
			c["weapon"] = ["rifle", "shotgun", "lmg", "glauncher", "smg", "sniper", "flame", "rifle"][i % 8]
			s["crew"].append(c)
		s["night"] = night
		s["at"] = at
		s["base_night"] = 1
		g.use_city(s)
		g.prefs.d["tips"] = false
		g.sfx.set_muted(true)
		g._enter_day()
		g.start_night()
		return false
	if g.mode != "night" or not g.front.running:
		if ft.size() > 0:
			_report()
			return true
		return false
	var f = g.front
	if not f.hum.pending.is_empty():      # sabit karede oyun saati gerçek yüklemeden hızlı akar: sayfalar gelene dek sahne bekler
		f.process_mode = Node.PROCESS_MODE_DISABLED
		var u := Time.get_ticks_usec()
		f.hum.poll()
		u = Time.get_ticks_usec() - u
		if u > 1500:
			loads.append(u / 1000.0)
		OS.delay_msec(2)
		last_us = 0
		return false
	f.process_mode = Node.PROCESS_MODE_PAUSABLE
	_aim(delta)
	f.hero.hp = f.hero.max_hp      # ölçüm yarıda kesilmesin
	var now := Time.get_ticks_usec()
	if last_us > 0 and f.t > 1.0:
		var ms := (now - last_us) / 1000.0
		ft.append(ms)
		spikes.append([ms, snappedf(f.t, 0.01)])
	last_us = now
	peak = maxi(peak, f._alive_count())
	zs += f._alive_count()
	if f.t > sec:
		_report()
		return true
	return false


func _report() -> void:
	var a := ft.duplicate()
	a.sort()
	var n := a.size()
	var tot := 0.0
	for x in a:
		tot += x
	print("GECE %d EKIP %d kare %d  ort %.2f ms  orta %.2f  %%95 %.2f  %%99 %.2f  en çok %.1f  | zombi ort %.0f en çok %d" % [night, men, n, tot / n, a[n / 2], a[int(n * 0.95)], a[int(n * 0.99)], a[n - 1], float(zs) / n, peak])
	spikes.sort_custom(func(p, q): return p[0] > q[0])
	print("  en uzun kareler (ms, an): ", spikes.slice(0, 8).map(func(p): return "%.1f@%.1f" % [p[0], p[1]]))
	print("  sayfa devreye alma (ms): %d adet, toplam %.0f, en çok %.0f" % [loads.size(), loads.reduce(func(x, y): return x + y, 0.0), loads.max() if loads.size() else 0.0])
	if ResourceLoader.exists("res://scripts/prof.gd"):
		var d: Dictionary = load("res://scripts/prof.gd").d
		var ks := d.keys()
		ks.sort_custom(func(p, q): return d[p][0] > d[q][0])
		for k in ks.slice(0, 60):
			print("  %-34s %7.3f ms/kare  %6.1f çağrı/kare  %6.1f us/çağrı  en çok %.1f ms" % [k, d[k][0] / 1000.0 / n, float(d[k][1]) / n, float(d[k][0]) / d[k][1], d[k][2] / 1000.0])
