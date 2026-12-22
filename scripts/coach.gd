## Öğretici: her ipucu yalnız ilk gerektiğinde, bir kez çıkar. İlgili düğmenin ya da zombinin çevresinde halka yanıp
## söner, yanında kısa bir yazı durur; oyuncu işi yapınca kaybolur. Dokunmayı engellemez, oyunu durdurmaz.
extends Control

var hud
var game
var cur := ""
var cur_t := 0.0
var rest := 0.0                    # iki ipucu arası sessizlik
var box: PanelContainer
var lbl: Label
var ico: TextureRect
var ring := Rect2()
var hand := false
var clock := 0.0
var drag_len := 0.0
var aim0 := Vector2.ZERO
var lv0 := 0

const TIPS := {
	"nisan": ["target", "Parmağını sokakta sürükle. Lazer nereye bakarsa kahraman oraya ateş eder."],
	"tut": ["target", "Lazeri zombinin üstünde tut. Nişan oturdukça kafadan vurursun."],
	"sarjor": ["ammo", "Şarjör bitince kendiliğinden dolar. Birkaç saniye savunmasızsın."],
	"siper": ["shield", "Siperi dövüyorlar! Önce dibine varanı indir; siper çökerse içeri girerler."],
	"bomba": ["skull", "Kalabalık geldi. Önce BOMBA'ya, sonra hedefe dokun."],
	"silah": ["gun", "Buradan silah değiştirirsin. Pompalı yakında, tüfek uzakta iyidir."],
	"atolye": ["wrench", "Gündüz hurdayla güçlenirsin. ATÖLYE'ye dokun."],
	"al": ["scrap", "Yeşil yazı ne kazanacağını gösterir. Birini GELİŞTİR."],
	"gece": ["moon", "Hazır olunca geceye geç. Siperi sabaha kadar tut."],
	"onar": ["shield", "Siper hasar aldı. Geceden önce onarmayı unutma."],
	"tren": ["train", "Oyunun çıkışı bu tren. Hurdayla parça parça onarılır, işler sabahları ilerler."],
	"ekip": ["crew", "Adamların burada. Tecrübe kazanır, yaralanır, silah değiştirirler."],
	"sefer": ["target", "Ekibi yağmaya yollayabilirsin. Giden o gece siperde olmaz."],
}


func setup(p_hud) -> void:
	hud = p_hud
	game = hud.game
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_PAUSABLE
	box = hud._plate("card", 12)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(h)
	ico = hud._icon("target", 30, hud.AMBER)
	ico.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(ico)
	lbl = hud._label("", 20, hud.PAPER, "bold")
	lbl.custom_minimum_size = Vector2(400, 0)
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD
	h.add_child(lbl)
	add_child(box)
	box.visible = false


func _can(id: String) -> bool:
	return not game.prefs.seen(id)


func _process(delta: float) -> void:
	clock += delta
	rest -= delta
	var f = game.front
	if cur == "":
		if rest <= 0.0 and not hud.menu.is_open() and not hud.screen.visible:
			var id := _next(f)
			if id != "":
				_show(id)
		return
	cur_t += delta
	if _done(f):
		_hide()
		return
	_place(f)
	queue_redraw()


## Şu an gereken ilk görülmemiş ipucu.
func _next(f) -> String:
	if game.mode == "night" and f.running and f.hero and f.hero.state == "ready" and f.gameover_t < 0.0:
		if _can("nisan"):
			return "nisan"
		if _can("tut") and _near(f) != null:
			return "tut"
		if _can("siper") and _sieger(f) != null:
			return "siper"
		if _can("sarjor") and f.reload_t > 0.6:
			return "sarjor"
		if _can("bomba") and f.grenades > 0 and hud.btn_gren.visible and f._alive_count() >= 7:
			return "bomba"
		if _can("silah") and hud.btn_gun.visible:
			return "silah"
	elif game.mode == "day" and hud.day_box.visible:
		var n := int(game.state["night"])
		if hud.panel.visible:
			if _can("al") and hud.panel_id == "atolye" and game.affordable_in("atolye") > 0:
				return "al"
			return ""
		if _can("atolye") and game.affordable_in("atolye") > 0:
			return "atolye"
		if _can("gece") and not _can("atolye"):
			return "gece"
		if n >= 2:
			if _can("onar") and hud.btn_repair.visible and not hud.btn_repair.disabled:
				return "onar"
			if _can("tren") and int(game.train()["work"]) < 0 and hud.dock_badges["lokomotif"].visible:
				return "tren"
			if _can("ekip") and game.crew().size() >= 2:
				return "ekip"
		if n >= 3 and _can("sefer"):
			return "sefer"
	return ""


func _show(id: String) -> void:
	cur = id
	cur_t = 0.0
	drag_len = 0.0
	aim0 = game.front.aim
	lv0 = _levels()
	hand = id == "nisan"
	ico.texture = hud._tex("res://assets/ui/i_%s.png" % TIPS[id][0])
	lbl.text = TIPS[id][1]
	box.reset_size()
	box.visible = true
	box.modulate.a = 0.0
	box.create_tween().tween_property(box, "modulate:a", 1.0, 0.25)
	_place(game.front)


func _hide() -> void:
	game.prefs.learned(cur)
	cur = ""
	rest = 0.7
	box.visible = false
	queue_redraw()


## Sahne değişince (gece bitti, ana menü): ipucu görülmüş sayılmaz.
func cancel() -> void:
	cur = ""
	rest = 1.0
	box.visible = false
	queue_redraw()


func _levels() -> int:
	var s := 0
	for k in game.state.get("lv", {}):
		s += int(game.state["lv"][k])
	return s


