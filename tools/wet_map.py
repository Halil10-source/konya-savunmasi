"""Yağmur haritası (yarım çözünürlük, kayıpsız webp, RGBA): derinlik görüntüsünden suyun nerede birikeceğini ve o suda neyin yansıyacağını çıkarır.
R su birikme sırası (yüksek değer önce dolar), G yansıma: suya bakan ışının vurduğu yer kaç yarım piksel yukarıda,
B iki yarı: 0..0.5 yağmur alıyor mu (çatı, saçak altı ve içeriler kuru), 0.5..1 suda gökyüzü mü görünüyor; A yatay ve ıslak zemin mi. Shader: map_bg, weather.x.
kullanım: python3 tools/wet_map.py [assets/scenes/front/s0 ...]   -> wet.bin"""
import json, os, sys, glob, io
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter, median_filter, minimum_filter, distance_transform_edt
from snow_map import ss, fbm, ROOT


def even(a, s=4.0, step=8, near=13):
    """Yakın değerler kendi aralarında yumuşar, büyük sıçramalar yerinde kalır (satır satır oynama suda yatay çizgi olur)."""
    n = int(a.max()) // step + 2; lv = []
    for i in range(n):
        w = (np.abs(a - i * step) < near).astype(np.float32); lv.append(gaussian_filter(a * w, s) / (gaussian_filter(w, s) + 1e-4))
    lv = np.stack(lv); i = np.clip(a / step, 0, n - 1.001); k = i.astype(int); f = i - k; y, x = np.indices(a.shape)
    g = lv[k, y, x] * (1 - f) + lv[k + 1, y, x] * f
    return np.where(np.abs(g - a) < near, g, a).astype(np.float32)


