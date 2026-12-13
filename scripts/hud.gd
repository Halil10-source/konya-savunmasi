## Arayüz: başlık ekranı, gece göstergeleri (can, şarjör, siper, kalan düşman, beceriler),
## gündüz yükseltme panelleri, gece sonu raporu, yenilgi ve final.
extends CanvasLayer

var game
var root: Control
var top: Control
var lbl_phase: Label
var lbl_scrap: Label
var night_box: Control
var day_box: Control
var hp_bar: ProgressBar
var bar_bar: ProgressBar
var lbl_ammo: Label
var lbl_left: Label
var lbl_kills: Label
var btn_gren: Button
var btn_molo: Button
var hint: Label
var reload_bar: ProgressBar
var btn_night: Button
var lbl_dayinfo: Label
var btn_repair: Button
var panel: Control
var panel_body: VBoxContainer
var panel_title: Label
var panel_desc: Label
var panel_id := ""
var screen: Control
var toasts: VBoxContainer
var hurt: ColorRect
var fade_rect: ColorRect
var btn_sound: Button
var hurt_a := 0.0

const AMBER := Color(1.0, 0.78, 0.42)
const PAPER := Color(0.95, 0.9, 0.8)


func setup(p_game) -> void:
	game = p_game
	layer = 10
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	hurt = ColorRect.new()
	hurt.set_anchors_preset(Control.PRESET_FULL_RECT)
	hurt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var hm := ShaderMaterial.new()
	var sh := Shader.new()
	sh.code = "shader_type canvas_item; uniform float a = 0.0; void fragment(){ vec2 c = UV - 0.5; float v = smoothstep(0.25, 0.75, length(c * vec2(1.0, 1.3))); COLOR = vec4(0.55, 0.0, 0.0, v * a); }"
	hm.shader = sh
	hurt.material = hm
	root.add_child(hurt)
	_build_top()
	_build_night()
	_build_day()
	_build_panel()
	toasts = VBoxContainer.new()
	toasts.set_anchors_preset(Control.PRESET_CENTER_TOP)
	toasts.position = Vector2(-260, 70)
	toasts.custom_minimum_size = Vector2(520, 0)
	toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toasts.alignment = BoxContainer.ALIGNMENT_BEGIN
	root.add_child(toasts)
	screen = Control.new()
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.visible = false
	root.add_child(screen)
	fade_rect = ColorRect.new()
	fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	fade_rect.color = Color(0, 0, 0, 0)
	fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(fade_rect)


# ------------------------------------------------------------------ stil yardımcıları
func _sb(bg: Color, border := Color(0, 0, 0, 0), radius := 6, bw := 1, pad := 10) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(bw if border.a > 0 else 0)
	s.set_corner_radius_all(radius)
	s.content_margin_left = pad
	s.content_margin_right = pad
	s.content_margin_top = pad * 0.6
	s.content_margin_bottom = pad * 0.6
	s.shadow_color = Color(0, 0, 0, 0.35)
	s.shadow_size = 4
	return s


func _label(text: String, size := 16, col := PAPER) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 4)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _button(text: String, size := 18, primary := false) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", size)
	var base := Color(0.55, 0.32, 0.1, 0.92) if primary else Color(0.12, 0.12, 0.11, 0.9)
	var bord := AMBER if primary else Color(0.7, 0.6, 0.45, 0.6)
	b.add_theme_stylebox_override("normal", _sb(base, bord, 6, 1, 14))
	b.add_theme_stylebox_override("hover", _sb(base.lightened(0.15), bord, 6, 2, 14))
	b.add_theme_stylebox_override("pressed", _sb(base.darkened(0.2), bord, 6, 2, 14))
	b.add_theme_stylebox_override("disabled", _sb(Color(0.1, 0.1, 0.1, 0.7), Color(0.3, 0.3, 0.3, 0.5), 6, 1, 14))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.add_theme_color_override("font_color", PAPER)
	b.add_theme_color_override("font_hover_color", Color(1, 1, 1))
	b.add_theme_color_override("font_disabled_color", Color(0.5, 0.5, 0.48))
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(func(): game.sfx.play("click", -10.0))
	return b


