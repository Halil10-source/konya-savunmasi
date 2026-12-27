## Arayüz: başlık ekranı, gece göstergeleri, gündüz üs çubuğu, sekmeli yönetim ekranı (yükseltmeler, ekip,
## silahhane, tren), gece sonu raporu, yenilgi ve final. Kıyamet sonrası görünüm: perçinli paslı sac paneller,
## aşınmış boyalı düğmeler, tehlike şeridi, şablon yazı (assets/ui, tools/make_ui.py).
extends CanvasLayer

const Lang = preload("res://scripts/lang.gd")
const Menu = preload("res://scripts/menu.gd")
const Coach = preload("res://scripts/coach.gd")
const Pages = preload("res://scripts/pages.gd")
const Boards = preload("res://scripts/boards.gd")
const Cinema = preload("res://scripts/cinema.gd")
const Journey = preload("res://scripts/journey.gd")
const TouchScroll = preload("res://scripts/touch_scroll.gd")

const Events = preload("res://scripts/events.gd")
var game
var root: Control
var top: Control
var top_phase_icon: TextureRect
var lbl_phase: Label
var lbl_scrap: Label
var lbl_parts: Label
var lbl_crew: Label
var chip_parts: Control
var chip_crew: Control
var night_box: Control
var day_box: Control
var hp_bar: ProgressBar
var bar_bar: ProgressBar
var lbl_ammo: Label
var lbl_left: Label
var lbl_kills: Label
var btn_gren: Button
var btn_molo: Button
var btn_gun: Button
var lbl_goal: Label
var hint: Label
var boss_box: VBoxContainer
var boss_bar: ProgressBar
var boss_arm: ProgressBar
var lbl_boss: Label
var reload_bar: ProgressBar
var btn_night: Button
var lbl_train: Label
var lbl_siper: Label
var siper_bar: ProgressBar
var btn_repair: Button
var dock: HBoxContainer
var dock_badges := {}
var panel: Control
var panel_box: Control
var tabs_box: VBoxContainer
var tab_buttons := {}
var panel_body: VBoxContainer
var panel_scroll: TouchScroll
var panel_strip: HBoxContainer      # sayfanın seçim şeridi (bölümler, portreler, silahlar)
var panel_scrap: Label
var panel_parts: Label
var panel_group := {}               # bina -> açık bölüm
var pages: Pages
var boards: Boards                 # kartlar, rekorlar, başarımlar
var bought := ""                    # az önce alınan yükseltme: kartı bir an parlar
var panel_title: Label
var panel_desc: Label
var panel_icon: TextureRect
var panel_id := ""
var screen: Control
var toasts: VBoxContainer
var hurt: ColorRect
var fade_rect: ColorRect
var wait_lbl: Label
var fps_lbl: Label
var goal_col := Color(0, 0, 0, 0)
var hurt_ms := 0
var btn_sound: Button        # sağ üstteki duraklat düğmesi
var menu
var coach
var cin: Cinema                    # hikâye ekranı
var hurt_a := 0.0
var tex_cache := {}
var f_head: Font
var f_head_m: Font
var f_body: Font
var f_body_b: Font
var f_logo: Font

const AMBER := Color(1.0, 0.76, 0.36)
const PAPER := Color(0.93, 0.89, 0.8)
const ON_TAB := Color(1.0, 0.97, 0.88)      # seçili sekmenin (hardal boya) yazısı
const DIM := Color(0.66, 0.63, 0.56)
const RED := Color(0.95, 0.38, 0.3)
const GREEN := Color(0.62, 0.85, 0.45)
const STEEL := Color(0.72, 0.8, 0.88)
const Talk = preload("res://scripts/talk.gd")
const TABS := ["atolye", "silahhane", "ekip", "sefer", "kogus", "revir", "depo", "lokomotif"]
const TAB_ICON := {"atolye": "wrench", "silahhane": "gun", "ekip": "crew", "sefer": "target", "kogus": "bed", "revir": "cross", "depo": "box", "lokomotif": "train"}
const GROUP_ICON := {"Silah": "gun", "Vuruş": "target", "Savunma": "shield", "Tuzak": "skull", "Otomatik": "ammo", "Beceri": "target",
	"Koğuş": "bed", "Revir": "cross", "Depo": "box", "Silah türü": "gun", "Silah bakımı": "wrench", "Kahraman silahı": "gun"}


func setup(p_game) -> void:
	game = p_game
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS      # duraklatmada menü çalışır
	f_head = load("res://assets/ui/fonts/Oswald-Bold.ttf")
	f_head_m = load("res://assets/ui/fonts/Oswald-Medium.ttf")
	f_body = load("res://assets/ui/fonts/BarlowCondensed-Medium.ttf")
	f_body_b = load("res://assets/ui/fonts/BarlowCondensed-SemiBold.ttf")
	f_logo = load("res://assets/ui/fonts/BlackOpsOne.ttf")
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var th := Theme.new()
	th.default_font = f_body
	th.default_font_size = 17
	root.theme = th
	add_child(root)
	hurt = ColorRect.new()
	hurt.set_anchors_preset(Control.PRESET_FULL_RECT)
	hurt.visible = false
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
	toasts.position = Vector2(-280, 78)
	toasts.custom_minimum_size = Vector2(560, 0)
	toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toasts.add_theme_constant_override("separation", 6)
	root.add_child(toasts)
	screen = Control.new()
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.visible = false
	root.add_child(screen)
	cin = Cinema.new()
	root.add_child(cin)
	coach = Coach.new()
	root.add_child(coach)
	menu = Menu.new()
	root.add_child(menu)
	fade_rect = ColorRect.new()
	fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	fade_rect.color = Color(0, 0, 0, 0)
	fade_rect.visible = false
	fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(fade_rect)
	wait_lbl = _label("GECE ÇÖKÜYOR", 20, Color(0.62, 0.58, 0.5), "head")
	wait_lbl.set_anchors_preset(Control.PRESET_CENTER)
	wait_lbl.grow_horizontal = Control.GROW_DIRECTION_BOTH
	wait_lbl.visible = false
	fade_rect.add_child(wait_lbl)
	menu.setup(self)
	coach.setup(self)
	cin.setup(self)
	pages = Pages.new(self)
	boards = Boards.new(self)


# ------------------------------------------------------------------ stil yardımcıları
func _tex(path: String) -> Texture2D:
	if not tex_cache.has(path):
		tex_cache[path] = load(path)
	return tex_cache[path]


## Dokulu 9 dilimli panel stili (kenarlar ve perçinler esnemez). Dilim payı dokudaki pres çizgisiyle aynıdır.
const SLICE := {"plate": 22, "card": 12, "card_hi": 12}


func _tsb(name: String, margin := 14, pad := 12.0, tint := Color.WHITE) -> StyleBoxTexture:
	margin = int(SLICE.get(name, 10))
	var s := StyleBoxTexture.new()
	s.texture = _tex("res://assets/ui/%s.png" % name)
	s.set_texture_margin_all(margin)
	s.content_margin_left = pad
	s.content_margin_right = pad
	s.content_margin_top = pad * 0.7
	s.content_margin_bottom = pad * 0.7
	s.modulate_color = tint
	s.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE      # taranmış sac bire bir döşenir: ek yeri yok
	s.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE
	return s


func _sb(bg: Color, border := Color(0, 0, 0, 0), radius := 4, bw := 1, pad := 10) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(bw if border.a > 0 else 0)
	s.set_corner_radius_all(radius)
	s.content_margin_left = pad
	s.content_margin_right = pad
	s.content_margin_top = pad * 0.6
	s.content_margin_bottom = pad * 0.6
	return s


func _plate(kind := "plate", pad := 14.0) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _tsb(kind, 22 if kind == "plate" else 12, pad))
	return p


func _label(text: String, size := 17, col := PAPER, font := "body") -> Label:
	var l := Label.new()
	l.text = text
	var f: Font = {"body": f_body, "bold": f_body_b, "head": f_head, "headm": f_head_m, "logo": f_logo}[font]
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", 3 if size < 30 else 5)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _icon(name: String, size := 22.0, col := PAPER) -> TextureRect:
	var t := TextureRect.new()
	t.texture = _tex("res://assets/ui/i_%s.png" % name)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.custom_minimum_size = Vector2(size, size)
	t.modulate = col
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


## Düğme: kind normal | primary (paslı turuncu) | green (asker yeşili). İkon soldan.
func _button(text: String, size := 18, kind := "normal", icon := "") -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_override("font", f_head_m)
	b.add_theme_font_size_override("font_size", size)
	var base := "btn" if kind == "normal" else ("btn_primary" if kind == "primary" else "btn_green")
	var hov := base + "_hover"
	var prs := "btn_press" if kind == "normal" else ("btn_primary_press" if kind == "primary" else base)
	b.add_theme_stylebox_override("normal", _tsb(base, 10, 16))
	b.add_theme_stylebox_override("hover", _tsb(hov, 10, 16))
	b.add_theme_stylebox_override("pressed", _tsb(prs, 10, 16))
	b.add_theme_stylebox_override("disabled", _tsb("btn_off", 10, 16))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.add_theme_color_override("font_color", PAPER)
	b.add_theme_color_override("font_hover_color", Color(1, 1, 0.95))
	b.add_theme_color_override("font_pressed_color", Color(1, 0.95, 0.85))
	b.add_theme_color_override("font_disabled_color", Color(0.5, 0.48, 0.44))
	b.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	b.add_theme_constant_override("outline_size", 3)
	if icon != "":
		b.icon = _tex("res://assets/ui/i_%s.png" % icon)
		b.add_theme_constant_override("icon_max_width", int(size * 1.25))
		b.add_theme_constant_override("h_separation", 8)
		b.add_theme_color_override("icon_normal_color", PAPER)
		b.add_theme_color_override("icon_disabled_color", Color(0.45, 0.43, 0.4))
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(func(): game.sfx.play("click", -10.0))
	return b


func _bar(col: Color, w: float, h: float) -> ProgressBar:
	var p := ProgressBar.new()
	p.custom_minimum_size = Vector2(w, h)
	p.show_percentage = false
	p.max_value = 1.0
	p.step = 0.0
	var bg := _sb(Color(0.02, 0.02, 0.02, 0.75), Color(1, 1, 1, 0.12), 2, 1, 0)
	p.add_theme_stylebox_override("background", bg)
	var fl := _sb(col, Color(1, 1, 1, 0.18), 2, 1, 0)
	fl.border_width_bottom = 0
	fl.border_width_left = 0
	fl.border_width_right = 0
	p.add_theme_stylebox_override("fill", fl)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return p


func _hazard(h := 8.0) -> TextureRect:
	var t := TextureRect.new()
	t.texture = _tex("res://assets/ui/hazard.png")
	t.stretch_mode = TextureRect.STRETCH_TILE
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.custom_minimum_size = Vector2(0, h)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.modulate = Color(1, 1, 1, 0.85)
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


