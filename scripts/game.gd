## Son Tren: Haydarpaşa — oyun akışı. Gece garın önündeki siperde savaş, gündüz siperlerin arkasındaki
## vagon üssünde yükseltme. Durum user:// altına kaydedilir.
extends Node2D

const Iso = preload("res://scripts/iso.gd")
const City = preload("res://scripts/city.gd")
const Data = preload("res://scripts/data.gd")
const Front = preload("res://scripts/front.gd")
const Back = preload("res://scripts/back.gd")
const Hud = preload("res://scripts/hud.gd")
const Sfx = preload("res://scripts/sfx.gd")
const Events = preload("res://scripts/events.gd")
const Prefs = preload("res://scripts/prefs.gd")
const Maps = preload("res://scripts/front_maps.gd")
const Store = preload("res://scripts/store.gd")
const Career = preload("res://scripts/career.gd")
const Endless = preload("res://scripts/endless.gd")
const Story = preload("res://scripts/story.gd")
const Ride = preload("res://scripts/ride.gd")
const SAVE := "user://sontren.json"
const MEN := ["survivor1", "survivor2", "survivor3", "civilian"]

var data
var iso_front
var iso_back
var front_layout: Dictionary
var back_layout: Dictionary
var back_dir := ""
var barricade_meta: Dictionary
var props_meta: Dictionary
var turret_meta: Dictionary
var tex := {}
var sheets := {}
var char_meta := {}
var state := {}
var mode := "title"
var cam: Camera2D
var backdrop: ColorRect
var fog: ColorRect
var front
var back
var hud
var sfx
var prefs
var career           # silinmeyen sicil: toplamlar, rekorlar, başarımlar
var endless          # sonsuz savunma
var story            # hikâye: açılış, bölümler, yolculuk
var auto := false
var shots_dir := ""
var test_t := 0.0
var test_step := 0


func _ready() -> void:
	randomize()
	for a in OS.get_cmdline_user_args():
		if a == "--auto":
			auto = true
		elif a.begins_with("--shots="):
			shots_dir = a.substr(8)
			auto = true
	data = Data.new()
	barricade_meta = _json("res://assets/barricade/barricade.json")
	props_meta = _json("res://assets/props/props.json")
	turret_meta = _json("res://assets/props/turrets.json")
	char_meta = _json("res://assets/characters/characters.json")
	iso_front = Iso.new()
	iso_back = Iso.new()
	var kept: Dictionary = _read_save() if has_save() else {}
	use_city(kept)
	_load_front_stage(gar_stage(kept))      # açılışta oyuncunun kendi garı görünür
	tex["barricade"] = load("res://assets/barricade/barricade.png")
	tex["props"] = load("res://assets/props/props.png")
	tex["turrets"] = load("res://assets/props/turrets.png")
	_build_world()
	# arka plan sisi
	var bl := CanvasLayer.new()
	bl.layer = -1
	world.add_child(bl)
	backdrop = ColorRect.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bm := ShaderMaterial.new()
	bm.shader = load("res://shaders/backdrop.gdshader")
	backdrop.material = bm
	bl.add_child(backdrop)
	sfx = Sfx.new()
	world.add_child(sfx)
	front = Front.new()
	world.add_child(front)
	back = Back.new()
	world.add_child(back)
	var fl := CanvasLayer.new()
	fl.layer = 1
	world.add_child(fl)
	fog = ColorRect.new()
	fog.set_anchors_preset(Control.PRESET_FULL_RECT)
	fog.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fm := ShaderMaterial.new()
	fm.shader = load("res://shaders/fog_overlay.gdshader")
	fog.material = fm
	fl.add_child(fog)
	endless = Endless.new()
	endless.setup(self)
	career = Career.new()
	career.setup(self)
	Prefs.early_lang()
	story = Story.new()
	story.setup(self)
	hud = Hud.new()
	add_child(hud)
	hud.setup(self)
	story.cin = hud.cin
	front.setup(self)
	hud.add_talk(front)
	back.setup(self)
	front.finished.connect(_on_night_end)
	# duraklatınca yalnız sahneler durur; geri tuşu ve menü çalışır
	process_mode = Node.PROCESS_MODE_ALWAYS
	front.process_mode = Node.PROCESS_MODE_PAUSABLE
	back.process_mode = Node.PROCESS_MODE_PAUSABLE
	prefs = Prefs.new()
	prefs.setup(self)
	if auto:                          # deneme çekimlerinde öğretici kapalı (ST_TIPS=1 açar)
		prefs.d["tips"] = OS.get_environment("ST_TIPS") != ""
		prefs.d["learn"] = {}
	front.visible = false
	cam = Camera2D.new()
	world.add_child(cam)
	cam.make_current()
	get_viewport().size_changed.connect(_fit)
	# başlıkta arkada gece sahnesi görünür
	front.visible = true
	back.visible = false
	front.apply_globals()
	set_night_look(0.75)
	RenderingServer.global_shader_parameter_set("night_amount", 0.75)
	_fit()
	front.show_wall(kept)
	hud.show_title(has_save())
	sfx.ambience(true, -13.0, "night")


# ------------------------------------------------------------------ dünya görüntüsü
## Savaş ve üs ayrı bir görüntüye çizilir, arayüz telefonun kendi çözünürlüğünde üstüne gelir. Gece görüntüsünün
## çözünürlüğü ayara göre seçilir; telefon yetişemezse oyun kendisi bir kademe düşürür (_govern).
var world: SubViewport
var world_view: TextureRect
var res_now := 0.0


func _build_world() -> void:
	world = SubViewport.new()
	world.disable_3d = true
	world.audio_listener_enable_2d = true
	world.handle_input_locally = false
	world.gui_disable_input = true
	world.size_2d_override_stretch = true
	world.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(world)
	var wl := CanvasLayer.new()
	wl.layer = -10
	add_child(wl)
	world_view = TextureRect.new()
	world_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	world_view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	world_view.stretch_mode = TextureRect.STRETCH_SCALE
	world_view.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	world_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	world_view.texture = world.get_texture()
	wl.add_child(world_view)


## Dünya görüntüsünün satır sayısı: gündüz ve başlık en çok 1080, gece ayara bağlı.
func _world_lines() -> float:
	var win := float(maxi(1, get_window().size.y))
	if mode != "night" or prefs == null:
		return minf(win, 1080.0)
	return minf(win, [660.0, 860.0, 1080.0][clampi(int(prefs.d["gfx"]), 0, 2)]) * float(prefs.d["res_k"])


## Dünya görüntüsünün bir pikseli kaç tuval birimi.
func world_px() -> float:
	return float(world.size_2d_override.y) / maxf(1.0, float(world.size.y)) if world and world.size_2d_override.y > 0 else 1.0


func apply_res() -> void:
	var win := Vector2(get_window().size)
	var vs := get_viewport_rect().size
	if win.x < 2.0 or win.y < 2.0 or world == null:
		return
	var sz := Vector2i((win * _world_lines() / win.y).round())
	if world.size != sz:
		world.size = sz
		nudge_world()
	var o := Vector2i(vs.round())
	if world.size_2d_override != o:
		world.size_2d_override = o


# Akıcılık bekçisi: kare hızı hedefin belirgin altında kalırsa çözünürlük bir kademe iner, en altta efektler de azalır.
var gov_t := 0.0
var gov_n := 0
var gov_wait := 3.0
var fps_avg := 60.0


func _govern(delta: float) -> void:
	if mode != "night" or not front.running or front.holding or get_tree().paused or delta > 0.6:
		gov_t = 0.0
		gov_n = 0
		gov_wait = 3.0
		return
	if gov_wait > 0.0:
		gov_wait -= delta
		return
	gov_t += delta
	gov_n += 1
	if gov_t < 2.0:
		return
	fps_avg = gov_n / gov_t
	gov_t = 0.0
	gov_n = 0
	if auto:
		return
	var want: float = 30.0 if int(prefs.d["fps"]) == 30 else 60.0
	if fps_avg < want * 0.84:
		if float(prefs.d["res_k"]) > 0.56:
			prefs.d["res_k"] = maxf(0.55, float(prefs.d["res_k"]) * 0.86)
			prefs.save()
			apply_res()
			gov_wait = 1.5
		elif not front.fx.lean:
			front.fx.set_lean(true)
			gov_wait = 4.0


## Karakter sayfaları büyük: yalnız sahnede kullanılan sayfa, ilk istendiğinde yüklenir.
func sheet(name: String) -> Texture2D:
	if not sheets.has(name):
		if not char_meta.has(name):
			name = "survivor1_rifle"
		if not sheets.has(name):
			sheets[name] = load("res://assets/characters/%s.png" % name)
	return sheets[name]


