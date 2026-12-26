"""Siper atlaslarını kur: build_barricade.py'nin kare kare çıktısını dolu alanına kırpar, raf yöntemiyle paketler.

Kademe başına ayrı atlas (oyun yalnız kullandığını yükler): <kademe>.png gündüz, <kademe>_n.png gece (yerleşim aynı; saydamlık her
ikisinin kendi alfası), <kademe>_s.png yere düşen gölge (yarım ölçek; R gündüz, G gece).
barricade.png / _n.png: dikenli tel, kopup düşen parçalar ve menü resimleri. barricade.json: kareler [x, y, w, h, ox, oy].

Kullanım: python3 tools/pack_barricade.py GİRİŞ_KLASÖRÜ assets/barricade [kademe...]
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
        b, w = blur(acc, r), blur(wt, r)
        fill = b / np.maximum(w, 1e-4)
        m = (al < 0.02) & (w > 1e-3)
        rgb = np.where(m, fill, rgb)
        acc = np.where(m, fill, acc); wt = np.where(m, 1.0, wt)
        al = np.where(m, 1.0, al)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., 3:4]], -1).astype(np.uint8), "RGBA")


def load(name, m):
    return Image.open(os.path.join(src, "%s_%s.png" % (name, m))).convert("RGBA")


EY = (-0.0871, 0.5718)       # siper hattının (yerel y) ekrandaki yönü


def close_ends(im, night=None):
    """Bölümün uç yüzünü çizimde komşusu karartır; komşu yıkılınca o kapkara yüz açıkta kalır.
    Kara yer, aynı duvarın yarım/bir bölüm ötedeki dokusuyla (gölgede kalmış hâliyle) doldurulur.
    Gece karesi verilirse aynı yer orada da ay ışığı kadar aydınlanır; [gündüz, gece] döner."""
    from scipy import ndimage as nd
    a = np.asarray(im, np.float32)
    al = a[..., 3]
    lum = a[..., :3].max(-1)
    sm = nd.gaussian_filter(lum * (al > 8), 1.2) / np.maximum(nd.gaussian_filter((al > 8).astype(np.float32), 1.2), 1e-3)
    want = np.clip(1.0 - (sm - 3.0) / 17.0, 0, 1) * (al > 8)
    big = nd.binary_opening(want > 0.5, iterations=2)
    want = np.clip(1.0 - (lum - 4.0) / 26.0, 0, 1) * (al > 8) * nd.gaussian_filter(nd.binary_dilation(big, iterations=6).astype(np.float32), 1.5)
    if want.max() <= 0:
        return [im, night] if night else im
    L = meta["seg_px"] * meta["scale"]
    good = (al > 230) & (lum > 34)
    good = nd.binary_erosion(good, iterations=1)
    acc = np.zeros(a.shape[:2] + (3,), np.float32); w = np.zeros(a.shape[:2], np.float32)
    for k in (-1.0, -0.82, -0.64, -0.46, -0.3, 0.46, 0.7, 1.0):
        dx, dy = int(round(-EY[0] * L * k)), int(round(-EY[1] * L * k))
        m = np.zeros_like(w); c = np.zeros_like(acc)
        H, W = w.shape
        y0, y1, x0, x1 = max(0, dy), min(H, H + dy), max(0, dx), min(W, W + dx)
        m[y0:y1, x0:x1] = good[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
        c[y0:y1, x0:x1] = a[y0 - dy:y1 - dy, x0 - dx:x1 - dx, :3]
        m = nd.gaussian_filter(m, 1.5) * (m > 0)
        t = m * (1.0 - w)
        acc += c * t[..., None]; w += t
    lack = w < 0.05
    if lack.any() and (w > 0.5).any():
        ix = nd.distance_transform_edt(w < 0.5, return_distances=False, return_indices=True)
        acc = np.where(lack[..., None], acc[ix[0], ix[1]], acc)
        w = np.where(lack, 1.0, w)
    acc /= np.maximum(w, 1e-3)[..., None]
    deep = nd.distance_transform_edt(want > 0.4)
    gain = 0.5 - 0.2 * np.clip(deep / 26.0, 0, 1)
    add = acc * (gain * want)[..., None]

    def lift(b, k):
        o = b.copy(); o[..., :3] += k
        return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8), "RGBA")
    if night is None:
        return lift(a, add)
    b = np.asarray(night, np.float32)
    dark = np.clip(1.0 - (b[..., :3].max(-1) - 14.0) / 40.0, 0, 1)
    return [lift(a, add), lift(b, add * dark[..., None] * np.array([0.40, 0.42, 0.47], np.float32))]


def bbox(ims, lim=3):
    a = np.maximum(*[np.asarray(i.getchannel("A")) for i in ims]) > lim
    if not a.any():
        return (0, 0, 1, 1)
    y, x = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0))
    h, w = a.shape
    return (max(0, x[0] - 1), max(0, y[0] - 1), min(w, x[-1] + 2), min(h, y[-1] + 2))


def shelves(items, W=1024):
    items.sort(key=lambda it: -it[1][0].height)
    while True:
        x = y = shelf = 0
        pos = {}
        for name, ims, *_ in items:
            if x + ims[0].width > W:
                x = 0; y += shelf + PAD; shelf = 0
            pos[name] = (x, y)
            x += ims[0].width + PAD
            shelf = max(shelf, ims[0].height)
        H = (y + shelf + 3) // 4 * 4
        if H <= W * 1.15 or W >= 4096:
            return W, H, pos
        W += 128


def pack(items, out):
    """items: (ad, [resimler], ox, oy) -> kareler; out: çıkacak dosya adları."""
    W, H, pos = shelves(items)
    sheets = [Image.new(items[0][1][0].mode, (W, H)) for _ in out]
    fr = {}
    for name, ims, ox, oy in items:
        for s, im in zip(sheets, ims):
            s.paste(im, pos[name])
        fr[name] = [*pos[name], ims[0].width, ims[0].height, int(ox), int(oy)]
    for s, f in zip(sheets, out):
        s.save(os.path.join(dst, f + ".png"), optimize=True)
    print(out[0], len(fr), "kare", W, "x", H, flush=True)
    return dict(sorted(fr.items()))


os.makedirs(dst, exist_ok=True)
fn = os.path.join(dst, "barricade.json")
old = json.load(open(fn)) if os.path.exists(fn) else {}
def soften(c, end=False):
    """Uzun gece gölgesi hücrenin sağ ve üst kenarında dümdüz kesiliyordu: kenara doğru sönsün.
    end: hattın alt ucundaki parça; gölge altta da düz kesilmesin, moloz gibi düzensiz bitsin."""
    h, w = c.shape[:2]
    f = lambda d, n: (lambda t: t * t * (3 - 2 * t))(np.clip(d / n, 0, 1))
    k = f(w - 1 - np.arange(w), 64.0)[None, :] * f(np.arange(h), 40.0)[:, None] * f(np.arange(w), 8.0)[None, :]
    if end:
        x = np.arange(w)
        edge = h - 26 + 7 * np.sin(x * 0.11 + 1.0) + 5 * np.sin(x * 0.27) + 3 * np.sin(x * 0.63 + 2.0)      # düzensiz sınır
        k = k * f(edge[None, :] + 14 - np.arange(h)[:, None], 34.0)
    return np.round(c * k[..., None]).astype(np.uint8)


frames, shadows = old.get("tier_frames", {}), old.get("tier_shadows", {})
files = set(os.listdir(src))
for t in sys.argv[3:] or meta["tiers"]:
    names = sorted(f[:-6] for f in files if f.startswith(t + "_") and f.endswith("_d.png") and "_s" not in f[len(t):] and f[:-6] + "_n.png" in files)
    if not names:
        continue
    it = []
    for n in names:
        ims = close_ends(load(n, "d"), load(n, "n"))
        bb = bbox(ims)
        it.append((n[len(t) + 1:], [bleed(i.crop(bb)) for i in ims], bb[0], bb[1]))
    frames[t] = pack(it, [t, t + "_n"])
    sh = []
    for f in sorted(files):
        if f.startswith(t + "_") and f.endswith("_sd.png"):
            n = f[:-7]
            a, b = [Image.open(os.path.join(src, n + e)).convert("RGBA") for e in ("_sd.png", "_sn.png")]
            bb = bbox([a, b], 6)
            im = Image.merge("RGB", [a.getchannel("A"), b.getchannel("A"), Image.new("L", a.size)]).crop(bb)
            im = Image.fromarray(soften(np.asarray(im), n.endswith("_6")))
            sh.append((n[len(t) + 1:], [im], bb[0], bb[1]))
    if sh:
        shadows[t] = pack(sh, [t + "_s"])
it = []
for f in sorted(files):
    if (f.startswith("wire_") or f.startswith("bit_")) and f.endswith("_d.png") and f[:-6] + "_n.png" in files:
        ims = [load(f[:-6], m) for m in "dn"]
        bb = bbox(ims)
        it.append((f[:-6], [bleed(i.crop(bb)) for i in ims], bb[0], bb[1]))
for t in meta["tiers"]:            # menü resimleri: sağlam ve yıkık hâl
    for st in (0, 2, 5):
        if "%s_%d_1_d.png" % (t, st) in files:
            im = close_ends(load("%s_%d_1" % (t, st), "d")); bb = bbox([im, im])
            im = im.crop(bb); im = im.resize((im.width * 3 // 4, im.height * 3 // 4), Image.LANCZOS)
            it.append(("%s_%d_0" % (t, st), [bleed(im), bleed(im)], 0, 0))
if it:
    old["frames"] = pack(it, ["barricade", "barricade_n"])
    if os.path.exists(os.path.join(src, "bits.json")):
        old["bits"] = json.load(open(os.path.join(src, "bits.json")))
old.update(meta)
old["tier_frames"], old["tier_shadows"] = frames, shadows
json.dump(old, open(fn, "w"), separators=(",", ":"))
