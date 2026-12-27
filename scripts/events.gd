## Sabah olayları: telsiz çağrıları, kapıya gelenler, gardaki küçük ikilemler. Her olayın iki üç cevabı ve açık bir bedeli var.
## Seçimin etkisi: hurda, parça, ilaç, bomba, siper, ekip ya da yalnız o gece süren bir hâl (state["mod"]).
extends RefCounted

## Kartın başındaki resim: assets/ui/events/<id>.webp (Canva görselleri; yedek çizimler tools/blender/events_scenes.py).
## need: scrap, meds (en az), room (ekipte yer), crew (en az kişi), hurt (yaralı var). min: en erken gece.
## Cevap: t (düğme), fx (etki), say (sonuç); p varsa zar atılır: tutmazsa fx2/say2.
const LIST := [
	{"id": "yabanci", "tag": "KAPIDA", "title": "Kapıya dayanan adam", "city": ["haydarpasa", "eskisehir"], "min": 2, "need": {"room": true},
		"text": "Şafakta peronun ucunda biri belirdi. Üstü başı çamur, omzunda eski bir tüfek. “Bir tas çorbaya nöbet tutarım,” diyor.",
		"opts": [
			{"t": "İçeri al", "need": {"scrap": 20}, "fx": {"scrap": -20, "member": 14}, "say": "{n} ekibe katıldı. Gece üç saat konuşmadan siperi izledi; bu işi daha önce de yapmış."},
			{"t": "Yoluna gönder", "fx": {"scrap": 15}, "say": "Tek kelime etmeden döndü. Duvarın dibine bıraktığı torbadan işe yarar hurda çıktı."}]},
	{"id": "bodrum", "tag": "TELSİZ", "title": "Bodrumdaki sesler", "min": 3,
		"text": "Cızırtının arasından bir kadın sesi: “Yeldeğirmeni’nde bodrumdayız, üç kişiyiz. Suyumuz bitti.” Gidersek gürültümüz sürüyü peşimize takar.",
		"opts": [
			{"t": "Gidip çıkar", "fx": {"parts": 2, "member": 0, "mod": {"count": 1.25}}, "say": "Üçü de kurtuldu. Yanlarında lokomotif atölyesinden kaçırdıkları parçalar vardı. Ama gece kalabalık geçecek."},
			{"t": "Telsizi kapat", "fx": {"mod": {"acc": 0.92}}, "say": "O gün kimse kimsenin yüzüne bakmadı. Bu gece eller biraz titreyecek."}]},
	{"id": "tuccar", "tag": "RIHTIM", "title": "Takacı Şükrü", "min": 2, "need": {"scrap": 45},
		"text": "Motoru öksüren bir taka rıhtıma yanaştı. Şükrü brandayı kaldırıyor: “Para geçmez artık. Hurdan varsa konuşalım.”",
		"opts": [
			{"t": "İki parça al", "need": {"scrap": 60}, "fx": {"scrap": -60, "parts": 2}, "say": "Pazarlık uzun sürdü ama parçalar sağlam. Şükrü el sallayıp sisin içinde kayboldu."},
			{"t": "İlaç al", "need": {"scrap": 45}, "fx": {"scrap": -45, "meds": 2}, "say": "Tarihi geçmiş ama kapağı açılmamış. Revir bir süre rahat eder."},
			{"t": "Bir şey alma", "fx": {}, "say": "“Yine gelirim,” dedi. Gelir mi, bilinmez."}]},
	{"id": "mavna", "tag": "KEŞİF", "title": "Batık mavnadaki sandık", "min": 3, "need": {"crew": 2},
		"text": "{a} mavnanın ambarında mühürlü bir askeri sandık görmüş. Ambar yarı yarıya su dolu, karanlıkta bir şeyler kıpırdıyor.",
		"opts": [
			{"t": "Dalıp çıkar", "p": 0.65, "fx": {"gren": 3}, "say": "{a} sandığı sırtında getirdi: üç el bombası, kupkuru.", "fx2": {"gren": 1, "injure": 2}, "say2": "Sandık çıktı ama {a} bacağından yaralandı. İki gün yatacak."},
			{"t": "Dokunma", "fx": {}, "say": "Bazı kapaklar kapalı kalmalı."}]},
	{"id": "kavga", "tag": "GARDA", "title": "Son konserve", "city": ["haydarpasa", "eskisehir"], "min": 3, "need": {"crew": 2},
		"text": "{a} ile {b} bir kutu fasulye yüzünden birbirine girdi. Kimse uyumadı, herkes taraf tutuyor.",
		"opts": [
			{"t": "Sofra kur", "need": {"scrap": 35}, "fx": {"scrap": -35, "mod": {"acc": 1.12}}, "say": "Kazan kaynadı, biri türkü söyledi. Bu gece herkes omuz omuza duracak."},
			{"t": "İkisini de işe koş", "fx": {"scrap": 25, "mod": {"acc": 0.95}}, "say": "Öğlene kadar enkazdan demir söktüler. Barışmadılar ama yoruldular."}]},
	{"id": "suru", "tag": "KEŞİF", "title": "Söğütlüçeşme’de sürü", "min": 5, "need": {"scrap": 40},
		"text": "Gözcü nefes nefese döndü: tramvay hattında yüzlercesi toplanmış, burunları bize dönük. Akşama buradalar.",
		"opts": [
			{"t": "Üst geçidi yık", "need": {"scrap": 40}, "fx": {"scrap": -40, "mod": {"count": 0.75}}, "say": "Beton gürültüyle indi. Yarısı öte yanda kaldı."},
			{"t": "Gelsinler", "fx": {"mod": {"count": 1.2, "loot": 1.45}}, "say": "Üstlerindekiler işimize yarar. Şarjörleri doldurun."}]},
	{"id": "jenerator", "tag": "GARDA", "title": "Jeneratör öksürüyor", "city": ["haydarpasa", "eskisehir"], "min": 4,
		"text": "Projektörleri besleyen jeneratör tekliyor. {a} başında: “Ya şimdi açarım içini ya da gece ışıkları kısarız.”",
		"opts": [
			{"t": "Tamir et", "need": {"scrap": 30}, "fx": {"scrap": -30, "mod": {"acc": 1.1}}, "say": "Motor bir horladı, sonra düzeldi. Bu gece cadde gündüz gibi olacak."},
			{"t": "Işıkları kıs", "fx": {"mod": {"count": 0.88, "acc": 0.94}}, "say": "Karanlık bizi de saklar. Daha azı gelir ama nişan almak zorlaşır."}]},
	{"id": "mektup", "tag": "BULUNTU", "title": "Cepteki mektup", "min": 2,
		"text": "Siperin önündeki leşlerden birinin cebinden zarf çıktı. “Rıhtım Caddesi 14, kömürlük. Döşemenin altında. Beni beklemeyin.”",
		"opts": [
			{"t": "Adrese git", "p": 0.6, "fx": {"scrap": 55, "parts": 1}, "say": "Döşemenin altında özenle sarılmış aletler ve bir manometre. Teşekkürler, her kimsen.", "fx2": {"scrap": 10}, "say2": "Bizden önce gelmişler. Döşeme sökük, kömürlük boş."},
			{"t": "Zarfı duvara as", "fx": {"mod": {"acc": 1.06}}, "say": "Herkes önünden geçerken okudu. Niye burada olduğumuzu hatırladık."}]},
	{"id": "hekim", "tag": "KAPIDA", "title": "Yaralı hekim", "min": 4, "need": {"meds": 1},
		"text": "Numune’den kaçan bir doktor. Kolu sarılı, ateşi var. “Bana bir kutu ilaç verin, adamlarınızı ayağa kaldırayım.”",
		"opts": [
			{"t": "İlacı ver", "need": {"meds": 1}, "fx": {"meds": -1, "heal": true, "mod": {"acc": 1.05}}, "say": "İki saat sonra kolları sıvadı. Revirde yatan kalmadı."},
			{"t": "Yatak göster", "fx": {"meds": 1}, "say": "Gece sessizce gitti. Yastığının altına bir kutu ilaç bırakmış."}]},
	{"id": "lodos", "tag": "HAVA", "title": "Lodos geliyor", "min": 3,
		"text": "Deniz kurşun rengi, martılar içeri kaçıyor. Siperdeki tahtalar şimdiden gıcırdıyor.",
		"opts": [
			{"t": "Siperi berkit", "need": {"scrap": 25}, "fx": {"scrap": -25, "bar": 0.4}, "say": "Bütün gün halat gerip torba yığdık. Siper dimdik ayakta."},
			{"t": "Sahili tara", "fx": {"scrap": 40}, "say": "Dalga ne getirdiyse topladık: zincir, bidon, bir sandalın yarısı."}]},
	{"id": "ambar", "tag": "GARDA", "title": "Kilitli ambar", "city": ["haydarpasa", "eskisehir"], "min": 2,
		"text": "3 numaralı ambarın kilidini sonunda kırdık. Tavan çökmek üzere; içeriden tek seferde ne taşıyabilirsek o.",
		"opts": [
			{"t": "Makine parçaları", "fx": {"parts": 2}, "say": "Yağlı kâğıda sarılı iki parça. Arkamızdan tavan indi."},
			{"t": "Bakır kablolar", "fx": {"scrap": 65}, "say": "Makaraları yuvarlayarak çıkardık. Arkamızdan tavan indi."}]},
	{"id": "kopek", "tag": "GARDA", "title": "Peronda bir köpek", "city": ["haydarpasa", "eskisehir"], "min": 3, "once": true,
		"text": "Üç bacaklı bir sokak köpeği kazanın yanına kıvrıldı. Uzaktan gelen her sese kulak kabartıyor.",
		"opts": [
			{"t": "Besle, adı Makas", "need": {"scrap": 15}, "fx": {"scrap": -15, "dog": true}, "say": "Makas artık bizimle. Sürü yaklaşınca önce o havlar: ekip her gece biraz daha isabetli."},
			{"t": "Kovala", "fx": {}, "say": "Gitti. Akşam herkes biraz daha sessizdi."}]},
	{"id": "metro", "tag": "KEŞİF", "title": "Metronun ağzı", "min": 4, "need": {"crew": 2},
		"text": "Ayrılık Çeşmesi’nin merdivenlerinden uğultu geliyor. {a} kulak verdi: “Aşağıda bir kalabalık var, yukarı çıkacak yer arıyorlar.”",
		"opts": [
			{"t": "Girişi çökert", "need": {"scrap": 35}, "fx": {"scrap": -35, "mod": {"count": 0.78}}, "say": "Merdiven boşluğu toza boğuldu. Uğultu bir daha yüzeye çıkmadı."},
			{"t": "Turnikeleri sök", "p": 0.6, "fx": {"scrap": 45, "parts": 1}, "say": "{a} turnike motorlarını tek tek söktü. Aşağıdakiler başını bile kaldırmadı.", "fx2": {"scrap": 15, "mod": {"count": 1.15}}, "say2": "Bir tornavida düştü. Yankısı bütün tüneli dolaştı."}]},
	{"id": "vinc", "tag": "KEŞİF", "title": "Limandaki vinç", "min": 5,
		"text": "Rıhtımdaki dev vinç rüzgârda gıcırdıyor. Bir ayağı çürümüş, bomu tam sahil yolunun üstünde.",
		"opts": [
			{"t": "Yola devir", "need": {"scrap": 45}, "fx": {"scrap": -45, "mod": {"count": 0.72}}, "say": "Ayağı kestik. Vinç bir an düşündü, sonra bütün sahil yolunu kapattı."},
			{"t": "Motorunu sök", "fx": {"parts": 2, "mod": {"acc": 0.94}}, "say": "Kırk metre yukarıda sekiz saat. İnenlerin elleri hâlâ titriyor ama iki parça sağlam."}]},
	{"id": "kopru", "tag": "KEŞİF", "title": "Dere üstündeki köprü", "min": 6, "need": {"crew": 2},
		"text": "Sürü Kurbağalıdere’nin öte yakasında birikmiş. Suya girmiyorlar; geçebilecekleri tek yer o dar köprü.",
		"opts": [
			{"t": "Köprüyü at", "need": {"scrap": 30}, "fx": {"scrap": -30, "mod": {"count": 0.76}}, "say": "Dört fitil, tek kibrit. Köprü dizlerinin üstüne çöktü, onlar karşıda kaldı."},
			{"t": "Köprüde pusu kur", "p": 0.6, "fx": {"scrap": 70, "mod": {"count": 0.9}}, "say": "Dar yerde sayıları işe yaramadı. Çıkan hurdayı iki seferde taşıdık.", "fx2": {"scrap": 25, "injure": 2}, "say2": "{a} korkuluktan düştü. Bacağı tutmuyor, iki gün yatacak."}]},
	{"id": "silo", "tag": "KEŞİF", "title": "Silodaki toz", "min": 7,
		"text": "Limandaki silonun içinde un gibi bir toz asılı duruyor; tek kıvılcıma bakar. Sürünün yolu da tam dibinden geçiyor.",
		"opts": [
			{"t": "Havaya uçur", "need": {"scrap": 35}, "fx": {"scrap": -35, "mod": {"count": 0.68, "acc": 0.95}}, "say": "Önce ışık, sonra ses, sonra gökten yağan buğday. Kulaklarımız akşama kadar çınladı."},
			{"t": "Buğdayı kurtar", "fx": {"mod": {"acc": 1.12}}, "say": "On çuval çıkardık. Akşama ekmek vardı, herkes iki dilim aldı."}]},
	{"id": "uyuyan", "tag": "GARDA", "title": "Nöbette uyuyan", "min": 3, "city": ["haydarpasa", "eskisehir"], "need": {"crew": 2},
		"text": "{b} gece yarısı nöbet yerine baktı: {a} uyuyordu. Geçit yarım saat gözcüsüz kalmış. Şimdi herkes sana bakıyor.",
		"opts": [
			{"t": "Nöbetleri kısalt", "need": {"scrap": 20}, "fx": {"scrap": -20, "mod": {"acc": 1.1}}, "say": "Meğer üç gündür kimse doğru dürüst uyumamış. Bu gece gözler açık olacak."},
			{"t": "Torba taşısın", "fx": {"bar": 0.35, "mod": {"acc": 0.95}}, "say": "Akşama kadar torba taşıdı. Siper kabardı, {a} kimseyle konuşmadı."}]},
	{"id": "soba", "tag": "GARDA", "title": "Sobanın yanı", "min": 2, "city": ["haydarpasa", "eskisehir"], "need": {"crew": 2},
		"text": "Koğuşta tek soba var, yanında da tek kişilik yer. {a} ile {b} iki gecedir aynı köşe için didişiyor.",
		"opts": [
			{"t": "İkinci soba yap", "need": {"scrap": 40}, "fx": {"scrap": -40, "mod": {"acc": 1.12}}, "say": "Eski bir varil, iki karış boru. Artık iki sıcak köşe var, didişecek bir şey kalmadı."},
			{"t": "Sıraya koy", "fx": {"mod": {"acc": 1.03}}, "say": "Duvara liste astık. İlk gün kimse uymadı, akşama herkes uydu."}]},
	{"id": "turku", "tag": "GARDA", "title": "Gece türküsü", "min": 3, "city": ["haydarpasa", "eskisehir"], "need": {"crew": 2},
		"text": "{a} her gece siperde aynı türküyü söylüyor. Güzel de söylüyor. Ama ses uzağa gidiyor.",
		"opts": [
			{"t": "Söylesin", "fx": {"mod": {"acc": 1.14, "count": 1.15}}, "say": "Bu gece nakarata herkes katılacak. Yolun ucundan da dinleyen var."},
			{"t": "Fısıldasın", "fx": {"mod": {"count": 0.95}}, "say": "Dudakları kıpırdıyor, ses çıkmıyor. Yine de herkes hangi türkü olduğunu biliyor."}]},
	{"id": "ilac", "tag": "GARDA", "title": "Yastığın altı", "min": 4, "city": ["haydarpasa", "eskisehir"], "need": {"crew": 2},
		"text": "{b} yatakları toplarken saklanmış iki kutu ilaç buldu. Yatağın sahibi {a}. “Kardeşim için,” diyor. Kardeşi haftalardır kayıp.",
		"opts": [
			{"t": "İkisini de revire al", "fx": {"meds": 2, "mod": {"acc": 0.93}}, "say": "Kimse bağırmadı. Öylesi daha kötüydü."},
			{"t": "Biri kalsın", "fx": {"meds": 1, "mod": {"acc": 1.06}}, "say": "{a} kutuyu cebine koydu. Bu akşam nöbete en önce o çıktı."}]},
	{"id": "onyas", "tag": "GARDA", "title": "On yaş", "min": 3, "once": true,
		"text": "Garda büyüyen çocuklardan biri bugün on yaşına basıyor. Kimseye söylememiş; duvara çizdiği çentiklerden anladık.",
		"opts": [
			{"t": "Pasta yap", "need": {"scrap": 25}, "fx": {"scrap": -25, "mod": {"acc": 1.15}}, "say": "Bisküvi, reçel, bir de mum. Üfledi ama ne dilediğini söylemedi."},
			{"t": "Gar çanını çaldır", "fx": {"mod": {"acc": 1.1, "count": 1.1}}, "say": "Çanı kendi eliyle çaldı. Bütün Kadıköy duydu; iyiler de, ötekiler de."}]},
	{"id": "tavla", "tag": "GARDA", "title": "Tavla davası", "min": 2, "city": ["haydarpasa", "eskisehir"], "need": {"crew": 2},
		"text": "{a} zarı attı, {b} tahtayı devirdi. Üç gündür konuşmuyorlar; birbirlerine bizim üstümüzden haber yolluyorlar.",
		"opts": [
			{"t": "Rövanş yapılsın", "p": 0.65, "fx": {"mod": {"acc": 1.12}}, "say": "Beş el sürdü. Kimin kazandığını ikisi de söylemiyor, ikisi de gülüyor.", "fx2": {"mod": {"acc": 0.95}}, "say2": "İkinci elde tahta yine havadaydı. Pulları hâlâ arıyoruz."},
			{"t": "Tahtayı sipere çak", "fx": {"bar": 0.2}, "say": "Ceviz tahta, sapasağlam. İkisi de önünden geçerken iç çekiyor."}]},
	{"id": "cati", "tag": "GARDA", "title": "Akan çatı", "min": 2, "city": ["haydarpasa", "eskisehir"],
		"text": "Gece boyunca koğuşun tavanından su damladı. Islak yatakta kimse uyumamış. Neyse ki damlayan su duru.",
		"opts": [
			{"t": "Çatıyı kapat", "need": {"scrap": 30}, "fx": {"scrap": -30, "mod": {"acc": 1.1}}, "say": "İki levha sac, bir kova zift. Öğlen herkes kuru yatakta iki saat kestirdi."},
			{"t": "Suyu biriktir", "fx": {"meds": 1, "mod": {"acc": 0.96}}, "say": "Altına kap dizdik, kaynattık, süzdük. Revirin temiz suyu oldu."}]},
	{"id": "foto", "tag": "KAPIDA", "title": "Duvardaki fotoğraf", "min": 4, "city": ["haydarpasa", "eskisehir"], "once": true, "need": {"room": true},
		"text": "Bekleme salonunun duvarı kayıpların fotoğraflarıyla dolu. {a} bu sabah birini indirdi: resimdeki adam kapıda duruyordu.",
		"opts": [
			{"t": "Kapıyı aç", "fx": {"member": 4, "mod": {"acc": 1.05}}, "say": "Sarıldılar, saatlerce konuşmadılar. {n} artık bizimle."},
			{"t": "Önce revire", "need": {"meds": 1}, "fx": {"meds": -1, "member": 16}, "say": "Ayağını sardık, ateşini düşürdük. {n} akşama tüfek istedi: “Yolda epey öğrendim.”"}]},
	# --- Eskişehir
	{"id": "tornaci", "tag": "KAPIDA", "title": "Emekli tornacı", "min": 2, "city": ["eskisehir"], "need": {"scrap": 30},
		"text": "Bastonlu, yetmişlik bir usta kapıya dayandı. “O tezgâhları ben kurdum,” diyor. “Bana biraz demir verin, bakın neler çıkarıyorum.”",
		"opts": [
			{"t": "Lokomotife parça", "need": {"scrap": 45}, "fx": {"scrap": -45, "parts": 2}, "say": "Tezgâh kırk yıllık arkadaşını tanıdı. Akşama iki parça hazırdı, ikisi de ayna gibi."},
			{"t": "Sipere kazık", "need": {"scrap": 30}, "fx": {"scrap": -30, "bar": 0.4}, "say": "Eski raylardan kazık kesti. Siper bir karış daha yere saplandı."},
			{"t": "Çay ver, gönder", "fx": {"mod": {"acc": 1.05}}, "say": "Bardağı bitirene kadar fabrikanın eski günlerini anlattı. Herkes işini bırakıp dinledi."}]},
	{"id": "hamam", "tag": "KEŞİF", "title": "Hamamın buharı", "min": 2, "city": ["eskisehir"], "need": {"crew": 2},
		"text": "Eski hamamın kaynağı hâlâ akıyor, buharı sokağa vuruyor. Leyla baktı: yerin çok altından geliyor, temiz. Haftalardır kimse sıcak su görmedi.",
		"opts": [
			{"t": "Herkes sırayla", "fx": {"mod": {"acc": 1.12, "count": 1.1}}, "say": "Kırk dakika boyunca kimse savaştan konuşmadı. Buhar uzaktan da görünmüş, bu gece biraz kalabalık olacak."},
			{"t": "Yaralıları götür", "fx": {"heal": true}, "say": "Yaralar yıkandı, sargılar kaynatıldı. Leyla ilk defa gülümsedi."}]},
	{"id": "luleci", "tag": "KAPIDA", "title": "Lületaşı ustası", "min": 3, "city": ["eskisehir"], "need": {"scrap": 40},
		"text": "Sırtında tahta sandık, bir ihtiyar. Üst gözde beyaz taştan pipolar, alt gözde ilaç kutuları. “Dünya bitti, pipo bitmedi,” diyor.",
		"opts": [
			{"t": "İlaç al", "need": {"scrap": 40}, "fx": {"scrap": -40, "meds": 2}, "say": "İki kutu, mühürleri sağlam. Yanına bir de pipo bıraktı: “Kazandığınız gün yakarsınız.”"},
			{"t": "Fitilli kutuyu sor", "need": {"scrap": 55}, "fx": {"scrap": -55, "gren": 3}, "say": "Sandığın dibinde taş ocağından kalma üç lokum dinamit varmış. Nereden bulduğunu sormadık."},
			{"t": "Bir şey alma", "fx": {}, "say": "Omuz silkti, sandığını sırtladı. Köşeyi dönerken hâlâ kendi kendine gülüyordu."}]},
	{"id": "hangar", "tag": "TELSİZ", "title": "Hangardaki ses", "min": 4, "city": ["eskisehir"], "need": {"crew": 2},
		"text": "Hava üssünden biri çağırıyor: hangarda kilitli kalmış, yanında iki sandık cephane var. {a} yolu biliyor.",
		"opts": [
			{"t": "Hangara git", "p": 0.65, "fx": {"gren": 3, "member": 20}, "say": "{a} kapıyı söktü. {n} dışarı çıkınca önce gökyüzüne baktı, sonra sandıkları gösterdi.", "fx2": {"gren": 1, "injure": 2}, "say2": "Hangarın kapısı açıktı, içeride kimse yoktu. {a} dönüşte pusuya düştü; bir bombayla sıyrıldı."},
			{"t": "Cevap verme", "fx": {"mod": {"acc": 0.94}}, "say": "Telsiz bir saat daha konuştu, sonra sustu. Kimse düğmeye uzanamadı."}]},
	{"id": "bugday", "tag": "BULUNTU", "title": "Buğday vagonu", "min": 2, "city": ["eskisehir"],
		"text": "Kör hattın ucunda mühürlü bir vagon: içi çuval çuval buğday. Çuvallar sipere de olur, kazana da.",
		"opts": [
			{"t": "Sipere yığ", "fx": {"bar": 0.5}, "say": "Buğdayı döküp balast doldurduk. Siper bir gecede kabardı; serçeler günlerce ayrılmadı."},
			{"t": "Ekmek yap", "fx": {"mod": {"acc": 1.12}}, "say": "Fırın yandı, koku bütün avluyu sardı. Kimse nöbete aç gitmedi."}]},
	{"id": "cocuklar", "tag": "FABRİKADA", "title": "Lokomotifin adı", "min": 3, "once": true, "city": ["eskisehir"],
		"text": "Sığınaktaki çocuklar lokomotifin çevresini sardı. Adı olmayan tren yola çıkmazmış. Ellerinde tebeşir var, bizi bekliyorlar.",
		"opts": [
			{"t": "Adı “Karakız” olsun", "fx": {"mod": {"acc": 1.15}}, "say": "Kazanın yanına kocaman harflerle yazdılar. Rıfat usta silmeye kıyamadı, üstünden boyayla geçti."},
			{"t": "Siz seçin", "fx": {"scrap": 30, "mod": {"acc": 1.08}}, "say": "Yarım saat tartıştılar, sonunda “Yıldız” dediler. Üstüne bir de topladıkları cıvataları hediye ettiler."}]},
]


