## Ekibin sesi: savaşta kısa bağırışlar (konuşanın başının üstünde) ve telsiz (sol altta, harf harf, sesli). Az ve yerinde
## konuşulur: her sözden sonra uzun bir sessizlik olur, yalnız gerçekten önemli olan (dev, düşen adam, kapıya koşan biri)
## araya girer. Herkesin bir huyu vardır.
## Satır başındaki harf sözün kime yakıştığını söyler: s sert, k kaygılı, m şakacı, b sakin; harfsiz satırı herkes söyler.
extends Control

const Radio = preload("res://scripts/radio.gd")
const Lang = preload("res://scripts/lang.gd")

const PAPER := Color(0.93, 0.89, 0.81)
const AMBER := Color(0.94, 0.70, 0.32)
const URGENT := Color(1.0, 0.62, 0.46)
const GLAD := Color(0.80, 0.93, 0.62)
const GOOD := ["zafer", "yasiyor", "devoldu", "helal"]
const MOODS := ["s", "k", "m", "b"]

## anahtar: [önem 0..3, aynı türün en kısa arası (sn), söylenme olasılığı, sözler]
const L := {
	# --- dövüş
	"sarjor": [1, 7.0, 0.55, ["Şarjör!", "Şarjör değiştiriyorum!", "Dolduruyorum, kolla!", "s:Boşaldı! Yenisi giriyor!", "k:Bitti, bitti! Dolduruyorum!", "m:Bir dakika, bunlar çok yiyor!", "b:Dolduruyorum. Acele yok."]],
	"fisek": [1, 7.0, 0.55, ["Fişek sürüyorum!", "Pompalı boş, kolla!", "Fişek!"]],
	"serit": [1, 7.0, 0.7, ["Kutuyu değiştiriyorum!", "Makineli sustu, kolla!", "Şerit bitti, yenisi geliyor!"]],
	"tup": [1, 7.0, 0.7, ["Tüpü değiştiriyorum!", "Yakıt bitti, kolla!"]],
	"bombaci": [1, 7.0, 0.6, ["Bomba dolduruyorum!", "Tambur boş, kolla!"]],
	"kolla": [1, 9.0, 0.5, ["Kolluyorum!", "Bende, sen doldur!", "Rahat ol, buradayım!", "b:Bakıyorum. Doldur."]],
	"ust": [2, 14.0, 0.8, ["Dükkânların önünden geliyorlar!", "Sola yükleniyorlar, dükkân tarafı!", "Dükkân tarafı kalabalık!"]],
	"alt": [2, 14.0, 0.8, ["Sağdan geliyorlar, rıhtım tarafı!", "Rıhtımdan kopup geliyorlar!", "Sağ kanat, sağ kanat!"]],
	"orta": [2, 14.0, 0.8, ["Raydan geliyorlar, tam karşıdan!", "Ortadan yükleniyorlar!", "Cadde doldu! Ortaya ateş!"]],
	"suru": [3, 10.0, 1.0, ["Sürü geliyor! Yerlerinize!", "Hepsi birden geliyor!", "k:Bu kadarını hiç görmedim!", "s:Gelsinler! Ateş serbest!"]],
	"yagmaci": [3, 30.0, 1.0, ["Yağmacılar! Motosikletliler geliyor!", "Bunlar ölü değil, ateş ediyorlar!", "k:İnsan bunlar! Bize ateş ediyorlar!"]],
	"dresin": [3, 30.0, 1.0, ["Raydan bir şey geliyor! Zırhlı!", "Dresinle geliyorlar, kafanızı eğin!"]],
	"runner": [2, 40.0, 0.9, ["Koşanlar var!", "Koşuyorlar! Hızlı olanlara dikkat!"]],
	"crawler": [2, 40.0, 0.8, ["Yerde sürünen var, alçağa ateş!", "Aşağıya bakın, sürünüyorlar!"]],
	"soldier": [2, 40.0, 0.9, ["Zırhlı var! Kafasına sık!", "Yelekli geliyor, gövdeye boşuna atma!"]],
	"bloater": [2, 40.0, 0.9, ["Şişko geliyor! Yaklaşmadan patlat!", "Şişkoyu sipere sokma!", "m:Şu şişkoyu uzakta indir, yeni yıkandım!"]],
	"brute": [2, 40.0, 0.9, ["İri bir tane geliyor!", "Kocaman bir şey geliyor, ağır atın!", "s:İriyi bana bırakın!"]],
	"climber": [2, 40.0, 0.9, ["Tırmanıcı var, siperi aşar!", "Şu zıplayanı indirin, duvarı aşacak!"]],
	"charred": [2, 40.0, 0.9, ["Yanıklar geliyor, ateş işlemez!", "Kömürleşmiş olanlara kurşun!"]],
	"boss": [3, 20.0, 1.0, ["Dev geliyor! Toplanın!", "Yer sallanıyor... Dev bu!", "k:Allah'ım, şuna bak!", "s:Dev! Bütün namlular ona!"]],
	"boss_stoker": [3, 20.0, 1.0, ["Sırtında kazan taşıyor bu! Yanıyor!", "Kazancı geliyor! Kapağı açılınca vurun!", "m:Kaloriferci geldi, geç kaldı ama geldi."]],
	"boss_hook": [3, 20.0, 1.0, ["Elinde vinç kancası var, siperi çekecek!", "Çengelci! Zincirine dikkat!", "s:Kancayı atarsa hepiniz ona!"]],
	"boss_horn": [3, 20.0, 1.0, ["Sırtındaki hoparlörlere ateş!", "Anonsçu bu! Bağırtmayın onu!", "k:O ses... Garın eski anonsu bu."]],
	"koz": [2, 12.0, 0.9, ["Köz atıyor! Üstünüzü silkin!", "Kapak açık! Ocağa sıkın!", "Yanıyoruz, söndürün şunu!"]],
	"kanca": [3, 12.0, 1.0, ["Sipere kanca taktı! Yüklenin!", "Söküyor! Zinciri koparın!", "s:Bütün ateş çengelciye!"]],
	"koptu": [2, 8.0, 1.0, ["Zincir koptu!", "Bıraktı! Siper yerinde!"]],
	"ciglik": [3, 14.0, 1.0, ["Kalkıyorlar! Ölüler kalkıyor!", "Kulaklarınızı kapatın!", "k:Yerdekiler kıpırdadı! Yemin ederim kıpırdadı!"]],
	"boss_ek": [2, 20.0, 1.0, ["Ağır silahlar deve!", "Kafasına nişan alın!", "b:Sakin. Hepimiz aynı yere."]],
	"sarsinti": [2, 14.0, 0.7, ["Tutunun!", "Eğilin!"]],
	"egil": [2, 13.0, 0.6, ["Eğilin!", "Başını eğ!", "Yat, yat!", "k:Kulaklarım!", "m:Bir dahakine haber ver!"]],
	"bomba": [1, 12.0, 0.6, ["Bomba gidiyor!", "El bombası! Eğilin!"]],
	"molotof": [1, 12.0, 0.6, ["Yak şunları!", "Molotof gidiyor!", "m:Isınmak isteyen var mı?"]],
	"yari": [2, 60.0, 1.0, ["Siper yıpranıyor!", "Duvar yarıya indi, dibini temizleyin!"]],
	"cokuyor": [3, 60.0, 1.0, ["Siper gidiyor! Dayanın!", "Duvar çöküyor!", "k:Tutmuyor, siper tutmuyor!"]],
	"iceri": [3, 16.0, 1.0, ["İçeri girdiler!", "Gediği kapatın!", "Avludalar! Arkana bak!"]],
	"helal": [1, 16.0, 0.8, ["Helal olsun şef!", "Eline sağlık!", "Vur, durma!", "m:Şef bugün ters tarafından kalkmış!", "b:Güzel atış."]],
	"kafa": [0, 16.0, 0.12, ["Tam kafadan!", "İndi.", "m:Kafasız kaldı garibim."]],
	"indirdim": [1, 14.0, 0.7, ["İndirdim onu!", "Yıkıldı!", "s:Bir eksik!", "b:Bitti o."]],
	"devoldu": [3, 10.0, 1.0, ["Yıkıldı! Dev yıkıldı!", "Devirdik onu!", "k:Öldü mü? Gerçekten öldü mü?"]],
	# --- yara, düşen, kurtarma
	"vuruldum": [2, 7.0, 0.7, ["Yaralandım!", "Kolumu tuttu!", "k:Isırdı! Isırdı beni!", "s:Bir şey yok, devam!"]],
	"agir": [2, 12.0, 1.0, ["Dayanamıyorum, biri baksın!", "Kan duruyor gibi değil...", "Yardım edin!"]],
	"dustu": [3, 4.0, 1.0, ["{a} vuruldu! {a} düştü!", "{a} yerde!", "k:{a}! Hayır, {a}!"]],
	"geliyorum": [3, 3.0, 1.0, ["Dayan {a}, geliyorum!", "{a}, kımıldama, geldim!", "Bana örtü ateşi! {a} için gidiyorum!"]],
	"pansuman": [2, 3.0, 1.0, ["Bastır şuraya, sıkı bastır.", "Gözünü kapama, bana bak.", "Az kaldı, sıkıyorum.", "m:Bundan ölünmez, daha tren var."]],
	"yasiyor": [3, 3.0, 1.0, ["Yaşıyor! {a} yaşıyor!", "Kanı durdu. {a} yaşayacak!"]],
	"sagol": [2, 3.0, 1.0, ["Sağ ol... Ayaktayım.", "Tamam, iyiyim. Dönün siperlere.", "s:Yeter bu kadar. Silahımı ver.", "b:Eksik olma."]],
	"yetisemedim": [3, 3.0, 1.0, ["Yetişemedim...", "{a}... Kaldıramadık."]],
	# --- sakin anlar
	"bos": [0, 24.0, 0.9, ["Sessizlik. Hiç sevmem.", "Gözünüz caddede olsun.", "b:Nefesinizi toplayın. Daha bitmedi.", "k:Bir ses duydum. Siz duydunuz mu?", "m:Biri çay demlesin bari.", "s:Cephaneyi sayın.", "Kaç tane kaldı bende... Yeter."]],
	"rain": [0, 60.0, 0.9, ["Bu yağmur dinmez bu gece.", "Mermiyi kuru tutun!", "m:Yağmurluğumu da getirseydim."]],
	"storm": [0, 60.0, 0.9, ["Şimşek çakınca iyi bakın, hepsi görünüyor!", "k:Gök yarılıyor sanki..."]],
	"fog": [0, 60.0, 0.9, ["Göz gözü görmüyor.", "Sisin içine bakmayın, kulak verin.", "k:Bir şey kıpırdadı orada."]],
	"snow": [0, 60.0, 0.9, ["Parmaklarım dondu, tetiği hissetmiyorum.", "m:Kardan adam yapacak hâlim yok."]],
	"blackout": [0, 60.0, 0.9, ["Lambalar gitti! Feneri açın!", "k:Yine mi elektrik..."]],
	# --- sabah
	"zafer": [3, 0.8, 1.0, ["Bitti! Bitti!", "Sabahı gördük!", "Duvar tuttu!", "s:Hepsi bu kadar mıydı?", "m:Kahvaltı benden!", "k:Yaşıyoruz... Yaşıyoruz!", "b:Güzel iş çıkardınız."]],
	"buruk": [3, 0.8, 1.0, ["Kazandık... ama eksiğiz.", "{a} da görseydi bu sabahı.", "Silahını trene koyalım {a} için."]],
}

