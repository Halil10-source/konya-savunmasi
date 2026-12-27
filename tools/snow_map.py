"""Kar haritası: derinlik görüntüsünden yukarı bakan, üstü açık yüzeyleri bulur ve karın oraya hangi sırayla tutunacağını
0..255 yazar (yüksek değer önce örtülür). Shader (map_bg, weather.y) bu değeri kar kalınlığıyla eşikler.
Alt yarısı örtünün kabartısıdır (128 düz): altında kalan taşların tümsekleri, rüzgârın yığdığı sırtlar.
kullanım: python3 tools/snow_map.py [assets/scenes/front/s0 ...]   -> snow.bin (kayıplı gri webp; üst yarısı sıra, alt yarısı kabartı)"""
import json, os, sys, glob, io
import numpy as np
from PIL import Image
from scipy.ndimage import minimum_filter, gaussian_filter, map_coordinates, label, distance_transform_edt, uniform_filter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(x, y, f, r, oct=4, order=1):
    o = np.zeros_like(x); w = 0
    for k in range(oct):
        g = r.random((128, 128)).astype(np.float32); s = 0.55 ** k
        o += s * map_coordinates(g, [(y * f) % 128, (x * f) % 128], order=order, mode="grid-wrap"); w += s; f *= 2.1
    o /= w
    return (o - o.mean()) / o.std()


def guided(I, p, r, eps):
    """Kenarı fotoğraftan alan yumuşatma: derinlik görüntüsünün basamaklı kenarı, çizimin yumuşak kenarına oturur."""
    m = lambda a: uniform_filter(a, 2 * r + 1)
    mI, mp = m(I), m(p); a = (m(I * p) - mI * mp) / (m(I * I) - mI * mI + eps); b = mp - a * mI
    return m(a) * I + m(b)


