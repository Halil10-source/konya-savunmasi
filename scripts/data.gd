## Oyun verisi: düşman tipleri, gece dalgaları, yükseltmeler ve fiyatlar.
extends RefCounted

const Lang = preload("res://scripts/lang.gd")
const City = preload("res://scripts/city.gd")

const M := 40.0   # metre başına piksel (sahne json'u ile aynı)

const ZOMBIES := {
	"walker": {"sheets": ["walker", "walker2", "walker3", "walker4", "walker5", "walker6", "walker7", "fireman", "office", "bride", "coat"], "hp": 70.0, "speed": 0.8, "dmg": 9.0, "rate": 1.25, "reward": 3, "r": 0.32, "mass": 1.0},
	"runner": {"sheets": ["runner", "runner2", "runner3", "runner4", "runner5"], "hp": 45.0, "speed": 2.3, "dmg": 6.0, "rate": 0.8, "reward": 4, "r": 0.3, "mass": 0.8},
	"brute": {"sheets": ["brute", "brute2"], "hp": 420.0, "speed": 0.6, "dmg": 34.0, "rate": 1.7, "reward": 16, "r": 0.5, "mass": 3.0},
	# sürünen: bacakları kopmuş, yavaş ama alçakta (iskalaması kolay); asker: yelek ve miğfer gövde atışını
	# büyük ölçüde emer, kafaya nişan iste; şişko: ölünce safra ve et parçasıyla patlar (siperin dibinde öldürme);
	# tırmanıcı: siperi dövmez, üstünden aşar
	"crawler": {"sheets": ["walker", "walker2", "walker3", "walker5", "walker7"], "hp": 38.0, "speed": 0.38, "dmg": 5.0, "rate": 1.4, "reward": 2, "r": 0.3, "mass": 0.7, "low": true},
	"soldier": {"sheets": ["soldier", "soldier2"], "hp": 115.0, "speed": 0.7, "dmg": 12.0, "rate": 1.3, "reward": 8, "r": 0.33, "mass": 1.3, "armor": 0.65},
	"bloater": {"sheets": ["bloater", "bloater2"], "hp": 90.0, "speed": 0.5, "dmg": 7.0, "rate": 1.6, "reward": 7, "r": 0.45, "mass": 2.0, "burst": true},
	"climber": {"sheets": ["climber", "climber2"], "hp": 55.0, "speed": 1.45, "dmg": 8.0, "rate": 0.9, "reward": 6, "r": 0.3, "mass": 0.8, "climb": true},
	# yanık: yangından çıkmış kömür derili; ateş işlemez, hızlı yürür
	"charred": {"sheets": ["charred", "charred2"], "hp": 85.0, "speed": 1.1, "dmg": 10.0, "rate": 1.1, "reward": 6, "r": 0.3, "mass": 0.9, "fireproof": true},
	"boss": {"sheets": ["boss"], "hp": 3000.0, "speed": 0.55, "dmg": 80.0, "rate": 2.0, "reward": 140, "r": 0.85, "mass": 12.0},
}

## Bulunulan şehir (city.gd) ve o şehrin ilk gecesi: gecenin zorluğu, devleri ve özel olayları buna göre seçilir.
static var city := "haydarpasa"
static var night0 := 1
static var C: Dictionary = City.CITIES["haydarpasa"]
## Oyunun okuduğu tablolar: Haydarpaşa'nınkiler aşağıda (…_0), öteki şehirler bunların üstüne kendi farkını yazar.
static var UPGRADES: Dictionary = UPGRADES_0
static var TIERS: Array = TIERS_0
static var GAR: Array = GAR_0
static var TRAIN_PHASES: Array = TRAIN_PHASES_0
static var TRAIN_STEPS: Array = TRAIN_STEPS_0
static var STEPS_PER_PHASE := 4
static var EXPEDITIONS: Dictionary = EXPEDITIONS_0
static var EXPEDITION_ORDER: Array = EXPEDITION_ORDER_0


static func set_city(id: String, first_night := 1) -> void:
	city = id if City.CITIES.has(id) else "haydarpasa"
	night0 = first_night if city != "haydarpasa" else 1
	C = City.CITIES[city]
	UPGRADES = UPGRADES_0
	if C.has("up"):
		UPGRADES = UPGRADES_0.duplicate(true)
		for k in C["up"]:
			(UPGRADES[k] as Dictionary).merge(C["up"][k], true)
	TIERS = C.get("tiers", TIERS_0)
	GAR = C.get("gar", GAR_0)
	TRAIN_PHASES = C.get("train_phases", TRAIN_PHASES_0)
	TRAIN_STEPS = C.get("train_steps", TRAIN_STEPS_0)
	STEPS_PER_PHASE = int(C.get("per_phase", 4))
	EXPEDITIONS = C.get("trips", EXPEDITIONS_0)
	EXPEDITION_ORDER = EXPEDITIONS.keys() if C.has("trips") else EXPEDITION_ORDER_0


## Şehre göre değişen söz: "gara koşuyor" Eskişehir'de "fabrikaya koşuyor" olur (city.gd "say").
static func say(s: String) -> String:
	return C.get("say", {}).get(s, s)


## Bu şehirdeki kaçıncı gece.
static func here(n: int) -> int:
	return maxi(1, n - night0 + 1)


## Gecenin zorluğu Haydarpaşa'nın hangi gecesine denk: yeni şehirde kale sıfırdan başlar, sürü de bir adım geri gelir.
static func hard(n: int, final := false) -> int:
	if not C.has("hard"):
		return n
	var h: Array = C["hard"]
	return int(h[2]) if final else mini(int(h[2]) + here(n) / 6, int(round(float(h[0]) + float(h[1]) * (here(n) - 1))))


# siper kademeleri: ad, segment canı, açıklama
const TIERS_0 := [
	{"id": "hurda", "name": "Hurda siper", "hp": 160.0, "desc": "Lastik, kalas, kapı, sac: eldeki ne varsa."},
	{"id": "tahta", "name": "Tahta perde", "hp": 320.0, "desc": "Kazıklara çakılmış kalaslar, dipte lastik ve torba."},
	{"id": "kum", "name": "Kum torbası", "hp": 560.0, "desc": "Beş sıra kum torbası; kurşunu ve dişi durdurur."},
	{"id": "beton", "name": "Beton bariyer", "hp": 900.0, "desc": "New Jersey bariyerleri, üstünde torbalar."},
	{"id": "celik", "name": "Çelik levha", "hp": 1400.0, "desc": "Perçinli çelik levhalar, önünde kirpi engeli."},
]