## Simge + değer, oyulmuş sac yuvada (kaynak göstergesi).
func _chip(icon: String, text: String, col: Color, size := 19) -> Array:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _tsb("inset", 8, 9))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	p.add_child(h)
	h.add_child(_icon(icon, size + 3, col))
	var l := _label(text, size, PAPER, "headm")
	h.add_child(l)
	return [p, l]


func _badge(n: int) -> Control:
	var p := PanelContainer.new()
	var sb := _sb(Color(0.75, 0.32, 0.1, 0.95), Color(1, 0.85, 0.6, 0.9), 10, 1, 4)
	sb.content_margin_top = 0
	sb.content_margin_bottom = 0
	p.add_theme_stylebox_override("panel", sb)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(_center(_label(str(n), 13, Color(1, 1, 1), "head")))
	p.visible = n > 0
	return p


func _section(text: String, icon := "") -> Control:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	if icon != "":
		h.add_child(_icon(icon, 18, AMBER))
	h.add_child(_label(game.data.up(text), 16, AMBER, "head"))
	var line := ColorRect.new()
	line.color = Color(1, 0.76, 0.36, 0.25)
	line.custom_minimum_size = Vector2(0, 2)
	line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(line)
	return h


func _pips(lv: int, mx: int) -> Control:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 4)
	h.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	for i in mx:
		var r := Panel.new()
		r.custom_minimum_size = Vector2(15, 15)
		r.add_theme_stylebox_override("panel", _sb(AMBER if i < lv else Color(0, 0, 0, 0.5), Color(1, 0.8, 0.5, 0.6), 1, 1, 0))
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(r)
	return h


# ------------------------------------------------------------------ üst şerit
func _build_top() -> void:
	top = HBoxContainer.new()
	top.position = Vector2(12, 10)
	top.add_theme_constant_override("separation", 8)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var ph := _plate("card", 10)
	ph.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var phh := HBoxContainer.new()
	phh.add_theme_constant_override("separation", 8)
	ph.add_child(phh)
	top_phase_icon = _icon("sun", 24, AMBER)
	phh.add_child(top_phase_icon)
	lbl_phase = _label("GÜN 1", 22, AMBER, "head")
	phh.add_child(lbl_phase)
	top.add_child(ph)
	var c1 := _chip("scrap", "0", Color(0.85, 0.75, 0.6))
	top.add_child(c1[0])
	lbl_scrap = c1[1]
	var c2 := _chip("parts", "0", STEEL)
	chip_parts = c2[0]
	top.add_child(chip_parts)
	lbl_parts = c2[1]
	var c3 := _chip("crew", "0", PAPER)
	chip_crew = c3[0]
	top.add_child(chip_crew)
	lbl_crew = c3[1]
	root.add_child(top)
	btn_sound = _button("", 18, "normal", "pause")
	btn_sound.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	btn_sound.position = Vector2(-74, 10)
	btn_sound.custom_minimum_size = Vector2(62, 50)
	btn_sound.pressed.connect(func(): game.pause())
	root.add_child(btn_sound)
	top.visible = false
	btn_sound.visible = false


func set_top(phase: String) -> void:
	lbl_phase.text = phase
	top_phase_icon.texture = _tex("res://assets/ui/i_%s.png" % ("inf" if game.endless.on() else "train" if phase.substr(0, 3) == "YOL" else ("moon" if phase.begins_with("GECE") or phase.begins_with("SON") else "sun")))
	lbl_scrap.text = str(int(game.state["scrap"]))
	lbl_parts.text = str(int(game.state.get("parts", 0)))
	lbl_crew.text = "%d/%d" % [game.crew().size(), game.capacity()]


# ------------------------------------------------------------------ gece
func _build_night() -> void:
	night_box = Control.new()
	night_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	night_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(night_box)
	# sol alt: can, siper ve şarjör tek ince şeritte; harita görünsün diye üst şeritteki kutular kadar yer tutar
	var bl := PanelContainer.new()
	bl.add_theme_stylebox_override("panel", _tsb("inset", 8, 8))
	bl.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	bl.grow_vertical = Control.GROW_DIRECTION_BEGIN
	bl.offset_left = 12.0
	bl.offset_right = 12.0
	bl.offset_top = -14.0
	bl.offset_bottom = -14.0
	bl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := HBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	bl.add_child(v)
	var r3 := HBoxContainer.new()
	r3.add_theme_constant_override("separation", 5)
	r3.add_child(_icon("ammo", 18, AMBER))
	var am := Control.new()                # yazı ile doldurma çubuğu aynı yerde: şerit oynamaz
	am.custom_minimum_size = Vector2(62, 24)
	am.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r3.add_child(am)
	lbl_ammo = _label("30/30", 19, PAPER, "head")
	lbl_ammo.set_anchors_preset(Control.PRESET_FULL_RECT)
	lbl_ammo.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	am.add_child(lbl_ammo)
	reload_bar = _bar(AMBER, 62, 6)
	reload_bar.anchor_left = 0.5; reload_bar.anchor_right = 0.5; reload_bar.anchor_top = 0.5; reload_bar.anchor_bottom = 0.5
	reload_bar.offset_left = -31; reload_bar.offset_right = 31; reload_bar.offset_top = -3; reload_bar.offset_bottom = 3
	reload_bar.visible = false
	am.add_child(reload_bar)
	v.add_child(r3)
	var bars := VBoxContainer.new()
	bars.add_theme_constant_override("separation", 4)
	bars.alignment = BoxContainer.ALIGNMENT_CENTER
	for q in [["heart", RED, Color(0.72, 0.15, 0.1)], ["shield", Color(0.85, 0.72, 0.45), Color(0.7, 0.56, 0.28)]]:
		var r := HBoxContainer.new()
		r.add_theme_constant_override("separation", 5)
		r.add_child(_icon(q[0], 11, q[1]))
		var br0 := _bar(q[2], 88, 7)
		br0.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		r.add_child(br0)
		bars.add_child(r)
		if q[0] == "heart":
			hp_bar = br0
		else:
			bar_bar = br0
	v.add_child(bars)
	night_box.add_child(bl)
	var tr := HBoxContainer.new()
	tr.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tr.position = Vector2(-330, 10)
	tr.add_theme_constant_override("separation", 8)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var k1 := _chip("skull", "0", RED)
	tr.add_child(k1[0])
	lbl_left = k1[1]
	var k2 := _chip("target", "0", PAPER)
	tr.add_child(k2[0])
	lbl_kills = k2[1]
	night_box.add_child(tr)
	# gece görevi: üst ortada ince şerit
	var gc := _chip("target", "", AMBER, 16)
	lbl_goal = gc[1]
	gc[0].set_anchors_preset(Control.PRESET_CENTER_TOP)
	gc[0].grow_horizontal = Control.GROW_DIRECTION_BOTH
	gc[0].position = Vector2(0, 10)
	night_box.add_child(gc[0])
	var br := HBoxContainer.new()
	br.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	br.grow_horizontal = Control.GROW_DIRECTION_BEGIN      # sağ alt köşeden sola doğru dizilir
	br.grow_vertical = Control.GROW_DIRECTION_BEGIN
	br.offset_left = -14.0
	br.offset_right = -14.0
	br.offset_top = -18.0
	br.offset_bottom = -18.0
	br.add_theme_constant_override("separation", 12)
	btn_gun = _button("TÜFEK", 15, "green", "gun")
	btn_gun.custom_minimum_size = Vector2(150, 62)
	btn_gun.pressed.connect(func(): game.front.next_hero_gun())
	br.add_child(btn_gun)
	btn_gren = _button("BOMBA 0", 15, "normal", "gren")
	btn_gren.custom_minimum_size = Vector2(140, 62)
	btn_gren.pressed.connect(func(): game.front.use_skill("grenade"))
	br.add_child(btn_gren)
	btn_molo = _button("MOLOTOF 0", 15, "primary", "molo")
	btn_molo.custom_minimum_size = Vector2(140, 62)
	btn_molo.pressed.connect(func(): game.front.use_skill("molotov"))
	br.add_child(btn_molo)
	night_box.add_child(br)
	# dev can çubuğu: ekranın alt ortasında, yalnız dev sahadayken (üstte uyarılar ve sürü yazısı var)
	boss_box = VBoxContainer.new()
	boss_box.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	boss_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	boss_box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	boss_box.offset_top = -18.0
	boss_box.offset_bottom = -18.0
	boss_box.add_theme_constant_override("separation", 2)
	boss_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lbl_boss = _center(_label("", 20, Color(1.0, 0.5, 0.36), "headm"))
	boss_box.add_child(lbl_boss)
	boss_bar = _bar(Color(0.74, 0.13, 0.08), 380, 12)
	boss_box.add_child(boss_bar)
	boss_arm = _bar(Color(0.62, 0.66, 0.7), 380, 5)
	boss_box.add_child(boss_arm)
	boss_box.visible = false
	night_box.add_child(boss_box)
	hint = _label("", 20, AMBER, "headm")
	hint.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	hint.position = Vector2(-300, -150)
	hint.custom_minimum_size = Vector2(600, 30)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	night_box.add_child(hint)
	night_box.visible = false


func _update_boss(f) -> void:
	var b = null
	for z in f.zombies:
		if (z.kind == "boss" or z.kind == "dresin") and z.alive() and (b == null or z.pos.x < b.pos.x):
			b = z
	boss_box.visible = b != null
	if b == null:
		return
	boss_bar.value = clampf(b.hp / b.max_hp, 0.0, 1.0)
	if b.veh:
		lbl_boss.text = "ZIRHLI DRESİN"
		boss_arm.visible = false
		return
	lbl_boss.text = game.data.BOSSES.get(b.boss, game.data.BOSSES["boss"])["name"]
	if b.boss in game.data.NEW_BOSS:
		var g: float = f.giants.gauge(b)
		boss_arm.visible = g >= 0.0
		boss_arm.value = maxf(g, 0.0)
		return
	boss_arm.visible = b.armor_hp > 0.0 or b.helm > 0
	boss_arm.value = b.armor_hp / (b.max_hp * f.PLATE_K) if b.boss == "boss_rail" else float(b.helm) / f.HELM_N