## Yol savaşında (tren giderken) garın sözlerinin yerine geçenler: sokak, dükkân, siper yoktur.
const ROAD := {
	"ust": ["Tarla tarafından geliyorlar!", "Tarla tarafı kalabalık!"],
	"orta": ["Raydan geliyorlar, tam arkamızdan!", "Traverslerin üstünden koşuyorlar!", "Arkamız doldu! Raya ateş!"],
	"alt": ["Toprak yoldan geliyorlar!", "Yol tarafı kalabalık!"],
	"suru": ["Arkamızda sürü var! Yerlerinize!", "Hepsi birden koşuyor!", "s:Gelsinler! Ateş serbest!"],
	"climber": ["Tırmanıcı var, vagona atlar!", "Şu zıplayanı indirin, vagona çıkacak!"],
	"iceri": ["Vagona çıktılar!", "Kasadalar! Arkana bak!", "Atın şunları aşağı!"],
	"sagol": ["Sağ ol... Ayaktayım.", "Tamam, iyiyim. Dönün yerinize.", "s:Yeter bu kadar. Silahımı ver.", "b:Eksik olma."],
	"bos": ["Sessizlik. Hiç sevmem.", "Gözünüz rayda olsun.", "b:Nefesinizi toplayın. Daha yol var.", "k:Bir ses duydum. Siz duydunuz mu?", "m:Cam kenarı benim, baştan söyleyeyim.", "s:Cephaneyi sayın."],
	"zafer": ["Atlattık! Geride kaldılar!", "Vagon dayandı!", "s:Hepsi bu kadar mıydı?", "m:Bilet soran olmadı, iyi yine!", "k:Yaşıyoruz... Yaşıyoruz!", "b:Güzel iş çıkardınız."],
	"buruk": ["Kurtulduk... ama eksiğiz.", "{a} da görseydi varacağımız yeri."],
}

