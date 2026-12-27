"""Cephe haritasını oyunun okuduğu dosyalara çevirir.

Kaynaklar src_art/front/s0..s3 (compose_front.py yazar): caddenin dört gar kademesi. day ve night yüksek nitelikli WebP
olur; Godot bunları ekran kartında sıkışık duran dokuya (ASTC / BC7, mipmap) çevirir. depth ve ground kayıpsız WebP'dir
(.bin uzantılı, içe aktarılmaz); oyun yüklerken iki kanallı dokuya açar. light.bin karakterlerin gece ışığıdır. Sıkıştırma 4x4 blok ister: görüntünün en alt
satırı atılır (1396 satır), front.json'daki yükseklik de ona uyar.

  python tools/pack_front.py [--light]
"""
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import compose_front as CF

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


def light(st, im, j, src=None, drum=CF.DRUM):
    """Karakterlerin gece ışığı (light.bin, dörtte bir boy): gece ışıkları altındaki gri boş zemin (light.png), güneş altındaki
    aynı kartın rengine bölünür; kök(oran / 1.6) olarak yazılır. Kartın gündüz rengi caddenin gölgesiz yerinden ölçülür:
    gece/gündüz oranı ile kartın oranı orada birebir aynıdır. Oran renklidir: ateşin yanı turuncu, projektörün altı beyaz."""
    w, h = im["day"].shape[1] // 4, ROWS // 4
    dec = lambda a: a[..., 0].astype(np.int32) * 256 + a[..., 1]
    small = lambda a: np.stack([np.asarray(Image.fromarray(a[:ROWS, :, c].astype(np.float32)).resize((w, h), Image.BOX)) for c in range(3)], -1)
    yer = (np.abs(dec(im["depth"]) - dec(im["ground"])) <= DEPTH_EPS)[..., None].astype(np.float32)
    bl = lambda a, s: ndi.gaussian_filter(a, (s, s, 0))
    q = np.asarray(Image.open(os.path.join(src or os.path.join(FR, "s%d" % st), "light.png")).convert("RGB"), np.float32)[:h, :w] / 255.0
    k = small(np.repeat(yer, 3, -1))
    ref = bl(small(im["night"] / 255.0 * yer), 5) / np.maximum(bl(small(im["day"] / 255.0 * yer), 5), 1e-3)
    ok = np.zeros((h, w), bool); ok[150:300, 330:640] = True      # cadde
    ok &= ndi.uniform_filter(k[..., 0], 9) > 0.8
    kart = np.median(bl(q, 5)[ok] / np.maximum(ref[ok], 1e-3), 0)
    # nesnelerin altında kalan zemin kapkaradır; yanından geçen adam o karanlığı değil, çevredeki zeminin ışığını alır
    ka = (k > 0.6).astype(np.float32)
    out = bl(q, 14.0) / kart
    for s in (6.0, 1.6):
        kk = bl(ka, s)
        t = np.clip(kk / 0.35, 0, 1)
        out = bl(q * ka, s) / np.maximum(kk, 1e-3) / kart * t + out * (1 - t)
    # varilin alevi (compose_front.lantern ile haritaya eklenen sıcak ışık) karakterlere de vurur
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * 4
    u, v, r, g = drum
    f = np.clip(1 - np.hypot((xx / SCALE + SX0 - u) / r, (yy / SCALE + SY0 - v) / (r * 0.66)), 0, 1) ** 1.4 * g
    out += f[..., None] * np.array([1.0, 0.74, 0.44], np.float32)
    # merdiven: basamağın kendi yüzü loştur, üstündeki adam ise iki uçtaki lambadan ve ateşten ışık alır
    I = j["iso"]; se, ce = math.sin(math.radians(I["elev_deg"])), math.cos(math.radians(I["elev_deg"]))
    a = math.radians(45.0 + I["rot_deg"]); zt, sy = j["terrace_z"], j["stair_y"]
    D = dec(im["ground"])[:ROWS:4, ::4][:h, :w] / 65535.0 * (I["dmax"] - I["dmin"]) + I["dmin"]
    Y = yy / SCALE + SY0; X = xx / SCALE + SX0
    z = -(ce * Y + se * D)
    V = (Y + ce * z) / se      # dönmüş düzlem: X = ekran sağı, V = ekran derinliği
    px, py = X * math.cos(a) + V * math.sin(a), -X * math.sin(a) + V * math.cos(a)
    m = (px > j["terrace_x"]) & (px < j["stair_x"] + 4) & (py > sy[0] - 8) & (py < sy[1] + 8) & (z > 3)
    def at(x, y, hh):
        gx, gy = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        c, d = int((gx - SX0) * SCALE / 4), int((gy * se - ce * hh - SY0) * SCALE / 4)
        return np.median(out[d - 3:d + 4, c - 3:c + 4].reshape(-1, 3), 0)
    ust, alt = at(j["terrace_x"] - 22, sum(sy) / 2, zt), at(j["stair_x"] + 26, sum(sy) / 2, 0.0)
    t = np.clip(z / zt, 0, 1)[..., None]
    mm = np.clip(ndi.gaussian_filter(ndi.binary_dilation(m, iterations=1).astype(np.float32), 1.2), 0, 1)[..., None]
    out = out * (1 - mm) + np.maximum(out, (ust * t + alt * (1 - t)) * 0.88) * mm
    print("s%d kart" % st, kart.round(3).tolist(), "merdiven", ust.round(2).tolist(), alt.round(2).tolist(), int(m.sum()), flush=True)
    return np.round(np.sqrt(np.clip(out / 1.6, 0, 1)) * 255).astype(np.uint8)


def main():
    if "--light" in sys.argv:      # yalnız ışık haritası
        for st in range(4):
            d = os.path.join(OUT, "s%d" % st)
            webp(light(st, {q: load(os.path.join(FR, "s%d" % st, q + ".png")) for q, _ in MAPS}, json.load(open(os.path.join(d, "front.json")))), os.path.join(d, "light.bin"), False)
        return
    for st in range(4):
        im = dirt({q: load(os.path.join(FR, "s%d" % st, q + ".png")) for q, _ in MAPS})
        d = os.path.join(OUT, "s%d" % st)
        for q, lossy in MAPS:
            webp(im[q][:ROWS], os.path.join(d, q + (".webp" if lossy else ".bin")), lossy)
        p = os.path.join(d, "front.json")
        j = json.load(open(p))
        webp(light(st, im, j), os.path.join(d, "light.bin"), False)
        j["iso"]["height"] = ROWS / SCALE
        json.dump(j, open(p, "w"), ensure_ascii=False, indent=1)
    print("tamam", flush=True)


if __name__ == "__main__":
    main()