func _bar(col: Color, w: float, h: float) -> ProgressBar:
	var p := ProgressBar.new()
	p.custom_minimum_size = Vector2(w, h)
	p.show_percentage = false
	p.max_value = 1.0
	p.step = 0.0
	p.add_theme_stylebox_override("background", _sb(Color(0, 0, 0, 0.6), Color(1, 1, 1, 0.15), 3, 1, 0))
	p.add_theme_stylebox_override("fill", _sb(col, Color(0, 0, 0, 0), 3, 0, 0))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p


# ------------------------------------------------------------------ üst şerit
func _build_top() -> void:
	top = PanelContainer.new()
	top.add_theme_stylebox_override("panel", _sb(Color(0.05, 0.05, 0.05, 0.62), Color(0.8, 0.65, 0.4, 0.35), 6, 1, 12))
	top.position = Vector2(14, 12)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 22)
	top.add_child(h)
	lbl_phase = _label("GECE 1", 20, AMBER)
	h.add_child(lbl_phase)
	lbl_scrap = _label("Hurda 0", 20, PAPER)
	h.add_child(lbl_scrap)
	root.add_child(top)
	btn_sound = _button("Ses: açık", 14)
	btn_sound.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	btn_sound.position = Vector2(-130, 12)
	btn_sound.custom_minimum_size = Vector2(116, 40)
	btn_sound.pressed.connect(func():
		game.sfx.muted = not game.sfx.muted
		game.sfx.ambience(not game.sfx.muted, -24.0)
		btn_sound.text = "Ses: kapalı" if game.sfx.muted else "Ses: açık")
	root.add_child(btn_sound)
	top.visible = false
	btn_sound.visible = false


func set_top(phase: String) -> void:
	lbl_phase.text = phase
	lbl_scrap.text = "Hurda %d" % int(game.state["scrap"])


# ------------------------------------------------------------------ gece
func _build_night() -> void:
	night_box = Control.new()
	night_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	night_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(night_box)
	var bl := PanelContainer.new()
	bl.add_theme_stylebox_override("panel", _sb(Color(0.04, 0.04, 0.04, 0.6), Color(0.8, 0.65, 0.4, 0.3), 6, 1, 12))
	bl.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	bl.position = Vector2(14, -128)
	bl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 5)
	bl.add_child(v)
	var r1 := HBoxContainer.new()
	r1.add_child(_label("KAHRAMAN", 13, Color(0.85, 0.8, 0.7)))
	hp_bar = _bar(Color(0.75, 0.16, 0.12), 190, 14)
	r1.add_child(hp_bar)
	v.add_child(r1)
	var r2 := HBoxContainer.new()
	r2.add_child(_label("SİPER      ", 13, Color(0.85, 0.8, 0.7)))
	bar_bar = _bar(Color(0.72, 0.58, 0.3), 190, 14)
	r2.add_child(bar_bar)
	v.add_child(r2)
	var r3 := HBoxContainer.new()
	r3.add_theme_constant_override("separation", 14)
	lbl_ammo = _label("30 / 30", 22, PAPER)
	r3.add_child(lbl_ammo)
	reload_bar = _bar(AMBER, 90, 6)
	reload_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	r3.add_child(reload_bar)
	v.add_child(r3)
	night_box.add_child(bl)
	var tr := PanelContainer.new()
	tr.add_theme_stylebox_override("panel", _sb(Color(0.04, 0.04, 0.04, 0.55), Color(0, 0, 0, 0), 6, 0, 12))
	tr.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tr.position = Vector2(-330, 12)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tv := HBoxContainer.new()
	tv.add_theme_constant_override("separation", 16)
	tr.add_child(tv)
	lbl_left = _label("Kalan 0", 18, Color(1, 0.6, 0.5))
	tv.add_child(lbl_left)
	lbl_kills = _label("Leş 0", 18, PAPER)
	tv.add_child(lbl_kills)
	night_box.add_child(tr)
	var br := HBoxContainer.new()
	br.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	br.position = Vector2(-330, -86)
	br.add_theme_constant_override("separation", 12)
	btn_gren = _button("El bombası 0", 16)
	btn_gren.custom_minimum_size = Vector2(150, 64)
	btn_gren.pressed.connect(func(): game.front.use_skill("grenade"))
	br.add_child(btn_gren)
	btn_molo = _button("Molotof 0", 16)
	btn_molo.custom_minimum_size = Vector2(150, 64)
	btn_molo.pressed.connect(func(): game.front.use_skill("molotov"))
	br.add_child(btn_molo)
	night_box.add_child(br)
	hint = _label("", 18, AMBER)
	hint.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	hint.position = Vector2(-300, -140)
	hint.custom_minimum_size = Vector2(600, 30)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	night_box.add_child(hint)
	night_box.visible = false