const ROAD_CHAT := [
	["Nereye varır bu hat?", "Önce varsın da..."],
	["Lokomotif zorlanıyor.", "Yokuş bu. Düze çıkınca açılır."],
	["Haydarpaşa'nın ışığı görünüyor mu hâlâ?", "Göremezsin artık."],
	["Uyusam uyandırır mısın?", "Sen uyu. Ben sayarım."],
	["Kaç şarjörün kaldı?", "Sana verecek kadar yok."],
	["Korkuyor musun?", "Her gece. Sen de kork."],
]

## Sakin anda iki kişilik konuşmalar
const CHAT := [
	["Tren kalkınca ilk ne yapacaksın?", "Uyuyacağım. Üç gün."], ["Kaçıncı gece bu?", "Saymayı bıraktım."],
	["Bu gar kaç savaş görmüştür?", "Böylesini görmemiştir."], ["Abim Eskişehir'de. Bekliyordur.", "Varınca bulursun."],
	["Kahvenin tadını unuttum.", "Nohuttan yapılanı bile özledim."], ["Dün gece rüyamda deniz gördüm.", "Deniz arkanda. Önüne bak."],
	["Lokomotif çalışır mı dersin?", "Çalışacak. Başka yolu yok."], ["Korkuyor musun?", "Her gece. Sen de kork."],
	["Şu tramvayla işe giderdim.", "Hatta 47 numara."], ["Annem bu garda karşılamıştı beni.", "Bu sefer biz uğurlayacağız."],
	["Kaç şarjörün kaldı?", "Sana verecek kadar yok."], ["Sabah çorba var mı?", "Suyu var."],
]

