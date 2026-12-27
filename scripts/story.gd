## Hikâye: Haydarpaşa'dan Kars'a tek bir yolculuk. Açılış, bölüm kapakları, Haydarpaşa'daki son seçim ve yolculuk haritası.
## Oyuncunun yeri kayıtta durur: state["at"] duraktaki sıra (ROUTE), state["leg"] yoldaki ayak, state["fork"] kapıdaki seçim.
extends RefCounted

const Cinema = preload("res://scripts/cinema.gd")
const Journey = preload("res://scripts/journey.gd")
const Lang = preload("res://scripts/lang.gd")

## Yolculuğun durakları: "stand" savunulan şehir, "ride" iki şehir arası yol savaşı.
const ROUTE := [
	{"id": "haydarpasa", "kind": "stand", "name": "SON IŞIK", "place": "Haydarpaşa", "pic": "op5", "fx": "toz"},
	{"id": "yol1", "kind": "ride", "from": "haydarpasa", "to": "eskisehir", "name": "RAYLAR", "place": "Haydarpaşa – Eskişehir", "pic": "yol1", "fx": "yagmur"},
	{"id": "eskisehir", "kind": "stand", "name": "LOKOMOTİF ŞEHRİ", "place": "Eskişehir", "pic": "eskisehir", "fx": "toz"},
	{"id": "yol2", "kind": "ride", "from": "eskisehir", "to": "ankara", "name": "BOZKIR", "place": "Eskişehir – Ankara", "pic": "yol2", "fx": "toz"},
	{"id": "ankara", "kind": "stand", "name": "ENSTİTÜ", "place": "Ankara", "pic": "ankara", "fx": "kar"},
	{"id": "yol3", "kind": "ride", "from": "ankara", "to": "erzurum", "name": "BEYAZ SESSİZLİK", "place": "Ankara – Erzurum", "pic": "yol3", "fx": "kar"},
	{"id": "erzurum", "kind": "stand", "name": "DONMUŞ KALE", "place": "Erzurum", "pic": "erzurum", "fx": "kar"},
	{"id": "yol4", "kind": "ride", "from": "erzurum", "to": "kars", "name": "SON İSTASYON", "place": "Erzurum – Kars", "pic": "yol4", "fx": "kar"},
	{"id": "kars", "kind": "stand", "name": "KURTULUŞ", "place": "Kars", "pic": "kars", "fx": "kar"},
]

const ALL_OPEN := true      # deneme sürümü: bütün hazır duraklar yeni oyunda seçilebilir

var game
var cin: Cinema


func setup(p_game) -> void:
	game = p_game


## Oyuncunun yolculuktaki sırası.
func at() -> int:
	return clampi(int(game.state.get("at", 0)), 0, ROUTE.size() - 1)


func node() -> Dictionary:
	return ROUTE[at()]


func km() -> float:
	var n := node()
	return Journey.km_of(n["id"] if n["kind"] == "stand" else n["from"])


## Bölüm kapağı.
func cover(i: int) -> Dictionary:
	var n: Dictionary = ROUTE[i]
	return {"pic": n["pic"], "fx": n["fx"], "lines": "st_" + String(n["id"]), "head": "%d. BÖLÜM" % (i + 1), "name": n["name"], "place": n["place"]}


func opening() -> Array:
	return [
		{"pic": "op1", "lines": "st_op1", "quake": true, "dark": true, "sfx": ["collapse", -9.0]},
		{"pic": "op2", "lines": "st_op2", "fx": "toz"},
		{"pic": "op3", "lines": "st_op3", "flick": 0.25},
		{"pic": "op4", "lines": "st_op4", "dark": true},
		{"pic": "op5", "lines": "st_op5", "fx": "toz"},
		{"pic": "op5", "fx": "toz", "head": "%d. BÖLÜM" % 1, "name": ROUTE[0]["name"], "place": ROUTE[0]["place"]},
	]


func _begin() -> void:
	game.mode = "story"
	game.back.active = false
	game.front.running = false
	game.sfx.weather("")
	game.sfx.ambience(true, -19.0, "night")
	game.sfx.music_start()
	game.sfx.music_intensity(0.0)


## Yeni oyun: deprem, karantina deposu, su, dünya, lokomotif.
func play_opening(cb: Callable) -> void:
	_begin()
	cin.play(opening(), func():
		game.sfx.music_stop()
		cb.call()
		cin.open_out())


