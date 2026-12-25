## Sonsuz savunma: tren kalktıktan sonra garda kalanların nöbeti. Gündüz yok; dalga dalga sürer, kahraman düşünce biter.
## Her dalgadan sonra sandıktan üç kart çıkar, biri bedava; ötekiler, yenileme ve siper onarımı hurdayla. Kaydı ayrıdır,
## asıl oyunun kaydına dokunmaz. Durum asıl oyununkiyle aynı biçimde tutulur ("night" = dalga), böylece bütün cephe
## kodu aynen çalışır.
extends RefCounted

const Store = preload("res://scripts/store.gd")
const FILE := "user://sonsuz.json"
const OPEN_NIGHT := 3
const SCORE_K := [0.7, 1.0, 1.5]      # zorluğun puan çarpanı

## Yolculuğa çıkanların bıraktığı takım: orta karar bir başlangıç.
const KIT := {"silah_hasar": 1, "silah_hiz": 1, "sarjor": 1, "siper": 1, "kapasite": 2, "el_bombasi": 1, "w_shotgun": 1, "mg": 1}
const KIT_GUNS := ["rifle", "shotgun", "rifle"]
## Bu modda anlamı olmayan yükseltmeler (tren yok)
const SKIP := ["hurdaci"]
## Yükseltme olmayan kartlar
const EXTRA := {
	"onar": {"name": "Usta eller", "g": "Savunma", "desc": "Siper ve teller baştan onarılır.", "icon": "wrench"},
	"cephanelik": {"name": "Bomba sandığı", "g": "Beceri", "desc": "Sıradaki dalga için dört el bombası.", "icon": "gren"},
	"talim": {"name": "Gece talimi", "g": "Koğuş", "desc": "Bütün ekip tecrübe kazanır, rütbesi yükselir.", "icon": "chevron"},
	"ilac": {"name": "İlaç çantası", "g": "Revir", "desc": "Yatan bütün yaralılar hemen ayağa kalkar.", "icon": "cross"},
	"adam": {"name": "Takviye", "g": "Koğuş", "desc": "Boş mevziye silahıyla yeni bir adam gelir.", "icon": "crew"},
	"hurda": {"name": "Hurda yığını", "g": "Depo", "desc": "İkinci kart ve onarım için birikim.", "icon": "scrap"},
}
## Kart metinleri asıl oyundakinden farklı olanlar
const TEXT := {
	"kapasite": "Siperde yeni bir mevzi açılır, silahıyla bir adam gelir.",
	"tedavi": "Düşen adamın kurtulma şansı artar.",
	"mayin": "Her dalgada meydana 2 mayın daha gömülür.",
	"varil": "Vurulunca patlayan yakıt varilleri: her dalgada 2.",
	"el_bombasi": "Her dalgada bir el bombası daha.",
	"molotof": "Her dalgada bir molotof daha: alev halısı.",
	"can": "Kahramanın canı artar.",
	"malzeme": "Leşlerden çıkan hurda artar.",
	"gar": "Teras, burç ve duvarlar onarılır; haritada görünür.",
}

var game
var rng := RandomNumberGenerator.new()
var lines: Array = []          # son dalgadan kart ekranına satırlar


func setup(p_game) -> void:
	game = p_game
	rng.randomize()


func on() -> bool:
	return bool(game.state.get("endless", false))


func saved() -> Dictionary:
	return Store.read(FILE, "night")


## Dalganın zorluğu, asıl oyunun hangi gecesine denk: başlangıç takımı 4. geceye yakışır, sekizinci dalgadan sonra
## hızlanır (kartlar üst üste bindikçe savunma da katlanıyor; hat er geç düşmeli).
static func hard(w: int) -> int:
	return w + 3 + int(0.7 * maxi(0, w - 8))


func wave() -> int:
	return int(game.state.get("night", 1))


