## Bir zombi: hedefe yürür, engellerden sıyrılır, siperi döver, gedikten geçip savunmacılara saldırır.
extends RefCounted

var kind := "walker"
var spec: Dictionary
var pos := Vector2.ZERO
var z := 0.0
var vel := Vector2.ZERO
var hp := 1.0
var max_hp := 1.0
var speed := 1.0
var r := 12.0
var state := "enter"      # enter, walk, siege, breach, attack, dead
var t := 0.0
var anim := 0.0
var atk_cd := 0.0
var target_seg := -1
var target_def = null
var face := Vector2(-1, 0)
var view: Sprite2D
var stagger := 0.0
var flash := 0.0
var burn := 0.0
var burn_fx: Node2D
var slow := 0.0
var dead_t := 0.0
var enter_kind := "walk"
var wobble := 0.0
var lane_y := 0.0
var id := 0
var reward := 3
var hit_t := 0.0         # isabet sarsılması (kalan süre)
var die_col := -1        # yığılma animasyonunun ilk sütunu
var die_dir := 0
var idle_ph := 0.0
var sheet := ""          # çizim sayfası (kol kopunca "_noarm" sürümüne geçer)
var maimed := false
var voice_cd := 1.0
var phase := 0           # dev: 0 normal, 1 öfke (çevresini kışkırtır), 2 kudurma (siperi yıkar)
var frenzy := 0.0        # dev kükremesiyle kışkırmış: hızlı ve sık vurur (kalan süre)
var legless := false     # patlamada bacakları kopmuş, sürünüyor
var climb_x0 := 0.0


func alive() -> bool:
	return state != "dead"