func update_night(f) -> void:
	if f.hero:
		hp_bar.value = clampf(f.hero.hp / f.hero.max_hp, 0.0, 1.0)
	bar_bar.value = f.bar.total_frac()
	if f.reload_t > 0.0:
		lbl_ammo.text = "Değiştiriliyor"
		reload_bar.visible = true
		reload_bar.value = 1.0 - f.reload_t / f.hero_stats["reload"]
	else:
		lbl_ammo.text = "%d / %d" % [f.ammo, f.hero_stats["mag"]]
		reload_bar.visible = false
	lbl_left.text = "Kalan %d" % f.remaining()
	lbl_kills.text = "Leş %d" % f.stats["kills"]
	lbl_scrap.text = "Hurda %d  (+%d)" % [int(game.state["scrap"]), f.stats["scrap"]]
	btn_gren.text = "El bombası %d" % f.grenades
	btn_molo.text = "Molotof %d" % f.molotovs
	btn_gren.disabled = f.grenades <= 0
	btn_molo.disabled = f.molotovs <= 0
	btn_gren.visible = game.lv("el_bombasi") > 0
	btn_molo.visible = game.lv("molotof") > 0
	hurt_a = maxf(0.0, hurt_a - get_process_delta_time() * 1.5)
	var a := hurt_a
	if f.hero and f.hero.hp / f.hero.max_hp < 0.3:
		a = maxf(a, 0.35 + 0.1 * sin(Time.get_ticks_msec() * 0.006))
	(hurt.material as ShaderMaterial).set_shader_parameter("a", a)


func set_skill_mode(m: String) -> void:
	hint.text = "" if m == "" else ("El bombası: hedefe dokun" if m == "grenade" else "Molotof: hedefe dokun")
	btn_gren.modulate = Color(1.4, 1.2, 0.8) if m == "grenade" else Color.WHITE
	btn_molo.modulate = Color(1.4, 1.2, 0.8) if m == "molotov" else Color.WHITE


func hurt_flash() -> void:
	hurt_a = 0.8


func show_night(n: int) -> void:
	_hide_all()
	top.visible = true
	btn_sound.visible = true
	night_box.visible = true
	set_top("GECE %d" % n)
	set_skill_mode("")
	var title := "GECE %d" % n
	if game.state.get("final", false):
		title = "SON GECE"
	_banner(title, "Nişangâhı sürükle: kahraman çemberdekilere ateş eder." if n == 1 else "Siperi tut. Sabaha az kaldı.")


# ------------------------------------------------------------------ gündüz
func _build_day() -> void:
	day_box = Control.new()
	day_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	day_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(day_box)
	btn_night = _button("GECEYE HAZIRLAN", 22, true)
	btn_night.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	btn_night.position = Vector2(-300, -84)
	btn_night.custom_minimum_size = Vector2(284, 68)
	btn_night.pressed.connect(func(): game.start_night())
	day_box.add_child(btn_night)
	var bl := PanelContainer.new()
	bl.add_theme_stylebox_override("panel", _sb(Color(0.05, 0.05, 0.05, 0.62), Color(0.8, 0.65, 0.4, 0.3), 6, 1, 12))
	bl.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	bl.position = Vector2(14, -96)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	bl.add_child(h)
	lbl_dayinfo = _label("", 16, PAPER)
	h.add_child(lbl_dayinfo)
	btn_repair = _button("Siperi onar", 15)
	btn_repair.custom_minimum_size = Vector2(0, 48)
	btn_repair.pressed.connect(func(): game.repair())
	h.add_child(btn_repair)
	day_box.add_child(bl)
	day_box.visible = false


