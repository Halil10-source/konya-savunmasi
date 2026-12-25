"""Silah yuvası karelerini oyunun tek atlasına dizer: assets/props/turrets.png + turrets.json.

tools/blender/turrets.py her yön:kare hücresini ayrı PNG yazar. CELLS verilirse önce src_art/turrets/turret_*.png
sayfaları (satır = 16 yön, sütun = kare) yenilenir; atlas her zaman bu sayfalardan, boş kenarlar kırpılarak kurulur.
Kullanım: python3 tools/pack_turrets.py [CELLS_KLASÖRÜ]
"""
import json
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src_art", "turrets")
F, ND, SCALE, W, PAD = 256, 16, 1.9, 2560, 3
# kare ekleri: _f ateş, _g ateşin ikinci karesi, _i bakınma, _r/_s doldurma, _l havana bomba bırakma
SUF = {"mg": ["", "_f", "_g", "_i", "_r", "_s"], "agl": ["", "_f", "_g", "_i"], "mortar": ["", "_f", "_l"]}

if len(sys.argv) > 1:
    for kind, suf in SUF.items():
        sh = Image.new("RGBA", (F * len(suf), F * ND))
        for c in range(len(suf)):
            for d in range(ND):
                im = Image.open(os.path.join(sys.argv[1], "%s_%d_%d.png" % (kind, d, c))).convert("RGBA")
                assert im.size == (F, F), (kind, d, c, im.size)
                sh.paste(im, (c * F, d * F))
        sh.save(os.path.join(SRC, "turret_%s.png" % kind))

cells = []
for kind, suf in SUF.items():
    sh = Image.open(os.path.join(SRC, "turret_%s.png" % kind)).convert("RGBA")
    for c, s in enumerate(suf):
        for d in range(ND):
            im = sh.crop((c * F, d * F, (c + 1) * F, (d + 1) * F))
            bb = im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
            cells.append(("%s%s_%d" % (kind, s, d), im.crop(bb), bb))
order = sorted(range(len(cells)), key=lambda i: -cells[i][1].height)
x = y = row = 0
meta = {"scale": SCALE, "dirs": ND, "frames": {}}
place = []
for i in order:
    n, im, bb = cells[i]
    if x + im.width + PAD > W:
        x = 0; y += row; row = 0
    place.append((im, x, y))
    meta["frames"][n] = {"rect": [x, y, im.width, im.height], "anchor": [F * 0.5 - bb[0], round(F * 0.62 - bb[1], 2)]}
    x += im.width + PAD; row = max(row, im.height + PAD)
H = -(-(y + row) // 4) * 4
out = Image.new("RGBA", (W, H))
for im, x, y in place:
    out.paste(im, (x, y))
out.save(os.path.join(ROOT, "assets", "props", "turrets.png"))
json.dump(meta, open(os.path.join(ROOT, "assets", "props", "turrets.json"), "w"), indent=0)
print("turrets.png", out.size, len(cells), "kare")
