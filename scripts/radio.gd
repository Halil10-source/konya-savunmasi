## Telsiz konuşmaları: her gecenin başında hikâyeden bir parça. Kız Kulesi'ndeki gözcü (Nazlı) sokağı ve denizi görür,
## Gebze'deki yol ekibi (Rıfat usta) rayları açar, Eskişehir güvenli bölgedir. Tren hazırlandıkça hat uzar.
extends RefCounted

const K := "KIZ KULESİ"
const G := "GEBZE"
const E := "ESKİŞEHİR"
const H := "HAYDARPAŞA"

const NIGHTS := {
	1: [[K, "Haydarpaşa, sesimi alıyor musunuz? Ben Nazlı. Kız Kulesi'ndeyim, yalnızım."], [H, "Alıyoruz Nazlı. Garda bir avuç insanız."], [K, "Caddede kıpırdayan bir şeyler var. Işıklarınızı görmüşler."]],
	2: [[K, "Dün gece silah seslerinizi saydım. Sabah kesilince korktum."], [H, "Kesildi çünkü bitti. Bu gece ne görüyorsun?"], [K, "Koşanlar var. Ötekilere benzemiyorlar."]],
	3: [[G, "Haydarpaşa, burası Gebze. Yol ekibinden Rıfat. Hâlâ orada tren var mı?"], [H, "Bir hurda yığını var usta. Tren olacak."], [G, "Siz onu yürütün, ben rayı açarım."]],
	4: [[K, "Tramvaya yaklaşmayın. Dürbünle baktım, camları içeriden buğulu."], [H, "İçinde kaç kişi var?"], [K, "Kişi yok, Haydarpaşa."]],
	5: [[K, "Yer sallandı az önce. Deprem değil. Bir şey yürüyor."], [H, "Ne kadar büyük?"], [K, "Sokak lambası beline geliyor."]],
	6: [[K, "Caddenin ucunda dört kişi gördüm. Yürüyorlar ama insan gibi."], [H, "Kapıyı açık tutacağız."], [K, "Birinin kucağında çocuk var. Ne olur dikkat edin."]],
	7: [[G, "Pendik'e kadar ray temiz. Yalnız ateşçimiz kayıp, kazanı da yok."], [H, "Kaç kişi kaldınız usta?"], [G, "Dün beştik. Caddenizde duman görürseniz, odur."]],
	8: [[K, "Çevre yolundan bir motor sesi geliyor. Direksiyonunda kimse yok gibi."], [H, "Bize doğru mu?"], [K, "Yokuş aşağı size doğru."]],
	9: [[E, "Burası Eskişehir. Duyan varsa: surların içindeyiz. Ekmek var, hekim var."], [H, "Eskişehir! Burası Haydarpaşa. Trenle geleceğiz."], [E, "Haydarpaşa mı? Orası düştü sanıyorduk."]],
	10: [[G, "Bizim ustabaşı dün gece döndü. Dönen o değildi. Çekici hâlâ elinde."], [H, "Hangi yöne gitti?"], [G, "Rayı izliyor. Size geliyor."]],
	11: [[K, "Sis bastı, sizi göremiyorum. Ama ayak seslerini duyuyorum."], [H, "Kaç tane?"], [K, "Bir tane. Çok ağır basıyor."]],
	12: [[K, "Rıhtımdaki büyük vinç boş. Kancası da yok yerinde."], [H, "Biri mi söktü?"], [K, "Bir şey sürüklüyor caddede. Demir sesi."], [G, "İzmit köprüsü ayakta bu arada. Siz oraya bakın, ben buraya."]],
	13: [[K, "Yine gelenler var. Işığınızı görmüşler, size güveniyorlar."], [H, "Biz de sana güveniyoruz Nazlı. Yolu söyle onlara."]],
	14: [[K, "O tramvay yine doldu. Karanlık olan her yere giriyorlar."], [H, "Camlar kırılmadan yakarız."]],
	15: [[K, "Su kabarcıklanıyor rıhtımın dibinde. Eski dalgıçlardan biri olmalı."], [H, "Denizden mi çıkıyor?"], [K, "Pirinç başlığı ay ışığında parlıyor."]],
	16: [[K, "Bir motor sesi daha. Bu kez sizi uyarmak için sabaha kadar uyumadım."], [H, "Sen ne zaman uyuyorsun?"], [K, "Tren kalkınca."]],
	17: [[E, "Peronu temizledik. İstasyon şefi her akşam lambayı yakıyor."], [H, "Söyle ona, yağı idareli kullansın. Geliyoruz."], [K, "Haydarpaşa... Hattın dışında biri anons yapıyor. Bu sizden değil."]],
	18: [[K, "Sis yine çöktü. Bu gece konuşmayın, dinleyin."], [H, "Anlaşıldı. Telsiz sessiz."]],
	19: [[K, "Son bir grup daha gördüm. Arkalarından caddede ışık kalmadı."], [H, "Hepsine yer var trende."]],
	20: [[G, "Hat Eskişehir'e kadar açık! Duyuyor musunuz? Açık!"], [H, "Duyduk usta. Trene seni almaya geleceğiz."], [G, "Peronda bekliyorum. Çayım da var."]],
}