const HERO := {"dmg": 24.0, "rate": 5.0, "mag": 30, "reload": 2.2, "hp": 220.0, "range": 26.0, "turn": 420.0}
const SURVIVOR := {"hp": 100.0}
const MG := {"dmg": 16.0, "rate": 8.8, "acc": 0.55, "range": 26.0}
const AGL := {"dmg": 95.0, "rate": 0.55, "radius": 1.9, "range": 24.0}
## Havan: seyrek ama ağır; bomba tepeden iner, uzaktaki kalabalığı seçer, yakına atamaz.
const MORTAR := {"dmg": 250.0, "rate": 0.19, "radius": 2.7, "range": 31.0, "min": 6.5, "fly": 2.1}

## Ekip silahları. dmg: mermi/saçma başına; rate: atış/sn; acc: temel isabet; range: m; mag: şarjör;
## reload: sn; turn: nişancının dönme hızı (°/sn); settle: hedefe döndükten sonra nişanın oturma süresi;
## pellets/spread: pompalı saçması; burst: seri uzunluğu; pierce: delip geçtiği zombi sayısı.
const WEAPONS := {
	"rifle": {"name": "Piyade tüfeği", "short": "TÜFEK", "desc": "Dengeli, her işe yarar. Orta menzilde güvenilir.",
		"dmg": 15.0, "rate": 1.5, "acc": 0.62, "range": 21.0, "mag": 30, "reload": 2.4, "turn": 230.0, "settle": 0.25, "sound": "rifle2"},
	"shotgun": {"name": "Pompalı tüfek", "short": "POMPALI", "desc": "Siperin dibinde yıkıcı: 8 saçma. Uzakta etkisiz, yavaş doldurur.",
		"dmg": 9.0, "rate": 0.95, "acc": 0.85, "range": 11.0, "mag": 7, "reload": 3.6, "turn": 260.0, "settle": 0.12, "pellets": 8, "spread": 9.0, "sound": "shotgun"},
	"smg": {"name": "Makineli tabanca", "short": "M. TABANCA", "desc": "Kısa seriler hâlinde yüksek atış hızı. Kalabalığa karşı iyi, isabet düşük.",
		"dmg": 8.0, "rate": 7.0, "acc": 0.46, "range": 15.0, "mag": 32, "reload": 2.0, "turn": 320.0, "settle": 0.1, "burst": 5, "sound": "smg"},
	"sniper": {"name": "Keskin nişancı tüfeği", "short": "KESKİN", "desc": "Dürbünlü sürgülü tüfek. Tek atışta iri zombiyi deler; yavaş, nişan ister.",
		"dmg": 110.0, "rate": 0.5, "acc": 0.92, "range": 34.0, "mag": 5, "reload": 3.8, "turn": 130.0, "settle": 0.55, "pierce": 2, "sound": "sniper"},
	"lmg": {"name": "Ağır makineli", "short": "MAKİNELİ", "desc": "Fişek kutulu ağır silah: uzun seri, ağır döner, uzun doldurur.",
		"dmg": 13.0, "rate": 8.0, "acc": 0.48, "range": 25.0, "mag": 100, "reload": 6.0, "turn": 105.0, "settle": 0.4, "burst": 10, "sound": "mg"},
	"glauncher": {"name": "Bombaatar tüfek", "short": "BOMBAATAR", "desc": "Altı atımlık toplu bombaatar: 40 mm bombayı kavisli atar, kalabalığı dağıtır. Dibindekine atamaz.",
		"dmg": 62.0, "rate": 0.5, "acc": 0.9, "range": 21.0, "mag": 6, "reload": 5.2, "turn": 150.0, "settle": 0.35, "radius": 1.45, "min": 4.5, "sound": "thump"},
	"flame": {"name": "Alev makinesi", "short": "ALEV", "desc": "Sırtta yakıt tüpü: siperin önünü alev duvarına çevirir, yananlar yanmaya devam eder. Menzili kısa.",
		"dmg": 5.5, "rate": 9.0, "acc": 1.0, "range": 7.6, "mag": 54, "reload": 4.6, "turn": 170.0, "settle": 0.15, "burst": 18, "spread": 11.0, "sound": "flame"},
}
const WEAPON_ORDER := ["rifle", "shotgun", "smg", "sniper", "lmg", "glauncher", "flame"]

## Kahramanın silahları: gece ekrandaki düğmeyle değiştirilir. Atölye yükseltmeleri (hasar, hız, şarjör) hepsine işler.
const HERO_GUNS := {
	"rifle": {"name": "Piyade tüfeği", "short": "TÜFEK", "dmg": 24.0, "rate": 5.0, "mag": 30, "reload": 2.2, "turn": 420.0, "acc": 1.0, "kick": 1.0, "sound": "rifle"},
	"shotgun": {"name": "Pompalı", "short": "POMPALI", "dmg": 15.0, "rate": 1.25, "mag": 8, "reload": 2.9, "turn": 460.0, "acc": 1.0, "kick": 1.8, "pellets": 9, "spread": 7.5, "range": 14.0, "sound": "shotgun"},
	"lmg": {"name": "Ağır makineli", "short": "MAKİNELİ", "dmg": 21.0, "rate": 9.5, "mag": 100, "reload": 5.0, "turn": 230.0, "acc": 0.86, "kick": 0.7, "sound": "mg"},
	"sniper": {"name": "Keskin nişancı", "short": "KESKİN", "dmg": 165.0, "rate": 0.95, "mag": 6, "reload": 3.0, "turn": 260.0, "acc": 1.1, "kick": 2.2, "pierce": 3, "sound": "sniper"},
	"glauncher": {"name": "Bombaatar", "short": "BOMBAATAR", "dmg": 105.0, "rate": 1.1, "mag": 6, "reload": 4.0, "turn": 300.0, "acc": 1.0, "kick": 1.6, "radius": 1.8, "min": 4.0, "sound": "thump"},
}
const HERO_GUN_ORDER := ["rifle", "shotgun", "lmg", "sniper", "glauncher"]

