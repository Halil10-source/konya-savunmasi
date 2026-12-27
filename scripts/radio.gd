## Telsiz konuşmaları. Kız Kulesi'ndeki gözcü (Nazlı) sokağı ve denizi görür, Gebze'deki yol ekibi (Rıfat usta) rayları
## açar, Eskişehir güvenli bölgedir. Ara ara uzak şehirlerden de ses gelir. Telsiz her gece konuşmaz: hikâyenin dönüm
## gecelerinde ve yeni bir tehlikeden önce açılır, öteki gecelerin bir kısmında kısa bir haber duyulur.
## Her satır: [konuşan, Türkçe, İngilizce]. Ses dosyası: assets/voice/<dil>/<konuşma>_<sıra>.ogg (tools/gen_voice.py).
extends RefCounted

const K := "kiz"
const G := "gebze"
const E := "eskisehir"
const H := "gar"
const T := "tren"

## Konuşanın ekrandaki adı
const WHO := {
	"kiz": ["KIZ KULESİ", "MAIDEN'S TOWER"], "gebze": ["GEBZE", "GEBZE"], "eskisehir": ["ESKİŞEHİR", "ESKİŞEHİR"],
	"gar": ["HAYDARPAŞA", "HAYDARPAŞA"], "tren": ["TREN", "THE TRAIN"],
	"trabzon": ["TRABZON", "TRABZON"], "bodrum": ["BODRUM", "BODRUM"], "izmir": ["İZMİR", "İZMİR"], "ankara": ["ANKARA", "ANKARA"],
	"konya": ["KONYA", "KONYA"], "canakkale": ["ÇANAKKALE", "ÇANAKKALE"], "erzurum": ["ERZURUM", "ERZURUM"], "antalya": ["ANTALYA", "ANTALYA"],
	"van": ["VAN", "VAN"], "mersin": ["MERSİN", "MERSİN"], "zonguldak": ["ZONGULDAK", "ZONGULDAK"], "sinop": ["SİNOP", "SİNOP"],
	"kars": ["KARS", "KARS"], "edirne": ["EDİRNE", "EDİRNE"],
	"su": ["SU KULESİ", "WATER TOWER"], "usta": ["RIFAT USTA", "RIFAT"], "sef": ["ESKİŞEHİR", "ESKİŞEHİR"], "leyla": ["DR. LEYLA", "DR. LEYLA"],
}

