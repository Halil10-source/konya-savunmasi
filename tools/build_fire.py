"""Gerçek ateş kareleri: yerde yanan benzin, yanan araç, varil ateşi, tutuşmuş beden, alev makinesi ve yakıt varilinin patlaması.

Benzetim (yangın mühendisliğindeki yaklaşımın küçüğü):
- Yakıt buharı ve hava ayrı taşınır; yanma yalnız ikisinin karıştığı ince yüzeyde olur. Alevin perde perde, içi boş ve
  yırtık görünmesi buradan gelir. Yanma ısı, hacim ve is üretir; is sıcakken parlar (alevin ışığı isin ışığıdır),
  havayla buluşunca yanar biter, soğuyan kısmı kara duman olur.
- Kademeli ızgara, MacCormack taşıma, yanları ve üstü açık hava (basınç: DST-II / DCT-IV), zemin sert.

Çizim oyunun açısıyla (35°) dik izdüşümdür. Kareler renk değil ışık ölçüsü saklar; rengi flame.gdshader film eğrisiyle verir:
  R = kök(alev ışıması / 8)   G = kök(ateşin dumana vurduğu ışık)   B = kök(göğün dumana vurduğu ışık)   A = örtme
Az ışık koyu kızıl, çok ışık sarı-beyaz olur; fotoğraftaki ateşin rengi de böyle oluşur.

  python tools/build_fire.py --kind pool|wreck|drum|body|jet|burst --out DIR [--scale 1.0] [--seed 1] [--prev]
"""
import argparse, json, math, os, time
import numpy as np
import numba as nb
from scipy import fft as sfft
from scipy.ndimage import gaussian_filter, zoom

ap = argparse.ArgumentParser()
ap.add_argument("--kind", default="pool")
ap.add_argument("--out", required=True)
ap.add_argument("--scale", type=float, default=1.0, help="ızgara inceliği çarpanı")
ap.add_argument("--px", type=int, default=0)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--threads", type=int, default=2)
ap.add_argument("--prev", action="store_true")
ap.add_argument("--set", default="", help="deneme: ad=değer,ad=değer")
args = ap.parse_args()
nb.set_num_threads(args.threads)
F = np.float32
FPS = 30.0
rs = np.random.RandomState(args.seed)

# L, W, H: kutu (m); dx: hücre; pre: ısınma karesi; ign: saklanan tutuşma karesi; loop: döngü; mix: dikiş; span/look: çizim penceresi
C = {
    "pool": dict(L=6.0, W=6.0, H=4.2, dx=0.034, pre=0, ign=16, loop=32, mix=8, span=5.4, look=1.05, px=224, sub=2,
                 flux=2.3, h=5.4, buoy=13.0, soot=1.0, sburn=6.5, cool=1.9, tau=0.028, vort=0.30, wind=0.35, ek=62.0, sig=3.0),
    "wreck": dict(L=6.2, W=5.2, H=7.4, dx=0.042, pre=66, ign=0, loop=40, mix=10, span=6.6, look=2.55, px=256, sub=2,
                  flux=2.5, h=5.0, buoy=12.0, soot=2.5, sburn=2.6, cool=2.5, tau=0.032, vort=0.27, wind=0.35, ek=46.0, sig=9.0),
    "drum": dict(L=2.0, W=2.0, H=3.0, dx=0.021, pre=50, ign=0, loop=40, mix=10, span=2.4, look=0.78, px=144, sub=2,
                 flux=3.0, h=5.0, buoy=11.0, soot=1.0, sburn=6.5, cool=2.0, tau=0.026, vort=0.26, wind=0.12, ek=170.0, sig=2.5),
    "body": dict(L=2.2, W=2.2, H=4.0, dx=0.025, pre=46, ign=0, loop=32, mix=8, span=3.2, look=1.45, px=144, sub=2,
                 flux=2.6, h=5.0, buoy=11.0, soot=1.0, sburn=6.0, cool=2.0, tau=0.026, vort=0.24, wind=0.15, ek=150.0, sig=2.5),
    "jet": dict(L=11.4, W=3.2, H=3.6, dx=0.040, pre=54, ign=0, loop=32, mix=8, span=10.6, look=1.20, px=432, py=184, sub=3, sp=15.0,
                flux=0.34, h=5.2, buoy=8.0, soot=2.0, sburn=6.0, cool=3.9, tau=0.030, vort=0.34, wind=0.0, ek=95.0, sig=6.0),
    "burst": dict(L=8.4, W=8.4, H=9.0, dx=0.050, pre=0, ign=84, loop=0, mix=0, span=7.6, look=2.9, px=288, sub=2,
                  flux=0.0, h=5.0, buoy=11.0, soot=2.8, sburn=2.2, cool=1.9, tau=0.050, vort=0.45, wind=0.25, ek=34.0, sig=8.5),
}[args.kind]
for q in filter(None, args.set.split(",")):
    a, b = q.split("="); C[a] = type(C[a])(float(b))
