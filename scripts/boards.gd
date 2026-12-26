## Sonsuz savunmanın kart ve bitiş ekranları, rekor tablosu, başarımlar ve kazanınca inen bildirim.
extends RefCounted

const TouchScroll = preload("res://scripts/touch_scroll.gd")
const TIER_NAME := ["", "NADİR", "ÇOK NADİR"]
const TIER_COL := [Color(0.62, 0.66, 0.68), Color(1.0, 0.72, 0.28), Color(1.0, 0.42, 0.22)]

var hud
var game
var queue: Array = []
var showing := false


func _init(p_hud) -> void:
	hud = p_hud
	game = hud.game


static func dots(n: int) -> String:
	var s := str(absi(n))
	var o := ""
	for i in s.length():
		if i > 0 and (s.length() - i) % 3 == 0:
			o += "."
		o += s[i]
	return ("-" if n < 0 else "") + o


static func clock(sec: float) -> String:
	var t := int(sec)
	return "%d sa %d dk" % [t / 3600, t / 60 % 60] if t >= 3600 else "%d dk %02d sn" % [t / 60, t % 60]


static func day(iso_date: String) -> String:
	var p := iso_date.split("-")
	return "%s.%s.%s" % [p[2], p[1], p[0]] if p.size() == 3 else iso_date


func _exp(c: Control, k := 1.0) -> Control:
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.size_flags_stretch_ratio = k
	return c


func _box(sep: int, vertical := false) -> BoxContainer:
	var b: BoxContainer = VBoxContainer.new() if vertical else HBoxContainer.new()
	b.add_theme_constant_override("separation", sep)
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return b


func _clear() -> void:
	hud._hide_all()
	hud.top.visible = false
	hud.btn_sound.visible = false
	hud.hurt.visible = false


## Büyük kart yüzü: doku döşenmez, esner (yan yana dikiş görünmesin).
func _face(name: String, tint := Color.WHITE) -> StyleBoxTexture:
	var s: StyleBoxTexture = hud._tsb(name, 12, 10, tint)
	s.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_STRETCH
	s.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_STRETCH
	return s


## Ekranı kaplayan boş sayfa; ilk açılışta karanlıktan gelir, tazelenince yerinde kalır.
func _sheet(dim: float, animate: bool) -> VBoxContainer:
	var s: Control = hud.screen
	for c in s.get_children():
		c.queue_free()
	s.visible = true
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0, 0, 0, dim)
	s.add_child(bg)
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	s.add_child(cc)
	var v := _box(12, true)
	v.custom_minimum_size = Vector2(minf(1240.0, s.get_viewport_rect().size.x - 48.0), 0)
	cc.add_child(v)
	if animate:
		s.modulate.a = 0.0
		s.create_tween().tween_property(s, "modulate:a", 1.0, 0.45)
	else:
		s.modulate.a = 1.0
	return v


