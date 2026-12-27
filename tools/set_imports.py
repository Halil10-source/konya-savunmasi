"""Doku içe aktarma ayarları: harita görüntüleri kayıplı + mipmap, sprite sayfaları mipmap,
derinlik görüntüleri kayıpsız ve mipmapsiz (bayt değerleri bozulmamalı)."""
import glob, re, os, sys
WEB = "--web" in sys.argv      # web kopyası: dokular ekran kartında açık durur ama indirme beşte bire iner
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def setp(path, **kv):
    s = open(path).read()
    if WEB and kv.get("compress/mode") == 2 and not path.endswith(".wav.import"):
        kv = dict(kv, **{"compress/mode": 1, "compress/lossy_quality": 0.82})
    for k, v in kv.items():
        s = re.sub(r"^%s=.*$" % re.escape(k), "%s=%s" % (k, v), s, flags=re.M)
    open(path, "w").write(s)


# cephe haritasının gündüz ve gecesi (tools/pack_front.py): ekran kartında sıkışık; derinlik ve zemin .bin olarak kalır
maps = glob.glob("assets/scenes/*/s?/*.webp.import")
# üs: durağan kamp (base), 25 tren adımı katmanı (tNN), kalkış katmanı (loco)
maps += glob.glob("assets/scenes/back*/base.png.import") + ["assets/scenes/back/loco.png.import"] + glob.glob("assets/scenes/back*/t[0-9][0-9].png.import")
for f in maps:
    if os.path.exists(f):
        # ekran kartında sıkışık (ASTC 4x4 / BC7): bellek dörtte bir, sahne geçişinde WebP çözme beklemesi yok
        # tren katmanları (aynı anda yalnız biri bellekte) dosyada yer kaplamasın: yüksek nitelikli WebP
        small = re.search(r"back\w*/(t\d\d|loco)\.png", f)
        # sokağın gündüz hali gece yalnız ışık hesabında okunur: ETC2 yeter, yarı yer tutar
        hq = "false" if f.endswith("/day.webp.import") else "true"
        setp(f, **{"compress/mode": 1 if small else 2, "compress/lossy_quality": 0.82 if WEB else 0.9, "compress/high_quality": hq, "mipmaps/generate": "true"})
