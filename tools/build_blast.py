"""Patlama, ateş, alev püskürtme ve duman kareleri: küçük bir gaz çözücü (yanma + genleşme + kaldırma) ve hacim çizimi.

- Çözücü: kademeli (MAC) ızgara, MacCormack taşıma, girdap güçlendirme, DCT ile basınç izdüşümü (zemin sert duvar).
  Yakıt yanınca ısı, is ve hacim (diverjans) üretir: patlamanın ilk şişmesi buradan gelir, sonra sıcak gaz yükselir.
- Çizim: oyunun açısıyla (35°) dik izdüşüm; is ışığı yutar, alev kendi rengiyle parlar, duman kendi ateşiyle ve
  soluk ay ışığıyla aydınlanır.
- Çıktı: önçarpılmış alfa atlas (PNG) + JSON. Oyunda BLEND_MODE_PREMULT_ALPHA: alev ışık gibi eklenir, duman örter.

- "he": bombanın gerçek patlaması. Alev bir iki karelik parlamadır; görüntüyü yerden fışkıran toprak kolları, zemini
  yalayan toz eteği ve ortada kalan gri duman kurar. Kollar balistik parçacıklarla atılır, arkalarında toz bırakır.

Kullanım: python tools/build_blast.py --kind he|blast|fire|jet|smoke --out DIR [--n 128] [--px 256] [--seed 1] [--prev]
"""
import argparse, json, math, os, time
import numpy as np
import numba as nb
from scipy import fft as sfft
from scipy.ndimage import gaussian_filter, zoom

ap = argparse.ArgumentParser()
ap.add_argument("--kind", default="blast")
ap.add_argument("--out", required=True)
ap.add_argument("--n", type=int, default=128, help="yatay ızgara")
ap.add_argument("--px", type=int, default=256)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--threads", type=int, default=3)
ap.add_argument("--prev", action="store_true", help="yalnız birkaç kare, koyu zeminde önizleme")
args = ap.parse_args()
nb.set_num_threads(args.threads)
rs = np.random.RandomState(args.seed)
F = np.float32
FPS = 30.0

CFG = {
    # L: yatay kenar (m), H: yükseklik (m), frames: çizilen kareler, sub: kare başına alt adım
    "blast": dict(L=7.6, H=7.6, last=84, sub=3, span=7.0, look=2.45,
                  frames=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 47, 50, 53, 56, 60, 64, 68, 72, 76, 80]),
    "he": dict(L=7.2, H=6.4, last=84, sub=3, span=6.6, look=2.2,
               frames=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 20, 22, 24, 26, 28, 31, 34, 37, 40, 43, 46, 50, 54, 58, 62, 66, 70, 74, 78, 82]),
    "fire": dict(L=2.5, H=2.9, last=94, sub=2, span=2.6, look=1.05, frames=list(range(46, 94))),
    "jet": dict(L=8.4, H=3.6, last=104, sub=3, span=8.4, look=1.3, frames=list(range(72, 104))),
    "smoke": dict(L=4.4, H=6.8, last=170, sub=1, span=6.8, look=3.0, frames=list(range(90, 170, 2))),
}[args.kind]
NX = args.n
DX = CFG["L"] / NX
NY = NX if args.kind != "jet" else int(round(3.6 / DX))
NZ = int(round(CFG["H"] / DX))


@nb.njit(fastmath=True, inline="always")
def tri(f, x, y, z):
    nx, ny, nz = f.shape
    x = min(max(x, 0.0), nx - 1.001); y = min(max(y, 0.0), ny - 1.001); z = min(max(z, 0.0), nz - 1.001)
    i, j, k = int(x), int(y), int(z)
    a, b, c = x - i, y - j, z - k
    return ((f[i, j, k] * (1 - a) + f[i + 1, j, k] * a) * (1 - b) + (f[i, j + 1, k] * (1 - a) + f[i + 1, j + 1, k] * a) * b) * (1 - c) + \
           ((f[i, j, k + 1] * (1 - a) + f[i + 1, j, k + 1] * a) * (1 - b) + (f[i, j + 1, k + 1] * (1 - a) + f[i + 1, j + 1, k + 1] * a) * b) * c


# hız bileşenleri yüzlerde: u[i,j,k] (i, j+.5, k+.5) vb.; skalerler hücre ortasında
@nb.njit(parallel=True, fastmath=True)
def advect(f, u, v, w, dt, ox, oy, oz, sgn):
    """f'yi geri izleme (RK2) ile taşı; (ox, oy, oz): f örneklerinin hücre içi konumu."""
    out = np.empty_like(f)
    nx, ny, nz = f.shape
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
def mac_fix(f, f1, f2, u, v, w, dt, ox, oy, oz):
    """MacCormack düzeltmesi, kaynak hücrenin en az/en çok değerine kırpılır."""
    out = np.empty_like(f)
    nx, ny, nz = f.shape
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
    f2 = advect(f1, u, v, w, dt, ox, oy, oz, -1.0)
    return mac_fix(f, f1, f2, u, v, w, dt, ox, oy, oz)


