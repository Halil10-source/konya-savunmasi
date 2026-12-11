## Arayüz: üst bilgi çubuğu, silah düğmeleri, gündüz paneli, başlangıç ve bitiş ekranları.
extends CanvasLayer

const Data = preload("res://scripts/data.gd")

var game
var root: Control
var top_panel: PanelContainer
var night_label: Label
var camp_bar: ProgressBar
var fuel_bar: ProgressBar
var fuel_label: Label
var res_label: Label
var weapon_panel: VBoxContainer
var weapon_buttons := {}
var reload_btn: Button
var ammo_label: Label
var msg_label: Label
var msg_time := 0.0
var day_panel: PanelContainer
var day_title: Label
var day_sub: Label
var day_log: Label
var action_buttons := {}
var assign_labels: Array = []
var free_label: Label
var shop_buttons := {}
var start_btn: Button
var final_btn: Button
var end_panel: PanelContainer
var end_title: Label
var end_text: Label
var intro_panel: PanelContainer
var log_lines: Array = []


func setup(g) -> void:
	game = g
	layer = 10
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = _make_theme()
	add_child(root)
	_build_top_bar()
	_build_weapons()
	_build_message()
	_build_day_panel()
	_build_end_panel()
	_build_intro()
	day_panel.visible = false
	end_panel.visible = false
	intro_panel.visible = false
	top_panel.visible = false
	weapon_panel.visible = false


# ------------------------------------------------------------ görünüm

func _box(bg: Color, border: Color, radius := 6, margin := 8.0) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(radius)
	sb.set_content_margin_all(margin)
	return sb


func _make_theme() -> Theme:
	var t := Theme.new()
	t.default_font_size = 18
	var edge := Color(0.6, 0.48, 0.3)
	t.set_stylebox("normal", "Button", _box(Color(0.24, 0.2, 0.15), edge))
	t.set_stylebox("hover", "Button", _box(Color(0.33, 0.27, 0.19), edge))
	t.set_stylebox("pressed", "Button", _box(Color(0.48, 0.36, 0.2), edge))
	t.set_stylebox("disabled", "Button", _box(Color(0.14, 0.14, 0.14), Color(0.3, 0.3, 0.3)))
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_color("font_color", "Button", Color(0.96, 0.91, 0.8))
	t.set_color("font_hover_color", "Button", Color(1, 0.96, 0.86))
	t.set_color("font_pressed_color", "Button", Color(1, 1, 1))
	t.set_color("font_disabled_color", "Button", Color(0.5, 0.5, 0.5))
	t.set_stylebox("panel", "PanelContainer", _box(Color(0.06, 0.06, 0.07, 0.93), Color(0.42, 0.34, 0.22), 10, 16))
	t.set_color("font_color", "Label", Color(0.94, 0.91, 0.85))
	t.set_stylebox("background", "ProgressBar", _box(Color(0, 0, 0, 0.6), Color(0.3, 0.3, 0.3), 4, 0))
	t.set_stylebox("fill", "ProgressBar", _box(Color(0.8, 0.3, 0.2), Color(0, 0, 0, 0), 4, 0))
	return t


func _label(text: String, size := 18, color := Color(0.94, 0.91, 0.85)) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _button(text: String, cb: Callable, min_w := 0.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(min_w, 44)
	b.pressed.connect(cb)
	return b


func _bar(color: Color, w: float) -> ProgressBar:
	var pb := ProgressBar.new()
	pb.custom_minimum_size = Vector2(w, 16)
	pb.show_percentage = false
	pb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fill := _box(color, Color(0, 0, 0, 0), 4, 0)
	pb.add_theme_stylebox_override("fill", fill)
	return pb


func _center(c: Control) -> void:
	c.set_anchors_preset(Control.PRESET_CENTER)
	c.grow_horizontal = Control.GROW_DIRECTION_BOTH
	c.grow_vertical = Control.GROW_DIRECTION_BOTH


# ------------------------------------------------------------ üst çubuk ve silahlar

func _build_top_bar() -> void:
	top_panel = PanelContainer.new()
	top_panel.add_theme_stylebox_override("panel", _box(Color(0.05, 0.05, 0.06, 0.78), Color(0, 0, 0, 0), 0, 8))
	top_panel.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(top_panel)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 18)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_panel.add_child(h)
	night_label = _label("", 20, Color(1, 0.85, 0.55))
	h.add_child(night_label)
	h.add_child(_label("Kamp", 16))
	camp_bar = _bar(Color(0.8, 0.3, 0.22), 150)
	camp_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(camp_bar)
	fuel_label = _label("", 16)
	h.add_child(fuel_label)
	fuel_bar = _bar(Color(0.95, 0.7, 0.2), 150)
	fuel_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(fuel_bar)
	res_label = _label("", 16)
	h.add_child(res_label)