## Haydarpaşa'nın son gecesi kazanıldı: Nazlı sandalla geldi, kapı dışarıdan kapanıyor. Seçim yapılana dek kayıt burada bekler.
func fork() -> void:
	_begin()
	if game.data.city != "haydarpasa":      # öteki şehirlerin sonu: seçim yok, tren kalkar
		cin.play([game.data.C["end"]], func():
			game.sfx.music_stop()
			game.depart()
			cin.open_out())
		return
	cin.play([
		{"pic": "nazli", "lines": "st_nazli", "fx": "toz"},
		{"pic": "kapi", "lines": "st_kapi", "fx": "toz", "pick": [
			{"t": "TRENE BİN", "d": "Anadolu'ya kalkıyoruz. Yolculuk sürüyor.", "icon": "train", "kind": "primary", "cb": _board},
			{"t": "KAPIYI TUT", "d": "Tren sensiz gider. Garda sonsuz savunma.", "icon": "shield", "cb": _hold}]},
	], Callable())


func _board() -> void:
	cin.play([{"pic": "kapi", "lines": "st_bin", "fx": "toz"}], func():
		game.sfx.music_stop()
		game.depart()
		cin.open_out())


func _hold() -> void:
	cin.play([{"pic": "kapi", "lines": "st_tut", "fx": "toz"}], func():
		game.sfx.music_stop()
		game.mode = "win"
		game.hud.show_stay()
		cin.open_out())


## Kapak ve haritada ilerleme: yeni bölüme geçilir. a: haritada çıkılan yer (km), b: varılan.
func chapter(i: int, a: float, b: float, cb: Callable) -> void:
	_begin()
	var list: Array = []
	if a != b:
		list.append({"map": [a, b], "sfx": ["train_whistle", -9.0]})
	list.append(cover(i))
	cin.play(list, func():
		game.sfx.music_stop()
		cb.call())


## Sıradaki savunulacak şehir; oyunda henüz yoksa -1.
func next_stand() -> int:
	for i in range(at() + 1, ROUTE.size()):
		if ROUTE[i]["kind"] == "stand":
			return i if ready(i) else -1
	return -1


## Durağın haritası oyunda var mı?
func ready(i: int) -> bool:
	var c: Dictionary = game.City.CITIES.get(ROUTE[i]["id"], {})
	return not c.is_empty() and FileAccess.file_exists(c["front"] + "s0/front.json")


## Yeni oyunun başlayabileceği duraklar. Deneme sürümünde hazır olan her durak açık; mağaza sürümünde yalnız varılanlar.
func starts() -> Array:
	return range(ROUTE.size()).filter(func(i):
		var open: bool = ready(i) if ROUTE[i]["kind"] == "stand" else ready(i + 1) and game.Ride.ready(ROUTE[i]["id"])
		return open and (i == 0 or ALL_OPEN or int(game.prefs.d.get("reach", 0)) >= i))


## Başlangıç seçeneğinin yazısı: durak ya da iki durak arasındaki yol.
func start_name(i: int) -> String:
	return "YOL SAVAŞI" if ROUTE[i]["kind"] == "ride" else game.data.up(ROUTE[i]["place"])


## İki şehir arası: yolun kapağı, haritada ilerleyen tren, varılan şehrin kapağı. Perde kapalıyken çağrılır.
func travel(i: int, cb: Callable) -> void:
	_begin()
	var a := km()
	cin.play([cover(i - 1), {"map": [a, Journey.km_of(ROUTE[i]["id"])], "sfx": ["train_whistle", -9.0]}, cover(i)], func():
		game.sfx.music_stop()
		cb.call()
		cin.open_out())


## Yola çıkış: yolun kapağı, haritada yarı yola dek ilerleyen tren; sonra yol savaşı açılır. Yarıda kalmış yolda (leg > 0) yalnız kapak.
func hit_road(i: int, leg: int, cb: Callable, hold: Callable) -> void:
	_begin()
	var a := km()
	var list: Array = [cover(i - 1)]
	if leg == 0:
		list.append({"map": [a, lerpf(a, Journey.km_of(ROUTE[i]["id"]), 0.25)], "sfx": ["train_whistle", -9.0]})
	else:
		list[0].erase("lines")
	cin.play(list, func():
		cb.call()
		cin.open_out(0.9, hold))


## Yol savaşı kazanıldı: haritada kalan yol, varılan şehrin kapağı.
func reach(i: int, cb: Callable) -> void:
	_begin()
	var a := km()
	var b := Journey.km_of(ROUTE[i]["id"])
	var c := cover(i)
	c["sfx"] = ["train_brake", -7.0]
	cin.play([{"map": [lerpf(a, b, 0.7), b], "sfx": ["train_whistle", -9.0]}, c], func():
		game.sfx.music_stop()
		cb.call()
		cin.open_out())


## Tren sayfasındaki düğme: haritaya bakıp dönmek.
func peek() -> void:
	game.hud.journey_page(km())
