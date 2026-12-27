## Caddedeki tramvayın yan pencereleri. Sürü gecesine kadar camlar yerindedir: kirli, kanlı. O gece içeridekiler cama vurur,
## cam yıldız yıldız çatlar, sonra patlar. Yanında bomba patlarsa cam o an kırılır. Kırılan cam bir daha gelmez (state["tram_glass"]).
## İçeridekiler gerçek zombi görüntüleridir; derinlik haritası onları yalnız pencere boşluğundan gösterir.
extends RefCounted

# Tramvayın haritadaki yeri (tools/blender/street.py: wreck_tram çağrısı) ve pencere bandının ölçüleri (ruinkit.py), metre
const POS := Vector2(18.6, -6.75)
const ROT := 0.045
const LEAN := 0.1
const LIFT := -0.12
const LEN := 8.4
const HALF := 1.075
const BAY := 0.857
const N := 7
const FLOOR := 0.30                           # taban 0,62; öne eğilip yüzlerini cama dayarlar
const LAST := 4                               # sürünün ilk çıktığı gece: sonrasında cam yok

var f                                         # front.gd
var panes: Array = []
var mask := 0
var crack: Array = []
var who: Array = []                           # cama vuranlar
var mat: ShaderMaterial


func setup(front) -> void:
	f = front


## Tramvayın kendi ekseninden (u boyuna, w yana, v yukarı; metre) sahneye: x, y yerel nokta, z yükseklik (px)
func at(u: float, w: float, v: float) -> Vector3:
	var w2 := w * cos(LEAN) + v * sin(LEAN)
	var v2 := v * cos(LEAN) - w * sin(LEAN) + LIFT
	return Vector3((POS.x + u * cos(ROT) - w2 * sin(ROT)) * 40.0, (POS.y + u * sin(ROT) + w2 * cos(ROT)) * 40.0, v2 * 40.0)


func mid(i: int) -> float:
	return -LEN * 0.5 + 1.2 + (i + 0.5) * BAY


## Pencerenin önündeki yer.
func front_of(i: int, d := 0.3) -> Vector2:
	var g := at(mid(i), HALF + d, 0.0)
	return Vector2(g.x, g.y)


func show(state: Dictionary, night: int) -> void:
	mask = int(state.get("tram_glass", 127 if night <= LAST else 0)) if f.data.city == "haydarpasa" else 0
	crack = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
	if panes.is_empty() and mask != 0:
		mat = ShaderMaterial.new()
		mat.shader = load("res://shaders/tram_glass.gdshader")
		mat.set_shader_parameter("noise_tex", load("res://assets/fx/noise.png"))
		for i in N:
			var n := Node2D.new()
			var g := front_of(i, 0.12)
			n.position = f.iso.screen(g, 0.0)
			n.material = mat
			n.z_as_relative = false
			n.z_index = f.iso.sort_z(g, 0.0) - 2
			n.draw.connect(_draw_pane.bind(n, i))
			f.add_child(n)
			panes.append(n)
	for i in panes.size():
		panes[i].visible = mask & (1 << i) != 0
		panes[i].queue_redraw()


func _draw_pane(n: Node2D, i: int) -> void:
	var u := mid(i)
	var pts := PackedVector2Array()
	for q in [Vector2(-0.362, 2.475), Vector2(0.362, 2.475), Vector2(0.362, 1.465), Vector2(-0.362, 1.465)]:
		var g := at(u + q.x, HALF - 0.02, q.y)
		pts.append(f.iso.screen(Vector2(g.x, g.y), g.z) - n.position)
	var c := Color(i / 16.0, crack[i], 0.0)
	n.draw_polygon(pts, PackedColorArray([c, c, c, c]), PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]))


func whole(i: int) -> bool:
	return mask & (1 << i) != 0


## İçeridekiler cama yaklaşır. sheets: gecenin bellekteki sayfaları
func gather(kinds: Array) -> void:
	drop()
	var slots := [0, 2, 3, 5, 6, 1]
	var used := []
	for j in mini(slots.size(), kinds.size()):
		var ls: Array = f.hum.only_ready(f.night_sheets.get(kinds[j], ["walker"]) + f.night_sheets.get("walker", []) + f.night_sheets.get("runner", []))
		ls = ls.filter(func(s): return f.hum.get_sheet(s).clips.has("claw"))
		if ls.is_empty():
			continue
		var fresh := ls.filter(func(s): return not used.has(s))      # yan yana iki aynı yüz olmasın
		var nm: String = fresh[f.rng.randi() % fresh.size()] if not fresh.is_empty() else ls[f.rng.randi() % ls.size()]
		used.append(nm)
		var v = f._new_view(nm)
		v.set_shadow(false)
		v.set_fade(0.0)
		v.param("bias", 3.0)
		v.param("dim", 0.64)
		v.param("sat", 0.85)
		v.param("min_light", 0.36)
		who.append({"v": v, "u": mid(slots[j]) + f.rng.randf_range(-0.13, 0.13), "d": f.rng.randf_range(0.26, 0.40), "a": f.rng.randf() * 8.0, "s": f.rng.randf_range(5.5, 9.0), "t": -0.5 * j - f.rng.randf() * 0.4, "deg": 90.0 + f.rng.randf_range(-22, 22), "out": 0.0})


func tick(dt: float, left: int) -> void:
	for i in range(who.size() - 1, -1, -1):
		var q: Dictionary = who[i]
		q["t"] += dt
		if i >= left:
			q["out"] += dt * 5.0
		if q["out"] >= 1.0:
			q["v"].queue_free()
			who.remove_at(i)
			continue
		q["a"] += q["s"] * dt
		# karanlıktan cama doğru gelir
		var k := smoothstep(0.0, 1.0, clampf(q["t"] / 1.4, 0.0, 1.0))
		var g := at(q["u"], HALF - lerpf(0.95, q["d"], k), FLOOR)
		q["v"].pose("claw", q["a"], q["deg"], 0.14)
		q["v"].tick(dt)
		q["v"].place(f.iso, Vector2(g.x, g.y), g.z)
		q["v"].set_fade(k * (1.0 - q["out"]))


## İçeriden vuruş: camı çatlatır, vurulan pencereyi verir.
func knock(k: float) -> int:
	var i: int = f.rng.randi() % N
	if whole(i):
		crack[i] = minf(crack[i] + f.rng.randf_range(0.10, 0.20) * (0.6 + k), 1.0)
		panes[i].queue_redraw()
	return i


## Camı indirir; kırılacak cam varsa true.
func smash(i: int) -> bool:
	if not whole(i):
		return false
	mask &= ~(1 << i)
	f.game.state["tram_glass"] = mask
	if i < panes.size():
		panes[i].visible = false
	return true


## Yakındaki patlama: uzaktaki cam çatlar, dibindeki iner. Kırılanların sırasını verir.
func blast(p: Vector2, r: float) -> Array:
	var a := []
	if mask == 0:
		return a
	for i in N:
		if not whole(i):
			continue
		var d := front_of(i).distance_to(p)
		if d < r * 0.75 + 20.0:
			smash(i)
			a.append(i)
		elif d < r * 1.5 + 30.0:
			crack[i] = minf(crack[i] + 0.4, 1.0)
			panes[i].queue_redraw()
	return a


func drop() -> void:
	for q in who:
		if is_instance_valid(q["v"]):
			q["v"].queue_free()
	who.clear()
