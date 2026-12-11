## Haritanın üstüne çizilen yardımcılar: komutanın yürüyeceği yol, hedef işareti, atış menzili,
## yürüyen sağ kalanların rotası. N tuşu (veya --nav) yürüme ızgarasını da gösterir.
extends Node2D

const Data = preload("res://scripts/data.gd")

var game
var show_nav := false
var nav_sprite: Sprite2D
var pulse := 0.0


func setup(g) -> void:
	game = g
	nav_sprite = Sprite2D.new()
	nav_sprite.centered = false
	nav_sprite.visible = false
	add_child(nav_sprite)


func toggle_nav() -> void:
	show_nav = not show_nav
	if show_nav:
		refresh_nav()
	nav_sprite.visible = show_nav


## Izgarayı bir resme döker: kırmızı = dostlar da geçemez, mavi = sadece zombiler geçemez.
func refresh_nav() -> void:
	var nav = game.nav
	var img := Image.create(nav.COLS, nav.ROWS, false, Image.FORMAT_RGBA8)
	var wf: PackedByteArray = nav.walk["friend"]
	var wz: PackedByteArray = nav.walk["small"]
	for y in nav.ROWS:
		for x in nav.COLS:
			var i: int = y * nav.COLS + x
			if wf[i] == 0:
				img.set_pixel(x, y, Color(1, 0.1, 0.1, 0.35))
			elif wz[i] == 0:
				img.set_pixel(x, y, Color(0.2, 0.5, 1.0, 0.35))
	nav_sprite.texture = ImageTexture.create_from_image(img)
	nav_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	nav_sprite.position = nav.ORIGIN
	nav_sprite.scale = Vector2(nav.CELL, nav.CELL)


func _process(delta: float) -> void:
	pulse += delta
	queue_redraw()


func _dotted(pts: PackedVector2Array, col: Color, width := 2.0, dash := 7.0) -> void:
	for i in pts.size() - 1:
		var a := pts[i]
		var b := pts[i + 1]
		var l := a.distance_to(b)
		var n := int(l / dash)
		for k in range(0, n, 2):
			draw_line(a.lerp(b, float(k) / maxf(n, 1)), a.lerp(b, float(mini(k + 1, n)) / maxf(n, 1)), col, width, true)


func _draw() -> void:
	if game == null or game.hero == null:
		return
	var hero = game.hero
	var night: bool = game.phase == game.Phase.NIGHT
	# sağ kalanların rotaları (soluk)
	for u in game.units:
		if u.moving and not u.dead:
			_dotted(u.remaining_path(), Color(0.85, 0.95, 1.0, 0.35), 1.5, 6.0)
	if not hero.dead:
		if night:
			draw_arc(hero.position, Data.HERO_RANGE, 0, TAU, 96, Color(1, 0.85, 0.4, 0.10), 2.0, true)
		if hero.moving:
			var pts: PackedVector2Array = hero.remaining_path()
			_dotted(pts, Color(1.0, 0.85, 0.35, 0.9), 2.5, 8.0)
			var dest := pts[pts.size() - 1]
			var r := 9.0 + sin(pulse * 6.0) * 2.0
			draw_arc(dest, r, 0, TAU, 24, Color(1.0, 0.85, 0.35, 0.9), 2.0, true)
			draw_circle(dest, 2.5, Color(1.0, 0.85, 0.35, 0.9))
	if show_nav:
		for z in game.zombies:
			if not z.path.is_empty():
				var pts := PackedVector2Array([z.position])
				for i in range(z.path_i, z.path.size()):
					pts.append(z.path[i])
				_dotted(pts, Color(1, 0.3, 0.3, 0.6), 1.0, 5.0)
