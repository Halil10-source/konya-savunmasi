## Hikâye ekranı: tam ekran resim ağır ağır yaklaşır, sözler altta tek tek belirir ve kendi sesiyle okunur.
## Dokunmak sıradaki söze geçer, GEÇ hepsini atlar. Bölüm kapakları, yolculuk haritası ve seçim de burada gösterilir.
##
## Sahne sözlüğü: {"pic": resim, "lines": söz anahtarı (story_text.gd), "fx": hava, "quake": bool, "dark": sönen şehir,
##   "head": üst satır, "name": bölüm adı, "place": yer, "map": [km, km], "pick": [{"t","d","icon","cb"}], "sfx": ses}
extends Control

const Text = preload("res://scripts/story_text.gd")
const Lang = preload("res://scripts/lang.gd")
const Journey = preload("res://scripts/journey.gd")
const FX := {"": 0, "toz": 1, "kar": 2, "yagmur": 3, "kor": 4}

var hud
var game
var scenes: Array = []
var done: Callable
var si := -1                # sahne
var li := -1                # söz
var lines: Array = []
var wait := 0.0             # sıradaki söze kalan süre
var t := 0.0                # sahnenin süresi
var line_t := 0.0
var pic: TextureRect
var mat: ShaderMaterial
var map: Journey
var map_title: Control
var veil: ColorRect
var text_box: VBoxContainer
var who_lbl: Label
var line_lbl: Label
var head_box: VBoxContainer
var skip_btn: Button
var pick_box: HBoxContainer
var busy := false           # sahne geçişi sürüyor
var picking := false
var out_tw: Tween


func setup(p_hud) -> void:
	hud = p_hud
	game = hud.game
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color.BLACK
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	pic = TextureRect.new()
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_SCALE
	pic.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/cinema.gdshader")
	pic.material = mat
	add_child(pic)
	map = Journey.new()
	add_child(map)
	map.setup(hud)
	map.visible = false
	head_box = VBoxContainer.new()
	head_box.add_theme_constant_override("separation", 2)
	head_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(head_box)
	text_box = VBoxContainer.new()
	text_box.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	text_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	text_box.offset_left = 120
	text_box.offset_right = -120
	text_box.offset_bottom = -46
	text_box.offset_top = -46
	text_box.alignment = BoxContainer.ALIGNMENT_END
	text_box.add_theme_constant_override("separation", 2)
	text_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(text_box)
	who_lbl = hud._center(hud._label("", 18, hud.AMBER, "head"))
	who_lbl.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	text_box.add_child(who_lbl)
	line_lbl = hud._center(hud._label("", 27, Color(0.96, 0.93, 0.86), "bold"))
	line_lbl.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	line_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD
	line_lbl.add_theme_constant_override("outline_size", 7)
	text_box.add_child(line_lbl)
	pick_box = HBoxContainer.new()
	pick_box.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	pick_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	pick_box.offset_left = 150
	pick_box.offset_right = -150
	pick_box.offset_bottom = -34
	pick_box.offset_top = -34
	pick_box.alignment = BoxContainer.ALIGNMENT_CENTER
	pick_box.add_theme_constant_override("separation", 28)
	pick_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(pick_box)
	veil = ColorRect.new()
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.color = Color(0, 0, 0, 1)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(veil)
	skip_btn = hud._button("GEÇ", 17, "normal", "speed")
	skip_btn.custom_minimum_size = Vector2(112, 48)
	skip_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	skip_btn.offset_left = -146
	skip_btn.offset_right = -34
	skip_btn.offset_top = 24
	skip_btn.offset_bottom = 72
	skip_btn.modulate.a = 0.8
	skip_btn.pressed.connect(skip)
	add_child(skip_btn)


func on() -> bool:
	return visible


## Sahneleri sırayla oynatır; bitince cb çağrılır (perde kapalıyken: çağıran yeni sahneyi kurup open_out ile açar).
func play(list: Array, cb: Callable) -> void:
	scenes = list
	done = cb
	si = -1
	busy = false
	picking = false
	if out_tw:
		out_tw.kill()
	modulate.a = 1.0
	visible = true
	veil.color.a = 1.0
	hud._hide_all()
	hud.top.visible = false
	hud.btn_sound.visible = false
	hud.chip_parts.visible = false
	hud.chip_crew.visible = false
	for s in list:      # ilk geçişlerde takılmasın
		if s.has("pic"):
			ResourceLoader.load_threaded_request(_path(s["pic"]))
	_next_scene()