func _build_weapons() -> void:
	weapon_panel = VBoxContainer.new()
	weapon_panel.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	weapon_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	weapon_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	weapon_panel.offset_right = -14
	weapon_panel.offset_bottom = -14
	weapon_panel.add_theme_constant_override("separation", 6)
	root.add_child(weapon_panel)
	ammo_label = _label("", 18, Color(1, 0.92, 0.7))
	ammo_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	weapon_panel.add_child(ammo_label)
	for id in Data.WEAPON_ORDER:
		var b := _button("", game.switch_weapon.bind(id), 210)
		b.custom_minimum_size.y = 50
		weapon_panel.add_child(b)
		weapon_buttons[id] = b
	reload_btn = _button("Şarjör değiştir (R)", game.start_reload, 210)
	reload_btn.custom_minimum_size.y = 50
	weapon_panel.add_child(reload_btn)


func _build_message() -> void:
	msg_label = _label("", 24, Color(1, 0.9, 0.6))
	msg_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	msg_label.grow_horizontal = Control.GROW_DIRECTION_BOTH
	msg_label.offset_top = 62
	msg_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	msg_label.add_theme_color_override("font_outline_color", Color(0, 0, 0))
	msg_label.add_theme_constant_override("outline_size", 6)
	root.add_child(msg_label)


func flash(text: String, secs := 2.5, color := Color(1, 0.9, 0.6)) -> void:
	msg_label.text = text
	msg_label.add_theme_color_override("font_color", color)
	msg_time = secs


# ------------------------------------------------------------ gündüz paneli

func _build_day_panel() -> void:
	day_panel = PanelContainer.new()
	_center(day_panel)
	root.add_child(day_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	day_panel.add_child(v)
	day_title = _label("", 26, Color(1, 0.85, 0.55))
	v.add_child(day_title)
	day_sub = _label("", 15, Color(0.8, 0.78, 0.72))
	v.add_child(day_sub)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 26)
	v.add_child(cols)

	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 3)
	cols.add_child(left)
	left.add_child(_label("Gündüz görevleri", 19, Color(1, 0.8, 0.5)))
	for a in Data.ACTIONS:
		var b := _button("", game.do_action.bind(a["id"]), 400)
		b.custom_minimum_size.y = 40
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		left.add_child(b)
		action_buttons[a["id"]] = b
		left.add_child(_label("   " + a["desc"], 13, Color(0.68, 0.66, 0.6)))

	var right := VBoxContainer.new()
	right.add_theme_constant_override("separation", 6)
	cols.add_child(right)
	right.add_child(_label("Savunma ekibi", 19, Color(1, 0.8, 0.5)))
	for i in Data.POINTS.size():
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 6)
		var l := _label("", 16)
		l.custom_minimum_size = Vector2(250, 0)
		h.add_child(l)
		assign_labels.append(l)
		var minus := _button("−", game.assign.bind(i, -1), 44)
		var plus := _button("+", game.assign.bind(i, 1), 44)
		h.add_child(minus)
		h.add_child(plus)
		right.add_child(h)
	free_label = _label("", 15, Color(0.75, 0.73, 0.68))
	right.add_child(free_label)
	right.add_child(_label("Atölye", 19, Color(1, 0.8, 0.5)))
	for id in ["pompali", "tufek"]:
		var b := _button("", game.buy.bind(id), 360)
		right.add_child(b)
		shop_buttons[id] = b
	var f := _button("", game.buy.bind("fortify"), 360)
	right.add_child(f)
	shop_buttons["fortify"] = f

	day_log = _label("", 15, Color(0.85, 0.95, 0.8))
	day_log.custom_minimum_size = Vector2(0, 66)
	v.add_child(day_log)
	var bottom := HBoxContainer.new()
	bottom.add_theme_constant_override("separation", 12)
	bottom.alignment = BoxContainer.ALIGNMENT_END
	v.add_child(bottom)
	final_btn = _button("", game.start_night.bind(true), 330)
	final_btn.add_theme_color_override("font_color", Color(1, 0.85, 0.4))
	bottom.add_child(final_btn)
	start_btn = _button("", game.start_night.bind(false), 260)
	bottom.add_child(start_btn)