func sheet_name(body: String, weapon: String) -> String:
	# her bedenin kendi çizimi varsa o; yoksa survivor1'in sayfasını başka kıyafet rengiyle giyer (crew.gd dress)
	for n in [body + "_" + weapon, "survivor1_" + weapon, body + "_rifle"]:
		if char_meta.has(n):
			return n
	return "survivor1_rifle"


## Kayıttaki durağın şehrine geçer: tablolar (data.gd), cephe haritası ve yerleşim o şehrinkiyle değişir.
## Görüntü değiştiği için perde kapalıyken çağrılır.
func use_city(st: Dictionary) -> void:
	Data.set_city(city_of(st), int(st.get("base_night", 1)))
	_use_back()
	if front and front.ride.on:      # yoldan dönüldü: şehrin haritası baştan yüklenir
		front.ride.leave()
		front.ride.drop_tex()
		Maps.dir = ""
	if Maps.dir == Data.C["front"] and not front_layout.is_empty():
		return
	_drop_maps()
	Maps.dir = Data.C["front"]
	front_layout = _json(Maps.dir + "s0/front.json")
	if not front_layout.has("road_dz"):
		front_layout["road_dz"] = -0.15
	iso_front.load_dict(front_layout["iso"])
	front_stage_loaded = -1
	if front:
		front.relayout()


## Yol savaşının sahnesi: şehrin haritası bellekten çıkar, giden tren gelir. leg: kaçıncı ayak.
func use_ride(id: String, leg: int) -> void:
	if not front.ride.on:
		_drop_maps()
		front_layout = front.ride.layout(id)
		iso_front.load_dict(front_layout["iso"])
		front_stage_loaded = -1
		front.map_spr.texture = null
		for k in ["day", "night", "depth", "ground", "light"]:
			tex.erase("front_" + k)
	front.ride.enter(leg)
	front.relayout()
	front_fx = front.ride.lamp_fx()
	front.rebuild_fx()
	front.apply_globals()


## Gündüz üssü: şehrinki hazırsa onun yerleşimi, yoksa Haydarpaşa'nınki. Üs sahnesi yeni yerleşimle baştan kurulur.
func _use_back() -> void:
	var d: String = Data.C["back"]
	if not FileAccess.file_exists(d + "back.json"):
		d = Back.HOME
	if d == back_dir:
		return
	back_dir = d
	back_layout = _json(d + "back.json")
	iso_back.load_dict(back_layout["iso"])
	if back == null:
		return
	var old: Node = back
	old.drop_tex()
	back = Back.new()
	world.add_child(back)
	world.move_child(back, old.get_index())
	back.setup(self)
	back.visible = false
	back.process_mode = Node.PROCESS_MODE_PAUSABLE
	old.queue_free()


func city_of(st: Dictionary) -> String:
	var nd: Dictionary = Story.ROUTE[clampi(int(st.get("at", 0)), 0, Story.ROUTE.size() - 1)]
	return "haydarpasa" if st.get("endless", false) else String(nd["id"] if nd["kind"] == "stand" else nd["from"])


## Gar kademesinin haritadaki görünüşü.
func gar_stage(st: Dictionary) -> int:
	var a: Array = Data.C["stage"]
	return a[clampi(int(st.get("lv", {}).get("gar", 0)), 0, a.size() - 1)]


## Onarımın savunmaya katkısı, Haydarpaşa'nın kademesi cinsinden (0..3).
func fort_k() -> int:
	return lv("gar") * int(Data.C["fort"])


## Bu şehirde kaçıncı gün (sonsuz savunmada dalga).
func day_n() -> int:
	var n := int(state.get("night", 1))
	return n if endless.on() else Data.here(n)


## Üs sahnesindeki tren katmanı: Haydarpaşa'da bitmiş adım sayısı (0..24); sonraki şehirlerde tren tamdır, çevresindeki iş değişir (city.gd "train_look").
func back_step() -> int:
	var k := int(state.get("train", {}).get("step", 0)) if not state.is_empty() else 0
	var look: Array = Data.C.get("train_look", [])
	if look.is_empty():
		return k
	return (back_layout["steps"] as Array).size() - 1 if back_dir == Back.HOME else int(look[clampi(k, 0, look.size() - 1)])


## Gar binası onarıldıkça cephe haritası değişir: 0 yıkık, 1 temizlenmiş, 2 örülmüş, 3 kale.
## Bellekte yalnız bir kademe durur.
var front_stage_loaded := -1


func _load_front_stage(k: int) -> void:
	if k == front_stage_loaded:
		return
	if not Maps.exists(k):
		k = 0
	var fj := _json(Maps.dir + "s%d/front.json" % k)
	if maps_next == null or not maps_next.is_for(k):
		_drop_maps()
		maps_next = Maps.new()
		maps_next.start(k, true)
	var mp: Dictionary = maps_next.textures()
	maps_next = null
	for nm in mp:
		tex["front_" + nm] = mp[nm]
	front_fx = fj.get("fx", [])
	front_layout["obstacles"] = fj.get("obstacles", front_layout["obstacles"])
	front_stage_loaded = k
	if front and front.map_spr:
		front.map_spr.texture = tex["front_day"]
		front.rebuild_fx()


## Ekran kararırken arka planda açılır: gece başladığında harita hazırdır, geçiş donmaz.
var maps_next: RefCounted


func _prepare_maps() -> void:
	var k := gar_stage(state)
	if not Maps.exists(k) or k == front_stage_loaded or (maps_next and maps_next.is_for(k)):
		return
	_drop_maps()
	maps_next = Maps.new()
	maps_next.start(k)


func _drop_maps() -> void:
	if maps_next:
		maps_next.textures()      # çalışan iş ve arka plan yüklemesi bitmeden bırakılmaz
	maps_next = null


func _exit_tree() -> void:
	_drop_maps()


var front_fx: Array = []


func _json(p: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(p))


func _fit() -> void:
	apply_res()
	_frame()
	# harita ekranı bütünüyle kaplıyorsa arkasındaki sis çizilmez (tam ekran, boşa giden bir geçiş)
	var half := get_viewport_rect().size / cam.zoom * 0.5
	backdrop.visible = not (iso_front if front.visible else iso_back).map_rect().encloses(Rect2(cam.position - half, half * 2.0).grow(-2.0))


func _frame() -> void:
	var vs := get_viewport_rect().size
	if back.visible and not front.visible:
		# üs: görüntü 16:9'dan 20.5:9'a kadar ekranı boşluksuz doldurur
		var zb := maxf(vs.x / float(back_layout["view_w"]), vs.y / float(back_layout["view_h"]))
		cam.zoom = Vector2(zb, zb)
		cam.position = iso_back.map_rect().get_center()
		return
	var r: Rect2 = (iso_front if front.visible else iso_back).map_rect()
	# giriş ekranı: harita ekranı boşluksuz doldurur
	var z := maxf(vs.x / (r.size.x * 0.97), vs.y / (r.size.y * 0.97))
	if front.visible and mode != "title":
		# oyun alanına bir tık yakın, sabit kamera (kaymaz, dönmez): boş blok kenarı kırpılır
		var v: Rect2 = front.ride.VIEW if front.ride.on else FRONT_VIEW
		z = minf(vs.x / v.size.x, vs.y / v.size.y)
		if front.ride.on:      # akan arazi ekranı boşluksuz doldurur; vagonun kuyruğu ve yol hep görünür
			z = maxf(vs.x / v.size.x, vs.y / v.size.y)
		cam.zoom = Vector2(z, z)
		cam.position = v.get_center()
		return
	cam.zoom = Vector2(z, z)
	cam.position = r.get_center()


## Gece görünen alan (oyun pikseli): istasyon terası soldan, deniz kenarı sağdan sığar.
const FRONT_VIEW := Rect2(-420.0, -318.0, 1320.0, 610.0)


func set_night_look(n: float) -> void:
	(backdrop.material as ShaderMaterial).set_shader_parameter("night", n)
	(fog.material as ShaderMaterial).set_shader_parameter("night", n)
	(fog.material as ShaderMaterial).set_shader_parameter("strength", 0.4 if back.visible else 1.0)


# ------------------------------------------------------------------ durum
func lv(id: String) -> int:
	return int(state.get("lv", {}).get(id, 0))


func capacity() -> int:
	return mini(8, 1 + lv("kapasite") + (1 if lv("gar") >= 1 else 0))


# ------------------------------------------------------------------ ekip
func _new_member(i: int) -> Dictionary:
	var used := {}
	for c in state.get("crew", []):
		used[c["name"]] = true
	var body: String = MEN[i % MEN.size()]
	var pool: Array = data.NAMES_F if body == "survivor3" else data.NAMES_M
	var nm: String = pool[0]
	for k in pool.size():
		var cand: String = pool[(i * 5 + k * 7 + int(state.get("night", 1))) % pool.size()]
		if not used.has(cand):
			nm = cand
			break
	var cid: int = int(state.get("crew_seq", 0)) + 1
	state["crew_seq"] = cid
	return {"id": cid, "name": nm, "body": body, "weapon": "rifle", "xp": 0, "kills": 0, "nights": 0}


