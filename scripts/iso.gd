## İzometrik izdüşüm: oyun mantığı düz zeminde (x, y) ve yükseklikte (z) çalışır; ekrana Blender'daki
## harita kamerasıyla birebir aynı formülle yansıtılır (tools/blender/build_map.py).
##   u = (x - y) / √2,  v = (x + y) / √2
##   ekran = (u, v·sin e − z·cos e)
##   derinlik = −(v·cos e + z·sin e)   (küçük = kameraya yakın)
extends RefCounted

const A := 0.70710678
var elev := deg_to_rad(35.0)
var ce := cos(deg_to_rad(35.0))
var se := sin(deg_to_rad(35.0))
var sx0 := -1840.0
var sy0 := -1500.0
var width := 3680.0
var height := 2580.0
var img_scale := 1.0
var dmin := -2400.0
var dmax := 2400.0


func load_info(path: String) -> void:
	if not FileAccess.file_exists(path):
		return
	var d = JSON.parse_string(FileAccess.get_file_as_string(path))
	if d == null:
		return
	elev = deg_to_rad(float(d["elev_deg"]))
	ce = cos(elev)
	se = sin(elev)
	sx0 = d["sx0"]
	sy0 = d["sy0"]
	width = d["width"]
	height = d["height"]
	img_scale = d.get("scale", 1.0)
	dmin = d["dmin"]
	dmax = d["dmax"]


func screen(p: Vector2, z := 0.0) -> Vector2:
	var u := (p.x - p.y) * A
	var v := (p.x + p.y) * A
	return Vector2(u, v * se - z * ce)


## Ekrandaki bir noktanın, verilen yükseklikteki zemin noktası.
func ground(s: Vector2, z := 0.0) -> Vector2:
	var u := s.x
	var v := (s.y + z * ce) / se
	return Vector2((u + v) * A, (v - u) * A)


## Yükseklik haritasıyla birlikte: ekrandaki noktanın gerçekten üstüne basılan zemin noktası.
func pick_ground(s: Vector2, height_fn: Callable) -> Vector2:
	var z := 0.0
	var p := ground(s, z)
	for i in 4:
		var nz: float = height_fn.call(p)
		if is_equal_approx(nz, z):
			break
		z = nz
		p = ground(s, z)
	return p


func depth(p: Vector2, z := 0.0) -> float:
	return -((p.x + p.y) * A * ce + z * se)


## Zemindeki bir çemberin ekrandaki elipsi (yol çizimleri, menzil halkası için).
func ground_circle(c: Vector2, r: float, z: float, n := 64) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n + 1:
		var a := TAU * i / n
		pts.append(screen(c + Vector2(cos(a), sin(a)) * r, z))
	return pts


## Çizim sırası: kameraya yakın olan önde (Godot z_index aralığına sığacak şekilde).
func sort_z(p: Vector2, z := 0.0) -> int:
	return clampi(int(-depth(p, z)), -4000, 4000)
