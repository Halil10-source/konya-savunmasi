"""Patlama yanık izi (scorch0-2.png), basınç dalgası toz halkası (ring.png) ve duman topağı (puff.png)."""
import numpy as np, os, sys
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/fx"
os.makedirs(OUT, exist_ok=True)


def noise(n, cells, seed, octv=5, per=False):
    r = np.random.RandomState(seed); s = np.zeros((n, n)); a = 1.0; t = 0
    for o in range(octv):
        c = cells * 2 ** o
        g = r.rand(c + 1, c + 1)
        yy, xx = np.mgrid[0:n, 0:n] * (c / n)
        s += a * map_coordinates(g, [yy, xx], order=3 if c < n / 4 else 1, mode="nearest"); t += a; a *= 0.5
    return s / t


def polar(n):
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    return np.hypot(x, y), np.arctan2(y, x)


def ang(th, k, seed, octv=4):
    """Açıya bağlı, dönüşte dikişsiz gürültü."""
    r = np.random.RandomState(seed); s = 0
    for o in range(octv):
        for q in range(3):
            f = k * 2 ** o + q * (o + 1)
            s = s + np.sin(th * f + r.rand() * 6.28) * 0.6 ** o * r.uniform(0.5, 1)
    return s / 3


N = 256
for i in range(3):
    r, th = polar(N)
    rs = np.random.RandomState(60 + i)
    n1, n2, n3 = noise(N, 4, 10 + i), noise(N, 16, 20 + i, 4), noise(N, 7, 25 + i)
    # düzensiz çekirdek: gürültüyle bükülmüş, lekeli kenar
    rw = r + 0.34 * (n1 - 0.5) + 0.22 * (n3 - 0.5) + 0.07 * (n2 - 0.5)
    core = np.clip((0.5 - rw) / 0.3, 0, 1)
    # rastgele yön, boy ve kalınlıkta savrulan kurum kolları (parça parça)
    st = np.zeros((N, N))
    for q in range(17):
        d = np.angle(np.exp(1j * (th - rs.rand() * 6.28))); L = rs.uniform(0.45, 0.95); w = rs.uniform(0.035, 0.16)
        fall = np.clip((L - r) / (0.6 * L), 0, 1) * np.clip(r / 0.25, 0, 1)
        st = np.maximum(st, np.exp(-(d / w) ** 2) * fall * rs.uniform(0.35, 0.8))
    st *= np.clip((n2 - 0.36) * 3.4, 0, 1)
    # etrafa saçılmış is ve toprak benekleri
    sp = np.zeros((N, N))
    yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / N * 2 - 1
    for q in range(70):
        t_ = rs.rand() * 6.28; d = 0.32 + 0.6 * rs.rand() ** 1.3; s_ = rs.uniform(0.006, 0.026)
        sp = np.maximum(sp, np.exp(-((xx - d * np.cos(t_)) ** 2 + (yy - d * np.sin(t_)) ** 2) / s_ ** 2) * rs.uniform(0.4, 0.9))
    a = np.clip(core * (0.66 + 0.7 * (n2 - 0.4)) + st * 0.7 + sp * 0.75, 0, 0.9)
    ash = np.clip((n2 - 0.52) * 5, 0, 1) * np.clip(1 - np.abs(rw - 0.26) / 0.24, 0, 1)
    pit = np.clip(1 - rw / 0.2, 0, 1)
    c = np.stack([0.05 + 0.2 * ash, 0.042 + 0.175 * ash, 0.034 + 0.145 * ash], -1) * (1 - 0.55 * pit[..., None])
    a *= np.clip((1.0 - r) / 0.1, 0, 1)
    Image.fromarray((np.dstack([c, a]) * 255).clip(0, 255).astype(np.uint8), "RGBA").save(f"{OUT}/scorch{i}.png")

r, th = polar(N)
n1 = noise(N, 9, 77)
rr = r + 0.03 * ang(th, 3, 5, 3) + 0.2 * (n1 - 0.5)
a = np.clip(1 - np.abs(rr - 0.7) / 0.27, 0, 1) ** 1.3 * (0.1 + 1.3 * n1) * 0.85 + 0.16 * np.clip(1 - rr / 0.8, 0, 1)
a *= np.clip((1 - r) / 0.1, 0, 1)
Image.fromarray((np.dstack([np.ones((N, N, 3)), np.clip(a, 0, 1)]) * 255).astype(np.uint8), "RGBA").save(f"{OUT}/ring.png")

# duman topağı: kabarık kenarlı, üstten ışık alan küme (parçacıklarda kullanılır)
n = 64
r, th = polar(n)
rs = np.random.RandomState(4)
h = np.zeros((n, n)); yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
for k in range(26):
    q = rs.rand() * 6.28; d = rs.rand() ** 0.6 * 0.52; s = rs.uniform(0.2, 0.4)
    b = np.sqrt(np.clip(1 - ((xx - d * np.cos(q)) ** 2 + (yy - d * np.sin(q)) ** 2) / s ** 2, 0, 1)) * s
    h = np.maximum(h, b + 0.16 * (1 - d))
h = gaussian_filter(h, 0.9)
gy, gx = np.gradient(h)
lit = np.clip(0.8 - gy * 3.2 - gx * 1.6, 0.45, 1.0)
a = np.clip(h / h.max(), 0, 1) ** 1.25 * np.clip((1 - r) / 0.22, 0, 1) * (0.75 + 0.5 * (noise(n, 6, 9, 3) - 0.4))
Image.fromarray((np.dstack([lit, lit, lit, np.clip(a * 0.95, 0, 1)]) * 255).astype(np.uint8), "RGBA").save(f"{OUT}/puff.png")
# önizleme
bg = np.full((N, N * 5, 3), (120, 112, 104), np.uint8); im = Image.fromarray(bg)
for i, nme in enumerate(["scorch0", "scorch1", "scorch2", "ring", "puff"]):
    q = Image.open(f"{OUT}/{nme}.png"); q = q.resize((N, N)) if nme == "puff" else q
    im.paste(q, (i * N, 0), q)
im.save(os.environ.get("PREV", "/tmp/fxprev.png"))