# ------------------------------------------------------------------ kartlar
func cards(animate := true) -> void:
	var E = game.endless
	var s: Dictionary = game.state
	var w: int = E.wave()
	if animate:
		_clear()
	var v := _sheet(0.66, animate)
	# başlık: püskürtülen dalga, sağda durum
	var h := _box(10)
	var t := _box(-4, true)
	t.add_child(hud._label("DALGA %d PÜSKÜRTÜLDÜ" % (w - 1), 38, hud.AMBER, "head"))
	var left: int = E.free_left()
	t.add_child(hud._label("Sandıktan %s kart seç. Dalga puanı +%s" % ["bir" if left == 1 else "iki", dots(int(s.get("last", 0)))] if left > 0 else "İstersen hurdayla bir kart daha al ya da siperi onar.", 19, hud.PAPER, "bold"))
	h.add_child(_exp(t))
	for q in [["cup", dots(int(s["score"])), hud.AMBER], ["skull", dots(int(s["kills"])), hud.PAPER], ["crew", "%d/%d" % [game.defenders_tonight().size(), game.crew().size()], hud.PAPER], ["shield", "%%%d" % int(game.bar_frac() * 100), hud.PAPER], ["scrap", dots(int(s["scrap"])), hud.AMBER]]:
		var ch: Array = hud._chip(q[0], q[1], q[2], 21)
		ch[0].size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(ch[0])
	var ps: Button = hud._button("", 18, "normal", "pause")
	ps.custom_minimum_size = Vector2(62, 50)
	ps.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ps.pressed.connect(func(): game.pause())
	h.add_child(ps)
	v.add_child(h)
	v.add_child(hud._hazard(8))
	if not E.lines.is_empty():
		var l: Label = hud._label("   ".join(E.lines.slice(0, 4)), 17, hud.DIM, "bold")
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
		v.add_child(l)
	var row := _box(16)
	for id in E.offer():
		row.add_child(_card(String(id)))
	v.add_child(row)
	# alt sıra: yenile, onar, sıradaki dalga
	var f := _box(12)
	var rp: int = E.roll_price()
	var rb: Button = hud._button("YENİLE  %d" % rp, 20, "normal", "scrap")
	rb.custom_minimum_size = Vector2(180, 68)
	rb.disabled = int(s["scrap"]) < rp or not E.offer().any(func(x): return x != "")
	rb.pressed.connect(func():
		E.reroll()
		game.sfx.play("camp_wrench", -10.0)
		cards(false))
	f.add_child(rb)
	var fix: int = game.repair_cost()
	if fix > 0:
		var ob: Button = hud._button("SİPERİ ONAR  %d" % fix, 20, "normal", "scrap")
		ob.custom_minimum_size = Vector2(230, 68)
		ob.disabled = int(s["scrap"]) < fix
		ob.pressed.connect(func():
			game.state["scrap"] -= fix
			game.state["bar_hp"] = []
			game.state["wire_hp"] = []
			game.sfx.play("build", -6.0)
			game.save()
			cards(false))
		f.add_child(ob)
	var nx: Label = hud._label(_next_text(w), 18, hud.PAPER, "bold")
	nx.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	nx.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	nx.autowrap_mode = TextServer.AUTOWRAP_WORD
	f.add_child(_exp(nx))
	var go: Button = hud._button("DALGA %d" % w, 26, "primary", "speed")
	go.custom_minimum_size = Vector2(250, 68)
	go.disabled = left > 0 and E.offer().any(func(x): return x != "")
	go.pressed.connect(func():
		if game.mode != "cards":
			return
		game.state["phase"] = "fight"
		game.save()
		game._begin_night())
	f.add_child(go)
	v.add_child(f)


## Gelecek dalganın haberi: hava, dev, özel olay.
func _next_text(w: int) -> String:
	var D = game.data
	var out: Array = []
	var bs: Array = D.bosses_endless(w)
	if bs.size() == 1:
		out.append("%s geliyor: %s" % [D.BOSSES[bs[0]]["name"], D.BOSSES[bs[0]]["tip"]])
	elif not bs.is_empty():
		out.append(" ve ".join(bs.map(func(b): return D.BOSSES[b]["name"])) + " birlikte geliyor.")
	var sp: String = D.special_of(w)
	if sp != "":
		out.append(D.cap(String(D.SPECIALS[sp]["name"]).replace("İ", "i").replace("I", "ı").to_lower()) + ".")
	var wx: String = D.weather_of(w + int(game.state.get("sky", 0)), false) if w > 1 else "clear"
	if sp != "sisdev" and wx != "clear":
		out.append({"rain": "Yağmur bekleniyor.", "storm": "Fırtına yaklaşıyor.", "fog": "Sis çöküyor.", "snow": "Kar yağacak.", "blackout": "Elektrik gidip geliyor."}.get(wx, ""))
	return "Sırada: " + " ".join(out) if not out.is_empty() else ""


