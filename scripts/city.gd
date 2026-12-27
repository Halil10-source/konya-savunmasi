## Savunulan şehirler. Haydarpaşa'nın tabloları data.gd'dedir; burada öteki şehirlerin ondan ayrılan yanları yazar: harita klasörü,
## siper kademeleri, yükseltme metinleri, tren işleri, devler, özel geceler, hava, yağma yerleri. data.set_city() şehre girerken
## oyunun okuduğu tabloları bunlardan kurar. Yeni şehirde yalnız kaleye ait yükseltmeler (FORT) sıfırlanır; ekip, silahlar ve
## kahramanın becerileri trenle birlikte gelir.
extends RefCounted

## Şehre bağlı yükseltmeler: tren kalkınca geride kalır.
const FORT := ["siper", "tel", "gar", "mayin", "varil", "mg", "bombaatar", "havan", "mg_hasar", "mg_hiz", "agl_hasar", "agl_hiz"]
## Şehre bağlı durum: siperin canı, yoldaki izler, gece hâlleri
const STATE := ["bar_hp", "wire_hp", "scars", "expedition", "event", "mod", "final", "fork", "truck", "tram_glass", "mercy", "road"]

const CITIES := {
	"haydarpasa": {"front": "res://assets/scenes/front/", "back": "res://assets/scenes/back/", "fall": "HAYDARPAŞA DÜŞTÜ", "stage": [0, 1, 2, 3], "fort": 1,
		"hello": "Haydarpaşa Garı. Gece gelmeden siperi güçlendir.", "done": "TREN HAZIR. Son gece: Anadolu'ya kalkış.", "done2": "Tren hazır! Son gece Anadolu'ya kalkış.",
		"last": "Kazan basınçta, vagonlar bağlı. Son gece siperi tut; şafakta Anadolu'ya kalkıyoruz.",
		# havada görünen ışıldak huzmeleri: çıktığı yer, vurduğu yer (m), yarıçap, renk, güç
		"beams": [[Vector3(-2.85, -4.4, 5.2), Vector3(9.5, -1.0, 0), 3.4, Color(1.0, 0.9, 0.74), 0.2], [Vector3(-6.9, 5.6, 5.0), Vector3(7.5, 3.6, 0), 3.2, Color(0.86, 0.93, 1.0), 0.13]],
		# siste çevresini aydınlatan ışıklar: ekran yeri, yarıçap, güç, renk
		"fog_lamps": [[Vector2(-60, -262), 0.20, 0.34, Color(1.0, 0.86, 0.62)], [Vector2(330, 0), 0.52, 0.17, Color(0.94, 0.93, 0.86)],
			[Vector2(-262, -40), 0.16, 0.22, Color(0.9, 0.93, 1.0)], [Vector2(-98, -40), 0.17, 0.26, Color(1.0, 0.55, 0.22)]]},
	"eskisehir": {
		"front": "res://assets/scenes/eskisehir/", "back": "res://assets/scenes/back_eskisehir/", "fall": "ESKİŞEHİR DÜŞTÜ",
		"stage": [0, 1],                 # gar kademesi -> haritanın görünüşü
		"fort": 2,                       # tek onarım iki gar kademesi kadar korur
		"hello": "Eskişehir, lokomotif fabrikası. Siper sıfırdan kurulacak: gece gelmeden rampayı berkit.",
		"done": "LOKOMOTİF HAZIR. Son gece: Ankara'ya kalkış.", "done2": "Lokomotif hazır! Son gece Ankara'ya kalkış.",
		"last": "Kazan basınçta, makas Ankara'ya çevrildi. Son gece siperi tut; şafakta bozkıra çıkıyoruz.",
		"end": {"pic": "defter", "lines": "st_defter", "fx": "toz"},      # son geceden sonra, kalkıştan önce
		"gift": {"scrap": 280, "parts": 2},      # fabrikanın ambarında bulunanlar: ilk siper bununla kurulur
		"say": {
			"İKİ KİŞİ GARA KOŞUYOR! Peşlerindekileri indir.": "İKİ KİŞİ FABRİKAYA KOŞUYOR! Peşlerindekileri indir.",
			"BİRİ GARA KOŞUYOR! Geçide sağ varırsa sipere geçer.": "BİRİ FABRİKAYA KOŞUYOR! Geçide sağ varırsa sipere geçer.",
			"CADDENİN UCUNDA YARALILAR VAR. Geçide kadar koru: kapı onlara açılacak, ama zombiye de açık kalır!": "RAYLARIN UCUNDA YARALILAR VAR. Geçide kadar koru: kapı onlara açılacak, ama zombiye de açık kalır!",
			"Yaralı gruptan kimse gara ulaşamadı.": "Yaralı gruptan kimse fabrikaya ulaşamadı.",
			"Yaralı gruptan %d / %d kişi gara ulaştı: +%d hurda.": "Yaralı gruptan %d / %d kişi fabrikaya ulaştı: +%d hurda.",
			"%d KİŞİ GARDA   +%d hurda  +%d ilaç%s": "%d KİŞİ İÇERİDE   +%d hurda  +%d ilaç%s",
			"Dört kişi gara ulaşmaya çalışacak. Önlerini aç.": "Dört kişi fabrikaya ulaşmaya çalışacak. Önlerini aç.",
			"Telsiz: yaralı bir grup bu gece gara gelecek.": "Telsiz: yaralı bir grup bu gece fabrikaya gelecek.",
			"Seferciler yolda bir sağ kalan buldu: %s garda.": "Seferciler yolda bir sağ kalan buldu: %s fabrikada.",
			"Sabah %s garın kapısına geldi (%s).": "Sabah %s fabrikanın kapısına geldi (%s).",
			"Yatak hazır. Işığımızı gören biri bu gece gara koşabilir.": "Yatak hazır. Işığımızı gören biri bu gece fabrikaya koşabilir.",
			"Yatak: %d / %d. Boş yatak varken gece sokaktan biri gara koşar; geçide sağ varırsa ekibe katılır.": "Yatak: %d / %d. Boş yatak varken gece şehirden biri fabrikaya koşar; geçide sağ varırsa ekibe katılır.",
			"Ekipte kimse yok. Işığımızı gören sağ kalanlar gece gara koşar; geçide varan ekibe katılır.": "Ekipte kimse yok. Işığımızı gören sağ kalanlar gece fabrikaya koşar; geçide varan ekibe katılır.",
			"Gar binası: %s — %s": "Rampa: %s — %s",
		},
		# telsiz (radio.gd): Nazlı su kulesinde nöbette, Rıfat usta fabrikada, şef surlarda
		"radio": {"open": {1: "k1", 2: "k2", 3: "k3", 4: "k4", 5: "k5", 7: "k7"}, "final": "kfinal", "run": ["krun0", "krun1"], "perch": "kperch", "boss": ["kboss0", "kboss1"], "morning": ["km0", "km1", "km2"], "gar": ["FABRİKA", "THE WORKS"]},
		# ekibin sözleri (talk.gd): şehre uymayanların yerine
		"shout": {
			"ust": ["Vagonların önünden geliyorlar!", "Sola yükleniyorlar, ambar tarafı!", "Ambar tarafı kalabalık!"],
			"alt": ["Sağdan geliyorlar, depo tarafı!", "Döner köprünün oradan geliyorlar!", "Sağ kanat, sağ kanat!"],
			"orta": ["Raylardan geliyorlar, tam karşıdan!", "Ortadan yükleniyorlar!", "Avlu doldu! Ortaya ateş!"],
			"bos": ["Sessizlik. Hiç sevmem.", "Gözünüz raylarda olsun.", "b:Nefesinizi toplayın. Daha bitmedi.", "k:Bir ses duydum. Siz duydunuz mu?", "m:Biri çay demlesin bari.", "s:Cephaneyi sayın."],
			"boss_horn": ["Sırtındaki hoparlörlere ateş!", "Anonsçu bu! Bağırtmayın onu!"],
		},
		"chat": [
			["Şu kuleden bütün ova görünüyor.", "Bakma. Uyuyamazsın."], ["Bozkırda rüzgâr hiç mi durmaz?", "Durursa kork."],
			["Burada kaç lokomotif yapmışlar?", "Saymamışlar. Hepsi yürümüş."], ["Haydarpaşa'yı düşünüyor musun?", "Her gece. Işık yanıyordur."],
			["Tren kalkınca ilk ne yapacaksın?", "Uyuyacağım. Üç gün."], ["Kahvenin tadını unuttum.", "Nohuttan yapılanı bile özledim."],
			["Korkuyor musun?", "Her gece. Sen de kork."], ["Kaç şarjörün kaldı?", "Sana verecek kadar yok."], ["Sabah çorba var mı?", "Suyu var."],
			["Çöreğin üstüne haşhaş ekerlerdi burada.", "Sus. Karnım duyuyor."],
		],
		# gündüz üste söylenenler (back.gd): yalnız her şehre uyan genel sözler kalır, bunlar eklenir
		"day": {
			"talk": ["Bu fabrikanın duvarı bir metre. Boşuna burayı tutmamışlar.", "Haydarpaşa'nın ışığı söndü mü dersin?", "Ankara'ya kadar düz ova. Saklanacak yer yok.", "Leyla o defteri elinden bırakmıyor."],
			"tren": ["Bandajın kenarı törpülenecek.", "Burada her şeyin yedeği var, bulana.", "Bu tezgâh bizden yaşlı, hâlâ milim şaşmıyor."],
		},
		"beams": [[Vector3(-1.1, -7.55, 3.62), Vector3(9.5, -1.6, 0), 3.4, Color(1.0, 0.92, 0.78), 0.2], [Vector3(-7.8, 8.25, 5.25), Vector3(7.5, 4.0, 0), 3.0, Color(0.88, 0.94, 1.0), 0.14]],
		"fog_lamps": [[Vector2(-18, -294), 0.20, 0.34, Color(1.0, 0.88, 0.68)], [Vector2(384, -18), 0.52, 0.17, Color(0.94, 0.93, 0.86)],
			[Vector2(-330, 4), 0.17, 0.26, Color(0.9, 0.94, 1.0)], [Vector2(-111, -49), 0.17, 0.26, Color(1.0, 0.55, 0.22)]],
		"aisle": [-258.0, -44.0],        # rampada kapıdan siperlere giden yolun dönemeci (jeneratör ve sandıkların önünden)
		"foot": [-292.0, 212.0],         # kömür kulesinin merdiven dibi
		"hard": [7.0, 1.6, 17.0],        # zorluk: ilk gecenin karşılığı, gece başına artış, son gece
		"boss": {3: ["boss_rail"], 7: ["boss_stoker"], 10: ["boss"], 13: ["boss_rail"], 16: ["boss_stoker"]},
		"final": ["boss_rail", "boss_stoker"],
		"special": {2: "yarali", 5: "sisdev", 8: "yarali", 11: "sisdev", 14: "yarali"},
		"fog_boss": "boss",
		"weather": ["clear", "clear", "clear", "fog", "blackout", "rain", "clear", "snow", "clear", "storm"],
		"tiers": [
			{"id": "travers", "name": "Travers siper", "hp": 430.0, "desc": "Sökülmüş traversler, kesik raylar, teker takımları: elde ne varsa.", "snd": "tahta"},
			{"id": "kum", "name": "Kum torbası", "hp": 820.0, "desc": "Buğday çuvallarına doldurulmuş balast. Darbeyi emer, altından akar."},
			{"id": "vagon", "name": "Vagon sacı", "hp": 1500.0, "desc": "Ray kazıklara perçinlenmiş yük vagonu yanları. Fabrikanın en kalın sacı.", "snd": "celik"},
		],
		"gar": [
			{"name": "Açık rampa", "desc": "Çıplak beton, iki kum torbası öbeği."},
			{"name": "Tahkim edilmiş", "desc": "Sac siperlikler, tente, iskele yolu, ikinci projektör. +1 yatak, ekip %20 az hasar alır, siperde yavaş yavaş iyileşir."},
		],
		"up": {
			"kapasite": {"desc": "+1 yatak: gece şehirden fabrikaya koşan bir kişi daha ekibe katılabilir."},
			"bombaatar": {"desc": "Güney çukuruna otomatik bombaatar: rayların üstündeki kalabalığa seri bomba atar."},
			"siper": {"desc": "Travers yığını → kum torbası → vagon sacı.", "max": 2, "cost": [240, 520]},
			"tel": {"cost": [130, 260]},
			"gar": {"name": "Rampa tahkimatı", "desc": "Yükleme rampasını ve iki çukurun arasını sac, kum torbası ve projektörle berkitir. Haritada görünür.", "max": 1, "cost": [380], "parts": [2]},
			"mayin": {"desc": "Her gece rayların arasına 2 mayın daha gömülür."},
			"mg": {"desc": "Önce savaş vagonunun kasasına, sonra kazan halkasına otomatik ağır makineli: avluyu tarar.", "cost": [240, 380]},
			"havan": {"desc": "Kuzey çukuruna 82 mm havan: uzaktaki kalabalığın tepesine ağır bomba indirir. Yakına atamaz."},
		},
		"train_phases": [
			{"name": "Fabrika tezgâhı", "desc": "Yolda gevşeyen ne varsa sök, tornadan geçir, yerine tak."},
			{"name": "Ankara yolu", "desc": "Lokomotifi çevir, tenderi doldur, makası aç."},
		],
		"train_steps": [
			{"name": "Kazan muayenesi", "desc": "Yolda gevşeyen borular sökülür, fabrikanın tezgâhında yeniden sıkılır.", "cost": 260, "parts": 1, "days": 1},
			{"name": "Teker bandajları", "desc": "Aşınan bandajlar tornadan geçer: lokomotif bozkırda hız yapacak.", "cost": 340, "parts": 1, "days": 1},
			{"name": "Savaş vagonunun yayları", "desc": "Çatlak makaslar değişir; kasa artık sallanmadan ateş eder.", "cost": 420, "parts": 2, "days": 1},
			{"name": "Döner köprü", "desc": "Sıkışan dişli açılır. Lokomotif Ankara'ya ancak bu köprüde döner.", "cost": 500, "parts": 2, "days": 1},
			{"name": "Kömür ve su", "desc": "Rampadaki kömür kürekle tendere aktarılır, su kulesi onarılır.", "cost": 560, "parts": 1, "days": 1},
			{"name": "Ankara makası", "desc": "Paslı makas elle çevrilip takozlanır. Düdük çalınca son gece başlar.", "cost": 640, "parts": 3, "days": 1},
		],
		"per_phase": 3,
		"train_look": [0, 0, 1, 1, 2, 2, 2],      # biten iş sayısı -> üs sahnesindeki tren katmanı
		"trips": {
			"odunpazari": {"name": "Odunpazarı evleri", "desc": "Ahşap evlerin kilerleri: hurda, erişte, belki saklanan biri. Sokaklar dar, köşeler kör.",
				"risk": 0.18, "min": 1, "max": 2, "scrap": [80, 150], "parts": [0, 1], "gren": [0, 1], "meds": [0, 1], "recruit": 0.15, "from": 1},
			"cer": {"name": "Cer atölyesi ambarı", "desc": "Fabrikanın öbür ucu: raflar dolusu yatak, civata, boru. İçerisi zifiri karanlık.",
				"risk": 0.28, "min": 1, "max": 3, "scrap": [50, 110], "parts": [2, 4], "gren": [0, 0], "meds": [0, 0], "recruit": 0.08, "from": 1},
			"hastane": {"name": "Şehir hastanesi", "desc": "Acil kapısı içeriden zincirli. İlaç dolabı ikinci katta.",
				"risk": 0.32, "min": 2, "max": 3, "scrap": [30, 80], "parts": [0, 1], "gren": [0, 0], "meds": [2, 4], "recruit": 0.3, "from": 2},
			"us": {"name": "Hava üssü", "desc": "Boş hangarlar, kapalı cephanelik. Nöbetçiler hâlâ üniformalı.",
				"risk": 0.42, "min": 2, "max": 3, "scrap": [110, 200], "parts": [1, 3], "gren": [2, 4], "meds": [0, 1], "recruit": 0.2, "from": 3},
			"seker": {"name": "Şeker fabrikası", "desc": "Kazan dairesi, vinçler, silolar. En büyük ganimet; en derin karanlık.",
				"risk": 0.52, "min": 3, "max": 4, "scrap": [190, 320], "parts": [3, 5], "gren": [1, 2], "meds": [1, 2], "recruit": 0.35, "from": 4},
		},
	},
}