func crew() -> Array:
	return state.get("crew", [])


## Camdaki nişancı: ekip listesinde değildir, sefere gitmez. Adı kayıtta durur. Sırt çantasız çizim: çanta pencere kenarına taşar.
func perch_member() -> Dictionary:
	if not state.has("perch_name"):
		var used: Array = crew().map(func(c): return c["name"])
		var pool: Array = data.NAMES_M.filter(func(q): return not used.has(q))
		state["perch_name"] = pool[randi() % pool.size()]
	return {"body": "survivor1", "weapon": "sniper", "xp": 400, "name": state["perch_name"]}


func weapon_unlocked(w: String) -> bool:
	return w == "rifle" or lv("w_" + w) > 0


func set_weapon(cid: int, w: String) -> void:
	if not weapon_unlocked(w):
		return
	for c in crew():
		if int(c["id"]) == cid:
			c["weapon"] = w
	sfx.play("reload_done", -6.0)
	save()


## Bir ekip üyesinin silah ve rütbeyle birlikte hesaplanmış değerleri (gece ve ekip ekranı aynı formülü kullanır).
func member_stats(c: Dictionary) -> Dictionary:
	var w: String = c.get("weapon", "rifle")
	var W: Dictionary = data.WEAPONS[w]
	var rk: int = data.rank_of(int(c.get("xp", 0)))
	var wl := lv("wl_" + w)
	var tr := 1.0 + 0.15 * lv("egitim")
	var s := {
		"weapon": w,
		"rank": rk,
		"dmg": W["dmg"] * tr * (1.0 + 0.15 * wl) * (1.0 + 0.06 * rk),
		"acc": minf(0.97, W["acc"] * (1.0 + 0.1 * lv("egitim")) * (1.0 + 0.06 * wl) * (1.0 + 0.04 * rk)),
		"rate": W["rate"] * (1.0 + 0.12 * lv("cephane")),
		"range": W["range"] + (0.7 * wl if w == "flame" else 0.0),
		"radius": float(W.get("radius", 0.0)) * (1.0 + 0.08 * wl),
		"min": float(W.get("min", 0.0)),
		"sound": W["sound"],
		"mag": int(W["mag"]),
		"reload": W["reload"] * (1.0 - 0.08 * wl) * (1.0 - 0.1 * lv("disiplin")) * (1.0 - 0.04 * rk),
		"turn": W["turn"] * (1.0 + 0.12 * lv("disiplin")),
		"settle": W["settle"] * (1.0 - 0.1 * lv("disiplin")) * (1.0 - (0.1 * wl if w == "sniper" else 0.0)),
		"pellets": int(W.get("pellets", 1)) + (wl if w == "shotgun" else 0),
		"spread": W.get("spread", 0.0),
		"burst": int(W.get("burst", 1)) + (wl if w == "smg" else 0),
		"pierce": int(W.get("pierce", 0)) + (wl if w == "sniper" else 0),
		"hp": data.SURVIVOR["hp"] * (1.0 + 0.25 * lv("zirh")),
	}
	if w == "lmg":
		s["reload"] *= 1.0 - 0.04 * wl
	return s


## Kahramanın açık silahları (sayfası olanlar), sırayla.
func hero_guns() -> Array:
	var out: Array = []
	for w in data.HERO_GUN_ORDER:
		if w == "rifle" or (lv("hg_" + w) > 0 and char_meta.has("hero_" + w)):
			out.append(w)
	return out


func hero_gun_stats(w: String) -> Dictionary:
	var W: Dictionary = data.HERO_GUNS[w]
	var s: Dictionary = W.duplicate()
	s["weapon"] = w
	s["dmg"] = float(W["dmg"]) * (1.0 + 0.18 * lv("silah_hasar"))
	s["rate"] = float(W["rate"]) * (1.0 + 0.14 * lv("silah_hiz"))
	s["mag"] = int(roundf(float(W["mag"]) * (1.0 + lv("sarjor") / 3.0)))
	s["reload"] = float(W["reload"]) * (1.0 - 0.1 * lv("sarjor"))
	return s


# ------------------------------------------------------------------ yağma seferi ve yaralılar
func expedition() -> Dictionary:
	return state.get("expedition", {})


func away_ids() -> Dictionary:
	var r := {}
	for i in expedition().get("men", []):
		r[int(i)] = true
	return r


func member_ready(c: Dictionary) -> bool:
	return int(c.get("injured", 0)) <= 0


## Bu gece siperde duracak adamlar: yaralılar ve seferdekiler hariç.
func defenders_tonight() -> Array:
	var aw := away_ids()
	var r := []
	for c in crew():
		if member_ready(c) and not aw.has(int(c["id"])):
			r.append(c)
	return r


func plan_expedition(dest: String, ids: Array) -> void:
	var E: Dictionary = data.EXPEDITIONS[dest]
	if ids.size() < int(E["min"]) or ids.size() > int(E["max"]) or train_done():
		return
	state["expedition"] = {"dest": dest, "men": ids.duplicate()}
	sfx.play("reload_done", -6.0)
	hud.toast("%d kişi gece %s yoluna çıkacak." % [ids.size(), E["name"]], Color(1, 0.85, 0.5), 3.0)
	hud.refresh_day()
	save()


func cancel_expedition() -> void:
	state.erase("expedition")
	sfx.play("click", -8.0)
	hud.refresh_day()
	save()


func expedition_odds(dest: String, ids: Array) -> float:
	var rk := 0.0
	for c in crew():
		if ids.has(int(c["id"])):
			rk += data.rank_of(int(c.get("xp", 0)))
	return data.expedition_risk(dest, ids.size(), rk / maxf(1.0, ids.size()))


## Sabah: seferdekiler döner. Her adam için yara/ölüm zarı; ganimet dönenlerin sayısıyla ölçeklenir.
func _expedition_morning(extra: Array) -> void:
	var ex := expedition()
	state.erase("expedition")
	if ex.is_empty() or not data.EXPEDITIONS.has(ex.get("dest", "")):
		return
	var E: Dictionary = data.EXPEDITIONS[ex["dest"]]
	var ids: Array = ex["men"]
	var risk := expedition_odds(ex["dest"], ids)
	var back_n := 0
	var keep := []
	var names := []
	for c in crew():
		if not ids.has(int(c["id"])):
			keep.append(c)
			continue
		var r := randf()
		if r < risk * 0.25:
			extra.append("%s seferden dönmedi (%s)." % [c["name"], E["name"]])
			continue
		back_n += 1
		c["xp"] = int(c.get("xp", 0)) + 6
		if r < risk:
			var days := randi_range(2, 3)
			c["injured"] = days
			extra.append("%s yaralı döndü: %d gün revirde." % [c["name"], days])
		names.append(c["name"])
		keep.append(c)
	state["crew"] = keep
	if back_n == 0:
		extra.append("%s seferinden kimse dönmedi." % E["name"])
		return
	var k := (0.55 + 0.2 * back_n) * float(back_n) / float(ids.size())
	var sc := int(round(randi_range(E["scrap"][0], E["scrap"][1]) * k))
	var pa := int(round(randi_range(E["parts"][0], E["parts"][1]) * minf(1.0, k)))
	var gr := randi_range(E["gren"][0], E["gren"][1])
	var md := randi_range(E["meds"][0], E["meds"][1])
	state["scrap"] += sc
	state["parts"] = int(state.get("parts", 0)) + pa
	state["bonus_gren"] = int(state.get("bonus_gren", 0)) + gr
	state["meds"] = int(state.get("meds", 0)) + md
	var loot := ["hurda +%d" % sc]
	if pa > 0:
		loot.append("tren parçası +%d" % pa)
	if gr > 0:
		loot.append("el bombası +%d" % gr)
	if md > 0:
		loot.append("ilaç +%d" % md)
	career.trip()
	extra.append("Sefer döndü (%s): %s." % [E["name"], ", ".join(loot)])
	if randf() < float(E["recruit"]) and crew().size() < capacity():
		var nc := _new_member(int(state.get("crew_seq", 0)))
		state["crew"].append(nc)
		extra.append(data.say("Seferciler yolda bir sağ kalan buldu: %s garda.") % nc["name"])


## Sabah: yaralılar bir gün iyileşir; revir ve ilaç süreyi kısaltır.
## Yatanlar bir gün iyileşir; bu gece yaralananın (fresh) günleri yeni başlar.
func _heal_morning(extra: Array, fresh: Array) -> void:
	for c in crew():
		var d: int = int(c.get("injured", 0))
		if d <= 0 or fresh.has(c):
			continue
		d -= 1
		if d > 0 and randf() < 0.35 * lv("tedavi"):
			d -= 1
		if d > 0 and int(state.get("meds", 0)) > 0:
			state["meds"] = int(state["meds"]) - 1
			d -= 1
		c["injured"] = d
		if d <= 0:
			c.erase("injured")
			extra.append("%s ayağa kalktı, siperde yerini aldı." % c["name"])