DX = C["dx"] / args.scale
NX, NY, NZ = (int(round(C[k] / DX)) for k in "LWH")
PX = args.px or C["px"]
PY = PX * C.get("py", C["px"]) // C["px"]      # huzme enine uzundur, ötekiler kare


@nb.njit(fastmath=True, inline="always")
def tri(f, x, y, z):
    nx, ny, nz = f.shape
    x = min(max(x, 0.0), nx - 1.001); y = min(max(y, 0.0), ny - 1.001); z = min(max(z, 0.0), nz - 1.001)
    i, j, k = int(x), int(y), int(z)
    a, b, c = x - i, y - j, z - k
    return ((f[i, j, k] * (1 - a) + f[i + 1, j, k] * a) * (1 - b) + (f[i, j + 1, k] * (1 - a) + f[i + 1, j + 1, k] * a) * b) * (1 - c) + \
           ((f[i, j, k + 1] * (1 - a) + f[i + 1, j, k + 1] * a) * (1 - b) + (f[i, j + 1, k + 1] * (1 - a) + f[i + 1, j + 1, k + 1] * a) * b) * c


@nb.njit(parallel=True, fastmath=True)
def advect(f, u, v, w, dt, ox, oy, oz, sgn):
    out = np.empty_like(f); nx, ny, nz = f.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z = i + ox, j + oy, k + oz
                a = tri(u, x, y - 0.5, z - 0.5); b = tri(v, x - 0.5, y, z - 0.5); c = tri(w, x - 0.5, y - 0.5, z)
                h = 0.5 * dt * sgn
                x2, y2, z2 = x - h * a, y - h * b, z - h * c
                a = tri(u, x2, y2 - 0.5, z2 - 0.5); b = tri(v, x2 - 0.5, y2, z2 - 0.5); c = tri(w, x2 - 0.5, y2 - 0.5, z2)
                h = dt * sgn
                out[i, j, k] = tri(f, x - h * a - ox, y - h * b - oy, z - h * c - oz)
    return out


@nb.njit(parallel=True, fastmath=True)
def fixup(f, f1, f2, u, v, w, dt, ox, oy, oz):
    out = np.empty_like(f); nx, ny, nz = f.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z = i + ox, j + oy, k + oz
                a = tri(u, x, y - 0.5, z - 0.5); b = tri(v, x - 0.5, y, z - 0.5); c = tri(w, x - 0.5, y - 0.5, z)
                px = min(max(x - dt * a - ox, 0.0), nx - 1.001); py = min(max(y - dt * b - oy, 0.0), ny - 1.001); pz = min(max(z - dt * c - oz, 0.0), nz - 1.001)
                I, J, K = int(px), int(py), int(pz)
                lo = 1e30; hi = -1e30
                for di in range(2):
                    for dj in range(2):
                        for dk in range(2):
                            q = f[I + di, J + dj, K + dk]
                            lo = min(lo, q); hi = max(hi, q)
                r = f1[i, j, k] + 0.5 * (f[i, j, k] - f2[i, j, k])
                out[i, j, k] = min(max(r, lo), hi)
    return out


def adv(f, u, v, w, dt, ox, oy, oz):
    f1 = advect(f, u, v, w, dt, ox, oy, oz, 1.0)
    return fixup(f, f1, advect(f1, u, v, w, dt, ox, oy, oz, -1.0), u, v, w, dt, ox, oy, oz)


