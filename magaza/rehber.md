# Google Play’e yükleme – adım adım (0.27)

## Klasörde ne var
| Dosya | Nereye |
|---|---|
| `simge/simge_512.png` | Uygulama simgesi (iki dilde aynı) |
| `tr/kapak_1024x500.png`, `en/kapak_1024x500.png` | Öne çıkan grafik |
| `tr/ekran_*.png`, `en/ekran_*.png` | Telefon ekran görüntüleri (dil başına 8 adet, 1920×1080); aynı dosyalar 7 inç ve 10 inç tablet alanına da yüklenir |
| `metin_tr.md`, `metin_en.md` | Ad, kısa ve tam açıklama, sürüm notları |
| `gizlilik.html` | Gizlilik politikası (Türkçe ve İngilizce, tek sayfa) |
| `play_cevaplari.md` | Console’daki formların cevapları |

## Oyun dosyasını birleştir
AAB, sohbetten gönderilebilsin diye iki parçadır: `SonTren-Haydarpasa-0.27.aab.001` ve `.002`. İkisini ve `birlestir.bat` dosyasını aynı klasöre koyun.
- **Windows:** `birlestir.bat` dosyasına çift tıklayın. Sonunda yazan SHA-256 değeri “Beklenen” satırıyla aynı olmalı. (7-Zip ile `.001` dosyasını açmak da aynı işi görür.)
- **Mac / Linux:** `cat SonTren-Haydarpasa-0.27.aab.001 SonTren-Haydarpasa-0.27.aab.002 > SonTren-Haydarpasa-0.27.aab`

Play Console’a yalnız birleşen `.aab` yüklenir.

## Sıra
1. **Uygulama oluştur:** ad, varsayılan dil İngilizce, oyun, ücretsiz.
2. **Uygulama içeriği:** `play_cevaplari.md` tablosundaki cevaplar. Gizlilik sayfası önce yayımlanır, adresi buraya yazılır.
3. **Mağaza girişi:** önce İngilizce metin ve görseller, sonra “Çeviri ekle → Türkçe” ile Türkçe takım.
4. **Play Uygulama İmzalama:** açık kalsın, Google anahtarı kendisi üretsin. AAB, yanındaki yükleme anahtarıyla imzalıdır.
5. **Test → Kapalı test → yeni sürüm:** `SonTren-Haydarpasa-0.27.aab` yüklenir, sürüm notları iki dilde yapıştırılır, ülkeler seçilir.
6. **Testçiler:** e-posta listesi ya da Google Grubu eklenir, katılım bağlantısı testçilere gönderilir. En az 12 kişi katılmış ve 14 gün boyunca ayrılmamış olmalı.
7. **İncelemeye gönder.** Yeni hesaplarda inceleme birkaç gün sürebilir.
8. 14 gün dolunca Console’da “Üretime erişim için başvur” açılır.

## Güncellemeler
Her yeni dosyada sürüm kodu bir artar (0.27 = 27, sıradaki 28). Aynı yükleme anahtarı kullanılır. Testçilerin 14 günü güncellemeyle sıfırlanmaz; testten ayrılmaları sıfırlar.

## Yükleme anahtarı
`yukleme.p12` ve parola dosyası depoda yoktur ve hiçbir yere yazılmamıştır. İki ayrı yerde saklayın (örneğin bir USB bellek ve şifreli bir bulut klasörü). Kaybolursa Console’dan yükleme anahtarı sıfırlanabilir; oyun kaybedilmez.