## Rütbeler: gereken tecrübe (leş + gece), isabet/hasar/doldurma bonusu basamakla artar.
const RANKS := [
	{"name": "Er", "xp": 0}, {"name": "Onbaşı", "xp": 40}, {"name": "Çavuş", "xp": 110},
	{"name": "Başçavuş", "xp": 240}, {"name": "Usta nişancı", "xp": 450},
]
const BODIES := ["survivor1", "survivor2", "survivor3", "civilian"]
const NAMES_M := ["Kemal", "Murat", "Hasan", "Yusuf", "Ahmet", "Rıza", "Cemil", "Osman", "Tayfun", "Selim", "Bekir", "Halil"]
const NAMES_F := ["Zeynep", "Elif", "Ayşe", "Deniz", "Selin", "Nermin"]
const TRADES := {"survivor1": "Eski asker", "survivor2": "Demiryolu ustası", "survivor3": "Hemşire", "civilian": "Liman işçisi"}

## Atölyenin bölüm şeridine sığan kısa adlar
const GROUP_SHORT := {"Silah": "Tüfek", "Kahraman silahı": "Yeni silah", "Vuruş": "Mermi", "Otomatik": "Mevziler"}

## Yükseltmeler: bina, ad, açıklama, en fazla seviye, fiyatlar (her seviye)
const UPGRADES_0 := {
	# atölye: silah
	"silah_hasar": {"b": "atolye", "g": "Silah", "name": "Namlu ve mermi", "desc": "Kahramanın tüfeği +%18 hasar.", "max": 6, "cost": [40, 70, 115, 180, 270, 400]},
	"silah_hiz": {"b": "atolye", "g": "Silah", "name": "Tetik mekanizması", "desc": "Atış hızı +%14.", "max": 5, "cost": [50, 90, 150, 240, 360]},
	"sarjor": {"b": "atolye", "g": "Silah", "name": "Geniş şarjör", "desc": "Şarjör +10 mermi, değiştirme %10 daha hızlı.", "max": 4, "cost": [45, 85, 150, 250]},
	# atölye: kahramanın ek silahları (gece ekrandaki düğmeyle değiştirilir)
	"hg_shotgun": {"b": "atolye", "g": "Kahraman silahı", "hw": "shotgun", "name": "Pompalı", "desc": "Yakına gelen sürüyü tek atışta savurur: 9 saçma. Gece düğmeyle eline alırsın.", "max": 1, "cost": [160]},
	"hg_lmg": {"b": "atolye", "g": "Kahraman silahı", "hw": "lmg", "name": "Ağır makineli", "desc": "100 mermilik kutu: durmadan ateş, isabeti düşük, yavaş döner.", "max": 1, "cost": [340], "parts": [2]},
	"hg_sniper": {"b": "atolye", "g": "Kahraman silahı", "hw": "sniper", "name": "Keskin nişancı", "desc": "Dürbünlü ağır tüfek: iri zombiyi deler, sırasındakileri de vurur.", "max": 1, "cost": [420], "parts": [3]},
	"hg_glauncher": {"b": "atolye", "g": "Kahraman silahı", "hw": "glauncher", "name": "Bombaatar", "desc": "Altı atımlık toplu bombaatar: nişangâhın olduğu yere 40 mm bomba.", "max": 1, "cost": [560], "parts": [4]},
	# atölye: vuruş etkileri
	"kritik": {"b": "atolye", "g": "Vuruş", "name": "Kritik vuruş", "desc": "%7 şansla 2.5 kat hasar (kafa vuruşu).", "max": 4, "cost": [60, 110, 180, 280]},
	"delici": {"b": "atolye", "g": "Vuruş", "name": "Delici mermi", "desc": "Mermi bir zombiyi daha deler geçer.", "max": 3, "cost": [90, 180, 320]},
	"seri": {"b": "atolye", "g": "Vuruş", "name": "Seri vuruş", "desc": "Arka arkaya her isabet +%5 hasar (8 yığına kadar, seviye başı).", "max": 3, "cost": [80, 160, 300]},
	"yanici": {"b": "atolye", "g": "Vuruş", "name": "Yanıcı mermi", "desc": "%12 şansla tutuşturur: saniyede 12 yanık hasarı.", "max": 3, "cost": [100, 190, 330]},
	"patlayici": {"b": "atolye", "g": "Vuruş", "name": "Patlayıcı mermi", "desc": "Her 10. mermi küçük bir patlama yapar.", "max": 3, "cost": [140, 260, 420]},
	# atölye: savunma
	"siper": {"b": "atolye", "g": "Savunma", "name": "Siper kademesi", "desc": "Hurda → tahta → kum torbası → beton → çelik.", "max": 4, "cost": [80, 190, 360, 620]},
	"tel": {"b": "atolye", "g": "Savunma", "name": "Dikenli tel", "desc": "Siperin önüne concertina tel: yavaşlatır, keser.", "max": 2, "cost": [110, 240]},
	"gar": {"b": "atolye", "g": "Savunma", "name": "Gar onarımı", "desc": "Terası, burcu ve duvarları kademe kademe onar. Her kademe haritada görünür.", "max": 3, "cost": [140, 320, 620], "parts": [1, 3, 5]},
	"mayin": {"b": "atolye", "g": "Tuzak", "name": "Mayın", "desc": "Her gece meydana 2 mayın daha gömülür.", "max": 3, "cost": [90, 170, 280]},
	"varil": {"b": "atolye", "g": "Tuzak", "name": "Patlayıcı varil", "desc": "Vurulunca patlayan yakıt varilleri (gece başı 2).", "max": 2, "cost": [70, 150]},
	"mg": {"b": "atolye", "g": "Otomatik", "name": "Makineli tüfek yuvası", "desc": "Terasın uçlarındaki yuvalara otomatik ağır makineli: meydanı tarar.", "max": 2, "cost": [220, 380]},
	"bombaatar": {"b": "atolye", "g": "Otomatik", "name": "Bomba atar çukuru", "desc": "Siperin gerisindeki güney çukuruna otomatik bomba atar: yaklaşan kalabalığa 40 mm bomba yağdırır.", "max": 1, "cost": [300]},
	"havan": {"b": "atolye", "g": "Otomatik", "need": "bombaatar", "name": "Havan mevzisi", "desc": "Merdivenin yanındaki çukura 82 mm havan: uzaktaki kalabalığın tepesine ağır bomba indirir. Yakına atamaz.", "max": 1, "cost": [480]},
	"mg_hasar": {"b": "atolye", "g": "Otomatik", "need": "mg", "name": "Makineli: zırh delici", "desc": "Makineli tüfek hasarı +%20, isabet +%8.", "max": 3, "cost": [160, 260, 400]},
	"mg_hiz": {"b": "atolye", "g": "Otomatik", "need": "mg", "name": "Makineli: uzun şerit", "desc": "Atış hızı +%15, seri başına +2 mermi, nişancı +%25 hızlı döner.", "max": 3, "cost": [150, 240, 380]},
	"agl_hasar": {"b": "atolye", "g": "Otomatik", "need": "bombaatar", "name": "Bomba: yüksek patlayıcı", "desc": "Bomba atar ve havan hasarı +%20, patlama alanı +%12.", "max": 3, "cost": [180, 300, 460]},
	"agl_hiz": {"b": "atolye", "g": "Otomatik", "need": "bombaatar", "name": "Bomba: hızlı besleme", "desc": "Bomba atar ve havanda atış hızı +%18, menzil +2 m.", "max": 2, "cost": [220, 380]},
	"el_bombasi": {"b": "atolye", "g": "Beceri", "name": "El bombası", "desc": "Gece başına +1 el bombası.", "max": 3, "cost": [60, 120, 200]},
	"molotof": {"b": "atolye", "g": "Beceri", "name": "Molotof", "desc": "Gece başına +1 molotof: alev halısı.", "max": 3, "cost": [60, 120, 200]},
	# silahhane: silah türleri ve geliştirmeleri (konteyner)
	"w_shotgun": {"b": "silahhane", "g": "Silah türü", "w": "shotgun", "name": "Pompalı tüfek", "desc": "Ekibe pompalı verilebilir: 8 saçma, siper dibinde yıkıcı.", "max": 1, "cost": [180], "parts": [1]},
	"w_smg": {"b": "silahhane", "g": "Silah türü", "w": "smg", "name": "Makineli tabanca", "desc": "Ekibe makineli tabanca verilebilir: kısa seriler, yüksek atış hızı.", "max": 1, "cost": [240], "parts": [2]},
	"w_sniper": {"b": "silahhane", "g": "Silah türü", "w": "sniper", "name": "Keskin nişancı tüfeği", "desc": "Dürbünlü sürgülü tüfek: tek atışta iri zombiyi deler.", "max": 1, "cost": [320], "parts": [3]},
	"w_lmg": {"b": "silahhane", "g": "Silah türü", "w": "lmg", "name": "Ağır makineli", "desc": "Fişek kutulu ağır silah: 100 mermilik uzun seriler.", "max": 1, "cost": [420], "parts": [4]},
	"w_glauncher": {"b": "silahhane", "g": "Silah türü", "w": "glauncher", "name": "Bombaatar tüfek", "desc": "Ekibe toplu bombaatar verilebilir: kalabalığı dağıtır.", "max": 1, "cost": [520], "parts": [5]},
	"w_flame": {"b": "silahhane", "g": "Silah türü", "w": "flame", "name": "Alev makinesi", "desc": "Ekibe alev makinesi verilebilir: siper önünde alev duvarı.", "max": 1, "cost": [460], "parts": [4]},
	"wl_rifle": {"b": "silahhane", "g": "Silah bakımı", "w": "rifle", "name": "Tüfek: namlu ve nişangâh", "desc": "Tüfeklerin hasarı +%15, isabeti +%6, doldurma %8 hızlı.", "max": 3, "cost": [90, 170, 290]},
	"wl_shotgun": {"b": "silahhane", "g": "Silah bakımı", "w": "shotgun", "need": "w_shotgun", "name": "Pompalı: sık saçma", "desc": "Pompalı hasarı +%15, saçma +1, doldurma %8 hızlı.", "max": 3, "cost": [110, 200, 330]},
	"wl_smg": {"b": "silahhane", "g": "Silah bakımı", "w": "smg", "need": "w_smg", "name": "M. tabanca: dengeleyici", "desc": "Makineli tabanca hasarı +%15, isabeti +%6, seri +1.", "max": 3, "cost": [120, 220, 360]},
	"wl_sniper": {"b": "silahhane", "g": "Silah bakımı", "w": "sniper", "need": "w_sniper", "name": "Keskin: el yapımı fişek", "desc": "Keskin nişancı hasarı +%15, bir zombi daha deler, nişan %10 hızlı oturur.", "max": 3, "cost": [150, 270, 430]},
	"wl_lmg": {"b": "silahhane", "g": "Silah bakımı", "w": "lmg", "need": "w_lmg", "name": "Makineli: yedek namlu", "desc": "Makineli hasarı +%15, isabeti +%6, namlu değişimi %12 hızlı.", "max": 3, "cost": [170, 300, 470]},
	"wl_glauncher": {"b": "silahhane", "g": "Silah bakımı", "w": "glauncher", "need": "w_glauncher", "name": "Bombaatar: dolu hazne", "desc": "Bomba hasarı +%15, patlama alanı +%8, doldurma %8 hızlı.", "max": 3, "cost": [190, 320, 490]},
	"wl_flame": {"b": "silahhane", "g": "Silah bakımı", "w": "flame", "need": "w_flame", "name": "Alev: basınçlı tüp", "desc": "Alev hasarı +%15, menzil +0,7 m, doldurma %8 hızlı.", "max": 3, "cost": [170, 290, 450]},
	# koğuş
	"kapasite": {"b": "kogus", "g": "Koğuş", "name": "Yatak ve erzak", "desc": "+1 yatak: gece sokaktan gara koşan bir kişi daha ekibe katılabilir.", "max": 6, "cost": [50, 90, 140, 210, 300, 420]},
	"egitim": {"b": "kogus", "g": "Koğuş", "name": "Atış eğitimi", "desc": "Adamların isabeti ve hasarı +%15.", "max": 4, "cost": [70, 130, 220, 340]},
	"zirh": {"b": "kogus", "g": "Koğuş", "name": "Yelek ve kask", "desc": "Adamların canı +%25.", "max": 3, "cost": [80, 160, 280]},
	# revir
	"can": {"b": "revir", "g": "Revir", "name": "Sahra cerrahisi", "desc": "Kahramanın canı +%20, gece başında tam can.", "max": 4, "cost": [60, 120, 200, 320]},
	"tedavi": {"b": "revir", "g": "Revir", "name": "Yaralı bakımı", "desc": "Düşen adamların %30'u ertesi gün iyileşir.", "max": 3, "cost": [90, 170, 280]},
	# depo
	"malzeme": {"b": "depo", "g": "Depo", "name": "Ayıklama tezgâhı", "desc": "Toplanan malzeme +%15.", "max": 4, "cost": [70, 140, 240, 380]},
	"cephane": {"b": "depo", "g": "Depo", "name": "Cephane sandıkları", "desc": "Adamların atış hızı +%12.", "max": 3, "cost": [80, 160, 280]},
	"disiplin": {"b": "kogus", "g": "Koğuş", "name": "Ateş disiplini", "desc": "Adamlar %12 daha hızlı döner ve nişan alır, şarjör %10 hızlı değişir.", "max": 3, "cost": [90, 170, 290]},
	"hurdaci": {"b": "depo", "g": "Depo", "name": "Hurdacı ekibi", "desc": "Her sabah +1 tren parçası bulma şansı (%35/seviye).", "max": 2, "cost": [160, 320]},
}

