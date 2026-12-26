## Projektör hüzmeleri: kule ve teras ışıldaklarının havadaki görünür ışığı (haritadaki ışık havuzlarıyla aynı yön).
extends Node2D

const SHADER = preload("res://shaders/beam.gdshader")
var mats: Array[ShaderMaterial] = []


func setup(iso, layout: Dictionary) -> void:
	z_index = 3000
	z_as_relative = false
	var pm: float = iso.px_per_m
	for n in layout.get("nests", []):
		if n.get("tower", false):
			var t: Array = n["p"]
			_beam(iso, Vector3(t[0] + 1.1 * pm, t[1] + 0.9 * pm, t[2] + 2.2 * pm), Vector3(9.5, -1.0, 0) * pm, 3.4 * pm, Color(1.0, 0.9, 0.74), 0.2)
	_beam(iso, Vector3(-6.9, 5.6, 5.0) * pm, Vector3(7.5, 3.6, 0) * pm, 3.2 * pm, Color(0.86, 0.93, 1.0), 0.13)


## Elde taşınan fenerin huzmesi: birim uzunlukta, kökü dar, ucu 1 birim yarıçaplı; döndürülüp ölçeklenir.
static func hand(tone: Color, power: float) -> Polygon2D:
	var p := Polygon2D.new()
	const W0 := 0.05
	p.polygon = PackedVector2Array([Vector2(0, -W0), Vector2(0, W0), Vector2(1, 1), Vector2(1, -1)])
	p.vertex_colors = PackedColorArray([Color(W0, 0, 0), Color(W0, 0, 0), Color(1, 0, 0), Color(1, 0, 0)])
	p.uv = PackedVector2Array([Vector2(0, -W0), Vector2(0, W0), Vector2(1, 1), Vector2(1, -1)])
	var tx := PlaceholderTexture2D.new()
	tx.size = Vector2.ONE
	p.texture = tx
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("tone", Vector3(tone.r, tone.g, tone.b))
	m.set_shader_parameter("power", power)
	m.set_shader_parameter("hand", 1.0)
	p.material = m
	return p


func _beam(iso, from: Vector3, at: Vector3, half: float, tone: Color, power: float) -> void:
	var a: Vector2 = iso.screen(Vector2(from.x, from.y), from.z)
	var b: Vector2 = iso.screen(Vector2(at.x, at.y), at.z)
	var side := (b - a).normalized().orthogonal()
	var w0 := 5.0
	var p := Polygon2D.new()
	# UV.y ve genişlik (kırmızı kanal) birlikte ara değerlenir: oranları her yerde -1..1 kalır
	p.polygon = PackedVector2Array([a - side * w0, a + side * w0, b + side * half, b - side * half])
	p.vertex_colors = PackedColorArray([Color(w0 / half, 0, 0), Color(w0 / half, 0, 0), Color(1, 0, 0), Color(1, 0, 0)])
	p.uv = PackedVector2Array([Vector2(0, -w0 / half), Vector2(0, w0 / half), Vector2(1, 1), Vector2(1, -1)])
	var tx := PlaceholderTexture2D.new()
	tx.size = Vector2.ONE
	p.texture = tx
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("tone", Vector3(tone.r, tone.g, tone.b))
	m.set_shader_parameter("power", power)
	m.set_meta("power", power)
	p.material = m
	mats.append(m)
	add_child(p)


## Siste hüzme belirginleşir.
func set_fog(on: bool) -> void:
	for m in mats:
		m.set_shader_parameter("power", float(m.get_meta("power")) * (2.6 if on else 1.0))
		m.set_shader_parameter("fog", 1.0 if on else 0.0)