static func by_id(id: String) -> Dictionary:
	for e in LIST:
		if e["id"] == id:
			return e
	return {}


static func _ok(g, need: Dictionary) -> bool:
	var s: Dictionary = g.state
	if int(s["scrap"]) < int(need.get("scrap", 0)) or int(s.get("meds", 0)) < int(need.get("meds", 0)):
		return false
	if g.crew().size() < int(need.get("crew", 0)):
		return false
	return not (need.get("room", false) and g.crew().size() >= g.capacity())


static func can_pick(g, opt: Dictionary) -> bool:
	return _ok(g, opt.get("need", {}))


## Sabah zarı: şartı tutan, son dönemde çıkmamış olaylardan biri. Boş dönerse o sabah olay yok.
static func roll(g) -> void:
	g.state.erase("event")
	if randf() > 0.8:
		return
	var seen: Array = g.state.get("ev_seen", [])
	var pool := []
	for e in LIST:
		if g.day_n() >= int(e["min"]) and (g.data.city == "haydarpasa" if not e.has("city") else (e["city"] as Array).has(g.data.city)) and not seen.has(e["id"]) and _ok(g, e.get("need", {})):
			pool.append(e["id"])
	if pool.is_empty():
		return
	open(g, pool[randi() % pool.size()])


## Resimde yüzü görünen ekip üyeleri: ekipte varsa kartta onların adı geçer.
const CAST := {"kavga": ["survivor1", "survivor2"], "jenerator": ["survivor2"]}


