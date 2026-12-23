"""Silah yuvası karelerini (src_art/turrets/turret_*.png) oyunun tek atlasına dizer: assets/props/turrets.png + turrets.json.

Kaynak sayfa: satır = yön (16), sütun = kare (0 bekleme, 1 ateş, havanda 2 = doldurma); tools/blender/turrets.py çizer.
Kullanım: python3 tools/pack_turrets.py
"""
import json
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src_art", "turrets")
F, COLS, ND = 160, 8, 16
SUF = ["", "_f", "_l"]

cells = []
for kind in ("mg", "agl", "mortar"):
    im = Image.open(os.path.join(SRC, "turret_%s.png" % kind)).convert("RGBA")
    assert im.height == ND * F and im.width % F == 0, (kind, im.size)
    for c in range(im.width // F):
        for d in range(ND):
            cells.append(("%s%s_%d" % (kind, SUF[c], d), im.crop((c * F, d * F, (c + 1) * F, (d + 1) * F))))
rows = -(-len(cells) // COLS)
out = Image.new("RGBA", (COLS * F, rows * F))
meta = {"scale": 1.5, "dirs": ND, "frames": {}}
for i, (name, im) in enumerate(cells):
    x, y = i % COLS * F, i // COLS * F
    out.paste(im, (x, y))
    meta["frames"][name] = {"rect": [x, y, F, F], "anchor": [F * 0.5, F * 0.62]}
out.save(os.path.join(ROOT, "assets", "props", "turrets.png"))
json.dump(meta, open(os.path.join(ROOT, "assets", "props", "turrets.json"), "w"), indent=0)
print("turrets.png", out.size, len(cells), "kare")