func update_night(f) -> void:
	_update_boss(f)
	if f.hero:
		hp_bar.value = clampf(f.hero.hp / f.hero.max_hp, 0.0, 1.0)
	bar_bar.value = f.bar.total_frac()
	var filling: bool = f.reload_t > 0.0
	if reload_bar.visible != filling:
		reload_bar.visible = filling
		lbl_ammo.visible = not filling
	if filling:
		reload_bar.value = 1.0 - f.reload_t / f.hero_stats["reload"]
	else:
		lbl_ammo.text = "%d/%d" % [f.ammo, f.hero_stats["mag"]]
	lbl_left.text = "Kalan %d" % f.remaining()
	if not f.goal.is_empty():
		var cur: int = int(f.stats[f.goal["key"]])
		var done: bool = f.goal_done
		lbl_goal.text = "%s   %s" % [f.goal["text"], "TAMAM" if done else ("%%%d" % cur if f.goal["key"] == "wall" else "%d/%d" % [mini(cur, f.goal["n"]), f.goal["n"]])]
		var gc: Color = GREEN if done else (RED if f.goal["key"] == "wall" and cur < int(f.goal["n"]) else PAPER)
		if goal_col != gc:      # tema değişimi bütün yazıyı yeniden kurar: yalnız renk değişince
			goal_col = gc
			lbl_goal.add_theme_color_override("font_color", gc)
	lbl_kills.text = "Puan %s" % Boards.dots(int(game.state["score"]) + int(int(f.stats["points"]) * game.endless.score_k())) if game.endless.on() else "Leş %d" % f.stats["kills"]
	lbl_scrap.text = "%d  +%d" % [int(game.state["scrap"]), f.stats["scrap"]]
	btn_gren.text = "BOMBA %d" % f.grenades
	btn_molo.text = "MOLOTOF %d" % f.molotovs
	btn_gren.disabled = f.grenades <= 0
	btn_molo.disabled = f.molotovs <= 0
	btn_gren.visible = game.lv("el_bombasi") > 0
	btn_gun.visible = game.hero_guns().size() > 1
	btn_gun.text = String(f.hero_stats.get("short", "TÜFEK"))
	btn_molo.visible = game.lv("molotof") > 0
	var now := Time.get_ticks_msec()
	hurt_a = maxf(0.0, hurt_a - minf(0.1, (now - hurt_ms) / 1000.0) * 1.5)
	hurt_ms = now
	var a := hurt_a
	if f.hero and f.hero.hp / f.hero.max_hp < 0.3:
		a = maxf(a, 0.35 + 0.1 * sin(Time.get_ticks_msec() * 0.006))
	hurt.visible = a > 0.004      # görünmezken tam ekran geçiş yapılmaz
	if hurt.visible:
		(hurt.material as ShaderMaterial).set_shader_parameter("a", a)


func set_skill_mode(m: String) -> void:
	hint.text = "" if m == "" else ("EL BOMBASI: HEDEFE DOKUN" if m == "grenade" else "MOLOTOF: HEDEFE DOKUN")
	btn_gren.modulate = Color(1.4, 1.2, 0.8) if m == "grenade" else Color.WHITE
	btn_molo.modulate = Color(1.4, 1.2, 0.8) if m == "molotov" else Color.WHITE


func hurt_flash() -> void:
	hurt_a = 0.8


# gece açılırken: ilk satır kahramanın yalnız olduğu ilk gecenindir
const NIGHT_SUB := ["Bu gece yalnızsın. Gün doğana kadar siperi tut.", "Hava karardı. Siperi tut.",
	"Işığı gördüler, geliyorlar. Siperi tut.", "Uzun bir gece olacak. Kurşunu boşa harcama.",
	"Gün doğana kadar kimse siperi geçmesin."]


func show_night(sum: int) -> void:
	var n: int = game.day_n()
	_hide_all()
	top.visible = true
	chip_parts.visible = false
	chip_crew.visible = false
	btn_sound.visible = true
	night_box.visible = true
	var endless: bool = game.endless.on()
	set_top(("DALGA %d" if endless else "GECE %d") % n)
	set_skill_mode("")
	var title := ("DALGA %d" if endless else "GECE %d") % n
	if game.state.get("final", false):
		title = "SON GECE"
	var sub := "Kapıyı tut. Sabah yok, yalnız sıradaki dalga var." if endless else String(NIGHT_SUB[(n - 1) % NIGHT_SUB.size()])
	var THREAT := {"runner": "Koşucular geliyor: hızlılar, erken vur.", "crawler": "Sürünenler: bacaksız, yerden gelir; alçağa nişan al.",
		"bloater": "Şişkolar: ölünce patlar. Siperin dibine varmadan indir.", "brute": "İriler: siperi döver, ağır kurşun ister.",
		"soldier": "Zırhlı askerler: yelek kurşunu emer, kafaya nişan al.", "climber": "Tırmanıcılar: siperi dövmez, üstünden aşar.", "charred": "Yanıklar: kömürleşmiş deri ateş tutmaz; molotof işlemez, kurşunla indir."}
	var news: Array = []
	for k in data_types_from():
		if int(data_types_from()[k]) == sum and not endless and game.data.city == "haydarpasa":
			news.append(THREAT.get(k, ""))
	if news.size() > 0:
		sub = "YENİ TEHDİT\n" + "\n".join(news)
	var wtxt: String = game.data.WEATHER_TEXT.get(game.front.weather, "")
	if wtxt != "":
		sub = wtxt + "\n" + sub
	var sp: Dictionary = game.data.SPECIALS.get(game.front.special.kind, {})
	if not sp.is_empty():
		sub = String(sp["name"]) + "\n" + game.data.say(sp["tip"]) + "\n" + sub
	if not game.front.goal.is_empty():
		sub += "\nGÖREV: %s  (+%d hurda)" % [game.front.goal["text"], game.front.goal["scrap"]]
	_banner(title, sub, 4.5 if news.size() > 0 or wtxt != "" or not sp.is_empty() else 2.2)


## Yol savaşının bir ayağı başlıyor.
func show_leg() -> void:
	var r = game.front.ride
	_hide_all()
	top.visible = true
	chip_parts.visible = false
	chip_crew.visible = false
	btn_sound.visible = true
	night_box.visible = true
	set_top("YOL %d/%d" % [r.k + 1, r.legs().size()])
	set_skill_mode("")
	var g: Dictionary = game.front.goal
	_banner(String(r.leg()["name"]), String(r.leg()["sub"]) + "\nGÖREV: %s  (+%d hurda)" % [g["text"], g["scrap"]], 3.4)


func data_types_from() -> Dictionary:
	return game.data.TYPE_FROM


# ------------------------------------------------------------------ gündüz
func _build_day() -> void:
	day_box = Control.new()
	day_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	day_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(day_box)
	# sağ alt: geceye geç + tren durumu
	var rv := VBoxContainer.new()
	rv.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	# köşeye çakılı: yazı uzadıkça kutu yukarı büyür, gece düğmesi ekrandan taşmaz
	rv.grow_vertical = Control.GROW_DIRECTION_BEGIN
	rv.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	rv.offset_left = -12.0
	rv.offset_right = -12.0
	rv.offset_top = -12.0
	rv.offset_bottom = -12.0
	rv.add_theme_constant_override("separation", 6)
	var tp := _plate("inset", 10)
	var th := HBoxContainer.new()
	th.add_theme_constant_override("separation", 6)
	tp.add_child(th)
	th.add_child(_icon("train", 20, STEEL))
	lbl_train = _label("", 17, PAPER, "bold")
	lbl_train.custom_minimum_size = Vector2(250, 0)
	lbl_train.autowrap_mode = TextServer.AUTOWRAP_WORD
	th.add_child(lbl_train)
	rv.add_child(tp)
	btn_night = _button("GECEYE HAZIRLAN", 24, "primary", "moon")
	btn_night.custom_minimum_size = Vector2(300, 74)
	btn_night.pressed.connect(func(): game.start_night())
	rv.add_child(btn_night)
	day_box.add_child(rv)
	# sol alt: siper durumu ve onarım
	var bl := _plate("plate", 14)
	bl.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	bl.position = Vector2(12, -104)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	bl.add_child(h)
	var sv := VBoxContainer.new()
	sv.add_theme_constant_override("separation", 2)
	var sl := HBoxContainer.new()
	sl.add_theme_constant_override("separation", 6)
	sl.add_child(_icon("shield", 18, Color(0.85, 0.72, 0.45)))
	lbl_siper = _label("SİPER %100", 17, PAPER, "headm")
	sl.add_child(lbl_siper)
	sv.add_child(sl)
	siper_bar = _bar(Color(0.7, 0.56, 0.28), 150, 10)
	sv.add_child(siper_bar)
	h.add_child(sv)
	btn_repair = _button("ONAR", 17, "green", "wrench")
	btn_repair.custom_minimum_size = Vector2(0, 56)
	btn_repair.pressed.connect(func(): game.repair())
	h.add_child(btn_repair)
	day_box.add_child(bl)
	# orta alt: binalar rıhtımı (başparmak erişimi)
	dock = HBoxContainer.new()
	dock.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	dock.add_theme_constant_override("separation", 6)
	for id in ["atolye", "silahhane", "ekip", "sefer", "lokomotif"]:
		var b := _dock_button(id)
		dock.add_child(b)
	day_box.add_child(dock)
	day_box.visible = false


func _dock_button(id: String) -> Control:
	var b := Button.new()
	b.custom_minimum_size = Vector2(92, 80)
	b.add_theme_stylebox_override("normal", _tsb("card", 10, 4))
	b.add_theme_stylebox_override("hover", _tsb("card_hi", 10, 4))
	b.add_theme_stylebox_override("pressed", _tsb("inset", 8, 4))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.focus_mode = Control.FOCUS_NONE
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 2)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var ic := _icon(TAB_ICON[id], 34, AMBER)
	ic.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(ic)
	v.add_child(_center(_label(game.data.up_key(_tab_name(id)), 14, PAPER, "headm")))
	b.add_child(v)
	var bd := _badge(0)
	bd.position = Vector2(66, 4)
	b.add_child(bd)
	dock_badges[id] = bd
	b.pressed.connect(func():
		game.sfx.play("click", -8.0)
		open_building(id))
	return b


func _tab_name(id: String) -> String:
	if id == "ekip":
		return "Ekip"
	if id == "sefer":
		return "Sefer"
	return game.data.BUILDINGS[id]["name"]


func show_day() -> void:
	_hide_all()
	top.visible = true
	chip_parts.visible = true
	chip_crew.visible = true
	btn_sound.visible = true
	day_box.visible = true
	refresh_day()


