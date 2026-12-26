"""Bomba patlaması karelerinin (he1-3) dibini yumuşatır: simülasyonun yere değen kesiti kesik kenarlı bir çanak gibi
görünüyordu. Dipteki toz bulanıklaşır, gürültüyle yırtılır ve yere yayılan ince bir etekle biter; üst bulut olduğu gibi kalır.
python tools/soften_he.py KAYNAK_KLASOR HEDEF_KLASOR   (kaynak: yumuşatılmamış kareler)"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

S, D = sys.argv[1:3]


def fbm(n, seed, base=5):
    r = np.random.RandomState(seed); o = np.zeros((n, n)); a = 1.0; t = 0.0
    for k in range(4):
        c = base * 2 ** k
        o += a * nd.zoom(r.rand(c + 3, c + 3), n / c, order=3)[:n, :n]; t += a; a *= 0.55
    o /= t
    return (o - o.min()) / (o.max() - o.min())


def ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


for q, nm in enumerate(("he1", "he2", "he3")):
    m = json.load(open(f"{S}/{nm}.json")); p = m["px"]; fy = m["foot"][1]; fx = m["foot"][0]
    A = np.asarray(Image.open(f"{S}/{nm}.png").convert("RGBA")).astype(np.float32) / 255
    O = A.copy()
    yy, xx = np.mgrid[0:p, 0:p].astype(np.float32)
    n1, n2, n3 = (fbm(p, 60 + q * 7 + k) for k in range(3))
    n4 = ss(0.18, 0.82, fbm(p, 90 + q, 9))
    for f in range(m["n"]):
        y0, x0 = f // m["cols"] * p, f % m["cols"] * p
        c = A[y0:y0 + p, x0:x0 + p]
        if c[..., 3].max() < 0.01:
            continue
        grow = min(1.0, 0.35 + f / 12)
        # çanağın kenar bölgesi: ayak hizasının biraz üstünden aşağısı
        w = ss(fy - 34, fy - 6, yy + (n3 - 0.5) * 18)
        sig = 3.5 + 5.0 * grow
        b1 = np.stack([nd.gaussian_filter(c[..., k], sig) for k in range(4)], -1)
        b2 = np.stack([nd.gaussian_filter(c[..., k], (sig * 0.8, sig * (2.2 + 2.6 * grow))) for k in range(4)], -1)
        # gürültüyle kaydır: kenar düz çizgi kalmaz
        dx, dy = (n1 - 0.5) * 30 * grow, (n2 - 0.5) * 16 * grow
        s = lambda im: np.stack([nd.map_coordinates(im[..., k], [np.clip(yy + dy, 0, p - 1), np.clip(xx + dx, 0, p - 1)], order=1) for k in range(4)], -1)
        low = s(b1) * 0.42 + s(b2) * 0.58 * 1.25
        # dip koyu bir topak değil: üstteki tozun rengine yaklaşır (alev kareleri hariç)
        la = np.maximum(low[..., 3:4], 0.02); lc = low[..., :3] / la
        warm = np.clip((lc[..., :1] - lc[..., 2:3]) * 2.2 - 0.25, 0, 1)
        up = c[(c[..., 3] > 0.35) & (yy < fy - 34)]
        if len(up) > 40:
            tone = (up[:, :3] / up[:, 3:4]).mean(0)
            low[..., :3] = (lc + (tone * 0.92 - lc) * 0.62 * (1 - warm)) * low[..., 3:4]
        # yırtılma: tozun seyrek yerleri açılır; aşağı doğru incelir
        a = low[..., 3]
        tear = ss(0.05, 0.60, a * (0.45 + 1.1 * n4)) * (0.42 + 0.72 * n4)
        low = low * (tear * (1.0 - ss(fy - 8, fy + 26, yy + (n1 - 0.5) * 26)))[..., None]
        r = c * (1 - w[..., None]) + low * w[..., None]
        # kare sınırına taşmasın
        e = ss(0, 10, xx) * ss(0, 10, p - 1 - xx) * ss(0, 8, p - 1 - yy)
        O[y0:y0 + p, x0:x0 + p] = r * e[..., None]
    Image.fromarray((O.clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(f"{D}/{nm}.png", optimize=True)
    print(nm, "tamam")