func show_day() -> void:
	_hide_all()
	top.visible = true
	btn_sound.visible = true
	day_box.visible = true
	refresh_day()


func refresh_day() -> void:
	set_top("GÜN %d" % int(game.state["night"]))
	var men: int = game.state["men"].size()
	lbl_dayinfo.text = "Adamlar %d/%d   Siper %%%d   Lokomotif %d/5" % [men, game.capacity(), int(round(game.bar_frac() * 100)), game.lv("lokomotif")]
	var c: int = game.repair_cost()
	btn_repair.visible = c > 0
	btn_repair.text = "Siperi onar (%d)" % c
	btn_repair.disabled = c > game.state["scrap"]
	btn_night.text = "SON GECE" if game.lv("lokomotif") >= 5 else "GECE %d'E HAZIRLAN" % int(game.state["night"])
	if panel.visible:
		_fill_panel(panel_id)


# ------------------------------------------------------------------ bina paneli
func _build_panel() -> void:
	panel = PanelContainer.new()
	panel.add_theme_stylebox_override("panel", _sb(Color(0.07, 0.065, 0.06, 0.95), Color(0.85, 0.68, 0.38, 0.75), 8, 2, 18))
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(760, 560)
	panel.position = Vector2(-380, -280)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	panel.add_child(v)
	var hh := HBoxContainer.new()
	panel_title = _label("", 28, AMBER)
	panel_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hh.add_child(panel_title)
	var close := _button("Kapat", 16)
	close.custom_minimum_size = Vector2(110, 44)
	close.pressed.connect(close_panel)
	hh.add_child(close)
	v.add_child(hh)
	panel_desc = _label("", 15, Color(0.8, 0.76, 0.68))
	panel_desc.autowrap_mode = TextServer.AUTOWRAP_WORD
	v.add_child(panel_desc)
	var sep := HSeparator.new()
	v.add_child(sep)
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel_body = VBoxContainer.new()
	panel_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel_body.add_theme_constant_override("separation", 6)
	sc.add_child(panel_body)
	v.add_child(sc)
	panel.visible = false
	root.add_child(panel)


func panel_open() -> bool:
	return panel.visible or screen.visible