func _done(f) -> bool:
	if cur in ["nisan", "tut", "sarjor", "siper", "bomba", "silah"] and (game.mode != "night" or not f.running):
		cancel()
		return false
	match cur:
		"nisan":
			drag_len += f.aim.distance_to(aim0)
			aim0 = f.aim
			return (drag_len > 260.0 and cur_t > 1.6) or cur_t > 14.0
		"tut": return int(f.stats["kills"]) >= 2 or cur_t > 16.0 or _near(f) == null
		"sarjor": return cur_t > 4.5
		"siper": return cur_t > 6.0
		"bomba": return f.skill_mode != "" and cur_t > 0.3 or cur_t > 9.0
		"silah": return cur_t > 5.0
		"atolye": return hud.panel.visible or game.mode != "day"
		"al": return _levels() > lv0 or not hud.panel.visible
		"gece": return game.mode != "day" or hud.panel.visible
		"onar": return not hud.btn_repair.visible or cur_t > 7.0 or game.mode != "day"
		"tren", "ekip", "sefer": return hud.panel.visible or cur_t > 8.0 or game.mode != "day"
	return true


func _near(f) -> Variant:
	var best = null
	for z in f.zombies:
		if z.alive() and z.state != "enter" and f._in_fire_zone(z, true) and (best == null or z.pos.x < best.pos.x):
			best = z
	return best


func _sieger(f) -> Variant:
	for z in f.zombies:
		if z.alive() and z.state == "siege":
			return z
	return null


func _screen(wp: Vector2) -> Vector2:
	return game.front.get_canvas_transform() * wp


func _place(f) -> void:
	var tgt: Control = null
	ring = Rect2()
	match cur:
		"tut":
			var z = _near(f)
			if z != null:
				ring = Rect2(_screen(f.iso.screen(z.pos, z.z)) + Vector2(-34, -92), Vector2(68, 104))
		"siper":
			var s = _sieger(f)
			if s != null:
				ring = Rect2(_screen(f.iso.screen(s.pos, s.z)) + Vector2(-40, -92), Vector2(80, 108))
			else:
				tgt = hud.bar_bar
		"sarjor": tgt = hud.lbl_ammo
		"bomba": tgt = hud.btn_gren
		"silah": tgt = hud.btn_gun
		"atolye": tgt = hud.dock_badges["atolye"].get_parent()
		"gece": tgt = hud.btn_night
		"onar": tgt = hud.btn_repair
		"tren": tgt = hud.dock_badges["lokomotif"].get_parent()
		"ekip": tgt = hud.dock_badges["ekip"].get_parent()
		"sefer": tgt = hud.dock_badges["sefer"].get_parent()
	if tgt:
		ring = tgt.get_global_rect().grow(6.0).intersection(Rect2(Vector2(11, 11), size - Vector2(22, 22)))
	var bs := box.size
	var vs := size
	var p := Vector2((vs.x - bs.x) * 0.5, vs.y * 0.70)
	if cur == "al":
		p = Vector2((vs.x - bs.x) * 0.5 + 80.0, vs.y - bs.y - 14.0)
	elif ring.size.x > 0.0:
		p = Vector2(ring.get_center().x - bs.x * 0.5, ring.position.y - bs.y - 16.0)
		if cur == "gece":
			p.y -= 58.0          # trenin durum plakasını örtmesin
		if p.y < 74.0:
			p.y = ring.end.y + 16.0
	box.position = Vector2(clampf(p.x, 12.0, vs.x - bs.x - 12.0), clampf(p.y, 64.0, vs.y - bs.y - 12.0))


func _draw() -> void:
	if cur == "":
		return
	var k := 0.5 + 0.5 * sin(clock * 5.0)
	if ring.size.x > 0.0:
		var r := ring.grow(2.0 + 5.0 * k)
		var c := Color(1.0, 0.76, 0.36, 0.55 + 0.4 * k)
		# köşe ayraçları: düğmeyi kapatmaz, gözü çeker
		var l := minf(26.0, minf(r.size.x, r.size.y) * 0.32)
		for q in [[r.position, Vector2(1, 1)], [Vector2(r.end.x, r.position.y), Vector2(-1, 1)], [r.end, Vector2(-1, -1)], [Vector2(r.position.x, r.end.y), Vector2(1, -1)]]:
			var o: Vector2 = q[0]
			var d: Vector2 = q[1]
			draw_polyline(PackedVector2Array([o + Vector2(l * d.x, 0), o, o + Vector2(0, l * d.y)]), Color(0, 0, 0, c.a * 0.7), 7.0)
			draw_polyline(PackedVector2Array([o + Vector2(l * d.x, 0), o, o + Vector2(0, l * d.y)]), c, 3.5)
	if hand:
		# parmak: soldan sağa sürüklenir, basılıyken halka
		var e := fmod(clock, 2.4) / 2.4
		var m := smoothstep(0.15, 0.8, e)
		var a := smoothstep(0.0, 0.12, e) * (1.0 - smoothstep(0.86, 1.0, e))
		var p0 := Vector2(size.x * 0.46, size.y * 0.60)
		var p1 := Vector2(size.x * 0.74, size.y * 0.46)
		var p := p0.lerp(p1, m) + Vector2(0, -18.0 * sin(m * PI))
		draw_line(p0, p, Color(1, 0.8, 0.45, 0.35 * a), 6.0)
		draw_circle(p, 26.0, Color(1, 0.8, 0.45, 0.16 * a))
		draw_arc(p, 26.0, 0.0, TAU, 32, Color(1, 0.85, 0.5, 0.85 * a), 3.0)
		draw_circle(p, 11.0, Color(1, 0.96, 0.88, 0.9 * a))
