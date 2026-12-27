## Hikâyenin sözleri, iki dilde. Biçim radio.gd ile aynıdır: her satır [konuşan, Türkçe, İngilizce];
## ses dosyası assets/voice/<dil>/<parça>_<sıra>.ogg (tools/gen_voice.py iki dosyayı birden okur).
extends RefCounted

const H := "ben"
const N := "nazli"
const R := "rifat"
const D := "leyla"
const M := "makasci"

## Konuşanın ekrandaki adı. Kahraman kendi ağzından anlatır: adı yazılmaz.
const WHO := {
	"ben": ["", ""], "nazli": ["NAZLI", "NAZLI"], "rifat": ["RIFAT USTA", "RIFAT"], "reis": ["ŞÜKRÜ REİS", "CAPTAIN ŞÜKRÜ"],
	"leyla": ["DR. LEYLA", "DR. LEYLA"], "makasci": ["MAKASÇI", "THE SWITCHMAN"], "sef": ["ESKİŞEHİR", "ESKİŞEHİR"],
	"ankara": ["ANKARA", "ANKARA"], "erzurum": ["ERZURUM", "ERZURUM"], "kars": ["KARS", "KARS"],
	"trabzon": ["TRABZON", "TRABZON"], "bodrum": ["BODRUM", "BODRUM"], "van": ["VAN", "VAN"], "zonguldak": ["ZONGULDAK", "ZONGULDAK"], "kule": ["KIZ KULESİ", "MAIDEN'S TOWER"],
}