const CONV := {
	# --- gecenin başı: yalnız dönüm geceleri
	"n1": [[K, "Haydarpaşa, sesimi alan var mı? Ben Nazlı. Kız Kulesi'ndeyim, yalnızım.", "Haydarpaşa, does anyone read me? This is Nazlı. I'm on the Maiden's Tower. Alone."],
		[H, "Alıyorum Nazlı. Ben de yalnızım. Garın terasındayım.", "I read you, Nazlı. I'm alone too. Up on the station terrace."],
		[K, "Caddede kıpırdayan bir şeyler var. Işığını görmüşler.", "Something is moving on the avenue. They've seen your light."]],
	"n3": [[G, "Haydarpaşa, burası Gebze. Yol ekibinden Rıfat. Hâlâ orada tren var mı?", "Haydarpaşa, this is Gebze. Rıfat, track crew. Is there still a train over there?"],
		[H, "Bir hurda yığını var usta. Tren olacak.", "There's a heap of scrap, chief. It's going to be a train."],
		[G, "Siz onu yürütün, ben rayı açarım.", "You get it rolling. I'll clear the line."]],
	"n5": [[K, "Yer sallandı az önce. Deprem değil. Bir şey yürüyor.", "The ground just shook. Not an earthquake. Something is walking."],
		[H, "Ne kadar büyük?", "How big?"],
		[K, "Sokak lambası beline geliyor.", "The street lamps come up to its waist."]],
	"n6": [[K, "Caddenin ucunda dört kişi gördüm. Yürüyorlar ama insan gibi.", "I can see four people at the end of the avenue. They walk, but they walk like people."],
		[H, "Kapıyı onlara açacağız.", "We'll open the gate for them."],
		[K, "Birinin kucağında çocuk var. Ne olur dikkat edin.", "One of them is carrying a child. Please be careful."]],
	"n8": [[K, "Çevre yolundan bir motor sesi geliyor. Direksiyonunda kimse yok gibi.", "I hear an engine on the ring road. I don't think anyone is at the wheel."],
		[H, "Bize doğru mu?", "Coming our way?"],
		[K, "Yokuş aşağı, size doğru.", "Downhill. Straight at you."]],
	"n9": [[E, "Burası Eskişehir. Duyan varsa: surların içindeyiz. Ekmek var, hekim var.", "This is Eskişehir. If anyone can hear: we are inside the walls. We have bread. We have a doctor."],
		[H, "Eskişehir! Burası Haydarpaşa. Trenle geleceğiz.", "Eskişehir! This is Haydarpaşa. We're coming by train."],
		[E, "Haydarpaşa mı? Orası düştü sanıyorduk.", "Haydarpaşa? We thought you had fallen."]],
	"n11": [[K, "Sis bastı, sizi göremiyorum. Ama ayak seslerini duyuyorum.", "The fog is in. I can't see you. But I can hear footsteps."],
		[H, "Kaç tane?", "How many?"],
		[K, "Bir tane. Çok ağır basıyor.", "One. It treads very heavily."]],
	"n12": [[K, "Rıhtımdaki büyük vinç boş. Kancası da yok yerinde.", "The big crane on the quay is empty. Its hook is gone too."],
		[H, "Biri mi söktü?", "Someone took it off?"],
		[K, "Bir şey sürüklüyor caddede. Demir sesi.", "Something is dragging it up the avenue. I hear iron."]],
	"n15": [[K, "Su kabarcıklanıyor rıhtımın dibinde. Eski dalgıçlardan biri olmalı.", "The water is bubbling under the quay. It must be one of the old divers."],
		[H, "Denizden mi çıkıyor?", "Coming out of the sea?"],
		[K, "Pirinç başlığı ay ışığında parlıyor.", "His brass helmet is shining in the moonlight."]],
	"n17": [[E, "Peronu temizledik. İstasyon şefi her akşam lambayı yakıyor.", "We've cleared the platform. The stationmaster lights the lamp every evening."],
		[H, "Söyle ona, yağı idareli kullansın. Geliyoruz.", "Tell him to go easy on the oil. We're coming."],
		[K, "Haydarpaşa... Hattın dışında biri anons yapıyor. Bu sizden değil.", "Haydarpaşa... Someone off the line is making announcements. That isn't one of yours."]],
	"n20": [[G, "Hat Eskişehir'e kadar açık! Duyuyor musunuz? Açık!", "The line is open all the way to Eskişehir! Do you hear me? Open!"],
		[H, "Duyduk usta. Trene seni almaya geleceğiz.", "We hear you, chief. We're coming to put you on that train."],
		[G, "Peronda bekliyorum. Çayım da var.", "I'll be on the platform. I've got tea, too."]],
	"final": [[H, "Burası Haydarpaşa. Kazan yandı. Şafakta kalkıyoruz.", "This is Haydarpaşa. The boiler is lit. We leave at dawn."],
		[E, "Lambayı yaktık. Bütün şehir ayakta sizi bekliyor.", "The lamp is lit. The whole city is up, waiting for you."],
		[K, "Ben de ışıkları görüyorum. Beni almadan gitmeyin.", "I can see your lights. Don't leave without me."],
		[H, "Sandal rıhtımda Nazlı. Sensiz kalkmaz bu tren.", "The rowboat is at the quay, Nazlı. This train doesn't leave without you."]],
	# --- Eskişehir: Nazlı su kulesinde nöbette, Rıfat usta lokomotif fabrikasında
	"k1": [["sef", "Rampa sizin. Siperden geriye birkaç travers kaldı, gerisini siz kuracaksınız.", "The loading ramp is yours. All that's left of the wall is a few sleepers. The rest you'll have to build."],
		[H, "Nazlı, neredesin?", "Nazlı, where are you?"],
		["su", "Su kulesinin tepesinde. Burada deniz yok ama yol iyi görünüyor.", "Up on the water tower. There's no sea here, but I've got a good view of the line."]],
	"k2": [["su", "Rayların ucunda dört kişi var. Fener sallıyorlar.", "There are four people at the end of the rails. They're waving a lantern."],
		["sef", "Surlardan kaçanlar onlar. Ne olur kapıyı açın.", "They're from the walls. Please, open the gate for them."],
		[H, "Açarız. Siz kulede kalın.", "We will. Stay up on the tower."]],
	"k3": [["usta", "Manevra sahasından ses geliyor. Biri vagon itiyor sanki.", "There's a noise from the marshalling yard. Like someone pushing a wagon."],
		[H, "Kaç kişi?", "How many of them?"],
		["usta", "Bir kişi. Vagonu tek başına itiyor.", "One. He's pushing it on his own."]],
	"k4": [["leyla", "Defterin yarısını çözdüm. Yüz yıl önce de raylardan yayılmış.", "I've worked through half the ledger. A hundred years ago it travelled by rail, too."],
		[H, "Nasıl durdurmuşlar?", "How did they stop it?"],
		["leyla", "O sayfalar yapışmış, ayırmaya çalışıyorum. Bana birkaç gece daha verin.", "Those pages are stuck together. I'm trying to part them. Give me a few more nights."]],
	"k5": [["su", "Porsuk'tan sis kalktı. Kulenin altını göremiyorum.", "There's fog coming up off the river. I can't see the foot of the tower."],
		[H, "Dinle öyleyse.", "Then listen."],
		["su", "Dinliyorum. Merdiven titriyor.", "I am listening. The ladder is shaking."]],
	"k7": [["usta", "Dökümhanenin ocağı yanıyor. Biz yakmadık.", "The foundry furnace is burning. We didn't light it."],
		[H, "Başında kimse var mı?", "Is anyone standing by it?"],
		["usta", "Vardı. Şimdi size doğru yürüyor, sırtı kor gibi.", "There was. Now he's walking your way, and his back is glowing."]],
	"kfinal": [["sef", "Makas Ankara'ya çevrildi. Döndüğünüzde bu kapıyı açık bulacaksınız.", "The points are set for Ankara. When you come back, you'll find this gate open."],
		["usta", "Kazan basınçta. Şafakta düdük benden.", "The boiler is up to pressure. The whistle at dawn is mine."],
		["su", "Kuleden iniyorum. Dün geceden kalabalıklar, haberiniz olsun.", "I'm coming down from the tower. There are more of them than last night, just so you know."],
		[H, "Vagonda yerin hazır Nazlı.", "Your seat on the wagon is ready, Nazlı."]],
	"krun0": [["su", "Rayların üstünde biri koşuyor. İnsan bu, ateş ederken dikkat edin!", "Someone is running along the rails. It's a person! Watch your fire!"]],
	"krun1": [["sef", "Şehirden biri kopup size geliyor. Kapıyı hazır tutun.", "Someone has broken out of the town and is coming your way. Have the gate ready."]],
	"kperch": [["su", "Damda bir nişancı var, sabahtan beri onu izliyorum. Size iniyor. Kömür kulesini ona verin.", "There's a marksman on the roof. I've been watching since morning. They're coming down to you. Give them the coal tower."]],
	"kboss0": [["su", "Rayların ucundan girdi! Bütün ateşi ona verin!", "It's in, at the end of the rails! Put everything you have on it!"]],
	"kboss1": [["su", "Vagonları kenara itiyor. Durmuyor, size geliyor.", "It's shoving the wagons aside. It isn't stopping. It's coming for you."]],
	"km0": [["su", "Silahlar sustu. Herkes ayakta mı?", "The guns have stopped. Is everyone still standing?"], [H, "Ayaktayız Nazlı. İn aşağı, çay var.", "We're standing, Nazlı. Come down. There's tea."]],
	"km1": [["sef", "Eskişehir bir sabah daha gördü. Sağ olun.", "Eskişehir has seen another morning. Thank you."]],
	"km2": [["usta", "Duvar tuttu demek. Ben de kazanın başına dönüyorum.", "So the wall held. I'm going back to the boiler, then."]],
	# --- gara koşan biri
	"run0": [[K, "Haydarpaşa, caddede biri koşuyor. Kolunu sallıyor, insan bu! Ateş ederken dikkat et.", "Haydarpaşa, someone is running down the avenue. They're waving. It's a person! Watch your fire."]],
	"run1": [[K, "Işığınızı görüp yola çıkan biri var. Peşinde kalabalık da var.", "Someone saw your light and made a run for it. So did the crowd behind them."]],
	"run2": [[K, "Dükkânların önünden biri koşuyor. Kapıyı hazır tutun.", "Someone is running past the shops. Have the gate ready."]],
	"perch": [[K, "Damlarda gördüğüm o nişancı size iniyor. Tüfeği sırtında. Vurmayın, işinize yarar.", "That marksman I saw on the rooftops is coming down to you. Rifle on the back. Don't shoot, you'll want this one."]],
	# --- devler
	"boss0": [[K, "Haydarpaşa, o şey caddeye girdi! Bütün ateşi ona verin!", "Haydarpaşa, that thing is on the avenue! Put everything you have on it!"]],
	"boss1": [[K, "Onu gördüm. Durmuyor, hiçbir şeye bakmadan size yürüyor.", "I see it. It isn't stopping. It's walking straight at you."]],
	"boss_stoker": [[G, "O sizin ateşçi. Dün kazan dairesinden çıkmış, sırtındaki hâlâ yanıyor.", "That's your stoker. He walked out of the boiler room yesterday, and the thing on his back is still burning."],
		[H, "Ocağı açarsa içine sıkarız.", "If he opens the firebox, we shoot into it."]],
	"boss_hook": [[K, "Rıhtımdaki vinççi bu. Kancasını sürüklüyor, sesi buraya kadar geliyor.", "That's the crane man from the quay. He's dragging his hook. I can hear it from here."],
		[H, "Sipere takmasına izin vermeyiz.", "We won't let him sink it into the wall."]],
	"boss_horn": [[K, "Hoparlörlerden bir ses... Eski anonsları tekrarlıyor. Yerdekiler ona dönüyor.", "A voice from the loudspeakers... It's repeating the old announcements. The ones on the ground are turning to it."],
		[H, "Yayını keselim öyleyse.", "Then let's cut the broadcast."]],
	# --- sabah
	"m0": [[K, "Silahlar sustu. Haydarpaşa? Ses verin.", "The guns have stopped. Haydarpaşa? Say something."], [H, "Buradayız Nazlı. Sabah oldu.", "We're here, Nazlı. It's morning."]],
	"m1": [[K, "Güneş doğuyor. Siz de görüyor musunuz?", "The sun is coming up. Can you see it too?"], [H, "Görüyoruz.", "We see it."]],
	"m2": [[G, "Sabahı gördünüz demek. Ben rayın başındayım, siz trenin.", "So you made it to morning. I'm on the rails, you're on the train."]],
	"m3": [[K, "Işığınız hâlâ yanıyor. Uyuyabilirim artık.", "Your light is still on. I can sleep now."]],
	"m4": [[E, "Haydarpaşa, bir geceyi daha yazdık deftere.", "Haydarpaşa, one more night in the book."], [H, "Yaz. Sayfa bitmeden geliriz.", "Write it down. We'll be there before the page is full."]],
	# --- uzak şehirler: ara ara duyulan haberler
	"w_trabzon": [["trabzon", "Burası Trabzon limanı. Takasıyla açılan İdris kaptan geri döndü. İçinden kırk kişi indi!", "This is Trabzon harbour. Captain İdris is back in that little fishing boat of his. Forty people climbed out of it!"],
		[H, "Kırk mı? O takaya on kişi sığmaz.", "Forty? You couldn't fit ten in that boat."], ["trabzon", "Sığdırmış işte. Bir de keçi getirmiş.", "Well, he fitted them. And he brought a goat."]],
	"w_bodrum": [["bodrum", "Bodrum kalesinden sesleniyorum. İki gecedir denizden çan sesi geliyor. Gemi yok, ışık yok.", "Calling from Bodrum castle. For two nights now there's been a bell ringing out at sea. No ship. No lights."],
		[H, "Cevap verdiniz mi?", "Did you answer it?"], ["bodrum", "Vermedik. Vermeyeceğiz.", "We didn't. We won't."]],
	"w_izmir": [["izmir", "Burası İzmir. Saat kulesi aylardır durmuştu. Bu sabah çalışıyordu. Kimin kurduğunu bilmiyoruz.", "This is İzmir. The clock tower had been dead for months. This morning it was ticking. We don't know who wound it."]],
	"w_ankara": [["ankara", "Ankara Garı konuşuyor. Kar diz boyu, onlar da donuyor. Gündüzleri baltayla dolaşıyoruz.", "Ankara station speaking. The snow is knee-deep, and they freeze as well. By day we go round with axes."],
		[H, "Gece ne yapıyorsunuz?", "And at night?"], ["ankara", "Gece, çözülmesinler diye dua ediyoruz.", "At night we pray they don't thaw."]],
	"w_konya": [["konya", "Konya'dan selam. Buğday ambarı bizde, kapısı sağlam. Yol açılırsa ekmek bizden.", "Greetings from Konya. We hold the grain silo and the door is solid. Open the road and the bread is on us."],
		[H, "Yol açılsın, ilk tren size.", "When it opens, the first train is yours."]],
	"w_canakkale": [["canakkale", "Çanakkale burası. Boğazı kapattık. Karşıdan geçenler var ama yüzmüyorlar. Dipten yürüyorlar.", "Çanakkale here. We've closed the strait. Some are still crossing, but they're not swimming. They're walking along the bottom."]],
	"w_erzurum": [["erzurum", "Erzurum. Eksi yirmi sekiz derece. Burada ölüler taş gibi. Bahara kadar rahatız.", "Erzurum. Minus twenty-eight. The dead are like stone up here. We're fine until spring."],
		[H, "Baharda ne olacak?", "What happens in spring?"], ["erzurum", "Onu baharda konuşuruz.", "We'll talk about that in spring."]],
	"w_antalya": [["antalya", "Antalya'dan herkese: seralar tuttu, domates yetiştirdik. Evet, domates. Başında ağladık.", "Antalya to everyone: the greenhouses held. We grew tomatoes. Yes, tomatoes. We stood there and cried."]],
	"w_van": [["van", "Van gölünden arıyorum. Akdamar adasında iki yüz kişiyiz. Suyu geçemiyorlar.", "Calling from Lake Van. There are two hundred of us on Akdamar island. They can't cross the water."],
		[H, "Yer var mı orada?", "Any room out there?"], ["van", "Yer var, balık var, kedi de var.", "There's room, there's fish, there's even a cat."]],
	"w_mersin": [["mersin", "Mersin limanı. Büyük bir gemi kıyıya oturdu. İçinden ses geliyor ama konuşma sesi değil. Yaklaşmayın.", "Mersin harbour. A big ship has run aground. There are sounds inside, but it isn't talking. Stay away from it."]],
	"w_zonguldak": [["zonguldak", "Zonguldak'tan madenciler. Yerin üç yüz metre altındayız, burası temiz. Yukarısı ne durumda?", "Miners here, Zonguldak. We're three hundred metres down and it's clean. How are things up top?"],
		[H, "Yukarısı kalabalık. Siz orada kalın.", "Crowded. You stay where you are."]],
	"w_sinop": [["sinop", "Sinop cezaevindeyiz. Yıllarca herkes buradan çıkmak istedi. Şimdi girmek için kuyruk var.", "We're in Sinop prison. For years everyone wanted out of here. Now there's a queue to get in."]],
	"w_kars": [["kars", "Burası Kars. O raylar bir zaman buraya kadar gelirdi. Hattın ucunda hâlâ bekleyen var, haberiniz olsun.", "This is Kars. Those rails used to run all the way here. There are still people waiting at the end of the line. Just so you know."]],
	"w_edirne": [["edirne", "Edirne konuşuyor. Sınırın ötesinden bir telsiz geldi. Onlar da bir garda, onlar da tren onarıyormuş.", "Edirne speaking. We picked up a radio from across the border. They're in a station too. They're fixing a train too."],
		[H, "Sor bakalım, kazan yedeği var mıymış.", "Ask them if they've got a spare boiler."]],
	# --- sonsuz savunma: tren yolda, garda kalanlarla konuşur
	"e0": [[T, "Haydarpaşa, Pendik'i geçtik. Orada kalan var mı?", "Haydarpaşa, we're past Pendik. Anyone left back there?"], [H, "Biz kaldık. Kapıyı arkanızdan tutuyoruz.", "We are. We're holding the door behind you."]],
	"e1": [[T, "İzmit'teyiz. Köprü tuttu. Arkamıza bakıyoruz, ışık göremiyoruz.", "We're at İzmit. The bridge held. We look back and we can't see a light."], [H, "Işık burada. Daha sönmedi.", "The light's here. It hasn't gone out yet."]],
	"e2": [[E, "Haydarpaşa, tren perona girdi. Üç yüz kişi indi.", "Haydarpaşa, the train is at the platform. Three hundred people got off."], [H, "Güzel. Biz biraz daha buradayız.", "Good. We'll be here a while longer."]],
	"e3": [[T, "Siper duruyor mu?", "Is the wall still standing?"], [H, "Duruyor. Önünde yer kalmadı.", "It's standing. There's no room left in front of it."]],
	"e4": [[E, "Çocuklar soruyor, garda kalanlar kim diye.", "The children keep asking who stayed behind at the station."], [H, "Kapıyı kapatanlar, de.", "Tell them: the ones who shut the door."]],
}