## Garın onarım kademeleri: haritadaki görünüm ve etkisi.
const GAR_0 := [
	{"name": "Yıkık", "desc": "Delik duvarlar, dökülmüş burç, açık çatı."},
	{"name": "Temizlenmiş", "desc": "Moloz atıldı, delikler tahtayla kapandı, iskele kuruldu. +1 yatak, ekip %10 az hasar alır."},
	{"name": "Örülmüş", "desc": "Duvarlar örüldü, çelik siperlikler takıldı. Ekip %20 az hasar alır, siperde yavaş yavaş iyileşir."},
	{"name": "Kale", "desc": "Çelik kaplama ve projektörler. Ekip %30 az hasar alır, isabet +%10, menzil +2 m."},
]

const BUILDINGS := {
	"atolye": {"name": "Atölye", "desc": "Siper, tuzak, otomatik silah yuvaları ve kahramanın tüfeği burada elden geçer.", "icon": "wrench"},
	"silahhane": {"name": "Silahhane", "desc": "Limandan sürüklenen konteyner: ekip silahları, bakım ve cephane.", "icon": "gun"},
	"kogus": {"name": "Koğuş", "desc": "Hayatta kalanların yattığı yolcu vagonu. Ekip, rütbe ve eğitim.", "icon": "bed"},
	"revir": {"name": "Revir", "desc": "Yaralılar ve sahra cerrahisi.", "icon": "cross"},
	"depo": {"name": "Depo", "desc": "Toplanan hurda, tren parçası, cephane ve erzak.", "icon": "box"},
	"lokomotif": {"name": "Tren", "desc": "Hurda yığınından zırhlı trene: Anadolu'ya giden son sefer.", "icon": "train"},
}

