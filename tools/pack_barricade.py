"""Siper atlasını sıkılaştır: her kareyi dolu (alfa>0) alanına kırp, raf yöntemiyle yeniden paketle.
Her kare için [x, y, w, h, ox, oy] yazılır: ox/oy kırpılan karenin eski kare içindeki sol-üst köşesi (çapa aynı kalır).

Kullanım: python3 tools/pack_barricade.py GİRİŞ_KLASÖRÜ assets/barricade
"""
import json, os, sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
meta = json.load(open(os.path.join(src, "barricade.json")))
atlas = Image.open(os.path.join(src, "barricade.png")).convert("RGBA")
PAD = 6
items = []
for name, (x, y, w, h) in meta["frames"].items():
    fr = atlas.crop((x, y, x + w, y + h))
    a = fr.getchannel("A").point(lambda v: 255 if v > 3 else 0)
    bb = a.getbbox() or (0, 0, 1, 1)
    bb = (max(0, bb[0] - 1), max(0, bb[1] - 1), min(w, bb[2] + 1), min(h, bb[3] + 1))
    items.append((name, fr.crop(bb), bb[0], bb[1]))
# raf paketleme: yüksekliğe göre sırala
items.sort(key=lambda it: -it[1].height)
W = 2048
while True:
    x = y = shelf = 0
    pos = {}
    for name, im, ox, oy in items:
        if x + im.width > W:
            x = 0; y += shelf + PAD; shelf = 0
        pos[name] = (x, y)
        x += im.width + PAD
        shelf = max(shelf, im.height)
    H = y + shelf
    if H <= W * 1.6 or W >= 4096:
        break
    W += 256
out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
frames = {}
for name, im, ox, oy in items:
    px, py = pos[name]
    out.paste(im, (px, py))
    frames[name] = [px, py, im.width, im.height, ox, oy]
meta["frames"] = dict(sorted(frames.items()))
meta["packed"] = True
os.makedirs(dst, exist_ok=True)
out.save(os.path.join(dst, "barricade.png"), optimize=True)
json.dump(meta, open(os.path.join(dst, "barricade.json"), "w"), indent=1)
print("packed", len(frames), "frames ->", W, "x", H, "from", atlas.size)
