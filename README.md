# Konya Savunması

Türkiye'nin şehirlerinde geçen, Godot ile yapılan bir mobil zombi savunma oyunu.
İlk bölüm: **Konya – Alaaddin Tepesi**.

## Oyun

- **Gündüz:** 8 saatin var. Benzin, cephane, malzeme ve yeni sağ kalanlar ararsın;
  barikatları onarır, ekibi üç mevziye dağıtır (her mevziye en fazla 4 kişi), atölyeden silah alırsın.
- **Gece:** Zombiler şehrin üç sokağından tepeye yürür. Komutanı mevziler arasında gezdirirsin;
  komutan tepedeki yürüyüş yolundan, merdivenlerden ve barikatların yanındaki kapılardan geçer,
  kasaların, ağaçların ve araçların etrafından dolaşır. Ateşi komutanın bulunduğu yerden açarsın (menzil yaklaşık 23 m),
  yanındaki ekip daha hızlı ateş eder. Gece ortasında sokaktan tepeye koşan sağ kalanlar gelir;
  kampa ulaşınca onları mevzilere yerleştirirsin.
- **Zombiler:** Sokaklardaki araçların, çöp konteynerlerinin ve binaların etrafından dolaşır;
  tepeye sadece mevzilerden girebilir. Barikat yıkılırsa içeri girip yollarındaki ekibe ve kampa saldırır.
  Kamp ya da komutan düşerse oyun biter.
- **Şehirden çıkış:** 60 L benzin toplayınca son geceyi başlatırsın. Sabaha kadar dayanırsan bölüm biter.

Dokunmatik: zombiye dokun = ateş, tepede boş bir yere dokun = komutan oraya yürür, sürükle = haritayı kaydır,
iki parmak = yakınlaştır, sol alttaki düğmeler = komutanı mevziye gönder ve ekibi yerleştir.
Bilgisayarda ayrıca: `1`/`2`/`3` silah, `R` şarjör, `Q`/`W`/`E` komutanı mevziye, `C` kampa gönderir,
fare tekerleği yakınlaştırır, ok tuşları kaydırır, `H` komutana odaklar,
`N` yürüme ızgarasını gösterir (kırmızı: kimse geçemez, mavi: sadece zombiler geçemez).

## Görseller: gerçekçi izometrik

Harita ve karakterler Blender'da (Cycles) 3D olarak kurulup oyunun izometrik kamerasıyla render edilir.
Oyun mantığı düz zeminde (x, y) ve yükseklikte (z) çalışır; `scripts/iso.gd` dünyayı Blender kamerasıyla
birebir aynı formülle ekrana yansıtır (1 m = 24 px, kamera 35° yukarıdan, 45° çapraz).

- Harita (`assets/map`): gündüz ve gece görüntüsü, ayrıca sahne ve zemin derinlik görüntüleri. Karakter
  shader'ı (`shaders/actor.gdshader`) her pikselde derinliği karşılaştırır: ağaç, duvar, bina, araba arkasında
  kalan karakter renkli silüet olarak görünür; yerdeki kan ve cesetler araçların altında kalır.
  Gece karakterler bulundukları yerin ışığına göre (sokak lambası, kamp ateşi, yanan araç) aydınlanır.
- Karakterler (`assets/characters`): komutan, üç sağ kalan, sivil ve dört zombi tipi; 8 yön, yürüme,
  ateş/saldırı, bekleme ve ölü kareleri.
- Barikat parçaları (`assets/props`): kum torbası ve ahşap kapı.

Yeniden üretmek (Blender 4.x/5.x Python modülü `bpy` ile):

```bash
godot --headless --path . --script res://tools/export_level.gd     # yerleşimi tools/blender/level.json'a yazar
python tools/blender/build_map.py --out assets/map --samples 32     # gündüz, gece, derinlik (render sonrası day/night .png -> .jpg)
python tools/blender/build_characters.py --out assets/characters
python tools/blender/build_props.py --out assets/props
python tools/set_imports.py                                          # doku içe aktarma ayarları
```