## Tren: hurda yığınından zırhlı trene uzun yol. Her evre dört iş; her iş hurda + tren parçası ister ve
## gün alır (aynı anda tek iş yürür, iş sabahları ilerler). Her evre bitince üs görüntüsü değişir.
const TRAIN_PHASES_0 := [
	{"name": "Enkaz temizliği", "desc": "Pası sök, molozu at, lokomotifi yeniden raya oturt."},
	{"name": "Kazan ve ocak", "desc": "Delik kazanı yamala, ocağı ör, bacayı dik."},
	{"name": "Yürüyen aksam", "desc": "Silindirler, biyel kolları, frenler: tekerlekler yeniden dönsün."},
	{"name": "Kabin ve tender", "desc": "Makinist kabini, vanalar, kömür ve su vagonu."},
	{"name": "Zırh", "desc": "Çelik levhalar, kar küreği, mazgallar ve taret."},
	{"name": "Sefer hazırlığı", "desc": "Vagonları bağla, erzakı yükle, basınç testi: kalkışa hazır."},
]
const TRAIN_STEPS_0 := [
	{"name": "Pas ve moloz", "desc": "Lokomotifin üstündeki moloz ve pas kabuğu sökülür.", "cost": 90, "parts": 0, "days": 1},
	{"name": "Kriko ve takoz", "desc": "Devrik gövde krikolarla kaldırılıp takozlanır.", "cost": 140, "parts": 0, "days": 1},
	{"name": "Tekerlek takımları", "desc": "Sökülmüş dingiller yeniden takılır.", "cost": 200, "parts": 1, "days": 1},
	{"name": "Şasi kaynağı", "desc": "Çatlak şasi kaynakla birleştirilir; gövde raya oturur.", "cost": 260, "parts": 1, "days": 1},
	{"name": "Kazan boruları", "desc": "Çürümüş alev boruları değiştirilir.", "cost": 320, "parts": 2, "days": 1},
	{"name": "Kazan sacı yamaları", "desc": "Mermi delikleri perçinli yamalarla kapatılır.", "cost": 380, "parts": 1, "days": 1},
	{"name": "Ocak tuğlası", "desc": "Ocağın ateş tuğlası yeniden örülür.", "cost": 420, "parts": 2, "days": 1},
	{"name": "Baca ve duman kutusu", "desc": "Kırık baca yerine yenisi dikilir.", "cost": 460, "parts": 1, "days": 1},
	{"name": "Silindirler", "desc": "Buhar silindirleri honlanır, segmanlar yenilenir.", "cost": 520, "parts": 2, "days": 1},
	{"name": "Biyel kolları", "desc": "Eğilmiş biyeller düzeltilir, burçlar dökülür.", "cost": 580, "parts": 2, "days": 1},
	{"name": "Frenler", "desc": "Buhar freni ve pabuçlar elden geçer.", "cost": 620, "parts": 1, "days": 1},
	{"name": "Kum sandığı ve yağlama", "desc": "Patinaj kumu ve yağlayıcılar hazırlanır.", "cost": 660, "parts": 1, "days": 1},
	{"name": "Kabin sacları", "desc": "Makinist kabini yeniden kapatılır.", "cost": 720, "parts": 2, "days": 1},
	{"name": "Manometre ve vanalar", "desc": "Basınç göstergeleri ve emniyet ventilleri takılır.", "cost": 780, "parts": 3, "days": 1},
	{"name": "Tender tamiri", "desc": "Kömür ve su vagonunun deliği kapatılır.", "cost": 840, "parts": 2, "days": 1},
	{"name": "Kömür ve su", "desc": "Tender doldurulur; ocak ilk kez yakılır.", "cost": 900, "parts": 1, "days": 1},
	{"name": "Kar küreği", "desc": "Öne çelik kırıcı: raydaki enkazı ve sürüyü yarar.", "cost": 980, "parts": 3, "days": 1},
	{"name": "Zırh levhaları", "desc": "Kazan ve kabine çelik levhalar kaynatılır.", "cost": 1080, "parts": 3, "days": 1},
	{"name": "Mazgallar ve projektör", "desc": "Atış delikleri ve gece projektörü.", "cost": 1160, "parts": 2, "days": 1},
	{"name": "Tender tareti", "desc": "Tenderin üstüne kum torbalı makineli yuvası.", "cost": 1240, "parts": 3, "days": 1},
	{"name": "Vagon bağlantıları", "desc": "Koğuş ve depo vagonları trene bağlanır.", "cost": 1320, "parts": 2, "days": 1},
	{"name": "Vagon zırhı", "desc": "Yolcu vagonlarının pencereleri sacla kapatılır.", "cost": 1420, "parts": 3, "days": 1},
	{"name": "Erzak ve cephane", "desc": "Yolculuk için erzak, su ve cephane yüklenir.", "cost": 1500, "parts": 2, "days": 1},
	{"name": "Basınç testi", "desc": "Kazan tam basınçta denenir. Düdük çalınca son gece başlar.", "cost": 1600, "parts": 4, "days": 1},
]