const NEWS := ["w_trabzon", "w_bodrum", "w_izmir", "w_ankara", "w_konya", "w_canakkale", "w_erzurum", "w_antalya", "w_van", "w_mersin", "w_zonguldak", "w_sinop", "w_kars", "w_edirne"]
const RUN := ["run0", "run1", "run2"]
const BOSS := ["boss0", "boss1"]
const MORNING := ["m0", "m1", "m2", "m3", "m4"]
const ENDLESS := ["e0", "e1", "e2", "e3", "e4"]


## Sonsuz savunma: üç dalgada bir.
static func endless(w: int) -> String:
	return ENDLESS[(w / 3) % ENDLESS.size()] if w % 3 == 1 else ""


## Gecenin açılış konuşması; boşsa telsiz o gece başta susar.
static func opening(n: int, final: bool) -> String:
	if final:
		return "final"
	return "n%d" % n if CONV.has("n%d" % n) else ""


## Son duyulanları atlayarak uzak şehirlerden biri. seen: kayıtta duran liste.
static func news(seen: Array, rng: RandomNumberGenerator) -> String:
	var pool := NEWS.filter(func(k): return not seen.has(k))
	if pool.is_empty():
		seen.clear()
		pool = NEWS.duplicate()
	var k: String = pool[rng.randi() % pool.size()]
	seen.append(k)
	return k


