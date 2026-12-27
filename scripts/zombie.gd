## Bir zombi: hedefe yürür, engellerden sıyrılır, siperi döver, gedikten geçip savunmacılara saldırır.
extends RefCounted

var kind := "walker"
var spec: Dictionary
var pos := Vector2.ZERO
var z := 0.0
var vel := Vector2.ZERO
var hp := 1.0
var max_hp := 1.0
var dmg := 9.0            # sipere bir vuruş (gece, zorluk ve merhamet çarpanlı)
var dmg_def := 9.0        # adama bir vuruş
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
var soot := 0.0      # yanık payı (0..0.85)
var burn_fx: Node2D
var slow := 0.0
var dead_t := 0.0
var enter_kind := "walk"
var wobble := 0.0
var lane_y := 0.0
var id := 0
var reward := 3
var hit_t := 0.0         # isabet sarsılması (kalan süre)
var idle_ph := 0.0
var sheet := ""          # çizim sayfası (kol kopunca "_noarm" sürümüne geçer)
var maimed := false
var voice_cd := 1.0
var phase := 0           # dev: 0 normal, 1 öfke (çevresini kışkırtır), 2 kudurma (siperi yıkar)
var frenzy := 0.0        # dev kükremesiyle kışkırmış: hızlı ve sık vurur (kalan süre)
var legless := false     # patlamada bacakları kopmuş, sürünüyor
var side := 0           # siperin hangi yanında: 1 dışarıda, -1 içeride (yalnız gedikten, kapıdan ya da üstünden geçince değişir)
var top := false         # siperin üstünden aşıyor ya da oradan düşüyor: duvarın önünde çizilir
# bölge devleri (front.gd _boss_skill, giants.gd)
var boss := ""           # "boss", "boss_rail", "boss_sea", "boss_stoker", "boss_hook", "boss_horn"
var armor := 0.0         # üstüne takılı plakalar gövde isabetinin bu payını emer (kırılınca 0)
var armor_hp := 0.0
var helm := 0            # kafadan isabeti savuran başlık: kırılmasına kalan isabet
var skill_cd := 0.0
var charge := ""         # "", wind (hazırlanıyor), run (hücum), throw, cast, pull, scream (giants.gd)
var charge_t := 0.0
var charge_hp := 0.0     # hücum sırasında bu kadar hasar alırsa sendeler
var weak := 0.0          # zayıf noktanın kalan dayanımı (kazan, hoparlörler)
var weak_max := 0.0
var open := false        # kazancı: ocak kapağı açık, hasar katlanır
var horns := 0           # anonsçu: sağlam hoparlör sayısı
var gd := {}             # devin kendi düğümleri ve sayaçları
var rises := 0           # çığlıkla kaç kez geri kalktı

# gövde durumu (zed.gd)
var act := ""            # "", stumble, air, land, die, still
var act_t := 0.0
var vz := 0.0            # havadayken düşey hız
var air_n := 1.0         # uçuş süresi
var leap := false        # kendi atladı (yol savaşı): havada kan saçmaz
var air_clip := "blast_b"
var air_deg := 180.0
var lie_t := 1.0
var dusted := false
var yaw_off := 0.0
var surge := 0.0         # adım içi hızlanma payı
var hammer := false      # siperi iki yumrukla döver
var strikes := 0
var dye := []             # giysisinin boyası (Wardrobe): [üst, alt]
var gib := "walker"      # kopan parçaların giysi türü
var cut := Vector4(2, 2, 2, 2)   # sol kol, sağ kol, sol bacak, sağ bacak: bu konumdan sonrası yok
var cut2 := Vector2(2, -1)       # baş, gövdenin altı
var wnd := Vector4(-1, 0, -1, 0)
var wnd_i := 0
var hit_clip := ""
var trail := 0.0
var trail_n := 0
var flail := false       # yanarken çırpınarak koşar
var die_clip := ""
var die_ts: Array = []
var die_deg := 180.0
var shredded := false    # patlamada parçalandı: gövdesi yok
var gone := false
var veh := false         # yağmacı aracı (raiders.gd): hareketi, hasarı, ölümü ayrı işler
var hid := false         # sisin içinde: görünmez, vurulmaz, yürümez (special.gd)


## Yerde mi (sürünüyor, serilmiş, kalkıyor)? Nişan noktası buna göre alçalır.
func low() -> bool:
	return legless or act == "land" or act == "still" or (act == "stumble" and act_t < 1.6)


func alive() -> bool:
	return state != "dead"
