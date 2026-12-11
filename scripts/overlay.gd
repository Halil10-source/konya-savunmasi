## Haritanın üstüne çizilen yardımcılar (izometrik ekranda): komutanın yürüyeceği yol, hedef işareti,
## atış menzili, can çubukları, mevzi adları. N tuşu (veya --nav) yürüme ızgarasını da gösterir.
extends Node2D

const Data = preload("res://scripts/data.gd")

var game
var show_nav := false
var nav_sprite: Sprite2D
var pulse := 0.0
var font: Font


func setup(g) -> void:
	game = g
	font = ThemeDB.fallback_font
	z_index = RenderingServer.CANVAS_ITEM_Z_MAX - 10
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
## Zemin düzlemine (z = 0) yansıtılır; tepe üstündeki hücreler biraz aşağıda görünür.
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
	var iso = game.iso
	var o: Vector2 = iso.screen(nav.ORIGIN)
	var ex: Vector2 = iso.screen(nav.ORIGIN + Vector2(nav.CELL, 0)) - o
	var ey: Vector2 = iso.screen(nav.ORIGIN + Vector2(0, nav.CELL)) - o
	nav_sprite.transform = Transform2D(ex, ey, o)


func _process(delta: float) -> void:
	pulse += delta
	queue_redraw()


func _proj(pts: PackedVector2Array, lift := 1.0) -> PackedVector2Array:
	var out := PackedVector2Array()
	var lvl = game.level
	for i in pts.size():
		var q := pts[i]
		if i > 0:
			# uzun parçaları böl: merdiven ve rampalarda çizgi zemine otursun
			var prev := pts[i - 1]
			var n := int(prev.distance_to(q) / 24.0)
			for k in range(1, n):
				var r := prev.lerp(q, float(k) / n)
				out.append(game.iso.screen(r, lvl.height_at(r) + lift))
		out.append(game.iso.screen(q, lvl.height_at(q) + lift))
	return out


func _dotted(pts: PackedVector2Array, col: Color, width := 2.0, dash := 7.0) -> void:
	var on := true
	var left := dash
	for i in pts.size() - 1:
		var a := pts[i]
		var b := pts[i + 1]
		var l := a.distance_to(b)
		var t := 0.0
		while t < l:
			var step := minf(left, l - t)
			if on:
				draw_line(a.lerp(b, t / l), a.lerp(b, (t + step) / l), col, width, true)
			t += step
			left -= step
			if left <= 0.0:
				on = not on
				left = dash


func _ellipse(c: Vector2, r: float, col: Color, width := 2.0) -> void:
	var pts := PackedVector2Array()
	for i in 33:
		var a := TAU * i / 32.0
		pts.append(c + Vector2(cos(a) * r * 1.0, sin(a) * r * game.iso.se))
	draw_polyline(pts, col, width, true)


func _bar(c: Vector2, w: float, frac: float, col: Color) -> void:
	draw_rect(Rect2(c + Vector2(-w / 2 - 1, -1), Vector2(w + 2, 5)), Color(0, 0, 0, 0.7))
	draw_rect(Rect2(c + Vector2(-w / 2, 0), Vector2(w * clampf(frac, 0, 1), 3)), col)


func _draw() -> void:
	if game == null or game.hero == null:
		return
	var iso = game.iso
	var hero = game.hero
	var night: bool = game.phase == game.Phase.NIGHT
	# sağ kalanların rotaları (soluk)
	for u in game.units:
		if u.moving and not u.dead:
			_dotted(_proj(u.remaining_path()), Color(0.85, 0.95, 1.0, 0.45), 1.5, 6.0)
	if not hero.dead:
		var hs: Vector2 = iso.screen(hero.position, hero.z)
		_ellipse(hs, 13.0 + sin(pulse * 4.0) * 1.0, Color(1.0, 0.82, 0.3, 0.85), 2.0)
		if night:
			var ring: PackedVector2Array = iso.ground_circle(hero.position, Data.HERO_RANGE, hero.z, 96)
			draw_polyline(ring, Color(1, 0.85, 0.4, 0.22), 2.0, true)
		if hero.moving:
			var pts := _proj(hero.remaining_path())
			_dotted(pts, Color(1.0, 0.85, 0.35, 0.95), 2.5, 8.0)
			var dest := pts[pts.size() - 1]
			_ellipse(dest, 9.0 + sin(pulse * 6.0) * 2.0, Color(1.0, 0.85, 0.35, 0.95), 2.0)
			draw_circle(dest, 2.5, Color(1.0, 0.85, 0.35, 0.95))
		if hero.hp < hero.max_hp:
			_bar(hs + Vector2(0, -56), 30, hero.hp / hero.max_hp, Color(0.35, 0.85, 0.35))
	for u in game.units:
		if not u.dead and u.hp < u.max_hp:
			_bar(iso.screen(u.position, u.z) + Vector2(0, -52), 22, u.hp / u.max_hp, Color(0.35, 0.85, 0.35))
	for z in game.zombies:
		if z.hp < z.max_hp:
			var top: Vector2 = iso.screen(z.position, z.z + z.body_h * 2.0)
			_bar(top + Vector2(0, -8), 12.0 + z.radius, z.hp / z.max_hp, Color(0.9, 0.2, 0.15))
	# mevzi adları ve barikat dayanıklılığı
	for p in game.points:
		var lp: Vector2 = p.label_pos
		var frac: float = p.hp / p.max_hp
		var col2 := Color(0.35, 0.8, 0.3).lerp(Color(0.9, 0.2, 0.15), 1.0 - frac)
		_bar(lp, 56, frac, col2)
		var label: String = ("%s · %d kişi" % [p.point_name, p.survivors()]) if p.hp > 0.0 else p.point_name + " (YIKILDI)"
		var tc := Color(1, 0.95, 0.85) if p.hp > 0.0 else Color(1, 0.45, 0.35)
		draw_string_outline(font, lp + Vector2(-70, -6), label, HORIZONTAL_ALIGNMENT_CENTER, 140, 13, 4, Color(0, 0, 0, 0.75))
		draw_string(font, lp + Vector2(-70, -6), label, HORIZONTAL_ALIGNMENT_CENTER, 140, 13, tc)
	if show_nav:
		for z in game.zombies:
			if not z.path.is_empty():
				var pts := PackedVector2Array([z.position])
				for i in range(z.path_i, z.path.size()):
					pts.append(z.path[i])
				_dotted(_proj(pts), Color(1, 0.3, 0.3, 0.7), 1.0, 5.0)
