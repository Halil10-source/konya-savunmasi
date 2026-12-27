## Yönetim ekranının ekip ve silahhane sayfaları: üstte seçim şeridi (portreler, silahlar), altta seçilenin
## ayrıntısı. Her şey tek ekrana sığar, aşağı kaydırmak gerekmez.
extends RefCounted

const Lang = preload("res://scripts/lang.gd")
var hud
var game
var gun := "rifle"
var man := -1


func _init(p_hud) -> void:
	hud = p_hud
	game = hud.game


## Seçim şeridindeki karo: seçiliyse hardal boyalı.
func tile(on: bool, h: float, cb: Callable) -> Button:
	var b := Button.new()
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(0, h)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.add_theme_stylebox_override("normal", hud._tsb("tab_on" if on else "tab", 10, 4))
	b.add_theme_stylebox_override("hover", hud._tsb("tab_on" if on else "card_hi", 10, 4))
	b.add_theme_stylebox_override("pressed", hud._tsb("tab_on", 10, 4))
	b.pressed.connect(func():
		game.sfx.play("click", -10.0)
		cb.call())
	return b


func _pad(c: Control, l := 8.0, t := 5.0, r := 8.0, b := 5.0) -> Control:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	c.offset_left = l
	c.offset_top = t
	c.offset_right = -r
	c.offset_bottom = -b
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


func _dot(n: int, b: Control) -> void:
	var bd: Control = hud._badge(n)
	b.add_child(bd)
	bd.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	bd.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	bd.offset_right = -5
	bd.offset_top = 4


## Atölyenin bölümleri (silah, vuruş, savunma...): her bölüm ayrı sayfa.
func groups(id: String, strip: HBoxContainer, cur: String, pick: Callable) -> void:
	var D = game.data
	var cnt := {}
	var order: Array = []
	for uid in D.UPGRADES:
		var u: Dictionary = D.UPGRADES[uid]
		if u["b"] != id:
			continue
		if not cnt.has(u["g"]):
			cnt[u["g"]] = 0
			order.append(u["g"])
		cnt[u["g"]] += 1 if game.can_buy(uid) else 0
	for g in order:
		var on: bool = g == cur
		var b := tile(on, 54.0, func(): pick.call(g))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.size_flags_stretch_ratio = 1.0 + 0.05 * String(g).length()
		var l: Label = hud._center(hud._label(D.up(D.GROUP_SHORT.get(g, g)), 18, hud.ON_TAB if on else hud.PAPER, "headm"))
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		b.add_child(_pad(l, 4))
		_dot(cnt[g], b)
		strip.add_child(b)


# ------------------------------------------------------------------ ekip
func crew(strip: HBoxContainer, body: VBoxContainer) -> void:
	var D = game.data
	var cr: Array = game.crew()
	if cr.is_empty():
		body.add_child(hud._info_line("bed", game.data.say("Ekipte kimse yok. Işığımızı gören sağ kalanlar gece gara koşar; geçide varan ekibe katılır.")))
		return
	var sel: Dictionary = cr[0]
	for c in cr:
		if int(c["id"]) == man:
			sel = c
	man = int(sel["id"])
	for c in cr:
		strip.add_child(_man_tile(c, c == sel, cr.size()))
	if cr.size() < game.capacity():
		var e: Control = hud._plate("inset", 6)
		e.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var el: Label = hud._center(hud._label("BOŞ YATAK\nbu gece biri gelebilir" if int(game.state["night"]) > 1 else "BOŞ YATAK\nışığı gören gelir", 15, hud.DIM, "bold"))
		el.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		e.add_child(el)
		strip.add_child(e)
	var st: Dictionary = game.member_stats(sel)
	var card: Control = hud._plate("card", 14)
	card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 22)
	card.add_child(h)
	h.add_child(_who(sel, st))
	h.add_child(_values(st))
	h.add_child(_arms(sel, st))
	body.add_child(card)