Yerleşimi (`level_konya.gd`) değiştirirsen haritayı yeniden render etmek gerekir; yol bulma ve görüntü
aynı listeden üretildiği için birbirini tutar.

## Çalıştırma

1. [Godot 4.8](https://godotengine.org/download)'i indir.
2. Godot'da **İçe Aktar** ile bu klasördeki `project.godot` dosyasını aç.
3. `F5` ile oyunu başlat.

## Klasörler

| Dosya | Ne işe yarar |
|---|---|
| `scripts/data.gd` | Bütün sayılar: zombi canları, silahlar, birim hızları, benzin hedefi, gece zorluğu. Denge ayarı buradan yapılır. |
| `scripts/level_konya.gd` | Konya bölümünün yerleşimi: duvarlar, merdivenler, mevziler, ağaçlar, araçlar, binalar. Çizim de yol bulma da bu listeyi kullanır. |
| `scripts/nav.gd` | Yürüme ızgarası ve A* yol bulma; dost, küçük zombi ve iri zombi için ayrı boşluk payı. |
| `scripts/game.gd` | Oyun akışı: gündüz, gece, komutan, ekip yerleşimi, gece kurtarmaları, ateş etme, kazanma/kaybetme. |
| `scripts/unit.gd` | Komutan ve sağ kalanlar: yol izleme, mevzide ateş, animasyon. |
| `scripts/zombie.gd` | Zombi davranışı: sokaktan barikata, barikat yıkılınca kampa; kalabalıkta birbirini itme. |
| `scripts/defense_point.gd` | Mevzi barikatı: kum torbaları ve dostların geçtiği ahşap kapı. |
| `scripts/hud.gd` | Arayüz: üst çubuk, silah düğmeleri, gece komuta paneli, gündüz paneli, giriş ve bitiş ekranları. |
| `scripts/map_iso.gd` | Render edilmiş harita, gündüz/gece geçişi ve shader'ların ortak dokuları. |
| `scripts/iso.gd` | İzometrik izdüşüm: dünya ↔ ekran, dokunulan noktanın zemini, çizim sırası. |
| `scripts/actor_view.gd` | Karakter sprite'ı: yön, kare, derinlik testli malzeme. |
| `tools/blender/` | Harita, karakter ve barikat render betikleri. |
| `scripts/overlay.gd` | Komutanın rotası, hedef işareti, menzil çemberi ve yürüme ızgarası görünümü. |
| `scripts/fx.gd` | Mermi izi, namlu ateşi, kan ve ceset efektleri. |
| `tools/build_web.sh` | Tarayıcı sürümünü `build/web` klasörüne çıkarır. |

## Test

Kendi kendine oynayan test modu, oyunu ekransız çalıştırıp her gecenin özetini yazar:

```bash
godot --headless --path . -- --auto
```

Özette "engel ihlali" sayısı, bir birimin engel üstünde yakalandığı kare sayısıdır; 0 olmalı.

Yol testi: her mevzi arasında komutan yolunu, her sokaktan zombi yolunu ve barikatlar yıkıldığında kampa giden yolu dener:

```bash
godot --headless --path . -- --navtest
```

## Yol haritası

- [x] Konya prototipi: 3 savunma noktası, 3 silah, 4 zombi tipi, gündüz/gece döngüsü, benzin hedefi
- [x] Komutan, mevziler arası gerçekçi yürüyüş yolları, gece kurtarılan sağ kalanlar, engellerin etrafından dolaşan zombiler
- [x] Blender'da render edilmiş gerçekçi izometrik harita, 3D modelden render edilmiş asker ve zombiler
- [ ] OpenStreetMap ile gerçek Konya sokak yerleşimi, daha ayrıntılı karakter modelleri
- [ ] Ses ve müzik
- [ ] Android APK
- [ ] Şehir haritası ve sıradaki şehirler
