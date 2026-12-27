"""Demiryolu araçları: tekerlek takımı, tampon, yay, iki dingilli yolcu ve yük vagonu (kampta barınak, trende bağlı vagon).
Araç ekseni x, orta y=0, ray üstü z=0 (Geo.T ya da parent ile yerleştirilir)."""
import math, random
from geo import *

R_W = 0.46       # vagon tekerlek yarıçapı


def spoked_wheel(g, c, r, spokes=12, side=1, width=0.13, mats=None, crank=None, cw=0.0, ang=0.0, hub=0.11):
    """Kollu tekerlek; eksen y. side: dış yüz yönü (+1 kameraya). mats: (bandaj, gövde). crank: (yarıçap, açı) muylu göbeği.
    cw: karşı ağırlık yayı (radyan), krank karşısında."""
    c = Vector(c); tyre, body = mats
    ax = Vector((0, 1, 0))
    g.use(tyre)
    # bandaj ve buden
    prof = [(-0.5, r - 0.06), (-0.5, r + 0.028), (-0.3, r + 0.028), (-0.22, r), (0.5, r - 0.012), (0.5, r - 0.06)]
    pr = [(s * width * -side, rr) for (s, rr) in prof]
    old = g.T
    g.lathe(c, ax, pr + [pr[0]], 40, close=False)
    g.use(body)
    w2 = width * 0.78
    pr = [(-w2 / 2, r - 0.06), (-w2 / 2, r - 0.115), (w2 / 2, r - 0.115), (w2 / 2, r - 0.06)]
    g.lathe(c, ax, pr + [pr[0]], 40, close=False)
    g.cyl(c - ax * width * 0.62, c + ax * width * 0.62, hub * 1.25, n=18)
    g.cyl(c - ax * width * 0.85, c + ax * width * 0.85, hub * 0.72, n=14)
    for i in range(spokes):
        a = ang + 2 * PI * i / spokes
        d = Vector((math.cos(a), 0, math.sin(a)))
        t = Vector((-math.sin(a), 0, math.cos(a)))
        p0, p1 = c + d * hub * 1.1, c + d * (r - 0.09)
        vs = []
        for (p, w, h) in ((p0, 0.075, 0.06), (p1, 0.05, 0.036)):
            k = r / 0.7
            for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vs.append(tuple(p + t * sx * w * k * 0.5 + ax * sy * h * 0.5))
        g.add(vs, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    if crank:
        cr, ca = crank
        d = Vector((math.cos(ca), 0, math.sin(ca)))
        p = c + d * cr
        o = ax * side * width * 0.5
        g.cyl(p - o * 0.9, p + o * 1.25, 0.095, n=16)
        t = Vector((-d.z, 0, d.x))
        g.poly([c + t * 0.12 - o * 0.7, c - t * 0.12 - o * 0.7, p - t * 0.09 - o * 0.7, p + t * 0.09 - o * 0.7], o * 1.6)
        if cw:
            n = 12
            pts = []
            for i in range(n + 1):
                a = ca + PI - cw / 2 + cw * i / n
                pts.append(c + Vector((math.cos(a), 0, math.sin(a))) * (r - 0.09) - o * 0.75)
            g.poly(pts, o * 1.7)
    g.T = old


def wheelset(g, x, z, r, gauge=1.5, spokes=12, mats=None, axle=None, ang=0.0, **kw):
    for s in (-1, 1):
        spoked_wheel(g, (x, s * gauge / 2, z), r, spokes, s, mats=mats, ang=ang, **kw)
    g.use(axle or mats[1])
    g.cyl((x, -gauge / 2 - 0.18, z), (x, gauge / 2 + 0.18, z), 0.075, n=14)


def leaf_spring(g, x, y, z, L=0.9, n=7, w=0.09):
    """Yaprak yay: alttan üste kısalan yaylar (ortası yukarıda sabit, uçları aşağı)."""
    for k in range(n):
        l = L * (1 - 0.8 * k / n) / 2
        pts = []
        m_ = 6
        for i in range(m_ + 1):
            t = -1 + 2 * i / m_
            pts.append((x + l * t, y, z + 0.016 * k - 0.0 + 0.09 * (1 - (l * t / (L / 2)) ** 2)))
        for a, b_ in zip(pts[:-1], pts[1:]):
            g.beam(a, b_, w, 0.014)
    g.box(x, y, z + 0.09 + 0.016 * n / 2, 0.1, w + 0.02, 0.016 * n + 0.05)


def axlebox(g, x, y, z, s):
    g.box(x, y, z, 0.24, 0.16, 0.27); g.box(x, y + s * 0.09, z - 0.02, 0.17, 0.04, 0.17)
    # W kılavuzlar
    for sx in (-1, 1):
        g.beam((x + sx * 0.15, y, z + 0.46), (x + sx * 0.15, y, z - 0.16), 0.02, 0.05, up=(1, 0, 0))
        g.beam((x + sx * 0.38, y, z + 0.46), (x + sx * 0.16, y, z - 0.1), 0.02, 0.05, up=(1, 0, 0))
    g.beam((x - 0.16, y, z - 0.16), (x + 0.16, y, z - 0.16), 0.05, 0.02)


def buffers(g, x, z, d, mat_head, mat_body, yy=0.87, r=0.2):
    """d=+1/-1: tamponun baktığı yön."""
    for s in (-1, 1):
        g.use(mat_body)
        g.box(x + d * 0.02, s * yy, z, 0.04, 0.34, 0.34)
        g.lathe((x, s * yy, z), (d, 0, 0), [(0, 0.12), (0.24, 0.1), (0.24, 0.075), (0.4, 0.06)], 16)
        g.use(mat_head)
        g.lathe((x + d * 0.38, s * yy, z), (d, 0, 0), [(0, 0.06), (0.015, r), (0.04, r * 0.99), (0.058, r * 0.7), (0.064, 0.001)], 24)


def coupling(g, x, z, d, mat, hang=True):
    g.use(mat)
    g.box(x + d * 0.03, 0, z, 0.05, 0.22, 0.26)
    g.tube([(x, 0, z), (x + d * 0.22, 0, z), (x + d * 0.3, 0, z + 0.05), (x + d * 0.27, 0, z + 0.13)], 0.032, 8)
    if hang:
        g.tube([(x + d * 0.2, 0.05, z - 0.02), (x + d * 0.24, 0.05, z - 0.3), (x + d * 0.24, -0.05, z - 0.3), (x + d * 0.2, -0.05, z - 0.02)], 0.016, 6)
        g.cyl((x + d * 0.24, -0.1, z - 0.32), (x + d * 0.24, 0.1, z - 0.32), 0.03, n=8)


def underframe(MAT, L, parent=None, coll=None, wheel_mats=None, base=1.7, rnd=None, wheels=True):
    """Şasi: puntellerin L (m) boyu, iki dingil, yaylar, tamponlar, fren kolu. Ray üstü z=0; taban üstü z=1.02."""
    rnd = rnd or random.Random(1)
    wm = wheel_mats or (MAT["rust"], MAT["rust_dk"])
    g = Geo("uframe", MAT["rust_dk"], bevel=0.008, parent=parent, coll=coll)
    for s in (-1, 1):       # U punteller
        g.box(0, s * 1.02, 0.9, L, 0.03, 0.24)
        g.box(0, s * 1.06, 1.01, L, 0.1, 0.02); g.box(0, s * 1.06, 0.79, L, 0.1, 0.02)
        for i in range(int(L / 0.75) + 1):
            g.rivet((-L / 2 + 0.2 + i * 0.75, s * 1.04, 0.95), (0, s, 0), 0.02); g.rivet((-L / 2 + 0.2 + i * 0.75, s * 1.04, 0.85), (0, s, 0), 0.02)
    for d in (-1, 1):
        g.box(d * L / 2, 0, 0.9, 0.08, 2.5, 0.3)
    for i in range(5):
        g.box(-L / 2 + L * (i + 0.5) / 5, 0, 0.92, 0.08, 2.0, 0.16)
    for s in (-1, 1):       # makas (truss) çubuğu
        g.tube([(-L / 2 + 0.9 + 0.7, s * 0.98, 0.78), (-0.55, s * 0.98, 0.5), (0.55, s * 0.98, 0.5), (L / 2 - 1.6, s * 0.98, 0.78)], 0.018, 6)
    # fren kolu ve pabuçlar
    g.beam((-0.9, 1.12, 0.62), (0.7, 1.12, 0.5), 0.02, 0.05)
    g.box(0.72, 1.1, 0.66, 0.03, 0.05, 0.4)
    for xw in (-base, base):
        for s in (-1, 1):
            leaf_spring(g, xw, s * 1.0, R_W + 0.13)
            axlebox(g, xw, s * 0.98, R_W, s)
            for q in (-1, 1):
                g.box(xw + q * (R_W + 0.05), s * 0.75, R_W, 0.05, 0.1, 0.24)
    g.flush()
    w = Geo("uwheels", wm[0], bevel=0.0, parent=parent, coll=coll)
    for xw in (-base, base) if wheels else ():
        wheelset(w, xw, R_W, R_W, spokes=10, mats=wm, ang=rnd.uniform(0, 1), hub=0.09)
    for d in (-1, 1):
        buffers(w, d * (L / 2 + 0.04), 0.94, d, MAT.get("buffer", MAT["rust"]), MAT["rust_dk"])
        coupling(w, d * (L / 2 + 0.04), 0.94, d, MAT["rust_dk"])
    w.flush()


def arch_z(y, W, rise):
    """Beşik çatı yüksekliği (yanlarda 0)."""
    t = y / (W / 2)
    return rise * (1 - t * t)


def roof(MAT, L, W, z0, rise, mat, parent=None, coll=None, seed=1, over=0.16, holes=(), seams=0.95, vents=2):
    rs = random.Random(seed)
    Lx, Wy = L / 2 + 0.12, W / 2 + over
    g = Geo("roof", mat, parent=parent, coll=coll, sharp=50)
    nu, nv = 56, 14

    def fn(u, v):
        x = -Lx + 2 * Lx * u; y = -Wy + 2 * Wy * v
        z = z0 + arch_z(y * (W / 2) / Wy, W, rise) + 0.02 * math.sin(x * 2.1 + seed) * math.sin(y * 3.0) + 0.008 * math.sin(x * 9 + y * 4)
        for (hx, hy, r, dp) in holes:
            d = math.hypot(x - hx, y - hy) / r
            if d < 1:
                z -= dp * (1 - d * d)
        return Vector((x, y, z))
    g.grid(fn, nu, nv)
    g.flush(solid=0.035)
    s = Geo("roof_seams", mat, parent=parent, coll=coll, bevel=0.006)
    n = int(2 * Lx / seams)
    for i in range(n + 1):
        x = -Lx + 0.03 + (2 * Lx - 0.06) * i / n
        pts = [fn((x + Lx) / (2 * Lx), v / 10) + Vector((0, 0, 0.022)) for v in range(11)]
        for a, b_ in zip(pts[:-1], pts[1:]):
            s.beam(a, b_, 0.05, 0.022)
    s.use(MAT["rust_dk"])
    for yy in (-Wy, Wy):      # yağmur oluğu / kenar çıtası
        s.beam((-Lx, yy, z0 + 0.0), (Lx, yy, z0 + 0.0), 0.03, 0.06)
    for k in range(vents):
        x = -L / 2 + L * (k + 0.7) / vents
        z = z0 + rise
        s.cyl((x, 0, z - 0.02), (x, 0, z + 0.14), 0.09, n=12); s.lathe((x, 0, z + 0.14), (0, 0, 1), [(0, 0.17), (0.05, 0.16), (0.1, 0.02)], 14)
    s.flush()
    return fn


def stovepipe(MAT, x, y, z0, h, parent=None, coll=None, lean=0.03, r=0.065):
    g = Geo("stovepipe", MAT["rust_dk"], parent=parent, coll=coll)
    g.lathe((x, y, z0 - 0.02), (0, 0, 1), [(0, 0.2), (0.03, 0.19), (0.05, r + 0.02)], 16)
    top = Vector((x + lean, y, z0 + h))
    g.cyl((x, y, z0 - 0.05), top, r, n=14)
    for k in range(3):
        p = Vector((x, y, z0)).lerp(top, 0.25 + 0.3 * k); g.cyl(p - Vector((0, 0, 0.02)), p + Vector((0, 0, 0.02)), r + 0.012, n=14)
    for a in (0, 2.1, 4.2):
        g.cyl(top + Vector((math.cos(a) * r, math.sin(a) * r, 0)), top + Vector((math.cos(a) * r * 1.6, math.sin(a) * r * 1.6, 0.1)), 0.006, n=5)
    g.lathe(top + Vector((0, 0, 0.09)), (0, 0, 1), [(0, r * 2.4), (0.012, r * 2.4), (0.1, 0.01)], 16)
    # tel germe
    g.use(MAT["cable"])
    for (dx, dy) in ((0.9, 0.5), (-0.9, 0.5), (0.0, -0.9)):
        g.tube([Vector((x, y, z0)).lerp(top, 0.7), (x + dx, y + dy, z0 - 0.05)], 0.005, 4)
    g.flush()
    return top


def coach(MAT, L=6.1, parent=None, coll=None, seed=3, win="mixed", mat_lo=None, mat_hi=None, W=2.66, H=1.95, armor=None):
    """İki dingilli ahşap yolcu vagonu. win: 'mixed' tahta/perde/ışıklı karışık (koğuş), 'glass' camlı, 'plate' sac kaplı.
    Ön yüz +y. Döner: çatı fonksiyonu, z değerleri."""
    rs = random.Random(seed)
    lo, hi = mat_lo or MAT["wood_green"], mat_hi or MAT["wood_cream"]
    z0, zs, zw0, zw1 = 1.04, 1.86, 1.95, 2.62      # taban, bel hattı, pencere alt/üst
    zt = z0 + H
    underframe(MAT, L, parent, coll, rnd=rs)
    g = Geo("coach", lo, bevel=0.006, seg=1, parent=parent, coll=coll)
    wins = [-L / 2 + 1.45 + i * (L - 2.35) / 3 for i in range(4)]     # pencere merkezleri
    ww = 0.72
    for s in (-1, 1):
        y = s * W / 2
        # alt kaplama: dikey lambri tahtaları
        n = int(L / 0.115)
        for i in range(n):
            x = -L / 2 + L * (i + 0.5) / n
            if s > 0 and rs.random() < 0.02:
                continue
            g.use(lo).box(x, y - s * 0.02 + rs.gauss(0, 0.0025), (z0 + zs) / 2 + rs.gauss(0, 0.004), L / n - 0.006, 0.026, zs - z0 + rs.gauss(0, 0.006))
        # üst kuşak: pencereler arası dikmeler
        edges = [-L / 2] + sum([[w - ww / 2, w + ww / 2] for w in wins], []) + [L / 2]
        for a, b_ in zip(edges[::2], edges[1::2]):
            k = max(1, int((b_ - a) / 0.115))
            for i in range(k):
                x = a + (b_ - a) * (i + 0.5) / k
                g.use(hi).box(x, y - s * 0.02 + rs.gauss(0, 0.0025), (zs + zt) / 2, (b_ - a) / k - 0.006, 0.026, zt - zs)
        g.use(hi).box(0, y - s * 0.02, (zw1 + zt) / 2, L, 0.03, zt - zw1)
        g.box(0, y - s * 0.02, (zs + zw0) / 2, L, 0.034, zw0 - zs)
        g.use(lo)
        for (zz, hh, th) in ((zs, 0.05, 0.05), (z0 + 0.04, 0.09, 0.045), (zt - 0.03, 0.08, 0.05)):
            g.box(0, y + s * 0.005, zz, L + 0.02, th, hh)
        for x in (-L / 2 + 0.03, L / 2 - 0.03, -L / 2 + 0.92):
            g.box(x, y + s * 0.004, (z0 + zt) / 2, 0.07, 0.04, H)
    # uç duvarlar
    for d in (-1, 1):
        n = 23
        for i in range(n):
            y = -W / 2 + W * (i + 0.5) / n
            top = zt + arch_z(y, W, 0.42)
            g.use(lo).box(d * (L / 2 - 0.015), y, (z0 + zs) / 2, 0.026, W / n - 0.006, zs - z0)
            g.use(hi).box(d * (L / 2 - 0.015), y, (zs + top) / 2, 0.026, W / n - 0.006, top - zs)
        g.use(lo).box(d * (L / 2 + 0.005), 0, zs, 0.04, W, 0.05)
    g.use(MAT["wood_dk"]).box(0, 0, z0, L, W - 0.05, 0.05)
    g.flush()
    # iç karanlık
    d_ = Geo("coach_dark", MAT["dark"], parent=parent, coll=coll); d_.box(0, -0.1, (z0 + zt) / 2, L - 0.3, W - 0.6, H - 0.2); d_.flush()
    # kapı (ön yüz, solda) + basamaklar + tutamak
    f = W / 2
    g = Geo("coach_det", MAT["wood_dk"], bevel=0.006, parent=parent, coll=coll)
    xd = -L / 2 + 0.52
    g.use(lo).box(xd, f + 0.012, z0 + 0.98, 0.7, 0.03, 1.8)
    g.use(MAT["glass"]).box(xd, f + 0.026, z0 + 1.35, 0.4, 0.012, 0.5)
    g.use(MAT["rust_dk"]); g.box(xd + 0.27, f + 0.045, z0 + 0.95, 0.03, 0.03, 0.12)
    for sx in (-0.42, 0.42):
        g.tube([(xd + sx, f + 0.01, z0 + 0.5), (xd + sx, f + 0.09, z0 + 0.55), (xd + sx, f + 0.09, z0 + 1.35), (xd + sx, f + 0.01, z0 + 1.4)], 0.014, 6)
    for k, zz in enumerate((0.72, 0.42)):
        g.use(MAT["wood_dk"]).box(xd, f + 0.05 + 0.14 * (k + 0.5), zz, 0.75, 0.24, 0.035)
        g.use(MAT["rust_dk"])
        for sx in (-0.36, 0.36):
            g.beam((xd + sx, f - 0.02, 0.98), (xd + sx, f + 0.05 + 0.14 * (k + 1), zz), 0.012, 0.035)
    # pencereler
    kinds = {"mixed": ["board", "curtain", "lit", "sheet"], "glass": ["glass", "glass", "curtain", "glass"], "plate": ["plate"] * 4}[win]
    for i, xw in enumerate(wins):
        for s in (1, -1):
            y = s * (f - 0.005)
            g.use(hi)
            for (cx, cz, sx, sz) in ((xw, zw0 - 0.02, ww + 0.1, 0.05), (xw, zw1 + 0.02, ww + 0.1, 0.05), (xw - ww / 2 - 0.02, (zw0 + zw1) / 2, 0.05, zw1 - zw0), (xw + ww / 2 + 0.02, (zw0 + zw1) / 2, 0.05, zw1 - zw0)):
                g.box(cx, y + s * 0.012, cz, sx, 0.045, sz)
            k = kinds[i] if s > 0 else "glass"
            zc = (zw0 + zw1) / 2; hh = zw1 - zw0
            if k in ("glass", "curtain", "lit"):
                g.use(MAT["warm"] if k == "lit" else MAT["glass"]).box(xw, y - s * 0.03, zc, ww, 0.01, hh)
                g.use(hi).box(xw, y - s * 0.018, zc, 0.03, 0.025, hh); g.box(xw, y - s * 0.018, zc + 0.06, ww, 0.025, 0.025)
            if k in ("curtain", "lit"):
                cm = MAT["blanket_r"] if k == "lit" else MAT["cloth_w"]
                for (a, b_) in ((0.0, 0.3), (0.72, 1.0)) if k == "lit" else ((0.0, 0.62),):
                    g.use(cm).grid(lambda u, v, a=a, b_=b_: Vector((xw - ww / 2 + ww * (a + (b_ - a) * u), y - s * 0.012 + 0.012 * math.sin(u * 22), zw0 + hh * v)), 16, 2)
            if k == "board":
                for j in range(5):
                    a = rs.uniform(-0.08, 0.08)
                    g.use(MAT["plank"]).box(xw + rs.uniform(-0.04, 0.04), y + s * (0.05 + 0.012 * (j % 2)), zw0 + 0.06 + j * 0.15, ww + rs.uniform(0.18, 0.36), 0.022, 0.13, Matrix.Rotation(a, 3, "Y"))
            if k == "sheet":
                g.use(MAT["corr_b"]).grid(lambda u, v: Vector((xw - 0.52 + 1.04 * u, y + s * (0.055 + 0.014 * math.sin(u * 60)), zw0 - 0.12 + 0.92 * v + 0.05 * u)), 60, 2)
            if k == "plate":
                pm = armor or MAT["armor"]
                g.use(pm).box(xw, y + s * 0.055, zc, ww + 0.24, 0.03, hh + 0.2)
                g.use(MAT["dark"]).box(xw, y + s * 0.072, zc + 0.05, 0.36, 0.006, 0.07)
                g.use(pm)
                for q in (-1, 1):
                    g.rivets((xw + q * (ww / 2 + 0.08), y + s * 0.07, zw0 - 0.04), (xw + q * (ww / 2 + 0.08), y + s * 0.07, zw1 + 0.04), 0.13, (0, s, 0), 0.018)
                    g.rivets((xw - ww / 2, y + s * 0.07, zc + q * (hh / 2 + 0.06)), (xw + ww / 2, y + s * 0.07, zc + q * (hh / 2 + 0.06)), 0.13, (0, s, 0), 0.018)
    g.flush()
    return {"z0": z0, "zt": zt, "rise": 0.42, "W": W, "L": L, "xd": xd, "f": f}


def freight(MAT, L=6.0, parent=None, coll=None, seed=5, mat=None, W=2.55, H=2.05, opening=1.7, door_shift=1.0, mark="D.Y.", shelves=False, armor=False, wheels=True):
    """İki dingilli kapalı yük vagonu: yatay tahtalar, çelik dikme ve çaprazlar, sürgülü kapı (ön yüzde açık)."""
    rs = random.Random(seed)
    wd = mat or MAT["wood_red"]
    z0, zt = 1.04, 1.04 + H
    underframe(MAT, L, parent, coll, rnd=rs, wheels=wheels)
    g = Geo("freight", wd, bevel=0.006, seg=1, parent=parent, coll=coll)
    nb = int(H / 0.155)
    f = W / 2
    for s in (-1, 1):
        for i in range(nb):
            z = z0 + H * (i + 0.5) / nb
            if s > 0:
                segs = [(-L / 2, -opening / 2), (opening / 2, L / 2)]
            else:
                segs = [(-L / 2, L / 2)]
            for (a, b_) in segs:
                if s > 0 and rs.random() < 0.05:
                    m_ = a + (b_ - a) * rs.uniform(0.3, 0.7); a, b_ = (a, m_) if rs.random() < 0.5 else (m_, b_)
                g.box((a + b_) / 2, s * (f - 0.035) + rs.gauss(0, 0.003), z, b_ - a, 0.035, H / nb - 0.008, Matrix.Rotation(rs.gauss(0, 0.003), 3, "Y"))
    for d in (-1, 1):
        for i in range(nb + 3):
            z = z0 + H * (i + 0.5) / nb
            if z > zt + 0.36:
                break
            wy = W - 0.08 if z < zt else (W - 0.08) * math.sqrt(max(0.0, 1 - (z - zt) / 0.4))
            g.box(d * (L / 2 - 0.03), rs.gauss(0, 0.004), z, 0.035, wy, H / nb - 0.008)
    g.use(MAT["wood_dk"]).box(0, 0, z0, L - 0.02, W - 0.06, 0.05)
    g.flush()
    # çelik iskelet: dikmeler (U), çaprazlar, köşebent, perçinler
    g = Geo("freight_iron", MAT["rust_dk"], bevel=0.005, seg=1, parent=parent, coll=coll)
    xs = [-L / 2 + 0.03, -L / 2 + (L - opening) / 4, -opening / 2 - 0.03, opening / 2 + 0.03, L / 2 - (L - opening) / 4, L / 2 - 0.03]
    for s in (-1, 1):
        y = s * (f + 0.01)
        for x in xs:
            g.box(x, y, (z0 + zt) / 2, 0.075, 0.065, H + 0.04)
            g.rivets((x, y + s * 0.034, z0 + 0.1), (x, y + s * 0.034, zt - 0.1), 0.26, (0, s, 0), 0.015)
        for (a, b_, u) in ((0, 1, 0), (1, 2, 1), (3, 4, 0), (4, 5, 1)):
            za, zb = (z0 + 0.08, zt - 0.08) if u == 0 else (zt - 0.08, z0 + 0.08)
            g.beam((xs[a], y - s * 0.01, za), (xs[b_], y - s * 0.01, zb), 0.03, 0.07, up=(0, 0, 1))
        for zz in (z0 + 0.02, zt - 0.01):
            g.box(0, y, zz, L + 0.03, 0.07, 0.08)
    for d in (-1, 1):
        for y in (-0.55, 0.55):
            g.box(d * (L / 2 + 0.01), y, (z0 + zt) / 2 + 0.1, 0.06, 0.07, H + 0.2)
        # uç merdiven
        for sx in (0.75, 1.1):
            g.cyl((d * (L / 2 + 0.05), sx, z0), (d * (L / 2 + 0.05), sx, zt), 0.014, n=6)
        for k in range(6):
            g.cyl((d * (L / 2 + 0.05), 0.75, z0 + 0.15 + k * 0.33), (d * (L / 2 + 0.05), 1.1, z0 + 0.15 + k * 0.33), 0.012, n=6)
    # kapı rayı
    g.box(door_shift * 0.6, f + 0.085, zt - 0.02, opening * 2 + 0.6, 0.03, 0.05); g.box(door_shift * 0.6, f + 0.085, z0 + 0.03, opening * 2 + 0.6, 0.03, 0.035)
    g.flush()
    # sürgülü kapı
    dx = door_shift
    g = Geo("freight_door", wd, bevel=0.006, seg=1, parent=parent, coll=coll)
    nd = 12
    for i in range(nd):
        g.box(dx - opening / 2 + opening * (i + 0.5) / nd, f + 0.1, (z0 + zt) / 2, opening / nd - 0.007, 0.03, H - 0.12)
    g.use(MAT["rust_dk"])
    for zz in (z0 + 0.25, zt - 0.25):
        g.box(dx, f + 0.122, zz, opening, 0.02, 0.07)
    g.beam((dx - opening / 2 + 0.04, f + 0.122, z0 + 0.25), (dx + opening / 2 - 0.04, f + 0.122, zt - 0.25), 0.02, 0.06, up=(0, 0, 1))
    g.box(dx - opening / 2 + 0.1, f + 0.15, z0 + 1.0, 0.05, 0.04, 0.22)
    g.flush()
    return {"z0": z0, "zt": zt, "rise": 0.36, "W": W, "L": L, "f": f}
