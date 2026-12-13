## Oyun verisi: düşman tipleri, gece dalgaları, yükseltmeler ve fiyatlar.
extends RefCounted

const M := 40.0   # metre başına piksel (sahne json'u ile aynı)

const ZOMBIES := {
	"walker": {"sheets": ["walker", "walker2", "walker3", "walker4"], "hp": 70.0, "speed": 0.8, "dmg": 9.0, "rate": 1.25, "reward": 3, "r": 0.32, "mass": 1.0},
	"runner": {"sheets": ["runner"], "hp": 45.0, "speed": 2.3, "dmg": 6.0, "rate": 0.8, "reward": 4, "r": 0.3, "mass": 0.8},
	"brute": {"sheets": ["brute"], "hp": 420.0, "speed": 0.6, "dmg": 34.0, "rate": 1.7, "reward": 16, "r": 0.5, "mass": 3.0},
	"boss": {"sheets": ["boss"], "hp": 3000.0, "speed": 0.55, "dmg": 80.0, "rate": 2.0, "reward": 140, "r": 0.85, "mass": 12.0},
}

# siper kademeleri: ad, segment canı, açıklama
const TIERS := [
	{"id": "hurda", "name": "Hurda siper", "hp": 160.0, "desc": "Lastik, kalas, kapı, sac: eldeki ne varsa."},
	{"id": "tahta", "name": "Tahta perde", "hp": 320.0, "desc": "Kazıklara çakılmış kalaslar, dipte lastik ve torba."},
	{"id": "kum", "name": "Kum torbası", "hp": 560.0, "desc": "Beş sıra kum torbası; kurşunu ve dişi durdurur."},
	{"id": "beton", "name": "Beton bariyer", "hp": 900.0, "desc": "New Jersey bariyerleri, üstünde torbalar."},
	{"id": "celik", "name": "Çelik levha", "hp": 1400.0, "desc": "Perçinli çelik levhalar, önünde kirpi engeli."},
]

const HERO := {"dmg": 24.0, "rate": 5.0, "mag": 30, "reload": 2.2, "hp": 220.0, "range": 26.0}
const SURVIVOR := {"dmg": 14.0, "rate": 1.4, "acc": 0.55, "hp": 100.0, "range": 20.0}
const MG := {"dmg": 16.0, "rate": 8.0, "acc": 0.55, "range": 26.0}
const AGL := {"dmg": 95.0, "rate": 0.55, "radius": 1.9, "range": 24.0}