func plan(w: int, r: RandomNumberGenerator) -> Array:
	return game.data.night_plan(mini(w + 3, 26), r, {"waves": 2 if w < 8 else 3, "k": 0.6, "boss": game.data.bosses_endless(w).size()})


# ------------------------------------------------------------------ başlat, sürdür, bitir
func begin(diff: int) -> void:
	game.state = game._default_state()
	var s: Dictionary = game.state
	s["endless"] = true
	s["scrap"] = 40
	s["lv"] = KIT.duplicate()
	s["score"] = 0
	s["time"] = 0.0
	s["phase"] = "fight"
	s["sky"] = rng.randi() % 16
	for w in KIT_GUNS:
		var c: Dictionary = game._new_member(rng.randi() % 24)
		c["weapon"] = w
		c["xp"] = 45
		s["crew"].append(c)
	game.set_difficulty(diff, false)
	game.save()
	game._begin_night()


func resume() -> void:
	var j := saved()
	if j.is_empty():
		begin(1)
		return
	game.state = game._default_state()
	game.state.merge(j, true)
	game.set_difficulty(game.difficulty(), false)
	lines = []
	if String(j.get("phase", "")) == "cards":
		game.enter_cards()
	else:
		game._begin_night()


func score_k() -> float:
	return SCORE_K[game.difficulty()]


## Gecenin sonu (_on_night_end): kazanıldıysa kart ekranı, kaybedildiyse sicil.
func wave_end(won: bool) -> void:
	var s: Dictionary = game.state
	var st: Dictionary = game.front.stats
	var w := wave()
	s["kills"] = int(s["kills"]) + int(st["kills"])
	s["heads"] = int(s.get("heads", 0)) + int(st["head"])
	s["time"] = float(s["time"]) + game.front.t
	s["last"] = int(round((int(st["points"]) + (100 * w if won else 0)) * score_k()))
	s["score"] = int(s["score"]) + int(s["last"])
	if not won:
		finish()
		return
	s["scrap"] = int(s["scrap"]) + int(st["scrap"])
	lines = []
	var fresh: Array = game._crew_after(lines)
	for ln in game.front.special.result:
		lines.push_front(ln)
	game._heal_morning(lines, fresh)
	lines = lines.map(func(x): return String(x).replace(" gün ", " dalga "))
	for i in s["bar_hp"].size():
		s["bar_hp"][i] = minf(1.0, float(s["bar_hp"][i]) + 0.25)
	if w % 3 == 0 and game.crew().size() < game.capacity():
		lines.append("%s sipere katıldı." % _recruit()["name"])
	s["night"] = w + 1
	s["phase"] = "cards"
	s["picked"] = 0
	s["rolls"] = 0
	s["free"] = 2 if w % 5 == 0 else 1      # devden sonra iki kart
	deal()
	game.save()
	game.mode = "cards"
	game.hud.boards.cards()


## Kahraman düştü ya da oyuncu nöbeti bıraktı: rekor tablosuna yazılır, kayıt silinir.
func finish() -> void:
	var s: Dictionary = game.state
	var run := {"w": wave() - 1, "s": int(s["score"]), "k": int(s["kills"]), "h": int(s.get("heads", 0)), "d": game.difficulty(), "t": int(s["time"]), "at": Time.get_date_string_from_system()}
	var best := int(game.career.d["best_score"])
	var rank: int = game.career.add_run(run)
	Store.erase(FILE)
	game.career.check()
	game.career.save()
	game.mode = "over"
	game.hud.boards.run_over(run, rank, best)


