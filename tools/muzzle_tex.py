"""Namlu alevi: sekiz ayrı atış anı (assets/fx/muzzle.png, 4x2 hücre, hücre 224x160; namlu ucu hücrede (52, 80), +x ileri).
Namlu ağzında beyaz sıcak çekirdek, alev gizleyicinin yarıklarından yana kaçan kısa diller, önde ikinci parlama (oksijenle buluşan gaz):
kenarları girdaplı, inceldikçe turuncudan kızıla döner. Toplamalı karışım için siyah üstüne, alfa = parlaklık.
kullanım: python3 tools/muzzle_tex.py [çıktı]"""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter

W, H, SS, X0 = 224, 160, 3, 52


def noise(rng, x, y, f, oct=4):
    o = np.zeros_like(x); s = 1.0; t = 0
    for _ in range(oct):
        g = rng.random((64, 64)); o += s * map_coordinates(g, [(y * f) % 64, (x * f) % 64], order=3, mode="grid-wrap"); t += s; s *= 0.55; f *= 2.05
    return o / t - 0.5


def jet(x, y, ang, ln, w0, w1, bend):
    """Köke yapışık, ucu sivrilen dil."""
    c, s = np.cos(ang), np.sin(ang); u = (x * c + y * s) / ln; v = -x * s + y * c - bend * ln * np.clip(u, 0, 1) ** 2
    w = (w0 + (w1 - w0) * np.clip(u, 0, 1) ** 0.7) * np.sqrt(np.clip(1 - u, 0, 1)) + 1e-3
    return np.exp(-(v / w) ** 2 * 2.2) * np.clip(u * 9, 0, 1) * np.clip(1 - u, 0, 1) ** 0.8 * (u > 0)


def shot(seed):
    r = np.random.default_rng(900 + seed)
    y, x = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32); x = x / SS - X0; y = y / SS - H / 2
    d = np.hypot(x, y); g = np.clip(d / 70, 0, 1)
    for f, a in ((0.035, 26), (0.11, 9)):                      # girdap: uzağa gittikçe artar
        nx, ny = noise(r, x, y, f), noise(r, x + 31, y + 17, f); x = x + nx * a * g; y = y + ny * a * g
    big = r.uniform(0.75, 1.15)
    T = 1.5 * np.exp(-(((x - 4) / 9) ** 2 + (y / 5.2) ** 2))                                          # ağızdaki çekirdek
    T += 1.05 * jet(x, y, r.uniform(-0.05, 0.05), 92 * big, 5, 15, r.uniform(-0.05, 0.05))              # ileri püsküren gaz
    cx = r.uniform(34, 48) * big; rr = np.hypot((x - cx) / (30 * big), y / (17 * big))                   # ikinci parlama
    T += r.uniform(0.45, 0.8) * np.exp(-rr ** 2 * 1.5) * (0.65 + 1.3 * np.clip(noise(r, x, y, 0.07) + 0.25, 0, 1))
    n = r.integers(3, 6)
    for k in range(n):                                                                                # alev gizleyicinin yarıkları
        a = (-1) ** k * r.uniform(0.45, 1.35)
        T += r.uniform(0.35, 0.95) * jet(x, y, a, r.uniform(20, 46) * big, 2.2, r.uniform(4, 7), r.uniform(-0.25, 0.25))
    T *= 0.72 + 0.9 * np.clip(noise(r, x, y, 0.16, 3) + 0.32, 0, 1)
    T = gaussian_filter(T, SS * 0.5)
    glow = gaussian_filter(np.clip(T, 0, 1), SS * 9) * 0.55
    T = T + glow * 0.55
    ramp = np.array([[0, 0, 0, 0], [.10, .34, .075, .012], [.28, .82, .27, .055], [.55, 1.0, .58, .20], [.85, 1.0, .84, .52], [1.25, 1.0, .97, .86]])
    c = np.stack([np.interp(T, ramp[:, 0], ramp[:, i]) for i in (1, 2, 3)], -1)
    ex = np.minimum.reduce([np.arange(W * SS)[None, :] + 0 * T, (W * SS - 1 - np.arange(W * SS))[None, :] + 0 * T, np.arange(H * SS)[:, None] + 0 * T, (H * SS - 1 - np.arange(H * SS))[:, None] + 0 * T]) / SS
    c *= np.clip(ex / 16, 0, 1)[..., None]
    c = c.reshape(H, SS, W, SS, 3).mean((1, 3))
    a = c.max(-1); rgb = c / np.maximum(a, 1e-4)[..., None]
    return (np.clip(np.dstack([rgb, a]), 0, 1) * 255 + 0.5).astype(np.uint8)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/fx/muzzle.png")
    A = np.zeros((H * 2, W * 4, 4), np.uint8)
    for i in range(8):
        A[(i // 4) * H:(i // 4 + 1) * H, (i % 4) * W:(i % 4 + 1) * W] = shot(i)
    Image.fromarray(A).save(out, optimize=True); print(out, A.shape)