@nb.njit(parallel=True, fastmath=True)
def confine(u, v, w, eps, dt):
    """Girdap güçlendirme: ızgaranın yuttuğu küçük kıvrımları geri verir."""
    nx, ny, nz = u.shape[0] - 1, u.shape[1], u.shape[2]
    ox = np.zeros((nx, ny, nz), np.float32); oy = np.zeros_like(ox); oz = np.zeros_like(ox); mg = np.zeros_like(ox)
    for i in nb.prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                dwdy = 0.25 * (w[i, j + 1, k] + w[i, j + 1, k + 1] - w[i, j - 1, k] - w[i, j - 1, k + 1])
                dvdz = 0.25 * (v[i, j, k + 1] + v[i, j + 1, k + 1] - v[i, j, k - 1] - v[i, j + 1, k - 1])
                dudz = 0.25 * (u[i, j, k + 1] + u[i + 1, j, k + 1] - u[i, j, k - 1] - u[i + 1, j, k - 1])
                dwdx = 0.25 * (w[i + 1, j, k] + w[i + 1, j, k + 1] - w[i - 1, j, k] - w[i - 1, j, k + 1])
                dvdx = 0.25 * (v[i + 1, j, k] + v[i + 1, j + 1, k] - v[i - 1, j, k] - v[i - 1, j + 1, k])
                dudy = 0.25 * (u[i, j + 1, k] + u[i + 1, j + 1, k] - u[i, j - 1, k] - u[i + 1, j - 1, k])
                a, b, c = dwdy - dvdz, dudz - dwdx, dvdx - dudy
                ox[i, j, k] = a; oy[i, j, k] = b; oz[i, j, k] = c
                mg[i, j, k] = math.sqrt(a * a + b * b + c * c)
    fx = np.zeros_like(ox); fy = np.zeros_like(ox); fz = np.zeros_like(ox)
    for i in nb.prange(2, nx - 2):
        for j in range(2, ny - 2):
            for k in range(2, nz - 2):
                gx = mg[i + 1, j, k] - mg[i - 1, j, k]; gy = mg[i, j + 1, k] - mg[i, j - 1, k]; gz = mg[i, j, k + 1] - mg[i, j, k - 1]
                l = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-5
                gx /= l; gy /= l; gz /= l
                fx[i, j, k] = eps * (gy * oz[i, j, k] - gz * oy[i, j, k])
                fy[i, j, k] = eps * (gz * ox[i, j, k] - gx * oz[i, j, k])
                fz[i, j, k] = eps * (gx * oy[i, j, k] - gy * ox[i, j, k])
    for i in nb.prange(1, nx):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                u[i, j, k] += dt * 0.5 * (fx[i, j, k] + fx[i - 1, j, k])
                v[i, j, k] += dt * 0.5 * (fy[i, j, k] + fy[i, j - 1, k])
                w[i, j, k] += dt * 0.5 * (fz[i, j, k] + fz[i, j, k - 1])


_lx = 2 * np.cos(np.pi * np.arange(NX) / NX) - 2
_ly = 2 * np.cos(np.pi * np.arange(NY) / NY) - 2
_lz = 2 * np.cos(np.pi * np.arange(NZ) / NZ) - 2
LAM = (_lx[:, None, None] + _ly[None, :, None] + _lz[None, None, :]).astype(F)
LAM[0, 0, 0] = 1.0
# genleşen gazın yeri: yan ve üst kenardaki ince kabuktan dışarı akar (açık hava)
SINK = np.zeros((NX, NY, NZ), F)
SINK[:3] = SINK[-3:] = 1; SINK[:, :3] = 1; SINK[:, -3:] = 1; SINK[:, :, -3:] = 1
SINK /= SINK.sum()


def project(u, v, w, src):
    """Basınç: ∇·u = src olacak biçimde (yan ve üst sınır da kapalı kutu, ortalama genleşme eşit dağıtılır)."""
    u[0] = u[-1] = 0; v[:, 0] = v[:, -1] = 0; w[:, :, 0] = w[:, :, -1] = 0
    div = np.diff(u, axis=0) + np.diff(v, axis=1) + np.diff(w, axis=2)
    if src is not None:
        div -= src - SINK * float(src.sum())
    P = sfft.dctn(div, type=2, workers=args.threads)
    P /= LAM; P[0, 0, 0] = 0
    p = sfft.idctn(P, type=2, workers=args.threads).astype(F)
    u[1:-1] -= np.diff(p, axis=0); v[:, 1:-1] -= np.diff(p, axis=1); w[:, :, 1:-1] -= np.diff(p, axis=2)