func _card(id: String) -> Control:
	var E = game.endless
	var hgt := 372.0
	if id == "":
		var e: Control = hud._plate("inset", 16)
		e.custom_minimum_size = Vector2(0, hgt)
		var c := _box(6, true)
		c.alignment = BoxContainer.ALIGNMENT_CENTER
		c.add_child(hud._ccenter(hud._icon("check", 58, hud.GREEN)))
		c.add_child(hud._center(hud._label("ALINDI", 24, hud.GREEN, "head")))
		e.add_child(c)
		return _exp(e)
	var F: Dictionary = E.face(id)
	var p: int = E.price()
	var can: bool = p <= int(game.state["scrap"])
	var col: Color = TIER_COL[F["tier"]]
	var b := Button.new()
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(0, hgt)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.add_theme_stylebox_override("normal", _face("card_hi"))
	b.add_theme_stylebox_override("hover", _face("card_hi", Color(1.18, 1.14, 1.06)))
	b.add_theme_stylebox_override("pressed", _face("card", Color(0.8, 0.78, 0.74)))
	b.add_theme_stylebox_override("disabled", _face("card"))
	b.disabled = not can
	b.pressed.connect(func():
		if game.mode == "cards" and E.take(id):
			game.sfx.play("reload_done", -4.0)
			game.sfx.play("build", -12.0)
			game.prefs.buzz(30)
			cards(false))
	var v := _box(5, true)
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.offset_left = 14
	v.offset_right = -14
	v.offset_top = 10
	v.offset_bottom = -12
	b.add_child(v)
	var th := _box(8)
	th.add_child(_exp(hud._label(game.data.up(F["g"]), 16, col, "headm")))
	if F["tier"] > 0:
		th.add_child(hud._label(TIER_NAME[F["tier"]], 16, col, "headm"))
	v.add_child(th)
	var line := ColorRect.new()
	line.color = col
	line.custom_minimum_size = Vector2(0, 3)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(line)
	var ip: Control = hud._plate("inset", 8)
	ip.custom_minimum_size = Vector2(0, 128)
	ip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ip.clip_contents = true
	ip.add_child(_art(id, F))
	v.add_child(ip)
	var nh := _box(8)
	var nl: Label = hud._label(F["name"], 24, hud.PAPER, "head")
	nl.clip_text = true
	nh.add_child(_exp(nl))
	if int(F["max"]) > 1:
		nh.add_child(hud._pips(int(F["lv"]), int(F["max"])))
	v.add_child(nh)
	var d: Label = hud._label(F["desc"], 18, Color(0.8, 0.77, 0.7))
	d.autowrap_mode = TextServer.AUTOWRAP_WORD
	d.size_flags_vertical = Control.SIZE_EXPAND_FILL
	d.clip_text = true
	v.add_child(d)
	var fx: Label = hud._label(F["fx"], 19, hud.GREEN, "bold")
	fx.clip_text = true
	v.add_child(fx)
	var pl := PanelContainer.new()
	pl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pl.add_theme_stylebox_override("panel", hud._tsb("btn_primary" if can and p == 0 else ("btn" if can else "btn_off"), 10, 10))
	pl.custom_minimum_size = Vector2(0, 46)
	var ph := _box(8)
	ph.alignment = BoxContainer.ALIGNMENT_CENTER
	if p > 0:
		ph.add_child(hud._icon("scrap", 24, hud.AMBER if can else hud.DIM))
	ph.add_child(hud._label("SEÇ" if p == 0 else str(p), 21, hud.PAPER if can else hud.DIM, "headm"))
	pl.add_child(ph)
	v.add_child(pl)
	return _exp(b)


## Oyunda ayrı görüntüsü olmayan kartların fotoğrafı: assets/ui/cards/<ad>.webp
const PHOTO := {"kritik": "kritik", "delici": "delici", "seri": "seri", "yanici": "yanici", "patlayici": "patlayici",
	"el_bombasi": "el_bombasi", "cephanelik": "el_bombasi", "molotof": "molotof", "can": "can", "cephane": "cephane",
	"malzeme": "malzeme", "hurda": "malzeme", "hurdaci": "malzeme"}