# ------------------------------------------------------------------ tren
func train() -> Dictionary:
	if not state.has("train"):
		state["train"] = {"step": 0, "work": -1, "days": 0}
	return state["train"]


func train_done() -> bool:
	return int(train()["step"]) >= data.TRAIN_STEPS.size()


func start_train_work() -> void:
	var tr := train()
	var i: int = tr["step"]
	if i >= data.TRAIN_STEPS.size() or int(tr["work"]) >= 0:
		return
	var st: Dictionary = data.TRAIN_STEPS[i]
	if int(state["scrap"]) < int(st["cost"]) or int(state.get("parts", 0)) < int(st["parts"]):
		return
	state["scrap"] -= int(st["cost"])
	state["parts"] = int(state.get("parts", 0)) - int(st["parts"])
	tr["work"] = i
	tr["days"] = int(st["days"])
	sfx.play("build", -4.0)
	hud.toast("Tren: %s başladı (%d gün)" % [st["name"], st["days"]], Color(1, 0.85, 0.5), 3.0)
	back.refresh_labels()
	hud.refresh_day()
	save()


## Sabah: süren tren işi bir gün ilerler; biterse adım tamamlanır, evre bittiyse üs görüntüsü değişir.
func _train_morning(extra: Array) -> void:
	var tr := train()
	if int(tr["work"]) < 0:
		return
	tr["days"] = int(tr["days"]) - 1
	if int(tr["days"]) > 0:
		extra.append("Tren: %s sürüyor (%d gün kaldı)." % [data.TRAIN_STEPS[int(tr["work"])]["name"], tr["days"]])
		return
	var done: Dictionary = data.TRAIN_STEPS[int(tr["work"])]
	tr["step"] = int(tr["step"]) + 1
	tr["work"] = -1
	extra.append("Tren: %s tamamlandı." % done["name"])
	if int(tr["step"]) % data.STEPS_PER_PHASE == 0:
		var ph: Dictionary = data.TRAIN_PHASES[int(tr["step"]) / data.STEPS_PER_PHASE - 1]
		extra.append("EVRE BİTTİ: %s. Tren artık başka görünüyor." % ph["name"])
	if train_done():
		extra.append(data.C["done2"])


func bar_frac() -> float:
	var a: Array = state.get("bar_hp", [])
	if a.is_empty():
		return 1.0
	var t := 0.0
	for x in a:
		t += float(x)
	return t / a.size()


func repair_cost() -> int:
	var a: Array = state.get("bar_hp", [])
	var miss := 0.0
	for x in a:
		miss += 1.0 - float(x)
	return int(ceil(miss * (5.0 + 4.0 * lv("siper"))))


func can_buy(uid: String) -> bool:
	var u: Dictionary = data.UPGRADES[uid]
	var k: int = data.cost_of(uid, lv(uid))
	if k < 0 or k > int(state["scrap"]):
		return false
	if data.parts_of(uid, lv(uid)) > int(state.get("parts", 0)):
		return false
	return not (u.has("need") and lv(u["need"]) <= 0)


func affordable_in(b: String) -> int:
	var c := 0
	for uid in data.UPGRADES:
		if data.UPGRADES[uid]["b"] == b and can_buy(uid):
			c += 1
	if b == "lokomotif" and not train_done() and int(train()["work"]) < 0:
		var st: Dictionary = data.TRAIN_STEPS[int(train()["step"])]
		if int(state["scrap"]) >= int(st["cost"]) and int(state.get("parts", 0)) >= int(st["parts"]):
			c += 1
	return c


func _default_state() -> Dictionary:
	return {"night": 1, "scrap": 70, "parts": 0, "lv": {}, "crew": [], "crew_seq": 0, "bar_hp": [], "wire_hp": [], "final": false, "kills": 0, "diff": 1,
		"train": {"step": 0, "work": -1, "days": 0}}


## Eski kayıtlar: "men" (sayfa adları) -> "crew" (isimli üyeler); "lokomotif" seviyesi -> tren adımı.
func _migrate() -> void:
	if state.has("men"):
		if state["crew"].is_empty():
			for i in state["men"].size():
				var c := _new_member(i)
				var sh: String = state["men"][i]
				for b in MEN:
					if sh.begins_with(b):
						c["body"] = b
				state["crew"].append(c)
		state.erase("men")
	if state["lv"].has("lokomotif"):
		var l: int = int(state["lv"]["lokomotif"])
		train()["step"] = maxi(int(train()["step"]), l * 4)
		state["lv"].erase("lokomotif")
	# iki bomba atar çukurundan biri artık havan
	if int(state["lv"].get("bombaatar", 0)) > 1:
		state["lv"]["bombaatar"] = 1
		state["lv"]["havan"] = 1
	if state["crew"].is_empty() and not state.has("perch"):      # eski kayıt: ekipsiz kalmasın
		state["crew"].append(_new_member(0))


## Oyunun kaydı: sonsuz savunma ayrı dosyada durur, asıl oyunun kaydına dokunmaz.
func save() -> void:
	career.check()
	Store.write(Endless.FILE if endless.on() else SAVE, state)
	career.save()


func has_save() -> bool:
	return Store.has(SAVE)


func _write_save(d: Dictionary) -> void:
	Store.write(SAVE, d)


func _read_save() -> Dictionary:
	return Store.read(SAVE, "night")


func new_game(diff := 1) -> void:
	state = _default_state()
	state["perch"] = false      # kahraman yalnız başlar; ekip sokaktan geldikçe büyür (special.gd)
	set_difficulty(diff, false)
	hud.fade_through(Color(0, 0, 0), func():
		story.play_opening(func():
			_enter_day()
			hud.toast(data.C["hello"], Color(1, 0.85, 0.6), 4.0)))


## Bölüm seçimi: yolculuğa ileri bir duraktan başlanır. Oraya gelmiş birinin elinde ne olurdu: orta karar bir ekip ve silahlar.
const KIT := {"silah_hasar": 4, "silah_hiz": 3, "sarjor": 3, "kritik": 2, "delici": 1, "seri": 1, "el_bombasi": 2, "molotof": 1, "can": 2, "tedavi": 1, "malzeme": 2,
	"cephane": 1, "kapasite": 5, "egitim": 2, "zirh": 1, "disiplin": 1, "w_shotgun": 1, "w_smg": 1, "w_lmg": 1, "w_sniper": 1, "wl_rifle": 1, "wl_shotgun": 1}
const KIT_GUNS := ["rifle", "shotgun", "lmg", "rifle", "smg"]


func start_at(i: int, diff := 1) -> void:
	state = _default_state()
	state["lv"] = KIT.duplicate()
	state["scrap"] = 160
	state["parts"] = 2
	state["night"] = 24
	state["perch"] = true
	for k in KIT_GUNS.size():
		var c := _new_member(k)
		c["weapon"] = KIT_GUNS[k]
		c["xp"] = 60 + 30 * k
		state["crew"].append(c)
	var ride: bool = Story.ROUTE[i]["kind"] == "ride"
	state["at"] = maxi(0, i - (1 if ride else 2))
	state["road"] = true
	set_difficulty(diff, false)
	save()
	hud.fade_through(Color(0, 0, 0), travel if ride else func(): story.reach(i, _arrived.bind(i)))


func continue_game() -> void:
	var d := _read_save()
	if d.is_empty():
		new_game()
		return
	state = _default_state()
	state.merge(d, true)
	_migrate()
	set_difficulty(difficulty(), false)
	hud.fade_through(Color(0, 0, 0), func():
		if state.get("fork", false):      # son gece atlatılmış, kapıdaki seçim bekliyor
			story.fork()
		elif state.get("road", false):      # şehirden çıkılmış, tren yolda
			travel()
		else:
			_enter_day())


# ------------------------------------------------------------------ zorluk, duraklatma, geri tuşu
func difficulty() -> int:
	return clampi(int(state.get("diff", 1)), 0, data.DIFFS.size() - 1)


## Dil ayarı: bütün yazılar yerinde değişir, telsiz sesi de o dile geçer.
func set_lang(l: String) -> void:
	prefs.Lang.setup(l)
	prefs.put("lang", l)
	if mode == "title":
		hud.show_title(has_save())
	elif mode == "day":
		hud.refresh_day()
	back.refresh_labels()
	hud.menu.redraw()



func set_difficulty(i: int, keep := true) -> void:
	state["diff"] = i
	Data.tune = (data.DIFFS[i]["tune"] as Dictionary).duplicate()
	if keep and mode == "day":
		save()


## Geceyi yarıda bırak: kayıt gece başında yazıldığı için o akşama dönülür.
func leave_night() -> void:
	front.running = false
	sfx.music_stop()
	sfx.weather("")
	hud.coach.cancel()
	continue_game()