def one(d):
    J = json.load(open(d + "/front.json")); I = J["iso"]
    im = np.asarray(Image.open(d + "/depth.bin").convert("RGB")).astype(np.float32)
    D = (im[..., 0] * 256 + im[..., 1]) / 65535 * (I["dmax"] - I["dmin"]) + I["dmin"]
    D = D[: D.shape[0] // 2 * 2, : D.shape[1] // 2 * 2][1::2, 1::2]
    H, W = D.shape; sc = I["scale"] / 2
    ce, se = np.cos(np.radians(I["elev_deg"])), np.sin(np.radians(I["elev_deg"]))
    sx = I["sx0"] + (np.arange(W, dtype=np.float32) + 0.75) / sc
    sy = (I["sy0"] + (np.arange(H, dtype=np.float32) + 0.75) / sc)[:, None]
    v = se * sy - ce * D; h = -(ce * sy + se * D)
    X = np.broadcast_to(sx, D.shape).astype(np.float32); V = v.astype(np.float32)
    # yatay mı: yüzey yüksekliği iki yönde de az değişiyor
    hs = median_filter(h, 3)
    def slope(a, ax):
        f = np.abs(np.diff(a, axis=ax, append=np.take(a, [-1], axis=ax))) * sc; return np.minimum(f, np.roll(f, 1, axis=ax))
    flat = 1 - ss(0.16, 0.42, gaussian_filter(np.hypot(slope(hs, 1), slope(hs, 0)), 0.8))
    # üstü kapalı: aynı düşey çizgide yukarıda bir yüzey var
    cov = np.zeros((H, W), np.float32)
    for dh in np.arange(18, 230, 3.0):
        k = int(round(dh * ce * sc)); q = np.full_like(D, 1e9); q[k:] = D[:H - k]
        cov = np.maximum(cov, np.abs(q - (D - dh * se)) < 5.0)
    cov = ss(0.25, 0.8, gaussian_filter(cov, 3.0))
    rot = np.radians(I["rot_deg"]); A = 0.70710678
    wxx, wyy = (X + V) * A, (V - X) * A
    lx, ly = wxx * np.cos(rot) + wyy * np.sin(rot), -wxx * np.sin(rot) + wyy * np.cos(rot)
    dry = np.zeros_like(D)
    if J.get("perch") and not J.get("city"):
        px, py, pz = J["perch"]["p"]; dry = np.maximum(dry, (np.hypot(lx - px, ly - py) < 95) & (np.abs(h - pz) < 16))
    tram = [o["c"] for o in J["obstacles"] if o["kind"] == "circle" and abs(o["c"][1] + 268) < 6]
    if tram:
        x0, x1 = min(c[0] for c in tram) - 60, max(c[0] for c in tram) + 60
        dry = np.maximum(dry, (lx > x0) & (lx < x1) & (np.abs(ly + 268) < 48) & (h > 16) & (h < 118))
    expo = (1 - cov) * (1 - gaussian_filter(dry.astype(np.float32), 1.0))
    # birikme: geniş çukurlar, kaldırım dibi (yağmur oluğu), gelişigüzel çöküntüler
    r = np.random.default_rng(11)
    lo, mid, hi = fbm(X, V, 0.0075, r), fbm(X, V, 0.028, r), fbm(X, V, 0.12, r, 3)
    wgt = (flat > 0.5) & (np.abs(h) < 14); wf = wgt.astype(np.float32)
    mean = gaussian_filter(h * wf, 26) / (gaussian_filter(wf, 26) + 1e-3); hollow = np.clip((mean - gaussian_filter(h, 1.5)) / 3.0, -1.5, 1.2)
    big = maximum_filter(np.where(np.abs(h) < 12, h, -50), size=(int(13 * sc * se) | 1, int(13 * sc) | 1)); gut = gaussian_filter(ss(2.5, 5.0, big - h) * wf, 2.0)
    P = 0.46 + 0.15 * lo + 0.085 * mid + 0.022 * hi + 0.17 * hollow + 0.20 * gut
    P = gaussian_filter(np.clip(P * ss(0.45, 0.95, gaussian_filter(flat, 1.2)) * expo * np.where(np.abs(h) < 14, 1.0, 0.86), 0, 1), 0.7)
    # yansıma: bakış ışını yatay sudan sekince ekranda düz yukarı çıkar; ilk vurduğu yüzey suda görünen şeydir
    a, b = 2 * ce * se, ce * ce - se * se
    S = D.copy()                                    # tramvayın pencereleri: suda, içerisi değil yan yüzün düzlemi görünür
    if tram:
        m = maximum_filter(((lx > x0) & (lx < x1) & (np.abs(ly + 268) < 52) & (h > 6) & (h < 122)).astype(np.uint8), 3) > 0
        c = maximum_filter(minimum_filter(D, size=(3, 61)), size=(3, 61)); S = np.where(m, np.minimum(D, c), D)
    off = np.zeros((H, W), np.uint8); left = flat > 0.05
    for k in range(3, 255):
        t = k / sc / a; q = np.full_like(D, 1e9); q[k:] = S[:H - k]
        e = D + b * t - q; hit = left & (e >= 0.5) & (e < 9.0 + 0.10 * t)
        off[hit] = k; left &= ~hit
    # ışın ince bir şeyin arkasından geçip hiçbir şeye vurmadıysa gökyüzü; tek tük delikler çevresinden dolar
    m = median_filter(off, size=(5, 9)); off = np.where((off == 0) | (np.abs(off.astype(int) - m) > 3), m, off)
    # çukurun kendi iç kıyısı ve üç beş taş suda ayrı bir görüntü oluşturmaz: geniş çevrenin gördüğü şey geçerlidir
    m = median_filter(off, size=(17, 27)); o = off.astype(int); off = np.where(((o < 9) & (m > 14)) | (np.abs(o - m) > 26), m, off)
    # taşın, molozun üstünde değer yoktur: en yakın zemininki taşınır ki kenarda çöp okunmasın; gökyüzüne de en yakın yansımanınki
    ii = distance_transform_edt(flat < 0.6, return_distances=False, return_indices=True); off = off[tuple(ii)]
    sky = gaussian_filter((off == 0).astype(np.float32), 0.8)
    ii = distance_transform_edt(off == 0, return_distances=False, return_indices=True); off = off[tuple(ii)].astype(np.float32)
    off = even(off)
    sky = np.maximum(sky, ss(165, 250, off))        # yüksekler suda gökyüzüne karışarak biter, cetvelle kesilmiş gibi değil
    wetf = flat * expo
    out = np.dstack([P * 255 + 0.5, off + 0.5, (0.5 * expo + 0.5 * sky * ss(0.5, 1.0, wetf)) * 255 + 0.5, wetf * 255 + 0.5]).clip(0, 255).astype(np.uint8)
    out[..., 0][out[..., 0] < 70] = 0
    b = io.BytesIO(); Image.fromarray(out).save(b, "WEBP", lossless=True, exact=True, quality=80, method=6)
    open(d + "/wet.bin", "wb").write(b.getvalue())
    g = wgt & (expo > 0.5); print(os.path.basename(d), "su %.0f%%" % (100 * (P[g] > 0.6).mean()), "yansıyan %.0f%%" % (100 * (sky[g] < 0.5).mean()), len(b.getvalue()) // 1024, "KB")
    return out


if __name__ == "__main__":
    for d in sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "assets/scenes/front/s?"))):
        one(d.rstrip("/"))