@nb.njit(parallel=True, fastmath=True)
def confine(u, v, w, eps, dt):
    """Girdap güçlendirme; kuvvet 1-2-1 süzülür, ızgara tarağı oluşmaz."""
    nx, ny, nz = u.shape[0] - 1, u.shape[1], u.shape[2]
    O = np.zeros((nx, ny, nz, 4), np.float32)
    for i in nb.prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = 0.25 * (w[i, j + 1, k] + w[i, j + 1, k + 1] - w[i, j - 1, k] - w[i, j - 1, k + 1]) - 0.25 * (v[i, j, k + 1] + v[i, j + 1, k + 1] - v[i, j, k - 1] - v[i, j + 1, k - 1])
                b = 0.25 * (u[i, j, k + 1] + u[i + 1, j, k + 1] - u[i, j, k - 1] - u[i + 1, j, k - 1]) - 0.25 * (w[i + 1, j, k] + w[i + 1, j, k + 1] - w[i - 1, j, k] - w[i - 1, j, k + 1])
                c = 0.25 * (v[i + 1, j, k] + v[i + 1, j + 1, k] - v[i - 1, j, k] - v[i - 1, j + 1, k]) - 0.25 * (u[i, j + 1, k] + u[i + 1, j + 1, k] - u[i, j - 1, k] - u[i + 1, j - 1, k])
                O[i, j, k, 0] = a; O[i, j, k, 1] = b; O[i, j, k, 2] = c; O[i, j, k, 3] = math.sqrt(a * a + b * b + c * c)
    Q = np.zeros((nx, ny, nz, 3), np.float32)
    for i in nb.prange(2, nx - 2):
        for j in range(2, ny - 2):
            for k in range(2, nz - 2):
                gx = O[i + 1, j, k, 3] - O[i - 1, j, k, 3]; gy = O[i, j + 1, k, 3] - O[i, j - 1, k, 3]; gz = O[i, j, k + 1, 3] - O[i, j, k - 1, 3]
                l = eps / (math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-3)
                a, b, c = O[i, j, k, 0], O[i, j, k, 1], O[i, j, k, 2]
                Q[i, j, k, 0] = l * (gy * c - gz * b); Q[i, j, k, 1] = l * (gz * a - gx * c); Q[i, j, k, 2] = l * (gx * b - gy * a)
    for i in nb.prange(2, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                s = 0.0
                for d in (-1, 0, 1):
                    s += (2 - abs(d)) * (Q[i, j + d, k, 0] + Q[i - 1, j + d, k, 0] + Q[i, j, k + d, 0] + Q[i - 1, j, k + d, 0])
                u[i, j, k] += dt * s / 16.0
    for i in nb.prange(1, nx - 1):
        for j in range(2, ny - 1):
            for k in range(1, nz - 1):
                s = 0.0
                for d in (-1, 0, 1):
                    s += (2 - abs(d)) * (Q[i + d, j, k, 1] + Q[i + d, j - 1, k, 1] + Q[i, j, k + d, 1] + Q[i, j - 1, k + d, 1])
                v[i, j, k] += dt * s / 16.0
    for i in nb.prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(2, nz - 1):
                s = 0.0
                for d in (-1, 0, 1):
                    s += (2 - abs(d)) * (Q[i + d, j, k, 2] + Q[i + d, j, k - 1, 2] + Q[i, j + d, k, 2] + Q[i, j + d, k - 1, 2])
                w[i, j, k] += dt * s / 16.0


_lx = 2 * np.cos(np.pi * (np.arange(NX) + 1) / NX) - 2
_ly = 2 * np.cos(np.pi * (np.arange(NY) + 1) / NY) - 2
_lz = 2 * np.cos(np.pi * (np.arange(NZ) + 0.5) / NZ) - 2
LAM = (_lx[:, None, None] + _ly[None, :, None] + _lz[None, None, :]).astype(F)
SOLID = None


def project(u, v, w, src):
    """∇·u = src; yanlar ve üst açık hava (p = 0), zemin sert."""
    w[:, :, 0] = 0
    if SOLID is not None:
        u[1:-1][SOLID[1:] | SOLID[:-1]] = 0; v[:, 1:-1][SOLID[:, 1:] | SOLID[:, :-1]] = 0; w[:, :, 1:-1][SOLID[:, :, 1:] | SOLID[:, :, :-1]] = 0
    d = np.diff(u, axis=0) + np.diff(v, axis=1) + np.diff(w, axis=2)
    if src is not None:
        d -= src
    kw = dict(workers=args.threads, overwrite_x=True)
    P = sfft.dct(sfft.dstn(d, type=2, axes=(0, 1), **kw), type=4, axis=2, **kw)
    P /= LAM
    p = sfft.idstn(sfft.idct(P, type=4, axis=2, **kw), type=2, axes=(0, 1), **kw).astype(F)
    u[1:-1] -= np.diff(p, axis=0); v[:, 1:-1] -= np.diff(p, axis=1); w[:, :, 1:-1] -= np.diff(p, axis=2)
    u[0] -= 2 * p[0]; u[-1] += 2 * p[-1]; v[:, 0] -= 2 * p[:, 0]; v[:, -1] += 2 * p[:, -1]; w[:, :, -1] += 2 * p[:, :, -1]


def noise3(shape, freq, seed, octv=3):
    r = np.random.RandomState(seed); s = np.zeros(shape, F); a = 1.0; t = 0
    for o in range(octv):
        n = [max(3, int(q * DX * freq * 2 ** o) + 3) for q in shape]
        s += a * zoom(r.rand(*n).astype(F), [(q + 0.5) / m for q, m in zip(shape, n)], order=2)[:shape[0], :shape[1], :shape[2]]
        t += a; a *= 0.55
    return s / t


X, Y, Z = np.meshgrid((np.arange(NX) + 0.5) * DX - NX * DX / 2, (np.arange(NY) + 0.5) * DX - NY * DX / 2, (np.arange(NZ) + 0.5) * DX, indexing="ij")
X, Y, Z = X.astype(F), Y.astype(F), Z.astype(F)
u = np.zeros((NX + 1, NY, NZ), F); v = np.zeros((NX, NY + 1, NZ), F); w = np.zeros((NX, NY, NZ + 1), F)
FU = np.zeros((NX, NY, NZ), F); PR = np.zeros_like(FU); T = np.zeros_like(FU); S = np.zeros_like(FU)      # yakıt, yanmış gaz, ısı, is
EDGE = np.ones_like(FU)
for q in range(4):
    g = [0.0, 0.3, 0.6, 0.85][q]
    EDGE[q] = np.minimum(EDGE[q], g); EDGE[-1 - q] = np.minimum(EDGE[-1 - q], g); EDGE[:, q] = np.minimum(EDGE[:, q], g); EDGE[:, -1 - q] = np.minimum(EDGE[:, -1 - q], g)
    EDGE[:, :, -1 - q] = np.minimum(EDGE[:, :, -1 - q], g)


def push(ax, ay, az):
    u[1:-1] += 0.5 * (ax[1:] + ax[:-1]); v[:, 1:-1] += 0.5 * (ay[:, 1:] + ay[:, :-1]); w[:, :, 1:-1] += 0.5 * (az[:, :, 1:] + az[:, :, :-1])


def curl(freq, seed, octv=2):
    a = [noise3(FU.shape, freq, seed + q, octv) - 0.5 for q in range(3)]
    c = [np.gradient(a[2], axis=1) - np.gradient(a[1], axis=2), np.gradient(a[0], axis=2) - np.gradient(a[2], axis=0), np.gradient(a[1], axis=0) - np.gradient(a[0], axis=1)]
    m = math.sqrt(float(sum((q ** 2).mean() for q in c))) + 1e-9
    return [(q / m).astype(F) for q in c]


_g = {}


def gust(t, dt, amp, freq, mask):
    k = int(t * FPS) // 4
    if _g.get("k") != k:
        _g["k"] = k; _g["c"] = curl(freq, 500 + 7 * k)
    push(*[q * (amp * dt / DX) * mask for q in _g["c"]])


# ------------------------------------------------------------------ yakıtın çıktığı yer
SRC = np.zeros_like(FU)
if args.kind == "pool":      # şişenin kırıldığı yerden savrulan benzin: ortada göl, çevresinde sıçrantılar ve kollar
    n2 = zoom(np.random.RandomState(args.seed + 3).rand(9, 9), (NX + 0.5) / 9, order=3)[:NX, :NX].astype(F)
    n3 = zoom(np.random.RandomState(args.seed + 4).rand(26, 26), (NX + 0.5) / 26, order=3)[:NX, :NX].astype(F)
    x, y = X[:, :, 0], Y[:, :, 0]; r = np.sqrt(x ** 2 + y ** 2); a = np.arctan2(y, x)
    lim = 1.12 + 0.75 * (n2 - 0.5) + 0.30 * np.cos(a * 3 + 1.0 + args.seed) + 0.22 * np.cos(a * 7 + 0.4)
    m = np.clip((lim - r) / 0.22, 0, 1) * np.clip((n3 - 0.24) / 0.22, 0, 1)
    for q in range(13):
        a_ = rs.uniform(0, 2 * math.pi); d_ = rs.uniform(1.25, 2.05); s_ = rs.uniform(0.07, 0.2)
        ex, ey = x - d_ * math.cos(a_), y - d_ * math.sin(a_)
        al, ac = ex * math.cos(a_) + ey * math.sin(a_), -ex * math.sin(a_) + ey * math.cos(a_)
        m = np.maximum(m, np.clip(1.6 - np.sqrt((al / 1.9) ** 2 + ac ** 2) / s_, 0, 1) * rs.uniform(0.6, 1.0))
    SRC2 = m
    SRC[:] = m[:, :, None] * np.clip(1.4 - Z / 0.06, 0, 1)
elif args.kind == "wreck":   # aracın içi ve kaputu: gövde boyunca düzensiz ocaklar
    n = noise3(FU.shape, 1.3, args.seed + 3, 2)
    e = np.sqrt((X / 1.45) ** 2 + (Y / 0.62) ** 2)
    SRC[:] = np.clip((1.05 + 0.9 * (n - 0.5) - e) / 0.2, 0, 1) * (np.abs(Z - 0.62) < 0.09)
elif args.kind == "drum":
    SRC[:] = np.clip((0.235 - np.sqrt(X ** 2 + Y ** 2)) / 0.05, 0, 1) * (Z < 0.075)
elif args.kind == "body":    # ayakta duran beden: üst gövde, omuz ve kafa yanar
    def cap(x0, z0, x1, z1, r_):
        q = np.clip(((X - x0) * (x1 - x0) + (Z - z0) * (z1 - z0)) / ((x1 - x0) ** 2 + (z1 - z0) ** 2), 0, 1)
        return np.sqrt((X - x0 - q * (x1 - x0)) ** 2 + Y ** 2 + (Z - z0 - q * (z1 - z0)) ** 2) - r_
    d = np.minimum.reduce([cap(0, 0.95, 0, 1.4, 0.17), cap(0, 1.58, 0, 1.66, 0.11), cap(-0.22, 1.38, -0.36, 1.05, 0.06), cap(0.22, 1.38, 0.40, 1.08, 0.06), cap(-0.09, 0.6, -0.08, 0.9, 0.08)])
    SOLID = d < -0.02
    n = noise3(FU.shape, 3.4, args.seed + 3, 2)
    # alev yer yer tutunur: omuzlar, sırt, bir kol ve bel; arada çıplak kalan beden görünür
    SRC[:] = np.clip(1 - np.abs(d - 0.015) / 0.035, 0, 1) * np.clip((n - 0.50) / 0.14, 0, 1) * (0.45 + 0.75 * np.clip((Z - 0.7) / 0.7, 0, 1))
GX = noise3(FU.shape, 1.1, args.seed + 60, 2)


# ------------------------------------------------------------------ alev makinesi: sıvı yakıt huzmesi
# Yakıt gaz değil, 15 m/s ile uçan damlalardır: ince huzme uçta dağılır, yol boyunca buharlaşıp yanar, havayı da sürükler;
# yere çarpınca yayılır ve orada yanmayı sürdürür. Her damla: x y z | hız | yaş, yarıçap, kütle.
DROPS = np.zeros((0, 9), np.float64)
rj = np.random.RandomState(args.seed + 11)


def spray(t, dt):
    global DROPS
    n = int(9000 * dt)
    sp = C["sp"] + 1.1 * math.sin(t * 19.0) * math.sin(t * 7.3)      # basınç atımı
    ay = 0.020 * math.sin(t * 5.1) + 0.012 * math.sin(t * 13.7); az = 0.035 + 0.014 * math.sin(t * 9.3 + 1.0)
    d = np.zeros((n, 9)); a = rj.uniform(0, 2 * math.pi, n); c = np.abs(rj.normal(0, 0.030, n)); v_ = sp * rj.uniform(0.86, 1.05, n)
    d[:, 0] = 0.35 + v_ * dt * rj.rand(n); d[:, 1] = rj.normal(0, 0.012, n); d[:, 2] = 1.05 + rj.normal(0, 0.012, n)
    d[:, 3] = v_; d[:, 4] = v_ * (ay + c * np.cos(a)); d[:, 5] = v_ * (az + c * np.sin(a)); d[:, 7] = rj.uniform(0.7, 1.3, n); d[:, 8] = 1.0
    DROPS = np.concatenate([DROPS, d])
    q = DROPS; q[:, 6] += dt
    drag = np.exp(-dt * 1.1 * q[:, 7])[:, None]; q[:, 3:6] *= drag; q[:, 5] -= 9.81 * dt; q[:, 0:3] += q[:, 3:6] * dt
    g = q[:, 2] < 0.04
    if g.any():
        k = int(g.sum()); q[g, 2] = 0.045; q[g, 3] = q[g, 3] * rj.uniform(0.15, 0.6, k); q[g, 4] = q[g, 4] * 0.5 + rj.normal(0, 1.1, k); q[g, 5] = np.abs(q[g, 5]) * rj.uniform(0, 0.25, k)
        q[g, 8] *= 0.80
    q[:, 8] *= math.exp(-dt * 1.9)
    DROPS = q[(q[:, 8] > 0.12) & (q[:, 6] < 1.3) & (q[:, 0] < C["L"] - 0.25) & (np.abs(q[:, 1]) < C["W"] / 2 - 0.2)]
    splat(FU, T, u, v, w, DROPS, DX, C["W"] * 0.5, dt, C["flux"])


@nb.njit(fastmath=True)
def splat(FU, T, u, v, w, P, dx, w2, dt, flux):
    nx, ny, nz = FU.shape
    for q in range(P.shape[0]):
        x, y, z = P[q, 0] / dx, (P[q, 1] + w2) / dx, P[q, 2] / dx
        i0, j0, k0 = int(x), int(y), int(z)
        for i in range(i0 - 1, i0 + 2):
            for j in range(j0 - 1, j0 + 2):
                for k in range(max(k0 - 1, 0), k0 + 2):
                    if i < 1 or j < 1 or i > nx - 2 or j > ny - 2 or k > nz - 2:
                        continue
                    r2 = (i + 0.5 - x) ** 2 + (j + 0.5 - y) ** 2 + (k + 0.5 - z) ** 2
                    g = math.exp(-r2 * 1.1) * P[q, 8]
                    FU[i, j, k] = min(1.5, FU[i, j, k] + g * dt * 7.0 * flux)
                    if P[q, 6] < 0.10:
                        T[i, j, k] = max(T[i, j, k], 0.42 * min(1.0, g * 2.0))
                    c = min(0.5, g * dt * 16.0)
                    u[i, j, k] += (P[q, 3] / dx - u[i, j, k]) * c
                    v[i, j, k] += (P[q, 4] / dx - v[i, j, k]) * c
                    w[i, j, k] += (P[q, 5] / dx - w[i, j, k]) * c


def ignite():
    """Tutuşma: buhar bulutunun bir anda alması (şişe) ya da varilin yırtılıp içindekini havaya savurması."""
    global FU, T, S
    if args.kind == "pool":
        n = noise3(FU.shape, 1.7, args.seed + 70); r = np.sqrt(X ** 2 + Y ** 2)
        q = np.clip((0.95 + 1.5 * (n - 0.5) - r) / 0.25, 0, 1) * np.clip((0.34 + 0.5 * (n - 0.5) - Z) / 0.12, 0, 1)
        FU += q * 0.85; T += q * 0.35
        sp = 5.2 / DX
        push(q * X / (r + 0.1) * sp, q * Y / (r + 0.1) * sp, q * 1.4 / DX)
        c = curl(1.6, args.seed + 80); push(*[k * q * 1.6 / DX for k in c])
    elif args.kind == "burst":
        # benzin iri bir top değil, damla damla savrulan bir buluttur: her boyda topak ve kendi hızı vardır
        n1 = noise3(FU.shape, 1.6, args.seed + 70, 2); n2 = noise3(FU.shape, 5.0, args.seed + 74, 3); n3 = noise3(FU.shape, 2.8, args.seed + 78, 2)
        r = np.sqrt(X ** 2 + Y ** 2 + (Z - 0.5) ** 2) + 1e-4
        q = np.clip((0.74 + 1.0 * (n1 - 0.5) + 0.9 * (n2 - 0.5) - r) / 0.10, 0, 1) * np.clip(0.35 + 2.6 * (n2 - 0.34), 0.1, 1.4)
        FU += q * 1.5; T += np.clip(1.15 - r / 0.62, 0, 1) * (0.5 + 1.4 * n2)
        sp = q * (5.0 + 34.0 * (n3 - 0.42)) / DX
        push(sp * X / r, sp * Y / r, np.abs(sp) * np.abs(Z - 0.15) / r * 0.8)
        for k in range(26):      # yırtıktan her yana fışkıran kollar
            a = 2 * math.pi * k / 26 + rs.uniform(-0.3, 0.3); el = rs.choice([rs.uniform(0.02, 0.3), rs.uniform(0.3, 1.3)]); L_ = rs.uniform(0.5, 1.35); w_ = rs.uniform(0.07, 0.17)
            d = (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))
            t_ = np.clip(X * d[0] + Y * d[1] + (Z - 0.35) * d[2], 0, L_)
            g = np.sqrt((X - t_ * d[0]) ** 2 + (Y - t_ * d[1]) ** 2 + (Z - 0.35 - t_ * d[2]) ** 2)
            arm = np.clip(1.2 - g / (w_ * (1.25 - t_ / L_) + 0.03), 0, 1) * np.clip((n2 - 0.28) / 0.25, 0, 1)
            FU[:] = np.maximum(FU, arm * 1.3); T[:] = np.maximum(T, arm * 0.4); sp_ = rs.uniform(9, 26) / DX
            push(arm * d[0] * sp_, arm * d[1] * sp_, arm * d[2] * sp_)
        for fr, am in ((1.4, 4.0), (3.0, 5.0), (6.0, 4.5)):
            c = curl(fr, args.seed + 80 + int(fr * 10)); m = np.clip(1.5 - r / 1.1, 0, 1)
            push(*[k * m * am / DX for k in c])