## Sözden sonraki sessizlik (sn, öneme göre) ve sıradan sözlerin seyrelmesi: [aranın katı, olasılığın katı]
const HUSH := [34.0, 26.0, 13.0, 4.0]
const THIN := [[3.0, 0.45], [4.0, 0.3], [1.6, 0.7], [1.2, 1.0]]

const RELOAD := {"shotgun": "fisek", "lmg": "serit", "flame": "tup", "glauncher": "bombaci"}

var f                               # front.gd
var hud
var rng := RandomNumberGenerator.new()
var on := true
var barks: Array = []               # {d, name, txt, t, life, pri, pos}
var queue: Array = []               # {t, call}: sıradaki sözler (karşılıklı konuşma)
var last := {}                      # tür -> son söylendiği an
var used: Array = []                # son söylenen sözler
var quiet := 0.0
var clock := 0.0
var scan := 0.0
var seen := {}
var crowd := ""
var wall := 1.0
var box: PanelContainer             # telsiz
var r_from: Label
var r_txt: Label
var r_wave: Control
var r_lines: Array = []
var r_id := ""
var r_i := 0
var r_t := 0.0
var r_len := 0.0
var r_hold := 0.0
var r_wait := 0                    # bildirim yüzünden kaç saniye bekledi
var r_said := {}
var news_t := INF                 # bu gece uzak şehirden haber gelecekse zamanı
var outside := false               # üste, gündüz (gece sahnesi çalışmıyor)
var pill: StyleBoxFlat