func refresh_day() -> void:
	set_top("GÜN %d" % game.day_n())
	var fr: float = game.bar_frac()
	lbl_siper.text = "SİPER %%%d" % int(round(fr * 100))
	siper_bar.value = fr
	var c: int = game.repair_cost()
	btn_repair.visible = c > 0
	btn_repair.text = "ONAR  %d" % c
	btn_repair.disabled = c > game.state["scrap"]
	var tr: Dictionary = game.train()
	var D = game.data
	if game.train_done():
		lbl_train.text = D.C["done"]
		btn_night.text = "SON GECE"
	else:
		var step: int = tr["step"]
		var ph: int = step / D.STEPS_PER_PHASE
		var s: String = "Evre %d/%d: %s\n" % [ph + 1, D.TRAIN_PHASES.size(), D.TRAIN_PHASES[ph]["name"]]
		if int(tr["work"]) >= 0:
			s += "%s sürüyor (%d gün)" % [D.TRAIN_STEPS[int(tr["work"])]["name"], tr["days"]]
		else:
			s += "Sıradaki iş: %s" % D.TRAIN_STEPS[step]["name"]
		lbl_train.text = s
		btn_night.text = "GECE %d" % game.day_n()
		var bs: Array = D.bosses_of(int(game.state["night"]))
		if not bs.is_empty():
			lbl_train.text += "\nBu gece dev bekleniyor: " + " ve ".join(bs.map(func(b): return D.BOSSES[b]["name"]))
		var spk: String = D.special_of(int(game.state["night"]))
		if spk != "":
			lbl_train.text += "\n" + D.say(D.SPECIALS[spk]["day"])
	var dw: float = dock.get_combined_minimum_size().x
	dock.offset_left = -dw / 2.0
	dock.offset_right = dw / 2.0
	dock.offset_top = -92.0
	dock.offset_bottom = -12.0
	for id in dock_badges:
		var n: int = 0 if id == "ekip" else game.affordable_in(id)
		var bd: Control = dock_badges[id]
		bd.visible = n > 0
		(bd.get_child(0) as Label).text = str(n)
	if panel.visible:
		_fill_panel(panel_id)


# ------------------------------------------------------------------ yönetim ekranı
func _build_panel() -> void:
	panel = Control.new()
	panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	var dim := ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0, 0, 0, 0.55)
	dim.gui_input.connect(func(ev: InputEvent):
		if ev is InputEventMouseButton and ev.pressed:
			close_panel())
	panel.add_child(dim)
	panel_box = _plate("plate", 16)
	(panel_box.get_theme_stylebox("panel") as StyleBoxTexture).modulate_color = Color(0.62, 0.6, 0.58)
	panel.add_child(panel_box)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	panel_box.add_child(h)
	# sol: sekmeler
	tabs_box = VBoxContainer.new()
	tabs_box.add_theme_constant_override("separation", 4)
	tabs_box.custom_minimum_size = Vector2(176, 0)
	for id in TABS:
		var b := Button.new()
		b.custom_minimum_size = Vector2(176, 62)
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
		var hb := HBoxContainer.new()
		hb.set_anchors_preset(Control.PRESET_FULL_RECT)
		hb.add_theme_constant_override("separation", 8)
		hb.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var sp := Control.new()
		sp.custom_minimum_size = Vector2(4, 0)
		sp.mouse_filter = Control.MOUSE_FILTER_IGNORE
		hb.add_child(sp)
		var ic := _icon(TAB_ICON[id], 26, PAPER)
		ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		hb.add_child(ic)
		var l := _label(game.data.up_key(_tab_name(id)), 18, PAPER, "headm")
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.add_child(l)
		var bd := _badge(0)
		bd.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		hb.add_child(bd)
		var sp2 := Control.new()
		sp2.custom_minimum_size = Vector2(4, 0)
		sp2.mouse_filter = Control.MOUSE_FILTER_IGNORE
		hb.add_child(sp2)
		b.add_child(hb)
		b.pressed.connect(func():
			game.sfx.play("click", -10.0)
			open_building(id, false))
		tab_buttons[id] = {"b": b, "badge": bd, "icon": ic, "label": l}
		tabs_box.add_child(b)
	h.add_child(tabs_box)
	# sağ: başlık + içerik
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 8)
	h.add_child(v)
	var hh := HBoxContainer.new()
	hh.add_theme_constant_override("separation", 10)
	panel_icon = _icon("wrench", 40, AMBER)
	hh.add_child(panel_icon)
	var tv := VBoxContainer.new()
	tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tv.add_theme_constant_override("separation", -2)
	panel_title = _label("", 32, AMBER, "head")
	tv.add_child(panel_title)
	panel_desc = _label("", 18, DIM)
	panel_desc.autowrap_mode = TextServer.AUTOWRAP_WORD
	tv.add_child(panel_desc)
	hh.add_child(tv)
	for it in [["scrap", Color(0.85, 0.75, 0.6)], ["parts", STEEL]]:      # para, paneldeyken de görünür
		var ch := _chip(it[0], "0", it[1], 22)
		(ch[0] as Control).size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		(ch[0] as Control).custom_minimum_size = Vector2(0, 54)
		hh.add_child(ch[0])
		if it[0] == "scrap":
			panel_scrap = ch[1]
		else:
			panel_parts = ch[1]
	var close := _button("KAPAT", 18, "normal", "check")
	close.custom_minimum_size = Vector2(130, 54)
	close.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	close.pressed.connect(close_panel)
	hh.add_child(close)
	v.add_child(hh)
	v.add_child(_hazard(8))
	panel_strip = HBoxContainer.new()
	panel_strip.add_theme_constant_override("separation", 6)
	v.add_child(panel_strip)
	panel_scroll = TouchScroll.new()
	panel_scroll.blocked = func(): return menu.is_open() or screen.visible or fade_rect.visible
	panel_body = VBoxContainer.new()
	panel_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel_body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	panel_body.add_theme_constant_override("separation", 8)
	panel_scroll.add_child(panel_body)
	v.add_child(panel_scroll)
	panel.visible = false
	root.add_child(panel)


func panel_open() -> bool:
	return panel.visible or screen.visible


