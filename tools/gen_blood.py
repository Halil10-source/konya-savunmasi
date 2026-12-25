#!/usr/bin/env python3
"""Kan dokuları atlası: assets/gibs/blood.png (1024x1280) + hücre tablosu assets/gibs/blood.json.

Lekeler damlacık birikiminden benzetilir (kalınlık alanı); kanallar: R,G yüzey normali, B kalınlık/yayılma sırası, A örtme.
Göllenmede B alanı kenara uzaklıktır: shader eşiği düşürdükçe leke loblar hâlinde yayılır.
"""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "gibs")
os.makedirs(OUT, exist_ok=True)
SSAA = 2
rng = np.random.RandomState(11)


def fbm(h, w, base, octv=4, seed=0):
    r = np.random.RandomState(seed); o = np.zeros((h, w)); a = 1.0; t = 0
    for k in range(octv):
        n = max(2, int(base * 2 ** k)); g = r.rand(n + 3, n + 3)
        o += a * ndi.zoom(g, ((h + 2) / (n + 0.0), (w + 2) / (n + 0.0)), order=3)[:h, :w]; t += a; a *= 0.5
    return o / t


class Field:
    def __init__(s, w, h):
        s.w, s.h = w * SSAA, h * SSAA
        s.t = np.zeros((s.h, s.w), np.float32)
        s.Y, s.X = np.mgrid[0:s.h, 0:s.w].astype(np.float32) / SSAA

    def drop(s, x, y, r, el=1.0, ang=0.0, hgt=1.0):
        """Elips damla (el: boy/en), küre başlığı kalınlığı."""
        R = r * el + 2
        x0, x1 = int(max(0, (x - R) * SSAA)), int(min(s.w, (x + R) * SSAA + 1)); y0, y1 = int(max(0, (y - R) * SSAA)), int(min(s.h, (y + R) * SSAA + 1))
        if x1 <= x0 or y1 <= y0:
            return
        X = s.X[y0:y1, x0:x1] - x; Y = s.Y[y0:y1, x0:x1] - y
        c, sn = np.cos(ang), np.sin(ang); u = (X * c + Y * sn) / (r * el); v = (-X * sn + Y * c) / r
        q = np.sqrt(np.clip(1 - u * u - v * v, 0, None)) * hgt * min(1.0, 0.35 + r / 14)
        a = s.t[y0:y1, x0:x1]; s.t[y0:y1, x0:x1] = np.maximum(a, q) + 0.35 * np.minimum(a, q)

    def tail(s, x, y, r, L, ang, hgt=0.8):
        """İncelen kuyruk ve ucunda damla."""
        n = int(L / max(0.6, r * 0.35)) + 2
        for i in range(n):
            k = i / (n - 1); s.drop(x + np.cos(ang) * L * k, y + np.sin(ang) * L * k, max(0.45, r * (1 - 0.82 * k ** 0.6)), 1.3, ang, hgt * (1 - 0.35 * k))
        s.drop(x + np.cos(ang) * L * 1.04, y + np.sin(ang) * L * 1.04, max(0.6, r * 0.42), 1.35, ang, hgt)