func _man_tile(c: Dictionary, on: bool, n: int) -> Control:
	var b := tile(on, 72.0, func():
		man = int(c["id"])
		hud._fill_panel("ekip"))
	if n >= 5:
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	else:
		b.custom_minimum_size.x = 210.0
	var h := HBoxContainer.new()
	var tight: bool = n >= 7 and hud.panel_box.size.x < 1350.0      # dar ekranda sekiz karo: resim ve yazı küçülür
	h.add_theme_constant_override("separation", 3 if tight else 6)
	h.add_child(hud._portrait(c["body"], Vector2(34 if tight else 46, 0)))
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", -3)
	var nm: Label = hud._label(game.data.up(String(c["name"])), 17 if tight else 18, hud.ON_TAB if on else hud.PAPER, "head")
	nm.clip_text = true
	v.add_child(nm)
	var t: String = game.data.WEAPONS[c.get("weapon", "rifle")]["short"]
	var col: Color = hud.ON_TAB if on else hud.DIM
	if int(c.get("injured", 0)) > 0:
		t = "YARALI"
		col = Color(1, 0.75, 0.65) if on else hud.RED
	elif game.away_ids().has(int(c["id"])):
		t = "SEFERDE"
		col = hud.ON_TAB if on else hud.STEEL
	var wl: Label = hud._label(t, 14, col, "bold")
	wl.clip_text = true
	v.add_child(wl)
	h.add_child(v)
	b.add_child(_pad(h, 6, 6, 4, 6))
	return b


func _who(c: Dictionary, st: Dictionary) -> Control:
	var D = game.data
	var v := VBoxContainer.new()
	v.custom_minimum_size = Vector2(250, 0)
	v.add_theme_constant_override("separation", 3)
	var p: Control = hud._portrait(c["body"], Vector2(250, 214))
	p.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(p)
	v.add_child(hud._label(D.up(String(c["name"])), 32, hud.PAPER, "head"))
	var rk: int = st["rank"]
	var rh := HBoxContainer.new()
	rh.add_theme_constant_override("separation", 0)
	for i in rk + 1:
		rh.add_child(hud._icon("chevron", 18, hud.AMBER))
	rh.add_child(hud._label("  " + D.RANKS[rk]["name"], 19, hud.AMBER, "headm"))
	v.add_child(rh)
	v.add_child(hud._label("%s · %d leş · %d gece" % [D.TRADES.get(c["body"], ""), int(c.get("kills", 0)), int(c.get("nights", 0))], 17, hud.DIM))
	var top: bool = rk >= D.RANKS.size() - 1
	var xp := int(c.get("xp", 0))
	var cur := int(D.RANKS[rk]["xp"])
	var nxt := int(D.RANKS[mini(rk + 1, D.RANKS.size() - 1)]["xp"])
	var xb: ProgressBar = hud._bar(Color(0.45, 0.62, 0.3), 250, 9)
	xb.value = 1.0 if top else float(xp - cur) / maxf(1.0, float(nxt - cur))
	v.add_child(xb)
	v.add_child(hud._label("En üst rütbe" if top else "%s olmasına %d tecrübe var" % [D.RANKS[rk + 1]["name"], nxt - xp], 16, hud.DIM))
	if int(c.get("injured", 0)) > 0:
		v.add_child(hud._label("YARALI · %d gün revirde" % int(c["injured"]), 18, hud.RED, "headm"))
	elif game.away_ids().has(int(c["id"])):
		v.add_child(hud._label("BU GECE SEFERDE", 18, hud.STEEL, "headm"))
	return v


func _values(st: Dictionary) -> Control:
	var D = game.data
	var w: String = st["weapon"]
	var v := VBoxContainer.new()
	v.custom_minimum_size = Vector2(300, 0)
	v.add_theme_constant_override("separation", 7)
	v.add_child(hud._label(D.up(D.WEAPONS[w]["name"]), 24, hud.STEEL, "headm"))
	var ip: Control = hud._plate("inset", 8)
	ip.add_child(hud._gun_pic(w, Vector2(284, 104)))
	v.add_child(ip)
	var dps: float = st["dmg"] * st["pellets"] * st["rate"]
	v.add_child(hud._stat_row("Güç", dps, 120.0, "%d/sn" % int(dps), hud.AMBER, 18))
	v.add_child(hud._stat_row("İsabet", st["acc"], 1.0, "%%%d" % int(st["acc"] * 100), hud.AMBER, 18))
	v.add_child(hud._stat_row("Menzil", st["range"], 34.0, "%d m" % int(st["range"]), hud.AMBER, 18))
	v.add_child(hud._stat_row("Şarjör", float(st["mag"]), 100.0, str(st["mag"]), hud.AMBER, 18))
	v.add_child(hud._stat_row("Doldurma", 7.0 - float(st["reload"]), 6.0, Lang.dec("%.1f sn" % st["reload"]), hud.AMBER, 18))
	v.add_child(hud._stat_row("Can", st["hp"], D.SURVIVOR["hp"] * 1.75, str(int(st["hp"])), hud.GREEN, 18))
	var d: Label = hud._label(D.WEAPONS[w]["desc"], 17, hud.DIM)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD
	d.custom_minimum_size = Vector2(300, 0)
	v.add_child(d)
	return v