func open_building(id: String, animate := true) -> void:
	if id != panel_id or not panel.visible:
		panel_scroll.to_top()
	panel_id = id
	var vs := root.get_viewport_rect().size
	var sz := Vector2(minf(1420.0, vs.x - 24.0), minf(720.0, vs.y - 12.0))
	panel_box.custom_minimum_size = sz
	panel_box.size = sz
	panel_box.position = (vs - sz) / 2.0
	_fill_panel(id)
	var was := panel.visible
	panel.visible = true
	if animate and not was:
		panel_box.pivot_offset = sz / 2
		panel_box.scale = Vector2(0.96, 0.96)
		panel.modulate.a = 0.0
		var tw := panel.create_tween().set_parallel(true)
		tw.tween_property(panel_box, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(panel, "modulate:a", 1.0, 0.12)


func close_panel() -> void:
	panel.visible = false


func _fill_panel(id: String) -> void:
	var D = game.data
	for k in tab_buttons:
		var t: Dictionary = tab_buttons[k]
		var on: bool = k == id
		(t["b"] as Button).add_theme_stylebox_override("normal", _tsb("tab_on" if on else "tab", 10, 4))
		(t["b"] as Button).add_theme_stylebox_override("hover", _tsb("tab_on" if on else "card_hi", 10, 4))
		(t["b"] as Button).add_theme_stylebox_override("pressed", _tsb("tab_on", 10, 4))
		(t["icon"] as TextureRect).modulate = ON_TAB if on else PAPER
		(t["label"] as Label).add_theme_color_override("font_color", ON_TAB if on else PAPER)
		(t["label"] as Label).add_theme_constant_override("outline_size", 5 if on else 3)
		var n: int = 0 if k == "ekip" else game.affordable_in(k)
		var bd: Control = t["badge"]
		bd.visible = n > 0
		(bd.get_child(0) as Label).text = str(n)
	panel_icon.texture = _tex("res://assets/ui/i_%s.png" % TAB_ICON[id])
	if id == "ekip":
		panel_title.text = "EKİP"
		panel_desc.text = "Mevzideki adamlar: silah ver, rütbe ve tecrübelerini izle. Silahlar silahhanede açılır."
	elif id == "sefer":
		panel_title.text = "YAĞMA SEFERİ"
		panel_desc.text = "Bir ekip gece şehre iner, sabah ganimetle döner. Ya da yaralı döner. Ya da hiç dönmez."
	else:
		panel_title.text = game.data.up(D.BUILDINGS[id]["name"])
		panel_desc.text = D.BUILDINGS[id]["desc"]
	panel_scrap.text = str(int(game.state["scrap"]))
	panel_parts.text = str(int(game.state.get("parts", 0)))
	for box in [panel_body, panel_strip]:
		for c in box.get_children():
			box.remove_child(c)
			c.queue_free()
	match id:
		"ekip":
			pages.crew(panel_strip, panel_body)
		"sefer":
			_fill_expedition()
		"lokomotif":
			_fill_train()
		"silahhane":
			pages.armory(panel_strip, panel_body)
		_:
			var gr := ""
			if id == "atolye":
				gr = panel_group.get(id, "Silah")
				pages.groups(id, panel_strip, gr, func(g):
					panel_group[id] = g
					panel_scroll.to_top()
					_fill_panel(id))
				if gr == "Savunma":
					var tier: int = game.lv("siper")
					panel_body.add_child(_info_line("shield", "Şu anki siper: %s — %s" % [D.TIERS[tier]["name"], D.TIERS[tier]["desc"]]))
					var gs: int = game.lv("gar")
					panel_body.add_child(_info_line("shield", D.say("Gar binası: %s — %s") % [D.GAR[gs]["name"], D.GAR[gs]["desc"]]))
			if id == "kogus":
				panel_body.add_child(_info_line("bed", D.say("Yatak: %d / %d. Boş yatak varken gece sokaktan biri gara koşar; geçide sağ varırsa ekibe katılır.") % [game.crew().size(), game.capacity()]))
			_fill_upgrades(id, gr)
			if id == "revir":
				pages.patients(panel_body)
	panel_strip.visible = panel_strip.get_child_count() > 0
	bought = ""


func _info_line(icon: String, text: String) -> Control:
	var p := _plate("inset", 10)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	p.add_child(h)
	h.add_child(_icon(icon, 20, AMBER))
	var l := _label(text, 18, PAPER)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(l)
	return p


func _grid() -> GridContainer:
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return g


func _fill_upgrades(id: String, only_group := "") -> void:
	var D = game.data
	var group := ""
	var grid: GridContainer = null
	for uid in D.UPGRADES:
		var u: Dictionary = D.UPGRADES[uid]
		if u["b"] != id or (only_group != "" and u["g"] != only_group):
			continue
		if u["g"] != group:
			group = u["g"]
			if only_group == "":
				panel_body.add_child(_section(group, GROUP_ICON.get(group, "")))
			grid = _grid()
			panel_body.add_child(grid)
		grid.add_child(_upgrade_card(uid, u))


## Yükseltmenin etkisi: şu anki değer → sonraki değer (oyuncu ne aldığını bilsin).
func _effect(uid: String, lv: int) -> String:
	var D = game.data
	var nx := lv + 1
	match uid:
		"silah_hasar": return "Hasar %d → %d" % [int(D.HERO["dmg"] * (1 + 0.18 * lv)), int(D.HERO["dmg"] * (1 + 0.18 * nx))]
		"silah_hiz": return Lang.dec("Atış/sn %.1f → %.1f" % [D.HERO["rate"] * (1 + 0.14 * lv), D.HERO["rate"] * (1 + 0.14 * nx)])
		"sarjor": return "Şarjör %d → %d" % [D.HERO["mag"] + 10 * lv, D.HERO["mag"] + 10 * nx]
		"kritik": return "Kritik şansı %%%d → %%%d" % [7 * lv, 7 * nx]
		"siper": return "%s → %s" % [D.TIERS[lv]["name"], D.TIERS[mini(nx, D.TIERS.size() - 1)]["name"]]
		"gar": return "%s → %s" % [D.GAR[lv]["name"], D.GAR[mini(nx, D.GAR.size() - 1)]["name"]]
		"kapasite": return "Yatak %d → %d" % [game.capacity(), game.capacity() + 1]
		"egitim": return "İsabet/hasar +%%%d → +%%%d" % [15 * lv, 15 * nx]
		"zirh": return "Can %d → %d" % [int(D.SURVIVOR["hp"] * (1 + 0.25 * lv)), int(D.SURVIVOR["hp"] * (1 + 0.25 * nx))]
		"can": return "Kahraman canı %d → %d" % [int(D.HERO["hp"] * (1 + 0.2 * lv)), int(D.HERO["hp"] * (1 + 0.2 * nx))]
		"malzeme": return "Hurda +%%%d → +%%%d" % [15 * lv, 15 * nx]
		"cephane": return "Atış hızı +%%%d → +%%%d" % [12 * lv, 12 * nx]
		"disiplin": return "Dönüş/nişan +%%%d → +%%%d" % [12 * lv, 12 * nx]
		"mg": return "Yuva %d → %d" % [lv, nx]
		"el_bombasi", "molotof": return "Gece başına %d → %d" % [lv, nx]
		"mayin": return "Mayın %d → %d" % [2 * lv, 2 * nx]
		"varil": return "Varil %d → %d" % [2 * lv, 2 * nx]
		"tedavi": return "Kurtarma %%%d → %%%d" % [30 * lv, 30 * nx]
		"delici": return "Deldiği zombi %d → %d" % [lv, nx]
		"seri": return "Seri hasarı en çok +%%%d → +%%%d" % [40 * lv, 40 * nx]
		"yanici": return "Tutuşturma şansı %%%d → %%%d" % [12 * lv, 12 * nx]
		"patlayici": return "Patlama hasarı %d → %d" % [30 + 20 * lv if lv > 0 else 0, 30 + 20 * nx]
		"tel": return "Tel sırası %d → %d" % [lv, nx]
		"mg_hasar", "agl_hasar": return "Hasar +%%%d → +%%%d" % [20 * lv, 20 * nx]
		"mg_hiz": return "Atış hızı +%%%d → +%%%d" % [15 * lv, 15 * nx]
		"agl_hiz": return "Atış hızı +%%%d → +%%%d" % [18 * lv, 18 * nx]
		"bombaatar", "havan": return "Mevzi kurulur"
		"hurdaci": return "Parça şansı %%%d → %%%d" % [35 * lv, 35 * nx]
	if uid.begins_with("hg_"):
		return "%s eline geçer" % game.data.UPGRADES[uid]["name"]
	if uid.begins_with("wl_"):
		return "Bakım %d → %d" % [lv, nx]
	return "Seviye %d → %d" % [lv, nx]


const CARD_PIC := "res://assets/ui/cards/%s.webp"


## Yükseltmenin fotoğrafı (assets/ui/cards); henüz açılamıyorsa karanlık.
func _card_pic(uid: String, locked := false, size := Vector2(206, 78)) -> Control:
	var p := _plate("inset", 3)
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var t := TextureRect.new()
	t.texture = load(CARD_PIC % uid)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	t.custom_minimum_size = size
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if locked:
		t.modulate = Color(0.32, 0.32, 0.34)
	p.add_child(t)
	return p


func _upgrade_card(uid: String, u: Dictionary) -> Control:
	var lv: int = game.lv(uid)
	var D = game.data
	var cost: int = D.cost_of(uid, lv)
	var parts: int = D.parts_of(uid, lv)
	var locked: bool = u.has("need") and game.lv(u["need"]) <= 0
	var maxed := cost < 0
	var ok: bool = game.can_buy(uid)
	var card := _plate("card_hi" if ok else "card", 12)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	card.add_child(v)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	h.add_child(_icon(GROUP_ICON.get(u["g"], "wrench"), 24, AMBER if not locked else DIM))
	var nm := _label(u["name"], 22, PAPER if not locked else DIM, "headm")
	nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	nm.clip_text = true
	h.add_child(nm)
	h.add_child(_pips(lv, int(u["max"])))
	v.add_child(h)
	var d := _label(u["desc"], 18, DIM)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD
	d.custom_minimum_size = Vector2(300, 0)
	if not locked:
		d.add_theme_color_override("font_color", Color(0.80, 0.77, 0.70))
	if u.has("hw"):      # kahramanın eline geçecek silah: resmi açıklamanın yanında
		var dh := HBoxContainer.new()
		dh.add_theme_constant_override("separation", 8)
		d.custom_minimum_size = Vector2(220, 0)
		d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		dh.add_child(d)
		dh.add_child(_gun_pic(String(u["hw"]), Vector2(210, 68)))
		v.add_child(dh)
	elif ResourceLoader.exists(CARD_PIC % uid):      # eşyanın fotoğrafı, açıklamanın solunda
		var dh := HBoxContainer.new()
		dh.add_theme_constant_override("separation", 10)
		dh.add_child(_card_pic(uid, locked))
		d.custom_minimum_size = Vector2(220, 0)
		d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		dh.add_child(d)
		v.add_child(dh)
	else:
		v.add_child(d)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	var eff := _label(("ELİNDE" if u.has("hw") else ("KURULU" if int(u["max"]) == 1 else "EN ÜST SEVİYE")) if maxed else _effect(uid, lv), 18, GREEN if not maxed else AMBER, "bold")
	eff.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	eff.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(eff)
	if not maxed and not locked:
		var cc := _chip("scrap", str(cost), Color(0.85, 0.75, 0.6), 18)
		if cost > int(game.state["scrap"]):
			(cc[1] as Label).add_theme_color_override("font_color", RED)
		row.add_child(cc[0])
		if parts > 0:
			var pc := _chip("parts", str(parts), STEEL, 18)
			if parts > int(game.state.get("parts", 0)):
				(pc[1] as Label).add_theme_color_override("font_color", RED)
			row.add_child(pc[0])
	var txt := "GELİŞTİR"
	if locked:
		txt = "ÖNCE: " + game.data.up(D.UPGRADES[u["need"]]["name"])
	elif maxed:
		txt = "TAMAM"
	var b := _button(txt, 16 if locked else 18, "primary" if ok else "normal", "lock" if locked else ("check" if maxed else "wrench"))
	b.custom_minimum_size = Vector2(150 if not locked else 0, 50)
	b.disabled = not ok
	b.pressed.connect(func(): game.buy(uid))
	if maxed:      # bitmiş yükseltme: düğmesiz, kısa kart
		b.queue_free()
		row.add_child(_icon("check", 24, AMBER))
		v.add_child(row)
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		return card
	if locked:
		row.remove_child(eff)
		eff.queue_free()
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(b)
	v.add_child(row)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if uid == bought:
		card.modulate = Color(1.9, 1.7, 1.3)
		card.create_tween().tween_property(card, "modulate", Color.WHITE, 0.45)
	return card


# ------------------------------------------------------------------ ekip
func _portrait(body: String, size := Vector2(84, 84)) -> Control:
	var p := _plate("inset", 4)
	# gövde başına bir fotoğraf (tools/blender/portraits.py)
	var t := TextureRect.new()
	t.texture = load("res://assets/ui/portraits/%s.png" % body)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	t.custom_minimum_size = size
	t.size_flags_vertical = Control.SIZE_EXPAND_FILL      # yüksek çerçeveyi doldurur
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(t)
	return p


func _stat_row(name: String, val: float, mx: float, text: String, col := AMBER, fs := 16, w := 130) -> Control:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	var l := _label(name, fs, DIM, "bold")
	l.custom_minimum_size = Vector2(fs * 4.4, 0)
	h.add_child(l)
	var b := _bar(col, w, 10)
	b.value = clampf(val / mx, 0.0, 1.0)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(b)
	h.add_child(_label(text, fs, PAPER, "bold"))
	return h


# ------------------------------------------------------------------ yağma seferi
var sefer_dest := ""
var sefer_sel: Array = []


func _fill_expedition() -> void:
	var D = game.data
	var ex: Dictionary = game.expedition()
	var nmeds: int = int(game.state.get("meds", 0))
	var ngr: int = int(game.state.get("bonus_gren", 0))
	panel_body.add_child(_info_line("cross", "Elde ilaç %d (yaralı başına sabah bir gün kazandırır), sefer bombası %d. Yaralılar seferde ve siperde olmaz; revir iyileşmeyi hızlandırır." % [nmeds, ngr]))
	if game.train_done():
		panel_body.add_child(_info_line("train", "Tren hazır. Bu gece kimse şehre inmiyor: herkes siperde."))
		return
	if not ex.is_empty():
		var E: Dictionary = D.EXPEDITIONS[ex["dest"]]
		var card := _plate("card_hi", 12)
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 12)
		card.add_child(h)
		h.add_child(_place_pic(ex["dest"]))
		var v := VBoxContainer.new()
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.add_child(_label("BU GECE: " + game.data.up(E["name"]), 22, AMBER, "head"))
		var nm := []
		for c in game.crew():
			if ex["men"].has(int(c["id"])):
				nm.append(c["name"])
		v.add_child(_label("Yola çıkanlar: " + ", ".join(nm), 16, PAPER))
		v.add_child(_label("Kişi başı yaralanma %%%d · ölüm %%%d" % [int(game.expedition_odds(ex["dest"], ex["men"]) * 100), int(game.expedition_odds(ex["dest"], ex["men"]) * 25)], 17, DIM))
		h.add_child(v)
		var cb := _button("İPTAL", 17, "normal", "")
		cb.custom_minimum_size = Vector2(130, 52)
		cb.pressed.connect(func():
			game.cancel_expedition()
			_fill_panel("sefer"))
		h.add_child(cb)
		panel_body.add_child(card)
		return
	var night: int = game.day_n()
	for id in D.EXPEDITION_ORDER:
		var E: Dictionary = D.EXPEDITIONS[id]
		var locked: bool = night < int(E["from"])
		var eid: String = id
		var on: bool = sefer_dest == id and not locked
		var card := _plate("card_hi" if on else "card", 12)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 4)
		card.add_child(v)
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 10)
		h.add_child(_place_pic(id, locked))
		var tv := VBoxContainer.new()
		tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tv.add_theme_constant_override("separation", 0)
		tv.add_child(_label(game.data.up(E["name"]), 21, DIM if locked else PAPER, "headm"))
		var dl := _label(("%d. geceden sonra yol açılır." % int(E["from"])) if locked else E["desc"], 18, DIM)
		dl.autowrap_mode = TextServer.AUTOWRAP_WORD
		tv.add_child(dl)
		h.add_child(tv)
		var rv := VBoxContainer.new()
		rv.custom_minimum_size = Vector2(318, 0)
		rv.add_theme_constant_override("separation", 1)
		var rk: float = float(E["risk"])
		rv.add_child(_stat_row("Tehlike", rk, 0.6, ["Düşük", "Orta", "Yüksek", "Ölümcül"][clampi(int(rk / 0.15), 0, 3)], RED if rk > 0.35 else AMBER))
		var loot := "Hurda %d-%d" % [E["scrap"][0], E["scrap"][1]]
		if int(E["parts"][1]) > 0:
			loot += " · parça %d-%d" % [E["parts"][0], E["parts"][1]]
		if int(E["gren"][1]) > 0:
			loot += " · bomba"
		if int(E["meds"][1]) > 0:
			loot += " · ilaç"
		rv.add_child(_label(loot, 17, STEEL))
		rv.add_child(_label("Ekip: %d-%d kişi" % [E["min"], E["max"]], 17, DIM))
		h.add_child(rv)
		v.add_child(h)
		if not locked:
			var pick := Button.new()
			pick.flat = true
			pick.focus_mode = Control.FOCUS_NONE
			pick.set_anchors_preset(Control.PRESET_FULL_RECT)
			pick.mouse_filter = Control.MOUSE_FILTER_PASS
			if not on:
				pick.pressed.connect(func():
					game.sfx.play("click", -10.0)
					sefer_dest = eid
					sefer_sel = []
					_fill_panel("sefer"))
				card.add_child(pick)
		if on:
			v.add_child(_hazard(4))
			var mg := GridContainer.new()
			mg.columns = 4
			mg.add_theme_constant_override("h_separation", 6)
			mg.add_theme_constant_override("v_separation", 6)
			var n_ok := 0
			for c in game.crew():
				var cid: int = int(c["id"])
				var inj: bool = not game.member_ready(c)
				var sel: bool = sefer_sel.has(cid)
				var b := _button(("%s (yaralı)" % c["name"]) if inj else String(c["name"]), 18, "green" if sel else "normal", "check" if sel else "")
				b.custom_minimum_size = Vector2(0, 46)
				b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				b.disabled = inj or (not sel and sefer_sel.size() >= int(E["max"]))
				if not inj:
					n_ok += 1
				b.pressed.connect(func():
					if sefer_sel.has(cid):
						sefer_sel.erase(cid)
					else:
						sefer_sel.append(cid)
					game.sfx.play("click", -10.0)
					_fill_panel("sefer"))
				mg.add_child(b)
			v.add_child(mg)
			var fh := HBoxContainer.new()
			fh.add_theme_constant_override("separation", 10)
			var n: int = sefer_sel.size()
			var info := "Kimi göndereceğini seç."
			if n > 0:
				var r: float = game.expedition_odds(id, sefer_sel)
				info = "%d kişi · kişi başı yaralanma %%%d, ölüm %%%d. Bu gece siperde %d adam kalır." % [n, int(r * 100), int(r * 25), game.defenders_tonight().size() - n]
			if n_ok < int(E["min"]):
				info = "Sağlam adam yetmiyor: en az %d kişi gerek." % int(E["min"])
			var il := _label(info, 18, PAPER)
			il.autowrap_mode = TextServer.AUTOWRAP_WORD
			il.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			fh.add_child(il)
			var go := _button("YOLA ÇIKAR", 18, "primary", "target")
			go.custom_minimum_size = Vector2(210, 54)
			go.disabled = n < int(E["min"]) or n > int(E["max"])
			go.pressed.connect(func():
				game.plan_expedition(eid, sefer_sel)
				sefer_dest = ""
				sefer_sel = []
				_fill_panel("sefer"))
			fh.add_child(go)
			v.add_child(fh)
		panel_body.add_child(card)