## Kartın resmi: silahın, mevzinin, siperin oyundaki görüntüsü ya da eşyanın fotoğrafı; karşılığı yoksa simge.
func _art(id: String, F: Dictionary) -> Control:
	var D = game.data
	var u: Dictionary = D.UPGRADES.get(id, {})
	if u.has("w") or u.has("hw"):
		return hud._gun_pic(u.get("w", u.get("hw", "rifle")), Vector2(0, 110))
	if u.get("g", "") == "Silah":
		return hud._gun_pic("rifle", Vector2(0, 110))
	if id in ["kapasite", "adam", "talim", "egitim", "zirh", "disiplin", "tedavi", "ilac"]:
		var h := _box(6)
		h.alignment = BoxContainer.ALIGNMENT_CENTER
		var who: Array = D.BODIES.duplicate()
		if id == "kapasite" or id == "adam":
			who.shuffle()
			who = who.slice(0, 1)
		elif not game.crew().is_empty():
			who = game.crew().map(func(c): return c["body"]).slice(0, 3)
		for x in who.slice(0, 3):
			var t := TextureRect.new()
			t.texture = load("res://assets/ui/portraits/%s.png" % x)
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
			t.custom_minimum_size = Vector2(112, 110)
			t.mouse_filter = Control.MOUSE_FILTER_IGNORE
			t.material = _soft()
			h.add_child(t)
		return h
	if PHOTO.has(id):
		var ph := TextureRect.new()
		ph.texture = load("res://assets/ui/cards/%s.webp" % PHOTO[id])
		ph.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ph.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		ph.custom_minimum_size = Vector2(0, 110)
		ph.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return ph
	var cut := {}
	match id:
		"mg", "mg_hasar", "mg_hiz": cut = _turret("mg_2")
		"bombaatar", "agl_hasar", "agl_hiz": cut = _turret("agl_2")
		"havan": cut = _turret("mortar_2")
		"varil": cut = _prop("barrel1")
		"mayin": cut = _prop("mine1")
		"siper", "onar":
			var k: int = mini(game.lv("siper") + (1 if id == "siper" else 0), D.TIERS.size() - 1)
			cut = _wall("%s_0_0" % D.TIERS[k]["id"])
		"tel": cut = _wall("wire_0_1")
		"gar": cut = {"tex": game.tex["front_day"], "r": Rect2(Vector2(game.tex["front_day"].get_size()) * Vector2(0.055, 0.06), Vector2(game.tex["front_day"].get_size()) * Vector2(0.24, 0.17)), "cover": true}
	if not cut.is_empty() and cut["r"].size.x > 1.0:
		var at := AtlasTexture.new()
		at.atlas = cut["tex"]
		at.region = cut["r"]
		var t := TextureRect.new()
		t.texture = at
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED if cut.has("cover") else TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		t.custom_minimum_size = Vector2(0, 110)
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		t.modulate = Color(1.25, 1.2, 1.1)
		return t
	var ic: String = F["icon"]
	if ic == "":
		ic = "wrench"
	return hud._ccenter(hud._icon(ic, 92, TIER_COL[F["tier"]].lerp(hud.PAPER, 0.35)))


## Fotoğrafın kenarı kartın zeminine yumuşak karışır.
var _soft_m: ShaderMaterial
func _soft() -> ShaderMaterial:
	if _soft_m == null:
		_soft_m = ShaderMaterial.new()
		_soft_m.shader = Shader.new()
		_soft_m.shader.code = "shader_type canvas_item; void fragment(){ vec2 e = min(UV, 1.0 - UV); COLOR.a *= smoothstep(0.0, 0.16, e.x) * smoothstep(0.0, 0.08, UV.y); }"
	return _soft_m


func _turret(n: String) -> Dictionary:
	var f: Dictionary = game.turret_meta["frames"].get(n, {})
	return {} if f.is_empty() else {"tex": game.tex["turrets"], "r": Rect2(f["rect"][0], f["rect"][1], f["rect"][2], f["rect"][3])}


