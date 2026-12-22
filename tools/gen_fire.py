"""Sürekli yanan ateşin kareleri (varil, vagon, enkaz): yükseldikçe hızlanan, incelen ve kopan alev dilleri.

Dört alev perdesi arka arkaya durur. Her perdede alevin sınırı, yukarı akan ve kendi içinde kıvrılan gürültüyle oyulur;
gürültü zamanda da dönemli olduğundan döngü dikişsizdir. Çıktı flip.gdshader'ın okuduğu önçarpılmış kare tablosudur.

  python tools/gen_fire.py [assets/fx/fire1]
"""
import json, os, sys
import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fx", "fire1")
N, FPS, PX, SPAN, COLS, SS = 48, 30.0, 160, 1.9, 8, 2


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Noise:
    """Üç boyutlu gradyan gürültüsü; ikinci (akış) ve üçüncü (zaman) eksende dönemli."""

    def __init__(self, seed, py, pt):
        r = np.random.default_rng(seed)
        g = r.normal(size=(64, py, pt, 3)); g /= np.linalg.norm(g, axis=-1, keepdims=True)
        self.g, self.py, self.pt = g.astype(np.float32), py, pt

    def __call__(self, x, y, t):
        x0, y0, t0 = np.floor(x).astype(int), np.floor(y).astype(int), np.floor(t).astype(int)
        fx, fy, ft = x - x0, y - y0, t - t0
        q = lambda f: f * f * f * (f * (f * 6 - 15) + 10)
        ux, uy, ut = q(fx), q(fy), q(ft)
        r = 0.0
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    g = self.g[(x0 + i) % 64, (y0 + j) % self.py, (t0 + k) % self.pt]
                    d = g[..., 0] * (fx - i) + g[..., 1] * (fy - j) + g[..., 2] * (ft - k)
                    r = r + d * (ux if i else 1 - ux) * (uy if j else 1 - uy) * (ut if k else 1 - ut)
        return r * 1.55


def curtain(X, Z, ph, seed, half, high, x0):
    """X, Z metre; ph 0..1 döngü. Döner: alev yoğunluğu (0 dışı, 1 göbeği)."""
    big, mid, fin = Noise(seed, 5, 2), Noise(seed + 50, 9, 3), Noise(seed + 90, 16, 4)
    z = np.maximum(Z, 0.0)
    s = 1.55 * z ** 0.72                       # hız yükseldikçe artar: üstteki kıvrımlar uzar
    x = X - x0
    one = np.ones_like(X)
    # akış yönündeki kayma bir döngüde tam dönem sayısıdır
    b = big(x * 1.9 + 7, s * 1.25 - 5 * ph, one * 2 * ph)
    b2 = big(x * 1.7 + 31, s * 1.5 - 5 * ph, one * 2 * ph + 0.7)
    lean = 0.05 * np.sin(2 * np.pi * ph) + 0.03 * np.sin(4 * np.pi * ph + seed)
    amp = smooth(z, 0.02, 0.65)
    x = x + amp * (0.24 * b + lean * z * 1.4)
    m = mid(x * 5.2 + 3, s * 2.35 - 9 * ph, one * 3 * ph)
    x = x + amp * 0.075 * m
    f = fin(x * 10.5 + 5, s * 4.2 - 16 * ph, one * 4 * ph)
    m2 = mid(x * 4.4 + 40, s * 1.9 - 9 * ph, one * 3 * ph + 1.3)
    h = high * (1 + 0.42 * b2)                 # diller bir uzar bir kısalır
    t = np.clip(z / h, 0, 1.6)
    w = half * (0.80 + 0.42 * smooth(t, 0.0, 0.22)) * np.clip(1 - t, 0, 1) ** 0.62
    d = 1 - np.abs(x) / np.maximum(w, 1e-3)
    d = np.where(t < 1, d, -1.0)
    d = d * (1 - 0.35 * t) - (0.18 + 0.95 * t) * np.abs(m2) * 1.35 - (0.06 + 0.34 * t) * np.abs(f) - 0.02
    return d


def main():
    ppm = PX / SPAN
    fx, fy = PX / 2, PX * 0.86
    n = PX * SS
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / SS + 0.5 / SS
    X = (xx - fx) / ppm; Z = (fy - yy) / ppm / 0.82      # 35 derece yukarıdan bakış: dikey boy cos 35
    rows = (N + COLS - 1) // COLS
    sheet = np.zeros((rows * PX, COLS * PX, 4), np.float32)
    # (tohum, yarım genişlik, boy, x, taban yüksekliği, parlaklık): arkadan öne
    C = [(3, 0.20, 1.12, 0.03, 0.09, 0.80), (17, 0.15, 0.90, -0.13, 0.045, 0.92), (29, 0.145, 0.80, 0.135, 0.03, 0.94), (41, 0.18, 0.66, 0.0, -0.045, 1.0)]
    for i in range(N):
        ph = i / N
        col = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
        for k, (seed, half, high, x0, z0, br) in enumerate(C):
            d = curtain(X, Z - z0, (ph + 0.23 * k) % 1.0, seed, half, high, x0)
            zz = np.clip((Z - z0) / high, 0, 1.4)
            foot = smooth(Z - z0 - 0.085 * np.clip(np.abs(X - x0) / half, 0, 1.3) ** 2.2, -0.03, 0.07)
            edge = smooth(d, 0.0, 0.13) * foot
            core = smooth(d, 0.06, 0.62)
            heat = np.clip(core * (1.12 - 0.62 * zz) + 0.10 * (1 - zz), 0, 1)
            r = edge * (0.70 + 0.42 * heat); g = edge * (0.12 + 0.62 * heat ** 0.95); b = edge * (0.01 + 0.40 * heat ** 3.2)
            a = edge * (0.34 + 0.50 * heat)
            halo = smooth(d, -0.42, 0.05) * (1 - edge) * 0.13 * foot * (1 - 0.6 * zz)
            c = np.stack([r + halo, g + halo * 0.28, b], -1) * br
            col = c + col * (1 - a)[..., None]; al = a + al * (1 - a)
        q = np.concatenate([col, al[..., None]], -1).reshape(PX, SS, PX, SS, 4).mean((1, 3))
        y0, x0 = (i // COLS) * PX, (i % COLS) * PX
        sheet[y0:y0 + PX, x0:x0 + PX] = np.clip(q, 0, 1)
    im = Image.fromarray(np.round(sheet * 255).astype(np.uint8), "RGBA")
    im.save(OUT + ".png", optimize=True)
    json.dump({"n": N, "cols": COLS, "rows": rows, "px": PX, "span_m": SPAN, "foot": [fx, fy], "frames": list(range(N)), "fps": FPS, "x0": None, "z0": 0.0}, open(OUT + ".json", "w"))
    print("TAMAM", im.size, os.path.getsize(OUT + ".png") // 1024, "KB")


main()
