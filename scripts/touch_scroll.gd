## Parmakla kaydırılan liste. Dokunuş bir karta ya da düğmeye denk gelse bile liste sürüklenir: parmak biraz
## kayınca düğmenin basışı iptal edilir, bırakınca liste savrulup yavaşlar. Kaydırma çubuğu da tutulabilir.
## (Godot'nun kendi kaydırması, dokunuşu yutan kartların üstünde çalışmıyor.)
extends ScrollContainer

const SLOP := 11.0           # bu kadar kaymadan önce dokunuş sayılır
const FRICTION := 3.2
const VMAX := 5200.0

var blocked := Callable()    # true dönerse (üstte başka pencere varsa) dokunuşlara karışmaz
var down := false
var drag := false
var eat := false             # savrulurken dokunup durdurdu: düğmeye basmış sayılmaz
var fake := false
var start := Vector2.ZERO
var base := 0.0
var pos_f := 0.0
var vel := 0.0
var trail: Array = []
var over: Control


func _init() -> void:
	horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll_deadzone = 1000000      # yerleşik sürükleme kapalı
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	var bar := get_v_scroll_bar()
	bar.custom_minimum_size.x = 16.0
	bar.add_theme_stylebox_override("scroll", _box(Color(0, 0, 0, 0.45), 8.0))      # iki yanda 8: içerik çubuğa yer bırakır
	bar.add_theme_stylebox_override("grabber", _box(Color(0.78, 0.6, 0.3, 0.85), 0.0))
	bar.add_theme_stylebox_override("grabber_highlight", _box(Color(0.9, 0.7, 0.35, 0.95), 0.0))
	bar.add_theme_stylebox_override("grabber_pressed", _box(Color(1.0, 0.8, 0.42), 0.0))
	# üst ve alt kenarda "devamı var" gölgesi; çubuğun çocuğu olduğu için kaydıracak bir şey yoksa görünmez
	over = Control.new()
	over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	over.draw.connect(_draw_edges)
	bar.add_child(over)
	bar.value_changed.connect(func(_v): over.queue_redraw())
	bar.changed.connect(over.queue_redraw)
	resized.connect(_fit)
	set_process(false)


func _box(c: Color, side: float) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(5)
	s.expand_margin_left = -3.0
	s.expand_margin_right = -3.0
	s.content_margin_left = side
	s.content_margin_right = side
	return s


func _fit() -> void:
	over.position = Vector2(-size.x + 16.0, 0.0)
	over.size = size
	over.queue_redraw()


func room() -> float:
	var bar := get_v_scroll_bar()
	return maxf(0.0, bar.max_value - bar.page)


func to_top() -> void:
	stop()
	scroll_vertical = 0


func stop() -> void:
	vel = 0.0
	drag = false
	down = false
	eat = false
	set_process(false)


func _input(ev: InputEvent) -> void:
	if fake or not ev is InputEventMouse:
		return
	if not is_visible_in_tree() or (blocked.is_valid() and blocked.call()):
		if down or vel != 0.0:
			stop()
		return
	var p: Vector2 = (ev as InputEventMouse).position
	if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
		if ev.pressed:
			_press(p)
		elif down:
			_release()
	elif ev is InputEventMouseMotion and down:
		_move(p)


func _press(p: Vector2) -> void:
	down = false
	if room() <= 0.5 or not get_global_rect().has_point(p) or get_v_scroll_bar().get_global_rect().has_point(p):
		return
	down = true
	drag = false
	eat = absf(vel) > 60.0
	vel = 0.0
	set_process(false)
	start = p
	trail = [[Time.get_ticks_usec(), p.y]]
	if eat:
		get_viewport().set_input_as_handled()