def one(d):
    J = json.load(open(d + "/front.json")); I = J["iso"]
    im = np.asarray(Image.open(d + "/depth.bin").convert("RGB")).astype(np.float32)
    D = (im[..., 0] * 256 + im[..., 1]) / 65535 * (I["dmax"] - I["dmin"]) + I["dmin"]
    H, W = D.shape; sc = I["scale"]
    gm = np.asarray(Image.open(d + "/ground.bin").convert("RGB")).astype(np.float32)
    DG = (gm[..., 0] * 256 + gm[..., 1]) / 65535 * (I["dmax"] - I["dmin"]) + I["dmin"]
    ce, se = np.cos(np.radians(I["elev_deg"])), np.sin(np.radians(I["elev_deg"]))
    sx = I["sx0"] + (np.arange(W, dtype=np.float32) + 0.5) / sc
    sy = (I["sy0"] + (np.arange(H, dtype=np.float32) + 0.5) / sc)[:, None]
    v = se * sy - ce * D; h = -(ce * sy + se * D)
    # yüzey eğimi: iki yandan küçük olan fark (kenarda taşmaz)
    Ds = gaussian_filter(D, 0.7)
    def grad(a, ax):
        f = np.diff(a, axis=ax, append=np.take(a, [-1], axis=ax)) * sc; b = np.roll(f, 1, axis=ax)
        return np.where(np.abs(f) < np.abs(b), f, b)
    wx, wy = grad(Ds, 1), -grad(Ds, 0)      # dw/dx, dw/dy_yukarı (w = -D)
    n = np.stack([wx, wy, np.ones_like(wx)]); n /= np.linalg.norm(n, axis=0)
    up = ce * n[1] + se * n[2]
    # üstü kapalı mı: aynı düşey çizgide yukarı doğru yürü, orada bir yüzey var mı
    cov = np.zeros((H, W), np.float32)
    for dh in np.arange(16, 230, 3.0):
        k = int(round(dh * ce * sc))
        q = np.full_like(D, 1e9); q[k:] = D[:H - k]
        cov = np.maximum(cov, (np.abs(q - (D - dh * se)) < 5.0) & (dh > 18))
    cov = gaussian_filter(cov.astype(np.float32), 2.5)
    r = np.random.default_rng(7)
    X = np.broadcast_to(sx, D.shape).astype(np.float32); V = v.astype(np.float32)
    lo, hi = fbm(X, V, 0.011, r), fbm(X, V, 0.11, r, 3)
    h2 = gaussian_filter(h, 2.5); hollow = np.clip((gaussian_filter(h, 8) - h2) / 3.0, -1, 1)      # ince çatlak sayılmaz
    crest = ss(0.6, 4.0, gaussian_filter(h, 7) * -1 + h2)      # çevresinden yüksek taş, kiriş, kum torbası sırtı
    flat = ss(0.60, 0.93, up); flat = gaussian_filter(np.maximum(flat, crest * ss(0.38, 0.72, up)), 0.8)
    # yerdeki ufak taş, kırık, çatlak: birkaç santimlik kar yan yüzlerini de kapatır, altında tümsek olarak kalır; iri molozun
    # yan yüzü açıkta durur. Yükseklik o yerdeki geniş zemine göre ölçülür.
    hg = -(ce * sy + se * DG)
    base = np.minimum(minimum_filter(gaussian_filter(h, 1.0), 41), hg)
    base = gaussian_filter(base, 9)
    low = (1 - ss(6.0, 15.0, h - base)) * ss(-40.0, -14.0, h - gaussian_filter(h, 25)) * (np.abs(h - hg) < 26)
    low = gaussian_filter(low.astype(np.float32), 0.8)
    flat = np.maximum(flat, low * (0.93 - 0.05 * np.clip(hi, -1, 1)))
    # içeride kalan yerler: bina pencerelerinden görünen döşemeler ve tramvayın içi
    rot = np.radians(I["rot_deg"]); A = 0.70710678
    wxx, wyy = (X + V) * A, (V - X) * A
    lx, ly = wxx * np.cos(rot) + wyy * np.sin(rot), -wxx * np.sin(rot) + wyy * np.cos(rot)
    far = (flat > 0.3) & (ly < -335)
    lab, k = label(far); area = np.bincount(lab.ravel())
    flat = np.where(far & (area[lab] < 9000), 0, flat)
    if J.get("perch") and not J.get("city"):                     # nişancının odası (öteki şehirlerde yeri açık havadadır)
        px, py, pz = J["perch"]["p"]
        flat = np.where((np.hypot(lx - px, ly - py) < 95) & (np.abs(h - pz) < 16), 0, flat)
    tram = [o["c"] for o in J["obstacles"] if o["kind"] == "circle" and abs(o["c"][1] + 268) < 6]
    if tram:
        x0, x1 = min(c[0] for c in tram) - 60, max(c[0] for c in tram) + 60
        flat = np.where((lx > x0) & (lx < x1) & (np.abs(ly + 268) < 48) & (h > 16) & (h < 118), 0, flat)
    drift = np.clip(gaussian_filter(1 - flat, 9) * 1.4, 0, 0.8) * flat
    # siperin dış dibi: rüzgâr karı duvara yığar, yığıntı bordüre doğru incelir (parke şerit çıplak kalmaz)
    bx = J.get("barricade_x", -24.0)
    foot = ss(bx - 14, bx + 10, lx) * (1 - ss(bx + 40, bx + 150, lx + 14 * hi)) * (h < 14)
    lo = np.maximum(lo, -1.7) + foot * (1.15 + 0.6 * np.clip(-lo, 0, 1.7))
    F = 0.57 + 0.13 * lo + 0.055 * hi + np.where(hollow > 0, 0.12, 0.05) * hollow + 0.20 * drift + 0.10 * crest
    # saçak altı: rüzgâr karı içeri savurur, sınır cetvelle çizilmiş gibi durmaz
    F *= flat * (1 - ss(0.30, 0.92, gaussian_filter(cov, 7) + 0.13 * hi + 0.12 * lo) * (0.35 + 0.65 * gaussian_filter(cov, 3)))
    # ateş varilinin çevresi ve kahramanla ekibin gezindiği yer erir, çiğnenir
    fire = next((q["p"] for q in J["fx"] if q["kind"] == "fire"), (-110, -14))
    for (gx, gy, z, rad, k) in [(fire[0], fire[1], 0, 62, 1.0)] + [(p["p"][0], p["p"][1], p["p"][2], 26, 0.55) for p in J["posts"]] + [(*J["hero"], 34, 0.7)] + [(*q["p"], 64, 0.9) for q in J["nests"]]:
        u0, v0 = [t for t in iso(gx, gy, rot)]
        dd = np.hypot(X - u0, V - v0) / rad
        F -= k * (1 - ss(0.55, 1.15, dd + 0.10 * hi)) * (np.abs(h - z) < 40)
    # örtü kenara doğru incelir; kenar derinlik görüntüsünün basamağını değil, çizimin kendi çizgisini izler
    day = np.asarray(Image.open(d + "/day.webp").convert("L")).astype(np.float32) / 255
    core = np.clip(guided(day, gaussian_filter((F > 0.12).astype(np.float32), 0.9), 3, 0.002), 0, 1)
    F = np.minimum(gaussian_filter(np.clip(F, 0, 1), 1.0), 1.12 * ss(0.10, 1.0, gaussian_filter(core, 0.8)))
    F = gaussian_filter(F, 0.75)
    # kabartı: kar yüzeyinin soldan (terastaki ışıldaklardan) gelen ışığa dönüklüğü (taşların tümseği + rüzgâr sırtları)
    hs = np.clip(gaussian_filter(np.where(low > 0.3, h, gaussian_filter(h, 4)), 2.2) - gaussian_filter(h, 14), -7, 7)
    hs = hs * 0.8 + 1.5 * fbm(X, V * 1.6, 0.017, r, 2, 3) + 0.16 * fbm(X, V * 1.6, 0.11, r, 2, 3)
    hs = gaussian_filter(hs, 1.6)
    rel = (hs - np.roll(np.roll(hs, 3, 1), 1, 0)) * 0.5 + (hs - gaussian_filter(hs, 9)) * 0.10
    G = np.clip(0.5 + 0.34 * np.tanh(rel * 0.9) / np.tanh(1.0), 0, 1)
    out = Image.fromarray((np.concatenate([F, G]) * 255 + 0.5).astype(np.uint8)).convert("RGB")
    b = io.BytesIO(); out.save(b, "WEBP", quality=90, method=6)
    open(d + "/snow.bin", "wb").write(b.getvalue())
    print(os.path.basename(d), "yukarı bakan %.0f%%" % (100 * flat.mean()), "kapalı %.1f%%" % (100 * (cov > 0.5).mean()), len(b.getvalue()) // 1024, "KB")
    return F


def iso(x, y, rot):
    c, s, A = np.cos(rot), np.sin(rot), 0.70710678
    return x * (c - s) * A - y * (s + c) * A, x * (c + s) * A + y * (c - s) * A


if __name__ == "__main__":
    for d in sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "assets/scenes/front/s?"))):
        one(d.rstrip("/"))