func setup(p_front, p_hud) -> void:
	f = p_front
	hud = p_hud
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	rng.randomize()
	pill = hud._sb(Color(0.05, 0.045, 0.04, 0.72), Color(0, 0, 0, 0), 5, 0, 9)
	_build_radio()


# ------------------------------------------------------------------ gece akışı
func begin() -> void:
	on = bool(hud.game.prefs.d.get("talk", true))
	stop()
	last.clear()
	seen.clear()
	r_said.clear()
	crowd = ""
	wall = 1.0
	clock = 0.0
	quiet = 5.0
	if not on:
		return
	var g = hud.game
	var id := Radio.endless(f.night_n) if g.endless.on() else _opening(g)
	radio(id, 2.6)
	news_t = rng.randf_range(38.0, 70.0) if id == "" and not g.endless.on() and rng.randf() < 0.55 else INF
	if L.has(f.weather) and rng.randf() < 0.5:
		later(rng.randf_range(16.0, 24.0), func(): shout(f.weather))


## Gecenin açılış konuşması; her şehrin kendi konuşmaları vardır (city.gd "radio").
func _opening(g) -> String:
	if f.ride.on:
		return ""
	var last: bool = g.state.get("final", false)
	var r: Dictionary = g.data.C.get("radio", {})
	if r.is_empty():
		return Radio.opening(f.night_n, last)
	return r["final"] if last else String(r["open"].get(g.day_n(), ""))


## Şehrin kendi konuşma listesi (run, boss, morning); yoksa Haydarpaşa'nınki.
func own(k: String, base: Array) -> Array:
	return hud.game.data.C.get("radio", {}).get(k, base)


func toggle(v: bool) -> void:
	on = v
	if not v:
		stop()


func stop() -> void:
	barks.clear()
	queue.clear()
	r_lines.clear()
	if hud:
		hud.game.sfx.voice("")
	if box:
		box.visible = false
	queue_redraw()


func later(t: float, c: Callable) -> void:
	queue.append({"t": t, "c": c})


## Sahneyle birlikte ilerler (duraklatınca durur).
func tick(dt: float) -> void:
	if not on:
		return
	clock += dt
	quiet -= dt
	for i in range(queue.size() - 1, -1, -1):
		queue[i]["t"] -= dt
		if queue[i]["t"] <= 0.0:
			var c: Callable = queue[i]["c"]
			queue.remove_at(i)
			c.call()
	_radio_tick(dt)
	scan -= dt
	if scan <= 0.0:
		scan = 0.45
		if not f.ending and f.gameover_t < 0.0:
			_look()
	if not barks.is_empty():
		for i in range(barks.size() - 1, -1, -1):
			barks[i]["t"] += dt
			if barks[i]["t"] > barks[i]["life"]:
				barks.remove_at(i)
		queue_redraw()


## Sokağa bakar: yeni tür göründü mü, kalabalık hangi yandan geliyor, siper ne durumda, her yer sakin mi.
func _look() -> void:
	var n := {"ust": 0, "orta": 0, "alt": 0}
	var live := 0
	var inside := false
	for z in f.zombies:
		if not z.alive() or z.state == "enter":
			continue
		live += 1
		if z.state == "breach":
			inside = true
		if z.pos.x > f.view_r + 20.0:
			continue
		if not seen.has(z.kind):
			seen[z.kind] = true
			if L.has(z.kind):
				if z.kind == "boss":
					var bk: String = z.boss if L.has(z.boss) else "boss"
					later(0.4, func(): shout(bk, null, null, true))
					later(3.0, func(): shout("boss_ek"))
					if not r_said.has("boss"):
						r_said["boss"] = true
						radio(z.boss if Radio.CONV.has(z.boss) and hud.game.data.city == "haydarpasa" else Radio.pick(own("boss", Radio.BOSS), rng), 5.0)
				else:
					var k: String = z.kind
					later(rng.randf_range(0.3, 1.0), func(): shout(k))
		n["ust" if z.pos.y < -90.0 else ("alt" if z.pos.y > 90.0 else "orta")] += 1
	var w: float = f.bar.total_frac()
	if f.ride.on:      # vagonun hali: siperin sözleri burada geçmez
		w = 1.0
	if wall >= 0.5 and w < 0.5:
		shout("yari")
	if wall >= 0.22 and w < 0.22:
		shout("cokuyor")
	wall = w
	if inside:
		shout("iceri")
	var best := ""
	for k in n:
		if n[k] >= 5 and n[k] * 2 > live and (best == "" or n[k] > n[best]):
			best = k
	if best != "" and best != crowd and shout(best):
		crowd = best
	if live > 3 or not barks.is_empty() or not r_lines.is_empty() or hud.toast_busy():
		return
	if f.t > news_t:          # sokak durulunca uzak bir şehrin sesi duyulur
		news_t = INF
		news()
	elif live <= 2 and quiet <= -4.0 and f.t > 14.0 and rng.randf() < 0.12:
		if rng.randf() < 0.5 and _chat():
			return
		shout("bos")


