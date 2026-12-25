## Sicil: oyunlardan bağımsız, silinmeyen toplamlar; sonsuz savunma rekorları ve başarımlar (user://sicil.json).
extends RefCounted

const Store = preload("res://scripts/store.gd")
const FILE := "user://sicil.json"
const RUNS := 10

## Başarımlar: key sicildeki sayaç, n hedef, pay o an elde olan oyuna eklenen hurda.
const FEATS := [
	{"id": "safak", "icon": "sun", "name": "İlk şafak", "desc": "Bir geceyi atlat.", "key": "nights", "n": 1, "pay": 20},
	{"id": "gece5", "icon": "moon", "name": "Nöbetçi", "desc": "5. geceyi atlat.", "key": "best_night", "n": 5, "pay": 60},
	{"id": "gece10", "icon": "moon", "name": "Uykusuz", "desc": "10. geceyi atlat.", "key": "best_night", "n": 10, "pay": 120},
	{"id": "gece20", "icon": "moon", "name": "Hattın sahibi", "desc": "20. geceyi atlat.", "key": "best_night", "n": 20, "pay": 240},
	{"id": "les1", "icon": "skull", "name": "Temizlik", "desc": "250 zombi indir.", "key": "kills", "n": 250, "pay": 40},
	{"id": "les2", "icon": "skull", "name": "Leş tarlası", "desc": "1.500 zombi indir.", "key": "kills", "n": 1500, "pay": 120},
	{"id": "les3", "icon": "skull", "name": "Cadde bizim", "desc": "6.000 zombi indir.", "key": "kills", "n": 6000, "pay": 300},
	{"id": "kafa1", "icon": "target", "name": "Kafa avcısı", "desc": "100 kafadan vuruş yap.", "key": "head", "n": 100, "pay": 50},
	{"id": "kafa2", "icon": "target", "name": "Cerrah", "desc": "1.000 kafadan vuruş yap.", "key": "head", "n": 1000, "pay": 180},
	{"id": "seri", "icon": "speed", "name": "Şaşmaz", "desc": "Kahramanla art arda 30 isabet yap.", "key": "combo", "n": 30, "pay": 80},
	{"id": "toplu", "icon": "gren", "name": "Bir taşla", "desc": "Tek patlamayla 8 zombi indir.", "key": "multi", "n": 8, "pay": 80},
	{"id": "patlama", "icon": "gren", "name": "Barut kokusu", "desc": "Patlamayla 300 zombi indir.", "key": "boom", "n": 300, "pay": 120},
	{"id": "ates", "icon": "fire", "name": "Kundakçı", "desc": "Ateşle 200 zombi indir.", "key": "burn", "n": 200, "pay": 120},
	{"id": "dev1", "icon": "crew", "name": "Dev avcısı", "desc": "Bir dev devir.", "key": "giants", "n": 1, "pay": 80},
	{"id": "dev3", "icon": "crew", "name": "Üçü de yattı", "desc": "Birbirinden farklı üç dev devir.", "key": "giant_kinds", "n": 3, "pay": 200},
	{"id": "dev6", "icon": "crew", "name": "Devler mezarlığı", "desc": "Altı devin altısını da devir.", "key": "giant_kinds", "n": 6, "pay": 500},
	{"id": "zincir", "icon": "crew", "name": "Zincir kıran", "desc": "Çengelcinin zincirini 3 kez kopar.", "key": "chains", "n": 3, "pay": 160},
	{"id": "sus", "icon": "crew", "name": "Anons bitti", "desc": "Anonsçunun dört hoparlörünü de kır.", "key": "muted", "n": 1, "pay": 160},
	{"id": "duvar", "icon": "shield", "name": "Çelik duvar", "desc": "6. geceden sonra bir geceyi kayıpsız, siperi %80 üstünde tutarak atlat.", "key": "flawless", "n": 1, "pay": 120},
	{"id": "omuz", "icon": "cross", "name": "Arkada adam kalmaz", "desc": "Düşen 5 arkadaşını sürükleyip kurtar.", "key": "saved", "n": 5, "pay": 100},
	{"id": "yarali", "icon": "heart", "name": "Kapı açık", "desc": "Yaralı grubunun tamamını sağ salim gara ulaştır.", "key": "guests_all", "n": 1, "pay": 120},
	{"id": "gorev", "icon": "check", "name": "Emir tamam", "desc": "15 gece görevini başar.", "key": "goals", "n": 15, "pay": 120},
	{"id": "sefer", "icon": "box", "name": "Yağmacı", "desc": "10 seferden ganimetle dön.", "key": "trips", "n": 10, "pay": 120},
	{"id": "usta", "icon": "chevron", "name": "Usta nişancı", "desc": "Bir adamı en üst rütbeye çıkar.", "key": "rank", "n": 4, "pay": 120},
	{"id": "kale", "icon": "wrench", "name": "Kale", "desc": "Garı son kademesine kadar onar.", "key": "gar", "n": 3, "pay": 150},
	{"id": "cephane", "icon": "gun", "name": "Cephanelik", "desc": "Ekibin bütün silah türlerini aç.", "key": "guns", "n": 6, "pay": 150},
	{"id": "tren1", "icon": "train", "name": "Kazan yandı", "desc": "Trenin yarısını tamamla.", "key": "train", "n": 12, "pay": 150},
	{"id": "tren2", "icon": "train", "name": "Son tren kalktı", "desc": "Treni Anadolu'ya kaldır.", "key": "wins", "n": 1, "pay": 0},
	{"id": "tren3", "icon": "train", "name": "Kara kış", "desc": "Treni Zor'da kaldır.", "key": "wins_hard", "n": 1, "pay": 0},
	{"id": "son10", "icon": "inf", "name": "Sonsuz: 10", "desc": "Sonsuz savunmada 10 dalga püskürt.", "key": "best_wave", "n": 10, "pay": 100},
	{"id": "son20", "icon": "inf", "name": "Sonsuz: 20", "desc": "Sonsuz savunmada 20 dalga püskürt.", "key": "best_wave", "n": 20, "pay": 200},
	{"id": "son30", "icon": "inf", "name": "Sonsuz: 30", "desc": "Sonsuz savunmada 30 dalga püskürt.", "key": "best_wave", "n": 30, "pay": 400},
]