func add_log(text: String) -> void:
	log_lines.append(text)
	while log_lines.size() > 3:
		log_lines.pop_front()
	day_log.text = "\n".join(log_lines)


func show_day(first: bool) -> void:
	intro_panel.visible = false
	top_panel.visible = true
	weapon_panel.visible = false
	day_panel.visible = true
	if first:
		add_log("Tepeye barikat kurduk. Gece gelmeden hazırlan.")
	refresh_day()


func refresh_day() -> void:
	day_title.text = "GÜN %d  ·  Kalan saat: %d / %d" % [game.current_night(), game.hours_left, Data.DAY_HOURS]
	if game.can_leave():
		day_sub.text = "Yeterli benzin var! İstersen son geceyi başlat; sabaha kadar dayanırsan Konya'dan çıkıyoruz."
	else:
		day_sub.text = "Konya'dan çıkmak için %d L benzin lazım. Şu an: %d L." % [int(Data.FUEL_TARGET), int(game.fuel)]
	for a in Data.ACTIONS:
		var b: Button = action_buttons[a["id"]]
		b.text = "%s  ·  %d saat" % [a["name"], a["hours"]]
		var ok: bool = game.hours_left >= int(a["hours"])
		if a["id"] == "repair":
			ok = ok and game.scrap >= Data.REPAIR_COST
		if a["id"] == "meal":
			ok = ok and not game.meal_used_today
		b.disabled = not ok
	for i in game.points.size():
		var p = game.points[i]
		assign_labels[i].text = "%s: %d kişi · barikat %%%d" % [p.point_name, p.survivors, int(100.0 * p.hp / p.max_hp)]
	free_label.text = "Toplam ekip: %d  ·  Boşta: %d" % [game.survivors_total, game.survivors_total - game.assigned_count()]
	for id in ["pompali", "tufek"]:
		var w: Dictionary = Data.WEAPONS[id]
		var b: Button = shop_buttons[id]
		if game.owned[id]:
			b.text = "%s  ·  alındı" % w["name"]
			b.disabled = true
		else:
			b.text = "%s al  ·  %d malzeme" % [w["name"], w["cost"]]
			b.disabled = game.scrap < int(w["cost"])
	shop_buttons["fortify"].text = "Barikatları güçlendir (+%d)  ·  %d malzeme" % [int(Data.FORTIFY_AMOUNT), Data.FORTIFY_COST]
	shop_buttons["fortify"].disabled = game.scrap < Data.FORTIFY_COST
	start_btn.text = "Geceyi başlat (Gece %d)" % game.current_night()
	final_btn.text = "SON GECE: Konya'dan çıkış"
	final_btn.visible = game.can_leave()


# ------------------------------------------------------------ gece

func show_night() -> void:
	day_panel.visible = false
	weapon_panel.visible = true
	top_panel.visible = true