# ------------------------------------------------------------------ kartlar
## Kart havuzu: [ad, ağırlık, bölüm]. Pahalı olan ilerleyen dalgalarda çıkar, ucuzu giderek azalır.
func _pool() -> Array:
	var D = game.data
	var w := wave()
	var out: Array = []
	var budget := 130.0 + 38.0 * w
	var carried := {}
	for c in game.crew():
		carried[c.get("weapon", "rifle")] = true
	for uid in D.UPGRADES:
		var u: Dictionary = D.UPGRADES[uid]
		var l: int = game.lv(uid)
		if SKIP.has(uid) or l >= int(u["max"]) or (u.has("need") and game.lv(u["need"]) <= 0):
			continue
		if uid.begins_with("wl_") and not carried.has(u["w"]):
			continue
		var p := clampf(1.2 - (float(u["cost"][l]) - budget) / 330.0, 0.0, 1.2)
		if float(u["cost"][l]) < budget * 0.35:
			p *= 0.55
		if String(u["b"]) == "silahhane":      # on dört silahhane kartı ötekileri boğmasın
			p *= 0.55
		if uid == "kapasite" or uid == "siper":      # hattın omurgası: sandıkta daha sık
			p *= 2.2
		elif uid == "bombaatar" or uid == "mg" or uid == "havan":
			p *= 1.5
		if p > 0.03:
			out.append([uid, p, u["g"]])
	var miss: float = 1.0 - game.bar_frac()
	if miss > 0.2:
		out.append(["onar", 0.4 + 2.2 * miss, "Savunma"])
	if game.crew().size() < game.capacity():
		out.append(["adam", 2.6, "Koğuş"])
	if game.crew().any(func(c): return int(c.get("injured", 0)) > 0):
		out.append(["ilac", 0.9, "Revir"])
	if game.crew().size() >= 2:
		out.append(["talim", 0.45, "Koğuş"])
	out.append(["cephanelik", 0.4, "Beceri"])
	out.append(["hurda", 0.25 if out.size() > 6 else 1.0, "Depo"])
	return out


## Sandıktan üç kart: aynı bölümden iki kart gelmez (başka kalmadıysa gelir).
func deal() -> void:
	var pool := _pool()
	var got: Array = []
	var used := {}
	while got.size() < 3 and not pool.is_empty():
		var c := pool.filter(func(q): return not used.has(q[2]))
		if c.is_empty():
			c = pool
		var tot := 0.0
		for q in c:
			tot += q[1]
		var r := rng.randf() * tot
		var hit: Array = c[-1]
		for q in c:
			r -= q[1]
			if r <= 0.0:
				hit = q
				break
		got.append(hit[0])
		used[hit[2]] = true
		pool = pool.filter(func(q): return q[0] != hit[0])
	game.state["offer"] = got


func offer() -> Array:
	return game.state.get("offer", [])


func free_left() -> int:
	return maxi(0, int(game.state.get("free", 1)) - int(game.state.get("picked", 0)))


## Bedava hak bitince kartın hurda bedeli.
func price() -> int:
	if free_left() > 0:
		return 0
	var more := int(game.state.get("picked", 0)) - int(game.state.get("free", 1))
	return int(round((90 + 22 * wave()) * pow(1.6, more) / 5.0)) * 5


func roll_price() -> int:
	return 20 + 15 * int(game.state.get("rolls", 0))


func reroll() -> void:
	var p := roll_price()
	if int(game.state["scrap"]) < p:
		return
	game.state["scrap"] -= p
	game.state["rolls"] = int(game.state.get("rolls", 0)) + 1
	deal()
	game.save()


## Kartı alır: yükseltme uygulanır, kart sandıktan çıkar.
func take(id: String) -> bool:
	var p := price()
	if not offer().has(id) or int(game.state["scrap"]) < p:
		return false
	game.state["scrap"] -= p
	game.state["picked"] = int(game.state.get("picked", 0)) + 1
	var o := offer()
	o[o.find(id)] = ""
	match id:
		"onar":
			game.state["bar_hp"] = []
			game.state["wire_hp"] = []
		"cephanelik": game.state["bonus_gren"] = int(game.state.get("bonus_gren", 0)) + 4
		"hurda": game.state["scrap"] += _pile()
		"adam": _recruit()
		"ilac":
			for c in game.crew():
				c.erase("injured")
		"talim":
			for c in game.crew():
				c["xp"] = int(c.get("xp", 0)) + _drill()
		_:
			game.state["lv"][id] = game.lv(id) + 1
			if id == "siper":
				game.state["bar_hp"] = []
			elif id == "tel":
				game.state["wire_hp"] = []
			elif id == "kapasite" or (id == "gar" and game.lv("gar") == 1):
				_recruit()
			elif id.begins_with("w_"):
				_arm(game.data.UPGRADES[id]["w"], 2)
	game.save()
	return true


