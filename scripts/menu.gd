## Duraklatma, ayarlar, zorluk seçimi ve onay sayfaları. Açıkken oyun durur; geri tuşu bir önceki sayfaya döner.
extends Control

const Lang = preload("res://scripts/lang.gd")
var hud
var game
var pages: Array = []            # açık sayfalar (Callable), en sondaki görünür
var body: VBoxContainer
var plate: PanelContainer
var first := 0                   # yeni oyunun ilk durağı (story.ROUTE sırası)


func setup(p_hud) -> void:
	hud = p_hud
	game = hud.game
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0, 0, 0, 0.72)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dim)
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(cc)
	plate = hud._plate("plate", 24)
	(plate.get_theme_stylebox("panel") as StyleBoxTexture).modulate_color = Color(0.62, 0.6, 0.58)
	cc.add_child(plate)
	visible = false


## Dil değişince açık sayfa yeniden kurulur.
func redraw() -> void:
	if not pages.is_empty():
		_draw_page()


func is_open() -> bool:
	return visible


func open(page: Callable) -> void:
	pages = [page]
	_draw_page()


func push(page: Callable) -> void:
	pages.append(page)
	_draw_page()


func back() -> void:
	pages.pop_back()
	if pages.is_empty():
		close()
	else:
		_draw_page()


func close() -> void:
	pages.clear()
	visible = false
	get_tree().paused = false


func _draw_page() -> void:
	visible = true
	get_tree().paused = true
	if body:
		plate.remove_child(body)
		body.queue_free()
	body = VBoxContainer.new()
	body.add_theme_constant_override("separation", 10)
	plate.add_child(body)
	plate.custom_minimum_size = Vector2(0, 0)
	pages[-1].call()
	plate.reset_size()


func _title(t: String, col = null) -> void:
	body.add_child(hud._center(hud._label(t, 36, hud.AMBER if col == null else col, "head")))
	body.add_child(hud._hazard(8))


func _wide(text: String, kind: String, icon: String, cb: Callable) -> Button:
	var b: Button = hud._button(text, 21, kind, icon)
	b.custom_minimum_size = Vector2(380, 62)
	b.pressed.connect(cb)
	body.add_child(b)
	return b


# ------------------------------------------------------------------ sayfalar
func pause_page() -> void:
	_title("DURAKLATILDI")
	if game.endless.on():
		_endless_pause()
		return
	var night: bool = game.mode == "night"
	body.add_child(hud._center(hud._label("Yol %d/%d · %s" % [game.front.ride.k + 1, game.front.ride.legs().size(), game.data.DIFFS[game.difficulty()]["name"]] if night and game.front.ride.on else "Gece %d · %s" % [game.day_n(), game.data.DIFFS[game.difficulty()]["name"]] if night else "Gün %d · %s" % [game.day_n(), game.data.DIFFS[game.difficulty()]["name"]], 17, hud.DIM, "bold")))
	_wide("DEVAM ET", "primary", "check", close)
	_wide("AYARLAR", "normal", "gear", func(): push(settings_page))
	if night and game.front.ride.on:
		_wide("BAŞTAN DENE", "normal", "train", func(): push(confirm_page.bind("BAŞTAN DENE", "Yolun bu bölümü baştan başlar.", "BAŞTAN BAŞLA", func():
			close()
			game.leave_night())))
	elif night:
		_wide("GECEYİ BIRAK", "normal", "sun", func(): push(confirm_page.bind("GECEYİ BIRAK", "Bu gecenin ilerlemesi silinir, akşamüstüne dönersin.", "GÜNDÜZE DÖN", func():
			close()
			game.leave_night())))
	_wide("ANA MENÜ", "normal", "train", func():
		if night:
			push(confirm_page.bind("ANA MENÜ", "Bu gecenin ilerlemesi silinir. Kayıt bu akşamdan devam eder.", "ANA MENÜYE DÖN", game.to_title))
		else:
			game.to_title())


func confirm_page(title: String, text: String, yes: String, cb: Callable) -> void:
	_title(title)
	var l: Label = hud._center(hud._label(text, 19, hud.PAPER))
	l.custom_minimum_size = Vector2(520, 0)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	body.add_child(l)
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 14)
	var a: Button = hud._button(yes, 20, "primary")
	a.custom_minimum_size = Vector2(250, 62)
	a.pressed.connect(cb)
	var b: Button = hud._button("VAZGEÇ", 20, "normal")
	b.custom_minimum_size = Vector2(200, 62)
	b.pressed.connect(back)
	h.add_child(a)
	h.add_child(b)
	body.add_child(h)