## Uzak bir şehirden haber: son duyulanlar kayıtta durur, aynısı kolay kolay tekrarlanmaz.
func news(wait := 0.0) -> void:
	var st: Dictionary = hud.game.state
	var seen: Array = st.get("news", [])
	st["news"] = seen
	radio(Radio.news(seen, rng), wait)


## Gara koşan biri görününce (special.gd): ilk gelende ve nişancıda her zaman, sonrakilerde ara sıra.
func runner(c: Dictionary) -> void:
	var g = hud.game
	if not c.has("id"):
		radio(hud.game.data.C.get("radio", {}).get("perch", "perch"), 0.8)
	elif g.crew().is_empty():
		radio(own("run", Radio.RUN)[0], 0.8)
	elif rng.randf() < 0.4 and r_lines.is_empty():
		radio(Radio.pick(own("run", Radio.RUN), rng), 0.8)


func _chat() -> bool:
	var men := _able(null)
	if men.size() < 2 or clock - float(last.get("chat", -999.0)) < 120.0:
		return false
	var a = men[rng.randi() % men.size()]
	var b = null
	for d in men:
		if d != a and absf(d.z - a.z) < 20.0 and (b == null or d.pos.distance_to(a.pos) < b.pos.distance_to(a.pos)):
			b = d
	if b == null:
		return false
	var cs: Array = ROAD_CHAT if f.ride.on else hud.game.data.C.get("chat", CHAT)
	var c: Array = cs[rng.randi() % cs.size()]
	if used.has(c[0]):
		return false
	last["chat"] = clock
	_remember(c[0])
	_put(a, Lang.t(c[0]), 0)
	quiet = HUSH[0]
	later(1.4 + 0.045 * String(c[0]).length(), func():
		if b.alive() and b.state == "ready":
			_put(b, Lang.t(c[1]), 0))
	return true


# ------------------------------------------------------------------ bağırışlar
## Konuşabilecek adamlar: ayakta, kahraman ve penceredeki nişancı dışında.
func _able(skip) -> Array:
	return f.defenders.filter(func(d): return d != skip and not d.is_hero and not d.perch and d.alive() and d.state != "walk" and d.member.has("name"))


func mood(d) -> String:
	return MOODS[(int(d.member.get("id", 0)) * 7 + String(d.member.get("name", "")).hash()) % 4]


## Uygun birine söyletir (near verilirse ona en yakın olana). Söylenirse true.
func shout(key: String, near = null, skip = null, force := false, ad := "") -> bool:
	var men := _able(skip)
	if men.is_empty():
		return false
	var d = men[rng.randi() % men.size()]
	if near is Vector2:
		for q in men:
			if q.pos.distance_squared_to(near) < d.pos.distance_squared_to(near):
				d = q
	else:
		for i in 3:      # az önce konuşan aynı adam olmasın
			if clock - d.said < 6.0:
				d = men[rng.randi() % men.size()]
	return say(d, key, force, ad)