def noise3(shape, scale, seed, octv=4):
    """Düzgün 3B gürültü (0..1 civarı), hücre ortalarında; scale: metre başına frekans."""
    r = np.random.RandomState(seed); s = np.zeros(shape, F); a = 1.0; t = 0
    for o in range(octv):
        n = [max(4, int(q * DX * scale * 2 ** o) + 4) for q in shape]
        g = r.rand(*n).astype(F)
        z = zoom(g, [(q + 0.5) / m for q, m in zip(shape, n)], order=2)[:shape[0], :shape[1], :shape[2]]
        s += a * z; t += a; a *= 0.55
    return s / t


# ------------------------------------------------------------------ simülasyon
X, Y, Z = np.meshgrid((np.arange(NX) + 0.5) * DX - CFG["L"] / 2, (np.arange(NY) + 0.5) * DX - NY * DX / 2, (np.arange(NZ) + 0.5) * DX, indexing="ij")
X, Y, Z = X.astype(F), Y.astype(F), Z.astype(F)
u = np.zeros((NX + 1, NY, NZ), F); v = np.zeros((NX, NY + 1, NZ), F); w = np.zeros((NX, NY, NZ + 1), F)
T = np.zeros((NX, NY, NZ), F); S = np.zeros_like(T); FU = np.zeros_like(T); D = np.zeros_like(T)   # ısı, is, yakıt, toz
N = np.full_like(T, 0.5)   # alevin içindeki ince doku (gazla taşınır, sürekli tazelenir)


def add_vel(ax, ay, az):
    """Hücre ortası ivme/hız (hücre/s) → yüzlere."""
    u[1:-1] += 0.5 * (ax[1:] + ax[:-1]); v[:, 1:-1] += 0.5 * (ay[:, 1:] + ay[:, :-1]); w[:, :, 1:-1] += 0.5 * (az[:, :, 1:] + az[:, :, :-1])


if args.kind == "blast":
    n1 = noise3(T.shape, 1.6, args.seed + 1); n2 = noise3(T.shape, 4.5, args.seed + 2)
    r = np.sqrt(X ** 2 + Y ** 2 + ((Z - 0.3) * 1.05) ** 2) + 1e-4
    core = np.clip(1.3 - r / (0.6 + 1.0 * (n1 - 0.5)), 0, 1)
    FU += (core * (0.75 + 0.9 * (n2 - 0.45)) * 2.1).clip(0)
    T += (np.clip(1 - r / 0.42, 0, 1) * 2.6)
    # fışkıran kollar
    for k in range(9):
        a = 2 * math.pi * k / 9 + rs.uniform(-0.3, 0.3); el = rs.uniform(0.12, 1.15)
        d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]); L_ = rs.uniform(0.6, 1.35)
        t_ = np.clip(X * d[0] + Y * d[1] + (Z - 0.2) * d[2], 0, L_)
        q = np.sqrt((X - t_ * d[0]) ** 2 + (Y - t_ * d[1]) ** 2 + (Z - 0.2 - t_ * d[2]) ** 2)
        arm = np.clip(1 - q / (0.17 * (1.25 - t_ / L_) + 0.05), 0, 1)
        FU += arm * 1.5; T += arm * 1.2
        sp = rs.uniform(16, 34) / DX
        add_vel(arm * d[0] * sp, arm * d[1] * sp, arm * d[2] * sp)
    sp = 6.0 / DX
    add_vel(core * X / r * sp, core * Y / r * sp, core * np.abs(Z) / r * sp * 0.8)
    msk = np.clip(1.6 - r / 0.9, 0, 1)
    for sc_, am in ((1.6, 7.0), (3.6, 5.0)):
        ax, ay, az = [(noise3(T.shape, sc_, args.seed + 40 + q + int(sc_ * 10), 2) - 0.5) for q in range(3)]
        cx = np.gradient(az, axis=1) - np.gradient(ay, axis=2); cy = np.gradient(ax, axis=2) - np.gradient(az, axis=0); cz = np.gradient(ay, axis=0) - np.gradient(ax, axis=1)
        k_ = am / DX / (np.sqrt(cx ** 2 + cy ** 2 + cz ** 2).mean() + 1e-6)
        add_vel(cx * k_ * msk, cy * k_ * msk, cz * k_ * msk)
    rho = np.sqrt(X ** 2 + Y ** 2)
    ring = np.clip(1 - np.abs(rho - 1.0) / 0.75, 0, 1) * np.clip(1 - Z / 0.24, 0, 1) * (0.5 + n2)
    D += ring * 1.6
    add_vel(ring * X / (rho + 0.05) * 15 / DX, ring * Y / (rho + 0.05) * 15 / DX, ring * 1.2 / DX)