func _prop(n: String) -> Dictionary:
	var f: Dictionary = game.props_meta["frames"].get(n, {})
	return {} if f.is_empty() else {"tex": game.tex["props"], "r": Rect2(f["rect"][0], f["rect"][1], f["rect"][2], f["rect"][3])}


func _wall(n: String) -> Dictionary:
	var f: Array = game.barricade_meta["frames"].get(n, [])
	return {} if f.is_empty() else {"tex": game.tex["barricade"], "r": Rect2(f[0], f[1], f[2], f[3])}


# ------------------------------------------------------------------ savunma bitti
func run_over(r: Dictionary, rank: int, best: int) -> void:
	_clear()
	var v: VBoxContainer = hud._screen_box(0.74)
	var top: bool = rank == 0 and int(r["s"]) > best
	v.add_child(hud._center(hud._label("YENİ REKOR" if top else "HAT DÜŞTÜ", 48, hud.AMBER if top else hud.RED, "head")))
	v.add_child(hud._hazard(8))
	v.add_child(hud._center(hud._label(dots(int(r["s"])), 64, hud.PAPER, "head")))
	v.add_child(hud._center(hud._label("PUAN · %s" % game.data.up(game.data.DIFFS[int(r["d"])]["name"]), 18, hud.DIM, "headm")))
	var h := _box(10)
	for q in [["shield", "Püskürtülen dalga", str(r["w"])], ["skull", "Leş", dots(int(r["k"]))], ["target", "Kafadan", dots(int(r["h"]))], ["clock", "Süre", clock(r["t"])]]:
		h.add_child(_exp(_stat(q[0], q[1], q[2])))
	v.add_child(h)
	var msg := "Tabloda %d. sıra." % (rank + 1) if rank >= 0 else "İlk ona giremedi."
	if not top and best > 0:
		msg += " En iyin %s puan." % dots(best)
	v.add_child(hud._center(hud._label(msg, 20, hud.AMBER, "bold")))
	var bh := _box(14)
	bh.alignment = BoxContainer.ALIGNMENT_CENTER
	var a: Button = hud._button("BİR DAHA", 24, "primary", "inf")
	a.custom_minimum_size = Vector2(250, 68)
	a.pressed.connect(func():
		if game.mode == "over":
			game.mode = "wait"      # iki kez basılmasın
			game.endless.begin(int(r["d"])))
	bh.add_child(a)
	var t: Button = hud._button("REKORLAR", 22, "normal", "cup")
	t.custom_minimum_size = Vector2(210, 68)
	t.pressed.connect(func(): hud.menu.open(hud.menu.records_page))
	bh.add_child(t)
	var m: Button = hud._button("ANA MENÜ", 22, "normal", "train")
	m.custom_minimum_size = Vector2(210, 68)
	m.pressed.connect(func():
		if game.mode == "over":
			game.to_title())
	bh.add_child(m)
	v.add_child(bh)
	game.sfx.play("whistle" if top else "power_down", -8.0)


func _stat(icon: String, name: String, val: String) -> Control:
	var p: Control = hud._plate("inset", 10)
	var h := _box(8)
	p.add_child(h)
	h.add_child(hud._icon(icon, 26, hud.AMBER))
	var v := _box(-4, true)
	v.add_child(hud._label(name, 16, hud.DIM, "bold"))
	v.add_child(hud._label(val, 23, hud.PAPER, "head"))
	h.add_child(v)
	return p


