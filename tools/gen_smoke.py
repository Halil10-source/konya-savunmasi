"""Baca/ateş dumanı öbekleri: 16 ayrı kabarık duman, üstten sol ışıkla gölgelenmiş (assets/fx/smoke.png, 4x4, 160 px).
RGB = ışık alan/gölgede kalan gri, A = örtme. Oyunda rengi parçacık rengi verir."""
import os
import numpy as np
from numba import njit, prange
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom, map_coordinates
N = 160; D = 96
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/fx/smoke.png")


def noise(rs, n, f):
    g = rs.rand(f + 3, f + 3, f + 3).astype(np.float32)
    c = np.linspace(1, f + 1, n)
    return map_coordinates(g, np.stack(np.meshgrid(c, c, c, indexing="ij")), order=2, prefilter=False)


@njit(parallel=True, fastmath=True, cache=False)
def march(d, lx, ly, lz):
    n = d.shape[0]
    L = np.zeros((n, n), np.float32); A = np.zeros((n, n), np.float32)
    for y in prange(n):
        for x in range(n):
            T = 1.0; c = 0.0
            for z in range(n):
                q = d[z, y, x]
                if q <= 0.004:
                    continue
                s = 0.0; px = float(x); py = float(y); pz = float(z)
                for _ in range(16):
                    px += lx * 2.4; py += ly * 2.4; pz += lz * 2.4
                    i, j, k = int(pz), int(py), int(px)
                    if i < 0 or j < 0 or k < 0 or i >= n or j >= n or k >= n:
                        break
                    s += d[i, j, k]
                a = 1.0 - np.exp(-q * 0.135)
                c += T * a * (0.34 + 0.66 * np.exp(-s * 0.13)); T *= 1.0 - a
                if T < 0.01:
                    break
            A[y, x] = 1.0 - T; L[y, x] = c / max(1e-3, 1.0 - T)
    return L, A


def puff(seed):
    rs = np.random.RandomState(seed)
    c = np.linspace(-1, 1, D, dtype=np.float32); Z, Y, X = np.meshgrid(c, c, c, indexing="ij")
    w = [(noise(rs, D, 3) - 0.5) * 0.55 + (noise(rs, D, 7) - 0.5) * 0.24 for _ in range(3)]
    X2, Y2, Z2 = X + w[0], Y + w[1], Z + w[2]
    r = np.full_like(X, 9.0)
    for _ in range(9):      # karnabahar gibi kabaran küçük küreler
        p = np.clip(rs.normal(0, 0.20, 3), -0.36, 0.36); q = rs.uniform(0.20, 0.34)
        r = np.minimum(r, (np.sqrt((X2 - p[0]) ** 2 + (Y2 - p[1]) ** 2 + (Z2 - p[2]) ** 2) - q))
    f = (noise(rs, D, 7) - 0.5) * 0.46 + (noise(rs, D, 14) - 0.5) * 0.36 + (noise(rs, D, 29) - 0.5) * 0.24 + (noise(rs, D, 52) - 0.5) * 0.12
    e = -(r + f)
    d = np.clip(e / 0.34 + 0.12, 0, 1) ** 1.7 * (0.25 + 1.3 * noise(rs, D, 6))
    d *= np.clip((0.97 - np.sqrt(X * X + Y * Y + Z * Z)) / 0.22, 0, 1)
    l = np.array([-0.55, -0.72, -0.42]); l /= np.linalg.norm(l)
    L, A = march(d.astype(np.float32), *[float(v) for v in l])
    L = zoom(L, N / D, order=3); A = np.clip(zoom(A, N / D, order=3), 0, 1)
    return np.clip(L, 0, 1), gaussian_filter(A, 0.7)


if __name__ == "__main__":
    o = np.zeros((N * 4, N * 4, 4), np.float32)
    for i in range(16):
        L, A = puff(40 + i); y, x = (i // 4) * N, (i % 4) * N
        o[y:y + N, x:x + N, :3] = L[..., None]; o[y:y + N, x:x + N, 3] = A
    m = o[..., 3] > 0.3; print("ışık", np.percentile(o[..., 0][m], [2, 50, 98]))
    lo, hi = np.percentile(o[..., 0][m], [2, 99]); o[..., :3] = np.clip((o[..., :3] - lo) / (hi - lo), 0, 1) * 0.62 + 0.38
    Image.fromarray((o * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT, optimize=True)