# "he": toprak kolları. Her kol aynı yöne farklı hızlarla atılmış toz topaklarından oluşur; kol böyle uzar ve sivrilir.
EJ = None
if args.kind == "he":
    n1 = noise3(T.shape, 2.2, args.seed + 1); n2 = noise3(T.shape, 5.0, args.seed + 2)
    r = np.sqrt(X ** 2 + Y ** 2 + (Z - 0.12) ** 2) + 1e-4
    core = np.clip(1.25 - r / (0.34 + 0.5 * (n1 - 0.5)), 0, 1)
    FU += core * 2.6; T += np.clip(1 - r / 0.36, 0, 1) * 3.0; S += core * 1.1
    rho = np.sqrt(X ** 2 + Y ** 2)
    ring = np.clip(1 - np.abs(rho - 0.42) / 0.4, 0, 1) * np.clip(1 - Z / 0.2, 0, 1) * (0.35 + 1.2 * n2)
    D += ring * 1.5
    add_vel(ring * X / (rho + 0.05) * 15 / DX, ring * Y / (rho + 0.05) * 15 / DX, ring * 1.5 / DX)
    rows_ = []
    for k in range(84):
        a = rs.uniform(0, 2 * math.pi)
        el = math.radians(rs.choice([rs.uniform(14, 38), rs.uniform(38, 66), rs.uniform(60, 86)], p=[0.3, 0.42, 0.28]))
        d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)])
        v0 = rs.uniform(13, 30) * (0.62 + 0.5 * math.sin(el)); wd = rs.choice([rs.uniform(0.3, 0.6), rs.uniform(0.6, 1.25)])
        for q in range(80):
            f_ = rs.rand() ** 0.6
            dd = d + rs.normal(0, 0.035 * wd, 3)
            pp = rs.normal(0, 0.07, 3); pp[2] = abs(pp[2]) + 0.05
            rows_.append([*pp, *(dd * v0 * (0.12 + 0.88 * f_)), rs.uniform(0.028, 0.055) * wd, rs.uniform(6.4, 9.0), rs.uniform(0.6, 1.5) * (0.6 + 0.4 * wd)])
    EJ = np.array(rows_, F)       # konum, hız, yarıçap, sürtünme, toz miktarı


@nb.njit(fastmath=True)
def eject(EJ, D, out, mx, my, mz, dt, dx, L, W_, dep):
    """Topakları ilerlet; geçtikleri yere toz bırak (D), o anki yerlerini out'a yaz, havayı peşlerinden sürükle."""
    nx, ny, nz = D.shape
    for m in range(EJ.shape[0]):
        e = EJ[m]
        if e[8] < 0.02:
            continue
        k = math.exp(-e[7] * dt)
        e[3] *= k; e[4] *= k; e[5] = e[5] * k - 5.0 * dt
        for q in range(3):
            e[q] += e[3 + q] * dt
        if e[2] < 0.03:
            e[2] = 0.03; e[5] = abs(e[5]) * 0.1; e[8] *= math.exp(-9.0 * dt)
        e[6] += dt * (0.16 + 0.012 * math.sqrt(e[3] ** 2 + e[4] ** 2 + e[5] ** 2))
        loss = 1.0 - math.exp(-dep * dt)
        cx = (e[0] + L / 2) / dx - 0.5; cy = (e[1] + W_ / 2) / dx - 0.5; cz = e[2] / dx - 0.5
        rc = max(e[6] / dx, 0.7); ir = int(rc * 2.2) + 1
        amp = e[8] * 0.0011 / (e[6] ** 2 * 1.2 + 0.0012)
        for i in range(max(0, int(cx) - ir), min(nx, int(cx) + ir + 2)):
            for j in range(max(0, int(cy) - ir), min(ny, int(cy) + ir + 2)):
                for l in range(max(0, int(cz) - ir), min(nz, int(cz) + ir + 2)):
                    g = math.exp(-((i - cx) ** 2 + (j - cy) ** 2 + (l - cz) ** 2) / (rc * rc))
                    if g < 0.02:
                        continue
                    D[i, j, l] += amp * g * loss * 1.6
                    out[i, j, l] += amp * g
                    mx[i, j, l] += g * e[3] * 0.05; my[i, j, l] += g * e[4] * 0.05; mz[i, j, l] += g * e[5] * 0.05
        e[8] *= 1.0 - loss


PR = {
    "he": dict(burn=60.0, heat=0.9, soot=0.9, exp=1.5, buoy=3.2, weight=0.12, cool=16.0, vort=0.8, sdec=0.6, tign=0.0, drag=0.35),
    "blast": dict(burn=17.0, heat=1.75, soot=2.3, exp=1.95, buoy=4.6, weight=0.25, cool=1.5, vort=0.62, sdec=0.5, tign=0.1, drag=0.8),
    "fire": dict(burn=4.2, heat=2.0, soot=0.2, exp=0.2, buoy=9.5, weight=0.1, cool=3.4, vort=0.42, sdec=2.2, tign=0.0, drag=0.9),
    "jet": dict(burn=3.0, heat=2.75, soot=0.6, exp=0.5, buoy=2.6, weight=0.15, cool=1.5, vort=0.45, sdec=1.7, tign=0.0, drag=0.1),
    "smoke": dict(burn=0.0, heat=0.0, soot=0.0, exp=0.0, buoy=8.0, weight=0.0, cool=0.13, vort=0.45, sdec=0.3, tign=0.0, drag=0.5),
}[args.kind]