def step(t, dt):
    global u, v, w, FU, PR, T, S
    if args.kind == "jet":
        spray(t, dt)
        far = np.clip((X + NX * DX / 2 - 7.0) / 3.0, 0, 1)      # huzmenin hızı yere varınca tükenir
        push(-far * 3.0 * dt * 0.5 * (u[1:] + u[:-1]), 0 * Z, 0 * Z)
        gust(t, dt, 16.0, 1.6, np.clip((X + NX * DX / 2 - 1.2) / 4.0, 0, 1) * np.clip((T + S) * 2.5, 0, 1))
    elif args.kind != "burst":
        # ocaklar ayrı ayrı harlanıp söner
        pul = 0.55 + 0.75 * np.sin(t * 7.0 + GX * 16.0 + X * 2.0) * np.sin(t * 4.3 + GX * 9.0 + Y * 2.4)
        grow = 1.0 if C["pre"] else min(1.0, 0.25 + t * 2.4)
        lim = 1.0 if C["pre"] else np.clip((t * 9.0 + 0.5 - np.sqrt(X ** 2 + Y ** 2)) / 0.3, 0, 1)
        q = SRC * np.clip(pul, 0.12, 1.4) * grow * lim
        FU += q * dt * C["flux"] * 2.2; np.minimum(FU, 1.2, out=FU); np.maximum(T, SRC * lim * 0.32, out=T)
        gust(t, dt, 9.0 if args.kind in ("pool", "wreck") else 6.5, 1.3 if args.kind in ("pool", "wreck") else 2.4, np.clip((T + S) * 2.5, 0, 1))
    else:
        gust(t, dt, 26.0 * math.exp(-t * 1.1), 2.0, np.clip((T + S) * 2.0, 0, 1))
    # yanma: yakıt ile havanın buluştuğu yerde
    ox = np.clip(1.0 - FU - PR, 0, 1)
    rate = np.minimum(FU, ox / 3.2) * min(1.0, dt / C["tau"]) * np.clip((T - 0.06) * 8, 0, 1)
    FU -= rate; PR += rate * 3.6; T += rate * C["h"]; S += rate * C["soot"] * np.clip(FU * 3.0 + 0.45, 0, 1.3)
    src = gaussian_filter(rate, 0.7) * (1.5 if args.kind == "burst" else 0.9) / dt
    # is, sıcakken havayla buluşunca yanar biter; ısı ışıyarak azalır
    S -= S * np.clip(dt * C["sburn"] * ox * np.clip(T * 1.6, 0, 1.6), 0, 0.9)
    T -= dt * C["cool"] * (0.35 * T + 0.75 * T * T); np.clip(T, 0, 2.6, out=T)
    PR *= math.exp(-0.9 * dt); S *= math.exp(-(0.32 if args.kind in ("wreck", "burst") else 1.1) * dt)
    b = (C["buoy"] * T - 0.5 * S) * dt / DX
    w[:, :, 1:-1] += 0.5 * (b[:, :, 1:] + b[:, :, :-1])
    if C["wind"]:
        push(np.clip(Z / 3.0, 0, 1) * (C["wind"] * dt * 1.6 / DX), 0 * Z, 0 * Z)
    confine(u, v, w, C["vort"], dt * 9.0)
    for q in (u, v, w):
        for ax in (0, 1, 2):
            a_ = np.moveaxis(q, ax, 0); a_[1:-1] += (0.07 if ax < 2 else 0.03) * (a_[2:] - 2 * a_[1:-1] + a_[:-2])
        q *= math.exp(-0.25 * dt)
    project(u, v, w, src)
    U, V, W = u.copy(), v.copy(), w.copy()
    u = adv(U, U, V, W, dt, 0.0, 0.5, 0.5); v = adv(V, U, V, W, dt, 0.5, 0.0, 0.5); w = adv(W, U, V, W, dt, 0.5, 0.5, 0.0)
    FU, PR, T, S = [adv(q, U, V, W, dt, 0.5, 0.5, 0.5) * EDGE for q in (FU, PR, T, S)]


