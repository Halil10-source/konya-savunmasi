"""Siper atlasını kur: build_barricade.py'nin kare kare çıktısını dolu alanına kırp, raf yöntemiyle iki atlasa paketle
(barricade.png gündüz, barricade_n.png gece; yerleşim aynı).
Her kare için [x, y, w, h, ox, oy] yazılır: ox/oy kırpılan karenin eski kare içindeki sol-üst köşesi (çapa aynı kalır).

Kullanım: python3 tools/pack_barricade.py GİRİŞ_KLASÖRÜ assets/barricade
"""
import json, os, sys
import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
meta = json.load(open(os.path.join(src, "barricade.json")))
PAD = 6


def blur(z, r):
    """Kutu bulanıklığı (iki eksen, kayan toplam)."""
    for ax in (0, 1):
        n = z.shape[ax]
        c = np.concatenate([np.zeros_like(np.take(z, [0], ax)), np.cumsum(z, ax, dtype=np.float64)], ax)
        hi, lo = np.minimum(np.arange(n) + r + 1, n), np.maximum(np.arange(n) - r, 0)
        z = (np.take(c, hi, ax) - np.take(c, lo, ax)) / (2 * r + 1)
    return z


def bleed(im):
    """Saydam piksellerin rengini komşu dolu piksellerden yay: mipmap ve kenarlarda koyu çizgi kalmaz."""
    a = np.asarray(im, np.float32)
    al = a[..., 3:4] / 255.0
    rgb = a[..., :3].copy()
    acc, wt = rgb * al, al.copy()
    for r in (2, 5, 12):
        f = lambda z: blur(z, r)
        b, w = f(acc), f(wt)
        fill = b / np.maximum(w, 1e-4)
        m = (al < 0.02) & (w > 1e-3)
        rgb = np.where(m, fill, rgb)
        acc = np.where(m, fill, acc); wt = np.where(m, 1.0, wt)
        al = np.where(m, 1.0, al)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., 3:4]], -1).astype(np.uint8), "RGBA")


items = []
for name in meta.pop("names"):
    if not os.path.exists(os.path.join(src, name + "_n.png")):
        print("eksik:", name)
        continue
    ims = [Image.open(os.path.join(src, "%s_%s.png" % (name, m))).convert("RGBA") for m in "dn"]
    ims[1].putalpha(ims[0].getchannel("A"))
    w, h = ims[0].size
    bb = ims[0].getchannel("A").point(lambda v: 255 if v > 3 else 0).getbbox() or (0, 0, 1, 1)
    bb = (max(0, bb[0] - 1), max(0, bb[1] - 1), min(w, bb[2] + 1), min(h, bb[3] + 1))
    items.append((name, [bleed(i.crop(bb)) for i in ims], bb[0], bb[1]))
items.sort(key=lambda it: -it[1][0].height)
W = 2048
while True:
    x = y = shelf = 0
    pos = {}
    for name, (im, _), ox, oy in items:
        if x + im.width > W:
            x = 0; y += shelf + PAD; shelf = 0
        pos[name] = (x, y)
        x += im.width + PAD
        shelf = max(shelf, im.height)
    H = (y + shelf + 3) // 4 * 4
    if H <= W * 1.15 or W >= 4096:
        break
    W += 256
out = [Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2)]
frames = {}
for name, ims, ox, oy in items:
    px, py = pos[name]
    for o, im in zip(out, ims):
        o.paste(im, (px, py))
    frames[name] = [px, py, ims[0].width, ims[0].height, ox, oy]
meta["frames"] = dict(sorted(frames.items()))
meta["packed"] = True
os.makedirs(dst, exist_ok=True)
out[0].save(os.path.join(dst, "barricade.png"), optimize=True)
out[1].save(os.path.join(dst, "barricade_n.png"), optimize=True)
json.dump(meta, open(os.path.join(dst, "barricade.json"), "w"), indent=1)
print("packed", len(frames), "frames ->", W, "x", H)