func _path(n: String) -> String:
	return "res://assets/ui/story/%s.webp" % n


func _next_scene() -> void:
	if busy:
		return
	busy = true
	game.sfx.voice("")
	var tw := create_tween()
	tw.tween_property(veil, "color:a", 1.0, 0.55 if si >= 0 else 0.01)
	tw.tween_callback(_enter_scene)


func _enter_scene() -> void:
	si += 1
	busy = false
	for c in head_box.get_children() + pick_box.get_children():
		c.queue_free()
	if is_instance_valid(map_title):
		map_title.queue_free()
	who_lbl.text = ""
	line_lbl.text = ""
	if si >= scenes.size():
		_finish()
		return
	var s: Dictionary = scenes[si]
	skip_btn.visible = true
	t = 0.0
	li = -1
	lines = Text.LINES.get(s.get("lines", ""), [])
	map.visible = s.has("map")
	pic.visible = not map.visible
	if s.has("pic"):
		pic.texture = ResourceLoader.load_threaded_get(_path(s["pic"])) if ResourceLoader.load_threaded_get_status(_path(s["pic"])) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE else load(_path(s["pic"]))
		mat.set_shader_parameter("fx", FX[s.get("fx", "")])
		mat.set_shader_parameter("lit", 2.1 if s.get("dark", false) else 1.0)
		mat.set_shader_parameter("side", 1.0 if s.has("name") else 0.0)
		mat.set_shader_parameter("flick", float(s.get("flick", 0.0)))
	_head(s)
	if s.has("sfx"):
		game.sfx.play(s["sfx"][0], float(s["sfx"][1]))
	wait = 0.9 if not s.has("name") else 2.2
	if s.has("map"):
		var m: Array = s["map"]
		map.travel(float(m[0]), float(m[1]), 3.4)
		wait = 5.4
		map_title = map.title(Journey.km_of("kars") - float(m[1]))
		add_child(map_title)
		move_child(map_title, veil.get_index())
	var tw := create_tween()
	tw.tween_property(veil, "color:a", 0.0, 0.9)
	_move()


## Bölüm adı: solda, resmin üstünde.
func _head(s: Dictionary) -> void:
	if not s.has("name"):
		return
	head_box.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	head_box.grow_vertical = Control.GROW_DIRECTION_BOTH
	head_box.offset_left = 84
	head_box.add_child(hud._label(s["head"], 24, hud.PAPER, "head"))
	var nm: Label = hud._label(s["name"], 74, hud.AMBER, "logo")
	nm.add_theme_constant_override("outline_size", 10)
	head_box.add_child(nm)
	var hz: TextureRect = hud._hazard(9)
	hz.custom_minimum_size = Vector2(360, 9)
	hz.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	head_box.add_child(hz)
	head_box.add_child(hud._label(s["place"], 24, hud.PAPER, "headm"))
	head_box.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_interval(0.5)
	tw.tween_property(head_box, "modulate:a", 1.0, 0.9)


func _process(dt: float) -> void:
	if not visible or si < 0 or si >= scenes.size():
		return
	t += dt
	line_t += dt
	_move()
	if busy or picking:
		return
	wait -= dt
	if wait <= 0.0:
		_next_line()


## Resim ağır ağır yaklaşır; depremde sarsılır, şehrin ışıkları mahalle mahalle söner.
func _move() -> void:
	if not pic.visible or pic.texture == null:
		return
	var s: Dictionary = scenes[si]
	var ts := pic.texture.get_size()
	var k := maxf(size.x / ts.x, size.y / ts.y) * (1.05 + 0.07 * (1.0 - exp(-t * 0.09)))
	var sz := ts * k
	var o := (size - sz) * 0.5
	o.x += (o.x * 0.35) * sin(t * 0.045 + (1.6 if si % 2 == 0 else -1.6)) 
	if s.get("quake", false):
		var q := smoothstep(0.6, 1.4, t) * (1.0 - smoothstep(3.4, 5.6, t))
		o += Vector2(sin(t * 41.0) + 0.6 * sin(t * 67.0), 0.7 * sin(t * 53.0) + 0.5 * sin(t * 31.0)) * 6.5 * q
	if s.get("dark", false):
		var l := 2.1
		for q in [[2.4, 0.35], [3.1, 0.4], [3.7, 0.3], [4.8, 0.4]]:
			l -= q[1] * smoothstep(q[0], q[0] + 0.08, t)
		mat.set_shader_parameter("lit", l)
		mat.set_shader_parameter("flick", 1.0 if t > 1.4 and t < 5.0 else 0.0)
	pic.position = o
	pic.size = sz
	mat.set_shader_parameter("asp", ts.x / ts.y)