def fine(seed):
    n = noise3(T.shape, 2.6, seed, 4)
    n = (n - n.mean()) / (n.std() + 1e-6)
    return np.clip(0.5 + 0.27 * n, 0, 1).astype(F)


N = fine(args.seed + 90)


_gust = {}


def gust(t, dt, amp, freq, mask):
    """Türbülans: her üç karede yenilenen dönel gürültü ivmesi (alevi ve dumanı yalayan hava)."""
    k = int(t * FPS) // 3
    if _gust.get("k") != k:
        a = [(noise3(T.shape, freq, 500 + 7 * k + q, 3) - 0.5) for q in range(3)]
        c = [np.gradient(a[2], axis=1) - np.gradient(a[1], axis=2), np.gradient(a[0], axis=2) - np.gradient(a[2], axis=0), np.gradient(a[1], axis=0) - np.gradient(a[0], axis=1)]
        m_ = np.sqrt(sum(q ** 2 for q in c)).mean() + 1e-6
        _gust["k"] = k; _gust["c"] = [(q / m_).astype(F) for q in c]
    f = amp * dt / DX * mask
    add_vel(_gust["c"][0] * f, _gust["c"][1] * f, _gust["c"][2] * f)


FLY = np.zeros_like(T)      # havadaki topakların o anki yoğunluğu


