"""Doku içe aktarma ayarları: harita görüntüleri kayıplı + mipmap, sprite sayfaları mipmap,
derinlik görüntüleri kayıpsız ve mipmapsiz (bayt değerleri bozulmamalı)."""
import glob, re, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def setp(path, **kv):
    s = open(path).read()
    for k, v in kv.items():
        s = re.sub(r"^%s=.*$" % re.escape(k), "%s=%s" % (k, v), s, flags=re.M)
    open(path, "w").write(s)


for f in ["assets/map/day.jpg.import", "assets/map/night.jpg.import"]:
    if os.path.exists(f):
        setp(f, **{"compress/mode": 1, "compress/lossy_quality": 0.88, "mipmaps/generate": "true"})
for f in ["assets/map/depth.png.import", "assets/map/ground.png.import"]:
    if os.path.exists(f):
        setp(f, **{"compress/mode": 0, "mipmaps/generate": "false", "process/fix_alpha_border": "false"})
for f in glob.glob("assets/characters/*.png.import") + glob.glob("assets/props/*.png.import"):
    setp(f, **{"compress/mode": 0, "mipmaps/generate": "true"})
print("ok")