func settings_page() -> void:
	var p: Dictionary = game.prefs.d
	body.add_theme_constant_override("separation", 5)      # on satır ve düğme 720 satıra sığsın
	_title("AYARLAR")
	_lang_row()
	_slider("Efekt sesi", "sfx", 0.0, 1.0, func(): game.sfx.play("click", -4.0))
	_slider("Müzik", "mus", 0.0, 1.0)
	_slider("Gece parlaklığı", "light", 0.8, 1.5)
	_choice("Titreşim", ["KAPALI", "AÇIK"], int(p["vib"]), func(i): game.prefs.put("vib", i == 1); game.prefs.buzz(40))
	_choice("Görüntü", ["HIZLI", "DENGELİ", "YÜKSEK"], int(p["gfx"]), func(i): game.prefs.put("gfx", i))
	_choice("Kare hızı", ["30 (pil)", "60"], 0 if int(p["fps"]) == 30 else 1, func(i): game.prefs.put("fps", 30 if i == 0 else 60))
	_choice("Kare sayacı", ["KAPALI", "AÇIK"], int(p["show_fps"]), func(i): game.prefs.put("show_fps", i == 1))
	if not game.state.is_empty() and game.mode != "title" and not game.endless.on():
		_choice("Zorluk", game.data.DIFFS.map(func(q): return game.data.up(q["name"])), game.difficulty(), func(i): game.set_difficulty(i))
	_choice("Ekip konuşmaları", ["KAPALI", "AÇIK"], int(p.get("talk", true)), func(i): game.prefs.put("talk", i == 1); if game.front.talk: game.front.talk.toggle(i == 1))
	_choice("İpuçları", ["KAPALI", "AÇIK"], int(p["tips"]), func(i):
		if i == 1:
			game.prefs.d["learn"] = {}
		game.prefs.put("tips", i == 1))
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 14)
	var g: Button = hud._button("GİZLİLİK", 17, "normal")
	g.custom_minimum_size = Vector2(190, 56)
	g.pressed.connect(func(): push(privacy_page))
	var b: Button = hud._button("TAMAM", 21, "primary", "check")
	b.custom_minimum_size = Vector2(300, 56)
	b.pressed.connect(back)
	h.add_child(g)
	h.add_child(b)
	body.add_child(h)


## Gizlilik metni oyunun içinde de okunur (Google Play kuralı); tam metin magaza/gizlilik.html. Reklam gelince ikisi birlikte güncellenir.
func privacy_page() -> void:
	_title("GİZLİLİK")
	for t in ["Bu oyun kişisel veri toplamaz, kimseyle paylaşmaz ve internete bağlanmaz.",
			"Kaydın, ayarların ve rekorların yalnız bu telefonda durur. Oyunu kaldırırsan onlar da silinir.",
			"Telefondan istediği tek izin titreşimdir; ayarlardan kapatabilirsin.",
			"Bu sürümde reklam ve satın alma yoktur. Eklenirse bu metin ve mağazadaki gizlilik politikası güncellenir."]:
		var l: Label = hud._center(hud._label(t, 19, hud.PAPER))
		l.custom_minimum_size = Vector2(700, 0)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
		body.add_child(l)
	var b := _wide("TAMAM", "primary", "check", back)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER


## Dil seçimi başlığın sağında durur: yazılar yanlış dilde olsa da adından bulunur.
func _lang_row() -> void:
	var t: Control = body.get_child(0)
	var h := HBoxContainer.new()
	h.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	h.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	h.grow_vertical = Control.GROW_DIRECTION_BOTH
	h.add_theme_constant_override("separation", 8)
	var bs: Array = []
	for i in 2:
		var b: Button = hud._button(["TÜRKÇE", "ENGLISH"][i], 15, "normal")
		b.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		b.custom_minimum_size = Vector2(104, 42)
		bs.append(b)
		b.pressed.connect(func(): game.set_lang(["tr", "en"][i]))
		h.add_child(b)
	_mark(bs, 1 if game.prefs.Lang.en() else 0)
	t.add_child(h)