## Gecenin düşman listesi: [tip, gecikme] çiftleri (dalga dalga).
## Türkçe büyük harf: i → İ, ı → I (Godot'un to_upper'ı i'yi I yapar).
static func up(s: String) -> String:
	if Lang.en():
		return Lang.t(s).to_upper()
	return up_key(s)


## Bir kez kurulup ekranda kalan yazılar için: hep Türkçe büyük harf yazılır, dil değişince yazı kendiliğinden çevrilir.
static func up_key(s: String) -> String:
	return s.replace("i", "İ").replace("ı", "I").to_upper()


## Yalnız ilk harf büyük.
static func cap(s: String) -> String:
	return up(s.left(1)) + s.substr(1)


## Gece görevleri: her gece bir tane, başarınca hurda (her üçüncüsünde ayrıca tren parçası).
## key: front.stats alanı; base/per: hedef = base + per × gece; need: bu yükseltmelerden biri açık olmalı.
const GOALS := [
	{"key": "head", "text": "%d kafadan vuruş", "base": 4.0, "per": 0.5, "cap": 20},
	{"key": "combo", "text": "Kahramanla art arda %d isabet", "base": 7.0, "per": 0.6, "cap": 30},
	{"key": "hero", "text": "Kahramanla %d leş", "base": 6.0, "per": 1.0, "cap": 40},
	{"key": "boom", "text": "Patlamayla %d leş", "base": 3.0, "per": 0.7, "cap": 25, "need": ["el_bombasi", "bombaatar", "varil", "mayin", "w_glauncher", "hg_glauncher"]},
	{"key": "burn", "text": "Ateşle %d leş", "base": 3.0, "per": 0.5, "cap": 20, "need": ["molotof", "yanici", "w_flame"]},
	{"key": "wall", "text": "Siperi %%%d üstünde tut", "fix": 60},
]


## Gecenin görevi: sıra gece numarasından gelir, aynı görev art arda çıkmaz.
static func goal_of(n: int, lv: Callable) -> Dictionary:
	var ok: Array = []
	for g in GOALS:
		if not g.has("need") or (g["need"] as Array).any(func(u): return int(lv.call(u)) > 0):
			ok.append(g)
	var g: Dictionary = ok[(n * 5 + n / 4) % ok.size()]
	var target: int = int(g["fix"]) if g.has("fix") else mini(int(g["cap"]), int(round(float(g["base"]) + float(g["per"]) * n)))
	return {"key": g["key"], "n": target, "text": String(g["text"]) % target, "scrap": 25 + 9 * n, "parts": 1 if n % 3 == 0 else 0}


## o: sonsuz savunmanın kısa dalgaları için: waves dalga sayısı, k kalabalık çarpanı, boss dev sayısı.
static func night_plan(night: int, rng: RandomNumberGenerator, o := {}) -> Array:
	var plan := []
	var n := night if o.has("boss") else hard(night)
	var waves: int = o.get("waves", 3 if n < 4 else (4 if n < 12 else 5))
	var bosses: int = o.get("boss", bosses_of(night).size())
	var total := mini(170, 14 + int(minf(n, 11.0 + (n - 11.0) * 0.45) * 7 * float(tune["count"])))      # 11. geceden sonra kalabalık daha yavaş artar, tür ve can ağırlaşır
	total = int(total * float(o.get("k", 1.0)))
	var t := 2.0
	for w in waves:
		var cnt := int(total / waves * (0.8 + 0.2 * w))
		if bosses > 0 and w == waves - 1:
			cnt = int(cnt * ((0.85 if n < 10 else 0.62) if (n % 5 == 0 and not C.has("boss")) or o.has("boss") else 0.72))      # son dalgada dev var: yanındaki sürü daha seyrek
		var gap := maxf(0.35, 1.6 - n * 0.09 - w * 0.12)
		# dalganın ortasında sürü: üçte biri (gece ilerledikçe yarısı) omuz omuza gelir
		var horde := int(cnt * clampf(0.2 + n * 0.025, 0.2, 0.5)) if n > 1 else 0
		var h0 := int((cnt - horde) * 0.6)
		for i in cnt:
			var kind := _pick_kind(n, rng)
			plan.append([kind, t])
			if i == h0 and horde >= 5:
				plan[-1].append("horde")      # üçüncü alan: sürünün ilki, oyun uyarı verir
			if i >= h0 and i < h0 + horde:
				t += rng.randf_range(0.08, 0.3)
			else:
				t += gap * rng.randf_range(0.5, 1.5)
		if w == waves - 1:
			for b in bosses:
				plan.append(["boss", t + 2.0 + 6.0 * b])
		t += 9.0
	return plan


