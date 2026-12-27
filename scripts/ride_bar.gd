## Yol savaşında siperin yerini tutan savaş vagonu: tek can, geçilecek hat yok. Arayüzü barricade.gd ile aynıdır; cephe kodu
## (hasar, arayüzdeki çubuk, müzik) ikisini ayırt etmez.
extends RefCounted

var x := 0.0
var wire_x := -1.0e6
var segs: Array = []
var gate := -1
var gate_want := 0.0
var tier := 3
var hp := 1.0
var max_hp := 1.0
var hit_t := 0.0        # son vuruştan beri (duman, kıvılcım)
var snd := Callable()


func begin(m: float, frac: float) -> void:
	max_hp = m
	hp = m * clampf(frac, 0.05, 1.0)
	segs = [{"cy": 0.0, "y0": -60.0, "y1": 60.0, "hp": hp, "max": m, "stage": 0}]


func damage(_i: int, amount: float, _y := 0.0) -> void:
	hp = maxf(0.0, hp - amount)
	hit_t = 0.0


func total_frac() -> float:
	return hp / maxf(1.0, max_hp)


func repair(frac: float) -> void:
	hp = minf(max_hp, hp + max_hp * frac)


func seg_at(_y: float) -> int:
	return 0


func passable(_y: float) -> bool:
	return true


func breached(_i: int) -> bool:
	return false


func gate_open() -> bool:
	return false


func gate_y() -> float:
	return 0.0


func in_gate(_y: float) -> bool:
	return false


func in_gap(y: float) -> float:
	return y


func any_gap() -> bool:
	return false


func nearest_gap(_y: float) -> float:
	return INF


func over_z(_y: float) -> int:
	return 0


func stage_at(_y: float) -> int:
	return 0


func wire_active(_y: float) -> bool:
	return false


func damage_wire(_i: int, _a: float) -> void:
	pass


func set_gate(_o: bool) -> void:
	pass


func set_state(_t: int, _w: int, _h: Array = [], _wh: Array = []) -> void:
	pass


func hp_fracs() -> Array:
	return []


func wire_fracs() -> Array:
	return []


func snd_id() -> String:
	return "celik"


func sweep() -> void:
	pass