func to_title() -> void:
	hud.menu.close()
	hud.coach.cancel()
	front.running = false
	sfx.music_stop()
	sfx.weather("")
	hud.fade_through(Color(0, 0, 0), func():
		mode = "title"
		hud.cin.shut()
		back.active = false
		back.visible = false
		back.drop_tex()
		front.sweep()
		use_city(state)
		_load_front_stage(gar_stage(state))
		front.visible = true
		front.set_process(true)
		front.clear_weather()
		front.show_wall(state)
		front.apply_globals()
		set_night_look(0.75)
		RenderingServer.global_shader_parameter_set("night_amount", 0.75)
		_fit()
		hud.show_title(has_save())
		sfx.ambience(true, -13.0, "night"), 1.0)


## Sonsuz savunma kayıttan kart ekranına döner (başlıktan).
func enter_cards() -> void:
	hud.fade_through(Color(0, 0, 0), func():
		mode = "cards"
		back.active = false
		back.visible = false
		front.sweep()
		use_city(state)
		front.visible = true
		front.set_process(true)
		_load_front_stage(gar_stage(state))
		front.apply_globals()
		set_night_look(0.6)
		RenderingServer.global_shader_parameter_set("night_amount", 0.6)
		_fit()
		sfx.ambience(true, -13.0, "night")
		hud.boards.cards())


## Oyuncu sonsuz savunmayı kendi bitirir: o ana kadarki puan yazılır.
func end_endless() -> void:
	if not endless.on() or not (mode == "night" or mode == "cards"):
		return
	front.running = false
	sfx.music_stop()
	sfx.weather("")
	hud.coach.cancel()
	endless.finish()


func pause() -> void:
	if hud.menu.is_open() or not (mode == "day" or mode == "night" or mode == "cards"):
		return
	hud.menu.open(hud.menu.pause_page)


func _notification(what: int) -> void:
	if hud == null or prefs == null:
		return
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		_go_back()
	elif what == NOTIFICATION_APPLICATION_RESUMED:
		nudge_world()
	elif what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		# telefon çaldı, başka uygulamaya geçildi: gece durur
		if mode == "night" and front.running and not auto:
			pause()


## Dünya ayrı görüntüde durduğu için dokunuşlar buradan sahnelere verilir (konumlar aynı ölçüde).
func _unhandled_input(ev: InputEvent) -> void:
	if get_tree().paused:
		return
	if front.visible:
		front.on_input(ev)
	elif back.visible:
		back.on_input(ev)


func _unhandled_key_input(ev: InputEvent) -> void:
	if ev.is_action_pressed("ui_cancel"):
		_go_back()


func _go_back() -> void:
	if hud.menu.is_open():
		hud.menu.back()
	elif hud.cin.on():
		hud.cin.skip()
	elif is_instance_valid(hud.map_page) and not hud.map_page.is_queued_for_deletion():
		hud.map_page.queue_free()
	elif hud.panel.visible:
		hud.close_panel()
	elif mode == "title":
		hud.menu.open(hud.menu.confirm_page.bind("OYUNDAN ÇIK", "Son Tren kapatılsın mı?", "ÇIK", func(): get_tree().quit()))
	elif mode == "day" or mode == "night" or mode == "cards":
		pause()


func go_day() -> void:
	hud.fade_through(Color(1.0, 0.9, 0.75), _enter_day, 1.2)


func _enter_day() -> void:
	mode = "day"
	use_city(state)
	front.running = false
	front.visible = false
	front.set_process(false)
	front.rest()
	back.visible = true
	back.load_tex()
	back.set_step(back_step())
	back.apply_globals()
	back.enter_day()
	set_night_look(0.0)
	_fit()
	hud.show_day()
	if state.has("event"):
		hud.show_event()
	front.clear_weather()
	sfx.ambience(false)     # gündüz arka plan sesi yok: yalnız kampta görülen işlerin kısa sesleri
	sfx.music_stop()
	sfx.weather("")
	save()


func start_night() -> void:
	if mode != "day":
		return
	if train_done():
		state["final"] = true
	save()
	hud.close_panel()
	_begin_night()


## Geceye (sonsuz savunmada dalgaya) geçiş: ekran kararır, harita ve sayfalar hazır olunca açılır.
func _begin_night() -> void:
	hud.wait_lbl.text = "SIRADAKİ DALGA" if endless.on() else "GECE ÇÖKÜYOR"
	if Data.city == city_of(state):      # başka şehrin haritası açılacaksa perde kapanınca yüklenir
		front.prefetch_crew()
		_prepare_maps()
	hud.fade_through(Color(0, 0, 0), func():
		mode = "night"
		use_city(state)
		back.active = false
		back.visible = false
		front.visible = true
		front.set_process(true)
		_load_front_stage(gar_stage(state))
		front.apply_globals()
		back.drop_tex()
		_fit()
		front.start_night(int(state["night"]))
		hud.show_night(int(state["night"]))
		sfx.ambience(true, -12.0, "night")
		sfx.music_start(), 1.4, front.settle)


func _on_night_end(won: bool) -> void:
	sfx.music_stop()
	sfx.weather("")
	var n: int = state["night"]
	if won:
		front.goal_settle()
	var was_open: bool = career.endless_open()
	career.night_over(front, won, n, endless.on())
	if endless.on():
		endless.wave_end(won)
		return
	if front.ride.on:
		_leg_end(won)
		return
	if not won:
		career.check()
		career.save()
		mode = "over"
		# yenilgi boşa gitmez: toplanan hurdanın yarısı kalır, sonraki deneme biraz hafif olur
		var kept: int = int(front.stats["scrap"]) / 2
		var d := _read_save()
		if not d.is_empty():
			d["scrap"] = int(d.get("scrap", 0)) + kept
			d["mercy"] = int(d.get("mercy", 0)) + 1
			_write_save(d)
		hud.show_gameover(data.here(n), kept)
		return
	state.erase("mercy")
	var st: Dictionary = front.stats.duplicate()
	st["combo"] = front.best_combo
	st["bar"] = front.bar.total_frac()
	state["scrap"] += st["scrap"]
	state["kills"] = int(state.get("kills", 0)) + st["kills"]
	var extra := []
	var fresh := _crew_after(extra)
	if state.get("final", false):
		mode = "ending"
		state["fork"] = true      # kayıt kapıdaki seçimde bekler
		save()
		hud.fade_through(Color(0, 0, 0), func():
			_leave_front()
			story.fork(), 2.0)
		return
	state["night"] = n + 1
	_expedition_morning(extra)
	_heal_morning(extra, fresh)
	# sabah: yarı onarım bedava, yeni gelen
	for i in state["bar_hp"].size():
		state["bar_hp"][i] = minf(1.0, float(state["bar_hp"][i]) + 0.25)
	if front.special.perch_in:
		state["perch"] = true
	# ekip geceleri sokaktan gelenlerle büyür; tek başına kalana sabah biri kapıyı çalar, yaralı grubundan biri silah ister
	if crew().size() < capacity() and ((crew().is_empty() and data.here(n) >= 2) or (front.special.kind == "yarali" and front.special.won > 0)):
		var nc := _new_member(int(state.get("crew_seq", 0)))
		state["crew"].append(nc)
		extra.append((data.say("Sabah %s garın kapısına geldi (%s).") if front.special.kind != "yarali" else "Yaralılardan %s silah istedi (%s).") % [nc["name"], data.TRADES.get(nc["body"], "")])
	# tren parçası: her sabah 1, hurdacı ekibi şansı, gece düşen parçalar
	var pg: int = 1 + int(front.stats.get("parts", 0))
	for k in lv("hurdaci"):
		if randf() < 0.35:
			pg += 1
	state["parts"] = int(state.get("parts", 0)) + pg
	extra.append("Tren parçası +%d (elde %d)." % [pg, state["parts"]])
	_train_morning(extra)
	if not front.goal.is_empty():
		extra.push_front("Gece görevi (%s): %s" % [front.goal["text"], "başarıldı, +%d hurda." % front.goal["scrap"] if front.goal_done else "olmadı."])
	for ln in front.special.result:
		extra.push_front(ln)
	if not was_open and career.endless_open():
		extra.push_front("Ana menüde SONSUZ SAVUNMA açıldı.")
	back.want_tex(back_step())      # sabah sahnesi sonuç ekranında arka planda yüklenir
	state.erase("mod")      # geceye özgü hâller sabah biter
	Events.roll(self)
	mode = "results"
	hud.show_results(data.here(n), st, extra)
	save()