func say(d, key: String, force := false, ad := "") -> bool:
	if not on or not L.has(key):
		return false
	var e: Array = L[key]
	var pri: int = e[0]
	if not force:
		var near: bool = float(e[1]) <= 4.0      # yaralının başındaki konuşma: olayın kendisi, seyreltilmez
		if clock - float(last.get(key, -999.0)) < float(e[1]) * (1.0 if near else THIN[pri][0]) or rng.randf() > float(e[2]) * (1.0 if near else THIN[pri][1]):
			return false
		if (quiet > 0.0 and pri <= 2 and not near) or barks.size() >= pri + 1:
			return false
		if pri <= 2 and not near and (hud.toast_busy() or not r_lines.is_empty()):      # bildirim ya da telsiz varken sıradan laf edilmez
			return false
		if pri <= 1 and clock - d.said < 5.0:
			return false
	var md := mood(d)
	var pool := []
	var mine: Dictionary = ROAD if f.ride.on else hud.game.data.C.get("shout", {})
	for s: String in mine.get(key, e[3]):
		var txt := s
		if s.length() > 2 and s[1] == ":":
			if s[0] != md:
				continue
			txt = s.substr(2)
		if ad == "" and txt.contains("{a}"):
			continue
		pool.append(txt)
	var fresh := pool.filter(func(q): return not used.has(q))
	if not fresh.is_empty():
		pool = fresh
	if pool.is_empty():
		return false
	var t: String = pool[rng.randi() % pool.size()]
	_remember(t)
	last[key] = clock
	quiet = maxf(quiet, HUSH[pri])
	_put(d, Lang.t(t).replace("{a}", ad), pri, GOOD.has(key))
	return true


func _remember(t: String) -> void:
	used.append(t)
	if used.size() > 26:
		used.pop_front()


## Düşen adamın sözü yarıda kalır.
func hush(d) -> void:
	barks = barks.filter(func(b): return b["d"] != d)
	queue_redraw()


func _put(d, txt: String, pri: int, glad := false) -> void:
	for i in range(barks.size() - 1, -1, -1):
		if barks[i]["d"] == d:
			barks.remove_at(i)
	while barks.size() >= 3:
		barks.pop_front()
	d.said = clock
	barks.append({"d": d, "name": String(d.member.get("name", "")), "txt": txt, "t": 0.0, "life": clampf(1.15 + 0.052 * txt.length(), 1.5, 3.4), "pri": pri, "glad": glad, "pos": Vector2.INF})
	queue_redraw()


func reload(d) -> void:
	if say(d, RELOAD.get(d.ws.get("weapon", ""), "sarjor")):
		var p: Vector2 = d.pos
		later(rng.randf_range(0.7, 1.1), func(): shout("kolla", p, d))


## Başın ekrandaki yeri (konuşma bunun üstünde durur).
func _head(d) -> Vector2:
	var p = d.view.point("head") if is_instance_valid(d.view) else null
	var w: Vector2 = p if p is Vector2 else f.iso.screen(d.pos, d.z + 50.0)
	return f.get_canvas_transform() * w


