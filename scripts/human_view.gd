## Gece haritasındaki insan/zombi görüntüsü. Klip + kesirli kare + yön alır; ara kareleri shader akış haritasıyla üretir,
## klip ya da yön değişince eski kareden yenisine kısa çapraz geçiş yapar (sıçrama olmaz).
## Karelerin çapası ayaktır; ölçülmüş noktalar (namlu, boyun, omuz, diz) point() ile ekranda okunur.
extends Sprite2D

const SHADER = preload("res://shaders/human.gdshader")

var sh                      # human_sheet.gd
var clip := ""
var ft := 0.0               # klipteki kesirli kare
var deg := 0.0              # yerel bakış açısı (derece)
var dir_i := 0
var fa := -1                # gösterilen A karesi (tablodaki sıra)
var fb := -1
var k := 0.0
var fade := 0.0             # >0: çapraz geçiş sürüyor
var fade_t := 0.0
var fade_from := -1
var cur_z := -99999.0
var shadow_spr: Sprite2D
var mat: ShaderMaterial
var _ra := -2
var _rb := -2
var _flow := -1.0
var _k := -1.0
var _fl := Color(1, 1, 1, 0)
var size_k := 1.0
var _fade := 1.0


func setup(sheet, with_shadow := true) -> void:
	mat = ShaderMaterial.new()
	mat.shader = SHADER
	material = mat
	centered = false
	region_enabled = true
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	top_level = true
	z_as_relative = false
	if with_shadow:
		shadow_spr = Sprite2D.new()
		shadow_spr.centered = false
		shadow_spr.region_enabled = true
		shadow_spr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		shadow_spr.material = mat
		shadow_spr.top_level = true
		shadow_spr.z_as_relative = false
		shadow_spr.z_index = -4093
		add_child(shadow_spr)
	use_sheet(sheet)


func use_sheet(sheet) -> void:
	sh = sheet
	texture = sh.tex
	mat.set_shader_parameter("aux_tex", sh.aux)
	mat.set_shader_parameter("code_tex", sh.code)
	mat.set_shader_parameter("flow_tex", sh.flow)
	if shadow_spr:
		shadow_spr.texture = sh.tex
	set_size_k(size_k)
	fade = 0.0
	fade_from = -1
	fa = -1
	_ra = -2
	_rb = -2


func set_size_k(s: float) -> void:
	size_k = s
	var q: float = s / sh.ss
	scale = Vector2(q, q)
	if shadow_spr:
		shadow_spr.scale = Vector2(q, q * 1.01)


func has(c: String) -> bool:
	return sh.clips.has(c)


## Klibin en yakın yön satırı. Aynı klipte sınırda titreşmesin diye mevcut yön biraz ayrıcalıklıdır.
func _dir_of(q: Dictionary, a: float, keep: bool) -> int:
	var nd: int = q["nd"]
	if nd <= 1:
		return 0
	var da: float = q["da"]
	if absf(absf(da) * nd - 360.0) < 1.0:      # tam tur: en yakın satır doğrudan bulunur
		if keep and dir_i < nd and absf(wrapf(a - (q["a0"] + da * dir_i), -180.0, 180.0)) < absf(da) * 0.6:
			return dir_i
		return posmod(roundi((a - float(q["a0"])) / da), nd)
	var best := 0
	var bd := 1e9
	for i in nd:
		var d: float = absf(wrapf(a - (q["a0"] + q["da"] * i), -180.0, 180.0))
		if keep and i == dir_i:
			d -= absf(q["da"]) * 0.2
		if d < bd:
			bd = d
			best = i
	return best


## Göster: c klip, f kesirli kare, a yerel açı (derece), xf geçiş süresi (s)
func pose(c: String, f: float, a: float, xf := 0.09) -> void:
	if not sh.clips.has(c):
		return
	var q: Dictionary = sh.clips[c]
	var same := c == clip
	var nd := _dir_of(q, a, same)
	if (not same or nd != dir_i) and fa >= 0 and xf > 0.0:
		fade_from = fb if k > 0.5 and fb >= 0 else fa
		fade = xf
		fade_t = 0.0
	clip = c
	dir_i = nd
	deg = a
	ft = f
	var n: int = q["n"]
	var i0 := int(floor(f))
	var fr := f - i0
	var i1 := i0 + 1
	if q["loop"]:
		i0 = posmod(i0, n)
		i1 = posmod(i1, n)
	else:
		if i0 >= n - 1:
			i0 = n - 1
			fr = 0.0
		i0 = maxi(i0, 0)
		i1 = mini(i0 + 1, n - 1)
	var base: int = q["f0"] + nd * n
	fa = base + i0
	fb = base + i1
	k = fr
	_push()