func _move(p: Vector2) -> void:
	if not drag:
		var d := p - start
		if absf(d.y) > SLOP and absf(d.y) > absf(d.x) * 0.7:
			drag = true
			start = p
			base = float(scroll_vertical)
			if not eat:
				_cancel_press()
	if drag:
		var want := base + start.y - p.y
		pos_f = clampf(want, 0.0, room())
		if want != pos_f:      # kenara dayandı: parmak geri dönünce beklemeden kaysın
			start = p
			base = pos_f
		scroll_vertical = int(round(pos_f))
		trail.append([Time.get_ticks_usec(), p.y])
		if trail.size() > 12:
			trail.pop_front()
	if drag or eat:
		get_viewport().set_input_as_handled()


func _release() -> void:
	down = false
	if drag or eat:
		get_viewport().set_input_as_handled()
	if drag:
		vel = _speed()
		pos_f = float(scroll_vertical)
		set_process(absf(vel) > 40.0)
	drag = false
	eat = false


## Parmağın son 0,1 saniyedeki hızı (px/sn); parmak durup bekledikten sonra kalktıysa sıfır.
func _speed() -> float:
	var now := Time.get_ticks_usec()
	var last: Array = trail[-1]
	if now - int(last[0]) > 90000:
		return 0.0
	for i in trail.size() - 1:
		var t: Array = trail[i]
		if now - int(t[0]) <= 110000 or (i == trail.size() - 2 and now - int(t[0]) < 260000):      # ağır karede son iki örnek
			var dt := maxf(0.004, float(int(last[0]) - int(t[0])) / 1000000.0)
			return clampf(-(float(last[1]) - float(t[1])) / dt, -VMAX, VMAX)
	return 0.0


## Basılı düğmeyi bırakılmış saymadan boşa çıkarır: imleci dışarı taşıyıp orada bırakır.
func _cancel_press() -> void:
	fake = true
	var far := Vector2(-9999, -9999)
	var m := InputEventMouseMotion.new()
	m.position = far
	m.global_position = far
	m.button_mask = MOUSE_BUTTON_MASK_LEFT
	get_viewport().push_input(m, true)
	var b := InputEventMouseButton.new()
	b.button_index = MOUSE_BUTTON_LEFT
	b.position = far
	b.global_position = far
	b.pressed = false
	get_viewport().push_input(b, true)
	fake = false


func _process(delta: float) -> void:
	pos_f += vel * delta
	vel *= exp(-FRICTION * delta)
	var lim := room()
	if pos_f <= 0.0 or pos_f >= lim or absf(vel) < 14.0:
		pos_f = clampf(pos_f, 0.0, lim)
		vel = 0.0
		set_process(false)
	scroll_vertical = int(round(pos_f))


func _draw_edges() -> void:
	var w := over.size.x - 20.0
	var h := over.size.y
	var up := clampf(float(scroll_vertical) / 40.0, 0.0, 1.0)
	var dn := clampf((room() - float(scroll_vertical)) / 40.0, 0.0, 1.0)
	_shade(0.0, 26.0, w, up)
	_shade(h, h - 46.0, w, dn)
	if dn > 0.05:
		var c := Vector2(w * 0.5, h - 13.0)
		var col := Color(1.0, 0.76, 0.36, 0.9 * dn)
		over.draw_polyline(PackedVector2Array([c + Vector2(-13, -5), c + Vector2(0, 5), c + Vector2(13, -5)]), Color(0, 0, 0, 0.7 * dn), 7.0, true)
		over.draw_polyline(PackedVector2Array([c + Vector2(-13, -5), c + Vector2(0, 5), c + Vector2(13, -5)]), col, 3.5, true)


func _shade(y0: float, y1: float, w: float, a: float) -> void:
	if a <= 0.0:
		return
	var k := Color(0.03, 0.025, 0.02, 0.9 * a)
	var z := Color(0.03, 0.025, 0.02, 0.0)
	over.draw_polygon(PackedVector2Array([Vector2(0, y0), Vector2(w, y0), Vector2(w, y1), Vector2(0, y1)]), PackedColorArray([k, k, z, z]))