func _next_line() -> void:
	li += 1
	if li >= lines.size():
		if scenes[si].has("pick"):
			_show_pick()
		else:
			_next_scene()
		return
	var e: Array = lines[li]
	var en := 1 if Lang.en() else 0
	who_lbl.text = Text.WHO[e[0]][en]
	who_lbl.visible = who_lbl.text != ""
	line_lbl.text = e[1 + en]
	text_box.modulate.a = 0.0
	create_tween().tween_property(text_box, "modulate:a", 1.0, 0.35)
	line_t = 0.0
	var voiced: float = game.sfx.voice("%s_%d" % [scenes[si]["lines"], li])
	wait = maxf(voiced + (0.55 if li < lines.size() - 1 else 1.1), 1.5 + 0.05 * line_lbl.text.length())


func _gui_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		tap()


func tap() -> void:
	if busy or picking or si < 0 or t < 0.4 or (li >= 0 and line_t < 0.3):
		return
	game.sfx.voice("")
	wait = 0.0


## Geri tuşu ve GEÇ: seçim varsa ona atlar, yoksa biter.
func skip() -> void:
	if busy or picking or si < 0 or si >= scenes.size():
		return
	game.sfx.voice("")
	for i in range(si, scenes.size()):
		if scenes[i].has("pick"):
			if i == si:
				li = lines.size()
				who_lbl.text = ""
				line_lbl.text = ""
				_show_pick()
			else:
				si = i - 1
				_next_scene()
			return
	si = scenes.size() - 1
	_next_scene()


func _show_pick() -> void:
	picking = true
	skip_btn.visible = false
	who_lbl.text = ""
	line_lbl.text = ""
	for o in scenes[si]["pick"]:
		var v := VBoxContainer.new()
		v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.add_theme_constant_override("separation", 7)
		var b: Button = hud._button(o["t"], 27, o.get("kind", "normal"), o["icon"])
		b.custom_minimum_size = Vector2(0, 80)
		b.pressed.connect(func():
			if busy:
				return
			picking = false
			_leave(o["cb"]))
		v.add_child(b)
		var l: Label = hud._center(hud._label(o["d"], 22, hud.PAPER, "bold"))
		l.autowrap_mode = TextServer.AUTOWRAP_WORD
		l.custom_minimum_size = Vector2(0, 52)
		v.add_child(l)
		pick_box.add_child(v)
	pick_box.modulate.a = 0.0
	create_tween().tween_property(pick_box, "modulate:a", 1.0, 0.5)


## Seçimden çıkış: perde iner, seçimin işi kapalı perdenin ardında yapılır.
func _leave(cb: Callable) -> void:
	busy = true
	game.sfx.voice("")
	var tw := create_tween()
	tw.tween_property(veil, "color:a", 1.0, 0.6)
	tw.tween_callback(func():
		busy = false
		si = scenes.size()
		_finish(cb))


func _finish(cb := Callable()) -> void:
	var c: Callable = cb if cb.is_valid() else done
	for q in pick_box.get_children() + head_box.get_children():
		q.queue_free()
	pic.texture = null
	map.visible = false
	scenes = []
	si = -1
	if c.is_valid():
		c.call()


## Perde kapalıyken arkada yeni ekran kuruldu: perde kalkar, hikâye ekranı kapanır.
func open_out(dur := 0.9, hold := Callable()) -> void:
	var t0 := Time.get_ticks_msec()
	while hold.is_valid() and not hold.call() and Time.get_ticks_msec() - t0 < 20000:
		await get_tree().process_frame
	pic.visible = false
	out_tw = create_tween()
	out_tw.tween_property(self, "modulate:a", 0.0, dur)
	out_tw.tween_callback(shut)


## Hemen kapanır (ana menüye dönerken).
func shut() -> void:
	if out_tw:
		out_tw.kill()
	visible = false
	modulate.a = 1.0
	busy = false
	picking = false
	scenes = []
	si = -1