## Yeni oyun: zorluk seçimi. Kayıt varsa silineceğini söyler.
func difficulty_page() -> void:
	_title("ZORLUK SEÇ")
	if game.has_save():
		body.add_child(hud._center(hud._label("Yeni oyun eski kaydın üzerine yazılır.", 17, hud.RED, "bold")))
	first = 0
	var st: Array = game.story.starts()
	if st.size() > 1:
		_choice("Nereden başlayalım?", st.map(func(i): return game.story.start_name(i)), 0, func(k): first = st[k])
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	for i in game.data.DIFFS.size():
		var q: Dictionary = game.data.DIFFS[i]
		var b: Button = hud._button("", 20, "primary" if i == 1 else "normal")
		b.custom_minimum_size = Vector2(262, 190)
		var v := VBoxContainer.new()
		v.set_anchors_preset(Control.PRESET_FULL_RECT)
		v.offset_left = 14
		v.offset_right = -14
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(hud._center(hud._label(game.data.up(q["name"]), 28, hud.ON_TAB, "head")))
		var t: Label = hud._center(hud._label(q["desc"], 17, hud.PAPER, "bold"))
		t.autowrap_mode = TextServer.AUTOWRAP_WORD
		v.add_child(t)
		b.add_child(v)
		b.pressed.connect(func():
			close()
			if first > 0:
				game.start_at(first, i)
			else:
				game.new_game(i))
		h.add_child(b)
	body.add_child(h)
	body.add_child(hud._center(hud._label("Zorluğu sonra ayarlardan değiştirebilirsin.", 16, hud.DIM)))
	var c := _wide("VAZGEÇ", "normal", "", back)
	c.custom_minimum_size = Vector2(220, 54)
	c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER


# ------------------------------------------------------------------ sonsuz savunma, rekorlar, başarımlar
func _endless_pause() -> void:
	var fight: bool = game.mode == "night"
	body.add_child(hud._center(hud._label("Sonsuz savunma · Dalga %d · %s" % [game.endless.wave(), game.data.DIFFS[game.difficulty()]["name"]], 17, hud.DIM, "bold")))
	_wide("DEVAM ET", "primary", "check", close)
	_wide("AYARLAR", "normal", "gear", func(): push(settings_page))
	_wide("SAVUNMAYI BİTİR", "normal", "cup", func(): push(confirm_page.bind("SAVUNMAYI BİTİR", "Puanın rekor tablosuna yazılır, bu savunma kapanır.", "BİTİR", func():
		close()
		game.end_endless())))
	_wide("ANA MENÜ", "normal", "train", func():
		if fight:
			push(confirm_page.bind("ANA MENÜ", "Savunma kayıtlı. Döndüğünde %d. dalga baştan başlar." % game.endless.wave(), "ANA MENÜYE DÖN", game.to_title))
		else:
			game.to_title())


func endless_page() -> void:
	_title("SONSUZ SAVUNMA")
	var l: Label = hud._center(hud._label("Son tren kalktı, sen garda kaldın. Gündüz yok: dalgalar art arda gelir, kahraman düşene kadar sürer.\nHer dalgadan sonra sandıktan bir kart seçersin. Asıl oyunun kaydına dokunmaz.", 19, hud.PAPER))
	l.custom_minimum_size = Vector2(840, 0)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	body.add_child(l)
	if not game.career.endless_open():
		body.add_child(hud._center(hud._label("%d. geceyi atlatınca açılır. En ileri gecen: %d." % [game.endless.OPEN_NIGHT, int(game.career.d["best_night"])], 22, hud.AMBER, "headm")))
		var k := _wide("TAMAM", "primary", "check", back)
		k.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		return
	var s: Dictionary = game.endless.saved()
	if not s.is_empty():
		var r := _wide("DEVAM ET  ·  DALGA %d  ·  %s PUAN" % [int(s["night"]), hud.boards.dots(int(s.get("score", 0)))], "primary", "inf", func():
			close()
			game.endless.resume())
		r.custom_minimum_size.y = 70
		body.add_child(hud._center(hud._label("Yeni savunma, süren savunmanın yerine geçer.", 17, hud.RED, "bold")))
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 14)
	for i in game.data.DIFFS.size():
		var q: Dictionary = game.data.DIFFS[i]
		var b: Button = hud._button("", 20, "primary" if i == 1 and s.is_empty() else "normal")
		b.custom_minimum_size = Vector2(262, 118)
		var v := VBoxContainer.new()
		v.set_anchors_preset(Control.PRESET_FULL_RECT)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_theme_constant_override("separation", 0)
		v.add_child(hud._center(hud._label(game.data.up(q["name"]), 28, hud.ON_TAB, "head")))
		v.add_child(hud._center(hud._label("Puan x%s" % Lang.dec(String.num(game.endless.SCORE_K[i], 1)), 18, hud.PAPER, "bold")))
		b.add_child(v)
		b.pressed.connect(func():
			close()
			game.endless.begin(i))
		h.add_child(b)
	body.add_child(h)
	var best := int(game.career.d["best_score"])
	if best > 0:
		body.add_child(hud._center(hud._label("En iyi: %s puan, %d dalga" % [hud.boards.dots(best), int(game.career.d["best_wave"])], 19, hud.AMBER, "bold")))
	var c := _wide("VAZGEÇ", "normal", "", back)
	c.custom_minimum_size = Vector2(220, 54)
	c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER


func records_page() -> void:
	_title("REKORLAR")
	hud.boards.records(body)
	_done()


func feats_page() -> void:
	_title("BAŞARIMLAR  %d/%d" % [game.career.done_n(), game.career.FEATS.size()])
	hud.boards.feats(body)
	_done()


func _done() -> void:
	var b := _wide("TAMAM", "primary", "check", back)
	b.custom_minimum_size.y = 56
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER


# ------------------------------------------------------------------ satırlar
func _row(name: String) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	var l: Label = hud._label(name, 20, hud.PAPER, "bold")
	l.custom_minimum_size = Vector2(190, 46)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	h.add_child(l)
	body.add_child(h)
	return h


func _slider(name: String, key: String, lo: float, hi: float, done := Callable()) -> void:
	var h := _row(name)
	var s := Bar.new()
	s.custom_minimum_size = Vector2(400, 46)
	s.val = inverse_lerp(lo, hi, float(game.prefs.d[key]))
	s.col = hud.AMBER
	var pct: Label = hud._label("%%%d" % int(round(float(game.prefs.d[key]) * 100)), 19, hud.PAPER, "headm")
	pct.custom_minimum_size = Vector2(64, 0)
	pct.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.moved.connect(func(v: float):
		var x := snappedf(lerpf(lo, hi, v), 0.01)
		pct.text = "%%%d" % int(round(x * 100))
		game.prefs.d[key] = x
		game.prefs.apply())
	s.released.connect(func():
		game.prefs.save()
		if done.is_valid():
			done.call())
	h.add_child(s)
	h.add_child(pct)


func _choice(name: String, opts: Array, cur: int, cb: Callable) -> void:
	var h := _row(name)
	var bs: Array = []
	for i in opts.size():
		var b: Button = hud._button(opts[i], 17, "normal")
		b.custom_minimum_size = Vector2(476.0 / opts.size() - 12.0 * (opts.size() - 1) / opts.size(), 46)
		bs.append(b)
		b.pressed.connect(func():
			_mark(bs, i)
			cb.call(i))
		h.add_child(b)
	_mark(bs, cur)


func _mark(bs: Array, cur: int) -> void:
	for i in bs.size():
		var on := i == cur
		bs[i].add_theme_stylebox_override("normal", hud._tsb("btn_primary" if on else "btn", 10, 12))
		bs[i].add_theme_stylebox_override("hover", hud._tsb("btn_primary_hover" if on else "btn_hover", 10, 12))
		bs[i].add_theme_color_override("font_color", hud.ON_TAB if on else hud.DIM)


## Parmakla sürüklenen kalın çubuk.
class Bar extends Control:
	signal moved(v: float)
	signal released
	var val := 0.5
	var col := Color.WHITE
	var held := false

	func _gui_input(ev: InputEvent) -> void:
		if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
			held = ev.pressed
			if held:
				_to(ev.position.x)
			else:
				released.emit()
			accept_event()
		elif ev is InputEventMouseMotion and held:
			_to(ev.position.x)
			accept_event()

	func _to(x: float) -> void:
		val = clampf((x - 14.0) / (size.x - 28.0), 0.0, 1.0)
		moved.emit(val)
		queue_redraw()

	func _draw() -> void:
		var y := size.y * 0.5
		var w := size.x - 28.0
		draw_rect(Rect2(12, y - 7, w + 4, 14), Color(0.02, 0.02, 0.02, 0.8))
		draw_rect(Rect2(12, y - 7, w + 4, 14), Color(1, 1, 1, 0.14), false, 1.0)
		draw_rect(Rect2(14, y - 5, w * val, 10), Color(col.r * 0.8, col.g * 0.72, col.b * 0.6))
		var x := 14.0 + w * val
		draw_rect(Rect2(x - 10, y - 18, 20, 36), Color(0.16, 0.15, 0.13))
		draw_rect(Rect2(x - 10, y - 18, 20, 36), col, false, 2.0)
		for k in [-4.0, 0.0, 4.0]:
			draw_line(Vector2(x + k, y - 9), Vector2(x + k, y + 9), Color(1, 1, 1, 0.35), 1.0)