# ------------------------------------------------------------------ çizim
EL = math.radians(35.0)
CE, SE = math.cos(EL), math.sin(EL)


@nb.njit(parallel=True, fastmath=True)
def march(E, ext, gl, am, solid, dx, px, py, span, look, ce, se, sig):
    nx, ny, nz = E.shape; L, W = nx * dx, ny * dx
    out = np.zeros((py, px, 4), np.float32); ds = dx * 0.75; far = 0.75 * (W + nz * dx); n = int(2 * far / ds)
    for j in nb.prange(py):
        for i in range(px):
            sx = ((i + 0.5) / px - 0.5) * span; sy = -((j + 0.5) / py - 0.5) * span * py / px
            jit = ((i * 12.9898 + j * 78.233) * 43.7585) % 1.0
            tr = 1.0; a0 = 0.0; a1 = 0.0; a2 = 0.0
            for s in range(n):
                t = far - (s + jit) * ds
                y = -t * ce + sy * se; z = look + t * se + sy * ce
                if z < 0.0:
                    break
                x_ = (sx + L * 0.5) / dx - 0.5; y_ = (y + W * 0.5) / dx - 0.5; z_ = z / dx - 0.5
                if x_ < 0 or y_ < 0 or x_ > nx - 1.01 or y_ > ny - 1.01 or z_ > nz - 1.01:
                    continue
                q = tri(E, x_, y_, z_); e = tri(ext, x_, y_, z_)
                a0 += tr * q * ds
                a = e * sig * ds
                if a > 1e-5:
                    dt = math.exp(-a); k = tr * (1 - dt)
                    a1 += k * tri(gl, x_, y_, z_); a2 += k * tri(am, x_, y_, z_)
                    tr *= dt
                    if tr < 0.004:
                        break
            out[j, i, 0] = a0; out[j, i, 1] = a1; out[j, i, 2] = a2; out[j, i, 3] = 1.0 - tr
    return out