# ------------------------------------------------------------------ rekorlar (menü sayfası)
func records(body: VBoxContainer) -> void:
	var c = game.career
	var h := _box(22)
	h.custom_minimum_size = Vector2(1120, 0)
	# sol: sonsuz savunmanın ilk onu
	var l := _box(4, true)
	l.add_child(hud._section("Sonsuz savunma", "inf"))
	var W := [44.0, 130.0, 74.0, 90.0, 96.0, 118.0, 104.0]
	l.add_child(_line(["", "PUAN", "DALGA", "LEŞ", "ZORLUK", "SÜRE", "TARİH"], W, hud.DIM, 15, false))
	var runs: Array = c.d["runs"]
	for i in c.RUNS:
		if i < runs.size():
			var r: Dictionary = runs[i]
			l.add_child(_line([str(i + 1), dots(int(r["s"])), str(int(r["w"])), dots(int(r["k"])), game.data.DIFFS[clampi(int(r["d"]), 0, 2)]["name"], clock(r["t"]), day(String(r["at"]))], W, hud.AMBER if i == 0 else hud.PAPER, 18, i % 2 == 0))
		else:
			l.add_child(_line([str(i + 1), "·", "", "", "", "", ""], W, Color(0.4, 0.38, 0.34), 18, i % 2 == 0))
	h.add_child(l)
	# sağ: bütün oyunların toplamı
	var s := _box(4, true)
	s.add_child(hud._section("Sicil", "crew"))
	var acc: float = float(c.d["hits"]) / maxf(1.0, float(c.d["shots"]))
	for q in [["Atlatılan gece", dots(c.d["nights"])], ["En ileri gece", str(c.d["best_night"])], ["Kaldırılan tren", str(c.d["wins"])], ["İndirilen zombi", dots(c.d["kills"])],
			["Kafadan vuruş", dots(c.d["head"])], ["İsabet", "%%%d" % int(acc * 100) if int(c.d["shots"]) > 0 else "·"], ["En uzun isabet serisi", str(c.d["combo"])], ["Tek patlamada en çok", str(c.d["multi"])],
			["Devrilen dev", str(c.d["giants"])], ["Kurtarılan arkadaş", str(c.d["saved"])], ["Düşen arkadaş", str(c.d["lost"])]]:
		s.add_child(_line([q[0], q[1]], [252.0, 92.0], hud.PAPER, 18, s.get_child_count() % 2 == 1, 1))
	h.add_child(s)
	body.add_child(h)


## Tablo satırı; right: bu sütundan sonrası sağa yaslı.
func _line(cells: Array, widths: Array, col: Color, size: int, band: bool, right := 99) -> Control:
	var p := PanelContainer.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_theme_stylebox_override("panel", hud._sb(Color(1, 1, 1, 0.045 if band else 0.0), Color(0, 0, 0, 0), 2, 0, 8))
	var h := _box(6)
	for i in cells.size():
		var l: Label = hud._label(cells[i], size, col, "bold")
		l.custom_minimum_size = Vector2(widths[i], 0)
		l.clip_text = true
		if i >= right:
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		h.add_child(l)
	p.add_child(h)
	return p


# ------------------------------------------------------------------ başarımlar (menü sayfası)
func feats(body: VBoxContainer) -> void:
	var c = game.career
	var sc := TouchScroll.new()
	sc.custom_minimum_size = Vector2(1150, 486)
	var g := GridContainer.new()
	g.columns = 3
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	sc.add_child(g)
	# yeni kazanılanlar başta, sonra en yakın olanlar, en sonda eskiden kazanılanlar
	var L: Array = c.FEATS.duplicate()
	var key := func(f) -> float:
		if c.fresh.has(f["id"]):
			return -1.0
		if c.done(f["id"]):
			return 2.0
		return 1.0 - minf(1.0, float(c.value(f)) / float(f["n"]))
	var ord := {}
	for i in L.size():
		ord[L[i]["id"]] = key.call(L[i]) + i * 0.0001
	L.sort_custom(func(a, b): return ord[a["id"]] < ord[b["id"]])
	for f in L:
		g.add_child(_feat(f, c.done(f["id"]), c.fresh.has(f["id"])))
	c.fresh.clear()
	body.add_child(sc)