## Kazanılan gecenin sahadan duruma dönüşü: siper, izler, ekip (sonsuz savunma da kullanır). Yeni yaralıları döndürür.
func _crew_after(extra: Array) -> Array:
	state["bar_hp"] = front.bar.hp_fracs()
	state["scars"] = front.fx.scars_out()      # patlama çukurları ve yanık izleri sokakta kalır
	state["wire_hp"] = front.bar.wire_fracs()
	# düşen adamlar; sağ kalanlar tecrübe kazanır
	var alive := []
	var fresh := []
	for d in front.defenders:
		if d.is_hero or not d.member.has("id"):      # kahraman ve pencere nişancısı ekip listesinde değil
			continue
		var c: Dictionary = d.member
		c["kills"] = int(c.get("kills", 0)) + d.kills
		if d.alive():
			c["xp"] = int(c.get("xp", 0)) + d.kills + 5
			c["nights"] = int(c.get("nights", 0)) + 1
			var r0: int = data.rank_of(int(c["xp"]) - d.kills - 5)
			var r1: int = data.rank_of(int(c["xp"]))
			if r1 > r0:
				extra.append("%s terfi etti: %s." % [c["name"], data.RANKS[r1]["name"]])
			alive.append(c)
		elif d.saved:
			c["injured"] = 2
			fresh.append(c)
			alive.append(c)
			extra.append("Arkadaşları yetişti: %s 2 gün yatacak." % c["name"])
		elif randf() < 0.3 * lv("tedavi") + 0.06 * int(state.get("meds", 0)):
			c["injured"] = 3
			fresh.append(c)
			alive.append(c)
			extra.append("Revir kurtardı: %s 3 gün yatacak." % c["name"])
		else:
			extra.append("%s düştü. Toprağı bol olsun." % c["name"])
	var fought := {}
	for d in front.defenders:
		if not d.is_hero and d.member.has("id"):
			fought[int(d.member["id"])] = true
	for c in crew():
		if not fought.has(int(c["id"])):
			alive.append(c)
	state["crew"] = alive
	state["bonus_gren"] = mini(int(state.get("bonus_gren", 0)), front.grenades)
	return fresh


## Cephe sahnesi kapanır (gündüze, kalkışa ya da hikâyeye geçerken).
func _leave_front() -> void:
	front.running = false
	front.visible = false
	front.set_process(false)
	front.rest()
	front.clear_weather()


## Trene binildi: şafakta ekip vagonlara geçer, tren raylardan kayıp gider. Perde kapalıyken çağrılır.
## Kayıt artık yoldadır (state["road"]): oyun burada kapansa da sıradaki şehre varılır.
func depart() -> void:
	mode = "ending"
	state.erase("fork")
	state["road"] = true
	if Data.city == "haydarpasa":
		career.departed(difficulty() >= 2)
	save()
	_departure()


## Yol: harita, bölüm kapakları ve sıradaki şehir. Hazır olan son şehir geçildiyse yolculuk orada bekler.
## Perde kapalıyken çağrılır.
func travel() -> void:
	var to: int = story.next_stand()
	if to < 0:
		mode = "win"
		hud.show_road()
		return
	var rd: String = Story.ROUTE[to - 1]["id"]
	if not Ride.ready(rd):      # bu yolun savaşı henüz yok: yalnız haritada gidilir
		story.travel(to, _arrived.bind(to))
		return
	var leg := int(state.get("leg", 0))
	story.hit_road(to, leg, func(): _begin_leg(rd, leg), front.settle)


func _arrived(to: int) -> void:
	arrive(to)
	_enter_day()
	hud.toast(data.C["hello"], Color(1, 0.85, 0.6), 5.0)


## Yolun bir ayağı başlar (perde kapalıyken).
func _begin_leg(rd: String, leg: int) -> void:
	mode = "night"
	back.active = false
	back.visible = false
	front.visible = true
	front.set_process(true)
	use_ride(rd, leg)
	back.drop_tex()
	_fit()
	front.start_night(int(state["night"]))
	hud.show_leg()
	sfx.ambience(true, -12.0, "night")
	sfx.music_start()


## Ayak bitti: tünelde yaralar sarılır, vagon onarılır, sıradaki ayağa geçilir. Son ayaktan sonra şehre varılır.
func _leg_end(won: bool) -> void:
	var rd: String = front.ride.id
	if not won:
		mode = "over"
		var kept: int = int(front.stats["scrap"]) / 2
		var d := _read_save()
		if not d.is_empty():
			d["scrap"] = int(d.get("scrap", 0)) + kept
			d["mercy"] = int(d.get("mercy", 0)) + 1
			d["wagon"] = maxf(0.75, float(d.get("wagon", 1.0)))
			_write_save(d)
		hud.show_gameover(0, kept)
		return
	state.erase("mercy")
	state["scrap"] += int(front.stats["scrap"])
	state["kills"] = int(state.get("kills", 0)) + int(front.stats["kills"])
	var leg: int = front.ride.k + 1
	if leg < front.ride.legs().size():
		state["leg"] = leg
		state["wagon"] = front.ride.rest_frac()
		save()
		sfx.play("train_whistle", -8.0)
		hud.wait_lbl.text = "TÜNEL"
		hud.fade_through(Color(0, 0, 0), func(): _begin_leg(rd, leg), 1.8, front.settle)
		return
	state.erase("leg")
	state.erase("wagon")
	var to: int = story.next_stand()
	hud.fade_through(Color(0, 0, 0), func():
		_leave_front()
		story.reach(to, _arrived.bind(to)), 1.8)


## Yeni şehre varış: kaleye ait ne varsa geride kaldı, siper sıfırdan kurulur. Ekip, silahlar ve beceriler trenle geldi;
## yaralılar yolda iyileşti.
func arrive(i: int) -> void:
	for k in City.FORT:
		state["lv"].erase(k)
	for k in City.STATE:
		state.erase(k)
	if int(prefs.d.get("reach", 0)) < i:      # varılan durak yeni oyunda da seçilebilir
		prefs.put("reach", i)
	var n := int(state["night"]) + 1
	state.merge({"at": i, "night": n, "base_night": n, "bar_hp": [], "wire_hp": [], "final": false, "train": {"step": 0, "work": -1, "days": 0}}, true)
	for c in crew():
		c.erase("injured")
	use_city(state)
	var gift: Dictionary = data.C.get("gift", {})
	for k in gift:
		state[k] = int(state.get(k, 0)) + int(gift[k])


func _departure() -> void:
	_leave_front()
	back.visible = true
	back.load_tex()
	back.set_step((back_layout["steps"] as Array).size() - 1)
	back.apply_globals()
	set_night_look(0.0)
	_fit()
	hud.show_ending()
	sfx.ambience(false)
	hud.ending_caption("ŞAFAK", "Son gece bitti. %d kişi trene biniyor." % (crew().size() + 1))
	back.play_departure(func():
		hud.fade_through(Color(0, 0, 0), func():
			sfx.ambience(false)
			travel(), 1.6))


func buy(uid: String) -> void:
	var l := lv(uid)
	var c: int = data.cost_of(uid, l)
	if not can_buy(uid):
		return
	state["scrap"] -= c
	state["parts"] = int(state.get("parts", 0)) - data.parts_of(uid, l)
	state["lv"][uid] = l + 1
	sfx.play("build", -6.0)
	var u: Dictionary = data.UPGRADES[uid]
	hud.toast("%s: seviye %d" % [u["name"], l + 1], Color(1, 0.85, 0.5))
	if uid == "siper":
		state["bar_hp"] = []
		hud.toast("Siper yeniden kuruldu: " + data.TIERS[l + 1]["name"], Color(1, 0.85, 0.5))
	elif uid == "tel":
		state["wire_hp"] = []
	elif uid == "kapasite":
		hud.toast(data.say("Yatak hazır. Işığımızı gören biri bu gece gara koşabilir."), Color(0.9, 0.95, 1.0), 3.0)
	elif u.has("w") and uid.begins_with("w_"):
		hud.toast("Yeni silah: %s. Koğuştan ekibe dağıt." % data.WEAPONS[u["w"]]["name"], Color(1, 0.85, 0.5), 3.0)
	hud.bought = uid
	back.refresh_labels()
	nudge_world()
	hud.refresh_day()
	save()


func repair() -> void:
	var c := repair_cost()
	if c <= 0 or c > state["scrap"]:
		return
	state["scrap"] -= c
	state["bar_hp"] = []
	state["wire_hp"] = []
	sfx.play("build", -6.0)
	hud.toast("Siper onarıldı.", Color(1, 0.85, 0.5))
	hud.refresh_day()
	save()


# ------------------------------------------------------------------ otomatik test (--auto, --shots=klasör)
## Yönetim ekranı açıkken arkadaki üs yeniden çizilmez: menü en zayıf telefonda bile akıcı kayar.
var world_rests := false

func _rest_world() -> void:
	var r: bool = mode == "day" and hud.panel.visible and hud.panel.modulate.a > 0.99
	if r != world_rests:
		world_rests = r
		world.render_target_update_mode = SubViewport.UPDATE_ONCE if r else SubViewport.UPDATE_ALWAYS