static func open(g, id: String) -> void:
	var names := []
	for c in g.crew():
		if int(c.get("injured", 0)) == 0:
			names.append([c["name"], int(c["id"]), c["body"]])
	names.shuffle()
	var cast: Array = CAST.get(id, [])
	for i in cast.size():
		for j in range(i, names.size()):
			if names[j][2] == cast[i]:
				var t = names[i]
				names[i] = names[j]
				names[j] = t
				break
	var a: Array = names[0] if names.size() > 0 else ["Biri", -1]
	var b: Array = names[1] if names.size() > 1 else ["öteki", -1]
	g.state["event"] = {"id": id, "a": a[0], "a_id": a[1], "b": b[0]}


static func fill(ev: Dictionary, text: String, extra := {}) -> String:
	var d := {"a": ev["a"], "b": ev["b"]}
	d.merge(extra)
	return text.format(d)


## Etkinin kısa özeti (düğmenin altında): oyuncu neyi göze aldığını görür.
static func hint(opt: Dictionary) -> String:
	var a := _parts(opt.get("fx", {}))
	if opt.has("p"):
		return "%%%d: %s" % [int(float(opt["p"]) * 100), ", ".join(a)]
	return ", ".join(a) if not a.is_empty() else "etkisi yok"


static func _pct(k: float) -> String:
	var v := int(round((k - 1.0) * 100))
	return "%s%%%d" % ["+" if v > 0 else "-", absi(v)]