def finish(f, warp=3.0, seed=0, pool=False, grain=0.35):
    t = f.t
    h, w = t.shape
    dx, dy = fbm(h, w, 7, 4, seed) - 0.5, fbm(h, w, 7, 4, seed + 1) - 0.5
    Y, X = np.mgrid[0:h, 0:w]
    t = ndi.map_coordinates(t, [Y + dy * warp * SSAA * 2, X + dx * warp * SSAA * 2], order=1, mode="constant")
    cov = np.clip(t * 9, 0, 1)
    if pool:
        ds = ndi.distance_transform_edt(t > 0.06) / SSAA
        ht = np.clip(1 - np.exp(-ds / 5.0), 0, 1)
        fld = np.clip(ds / max(1e-3, ds.max()), 0, 1) ** 0.75
        fld = np.clip(fld * (0.7 + 0.6 * fbm(h, w, 5, 3, seed + 5)), 0, 1)
    else:
        ht = ndi.gaussian_filter(t, 1.1 * SSAA); fld = np.clip(t, 0, 1)
    ht = ht + grain * 0.06 * fbm(h, w, 40, 3, seed + 9)
    gy, gx = np.gradient(ht * (9 if pool else 6) * SSAA)
    nx, ny = -gx, -gy; nl = np.sqrt(nx * nx + ny * ny + 1)
    o = np.dstack([0.5 + 0.5 * nx / nl, 0.5 + 0.5 * ny / nl, fld, cov])
    o = o.reshape(h // SSAA, SSAA, w // SSAA, SSAA, 4).mean((1, 3))
    fade = np.ones(o.shape[:2]); b = 5
    for i in range(b):
        k = i / b; fade[i, :] *= k; fade[-1 - i, :] *= k; fade[:, i] *= k; fade[:, -1 - i] *= k
    o[..., 3] *= fade
    return (np.clip(o, 0, 1) * 255).round().astype(np.uint8)


def splat(sz, seed):
    r = np.random.RandomState(seed); f = Field(sz, sz); c = sz / 2
    for _ in range(26):
        a = r.rand() * 6.28; d = r.rand() ** 0.8 * sz * 0.13; f.drop(c + np.cos(a) * d, c + np.sin(a) * d, r.uniform(0.04, 0.09) * sz, 1.2, a)
    for _ in range(r.randint(16, 26)):        # dışa fırlayan parmaklar
        a = r.rand() * 6.28; d = sz * r.uniform(0.1, 0.17); f.tail(c + np.cos(a) * d, c + np.sin(a) * d, sz * r.uniform(0.008, 0.024), sz * r.uniform(0.05, 0.24) , a)
    for _ in range(150):
        a = r.rand() * 6.28; d = sz * (0.16 + 0.3 * r.rand() ** 1.4); q = sz * 0.0035 * (1 + r.pareto(1.6)); q = min(q, sz * 0.022)
        f.drop(c + np.cos(a) * d, c + np.sin(a) * d, max(0.5, q), 1 + 1.6 * r.rand() * d / sz * 2, a, 0.8)
    return finish(f, 2.4, seed)


def cast(sz, seed, spread=0.32, n=260):
    """Yönlü sıçrama: kaynak solda, +x'e doğru uzayan damlalar."""
    r = np.random.RandomState(seed); f = Field(sz, sz); c = sz / 2
    for _ in range(n):
        d = r.beta(1.3, 2.0); a = r.normal(0, spread) * (0.45 + 0.55 * d); q = min(sz * 0.0032 * (1 + r.pareto(1.35)), sz * 0.03) * (1.1 - 0.5 * d)
        x, y = 8 + d * (sz - 22) * np.cos(a), c + d * (sz - 22) * np.sin(a); el = 1.3 + 3.0 * d * r.rand()
        if q > 1.4 and r.rand() < 0.6:
            f.tail(x, y, q, q * r.uniform(3, 9), a)
        else:
            f.drop(x, y, max(0.5, q), el, a, 0.85)
    for _ in range(10):
        f.drop(12 + r.rand() * sz * 0.14, c + r.normal(0, sz * 0.03), sz * r.uniform(0.012, 0.035), 1.8, 0)
    return finish(f, 1.6, seed)


def pool(sz, seed):
    r = np.random.RandomState(seed); f = Field(sz, sz); c = sz / 2
    for _ in range(34):
        a = r.rand() * 6.28; d = r.rand() ** 0.7 * sz * 0.24; f.drop(c + np.cos(a) * d * 1.15, c + np.sin(a) * d * 0.95, sz * r.uniform(0.06, 0.15), 1.3, r.rand() * 3)
    for _ in range(4):
        a = r.rand() * 6.28; f.tail(c + np.cos(a) * sz * 0.2, c + np.sin(a) * sz * 0.2, sz * 0.045, sz * r.uniform(0.08, 0.17), a)
    for _ in range(26):
        a = r.rand() * 6.28; d = sz * r.uniform(0.33, 0.46); f.drop(c + np.cos(a) * d, c + np.sin(a) * d, sz * 0.004 * (1 + r.pareto(1.8)), 1.2, a, 0.7)
    return finish(f, 6.5, seed, True)


def _grit(H, W, seed):
    """Asfaltın pürüzü 0..1: iri taş başları + ince kum; temas eden beden yalnız yüksek yerlere kan bırakır."""
    r = np.random.RandomState(seed)
    a = ndi.gaussian_filter(r.rand(H, W), 0.8 * SSAA); b = ndi.gaussian_filter(r.rand(H, W), 2.2 * SSAA); c = ndi.gaussian_filter(r.rand(H, W), 7 * SSAA)
    n = lambda q: (q - q.mean()) / q.std()
    g = n(a) * 0.5 + n(b) * 0.75 + n(c) * 0.45
    return np.clip(0.5 + g * 0.2, 0, 1)


def _wander(W, seed, amp, base=3):
    return (fbm(4, W, base, 3, seed)[1] - 0.5) * 2 * amp


def rub(w, h, seed, lanes, blot=0.0, drops=30, seep=0.0):
    """Sürtünme izi, +x yönünde. lanes: (y, en, baş, son, yük, kesinti) — her biri bedenin yere değen bir yeri.
    Kan yükü yol aldıkça azalır: önce dolu ve ıslak, sonra pürüze takılan kuru fırça izi, sonra tek tük benek."""
    r = np.random.RandomState(seed); H, W = h * SSAA, w * SSAA
    grit = _grit(H, W, seed + 3); x = np.arange(W) / W; y = (np.arange(H) / H - 0.5)[:, None]
    t = np.zeros((H, W))
    for li, (ly, lw, x0, x1, load, brk) in enumerate(lanes):
        sd = seed * 31 + li * 7
        cy = ly + _wander(W, sd, 0.10)
        wd = lw * (0.75 + 0.9 * np.clip(fbm(4, W, 6, 3, sd + 1)[1], 0, 1)) * np.clip((x - x0) / 0.05, 0.25, 1) * (1 - 0.45 * np.clip((x - x0) / max(x1 - x0, 1e-3), 0, 1))
        u = (y - cy[None, :]) / wd[None, :]
        # kenar düz çizgi değil: enine tırtık
        u = u * (1 + 0.55 * (fbm(H, W, 16, 3, sd + 2) - 0.5) * 2)
        prof = np.clip(1.25 - np.abs(u) ** 2.2, 0, 1.0)
        k = np.clip((x - x0) / max(x1 - x0, 1e-3), 0, 1)
        ld = load * (1 - k) ** 1.25 * ((x > x0) & (x < x1)) * np.clip((x - x0) / 0.03, 0, 1) * np.clip((x1 - x) / 0.10, 0, 1)
        if brk > 0:      # beden kalkıp iner: iz kesik kesik koyulaşır
            ld = ld * np.clip(0.30 + 1.5 * fbm(4, W, 7, 2, sd + 4)[2] ** 1.6 * 1.6 - brk * 0.55, 0.04, 1.25)
        # boyuna çizikler: kumaşın kıvrımı, sürüklenen kum; kısa ve kopuk
        st = ndi.gaussian_filter(r.rand(H, W), (0.8 * SSAA, 9 * SSAA)); st = (st - st.mean()) / st.std()
        wet = ld[None, :] * prof * (1 + 0.34 * st)
        d = np.clip((wet - (1 - grit) * 0.62) * 2.6, 0, 1) * np.clip(wet * 2.2, 0, 1)
        t = np.maximum(t, d * np.clip(0.18 + 0.75 * wet, 0, 0.9)) + 0.15 * np.minimum(t, d)
    f = Field(w, h); f.t = t.astype(np.float32)
    if blot > 0:      # ilk değdiği yerde ezilmiş ıslak leke
        q = Field(w, h)
        for _ in range(34):
            a = r.rand() * 6.28; e = r.rand() ** 0.6 * h * 0.17 * blot
            q.drop(w * 0.16 + np.cos(a) * e * 1.5, h * 0.5 + np.sin(a) * e, h * r.uniform(0.02, 0.075) * blot, 1.7, r.normal(0, 0.3), 0.8)
        yy, xx = np.mgrid[0:H, 0:W]; wx, wy = (fbm(H, W, 14, 3, sd2) - 0.5 for sd2 in (seed + 40, seed + 41))
        b = ndi.map_coordinates(q.t, [yy + wy * h * 0.16 * SSAA, xx + wx * h * 0.2 * SSAA], order=1)
        f.t = np.maximum(f.t, np.clip(b * 1.1 - (1 - grit) * 0.35, 0, 1)).astype(np.float32)
    for _ in range(drops):      # yana sıçrayan ince damlalar
        dx = r.beta(1.2, 1.8); f.drop(w * (0.06 + 0.86 * dx), h * 0.5 + r.normal(0, h * 0.17), max(0.45, 0.5 * (1 + r.pareto(2.2)) * (1.15 - 0.5 * dx)), r.uniform(1.0, 2.6), r.normal(0, 0.35), 0.8)
    return finish(f, 1.7, seed)


def drag(w, h, seed):
    """Yere çarpıp kayan beden: ıslak başlar, sürtündükçe kurur."""
    r = np.random.RandomState(seed); L = []
    L.append((r.normal(0, 0.03), r.uniform(0.10, 0.14), 0.05, r.uniform(0.72, 0.95), 1.15, 0.0))
    for _ in range(r.randint(2, 5)):
        x0 = r.uniform(0.08, 0.35); L.append((r.normal(0, 0.15), r.uniform(0.018, 0.06), x0, x0 + r.uniform(0.25, 0.58), r.uniform(0.6, 1.0), 0.3))
    return rub(w, h, seed, L, r.uniform(0.7, 1.15), 40)


def crawl(w, h, seed):
    """Sürünen gövdenin izi: ortada kopuktan sızan kesik iz, yanlarda çekilen dirsek ve el sürtmeleri. Uçlar incelir, üst üste biner."""
    r = np.random.RandomState(seed); L = []
    a = r.uniform(0.05, 0.10) * (1 if seed % 2 else -1)
    L.append((a, r.uniform(0.045, 0.075), 0.02, 0.98, 1.05, 0.55)); L.append((-a * r.uniform(0.6, 1.2), r.uniform(0.02, 0.045), r.uniform(0.0, 0.25), r.uniform(0.7, 1.0), 0.85, 0.8))
    for sgn in (-1, 1):
        if r.rand() < 0.7:
            x0 = r.uniform(0.1, 0.55); L.append((sgn * r.uniform(0.2, 0.29), r.uniform(0.015, 0.035), x0, x0 + r.uniform(0.16, 0.34), r.uniform(0.55, 0.8), 0.2))
    return rub(w, h, seed, L, 0.0, 16)


def mist(sz, seed):
    n = fbm(sz, sz, 5, 5, seed); n2 = fbm(sz, sz, 18, 3, seed + 3); y, x = np.mgrid[0:sz, 0:sz] / (sz - 1.0) * 2 - 1
    d = np.sqrt(x * x + y * y); a = np.clip((1 - d) * 1.5 - 0.15 + (n - 0.5) * 2.4, 0, 1) * np.clip((1 - d) * 4, 0, 1) * (0.55 + 0.9 * (n2 - 0.3))
    gy, gx = np.gradient(ndi.gaussian_filter(n, 2) * 10)
    return (np.clip(np.dstack([0.5 - gx, 0.5 - gy, a, a * 0.85]), 0, 1) * 255).astype(np.uint8)


def streak(sz, seed):
    """Uçan damla: +x yönünde uzamış, arkasında ip gibi kuyruk."""
    r = np.random.RandomState(seed); f = Field(sz, sz); c = sz / 2
    f.drop(sz * 0.74, c, sz * r.uniform(0.09, 0.13), 1.5, 0); x = sz * 0.7; q = sz * 0.075
    while x > sz * 0.1:
        f.drop(x, c + r.normal(0, sz * 0.012), max(0.7, q), 1.6, 0, 0.9); x -= q * r.uniform(0.7, 1.3); q *= r.uniform(0.84, 0.98)
        if r.rand() < 0.12:
            x -= sz * 0.07
    return finish(f, 1.2, seed)


def strand(sz, seed):
    """Atardamar fışkırması: kıvrımlı, boğumlu kordon ve kopan damlalar."""
    r = np.random.RandomState(seed); f = Field(sz, sz); y = sz / 2; v = 0
    for i in range(int(sz * 1.5)):
        x = sz * 0.06 + i * 0.6
        if x > sz * 0.94:
            break
        v = v * 0.92 + r.normal(0, 0.05); y += v; y += (sz / 2 - y) * 0.03
        q = sz * 0.035 * (0.55 + 0.6 * abs(np.sin(i * 0.23 + seed)) + 0.3 * r.rand())
        if (i // 11 + seed) % 7 != 0:
            f.drop(x, y, q, 1.5, 0)
        if r.rand() < 0.08:
            f.drop(x, y + r.normal(0, sz * 0.1), sz * 0.014, 1.4, 0)
    return finish(f, 1.0, seed)


def chunk(sz, seed):
    r = np.random.RandomState(seed); f = Field(sz, sz); c = sz / 2
    for _ in range(9):
        f.drop(c + r.normal(0, sz * 0.1), c + r.normal(0, sz * 0.07), sz * r.uniform(0.08, 0.17), r.uniform(1, 1.7), r.rand() * 3, r.uniform(0.6, 1))
    return finish(f, 3.0, seed, False, 2.5)


def chip(sz, seed):
    r = np.random.RandomState(seed); n = r.randint(4, 6); a = np.sort(r.rand(n) * 6.28); p = np.stack([np.cos(a) * r.uniform(.16, .3, n), np.sin(a) * r.uniform(.1, .22, n)], 1)
    y, x = np.mgrid[0:sz * 4, 0:sz * 4] / (sz * 4.0) - 0.5; m = np.ones(x.shape, bool)
    for i in range(n):
        q, b = p[i], p[(i + 1) % n]; m &= (b[0] - q[0]) * (y - q[1]) - (b[1] - q[1]) * (x - q[0]) > -0.004
    m = m.reshape(sz, 4, sz, 4).mean((1, 3)); g = 0.62 + 0.38 * fbm(sz, sz, 6, 3, seed)
    return (np.dstack([np.full((sz, sz), .5 + r.uniform(-.2, .2)), np.full((sz, sz), .5 + r.uniform(-.2, .2)), g, m]) * 255).clip(0, 255).astype(np.uint8)


def main():
    A = np.zeros((1280, 1024, 4), np.uint8); A[..., :2] = 128; T = {}

    def put(n, im, x, y):
        A[y:y + im.shape[0], x:x + im.shape[1]] = im; T.setdefault(n, []).append([x, y, im.shape[1], im.shape[0]])
    for i in range(4):
        put("splat", splat(256, 21 + i), i * 256, 0)
        put("cast", cast(256, 41 + i, (0.30, 0.2, 0.42, 0.13)[i], (260, 220, 300, 160)[i]), i * 256, 256)
    for i in range(4):
        put("pool", pool(256, 61 + i), i * 256, 512)
        put("crawl", crawl(256, 128, 171 + i), i * 256, 1024)
        put("drag", drag(256, 128, 191 + i), i * 256, 1152)
    for i in range(4):
        put("mist", mist(128, 81 + i), i * 128, 768)
        put("spot", splat(128, 91 + i), 512 + i * 128, 768)
    for i in range(8):
        put("drop", streak(64, 101 + i), i * 64, 896); put("strand", strand(64, 121 + i), 512 + i * 64, 896)
        put("chunk", chunk(64, 141 + i), i * 64, 960); put("chip", chip(64, 161 + i), 512 + i * 64, 960)
    Image.fromarray(A).save(os.path.join(OUT, "blood.png"))
    json.dump(T, open(os.path.join(OUT, "blood.json"), "w"), separators=(",", ":"))
    print("ok", {k: len(v) for k, v in T.items()})


main()