## Sefer yerinin fotoğrafı (assets/ui/places); yol kapalıysa karanlık ve kilitli.
func _place_pic(id: String, locked := false) -> Control:
	var p := _plate("inset", 3)
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var t := TextureRect.new()
	t.texture = load("res://assets/ui/places/%s.webp" % id)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	t.custom_minimum_size = Vector2(196, 78)
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(t)
	if locked:
		t.modulate = Color(0.3, 0.3, 0.32)
		var k := _icon("lock", 30, PAPER)
		k.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		k.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		p.add_child(k)
	return p


## Silahın yandan resmi (tools/blender/guncards.py); kilitliyse karaltı.
func _gun_pic(w: String, size: Vector2, unlocked := true) -> Control:
	var t := TextureRect.new()
	var f := "res://assets/ui/guns/%s.png" % w
	if ResourceLoader.exists(f):
		t.texture = load(f)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.custom_minimum_size = size
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if not unlocked:
		t.modulate = Color(0.16, 0.15, 0.14, 0.9)
	return t


# ------------------------------------------------------------------ tren
func _fill_train() -> void:
	var D = game.data
	var tr: Dictionary = game.train()
	var step: int = tr["step"]
	var nph: int = D.TRAIN_PHASES.size()
	var cur_ph: int = mini(step / D.STEPS_PER_PHASE, nph - 1)
	# evre şeridi
	var strip := HBoxContainer.new()
	strip.add_theme_constant_override("separation", 6)
	for i in nph:
		var done: bool = step >= (i + 1) * D.STEPS_PER_PHASE
		var on: bool = i == cur_ph and not game.train_done()
		var p := _plate("tab_on" if on else ("card_hi" if done else "card"), 8)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 2)
		p.add_child(v)
		var hh := HBoxContainer.new()
		hh.add_child(_icon("check" if done else ("clock" if on else "lock"), 16, GREEN if done else (ON_TAB if on else DIM)))
		hh.add_child(_label(" EVRE %d" % (i + 1), 14, ON_TAB if on else (PAPER if done else DIM), "head"))
		v.add_child(hh)
		var nl := _label(D.TRAIN_PHASES[i]["name"], 17, ON_TAB if on else (PAPER if done else DIM), "bold")
		nl.autowrap_mode = TextServer.AUTOWRAP_WORD
		v.add_child(nl)
		var pb := _bar(GREEN if done else AMBER, 0, 5)
		pb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pb.value = clampf(float(step - i * D.STEPS_PER_PHASE) / D.STEPS_PER_PHASE, 0.0, 1.0)
		v.add_child(pb)
		strip.add_child(p)
	panel_body.add_child(strip)
	var tot := _label("Toplam ilerleme: %d / %d iş   ·   Elde %d tren parçası   ·   Parça: her sabah 1, iri zombilerden ve dev zombiden düşer." % [step, D.TRAIN_STEPS.size(), int(game.state.get("parts", 0))], 17, DIM, "bold")
	tot.autowrap_mode = TextServer.AUTOWRAP_WORD
	tot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var th := HBoxContainer.new()
	th.add_theme_constant_override("separation", 12)
	th.add_child(tot)
	var mb := _button("YOLCULUK HARİTASI", 17, "normal", "target")
	mb.custom_minimum_size = Vector2(220, 50)
	mb.pressed.connect(func(): game.story.peek())
	th.add_child(mb)
	panel_body.add_child(th)
	if game.train_done():
		var p := _plate("card_hi", 16)
		var v := VBoxContainer.new()
		p.add_child(v)
		v.add_child(_label("TREN HAZIR", 30, AMBER, "head"))
		v.add_child(_label(D.C["last"], 17, PAPER))
		var go := _button("SON GECEYE GİR", 22, "primary", "moon")
		go.custom_minimum_size = Vector2(0, 64)
		go.pressed.connect(func():
			close_panel()
			game.start_night())
		v.add_child(go)
		panel_body.add_child(p)
		return
	# şu anki evrenin işleri
	panel_body.add_child(_section("Evre %d: %s" % [cur_ph + 1, D.TRAIN_PHASES[cur_ph]["name"]], "train"))
	panel_body.add_child(_label(D.TRAIN_PHASES[cur_ph]["desc"], 16, DIM))
	for k in D.STEPS_PER_PHASE:
		var i: int = cur_ph * D.STEPS_PER_PHASE + k
		var st: Dictionary = D.TRAIN_STEPS[i]
		var done2: bool = i < step
		var working: bool = int(tr["work"]) == i
		var next: bool = i == step and not working
		var card := _plate("card_hi" if (next or working) else "card", 12)
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 10)
		card.add_child(h)
		h.add_child(_icon("check" if done2 else ("clock" if working else ("wrench" if next else "lock")), 30,
			GREEN if done2 else (AMBER if working or next else DIM)))
		var v := VBoxContainer.new()
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.add_theme_constant_override("separation", 0)
		v.add_child(_label("%d. %s" % [i + 1, st["name"]], 20, PAPER if not done2 else DIM, "headm"))
		var dl := _label(st["desc"], 18, DIM)
		dl.autowrap_mode = TextServer.AUTOWRAP_WORD
		v.add_child(dl)
		if working:
			var pb := _bar(AMBER, 0, 8)
			pb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			pb.value = 1.0 - float(tr["days"]) / maxf(1.0, float(st["days"]))
			v.add_child(pb)
		h.add_child(v)
		if done2:
			h.add_child(_label("TAMAM", 16, GREEN, "head"))
		elif working:
			h.add_child(_label("SÜRÜYOR · %d GÜN" % int(tr["days"]), 16, AMBER, "head"))
		else:
			var cc := _chip("scrap", str(st["cost"]), Color(0.85, 0.75, 0.6), 16)
			if int(st["cost"]) > int(game.state["scrap"]):
				(cc[1] as Label).add_theme_color_override("font_color", RED)
			h.add_child(cc[0])
			if int(st["parts"]) > 0:
				var pc := _chip("parts", str(st["parts"]), STEEL, 16)
				if int(st["parts"]) > int(game.state.get("parts", 0)):
					(pc[1] as Label).add_theme_color_override("font_color", RED)
				h.add_child(pc[0])
			h.add_child(_chip("clock", "%d gün" % int(st["days"]), PAPER, 16)[0])
			if next:
				var can: bool = int(tr["work"]) < 0 and int(game.state["scrap"]) >= int(st["cost"]) and int(game.state.get("parts", 0)) >= int(st["parts"])
				var b := _button("İŞE BAŞLA", 17, "primary" if can else "normal", "wrench")
				b.custom_minimum_size = Vector2(150, 52)
				b.disabled = not can
				b.pressed.connect(func(): game.start_train_work())
				h.add_child(b)
		panel_body.add_child(card)
	if int(tr["work"]) >= 0:
		panel_body.add_child(_info_line("clock", "Ustalar çalışıyor. İş sabahları ilerler; aynı anda tek iş yürür. Geceyi atlat."))


