## Savunmacı: sabit kahraman ya da mevzideki adam (gerekirse makineli tüfekle).
extends RefCounted

var is_hero := false
var perch := false      # yüksekte sabit nişancı: zombiler ulaşamaz
var window := false     # yeri bir pencere: denizliğe dayanıp dışarı sarkar (Haydarpaşa)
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
var state := "walk"     # walk, ready, aid (yaralıya koşuyor), win (gece bitti), dead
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
var va := 0.0                # ekrandaki nişan için gövdeye eklenen küçük dönüş (yalnız görüntü)
# siper davranışı (crew.gd)
var st := "duck"         # duck, rise, aim, drop, reload, flinch, look, calm, die
var st_t := 0.0          # durumun kalan süresi
var st_n := 0.0
var up := 0.0            # 0 sinmiş, 1 nişanda
var hi := false          # yüksek siper (teras): ayakta
var wall := false        # siper duvarının arkasında: kolları ve tüfeği duvarın üstünde ayrıca çizilir
var vet := 0.0           # kıdem 0..1: sakinlik
var tempo := 1.0
var breath := 0.0
var bank := 0.0          # siperde geçen atış borcu (sn)
var fire_t := 9.0        # son atıştan beri
var shoot_p := 0.0
var melee := false       # dibinde zombi var: sinmez
var fl_cd := 0.0
var rl0 := 1.0
var dead_t := 0.0
var die_clip := "die"
var die_deg := 0.0
# konuşma ve dayanışma (talk.gd, aid.gd)
var said := -99.0        # son konuştuğu an
var bleed := 0.0         # düştü: arkadaşının yetişmesi için kalan süre
var saved_t := 0.0
var saved := false       # düştü ama kurtarıldı
var aided := -99.0
var th_t := -1.0         # elle atış (kahraman): başlayalı geçen süre, -1: yok
var th_a := 0.0
var win := {}            # zafer sahnesindeki hâli


func alive() -> bool:
	return state != "dead"