## Zorluk: hp ve speed artış eğrisini, count kalabalığı, dmg zombinin vuruşunu çarpar.
const DIFFS := [
	{"name": "Kolay", "desc": "Sakin tempo. Siper çok dayanır, hikâyeye bakarsın.", "tune": {"hp": 1.15, "speed": 1.1, "count": 1.0, "dmg": 1.15}},
	{"name": "Normal", "desc": "Asıl oyun. Siper dövülür, seçimlerin önemli.", "tune": {"hp": 1.48, "speed": 1.24, "count": 1.1, "dmg": 1.4}},
	{"name": "Zor", "desc": "Acımasız geceler. Her hurda, her mermi hesaplı.", "tune": {"hp": 1.85, "speed": 1.42, "count": 1.25, "dmg": 1.8}},
]
static var tune := {"hp": 1.0, "speed": 1.0, "count": 1.0, "dmg": 1.0}


## Zombi canı ve hızı geceyle artar: ilk geceler kolay, 5. geceden sonra siper gerçekten sınanır.
static func night_hp(n: int) -> float:
	return 1.0 + 0.2 * (n - 1) * float(tune["hp"]) + 0.013 * minf((n - 1) * (n - 1), 169.0 + (n - 14) * 14.0) * lerpf(1.0, float(tune["hp"]), 0.35)


## Zombinin vuruşu da geceyle ağırlaşır (ilk iki gece aynı). w: zorluğun payı (sipere tam, adamlara üçte bir).
static func night_dmg(n: int, w := 1.0) -> float:
	return (1.0 + 0.045 * maxf(0.0, minf(n, 10.0 + (n - 10.0) * 0.4) - 2.0)) * lerpf(1.0, float(tune["dmg"]), clampf((n - 1) / 3.0, 0.0, 1.0) * w)


static func night_speed(n: int) -> float:
	return 1.0 + minf(0.3, 0.02 * (n - 1)) * float(tune["speed"])


## Gecenin zombi karışımı: ilk gecelerde yalnız yürüyenler, sonra türler sırayla katılır (TYPE_FROM).
const TYPE_FROM := {"runner": 2, "crawler": 2, "bloater": 3, "brute": 3, "charred": 4, "soldier": 4, "climber": 5}


## Hava sırası, 2. geceden başlar: kötü hava art arda gelmez, araya hep açık gece girer.
const WEATHER_ORDER := ["clear", "rain", "clear", "fog", "clear", "storm", "clear", "blackout", "clear", "snow", "clear", "rain", "clear", "fog", "clear", "blackout"]


## Devler: her beşinci gece eskilerden biri (5 azman, 10 yol ustası, 15 dalgıç...), 7. geceden başlayarak iki gece sonra
## bölge devlerinden biri (7 kazancı, 12 çengelci, 17 anonsçu...); 20. geceden sonra ikişer. Anahtar: sayfa adı.
const BOSSES := {
	"boss": {"name": "AZMAN", "tip": "Canı azaldıkça kudurur; siperi güçlü tut."},
	"boss_rail": {"name": "YOL USTASI", "tip": "Koşup sipere toslar: hücumunu yoğun ateşle ya da patlayıcıyla kes."},
	"boss_sea": {"name": "DALGIÇ", "tip": "Pirinç başlığı kurşun geçirmez: önce başlığı kır, sonra kafaya vur."},
	"boss_stoker": {"name": "KAZANCI", "tip": "Ocak kapağını açınca bütün ateşi ona ver. Ölürken kazanı patlar: siperden uzakta devir."},
	"boss_hook": {"name": "ÇENGELCİ", "tip": "Kancasını sipere takıp söker: zincir gerginken yüklen, kopar."},
	"boss_horn": {"name": "ANONSÇU", "tip": "Çığlığı yatan ölüleri kaldırır: hoparlörlerini tek tek kır."},
}
const OLD_BOSS := ["boss", "boss_rail", "boss_sea"]
const NEW_BOSS := ["boss_stoker", "boss_hook", "boss_horn"]
const FINAL_BOSS := ["boss_hook", "boss_stoker", "boss_horn"]      # son gece
const ENDLESS_BOSS := ["boss_stoker", "boss_rail", "boss_hook", "boss_sea", "boss_horn", "boss"]


## Gecenin devleri (geliş sırasıyla); boşsa dev yok.
static func bosses_of(n: int) -> Array:
	if C.has("boss"):
		return (C["boss"] as Dictionary).get(here(n), ["boss"] if here(n) > 14 and here(n) % 3 == 2 else [])
	if n % 5 == 2 and n >= 7:
		return [NEW_BOSS[(n / 5 - 1) % 3]] if n < 27 else [NEW_BOSS[(n / 5 - 1) % 3], OLD_BOSS[n / 5 % 3]]
	if n % 5 != 0 or n < 5:
		return []
	return [OLD_BOSS[(n / 5 - 1) % 3]] if n < 20 else [OLD_BOSS[(n / 5 - 1) % 3], NEW_BOSS[n / 5 % 3]]


## Sonsuz savunmada w. dalganın devleri (sayısı endless.gd'nin planında).
static func bosses_endless(w: int) -> Array:
	var i := maxi(0, w / 5 - 1)
	return [ENDLESS_BOSS[i % 6], ENDLESS_BOSS[(i + 2) % 6], ENDLESS_BOSS[(i + 4) % 6]].slice(0, clampi(1 + w / 15, 1, 3)) if w % 5 == 0 and w > 0 else []


## Gecenin havası (gece numarasına bağlı, her oyunda aynı): ilk gece açık, son gece fırtına.
static func weather_of(n: int, final: bool) -> String:
	if final:
		return "storm"
	if C.has("weather"):
		var w: Array = C["weather"]
		return w[(here(n) - 1) % w.size()]
	if n <= 1:
		return "clear"
	return WEATHER_ORDER[(n - 2) % WEATHER_ORDER.size()]


