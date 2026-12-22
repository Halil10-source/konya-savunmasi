"""Savaş alanı haritalarını oyunun okuduğu dosyalara çevirir.

Kaynaklar src_art/front: sokağın dört gar kademesi (s0..s3, compose_front.py yazar) ve bir kez tam render edilen yeni
alanlar (rails, harbor: build_front.py --place ..., kademe 0). Her görüntü .bin uzantılı WebP olur (day/night yüksek
nitelikli, depth/ground kayıpsız). Yeni alanlarda gar, teras ve siper gerisi sokak haritasından gelir: birleşme çizgisi
yolun kaldırım taşı boyunca, dünyada x = 0.7..1.3 m arasındadır, iki yanın zemini orada aynıdır. Alan bir kez saklanır,
kademe başına yalnız birleşme şeridi eklenir; scripts/front_maps.gd üç parçayı yüklerken yan yana koyar.
Kademe 3'te kalenin projektörleri sahayı da aydınlatır (night3): sokağın 3. ve 2. kademe gecelerinin yumuşatılmış oranı.

  python tools/compose_places.py [street rails harbor]
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ONLY = sys.argv[1:] or ["street", "rails", "harbor"]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FR = os.path.join(ROOT, "src_art", "front")            # render kaynakları (oyuna girmez)
OUT = os.path.join(ROOT, "assets", "scenes", "front")   # oyunun okuduğu dosyalar
SX0, SY0, SCALE = -480, -400, 1.8
DEPTH_EPS = 60      # aynı yüzey sayılan derinlik farkı (16 bit)
MOON = {"rails": (1.2, 0.07), "harbor": (1.05, 0.03)}      # gece çarpanı, gündüz renginden ay ışığı payı


def load(p):
    return np.asarray(Image.open(p).convert("RGB"))


def seam(shape):
    """0: gar yanı, 1: yeni alan."""
    H, W = shape[:2]
    u = (np.arange(W) + 0.5) / SCALE + SX0
    v = (np.arange(H) + 0.5) / SCALE + SY0
    U, V = np.meshgrid(u, v)
    a = np.radians(5.0)              # harita 5 derece dönük (kamera -40, eğim 35): zemin noktasının dünya konumu
    X = np.cos(a) * U / 40.0 + np.sin(a) * V / (40.0 * np.sin(np.radians(35.0)))
    Y = -np.sin(a) * U / 40.0 + np.cos(a) * V / (40.0 * np.sin(np.radians(35.0)))
    # kuzeyde gar binasının yan duvarı 1.6 m'ye uzanır: çizgi orada sağa kayar
    x0 = 0.7 + 1.0 * np.clip((-6.6 - Y) / 0.8, 0, 1)
    t = np.clip((X - x0) / 0.6, 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, r):
    """Kutu bulanıklık (iki geçiş), küçük ölçekte."""
    for _ in range(2):
        for ax in (0, 1):
            k = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode="edge")
            c = np.cumsum(k, axis=ax)
            n = a.shape[ax]
            hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax); lo = np.take(c, np.arange(0, n), axis=ax)
            a = (hi - lo) / (2 * r + 1)
    return a


def small(img, q=6):
    H, W = img.shape[:2]
    return np.asarray(Image.fromarray(img).resize((W // q, H // q), Image.BOX), np.float32)


def flood_gain():
    """Kademe 3 projektörünün sahaya verdiği ışık (kanal başına oran)."""
    a, b = small(load(os.path.join(FR, "s2", "night.png"))), small(load(os.path.join(FR, "s3", "night.png")))
    g = (blur(b, 7) + 4.0) / (blur(a, 7) + 4.0)
    g = np.clip(blur(g, 4), 1.0, 3.2)
    return g


def hot(img, fx):
    """Ateşin dibinde beyaza patlayan tahta ve kum turuncuya çekilir. Elektrik kesintisinde shader sıcak ışığı renginden
    tanır (weather.gdshaderinc wx_night): beyazlaşan yer lamba sanılıp karartılmasın."""
    H, W = img.shape[:2]
    e = np.radians(35.0); c5, s5 = np.cos(np.radians(5.0)), np.sin(np.radians(5.0))
    for f in fx:
        if f["kind"] != "fire":
            continue
        x, y, z = f["p"]
        px = (c5 * x - s5 * y - SX0) * SCALE; py = (np.sin(e) * (s5 * x + c5 * y) - np.cos(e) * z - SY0) * SCALE
        r = 115.0 * SCALE * f["s"] ** 0.5
        x0, x1, y0, y1 = int(max(0, px - r)), int(min(W, px + r)), int(max(0, py - r)), int(min(H, py + r))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        k = np.clip(1.5 * (1 - np.hypot(xx - px, yy - py) / r), 0, 1)[..., None]
        q = img[y0:y1, x0:x1]
        t = np.minimum(q, q[..., :1] * np.array([1.0, 0.76, 0.42], np.float32))
        img[y0:y1, x0:x1] = q * (1 - k) + t * k
    return img


def up(a, shape):
    return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((shape[1], shape[0]), Image.BICUBIC)) for i in range(a.shape[2])], -1)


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
    """Oyunun yüklerken açtığı ham WebP (Godot'nun içe aktarmasına girmez; uzantı bu yüzden .bin)."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im = Image.fromarray(img)
    if lossy:
        im.save(p, "WEBP", quality=97, method=6)
    else:
        im.save(p, "WEBP", lossless=True, exact=True, method=6)


MAPS = (("day", True), ("night", True), ("depth", False), ("ground", False))


def dead_lamp(im, name):
    """Kırık sokak feneri ışık vermiyor ama camı akkor duruyordu (uzaktan beyaz kuş gibi): tozlu, sönük cam olur."""
    x, y = (1848, 268) if name == "rails" else (1553, 253)
    b = np.s_[y - 32:y + 32, x - 30:x + 30]
    n = im["night"][b].astype(np.float32)
    k = np.clip((n.min(-1) - 45) / 60, 0, 1)
    k = np.maximum(k, ndi.maximum_filter(k, 3) * 0.7)[..., None]
    for q, mul in (("night", (0.20, 0.175, 0.15)), ("day", (0.62, 0.60, 0.56))):
        im[q] = im[q].copy()
        im[q][b] = np.round(im[q][b] * (1 - k + k * np.array(mul, np.float32))).astype(np.uint8)
    return im


def maps(name):
    im = dirt({q: load(os.path.join(FR, name, q + ".png")) for q, _ in MAPS})
    return im if name == "harbor" else dead_lamp(im, name)


def street():
    for st in range(4):
        im = maps("s%d" % st)
        for q, lossy in MAPS:
            webp(im[q], os.path.join(OUT, "s%d" % st, q + ".bin"), lossy)
    print("sokak tamam", flush=True)


def main():
    if "street" in ONLY:
        street()
    k = None
    fg = flood_gain()
    for pl in [p for p in ONLY if p != "street"]:
        d = os.path.join(FR, pl)
        im = maps(pl)
        meta = json.load(open(os.path.join(d, "front.json")))
        if k is None:
            k = seam(im["day"].shape)[..., None]
        # birleşme şeridi: solunda yalnız sokağın garı, sağında yalnız yeni alan vardır
        xa = int(np.where((k[..., 0] > 0).any(0))[0][0]) // 8 * 8; xb = (int(np.where((k[..., 0] < 1).any(0))[0][-1]) + 8) // 8 * 8
        b = im["night"].astype(np.float32) * MOON[pl][0] + im["day"].astype(np.float32) * np.array([0.9, 1.0, 1.2], np.float32) * MOON[pl][1]
        b = hot(b, meta["fx"])      # ay ışığı: koyu balast ve betonda sürü seçilsin
        full = {"day": im["day"].astype(np.float32), "night": b, "night3": np.clip(b * up(fg, b.shape), 0, 255), "depth": im["depth"], "ground": im["ground"]}
        u8 = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
        for q, lossy in MAPS + (("night3", True),):
            webp(u8(full[q])[:, xb:], os.path.join(OUT, pl, q + ".bin"), lossy)
        for st in range(4):
            o, s_ = os.path.join(OUT, pl, "s%d" % st), maps("s%d" % st)
            for q, lossy in MAPS:
                a, c = s_[q][:, xa:xb], full["night3" if q == "night" and st == 3 else q][:, xa:xb]
                kk = k[:, xa:xb]
                r = u8(a * (1 - kk) + c * kk) if lossy else np.where(kk > 0.5, c, a)
                webp(r, os.path.join(o, q + ".bin"), lossy)
            j = json.load(open(os.path.join(OUT, "s%d" % st, "front.json")))
            LIM = 1.5 * 40
            j["seam"] = [xa, xb]
            j["fx"] = [f for f in j["fx"] if f["p"][0] < LIM] + [f for f in meta["fx"] if f["p"][0] >= LIM]
            at = lambda f: f["c"][0] if "c" in f else f["a"][0]      # daire ya da duvar
            j["obstacles"] = [f for f in j["obstacles"] if at(f) < LIM] + [f for f in meta["obstacles"] if at(f) >= LIM]
            json.dump(j, open(os.path.join(o, "front.json"), "w"), ensure_ascii=False)
        print(pl, "tamam", xa, xb, flush=True)


if __name__ == "__main__":
    main()