@nb.njit(parallel=True, fastmath=True)
def sky(ext, lx, ly):
    nx, ny, nz = ext.shape; od = np.zeros_like(ext)
    for k in range(nz - 2, -1, -1):
        for i in nb.prange(nx):
            for j in range(ny):
                x = min(max(i + lx, 0.0), nx - 1.001); y = min(max(j + ly, 0.0), ny - 1.001)
                a, b = int(x), int(y); fx, fy = x - a, y - b
                od[i, j, k] = (od[a, b, k + 1] + ext[a, b, k + 1]) * (1 - fx) * (1 - fy) + (od[a + 1, b, k + 1] + ext[a + 1, b, k + 1]) * fx * (1 - fy) + \
                    (od[a, b + 1, k + 1] + ext[a, b + 1, k + 1]) * (1 - fx) * fy + (od[a + 1, b + 1, k + 1] + ext[a + 1, b + 1, k + 1]) * fx * fy
    return od


def shoot():
    """Işıma: isin sıcaklığa çok dik bağlı parlaması; soğuk is yalnız örter."""
    hot = np.clip((T - 0.16) / 0.9, 0, 1.6)
    E = (S * hot ** 3.2 * C["ek"]).astype(F)
    ext = (S * (1.15 - 0.75 * np.clip(hot * 1.4, 0, 1))).astype(F)
    gl = 0.5 * gaussian_filter(E, 0.10 / DX) + 0.9 * gaussian_filter(E, 0.28 / DX) + 1.8 * gaussian_filter(E, 0.7 / DX)
    am = np.exp(-sky(ext, -0.5, 0.4) * C["sig"] * DX * 0.8)
    r = march(E, ext, gl.astype(F), am.astype(F), 0, DX, PX * 2, PY * 2, C["span"], C["look"], CE, SE, C["sig"])
    return r.reshape(PY, 2, PX, 2, 4).mean((1, 3))