## Özel geceler (scripts/special.gd): aynı sokakta o geceye özgü bir olay. Dev gecelerine (5, 10...) ve son geceye denk gelmez.
const SPECIALS := {
	"tramvay": {"name": "TRAMVAYDAKİ SÜRÜ", "tip": "Tramvayın içinde sıkışmış bir sürü var. Camlar dayanmaz.", "day": "Duyum: tramvayın içinden sesler geliyor."},
	"yarali": {"name": "YARALI GRUBU", "tip": "Dört kişi gara ulaşmaya çalışacak. Önlerini aç.", "day": "Telsiz: yaralı bir grup bu gece gara gelecek."},
	"kamyon": {"name": "FRENSİZ KAMYON", "tip": "Uzakta bir motor sesi var, hızla yaklaşıyor.", "day": "Duyum: çevre yolunda zombi dolu bir kamyon görülmüş."},
	"sisdev": {"name": "SİSTEKİ DEV", "tip": "Sis çöktü. İçinde tek bir şey yürüyor.", "day": "Nöbetçi: sisin içinde dev bir gölge görmüş."},
}
const SPECIAL_NIGHTS := {4: "tramvay", 6: "yarali", 8: "kamyon", 11: "sisdev", 13: "yarali", 14: "tramvay", 16: "kamyon", 18: "sisdev", 19: "yarali"}


## Son gecenin devleri, geliş sırasıyla.
static func final_boss() -> Array:
	return C.get("final", FINAL_BOSS)


static func special_of(n: int) -> String:
	if C.has("special"):
		return (C["special"] as Dictionary).get(here(n), "")
	if SPECIAL_NIGHTS.has(n):
		return SPECIAL_NIGHTS[n]
	if n > 20 and n % 5 in [1, 3]:
		return ["kamyon", "yarali", "tramvay", "sisdev"][(n / 5 * 2 + (0 if n % 5 == 1 else 1)) % 4]
	return ""


const WEATHER_TEXT := {"rain": "Yağmurlu gece: zemin kaygan, ekip daha az isabet ettirir.", "storm": "Fırtına: sağanak, şimşek; ekip zor nişan alır.",
	"fog": "Yoğun sis: ekip uzağı göremez, menzil kısalır.", "snow": "Kar yağıyor: zombiler yavaş ama nişan zor.",
	"blackout": "Elektrik kesik: lambalar söner, fenerle nişan al."}


static func kind_weights(n: int) -> Dictionary:
	var w := {"walker": 1.0}
	if n >= 2:
		w["runner"] = minf(0.55, 0.132 + n * 0.033)
		w["crawler"] = minf(0.14, 0.06 + n * 0.006)
	if n >= 3:
		w["brute"] = minf(0.25, 0.03 + n * 0.01)
		w["bloater"] = minf(0.12, 0.05 + n * 0.005)
	if n >= 4:
		w["soldier"] = minf(0.18, 0.05 + n * 0.008)
		w["charred"] = minf(0.12, 0.04 + n * 0.006)
	if n >= 5:
		w["climber"] = minf(0.19, 0.06 + n * 0.0084)
	return w


static func _pick_kind(n: int, rng: RandomNumberGenerator) -> String:
	var w := kind_weights(n)
	var tot := 0.0
	for k in w:
		tot += float(w[k])
	var r := rng.randf() * tot
	for k in w:
		r -= float(w[k])
		if r <= 0.0:
			return k
	return "walker"


static func parts_of(id: String, level: int) -> int:
	var u: Dictionary = UPGRADES[id]
	if not u.has("parts") or level >= u["max"]:
		return 0
	return int(u["parts"][level])


static func rank_of(xp: int) -> int:
	var r := 0
	for i in RANKS.size():
		if xp >= int(RANKS[i]["xp"]):
			r = i
	return r


static func cost_of(id: String, level: int) -> int:
	var u: Dictionary = UPGRADES[id]
	if level >= u["max"]:
		return -1
	return int(u["cost"][level])


## Yağma seferleri: gündüz seçilir, ekip o gece siperde olmaz, sabah ganimetle (ya da yarayla) döner.
## risk: kişi başı yaralanma olasılığı (kalabalık ekip ve rütbe düşürür); ölüm bunun dörtte biri kadar.
const EXPEDITIONS_0 := {
	"kadikoy": {"name": "Kadıköy çarşısı", "desc": "Yağmalanmış dükkânlar, devrik tezgâhlar: hurda, konserve, belki bir el bombası.",
		"risk": 0.16, "min": 1, "max": 2, "scrap": [55, 110], "parts": [0, 1], "gren": [0, 1], "meds": [0, 1], "recruit": 0.12, "from": 1},
	"liman": {"name": "Liman depoları", "desc": "Haydarpaşa rıhtımındaki konteyner yığınları: tren parçası ve makine yağı.",
		"risk": 0.26, "min": 1, "max": 3, "scrap": [35, 80], "parts": [1, 3], "gren": [0, 0], "meds": [0, 0], "recruit": 0.1, "from": 2},
	"numune": {"name": "Numune Hastanesi", "desc": "Koridorlar sedyelerle tıkalı. İlaç ve sargı bezi: yaralılar daha çabuk kalkar.",
		"risk": 0.3, "min": 2, "max": 3, "scrap": [15, 50], "parts": [0, 1], "gren": [0, 0], "meds": [2, 4], "recruit": 0.3, "from": 3},
	"karakol": {"name": "Askerî karakol", "desc": "Kum torbalı bir nokta, sandıklarla mühimmat. Zırhlı ölüler hâlâ nöbette.",
		"risk": 0.4, "min": 2, "max": 3, "scrap": [70, 140], "parts": [1, 2], "gren": [1, 3], "meds": [0, 1], "recruit": 0.2, "from": 4},
	"selimiye": {"name": "Selimiye Kışlası", "desc": "Dev avlu, çökmüş kuleler. Ağır tren parçası ve büyük ganimet; dönmeyen de olur.",
		"risk": 0.52, "min": 3, "max": 4, "scrap": [140, 240], "parts": [3, 5], "gren": [1, 2], "meds": [1, 2], "recruit": 0.35, "from": 6},
}
const EXPEDITION_ORDER_0 := ["kadikoy", "liman", "numune", "karakol", "selimiye"]


## Ekip büyüklüğü ve rütbelere göre kişi başı yaralanma olasılığı.
static func expedition_risk(id: String, n: int, avg_rank: float) -> float:
	var e: Dictionary = EXPEDITIONS[id]
	return clampf(float(e["risk"]) * (1.2 - 0.12 * n) * (1.0 - 0.08 * avg_rank), 0.03, 0.9)