func _pile() -> int:
	return 120 + 12 * wave()


func _drill() -> int:
	return 45 + 6 * wave()


func _recruit() -> Dictionary:
	var c: Dictionary = game._new_member(rng.randi() % 24)
	c["xp"] = mini(240, 20 + 12 * wave())
	# açık silahlardan ekipte en az olanı getirir
	var n := {"rifle": 0.5}
	for w in game.data.WEAPONS:
		if game.weapon_unlocked(w) and w != "flame":
			n[w] = float(n.get(w, 0.0))
	for o in game.crew():
		if n.has(o.get("weapon", "rifle")):
			n[o["weapon"]] += 1.0
	for w in n:
		if n[w] < n[c["weapon"]]:
			c["weapon"] = w
	game.state["crew"].append(c)
	return c


## Yeni silah kartı: tüfekli adamlardan ikisi hemen kuşanır.
func _arm(w: String, k: int) -> void:
	var cr: Array = game.crew().duplicate()
	cr.sort_custom(func(a, b): return (a["weapon"] == "rifle" and b["weapon"] != "rifle") or (a["weapon"] == b["weapon"] and int(a["xp"]) > int(b["xp"])))
	for i in mini(k, cr.size()):
		cr[i]["weapon"] = w


## Kartın yazıları: ad, bölüm, açıklama, etki, nadirlik (0-2).
func face(id: String) -> Dictionary:
	var D = game.data
	if EXTRA.has(id):
		var e: Dictionary = EXTRA[id]
		var fx := ""
		match id:
			"onar": fx = "Siper %%%d → %%100" % int(game.bar_frac() * 100)
			"cephanelik": fx = "+4 el bombası"
			"talim": fx = "Ekip +%d tecrübe" % _drill()
			"ilac": fx = "%d yaralı ayağa kalkar" % game.crew().filter(func(c): return int(c.get("injured", 0)) > 0).size()
			"adam": fx = "Siperde %d → %d kişi" % [game.crew().size(), game.crew().size() + 1]
			"hurda": fx = "+%d hurda" % _pile()
		return {"name": e["name"], "g": e["g"], "desc": e["desc"], "fx": fx, "icon": e["icon"], "tier": 0, "lv": 0, "max": 0}
	var u: Dictionary = D.UPGRADES[id]
	var l: int = game.lv(id)
	var c: int = u["cost"][l]
	var desc: String = TEXT.get(id, u["desc"])
	var eff: String = game.hud._effect(id, l).replace("Gece başına", "Dalga başına")
	if id.begins_with("w_"):
		desc = "%s Ekipten iki kişi hemen kuşanır." % D.WEAPONS[u["w"]]["desc"].get_slice(".", 0).insert(D.WEAPONS[u["w"]]["desc"].get_slice(".", 0).length(), ".")
		eff = "İki adam %s taşır" % String(D.WEAPONS[u["w"]]["name"]).to_lower()
	elif id == "kapasite":
		eff = "Siperde %d → %d kişi" % [game.crew().size(), game.crew().size() + 1]
	return {"name": u["name"], "g": D.GROUP_SHORT.get(u["g"], u["g"]), "desc": desc, "fx": eff, "icon": "", "tier": 0 if c < 160 else (1 if c < 310 else 2), "lv": l, "max": u["max"]}
