# Konya Savunması

Türkiye'nin şehirlerinde geçen, Godot ile yapılan bir mobil zombi savunma oyunu.
İlk bölüm: **Konya – Alaaddin Tepesi**.

## Oyun

- **Gündüz:** 8 saatin var. Benzin, cephane, malzeme ve yeni hayatta kalanlar ararsın;
  barikatları onarır, ekibi üç savunma noktasına dağıtır, atölyeden silah alırsın.
- **Gece:** Zombiler şehrin üç yönünden tepeye yürür. Ekip barikatlardan kendiliğinden ateş eder,
  sen de zombilere dokunarak ateş edersin. Barikat yıkılırsa zombiler kampa yürür, kamp düşerse oyun biter.
- **Şehirden çıkış:** 60 L benzin toplayınca son geceyi başlatırsın. Sabaha kadar dayanırsan bölüm biter.

Bilgisayarda: tıkla = ateş, `1`/`2`/`3` = silah, `R` = şarjör.

## Çalıştırma

1. [Godot 4.8](https://godotengine.org/download)'i indir.
2. Godot'da **İçe Aktar** ile bu klasördeki `project.godot` dosyasını aç.
3. `F5` ile oyunu başlat.

## Klasörler

| Dosya | Ne işe yarar |
|---|---|
| `scripts/data.gd` | Bütün sayılar: zombi canları, silahlar, benzin hedefi, gece zorluğu. Denge ayarı buradan yapılır. |
| `scripts/game.gd` | Oyun akışı: gündüz, gece, ateş etme, kazanma/kaybetme. |
| `scripts/zombie.gd` | Zombi davranışı ve çizimi. |
| `scripts/defense_point.gd` | Barikat ve başındaki ekip. |
| `scripts/hud.gd` | Arayüz: üst çubuk, silah düğmeleri, gündüz paneli, giriş ve bitiş ekranları. |
| `scripts/map.gd` | Geçici harita çizimi (gerçekçi harita gelince değişecek). |
| `scripts/fx.gd` | Mermi izi, namlu ateşi, kan ve ceset efektleri. |
| `tools/build_web.sh` | Tarayıcı sürümünü `build/web` klasörüne çıkarır. |

## Test

Kendi kendine oynayan test modu, oyunu ekransız çalıştırıp her gecenin özetini yazar:

```bash
godot --headless --path . -- --auto
```

## Yol haritası

- [x] Konya prototipi: 3 savunma noktası, 3 silah, 4 zombi tipi, gündüz/gece döngüsü, benzin hedefi
- [ ] OpenStreetMap + Blender ile gerçek Konya yerleşimine dayalı, önceden çizilmiş gerçekçi harita
- [ ] Gerçekçi asker ve zombi görselleri, ses ve müzik
- [ ] Android APK
- [ ] Şehir haritası ve sıradaki şehirler