const LINES := {
	# --- açılış
	"st_op1": [[H, "Bir gece yer uğuldadı. Bildiğimiz hiçbir sarsıntıya benzemiyordu.", "One night the ground began to hum. It was like no tremor we had ever known."],
		[H, "Sabaha İstanbul karanlıktaydı.", "By morning, Istanbul was in the dark."]],
	"st_op2": [[H, "Limanın altında, yüz yıl önce mühürlenmiş bir karantina deposu vardı. O gece duvarı çatladı.", "Under the harbour there was a quarantine vault, sealed a hundred years ago. That night its wall cracked."]],
	"st_op3": [[H, "İçindeki şey suya karıştı. O sudan içenler üç gün uyudu. Dördüncü gün uyandılar.", "What was inside got into the water. Those who drank it slept for three days. On the fourth, they woke."],
		[H, "Görmüyorlar. Titreşimi duyuyorlar. Her artçı, yeni bir sürüyü kaldırıyor.", "They can't see. They feel vibration. Every aftershock raises another horde."]],
	"st_op4": [[H, "Gemiler onu götürdü, uçaklar götürdü. Dünya dalga dalga sustu.", "Ships carried it. Planes carried it. Wave by wave, the world went quiet."]],
	"st_op5": [[H, "Karşıya tek yol kaldı: raylar. Haydarpaşa'da hurda bir lokomotif var. Çalışmıyor.", "One way out is left: the rails. There's a wreck of a locomotive at Haydarpaşa. It doesn't run."],
		[H, "Henüz.", "Not yet."]],
	# --- Haydarpaşa'nın sonu
	"st_nazli": [[N, "Kuleyi kapattım. Ama lambayı söndürmedim.", "I locked up the tower. But I left the lamp burning."],
		["reis", "Son sandal bu. Denizde kimse kalmadı.", "That was the last boat. There's no one left out there."]],
	"st_kapi": [[N, "Duyuyor musun? Yer yine uğulduyor. Gelenler, şimdiye kadarkilerin hepsinden kalabalık.", "Do you hear it? The ground is humming again. There are more of them coming than all the others put together."],
		["reis", "Bu kapı dışarıdan kapanır evlat. Biri kalacak.", "This gate only shuts from the outside, kid. Someone has to stay."]],
	"st_bin": [["reis", "Siz gidin. Ben denizden geldim, denizden giderim.", "You go on. I came by sea, I'll leave by sea."],
		[H, "Düdüğü duyunca kapıyı kapat reis. Sonra hiç arkana bakma.", "When you hear the whistle, shut the gate, captain. Then don't look back."]],
	"st_tut": [[H, "Treni kaldırın. Kapı bende.", "Get the train moving. The gate is mine."],
		[N, "Işığını söndürme. Arkamıza bakınca görelim.", "Keep your light on. So we can see it when we look back."]],
	# --- bölüm başları
	"st_yol1": [[N, "Tren ses çıkarıyor. Bütün kıyı bizi duyuyor.", "The train is loud. The whole coast can hear us."],
		[H, "Duysunlar. Yetişebilen gelsin.", "Let them hear. Let them come, if they can keep up."]],
	"st_eskisehir": [[H, "Eskişehir, burası tren. Lambanızı göremiyoruz.", "Eskişehir, this is the train. We can't see your lamp."],
		["sef", "Dün gece bir artçı daha oldu, surlar indi. Kalanlar lokomotif fabrikasında.", "There was another aftershock last night. The walls came down. Whoever is left is in the locomotive works."],
		[H, "Kapıyı açın. Bu gece orayı birlikte tutarız.", "Open the gates. Tonight we'll hold it together."]],
	"st_defter": [[D, "Karantina defterini okudum. Bu hastalığı yüz yıl önce bir kere durdurmuşlar. Kars'ta bir serum evi varmış.", "I've read the quarantine ledger. They stopped this disease once, a hundred years ago. There was a serum house in Kars."],
		[H, "Kars hattın öbür ucu.", "Kars is the far end of the line."],
		[D, "Önce Ankara. Eski aşı enstitüsünün kazanları olmadan serumu çoğaltamam.", "Ankara first. Without the vats from the old vaccine institute, I can't grow the serum."]],
	"st_yol2": [[M, "Eskişehir treni. Ben Makasçı. Bu hatta yolu ben veririm.", "Eskişehir train. I'm the Switchman. On this line, I decide who gets through."],
		[H, "Lokomotifi mi istiyorsun? Gel al.", "You want the engine? Come and take it."]],
	"st_ankara": [["ankara", "Ankara Garı konuşuyor. Kar diz boyu. Enstitünün bodrumunda hâlâ bir ışık yanıyor, kim yakıyor bilmiyoruz.", "Ankara station speaking. The snow is knee-deep. There's still a light in the institute basement. We don't know who keeps it lit."],
		[D, "Kazanlar o bodrumda. Sökmek birkaç gün alır.", "The vats are in that basement. It'll take a few days to get them out."]],
	"st_kazan": [[D, "Kazanlar sağlam, yükledik. Bir tek maya eksik. O da Kars'ta, buzun altında.", "The vats are sound. They're loaded. All we're missing is the culture. And that's in Kars, under the ice."],
		[R, "Doğuya doğru ray buz tutmuştur. Kar küreyici takalım.", "The rails will be iced over out east. Let's fit a snowplough."]],
	"st_yol3": [[N, "Kar sesi yutuyor. Belki bu sefer duymazlar.", "Snow swallows sound. Maybe this time they won't hear us."],
		[H, "Duyarlar. Ray titredikçe buzları çözülüyor.", "They'll hear. Every time the rails shake, they thaw a little."]],
	"st_erzurum": [["erzurum", "Tabyaların önünde binlercesi var. Taş gibi duruyorlardı. Siz gelene kadar.", "There are thousands of them in front of the bastions. They were standing like stone. Until you came."],
		[H, "Kömür alıp gideceğiz. O zamana kadar sizinleyiz.", "We'll take on coal and go. Until then, we're with you."]],
	"st_yol4": [[M, "Rayın sonuna geldin. Bir makas kaldı, o da benim elimde.", "You've come to the end of the rails. There's one switch left, and I'm holding it."],
		[H, "Bu trende hasta var, çocuk var. Çekil önümden.", "There are sick people on this train. There are children. Get out of my way."]],
	"st_kars": [["kars", "Işığınızı gördük! Serum evinin kapısını açtık. Kültürler buzun altında, duruyor.", "We can see your light! We've opened the serum house. The cultures are still there, under the ice."],
		[D, "Bana üç gece verin. Üç gece.", "Give me three nights. Just three nights."]],
	# --- kurtuluş
	"st_ilac": [[D, "Tuttu. Ateşi düştü. Bana adını söyledi.", "It works. The fever broke. She told me her name."]],
	"st_yayin": [[H, "Burası Kars. Bizi duyan herkese. İlacı bulduk. Tarifini okuyorum, yazın.", "This is Kars. To everyone who can hear us. We've found the cure. I'm going to read it out. Write it down."],
		["trabzon", "Trabzon yazdı.", "Trabzon. Written down."],
		["bodrum", "Bodrum yazdı. Çan da sustu.", "Bodrum, written down. The bell has stopped, too."],
		["zonguldak", "Zonguldak yazdı. Yukarı çıkıyoruz.", "Zonguldak, written down. We're coming up."],
		["van", "Van yazdı. Kedi de iyi.", "Van, written down. The cat is fine."]],
	"st_eve": [[N, "Haydarpaşa... Kulenin lambası hâlâ yanıyor mu?", "Haydarpaşa... Is the lamp in the tower still burning?"],
		["kule", "Yanıyor kızım. Dönün artık.", "It's burning, girl. Come home now."]],
}
