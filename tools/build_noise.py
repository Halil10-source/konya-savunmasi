"""Ekranı kaplayan shader'ların (sis, ıslak zemin, kar örtüsü, yağış, projektör tozu) okuduğu döşenir dokular.
Gürültü her pikselde yeniden hesaplanmaz: telefonda tam ekran geçişlerin süresi üçte bire iner.

  assets/fx/tile.png   512²: R 3 oktavlı, G 4 oktavlı değer gürültüsü (16 hücre), B piksel başına rastgele, A 8 hücrelik tek oktav
  assets/fx/rain.png   512x1024 (720p pikseliyle 2 kat): R,G ince/orta damla çizgisi ve sırası, B,A iri damla ve sırası
  assets/fx/snow.png   512²: R tane, G sırası

  python3 tools/build_noise.py
"""
import os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fx")


def octave(r, n, cells):
    g = r.random((cells, cells))
    x = (np.arange(n) + 0.5) / n * cells
    i = np.floor(x).astype(int) % cells
    f = x - np.floor(x)
    u = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    a = g[np.ix_(i, i)] * (1 - u) + g[np.ix_(i, j)] * u
    b = g[np.ix_(j, i)] * (1 - u) + g[np.ix_(j, j)] * u
    return a * (1 - u[:, None]) + b * u[:, None]


def fbm(r, n, cells, octs):
    v = np.zeros((n, n))
    for k in range(octs):
        v += 0.5 ** (k + 1) * octave(r, n, cells * 2 ** k)
    return v


def save(name, chans):
    im = np.clip(np.stack(chans, -1) * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(im).save(os.path.join(OUT, name))


def streaks(r, W, H, cw, ch, ln, wid, dens):
    """Hücre başına en çok bir çizgi: başı saydam, ucu parlak. Sıra: yoğunluk azaldıkça hangi çizgilerin kaybolacağı."""
    a = np.zeros((H, W)); s = np.ones((H, W))
    for cy in range(H // ch):
        for cx in range(W // cw):
            h = r.random()
            s[cy * ch:(cy + 1) * ch, cx * cw:(cx + 1) * cw] = h
            if h > dens:
                continue
            x0 = (cx + r.uniform(0.2, 0.8)) * cw; y0 = cy * ch + r.uniform(1, ch - ln - 1); L = ln * r.uniform(0.75, 1.0)
            ys = np.arange(int(y0), int(y0 + L) + 1); xs = np.arange(int(x0 - wid * 2) - 1, int(x0 + wid * 2) + 3)
            t = np.clip((ys - y0) / L, 0, 1)[:, None]
            q = np.clip(1 - np.abs(xs + 0.5 - x0)[None] / wid, 0, 1)
            a[np.ix_(ys % H, xs % W)] = np.maximum(a[np.ix_(ys % H, xs % W)], t * q * np.minimum(1, (1 - t) * 8))
    return a, s


def main():
    r = np.random.default_rng(41)
    save("tile.png", [fbm(r, 512, 16, 3) / 0.875, fbm(r, 512, 16, 4) / 0.9375, r.random((512, 512)), octave(r, 512, 8)])
    a, s = streaks(r, 512, 1024, 32, 128, 74, 2.3, 0.62)
    b, q = streaks(r, 512, 1024, 64, 256, 142, 3.0, 0.62)
    save("rain.png", [a, s, b, q])
    n = 512; c = 64; v = np.zeros((n, n)); k = np.ones((n, n))
    y, x = np.mgrid[0:c, 0:c] + 0.5
    for i in range(n // c):
        for j in range(n // c):
            h = r.random(); k[i * c:i * c + c, j * c:j * c + c] = h
            if h < 0.6:
                rad = r.uniform(3.2, 4.6); cx, cy = r.uniform(12, c - 12, 2)
                v[i * c:i * c + c, j * c:j * c + c] = np.clip(1.25 - np.hypot(x - cx, y - cy) / rad, 0, 1)
    save("snow.png", [v, k, np.zeros((n, n))])


main()