## Yükseltmeler: bina, ad, açıklama, en fazla seviye, fiyatlar (her seviye)
const UPGRADES := {
	# atölye: silah
	"silah_hasar": {"b": "atolye", "g": "Silah", "name": "Namlu ve mermi", "desc": "Kahramanın tüfeği +%18 hasar.", "max": 6, "cost": [40, 70, 115, 180, 270, 400]},
	"silah_hiz": {"b": "atolye", "g": "Silah", "name": "Tetik mekanizması", "desc": "Atış hızı +%14.", "max": 5, "cost": [50, 90, 150, 240, 360]},
	"sarjor": {"b": "atolye", "g": "Silah", "name": "Geniş şarjör", "desc": "Şarjör +10 mermi, değiştirme %10 daha hızlı.", "max": 4, "cost": [45, 85, 150, 250]},
	# atölye: vuruş etkileri
	"kritik": {"b": "atolye", "g": "Vuruş", "name": "Kritik vuruş", "desc": "%7 şansla 2.5 kat hasar (kafa vuruşu).", "max": 4, "cost": [60, 110, 180, 280]},
	"delici": {"b": "atolye", "g": "Vuruş", "name": "Delici mermi", "desc": "Mermi bir zombiyi daha deler geçer.", "max": 3, "cost": [90, 180, 320]},
	"seri": {"b": "atolye", "g": "Vuruş", "name": "Seri vuruş", "desc": "Arka arkaya her isabet +%5 hasar (8 yığına kadar, seviye başı).", "max": 3, "cost": [80, 160, 300]},
	"yanici": {"b": "atolye", "g": "Vuruş", "name": "Yanıcı mermi", "desc": "%12 şansla tutuşturur: saniyede 12 yanık hasarı.", "max": 3, "cost": [100, 190, 330]},
	"patlayici": {"b": "atolye", "g": "Vuruş", "name": "Patlayıcı mermi", "desc": "Her 10. mermi küçük bir patlama yapar.", "max": 3, "cost": [140, 260, 420]},
	# atölye: savunma
	"siper": {"b": "atolye", "g": "Savunma", "name": "Siper kademesi", "desc": "Hurda → tahta → kum torbası → beton → çelik.", "max": 4, "cost": [80, 190, 360, 620]},
	"tel": {"b": "atolye", "g": "Savunma", "name": "Dikenli tel", "desc": "Siperin önüne concertina tel: yavaşlatır, keser.", "max": 2, "cost": [110, 240]},
	"mayin": {"b": "atolye", "g": "Tuzak", "name": "Mayın", "desc": "Her gece meydana 2 mayın daha gömülür.", "max": 3, "cost": [90, 170, 280]},
	"varil": {"b": "atolye", "g": "Tuzak", "name": "Patlayıcı varil", "desc": "Vurulunca patlayan yakıt varilleri (gece başı 2).", "max": 2, "cost": [70, 150]},
	"mg": {"b": "atolye", "g": "Otomatik", "name": "Makineli tüfek yuvası", "desc": "Terasın uçlarındaki yuvalara otomatik ağır makineli: meydanı tarar.", "max": 2, "cost": [220, 380]},
	"bombaatar": {"b": "atolye", "g": "Otomatik", "name": "Bomba atar çukuru", "desc": "Kapının iki yanındaki çukurlara otomatik bomba atar: kalabalığa el bombası yağdırır.", "max": 2, "cost": [300, 480]},
	"mg_hasar": {"b": "atolye", "g": "Otomatik", "need": "mg", "name": "Makineli: zırh delici mermi", "desc": "Makineli tüfek hasarı +%20, isabet +%8.", "max": 3, "cost": [160, 260, 400]},
	"mg_hiz": {"b": "atolye", "g": "Otomatik", "need": "mg", "name": "Makineli: soğutma ve uzun şerit", "desc": "Atış hızı +%15, seri başına +2 mermi, nişancı +%25 hızlı döner.", "max": 3, "cost": [150, 240, 380]},
	"agl_hasar": {"b": "atolye", "g": "Otomatik", "need": "bombaatar", "name": "Bomba atar: yüksek patlayıcı", "desc": "Bomba hasarı +%20, patlama alanı +%12.", "max": 3, "cost": [180, 300, 460]},
	"agl_hiz": {"b": "atolye", "g": "Otomatik", "need": "bombaatar", "name": "Bomba atar: hızlı besleme", "desc": "Atış hızı +%18, menzil +2 m.", "max": 2, "cost": [220, 380]},
	"el_bombasi": {"b": "atolye", "g": "Beceri", "name": "El bombası", "desc": "Gece başına +1 el bombası.", "max": 3, "cost": [60, 120, 200]},
	"molotof": {"b": "atolye", "g": "Beceri", "name": "Molotof", "desc": "Gece başına +1 molotof: alev halısı.", "max": 3, "cost": [60, 120, 200]},
	# koğuş
	"kapasite": {"b": "kogus", "g": "Koğuş", "name": "Yatak ve erzak", "desc": "+1 kişi kapasitesi (mevziye bir adam daha).", "max": 6, "cost": [50, 90, 140, 210, 300, 420]},
	"egitim": {"b": "kogus", "g": "Koğuş", "name": "Atış eğitimi", "desc": "Adamların isabeti ve hasarı +%15.", "max": 4, "cost": [70, 130, 220, 340]},
	"zirh": {"b": "kogus", "g": "Koğuş", "name": "Yelek ve kask", "desc": "Adamların canı +%25.", "max": 3, "cost": [80, 160, 280]},
	# revir
	"can": {"b": "revir", "g": "Revir", "name": "Sahra cerrahisi", "desc": "Kahramanın canı +%20, gece başında tam can.", "max": 4, "cost": [60, 120, 200, 320]},
	"tedavi": {"b": "revir", "g": "Revir", "name": "Yaralı bakımı", "desc": "Düşen adamların %30'u ertesi gün iyileşir.", "max": 3, "cost": [90, 170, 280]},
	# depo
	"malzeme": {"b": "depo", "g": "Depo", "name": "Ayıklama tezgâhı", "desc": "Toplanan malzeme +%15.", "max": 4, "cost": [70, 140, 240, 380]},
	"cephane": {"b": "depo", "g": "Depo", "name": "Cephane sandıkları", "desc": "Adamların atış hızı +%12.", "max": 3, "cost": [80, 160, 280]},
	# lokomotif
	"lokomotif": {"b": "lokomotif", "g": "Lokomotif", "name": "Lokomotif onarımı", "desc": "Kazan, ocak, biyel, fren, kömür. Beşi bitince son tren kalkar.", "max": 5, "cost": [250, 450, 750, 1100, 1600]},
}

const BUILDINGS := {
	"atolye": {"name": "Atölye", "desc": "Silah, mermi, siper ve tuzak işleri burada yapılır."},
	"kogus": {"name": "Koğuş", "desc": "Hayatta kalanların yattığı yolcu vagonu."},
	"revir": {"name": "Revir", "desc": "Yaralılar ve sahra cerrahisi."},
	"depo": {"name": "Depo", "desc": "Toplanan hurda, cephane ve erzak."},
	"lokomotif": {"name": "Lokomotif", "desc": "Tamir edilirse Anadolu'ya son tren kalkacak."},
}

const STAGE_NAMES := ["Kazan", "Ocak", "Biyel kolları", "Frenler", "Kömür ve su"]


## Gecenin düşman listesi: [tip, gecikme] çiftleri (dalga dalga).
static func night_plan(n: int, rng: RandomNumberGenerator) -> Array:
	var plan := []
	var waves := 3 if n < 4 else 4
	var total := 16 + n * 7
	var t := 2.0
	for w in waves:
		var cnt := int(total / waves * (0.8 + 0.2 * w))
		var gap := maxf(0.35, 1.6 - n * 0.09 - w * 0.12)
		for i in cnt:
			var kind := "walker"
			var r := rng.randf()
			if n >= 2 and r < minf(0.32, 0.1 + n * 0.025):
				kind = "runner"
			elif n >= 3 and r > 1.0 - minf(0.14, 0.03 + n * 0.012):
				kind = "brute"
			plan.append([kind, t])
			t += gap * rng.randf_range(0.5, 1.5)
		if n % 5 == 0 and w == waves - 1:
			plan.append(["boss", t + 2.0])
		t += 9.0
	return plan


static func cost_of(id: String, level: int) -> int:
	var u: Dictionary = UPGRADES[id]
	if level >= u["max"]:
		return -1
	return int(u["cost"][level])
