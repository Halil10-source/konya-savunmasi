"""Tek seferlik rötuş (0.24): üs haritasında beyaza patlamış ateş varilleri, kamp ateşi ve tencere.
Varil içi: kurumlu sac + dipten vuran kızıllık + kor kömür; kamp ateşinin dibi kor; tencerede çorba."""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, grey_dilation
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/scenes/back/base.png")
SRC = sys.argv[1] if len(sys.argv) > 1 else P
DRUMS = [(2133, 442), (1912, 1180), (539, 452)]
CAMP = (1408, 464)
H = 44; Q = 6
rs = np.random.RandomState(11)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def coals(X, Y, cell, seed, heat):
    """Voronoi kömür öbekleri: kenar aralarından kor sızar, üstleri küllenmiş."""
    r = np.random.RandomState(seed); U, V = X / cell, Y / (cell * 0.60); i, j = np.floor(U).astype(int), np.floor(V).astype(int)
    jx, jy, tone = r.rand(97, 97), r.rand(97, 97), r.rand(97, 97); d1 = np.full(X.shape, 9.0); d2 = d1.copy(); t = np.zeros(X.shape); hx = np.zeros(X.shape); hy = np.zeros(X.shape)
    for a in range(-1, 2):
        for b in range(-1, 2):
            p, q = (i + a) % 97, (j + b) % 97; dx, dy = i + a + 0.15 + 0.7 * jx[p, q] - U, j + b + 0.15 + 0.7 * jy[p, q] - V; d = np.hypot(dx, dy); m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d)); t = np.where(m, tone[p, q], t); hx = np.where(m, dx, hx); hy = np.where(m, dy, hy); d1 = np.where(m, d, d1)
    e = d2 - d1; crack = np.exp(-(e / 0.17) ** 2); glow = np.exp(-(e / 0.5) ** 2)
    lit = np.clip(0.75 + 0.55 * (hx * 0.5 + hy), 0.35, 1.4)
    ash = np.stack([62 + 50 * t, 50 + 44 * t, 44 + 40 * t], 2) * lit[..., None]
    h = heat * (0.55 + 0.75 * np.roll(tone, 7)[i % 97, j % 97])
    c = ash * (1 - 0.6 * glow[..., None]) + glow[..., None] * h[..., None] * np.array([190, 52, 10]) + crack[..., None] * h[..., None] * np.array([170, 120, 42])
    return np.clip(c, 0, 255)


def dn(v):
    return v.reshape(2 * H, Q, 2 * H, Q, -1).mean((1, 3))


a = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32).copy()
g = (np.arange(2 * H * Q) + 0.5) / Q - H
X, Y = np.meshgrid(g, g)
for n, (cx, cy) in enumerate(DRUMS):
    r = a[cy - H:cy + H, cx - H:cx + H]; o = r.copy()
    rx, ry, oy = 22.9, 13.5, -2.0
    e = np.hypot(X / rx, (Y - oy) / ry); inn = ss(1.0, 0.93, e)          # ağzın içi
    bed = np.hypot(X / 21.4, (Y - (oy + 17.3)) / 12.6)                    # dipteki kömür yatağı
    up = np.clip((bed - 1) * 12.6, 0, 40)
    c = coals(X + 200, Y + 200, 3.4, 5 + n, 0.95 - 0.35 * ss(0.4, 1.0, bed)); 
    side = ss(-1.1, 0.9, X / rx)                                            # güneş soldan: sağ iç yüz biraz açık
    wall = np.array([25, 18, 14]) + side[..., None] * np.array([20, 13, 8]) + np.exp(-up / 4.2)[..., None] * np.array([186, 64, 14]) + np.exp(-up / 11.0)[..., None] * np.array([46, 14, 3])
    k = ss(1.03, 0.97, bed)[..., None]; col = dn(c * k + wall * (1 - k)); al = dn(inn)
    lum = o.mean(2, keepdims=True); tex = np.clip(lum / np.maximum(gaussian_filter(lum[..., 0], 2.2)[..., None], 1), 0.7, 1.3)
    vis = ss(120, 160, o[..., 0:1]) * (o[..., 0:1] > o[..., 1:2] * 1.02)    # önünden geçen lamba ve saç saçağı kalır
    if n == 0:
        gy, gx = np.mgrid[-H:H, -H:H] + 0.5
        vis = vis * ss(1.0, 1.12, np.hypot((gx + 28.2) / 13.2, (gy + 2.4) / 8.2))[..., None] * ss(-0.8, 0.8, gy - (-15.6 + 0.226 * (gx + 14)))[..., None]
    al = al * vis; r[:] = o * (1 - al) + col * tex * al
    rim = dn(ss(0.90, 0.95, e) * ss(1.09, 1.03, e)) * vis * (1 - al)       # ağız kenarı: paslı sac
    l2 = np.clip(o.mean(2, keepdims=True) / 235, 0, 1); r[:] = r * (1 - rim) + (np.array([112, 76, 50]) * (0.45 + 0.65 * l2)) * rim
cx, cy = CAMP
r = a[cy - H:cy + H, cx - H:cx + H]; o = r.copy(); gy, gx = np.mgrid[-H:H, -H:H] + 0.5
ring = ss(1.05, 0.9, np.hypot(gx / 34.0, (gy - 4.5) / 21.0))[..., None]
l = o.max(2, keepdims=True); r[:] = o * (1 - ring) + o * (np.where(l > 120, 120 + (l - 120) * 0.42, l) / np.maximum(l, 1)) * ring      # alevin yaktığı taş ve odunlar
em = np.maximum(ss(165, 215, o[..., 2]), gaussian_filter(grey_dilation(ss(175, 215, o[..., 2]), (3, 3)), 0.5) * ss(62, 100, o[..., 2]))[..., None] * ring * (gy[..., None] > -2)
q = np.hypot(gx / 24, (gy - 9) / 11)[..., None]; c = dn(coals(X + 300, Y + 300, 3.6, 21, 1.0 + 0 * X))
r[:] = r * (1 - em) + c * em
pe = np.hypot((gx - 0.8) / 14.6, (gy + 32.8) / 8.8); pm = ss(1.06, 0.98, pe)[..., None] * ss(120, 170, o[..., 2:3])
soup = np.stack([92 - 30 * ss(0.3, 1, pe), 58 - 22 * ss(0.3, 1, pe), 28 - 10 * ss(0.3, 1, pe)], 2) + np.exp(-(((gx + 4) / 5.0) ** 2 + ((gy + 35.5) / 1.6) ** 2))[..., None] * np.array([86, 74, 58])
sp = np.random.RandomState(4)
for _ in range(16):          # yüzen parçalar
    t, u = sp.rand() * 6.28, np.sqrt(sp.rand()) * 0.78; b = np.exp(-(((gx - 0.8 - np.cos(t) * u * 14) / 1.0) ** 2 + ((gy + 32.8 - np.sin(t) * u * 8) / 0.7) ** 2)); soup += b[..., None] * np.array(((44, 30, 6), (18, 34, 4), (50, 18, 4))[sp.randint(3)])
rimp = ss(0.86, 0.95, pe)[..., None]; soup = soup * (1 - rimp) + np.array([104, 92, 82]) * rimp
r[:] = r * (1 - pm) + soup * pm
Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(P, optimize=False, compress_level=9)
