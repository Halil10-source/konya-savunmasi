"""Doku içe aktarma ayarları: harita görüntüleri kayıplı + mipmap, sprite sayfaları mipmap,
derinlik görüntüleri kayıpsız ve mipmapsiz (bayt değerleri bozulmamalı)."""
import glob, re, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def setp(path, **kv):
    s = open(path).read()
    for k, v in kv.items():
        s = re.sub(r"^%s=.*$" % re.escape(k), "%s=%s" % (k, v), s, flags=re.M)
    open(path, "w").write(s)


maps = []
for k in ["day", "dusk", "night"]:
    maps.append("assets/scenes/front/%s.png.import" % k)
maps += glob.glob("assets/scenes/front/s*/day.png.import") + glob.glob("assets/scenes/front/s*/night.png.import")
# üs: durağan kamp (base), 25 tren adımı katmanı (tNN), kalkış katmanı (loco)
maps += ["assets/scenes/back/base.png.import", "assets/scenes/back/loco.png.import"] + glob.glob("assets/scenes/back/t[0-9][0-9].png.import")
for f in maps:
    if os.path.exists(f):
        setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.9, "mipmaps/generate": "true"})
for f in glob.glob("assets/scenes/**/depth.png.import", recursive=True) + glob.glob("assets/scenes/**/ground.png.import", recursive=True):
    setp(f, **{"compress/mode": 0, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
if os.path.exists("assets/scenes/back/loco_d.png.import"):
    setp("assets/scenes/back/loco_d.png.import", **{"compress/mode": 0, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
# üs derinlikleri oyunda işlemcide birleştirilir (Image.blit_rect): doku değil Image olarak içe aktarılır
for f in glob.glob("assets/scenes/back/base_d.png") + glob.glob("assets/scenes/back/t[0-9][0-9]_d.png"):
    im = f + ".import"
    if not os.path.exists(im) or 'importer="image"' not in open(im).read():
        open(im, "w").write('[remap]\n\nimporter="image"\ntype="Image"\n\n[deps]\n\nsource_file="res://%s"\n\n[params]\n' % f)
# karakter sayfaları büyük (16 yön x 20 kare): diskte kayıplı WebP (~1 MB); ekranda ~1:1 çizildiği için mipmap yok
# (bellek %33 az). Normal sayfaları (_n) oyunda kullanılmıyor, dışa aktarımdan çıkarılır.
for f in glob.glob("assets/characters/*.png.import"):
    setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.92, "mipmaps/generate": "false"})
for f in glob.glob("assets/props/*.png.import") + glob.glob("assets/barricade/*.png.import"):
    setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.92, "mipmaps/generate": "true"})

# patlama/ateş kareleri önçarpılmış alfa taşır: kenar düzeltmesi rengi bozar, kapalı olmalı
for f in glob.glob("assets/fx/*.png.import"):
    setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.92, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})

# sesler: kısa sesler QOA sıkıştırmalı WAV, döngüler/müzik döngülü OGG
for f in glob.glob("assets/sfx/*.wav.import"):
    setp(f, **{"compress/mode": 2})
for f in glob.glob("assets/sfx/*.ogg.import"):
    setp(f, **{"loop": "true"})
print("ok")
