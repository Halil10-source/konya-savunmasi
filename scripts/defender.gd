## Savunmacı: sabit kahraman ya da mevzideki adam (gerekirse makineli tüfekle).
extends RefCounted

var is_hero := false
var perch := false      # binada sabit nişancı: zombiler ulaşamaz
var sheet := "survivor1_rifle"
var pos := Vector2.ZERO
var z := 0.0
var post := Vector2.ZERO
var post_z := 0.0
var post_i := -1
var hp := 100.0
var max_hp := 100.0
var dmg := 14.0
var rate := 1.4
var acc := 0.55
var rng_px := 800.0
var cd := 0.0
var face := Vector2(1, 0)
var view: Sprite2D
var state := "walk"     # walk, ready, dead
var anim := 0.0
var shoot_t := 0.0
var mg := false
var path: Array = []
var target = null
var retarget := 0.0
var flash := 0.0
# ekip üyesi (kayıt sözlüğü), silah değerleri, şarjör ve nişan durumu
var member := {}
var kills := 0
var ws := {}
var ammo := 0
var reload_t := 0.0
var burst_left := 0
var settle := 0.0
var ang := 0.0


func alive() -> bool:
	return state != "dead"
