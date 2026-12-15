## Haritada bir karakterin görüntüsü: Blender'da 3D modelden 8 yönde render edilmiş sprite sayfası.
## Güneş gölgesi aynı karenin yere yatırılmış kopyasıdır; derinlik ve gece ışığı shader'da hesaplanır.
extends Sprite2D

const SHADER = preload("res://shaders/actor.gdshader")
const SHADOW_ROT := -1.24
const SHADOW_SCALE := Vector2(0.8, 0.95)

var meta: Dictionary
var fpx := 150
var cur_z := -99999.0
var dir := 0
var dirs := 8
var frame_i := 0
var shadow_spr: Sprite2D


func setup(tex: Texture2D, m: Dictionary, decal := false, xray := true, with_shadow := true) -> void:
	texture = tex
	meta = m
	fpx = int(m["frame"])
	dirs = int(m.get("dirs", 8))
	region_enabled = true
	centered = false
	offset = -Vector2(m["anchor"][0], m["anchor"][1])
	scale = Vector2.ONE * float(m["scale"])
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	top_level = true
	z_as_relative = false
	var mat := ShaderMaterial.new()
	mat.shader = SHADER
	mat.set_shader_parameter("decal", 1.0 if decal else 0.0)
	mat.set_shader_parameter("xray", 1.0 if xray else 0.0)
	material = mat
	if with_shadow and not decal:
		shadow_spr = Sprite2D.new()
		shadow_spr.texture = tex
		shadow_spr.region_enabled = true
		shadow_spr.centered = false
		shadow_spr.offset = offset
		shadow_spr.top_level = true
		shadow_spr.z_index = -4093
		shadow_spr.z_as_relative = false
		shadow_spr.rotation = SHADOW_ROT
		shadow_spr.scale = scale * SHADOW_SCALE
		var sm := ShaderMaterial.new()
		sm.shader = SHADER
		sm.set_shader_parameter("shadow", 1.0)
		sm.set_shader_parameter("xray", 0.0)
		shadow_spr.material = sm
		add_child(shadow_spr)
	show_frame(int(m.get("idle", 12)), 0)


## Aynı kare düzenindeki başka bir sayfaya geç (ör. kolu kopmuş zombi).
func swap_sheet(tex: Texture2D, m: Dictionary) -> void:
	texture = tex
	meta = m
	if shadow_spr:
		shadow_spr.texture = tex
	show_frame(frame_i, dir)


func set_xray_color(c: Color) -> void:
	material.set_shader_parameter("xray_color", c)


func set_flash(c: Color) -> void:
	material.set_shader_parameter("flash", c)


## Yöne göre (dünya vektörü) kare: sayfanın yön sayısını kendisi bilir.
func show_face(f: int, iso, face: Vector2) -> void:
	show_frame(f, iso.dir_index(face, dirs))


## Namlu ucu (ya da lazer çıkışı) ekran noktası: Blender'da her yön/kare için ölçülmüş ofset.
func gun_point(key: String, f := -1) -> Variant:
	var tab = meta.get(key)
	if tab == null:
		return null
	var row: Array = tab[clampi(dir, 0, tab.size() - 1)]
	var p = row[frame_i if f < 0 else f]
	if p == null:
		return null
	return position + Vector2(p[0], p[1])


func show_frame(f: int, d: int) -> void:
	frame_i = f
	dir = d
	var wrap: int = int(meta.get("wrap", 0))
	if wrap > 0:   # çok geniş sayfalar (dev zombi): her yön birkaç satıra sarılır, doku 8192 px sınırının altında kalır
		var rows: int = int(ceil(float(meta["cols"]) / wrap))
		region_rect = Rect2((f % wrap) * fpx, (d * rows + f / wrap) * fpx, fpx, fpx)
	else:
		region_rect = Rect2(f * fpx, d * fpx, fpx, fpx)
	if shadow_spr:
		shadow_spr.region_rect = region_rect
		# ölü kare zaten yerde yatıyor: gölgesi altında küçük leke
		var dead: bool = f == int(meta.get("dead", 13)) or f in meta.get("corpse", [])
		shadow_spr.rotation = 0.0 if dead else SHADOW_ROT
		shadow_spr.scale = scale * (Vector2(1.0, 0.25) if dead else SHADOW_SCALE)


func place(iso, wpos: Vector2, z: float) -> void:
	position = iso.screen(wpos, z)
	z_index = iso.sort_z(wpos, z)
	if shadow_spr:
		shadow_spr.position = position
	if absf(z - cur_z) > 0.25:
		cur_z = z
		material.set_shader_parameter("foot_z", z)
		if shadow_spr:
			shadow_spr.material.set_shader_parameter("foot_z", z)


func _exit_tree() -> void:
	pass