const FINAL := [[H, "Burası Haydarpaşa. Kazan yandı. Şafakta kalkıyoruz."], [E, "Lambayı yaktık. Bütün şehir ayakta sizi bekliyor."], [K, "Ben de ışıkları görüyorum. Beni almadan gitmeyin."], [H, "Sandal rıhtımda Nazlı. Sensiz kalkmaz bu tren."]]

const LATER := [
	[[K, "Bu gece karşı yaka karanlık. Orada da ışık kalmadı."], [H, "Bizde var. Bizimkine bak."]],
	[[E, "Buraya her gün birkaç kişi yürüyerek geliyor. Hepsi treni soruyor."], [H, "Bizim siperi soran da var, caddede."]],
	[[G, "Rayları yağladım. İnsan bekleyince iş çıkarıyor kendine."], [H, "Bekle usta. Az kaldı."]],
	[[K, "Kalabalık geliyor. Saymayı bıraktım."], [H, "Biz sayarız. Tek tek."]],
	[[K, "Martılar geri döndü bugün. İyi işaret mi sizce?"], [H, "Biz iyi sayalım."]],
	[[E, "Çocuklar tren resmi çiziyor. Üstünde Haydarpaşa yazıyor."], [H, "Söyle, boyası biraz dökük gelecek."]],
]

const BOSS := [
	[[K, "Haydarpaşa, o şey caddeye girdi! Bütün ateşi ona verin!"]],
	[[K, "Onu gördüm. Durmuyor, hiçbir şeye bakmadan size yürüyor."]],
]

## Bölge devleri sahaya girince (scripts/giants.gd).
const GIANT := {
	"boss_stoker": [[[G, "O sizin ateşçi. Dün kazan dairesinden çıkmış, sırtındaki hâlâ yanıyor."], [H, "Ocağı açarsa içine sıkarız."]]],
	"boss_hook": [[[K, "Rıhtımdaki vinççi bu. Kancasını sürüklüyor, sesi buraya kadar geliyor."], [H, "Sipere takmasına izin vermeyiz."]]],
	"boss_horn": [[[K, "Hoparlörlerden bir ses... Eski anonsları tekrarlıyor. Yerdekiler ona dönüyor."], [H, "Yayını keselim öyleyse."]]],
}

const MORNING := [
	[[K, "Silahlar sustu. Haydarpaşa? Ses verin."], [H, "Buradayız Nazlı. Sabah oldu."]],
	[[K, "Güneş doğuyor. Siz de görüyor musunuz?"], [H, "Görüyoruz."]],
	[[G, "Sabahı gördünüz demek. Ben rayın başındayım, siz trenin."]],
	[[K, "Işığınız hâlâ yanıyor. Uyuyabilirim artık."]],
	[[E, "Haydarpaşa, bir geceyi daha yazdık deftere."], [H, "Yaz. Sayfa bitmeden geliriz."]],
]


## Sonsuz savunma: tren yolda, garda kalanlarla konuşur (her ikinci dalgada).
const T := "TREN"
const ENDLESS := [
	[[T, "Haydarpaşa, Pendik'i geçtik. Orada kalan var mı?"], [H, "Biz kaldık. Kapıyı arkanızdan tutuyoruz."], [T, "Yol açılınca döneceğiz. Dayanın."]],
	[[T, "İzmit'teyiz. Köprü tuttu. Arkamıza bakıyoruz, ışık göremiyoruz."], [H, "Işık burada. Daha sönmedi."]],
	[[E, "Haydarpaşa, tren perona girdi. Üç yüz kişi indi."], [H, "Güzel. Biz biraz daha buradayız."]],
	[[T, "Siper duruyor mu?"], [H, "Duruyor. Önünde yer kalmadı."]],
	[[E, "Defteri açık tutuyoruz. Kaç oldu?"], [H, "Saymayı bıraktık. Siz devam edin."]],
	[[T, "Kazanı soğutmadık. Ray açılırsa geri geleceğiz."], [H, "Acele etmeyin. Kapı sağlam."]],
	[[E, "Çocuklar soruyor, garda kalanlar kim diye."], [H, "Kapıyı kapatanlar, de."]],
]


static func endless(w: int) -> Array:
	return ENDLESS[(w / 2) % ENDLESS.size()] if w % 2 == 1 else []


static func opening(n: int, special: String, final: bool) -> Array:
	if final:
		return FINAL
	if NIGHTS.has(n):
		return NIGHTS[n]
	if special != "":
		return []
	return LATER[n % LATER.size()]


static func pick(a: Array, rng: RandomNumberGenerator) -> Array:
	return a[rng.randi() % a.size()]
