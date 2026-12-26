"""Yere vuran yağmur damlası: sekiz karelik minik taç sıçraması (assets/fx/splash.png, 8x1, kare 48x40; alfa = parlaklık).
kullanım: python3 tools/splash_tex.py"""
import os
import numpy as np
from PIL import Image
W, H, SS, N = 48, 40, 6, 8
r = np.random.default_rng(5)
y, x = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32); x = x / SS - W / 2; y = y / SS - (H - 9)
A = np.zeros((H, W * N, 4), np.uint8); A[..., :3] = 255
arms = [(a + r.uniform(-.15, .15), r.uniform(0.75, 1.2), r.uniform(0.8, 1.25)) for a in np.linspace(-1.15, 1.15, 7)]
for i in range(N):
    t = (i + 0.6) / N; a = np.zeros_like(x)
    rr = np.hypot(x, y / 0.574); R = 3 + 13 * t ** 0.7                    # halka
    a += 0.55 * (1 - t) * np.exp(-((rr - R) / (0.9 + 0.9 * t)) ** 2)
    a += 0.8 * max(0, 1 - t * 3) * np.exp(-(rr / 3.2) ** 2)
    for th, sp, sz in arms:                                              # sıçrayan damlacıklar: atış yolu
        for j, u in enumerate(np.linspace(max(0, t - 0.10), t, 5)):
            px = np.sin(th) * 17 * sp * u; py = -(30 * sp * np.cos(th * 0.6) * u - 34 * u * u)
            if py > 1: continue
            a = np.maximum(a, (0.35 + 0.65 * j / 4) * (1 - 0.6 * t) * np.exp(-(((x - px) ** 2 + (y - py) ** 2) / (0.75 * sz * (1 - 0.35 * t)) ** 2)))
    A[:, i * W:(i + 1) * W, 3] = (np.clip(a, 0, 1).reshape(H, SS, W, SS).mean((1, 3)) * 255 + .5).astype(np.uint8)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/fx/splash.png"); Image.fromarray(A).save(out, optimize=True); print(out)