def step(t, dt):
    global u, v, w, T, S, FU, D, N
    # kaynaklar
    if args.kind == "he":
        FLY[:] = 0; m_ = [np.zeros_like(T) for q in range(3)]
        eject(EJ, D, FLY, m_[0], m_[1], m_[2], dt, DX, CFG["L"], NY * DX, 5.0)
        np.minimum(D, 2.2, out=D)
        lim = 14.0
        add_vel(*[np.clip(q, -lim, lim) * dt * 14.0 / DX for q in m_])
        gust(t, dt, 11.0, 0.8, np.clip((D + S) * 5, 0, 1) * min(1.0, 0.25 + t * 2.0))
        add_vel(np.clip(Z / 3.0, 0.1, 1) * dt * 0.9 / DX, 0 * T, 0 * T)      # hafif rüzgâr
    elif args.kind == "fire":
        q = np.zeros_like(T)
        for k in range(6):      # ayrı ayrı harlanıp sönen, gezinen alev ocakları
            a = 2 * math.pi * k / 6 + 0.5 * math.sin(t * 1.7 + k * 2.1)
            rr = 0.24 + 0.05 * math.sin(t * 2.3 + k)
            amp = max(0.0, 0.55 + 0.6 * math.sin(t * (5.0 + 0.9 * k) + k * 1.9))
            d2 = (X - rr * math.cos(a)) ** 2 + (Y - rr * math.sin(a)) ** 2
            q = np.maximum(q, amp * np.clip(1.2 - np.sqrt(d2) / 0.15, 0, 1))
        q *= np.clip(1 - Z / 0.13, 0, 1)
        FU = np.maximum(FU, q * 1.2); T = np.maximum(T, q * 0.8)
        gust(t, dt, 6.5, 1.5, np.clip(1.4 - Z / 1.8, 0, 1))
    elif args.kind == "smoke":
        n = noise3(T.shape, 2.4, int(t * 12) % 9 + 21, 2)
        q = np.clip(1.15 - np.sqrt(X ** 2 + Y ** 2) / (0.36 + 0.3 * (n - 0.5)), 0, 1) * np.clip(1 - Z / 0.25, 0, 1)
        S = np.maximum(S, q * 1.15); T = np.maximum(T, q * 1.3)
        add_vel(np.clip(Z / 6.0, 0, 1) * dt * 0.5 / DX, 0 * q, q * dt * 16 / DX)
        gust(t, dt, 4.5, 0.9, np.clip(1.5 - Z / 5.0, 0.2, 1) * np.clip(S * 6, 0, 1))
    elif args.kind == "jet":
        n = noise3(T.shape, 3.5, int(t * 40) % 11 + 31, 2)
        rr = np.sqrt(Y ** 2 + (Z - 1.05) ** 2)
        q = np.clip(1.2 - rr / (0.13 + 0.09 * (n - 0.5)), 0, 1) * (np.abs(X + CFG["L"] / 2 - 0.35) < 0.16)
        FU = np.maximum(FU, q * 2.4); T = np.maximum(T, q * 0.9)
        gust(t, dt, 30.0, 1.5, np.clip((X + CFG["L"] / 2 - 0.6) / 3.0, 0, 1) * np.clip((T + FU) * 3, 0, 1))
        sp = (21.0 + 2.5 * math.sin(t * 23) * math.sin(t * 9.1)) / DX
        m_ = (q > 0.05)
        uc = 0.5 * (u[1:] + u[:-1]); wc = 0.5 * (w[:, :, 1:] + w[:, :, :-1])
        add_vel(np.where(m_, sp - uc, 0), (n - 0.5) * m_ * 3.0 / DX, np.where(m_, (n - 0.45) * 5.0 / DX - wc, 0))
    # yanma
    P = PR
    src = None
    if P["burn"] > 0:
        rate = np.minimum(FU, FU * P["burn"] * dt * np.clip((T - P["tign"]) * 4, 0, 1))
        FU -= rate; T += rate * P["heat"]; S += rate * P["soot"]
        src = gaussian_filter(rate, 0.7) * P["exp"] / dt
        dil = np.exp(-src * dt * 0.62)
        S *= dil; D *= dil; FU *= np.sqrt(dil)
    # soğuma (ışıma) ve dağılma
    T -= dt * P["cool"] * (0.35 * T + 0.75 * np.clip(T, 0, 3) ** 2 * 0.5); np.clip(T, 0, 4, out=T)
    S *= math.exp(-P["sdec"] * dt); D *= math.exp(-(0.9 + 1.5 * min(1.0, t / 0.8) if args.kind == "he" else 0.7) * dt); FU *= math.exp(-0.6 * dt)
    # kaldırma
    b = (P["buoy"] * T - P["weight"] * S - (3.4 if args.kind == "he" else 1.2) * D) * dt / DX
    w[:, :, 1:-1] += 0.5 * (b[:, :, 1:] + b[:, :, :-1])
    confine(u, v, w, P["vort"], dt * 7.0)
    # tek-çift ızgara titreşimini söndüren çok hafif ağdalık (dikey tarak izi bırakmasın)
    for q in (u, v, w):
        for ax in (0, 1, 2):
            a_ = np.moveaxis(q, ax, 0)
            a_[1:-1] += 0.05 * (a_[2:] - 2 * a_[1:-1] + a_[:-2])
    k = math.exp(-P["drag"] * dt)
    u *= k; v *= k; w *= k
    project(u, v, w, src * 1.0 if src is not None else None)
    U, V, W = u.copy(), v.copy(), w.copy()
    u = adv(U, U, V, W, dt, 0.0, 0.5, 0.5); v = adv(V, U, V, W, dt, 0.5, 0.0, 0.5); w = adv(W, U, V, W, dt, 0.5, 0.5, 0.0)
    T = adv(T, U, V, W, dt, 0.5, 0.5, 0.5); S = adv(S, U, V, W, dt, 0.5, 0.5, 0.5); FU = adv(FU, U, V, W, dt, 0.5, 0.5, 0.5)
    N = adv(N, U, V, W, dt, 0.5, 0.5, 0.5)
    if int(t * FPS) % 3 == 0:
        N += (fine(args.seed + 91 + int(t * FPS) // 3) - N) * min(1.0, dt * 4.0)
    if args.kind in ("blast", "he"):
        D = adv(D, U, V, W, dt, 0.5, 0.5, 0.5)


# ------------------------------------------------------------------ çizim
E = math.radians(35.0)
CE, SE = math.cos(E), math.sin(E)
CR_T = np.array([0.0, 0.16, 0.32, 0.55, 0.85, 1.25, 1.9, 3.0], F)                 # ısı → renk (karacisim benzeri, doygun)
CR_C = np.array([[0, 0, 0], [0.03, 0.002, 0.0], [0.22, 0.018, 0.001], [0.8, 0.085, 0.004], [2.0, 0.34, 0.016], [4.2, 1.05, 0.07], [7.5, 2.9, 0.34], [11, 6.2, 1.5]], F)


@nb.njit(parallel=True, fastmath=True)
def march(T, ext, scat_r, scat_g, scat_b, dcol, D, dx, L, W_, px, span, look, ce, se, ct, cc, ek, sig):
    out = np.zeros((px, px, 4), np.float32)
    ds = dx * 0.8
    far = 0.75 * (L + 8.0)
    n = int(2 * far / ds)
    for j in nb.prange(px):
        for i in range(px):
            sx = ((i + 0.5) / px - 0.5) * span
            sy = -((j + 0.5) / px - 0.5) * span          # ekranda yukarı
            jit = ((i * 12.9898 + j * 78.233) * 43.7585) % 1.0
            tr = 1.0; r = 0.0; g = 0.0; b = 0.0
            # ışın: kameradan (−y, +z) sahneye; merkez (0, 0, look)
            for s in range(n):
                t = far - (s + jit) * ds
                y = -t * ce + sy * se
                z = look + t * se + sy * ce
                if z < 0.0:
                    break
                X = (sx + L * 0.5) / dx - 0.5; Y = (y + W_ * 0.5) / dx - 0.5; Z = z / dx - 0.5
                if X < 0 or Y < 0 or X > T.shape[0] - 1.01 or Y > T.shape[1] - 1.01 or Z > T.shape[2] - 1.01:
                    continue
                e = tri(ext, X, Y, Z); q = tri(T, X, Y, Z); d = tri(D, X, Y, Z)
                a = (e + d) * sig * ds
                if a < 1e-5 and q < 0.05:
                    continue
                dt = math.exp(-a)
                # alev ışıması
                if q > 0.05:
                    m = 0
                    while m < ct.shape[0] - 2 and q > ct[m + 1]:
                        m += 1
                    f = min(max((q - ct[m]) / (ct[m + 1] - ct[m]), 0.0), 1.0)
                    k = tr * ek * ds
                    r += k * (cc[m, 0] * (1 - f) + cc[m + 1, 0] * f); g += k * (cc[m, 1] * (1 - f) + cc[m + 1, 1] * f); b += k * (cc[m, 2] * (1 - f) + cc[m + 1, 2] * f)
                if a > 1e-5:
                    k = tr * (1 - dt)
                    wd = d / (e + d + 1e-6)
                    cr = tri(scat_r, X, Y, Z); cg = tri(scat_g, X, Y, Z); cb = tri(scat_b, X, Y, Z)
                    r += k * cr * (1 + wd * dcol[0]); g += k * cg * (1 + wd * dcol[1]); b += k * cb * (1 + wd * dcol[2])
                tr *= dt
                if tr < 0.004:
                    break
            out[j, i, 0] = r; out[j, i, 1] = g; out[j, i, 2] = b; out[j, i, 3] = 1.0 - tr
    return out


@nb.njit(parallel=True, fastmath=True)
def light_od(ext, lx, ly):
    """Üstten gelen eğik ışık için optik kalınlık (tepeden aşağı katman katman)."""
    nx, ny, nz = ext.shape
    od = np.zeros_like(ext)
    for k in range(nz - 2, -1, -1):
        for i in nb.prange(nx):
            for j in range(ny):
                x = min(max(i + lx, 0.0), nx - 1.001); y = min(max(j + ly, 0.0), ny - 1.001)
                a, b = int(x), int(y); fx, fy = x - a, y - b
                q = (od[a, b, k + 1] + ext[a, b, k + 1]) * (1 - fx) * (1 - fy) + (od[a + 1, b, k + 1] + ext[a + 1, b, k + 1]) * fx * (1 - fy) + \
                    (od[a, b + 1, k + 1] + ext[a, b + 1, k + 1]) * (1 - fx) * fy + (od[a + 1, b + 1, k + 1] + ext[a + 1, b + 1, k + 1]) * fx * fy
                od[i, j, k] = q
    return od


LOOK = {"he": dict(sig=8.0, ek=3.2, alb=(0.125, 0.115, 0.105), glow=0.42), "blast": dict(sig=9.5, ek=2.7, alb=(0.17, 0.145, 0.125), glow=0.2), "fire": dict(sig=1.1, ek=3.4, alb=(0.1, 0.09, 0.08), glow=0.5),
        "jet": dict(sig=1.7, ek=4.2, alb=(0.12, 0.1, 0.09), glow=0.55), "smoke": dict(sig=3.4, ek=0.0, alb=(0.17, 0.16, 0.155), glow=0.0)}[args.kind]


def shoot():
    # koyu is damarları: dokunun düşük yerinde alev örtülür, yüksek yerinde parlar
    k_ = np.clip((N - 0.18) / 0.62, 0, 1)
    TT = (T * (0.34 + 0.95 * k_)).astype(F)
    ext = (S * (1.75 - 1.35 * k_)).astype(F)
    dust = D
    if args.kind == "he":      # tozun içi topak topak: ince doku yoğunluğa da işler
        dust = ((D + FLY) * (0.3 + 1.35 * k_)).astype(F)
    heat = np.clip(TT - 0.3, 0, None) ** 1.3 if args.kind != "smoke" else np.zeros_like(T)
    # ateşin dumana vurduğu ışık: birkaç ölçekte yayılmış ısı
    gl = 0.55 * gaussian_filter(heat, 0.12 / DX) + 0.8 * gaussian_filter(heat, 0.32 / DX) + 1.4 * gaussian_filter(heat, 0.8 / DX)
    od = light_od(ext + dust, -0.55, 0.4)
    moon = np.exp(-od * LOOK["sig"] * DX * 1.15 * 0.6)
    amb = np.exp(-gaussian_filter(ext + dust, 0.35 / DX) * LOOK["sig"] * 0.32)
    if args.kind == "he":      # ışık alan yüz ile gölgede kalan yüz ayrılsın: toz bulutu hacimli görünür
        moon = moon ** 1.25 * 1.5; amb = amb * 0.62
    a = LOOK["alb"]; g = LOOK["glow"]
    sr = (a[0] * (0.62 * moon * 0.95 + 0.42 * amb * 0.8) + g * gl * 1.0).astype(F)
    sg = (a[1] * (0.62 * moon * 1.08 + 0.42 * amb * 0.95) + g * gl * 0.24).astype(F)
    sb = (a[2] * (0.62 * moon * 1.4 + 0.42 * amb * 1.35) + g * gl * 0.032).astype(F)
    return march(TT, ext, sr, sg, sb, np.array([1.95, 1.22, 0.5] if args.kind == "he" else [0.55, 0.35, 0.1], F), dust, DX, CFG["L"], NY * DX, args.px, CFG["span"], CFG["look"], CE, SE, CR_T, CR_C, LOOK["ek"], LOOK["sig"])


def tone(a):
    """Doğrusal ışık → ekran; tepe değerler yumuşakça sıkışır, alev çekirdeği beyaza doğru doyar. Alfa önçarpılı kalır."""
    c = a[..., :3]
    lum = c.max(-1, keepdims=True)
    k = (1 - np.exp(-(lum ** 1.12) * 0.95)) / np.maximum(lum, 1e-5)
    c = c * k
    c = c + np.clip(lum - 2.2, 0, 6) * np.array([0.0, 0.035, 0.03])
    out = np.empty_like(a)
    out[..., :3] = np.clip(c, 0, 1) ** (1 / 2.2)
    # sRGB'de önçarpım: koyu dumanın rengi alfayla birlikte azalır
    out[..., 3] = a[..., 3]
    return out


def tone_premult(a):
    al = np.clip(a[..., 3:4], 0, 1)
    straight = a[..., :3] / np.maximum(al, 0.02)
    # dumanın rengi (düşük ışık) ile alevin eklenen ışığı ayrılmadan: ekran renginde ölç, alfayı geri çarp
    q = np.concatenate([straight, al], -1)
    s = tone(q)[..., :3] * al
    e = tone(np.concatenate([a[..., :3], al], -1))[..., :3]
    mix = np.clip(al * 1.0, 0, 1)
    rgb = np.maximum(s * mix + e * (1 - mix), np.minimum(e, 1.0) * 0.0)
    return np.concatenate([np.clip(rgb, 0, 1), al], -1)


t0 = time.time()
want = CFG["frames"]
if args.prev:
    want = {"he": [1, 2, 4, 7, 12, 20, 32, 48], "blast": [1, 2, 3, 5, 8, 12, 17, 24], "fire": want[::6], "jet": want[::5], "smoke": want[::6]}[args.kind]
tiles = []
for f in range(1, max(want) + 1):
    sub = CFG["sub"]
    if args.kind in ("blast", "he"):
        sub = 6 if f <= 4 else (4 if f <= 12 else 2)
    for s in range(sub):
        step((f + s / sub) / FPS, 1.0 / FPS / sub)
    if f in want:
        tiles.append(tone_premult(shoot()))
        print("kare", f, "T", round(float(T.max()), 2), "S", round(float(S.max()), 2), "hız", round(float(np.abs(u).max() * DX), 1), round(time.time() - t0, 1), "s", flush=True)
A = np.stack(tiles)
os.makedirs(args.out, exist_ok=True)
from PIL import Image
name = "%s%d" % (args.kind, args.seed)
if args.kind in ("fire", "jet", "smoke") and not args.prev:
    # sorunsuz döngü: baştaki kareler sondakilerle harmanlanır
    k = len(A) // 4
    w_ = np.linspace(0, 1, k + 2)[1:-1][:, None, None, None]
    A = np.concatenate([A[:k] * w_ + A[-k:] * (1 - w_), A[k:-k]])
cols = int(math.ceil(math.sqrt(len(A)))) if not args.prev else 4
rows = int(math.ceil(len(A) / cols))
P_ = args.px
sheet = np.zeros((rows * P_, cols * P_, 4), F)
for i, a in enumerate(A):
    r, c = divmod(i, cols)
    sheet[r * P_:(r + 1) * P_, c * P_:(c + 1) * P_] = a
if args.prev:
    bg = np.array([0.16, 0.15, 0.15])
    img = sheet[..., :3] + bg * (1 - sheet[..., 3:4])
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(args.out, name + "_prev.png"))
else:
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(args.out, name + ".png"))
    foot = P_ / 2 + CFG["look"] * CE / CFG["span"] * P_
    json.dump({"n": len(A), "cols": cols, "rows": rows, "px": P_, "span_m": CFG["span"], "foot": [P_ / 2, round(foot, 2)],
               "frames": want if args.kind in ("blast", "he") else list(range(len(A))), "fps": FPS,
               "x0": 0.35 if args.kind == "jet" else None, "z0": 1.05 if args.kind == "jet" else 0.0}, open(os.path.join(args.out, name + ".json"), "w"))
print("BİTTİ", name, A.shape, round(time.time() - t0, 1), "s", flush=True)
