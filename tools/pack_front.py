"""Cephe haritasını oyunun okuduğu dosyalara çevirir.

Kaynaklar src_art/front/s0..s3 (compose_front.py yazar): caddenin dört gar kademesi. day ve night yüksek nitelikli WebP
olur; Godot bunları ekran kartında sıkışık duran dokuya (ASTC / BC7, mipmap) çevirir. depth ve ground kayıpsız WebP'dir
(.bin uzantılı, içe aktarılmaz); oyun yüklerken iki kanallı dokuya açar. light.bin karakterlerin gece ışığıdır. Sıkıştırma 4x4 blok ister: görüntünün en alt
satırı atılır (1396 satır), front.json'daki yükseklik de ona uyar.

  python tools/pack_front.py
"""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FR = os.path.join(ROOT, "src_art", "front")            # render kaynakları (oyuna girmez)
OUT = os.path.join(ROOT, "assets", "scenes", "front")   # oyunun okuduğu dosyalar
SX0, SY0, SCALE = -480, -400, 1.8
DEPTH_EPS = 60      # aynı yüzey sayılan derinlik farkı (16 bit)
ROWS = 1396


def load(p):
    return np.asarray(Image.open(p).convert("RGB"))


def dirt(im):
    """Yerdeki bembeyaz kağıt ve çakıllar gece piksel gibi parlıyordu: zeminde çevresinden çok açık, renksiz ufak
    parçalar kirli kağıt tonuna iner. Tren, tekne, bina gibi yükselen nesneler (depth ile ground ayrı) değişmez."""
    dec = lambda a: a[..., 0].astype(np.int32) * 256 + a[..., 1]
    d = im["day"].astype(np.float32) / 255
    L = d @ np.array([0.3, 0.59, 0.11], np.float32)
    sat = d.max(2) - d.min(2)
    m = ndi.median_filter(L[::4, ::4], 13)
    m = np.asarray(Image.fromarray(m).resize((L.shape[1], L.shape[0]), Image.BILINEAR))
    ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    yer = ndi.minimum_filter((np.abs(dec(im["depth"]) - dec(im["ground"])) <= DEPTH_EPS).astype(np.float32), 3)
    w = ss(L - m, 0.10, 0.30) * ss(L, 0.36, 0.56) * (1 - ss(sat, 0.14, 0.24))
    w = ndi.gaussian_filter(np.maximum(w, ndi.maximum_filter(w, 3) * 0.6), 0.6) * yer
    # leke: aynı kağıdın içinde de ton oynar
    r = np.random.default_rng(7).random((L.shape[0] // 5 + 2, L.shape[1] // 5 + 2)).astype(np.float32)
    r = np.asarray(Image.fromarray(r).resize((L.shape[1], L.shape[0]), Image.BICUBIC))
    hedef = np.minimum(1.0, (m + 0.13 + 0.10 * r) / np.maximum(L, 1e-3))
    k = 1 - w * (1 - hedef)
    tint = 1 - w[..., None] * np.array([0.0, 0.05, 0.17], np.float32)
    out = dict(im)
    out["day"] = np.clip(im["day"] * k[..., None] * tint, 0, 255).astype(np.uint8)
    n = im["night"].astype(np.float32); nl = n @ np.array([0.3, 0.59, 0.11], np.float32)
    nm = np.asarray(Image.fromarray(ndi.median_filter(nl[::4, ::4], 13)).resize((L.shape[1], L.shape[0]), Image.BILINEAR))
    nk = 1 - w * (1 - np.minimum(1.0, (nm * (1.25 + 0.35 * r) + 6) / np.maximum(nl, 1.0)))
    n = n * nk[..., None] * tint
    # ıslak zeminde projektör yansıması boya lekesi gibi bembeyaz kesiliyordu: gündüz rengine göre fazlalık yumuşar,
    # en parlak yerler de omuz eğrisiyle iner (parıltı kalır, patlamaz)
    big = lambda a, k: np.asarray(Image.fromarray(ndi.median_filter(a[::6, ::6], k)).resize((L.shape[1], L.shape[0]), Image.BILINEAR))
    nl = n @ np.array([0.3, 0.59, 0.11], np.float32)
    bek = (L * 255 + 8) * ndi.gaussian_filter(big(nl / (L * 255 + 8), 19), 6)
    f = np.maximum(0.0, nl - bek * 1.12)
    y = nl - f + 26 * (1 - np.exp(-f / 60))
    y = np.where(y > 150, 150 + 62 * (1 - np.exp(-(y - 150) / 90)), y)
    yy = ndi.gaussian_filter(yer, 1.2)
    n *= (1 - yy * (1 - np.minimum(1.0, y / np.maximum(nl, 1.0))))[..., None]
    out["night"] = np.clip(n, 0, 255).astype(np.uint8)
    return out


def webp(img, p, lossy):
    """day/night: Godot'nun sıkışık dokuya çevirdiği .webp; depth/ground: oyunun kendi açtığı kayıpsız WebP (.bin)."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im = Image.fromarray(img)
    if lossy:
        im.save(p, "WEBP", quality=97, method=6)
    else:
        im.save(p, "WEBP", lossless=True, exact=True, method=6)


MAPS = (("day", True), ("night", True), ("depth", False), ("ground", False))


def dead_lamp(im):
    """Kırık sokak feneri ışık vermiyor ama camı akkor duruyordu (uzaktan beyaz kuş gibi): tozlu, sönük cam olur."""
    x, y = 1553, 253
    b = np.s_[y - 32:y + 32, x - 30:x + 30]
    n = im["night"][b].astype(np.float32)
    k = np.clip((n.min(-1) - 45) / 60, 0, 1)
    k = np.maximum(k, ndi.maximum_filter(k, 3) * 0.7)[..., None]
    for q, mul in (("night", (0.20, 0.175, 0.15)), ("day", (0.62, 0.60, 0.56))):
        im[q] = im[q].copy()
        im[q][b] = np.round(im[q][b] * (1 - k + k * np.array(mul, np.float32))).astype(np.uint8)
    return im


def light(st, im):
    """Karakterlerin gece ışığı (light.bin, dörtte bir boy): gece ışıkları altındaki bembeyaz boş zeminin gündüze oranı,
    kök(oran / 1.6) olarak. light.png yoksa zeminin gece/gündüz oranı geniş yumuşatılarak kullanılır."""
    p = os.path.join(FR, "s%d" % st, "light.png")
    w, h = im["day"].shape[1] // 4, ROWS // 4
    dec = lambda a: a[..., 0].astype(np.int32) * 256 + a[..., 1]
    small = lambda a: np.stack([np.asarray(Image.fromarray(a[:ROWS, :, c].astype(np.float32)).resize((w, h), Image.BOX)) for c in range(3)], -1)
    yer = (np.abs(dec(im["depth"]) - dec(im["ground"])) <= DEPTH_EPS)[..., None].astype(np.float32)
    k3 = np.repeat(yer, 3, -1)
    ag = small(k3)
    bl = lambda a, s: ndi.gaussian_filter(a, (s, s, 0))
    n, d = small(im["night"] / 255.0 * k3), small(im["day"] / 255.0 * k3)
    ref = bl(n, 9.0) / np.maximum(bl(d, 9.0), 1e-3)      # zeminden ölçülen oran
    for s in (24.0, 70.0):                                   # zemini görünmeyen yer (bina, duvar arkası) çevresinden dolar
        k = np.clip(bl(ag, 9.0 if s < 30 else 24.0) / 0.12, 0, 1)
        ref = ref * k + bl(n, s) / np.maximum(bl(d, s), 1e-3) * (1 - k)
    if os.path.exists(p):
        q = np.asarray(Image.open(p).convert("RGB").resize((w, h), Image.BOX), np.float32) / 255.0
        q = bl(q, 1.6)
        # ton eğrisi: beyaz zeminin parlaklığı -> ölçülen oran (kanallar ortak, tek yönlü artan)
        LW = np.array([0.3, 0.59, 0.11], np.float32)
        ok = ag[..., 0] > 0.6
        a, b = (bl(q, 6.0) @ LW)[ok], (ref @ LW)[ok]
        e = np.quantile(a, np.linspace(0.0, 1.0, 25))
        ys = np.array([np.median(b[(a >= e[i]) & (a <= e[i + 1])]) for i in range(24)])
        xs = (e[1:] + e[:-1]) / 2
        ys = np.maximum.accumulate(ndi.gaussian_filter1d(ys, 1.5))
        l = np.maximum(q @ LW, 1e-3)
        r = np.interp(l, np.r_[0, xs, 1.0], np.r_[0.6 * ys[0], ys, ys[-1] * 1.35])
        out = q / l[..., None] * r[..., None]
        print("s%d ışık: " % st, np.round(np.c_[xs, ys][::4], 3).tolist(), flush=True)
    else:
        out = ref
    return np.round(np.sqrt(np.clip(out / 1.6, 0, 1)) * 255).astype(np.uint8)


def main():
    for st in range(4):
        im = dead_lamp(dirt({q: load(os.path.join(FR, "s%d" % st, q + ".png")) for q, _ in MAPS}))
        d = os.path.join(OUT, "s%d" % st)
        for q, lossy in MAPS:
            webp(im[q][:ROWS], os.path.join(d, q + (".webp" if lossy else ".bin")), lossy)
        webp(light(st, im), os.path.join(d, "light.bin"), False)
        p = os.path.join(d, "front.json")
        j = json.load(open(p))
        j["iso"]["height"] = ROWS / SCALE
        json.dump(j, open(p, "w"), ensure_ascii=False, indent=1)
    print("tamam", flush=True)


if __name__ == "__main__":
    main()