## Donuk arka plan bir kez tazelenir (satın alma, boyut değişimi, uygulamaya dönüş).
func nudge_world() -> void:
	if world_rests:
		world.render_target_update_mode = SubViewport.UPDATE_ONCE


## Ekran görüntüsü denemesi: uydurma sicille rekor, başarım ve kart ekranları.
func _board_step(what: String) -> void:
	match what:
		"b_sicil":
			var r := RandomNumberGenerator.new()
			r.seed = 5
			career.d.merge({"nights": 14, "best_night": 9, "kills": 1312, "head": 164, "boom": 211, "burn": 48, "shots": 5120, "hits": 3480, "lost": 6, "saved": 3, "goals": 9, "combo": 34, "multi": 7, "giants": 2, "best_wave": 17, "best_score": 48210}, true)
			for i in 7:
				career.d["runs"].append({"w": 17 - i * 2, "s": 48210 - i * 6110 + r.randi() % 900, "k": 812 - i * 97, "h": 120 - i * 9, "d": [1, 2, 1, 0, 1, 1, 0][i], "t": 1540 - i * 170, "at": "2026-12-%02d" % (24 - i)})
			career.check()
			hud.show_title(true)
		"b_sayfa": hud.menu.open(hud.menu.endless_page)
		"b_rekor": hud.menu.open(hud.menu.records_page)
		"b_basarim": hud.menu.open(hud.menu.feats_page)
		"b_basla":
			hud.menu.close()
			endless.begin(1)
		"b_kart":
			var w := int(OS.get_environment("ST_BOARDS"))
			if w > 1:
				state["night"] = w
				front.night_n = w
				state["lv"].merge({"siper": 2, "kapasite": 4, "bombaatar": 1, "gar": 1, "w_lmg": 1, "varil": 1, "silah_hasar": 3}, true)
				state["crew"].append(_new_member(2))
			front.stats["points"] = 640
			front.stats["scrap"] = 212
			front.stats["kills"] = 41
			front.running = false
			_on_night_end(true)
			if OS.get_environment("ST_CARDS") != "":
				state["offer"] = Array(OS.get_environment("ST_CARDS").split(","))
				hud.boards.cards(false)
		"b_al":
			endless.take(endless.offer()[1])
			hud.boards.cards(false)
		"b_kart2":
			endless.reroll()
			hud.boards.cards(false)
		"b_mola": pause()
		"b_son":
			hud.menu.close()
			end_endless()


