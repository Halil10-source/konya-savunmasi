"""Gar cephesinin 4. aşamadaki ışıklı pencereleri: düz parlayan yüzey yerine kirli cam, ahşap doğrama, perde kıvrımı,
asılı lamba, gazeteyle kapatılmış göz ve pervazdaki öteberi. Çizimden sonra 2B işlenir; demir parmaklık ve öndeki
nesneler parlaklık maskesiyle korunur."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

# (x0, y0, x1, y1, tür) : 2592x1397'lik haritada cam alanı
WIN = [(375, 15, 453, 152, 0), (561, 131, 641, 270, 1), (733, 140, 812, 283, 2)]
K = 4


def nz(h, w, sy, sx, seed, oct=4):
    r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); a = 1.0; t = 0.0
    for i in range(oct):
        g = r.random((h, w)).astype(np.float32); g = ndi.gaussian_filter(g, (sy / 2 ** i, sx / 2 ** i), mode="wrap"); g = (g - g.mean()) / (g.std() + 1e-6)
        o += g * a; t += a * a; a *= 0.55
    return o / np.sqrt(t)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def tex(w, h, kind, night):
    """Doğrusal ışıkta pencere resmi (h, w, 3) ve cam yüzeyi maskesi."""
    W, H = w * K, h * K; v, u = np.mgrid[0:H, 0:W].astype(np.float32); u = (u + .5) / W; v = (v + .5) / H; asp = H / W; sd = 40 + kind * 11
    lx, ly = ((0.56, 0.30), (0.45, 0.34), (0.62, 0.27))[kind]
    d = np.hypot(u - lx, (v - ly) * asp)
    # oda: lambadan uzaklaştıkça kararan sıvalı duvar, tavanda ışık halkası, altta karanlık
    oda = 0.10 + 0.95 * np.exp(-(d / 0.62) ** 1.6) + 0.35 * np.exp(-(d / 0.2) ** 2)
    oda *= 1 + 0.09 * nz(H, W, 26, 22, sd) - 0.35 * ss(0.62, 1.0, v)
    c = oda[..., None] * np.array([1.0, 0.56, 0.23], np.float32)
    c = c + (0.30 * np.exp(-(d / 0.3) ** 2))[..., None] * np.array([1.0, 0.72, 0.42], np.float32)
    def ko(m, col, k=1.0):
        nonlocal c
        m = np.clip(m, 0, 1)[..., None] * k; c = c * (1 - m) + np.asarray(col, np.float32) * m
    # içerideki karaltılar: raf, sandalye arkası, sehpa
    if kind == 0:
        ko(ss(.004, -.004, np.abs(v - .62) - .012) * (u < .5), (.035, .018, .010))
        for q, (x, hh) in enumerate(((.10, .07), (.17, .10), (.25, .06), (.33, .085), (.41, .05))):
            ko(ss(.006, -.006, np.abs(u - x) - .026) * (v < .61) * (v > .61 - hh), (.05 + .02 * (q % 2), .026, .014))
    if kind == 2:
        ko(ss(.006, -.006, np.abs(u - .30) - .16) * ss(.70, .708, v), (.030, .016, .010))
        ko(ss(.005, -.005, np.abs(np.abs(u - .30) - .14) - .018) * (v > .52), (.030, .016, .010))
        for y in (.55, .61): ko(ss(.004, -.004, np.abs(v - y) - .010) * (np.abs(u - .30) < .14), (.034, .018, .011))
    # lamba: kordon, emaye başlık, ampul
    ko(ss(.004, -.002, np.abs(u - lx) - .005) * (v < ly - .035), (.02, .012, .01))
    kv = (v - (ly - .045)) / .045; ko(ss(.012, -.004, np.abs(u - lx) - (.02 + .085 * np.clip(kv, 0, 1))) * (kv > 0) * (kv < 1), (.045, .05, .036))
    b = np.hypot(u - lx, (v - ly - .012) * asp); ko(ss(.050, .022, b), (3.2, 2.3, 1.35)); c += (0.55 * np.exp(-(b / .085) ** 2))[..., None] * np.array([1., .7, .36], np.float32)
    # perde: arkadan ışık alan kalın kumaş; kıvrımlar, etekte sarkma, yırtık
    def perde(sol, en, alt, s2):
        nonlocal c
        x = u if sol else 1 - u; sar = en * (1 - .30 * ss(.25, .95, v) * (alt > .8)) + .014 * nz(H, W, 60, 30, s2, 2) * ss(.1, .5, v)
        et = alt + .02 * np.sin(u * 34 + s2) + .015 * nz(H, W, 30, 14, s2 + 3, 2)
        m = ss(.012, -.006, x - sar) * ss(.006, -.006, v - et)
        ph = x / np.maximum(sar, .02) * (5.2 + s2 % 3) + .25 * nz(H, W, 90, 40, s2 + 5, 2) + v * .5
        f = .5 + .5 * np.sin(ph * 2 * np.pi); f = f ** 1.5
        gl = .30 + .75 * np.exp(-(d / .75) ** 2)
        kum = gl * (.16 + .50 * f) * (1 + .10 * nz(H, W, 5, 5, s2 + 7)) * (1 - .35 * ss(.7, 1., v))
        leke = 1 - .45 * ss(.9, 2., nz(H, W, 44, 30, s2 + 9, 3)); col = (kum * leke)[..., None] * np.array([1.0, .47, .17], np.float32)
        yr = ss(1.95, 2.15, nz(H, W, 26, 12, s2 + 13, 2)); m = m * (1 - yr); c = c * (1 - m[..., None]) + col * m[..., None]
    if kind == 0: perde(True, .30, 1.1, 3); perde(False, .24, 1.1, 8)
    elif kind == 1: perde(False, .58, .93, 5)
    else: perde(True, .20, 1.1, 7); perde(False, .15, 1.1, 12)
    # doğrama: dış kasa, orta kayıt, üst vasistas; arkadan aydınlık, önü karanlık
    kay = .5 if kind != 1 else .47; vas = .245
    fr = np.minimum.reduce([u, 1 - u, v * asp, (1 - v) * asp]) < .045
    fr = fr | (np.abs(u - kay) < .026) | (np.abs(v - vas) * asp < .030) | ((np.abs(v - .63) * asp < .016) & (v > vas))
    # kırık camın yerine gazete / karton, bant
    def kapla(x0, x1, y0, y1, kart, s2):
        nonlocal c
        e = .012 * nz(H, W, 14, 14, s2, 2); m = ss(-.004, .006, np.minimum.reduce([u - x0 + e, x1 - u + e, (v - y0) * asp + e, (y1 - v) * asp + e]))
        gl = .20 + .55 * np.exp(-(d / .55) ** 2)
        if kart: col = (gl * .30 * (1 + .12 * nz(H, W, 3, 22, s2 + 1)))[..., None] * np.array([1., .50, .20], np.float32)
        else:
            yz = (np.sin(v * H / K * 2.1) > -.2) & (np.sin(u * W / K * .55 + s2) > -.82); ti = nz(H, W, 1.6, 3.2, s2 + 2, 2) > -.3
            col = (gl * (.78 - .30 * (yz & ti)) * (1 + .10 * nz(H, W, 12, 12, s2 + 4)))[..., None] * np.array([1., .66, .34], np.float32)
        c = c * (1 - m[..., None]) + col * m[..., None]
    if kind == 0: kapla(.53, .955, .26, .62, False, 21)
    if kind == 1: kapla(.05, .445, .26, .62, True, 31); kapla(.50, .95, .02, .23, False, 34)
    if kind == 2: kapla(.05, .47, .02, .23, False, 41)
    # kirli cam: akıntı, toz, köşelerde kir birikmesi, çatlak
    kir = 1 - .22 * ss(-.2, 1.6, nz(H, W, 70, 5, sd + 20, 3)) - .20 * ss(.2, 1.8, nz(H, W, 22, 20, sd + 21, 3))
    ko_ = np.minimum(np.minimum(np.abs(u - kay), np.minimum(u, 1 - u)), np.minimum(np.abs(v - vas), np.minimum(np.abs(v - .63), 1 - v)) * asp); kir *= .55 + .45 * ss(.02, .13, ko_)
    c *= kir[..., None]
    if kind == 2:                         # yıldız çatlak
        px, py = .72, .47; an = np.arctan2((v - py) * asp, u - px); r = np.hypot(u - px, (v - py) * asp); ray = np.abs(np.sin(an * 3.5 + .6 * np.sin(r * 30))) * r
        ck = ss(.0045, .001, ray) * (r < .20) + ss(.012, .004, r); c *= (1 - .55 * np.clip(ck, 0, 1))[..., None]
    ah = (.030 + .012 * nz(H, W, 40, 3, sd + 30, 3))[..., None] * np.array([1., .62, .40], np.float32); c = np.where(fr[..., None], np.maximum(ah, .006), c)
    # pervazın içinde şişe, konserve
    for q, (x, hh, bw) in enumerate((((.68, .075, .022), (.76, .05, .034)), ((.13, .06, .03), (.24, .085, .020)), ((.15, .05, .034), (.80, .09, .021), (.88, .055, .030)))[kind]):
        ko(ss(.006, -.004, np.abs(u - x) - bw * np.where(v < 1 - .02 - hh * .62, .45, 1)) * (v > .975 - hh) * (v < .975), (.040, .024, .014))
    if not night:                         # gündüz: içerisi loş, camda gök yansıması
        c = c * .42 + (.050 + .035 * ss(.6, .0, v))[..., None] * np.array([.80, .92, 1.0], np.float32) * (~fr)[..., None] + fr[..., None] * .06 * np.array([1., .74, .52], np.float32)
    return c.reshape(h, K, w, K, 3).mean((1, 3))


def windows(im, night_ref, night=True):
    """im: uint8 harita. night_ref: aynı karenin işlenmemiş gece hâli (maske bundan)."""
    f = im.astype(np.float32) / 255.0; lin = lambda t: np.where(t <= .04045, t / 12.92, ((t + .055) / 1.055) ** 2.4); srgb = lambda t: np.where(t <= .0031308, t * 12.92, 1.055 * np.maximum(t, 1e-6) ** (1 / 2.4) - .055)
    for x0, y0, x1, y1, kd in WIN:
        s = np.s_[y0:y1, x0:x1]; r = night_ref[s].astype(np.float32); m = np.clip((r.max(2) - 118) / 84, 0, 1) * np.clip((r[..., 0] - r[..., 2]) / 26, 0, 1)
        if kd == 1:
            m[86:] = 0                        # bundan aşağısı mevzinin brandası
        cam = f[s][m > .97].mean(0) if (m > .97).any() else np.ones(3, np.float32); kal = np.maximum(f[s] - m[..., None] * cam, (1 - m[..., None]) * .10)
        t = tex(x1 - x0, y1 - y0, kd, night)
        if night:
            t = t * 1.05; t = t / (1 + .28 * t); a = f[s]; a[...] = kal + np.clip(srgb(t), 0, 1) * m[..., None]
        else:
            a = f[s]; L = a.max(2); g = np.clip(ndi.gaussian_filter(L, .6) / max(np.percentile(L[m > .8], 92), .05), .35, 1.05)[..., None]
            a[...] = np.minimum(kal, a) + np.clip(srgb(t * g ** 1.6), 0, 1) * m[..., None]
    return np.clip(np.round(f * 255), 0, 255).astype(np.uint8)
