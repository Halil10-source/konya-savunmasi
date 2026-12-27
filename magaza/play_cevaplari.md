# Play Console cevapları – sürüm 0.27

Cevaplar oyunun bugünkü koduna göre hazırlandı. **SOR** yazanlar oyunun sahibinin kararıdır.

## Uygulama oluşturma
| Alan | Cevap |
|---|---|
| Uygulama adı | Son Tren: Haydarpaşa |
| Varsayılan dil | İngilizce (en-US); Türkçe (tr-TR) çeviri olarak eklenir. Türkçe telefonda Türkçe, diğer bütün ülkelerde İngilizce sayfa görünür. |
| Uygulama / oyun | Oyun |
| Ücretsiz / ücretli | Ücretsiz. Ücretsiz yayımlanan uygulama sonradan ücretliye çevrilemez; “reklamları kaldır” uygulama içi ürün olarak eklenebilir. |
| Paket adı | org.sontren.haydarpasa |

İngilizce varsayılan dil olduğunda ad alanına “Last Train: Haydarpaşa”, Türkçe sayfaya “Son Tren: Haydarpaşa” yazılır.

## Mağaza ayarları
| Alan | Cevap |
|---|---|
| Kategori | Oyun → Strateji. **SOR:** Aksiyon da olur; tahkimat ve kaynak yönetimi ağır bastığı için Strateji öneriliyor. |
| Etiketler | Kule savunması, Zombi, Hayatta kalma, Çevrimdışı, Tek oyunculu (Console’daki listede hangileri varsa) |
| İletişim e-postası | **SOR:** Oyunun sahibi kendisi yazar; mağaza sayfasında herkese görünür. |
| Web sitesi, telefon | Boş bırakılabilir |

## Uygulama içeriği
| Bölüm | Cevap |
|---|---|
| Gizlilik politikası | `gizlilik.html` metninin yayımlandığı adres (aşağıya bakın) |
| Uygulama erişimi | Bütün işlevler özel erişim olmadan kullanılabilir; giriş ya da hesap yok |
| Reklamlar | **Hayır, reklam içermiyor.** AdMob sürümü yüklenmeden önce “Evet” yapılır. |
| Reklam kimliği | Hayır, kullanmıyor. AdMob ile “Evet – reklamcılık” olur. |
| Hedef kitle | **SOR:** Öneri yalnız 18 yaş ve üzeri. Kan, uzuv kopması ve insan düşmanlar var. |
| Çocukların ilgisini çekebilir mi | Hayır |
| Haber uygulaması | Hayır |
| Devlet uygulaması | Hayır |
| Finansal özellikler | Hiçbiri |
| Sağlık özellikleri | Hiçbiri |

## Veri güvenliği
| Soru | Cevap |
|---|---|
| Uygulama kullanıcı verisi topluyor ya da paylaşıyor mu | **Hayır** |
| Hesap oluşturma | Yok |

Dayanak: kodda ağ çağrısı yok, INTERNET izni yok, kayıtlar yalnız telefonda ve buluta yedekleme kapalı. AdMob eklenince bu form yeniden doldurulur (cihaz kimliği, yaklaşık konum, etkileşim, tanılama).

## İzinler
Yalnız `android.permission.VIBRATE`. Ayrı beyan isteyen izin yok.

## İçerik derecelendirme anketi (IARC)
Kategori: **Oyun**. E-posta: oyunun sahibi yazar.

| Konu | Cevap |
|---|---|
| Şiddet var mı | Evet |
| Kime karşı | İnsan biçimli yaratıklara (zombi) ve insanlara (trene saldıran silahlı yağmacılar) |
| Şiddetin görünüşü | Gerçekçi çizim, tepeden görünüş |
| Kan | Evet; yerde iz bırakır |
| Uzuv kopması, parçalanma | Evet |
| Savunmasız insanlara şiddet, işkence, cinsel şiddet | Hayır. Oyuncu sivilleri korur. **Not:** korunamayan kurtulanlar zombilere yenilebilir. |
| Korku | Evet; karanlık atmosfer, zombiler, ani sesler |
| Cinsellik, çıplaklık | Hayır |
| Küfür, hakaret | Hayır |
| Uyuşturucu, alkol, tütün | Hayır; metinlerde ve seslendirmede geçmiyor |
| Kumar, şans oyunu | Hayır. Ücretli sandık yok. |
| Oyuncular arası iletişim, içerik paylaşma | Hayır |
| Konum paylaşma | Hayır |
| Uygulama içi satın alma | Hayır; “reklamları kaldır” gelince anket yenilenir |
| Nefret, ayrımcılık, gerçek olay ya da kişi | Hayır; hikâye kurgudur, tarih ve gerçek kişi geçmez |

Beklenen sonuç yüksek yaş sınırıdır (PEGI 16–18, ESRB Mature gibi); kesin sonucu anket verir.

## Gizlilik politikasının adresi
1. **Öneri: Google Sites.** Oyunun sahibinin Google hesabıyla ücretsiz bir sayfa açılır, `gizlilik.html` içindeki metin yapıştırılır, “Herkes” görebilir yapılıp yayımlanır. Depodan bağımsız olduğu için depo gizliye alınsa da bozulmaz.
2. GitHub Pages: sayfa hazır olduğundan hızlıdır, ama depo herkese açık kalmak zorundadır ve adreste GitHub kullanıcı adı görünür.

**SOR:** Oyunun deposu şu an herkese açık. Kod, çizimler ve sesler indirilebilir. Oyun para kazanacağı için yayından önce gizliye alınması önerilir.

## Yayın kanalı
Kapalı test. 13 Kasım 2023’ten sonra açılan kişisel hesaplarda üretime başvurmak için en az 12 testçinin 14 gün kesintisiz katılması gerekir. Testçi listesini oyunun sahibi kurar.
