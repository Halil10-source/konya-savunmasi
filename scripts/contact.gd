## Ayağın yere bastığı yerdeki koyuluk: ışığın yönünden bağımsız, taban ile yer arasına giremeyen ışığın eksikliği.
## Sahnedeki bütün adam ve ölülerin taban noktaları (tools/foot_points.py ölçer) tek düğümde, tek çizimde toplanır.
extends Node2D

const HumanView := preload("res://scripts/human_view.gd")
const NONE := 32000

var actors: Node2D
var blob: Texture2D


func setup(layer: Node2D) -> void:
	actors = layer
	z_index = -4093
	z_as_relative = false
	var g := Gradient.new()
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CUBIC
	g.offsets = PackedFloat32Array([0.0, 0.30, 0.62, 1.0])
	g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.80), Color(1, 1, 1, 0.24), Color(1, 1, 1, 0)])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 64
	t.height = 64
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	blob = t
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/contact.gdshader")
	material = m


func _process(_d: float) -> void:
	if is_visible_in_tree():
		queue_redraw()


func _draw() -> void:
	if actors == null:
		return
	for v in actors.get_children():
		if not (v is HumanView) or not v.visible or v.fa < 0 or v.lift > 40.0 or v.shadow_spr == null or not v.shadow_spr.visible:
			continue
		var sh = v.sh
		var i0: int = sh.foot_i
		if i0 < 0:
			continue
		var p: PackedInt32Array = sh.pts
		var i: int = (v.fa * sh.pt_n + i0) * 2
		var j: int = (v.fb * sh.pt_n + i0) * 2
		var s: float = v.size_k / 16.0
		var q: float = v.size_k * sh.bulk
		var a: float = v.get_fade() / (1.0 + v.lift * 0.12)
		var o: Vector2 = v.position
		var mid := Vector2.ZERO
		var n := 0
		for f in 2:      # iki taban
			var x := p[i + f * 2]
			var x2 := p[j + f * 2]
			if x > NONE or v.legs[f]:
				continue
			if x2 > NONE:
				x2 = x
			var c := o + Vector2(lerpf(x, x2, v.k), lerpf(p[i + f * 2 + 1], p[j + f * 2 + 1] if p[j + f * 2] <= NONE else p[i + f * 2 + 1], v.k)) * s
			mid += c
			n += 1
			draw_texture_rect(blob, Rect2(c.x - 14.0 * q, c.y - 6.4 * q, 28.0 * q, 14.4 * q), false, Color(1, 1, 1, 0.80 * a))
		if n == 2:      # bacakların arasına ve gövdenin altına düşen geniş, çok yumuşak koyuluk
			mid *= 0.5
			draw_texture_rect(blob, Rect2(mid.x - 32.0 * q, mid.y - 15.0 * q, 64.0 * q, 31.0 * q), false, Color(1, 1, 1, 0.52 * a))
		if p[i + 4] <= NONE and p[j + 4] <= NONE:      # yere yatmış gövde
			var b := o + Vector2(lerpf(p[i + 4], p[j + 4], v.k), lerpf(p[i + 5], p[j + 5], v.k)) * s
			draw_texture_rect(blob, Rect2(b.x - 34.0 * q, b.y - 17.0 * q, 68.0 * q, 34.0 * q), false, Color(1, 1, 1, 0.62 * a))