static func pick(a: Array, rng: RandomNumberGenerator) -> String:
	return a[rng.randi() % a.size()]


## Sabah olaylarında konuşan kişinin kendi sesi (events.gd kimliğiyle eşleşir). Ekrandaki metin olay kartındadır.
const EVENT := {
	"ev_bodrum": [["kadin", "Sesimi duyan var mı? Yeldeğirmeni'nde bir bodrumdayız, üç kişiyiz. Suyumuz bitti. Ne olur gelin.", "Can anyone hear me? We're in a basement in Yeldeğirmeni, three of us. We're out of water. Please, come."]],
	"ev_tuccar": [["sukru", "Hey, gar ahalisi! Para geçmez artık. Hurdan varsa konuşalım.", "Hey, station folk! Money's no good anymore. If you've got scrap, let's talk."]],
	"ev_yabanci": [["yolcu", "Ateş etmeyin... Yalnızım. Bir tas çorbaya nöbet tutarım.", "Don't shoot... I'm alone. I'll stand watch for a bowl of soup."]],
	"ev_hekim": [["hekim", "Numune'den geliyorum, doktorum. Bana bir kutu ilaç verin, adamlarınızı ayağa kaldırayım.", "I'm a doctor, from Numune. Give me a box of medicine and I'll get your people back on their feet."]],
	"ev_tornaci": [["tornaci", "Açın evladım, açın. O tezgâhları ben kurdum. Kırk yıl.", "Open up, child, open up. I set up those lathes myself. Forty years."]],
	"ev_luleci": [["luleci", "Satılık pipom var, üfleyecek nefesiniz var mı? Şaka şaka. İlaç da var.", "I've got pipes for sale. Got any breath left to smoke them? I'm joking, I'm joking. I've got medicine, too."]],
	"ev_hangar": [["hangar", "Üsten sesleniyorum. Hangarda yalnızım, kapı dışarıdan kilitli. Beni duyan varsa, burada iki sandık cephane var.", "Calling from the air base. I'm alone in the hangar, and the door is locked from outside. If anyone can hear me, there are two crates of ammunition in here."]],
	"ev_suru": [["gozcu", "Gar, gar! Tramvay hattında yüzlercesi toplanmış, burunları bize dönük. Akşama oradalar!", "Station, station! Hundreds of them on the tram line, noses pointed at us. They'll be there by dark!"]],
}
