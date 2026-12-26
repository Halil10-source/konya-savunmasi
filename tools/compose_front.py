"""Cephe haritalarını birleştirir: sokak iki kesit hâlinde (s0a sol, s0b sağ), garın değişen yüzü ise aşama başına bir
kesit (s1, s2, s3) hâlinde çizilir (tools/blender/build_front.py). Işık ve renk kesitlerde bir olduğu için geçiş dardır;
derinlik görüntüleri geçişsiz, keskin birleşir.

  python tools/compose_front.py KESİTLER [ÇIKTI]

KESİTLER/{s0a,s0b,s1,s2,s3}: crops.json, day_c0.png, night_c0.png, depth.png, ground.png, front.json
KESİTLER/{s0L,s1,s2,s3}/light.png: ışıldağın payı. Ardından: tools/pack_front.py, tools/snow_map.py
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_windows as FW

HERE = os.path.dirname(os.path.abspath(__file__))
SCALE, FEATHER = 1.8, 8.0
SX0, SY0 = -480, -400      # haritanın sol üst köşesi (oyun pikseli)
SIZE = (1397, 2592)
# alttaki bombaatar çukuru: siperdeki lambalardan uzak kalıyor, içindeki adam seçilsin
PIT = (-172, 92, 74, 0.34)
# ateş varilinin avluya vuran sıcak ışığı (alev küçük, ışık yine de taşları ve torbaları aydınlatır)
DRUM = (-92, -14, 150, 0.2)


def load(p):
    return np.array(Image.open(p).convert("RGB"))


def path(src, d, k):
    return os.path.join(src, d, "%s_c0.png" % k if k in ("day", "night") else k + ".png")


def put(full, src, d, k):
    """Kesiti tam görüntüye oturtur (yanlarda birkaç piksellik geçiş)."""
    c = json.load(open(os.path.join(src, d, "crops.json")))[0]
    a = load(path(src, d, k))
    x, y = int(round((c[0] - SX0) * SCALE)), int(round((c[1] - SY0) * SCALE))
    h, w = min(a.shape[0], full.shape[0] - y), min(a.shape[1], full.shape[1] - x)
    a = a[:h, :w]
    if k in ("depth", "ground"):
        full[y:y + h, x:x + w] = a
        return full
    ax = np.ones(w)
    if x > 0: ax = np.minimum(ax, (np.arange(w) + 0.5) / FEATHER)
    if x + w < full.shape[1]: ax = np.minimum(ax, (w - np.arange(w) - 0.5) / FEATHER)
    m = np.clip(ax, 0, 1)[None, :, None]
    full[y:y + h, x:x + w] = np.round(full[y:y + h, x:x + w].astype(np.float32) * (1 - m) + a * m).astype(np.uint8)
    return full


def spread(full, crop, reach=420):
    """Kesitin sağ kenarındaki ışık farkını (pencerelerden vuran ışık) komşu alana azalarak taşır: ek yeri kalmaz."""
    w, old = crop.shape[1], full.astype(np.float32)
    f = old.copy()
    a = ndi.gaussian_filter1d(crop.astype(np.float32)[:, w - 34:w - 6].mean(1), 16, axis=0)
    b = ndi.gaussian_filter1d(old[:, w - 34:w - 6].mean(1), 16, axis=0)
    r = np.clip((a + 2) / (b + 2), 0.8, 2.2)
    t = np.clip(1 - np.arange(full.shape[1] - w) / reach, 0, 1)
    k = t * t * (3 - 2 * t)
    f[:, w:] = np.minimum(f[:, w:] * (1 + (r[:, None, :] - 1) * k[None, :, None]), np.maximum(f[:, w:], 250))
    f[:, w - 20:w] = np.minimum(f[:, w - 20:w] * r[:, None, :], 255)
    return np.round(np.clip(f, 0, 255)).astype(np.uint8)


def setts(day):
    """Tramvay rayları arasındaki parkenin maskesi: yol boyunca uzanan şerit içinde sarıya çalan her taş (kan ve tuğla kızıldır, dışta kalır)."""
    f = ndi.gaussian_filter(day.astype(np.float32) / 255, (0.8, 0.8, 0))
    mx = f.max(2)
    ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    s, g = (mx - f[..., 2]) / np.maximum(mx, .02), (f[..., 0] - f[..., 1]) / np.maximum(mx, .02)
    m = ss(.10, .22, s) * (1 - ss(.20, .30, g))
    H, W = mx.shape
    x, y = np.arange(W, dtype=np.float32)[None], np.arange(H, dtype=np.float32)[:, None]
    t = (x - 1050) / 1340
    top, bot = 638 + 82 * t, 742 + 68 * t      # şeridin iki kenarı (harita pikseli)
    band = ss(0, 10, y - top) * ss(0, 10, bot - y) * ss(0, 8, x - 1046) * ss(0, 8, 2396 - x)
    # taş aralarındaki derz de taşla birlikte soğur
    return np.clip(ndi.gaussian_filter(ndi.grey_closing(m, (7, 7)), 1.6), 0, 1) * band


def tone(im, m, v, sat):
    f = im.astype(np.float32)
    L = (f @ np.array([.3, .59, .11], np.float32))[..., None]
    g = (L + (f - L) * sat) * v * np.array([1.0, .985, .97], np.float32)
    m = m[..., None]
    return np.clip(np.round(f * (1 - m) + g * m), 0, 255).astype(np.uint8)


def lantern(night, day, u, v, r, k):
    """Gece görüntüsüne küçük, sıcak bir fener ışığı ekler (u, v, r oyun pikseli): gündüz rengi x düşüm."""
    H, W = night.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx / SCALE + SX0 - u) / r, (yy / SCALE + SY0 - v) / (r * 0.66))
    f = np.clip(1 - d, 0, 1) ** 1.4 * k
    out = night.astype(np.float32) + day.astype(np.float32) * f[..., None] * np.array([1.0, 0.74, 0.44], np.float32)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "src_art", "front")
    base = {}
    for k in ("day", "night", "depth", "ground"):
        if all(os.path.exists(path(src, d, k)) for d in ("s0a", "s0b")):
            base[k] = put(put(np.zeros(SIZE + (3,), np.uint8), src, "s0b", k), src, "s0a", k)
        else:
            print("eksik", k)
    m = setts(base["day"])                # parke caddeden sarı bir şerit gibi ayrılmasın
    for k, v in (("day", .70), ("night", .66)):
        if k in base: base[k] = tone(base[k], m, v, .50)
    for st in range(4):
        o = os.path.join(out, "s%d" % st)
        os.makedirs(o, exist_ok=True)
        im = {k: a.copy() for k, a in base.items()}
        for k in im if st else ():
            p = path(src, "s%d" % st, k)
            if not os.path.exists(p):
                print("eksik", st, k); continue
            if k == "night" and st == 3: im[k] = spread(im[k], load(p))
            im[k] = put(im[k], src, "s%d" % st, k)
        if st == 3 and "night" in im:     # onarılmış garın ışıklı pencereleri
            ref = im["night"].copy()
            im["night"], im["day"] = FW.windows(ref, ref, True), FW.windows(im["day"], ref, False)
        if "night" in im:
            for q in (PIT, DRUM): im["night"] = lantern(im["night"], im["day"], *q)
        for k, a in im.items():
            Image.fromarray(a).save(os.path.join(o, k + ".png"), compress_level=9)
        p = os.path.join(src, "s%d" % st if st else "s0L", "light.png")
        if os.path.exists(p): shutil.copy(p, os.path.join(o, "light.png"))
        # lambaların, telin ve ateşin yerleri çizimle birlikte değişir
        a, b = os.path.join(src, "s%d" % st if st else "s0a", "front.json"), os.path.join(HERE, "..", "assets", "scenes", "front", "s%d" % st, "front.json")
        if len(sys.argv) < 3:
            j = json.load(open(b)); j["fx"] = json.load(open(a))["fx"]; json.dump(j, open(b, "w"))
        print("kademe", st, flush=True)


if __name__ == "__main__":
    main()
