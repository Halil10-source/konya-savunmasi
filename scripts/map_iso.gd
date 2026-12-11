## Blender'da Cycles ile render edilmiş gerçekçi izometrik harita (tools/blender/build_map.py).
## Gündüz ve gece görüntüleri arasında geçiş yapar; derinlik görüntülerini karakter shader'ına verir.
extends Sprite2D

const BG_SHADER = preload("res://shaders/map_bg.gdshader")

var iso


func setup(iso_ref) -> void:
	iso = iso_ref
	var day: Texture2D = load("res://assets/map/day.jpg")
	var night: Texture2D = load("res://assets/map/night.jpg")
	var depth: Texture2D = load("res://assets/map/depth.png")
	var ground: Texture2D = load("res://assets/map/ground.png")
	texture = day
	centered = false
	position = Vector2(iso.sx0, iso.sy0)
	scale = Vector2.ONE / iso.img_scale
	z_index = RenderingServer.CANVAS_ITEM_Z_MIN
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var m := ShaderMaterial.new()
	m.shader = BG_SHADER
	material = m
	var rs := RenderingServer
	rs.global_shader_parameter_set("map_day", day)
	rs.global_shader_parameter_set("map_night", night)
	rs.global_shader_parameter_set("map_depth", depth)
	rs.global_shader_parameter_set("map_ground", ground)
	rs.global_shader_parameter_set("map_rect", Vector4(iso.sx0, iso.sy0, iso.width, iso.height))
	rs.global_shader_parameter_set("iso_params", Vector4(iso.ce, iso.se, iso.dmin, iso.dmax - iso.dmin))
	set_night(0.0)


func set_night(v: float) -> void:
	RenderingServer.global_shader_parameter_set("night_amount", v)


func rect() -> Rect2:
	return Rect2(iso.sx0, iso.sy0, iso.width, iso.height)
