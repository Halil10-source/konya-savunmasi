"""Cephe haritalarını birleştirir. Tam sokak bir kez render edilir; değişen yerler (gar kesiti, tek tek yamalar)
ayrı kesitlerle yenilenir. Kesitler haritanın kenarına değmeyen her yanında yumuşak geçişle oturur; derinlik
görüntüleri geçişsiz, keskin birleşir.

  python tools/compose_front.py RENDER_DIR [BASE_DIR]

BASE_DIR/s0: tam day, night (isteğe bağlı BASE_DIR/s3n/night.png: kalenin projektörleriyle tam gece).
RENDER_DIR/s0..s3: crops.json + day_cN, night_cN kesitleri (0. kesit gar), depth.png, ground.png, front.json.
BASE_DIR verilmezse tam görüntüler de RENDER_DIR'den okunur.
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image

SRC = sys.argv[1]
BASE = sys.argv[2] if len(sys.argv) > 2 else SRC
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src_art", "front")      # ardından: pack_front.py
SCALE, FEATHER = 1.8, 60.0


def load(p):
    return np.asarray(Image.open(p).convert("RGB"))


def ragged(img, x0=865, y0=1117, y1=1184):
    """Sahil tarafındaki yıkık duvarın dümdüz kesik sol ucu: tuğla sıraları basamak basamak kırılır, açılan yere
    hemen solundaki zemin yansıtılır (piksel, tam ölçek)."""
    rng = np.random.default_rng(4)
    out = img.copy()
    y = y0
    while y < y1:
        h = 7
        t = (y - y0) / float(y1 - y0)
        n = int(max(3, 44 * (1 - t) ** 1.3 + rng.integers(-5, 9)))
        for yy in range(y, min(y + h, y1)):
            src = img[yy, x0 - 2 - n:x0 - 2][::-1]
            out[yy, x0 - 2:x0 - 2 + n] = src
            e = x0 - 2 + n      # kırık tuğlanın yan yüzü: koyu ince kenar
            out[yy, e:e + 3] = (img[yy, e:e + 3] * (0.55 if yy < y + h - 1 else 0.35)).astype(np.uint8)
        y += h
    return out


SX0, SY0 = -480, -400      # haritanın sol üst köşesi (oyun pikseli)


def paste(img, d, k, only=None):
    """d klasöründeki kesitleri görüntüye oturtur."""
    cj = os.path.join(d, "crops.json")
    if not os.path.exists(cj):
        return img
    img = img.astype(np.float32)
    H, W = img.shape[:2]
    for i, c in enumerate(json.load(open(cj))):
        p = os.path.join(d, "%s_c%d.png" % (k, i))
        if (only is not None and i not in only) or not os.path.exists(p):
            continue
        q = load(p).astype(np.float32)
        x0, y0 = int(round((c[0] - SX0) * SCALE)), int(round((c[1] - SY0) * SCALE))
        h, w = min(q.shape[0], H - y0), min(q.shape[1], W - x0)
        fe = FEATHER * SCALE if i == 0 else 16 * SCALE
        ax, ay = np.ones(w), np.ones(h)
        if x0 > 0: ax = np.minimum(ax, (np.arange(w) + 0.5) / fe)
        if x0 + w < W: ax = np.minimum(ax, (w - np.arange(w) - 0.5) / fe)
        if y0 > 0: ay = np.minimum(ay, (np.arange(h) + 0.5) / fe)
        if y0 + h < H: ay = np.minimum(ay, (h - np.arange(h) - 0.5) / fe)
        a = ax[None, :] * ay[:, None]
        a = (a * a * (3 - 2 * a))[..., None]
        img[y0:y0 + h, x0:x0 + w] = q[:h, :w] * a + img[y0:y0 + h, x0:x0 + w] * (1 - a)
    return np.round(img).astype(np.uint8)


def lantern(night, day, u, v, r, k):
    """Gece görüntüsüne küçük, sıcak bir fener ışığı ekler (u, v, r oyun pikseli): gündüz rengi x düşüm."""
    H, W = night.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx / SCALE + SX0 - u) / r, (yy / SCALE + SY0 - v) / (r * 0.66))
    f = np.clip(1 - d, 0, 1) ** 1.4 * k
    out = night.astype(np.float32) + day.astype(np.float32) * f[..., None] * np.array([1.0, 0.74, 0.44], np.float32)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


# alttaki bombaatar çukuru: siperdeki lambalardan uzak kalıyor, içindeki adam seçilsin
PIT = (-172, 92, 74, 0.34)
# ateş varilinin avluya vuran sıcak ışığı (alev küçük, ışık yine de taşları ve torbaları aydınlatır)
DRUM = (-92, -14, 150, 0.2)


def main():
    s0 = os.path.join(SRC, "s0")
    base = {k: paste(load(os.path.join(BASE, "s0", k + ".png")), s0, k) for k in ("day", "night")}
    deep = {k: load(os.path.join(s0, k + ".png")) for k in ("depth", "ground")}
    for st in range(4):
        d = os.path.join(SRC, "s%d" % st)
        if not os.path.exists(os.path.join(d, "front.json")):
            print("yok", d); continue
        o = os.path.join(OUT, "s%d" % st)
        os.makedirs(o, exist_ok=True)
        shutil.copy(os.path.join(d, "front.json"), os.path.join(OUT, "..", "..", "assets", "scenes", "front", "s%d" % st, "front.json"))
        for k in ("day", "night", "depth", "ground"):
            if k in base:
                full = os.path.join(BASE, "s%dn" % st, k + ".png")
                img = base[k]
                if st and os.path.exists(full):
                    img = paste(load(full), d, k)
                elif st:
                    img = paste(img, d, k, (0,))
                img = ragged(img)
                if k == "day":
                    lit = img
                else:
                    img = lantern(lantern(img, lit, *PIT), lit, *DRUM)
            else:
                img = deep[k].copy()
                if st:
                    c = load(os.path.join(d, k + ".png"))
                    q = int((json.load(open(os.path.join(d, "crops.json")))[0][2] - SX0 - FEATHER * 0.5) * SCALE)
                    img[:, :q] = c[:, :q]
            Image.fromarray(img).save(os.path.join(o, k + ".png"), optimize=True)
        print("kademe", st, base["day"].shape, flush=True)


if __name__ == "__main__":
    main()