def film(a, bg=0.05, expo=1.0):
    """flame.gdshader ile aynı renk eğrisi (önizleme için)."""
    fl = a[..., 0:1] * expo; al = a[..., 3:4]
    c = 1 - np.exp(-(fl * np.array([1.0, 0.27, 0.022]) + a[..., 1:2] * 0.05 * np.array([1.0, 0.33, 0.08]) + a[..., 2:3] * np.array([0.020, 0.021, 0.024])))
    return np.clip(c + bg * (1 - al), 0, 1) ** (1 / 2.2)


t0 = time.time()
ignite()
total = C["pre"] + C["ign"] + C["loop"] + (C["mix"] if C["loop"] else 0)
frames = []
for f in range(total):
    n = C["sub"] + ((3 if f < 4 else 1 if f < 14 else 0) if args.kind in ("burst", "pool") else 0)
    acc = None
    for s in range(n):
        step((f + s / n) / FPS, 1.0 / FPS / n)
        if f >= C["pre"] and s >= n - 2 and not (args.prev and (f - C["pre"]) % 6):
            q = shoot(); acc = q if acc is None else (acc + q) * 0.5      # iki ara poz: hareket bulanıklığı
    if acc is not None:
        frames.append(acc)
    if f % 8 == 0:
        print("kare", f, "/", total, "T", round(float(T.max()), 2), "S", round(float(S.max()), 2), "hız", round(float(np.abs(w).max() * DX), 1), "ışık", round(float(acc[..., 0].max()), 1) if acc is not None else "-", round(time.time() - t0, 1), "s", flush=True)
