## İzometrik izdüşüm. Oyun mantığı sahnenin yerel düzleminde çalışır: x gardan denize (ekranda sağa),
## y siper hattı boyunca, z yukarı; birim oyun pikseli (px_per_m piksel = 1 m).
## Yerel nokta önce dünya eksenine döndürülür (rot), sonra Blender kamerasıyla aynı formülle ekrana:
##   u = (X - Y)/√2,  v = (X + Y)/√2,  ekran = (u, v·sin e − z·cos e),  derinlik = −(v·cos e + z·sin e)
extends RefCounted

const A := 0.70710678
var elev := deg_to_rad(35.0)
var ce := cos(deg_to_rad(35.0))
var se := sin(deg_to_rad(35.0))
var rot := 0.0
var cr := 1.0
var sr := 0.0
var sx0 := -800.0
var sy0 := -370.0
var width := 1600.0
var height := 740.0
var ex := Vector2.ZERO      # yerel x ve y ekseninin tuvaldeki karşılığı
var ey := Vector2.ZERO
var kd := Vector2.ZERO      # derinlik katsayıları
var img_scale := 1.5
var dmin := -3000.0
var dmax := 3000.0
var px_per_m := 40.0


func load_dict(d: Dictionary) -> void:
	elev = deg_to_rad(float(d["elev_deg"]))
	ce = cos(elev)
	se = sin(elev)
	rot = deg_to_rad(float(d.get("rot_deg", 0.0)))
	cr = cos(rot)
	sr = sin(rot)
	sx0 = d["sx0"]
	sy0 = d["sy0"]
	width = d["width"]
	height = d["height"]
	img_scale = d.get("scale", 1.0)
	dmin = d["dmin"]
	dmax = d["dmax"]
	px_per_m = d.get("px_per_m", 40.0)
	ex = Vector2((cr - sr) * A, (cr + sr) * A * se)
	ey = Vector2((-sr - cr) * A, (cr - sr) * A * se)
	kd = Vector2((cr + sr) * A * ce, (cr - sr) * A * ce)


func to_world(p: Vector2) -> Vector2:
	return Vector2(p.x * cr - p.y * sr, p.x * sr + p.y * cr)


func to_local(w: Vector2) -> Vector2:
	return Vector2(w.x * cr + w.y * sr, -w.x * sr + w.y * cr)


## Yerel nokta → tuval. Her karede yüzlerce kez çağrılır: dönüşüm yüklenirken iki eksene indirgenir.
func screen(p: Vector2, z := 0.0) -> Vector2:
	return Vector2(p.x * ex.x + p.y * ey.x, p.x * ex.y + p.y * ey.y - z * ce)


## Ekrandaki noktanın verilen yükseklikteki yerel zemin noktası.
func ground(s: Vector2, z := 0.0) -> Vector2:
	var u := s.x
	var v := (s.y + z * ce) / se
	return to_local(Vector2((u + v) * A, (v - u) * A))


func pick_ground(s: Vector2, height_fn: Callable) -> Vector2:
	var z := 0.0
	var p := ground(s, z)
	for i in 5:
		var nz: float = height_fn.call(p)
		if absf(nz - z) < 0.5:
			break
		z = nz
		p = ground(s, z)
	return p


func depth(p: Vector2, z := 0.0) -> float:
	return -(p.x * kd.x + p.y * kd.y + z * se)


func ground_circle(c: Vector2, r: float, z: float, n := 48) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n + 1:
		var a := TAU * i / n
		pts.append(screen(c + Vector2(cos(a), sin(a)) * r, z))
	return pts


func sort_z(p: Vector2, z := 0.0) -> int:
	return clampi(int((p.x * kd.x + p.y * kd.y + z * se) * 0.8), -3900, 3900)


## Yerel yön → sprite sayfası satırı (sayfalar dünya eksenine göre render edildi).
func dir_index(v: Vector2, n := 8) -> int:
	if v.length_squared() < 0.0001:
		return 1 if n == 8 else 2
	var w := to_world(v)
	return posmod(roundi(atan2(w.y, w.x) / (TAU / n)), n)


func map_rect() -> Rect2:
	return Rect2(sx0, sy0, width, height)