## Her karede çağrılır: çapraz geçişi ilerletir.
func tick(delta: float) -> void:
	if fade > 0.0:
		fade_t += delta
		if fade_t >= fade:
			fade = 0.0
			fade_from = -1
		_push()


func _push() -> void:
	var a := fa
	var b := fb
	var kk := k
	var fl := 1.0
	if fade > 0.0 and fade_from >= 0:
		a = fade_from
		b = fb if k > 0.5 else fa
		kk = clampf(fade_t / fade, 0.0, 1.0)
		kk = kk * kk * (3.0 - 2.0 * kk)
		fl = 0.0
	elif kk < 0.004:
		b = a
		kk = 0.0
	if a != _ra or b != _rb:
		_ra = a
		_rb = b
		var t: PackedInt32Array = sh.tab
		var i := a * 6
		var j := b * 6
		var ax := t[i + 4] * 0.25
		var ay := t[i + 5] * 0.25
		var bx := t[j + 4] * 0.25
		var by := t[j + 5] * 0.25
		mat.set_shader_parameter("ra", Vector4(t[i], t[i + 1], t[i + 2], t[i + 3]))
		mat.set_shader_parameter("rb", Vector4(t[j], t[j + 1], t[j + 2], t[j + 3]))
		mat.set_shader_parameter("oab", Vector4(ax, ay, bx, by))
		var x0 := minf(ax, bx)
		var y0 := minf(ay, by)
		offset = Vector2(x0, y0)
		region_rect = Rect2(0, 0, maxf(ax + t[i + 2], bx + t[j + 2]) - x0, maxf(ay + t[i + 3], by + t[j + 3]) - y0)
		if shadow_spr:
			shadow_spr.offset = offset
			shadow_spr.region_rect = region_rect
	if kk != _k:
		_k = kk
		mat.set_shader_parameter("k", kk)
	if fl != _flow:
		_flow = fl
		mat.set_shader_parameter("flow_on", fl)


## Ölçülmüş nokta (ekran). Kare geçişinde iki karenin ortası alınır.
func point(nm: String) -> Variant:
	if not sh.pt_i.has(nm) or fa < 0:
		return null
	var o: int = sh.pt_i[nm]
	var i: int = (fa * sh.pt_n + o) * 2
	var j: int = (fb * sh.pt_n + o) * 2
	var p := Vector2(sh.pts[i], sh.pts[i + 1])
	if p.x > 32000:
		return null
	return position + p.lerp(Vector2(sh.pts[j], sh.pts[j + 1]), k) * size_k / 16.0


## Belirli bir klip karesindeki nokta (o an gösterilmese de): ör. nişan karesindeki namlu ucu.
func point_at(nm: String, c: String, f: int, a: float) -> Variant:
	if not sh.pt_i.has(nm) or not sh.clips.has(c):
		return null
	var q: Dictionary = sh.clips[c]
	var i: int = ((q["f0"] + _dir_of(q, a, c == clip) * q["n"] + clampi(f, 0, q["n"] - 1)) * sh.pt_n + sh.pt_i[nm]) * 2
	return position + Vector2(sh.pts[i], sh.pts[i + 1]) * size_k / 16.0


## ActorView ile aynı ad: lazer çıkışı ve namlu için.
func gun_point(nm: String, _f := -1) -> Variant:
	return point(nm)


func place(iso, wpos: Vector2, z: float) -> void:
	position = iso.screen(wpos, z)
	z_index = iso.sort_z(wpos, z)
	if shadow_spr:
		shadow_spr.position = position
	if absf(z - cur_z) > 0.25:
		cur_z = z
		mat.set_shader_parameter("foot_z", z)


func set_shadow(on: bool) -> void:
	if shadow_spr:
		shadow_spr.visible = on


func set_flash(c: Color) -> void:
	if c != _fl:
		_fl = c
		mat.set_shader_parameter("flash", c)


## Sönme (ceset kaybolurken, sahneye girerken): gölge de aynı malzemeyi kullandığı için birlikte söner.
func set_fade(a: float) -> void:
	if a != _fade:
		_fade = a
		mat.set_shader_parameter("fade", a)


func param(n: String, v: Variant) -> void:
	mat.set_shader_parameter(n, v)