func _process(delta: float) -> void:
	_govern(delta)
	_rest_world()
	if not auto:
		return
	test_t += delta
	if mode == "night" and front.running and OS.get_environment("ST_PEACE") != "":      # denemede kimse ateş etmez
		for w in front.defenders:
			w.cd = 5.0
			w.reload_t = 5.0
			w.hp = w.max_hp
		for tu in front.turrets:
			tu["cd"] = 5.0
	if mode == "night" and front.running and front.hero and OS.get_environment("ST_NOAIM") == "":
		var best = null
		var bd := INF
		for z in front.zombies:
			if z.alive() and z.state != "enter":
				var d: float = z.pos.x - (2000.0 if z.state == "breach" or z.state == "attack" else 0.0)
				if d < bd:
					bd = d
					best = z
		if best:
			front.aim = front.aim.lerp(best.pos, minf(1.0, delta * 8.0))
	if shots_dir == "":
		return
	var plan := [
		[2.0, "title"], [2.5, "new"], [5.5, "day"], [6.0, "panel"], [8.0, "panel_shot"], [8.5, "night"],
		[14.0, "n1"], [24.0, "n2"], [34.0, "n3"], [46.0, "n4"],
	]
	if OS.get_environment("ST_LONG") != "":
		plan = plan.slice(0, plan.size() - 1) + [[46.0, "n4b"], [58.0, "n5"], [70.0, "n6"], [82.0, "n7"], [95.0, "n8"]]
	if OS.get_environment("ST_PANELS") != "":
		plan = [[0.5, "new"], [2.0, "day"]]
		var tt := 2.2
		for q in OS.get_environment("ST_PANELS").split(","):      # "atolye:Mermi,ekip,silahhane:lmg"
			plan.append([tt, "pg_" + q])
			plan.append([tt + 0.7, "ps_" + q])
			tt += 0.8
		plan.append([tt, "quit"])
	if OS.get_environment("ST_FX") != "":
		plan = [[2.0, "title"], [2.5, "new"], [5.5, "day"], [6.0, "night"], [26.0, "fx"], [26.06, "fs1"], [26.35, "fs2"], [27.2, "fs3"], [29.5, "fs4"], [30.0, "quit"]]
	if OS.get_environment("ST_AT") != "":      # gece başladıktan sonra istenen saniyelerde birer görüntü: "14,15.5,18"
		plan = [[0.3, "new"], [1.0, "night"]]
		for x in OS.get_environment("ST_AT").split(","):
			plan.append([1.0 + float(x), "at_" + x])
		plan.append([plan[-1][0] + 0.3, "quit"])
	if OS.get_environment("ST_END") != "":
		plan = [[2.0, "title"], [2.5, "new"], [5.0, "end"], [9.0, "e1"], [14.0, "e2"], [19.5, "e3"], [23.5, "e4"], [34.0, "e5"], [35.0, "quit"]]
	if OS.get_environment("ST_STORY") != "":      # hikâye ekranları: "ac:3,ac:9,ac:20,kapi:8,bolum1:5,harita:4"
		plan = [[0.4, "new"]]
		var tt := 1.6
		var prev := ""
		var mk := 0.0
		for q in OS.get_environment("ST_STORY").split(","):
			var w := q.split(":")
			if w[0] != prev:
				plan.append([tt, "st_" + w[0]])
				prev = w[0]
				mk = tt
			plan.append([mk + float(w[1]), "sh_" + w[0] + "_" + w[1]])
			tt = mk + float(w[1]) + 0.5
		plan.append([tt, "quit"])
	if OS.get_environment("ST_MENU") != "":      # başlık, zorluk, ayarlar, öğretici ve duraklatma
		plan = [[2.0, "title"], [2.3, "m_diff"], [2.8, "s_diff"], [3.0, "m_set"], [3.5, "s_set"], [3.7, "m_fresh"], [6.6, "c_day"], [6.8, "panel"], [8.4, "c_al"], [8.6, "m_close"],
			[10.2, "c_gece"], [10.4, "night"], [16.0, "c_n1"], [24.0, "c_n2"], [24.2, "m_pause"], [24.6, "s_pause"], [24.8, "m_title"], [27.0, "s_title"], [27.2, "quit"]]
	if OS.get_environment("ST_DAY") != "":      # üs denemesi: ST_DAY saniye boyunca gündüz
		plan = [[0.3, "new"], [2.5, "day"], [float(OS.get_environment("ST_DAY")), "quit"]]
	if OS.get_environment("ST_SEFER") != "":
		plan = [[2.0, "title"], [2.5, "new"], [5.0, "p_sefer"], [5.3, "sel"], [6.0, "s_sefer"], [6.3, "go"], [7.0, "s_sefer2"], [7.2, "morning"], [8.0, "p_ekip"], [8.8, "s_ekip"], [9.0, "quit"]]
	if OS.get_environment("ST_EVENT") != "":      # sabah olayı kartı
		plan = [[2.0, "title"], [2.5, "new"], [5.0, "event"], [6.2, "s_event"], [6.4, "ev_pick"], [7.6, "s_event2"], [7.8, "quit"]]
	if OS.get_environment("ST_BOARDS") != "":      # sonsuz savunma, rekorlar, başarımlar
		plan = [[0.5, "b_sicil"], [1.0, "s_b_baslik"], [1.2, "b_sayfa"], [1.7, "s_b_sayfa"], [1.9, "b_rekor"], [2.4, "s_b_rekor"], [2.6, "b_basarim"], [3.1, "s_b_basarim"], [3.3, "b_basla"], [10.0, "s_b_gece"], [10.2, "b_kart"],
			[11.2, "s_b_kart"], [11.4, "b_al"], [11.9, "s_b_kart2"], [12.1, "b_kart2"], [12.6, "s_b_kart3"], [12.8, "b_mola"], [13.2, "s_b_mola"], [13.4, "b_son"], [14.4, "s_b_son"], [14.6, "quit"]]
	if OS.get_environment("ST_AT") != "" and OS.get_environment("ST_HIZ") != "":      # istenen ana kadar çizmeden ilerler
		var near := false
		if test_step < plan.size() and String(plan[test_step][1]).begins_with("at_") and not front.running:      # süre savaş başlayınca işler
			test_t -= delta
		for q in plan:
			near = near or (String(q[1]).begins_with("at_") and test_t > float(q[0]) - 1.8 and test_t < float(q[0]) + 0.35)
		RenderingServer.render_loop_enabled = near
	if test_step < plan.size() and test_t >= plan[test_step][0]:
		var what: String = plan[test_step][1]
		test_step += 1
		if what.begins_with("at_"):
			_shot(what)
		if what.begins_with("pg_"):      # yönetim ekranı sayfası: "atolye:Mermi", "silahhane:lmg", "sonuc"
			var q := what.substr(3).split(":")
			if q[0] == "sonuc":
				var ex: Array = []
				for i in 9:
					ex.append(["Kemal yaralı, 2 gün yatacak.", "Zeynep terfi etti: Onbaşı", "Sefer: Karakoldan 60 hurda, 1 parça geldi", "Tren: Kazan boruları tamamlandı"][i % 4])
				hud.show_results(4, {"kills": 58, "scrap": 214, "shots": 300, "hits": 210, "parts": 2, "combo": 14, "bar": 0.72}, ex)
			elif q[0] == "menu":
				hud.menu.open(hud.menu.settings_page)
			elif q[0] == "yenilgi":
				hud.show_gameover(5, 84)
			elif q[0] == "kazanma":
				hud.show_road()
			elif q[0] == "yarali":
				for i in 3:
					state["crew"][i]["injured"] = i + 1
				hud.open_building("revir", false)
			else:
				if q.size() > 1:
					hud.panel_group[q[0]] = q[1]
					hud.pages.gun = q[1]
				hud.open_building(q[0], false)
		if what.begins_with("ps_"):
			_shot("p_" + what.substr(3).replace(":", "_").to_ascii_buffer().get_string_from_ascii().validate_filename())
		if what.begins_with("st_"):
			if is_instance_valid(hud.map_page):
				hud.map_page.queue_free()
			match what.substr(3):
				"ac": story.play_opening(_enter_day)
				"kapi": story.fork()
				"harita": story.peek()
				"kal": hud.show_stay()
				_:
					var bi := int(what.substr(4))      # "b2": iki numaralı bölümün haritası ve kapağı
					var ra: Dictionary = story.ROUTE[bi]
					story.chapter(bi, story.Journey.km_of(story.ROUTE[maxi(0, bi - 1)].get("from", "haydarpasa")), story.Journey.km_of(ra["id"] if ra["kind"] == "stand" else ra["from"]), func(): hud.show_road())
		if what.begins_with("sh_"):
			_shot(what.substr(3).replace(".", "_"))
		if what.begins_with("s_b_"):
			_shot(what.substr(2))
		if what.begins_with("b_"):
			_board_step(what)
		match what:
			"title": _shot("01_title")
			"new":
				state = _default_state()
				if OS.get_environment("ST_CITY") != "":      # denemede başka şehir: ST_CITY=2 (Story.ROUTE sırası)
					state["at"] = int(OS.get_environment("ST_CITY"))
					state["perch"] = true
				state["scrap"] = 2000
				state["lv"] = {"siper": int(OS.get_environment("ST_TIER") if OS.get_environment("ST_TIER") != "" else "0"), "mayin": 1, "varil": 1, "kapasite": 6, "mg": 2, "bombaatar": 1, "havan": 1, "mg_hiz": 1, "agl_hasar": 1, "el_bombasi": 1, "tel": int(OS.get_environment("ST_WIRE") if OS.get_environment("ST_WIRE") != "" else "0")}
				var nm := int(OS.get_environment("ST_MEN")) if OS.get_environment("ST_MEN") != "" else 5
				state["lv"]["gar"] = int(OS.get_environment("ST_GAR")) if OS.get_environment("ST_GAR") != "" else 0
				state["lv"].merge({"w_shotgun": 1, "w_smg": 1, "w_sniper": 1, "w_lmg": 1, "w_glauncher": 1, "w_flame": 1})
				state["crew"] = []
				var ws: Array = ["rifle", "shotgun", "lmg", "sniper", "smg", "rifle", "shotgun"]
				if OS.get_environment("ST_ARM") != "":      # denemede ekibin silahları: "flame,glauncher"
					var arm := OS.get_environment("ST_ARM").split(",")
					for i in ws.size():
						ws[i] = arm[i % arm.size()]
				if OS.get_environment("ST_HG") != "":
					for w in data.HERO_GUN_ORDER:
						state["lv"]["hg_" + w] = 1
				for i in nm:
					var c := _new_member(i)
					c["weapon"] = ws[i % ws.size()]
					c["xp"] = i * 60
					state["crew"].append(c)
				state["parts"] = 6
				state["train"] = {"step": int(OS.get_environment("ST_TRAIN")) if OS.get_environment("ST_TRAIN") != "" else 5, "work": -1, "days": 0}
				state["night"] = int(OS.get_environment("ST_NIGHT") if OS.get_environment("ST_NIGHT") != "" else "3")
				if OS.get_environment("ST_CITY") != "":      # ST_NIGHT bu şehirdeki gece sayısıdır
					state["base_night"] = 25
					state["night"] += 24
				_enter_day()
			"day": _shot("02_day")
			"m_diff": hud.menu.open(hud.menu.difficulty_page)
			"s_diff": _shot("50_zorluk")
			"m_set": hud.menu.open(hud.menu.settings_page)
			"s_set": _shot("51_ayarlar")
			"m_fresh":
				hud.menu.close()
				new_game(1)
			"c_day": _shot("52_ipucu_gun")
			"c_al": _shot("53_ipucu_al")
			"m_close": hud.close_panel()
			"c_gece": _shot("54_ipucu_gece")
			"c_n1": _shot("55_ipucu_nisan")
			"c_n2": _shot("56_ipucu_tut")
			"m_pause": pause()
			"s_pause": _shot("57_durak")
			"m_title": to_title()
			"s_title": _shot("58_baslik")
			"panel": hud.open_building("atolye")
			"panel_shot": _shot("03_panel")
			"p_ekip": hud.open_building("ekip")
			"s_ekip": _shot("03b_ekip")
			"p_silah": hud.open_building("silahhane")
			"s_silah": _shot("03c_silahhane")
			"p_tren": hud.open_building("lokomotif")
			"s_tren": _shot("03d_tren")
			"quit": get_tree().quit()
			"end":
				state["train"] = {"step": data.TRAIN_STEPS.size(), "work": -1, "days": 0}
				_departure()
			"e1": _shot("20_end_a")
			"e2": _shot("21_end_b")
			"e3": _shot("22_end_c")
			"e4": _shot("23_end_d")
			"e5": _shot("24_win")
			"event":
				Events.open(self, OS.get_environment("ST_EVENT"))
				hud.show_event()
			"s_event": _shot("40_olay")
			"ev_pick": hud._event_done(Events.by_id(state["event"]["id"]), 0)
			"s_event2": _shot("41_olay_sonuc")
			"p_sefer":
				state["train"] = {"step": 3, "work": -1, "days": 0}
				state["night"] = 5
				state["crew"][1]["injured"] = 2
				hud.open_building("sefer")
			"sel":
				hud.sefer_dest = "karakol"
				hud.sefer_sel = [int(state["crew"][0]["id"]), int(state["crew"][2]["id"])]
				hud.open_building("sefer", false)
			"s_sefer": _shot("30_sefer")
			"go":
				plan_expedition("karakol", hud.sefer_sel)
				hud.open_building("sefer", false)
			"s_sefer2":
				_shot("31_sefer_plan")
				print("DEFENDERS ", defenders_tonight().size(), " / ", crew().size())
			"morning":
				var ex := []
				_expedition_morning(ex)
				_heal_morning(ex, [])
				print("MORNING ", ex)
			"fx":
				front.debug_fx()
				if OS.get_environment("ST_FX") == "2":
					get_tree().paused = true
			"fs1": _shot("12_fx_a")
			"fs2": _shot("13_fx_b")
			"fs3": _shot("14_fx_c")
			"fs4": _shot("15_fx_d")
			"night":
				if OS.get_environment("ST_RIDE") != "":      # yol savaşı: ST_RIDE=ayak (0..2)
					state["road"] = true
					var lg := int(OS.get_environment("ST_RIDE"))
					hud.fade_through(Color(0, 0, 0), func(): _begin_leg("yol1", lg), 1.0, front.settle)
				else:
					start_night()
			"n1": _shot("04_night_a")
			"n2": _shot("05_night_b")
			"n3": _shot("06_night_c")
			"n4":
				_shot("07_night_d")
				get_tree().quit()
			"n4b": _shot("07_night_d")
			"n5": _shot("08_night_e")
			"n6": _shot("09_night_f")
			"n7": _shot("10_night_g")
			"n8":
				_shot("11_night_h")
				get_tree().quit()


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(shots_dir.path_join(name + ".png"))
	print("SHOT %s  doku %d MB, bellek %d MB, çizim %d, düğüm %d" % [name, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0,
		OS.get_static_memory_usage() / 1048576.0, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