func _arms(c: Dictionary, st: Dictionary) -> Control:
	var D = game.data
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 7)
	v.add_child(hud._section("Silah ver", "gun"))
	var g := GridContainer.new()
	g.columns = 3
	g.size_flags_vertical = Control.SIZE_EXPAND_FILL
	g.add_theme_constant_override("h_separation", 7)
	g.add_theme_constant_override("v_separation", 7)
	var cid := int(c["id"])
	for w in D.WEAPON_ORDER:
		var open: bool = game.weapon_unlocked(w)
		var b := tile(w == st["weapon"], 92.0, func():
			if open:
				game.set_weapon(cid, w)
				hud._fill_panel("ekip")
			else:       # kilitli silah: silahhanede o silahın sayfası açılır
				gun = w
				hud.open_building("silahhane", false))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.size_flags_vertical = Control.SIZE_EXPAND_FILL
		b.add_child(_gun_face(w, open, w == st["weapon"]))
		g.add_child(b)
	var kb: Button = hud._button("KOĞUŞ", 18, "normal", "bed")
	kb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	kb.pressed.connect(func(): hud.open_building("kogus", false))
	g.add_child(kb)
	var db: Button = hud._button("SİLAHHANE", 18, "normal", "gun")
	db.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	db.pressed.connect(func():
		gun = st["weapon"]
		hud.open_building("silahhane", false))
	g.add_child(db)
	v.add_child(g)
	return v


## Silah karosunun yüzü: yandan resmi, altında kısa adı; kilitliyse karaltı ve kilit.
func _gun_face(w: String, open: bool, on: bool, tick := true) -> Control:
	var fs := 16
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	var t: Control = hud._gun_pic(w, Vector2(0, 0), open)
	t.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(t)
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 5)
	if not open or (on and tick):
		h.add_child(hud._icon("check" if open else "lock", fs + 1.0, hud.ON_TAB if on else hud.DIM))
	h.add_child(hud._label(game.data.WEAPONS[w]["short"], fs, hud.ON_TAB if on else (hud.PAPER if open else hud.DIM), "headm"))
	v.add_child(h)
	return _pad(v, 6, 6, 6, 4)


## Revirde yatanlar: kim, kaç gün.
func patients(body: VBoxContainer) -> void:
	var meds := int(game.state.get("meds", 0))
	body.add_child(hud._section("Yatanlar", "bed"))
	var out: Array = game.crew().filter(func(c): return int(c.get("injured", 0)) > 0)
	if out.is_empty():
		body.add_child(hud._info_line("check", "Yataklar boş, herkes ayakta. Elde ilaç: %d." % meds))
		return
	body.add_child(hud._info_line("cross", "Yaralılar siperde ve seferde olmaz. Elde ilaç: %d. Sabahları yaralı başına bir ilaç, bir gün kazandırır." % meds))
	var g: GridContainer = hud._grid()
	body.add_child(g)
	for c in out:
		var card: Control = hud._plate("card", 10)
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 14)
		card.add_child(h)
		h.add_child(hud._portrait(c["body"], Vector2(78, 78)))
		var v := VBoxContainer.new()
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.add_theme_constant_override("separation", 0)
		v.add_child(hud._label(game.data.up(String(c["name"])), 24, hud.PAPER, "head"))
		v.add_child(hud._label("%d gün daha yatacak" % int(c["injured"]), 18, hud.RED, "bold"))
		h.add_child(v)
		g.add_child(card)