var game
var fresh: Array = []           # bu açılışta kazanılan, sayfası henüz açılmamış başarımlar
var d := {"v": 1, "nights": 0, "best_night": 0, "kills": 0, "head": 0, "boom": 0, "burn": 0, "hero": 0, "shots": 0, "hits": 0, "lost": 0, "saved": 0,
	"goals": 0, "combo": 0, "multi": 0, "giants": 0, "giant_kinds": 0, "giant_seen": {}, "chains": 0, "muted": 0, "flawless": 0, "guests": 0, "guests_all": 0, "trips": 0,
	"rank": 0, "gar": 0, "guns": 0, "train": 0, "wins": 0, "wins_hard": 0, "best_wave": 0, "best_score": 0, "run_n": 0, "time": 0.0, "runs": [], "done": {}}


func setup(p_game) -> void:
	game = p_game
	var j: Dictionary = Store.read(FILE, "kills")
	if j.is_empty():
		_from_save()
		return
	for k in d:
		if j.has(k):
			d[k] = int(j[k]) if d[k] is int else j[k]


func save() -> void:
	Store.write(FILE, d)


## 0.22'den önce başlamış oyun: kayıttan çıkarılabilen toplamlar sicile işlenir (ödülsüz sayılmaz, ilk denetimde verilir).
func _from_save() -> void:
	var s: Dictionary = game._read_save()
	if s.is_empty():
		return
	d["kills"] = int(s.get("kills", 0))
	d["nights"] = maxi(0, int(s.get("night", 1)) - 1)
	d["best_night"] = d["nights"]
	d["giants"] = d["nights"] / 5
	save()


