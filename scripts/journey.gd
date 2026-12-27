## Yolculuk haritası: Anadolu'nun gerçek kabartması üstünde Haydarpaşa'dan Kars'a uzanan hat. Gidilen yol yanar,
## kalan yol soluk durur; tren bir şehirden ötekine giderken simgesi hattın üstünde ilerler. (Harita: tools/make_map.py)
extends Control

const Lang = preload("res://scripts/lang.gd")
const MAP := "res://assets/ui/story/harita.webp"
const ASP := 2.0

## Hattın noktaları (resimdeki oran) ve Haydarpaşa'dan kilometre
const LINE := [[0.1854, 0.2388, 0], [0.2313, 0.2682, 91], [0.2530, 0.2762, 131], [0.2374, 0.3505, 232], [0.2611, 0.4005, 313], [0.3434, 0.4255, 488],
	[0.3788, 0.3782, 576], [0.4121, 0.3913, 660], [0.4606, 0.4176, 777], [0.5121, 0.5349, 956], [0.5894, 0.4032, 1178], [0.6449, 0.4530, 1354],
	[0.7141, 0.4032, 1510], [0.8040, 0.3821, 1725], [0.8707, 0.3266, 1880], [0.8965, 0.2895, 1941]]
## Duraklar: kimlik, ad, hattaki sıra, yazının yeri (sağa/sola, aşağı/yukarı)
const STOPS := [["haydarpasa", "HAYDARPAŞA", 0, Vector2(-1, -1)], ["eskisehir", "ESKİŞEHİR", 4, Vector2(0, 1)], ["ankara", "ANKARA", 6, Vector2(0, -1)],
	["erzurum", "ERZURUM", 13, Vector2(-0.2, 1)], ["kars", "KARS", 15, Vector2(0, -1)]]

var hud
var km := 0.0                  # trenin yeri
var pts: PackedVector2Array    # ince bölünmüş hat (resim oranı)
var kms: PackedFloat32Array
var tex: Texture2D
var train_tex: Texture2D
var pulse := 0.0


static func km_of(id: String) -> float:
	for s in STOPS:
		if s[0] == id:
			return float(LINE[s[2]][2])
	return 0.0


func setup(p_hud) -> void:
	hud = p_hud
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	tex = load(MAP)
	train_tex = load("res://assets/ui/i_train.png")
	# noktalardan geçen yumuşak eğri
	for i in LINE.size() - 1:
		var p := []
		for k in [-1, 0, 1, 2]:
			var q: Array = LINE[clampi(i + k, 0, LINE.size() - 1)]
			p.append(Vector2(q[0], q[1]))
		for s in 14:
			var t := s / 14.0
			pts.append(p[1].cubic_interpolate(p[2], p[1] * 0.5 + p[0] * 0.5, p[2] * 0.5 + p[3] * 0.5, t))
			kms.append(lerpf(float(LINE[i][2]), float(LINE[i + 1][2]), t))
	pts.append(Vector2(LINE[-1][0], LINE[-1][1]))
	kms.append(float(LINE[-1][2]))


## Sol alttaki başlık: kalan yol.
func title(left: float) -> Control:
	var v := VBoxContainer.new()
	v.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	v.grow_vertical = Control.GROW_DIRECTION_BEGIN
	v.offset_left = 54
	v.offset_bottom = -34
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(hud._label("YOLCULUK", 44, hud.AMBER, "logo"))
	v.add_child(hud._label("Kars'a %d km" % int(left), 24, hud.PAPER, "headm"))
	return v


## a kilometresinden b kilometresine gider.
func travel(a: float, b: float, dur: float) -> Tween:
	km = a
	var tw := create_tween()
	tw.tween_interval(0.7)
	tw.tween_method(func(x: float): km = x, a, b, dur).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	return tw


func _process(dt: float) -> void:
	if is_visible_in_tree():
		pulse += dt
		queue_redraw()


func _rect() -> Rect2:
	var k := maxf(size.x / ASP, size.y)
	var s := Vector2(k * ASP, k)
	return Rect2((size - s) * 0.5, s)


func _at(x: float, r: Rect2) -> Vector2:
	var i := clampi(kms.bsearch(x), 1, kms.size() - 1)
	var t := inverse_lerp(kms[i - 1], kms[i], x) if kms[i] > kms[i - 1] else 1.0
	return r.position + pts[i - 1].lerp(pts[i], clampf(t, 0.0, 1.0)) * r.size


func _draw() -> void:
	var r := _rect()
	draw_texture_rect(tex, r, false)
	var u := size.y / 720.0
	var all := PackedVector2Array()
	for p in pts:
		all.append(r.position + p * r.size)
	# travers çentikleri ve soluk hat
	draw_polyline(all, Color(0.05, 0.03, 0.02, 0.8), 10.0 * u, true)
	for i in range(1, all.size() - 1, 2):
		var d := (all[i + 1] - all[i - 1]).normalized().orthogonal() * 5.0 * u
		draw_line(all[i] - d, all[i] + d, Color(0.86, 0.78, 0.6, 0.75), 1.8 * u, true)
	draw_polyline(all, Color(0.86, 0.78, 0.6, 0.85), 2.6 * u, true)
	# gidilen yol
	var done := PackedVector2Array()
	for i in all.size():
		if kms[i] >= km:
			break
		done.append(all[i])
	var here := _at(km, r)
	done.append(here)
	if done.size() > 1:
		draw_polyline(done, Color(1.0, 0.45, 0.12, 0.28), 12.0 * u, true)
		draw_polyline(done, Color(1.0, 0.72, 0.3), 3.6 * u, true)
	for s in STOPS:
		var k := float(LINE[s[2]][2])
		var p := _at(k, r)
		var past: bool = km >= k - 0.5
		var col: Color = hud.AMBER if past else Color(0.75, 0.7, 0.6, 0.85)
		draw_circle(p, 10.0 * u, Color(0.05, 0.04, 0.03, 0.9))
		draw_arc(p, 9.0 * u, 0, TAU, 28, col, 2.4 * u, true)
		if past:
			draw_circle(p, 4.6 * u, col)
		var f: Font = hud.f_head
		var fs := int(21 * u)
		var nm: String = Lang.t(s[1])
		var w := f.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var o: Vector2 = s[3]
		var tp := p + Vector2(o.x * (w.x * 0.5 + 6.0 * u) - w.x * 0.5, 38.0 * u if o.y > 0 else -20.0 * u)
		draw_string_outline(f, tp, nm, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, int(7 * u), Color(0.03, 0.02, 0.01, 0.85))
		draw_string(f, tp, nm, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col if past else Color(0.86, 0.82, 0.72, 0.9))
	# tren
	var a := 0.5 + 0.5 * sin(pulse * 3.2)
	draw_circle(here, (17.0 + 6.0 * a) * u, Color(1.0, 0.6, 0.2, 0.22 - 0.12 * a))
	draw_circle(here, 16.0 * u, Color(0.08, 0.06, 0.04, 0.95))
	draw_arc(here, 16.0 * u, 0, TAU, 40, hud.AMBER, 2.2 * u, true)
	var ts := Vector2(20, 20) * u
	draw_texture_rect(train_tex, Rect2(here - ts * 0.5, ts), false, hud.AMBER)