func _feat(f: Dictionary, done: bool, fresh: bool) -> Control:
	var c = game.career
	var p: Control = hud._plate("card_hi" if done else "card", 10)
	p.custom_minimum_size = Vector2(0, 108)
	p.add_theme_stylebox_override("panel", _face("card_hi" if done else "card"))
	_exp(p)
	if fresh:
		p.modulate = Color(1.18, 1.12, 1.0)
	var h := _box(10)
	p.add_child(h)
	var ip: Control = hud._plate("inset", 8)
	ip.custom_minimum_size = Vector2(66, 66)
	ip.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ip.add_child(hud._ccenter(hud._icon(f["icon"], 42, hud.AMBER if done else Color(0.42, 0.4, 0.36))))
	h.add_child(ip)
	var v := _box(0, true)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_child(_exp(v))
	var nh := _box(6)
	var nl: Label = hud._label(f["name"], 20, hud.PAPER if done else Color(0.8, 0.77, 0.7), "headm")
	nl.clip_text = true
	nh.add_child(_exp(nl))
	if done:
		nh.add_child(hud._icon("check", 20, hud.GREEN))
	elif int(f["pay"]) > 0:
		nh.add_child(hud._label("+%d" % int(f["pay"]), 17, hud.DIM, "headm"))
		nh.add_child(hud._icon("scrap", 18, hud.DIM))
	v.add_child(nh)
	var d: Label = hud._label(f["desc"], 16, hud.DIM)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD
	d.add_theme_constant_override("line_spacing", -2)
	v.add_child(d)
	if done:
		v.add_child(hud._label(day(String(c.d["done"][f["id"]])), 15, hud.AMBER, "bold"))
	elif int(f["n"]) > 1:
		var bh := _box(8)
		var b: ProgressBar = hud._bar(hud.AMBER, 60, 8)
		b.value = float(c.value(f)) / float(f["n"])
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		bh.add_child(_exp(b))
		bh.add_child(hud._label("%s/%s" % [dots(mini(c.value(f), int(f["n"]))), dots(int(f["n"]))], 15, hud.PAPER, "bold"))
		v.add_child(bh)
	return p


# ------------------------------------------------------------------ kazanınca inen bildirim
func popup(list: Array) -> void:
	queue.append_array(list)
	if not showing:
		_next()


## Sabah raporu, olay kartı ya da yönetim ekranı açıkken bekler: bildirim başlıkların üstüne inmesin.
func _next() -> void:
	if queue.is_empty():
		showing = false
		return
	showing = true
	if hud.screen.visible or hud.panel.visible:
		hud.root.create_tween().tween_callback(_next).set_delay(0.4)
		return
	var many := queue.size() > 3      # eski kayıttan gelenler: tek tek değil, topluca
	var f: Dictionary = queue.pop_front()
	var n := queue.size()
	var pay := int(f["pay"])
	if many:
		for q in queue:
			pay += int(q["pay"])
		queue.clear()
	var p: Control = hud._plate("plate", 16)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := _box(14)
	p.add_child(h)
	h.add_child(hud._icon("cup" if many else f["icon"], 46, hud.AMBER))
	var v := _box(-3, true)
	h.add_child(v)
	v.add_child(hud._label("BAŞARIM", 15, hud.AMBER, "headm"))
	v.add_child(hud._label("%d başarım birden" % (n + 1) if many else f["name"], 25, hud.PAPER, "head"))
	if pay > 0 and not game.state.is_empty():
		var ph := _box(5)
		ph.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		ph.add_child(hud._label("  +%d" % pay, 24, hud.PAPER, "headm"))
		ph.add_child(hud._icon("scrap", 26, hud.AMBER))
		h.add_child(ph)
	hud.root.add_child(p)
	hud.root.move_child(p, mini(hud.panel.get_index(), hud.screen.get_index()))      # açılan ekranlar üstünü örter
	p.set_anchors_preset(Control.PRESET_CENTER_TOP)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.reset_size()
	p.position = Vector2((hud.root.size.x - p.size.x) * 0.5, -p.size.y - 10.0)
	game.sfx.play("reload_done", -3.0)
	game.sfx.play("camp_hammer", -10.0)
	game.prefs.buzz(60)
	var tw: Tween = p.create_tween()
	tw.tween_property(p, "position:y", 14.0, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(2.4)
	tw.tween_property(p, "position:y", -p.size.y - 10.0, 0.35).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		p.queue_free()
		_next())