func _process(delta: float) -> void:
	if msg_time > 0.0:
		msg_time -= delta
		msg_label.modulate.a = clampf(msg_time, 0.0, 1.0)
	if game == null:
		return
	if game.phase == game.Phase.NIGHT:
		var title := "SON GECE" if game.final_night else "GECE %d" % game.current_night()
		night_label.text = "%s · Zombi: %d" % [title, game.zombies_left()]
	elif game.phase == game.Phase.DAY:
		night_label.text = "GÜN %d" % game.current_night()
	camp_bar.max_value = Data.CAMP_MAX_HP
	camp_bar.value = game.camp_hp
	fuel_bar.max_value = Data.FUEL_TARGET
	fuel_bar.value = game.fuel
	fuel_label.text = "Benzin %d/%d L" % [int(game.fuel), int(Data.FUEL_TARGET)]
	res_label.text = "Cephane %d  ·  Malzeme %d  ·  Ekip %d" % [game.ammo, game.scrap, game.survivors_total]
	if weapon_panel.visible:
		for id in Data.WEAPON_ORDER:
			var w: Dictionary = Data.WEAPONS[id]
			var b: Button = weapon_buttons[id]
			var key := Data.WEAPON_ORDER.find(id) + 1
			if game.owned[id]:
				b.text = "%d · %s" % [key, w["name"]]
				b.disabled = false
				b.modulate = Color(1, 1, 1) if game.current_weapon == id else Color(0.65, 0.65, 0.65)
			else:
				b.text = "%d · %s (kilitli)" % [key, w["name"]]
				b.disabled = true
				b.modulate = Color(1, 1, 1)
		var cw: Dictionary = Data.WEAPONS[game.current_weapon]
		var reserve := "∞" if cw["infinite"] else str(game.ammo)
		if game.reloading > 0.0:
			ammo_label.text = "Dolduruluyor..."
		else:
			ammo_label.text = "%s  %d/%d  |  %s" % [cw["name"], game.mag[game.current_weapon], cw["mag"], reserve]


# ------------------------------------------------------------ başlangıç / bitiş

func _build_end_panel() -> void:
	end_panel = PanelContainer.new()
	_center(end_panel)
	root.add_child(end_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	end_panel.add_child(v)
	end_title = _label("", 34)
	end_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(end_title)
	end_text = _label("", 18)
	end_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_text.custom_minimum_size = Vector2(560, 0)
	end_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(end_text)
	var b := _button("Yeniden oyna", game.restart, 240)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(b)


func show_end(won: bool) -> void:
	day_panel.visible = false
	weapon_panel.visible = false
	end_panel.visible = true
	if won:
		end_title.text = "KONYA'DAN ÇIKTINIZ!"
		end_title.add_theme_color_override("font_color", Color(1, 0.85, 0.4))
		end_text.text = "%d gece boyunca Alaaddin Tepesi'ni savundunuz ve %d zombi öldürdünüz.\nDepolar dolu, konvoy yola çıkıyor.\n\nSıradaki şehir: %s (yakında)" % [
			game.nights_done, game.kills, Data.NEXT_CITY]
	else:
		end_title.text = "KAMP DÜŞTÜ"
		end_title.add_theme_color_override("font_color", Color(1, 0.4, 0.3))
		end_text.text = "%d gece dayandınız, %d zombi öldürdünüz.\nBarikatları güçlendirmeyi ve ekibi dengeli dağıtmayı dene." % [
			game.nights_done, game.kills]


func _build_intro() -> void:
	intro_panel = PanelContainer.new()
	_center(intro_panel)
	root.add_child(intro_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	intro_panel.add_child(v)
	var t := _label("KONYA SAVUNMASI", 40, Color(1, 0.85, 0.5))
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(t)
	var s := _label("Alaaddin Tepesi", 20, Color(0.85, 0.8, 0.7))
	s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(s)
	var body := _label("Salgın Konya'yı sardı. Küçük ekibin şehrin ortasındaki tepeye sığındı.\n" +
		"Konvoyla şehirden çıkmak için %d L benzin lazım.\n\n" % int(Data.FUEL_TARGET) +
		"GÜNDÜZ: Saatlerini benzin, cephane ve malzeme aramaya harca; ekibi üç barikata dağıt.\n" +
		"GECE: Zombilere dokunarak ateş et. Ekip barikatlardan kendiliğinden ateş eder.\n" +
		"Barikat yıkılırsa zombiler kampa yürür. Kamp düşerse oyun biter.\n\n" +
		"Bilgisayarda: tıkla = ateş, 1/2/3 = silah, R = şarjör.", 17)
	body.custom_minimum_size = Vector2(640, 0)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(body)
	var b := _button("Başla", game.start_game, 220)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size.y = 54
	v.add_child(b)


func show_intro() -> void:
	intro_panel.visible = true
