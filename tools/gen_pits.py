"""Merminin asfalt ve taşta açtığı izler: pul pul kopmuş açık renkli çanak, ortasında koyu delik, çevresinde ince çatlak ve toz.
Kullanım: python3 tools/gen_pits.py  -> assets/fx/pits.png (8 iz yan yana; 1 m = 200 piksel, zemin düzleminde yukarıdan)"""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, zoom
N, S, SS = 8, 72, 4
rng = np.random.default_rng(7)
M = S * SS
yy, xx = (np.mgrid[0:M, 0:M] + 0.5) / M * 2 - 1


def noise(sig, amp=1.0):
    a = gf(rng.standard_normal((M, M)), sig, mode='wrap')
    return a / a.std() * amp


out = np.zeros((S, S * N, 4))
for i in range(N):
    big = rng.uniform(0.75, 1.1)
    ang = rng.uniform(0, 6.283)
    x = xx * np.cos(ang) + yy * np.sin(ang); y = -xx * np.sin(ang) + yy * np.cos(ang)
    th = np.arctan2(y, x); r = np.hypot(x * 0.86, y) / big
    # kopan pulların köşeli kenarı: rastgele yarım düzlemlerin kesişimi
    k = rng.integers(6, 9); a0 = np.sort(rng.uniform(0, 6.283, k)); d0 = rng.uniform(0.27, 0.50, k)
    poly = np.max([(x * np.cos(a) + y * np.sin(a)) / big / d for a, d in zip(a0, d0)], axis=0)
    rim = np.maximum(poly, r / 0.52) + noise(M / 26, 0.05) + noise(M / 60, 0.03)
    inside = np.clip((1.0 - rim) / 0.10, 0, 1)
    core = np.clip(1 - r / 0.13, 0, 1) ** 0.6
    h = -np.clip(1 - rim, 0, 1) ** 0.55 * 0.12 - core * 0.20 + noise(M / 50, 0.006) + noise(M / 110, 0.004)
    # teras teras kopma basamakları
    h = np.where(inside > 0, np.round(h / 0.022) * 0.022 * 0.6 + h * 0.4, h)
    gy, gx = np.gradient(gf(h, 1.2), 2 / M)
    lam = np.clip(0.80 + (-gx * -0.62 + -gy * -0.62) * 0.55, 0.12, 1.5)
    fresh = 0.135 * (1 + noise(M / 40, 0.07) + noise(M / 120, 0.09))
    col = np.stack([fresh * 1.09, fresh, fresh * 0.86], -1) * lam[..., None]
    dark = np.clip(core * 1.5 - 0.12, 0, 1)[..., None]
    col = col * (1 - dark) + np.array([0.018, 0.016, 0.015]) * dark
    a = np.clip(inside, 0, 1)
    # ince çatlaklar
    cr = np.zeros((M, M))
    for q in range(rng.integers(2, 5)):
        t = rng.uniform(0, 6.283); ln = rng.uniform(0.55, 0.95) * big
        dd = np.abs(np.angle(np.exp(1j * (th - t - noise(M / 14, 0.10))))) * r
        cr = np.maximum(cr, np.clip(1 - dd / 0.016, 0, 1) * np.clip((ln - r) / 0.35, 0, 1))
    cr *= (1 - a) * 0.75
    # ezilen taşın açık tozu
    du = np.clip(1 - np.maximum(rim - 0.9, 0) / 0.85, 0, 1) ** 2.2 * np.clip(0.55 + noise(M / 22, 0.35), 0, 1) * (1 - a) * 0.34
    al = 1 - (1 - a) * (1 - cr) * (1 - du)
    c = col * a[..., None] + np.array([0.02, 0.018, 0.016]) * cr[..., None] + np.array([0.120, 0.11, 0.094]) * (du * (1 - cr))[..., None]
    pre = np.concatenate([c, al[..., None]], -1) * np.clip((1.0 - np.maximum(abs(xx), abs(yy))) / 0.06, 0, 1)[..., None]
    p = pre.reshape(S, SS, S, SS, 4).mean((1, 3))
    out[:, i * S:(i + 1) * S] = p
al = out[..., 3:4]
rgb = np.where(al > 1e-3, out[..., :3] / np.maximum(al, 1e-3), 0.2)
rgb = np.clip(rgb, 0, 1) ** (1 / 2.2)
import os
os.makedirs('assets/fx', exist_ok=True)
Image.fromarray((np.concatenate([rgb, al], -1) * 255 + 0.5).astype('uint8')).save('assets/fx/pits.png')