# ------------------------------------------------------------------ sayaçlar
## Gece (ya da dalga) bitti: sahadaki sayılar toplama eklenir.
func night_over(f, won: bool, n: int, endless: bool) -> void:
	var s: Dictionary = f.stats
	for k in ["kills", "head", "boom", "burn", "hero", "shots", "hits", "saved", "chains", "muted"]:
		d[k] = int(d[k]) + int(s.get(k, 0))
	d["lost"] = int(d["lost"]) + maxi(0, int(s["lost"]))
	d["time"] = float(d["time"]) + f.t
	d["combo"] = maxi(int(d["combo"]), f.best_combo)
	d["multi"] = maxi(int(d["multi"]), int(s.get("multi", 0)))
	for b in s.get("giants", []):
		d["giants"] = int(d["giants"]) + 1
		d["giant_seen"][b] = int(d["giant_seen"].get(b, 0)) + 1
	d["giant_kinds"] = (d["giant_seen"] as Dictionary).size()
	if f.special.kind == "yarali":
		d["guests"] = int(d["guests"]) + int(f.special.won)
		if f.special.won > 0 and f.special.won == f.special.GUESTS.size():
			d["guests_all"] = int(d["guests_all"]) + 1
	if won:
		if f.goal_done:
			d["goals"] = int(d["goals"]) + 1
		if not endless:
			d["nights"] = int(d["nights"]) + 1
			d["best_night"] = maxi(int(d["best_night"]), n)
			if n >= 6 and int(s["lost"]) <= 0 and int(s.get("saved", 0)) == 0 and int(s["wall"]) >= 80:
				d["flawless"] = int(d["flawless"]) + 1


func trip() -> void:
	d["trips"] = int(d["trips"]) + 1


func departed(hard: bool) -> void:
	d["wins"] = int(d["wins"]) + 1
	if hard:
		d["wins_hard"] = int(d["wins_hard"]) + 1


## Sonsuz savunma bitti: tabloya girer; sırasını döndürür (0 birinci, -1 giremedi).
func add_run(r: Dictionary) -> int:
	d["run_n"] = int(d["run_n"]) + 1
	d["best_wave"] = maxi(int(d["best_wave"]), int(r["w"]))
	d["best_score"] = maxi(int(d["best_score"]), int(r["s"]))
	var runs: Array = d["runs"]
	var i := 0
	while i < runs.size() and int(runs[i]["s"]) >= int(r["s"]):
		i += 1
	if i >= RUNS:
		return -1
	runs.insert(i, r)
	runs.resize(mini(runs.size(), RUNS))
	return i


## Kampanyada yeterince ilerleyince açılır.
func endless_open() -> bool:
	return int(d["best_night"]) >= game.endless.OPEN_NIGHT or int(d["wins"]) > 0


# ------------------------------------------------------------------ başarımlar
func value(f: Dictionary) -> int:
	return int(d.get(f["key"], 0))


func done(id: String) -> bool:
	return (d["done"] as Dictionary).has(id)


func done_n() -> int:
	return (d["done"] as Dictionary).size()


## Yeni kazanılanları işler, hurdasını elde olan oyuna ekler ve listesini döndürür. Kayıttan hemen önce çağrılır.
func check() -> Array:
	var st: Dictionary = game.state
	if not st.is_empty() and st.has("lv"):
		for c in st.get("crew", []):
			d["rank"] = maxi(int(d["rank"]), game.data.rank_of(int(c.get("xp", 0))))
		if not st.get("endless", false):
			d["gar"] = maxi(int(d["gar"]), game.lv("gar"))
			d["train"] = maxi(int(d["train"]), int(st.get("train", {}).get("step", 0)))
			var g := 0
			for w in game.data.WEAPONS:
				if w != "rifle" and game.lv("w_" + w) > 0:
					g += 1
			d["guns"] = maxi(int(d["guns"]), g)
	var out: Array = []
	for f in FEATS:
		if not done(f["id"]) and value(f) >= int(f["n"]):
			d["done"][f["id"]] = Time.get_date_string_from_system()
			out.append(f)
			fresh.append(f["id"])
			if st.has("scrap"):
				st["scrap"] = int(st["scrap"]) + int(f["pay"])
	if not out.is_empty():
		game.hud.boards.popup(out)
	return out
