"""Toz bulutu dokuları: saçaklı kenar, topaklı iç, savrulan kum taneleri. python tools/make_dust.py -> assets/fx/dust0..2.png"""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

N, OUT = 160, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fx")


def fbm(rng, base=3, oct=6, gain=0.55):
    a, s, t = np.zeros((N, N)), 1.0, 0.0
    for o in range(oct):
        k = base * 2 ** o + 3
        g = zoom(rng.random((k, k)), N / (k - 2.0), order=3)[:N, :N]
        a += g * s; t += s; s *= gain
    a /= t
    return (a - a.min()) / (a.max() - a.min())


for i in range(3):
    rng = np.random.default_rng(40 + i)
    y, x = np.mgrid[0:N, 0:N] / (N - 1.0) * 2 - 1
    wx, wy = fbm(rng, 2, 4) - 0.5, fbm(rng, 2, 4) - 0.5
    r = np.hypot(x + wx * 0.55, (y + wy * 0.55) * (1.1 + 0.1 * i))
    n = fbm(rng, 4, 6, 0.6)
    d = np.clip((1.0 - r / 0.86) * 1.25 + (n - 0.55) * 1.5, 0, 1)
    d *= np.clip((1.0 - np.maximum(abs(x), abs(y))) / 0.14, 0, 1)
    a = d ** 1.25 * (0.55 + 0.45 * fbm(rng, 7, 5, 0.65))
    # üstten ışık alan topaklar: yoğunluğun yukarı eğimi aydınlık, altı gölgeli
    h = gaussian_filter(d, 2.2)
    lit = np.clip(0.80 + (np.roll(h, -5, 0) - np.roll(h, 5, 0)) * 1.6 + (n - 0.5) * 0.25, 0.45, 1.0)
    # kum taneleri: kenara doğru savrulan ince noktalar
    g = (rng.random((N, N)) > 0.985) * np.clip(1.25 - r, 0, 1) * np.clip((1.0 - np.maximum(abs(x), abs(y))) / 0.1, 0, 1)
    g = np.clip(gaussian_filter(g.astype(float), 0.55) * 1.7, 0, 0.75)
    a = np.clip(a * 0.92 + g * (1 - a), 0, 1)
    L = (lit * 255).astype(np.uint8)
    Image.fromarray(np.dstack([L, L, L, (a * 255).astype(np.uint8)]), "RGBA").save(os.path.join(OUT, "dust%d.png" % i), optimize=True)
