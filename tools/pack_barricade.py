"""Siper atlaslarını kur: build_barricade.py'nin kare kare çıktısını dolu alanına kırpar, raf yöntemiyle paketler.

Kademe başına ayrı atlas (oyun yalnız kullandığını yükler): <kademe>.png gündüz, <kademe>_n.png gece (yerleşim aynı; saydamlık her
ikisinin kendi alfası), <kademe>_s.png yere düşen gölge (yarım ölçek; R gündüz, G gece), <kademe>_k.png kar maskesi (yarım ölçek).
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


def merge_end(raw, solo):
    """Bölümün güney uç yüzünü komşusu karartır; komşu yıkılınca o kapkara yüz açıkta kalır.
    solo: aynı bölüm, güney komşusu yokken çizilmiş. Karanlık yerlere oradan gerçek yüz gelir (biraz loş: iki yığının arası)."""
    from scipy import ndimage as nd
    a, b = np.asarray(raw, np.float32), np.asarray(solo, np.float32)
    lum = lambda q: nd.gaussian_filter(q[..., :3].max(-1), 0.8) + 1.5
    t = np.clip((1 - lum(a) / np.maximum(lum(b), 1.5) - 0.40) / 0.38, 0, 1)
    w = (t * t * (3 - 2 * t))[..., None] * (b[..., 3:4] > 8)
    o = a.copy()
    o[..., :3] = a[..., :3] + (b[..., :3] * 0.86 - a[..., :3]) * w
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8), "RGBA")


def wall(name, m):
    """Bir duvar karesi: uç yüzü gerçek ışıkla tamamlanmış. Kapı kareleri kapalı kapının uç yüzünü kullanır."""
    t, st, k = name.split("_")
    im = load(name, m)
    e = "%s_%s_%s_e%s.png" % (t, st, meta["gate"] if k[0] == "g" else k, m)
    return merge_end(im, Image.open(os.path.join(src, e)).convert("RGBA")) if e in files else im


def infill(ims):
    """Yığındaki boşlukların arkası hiç ışık almaz ve düz kara bir leke çıkar. Gerçekte araya toprak ve moloz dolar:
    gündüz ve gece resminde aynı yere, çevrenin rengini taşıyan loş ve pütürlü bir dolgu konur."""
    from scipy import ndimage as nd
    d, n = [np.asarray(i, np.float32) for i in ims]
    solid = d[..., 3] > 200
    core = nd.binary_opening((d[..., :3].max(-1) < 17) & solid, iterations=2)
    lab, cnt = nd.label(core)
    size = np.concatenate([[0], nd.sum(core, lab, range(1, cnt + 1))]) if cnt else np.zeros(1)
    core = (size[lab] < 700) & core                 # yığının uç yüzü (büyük karanlık) merge_end'in işidir
    if not core.any():
        return ims
    m = nd.gaussian_filter(nd.binary_dilation(core, iterations=3).astype(np.float32), 1.0) * solid
    rng = np.random.default_rng(7)
    g = sum(nd.zoom(rng.random((d.shape[0] // q + 2, d.shape[1] // q + 2)), q, order=1)[:d.shape[0], :d.shape[1]] * w for q, w in ((2, 0.35), (4, 0.4), (9, 0.25)))
    g = 0.25 + 1.5 * np.clip((g - 0.28) / 0.44, 0, 1)
    lit = (solid & ~nd.binary_dilation(core, iterations=2)).astype(np.float32)
    out = []
    for z in (d, n):
        wt = nd.gaussian_filter(lit, 9.0) + 1e-4
        mean = np.stack([nd.gaussian_filter(z[..., c] * lit, 9.0) / wt for c in range(3)], -1)
        o = z.copy()
        o[..., :3] = np.maximum(z[..., :3], mean * (0.30 * g)[..., None] * m[..., None])
        out.append(Image.fromarray(np.clip(o, 0, 255).astype(np.uint8), "RGBA"))
    return out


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
    last = max(int(n.split("_")[2]) for n in names if n.startswith(t + "_0_") and "_g" not in n)      # hattın alt ucu (ek bölümlerle)
    meta["tail"] = last + 1 - meta["segs"]
    it = []
    for n in names:
        ims = infill([wall(n, "d"), wall(n, "n")])
        bb = bbox(ims)
        it.append((n[len(t) + 1:], [bleed(i.crop(bb)) for i in ims], bb[0], bb[1]))
    frames[t] = pack(it, [t, t + "_n"])
    if all(n + "_k.png" in files for n in names):      # kar maskesi: göğe açık üst yüzler, aynı yerleşim, yarım ölçek
        W, H = Image.open(os.path.join(dst, t + ".png")).size
        sheet = Image.new("L", (W, H))
        for n in names:
            x, y, w, h, ox, oy = frames[t][n[len(t) + 1:]]
            sheet.paste(bleed(load(n, "k").crop((ox, oy, ox + w, oy + h))).getchannel("R"), (x, y))
        sheet.resize((W // 2, H // 2), Image.BOX).save(os.path.join(dst, t + "_k.png"), optimize=True)
    else:
        print(t, "kar maskesi eksik", flush=True)
    sh = []
    for f in sorted(files):
        if f.startswith(t + "_") and f.endswith("_sd.png"):
            n = f[:-7]
            a, b = [Image.open(os.path.join(src, n + e)).convert("RGBA") for e in ("_sd.png", "_sn.png")]
            bb = bbox([a, b], 6)
            im = Image.merge("RGB", [a.getchannel("A"), b.getchannel("A"), Image.new("L", a.size)]).crop(bb)
            im = Image.fromarray(soften(np.asarray(im), n.endswith("_%d" % last)))
            sh.append((n[len(t) + 1:], [im], bb[0], bb[1]))
    if sh:
        shadows[t] = pack(sh, [t + "_s"])
it = []
if not any(f.startswith("wire_") for f in files):      # yalnız kademe çizimi: tel, kopan parça ve menü atlası olduğu gibi kalır
    files = set()
for f in sorted(files):
    if (f.startswith("wire_") or f.startswith("bit_")) and f.endswith("_d.png") and f[:-6] + "_n.png" in files:
        ims = [load(f[:-6], m) for m in "dn"]
        bb = bbox(ims)
        it.append((f[:-6], [bleed(i.crop(bb)) for i in ims], bb[0], bb[1]))
for t in meta["tiers"]:            # menü resimleri: sağlam ve yıkık hâl
    for st in (0, 2, 5):
        if "%s_%d_1_d.png" % (t, st) in files:
            im = wall("%s_%d_1" % (t, st), "d"); bb = bbox([im, im])
            im = im.crop(bb); im = im.resize((im.width * 3 // 4, im.height * 3 // 4), Image.LANCZOS)
            it.append(("%s_%d_0" % (t, st), [bleed(im), bleed(im)], 0, 0))
if it:
    old["frames"] = pack(it, ["barricade", "barricade_n"])
    if os.path.exists(os.path.join(src, "bits.json")):
        old["bits"] = json.load(open(os.path.join(src, "bits.json")))
old.update(meta)       # tail: hattın güney ucundan harita kenarına uzanan, yalnız sağlam hâli olan ek bölüm sayısı
old["tier_frames"], old["tier_shadows"] = frames, shadows
json.dump(old, open(fn, "w"), separators=(",", ":"))