A = np.stack(frames)
os.makedirs(args.out, exist_ok=True)
from PIL import Image
name = "%s%d" % (args.kind, args.seed)
if not args.prev:
    np.savez_compressed(os.path.join(args.out, name + "_ham.npz"), A=A.astype(np.float16))
show = A if args.prev else A[::6]
cols = 6 if PX == PY else 2; rows = int(math.ceil(len(show) / cols)); sheet = np.zeros((rows * PY, cols * PX, 3), F)
for i, a in enumerate(show):
    r, c = divmod(i, cols); sheet[r * PY:(r + 1) * PY, c * PX:(c + 1) * PX] = film(a)
Image.fromarray((sheet * 255).astype(np.uint8)).save(os.path.join(args.out, name + "_prev.png"))
if not args.prev:
    k, g = C["mix"], C["ign"]
    if C["loop"]:            # döngü dikişi: sondaki fazladan kareler baştakilere karışır
        B = A[g:]; w_ = ((np.arange(k) + 0.5) / k)[:, None, None, None]
        lp = np.concatenate([B[C["loop"]:C["loop"] + k] * (1 - w_) + B[:k] * w_, B[k:C["loop"]]])
        A = np.concatenate([A[:g + (k if g else 0)], lp]); g += k if g else 0
    idx = list(range(len(A)))
    if args.kind == "burst":
        idx = [q for q in idx if q < 20 or (q < 44 and q % 2 == 0) or q % 4 == 0][:42]
        A = A[idx]
    E8 = np.concatenate([np.sqrt(np.clip(A[..., :1] / 8.0, 0, 1)), np.sqrt(np.clip(A[..., 1:2] / 8.0, 0, 1)), np.sqrt(np.clip(A[..., 2:3], 0, 1)), np.clip(A[..., 3:4], 0, 1)], -1)
    cols = int(math.ceil(math.sqrt(len(A)))) if PX == PY else 4; rows = int(math.ceil(len(A) / cols)); sheet = np.zeros((rows * PY, cols * PX, 4), F)
    for i, a in enumerate(E8):
        r, c = divmod(i, cols); sheet[r * PY:(r + 1) * PY, c * PX:(c + 1) * PX] = a
    Image.fromarray((sheet * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(args.out, name + ".png"))
    json.dump({"n": len(A), "cols": cols, "rows": rows, "px": PX, "span_m": C["span"], "box": [0, 0, PX, PY], "foot": [PX / 2, round(PY / 2 + C["look"] * CE / C["span"] * PX, 2)], "loop0": g,
               "frames": idx, "fps": FPS, "x0": 0.35 + (C["span"] - C["L"]) / 2 if args.kind == "jet" else None, "z0": 1.05 if args.kind == "jet" else 0.0, **({"throw": 8.6} if args.kind == "jet" else {})}, open(os.path.join(args.out, name + ".json"), "w"))
print("BİTTİ", name, A.shape, round(time.time() - t0, 1), "s", flush=True)
