## Haritada bir karakterin görüntüsü: Blender'da 3D modelden 8 yönde render edilmiş sprite sayfası.
## Mantık tarafı düz dünya koordinatında (x, y) çalışır; bu düğüm o noktayı izometrik ekrana yansıtır
## ve shader ile haritanın derinliğine göre ağaç, duvar, bina arkasında kalınca silüet olarak gösterir.
extends Sprite2D

const SHADER = preload("res://shaders/actor.gdshader")

var meta: Dictionary
var fpx := 120
var cur_z := -99999.0
var dir := 0
var frame_i := 0


func setup(tex: Texture2D, m: Dictionary, decal := false, xray := true) -> void:
	texture = tex
	meta = m
	fpx = int(m["frame"])
	region_enabled = true
	centered = false
	offset = -Vector2(m["anchor"][0], m["anchor"][1])
	scale = Vector2.ONE * float(m["scale"])
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	top_level = true
	var mat := ShaderMaterial.new()
	mat.shader = SHADER
	mat.set_shader_parameter("decal", 1.0 if decal else 0.0)
	mat.set_shader_parameter("xray", 1.0 if xray else 0.0)
	material = mat
	show_frame(int(m.get("idle", 12)), 0)


func set_xray_color(c: Color) -> void:
	material.set_shader_parameter("xray_color", c)


func show_frame(f: int, d: int) -> void:
	frame_i = f
	dir = d
	region_rect = Rect2(f * fpx, d * fpx, fpx, fpx)


func place(iso, wpos: Vector2, z: float) -> void:
	position = iso.screen(wpos, z)
	z_index = iso.sort_z(wpos, z)
	if absf(z - cur_z) > 0.25:
		cur_z = z
		material.set_shader_parameter("foot_z", z)


## Dünyadaki yön vektörü → sayfadaki satır (0 = doğu, saat yönünde 45°).
static func dir_index(v: Vector2) -> int:
	if v.length_squared() < 0.0001:
		return 0
	return posmod(roundi(atan2(v.y, v.x) / (PI / 4.0)), 8)