# ------------------------------------------------------------------ tam ekranlar
## Ekibin konuşmaları ve telsiz: gece ekranında, düğmelerin altında.
func add_talk(front) -> void:
	var t := Talk.new()
	front.talk = t
	night_box.add_child(t)
	night_box.move_child(t, 0)
	t.setup(front, self)


func _hide_all() -> void:
	night_box.visible = false
	day_box.visible = false
	panel.visible = false
	screen.visible = false
	for c in screen.get_children():
		c.queue_free()


func _screen_box(dim := 0.72, plate := true) -> VBoxContainer:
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
	v.add_theme_constant_override("separation", 12)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	if plate:
		var p := _plate("plate", 26)
		p.custom_minimum_size = Vector2(760, 0)
		p.add_child(v)
		cc.add_child(p)
	else:
		cc.add_child(v)
	screen.modulate.a = 0.0
	screen.create_tween().tween_property(screen, "modulate:a", 1.0, 0.4)
	return v


func _center(l: Label) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l


func _ccenter(c: Control) -> CenterContainer:
	var cc := CenterContainer.new()
	cc.add_child(c)
	return cc


func show_title(has_save: bool) -> void:
	_hide_all()
	top.visible = false
	btn_sound.visible = false
	var v := _screen_box(0.4, false)
	v.add_theme_constant_override("separation", 6)
	v.add_child(_center(_label("SON TREN", 96, AMBER, "logo")))
	var hz := _hazard(10)
	hz.custom_minimum_size = Vector2(520, 10)
	v.add_child(_ccenter(hz))
	v.add_child(_center(_label("H A Y D A R P A Ş A", 34, PAPER, "head")))
	var sub := _center(_label("İstanbul düştü. Garda hurda bir lokomotif, bir tüfek ve sen kaldın.\nGece siperi tut, gündüz treni ayağa kaldır. Işığını gören sağ kalanlar sana katılacak, tren hazır olunca Anadolu'ya kalkacaksınız.", 19, Color(0.85, 0.8, 0.72)))
	v.add_child(sub)
	var sp := Control.new()
	sp.custom_minimum_size = Vector2(0, 14)
	v.add_child(sp)
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 16)
	if has_save:
		var c := _button("DEVAM ET", 24, "primary", "train")
		c.custom_minimum_size = Vector2(250, 70)
		c.pressed.connect(func(): game.continue_game())
		h.add_child(c)
	var n := _button("YENİ OYUN", 24, "normal" if has_save else "primary", "sun")
	n.custom_minimum_size = Vector2(250, 70)
	n.pressed.connect(func(): menu.open(menu.difficulty_page))
	h.add_child(n)
	var c = game.career
	var open: bool = c.endless_open()
	var en := _button("SONSUZ SAVUNMA", 24, "normal", "inf" if open else "lock")
	en.custom_minimum_size = Vector2(290, 70)
	if not open:
		en.add_theme_color_override("font_color", DIM)
	en.pressed.connect(func(): menu.open(menu.endless_page))
	h.add_child(en)
	v.add_child(h)
	var h2 := HBoxContainer.new()
	h2.alignment = BoxContainer.ALIGNMENT_CENTER
	h2.add_theme_constant_override("separation", 12)
	for q in [["REKORLAR", "cup", menu.records_page], ["BAŞARIMLAR  %d/%d" % [c.done_n(), c.FEATS.size()], "medal", menu.feats_page], ["AYARLAR", "gear", menu.settings_page]]:
		var b := _button(q[0], 19, "normal", q[1])
		b.custom_minimum_size = Vector2(200, 58)
		b.pressed.connect(func(): menu.open(q[2]))
		h2.add_child(b)
	v.add_child(h2)
	# menü sayfası açıkken başlık yazıları panelin yanlarından taşmasın
	var hush := func(): v.visible = not menu.visible
	menu.visibility_changed.connect(hush)
	v.tree_exiting.connect(func(): menu.visibility_changed.disconnect(hush))
	hush.call()


func show_results(n: int, st: Dictionary, extra: Array) -> void:
	_hide_all()
	top.visible = true
	set_top("ŞAFAK")
	var v := _screen_box(0.55)
	v.add_child(_center(_label("GECE %d ATLATILDI" % n, 44, AMBER, "head")))
	v.add_child(_hazard(8))
	var acc: float = 0.0 if st["shots"] == 0 else float(st["hits"]) / st["shots"]
	var g := GridContainer.new()
	g.columns = 3
	g.add_theme_constant_override("h_separation", 10)
	g.add_theme_constant_override("v_separation", 8)
	for it in [["skull", "Leş", str(st["kills"])], ["scrap", "Hurda", "+%d" % st["scrap"]], ["parts", "Parça", "+%d" % int(st.get("parts", 0))],
			["speed", "En uzun seri", str(st.get("combo", 0))], ["target", "İsabet", "%%%d" % int(acc * 100)], ["shield", "Siper", "%%%d" % int(st.get("bar", 1.0) * 100)]]:
		var p := _plate("inset", 10)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var hh := HBoxContainer.new()
		hh.add_theme_constant_override("separation", 8)
		p.add_child(hh)
		hh.add_child(_icon(it[0], 26, AMBER))
		var vv := VBoxContainer.new()
		vv.add_theme_constant_override("separation", -4)
		vv.add_child(_label(it[1], 16, DIM, "bold"))
		vv.add_child(_label(it[2], 24, PAPER, "head"))
		hh.add_child(vv)
		g.add_child(p)
	v.add_child(g)
	var lines: VBoxContainer = v
	if extra.size() > 6:      # uzun rapor: düğme ekranda kalsın, satırlar kayan listede
		var sc := TouchScroll.new()
		sc.blocked = func(): return menu.is_open() or fade_rect.visible
		sc.custom_minimum_size = Vector2(0, 236)
		lines = VBoxContainer.new()
		lines.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		lines.add_theme_constant_override("separation", 9)
		sc.add_child(lines)
		v.add_child(sc)
	for e in extra:
		var col := PAPER
		var es: String = e
		if es.contains("düştü") or es.contains("kaybettik") or es.contains("dönmedi"):
			col = RED
		elif es.contains("yaralı") or es.contains("yatacak"):
			col = AMBER
		elif es.begins_with("Sefer"):
			col = STEEL
		elif es.contains("terfi") or es.contains("tamamlandı") or es.contains("EVRE"):
			col = GREEN
		elif es.begins_with("Gece görevi"):
			col = GREEN if es.contains("başarıldı") else DIM
		elif es.begins_with("Tren"):
			col = STEEL
		var l := _label("•  " + es, 18, col, "bold")
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
		lines.add_child(l)
	var b := _button("GÜNDÜZE GEÇ", 24, "primary", "sun")
	b.custom_minimum_size = Vector2(280, 68)
	b.pressed.connect(func(): game.go_day())
	v.add_child(_ccenter(b))


## Sabah olayı: olayın kendi resmi, kısa metin ve bedeli açık yazılmış cevaplar.
func show_event() -> void:
	var ev: Dictionary = game.state["event"]
	var e: Dictionary = Events.by_id(ev["id"])
	if e.is_empty():
		game.state.erase("event")
		return
	var v := _event_card(e)
	v.add_child(_event_text(Events.fill(ev, e["text"])))
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 14)
	for i in e["opts"].size():
		var o: Dictionary = e["opts"][i]
		var c := VBoxContainer.new()
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.add_theme_constant_override("separation", 5)
		var b := _button(game.data.up(o["t"]), 19, "primary" if i == 0 else "normal")
		b.custom_minimum_size = Vector2(0, 64)
		b.disabled = not Events.can_pick(game, o)
		b.pressed.connect(func(): _event_done(e, i))
		c.add_child(b)
		var l := _center(_label(Events.hint(o), 17, DIM, "bold"))
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
		c.add_child(l)
		h.add_child(c)
	v.add_child(h)
	if game.sfx.voice("ev_%s_0" % ev["id"]) <= 0.0 or e["tag"] == "TELSİZ":      # kapıya, rıhtıma gelen kendi sesiyle konuşur
		game.sfx.play("radio", -14.0)


func _event_card(e: Dictionary) -> VBoxContainer:
	var v := _screen_box(0.62)
	var t := TextureRect.new()
	t.texture = load("res://assets/ui/events/%s.webp" % e["id"])
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	t.custom_minimum_size = Vector2(0, 220)
	v.add_child(t)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	var tag := _plate("inset", 8)
	tag.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tag.add_child(_label(e["tag"], 17, AMBER, "bold"))
	h.add_child(tag)
	h.add_child(_label(e["title"], 34, PAPER, "head"))
	v.add_child(h)
	return v


func _event_text(s: String) -> Label:
	var l := _label(s, 20, Color(0.88, 0.84, 0.76))
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	l.custom_minimum_size = Vector2(700, 0)
	return l


func _event_done(e: Dictionary, i: int) -> void:
	var r: Array = Events.pick(game, i)
	game.sfx.voice("")
	var v := _event_card(e)
	v.add_child(_event_text(r[0]))
	if not r[1].is_empty():
		var l := _center(_label(", ".join(r[1]), 21, AMBER, "head"))
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
		v.add_child(l)
	var b := _button("GÜNE BAŞLA", 22, "primary", "sun")
	b.custom_minimum_size = Vector2(260, 64)
	b.pressed.connect(func():
		screen.visible = false
		refresh_day())
	v.add_child(_ccenter(b))


func show_gameover(n: int, kept := 0) -> void:
	_hide_all()
	var v := _screen_box(0.78)
	var road: bool = game.front.ride.on
	v.add_child(_center(_label("TREN DURDU" if road else game.data.C["fall"], 50, RED, "head")))
	v.add_child(_hazard(8))
	if road:
		v.add_child(_center(_label("Vagonu parçaladılar." if game.front.bar.total_frac() <= 0.0 else "Kahraman yolda düştü.", 20, PAPER)))
	else:
		v.add_child(_center(_label("Kahraman %d. gecede hattı tutamadı." % n, 20, PAPER)))
	if kept > 0:
		v.add_child(_center(_label(("Toplanan hurdanın yarısı kurtarıldı: +%d. Vagonu onarıp yeniden dene." if road else "Toplanan hurdanın yarısı kurtarıldı: +%d. Siperi güçlendirip yeniden dene.") % kept, 18, AMBER, "bold")))
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 16)
	var r := _button("YOLA DEVAM ET" if road else "GÜNDÜZE DÖN, TEKRAR DENE", 20, "primary", "train" if road else "sun")
	r.custom_minimum_size = Vector2(340, 66)
	r.pressed.connect(func(): game.continue_game())
	h.add_child(r)
	var n2 := _button("YENİ OYUN", 20, "normal")
	n2.custom_minimum_size = Vector2(200, 66)
	n2.pressed.connect(func(): menu.open(menu.difficulty_page))
	h.add_child(n2)
	v.add_child(h)


