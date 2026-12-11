# Konya Savunması

Türkiye'nin şehirlerinde geçen, Godot ile yapılan bir mobil zombi savunma oyunu.
İlk bölüm: **Konya – Alaaddin Tepesi**.

## Oyun

- **Gündüz:** 8 saatin var. Benzin, cephane, malzeme ve yeni sağ kalanlar ararsın;
  barikatları onarır, ekibi üç mevziye dağıtır (her mevziye en fazla 4 kişi), atölyeden silah alırsın.
- **Gece:** Zombiler şehrin üç sokağından tepeye yürür. Komutanı mevziler arasında gezdirirsin;
  komutan tepedeki yürüyüş yolundan, merdivenlerden ve barikatların yanındaki kapılardan geçer,
  kasaların, ağaçların ve araçların etrafından dolaşır. Ateşi komutanın bulunduğu yerden açarsın (menzil 300 px),
  yanındaki ekip daha hızlı ateş eder. Gece ortasında sokaktan tepeye koşan sağ kalanlar gelir;
  kampa ulaşınca onları mevzilere yerleştirirsin.
- **Zombiler:** Sokaklardaki araçların, çöp konteynerlerinin ve binaların etrafından dolaşır;
  tepeye sadece mevzilerden girebilir. Barikat yıkılırsa içeri girip yollarındaki ekibe ve kampa saldırır.
  Kamp ya da komutan düşerse oyun biter.
- **Şehirden çıkış:** 60 L benzin toplayınca son geceyi başlatırsın. Sabaha kadar dayanırsan bölüm biter.

Dokunmatik: zombiye dokun = ateş, tepede boş bir yere dokun = komutan oraya yürür, sol alttaki
düğmeler = komutanı mevziye gönder ve ekibi yerleştir.
Bilgisayarda ayrıca: `1`/`2`/`3` silah, `R` şarjör, `Q`/`W`/`E` komutanı mevziye, `C` kampa gönderir,
`N` yürüme ızgarasını gösterir (kırmızı: kimse geçemez, mavi: sadece zombiler geçemez).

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
| `scripts/unit.gd` | Komutan ve sağ kalanlar: yol izleme, mevzide ateş, çizim. |
| `scripts/zombie.gd` | Zombi davranışı: sokaktan barikata, barikat yıkılınca kampa; kalabalıkta birbirini itme. |
| `scripts/defense_point.gd` | Mevzi barikatı: kum torbaları ve dostların geçtiği ahşap kapı. |
| `scripts/hud.gd` | Arayüz: üst çubuk, silah düğmeleri, gece komuta paneli, gündüz paneli, giriş ve bitiş ekranları. |
| `scripts/map.gd` | Geçici harita çizimi (gerçekçi harita gelince değişecek). |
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
- [ ] OpenStreetMap + Blender ile gerçek Konya yerleşimine dayalı, önceden çizilmiş gerçekçi harita
- [ ] Gerçekçi asker ve zombi görselleri, ses ve müzik
- [ ] Android APK
- [ ] Şehir haritası ve sıradaki şehirler