for f in glob.glob("assets/scenes/**/depth.png.import", recursive=True) + glob.glob("assets/scenes/**/ground.png.import", recursive=True):
    setp(f, **{"compress/mode": 0, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
if os.path.exists("assets/scenes/back/loco_d.png.import"):
    setp("assets/scenes/back/loco_d.png.import", **{"compress/mode": 0, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
# yol savaşı (tools/pack_ride.py): akan arazi ve tren ekran kartında sıkışık
for f in glob.glob("assets/scenes/ride/*.webp.import"):
    setp(f, **{"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "true", "process/fix_alpha_border": "false" if f.endswith("_n.webp.import") else "true"})
# üs derinlikleri oyunda işlemcide birleştirilir (Image.blit_rect): doku değil Image olarak içe aktarılır
for f in glob.glob("assets/scenes/back*/base_d.webp") + glob.glob("assets/scenes/back*/t[0-9][0-9]_d.webp"):
    im = f + ".import"
    if not os.path.exists(im) or 'importer="image"' not in open(im).read():
        open(im, "w").write('[remap]\n\nimporter="image"\ntype="Image"\n\n[deps]\n\nsource_file="res://%s"\n\n[params]\n' % f)
# karakter sayfaları: gece sayfalarının rengi ekran kartında sıkışık durur (ASTC 4x4 / BC7: piksel başına 1 bayt,
# renk farkı 40 dB üstü); telefonda bir gecenin bütün sayfaları aynı anda bellekte kalabilsin diye.
for f in glob.glob("assets/characters/*.png.import"):
    if f.endswith("_a.png.import"):      # normal ve arkadaki gövde parlaklığı: ekran kartında sıkışık
        setp(f, **{"compress/mode": 2, "compress/high_quality": "true", "compress/normal_map": 2, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
    elif f.endswith(("_u.png.import", "_f.png.import")):
        # uzuv kodu ve akış: bayt değerleri bozulmamalı
        setp(f, **{"compress/mode": 0, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
    elif f.endswith("_n.png.import"):
        setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.92, "mipmaps/generate": "false"})
    else:
        setp(f, **{"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "false"})
for f in glob.glob("assets/ui/portraits/*.png.import") + glob.glob("assets/ui/guns/*.png.import"):
    setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.92, "mipmaps/generate": "true"})
for f in glob.glob("assets/gibs/*.png.import"):
    if f.endswith("/gibs.png.import"):      # kopan parçaların rengi: ekran kartında sıkışık
        setp(f, **{"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "false"})
        continue
    setp(f, **{"compress/mode": 0, "mipmaps/generate": "true" if "blood" in f else "false"})
for f in glob.glob("assets/props/*.png.import"):
    big = "turrets" in f
    setp(f, **{"compress/mode": 2 if big else 1, "compress/high_quality": "true", "compress/lossy_quality": 0.92, "mipmaps/generate": "true"})
# siper atlasları (gündüz + gece): ekran kartında sıkışık durur, bellek dörtte bire iner
for f in glob.glob("assets/barricade/*.png.import"):
    if f.endswith("_k.png.import"):      # kar maskesi tek kanallı: sıkıştırma ASTC 8x8 seçip boyu 8'in katına esnetir, kar torbalara göre kayar
        setp(f, **{"compress/mode": 0, "compress/high_quality": "false", "mipmaps/generate": "true"})
        continue
    setp(f, **{"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "true"})      # ASTC 4x4: ETC2 ile aynı bellek, daha net

# patlama/ateş kareleri önçarpılmış alfa taşır: kenar düzeltmesi rengi bozar, kapalı olmalı
for f in glob.glob("assets/fx/*.png.import"):
    if re.search(r"/(noise|tile|rain|snow)\.png", f):      # gürültü ve yağış dokuları veri gibi okunur: kayıpsız kalır
        setp(f, **{"compress/mode": 0, "mipmaps/generate": "true", "process/fix_alpha_border": "false"})
        continue
    if re.search(r"/(he|burst|pool|wreck|drum|body|jet)\d+\.png", f):      # büyük kare kitapları ekran kartında sıkışık
        setp(f, **{"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
        continue
    if re.search(r"/(hook|chain|horn|spill)\.png", f):      # çengelcinin zinciri, kopan hoparlör, kamyonun yükü: küçük, kayıpsız
        setp(f, **{"compress/mode": 0, "mipmaps/generate": "true", "process/fix_alpha_border": "true"})
        continue
    if re.search(r"/truck(_n)?\.png", f):      # devrilen kamyon (gündüz + gece ışığı)
        setp(f, **{"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "true", "process/fix_alpha_border": "true"})
        continue
    mip = "true" if re.search(r"/(crater|scorch\d)\.png", f) else "false"      # yerde küçülerek çizilen izler
    setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.92, "mipmaps/generate": mip, "process/fix_alpha_border": "true" if "crater" in f else "false"})

# hikâye resimleri ve yolculuk haritası: tam ekran, birer birer açılır
for f in glob.glob("assets/ui/story/*.webp.import"):
    setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.9, "mipmaps/generate": "false"})

# olay, kart ve sefer fotoğrafları: kaynağı zaten sıkışık fotoğraf, kayıpsız saklamak dört kat yer yer
for d in ("events", "cards", "places"):
    for f in glob.glob("assets/ui/%s/*.webp.import" % d):
        setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.92, "mipmaps/generate": "false"})

# sesler: kısa sesler QOA sıkıştırmalı WAV, döngüler/müzik döngülü OGG
for f in glob.glob("assets/sfx/*.wav.import"):
    setp(f, **{"compress/mode": 2})
for f in glob.glob("assets/sfx/*.ogg.import"):
    setp(f, **{"loop": "true"})
print("ok")