## Final sinematiği: üst/alt sinema şeritleri; arayüz gizli.
func show_ending() -> void:
	_hide_all()
	top.visible = false
	chip_parts.visible = false
	chip_crew.visible = false
	btn_sound.visible = false
	screen.visible = true
	for side in [0, 1]:
		var bar := ColorRect.new()
		bar.color = Color(0, 0, 0, 1)
		bar.set_anchors_preset(Control.PRESET_TOP_WIDE if side == 0 else Control.PRESET_BOTTOM_WIDE)
		bar.custom_minimum_size = Vector2(0, 0)
		bar.offset_top = 0.0 if side == 0 else -0.0
		bar.offset_bottom = 0.0
		screen.add_child(bar)
		var tw := bar.create_tween()
		if side == 0:
			tw.tween_property(bar, "offset_bottom", 64.0, 1.2).set_trans(Tween.TRANS_SINE)
		else:
			tw.tween_property(bar, "offset_top", -64.0, 1.2).set_trans(Tween.TRANS_SINE)


func ending_caption(title: String, sub: String) -> void:
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	v.offset_left = -500
	v.offset_right = 500
	v.offset_top = -150
	v.offset_bottom = -70
	v.alignment = BoxContainer.ALIGNMENT_END
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(_center(_label(title, 40, AMBER, "logo")))
	v.add_child(_center(_label(sub, 19, PAPER, "bold")))
	screen.add_child(v)
	v.modulate.a = 0.0
	var tw := v.create_tween()
	tw.tween_interval(0.8)
	tw.tween_property(v, "modulate:a", 1.0, 1.0)
	tw.tween_interval(3.2)
	tw.tween_property(v, "modulate:a", 0.0, 1.0)
	tw.tween_callback(v.queue_free)


## Hazır olan son şehir de geçildi: tren yolda, kayıt duruyor. Yeni şehir oyuna eklenince DEVAM ET oraya varır.
func show_road() -> void:
	_end_page("YOL SÜRÜYOR", "Eskişehir'in ışıkları arkada kaldı. Önde bozkır, bozkırın ucunda Ankara var.\nYolculuğun devamı hazırlanıyor. Kaydın burada bekliyor.\n\n%d gece · %d leş · trende %d kişi" % [int(game.state["night"]), int(game.state.get("kills", 0)), game.crew().size() + 1], [
		["SONSUZ SAVUNMA", "inf", "primary", func(): menu.open(menu.endless_page)], ["ANA MENÜ", "train", "normal", func(): game.to_title()]])


## Kapıyı tutmayı seçen: tren onsuz gider. Kayıt seçimde durur, dilerse döner ve trene biner.
func show_stay() -> void:
	_end_page("KAPIYI TUTTUN", "Düdük Pendik'e doğru uzaklaştı. Trendekiler arkalarına bakınca bir ışık gördü.\nSabaha kadar yandı. Ertesi gece de.", [
		["SONSUZ SAVUNMA", "inf", "primary", func(): menu.open(menu.endless_page)], ["SEÇİME DÖN", "train", "normal", func(): game.continue_game()], ["ANA MENÜ", "sun", "normal", func(): game.to_title()]])


func _end_page(title: String, text: String, btns: Array) -> void:
	_hide_all()
	var v := _screen_box(0.82)
	v.add_child(_center(_label(title, 56, AMBER, "logo")))
	v.add_child(_hazard(8))
	var ep := _label(text, 20, PAPER)
	ep.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ep.custom_minimum_size = Vector2(820, 0)
	ep.autowrap_mode = TextServer.AUTOWRAP_WORD
	v.add_child(ep)
	var h := HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_theme_constant_override("separation", 14)
	for q in btns:
		var b := _button(q[0], 21, q[2], q[1])
		b.custom_minimum_size = Vector2(210, 66)
		b.pressed.connect(q[3])
		h.add_child(b)
	v.add_child(h)


## Yolculuk haritası: trenin nerede olduğu, önünde kalan yol. Dokununca kapanır.
func journey_page(km: float) -> void:
	var o := Control.new()
	o.set_anchors_preset(Control.PRESET_FULL_RECT)
	o.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(o)
	root.move_child(o, coach.get_index())
	var j := Journey.new()
	o.add_child(j)
	j.setup(self)
	j.km = km
	o.add_child(j.title(Journey.km_of("kars") - km))
	var b := _button("KAPAT", 19, "normal", "check")
	b.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	b.offset_left = -190
	b.offset_right = -34
	b.offset_top = 24
	b.offset_bottom = 80
	o.add_child(b)
	var shut := func():
		if not o.is_queued_for_deletion():
			o.queue_free()
	b.pressed.connect(shut)
	o.gui_input.connect(func(ev):
		if ev is InputEventMouseButton and ev.pressed:
			game.sfx.play("click", -10.0)
			shut.call())
	map_page = o
	o.modulate.a = 0.0
	o.create_tween().tween_property(o, "modulate:a", 1.0, 0.25)


var map_page: Control


# ------------------------------------------------------------------ bildirimler
var toast_q: Array = []             # gece sırasını bekleyen bildirimler


## Gece ekranda tek bildirim durur: yenisi, öncekinin okunması kadar bekler (üst üste yazı yığılmaz).
func toast(text: String, col := PAPER, dur := 2.2) -> void:
	if OS.get_environment("ST_TOAST") == "0":      # mağaza çekimi
		return
	if game.mode == "night" and toast_busy():
		if toasts.get_child(0).get_meta("text", "") == text or toast_q.any(func(q): return q[0] == text):
			return
		toast_q.append([text, col, dur])
		if toast_q.size() > 3:
			toast_q.pop_front()
		_toast_hurry()
		return
	_toast_show(text, col, dur)


func toast_busy() -> bool:
	return toasts.get_child_count() > 0


## Duran bildirim okunacak kadar kaldıysa yerini sıradakine bırakır.
func _toast_hurry() -> void:
	var p: Control = toasts.get_child(0)
	if p.has_meta("hurry"):
		return
	p.set_meta("hurry", true)
	var read := 1.3 + 0.032 * String(p.get_meta("text", "")).length()
	var tw := p.create_tween()
	tw.tween_interval(maxf(0.05, read - (Time.get_ticks_msec() - int(p.get_meta("t0", 0))) * 0.001))
	tw.tween_property(p, "modulate:a", 0.0, 0.25)
	tw.tween_callback(_toast_next.bind(p))


func _toast_next(p: Control) -> void:
	if not is_instance_valid(p) or p.is_queued_for_deletion():
		return
	toasts.remove_child(p)
	p.queue_free()
	if game.mode != "night":      # gece bitti: savaşın bekleyen yazıları gündüze taşmaz
		toast_q.clear()
	if not toast_q.is_empty():
		var q: Array = toast_q.pop_front()
		_toast_show(q[0], q[1], q[2])
		if not toast_q.is_empty():
			_toast_hurry()


func _toast_show(text: String, col: Color, dur: float) -> void:
	var p := _plate("card", 12)
	p.set_meta("text", text)
	p.set_meta("t0", Time.get_ticks_msec())
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	p.add_child(h)
	var stripe := ColorRect.new()
	stripe.color = col
	stripe.custom_minimum_size = Vector2(4, 0)
	stripe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(stripe)
	var l := _label(text, 18, col, "bold")
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(l)
	toasts.add_child(p)
	var tw := p.create_tween()
	tw.tween_interval(dur)
	tw.tween_property(p, "modulate:a", 0.0, 0.4)
	tw.tween_callback(_toast_next.bind(p))
	while toasts.get_child_count() > 4:
		toasts.get_child(0).free()


func _banner(title: String, sub: String, hold := 2.2) -> void:
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.position = Vector2(-420, -130)
	v.custom_minimum_size = Vector2(840, 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(_center(_label(title, 64, AMBER, "logo")))
	var hz := _hazard(8)
	hz.custom_minimum_size = Vector2(420, 8)
	hz.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(hz)
	v.add_child(_center(_label(sub, 20, PAPER, "bold")))
	root.add_child(v)
	v.modulate.a = 0.0
	var tw := v.create_tween()
	tw.tween_property(v, "modulate:a", 1.0, 0.6)
	tw.tween_interval(hold)
	tw.tween_property(v, "modulate:a", 0.0, 0.8)
	tw.tween_callback(v.queue_free)


func fade_through(col: Color, mid: Callable, dur := 0.8, hold := Callable()) -> void:
	fade_rect.color = Color(col.r, col.g, col.b, 0.0)
	fade_rect.visible = true
	fade_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	var tw := fade_rect.create_tween()
	tw.tween_property(fade_rect, "color:a", 1.0, dur * 0.5)
	tw.tween_callback(func():
		mid.call()
		_unfade(dur * 0.5, hold))


## Perde, sahnenin bütün dokuları yüklenene dek kapalı kalır (hold true dönene dek; en çok 20 sn).
func _unfade(dur: float, hold: Callable) -> void:
	var t0 := Time.get_ticks_msec()
	var ok: bool = not hold.is_valid() or hold.call()
	while not ok and Time.get_ticks_msec() - t0 < 20000:
		wait_lbl.visible = Time.get_ticks_msec() - t0 > 400
		await get_tree().process_frame
		ok = hold.call()
	wait_lbl.visible = false
	if not ok:      # çok yavaş telefon: perde açılır ama yükleme izlenmeye devam eder (yoksa gece donuk kalır)
		_keep_holding(hold)
	var tw := fade_rect.create_tween()
	tw.tween_property(fade_rect, "color:a", 0.0, dur)
	tw.tween_callback(func():
		fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		fade_rect.visible = false)


func _keep_holding(hold: Callable) -> void:
	while not hold.call():
		await get_tree().process_frame


## Ayarlardaki kare sayacı: kare hızı, işlemci süresi, dünya görüntüsünün satır sayısı, doku belleği.
func show_fps(on: bool) -> void:
	if on and fps_lbl == null:
		fps_lbl = _label("", 14, Color(0.8, 1.0, 0.8, 0.9))
		fps_lbl.position = Vector2(10, 96)
		fps_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		root.add_child(fps_lbl)
		var tm := Timer.new()
		tm.wait_time = 0.5
		tm.autostart = true
		fps_lbl.add_child(tm)
		tm.timeout.connect(func():
			fps_lbl.text = "%d kare  işlemci %.1f ms  görüntü %d  doku %d MB" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
				game.world.size.y, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0])
	if fps_lbl:
		fps_lbl.visible = on