func open_building(id: String) -> void:
	panel_id = id
	_fill_panel(id)
	panel.visible = true
	panel.scale = Vector2(0.94, 0.94)
	panel.pivot_offset = panel.size / 2
	panel.modulate.a = 0.0
	var tw := panel.create_tween().set_parallel(true)
	tw.tween_property(panel, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(panel, "modulate:a", 1.0, 0.12)


func close_panel() -> void:
	panel.visible = false


func _fill_panel(id: String) -> void:
	var D = game.data
	panel_title.text = D.BUILDINGS[id]["name"].to_upper()
	panel_desc.text = D.BUILDINGS[id]["desc"]
	for c in panel_body.get_children():
		c.queue_free()
	if id == "kogus":
		var men: Array = game.state["men"]
		panel_body.add_child(_label("Mevzideki adamlar: %d / %d yatak. Her sabah boş yatağa yeni bir sağ kalan gelir." % [men.size(), game.capacity()], 15, PAPER))
	if id == "lokomotif":
		var lv: int = game.lv("lokomotif")
		var s := ""
		for i in 5:
			s += ("✔ " if i < lv else "□ ") + D.STAGE_NAMES[i] + "    "
		panel_body.add_child(_label(s, 16, PAPER))
		if lv >= 5:
			var go := _button("SON TREN: ANADOLU'YA KALKIŞ  (son gece)", 20, true)
			go.custom_minimum_size = Vector2(0, 60)
			go.pressed.connect(func():
				close_panel()
				game.start_night())
			panel_body.add_child(go)
	if id == "atolye":
		var tier: int = game.lv("siper")
		panel_body.add_child(_label("Şu anki siper: %s — %s" % [D.TIERS[tier]["name"], D.TIERS[tier]["desc"]], 15, PAPER))
	var group := ""
	for uid in D.UPGRADES:
		var u: Dictionary = D.UPGRADES[uid]
		if u["b"] != id:
			continue
		if u["g"] != group and id == "atolye":
			group = u["g"]
			var gl := _label(group.to_upper(), 14, AMBER)
			panel_body.add_child(gl)
		panel_body.add_child(_upgrade_row(uid, u))


func _upgrade_row(uid: String, u: Dictionary) -> Control:
	var row := PanelContainer.new()
	row.add_theme_stylebox_override("panel", _sb(Color(0.12, 0.11, 0.1, 0.9), Color(1, 1, 1, 0.06), 5, 1, 10))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	row.add_child(h)
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 0)
	h.add_child(v)
	var lv: int = game.lv(uid)
	var name: String = u["name"]
	if uid == "siper" and lv < u["max"]:
		name += " → " + game.data.TIERS[lv + 1]["name"]
	if uid == "lokomotif" and lv < u["max"]:
		name += ": " + game.data.STAGE_NAMES[lv]
	v.add_child(_label(name, 18, PAPER))
	var d := _label(u["desc"], 13, Color(0.72, 0.68, 0.6))
	d.autowrap_mode = TextServer.AUTOWRAP_WORD
	d.custom_minimum_size = Vector2(380, 0)
	v.add_child(d)
	var pips := ""
	for i in u["max"]:
		pips += "■" if i < lv else "□"
	h.add_child(_label(pips, 16, AMBER))
	var cost: int = game.data.cost_of(uid, lv)
	var locked: bool = u.has("need") and game.lv(u["need"]) <= 0
	var b := _button("ÖNCE YUVA" if locked else ("EN ÜST" if cost < 0 else "%d hurda" % cost), 16, not locked and cost >= 0 and cost <= game.state["scrap"])
	b.custom_minimum_size = Vector2(130, 48)
	b.disabled = locked or cost < 0 or cost > game.state["scrap"]
	b.pressed.connect(func(): game.buy(uid))
	h.add_child(b)
	return row


# ------------------------------------------------------------------ tam ekranlar
func _hide_all() -> void:
	night_box.visible = false
	day_box.visible = false
	panel.visible = false
	screen.visible = false
	for c in screen.get_children():
		c.queue_free()


func _screen_box(dim := 0.72) -> VBoxContainer:
	for c in screen.get_children():
		c.queue_free()
	screen.visible = true
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0, 0, 0, dim)
	screen.add_child(bg)
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(cc)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	cc.add_child(v)
	screen.modulate.a = 0.0
	screen.create_tween().tween_property(screen, "modulate:a", 1.0, 0.4)
	return v


func _center(l: Label) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l


func show_title(has_save: bool) -> void:
	_hide_all()
	top.visible = false
	btn_sound.visible = false
	var v := _screen_box(0.45)
	v.add_child(_center(_label("SON TREN", 64, AMBER)))
	v.add_child(_center(_label("HAYDARPAŞA", 34, PAPER)))
	var sub := _center(_label("İstanbul düştü. Garda son bir lokomotif ve bir avuç insan kaldı.\nGece siperi tut, gündüz trenleri ve atölyeyi onar. Tren hazır olunca Anadolu'ya kalkacağız.", 16, Color(0.85, 0.8, 0.72)))
	v.add_child(sub)
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 16)
	if has_save:
		var c := _button("DEVAM ET", 22, true)
		c.custom_minimum_size = Vector2(220, 64)
		c.pressed.connect(func(): game.continue_game())
		h.add_child(c)
	var n := _button("YENİ OYUN", 22, not has_save)
	n.custom_minimum_size = Vector2(220, 64)
	n.pressed.connect(func(): game.new_game())
	h.add_child(n)
	v.add_child(h)