func _draw() -> void:
	if barks.is_empty():
		return
	var fb: Font = hud.f_body_b
	var fh: Font = hud.f_head_m
	var taken: Array = []
	for b in barks:
		var d = b["d"]
		if not is_instance_valid(d.view):
			continue
		var a := clampf(b["t"] / 0.09, 0.0, 1.0) * clampf((b["life"] - b["t"]) / 0.28, 0.0, 1.0)
		var fs := 18 if b["pri"] >= 2 else 17
		var nm: String = b["name"]
		var nw := fh.get_string_size(nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
		var tw := fb.get_string_size(b["txt"], HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var sz := Vector2(nw + tw + 25.0, 27.0)
		var h := _head(d)
		# baş hareket ettikçe yazı titremesin: ağır ağır izler
		b["pos"] = h if b["pos"] == Vector2.INF else (b["pos"] as Vector2).lerp(h, 0.12)
		var o: Vector2 = b["pos"] + Vector2(-sz.x * 0.32, -sz.y - 15.0)
		o.x = clampf(o.x, 10.0, size.x - sz.x - 10.0)
		o.y = maxf(o.y, 64.0)
		for q: Rect2 in taken:
			if q.intersects(Rect2(o, sz)):
				o.y = q.position.y - sz.y - 4.0 if q.position.y - sz.y - 4.0 > 62.0 else q.end.y + 4.0
		o = o.round()
		taken.append(Rect2(o, sz))
		pill.bg_color.a = 0.74 * a
		draw_style_box(pill, Rect2(o, sz))
		var tip := Vector2(clampf(b["pos"].x, o.x + 12.0, o.x + sz.x - 12.0), o.y + sz.y)
		draw_colored_polygon(PackedVector2Array([tip + Vector2(-5, -0.5), tip + Vector2(5, -0.5), tip + Vector2(0, 6)]), pill.bg_color)
		draw_string(fh, o + Vector2(8, 18), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(AMBER, 0.95 * a))
		draw_string(fb, o + Vector2(16 + nw, 19), b["txt"], HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(GLAD if b["glad"] else (URGENT if b["pri"] >= 3 else PAPER), a))


# ------------------------------------------------------------------ telsiz
func _build_radio() -> void:
	box = hud._plate("card", 12)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	box.offset_left = 262.0
	box.offset_right = 262.0
	box.offset_top = -14.0
	box.offset_bottom = -14.0
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 1)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(v)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	v.add_child(h)
	r_wave = Control.new()
	r_wave.custom_minimum_size = Vector2(26, 14)
	r_wave.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	r_wave.draw.connect(_draw_wave)
	h.add_child(r_wave)
	r_from = hud._label("", 14, AMBER, "headm")
	h.add_child(r_from)
	r_txt = hud._label("", 17, PAPER, "body")
	r_txt.custom_minimum_size = Vector2(290, 44)
	r_txt.autowrap_mode = TextServer.AUTOWRAP_WORD
	r_txt.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	v.add_child(r_txt)
	box.visible = false
	add_child(box)


## Telsiz konuşması (Radio.CONV anahtarı). Yenisi gelince eskisi kesilir; ekranda bildirim varken bekler.
func radio(id: String, wait := 0.0) -> void:
	if not on or not Radio.CONV.has(id):
		return
	if wait <= 0.0 and hud.toast_busy() and r_wait < 12:
		r_wait += 1
		wait = 1.0
	if wait > 0.0:
		later(wait, func(): radio(id))
		return
	r_wait = 0
	r_id = id
	r_i = 0
	r_lines = Radio.CONV[id].duplicate()
	quiet = maxf(quiet, 6.0)
	_radio_next()


func _radio_next() -> void:
	if r_lines.is_empty():
		box.visible = false
		return
	var e: Array = r_lines[0]
	var en: int = 1 if Lang.en() else 0
	var txt: String = e[1 + en]
	r_from.text = (own("gar", Radio.WHO["gar"]) if e[0] == "gar" else Radio.WHO[e[0]])[en]
	r_txt.text = txt
	r_txt.visible_characters = 0
	r_t = 0.0
	hud.game.sfx.play("radio", -19.0, 0.08, 400)
	var vl: float = hud.game.sfx.voice("%s_%d" % [r_id, r_i])      # ses varsa yazı sesin hızında akar
	r_len = vl * 0.94 if vl > 0.0 else txt.length() / 34.0
	r_hold = 0.75 if vl > 0.0 else 1.5 + 0.022 * txt.length()
	r_i += 1
	if not box.visible:
		box.visible = true
		box.modulate.a = 0.0
	box.reset_size()


func _radio_tick(dt: float) -> void:
	if r_lines.is_empty():
		if box.visible:
			box.modulate.a -= dt * 3.0
			if box.modulate.a <= 0.0:
				box.visible = false
		return
	r_t += dt
	box.modulate.a = minf(1.0, box.modulate.a + dt * 5.0)
	# devin can çubuğu çıkınca telsiz onun üstüne kayar
	var up: float = move_toward(box.offset_bottom, -96.0 if hud.boss_box.visible else -14.0, dt * 220.0)
	box.offset_bottom = up
	box.offset_top = up
	r_txt.visible_characters = int(r_t / maxf(0.1, r_len) * r_txt.text.length())
	r_wave.queue_redraw()
	quiet = maxf(quiet, 0.6)      # telsiz konuşurken sıradan laf edilmez
	if r_t > r_len + r_hold:
		r_lines.pop_front()
		if not r_lines.is_empty():
			_radio_next()


func _draw_wave() -> void:
	var talk := r_t < r_len and not r_lines.is_empty()
	for i in 5:
		var h := 2.0 + (rng.randf() * 11.0 if talk else 0.0)
		r_wave.draw_rect(Rect2(i * 5.0, 7.0 - h * 0.5, 3.0, h), Color(AMBER, 0.9))