# ------------------------------------------------------------------ silahhane
func armory(strip: HBoxContainer, body: VBoxContainer) -> void:
	var D = game.data
	for w in D.WEAPON_ORDER:
		var open: bool = game.weapon_unlocked(w)
		var b := tile(w == gun, 88.0, func():
			gun = w
			hud._fill_panel("silahhane"))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(_gun_face(w, open, w == gun, false))
		_dot(1 if game.can_buy(_key(w)) else 0, b)
		strip.add_child(b)
	var W: Dictionary = D.WEAPONS[gun]
	var unlocked: bool = game.weapon_unlocked(gun)
	var card: Control = hud._plate("card", 14)
	card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 22)
	card.add_child(h)
	# sol: büyük resim, ad, açıklama, kimde
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.size_flags_stretch_ratio = 1.15
	v.add_theme_constant_override("separation", 6)
	h.add_child(v)
	var ip: Control = hud._plate("inset", 10)
	ip.size_flags_vertical = Control.SIZE_EXPAND_FILL
	ip.add_child(hud._gun_pic(gun, Vector2(420, 130), unlocked))
	v.add_child(ip)
	v.add_child(hud._label(D.up(W["name"]), 30, hud.PAPER if unlocked else hud.DIM, "head"))
	var d: Label = hud._label(W["desc"], 19, hud.DIM)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD
	d.custom_minimum_size = Vector2(300, 0)
	v.add_child(d)
	var who: Array = game.crew().filter(func(c): return c.get("weapon", "rifle") == gun).map(func(c): return c["name"])
	var wh := HBoxContainer.new()
	wh.add_theme_constant_override("separation", 10)
	var wt: Label = hud._label("KİLİTLİ" if not unlocked else ("Ekipte kimsede yok." if who.is_empty() else "Taşıyan: " + ", ".join(who)), 18, hud.RED if not unlocked else (hud.DIM if who.is_empty() else hud.GREEN), "bold")
	wt.autowrap_mode = TextServer.AUTOWRAP_WORD
	wt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	wt.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	wh.add_child(wt)
	if unlocked and not game.crew().is_empty():
		var gb: Button = hud._button("EKİBE DAĞIT", 18, "normal", "crew")
		gb.custom_minimum_size = Vector2(190, 52)
		gb.pressed.connect(func(): hud.open_building("ekip", false))
		wh.add_child(gb)
	v.add_child(wh)
	# sağ: değerler (yükseltmeler dahil) ve satın alma
	var r := VBoxContainer.new()
	r.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	r.add_theme_constant_override("separation", 8)
	h.add_child(r)
	r.add_child(hud._section("Değerler", "target"))
	var st: Dictionary = game.member_stats({"weapon": gun})
	var dps: float = st["dmg"] * st["pellets"] * st["rate"]
	r.add_child(hud._stat_row("Güç", dps, 120.0, "%d/sn" % int(dps), hud.AMBER, 18, 210))
	r.add_child(hud._stat_row("İsabet", st["acc"], 1.0, "%%%d" % int(st["acc"] * 100), hud.AMBER, 18, 210))
	r.add_child(hud._stat_row("Menzil", st["range"], 34.0, "%d m" % int(st["range"]), hud.AMBER, 18, 210))
	r.add_child(hud._stat_row("Şarjör", float(st["mag"]), 100.0, str(st["mag"]), hud.AMBER, 18, 210))
	r.add_child(hud._stat_row("Doldurma", 7.0 - float(st["reload"]), 6.0, Lang.dec("%.1f sn" % st["reload"]), hud.AMBER, 18, 210))
	r.add_child(hud._stat_row("Dönüş", st["turn"], 430.0, "%d°/sn" % int(st["turn"]), hud.AMBER, 18, 210))
	var sp := Control.new()
	sp.size_flags_vertical = Control.SIZE_EXPAND_FILL
	r.add_child(sp)
	var key := _key(gun)
	if D.UPGRADES.has(key):
		r.add_child(hud._upgrade_card(key, D.UPGRADES[key]))
	body.add_child(card)


func _key(w: String) -> String:
	return ("wl_" if game.weapon_unlocked(w) else "w_") + w