static func _parts(fx: Dictionary) -> Array:
	var a := []
	for k in [["scrap", "%+d hurda"], ["parts", "%+d parça"], ["meds", "%+d ilaç"], ["gren", "%+d bomba"]]:
		if fx.has(k[0]):
			a.append(k[1] % int(fx[k[0]]))
	if fx.has("member"):
		a.append("+1 kişi (yer yoksa +30 hurda)" if int(fx["member"]) == 0 else "+1 kişi")
	if fx.has("bar"):
		a.append("siper +%%%d" % int(float(fx["bar"]) * 100))
	if fx.has("heal"):
		a.append("yaralılar iyileşir")
	if fx.has("injure"):
		a.append("bir yaralı")
	if fx.has("dog"):
		a.append("kalıcı isabet +%4")
	var m: Dictionary = fx.get("mod", {})
	if m.has("count"):
		a.append("bu gece zombi " + _pct(float(m["count"])))
	if m.has("acc"):
		a.append("bu gece isabet " + _pct(float(m["acc"])))
	if m.has("loot"):
		a.append("bu gece hurda " + _pct(float(m["loot"])))
	return a


## Seçimi uygular; sonuç metnini ve etkinin özetini döndürür.
static func pick(g, i: int) -> Array:
	var ev: Dictionary = g.state["event"]
	var e := by_id(ev["id"])
	var o: Dictionary = e["opts"][i]
	var win: bool = not o.has("p") or randf() < float(o["p"])
	var fx: Dictionary = o["fx"] if win else o["fx2"]
	var say: String = o["say"] if win else o["say2"]
	var s: Dictionary = g.state
	s["scrap"] = maxi(0, int(s["scrap"]) + int(fx.get("scrap", 0)))
	s["parts"] = int(s.get("parts", 0)) + int(fx.get("parts", 0))
	s["meds"] = maxi(0, int(s.get("meds", 0)) + int(fx.get("meds", 0)))
	s["bonus_gren"] = int(s.get("bonus_gren", 0)) + int(fx.get("gren", 0))
	var nm := ""
	if fx.has("member"):
		if g.crew().size() < g.capacity():
			var c: Dictionary = g._new_member(int(s.get("crew_seq", 0)))
			c["xp"] = int(fx["member"])
			s["crew"].append(c)
			nm = c["name"]
		else:
			nm = "Nöbetçi"
			s["scrap"] = int(s["scrap"]) + 30      # yer yoksa komşu gara gönderilir, karşılığı hurda
	if fx.has("bar"):
		for k in s["bar_hp"].size():
			s["bar_hp"][k] = minf(1.0, float(s["bar_hp"][k]) + float(fx["bar"]))
	if fx.has("heal"):
		for c in g.crew():
			c.erase("injured")
	if fx.has("injure"):
		for c in g.crew():
			if int(c["id"]) == int(ev["a_id"]):
				c["injured"] = int(fx["injure"])
	if fx.has("dog"):
		s["dog"] = true
	if fx.has("mod"):
		s["mod"] = fx["mod"]
	var seen: Array = s.get("ev_seen", [])
	seen.append(ev["id"])
	while seen.size() > 13:      # eskiler yeniden çıkabilir; bir kez olanlar hep listede kalır
		var k := 0
		while k < seen.size() and by_id(seen[k]).get("once", false):
			k += 1
		seen.remove_at(mini(k, seen.size() - 1))
	s["ev_seen"] = seen
	s.erase("event")
	g.save()
	return [fill(ev, say, {"n": nm}), _parts(fx)]


## O geceye özgü çarpan (count, acc, loot); etkisi yoksa 1.
static func mod(g, k: String) -> float:
	var v: float = float(g.state.get("mod", {}).get(k, 1.0))
	return v * 1.04 if k == "acc" and g.state.get("dog", false) else v


## Gece planını seyreltir ya da kalabalıklaştırır (boss dokunulmaz).
static func scale_plan(plan: Array, k: float, rng: RandomNumberGenerator) -> Array:
	if is_equal_approx(k, 1.0):
		return plan
	var out := []
	for p in plan:
		if p[0] == "boss" or p.size() > 2:
			out.append(p)
		elif k < 1.0:
			if rng.randf() < k:
				out.append(p)
		else:
			out.append(p)
			if rng.randf() < k - 1.0:
				out.append([p[0], float(p[1]) + rng.randf_range(0.2, 0.6)])
	return out
