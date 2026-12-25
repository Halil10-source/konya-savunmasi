# Son Tren: Haydarpaşa

İstanbul'da, Haydarpaşa Garı önünde geçen izometrik bir zombi siper savunma oyunu (Godot 4, Android yatay).
Sahneler Blender'da modellenip render edilmiş diorama görünümlü haritalardır.

## Oyun

- **Gece – siper:** Kahraman garın terasında sabit durur. Nişangâhı sürüklersin; çemberin içine giren zombilere
  kahraman kendiliğinden ateş eder (şarjör, değiştirme süresi). Adamlar terastaki ve siper hattındaki mevzilerden,
  makineli tüfekler yuvalardan ateş eder. Zombiler caddenin ucundan gelir ve siperi döver. Siper yedi bölümdür; her bölüm
  altı aşamada dökülür (sağlam → çatlak → sökük → delik → yarı yıkık → yarılmış), kopan torba, kalas, sac ve beton yere düşüp kalır.
  Yarılan bölümden geçen zombiler merdivenden terasa, adamlara saldırır. Kahraman düşerse oyun biter. Son zombi ölünce şafak söker.
- **Ekip:** İlk gece kahraman yalnızdır. İkinci geceden sonra, boş yatak varsa, sokaktan biri gara koşar; siperin ortasındaki geçit ona açılır,
  sağ varırsa ekibe katılır. Geçit açıkken zombi de geçer. Penceredeki keskin nişancı da böyle gelir (3. geceden sonra).
- **Gündüz – üs:** Siperlerin arkasında, raylardaki vagonlar üssün binalarıdır. Vagona dokununca panel açılır:
  - **Atölye:** silah hasarı, atış hızı, şarjör; kritik, delici, seri ve yanıcı/patlayıcı mermi;
    siper kademesi (hurda → tahta → kum torbası → beton → çelik), dikenli tel, mayın, varil,
    makineli tüfek yuvası, el bombası, molotof.
  - **Koğuş:** yatak (her yatağa bir adam), atış eğitimi, yelek ve kask.
  - **Revir:** kahramanın canı, yaralı bakımı.
  - **Depo:** toplanan hurda, cephane.
  - **Lokomotif:** beş onarım (kazan, ocak, biyel, fren, kömür). Bitince son gece başlar; sabaha çıkarsan son tren kalkar.
- **Devler:** Beşinci gecelerde Dev, Yol Ustası ve Dalgıç sırayla gelir. 7, 12 ve 17. gecelerde bölge devleri çıkar; her birinin zayıf anı vardır:
  Kazancı (ocak kapağı açıkken hasar katlanır, ölürken kazanı patlar), Çengelci (kancasını sipere takıp söker, zincir gerginken yüklenince kopar),
  Anonsçu (çığlığı yatan ölüleri kaldırır, dört hoparlörü kırılınca susar). 20. geceden sonra ikişer, son gece üç bölge devi birden gelir.
- **Sonsuz savunma:** 3. geceyi atlatınca ana menüde açılır. Gündüz yoktur; her dalgadan sonra sandıktan çıkan üç karttan biri
  bedava alınır, ötekiler ve onarım hurdayla. Kahraman düşünce puan rekor tablosuna yazılır. Kaydı ayrıdır (`user://sonsuz.json`).
- **Rekorlar ve başarımlar:** silinmeyen sicilde durur (`user://sicil.json`); başarımların hurda ödülü o anki oyuna eklenir.

## Yapı

- `scripts/game.gd` oyun akışı ve kayıt, `front.gd` gece savaşı, `back.gd` gündüz üssü, `hud.gd` arayüz,
  `barricade.gd` siper, `fx.gd` efektler, `sfx.gd` sentez sesler, `iso.gd` izdüşüm.
- `giants.gd` bölge devlerinin huyları; çizimleri `tools/blender/giants.py`, sahaya düşen parçaları `giant_props.py`, sesleri `tools/gen_sfx_giants.py`.
- `special.gd` özel geceler (tramvay sürüsü, frensiz kamyon, sisteki dev, yaralı grubu) ve gara koşan sağ kalanlar; kamyonun çizimi
  `tools/blender/build_truck.py` (devrilme fiziği içinde) ve `truck_spill.py` (saçılan yük), sesleri `tools/gen_sfx_special.py`.
- `lang.gd`, `lang_table.gd` dil: metinler koda Türkçe yazılır, İngilizcesi `assets/lang/en.json` içindedir. Telefonun dili Türkçe değilse
  oyun İngilizce açılır; ayarlardan değişir. Yeni metin ekleyince `python3 tools/lang.py` eksikleri söyler.
- `radio.gd` telsiz konuşmaları ve sabah olaylarının sesli sözleri (iki dilde); sesler `tools/gen_voice.py` ile çevrimdışı üretilir (`assets/voice`).
- `endless.gd` sonsuz savunma ve kartlar, `career.gd` sicil ve başarımlar, `boards.gd` bunların ekranları, `store.gd` kayıt dosyaları.
- `tools/blender/`: `build_front.py` (gece sahnesi), `build_back.py` (üs), `build_barricade.py` (siper atlası),
  `turrets.py` (makineli, bombaatar ve havan mürettebatı), `build_props.py`, `build_characters.py`. Blender 5 `bpy` ile çalışır.
- `tools/build_web.sh`: web sürümünü `build/web` altına çıkarır.
- APK: Godot içe aktarımı → `tools/astc_rdo.py` (dokuları küçültür) → Android dışa aktarımı → `tools/pack_apk.py` → imza.