func show_results(n: int, st: Dictionary, extra: Array) -> void:
	_hide_all()
	top.visible = true
	set_top("ŞAFAK")
	var v := _screen_box(0.55)
	v.add_child(_center(_label("GECE %d ATLATILDI" % n, 44, AMBER)))
	var acc: float = 0.0 if st["shots"] == 0 else float(st["hits"]) / st["shots"]
	var lines := "Leş: %d     Toplanan hurda: %d\nEn uzun seri: %d     İsabet: %%%d\nSiper sağlamlığı: %%%d" % [st["kills"], st["scrap"], st.get("combo", 0), int(acc * 100), int(st.get("bar", 1.0) * 100)]
	v.add_child(_center(_label(lines, 20, PAPER)))
	for e in extra:
		v.add_child(_center(_label(e, 17, Color(1, 0.7, 0.55))))
	var b := _button("GÜNDÜZE GEÇ", 22, true)
	b.custom_minimum_size = Vector2(260, 64)
	b.pressed.connect(func(): game.go_day())
	var cc := CenterContainer.new()
	cc.add_child(b)
	v.add_child(cc)


func show_gameover(n: int) -> void:
	_hide_all()
	var v := _screen_box(0.78)
	v.add_child(_center(_label("HAYDARPAŞA DÜŞTÜ", 50, Color(0.9, 0.3, 0.25))))
	v.add_child(_center(_label("Kahraman %d. gecede hattı tutamadı." % n, 20, PAPER)))
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 16)
	var r := _button("GÜNDÜZE DÖN, TEKRAR DENE", 20, true)
	r.custom_minimum_size = Vector2(320, 64)
	r.pressed.connect(func(): game.continue_game())
	h.add_child(r)
	var n2 := _button("YENİ OYUN", 20)
	n2.custom_minimum_size = Vector2(200, 64)
	n2.pressed.connect(func(): game.new_game())
	h.add_child(n2)
	v.add_child(h)


func show_win(n: int, kills: int) -> void:
	_hide_all()
	var v := _screen_box(0.6)
	v.add_child(_center(_label("SON TREN KALKTI", 56, AMBER)))
	v.add_child(_center(_label("Lokomotif düdük çaldı; vagonlar sarsılarak Haydarpaşa'dan ayrıldı.\n%d gece, %d leş. Anadolu'ya giden yol açık." % [n, kills], 20, PAPER)))
	var b := _button("YENİ OYUN", 22, true)
	b.custom_minimum_size = Vector2(240, 64)
	b.pressed.connect(func(): game.new_game())
	var cc := CenterContainer.new()
	cc.add_child(b)
	v.add_child(cc)


# ------------------------------------------------------------------ bildirimler
func toast(text: String, col := PAPER, dur := 2.2) -> void:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _sb(Color(0.05, 0.05, 0.05, 0.75), Color(col.r, col.g, col.b, 0.5), 5, 1, 12))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var l := _center(_label(text, 17, col))
	p.add_child(l)
	toasts.add_child(p)
	var tw := p.create_tween()
	tw.tween_interval(dur)
	tw.tween_property(p, "modulate:a", 0.0, 0.4)
	tw.tween_callback(p.queue_free)
	while toasts.get_child_count() > 4:
		toasts.get_child(0).free()


func _banner(title: String, sub: String) -> void:
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.position = Vector2(-400, -120)
	v.custom_minimum_size = Vector2(800, 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(_center(_label(title, 54, AMBER)))
	v.add_child(_center(_label(sub, 18, PAPER)))
	root.add_child(v)
	v.modulate.a = 0.0
	var tw := v.create_tween()
	tw.tween_property(v, "modulate:a", 1.0, 0.6)
	tw.tween_interval(2.2)
	tw.tween_property(v, "modulate:a", 0.0, 0.8)
	tw.tween_callback(v.queue_free)


func fade_through(col: Color, mid: Callable, dur := 0.8) -> void:
	fade_rect.color = Color(col.r, col.g, col.b, 0.0)
	fade_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	var tw := fade_rect.create_tween()
	tw.tween_property(fade_rect, "color:a", 1.0, dur * 0.5)
	tw.tween_callback(mid)
	tw.tween_property(fade_rect, "color:a", 0.0, dur * 0.5)
	tw.tween_callback(func(): fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE)
